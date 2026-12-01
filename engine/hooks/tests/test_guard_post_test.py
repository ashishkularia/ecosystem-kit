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

    def test_phpunit_errors_count_as_failures(self):
        code, out, _ = run("phpunit", "Tests: 10, Assertions: 30, Failures: 1, Errors: 2")
        self.assertEqual(code, 0)
        self.assertIn("Failed: 3", out)

    def test_non_test_command_is_ignored(self):
        code, out, _ = run("ls -la", "Tests:    2 failed, 38 passed (120 assertions)")
        self.assertEqual((code, out), (0, ""))


if __name__ == "__main__":
    unittest.main()
