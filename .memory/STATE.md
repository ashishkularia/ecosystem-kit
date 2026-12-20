# STATE — ecosystem-kit

Last validated: 2026-12-21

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

- **Rollout (read live this run).** Stamps below are what `kit-propagate` reads
  — each repo's `origin` default branch:
  mylantite, meritick, percale, homeassistant `5fd7bb7` (2026-12-03);
  DevContainer `8a52419` (2026-12-02); ticketyboo installed `5fd7bb7`
  (2026-12-16); **grade5 `07d4731` (2026-10-29)**. The kit's `main` is at
  `ff60abf`, so the last four are behind it; the first four are current for
  everything but the ticketyboo profile commit, which changes no installed file.
  **grade5 and DevContainer are not receiving updates at all** — see ISSUES
  2026-12-21: `kit-propagate` treats a merged PR's undeleted
  `chore/kit-update-*` branch as a pending update. Live checkouts lag their
  origin (DevContainer 3, mylantite 2, grade5 3, meritick 8 commits behind; percale
  and homeassistant sit on feature branches), so a `kit-version` read from a
  working tree can be older than what propagate sees.
- **The rebuilt roster has reached the installs but not been adopted.** All six
  repos installed before 2026-12-02 still carry the four retired agents
  (`conductor`, `architect`, `builder`, `ops`), the flat skills and
  `.memory/references/team-member-protocol.md` on their default branch; only
  ticketyboo (installed after) is clean. `update.sh` keeps the agents while
  that protocol file refers to them, so nothing retires until each repo deletes
  it (ISSUES 2026-12-02). `health-check.sh` WARNs in all six until then.
- **Engine unittest suite 418/418 green** (was 210 on 2026-08-31). Caveat: run it
  with `GIT_CEILING_DIRECTORIES` set to the temp dir when `TMPDIR` sits inside
  a git checkout, or `NonGitTest` fails (GOTCHAS 2026-12-21). 13 hook modules /
  17 wirings in 4 events in this repo's own `.claude/settings.json`; the glob and
  the wiring agree (health-check parity OK). Self health-check: 20 OK, 1 WARN
  (`settings.local.json` is per-checkout, absent in a fresh worktree), 0 ERR.
- **Installer rehearsed end to end this run** against scratch git repos with all
  seven profiles: 13 hook modules, 13 commands, 2 agents, 1 skill dir installed,
  no `tests/` dir, re-install byte-identical, `update.sh` right after an install
  changes only the `kit-version` stamp line (0 new / 0 updated / 36 unchanged /
  0 retired / 0 kept), health-check 0 ERR.
- **Machine layer, `crontab -l` read live.** Kit jobs: weekly-hygiene (Mon 06:07),
  pr-comment-poller (`*/15` 07-23), kit-propagate (06:37 daily), pr-rebase
  (:17 at 08/12/16/20), prune-stale-branches (06:52), **vault-sync (hourly :41,
  new since 08-31)**; plus an unrelated DevContainer cert-sync at 06:18. Every
  file in `~/.claude/bin/` (12 tools) and `~/.claude/hooks-machine/` is
  **byte-identical to `tools/`** here, deployed 2026-12-05 — so the two
  "redeploy after merge" owner actions in ISSUES are done.
- **weekly-hygiene lost two Mondays.** 2026-12-07 and 2026-12-14 logged
  `[FAIL] auth: headless claude cannot authenticate — no repo was touched`;
  2026-12-21 ran and had opened PRs in DevContainer, mylantite, grade5,
  meritick, percale and homeassistant when read (ticketyboo and this repo come
  last in the registry). The token file is unchanged since 2026-12-02 (ISSUES
  2026-12-21).
- **Hook daemons leak one per hygiene worktree.** This morning's run left six
  `_daemon.py` processes alive for worktrees that no longer exist; this run's
  worktree will make seven when it is removed (ISSUES 2026-08-01, updated).
- Git: `main` and `origin/main` at `ff60abf`; the live checkout is on `main`,
  0 ahead / 0 behind, with the owner's untracked `.memory/auto/*` files.
  `chore/hygiene-2026-12-21` is cut from it. 37 commits since the last
  validation (2026-08-31): `docs_contract` per-session ledger, kit-managed
  `CLAUDE.md` blocks, the scratch-in-repo rule and its `rm` exemption, native
  Ubuntu boot automation, the Obsidian vault sync, fail-closed blocking hooks,
  `prune-stale-branches` squash-merge fix, usage-driven optimisation
  (`memory-rotate`, hook stats, worktree-based hygiene), the rebuilt
  command/agent/skill roster with retire logic, and the ticketyboo profile.

## Invariants

- Install is copy-only — no symlinks, ever.
- `update.sh` never touches `.memory/` or `.claude/kit.json`; it rewrites only
  the marked kit blocks inside `CLAUDE.md`.
- Installer seeds `.memory/` roster only where missing; re-running is always safe.
- Claude never merges or writes to main/master anywhere — owner merges.
- Engine is stdlib-only Python; all shell JSON work goes through python3 (no jq).
- Scratch lives in `.claude/scratch/`, never `/tmp`.
