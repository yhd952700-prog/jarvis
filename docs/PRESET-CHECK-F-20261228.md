# PRESET-CHECK-F 2026-12-28

Preset residual new shapes; preset first/b/c/d/e and catalog
preset shadow-key faces not redone. Probe temp-only first,
guard red 5 then green 6. Judgement stays with the sole
authorities `src/common/preset_value.py` +
`src/common/catalog_value.py` `shadow_known_key`/`squashed_key`
(decoding delegates protocol, secret delegates distill,
sensitive keys delegate tracing/event). 24-house mockery
stays on per Hughes until it flips to awe.

## Defects fixed
1. Injection-separator identity: `alice;bob` / `alice|bob` /
   comma / `?` / `#` rode as preset id, provider, scope,
   credential_env and env key beside the bare name. Now
   refused; `llama3:8b` / `AT&T` / `mary-ann` keep.
2. Encoded shadow known key: `&#97;pi_key` / `%61pi_key` /
   `\u0061pi_key` / QP `=61pi_key` / `api&#95;key` bypassed
   the TS core exact `api_key` refusal on custom registration
   and table facts. `shadow_known_key` now decodes
   (entity/percent/escape + QP) before the squashed compare;
   exact `api_key` still crosses for the TS core to refuse,
   ordinary `note` keeps.
3. Sensitive synonym key: `database_url` /
   `connection_string` rode custom/facts/extra authorize
   params. Now refused via tracing/event authority (encoded
   spellings included); `resource` URL and `token_count` keep.
4. QP secret: `=73k-...` rode extra param value, custom hint
   and facts model across IPC. `_secret` now also delegates
   distill `secret_shaped` (QP/entity/percent/split);
   `a=20b` prose keeps.
5. Encoded vocabulary phantom: `official&#95;oauth` /
   `o&#97;uth` / `open&#105;d` / `std&#105;o` read unknown.
   Now decode and read the true word (scope dedupes with the
   bare spelling); encoded garbage still refuses.

## Verification
- Guard `tests/test_preset_check_f_20261228.py` red 5 green 6.
- Narrow regression preset all batches + catalog all batches
  74 passed (`--noconftest`, high load labelled; terminal
  state per CI).
- ruff F,E9 clean. premerge script not in sparse tree, not
  run, stated honestly. Tests zero deleted.

## Residual / deployment
Stock bad rows not rewritten/deleted (Hughes approved
deletion; needs backup + list + CI-green round, this line
deleted no data). Deployment: injection-separator preset/
provider/scope/env identities, encoded shadow keys and
sensitive synonym keys now refuse; QP secret now refuses;
encoded status/protocol/scope/transport now read the true
word. Unverified: CI terminal state, full conftest,
resident old tree, Windows real machine, real accounts.
