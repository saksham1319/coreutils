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


class RmdirTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('rmdir')
        if not ref:
            self.skipTest('GNU rmdir is not installed')
        expected = subprocess.run(['rmdir', *args], executable=ref, capture_output=True, env=env, timeout=5)
        actual = subprocess.run(['rmdir', *args], executable=str(BIN / 'rmdir'), capture_output=True, env=env, timeout=5)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'rmdir args={args!r}',
        )

    def test_options_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        cases = [
            [],
            ['/nonexistent_prismio_rmdir_test'],
            ['-x'],
            ['--bad'],
            ['--verbose=1'],
            ['--help'],
            ['--he'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=env)

    def test_remove_parents_verbose_and_ignore_non_empty(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        ref = find_gnu('rmdir')
        with tempfile.TemporaryDirectory(prefix='prismio-rmdir-') as root:
            # Keep root non-empty so -pv stops cleanly inside the temp dir.
            (Path(root) / 'sentinel').write_text('')
            # -p -v matches GNU stdout/stderr exactly.
            for label, exe in [('gnu', ref), ('prismio', str(BIN / 'rmdir'))]:
                base = Path(root) / label
                leaf = base / 'a' / 'b' / 'c'
                leaf.mkdir(parents=True)
                res = subprocess.run(
                    ['rmdir', '-pv', str(leaf)],
                    executable=exe,
                    capture_output=True,
                    env=env,
                    timeout=5,
                )
                # Strip the base dir only after checking both succeed identically relative to base.
                if label == 'gnu':
                    gnu_rc = res.returncode
                    gnu_out = res.stdout.replace(str(base).encode(), b'<BASE>')
                    gnu_err = res.stderr.replace(str(base).encode(), b'<BASE>')
                else:
                    self.assertEqual(res.returncode, gnu_rc)
                    self.assertEqual(res.stdout.replace(str(base).encode(), b'<BASE>'), gnu_out)
                    self.assertEqual(res.stderr.replace(str(base).encode(), b'<BASE>'), gnu_err)

            # --ignore-fail-on-non-empty
            nonempty = Path(root) / 'nonempty'
            nonempty.mkdir()
            (nonempty / 'keep').write_text('x')
            self.assert_matches_gnu(['--ignore-fail-on-non-empty', str(nonempty)], env=env)
            self.assertTrue(nonempty.exists())
            self.assert_matches_gnu([str(nonempty)], env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['rmdir', '--version'], executable=str(BIN / 'rmdir'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'rmdir (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        for args in [['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'rmdir'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
