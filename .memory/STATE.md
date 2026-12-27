# STATE — ecosystem-kit

Last validated: 2026-12-28

## What this repo is

Single source of truth for the Claude SDLC ecosystem that gets installed BY COPY
into every project repo. Registered targets (machine registry
`~/.claude/repo-registry`, read live this run — eight lines):
`/home/ubuntu/DevContainer` and its NESTED checkouts
`DevContainer/{mylantite,grade5,meritick,percale,ticketyboo}`, plus
`/home/ubuntu/homeassistant` (homelab profile), **plus this repo itself**
(`/home/ubuntu/ecosystem-kit`). That is seven installed project repos and the
kit's own line. `/home/ubuntu/grade5` is only a convenience symlink into
DevContainer, not a second install. `kit-propagate` explicitly skips its own
path when walking the registry, so self-registration never triggers a
kit-into-itself update PR — but `pr-comment-poller`, `pr-rebase`,
`prune-stale-branches`, `vault-sync` and `weekly-hygiene` carry no such skip, so
those act on this repo directly too.
Machinery lands in `<repo>/.claude/`, knowledge lives in `<repo>/.memory/`.
Projects are differentiated ONLY by a per-project profile (`profiles/*.json`
copied to `.claude/kit.json`, project-owned thereafter). The ecosystem is
always loaded at session start via the `session_boot` SessionStart hook,
regardless of task.

## Layout

- `engine/hooks/` — Python hook engine (stdlib only) + `tests/` (unittest; never installed)
- `templates/` — settings.json, settings.local.json, CLAUDE.md (with kit-owned
  marked blocks), gitignore snippet, memory roster templates, 13 commands,
  2 agents (`qa`, `reviewer`), 1 skill directory (`fix-test-failures/SKILL.md`),
  contexts README, references
- `profiles/` — mylantite, grade5, meritick, homelab, devcontainer, percale,
  ticketyboo (the seven installable profiles) plus `ecosystem-kit.json` (this
  repo's own, wired at `engine/hooks/` with no copy)
- `installer/` — `install.sh TARGET_DIR PROFILE` (full install, idempotent, never
  clobbers knowledge), `update.sh TARGET_DIR` (engine + skills + commands/agents
  that are still unmodified + CLAUDE.md kit blocks; retires what the kit dropped),
  `kit_blocks.py`, `retire.py`
- `scripts/health-check.sh [TARGET_DIR]` — generic v2 health check for any installed repo
- `tools/` — machine-layer automation, deployed to `~/.claude/bin` +
  `~/.claude/hooks-machine` by `bootstrap-machine.sh`: safe-push, weekly-hygiene,
  memory-rotate, pr-comment-poller, pr-thread, pr-rebase, kit-propagate,
  prune-stale-branches, vault-sync, deploy-artifacts, mcp-audit,
  start-remote-sessions.sh, guard_protected_branch.py, plus the boot-automation
  set (`ecosystem-boot*`, `ecosystem-apt-upgrade.sh`, `install-boot-automation.sh`)
- `docs/` — `ARCHITECTURE.md`, `BOOT-AUTOMATION.md`, `artifacts/`
- `.memory/` — the kit's own dog-food memory (this file)

## Current state

- **Source is unchanged since the last validation.** `main` and `origin/main` are
  at `e2eb931`; the two commits since `ff60abf` (the kit commit STATE was last
  written against) touch only `.memory/` — the 2026-12-21 hygiene commit and the
  rotation into `archive/CHANGELOG-2026.md`. So every structural count carries
  over, re-read this run: 13 hook modules / 17 wirings in 4 events, 13 commands,
  2 agents (`qa`, `reviewer`), 1 skill directory, 8 files in `profiles/` (the
  seven installable plus `ecosystem-kit.json`). No open PR on the kit repo.
- **Rollout (read live this run).** Stamps below are what `kit-propagate` reads
  — each repo's `origin` default branch, identical to last week:
  mylantite, meritick, percale, homeassistant `5fd7bb7` (2026-12-03);
  DevContainer `8a52419` (2026-12-02); ticketyboo installed `5fd7bb7`
  (2026-12-16); **grade5 `07d4731` (2026-10-29)**. DevContainer and grade5 are
  behind on installed files; the other five are current for every one (the kit
  commits after `5fd7bb7` — the ticketyboo profile and `.memory/` only — change
  no installed file).
  **grade5 and DevContainer still receive no updates at all** — ISSUES
  2026-12-21: `kit-propagate` treats a merged PR's undeleted
  `chore/kit-update-*` branch as a pending update. Today's 06:37 run skipped
  both again; the log (undated) now holds 59 skip lines for grade5 and 26 for
  DevContainer, and `gh pr list --head <branch> --state all` finds exactly one
  PR for each branch, MERGED (grade5 #27, DevContainer #43). Live checkouts have
  caught up since last week: DevContainer, mylantite, grade5 and meritick sit on
  `main`, 0 behind / 0 ahead; ticketyboo is a detached HEAD at origin/main.
  **percale** is on `docs/business-definition` (25 ahead of / 34 behind main) and
  its working tree still stamps `d7e83b5` (2026-10-21), against `5fd7bb7` on
  origin; **homeassistant** is on `feature/family-login` (13 ahead of / 1 behind
  master, with 19 uncommitted `.memory/` paths of the owner's). A `kit-version`
  read from a working tree can therefore be older than what propagate sees.
- **The rebuilt roster has reached the installs but not been adopted — no
  movement in 26 days.** Read from each default branch this run: DevContainer,
  mylantite, grade5, meritick, percale and homeassistant still carry the four
  retired agents (`conductor`, `architect`, `builder`, `ops`), the flat skills and
  `.memory/references/team-member-protocol.md`; only ticketyboo (installed
  after) is clean. `update.sh` keeps the agents while that protocol file refers
  to them, so nothing retires until each repo deletes it (ISSUES 2026-12-02).
  `health-check.sh` WARNs in all six until then.
- **Engine unittest suite 418/418 green in 31 s** (run with
  `GIT_CEILING_DIRECTORIES` and `TMPDIR` both inside scratch — GOTCHAS
  2026-12-21; the unfenced `NonGitTest` failure is not re-run, since no test or
  engine file changed). This repo's own `.claude/settings.json`: the glob and the
  wiring agree. Self health-check on this worktree: 20 OK, 1 WARN
  (`settings.local.json` is per-checkout, absent in a fresh worktree), 0 ERR —
  but its "newest diary entry is 0 day(s) old" line is meaningless here: it reads
  file mtime, which is checkout time in any fresh worktree (ISSUES 2026-12-28).
- **Installer rehearsed end to end this run** against scratch git repos with all
  seven profiles, same result as last week: 13 hook modules, 13 commands, 2
  agents, 1 skill dir, no `tests/` dir, re-install byte-identical, `update.sh`
  right after an install changes only the `kit-version` stamp line (0 new / 0
  updated / 36 unchanged / 0 retired / 0 kept), health-check 20 OK / 2 WARN /
  0 ERR on each. Health-check drift detection also fired on a probe module that
  was on disk and not wired: exit 1, module named.
- **Machine layer, `crontab -l` read live — unchanged.** Kit jobs: weekly-hygiene
  (Mon 06:07), pr-comment-poller (`*/15` 07-23), kit-propagate (06:37 daily),
  pr-rebase (:17 at 08/12/16/20), prune-stale-branches (06:52), vault-sync
  (hourly :41); plus an unrelated DevContainer cert-sync at 06:18. Every file in
  `~/.claude/bin/` (12 tools) and `~/.claude/hooks-machine/` is byte-identical to
  `tools/` here (`cmp`), deployed 2026-12-05. The deployed-only logs are
  undated except weekly-hygiene's (ISSUES 2026-12-28). `pr-comment-poller`'s log
  holds 381 "no token file at ~/.secrets/github-pat" lines, but its mtime is
  2026-07-29 18:30 and the token file dates from 18:32 that day — they are stale,
  not current (GOTCHAS 2026-12-28).
- **weekly-hygiene is healthy again.** 2026-12-07 and 12-14 logged
  `[FAIL] auth: headless claude cannot authenticate — no repo was touched`;
  2026-12-21 ran for all eight registry lines and all eight PRs were merged within
  hours; 2026-12-28 started 06:07 and had opened PRs for DevContainer #50,
  mylantite #394, grade5 #29, meritick #29, percale #11 and homeassistant #71 when
  read (this repo is this run; ticketyboo comes after). The token file is still
  the one from 2026-12-02. No `.memory/` file in any live checkout was modified
  after 06:00 today, so no hygiene write into a live checkout (two weeks of data).
- **Hook daemons still leak one per hygiene worktree.** 19 `_daemon.py` processes
  were alive when read: 4 for live checkouts (mylantite, homeassistant,
  ticketyboo, this repo), 2 for this run's worktree path (one is last Monday's
  worktree of the same name), and **13 for hygiene worktrees that no longer
  exist** (six repos x two Mondays, plus ticketyboo's from 12-21). One per registry
  line every Monday, none ever exits (ISSUES 2026-08-01, updated). This run adds
  its own when the worktree is removed.
- **Git and leftovers.** The live checkout `/home/ubuntu/ecosystem-kit` is on
  `main`, 0 ahead / 0 behind, with the owner's untracked `.memory/auto/*` files
  and `.memory/diary/2026-10-20-main.md`. Two further worktrees belong to the
  owner: `.claude/scratch/obsidian-vault` (`feat/obsidian-vault`) and
  `~/worktrees/kit-native-agents` (`feature/native-commands-agents`). Both
  branches, and `origin/chore/scratch-in-repo`, are fully in `main` — `git cherry`
  marks every commit `-`, and their PRs (#53, #59, #47) merged on 2026-10-28,
  2026-12-01 and 2026-10-19 — yet both local branches and two remote branches
  (`chore/scratch-in-repo`, `feat/obsidian-vault`) are still there. Owner's
  call; nothing here depends on them. Two untracked hygiene diaries are still
  stranded in live checkouts (grade5 `2026-10-12`, meritick `2026-09-28`).

## Invariants

- Install is copy-only — no symlinks, ever.
- `update.sh` never touches `.memory/` or `.claude/kit.json`; it rewrites only
  the marked kit blocks inside `CLAUDE.md`.
- Installer seeds `.memory/` roster only where missing; re-running is always safe.
- Claude never merges or writes to main/master anywhere — owner merges.
- Engine is stdlib-only Python; all shell JSON work goes through python3 (no jq).
- Scratch lives in `.claude/scratch/`, never `/tmp`.
