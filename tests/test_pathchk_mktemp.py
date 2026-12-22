#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest

from helptext import outline

from gnu import GNU_BIN
BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


def find_gnu(name):
    gnubin = Path(GNU_BIN) / name
    if gnubin.exists():
        return str(gnubin)
    return shutil.which('g' + name)


class PathchkMktempTests(unittest.TestCase):
    def assert_matches_gnu(self, name, args, env=None):
        ref = find_gnu(name)
        if not ref:
            self.skipTest(f'GNU {name} is not installed')
        expected = subprocess.run([name, *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run([name, *args], executable=str(BIN / name), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'{name} args={args!r}',
        )

    def test_pathchk(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            [],
            ['valid/name.txt'],
            ['-p', 'valid/name_1.txt'],
            ['-p', 'bad space'],
            ['-p', 'a' * 15],
            ['-p', ''],
            ['-P', ''],
            ['-P', '-lead'],
            ['-P', 'dir/-lead'],
            ['--portability', 'good/ok'],
            ['--portability', '-bad'],
            ['--portability', 'bad!'],
            ['-x'],
            ['--bad'],
            ['--help'],
            ['--he'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu('pathchk', args, env=env)

    def test_mktemp(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-mktemp-') as root:
            # Default template under TMPDIR
            t_env = dict(env, TMPDIR=root)
            res = subprocess.run(['mktemp'], executable=str(BIN / 'mktemp'),
                                 capture_output=True, env=t_env, timeout=5)
            self.assertEqual(res.returncode, 0)
            created = Path(res.stdout.decode().strip())
            self.assertTrue(created.is_file())
            self.assertEqual(stat.S_IMODE(created.stat().st_mode), 0o600)
            self.assertEqual(created.parent, Path(root))

            # Directory with --suffix
            res = subprocess.run(['mktemp', '-d', '-p', root, '--suffix=.dir', 'sub.XXXX'],
                                 executable=str(BIN / 'mktemp'), capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            d = Path(res.stdout.decode().strip())
            self.assertTrue(d.is_dir())
            self.assertTrue(d.name.startswith('sub.') and d.name.endswith('.dir'))
            self.assertEqual(stat.S_IMODE(d.stat().st_mode), 0o700)

            # Dry run
            res = subprocess.run(['mktemp', '-u', '-p', root, 'dry.XXXX'],
                                 executable=str(BIN / 'mktemp'), capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertFalse(Path(res.stdout.decode().strip()).exists())

            # Diagnostics
            for args in [
                ['a', 'b'],
                ['fooXX'],
                ['--suffix=.txt', 'foo.bar'],
                ['--suffix=a/b', 'fooXXX'],
                ['-p', root, '/absXXX'],
                ['-t', 'a/bXXX'],
                ['-x'],
                ['--bad'],
                ['--help'],
                ['--he'],
            ]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('mktemp', args, env=env)


if __name__ == '__main__':
    unittest.main()
