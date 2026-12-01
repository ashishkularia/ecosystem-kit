---
description: Review database or data migrations for safety before they merge — reversibility, destructive operations, locking, ordering, and a real rollback cycle. Use for any change that adds or edits a migration.
argument-hint: "[migration file or directory — omit for the migrations this branch changes]"
---

Review the safety of these migrations: $ARGUMENTS

With no argument, review the migrations this branch adds or changes
(`git diff --name-only <base>...`). If this project has no migrations, say so
and stop.

## What to hold them to

The project's own rules come first: the migrations section of
`.memory/CONVENTIONS.md`, any `.memory/contexts/` doc on the data model, and
`.memory/GOTCHAS.md`. They carry the stack's specifics (key types, soft-delete
rules, naming) and outrank the generic checks below. If `merge_is_deploy` is
true in `.claude/kit.json`, the migration runs in production when the PR
merges, so there is no second chance to catch a problem.

## Check each migration

1. **Reversible.** A down path exists and undoes everything the up path does.
   An empty or missing one needs a written reason.
2. **Destructive operations.** Dropping a column or table, narrowing a type,
   truncating: each needs a plan for the data it removes, a backfill where one
   applies, and a way back.
3. **Locks and duration.** What does it lock, on how large a table, for how
   long? Adding a non-null column without a default, or building an index
   without the engine's concurrent option, can stall a busy table.
4. **Ordering.** Parents before children on the way up, children before
   parents on the way down.
5. **Ownership.** A table holding one user's or tenant's data carries the
   owner key, and that key is indexed.
6. **Uniqueness with soft deletes.** A unique constraint that includes the
   deletion timestamp enforces nothing, because nulls are distinct. It has to
   be a partial unique index over the rows that are not deleted.
7. **Indexes.** They match how the new columns will be filtered and sorted.
8. **Zero downtime.** The code deployed before this migration and the code
   deployed after it both work against the schema in between.

## Prove the rollback

Run the cycle for real: migrate, roll back one step, migrate again. Use the
project's own migration commands, in the container named by `kit.json`
`containers` when there is one, and against the development or test database
only. A migration whose rollback fails is a FAIL whatever else is true.

## Report

A row per check with PASS, WARN or FAIL, then the findings with `file:line`.
State the rollback cycle's outcome with the commands you ran. These fail the
review outright: an unexplained missing down path, a destructive operation
with no data plan, a failed rollback cycle, and any breach of a rule in
CONVENTIONS. Everything else is a warning that needs a written justification.
End with the overall result: PASS or FAIL.
