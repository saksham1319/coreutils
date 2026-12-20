#!/usr/bin/env python3
"""Differential tests for date and printf against GNU coreutils 9.12."""

import os
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")
GNU_BIN = "/opt/homebrew/opt/coreutils/libexec/gnubin"


def run_tool(path, args, data=b""):
    merged = os.environ.copy()
    merged["LC_ALL"] = "C"
    merged["TZ"] = "UTC"
    proc = subprocess.run(
        [path, *args],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=merged,
    )
    return proc.returncode, proc.stdout, proc.stderr


class DatePrintfTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args, data=b""):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args, data=data)
        grc, gout, gerr = run_tool(gnu_path, args, data=data)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_date(self):
        cases = [
            ["-u", "-d", "@0"],
            ["-u", "-d", "@1700000000", "+%Y-%m-%d %H:%M:%S %Z"],
            ["-u", "-d", "@1700000000.123456789", "+%s.%N"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "-Iseconds"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "-Idate"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "-Iminutes"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "-Ihours"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "-R"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "--rfc-3339=seconds"],
            ["-u", "-d", "2024-03-15T12:34:56Z", "--rfc-3339=date"],
            ["-u", "-d", "2024-03-15T12:34:56.005Z", "--rfc-3339=ns"],
            ["-u", "-d", "2024-03-15T12:34:56+05:30", "+%Y-%m-%dT%H:%M:%SZ"],
            ["-u", "-f", "-", "+%Y-%m-%d"],
            ["-d", "not-a-date"],
            ["-Ibad"],
            ["--rfc-3339=bad"],
            ["-d", "@0", "-r", "/dev/null"],
            ["-Z"],
        ]
        for args in cases:
            with self.subTest(args=args):
                data = b"@0\n@86400\n" if args == ["-u", "-f", "-", "+%Y-%m-%d"] else b""
                self.assert_matches_gnu("date", args, data=data)

        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "ref")
            with open(f, "wb") as fp:
                fp.write(b"x")
            os.utime(f, (1700000000, 1700000000))
            self.assert_matches_gnu("date", ["-u", "-r", f, "+%s"])

    def test_printf(self):
        cases = [
            [],
            ["hello\\n"],
            ["%s %s\\n", "foo", "bar"],
            ["%s\\n", "a", "b", "c"],
            ["%d %i %u %o %x %X\\n", "-42", "42", "42", "63", "255", "255"],
            ["%05d %-5d %+d\\n", "7", "7", "7"],
            ["%.3f %e %g\\n", "3.14159", "1234.5", "0.001234"],
            ["%*.*s\\n", "6", "3", "abcdef"],
            ["%c %c\\n", "xyz", ""],
            ["%b\\n", "a\\nb\\tc\\0101\\x42"],
            ["%b\\n", "before\\cafter"],
            ["%q\\n", "hello world"],
            ["%q\\n", "simple"],
            ["%% %d\\n", "'A"],
            ["%d\\n", "0x10"],
            ["%d\\n", "010"],
            ["%d\\n", "abc"],
            ["%d\\n", "12abc"],
            ["%z", "1"],
            ["--", "-n\\n"],
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assert_matches_gnu("printf", args)


if __name__ == "__main__":
    unittest.main()
