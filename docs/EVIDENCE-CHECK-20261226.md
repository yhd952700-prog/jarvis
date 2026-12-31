# EVIDENCE-CHECK 20261226

Scope: evidence-chain source/claim/run shapes, ledger legacy rows,
OpenAlex/Crossref payload shapes, research/fetch parameters.
Trust-tier/guard/conflict judgement stays in the TS evidence-chain
core; deliverable identity stays in `deliverable_value`.

New sole shape authority: `src/common/evidence_value.py`.

Defects fixed (probe-proven):
1. Garbage/far-future `fetched_at` counted as valid evidence;
   list excerpt/title/file_path were str()-ified into repr
   evidence. Now stamps must parse (fetch stamps not far-future),
   fields are string-only bounded, non-dict source reads invalid.
2. `space_id` list became repr Space; claims bare string / non-dict
   claim crashed; NaN/list claim value rode in as text;
   provider_errors bare string split per character; duplicate
   claim/source ids collided. Now judged, capped (200 claims /
   50 sources), duplicates regenerated.
3. One legacy bad run row crashed list/latest/status; duplicate
   run_id and garbage status/counts rode through. Read-side
   cleaning skips bad rows, first run_id wins, no rewrite.
4. Scholarly payloads: non-dict data/results/items crashed,
   Crossref string title joined per character (`a b c`), bad
   inverted-index positions / date-parts crashed or rode. Now
   shape-guarded, honest empty on garbage.
5. Research/fetch params: string max_results/deep_read_top
   crashed, `include_scholarly="false"` was truthy, garbage
   timeout rode into urlopen. Now bounded ints, only true True,
   finite clamped timeout.

Residuals: stored bad rows are skipped on read, not rewritten
(deletion needs Hughes approval); screenshot/file evidence still
trusts the caller's path reference (existence not re-verified).
Unverified: CI terminal, full conftest, resident old tree, real
OpenAlex/Crossref network.
