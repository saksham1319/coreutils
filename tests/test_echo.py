#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from mo_catalog import make_catalog
import sys
import tempfile

BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'
REF = shutil.which('gecho')


def run(binary, args, env=None, preexec_fn=None):
    return subprocess.run(
        ['echo', *args],
        executable=binary,
        capture_output=True,
        env=env,
        preexec_fn=preexec_fn,
        timeout=5,
    )


class EchoTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        if not REF:
            self.skipTest('GNU echo (gecho) is not installed')
        expected = run(REF, args, env=env)
        actual = run(str(BIN / 'echo'), args, env=env)
        self.assertEqual(
            (actual.returncode, actual.stdout, actual.stderr),
            (expected.returncode, expected.stdout, expected.stderr),
            msg=f'args={args!r}',
        )

    def test_basic_and_options(self):
        cases = [
            [],
            ['hello'],
            ['hello', 'world'],
            ['-n'],
            ['-n', 'hello', 'world'],
            ['-n', '-e', 'a\\nb'],
            ['-ne', 'a\\tb'],
            ['-eE', 'a\\nb'],
            ['-Ee', 'a\\nb'],
            ['-enE', 'a\\nb'],
            ['-'],
            ['--'],
            ['-x'],
            ['-nx'],
            ['--help', 'extra'],
            ['--version', 'extra'],
            ['--he'],
            ['--ver'],
            ['hello', '-n'],
            ['hello', '-e', 'a\\nb'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args)

    def test_escapes(self):
        cases = [
            ['-e', r'\\'],
            ['-e', r'\a\b\e\f\n\r\t\v'],
            ['-e', r'before\cafter', 'ignored'],
            ['-e', r'a', r'b\cc', 'd'],
            ['-e', r'\0'],
            ['-e', r'\00'],
            ['-e', r'\0101'],
            ['-e', r'\0777'],
            ['-e', r'\08'],
            ['-e', r'\101\102\103'],
            ['-e', r'\7'],
            ['-e', r'\77'],
            ['-e', r'\1234'],
            ['-e', r'\x41\x42\x61'],
            ['-e', r'\x0'],
            ['-e', r'\x00'],
            ['-e', r'\xff'],
            ['-e', r'\x'],
            ['-e', r'\xzz'],
            ['-e', r'\q'],
            ['-e', 'trailing\\'],
            ['-E', r'a\nb\tc'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args)

    def test_posixly_correct(self):
        env = dict(os.environ, POSIXLY_CORRECT='1', TERM='dumb')
        cases = [
            [r'a\nb'],
            ['-n', r'a\nb'],
            ['-e', r'a\nb'],
            ['-E', r'a\nb'],
            ['--help'],
            ['--version'],
            ['-n', r'hi\cignored'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_gnu_help(self):
        env = dict(os.environ, TERM='dumb', LC_ALL='C')
        self.assert_matches_gnu(['--help'], env=env)

    def test_version_and_closed_stdout(self):
        res = run(str(BIN / 'echo'), ['--version'])
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'echo (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        for args in [['hello'], ['--help'], ['--version']]:
            with self.subTest(closed=args):
                res = subprocess.run(
                    [str(BIN / 'echo'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)

    @unittest.skipUnless(sys.platform.startswith('linux') or sys.platform == 'darwin',
                         'catalog support requires Linux or macOS')
    def test_localized_help(self):
        locales = subprocess.run(['locale', '-a'], capture_output=True, text=True,
                                 timeout=5, check=True).stdout.splitlines()
        usable = next((value for value in locales
                       if value.lower() not in ('c', 'posix', 'c.utf8', 'c.utf-8')), None)
        if usable is None:
            self.skipTest('no non-C locale is installed')
        with tempfile.TemporaryDirectory(prefix='coreutils-locale-') as directory:
            catalog = Path(directory) / 'zz' / 'LC_MESSAGES' / 'coreutils.mo'
            catalog.parent.mkdir(parents=True)
            catalog.write_bytes(make_catalog({
                '': 'Content-Type: text/plain; charset=UTF-8\n',
                'Echo the STRING(s) to standard output.\n\n': 'translated echo\n\n',
            }))
            env = dict(os.environ, LC_ALL=usable, LANGUAGE='zz', COREUTILS_LOCALEDIR=directory)
            res = run(str(BIN / 'echo'), ['--help'], env=env)
            self.assertEqual(res.returncode, 0)
            self.assertIn(b'translated echo', res.stdout)


if __name__ == '__main__':
    unittest.main()
