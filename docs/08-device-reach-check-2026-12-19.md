# 08 Device reach check, 2026-12-19

Goal: with eero DHCP DNS now pointing at the h1 resolver (192.168.4.55), does the vacuum
(192.168.4.27, MAC b0:4a:39:b7:19:55) reach the local stack?

## Result: no. Two blockers, in this order.

### Blocker 1: the resolver answers an address nothing holds

```text
$ dig +short api-rr.alenaingmar.dedyn.io @192.168.4.55
192.168.4.21
$ ipconfig getifaddr en0
192.168.4.21
$ curl -o /dev/null -w '%{http_code}' -k https://192.168.4.21:555/ui   -> 000
$ curl -o /dev/null -w '%{http_code}' -k https://192.168.4.21:555/ui    -> 200
```

- dnsmasq line 64: `address=/api-rr.alenaingmar.dedyn.io/192.168.4.21`.
- No interface on this Mac carries .40 (`ifconfig` has only .21), and ARP for .40 is
  incomplete on both the Mac and h1.
- The Mac only reaches the stack because `/etc/hosts` line 35 also says .40 ... and the
  same .40 fails over TCP, so the hosts entry is stale as well. Working address is .21.
- Consequence for any client: DNS resolves, TCP to .40 gets nothing, no SYN-ACK, no TLS.
  The resolver alone cannot fix onboarding until .40 exists again.

Fix, either one: change the dnsmasq line to 192.168.4.21 and the hosts line with it, or
give the Mac .40 as a permanent alias/second address and keep DNS as is.

### Blocker 2: the device never asks DNS

75 s capture filtered to the device, non-broadcast traffic: **0 packets**. Broadcast only,
and the payload is the same every time:

```text
15:xx 192.168.4.27.35355 > 192.168.7.255.58866  UDP, length 79
      payload starts 31 2e 30 00  ("1.0"), then 0x0001/0x0002, 0x4050, 0x9100, 0x3f07,
      a 16-byte block and 0x12 0xdb / 0x3e 0x41 0x44 0xfe / 0xb4 0xff 0x57 0x97 0xde 0xf3 0xc3
```

- Destination 192.168.7.255:58866. Nothing on the Mac or h1 listens on 58866, and the
  repo source has no 58866/58867 handler, so this is the vendor's own discovery beacon,
  not our protocol.
- Device port scan: only 58867 open on the device.
- 40 s whole-LAN capture of port 53: 88 packets in / 62 out, sources were this Mac and
  other work (vault, proxies, OpenAI, Overleaf). **Zero packets from .27.**
- No connection attempt reached us: `192.168.4.27` appears 0 times in
  `/tmp/lrs/data/runtime/api_server.log` and 0 times in `mqtt_server.log`.
- 105 s broker capture (#, QoS 0): **0 messages**. `last_known` still
  `{"known":false}`.

So the device has not re-resolved since the DNS change. It caches its region answer from
boot (or still holds the old cloud answer) and only beacons on the LAN.

## What the device still needs, in order

1. A live target at the DNS answer. Point the dnsmasq line (and hosts line 35) at
   192.168.4.21, or give the Mac .40 as an alias. Then re-check with
   `curl -k https://api-rr.alenaingmar.dedyn.io/ui` from h1: it must return 200, not 000.
2. Power-cycle the vacuum (dock, hold power ~20 s) so it drops the cached region answer
   and asks the resolver again. Watch `sudo tcpdump -n -i any host 192.168.4.27 and port 53`
   on h1 for its first query, then `port 555 or port 8881` for the SYN.
3. The 16-hex runtime key still has to be pasted into the live prompt before onboarding
   can complete. Nothing in this run removes that step.
4. MQTT TLS is 8881, not 1883, and the region root advertises
   `mqtt_url ssl://...:8881`; the broker on 1883 is internal only. Check reachability on
   8881, not 1883, when traffic finally arrives.

## Evidence

`~/roborock-local/evidence/2026-12-19/`: `h1-dev27-broadcast-58866.pcap` (the 5 beacon
frames, 2884 bytes), `h1-dns-port53-40s.pcap` (whole-LAN DNS window, no .27 in it),
`reach-check.txt` (raw command output, 14 lines).

Captured from h1 over ssh (tcpdump, sudo -n) and on this Mac with paho-mqtt against
127.0.0.1:1883. Nothing on the phone.
