#!/usr/bin/env python3
"""A named input file must not wait for an unrelated, still-open stdin."""
from pathlib import Path
import subprocess
import tempfile
import unittest

BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


class NamedFileInputTests(unittest.TestCase):
    def test_named_file_does_not_read_stdin_first(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-input-') as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'alpha\nbeta\n')
            for name, options in [
                ('base64', []), ('cksum', []), ('cut', ['-d', 'x', '-f1']),
                ('expand', []), ('fmt', []), ('fold', ['-w', '4']), ('head', []), ('od', []),
                ('shuf', []), ('sort', []), ('sum', []), ('tac', []),
                ('tail', []), ('unexpand', []), ('uniq', []), ('wc', []),
            ]:
                with self.subTest(name=name):
                    proc = subprocess.Popen([str(BIN / name), *options, str(path)],
                                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE)
                    try:
                        status = proc.wait(timeout=3)
                        self.assertEqual(status, 0, proc.stderr.read())
                        self.assertTrue(proc.stdout.read())
                    finally:
                        if proc.poll() is None:
                            proc.kill()
                            proc.wait()
                        proc.stdin.close()
                        proc.stdout.close()
                        proc.stderr.close()

    def test_base64_decodes_named_file(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-input-') as directory:
            path = Path(directory) / 'input'
            path.write_bytes(b'aGVsbG8=\n')
            result = subprocess.run([str(BIN / 'base64'), '-d', str(path)],
                                    capture_output=True, timeout=3)
            self.assertEqual((result.returncode, result.stdout), (0, b'hello'))


if __name__ == '__main__':
    unittest.main()
