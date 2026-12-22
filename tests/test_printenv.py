#!/usr/bin/env python3
import os
from pathlib import Path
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


class PrintenvTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('printenv')
        if not ref:
            self.skipTest('GNU printenv is not installed')
        expected = subprocess.run(['printenv', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['printenv', *args], executable=str(BIN / 'printenv'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'printenv args={args!r}',
        )

    def test_lookup_and_options(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb', PRISMIO_TEST_A='alpha', PRISMIO_TEST_B='beta', PRISMIO_EMPTY='')
        cases = [
            ['PRISMIO_TEST_A'],
            ['PRISMIO_TEST_A', 'PRISMIO_TEST_B'],
            ['PRISMIO_EMPTY'],
            ['-0', 'PRISMIO_TEST_A', 'PRISMIO_TEST_B'],
            ['--null', 'PRISMIO_TEST_A'],
            ['PRISMIO_MISSING'],
            ['PRISMIO_TEST_A', 'PRISMIO_MISSING'],
            ['a=b'],
            ['--', 'PRISMIO_TEST_A'],
            ['PRISMIO_TEST_A', '-0'],
            ['-x'],
            ['--bad'],
            ['--null=1'],
            ['--help'],
            ['--he'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_dump_all_sorted_matches_gnu(self):
        ref = find_gnu('printenv')
        if not ref:
            self.skipTest('GNU printenv is not installed')
        # GNU 9.12 as released shell-quotes a listing; Homebrew's 9.12_1 does not, and
        # neither do we. QUOTING_STYLE=literal makes the released one print as is.
        env = {'LC_ALL': 'C', 'FOO': '1', 'BAR': 'hello world', 'EMPTY': '', 'QUOTING_STYLE': 'literal'}
        for args in [[], ['-0']]:
            with self.subTest(args=args):
                exp = subprocess.run(['printenv', *args], executable=ref, capture_output=True, env=env, timeout=5)
                act = subprocess.run(['printenv', *args], executable=str(BIN / 'printenv'), capture_output=True, env=env, timeout=5)
                sep = b'\0' if args == ['-0'] else b'\n'
                self.assertEqual(act.returncode, exp.returncode)
                self.assertEqual(sorted(act.stdout.split(sep)), sorted(exp.stdout.split(sep)))

    def test_version_and_closed_stdout_exit_2(self):
        res = subprocess.run(['printenv', '--version'], executable=str(BIN / 'printenv'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'printenv (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        for args in [[], ['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'printenv'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 2)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
