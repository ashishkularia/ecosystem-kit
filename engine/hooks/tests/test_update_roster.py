#!/usr/bin/env python3
"""installer/update.sh, end to end, on a repo installed from the kit as it was
before the roster was rebuilt (2026-12-02): what a real target goes through.

Unit tests cover retire.py's rules. These run the actual scripts, because the
defect that mattered was in how the steps combine: three installed repos would
have received the new `/dev` ("spawn the `reviewer` subagent") while keeping
their own older reviewer.md, which Claude Code does not register as a subagent.

Needs the kit's git history and a clean templates tree; skipped otherwise.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[3]
ROSTER = ("templates/commands", "templates/agents", "templates/skills")
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@x")


def kit_git(*args):
    return subprocess.run(["git", "-C", str(KIT), *args], capture_output=True, text=True)


def old_roster_commit():
    """The last kit commit that still shipped the six-agent roster."""
    removed = kit_git("rev-list", "-n", "1", "HEAD", "--", "templates/agents/conductor.md").stdout.strip()
    if not removed or (KIT / "templates/agents/conductor.md").exists():
        return ""
    parent = kit_git("rev-parse", "--verify", "-q", f"{removed}^").stdout.strip()
    return parent


class UpdateRosterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = old_roster_commit()
        if not cls.old:
            raise unittest.SkipTest("kit history does not reach the old roster (shallow clone?)")
        if kit_git("status", "--porcelain", "--", *ROSTER).stdout.strip():
            raise unittest.SkipTest("templates have uncommitted changes; retire.py refuses to run")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kit-update-roster-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.target = self.tmp / "proj"
        self.target.mkdir()
        subprocess.run(["git", "-C", str(self.target), "init", "-q", "-b", "main"], check=True, env=ENV)
        subprocess.run(["bash", str(KIT / "installer/install.sh"), str(self.target), "percale"],
                       check=True, capture_output=True, env=ENV)
        # Rewind the roster to what the old kit installed, and say so in the stamp.
        claude = self.target / ".claude"
        for kind in ("commands", "agents", "skills"):
            shutil.rmtree(claude / kind)
            (claude / kind).mkdir()
        for path in kit_git("ls-tree", "-r", "--name-only", self.old, "--", *ROSTER).stdout.split():
            content = subprocess.run(["git", "-C", str(KIT), "show", f"{self.old}:{path}"],
                                     capture_output=True, check=True).stdout
            dest = claude / path.split("/", 1)[1]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        (claude / "kit-version").write_text(f"1.0.0\n# updated 2026-11-02 from kit commit {self.old[:7]}\n")

    def update(self):
        result = subprocess.run(["bash", str(KIT / "installer/update.sh"), str(self.target)],
                                capture_output=True, text=True, env=ENV)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def installed(self, rel):
        return (self.target / ".claude" / rel).read_bytes()

    def kit_file(self, rel):
        return (KIT / "templates" / rel).read_bytes()

    def test_an_untouched_install_moves_to_the_new_roster_whole(self):
        out = self.update()
        for rel in ("commands/dev.md", "agents/reviewer.md", "agents/qa.md",
                    "skills/fix-test-failures/SKILL.md"):
            self.assertEqual(self.installed(rel), self.kit_file(rel), rel)
        for gone in ("agents/conductor.md", "agents/architect.md", "agents/builder.md",
                     "agents/ops.md", "skills/handoff.md", "skills/fix-test-failures.md"):
            self.assertFalse((self.target / ".claude" / gone).exists(), gone)
        self.assertIn("11 retired", out)
        # and a second run has nothing left to do
        again = self.update()
        self.assertIn("0 new, 0 updated", again)
        self.assertIn("0 retired", again)

    def test_dev_is_not_delivered_without_the_subagents_it_spawns(self):
        """The project edited its reviewer. It keeps that reviewer — and so it
        must keep its old /dev too, and everything that /dev reads."""
        reviewer = self.target / ".claude/agents/reviewer.md"
        reviewer.write_bytes(reviewer.read_bytes().replace(b"Accessibility", b"A11y (n/a here)"))
        old_dev, old_qa = self.installed("commands/dev.md"), self.installed("agents/qa.md")
        out = self.update()
        self.assertEqual(self.installed("commands/dev.md"), old_dev)
        self.assertEqual(self.installed("agents/qa.md"), old_qa, "qa travels with /dev too")
        self.assertIn("adopted together with the rest of /dev or not at all, "
                      "and this project customized .claude/agents/reviewer.md", out)
        for stays in ("agents/conductor.md", "agents/architect.md", "skills/adaptive-ceremony.md",
                      "skills/handoff.md"):
            self.assertTrue((self.target / ".claude" / stays).exists(), stays)
        # commands that depend on no agent still arrive
        self.assertEqual(self.installed("commands/security-audit.md"),
                         self.kit_file("commands/security-audit.md"))

    def test_the_new_subagents_are_not_delivered_beside_a_projects_own_dev(self):
        """The other direction. A project's own /dev reads its conductor, which
        expects the report the OLD reviewer writes; the kit's new reviewer
        beside it would be half of one process and half of another."""
        dev = self.target / ".claude/commands/dev.md"
        dev.write_bytes(b"Our harness process.\n" + dev.read_bytes())
        old_reviewer, old_qa = self.installed("agents/reviewer.md"), self.installed("agents/qa.md")
        out = self.update()
        self.assertEqual(self.installed("agents/reviewer.md"), old_reviewer)
        self.assertEqual(self.installed("agents/qa.md"), old_qa)
        self.assertIn("this project customized .claude/commands/dev.md", out)
        self.assertTrue((self.target / ".claude/agents/conductor.md").exists())

    def test_adopting_the_kit_reviewer_later_releases_the_rest(self):
        reviewer = self.target / ".claude/agents/reviewer.md"
        reviewer.write_bytes(reviewer.read_bytes() + b"\nour note\n")
        self.update()
        self.assertTrue((self.target / ".claude/agents/conductor.md").exists())
        shutil.copy(KIT / "templates/agents/reviewer.md", reviewer)     # the project adopts it
        self.update()
        self.assertEqual(self.installed("commands/dev.md"), self.kit_file("commands/dev.md"))
        self.assertFalse((self.target / ".claude/agents/conductor.md").exists())


if __name__ == "__main__":
    unittest.main()
