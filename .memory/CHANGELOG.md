# CHANGELOG — ecosystem-kit

- 2026-12-16 — **`profiles/ticketyboo.json` added — a seventh installed repo.**
  Laravel with a Blade website and a React CRM. Its gates carry the repo's NDIS
  and privacy rules.
- 2026-12-02 — The agent and skill roster is rebuilt for how Claude Code loads
  them now. `/dev` is the development process itself (it no longer reads a
  conductor file); `reviewer` and `qa` are real subagents with `name` and
  `description` frontmatter; `fix-test-failures` is a real skill at
  `skills/fix-test-failures/SKILL.md`. Retired: the `conductor`, `architect`,
  `builder` and `ops` agent files, the six flat skills (`adaptive-ceremony`,
  `devils-advocate`, `discovery`, `handoff`, `planning`, `self-check`) and
  `references/team-member-protocol.md`.
- 2026-12-02 — `/security-audit` and `/migration-review` are rewritten to work
  in any repo. Both pointed at reference files and an agent the kit never
  shipped, and assumed Laravel. All thirteen commands now carry a
  `description`.
- 2026-12-02 — `update.sh` removes a command, agent or skill the kit has
  retired, but only while the installed copy is unmodified and nothing the
  project keeps refers to it (`installer/retire.py`). Skills install and
  refresh as directories.
- 2026-12-02 — `update.sh` decides "unmodified" against every version the kit
  has shipped at a path, not the one commit in `kit-version`. Files that had
  fallen a version behind were being reported as customized indefinitely.
- 2026-12-02 — `update.sh` adopts a command and the kit agents it names
  together or not at all: a project that customized `/dev`, `reviewer` or `qa`
  keeps all three as they are.
- 2026-12-02 — `health-check.sh` warns about agent files without
  `name`/`description` frontmatter and flat `skills/<name>.md` files, neither
  of which Claude Code loads.
- 2026-12-02 — `weekly-hygiene` and `pr-comment-poller` take the token out of
  whatever `~/.secrets/claude-oauth-token` holds, so a file written with
  `claude setup-token > file` (the whole interactive screen) still works. A
  file with no recognisable token falls back to the interactive login with a
  warning.
- 2026-12-01 — `weekly-hygiene` works in a throwaway worktree cut from
  `origin/<default>`, never in the live checkout, so a checkout that is dirty
  or on a feature branch no longer stops the run (62 of 83 repo-runs were
  skipped for that between 2026-09-07 and 2026-11-30). It checks headless auth
  before touching any repo, falls back from a rejected stored token to the
  interactive login, commits what the model leaves uncommitted, adds to an
  unmerged earlier hygiene PR instead of opening a second, and exits non-zero
  on failure.
- 2026-12-01 — New `tools/memory-rotate`: old CHANGELOG/DOCS-CHANGELOG
  entries, long-closed ISSUES/IDEAS/VERIFY entries and all but the newest two
  dated STATE sections move verbatim to `.memory/archive/<FILE>-<year>.md`.
  Run by `weekly-hygiene`, configured by the new `memory_rotation` key.
  DECISIONS, GOTCHAS and CONVENTIONS are never rotated.
- 2026-12-01 — `session_boot` lists an always-load file larger than
  `always_load_max_kb` (new key, default 24) by section with line numbers
  instead of asking for it to be read whole.
- 2026-12-01 — `guard_post_test` prints only when a test run failed, and
  `docs_contract` prints its source-edit reminder once per pending obligation
  instead of on every edit. `guard_post_test` also now recognises failing
  Vitest, Playwright and Pest summaries it used to read as PASS (counts in a
  different order, or with `risky`/`skipped` between them).
- 2026-12-01 — `_client.py` records every hook call in
  `.memory/cache/hook-stats.jsonl`; `_client.py --stats [days]` summarises it.
- 2026-11-01 — `bootstrap-machine.sh`'s GitHub SSH step passes for a key
  GitHub accepts. GitHub answers `ssh -T` with exit 1 even then, and the
  script's `pipefail` carried that exit through the pipe into `grep`, so the
  step has failed on every machine since the bootstrap was written (`e9798ef`):
  a headless run warned, and an interactive one asked for the step again until
  it was skipped. The check now tests the greeting alone.
- 2026-10-31 — A blocking hook that cannot start now fails closed. A syntax
  error or an exception at import kills the hook before its own guard runs, and
  the daemon cannot load it either, so the client ran the file directly and
  passed its exit 1 through. Claude Code reads exit 1 as a non-blocking error,
  so a broken `secret_scanner` let every Write through. `_client.py` now exits 2
  when a blocking hook exits with anything but 0 or 2; an advisory hook still
  exits 1 with its error on stderr. The fail-open/fail-closed VERIFY row's first
  behavioural pass found it.
- 2026-10-31 — `prune-stale-branches` deletes a squash-merged branch only when
  a merged PR from it carried its tip: the tip is that PR's head commit or an
  ancestor of it. The job used to read the branch's upstream instead, which was
  wrong both ways. A branch made from `origin/main` keeps that upstream, so
  after a squash merge it read "ahead" for good, and `chore/bootstrap-drop-unwedge`
  was kept from 2026-10-23 to 10-31. Once a merged branch's remote was deleted,
  its upstream read "[gone]", so a commit made after the merge was deleted with
  it. Three tests hold both cases.
- 2026-10-30 — Each block in `templates/CLAUDE.md.template` keeps a blank line
  just inside both markers. Prettier puts one there, so an update that inserted
  the scratch or vault block failed the format check of a project that runs
  Prettier on CLAUDE.md (mylantite's CI lint). A `ShippedTemplateTest` case
  holds every block to it.
- 2026-10-30 — `secret_scanner` no longer blocks psql's variable interpolation.
  `PASSWORD :'app_pass'` reads a psql variable, but the password and generic
  secret patterns took its colon for an assignment, so a DB-role bootstrap script
  that held no secret could not be written (mylantite, 2026-10-21). An assignment
  is now `=`, or a colon attached to the key; a colon set apart from the key and
  touching the quote is psql's. `password: 'x'`, `password:'x'` and
  `password : 'x'` still block.
- 2026-10-23 — `bootstrap-machine.sh` no longer lists `unwedge-hooks.py`. The
  file was never in `tools/`, so every bootstrap run printed a "not in this kit
  checkout" warning for it.
- 2026-10-23 — **Project knowledge is readable and editable in the Obsidian vault.**
  New `tools/vault-sync` (hourly cron, deployed by `bootstrap-machine.sh`) copies
  every registered repo's tracked docs and `.memory/` from its default branch to
  `<vault>/Projects/<repo dir>/Repo/`, moves any vault edit to that project's
  `Inbox/` before restoring the copy, and with `adopt-memory` moves Claude's auto
  memory to `Projects/<repo dir>/Claude memory/`. `session_boot` prints the vault
  folder and waiting Inbox notes. New managed CLAUDE.md block `vault` tells every
  repo's sessions how the folders work. 15 new tests.
- 2026-10-20 — **The kit may now rewrite marked blocks inside a project's
  `CLAUDE.md`** (owner-approved), so a kit-wide policy reaches installed repos
  and not only new installs. New `installer/kit_blocks.py`: text between
  `<!-- kit:begin NAME -->` and `<!-- kit:end NAME -->` lines is synced from
  `templates/CLAUDE.md.template`; a missing block is appended once; everything
  outside the markers is preserved byte for byte; lone/duplicate/reversed/nested
  markers and CRLF files are `KEPT` and reported, never guessed at; writes are
  atomic and go through a symlinked CLAUDE.md. `update.sh` runs it (a failure
  warns, never aborts) and its "never touches CLAUDE.md" header/summary are
  corrected; `tools/kit-propagate` now stages a tracked `CLAUDE.md` (without it
  the rewrite is silently discarded with the worktree — reproduced). The
  scratch rule in the template is the first block. 30 new tests; 18 mutants
  killed against a passing baseline. Proven end to end on a simulated pre-block
  install: only an append, zero original bytes touched, second run a no-op,
  in-block tampering reverted, outside edits preserved, broken marker KEPT.
  **Needs the owner:** redeploy `kit-propagate` (`bootstrap-machine.sh`) — the
  cron runs the deployed copy (ISSUES).

- 2026-10-20 — **`guard_dangerous_commands` exempts `rm -rf` of literal paths
  under `.claude/scratch/`** (owner-approved), so the "delete your scratch" rule
  is followable. New `scratch_cleanup_only(command, cwd)`: the WHOLE command line
  must be nothing but `rm` of paths over the alphabet `[A-Za-z0-9_./-]`, each
  resolving (symlinks followed) strictly inside `<root>/.claude/scratch/`; no
  `..`, no scratch root, no globs/quotes/variables/redirects, no other command
  on the line (a symlink created earlier in the same line cannot redirect the
  removal), and an internal error loses the exemption. Only the filesystem
  patterns are skipped. 29 new tests (`test_guard_scratch_rm.py`); 15 mutants
  of the predicate are each killed against a passing baseline. Live-checked on
  a real scratch directory. Unmodified-guard gap logged: `rm -r -f` and other
  split/long flag spellings are not blocked (ISSUES).

- 2026-10-19 — **Scratch work moves from `/tmp` into the repo: `.claude/scratch/`.**
  New `_constants.is_scratch_path` (single predicate); `docs_contract` and
  `tdd_gate` skip scratch, `tdd_gate` before its test-file check so a scratch
  `test_*.py` cannot unlock source edits. `install.sh`/`update.sh` seed a
  self-ignoring `.claude/scratch/.gitignore`; `health-check.sh` WARNs when it is
  missing. The rule ships in `templates/CLAUDE.md.template` (new section) and in
  this repo's `CLAUDE.md`. `fix-test-failures` skill no longer writes
  `/tmp/test-failures.txt` (and its `2>&1 > file` redirect, which captured only
  stdout, is now `> file 2>&1`). `artifact_sync` wording no longer claims the
  source is "wiped when the session ends". 11 new tests
  (`test_scratch_exemption.py`); 4 mutants of the predicate each fail at least
  one. Installer round-trip proven by installing into
  `.claude/scratch/g2-install`, removing the dir, and restoring it with
  `update.sh`.
- 2026-10-20 — **Boot automation re-pointed from WSL to native Ubuntu** (the
  machine's OS changed; nothing of the old chain was installed on the new one).
  The whole Windows side is gone — Task Scheduler at-logon trigger, the
  `wsl.exe … sleep infinity` keepalive, the `/etc/wsl.conf` check — because
  systemd is PID 1 from power-on and the unit fires at every boot with no login.
  `wsl-apt-upgrade.sh` / `wsl-boot-orchestrator.sh` renamed
  `ecosystem-apt-upgrade.sh` / `ecosystem-boot-orchestrator.sh` (the prefix was
  false; log and stamp files follow); behavior unchanged. The apt script drops
  the "WSL kernel is Microsoft-supplied" premise: on native Ubuntu it overlaps
  `unattended-upgrades`, can install a new kernel, and never reboots (documented,
  opt-out = delete the deployed script). `install-boot-automation.sh` checks
  systemd is PID 1, warns under WSL, runs `systemd-analyze verify` on the
  installed unit, and prints a reboot-based test instead of the Windows steps.
  `bootstrap-machine.sh` step text and `docs/BOOT-AUTOMATION.md` rewritten; the
  WSL recipe is kept in history (commit 292b926) with a pointer. Verified
  without root: exec bits, `bash -n`, `systemd-analyze verify` on the unit,
  apt `--dry-run`, and the launcher's `--check` against the real registry
  (7 repos resolved) with a tmux shim. **NOT verified live** — needs sudo and a
  reboot, both owner-only. Found: `DevContainer/grade5` is untrusted by path.

- 2026-10-14 — **`artifact_sync` no longer writes the mirror into a checkout
  that has a protected branch checked out.** The hook's root is the checkout
  whose `.claude/` the session loaded, so a session rooted at main mirrored
  into main's working tree as uncommitted edits to tracked files, which made
  the next `git pull` refuse. `main()` now returns before any write on a
  protected branch with `mirror NOT written; publish from a worktree-rooted
  session or commit the mirror in a PR`, plus the scratchpad source path.
  Unknown branch, detached HEAD and projects without `protected_branches` are
  unchanged. `ProtectedCheckoutTest` (7 cases, three mutants killed).

- 2026-09-26 — **`docs_contract`'s pending-flag ledger is now one file per
  session (`.memory/cache/pending/<session_id>.json`), not one shared
  `.memory/cache/pending.json` per checkout.** Two sessions on the same
  working tree — a builder and a reviewer, or two implementers working
  parallel packages — no longer see each other's flags: session B's Stop
  never blocks on a source edit session A made but hasn't documented yet.
  `handle_post_tool`/`handle_stop`/`handle_pre_commit` all key off
  `payload["session_id"]` (the idiom `tdd_gate.py` and `context_attach.py`
  already use); the CLI `flag`/`set-flag` path (`/decide`, `/idea`) reads
  `CLAUDE_CODE_SESSION_ID` instead, since it has no hook payload. Reported
  from mylantite: a reviewer session hit the shared-ledger block on every
  tick while a separate implementing session's own green phase ran.
  An event with no session id (payload or CLI) records and checks nothing,
  rather than sharing a `default` ledger that would recreate the cross-session
  block; a satisfied Stop deletes its session file; the old shared
  `pending.json` is removed on the first write. Three tests cover these
  (`test_a_payload_without_session_id_neither_flags_nor_blocks`,
  `test_a_satisfied_stop_removes_its_session_ledger`,
  `test_the_shared_checkout_ledger_is_removed`), red first; the suite is
  214/214 locally (the kit has no CI).
