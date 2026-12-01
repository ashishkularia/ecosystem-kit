#!/usr/bin/env python3
"""tools/memory-rotate: old ledger entries move to .memory/archive/ verbatim;
durable knowledge, undated entries and small files are left alone.
"""
import contextlib
import datetime
import importlib.machinery
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import _support

TOOL = Path(__file__).resolve().parents[3] / "tools" / "memory-rotate"
TODAY = datetime.date(2026, 12, 1)
PAD = "  padding so the file clears the size threshold " + "x" * 60 + "\n"


def load_tool():
    loader = importlib.machinery.SourceFileLoader("memory_rotate", str(TOOL))
    spec = importlib.util.spec_from_loader("memory_rotate", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


MR = load_tool()


class MemoryRotateTest(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp(prefix="kit-rotate-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        (self.repo / ".memory").mkdir()
        (self.repo / ".claude").mkdir()
        self.config({"min_kb": 1})

    def config(self, rotation):
        (self.repo / ".claude" / "kit.json").write_text(json.dumps({"memory_rotation": rotation}))

    def write(self, name, text):
        (self.repo / ".memory" / name).write_text(text)

    def read(self, rel):
        return (self.repo / ".memory" / rel).read_text()

    def rotate(self, **kwargs):
        lines = []
        moved = MR.rotate(str(self.repo), TODAY, out=lines.append, **kwargs)
        return moved, "\n".join(lines)

    # -- ledgers ------------------------------------------------------------

    def test_old_changelog_bullets_move_and_recent_ones_stay(self):
        self.write("CHANGELOG.md",
                   "# CHANGELOG\n\nintro line\n\n"
                   "- 2026-11-20 — recent\n" + PAD * 10 +
                   "- 2026-07-01 — old one\n  continuation\n" + PAD * 10 +
                   "- 2025-12-30 — last year\n")
        moved, _ = self.rotate()
        self.assertEqual(moved, 2)
        kept = self.read("CHANGELOG.md")
        self.assertIn("recent", kept)
        self.assertIn("intro line", kept)
        self.assertNotIn("old one", kept)
        self.assertIn("- 2026-07-01 — old one\n  continuation\n", self.read("archive/CHANGELOG-2026.md"))
        self.assertIn("last year", self.read("archive/CHANGELOG-2025.md"))

    def test_a_dated_section_moves_with_everything_under_it(self):
        self.write("DOCS-CHANGELOG.md",
                   "# DOCS\n\n## 2026-11-25\n- kept item\n\n"
                   "## 2026-06-01 (old day)\n- 2026-06-01 — nested dated bullet\n" + PAD * 20 +
                   "### sub heading\n- under the sub heading\n\n"
                   "## Undated notes\n- stays\n")
        self.rotate()
        kept = self.read("DOCS-CHANGELOG.md")
        self.assertIn("kept item", kept)
        self.assertIn("## Undated notes\n- stays\n", kept)
        self.assertNotIn("old day", kept)
        archived = self.read("archive/DOCS-CHANGELOG-2026.md")
        for piece in ("old day", "nested dated bullet", "under the sub heading"):
            self.assertIn(piece, archived)

    def test_an_undated_entry_never_moves(self):
        text = "# CHANGELOG\n- no date here\n" + PAD * 30 + "- **also undated**\n"
        self.write("CHANGELOG.md", text)
        moved, report = self.rotate()
        self.assertEqual(moved, 0)
        self.assertIn("nothing to rotate", report)
        self.assertEqual(self.read("CHANGELOG.md"), text)

    def test_a_dated_line_inside_a_code_fence_is_not_an_entry(self):
        self.write("CHANGELOG.md",
                   "- 2026-11-20 — recent\n```\n- 2026-01-01 — example in a fence\n```\n" + PAD * 30)
        moved, _ = self.rotate()
        self.assertEqual(moved, 0)

    # -- closed entries -----------------------------------------------------

    def test_only_checked_entries_with_an_old_newest_date_move(self):
        self.write("ISSUES.md",
                   "# ISSUES\n"
                   "- [ ] 2026-01-05 — open and old: stays\n" + PAD * 10 +
                   "- [x] 2026-01-05 — closed long ago\n  detail line\n" + PAD * 10 +
                   "- [x] 2026-01-05 — opened long ago, RESOLVED 2026-11-28\n"
                   "- [x] closed but undated\n")
        moved, _ = self.rotate()
        self.assertEqual(moved, 1)
        kept = self.read("ISSUES.md")
        self.assertIn("open and old", kept)
        self.assertIn("RESOLVED 2026-11-28", kept)
        self.assertIn("closed but undated", kept)
        self.assertIn("closed long ago\n  detail line\n", self.read("archive/ISSUES-2026.md"))

    def test_a_future_date_in_a_closed_entry_does_not_pin_it(self):
        self.write("VERIFY.md",
                   "- [x] 2026-02-01 — verified; recheck after 2027-06-01\n" + PAD * 30)
        moved, _ = self.rotate()
        self.assertEqual(moved, 1)

    # -- STATE --------------------------------------------------------------

    def test_state_keeps_its_newest_sections_whatever_their_order(self):
        self.write("STATE.md",
                   "# STATE\n\nLast validated: 2026-11-30\n\n"
                   "## What this repo is\nprose stays\n\n"
                   "## 2026-09-01 — older\n" + PAD * 10 +
                   "## 2026-11-30 — newest\nnow\n\n"
                   "## 2026-10-15 — middle\nmid\n\n"
                   "## 2026-08-01 — oldest\n" + PAD * 10)
        moved, _ = self.rotate()
        self.assertEqual(moved, 2)
        kept = self.read("STATE.md")
        for piece in ("Last validated", "prose stays", "newest", "middle"):
            self.assertIn(piece, kept)
        self.assertNotIn("older", kept)
        self.assertNotIn("oldest", kept)

    # -- guarantees ---------------------------------------------------------

    def test_durable_files_are_never_rotated(self):
        for name in ("DECISIONS.md", "GOTCHAS.md", "CONVENTIONS.md"):
            self.write(name, "- 2020-01-01 — ancient but binding\n" + PAD * 30)
        moved, _ = self.rotate()
        self.assertEqual(moved, 0)
        self.assertFalse((self.repo / ".memory" / "archive").exists())

    def test_a_small_file_is_left_alone(self):
        self.config({"min_kb": 24})
        self.write("CHANGELOG.md", "- 2020-01-01 — ancient\n" + PAD * 30)
        moved, _ = self.rotate()
        self.assertEqual(moved, 0)

    def test_nothing_is_lost(self):
        original = ("# CHANGELOG\n\n- 2026-11-20 — recent\n" + PAD * 5 +
                    "- 2026-03-01 — b\n" + PAD * 5 + "- 2026-02-01 — a\n" + PAD * 5)
        self.write("CHANGELOG.md", original)
        self.rotate()
        archived = self.read("archive/CHANGELOG-2026.md")
        after = self.read("CHANGELOG.md") + archived
        for line in original.splitlines():
            if line.strip():
                self.assertIn(line, after)
        self.assertLess(archived.index("2026-03-01"), archived.index("2026-02-01"))

    def test_a_second_run_adds_newer_entries_above_older_ones(self):
        self.write("CHANGELOG.md", "- 2026-02-01 — first batch\n" + PAD * 30)
        self.rotate()
        self.write("CHANGELOG.md", "- 2026-04-01 — second batch\n" + PAD * 30)
        self.rotate()
        archived = self.read("archive/CHANGELOG-2026.md")
        self.assertEqual(archived.count("# CHANGELOG archive"), 1)
        self.assertLess(archived.index("second batch"), archived.index("first batch"))

    def test_a_second_run_with_nothing_new_changes_nothing(self):
        self.write("CHANGELOG.md", "- 2026-11-20 — recent\n- 2026-02-01 — old\n" + PAD * 30)
        self.rotate()
        snapshot = (self.read("CHANGELOG.md"), self.read("archive/CHANGELOG-2026.md"))
        moved, _ = self.rotate()
        self.assertEqual(moved, 0)
        self.assertEqual(snapshot, (self.read("CHANGELOG.md"), self.read("archive/CHANGELOG-2026.md")))

    def test_dry_run_reports_and_writes_nothing(self):
        text = "- 2026-02-01 — old\n" + PAD * 30
        self.write("CHANGELOG.md", text)
        moved, report = self.rotate(dry_run=True)
        self.assertEqual(moved, 1)
        self.assertIn("would move", report)
        self.assertEqual(self.read("CHANGELOG.md"), text)
        self.assertFalse((self.repo / ".memory" / "archive").exists())

    def test_a_repo_can_opt_out(self):
        self.config({"enabled": False, "min_kb": 1})
        self.write("CHANGELOG.md", "- 2026-02-01 — old\n" + PAD * 30)
        moved, report = self.rotate()
        self.assertEqual(moved, 0)
        self.assertIn("disabled", report)

    def test_the_tool_and_the_engine_agree_on_defaults(self):
        constants = _support._ensure_constants()
        defaults = getattr(constants, "_KIT_DEFAULTS", None)
        if defaults is None:
            self.skipTest("stub _constants")
        self.assertEqual(MR.DEFAULTS, defaults["memory_rotation"])

    def test_cli_refuses_a_directory_without_memory(self):
        empty = tempfile.mkdtemp(prefix="kit-rotate-empty-")
        self.addCleanup(shutil.rmtree, empty, ignore_errors=True)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(MR.main([empty]), 1)
        self.assertIn("no .memory", err.getvalue())


if __name__ == "__main__":
    unittest.main()
