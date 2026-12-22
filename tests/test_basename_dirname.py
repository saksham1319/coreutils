#!/usr/bin/env python3
import os
from pathlib import Path
import pty
import select
import shutil
import subprocess
import unittest

from helptext import outline

from gnu import GNU_BIN
BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


def find_gnu(name):
    gnubin = Path(GNU_BIN) / name
    if gnubin.exists():
        return str(gnubin)
    return shutil.which('g' + name)


class BasenameDirnameTests(unittest.TestCase):
    def assert_matches_gnu(self, name, args, env=None):
        ref = find_gnu(name)
        if not ref:
            self.skipTest(f'GNU {name} (g{name}) is not installed')
        expected = subprocess.run([name, *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run([name, *args], executable=str(BIN / name), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'{name} args={args!r}',
        )

    def test_basename_cases(self):
        env_c = dict(os.environ, LC_ALL='C', TERM='dumb')
        env_c.pop('POSIXLY_CORRECT', None)
        cases = [
            [],
            ['/usr/bin/sort'],
            ['include/stdio.h', '.h'],
            ['-s', '.h', 'include/stdio.h', 'foo.h', 'bar.c'],
            ['-s.h', 'a.h', 'b.h'],
            ['--suffix=.h', 'a.h', 'b.h'],
            ['--suffix', '.h', 'a.h', 'b.h'],
            ['-a', 'one/a', 'two/b'],
            ['--multiple', 'one/a', 'two/b'],
            ['-z', 'one/a'],
            ['-az', 'one/a', 'two/b'],
            ['-z', '-s', '.txt', 'dir/file.txt', 'dir/.txt'],
            ['/', '/'],
            ['//', '/'],
            ['///'],
            ['a/b///'],
            ['.h', '.h'],
            [''],
            ['foo', ''],
            ['--', '-a'],
            ['a', '-z'],
            ['a', 'b', 'c'],
            ['-x'],
            ['--bad'],
            ['-s'],
            ['--suffix'],
            ['--zero=1'],
            ['--he'],
            ['--help'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu('basename', args, env=env_c)

    def test_dirname_cases(self):
        env_c = dict(os.environ, LC_ALL='C', TERM='dumb')
        env_c.pop('POSIXLY_CORRECT', None)
        cases = [
            [],
            ['/usr/bin/'],
            ['dir1/str', 'dir2/str'],
            ['stdio.h'],
            ['/'],
            ['//'],
            ['///a'],
            ['a//b///'],
            ['a/b/c'],
            [''],
            ['-z', 'a/b', 'c'],
            ['--zero', 'a/b', 'c'],
            ['a/b', '-z'],
            ['--', '-z'],
            ['-x'],
            ['--bad'],
            ['--zero=1'],
            ['--he'],
            ['--help'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu('dirname', args, env=env_c)

        env_posix = dict(env_c, POSIXLY_CORRECT='1')
        self.assert_matches_gnu('dirname', ['a/b', '-z'], env=env_posix)

    def test_utf8_extra_operand_quoting(self):
        locales = subprocess.run(['locale', '-a'], capture_output=True, text=True,
                                 timeout=5, check=True).stdout.splitlines()
        utf8_locale = next((loc for loc in locales if 'utf-8' in loc.lower() or 'utf8' in loc.lower()), None)
        if not utf8_locale:
            self.skipTest('no UTF-8 locale installed')
        env = dict(os.environ, LC_ALL=utf8_locale, TERM='dumb')
        self.assert_matches_gnu('basename', ['a', 'b', 'c'], env=env)

    def test_tty_quoting(self):
        for name, args in [('basename', ['dir/a b']), ('dirname', ['a b/c'])]:
            with self.subTest(name=name, args=args):
                master, slave = pty.openpty()
                try:
                    env = dict(os.environ, LC_ALL='C')
                    env.pop('QUOTING_STYLE', None)
                    proc = subprocess.Popen(
                        [name, *args],
                        executable=str(BIN / name),
                        stdout=slave,
                        stderr=subprocess.PIPE,
                        env=env,
                    )
                    os.close(slave)
                    slave = -1
                    chunks = []
                    while True:
                        ready, _, _ = select.select([master], [], [], 0.2)
                        if ready:
                            try:
                                chunk = os.read(master, 4096)
                            except OSError:
                                break
                            if not chunk:
                                break
                            chunks.append(chunk)
                        elif proc.poll() is not None:
                            break
                    proc.wait(timeout=5)
                    proc.stderr.close()
                    self.assertEqual(proc.returncode, 0)
                    expected = b"'a b'\r\n"
                    self.assertEqual(b''.join(chunks), expected)
                finally:
                    if slave >= 0:
                        os.close(slave)
                    os.close(master)

    def test_closed_stdout(self):
        def close_stdout():
            os.close(1)

        for name, args in [('basename', ['a/b']), ('dirname', ['a/b'])]:
            with self.subTest(name=name):
                res = subprocess.run(
                    [str(BIN / name), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
