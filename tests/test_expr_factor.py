#!/usr/bin/env python3
"""Differential tests for expr and factor against GNU coreutils 9.12."""

import os
import subprocess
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


class ExprFactorTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data)
        grc, gout, gerr = run_tool(gnu_path, args, data=data)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args} data={data!r}")

    def test_expr(self):
        cases = [
            ["1", "+", "2"],
            ["2", "+", "3", "*", "4"],
            ["(", "2", "+", "3", ")", "*", "4"],
            ["10", "-", "3", "-", "2"],
            ["20", "/", "6"],
            ["-20", "/", "6"],
            ["20", "%", "6"],
            ["-20", "%", "6"],
            ["0"],
            ["00"],
            [""],
            ["abc"],
            ["1", "|", "2"],
            ["0", "|", "2"],
            ["0", "|", "0"],
            ["1", "&", "2"],
            ["0", "&", "2"],
            ["1", "&", "0"],
            ["5", "<", "10"],
            ["10", "<", "5"],
            ["10", "=", "10"],
            ["10", "==", "10"],
            ["010", "=", "10"],
            ["a", "<", "b"],
            ["a", "!=", "b"],
            ["10", ">=", "10"],
            ["10", "<=", "9"],
            ["10", ">", "9"],
            ["abc", ":", "a\\(.*\\)"],
            ["abc", ":", "a.*"],
            ["abc", ":", "z.*"],
            ["match", "hello123", "[a-z]*"],
            ["match", "hello123", "\\([a-z]*\\)\\([0-9]*\\)"],
            ["substr", "abcdef", "2", "3"],
            ["substr", "abcdef", "0", "3"],
            ["substr", "abcdef", "10", "3"],
            ["substr", "abcdef", "2", "-1"],
            ["index", "abcdef", "cd"],
            ["index", "abcdef", "xyz"],
            ["index", "abcdef", ""],
            ["length", "abcdef"],
            ["length", ""],
            ["+", "match"],
            ["+", "length"],
            ["--", "-5", "+", "2"],
            ["5", "/", "0"],
            ["5", "%", "0"],
            ["a", "+", "1"],
            [],
            ["1", "2"],
            ["(", "1", "+", "2"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("expr", args)

        for flag in ("--help", "--version"):
            rc, out, err = run_tool(os.path.join(BUILD, "expr"), [flag])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(len(out) > 0)

    def test_factor(self):
        cases = [
            [],
            ["0"],
            ["1"],
            ["2"],
            ["3"],
            ["4"],
            ["12"],
            ["60"],
            ["97"],
            ["100", "101", "102"],
            ["+42"],
            ["00018"],
            ["-h", "12", "360", "1", "0"],
            ["--exponents", "1024"],
            ["18446744073709551615"],
            ["18446744073709551557"],  # largest 64-bit prime
            ["999999999999999989"],    # prime
            ["1000000000000000003"],   # composite
            ["4294967297"],            # Fermat F5 = 641 * 6700417
            ["-1"],
            ["abc"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("factor", args)

        for flag in ("--help", "--version"):
            rc, out, err = run_tool(os.path.join(BUILD, "factor"), [flag])
            self.assertEqual((rc, err), (0, b""))
            self.assertTrue(len(out) > 0)

        # stdin mode
        self.assert_matches_gnu("factor", [], data=b"0 1 2 12\n360\t97\n")
        self.assert_matches_gnu("factor", ["-h"], data=b"8 16 18 100\n")
        self.assert_matches_gnu("factor", [], data=b"12 bad 15\n")


if __name__ == "__main__":
    unittest.main()
