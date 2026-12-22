# Roborock Q Revo a75 (pearl): vendor-layer bug sweep (HiSilicon Hi3881 and Allwinner R16 BSP)

```mermaid
flowchart LR
    A[Adjacent Wi-Fi station] ==>|beacons, probes, 4-way| B(HiSilicon Hi3881 firmware)
    B ==> C[proprietary hi3881.ko]
    C ==> D[Linux 3.4.x / wpa_supplicant]
    E[LAN 58867 RPC] ==>|item 469| F[app code exec]
    F ==>|local root| G[3.4 kernel LPE / sunxi-debug]
    H[FEL TPA17] ==>|teardown| I[BootROM root]
```

**Verdict, ranked by reachability without opening the case:**
1. Hi3881 Wi-Fi: reachable from any station in radio range (scanning or connected), but no published Hi3881/Hi3861 CVE or exploited bug exists (NVD keyword searches return 0).
2. Allwinner R16 BSP: kernel is the 14.04-era 3.4.x BSP (robotinfo, fetched). Known local-root CVEs are real but need an execution primitive first.
3. Roborock OTA: signed (RSA) + encrypted (AES-256-CBC), no bypass known.
4. Hardware: FEL / UART need teardown (see a75-fel-root-research.md).

## Candidate bugs

| **Candidate** | **Layer** | **Source** | **Reachable without teardown?** |
|---|---|---|---|
| Hi3881 driver/firmware CVEs | Hi3881 | NVD keyword `Hi3881`, `Hi3861`, `HiSilicon WiFi` all 0 results; GitHub repos are drivers only (themactep/wifi-hi3881, koendv/hi3861_notes) | Surface yes (SDIO, 802.11b/g/n STA), exploit no known |
| CVE-2022-25667 (ICMP redirect bypass in AP QoS NPU) | HiSilicon "Gigahome" AP chip, NOT Hi3881 | https://nvd.nist.gov/vuln/detail/CVE-2022-25667 | No: different chip family (router AP), a75 is a station |
| CVE-2023-24465 (Wi-Fi null-ptr crash) | OpenHarmony Wi-Fi, Hi3861-based boards | https://nvd.nist.gov/vuln/detail/CVE-2023-24465 | No: local attacker, DoS only, not Roborock stack |
| CVE-2019-16746 (kernel cfg80211 beacon length overflow) | Linux kernel up to 5.x | https://bugzilla.redhat.com/show_bug.cgi?id=1760306 | Unlikely: Hi3881 is a full-MAC offload, beacon parsing is in chip firmware, not cfg80211 |
| wpa_supplicant WPA3/EAP CVEs (CVE-2019-9494..9499) | hostap | https://www.kb.cert.org/vuls/id/871675 | No: need WPA3-SAE or EAP, home mesh uses WPA2-PSK |
| CVE-2016-10225 (sunxi-debug, "rootmydevice") | Allwinner 3.4 legacy kernel (H3, A83T, H8) | https://nvd.nist.gov/vuln/detail/CVE-2016-10225 | Local root only: needs a low-priv shell first. R16 not listed in CVE, presence unverified |
| sunxi-cir UAF, sunxi_divs_clk_setup etc (10 more NVD `sunxi`) | Linux sunxi drivers | https://services.nvd.nist.gov/rest/json/cves/2.0?keywordSearch=sunxi | No: local, mostly newer kernels; need /dev/input/rc or clock probe |
| OTA signature check | Roborock app | robotinfo: enc(AES-256-CBC), signed(RSA) | No bypass known; highest value if one exists |

## What is verified vs guess
- Verified (fetched): a75 specs, kernel "Ubuntu 14.04 (3.4.x)", WiFi Hi3881, 256M NAND, firmware enc+signed (robotinfo.dev detail page). NVD keyword counts 0 for Hi3881/Hi3861/HiSilicon WiFi; 11 results for `sunxi`. Hi3881 is an SDIO full-MAC 802.11b/g/n station chip with vendor driver hi3881.ko (OpenIPC issue 935, thingino PR 1921). S5 (same R16 family) runs U-Boot 2014-era sunxi with a key_detect break-in (Stoneface30 README).
- Guess / unverified: whether a75's 3.4.x kernel carries /proc/sunxi_debug (CVE-2016-10225 is scoped to H3/A83T/H8, R16 shares the 3.4 BSP); whether the Hi3881 firmware version in a75 (SPC021 or newer) has any frame-parsing bug. Neither has a published exploit.
- Cross-device: no exploited Hi3881 bug on any device. sunxi-debug was exploited on Allwinner TV boxes (local users), never remotely. R16 Roborocks were rooted only by teardown (FEL pin / UART).

## Top candidate and next step
**Top candidate: combine item 469 (a low-priv code exec over 58867 RPC) with a 3.4 BSP local-root CVE, since Wi-Fi and OTA offer no published exploit.**
1. From the a75 firmware dump already on disk (not a new download), extract the rootfs and run `grep -r sunxi_debug` and `ls /proc/sunxi_debug` strings, plus `cat /proc/version` if a shell is ever reached.
2. Check whether /dev/watchdog, /dev/mem, /dev/kmem are world-readable (busybox `ls -l /dev`), any of which is a 1-step root from a low-priv shell.
3. For the Wi-Fi path, only worth testing if a dump shows a wpa_supplicant version <= 2.7 and WPA3 enabled; otherwise skip.

## Not covered here
- 58867 RPC method surface: item 469. OTA signature internals: item 469 / a75-fel-root-research.md.
