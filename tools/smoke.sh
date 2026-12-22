#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
BIN="$ROOT/.prismio/build/release"

WORK=$(mktemp -d)
trap 'rm -rf "${WORK:?}"' EXIT
cd "$WORK"
export LC_ALL=C
TAB=$(printf '\t')

test "$("$BIN/true")" = ""
test "$("$BIN/echo" prismio)" = "prismio"
test "$("$BIN/echo" -n prismio)" = "prismio"
test "$("$BIN/dirname" /tmp/a /var/b)" = "/tmp
/var"
test "$("$BIN/ls" -a .)" = ".
.."
test "$("$BIN/printf" '%s' prismio)" = "prismio"
test "$("$BIN/printf" '%d\n' 42)" = "42"
test "$("$BIN/cat" -n <<'EOF'
a
b
EOF
)" = "     1	a
     2	b"
test "$("$BIN/cat" -s <<'EOF'
a


b
EOF
)" = "a

b"
test "$("$BIN/seq" 1 3)" = "1
2
3"
test "$("$BIN/seq" 5 -2 1)" = "5
3
1"
test "$("$BIN/sort" -r <<'EOF'
a
c
b
EOF
)" = "c
b
a"
test "$("$BIN/sort" -u <<'EOF'
b
a
b
EOF
)" = "a
b"
test "$("$BIN/uniq" -c <<'EOF'
a
a
b
EOF
)" = "      2 a
      1 b"
test "$("$BIN/uniq" -d <<'EOF'
a
a
b
EOF
)" = "a"
test "$("$BIN/uniq" -u <<'EOF'
a
a
b
EOF
)" = "b"
test "$("$BIN/uniq" -i <<'EOF'
a
A
b
EOF
)" = "a
b"
test "$("$BIN/cut" -d , -f 1 <<'EOF'
a,b
c,d
EOF
)" = "a
c"
test "$("$BIN/cut" -d , -f 2 <<'EOF'
a,b
c,d
EOF
)" = "b
d"
test "$("$BIN/cut" -d , -f 1,3 <<'EOF'
a,b,c
d,e,f
EOF
)" = "a,c
d,f"
test "$("$BIN/tr" -d a <<'EOF'
banana
EOF
)" = "bnn"
test "$("$BIN/basename" -a /tmp/one.txt /tmp/two.txt)" = "one.txt
two.txt"
test "$("$BIN/expr" 7 + 5)" = "12"
test "$("$BIN/expr" length hello)" = "5"
test "$("$BIN/file" /tmp)" = "/tmp: directory"
rm -rf prismio-mkdir-tree
test "$("$BIN/mkdir" -p prismio-mkdir-tree/a/b; echo "$?")" = "0"
test -d prismio-mkdir-tree/a/b
test "$("$BIN/rmdir" -p prismio-mkdir-tree/a/b; echo "$?")" = "0"
test ! -e prismio-mkdir-tree
test "$("$BIN/rm" -f prismio-no-such-file; echo "$?")" = "0"
mkdir -p prismio-rm-tree/a
touch prismio-rm-tree/a/file
test "$("$BIN/rm" -rf prismio-rm-tree; echo "$?")" = "0"
test ! -e prismio-rm-tree
test "$("$BIN/du" -s "$WORK" | wc -l | tr -d ' ')" = "1"
touch prismio-find-me
test "$("$BIN/find" . -name prismio-find-me)" = "./prismio-find-me"
test "$("$BIN/find" . -type f -name prismio-find-me)" = "./prismio-find-me"
test "$("$BIN/base64" <<'EOF'
hello
EOF
)" = "aGVsbG8K"
test "$("$BIN/base64" -d <<'EOF'
aGVsbG8K
EOF
)" = "hello"
printf 'file input
' > prismio-base64-input
test "$("$BIN/base64" prismio-base64-input)" = "ZmlsZSBpbnB1dAo="
test "$("$BIN/od" <<'EOF'
ABC
EOF
)" = "0000000 041101 005103
0000004"
test "$("$BIN/wc" -l <<'EOF'
a
b
EOF
)" = "2"
test "$("$BIN/wc" -w <<'EOF'
a b
EOF
)" = "2"
test "$("$BIN/wc" -c <<'EOF'
abc
EOF
)" = "4"
test "$("$BIN/wc" -m <<'EOF'
abc
EOF
)" = "4"
test "$("$BIN/nl" <<'EOF'
a
b
EOF
)" = "     1${TAB}a
     2${TAB}b"
test "$("$BIN/rev" <<'EOF'
abc
EOF
)" = "cba"
test "$("$BIN/head" -n 1 <<'EOF'
a
b
EOF
)" = "a"
test "$("$BIN/tail" -n 1 <<'EOF'
a
b
EOF
)" = "b"
printf 'a\nb\n' >prismio-head-a
printf 'c\nd\n' >prismio-head-b
test "$("$BIN/head" -n 1 prismio-head-a prismio-head-b)" = "==> prismio-head-a <==
a

==> prismio-head-b <==
c"
test "$(printf 'a
b
' | "$BIN/xargs" "$BIN/echo")" = "a
b"
test "$("$BIN/sum" <<'EOF'
ABC
EOF
)" = "08260     1"
test "$("$BIN/cksum" <<'EOF'
ABC
EOF
)" = "2429377640 4"
test "$("$BIN/test" hello = hello; echo "$?")" = "0"
test "$("$BIN/[" hello = hello ']'; echo "$?")" = "0"
test "$(printf 'c
a
b
' | "$BIN/shuf" | "$BIN/sort")" = "a
b
c"
count=$(printf 'a
b
c
' | "$BIN/shuf" -n 2 | wc -l | tr -d ' ')
test "$count" = "2"
test "$(printf 'one two three
' | "$BIN/fmt" -w 7)" = "one two
three"
test "$("$BIN/tac" <<'EOF'
a
b
EOF
)" = "b
a"
test "$("$BIN/grep" -n foo <<'EOF'
bar
foo
baz
EOF
)" = "2:foo"
test "$("$BIN/grep" -i foo <<'EOF'
FOO
bar
EOF
)" = "FOO"
test "$("$BIN/grep" -l foo prismio-base64-input || echo "$?")" = "1"
test "$("$BIN/grep" -q foo <<'EOF'
foo
EOF
echo "$?")" = "0"
test "$("$BIN/grep" -w cat <<'EOF'
scatter
cat
EOF
)" = "cat"
test "$("$BIN/grep" -x -e cat <<'EOF'
cat
catnip
EOF
)" = "cat"

echo "coreutils smoke: ok"
