#!/usr/bin/env python3
"""Differential/smoke tests for dircolors, pinky, csplit, pr, ptx, stdbuf, stty."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b"", cwd=None, env_extra=None):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    merged["TZ"] = "UTC"
    if env_extra:
        merged.update(env_extra)
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
        cwd=cwd,
    )
    return proc.returncode, proc.stdout, proc.stderr


class FinalBatchTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_dircolors(self):
        cfg = b"TERM xterm*\nDIR 01;34\n.txt 00;32\n"
        self.assert_matches_gnu("dircolors", ["-b", "-"], data=cfg)
        self.assert_matches_gnu("dircolors", ["-c", "-"], data=cfg)
        rc, out, err = run_tool(os.path.join(BUILD, "dircolors"), ["-p"])
        self.assertEqual((rc, err), (0, b""))
        self.assertIn(b"DIR 01;34", out)

    def test_pinky(self):
        rc, out, err = run_tool(os.path.join(BUILD, "pinky"), [])
        self.assertEqual((rc, err), (0, b""))
        self.assertIn(b"Login", out)
        rc, out, err = run_tool(os.path.join(BUILD, "pinky"), ["-f"])
        self.assertEqual((rc, err), (0, b""))
        self.assertNotIn(b"Login", out)

    def test_csplit(self):
        ours = os.path.join(BUILD, "csplit")
        with tempfile.TemporaryDirectory() as tmp:
            rc, out, err = run_tool(ours, ["-", "3"], data=b"a\nb\nc\nd\n", cwd=tmp)
            self.assertEqual((rc, out, err), (0, b"4\n4\n", b""))
            with open(os.path.join(tmp, "xx00"), "rb") as fp:
                self.assertEqual(fp.read(), b"a\nb\n")
            with open(os.path.join(tmp, "xx01"), "rb") as fp:
                self.assertEqual(fp.read(), b"c\nd\n")

        with tempfile.TemporaryDirectory() as tmp:
            rc, out, err = run_tool(ours, ["-s", "-f", "part_", "-n", "3", "-", "/SPLIT/"], data=b"1\nSPLIT\n2\n", cwd=tmp)
            self.assertEqual((rc, out, err), (0, b"", b""))
            with open(os.path.join(tmp, "part_000"), "rb") as fp:
                self.assertEqual(fp.read(), b"1\n")
            with open(os.path.join(tmp, "part_001"), "rb") as fp:
                self.assertEqual(fp.read(), b"SPLIT\n2\n")

    def test_pr(self):
        rc, out, err = run_tool(os.path.join(BUILD, "pr"), ["-t", "-n"], data=b"one\ntwo\n")
        self.assertEqual((rc, err), (0, b""))
        self.assertEqual(out, b"    1\tone\n    2\ttwo\n")
        rc, out, err = run_tool(os.path.join(BUILD, "pr"), ["-h", "TITLE", "-l", "12"], data=b"hello\n")
        self.assertEqual((rc, err), (0, b""))
        self.assertIn(b"TITLE", out)
        self.assertIn(b"Page 1", out)

    def test_ptx(self):
        rc, out, err = run_tool(os.path.join(BUILD, "ptx"), ["-f"], data=b"beta alpha\n")
        self.assertEqual((rc, err), (0, b""))
        lines = out.decode().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("alpha", lines[0])
        self.assertIn("beta", lines[1])

    def test_stdbuf(self):
        self.assert_matches_gnu("stdbuf", [])
        self.assert_matches_gnu("stdbuf", ["echo", "hi"])
        rc, out, err = run_tool(os.path.join(BUILD, "stdbuf"), ["-o0", "printenv", "_STDBUF_O"])
        self.assertEqual((rc, out, err), (0, b"0\n", b""))

    def test_stty(self):
        self.assert_matches_gnu("stty", ["-Z"])
        rc, out, err = run_tool(os.path.join(BUILD, "stty"), ["bogus_setting"])
        self.assertEqual(rc, 1)
        self.assertIn(b"invalid argument", err)


if __name__ == "__main__":
    unittest.main()
