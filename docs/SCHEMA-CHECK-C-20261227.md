# SCHEMA-CHECK-C 20261227

Residual exact/secret/unbounded shapes in the sole authority
`src/common/schema_value.py`; schema-check a/b judged surfaces
(pipeline validators, hermes arg_coercion, dual-engine protocol,
OpenAPI client generation) not redone. Probe first (temp dir only),
all proved before the fix.

## True defects fixed
1. Evil subclass hooks forged schemas: str-subclass `strip/lower`
   turned a bogus type name into `int`, evil dict `items/get`
   forged fields/OpenAPI paths, evil float `__float__` forged
   finite bounds, garbage flag default `"false"` rode back truthy.
   Now exact types everywhere, exact-metaclass type specs, garbage
   defaults refused.
2. Secret/unsafe text rode: secret-shaped field names, patterns,
   enum values, JSON-schema defaults and OpenAPI paths/ids, plus
   bidi/surrogate JSON-schema text. Now rejected via
   `session_value.secret_shaped_text` + Cc/Cf/Cs/Zl/Zp judgement;
   bytes patterns refused (crashed str matching downstream).
3. Unbounded/astronomical shapes: 1MB JSON-schema strings (node
   count only), `10**400` maximum/enum ints, astronomical
   `max_length`, 100k-char unique keys copied whole. Now string
   64KiB/total 1M chars, int bit-length, length-bound and digest
   unique keys with a shared node budget.
4. Duplicate normalised field labels (`" a "` + `"a"`) silently
   overwrote the earlier field's rules; now refused.

## Verification
Guard `tests/test_schema_check_c_20261227.py` (probe red first),
narrow regression with schema-check a/b guards extracted to a temp
dir, `--noconftest` under load; CI terminal is the proof. Stored
bad rows are read-cleaned/refused only, never rewritten or deleted
(Hughes-approved deletion needs backup + list + CI-green round).
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real model/MCP/OpenAPI accounts.
