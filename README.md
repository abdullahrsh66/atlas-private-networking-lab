# Atlas – private networking homelab

Atlas is my home infrastructure project: a self-hosted web service on a small Linux server (2 CPU cores, 8 GB RAM) that I can reach from my own devices without exposing it to the rest of the network. It runs a local AI companion, but this repo is about the **networking and infrastructure** side: service exposure, SSH tunnelling, troubleshooting and capacity planning.

## Network design

The web service binds only to loopback (`127.0.0.1`). Nothing on the LAN can connect to it directly. All access goes through SSH.

| Path | Who opens the SSH connection | Where the forwarded port listens | What else must pass |
|---|---|---|---|
| Owner access to the web app | My laptop → server (**local forward**) | Laptop loopback | Atlas login |
| Optional GPU worker | Windows gaming PC → server (**reverse forward**) | Server loopback | Turned on locally at the PC, plus a fresh authenticated readiness check |

**Local forward (owner access).** My laptop opens SSH to the server and listens on a local port. Traffic to that port is carried over SSH and delivered to the web app on the server's loopback. The app never needs a LAN-facing bind, and it still requires its own login, because SSH secures the connection, not the application.

**Reverse forward (GPU worker).** My Windows PC (RTX 3060 Ti) opens SSH *to* the server and publishes a port on the server's loopback. Atlas sends jobs to that port and they travel back through the tunnel to the worker on Windows loopback. The PC only makes an outbound connection, and the worker only runs when I enable it at the PC, so gaming keeps priority.

Status: the CPU path runs on its own. The worker's code and offline tests are complete; testing on the real Windows GPU is in progress.

Diagrams and the full benchmark: [NETWORK_CASE_STUDY.md](NETWORK_CASE_STUDY.md)

## Troubleshooting approach

How I narrow down "I can't reach the app", one layer at a time:

| Symptom | First check | What it rules in or out |
|---|---|---|
| Browser: "connection refused" | Is the SSH forward listening on my laptop, on the address family the browser uses (IPv4 vs IPv6)? | Missing tunnel vs. app problem |
| SSH login works, page won't load | On the server: is the app bound to loopback on the port the forward targets? (`ss -ltn`) | SSH to the host and forward to the app are separate connections |
| Page asks for login | Application login and session | Request reached HTTP; changing the bind won't help |
| Tunnel up, no GPU jobs | Worker enabled at the PC, readiness check passing, job type allowed | An open tunnel isn't permission or capacity |

## How this maps to cloud infrastructure

I built this at home, not in a cloud account, but the same design questions apply directly:

| In Atlas | Cloud equivalent |
|---|---|
| Service bound to loopback, no LAN exposure | Instance in a private subnet with no public IP |
| SSH local forward for owner access | Bastion host, AWS SSM port forwarding, Azure Bastion, GCP IAP TCP forwarding |
| Worker that only connects outbound (reverse tunnel) | Outbound-only agents (e.g. SSM Agent) that need no inbound rules |
| Checking for wildcard / LAN binds | Reviewing security groups / NSGs for `0.0.0.0/0` inbound rules |
| Fresh readiness check before sending jobs | Load balancer health checks, readiness probes |
| Choosing thread count on a shared host | Right-sizing an instance for CPU and cost |

## Lab: listener-policy checker

A common mistake is binding a service to `0.0.0.0`, `::` or a LAN address when it should be loopback-only. `check_bindings.py` reads a JSON list of planned listeners and flags anything that isn't loopback. Standard library only, no network access.

```sh
python3 -B check_bindings.py loopback.json
python3 -B check_bindings.py review.json
python3 -B -m unittest -v test_bindings
```

On Windows, use `py -3` instead of `python3`.

Output for `review.json`:

```text
REVIEW  chat-frontend  address=0.0.0.0 port=8000  (wildcard bind)
REVIEW  worker-control  address=:: port=8001  (wildcard bind)
REVIEW  private-lan-example  address=10.0.0.10 port=8002  (non-loopback interface)
```

Exit codes: `0` all loopback, `1` needs review, `2` invalid file. 8 unit tests cover IPv4 and IPv6 loopback, wildcards, LAN and documentation ranges, IPv4-mapped addresses, bad input and port limits.

It checks the *planned* configuration. On a live Linux host, `ss -ltn` shows what is actually listening.

## Capacity planning

The server is shared, so I measured before choosing a CPU thread count (same fixed workload, three successful runs per setting):

| Threads | Tokens/s (median) | CPU used (median) |
|---:|---:|---:|
| 1 | 4.06 | 99% |
| 2 | 7.23 | 194% |
| 3 | 8.06 | 290% |
| 4 | 8.86 | 378% |

(100% = one logical CPU.) Two threads gave ~78% more throughput than one while leaving headroom; four added only ~23% more on top of two but used nearly the whole machine. I chose two. Five other attempts were stopped for resource pressure.

## What I learned

- **"SSH works" doesn't mean the app works.** SSH login proves the connection to the host; the forward's target and the app's bind are separate checks.
- **The side that opens SSH isn't always the side that listens.** With a reverse forward, the port lives on the server even though Windows started the connection.
- **An open tunnel isn't "ready".** Health checks belong at the application level.
- **Measure before sizing.** More threads gave diminishing returns on a shared machine.

## How I built it

I did the infrastructure work myself:

- Installed and configured Ubuntu on the server
- Set up SSH: key authentication, server configuration and a restricted account
- Ran the local and reverse tunnels and debugged them when they failed
- Ran the CPU thread benchmarks and chose the setting

I also designed the network paths and set the privacy and resource requirements. AI coding assistants (mainly OpenAI Codex, and Claude) wrote the Python application code and its tests under my direction.

The full Atlas source stays private because it is tied to my home setup; this repo is the part I can share safely.

## Files

| File | What it is |
|---|---|
| `NETWORK_CASE_STUDY.md` | Diagrams, full benchmark, reliability checks |
| `check_bindings.py` | Listener-policy checker |
| `test_bindings.py` | Unit tests |
| `loopback.json`, `review.json` | Example inputs (made-up services and ports) |

## Limitations

Example data is invented. The checker reviews a planned configuration only; real reachability also depends on firewall rules, routes and live listeners. Atlas is a homelab, not a cloud deployment.
