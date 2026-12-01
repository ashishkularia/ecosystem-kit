---
name: fix-test-failures
description: Triage a test suite with many failures by root cause instead of one test at a time. Use when a run shows more than about ten failures, after a refactor or dependency upgrade breaks tests widely, or when failures across many files share an error message.
---

Many failures usually mean few causes. One unregistered route or one missing
migration can fail a thousand tests, and fixing assertions one by one before
finding it is wasted work. Find what the failures share first.

## 1. Capture one full run

Run the suite with `quality_commands.test` from `.claude/kit.json`, exactly as
written (it carries any container wrapper), and keep the output:

```bash
<quality_commands.test> > .claude/scratch/test-failures/run-1.txt 2>&1
```

Note the totals. Every later step is measured against them.

## 2. Group by error message, not by file

| What the failures say | Likely cause | Order |
|-----------------------|--------------|-------|
| expected 200, got 404 | route not registered, or caught by a catch-all | first: wiring |
| null where a structure was expected | handler returning the wrong shape entirely | first: wiring |
| table or relation not found | migration not run, or schema mismatch | first: schema |
| expected 200, got 500 | runtime error in the code under test | second: code |
| type error, undefined property | contract drift or a null not handled | second: code |
| mock or stub setup error | test infrastructure | third: tests |
| deprecation or strict-mode warnings | cleanup, not breakage | last |

Count each group (`grep -c "<message>" run-1.txt`). The largest is usually a
cascade from one cause when: fifty or more tests share the message, the
failures span ten or more files, or the error names a framework class rather
than one of the project's own.

## 3. Fix in that order, rerunning between

Fix the wiring and schema causes, rerun the whole suite, and regroup what is
left before touching anything else: most of the list should be gone. Then code
defects, then test infrastructure, then cleanup. Record the count after each
step, so a fix that made things worse is visible immediately.

Before changing any assertion, check the code under test is reachable at all:
is the route registered, the module wired, the schema migrated?

## 4. Confirm

Every command in `quality_commands.test` at zero failures, then `lint` and
`typecheck`, since fixes made in a hurry leave debt.

Report the starting and final counts, each root cause with the number of tests
it accounted for, and anything still failing with the reason. A cause that
traces to a quirk of the environment goes in `.memory/GOTCHAS.md`; anything
left unresolved goes in `.memory/ISSUES.md`.

If the suite was green before a known commit, `git bisect` finds the change
faster than reading failures does.
