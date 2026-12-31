1. **Read every PR in full** — body, issue comments, reviews, inline review threads, and the changed-file list (`gh api repos/$owner/$repo/pulls/$n/{files,reviews,comments}` + `issues/$n/comments`). Review threads carry the verdict-relevant facts (unresolved P1s, "superseded by", CI state). Also check cheaply whether the fix already landed on `main` (`git log origin/main -- <key file>` / `git grep` for the PR's distinctive identifier).
2. **Card each PR** with: root cause targeted (mechanism, not symptom), fix-sequence step it implements, review state, already-on-main?, and a verdict — `BUNDLE-CANDIDATE` (sound fix to fold into the plan's bundle PR with author credit), `STANDALONE` (small, self-contained, merge ahead of the bundle), `NEEDS-REWORK` (right diagnosis, blocked on a named item), `OUT-OF-SCOPE` (capability, not a defect — route to the roadmap master), `SUPERSEDED` (already on main / obsoleted by another PR), `JUNK`.
3. **Route every PR to a master.** Post one roster comment per master grouping its PRs by verdict and fix-sequence step; post one short routing note per PR pointing at the master and stating its verdict and blocker. Do not post routing notes on the maintainer's own PRs.
4. **Close only `SUPERSEDED` and `JUNK`** (with the commit/PR that superseded them). Bundle candidates stay open until the plan's bundle PR (Mode 3) lands and closes them; needs-rework PRs stay open until their blocker is addressed or the bundle covers them.
5. **A PR cluster with no master is a new plan** — same bar as an issue cluster (one architectural change would retire all of them). Open the master before routing.

End state: every open PR carries a routing note to exactly one master; open PR count == bundle candidates + standalone + needs-rework + product decisions.

## Naming a plan master

A plan-master title must imply its fix.

| Bad (surface) | Good (architectural) |
|---|---|
| Windows bugs | Spawn-Contract Templating across hosts |
| Worker crashes | Worker / Daemon Lifecycle Hardening — supervision, health, retry |
| Auth issues | Worker Env Isolation — strip host CLI env from the SDK subprocess |
| Install failures | Installer Failure Transparency — cross-IDE error taxonomy + 12×4 test matrix |

If you cannot write a one-line architectural scope, the cluster is wrong.

## The standardized redirect comment

Use this exact phrasing on every child closure. Consistency lets contributors recognize the pattern at a glance and keeps the audit trail searchable.

```text
Consolidating into #<MASTER> (plan-XX). The root cause and fix sequencing are tracked there alongside the rest of the cluster — please follow that issue for progress.
```

Close as `not planned` (not `completed`) — the child was a symptom, not a unit of work.

## GitHub CLI primitives

Resolve repo:

```bash
repo_json=$(gh repo view --json owner,name)
owner=$(jq -r '.owner.login // .owner.name' <<<"$repo_json")
repo=$(jq -r '.name' <<<"$repo_json")
```

List all open issues (the read-everything pass). Two gotchas:
- `gh issue list --json comments` returns only a count placeholder, not the comment bodies. You must fetch comments per issue with `gh issue view <N> --json comments`.
- Any explicit `--limit` silently truncates if the backlog is larger. Always check the total open count first.

```bash
# 1. Confirm total — never trust an arbitrary --limit.
# Note: GitHub's REST API treats PRs as issues, so .open_issues_count
# from /repos/{owner}/{repo} is actually issues + PRs. Use the search
# API to get the issue-only count.
total=$(gh api "search/issues?q=repo:$owner/$repo+is:issue+is:open" --jq '.total_count')
echo "Open issues: $total"

# 2. List bodies (set --limit at or above the true total). Exclude existing
#    plan masters (label `plan`) — the cluster pass starts blind (Mode 1).
gh issue list --state open --limit "$total" --search "-label:plan" \
  --json number,title,body,labels,author,createdAt

# 3. For each issue, fetch its full comment thread
for n in $(gh issue list --state open --limit "$total" --search "-label:plan" --json number --jq '.[].number'); do
  echo "=== Issue #$n ==="
  gh issue view "$n" --json comments \
    --jq '.comments[] | "\(.author.login) (\(.createdAt)): \(.body)"'
done
```

If `total > 1000`, paginate via the REST API instead. Its issue list includes PRs and the `plan` masters, so filter both out, and stop on an empty raw page (a page can be all PRs and still have more pages after it). Use the saved numbers for the comment pass too, so the masters stay out of it:

```bash
mkdir -p .scratch/oh-my-issues   # gitignored local working folder
page=1
while :; do
  raw=$(gh api "repos/$owner/$repo/issues?state=open&per_page=100&page=$page")
  [ "$(jq length <<<"$raw")" -eq 0 ] && break
  jq -c '.[] | select(.pull_request | not) | select(any(.labels[]?; .name == "plan") | not)
         | {number, title, body, labels: [.labels[].name], author: .user.login, createdAt: .created_at}' <<<"$raw"
  page=$((page + 1))
done > .scratch/oh-my-issues/open-issues.jsonl

for n in $(jq -r '.number' .scratch/oh-my-issues/open-issues.jsonl); do
  echo "=== Issue #$n ==="
  gh issue view "$n" --json comments \
    --jq '.comments[] | "\(.author.login) (\(.createdAt)): \(.body)"'
done
```

Open a plan master:

```bash
gh issue create \
  --title "[plan-14] Child Process Ownership — every process the worker spawns dies with the worker" \
  --body-file .scratch/plans/plan-14-child-process-ownership.md \
  --label plan,plan-14
```

Post the consolidation comment + close the child. Post comments **serially with a ~3 s pause** — parallel `gh ... comment` calls trip GitHub's abuse limiter (`GraphQL: was submitted too quickly`); log OK/FAIL per number and retry failures serially:

```bash
gh issue comment <CHILD> --body "Consolidating into #<MASTER> (plan-XX). The root cause and fix sequencing are tracked there alongside the rest of the cluster — please follow that issue for progress."
gh issue close <CHILD> --reason "not planned"
```

Append a "Round N" triage comment to a master:

```bash
gh issue comment <MASTER> --body "$(cat <<'EOF'
**Round N consolidation**

- #<CHILD> (<one-line symptom>) folded into this plan as <classification>.

Proposed fix: <1–3 line sketch>.

Adds matrix cell: <host/IDE/shell combination>.
EOF
)"
```

Verify final state:

```bash
gh issue list --state open --json number,title \
  | jq -r '.[] | "\(.number)\t\(.title)"'
```

Output should be exactly the plan masters.

## Plan master body template

Draft it in a gitignored local file (for example `.scratch/plans/plan-XX-<slug>.md`) and pass it as `--body-file` for the master issue. After that, the issue body is the canonical copy; edit the issue, not the draft.

```markdown
# [plan-XX] <Architectural Defect> — <one-line scope>

## Defect

<One paragraph: what is structurally broken, why it produces the observed family of symptoms.>

## Children

- #N — <symptom one-liner>
- #N — <symptom one-liner>
- ...

## Fix sequence

1. <First architectural change — bounded, reviewable>
2. <Second>
3. ...

## Test matrix

| Axis A | Axis B | Required behavior |
|---|---|---|
| ... | ... | ... |

The matrix lives in CI. A future regression must fail CI before a user can file.

## Out of scope

<What this plan deliberately does not cover, with pointers to other plan masters.>
```

## Health checks

Run periodically against the plan masters to catch the failure modes.

- **Graveyard master:** master issue has accumulated 5+ "Round N" comments without a shipping PR. The plan needs a forcing PR or it must be split.
- **Over-broad master:** the children's fixes cannot fit one PR. Split into two plans with narrower scope.
- **Surface-clustered master:** the children share a topic but not a fix. Re-cluster by root cause; some children belong to different plans.
- **Stale master body:** the master body no longer matches its Round-N comments. Fold the rounds into the body so the issue stays the one place the design lives.

## Stop conditions

For a cluster pass: stop when `gh issue list --state open` returns exactly the masters.

For a triage: stop when the new child is closed and the master has a Round-N entry.

For a bundle: stop when the PR is merged and every listed child is auto-closed by `Closes #N`.

## Failure modes worth refusing

- **Premature clustering** before reading every issue body in full. Don't.
- **Reading prior plans/masters before clustering.** A cluster pass starts blind (see Mode 1). Consulting old plan notes or `[plan-XX]` issues first anchors the result to the previous clustering.
- **Closing children before the master is open.** Children must always have a redirect target.
- **Using the redirect comment for issues that aren't symptoms** (e.g. genuine feature requests with no shared root cause). Those stay open or get their own track.
- **Closing a master before every listed child is shipped.** The master is the contract; closing it early breaks the audit trail.