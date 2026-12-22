#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from mo_catalog import make_catalog

from helptext import outline

from gnu import GNU_BIN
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

    def test_gnu_help(self):
        for name in ['true', 'false']:
            reference = shutil.which('g' + name)
            if not reference:
                self.skipTest('GNU true and false are not installed')
            args = [name, '--help']
            expected = subprocess.run(args, executable=reference, capture_output=True, timeout=5)
            actual = subprocess.run(args, executable=str(BIN / name), capture_output=True, timeout=5)
            self.assertEqual((actual.returncode, outline(actual.stdout)),
                             (expected.returncode, outline(expected.stdout)))


if __name__ == '__main__':
    unittest.main()
