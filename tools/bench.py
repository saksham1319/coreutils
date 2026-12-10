#!/usr/bin/env python3
"""Benchmark the Prismio commands against the platform's own, and GNU's if present.

    python3 tools/bench.py                  # build, check, time every benchmark
    python3 tools/bench.py --command yes    # one command's benchmarks
    python3 tools/bench.py --only yes_words --runs 11
    python3 tools/bench.py --list

`bench/benchmarks.json` holds the workloads; adding a command's benchmarks is an
entry there and nothing here. Each implementation of a command is benchmarked
when it exists:

    prismio   .prismio/build/release/<cmd>, from a fresh `prismio build --release`
    native    the system's own, from /bin, /usr/bin, /sbin or /usr/sbin -- never a
              shell builtin, which `echo`, `printf`, `test` and `true` all are
    gnu       Homebrew's g<cmd> (`brew install coreutils`), when it is installed

A command is benchmarked only when its target is active in build.ums. A commented
target keeps the binary an older build left in .prismio/build/release, and timing
that would describe code that is no longer the source.

**Correctness first.** Every implementation runs the benchmark's `check`
pipeline, and its output is hashed. If the hashes differ the benchmark is not
timed and the run fails: a faster wrong answer is not a result.

**Timing.** Runs are interleaved -- each round runs every implementation once, in
an order that rotates -- so drift on the machine (thermal state, a background
job) lands on all of them alike. One unrecorded warm-up per implementation comes
first. Wall time is the median of the rounds; the CPU column is the user + system
time of the whole pipeline (the `head` that bounds it included), read from
getrusage of the children, because a wall-clock ratio alone hides an
implementation that is faster only by using more cores.

Results go to bench/results/results.json (raw samples, machine, compiler) and
bench/results/results.md (the table).
"""
import argparse
import hashlib
import json
import os
import platform
import re
import resource
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "bench"
RELEASE = ROOT / ".prismio" / "build" / "release"
SYSTEM_DIRS = ("/bin", "/usr/bin", "/sbin", "/usr/sbin")
SHELL = "/bin/sh"


def find_compiler(explicit):
    """The compiler tools/build_and_smoke.sh would use."""
    if explicit:
        return explicit
    if os.environ.get("PRISMIO"):
        return os.environ["PRISMIO"]
    sibling = ROOT.parent / "Prismio" / "prismio" / ".prismio" / "build" / "release" / "prismio"
    if sibling.is_file():
        return str(sibling)
    return "prismio"


def active_targets():
    """Target names build.ums builds: `executable("name")` on a line not commented out."""
    names = set()
    for line in (ROOT / "build.ums").read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("//"):
            continue
        match = re.search(r'executable\("([^"]+)"\)', line)
        if match:
            names.add(match.group(1))
    return names


def implementations(command):
    """(label, path) for each implementation of `command` that exists here."""
    found = [("prismio", str(RELEASE / command))]
    for directory in SYSTEM_DIRS:
        candidate = Path(directory) / command
        if candidate.is_file() and os.access(candidate, os.X_OK):
            found.append(("native", str(candidate)))
            break
    gnu = shutil.which("g" + command)
    if gnu:
        found.append(("gnu", gnu))
    return found


def shell_quote(path):
    return "'" + path.replace("'", "'\\''") + "'"


def expand(template, binary):
    return template.replace("{cmd}", shell_quote(binary)).replace(
        "{fixtures}", shell_quote(str(BENCH / "fixtures")))


def check_output(benchmark, impls):
    """{label: sha256} of each implementation's `check` output, and a problem or None."""
    digests = {}
    for label, binary in impls:
        run = subprocess.run([SHELL, "-c", expand(benchmark["check"], binary)],
                             capture_output=True)
        if run.returncode != 0:
            return digests, f"{label}: the check exited {run.returncode}: {run.stderr.decode(errors='replace')[:200]}"
        digests[label] = hashlib.sha256(run.stdout).hexdigest()
    if len(set(digests.values())) > 1:
        return digests, "outputs differ: " + ", ".join(f"{k} {v[:12]}" for k, v in digests.items())
    return digests, None


def time_once(command_line):
    """(wall seconds, pipeline CPU seconds, exit status) of one run."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter()
    run = subprocess.run([SHELL, "-c", command_line],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    wall = time.perf_counter() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return wall, cpu, run.returncode


def measure(benchmark, impls, runs):
    """{label: {"wall": [...], "cpu": [...]}} over `runs` interleaved rounds."""
    lines = {label: expand(benchmark["pipeline"], binary) for label, binary in impls}
    for label, _ in impls:
        time_once(lines[label])
    samples = {label: {"wall": [], "cpu": []} for label, _ in impls}
    order = [label for label, _ in impls]
    for round_index in range(runs):
        shift = round_index % len(order)
        for label in order[shift:] + order[:shift]:
            wall, cpu, status = time_once(lines[label])
            if status != 0:
                raise RuntimeError(f"{benchmark['name']} ({label}) exited {status}")
            samples[label]["wall"].append(wall)
            samples[label]["cpu"].append(cpu)
    return samples


def summarise(values):
    return {
        "median": statistics.median(values),
        "min": min(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
    }


def machine():
    info = {"system": platform.system(), "release": platform.release(),
            "machine": platform.machine(), "python": platform.python_version()}
    if sys.platform == "darwin":
        brand = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                               capture_output=True, text=True)
        info["cpu"] = brand.stdout.strip()
    return info


def compiler_version(compiler):
    run = subprocess.run([compiler, "--version"], capture_output=True, text=True,
                         env=dict(os.environ, PRISMIO_INTERNAL_HOSTED="1"))
    return run.stdout.strip().splitlines()[0] if run.returncode == 0 and run.stdout else "unknown"


def git_revision():
    run = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True)
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    return run.stdout.strip() + ("+dirty" if dirty else "") if run.returncode == 0 else "unknown"


def format_seconds(seconds):
    return f"{seconds * 1000:.1f} ms" if seconds < 1 else f"{seconds:.3f} s"


def report(results):
    """The table, as Markdown (also what the terminal shows)."""
    labels = ["prismio", "native", "gnu"]
    present = [l for l in labels if any(l in r["implementations"] for r in results)]
    head = ["benchmark"] + present + [f"prismio vs {l}" for l in present if l != "prismio"] + ["prismio throughput", "prismio CPU"]
    rows = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in results:
        impls = r["implementations"]
        cells = [r["name"]]
        for label in present:
            cells.append(format_seconds(impls[label]["wall"]["median"]) if label in impls else "—")
        mine = impls.get("prismio")
        for label in present:
            if label == "prismio":
                continue
            if mine and label in impls:
                cells.append(f"{mine['wall']['median'] / impls[label]['wall']['median']:.2f}×")
            else:
                cells.append("—")
        if mine and r["bytes"]:
            cells.append(f"{r['bytes'] / mine['wall']['median'] / 1e9:.2f} GB/s")
        else:
            cells.append("—")
        cells.append(format_seconds(mine["cpu"]["median"]) if mine else "—")
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description="Benchmark Prismio coreutils against native and GNU.")
    parser.add_argument("--prismio", help="compiler to build with (default: as tools/build_and_smoke.sh)")
    parser.add_argument("--runs", type=int, default=7, help="timed rounds per benchmark (default 7)")
    parser.add_argument("--only", action="append", default=[], help="run this benchmark (repeatable)")
    parser.add_argument("--command", action="append", default=[], help="run this command's benchmarks (repeatable)")
    parser.add_argument("--skip-build", action="store_true", help="time the binaries already built")
    parser.add_argument("--list", action="store_true", help="list the benchmarks and exit")
    args = parser.parse_args()

    manifest = json.loads((BENCH / "benchmarks.json").read_text(encoding="utf-8"))
    benchmarks = manifest["benchmarks"]
    if args.only:
        benchmarks = [b for b in benchmarks if b["name"] in args.only]
    if args.command:
        benchmarks = [b for b in benchmarks if b["command"] in args.command]
    if args.list:
        for b in benchmarks:
            print(f"{b['name']:<24} {b['command']:<10} {b.get('about', '')}")
        return 0
    if not benchmarks:
        print("no benchmark matched", file=sys.stderr)
        return 2

    compiler = find_compiler(args.prismio)
    if not args.skip_build:
        print(f"building with {compiler}")
        built = subprocess.run([compiler, "build", "--release"], cwd=ROOT,
                               env=dict(os.environ, PRISMIO_INTERNAL_HOSTED="1"))
        if built.returncode != 0:
            return built.returncode

    active = active_targets()
    results = []
    problems = []
    for benchmark in benchmarks:
        command = benchmark["command"]
        if command not in active:
            print(f"skip {benchmark['name']}: `{command}` is not an active target in build.ums")
            continue
        impls = [(l, p) for l, p in implementations(command) if Path(p).is_file()]
        if not any(l == "prismio" for l, _ in impls):
            problems.append(f"{benchmark['name']}: no Prismio binary at {RELEASE / command}")
            continue
        digests, problem = check_output(benchmark, impls)
        if problem:
            problems.append(f"{benchmark['name']}: {problem}")
            continue
        print(f"timing {benchmark['name']} ({', '.join(l for l, _ in impls)}), {args.runs} rounds")
        samples = measure(benchmark, impls, args.runs)
        results.append({
            "name": benchmark["name"],
            "command": command,
            "bytes": benchmark.get("bytes", 0),
            "check_sha256": digests["prismio"],
            "implementations": {
                label: {"path": path,
                        "wall": summarise(samples[label]["wall"]),
                        "cpu": summarise(samples[label]["cpu"]),
                        "samples": samples[label]}
                for label, path in impls
            },
        })

    if results:
        table = report(results)
        print()
        print(table)
        out = BENCH / "results"
        out.mkdir(exist_ok=True)
        meta = {"schema_version": 1, "date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "runs": args.runs, "machine": machine(),
                "compiler": compiler_version(compiler), "revision": git_revision()}
        (out / "results.json").write_text(
            json.dumps({**meta, "results": results}, indent=2) + "\n", encoding="utf-8")
        (out / "results.md").write_text(
            f"# Coreutils benchmarks\n\n{meta['date']} · {meta['machine'].get('cpu', meta['machine']['machine'])}"
            f" · {meta['compiler']} · {meta['revision']} · median of {args.runs} interleaved rounds\n\n"
            + table + "\n", encoding="utf-8")
        print(f"\nresults: {out / 'results.md'}")
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
