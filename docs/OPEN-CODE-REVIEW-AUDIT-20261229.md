# Open Code Review audit (queue 143) — 2026-12-29

Object: alibaba/open-code-review, 62,333 stars at audit
(GitHub repo page), Go AI code-review CLI: deterministic
pipeline (file selection/bundling/rule matching) + LLM agent,
line-level comments, positioning + reflection modules,
native/delegation modes, built-in multi-language ruleset.
Licence: Apache-2.0 (GitHub SPDX + LICENSE file present;
Copyright 2026 Alibaba per public sources). Code may be used
directly with attribution retained. This batch learned design
only, copied no code, not installed/run/cloned, no real
account touched. Trade is only one job, not a core.

## Three piles
- Already stronger: approval gate/outbound asks, Space
  isolation, no default model, spend caps, telemetry off,
  localhost binding, coding-discipline admission (136),
  external-agent session admission (133), CI-red discipline.
- Missing and worth learning (landed): deterministic
  engineering decides what must not go wrong, LLM only
  judges. Landed `agent_value.judged_code_review_run/
  code_review_may_run` sole authority — deterministic file
  selection, complete coverage, registered rules, repo rule
  files never trusted (host-file pull advisory lesson),
  line anchoring, reflection check, secrets excluded,
  native-mode LLM egress owner-approved (delegation uses
  host agent), spend <= $50, files <= 500, garbage None.
- Not learning: whole Go CLI as second review/execution
  authority, install script/npx floating install, benchmark
  self-claims as proof, repo-supplied rules as trusted,
  auto-posting review comments outbound without approval.
- Registered triggers: rule registry generation, comment
  dedup/positioning proof, review precision/recall ledger
  on own repos, CI review admission, pending real wiring.

## Seven hats / self-mockery / promise / blind draw
Owner-double: cannot review own code with a judgement.
Opponent-author: Alibaba runs this on tens of thousands of
developers; Jarvis has never reviewed one real diff with it.
Evidence judge: guard green only, no wiring accepted.
Maintainer-in-a-year: another *_value judgement to keep.
Red team: repo rules + secrets in diff are the holes, both
refused by name. Paying customer: will not pay for a
judgement. Wild dog: can see nothing is installed.
Promise: real review wiring after backend switch; estimate
2026-12-31 to 2027-01-02 on the wall unchanged, this batch
does not count as repaid. Blind draw: files=500 run,
501 refuse_unbounded, delegation without egress approval
run, garbage mode/bool-count None (guard-covered).

## Mockery (60 methods, every completion, incl. working method)
Method 2: theirs reviews real diffs at Alibaba scale with
line-level comments; Jarvis landed a judgement, real code
review never wired into owner's daily work. Method 1:
~62k stars Apache-2.0 install-and-run vs CI red / real
backend not connected / Windows unverified / no formal
package / Release zero — old four all owed. Working
method: another judgement brick stacked as progress, claim
format wrong once self-fixed, ci-watch report still owed.
Method 23: theirs downloads and runs, Jarvis download
points at air. Method 29: code review same level as
booking flights, chatting, trade — none truly wired.

Unverified: LICENSE verbatim text, CI terminal, full
conftest, real review wiring, Windows real machine,
upstream runtime, Hughes visual check.
