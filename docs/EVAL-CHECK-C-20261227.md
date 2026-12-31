# EVAL-CHECK-C 2026-12-27

Scope: knowledge retrieval evaluation residual --
`src/knowledge/evaluation.py` provider build/probe, ranked/signals,
derive/summarize, threshold sweep, comparison/expand, baseline
report. LLM-eval envelope/verdict (eval-check/b), evaluator,
metrics verdict, golden, redteam already judged, not redone.
Probe: tmp only, never system files.

Probe-proven defects: container provider/base_url/api_key crashed
raw, unknown provider echoed unbounded, credential URL rode into
the report note; probe accepted garbage timeout (crash), unbounded
payload, numeric/container model names str()-ified; bare-string
relevant/raw_ranked widened to characters, marker/abstained
"false" read true, NaN top score read confident, container hits
crashed ranking; NaN/out-of-range metrics rode summaries; empty
sweep fabricated a recommended threshold set with
holds_abstention=true, garbage grids crashed, container
calibrated_for rode into env; comparison rows forged lines and
secret reprs, bare-string providers widened to characters,
available="false" expanded; NaN baseline metrics read
regression=False (fake pass), garbage result KeyError; container
embedder identity rode reports; NaN/string/negative gate config
read confident or crashed replay.

Fix: `src/common/eval_value.py` sole authority extended
(provider_key/optional_eval_text/eval_base_url delegating the
integration URL authority/eval_score/eval_unit/eval_count/
eval_flag/eval_ids/eval_grid/eval_model_names); evaluation.py
consumes it everywhere -- judged provider/probe (bounded strict
JSON, exact model names), ranked/signals/derive, summarize
(garbage metrics 0.0, abstained only real True), sweep (judged
grids, empty rows recommend nothing), comparison/expand
(single-line bounded, available only real True), baseline
(finite [0,1] metrics or neutral refusal), judged gate config.

Guard tests/test_eval_check_c_20261227.py red 5 -> green 5.
Regression: see journal (--noconftest labelled, CI terminal
decides).

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; none deleted here).
Unverified: CI terminal, full conftest, resident old tree,
Windows, real Ollama/OpenAI accounts.
