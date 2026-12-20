# PS5 13.60 — Jailbreak + A53 FPKG Runbook

**Verified end-to-end on 2026-11-29.** This War of Mine: Final Cut (PPSA05103, USA, v01.001.000, SDK 4.xx backport) installed over LAN and launched to gameplay.
Console: PS5 standard, firmware **13.60** (reported by ShadowMountPlus), LAN `<PS5_IP>`.

> 13.60 is the **last** firmware with a public chain (Relapse, 7.00–13.60). 14.00+ has nothing public.
> Never accept a system update. No downgrade exists.

---

## 1. The one rule that matters

**kstuff must be the first payload loaded after a cold boot.**

Its PPR patch (plaintext A53 interception) only installs onto a clean kernel. If an older kstuff (e.g. 1.11) was loaded at boot, its hooks stay resident even after you kill the process — every newer build then runs a resident probe, prints `exit_value=1`, and **never installs PPR**. The console still looks jailbroken (etaHEN/PM work, PS4 games work), but every PS5 FPKG dies at launch.

**Symptom chain when PPR is missing:**

```
verify_ppr_sblock_100() verify error=0xffffffdb -> EICV!      # wrong key: pkg still encrypted
ppr_pfs_mount() error=96 0x60
sceFsMountPprPkg() ret = 80020060                             # 0x80020060
PfsMountGameData_PPR() ret = 0x80020060
... sandbox /mnt/sandbox/PPSA05103_000 created, then gone without exec
[SceShellUI] SceneQ : Loaded : LaunchFlowError.PPSA05103        # "Can't start the game or app"
```

**Fix:** full restart (not rest mode) → run the autoloader so kstuff 1.15 is first.
A successful install looks like this in the kernel log:

```
[kstuff.elf] [ppr-patch] [ppr-resume] resident probe return=0x53
[kstuff.elf] [ppr-patch] gate prepared; timeout_us=60000000
[kstuff.elf] [ppr-patch] Worker check passed: 74/74 records, hook remains active
[kstuff.elf] [ppr-patch] [ppr-resume] manager: state=1000 pattern=0x1000003e8
```

(`Failed to get libSceNpTrophy handle, patch_shellui failed` is the trophy patch only — harmless.)

---

## 2. Working boot chain

Entry point: the **WebKit Autoloader** homescreen tile (Relapse WebKit + kernel chain, ELF loader on 9021).

`/data/ps5_autoloader/autoload.txt` — order is not cosmetic:

```
kstuff115.elf
!2000
shadowmountplus.elf
!2000
pldmgr.elf
```

- `kstuff115.elf` = `kstuff-1.15-dr-test3-stable.elf` (A53/PPR, offets through 13.60)
- `shadowmountplus.elf` = 1.7beta12 (mounts folder/`.ffpkg`/`.exfat` titles, backport redirects)
- `pldmgr.elf` = Payload Manager 0.6.3 (UI on `:8084`)
- `!2000` = 2000 ms delay between entries

Keep `kstuff_test2a.elf` on the console as the fallback kernel build, but **never** leave 1.11 in the chain — it is the resident foot-gun from §1.

**Do not** launch a second kstuff by hand after boot. On a live patched kernel it exits 1 by design; that is not an error to "fix" with a retry.

---

## 3. Install an FPKG without a USB drive

Package Installer only reads USB root — but PKG Manager streams from the PC over LAN and hands the package to the same system installer.

1. Load **PKG Manager v1.5.1** (`pkg-manager_v1.5.1.elf`) from Payload Manager.
2. Open `http://<PS5-IP>:8844/` on the PC.
3. **Direct Install** → *Choose packages* → pick the `.pkg` (base first, then update, then DLC; same Title ID/region).
4. **Install all**. Keep the tab open — the browser is the transport.
5. Wait. Measured: 2.45 GB in ≈ 4 minutes on this LAN (≈ 11 MB/s). The queue shows %; the console installs to internal SSD.

Verify from any FTP client (`anonymous` / `anonymous`, port 2121):

```
/user/app/PPSA05103/app.pkg          # installed payload
/user/appmeta/PPSA05103/param.json   # registered with the shell
```

The title also appears as `installed=True` in ShadowMountPlus' library.

Notes:
- Installation itself does **not** need PPR — only launching does. A package installed before PPR was fixed launched fine once PPR was active.
- PS5 games cannot run from USB extended storage; they install to internal SSD / M.2.
- SuperPSX "FPKG" links are the right format for this chain; their "EXFAT/ZSTD" links are for the mount route, and their site note ("FPKG only works on 11.60 or below") predates the A53 builds.

---

## 4. Launching

**Normal:** PS5 home screen → the game tile. This is the path that just worked.

**Remote (optional):** Kraken Mount `:8097` exposes `POST /api/launch/<TITLE_ID>`.
It only scans once ShadowMountPlus is stopped — it blocks on SMP by design. Sequence:

1. Payload Manager → Processes → kill `shadowmountplus.elf`
2. Launch `kraken-mount.elf`
3. `curl -X POST http://<PS5_IP>:8097/api/launch/PPSA05103 -d '{}'`
4. `204 No Content` = accepted. Confirm with `GET /api/state` → `"running": ["PPSA05103"]`.
5. Restart ShadowMountPlus afterwards if you use folder games.

Do not use this as the primary path; it's a diagnostic/remote convenience.

---

## 5. Ports and paths

| Port | Service | Notes |
|---|---|---|
| 2121 | ftpsrv | `anonymous` / `anonymous`, full FS. Not in the autoload chain — start it when needed |
| 8084 | Payload Manager 0.6.3 | payload list, processes, autoload editor |
| 8844 | PKG Manager 1.5.1 | Direct Install, USB/SMB browse |
| 8097 | Kraken Mount | `/api/state`, `/api/launch/<TID>` |
| 10101 | ShadowMountPlus | **POST only** (`GET` → `unknown API route`); web library at `/` |
| 9021 | ELF loader | Loopback-only in practice; payloads are loaded via Payload Manager |

Useful paths: `/data/ps5_autoloader/` (autoload.txt + payloads), `/data/pldmgr/payloads/local/<name>/` (PM payload store, `meta.json` required), `/data/krakenmount/klog.txt` (kernel log capture, `debug = true` in its `config.toml`), `/data/shadowmount/debug.log`.

---

## 6. Diagnostics

**Kernel log** (the single most useful tool here):

```bash
curl -sS -X POST http://<PS5_IP>:10101/api/v1/kernel-log \
     -H "Content-Type: application/json" -d '{}' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['content'])" | grep -iE "kstuff|ppr|PPSA"
```

Ring buffer ≈ 128 KB. Grep for `sceFsMountPprPkg`, `verify_ppr_sblock_100`, `[kstuff.elf]`, `LaunchFlowError`.

**Error codes seen**

| Code | Meaning |
|---|---|
| `0x80020060` | PPR mount failed — FPKG encrypted, PPR patch not active |
| `0x80020016` | Launch refused (EINVAL) after the sandbox died at exec |
| `0x8041013d` | Network/PSN unreachable (normal with Sony DNS blocked) |

---

## 7. Traps we actually hit

1. **Two kstuff processes** (PID 88 + 90) — one from the autoloader, one launched by hand. Kill both, then reboot before loading 1.15.
2. **Killing a payload does not unpatch the kernel.** `rmmod` doesn't exist here; only a restart clears resident hooks.
3. **PKG Manager's tab must stay open** during Direct Install — closing it aborts the stream.
4. **SMP blocks Kraken.** If Kraken's `/api/state` shows `"waiting": "shadowmount"`, it will never list games; stop SMP first.
5. **SMP API is POST-only.** GET on any route returns `{"status":2,"error":"unknown API route"}`.
6. **The install finished but the first launch attempt failed** because PPR wasn't active yet — that is not a bad package. Re-check PPR before reinstalling anything.
7. **Don't sign in to PSN while patched.** DNS `45.56.67.85` covers it; keep auto-update download *and* install off.

---

## 8. Cold-boot routine (30 seconds)

1. Tap the **WebKit Autoloader** tile.
2. Wait for Payload Manager's "Autoload Done — All payloads loaded".
3. Launch the game from the home screen.

If a PS5 FPKG refuses to start: check PPR first (`sceFsMountPprPkg` in the kernel log) before touching the package.

---

## 9. Lean startup — what is actually required

Three entries. Everything else on the console is a tool, not a boot dependency.

| Entry | Required because |
|---|---|
| `kstuff115.elf` | PPR patch; without it no PS5 FPKG launches |
| `shadowmountplus.elf` | folder library (Valheim, Besiege) + backport redirects |
| `pldmgr.elf` | the autoloader tile lands on its UI; also the payload launcher |

**Removed as not required** (done 2026-11-29):

- `kstuff.elf` 1.11 — superseded, and the resident foot-gun from §1
- `tiny.elf` — a 4-byte stub
- `a53_ppr_install_fast.elf` — rescue tool only; failed when the kernel was dirty
- `kstuff-1.15-dr-test4.elf` — test3 (in use) + test2a (fallback) cover it
- `webkit-autoloader-installer_v0.8.3.elf` — already installed; re-downloadable
- the stale 1.11 ELF beside `autoload.txt`

**Kept, not booted:** `ftpsrv` (transfers), `pkgmanager` (installs), `kstuff_test2a` (fallback), `kraken` (remote launch).

The `ps5` helper in this folder does the bookkeeping:

```bash
./ps5 status    # ports, boot chain, library size, running title
./ps5 verify    # is PPR live? (reads the kernel ring buffer, falls back to "a game is running")
./ps5 lean      # rewrite the 3-entry chain + delete the payloads listed above
./ps5 logs      # filtered kernel log

./ps5send.py <IP> --probe                       # is elfldr (9021) listening?
./ps5send.py <IP> --boot                        # kstuff 1.15 -> SMP -> pldmgr, 2.5s apart
./ps5send.py <IP> <file.elf> [...]              # any payload, in order
./ps5push.py <IP>                               # rebuild /data/ps5_autoloader over FTP
```

`PS5_IP=…` overrides the default address. Stdlib Python only, no dependencies.

---

## 10. Game starts, then crashes? It's usually the fakelib overlay

**Observed with Elden Ring (PPSA04609), 2026-11-29.** Installed, native 13.60 package, launched, showed the splash, then died ~7 s in with no error dialog beyond the crash reporter.

Kernel log signature:

```
[GAME] started: PPSA04609 pid=91 app_id=0x00000018
[FAKELIB] game unmounted: /data/shadowmount/cache/PPSA04609/fakelib -> /mnt/sandbox/PPSA04609_000/lPHvxmpa49/common/lib
NOTIFY: Backport applied: PPSA04609
[MDBG] game error: PPSA04609 pid=91: signal: 11 (SIGSEGV)
[SceLncService] notifyAppCrash() ... SCE_SHELL_UTIL_ERROR_APPLICATION_CRASH
```

`signal 11` plus `SCE_SHELL_UTIL_ERROR_APPLICATION_CRASH` is a **game-process fault, not a mount failure**. PPR is fine; the package is fine. SMP is mounting a fakelib overlay into the game's `common/lib`:

```
libSceAmpr.sprx  libSceAmpr.prx  libSceAppContent.sprx
libSceGameUpdate.sprx  libSceNpEntitlementAccess.sprx
```

A native 13.60 title does not expect an A53 emulator and fake content/update libs inside its own lib directory, and faults as soon as they are there.

**Proof (30 seconds):** stop ShadowMountPlus, launch the title through Kraken, watch it survive.

```bash
curl -X POST http://<PS5-IP>:8097/api/launch/PPSA04609 -d '{}'   # 204
curl     http://<PS5-IP>:8097/api/state                            # "running": ["PPSA04609"]
```

If it runs without SMP, the package and the jailbreak are clean and the overlay is the suspect.

**Fix — exclude that title from the global fakelib:**

```ini
# /data/shadowmount/config.ini
[config]
version = 2
global_fakelib_exclude = PPSA04609
```

Two details that cost time if you get them wrong:

- The key **must be in `[config]`**. Put it in `[fakelib]` and SMP logs `unknown setting [fakelib] global_fakelib_exclude` and silently ignores it.
- Delete `/data/shadowmount/cache/<TITLE_ID>/fakelib` so SMP cannot reuse the overlay it already built. It rebuilds the cache on the next launch without the emulator files.

A healthy launch then looks like this — note `emulator_files=0` and **no** `common/lib` mount:

```
[FAKELIB] cache current for PPSA04609: global=yes emulator_files=0
[FAKELIB] using cache for PPSA04609: /data/shadowmount/cache/PPSA04609/fakelib
[FAKELIB] directory mounted for PPSA04609: /data -> /mnt/sandbox/PPSA04609_000/data
[GAME] started: PPSA04609 pid=115
```

The exclusion is per title, so `backport_fakelib=1` stays on for the games that actually need the overlay. If a second title shows the same signature, add another `global_fakelib_exclude` line.

**Do not** reach for a reinstall when you see this. The tell is that the game *executes* (splash, PlayGo start, save-data init) and only then faults — a DRM/PPR problem dies before the sandbox ever runs the binary.

---

## 11. Payload kit

In `payloads/` beside this file (checksums in `SHA256SUMS.txt`):

| File | Purpose |
|---|---|
| `kstuff-1.15-dr-test3-stable.elf` | A53/PPR kernel patch, 13.60 — the one in the autoload chain |
| `kstuff-test2a.elf` / `kstuff-test4.elf` | Fallbacks if a build misbehaves on this console |
| `pkg-manager_v1.5.1.elf` | LAN FPKG installer (`:8844`) |
| `kraken-mount.elf` | Mount engine + `/api/launch` (`:8097`) |
| `a53_ppr_install_fast.elf` | Standalone PPR selector/patcher (`--status`, `--install`) |

Recovery kit, re-downloaded 2026-12-14 into `payloads/recovery/` (checksums in `SHA256SUMS-recovery.txt`):

| File | Version | Purpose |
|---|---|---|
| `kstuff-1.15-dr-test3-stable.elf` | 1.15 test3 | same tested A53/PPR build |
| `shadowmountplus.elf` | 1.7beta12 | auto-mounter + backport redirects (`sha256 8755172e…`) |
| `pldmgr_v0.6.6.elf` | 0.6.6 | Payload Manager (`:8084`) |
| `webkit-autoloader-installer_v0.9.0.elf` | 0.9.0 | creates the offline WebKit Autoloader tile |
| `webkit-autoloader-host_v0.9.0.py` | 0.9.0 | PC-side installer host (needs root for DNS 53 / TLS 443) |
| `ftpsrv-ps5.elf` | 0.22 | FTP on `:2121` (`anonymous:anonymous`) |
| `pkg-manager_v1.5.1.elf` | 1.5.1 | LAN FPKG installer (`:8844`) |

Sources: EchoStretch/Drakmor Discord builds mirrored on GitHub (`m2k7m/Relapse-Exploit`, `bsk193/drakmor-kstuff-mirror`), `itsPLK/ps5-pkg-manager`, `quer3q/kraken-mount`.

---

## 12. After a factory reset — rebuild from zero (verified 2026-12-14)

A reset leaves the **firmware at 13.60** but wipes `/data` (payloads, `autoload.txt`, SMP config/cache), `/user` (games, saves, captures), the **WebKit Autoloader** tile and the browser cache. Everything below is the rebuild.

**State after the 2026-12-14 rebuild:** console at `<PS5_IP>`, offline autoloader v0.9.0 installed, Payload Manager 0.6.6 on `:8084`, ftpsrv on `:2121`, ShadowMountPlus on `:10101`, kstuff 1.15 loaded and **PPR verified active** (`Worker check passed: 74/74`, `state=1000`). `/data/ps5_autoloader` holds the 3-entry chain. `/user` is still empty — games need reinstalling.

### 12.1 First boot — before any network

1. Complete setup. **Skip PSN sign-in.**
2. Settings → System → System Software → **Update Settings**: turn **off** both *Download Update Files Automatically* and *Install Update Files Automatically*.
3. 14.00+ has no public chain. Do not use rest mode with the network connected until 12.2 confirms the update settings.

### 12.2 The public DNS is dead — the Mac DNS host works

`45.56.67.85` still returns **no A record** for `firmware.update.playstation.net` (so it still blocks updates), but it **no longer redirects the User's Guide**: on 2026-12-14 it resolved `manuals.playstation.net` to real Akamai addresses, and `example.com` resolved normally. That is why the public-DNS trick appears to do nothing.

The **Mac as DNS host** does work, provided it runs as root. `webkit-autoloader-host_v0.9.0.py` binds **UDP 53** and **TCP 443**, both privileged; a normal-user run binds nothing and the console times out. On this Mac it was started detached through `launchctl` with admin rights:

```bash
osascript -e 'do shell script "/bin/launchctl submit -l com.ps5.autoloaderhost \
  -o /tmp/ps5host.log -e /tmp/ps5host.err -- /usr/bin/python3 \
  ~/PS5-Jailbreak/payloads/recovery/webkit-autoloader-host_v0.9.0.py \
  --ip <MAC-IP> --dns-port 53 --https-port 443 --http-port 8080 --no-color" \
  with administrator privileges'
```

Confirm before touching the console:

```bash
dig +short @<MAC-IP> manuals.playstation.net A   # must return the Mac IP
curl -sk -o /dev/null -w '%{http_code}\n' https://<MAC-IP>/ -H 'Host: manuals.playstation.net'  # 200
```

### 12.3 Install the autoloader through the User's Guide

1. On the PS5: Settings → Network → Set Up Internet Connection → your connection → Advanced Settings → **DNS Settings: Manual** → Primary **<MAC-IP>**, secondary blank/0.0.0.0. The connection test fails by design (everything but the User Guide host is NXDOMAIN).
2. Settings → **Guide & Tips, Health & Safety, and Other Information** → **User's Guide**. The installer page opens directly — no address bar needed.
3. Follow the page. It runs the exploit and installs the **WebKit Autoloader** tile.
4. Reboot, launch **WebKit Autoloader** from the homescreen. With no `autoload.txt` it starts Payload Manager; the console is now jailbroken fully offline.
5. Stop the Mac host when done: `sudo launchctl remove com.ps5.autoloaderhost` (or reboot the Mac). The tile no longer needs it.

### 12.4 Install the offline autoloader (one time)

From the Mac:

```bash
cd ~/PS5-Jailbreak
./ps5send.py <PS5-IP> --probe
./ps5send.py <PS5-IP> payloads/recovery/webkit-autoloader-installer_v0.9.0.elf
```

The installer caches the Relapse page locally, creates the **WebKit Autoloader** tile and exits. **Reboot once.** From then on the tile runs Relapse fully offline — no host, no DNS, no internet.

### 12.5 Restore the payload chain

1. Launch **WebKit Autoloader** from the homescreen. With no `autoload.txt` it starts the bundled **Payload Manager 0.6.6** — confirm `http://<PS5-IP>:8084`.
2. Send the FTP server: `./ps5send.py <PS5-IP> payloads/recovery/ftpsrv-ps5.elf`
3. Rebuild the chain over FTP:

```bash
./ps5push.py <PS5-IP>
```

That uploads `kstuff115.elf` (1.15 test3), `shadowmountplus.elf` (1.7beta12) and `pldmgr.elf` (0.6.6) into `/data/ps5_autoloader`, and writes:

```
kstuff115.elf
!2000
shadowmountplus.elf
!2000
pldmgr.elf
```

4. Reboot, tap **WebKit Autoloader**. Order is now correct: offline Relapse → kstuff 1.15 (clean kernel) → SMP → PM.
5. Verify before installing anything:

```bash
./ps5 verify
./ps5 logs | grep -iE 'resident probe|Worker check|state=1000'
```

Expect `resident probe return=0x53`, `Worker check passed: 74/74`, `manager: state=1000`.

> If the initial Relapse run autoloaded its bundled kstuff before you could press R2, it does not matter: the reboot in 12.4 clears the kernel, and the tile's chain loads 1.15 first.

### 12.6 Reinstall games

`/user` is empty after the reset. Load PKG Manager (`./ps5send.py <PS5-IP> payloads/pkg-manager_v1.5.1.elf`), open `http://<PS5-IP>:8844`, Direct Install, base → update → DLC, keep the tab open. Verify over FTP (`anonymous:anonymous`, port 2121) that `/user/app/<TID>/app.pkg` and `/user/appmeta/<TID>/param.json` exist before launching.

### 12.7 If GitHub Pages is unreachable

Host the exploit locally — still no DNS:

```bash
git clone https://github.com/m2k7m/Relapse-Exploit
cd Relapse-Exploit && python3 serve.py      # binds 0.0.0.0:8000
ipconfig getifaddr en0                       # the script prints "localhost" on 10.x nets
```

Enter `http://<MAC-IP>:8000/` in the User's Guide address field. Alternatively run the autoloader host with `sudo` (it needs ports 53 and 443):

```bash
sudo python3 payloads/recovery/webkit-autoloader-host_v0.9.0.py --ip <MAC-IP>
```

Fallback if the exploit page itself is broken: `https://samtheruby.github.io/Relapse-Exploit-Plus/` — a self-contained offline bundle that adds a Media tile and copies payloads.

### 12.8 Do not

- Sign in to PSN while patched.
- Leave the console in rest mode with internet until the update settings are confirmed off.
- Load a second kstuff, or any 1.11 build (§1).

