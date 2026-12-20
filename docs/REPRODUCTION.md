# PS5 13.60 Jailbreak — Full Reproduction Guide

**Console:** Standard PS5, firmware 13.60 (top of the public Relapse range)
**Report date:** 20 December 2026
**Purpose:** a complete, self-contained procedure so any competent agent or LLM can reproduce this jailbreak on this console without prior context.

---

## 0. How to use this document

Read sections 1–2 first. They define the fixed facts and the hard rules. Then run **Phase A** only if the console is not currently jailbroken, and **Phase B** always, to restore the payload chain. Every phase ends with a **verification gate**: do not proceed until the expected output matches.

If Payload Manager already answers on port 8084, skip Phase A and start at Phase B.

---

## 1. Environment and invariants

| Item | Value |
|---|---|
| Console | Standard PS5, firmware **13.60** |
| Console LAN IP (14 Dec 2026) | **<PS5_IP>** (DHCP — may change; see A2) |
| Mac host LAN IP | **<MAC_IP>** (en1) |
| Working directory on Mac | `~/PS5-Jailbreak/` |
| Runbook | `~/PS5-Jailbreak/13.60-FPKG-RUNBOOK.md` (§12 covers the reset rebuild) |
| Recovery payloads | `~/PS5-Jailbreak/payloads/recovery/` |
| Firmware risk | **14.00+ has no public chain.** Do not update. |

**What a factory reset does:** firmware stays 13.60. `/data` is wiped (payloads, `autoload.txt`, ShadowMountPlus config/cache, Payload Manager storage), `/user` is wiped (games, saves, captures), the **WebKit Autoloader** homescreen tile disappears, and the browser cache is cleared. This document reconstructs all of it.

**Hard rules**

1. Never let the console reach 14.00. Disable automatic updates before connecting it to a network, and avoid rest mode with internet until that is confirmed.
2. Never sign in to PSN while the jailbreak is active.
3. **kstuff 1.15 must be the first payload on a clean kernel.** A resident older kstuff blocks the PPR patch.
4. The working exploit for 13.60 is **Relapse**. Do not mix another chain.
5. Never load kstuff twice in one boot. Check `processes_list` first.

---

## 2. Prerequisites and assets

### 2.1 On the Mac

- macOS with `python3`, `git`, `curl`, `dig`, `nc`, `/bin/launchctl` and `osascript`.
- Administrator password available for the one-time DNS host install (ports 53 and 443 are privileged).
- Mac and PS5 on the same LAN/subnet (both `192.168.1.0/24` in this build).
- Optional: Google Chrome for regenerating the PDF.

### 2.2 Files that must exist

In `~/PS5-Jailbreak/payloads/recovery/`:

| File | SHA-256 |
|---|---|
| `kstuff-1.15-dr-test3-stable.elf` | `6c3758c2cc84e3aa7e3c41952371fd04e641647d46d03f8d4bea2ab77c16ecf5` |
| `shadowmountplus.elf` | `8755172ec9bef1bff5453ea75606e0caf7c41b5963f94f5a1087e7e8c6d9b1bd` |
| `pldmgr_v0.6.6.elf` | `43817f3d8bc7ab7fde0d38b042b16bd5593999ffca00cbcceef0d9efde087e43` |
| `webkit-autoloader-installer_v0.9.0.elf` | `64a06c787918d2eb8822545e98a8a187dee3e3a21d5e2485c30512719300fdbe` |
| `webkit-autoloader-host_v0.9.0.py` | `bd0826e3fc5e60ba96d5119a27bab6ce1c4e9985b37d5712c755d40598d2d9d0` |
| `ftpsrv-ps5.elf` | `41148c2c1cad1ea9e7cfde03e389fa918e3338e896d06167346de09adbdc8757` |
| `pkg-manager_v1.5.1.elf` | `82e3548edcc41419b644482cccaef65689334fc0315dc20247f48b90bf182dca` |

Also in `~/PS5-Jailbreak/payloads/`: `kraken-mount.elf`, `a53_ppr_install_fast.elf`, `kstuff-test2a.elf`, `kstuff-test4.elf`.

Scripts in `~/PS5-Jailbreak/`: `ps5` (status / verify / lean / logs), `ps5send.py` (send ELFs to port 9021), `ps5push.py` (rebuild `/data/ps5_autoloader` over FTP). `relapse-host/` holds a local checkout of the Relapse page with a custom `AUTOLOAD_PAYLOADS` list from the rebuild experiments.

### 2.3 Re-downloading anything missing

```bash
mkdir -p ~/PS5-Jailbreak/payloads/recovery && cd ~/PS5-Jailbreak/payloads/recovery
curl -L -o shadowmountplus.elf https://github.com/drakmor/ShadowMountPlus/releases/download/1.7beta12/shadowmountplus.elf
curl -L -o pldmgr_v0.6.6.elf https://github.com/itsPLK/ps5-payload-manager/releases/download/v0.6.6/pldmgr_v0.6.6.elf
curl -L -o webkit-autoloader-installer_v0.9.0.elf https://github.com/itsPLK/ps5-webkit-autoloader/releases/download/v0.9.0/webkit-autoloader-installer_v0.9.0.elf
curl -L -o webkit-autoloader-host_v0.9.0.py https://github.com/itsPLK/ps5-webkit-autoloader/releases/download/v0.9.0/webkit-autoloader-host_v0.9.0.py
curl -L -o ftpsrv-ps5.elf https://github.com/ps5-payload-dev/ftpsrv/releases/download/v0.22/ftpsrv-ps5.elf
shasum -a 256 *.elf *.py
```

kstuff 1.15 test3 is a mirrored build; look in `bsk193/drakmor-kstuff-mirror` or the Drakmor Discord if the local copy is lost. `pkg-manager_v1.5.1.elf` is already in `~/PS5-Jailbreak/payloads/`.

---

## 3. Phase A — install the jailbreak on a non-jailbroken 13.60

### A1. Console setup and update blocking

1. Complete the initial setup. **Skip PSN sign-in.**
2. **Settings → System → System Software → Update Settings** → turn off:
   - Download Update Files Automatically
   - Install Update Files Automatically
3. Only now connect the LAN cable or Wi-Fi.

**Gate:** both toggles are off.

### A2. Find the console IP

On the console: **Settings → Network → View Connection Status**. Some 13.60 units do not show this entry; the details also appear under **Set Up Internet Connection → your network → Advanced Settings**, or in the router's DHCP client list (look for `PS5-…`).

If neither is available, scan from the Mac:

```bash
python3 - <<'PY'
import subprocess, concurrent.futures, socket
subnet = "192.168.1."
def ping(i):
    ip = subnet + str(i)
    return ip if subprocess.run(["ping","-c","1","-W","150",ip],capture_output=True).returncode == 0 else None
with concurrent.futures.ThreadPoolExecutor(max_workers=128) as ex:
    hosts = [h for h in ex.map(ping, range(1,255)) if h]
print("alive:", hosts)
for h in hosts:
    ports = []
    for p in (80,443,8084,9021,2121,10101):
        s = socket.socket(); s.settimeout(0.4)
        if s.connect_ex((h,p)) == 0: ports.append(p)
        s.close()
    print(h, ports or "-")
PY
```

Before jailbreak the PS5 answers ping with **no open ports**. Record its IP as `PS5_IP` for every command below.

If the console has no DHCP lease and you need it on the Mac's subnet, set it manually: **Set Up Internet Connection → your network → Advanced Settings → IP Address Settings: Manual** → e.g. `<PS5_IP>`, mask `255.255.255.0`, gateway `192.168.1.1`, DNS `<MAC_IP>`. The Mac and PS5 must share the first three octets.

**Gate:** `ping <PS5_IP>` succeeds.

### A3. Start the Mac DNS + HTTPS host as root

`webkit-autoloader-host_v0.9.0.py` serves the installer page. It spoofs `manuals.playstation.net` to the Mac's IP and returns NXDOMAIN for everything else (which also blocks PSN and update checks). It **must run as root** because it binds UDP 53 and TCP 443. As a normal user it binds nothing and the console times out — this is why the earlier "Mac as DNS" attempt failed.

Start it detached through `launchctl` with an administrator prompt:

```bash
osascript -e 'do shell script "/bin/launchctl submit -l com.ps5.autoloaderhost \
  -o /tmp/ps5host.log -e /tmp/ps5host.err -- /usr/bin/python3 \
  ~/PS5-Jailbreak/payloads/recovery/webkit-autoloader-host_v0.9.0.py \
  --ip <MAC_IP> --dns-port 53 --https-port 443 --http-port 8080 --no-color" \
  with administrator privileges'
```

Approve the macOS password dialog. Do **not** wrap the command in `nohup` inside `do shell script`: it fails with `nohup: can't detach from console: No such process`.

Manual alternative if no admin prompt is possible — open Terminal and leave it running:

```bash
sudo python3 ~/PS5-Jailbreak/payloads/recovery/webkit-autoloader-host_v0.9.0.py \
  --ip <MAC_IP> --dns-port 53 --https-port 443
```

A LaunchDaemon works too: a plist at `/Library/LaunchDaemons/com.ps5.autoloaderhost.plist` with the same `ProgramArguments` and `RunAtLoad=true`, loaded with `sudo launchctl bootstrap system /Library/LaunchDaemons/com.ps5.autoloaderhost.plist`.

### A4. Verify the host before touching the console

```bash
dig +short @<MAC_IP> manuals.playstation.net     # must print <MAC_IP>
dig +short @<MAC_IP> example.com                 # expected: empty (NXDOMAIN)
curl -sk -o /dev/null -w '%{http_code}\n' https://<MAC_IP>/ -H 'Host: manuals.playstation.net'   # 200
ps aux | grep webkit-autoloader-host                  # must show root
tail -5 /tmp/ps5host.log
```

The log must end with:

```
[+] DNS on UDP 53
[+] HTTPS on TCP 443 (self-signed)
[+] Waiting for the PS5. Open Settings -> User's Guide when ready.
```

**Gate:** DNS returns the Mac IP, curl returns 200, host runs as root and is waiting.

### A5. Point the PS5 at the Mac DNS

On the console: **Settings → Network → Set Up Internet Connection → your connection → Advanced Settings → DNS Settings: Manual**

- Primary DNS: **<MAC_IP>**
- Secondary DNS: blank or `0.0.0.0`

Save. The connection test fails or reports limited connectivity — expected, because only `manuals.playstation.net` resolves. LAN connectivity still works.

### A6. Run the installer from the User's Guide

1. **Settings → Guide & Tips, Health & Safety, and Other Information → User's Guide.**
2. The installer page opens directly. No address bar is needed — this firmware's User Guide has no typeable URL field, which is why the earlier local-HTTP-server-on-8000 approach failed.
3. Let the page run. It performs the Relapse WebKit + kernel exploit, starts elfldr, sends the autoloader installer, caches the exploit page, and creates the **WebKit Autoloader** homescreen tile. It then exits.

**Gate:** the WebKit Autoloader tile appears on the homescreen. If the page errors or the console panics, hold the power button until the second beep, power on, and retry A6 — the host is still running.

### A7. Reboot and launch the offline tile

1. Reboot the console.
2. Launch **WebKit Autoloader** from the homescreen.
3. With no `/data/ps5_autoloader/autoload.txt`, it runs Relapse offline and starts its bundled **Payload Manager 0.6.6**.

**Gate:**

```bash
curl -s http://<PS5_IP>:8084/api/v1/info
# {"ok": true, "version": "0.6.6", "api": 1, "enabled": true}
```

The console is now jailbroken and fully offline. The Mac host can be stopped with `sudo launchctl remove com.ps5.autoloaderhost` — the tile no longer needs it.

---

## 4. Phase B — restore the payload chain

Start here if Payload Manager already answers on `:8084`.

### B1. Confirm state

```bash
curl -s http://<PS5_IP>:8084/api/v1/info
curl -s http://<PS5_IP>:8084/processes_list
curl -s http://<PS5_IP>:8084/list_payloads
```

Expected: `pldmgr.elf` and `elfldr.elf` in `processes_list`; `list_payloads` may be empty on a fresh console.

If `kstuff.elf` is already running from an earlier attempt, **reboot and launch the tile again** before continuing. kstuff must be loaded onto a clean kernel.

### B2. Upload the payloads through Payload Manager

The upload route is `POST /manage:upload?filename=<name>` with the raw ELF as the body and header `X-PLDMGR-Request: 1`:

```bash
cd ~/PS5-Jailbreak
for f in \
  kstuff115.elf:payloads/recovery/kstuff-1.15-dr-test3-stable.elf \
  shadowmountplus.elf:payloads/recovery/shadowmountplus.elf \
  pkg-manager_v1.5.1.elf:payloads/pkg-manager_v1.5.1.elf \
  kraken-mount.elf:payloads/kraken-mount.elf \
  ftpsrv-ps5.elf:payloads/recovery/ftpsrv-ps5.elf; do
  name=${f%%:*}; src=${f#*:}
  curl -s -X POST -H 'X-PLDMGR-Request: 1' --data-binary @"$src" \
    "http://<PS5_IP>:8084/manage:upload?filename=$name" -w ' HTTP %{http_code}\n'
done
```

Each line must print `OK HTTP 200`. Confirm with `/list_payloads`: the slots become `local/ftpsrv`, `local/kstuff115`, `local/shadowmountplus`, `local/pkg-manager`, `local/kraken-mount`.

**Gate:** all five slots are present.

### B3. Load in the mandatory order

Launch route is `POST /loadpayload:<slot>` with the same header:

```bash
# 1) kstuff 1.15 FIRST, on a clean kernel
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://<PS5_IP>:8084/loadpayload:local/kstuff115"
sleep 4
# 2) ShadowMountPlus
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://<PS5_IP>:8084/loadpayload:local/shadowmountplus"
sleep 5
# 3) ftpsrv (needed to write the boot chain); optionally pkg-manager and kraken too
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://<PS5_IP>:8084/loadpayload:local/ftpsrv"
```

Each returns `OK`. After kstuff, `processes_list` must contain `kstuff.elf`. After SMP, port 10101 answers. After ftpsrv, port 2121 answers.

**Gate:**

```bash
for p in 8084 10101 2121; do nc -z -G 1 <PS5_IP> $p && echo "$p open"; done
```

### B4. Verify the PPR patch

```bash
cd ~/PS5-Jailbreak
PS5_IP=<PS5_IP> ./ps5 verify
```

Expected:

```
PPR patch: installed (A53 plaintext live)
  <118>[kstuff.elf] [ppr-patch] Worker check passed: 74/74 records, hook remains active
  <118>[kstuff.elf] [ppr-patch] [ppr-resume] manager: state=1000 pattern=0x1000003e8
```

If it reports **BLOCKED by an older resident kstuff**: reboot, tap the tile, and restart Phase B from B1. Never stack kstuff builds.

**Gate:** `PPR patch: installed`.

### B5. Write the boot chain

```bash
./ps5push.py <PS5_IP>
```

This creates `/data/ps5_autoloader/` if missing, uploads `kstuff115.elf`, `shadowmountplus.elf` and `pldmgr.elf` (Payload Manager 0.6.6) over FTP (port 2121, `anonymous:anonymous`), and writes:

```
kstuff115.elf
!2000
shadowmountplus.elf
!2000
pldmgr.elf
```

`!2000` lines make the autoloader pause two seconds between payloads. A `550 No such file or directory` on STOR means the directory did not exist; the current script calls `MKD` first. Writing this directory is the job of the FTP helper — Payload Manager's own docs warn against writing `/data/pldmgr/` and `/data/ps5_autoloader/` behind its back only because it bypasses its metadata; here the autoloader reads the directory natively and the result was verified.

**Gate:** `./ps5 status` shows `boot chain: kstuff115.elf -> shadowmountplus.elf -> pldmgr.elf`.

### B6. Reboot and verify the full chain

1. Reboot the console.
2. Tap **WebKit Autoloader**.
3. Wait about 15 seconds for the three payloads.
4. Verify:

```bash
PS5_IP=<PS5_IP> ./ps5 status
PS5_IP=<PS5_IP> ./ps5 verify
```

Expected status: 2121 ftpsrv up, 8084 payload-mgr up, 10101 shadowmount+ up, the three-entry boot chain, library count 0 until games are installed.

---

## 5. Payloads and why they are used

| Payload | Version | Port | Why it is needed |
|---|---|---|---|
| **Relapse** (Wobkot build bundled in autoloader 0.9.0) | 0.9.0 bundle | — | WebKit + kernel exploit for 7.00–13.60. Browser stage: JSC leaks + structured-clone object-pool mismatch to corrupt a typed array. Kernel stage: address leak + `aio_multi_wait` UAF race for kernel read/write. Without it no payload can load. |
| **elfldr** | v0.28 (bundled) | 9021 loopback | Receives and executes ELFs from the exploit page and Payload Manager. In the 0.9.0 autoloader it binds loopback only, so port 9021 is **not visible from the Mac** — use Payload Manager to launch payloads; `ps5send.py` will see `9021 closed` even when the console is jailbroken. |
| **WebKit Autoloader** | 0.9.0 | — | Caches Relapse offline and puts the **WebKit Autoloader** tile on the homescreen. Runs `/data/ps5_autoloader/autoload.txt` if present, otherwise starts its bundled Payload Manager. Replaces 0.8.3 from the November jailbreak. |
| **kstuff** (`kstuff-1.15-dr-test3-stable.elf`) | 1.15 test3 | — | A53/PPR kernel patch that makes FPKG packages executable. Must be first on a clean kernel — the PPR patch refuses to install over an older resident kstuff. Test3 is the build proven stable on this console. |
| **ShadowMountPlus** | 1.7beta12 | 10101 | Mounts game images, applies backport redirects and folder-library mounts, exposes `/api/v1/games` and `/api/v1/kernel-log`. The kernel log is the source of the PPR verification. |
| **Payload Manager** (`pldmgr`) | 0.6.6 | 8084 | Web UI and payload hub: upload, launch, process list, autoload status, repository. Bundled with the 0.9.0 autoloader and placed in the boot chain so it returns every boot. |
| **ftpsrv** | 0.22 | 2121 | Anonymous FTP for file transfer and for writing `/data/ps5_autoloader`. Its `DELE` answers 226, which `ftplib` treats as an error; the helper scripts account for this. |
| **PKG Manager** | 1.5.1 | 8844 | LAN FPKG installer (Direct Install; base → update → DLC). Uploaded to Payload Manager; used to reinstall games after a reset. Not in the boot chain. |
| **Kraken Mount** | — | 8097 | Mount engine with `/api/launch` for remote title launching. Uploaded; not in the boot chain. |
| **a53_ppr_install_fast** | — | — | Standalone PPR selector/patcher kept locally as a diagnostic fallback. Not in the boot chain. |
| **kstuff test2a / test4** | fallbacks | — | Local fallbacks if the primary build misbehaves. Never load two kstuffs in one boot. |

Supporting Mac tools: `ps5send.py` (raw ELF to port 9021 — only when elfldr is LAN-exposed, e.g. from the public Relapse page), `ps5push.py` (FTP chain writer), `ps5` (status/verify/logs), `webkit-autoloader-host_v0.9.0.py` (DNS + HTTPS installer host), and `relapse-host/` (local page copy used during experiments).

---

## 6. Verification gates (expected outputs)

| Gate | Command | Expected |
|---|---|---|
| Host DNS | `dig +short @<MAC_IP> manuals.playstation.net` | `<MAC_IP>` |
| Host HTTPS | `curl -sk -o /dev/null -w '%{http_code}' https://<MAC_IP>/ -H 'Host: manuals.playstation.net'` | `200` |
| Host blocks others | `dig +short @<MAC_IP> example.com` | empty |
| Payload Manager alive | `curl -s http://<PS5_IP>:8084/api/v1/info` | `"ok":true,"version":"0.6.6","api":1,"enabled":true` |
| kstuff process | `curl -s http://<PS5_IP>:8084/processes_list` | contains `kstuff.elf` |
| PPR active | `PS5_IP=<PS5_IP> ./ps5 verify` | `PPR patch: installed` + `74/74` + `state=1000` |
| SMP API | `curl -s -X POST http://<PS5_IP>:10101/api/v1/kernel-log -H 'Content-Type: application/json' -d '{}'` | JSON containing `content` |
| FTP | `nc -z <PS5_IP> 2121` | open |
| Boot chain | `PS5_IP=<PS5_IP> ./ps5 status` | `kstuff115.elf -> shadowmountplus.elf -> pldmgr.elf` |

---

## 7. Failure playbook

| Symptom | Cause | Fix |
|---|---|---|
| User's Guide still shows Sony's page | PS5 DNS not pointing at the Mac, or host not bound to 53/443 | Set DNS manual to the Mac IP; confirm `dig @<MAC_IP> manuals.playstation.net` returns the Mac IP; confirm the host runs as root. |
| `dig @<MAC_IP>` returns nothing | Host not running or crashed | Check `/tmp/ps5host.log` and `/tmp/ps5host.err`; restart A3. |
| Installer page loads but exploit times out | WebKit stage failed | Reopen User's Guide and retry; if it panics, hard power-off (hold until second beep) and retry. |
| `nohup: can't detach from console` | `nohup` inside `do shell script` | Use `launchctl submit` (A3). |
| PS5 shows no IP in Network settings | Menu differs on some 13.60 units | Use the scan script in A2, or the router's DHCP list, or set IP manually. |
| PS5 and Mac on different subnets | Different router port/Wi-Fi network | Put both on the same LAN, or set PS5 IP manually to a free `192.168.1.x` address, mask `255.255.255.0`, gateway `192.168.1.1`. |
| Port 9021 closed from the Mac | Autoloader 0.9.0's elfldr is loopback-only | Normal. Use Payload Manager `/manage:upload` + `/loadpayload:<slot>`. |
| `/loadpayload:...` returns 405 | Used GET | POST with header `X-PLDMGR-Request: 1`. |
| Upload returns 403 | Missing header, or cross-origin request | Send from curl with `X-PLDMGR-Request: 1` and no `Origin`/`Referer`. |
| `550 No such file or directory` on FTP STOR | `/data/ps5_autoloader` missing | Rerun `ps5push.py` (it calls `MKD`), or create the directory first. |
| `ps5 verify` says BLOCKED by older resident kstuff | kstuff was already loaded before 1.15 | Reboot, tap the tile, load kstuff 1.15 first. |
| PPR not active, FPKG launch fails | kstuff missing or not first | Check `processes_list`; reboot and follow B3 exactly. |
| Game crashes after splash | Usually the fakelib/backport overlay, not the jailbreak | Inspect `./ps5 logs` for `[FAKELIB]` / `SCE_SHELL_UTIL_ERROR_APPLICATION_CRASH`; verify the title's backport. |
| PS5 has no internet after the rebuild | DNS still points at the Mac (now stopped) | Set PS5 DNS back to Automatic — only if you accept update risk; auto-update settings must remain off. |
| Mac rebooted, console DNS dead | Host is not persistent | Rerun A3. The tile still works offline; only User Guide and PSN need DNS. |

---

## 8. Reinstalling games (after a reset)

`/user` is empty. PKG Manager is already uploaded to Payload Manager.

1. Start it:

```bash
curl -s -X POST -H 'X-PLDMGR-Request: 1' "http://<PS5_IP>:8084/loadpayload:local/pkg-manager"
```

2. Open `http://<PS5_IP>:8844` in a Mac browser. Keep the tab open.
3. Direct Install → pick the base FPKG → then update → then DLC. The console pulls from the Mac at roughly 11 MB/s.
4. Before launching, confirm over FTP (`anonymous:anonymous`, port 2121):

```
/user/app/<TID>/app.pkg
/user/appmeta/<TID>/param.json
```

Both must exist. The home tile then launches with the PPR patch live.

Saves: local saves were lost with `/user`. PS Plus cloud saves can be restored by signing in to PSN **before** running the exploit, then signing out.

---

## 9. Cleanup and long-term rules

- Stop the Mac DNS host when no longer needed for a first-time install: `sudo launchctl remove com.ps5.autoloaderhost`.
- Keep the Mac awake during the install (`caffeinate -dimsu`), otherwise DNS/HTTPS stops when it sleeps.
- Leaving PS5 DNS on the Mac while offline is harmless: no DNS means no updates and no PSN.
- Check update settings after any reset or PSN sign-in.
- Never put a stale kstuff 1.11 ELF next to `autoload.txt`; never load two kstuffs.
- The autoloader tile is fully offline — no host, DNS, or internet is required for normal boots.

---

## 10. Short replay after another reset

1. Setup; skip PSN; disable auto-updates.
2. Connect LAN; find `PS5_IP`.
3. Start the host as root (A3); verify with `dig` and `curl`.
4. PS5 DNS → Mac IP; User's Guide → installer page; install the tile.
5. Reboot; launch the tile; confirm Payload Manager on 8084.
6. Upload kstuff / SMP / ftpsrv / pkg-manager / kraken via `/manage:upload`.
7. POST `/loadpayload:local/kstuff115`, wait, then `shadowmountplus`, then `ftpsrv`.
8. `./ps5 verify` → PPR installed.
9. `./ps5push.py <PS5_IP>` → chain written.
10. Reboot; tap the tile; `./ps5 status` shows the chain and ports; install games.

---

## 11. Appendix — API and file map

**Payload Manager routes on `:8084`** (root-level, not under `/api` for the UI routes):

```
GET  /list_payloads
GET  /processes_list
GET  /autoload_status
GET  /log
GET  /version
GET  /api/v1/info                  -> version / api / enabled
POST /manage:upload?filename=X     (raw ELF body, X-PLDMGR-Request: 1)
POST /loadpayload:<slot>           (X-PLDMGR-Request: 1)
POST /api/v1/launch                (catalog id; see PAYLOAD_API.md in the repo)
```

**ShadowMountPlus on `:10101`** (POST with JSON body, usually `{}`): `/api/v1/kernel-log`, `/api/v1/games`, and other `/api/v1/...` routes.

**On-console paths**

```
/data/ps5_autoloader/autoload.txt
/data/ps5_autoloader/kstuff115.elf
/data/ps5_autoloader/shadowmountplus.elf
/data/ps5_autoloader/pldmgr.elf
/data/pldmgr/payloads/local/<slot>/...     (managed by Payload Manager — do not write directly)
/user/app/<TID>/app.pkg
/user/appmeta/<TID>/param.json
```

**Sources**

- https://github.com/m2k7m/Relapse-Exploit
- https://github.com/itsPLK/ps5-webkit-autoloader
- https://github.com/itsPLK/ps5-payload-manager
- https://github.com/drakmor/ShadowMountPlus
- https://github.com/ps5-payload-dev/ftpsrv
- https://github.com/itsPLK/ps5-pkg-manager
- https://github.com/quer3q/kraken-mount

*Written from working notes and verified console state, 14–20 December 2026.*
