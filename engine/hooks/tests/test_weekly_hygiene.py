#!/usr/bin/env python3
"""tools/weekly-hygiene runs in a throwaway worktree off origin's default
branch, so the state of the owner's live checkout cannot stop it and nothing
the run leaves behind can land there.

Every external program is a stand-in: `claude` is a script whose behaviour the
test picks, `safe-push` does a plain push to a local bare origin, `gh` records
its arguments.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[3]
TOOL = KIT / "tools" / "weekly-hygiene"
ROTATE = KIT / "tools" / "memory-rotate"

FAKE_CLAUDE = r"""#!/usr/bin/env bash
# args: [--allowedTools ...] [--add-dir DIR] -p PROMPT
prompt="${@: -1}"
mode="$(cat "$FAKE_DIR/mode")"
echo "$PWD" >> "$FAKE_DIR/claude-cwds"
printf '%s' "${CLAUDE_CODE_OAUTH_TOKEN:-}" > "$FAKE_DIR/token-seen"
if [ "$mode" = "authfail" ]; then echo "Failed to authenticate: OAuth token revoked."; exit 1; fi
if [ "$mode" = "tokendead" ] && [ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then echo "Failed to authenticate"; exit 1; fi
case "$prompt" in "Reply with"*) echo OK; exit 0;; esac
printf '%s\n' "$@" > "$FAKE_DIR/claude-args"
[ "$mode" = "noop" ] && exit 0
[ "$mode" = "crash" ] && exit 3
mkdir -p .memory/diary .memory/cache
echo "hygiene ran" >> .memory/diary/run.md
echo '{"hook": "x"}' >> .memory/cache/hook-stats.jsonl   # what the hook engine does
if [ "$mode" != "leave" ]; then
  git add .memory/diary && git commit -q -m "chore(memory): weekly hygiene"
fi
exit 0
"""

FAKE_PUSH = r"""#!/usr/bin/env bash
# safe-push -C DIR -u origin BRANCH
[ -f "$FAKE_DIR/pushfail" ] && exit 1
exec git -C "$2" push -q -u origin "$5"
"""

FAKE_GH = r"""#!/usr/bin/env bash
echo "$*" >> "$FAKE_DIR/gh-calls"
if [ -f "$FAKE_DIR/gh-list-broken" ]; then
  [ "$1 $2" = "pr list" ] && exit 1
  echo "a pull request for branch \"x\" into branch \"main\" already exists"; exit 1
fi
if [ "$1 $2" = "pr list" ]; then cat "$FAKE_DIR/open-pr" 2>/dev/null; exit 0; fi
echo "https://example.test/pr/1"
"""


TOKEN = "sk-ant-oat01-" + "AbC_123-xyz" * 8          # 101 characters
OLDER = "sk-ant-oat01-" + "Old_456-uvw" * 8
SCREEN = ("Welcome to Claude Code v2.1.333\n\n \x1b[1mThis will guide you\x1b[0m\n"
          " \x1b]8;id=x;https://claude.ai/oauth/authorize?code=abc\x07link\x1b]8;;\x07\n"
          " Your OAuth token (valid for 1 year):\n\n {token}\n\n"
          " Store this token securely. You won't be able to see it again.\n"
          " Use this token by setting: export CLAUDE_CODE_OAUTH_TOKEN=<token>\n")
TOKEN_FILES = {
    "the token alone": (TOKEN + "\n", TOKEN),
    "a captured screen": (SCREEN.format(token=f"\x1b[32m{TOKEN}\x1b[39m"), TOKEN),
    "a colour code inside the token": (SCREEN.format(token=TOKEN[:30] + "\x1b[0m" + TOKEN[30:]), TOKEN),
    "a token wrapped by a narrow terminal": (SCREEN.format(token=TOKEN[:60] + "\n" + TOKEN[60:]), TOKEN),
    "two screens, old then new": (SCREEN.format(token=OLDER) + SCREEN.format(token=TOKEN), TOKEN),
    "the prefix mentioned before the token": ("Tokens start with sk-ant-oat01- like this:\n" + TOKEN + "\n", TOKEN),
    "CRLF line endings": (TOKEN + "\r\n", TOKEN),
    "another token format, alone": ("  some-other-format-token \n", "some-other-format-token"),
    "a screen with no token in it": (SCREEN.format(token="(none shown)"), ""),
}


def load_poller():
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("pr_comment_poller", str(KIT / "tools" / "pr-comment-poller"))
    spec = importlib.util.spec_from_loader("pr_comment_poller", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


class WeeklyHygieneTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="kit-hygiene-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.fake = self.tmp / "fake"
        self.home.mkdir()
        self.fake.mkdir()
        for name, body in (("claude", FAKE_CLAUDE), ("safe-push", FAKE_PUSH), ("gh", FAKE_GH)):
            path = self.fake / name
            path.write_text(body)
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.mode("commit")
        self.env = dict(
            os.environ, HOME=str(self.home), FAKE_DIR=str(self.fake),
            CLAUDE_BIN=str(self.fake / "claude"), SAFE_PUSH=str(self.fake / "safe-push"),
            GH_BIN=str(self.fake / "gh"), MEMORY_ROTATE=str(ROTATE),
            HYGIENE_WORKTREES=str(self.tmp / "worktrees"),
            GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.test",
            GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.test",
            GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
        )
        self.env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
        self.origin = self.tmp / "origin.git"
        self.repo = self.tmp / "proj"
        self._run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)])
        self._run(["git", "clone", "-q", str(self.origin), str(self.repo)])
        (self.repo / ".memory").mkdir()
        (self.repo / ".memory" / "STATE.md").write_text("# STATE\n")
        self._git("add", ".memory")
        self._git("commit", "-q", "-m", "init")
        self._git("push", "-q", "-u", "origin", "main")

    def _run(self, argv, **kw):
        return subprocess.run(argv, check=True, capture_output=True, text=True, env=self.env, **kw)

    def _git(self, *args):
        return self._run(["git", "-C", str(self.repo), *args]).stdout.strip()

    def mode(self, value):
        (self.fake / "mode").write_text(value)

    def hygiene(self, *args):
        result = subprocess.run(["bash", str(TOOL), *args, str(self.repo)],
                                capture_output=True, text=True, env=self.env)
        return result.returncode, result.stdout + result.stderr

    def origin_branches(self):
        return git(self.origin, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()

    def hygiene_branch(self):
        return next(b for b in self.origin_branches() if b.startswith("chore/hygiene-"))

    # -- the reason for the worktree ------------------------------------------

    def test_a_dirty_checkout_on_a_feature_branch_does_not_stop_the_run(self):
        self._git("checkout", "-q", "-b", "feature/in-progress")
        (self.repo / ".memory" / "diary").mkdir()
        (self.repo / ".memory" / "diary" / "wip.md").write_text("owner's unfinished note\n")
        (self.repo / ".memory" / "STATE.md").write_text("# STATE\nuncommitted edit\n")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("[PR]", out)
        branch = self.hygiene_branch()
        files = git(self.origin, "ls-tree", "-r", "--name-only", branch).split()
        self.assertIn(".memory/diary/run.md", files)
        self.assertNotIn(".memory/diary/wip.md", files)
        self.assertEqual(git(self.origin, "show", f"{branch}:.memory/STATE.md"), "# STATE")
        # the live checkout is exactly as the owner left it
        self.assertEqual(self._git("branch", "--show-current"), "feature/in-progress")
        self.assertEqual((self.repo / ".memory" / "STATE.md").read_text(), "# STATE\nuncommitted edit\n")
        self.assertFalse((self.repo / ".memory" / "diary" / "run.md").exists())

    def test_the_branch_is_cut_from_the_fetched_remote_default_branch(self):
        other = self.tmp / "other"
        self._run(["git", "clone", "-q", str(self.origin), str(other)])
        (other / "new.txt").write_text("landed on main after the live checkout last pulled\n")
        self._run(["git", "-C", str(other), "add", "new.txt"])
        self._run(["git", "-C", str(other), "commit", "-q", "-m", "newer"])
        self._run(["git", "-C", str(other), "push", "-q", "origin", "main"])
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("new.txt", git(self.origin, "ls-tree", "-r", "--name-only", self.hygiene_branch()))

    def test_the_model_runs_in_the_worktree_and_may_read_the_live_checkout(self):
        self.hygiene()
        cwds = (self.fake / "claude-cwds").read_text().split()
        self.assertEqual(cwds[0], str(self.home))            # the auth preflight
        self.assertTrue(cwds[-1].endswith("worktrees/hygiene-proj"), cwds)
        args = (self.fake / "claude-args").read_text().splitlines()
        self.assertEqual(args[args.index("--add-dir") + 1], str(self.repo))

    def test_the_worktree_is_removed_afterwards(self):
        self.hygiene()
        self.assertFalse((self.tmp / "worktrees" / "hygiene-proj").exists())
        self.assertEqual(len(self._git("worktree", "list").splitlines()), 1)

    # -- what the run leaves behind ---------------------------------------------

    def test_uncommitted_work_is_committed_by_the_script_not_stranded(self):
        self.mode("leave")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("committed by the script", out)
        self.assertIn(".memory/diary/run.md",
                      git(self.origin, "ls-tree", "-r", "--name-only", self.hygiene_branch()))

    def test_a_run_that_changes_nothing_leaves_no_branch(self):
        self.mode("noop")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("nothing to commit", out)
        self.assertEqual(self.origin_branches(), ["main"])
        self.assertNotIn("chore/hygiene", self._git("branch", "--list"))

    def test_a_crash_with_nothing_committed_is_a_failure_not_a_quiet_week(self):
        self.mode("crash")
        code, out = self.hygiene()
        self.assertEqual(code, 1)
        self.assertIn("[FAIL]", out)
        self.assertNotIn("[ok]", out)

    def test_old_entries_are_rotated_in_a_commit_of_their_own(self):
        (self.repo / ".memory" / "CHANGELOG.md").write_text(
            "# CHANGELOG\n- 2020-01-01 — ancient\n" + ("  filler " + "x" * 80 + "\n") * 400)
        self._git("add", ".memory")
        self._git("commit", "-q", "-m", "big changelog")
        self._git("push", "-q", "origin", "main")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        branch = self.hygiene_branch()
        subjects = git(self.origin, "log", "--format=%s", f"main..{branch}").splitlines()
        self.assertIn("chore(memory): rotate old entries into the archive", subjects)
        self.assertIn(".memory/archive/CHANGELOG-2020.md",
                      git(self.origin, "ls-tree", "-r", "--name-only", branch))

    def test_a_failed_push_is_a_failure_and_keeps_the_commit(self):
        (self.fake / "pushfail").write_text("")
        code, out = self.hygiene()
        self.assertEqual(code, 1)
        self.assertIn("push FAILED", out)
        local = self._git("branch", "--list", "chore/hygiene-*", "--format=%(refname:short)")
        self.assertIn(".memory/diary/run.md", self._git("ls-tree", "-r", "--name-only", local))

    def test_a_rerun_after_a_failed_push_pushes_the_kept_commit(self):
        (self.fake / "pushfail").write_text("")
        self.hygiene()
        (self.fake / "pushfail").unlink()
        self.mode("noop")                 # the second run itself adds nothing
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("[PR]", out)
        self.assertIn(".memory/diary/run.md",
                      git(self.origin, "ls-tree", "-r", "--name-only", self.hygiene_branch()))

    def test_the_local_branch_is_removed_once_origin_has_it(self):
        self.hygiene()
        self.assertEqual(self._git("branch", "--list", "chore/hygiene-*"), "")

    def test_the_hook_engines_cache_is_never_committed(self):
        (self.repo / ".gitignore").write_text("")     # a repo that does not ignore cache/
        for mode in ("leave", "commit"):
            with self.subTest(mode):
                self.mode(mode)
                code, out = self.hygiene()
                self.assertEqual(code, 0, out)
                files = git(self.origin, "ls-tree", "-r", "--name-only", self.hygiene_branch())
                self.assertIn(".memory/diary/run.md", files)
                self.assertNotIn(".memory/cache", files)
                self._run(["git", "-C", str(self.origin), "branch", "-D", self.hygiene_branch()])
                self._git("fetch", "-q", "--prune", "origin")

    def test_a_relative_repo_path_still_names_the_live_checkout(self):
        result = subprocess.run(["bash", str(TOOL), "."], cwd=self.repo,
                                capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = (self.fake / "claude-args").read_text().splitlines()
        self.assertEqual(args[args.index("--add-dir") + 1], str(self.repo.resolve()))
        self.assertIn(f"live checkout is at {self.repo.resolve()} ",
                      (self.fake / "claude-args").read_text())
        self.assertTrue((self.fake / "claude-cwds").read_text().split()[-1].endswith("hygiene-proj"))

    def test_a_pr_that_exists_is_not_reported_as_an_orphan(self):
        (self.fake / "gh-list-broken").write_text("")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("[PR]", out)
        self.assertNotIn("orphan", out)

    def test_a_merged_branch_left_on_origin_is_not_built_on(self):
        self._git("checkout", "-q", "-b", "chore/hygiene-2026-01-05")
        (self.repo / ".memory" / "stale.md").write_text("content main no longer has in this form\n")
        self._git("add", ".memory")
        self._git("commit", "-q", "-m", "chore(memory): weekly hygiene 2026-01-05")
        self._git("push", "-q", "-u", "origin", "chore/hygiene-2026-01-05")
        self._git("checkout", "-q", "main")
        # no open PR for it: it was merged (squashed) and the branch never deleted
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        fresh = [b for b in self.origin_branches()
                 if b.startswith("chore/hygiene-") and b != "chore/hygiene-2026-01-05"]
        self.assertEqual(len(fresh), 1, self.origin_branches())
        files = git(self.origin, "ls-tree", "-r", "--name-only", fresh[0])
        self.assertNotIn(".memory/stale.md", files)
        self.assertEqual(git(self.origin, "merge-base", fresh[0], "main"),
                         git(self.origin, "rev-parse", "main"))
        self.assertIn("pr create", (self.fake / "gh-calls").read_text())

    # -- an unmerged earlier PR ---------------------------------------------------

    def test_an_open_hygiene_branch_gets_this_weeks_commit_instead_of_a_second_pr(self):
        self._git("checkout", "-q", "-b", "chore/hygiene-2026-01-05")
        (self.repo / ".memory" / "earlier.md").write_text("last week's unmerged run\n")
        self._git("add", ".memory")
        self._git("commit", "-q", "-m", "chore(memory): weekly hygiene 2026-01-05")
        self._git("push", "-q", "-u", "origin", "chore/hygiene-2026-01-05")
        self._git("checkout", "-q", "main")
        (self.fake / "open-pr").write_text("https://example.test/pr/7\n")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("updated https://example.test/pr/7", out)
        self.assertEqual(sorted(self.origin_branches()), ["chore/hygiene-2026-01-05", "main"])
        files = git(self.origin, "ls-tree", "-r", "--name-only", "chore/hygiene-2026-01-05")
        self.assertIn(".memory/earlier.md", files)
        self.assertIn(".memory/diary/run.md", files)
        self.assertNotIn("pr create", (self.fake / "gh-calls").read_text())

    # -- auth ---------------------------------------------------------------------

    def test_no_auth_fails_loudly_before_any_repo_is_touched(self):
        self.mode("authfail")
        code, out = self.hygiene()
        self.assertEqual(code, 2)
        self.assertIn("[FAIL] auth", out)
        self.assertNotIn("[run]", out)
        self.assertEqual(self.origin_branches(), ["main"])
        self.assertFalse((self.tmp / "worktrees").exists())

    def test_a_dead_stored_token_falls_back_to_the_interactive_login(self):
        (self.home / ".secrets").mkdir()
        (self.home / ".secrets" / "claude-oauth-token").write_text("revoked-token\n")
        self.mode("tokendead")
        code, out = self.hygiene()
        self.assertEqual(code, 0, out)
        self.assertIn("[WARN] auth", out)
        self.assertIn("[PR]", out)

    def test_the_token_is_taken_out_of_a_captured_setup_screen(self):
        """`claude setup-token > file` saves the whole interactive screen. The
        CLI rejects a value with a line break, so the tool has to find the
        token inside whatever the file holds — and both tools that read the
        file have to find the same one."""
        (self.home / ".secrets").mkdir()
        self.mode("noop")
        poller = load_poller()
        for name, (held, expected) in TOKEN_FILES.items():
            with self.subTest(name):
                self.assertEqual(poller.oauth_token(held), expected)
                (self.home / ".secrets" / "claude-oauth-token").write_text(held)
                code, out = self.hygiene()
                self.assertEqual((self.fake / "token-seen").read_text(), expected)
                if not expected:
                    self.assertIn("[WARN] auth: no token found", out)
                    self.assertEqual(code, 0, out)      # falls back to the login

    def test_dry_run_touches_nothing(self):
        code, out = self.hygiene("--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("[dry]", out)
        self.assertEqual(self.origin_branches(), ["main"])
        self.assertFalse((self.fake / "claude-cwds").exists())
        self.assertFalse((self.repo / ".memory" / "cache").exists())
        self.assertEqual(self._git("status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
