#!/usr/bin/env python3
"""Differential tests for md5sum and sha{1,224,256,384,512}sum against GNU 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"

TOOLS = ["md5sum", "sha1sum", "sha224sum", "sha256sum", "sha384sum", "sha512sum"]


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


class DigestTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data)
        grc, gout, gerr = run_tool(gnu_path, args, data=data)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_all_digests(self):
        samples = [
            b"",
            b"abc",
            b"The quick brown fox jumps over the lazy dog\n",
            bytes(range(256)) * 3,
            b"x" * 1000,
        ]
        for tool in TOOLS:
            for data in samples:
                with self.subTest(tool=tool, length=len(data)):
                    self.assert_matches_gnu(tool, [], data=data)
                    self.assert_matches_gnu(tool, ["-b"], data=data)
                    self.assert_matches_gnu(tool, ["--tag"], data=data)
                    self.assert_matches_gnu(tool, ["-z"], data=data)

        # File + --check verification
        with tempfile.TemporaryDirectory() as tmp:
            f1 = os.path.join(tmp, "a.bin")
            f2 = os.path.join(tmp, "b.bin")
            with open(f1, "wb") as fp:
                fp.write(b"hello world\n")
            with open(f2, "wb") as fp:
                fp.write(b"\x00\xff\xaa\x55" * 128)
            for tool in TOOLS:
                with self.subTest(check_tool=tool):
                    _, sums, _ = run_tool(os.path.join(GNU_BIN, tool), [f1, f2])
                    sum_file = os.path.join(tmp, f"{tool}.txt")
                    with open(sum_file, "wb") as fp:
                        fp.write(sums)
                    self.assert_matches_gnu(tool, ["-c", sum_file])
                    self.assert_matches_gnu(tool, ["-c", "--quiet", sum_file])
                    self.assert_matches_gnu(tool, ["-c", "--status", sum_file])

                    _, tag_sums, _ = run_tool(os.path.join(GNU_BIN, tool), ["--tag", f1])
                    self.assert_matches_gnu(tool, ["-c"], data=tag_sums)

                    # Tampered checksum
                    bad_file = os.path.join(tmp, f"{tool}.bad")
                    with open(bad_file, "wb") as fp:
                        fp.write(sums.replace(b"a", b"b", 1))
                    orc, oout, oerr = run_tool(os.path.join(BUILD, tool), ["-c", bad_file])
                    grc, gout, gerr = run_tool(os.path.join(GNU_BIN, tool), ["-c", bad_file])
                    self.assertEqual((orc, oout), (grc, gout))
                    self.assertEqual(orc, 1)


if __name__ == "__main__":
    unittest.main()
