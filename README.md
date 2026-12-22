# Prismio Coreutils

A **GNU-compatible** implementation of coreutils (`v9.12-73-g9c7cf20c3` parity) written in [Prismio](https://github.com/prismio-lang/prismio) (`0.4.0`), with custom optimizations and a small set of POSIX extras.

## Status

`build.ums` defines **114 targets**:
- **105 cross-platform GNU-compatible targets** (including `[` declared directly as `executable("[")`).
- **2 Linux-only SELinux targets** inside `linux { ... }`: `chcon`, `runcon` (automatically skipped on macOS/Windows).
- **7 extras**: `clear`, `file`, `find`, `grep`, `rev`, `which`, `xargs`.

All 105 non-SELinux utilities pass differential verification against GNU coreutils 9.12 on macOS.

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

Latest run (`prismio bench --skip-build --runs 7`, median of 7 interleaved rounds, byte-identical output verified against GNU coreutils 9.12 before timing; ratios < 1.00× mean Prismio is faster — **19/19 match or beat GNU 9.12**):

> **Test environment:** Apple M5 (10 cores) · 16 GB RAM · macOS 27.3 (`arm64`) · `prismio 0.4.0` (`llvm 23.1.5`) · Homebrew `GNU coreutils 9.12` · 2026-12-22

| Benchmark | Prismio | GNU 9.12 | vs GNU | Throughput |
|---|---:|---:|---:|---:|
| `yes_default` | 1.972 s | 4.835 s | 0.41× | 2.03 GB/s |
| `yes_words` | 1.530 s | 5.853 s | 0.26× | 2.61 GB/s |
| `yes_long_line` | 1.653 s | 2.024 s | 0.82× | 2.42 GB/s |
| `cat_32m` | 13.3 ms | 14.0 ms | 0.95× | 2.53 GB/s |
| `wc_lwc_32m` | 86.8 ms | 101.9 ms | 0.85× | 0.39 GB/s |
| `sort_100k` | 53.0 ms | 57.2 ms | 0.93× | — |
| `uniq_1m` | 23.4 ms | 86.2 ms | 0.27× | — |
| `cut_tsv_200k` | 29.5 ms | 38.9 ms | 0.76× | — |
| `tr_lower_32m` | 32.5 ms | 51.2 ms | 0.63× | 1.03 GB/s |
| `head_100k` | 18.4 ms | 26.7 ms | 0.69× | — |
| `tail_100k` | 20.9 ms | 30.4 ms | 0.69× | — |
| `base64_encode_4m` | 15.9 ms | 21.2 ms | 0.75× | 0.26 GB/s |
| `md5sum_32m` | 97.9 ms | 98.3 ms | 1.00× | 0.34 GB/s |
| `sha256sum_32m` | 38.5 ms | 44.5 ms | 0.87× | 0.87 GB/s |
| `cksum_32m` | 51.7 ms | 55.7 ms | 0.93× | 0.65 GB/s |
| `seq_1m` | 22.0 ms | 34.2 ms | 0.64× | — |
| `factor_range` | 90.4 ms | 95.5 ms | 0.95× | — |
| `tac_4m` | 13.5 ms | 16.3 ms | 0.83× | 0.31 GB/s |
| `nl_200k` | 55.9 ms | 70.6 ms | 0.79× | — |

## License & Attribution

This project is licensed under the **Apache License 2.0** (`Apache-2.0`). See [LICENSE](LICENSE) for the full license text and [AUTHORS](AUTHORS) for GNU coreutils upstream author attributions.
