# PKCE-CHECK-I 2026-12-28

Residual shapes after pkce first/b/c/d/e/h (oauth judged surfaces
not redone), probe temp-only fake values first proved all riding
verifier/challenge/pending. Judgement stays sole authority
`src/common/pkce_value.py`; TS mint core receives typed facts
(distinct/period/run) unchanged in shape.

## True defects fixed
1. Stride 5..10 interleaved alphabets (86 chars, distinct
   17-21) passed; stride judgement stopped at 4. Now stride
   2..12, floor 10 steps (stride<=4) / 8 steps (stride>=5).
2. Counting blocks with constant step >=3 (hex pairs
   00 03 06 ... / 00 05 0a ... / 00 0a 14 ...) passed; only
   step 1/2 judged. Now any constant nonzero step, 8 chunks.
3. base64url/hex encodings of sequential bytes (0..63) or an
   English phrase passed verifier and (43-char) challenge.
   Now canonical base64url / even hex is decoded and judged:
   constant-step byte run >=16, or all-printable with >=2
   word spaces at >=24 bytes. Genuine digests/verifiers decode
   to random bytes and never trip it.
4. Long repeated substring with a tail (phrase repeated +
   digits, block pasted twice) passed; exact-period judgement
   needs whole-text tiling. Now any repeated 12-mer refuses.

## Verification
- Guards `tests/test_pkce_check_i_20261228.py` red 2 -> green.
- Random negatives: 2000 generated verifiers + 2000 real
  S256 challenges + 3000 random alnum/hex/lower run checks,
  zero refused (probe, temp-only).
- Narrow regression labelled in journal (--noconftest,
  high load; CI terminal state authoritative).

## Residual / deployment
Stock bad rows not rewritten/deleted (Hughes approved deletion
needs backup+list+CI-green round; none deleted here).
Structured predictable pending verifiers refuse at exchange;
re-initiate the flow. Single known phrase without repetition
or encoding still has no written wordlist rule (registered
pkce-check-h, not invented here).
Unverified: CI terminal, full conftest, resident old tree,
real vendor account, Windows real machine.
