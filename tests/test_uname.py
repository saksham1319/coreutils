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


class UnameTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('uname')
        if not ref:
            self.skipTest('GNU uname is not installed')
        expected = subprocess.run(['uname', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['uname', *args], executable=str(BIN / 'uname'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'uname args={args!r}',
        )

    def test_all_flags_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            [],
            ['-a'],
            ['-A'],
            ['--all'],
            ['--all-labeled'],
            ['-s'],
            ['-n'],
            ['-r'],
            ['-v'],
            ['-m'],
            ['-p'],
            ['-i'],
            ['-o'],
            ['-snrm'],
            ['-aA'],
            ['-Aa'],
            ['--kernel-name'],
            ['--sysname'],
            ['--nodename'],
            ['--kernel-release'],
            ['--release'],
            ['--kernel-version'],
            ['--machine'],
            ['--processor'],
            ['--hardware-platform'],
            ['--operating-system'],
            ['extra'],
            ['-x'],
            ['--bad'],
            ['--all=1'],
            ['--help'],
            ['--he'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_darwin_env_overrides(self):
        env = dict(
            os.environ,
            LC_ALL='C',
            UNAME_SYSNAME='FakeOS',
            UNAME_NODENAME='fakehost',
            UNAME_RELEASE='1.2.3',
            UNAME_VERSION='FakeVer',
            UNAME_MACHINE='fakearch',
        )
        self.assert_matches_gnu(['-a'], env=env)
        self.assert_matches_gnu(['-A'], env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['uname', '--version'], executable=str(BIN / 'uname'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'uname (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'uname')],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
