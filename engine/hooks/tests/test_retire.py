#!/usr/bin/env python3
"""installer/retire.py: a file the kit no longer ships leaves an installed repo
only while it is unmodified there and nothing the project keeps refers to it.

This step deletes files in other people's repositories, so most of these tests
are about what it must NOT remove.
"""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RETIRE = Path(__file__).resolve().parents[3] / "installer" / "retire.py"
spec = importlib.util.spec_from_file_location("retire", RETIRE)
retire = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retire)

OLD = {
    "templates/commands/dev.md": "Read `.claude/agents/conductor.md` and follow it.\n",
    "templates/commands/state.md": "Revalidate STATE.\n",
    "templates/agents/conductor.md": "Spawn `architect`, then `reviewer`. See `.claude/skills/handoff.md`.\n",
    "templates/agents/architect.md": "Design. Use `planning.md`.\n",
    "templates/agents/ops.md": "Commit and branch.\n",
    "templates/agents/reviewer.md": "Review the change.\n",
    "templates/skills/handoff.md": "How to hand off.\n",
    "templates/skills/planning.md": "How to plan.\n",
    "templates/skills/fix-test-failures.md": "Triage failures.\n",
    "templates/skills/relay/SKILL.md": "---\nname: relay\n---\nSee refs.\n",
    "templates/skills/relay/refs/deep/notes.md": "Supporting notes.\n",
}
NEW = {
    "templates/commands/dev.md": "Lead the change. Spawn the `reviewer` subagent.\n",
    "templates/commands/state.md": "Revalidate STATE.\n",
    "templates/agents/reviewer.md": "---\nname: reviewer\n---\nReview. Many failures: use `fix-test-failures`.\n",
    "templates/skills/fix-test-failures/SKILL.md": "---\nname: fix-test-failures\n---\nTriage.\n",
}
RETIRED = (".claude/agents/conductor.md", ".claude/agents/architect.md", ".claude/agents/ops.md",
           ".claude/skills/handoff.md", ".claude/skills/planning.md",
           ".claude/skills/fix-test-failures.md", ".claude/skills/relay/SKILL.md",
           ".claude/skills/relay/refs/deep/notes.md")
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@x",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@x",
           GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True, env=ENV).stdout.strip()


class RetireTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kit-retire-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.kit = self.tmp / "kit"
        self.target = self.tmp / "target"
        self.kit.mkdir()
        self.target.mkdir()
        git(self.kit, "init", "-q", "-b", "main")
        git(self.target, "init", "-q", "-b", "main")
        self._write_tree(self.kit, OLD)
        git(self.kit, "add", ".")
        git(self.kit, "commit", "-q", "-m", "old roster")
        self.install_old()
        self.put("CLAUDE.md", "# Project\nUse `/dev`. Destructive ops need approval.\n")
        # the kit moves on
        shutil.rmtree(self.kit / "templates")
        self._write_tree(self.kit, NEW)
        git(self.kit, "add", "-A", ".")
        git(self.kit, "commit", "-q", "-m", "new roster")

    def _write_tree(self, root, files):
        for path, text in files.items():
            full = root / path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text(text)

    def install_old(self):
        """The target as installed from the old kit."""
        for path, text in OLD.items():
            self.put(path.replace("templates/", ".claude/", 1), text)

    def put(self, rel, text):
        full = self.target / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(text)

    def refresh(self, *customized):
        """What update.sh does before retiring: bring in the new kit files,
        except those the project customized. Then track everything, as a real
        repo would."""
        for path, text in NEW.items():
            rel = path.replace("templates/", ".claude/", 1)
            if rel not in customized:
                self.put(rel, text)
        git(self.target, "add", "-A", ".")

    def run_retire(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(retire.main(["retire.py", str(self.kit), str(self.target)]), 0)
        return out.getvalue()

    def exists(self, rel):
        return (self.target / rel).exists()

    def assert_kept(self, *paths):
        for rel in paths:
            self.assertTrue(self.exists(rel), f"{rel} was removed")

    def assert_gone(self, *paths):
        for rel in paths:
            self.assertFalse(self.exists(rel), f"{rel} is still there")

    # -- what goes ------------------------------------------------------------

    def test_an_untouched_install_loses_everything_the_kit_dropped(self):
        self.refresh()
        out = self.run_retire()
        self.assert_gone(*RETIRED)
        self.assert_kept(".claude/commands/dev.md", ".claude/commands/state.md",
                         ".claude/agents/reviewer.md", ".claude/skills/fix-test-failures/SKILL.md")
        self.assertIn(f"@counts retired={len(RETIRED)} kept=0", out)

    def test_a_retired_skill_directory_leaves_no_empty_directories(self):
        self.refresh()
        self.run_retire()
        self.assertFalse(self.exists(".claude/skills/relay"))
        self.assertTrue(self.exists(".claude/skills"))

    def test_a_skill_directory_holding_a_project_file_is_kept_as_a_directory(self):
        self.put(".claude/skills/relay/ours.md", "Project notes.\n")
        self.refresh()
        self.run_retire()
        self.assert_kept(".claude/skills/relay/ours.md")
        self.assert_gone(".claude/skills/relay/SKILL.md")

    def test_a_file_kept_today_goes_once_nothing_refers_to_it(self):
        """No baseline commit is involved: update.sh restamps the kit version
        on every run, and a file kept for being referenced must not become
        permanent because of that."""
        self.put(".claude/commands/ours.md", "Design work: read `.claude/agents/architect.md`.\n")
        self.refresh()
        self.run_retire()
        self.assert_kept(".claude/agents/architect.md")
        (self.target / ".claude/commands/ours.md").unlink()
        git(self.target, "add", "-A", ".")
        self.run_retire()
        self.assert_gone(".claude/agents/architect.md", ".claude/skills/planning.md")

    def test_a_second_run_finds_nothing(self):
        self.refresh()
        self.run_retire()
        self.assertIn("nothing to retire", self.run_retire())

    # -- what stays: the project's own work -------------------------------------

    def test_a_customized_file_is_kept(self):
        self.put(".claude/skills/planning.md", "How WE plan here.\n")
        self.refresh()
        out = self.run_retire()
        self.assert_kept(".claude/skills/planning.md")
        self.assertIn("customized in this project", out)
        self.assert_gone(".claude/skills/handoff.md")

    def test_a_project_file_the_kit_never_shipped_is_never_touched(self):
        self.put(".claude/agents/billing-reviewer.md", "Ours.\n")
        self.put(".claude/skills/release/SKILL.md", "Ours.\n")
        self.refresh()
        self.run_retire()
        self.assert_kept(".claude/agents/billing-reviewer.md", ".claude/skills/release/SKILL.md")

    def test_a_symlinked_file_is_neither_followed_nor_removed(self):
        shared = self.tmp / "shared-architect.md"
        shared.write_text(OLD["templates/agents/architect.md"])
        (self.target / ".claude/agents/architect.md").unlink()
        (self.target / ".claude/agents/architect.md").symlink_to(shared)
        self.refresh()
        self.run_retire()
        self.assertTrue(shared.exists())
        self.assertTrue((self.target / ".claude/agents/architect.md").is_symlink())

    # -- what stays: still referred to ---------------------------------------------

    def test_a_projects_own_dev_keeps_the_whole_old_process_alive(self):
        """The project edited /dev, so update.sh left it; it still reads the
        conductor, which names the architect and the handoff skill, and the
        architect names the planning skill. All of it has to stay."""
        self.put(".claude/commands/dev.md",
                 "Our process. Read `.claude/agents/conductor.md` and follow it.\n")
        self.refresh(".claude/commands/dev.md")
        out = self.run_retire()
        self.assert_kept(".claude/agents/conductor.md", ".claude/agents/architect.md",
                         ".claude/skills/handoff.md", ".claude/skills/planning.md")
        self.assertIn("still referenced by .claude/commands/dev.md", out)
        self.assertIn("still referenced by .claude/agents/conductor.md", out)
        self.assert_gone(".claude/skills/fix-test-failures.md", ".claude/agents/ops.md")

    def test_every_way_a_roster_file_names_an_agent_keeps_it(self):
        for wording in ("Hand the design to the architect agent.",
                        "Read .claude/agents/architect for the method.",
                        'Agent(subagent_type: "architect")',
                        "| architect | designs |",
                        "Ask **architect** first.",
                        "@architect reviews the plan.",
                        "The Architect goes first.",
                        "Load everything in `.claude/agents/*.md`."):
            with self.subTest(wording):
                self.put(".claude/commands/feature.md", wording + "\n")
                self.refresh()
                self.run_retire()
                self.assert_kept(".claude/agents/architect.md")

    def test_a_skill_is_kept_by_its_name_or_its_path(self):
        for wording, skill in (("Follow the `handoff` skill.", ".claude/skills/handoff.md"),
                               ("See .claude/skills/handoff for the format.", ".claude/skills/handoff.md"),
                               ("Use the relay skill (/relay) when it breaks.", ".claude/skills/relay/SKILL.md"),
                               ("Read every file in `.claude/skills/*.md`.", ".claude/skills/planning.md")):
            with self.subTest(wording):
                self.install_old()            # each wording starts from a full install
                self.put(".claude/commands/feature.md", wording + "\n")
                self.refresh()
                self.run_retire()
                self.assert_kept(skill)
                if "relay" in skill:          # a skill directory stays whole
                    self.assert_kept(".claude/skills/relay/refs/deep/notes.md")

    def test_a_reference_from_outside_the_roster_keeps_a_file(self):
        for referrer in (".memory/references/protocol.md", "docs/process.md",
                         ".claude/hooks/our_guard.py", ".claude/kit.json", "app/CLAUDE.md",
                         "AGENTS.md", ".claude/README.md", ".github/workflows/ci.yml"):
            with self.subTest(referrer):
                self.put(referrer, "see .claude/agents/architect.md and .claude/skills/handoff.md\n")
                self.refresh()
                self.run_retire()
                self.assert_kept(".claude/agents/architect.md", ".claude/skills/handoff.md")
                (self.target / referrer).unlink()

    def test_a_knowledge_doc_naming_an_agent_keeps_it(self):
        self.put(".memory/references/protocol.md", "Each `architect` report ends with a summary.\n")
        self.refresh()
        self.run_retire()
        self.assert_kept(".claude/agents/architect.md")

    def test_an_ordinary_word_in_project_docs_does_not_pin_an_agent(self):
        """CLAUDE.md says "Destructive ops need approval". That is the word,
        not the agent, and a rule that could never retire `ops.md` anywhere
        would be no rule."""
        self.put("docs/runbook.md", "The ops team planning the handoff reads this.\n")
        self.refresh()
        self.run_retire()
        self.assert_gone(".claude/agents/ops.md", ".claude/skills/planning.md",
                         ".claude/skills/handoff.md")

    def test_the_history_ledgers_do_not_pin_what_they_record(self):
        self.put(".memory/CHANGELOG.md", "- added `.claude/agents/architect.md`\n")
        self.put(".memory/diary/2026-01-01.md", "Rewrote the `architect` agent today.\n")
        self.put(".memory/STATE.md", "Agents: architect, ops.\n")
        self.refresh()
        self.run_retire()
        self.assert_gone(".claude/agents/architect.md")

    def test_a_flat_skill_is_not_kept_by_the_skill_directory_that_replaced_it(self):
        """The kit's own new reviewer says "use `fix-test-failures`". That
        names the new skill directory, not the old flat file of the same name."""
        self.refresh()
        self.run_retire()
        self.assert_gone(".claude/skills/fix-test-failures.md")
        self.assert_kept(".claude/skills/fix-test-failures/SKILL.md")

    # -- the kit checkout's own state --------------------------------------------

    def test_an_uncommitted_deletion_in_the_kit_reaches_no_target(self):
        self.refresh()
        (self.kit / "templates/commands/state.md").unlink()
        out = self.run_retire()
        self.assert_kept(".claude/commands/state.md", *RETIRED)
        self.assertIn("uncommitted template changes", out)
        self.assertIn("retired=0", out)

    def test_a_kit_without_history_retires_nothing(self):
        self.refresh()
        empty = self.tmp / "empty-kit"
        empty.mkdir()
        git(empty, "init", "-q", "-b", "main")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            retire.main(["retire.py", str(empty), str(self.target)])
        self.assert_kept(*RETIRED)

    def test_a_file_that_cannot_be_removed_is_reported_not_counted(self):
        self.refresh()
        locked = self.target / ".claude/agents"
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        if os.access(locked, os.W_OK):
            self.skipTest("running as a user that ignores directory permissions")
        out = self.run_retire()
        self.assertIn("could not be removed", out)
        self.assertIn("retired=5", out)          # the five skill files; no agent


if __name__ == "__main__":
    unittest.main()
