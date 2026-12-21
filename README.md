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

Latest run on macOS arm64 (`prismio bench --skip-build --runs 5`, median wall time against GNU coreutils 9.12; ratios < 1.00× mean Prismio is faster):

| Benchmark | Prismio | GNU 9.12 | vs GNU | Throughput |
|---|---:|---:|---:|---:|
| `yes_default` | 1.327 s | 4.858 s | 0.27× | 3.01 GB/s |
| `yes_words` | 1.504 s | 5.370 s | 0.28× | 2.66 GB/s |
| `yes_long_line` | 1.584 s | 1.569 s | 1.01× | 2.53 GB/s |
| `cat_32m` | 13.6 ms | 13.3 ms | 1.03× | 2.46 GB/s |
| `wc_lwc_32m` | 72.4 ms | 92.9 ms | 0.78× | 0.46 GB/s |
| `sort_100k` | 58.2 ms | 51.8 ms | 1.12× | — |
| `uniq_1m` | 115.9 ms | 80.8 ms | 1.43× | — |
| `cut_tsv_200k` | 31.8 ms | 39.3 ms | 0.81× | — |
| `tr_lower_32m` | 68.3 ms | 61.6 ms | 1.11× | 0.49 GB/s |
| `head_100k` | 18.4 ms | 25.7 ms | 0.71× | — |
| `tail_100k` | 16.8 ms | 26.8 ms | 0.63× | — |
| `base64_encode_4m` | 17.4 ms | 16.6 ms | 1.05× | 0.24 GB/s |
| `md5sum_32m` | 84.3 ms | 80.0 ms | 1.05× | 0.40 GB/s |
| `sha256sum_32m` | 34.7 ms | 36.7 ms | 0.95× | 0.97 GB/s |
| `cksum_32m` | 39.2 ms | 39.3 ms | 1.00× | 0.86 GB/s |
| `seq_1m` | 24.8 ms | 23.4 ms | 1.06× | — |
| `factor_range` | 136.3 ms | 87.3 ms | 1.56× | — |
| `tac_4m` | 28.2 ms | 15.3 ms | 1.84× | 0.15 GB/s |
| `nl_200k` | 47.8 ms | 62.1 ms | 0.77× | — |

## License & Attribution

This project is licensed under the **Apache License 2.0** (`Apache-2.0`). See [LICENSE](LICENSE) for the full license text and [AUTHORS](AUTHORS) for GNU coreutils upstream author attributions.
