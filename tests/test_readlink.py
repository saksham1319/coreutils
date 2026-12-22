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


class ReadlinkTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None, cwd=None):
        ref = find_gnu('readlink')
        if not ref:
            self.skipTest('GNU readlink is not installed')
        expected = subprocess.run(['readlink', *args], executable=ref, cwd=cwd, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['readlink', *args], executable=str(BIN / 'readlink'), cwd=cwd, capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'readlink args={args!r}',
        )

    def test_symlinks_and_canonicalize_modes(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        env.pop('POSIXLY_CORRECT', None)
        env_posix = dict(env, POSIXLY_CORRECT='1')
        with tempfile.TemporaryDirectory(prefix='prismio-readlink-') as root:
            real_dir = Path(root) / 'dir'
            real_dir.mkdir()
            target = real_dir / 'file.txt'
            target.write_text('hello')
            link = Path(root) / 'link'
            link.symlink_to(target)
            rel_link = Path(root) / 'rel_link'
            rel_link.symlink_to('dir/file.txt')
            broken = Path(root) / 'broken'
            broken.symlink_to('no_such_target')
            loop_a = Path(root) / 'loop_a'
            loop_b = Path(root) / 'loop_b'
            loop_a.symlink_to(loop_b)
            loop_b.symlink_to(loop_a)

            cases = [
                [str(link)],
                [str(rel_link)],
                [str(broken)],
                [str(target)],
                ['-n', str(link)],
                ['-z', str(link)],
                ['-n', str(link), str(rel_link)],
                ['-f', str(link)],
                ['-f', str(real_dir / 'missing_last')],
                ['-f', str(Path(root) / 'missing_mid' / 'missing_last')],
                ['-e', str(link)],
                ['-e', str(broken)],
                ['-e', str(real_dir / 'missing_last')],
                ['-m', str(Path(root) / 'missing_mid' / 'missing_last')],
                ['-m', str(Path(root) / 'a' / '..' / 'b')],
                ['-f', '-v', str(loop_a)],
                ['-v', str(target)],
                ['-q', str(target)],
                ['-s', str(target)],
                ['-v', str(Path(root) / 'nope')],
                [],
                ['-x'],
                ['--bad'],
                ['--zero=1'],
                ['--help'],
                ['--he'],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu(args, env=env)
            self.assert_matches_gnu([str(target)], env=env_posix)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['readlink', '--version'], executable=str(BIN / 'readlink'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'readlink (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'readlink'), '--help'],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
