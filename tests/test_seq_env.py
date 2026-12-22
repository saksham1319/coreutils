#!/usr/bin/env python3
"""Differential tests for seq and env against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
from gnu import GNU_BIN


def run_tool(path, args, data=b"", env=None):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    if env is not None:
        merged = env.copy()
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class SeqEnvTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_seq(self):
        cases = [
            ["5"],
            ["2", "5"],
            ["1", "2", "10"],
            ["5", "-1", "1"],
            ["10", "5"],
            ["0", "0.5", "2"],
            ["-w", "1", "10"],
            ["-w", "01", "1", "10"],
            ["-s", ", ", "1", "4"],
            ["-f", "%.2f", "0", "0.25", "1"],
            ["-f", "x=%g", "1", "3"],
            ["-w", "-f", "%g", "1", "3"],
            ["1", "0", "5"],
            ["abc"],
            ["NaN"],
            [],
            ["1", "2", "3", "4"],
            ["-f", "no_pct", "1", "3"],
            ["-f", "%d", "1", "3"],
            ["-f", "%g%", "1", "3"],
            ["-f", "%g %g", "1", "3"],
            ["18446744073709551614", "18446744073709551617"],
            ["99999999999999999999", "2", "100000000000000000003"],
            ["-s", ",", "99999999999999999999", "100000000000000000001"],
            ["100000000000000000001", "100000000000000000000"],
            ["9223372036854775800", "3", "9223372036854775815"],
            ["9007199254740991", "2", "9007199254740999"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("seq", args)

    def test_env(self):
        base_env = {"LC_ALL": "C", "FOO": "bar", "PATH": os.environ["PATH"]}
        cases = [
            [],
            ["-0"],
            ["-i"],
            ["-i", "A=1", "B=2"],
            ["-", "X=9"],
            ["-u", "FOO"],
            ["-u", "FOO", "BAZ=qux"],
            ["-i", "A=1", "/bin/sh", "-c", "echo $A:$FOO"],
            ["-u", "FOO", "/bin/sh", "-c", "echo $FOO"],
            ["-a", "custom0", "/bin/sh", "-c", "echo $0"],
            ["-S", "A=1 B=2 /bin/sh -c 'echo $A-$B'"],
            ["-0", "/bin/sh", "-c", "true"],
            ["-u", ""],
            ["-u", "A=B"],
            ["-C", "/tmp"],
            ["-a", "x"],
            ["/nonexistent_prismio_cmd_12345"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                if args in ([], ["-0"], ["-i"], ["-i", "A=1", "B=2"], ["-", "X=9"], ["-u", "FOO"], ["-u", "FOO", "BAZ=qux"]):
                    ours_path = os.path.join(BUILD, "env")
                    gnu_path = os.path.join(GNU_BIN, "env")
                    sep = b"\x00" if "-0" in args else b"\n"
                    orc, oout, oerr = run_tool(ours_path, args, env=base_env)
                    grc, gout, gerr = run_tool(gnu_path, args, env=base_env)
                    self.assertEqual((orc, oerr), (grc, gerr), f"env args={args}")
                    self.assertEqual(sorted(oout.split(sep)), sorted(gout.split(sep)), f"env args={args}")
                else:
                    self.assert_matches_gnu("env", args, env=base_env)

        with tempfile.TemporaryDirectory() as tmp:
            self.assert_matches_gnu("env", ["-C", tmp, "pwd"], env=base_env)
            env0 = os.path.join(tmp, "env0")
            with open(env0, "wb") as fp:
                fp.write(b"K1=v1\x00K2=v2\x00")
            self.assert_matches_gnu("env", ["-i", "--env0-from=" + env0], env=base_env)


if __name__ == "__main__":
    unittest.main()
