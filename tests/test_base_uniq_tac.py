#!/usr/bin/env python3
"""Differential tests for base64, base32, uniq, and tac against GNU coreutils 9.12."""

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


class BaseUniqTacTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b"", env=None):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data, env=env)
        grc, gout, gerr = run_tool(gnu_path, args, data=data, env=env)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_base64_and_base32(self):
        samples = [b"", b"f", b"fo", b"foo", b"foob", b"fooba", b"foobar", bytes(range(256))]
        for tool in ("base64", "base32"):
            for data in samples:
                for wrap_args in ([], ["-w", "0"], ["-w", "16"], ["--wrap=10"]):
                    with self.subTest(tool=tool, length=len(data), wrap=wrap_args):
                        self.assert_matches_gnu(tool, wrap_args, data=data)
                        _, enc, _ = run_tool(os.path.join(GNU_BIN, tool), wrap_args, data=data)
                        self.assert_matches_gnu(tool, ["-d"], data=enc)
            # Ignore garbage and invalid input
            self.assert_matches_gnu(tool, ["-d", "-i"], data=b"M!F?R\nG G===\n" if tool == "base32" else b"Zm!9v\nYmFy\n")
            self.assert_matches_gnu(tool, ["-d"], data=b"!!!invalid!!!")
            self.assert_matches_gnu(tool, ["-w", "abc"])
            self.assert_matches_gnu(tool, ["-Z"])
            self.assert_matches_gnu(tool, ["a", "b"])
            with tempfile.TemporaryDirectory() as tmp:
                missing = os.path.join(tmp, "missing")
                self.assert_matches_gnu(tool, [missing])

    def test_uniq(self):
        sample = b"a\na\nb\nc\nc\nc\nd\nA\na\n"
        cases = [
            [],
            ["-c"],
            ["-d"],
            ["-u"],
            ["-D"],
            ["--all-repeated=none"],
            ["--all-repeated=prepend"],
            ["--all-repeated=separate"],
            ["--group"],
            ["--group=prepend"],
            ["--group=append"],
            ["--group=both"],
            ["-i"],
            ["-i", "-c"],
            ["-d", "-u"],
            ["--group", "-c"],
            ["-c", "-D"],
            ["--all-repeated=bad"],
            ["--group=bad"],
            ["-f", "x"],
            ["-s", "-1"],
            ["-w", "bad"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("uniq", args, data=sample)

        fields = b"1 alpha\n2 alpha\n3 beta\n4 beta\n5 gamma\n"
        for args in (["-f", "1"], ["-f", "1", "-c"], ["-1"], ["-s", "2"], ["-w", "3"], ["+2"]):
            with self.subTest(fields_args=args):
                self.assert_matches_gnu("uniq", args, data=fields)
        self.assert_matches_gnu("uniq", ["+2"], data=fields, env={"_POSIX2_VERSION": "199209"})

        zdata = b"a\x00a\x00b\x00b\x00c\x00"
        self.assert_matches_gnu("uniq", ["-z", "-c"], data=zdata)

        # File input and output
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "in.txt")
            dst_ours = os.path.join(tmp, "out_ours.txt")
            dst_gnu = os.path.join(tmp, "out_gnu.txt")
            with open(src, "wb") as fp:
                fp.write(sample)
            orc, oout, oerr = run_tool(os.path.join(BUILD, "uniq"), ["-c", src, dst_ours])
            grc, gout, gerr = run_tool(os.path.join(GNU_BIN, "uniq"), ["-c", src, dst_gnu])
            self.assertEqual((orc, oout, oerr), (grc, gout, gerr))
            with open(dst_ours, "rb") as a, open(dst_gnu, "rb") as b:
                self.assertEqual(a.read(), b.read())
            self.assert_matches_gnu("uniq", [src, dst_ours, src])
            missing = os.path.join(tmp, "missing")
            self.assert_matches_gnu("uniq", [missing])

    def test_tac(self):
        samples = [
            b"",
            b"a\nb\nc\n",
            b"a\nb\nc",
            b"only",
            b"\n\n",
            b"1::2::3::",
            b"1::2::3",
            b"a\x00b\x00c\x00",
        ]
        for data in samples:
            for args in ([], ["-b"], ["-s", "::"], ["-b", "-s", "::"], ["-s", ""]):
                with self.subTest(args=args, data=data):
                    self.assert_matches_gnu("tac", args, data=data)

        # Basic regex separator
        rdata = b"a, b; c, d"
        self.assert_matches_gnu("tac", ["-r", "-s", "[,;] "], data=rdata)
        self.assert_matches_gnu("tac", ["-b", "-r", "-s", "[,;] "], data=rdata)
        self.assert_matches_gnu("tac", ["-r", "-s", ""], data=b"abc")
        self.assert_matches_gnu("tac", ["-Z"])

        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "f1")
            missing = os.path.join(tmp, "missing")
            with open(f1, "wb") as fp:
                fp.write(b"x\ny\nz\n")
            self.assert_matches_gnu("tac", [f1])
            self.assert_matches_gnu("tac", [f1, missing])


if __name__ == "__main__":
    unittest.main()
