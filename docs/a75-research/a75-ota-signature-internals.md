# a75 OTA signature check internals

Verdict: the local server does no signature check at all, only MD5 from the file name in the cloud URL plus host and version rules. Whether the robot does an RSA/AES check on the package is unverified on a75: the repo has no firmware strings or community report of one, and only a245 downgrade acceptance is proven. Top weak point: the server hands the robot both the package bytes and the `file_md5` it should match, so tampering only fails if the robot has its own vendor signature check.

```mermaid
flowchart LR
    C["Roborock cloud"] ==>|"updatev2: version, updatable"| S["local server :555"]
    C ==>|"/fw?version: https URL with md5 in name"| S
    S ==>|"GET package, check md5 of URL"| C
    S ==>|"miIO.ota: app_url token, file_md5, proc dnld install"| V["vacuum a75"]
    V ==>|"GET /ota_test/token/name.pkg"| S
    V ==>|"protocol 203 version report"| S
```

## Chain of custody

1. Cloud: update check gives version/updatable; package lookup gives an https URL on a whitelisted Roborock/Mi CDN host, default port, no user, with the MD5 in the file name (`name.<32hex>.signed.pkg`). No version-to-hash map, no detached signature field.
2. Local server: whitelists the URL and redirects, downloads the file, checks `md5(file) == md5 in URL`, compares version to the robot-reported version (protocol 203), checks catalog MD5 and hardware folder on alternate-version installs.
3. Forward to robot: MQTT RPC `miIO.ota` with `mode: normal`, `install: 1`, `app_url` (token URL on the local server, 30 min TTL, reusable), `file_md5`, `proc: dnld install`. Robot fetches the bytes from us over HTTP.
4. Success check: server sees offline then idle, then waits up to 180 s for the robot to report the target version. That report is the robot's own claim, not a verified flash result.

## Checks and owners

| Check | Owner | Evidence |
|---|---|---|
| Package URL host, https, default port, no user, redirects | local server | `ota_dry_run.py:377,394` |
| MD5 is in the file name and matches downloaded bytes | local server | `ota_dry_run.py:472,490,501` |
| Version equals reported or offered | local server | `ota_dry_run.py:450` |
| Hardware folder / catalog MD5 on downgrade | local server | `ota_install.py:248` |
| Hawk signature on /ota/*, replay refused on upgrade POST | local server | `server.py:964,1413` |
| Payload signature (`.signed.pkg`, RSA or AES) | robot, unproven | filename only; no doc, string or report found |
| Anti-rollback | robot, absent on a245 | `firmware_updates.md` downgrade proven 02.35.52 to 02.33.48 |
| MD5 versus `file_md5` param | robot, assumed | server sets both; never observed refusing |
| Legal/state gate before flash | local server only | docked, idle, 20% battery, OTA state |

## Weak points ranked

1. Server signs nothing and supplies `file_md5` itself. Any package we serve with matching MD5 reaches the flash gate; rejection depends entirely on an undocumented robot signature check.
2. No anti-rollback on a245, a75 untested. Official older packages reinstall cleanly, so a vulnerable old build (if one exists) is reachable.
3. Cloud JSON is trusted for the package URL. Whoever holds the stored cloud login or MITMs the cloud call can pick any allowed-host URL, though still MD5-matched to its own name.
4. Reported version is unauthenticated robot input used for update offers and success. Spoofing protocol 203 can hide or fake an install outcome, not change flashed bytes.
5. Downgrade confirmation is a server-side JSON flag; any app session can downgrade when `allow_downgrade` is on.
6. Repeated-GET exception lets one app signature be reused within its age window on four read-only firmware paths; no state change, low impact.

## Top test: tampered payload acceptance

Goal: see whether a75 rejects bytes that differ from the cloud package while `file_md5` and the filename match the tampered file.

1. Read-only: fetch the a75 package URL via the admin catalog and record size and MD5.
2. Build a tampered copy: flip bytes in a non-boot region if one can be identified, recompute MD5, rename to `.signed.pkg` with the new hash.
3. Probe A (download only, no install): `miIO.ota` with `install: "0"`, `proc: "dnld"`, the tampered file and matching `file_md5`. If the robot downloads and returns to idle, it does no check at download.
4. Probe B (only if A passes): same file with `install: "1"`, docked, watching `get_ota_state`, the server HTTP hits and the protocol 203 version report. Refusal or failed state means a real signature check; reboot with the old version reported means no check or a check tested on payload only.
5. Revert: reinstall the official cloud package of the recorded version; confirm the reported version equals the original.

Constraint: step 4 can brick a75 if the tampered image passes no check. Run only with explicit OK, and keep the official package cached.
