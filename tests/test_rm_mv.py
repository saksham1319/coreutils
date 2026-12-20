#!/usr/bin/env python3
"""Differential tests for rm and mv against GNU coreutils 9.12."""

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


class RmMvTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args)
        grc, gout, gerr = run_tool(gnu_path, args)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_rm(self):
        rm_bin = os.path.join(BUILD, "rm")
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "a")
            d = os.path.join(tmp, "dir")
            nested = os.path.join(d, "sub")
            os.makedirs(nested)
            with open(f, "w") as fp:
                fp.write("hi")
            with open(os.path.join(nested, "inner"), "w") as fp:
                fp.write("in")

            # Removing dir without -r/-d fails
            self.assert_matches_gnu("rm", [d])
            # Removing missing with -f succeeds silently
            self.assert_matches_gnu("rm", ["-f", os.path.join(tmp, "nope")])
            # -f with no args succeeds
            self.assert_matches_gnu("rm", ["-f"])
            # Diagnostics
            for args in ([], ["-r", "."], ["-r", ".."], ["-r", "/"], ["-Z"]):
                with self.subTest(args=args):
                    self.assert_matches_gnu("rm", args)

            # Remove file verbosely
            rc, out, err = run_tool(rm_bin, ["-v", f])
            self.assertEqual((rc, err), (0, b""))
            self.assertFalse(os.path.exists(f))
            self.assertIn(b"removed ", out)

            # Remove directory recursively
            rc, out, err = run_tool(rm_bin, ["-rv", d])
            self.assertEqual((rc, err), (0, b""))
            self.assertFalse(os.path.exists(d))
            self.assertIn(b"removed directory ", out)

            # -d removes empty dir
            empty = os.path.join(tmp, "empty")
            os.makedirs(empty)
            rc, out, err = run_tool(rm_bin, ["-d", empty])
            self.assertEqual((rc, out, err), (0, b"", b""))
            self.assertFalse(os.path.exists(empty))

            # -i declines when input is 'n'
            keep = os.path.join(tmp, "keep")
            with open(keep, "w") as fp:
                fp.write("k")
            rc, out, err = run_tool(rm_bin, ["-i", keep], data=b"n\n")
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(keep))
            rc, out, err = run_tool(rm_bin, ["-i", keep], data=b"y\n")
            self.assertEqual(rc, 0)
            self.assertFalse(os.path.exists(keep))

    def test_mv(self):
        mv_bin = os.path.join(BUILD, "mv")
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a")
            b = os.path.join(tmp, "b")
            d = os.path.join(tmp, "dir")
            os.makedirs(d)
            with open(a, "w") as fp:
                fp.write("alpha")

            # Rename with -v
            rc, out, err = run_tool(mv_bin, ["-v", a, b])
            self.assertEqual((rc, err), (0, b""))
            self.assertFalse(os.path.exists(a))
            self.assertTrue(os.path.exists(b))
            self.assertIn(b"renamed ", out)

            # -n no-clobber
            with open(a, "w") as fp:
                fp.write("new")
            rc, out, err = run_tool(mv_bin, ["-n", a, b])
            self.assertEqual((rc, out, err), (0, b"", b""))
            with open(b) as fp:
                self.assertEqual(fp.read(), "alpha")

            # -b backup
            rc, out, err = run_tool(mv_bin, ["-b", a, b])
            self.assertEqual((rc, out, err), (0, b"", b""))
            self.assertTrue(os.path.exists(b + "~"))
            with open(b) as fp:
                self.assertEqual(fp.read(), "new")

            # -t directory
            rc, out, err = run_tool(mv_bin, ["-t", d, b])
            self.assertEqual((rc, out, err), (0, b"", b""))
            self.assertTrue(os.path.exists(os.path.join(d, "b")))

            # Diagnostics
            for args in ([], ["onlyone"], ["-t", d, "-T", "x"], ["-Z"]):
                with self.subTest(args=args):
                    self.assert_matches_gnu("mv", args)


if __name__ == "__main__":
    unittest.main()
