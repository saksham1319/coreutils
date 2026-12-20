#!/usr/bin/env python3
"""Differential tests for dd and numfmt against GNU coreutils 9.12."""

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


class DdNumfmtTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_dd(self):
        ours = os.path.join(BUILD, "dd")
        self.assertEqual(run_tool(ours, ["bs=4", "count=2", "status=none"], data=b"abcdefghij"), (0, b"abcdefgh", b""))
        self.assertEqual(run_tool(ours, ["bs=2", "skip=1", "count=2", "conv=ucase", "status=none"], data=b"abcdefgh"), (0, b"CDEF", b""))
        self.assertEqual(run_tool(ours, ["bs=3", "conv=lcase", "status=none"], data=b"ABCDEF"), (0, b"abcdef", b""))
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "in.bin")
            dst = os.path.join(tmp, "out.bin")
            with open(src, "wb") as fp:
                fp.write(bytes(range(256)))
            rc, out, err = run_tool(ours, [f"if={src}", f"of={dst}", "bs=64", "status=noxfer"])
            self.assertEqual(rc, 0)
            self.assertIn(b"4+0 records in", err)
            self.assertIn(b"4+0 records out", err)
            with open(dst, "rb") as fp:
                self.assertEqual(fp.read(), bytes(range(256)))
        self.assert_matches_gnu("dd", ["bogus=1"])

    def test_numfmt(self):
        self.assert_matches_gnu("numfmt", ["--from=iec", "1K", "2M"])
        self.assert_matches_gnu("numfmt", ["--from=si", "1K", "2M"])
        self.assert_matches_gnu("numfmt", ["--to=iec", "1024", "1048576"])
        self.assert_matches_gnu("numfmt", ["--to=si", "1000", "2500000"])
        self.assert_matches_gnu("numfmt", ["--to=iec-i", "--suffix=B", "2048"])
        self.assert_matches_gnu("numfmt", ["--padding=8", "42"])
        self.assert_matches_gnu("numfmt", ["--to=iec"], data=b"1024\n2048\n")
        self.assert_matches_gnu("numfmt", ["abc"])


if __name__ == "__main__":
    unittest.main()
