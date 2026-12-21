# Prismio Coreutils

A port of GNU coreutils (`v9.12-73-g9c7cf20c3`) implemented in [Prismio](https://github.com/prismio-lang/prismio) (`0.4.0`), plus a small set of non-GNU POSIX extras.

## Status

`build.ums` defines **114 targets**:
- **105 cross-platform GNU coreutils targets** (including `[` declared directly as `executable("[")`).
- **2 Linux-only SELinux targets** inside `linux { ... }`: `chcon`, `runcon` (automatically skipped on macOS/Windows).
- **7 non-GNU extras**: `clear`, `file`, `find`, `grep`, `rev`, `which`, `xargs`.

All 105 non-SELinux GNU coreutils utilities are ported and verified against GNU coreutils 9.12 on macOS.

## Build

Requires Prismio `0.4.0`:

```sh
prismio build                       # release is the default
prismio build --profile debug       # debug information and overflow checks
prismio build yes wc sort           # build specific targets
```

Set `PRISMIO` explicitly when using a packaged compiler from another installation.

## Test

Run the full differential and regression test suite:

```sh
prismio suite
```

On macOS, differential tests compare against Homebrew GNU coreutils 9.12 at `/opt/homebrew/opt/coreutils/libexec/gnubin` when installed.

## Release

Build and package a distributable archive (`dist/release/coreutils-<version>-<os>-<arch>.tar.gz` plus `.sha256`):

```sh
prismio release
prismio release --skip-build        # reuse existing .prismio/build/release
```

`prismio release` builds all host targets in release mode, generates `.1` man pages under `share/man/man1/` from `man/*.x` using `tools/help2man` (or system `help2man` if installed), and bundles everything with `LICENSE`, `AUTHORS`, and `README.md`.

## Benchmarks

Workloads are defined in [bench/benchmarks.json](bench/benchmarks.json). Generated reports in `bench/results/` are gitignored; see [bench/README.md](bench/README.md).

```sh
prismio bench                       # or: python3 tools/bench.py
python3 tools/bench.py --command yes --runs 11
```

## License & Attribution

This project is licensed under the **Apache License 2.0** (`Apache-2.0`). See [LICENSE](LICENSE) for the full license text and [AUTHORS](AUTHORS) for GNU coreutils upstream author attributions.
