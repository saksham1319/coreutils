# Prismio Coreutils

A port of GNU coreutils (`v9.12-73-g9c7cf20c3`) implemented in [Prismio](https://github.com/prismio-lang/prismio) (`0.4.0`), plus a small set of non-GNU POSIX extras.

## Status

`build.ums` defines **112 targets**:
- **105 GNU coreutils targets** (every non-SELinux GNU utility in coreutils 9.12; `[` is installed via `bracket` + `tools/install_bracket_alias.py`).
- **7 non-GNU extras**: `clear`, `file`, `find`, `grep`, `rev`, `which`, `xargs`.

Tracked GNU parity across all 107 GNU utilities (including SELinux-only `chcon` and `runcon`):
- **64 complete `[x]`** — verified against GNU coreutils 9.12 (`gnubin/` / C source where Homebrew omits a binary).
- **43 half done `[~]`** — built and passing differential/smoke tests, with missing advanced options or documented compiler/stdlib/platform limits (`chcon` and `runcon` are SELinux-only and unavailable on macOS).
- **0 pending `[ ]`**

See:
- [docs/PORT_CHECKLIST.md](docs/PORT_CHECKLIST.md) — per-utility parity status
- [docs/COMPILER_BLOCKERS.md](docs/COMPILER_BLOCKERS.md) — Prismio 0.4.0 compiler/stdlib seams and platform blockers
- [docs/PORT_STATUS.md](docs/PORT_STATUS.md) — historical notes

## Build

Requires Prismio `0.4.0`:

```sh
prismio build                       # release is the default
prismio build --profile debug       # debug information and overflow checks
prismio build yes wc sort           # build specific targets
```

Set `PRISMIO` explicitly when using a packaged compiler from another installation.

## Test

Run the full differential and regression test suite after a release build:

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
```

On macOS, differential tests compare against Homebrew GNU coreutils 9.12 at `/opt/homebrew/opt/coreutils/libexec/gnubin` when installed.

## Benchmarks

Workloads are defined in [bench/benchmarks.json](bench/benchmarks.json). Generated reports in `bench/results/` are gitignored; see [bench/README.md](bench/README.md).

```sh
prismio bench                       # or: python3 tools/bench.py
python3 tools/bench.py --command yes --runs 11
```

## License & Attribution

This project is licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). See [COPYING](COPYING) for the full license text and [AUTHORS](AUTHORS) for GNU coreutils upstream author attributions.
