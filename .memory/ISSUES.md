# ISSUES — ecosystem-kit

Format: `- [ ] YYYY-MM-DD — description (context)`

- [ ] 2026-12-28 — The machine-layer cron logs carry no timestamps, so a line
      cannot be placed in time. Only `weekly-hygiene` writes dated headers
      (`=== weekly-hygiene <date> ===`); the tails of `kit-propagate-cron.log`,
      `pr-rebase-cron.log`, `prune-branches-cron.log`, `vault-sync-cron.log` and
      `pr-poller-cron.log` have none. Two costs seen this run. (1) The poller's
      log is 381 identical lines, "no token file at ~/.secrets/github-pat", and
      reads as an outage — it is all from 2026-07-29, before the token file
      existed (file mtime 18:30, token 18:32); the poller is silent when it
      works, so a log that stopped growing looks the same as one that is still
      failing (GOTCHAS 2026-12-28). (2) "57 then 59 skip lines" in the propagate
      log cannot be turned into days, so the length of an outage can only be read
      from git. `pr-rebase`'s log also holds two `resolver failed: … timed out
      after 5400 s` lines (mylantite_app #206 and #333) — a 90-minute agent run
      each, when they happened unknown. Fix shape: one `log()` helper per tool
      that prefixes an ISO time; no behaviour change. S, low risk; each tool
      needs `bootstrap-machine.sh` to deploy it.
- [ ] 2026-12-28 — `scripts/health-check.sh` measures diary freshness by file
      mtime (line 366), so in any fresh clone or worktree — every hygiene run —
      it reports "newest diary entry is 0 day(s) old" however old the newest
      entry is (this run: the newest was dated 2026-12-21, health-check said 0
      days). The check is blind exactly where it runs weekly, and a repo with no
      diary in a week passes after any `git clone`. Fix: take the date from the
      `YYYY-MM-DD` filename prefix (branch-scoped names carry it too) and fall back
      to mtime only when a file has none. S; needs a test in the health-check
      fixture set.

- [ ] 2026-12-21 — `kit-propagate` never updates a repo whose last kit-update PR
      has MERGED but whose `chore/kit-update-*` branch is still on the remote:
      it skips on ANY `refs/remotes/origin/chore/kit-update-*` ref
      (`tools/kit-propagate:486-490`) and never asks whether a PR is open.
      Two repos are stuck that way now. **grade5**: PR #27 merged 2026-10-29,
      branch `chore/kit-update-07d4731` still on origin, 57 `[skip] … already
      pending` lines in `kit-propagate-cron.log` — it has none of the kit since
      `07d4731`. **DevContainer**: PR #43 merged 2026-12-01, branch
      `chore/kit-update-8a52419` still on origin, 25 skip lines — it lacks
      `0f6e3f6`..`5fd7bb7`, the roster rebuild. The other repos are fine only
      because their branches were deleted at merge; `prune-stale-branches`
      deletes LOCAL branches only. The comment above the check already names this
      failure for stale tracking refs ("skipped FOREVER") and `fetch --prune`
      cures only that half. Unblock now (owner — deleting a remote branch is
      outward-facing, so the hygiene run did not): delete those two remote
      branches. Fix shape: count a branch as pending only while
      `gh pr list --head <branch> --state open` finds a PR, and log the
      merged-but-undeleted case by name. Needs a test with a merged PR whose
      branch is still on origin. *(Found by following the propagate log's
      "already pending" lines to PRs that had merged.)*
      *(2026-12-28: a week on, nothing changed. Both branches are still on
      origin, today's 06:37 run skipped both, and the log now holds 59 skip lines
      for grade5 and 26 for DevContainer. `gh pr list --head <branch> --state all`
      returns exactly one PR per branch, MERGED (#27, #43) and none open — which
      is the test the fix would use. The kit repo has the same leftover shape
      (remote `chore/scratch-in-repo`, `feat/obsidian-vault`; PRs #47, #53
      merged) but propagate skips its own path, so it costs nothing there.)*
- [ ] 2026-12-21 — `weekly-hygiene` lost two Mondays, 2026-12-07 and 2026-12-14
      (`[FAIL] auth: headless claude cannot authenticate — no repo was touched`),
      then ran normally on 2026-12-21 with `~/.secrets/claude-oauth-token`
      unchanged since 2026-12-02. So the failure was transient or was cleared by
      an interactive login, and the log cannot say which: `auth_ok` sends its
      probe's output to `/dev/null` (`tools/weekly-hygiene:143`), so a rate limit,
      an outage or a network failure prints the same "cannot authenticate" line
      as a revoked token. No one was told either time; the only trace is the
      cron log, and the cost was two weeks of memory hygiene and rotation in
      every registered repo. Cheap improvements: put the probe's last stderr line
      in the FAIL message, and retry once after a pause before giving up.
      Whether a failure should also notify anyone (the November token failure
      went unseen for a month) is the owner's call.
      *(2026-12-28: a second normal Monday. All eight lines ran on 12-21, and
      six repos had PRs open from today's run when read, with the token file
      still the one from 12-02. That fits a transient failure, so the two lost
      weeks were most likely not a revoked token — the log still cannot say.)*
- [ ] 2026-12-21 — `test_docs_contract_diary_scope.NonGitTest` assumes the temp
      dir is outside any git checkout. With `TMPDIR` inside one — where the
      scratch rule puts it (`.claude/scratch/`) — git finds the enclosing repo,
      `diary_path()` returns the branch-scoped name and the suite reports
      417/418. Reproduced and cleared the same day with
      `GIT_CEILING_DIRECTORIES=<tmpdir>` (418/418; GOTCHAS 2026-12-21). Fix:
      have `setUp` set that variable for `init_git = False`. Test-only; no
      engine change.
- [ ] 2026-12-02 — Adopting the new `/dev` is a per-repo decision wherever the
      project edited `/dev`, `reviewer` or `qa`: `update.sh` adopts the three
      together or not at all, and reports the file that decides it. A rehearsal
      against copies of the six installed repos (2026-12-02) gave: percale
      adopts all three; DevContainer and mylantite keep theirs (own `/dev`);
      grade5 and meritick keep theirs (own `qa.md`); homeassistant keeps its
      own (own `reviewer.md`). In each of the five, decide whether the edit is
      still wanted, port what is into the kit's version, and adopt it; the
      next update then delivers the rest and retires what nothing reads.
      mylantite's process is the most built-out (14 agents) and the most
      used, so it should go last, by its owner.
      *(2026-12-21: no movement in 19 days — on each repo's default branch,
      DevContainer, mylantite, grade5, meritick, percale and homeassistant all
      still carry the four old agents. grade5 and DevContainer also cannot
      receive the update that delivers the rest, because of the entry above.)*
      *(2026-12-28: 26 days, still no movement — the same six default branches,
      read again; ticketyboo is the only clean one.)*
- [ ] 2026-12-02 — Two kit-seeded knowledge files keep the old roster alive
      even where nothing else does, because `update.sh` never touches
      `.memory/`: `.memory/references/team-member-protocol.md` (names the
      conductor; retired by the kit, delete it) and line 5 of
      `.memory/references/da-checklist.md` (points at
      `skills/devils-advocate.md`; replace with the kit's current intro). In
      percale that is all that stands between it and a clean roster. One small
      PR per repo.
      *(2026-12-21: `team-member-protocol.md` is still on the default branch of
      all six pre-roster repos; ticketyboo, installed after, has none. Deleting
      it, and fixing `da-checklist.md` line 5, is the cheapest step: the next
      update then retires the old agents and flat skills in any repo that has
      not edited them.)*
      *(2026-12-28: unchanged — `cat-file` finds `team-member-protocol.md` on the
      default branch of the same six repos, and none on ticketyboo's.)*
- [ ] 2026-12-02 — `health-check.sh` now WARNs in every repo that keeps the old
      agents and flat skills, since none of them loads. That is intended (it is
      the to-do list for the row above) but it lowers each repo's score until
      the repo adopts or deletes them.
- [x] 2026-12-01 — [RESOLVED 2026-12-21: `~/.claude/bin/` holds `memory-rotate`
      and every other tool, and all 12 files plus
      `~/.claude/hooks-machine/guard_protected_branch.py` are byte-identical to
      `tools/` (`cmp`; deployed 2026-12-05). Today's hygiene run is the
      deployed `weekly-hygiene` working.] OWNER ACTION after merging
      `feature/usage-driven-optimisation`:
      run `bash tools/bootstrap-machine.sh` so `~/.claude/bin/` gets the new
      `weekly-hygiene` and `memory-rotate` (cron runs the DEPLOYED copies).
      *(2026-12-02: PR merged; bootstrap not yet run — `memory-rotate` is absent
      from `~/.claude/bin/`. The cron token was renewed the same day. The
      instruction first written here, `claude setup-token > file`, was wrong:
      it saves the whole interactive screen, which the CLI rejects. The file
      was reduced to the token by hand, and both tools that read it now find
      the token inside whatever the file holds.)*
- [ ] 2026-12-01 — Three live checkouts still carry an untracked hygiene diary
      stranded by the old in-checkout runs: DevContainer `diary/2026-10-26.md`
      (committed in that repo's own PR), grade5 `diary/2026-10-12.md`, meritick
      `diary/2026-09-28.md`. They no longer block anything; each is a real
      diary entry, so commit or delete them in their own repos.
      *(2026-12-21: DevContainer's is tracked and clean now. grade5's and
      meritick's are still untracked. 2026-12-28: still untracked, both.)*
- [ ] 2026-12-01 — mylantite caps its CHANGELOG and DOCS-CHANGELOG at 100
      one-liners by its own architecture test (`MemoryLedgerArchitectureTest`)
      and treats `git log` as the history. `memory-rotate` finds nothing to
      move there today, but its 90-day rule is a second, different policy for
      the same files. Decide in that repo whether to set
      `memory_rotation.enabled: false` in its `kit.json`; until then check
      that a new `.memory/archive/` would not trip its ledger test.
- [ ] 2026-12-01 — `weekly-hygiene` reads the registry with
      `tr -d '[:space:]'`, so a registered path containing a space is mangled
      and skipped as "not a git repo". Pre-existing, found in review; no
      registered path has a space. A path given as an argument works.
- [ ] 2026-12-01 — `weekly-hygiene` gives the model the live checkout with
      `--add-dir`, and its `Edit`/`Write` grant reaches it: "read-only" is an
      instruction in the prompt, not something enforced. No worse than
      before (the run used to happen inside that checkout), but if the first
      real runs show the model writing there, drop `--add-dir` and pass the
      few facts `/state` needs another way.
      *(2026-12-21, first real worktree runs: no write into a live checkout
      traced to hygiene. The one `.memory/` file in any live checkout modified
      after 06:50 was homeassistant's `ISSUES.md` at 07:02, after that repo's
      run had finished, and its content is the owner's own session notes. One
      day's data, from a prompt that says "read only"; keep the row open.)*
      *(2026-12-28, second week: `find -newermt '2026-12-28 06:00'` over each live
      checkout's `.memory/` outside `cache/` returns nothing for all seven repos,
      read after six of this morning's runs had finished. Two weeks clean; the
      grant is still unenforced.)*
- [ ] 2026-12-01 — If the same-day hygiene branch already exists on origin
      with no open PR (a PR merged and its branch left behind, on the same
      day as a second run), the run cuts a fresh local branch of the same name
      and its push is refused as a non-fast-forward. It reports `[FAIL]`;
      nothing is lost. Not worth more than this note unless it happens.
- [x] 2026-10-20 — [RESOLVED 2026-12-21: the deployed `~/.claude/bin/kit-propagate`
      is byte-identical to `tools/kit-propagate`, which stages `CLAUDE.md`
      (lines 504-511)] OWNER ACTION: redeploy `tools/kit-propagate` before the next
      cron run after merging the `feature/claude-md-kit-blocks` PR
      (`bash tools/bootstrap-machine.sh`). The cron job runs the DEPLOYED copy in
      `~/.claude/bin/` (verified byte-identical to `tools/` on 2026-10-20), which
      does not yet stage `CLAUDE.md`. Until redeployed, a propagation run applies
      the rest of update.sh but the CLAUDE.md block is rewritten in a throwaway
      worktree and silently dropped — and because the stamp then advances, that
      repo is not revisited for the block until the NEXT kit commit.
- [x] 2026-10-19 — [RESOLVED 2026-10-20, owner-approved: marked kit-owned blocks,
      `installer/kit_blocks.py`; `kit-propagate` stages CLAUDE.md] The kit has no way to deliver a `CLAUDE.md` TEMPLATE change to
      an already-installed project: `update.sh` never touches CLAUDE.md and
      `kit-propagate`/`/kit-update`/`/retro` have no handling for it. A policy
      added to `templates/CLAUDE.md.template` (e.g. the 2026-10-19 scratch rule)
      reaches only NEW installs; the machinery changes around it do reach
      existing ones, so a repo can get the directory without the rule. Worked
      around for scratch with a user-level `~/.claude/CLAUDE.md`. Candidate fix:
      a marked, kit-owned block in CLAUDE.md (`<!-- kit:begin NAME --> … end -->`)
      that `update.sh` rewrites and nothing else — an owner decision, since it
      is the first time the kit would edit a project-owned file.
- [ ] 2026-10-20 — `guard_dangerous_commands` misses `rm` flag spellings that are
      not one token directly after `rm`. Probed against the UNMODIFIED guard (all
      exit 0): `rm -r -f x`, `rm --recursive --force x`, `rm -v -rf x`,
      `rm --no-preserve-root -rf x`; only `-rf`/`-fr`-style single tokens block,
      because both `DESTRUCTIVE_FILESYSTEM_PATTERNS` anchor at `rm\s+-[a-z]*…`.
      Pre-existing; found while mutation-testing the scratch exemption, and
      deliberately NOT widened there — more blocking changes behavior in every
      installed repo, so it is the owner's call. Fix shape: tokenise the `rm`
      command (flags may appear anywhere before `--`), treat recursive+force as
      blocked regardless of spelling. The scratch exemption is unaffected
      either way (it parses its own strict grammar).
- [x] 2026-10-19 — [RESOLVED 2026-10-20: option (a), owner-approved —
      `scratch_cleanup_only`; option (b) reaper NOT built] `.claude/scratch/` has no cleanup path that the guards allow
      or that anything automates. The rule tells Claude to delete its own
      scratch, but `guard_dangerous_commands` blocks any combined force+recursive
      `rm` (`-rf`/`-fr`) even inside scratch; plain `rm -r <dir>` works but is
      easy to forget, and unlike `/tmp` scratch survives the session, so it
      accumulates. Two candidate fixes, both owner decisions because the first
      loosens a fail-closed blocker: (a) a narrowly scoped exemption for `rm -rf`
      whose every target is a literal relative path under `.claude/scratch/`
      (no `..`, globs, variables or substitutions); (b) an age-based reaper in
      `prune-stale-branches`/weekly-hygiene. *(Found while cleaning up the
      installer rehearsal; same-day change.)*

- [ ] 2026-09-26 — `artifact_sync.py`'s `commit` default is `true`: a published
      Artifact mirror is committed onto whatever branch is currently checked
      out, by pathspec, the moment it lands. In a project mid-way through a
      large multi-package branch (mylantite's WP-MACHINERY), that means an
      unrelated artifact publish would land inside whatever commit happens to
      be forming next, on a delivery branch, in the middle of a package — not
      what the default is for. mylantite opted out via `kit.json`'s
      `"artifacts": {"commit": false}` (WP-MACHINERY item 0). Worth deciding
      whether `commit: true` should stay the default for every profile, or
      whether it should default off for a project already mid-branch with a
      protected-branches policy this strict. *(Found via a downstream
      project's own audit of its `.claude/kit.json`, not a bug report against
      the kit itself.)*
- [x] 2026-09-02 — RESOLVED (same day): `weekly-hygiene` committed to the local default branch and never pushed, so `main` went one commit ahead every Monday; the next PR merge on GitHub then made it DIVERGE, and `kit-propagate` aborts unless the kit checkout is on a synced `main`. **19 of 27 propagate runs aborted on exactly this** — propagation failed more often than it worked, visible only in `~/.claude/kit-propagate-cron.log`, and only the owner could clear it (Claude is barred from `main` by `guard_protected_merge`, correctly). Hygiene now commits on `chore/hygiene-<date>` and opens a PR. *(Found 2026-09-02 while the owner asked why they kept having to rebase by hand.)*
- [ ] 2026-09-02 — `start-remote-sessions.sh` treats any existing `claude-<repo>` tmux session as healthy (`tmux has-session`), so a session WEDGED on a prompt — the first-run folder-trust dialog, most likely — satisfies the check forever: the launcher reports `[live] already running` and never relaunches it. The repo then has a session that looks fine and does nothing until the next reboot kills tmux. Observed on percale 2026-09-02: the owner trusted the folder in a different instance, and the tmux session sat on its already-rendered prompt with 0 history entries. Candidate fix: check the pane is not sitting on a prompt (`tmux capture-pane` for the trust dialog), or record session health rather than mere existence. Same failure class as the hygiene/propagate seam above — automation reporting success while doing nothing.
- [x] 2026-08-01 — RESOLVED (same day): the kit now runs on itself — `.claude/kit.json` from `profiles/ecosystem-kit.json`, and `.claude/settings.json` wiring the full hook roster at `engine/hooks/_client.py` (the LIVE source; a copy would drift from the engine under development). `health-check.sh` derives the hooks dir from the wiring, so one script covers both layouts. Self-check went 55%/6 ERRs -> 100%/21 checks. Running it on itself immediately found a real bug (daemon staleness ignored `kit.json`).
- [ ] 2026-08-01 — Machine-wide daemon sprawl: 10+ `_daemon.py` processes are alive from repos and worktrees, some since 2026-07-23, several for paths that no longer exist (`/tmp/tmp.6OmwgctqXx`, deleted worktrees). Each holds hook code from its start date. The 2026-08-01 staleness fix retires a daemon the moment its own hook files change, so these will now age out on first use — but a daemon for a DELETED path never gets a request and never exits. Consider a reaper in `prune-stale-branches` (or the daemon self-exiting after N idle hours). *(Observed while testing the staleness changeover.)* *2026-12-21 hygiene: no longer just history — it is now a weekly source. Since 2026-12-01 `weekly-hygiene` works in a throwaway worktree (`~/worktrees/hygiene-<repo>`); the run's first hook call starts a daemon for that path and removing the worktree orphans it. This morning six were alive for deleted `hygiene-{DevContainer,grade5,homeassistant,meritick,mylantite,percale}` worktrees, next to five for live checkouts; this run's worktree adds a seventh when it goes. About seven more every Monday, none ever to exit. Smallest fix: `python3 <worktree>/.claude/hooks/_daemon.py stop` (`engine/hooks/_daemon.py stop` for this repo) before each `git worktree remove` in `tools/weekly-hygiene` (lines 243, 294, 313, 342); `stop` exists. A daemon that exits when its project root disappears would also cover every other worktree. The orphans were not killed: the hygiene run did not start them.* *2026-12-28 hygiene: counted, not guessed — 19 `_daemon.py` processes alive: 4 for live checkouts, 2 for this run's worktree path, 13 for hygiene worktrees that are gone (six repos x two Mondays, plus ticketyboo's from 12-21). The rate is eight a Monday, one per registry line, not seven. Still no kill: they are not this run's to stop.*
- [ ] 2026-07-23 — `update.sh` refreshes `templates/skills/` into targets by overwrite; a project-customized skill file gets replaced (changed files are listed in the output, but not backed up). Decide whether skills need a skip-if-locally-modified mode or move customizable skills out of the refresh set. *(2026-08-01 hygiene: urgency raised — kit-propagate now runs update.sh daily against every registered repo, so a customized skill would be silently clobbered inside an auto-PR; owner review is the only backstop.)*
- [x] 2026-07-23 — RESOLVED (verification pass, same day): `.memory/cache/.gitignore` now contains `*` + `!.gitignore` and the root-level `.memory/cache/` ignore line is gone from the snippet (and scrubbed by install.sh where a previous install appended it), so the `.gitignore` is tracked and `cache/` survives clones. install.sh also seeds `.gitkeep` into empty `diary/`/`auto/`; health-check downgrades a missing `cache/` to WARN (hooks recreate it on demand).
- [ ] 2026-07-23 — Daemon cannot run when the repo path is deep: AF_UNIX sun_path limit (~107 chars) makes `_daemon.py` disable itself for nested checkouts (worktrees, CI workspaces, scratch rehearsals); clients silently pay direct-exec cost on every hook call and health-check always WARNs. Graceful degradation verified safe (fail-open/fail-closed semantics hold). Optional hardening: fall back to a short hashed socket path like `/tmp/ck-<md5(PROJECT_ROOT)[:12]>.sock` with an owning-root handshake. *(2026-08-01 hygiene: registered repos actually live nested — `/home/ubuntu/DevContainer/<repo>` + `/home/ubuntu/homeassistant` — but socket paths are still ~60 chars, well under the limit; all five unaffected.)*
- [x] 2026-07-23 — RESOLVED (2026-08-01 hygiene): the kit repo has real history (HEAD 5d9dd32, clean main tracking origin) and every installed target's `.claude/kit-version` stamps a real kit commit (7e0d2d8 / 59916b5) — provenance restored. *(Was: ZERO commits, kit-version stamped "kit commit unknown".)*
- [ ] 2026-07-23 — `update.sh` stamps kit-version from `kit.config.example.json` falling back to the target's `kit.json` — if the kit bumps its version only in profiles, updated targets keep the old stamp. Consider a single VERSION source in the kit root.
- [x] 2026-07-23 — RESOLVED (2026-08-01 hygiene): `~/.claude/settings.local.json` now carries ZERO legacy `_client.py` wirings — its hooks block holds only the allowed machine-level PreToolUse guard — and all five registered repos wire hooks in-repo via `$CLAUDE_PROJECT_DIR`. Rollout completed. *(Was: 23 legacy global wirings blocking migration, flagged ERR by health-check in every installed repo.)*
- [x] 2026-08-24 — RESOLVED (2026-08-31 hygiene): backlog cleared — `main` was 0 ahead / 0 behind `origin/main` at the start of this run, so whatever the owner/cron step is that pushes `.memory`-only hygiene commits, it ran at some point between 2026-08-24 and 2026-08-31 and cleared both the 2026-08-17 and 2026-08-24 hygiene commits along with the week's 13 substantive commits. Confirms this was transient stacking, not a broken process — no further action needed unless it recurs.
- [x] 2026-08-03 — [DOWNGRADED TO INFORMATIONAL 2026-12-21: the block does not hold in the worktree-based run. This run read `~/.claude/repo-registry`, `crontab -l`, `~/.claude/bin/*`, `~/.claude/*.log`, `~/.claude/hooks-machine/*` and each registered repo's `.claude/kit-version` and git state with no refusal — the second run on record to do so, after 2026-08-31. Cross-repo claims in STATE.md can be re-verified every run; stop carrying the "still blocked" framing. If a run is ever refused again, reopen with the exact message.] Headless weekly-hygiene sessions are hard-sandboxed to this repo's own working directory: `cat ~/.claude/repo-registry` and any read touching `~/.claude/*` are blocked outright by the harness ("Claude Code may only concatenate files from the allowed working directories for this session"), not just writes. This means every cross-repo/machine-layer claim in STATE.md (five-repo rollout, live crons, `settings.local.json` wiring) can only be re-verified from an interactive session or one explicitly scoped to `~`, never from a routine headless `.memory/` hygiene run — those claims will silently go stale between real verifications unless something else re-checks them. Consider either widening the hygiene cron's allowed paths (read-only) or adding an explicit "last cross-repo verification" datestamp separate from STATE's general "Last validated" so staleness there is visible instead of implied. *(Observed while trying to re-check STATE.md's machine-layer bullet during this run.)* *2026-08-10 hygiene: still the case — this run was explicitly scoped to `.memory/` only per its instructions, so no attempt was made to re-test the sandbox boundary; no new info either way.* *2026-08-17 hygiene: re-tested — `cat ~/.claude/repo-registry` still blocked outright by the harness with the same "allowed working directories" message. Sandbox boundary unchanged, still no widening; cross-repo claims in STATE.md remain frozen at 2026-08-01.* *2026-08-31 hygiene: DID NOT REPRODUCE — `cat ~/.claude/repo-registry`, every registered target's `.claude/kit-version`, and `crontab -l` all read successfully this run with no harness refusal, and the results went straight into STATE.md (including a sixth registry line, `ecosystem-kit` itself, that no prior run could see to record). This is the first of five consecutive headless runs where the boundary didn't hold — one data point, cause unconfirmed (harness config change? session-specific scoping rather than a hard sandbox rule?). Re-test next run: if it holds again, downgrade this entry to informational and stop carrying the "still blocked" framing; if it reverts to blocked, the 2026-08-31 read was the anomaly, not the rule.*
