#!/usr/bin/env python3
"""Differential tests for touch against GNU coreutils 9.12."""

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


class TouchTests(unittest.TestCase):
    def assert_matches_gnu(self, args):
        ours_path = os.path.join(BUILD, "touch")
        gnu_path = os.path.join(GNU_BIN, "touch")
        orc, oout, oerr = run_tool(ours_path, args)
        grc, gout, gerr = run_tool(gnu_path, args)
        oerr = oerr.replace(ours_path.encode(), b"touch")
        gerr = gerr.replace(gnu_path.encode(), b"touch")
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"touch args={args}")

    def test_touch_timestamps_and_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ours = os.path.join(BUILD, "touch")
            gnu = os.path.join(GNU_BIN, "touch")

            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            self.assertEqual(run_tool(ours, ["-t", "202001020304.05", f1]), (0, b"", b""))
            self.assertEqual(run_tool(gnu, ["-t", "202001020304.05", f2]), (0, b"", b""))
            s1, s2 = os.stat(f1), os.stat(f2)
            self.assertEqual((int(s1.st_atime), int(s1.st_mtime)), (int(s2.st_atime), int(s2.st_mtime)))

            # -a only changes atime
            self.assertEqual(run_tool(ours, ["-a", "-d", "@1700000000", f1]), (0, b"", b""))
            self.assertEqual(run_tool(gnu, ["-a", "-d", "@1700000000", f2]), (0, b"", b""))
            s1, s2 = os.stat(f1), os.stat(f2)
            self.assertEqual((int(s1.st_atime), int(s1.st_mtime)), (int(s2.st_atime), int(s2.st_mtime)))

            # -m only changes mtime
            self.assertEqual(run_tool(ours, ["-m", "-d", "2022-05-06T07:08:09Z", f1]), (0, b"", b""))
            self.assertEqual(run_tool(gnu, ["-m", "-d", "2022-05-06T07:08:09Z", f2]), (0, b"", b""))
            s1, s2 = os.stat(f1), os.stat(f2)
            self.assertEqual((int(s1.st_atime), int(s1.st_mtime)), (int(s2.st_atime), int(s2.st_mtime)))

            # -r reference file
            f3 = os.path.join(tmp, "f3")
            f4 = os.path.join(tmp, "f4")
            self.assertEqual(run_tool(ours, ["-r", f1, f3]), (0, b"", b""))
            self.assertEqual(run_tool(gnu, ["-r", f2, f4]), (0, b"", b""))
            s3, s4 = os.stat(f3), os.stat(f4)
            self.assertEqual((int(s3.st_atime), int(s3.st_mtime)), (int(s4.st_atime), int(s4.st_mtime)))

            # -c does not create missing file
            nofile = os.path.join(tmp, "nope")
            self.assert_matches_gnu(["-c", nofile])
            self.assertFalse(os.path.exists(nofile))

            # -h changes symlink itself
            sym1 = os.path.join(tmp, "sym1")
            sym2 = os.path.join(tmp, "sym2")
            os.symlink(f1, sym1)
            os.symlink(f2, sym2)
            self.assertEqual(run_tool(ours, ["-h", "-d", "@1600000000", sym1]), (0, b"", b""))
            self.assertEqual(run_tool(gnu, ["-h", "-d", "@1600000000", sym2]), (0, b"", b""))
            self.assertEqual(int(os.lstat(sym1).st_mtime), int(os.lstat(sym2).st_mtime))

            # Diagnostics
            self.assert_matches_gnu([])
            self.assert_matches_gnu(["-t", "bad", f1])
            self.assert_matches_gnu(["-t", "202001020304", "-d", "@1", f1])
            self.assert_matches_gnu(["--time=bogus", f1])
            self.assert_matches_gnu(["-Z"])
            self.assert_matches_gnu([os.path.join(tmp, "nodir", "file")])


if __name__ == "__main__":
    unittest.main()
