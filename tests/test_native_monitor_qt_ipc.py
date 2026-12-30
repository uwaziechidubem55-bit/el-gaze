#!/usr/bin/env python3
"""Headless startup handshake test for the real Qt monitor and local IPC."""
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

executable = sys.argv[1]
with tempfile.TemporaryDirectory() as runtime:
    os.chmod(runtime, 0o700)
    socket_path = str(Path(runtime) / "el-gaze-monitor.sock")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(socket_path)
    os.chmod(socket_path, 0o600)
    server.listen(1)
    server.settimeout(10)

    env = os.environ.copy()
    env["XDG_RUNTIME_DIR"] = runtime
    env["QT_QPA_PLATFORM"] = "offscreen"
    process = subprocess.Popen(
        [executable, "--ipc-smoke-test"],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        connection, _ = server.accept()
        with connection:
            connection.settimeout(5)
            data = bytearray()
            while b"\n" not in data:
                chunk = connection.recv(4096)
                if not chunk:
                    break
                data.extend(chunk)
            request = json.loads(data.split(b"\n", 1)[0])
            if request != {"action": "list"}:
                raise AssertionError(f"Expected startup list request, got {request!r}")
            connection.sendall(
                b'{"ok":true,"result":{"assets":[],"intervalSeconds":3600}}\n'
            )

        code = process.wait(timeout=5)
        if code != 0:
            out, err = process.communicate()
            raise AssertionError(f"Qt smoke test exited {code}: {out} {err}")
        print("PASS: Qt app connected and completed the IPC list handshake")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        server.close()
