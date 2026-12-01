#!/usr/bin/env python3
"""The command, agent and skill templates are in the shape Claude Code loads,
and point only at files the kit ships.

Two defects this pins, both found on 2026-12-02:
  - the six agent templates had no `name`/`description` frontmatter, so Claude
    Code never registered them as subagents; and the seven skills were flat
    `skills/<name>.md` files, which it does not discover as skills at all;
  - `/security-audit` and `/migration-review` told the model to read reference
    files and an agent that the kit had never shipped.
"""
import re
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[3]
TEMPLATES = KIT / "templates"
MAX_DESCRIPTION = 1536     # Claude Code's cap on a listing entry


def frontmatter(path):
    """The YAML frontmatter as {key: raw value}, or None when the file does not
    open with a `---` block on line 1 (Claude Code then ignores its metadata)."""
    text = path.read_text()
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z-]+):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip('"')
    return fields


class TemplateShapeTest(unittest.TestCase):
    def test_every_agent_is_a_registrable_subagent(self):
        agents = sorted((TEMPLATES / "agents").glob("*.md"))
        self.assertTrue(agents)
        for path in agents:
            with self.subTest(path.name):
                fields = frontmatter(path)
                self.assertIsNotNone(fields, "no frontmatter: Claude Code treats the file as documentation")
                self.assertEqual(fields.get("name"), path.stem)
                self.assertTrue(fields.get("description"))
                self.assertLessEqual(len(fields["description"]), MAX_DESCRIPTION)

    def test_every_command_says_what_it_is_for(self):
        for path in sorted((TEMPLATES / "commands").glob("*.md")):
            with self.subTest(path.name):
                fields = frontmatter(path)
                self.assertIsNotNone(fields, "no frontmatter: the listing shows the first body line instead")
                self.assertTrue(fields.get("description"))
                self.assertLessEqual(len(fields["description"]), MAX_DESCRIPTION)

    def test_every_skill_is_a_directory_with_skill_md(self):
        skills = TEMPLATES / "skills"
        self.assertEqual(sorted(p.name for p in skills.glob("*.md")), [],
                         "a flat skills/<name>.md is not discovered as a skill")
        directories = sorted(p for p in skills.iterdir() if p.is_dir())
        self.assertTrue(directories)
        for directory in directories:
            with self.subTest(directory.name):
                fields = frontmatter(directory / "SKILL.md")
                self.assertIsNotNone(fields)
                self.assertEqual(fields.get("name"), directory.name)
                self.assertTrue(fields.get("description"))


class TemplateReferenceTest(unittest.TestCase):
    """A template may name a `.claude/` or `.memory/references/` file only if
    an install would put it there."""

    def shipped(self):
        paths = set()
        for kind in ("commands", "agents"):
            paths.update(f".claude/{kind}/{p.name}" for p in (TEMPLATES / kind).glob("*.md"))
        for p in (TEMPLATES / "skills").rglob("*"):
            if p.is_file():
                paths.add(f".claude/skills/{p.relative_to(TEMPLATES / 'skills')}")
        for p in (TEMPLATES / "memory" / "references").glob("*.md"):
            paths.add(f".memory/references/{p.name}")
        return paths

    def test_no_template_points_at_a_file_the_kit_does_not_ship(self):
        shipped = self.shipped()
        pattern = re.compile(r"(\.claude/(?:commands|agents|skills)/[\w./-]+\.md|\.memory/references/[\w.-]+\.md)")
        sources = [p for kind in ("commands", "agents", "skills")
                   for p in (TEMPLATES / kind).rglob("*.md")]
        sources += list((TEMPLATES / "memory" / "references").glob("*.md"))
        sources.append(TEMPLATES / "CLAUDE.md.template")
        for path in sources:
            for ref in pattern.findall(path.read_text()):
                with self.subTest(f"{path.relative_to(KIT)} -> {ref}"):
                    self.assertIn(ref, shipped)

    def test_dev_names_only_subagents_that_exist(self):
        dev = (TEMPLATES / "commands" / "dev.md").read_text()
        agents = {p.stem for p in (TEMPLATES / "agents").glob("*.md")}
        for name in re.findall(r"[Ss]pawn (?:the )?`([a-z-]+)`", dev):
            self.assertIn(name, agents)
        self.assertTrue(agents <= set(re.findall(r"`([a-z-]+)`", dev)),
                        "an agent /dev never mentions is an agent nothing uses")


if __name__ == "__main__":
    unittest.main()
