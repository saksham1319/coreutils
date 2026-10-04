# Prismio Coreutils implementation plan

This document defines the path from the current Prismio command set to a
Linux-first, POSIX-oriented coreutils suite with GNU-compatible behavior where
the operating system and Prismio runtime expose the required facilities.

The goal is not to make every command a thin shell around an existing binary.
Commands should be implemented in Prismio, using `std.*` where the abstraction
is sufficient and direct libc/POSIX FFI where the command needs system
facilities that are not yet wrapped by the standard library.

## Current state

The project currently has a release-buildable command set covering all targets
registered in `build.ums`: filesystem and metadata commands, text-processing
commands, shell-facing predicates, and libc-oriented process/user utilities.
The current inventory includes `basename`, `bracket`, `cat`, `chmod`, `chown`,
`clear`, `comm`, `cp`, `cut`, `date`, `dirname`, `echo`, `env`, `expand`,
`false`, `fold`, `head`, `id`, `join`, `kill`, `ln`, `logname`, `ls`, `mkdir`,
`mv`, `paste`, `printf`, `printenv`, `pwd`, `rm`, `rmdir`, `seq`, `sleep`,
`sort`, `split`, `stat`, `sync`, `tail`, `tee`, `test`, `touch`, `tr`, `true`,
`tty`, `uname`, `uniq`, `unexpand`, `wc`, `which`, `whoami`, and `yes`.
The filesystem tranche also now includes `readlink` and `realpath`, while
`ln -s` uses the runtime's symbolic-link wrapper.
`du` is available with recursive byte totals; block-size, apparent-size, and
human-readable formatting remain planned.
`install` now provides single-file installation with optional octal mode.
`hostname` reports the host name; setting it remains permission-sensitive and
intentionally unsupported.
`df` reports filesystem byte totals through the POSIX `statvfs` runtime wrapper.
`env` and `printenv` now enumerate the process environment through a runtime
owned snapshot.
`nproc` reports the online processor count through the host `sysconf` ABI.
`groups` reports numeric supplementary group IDs through the POSIX `getgroups`
ABI; name resolution remains planned with passwd/group database bindings.

The existing implementations are intentionally small. Several commands
support the common no-option path but do not yet claim complete GNU behavior.
The release build must remain green after every phase.

## Status checklist

Legend: `[x]` complete baseline, `[~]` implemented partially, `[ ]` not yet
implemented.

### Release and verification

- [x] Build every registered target in release mode.
- [x] Maintain one `build.ums` inventory for all command targets.
- [x] Run focused smoke tests for file, text, metadata, environment, and host
  commands.
- [x] Differentially benchmark representative commands against macOS.
- [x] Refresh Prismio's graph after runtime changes.
- [x] Add a committed automated Coreutils smoke harness for representative
  filesystem, text, shell, and encoding commands.
- [x] Add one-command release-build plus smoke validation.
- [x] Add Linux and macOS CI coverage through the release-build/smoke loop.

### Phase 1 — file and text fundamentals

- [~] `cat -n/-b/-s`, `tac`, `head`, `tail`, `wc`: baseline operands and common behavior;
  `head`/`tail` support `-n`, and `wc` supports `-l`, `-w`, `-c`, and `-m`;
  option-complete GNU/POSIX behavior remains.
- [~] `sort`, `uniq`, `cut`, `tr`: baseline processing; `sort -r`, `uniq -c`,
  `uniq -d/-u/-i`, `sort -u`, `cut -d/-f` with lists/ranges, and `tr -d`; advanced
  keys and ranges remain,
  character classes, locale, and full option surfaces remain.
- [x] `paste`, `tee`, `split`, `comm`, `join`, `fold`, `expand`, `unexpand`.
- [~] Add shared argument parsing, diagnostics, stream, and line utilities.
- [~] `nl` numbers stdin lines with configurable starting number and width.
- [x] `rev` reverses stdin lines.
- [ ] Add byte/character distinction and locale-neutral differential fixtures.

### Phase 2 — paths, directories, and metadata

- [~] `ls`, `cp`, `mv`, `rm -f/-rf`, `mkdir -p`, `rmdir -p`: common behavior; recursive
  `cp`/`rm` is available, but preserve, interactive, and multi-source modes
  remain.
- [x] Hard links and symbolic links through `ln` and the runtime C ABI.
- [x] `readlink`, `realpath`, `du`, `df`, and `install` baselines.
- [~] `stat`: baseline size and modification time output only.
- [ ] Add `lstat`, symlink-preserving metadata, `ls -l`, recursive `ls`, and
  permission formatting.
- [~] `file` distinguishes missing paths, directories, regular files, and
  other metadata-backed paths.
- [~] `du -s` and `du -h` support summary and human-readable output; block
  size selection remains.
  and `df` block/human-readable modes.

### Phase 3 — users, processes, and environment

- [x] `whoami`, `logname`, `groups`, `hostname`, and `nproc`.
- [~] `id`: numeric IDs plus current-user name; group names and option modes
  remain.
- [x] `env` and `printenv` environment enumeration and named lookup.
- [~] `uname`, `kill`, `sleep`, and `tty`: baseline behavior; full option and
  signal/name handling remains.
- [ ] Add passwd/group name enumeration and supplementary group names.
- [ ] Add `ps`, `nice`, `renice`, `timeout`, `nohup`, `watch`, and `stty`.

### Phase 4 — shell-facing and encoding utilities

- [~] `printf`, `seq`, `test`/`[`: `printf` supports basic string/integer
  substitution and common escapes; `seq` supports first/step/last including
  descending ranges; full formatting and predicate expressions remain.
- [~] `true`, `false`, `echo -n`, `basename`, and `dirname`.
- [~] `basename -a` and `dirname` accept multiple path operands.
- [~] `test`/`[`: string, file, and integer predicates plus unary negation;
  compound `-a`/`-o` and parenthesized expressions remain.
- [~] `shuf` supports stdin/file input, permutation, and `-n COUNT`; range,
  repeat, and zero-terminated modes remain.
- [~] `fmt` wraps ordinary paragraphs at a configurable width; preserving
  quoted/indented paragraphs and full GNU options remains.
- [~] `base64` supports standard stdin encoding and `-d` decoding.
- [~] `od` provides a byte-oriented hexadecimal dump from stdin or a file.
- [~] `expr` supports basic integer arithmetic and `lengthSTRING`.
- [ ] Add regex/string expressions, checksums, and encoding conversion.

### Phase 5 — archives, search, and advanced GNU facilities

- [~] Add line-oriented substring search with `grep` (`-i`, `-v`, `-n`, `-c`,
  `-q`, `-l`, `-w`, and `-x`); a reviewed regex/parser library is still
  required before full `grep`, `sed`, or `awk`.
- [ ] Add streaming archive APIs before `tar`, `cpio`, or `pax`.
- [ ] Add compression bindings before `gzip`, `xz`, or `bzip2`.
- [~] `find` supports recursive paths, exact `-name`, and basic `-type`
  matching; predicates,
  actions, pruning, and safe process-tree APIs remain.
- [~] `xargs` executes one command per non-empty input line; batching, quoting,
  null delimiters, and process limits remain.
- [~] `sum` provides a portable byte checksum and length report; GNU block
  checksum modes remain.
- [~] `cksum` provides a CRC32 checksum and byte length report.
- [ ] Add documented Linux-only implementations for `/proc`-based tools.

### Runtime and library prerequisites

- [x] Filesystem listing, metadata, rename, directory removal, symlink,
  canonical path, hostname, and `statvfs` wrappers.
- [x] Environment snapshot, process ID, supplementary group, and current-user
  passwd wrappers.
- [ ] Add explicit runtime wrappers for passwd/group enumeration and names.
- [ ] Add structured process spawn, wait, signal, priority, and terminal
  `termios` APIs.
- [ ] Add streaming file descriptors and buffered output suitable for large
  utilities.
- [ ] Add regex, digest, archive, and compression libraries with ownership
  contracts.

## Design principles

1. **Prismio first, libc at the boundary.** Use `std.fs`, `std.io`,
   `std.process`, `std.string`, and `std.time` for ordinary operations. Add
   `extern fn` declarations for POSIX calls such as `stat`, `chmod`, `link`,
   `getuid`, `isatty`, `kill`, `readlink`, `open`, `read`, `write`, `mkdir`,
   `rename`, and `unlink` when the standard library does not expose enough
   control.
2. **Keep FFI contracts explicit.** Borrowed strings are declared with
   `String borrow`; owned C returns use an explicit `produce(free_fn)` contract;
   borrowed/static returns use `alias`. Never guess a deallocator.
3. **Add shared Prismio modules before duplicating command logic.** Argument
   parsing, diagnostics, path handling, line processing, numeric parsing,
   permission formatting, and terminal detection belong in reusable modules.
4. **Linux is the primary target; macOS is a compatibility target.** POSIX
   behavior should be shared. Linux-only syscalls and `/proc` features must be
   isolated behind target-specific modules or clear runtime checks.
5. **Errors go to stderr and affect exit status.** A command may continue after
   an operand error when GNU/POSIX behavior requires it, but it must return
   nonzero if any operand failed.
6. **Do not silently implement a weaker semantic.** If an option needs a
   missing runtime facility, document it as unsupported and add the required
   runtime/stdlib work to the plan.

## Command roadmap

### Phase 1 — file and text fundamentals

These commands establish the shared path, stream, and line-processing layers.

- `cat`: `-n`, `-b`, `-s`, `-E`, `-T`, `-v`, multiple operands, `-`.
- `head` and `tail`: `-n`, `-c`, multiple files, headers, `-f` for tail.
- `wc`: lines, words, bytes, characters, multiple files, totals.
- `sort`: reverse, numeric, unique, key selection, field separator,
  stable ordering, locale-neutral byte ordering by default.
- `uniq`: count, only-duplicates, only-unique, ignore-case, field/character
  skips.
- `cut`: byte, character, and field modes with delimiter and complement.
- `tr`: character classes, deletion, squeezing, and complement.
- `paste`: delimiter selection and serial mode.
- `join`: field selection, delimiters, missing-field handling.
- `tee`: multiple outputs and append mode.
- `split`: byte, line, and numeric suffix modes.

### Phase 2 — paths, directories, and metadata

- `ls`: operands, hidden files, one-column output, sorting, `-l`, `-a`, `-A`,
  `-R`, `-d`, `-h`, directory-first mode, symlink display, terminal columns.
- `cp`: multiple sources, directories, recursive mode, force, interactive,
  preserve mode/timestamps, symlink policy.
- `mv`: multiple sources, directories, force, interactive, no-clobber.
- `rm`: recursive removal, force, interactive, refusal to remove `.` and `..`.
- `mkdir`: `-p`, mode, verbose output.
- `rmdir`: parent removal and ignore-fail-on-non-empty behavior.
- `install`: copy, create directories, mode, owner/group, strip hook.
- `ln`: symbolic links, hard links, force, relative links, directory policy.
- `readlink`: print target, canonicalize, missing-target behavior.
- `realpath`: canonical and missing-component modes.
- `basename` and `dirname`: repeated separators, suffix handling, multiple
  operands where supported.
- `stat`: file, filesystem, format strings, symbolic-link mode.
- `file`: initial magic/type reporting once a magic database or minimal
  classifier is available.
- `du`: recursive directory sizes, apparent size, depth limits, human-readable
  output.
- `df`: filesystem statistics through `statvfs`.

Required libc/POSIX surface includes `lstat`, `fstat`, `statvfs`, `readlink`,
`symlink`, `unlink`, `rmdir`, `opendir/readdir/closedir`, `utimensat`,
`chown`, `chmod`, `umask`, `getcwd`, `realpath`, and `renameat`.

### Phase 3 — users, processes, and the environment

- `id`: uid/gid, names, groups, `-u`, `-g`, `-G`, `-n`, `-r`.
- `whoami`, `logname`: passwd/database-backed names.
- `groups`: supplementary groups.
- `env`: enumerate the environment, unset, ignore environment, assignments,
  and execute a command.
- `printenv`: selected variables and enumeration.
- `hostname`: read/set hostname where permitted.
- `uname`: `-s`, `-n`, `-r`, `-v`, `-m`, `-a`.
- `ps`: Linux `/proc` reader for a documented initial process subset.
- `kill`: signal selection, lists, name lookup, zero-signal checks.
- `sleep`: fractional durations and multiple operands.
- `nice`, `renice`: process priority.
- `timeout`: child process execution, signal escalation, status propagation.
- `nohup`: redirect standard streams and preserve child status.
- `watch`: repeat a command with terminal refresh.
- `yes`: broken-pipe exit handling and repeated arguments.
- `tty`: terminal name through `ttyname`.
- `stty`: terminal mode inspection/change once termios FFI exists.

Required FFI/runtime surface includes `environ`, `getpwnam`, `getpwuid`,
`getgrgid`, `getgroups`, `gethostname`, `uname`, `fork`/`posix_spawn`,
`waitpid`, `kill`, `alarm`/`nanosleep`, `setpriority`, `tcgetattr`,
`tcsetattr`, and `ttyname`.

### Phase 4 — numeric, shell-facing, and encoding utilities

- `printf`: complete format parser for strings, signed/unsigned integers,
  bases, width, precision, escapes, and repeated arguments.
- `seq`: separators, formats, increment, floating-point values, and equal
  endpoint behavior.
- `expr`: integer/string operators and pattern operations.
- `test` / `[` : file, string, integer, and boolean expressions.
- `true`, `false`, `echo`: option and escape compatibility modes.
- `basenc`, `base64`, `od`, `xxd`-style hex output.
- `md5sum`, `sha256sum`, `cksum`: streaming digest APIs.
- `shuf`, `comm`, `expand`, `unexpand`, `fold`, `fmt`.
- `iconv`-style conversion only after a supported encoding API is available.

### Phase 5 — archives, compression, and advanced GNU facilities

These should not be faked with shell subprocesses. They require dedicated
libraries or runtime bindings:

- `tar`, `cpio`, `pax`
- `gzip`, `gunzip`, `zcat`, `xz`, `bzip2`
- `find`, `xargs`, `locate`
- `grep`, `egrep`, `fgrep`
- `sed`, `awk`
- `make`, `install-info`

For these commands, first add a reusable parser/streaming library or a
reviewed native binding. Each binding must specify ownership, callback, and
error contracts at the FFI boundary.

## Shared implementation work

Before Phase 2 becomes large, add these project modules:

- `src/common/args.psm`: short-option clusters, long options, operands,
  `--`, option errors, and consistent usage output.
- `src/common/diagnostics.psm`: command-prefixed stderr errors and warning
  formatting.
- `src/common/paths.psm`: separator handling, basename/dirname, path joins,
  canonicalization, and symlink policy.
- `src/common/streams.psm`: stdin/file operand iteration, buffered writes,
  broken-pipe handling, and line endings.
- `src/common/permissions.psm`: symbolic/octal modes, umask application, and
  display formatting.
- `src/common/metadata.psm`: one normalized metadata record for `ls`, `stat`,
  `du`, `cp`, `find`, and `file`.

## Verification gates

Every command added to `build.ums` must pass:

1. `prismio build --release` for the complete target set.
2. A command-level smoke test covering success, missing operands, invalid
   operands, stdin, multiple operands, and a failing filesystem operation.
3. Differential tests against the host Linux/macOS command for the supported
   option subset.
4. A byte-for-byte or normalized-output comparison where timestamps, uid/gid,
   paths, and platform names are inherently host-specific.
5. `git diff --check` and a clean generated-binary policy: `.prismio/build`
   remains local and is not committed.

The suite should eventually run in CI on Linux and macOS. Linux tests should
exercise libc-backed commands directly; macOS tests should skip Linux-only
commands with an explicit reason rather than treating them as failures.

## Definition of done

The project is complete for a command only when its common POSIX behavior,
documented options, diagnostics, exit statuses, and platform limitations are
implemented and tested. The phrase “all coreutils” means the command inventory
and option coverage in this plan have reached their final phase; adding a
binary name to `build.ums` without implementing its semantics does not count.
