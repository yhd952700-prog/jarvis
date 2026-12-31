"""Viewer (read-only account) write-gate sweep.

AST guard: named shared/global write routes must depend on a write gate
(require_write_* / *_write_viewer / write_dependency), never only on the
read/auth dependency. Read/compute POSTs, auth, chat (model:use), own
profile/reminders are deliberately out of this batch.
"""
import ast
import pathlib
import re

SRC = pathlib.Path(__file__).resolve().parents[1] / "src" / "gateway"

# file -> {func: expected dependency name}
TARGETS = {
    "calendar_ledger.py": {"expense_from_image": "require_write_account_principal"},
    "connections.py": {n: "require_write_account_principal" for n in (
        "sync_gmail", "confirm_gmail_draft", "dismiss_gmail_draft",
        "create_google_event", "update_google_event", "delete_google_event",
        "import_google_calendar", "confirm_whatsapp_draft",
        "dismiss_whatsapp_draft")},
    "external_plugins.py": {n: "require_write_account_principal" for n in (
        "install_external_plugin", "register_external_plugin",
        "uninstall_external_plugin")},
    "meetings.py": {"wrap_up_meeting": "require_write_account_principal"},
    "model_hub_api.py": {n: "require_write_account_principal" for n in (
        "register_local_weight", "download_local_weight",
        "cleanup_local_weights", "register_local_weights_provider",
        "delete_local_weight")},
    "org_export.py": {n: "require_write_account_principal" for n in (
        "create_export_grant", "revoke_export_grant")},
    "spaces.py": {"create_space": "require_write_account_principal"},
    "sync.py": {"run": "require_write_account_principal"},
    "tus_uploads.py": {n: "require_write_account_principal" for n in (
        "tus_create", "tus_patch", "tus_delete")},
    "workbench.py": {n: "require_write_account_principal" for n in (
        "delete_bot", "archive_bot", "restore_bot", "upload_bot_avatar",
        "delete_bot_avatar", "write_bot_memory", "delete_bot_memory",
        "update_group", "delete_group", "update_group_chat",
        "remove_group_chat_member", "archive_group_chat",
        "restore_group_chat", "leave_group_chat", "rejoin_group_chat",
        "dissolve_group_chat")},
    "networks.py": {"set_research_setting": "require_write_principal"},
    "team.py": {n: "require_write_principal" for n in (
        "update_member", "advance")},
    "ai_management.py": {n: "_goal_write_viewer" for n in (
        "create_goal", "replan_goal", "stop_goal", "assign_goal",
        "retry_goal_task", "cancel_team_task", "delegate_team_task",
        "stop_all_team_tasks", "recover_team_tasks", "approve_team_task",
        "reject_team_task", "set_team_member_model", "hire_employee",
        "hire_employees_batch", "adopt_employee", "update_employee",
        "remove_employee", "pause_employee", "resume_employee")},
    "knowledge_enterprise.py": {n: "require_write_viewer" for n in (
        "add_category", "edit_category", "remove_category",
        "upload_document", "ingest_text", "patch_document",
        "remove_document", "add_memory", "patch_memory", "remove_memory")},
    "org.py": {n: "_org_write_viewer" for n in (
        "create_node", "patch_node", "move_node", "delete_node",
        "set_lead", "clear_lead", "add_member", "patch_assignment",
        "remove_assignment", "rollback_version")},
    "projects.py": {n: "_projects_write_viewer" for n in (
        "create_project", "archive_project", "restore_project",
        "delete_project")},
    "employees_ext.py": {n: "write_dependency" for n in (
        "copy_employee", "import_employee", "write_budget", "clear_budget",
        "release_budget", "write_bot_model", "promote_probation",
        "demote_probation", "add_correction_rule_for_bot",
        "revoke_correction_rule_for_bot", "revoke_correction_rule_global")},
    "tasks_api.py": {n: "write_dependency" for n in (
        "material_supplied_task", "batch_tasks")},
    "approvals.py": {n: "write_dependency" for n in (
        "create_action_card", "approve", "reject", "delete_approval",
        "invalidate_approval")},
    "approvals_center.py": {n: "write_dependency" for n in (
        "apply_rules", "allow_once", "allow_always", "deny")},
    "gate_approvals.py": {n: "write_dependency" for n in (
        "approve_gate_approval", "reject_gate_approval")},
    "workflow.py": {n: "write_dependency" for n in (
        "create_definition", "import_definition")},
    "mcp.py": {n: "write_dependency" for n in (
        "mcp_server_enable", "mcp_server_disable")},
    "routines.py": {"create_routine": "write_dependency"},
    "scheduler_status.py": {n: "write_dependency" for n in (
        "cancel_scheduler_job", "redrive_dead_letter")},
    "inbox_triage.py": {n: "write_dependency" for n in (
        "run_triage", "patch_triage", "archive_triage", "request_send")},
    "org_templates.py": {n: "_org_write_viewer" for n in (
        "patch_template", "delete_template", "import_template",
        "apply_template", "hide_template", "unhide_template")},
    # batch 2 registered candidates (2026-12-26): destructive global
    # restore, shared skill rating, skill script execution, sidecar
    # restart. Own-account a2a settings/notices, read-only skill test,
    # log_settings (root-only mount) and owner_data recovery (loopback
    # proof) are deliberately not viewer-write gaps; see mount guard.
    "a2a.py": {n: "_write_principal" for n in (
        "post_restore_by_id", "post_restore_latest")},
    "skills.py": {n: "require_write_principal" for n in (
        "rate_skill", "run_skill")},
    "system_health.py": {"sidecar_restart": "require_write_principal"},
}


def _deps_by_func(path):
    tree = ast.parse(path.read_text())
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            deps = re.findall(r"Depends\(([\w\.]+)", ast.unparse(node.args))
            if deps:
                out.setdefault(node.name, []).extend(deps)
    return out


def test_named_write_routes_use_write_gate():
    missing = []
    for fname, funcs in TARGETS.items():
        deps = _deps_by_func(SRC / fname)
        for func, expected in funcs.items():
            if not any(d == expected or d.endswith("." + expected) for d in deps.get(func, [])):
                missing.append(f"{fname}:{func} deps={deps.get(func)} want {expected}")
    assert not missing, "\n".join(missing)


def test_main_wires_write_dependency():
    main = (SRC / "main.py").read_text()
    assert "_goal_write_viewer" in main
    # every build_router call site that can take a write dependency in
    # production must pass the write variant, not only the read viewer
    assert main.count("write_dependency=") >= 8, main.count("write_dependency=")
    ai = (SRC / "ai_management.py").read_text()
    assert ai.count("write_dependency=") >= 2


def test_goal_write_viewer_refuses_viewer(monkeypatch):
    from fastapi import HTTPException

    from src.gateway import ai_management, policy

    monkeypatch.setattr(policy, "require_bearer_payload",
                        lambda *a, **k: {"sub": "viewer1"})
    monkeypatch.setattr(ai_management, "viewer_from_payload",
                        lambda payload: "viewer-obj")

    def refuse(payload=None):
        raise HTTPException(status_code=403,
                            detail={"code": "WRITE_ROLE_REQUIRED"})

    monkeypatch.setattr(policy, "require_write_principal", refuse)
    try:
        ai_management._goal_write_viewer("t", "")
    except HTTPException as exc:
        assert exc.status_code == 403
    else:  # pragma: no cover
        raise AssertionError("viewer passed write gate")

    monkeypatch.setattr(policy, "require_write_principal",
                        lambda payload=None: "viewer1")
    assert ai_management._goal_write_viewer("t", "") == "viewer-obj"


def test_batch2_already_gated_candidates_stay_gated():
    main = (SRC / "main.py").read_text()
    # log_settings writes are root-only at mount (viewer refused);
    # GET stays readable for members.
    assert "log_settings_router, dependencies=[Depends(_require_settings_owner)]" in main
    owner = (SRC / "owner_data.py").read_text()
    # recovery/import are local-proof surfaces, not token writes:
    # loopback/local-or-token gates must remain in the handlers.
    assert "_require_local_or_token(request)" in owner
    assert "_require_local_for_initialization(request)" in owner


def test_principal_may_write_gate_semantics(monkeypatch):
    """写门判定口径（CI 51980080355 修绿钉住，防夹具角色漂移再犯）：

    root/管理员与 operator 成员本人写放行；显式 viewer（只读预设）
    与无角色成员（0 scope）拒；账号树已存在时树外主体拒；无账号树
    的单机/老部署本人即独立根放行。成员夹具须显式 operator，
    不能靠无角色默认（kernel fail-closed，默认不授 scope）。
    """
    from types import SimpleNamespace

    import src.kernels.identity as identity_module
    from src.gateway.policy import principal_may_write
    from src.kernels.identity._accounts import ROLE_PRESETS

    def node(is_root, scopes):
        return SimpleNamespace(
            is_root=is_root, held_scopes=lambda: frozenset(scopes))

    nodes = {
        "boss": node(True, ()),
        "alice": node(False, ROLE_PRESETS["operator"]),
        "manager": node(False, ROLE_PRESETS["manager"]),
        "viewer1": node(False, ROLE_PRESETS["viewer"]),
        "norole": node(False, ()),
    }
    manager = SimpleNamespace(
        get_account=lambda name: nodes.get(name),
        account_nodes=lambda: dict(nodes),
    )
    monkeypatch.setattr(identity_module, "get_identity_manager",
                        lambda: manager)
    assert principal_may_write("boss") is True
    assert principal_may_write("alice") is True
    assert principal_may_write("manager") is True
    assert principal_may_write("viewer1") is False
    assert principal_may_write("norole") is False
    assert principal_may_write("ghost") is False

    standalone = SimpleNamespace(
        get_account=lambda name: None, account_nodes=lambda: {})
    monkeypatch.setattr(identity_module, "get_identity_manager",
                        lambda: standalone)
    assert principal_may_write("solo") is True
