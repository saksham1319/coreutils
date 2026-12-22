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


class TruncateNiceNohupTests(unittest.TestCase):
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

    def test_truncate(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-trunc-') as root:
            f = Path(root) / 'file.bin'
            r = Path(root) / 'ref.bin'
            r.write_bytes(b'x' * 100)

            res = subprocess.run(['truncate', '-s', '1K', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 1024))

            res = subprocess.run(['truncate', '-s', '-24', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 1000))

            res = subprocess.run(['truncate', '-s', '<500', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 500))

            res = subprocess.run(['truncate', '-s', '>700', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 700))

            res = subprocess.run(['truncate', '-s', '/256', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 512))

            res = subprocess.run(['truncate', '-s', '%300', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 600))

            res = subprocess.run(['truncate', '-r', str(r), '-s', '+50', str(f)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, f.stat().st_size), (0, 150))

            missing = Path(root) / 'missing'
            res = subprocess.run(['truncate', '-c', '-s', '10', str(missing)], executable=str(BIN / 'truncate'),
                                 capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, missing.exists()), (0, False))

            for args in [[], ['-r', str(r), '-s', '10', str(f)], ['-o', str(f)], ['-s', '/0', str(f)],
                         ['-s', '+<10', str(f)], ['-x'], ['--bad'], ['--help'], ['--he']]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('truncate', args, env=env)

    def test_nice(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        for args in [[], ['-n', '5', 'sh', '-c', 'echo ok'], ['-5', 'true'], ['-n', 'abc', 'true'],
                     ['-n', '5'], ['no_such_prismio_cmd'], ['-x'], ['--bad'], ['--help'], ['--he']]:
            with self.subTest(args=args):
                self.assert_matches_gnu('nice', args, env=env)

    def test_nohup(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        for args in [[], ['no_such_prismio_cmd'], ['-x'], ['--bad'], ['--help'], ['--he']]:
            with self.subTest(args=args):
                self.assert_matches_gnu('nohup', args, env=env)
        env_posix = dict(env, POSIXLY_CORRECT='1')
        self.assert_matches_gnu('nohup', [], env=env_posix)
        res = subprocess.run(['nohup', 'echo', 'hi'], executable=str(BIN / 'nohup'),
                             stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=5)
        self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'hi\n', b''))


if __name__ == '__main__':
    unittest.main()
