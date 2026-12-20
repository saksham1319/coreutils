#!/usr/bin/env python3
"""Differential tests for test and [ against GNU coreutils 9.12."""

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


class TestBracketTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args)
        grc, gout, gerr = run_tool(gnu_path, args)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_expr_and_strings(self):
        cases = [
            [],
            [""],
            ["a"],
            ["--help"],
            ["--version"],
            ["-n", ""],
            ["-n", "abc"],
            ["-z", ""],
            ["-z", "abc"],
            ["!", ""],
            ["!", "a"],
            ["!", "!", "a"],
            ["a", "=", "a"],
            ["a", "==", "a"],
            ["a", "=", "b"],
            ["a", "!=", "b"],
            ["a", "<", "b"],
            ["b", "<", "a"],
            ["b", ">", "a"],
            ["10", "-eq", "10"],
            ["+010", "-eq", "10"],
            ["999999999999999999999999999", "-gt", "999999999999999999999999998"],
            ["-10", "-lt", "5"],
            ["5", "-le", "5"],
            ["5", "-ge", "6"],
            ["5", "-ne", "6"],
            ["-l", "hello", "-eq", "5"],
            ["5", "-eq", "-l", "hello"],
            ["-l", "abc", "-lt", "-l", "abcd"],
            ["(", "a", ")"],
            ["(", "a", "=", "a", ")"],
            ["!", "(", "a", "=", "b", ")"],
            ["a", "-a", "b"],
            ["a", "-a", ""],
            ["", "-o", "b"],
            ["", "-o", ""],
            ["abc", "-eq", "1"],
            ["a", "b", "c"],
            ["a", "-eq", "1", "extra"],
            ["-Q", "x"],
            ["-t", "abc"],
            ["-t", "9999"],
        ]
        for args in cases:
            with self.subTest(tool="test", args=args):
                self.assert_matches_gnu("test", args)
            if args not in (["--help"], ["--version"]):
                with self.subTest(tool="[", args=args + ["]"]):
                    self.assert_matches_gnu("[", args + ["]"])

        # Missing closing bracket
        self.assert_matches_gnu("[", [])
        self.assert_matches_gnu("[", ["a", "=", "a"])
        for flag in ("--help", "--version"):
            rc, out, err = run_tool(os.path.join(BUILD, "["), [flag])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(len(out) > 0)

    def test_file_operators(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            f2 = os.path.join(tmp, "f2")
            empty = os.path.join(tmp, "empty")
            d1 = os.path.join(tmp, "d1")
            link = os.path.join(tmp, "link")
            hard = os.path.join(tmp, "hard")
            fifo = os.path.join(tmp, "fifo")
            missing = os.path.join(tmp, "missing")
            with open(f1, "wb") as fp:
                fp.write(b"hi")
            with open(f2, "wb") as fp:
                fp.write(b"bye")
            with open(empty, "wb") as fp:
                pass
            os.mkdir(d1)
            os.symlink(f1, link)
            os.link(f1, hard)
            os.mkfifo(fifo)
            os.utime(f1, (1000, 1000))
            os.utime(f2, (2000, 2000))

            cases = [
                ["-e", f1], ["-e", missing],
                ["-f", f1], ["-f", d1], ["-f", link], ["-f", missing],
                ["-d", d1], ["-d", f1],
                ["-s", f1], ["-s", empty],
                ["-L", link], ["-L", f1],
                ["-h", link], ["-h", f1],
                ["-p", fifo], ["-p", f1],
                ["-r", f1], ["-w", f1], ["-x", f1],
                ["-O", f1], ["-G", f1],
                ["-u", f1], ["-g", f1], ["-k", f1],
                ["-S", f1], ["-b", f1], ["-c", "/dev/null"],
                ["-N", f1],
                [f1, "-ef", hard], [f1, "-ef", f2], [f1, "-ef", missing],
                [f2, "-nt", f1], [f1, "-nt", f2],
                [f1, "-ot", f2], [f2, "-ot", f1],
                [missing, "-ot", f1], [f1, "-nt", missing],
                ["-l", f1, "-nt", f2], ["-l", f1, "-ef", f2],
            ]
            for args in cases:
                with self.subTest(args=args):
                    self.assert_matches_gnu("test", args)


if __name__ == "__main__":
    unittest.main()
