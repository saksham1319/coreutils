#!/usr/bin/env python3
"""Every tool describes itself in this project's words."""
from pathlib import Path
import subprocess
import unittest

BIN = Path(__file__).resolve().parents[1] / '.prismio/build/release'
# These read their operands as data or have no --help.
NO_HELP = {'clear', 'file', 'find', 'grep', 'rev', 'test', 'which', 'xargs'}
BORROWED = (b'gnu.org', b'GNU coreutils', b'GPL', b'Free Software Foundation', b'Written by')


class HelpTests(unittest.TestCase):
    def test_help_and_version(self):
        tools = sorted(p for p in BIN.iterdir()
                       if p.is_file() and not p.name.endswith('.inputs') and p.name not in NO_HELP)
        self.assertGreater(len(tools), 100)
        for tool in tools:
            with self.subTest(tool=tool.name):
                usage = subprocess.run([tool.name, '--help'], executable=str(tool),
                                       capture_output=True, stdin=subprocess.DEVNULL, timeout=10)
                self.assertTrue(usage.stdout.startswith(b'Usage: '), usage.stdout[:80])
                version = subprocess.run([tool.name, '--version'], executable=str(tool),
                                         capture_output=True, stdin=subprocess.DEVNULL, timeout=10)
                for borrowed in BORROWED:
                    self.assertNotIn(borrowed, usage.stdout + version.stdout)


if __name__ == '__main__':
    unittest.main()
