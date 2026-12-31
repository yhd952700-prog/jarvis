# TAX-CHECK-E 2026-12-28

Residual shapes beside tax-check C, probe-proven temp-only.
Judgement stays in the sole authorities: identity in
`src/common/ledger_value.py` (delegating reserved-identity
to approval, alias stem/component to path), money/read
projection in `src/ai/finance_ledger.py`.

1. Namespace/alias second identity: `agent:alice`,
   `space:ops`, `human/alice`, `CON`, `con.txt`, `nul`,
   `COM1` rode as account names; `agent:alice`, `CON`,
   `alice.`, `alice:ads`, `a/b`, `../x` rode as Space ids
   beside the bare identity. Now refused on the
   account/Space faces only (expense category `CON`
   keeps, expense check D). Hierarchy colon
   (`Assets:Cash`), `null corp`, café, Chinese keep.
2. Stored-row extra-key echo: unknown keys on stored
   account/entry/line rows (secret-shaped values, giant
   notes) echoed verbatim from `list_accounts`/
   `list_entries`, and a secret-shaped stored memo rode
   the read face while export already cleaned it. Read
   faces now project known fields only; secret memo
   reads empty.
3. Shadow money: evil str subclass forged the amount
   via `__str__`; `1_000`, fullwidth digits, `1e2`,
   `+5`, `.5`, floats rode a Decimal-exact ledger.
   `_money` now takes exact Decimal/int or canonical
   decimal text only. Stored amounts are canonical
   `str(Decimal)`, tax read-back unaffected.

Guard `tests/test_tax_check_e_20261228.py` red 4 -> green 4.
Narrow regression tax/ledger/expense/currency/account
55 passed (`--noconftest` labelled, CI is terminal).
Ruff F,E9 clean. Premerge script not in sparse tree,
not run honestly. Tests zero deleted.

Deployment: namespace/alias account and Space identities
refused henceforth (stock rows read as no-match, never
rewritten/deleted in this batch); float/shadow-spelling
amounts refused, send canonical decimal text.
Unverified: CI terminal, full conftest, resident old
tree, Windows real machine, real ledger/accounts.
