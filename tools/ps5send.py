#!/usr/bin/env python3
"""ps5send — push ELF payloads to a jailbroken PS5's elfldr (port 9021).

  ps5send <ip> <file.elf> [more.elf ...]   send in order, 2.5s apart
  ps5send <ip> --boot                      send the known-good 13.60 chain:
                                           kstuff 1.15 -> ShadowMountPlus -> pldmgr
  ps5send <ip> --probe                     is 9021 listening?

The loader protocol is raw: connect, stream the ELF, half-close, read reply.
Stdlib only.
"""

import os
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECOVERY = os.path.join(HERE, "payloads", "recovery")
BOOT_CHAIN = [
    ("kstuff115.elf", "kstuff-1.15-dr-test3-stable.elf"),
    ("shadowmountplus.elf", "shadowmountplus.elf"),
    ("pldmgr.elf", "pldmgr_v0.6.6.elf"),
]


def probe(ip, port=9021, timeout=2.0):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex((ip, port)) == 0
    finally:
        s.close()


def send(ip, path, port=9021, timeout=15.0):
    data = open(path, "rb").read()
    if data[:4] != b"\x7fELF":
        raise SystemExit(f"{path}: not an ELF")
    s = socket.create_connection((ip, port), timeout=timeout)
    try:
        s.sendall(data)
        s.shutdown(socket.SHUT_WR)
        s.settimeout(4.0)
        out = []
        while True:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            out.append(chunk)
        return b"".join(out).decode("utf-8", "replace").strip()
    finally:
        s.close()


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    ip = args[0]
    rest = args[1:]

    if "--probe" in rest:
        ok = probe(ip)
        print(f"{ip}:9021 {'listening' if ok else 'closed'}")
        return 0 if ok else 2

    if "--boot" in rest:
        files = [(name, os.path.join(RECOVERY, src)) for name, src in BOOT_CHAIN]
    else:
        files = [(os.path.basename(p), p) for p in rest if not p.startswith("--")]
    if not files:
        print(__doc__)
        return 1

    for i, (label, path) in enumerate(files):
        if not os.path.exists(path):
            print(f"[{label}] missing: {path}")
            return 2
        print(f"[{i+1}/{len(files)}] {label} ({os.path.getsize(path)//1024} KB)")
        reply = send(ip, path)
        print(f"        reply: {reply or '(none)'}")
        if i + 1 < len(files):
            time.sleep(2.5)
    print("done — check the console screen, then verify from the kernel log.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
