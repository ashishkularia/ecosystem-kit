# 2026-12-01 — feature/usage-driven-optimisation

## What was asked

The owner asked, from a DevContainer session, to optimise the ecosystem across
all projects from how it is actually used, and to implement what the review
found. Claude had been logged out on this machine for about a month and was
logged back in today.

## What the evidence was

No hook telemetry existed, so usage came from three places: six weeks of
session transcripts (2026-10-21 to 12-01), `~/.claude/history.jsonl` back to
April, and the cron logs. mylantite accounts for about 85% of output tokens.

- **Hygiene.** From 2026-09-07 to 11-30, 62 of 83 repo-runs were skipped
  (34 "not on default branch", 28 "uncommitted .memory"), 9 opened a PR, 4
  parked the checkout on the hygiene branch. The last four mylantite runs
  failed on a revoked OAuth token and were logged as "nothing to commit".
  STATE.md was 6 to 13 weeks stale in four repos.
- **Hook output.** `guard_post_test`: 510 firings, 439 of them PASS banners.
  `docs_contract` PostToolUse reminder: 173, up to ten for the same file.
- **Startup context.** mylantite's always-load files total 147 KB; meritick's
  STATE.md is 92 KB.
- **Ledger growth.** homeassistant CHANGELOG 240 KB, ISSUES 143 KB; meritick
  CHANGELOG 104 KB.
- **Surface.** Only `/verify` and `/dev` see regular use. No kit agent was
  ever spawned as a subagent, which turned out to be by design: they are role
  prompts read by `/dev`.

## What changed

Five commits, one PR:

1. `guard_post_test` is silent on PASS; `docs_contract` reminds once.
2. `session_boot` indexes an always-load file over 24 KB by section.
3. `tools/memory-rotate`, with the `memory_rotation` schema key.
4. `weekly-hygiene` in a worktree off origin, with an auth preflight.
5. `_client.py` call statistics and `--stats`.

The reasoning for each is in DECISIONS (seven entries dated today), including
why the commands and agents were left alone.

## Checked

- 368 tests pass (317 before). New: `test_guard_post_test`,
  `test_session_boot_always_load`, `test_memory_rotate`, `test_weekly_hygiene`,
  `test_client_stats`, and three cases in `test_docs_contract`. The two hook
  tests were seen failing against the old code first.
- `memory-rotate --dry-run` against the seven registered repos: meritick would
  move 180 entries (180 KB), homeassistant 147 (194 KB), the kit 44 (37 KB),
  DevContainer 10 STATE sections (22 KB); mylantite, grade5 and percale
  nothing.
- `always_load_lines` against mylantite's real files: a 2.4 KB index for
  CONVENTIONS and GOTCHAS (137 KB).

## Not checked

- `weekly-hygiene` has only run end to end against stand-ins for `claude`,
  `safe-push` and `gh`. Its first real run is the next Monday cron after the
  owner redeploys the tools. That run is what shows whether the model does
  useful `/state` work from a worktree. `claude --help` lists both
  `--add-dir` and `--allowedTools` as written.
- The auth fallback was checked by hand from a shell, not from cron: the
  stored token answers "OAuth token revoked" (as do the four hygiene logs from
  2026-11-09 on), and the same `claude -p` request with the token unset
  answers. Cron runs with the same `$HOME`, so it should behave the same, but
  an interactive login expires in a way a `setup-token` token does not.

## For the owner

Two actions, both in ISSUES: redeploy the tools with `bootstrap-machine.sh`
after merging, and renew `~/.secrets/claude-oauth-token`.
