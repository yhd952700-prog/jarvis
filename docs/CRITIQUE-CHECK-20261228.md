# critique-check 20261228

Critique residual shapes beside score-check-b (critique scores)
and reflect-check (delta/entry/result), probe-proven in a temp
dir only. Judgement stays in the sole authority
`src/common/score_value.py` (split-secret delegates to the
org/auth authorities, shadow fold to principal_names); fence
label/text judged at the fence. 24-house mockery stays on per
Hughes until they mock us as 变态真狠; this batch repays:
overall 0.99 over 0.0 dimensions passed, and the fence label
forged its own delimiters.

## Defects and fixes

1. **Overall outside every dimension**: 0.99 over 0.0/0.0
   dimensions `passed=True` and converged; 0.0 over 1.0 read
   failed. Overall must lie within the dimension range when
   dimensions are present (no dimensions stays legitimate).
2. **Split-secret / shadow critique text**: `s.k-`/`sk@-`/
   `sk_-`/`ghp/.` + token, ZWJ/ZWNJ/NBSP/U+2028/soft-hyphen/
   word-joiner/enclosing glyphs rode strengths; shadow
   duplicates (good/GOOD/fullwidth) listed one verdict twice.
   Now refused; café/Chinese stays.
3. **Long strengths crashed reflect**: two 4000-char strengths
   overflowed the journal entry cap mid-run (ValueError).
   Reflection text is built from judged copies and bounded.
4. **Mutating generate poisoned the delta**: generate_fn
   received the live previous critique; mutating it crashed
   IterationDelta / could echo secret into the journal. It now
   receives a judged copy; previous is stored as its own copy;
   dimension changes judge both sides.
5. **Tampered repr echoed secret; tampered engine settings**:
   dataclass repr printed tampered summary/feedback verbatim;
   NaN target / string max_iterations after construction never
   converged or crashed reflect; journal handouts were live
   references. Repr is judged-only, settings re-judge at
   reflect start, journal handouts are judged copies.
6. **Fence label forgery**: `fence_untrusted` label carried
   quotes/newlines and forged delimiter/instruction lines;
   evil/container/huge text rode the f-string. Label is one
   canonical token, text exact bounded str, garbage refuses.

## Verification

Guard `tests/test_critique_check_20261228.py` red 5 -> green 5;
score-b + reflect + critique guards 14 passed; reasoning
reflection subsets 10 + 18 passed; fence guard passed
(`--noconftest`, high load, CI is terminal); ruff F,E9 clean;
tests zero deleted.

Stock bad rows are not rewritten or deleted here (Hughes
approved deletion needs backup + list + CI-green round).
Deploy note: overall outside dimension range, split-secret/
shadow critique text, and non-token fence labels now refuse.
Unverified: CI terminal state, full conftest suite, resident
old tree, Windows real machine, real-model evaluate.
