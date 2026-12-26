# Ancestor check 2026-12-26

Method: `git rev-list integration/jarvis-2.0` (6674 ancestors at audit head
0edf3d888) intersected with `git reflog show integration/jarvis-2.0`
(1577 entries). A reflog head missing from the ancestor set is a head that
was overwritten by a later CAS/update-ref (the voice-sweep class).

Result: 8 overwritten heads, content not lost in any of them.

Equivalent patch recovered (git cherry `-`, same subject in ancestry):
- 092c82e08 voice sweep -> 92b720731
- 88ca74fba dual-engine 330A -> 8c6d0d9ff
- 0844914ed life/support Idempotency-Key -> 5b4efdd16
- 02cc30363 suggestion A contract -> ab1fbdb44

Merge heads overwritten, every parent an ancestor (content via parents):
- 731ce95d0 merge openclaw vendor slice A (parents 526c1729d, 107efc0e5)
- 140b5a8d2 dual-engine 102 merge (4 parents, all ancestors)
- 0b335218b merge(ci-public-b) (parents 1d89476f9, b5dbf9478)

Re-applied in different formatting (git cherry `+`, fix present in tree):
- 803aa3fde installer line-start #13 preprocessor clash: current
  installer/jarvis.iss has `+ #13#10 +` inline and zero line-start #13.

Rule going forward: CAS merge must verify the previous integration head is
an ancestor of the new head before update-ref; if another line advanced
integration, rebase/cherry-pick onto the new head instead of overwriting.
Re-run this reflog-vs-ancestors audit after any suspected overwrite.

Unverified: merge-tree conflict resolutions of the 3 merge heads beyond
parent ancestry; CI terminal; resident old tree.
