#!/usr/bin/env python3
"""Differential tests for cp and install against GNU coreutils 9.12."""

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


class CpInstallTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args)
        grc, gout, gerr = run_tool(gnu, args)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_cp(self):
        ours = os.path.join(BUILD, "cp")
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.bin")
            data = bytes(range(256)) * 10
            with open(src, "wb") as fp:
                fp.write(data)
            os.chmod(src, 0o640)
            os.utime(src, (1700000000, 1700000000))

            dst = os.path.join(tmp, "dst.bin")
            self.assertEqual(run_tool(ours, ["-p", src, dst]), (0, b"", b""))
            with open(dst, "rb") as fp:
                self.assertEqual(fp.read(), data)
            self.assertEqual(os.stat(dst).st_mode & 0o777, 0o640)
            self.assertEqual(int(os.stat(dst).st_mtime), 1700000000)

            # -n no-clobber
            with open(dst, "wb") as fp:
                fp.write(b"keep")
            self.assertEqual(run_tool(ours, ["-n", src, dst]), (0, b"", b""))
            with open(dst, "rb") as fp:
                self.assertEqual(fp.read(), b"keep")

            # -u update (dst newer than src -> don't overwrite)
            os.utime(dst, (1800000000, 1800000000))
            self.assertEqual(run_tool(ours, ["-u", src, dst]), (0, b"", b""))
            with open(dst, "rb") as fp:
                self.assertEqual(fp.read(), b"keep")

            # -r recursive with symlink preservation
            sdir = os.path.join(tmp, "sdir")
            os.makedirs(os.path.join(sdir, "sub"))
            with open(os.path.join(sdir, "sub", "f"), "wb") as fp:
                fp.write(b"nested")
            os.symlink("sub/f", os.path.join(sdir, "lnk"))
            ddir = os.path.join(tmp, "ddir")
            self.assertEqual(run_tool(ours, ["-a", sdir, ddir]), (0, b"", b""))
            self.assertEqual(os.readlink(os.path.join(ddir, "lnk")), "sub/f")
            with open(os.path.join(ddir, "sub", "f"), "rb") as fp:
                self.assertEqual(fp.read(), b"nested")

            # diagnostics
            self.assert_matches_gnu("cp", [])
            self.assert_matches_gnu("cp", [src])
            self.assert_matches_gnu("cp", [sdir, os.path.join(tmp, "nope")])
            self.assert_matches_gnu("cp", [src, src])
            self.assert_matches_gnu("cp", ["-Z"])

    def test_install(self):
        ours = os.path.join(BUILD, "install")
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "bin")
            with open(src, "wb") as fp:
                fp.write(b"#!/bin/sh\necho hi\n")
            os.utime(src, (1700000000, 1700000000))

            dst = os.path.join(tmp, "a", "b", "bin")
            self.assertEqual(run_tool(ours, ["-D", "-m", "0750", "-p", src, dst]), (0, b"", b""))
            self.assertEqual(os.stat(dst).st_mode & 0o777, 0o750)
            self.assertEqual(int(os.stat(dst).st_mtime), 1700000000)
            with open(dst, "rb") as fp:
                self.assertEqual(fp.read(), b"#!/bin/sh\necho hi\n")

            # -d creates directories
            dpath = os.path.join(tmp, "x", "y", "z")
            self.assertEqual(run_tool(ours, ["-d", "-m", "0700", dpath]), (0, b"", b""))
            self.assertTrue(os.path.isdir(dpath))
            self.assertEqual(os.stat(dpath).st_mode & 0o777, 0o700)

            # diagnostics
            self.assert_matches_gnu("install", [])
            self.assert_matches_gnu("install", [src])
            self.assert_matches_gnu("install", ["-Z"])


if __name__ == "__main__":
    unittest.main()
