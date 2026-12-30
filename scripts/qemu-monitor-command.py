#!/usr/bin/env python3
"""Send one human-monitor command to a local QEMU UNIX socket."""
import socket
import sys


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


def main():
    if len(sys.argv) != 3:
        print("usage: qemu-monitor-command.py MONITOR_SOCKET COMMAND", file=sys.stderr)
        return 2
    monitor_path, command = sys.argv[1:]
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(3.0)
    try:
        sock.connect(monitor_path)
        read_prompt(sock)
        sock.sendall((command + "\n").encode())
        response = read_prompt(sock)
    finally:
        sock.close()
    if not response:
        print("QEMU monitor returned no response", file=sys.stderr)
        return 1
    print(response.decode(errors="replace"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
