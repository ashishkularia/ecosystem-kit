---
description: Take a non-trivial change through this repo's development process — classify the risk, plan, build test-first, get an independent review, pass the gates, open the PR. Never merges.
argument-hint: <what to build or fix>
---

Take this request through the repo's development process:

$ARGUMENTS

You lead this change, in this session. You do the thinking and the building
yourself, and bring in another agent only where a second context that has not
seen your reasoning is worth its cost — the independent review in step 4. The
process exists to match rigour to risk. It is not paperwork: skip nothing a
level requires, and add nothing it does not.

## 1. Classify

Read `.claude/kit.json`. `ceremony.levels` maps each level to the gate IDs it
must pass; `gates` defines each gate (its pass criteria and commands);
`ceremony.default` applies when nothing below says otherwise.

| Level | Use it for | Shape |
|-------|------------|-------|
| express | a typo, copy, config, docs, or a one-file fix that existing tests cover | build, then reread your own diff |
| standard | a bug fix, a small feature, a new endpoint | plan, build, independent review |
| full | a major feature, a change across several domains, anything handling personal data, anything that needs end-to-end proof | plan, build, review and QA in parallel |
| critical | authentication or sessions, authorisation, money, a schema or data migration, isolation of one user's or tenant's data, and anything `.memory/CONVENTIONS.md` names critical | as full, and stop for the owner's go-ahead after the plan and again before the PR |

Touching a critical area makes the change critical whatever its size; that is
a floor the owner can raise but not lower. If `merge_is_deploy` is true a merge
is a production release, so when torn between two levels take the stricter.
Raise the level yourself if the work turns out bigger than it looked.

State the level, the one-line reason and the gates it brings, then carry on.
Only critical waits for an answer.

**A production hotfix** that cannot wait is the one exception to the floor. Run
it at standard, on a `hotfix/` branch where `branch_types` has one, and keep
the safeguards that matter: a test aimed at the exact fault, a check by hand
that authentication and data isolation still hold, and a rollback written
down before the PR. Then record a follow-up in `.memory/ISSUES.md` so the
change is reviewed at its proper level once the fire is out. Say plainly that
you are using this exception; never use it to skip ceremony on work that can
wait.

## 2. Understand, then plan

- The session start already pointed you at the always-load files and
  `context_attach` surfaces the domain docs as you touch code. Read what the
  task touches. `.memory/DECISIONS.md` is settled: do not reopen a decision
  without saying you are doing so.
- Find the nearest comparable feature and follow its shape. A new pattern
  where an existing one applies needs a reason, recorded with `/decide`.
- If the request really belongs to another repository, say so and stop. That
  work goes through that repo's own process, profile and gates.
- Express needs no written plan. From standard up, write one before editing:
  acceptance criteria someone could check, the files to touch in dependency
  order with their tests, the effect on data, authorisation and isolation, and
  anything destructive or irreversible together with how it would be undone.
  For full and critical, do the research in plan mode and show the plan.

## 3. Build

- Create the branch first: `<type>/<slug>`, type from `branch_types`. Never
  work on a protected branch.
- Unless `principles.tdd` is `off`, write the test first and see it fail for
  the reason you expect before writing the code that passes it.
- Run checks with the `quality_commands` exactly as written. They already
  carry any container wrapper; an improvised invocation tests something else.
- Build in this session. Hand work to parallel agents only when the units are
  truly independent, and brief each one fully: it sees none of this
  conversation. Integrate their output yourself.
- Record as you go, not at the end: a decision goes through `/decide` when it
  is made, a wrong assumption about the system goes in `.memory/GOTCHAS.md`
  when it is found, and the diary gets a block at each turning point.

## 4. Verify independently

Your own tests prove the cases you thought of. From standard up, the change is
also read by an agent that has not seen your reasoning:

- Spawn the `reviewer` subagent with the request, the acceptance criteria, the
  level, and the base ref to diff against. For full and critical, spawn `qa`
  alongside it, and tell each that the other is running: `qa` then runs the
  test suite and `reviewer` does not, because two suites at once can collide
  on a shared test database.
- Give them the task and the diff, not your conclusions. A reviewer told what
  to find confirms it.
- Fix what they mark blocking. Have substantial fixes reviewed again. A
  finding you decide not to fix now goes in `.memory/ISSUES.md` with the
  reason, so it is deferred on the record and not dropped.

At express, reread your diff once as a reviewer would. Whatever the level, a
change a person will see or use gets run and looked at, not only tested.

## 5. Gates

Run every gate the level lists and report each as PASS or FAIL with the command
that showed it. A gate with no commands is a judgment gate: say what you
checked. Every one must pass, or the work is not finished.

## 6. Finish

- The docs contract: a `.memory/CHANGELOG.md` line, decisions in
  `.memory/DECISIONS.md`, a `.memory/VERIFY.md` entry with acceptance criteria
  for anything that cannot be checked yet, any `.memory/contexts/` doc the
  change made stale, and the diary. The Stop gate holds the session until the
  ledgers have moved.
- Commit specific files with conventional messages. Push the feature branch
  only where this repo's `CLAUDE.md` or the owner's standing instruction
  allows it; where neither says, show what would be pushed and ask first.
  Then open the PR and use `/pr-babysit` to get it green.
- Never merge. The finish line is a green PR waiting for the owner.

Report what changed, each gate's result, what you could not verify, and what
is now the owner's to do. If the same step fails three times, stop and report
it instead of trying a fourth variation.
