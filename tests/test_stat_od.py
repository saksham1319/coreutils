#!/usr/bin/env python3
"""Differential tests for stat and od against GNU coreutils 9.12."""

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
    merged["TZ"] = "UTC"
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class StatOdTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_stat(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "sample")
            with open(f, "wb") as fp:
                fp.write(b"hello world\n")
            os.chmod(f, 0o640)
            os.utime(f, (1700000000, 1700000000))
            sym = os.path.join(tmp, "sym")
            os.symlink(f, sym)

            self.assert_matches_gnu("stat", ["-c", "%n %s %a %A %F %u %U %g %G %h %i %X %Y", f])
            self.assert_matches_gnu("stat", ["--printf=%n:%s\\n", f])
            self.assert_matches_gnu("stat", ["-c", "%F %N", sym])
            self.assert_matches_gnu("stat", ["-L", "-c", "%F %s", sym])
            self.assert_matches_gnu("stat", [])
            self.assert_matches_gnu("stat", [os.path.join(tmp, "missing")])
            self.assert_matches_gnu("stat", ["-Z"])

    def test_od(self):
        sample = b"Hello, world!\n\x00\xff"
        for args in (
            [],
            ["-b"],
            ["-c"],
            ["-An", "-tx1"],
            ["-Ax", "-tx1", "-tc"],
            ["-Ad", "-j", "2", "-N", "6", "-tx1"],
            ["-An", "-w8", "-tu1"],
            ["-An", "-td2"],
            ["-An", "-v", "-tx1"],
        ):
            with self.subTest(args=args):
                data = sample * 3 if "-v" in args else sample
                self.assert_matches_gnu("od", args, data=data)

        # duplicate line suppression with '*'
        self.assert_matches_gnu("od", ["-An", "-tx1"], data=b"A" * 48)
        self.assert_matches_gnu("od", ["-An", "-tZ"])


if __name__ == "__main__":
    unittest.main()
