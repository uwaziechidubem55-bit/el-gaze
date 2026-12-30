from pathlib import Path
import hashlib
import os
import socket
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "scripts" / "smoke-test-iso.sh"


class QemuSmokeHarnessTests(unittest.TestCase):
    def test_qemu_logs_and_display_diagnostics_are_wired(self):
        smoke = SMOKE.read_text(encoding="utf-8")
        workflow = (ROOT / ".github" / "workflows" / "build-iso.yml").read_text(encoding="utf-8")
        self.assertIn("RUNNER_TEMP", smoke)
        self.assertIn(': > "${LOG}.qemu-stderr"', smoke)
        self.assertIn('printf \'%s\\n\' "$qemu_status" > "$QEMU_EXIT_FILE"', smoke)
        self.assertIn('-monitor "unix:$QEMU_MONITOR_SOCKET,server=on,wait=off"', smoke)
        self.assertIn("qemu-screen-dump.py", smoke)
        self.assertIn("screenshot_attempted", smoke)
        self.assertIn('"sendkey ret"', smoke)
        self.assertIn("qemu-monitor-command.py", smoke)
        self.assertIn("Upload QEMU boot diagnostics", workflow)
        self.assertIn("if: always()", workflow)
        self.assertIn("el-gaze-qemu-${{ github.run_id }}/*", workflow)

    def test_monitor_command_sends_enter_to_boot_menu(self):
        with tempfile.TemporaryDirectory() as temp:
            sock_path = Path(temp) / "qemu.sock"
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(sock_path))
            server.listen(1)
            received = []

            def fake_monitor():
                conn, _ = server.accept()
                with conn:
                    conn.sendall(b"(qemu) ")
                    received.append(conn.recv(4096).decode())
                    conn.sendall(b"\\r\\n(qemu) ")
                server.close()

            worker = threading.Thread(target=fake_monitor, daemon=True)
            worker.start()
            result = subprocess.run(
                ["python", str(ROOT / "scripts" / "qemu-monitor-command.py"), str(sock_path), "sendkey ret"],
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            worker.join(timeout=2)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(received, ["sendkey ret\n"])

    def test_monitor_screendump_converts_ppm_to_png(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sock_path = root / "qemu.sock"
            output = root / "screen.png"
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(sock_path))
            server.listen(1)

            def fake_monitor():
                conn, _ = server.accept()
                with conn:
                    conn.sendall(b"(qemu) ")
                    command = conn.recv(4096).decode()
                    ppm_path = Path(command.strip().split(" ", 1)[1])
                    ppm_path.write_bytes(b"P6\n2 1\n255\n\xff\x00\x00\x00\xff\x00")
                    conn.sendall(b"Wrote screenshot\r\n(qemu) ")
                server.close()

            worker = threading.Thread(target=fake_monitor, daemon=True)
            worker.start()
            result = subprocess.run(
                ["python", str(ROOT / "scripts" / "qemu-screen-dump.py"), str(sock_path), str(output)],
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            worker.join(timeout=2)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            png = output.read_bytes()
            self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(png.endswith(b"IEND\xaeB`\x82"))

    def test_early_qemu_failure_is_reported_without_waiting_for_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            qemu = bin_dir / "qemu-system-x86_64"
            qemu.write_text("#!/bin/sh\necho MOCK_QEMU_FAILURE >&2\nexit 7\n", encoding="utf-8")
            qemu.chmod(0o755)
            iso = root / "test.iso"
            iso.write_bytes(b"mock ISO")
            digest = hashlib.sha256(iso.read_bytes()).hexdigest()
            Path(f"{iso}.sha256").write_text(f"{digest}  {iso.name}\n", encoding="utf-8")
            log = root / "new" / "nested" / "qemu.log"
            env = os.environ.copy()
            env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
            env["EL_GAZE_QEMU_LOG"] = str(log)
            env["EL_GAZE_QEMU_TIMEOUT"] = "15"
            started = time.monotonic()
            result = subprocess.run(
                ["bash", str(SMOKE), str(iso)],
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=8,
                check=False,
            )
            elapsed = time.monotonic() - started
            self.assertNotEqual(result.returncode, 0)
            self.assertLess(elapsed, 8)
            self.assertIn("QEMU/timeout exit status: 7", result.stdout)
            self.assertIn("MOCK_QEMU_FAILURE", result.stdout)
            self.assertTrue(Path(f"{log}.qemu-stderr").is_file())
