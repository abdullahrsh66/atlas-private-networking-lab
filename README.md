# Atlas – private networking for a home AI server

Atlas is my personal homelab project. It runs a local AI companion on a small Linux server at home (2 CPU cores, 8 GB RAM). I had two goals:

1. **Keep it private.** Nobody else on my network should be able to reach the web app.
2. **Keep it light.** The server shares its CPU with other work, so Atlas can't take all of it.

This repo explains the networking side of how I did that, and includes a small Python tool you can run yourself.

## How I built it

I set the requirements, made the design decisions and decided what each stage had to pass before it counted as done. AI coding assistants (mainly OpenAI Codex, and Claude) wrote most of the code under my direction. The full Atlas source stays private because it is tied to my home setup; this repo is the part I can share safely.

## The two network paths

**1. Me opening the web app.** The app only listens on `127.0.0.1`, so nothing on the LAN can reach it directly. I open an SSH local forward from my laptop, browse to the forwarded port, and Atlas still asks me to log in.

**2. Borrowing my gaming PC's GPU (optional).** My Windows gaming PC has an RTX 3060 Ti. When I switch the helper on, the PC opens the SSH connection *to* the server and creates a reverse forward. The listening port then appears on the server's loopback, and Atlas sends jobs back through that tunnel. Gaming comes first: the helper only runs when I turn it on at the PC.

| Path | Who starts SSH | Where the forwarded port listens | What else must pass |
|---|---|---|---|
| Web app | My laptop → server | Laptop loopback | Atlas login |
| GPU helper | Gaming PC → server | Server loopback | Turned on locally at the PC, plus a fresh authenticated "ready" check |

The CPU path works on its own. The GPU helper's code and offline tests are done; testing it on the real Windows hardware is still in progress.

More detail, diagrams and a troubleshooting checklist: [NETWORK_CASE_STUDY.md](NETWORK_CASE_STUDY.md)

## Try it: listener checker

Binding a service to `0.0.0.0` or a LAN address when you meant loopback is an easy mistake. `check_bindings.py` reads a JSON list of planned listeners and flags anything that isn't loopback. It only uses the Python standard library and never touches the network.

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

Exit codes: `0` everything is loopback, `1` something needs review, `2` the file is invalid. The 8 unit tests cover IPv4 and IPv6, wildcards, bad input and port ranges.

The checker looks at what you *planned*, not what is actually running. On a real Linux host, `ss -ltn` shows the live TCP listeners.

## Picking a CPU thread count

I compared 1–4 inference threads on the same fixed prompt, with three successful runs for each setting:

| Threads | Tokens/s (median) | CPU used (median) |
|---:|---:|---:|
| 1 | 4.06 | 99% |
| 2 | 7.23 | 194% |
| 3 | 8.06 | 290% |
| 4 | 8.86 | 378% |

(100% = one logical CPU.) Four threads were fastest but used almost the whole machine. Two threads nearly doubled the speed of one while leaving room for everything else, so two is the default. Five other attempts were stopped because the server ran short on resources.

## What I learned

- **"SSH works" doesn't mean the app works.** A successful SSH login only proves the connection to the server. Where the forward points and what the app is bound to are separate things to check.
- **The side that starts SSH isn't always the side that listens.** For the GPU helper, Windows starts the connection, but the port it creates lives on the Linux server.
- **An open tunnel doesn't mean "ready".** Atlas only uses the GPU after a fresh, authenticated answer from the helper.
- **More threads isn't always better** on a machine that has other work to do.

## Files

| File | What it is |
|---|---|
| `NETWORK_CASE_STUDY.md` | Diagrams, troubleshooting checklist, full benchmark table |
| `check_bindings.py` | The listener checker |
| `test_bindings.py` | Its unit tests |
| `loopback.json`, `review.json` | Example inputs with made-up service names and ports |

## Limitations

The example data is invented, and the checker only reviews a planned configuration; real reachability also depends on firewall rules, routes and what is actually listening. Atlas is a homelab, not a cloud deployment.
