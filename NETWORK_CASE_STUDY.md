# Following a request through Atlas

## Owner access to the web application

```mermaid
flowchart LR
    Browser[Owner browser] --> Listen[SSH client loopback listener]
    Listen -->|Encrypted SSH connection| SSH[SSH server on Linux]
    SSH --> Web[Atlas Web on Linux loopback]
    Web --> Login[Owner session and application access checks]
```

The owner opens a browser on the same device that holds the client-side listening socket. The SSH client carries the stream to Linux, where the SSH server connects to the web application's loopback endpoint. This lets the application keep its host-only bind. Application login, session handling and origin checks still apply. The documented access path and the application's authenticated HTTP tests are separate pieces of evidence.

## Optional compute path

```mermaid
flowchart LR
    W[Windows controller] -->|Initiates LAN SSH| H[Linux SSH server]
    A[Atlas on Linux] --> P[Reverse-forward listener on Linux loopback]
    P -->|Over established SSH connection| R[Worker RPC on Windows loopback]
    R --> M[Local GPU runtime]
```

The party that opens SSH and the party that later requests computation are different. Windows controls ON/OFF locally. An open tunnel alone cannot advertise readiness: the worker must answer a fresh authenticated request with the approved model and capability. If no worker is ready before generation, ordinary chat may select the Linux CPU subject to its admission checks. If a GPU stream breaks midway, Atlas treats the exchange as interrupted and requires an explicit retry.

The worker protocol, readiness checks and negative tests exist in source. Native Windows GPU offload, cleanup and the proposed encrypted read-only SMB model path need separate hardware acceptance. A signed response from a paired process provides application evidence; hardware utilization must still be observed.

## How I would isolate a connection failure

| Symptom | Smallest useful check | What it tells you |
|---|---|---|
| Browser reports connection refused locally | Verify the client-side forwarded listener exists on the address and address family the browser uses. | Separates a missing local forward from an application-level denial. |
| SSH login succeeds but the page is unavailable | On the Linux host, inspect the web service's loopback bind and port. Verify the SSH forward targets that endpoint. | A successful SSH login checks the transport to the host; the application destination is an additional connection. |
| An HTTP response asks for authentication | Inspect the Atlas login/session path. | The request reached an HTTP endpoint. Widening the bind would not resolve application authentication. |
| Worker tunnel exists but compute is unavailable | Check local owner opt-in, fresh authenticated readiness, enabled category and resource admission. | An established tunnel proves neither permission to run a job nor usable GPU capacity. |

For a Linux machine you administer, `ss -ltn` is a read-only way to list TCP listeners with numeric addresses. Inspect the specific endpoint locally. Avoid publishing a machine-wide listener inventory.

## Capacity and reliability evidence

On the two-core host, the private project ran one 244-token prompt with a 64-token output limit, with three successful repetitions per thread setting. Of 17 attempts, five stopped for resource pressure. The measurements below describe the successful trials.

| Threads | Median decode tokens/s | Median model time | Median CPU |
|---:|---:|---:|---:|
| 1 | 4.06 | 30.55 s | 99.3% |
| 2 | 7.23 | 16.77 s | 194.1% |
| 3 | 8.06 | 16.50 s | 290.0% |
| 4 | 8.86 | 14.82 s | 378.0% |

Four threads saved a further 1.95 seconds of model time over two while almost doubling CPU use. Two suited the shared host better. These figures are CPU inference measurements. Network throughput, cloud cost savings and GPU performance were outside this benchmark.

For retry safety, a finished user/assistant exchange and its completion status commit together in SQLite. A real interrupted terminal generation added zero messages in its synthetic acceptance database. The latest recorded private Linux regression run had 368 passes and one skip. The portfolio's offline listener lab has a separate eight-test suite.

## Relevance to cloud roles

These decisions translate to service exposure, connectivity troubleshooting, separating transport from application authentication, and sizing shared compute. The implementation evidenced here is a Linux homelab. A cloud-provider deployment would need its own architecture, identity, cost and operational evidence.
