---
description: Audit this codebase, or one area of it, for security weaknesses against the project's own security references and the risk checklist. For reviewing only the current branch's changes, the built-in /security-review is the faster tool.
argument-hint: "[area — e.g. auth, billing; omit for the whole codebase]"
---

Audit the security of: $ARGUMENTS (the whole codebase when no area is given).

This is a standing audit of code that already exists. To review only what the
current branch changes, use the built-in `/security-review` instead and stop
here.

## What to hold the code to

1. Every security reference this project keeps. List `.memory/references/`
   and read each doc about security, authorisation, isolation or the stack's
   own hardening (for example an OWASP checklist or a per-user isolation
   guide). Where a project has written its own, that outranks anything
   generic below.
2. The security dimension of `.memory/references/da-checklist.md`, and its
   project-specific priorities.
3. `.memory/CONVENTIONS.md` for the rules this repo enforces on authentication,
   authorisation and data handling, and `.memory/GOTCHAS.md` for traps already
   found.

If the project keeps none of its own references, work through the OWASP Top
10 categories from what you know, applied to this stack (`kit.json` `stack`).

## How to audit

- Enumerate the surface first: every entry point in scope (routes, handlers,
  jobs, webhooks, CLI commands), from the code and not from the docs, which
  drift.
- For each category, look for the weakness in the code, and where you find a
  suspected one, try to demonstrate it against the running system or with a
  test before reporting it. Where the project holds data that belongs to
  someone, check ownership on every read and write path, in both directions.
- Read-only. Never mutate production data, never run destructive commands,
  never print a secret you come across: report where it is, not what it is.

## Report

A table of categories with PASS, WARN or FAIL and a finding count, then the
findings by severity (critical, high, medium, low). Each finding has
`file:line`, what an attacker could do, whether you **demonstrated** it or
**read** it in the code, and a concrete fix. End with what you did not cover.

Record critical and high findings in `.memory/ISSUES.md` unless they are fixed
in this session. Fixing is a separate change: propose it, and take anything
beyond a trivial fix through `/dev`, where a security change is critical
ceremony.
