#!/usr/bin/env python3
"""Differential tests for tail against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b"", env=None):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    if env:
        merged.update(env)
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class TailTests(unittest.TestCase):
    def assert_matches_gnu(self, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, "tail")
        gnu_path = os.path.join(GNU_BIN, "tail")
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), b"tail")
        gerr = gerr.replace(gnu_path.encode(), b"tail")
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"tail args={args}")

    def test_tail(self):
        sample = b"".join(f"line{i}\n".encode() for i in range(1, 16))
        cases = [
            [],
            ["-n", "3"],
            ["--lines=3"],
            ["-n", "0"],
            ["-n", "+13"],
            ["-n", "+1"],
            ["-n", "+99"],
            ["-c", "10"],
            ["--bytes=10"],
            ["-c", "+80"],
            ["-c", "0"],
            ["-5"],
            ["+14"],
            ["-q"],
            ["-v"],
            ["-n", "bad"],
            ["-c", "bad"],
            ["--follow=bad"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, data=sample)
        self.assert_matches_gnu(["+14"], data=sample, env={"_POSIX2_VERSION": "199209"})

        # No trailing newline & -z
        self.assert_matches_gnu(["-n", "2"], data=b"a\nb\nc")
        self.assert_matches_gnu(["-z", "-n", "2"], data=b"a\x00b\x00c\x00")
        self.assert_matches_gnu(["-z", "-n", "+2"], data=b"a\x00b\x00c\x00")

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            missing = os.path.join(tmp, "missing")
            with open(f1, "wb") as fp:
                fp.write(b"a\nb\nc\nd\n")
            with open(f2, "wb") as fp:
                fp.write(b"1\n2\n3\n")
            self.assert_matches_gnu(["-n", "2", f1, f2])
            self.assert_matches_gnu(["-q", "-n", "2", f1, f2])
            self.assert_matches_gnu(["-n", "2", f1, missing, f2])


if __name__ == "__main__":
    unittest.main()
