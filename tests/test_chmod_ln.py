#!/usr/bin/env python3
"""Differential tests for chmod and ln against GNU coreutils 9.12."""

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


class ChmodLnTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, cwd=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, cwd=cwd)
        grc, gout, gerr = run_tool(gnu_path, args, cwd=cwd)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_chmod(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "file")
            ref = os.path.join(tmp, "ref")
            sub = os.path.join(tmp, "sub")
            inner = os.path.join(sub, "inner")
            os.makedirs(sub)
            with open(f, "w") as fp:
                fp.write("x")
            with open(ref, "w") as fp:
                fp.write("r")
            with open(inner, "w") as fp:
                fp.write("i")
            os.chmod(ref, 0o640)
            os.chmod(f, 0o600)

            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["-v", "0644", f])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.stat(f).st_mode & 0o777, 0o644)
            self.assertIn(b"changed from 0600 (rw-------) to 0644 (rw-r--r--)", out)

            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["-c", "0644", f])
            self.assertEqual((rc, out, err), (0, b"", b""))

            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["u+x,g=r,o=", f])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.stat(f).st_mode & 0o777, 0o740)

            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["--reference=" + ref, f])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.stat(f).st_mode & 0o777, 0o640)

            os.chmod(inner, 0o600)
            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["-R", "a+rX", sub])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.stat(inner).st_mode & 0o777, 0o644)

            # Diagnostics
            for args in ([], ["0644"], ["badmode", f], ["-Z"], ["-R", "-P", "--dereference", sub]):
                with self.subTest(args=args):
                    self.assert_matches_gnu("chmod", args)

            missing = os.path.join(tmp, "missing")
            rc, out, err = run_tool(os.path.join(BUILD, "chmod"), ["-f", "0644", missing])
            self.assertEqual((rc, out, err), (1, b"", b""))

    def test_ln(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            hlink = os.path.join(tmp, "hlink")
            slink = os.path.join(tmp, "slink")
            d = os.path.join(tmp, "dir")
            os.makedirs(d)
            with open(src, "w") as fp:
                fp.write("hello")

            rc, out, err = run_tool(os.path.join(BUILD, "ln"), ["-v", src, hlink])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.stat(src).st_ino, os.stat(hlink).st_ino)
            self.assertIn(b"=>", out)

            rc, out, err = run_tool(os.path.join(BUILD, "ln"), ["-sv", src, slink])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(os.path.islink(slink))
            self.assertEqual(os.readlink(slink), src)
            self.assertIn(b"->", out)

            # Relative symlink
            rlink = os.path.join(d, "rlink")
            rc, out, err = run_tool(os.path.join(BUILD, "ln"), ["-sr", src, rlink])
            self.assertEqual((rc, err), (0, b""))
            self.assertEqual(os.readlink(rlink), "../src")

            # Force + backup
            rc, out, err = run_tool(os.path.join(BUILD, "ln"), ["-sb", src, slink])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(os.path.exists(slink + "~"))

            # -t directory
            rc, out, err = run_tool(os.path.join(BUILD, "ln"), ["-s", "-t", d, src])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(os.path.islink(os.path.join(d, "src")))

            # Diagnostics
            for args in ([], ["-r", "a", "b"], ["-t", d, "-T", "a"], ["-Z"]):
                with self.subTest(args=args):
                    self.assert_matches_gnu("ln", args)


if __name__ == "__main__":
    unittest.main()
