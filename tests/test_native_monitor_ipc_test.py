import importlib
import json
import pathlib
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services"))
ipc = importlib.import_module("native_monitor_ipc")


class NativeMonitorIPCTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        data_path = pathlib.Path(self.temp.name) / "assets.json"
        self.data_path = data_path
        self.patcher = patch.object(ipc.backend, "_asset_monitor_path",
                                    return_value=data_path)
        self.patcher.start()

        socket_path = pathlib.Path(self.temp.name) / "monitor.sock"
        self.socket_path = socket_path
        self.server = ipc.ThreadingUnixStreamServer(
            str(socket_path), ipc.MonitorRequestHandler
        )
        self.server.daemon_threads = True
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.patcher.stop()
        self.temp.cleanup()

    def request(self, body):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(3)
            client.connect(str(self.socket_path))
            client.sendall(json.dumps(body).encode("utf-8") + b"\n")
            response = bytearray()
            while b"\n" not in response:
                response.extend(client.recv(4096))
            return json.loads(response.split(b"\n", 1)[0])

    def test_writes_require_confirmation_and_asset_authorization(self):
        denied = self.request({
            "action": "add",
            "target": "example.com",
            "ports": [443],
            "authorized": True,
        })
        self.assertFalse(denied["ok"])
        self.assertIn("Confirm", denied["error"])

        denied = self.request({
            "action": "add",
            "target": "example.com",
            "ports": [443],
            "authorized": False,
            "confirmed": True,
        })
        self.assertFalse(denied["ok"])
        self.assertIn("authorized", denied["error"].lower())

    def test_add_list_remove_and_reject_unknown_actions(self):
        added = self.request({
            "action": "add",
            "target": "example.com",
            "ports": [443],
            "authorized": True,
            "confirmed": True,
        })
        self.assertTrue(added["ok"])
        asset_id = added["result"]["asset"]["id"]

        listed = self.request({"action": "list"})
        self.assertEqual(listed["result"]["assets"][0]["id"], asset_id)

        denied = self.request({
            "action": "run-shell",
            "command": "id",
            "confirmed": True,
        })
        self.assertFalse(denied["ok"])
        self.assertIn("Unsupported", denied["error"])

        removed = self.request({
            "action": "remove",
            "assetId": asset_id,
            "confirmed": True,
        })
        self.assertTrue(removed["ok"])
        self.assertEqual(self.request({"action": "list"})
                         ["result"]["assets"], [])

    def test_private_asset_data_is_written(self):
        response = self.request({
            "action": "add",
            "target": "example.com",
            "ports": [443],
            "authorized": True,
            "confirmed": True,
        })
        self.assertTrue(response["ok"])
        self.assertTrue(self.data_path.is_file())
        self.assertEqual(self.data_path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
