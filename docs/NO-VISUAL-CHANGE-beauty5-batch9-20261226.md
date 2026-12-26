# NO-VISUAL-CHANGE beauty5 batch9 2026-12-26
Dual-entry drift guard only; no shape, layout or copy change.
sync-workbench.py mirrors manifest/icons as well as index/assets,
honours its assets arguments, and --check verifies every sw.js
precache revision. Premerge gate blocks UI-surface diffs whose HEAD
dual entry / runtime copy has drifted. Runtime copy verified in
sync at batch start (index md5 eb429ff0, assets 101 files).
visual-baseline scenes not updated; CI Frontend Gates is final judge.
