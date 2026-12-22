#!/usr/bin/env python3
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

B2SUM = str(Path(__file__).resolve().parents[1] / '.prismio/build/release/b2sum')


def run(*args, data=None, cwd=None):
    return subprocess.run([B2SUM, *args], input=data, capture_output=True, cwd=cwd, timeout=20)


class B2sumTests(unittest.TestCase):
    def test_digests_match_hashlib(self):
        for size in [0, 1, 127, 128, 129, 255, 256, 65535, 65536, 200000]:
            data = bytes((i * 31 + 7) % 256 for i in range(size))
            for bits in [8, 160, 256, 512]:
                with self.subTest(size=size, bits=bits):
                    result = run('-l', str(bits), data=data)
                    digest = hashlib.blake2b(data, digest_size=bits // 8).hexdigest()
                    self.assertEqual((result.returncode, result.stdout), (0, f'{digest}  -\n'.encode()))

    def test_check_reads_both_line_styles(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-b2-') as directory:
            Path(directory, 'f').write_bytes(b'content\n')
            for style in [[], ['--tag'], ['-l', '256'], ['--tag', '-l', '256']]:
                with self.subTest(style=style):
                    Path(directory, 'sums').write_bytes(run(*style, 'f', cwd=directory).stdout)
                    result = run('-c', 'sums', cwd=directory)
                    self.assertEqual((result.returncode, result.stdout), (0, b'f: OK\n'))
            Path(directory, 'f').write_bytes(b'changed\n')
            self.assertEqual(run('-c', 'sums', cwd=directory).returncode, 1)

    def test_invalid_length(self):
        for bits in ['7', '520', 'x']:
            with self.subTest(bits=bits):
                self.assertEqual(run('-l', bits, data=b'').returncode, 1)


if __name__ == '__main__':
    unittest.main()
