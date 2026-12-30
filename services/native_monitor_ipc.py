#!/usr/bin/env python3
"""Restricted same-user Unix-socket API for EL gaze's native asset monitor."""
import json
import os
import socket
import struct
import threading
from pathlib import Path
from socketserver import StreamRequestHandler, ThreadingUnixStreamServer

import local_server as backend


def socket_path():
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        directory = Path(runtime)
    else:
        directory = Path.home() / ".local" / "share" / "el-gaze" / "run"

    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        directory.chmod(0o700)
    except OSError:
        pass
    return directory / "el-gaze-monitor.sock"


class MonitorRequestHandler(StreamRequestHandler):
    max_request_bytes = 8192

    def handle(self):
        try:
            if not hasattr(socket, "SO_PEERCRED"):
                raise RuntimeError("Native monitor IPC requires Linux peer credentials.")

            credentials = self.request.getsockopt(
                socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
            )
            _pid, peer_uid, _gid = struct.unpack("3i", credentials)
            if peer_uid != os.getuid():
                raise PermissionError("Native monitor IPC is restricted to this user.")

            line = self.rfile.readline(self.max_request_bytes + 1)
            if (
                not line
                or len(line) > self.max_request_bytes
                or not line.endswith(b"\n")
            ):
                raise ValueError("Invalid or oversized monitor request.")

            request = json.loads(line.decode("utf-8"))
            if not isinstance(request, dict) or not isinstance(
                request.get("action"), str
            ):
                raise ValueError("Invalid monitor request.")

            action = request["action"]
            if action == "list":
                result = {
                    "assets": backend.list_monitored_assets(),
                    "intervalSeconds": backend.ASSET_MONITOR_INTERVAL,
                }
            else:
                if request.get("confirmed") is not True:
                    raise ValueError("Confirm this action in the native monitor.")

                if action == "add":
                    result = {
                        "asset": backend.add_monitored_asset(
                            request.get("target"),
                            request.get("ports"),
                            request.get("authorized"),
                        )
                    }
                elif action == "remove":
                    result = backend.remove_monitored_asset(request.get("assetId"))
                elif action == "check":
                    result = backend.check_monitored_asset(request.get("assetId"))
                elif action == "check-all":
                    result = {
                        "results": backend.run_asset_monitor_cycle()
                    }
                else:
                    raise ValueError("Unsupported native monitor action.")

            response = {"ok": True, "result": result}
        except (
            ValueError,
            TypeError,
            UnicodeError,
            RuntimeError,
            OSError,
        ) as exc:
            response = {"ok": False, "error": str(exc)[:500]}

        try:
            self.wfile.write(
                (json.dumps(response, ensure_ascii=True) + "\n").encode("utf-8")
            )
            self.wfile.flush()
        except OSError:
            pass


def main():
    path = socket_path()
    if len(os.fsencode(path)) >= 104:
        raise RuntimeError("Native monitor socket path is too long.")

    if path.exists() or path.is_symlink():
        if not path.is_socket():
            raise RuntimeError("Refusing to replace a non-socket monitor path.")
        path.unlink()

    server = ThreadingUnixStreamServer(str(path), MonitorRequestHandler)
    server.daemon_threads = True
    os.chmod(path, 0o600)
    print(f"EL gaze native monitor IPC listening on {path}")

    try:
        server.serve_forever()
    finally:
        server.server_close()
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
