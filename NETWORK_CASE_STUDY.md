# Atlas network case study

## Path 1: opening the web app

```mermaid
flowchart LR
    Browser[Browser on my laptop] --> Listen[SSH forward on laptop loopback]
    Listen -->|Encrypted SSH| SSH[SSH server on Linux]
    SSH --> Web[Atlas web app on Linux loopback]
    Web --> Login[Atlas login]
```

The browser connects to a port on my own laptop. SSH carries that traffic to the server, and the server's SSH daemon hands it to the web app on `127.0.0.1`. That way the app never has to listen on the LAN. Atlas still checks my login and session, because SSH only protects the connection, not the app.

## Path 2: the optional GPU helper

```mermaid
flowchart LR
    W[Windows gaming PC] -->|Starts SSH over the LAN| H[Linux SSH server]
    A[Atlas on Linux] --> P[Reverse-forward port on Linux loopback]
    P -->|Back through the same SSH connection| R[Helper on Windows loopback]
    R --> M[Local GPU]
```

Here the direction flips: Windows opens the SSH connection, but Atlas on Linux is the one sending requests. I turn the helper on and off at the PC, so gaming always gets the GPU when I want it.

An open tunnel isn't enough for Atlas to use it. The helper has to answer a fresh, authenticated readiness check with the right model and job type. If no helper is ready, normal chat runs on the Linux CPU instead. If the GPU connection drops in the middle of a reply, Atlas marks that reply as interrupted and waits for me to retry, instead of saving half an answer.

**Status:** the helper's code, readiness checks and offline tests are done. Running it on the real Windows GPU, cleanup after jobs, and an encrypted read-only network share for model files still need testing on the actual hardware.

## Troubleshooting checklist

How I would narrow down "I can't reach the app":

| What you see | First thing to check | Why |
|---|---|---|
| Browser says "connection refused" | Is the SSH forward actually listening on my laptop, on the address the browser uses (IPv4 vs IPv6)? | Tells a missing tunnel apart from an app problem. |
| SSH login works but the page won't load | On the server: is the app listening on loopback, on the port the forward points to? | SSH reaching the server and the forward reaching the app are two different connections. |
| The page asks me to log in | Atlas login and session settings. | The request already reached the app, so changing the bind won't help. |
| GPU tunnel is up but no GPU jobs run | Is the helper turned on at the PC, passing the readiness check, and allowed that job type? | A tunnel alone doesn't mean permission or free GPU capacity. |

On a Linux machine you manage, `ss -ltn` lists TCP listeners with numeric addresses. Check the one endpoint you care about rather than posting a full list of everything listening.

## Full benchmark

Same 244-token prompt, 64-token output limit, three successful runs per setting on the 2-core server. Five other attempts (17 in total) were stopped for resource pressure and are not included.

| Threads | Median tokens/s | Median model time | Median CPU |
|---:|---:|---:|---:|
| 1 | 4.06 | 30.55 s | 99.3% |
| 2 | 7.23 | 16.77 s | 194.1% |
| 3 | 8.06 | 16.50 s | 290.0% |
| 4 | 8.86 | 14.82 s | 378.0% |

Going from two threads to four saved about 2 seconds per reply but almost doubled CPU use, so I kept two. These numbers are CPU inference only; they say nothing about network speed, GPU performance or cloud cost.

## Reliability checks

- A finished message and its "completed" status are saved together in SQLite, so a crash can't leave a half-saved reply. In a real interrupted-reply test on a test database, zero partial messages were stored.
- The latest recorded run of the private Atlas test suite: 368 passed, 1 skipped.
- The listener checker in this repo has its own 8 tests.

## How this relates to cloud work

The same questions come up in the cloud: which service actually needs to accept traffic, how narrowly to expose it, how to tell a network problem from an app problem, and how to size a shared machine. Atlas is where I practised them at home; it is not a cloud deployment.
