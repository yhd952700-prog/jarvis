# Ollama audit 20261229 (queue 65, ~190k stars snapshot)
Licence: runtime MIT Copyright (c) Ollama (public licence text via
pkg.go.dev mirror; direct clone refused twice, noted). Weights carry
their own licences; ollama.com cloud/registry under ToS, not MIT.
Only design learned, no code copied, not installed/run, no account.
Trade is just one job Jarvis does, not core. No default model.

## Three piles
- Already stronger: approval gate, Space isolation, no default model
  preselected, spend caps, localhost binding, telemetry off, local
  backend verdict cleaning (ollama/llama_cpp tiers already judged).
- Missing worth learning (landed): local-model load/residency
  judgement in src/common/localmodel_value.py sole authority
  judged_local_model_load/local_model_may_load: no owner pick ->
  refuse_no_owner_pick (probed-first never auto-loads), weights
  licence unchecked -> refuse, model > free memory -> refuse,
  keep_alive bounded 0..3600s (forever -1 refused), garbage None.
- Not learning: whole Go runtime as second model authority, cloud
  models/account default, registry pull default, 0.0.0.0 bind,
  Modelfile system-prompt models as Bot identity, library catalogue.
- Trigger register: num_ctx vs VRAM sizing judgement, parallel/
  max-loaded queue judgement, Modelfile parameter bounds, pull
  digest/licence register per weight, unload-on-pressure judgement.
  Await real local-model wiring.

## Mockery (60 methods, evidence)
[法2] They pull/run a model in two commands and chat locally;
Jarvis local model not wired to owner daily use - judgement repaid,
real load owed. [法1] ~190k stars real releases vs CI red / real
backend not connected / Windows unverified / no formal package /
Release zero - all owed. [法22] Runtime MIT but weights/cloud
separate - Jarvis must not call pulled weights MIT. [法29] Any-job
spot check: local chat is one job among many, not core.
