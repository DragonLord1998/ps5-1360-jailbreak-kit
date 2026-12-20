# PS5 13.60 Jailbreak Kit

A working, tested kit for jailbreaking a **standard PS5 on firmware 13.60** with the **Relapse** WebKit/kernel chain, and keeping the jailbreak across reboots with an offline homescreen tile.

**Tested on:** standard PS5, firmware 13.60, December 2026.
**Status:** jailbreak, payload chain and FPKG launching verified end-to-end on the reference console (PPR patch active, `Worker check passed: 74/74`, `state=1000`).

> **Disclaimer.** Educational / homebrew use only, on a console you own. This repository bundles third-party payloads built by the PS5 homebrew community (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). No warranty. You can brick or destabilise your console, and **firmware 14.00+ has no public chain** — do not update.

---

## What is in the box

```
payloads/
  recovery/    payloads that go into the boot chain and install path
  extras/      optional payloads (remote launch, PPR diagnostic, kstuff fallbacks)
config/
  autoload.txt the verified three-entry boot chain
tools/
  ps5              status / verify / logs helper
  ps5send.py       raw ELF sender for port 9021
  ps5push.py       rebuilds /data/ps5_autoloader over FTP
  webkit-autoloader-host_v0.9.0.py   DNS + HTTPS installer host
docs/
  REPRODUCTION.md  full step-by-step guide (start here)
  RUNBOOK.md       longer working runbook, including FPKG install notes
CHECKSUMS.sha256
```

## Payloads included

| Payload | Version | Port | Why |
|---|---|---|---|
| `kstuff-1.15-dr-test3-stable.elf` | kstuff 1.15 test3 | — | A53/PPR kernel patch that makes FPKGs executable. **Must load first on a clean kernel.** |
| `shadowmountplus.elf` | ShadowMountPlus 1.7beta12 | 10101 | Game mounting, backport redirects, folder library, kernel-log API. |
| `pldmgr_v0.6.6.elf` | Payload Manager 0.6.6 | 8084 | Upload / launch / process list / web UI. |
| `ftpsrv-ps5.elf` | ftpsrv 0.22 | 2121 | Anonymous FTP for transfers and writing the autoload directory. |
| `pkg-manager_v1.5.1.elf` | PKG Manager 1.5.1 | 8844 | LAN FPKG installer (Direct Install). |
| `webkit-autoloader-installer_v0.9.0.elf` | WebKit Autoloader 0.9.0 | — | One-time installer: caches Relapse offline and creates the **WebKit Autoloader** homescreen tile. |
| `webkit-autoloader-host_v0.9.0.py` | 0.9.0 | 53/443 | DNS spoofer + HTTPS server used for the first-time install from a PC/Mac. |
| `kraken-mount.elf` (extras) | — | 8097 | Remote mount/launch engine. |
| `a53_ppr_install_fast.elf` (extras) | — | — | Standalone PPR patcher/diagnostic. |
| `kstuff-test2a.elf`, `kstuff-test4.elf` (extras) | fallbacks | — | Only if the primary kstuff build misbehaves. Never load two kstuffs. |

The exploit itself is **Relapse** (7.00–13.60), bundled inside the WebKit Autoloader 0.9.0 installer — it is not stored as a separate file here.

## Boot chain

`config/autoload.txt` is written to `/data/ps5_autoloader/autoload.txt` on the console:

```
kstuff115.elf
!2000
shadowmountplus.elf
!2000
pldmgr.elf
```

`!2000` = wait 2000 ms before the next payload. Order matters: kstuff must patch a clean kernel; ShadowMountPlus and Payload Manager load afterwards.

---

## Quick start (console not jailbroken, firmware 13.60)

Full detail, expected outputs and a failure playbook are in **[docs/REPRODUCTION.md](docs/REPRODUCTION.md)**. Short version:

1. **Console:** complete setup, skip PSN sign-in, then *Settings → System → System Software → Update Settings* → turn **off** both auto-download and auto-install. Connect the LAN.
2. **Host the installer:** on a Mac/Linux machine on the same LAN — it must run as root because it binds UDP 53 and TCP 443:

   ```bash
   sudo python3 tools/webkit-autoloader-host_v0.9.0.py --ip <MAC_IP> --dns-port 53 --https-port 443
   ```

   Verify: `dig @<MAC_IP> manuals.playstation.net` must return `<MAC_IP>`.
3. **PS5 DNS:** *Settings → Network → Set Up Internet Connection → Advanced Settings → DNS Settings: Manual* → Primary `<MAC_IP>`, secondary blank/`0.0.0.0`. The connection test failing is expected.
4. **Install:** *Settings → User's Guide* opens the installer page. It runs Relapse and installs the **WebKit Autoloader** tile.
5. **Reboot**, launch **WebKit Autoloader**. With no `autoload.txt` it starts Payload Manager on `:8084`.

## Restore the payload chain

```bash
IP=<PS5_IP>
# upload payloads through Payload Manager
for f in kstuff115.elf:payloads/recovery/kstuff-1.15-dr-test3-stable.elf \
         shadowmountplus.elf:payloads/recovery/shadowmountplus.elf \
         pkg-manager_v1.5.1.elf:payloads/recovery/pkg-manager_v1.5.1.elf \
         ftpsrv-ps5.elf:payloads/recovery/ftpsrv-ps5.elf; do
  name=${f%%:*}; src=${f#*:}
  curl -s -X POST -H 'X-PLDMGR-Request: 1' --data-binary @"$src" \
    "http://$IP:8084/manage:upload?filename=$name"
done

# load in order: kstuff FIRST, then SMP, then ftpsrv
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://$IP:8084/loadpayload:local/kstuff115"; sleep 4
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://$IP:8084/loadpayload:local/shadowmountplus"; sleep 5
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://$IP:8084/loadpayload:local/ftpsrv"

# verify PPR
PS5_IP=$IP ./tools/ps5 verify

# write the boot chain (uploaded via FTP, port 2121)
./tools/ps5push.py $IP
```

Then reboot and tap **WebKit Autoloader**. `./tools/ps5 status` should show 2121/8084/10101 up and the three-entry chain.

## Verification

| Check | Expected |
|---|---|
| `PS5_IP=<ip> ./tools/ps5 verify` | `PPR patch: installed`, `Worker check passed: 74/74`, `state=1000` |
| `curl http://<ip>:8084/api/v1/info` | `version 0.6.6`, `api 1` |
| `curl http://<ip>:8084/processes_list` | contains `kstuff.elf`, `pldmgr.elf`, `ftpsrv.elf` |
| `PS5_IP=<ip> ./tools/ps5 status` | chain `kstuff115.elf -> shadowmountplus.elf -> pldmgr.elf` |

## Key gotchas

- **Port 9021 is loopback-only** with autoloader 0.9.0. `ps5send.py --probe` reports closed even when jailbroken — upload/launch through Payload Manager instead.
- **Do not load kstuff twice.** If `kstuff.elf` is already in `processes_list`, reboot before loading 1.15.
- **Mac DNS host needs root** (ports 53 and 443). A normal-user run binds nothing.
- The public DNS `45.56.67.85` no longer redirects the User's Guide (checked Dec 2026) — use the local host above.
- `/loadpayload:` and `/manage:upload` need header `X-PLDMGR-Request: 1` and a **POST**.
- After a factory reset, firmware stays 13.60 but `/data` and `/user` are wiped — this kit rebuilds `/data`; games must be reinstalled.
- Never sign in to PSN while patched. Keep auto-update off.

## Credits

All payloads are the work of their respective authors:

- **Relapse** — [m2k7m/Relapse-Exploit](https://github.com/m2k7m/Relapse-Exploit) (7.00–13.60 chain)
- **WebKit Autoloader** — [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader)
- **Payload Manager** — [itsPLK/ps5-payload-manager](https://github.com/itsPLK/ps5-payload-manager)
- **ShadowMountPlus** — [drakmor/ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus)
- **ftpsrv** — [ps5-payload-dev/ftpsrv](https://github.com/ps5-payload-dev/ftpsrv)
- **PKG Manager** — [itsPLK/ps5-pkg-manager](https://github.com/itsPLK/ps5-pkg-manager)
- **Kraken Mount** — [quer3q/kraken-mount](https://github.com/quer3q/kraken-mount)

Scripts and documentation in this repository are MIT licensed (see [LICENSE](LICENSE)); bundled binaries keep their upstream licences (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
