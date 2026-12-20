# 10. Runtime key (localkey) and the onboarding send, 2026-12-19

Follow-up to 08 (reach check) and 09 (DNS repoint). Question: where is the 16-hex runtime key asked for, and can onboarding be run from the Mac.

## Result in one line

There is no prompt for the key. It already exists, it is valid, the vacuum accepts it, and the onboarding packet cannot be delivered because the vacuum is not in hotspot mode.

## There is no key prompt

Checked docs/onboarding.md, start_onboarding.py, onboarding_shared.py, roborock_onboard.sh, ui.html, src/roborock_local_server/bundled_backend/shared/runtime_credentials.py.

- The only key-ish prompt block is `start_onboarding.py:465` (`prompt_for_config`), which asks the admin password (:468) and the Wi-Fi password (:471) through `_prompt_text` (:453). No 16-hex field.
- The GUI entry point `start_onboarding_gui.py:1140` serves `ui.html`, whose form fields are Wi-Fi SSID, password, stack server, timezone, country domain. No key field either.

## The key is a device credential, minted or seeded

- `runtime_credentials.py:387` mints 16 hex chars with `secrets.token_hex(8)` when a device is created blind.
- `runtime_credentials.py:291` `resolve_device_localkey` reads the stored one back; the field is `localkey` in `/tmp/lrs/data/runtime/runtime_credentials.json`.
- This device's entry already carries a 16-hex `localkey` with `local_key_source: inventory_seed`, seeded from `/tmp/lrs/data/runtime/web_api_inventory.json`. So no paste, no Bitwarden, nothing to invent.

## The key works

`LocalChannel(192.168.4.27, localkey, duid)` completes the 1.0 handshake in 0.02 s, every run: 5 of 5 (nc_try1-3.log, nc_final.log 2 of 2). Device answers HELLO (protocol 1, seq 1) and PING (protocol 3, seq 200001). Log: `evidence/2026-12-19/nc_final.log`.

## The vacuum does reach us

It sends its 1.0 beacon to UDP 58866 (payload 64 bytes, encrypted) from 192.168.4.27:44563; captured in `evidence/2026-12-19/beacon-payload.txt`. It also answers TCP 58867. So the network path is fine and the key step is settled.

## What blocks the onboarding send

`onboard_once` (`start_onboarding_gui.py:431`) sends the Wi-Fi and server packet as UDP to `CFGWIFI_HOST:CFGWIFI_PORT` (the vacuum's own hotspot address). That only answers while the vacuum is in AP mode:

- `192.168.8.1` is not routed (default via 192.168.4.1 on en0), 100% packet loss.
- UDP HELLO to 192.168.4.27:55559, 192.168.4.27:58867, 192.168.8.1:55559 and 192.168.8.1:58867 is silent. `evidence/2026-12-19/onboarding-send-attempt.txt`. Superseded for 58867 on 2026-12-20: the LAN control channel answers with the localkey, see [11](11-lan-control-channel-2026-12-20.md).

Second, separate finding: after the handshake, RPC and GENERAL requests (`get_status`, `get_network_info`) time out with no response frame at all (`v1_netinfo.log`, `rpc_netinfo.log`, `sniff_frames.py`). The channel is up and the device pings, but it answers no command. That is the state of a vacuum that has not been onboarded to a server: it will talk to a local client but has nothing to report until it knows where to report.

## Next blocker, exactly

Put the vacuum into hotspot/AP mode (no longer needed for the LAN route, see [11](11-lan-control-channel-2026-12-20.md)) (Wi-Fi reset: hold the dock button until it beeps, then join its AP from the Mac or let the server reach 192.168.8.1), then run the onboarding once with the stack server URL from `config.toml`. Until that happens the device stays pointed at the vendor cloud and `last_known` stays `known: false`.

Evidence directory: `~/roborock-local/evidence/2026-12-19/` (beacon payload, handshake logs, onboarding attempt, pcap).
