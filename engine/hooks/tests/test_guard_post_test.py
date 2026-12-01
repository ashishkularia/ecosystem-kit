#!/usr/bin/env python3
"""guard_post_test speaks only when a test run FAILED.

Usage evidence (2026-12-01, six weeks of mylantite transcripts): 439 of the
hook's 510 firings were PASS banners restating numbers already present in the
tool output directly above them. A summary earns its context only when it
points at something the reader must act on.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import _support
from _support import bash_payload, make_kit, run_hook

MOD = _support.load_hook("guard_post_test")
KIT = make_kit()


def run(command, stdout):
    with _support.patched(MOD, load_kit=lambda force_reload=False: KIT):
        return run_hook(MOD, bash_payload(command, tool_response={"stdout": stdout}))


class GuardPostTestTest(unittest.TestCase):
    def test_passing_run_is_silent(self):
        for command, output in (
            ("php artisan test", "OK (12 tests, 40 assertions)"),
            ("vendor/bin/pest", "Tests:    40 passed (128 assertions)"),
            ("npx vitest run", " Tests  7 passed (7)"),
            ("npx playwright test", "  5 passed (12.3s)"),
        ):
            code, out, err = run(command, output)
            self.assertEqual(code, 0)
            self.assertEqual(out, "", f"{command}: a PASS must print nothing")
            self.assertEqual(err, "")

    def test_failing_run_prints_the_summary(self):
        code, out, _ = run("vendor/bin/pest", "Tests:    2 failed, 38 passed (120 assertions)")
        self.assertEqual(code, 0)
        self.assertIn("FAIL", out)
        self.assertIn("Failed: 2", out)
        self.assertIn("Passed: 38", out)

    def test_every_failing_summary_shape_is_recognised(self):
        """Silence on PASS is only safe if no failing run is read as a pass."""
        failing = {
            "vitest, failed first": ("npx vitest run",
                                     " Test Files  1 failed | 3 passed (4)\n      Tests  2 failed | 40 passed (42)\n", 2),
            "vitest, all failed": ("npx vitest run", "      Tests  3 failed (3)\n", 3),
            "vitest, coloured": ("npm run test",
                                 "      Tests  \x1b[31m2 failed\x1b[39m | \x1b[32m40 passed\x1b[39m (42)\n", 2),
            "playwright, failed line first": ("npx playwright test",
                                              "  1 failed\n    [chromium] › auth.spec.ts:12 › login\n  5 passed (12.3s)\n", 1),
            "playwright, only failures": ("npx playwright test", "  2 failed\n", 2),
            "pest, with a risky test": ("vendor/bin/pest",
                                        "  Tests:    1 failed, 1 risky, 3 passed (9 assertions)\n", 1),
            "pest, nothing passed": ("vendor/bin/pest", "  Tests:    2 failed (3 assertions)\n", 2),
            "pest, with skipped": ("php artisan test",
                                   "  Tests:    2 failed, 1 skipped, 40 passed (128 assertions)\n", 2),
        }
        for name, (command, output, failed) in failing.items():
            with self.subTest(name):
                _code, out, _ = run(command, output)
                self.assertIn("FAIL", out)
                self.assertIn(f"Failed: {failed}", out)

    def test_phpunit_errors_count_as_failures(self):
        code, out, _ = run("phpunit", "Tests: 10, Assertions: 30, Failures: 1, Errors: 2")
        self.assertEqual(code, 0)
        self.assertIn("Failed: 3", out)

    def test_non_test_command_is_ignored(self):
        code, out, _ = run("ls -la", "Tests:    2 failed, 38 passed (120 assertions)")
        self.assertEqual((code, out), (0, ""))


if __name__ == "__main__":
    unittest.main()
