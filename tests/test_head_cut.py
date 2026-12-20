#!/usr/bin/env python3
"""Differential tests for head and cut against GNU coreutils 9.12."""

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


class HeadCutTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_head(self):
        sample = b"".join(f"line{i}\n".encode() for i in range(1, 16))
        cases = [
            [],
            ["-n", "3"],
            ["--lines=3"],
            ["-n", "0"],
            ["-n", "-3"],
            ["-n", "-0"],
            ["-n", "-20"],
            ["-c", "10"],
            ["--bytes=10"],
            ["-c", "-10"],
            ["-c", "-0"],
            ["-c", "-999"],
            ["-5"],
            ["-4c"],
            ["-v"],
            ["-q"],
            ["-n", "bad"],
            ["-c", "bad"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("head", args, data=sample)

        # No trailing newline with -n -1
        self.assert_matches_gnu("head", ["-n", "-1"], data=b"a\nb\nc")
        self.assert_matches_gnu("head", ["-z", "-n", "2"], data=b"a\x00b\x00c\x00")
        self.assert_matches_gnu("head", ["-z", "-n", "-1"], data=b"a\x00b\x00c\x00")

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            missing = os.path.join(tmp, "missing")
            with open(f1, "wb") as fp:
                fp.write(b"a\nb\nc\nd\n")
            with open(f2, "wb") as fp:
                fp.write(b"1\n2\n3\n")
            self.assert_matches_gnu("head", ["-n", "2", f1, f2])
            self.assert_matches_gnu("head", ["-q", "-n", "2", f1, f2])
            self.assert_matches_gnu("head", ["-n", "2", f1, missing, f2])

    def test_cut(self):
        sample = b"a:b:c:d\n1:2:3:4\nnodelim\nx:y\n"
        cases = [
            ["-d:", "-f1"],
            ["-d:", "-f1,3"],
            ["-d:", "-f2-3"],
            ["-d:", "-f-2"],
            ["-d:", "-f3-"],
            ["-d:", "-f1,3", "--output-delimiter=|"],
            ["-d:", "-f2", "-s"],
            ["-d:", "-f2", "--complement"],
            ["-d:", "-f2", "--complement", "-s"],
            ["-b1-3"],
            ["-b2,4-6"],
            ["-b2,4-6", "--output-delimiter=-"],
            ["-b1-3", "--complement"],
            ["-c2-4"],
            ["-f1"],
            ["-d", "ab", "-f1"],
            ["-b1", "-f1"],
            ["-d:", "-b1"],
            ["-s", "-b1"],
            [],
            ["-f", "-"],
            ["-f", "3-1"],
            ["-f", "0"],
            ["-f", ""],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("cut", args, data=sample)

        # -w / -F whitespace-delimited
        ws_sample = b"  alpha\t  beta   gamma  \none two\nnodelim\n"
        for args in (["-w", "-f2"], ["-w", "-f1,3"], ["--whitespace-delimited=trimmed", "-f1,2"], ["-F", "1,3"]):
            with self.subTest(ws_args=args):
                self.assert_matches_gnu("cut", args, data=ws_sample)

        # UTF-8 -c and -b -n
        utf8_sample = "éàü\n中文a\n".encode("utf-8")
        for args in (["-c1,3"], ["-b1-3", "-n"], ["-b1-2", "-n"]):
            with self.subTest(utf8_args=args):
                self.assert_matches_gnu("cut", args, data=utf8_sample, env={"LC_ALL": "en_US.UTF-8"})

        # -z and empty delimiter
        zsample = b"a\x00b\x00c\x00"
        self.assert_matches_gnu("cut", ["-z", "-d:", "-f1,2"], data=b"x:y:z\x001:2:3\x00")
        self.assert_matches_gnu("cut", ["-d", "", "-f2"], data=zsample)


if __name__ == "__main__":
    unittest.main()
