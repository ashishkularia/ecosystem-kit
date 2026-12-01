# DECISIONS — ecosystem-kit

- 2026-12-02 — **A separate agent is kept only where its not knowing is the
  point.** The kit shipped six role agents; two remain, `reviewer` and `qa`.
  An architect or builder subagent starts without the conversation and must be
  told what the session already knows, so plan mode and the session itself do
  that work better and cheaper. A reviewer's fresh context is what is being
  bought: the author's tests cover what the author thought of. This reverses
  part of 2026-12-01 "the kit's commands and agents were left as they are",
  on the owner's instruction to optimise them for current capabilities and on
  two facts found since: no agent file had the frontmatter Claude Code needs
  to register a subagent, and no skill file was in a layout it discovers.
- 2026-12-02 — **`/dev` is the process, not a pointer to a conductor.** A
  subagent cannot lead a session, so "the conductor" was always the main
  session reading a file. Its content now lives in the command, along with
  the few lines worth keeping from the ceremony, handoff, planning, discovery
  and self-check skills. Classification is a table and a floor rule the model
  applies with judgment; the keyword scan and file-count thresholds are gone,
  as is the points-based risk score. Severity classes in `da-checklist.md`
  decide what blocks.
- 2026-12-02 — **Prompt text is kept only for what the model cannot see.**
  Three tests, applied to every template: could it work this out from the
  repo, and would it; is it a rule (then it is a hook, not a sentence); does
  a separate agent see something the session cannot. How to plan, trace a
  feature or write a commit failed the first; restated branch and merge rules
  failed the second. What stayed is project process: the gates, the ledgers,
  who merges.
- 2026-12-02 — **Commands stay in `.claude/commands/`; only skills moved.**
  Claude Code treats a command file as a skill and accepts the same
  frontmatter, so moving thirteen files would buy nothing and would orphan
  the per-file refresh that already delivers them. `fix-test-failures` moved
  because a flat `skills/<name>.md` is not discovered at all.
- 2026-12-02 — **A retired file is removed only when unmodified and
  unreferenced, following references to a fixed point.** Five of six installed
  repos customized part of the old process, and a project's own `/dev` still
  reads the conductor, which names everything else. Removing by "the kit no
  longer ships it" would have broken them; never removing would have left two
  generations of the process in every repo. The cost is that those five keep
  the old files until each repo ports or drops its customization, which is
  recorded in ISSUES as theirs to decide.
- 2026-12-02 — **`/dev`, `reviewer` and `qa` are adopted together or not at
  all.** Review found that per-file refresh would have delivered the new
  `/dev` to three repos beside their own unregistered reviewer, and a
  rehearsal found the mirror case in a fourth. Each file is fine alone and the
  combination is broken, so the unit of adoption is the group: a command and
  the kit agents it names. A project that customized one member keeps a whole
  working process, old, in preference to half of each.
- 2026-12-02 — **"Unmodified" means "equal to some version the kit shipped",
  not "equal to the baseline commit".** The stamp in `kit-version` advances on
  every update, so anything skipped once could never match it again. That made
  customization look far more common than it is, and would have made every
  file the retire step kept today permanent. The kit's history answers the
  question exactly, at the price of needing that history in the checkout
  `update.sh` runs from.
- 2026-12-02 — **`update.sh` still never touches `.memory/`, even to retire a
  reference the kit seeded.** percale's `team-member-protocol.md` names the
  conductor, which keeps the conductor and through it the old roster, so the
  one untouched repo does not come out fully clean either. Refreshing or
  removing kit-seeded knowledge files would fix that and would end the
  guarantee that makes aggressive machinery updates safe. Cleaning those two
  references is a small PR in each repo.
- 2026-12-02 — **`/security-audit` and `/migration-review` were rewritten,
  not removed.** Both were unusable outside mylantite (they read files only
  that repo has), which argued for removal. But each is used where it works,
  the generic checks are stack-neutral, and a project's own references now
  outrank them by instruction, so one generic file serves every repo and
  mylantite's customized copies are left alone.
- 2026-12-01 — **Hygiene runs in a worktree off origin, not in the live
  checkout.** A maintenance job that needs the workspace idle does not run on a
  workspace that is in use: 62 of 83 repo-runs were skipped because the
  checkout was dirty or on a feature branch. Relaxing the two skip rules was
  the alternative and was rejected, because they were right: cutting a branch
  from a dirty feature checkout does sweep the owner's work into the commit.
  The worktree removes the reason for the rules instead of weakening them. The
  cost is that a worktree lacks untracked and running state, so the live
  checkout is passed to the model read-only.
- 2026-12-01 — **An unmerged hygiene PR gets the next week's commit; no second
  PR and no skip.** A second PR rewrites the same ledgers and conflicts with
  the first. Skipping would stall a repo for as long as a PR sits unmerged,
  which in grade5 is months, and silent stalls are what this change removes.
- 2026-12-01 — **Ledger rotation is a script, not a model task.** Which
  history to keep is a rule (age, closed state, size), so it is applied by
  `memory-rotate` and committed by `weekly-hygiene` before the model starts.
  Asking the model would cost tokens to make a judgment nobody wants made
  differently each week. Entries move verbatim to a tracked archive, so the
  rule can be wrong without losing anything. DECISIONS, GOTCHAS and
  CONVENTIONS are excluded: an old decision binds as much as a new one.
- 2026-12-01 — **`memory-rotate` prefers leaving an entry to moving it.** It
  parses markdown people write by hand, and review showed how that goes wrong:
  one unclosed code fence archived a whole file, and a date in a section title
  archived live state. So an entry must open with a date, must mention no
  recent date, and its file must have balanced fences and comments, or it
  stays. A ledger that is a little too long costs tokens; a ledger missing
  live entries costs trust in the tool, and nobody reads an archive to find
  out.
- 2026-12-01 — **A hygiene branch is reused only when it has an open PR.** The
  first version reused any `origin/chore/hygiene-*`. A squash-merged PR leaves
  such a branch behind when it is not deleted, and building on it replays
  merged commits on a stale base. The ref existing says nothing; the open PR
  is the fact that makes adding a commit the right move.
- 2026-12-01 — **Large always-load files are indexed by section, not
  truncated or dropped from the list.** Truncating hides the later rules;
  removing the file from `always_load` loses the guarantee. A section index
  keeps every heading in front of the session and makes the read proportional
  to the task. It is a bound on the cost, not a substitute for pruning.
- 2026-12-01 — **An advisory hook speaks only when the reader must act.**
  `guard_post_test` no longer prints on PASS and `docs_contract` reminds once
  per pending obligation. Both repeated what the tool output showed or what a
  gate enforces anyway. No config key was added for either: nothing consumed
  the old output, and a switch nobody would turn back on is schema to carry.
- 2026-12-01 — **Hook statistics are always on and have no config key.** One
  appended line per call costs less than deciding per repo whether to collect
  it, and the first usage review had nothing to read because collection was
  nobody's default. They live in the gitignored cache and never gate a hook.
- 2026-12-01 — **The kit's commands and agents were left as they are.** The
  review found most commands rarely used and no kit agent ever spawned, but the
  agents are role prompts that `/dev` reads (not subagent definitions), and all
  thirteen commands together are about 1 KB of a 36 KB skill listing that
  plugins dominate. Claude was also logged out on this machine for most of
  November, so the six-week transcript window under-counts use. Cutting on
  that evidence would save almost nothing and might remove something in use.
- 2026-10-23 — **`unwedge-hooks.py` is retired, not added to `tools/`.** It was a
  July emergency patch that rewrote relative hook commands to
  `$CLAUDE_PROJECT_DIR`. The settings template has shipped that wiring since
  2026-07-29, and on 2026-10-23 none of the seven registered repos had a
  relative hook command left, so there is nothing for it to fix.
  The machine copy moved to `~/.claude/bin-retired-2026-10-23/` with the other
  one-off scripts.
- 2026-10-23 — **Obsidian holds a copy of what git owns, and owns only what nothing
  else reads.** Owner and Gunjan want all project knowledge in one vault, editable on
  the phone. The hooks, mylantite's CI and cloud sessions read `.memory/` and docs from
  the repo, so those stay in git and the vault gets a one-way copy from the default
  branch. Two-way sync was rejected: the main checkout changes branches, and phone
  edits would land as uncommitted changes on main. Edits made in the vault are never
  lost; they move to `Inbox/`, which session start surfaces and Claude turns into PRs
  only when asked. Auto memory is read by nothing but Claude, so the vault becomes
  its only copy. One vault with a folder per repo, not a vault per repo: one sync
  setup, one search, one path. Supersedes the 2026-07-23 rule that `auto/` lives in
  tracked `.memory/`.
- 2026-10-20 — **The kit edits a project-owned file only inside explicit markers,
  and treats any doubt as "leave it alone".** Owner approved letting the kit
  rewrite CLAUDE.md after the 2026-10-19 scratch rule reached five repos'
  machinery but not their policy text. Calls made: (1) *The template is the
  source of truth* — blocks are delimited in `CLAUDE.md.template` itself, so
  there is no second copy to drift and fresh installs already carry the markers.
  (2) *Markers over heading-matching* — a heading can be renamed or reworded by
  the project; a marker pair is an explicit, visible statement of ownership, and
  the begin line says in plain words that edits inside are overwritten. (3)
  *Append once when absent* — otherwise the five repos could never adopt a
  block. Appending at the end, not before "Session helpers", because anchoring
  on a heading the project may have renamed adds a second guess for no gain.
  (4) *Anything ambiguous is KEPT, not repaired* (lone/duplicate/nested marker,
  CRLF): the file is five repos' hand-written policy, and a wrong guess there
  is worse than a missed update. (5) *Warn, never abort* — the engine update is
  already applied by then. (6) *Stage it in kit-propagate* — a rewrite outside
  `.claude/` is silently dropped otherwise (reproduced: "CLAUDE.md staged: 0").
  Not done on purpose: no `health-check` rule for blocks (it runs in the target
  without the template and would have to hard-code block names).

- 2026-10-20 — **A fail-closed blocker may carry an exemption only if the
  exemption parses a grammar so small that the line cannot be read two ways, and
  only for the whole line.** Owner approved the narrow `rm -rf` exemption for
  `.claude/scratch/` (the 2026-10-19 rule says "delete your scratch", and the
  guard made that impossible). Design calls: (1) *Whole line, not per
  sub-command* — the guard checks sub-commands before any runs, so a per-command
  path check is defeated by `ln -s ~ scratch/l && rm -rf scratch/l/Documents`;
  requiring every part to be a scratch `rm` leaves nothing in the line that can
  create or redirect. Cost accepted: cleanup is its own Bash call. (2) *A regex
  over a tiny alphabet, not shlex* — shlex would give a second reading of the
  line (quotes, expansions) that differs from the shell's; refusing every
  metacharacter means what is parsed is what runs. Globs (`scratch/*`) are
  deliberately out: the owner asked for literal paths. (3) *Containment against
  the unresolved target, operands resolved* — a scratch dir symlinked to `~`
  then fails containment instead of laundering deletions (mutant M5 models it).
  (4) *Errors lose the exemption, never grant it* — the guard fails closed, so
  the exemption must fail closed too. (5) *The pre-existing `rm -r -f` gap was
  logged, not fixed here*: widening a blocker changes every installed repo and
  was not the ask.

- 2026-10-19 — **Claude's scratch work lives in `<repo>/.claude/scratch/`, not
  `/tmp` — enforced as a CLAUDE.md policy plus hook support, not a setting.**
  Owner rule: the repo's `.claude/` is where the rest of the machinery already
  lives, so disposable work belongs there too. Three calls were made for the
  owner. (1) *Policy over setting*: Claude Code documents `CLAUDE_CODE_TMPDIR`
  as ignored in project and local settings and copies `env` values literally, so
  a committed file cannot move the harness scratchpad per repo; a user-level
  value would be one machine-wide path. CLAUDE.md overrides the harness default
  and is the only per-repo lever. (2) *The engine had to learn about it*: it
  assumed scratch was outside the repo (an out-of-repo path is "never
  flagged"), so inside the repo an unanchored `source_patterns` regex — or
  `tdd_gate`'s extension fallback, which `percale` hits today — would turn
  every one-off script into a CHANGELOG/diary obligation or a block. One shared
  predicate, not a regex per hook (the `split_shell_commands` lesson). (3)
  *No `kit.json` key*: the path is a constant, so no schema surface to keep in
  three places. Promotion test passed with evidence: five of six registered
  repos ship the same `/tmp/test-failures.txt` skill. Left alone on purpose:
  test-suite tempdirs and installer `mktemp` (self-cleaning internals), and the
  `guard_dangerous_commands` `rm -rf` block (see ISSUES).
- 2026-10-20 — **Boot automation keeps its shape on native Ubuntu; only the WSL
  assumptions go.** The OS changed from WSL to Ubuntu and the owner asked for the
  reboot auto-start to follow. Calls made: (1) *Keep the root system unit, not a
  user unit with `loginctl enable-linger`.* Both start at boot with no login, but
  the install already needs root (tmux, and the apt step), the chain was verified
  live on this shape, and a rewrite would trade a proven design for a different
  one with no gain. (2) *Keep the apt step despite `unattended-upgrades` being
  enabled.* It was an explicit owner requirement ("run update and upgrade, then
  start the sessions") and the owner chose the OS move knowingly; but the old
  justification was false on native Ubuntu, so the doc and the script now say
  plainly that it overlaps unattended-upgrades, may install a kernel, and never
  reboots. The opt-out is deleting the deployed script — the orchestrator
  already skips a missing one — so no new knob. (3) *Rename `wsl-*` with no
  migration code:* checked `/usr/local/sbin` and `/etc/systemd/system` — nothing
  of the old chain exists on this machine, and a future need is not a reason.
  (4) *Delete the Windows recipe instead of keeping dead branches for it,* but
  leave a pointer to the commit that has it and a one-line WSL warning in the
  installer, so the one silent failure (a WSL host whose unit never fires) is
  not silent. (5) *Report, don't build, the trust preflight:* an untrusted repo
  path strands its session invisibly; that is worth a launcher check, but it is a
  new feature and the ask was an OS change.

- 2026-10-14 — **A hook that mirrors into "the repo" must say which checkout
  it means, and refuse the ones it cannot make durable.** `artifact_sync`
  resolves the repo from its own file, so a session rooted at main writes into
  main however it was launched, and `commit()`'s protected-branch refusal ran
  after the write, leaving the files behind. The skip is on the write, not the
  commit, and it names its consequence because the alternative failure is a
  mirror that quietly stops being updated. A `kit.json` key would not help:
  `commit`/`dir`/`enabled` either keep the bug or lose the mirror.

- 2026-09-26 — **A per-checkout ledger cannot represent per-session state, no
  matter how carefully it's cleared.** `docs_contract`'s pending-flags file
  was designed around one session editing a working tree at a time. Once a
  project's own workflow puts two sessions on the same checkout — a
  reviewer watching a builder, or two implementers on independent packages
  of one branch — a session that only reads gets blocked at its own Stop
  by flags a DIFFERENT session raised, because the file has no concept of
  whose flag is whose. The fix is not a smarter clearing rule; it's giving
  each session its own file, keyed by the `session_id` the harness already
  puts on every hook payload (and exposes as `CLAUDE_CODE_SESSION_ID` for
  the CLI flows that have no payload). Any future per-session engine state
  should default to this shape rather than a shared file with a
  same-session check, which only detects the SAME session changing, not
  two DIFFERENT sessions colliding.
- 2026-09-02 — **A local commit nobody pushes is not free.** `weekly-hygiene` committing to `main` and never pushing looked like the conservative choice — it touches no remote, so it cannot break anything. It broke `kit-propagate`, which needs the kit on a synced `main`, in 19 of 27 runs. The cost of an unpushed commit is not zero, it is deferred onto whoever next has to reconcile the branch — and here that was the owner, by hand, every week, because the same ruleset that keeps Claude off `main` also stops Claude from clearing it. Where a repo's whole workflow is branch-and-PR, the automation has to use it too; an exception for 'doc-only' changes is where the divergence came from.
- 2026-09-02 — **The script cuts the branch and pushes; the model only commits.** The obvious implementation was to tell the headless model to branch, commit, push and open the PR. That would mean widening its `--allowedTools` to include network and `safe-push` — giving an unattended weekly cron agent push rights to five repos to fix a bookkeeping problem. Branch creation, push and PR are deterministic bash instead, and the model's grant is unchanged: local tools only. Capability follows the actual need, not the convenience of putting the whole task in one prompt.
- 2026-09-02 — **A pushed branch with no PR must be named, never swallowed.** `kit-propagate` learned this on 2026-08-27: a transient network failure between push and PR-create left grade5 with an orphan branch, and because the pending-branch check matches on the branch, that repo was skipped as 'PR pending' for a PR that did not exist. Hygiene has the identical two-step and inherits the identical trap, so it reports the orphan with the branch name rather than logging a generic failure. The same reasoning gives it `restore_branch`, which says so when a checkout cannot be put back instead of silently leaving a repo parked on a hygiene branch.
- 2026-09-01 — **Automating a step without automating its configuration automates nothing.** `deploy_command` was correctly designed as an opt-in seam (2026-08-27) and then left empty in every profile, so "artifacts deploy automatically" was true only in repos where someone had hand-edited `kit.json`. It reached three of six, and the two that missed out reported a successful publish on every run. The seam was right; the mistake was treating profiles — the kit's own per-project configuration layer — as if they were the project's to fill in. A default that must be typed once per repo is not a default.
- 2026-09-01 — **The kit ships the seam and the relevance gate; the machine supplies the destination.** Profiles needed a deploy command, but the only concrete one is homelab infrastructure (Proxmox, CTID 102, an nginx LXC, artifacts.kularia.net) that DECISIONS 2026-08-27 correctly keeps out of the kit. Hardcoding `/home/ubuntu/homeassistant/ops/lxc/deploy-artifacts.sh` into shared profiles would have shipped a per-machine absolute path to every clone and made four repos' deploys depend on a fifth being checked out at one exact path, with nothing detecting the break — which is what DevContainer's kit.json does today. A kit-owned dispatcher in the machine layer resolves the implementation instead. This is the promotion rule's own prescription: gate a kit artifact by relevance at use time, never by excluding it from the kit.
- 2026-09-01 — **The dispatcher exits NON-ZERO when unconfigured, and that is the point.** Exiting 0 with a friendly note would reproduce the exact bug being fixed — a publish reporting success having posted nothing — only now in every repo instead of two. `artifact_sync` runs the deploy advisory and AFTER the commit, so a non-zero exit costs a visible warning line and never the artifact. A repo that must never publish says so explicitly with `deploy_command: ""`, and the policy patch treats that empty string as a decision to preserve, not a gap to fill.
- 2026-07-29 — **force-with-lease allowed, bare force never; lease-to-default-branch never.** Rebase conflict resolution needs to rewrite feature-branch history, so safe-push and guard_dangerous_commands now permit --force-with-lease/--force-if-includes (the forms that abort if the remote moved unseen). Bare --force/-f stays blocked (blind overwrite). The owner-only-main invariant is preserved by safe-push's protected-branch check running BEFORE the push — even a lease to main/master is refused. Owner asked to "allow push + force-with-lease"; the one literal deviation is that force-with-lease to main is still refused, because rewriting default-branch history would break the invariant everything else rests on.
- 2026-07-29 — **pr-rebase resolves conflicts via a headless session, not `git rebase -X`.** Blindly picking a side on a code conflict ships wrong logic; conflict resolution needs judgment + gate verification. Cheap API detection (dirty state), AI only for the actual resolve, force-push-with-lease only on green, owner still merges.
Format: `- YYYY-MM-DD — decision — why`

- 2026-08-30 — **A pre-stack profile states its own inertness rather than guessing at globs.** percale has no framework, so any `source_patterns` would be invented for files that do not exist — and a wrong glob is worse than an empty one, because it silently classifies the wrong things. Empty is the honest value; the cost is that the docs contract does not fire, which is exactly the kind of silence this kit keeps getting bitten by. So the profile's `_note`, the project's STATE, its ISSUES and its CLAUDE.md all say it in different words. Configuration that disables a guarantee has to announce itself in the places someone will actually be reading when it matters.

- 2026-08-30 — **A repo's kit stamp is read from `origin/<base>`, not from its checkout.** The checkout reports whichever branch someone happens to be standing on, which is not a fact about the repo; an update PR is cut from `origin/<base>`, so that is the only reading of "behind" that matches what the tool would do about it. Overstating was harmless (the run just reports stamp-only and opens nothing), but the same flaw understates for a checkout ahead of origin — which silently skips a PR the repo needs. The kit half of this function already said "the REMOTE default's tip — authoritative, never the local HEAD"; the repo half simply had not caught up.
- 2026-08-30 — **`.memory/GOTCHAS.md` does NOT get the union driver — measured, not assumed.** A rebase conflicted there and the file looked append-only, which is exactly the argument for union. The history says otherwise: across four repos, 4 of 26 commits touching GOTCHAS deleted lines, and every repo but the kit has at least one. Entries get corrected and retired in place, so union would merge two versions of the same entry into something neither side wrote — and do it silently. It keeps conflicting, for the same reason ISSUES/IDEAS/VERIFY do. The general rule: union is earned by evidence of append-only history, never by a file's appearance during one conflict.

- 2026-08-30 — **Un-ignore what the kit writes; never `git add -f` it.** A deny-by-default `.gitignore` is a repo stating its intent explicitly, so the kit adds a matching `!` line the repo can see and audit, instead of forcing a tracked-but-ignored file into the index — which works and then traps whoever edits it next, because the file's own repo claims it is ignored. Same reasoning as the artifact_sync warning: say what is lost and what to do, in the repo's own vocabulary.

- 2026-08-29 — **A policy patch must declare the paths it touches; staging is not allowed to assume `.claude/`.** `git add .claude` encoded an assumption that was true of every patch until one wasn't, and the failure was silent in the worst way — the run logged the patch applying, then logged `[ok] no material changes`, and discarded the work. Same shape as the artifact_sync gallery bug: something generated, then omitted from the commit set, and reported as success. The rule that generalises is to derive the commit set from what was actually written rather than from a fixed prefix.

- 2026-08-29 — **Union merge for append-only ledgers, and ONLY for those.** The conflict is structural — a contract that mandates a changelog line plus a newest-first file means every branch edits the same position — so it recurs forever without a merge driver. Union is safe exactly where the contract says "append-only, never edited", and unsafe everywhere else: on `ISSUES`/`IDEAS`/`VERIFY`, whose items are checked off in place, it would silently duplicate a line both sides touched instead of stopping. Those keep conflicting on purpose. The kit repo had been running this on itself since before the snippet existed and never shipped it — one repo holding the answer while five kept hitting the problem.

- 2026-08-29 — **An unresolved state is reported, never read as the benign one.** `mergeable_state == "unknown"` means "GitHub has not decided yet", and the old code collapsed it into the same branch as "clean" — so the resolver's silence could mean either "nothing to do" or "we asked too early". Those must not share an outcome in a tool whose whole job is noticing conflicts. Polling resolves nearly all of them; the residue is logged. Same principle as the artifact_sync gitignore fix: when two states produce identical output and opposite meanings, the tool has to distinguish them.

- 2026-08-29 — **Isolation belongs around the per-repo loop body, not on individual calls.** #31 hardened the one call that had failed and declared the class of bug fixed; the next failure came through a different call in the same loop and killed the run identically. Handling each known failure point is unbounded work that a future edit silently undoes — wrapping the iteration is bounded and holds for steps nobody has written yet. The specific push handling stays as well, because a refused push deserves a message that says so rather than a generic one.

- 2026-08-29 — **The test asserts the invariant, not the incident.** The obvious test for a forgotten file is "assert the gallery is in the pathspec", which passes forever and catches nothing else. The one that ships walks the written output tree and asserts every file falls under some committed path — so the next generated file added to this hook is covered before anyone thinks to test it. Verified by reintroducing the bug: the specific assertion and the general one both fail, and the general one names the missing file.

- 2026-08-28 — **A successful write is not a successful mirror, and the hook must say which it got.** `artifact_sync` treated "files written" as the success condition, so a repo whose `.gitignore` swallowed the output got a cheerful "mirrored into the repo" while nothing was retained. The distinction costs one `git check-ignore` call and is the difference between the feature working and appearing to work — the failure is invisible precisely where durability was the point, since everything looks right locally until someone clones.

- 2026-08-27 — **The deploy step is advisory, and runs AFTER the commit.** Ordering is the whole safety argument: by the time `deploy_command` runs, the artifact is written to disk and committed to git, so an unreachable host, a typo in the command, or a 300s hang costs a stale web page and nothing else. The inverse (deploy first, or treat failure as fatal) would let a homelab outage lose an artifact that had already been published — trading the durability the hook exists to provide for the convenience it was added for.
- 2026-08-27 — **`deploy_command` is a shell string in kit.json, not a kit-owned deploy tool.** The homelab's `deploy-artifacts.sh` is genuinely project-bound infrastructure — Proxmox host, CTID 102, an nginx LXC, `artifacts.kularia.net` — exactly what the promotion rule says stays put. The kit ships the *seam*, not the destination: a shell string at the same trust level as `quality_commands` and `gates.commands`, empty by default. That way a repo serving artifacts over S3, GitHub Pages or scp needs no kit change at all.

- 2026-08-27 — **`gh` is authenticated once from `~/.secrets/github-pat`, and `verify_gh` checks the credential rather than the binary.** Documenting where the key lives is not the same as wiring it: every Python machine tool reads the PAT file directly, but `gh` is an external binary that knows nothing about it, so bare `gh` failed with "not logged into any GitHub hosts" while the bootstrap step reported green. Two fixes: `gh auth login --with-token < ~/.secrets/github-pat` persists it once (no interactive flow, no new credential minted), and `verify_gh` now runs `gh auth status` with `GH_TOKEN`/`GITHUB_TOKEN` unset — testing the PERSISTED credential, not whatever the current shell happens to export. Presence is not usefulness: an installed-but-unauthenticated `gh` passes a binary check and then strands the first session that needs a PR, which is the exact failure the tool was added to prevent.

- 2026-08-27 — **A skip that reads remote-tracking refs must fetch with `--prune`.** Not tidiness: the refs the skip trusts are a local cache that a plain fetch never invalidates for deleted branches, and GitHub deletes the branch on every PR merge. Making the skip match a PREFIX removed the accidental self-healing the exact-name check had (a moving kit head changed the name each run), converting a stale ref from a one-run annoyance into a permanent silent skip. The general lesson: when a check gets *broader*, re-examine what was keeping its inputs fresh — the old narrowness may have been doing that work.
- 2026-08-27 — **Anything after the push must not raise.** `create_pr` runs when the branch is already on the remote, so an escaping exception does not merely abort — it leaves state (a pushed branch) that the next run misreads as a pending PR, skipping the repo indefinitely. Failures past the point of no return get retried, then reported with a recovery command; they never propagate as exceptions.

- 2026-08-27 — **`gh` rather than a kit-owned `pr-open` tool.** A `tools/pr-open` verb was the obvious kit-shaped answer (the machine layer owns the credential, sessions call a verb) and would have cleared the promotion bar on its own — five repos, all needing PRs, none able to use `gh`. Rejected once `gh` was actually installed: it covers PR *and* issue *and* review work, is maintained upstream, and needs no kit code to keep current, while `pr-open` would have been a permanently thinner reimplementation the kit had to carry. (Superseded in part 2026-08-27: this entry originally also claimed `gh auth login` would mint a SECOND credential. True of the interactive OAuth flow, false of `--with-token`, which stores the PAT you hand it. The real tradeoff is one file vs the same token copied into a second file — a weaker argument than the one recorded, and the copy is what makes bare `gh` usable at all.) The machine layer's job here is to make sure `gh` is PRESENT and authenticated from the credential it already owns, not to replace it. Recorded because the reasoning ("this clears the promotion bar") pointed at building something the right call was to not build.
- 2026-08-27 — **A repo has at most ONE pending kit update, whatever kit head it names.** The skip was keyed on the current kit HEAD, which silently assumed kit main does not move between propagation runs — false the moment a PR merges mid-run. Keying on the branch PREFIX makes the invariant the real one: one outstanding kit-update PR per repo, so a repo never accumulates overlapping updates that conflict with each other. The cost is that a genuinely newer kit change waits for the pending PR to merge, which is correct — it is the same change plus more, and merging the older one first loses nothing.
- 2026-08-27 — **Timeouts are split local vs network, and a per-repo timeout no longer aborts the run.** One flat budget treated `git rev-parse` and `safe-push` as the same class of operation. They are not: on this machine a single remote round-trip costs ~13s, so anything touching the network needs a budget an order of magnitude larger. Equally important, a slow repo must degrade to a skip, not a traceback — the first run lost four repos to one repo's push.

- 2026-08-27 — **The wrapper shell for an artifact fragment is minimal, not opinionated.** `_markdown` already had `_HTML_SHELL`, which sets its own font, colors and measure — correct for rendering a bare markdown file, wrong for wrapping an artifact, which ships its own complete design. Reusing it would have made every mirrored artifact render subtly unlike its published self. `_FRAGMENT_SHELL` carries only the reset the artifact host itself applies, so `index.html` looks like the live page. Same reasoning homeassistant's `artifacts/build.py` reached independently.
- 2026-08-27 — **`index.html` per artifact directory, rather than `<slug>.html`.** Both make the artifact viewable; only the former makes the tree servable, because every static server resolves `/<slug>/` to `index.html` with no config, rewrite rules or build step. The owner is hosting artifacts locally via a static npm server, so "openable from disk" and "servable as a site" needed to be the same file. It also removes a redundant file for markdown sources, whose source is already the readable form.
- 2026-08-27 — **The kit absorbed homeassistant's fragment-wrapping insight, not its workflow.** That repo built `artifacts/src` + `build.py` -> `dist/` with a hand-maintained README table and manual publish. The wrapping is the genuinely reusable part and is now kit-wide; the manual half is superseded by `artifact_sync`, which captures on publish, is idempotent on `artifact_id`, and regenerates its own index. Two repos solving the same problem separately is the promotion signal; taking only the durable half is what stops the kit accreting one repo's workflow.

- 2026-08-27 — **update.sh REPORTS unwired hooks, it does not wire them.** Auto-merging into `settings.json` would make the updater edit a project-owned file, contradicting install.sh (which writes settings.json only when absent and otherwise prints a manual-merge instruction) and risking clobbering per-project matcher tuning. Printing the exact paste-ready block, with event and matcher taken from the kit template, turns a silent inert hook into a one-paste fix while leaving the file the project's own. health-check already catches the drift; the gap was delivery UX, not detection.

- 2026-08-27 — **The as-installed baseline for a project-owned file is the kit COMMIT in `.claude/kit-version`, not a new manifest.** Refreshing commands needs to tell "stale kit version" from "project customized it", and both merely differ from the current template. A hash manifest would have needed seeding, leaving all five existing repos without a baseline — the repos that actually have the problem. `update.sh` runs inside the kit repo, which has that commit's history, so `git show <commit>:templates/commands/<x>.md` reconstructs the as-installed file for free and works on every existing repo today with no migration. Every ambiguous case (no baseline, unresolvable sha, kit did not ship the file then) is treated as customized and left alone; `install.sh --force` stays the deliberate way to adopt the kit version.
- 2026-08-27 — **`mcp-audit` is a machine tool, not a kit template.** The clutter is machine-scoped: `~/.mcp.json` is an ancestor project-scope file, so with `enableAllProjectMcpServers` every server it names activates in every repo beneath it — which is why all five repos carried the same eight unused servers. Putting those names in a kit template would encode one machine's setup into every project's install. It reports only and never edits settings: disabling has per-project blast radius and no single off switch exists that would not also kill the servers in use.
- 2026-08-27 — **Both HTML and Markdown are kept for every artifact, but only one is authoritative.** They do different jobs — HTML is what you open in a browser, Markdown is what reads and diffs in a PR — so keeping one would lose a real capability. The kit is stdlib-only, so neither conversion is faithful (md→html renders a documented subset; html→md is a lossy text digest). Rather than pretend to round-trip, the *published* format is stored byte-for-byte as the source of truth and the counterpart is generated with a "do not edit" banner. Owner chose this over a metadata-only sidecar, accepting the approximation.
- 2026-08-27 — **artifact_sync is keyed on `artifact_id`, never the filename.** The same artifact republishes from the same temp path (so filename cannot distinguish artifacts) and a retitled artifact changes slug (so filename cannot identify one either). The tool response carries a stable `artifact_id`; a directory whose `artifact.json` holds it is reused. This is what turns 37 publishes into 2 directories instead of 37.
- 2026-08-27 — **Artifact commits are pathspec-scoped and auto-commit is ON by default (owner's call).** A hook committing mid-session can sweep up unrelated staged work, so the commit is `git add -- <artifact paths>` followed by `git commit -- <artifact paths>`: whatever else sits in the index is untouched. It refuses on a protected branch, on detached HEAD, and mid-merge/rebase, and never pushes. Recommendation was write-only with no commit; the owner chose auto-commit, and the scoping is what makes that safe. The staging step is not optional — on first publish every file is untracked and a bare pathspec commit fails.

- 2026-08-03 — **A reply belongs where the comment was made; an addressed thread is resolved, never silently** (owner rule). Inline review comments are answered *in their thread* — never a new review comment on the same line, which opens a second thread beside the owner's, and never a general PR comment. Conversation-tab comments have no thread (a GitHub platform limit, not a choice), so they get one general comment that quotes what it answers. The capability was already granted; only the instruction was missing, which is why the fix is mostly wording — but a granted tool nobody is told to use is not a feature.
- 2026-08-03 — **Thread resolution lives in a machine tool (`pr-thread`), not in session prompts, because it is GraphQL-only.** REST cannot resolve a review thread and no MCP tool exposes `resolveReviewThread`, so the alternative was teaching each headless session to hold the PAT and hand-write GraphQL — which breaks "Claude never handles secret values" and puts a credential in a prompt. `safe-push` is the precedent: the machine layer owns the credential and the policy, sessions call a verb.
- 2026-08-03 — **`pr-thread resolve` refuses unless a reply was posted first**, detected by the `GunAsh-` marker the poller already mints. "Reply, then resolve" was going to be a line in a prompt, and a rule that lives only in a prompt holds until the session is distracted; this makes it mechanical at no extra cost. Authorship cannot be used for the check — automated replies post under the owner's PAT, so the owner and the automation are the same author — which is exactly why the marker exists.

- 2026-08-01 — **A process another EXISTING repo could implement today belongs in the kit; the bar is a second repo, present-tense, and the question is asked ACTIVELY** (owner rule). Three candidate bars were considered and two rejected. *"True for EVERY project"* (the wording `/retro` actually shipped) is too high — it rejects the same day's self-hosted-runner guidance, which serves mylantite and meritick but not homelab or grade5. *"Could a second repo use this?"* is too vague — it invites promotion on speculation, which fills a shared kit with artifacts nobody uses and everybody must read past. The rule is therefore **present-tense and evidence-based: name the existing repo that could implement it right now, or that already has its own version.** If you cannot name one, it stays where it is; **a future need is not a reason to promote** — when that repo actually needs it, promote it then, which is the same work done with evidence instead of a prediction. Existing duplication is the strongest signal and means the promotion is *overdue*: three forked copies of `split_shell_commands` lived in this engine, only one had learned to extract `$(…)`, and the gap let a push reach a protected branch the same day. Applicability is not universality — gate a kit artifact by relevance where it is used, never by excluding it from the kit. Made operational rather than aspirational: `/retro` step 4 and `/idea` step 5 ask *which existing repo could implement this right now?* as an explicit step, and both `CLAUDE.md`s (kit + project template) carry it — a promotion rule that lives only in a diagram is noticed passively, which is the same as not at all. Genuinely project-bound things (a repo's schema, business rules, infrastructure names) stay put.

- 2026-08-01 — **Heredoc bodies are DATA and are stripped before splitting; extends the 2026-07-23 quoted-span rule.** Once newline became a separator, every line of a `git commit -F - <<'EOF' … EOF` message parsed as a command, so a commit message *about* pushing to main blocked its own commit. The opening line is still a command and is kept; the body is dropped; a real command after the terminator is still found. Correction to the same morning's "over-split, never under-split — a false positive is cheap": cheap only where the false positives actually FALL, and these fell on writing about the guards, i.e. the very next commit after changing them. Ask where a tradeoff's cost lands, not just how big it is.

- 2026-08-01 — **The kit is installed on itself by WIRING at `engine/hooks/`, never by copying the engine into `.claude/hooks/`.** Every other target gets a copy; here a copy would be a second engine that drifts from the one under active development — edit `engine/hooks/x.py` and the repo would keep enforcing the stale copy, which is exactly the bug class fixed twice on this same day (three forked command splitters that let a push through; a daemon serving pre-update hooks). `update.sh` refuses the kit repo anyway, so nothing would ever refresh that copy. This does NOT breach "copy, never symlink": that rule exists so every installed TARGET works standalone in a clone or CI, and the kit cannot be standalone from itself. Works with zero engine changes because `engine/hooks/` sits at the same depth as `.claude/hooks/`, so `PROJECT_ROOT = dirname(dirname(HOOKS_DIR))` is unchanged — `health-check.sh` therefore DERIVES the hooks directory from the wiring rather than assuming a fixed path.
- 2026-08-01 — **Anything that changes how a hook behaves belongs in `hooks_signature()`, not just hook code.** `load_kit()` memoizes per process, so an edited `.claude/kit.json` left a long-lived daemon enforcing the old gates, protected branches and source patterns. The morning's staleness check watched `hooks/*.py` only and was incomplete for exactly the reason it was written. Rule for future engine state: if a running daemon's behavior depends on a file, that file is part of the signature.

- 2026-08-01 — **Shell-command splitting is ONE implementation in `_constants.py`; no guard may define its own.** Three guards each carried a private copy and they had already drifted (40/56/40 lines — only `guard_dangerous_commands` ever learned to extract `$(…)`), which is precisely how the 2026-08-01 push bypass survived: a security parser with three forks gets fixed in one of them. Enforced by a test that fails if any `guard_*.py` re-defines `split_shell_commands`.
- 2026-08-01 — **Security splitters OVER-split, never under-split.** An extra fragment costs at most a false positive; a missed fragment is a bypass, and the guards are the last line before an owner-only action. Splitting therefore covers `&&` `||` `;` `|` `&` newline plus `(` `)` `{` `}` and backticks, and each fragment is additionally emitted with leading shell keywords (`do`, `then`), wrappers (`sudo`, `command`, `nohup`, `env`) and `VAR=value` prefixes stripped — otherwise the keyword or wrapper becomes the command word a guard inspects. MIS-splitting is not a safe form of over-splitting, so `&` stays literal after `>` (`2>&1`): a mangled `git push 2>` changes which token reads as a destination and could flip a block into an allow. Both the raw and stripped fragments are returned, because some guards match whole command lines and others inspect the first token.
- 2026-08-01 — **A local `git commit` on a protected branch stays ALLOWED; the push is the gate.** `weekly-hygiene` deliberately commits `.memory/` on the default branch and never pushes, so blocking local commits would break the kit's own automation. Pushing is what makes work shared and what the owner-only rule protects — which is exactly why the push gate having a hole was the real defect.

- 2026-08-01 — **Hook WIRING propagates as a kit-propagate policy patch, never by relaxing `update.sh`.** `update.sh` must keep its absolute never-touch guarantee on project-owned `settings.json` — that guarantee is exactly why the file is safe for a project to customize (homeassistant wires a project-local `guard_lint_md` there), and a hard rule with an exception is a soft rule. But a kit change that wires an EXISTING hook onto a NEW event then reaches installed repos as dead code: the module updates and nothing calls it. `kit-propagate` already owns this class of problem via `patch_attribution`; hook wiring joins it as a strictly ADDITIVE patch (append a missing (event, matcher, hook) triple; never remove, reorder, or touch a matcher group the template doesn't define). Corollary for reviewing kit changes: **"does this work on a fresh install" is the wrong question — the installed base is the population that matters**, so a settings-template change is not shipped until its upgrade path is verified.

- 2026-08-01 — **A diary entry is scoped to a change (branch/MR), not to a day** (owner rule; `diary_scope: "branch"` is the default). A day is an arbitrary boundary for work that spans days and interleaves with other work; a change is the unit people actually reason about and review. Keyed on the BRANCH, not the PR number, because the number doesn't exist when the work starts — which is exactly when the first entry must be written. The filename keeps a date prefix (`YYYY-MM-DD-<branch-slug>.md`, dated when the branch's diary started) so entries still sort chronologically. Falls back to the dated file on a detached HEAD or outside a git repo: a diary keyed on a branch that doesn't exist is worse than a dated one.
- 2026-08-01 — **The diary is enforced at `git commit`, not only at session end** (owner rule: "it should not wait till the end"). The Stop gate is by construction the end, so a diary it enforces is always a reconstruction; a commit is a natural checkpoint that is *not* the end, and is exactly when the reasoning is still loaded. Only `decision`/`discussion` flags gate a commit — a plain `code_change` rides to Stop — because a blocking hook that interrupts routine commits with nothing useful to say is how a guard teaches people to work around it.
- 2026-08-01 — **Docs-contract freshness compares mtimes at whole-second resolution, inclusively** (`touched_since()`). Filesystem mtime granularity is not guaranteed finer than one second, so the previous strict float comparison intermittently judged a diary written milliseconds AFTER a flag to be older and blocked correct work — and it targeted the fast path, since `/decide` now writes the diary in the same turn. A sub-second window where a just-before write counts is a rounding error; a gate that fires on correct behavior teaches people to distrust it, and this one blocks commits. Corollary: an intermittent failure in a gate's tests is a correctness report, not noise — this surfaced as a 1-in-8 flake.
- 2026-08-01 — **A matcher copied from an advisory hook into a blocking one must be re-tightened.** `guard_commit_message` detects commits with `\bgit\s+commit\b`; reusing that in the blocking pre-commit diary gate made `echo git commit` wedge an unrelated command. Blocking hooks anchor to a command boundary (start, or after `;`/`&&`/`||`/`|`/newline). Precision requirements scale with the severity of what a match triggers, so matcher reuse across severity levels is never a free refactor.

- 2026-08-01 — **A stale daemon retires itself; it never reloads in place.** `importlib.reload` cannot re-evaluate already-imported `_`-internals, so a "reload" would leave hooks half-old and half-new — worse than either. The daemon instead detects that its hook files changed, gives up its endpoint, and exits; the client direct-execs the current on-disk code for that call and boots a fresh daemon for the next one. Correctness (always the on-disk rules) beats warm-start latency for exactly one call. Rejected alternative: a watchdog thread polling mtimes — the per-request check is free, has no thread to leak, and can't fire between the check and the call it protects.
- 2026-08-01 — **A retiring daemon's cleanup is ownership-checked (PID file must still name it).** The old unconditional `unlink(SOCKET_PATH, PID_FILE)` in the shutdown path deletes whatever is at those paths — including a successor's socket, stranding a live daemon nothing can reach. Any handover between processes sharing a well-known path needs this check; it is not specific to the staleness feature (it was a latent race in every restart).
- 2026-08-01 — **`health-check.sh` is kit-owned machinery installed into every target, not a kit-repo-only script.** A check that only exists in the kit checkout cannot run from a cold clone or CI, and — worse — the copy targets *did* have was never refreshed, so a fixed-upstream bug stayed red in every repo forever. It ships to `.claude/scripts/` under engine semantics (overwrite always, refreshed by `update.sh`), which is safe precisely because it is self-contained: it reads only `TARGET_DIR`.
- 2026-08-01 — **session_boot reports drifted roster formats instead of normalizing or ignoring them.** The kit's `- [ ]` convention is right, but a counter that only understands it reports a confident **0 open** for a repo that drifted — the most dangerous possible answer, since "0 open" is exactly what a healthy repo looks like. The counter falls back to dated-bullet entries and the banner says the format drifted, so the session sees both the real count and the reason it needed a fallback. Not auto-rewriting the file is deliberate: `.memory/` is knowledge, and a hook must never silently edit it.

- 2026-07-29 — Hook wiring must be cwd-INDEPENDENT: `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/_client.py" <hook>` (supersedes the 2026-07-23 relative-wiring decision) — the relative form resolved against the shell cwd, so when a session's persistent Bash cwd drifted into a subdirectory EVERY hook failed ("can't open .../<subdir>/.claude/hooks/_client.py"); `$CLAUDE_PROJECT_DIR` is provided by Claude Code as the project root on every hook run and expands because hook commands run through a shell, keeping the portability the relative form was chosen for (no hardcoded absolute or per-machine paths) while removing the cwd dependence. Wiring-only: the engine derives its own paths from realpath(__file__). Forwarding shims that copy `_client.py` into subdirectories are rejected — they scatter dispatcher copies and paper over the bug.
- 2026-07-29 — Accessibility is compulsory in every app (owner rule): WCAG 2.1 AA is a required quality gate wired into ceremony levels (standard/full/critical), never an audit afterthought — encoded per the "owner-stated conventions become architecture tests" doctrine as an a11y gate pattern (kit.config.example.{json,md}), engineering principle §9, and MANDATORY reviewer/QA checklist passes; wherever the stack allows an executable check (eslint-plugin-jsx-a11y, axe/pa11y, template linting) the concrete command is named in the gate, and a change with no user-facing surface records N/A with justification, never a silent skip.
- 2026-07-29 — Design direction lives in-repo; the cloud artifact is a mirror (owner rule): each app keeps its canonical design-direction document in `.memory/references/design-direction*`; every design decision updates the repo doc FIRST in the same session (docs-contract style — CONVENTIONS rule + /decide step 7), and the published claude.ai artifact is regenerated FROM the repo file afterwards, never edited directly — why: account portability; the repo survives account switches, a cloud artifact does not.
- 2026-07-23 — `.memory/cache/` survives clones via a TRACKED `cache/.gitignore` (`*` + `!.gitignore`); no root-level `.memory/cache/` ignore line anywhere — a parent-dir exclude makes re-including the mechanism file impossible, so the two approaches cannot coexist. install.sh scrubs the legacy root line and seeds `.gitkeep` into empty `diary/`/`auto/` so the whole installed layout round-trips through git.
- 2026-07-23 — Daemon runtime files all share the `.daemon.` prefix (`.daemon.sock/.pid/.log/.start_attempt`) — one gitignore glob (`.claude/hooks/.daemon.*`) covers present and future runtime files; never introduce a `.daemon_*` (underscore) name.
- 2026-07-23 — guard_dangerous_commands matches filesystem/git patterns with quoted spans blanked, but SQL and env-staging patterns against the raw string — commit messages that mention `rm -rf` must pass, while `mysql -e "DELETE FROM x"` and `git add ".env"` (quoted forms are the normal shapes there) must still be caught. WHERE-less DELETE mirrors the WHERE-less UPDATE rule instead of an end-anchor a closing quote can defeat.

- 2026-07-23 — Install by COPY, never symlink — target repos must be self-contained and survive the kit repo moving, breaking, or being absent; symlinks also break in containers and on fresh clones, and hooks resolve PROJECT_ROOT via `realpath(__file__)`, which a symlink would point at the wrong repo.
- 2026-07-23 — Fail-open vs fail-closed split in `_client.py` — advisory hooks exit 0 with a stderr warning on any engine/hook crash; only `guard_dangerous_commands`, `secret_scanner`, `guard_protected_merge`, and `docs_contract` fail CLOSED (exit 2). Fixes the v1 flaw where a bug in any advisory hook blocked all tools.
- 2026-07-23 — Machinery/knowledge separation — `.claude/` holds engine+config (kit-refreshable by `update.sh`), `.memory/` holds project knowledge (never touched by updates). `CLAUDE.md` at repo root stays the auto-loaded durable-policy file and points into `.memory/`.
- 2026-07-23 — Always-loaded guarantee via `session_boot` — every SessionStart injects: STATE.md head + staleness warning, open VERIFY/ISSUES counts, newest diary tail, git branch/dirty/unpushed status, and the kit.json `always_load` list with the instruction to Read each before substantive work. The ecosystem loads regardless of task.
- 2026-07-23 — Owner-only protected branches — Claude never merges or writes to main/master in ANY repo; enforced by `guard_protected_merge` (git merge/rebase into protected, `gh pr merge`, push refspecs targeting protected, and github MCP write tools), defense-in-depth behind `~/.claude/bin/safe-push`.
- 2026-07-23 — Full SDLC ecosystem for ALL projects, including the grade5 partnership repo — everything stored in-repo (`.memory/`), per owner directive 2026-07-23.
- 2026-07-23 — Engine hook roster derived by GLOBBING the hooks dir (exclude `_`-prefixed), never a hardcoded list — adding a hook file cannot silently miss daemon registration; `health-check.sh` compares settings.json wiring against the same glob (name-token comparison, `command.split()[-1]`).
- 2026-07-23 — `kit.json` is project-owned after install — installer copies the profile only when missing; profile updates in the kit never overwrite a project's tuned `kit.json`, and `update.sh` never touches it.
- 2026-07-23 — Installer seeds `.memory/` roster ONLY where missing — knowledge is never clobbered; `install.sh` is idempotent and safe to re-run at any time. Existing `settings.json` is never overwritten either (manual-merge diff is printed instead).
- 2026-07-23 — Engine is stdlib-only Python with unittest tests — no pip installs, no venvs; hooks must run anywhere `python3` exists (pytest may not exist on hosts).
- 2026-07-23 — [SUPERSEDED 2026-07-29 by the cwd-independence decision] Hook wiring uses RELATIVE commands (`python3 .claude/hooks/_client.py <hook>`) in tracked `.claude/settings.json` only — portable across machines and clones; per-machine bits (`autoMemoryDirectory`) live in untracked `settings.local.json`.
- 2026-07-23 — jq-free tooling — all JSON work in shell scripts goes through python3 heredocs (jq is not installed on the hosts).
- 2026-07-23 — Stop-gate docs contract v2 — source edits set pending flags in `.memory/cache/pending.json`; Stop is blocked until the matching roster file (CHANGELOG/DECISIONS/diary) is newer than the flag and, when `diary: true`, today's diary entry exists. Loop-guarded via `stop_hook_active`.
