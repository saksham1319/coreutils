#!/usr/bin/env python3
"""Differential tests for cksum and tsort against GNU coreutils 9.12."""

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


class CksumTsortTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data)
        grc, gout, gerr = run_tool(gnu_path, args, data=data)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_cksum(self):
        for data in (b"", b"abc", b"The quick brown fox jumps over the lazy dog\n", bytes(range(256))):
            with self.subTest(length=len(data)):
                self.assert_matches_gnu("cksum", [], data=data)
                self.assert_matches_gnu("cksum", ["-a", "crc"], data=data)
                self.assert_matches_gnu("cksum", ["-a", "crc", "--raw"], data=data)
                for algo in ("md5", "sha1", "sha224", "sha256", "sha384", "sha512"):
                    self.assert_matches_gnu("cksum", ["-a", algo], data=data)
                    self.assert_matches_gnu("cksum", ["-a", algo, "--untagged"], data=data)
                    self.assert_matches_gnu("cksum", ["-a", algo, "--raw"], data=data)
                    self.assert_matches_gnu("cksum", ["-a", algo, "-z"], data=data)

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            with open(f1, "wb") as fp:
                fp.write(b"hello world\n")
            self.assert_matches_gnu("cksum", [f1])
            self.assert_matches_gnu("cksum", ["-a", "sha256", f1])
            self.assert_matches_gnu("cksum", [os.path.join(tmp, "missing")])

    def test_tsort(self):
        tsort_bin = os.path.join(BUILD, "tsort")
        rc, out, err = run_tool(tsort_bin, [], data=b"a b\nb c\nc d\n")
        self.assertEqual((rc, out, err), (0, b"a\nb\nc\nd\n", b""))

        # Odd number of tokens
        self.assert_matches_gnu("tsort", [], data=b"a b c\n")

        # Cycle returns 1 and reports loop
        rc, out, err = run_tool(tsort_bin, [], data=b"a b\nb a\n")
        self.assertEqual(rc, 1)
        self.assertIn(b"input contains a loop", err)
        self.assertEqual(sorted(out.decode().splitlines()), ["a", "b"])

        # Extra operand & invalid option
        self.assert_matches_gnu("tsort", ["a", "b"])
        self.assert_matches_gnu("tsort", ["-Z"])


if __name__ == "__main__":
    unittest.main()
