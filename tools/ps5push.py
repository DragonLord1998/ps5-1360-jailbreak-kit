#!/usr/bin/env python3
"""ps5push — restore the /data/ps5_autoloader chain over FTP after a reset.

  ps5push <ip>          upload kstuff115 / shadowmountplus / pldmgr + autoload.txt
  ps5push <ip> --check  list what is currently in /data/ps5_autoloader

Requires ftpsrv-ps5.elf running (port 2121, anonymous:anonymous).
Stdlib only.
"""

import ftplib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECOVERY = os.path.join(HERE, "payloads", "recovery")
DEST = "/data/ps5_autoloader"

FILES = [
    ("kstuff115.elf", "kstuff-1.15-dr-test3-stable.elf"),
    ("shadowmountplus.elf", "shadowmountplus.elf"),
    ("pldmgr.elf", "pldmgr_v0.6.6.elf"),
]
CHAIN = "kstuff115.elf\n!2000\nshadowmountplus.elf\n!2000\npldmgr.elf\n"


def connect(ip, port=2121):
    f = ftplib.FTP()
    f.connect(ip, port, timeout=10)
    f.login("anonymous", "anonymous")
    return f


def check(ip):
    f = connect(ip)
    try:
        lines = []
        f.retrlines(f"LIST {DEST}", lines.append)
        print("\n".join(lines) or "(empty)")
        try:
            body = []
            f.retrlines(f"RETR {DEST}/autoload.txt", body.append)
            print("--- autoload.txt ---")
            print("\n".join(body))
        except ftplib.error_perm as e:
            print(f"autoload.txt: {e}")
    finally:
        f.quit()


def push(ip):
    f = connect(ip)
    try:
        try:
            f.mkd(DEST)
        except (ftplib.error_perm, ftplib.error_reply):
            pass
        # ftpsrv's DELE answers 226, which ftplib reports as error; ignore.
        for name, src in FILES:
            path = os.path.join(RECOVERY, src)
            if not os.path.exists(path):
                print(f"missing {path}")
                return 2
            with open(path, "rb") as fh:
                f.storbinary(f"STOR {DEST}/{name}", fh, blocksize=65536)
            print(f"uploaded {name} ({os.path.getsize(path)//1024} KB)")
        f.storbinary("STOR " + DEST + "/autoload.txt", io.BytesIO(CHAIN.encode()))
        print("wrote autoload.txt")
        check(ip)
    finally:
        try:
            f.quit()
        except Exception:
            pass
    print("reboot the console, then launch the WebKit Autoloader tile.")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    ip = sys.argv[1]
    if "--check" in sys.argv[2:]:
        check(ip)
        return 0
    return push(ip)


if __name__ == "__main__":
    sys.exit(main())
