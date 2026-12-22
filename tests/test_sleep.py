#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import time
import unittest

from helptext import outline

from gnu import GNU_BIN
BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


def find_gnu(name):
    gnubin = Path(GNU_BIN) / name
    if gnubin.exists():
        return str(gnubin)
    return shutil.which('g' + name)


class SleepTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('sleep')
        if not ref:
            self.skipTest('GNU sleep is not installed')
        expected = subprocess.run(['sleep', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['sleep', *args], executable=str(BIN / 'sleep'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'sleep args={args!r}',
        )

    def test_valid_zero_and_fractional(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        for args in [['0'], ['0s'], ['0m'], ['0h'], ['0d'], ['0.0'], ['0', '0.0'], ['0x0'], ['1e-9']]:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)
        t0 = time.monotonic()
        res = subprocess.run(['sleep', '0.03', '0.03'], executable=str(BIN / 'sleep'), capture_output=True, timeout=5)
        dt = time.monotonic() - t0
        self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
        self.assertGreaterEqual(dt, 0.045)

    def test_options_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            [],
            ['abc'],
            ['-1'],
            ['1x'],
            ['1ss'],
            ['nan'],
            [''],
            ['   '],
            ['1 '],
            ['bad1', 'bad2'],
            ['--bad'],
            ['--help=1'],
            ['--help'],
            ['--he'],
            ['1', '--help'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

        env_posix = dict(env, POSIXLY_CORRECT='1')
        self.assert_matches_gnu(['bad1', '--help'], env=env_posix)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['sleep', '--version'], executable=str(BIN / 'sleep'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'sleep (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        for args in [['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'sleep'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
