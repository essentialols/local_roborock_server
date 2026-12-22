# a75 firmware package: container check, rootfs not extractable

```mermaid
flowchart LR
    A["Roborock cloud updatev2"] ==>|"offers 02.20.60"| B["/fw?version=02.20.60"]
    B ==> C["pearl_2060_fullos.b74af4b1...signed.pkg, 35.3 MB"]
    C ==> D{"Container"}
    D ==>|"entropy 7.99, no magic"| E["Opaque encrypted blob"]
    E ==> F["Extraction blocked, no key in repo"]
```

**Verdict: not extractable.** The a75 package downloaded fine and matches its MD5, but it is one opaque encrypted blob: no recognisable header, no filesystem magic, flat entropy across the whole file. No key, format spec or decrypt tool exists in the repo or the bot notes, and I did not guess one. None of the rootfs checks (sunxi_debug, /dev/mem, watchdog, wpa_supplicant, kernel, busybox, init permissions) could be run.

## Facts

| **Item** | **Value** |
|---|---|
| Cloud check | `GET /ota/firmware/6TWlOPxeLVBCCOhTHgdJXP/updatev2` returns version **02.20.60**, currentVersion 02.19.86, updatable true, releaseTime 2025-08-04 |
| Package lookup | `GET /user/devices/<duid>/fw?version=02.20.60` returns the CDN URL |
| URL | https://cdn.awsusor0.fds.api.mi-img.com/rriotpkg/a75/pearl_2060_fullos.b74af4b1cef98778eb18729452e8c532.signed.pkg |
| Size | 35,279,000 bytes (Content-Length and bytes on disk agree) |
| MD5 | b74af4b1cef98778eb18729452e8c532, equals the hash in the filename and the CDN Content-Md5 header |
| SHA-256 | 7c1d13344922b8609bec71bf9a0894df0dc59a68a689d8df6387a0360211ab17 |
| File type | `file` says data; first bytes 7072e375... (no known magic) |
| Entropy | 7.997 bits/byte over the first 64 KB; every 4 KB block is 7.95 to 7.96 except the final block (6.53) |
| Magic scan | gzip, bzip2 hits and a 4-zero run only match by chance inside random data; no squashfs (hsqs/sqsh), UBI, uImage, ELF, xz, zstd or lzma signature |
| Length | 35,279,000 = 8 mod 16, so the blob is not a plain AES-CBC multiple of the block size without an 8-byte prefix or footer |
| Tail | last bytes ...0ffae5 010706010707050701, low-entropy footer-like trailer, 4 to 5 bit entropy over the final 32 bytes |
| Tooling on this Mac | binwalk, unsquashfs and ubireader are not installed; no extraction attempted |

## Evidence paths

- Package: ~/roborock-local/evidence/2026-12-21/a75_firmware/pearl_2060_fullos.b74af4b1cef98778eb18729452e8c532.signed.pkg
- HTTP headers: ~/roborock-local/evidence/2026-12-21/a75_firmware/headers.txt (X-Xiaomi-Server-Side-Encryption: AES256, Last-Modified 2025-07-11)
- Cloud login reused from the server snapshot: /tmp/lrs/data/runtime/web_api_inventory_full_snapshot.json (user_data.rriot), duid 6TWlOPxeLVBCCOhTHgdJXP from the robotinfo data
- Prior notes: memory/a75-ota-signature-internals.md (no signature check known on a75), memory/a75-vendor-layer-bugs.md

## What a key or signature bypass would need

1. The decryption key and algorithm the robot uses for this package. The vendor note says AES-256-CBC plus RSA signature; neither the key, the IV derivation nor the header layout is in the repo, the notes or any community doc I have. The low-entropy trailer suggests a small unencrypted or signed footer (likely the RSA signature or metadata), which is the natural place to start if a key ever appears.
2. Without the vendor key, the only routes are extracting keys from the Roborock app or firmware tooling, or a FEL dump of the flash (memory/a75-fel-root-research.md), both blocked on teardown or missing a75 tooling.

## Next step

Ask the coordinator whether to try extracting the firmware key from the Roborock Android app (patcher directory already works with librrcodec.so) or leave the OTA layer as unverifiable without teardown. The container facts are recorded so the check can resume once a key or decrypted image exists.
