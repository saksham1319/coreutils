# Confirmed Prismio compiler and build-system blockers

## `[` executable target name

Prismio 0.3.0 rejects `executable("[") { entry = "src/bracket.psm" }` in
`build.ums` with `UMS2308: invalid target name '['`. GNU coreutils installs the
`[` executable as an alias for `test`, so it cannot currently be declared under
its GNU name as a normal project target. This does not prevent compiling the
source directly with `prismio build src/bracket.psm -o <directory>/[`. The
`bracket` target now runs `tools/install_bracket_alias.py` after each build to
copy its output to `[` in the same profile; this workaround requires Python 3
and does not provide a separately selectable `[` target. The utility itself
still needs behavioral work, so its GNU C references remain.

Other outdated APIs, missing translations, and unimplemented behavior are
tracked in [PORT_STATUS.md](PORT_STATUS.md), rather than being classified as
compiler blockers without a minimal reproducer.

## `let _ = eprint(...)` SIGTRAP crash (Prismio 0.4.0)

Binding the `Void` return value of `eprint(...)` or `eprintln(...)` to `_`
(e.g. `let _ = eprint(msg)`) causes the Prismio 0.4.0 compiler to abort with
`SIGTRAP` (exit 133). Workaround: call `eprint(...)` / `eprintln(...)` as a
bare statement. Affected ports: `ln`, `shred`, and any future utility emitting
stderr diagnostics.

## Assigning `formatOne(...)` `String` into an `inout` struct field

In Prismio 0.4.0, assigning a freshly constructed `String` (from `formatOne`)
into a field of an `inout` struct parameter (`st.errMsg = msg`) produced
corrupted/dangling bytes at runtime in `test`/`bracket`. Workaround: emit the
diagnostic directly via `eprint(...)` instead of storing it in `TestState`.

## Missing arbitrary-precision integer (`BigInt` / GMP) stdlib

Prismio 0.4.0 provides fixed-width integers (`I64`/`U64`) only, with no
arbitrary-precision integer module. Affected ports:
- `expr` (`src/expr.psm`) — passes all 64-bit differential tests; overflows on
  values outside signed 64-bit range where GNU `expr` uses GMP.
- `factor` (`src/factor.psm`) — passes all 64-bit differential tests; rejects
  integers `> 2^64 - 1` where GNU `factor` uses GMP.

## Missing `Buffer.readF64LE`

`std.mem.Buffer` exposes `readU64LE`/`readI64LE` but not `readF64LE`.
Affected port: `uptime` (`src/uptime.psm`), which uses a manual IEEE-754
bit-to-`F64` conversion helper for `getloadavg()`.

## Platform-only SELinux utilities (`chcon`, `runcon`)

macOS does not provide `libselinux` or SELinux security contexts, so `chcon`
and `runcon` cannot be natively ported or differentially tested on this host.
