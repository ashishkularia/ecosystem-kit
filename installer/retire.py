#!/usr/bin/env python3
"""retire.py KIT_ROOT TARGET_DIR — remove command, agent and skill files the
kit used to ship and no longer does.

update.sh could add and refresh files but never take one away, so a template
the kit dropped stayed in every installed repo for good. That did not matter
while the roster only grew. On 2026-12-02 the kit retired four agents and six
skills at once (their work moved into `/dev` and two real subagents), and
leaving them behind would have kept two generations of the process side by
side in every repo.

A file is removed only when ALL of these hold:

  1. The kit shipped a file at that path at some point in its history and
     does not ship one now. "Now" is the kit's HEAD commit, never its working
     tree, and nothing is retired while the kit checkout has uncommitted
     template changes: an accidental local deletion must not reach a target.
  2. The target's copy is byte-identical to SOME version the kit shipped. A
     file the project edited is the project's, and stays. (Any version, not
     one baseline commit: a baseline is restamped on every update, and a file
     kept today for being referenced must still be removable next month, once
     the project has dropped what referred to it.)
  3. Nothing the project keeps still refers to it.

Rule 3 is what makes this safe in a repo that customized part of the old
process. A project's own `/dev` may still say "read `.claude/agents/conductor.md`",
and that conductor names the other agents and the skills. So the check follows
the references: a candidate that any surviving file mentions is kept and
becomes a referrer itself, and so on until nothing changes.

How hard a file is searched depends on what it is, because agents are named
in prose by words like "ops" and "builder" that also occur everywhere else:

  roster files   .claude/commands, agents, skills, rules and README: the bare
                 name, as a word, in any case. This is where one roster file
                 names another without a path.
  project docs   every CLAUDE.md and AGENTS.md, and the .memory/ knowledge
                 docs: the name marked as a name (backticks, bold, @name,
                 "the X agent", "X skill", subagent_type).
  everything     every other tracked text file — docs/, hooks, kit.json,
                 workflows: a path (`agents/architect`, `skills/handoff.md`)
                 or a glob over the directory.

The history ledgers (CHANGELOG, DECISIONS, ISSUES, STATE, diary, archive,
auto-memory) are not referrers: they record that a file existed, they do not
depend on it.

Every ambiguous case keeps the file, and a symlink is never followed or
removed. Prints one line per file, then `@counts retired=N kept=M` for
update.sh. Stdlib only.
"""
import os
import re
import subprocess
import sys

KINDS = ("commands", "agents", "skills")
TEMPLATE_DIRS = [f"templates/{kind}" for kind in KINDS]
MAX_REFERRER_BYTES = 1024 * 1024
LEDGERS = re.compile(
    r"^\.memory/(?:(?:CHANGELOG|DOCS-CHANGELOG|DECISIONS|ISSUES|IDEAS|VERIFY|STATE)\.md$"
    r"|(?:diary|archive|auto|cache)/)")
ROSTER = re.compile(r"^\.claude/(?:(?:commands|agents|skills|rules)/|README\.md$)")
PROJECT_DOC = re.compile(r"(?:^|/)(?:CLAUDE|AGENTS)\.md$|^\.memory/")


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True)


def lines(result):
    return [p for p in result.stdout.decode("utf-8", "replace").splitlines() if p]


def kit_history(kit_root):
    """{kit path: {blob sha of every version ever committed there}}, for every
    file that has ever existed under the three template directories in the
    history of HEAD. None when the kit has no usable history."""
    log = git(kit_root, "log", "--format=", "--raw", "--no-abbrev", "--no-renames",
              "HEAD", "--", *TEMPLATE_DIRS)
    if log.returncode != 0:
        return None
    versions = {}
    for line in lines(log):
        m = re.match(r"^:\d+ \d+ ([0-9a-f]+) ([0-9a-f]+) \w\t(.+)$", line)
        if m:
            blobs = versions.setdefault(m.group(3), set())
            blobs.update(sha for sha in m.group(1, 2) if set(sha) != {"0"})
    return versions


def blob_of(kit_root, path):
    out = git(kit_root, "hash-object", "--no-filters", "--", path)
    return out.stdout.decode().strip() if out.returncode == 0 else ""


def read_text(path):
    """A referrer's text, or "" for anything that is not readable text."""
    try:
        if os.path.islink(path) or os.path.getsize(path) > MAX_REFERRER_BYTES:
            return ""
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return ""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    if b"\x00" in raw:
        return ""
    return raw.decode("utf-8", "replace")


def referrer_paths(target):
    """Every file that may refer to a roster file: all tracked files, plus
    everything under .claude/ and any root CLAUDE.md/AGENTS.md even when
    untracked (a fresh install is not committed yet)."""
    found = set()
    tracked = git(target, "ls-files", "-z")
    if tracked.returncode == 0:
        found.update(p for p in tracked.stdout.decode("utf-8", "replace").split("\0") if p)
    for root, dirs, files in os.walk(os.path.join(target, ".claude")):
        dirs[:] = [d for d in dirs if d not in ("scratch", "__pycache__")]
        found.update(os.path.relpath(os.path.join(root, name), target) for name in files)
    for name in ("CLAUDE.md", "AGENTS.md"):
        if os.path.isfile(os.path.join(target, name)):
            found.add(name)
    return {p for p in found
            if not LEDGERS.match(p) and not p.startswith(".claude/scratch/")
            and p != ".claude/kit-version"}


def mentions(text, kind, rel, where, replaced):
    """Does `text`, from a file of class `where` ("roster", "doc" or "any"),
    refer to the kit file `<kind>/<rel>`? Deliberately loose: a false match
    only keeps a file.

    `replaced` marks a flat `skills/<name>.md` whose name the kit now ships as
    a skill directory. The two share a name, so for that file only its own
    path or file name counts; the bare name means the new skill."""
    # A skill directory is one thing: every file in it is known by the
    # directory's name, so its supporting files stay or go with SKILL.md.
    if kind == "skills" and "/" in rel:
        stem = rel.split("/", 1)[0]
    else:
        stem = re.sub(r"\.md$", "", rel)
    name = re.escape(os.path.basename(stem))
    if replaced:
        return (f"{kind}/{rel}" in text
                or re.search(rf"(?<![\w/-]){name}\.md(?![\w-])", text) is not None)
    if f"{kind}/{stem}" in text or re.search(rf"\.claude/{kind}/\*", text):
        return True
    if where == "any":
        return False
    marked = (rf"`{name}(?:\.md)?`|\*\*{name}\*\*|@{name}\b|(?<![\w/-]){name}\.md(?![\w-])"
              rf"|subagent_type\W+{name}\b|\b{name}\s+(?:sub)?agent\b|\b{name}\s+skill\b")
    if kind == "commands":
        marked += rf"|(?<![\w/])/{name}\b"
    if re.search(marked, text, re.IGNORECASE):
        return True
    return where == "roster" and re.search(rf"(?<![\w/-]){name}(?![\w-])", text, re.IGNORECASE) is not None


def classify(rel):
    if ROSTER.match(rel):
        return "roster"
    return "doc" if PROJECT_DOC.search(rel) else "any"


def plan(kit_root, target):
    """Returns (remove, kept, note): target-relative paths to remove, (path,
    reason) pairs kept, and a note when nothing could be decided."""
    if lines(git(kit_root, "status", "--porcelain", "--", *TEMPLATE_DIRS)):
        return [], [], "the kit checkout has uncommitted template changes — nothing is retired from it"
    versions = kit_history(kit_root)
    if not versions:
        return [], [], "the kit has no template history to compare against — nothing is retired"
    now = set(lines(git(kit_root, "ls-tree", "-r", "--name-only", "HEAD", "--", *TEMPLATE_DIRS)))

    candidates = {}        # target-relative path -> (kind, rel, replaced)
    kept = []
    for kit_path in sorted(set(versions) - now):
        kind, rel = kit_path.split("/", 2)[1:]
        target_rel = f".claude/{kind}/{rel}"
        full = os.path.join(target, target_rel)
        if os.path.islink(full) or not os.path.isfile(full):
            continue
        inside = os.path.realpath(full).startswith(os.path.realpath(target) + os.sep)
        if not inside:
            kept.append((target_rel, "retired by the kit, but reached through a symlink out of this repo"))
        elif blob_of(kit_root, full) in versions[kit_path]:
            flat_skill = kind == "skills" and "/" not in rel
            replaced = flat_skill and f"templates/skills/{rel[:-3]}/SKILL.md" in now
            candidates[target_rel] = (kind, rel, replaced)
        else:
            kept.append((target_rel, "retired by the kit, but customized in this project"))

    referrers = {rel: (classify(rel), read_text(os.path.join(target, rel)))
                 for rel in referrer_paths(target) if rel not in candidates}
    changed = True
    while changed:
        changed = False
        for target_rel, (kind, rel, replaced) in sorted(candidates.items()):
            by = next((r for r, (where, text) in sorted(referrers.items())
                       if text and mentions(text, kind, rel, where, replaced)), None)
            if by:
                kept.append((target_rel, f"retired by the kit, but still referenced by {by}"))
                referrers[target_rel] = (classify(target_rel),
                                         read_text(os.path.join(target, target_rel)))
                del candidates[target_rel]
                changed = True
    return sorted(candidates), sorted(kept), ""


def remove(target, rel):
    full = os.path.join(target, rel)
    os.remove(full)
    # Empty directories a retired skill leaves behind go too, up to (never
    # including) skills/ itself. commands/ and agents/ are flat and stay.
    stop = os.path.join(target, ".claude", "skills")
    parent = os.path.dirname(full)
    while parent.startswith(stop + os.sep) and not os.listdir(parent):
        os.rmdir(parent)
        parent = os.path.dirname(parent)


def main(argv):
    if len(argv) != 3:
        print("usage: retire.py KIT_ROOT TARGET_DIR", file=sys.stderr)
        return 2
    kit_root, target = argv[1:]
    to_remove, kept, note = plan(kit_root, target)
    if note:
        print(f"  NOTE     {note}")
    retired = 0
    for rel in to_remove:
        try:
            remove(target, rel)
        except OSError as e:
            kept.append((rel, f"could not be removed: {e.strerror}"))
            continue
        retired += 1
        print(f"  RETIRED  {rel} (no longer shipped by the kit)")
    for rel, reason in sorted(kept):
        print(f"  KEPT     {rel} ({reason})")
    if not retired and not kept and not note:
        print("  OK       nothing to retire")
    print(f"@counts retired={retired} kept={len(kept)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
