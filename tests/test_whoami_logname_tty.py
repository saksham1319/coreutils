#!/usr/bin/env python3
import os
from pathlib import Path
import pty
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


class WhoamiLognameTtyTests(unittest.TestCase):
    def assert_matches_gnu(self, name, args, env=None, stdin=subprocess.DEVNULL):
        ref = find_gnu(name)
        if not ref:
            self.skipTest(f'GNU {name} (g{name}) is not installed')
        expected = subprocess.run([name, *args], executable=ref, stdin=stdin, capture_output=True, env=env, timeout=5)
        actual = subprocess.run([name, *args], executable=str(BIN / name), stdin=stdin, capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'{name} args={args!r}',
        )

    def test_whoami_and_logname(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        env.pop('POSIXLY_CORRECT', None)
        env_posix = dict(env, POSIXLY_CORRECT='1')
        for name in ['whoami', 'logname']:
            for args in [[], ['--help'], ['--he'], ['--'], ['extra'], ['--', 'extra'], ['-x'], ['--bad'], ['--help=1'], ['a', '--help']]:
                with self.subTest(name=name, args=args):
                    self.assert_matches_gnu(name, args, env=env)
            with self.subTest(name=name, posix=['a', '--help']):
                self.assert_matches_gnu(name, ['a', '--help'], env=env_posix)
            res = subprocess.run([str(BIN / name), '--version'], capture_output=True, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertIn(f'{name} (Prismio coreutils)'.encode(), res.stdout)

    def test_tty_non_tty_and_options(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        for args in [[], ['-s'], ['--silent'], ['--quiet'], ['--s'], ['--q'], ['--help'], ['--he'], ['--'], ['extra'], ['-x'], ['--bad'], ['--silent=1']]:
            with self.subTest(args=args):
                self.assert_matches_gnu('tty', args, env=env)

    def test_tty_with_pty(self):
        master, slave = pty.openpty()
        try:
            expected_name = os.ttyname(slave).encode() + b'\n'
            actual = subprocess.run(
                [str(BIN / 'tty')],
                stdin=slave,
                capture_output=True,
                timeout=5,
            )
            self.assertEqual((actual.returncode, outline(actual.stdout), actual.stderr), (0, expected_name, b''))
            silent = subprocess.run(
                [str(BIN / 'tty'), '-s'],
                stdin=slave,
                capture_output=True,
                timeout=5,
            )
            self.assertEqual((silent.returncode, silent.stdout, silent.stderr), (0, b'', b''))
        finally:
            os.close(slave)
            os.close(master)

    def test_tty_closed_stdout_exit_3(self):
        def close_stdout():
            os.close(1)

        for args in [[], ['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'tty'), *args],
                    stdin=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 3)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
