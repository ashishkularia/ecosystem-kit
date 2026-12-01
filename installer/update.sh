#!/usr/bin/env bash
# update.sh — refresh kit-owned machinery in an already-installed target repo.
#
# Usage: installer/update.sh TARGET_DIR
#
# Refreshes ONLY:
#   * engine        <kit>/engine/hooks/*.py   -> <target>/.claude/hooks/   (tests/ never installed)
#   * scripts       <kit>/scripts/health-check.sh -> <target>/.claude/scripts/
#   * skills        <kit>/templates/skills/<name>/** -> <target>/.claude/skills/<name>/
#   * commands      <kit>/templates/commands/*.md -> <target>/.claude/commands/  (UNCUSTOMIZED ONLY)
#   * agents        <kit>/templates/agents/*.md   -> <target>/.claude/agents/    (UNCUSTOMIZED ONLY)
#   * retired       commands/agents/skills the kit no longer ships are REMOVED, but only
#                   while unmodified and unreferenced (installer/retire.py has the rules)
#   * CLAUDE.md     kit-managed BLOCKS only (see "CLAUDE.md kit blocks" below)
#   * kit-version   restamped
#
# NEVER touches: .memory/ (knowledge), .claude/kit.json (project-owned profile),
# settings.json, settings.local.json, .gitignore, and CLAUDE.md outside its
# kit-managed blocks — nor any command or agent a project has edited.
#
# The commands/agents gap (2026-08-27)
# ------------------------------------
# These used to be "untouched by design", on the reasoning that projects
# customize them. The cost was that a kit command could never be IMPROVED:
# templates/commands/pr-babysit.md gained in-thread replies on 2026-08-13 and
# reached none of the five installed repos, because update.sh skipped commands
# and install.sh is skip-if-exists. `install.sh --force` would have delivered it
# by clobbering every project customization — too blunt to use.
#
# The fix distinguishes "stale" from "customized" by asking the kit's own
# history: update.sh runs inside the kit repo, so it can tell whether a target
# file is byte-identical to ANY version the kit has ever committed at that path.
#
#   target == current kit template        -> nothing to do
#   target == some earlier kit version    -> untouched by the project; refresh
#   target matches no kit version         -> project customized it; LEAVE IT, report
#   kit history unavailable (shallow)     -> matches nothing; LEAVE IT, report
#
# Any version, not one baseline commit (2026-12-02). The first design compared
# against the single commit in .claude/kit-version, and that stamp advances on
# every update. So a file skipped once — for any reason — was one version
# behind the baseline from then on, matched neither it nor the current
# template, and was reported as "customized" for good, though no one had ever
# edited it.
#
# Conservative by construction: every ambiguous case leaves the project's file
# alone. A project that WANTS the kit version back runs install.sh --force.
#
# CLAUDE.md kit blocks (2026-10-20)
# ---------------------------------
# A policy added to templates/CLAUDE.md.template used to reach only NEW installs:
# CLAUDE.md is project-owned and was never rewritten, so five repos received the
# .claude/scratch/ directory but not the rule that tells Claude to use it. The
# owner approved ONE exception: text between <!-- kit:begin NAME --> and
# <!-- kit:end NAME --> is kit-owned and synced from the template by
# installer/kit_blocks.py. A block the project lacks is appended once; everything
# outside the markers is preserved byte for byte; malformed markers are KEPT and
# reported. tools/kit-propagate stages CLAUDE.md so the change reaches a PR.
#
# Prints exactly what changed before the summary.

set -euo pipefail
shopt -s nullglob

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
KIT_ROOT="$(dirname "$SCRIPT_DIR")"

die() { echo "ERROR: $*" >&2; exit 1; }

[ "$#" -eq 1 ] || { echo "Usage: installer/update.sh TARGET_DIR" >&2; exit 1; }
[ -d "$1" ] || die "TARGET_DIR does not exist: $1"
TARGET_DIR="$(cd "$1" && pwd -P)"
[ "$TARGET_DIR" != "$KIT_ROOT" ] || die "refusing to update the kit repo itself"

git -C "$TARGET_DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1 \
  || die "TARGET_DIR is not a git repository: $TARGET_DIR"

CLAUDE_DIR="$TARGET_DIR/.claude"
[ -f "$CLAUDE_DIR/kit.json" ] \
  || die "kit is not installed in $TARGET_DIR (no .claude/kit.json) — run installer/install.sh first"
[ -d "$KIT_ROOT/engine/hooks" ] || die "kit is incomplete: $KIT_ROOT/engine/hooks missing"

echo "Ecosystem Kit updater"
echo "  kit:    $KIT_ROOT"
echo "  target: $TARGET_DIR"
echo ""

NEW=0
CHANGED=0
UNCHANGED=0
CUSTOMIZED=0

# Telling a stale kit file from a customized one needs the kit's history. A
# shallow or history-less kit checkout has none, and every command and agent
# then reads as customized: say so once, up front, instead of per file.
if [ -z "$(git -C "$KIT_ROOT" log --format=%H -n 2 HEAD -- templates 2>/dev/null | sed -n 2p)" ]; then
  echo "  NOTE     this kit checkout has little or no template history (shallow clone?) —"
  echo "           commands and agents that differ from the kit's will be left in place"
  echo ""
fi

refresh_file() { # refresh_file SRC DST REL_LABEL
  local src="$1" dst="$2" label="$3"
  if [ ! -f "$dst" ]; then
    cp "$src" "$dst"
    echo "  NEW      $label"
    NEW=$((NEW+1))
  elif cmp -s "$src" "$dst"; then
    UNCHANGED=$((UNCHANGED+1))
  else
    cp "$src" "$dst"
    echo "  UPDATED  $label"
    CHANGED=$((CHANGED+1))
  fi
}

kit_shipped_this() { # kit_shipped_this KIT_REL_PATH FILE -> 0 when FILE is byte-identical to a version the kit committed there
  local blob versions
  blob="$(git -C "$KIT_ROOT" hash-object --no-filters -- "$2" 2>/dev/null)" || return 1
  [ -n "$blob" ] || return 1
  # Into a variable, not a pipe into `grep -q`: under pipefail, grep exiting at
  # its first match kills `git log` with SIGPIPE and the pipeline reads as a
  # failure — exactly when the answer is yes.
  versions="$(git -C "$KIT_ROOT" log --format= --raw --no-abbrev --no-renames HEAD -- "$1" 2>/dev/null)" || return 1
  case "$versions" in *"$blob"*) return 0 ;; esac
  return 1
}

refresh_seeded_file() { # refresh_seeded_file SRC DST REL_LABEL KIT_REL_PATH
  # For project-OWNED files (commands, agents): refresh only while the target is
  # still byte-identical to a version the kit shipped. See the header. Every
  # ambiguous case leaves the project's file untouched.
  local src="$1" dst="$2" label="$3" kit_rel="$4"

  if [ ! -f "$dst" ]; then
    cp "$src" "$dst"
    echo "  NEW      $label"
    NEW=$((NEW+1))
    return
  fi
  if cmp -s "$src" "$dst"; then
    UNCHANGED=$((UNCHANGED+1))
    return
  fi
  if kit_shipped_this "$kit_rel" "$dst"; then
    cp "$src" "$dst"
    echo "  UPDATED  $label"
    CHANGED=$((CHANGED+1))
  else
    echo "  KEPT     $label (customized in this project)"
    CUSTOMIZED=$((CUSTOMIZED+1))
  fi
}

# ── Engine refresh (.claude/hooks/) ─────────────────────────────────
echo "Engine (.claude/hooks/):"
mkdir -p "$CLAUDE_DIR/hooks"
engine_count=0
for f in "$KIT_ROOT"/engine/hooks/*.py; do
  refresh_file "$f" "$CLAUDE_DIR/hooks/$(basename "$f")" ".claude/hooks/$(basename "$f")"
  engine_count=$((engine_count+1))
done
[ "$engine_count" -gt 0 ] || die "no engine hooks found under $KIT_ROOT/engine/hooks"

# Hooks present in the target but not shipped by the kit: report, never delete
# (they may be deliberate project-local additions).
for f in "$CLAUDE_DIR"/hooks/*.py; do
  base="$(basename "$f")"
  if [ ! -f "$KIT_ROOT/engine/hooks/$base" ]; then
    echo "  NOTE     .claude/hooks/$base is not shipped by the kit (left in place)"
  fi
done

# ── Scripts refresh (.claude/scripts/) ──────────────────────────────
# Without this, targets keep whichever health-check they were installed with
# forever — DevContainer sat on a pre-$CLAUDE_PROJECT_DIR copy that flagged
# the kit's own canonical wiring as an ERR (2026-08-01 hygiene finding).
echo ""
echo "Scripts (.claude/scripts/):"
mkdir -p "$CLAUDE_DIR/scripts"
refresh_file "$KIT_ROOT/scripts/health-check.sh" "$CLAUDE_DIR/scripts/health-check.sh" ".claude/scripts/health-check.sh"

# ── Scratch dir (.claude/scratch/) ──────────────────────────────────
# The repo-local replacement for /tmp. Installs that predate it have no such
# directory, and the CLAUDE.md rule would point Claude at a path that is not
# gitignored. Seed the self-ignoring .gitignore ("*" + "!.gitignore", the same
# mechanism as .memory/cache/); never touch anything already inside it.
echo ""
echo "Scratch (.claude/scratch/):"
mkdir -p "$CLAUDE_DIR/scratch"
if [ -f "$CLAUDE_DIR/scratch/.gitignore" ] && grep -qxF '!.gitignore' "$CLAUDE_DIR/scratch/.gitignore"; then
  echo "  OK       .claude/scratch/.gitignore"
else
  printf '*\n!.gitignore\n' > "$CLAUDE_DIR/scratch/.gitignore"
  echo "  SEEDED   .claude/scratch/.gitignore"
fi

# ── Skills refresh (.claude/skills/) ────────────────────────────────
echo ""
echo "Skills (.claude/skills/):"
# A skill is a DIRECTORY holding SKILL.md (plus any supporting files). Claude
# Code discovers nothing else under skills/: the flat `skills/<name>.md` files
# the kit shipped until 2026-12-02 were never listed as skills, only read when
# another prompt named their path.
if [ -d "$KIT_ROOT/templates/skills" ]; then
  mkdir -p "$CLAUDE_DIR/skills"
  while IFS= read -r -d '' f; do
    rel="${f#"$KIT_ROOT/templates/skills/"}"
    mkdir -p "$CLAUDE_DIR/skills/$(dirname "$rel")"
    refresh_file "$f" "$CLAUDE_DIR/skills/$rel" ".claude/skills/$rel"
  done < <(find "$KIT_ROOT/templates/skills" -mindepth 2 -type f -print0 | sort -z)
else
  echo "  (kit ships no skill templates)"
fi

# ── Wiring drift: hooks delivered but not wired ─────────────────────
# update.sh ships engine hooks but never edits settings.json (project-owned;
# install.sh likewise only writes it when absent). So a hook the kit ADDS lands
# on disk unwired: it never fires, and health-check reports
#   [ERR] wiring drift: hook modules on disk but not wired: <name>
# Latent since the wiring convention settled, and first hit by artifact_sync
# (2026-08-27) — the first new hook shipped since.
#
# Consistent with install.sh's settings.json behavior, this REPORTS and prints
# the exact block to paste rather than editing a project-owned file.
echo ""
echo "Hook wiring:"
python3 - "$CLAUDE_DIR/settings.json" "$CLAUDE_DIR/hooks" "$KIT_ROOT/templates/settings.json.template" <<'PYEOF'
import json, os, sys, glob

settings_path, hooks_dir, template_path = sys.argv[1:4]


def wired_names(path):
    """Hook names wired in a settings file: the last whitespace token of each
    hook command (`... _client.py session_boot` -> "session_boot")."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    names = set()
    for blocks in (data.get("hooks") or {}).values():
        for block in blocks or []:
            for hook in block.get("hooks") or []:
                command = (hook.get("command") or "").split()
                if command:
                    names.add(command[-1])
    return names


wired = wired_names(settings_path)
if wired is None:
    print("  WARN     could not read %s — skipping wiring check" % settings_path)
    raise SystemExit(0)

on_disk = {
    os.path.basename(p)[:-3]
    for p in glob.glob(os.path.join(hooks_dir, "*.py"))
    if not os.path.basename(p).startswith("_")
}
missing = sorted(on_disk - wired)
if not missing:
    print("  OK       every delivered hook is wired in settings.json")
    raise SystemExit(0)

# The template is the source of truth for WHERE each hook belongs.
try:
    with open(template_path, encoding="utf-8") as f:
        template = json.load(f).get("hooks") or {}
except (OSError, ValueError):
    template = {}

print("  ACTION   %d hook(s) delivered but NOT wired — they will not fire:" % len(missing))
for name in missing:
    print("             - %s" % name)
print("")
print("  Add these to %s (hooks -> event), then restart the session:" % settings_path)
for name in missing:
    placed = False
    for event, blocks in template.items():
        for block in blocks or []:
            commands = [(h.get("command") or "") for h in block.get("hooks") or []]
            if not any(c.split() and c.split()[-1] == name for c in commands):
                continue
            entry = {"hooks": [{"type": "command", "command": c}
                               for c in commands if c.split() and c.split()[-1] == name]}
            if block.get("matcher"):
                entry = {"matcher": block["matcher"], **entry}
            print("")
            print('  "%s": [' % event)
            for line in json.dumps(entry, indent=2).splitlines():
                print("    " + line)
            print("  ]")
            placed = True
    if not placed:
        print("")
        print("  %s: not present in the kit template either — wire it by hand" % name)
PYEOF

# ── Commands and agents refresh (uncustomized only) ─────────────────
# A command and the kit agents it names are adopted TOGETHER or not at all.
# The kit's /dev says "spawn the `reviewer` subagent" and expects the report
# the kit's reviewer writes; a project's own older /dev reads a conductor that
# expects the report ITS reviewer wrote. Delivering one half leaves a process
# that refers to things the other half no longer provides. On 2026-12-02 a
# rehearsal against the six installed repos found both halves of that: three
# would have received the new /dev beside their own unregistered reviewer, and
# one the new reviewer beside its own /dev.
#
# So for each kit command that names kit agents: if the project customized ANY
# member of that group, no member is refreshed. The project keeps its whole
# existing process, which still works, and the report names the file to
# resolve. Adopting the kit's version of that file releases the rest on the
# next run.
is_customized() { # is_customized KIT_REL_PATH -> 0 when the project's copy matches no version the kit shipped
  local dst="$CLAUDE_DIR/${1#templates/}"
  [ -f "$dst" ] && ! cmp -s "$KIT_ROOT/$1" "$dst" && ! kit_shipped_this "$1" "$dst"
}
HELD=""   # lines of "<kind>/<file>|<the customized member>|<the command>"
if [ -d "$KIT_ROOT/templates/commands" ] && [ -d "$KIT_ROOT/templates/agents" ]; then
  for cmd in "$KIT_ROOT"/templates/commands/*.md; do
    members=("commands/$(basename "$cmd")")
    for agent in "$KIT_ROOT"/templates/agents/*.md; do
      stem="$(basename "$agent" .md)"
      if grep -q "\`$stem\`" "$cmd"; then members+=("agents/$stem.md"); fi
    done
    [ "${#members[@]}" -gt 1 ] || continue
    culprit=""
    for m in "${members[@]}"; do
      if is_customized "templates/$m"; then culprit="$m"; break; fi
    done
    [ -n "$culprit" ] || continue
    for m in "${members[@]}"; do
      HELD+="$m|$culprit|$(basename "$cmd" .md)"$'\n'
    done
  done
fi
held_by() { # held_by <kind>/<file> -> prints "<customized member>|<command>", returns 0 when the file is held back
  local line
  while IFS= read -r line; do
    case "$line" in "$1|"*) printf '%s' "${line#*|}"; return 0 ;; esac
  done <<< "$HELD"
  return 1
}
for pair in "agents:.claude/agents" "commands:.claude/commands"; do
  kind="${pair%%:*}"
  echo ""
  echo "Commands/agents (${kind}):"
  if [ -d "$KIT_ROOT/templates/$kind" ]; then
    mkdir -p "$CLAUDE_DIR/$kind"
    for f in "$KIT_ROOT/templates/$kind"/*.md; do
      base="$(basename "$f")"
      dst="$CLAUDE_DIR/$kind/$base"
      if [ -f "$dst" ] && ! cmp -s "$f" "$dst" && why="$(held_by "$kind/$base")" \
         && [ "${why%%|*}" != "$kind/$base" ]; then
        echo "  KEPT     .claude/$kind/$base (adopted together with the rest of /${why##*|} or not at all, and this project customized .claude/${why%%|*})"
        CUSTOMIZED=$((CUSTOMIZED+1))
        continue
      fi
      refresh_seeded_file "$f" "$dst" ".claude/$kind/$base" "templates/$kind/$base"
    done
  else
    echo "  (kit ships no $kind templates)"
  fi
done

# ── Retired commands / agents / skills ──────────────────────────────
# Runs AFTER the refresh above on purpose: a command the kit rewrote no longer
# mentions the files it used to depend on, and that is what frees them to go.
# Like the CLAUDE.md step below, a failure here warns and moves on. It does not
# depend on the kit-version stamp, so a run that failed, or a file kept today
# because something still refers to it, is simply looked at again next time.
echo ""
echo "Retired (no longer shipped by the kit):"
RETIRED=0
if retire_out="$(python3 "$SCRIPT_DIR/retire.py" "$KIT_ROOT" "$TARGET_DIR" 2>&1)"; then
  printf '%s\n' "$retire_out" | grep -v '^@counts ' || true
  retire_counts="$(printf '%s\n' "$retire_out" | sed -n 's/^@counts //p')"
  n="$(printf '%s' "$retire_counts" | sed -n 's/^retired=\([0-9]*\).*/\1/p')"; RETIRED=$((RETIRED+${n:-0}))
  n="$(printf '%s' "$retire_counts" | sed -n 's/.* kept=\([0-9]*\).*/\1/p')";   CUSTOMIZED=$((CUSTOMIZED+${n:-0}))
else
  echo "  WARN     retire step failed (update continues): $retire_out"
fi

# ── CLAUDE.md kit-managed blocks ────────────────────────────────────
# The one place the updater edits a project-owned file; see the header and
# installer/kit_blocks.py. A failure here warns and moves on — it must never
# abort an engine update that has already been applied.
echo ""
echo "CLAUDE.md (kit-managed blocks only):"
if blocks_out="$(python3 "$SCRIPT_DIR/kit_blocks.py" \
      "$KIT_ROOT/templates/CLAUDE.md.template" "$TARGET_DIR/CLAUDE.md" 2>&1)"; then
  printf '%s\n' "$blocks_out" | grep -v '^@counts ' || true
  blocks_counts="$(printf '%s\n' "$blocks_out" | sed -n 's/^@counts //p')"
  n="$(printf '%s' "$blocks_counts" | sed -n 's/^new=\([0-9]*\).*/\1/p')";          NEW=$((NEW+${n:-0}))
  n="$(printf '%s' "$blocks_counts" | sed -n 's/.* changed=\([0-9]*\).*/\1/p')";    CHANGED=$((CHANGED+${n:-0}))
  n="$(printf '%s' "$blocks_counts" | sed -n 's/.* unchanged=\([0-9]*\).*/\1/p')";  UNCHANGED=$((UNCHANGED+${n:-0}))
  n="$(printf '%s' "$blocks_counts" | sed -n 's/.* kept=\([0-9]*\).*/\1/p')";       CUSTOMIZED=$((CUSTOMIZED+${n:-0}))
else
  echo "  WARN     CLAUDE.md block sync failed (update continues): $blocks_out"
fi

# ── kit-version restamp ─────────────────────────────────────────────
KIT_VERSION="$(python3 - "$KIT_ROOT/kit.config.example.json" "$CLAUDE_DIR/kit.json" <<'PYEOF'
import json, sys
for path in sys.argv[1:]:
    try:
        v = json.load(open(path)).get("kit_version")
        if v:
            print(v)
            break
    except (OSError, ValueError):
        continue
else:
    print("1.0.0")
PYEOF
)"
KIT_COMMIT="$(git -C "$KIT_ROOT" rev-parse --short HEAD 2>/dev/null || echo "unknown")"
{
  echo "$KIT_VERSION"
  echo "# updated $(date +%F) from kit commit $KIT_COMMIT"
} > "$CLAUDE_DIR/kit-version"

# ── Summary ─────────────────────────────────────────────────────────
cat <<EOF

Update complete: $NEW new, $CHANGED updated, $UNCHANGED unchanged, $RETIRED retired, $CUSTOMIZED kept (customized or still referenced).
kit-version: $KIT_VERSION (kit commit $KIT_COMMIT)
Untouched by design: .memory/, .claude/kit.json, settings*.json, and CLAUDE.md
outside its <!-- kit:begin NAME --> ... <!-- kit:end NAME --> blocks.
Commands/agents refresh only while still identical to the kit template they were
installed from; anything this project edited is reported as KEPT and left alone.
A file the kit no longer ships is removed only while unmodified AND unreferenced
by anything this project keeps; otherwise it too is KEPT, with the reason.
To deliberately adopt the kit version of a KEPT file: installer/install.sh --force.

Next: restart the Claude Code session, then
  bash $TARGET_DIR/.claude/scripts/health-check.sh $TARGET_DIR
EOF
