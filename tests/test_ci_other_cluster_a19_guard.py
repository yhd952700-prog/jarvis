"""ci-other-cluster-a19: mapping/envelope/noncharacter/bool/dict-copy/
text/finite/bool-fact copies read from one authority each; the
isinstance mapping/dict/text faces no longer admit evil subclasses."""
import ast
import importlib
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"

ALIASES = {
    "alert_value": [("alert_mapping_or_empty", "policy_value", "mapping_or_empty"),
                    ("alert_metrics_or_empty", "policy_value", "mapping_or_empty")],
    "halt_value": [("registry_dict_or_empty", "policy_value", "mapping_or_empty")],
    "observe_value": [("report_mapping", "policy_value", "mapping_or_empty")],
    "team_value": [("team_dict", "policy_value", "mapping_or_empty")],
    "codec_value": [("codec_envelope_space", "failure_value", "failure_envelope_space"),
                    ("_bool_fact", "policy_value", "bool_fact")],
    "encoding_value": [("encoding_envelope_space", "failure_value", "failure_envelope_space")],
    "parse_value": [("parse_envelope_space", "failure_value", "failure_envelope_space"),
                    ("_bool_fact", "policy_value", "bool_fact")],
    "feed_value": [("feed_envelope_space", "failure_value", "failure_envelope_space")],
    "rss_value": [("rss_envelope_space", "failure_value", "failure_envelope_space")],
    "chat_value": [("_noncharacter", "policy_value", "is_noncharacter")],
    "workflow_value": [("_is_noncharacter", "policy_value", "is_noncharacter")],
    "privacy_value": [("_noncharacter", "policy_value", "is_noncharacter")],
    "scope_value": [("_noncharacter", "policy_value", "is_noncharacter")],
    "capability_value": [("_noncharacter", "policy_value", "is_noncharacter")],
    "scheduler_value": [("_is_noncharacter", "policy_value", "is_noncharacter")],
    "clickup_value": [("clickup_bool_value", "policy_value", "true_bool")],
    "pagerduty_value": [("pagerduty_bool_value", "policy_value", "true_bool")],
    "guard_value": [("guard_bool", "policy_value", "true_bool")],
    "path_value": [("exact_bool", "policy_value", "true_bool")],
    "computer_value": [("clean_mapping", "policy_value", "exact_dict_copy")],
    "sandbox_value": [("dict_or_empty", "policy_value", "exact_dict_copy")],
    "salesforce_value": [("sf_dict_or_empty", "policy_value", "exact_dict_copy")],
    "refresh_value": [("snapshot_dict", "policy_value", "exact_dict_copy")],
    "callback_value": [("dict_or_empty", "policy_value", "exact_dict_copy")],
    "payment_value": [("dict_or_empty", "policy_value", "exact_dict_copy")],
    "confluence_value": [("confluence_dict_value", "crm_value", "dict_copy_value")],
    "zendesk_value": [("zendesk_dict_value", "crm_value", "dict_copy_value")],
    "chunk_value": [("text_or_empty", "policy_value", "exact_str_or_empty")],
    "portable_value": [("text_or_empty", "policy_value", "exact_str_or_empty")],
    "forecast_value": [("_finite", "policy_value", "finite_number")],
    "metrics_value": [("_finite", "policy_value", "finite_number")],
    "job_value": [("_finite", "policy_value", "finite_number")],
    "reload_value": [("_finite", "policy_value", "finite_number")],
}


def test_no_copy_defs_and_identity():
    for mod_name, faces in ALIASES.items():
        tree = ast.parse((COMMON / f"{mod_name}.py").read_text())
        defs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        mod = importlib.import_module(f"src.common.{mod_name}")
        for face, auth_mod, auth in faces:
            assert face not in defs, f"{mod_name}.{face} copy def back"
            authority = getattr(
                importlib.import_module(f"src.common.{auth_mod}"), auth)
            assert getattr(mod, face) is authority, f"{mod_name}.{face}"


def test_behavior_evil_subclasses_fail_closed():
    class EvilDict(dict):
        pass

    class EvilStr(str):
        pass

    from src.common import policy_value as pv
    from src.common.failure_value import failure_envelope_space

    assert pv.mapping_or_empty(EvilDict(a=1)) == {}
    assert pv.mapping_or_empty({"a": 1}) == {"a": 1}
    assert pv.exact_dict_copy(EvilDict(a=1)) == {}
    copied = pv.exact_dict_copy({"a": 1})
    assert copied == {"a": 1}
    assert pv.exact_str_or_empty(EvilStr("x")) == ""
    assert pv.exact_str_or_empty("x") == "x"
    assert pv.bounded_exact_text_or_none(EvilStr("x"), 10) is None
    assert pv.bounded_exact_text_or_none("x" * 11, 10) is None
    assert pv.bounded_exact_text_or_none("ok", 10) == "ok"
    assert pv.bool_fact({"ok": True}, "ok") is True
    assert pv.bool_fact({"ok": 1}, "ok") is None
    assert pv.bool_fact(EvilDict(ok=True), "ok") is None
    assert pv.true_bool(True) is True and pv.true_bool(1) is False
    assert pv.is_noncharacter("\ufffe") is True
    assert pv.is_noncharacter("a") is False
    assert pv.finite_number(-0.0) == 0.0
    assert pv.finite_number(10 ** 400) is None
    assert failure_envelope_space("global_legacy") == "global_legacy"
    assert failure_envelope_space(object()) == "global_legacy"
