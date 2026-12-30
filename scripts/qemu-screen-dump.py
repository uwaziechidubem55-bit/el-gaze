#!/usr/bin/env python3
"""Ask QEMU's local HMP monitor for a PPM screendump and encode it as PNG."""
import socket
import struct
import sys
import zlib
from pathlib import Path


def read_prompt(sock):
    data = bytearray()
    while len(data) < 65536:
        try:
            part = sock.recv(4096)
        except socket.timeout:
            break
        if not part:
            break
        data.extend(part)
        if b"(qemu)" in data:
            break
    return bytes(data)


def ppm_to_png(source: Path, target: Path):
    data = source.read_bytes()
    pos = 0

    def token():
        nonlocal pos
        while pos < len(data):
            if data[pos] in b" \t\r\n":
                pos += 1
            elif data[pos] == ord("#"):
                while pos < len(data) and data[pos] not in b"\r\n":
                    pos += 1
            else:
                break
        start = pos
        while pos < len(data) and data[pos] not in b" \t\r\n#":
            pos += 1
        if start == pos:
            raise ValueError("truncated PPM header")
        return data[start:pos]

    magic = token()
    width = int(token())
    height = int(token())
    maximum = int(token())
    if magic != b"P6" or maximum != 255 or width < 1 or height < 1:
        raise ValueError("unsupported QEMU PPM format")
    if pos >= len(data) or data[pos] not in b" \t\r\n":
        raise ValueError("missing PPM pixel separator")
    if data[pos:pos + 2] == b"\r\n":
        pos += 2
    else:
        pos += 1
    pixels = data[pos:]
    expected = width * height * 3
    if len(pixels) != expected:
        raise ValueError(f"PPM pixel data length {len(pixels)} != {expected}")

    rows = b"".join(b"\x00" + pixels[y * width * 3:(y + 1) * width * 3]
                    for y in range(height))

    def chunk(kind, payload):
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 6))
           + chunk(b"IEND", b""))
    target.write_bytes(png)


def main():
    if len(sys.argv) != 3:
        print("usage: qemu-screen-dump.py MONITOR_SOCKET OUTPUT.png", file=sys.stderr)
        return 2
    monitor_path, output_path = sys.argv[1], Path(sys.argv[2])
    ppm_path = output_path.with_suffix(".ppm")
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(2.0)
    try:
        sock.connect(monitor_path)
        read_prompt(sock)
        sock.sendall(f"screendump {ppm_path}\n".encode())
        response = read_prompt(sock)
    finally:
        sock.close()
    if not ppm_path.is_file():
        raise RuntimeError("QEMU monitor did not create a PPM screendump: " + response.decode(errors="replace"))
    ppm_to_png(ppm_path, output_path)
    ppm_path.unlink()
    print(f"Captured QEMU display to {output_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"QEMU screen capture failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
