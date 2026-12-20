#!/usr/bin/env python3
"""Differential tests for tr against GNU coreutils 9.12."""

import os
import subprocess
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


class TrTests(unittest.TestCase):
    def assert_matches_gnu(self, args, data=b""):
        ours_path = os.path.join(BUILD, "tr")
        gnu_path = os.path.join(GNU_BIN, "tr")
        orc, oout, oerr = run_tool(ours_path, args, data=data)
        grc, gout, gerr = run_tool(gnu_path, args, data=data)
        oerr = oerr.replace(ours_path.encode(), b"tr")
        gerr = gerr.replace(gnu_path.encode(), b"tr")
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"tr args={args}")

    def test_tr_all(self):
        sample = b"Hello,   World!!! 12345\nfoo\t\tbar\n"
        cases = [
            ["a-z", "A-Z"],
            ["[:lower:]", "[:upper:]"],
            ["[:upper:]", "[:lower:]"],
            ["-d", "aeiou"],
            ["-d", "[:digit:]"],
            ["-dc", "a-zA-Z\n"],
            ["-s", " "],
            ["-s", " !"],
            ["-ds", "[:punct:]", " "],
            ["-cs", "a-zA-Z", "\n"],
            ["-t", "abcde", "xy"],
            ["abcde", "xy"],
            ["a-z", "[x*]"],
            ["a-z", "[x*3]y"],
            ["\\n", "\\000"],
            ["[=a=]", "X"],
            ["-d", "a", "b"],
            ["a-z"],
            [],
            ["-ds", "a"],
            ["z-a", "A-Z"],
            ["[:bogus:]", "a"],
            ["[::]", "a"],
            ["[a*]", "b"],
            ["a", "[b*][c*]"],
            ["abc", ""],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu(args, data=sample)


if __name__ == "__main__":
    unittest.main()
