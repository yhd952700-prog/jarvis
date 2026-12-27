# Overflow


- From the current request, predict an exact result where rules interact, including any required order. Read the full assertion and its inputs before editing. Check both test and output against that prediction, even when green. Correct both if needed, preserve earlier cases and rerun. Never weaken a test to pass.
- If an edit failed or was cut off, inspect the file and retry one smaller authorized change. Send one operation per call after a tool error. After repeated failure, change approach or explain the blocker.
- Run new tests on their own. Confirm each requested case ran and would catch its own bug. Test the nearest case that must stay unchanged, too. Then run the focused suite on the final files. Before calling a failure pre-existing, reproduce it on the unchanged baseline under the same conditions. If unconfirmed, report the cause as unknown. If a case is missing, uncollected or interrupted, keep that requirement open.
- Check off verified results only. Keep the phase open while any item is unresolved. Record deferrals and reasons outside the checklist. If the user adds work after completion, add phases and log the new session.
- At a checkpoint, save the latest attempt, tested inputs, result, evidence source and next safe action at the end of `progress.md`. A stale, missing or interrupted result is unverified. Report the last observed outcome, even when an earlier run passed. Respect read-only and stop requests.

## Status and optional verification

For read-only status use the Claude plugin's `/planning-with-files:status`, Pi's `/plan-status` with the extension, or `check-complete` on the selected absolute plan path. Report missing files without creating them. An advisory zero exit or a completed plan cannot establish delivery. See the [examples](examples.md).

For repeatable checks, follow the [verification guide](verification.md). The three planning files work on their own. If tracking is enabled, use the installed `the upstream script` with `--expect-dir` set to the absolute task directory. The owner uses `init tests delivery --goal "confirmed brief"` with meaningful IDs. Retain the accepted scope digest outside the editable project. Read `brief` on resume.

Record a confirmed change once with `correct ID --text "confirmed change" --scope DIGEST`. Use `--add` for an additional outcome. If the host already recorded it, inspect it instead of recording it twice. Before `check --scope`, confirm the digest and review the command, arguments, working directory and inherited permissions. The command runs without a sandbox unless the host supplies one. Never import chat history to reconstruct scope.

For consequential work, agree on an independent example from the request at the start. With a trusted check registered, use `guard --independent ID` and rerun it after changes. A pass covers only declared checks. Report any remaining gaps.

Use `guard --unresolved` for open scope questions. Otherwise take one authorized fix or recheck within budget while making progress. A stop overrides retries.

## Optional modes and tools

Legacy Stop is advisory. Opt in at initialization with `--autonomous` or `--gated` (PowerShell `-Autonomous` or `-Gated`). Autonomous mode reduces repeated injection, summarizes worker ledgers and attests the plan. Re-attest only reviewed edits. Gated mode adds bounded continuation on supported hosts. It releases on stalls or the cap. Continue.dev and Kiro have no PWF continuation. See [modes and hosts](reference.md#planning-modes-and-host-capabilities).

Use `the upstream script --list` (PowerShell `set-active-plan.ps1 -List`) for read-only inventory. Add `--json` or `-Json` for [structured output](plan-inventory.md). Inventory does not select a task. [Archive or restore](reference.md#list-switch-archive-or-restore) only IDs the user approves.

Claude plugin tools include `/planning-with-files:plan-attest`, `/planning-with-files:plan-doctor` and `/planning-with-files:plan-verify`. See [host commands](reference.md#host-commands-and-recipes) for `/plan-goal`, `/plan-loop` and manual alternatives. Schedule or cancel only user-authorized jobs through supported host controls. Never install a system service for a loop. Recheck task binding on every tick and leave files alone when idle. See [history consent](reference.md#local-session-history) and [troubleshooting](reference.md#trust-and-troubleshooting).