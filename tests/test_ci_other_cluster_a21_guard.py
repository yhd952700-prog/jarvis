"""ci-other-cluster-a21: flag/mapping judgement copies to policy.

true_bool copied 60 faces, stored switch (True/int 1) 14, exact
bool-or-none 10, danger-unless-exact-False 8, mapping-or-empty 5,
exact-dict-or-none 5, exact-str-or-empty 3 beside the policy leaf
authority; any copy drifting ("true" reading on, 1.0 stored switch,
"false" clearing danger) splits judgement per slice.
"""
import ast
import os

COMMON = os.path.join(os.path.dirname(__file__), "..", "src", "common")

FACES = [
    ('admin_value.py', 'permit_flag', 'true_bool'),
    ('alert_value.py', 'alert_flag', 'true_bool'),
    ('audit_value.py', 'flag_true', 'true_bool'),
    ('binding_value.py', 'exact_dict_or_none', 'exact_dict_or_none'),
    ('broker_value.py', 'consume_granted', 'true_bool'),
    ('browser_value.py', 'submit_verdict_or_none', 'exact_bool_or_none'),
    ('browser_value.py', 'consume_verdict', 'true_bool'),
    ('candidate_value.py', 'enabled_flag', 'true_bool'),
    ('candidate_value.py', 'stored_enabled', 'stored_flag_is_on'),
    ('capability_value.py', 'true_flag', 'true_bool'),
    ('catalog_value.py', 'enabled_or_false', 'stored_flag_is_on'),
    ('channel_value.py', 'judged_flag', 'true_bool'),
    ('chat_value.py', 'stored_flag', 'stored_flag_is_on'),
    ('chat_value.py', 'shared_include_unassigned', 'true_bool'),
    ('checkpoint_value.py', 'rooted_flag', 'true_bool'),
    ('compliance_value.py', 'compliance_approved', 'true_bool'),
    ('compliance_value.py', 'compliance_flag', 'true_bool'),
    ('compliance_value.py', 'compliance_danger_flag', 'flag_unless_exact_false'),
    ('compliance_value.py', 'compliance_answer', 'exact_bool_or_none'),
    ('credential_value.py', 'session_flag', 'stored_flag_is_on'),
    ('deadline_value.py', 'deadline_flag', 'true_bool'),
    ('definition_value.py', 'registry_rows', 'mapping_or_empty'),
    ('device_value.py', 'true_flag', 'true_bool'),
    ('economy_value.py', 'blocked_flag', 'flag_unless_exact_false'),
    ('enterprise_value.py', 'ent_allow_private', 'true_bool'),
    ('eval_value.py', 'eval_flag', 'true_bool'),
    ('event_value.py', 'only_true', 'true_bool'),
    ('experiment_value.py', 'true_only', 'true_bool'),
    ('gate_value.py', 'gate_enforce', 'flag_unless_exact_false'),
    ('gateway_value.py', 'scope_or_none', 'exact_dict_or_none'),
    ('github_value.py', 'as_dict', 'mapping_or_empty'),
    ('governance_value.py', 'gov_text_or_empty', 'exact_str_or_empty'),
    ('grant_value.py', 'consent_flag_or_none', 'exact_bool_or_none'),
    ('grant_value.py', 'stored_enabled', 'stored_flag_is_on'),
    ('group_value.py', 'stored_group_flag', 'stored_flag_is_on'),
    ('halt_value.py', 'halted_flag', 'true_bool'),
    ('integration_value.py', 'true_flag', 'true_bool'),
    ('integration_value.py', 'revoked_flag', 'stored_flag_is_on'),
    ('interface_value.py', 'verdict_is_true', 'true_bool'),
    ('job_value.py', 'job_flag', 'stored_flag_is_on'),
    ('kernel_value.py', 'exact_bool_or_none', 'exact_bool_or_none'),
    ('knowledge_value.py', 'judged_db_flag', 'stored_flag_is_on'),
    ('lease_value.py', 'true_flag', 'true_bool'),
    ('lease_value.py', 'stored_switch_on', 'stored_flag_is_on'),
    ('lease_value.py', 'bool_or_none', 'exact_bool_or_none'),
    ('lease_value.py', 'etcd_flag_or_none', 'exact_bool_or_none'),
    ('ledger_value.py', 'ledger_flag_or_none', 'exact_bool_or_none'),
    ('mail_value.py', 'mail_connected_value', 'true_bool'),
    ('mascot_value.py', 'applied_flag', 'stored_flag_is_on'),
    ('mcp_value.py', 'mcp_flag_true', 'true_bool'),
    ('media_value.py', 'video_flag', 'true_bool'),
    ('member_value.py', 'member_root_flag', 'true_bool'),
    ('metrics_value.py', 'flag', 'true_bool'),
    ('migration_value.py', 'backup_flag', 'flag_unless_exact_false'),
    ('migration_value.py', 'superior_flag', 'stored_flag_is_on'),
    ('mock_value.py', 'is_mock_flag', 'true_bool'),
    ('notify_value.py', 'notice_acked', 'true_bool'),
    ('notify_value.py', 'push_enabled_value', 'true_bool'),
    ('ops_value.py', 'judged_flag', 'true_bool'),
    ('owner_value.py', 'owner_flag', 'true_bool'),
    ('permission_value.py', 'flag_is_true', 'stored_flag_is_on'),
    ('plugin_value.py', 'true_flag', 'true_bool'),
    ('poll_value.py', 'poll_enabled', 'true_bool'),
    ('portable_value.py', 'judged_mapping_or_empty', 'mapping_or_empty'),
    ('preview_value.py', 'flag_is_true', 'true_bool'),
    ('prompt_value.py', 'prompt_flag', 'true_bool'),
    ('provider_value.py', 'request_text_or_empty', 'exact_str_or_empty'),
    ('refresh_value.py', 'in_flight', 'true_bool'),
    ('reliability_value.py', 'estop_active', 'true_bool'),
    ('render_value.py', 'render_flag', 'true_bool'),
    ('report_value.py', '_fleet_flag', 'true_bool'),
    ('restart_value.py', 'judged_flag', 'true_bool'),
    ('router_value.py', 'flag_true', 'true_bool'),
    ('sandbox_value.py', 'true_flag', 'true_bool'),
    ('sandbox_value.py', 'readonly_flag', 'flag_unless_exact_false'),
    ('scenario_value.py', 'verdict_or_none', 'exact_dict_or_none'),
    ('scheduler_value.py', 'tick_flag', 'true_bool'),
    ('scheduler_value.py', 'reentrant_flag', 'exact_bool_or_none'),
    ('search_value.py', 'search_flag', 'true_bool'),
    ('search_value.py', 'search_abstain', 'flag_unless_exact_false'),
    ('security_evidence_value.py', 'self_attested_judged', 'flag_unless_exact_false'),
    ('security_evidence_value.py', 'verified_judged', 'true_bool'),
    ('selfmod_value.py', 'true_only', 'true_bool'),
    ('settings_value.py', 'judged_enabled', 'exact_bool_or_none'),
    ('shell_value.py', 'detection_flag', 'true_bool'),
    ('show_value.py', 'mapping_or_empty', 'mapping_or_empty'),
    ('show_value.py', 'show_flag', 'true_bool'),
    ('spawn_value.py', 'judged_spawn_flag', 'true_bool'),
    ('stream_value.py', 'plain_mapping_or_none', 'exact_dict_or_none'),
    ('subtitle_value.py', 'exact_verdict_or_none', 'exact_dict_or_none'),
    ('team_value.py', 'team_flag', 'stored_flag_is_on'),
    ('telemetry_value.py', 'only_real_true', 'true_bool'),
    ('terminal_value.py', 'true_flag', 'true_bool'),
    ('timeout_value.py', 'retry_allowed', 'true_bool'),
    ('tray_value.py', 'paused_or_false', 'true_bool'),
    ('trello_value.py', 'trello_bool_value', 'true_bool'),
    ('trial_value.py', 'decision_or_none', 'exact_bool_or_none'),
    ('trigger_value.py', 'stored_config_or_empty', 'mapping_or_empty'),
    ('upgrade_value.py', 'judged_flag', 'true_bool'),
    ('vault_value.py', 'vault_flag', 'true_bool'),
    ('window_value.py', 'window_text_or_empty', 'exact_str_or_empty'),
    ('window_value.py', 'observation_flag', 'true_bool'),
    ('windows_value.py', 'offscreen_or_true', 'flag_unless_exact_false'),
    ('worker_value.py', 'clean_flag', 'true_bool'),
    ('worldmodel_value.py', 'flag_is_true', 'true_bool'),
]


def test_no_copy_defs_remain():
    assert len(FACES) == 105
    for fn, name, auth in FACES:
        src = open(os.path.join(COMMON, fn)).read()
        tree = ast.parse(src)
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == name]
        assert not defs, (fn, name)
        assert f"{name} = _{auth}" in src, (fn, name, auth)


def test_identity_and_behaviour():
    from src.common import policy_value as policy
    from src.common.admin_value import permit_flag
    from src.common.candidate_value import stored_enabled
    from src.common.compliance_value import compliance_danger_flag
    from src.common.kernel_value import exact_bool_or_none
    from src.common.binding_value import exact_dict_or_none
    from src.common.definition_value import registry_rows
    from src.common.governance_value import gov_text_or_empty
    assert permit_flag is policy.true_bool
    assert stored_enabled is policy.stored_flag_is_on
    assert compliance_danger_flag is policy.flag_unless_exact_false
    assert exact_bool_or_none is policy.exact_bool_or_none
    assert exact_dict_or_none is policy.exact_dict_or_none
    assert registry_rows is policy.mapping_or_empty
    assert gov_text_or_empty is policy.exact_str_or_empty
    assert policy.true_bool(True) is True
    assert policy.true_bool(1) is False
    assert policy.stored_flag_is_on(1) is True
    assert policy.stored_flag_is_on(1.0) is False
    assert policy.stored_flag_is_on("true") is False
    assert policy.flag_unless_exact_false(False) is False
    assert policy.flag_unless_exact_false("false") is True
    assert policy.flag_unless_exact_false(0) is True
    assert policy.exact_bool_or_none(True) is True
    assert policy.exact_bool_or_none(1) is None
    assert policy.exact_dict_or_none({"a": 1}) == {"a": 1}
    assert policy.exact_dict_or_none([]) is None
    assert policy.mapping_or_empty("x") == {}
    assert policy.exact_str_or_empty("x") == "x"
    assert policy.exact_str_or_empty(1) == ""
