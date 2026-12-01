# Architecture

How the ecosystem-kit works: what gets installed, how the engine runs, which hooks may block, and how learning flows back into the kit.

## 1. Three layers

```
<project repo>
├── CLAUDE.md            POLICY    — auto-loaded, short, points into .memory/
│                        (project-owned; text between kit:begin/kit:end markers is kit-managed)
├── .claude/             MACHINERY — kit-owned, refreshed by update.sh
│   ├── kit.json         per-project profile (seeded from kit profiles/, then project-owned)
│   ├── kit-version      kit version stamp (tracked)
│   ├── settings.json    hook wiring — cwd-independent commands ($CLAUDE_PROJECT_DIR)
│   ├── settings.local.json  per-machine, untracked (autoMemoryDirectory → <repo>/.memory/auto)
│   ├── hooks/           engine copy (minus tests/)
│   └── commands/ agents/ skills/   templates copy, project-customizable
│                        (skip-if-exists at install; update.sh refreshes skills/, and any
│                         command or agent the project has not edited, and removes what
│                         the kit retired once nothing the project keeps refers to it)
└── .memory/             KNOWLEDGE — project-owned, NEVER touched by update.sh
    ├── STATE.md DECISIONS.md ISSUES.md IDEAS.md GOTCHAS.md
    ├── CONVENTIONS.md VERIFY.md CHANGELOG.md DOCS-CHANGELOG.md
    ├── contexts/ references/ diary/ auto/
    └── cache/           self-gitignored via a TRACKED cache/.gitignore ("*" + "!.gitignore",
                         so the dir survives clones) — hook session state lives here
```

Separation rationale: `update.sh` can refresh machinery aggressively because it is guaranteed never to touch knowledge. The profile (`kit.json`) sits in machinery territory but is seeded-once and project-owned thereafter — updates never overwrite it.

Everything is installed **by copy** (never symlink): each repo works standalone in clones, CI, and containers. Drift is managed, not prevented: `kit-version` + `update.sh` + `/kit-update`.

## 2. The always-loaded rule

The ecosystem is loaded at session start **regardless of task** — the user should never have to remember to "activate" it.

`session_boot` (SessionStart, fail-open) emits `hookSpecificOutput.additionalContext` containing:

1. project + profile name (from `kit.json`)
2. first 40 lines of `.memory/STATE.md`, plus a stale warning if its "Last validated" date is >7 days old
3. open-entry counts for `VERIFY.md` and `ISSUES.md` — `- [ ]` checkboxes are the kit convention, but repos drift to plain dated bullets (`- YYYY-MM-DD — …`) and a checkbox-only counter then reports a confident **0 open** while real work piles up (meritick: 39 issues reported as none). When a file has no checkboxes, `count_open_entries()` falls back to counting dated bullets per *entry* — an entry runs from its bullet to the next one, and a shouted closure marker anywhere inside it (`Status: RESOLVED`, `DONE`, …; case-sensitive, so lowercase prose like "not done" stays open, and `PARTIALLY RESOLVED` stays open) closes it — and the banner flags the format drift rather than silently normalizing it
4. last 20 lines of **this branch's** diary entry, falling back to the most recently modified one (labelled as such, so a borrowed entry is never mistaken for the current change's record)
5. git branch, dirty-file count, unpushed-commit count
6. the `always_load` list from `kit.json` with the instruction to **Read each file before substantive work**. A file larger than `always_load_max_kb` (default 24) is listed with its `## ` sections and their line numbers instead, to be read by section: "read it now" is only a fair instruction while the file is small, and on 2026-12-01 mylantite's three always-load files had reached 147 KB (about 37k tokens before any work). The index for the same files is 2.4 KB. Pruning the file is still the real fix; the threshold bounds the cost until someone does

This works identically in headless runs (`claude -p`, CI, scheduled agents) — that is the headless bootstrap contract (see README). The `reviewer` and `qa` subagents, which start without the session's context, are told the same files to read.

## 3. Engine: daemon + client

```
settings.json ──► python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/_client.py" <hook>
                        │    ($CLAUDE_PROJECT_DIR = project root, set by Claude
                        │     Code on every hook run — wiring is cwd-independent)
                        │
                        ├─ Unix socket at .claude/hooks/.daemon.sock (0.5s connect / 45s response)
                        │        └─► _daemon.py: warm interpreter, EXEC_LOCK serialization,
                        │            discover_hook_modules() = glob(HOOKS_DIR/*.py) minus
                        │            _-prefixed (never a hardcoded roster)
                        └─ fallback: direct exec of the hook module (cold clone still enforces)
```

**Staleness changeover.** The daemon imports hook code once, so a daemon that predates an `update.sh` keeps enforcing the old rules (a stale `guard_protected_merge` wrongly blocked a feature-branch rebase, 2026-07-31). Every request compares `hooks_signature()` — (name, mtime_ns, size) over *all* `HOOKS_DIR/*.py`, `_`-prefixed internals included, since a hook's behavior changes when `_constants.py` does — against the signature captured at load:

1. On mismatch the daemon calls `retire_endpoint()` (unlink socket + PID file) **before** replying `Stale daemon: …`, then stops accepting. Retiring first matters: `cmd_start()` refuses to boot while a live PID file exists, so a successor could not start until the old process finished winding down.
2. `_client.py` treats the `Stale daemon:` prefix — like `Unknown hook:` — as a fall-back signal, never a hook block, and clears the auto-start cooldown so the very next call boots a fresh daemon instead of waiting out the rate limit.
3. That call runs the hook by direct exec against the **current on-disk code**, so the changeover neither blocks nor enforces stale rules.

`retire_endpoint()` is ownership-checked (the PID file must still name this process) so a retiring daemon can never unlink its successor's socket and strand a live daemon.

- `_constants.py`: `HOOKS_DIR = dirname(realpath(__file__))`, `PROJECT_ROOT = dirname(dirname(HOOKS_DIR))`, `MEMORY_DIR = PROJECT_ROOT/.memory`, and `load_kit()` → `.claude/kit.json` with safe defaults for every key (missing/corrupt config degrades, never crashes).
- Daemon PID/log/socket files live in `HOOKS_DIR`, gitignored by the installer's snippet.
- Hook protocol: JSON payload on stdin; PreToolUse block = exit 2 + reason on stderr; advisory = exit 0 + guidance; Stop-gate = `{"decision":"block","reason":...}` on stdout, with the `stop_hook_active` loop-guard.

**Call statistics.** `_client.py` appends one JSON line per hook call to the gitignored `.memory/cache/hook-stats.jsonl`: hook, event, exit code, bytes of output, milliseconds, and whether the daemon or direct exec served it. `python3 .claude/hooks/_client.py --stats [days]` (default 30) prints calls, how often each hook spoke or blocked, average latency and output volume. The log is capped at 2 MB with one earlier generation kept. Recording is bookkeeping, never a gate: every failure in it is swallowed, so a hook's outcome cannot depend on whether its statistics could be written.

The record exists because its absence was expensive. The 2026-12-01 usage review had to reconstruct what the hooks did from six weeks of session transcripts, and found two advisory hooks spending context on nothing: `guard_post_test` (439 of 510 firings were PASS banners) and `docs_contract`'s per-edit reminder (173, up to ten for one file). **An advisory hook should speak only when the reader must act**: a message that repeats what the tool output already shows, or what a gate will enforce anyway, is cost without information. `--stats` is how the next review checks that without transcripts: a hook whose `spoke` count is close to its `calls` count is a candidate.

## 4. Fail-open vs fail-closed

The v1 flaw: any advisory hook bug blocked all tools. v2 splits the roster — on engine/hook **crash**, `_client.py` exits 0 with a stderr warning unless the hook is in `BLOCKING_HOOKS`:

| Hook | On crash | Why |
|------|----------|-----|
| `guard_dangerous_commands` | **fail CLOSED** (exit 2) | force-push / hard-reset / WHERE-less SQL must never slip through on a bug |
| `secret_scanner` | **fail CLOSED** | a leaked secret is unrecoverable |
| `guard_protected_merge` | **fail CLOSED** | the owner-only merge guarantee is absolute |
| `docs_contract` | **fail CLOSED** | the knowledge layer is the product; silent decay defeats the kit |
| `session_boot` | fail open | a broken banner must not block sessions |
| `context_attach` | fail open | advisory surfacing |
| `guard_file_writes` | fail open | blocks when *working*; crash must not lock all writes |
| `guard_branch_naming` | fail open | naming hygiene, defense-in-depth behind guard_protected_merge |
| `guard_principles` | fail open | advisory by design |
| `guard_commit_message` | fail open | advisory |
| `guard_post_test` | fail open | summarizer; prints only when a test run failed |
| `artifact_sync` | fail open | mirroring an artifact must never fail a publish |
| `tdd_gate` | fail open | even under `tdd: enforce`, a crashed gate shouldn't block edits |

(Note the distinction: fail-open hooks still *block* when they run correctly and find a violation — the table is about crash behavior only.)

### The kit runs on itself — wired, not copied

This repo is a kit target like any other, with one deliberate difference: `.claude/settings.json` wires the hook roster at **`engine/hooks/_client.py`**, the live source, instead of a copy under `.claude/hooks/`. A copy here would be a second engine drifting from the one under active development — edit `engine/hooks/x.py` and the repo keeps enforcing the stale copy — which is the same failure that produced three forked command splitters and a daemon serving pre-update hooks. `update.sh` refuses the kit repo, so nothing would ever refresh such a copy.

This is not an exception to *copy, never symlink*: that rule exists so every installed **target** works standalone in a clone or CI, and the kit cannot be standalone from itself. It needs no engine changes, because `engine/hooks/` sits at the same depth as `.claude/hooks/` and `PROJECT_ROOT = dirname(dirname(HOOKS_DIR))` resolves identically. `health-check.sh` therefore **derives** the hooks directory from the wiring rather than assuming a fixed path, and covers both layouts with one script.

Before this, the kit repo had no repo-level hooks at all — the machine-level guard matches only GitHub MCP tools, so a Bash `git push` to `main` here was stopped by nothing except the opt-in `safe-push`. The repo whose bugs propagate to every other repo was the only one with no enforcement.

### Command splitting is a shared security primitive

Every Bash guard finds the commands it must inspect through **one** `split_shell_commands` in `_constants.py`. No guard may define its own: the three guards each carried a private copy and the copies had already drifted (40/56/40 lines, only one of which extracted `$(…)`), which is exactly how the 2026-08-01 push bypass survived — a security parser with three forks gets fixed in one of them. A test fails if any `guard_*.py` re-defines it.

The rule is **over-split, never under-split**: an extra fragment costs at most a false positive, a missed fragment is a bypass. Splitting on `&&` `||` `;` alone let `git push | tail -2` parse as one command whose push arguments were `['|','tail','-2']`, so `tail` read as an explicit unprotected destination and a push to a protected branch was allowed. Splitting now covers `&&` `||` `;` `|` `&` newline plus `(` `)` `{` `}` and backticks, and each fragment is *also* emitted with leading shell keywords (`do git push`), wrappers (`sudo`, `command`, `nohup`, `env`) and `VAR=value` prefixes stripped — otherwise the keyword or wrapper becomes the command word the guard inspects. Both raw and stripped fragments are returned, because some guards match whole command lines and others inspect the first token.

Mis-splitting is *not* a safe form of over-splitting: `&` stays literal after `>` so `2>&1` survives, since a mangled `git push 2>` changes which token reads as a destination and could flip a block into an allow.

A local `git commit` on a protected branch remains allowed by design. The **push** is the gate, because pushing is what makes work shared.

That allowance used to have a named consumer: `weekly-hygiene` committed `.memory/` on the default branch and never pushed. It no longer does (2026-09-02), because committing to a local `main` nobody pushes is not free — it left the checkout one commit ahead every Monday, so the next PR merge made `main` *diverge*, and `kit-propagate` refuses to run unless the kit sits on a synced `main`. **19 of its runs aborted on exactly that, against 8 that worked.** Neither tool was wrong; the seam between them failed, silently, in a cron log. Hygiene now commits on `chore/hygiene-<date>` and opens a PR, so nothing writes to `main` at all. Since 2026-12-01 it does not touch the live checkout either (see the machine layer, §11).

## 5. Hook roster and wiring

| Event | Hooks (in order) |
|-------|-------------------|
| SessionStart | `session_boot` |
| PreToolUse · Bash | `guard_dangerous_commands`, `guard_branch_naming`, `guard_protected_merge` |
| PreToolUse · Edit\|Write | `secret_scanner`, `guard_file_writes`, `tdd_gate` |
| PreToolUse · `mcp__github__.*` | `guard_protected_merge` (matcher catches every GitHub MCP tool; the hook itself filters to write/merge operations) |
| PostToolUse · Edit\|Write | `docs_contract`, `context_attach`, `guard_principles` |
| PostToolUse · Read | `context_attach` (domain docs surface on reads too, per its Edit\|Write\|Read contract) |
| PostToolUse · Bash | `guard_commit_message`, `guard_post_test` |
| PostToolUse · Artifact | `artifact_sync` |
| Stop | `docs_contract` |

### docs_contract (the knowledge-decay stopper)

- **PostToolUse**: an Edit/Write matching `source_patterns` records a pending `code_change` flag in `.memory/cache/pending/<session_id>.json`, with a one-line reminder the first time the flag is raised (later edits under the same pending flag are silent; the Stop gate is what enforces it). Command flows (`/decide`, `/idea`, discussions) may record `decision` / `discussion` flags the same way — flag names are accepted generically. One ledger file per `session_id` (from the hook payload, or `CLAUDE_CODE_SESSION_ID` on the CLI flag path): two sessions on the same checkout each keep their own pending flags, so a session that only reads is never blocked at Stop for a source edit another session is mid-way through. An event without a session id records and checks nothing; a satisfied ledger file is deleted; the old shared `.memory/cache/pending.json` is removed on the first write.
- **PreToolUse (Bash)**: on a `git commit`, if a `decision` or `discussion` flag is pending and the change's diary has not been touched since, **block (exit 2)**. Reasoning belongs in the diary at the commit that carries it — a diary written only at the Stop gate is a reconstruction, not a record. Deliberately narrow: a plain `code_change` never gates here (it rides to Stop), so ordinary commits are never interrupted. The `git commit` pattern is anchored to a command boundary (start, or after `;`/`&&`/`||`/`|`/newline) so `echo git commit` cannot wedge an unrelated command — a loose match matters more here than in advisory `guard_commit_message`, because this one blocks.
- **Stop**: while flags are pending, block until (a) the matching roster file (`code_change`→CHANGELOG.md, `decision`→DECISIONS.md, `discussion`→diary) has mtime newer than the flag, and (b) if `kit.diary`, the change's diary entry exists and was touched after the session's first flag. Satisfied flags are cleared; `stop_hook_active` guards against loops.

**Diary scope.** `diary_scope: "branch"` (the default) gives each branch/MR **one** diary — `.memory/diary/YYYY-MM-DD-<branch-slug>.md`, dated when that branch's diary started and reused for the branch's whole life, so a change's discussion and decisions stay together and survive the days it spans. An existing entry for the branch is reused whatever its date prefix; only the first write picks a date. `diary_scope: "daily"` keeps the legacy one-file-per-date behavior, and branch scope falls back to the dated file on a detached HEAD or outside a git repo (a diary keyed on a branch that doesn't exist is worse than a dated one). `docs_contract.py diary-path` resolves the current file so command flows never reimplement the rules.

### Repo-local scratch (`.claude/scratch/`)

Claude's rough or disposable work — throwaway scripts, captured output,
rehearsal installs, artifact drafts — lives in `<repo>/.claude/scratch/`, not
`/tmp` (owner rule 2026-10-19). The same checkout, disk and ignore rules as the
project, instead of a per-session directory the owner never sees.

- **Policy, not a setting.** The rule is a `CLAUDE.md` section (template and this
  repo's own), which overrides the harness's default scratchpad. There is no
  `kit.json` key: Claude Code documents `CLAUDE_CODE_TMPDIR` as ignored in
  project and local settings (user/managed settings or the shell only) and
  copies `env` values literally, so a committed `settings.json` cannot relocate
  the harness scratchpad per repo. A user-level `CLAUDE_CODE_TMPDIR` is a
  machine-wide path, not a per-repo one.
- **Directory.** `install.sh` and `update.sh` seed `.claude/scratch/.gitignore`
  (`*` + `!.gitignore`, the `.memory/cache/` mechanism), so the directory
  survives clones and never shows in `git status`; `health-check.sh` WARNs when
  it is missing or the ignore is wrong. Nothing prunes it — Claude deletes its
  own scratch when the work is done.
- **Hooks.** `_constants.is_scratch_path` is the single predicate. `docs_contract`
  skips scratch (no `code_change` flag) and `tdd_gate` skips it *before* its
  test-file check, so a throwaway `test_*.py` cannot unlock source edits under
  `tdd: enforce`. The engine previously assumed scratch lived outside the repo
  (an out-of-repo path is "never flagged"); moving it inside would otherwise
  turn every one-off script into a CHANGELOG/diary obligation under any
  unanchored `source_patterns` regex. `secret_scanner` deliberately still scans
  scratch.
- **Not covered, on purpose.** Test-suite tempdirs (`tempfile.mkdtemp` in
  `engine/hooks/tests/`) and the installer's own `mktemp` are self-cleaning
  program internals, not Claude's working files.
- **Cleanup: the `rm -rf` exemption.** `guard_dangerous_commands` blocks
  `rm -rf` everywhere except one shape, decided by `scratch_cleanup_only` on the
  WHOLE command line: nothing but `rm` (flags `-r -R -f -v`, `--recursive
  --force --verbose`, `--`) of literal paths strictly inside this checkout's
  `.claude/scratch/`. The operand alphabet is `[A-Za-z0-9_./-]`, so every shell
  metacharacter — quotes, `$`, backticks, globs, braces, `~`, redirects, pipes —
  simply fails to parse. It refuses the scratch root itself, any `..` segment,
  any path whose symlink-resolved location leaves scratch (the target is
  deliberately not resolved, so a scratch dir symlinked to `~` fails
  containment), another project's scratch, and a relative path whose `cwd` is
  not where the shell will run it. *Whole line, not per sub-command:* the guard
  checks sub-commands independently before any runs, so
  `ln -s ~ .claude/scratch/l && rm -rf .claude/scratch/l/Documents` would pass a
  per-command check (the link does not exist yet). Consequence, by design:
  cleanup is its own Bash call — `rm -rf x && ls` is still blocked. Only the
  filesystem patterns are skipped; and an internal error loses the exemption
  rather than granting it.

### artifact_sync (published artifacts become repo artifacts)

Artifacts are authored in scratch — `.claude/scratch/` by repo policy (see
[Repo-local scratch](#repo-local-scratch-claudescratch)), the harness's
`/tmp/.../scratchpad/` before it. Neither is versioned, and the `/tmp` one is
wiped when the session ends. Publishing therefore produced a live URL and
**nothing reviewable on disk** — 37 publishes across two artifacts left zero
files behind (measured 2026-08-27). This hook mirrors each publish into the repo so an
artifact is versioned, diffable, reviewable in a PR, and editable in place.

Layout under `artifacts.dir` (default `docs/artifacts`):

```
docs/artifacts/<slug>/<slug>.<ext>   source, VERBATIM — publish from this
docs/artifacts/<slug>/<slug>.md      readable digest (HTML sources only)
docs/artifacts/<slug>/index.html     generated standalone page — open this
docs/artifacts/<slug>/artifact.json  id, url, title, description, version
docs/artifacts/index.html            generated gallery
docs/artifacts/INDEX.md              same, for GitHub / PR review
```

**Every file has one job.** The **source** is stored byte-for-byte because that
is what republishing needs. The **digest** is what reads and diffs in a PR. And
`index.html` is the browser-openable copy, which the source is *not*.

**Why the source alone is not viewable.** An artifact is a FRAGMENT by
contract: the host supplies `<!doctype>`/`<html>`/`<head>`/`<body>` at publish
time and rejects pages that bring their own. So the stored source has no
document skeleton and no viewport meta — a browser renders it in quirks mode.
`_markdown.html_fragment_to_page` wraps it in a **deliberately minimal** shell
(the same reset the host applies, nothing more) because the fragment ships its
own styles, fonts and palette; an opinionated shell would fight the artifact's
own design. A source that already looks like a full document is returned
unchanged rather than nested inside a second `<html>`. Convention generalized
from homeassistant's `artifacts/build.py` (2026-08-26), which solved the same
problem manually for that repo.

**A write git ignores is not durability.** An empty `git status` over the
artifact paths means either "nothing changed" or "git cannot see these files at
all" — identical output, opposite meanings. `artifact_sync` distinguishes them
with `git check-ignore -q` and reports `NOT TRACKED` for the second, because a
hook whose whole purpose is durability must not call an invisible write a
success. Found on DevContainer, whose `.gitignore` line 1 is `*` with explicit
un-ignores: the hook wrote `docs/artifacts/`, said "mirrored into the repo", and
git discarded all of it — present locally, gone on a fresh clone.

**A write into a protected checkout is not durability either (2026-10-14).**
`PROJECT_ROOT` is the checkout whose `.claude/` the session loaded
(`realpath(__file__)`; the daemon socket is per checkout), not the worktree the
session is editing in. A session rooted at the main checkout therefore mirrored
into main's working tree, where nothing committed it — `artifacts.commit` false,
or `commit()` refusing on a protected branch *after* the write — and the
uncommitted edits to tracked files made the owner's next `git pull` refuse.
`main()` now asks `protected_checkout()` before writing anything: on a branch in
`protected_branches` it writes nothing and says so (`mirror NOT written; publish
from a worktree-rooted session or commit the mirror in a PR`), naming the
scratch source path, because that file is never versioned (and a `/tmp`
scratchpad is wiped when the session ends), so a silent skip would lose the
artifact's only durable copy. Unknown is not
protected: a non-repo, a git failure or a detached HEAD falls through to the
normal write, and a project with no `protected_branches` is unchanged.

**Reaching its host.** Mirroring makes an artifact durable, not *reachable*. A
repo that serves `docs/artifacts/` somewhere would otherwise need a human to
remember a second command after every publish — the kind of step that silently
stops happening. `artifacts.deploy_command` is a shell string run after the
sync, with `{dir}` and `{project}` substituted; `deploy_timeout` bounds it. Same
trust level as `quality_commands` and `gates.commands`: kit.json is
project-owned and is already how a project says what to execute. **Advisory** —
a failed, slow or misconfigured deploy is reported and never fails the publish,
because the artifact is written and committed before it runs, so an unreachable
host can never cost you the artifact.

**Every profile deploys by default, through a seam (2026-09-01).** The engine
default is still empty — the engine must not assume a machine has anywhere to
publish — but leaving *profiles* empty too meant deploying was configured by
hand, per repo, forever. It reached three of six: mylantite and meritick
mirrored artifacts, committed them, and posted them nowhere, for five days,
while every publish reported success. Automating the publish without automating
its configuration automates nothing.

So each profile now ships `deploy_command: bash "$HOME/.claude/bin/deploy-artifacts"
{project} {dir}` — a kit-owned dispatcher (`tools/deploy-artifacts`, deployed by
`bootstrap-machine.sh`) that resolves the machine's implementation from
`$ARTIFACTS_DEPLOY_IMPL` or `~/.claude/artifacts-deploy`. **The kit ships the
seam and the relevance gate; the machine supplies the destination.** The
homelab's `ops/lxc/deploy-artifacts.sh` — Proxmox host, CTID 102, an nginx LXC,
`artifacts.kularia.net/<repo>/` — stays in its own repo, exactly as the
promotion rule requires. The alternative, putting that absolute path in a shared
kit, would ship a per-machine path to every clone and make four repos' deploys
depend on a fifth being checked out at one exact location, with nothing
detecting the break.

The dispatcher exits **non-zero** when no destination is configured, rather than
no-op'ing quietly: a silent success is the precise failure this change exists to
fix. Being advisory, that costs a warning line and never the artifact. A repo
that should genuinely never publish sets `deploy_command: ""` — the documented
off switch, which the policy patch below respects.

**The tree is a static site as-is.** Every artifact directory has an
`index.html` and the root has a generated gallery, so `npx serve docs/artifacts`
(or any static server) needs no build step and no config: `/` is the gallery,
`/<slug>/` resolves to that artifact's page. Titles and descriptions are
HTML-escaped into the gallery — they are model- and user-authored text.

**Why both formats.** They do different jobs: HTML is what you open, Markdown is
what reads and diffs in a PR. Only one is authoritative — whichever format was
published. The kit is stdlib-only (no `markdown`, no `html2text`), so
`_markdown.py` hand-rolls both directions and neither is faithful: md→html
renders a documented subset, html→md is a lossy text digest. Generated files
carry a "do not edit" banner.

**Idempotency is keyed on `tool_response.artifact_id`**, not the filename. The
same artifact republishes from the same temp path, and a retitled artifact
changes slug — so filename keying breaks both ways. A directory whose
`artifact.json` carries the id is reused and rewritten, making N republishes
yield one directory. Metadata a republish omits (`description`, `favicon` —
absent when only `file_path` + `label` are passed) is carried forward rather
than blanked.

**Commit scoping.** With `artifacts.commit` (default true) the hook stages the
artifact paths and makes a **pathspec** commit over them, so whatever else sits
in the index is untouched — a hook firing mid-session must never sweep up
unrelated work. It refuses on a `protected_branches` name, on a detached HEAD,
and mid-merge/rebase, and **never pushes**. The staging step is required, not
optional: on an artifact's first publish every file is untracked and
`git commit -- <paths>` fails with *"pathspec did not match any file(s) known to
git"*.

### Profile-driven behavior

`kit.json` parameterizes the engine per project: `source_patterns` (docs_contract, tdd_gate), `domain_map` (context_attach, once-per-session state in `.memory/cache/`), `branch_types` + `protected_branches` (branch/merge guards), `principles` (guard_principles severity per check, `tdd: enforce` makes tdd_gate exit 2), `diary` + `diary_scope` (diary requirement and whether entries are per-branch or per-date), `artifacts` (artifact_sync destination, commit behavior). See `kit.config.example.md` for every key.

## 6. Ceremony and gates

`ceremony.levels` maps each level (express / standard / full / critical) to gate IDs; `gates` defines each gate's name, prose pass-criteria, and mechanical commands (empty = judgment gate). `/dev` classifies work into a level (`ceremony.default`, with a floor of critical for auth, authorisation, money, migrations and per-user data), runs the level's gates, and stops to report after the same step has failed three times. From standard up the change is read by the `reviewer` subagent, and at full and critical by `qa` as well. **Critical always ends with human review** — kit-wide rule, whatever the profile lists. Gate content is mined from the projects' own verification standards (e.g. MyLantite's G1–G7).

## 7. Installer and updater

`installer/install.sh TARGET_DIR PROFILE_NAME` — idempotent; refuses non-git targets. Copy semantics per layer:

| What | Semantics |
|------|-----------|
| engine (`hooks/`, minus tests) | overwrite always |
| commands / agents / skills | skip existing (project customizations win) unless `--force` |
| `.memory/` roster | seed **only missing** files — never clobber knowledge |
| profile → `.claude/kit.json` | copy only if missing |
| `settings.json` | write only if missing; else print manual-merge diff instruction |
| `settings.local.json` | merge `autoMemoryDirectory` via python3 (preserve other keys) |
| `.gitignore` | append missing snippet lines (`.claude/hooks/.daemon.*`, `.claude/hooks/__pycache__/`, `.claude/settings.local.json`; `kit-version` **is** tracked). `.memory/cache/` is NOT in the snippet — it self-ignores via a tracked `cache/.gitignore` (`*` + `!.gitignore`) so the dir survives clones; the installer scrubs the legacy root line and seeds `.gitkeep` into empty `diary/`/`auto/` |
| `scripts/health-check.sh` → `.claude/scripts/` | overwrite always (kit-owned, same class as the engine) |
| `commands/`, `agents/` (update.sh) | refresh **only while the target is byte-identical to a version the kit shipped** — any version in the kit's history at that path (`git log --raw` blob ids against `git hash-object` of the target), so the kit checkout needs its history. A file that matches none is the project's: reported `KEPT`, left alone. Closes the gap where an improved kit command (`pr-babysit`, 2026-08-13) could reach no installed repo. *Any version, not one baseline (2026-12-02):* the first design compared against the single commit in `.claude/kit-version`, and that stamp advances on every update, so a file skipped once was from then on one version behind the baseline, matched neither it nor the current template, and read as "customized" for good though nobody had edited it. A rehearsal found six such files in one repo. |
| a command and the kit agents it names (update.sh) | **adopted together or not at all.** `/dev` names `reviewer` and `qa`; if the project customized any one of the three, none is refreshed and the report says which file decides it. The kit's `/dev` beside a project's own older `reviewer.md` would tell the session to spawn a subagent Claude Code never registered; the kit's `reviewer` beside a project's own `/dev` would write a report that project's conductor rejects. Either way the project keeps a whole process that works. Adopting the kit's version of the named file releases the rest on the next run. The group is derived, not listed: a command plus every kit agent whose name it puts in backticks |
| retired files (update.sh) | a command, agent or skill file the kit once shipped and no longer does is **removed**, but only while the target's copy is byte-identical to some version the kit shipped **and** nothing the project keeps refers to it (`installer/retire.py`). The reference check is what makes it safe where a project customized part of the old process: its own `/dev` still reads `agents/conductor.md`, which names the other agents and the skills, so the check follows references to a fixed point. How hard a file is searched depends on what it is, because agents are named by words (`ops`, `builder`) that occur everywhere: roster files (`.claude/commands`, `agents`, `skills`, `rules`) match the bare name; `CLAUDE.md`, `AGENTS.md` and the `.memory/` knowledge docs match the name marked as a name (backticks, bold, "the X agent", `subagent_type`); every other tracked file matches a path or a directory glob. History ledgers (CHANGELOG, STATE, diary, …) are not referrers: they record that a file existed, they do not depend on it. "No longer ships" is read from the kit's HEAD commit, never its working tree, and nothing is retired while the kit has uncommitted template changes. A symlink is never followed or removed. Everything ambiguous is reported `KEPT` with the reason. It runs after the refresh, since a rewritten command no longer mentioning a file is what frees it, and it does not depend on the version stamp, so a file kept today is looked at again on every later run. Before this the updater could add and refresh but never take away |
| hook wiring (update.sh) | **report only, never edit.** `settings.json` is project-owned, so a hook the kit ADDS lands on disk unwired — it never fires and health-check reports `[ERR] wiring drift`. update.sh now diffs delivered modules against the wiring and prints the exact block to paste, taking the event and matcher from `templates/settings.json.template`. Latent since the wiring convention settled; first hit by `artifact_sync` (2026-08-27), the first new hook shipped since |
| `.gitattributes` | append missing `merge=union` lines for the append-only ledgers (`CHANGELOG`, `DOCS-CHANGELOG`, `DECISIONS`, `diary/*`). The docs contract makes every substantive change touch CHANGELOG.md and the file is newest-first, so concurrent branches always insert at the same line and always conflict — a plain merge conflicts too, not just rebase (verified 2026-08-29). Matched on the PATH so a repo that set its own driver keeps it. Deliberately NOT applied to `ISSUES`/`IDEAS`/`VERIFY`: those are `- [ ]`/`- [x]` queues edited in place, where union would silently duplicate a line both sides changed instead of conflicting. Also a `kit-propagate` policy patch, since `install.sh` runs once and every existing repo predates this |
| `kit.json` `artifacts.deploy_command` | **add only when absent**, copied from the profile whose `project` matches the target's. A profile is copied to `kit.json` once at install and is project-owned forever after, so adding the key to profiles fixes new installs and no existing one — which is how the deploy command ended up hand-added to three of six repos. An existing value is kept, *including an explicit `""`*: that is a repo saying "never publish me", and a policy patch must not be louder than the project it patches. A `kit-propagate` policy patch only |
| `CLAUDE.md` | install: seed only if missing. update: **only the text between `<!-- kit:begin NAME -->` and `<!-- kit:end NAME -->` marker lines** is synced from `templates/CLAUDE.md.template` (`installer/kit_blocks.py`); everything else is preserved byte for byte — see *CLAUDE.md kit blocks* below |
| `.claude/kit-version` | stamp |

`installer/update.sh TARGET_DIR` — refreshes **engine + scripts + skills + uncustomized commands and agents + the kit-managed blocks of `CLAUDE.md`**, removes retired files as above, never `.memory/`, `kit.json`, `settings.json`, or the rest of `CLAUDE.md`, and shows what changed.

**CLAUDE.md kit blocks (owner-approved 2026-10-20).** `CLAUDE.md` is project-owned, and until now `update.sh` never touched it — so a policy added to the template reached only *new* installs (2026-10-19: five repos received the `.claude/scratch/` directory but not the rule that tells Claude to use it, and `kit-propagate` has no CLAUDE.md handling of its own). The one exception is a marked block: the template carries `<!-- kit:begin NAME (note) -->` … `<!-- kit:end NAME -->`, and `kit_blocks.py` syncs each block into the target. A block the project lacks is **appended once** after a blank line; a stale one has exactly its begin..end lines replaced (including project edits made *inside* the markers — that is the contract, stated in the begin marker itself); identical is a no-op. Guard rails, all tested and mutation-checked: markers count only as a whole flush-left line, so prose and indented samples that mention one are ignored; a lone, duplicated, reversed or nested marker, or a CRLF file, is `KEPT` — reported, file byte-identical — and never guessed at; a template block containing `{{placeholder}}` is a kit bug that aborts the sync (update.sh warns and carries on, since the engine update is already applied); text is spliced as lines, never through `re.sub`; the write is atomic and goes *through* a symlinked `CLAUDE.md`, preserving mode. Because the file lives outside `.claude/`, `tools/kit-propagate` must stage it: it `git add`s `CLAUDE.md` when tracked, or the rewrite is silently discarded with the worktree (the 2026-08-29 `.gitattributes` trap, reproduced and fixed here). **That script is deployed by copy to `~/.claude/bin/`; the cron job runs the deployed copy, so the change takes effect only after `bootstrap-machine.sh` redeploys it.**

**Wiring changes need the propagation path, not the update path.** Because `update.sh` never rewrites project-owned `settings.json`, a kit change that wires an *existing* hook onto a *new* event reaches installed repos as dead code — the module updates and nothing calls it, and `health-check`'s roster comparison still passes because the hook is wired on its other events. `tools/kit-propagate` closes this with a strictly additive policy patch (append a missing `(event, matcher, hook)` triple; never remove, reorder, or touch a matcher group the template doesn't define), alongside the attribution patch it already applies. When reviewing a change to `settings.json.template`, "does it work on a fresh install" is the wrong question: the installed base is the population that matters.

`scripts/health-check.sh` — kit.json valid + schema-conformant (python3), engine files present + py-compile, settings.json wiring == hook glob (name-token comparison), roster files exist, diary staleness warning >3 days, daemon status, no `_client.py` wiring leaking into `~/.claude/settings.local.json`, and a WARN for any agent file without `name`/`description` frontmatter or any flat `skills/<name>.md` — files that look installed and that Claude Code never loads.

It is **installed into each target** at `.claude/scripts/health-check.sh` and refreshed by `update.sh`, so a repo checks itself against current kit conventions from a cold clone with no kit checkout present (the script is self-contained — it only reads `TARGET_DIR`). Without that refresh path a target keeps whichever copy it was installed with forever: DevContainer sat on a pre-`$CLAUDE_PROJECT_DIR` copy that flagged the kit's own canonical wiring as an ERR, pinning its score at a permanent red 85%.

## 8. The self-improvement loop

```
work session
   │  corrections, surprises, decisions
   ▼
/retro ── distills into ──► .memory/  (GOTCHAS, CONVENTIONS, DECISIONS, references/, auto/)
   │
   │  "which EXISTING repo could use this today?"  ← name it, or it stays put
   ▼
kit promotion ── PR against ecosystem-kit (template/engine/profile change)
   │                └─ owner merges (owner-only rule applies to the kit too)
   ▼
/kit-update in each project ── update.sh ──► every repo inherits the improvement
```

**The promotion bar is a second EXISTING repo, today** (owner rule, 2026-08-01). The test is present-tense and evidence-based — *which existing repo could implement this right now, or already has its own version?* — not *is this universal?* and not *will something want this later?* If you cannot name the repo, it is a guess rather than a promotion. The earlier wording ("true for EVERY project") set the bar too high and would have rejected self-hosted-runner guidance; "could a second repo use this" set it too vague and invited speculation.

**A future need is not a reason to promote.** If a second repo might want it later, leave it where it is and promote it when that repo actually needs it — the same work, done with evidence instead of a prediction. That delay is what keeps a shared kit from accreting artifacts nobody uses and everybody has to read past.

**Existing duplication means the kit is late, not early.** Two repos already solving the same problem separately is proof the promotion is overdue: three forked copies of `split_shell_commands` lived in this engine, only one had learned to extract `$(…)`, and the gap let a push reach a protected branch (2026-08-01). Duplication does not merely risk inconsistency; it changes the economics of fixing anything, because patching one copy *feels* like fixing the bug.

Applicability is not universality: self-hosted-runner guidance serves two of five repos and qualifies because *both of those two run runners today*. Gate a kit artifact by relevance at use time, never by excluding it from the kit. Domain-bound things — a repo's schema, business rules, infrastructure names — stay put.

Roster files each have a drain path so knowledge stays live instead of accreting: `/state` revalidates STATE.md against reality, `/verify` drains VERIFY checkboxes, `/summary` digests ISSUES + IDEAS + VERIFY + CHANGELOG into a top-3 next, `/diary` records the change as it happens (appending to the branch's entry at each decision, not once at the end), and `session_boot` re-surfaces staleness every morning.

## 9. Command, agent, and skill rosters

- **Commands** (`.claude/commands/<name>.md`, each with a `description` so the listing says what it is for): `dev` (the development process: classify, plan, build, independent review, gates, PR; **never merges**), `state`, `verify`, `issues`, `idea`, `decide`, `retro`, `summary`, `diary`, `pr-babysit` (loop: checks + review comments → fix → push; **never merges**), `kit-update`, `security-audit`, `migration-review`.
- **Subagents** (`.claude/agents/<name>.md` with `name` and `description` frontmatter, which is what makes Claude Code register them): `reviewer` and `qa`. Both are read-only (`disallowedTools: [Edit, Write, NotebookEdit]`) and both exist for one reason: to look at a change in a context that has not seen the author's reasoning.
- **Skills** (`.claude/skills/<name>/SKILL.md`): `fix-test-failures`, loaded by its description when a run fails widely.

**Why the roster is this small (2026-12-02).** It used to be six agents and seven skills: a conductor that classified by keyword scan and file count, then passed work down a pipeline of architect, builder, reviewer, qa and ops, with handoff templates, self-check tables and a points-based risk score between them. That was written for models that needed the scaffolding and for team tooling that has since changed, and two facts made it worth less than it looked. None of the six agent files had `name`/`description` frontmatter, so Claude Code never registered one as a subagent; they worked only because the conductor's prompt said to paste each file into a spawn prompt. And the seven skills were flat `skills/<name>.md` files, which Claude Code does not discover as skills at all. Three questions decided what stayed:

1. *Could the model work this out by reading the repo, and would it?* How to plan a feature, trace a comparable one, order files by dependency or write a commit message: yes. That text went. Which gates a level requires, where the ledgers are and that the owner alone merges: no. That text stayed, in `/dev`.
2. *Is it a rule, or advice?* Rules are hooks (branch names, protected merges, the docs contract, secrets). A prompt that restates what a hook enforces is a second copy that can drift.
3. *Does a separate agent see something the session cannot?* Only where its ignorance is the point. An architect or a builder subagent starts without the conversation and has to be told everything the session already knows; plan mode and the session itself do that work better. A reviewer's fresh context is the thing being bought: the author's tests cover what the author thought of. That is why two subagents survive and four do not.

`/security-audit` and `/migration-review` were also rewritten: both told the model to read reference files and an agent the kit had never shipped, and both assumed one project's stack. A test now fails if any template names a `.claude/` or `.memory/references/` file an install would not create.

## 10. Profiles at a glance

| Profile | Stack | merge_is_deploy | Notable |
|---------|-------|-----------------|---------|
| mylantite | laravel-react | **true** | G1–G7 gates via `docker exec mylantite_app`; TS-enum drift check; rich domain_map; auth/billing/exam ⇒ critical |
| grade5 | cloudflare-worker | **true** (portal) | partnership repo, knowledge in-repo by owner directive; marketing site has NO build step by rule |
| meritick | laravel-livewire | false | keeps `feat` branch type (existing history); Pest sqlite-fast + postgres-parity |
| homelab | ha-docs | false | `master` protected; `make lint-md`; source = MCP config mutations + dashboard YAML; tdd/logging off |
| devcontainer | infra-harness | false | clone-in hosting harness (containers + nginx vhost per project); gates = config validity + runtime health |

The "Notable" column is a paraphrase — each profile's `_note` field in `profiles/*.json` is the SSOT for these descriptions; update it there first.

## 11. Machine layer

Repo-level guardrails cannot stop a push issued outside any repo, so a thin machine layer — versioned in `tools/`, deployed per machine by `tools/bootstrap-machine.sh` — backs them up:

| Piece | Deployed to | Role |
|-------|-------------|------|
| deny permissions | `~/.claude/settings.local.json` | `git push` / `git config` / `git clean` and GitHub MCP merge tools denied machine-wide |
| `safe-push` | `~/.claude/bin` | the only allowed push path — refuses updates to an existing remote default branch, force pushes, and deletions; feature branches and first-publish allowed |
| `guard_protected_branch.py` | `~/.claude/hooks-machine` | PreToolUse guard wired against `mcp__github__*` tools in the machine settings |
| `gh` (GitHub CLI) | `~/.local/bin` | not kit-shipped, but a machine-layer **prerequisite**: the fallback path for PR and issue work when the GitHub MCP server is not connected. Without it a session that needs to open a PR has neither route. `bootstrap-machine.sh` carries the no-sudo install step and `verify_gh`. Authenticated ONCE with `gh auth login --with-token < ~/.secrets/github-pat` — the same PAT the other tools read, so no new credential is minted (only the interactive flow does that); the token is then also held in `~/.config/gh/hosts.yml` at 0600, so rotation touches both files. `verify_gh` runs `gh auth status` with `GH_TOKEN`/`GITHUB_TOKEN` unset, testing the PERSISTED credential rather than the caller's shell — presence is not usefulness, and an installed-but-unauthenticated `gh` strands the first session needing a PR |
| `mcp-audit` | `~/.claude/bin` | read-only report of MCP servers with zero tool calls across the registered repos. Machine-scope by nature: `~/.mcp.json` is an ANCESTOR project-scope file, so with `enableAllProjectMcpServers` every server it names activates in every repo below it — on 2026-08-27 all five repos carried the same eight unused servers. Reports only; disabling is per-repo (`disabledMcpjsonServers`) and stays a human call |
| `vault-sync` | `~/.claude/bin` | keeps a read-only copy of every registered repo's docs in the Obsidian vault named by `~/.claude/vault-dir` (no file → no-op). Copies tracked `*.md` from `origin/HEAD`, never the working tree, to `<vault>/Projects/<repo dir>/Repo/`; `.memory/` becomes `memory/` because Obsidian ignores dot-folders, and other dot-dirs, `.memory/{auto,cache,scratchpad}`, `vendor/` and `node_modules/` are skipped. A manifest in `~/.claude/vault-sync/` records what was written, so a file edited in the vault is moved to that project's `Inbox/` (with a note naming its source) before the copy is restored: no vault edit is ever overwritten. `vault-sync adopt-memory <repo dir>|all` points a repo's `autoMemoryDirectory` at `<vault>/Projects/<repo dir>/Claude memory/` and copies the notes there, deleting only untracked originals it has verified byte for byte. `session_boot` prints the project's vault folder and its waiting Inbox notes |
| repo registry | `~/.claude/repo-registry` | one checkout path per line; the shared roster both cron tools read (`pr-comment-poller register <path>` manages it) |
| `memory-rotate` | `~/.claude/bin` | moves old ledger entries out of a repo's `.memory/` roster into the tracked `.memory/archive/<FILE>-<year>.md`, verbatim and newest first: CHANGELOG/DOCS-CHANGELOG entries that open with a date and mention none newer than `changelog_days`, checked ISSUES/IDEAS/VERIFY entries whose newest date is older than `closed_days`, and all but the newest `state_sections` sections of STATE.md that open with a date. It prefers leaving an entry to moving it: a file under `min_kb`, an entry with no date or with any recent one, a section whose title merely mentions a date, a finished step of work that is still open, and DECISIONS/GOTCHAS/CONVENTIONS are never touched; a file with an unclosed code fence or HTML comment is reported and left whole, because one stray fence would otherwise make the rest of the file a single entry. Each run checks that kept + archived is exactly the original lines before it writes. Configured by `memory_rotation` in `kit.json`. It is mechanical on purpose: which history to keep is a rule, so no model is asked to judge it. Run by `weekly-hygiene`; `memory-rotate --dry-run <repo>` shows what would move |
| cron | user crontab | `weekly-hygiene` (Mon 06:07 — headless `.memory/` drain loops, doc-only; never touches the default branch or the live checkout — see below) and `pr-comment-poller` (every 15 min, 07–23h — headless `claude -p` run when new owner comments land on an open PR), plus `vault-sync` (hourly at :41) |

**`weekly-hygiene` works in a throwaway worktree.** For each registered repo it fetches, cuts `chore/hygiene-<date>` from `origin/<default>` into `~/worktrees/hygiene-<repo>`, runs `memory-rotate` and commits the result, then runs the headless model there with the live checkout passed as `--add-dir` for checks that need untracked or running state (read-only by instruction in the prompt, not by enforcement). It commits anything the model left uncommitted (never `.memory/cache`), pushes with `safe-push`, opens the PR and removes the worktree and the local branch. If an earlier hygiene branch has an **open PR** it adds the week's commit there rather than opening a second one; a branch merely left on origin after a merge is not reused. If a push fails the commit stays on the local branch and a rerun the same day retries it.

It used to cut the branch inside the owner's checkout, which required that checkout to be on its default branch with a clean `.memory/`. From 2026-09-07 to 2026-11-30, 62 of 83 repo-runs were skipped for one of those two reasons and 9 produced a PR; four more parked the checkout on the hygiene branch with an uncommitted diary, which then blocked every later week. A maintenance job that needs the workspace idle does not run on a workspace that is in use, and its cron log said only `[skip]`.

Auth is checked once, before any repo is touched: a revoked stored token was reported as `[ok] nothing to commit` for four weeks in November 2026. A rejected `~/.secrets/claude-oauth-token` falls back to the interactive login with a `[WARN]`; if neither authenticates the run exits 2 with `[FAIL] auth`. A crash that committed nothing is `[FAIL]`, and the script exits 1 when any repo failed.

`bootstrap-machine.sh` is idempotent and rebuilds all of the above from the kit checkout in one run; its manual steps (SSH key, PAT, Claude login, repo registration) each run a confirm → verify → retry loop, so a fresh machine converges in a single pass. Re-run it after a kit update to refresh the deployed tools.
