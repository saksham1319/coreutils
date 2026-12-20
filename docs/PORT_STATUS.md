# Prismio 0.3 port status

This is a migration inventory, not a claim of GNU compatibility. The GNU checkout
is a separate working tree and must be kept until each corresponding port has been
verified complete. A successful compile alone does not establish completeness.

## Confirmed missing compiler features

See [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md). Outdated APIs and unfinished
behavior are not classified as compiler blockers without a minimal reproducer.

## Migration audit

All 73 existing `.psm` sources compile as enabled targets with Prismio 0.3.0 on
macOS and Linux aarch64. They have been migrated from the old stdin and `Option`
APIs, and the existing smoke checks pass on macOS. This establishes build
compatibility, not feature completeness; the GNU source tree contains utilities
without corresponding Prismio sources as well.

### GNU utilities without a Prismio source

The GNU `src/local.mk` program list includes the following utilities with no
corresponding `.psm` source in this project. This inventory includes aliases;
`[` has a partial source named `bracket.psm`; the `bracket` build target also
installs a `[` executable using the workaround in
[COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md). The listed utilities are pending
work, not necessarily compiler blockers.

`arch`, `base32`, `basenc`, `chcon`, `chgrp`, `chroot`, `csplit`, `dd`, `dir`, `dircolors`, `factor`, `hostid`, `link`, `md5sum`, `mkfifo`, `mknod`, `mktemp`, `nice`, `nohup`, `numfmt`, `pathchk`, `pinky`, `pr`, `ptx`, `runcon`, `sha1sum`, `sha224sum`, `sha256sum`, `sha384sum`, `sha512sum`, `shred`, `stdbuf`, `stty`, `timeout`, `truncate`, `tsort`, `unlink`, `uptime`, `users`, `vdir`, `who`.

Named-file reads in `base64`, `cksum`, `cut`, `expand`, `fmt`, `fold`, `head`, `od`,
`shuf`, `sort`, `sum`, `tac`, `tail`, `unexpand`, `uniq`, and `wc` no longer
wait on stdin first. This is regression-tested on both hosts.

`true` and `false` recognize GNU's sole-argument `--help` and `--version`,
ignore other arguments, check output failures, and use the shared localization
module. English help and exit statuses are checked against GNU on macOS;
Windows and locale edge cases remain unverified.

`cat` now copies and formats arbitrary binary data, tracks line state across
files, handles GNU formatting flags and options after operands, and refuses to
copy a regular file to itself. GNU differential tests cover binary output,
help, and option errors on macOS; Linux regression tests pass. Platform and
error-handling edge cases remain unverified.

`wc` now counts binary data, multibyte characters, words and maximum display
width in one pass; it handles combined options, multiple files and the four
`--total` modes. It also ports GNU `wc.c`'s fast paths (`fstat`/`lseek` for
`-c` and single-byte `-m`, libc `memchr` for `-l`/`-lc`, inline ASCII loops
for single-byte and multibyte modes, and 256 KiB I/O buffers). On a 99.0 MB
file (`LC_ALL=C`, macOS), `-lwc`/`-w`/`-L` run at 1.33–1.40 GB/s (2.1–2.3×
faster than GNU 9.12), `-l` at 3.55 GB/s (1.11× GNU), and `-c`/`-m` at
2.7–3.0 ms (1.05–1.06× GNU). GNU option parsing, `--files0-from`, diagnostics
and output formatting edge cases remain incomplete.

`nproc` now reads Linux CPU affinity, uses platform-specific processor constants,
and supports basic `--all`, `--ignore`, and OpenMP overrides. CPU quotas,
complete option parsing, diagnostics, localization, and other edge cases remain.

### Shared CLI module and batch port (`echo`, `pwd`, `basename`, `dirname`, `whoami`, `logname`, `tty`)

Added `src/core/cli.psm` with shared stdout/byte writes, errno helpers,
GNU-style option/operand diagnostics, `resolveLongOption` prefix matching,
version/ancillary text, locale-aware `quoteArg`, and tty shell-escape quoting.

- `echo` now handles `-n`, `-e`, `-E` clusters, `POSIXLY_CORRECT`, exact sole
  `--help`/`--version`, raw byte escapes (`\a`, `\b`, `\c`, `\e`, `\f`, `\n`,
  `\r`, `\t`, `\v`, `\\`, `\0NNN`, `\1..\7`, `\xHH`), write-error checks, and
  shared localization.
- `pwd` now handles `-L`/`--logical`, `-P`/`--physical`, `POSIXLY_CORRECT`
  defaulting to `-L`, `$PWD` textual and inode validation, ignoring non-option
  arguments with GNU warning, growing `getcwd` buffers, write-error checks, and
  shared localization. GNU's `robust_getcwd` parent-walk fallback for unreadable
  ancestors or paths beyond `getcwd` limits remains unimplemented.
- `basename` and `dirname` now handle `-a`/`--multiple`, `-s`/`--suffix`
  (implying `-a`, stopping at first operand), `-z`/`--zero`, POSIX root and
  equal-suffix rules, tty shell-escape quoting (default vs `QUOTING_STYLE=literal`),
  operand/option diagnostics, write-error checks, and shared localization. Other
  `QUOTING_STYLE` values remain unimplemented.
- `whoami` now uses `geteuid()`, scans past operands unless `POSIXLY_CORRECT`
  is set, fixes the pre-existing `produce(free)` vs `produce(rt_free)` crash on
  `proc_user_name`, reports missing names and write errors, and uses shared
  localization.
- `logname` now calls libc `getlogin()` directly (matching POSIX and GNU's
  no-fallback requirement, avoiding `proc_login_name`'s `getpwuid` fallback and
  `produce(free)` crash), scans past operands unless `POSIXLY_CORRECT` is set,
  reports write errors, and uses shared localization.
- `tty` now handles `-s`/`--silent`/`--quiet`, calls libc `ttyname(0)`, and
  matches GNU exit statuses (`0` tty, `1` not a tty, `2` usage/extra operand,
  `3` write error, `4` `ttyname` error) with shared localization.

Differential tests against GNU coreutils 9.12 pass on macOS for these seven
utilities (`tests/test_echo.py`, `tests/test_pwd.py`,
`tests/test_basename_dirname.py`, `tests/test_whoami_logname_tty.py`). Linux
and Windows verification and additional locale/platform edge cases remain.

### `hostname`

Ported `src/hostname.psm` to GNU coreutils 9.12 behavior:
- Removed the crashing `fs_hostname` (`produce(free)`) call and now calls libc
  `gethostname()` with a growing buffer (up to 64 KiB) to avoid the 255-byte cap.
- Calls libc `sethostname()` when given a single name operand and reports the OS
  error (`cannot set name to '<name>': <strerror>`) on failure.
- Handles `--help`, `--version`, unambiguous prefixes, `--`, `POSIXLY_CORRECT`
  operand scanning rules, extra-operand/option diagnostics, write-error checks,
  and shared `core.i18n` catalogs.
- Tests: `tests/test_hostname.py` (6/6 passing on macOS). Homebrew does not ship
  GNU `hostname`, so help/diagnostic text was verified against `gnu/coreutils/src/hostname.c`.
  Setting the hostname as root, Linux/Windows runs, and hostnames > 255 bytes remain unverified.

### `groups` and `id`

Added `src/core/identity.psm` with direct libc `getpwuid`, `getpwnam`, `getgrgid`,
`getgroups`, and `getgrouplist` helpers plus `formatGroup` and `formatGroupList`
(matching GNU's `group-list.c` ordering and deduplication).

- `groups` now prints group names for the current process or each specified
  username (`USER : group...`), handles `--help`, `--version`, `--`, option
  diagnostics, missing users (continuing and exiting `1`), write errors, and
  shared `core.i18n`. Removes the crashing `proc_groups` (`produce(free)`) call.
- `id` now handles `-a`, `-Z`/`--context` (reports SELinux-unavailable error),
  `-g`/`--group`, `-G`/`--groups`, `-n`/`--name`, `-r`/`--real`, `-u`/`--user`,
  `-z`/`--zero` (including double-NUL record termination for multi-user `-Gz`),
  multiple usernames and numeric UIDs, GNU option-combination diagnostics,
  write errors, and shared `core.i18n`. Removes the crashing `proc_user_name`
  (`produce(free)`) call.
- Tests: `tests/test_groups.py` (2/2) and `tests/test_id.py` (3/3) pass against
  GNU coreutils 9.12 on macOS. Note: on macOS, GNU's `id no_such_user` appends
  `: Invalid argument` due to Darwin `strtoumax` setting `EINVAL` inside gnulib;
  our port prints `id: 'no_such_user': no such user` cleanly.
- All five previously observed `produce(free)` runtime-seam crashes (`whoami`,
  `logname`, `hostname`, `groups`, `id`) are now resolved. Linux/Windows runs
  and SELinux/SMACK context support remain unverified/unimplemented.

## yes

The executable builds with 0.3.0 on macOS and Linux aarch64. The focused tests
cover buffer boundaries, 4,000 operands, long streams, options, write failures,
and SIGPIPE; on macOS they also compare help and diagnostics to GNU `yes`. On Linux, `strace` confirmed the splice path,
a forced `vmsplice` ENOSYS exercised the write fallback, and `/dev/full` returned
the expected error. The VM's system `yes` is uutils, so it was not used as a GNU
reference.

The port remains incomplete: Linux and macOS support GNU gettext catalogs for
usage, help links, version text, and option and write errors. Locale edge cases
and Windows localization remain. Set `COREUTILS_LOCALEDIR` to the catalog root when it
is not in the platform default location. Broader GNU compatibility still needs
verification. Keep `src/yes.c` in the GNU checkout
until those differences are resolved and verified.
