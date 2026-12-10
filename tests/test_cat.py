#!/usr/bin/env python3
from pathlib import Path
import subprocess
import shutil
import os
import sys
import tempfile
import unittest

from mo_catalog import make_catalog

CAT = str(Path(__file__).resolve().parents[1] / '.prismio/build/release/cat')


class CatTests(unittest.TestCase):
    def test_binary_stdin(self):
        data = bytes(range(256)) * 513
        result = subprocess.run([CAT], input=data, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout), (0, data))

    def test_binary_files_and_stdin_operand(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-cat-') as directory:
            a = Path(directory) / 'a'
            b = Path(directory) / 'b'
            a.write_bytes(b'a\0\xff')
            b.write_bytes(b'\x80b\0')
            result = subprocess.run([CAT, str(a), '-', str(b)], input=b'\x00mid\xff',
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout),
                             (0, b'a\0\xff\x00mid\xff\x80b\0'))

    def test_numbering_squeezing_and_binary_characters(self):
        data = b'one\n\n\n\x00\xff\tX\nlast'
        result = subprocess.run([CAT, '-nsvET'], input=data, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout),
                         (0, b'     1\tone$\n     2\t$\n     3\t^@M-^?^IX$\n     4\tlast'))

    def test_line_state_and_crlf_across_files(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-cat-') as directory:
            paths = []
            for i, data in enumerate([b'part', b'ial\r', b'\n\n', b'\nlast']):
                path = Path(directory) / str(i)
                path.write_bytes(data)
                paths.append(str(path))
            result = subprocess.run([CAT, '-nsE', *paths], capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout),
                             (0, b'     1\tpartial^M$\n     2\t$\n     3\tlast'))

    @unittest.skipUnless(shutil.which('gcat'), 'GNU cat not installed')
    def test_gnu_binary_differential(self):
        data = bytes(range(256)) * 300 + b'\n\n\na\r\nlast\r'
        for options in [[], ['-n'], ['-b'], ['-s'], ['-E'], ['-v'], ['-A'],
                        ['-e'], ['-t'], ['-nsvET'], ['-bs']]:
            with self.subTest(options=options):
                actual = subprocess.run([CAT, *options], input=data, capture_output=True, timeout=5)
                expected = subprocess.run([shutil.which('gcat'), *options], input=data,
                                          capture_output=True, timeout=5)
                self.assertEqual((actual.returncode, actual.stdout),
                                 (expected.returncode, expected.stdout))

    @unittest.skipUnless(Path('/dev/full').exists(), 'requires /dev/full')
    def test_write_failure(self):
        with open('/dev/full', 'wb') as output:
            result = subprocess.run([CAT], input=b'data', stdout=output,
                                    stderr=subprocess.PIPE, timeout=5)
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr)

    def test_options_after_operand_and_terminator(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-cat-') as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'alpha\n')
            result = subprocess.run([CAT, str(path), '-n'], capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout), (0, b'     1\talpha\n'))
            dashfile = Path(directory) / '-n'
            dashfile.write_bytes(b'literal')
            result = subprocess.run([CAT, '--', '-n'], cwd=directory, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout), (0, b'literal'))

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
                'Concatenate FILE(s) to standard output.\n': 'translated cat help\n',
            }))
            env = dict(os.environ, LC_ALL=usable, LANGUAGE='zz', COREUTILS_LOCALEDIR=directory)
            result = subprocess.run([CAT, '--help'], env=env, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b'translated cat help', result.stdout)

    def test_standard_and_invalid_options(self):
        for option in ['--help', '--h', '--version']:
            with self.subTest(option=option):
                result = subprocess.run([CAT, option], capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 0)
                self.assertTrue(result.stdout)
        for option in ['--show', '--number=1', '--bad', '-x']:
            with self.subTest(option=option):
                result = subprocess.run([CAT, option], capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b'--help', result.stderr)

    @unittest.skipUnless(shutil.which('gcat'), 'GNU cat not installed')
    def test_gnu_help_and_option_errors(self):
        reference = shutil.which('gcat')
        for arg in ['--help', '--h', '--show', '--number=1', '--bad', '-x']:
            with self.subTest(arg=arg):
                actual = subprocess.run(['cat', arg], executable=CAT, capture_output=True, timeout=5)
                expected = subprocess.run(['cat', arg], executable=reference, capture_output=True, timeout=5)
                self.assertEqual((actual.returncode, actual.stdout, actual.stderr),
                                 (expected.returncode, expected.stdout, expected.stderr))

    def test_refuses_to_copy_a_file_to_itself(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-cat-') as directory:
            path = Path(directory) / 'same'
            path.write_bytes(b'unchanged')
            for options in [[], ['-n']]:
                with self.subTest(options=options), path.open('ab') as output:
                    result = subprocess.run([CAT, *options, str(path)], stdout=output,
                                            stderr=subprocess.PIPE, timeout=5)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b'input file is output file', result.stderr)
                self.assertEqual(path.read_bytes(), b'unchanged')
            with path.open('rb') as input_file, path.open('ab') as output:
                result = subprocess.run([CAT], stdin=input_file, stdout=output,
                                        stderr=subprocess.PIPE, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(path.read_bytes(), b'unchanged')
            # Matching positions are allowed by GNU: overwriting bytes already
            # read does not extend the input indefinitely.
            with path.open('rb') as input_file, path.open('r+b') as output:
                result = subprocess.run([CAT], stdin=input_file, stdout=output,
                                        stderr=subprocess.PIPE, timeout=5)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(path.read_bytes(), b'unchanged')

    def test_missing_file_does_not_skip_following_file(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-cat-') as directory:
            path = Path(directory) / 'present'
            path.write_bytes(b'good\0data')
            result = subprocess.run([CAT, str(path) + '.missing', str(path)],
                                    capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout), (1, b'good\0data'))
            self.assertTrue(result.stderr)


if __name__ == '__main__':
    unittest.main()
