# a75 own bug hunt (2026-12-21)

Verdict: the live RPC surface answered normally until **18:00:02 PST**, then went silent for every method (including valid baselines) and has not recovered by 18:42. My own malformed-frame and string probes ran during that silence, so they prove the TCP port stays up and leaks no error text, not parser robustness. No injected command, path traversal, or type confusion was observed before the silence.

```mermaid
flowchart LR
  A["bounded port scan"] ==> B["only 58867 TCP answers"] ==> C["sweep RPC replies until 18:00"] ==> D["all RPC time out since"] ==> E["owner check, restart if needed"]
```

## Anomalies

| method | input | effect | severity |
|---|---|---|---|
| all RPC (get_status, get_version, get_network_info) | valid empty params after 18:00:02 PST | 8-12 s timeout, only empty proto 5/3 frames; TCP connect and ping still work, LAN relay logs TimeoutError since 18:36 | high (availability) |
| set_dnd_timer_actions | probe_dotdot "../../etc/passwd" at 18:00:02 | first timed-out call, every RPC call after it timed out | medium (trigger unproven) |
| sweep probe pass | 1,252 graded calls incl. app_start/stop/charge and garbage strings 17:47-18:24 | device stopped answering 2 min into the probe pass | medium |
| set_fds_endpoint, set_server_host, app_timezone, save_map, app_rename_room | int, 8 KB, ../, semicolon, newline, NUL | zero replies on my fresh connections, TCP alive, no visible state change | low |
| framing: truncated frame, length +100k/65535/0/4/max, bad CRC, garbage, trailing bytes | 58867 | no disconnect, no crash, no error text, only empty proto 5/3 frames | clean (availability only) |

## What was clean

- Listeners: 58867 TCP open; 80, 443, 5555, 55559, 8881, 8883 closed; 58866 is UDP beacon only.
- Param validation in the sweep is strict and verbose: code -10005/-10007 with messages like "Time is not an Number", "params does not contain any element", "action locked". No crash on any shape tried (obj, dict, string, int, 8 KB, ../, semicolon, newline).
- `cos_endpoint`: prior trials (newEndpoint string, cosPath "/", cosHost pearl bucket, cosHost injection domain) changed nothing and produced zero DNS lookups for the injected host. I confirmed the device still polls `/device/cos_endpoint.bin` from confapi-rr at 18:39, ~60 s cadence, empty body.
- No error text or stack trace leaked on any malformed input; every framing mutation left the socket answerable with a ping/hello frame.

## Cheap logic-error candidates seen in reads (unverified)

- `get_clean_motor_mode` returns mop_mode -1225146368 and distance_off 0 (looks like an uninitialised int).
- `get_dnd_timer` returns actions {"host": "error"} instead of a list.
- Several `app_set_*` return ["retry"] rather than ok/error.

## Next step (ranked)

1. Owner: check the vacuum in the app, then power-cycle at the dock if it stays silent (my constraints forbid reboot).
2. Once RPC answers again, rerun my ready scripts in order: `own_bug_hunt/malformed2.py` (framing), `jsonbody.py` (JSON types), `strings2.py` (string probes). Each uses one fresh connection per case so a parser wedge is attributable.
3. Re-run the sweep only with a cap and a valid get_status check between methods, to see whether any method wedges the device.
4. Then look at the three read-value oddities above.

Raw logs: `~/roborock-local/evidence/2026-12-21/own_bug_hunt/` (malformed2, jsonbody, strings, strings2, state_check2, recovery_probe2 jsonl/out).
