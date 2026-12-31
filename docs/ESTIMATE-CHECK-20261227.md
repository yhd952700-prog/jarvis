# ESTIMATE-CHECK 2026-12-27

Scope: estimate residual surfaces not yet judged -- SmartRouter
`_estimate_cost`/`_estimate_latency`, ModelRouter
`_estimate_latency`, distill `estimate_training_cost_usd`.
Already judged, not redone: sizing-estimate contract, economy
estimate_cost(s), trial estimate_cost, TTS estimate, provider
normalization estimate_cost, registry estimate_cost, metering
savings_estimate, capacity estimate, estimate_tokens.

True defects (probe-proven): NaN/negative/bool/container price
poisoned or crashed routing cost; tampered token fields crashed
or read inf latency; garbage base latency read NaN/negative;
garbage context crashed or read negative latency; garbage
channel crashed estimate_training_cost_usd and echoed channel
exception text; garbage snapshot/epochs would crash once priced.

Fix: judgement sole authority `src/common/estimate_value.py`
(token counts delegate router_value). Garbage price reads 0,
garbage tokens 0, garbage base latency 500ms default, context
bonus bounded [0,200], garbage snapshot/epochs/channel reads
None (unknown, service refuses -- never fabricated 0, never
secret echo).

Tests: guard `tests/test_estimate_check_20261227.py` red 28 ->
green 45 passed (--noconftest labelled). Regression router
a/b/c + price-sweep: 11 passed, 10 red pre-existing in this
tree (TS sidecar unavailable; baseline stash-verified same
reds in router-c/price-sweep). ruff F,E9 clean.

Residual: stored bad rows not rewritten/deleted (Hughes
approved deletion; backup+list+CI-green round). Unverified:
CI terminal, full conftest, resident old tree, true sidecar
pricing, Windows.
