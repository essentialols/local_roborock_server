# 07 Local-only operation and supervision

The stack runs from `~/roborock-local`, not `/tmp`, so a reboot does not wipe the binaries. Both processes are launchd user agents with `KeepAlive` and `RunAtLoad`, so a crash or a kill is recovered without a shell.

## Files
- `~/roborock-local/repo` stack copy, venv included
- `~/roborock-local/broker.yaml` amqtt listener on 1883
- `~/roborock-local/wait-broker.sh` waits for 1883, then execs the server, so start order holds without a fixed sleep
- `~/Library/LaunchAgents/local.roborock.broker.plist`
- `~/Library/LaunchAgents/local.roborock.server.plist`
- logs stay in `/tmp/lrs/data/runtime/`

## Reload, exact commands
`launchctl bootout gui/501/local.roborock.broker` then the same for `.server`, then `launchctl bootstrap gui/501 ~/Library/LaunchAgents/local.roborock.<name>.plist`.

**Bootstrap fails with error 5 from the bot sandbox and succeeds from a real terminal.** Run it in an Orca terminal, not through codemode.

## Recovery proof
Kill each PID by exact number (`pkill` is forbidden). launchd restarts both within seconds and all three ports return. Measured: killed 99119 and 99125, came back as 1593 and 1735, LAN curl 200 immediately after.

## Name resolution
`api-rr.alenaingmar.dedyn.io` resolves to 192.168.4.21 via dnsmasq on h1 at 192.168.4.55, line 64 of `/srv/config/dnsmasq/dnsmasq.conf`, backup beside it. Recursion still works. The Mac reaches it by `/etc/hosts`; the cert is trusted in the system keychain and carries the right SANs.

## Open gap
The DHCP lease hands out 192.168.4.38 before 1.1.1.1, and .38 is a dead separate box. A phone on this SSID gets a broken resolver first. Fix is the eero DHCP DNS setting, or the phone wifi DNS set by hand to 192.168.4.55.