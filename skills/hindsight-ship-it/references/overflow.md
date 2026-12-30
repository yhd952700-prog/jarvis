```bash
git push origin HEAD:ci/pr-<N>-verify
gh workflow run CI --ref ci/pr-<N>-verify   # exactly ONCE — a second dispatch cancels the first
```

A failure caused by the PR/fixes → fix, push, back to step 5. A known flake (check the job log isn't
touching the PR's code) → `gh run rerun <id> --failed` once the run has completed.
If CI still fails for reasons you can't attribute, stop and report — don't merge red.

## 6. Restore the worktree, then merge

First restore the worktree to how you found it: switch back to the original branch/commit and
re-apply any work you set aside (undo the WIP commit / apply-then-drop your tagged stash). Do the
same if you stop early on a blocker or failure. Restoring first also keeps `--delete-branch` from
trying to check out `main`, which another worktree may hold.

```bash
gh pr merge <N> --squash --delete-branch
git push origin --delete ci/pr-<N>-verify   # if you created it
```

## 7. Clean up, file issues, report

Do this also when you stop early (blocker, red CI).

**Stop what you started — only that.** Kill each PID you wrote down in step 0c (`kill <pid>`; check
it's gone, `kill -9 <pid>` only if it hangs). Before killing, confirm with `ps -p <pid> -o command=`
that it is still your process. For each pg0 instance:

- **Created for this ship-it** → `pg0 drop --name <name> -f` (stops it and deletes its data).
- **Shared / already existed** → don't touch it. Not stop, not drop.

Then check nothing of yours is left: `lsof -nP -iTCP:<port> -sTCP:LISTEN` for each port you used.

**File issues for real project problems you ran into.** While reviewing, testing or waiting on CI
you may have hit problems that are *not* this PR's job and *not* your local setup: a flaky test, a
bug in nearby code, a broken script, wrong docs, a CI job that is always red. For each one:

1. Search first so you don't duplicate: `gh issue list --state open --search "<keywords>"`.
2. If none exists, create it: `gh issue create --title ... --body ...`. Body: what happens, how to
   see it (command or steps), what should happen, and where in the code. Keep it short.

Local problems (your env, missing tools, a port in use, a stale `.env`) are not issues — mention
them in the report only if the user needs to act.

**Report:**

- PR link and the CI run that gated the merge.
- The findings fixed (one line each), and anything deliberately left, with why.
- **Issues found on the project** — a clearly marked section listing each issue you created (link +
  one line), and any existing issue you found instead of creating one. Say "none" if none.
- What you stopped and dropped, and any shared pg0 instance you left alone.

## Note on `gh pr edit`

It fails on this repo — a GraphQL "Projects (classic)" deprecation aborts it and nothing changes,
silently. To edit a description use the REST API instead:

```bash
gh api -X PATCH repos/<owner>/<repo>/pulls/<N> -F body=@body.md
```