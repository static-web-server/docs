# Static file serving benchmark

Compares Static Web Server (SWS) with other web servers on one job: sending
static files over HTTP/1.1. It needs Docker and Python 3.9 or newer.

```sh
# On a machine with at least 4 CPUs. Give the server and the load generator
# different physical cores, see
# /sys/devices/system/cpu/cpu*/topology/thread_siblings_list
export SERVER_CPUS=0,2 LOAD_CPUS=1,3 LOAD_THREADS=2
export MACHINE="CPU model, RAM, distribution"

./bench.py all      # about 30 minutes, writes results.json
./bench.py clean    # removes what it created and the images it pulled
```

`BENCH_BEFORE` and `BENCH_AFTER` can hold shell commands that run around every
batch of three servers, for example to pause other work on the machine.

The numbers on the website come from `results/linux-x86_64.json`.

## Method

- Official images with pinned versions, native architecture. lighttpd and
  darkhttpd have no official image, so they are the Alpine 3.25 packages.
- Every server gets the same 2 logical CPUs (`--cpuset-cpus`), 512 MB of memory,
  the same read-only volume with the test files, and 2 workers, threads or
  processes. Apache needs one thread per busy connection, so its 2 processes have
  64 threads each. darkhttpd has a single thread and cannot use the second CPU.
- `wrk` runs in a container on the same Docker network, on other CPUs, with 128
  keep-alive connections. No port is published.
- Every server does the same work with the same settings (see `configs/`):
  - access log off, and no low limit of requests per connection
  - 200 to 280 bytes of response headers. The security headers and `Cache-Control`
    of SWS are off, because no other server here sends them. `sws-v3-defaults` is
    the same server with them on.
  - no cache of files in memory: the file is opened or at least checked for every
    request. This turns off caches of OpenLiteSpeed and lighttpd. lighttpd still
    keeps the file open and only checks it, and has no option for that. The memory
    cache of SWS is off by default.
  - `sendfile` on where the server has it (SWS does not)
  - gzip at level 4, the default of SWS and the fixed level of Ferron. All results
    are 27.5 to 28.6 KB.
- 5 rounds. Each round starts a fresh container per server and measures each
  scenario for 5 s after 1 s of warm-up. The order of the servers rotates.
- If the slowest and fastest run of a cell differ by more than 10 % of the
  median, the cell gets up to 2 more runs. They are added, none is replaced.
- `verify` checks status, body (SHA-256) and `Content-Encoding` of every server.

| Scenario | Request |
| --- | --- |
| `small` | 1,096-byte HTML page, not compressed |
| `medium` | 100,000-byte JavaScript file, not compressed |
| `gzip` | the same JavaScript file, compressed for each request |

On Docker for macOS the CPUs are virtual: the system moves them between fast and
slow cores, so the results vary much more than on Linux.

OpenLiteSpeed is not in the `gzip` scenario because it compresses a static file
once and then sends the stored copy. darkhttpd has no compression.

Memory is `anon` from the cgroup's `memory.stat`: memory of the processes,
without the page cache. Shared memory is listed separately. Idle is 2 s after the
start; peak is sampled every 0.25 s during the `small` runs.

Image sizes: `compressedBytes` is the sum of the layers as downloaded,
`uncompressedBytes` the sum of all files in the image.

## Reading the results

- `vsFirstServer`: requests per second relative to SWS v3 in the same round. Use
  it to compare: load of other programs changes all servers of a round together.
  If the range includes 1.00, treat the two servers as equal.
- `noisy`: the runs differ by more than 10 %, so the absolute number is rough.
- `loadGeneratorSaturated`: wrk had no CPU left. The server may be faster than
  the number shows.
- `errors.errRead`: connections that the server closed and wrk opened again.
  Apache does this under this load.
- wrk sends the next request when the last one is answered, so the latencies are
  those of a server under full load, not of a normal day.
- Only HTTP/1.1 without TLS, two files, one connection count, all in the page
  cache. Other workloads can change the order.
- Docker's default seccomp profile blocks `io_uring`, so Ferron uses epoll.
