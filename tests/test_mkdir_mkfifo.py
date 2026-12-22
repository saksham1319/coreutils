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


class MkdirMkfifoTests(unittest.TestCase):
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

    def test_mkdir_modes_parents_verbose(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-mkdir-') as root:
            d1 = Path(root) / 'd1'
            res = subprocess.run(['mkdir', '-m', '700', str(d1)], executable=str(BIN / 'mkdir'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
            self.assertEqual(stat.S_IMODE(d1.stat().st_mode), 0o700)

            d2 = Path(root) / 'd2'
            res = subprocess.run(['mkdir', '-m', 'u=rwx,g=rx,o=', str(d2)], executable=str(BIN / 'mkdir'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(stat.S_IMODE(d2.stat().st_mode), 0o750)

            nested = Path(root) / 'p' / 'q' / 'r'
            res = subprocess.run(['mkdir', '-pv', '-m', '711', str(nested)], executable=str(BIN / 'mkdir'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(stat.S_IMODE(nested.stat().st_mode), 0o711)
            self.assertIn(b"created directory '", res.stdout)

            # Re-running mkdir -p succeeds silently.
            res = subprocess.run(['mkdir', '-p', str(nested)], executable=str(BIN / 'mkdir'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))

            for args in [[], ['-m', 'bad', str(d1)], ['-m'], ['-x'], ['--bad'], ['--help'], ['--he']]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('mkdir', args, env=env)

    def test_mkfifo_modes_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-mkfifo-') as root:
            p1 = Path(root) / 'fifo1'
            res = subprocess.run(['mkfifo', '-m', '600', str(p1)], executable=str(BIN / 'mkfifo'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
            self.assertTrue(stat.S_ISFIFO(p1.stat().st_mode))
            self.assertEqual(stat.S_IMODE(p1.stat().st_mode), 0o600)

            for args in [[], ['-m', '4755', str(Path(root) / 'bad')], ['-m', 'zzz', str(Path(root) / 'bad')],
                         ['-x'], ['--bad'], ['--help'], ['--he']]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('mkfifo', args, env=env)


if __name__ == '__main__':
    unittest.main()
