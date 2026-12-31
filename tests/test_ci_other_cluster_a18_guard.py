"""ci-other-cluster-a18: exact-scalar/secret/labelled copies are
aliases of their sole authority, never re-copied bodies."""
import ast
import pathlib

COMMON = pathlib.Path(__file__).resolve().parents[1] / "src" / "common"
FACES = {
    "true_bool": [("failover_value.py","flag"),("github_value.py","parsed_flag"),("inbox_value.py","inbox_flag"),("knowledge_value.py","judged_scope_flag"),("mail_value.py","mail_flag_value"),("org_value.py","org_cli_flag"),("provider_value.py","capability_flag"),("sanitize_value.py","only_true"),("startup_value.py","flag_true"),("trace_value.py","judged_bool"),("watch_value.py","judged_flag_true")],
    "exact_bool_or_none": [("backup_value.py","judged_bool"),("distill_value.py","flag_or_none"),("github_value.py","parsed_opt_flag"),("log_value.py","judged_bool_or_none"),("payment_value.py","optional_bool"),("signing_value.py","exact_flag")],
    "strict_int": [("action_value.py","_exact_int"),("audit_value.py","_exact_int"),("encoding_value.py","_exact_int"),("failover_value.py","_exact_int"),("health_value.py","_remind_int"),("reminder_value.py","_exact_int"),("rss_value.py","_exact_int")],
    "is_exact_int": [("contract_value.py","_true_int"),("dependency_value.py","_exact_int"),("evidence_value.py","_exact_int"),("network_value.py","_exact_int"),("semaphore_value.py","_exact_int")],
    "exact_str_or_none": [("binding_value.py","_exact_text"),("dual_engine_value.py","_exact_text"),("inbox_value.py","_exact"),("workflow_value.py","_exact_str")],
    "has_substance": [("approval_value.py","_has_substance"),("budget_value.py","_has_substance"),("plugin_value.py","_has_substance"),("settings_value.py","_has_substance"),("space_value.py","_has_substance"),("delegate_value.py","_visible"),("evidence_value.py","_has_substance"),("member_value.py","_has_substance"),("wall_value.py","_has_substance")],
    "is_variation_selector": [("auth_value.py","_is_variation_selector"),("memory_value.py","_is_variation_selector"),("token_value.py","_is_variation_selector")],
    "is_noncharacter": [("auth_value.py","_is_noncharacter"),("reminder_value.py","_noncharacter"),("token_value.py","_is_noncharacter"),("grant_value.py","_noncharacter"),("mcp_value.py","_noncharacter"),("session_value.py","_noncharacter")],
    "has_surrogate": [("browser_value.py","_has_surrogate"),("compliance_value.py","_surrogate"),("web_value.py","_has_surrogate")],
    "has_control": [("deliverable_value.py","_has_control"),("evidence_value.py","_has_control"),("security_evidence_value.py","_has_control")],
    "clean_text_or_none": [("gitlab_value.py","_clean"),("pagerduty_value.py","_clean"),("trello_value.py","_clean")],
    "mapping_verdict_or_none": [("anomaly_value.py","anomaly_verdict_or_none"),("threshold_value.py","threshold_verdict_or_none"),("ticket_value.py","ticket_verdict_or_none")],
    "secret_shaped": [("agent_value.py","_secret_shaped"),("lifecycle_value.py","_secret"),("routine_value.py","_secret"),("scheduler_value.py","_secret_shaped"),("signal_value.py","_secret")],
    "secret_shaped_text": [("budget_value.py","_secret_shaped"),("catalog_value.py","_secret"),("failover_value.py","_secret_shaped"),("reminder_value.py","_secret"),("upgrade_value.py","_secret_shaped")],
    "_named_entity_shadow": [("agent_value.py","_entity_shadow"),("routine_value.py","_entity_shadow"),("scheduler_value.py","_entity_shadow"),("workflow_value.py","_entity_shadow")],
    "filler_or_noncharacter": [("agent_value.py","_filler"),("budget_value.py","_filler_or_noncharacter"),("routine_value.py","_filler"),("workflow_value.py","_filler"),("engine_value.py","_filler"),("session_value.py","_filler")],
    "_labelled_bad_text": [("channel_value.py","_labelled"),("discord_value.py","_labelled"),("slack_value.py","_labelled")],
}


def test_no_copy_bodies_only_aliases():
    for auth, faces in FACES.items():
        for fname, func in faces:
            tree = ast.parse((COMMON / fname).read_text())
            defs = [n.name for n in tree.body
                    if isinstance(n, ast.FunctionDef)]
            assert func not in defs, (fname, func, "copy body back")
            assigns = [n for n in tree.body if isinstance(n, ast.Assign)
                       and len(n.targets) == 1
                       and isinstance(n.targets[0], ast.Name)
                       and n.targets[0].id == func]
            assert len(assigns) == 1, (fname, func)
            assert isinstance(assigns[0].value, ast.Name)
            assert assigns[0].value.id == auth, (fname, func, auth)


def test_authority_behavior():
    from src.common import policy_value as pv
    assert pv.true_bool(True) and not pv.true_bool(1)
    assert pv.exact_bool_or_none(False) is False
    assert pv.exact_bool_or_none(0) is None
    assert pv.strict_int(3) == 3 and pv.strict_int(True) is None
    assert pv.is_exact_int(3) and not pv.is_exact_int(True)
    assert pv.exact_str_or_none("x") == "x"
    assert pv.exact_str_or_none(1) is None
    assert pv.has_substance("a") and not pv.has_substance("  ")
    assert pv.is_variation_selector("\ufe0f")
    assert pv.is_noncharacter("\ufdd0")
    assert pv.has_surrogate("\ud800") and not pv.has_surrogate("a")
    assert pv.has_control("a\x01") and not pv.has_control("ab")
    assert pv.clean_text_or_none(" hi ", 10) == "hi"
    assert pv.clean_text_or_none("x" * 11, 10) is None
    assert pv.clean_text_or_none(1, 10) is None
    assert pv.mapping_verdict_or_none({"a": 1}) == {"a": 1}
    assert pv.mapping_verdict_or_none(3) is None
