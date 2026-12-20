#!/usr/bin/env python3
"""Differential tests for join and split against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b"", cwd=None):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
        cwd=cwd,
    )
    return proc.returncode, proc.stdout, proc.stderr


class JoinSplitTests(unittest.TestCase):
    def assert_join(self, args, data=b""):
        ours = os.path.join(BUILD, "join")
        gnu = os.path.join(GNU_BIN, "join")
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), b"join")
        gerr = gerr.replace(gnu.encode(), b"join")
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"join args={args}")

    def test_join(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            with open(f1, "wb") as fp:
                fp.write(b"a 1\nb 2\nc 3\n")
            with open(f2, "wb") as fp:
                fp.write(b"b x\nc y\nd z\n")
            self.assert_join([f1, f2])
            self.assert_join(["-a", "1", f1, f2])
            self.assert_join(["-a", "2", f1, f2])
            self.assert_join(["-a", "1", "-a", "2", f1, f2])
            self.assert_join(["-v", "1", f1, f2])
            self.assert_join(["-v", "2", f1, f2])
            self.assert_join(["-a", "1", "-a", "2", "-e", "NONE", "-o", "0,1.2,2.2", f1, f2])
            self.assert_join(["--header", f1, f2])

            # duplicate keys
            d1 = os.path.join(tmp, "d1")
            d2 = os.path.join(tmp, "d2")
            with open(d1, "wb") as fp:
                fp.write(b"a 1\na 2\nb 3\n")
            with open(d2, "wb") as fp:
                fp.write(b"a x\na y\n")
            self.assert_join([d1, d2])

            # custom delimiter + -1/-2 + -i
            c1 = os.path.join(tmp, "c1")
            c2 = os.path.join(tmp, "c2")
            with open(c1, "wb") as fp:
                fp.write(b"1:alpha\n2:BETA\n")
            with open(c2, "wb") as fp:
                fp.write(b"ALPHA:x\nbeta:y\n")
            self.assert_join(["-t", ":", "-1", "2", "-2", "1", "-i", c1, c2])

            # diagnostics
            self.assert_join([])
            self.assert_join([f1])
            self.assert_join([f1, f2, d1])
            self.assert_join(["-Z"])

    def test_split(self):
        ours = os.path.join(BUILD, "split")
        gnu = os.path.join(GNU_BIN, "split")
        for extra in (
            ["-l", "2"],
            ["-b", "5"],
            ["-d", "-l", "2"],
            ["-x", "-a", "3", "-b", "4"],
            ["-n", "3"],
            ["-n", "10", "-e"],
            ["-l", "2", "--additional-suffix=.txt"],
        ):
            with self.subTest(extra=extra):
                with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
                    data = b"line1\nline2\nline3\nline4\nline5\n"
                    orc, oout, oerr = run_tool(ours, [*extra, "-", "p_"], data=data, cwd=t1)
                    grc, gout, gerr = run_tool(gnu, [*extra, "-", "p_"], data=data, cwd=t2)
                    self.assertEqual((orc, oout, oerr), (grc, gout, gerr))
                    o_files = sorted(os.listdir(t1))
                    g_files = sorted(os.listdir(t2))
                    self.assertEqual(o_files, g_files)
                    for name in o_files:
                        with open(os.path.join(t1, name), "rb") as fa, open(os.path.join(t2, name), "rb") as fb:
                            self.assertEqual(fa.read(), fb.read())


if __name__ == "__main__":
    unittest.main()
