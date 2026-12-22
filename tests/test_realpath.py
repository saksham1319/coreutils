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


class RealpathTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None, cwd=None):
        ref = find_gnu('realpath')
        if not ref:
            self.skipTest('GNU realpath is not installed')
        expected = subprocess.run(['realpath', *args], executable=ref, cwd=cwd, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['realpath', *args], executable=str(BIN / 'realpath'), cwd=cwd, capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'realpath args={args!r}',
        )

    def test_modes_and_relative(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.TemporaryDirectory(prefix='prismio-realpath-') as root:
            a = Path(root) / 'a'
            b = Path(root) / 'a' / 'b'
            c = Path(root) / 'c'
            b.mkdir(parents=True)
            c.mkdir()
            f = b / 'file.txt'
            f.write_text('hi')
            link = c / 'to_b'
            link.symlink_to(b)

            cases = [
                [str(f)],
                [str(link / 'file.txt')],
                ['-s', str(link / 'file.txt')],
                ['--no-symlinks', str(link / 'file.txt')],
                ['-L', str(link / '..')],
                ['-P', str(link / '..')],
                ['-e', str(f)],
                ['-e', str(b / 'missing')],
                ['-E', str(b / 'missing')],
                ['-m', str(Path(root) / 'x' / 'y' / '..' / 'z')],
                ['-q', '-e', str(b / 'missing')],
                ['-z', str(f), str(c)],
                [f'--relative-to={a}', str(f)],
                [f'--relative-to={c}', str(f)],
                [f'--relative-base={a}', str(f), str(c)],
                [f'--relative-to={b}', f'--relative-base={a}', str(f), str(c)],
                ['--relative-to', str(a), str(b)],
                ['-e', f'--relative-to={f}', str(c)],
                [],
                ['-x'],
                ['--bad'],
                ['--relative-to'],
                ['--zero=1'],
                ['--help'],
                ['--he'],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu(args, env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['realpath', '--version'], executable=str(BIN / 'realpath'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'realpath (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'realpath'), '--help'],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
