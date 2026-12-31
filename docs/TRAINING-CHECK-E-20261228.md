# TRAINING-CHECK-E 20261228

Scope: training residual new shapes; training first/c, exam a-e,
job a-g, dataset/sample/data/distill already judged, not redone.
Probes temp only, fake values, all hit before fix. Judgement
stays with the sole authority `src/common/distill_value.py`
(synonym-spaced secret delegates to the compliance leaf
`_synonym_spaced_secret`, PII to redaction `pii_violations`).
24-house mockery stays on until it flips to 变态真狠.

## Defects fixed
1. Space-separated synonym secret (`magic_link`/`invite_code`/
   `reset_code <value>`, leet `p@ssword <value>`) and labelled
   PII (voter id, pickup code, labelled ID) rode question and
   answer into split, exam and the exported training JSONL;
   sanitize missed them (0 hits). Now refused/held whole;
   password-manager / token-count prose keeps. Answer
   split-secret phrases stay the export-rescan/keyword
   judgement per training-check-c.
2. Wrapped `[classification]` / variant-tail `classification。`
   shadow keys beside the exact key were a second payload.
3. Wrapped `[sensitive]`/`[summary]`, leet `summ@ry`, and
   机密级/绝密/top_secret level synonyms read unknown.
4. Wrapped `[ex-1]`, variant-tail and namespace-synonym
   (`subject:`/`login:`) example ids posed beside the canonical
   identity; PII teacher/source rows served.
5. Wrapped/leet harvest roles (`[user]`, `us3r`) lost the pair;
   a 100000 garbage prefix hid heldout exam rows (and harvest
   pairs) behind the slice.
6. The same answer under a second question crossed the exam
   wall (train twin / heldout twin) and duplicate rows
   inflated the exam count and export.

## Verification
Guard `tests/test_training_check_e_20261228.py` red (import +
probe) -> green 6. Narrow regression training/distill/exam/
job-g 62 passed; compliance/gdpr/payload/session/actor/agent/
dataset/sample/data 48 passed (`--noconftest`, high load,
terminal state is CI). Assignment-b collection needs a root
module outside the sparse tree, not run. Ruff F,E9 clean.
Premerge script not in sparse tree, not run. Tests zero
deleted.

Stock bad rows are read-cleaned only, not rewritten or
deleted (Hughes approved deletion needs backup + list + CI
green round; no data deleted here). Deployment: synonym
secret / labelled PII training text, wrapped shadow keys and
wrapped/namespace ids are refused from now; wrapped/leet
level, category and harvest role read the true word.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real paid channel/accounts.
