# Benchmarks

Each Prismio command is timed against the platform's own (`/bin`, `/usr/bin`) and, when Homebrew's `coreutils` is installed, GNU's `g<cmd>`.

```sh
prismio bench                       # or: python3 tools/bench.py
python3 tools/bench.py --command yes --runs 11
```

`benchmarks.json` defines each workload with:
- a shell pipeline containing `{cmd}` for the binary path,
- a `check` pipeline whose output must be byte-identical across implementations before timing,
- the bytes moved for throughput calculation.

Generated JSON and Markdown reports are written to `bench/results/` and are intentionally excluded from git via `.gitignore`.
