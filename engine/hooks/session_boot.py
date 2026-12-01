#!/usr/bin/env python3
"""
SessionStart — emit the always-loaded ecosystem context.

This is the ALWAYS-LOADED guarantee: regardless of the task, every session
starts by surfacing the project's living state so the model never works blind.
Emits hookSpecificOutput.additionalContext containing:
  - project + profile (stack) name
  - first 40 lines of .memory/STATE.md + a stale warning if "Last validated"
    is more than 7 days old
  - open "- [ ]" counts in VERIFY.md and ISSUES.md
  - last 20 lines of the newest .memory/diary/*.md
  - git branch, dirty-file count, unpushed-commit count
  - where this project's Obsidian vault folder is, and the Inbox notes waiting
    in it, when this machine has a vault (~/.claude/vault-dir)
  - the kit.json always_load list, with the instruction to Read each before
    substantive work; a file over always_load_max_kb (default 24) is listed
    with its sections and line numbers, to be read by section

Fail-open: any error prints a short note and exits 0. Never blocks a session.
"""
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from _constants import MEMORY_DIR, PROJECT_ROOT, load_kit


def read_lines(path, n=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        return lines if n is None else lines[:n]
    except OSError:
        return []


def tail_lines(path, n):
    lines = read_lines(path)
    return lines[-n:] if lines else []


# A closed entry in the drifted (non-checkbox) format, e.g. "Status: RESOLVED
# 2026-07-08" or "Status: DONE". Case-SENSITIVE on purpose: these are shouted
# status markers, whereas lowercase prose ("clearance not done") means the
# entry is still open. "PARTIALLY RESOLVED" is likewise still open work.
DRIFT_CLOSED_RE = re.compile(
    r"(?<!PARTIALLY )\b(RESOLVED|DONE|CLOSED|FIXED|WONTFIX|OBSOLETE|DROPPED)\b")
DRIFT_ENTRY_RE = re.compile(r"-\s*(?:\*\*)?\d{4}-\d{2}-\d{2}")


def count_open_entries(path):
    """Count open entries; returns (count, drifted).

    The kit convention is `- [ ]` checkboxes, but repos drift to plain dated
    bullets (`- YYYY-MM-DD — ...`) and a checkbox-only counter then reports a
    misleading 0 at every session start (meritick, 2026-08-01 hygiene). When
    no checkboxes exist, count unresolved dated bullets and flag the drift.

    Drifted entries are counted per ENTRY, not per line: an entry runs from its
    dated bullet to the next one, and a closure marker anywhere inside it
    (often on a continuation line) closes it. The bullet pattern anchors at
    column 0 so the quoted mid-line examples in the kit's .memory templates are
    never counted."""
    lines = read_lines(path)
    boxes = sum(1 for ln in lines if re.match(r"\s*-\s*\[ \]", ln))
    if boxes:
        return boxes, False

    open_count = 0
    total = 0
    entry = None  # text of the entry being accumulated, or None outside one
    for ln in lines:
        if DRIFT_ENTRY_RE.match(ln):
            if entry is not None:
                total += 1
                open_count += 0 if DRIFT_CLOSED_RE.search(entry) else 1
            entry = ln
        elif entry is not None:
            if ln.strip() and not ln.startswith((" ", "\t")):
                # Back to column-0 prose: the entry block has ended.
                total += 1
                open_count += 0 if DRIFT_CLOSED_RE.search(entry) else 1
                entry = None
            else:
                entry += ln
    if entry is not None:
        total += 1
        open_count += 0 if DRIFT_CLOSED_RE.search(entry) else 1
    return open_count, total > 0


def stale_warning(state_lines):
    """If STATE.md carries a 'Last validated: YYYY-MM-DD' line older than 7
    days, return a warning string; else ''."""
    for ln in state_lines:
        m = re.search(r"Last validated:\s*(\d{4}-\d{2}-\d{2})", ln)
        if m:
            try:
                dt = datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
                age = (datetime.now(timezone.utc) - dt).days
                if age > 7:
                    return f"⚠️  STATE.md was last validated {age} days ago — run /state to revalidate."
            except ValueError:
                pass
            break
    return ""


def git(args):
    try:
        out = subprocess.run(
            ["git", "-C", PROJECT_ROOT] + args,
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def git_summary():
    # symbolic-ref fallback covers an unborn HEAD (fresh repo, no commits yet).
    branch = (
        git(["rev-parse", "--abbrev-ref", "HEAD"])
        or git(["symbolic-ref", "--short", "HEAD"])
        or "(unknown)"
    )
    dirty = len([ln for ln in git(["status", "--porcelain"]).splitlines() if ln.strip()])
    unpushed = ""
    upstream = git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
    if upstream:
        ahead = git(["rev-list", "--count", "@{u}..HEAD"])
        unpushed = ahead or "0"
    else:
        unpushed = "no upstream"
    return branch, dirty, unpushed


def newest_diary(branch=""):
    """The diary entry most worth re-reading at session start.

    Under branch-scoped diaries the file that matters is THIS branch's — a
    resumed MR session needs its own history, not whatever entry happens to
    sort last. Falls back to the most recently MODIFIED entry (not the
    last-sorted: branch-named files interleave with dated ones, so filename
    order stops tracking recency once both exist)."""
    diary_dir = os.path.join(MEMORY_DIR, "diary")
    if branch:
        slug = re.sub(r"[^A-Za-z0-9._-]+", "-", branch.strip()).strip("-.")[:80]
        mine = sorted(glob.glob(os.path.join(diary_dir, f"*-{slug}.md")))
        if mine:
            return mine[-1]
    files = glob.glob(os.path.join(diary_dir, "*.md"))
    if not files:
        return None
    return max(files, key=lambda p: (os.path.getmtime(p), p))


VAULT_FILE = os.path.expanduser("~/.claude/vault-dir")


def vault_section():
    """The project's vault folder and its waiting Inbox notes, or [] when this
    machine has no vault or the project has no folder in it yet."""
    try:
        with open(VAULT_FILE, encoding="utf-8") as f:
            vault = os.path.expanduser(f.read().strip())
    except OSError:
        return []
    folder = os.path.join(vault, "Projects", os.path.basename(PROJECT_ROOT))
    if not vault or not os.path.isdir(folder):
        return []
    inbox = os.path.join(folder, "Inbox")
    try:
        notes = sorted(n for n in os.listdir(inbox)
                       if n.endswith(".md") and os.path.isfile(os.path.join(inbox, n)))
    except OSError:
        notes = []
    lines = [f"## Obsidian vault: {folder}",
             "Repo/ is a read-only copy of main (vault-sync); change the repo, never Repo/. "
             "Claude memory/ is the auto-memory directory."]
    if notes:
        lines.append(f"Inbox: {len(notes)} note(s) from the owner or Gunjan. Tell the user "
                     "they are waiting; act on one only when asked, then move it to Inbox/Done/:")
        lines.extend(f"  - {n}" for n in notes[:10])
        if len(notes) > 10:
            lines.append(f"  - ... and {len(notes) - 10} more")
    else:
        lines.append("Inbox: empty.")
    return lines + [""]


def build_context():
    kit = load_kit()
    parts = []
    parts.append(f"# Ecosystem context — {kit['project']} ({kit['stack']})")
    parts.append("")

    # STATE.md
    state_path = os.path.join(MEMORY_DIR, "STATE.md")
    state_lines = read_lines(state_path, 40)
    if state_lines:
        parts.append("## Current state (.memory/STATE.md, first 40 lines)")
        warn = stale_warning(read_lines(state_path))
        if warn:
            parts.append(warn)
        parts.append("".join(state_lines).rstrip())
        parts.append("")

    # Open work
    def open_work_label(path):
        n, drifted = count_open_entries(path)
        if drifted:
            return f"{n} open ⚠ non-checkbox entries — kit format is \"- [ ]\""
        return f"{n} unchecked"
    verify_label = open_work_label(os.path.join(MEMORY_DIR, "VERIFY.md"))
    issues_label = open_work_label(os.path.join(MEMORY_DIR, "ISSUES.md"))
    parts.append(f"## Open work: VERIFY {verify_label} · ISSUES {issues_label}")
    parts.append("")

    # Git (read before the diary: branch selects which diary is the relevant one)
    branch, dirty, unpushed = git_summary()

    # Diary tail — this branch's entry when there is one
    diary = newest_diary(branch)
    if diary:
        mine = bool(branch) and os.path.basename(diary).endswith(
            re.sub(r"[^A-Za-z0-9._-]+", "-", branch.strip()).strip("-.")[:80] + ".md")
        label = "this branch's diary" if mine else "latest diary (other branch/date)"
        parts.append(f"## {label} ({os.path.basename(diary)}, last 20 lines)")
        parts.append("".join(tail_lines(diary, 20)).rstrip())
        parts.append("")

    parts.append(f"## Git: branch `{branch}` · {dirty} dirty file(s) · {unpushed} unpushed commit(s)")
    parts.append("")

    try:
        parts.extend(vault_section())
    except Exception:
        pass  # a vault problem must never cost the rest of the boot context

    # Always-load
    always = kit.get("always_load", [])
    if always:
        parts.append("## Always load before substantive work")
        parts.append("Read each of these now (they are the durable knowledge for this repo):")
        try:
            parts.extend(always_load_lines(always, kit.get("always_load_max_kb", 24)))
        except Exception:
            parts.extend(f"  - {p}" for p in always)
        parts.append("")

    return "\n".join(parts).rstrip() + "\n"


MAX_SECTIONS_LISTED = 30


def always_load_lines(paths, max_kb):
    """One list entry per always-load path; a file over `max_kb` is listed with
    its `## ` sections and line numbers instead of a bare "read it".

    The instruction to read a file whole is only fair while the file is small.
    Past the threshold the session is pointed at sections, so it reads the ones
    its task touches (Read with offset/limit). `max_kb` of 0 turns this off."""
    lines = []
    for p in paths:
        full = p if os.path.isabs(p) else os.path.join(PROJECT_ROOT, p)
        try:
            size = os.path.getsize(full)
        except OSError:
            size = 0
        if not max_kb or size <= max_kb * 1024:
            lines.append(f"  - {p}")
            continue
        sections = []
        fenced = commented = False
        for number, ln in enumerate(read_lines(full), 1):
            # Example headings inside a code fence or an HTML comment (the
            # roster templates end in one) are not sections.
            if commented:
                commented = "-->" not in ln
            elif ln.lstrip().startswith(("```", "~~~")):
                fenced = not fenced
            elif fenced:
                continue
            elif "<!--" in ln and "-->" not in ln[ln.index("<!--"):]:
                commented = True
            elif ln.startswith("## "):
                sections.append((number, ln[3:].strip()))
        if not sections:
            lines.append(f"  - {p} ({size // 1024} KB, no sections: search it for "
                         "your task's terms rather than reading it whole)")
            continue
        lines.append(f"  - {p} ({size // 1024} KB: read the sections your task "
                     "touches, by line offset, not the whole file)")
        for number, title in sections[:MAX_SECTIONS_LISTED]:
            lines.append(f"      L{number}: {title[:90]}")
        if len(sections) > MAX_SECTIONS_LISTED:
            lines.append(f"      ... and {len(sections) - MAX_SECTIONS_LISTED} more sections")
    return lines


def main():
    # Drain the SessionStart payload (session_id/source) — every hook reads
    # stdin so `echo '<payload>' | python3 session_boot.py` works standalone.
    try:
        if not sys.stdin.isatty():
            sys.stdin.read()
    except Exception:
        pass

    context = build_context()
    output = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": context,
        }
    }
    print(json.dumps(output))
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        print(f"[ecosystem-kit] session_boot: {e}", file=sys.stderr)
        sys.exit(0)
