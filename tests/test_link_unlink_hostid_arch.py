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


class SimpleMissingCoreutilsTests(unittest.TestCase):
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

    def test_arch_and_hostid(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        for name in ['arch', 'hostid']:
            for args in [[], ['--help'], ['--he'], ['extra'], ['-x'], ['--bad'], ['--help=1']]:
                with self.subTest(name=name, args=args):
                    self.assert_matches_gnu(name, args, env=env)
            ver = subprocess.run([name, '--version'], executable=str(BIN / name), capture_output=True, timeout=5)
            self.assertEqual(ver.returncode, 0)
            self.assertIn(f'{name} (Prismio coreutils)'.encode(), ver.stdout)

    def test_link_and_unlink(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-link-') as root:
            src = Path(root) / 'src.txt'
            dst = Path(root) / 'dst.txt'
            src.write_text('hello')
            res = subprocess.run(['link', str(src), str(dst)], executable=str(BIN / 'link'), capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
            self.assertEqual(dst.read_text(), 'hello')
            self.assertEqual(os.stat(src).st_ino, os.stat(dst).st_ino)
            self.assert_matches_gnu('link', [str(src), str(dst)], env=env)
            self.assert_matches_gnu('link', [], env=env)
            self.assert_matches_gnu('link', ['only'], env=env)
            self.assert_matches_gnu('link', ['a', 'b', 'c'], env=env)
            self.assert_matches_gnu('link', ['--help'], env=env)
            self.assert_matches_gnu('unlink', [], env=env)
            self.assert_matches_gnu('unlink', ['a', 'b'], env=env)
            self.assert_matches_gnu('unlink', [str(Path(root) / 'missing')], env=env)
            self.assert_matches_gnu('unlink', ['--help'], env=env)
            res = subprocess.run(['unlink', str(dst)], executable=str(BIN / 'unlink'), capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
            self.assertFalse(dst.exists())


if __name__ == '__main__':
    unittest.main()
