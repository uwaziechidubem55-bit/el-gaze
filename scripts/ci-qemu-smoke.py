#!/usr/bin/env python3
"""Boot the generated ISO in QEMU and require systemd's graphical target."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

iso = Path("build/el-gaze-amd64-unstable.iso")
serial_log = Path("build/qemu-serial.log")
monitor_path = "/tmp/el-gaze-qemu-monitor.sock"

if not iso.is_file() or iso.stat().st_size == 0:
    raise SystemExit(f"Missing or empty ISO: {iso}")
serial_log.parent.mkdir(parents=True, exist_ok=True)
serial_log.write_text("")
try:
    os.unlink(monitor_path)
except FileNotFoundError:
    pass

cmd = [
    "qemu-system-x86_64",
    "-accel", "tcg",
    "-m", "4096",
    "-smp", "2",
    "-cdrom", str(iso.resolve()),
    "-boot", "d",
    "-display", "none",
    "-serial", f"file:{serial_log.resolve()}",
    "-monitor", f"unix:{monitor_path},server,nowait",
    "-no-reboot",
    "-no-shutdown",
]
print("Starting QEMU TCG smoke boot:", " ".join(cmd), flush=True)
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
monitor = None
started = time.monotonic()
last_enter = started + 12
enter_count = 0

try:
    while time.monotonic() - started < 900:
        if proc.poll() is not None:
            raise SystemExit(f"QEMU exited early with status {proc.returncode}; see {serial_log}")

        if monitor is None and os.path.exists(monitor_path):
            try:
                monitor = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                monitor.settimeout(2)
                monitor.connect(monitor_path)
                try:
                    monitor.recv(4096)
                except TimeoutError:
                    pass
                print("Connected to QEMU monitor.", flush=True)
            except OSError:
                if monitor is not None:
                    monitor.close()
                monitor = None

        log = serial_log.read_text(errors="replace") if serial_log.exists() else ""
        if "Kernel panic" in log or "dracut:/#" in log or "Give root password" in log:
            raise SystemExit(f"Guest reported a panic or emergency shell; see {serial_log}")
        if "Reached target" in log and "Graphical Interface" in log:
            print("PASS: Debian live system reached systemd's Graphical Interface target.")
            raise SystemExit(0)

        # Select the default live entry if the bootloader presents a menu.
        if monitor is not None and enter_count < 8 and time.monotonic() >= last_enter and "Linux version " not in log:
            try:
                monitor.sendall(b"sendkey ret\n")
                enter_count += 1
                last_enter = time.monotonic() + 4
                print(f"Sent boot-menu Enter ({enter_count}/8).", flush=True)
            except OSError:
                pass
        time.sleep(2)

    tail = serial_log.read_text(errors="replace")[-12000:] if serial_log.exists() else "(serial log empty)"
    print(tail, file=sys.stderr)
    raise SystemExit("Timed out after 15 minutes waiting for the graphical target.")
finally:
    if monitor is not None:
        monitor.close()
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
