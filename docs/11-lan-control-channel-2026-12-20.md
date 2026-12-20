# 11. The LAN control channel on 58867, 2026-12-20

Follow-up to 10, which stopped at "UDP probes to 58867 were silent, onboarding is blocked on hotspot mode". That is no longer the state: the vacuum accepts a control connection over the LAN and answers RPCs on it with the runtime localkey that already exists. No hotspot, no 192.168.8.1.

## What works

TCP **58867** is the control channel. The library hard-codes the port at `roborock/devices/transport/local_channel.py:18` (`_PORT = 58867`) and connects there in `connect()` (same file, :190). The 16-character localkey from `runtime_credentials.json` is enough: the handshake negotiates protocol 1.0 and the device answers `CONNECT_OK`.

    roborock.devices.transport.local_channel DEBUG [******gdJXP] Decoded message: RoborockMessage(protocol=1, payload=None, seq=1, version=b'1.0', random=33, timestamp=1797731773)
    roborock.devices.transport.local_channel DEBUG [******gdJXP] Client 192.168.4.27 speaks the 1.0 protocol.
    CONNECT_OK protocol 1.0

Evidence: `evidence/2026-12-20/lan_hello_58867.log`, script `lan_hello_58867.py`. The device also answers plain TCP: `nc -z 192.168.4.27 58867` succeeds.

## The 58866 beacon is discovery only

The vacuum broadcasts an L01 frame to UDP 58866 every 5 s, 79 bytes, to 192.168.7.255 (`evidence/2026-12-20/after_rpc_capture.txt`). It is the library own discovery beacon, not a control channel: `broadcast_protocol.py:27` (`BROADCAST_TOKEN`), AES-GCM under a key derived from that token (:49), decoded into a `BroadcastMessage(duid, ip, version)` (:57). The listener binds 58866 in `discover()` (:75).

## What the RPC layer answers

`get_network_info` returns the full dict for empty params, `[{}]` and `[0]`: ssid `woofoo`, ip 192.168.4.27, bssid b4:b9:e6:82:e1:06, rssi -40 (`netinfo_shapes.log`, `recheck_shapes.log`). `get_status` and `get_prop` return the full status frame (`probe2.log`, `rpc_diag.log`). `app_get_wifi_list` returns the visible SSIDs. `set_fds_endpoint` takes one hostname string and answers `[ok]` (`fds_shapes.log`).

`set_server_host` answers "The method called is not recognized by the device" for the positional, dict, host-only and host-string shapes, including as the first call on a fresh connection (`recheck_shapes.log`, `ssh_first_call.log`). `method_sweep.log` has one older `[ok]` for `[{"host": "192.168.4.21", "port": 555}]`; treat the method as unconfirmed.

Setting the endpoint does not change `get_network_info` (`fds_before_after.log`, `set_server_host_proof.log`).

## What setting the endpoint triggers

After `set_fds_endpoint`, the device does the lookup itself and then dials what it resolved. It also rewrites the host: the value `api-rr.alenaingmar.dedyn.io:555` was queried as `confapi-rr.alenaingmar.dedyn.io.`, a `conf` prefix added in front of the name (`fg_capture.log`, captured on h1).

The port from the value is honoured: right after that query the device sent SYNs to `192.168.4.55:555` and kept retrying (`fg_capture.log`). It landed on 192.168.4.55 because `confapi-rr...` matches neither of the two entries for the bare name (lines 64-65, pointing at 192.168.4.21) and falls back to the broader wildcard `address=/alenaingmar.dedyn.io/192.168.4.55` on line 55 of `/srv/config/dnsmasq/dnsmasq.conf`.

No power cycle is needed for any of this. The queries and the SYN retries repeat on their own (`capture_after_fds.pcap`: `confhttps.` queried, NXDOMAIN from 192.168.4.55, then retried).

## What is still missing

One thing: the name has to resolve to 192.168.4.21, where the stack listens on 555 (open; 8881 also open; 443 not open). Today the conf-prefixed name resolves to 192.168.4.55, where nothing listens on 555.

The fix belongs in dnsmasq on h1 (`/srv/config/dnsmasq/dnsmasq.conf`): an `address=/confapi-rr.alenaingmar.dedyn.io/192.168.4.21` entry ahead of the wildcard, then a restart. Entries for `confhttps`, `api.io.mi.com` and `api-de.iot.mi.com` already exist (lines 66-69, added 2026-12-19). root@5.222.33.95 is venice-builder-1 and runs no dnsmasq.

The stack own docs say the endpoint carries `host:port` when the stack is not on 443 (`docs/onboarding.md:30`, :79), and that explicit ports are retained while a value without one uses 443 (`docs/camera.md:25`). The served certificate carries SANs `api-rr.alenaingmar.dedyn.io`, `api-roborock.local`, `api.io.mi.com` and `api-de.iot.mi.com`, so the name alone does not break TLS once routing is right.

## The pre-key is a hotspot-mode detail

`ssid_pre_key` (`onboarding_shared.py:21-27`) derives the last 16 characters of the hotspot SSID, here `uum-a75_miap1955` from model suffix `uum` and MAC tail `1955`. It is used only by the AP-mode send to 192.168.8.1:55559 (`start_onboarding_gui.py:47-48`, :440-442). UDP HELLO with that pre-key to 55559 and 58867 stays silent (`ssid_prekey_probe.py`). On the LAN route the localkey is what matters, not the pre-key.

## Reproduce

    cd ~/roborock-local/repo
    .venv/bin/python ~/roborock-local/evidence/2026-12-20/lan_hello_58867.py

The script reads the localkey out of `~/.project-state/roborock/lrs/data/runtime/runtime_credentials.json`, connects to 192.168.4.27:58867 and prints `CONNECT_OK protocol 1.0`. For the RPC probes use `recheck_shapes.py`, `netinfo_shapes.py` or `fds_shapes.py` in the same directory, the same way. For the DNS behaviour run `fds_dns_run.py` on the Mac and watch port 53 on h1 with tcpdump.

Evidence directory: `~/roborock-local/evidence/2026-12-20/` (handshake log, RPC shape logs, DNS pcaps, dnsmasq before/after).

## Device reaches the stack over HTTPS (2026-12-20 13:53)

With `confapi-rr.alenaingmar.dedyn.io` resolving to 192.168.4.21, `fds_set_host.py api-rr.alenaingmar.dedyn.io:555` over 58867 was answered ok and the vacuum immediately started using it:

- TLS to `https://192.168.4.21:555` succeeds with `Host: confapi-rr.alenaingmar.dedyn.io:555`.
- It requests `GET /device/cos_endpoint.bin` every 60 s from 192.168.4.27 (21:53:21Z, 21:54:21Z, 21:55:21Z, 21:56:21Z ...).
- The stack has no such route: it hits `catchall` and replies 200 `{"ok":true,"route":"/device/cos_endpoint.bin"}`.

The device stops there: no MQTT connection from 192.168.4.27 after 03:08Z (last log line was `TLSV1_ALERT_UNKNOWN_CA` before the routing fix), `get_device_last_known` returns `known:false`, and shadow_diff has no new entry. Next missing piece is a real `/device/cos_endpoint.bin` handler so the device gets past the endpoint discovery step.

No tcpdump was possible on en0 (no BPF permission); proof is the stack access log plus `remote=192.168.4.27:43248..43251` in `decompiled_http.jsonl`. Evidence: `~/roborock-local/evidence/2026-12-20/fds_20261220_result.md` and the `fds_20261220_*` files beside it.


## cos_endpoint handler (2026-12-20 15:44)

The device repeats `GET /device/cos_endpoint.bin` every 60 s with an empty body. No vendor capture of that endpoint exists on this Mac (flows.mitm, the pcaps and web_api_inventory.json have no match), so the answer follows the app's own areaServerMap in `routes/plugin/voice_pkg.py:32`: `cosHost` is the regional app host (`us-app.roborock.com`). Handler `routes/bootstrap/cos_endpoint.py` now answers 200 with `{"cosHost": "us-app.roborock.com", "cosPath": "", "newEndpoint": 1}`; the stack went through `launchctl kickstart local.roborock.server` at 15:41 and the device polls route `cos_endpoint` since 23:43:39Z. It still opens no MQTT connection and stays unknown on the stack.
