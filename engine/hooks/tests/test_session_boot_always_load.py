#!/usr/bin/env python3
"""session_boot's always-load list: small files are read whole, large ones by
section.

"Read each of these now" stops being a fair instruction once a file has grown:
on 2026-12-01 mylantite's three always-load files were 147 KB (about 37k tokens
before any work), meritick's STATE.md alone was 92 KB. Past a size threshold
the boot context lists the file's `## ` sections with line numbers instead, so
a session reads the sections its task touches.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import _support

MOD = _support.load_hook("session_boot")


class AlwaysLoadTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="kit-always-load-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        os.makedirs(os.path.join(self.root, ".memory"))

    def write(self, rel, text):
        with open(os.path.join(self.root, rel), "w", encoding="utf-8") as f:
            f.write(text)
        return rel

    def lines(self, paths, max_kb=24):
        with _support.patched(MOD, PROJECT_ROOT=self.root):
            return MOD.always_load_lines(paths, max_kb)

    def test_small_files_are_listed_to_be_read_whole(self):
        small = self.write(".memory/GOTCHAS.md", "# GOTCHAS\n\n## Docker\n- a trap\n")
        out = self.lines([small])
        self.assertEqual(out, [f"  - {small}"])

    def test_a_large_file_is_listed_with_its_sections(self):
        body = "# GOTCHAS\n\nintro\n\n## Docker\n" + ("- a trap\n" * 3000) + "## Billing\n- another\n"
        big = self.write(".memory/GOTCHAS.md", body)
        out = self.lines([big])
        self.assertIn("KB", out[0])
        self.assertIn("sections", out[0])
        self.assertIn("      L5: Docker", out)
        self.assertIn("      L3006: Billing", out)

    def test_a_fenced_heading_is_not_a_section(self):
        body = "## Real\n```\n## not a heading\n```\n" + ("x\n" * 20000)
        big = self.write(".memory/CONVENTIONS.md", body)
        out = self.lines([big])
        self.assertEqual([ln for ln in out if "not a heading" in ln], [])
        self.assertIn("      L1: Real", out)

    def test_a_heading_inside_an_html_comment_is_not_a_section(self):
        body = ("## Real\n" + ("x\n" * 20000) +
                "<!-- Entry format:\n\n## YYYY-MM-DD — headline\n\n-->\n## After\n")
        big = self.write(".memory/STATE.md", body)
        out = self.lines([big])
        self.assertEqual([ln for ln in out if "YYYY" in ln], [])
        self.assertIn("      L20007: After", out)

    def test_a_long_section_list_is_capped(self):
        body = "".join(f"## Section {i}\n" + ("x\n" * 400) for i in range(60))
        big = self.write(".memory/STATE.md", body)
        out = self.lines([big])
        sections = [ln for ln in out if ln.startswith("      L")]
        self.assertEqual(len(sections), MOD.MAX_SECTIONS_LISTED)
        self.assertIn(f"and {60 - MOD.MAX_SECTIONS_LISTED} more", out[-1])

    def test_a_large_file_without_sections_says_to_search_it(self):
        big = self.write(".memory/STATE.md", "plain line\n" * 5000)
        out = self.lines([big])
        self.assertEqual(len(out), 1)
        self.assertIn("search", out[0])

    def test_zero_disables_the_threshold(self):
        big = self.write(".memory/STATE.md", "## A\n" + "plain line\n" * 5000)
        self.assertEqual(self.lines([big], max_kb=0), [f"  - {big}"])

    def test_a_missing_file_is_still_listed(self):
        self.assertEqual(self.lines([".memory/NOPE.md"]), ["  - .memory/NOPE.md"])

    def test_the_boot_context_uses_the_configured_threshold(self):
        big = self.write(".memory/GOTCHAS.md", "## Docker\n" + "- a trap\n" * 3000)
        kit = _support.make_kit(always_load=[big], always_load_max_kb=1)
        with _support.patched(MOD, PROJECT_ROOT=self.root,
                              MEMORY_DIR=os.path.join(self.root, ".memory"),
                              load_kit=lambda force_reload=False: kit):
            context = MOD.build_context()
        self.assertIn("L1: Docker", context)


if __name__ == "__main__":
    unittest.main()
