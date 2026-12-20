#!/usr/bin/env python3
"""Differential tests for sort against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b""):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class SortTests(unittest.TestCase):
    def assert_matches_gnu(self, args, data=b""):
        ours = os.path.join(BUILD, "sort")
        gnu = os.path.join(GNU_BIN, "sort")
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), b"sort")
        gerr = gerr.replace(gnu.encode(), b"sort")
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"sort args={args}")

    def test_sort_modes(self):
        self.assert_matches_gnu([], data=b"cherry\napple\nbanana\n")
        self.assert_matches_gnu(["-r"], data=b"cherry\napple\nbanana\n")
        self.assert_matches_gnu(["-u"], data=b"b\na\nb\na\nc\n")
        self.assert_matches_gnu(["-f"], data=b"b\nA\nc\na\n")
        self.assert_matches_gnu(["-n"], data=b"10\n2\n1\n-5\n0\n20\n")
        self.assert_matches_gnu(["-n", "-r"], data=b"10\n2\n1\n-5\n")
        self.assert_matches_gnu(["-g"], data=b"1e5\n2e2\n3.5\n-1.2e3\n")
        self.assert_matches_gnu(["-V"], data=b"file10\nfile2\nfile1\nfile20\n")
        self.assert_matches_gnu(["-d"], data=b"b-1\na!2\nc_0\n")
        self.assert_matches_gnu(["-b"], data=b"   b\na\n  c\n")
        self.assert_matches_gnu(["-t", ":", "-k", "2,2n"], data=b"z:10\na:2\nm:1\n")
        self.assert_matches_gnu(["-t", ":", "-k", "2,2n", "-u"], data=b"a:1\nb:1\nc:2\n")
        self.assert_matches_gnu(["-z"], data=b"c\x00a\x00b\x00")
        self.assert_matches_gnu(["-c"], data=b"a\nb\nc\n")
        self.assert_matches_gnu(["-c"], data=b"a\nc\nb\n")
        self.assert_matches_gnu(["-Z"])

        with tempfile.TemporaryDirectory() as tmp:
            out_file = os.path.join(tmp, "out.txt")
            self.assertEqual(run_tool(os.path.join(BUILD, "sort"), ["-o", out_file], data=b"c\na\nb\n"), (0, b"", b""))
            with open(out_file, "rb") as fp:
                self.assertEqual(fp.read(), b"a\nb\nc\n")


if __name__ == "__main__":
    unittest.main()
