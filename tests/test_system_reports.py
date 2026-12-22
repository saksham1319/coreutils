"""uptime, who, pinky and df report the live machine, so only what holds still is compared."""
import os
import subprocess
import unittest

from gnu import GNU_BIN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, ".prismio", "build", "release")


def output(directory, tool, *args):
    env = dict(os.environ, LC_ALL="C")
    return subprocess.run([os.path.join(directory, tool), *args], capture_output=True, env=env, timeout=10).stdout


class SystemReportTests(unittest.TestCase):
    def test_uptime_knows_the_boot_time(self):
        self.assertNotIn(b"????", output(BUILD, "uptime"))

    def test_who_and_pinky(self):
        for tool, args in (("who", []), ("who", ["-b"]), ("pinky", []), ("pinky", ["-w"]), ("pinky", ["-q"])):
            with self.subTest(tool=tool, args=args):
                self.assertEqual(output(BUILD, tool, *args), output(GNU_BIN, tool, *args))

    def test_df_headings(self):
        for args in (["/"], ["-h", "/"], ["-m", "/"], ["-i", "/"], ["-T", "/"], ["-P", "/"]):
            with self.subTest(args=args):
                ours = output(BUILD, "df", *args).splitlines()[0]
                self.assertEqual(ours, output(GNU_BIN, "df", *args).splitlines()[0])


if __name__ == "__main__":
    unittest.main()
