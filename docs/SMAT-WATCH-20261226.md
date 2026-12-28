# SMAT open-source release watch 2026-12-26

Baseline integration/jarvis-2.0 7f00e539f. Hughes asked whether
Microsoft Research Asia SMAT is open source. Answer given: not yet.
Parent promised: when the code really lands, audit it first and
give Hughes a list of borrowable mechanisms. This register makes
that watch durable so it is not lost between sessions. Hughes
execution-risk default consent applies to Jarvis own verified
code only; upstream code, once released, is read as plain text
first and never run/installed/copied before licence audit.

## Verified facts at registration (2026-12-26)
- Paper: Self-Managing Agent Teams Achieve Collective
  Intelligence, arXiv:2612.34628 v1, submitted 2026-12-21,
  Huazhong University of Science and Technology + Microsoft
  Research Asia + Fudan University. Preprint, not peer reviewed.
- Paper front matter: "Code will be released at
  https://github.com/microsoft/SMAT". No release date stated.
- Live check 2026-12-26: https://github.com/microsoft/SMAT
  returns HTTP 404 (not public). Independent write-ups on
  2026-12-22/23 also found it not public / 404. Status:
  announced, NOT released, NOT open source yet.
- Licence: unknown until release. Do not assume MIT. Microsoft
  research code has shipped under MIT, Apache-2.0, and
  research-only terms before; adoption verdict waits on the
  actual LICENSE in tree. High-risk licence (AGPL/SSPL/BSL/
  source-available/NC/research-only) = Hughes decision first.

## What SMAT claims (paper numbers, not reproduced)
- No central orchestrator, no fixed team size. Every member has
  equal authority: recruit / retire / wait / wake peers (recruit
  requires a handover note and a choice: inherit conversation
  history or start fresh), and publish / search / edit-in-place /
  delete entries on a shared notes board. Harness only executes
  those operations and enforces resource caps (UNVERIFIED,
  paper claim); organisation
  decisions belong to the model.
- ProgramBench five hardest tasks: average 16.5 members beat a
  fixed 32-agent team by 8.9 points at about 43% lower cost.
- Shared-board table: in-place edit/delete gave 0 stale-claim
  reads across five tasks vs 484 for append-only.
- SMT solver demo: 1 agent grew to 147 active, about 125k lines
  in 3 hours, local evaluation only (10s per input vs official
  1200s), GPT-6.x models via Copilot CLI, list-price cost
  reported. Treat as demo, not proof on Jarvis models/host.
- Built on the Agensh harness (shared board + private messages);
  weaker/open models unproven. Jarvis model today is DeepSeek
  class, host is about 1.5 shared CPU: 147-agent swarms are
  out of scope regardless of release.

## Jarvis already has (do not duplicate)
- Dispatch anti-collision guard (claim before spawn, exclusive
  ci-watch/public-sync/workbench-ui/integration-merge, bind,
  heartbeat, stale marking, release with evidence) - landed
  2026-12-26 after a triple-dispatch incident.
- Coordinator journal-first rule (progress on disk per major
  step, closing in two parts), refill-to-6-genuine-lines rule,
  fake-running close-and-redispatch, CAS merge to integration,
  single CI-watch/public-sync owner, approval gates, Space
  isolation, spend caps ($5/employee/day, $1/task defaults).
- So SMAT is not a missing core. Borrow candidates are only
  mechanism refinements, each replace-or-reject against the
  existing authority, old code deleted if replaced.

## Borrow candidates to audit on release (design first)
1. Recruit handover contract: mandatory handover note +
   inherit-vs-fresh context choice, as a dispatch-brief field.
   Compare with current brief + journal handoff; adopt only if
   it measurably cuts rework/duplicate dispatch.
2. Shared board edit-in-place/delete semantics vs current
   append-only journals + claim store: stale-claim read count
   is the metric. Any change must keep claim atomicity and
   audit trail; deleting history conflicts with Jarvis audit
   chain, so edit-in-place would need versioned entries.
3. Member-initiated retire/wait/wake within caps: Jarvis Bots
   pause/archive/delete are Hughes-owned and spend-capped;
   self-retire of a task line is allowed, self-recruit beyond
   the 6-line host cap is not. Approval/outbound gates unchanged.
4. Team-size elasticity evidence: when to add a line vs deepen
   one, as dispatch policy input, measured on Jarvis own tasks
   (duplicate-dispatch rate, stale reads, cost per merged batch).

## Trigger and audit checklist (all required)
Trigger: https://github.com/microsoft/SMAT becomes public with
a LICENSE file (watch item; check on open-source audit rounds,
do not poll aggressively, no cron created by this slice).
On trigger, one audit batch, read-only first:
1. Licence + NOTICE/SBOM impact; transitive deps; enterprise/
   style restricted subtrees excluded by path.
2. Source-level read: harness ops (recruit/retire/wait/wake,
   board CRUD), caps enforcement, isolation model vs Space,
   approval/spend gate compatibility, model assumptions.
3. Verdict per candidate above: direct use / light adaptation
   keeping upstream core / borrow-design / reject, with
   measured reason. Whole-runtime adoption is rejected in
   advance (second authority, breaks Space/approval semantics),
   same as nanobot verdict in docs/HKUDS-AUDIT-20261226.md.
4. Report list to Hughes before any code lands; adoption only
   as replace-or-reject with tests, NOTICE/SBOM same round.
Until then: no dependency, no copied code, no fake SMAT button,
no claim that SMAT is integrated or open source.

## This slice
- Zero new dependencies, zero upstream code copied, no UI, no
  fixed-name change, no staging/releases.
- Guard test tests/test_smat_watch_guard.py pins: this register
  present with not-released status + trigger + candidates;
  pyproject/requirements/uv.lock carry no smat/agensh
  dependency (adoption must update this register first).
- Not verified: everything upstream (no code exists publicly);
  paper numbers unreproduced; licence unknown.
