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


class IdTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('id')
        if not ref:
            self.skipTest('GNU id is not installed')
        expected = subprocess.run(['id', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['id', *args], executable=str(BIN / 'id'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'id args={args!r}',
        )

    def test_modes_and_users(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        entry = pwd.getpwuid(os.getuid())
        user = entry.pw_name
        uid_str = str(entry.pw_uid)
        cases = [
            [],
            ['-a'],
            ['-u'],
            ['-un'],
            ['-ur'],
            ['-urn'],
            ['-g'],
            ['-gn'],
            ['-gr'],
            ['-grn'],
            ['-G'],
            ['-Gn'],
            ['-Gr'],
            ['-Gz'],
            ['-Gnz'],
            ['-uz'],
            ['-gz'],
            [user],
            [uid_str],
            ['root'],
            ['-un', user],
            ['-gn', user],
            ['-G', user, 'root'],
            ['-Gz', user, 'root'],
            ['-Gnz', user, 'root'],
            [''],
            ['--help'],
            ['--he'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

        missing = subprocess.run(
            ['id', 'no_such_prismio_user'],
            executable=str(BIN / 'id'),
            capture_output=True,
            env=env,
            timeout=5,
        )
        self.assertEqual(missing.returncode, 1)
        self.assertEqual(missing.stdout, b'')
        self.assertIn(b"id: 'no_such_prismio_user': no such user", missing.stderr)

    def test_error_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            ['-ug'],
            ['-uG'],
            ['-gG'],
            ['-n'],
            ['-r'],
            ['-z'],
            ['-Z'],
            ['--context'],
            ['-x'],
            ['--bad'],
            ['--user=1'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['id', '--version'], executable=str(BIN / 'id'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'id (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'id')],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
