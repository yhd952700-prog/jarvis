# Transform check c (2026-12-28)

Residual typed-key/tamper shapes; transform a/b and stage-check
judged surfaces not redone. Sole authority
`src/common/transform_value.py` (field shape delegates to the
principal identity-shape authority); transform bodies re-judge
tampered config at run. 24-house mockery stays on until it
flips to awe at how hard Jarvis is checked.

Probe-proven fixes:
- Typed keys: True/1/1.0/"1" merged into one group/dedup/join
  key; keys are now (tag, value), -0.0 still one float key.
- Join records missing the key (None) matched each other and
  fabricated joined records; missing keys never match (left/
  right/outer emit them unmatched).
- Rename onto an existing unrenamed field silently lost the
  renamed value; now PipelineError (chain renames keep).
- Tampered config re-judged: bare-string normalize fields /
  split targets char-split, count-overwriting aggregations,
  dict type-cast target, garbage join/map/filter/sort config
  silently emptied or returned unsorted as success; all fail
  closed. Sort keys are judged typed scalars, mixed types
  order deterministically, NaN/evil keys refuse.
- Shadow-duplicate type-map/normalize fields silently
  overwrote; type-map/normalize judgement moved to the
  authority and rejects duplicates.
- Edge/encoded/traversal/ADS/device field spellings
  (.alice, (alice), ../alice, alice:ads.txt, %61lice,
  conin$, alice,) posed beside the bare field; _id/café/
  alice-bob/llama3:8b/a/b keep.
- Shadow-blank enum/bool/number spellings read true (NFKC
  folded NBSP to space); OWS-only stripping, shadow blank
  rejects.
- Evil __eq__ filter value fabricated a match; comparisons
  are typed (True != 1).
- Map value_func / callable cast results rode secret/inf;
  computed values are judged (exact containers still cross).

Guard `tests/test_transform_check_c_20261228.py` red 8 ->
green 8; transform a/b/c + stage 30 passed, pipelines +
pipelines_deep 225 passed (--noconftest, high load; terminal
state is CI). Ruff F,E9 clean; premerge script not in sparse
tree, not run. Tests zero deleted (b-batch key-shape
assertion updated to the typed shape).

Deployment: True/1/1.0 are distinct group/dedup/join keys;
missing join keys never match; rename collisions, tampered
config and shadow-duplicate config now raise; edge/encoded
field names reject. Stock bad rows not rewritten/deleted
(Hughes approved deletion needs backup + list + CI-green
round). Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real accounts.
