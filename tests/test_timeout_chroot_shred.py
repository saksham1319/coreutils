#!/usr/bin/env python3
"""Differential tests for timeout, chroot, and shred against GNU coreutils 9.12."""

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
    proc = subprocess.run(
        [path, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class TimeoutChrootShredTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args)
        grc, gout, gerr = run_tool(gnu, args)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_timeout(self):
        ours = os.path.join(BUILD, "timeout")
        # Completes normally
        rc, out, err = run_tool(ours, ["2", "echo", "ok"])
        self.assertEqual((rc, out, err), (0, b"ok\n", b""))
        # Times out -> 124
        rc, out, err = run_tool(ours, ["0.08", "sleep", "5"])
        self.assertEqual(rc, 124)
        # --preserve-status -> 143 (128+SIGTERM)
        rc, out, err = run_tool(ours, ["--preserve-status", "0.08", "sleep", "5"])
        self.assertEqual(rc, 143)
        # Diagnostics
        self.assert_matches_gnu("timeout", [])
        self.assert_matches_gnu("timeout", ["bad", "echo"])

    def test_chroot(self):
        self.assert_matches_gnu("chroot", [])
        self.assert_matches_gnu("chroot", ["-Z"])

    def test_shred(self):
        ours = os.path.join(BUILD, "shred")
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "secret")
            with open(f, "wb") as fp:
                fp.write(b"TOP SECRET DATA")
            rc, out, err = run_tool(ours, ["-n", "2", "-z", "-x", f])
            self.assertEqual((rc, out, err), (0, b"", b""))
            with open(f, "rb") as fp:
                self.assertEqual(fp.read(), b"\x00" * 15)
            rc, out, err = run_tool(ours, ["-u", "-n", "1", f])
            self.assertEqual((rc, out, err), (0, b"", b""))
            self.assertFalse(os.path.exists(f))
        self.assert_matches_gnu("shred", [])


if __name__ == "__main__":
    unittest.main()
