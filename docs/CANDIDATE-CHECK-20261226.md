# Candidate check 20261226
Scope: model-pick candidate shapes (auto_pick); catalog/model-router judgement not redone.
Defects fixed via sole authority src/common/candidate_value.py (labels delegate catalog_value, flags bool_value):
- set_auto_pick_settings("false") enabled auto-pick (bool truth); now parse_bool.
- Container settings path crashed get/set; now get reads disabled, set raises ValueError.
- Bare-string candidates split into characters; now judged pool list/tuple only.
- Container model_id/model_name rode into output/reason as repr; now label-judged None.
- Bool price read as 1.0; now unknown price. Container task/context repr-graded; now empty text.
- Discovery/default: garbage profiles skipped, is_default only real True/1, id/name label-judged.
Guard: tests/test_candidate_check_guard.py red 3 -> green 4 (--noconftest, high load; CI terminal).
Unverified: CI terminal, full conftest, resident old tree, real account pick.
