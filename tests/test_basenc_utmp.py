#!/usr/bin/env python3
"""Differential tests for basenc, users, who, and uptime against GNU coreutils 9.12."""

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


class BasencUtmpTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours = os.path.join(BUILD, tool)
        gnu = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours, args, data=data)
        grc, gout, gerr = run_tool(gnu, args, data=data)
        oerr = oerr.replace(ours.encode(), tool.encode())
        gerr = gerr.replace(gnu.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_basenc(self):
        sample = b"hello world!\x00\xff"
        for mode in ("--base64", "--base64url", "--base32", "--base32hex", "--base16", "--base2msbf", "--base2lsbf"):
            with self.subTest(mode=mode):
                self.assert_matches_gnu("basenc", [mode], data=sample)
                encoded = run_tool(os.path.join(GNU_BIN, "basenc"), [mode], data=sample)[1]
                self.assert_matches_gnu("basenc", [mode, "-d"], data=encoded)
        self.assert_matches_gnu("basenc", ["--base16", "-w", "4"], data=b"abcd")
        self.assert_matches_gnu("basenc", [])

    def test_users_who_uptime(self):
        for tool in ("users", "who", "uptime"):
            rc, out, err = run_tool(os.path.join(BUILD, tool), [])
            self.assertEqual((rc, err), (0, b""), f"{tool} failed: {err}")
        rc, out, err = run_tool(os.path.join(BUILD, "who"), ["-q"])
        self.assertEqual((rc, err), (0, b""))
        self.assertIn(b"# users=", out)
        rc, out, err = run_tool(os.path.join(BUILD, "uptime"), [])
        self.assertEqual((rc, err), (0, b""))
        self.assertIn(b"load average:", out)


if __name__ == "__main__":
    unittest.main()
