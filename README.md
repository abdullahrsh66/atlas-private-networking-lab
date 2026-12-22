# Atlas: private networking homelab

Atlas is a project I run at home. It's a local AI assistant on a small Linux server, and the server isn't open to the network. I can only reach it through SSH tunnels from my own devices. This repo is about the networking and server side of Atlas, not the AI code.

## The setup

- **Server:** a laptop running Ubuntu, with 2 CPU cores and 8 GB RAM. It holds the models, the databases and everything Atlas saves.
- **GPU worker:** my gaming PC (Windows, RTX 3060 Ti). It's optional. I turn it on at the PC when I'm not gaming, and Atlas sends heavier jobs to it. Nothing is stored on it.
- **Access:** SSH with key login only, plus a restricted account for the worker. Tailscale is on the server so I can reach it from outside the house without opening ports on the router.

The web app listens on 127.0.0.1 only, so nothing on the LAN can connect to it directly.

## How traffic gets in

There are two paths, and they go in opposite directions.

1. **Me opening the app.** My laptop opens SSH to the server with a local forward (`ssh -L`). The browser talks to a port on my own laptop, SSH carries it to the server, and the server hands it to the app on loopback. The app still has its own login, because SSH protects the connection, not the app.
2. **The GPU worker.** Here the PC opens SSH to the server with a reverse forward (`ssh -R`). That puts a port on the server's loopback, and Atlas sends jobs into it. They go back through the same connection to the worker on the PC. The PC only ever makes an outbound connection.

If the worker is off or doesn't pass its readiness check, Atlas just runs on the server's CPU. So it works without the PC.

Diagrams and the full benchmark are in [NETWORK_CASE_STUDY.md](NETWORK_CASE_STUDY.md).

## Troubleshooting

When I can't reach the app, I check one layer at a time:

| What I see | What I check first |
|---|---|
| "Connection refused" in the browser | Is the forward listening on my laptop, and on IPv4 or IPv6? |
| SSH logs in but the page won't load | On the server, is the app bound to loopback on the port the forward points to? (`ss -ltn`) |
| The page asks me to log in | The tunnel is fine. This is the app's own login. |
| Tunnel is up but no GPU jobs run | Is the worker turned on at the PC and passing the readiness check? |

The main thing I learned here is that SSH logging in only proves I reached the server. The forward to the app is a separate connection and has to be checked on its own.

## Sizing the server

The server runs other things too, so I tested CPU thread counts before picking one. Same prompt, three runs each, median shown:

| Threads | Tokens/s | CPU used |
|---:|---:|---:|
| 1 | 4.06 | 99% |
| 2 | 7.23 | 194% |
| 3 | 8.06 | 290% |
| 4 | 8.86 | 378% |

Two threads was about 78% faster than one. Four was only about 23% faster than two but used almost the whole machine, so I went with two.

## How it relates to cloud

This isn't in a cloud account, but the ideas match what I studied in my cloud computing course:

- The app on loopback with no LAN access is like an instance in a private subnet with no public IP.
- The SSH local forward does the same job as a bastion host or AWS SSM port forwarding.
- The worker that only connects outbound is like an agent that needs no inbound rules.
- The readiness check is like a load balancer health check.
- Picking the thread count is like right-sizing an instance.

## Listener checker

A common mistake is binding a service to `0.0.0.0` or a LAN address when it should be loopback only. `check_bindings.py` reads a JSON list of planned listeners and flags anything that isn't loopback. It only uses the Python standard library.

```sh
python3 -B check_bindings.py loopback.json
python3 -B check_bindings.py review.json
python3 -B -m unittest -v test_bindings
```

On Windows, use `py -3` instead of `python3`. Exit code 0 means everything is loopback, 1 means something needs review, and 2 means the file is invalid.

It only checks a planned config. To see what's really listening on a Linux machine, use `ss -ltn`.

## What I did myself


- Installed and set up Ubuntu on the server
- Set up SSH: key login, the server config and the restricted account
- Ran the local and reverse tunnels and fixed them when they failed
- Ran the thread benchmarks and picked the setting
- Decided how the two network paths work and what stays private

## What I learned

- SSH working doesn't mean the app works.
- With a reverse forward, the side that starts SSH isn't the side that listens.
- An open tunnel isn't the same as ready. The check has to happen at the app level.
- Measure first, then pick the size.

## What's next

I'm moving the server to a home fiber connection soon, and I'll set up remote access again there.

## Notes

The full Atlas code stays private because it's tied to my home setup. The example files use made-up services and addresses. This is a homelab, not a cloud deployment.

| File | What it is |
|---|---|
| `NETWORK_CASE_STUDY.md` | Diagrams, full benchmark and reliability checks |
| `check_bindings.py` | Listener checker |
| `test_bindings.py` | Unit tests for the checker |
| `loopback.json`, `review.json` | Example inputs |
