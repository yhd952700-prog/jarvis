# VALIDATOR-CHECK-B 2026-12-28

Scope: validator residual new shapes; validator-check 20261226
judged faces, schema-check pipeline validators and
verifier/verification checks were not redone. Probes in a temp
dir first proved each defect. Sole authority remains
`src/common/validator_value.py` (shadow fold delegates to
`catalog_value`, identity edge/shape to `principal_names`,
plain/split/encoded secret to `distill_value`); the weaker
planner-local secret-key regex copy was deleted.

## True defects fixed
1. Shadow scope keys rode inputs: `spaceId` / `Space_Id` /
   `space-id` / `.space_id` / `(space_id)` / padded /
   `space__id` / `tenantId` in nested inputs passed the exact
   `space_id` strip and propagated a cross-Space claim
   downstream. Now squashed scope spellings are judged/stripped
   the same; shadow known spec/wrapper keys (fullwidth `name`
   beside `name`, `Tasks` beside `tasks`, wrapper `spaceId`)
   refuse instead of silently dropping a second row.
2. Secret text rode: plain/split/entity/percent-encoded secret
   in description and assign_reason, split/encoded secret
   input values, and bare credential-named input keys
   (`token`/`auth`/`bearer`/`jwt`/`session`/`api_key2`/
   `pass_word`) passed. Now refused whole; ordinary prose
   (`fish & chips`, `100% coverage`) and identifiers
   (`author`, `token_count`) keep.
3. `optional_text_or_none` judged with `isinstance`: an evil
   str subclass `strip()` fabricated `"admin"`, a garbage cap
   crashed the comparison, a truthy string read multiline.
   Now exact str, judged cap, exact multiline flag.
4. Tuple/set/frozenset input values silently became `None` in
   the deep copy -- a different plan than the model wrote, and
   a scope claim inside a tuple was erased instead of judged.
   Now JSON shapes only, refused whole.
5. Depends double-counted one identity (`Alice`/`alice`/
   `ALICE`, `0` beside `"0"`); capability/assignee edge and
   injection spellings (`.alice`, `(alice)`, `alice;rm`) posed
   beside the bare identity. Now one dependency one identity,
   identity faces delegate to the principal authority; display
   task names keep the label face.
6. Schema property names judged as labels but never matched
   the payload (`" n "`, fullwidth, `.n`), shadow duplicate
   properties posed a second row, and the judged return aliased
   the caller's spec dict with extra keys (a secret enum)
   riding. Now canonical names only, shadow duplicates refuse,
   judged copy carries only the type. Nested/extra secret in a
   validated result (`o.api_key`, array secret) rode, and the
   error face echoed the secret back in `raw_response`; both
   now refuse/read empty.

Residual: stored bad rows are not rewritten or deleted
(Hughes-approved deletion needs backup + list + CI-green
round); alias priority (`name` over `title`) and wrapper
priority are documented contracts, unchanged; undeclared
ordinary plan fields remain ignored by design.
Unverified: CI terminal state, full conftest suite, resident
old tree, Windows real machine, real model/account,
json_repair venv baseline.
