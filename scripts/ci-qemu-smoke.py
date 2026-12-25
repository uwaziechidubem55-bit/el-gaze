#!/usr/bin/env python3
"""Boot the generated ISO in QEMU, capture its display, and inspect desktop startup."""
from __future__ import annotations

import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

iso = Path("build/el-gaze-amd64-unstable.iso")
serial_log = Path("build/qemu-serial.log")
screen = Path("build/qemu-screen.ppm")
ocr_file = Path("build/qemu-screen-ocr.txt")
monitor_path = "/tmp/el-gaze-qemu-monitor.sock"

# Allow OCR to recognize either "el-gaze" or "el gaze".
el_gaze_screen_re = re.compile(
    r"\bel[\s._-]*(?:gaze|terminal)\b|\bel[\s._-]*gaze[\s._-]*setup\b",
    re.IGNORECASE,
)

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
    "-vga", "qxl",
    "-cdrom", str(iso.resolve()),
    "-boot", "d",
    "-display", "vnc=127.0.0.1:0",
    "-serial", f"file:{serial_log.resolve()}",
    "-monitor", f"unix:{monitor_path},server,nowait",
    "-no-reboot",
    "-no-shutdown",
]

print("Starting QEMU with a virtual display:", " ".join(cmd), flush=True)
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
monitor = None
started = time.monotonic()
last_enter = started + 12
enter_count = 0


def capture_and_ocr() -> str:
    if monitor is None:
        print("QEMU monitor unavailable; screenshot not captured.", flush=True)
        return ""

    try:
        monitor.sendall(f"screendump {screen.resolve()}\n".encode())
        time.sleep(3)
    except OSError as exc:
        print(f"Could not capture QEMU screen: {exc}", flush=True)
        return ""

    if not screen.is_file() or screen.stat().st_size == 0:
        print("QEMU did not create a screenshot.", flush=True)
        return ""

    result = subprocess.run(
        ["tesseract", str(screen), "stdout"],
        check=False,
        capture_output=True,
        text=True,
    )
    text = result.stdout.strip()
    ocr_file.write_text(text + "\n")
    print("----- TEXT READ FROM QEMU SCREEN -----", flush=True)
    print(text if text else "(no text recognized)", flush=True)
    print("----- END SCREEN TEXT -----", flush=True)
    return text


try:
    while time.monotonic() - started < 900:
        if proc.poll() is not None:
            capture_and_ocr()
            raise SystemExit(f"QEMU exited early with status {proc.returncode}.")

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
            capture_and_ocr()
            raise SystemExit("Guest showed a panic or emergency shell.")

        if "Reached target" in log and "Graphical Interface" in log:
            text = capture_and_ocr()
            print("PASS: Debian reached systemd's Graphical Interface target.")
            if text and el_gaze_screen_re.search(text):
                print("PASS: EL gaze desktop text was recognized on screen.")
            raise SystemExit(0)

        if (
            monitor is not None
            and enter_count < 8
            and time.monotonic() >= last_enter
            and "Linux version " not in log
        ):
            try:
                monitor.sendall(b"sendkey ret\n")
                enter_count += 1
                last_enter = time.monotonic() + 4
                print(f"Sent boot-menu Enter ({enter_count}/8).", flush=True)
            except OSError:
                pass

        time.sleep(2)

    text = capture_and_ocr()
    tail = (
        serial_log.read_text(errors="replace")[-12000:]
        if serial_log.exists()
        else "(serial log empty)"
    )
    print(tail, file=sys.stderr)

    if el_gaze_screen_re.search(text):
        print("PASS: EL gaze desktop text is visible; the serial graphical-target marker was absent.")
        raise SystemExit(0)

    raise SystemExit("Timed out waiting for the graphical target or recognizable EL gaze desktop.")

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