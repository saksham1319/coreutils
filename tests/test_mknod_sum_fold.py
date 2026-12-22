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


class MknodSumFoldTests(unittest.TestCase):
    def assert_matches_gnu(self, name, args, data=None, env=None):
        ref = find_gnu(name)
        if not ref:
            self.skipTest(f'GNU {name} is not installed')
        expected = subprocess.run([name, *args], executable=ref, input=data, capture_output=True, env=env, timeout=5)
        actual = subprocess.run([name, *args], executable=str(BIN / name), input=data, capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'{name} args={args!r}',
        )

    def test_mknod(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-mknod-') as root:
            fifo = Path(root) / 'myfifo'
            res = subprocess.run(['mknod', '-m', '640', str(fifo), 'p'],
                                 executable=str(BIN / 'mknod'), capture_output=True, env=env, timeout=5)
            self.assertEqual((res.returncode, res.stdout, res.stderr), (0, b'', b''))
            self.assertTrue(stat.S_ISFIFO(fifo.stat().st_mode))
            self.assertEqual(stat.S_IMODE(fifo.stat().st_mode), 0o640)

            for args in [
                [],
                [str(fifo)],
                [str(fifo), 'c'],
                [str(fifo), 'p', '1', '2'],
                [str(fifo), 'z', '1', '2'],
                [str(fifo), 'c', 'abc', '0'],
                [str(fifo), 'c', '1', 'xyz'],
                ['-m', '4755', str(fifo), 'p'],
                ['-x'],
                ['--bad'],
                ['--help'],
                ['--he'],
            ]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('mknod', args, env=env)

    def test_sum(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        data = b'ABC\n' + bytes(range(256)) * 10
        with tempfile.TemporaryDirectory(prefix='prismio-sum-') as root:
            f = Path(root) / 'sample.bin'
            f.write_bytes(data)
            for args in [
                [],
                ['-r'],
                ['-s'],
                ['--sysv'],
                ['-'],
                [str(f)],
                ['-s', str(f)],
                [str(f), '-'],
                [str(Path(root) / 'missing')],
                ['-x'],
                ['--bad'],
                ['--help'],
                ['--he'],
            ]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('sum', args, data=data, env=env)

    def test_fold(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        sample = b'one two three four five six seven\na\tb\tc\tdddd\n1234567890\n\nabcdefghij'
        with tempfile.TemporaryDirectory(prefix='prismio-fold-') as root:
            f = Path(root) / 'sample.txt'
            f.write_bytes(sample)
            for args in [
                [],
                ['-w', '10'],
                ['-w10'],
                ['--width=10'],
                ['-10'],
                ['-s', '-w', '12'],
                ['-b', '-w', '8'],
                ['-c', '-w', '8'],
                ['-s', '-b', '-w', '10'],
                [str(f)],
                ['-w', '7', str(f)],
                ['-w', '0'],
                ['-w', 'abc'],
                ['-x'],
                ['--bad'],
                ['--help'],
                ['--he'],
            ]:
                with self.subTest(args=args):
                    self.assert_matches_gnu('fold', args, data=sample, env=env)


if __name__ == '__main__':
    unittest.main()
