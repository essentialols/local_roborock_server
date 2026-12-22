# Roborock Q Revo a75 (pearl): root without opening the case + vendor-layer bug check

**Short answer: no teardown-free root on the a75.** Every documented path needs the case open: the FEL entry (TPA17 to GND) sits on the PCB underside, so it needs a full teardown. The no-teardown "scary FEL" (short eMMC DAT0 through the button holes) is only claimed for the S8 (a51) and S8 Pro Ultra (a70). Nothing public shows an a75 rooted without opening it, and no OTA or LAN route is documented.

## 1. FEL entry on the a75

| **Claim** | **Evidence** |
|---|---|
| a75 is covered by the R16 FEL method | DEF CON 31 talk slide 7 lists Q Revo (a75, 06/2023) with the `*` "tooling in preparation" footnote; slide 23 says the R16 FEL method "still works for all R16 based Roborock models (e.g. S7 Pro Ultra, Q7, etc.)" and needs teardown. https://dontvacuum.me/talks/DEFCON31/DEFCON31-vacuum-robots-final.pdf |
| Pin is TPA17 on the PCB underside | Valetudo rooting-essentials page (FEL section, "TPA17 to GND") for R16 NAND models. https://valetudo.cloud/pages/rooting-essentials/ |
| Under a cover or button hole on a75? | Not shown anywhere I found. The S8 howto (https://builder.dontvacuum.me/nextgen/roborock_s8.pdf) covers a51, a70, a46 only. DustBuilder lists no a75 pinout. |
| robotinfo.dev | https://robotinfo.dev/detail_roborock.vacuum.a75_0.html: root possible yes, method public no, complexity WIP, Valetudo support yes. No public pinout drawing. |

## 2. Exposed USB / OTG without teardown

No. The a75 has no external USB port. USB OTG on R16 boards is a PCB header. The BootROM FEL device only appears once the SoC is forced into FEL (TPA17 or flash-pin short), so a cable alone cannot enter it.

## 3. Toolchain

- **sunxi-tools / live image**: Giese ships a DustBuilder-generated image as a `sunxi-fel` payload (NAND variant for R16 NAND models), booted over USB OTG from a host, which patches rootfs in RAM and reboots. https://valetudo.cloud/pages/rooting-essentials/
- **Firmware enc + signed**: the format is encrypted and signed; the FEL image boots before the signed chain is enforced. For eMMC S8, the 2024 howto uses a custom **fastboot** image flashing `rootfs.img` / `system_b` to both slots; the builder injects `/mnt/reserve/_post_root.sh` run each boot; a factory reset deletes the hook files.
- **Does a75's enc+signed chain block a patched rootfs?** No public evidence of a post-2023 patch blocking it on R16. But nobody has published an a75 build, so it is untested rather than proven working.

## 4. No-teardown paths considered

| **Path** | **Status on a75** |
|---|---|
| eMMC DAT0 short under rubber cover | Only S8/S8PU. Talk slides 50-51: "All eMMC pins are accessible from the holes of the buttons" and "Applies to S8 and S8 Pro Ultra". Not claimed for a75. |
| UART header / hold "2" at power-on | Talk slide 53 mentions holding "2" for FEL via UART, but needs UART pads on the board (teardown). No a75 header photo found. |
| Accessible test point / button hole | Not documented on a75. |
| Over-OTA | No. Firmware is signed and encrypted. |
| LAN 58867 RPC | Not a root path in any source found. |

## 5. Community effort on a75

- robotinfo.dev verdict: "root possible y, method public n, complexity WIP", matching the "tooling in preparation" footnote from DEF CON 31.
- 2023 community reports said Q Revo "proved harder to root than anticipated".
- No a75 build in DustBuilder (https://builder.dontvacuum.me/), no public GitHub repo or fork with a working a75 root image, no a75 solution in Hypfer/Valetudo discussions.

## 6. Cross-model transfer (what ports over)

**(1) From other R16 Roborock models (S7/S8, DEF CON FEL pin and live image).** The FEL entry procedure is generic across all R16 Roborocks: force BootROM FEL (TPA17 to GND), then bootstrap a live `sunxi-fel` image over USB OTG that patches rootfs. That part transfers directly to a75. What does not transfer is the pin location: S8/S8PU use a back-side pin plus optional DAT0 short through the button holes, and those are a51/a70 board layouts. Porting means finding the a75 TPA17 pad (same idea, different board).

**(2) Does the a75 NAND change the pin trick vs S8 eMMC?** Yes, in two ways. The S8 "scary FEL" method relies on eMMC pins reachable through the button holes; the a75 uses raw NAND, so there is no eMMC DAT0 to short at all. And the NAND image format is UBI/SPI-NAND style (`sunxi-fel` NAND payload), not the eMMC fastboot `system_b` flow from the S8 2024 howto. So the a75 route is the older FEL live-image route, not the S8 fastboot route.

**(3) Do DustBuilder/Valetudo rootfs patch and firmware keys work across Roborock models, or is a75 unique?** The builder is model-keyed: each build uses that model's firmware and keys, and the S8 howto explicitly warns "Do not try to use the same generated firmware on multiple devices" and that wrong firmware can permanently damage the device. So a75 needs its own a75 build. Nothing shows the S8 image works on a75.

**(4) Concrete next step to import each:**
- R16 FEL flow: open the case, locate TPA17 on the a75 PCB underside (compare robotinfo.dev R16 pinout references and DEF CON slide 47-49 trace method), confirm continuity to GND.
- NAND image: ask Giese/DustBuilder for an a75 NAND build; until then there is no safe image.
- S8 scary-FEL flow: not portable to NAND; skip.
- Keep the a75 firmware dump as the backup before any write.

## 7. Vendor-layer bug classes and reachability on a75

Ranked by how far you get **without opening the case**:

| **Rank** | **Layer** | **Bug class** | **Reachable without teardown?** |
|---|---|---|---|
| 1 | Roborock app | RPC dispatch bugs on the LAN API (port 58867), OTA updater signature check | Yes, over the network. Already tracked on item 469. |
| 2 | HiSilicon Hi3881 Wi-Fi SDK | Driver / firmware CVEs in the shared Hi3881 stack | Yes, over Wi-Fi (malformed frames/scans), no case opening. |
| 3 | Allwinner R16 BSP | U-Boot, kernel, sunxi BROM/FEL handling, older BSP CVEs | Mostly no: BROM/FEL only after a hardware FEL entry (TPA17), so teardown first. Kernel/U-Boot CVEs need code execution on the device, which needs root first. |
| 4 | Hardware | Exposed test points, DAT0, UART | No without opening the case on a75 (see sections 1-4). |

**Notes per layer:**
- **Roborock app (RPC / OTA).** The 58867 RPC surface is the one network-reachable area. Any command injection or auth bypass there is worth more than a hardware pin because it needs no teardown. The OTA updater's signature check is the gate that would otherwise let an unsigned image in; it is the highest-value target, and every public source says the format is signed and encrypted, so no bypass is known.
- **Allwinner R16 BSP.** The BROM FEL bug (holding a pin to enter FEL) is by design, not a CVE; you still need physical access. U-Boot/kernel CVEs on this older BSP are plausible but need an execution primitive first. No a75-specific BSP CVE found.
- **HiSilicon Hi3881 Wi-Fi SDK.** This chip is used across many devices, so any driver/firmware CVE there is a candidate no-teardown entry (Wi-Fi is always on). I found no published a75-specific Hi3881 CVE; treat it as an open lead, not a known path.
- **Hardware.** Nothing exposed on a75. See the ranked table in section 4.

## How we would actually do it (if we open the case)

```bash
# host side, once the a75 is in FEL (TPA17 to GND, power on)
sunxi-fel version
sunxi-fel -l                       # should list the Allwinner R16 BootROM device
# load Giese's a75 live image (not public yet; requires an a75 DustBuilder build)
sunxi-fel uboot u-boot-sunxi-with-spl.bin
# the live image then patches rootfs and reboots into the patched system
```

No command here is safe to run on a75 today because no a75 image exists publicly.

## What is still unknown

- Exact a75 TPA17 pad location / artwork (not published).
- Whether any a75-specific firmware patch blocks the R16 FEL image (untested).
- Whether a75 has any UART header on the mainboard edge reachable without full teardown.
- Whether a NAND-side DAT0-style short exists under a cover (not claimed, not ruled out).
- Any 2024+ community attempt on a75 root.
- Any published Hi3881 driver/firmware CVE applicable to a75.
