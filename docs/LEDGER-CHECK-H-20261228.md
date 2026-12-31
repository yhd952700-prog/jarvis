# Ledger check H — 2026-12-28

Residual shapes after ledger a–g (finance / expense+upgrade+
selfmod / economy / ops drilldown / exact-secret-unbounded /
shadow-identity). Judgement stays in the sole authority
`src/common/ledger_value.py`; probes in temp dir only.

## True defects (probe-proven, then fixed)

1. **Detail sensitive-key variants rode**: `api.key`,
   `pass-word`, `a p i_key`, `token_value`, `secret2`,
   `api_key_v2`, `access-token-value` were accepted as
   detail keys beside the judged spellings. Now separator-
   squashed + suffix variants refuse; legit neighbours
   `token_count` / `secretary` keep.
2. **Shadow duplicate detail keys coexisted**: `name` +
   Cyrillic-homoglyph / case / fullwidth spellings were two
   fields. Now shadow-folded duplicates refuse whole.
3. **Drill numeric text garbage/shadow rode**: token/cost
   output accepted `banana`, `1_000`, fullwidth digits,
   `+5`, padded and leading-zero text. Now canonical
   decimal text only; `-0` normalizes to `0`.
4. **Drill int fact shadow spelling**: Python `int()`
   silently accepted fullwidth/underscore/padded/leading-
   zero text the TS core reads garbage. Now canonical
   decimal spelling only, else `ValueError` fact.

## Residual / unverified

- Stored bad rows not rewritten/deleted (Hughes approved
  deletion; backup + list + CI-green round).
- CI terminal, full conftest, resident old tree, Windows
  real machine, true account ledger unverified.
- Deployment: detail payloads carrying the above sensitive
  key variants or shadow duplicates now refuse; drill rows
  with non-canonical numeric text read None / ValueError.
