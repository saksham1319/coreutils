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
`--total` modes. GNU option parsing, `--files0-from`, diagnostics and output
formatting edge cases remain incomplete.

`nproc` now reads Linux CPU affinity, uses platform-specific processor constants,
and supports basic `--all`, `--ignore`, and OpenMP overrides. CPU quotas,
complete option parsing, diagnostics, localization, and other edge cases remain.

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
