#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from mo_catalog import make_catalog

BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


class TrueFalseTests(unittest.TestCase):
    def test_status_and_ignored_arguments(self):
        for name, status in [('true', 0), ('false', 1)]:
            for args in [[], ['-x'], ['--help', 'ignored'], ['--version', 'ignored']]:
                with self.subTest(name=name, args=args):
                    result = subprocess.run([str(BIN / name), *args], capture_output=True, timeout=5)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (status, b'', b''))

    def test_standard_options(self):
        for name, status in [('true', 0), ('false', 1)]:
            for option in ['--help', '--version']:
                with self.subTest(name=name, option=option):
                    result = subprocess.run([str(BIN / name), option], capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, status)
                    self.assertTrue(result.stdout)

    def test_closed_stdout(self):
        for name in ['true', 'false']:
            def close_stdout():
                os.close(1)
            result = subprocess.run([str(BIN / name), '--help'], stderr=subprocess.PIPE,
                                    preexec_fn=close_stdout, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'write error', result.stderr)

    @unittest.skipUnless(sys.platform.startswith('linux') or sys.platform == 'darwin',
                         'catalog support requires Linux or macOS')
    def test_localized_help(self):
        locales = subprocess.run(['locale', '-a'], capture_output=True, text=True,
                                 timeout=5, check=True).stdout.splitlines()
        usable = next((value for value in locales
                       if value.lower() not in ('c', 'posix', 'c.utf8', 'c.utf-8')), None)
        if usable is None:
            self.skipTest('no non-C locale is installed')
        with tempfile.TemporaryDirectory(prefix='coreutils-locale-') as directory:
            catalog = Path(directory) / 'zz' / 'LC_MESSAGES' / 'coreutils.mo'
            catalog.parent.mkdir(parents=True)
            catalog.write_bytes(make_catalog({
                '': 'Content-Type: text/plain; charset=UTF-8\n',
                'Exit with a status code indicating success.': 'translated success',
                'Exit with a status code indicating failure.': 'translated failure',
            }))
            env = dict(os.environ, LC_ALL=usable, LANGUAGE='zz', COREUTILS_LOCALEDIR=directory)
            for name, expected, status in [('true', b'translated success', 0),
                                           ('false', b'translated failure', 1)]:
                with self.subTest(name=name):
                    result = subprocess.run([str(BIN / name), '--help'], env=env,
                                            capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, status)
                    self.assertIn(expected, result.stdout)

    def test_gnu_help(self):
        for name in ['true', 'false']:
            reference = shutil.which('g' + name)
            if not reference:
                self.skipTest('GNU true and false are not installed')
            args = [name, '--help']
            expected = subprocess.run(args, executable=reference, capture_output=True, timeout=5)
            actual = subprocess.run(args, executable=str(BIN / name), capture_output=True, timeout=5)
            self.assertEqual((actual.returncode, actual.stdout),
                             (expected.returncode, expected.stdout))


if __name__ == '__main__':
    unittest.main()
