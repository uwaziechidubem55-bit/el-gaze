#!/usr/bin/env python3
"""Headless Qt-to-IPC success and failure-path checks."""
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

executable = sys.argv[1]

def run_case(name, expected_code, reply=None):
    with tempfile.TemporaryDirectory() as runtime:
        os.chmod(runtime, 0o700)
        socket_path = str(Path(runtime) / "el-gaze-monitor.sock")
        server = None
        if name != "unavailable":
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
            if server:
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
                        raise AssertionError(f"Unexpected request: {request!r}")
                    if reply is not None:
                        connection.sendall(reply)

            code = process.wait(timeout=5)
            if code != expected_code:
                out, err = process.communicate()
                raise AssertionError(
                    f"{name}: expected exit {expected_code}, got {code}: {out} {err}"
                )
            print(f"PASS: {name}")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if server:
                server.close()

run_case("successful list handshake", 0,
         b'{"ok":true,"result":{"assets":[],"intervalSeconds":3600}}\n')
run_case("malformed response handled", 42, b"not-json\n")
run_case("unavailable service handled", 43)
