# Prismio Coreutils

A **GNU-compatible** implementation of coreutils (`v9.12-73-g9c7cf20c3` parity) written in [Prismio](https://github.com/prismio-lang/prismio) with custom optimizations and a small set of POSIX extras.

## Status

`build.ums` defines **115 targets**:
- **106 cross-platform GNU-compatible targets** (including `[` declared directly as `executable("[")`).
- **2 Linux-only SELinux targets** inside `linux { ... }`: `chcon`, `runcon` (automatically skipped on macOS/Windows).
- **7 extras**: `clear`, `file`, `find`, `grep`, `rev`, `which`, `xargs`.

The test suite compares the utilities' output, diagnostics and exit status with GNU coreutils 9.12, on macOS and on Linux (arm64). Help and version wording differ by design, the `dircolors` database is our own, and `b2sum` is tested against Python's `hashlib`.

Known differences from GNU: `env` and `printenv` print values as they are, where GNU 9.12 as released shell-quotes a listing (Homebrew's build does not); `who -a` lays its columns out differently; `df` has no `-a`, and on macOS also lists `/System/Volumes/Data`.

## Build

The project is Prismio only: there is no C in it. It needs Prismio `0.4.0`, which is not released yet, for `File` in `std.fs`, `process.userName` and `arm64 { }` / `x86_64 { }` blocks:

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

Differential tests need GNU coreutils 9.12. On macOS they use Homebrew's; elsewhere, point `COREUTILS_GNUBIN` at its `bin` directory. An older GNU disagrees about newer options and messages.

## Release

The `CI` workflow is started by hand (`gh workflow run ci.yml --ref main`). It builds, smoke tests and packages macOS arm64, Linux x64 and Linux arm64, and leaves one `coreutils-release` artifact holding all three archives and their checksums.

Build and package a distributable archive (`dist/release/coreutils-<version>-<os>-<arch>.tar.gz` plus `.sha256`):

```sh
prismio release
prismio release --skip-build        # reuse existing .prismio/build/release
```

`prismio release` builds all host targets in release mode, writes `.1` man pages under `share/man/man1/` from each tool's own `--help` (`tools/make_man.py`), and bundles everything with `LICENSE`, `AUTHORS`, and `README.md`.

## Benchmarks

Workloads are defined in [bench/benchmarks.json](bench/benchmarks.json). Generated reports in `bench/results/` are gitignored; see [bench/README.md](bench/README.md).

```sh
prismio bench                       # or: python3 tools/bench.py
python3 tools/bench.py --command yes --runs 11
```

Latest run (`python3 tools/bench.py --skip-build --runs 15`, median of 15 interleaved rounds, output checked against GNU coreutils 9.12 before timing; below 1.00× means Prismio is faster). Both sides are timed as built: the Prismio binaries contain no C of their own. **15 of 19 are at or below 1.00×**; `yes_long_line` and `factor_range` are 1.06×, `sort_100k` and `sha256sum_32m` 1.03×.

> **Test environment:** Apple M5 (10 cores) · 16 GB RAM · macOS 27.3 (`arm64`) · unreleased Prismio `0.4.0` · Homebrew `GNU coreutils 9.12` · 2026-12-22. The machine was heavily loaded (load average 50 to 100), so read differences of a few percent as noise.

| Benchmark | Prismio | GNU 9.12 | vs GNU | Throughput |
|---|---:|---:|---:|---:|
| `yes_default` | 2.027 s | 5.924 s | 0.34× | 1.97 GB/s |
| `yes_words` | 1.714 s | 5.367 s | 0.32× | 2.33 GB/s |
| `yes_long_line` | 2.059 s | 1.944 s | 1.06× | 1.94 GB/s |
| `cat_32m` | 10.7 ms | 12.9 ms | 0.83× | 3.14 GB/s |
| `wc_lwc_32m` | 103.1 ms | 114.8 ms | 0.90× | 0.33 GB/s |
| `sort_100k` | 68.7 ms | 66.7 ms | 1.03× | — |
| `uniq_1m` | 26.3 ms | 109.8 ms | 0.24× | — |
| `cut_tsv_200k` | 47.5 ms | 58.0 ms | 0.82× | — |
| `tr_lower_32m` | 47.1 ms | 78.0 ms | 0.60× | 0.71 GB/s |
| `head_100k` | 25.2 ms | 34.8 ms | 0.72× | — |
| `tail_100k` | 24.0 ms | 36.2 ms | 0.66× | — |
| `base64_encode_4m` | 18.4 ms | 23.6 ms | 0.78× | 0.23 GB/s |
| `md5sum_32m` | 87.4 ms | 90.1 ms | 0.97× | 0.38 GB/s |
| `sha256sum_32m` | 41.3 ms | 39.9 ms | 1.03× | 0.81 GB/s |
| `cksum_32m` | 42.9 ms | 48.8 ms | 0.88× | 0.78 GB/s |
| `seq_1m` | 12.5 ms | 26.0 ms | 0.48× | — |
| `factor_range` | 99.4 ms | 93.4 ms | 1.06× | — |
| `tac_4m` | 13.6 ms | 16.4 ms | 0.83× | 0.31 GB/s |
| `nl_200k` | 58.7 ms | 75.0 ms | 0.78× | — |

## License & Attribution

This project is licensed under the **Apache License 2.0** (`Apache-2.0`); see [LICENSE](LICENSE). Help text, version output, man pages, the `dircolors` database and the packaging tools are the project's own. The tools are built to behave like GNU coreutils and are tested against it, and [AUTHORS](AUTHORS) acknowledges the authors of those utilities. Diagnostics follow GNU's wording for compatibility and are still translated through an installed `coreutils.mo`; the help text is English only.
