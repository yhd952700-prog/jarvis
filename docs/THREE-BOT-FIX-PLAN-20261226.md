# Three-Bot 16-item fix plan — 2026-12-26

Source: docs/THREE-BOT-CHAT-AUDIT-20261226.md (CEO 1-3, space lead
4-7, member 8-11, shared 12-16). Hughes: CEO, space-lead and
member chat windows and right zones judged separately.
Rule: shape unchanged (three zones, entries, keys), workbench-ui
single owner serial batches, horizontal comparison measured,
dual-end true-click + screenshots, labels enum-3 diff, fixed-name
rebuild each batch. No fake buttons or fake data; unconnected
state stays honest. Role difference must be working difference,
not label-only; role facts come from the one Bot record, never a
second hard-copied table. Mature open-source patterns may be
compared for organisation; Hughes's fixed shape is not replaced
by an upstream interface, and any adopted code deletes the old
surface in the same round with NOTICE/SBOM.
Overlap rule: numbered item owner fixes, other batches verify
only. Item 13 is owned here (create-Bot audit item 1 / 34-plan
A2 verifies); item 15 owned here (34-plan J item 32 verifies);
item 16 owned here (34-plan A1 item 4 verifies); item 14 owned
here (34-plan B item 33 verifies); item 10 owned here
(create-Bot lead/member differentiation verifies).

## Batch T1 — identity at a glance (5,7,9,12,13)
Header never shows empty-field double dot; reporting line in
header for lead (to CEO) and member (to lead), CEO to Hughes.
Lead profile department follows create rule (members only;
lead shows no-department like CEO). Roster indents member under
its lead. Default avatars distinct per Bot: next unused family
avatar, never three identical. Accept: three Bots distinguishable
in roster/chat/right screenshots; header text exact per role.

## Batch T2 — CEO roll-up (1,2,3)
CEO suggestions CEO-shaped: all-Space overview, approvals across
Spaces, lead status. CEO right zone gains roll-up card (Spaces,
leads, pending approvals) above single-Bot cards, honest empty
when unconnected. Conclusion-evidence card presence rule stated
and identical logic all roles (shown when evidence exists, else
honest empty), no below-fold inconsistency. Accept: CEO chat and
right visibly differ from lead/member; counts only from real data.

## Batch T3 — lead workspace (4,6)
Lead without Space gets assign/create-Space prompt in chat and
right zone until assigned; creating lead before Space stays
allowed but never silent. Lead suggestions and right zone
lead-shaped: member list, dispatch-to-member entry (prefilled
member, not lead itself), Space task roll-up honest empty.
Accept: lead can do lead work from its own surface; prompt
disappears after assignment in true-click flow.

## Batch T4 — member surface (8,10,11)
Member suggestions duty-shaped from its own duty text, no
lead/CEO actions. Member right zone shows narrower scope:
permission line and key availability differ visibly from CEO/lead
with reasons, safety defaults unchanged. Member chat offers
escalation path (report to / ask lead) beside dispatch.
Accept: member starters contain duty words; narrower scope
readable without opening profile; escalation entry true-clicked.

## Batch T5 — shared dedup and noise (14,15,16)
Toolbar and welcome entries deduped to one entry per action,
same for all roles, no dead-end before first message. One global
unconnected state; per-card repetition only where it changes
what Hughes can do; created toast never overlaps header.
Right six keys state per-key reason while unconnected; team
computer tab role scope stated. Accept: duplicate entry count
zero in labels diff; unconnected copy count measured down;
six keys each carry reason or work.

## Regression every batch
Reasonable-keep 5 groups re-checked: auto-enter own chat,
roster order and switching without bleed, reporting chain,
dispatch prefilled per Bot honest unconnected, right zone per
Bot same shape, profile complete with archive/delete confirm.
Also 34-plan reasonable-keep 8 groups. Guard test red-green,
premerge-gate, CAS local, not pushed. CI terminal proof pending
ci-watch sync; connected backend, real model, mobile three-role
switching and English locale remain unverified until audited.
Order T1 T2 T3 T4 T5, serial under workbench-ui singleton.
