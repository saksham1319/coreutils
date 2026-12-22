#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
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


class TeeTests(unittest.TestCase):
    def assert_matches_gnu(self, args, data=b'', env=None):
        ref = find_gnu('tee')
        if not ref:
            self.skipTest('GNU tee is not installed')
        expected = subprocess.run(['tee', *args], executable=ref, input=data, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['tee', *args], executable=str(BIN / 'tee'), input=data, capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'tee args={args!r}',
        )

    def test_copy_append_and_dash(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-tee-') as root:
            f1 = Path(root) / 'one'
            f2 = Path(root) / 'two'
            res = subprocess.run(['tee', str(f1), str(f2)], executable=str(BIN / 'tee'),
                                 input=b'hello\n\x00world\n', capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'hello\n\x00world\n', b''))
            self.assertEqual(f1.read_bytes(), b'hello\n\x00world\n')
            self.assertEqual(f2.read_bytes(), b'hello\n\x00world\n')

            res = subprocess.run(['tee', '-a', str(f1)], executable=str(BIN / 'tee'),
                                 input=b'more\n', capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(f1.read_bytes(), b'hello\n\x00world\nmore\n')

            # "-" is a literal file name per POSIX.
            dash = Path(root) / '-'
            res = subprocess.run(['tee', '-'], executable=str(BIN / 'tee'), cwd=root,
                                 input=b'dash\n', capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(dash.read_bytes(), b'dash\n')

    def test_options_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            (['-x'], b''),
            (['--bad'], b''),
            (['--append=1'], b''),
            (['--output-error=bogus'], b''),
            (['--output-error=w'], b''),
            (['--help'], b''),
            (['--he'], b''),
            (['/nonexistent_dir_prismio_tee/out'], b'hi\n'),
        ]
        for args, data in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, data=data, env=env)


if __name__ == '__main__':
    unittest.main()
