#!/usr/bin/env python3
"""Differential tests for expand and unexpand against GNU coreutils 9.12."""

import os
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


class ExpandUnexpandTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_expand(self):
        sample = b"\ta\tb\n  \tc\td\n1234567\tx\n\t\ty\nz\b\ta\nno_nl\t!"
        cases = [
            [],
            ["-i"],
            ["--initial"],
            ["-t", "4"],
            ["--tabs=4"],
            ["-4"],
            ["-t", "2,5"],
            ["-t", "2,/4"],
            ["-t", "2,+4"],
            ["-t", "3,6"],
            ["-t", "0"],
            ["-t", "4,2"],
            ["-t", "2,+4,/5"],
            ["-t", "a"],
            ["-t", "2/3"],
            ["-t", "2+3"],
            ["-t"],
            ["-Z"],
            ["--bad"],
            ["--ta"],
            ["--initial=x"],
            ["--", "-i"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("expand", args, data=sample)

        # UTF-8 multibyte width test
        utf8_sample = "é\tx\n中\ty\n  \t中\tz\n".encode("utf-8")
        for args in ([], ["-i"], ["-t", "4"]):
            with self.subTest(utf8_args=args):
                self.assert_matches_gnu("expand", args, data=utf8_sample, env={"LC_ALL": "en_US.UTF-8"})

        # Multi-file and missing file
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "a.txt")
            f2 = os.path.join(tmp, "b.txt")
            missing = os.path.join(tmp, "missing.txt")
            with open(f1, "wb") as fp:
                fp.write(b"a\tb")
            with open(f2, "wb") as fp:
                fp.write(b"\tc\n")
            self.assert_matches_gnu("expand", [f1, f2])
            self.assert_matches_gnu("expand", [f1, missing, f2])
            self.assert_matches_gnu("expand", [f1, "-", f2], data=b"\t!\n")

    def test_unexpand(self):
        sample = b"        a\n    b   c\n        d        e\n  \tf\n1234567 g\n\t h\nno_nl        x"
        cases = [
            [],
            ["-a"],
            ["--all"],
            ["-t", "4"],
            ["--tabs=4"],
            ["-t", "4", "--first-only"],
            ["-a", "--first-only"],
            ["-4"],
            ["-2,5"],
            ["-t", "2,5"],
            ["-t", "2,/4"],
            ["-t", "2,+4"],
            ["-t", "0"],
            ["-t", "4,2"],
            ["-t", "2,+4,/5"],
            ["-t", "x"],
            ["-t"],
            ["-Z"],
            ["--bad"],
            ["--all=x"],
            ["--first-only=x"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("unexpand", args, data=sample)

        # Backspace and single-space-before-tab-stop edge cases
        edge = b"       a\n       \tb\n        \tc\na\b        b\n1234567 \tx\n"
        for args in ([], ["-a"], ["-t", "4"], ["-t", "3,6"]):
            with self.subTest(edge_args=args):
                self.assert_matches_gnu("unexpand", args, data=edge)

        utf8_sample = "        é\n中      x\n  \t中  y\n".encode("utf-8")
        for args in ([], ["-a"], ["-t", "4"]):
            with self.subTest(utf8_args=args):
                self.assert_matches_gnu("unexpand", args, data=utf8_sample, env={"LC_ALL": "en_US.UTF-8"})

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "a.txt")
            f2 = os.path.join(tmp, "b.txt")
            missing = os.path.join(tmp, "missing.txt")
            with open(f1, "wb") as fp:
                fp.write(b"    ")
            with open(f2, "wb") as fp:
                fp.write(b"    x\n")
            self.assert_matches_gnu("unexpand", [f1, f2])
            self.assert_matches_gnu("unexpand", [f1, missing, f2])


if __name__ == "__main__":
    unittest.main()
