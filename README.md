# Atlas | Private networking for a self-hosted service

How do you give an owner access to a Linux application from another computer while keeping its web server bound to loopback? Atlas is my personal infrastructure project for exploring that question. It runs a local AI companion on a shared two-core, 8 GB host. I set the privacy, resource and acceptance requirements and used AI coding assistants during implementation.

**The network design has two different paths.** The owner reaches the private web application through an SSH local forward. A separately implemented optional compute worker uses a worker-initiated reverse forward. The Linux CPU path can operate independently. Windows GPU and encrypted remote-storage acceptance remain pending.

| Path | Who opens SSH? | Where does the forwarded port listen? | What still decides access? |
|---|---|---|---|
| Owner opens the private web UI | Owner's client → Linux host | Client loopback | SSH authenticates the connection; Atlas still requires application login. |
| Linux application requests optional compute | Windows worker → Linux host | Linux loopback | The Windows owner must enable the worker. Atlas checks a fresh, authenticated worker response and allowed job category. |

## Try the listener-policy lab

Why would a review flag a bind to a private LAN address? Devices on the LAN can potentially reach that interface. A loopback-only policy requires a narrower bind. This small Python program checks the **declared** IPv4/IPv6 listener addresses in a synthetic inventory. It runs offline with the standard library.

```sh
python3 -B check_bindings.py loopback.json
python3 -B check_bindings.py review.json
python3 -B -m unittest -v test_bindings
```

The first command reports two passes. The second flags both wildcard binds and the private LAN bind; its exit status is 1 by design. Invalid inventories exit 2. The eight unit tests cover both IP families, wildcards, ambiguous input and port validation. On Windows, use `py -3` in place of `python3`.

This example reviews a proposed configuration. Actual reachability also depends on the live listener, forwarding, routes, application authentication and firewall rules. The example uses invented names and ports and does not query or change any machine.

## Capacity decision

The private project compared one to four inference threads. Moving from one to two increased median decode throughput from **4.06 to 7.23 tokens/s** on the fixed CPU workload. Four threads reached **8.86 tokens/s** but consumed roughly **378% CPU** on a scale where one logical CPU is 100%. I chose two as the shared-host default.

[Network diagram, troubleshooting sequence and measurement details](NETWORK_CASE_STUDY.md)
