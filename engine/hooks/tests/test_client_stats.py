#!/usr/bin/env python3
"""_client.py records one line per hook call in .memory/cache/hook-stats.jsonl,
and `_client.py --stats` summarises it.

Before this the engine kept no record of what its hooks did: the 2026-12-01
usage review had to reconstruct "which hook fires how often, and says what"
from six weeks of session transcripts. Recording must never change a hook's
outcome, so every failure path here asserts the exit code as well.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import _support

HOOKS = {
    "quiet": "import sys\nsys.exit(0)\n",
    "talker": "import sys\nprint('advice ' * 10)\nsys.exit(0)\n",
    "secret_scanner": "import sys\nprint('BLOCKED: nope')\nsys.exit(2)\n",
}


class ClientStatsTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="kit-stats-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.hooks = os.path.join(self.root, ".claude", "hooks")
        os.makedirs(self.hooks)
        for name in ("_client.py", "_constants.py"):
            shutil.copy(os.path.join(_support.HOOKS_DIR, name), self.hooks)
        for name, source in HOOKS.items():
            with open(os.path.join(self.hooks, f"{name}.py"), "w") as f:
                f.write(source)
        # A fresh auto-start attempt keeps the client from spawning a daemon here.
        open(os.path.join(self.hooks, ".daemon.start_attempt"), "w").close()
        self.stats = os.path.join(self.root, ".memory", "cache", "hook-stats.jsonl")

    def client(self, *args, payload=None):
        return subprocess.run(
            [sys.executable, os.path.join(self.hooks, "_client.py"), *args],
            input=json.dumps(payload or {"hook_event_name": "PreToolUse", "tool_name": "Bash"}),
            capture_output=True, text=True, timeout=30)

    def rows(self):
        with open(self.stats) as f:
            return [json.loads(line) for line in f]

    def test_each_call_is_recorded_with_its_outcome(self):
        self.assertEqual(self.client("quiet").returncode, 0)
        self.assertEqual(self.client("talker").returncode, 0)
        self.assertEqual(self.client("secret_scanner").returncode, 2)
        quiet, talker, blocker = self.rows()
        self.assertEqual((quiet["hook"], quiet["exit"], quiet["out"]), ("quiet", 0, 0))
        self.assertEqual(quiet["event"], "PreToolUse")
        self.assertGreater(talker["out"], 50)
        self.assertEqual(blocker["exit"], 2)
        for row in (quiet, talker, blocker):
            self.assertIn("ms", row)
            self.assertIn("t", row)

    def test_the_hook_output_is_unchanged_by_recording(self):
        result = self.client("talker")
        self.assertEqual(result.stdout, "advice " * 10 + "\n")
        self.assertEqual(result.stderr, "")

    def test_an_unwritable_stats_path_never_changes_the_outcome(self):
        os.makedirs(os.path.dirname(self.stats))
        os.mkdir(self.stats)          # a directory where the file should be
        self.assertEqual(self.client("quiet").returncode, 0)
        blocked = self.client("secret_scanner")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("BLOCKED", blocked.stderr)

    def test_a_missing_hook_is_recorded_too(self):
        self.assertEqual(self.client("no_such_hook").returncode, 0)
        self.assertEqual(self.rows()[-1]["hook"], "no_such_hook")

    def test_the_log_is_capped(self):
        os.makedirs(os.path.dirname(self.stats))
        with open(self.stats, "w") as f:
            f.write("x" * (3 * 1024 * 1024))
        self.client("quiet")
        self.assertLess(os.path.getsize(self.stats), 1024)
        self.assertTrue(os.path.exists(self.stats + ".1"))

    def test_stats_summarises_calls_per_hook(self):
        for _ in range(3):
            self.client("talker")
        self.client("quiet")
        self.client("secret_scanner")
        result = self.client("--stats")
        self.assertEqual(result.returncode, 0)
        lines = {ln.split()[0]: ln.split() for ln in result.stdout.splitlines() if ln.strip()}
        # columns: hook calls spoke blocked avg_ms out_kb
        self.assertEqual(lines["talker"][1:4], ["3", "3", "0"])
        self.assertEqual(lines["quiet"][1:4], ["1", "0", "0"])
        self.assertEqual(lines["secret_scanner"][1:4], ["1", "1", "1"])

    def test_stats_with_no_log_says_so(self):
        result = self.client("--stats")
        self.assertEqual(result.returncode, 0)
        self.assertIn("no hook calls recorded", result.stdout)


if __name__ == "__main__":
    unittest.main()
