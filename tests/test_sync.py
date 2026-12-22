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


class SyncTests(unittest.TestCase):
    def assert_matches_gnu(self, args, env=None):
        ref = find_gnu('sync')
        if not ref:
            self.skipTest('GNU sync is not installed')
        expected = subprocess.run(['sync', *args], executable=ref, capture_output=True, env=env, timeout=10)
        actual = subprocess.run(['sync', *args], executable=str(BIN / 'sync'), capture_output=True, env=env, timeout=10)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'sync args={args!r}',
        )

    def test_options_and_diagnostics(self):
        env = dict(os.environ, LC_ALL='C', TERM='dumb')
        with tempfile.NamedTemporaryFile(prefix='prismio-sync-') as tmp:
            cases = [
                [],
                [tmp.name],
                ['-d', tmp.name],
                ['--data', tmp.name],
                ['-f', tmp.name],
                ['--file-system', tmp.name],
                [tmp.name, '-d'],
                ['-d'],
                ['-d', '-f'],
                ['--data', '--file-system', tmp.name],
                ['/nonexistent_prismio_sync_test'],
                ['/nonexistent_prismio_sync_test', tmp.name],
                ['-x'],
                ['--bad'],
                ['--data=1'],
                ['--help'],
                ['--he'],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu(args, env=env)

    def test_version_and_closed_stdout(self):
        res = subprocess.run(['sync', '--version'], executable=str(BIN / 'sync'), capture_output=True, timeout=5)
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'sync (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        for args in [['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'sync'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
