#!/usr/bin/env python3
"""Differential tests for chown and chgrp against GNU coreutils 9.12."""

import grp
import os
import pwd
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


class ChownChgrpTests(unittest.TestCase):
    def assert_matches_gnu(self, tool, args):
        ours_path = os.path.join(BUILD, tool)
        gnu_path = os.path.join(GNU_BIN, tool)
        orc, oout, oerr = run_tool(ours_path, args)
        grc, gout, gerr = run_tool(gnu_path, args)
        oerr = oerr.replace(ours_path.encode(), tool.encode())
        gerr = gerr.replace(gnu_path.encode(), tool.encode())
        self.assertEqual((orc, oout, oerr), (grc, gout, gerr), f"{tool} args={args}")

    def test_chown_and_chgrp(self):
        me = pwd.getpwuid(os.getuid()).pw_name
        my_gid = os.getgid()
        my_grp = grp.getgrgid(my_gid).gr_name

        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "file")
            ref = os.path.join(tmp, "ref")
            with open(f, "w") as fp:
                fp.write("hello")
            with open(ref, "w") as fp:
                fp.write("ref")

            # No-op change to current user/group succeeds and reports retained with -v.
            self.assert_matches_gnu("chown", ["-v", f"{me}:{my_grp}", f])
            self.assert_matches_gnu("chown", ["-c", f"{me}:{my_grp}", f])
            self.assert_matches_gnu("chown", ["-v", "--reference=" + ref, f])
            self.assert_matches_gnu("chgrp", ["-v", my_grp, f])
            self.assert_matches_gnu("chgrp", ["-c", str(my_gid), f])
            self.assert_matches_gnu("chgrp", ["-v", "--reference=" + ref, f])

            # --from mismatch skips cleanly
            self.assert_matches_gnu("chown", ["--from=0:0", "-v", f"{me}:{my_grp}", f])

            # Diagnostics
            for args in ([], [me], ["no_such_prismio_user_999", f], ["-Z"], ["-R", "-P", "--dereference", f]):
                with self.subTest(tool="chown", args=args):
                    self.assert_matches_gnu("chown", args)

            for args in ([], [my_grp], ["no_such_prismio_group_999", f], ["-Z"], ["-R", "-P", "--dereference", f]):
                with self.subTest(tool="chgrp", args=args):
                    self.assert_matches_gnu("chgrp", args)

            missing = os.path.join(tmp, "missing")
            rc, out, err = run_tool(os.path.join(BUILD, "chown"), ["-f", me, missing])
            self.assertEqual((rc, out, err), (1, b"", b""))
            rc, out, err = run_tool(os.path.join(BUILD, "chgrp"), ["-f", my_grp, missing])
            self.assertEqual((rc, out, err), (1, b"", b""))


if __name__ == "__main__":
    unittest.main()
