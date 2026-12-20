# GNU Coreutils 9.12 Port Checklist

Single source of truth for the Prismio port against GNU coreutils `v9.12-73-g9c7cf20c3`.

Legend:
- `[x]` **complete** — matches GNU 9.12 behavior, options, diagnostics, exit codes, write-error checks, and `core.i18n`; verified by differential tests against GNU 9.12 (`gnubin/` / `g*` or C source when Homebrew omits the binary).
- `[~]` **half done** — ported partially or blocked by a documented Prismio language/runtime/stdlib limitation in [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md).
- `[ ]` **pending** — stub or not yet created.

## Existing GNU coreutils targets in `build.ums` (66)

### Complete (`[x]`)
- [x] `yes` (`src/yes.psm`, `tests/test_yes.py`) — fixed `scan_all = true` / `POSIXLY_CORRECT` option scanning; 4–5× faster than GNU on short lines; 2 Linux `strace` tests skip on macOS.
- [x] `true` (`src/true.psm`, `tests/test_true_false.py`)
- [x] `false` (`src/false.psm`, `tests/test_true_false.py`)
- [x] `echo` (`src/echo.psm`, `tests/test_echo.py`)
- [x] `basename` (`src/basename.psm`, `tests/test_basename_dirname.py`)
- [x] `dirname` (`src/dirname.psm`, `tests/test_basename_dirname.py`)
- [x] `whoami` (`src/whoami.psm`, `tests/test_whoami_logname_tty.py`)
- [x] `logname` (`src/logname.psm`, `tests/test_whoami_logname_tty.py`)
- [x] `tty` (`src/tty.psm`, `tests/test_whoami_logname_tty.py`)
- [x] `hostname` (`src/hostname.psm`, `tests/test_hostname.py`) — verified against `gnu/coreutils/src/hostname.c` (Homebrew omits `hostname`).
- [x] `groups` (`src/groups.psm`, `tests/test_groups.py`)
- [x] `id` (`src/id.psm`, `tests/test_id.py`) — note macOS gnulib quirk appends `: Invalid argument` on missing user.
- [x] `sync` (`src/sync.psm`, `tests/test_sync.py`)
- [x] `printenv` (`src/printenv.psm`, `tests/test_printenv.py`) — matches GNU 9.12 release (`--quoting-style` added in post-9.12 git HEAD).
- [x] `uname` (`src/uname.psm`, `tests/test_uname.py`) — includes `-A`/`--all-labeled` and macOS `UNAME_*` overrides.
- [x] `sleep` (`src/sleep.psm`, `tests/test_sleep.py`)
- [x] `rmdir` (`src/rmdir.psm`, `tests/test_rmdir.py`)
- [x] `readlink` (`src/readlink.psm`, `tests/test_readlink.py`)
- [x] `realpath` (`src/realpath.psm`, `tests/test_realpath.py`)
- [x] `mkdir` (`src/mkdir.psm`, `tests/test_mkdir_mkfifo.py`) — uses shared `src/core/mode.psm`; ignores `-Z`/`--context` when SELinux/SMACK unavailable.
- [x] `mkfifo` (`src/mkfifo.psm`, `tests/test_mkdir_mkfifo.py`) — added new target in `build.ums`.
- [x] `tee` (`src/tee.psm`, `tests/test_tee.py`) — fixed variadic `open()` ABI on macOS arm64.
- [x] `link` (`src/link.psm`, `tests/test_link_unlink_hostid_arch.py`) — added new target in `build.ums`.
- [x] `unlink` (`src/unlink.psm`, `tests/test_link_unlink_hostid_arch.py`) — added new target in `build.ums`.
- [x] `arch` (`src/arch.psm`, `tests/test_link_unlink_hostid_arch.py`) — added new target in `build.ums` (Homebrew omits GNU `arch`; verified against `uname.c`).
- [x] `hostid` (`src/hostid.psm`, `tests/test_link_unlink_hostid_arch.py`) — added new target in `build.ums` (Homebrew omits GNU `hostid`; verified against `hostid.c`).
- [x] `truncate` (`src/truncate.psm`, `tests/test_truncate_nice_nohup.py`) — added new target in `build.ums`.
- [x] `nice` (`src/nice.psm`, `tests/test_truncate_nice_nohup.py`) — added new target in `build.ums`.
- [x] `nohup` (`src/nohup.psm`, `tests/test_truncate_nice_nohup.py`) — added new target in `build.ums`.
- [x] `pathchk` (`src/pathchk.psm`, `tests/test_pathchk_mktemp.py`) — added new target in `build.ums`.
- [x] `mktemp` (`src/mktemp.psm`, `tests/test_pathchk_mktemp.py`) — added new target in `build.ums`.
- [x] `mknod` (`src/mknod.psm`, `tests/test_mknod_sum_fold.py`) — added new target in `build.ums`.
- [x] `sum` (`src/sum.psm`, `tests/test_mknod_sum_fold.py`) — BSD and SysV checksums.
- [x] `fold` (`src/fold.psm`, `tests/test_mknod_sum_fold.py`) — `-b`/`-c`/`-s`/`-w`/obsolete `-NN` and multibyte widths.
- [x] `expand` (`src/expand.psm`, `src/core/expand_common.psm`, `tests/test_expand_unexpand.py`)
- [x] `unexpand` (`src/unexpand.psm`, `src/core/expand_common.psm`, `tests/test_expand_unexpand.py`)
- [x] `kill` (`src/kill.psm`, `tests/test_kill_comm_paste.py`) — verified against `gnu/coreutils/src/kill.c` and macOS `<signal.h>` (Homebrew omits GNU `kill`).
- [x] `comm` (`src/comm.psm`, `tests/test_kill_comm_paste.py`)
- [x] `paste` (`src/paste.psm`, `tests/test_kill_comm_paste.py`)
- [x] `base64` (`src/base64.psm`, `src/core/base_codec.psm`, `tests/test_base_uniq_tac.py`)
- [x] `base32` (`src/base32.psm`, `src/core/base_codec.psm`, `tests/test_base_uniq_tac.py`) — added new target in `build.ums`.
- [x] `uniq` (`src/uniq.psm`, `tests/test_base_uniq_tac.py`)
- [x] `tac` (`src/tac.psm`, `tests/test_base_uniq_tac.py`)
- [x] `nl` (`src/nl.psm`, `tests/test_nl_shuf.py`)
- [x] `shuf` (`src/shuf.psm`, `tests/test_nl_shuf.py`)
- [x] `head` (`src/head.psm`, `tests/test_head_cut.py`)
- [x] `cut` (`src/cut.psm`, `tests/test_head_cut.py`) — including `-F`, `-w[=trimmed]`, `-n`, `--complement`, `-z`, and UTF-8.
- [x] `seq` (`src/seq.psm`, `tests/test_seq_env.py`)
- [x] `tr` (`src/tr.psm`, `tests/test_tr.py`)
- [x] `chmod` (`src/chmod.psm`, `src/core/fsutil.psm`, `src/core/mode.psm`, `tests/test_chmod_ln.py`)
- [x] `ln` (`src/ln.psm`, `src/core/fsutil.psm`, `src/core/canonicalize.psm`, `tests/test_chmod_ln.py`)
- [x] `chown` (`src/chown.psm`, `src/core/chown_core.psm`, `src/core/identity.psm`, `src/core/fsutil.psm`, `tests/test_chown_chgrp.py`)
- [x] `chgrp` (`src/chgrp.psm`, `src/core/chown_core.psm`, `tests/test_chown_chgrp.py`) — added new target in `build.ums`.
- [x] `rm` (`src/rm.psm`, `src/core/fsutil.psm`, `tests/test_rm_mv.py`)
- [x] `tail` (`src/tail.psm`, `src/core/fsutil.psm`, `tests/test_tail.py`) — including `-n`/`-c` with `+NUM`, `-f`/`-F`, `--retry`, `--pid`, `-s`, `-q`/`-v`, `-z`, obsolete syntax with `_POSIX2_VERSION`.
- [x] `md5sum` (`src/md5sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `sha1sum` (`src/sha1sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `sha224sum` (`src/sha224sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `sha256sum` (`src/sha256sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `sha384sum` (`src/sha384sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `sha512sum` (`src/sha512sum.psm`, `src/core/digest.psm`, `tests/test_digests.py`) — added new target in `build.ums`.
- [x] `tsort` (`src/tsort.psm`, `tests/test_cksum_tsort.py`) — added new target in `build.ums`.
- [x] `test` (`src/test.psm`, `src/core/test_core.psm`, `tests/test_test_bracket.py`) — full POSIX/GNU expression grammar, all file/string/big-integer operators, diagnostics, and exit codes verified.
- [x] `printf` (`src/printf.psm`, `tests/test_date_printf.py`) — full format specifier engine, flags, width/precision/`*`, escapes, `%b`, `%q`, `'c` constants, argument reuse, diagnostics, and exit codes verified.

### Half done (`[~]`)
- [~] `pwd` (`src/pwd.psm`, `tests/test_pwd.py`) — missing `robust_getcwd` parent-walk fallback for unreadable ancestors / paths beyond `getcwd` limit.
- [~] `cat` (`src/cat.psm`, `tests/test_cat.py`) — core binary/formatting flags ported; needs final audit of remaining GNU edge cases and error handling.
- [~] `wc` (`src/wc.psm`, `tests/test_wc.py`) — GNU fast paths ported (`fstat`/`lseek`, `memchr`, ASCII inline loop; 2.1–2.3× faster than GNU on `-lwc`/`-w`/`-L`); missing `--files0-from`, full GNU `--help`/`--version`, and long-option diagnostics.
- [~] `nproc` (`src/nproc.psm`, `tests/test_nproc.py`) — missing CPU quotas, full option parsing, diagnostics, and `core.i18n`.
- [~] `env` (`src/env.psm`, `tests/test_seq_env.py`) — core options (`-i`, `-`, `-0`, `-u`, `-C`, `-a`, `-S`, `--env0-from`, exit codes 125/126/127) verified; missing `--block-signal`, `--default-signal`, `--ignore-signal`, `--list-signal-handling`.
- [~] `mv` (`src/mv.psm`, `src/core/fsutil.psm`, `tests/test_rm_mv.py`) — `-f`, `-i`, `-n`, `-b`, `-S`, `-t`, `-T`, `-v`, `--strip-trailing-slashes`, and `EXDEV` fallback verified; missing `-u`/`--update` mtime comparison.
- [~] `cksum` (`src/cksum.psm`, `src/core/digest.psm`, `tests/test_cksum_tsort.py`) — POSIX CRC-32 + `-a` (`crc`, `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`), `--raw`, `--tag`, `--untagged`, `-z` verified; missing `blake2b`/`sm3`/`sha3`/`crc32b`/`--base64`/`--check`.
- [~] `bracket` / `[` (`src/bracket.psm`, `src/core/test_core.psm`, `tests/test_test_bracket.py`) — behavior complete and verified against GNU `[`; target-name blocker `UMS2308` remains in [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md).
- [~] `expr` (`src/expr.psm`, `tests/test_expr_factor.py`) — full recursive-descent grammar, regex matching (`regcomp`/`regexec`), `match`/`substr`/`index`/`length`, diagnostics, and exit codes verified; 64-bit `I64` only (no GMP arbitrary precision).
- [~] `factor` (`src/factor.psm`, `tests/test_expr_factor.py`) — added new target in `build.ums`; trial division + deterministic Miller-Rabin + Pollard's rho, `-h`/`--exponents`, stdin/argv verified; 64-bit `U64` only (no GMP arbitrary precision).
- [~] `touch` (`src/touch.psm`, `src/core/timeutil.psm`, `tests/test_touch.py`) — `-a`, `-c`, `-f`, `-h`, `-m`, `-r`, `-t`, `--time`, `-` stdout, ISO-8601/`@EPOCH`/`now`/`today`/`yesterday`/`tomorrow`, diagnostics, and exit codes verified; missing full gnulib `parse_datetime` natural-language grammar.
- [~] `date` (`src/date.psm`, `src/core/timeutil.psm`, `tests/test_date_printf.py`) — `-d`, `-f`, `-I[FMT]`, `-R`, `--rfc-3339`, `--resolution`, `-r`, `-u`, `+FORMAT`, `%:z`, `%N`, diagnostics, and exit codes verified; missing full gnulib `parse_datetime` natural-language grammar and `-s` set-time.
- [~] `join` (`src/join.psm`, `tests/test_join_split.py`) — `-a`, `-v`, `-e`, `-i`, `-1`, `-2`, `-j`, `-o`, `-t`, `-z`, `--check-order`, `--nocheck-order`, `--header`, duplicate runs, diagnostics, and exit codes verified; missing `-o auto` column-width expansion.
- [~] `split` (`src/split.psm`, `tests/test_join_split.py`) — `-a`, `--additional-suffix`, `-b`, `-d`, `-x`, `-e`, `-l`, `-n N`, `-t`, `--verbose`, diagnostics, and exit codes verified; missing `-C`/`--line-bytes`, `-n l/N`/`r/N`, and `--filter`.
- [~] `stat` (`src/stat.psm`, `src/core/fsutil.psm`, `tests/test_stat_od.py`) — default/`-t`/`-c`/`--printf`/`-L`, file & timestamp specifiers, symlink `%N`, diagnostics, and exit codes verified; missing `-f`/`--file-system` and `--cached`.
- [~] `od` (`src/od.psm`, `tests/test_stat_od.py`) — `-A`, `-j`, `-N`, `-t` (`c`/`o`/`u`/`d`/`x` with sizes 1/2/4/8), `-v`, `-w`, `-b`/`-c`/`-d`/`-i`/`-l`/`-o`/`-s`/`-x`, duplicate `*` suppression, multi-format alignment, diagnostics, and exit codes verified; missing `-t a`, `-t f`, `-S`/`--strings`, and `--endian`.
- [~] `fmt` (`src/fmt.psm`, `tests/test_fmt_du.py`) — `-c`, `-p`, `-s`, `-t`, `-u`, `-w`, `-g`, obsolete `-WIDTH`, diagnostics, and exit codes verified; uses greedy wrapping rather than Knuth-Plass optimal line breaking.
- [~] `du` (`src/du.psm`, `tests/test_fmt_du.py`) — `-a`, `--apparent-size`, `-b`, `-c`, `-d`, `-h`, `-k`, `-L`, `-m`, `-s`, `-S`, `-x`, `-0`, diagnostics, and exit codes verified; missing hardlink deduplication, `--exclude`, `--files0-from`, and `--threshold`.
- [~] `cp` (`src/cp.psm`, `src/core/fsutil.psm`, `tests/test_cp_install.py`) — `-a`, `-d`, `-f`, `-H`, `-i`, `-l`, `-L`, `-n`, `-P`, `-p`, `-r`/`-R`, `-s`, `-t`, `-T`, `-u`, `-v`, `-Z`, binary-safe copy, diagnostics, and exit codes verified; missing `-b`/`--backup`, `--reflink`, `--sparse`, and `--preserve=ownership/xattr`.
- [~] `install` (`src/install.psm`, `src/core/fsutil.psm`, `src/core/mode.psm`, `src/core/identity.psm`, `tests/test_cp_install.py`) — `-C`, `-d`, `-D`, `-g`, `-m`, `-o`, `-p`, `-t`, `-T`, `-v`, `-Z`, diagnostics, and exit codes verified; missing `-b`/`--backup` and `-s`/`--strip`.
- [~] `sort` (`src/sort.psm`, `tests/test_sort.py`) — `-b`, `-c`, `-d`, `-f`, `-g`, `-i`, `-k`, `-m`, `-n`, `-o`, `-r`, `-s`, `-t`, `-u`, `-V`, `-z`, merge sort, diagnostics, and exit codes verified; missing external temp-file merge, `-h`/`-M`/`-R` keys, and `--parallel`.
- [~] `ls` (`src/ls.psm`, `src/core/ls_core.psm`, `tests/test_ls_df.py`) — `-a`, `-A`, `-d`, `-f`, `-F`, `-g`, `-h`, `-i`, `-l`, `-L`, `-n`, `-o`, `-r`, `-R`, `-s`, `-S`, `-t`, `-1`, `-U`, diagnostics, and exit codes verified; missing multi-column layout, `--color`, `--quoting-style`, `-Z`, and `-X`/`-v`.
- [~] `dir` (`src/dir.psm`, `src/core/ls_core.psm`, `tests/test_ls_df.py`) — added new target in `build.ums`; shares `core.ls_core` (missing multi-column C-escape default).
- [~] `vdir` (`src/vdir.psm`, `src/core/ls_core.psm`, `tests/test_ls_df.py`) — added new target in `build.ums`; shares `core.ls_core` with default long format (missing C-escape default).
- [~] `df` (`src/df.psm`, `tests/test_ls_df.py`) — `-h`, `-H`, `-i`, `-k`, `-m`, `-P`, `--total`, `statvfs` queries, diagnostics, and exit codes verified; missing mount-table enumeration (no-arg lists `/` instead of all mounts), `-T`, `-t`, `-x`, and `--output`.
- [~] `timeout` (`src/timeout.psm`, `tests/test_timeout_chroot_shred.py`) — added new target in `build.ums`; `fork`/`execvp`/`waitpid`, `-s`, `-k`, `-v`, `--preserve-status`, `--foreground`, exit codes 124/125/126/127, and diagnostics verified; uses polling `waitpid(WNOHANG)` instead of `SIGALRM` process-group signaling.
- [~] `chroot` (`src/chroot.psm`, `tests/test_timeout_chroot_shred.py`) — added new target in `build.ums`; `--skip-chdir`, diagnostics, and exit codes 125/126/127 verified; missing `--userspec` and `--groups`.
- [~] `shred` (`src/shred.psm`, `tests/test_timeout_chroot_shred.py`) — added new target in `build.ums`; `-n`, `-u`, `-v`, `-x`, `-z`, `arc4random_buf`, `fsync`, `ftruncate`, and diagnostics verified; missing `--random-source`, `-f` chmod fallback, and `--remove=HOW` rename passes.
- [~] `dd` (`src/dd.psm`, `tests/test_dd_numfmt.py`) — added new target in `build.ums`; `if`, `of`, `bs`/`ibs`/`obs`, `count`/`skip`/`seek`, `conv=lcase/ucase/notrunc/sync`, `status=none/noxfer`, and diagnostics verified; missing `cbs`, `conv=swab/block/unblock/sparse/fsync`, and `iflag`/`oflag`.
- [~] `numfmt` (`src/numfmt.psm`, `tests/test_dd_numfmt.py`) — added new target in `build.ums`; `--from`, `--to` (`none`/`si`/`iec`/`iec-i`), `--suffix`, `--padding`, stdin/argv, and diagnostics verified; missing `--format`, `--round`, `--field`, `--header`, and `--grouping`.
- [~] `basenc` (`src/basenc.psm`, `tests/test_basenc_utmp.py`) — added new target in `build.ums`; `--base64`, `--base64url`, `--base32`, `--base32hex`, `--base16`, `--base2msbf`, `--base2lsbf`, `-d`, `-i`, `-w`, and diagnostics verified; missing `--z85` and `--base58`.
- [~] `users` (`src/users.psm`, `tests/test_basenc_utmp.py`) — added new target in `build.ums`; reads `utmpx` via `setutxent`/`getutxent`/`endutxent`, sorted login names; missing alternate FILE argument (`utmpxname`).
- [~] `who` (`src/who.psm`, `tests/test_basenc_utmp.py`) — added new target in `build.ums`; `-b`, `-H`, `-q`, `-s`, `utmpx` reading; missing `-a`, `-d`, `-l`, `-m`, `-p`, `-r`, `-t`, `-T`, `-u`, and `am i`.
- [~] `uptime` (`src/uptime.psm`, `tests/test_basenc_utmp.py`) — added new target in `build.ums`; `utmpx` boot/user counts and `getloadavg`; missing alternate FILE argument (`utmpxname`).
- [~] `dircolors` (`src/dircolors.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-b`, `-c`, `-p`, `--print-ls-colors`, `TERM` matching, and custom config files verified; built-in database is a compact subset of GNU's full default list.
- [~] `pinky` (`src/pinky.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-l`, `-s`, `-f`, `-w`, `-i`, `-q`, `utmpx` + `getpwnam` verified; missing idle-time/home/shell/project/plan fields.
- [~] `csplit` (`src/csplit.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-f`, `-n`, `-k`, `-s`, `-z`, line numbers, `/REGEX/[OFFSET]` verified; missing `%REGEX%`, `-b` custom printf format, and `{N}`/`{*}` repeats.
- [~] `pr` (`src/pr.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-d`, `-f`/`-F`, `-h`, `-l`, `-n`, `-o`, `-t`, `-T` verified; missing multi-column (`-COLUMN`/`-m`) and `-s` separator merging.
- [~] `ptx` (`src/ptx.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-f`, `-g`, `-w`, permuted index sorting verified; missing `-r`/`--references`, `-i`/`-o` ignore/only word lists, and `-G` traditional mode.
- [~] `stdbuf` (`src/stdbuf.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `-i`, `-o`, `-e` validation, `_STDBUF_*` env vars, `execvp`, exit codes 125/126/127 verified; missing `libstdbuf.so` `LD_PRELOAD`/`DYLD_INSERT_LIBRARIES` runtime library.
- [~] `stty` (`src/stty.psm`, `tests/test_final_batch.py`) — added new target in `build.ums`; `tcgetattr`, `cfgetospeed`, `speed`, `size` (`TIOCGWINSZ`), `-a`, `-g`, and diagnostics verified; missing setting mutations and `-F`/`--file`.
- [~] `chcon` — **platform-blocked** (SELinux-only; `libselinux` unavailable on macOS; documented in [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md)).
- [~] `runcon` — **platform-blocked** (SELinux-only; `libselinux` unavailable on macOS; documented in [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md)).

### Pending (`[ ]`)
*(none)*

## Missing GNU coreutils (no `.psm` yet, 0)

*(none — all non-SELinux GNU coreutils now have `.psm` implementations in `build.ums`; `chcon` and `runcon` are SELinux-only and documented in [COMPILER_BLOCKERS.md](COMPILER_BLOCKERS.md).)*

## Non-GNU-coreutils targets in `build.ums` (7)

These are kept building in `build.ums` but originate outside GNU coreutils:
`clear`, `file`, `find`, `grep`, `rev`, `which`, `xargs`.
