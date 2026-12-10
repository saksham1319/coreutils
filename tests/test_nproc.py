#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import unittest

NPROC = str(Path(__file__).resolve().parents[1] / '.prismio/build/release/nproc')


class NprocTests(unittest.TestCase):
    def test_prints_positive_count(self):
        result = subprocess.run([NPROC], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0)
        self.assertGreater(int(result.stdout), 0)

    def test_all_and_ignore(self):
        configured = subprocess.run([NPROC, '--all'], capture_output=True,
                                    text=True, timeout=5, check=True)
        result = subprocess.run([NPROC, '--all', '--ignore=1'], capture_output=True,
                                text=True, timeout=5, check=True)
        self.assertEqual(int(result.stdout), max(1, int(configured.stdout) - 1))
        for args in [['--ignore=-1'], ['--ignore'], ['unexpected']]:
            with self.subTest(args=args):
                self.assertNotEqual(subprocess.run([NPROC, *args], capture_output=True,
                                                   timeout=5).returncode, 0)

    def test_openmp_overrides(self):
        env = dict(os.environ, OMP_NUM_THREADS='42,2', OMP_THREAD_LIMIT='8')
        result = subprocess.run([NPROC, '--ignore=3'], env=env, capture_output=True,
                                text=True, timeout=5, check=True)
        self.assertEqual(result.stdout, '5\n')
        baseline = subprocess.run([NPROC, '--all'], env=env, capture_output=True,
                                  text=True, timeout=5, check=True)
        env['OMP_NUM_THREADS'] = '1'
        changed = subprocess.run([NPROC, '--all'], env=env, capture_output=True,
                                 text=True, timeout=5, check=True)
        self.assertEqual(baseline.stdout, changed.stdout)

    @unittest.skipUnless(hasattr(os, 'sched_getaffinity'), 'requires Linux affinity')
    def test_respects_process_affinity(self):
        available = os.sched_getaffinity(0)
        if not available:
            self.skipTest('empty affinity mask')
        def restrict():
            os.sched_setaffinity(0, {min(available)})
        result = subprocess.run([NPROC], preexec_fn=restrict, capture_output=True,
                                text=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout), (0, '1\n'))


if __name__ == '__main__':
    unittest.main()
