Read what exists to avoid repeating prose or mechanically enforced rules, and emit **1-line trigger-gated pointers** under `AGENTS.md`'s `## Where things are` (naming the observable trigger and path). Keep mandatory always-on build rules in `AGENTS.md` (or `agent.persistent_facts`), while linking `REVIEW.md` and `CODING_STANDARDS.md` for review passes and `TESTING.md` for test and live-app verification. Do not copy standard contents into `AGENTS.md`, do not auto-link `CODEOWNERS` for coding runs (leave it optional for human PR ownership escalation only), and do not auto-link Tier 3 human-facing files (`README.md`, `CHANGELOG.md`, `llms.txt`).

Path-check every claim naming a file. For every command claim, read the target or script that runs it and verify what it actually does. Their human caveats come in step 4. Each child agreed in step 1 is scanned as its own scope against its own manifests.

### 4. Interview the gaps

Ask only what no scan reaches: what agents keep getting wrong here, what is off limits, what a domain term means, why a constraint exists.

- Do not ask what a scan could answer; asking the user to confirm a path-checked claim or a config value is a defect.
- Ask recall questions, not review lists; avoid handing the user a selection problem a scan created.
- Offer mistakes this session made and caught as observed evidence.
- Offer repeatable commands spotted during the session whose working form differs from the obvious guess (e.g. `uv run pytest` where plain `pytest` runs outside the project environment).
- Ask in batches of at most eight (fewer is better); a batch yielding nothing new means move to step 5.
- When the repo contradicts the user, show the evidence and ask rather than writing the claim as given or dropping it silently.

### 5. Show the diff, then write

Compose against `references/template.md`, keeping root `AGENTS.md` lean (~60–120 lines). For each candidate rule, check whether `.pre-commit-config.yaml`, a linter, or a CI check enforces it better than prose; if so propose the check, keeping the prose line until the check is live (a later run removes it under ground 2).

**Show the exact proposed diff** (or complete file on initial setup) for `AGENTS.md` and every child file, alongside the **settled ledger**, and wait for explicit user approval before modifying any file:

- Present every existing instruction with its decision and reason so the user sees both additions and removals. Group retains and rewrites that keep the full rule; treat any weakened or narrowed part as a separate deletion.
- Itemize every relocation, automation, and deletion. Hold ground-4 deletions for explicit line-item approval — approving the diff does not silently approve them — and revert any declined deletion, relocation, or automation to `retain`.
- Edit `AGENTS.md` directly and respectfully, preserving user-maintained sections outside the proposed changes; if legacy `<!-- bmad:context -->` / `<!-- /bmad:context -->` markers exist, include their clean removal in the approved diff.
- Update the verification provenance comment (`<!-- Verified YYYY-MM-DD against <sha>. -->`) with today's date and verified commit SHA.

Where an instruction elsewhere contradicts `AGENTS.md` in a way that changes behavior — a stale line in another rule file, a retired command — propose the exact diff for that file too. Never commit.

### 6. Close

Summarize briefly:

- What went into `AGENTS.md`, which repo-native standards were linked via pointers, what stayed out and why, and — after adoption or refresh — where each existing instruction landed.
- Why it stays lean (~60–120 lines) and why mechanically enforceable rules belong in hooks, pre-commit, or CI rather than prose (`references/best-practices.md`).
- How files load (root `AGENTS.md` loads automatically; child files and linked standards load on their verified path or trigger).
- Any branch, ticket, commit, or PR rules that apply when the user submits these changes.
- Maintenance: re-run after significant changes, use `record` when an agent repeats a mistake, and keep personal or cross-project rules in global agent config.

Run `{workflow.on_complete}`.

### Refresh

Run steps 1–6 with step 1 as a diff. Read the verification provenance comment (`Verified <date> against <sha>`), re-verify every path, standard pointer, and caveat, and run `git log --diff-filter=DR --name-only <sha>..HEAD` against every line — updating or proposing removal for lines whose evidence is gone.

Re-inventory Tier 1 and Tier 2 repo-native standards for newly added or removed files. Every proposed edit or removal enters the ledger and exact diff shown in step 5, never a silent change. Do not re-ask what a prior run settled; focus the interview on what changed.

### Adoption

Refresh against existing instructions this skill has not verified before. The full interview applies, and existing maintainer instructions enter the ledger as the main baseline so the user can trace where every rule landed.

State what remains of any vendor file instructions were moved out of; if nothing remains, propose removing that file. Keep no duplicate instruction across two loaded files — keep the survivor in `AGENTS.md` and settle both ledger entries.

### Greenfield

Seed from the initiative ticket (`initiative-<slug>.md`, or older `SPEC*.md`) read in full, a planning document, or interview alone. Write commands that do not exist yet as explicit TODOs naming the decided stack — never a guessed invocation stated as fact — and verify them on the first refresh after code exists. Route contested architecture trade-offs to Winston (`bmad-agent-architect`).

### Migration

If the target has a legacy `project-context.md` (commonly under `{output_folder}`), read it in step 1 and offer to absorb its verified content. Do not delete or silently orphan it without agreement.

## Record

Capture one observed agent mistake as it happens — the only admissible source for a pitfall.

Take the task, the mistake, the correction, and its evidence, and check `AGENTS.md` for an existing rule covering it. Note a single occurrence; a recurring or costly mistake earns a line now — an exact invocation under **Running and verifying** for command errors, or a pitfall under **Known pitfalls** — unless a hook, linter, or CI check can prevent it mechanically. Show the exact proposed diff and wait for explicit user approval before editing `AGENTS.md`. Never commit. Run `{workflow.on_complete}`.

## Audit

Re-check every caveat, path-check every file, follow every standard pointer, verify each command claim against the script or target that runs it, and check for contradictions with other rule files or bloated prose beyond ~60–120 lines.

Turn failing lines into fixes, trigger-gated pointers, or ledger entries. Removals require one of the four grounds in `references/best-practices.md`, presented with the exact proposed diff and settled before writing. **A policy or pitfall goes only when the thing it guards is gone or the user retires it; nothing failing lately is not grounds.** Audit ends smaller or equal. Never commit. Run `{workflow.on_complete}`.

## Children

Give a component, nested repository, or extracted rules file its own `AGENTS.md` only when work keeps landing there and every condition holds: rules are subtree-exclusive and substantial, splitting materially reduces root `AGENTS.md`, loading is verified for every harness in use (checked, never assumed), and the user approves the split.

Even with verified loading, keep a rule at the root when it applies before a session enters that directory or affects work outside the child; otherwise prefer path-qualified lines at root (`in src/importer/: ...`), which cost less than a file nothing loads. Linked files cover non-path triggers (`references/best-practices.md`). Skip creating an empty child file, and list every child in the root's **Where things are** with one line and its path.
