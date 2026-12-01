# 2026-12-02 — feature/native-commands-agents

## What was asked

After merging the usage-driven changes (#58), the owner asked for the kit's
commands and agents to be optimised "based on what Claude can achieve and do
today as compared to when these were written". Yesterday I had left them
alone, on the grounds that they cost little context. That answered a
different question (what do they cost) from the one now asked (are they still
the right shape).

## What I found

I had Claude Code's current documentation checked before touching anything,
because my own memory of frontmatter fields is not a source. Two findings
changed the picture:

- A file in `.claude/agents/` with no `name`/`description` frontmatter is not
  registered as a subagent. All six of ours were in that state. They "worked"
  only because the conductor told the session to read each file and paste it
  into a spawn prompt.
- A skill is a directory with `SKILL.md`. A flat `skills/<name>.md` is not
  discovered. All seven of ours were flat, so none ever appeared in a skill
  listing; they were read only when another prompt named the path.

So yesterday's "no kit agent was ever spawned" was true for a reason I had
not looked for. It was not that nobody wanted them.

Reading the templates themselves: `/security-audit` told the model to read
three reference files, and `/migration-review` an agent and a context doc,
that the kit has never shipped. They work in mylantite, where those files
exist, and nowhere else.

## What changed

- `/dev` rewritten as the process itself. 24 lines pointing at a 6 KB
  conductor became one 6.4 KB command that needs nothing else.
- `reviewer` and `qa` rewritten as real subagents. Four agents retired.
- `fix-test-failures` moved to the skill layout with a description. Six
  skills and the team-member protocol retired.
- `/security-audit` and `/migration-review` rewritten stack-neutral.
- `installer/retire.py`, and `update.sh` and `install.sh` handling skill
  directories.
- Commands, agents and skills together: 88 KB before, 41 KB after.

The other ten commands are unchanged. They are short, they already had
descriptions, and what they hold is project process (ledger formats, the
flag-then-write order, the PR thread rules) that the model cannot infer.

## The retire problem

The first design was "delete what the kit no longer ships, if unmodified".
Checking the installed repos showed why that is wrong: five of six have a
customized `/dev` or `conductor.md`, and those still read the files being
retired. An unmodified `architect.md` is still load-bearing if the project's
own conductor spawns it. Hence the reference walk. The price is that only
percale gets the new roster whole; the rest keep the old one until each
ports its customization. That is in ISSUES, and it is the honest state: the
kit cannot decide for a project that its edits no longer matter.

## Also fixed here

The owner renewed the cron token with the command I gave yesterday,
`claude setup-token > file`. That saves the entire interactive screen (68
lines with colour codes), and the CLI rejects it for containing a line break.
My instruction was wrong and I had not tried it. I reduced the file to the
token, and both tools that read it now extract the token from whatever is
there, since the redirect is what anyone would type.

## Review, before the first push

As with #58, a second agent reviewed the three commits before anything was
pushed. It ran the real `update.sh` against scratch copies of all six
installed repos, which I had not done; I had rehearsed on one pristine install
and one synthetic edit. What it found changed the design, not just the code.

- **The mix I would have shipped.** grade5, meritick and homeassistant had an
  unedited `/dev` and an edited `reviewer` or `qa`. Per-file refresh would
  have given them the new `/dev`, which says "spawn the `reviewer` subagent",
  beside an old reviewer file that Claude Code does not register. My own ISSUES
  row described those repos as merely "keeping the old roster". Fix: a command
  and the kit agents it names are adopted together or not at all. A rehearsal
  after that fix then showed the mirror case in DevContainer (own `/dev`, new
  agents), so the rule runs in both directions.
- **The referrers I did not scan.** The reference check read only
  `.claude/{commands,agents,skills}` and the root `CLAUDE.md`. In percale it
  would have deleted `skills/devils-advocate.md` while
  `.memory/references/da-checklist.md` still pointed at it. It now reads every
  tracked file, searching each as hard as its kind warrants.
- **The wordings I did not match.** "the architect agent",
  `subagent_type: "architect"`, a table cell, `agents/architect` with no
  extension: none kept the file. And a skill directory could never be kept by
  name at all, which is the only way such a skill is ever referred to.
- **Rules I dropped with the advice.** Hotfix mode, the personal-data floor,
  asking before a push, and sending QA's unfixed findings to ISSUES were all in
  the files I deleted and nowhere in what replaced them. They are back, in
  `/dev` and `qa`. I had judged those files "generic how-to" as wholes instead
  of reading them line by line for the project rules inside.
- **Two things the old process got wrong that I carried over.** The reviewer
  was told to run `quality_commands.format`, which in two profiles rewrites the
  author's files and then reports them clean. And reviewer and qa both ran the
  full suite at once, which deadlocks mylantite's test database. Both fixed.
- **The token reader** returned a truncated or stale token for a wrapped
  token, a colour code inside it, or two screens in one file. Rewritten, and
  now one test feeds the same nine files to both tools.

Then the end-to-end test I wrote for the bundle rule failed for a reason
nobody had looked for: after one update, an old-but-unedited `/dev` was
reported as customized. The updater compared files with the single commit in
`kit-version`, and that stamp moves on every run, so a file skipped once could
never match again. It is why so many commands looked customized when I
surveyed the repos this morning; in DevContainer six of the seven were simply
stale. "Unmodified" now means equal to any version the kit ever shipped at
that path. That fix was hiding a second one: `git log | grep -q` under
`pipefail` fails exactly when grep finds its match and exits early.

What I take from two reviews in two days: both times my tests passed and the
design was wrong at its edges, and both times the reviewer found it by running
the thing against the real repositories rather than reading it. A rehearsal on
the real population belongs before the review, not in it.

## Checked

- 418 tests pass (389 on `main`). New files: `test_retire` (19),
  `test_templates` (5), `test_update_roster` (4, running the real installer
  and updater); the token case in `test_weekly_hygiene` now covers nine file
  shapes against both tools.
- The real `update.sh` against scratch copies of all six installed repos
  (script kept out of the repo). percale adopts `/dev`, `reviewer` and `qa`;
  the other five keep all three, each with the deciding file named. Exactly
  one file is retired across the six, percale's flat triage skill; everything
  else the kit dropped is kept with its referrer named. No repo ends with
  half of each process.
- A headless `claude -p` in an updated scratch install listed `qa` and
  `reviewer` among its subagent types and `fix-test-failures` among its
  skills, and quoted the new `/dev` description. That is the check that the
  frontmatter is right, made against the product and not the docs. It was
  run on the first version of the templates; the later edits changed their
  bodies, not their frontmatter.
- The renewed token authenticates a headless request.

## Not checked

- The fixes made after the review have not themselves been reviewed by a
  second agent. They are covered by tests and by the six-repo rehearsal, and
  the owner reviews the PR; I judged a third round not worth its cost, and
  that is a judgment, not a result.

- Nobody has run the new `/dev` on a real change. The templates are prose;
  the tests prove their shape and their references, not that the process they
  describe produces better work than the old one. The first real use, in
  percale or wherever a repo adopts it, is the test.
- Whether `reviewer` and `qa` behave well when spawned by `/dev` with the
  brief it describes. They were registered; they were not exercised.
