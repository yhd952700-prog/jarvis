# Guard check B (input guard) 2026-12-26
Baseline integration d510e9fdb. Surface: src/common/input_guard.py (+ payload_value strict_json_ok).
Probe-proven defects fixed, guard tests/test_guard_check_b_guard.py:
1. scan_json_shape accepted mismatched brackets ({"a":] / [1,2}) — frames now carry opener, mismatch refused.
2. trim_for_error echoed secret_text strings outside dict keys, unsafe control chars, huge ints, NaN; non-str keys collided on one placeholder losing entries — now redacted/bounded/indexed.
3. body_model_from_field missed `Model | None` (UnionType) and Annotated[Model,...]; empty model_fields={} read as no model — now unwrapped, is-not-None.
4. field_label_from_info passed unsafe/overlong titles; translate_validation_error value_error passed unsafe control — now cleaned/capped.
5. strict_json_ok treated DAG shared subobjects as circular (seen never released) — path-set semantics, true cycles still refused.
6. normalize_required_text min_chars>max_chars gave misleading empty error — bounds relation validated.
Residual: unclosed containers/unterminated strings still delegated to json.loads (documented); scan is shape-only, not full JSON grammar.
Unverified: CI terminal, full conftest suite, resident old tree, live gateway.
