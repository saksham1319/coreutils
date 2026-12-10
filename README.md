# Prismio Coreutils

This project is a growing POSIX/GNU-style command set implemented in Prismio.
The build enables 73 Prismio utilities. Many are partial ports and do not yet
provide full GNU behavior; see [port status](docs/PORT_STATUS.md).

Build the enabled commands with Prismio 0.3.0:

```sh
prismio build                       # release is the default
prismio build --profile debug       # debug information and overflow checks
```

Run the focused regression checks after a release build:

```sh
python3 tests/test_yes.py
python3 tests/test_cat.py
python3 tests/test_wc.py
python3 tests/test_true_false.py
python3 tests/test_nproc.py
python3 tests/test_file_input.py
```

Set `PRISMIO` explicitly when using a packaged compiler from another
installation.

## Benchmarks

Each command is timed against the platform's own (`/bin`, `/usr/bin`) and, when
Homebrew's `coreutils` is installed, GNU's `g<cmd>`:

```sh
prismio bench                       # or: python3 tools/bench.py
python3 tools/bench.py --command yes --runs 11
```

The workloads are `bench/benchmarks.json`: a shell pipeline with `{cmd}` where the
binary goes, a `check` pipeline whose output must be byte-identical across every
implementation before anything is timed, and the bytes moved for throughput. A new
command's benchmarks are entries there; the runner needs no change. Only commands
whose target is active in `build.ums` are benchmarked. Results land in
`bench/results/results.md` and `results.json` (raw samples, machine, compiler).

The implementations currently provide common no-option behavior and a small,
portable option subset. They do not yet claim full GNU compatibility:
recursive directory operations, complete symlink and metadata handling,
terminal column formatting, locale-aware dates, complete `wc` fields, and
environment enumeration require additional runtime APIs in Prismio.
`du` currently reports recursive byte totals rather than block-size or
human-readable GNU formatting.
