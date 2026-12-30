#!/usr/bin/env python3
"""Static file serving benchmark. Needs only Python 3.9+ and Docker.

  ./bench.py prepare   pull and build images, create the test files
  ./bench.py verify    check status, body and encoding of every server
  ./bench.py measure   run all rounds, append raw results to raw.jsonl
  ./bench.py report    write results.json and print a table
  ./bench.py clean     remove containers, network, volume and the images
                       that `prepare` added
  ./bench.py all       prepare, verify, measure and report
"""
import argparse, hashlib, io, json, os, platform, re, statistics, subprocess, sys, tarfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
P = "swsbench"                       # prefix of every Docker object we create
NET, VOL, PROBE, LOAD = f"{P}-net", f"{P}-files", f"{P}-probe", f"{P}-loadgen"
RAW, STATE = os.path.join(HERE, "raw.jsonl"), os.path.join(HERE, "state.json")

# CPU sets: server and load generator must not share a physical core (see
# /sys/devices/system/cpu/cpu*/topology/thread_siblings_list). The configs start
# 2 workers, so give the server 2 logical CPUs.
SERVER_CPUS = os.environ.get("SERVER_CPUS", "0-1")
LOAD_CPUS = os.environ.get("LOAD_CPUS", "2-3")
PROBE_CPUS = os.environ.get("PROBE_CPUS", LOAD_CPUS)
LOAD_THREADS, CONNECTIONS = int(os.environ.get("LOAD_THREADS", "2")), 128
MEMORY, NOFILE = "512m", "65536:65536"
WARMUP, WINDOW, ROUNDS = 1, 5, 5
NOISY = 0.10                         # (max - min) / median that triggers reruns
EXTRA_ROUNDS = 2
BATCH = 3                            # servers measured between two hook calls

ALPINE = "alpine:3.25.1"
OLS = "/usr/local/lsws/conf"
SERVERS = {
  "sws-v3": dict(name="SWS v3 (beta)", image="joseluisq/static-web-server:3.0.0-beta.7",
    conf={"sws-v3.toml": "/etc/sws.toml"}, args=["-w", "/etc/sws.toml"], version=["/static-web-server", "-V"]),
  "sws-v3-defaults": dict(name="SWS v3 (beta), default headers", image="joseluisq/static-web-server:3.0.0-beta.7",
    conf={"sws-v3-defaults.toml": "/etc/sws.toml"}, args=["-w", "/etc/sws.toml"], version=["/static-web-server", "-V"]),
  "sws-v2": dict(name="SWS v2", image="joseluisq/static-web-server:2.44.4",
    conf={"sws-v2.toml": "/etc/sws.toml"}, args=["-w", "/etc/sws.toml"], version=["/static-web-server", "-V"]),
  "nginx": dict(name="nginx", image="nginx:1.30.9",
    conf={"nginx.conf": "/etc/nginx/nginx.conf"}, version=["nginx", "-v"]),
  "httpd": dict(name="Apache httpd", image="httpd:2.4.72",
    conf={"httpd.conf": "/usr/local/apache2/conf/httpd.conf"}, version=["httpd", "-v"]),
  "caddy": dict(name="Caddy", image="caddy:2.11.9",
    conf={"Caddyfile": "/etc/caddy/Caddyfile"}, version=["caddy", "version"]),
  "lighttpd": dict(name="lighttpd", image=f"{P}/lighttpd:1.4.85", build="lighttpd.Dockerfile",
    conf={"lighttpd.conf": "/etc/lighttpd/lighttpd.conf"}, version=["lighttpd", "-v"]),
  "ferron": dict(name="Ferron", image="ferronserver/ferron:2.8.1",
    conf={"ferron.kdl": "/etc/ferron.kdl"}, version=["/usr/sbin/ferron", "--version"]),
  "openlitespeed": dict(name="OpenLiteSpeed", image="litespeedtech/openlitespeed:1.9.6-lsphp85",
    conf={"openlitespeed.conf": f"{OLS}/httpd_config.conf", "openlitespeed-vhost.conf": f"{OLS}/bench-vhost.conf"},
    version=["/usr/local/lsws/bin/openlitespeed", "-v"], skip={"gzip"}),
  "darkhttpd": dict(name="darkhttpd", image=f"{P}/darkhttpd:1.17", build="darkhttpd.Dockerfile",
    args=["/public", "--port", "8080", "--log", "/dev/null"], version=["darkhttpd", "--help"], skip={"gzip"}),
}
SCENARIOS = {
  "small":  dict(path="/small.html", gzip=False),
  "medium": dict(path="/app.js", gzip=False),
  "gzip":   dict(path="/app.js", gzip=True),
}


def docker(*args, check=True, text=True, **kw):
    r = subprocess.run(["docker", *args], capture_output=True, text=text, **kw)
    if check and r.returncode:
        raise RuntimeError(f"docker {' '.join(args[:3])}...: {r.stderr}")
    return r.stdout if check else r

def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

# ---------------------------------------------------------------- test files
def make_files():
    """Deterministic: same bytes on every machine (fixed-seed, integer LCG)."""
    seed = [20240607]
    def rnd(n):
        seed[0] = (seed[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return (seed[0] >> 8) % n
    words = ("get set node item list view state event handler render update cache value index key map user "
             "session route path query result error parse format date time width height color style parent "
             "child root config option default token request response buffer stream filter sort merge").split()
    def ident(): return words[rnd(len(words))] + "".join(words[rnd(len(words))].title() for _ in range(rnd(3)))
    out = ["/* generated test asset */\n'use strict';\n"]
    size = len(out[0])
    while size < 100_000:
        a, b, c, d = ident(), ident(), ident(), ident()
        s = [f"export function {a}{rnd(997)}({b}, {c}) {{\n  const {d} = {b}.{ident()} || {rnd(100000)};\n",
             f"  if ({c} === '{ident()}' && {d} > {rnd(5000)}) {{\n    return {b}.{ident()}({d}, {{ {ident()}: {rnd(255)}, {ident()}: '{ident()}-{rnd(65536):x}' }});\n  }}\n",
             f"  for (let i = 0; i < {b}.length; i++) {{\n    {c}[i] = {ident()}({b}[i], {d} + {rnd(64)});\n  }}\n",
             f"  return {{ ...{c}, {ident()}: {d}, hash: '{rnd(2**22):x}{rnd(2**22):x}' }};\n}}\n\n"]
        s = s[0] + "".join(x for x in s[1:3] if rnd(3)) + s[3]
        out.append(s); size += len(s)
    js = "".join(out)[:99_999] + "\n"
    items = "".join(f'      <li><a href="/{w}/">{w.title()}</a> {words[(i * 7) % len(words)]} {words[(i * 5) % len(words)]}</li>\n'
                    for i, w in enumerate(words[:14]))
    html = ('<!doctype html>\n<html lang="en">\n  <head>\n    <meta charset="utf-8">\n    <title>Benchmark page</title>\n'
            '    <meta name="viewport" content="width=device-width, initial-scale=1">\n    <link rel="stylesheet" href="/style.css">\n'
            f'  </head>\n  <body>\n    <h1>Benchmark page</h1>\n    <ul>\n{items}    </ul>\n    <script src="/app.js"></script>\n  </body>\n</html>\n')
    return {"small.html": html.encode(), "app.js": js.encode()}

# ---------------------------------------------------------------- docker setup
def has_image(i): return docker("image", "inspect", i, check=False).returncode == 0

def prepare():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"added": []}
    def note(i):
        if i not in state["added"]: state["added"].append(i)
        json.dump(state, open(STATE, "w"), indent=1)
    for img in [ALPINE] + [s["image"] for s in SERVERS.values() if "build" not in s]:
        if not has_image(img):
            log("pull", img); docker("pull", "-q", img); note(img)
    builds = [(s["image"], s["build"]) for s in SERVERS.values() if "build" in s] + [(f"{P}/loadgen", "loadgen.Dockerfile")]
    for tag, f in builds:
        if not has_image(tag):
            log("build", tag); docker("build", "-q", "-t", tag, "-f", f"{HERE}/docker/{f}", f"{HERE}/docker"); note(tag)
    if docker("network", "inspect", NET, check=False).returncode: docker("network", "create", NET)
    docker("volume", "create", VOL)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for n, data in make_files().items():
            ti = tarfile.TarInfo(n); ti.size = len(data); ti.mode = 0o644; ti.mtime = 1_700_000_000
            t.addfile(ti, io.BytesIO(data))
    docker("run", "--rm", "-i", "-v", f"{VOL}:/public", ALPINE, "tar", "x", "-C", "/public", text=False, input=buf.getvalue())
    log("ready")

def helpers():
    for c in (PROBE, LOAD): docker("rm", "-f", "-v", c, check=False)
    # Reads cgroup counters and /proc/stat. Read-only view of the cgroup tree.
    docker("run", "-d", "--name", PROBE, "--cpuset-cpus", PROBE_CPUS, "--network", "none", "--cgroupns", "host",
           "-v", "/sys/fs/cgroup:/cg:ro", ALPINE, "sleep", "infinity")
    docker("run", "-d", "--name", LOAD, "--cpuset-cpus", LOAD_CPUS, "--network", NET, "--ulimit", f"nofile={NOFILE}",
           "-v", f"{HERE}/wrk-json.lua:/wrk-json.lua:ro", f"{P}/loadgen")

def start(key):
    s, c = SERVERS[key], f"{P}-{key}"
    docker("rm", "-f", "-v", c, check=False)
    mounts = [x for f, dst in s.get("conf", {}).items() for x in ("-v", f"{HERE}/configs/{f}:{dst}:ro")]
    cid = docker("run", "-d", "--name", c, "--network", NET, "--cpuset-cpus", SERVER_CPUS, "--memory", MEMORY,
                 "--memory-swap", MEMORY, "--ulimit", f"nofile={NOFILE}", "-v", f"{VOL}:/public:ro", *mounts,
                 s["image"], *s.get("args", [])).strip()
    # Wait for the port without sending an HTTP request.
    r = docker("exec", LOAD, "sh", "-c", f"for i in $(seq 100); do nc -z {c} 8080 && exit 0; sleep 0.1; done; exit 1", check=False)
    if r.returncode:
        raise RuntimeError(f"{key} did not start: " + docker("logs", c, check=False).stderr[-800:])
    cg = docker("exec", PROBE, "sh", "-c", f"find /cg -type d -name '*{cid}*' | head -1").strip()
    assert cg, "cgroup not found"
    return c, cg

def stop(key): docker("rm", "-f", "-v", f"{P}-{key}", check=False)

def probe(cg):
    """CPU time of the server cgroup, busy time per CPU, and memory."""
    o = docker("exec", PROBE, "sh", "-c", f"cat {cg}/cpu.stat; grep -E '^(anon|shmem|kernel|file) ' {cg}/memory.stat; grep ^cpu /proc/stat; sed 's/^/loadavg /' /proc/loadavg; "
               "cat /sys/devices/system/cpu/cpu0/thermal_throttle/package_throttle_count 2>/dev/null | sed 's/^/throttle /'; "
               "for z in /sys/class/thermal/thermal_zone*; do [ \"$(cat $z/type 2>/dev/null)\" = x86_pkg_temp ] && echo temp $(cat $z/temp); done; true")
    r, cpus = {}, {}
    for line in o.splitlines():
        f = line.split()
        if f[0].startswith("cpu") and f[0][3:].isdigit():
            v = list(map(int, f[1:9])); cpus[int(f[0][3:])] = (sum(v) - v[3] - v[4], sum(v))
        elif f[0] == "loadavg": r["loadavg"] = float(f[1])
        elif len(f) == 2: r[f[0]] = int(f[1])
    r["cpus"] = cpus
    return r

def baseline(rnd, seconds=5):
    """How busy the machine is before a round, without any load from us."""
    cat = lambda: [list(map(int, l.split()[1:9])) for l in docker("exec", PROBE, "grep", "^cpu[0-9]", "/proc/stat").splitlines()]
    a = cat(); time.sleep(seconds); b = cat()
    busy = [sum(y) - y[3] - y[4] - sum(x) + x[3] + x[4] for x, y in zip(a, b)]
    row = dict(baseline=True, round=rnd, busyPercentPerCpu=[round(v / seconds) for v in busy],
               loadavg=docker("exec", PROBE, "cat", "/proc/loadavg").split()[:3])
    with open(RAW, "a") as f: f.write(json.dumps(row) + "\n")
    log("idle machine, busy % per CPU", row["busyPercentPerCpu"], "load", row["loadavg"])

def cpu_list(spec):
    out = []
    for p in spec.split(","):
        a, _, b = p.partition("-"); out += range(int(a), int(b or a) + 1)
    return out

# ---------------------------------------------------------------- verify
def verify():
    arch = docker("info", "--format", "{{.Architecture}}").strip()
    want = {"x86_64": "amd64", "aarch64": "arm64"}.get(arch, arch)
    for s in SERVERS.values():
        got = docker("image", "inspect", s["image"], "--format", "{{.Architecture}}").strip()
        if got != want: sys.exit(f"{s['image']} is {got}, machine is {want}: would be emulated")
    print("machine and images:", want)
    helpers(); files, ok, info = make_files(), True, {}
    for key, s in SERVERS.items():
        c, _ = start(key); info[key] = {}
        for sc, spec in SCENARIOS.items():
            if sc in s.get("skip", ()): continue
            hdr = ["-H", "Accept-Encoding: gzip"] if spec["gzip"] else []
            url = f"http://{c}:8080{spec['path']}"
            for _ in range(3):  # a server may only compress after the first hits
                raw = docker("exec", LOAD, "curl", "-s", "--raw", "-D", "/tmp/h", "-o", "/tmp/b", *hdr, url, text=False)
            h = docker("exec", LOAD, "cat", "/tmp/h")
            body = docker("exec", LOAD, "curl", "-s", *hdr, "-w", "%{stderr}%{num_connects}", url, text=False)
            wire = len(body)
            if spec["gzip"]:
                import gzip; body = gzip.decompress(body)
            enc = [l.split(":", 1)[1].strip() for l in h.splitlines() if l.lower().startswith("content-encoding:")]
            good = (" 200" in h.splitlines()[0] and enc == (["gzip"] if spec["gzip"] else [])
                    and hashlib.sha256(body).digest() == hashlib.sha256(files[spec["path"][1:]]).digest())
            ok &= good
            info[key][sc] = dict(ok=good, bodyBytes=wire, headerBytes=len(h.encode()), headers=[l for l in h.splitlines()[1:] if l])
            print(f"{'ok  ' if good else 'FAIL'} {key:14} {sc:7} body={wire:6} headers={len(h):4} {', '.join(l.split(':')[0].lower() for l in h.splitlines()[1:] if l)}")
        stop(key)
    json.dump(info, open(f"{HERE}/verify.json", "w"), indent=1)
    if not ok: sys.exit("verification failed")

# ---------------------------------------------------------------- measure
def wrk(c, spec, seconds):
    hdr = ["-H", "Accept-Encoding: gzip"] if spec["gzip"] else []
    o = docker("exec", LOAD, "wrk", f"-t{LOAD_THREADS}", f"-c{CONNECTIONS}", f"-d{seconds}s", "--latency",
               "-s", "/wrk-json.lua", *hdr, f"http://{c}:8080{spec['path']}")
    return json.loads(o.split("JSON", 1)[1].splitlines()[0])

def run_server(key, scenarios, rnd):
    c, cg = start(key)
    try:
        time.sleep(2)
        idle = probe(cg)
        for sc in scenarios:
            spec = SCENARIOS[sc]
            wrk(c, spec, WARMUP)
            sampler = subprocess.Popen(["docker", "exec", PROBE, "sh", "-c",
                f"i=0; while [ $i -lt {WINDOW * 4 - 4} ]; do grep -E '^(anon|shmem) ' {cg}/memory.stat; sleep 0.25; i=$((i+1)); done"],
                stdout=subprocess.PIPE, text=True)
            a = probe(cg); r = wrk(c, spec, WINDOW); b = probe(cg)
            samples = [l.split() for l in sampler.communicate()[0].splitlines()]
            wall = r["durationUs"]
            def busy(ids): return round(sum((b["cpus"][i][0] - a["cpus"][i][0]) for i in ids) / 100 / (wall / 1e6) * 100)
            row = dict(round=rnd, server=key, scenario=sc, rps=r["requests"] / (wall / 1e6),
                       MBps=r["bytes"] / wall, p50Ms=r["p50Us"] / 1000, p99Ms=r["p99Us"] / 1000,
                       errors={k: v for k, v in r.items() if k.startswith("err") and v},
                       serverCgroupCpu=round((b["usage_usec"] - a["usage_usec"]) / wall * 100),
                       serverCpusBusy=busy(cpu_list(SERVER_CPUS)), loadCpusBusy=busy(cpu_list(LOAD_CPUS)),
                       peakAnon=max(int(v) for k, v in samples if k == "anon"),
                       peakShmem=max(int(v) for k, v in samples if k == "shmem"),
                       idleAnon=idle["anon"], idleShmem=idle["shmem"], loadavg=a["loadavg"],
                       packageTempC=b["temp"] // 1000 if "temp" in b else None,
                       throttleEvents=b["throttle"] - a["throttle"] if "throttle" in b else None)
            with open(RAW, "a") as f: f.write(json.dumps(row) + "\n")
            log(f"r{rnd} {key:14}{sc:7}{row['rps']:9.0f} rps p50 {row['p50Ms']:7.2f} p99 {row['p99Ms']:7.2f} ms "
                f"cpu cg {row['serverCgroupCpu']}% busy {row['serverCpusBusy']}% load {row['loadCpusBusy']}% anon {row['peakAnon'] / 2**20:.1f}M {row['errors'] or ''}")
    finally:
        stop(key)

def rows(base=False): return [r for r in map(json.loads, open(RAW)) if bool(r.get("baseline")) == base]

def cells(data):
    out = {}
    for r in data: out.setdefault((r["server"], r["scenario"]), []).append(r)
    return out

def spread(rs):
    v = [r["rps"] for r in rs]; return (max(v) - min(v)) / statistics.median(v)

def hook(name):
    """Optional shell commands around each batch, to pause other work on the machine."""
    if os.environ.get(name): subprocess.run(["sh", "-c", os.environ[name]], check=True)

def batches(jobs, rnd):
    for i in range(0, len(jobs), BATCH):
        hook("BENCH_BEFORE")
        try:
            for key, scs in jobs[i:i + BATCH]: run_server(key, scs, rnd)
        finally:
            hook("BENCH_AFTER")

def measure(only=None, rounds=ROUNDS):
    helpers()
    if not only and os.path.exists(RAW): os.rename(RAW, RAW + ".old")
    keys = only or list(SERVERS)
    for rnd in range(1, rounds + 1):
        k = (rnd - 1) * 3 % len(keys)          # rotate the order each round
        baseline(rnd)
        batches([(key, [s for s in SCENARIOS if s not in SERVERS[key].get("skip", ())])
                 for key in keys[k:] + keys[:k]], rnd)
    # Noisy cells get extra rounds. Extra runs are added, nothing is replaced.
    for x in range(1, EXTRA_ROUNDS + 1):
        noisy = {}
        for (key, sc), rs in cells(rows()).items():
            if spread(rs) > NOISY and len(rs) < rounds + EXTRA_ROUNDS: noisy.setdefault(key, []).append(sc)
        for key, scs in noisy.items(): log("rerun noisy", key, scs)
        batches(list(noisy.items()), rounds + x)
    for c in (PROBE, LOAD): docker("rm", "-f", "-v", c, check=False)

# ---------------------------------------------------------------- report
def image_info(img, built):
    """Compressed: layers as downloaded (registry manifest; for images built here,
    each layer compressed with gzip -6). Uncompressed: all files of the image."""
    ins = json.loads(docker("image", "inspect", img))[0]
    if built:
        import zlib
        p, compressed = subprocess.Popen(["docker", "save", img], stdout=subprocess.PIPE), 0
        with tarfile.open(fileobj=p.stdout, mode="r|") as t:
            for m in t:
                if not m.isfile() or m.size < 50_000: continue     # manifests and configs
                d = t.extractfile(m).read()
                compressed += len(d) if d[:2] == b"\x1f\x8b" else len(zlib.compress(d, 6))
        p.wait()
    else:
        man = json.loads(docker("manifest", "inspect", "-v", img))
        man = [m for m in (man if isinstance(man, list) else [man])
               if m["Descriptor"]["platform"]["os"] == "linux" and m["Descriptor"]["platform"]["architecture"] == ins["Architecture"]][0]
        compressed = sum(l["size"] for l in (man.get("OCIManifest") or man.get("SchemaV2Manifest"))["layers"])
    c = docker("create", img, "x").strip()
    e = subprocess.Popen(["docker", "export", c], stdout=subprocess.PIPE); n = 0
    with tarfile.open(fileobj=e.stdout, mode="r|") as t:
        for m in t: n += m.size if m.isfile() else 0
    e.wait(); docker("rm", "-v", c)
    return dict(digest=None if built else (ins.get("RepoDigests") or [None])[0], uncompressedBytes=n, compressedBytes=compressed)

def version(s):
    r = docker("run", "--rm", "--entrypoint", s["version"][0], s["image"], *s["version"][1:], check=False)
    lines = [l.strip() for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    return re.search(r"\d+\.\d+(\.\d+)?(-[\w.]+)?", "\n".join(lines)).group(0)

NOTES = [
    "Same settings on every server: access log off, no low keep-alive request cap, sendfile where the server has it (SWS has not), no cache of file contents in memory, 200 to 280 bytes of response headers.",
    "SWS runs without its default security and Cache-Control headers, as no other server here sends them. sws-v3-defaults is the same server with them.",
    "lighttpd keeps the file open between requests and only checks if it changed. It has no option to turn this off. All others open the file for every request.",
    "2 workers, threads or processes per server on 2 logical CPUs. Apache has 2 processes with 64 threads each. darkhttpd is single-threaded and can use only 1 of the 2 CPUs.",
    "gzip level 4 on every server: default of SWS, fixed in Ferron, set in nginx, Apache, Caddy and lighttpd. Compressed sizes are 27.5 to 28.6 KB.",
    "OpenLiteSpeed is not in the gzip scenario: it stores the compressed copy instead of compressing each request. darkhttpd has no compression.",
    "lighttpd and darkhttpd have no official image: Alpine 3.25.1 packages. nginx and httpd images are the default Debian ones, Alpine variants are smaller.",
    "Apache closes some keep-alive connections under this load (errRead). wrk reconnects. No server returned a non-2xx status.",
    "noisy: min-max spread above 10 percent of the median. loadGeneratorSaturated: wrk's CPUs were at least 95 percent busy, so the result is a lower bound.",
    "vsFirstServer: this server's requests per second divided by those of SWS v3 in the same round. Load of other programs hits both, so it is steadier than the absolute numbers.",
    "Ferron falls back to epoll because Docker's default seccomp profile blocks io_uring.",
]

def add_paired(out, data):
    """Compare every server with the first one, round by round."""
    for sc in SCENARIOS:
        by = {}
        for r in data:
            if r["scenario"] == sc: by.setdefault(r["server"], {}).setdefault(r["round"], r["rps"])
        base = by[next(iter(SERVERS))]
        for key, v in by.items():
            q = [v[n] / base[n] for n in v if n in base]
            out["servers"][key]["scenarios"][sc]["vsFirstServer"] = dict(median=round(statistics.median(q), 2),
                min=round(min(q), 2), max=round(max(q), 2), rounds=len(q), fasterIn=sum(x > 1 for x in q))

def report():
    data, out = rows(), {"servers": {}}
    v = json.loads(docker("version", "--format", "{{json .Server}}"))
    inf = json.loads(docker("info", "--format", "{{json .}}"))
    base = rows(base=True)
    out["environment"] = dict(machine=os.environ.get("MACHINE", platform.machine()), arch=inf["Architecture"], dockerVersion=v["Version"], kernel=v["KernelVersion"], dockerCpus=inf["NCPU"], dockerMemoryBytes=inf["MemTotal"],
        backgroundBusyPercent=round(statistics.mean(x for r in base for x in r["busyPercentPerCpu"])),
        loadavgBeforeRounds=[float(r["loadavg"][0]) for r in base],
        packageTempC=[min(t), max(t)] if (t := [r["packageTempC"] for r in data if r["packageTempC"]]) else None,
        throttleEvents=sum(r["throttleEvents"] or 0 for r in data), serverCpus=SERVER_CPUS, loadCpus=LOAD_CPUS, serverMemory=MEMORY,
        loadGenerator=dict(tool="wrk 4.2.0", threads=LOAD_THREADS, connections=CONNECTIONS, warmupSeconds=WARMUP, windowSeconds=WINDOW),
        files={n: dict(bytes=len(d), sha256=hashlib.sha256(d).hexdigest()) for n, d in make_files().items()})
    ver = json.load(open(f"{HERE}/verify.json"))
    for key, s in SERVERS.items():
        e = dict(name=s["name"], version=version(s), image=s["image"], **image_info(s["image"], "build" in s), scenarios={}, memory={})
        mine = [r for r in data if r["server"] == key]
        for sc in SCENARIOS:
            rs = [r for r in mine if r["scenario"] == sc]
            if not rs: e["scenarios"][sc] = None; continue
            med = lambda k: statistics.median(r[k] for r in rs)
            share = lambda k, cpus: min(100, round(med(k) / len(cpu_list(cpus))))
            errs = {}
            for r in rs:
                for k, n in r["errors"].items(): errs[k] = errs.get(k, 0) + n
            e["scenarios"][sc] = dict(rps=dict(median=round(med("rps")), min=round(min(r["rps"] for r in rs)), max=round(max(r["rps"] for r in rs))),
                runs=len(rs), spreadPercent=round(spread(rs) * 100, 1), p50Ms=round(med("p50Ms"), 3), p99Ms=round(med("p99Ms"), 3),
                megabytesPerSecond=round(med("MBps")), errors=errs,
                noisy=spread(rs) > NOISY, loadGeneratorSaturated=share("loadCpusBusy", LOAD_CPUS) >= 95, # percent of the whole CPU allotment, 0-100
                serverCpuPercent=share("serverCgroupCpu", SERVER_CPUS), serverCpusBusyPercent=share("serverCpusBusy", SERVER_CPUS),
                loadCpusBusyPercent=share("loadCpusBusy", LOAD_CPUS), runsRps=[round(r["rps"]) for r in rs],
                bodyBytes=ver[key][sc]["bodyBytes"], headerBytes=ver[key][sc]["headerBytes"])
        small = [r for r in mine if r["scenario"] == "small"]
        e["memory"] = dict(metric="cgroup v2 memory.stat 'anon' (no page cache); peak sampled every 0.25 s in the small scenario",
            idleAnonBytes=int(statistics.median(r["idleAnon"] for r in small)), peakAnonBytes=int(statistics.median(r["peakAnon"] for r in small)),
            peakAnonRangeBytes=[min(r["peakAnon"] for r in small), max(r["peakAnon"] for r in small)],
            idleShmemBytes=int(statistics.median(r["idleShmem"] for r in small)), peakShmemBytes=int(statistics.median(r["peakShmem"] for r in small)))
        out["servers"][key] = e
    add_paired(out, data); out["notes"] = NOTES
    json.dump(out, open(f"{HERE}/results.json", "w"), indent=2)
    for sc in SCENARIOS:
        print(f"\n{sc}")
        for key, e in sorted(out["servers"].items(), key=lambda x: -((x[1]["scenarios"][sc] or {"rps": {"median": 0}})["rps"]["median"])):
            c = e["scenarios"][sc]
            if c: print(f"  {e['name']:15}{c['rps']['median']:8} ({c['rps']['min']}-{c['rps']['max']}, {c['spreadPercent']}%, n={c['runs']}) p50 {c['p50Ms']} p99 {c['p99Ms']} cpu {c['serverCpuPercent']}/{c['serverCpusBusyPercent']}% load {c['loadCpusBusyPercent']}% err {c['errors']}")
    print("\nmemory idle/peak anon MiB (shmem), image MB uncompressed/compressed")
    for e in out["servers"].values():
        m = e["memory"]
        print(f"  {e['name']:15}{m['idleAnonBytes'] / 2**20:7.1f} {m['peakAnonBytes'] / 2**20:7.1f} ({m['peakShmemBytes'] / 2**20:.1f})  {e['uncompressedBytes'] / 1e6:8.1f} {(e['compressedBytes'] or 0) / 1e6:8.1f}  {e['version']}")

def clean():
    for c in [PROBE, LOAD] + [f"{P}-{k}" for k in SERVERS]: docker("rm", "-f", "-v", c, check=False)
    docker("network", "rm", NET, check=False); docker("volume", "rm", VOL, check=False)
    if os.path.exists(STATE):
        for i in json.load(open(STATE))["added"]: docker("image", "rm", i, check=False)
        os.remove(STATE)

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("cmd", choices="prepare verify measure report clean all".split())
    a.add_argument("--only", help="comma-separated server keys")
    a.add_argument("--rounds", type=int, default=ROUNDS)
    o = a.parse_args()
    for step in ("prepare", "verify", "measure", "report") if o.cmd == "all" else (o.cmd,):
        measure(o.only.split(",") if o.only else None, o.rounds) if step == "measure" else globals()[step]()
