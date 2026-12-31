"""ci-guard-value-cluster25: exact-int-in-range-or-None copy
faces delegate to the policy_value int_in_range_or_none sole
authority, never re-copy the type-check/range bodies
(48 faces)."""
import ast
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = [
    ("approval_value.py", "_judged_cap", "1", "MAX_ACTION_CHARS"),
    ("auth_value.py", "_judged_cap", "0", "366 * 86400"),
    ("catalog_value.py", "context_length_or_none", "1", "100_000_000"),
    ("decision_value.py", "_count", "0", "_MAX_ROWS"),
    ("decision_value.py", "_dropped", "0", "_MAX_INTEL_ROWS"),
    ("desktop_value.py", "judged_creation_flag", "0", "_FLAG_MAX"),
    ("desktop_value.py", "judged_port", "1", "65535"),
    ("discovery_value.py", "status_or_none", "100", "599"),
    ("fallback_value.py", "counter_or_none", "0", "MAX_COUNTER"),
    ("feedback_value.py", "history_limit_or_none", "0", "10000"),
    ("integration_value.py", "incident_id_or_none", "1", "10 ** 12"),
    ("job_value.py", "job_count_or_none", "0", "_MAX_COUNT"),
    ("knowledge_value.py", "judged_page", "1", "100000"),
    ("lease_value.py", "expiry_ms_or_none", "0", "2**63 - 1"),
    ("market_value.py", "share_max_total", "1", "2 ** 31"),
    ("mascot_value.py", "_judged_cap", "1", "100000"),
    ("media_value.py", "video_dimension", "1", "16384"),
    ("media_value.py", "video_track_index", "0", "1024"),
    ("observe_value.py", "port_or_none", "1", "65535"),
    ("output_value.py", "_judged_bytes", "0", "2 ** 63 - 1"),
    ("owner_value.py", "owner_count", "0", "10 ** 12"),
    ("planner_value.py", "plan_usage_requests_or_none", "0", "MAX_USAGE_REQUESTS"),
    ("policy_value.py", "port_or_none", "1", "65535"),
    ("policy_value.py", "http_status_or_none", "100", "599"),
    ("policy_value.py", "bounded_positive_int_or_none", "1", "100_000"),
    ("profile_value.py", "_judged_cap", "1", "100_000"),
    ("publish_value.py", "pub_epoch_ms", "1", "4102444800000"),
    ("registry_value.py", "_token_or_none", "0", "1000000000"),
    ("report_value.py", "_eval_count", "0", "_MAX_COUNT"),
    ("result_value.py", "_exact_int", "-_MAX_INT - 1", "_MAX_INT"),
    ("routine_value.py", "failures_or_none", "0", "MAX_FAILURES"),
    ("scenario_value.py", "_count_fact", "0", "_MAX_COUNT"),
    ("scheduler_value.py", "slot_limit_or_none", "1", "MAX_SLOT_LIMIT"),
    ("scheduler_value.py", "judged_slot", "0", "MAX_SLOT"),
    ("score_value.py", "_iteration_or_none", "0", "MAX_REFLECTION_ITERATION"),
    ("session_value.py", "_judged_max_chars", "1", "4096"),
    ("session_value.py", "fence_counter_or_none", "1", "FENCE_MAX"),
    ("signing_value.py", "judged_cert_days", "1", "MAX_CERT_DAYS"),
    ("squad_value.py", "squad_progress_or_none", "0", "100"),
    ("subtitle_value.py", "_ms_or_none", "0", "MAX_MS"),
    ("summary_value.py", "_exact_count", "0", "10 ** 9"),
    ("sync_value.py", "judged_client_id", "1", "2 ** 64 - 1"),
    ("translate_value.py", "translate_speaker_or_none", "0", "MAX_TRANSLATE_SPEAKER"),
    ("usage_value.py", "usage_report_days_or_none", "1", "MAX_USAGE_DAYS"),
    ("usage_value.py", "usage_window_days_or_none", "1", "365"),
    ("vector_value.py", "_binding_dim", "1", "MAX_EMBED_DIM"),
    ("voice_shape_value.py", "speaker_index_or_none", "0", "MAX_SPEAKER_INDEX"),
    ("yaml_value.py", "_judged_max_bytes", "1", "_MAX_CAP"),
]


def test_no_copy_bodies_only_delegation():
    assert len(FACES) == 48
    for fname, func, lo, hi in FACES:
        tree = ast.parse((COMMON / fname).read_text())
        nodes = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name == func]
        assert len(nodes) == 1, (fname, func)
        body = [x for x in nodes[0].body
                if not (isinstance(x, ast.Expr)
                        and isinstance(x.value, ast.Constant))]
        assert [type(x).__name__ for x in body] == ["Return"], \
            (fname, func)
        ret = body[0].value
        assert isinstance(ret, ast.Call), (fname, func)
        assert isinstance(ret.func, ast.Name)
        assert ret.func.id == "int_in_range_or_none", (fname, func)
        assert len(ret.args) == 3 and not ret.keywords, (fname, func)
        for got, want in zip(ret.args[1:], (lo, hi)):
            assert ast.dump(got) == ast.dump(
                ast.parse(want, mode="eval").body), (fname, func)


def test_behavior_preserved():
    from src.common.auth_value import _judged_cap
    from src.common.desktop_value import judged_port
    from src.common.discovery_value import status_or_none
    from src.common.media_value import video_dimension
    from src.common.policy_value import (
        bounded_positive_int_or_none, http_status_or_none,
        port_or_none)
    from src.common.publish_value import pub_epoch_ms
    from src.common.result_value import _exact_int
    from src.common.sync_value import judged_client_id

    assert port_or_none(1) == 1
    assert port_or_none(65535) == 65535
    assert port_or_none(0) is None
    assert port_or_none(65536) is None
    assert port_or_none(True) is None
    assert port_or_none("443") is None
    assert judged_port(443) == 443
    assert judged_port(0) is None
    assert http_status_or_none(100) == 100
    assert http_status_or_none(599) == 599
    assert http_status_or_none(99) is None
    assert status_or_none(200) == 200
    assert status_or_none(600) is None
    assert bounded_positive_int_or_none(100000) == 100000
    assert bounded_positive_int_or_none(0) is None
    assert bounded_positive_int_or_none(1.0) is None
    assert video_dimension(16384) == 16384
    assert video_dimension(16385) is None
    assert _judged_cap(366 * 86400) == 366 * 86400
    assert _judged_cap(366 * 86400 + 1) is None
    assert _judged_cap(-1) is None
    assert pub_epoch_ms(1) == 1
    assert pub_epoch_ms(0) is None
    assert pub_epoch_ms(4102444800000) == 4102444800000
    assert pub_epoch_ms(4102444800001) is None
    assert _exact_int(-1) == -1
    assert judged_client_id(2 ** 64 - 1) == 2 ** 64 - 1
    assert judged_client_id(2 ** 64) is None
    assert judged_client_id(None) is None
