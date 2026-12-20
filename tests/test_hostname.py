#!/usr/bin/env python3
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

from mo_catalog import make_catalog

BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'


def run_hostname(args, env=None, preexec_fn=None):
    return subprocess.run(
        ['hostname', *args],
        executable=str(BIN / 'hostname'),
        capture_output=True,
        env=env,
        preexec_fn=preexec_fn,
        timeout=5,
    )


class HostnameTests(unittest.TestCase):
    def test_prints_current_hostname(self):
        expected = socket.gethostname().encode() + b'\n'
        for args in [[], ['--']]:
            with self.subTest(args=args):
                res = run_hostname(args)
                self.assertEqual((res.returncode, res.stdout, res.stderr), (0, expected, b''))

    def test_standard_options_and_posixly_correct(self):
        env_c = dict(os.environ, LC_ALL='C')
        env_c.pop('POSIXLY_CORRECT', None)
        for args in [['--help'], ['--he'], ['foo', '--help']]:
            with self.subTest(args=args):
                res = run_hostname(args, env=env_c)
                self.assertEqual(res.returncode, 0)
                self.assertIn(b'Usage: hostname [NAME]', res.stdout)
                self.assertIn(b'Print or set the hostname of the current system.', res.stdout)
                self.assertEqual(res.stderr, b'')

        for args in [['--version'], ['--ver']]:
            with self.subTest(args=args):
                res = run_hostname(args, env=env_c)
                self.assertEqual(res.returncode, 0)
                self.assertIn(b'hostname (Prismio coreutils) 0.1.0\n', res.stdout)

        env_posix = dict(env_c, POSIXLY_CORRECT='1')
        res = run_hostname(['foo', '--help'], env=env_posix)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(
            res.stderr,
            b"hostname: extra operand '--help'\nTry 'hostname --help' for more information.\n",
        )

    def test_option_and_operand_diagnostics(self):
        env_c = dict(os.environ, LC_ALL='C')
        cases = [
            (['-x'], b"hostname: invalid option -- 'x'\nTry 'hostname --help' for more information.\n"),
            (['--bad'], b"hostname: unrecognized option '--bad'\nTry 'hostname --help' for more information.\n"),
            (['--help=1'], b"hostname: option '--help' doesn't allow an argument\nTry 'hostname --help' for more information.\n"),
            (['one', 'two'], b"hostname: extra operand 'two'\nTry 'hostname --help' for more information.\n"),
            (['--', 'one', 'two'], b"hostname: extra operand 'two'\nTry 'hostname --help' for more information.\n"),
        ]
        for args, expected_err in cases:
            with self.subTest(args=args):
                res = run_hostname(args, env=env_c)
                self.assertEqual((res.returncode, res.stdout, res.stderr), (1, b'', expected_err))

    @unittest.skipIf(hasattr(os, 'geteuid') and os.geteuid() == 0, 'must not change hostname as root')
    def test_set_hostname_permission_denied(self):
        env_c = dict(os.environ, LC_ALL='C')
        res = run_hostname(['prismio-test-host'], env=env_c)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, b'')
        self.assertIn(b"hostname: cannot set name to 'prismio-test-host':", res.stderr)

    def test_closed_stdout(self):
        def close_stdout():
            os.close(1)

        for args in [[], ['--help'], ['--version']]:
            with self.subTest(args=args):
                res = subprocess.run(
                    [str(BIN / 'hostname'), *args],
                    stderr=subprocess.PIPE,
                    preexec_fn=close_stdout,
                    timeout=5,
                )
                self.assertEqual(res.returncode, 1)
                self.assertIn(b'write error', res.stderr)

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
                'Usage: %s [NAME]\n  or:  %s OPTION\nPrint or set the hostname of the current system.\n\n': 'translated hostname\n\n',
            }))
            env = dict(os.environ, LC_ALL=usable, LANGUAGE='zz', COREUTILS_LOCALEDIR=directory)
            res = run_hostname(['--help'], env=env)
            self.assertEqual(res.returncode, 0)
            self.assertIn(b'translated hostname', res.stdout)


if __name__ == '__main__':
    unittest.main()
