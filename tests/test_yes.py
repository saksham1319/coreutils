#!/usr/bin/env python3
"""Behavior checks for the Prismio yes executable."""
import os
from pathlib import Path
import signal
import shutil
import sys
import tempfile
import subprocess
import unittest

from mo_catalog import make_catalog

from gnu import GNU_BIN
YES = str(Path(__file__).resolve().parents[1] / '.prismio/build/release/yes')


def output_prefix(args, size, env=None):
    proc = subprocess.Popen([YES, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    try:
        data = proc.stdout.read(size)
    finally:
        proc.kill()
        proc.communicate(timeout=5)
    return data

from helptext import outline


class YesTests(unittest.TestCase):
    def test_repeated_lines(self):
        for args, line in [([], b'y\n'), (['', 'a', ''], b' a \n'),
                           (['--', '-n'], b'-n\n'), (['--', '--help'], b'--help\n'),
                           (['x' * 4095], b'x' * 4095 + b'\n'),
                           (['x' * 8192], b'x' * 8192 + b'\n')]:
            with self.subTest(args=args):
                self.assertEqual(output_prefix(args, len(line) * 2), line * 2)
        env_posix = dict(os.environ, POSIXLY_CORRECT='1')
        self.assertEqual(output_prefix(['a', '--help'], len(b'a --help\n') * 2, env=env_posix), b'a --help\n' * 2)

    def test_buffer_boundaries(self):
        for size in [1, 1999, 4095, 4096, 8191, 8192, 16383, 16384]:
            with self.subTest(size=size):
                line = b'x' * size + b'\n'
                self.assertEqual(output_prefix(['x' * size], len(line) * 3), line * 3)

    def test_many_operands(self):
        for count in [100, 4000]:
            with self.subTest(count=count):
                args = [str(n) for n in range(count)]
                line = ' '.join(args).encode() + b'\n'
                self.assertEqual(output_prefix(args, len(line) * 2), line * 2)

    def test_large_stream_is_periodic(self):
        line = b'alpha beta\n'
        size = len(line) * 200000
        self.assertEqual(output_prefix(['alpha', 'beta'], size), line * 200000)

    def test_options(self):
        for arg in ['--help', '--h', '--version', '--ver']:
            with self.subTest(arg=arg):
                self.assertEqual(subprocess.run([YES, arg], capture_output=True).returncode, 0)
        self.assertEqual(subprocess.run([YES, 'a', '--help'], capture_output=True).returncode, 0)
        for arg in ['--bogus', '--help=value', '-n']:
            with self.subTest(arg=arg):
                result = subprocess.run([YES, arg], capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b'--help', result.stderr)

    def test_closed_stdout(self):
        def close_stdout():
            os.close(1)
        result = subprocess.run([YES], stderr=subprocess.PIPE, preexec_fn=close_stdout)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b'standard output', result.stderr)

    def test_help_and_version_report_write_errors(self):
        for option in ['--help', '--version']:
            with self.subTest(option=option):
                def close_stdout():
                    os.close(1)
                result = subprocess.run([YES, option], stderr=subprocess.PIPE,
                                        preexec_fn=close_stdout)
                self.assertEqual(result.returncode, 1)
                self.assertIn(os.strerror(9).encode(), result.stderr)

    @unittest.skipUnless(shutil.which('gyes'), 'GNU yes not installed')
    def test_gnu_diagnostics(self):
        gnu = shutil.which('gyes')
        version = subprocess.run([gnu, '--version'], capture_output=True, timeout=5)
        if b'GNU coreutils' not in version.stdout:
            self.skipTest('gyes is not GNU coreutils')
        path_help = subprocess.run([YES, '--help'], capture_output=True, timeout=5)
        reference_help = subprocess.run([gnu, '--help'], capture_output=True, timeout=5)
        self.assertEqual(outline(path_help.stdout), outline(reference_help.stdout))
        actual_help = subprocess.run(['yes', '--help'], executable=YES,
                                     capture_output=True, timeout=5)
        expected_help = subprocess.run(['yes', '--help'], executable=gnu,
                                       capture_output=True, timeout=5)
        self.assertEqual((actual_help.returncode, outline(actual_help.stdout)),
                         (expected_help.returncode, outline(expected_help.stdout)))
        for args in [['--bad'], ['-n'], ['--help=foo'], ['--='], ['--=value']]:
            with self.subTest(args=args):
                actual = subprocess.run(['yes', *args], executable=YES, capture_output=True, timeout=5)
                expected = subprocess.run(['yes', *args], executable=gnu, capture_output=True, timeout=5)
                self.assertEqual((actual.returncode, actual.stderr),
                                 (expected.returncode, expected.stderr))
        def close_stdout():
            os.close(1)
        actual = subprocess.run(['yes'], executable=YES, stderr=subprocess.PIPE,
                                preexec_fn=close_stdout, timeout=5)
        expected = subprocess.run(['yes'], executable=gnu, stderr=subprocess.PIPE,
                                  preexec_fn=close_stdout)
        self.assertEqual((actual.returncode, actual.stderr),
                         (expected.returncode, expected.stderr.replace(b'gyes:', b'yes:', 1)))

    @unittest.skipUnless(sys.platform.startswith('linux') or sys.platform == 'darwin',
                         'catalog support requires Linux or macOS')
    def test_gettext_catalog(self):
        messages = {
            '': 'Content-Type: text/plain; charset=UTF-8\n',
            'standard output': 'translated output',
            "%s: unrecognized option '%s%s'\n": "unknown %2$s%3$s for %1$s\n",
            "Try '%s --help' for more information.\n":
                "translated hint for %s\n",
        }
        with tempfile.TemporaryDirectory(prefix='coreutils-locale-') as directory:
            catalog = Path(directory) / 'zz' / 'LC_MESSAGES' / 'coreutils.mo'
            catalog.parent.mkdir(parents=True)
            catalog.write_bytes(make_catalog(messages))
            locales = subprocess.run(['locale', '-a'], capture_output=True, text=True,
                                     timeout=5, check=True).stdout.splitlines()
            usable = next((value for value in locales
                           if value.lower() not in ('c', 'posix', 'c.utf8', 'c.utf-8')), None)
            if usable is None:
                self.skipTest('no non-C locale is installed')
            env = dict(os.environ, LC_ALL=usable, LANGUAGE='zz', COREUTILS_LOCALEDIR=directory)
            error = subprocess.run([YES, '--unknown'], env=env, capture_output=True, timeout=5)
            self.assertEqual(error.returncode, 1)
            self.assertIn(('unknown --unknown for ' + YES).encode(), error.stderr)
            self.assertIn(('translated hint for ' + YES).encode(), error.stderr)
            def close_stdout():
                os.close(1)
            failure = subprocess.run([YES], env=env, stderr=subprocess.PIPE,
                                     preexec_fn=close_stdout, timeout=5)
            self.assertEqual(failure.returncode, 1)
            self.assertIn(b'translated output', failure.stderr)
            catalog.write_bytes(make_catalog(messages, '>'))
            big = subprocess.run([YES, '--unknown'], env=env, capture_output=True, timeout=5)
            self.assertIn(('translated hint for ' + YES).encode(), big.stderr)
            catalog.write_bytes(b'not a gettext catalog')
            fallback = subprocess.run([YES, '--unknown'], env=env, capture_output=True, timeout=5)
            self.assertIn(b"unrecognized option '--unknown'", fallback.stderr)

    @unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('strace')
                         and shutil.which('timeout'), 'requires Linux strace and timeout')
    def test_vmsplice_fallback(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-splice-') as directory:
            trace = Path(directory) / 'trace'
            result = subprocess.run(['timeout', '0.2', 'strace', '-qq', '-o', str(trace),
                                     '-e', 'trace=vmsplice', '-e', 'inject=vmsplice:error=ENOSYS',
                                     YES], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                    timeout=5)
            if b'Operation not permitted' in result.stderr:
                self.skipTest('ptrace is unavailable')
            self.assertEqual(result.returncode, 124, result.stderr)
            self.assertIn('ENOSYS', trace.read_text())

    @unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('strace'),
                         'requires Linux strace')
    def test_splice_failure_after_output_started(self):
        with tempfile.TemporaryDirectory(prefix='coreutils-splice-') as directory:
            trace = Path(directory) / 'trace'
            result = subprocess.run(['strace', '-qq', '-o', str(trace), '-e', 'trace=vmsplice',
                                     '-e', 'inject=vmsplice:error=EIO:when=2', YES],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=5)
            if b'Operation not permitted' in result.stderr:
                self.skipTest('ptrace is unavailable')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(os.strerror(5).encode(), result.stderr)
            self.assertIn('EIO', trace.read_text())

    def test_broken_pipe(self):
        proc = subprocess.Popen([YES], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        proc.stdout.close()
        _, err = proc.communicate(timeout=5)
        self.assertEqual(proc.returncode, -signal.SIGPIPE)
        self.assertEqual(err, b'')


if __name__ == '__main__':
    unittest.main()
