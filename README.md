# Prismio Coreutils

This project is a growing POSIX/GNU-style command set implemented in Prismio.
The current release builds these commands:

`basename` `bracket` `cat` `tac` `grep` `chmod` `chown` `cksum` `clear` `comm` `cp` `cut`
`base64` `date` `df` `dirname` `du` `echo` `env` `expand` `expr` `false` `file` `find` `fmt` `fold` `groups` `head` `hostname` `id` `join` `od`
`install` `kill` `ln` `logname` `ls` `mkdir` `mv` `nl` `nproc` `paste` `printf` `printenv` `pwd`
`readlink` `realpath` `rev` `rm` `rmdir` `seq` `shuf` `sleep` `sort` `split` `stat` `sum` `sync` `tail` `tee` `test`
`touch` `tr` `true` `tty` `uname` `uniq` `unexpand` `wc` `which` `whoami` `xargs`
`yes`

Build every command with the Prismio compiler:

```sh
prismio build --release
```

The repeatable local validation loop is:

```sh
./tools/build_and_smoke.sh
```

Set `PRISMIO` explicitly when using a packaged compiler from another
installation.

The implementations currently provide common no-option behavior and a small,
portable option subset. They do not yet claim full GNU compatibility:
recursive directory operations, complete symlink and metadata handling,
terminal column formatting, locale-aware dates, complete `wc` fields, and
environment enumeration require additional runtime APIs in Prismio.
`du` currently reports recursive byte totals rather than block-size or
human-readable GNU formatting.
