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
