# PARSE-CHECK-B 20261228

Parse residual new shapes; parse-check 20261227 judged faces not
redone. Judgement stays with the sole authority
`src/common/parse_value.py` (shadow-duplicate keys delegate
catalog `squashed_key`/`shadow_known_key`, secret-shaped keys
delegate distill `secret_shaped`). Probes temp-only, all hit.

## True defects fixed

1. **Shadow-digit length crashed judgement**: superscript/circled
   digits pass `isdigit()` and `int()` raised inside
   `parse_verdict_or_none` (client call crashed instead of failing
   closed); fullwidth/Arabic digits and leading zeros read as
   canonical lengths. Now only canonical ASCII decimal crosses.
2. **Evil verdict rode**: an evil str subclass action
   (`__eq__` always True) rode into the judged verdict. Verdict
   values are now exact-typed against the expected verdict and
   the canonical expected copy returns.
3. **Garbage staged facts read absent**: non-bool fact values
   (1, "false", evil int) were silently ignored. Present bool
   facts must now be exact bool/None.
4. **Shadow duplicate fact keys**: fullwidth/camel/separator
   spellings of fact keys beside the exact keys rode into the IPC
   request as a second fact identity. `parse_params_shadow_ok`
   refuses them in verdict judgement and `build_request`.
5. **Result key/total shapes**: `parse_result_ok` accepted shadow
   duplicate keys (`a`/`Ａ`, `user_name`/`userName`), bidi/PUA
   keys, secret-shaped keys, -0.0, and unbounded total text
   (100 x 1M chars from a 1M-capped input). Keys are now judged,
   -0.0 refuses, total text caps at 2,000,000.
   `parse_json_object` inherits both refusals.
6. **Garbage exact-text limit crashed**: non-int/bool/negative
   limits now read None.

## Verification

Guard `tests/test_parse_check_b_20261228.py` red 6 -> green 6.
Narrow regression parse 20261227+b 12 passed, validator guards
6 passed (`--noconftest`, high load, CI terminal authoritative);
dual-engine llm-json 1 passed / 1 failed on missing `json_repair`
in the tools venv (known baseline since parse-check 20261227,
not this batch). Ruff F,E9 clean. Tests zero deletions.

Residual: stock bad rows not rewritten/deleted (Hughes-approved
deletion needs backup + list + CI-green round). Deployment:
shadow-digit/leading-zero length facts, shadow fact keys,
shadow-duplicate/bidi/PUA/secret-shaped result keys and -0.0
results now refuse. Unverified: CI terminal, full conftest,
resident old tree, Windows real machine, real model/account,
real json-repair venv.
