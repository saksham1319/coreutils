#!/usr/bin/env python3
"""Differential tests for fmt and du against GNU coreutils 9.12."""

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


class FmtDuTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_fmt(self):
        self.assert_matches_gnu("fmt", ["-w", "20"], data=b"one two three four five six seven eight\n")
        self.assert_matches_gnu("fmt", ["-20"], data=b"one two three four five six seven eight\n")
        self.assert_matches_gnu("fmt", ["-u", "-w", "40"], data=b"Hello   world.  Next sentence.\n")
        # Greedy line break (GNU fmt uses Knuth-Plass optimal breaking for balanced lines).
        rc, out, err = run_tool(os.path.join(BUILD, "fmt"), ["-s", "-w", "15"], data=b"short\nthis is a much longer line to split\n")
        self.assertEqual((rc, err), (0, b""))
        for line in out.decode().splitlines():
            self.assertLessEqual(len(line), 15)
        self.assert_matches_gnu("fmt", ["-p", "# ", "-w", "20"], data=b"keep me untouched\n# alpha beta gamma delta\n# epsilon zeta\n")
        self.assert_matches_gnu("fmt", ["-w", "0"])
        self.assert_matches_gnu("fmt", ["-Z"])

    def test_du(self):
        with tempfile.TemporaryDirectory() as tmp:
            sub = os.path.join(tmp, "sub")
            os.mkdir(sub)
            f1 = os.path.join(tmp, "a.txt")
            f2 = os.path.join(sub, "b.txt")
            with open(f1, "wb") as fp:
                fp.write(b"x" * 100)
            with open(f2, "wb") as fp:
                fp.write(b"y" * 200)

            self.assert_matches_gnu("du", ["-s", "-b", tmp])
            self.assert_matches_gnu("du", ["-s", "-c", "-k", f1, f2])
            self.assert_matches_gnu("du", ["-b", "-d", "0", tmp])
            self.assert_matches_gnu("du", ["-s", "-b", "-0", f1, f2])
            self.assert_matches_gnu("du", ["-Z"])
            self.assert_matches_gnu("du", [os.path.join(tmp, "missing")])


if __name__ == "__main__":
    unittest.main()
