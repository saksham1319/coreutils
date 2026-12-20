#!/usr/bin/env python3
"""Differential tests for comm and paste against GNU 9.12, plus kill contract tests."""

import os
import signal
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b"", env=None):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    if env:
        merged.update(env)
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class KillCommPasteTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_kill(self):
        kill_bin = os.path.join(BUILD, "kill")
        rc, out, err = run_tool(kill_bin, ["-l"])
        self.assertEqual(rc, 0, err)
        names = out.decode().splitlines()
        self.assertIn("EXIT", names)
        self.assertIn("HUP", names)
        self.assertIn("TERM", names)
        self.assertIn("KILL", names)

        rc, out, err = run_tool(kill_bin, ["-l", "TERM", "sigkill", "9", "143"])
        self.assertEqual((rc, out, err), (0, b"15\n9\nKILL\nTERM\n", b""))

        rc, out, err = run_tool(kill_bin, ["-t", "HUP", "TERM"])
        self.assertEqual(rc, 0, err)
        self.assertIn(b"HUP", out)
        self.assertIn(b"TERM", out)
        self.assertIn(b"Terminated", out)

        # Signal 0 to ourselves succeeds.
        rc, out, err = run_tool(kill_bin, ["-0", str(os.getpid())])
        self.assertEqual((rc, out, err), (0, b"", b""))

        # Signal 0 to child via -s
        child = subprocess.Popen(["sleep", "30"])
        try:
            rc, out, err = run_tool(kill_bin, ["-s", "TERM", str(child.pid)])
            self.assertEqual((rc, out, err), (0, b"", b""))
            child.wait(timeout=5)
            self.assertEqual(child.returncode, -signal.SIGTERM)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()

        # Diagnostics
        rc, out, err = run_tool(kill_bin, [])
        self.assertEqual(rc, 1)
        self.assertIn(b"no process ID specified", err)

        rc, out, err = run_tool(kill_bin, ["-l", "-TERM"])
        self.assertEqual(rc, 1)
        self.assertIn(b"cannot combine signal with -l or -t", err)

        rc, out, err = run_tool(kill_bin, ["-HUP", "-TERM", "1"])
        self.assertEqual(rc, 1)
        self.assertIn(b"multiple signals specified", err)

        rc, out, err = run_tool(kill_bin, ["-l", "-t"])
        self.assertEqual(rc, 1)
        self.assertIn(b"multiple -l or -t options specified", err)

        rc, out, err = run_tool(kill_bin, ["notapid"])
        self.assertEqual(rc, 1)
        self.assertIn(b"invalid process id", err)

        rc, out, err = run_tool(kill_bin, ["-l", "NOPE"])
        self.assertEqual(rc, 1)
        self.assertIn(b"invalid signal", err)

    def test_comm(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            u1 = os.path.join(tmp, "u1")
            u2 = os.path.join(tmp, "u2")
            z1 = os.path.join(tmp, "z1")
            z2 = os.path.join(tmp, "z2")
            with open(f1, "wb") as fp:
                fp.write(b"a\nb\nd\n")
            with open(f2, "wb") as fp:
                fp.write(b"b\nc\nd\ne\n")
            with open(u1, "wb") as fp:
                fp.write(b"b\na\nc\n")
            with open(u2, "wb") as fp:
                fp.write(b"a\nb\nc\n")
            with open(z1, "wb") as fp:
                fp.write(b"a\x00c\x00")
            with open(z2, "wb") as fp:
                fp.write(b"b\x00c\x00")

            cases = [
                [f1, f2],
                ["-1", f1, f2],
                ["-2", f1, f2],
                ["-3", f1, f2],
                ["-12", f1, f2],
                ["-13", f1, f2],
                ["-23", f1, f2],
                ["-123", f1, f2],
                ["--total", f1, f2],
                ["--output-delimiter=|", "--total", f1, f2],
                ["--output-delimiter=", "--total", f1, f2],
                ["--output-delimiter=a", "--output-delimiter=b", f1, f2],
                ["-z", z1, z2],
                [u1, u2],
                ["--check-order", u1, u2],
                ["--nocheck-order", u1, u2],
                [f1],
                [],
                [f1, f2, f1],
                ["-Z", f1, f2],
                ["--check-order=x", f1, f2],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu("comm", args)

            # comm - f2 and comm - -
            self.assert_matches_gnu("comm", ["-", f2], data=b"a\nb\n")
            self.assert_matches_gnu("comm", ["-", "-"], data=b"a\nb\n")

            # No trailing newline
            with open(f1, "wb") as fp:
                fp.write(b"a\nb")
            with open(f2, "wb") as fp:
                fp.write(b"b\nc")
            self.assert_matches_gnu("comm", [f1, f2])

            # Missing file
            missing = os.path.join(tmp, "missing")
            self.assert_matches_gnu("comm", [missing, f2])

    def test_paste(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            f3 = os.path.join(tmp, "f3")
            empty = os.path.join(tmp, "empty")
            with open(f1, "wb") as fp:
                fp.write(b"1\n2\n3\n")
            with open(f2, "wb") as fp:
                fp.write(b"a\nb")
            with open(f3, "wb") as fp:
                fp.write(b"x\n")
            with open(empty, "wb") as fp:
                fp.write(b"")

            cases = [
                [f1, f2],
                [f1, f2, f3],
                ["-s", f1, f2],
                ["-s", empty, f1],
                ["-d", ",;", f1, f2, f3],
                ["-d", "", f1, f2],
                ["-d", r"\0,", f1, f2, f3],
                ["-d", r"\n\t\\", f1, f2, f3],
                ["-s", "-d", ",:", f1],
                ["-d", "abc\\", f1, f2],
                ["-d"],
                ["-Z"],
                ["--serial=x"],
                [f1, empty, f3],
                [empty, f1],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu("paste", args)

            # stdin pairs
            self.assert_matches_gnu("paste", ["-", "-"], data=b"a\nb\nc\nd\n")
            self.assert_matches_gnu("paste", ["-s", "-"], data=b"a\nb\nc")

            # -z mode
            z1 = os.path.join(tmp, "z1")
            z2 = os.path.join(tmp, "z2")
            with open(z1, "wb") as fp:
                fp.write(b"a\x00b\x00")
            with open(z2, "wb") as fp:
                fp.write(b"1\x002\x00")
            self.assert_matches_gnu("paste", ["-z", z1, z2])
            self.assert_matches_gnu("paste", ["-s", "-z", "-d", ",", z1])

            # Missing file
            missing = os.path.join(tmp, "missing")
            self.assert_matches_gnu("paste", [f1, missing])
            self.assert_matches_gnu("paste", ["-s", f1, missing, f2])


if __name__ == "__main__":
    unittest.main()
