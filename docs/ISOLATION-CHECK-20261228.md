# ISOLATION-CHECK 20261228

Isolation = Space isolation authority `src/common/space_value.py`.
Probe (temp dir only) proved residuals beside judged
space/company/tenant/redteam faces:

1. Remaining-punctuation split secrets (`s;k-`, `s,k-`,
   `s!k-`, `sk·-`, en-dash + token) rode Space ids/names and
   file-map paths. Judgement delegates to the grant
   all-punctuation `_split_secret` authority; O'Brien/café kept.
2. Isolation synonym ownership keys (`partition_id`,
   `shard_id`, `realm_id`, `domain_id`, `zone_id`, `cell_id`,
   `environment_id`, `env_id`, `segment_id`, `slice_id`,
   `boundary_id`, `isolation_id`, `dataspace_id`, bare and
   `x-`/`_key` spellings) read as no-Space global. Whole meta
   now refused fail-closed.
3. Percent-encoded canonical keys (`space%5fid`,
   `%73pace_id`, double-encoded) shadowed `space_id`;
   `theme%5fcolor` twinned `theme_color` in layouts.
   Canonical-key judgement bounded-decodes percent spellings;
   literal `discount%` kept.
4. Unbounded keys (100k) rode ownership meta, stored rows
   and office layouts (top and nested). Keys capped at 256.

Guard `tests/test_isolation_check_20261228.py` red 4 -> green 4.
Narrow regression space b/c/d + tenant + company b/c +
redteam-d + isolation 35 passed `--noconftest` (high load,
labelled; terminal state by CI). Ruff F,E9 clean.
Stock bad rows not rewritten/deleted. Unverified: CI
terminal, full conftest, resident old tree, Windows, real
accounts. Deployment: punctuation-split secret ids/names,
isolation-synonym ownership meta, percent-encoded canonical
keys and >256-char keys refused from now on.
