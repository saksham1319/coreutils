#!/usr/bin/env python3
"""Differential tests for nl and shuf against GNU coreutils 9.12."""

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


class NlShufTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_nl(self):
        sample = b"alpha\n\n\nbeta\n\\:\\:\\:\nhead\n\\:\\:\nbody\n\\:\nfoot\n"
        cases = [
            [],
            ["-ba"],
            ["-bn"],
            ["-bt"],
            ["-ha", "-ba", "-fa"],
            ["-p", "-ha", "-ba", "-fa"],
            ["-n", "ln"],
            ["-n", "rz"],
            ["-n", "rn"],
            ["-w", "3", "-n", "rz", "-v", "-2", "-i", "2"],
            ["-ba", "-l", "2"],
            ["-s", ": "],
            ["-d", ""],
            ["-d", "#"],
            ["-bp^b"],
            ["-bx"],
            ["-hx"],
            ["-fx"],
            ["-nx"],
            ["-w", "0"],
            ["-l", "0"],
            ["-v", "abc"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("nl", args, data=sample)

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            missing = os.path.join(tmp, "missing")
            with open(f1, "wb") as fp:
                fp.write(b"one\n\ntwo\n")
            self.assert_matches_gnu("nl", [f1])
            self.assert_matches_gnu("nl", [f1, missing])

    def test_shuf(self):
        shuf_bin = os.path.join(BUILD, "shuf")
        # Permutation invariants
        rc, out, err = run_tool(shuf_bin, ["-e", "a", "b", "c", "d"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted(out.decode().splitlines()), ["a", "b", "c", "d"])

        rc, out, err = run_tool(shuf_bin, ["-i", "10-15"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted(out.decode().splitlines()), [str(x) for x in range(10, 16)])

        rc, out, err = run_tool(shuf_bin, ["-i", "1-100", "-n", "5"])
        self.assertEqual(rc, 0, err)
        lines = out.decode().splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(len(set(lines)), 5)
        self.assertTrue(all(1 <= int(x) <= 100 for x in lines))

        rc, out, err = run_tool(shuf_bin, ["-e", "only", "-r", "-n", "4"])
        self.assertEqual((rc, out, err), (0, b"only\nonly\nonly\nonly\n", b""))

        rc, out, err = run_tool(shuf_bin, ["-z", "-e", "a", "b"])
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted(out.split(b"\x00")[:-1]), [b"a", b"b"])

        # Output file & random-source
        with tempfile.TemporaryDirectory() as tmp:
            out_file = os.path.join(tmp, "out.txt")
            rc, out, err = run_tool(shuf_bin, ["-i", "1-3", "-o", out_file])
            self.assertEqual((rc, out, err), (0, b"", b""))
            with open(out_file, "r") as fp:
                self.assertEqual(sorted(fp.read().splitlines()), ["1", "2", "3"])

            rs = os.path.join(tmp, "rand")
            with open(rs, "wb") as fp:
                fp.write(b"\x01\x02\x03\x04" * 256)
            rc1, o1, e1 = run_tool(shuf_bin, ["--random-source=" + rs, "-i", "1-10"])
            rc2, o2, e2 = run_tool(shuf_bin, ["--random-source=" + rs, "-i", "1-10"])
            self.assertEqual((rc1, e1), (0, b""))
            self.assertEqual((rc2, e2), (0, b""))
            self.assertEqual(o1, o2)

        # Differential error diagnostics
        err_cases = [
            ["-e", "-i", "1-3"],
            ["-i", "1-3", "extra"],
            ["-i", "5-2"],
            ["-i", "bad"],
            ["-i", "1-2", "-i", "3-4"],
            ["-n", "bad"],
            ["-o", "a", "-o", "b"],
            ["-r", "-n", "1"],
            ["-Z"],
        ]
        for args in err_cases:
            with self.subTest(err_args=args):
                self.assert_matches_gnu("shuf", args, data=b"")


if __name__ == "__main__":
    unittest.main()
