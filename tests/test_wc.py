#!/usr/bin/env python3
from pathlib import Path
import subprocess
import os
import shutil
import tempfile
import unittest

from gnu import GNU_BIN
WC = str(Path(__file__).resolve().parents[1] / '.prismio/build/release/wc')


class WcTests(unittest.TestCase):
    def test_binary_byte_and_newline_counts(self):
        data = (bytes(range(256)) + b'\x00\xff') * 513 + b'partial'
        for option, expected in [('-c', len(data)), ('-l', data.count(b'\n'))]:
            with self.subTest(option=option):
                result = subprocess.run([WC, option], input=data, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(int(result.stdout), expected)

    def test_words_and_characters_with_binary_data(self):
        data = b'one\x00two \xffthree\n'
        env = dict(os.environ, LC_ALL='C')
        for option, expected in [('-w', 2), ('-m', len(data))]:
            result = subprocess.run([WC, option], input=data, env=env, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(int(result.stdout), expected)

    def test_utf8_and_invalid_sequence(self):
        locales = subprocess.run(['locale', '-a'], capture_output=True, text=True, timeout=5).stdout.splitlines()
        utf8 = next((name for name in locales if name.lower().replace('-', '').endswith('utf8')
                     and not name.lower().startswith('c.')), None)
        if utf8 is None:
            self.skipTest('no non-C UTF-8 locale installed')
        env = dict(os.environ, LC_ALL=utf8)
        data = b'a\xc3\xa9\xff b\xe2\x82'
        for option, expected in [('-w', 2), ('-m', 4)]:
            result = subprocess.run([WC, option], input=data, env=env, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, int(result.stdout)), (0, expected))
        crossing = b'a' * 65535 + 'é'.encode() + b' z'
        result = subprocess.run([WC, '-m'], input=crossing, env=env, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, int(result.stdout)), (0, 65538))

    @unittest.skipUnless(shutil.which('gwc'), 'GNU wc not installed')
    def test_gnu_binary_differential(self):
        data = bytes(range(256)) * 259 + b'word\x00last'
        for locale in ['C', 'en_US.UTF-8']:
            env = dict(os.environ, LC_ALL=locale)
            for option in ['-l', '-c', '-w', '-m']:
                with self.subTest(locale=locale, option=option):
                    actual = subprocess.run([WC, option], input=data, env=env, capture_output=True, timeout=5)
                    expected = subprocess.run([shutil.which('gwc'), option], input=data, env=env,
                                              capture_output=True, timeout=5)
                    self.assertEqual((actual.returncode, int(actual.stdout)),
                                     (expected.returncode, int(expected.stdout)))

    def test_default_combined_options_and_max_width(self):
        data = 'a b\ncafé\tX\n'.encode()
        default = subprocess.run([WC], input=data, capture_output=True, timeout=5)
        combined = subprocess.run([WC, '-lwc'], input=data, capture_output=True, timeout=5)
        self.assertEqual(default.stdout, b'      2       4      12\n')
        self.assertEqual(combined.stdout, default.stdout)
        width = subprocess.run([WC, '-L'], input=data, capture_output=True, timeout=5)
        self.assertEqual((width.returncode, int(width.stdout)), (0, 9))

    def test_multiple_files_and_total(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-wc-') as directory:
            a = Path(directory) / 'a'
            b = Path(directory) / 'b'
            a.write_bytes(b'one two\n')
            b.write_bytes(b'three\n')
            result = subprocess.run([WC, '-lwc', str(a), str(b)], capture_output=True, timeout=5)
            # GNU aligns all fields to the width of the total input size.
            expected = f' 1  2  8 {a}\n 1  1  6 {b}\n 2  3 14 total\n'.encode()
            self.assertEqual((result.returncode, result.stdout), (0, expected))

    def test_total_modes(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-wc-') as directory:
            a = Path(directory) / 'a'
            b = Path(directory) / 'b'
            a.write_bytes(b'one two\n')
            b.write_bytes(b'three\n')
            only = subprocess.run([WC, '-lwc', '--total=only', str(a), str(b)],
                                  capture_output=True, timeout=5)
            self.assertEqual((only.returncode, only.stdout), (0, b'2 3 14\n'))
            never = subprocess.run([WC, '-l', '--total=never', str(a), str(b)],
                                   capture_output=True, timeout=5)
            self.assertNotIn(b'total', never.stdout)
            always = subprocess.run([WC, '-l', '--total=always', str(a)],
                                    capture_output=True, timeout=5)
            self.assertTrue(always.stdout.endswith(b'1 total\n'))
            invalid = subprocess.run([WC, '--total=bad'], capture_output=True, timeout=5)
            self.assertNotEqual(invalid.returncode, 0)

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-wc-') as directory:
            result = subprocess.run([WC, '-c', str(Path(directory) / 'missing')],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stderr)


if __name__ == '__main__':
    unittest.main()
