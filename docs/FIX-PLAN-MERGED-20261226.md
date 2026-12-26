# Merged fix plan — 2026-12-26 (single authority)

Hughes rulings merged in: beautification = all windows, all
buttons, horizontal comparison; reasonable/unreasonable and
pretty/ugly judged everywhere, inside every window; connected
backend, with-employee flows and English UI also looked at;
CEO / space-lead / member chat + right zone judged separately;
item 18: no default model — Hughes chooses the model himself,
no OpenAI or DeepSeek presumption; item 19: one subscription
login entry, all subscriptions operated inside it (choose,
log in, status, disconnect), ready to operate right after
install, Hughes clicks his own account authorisation, Muse
never handles his password; mature open source first (direct
use, then light adaptation keeping upstream core, self-build
only with audit evidence none suitable), but Hughes's fixed
shape is never replaced by an upstream interface, and adopted
code deletes the old surface same round with NOTICE/SBOM.

Sources (all already on local integration, verified ancestors
63670d6ed audit, 0ba846f66 34-plan, 3e22b2049 plan check):
- docs/ALL-REASONABLE-AUDIT-20261226.md — 34 items
- docs/CREATE-BOT-ADVANCED-AUDIT-20261226.md — 7 items, owned
  by batch A2 (34-plan item 28), T1 verifies avatar item
- docs/CONNECTED-AUDIT-20261226.md — 15 items (batch K findings)
- docs/THREE-BOT-CHAT-AUDIT-20261226.md — 16 items, plan
  docs/THREE-BOT-FIX-PLAN-20261226.md batches T1-T5
- docs/BOT-CHAT-RIGHT-AUDIT-20261226.md — 15 items, mapped below
Pretty/ugly register landed: docs/BEAUTY-STAT-20261226.md
(keep 28 groups, ugly 87 items already owned below, batch23
weird list 13 classes with 5 remaining mapped into the 87).

## Coverage (machine-checked, each item exactly one owner)
COVERAGE-34 A1=2,4 A2=22,28 B=8,15,21,26,33 C=11,12,13 D=1,3,5,6,7,9,10 E=14,16,17,34 F=18,19,20 G=23 H=24,25,27 I=29,30,31 J=32
COVERAGE-CONNECTED K1=1,2,3,14 K2=4,5,6 K3=7,8,9,10,15 K4=11,12,13
COVERAGE-THREE T1=5,7,9,12,13 T2=1,2,3 T3=4,6 T4=8,10,11 T5=14,15,16
COVERAGE-BOTCHAT T1=1 T5=2,3,6,7,8,9 U1=4,5,10,11,12,13 U2=14,15
COVERAGE-CREATE A2=1,2,3,4,5,6,7

Overlap rule: numbered item owner fixes, other batches verify
only. Shape unchanged; workbench-ui single owner serial for UI
batches; backend batches may run parallel under dispatch-guard
claims. Every batch: guard test red-green, dual-end true-click
+ screenshots, labels enum-3 diff, fixed-name rebuild,
premerge-gate, CAS local integration, not pushed. CI terminal
proof pending ci-watch sync; no green, no next public batch.

## Done already
Batch A0 boot mascot images embedded in single file
(a9e96206c, ancestor of integration). Batch K audit itself
done (470f488a2); its 15 findings are K1-K4 below, not done.

## Order
K1 first (core loop broken connected), then A1 A2, F, B C D E,
T1 T2 T3 T4 T5, U1 U2, G H, K2 K3 K4, I (residual-only,
every batch dual-end), J. Backend parts of K1/K2 may run
parallel with UI batches; UI parts stay workbench-ui serial.

## Batch K1 — connected core loop (connected 1,2,3,14)
Dispatch 404: workbench-created employee must be dispatchable
through unified DispatchForm, task really created, right zone
reads it. Roster-truth race: never offer first-CEO form before
roster loaded, desktop and mobile. Created-employee modal:
one surface, no blocking modal plus duplicate toast.

## Batch F — connect model (18,19,20) Hughes ruling
18: no default model selected; Hughes chooses himself first,
then fills in. Neither OpenAI nor DeepSeek pre-selected.
19: outside only two choices, API Key and subscription login.
Subscription login is one entry; inside it all subscriptions
are operated: choose provider, log in, see status, disconnect.
No dead brand wall outside; position kept so real subscription
connects without page restructure. Install-ready: after
install Hughes can operate it directly; his own authorisation
clicks only, no password handling by Muse. Mature open-source
subscription/OAuth code audited first, direct use or light
adaptation, licence/NOTICE/SBOM same round, old dead-brand
surface deleted same round.
20: simple path first, advanced folds after, no repeated
unconnected copy.

## Batches A1 A2 B C D E G H I J
As docs/REASONABLE-FIX-PLAN-20261226.md (Batch F there amended
to the ruling above; this merged doc wins on conflict).
Reasonable-keep 8 groups re-checked every batch.

## Batches T1-T5
As docs/THREE-BOT-FIX-PLAN-20261226.md. Reasonable-keep 5
groups re-checked every batch.

## Batch U1 — single-Bot chat residuals (botchat 4,5,10,11,12,13)
Attach + gives visible feedback when unavailable, one pattern
with mic; quick actions reachable after first send; right-zone
all-tasks shows this Bot's tasks, not registry dump; evidence
card plain words and placement; print dialog never claims
backend data while unconnected; split-compare gated before
opening when fewer than 2 employees.

## Batch U2 — mobile chat residuals (botchat 14,15)
Computer drawer full-height sheet, never overlaps message or
input row; mobile header status only, permission/approval
detail behind employee profile (same as connected 15 owner K3
verifies).

## Batch K2 — connected noise/health (connected 4,5,6)
Health must not die with event loop; re-measure at load <4
before sizing (audit load 15-18 confounds). Failing background
calls wired or stopped, no silent 404/503/422 polling.
Permission/approval lines show last known or plain loading
with reason, not long syncing.

## Batch K3 — connected copy/a11y/status (connected 7,8,9,10,15)
Plain words for results empty state; aria-labels on send and
icon buttons; one status vocabulary; org page registry wording
off owner surface; mobile chat header truncated to status.

## Batch K4 — English UI (connected 11,12,13)
Language row opens options on click; chrome residue translated
(role/permission), user content untouched; date-format copy
fixed. English true-click every batch after K4.
