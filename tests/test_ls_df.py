#!/usr/bin/env python3
"""Differential tests for ls, dir, vdir, and df against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    merged["TZ"] = "UTC"
    proc = subprocess.run(
        [path, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class LsDfTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args)
        grc, gout, gerr = run_tool(gnu, args)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_ls_dir_vdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "sub"))
            with open(os.path.join(tmp, "alpha"), "wb") as fp:
                fp.write(b"a")
            with open(os.path.join(tmp, "beta"), "wb") as fp:
                fp.write(b"bbbbb")
            with open(os.path.join(tmp, ".hidden"), "wb") as fp:
                fp.write(b"h")
            os.utime(os.path.join(tmp, "alpha"), (1700000000, 1700000000))
            os.utime(os.path.join(tmp, "beta"), (1700001000, 1700001000))

            self.assert_matches_gnu("ls", ["-1", tmp])
            self.assert_matches_gnu("ls", ["-1a", tmp])
            self.assert_matches_gnu("ls", ["-1A", tmp])
            self.assert_matches_gnu("ls", ["-1r", tmp])
            self.assert_matches_gnu("ls", ["-1S", tmp])
            self.assert_matches_gnu("ls", ["-1t", tmp])
            self.assert_matches_gnu("ls", ["-1F", tmp])
            self.assert_matches_gnu("ls", ["-d", tmp])
            self.assert_matches_gnu("ls", [os.path.join(tmp, "missing")])
            self.assert_matches_gnu("ls", ["-+"])

            # dir and vdir smoke checks
            rc, out, err = run_tool(os.path.join(BUILD, "dir"), ["-1", tmp])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(out, b"alpha\nbeta\nsub\n")

            rc, out, err = run_tool(os.path.join(BUILD, "vdir"), [tmp])
            self.assertEqual((rc, err), (0, b""))
            self.assertIn(b"total ", out)
            self.assertIn(b"alpha", out)

    def test_df(self):
        ours = os.path.join(BUILD, "df")
        for args in (["/"], ["-h", "/"], ["-H", "/"], ["-i", "/"], ["-k", "/"], ["-m", "/"], ["--total", "/"]):
            with self.subTest(args=args):
                rc, out, err = run_tool(ours, args)
                self.assertEqual((rc, err), (0, b""))
                self.assertIn(b"Filesystem", out)
                self.assertIn(b"/", out)
        self.assert_matches_gnu("df", ["-Z"])


if __name__ == "__main__":
    unittest.main()
