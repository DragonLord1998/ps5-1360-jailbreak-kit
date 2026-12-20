# Third-party notices

The ELF payloads and the WebKit Autoloader host script in this repository are
redistributed **unmodified** from their upstream authors. This repository
asserts no ownership or additional licence over them; each remains under the
licence stated in its own project. Follow the upstream links for source and
licence terms.

| File | Upstream project | Version / tag | Link |
|---|---|---|---|
| `payloads/recovery/webkit-autoloader-installer_v0.9.0.elf` | WebKit Autoloader (itsPLK) | v0.9.0 | https://github.com/itsPLK/ps5-webkit-autoloader |
| `tools/webkit-autoloader-host_v0.9.0.py` | WebKit Autoloader (itsPLK) | v0.9.0 | https://github.com/itsPLK/ps5-webkit-autoloader |
| `payloads/recovery/pldmgr_v0.6.6.elf` | Payload Manager (itsPLK) | v0.6.6 | https://github.com/itsPLK/ps5-payload-manager |
| `payloads/recovery/shadowmountplus.elf` | ShadowMountPlus (drakmor) | 1.7beta12 | https://github.com/drakmor/ShadowMountPlus |
| `payloads/recovery/ftpsrv-ps5.elf` | ftpsrv (ps5-payload-dev) | v0.22 | https://github.com/ps5-payload-dev/ftpsrv |
| `payloads/recovery/pkg-manager_v1.5.1.elf` | PKG Manager | 1.5.1 | https://github.com/itsPLK/ps5-pkg-manager |
| `payloads/recovery/kstuff-1.15-dr-test3-stable.elf` | kstuff — Drakmor build, mirror of EchoStretch's work | 1.15 test3 | https://github.com/bsk193/drakmor-kstuff-mirror |
| `payloads/extras/kstuff-test2a.elf`, `kstuff-test4.elf` | kstuff test builds | — | as above |
| `payloads/extras/kraken-mount.elf` | Kraken Mount | — | https://github.com/quer3q/kraken-mount |
| `payloads/extras/a53_ppr_install_fast.elf` | A53/PPR patcher | — | community build |

The **Relapse** exploit chain is not stored as a file here; it is bundled
inside the WebKit Autoloader 0.9.0 installer. Upstream:
https://github.com/m2k7m/Relapse-Exploit

`docs/RUNBOOK.md` and `docs/REPRODUCTION.md` are original write-ups for this
repository and are covered by the MIT licence, except where they quote the
commands and interfaces of the projects above.

If you are an upstream author and want a binary removed or re-credited, open
an issue on this repository.
