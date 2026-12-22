#!/usr/bin/env python3
import os
from pathlib import Path
import pwd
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


class GroupsTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('groups')
        if not ref:
            self.skipTest('GNU groups is not installed')
        expected = subprocess.run(['groups', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['groups', *args], executable=str(BIN / 'groups'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'groups args={args!r}',
        )

    def test_current_and_named_users(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        user = pwd.getpwuid(os.getuid()).pw_name
        cases = [
            [],
            ['--'],
            [user],
            [user, 'root'],
            ['no_such_prismio_user'],
            [user, 'no_such_prismio_user', 'root'],
            ['--help'],
            ['--he'],
            ['-x'],
            ['--bad'],
            ['--help=1'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['groups', '--version'], executable=str(BIN / 'groups'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'groups (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'groups')],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
