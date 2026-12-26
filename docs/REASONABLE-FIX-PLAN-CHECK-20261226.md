# Reasonable fix plan check — 2026-12-26

Checked plan docs/REASONABLE-FIX-PLAN-20261226.md (0ba846f66)
against docs/ALL-REASONABLE-AUDIT-20261226.md (34 items) and
Hughes follow-ups 2026-12-26 11:02-11:06 PST.

## Coverage verdict
- Items 1-34 each appear in exactly one batch A-J: 34/34, no
  duplicate, no omission (machine-counted).
- Create-Bot seven findings are inside batch A item 28.
- Shape-unchanged, workbench-ui single owner, horizontal
  comparison, dual-end true-click, labels diff, fixed-name
  rebuild per batch: present.

## Gaps found and plan amended same round
1. Boot mascot images broken in Hughes screenshot (broken-image
   icons, only text) is NOT in the 34 items; item 6 only covers
   boot tech text. Added batch A0 first: embed images in the
   single file, verify opening exactly as Hughes opens it.
2. Unverified surfaces Hughes ordered looked at too
   (connected backend, with-employee chat/task flows, English
   locale) had no batch. Added read-only audit batch K before
   any claim that everything was clicked; new findings append
   as items 35+ into batches, never silently dropped.
3. Batch A overloaded (dead controls + tool over-claim +
   identity cards + seven create findings). Split A1/A2.
4. Overlap ownership: item 32 (J) vs repeated unconnected copy
   in D item 3 / F item 20; item 33 (B) vs org-chain repeats
   D5/E16; item 34 (E) vs empty states D10/E14; routine B15
   vs settings folds B26/H. Rule: numbered item owner fixes,
   other batches only verify, no double fix.
5. Reasonable-keep list (8 groups) had no regression guard.
   Each batch must re-check keep list still holds.
6. Mobile batch I last risks redoing desktop fixes; each batch
   already dual-end, I is residual-only.
7. F item 18: DeepSeek is tentative/changeable, do not
   hard-code it as permanent default. H item 27: show approved
   $5/day + $1/task, do not change caps in a copy batch.

## Order after amendment
A0 boot images -> A1 -> A2 -> B -> C -> D -> E -> F -> G ->
H -> I residual -> J -> K audit (K may run read-only in
parallel, findings feed back). CI terminal proof still pending
ci-watch sync; nothing pushed public by this check.
