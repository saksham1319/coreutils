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
GNUBIN = Path(GNU_BIN) / 'pwd'
REF = str(GNUBIN) if GNUBIN.exists() else shutil.which('gpwd')


def run(binary, args, cwd=None, env=None, preexec_fn=None):
    return subprocess.run(
        ['pwd', *args],
        executable=binary,
        cwd=cwd,
        env=env,
        capture_output=True,
        preexec_fn=preexec_fn,
        timeout=5,
    )


class PwdTests(unittest.TestCase):
    def assert_matches_gnu(self, args, cwd=None, env=None):
        if not REF:
            self.skipTest('GNU pwd (gpwd) is not installed')
        expected = run(REF, args, cwd=cwd, env=env)
        actual = run(str(BIN / 'pwd'), args, cwd=cwd, env=env)
        self.assertEqual(
            (actual.returncode, outline(actual.stdout), actual.stderr),
            (expected.returncode, outline(expected.stdout), expected.stderr),
            msg=f'args={args!r}',
        )

    def test_options_and_diagnostics(self):
        base_env = dict(os.environ, LC_ALL='C', TERM='dumb')
        base_env.pop('POSIXLY_CORRECT', None)
        cases = [
            [],
            ['-P'],
            ['-L'],
            ['-LP'],
            ['-PL'],
            ['--physical'],
            ['--logical'],
            ['--log'],
            ['--phy'],
            ['--he'],
            ['--'],
            ['ignored'],
            ['ignored', '-P'],
            ['-x'],
            ['--bad'],
            ['--logical=1'],
            ['--help'],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, env=base_env)

        ver = run(str(BIN / 'pwd'), ['--ver'], env=base_env)
        self.assertEqual(ver.returncode, 0)
        self.assertIn(b'pwd (Prismio coreutils)', ver.stdout)

    def test_logical_symlink_and_validation(self):
        with tempfile.TemporaryDirectory(prefix='prismio-pwd-') as root:
            real_dir = Path(root) / 'real'
            real_dir.mkdir()
            link_dir = Path(root) / 'link'
            link_dir.symlink_to(real_dir)

            # Valid logical PWD through symlink.
            env = dict(os.environ, PWD=str(link_dir), LC_ALL='C')
            env.pop('POSIXLY_CORRECT', None)
            self.assert_matches_gnu(['-L'], cwd=real_dir, env=env)
            self.assert_matches_gnu(['-P'], cwd=real_dir, env=env)
            self.assert_matches_gnu([], cwd=real_dir, env=env)

            # POSIXLY_CORRECT defaults to -L.
            posix_env = dict(env, POSIXLY_CORRECT='1')
            self.assert_matches_gnu([], cwd=real_dir, env=posix_env)

            # Invalid $PWD values must fall back to physical cwd.
            for bad_pwd in [
                'relative/path',
                f'{link_dir}/.',
                f'{link_dir}/../real',
                str(root),
                '/nonexistent-prismio-pwd-path',
            ]:
                with self.subTest(bad_pwd=bad_pwd):
                    bad_env = dict(env, PWD=bad_pwd)
                    self.assert_matches_gnu(['-L'], cwd=real_dir, env=bad_env)

    def test_version_and_closed_stdout(self):
        res = run(str(BIN / 'pwd'), ['--version'])
        self.assertEqual(res.returncode, 0)
        self.assertIn(b'pwd (Prismio coreutils)', res.stdout)

        def close_stdout():
            os.close(1)

        res = subprocess.run(
            [str(BIN / 'pwd')],
            stderr=subprocess.PIPE,
            preexec_fn=close_stdout,
            timeout=5,
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn(b'write error', res.stderr)


if __name__ == '__main__':
    unittest.main()
