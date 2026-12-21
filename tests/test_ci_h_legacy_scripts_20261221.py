"""H片A legacy12 脚本面对齐回归（CI 50874825980/50874806108/50874819749）。

三脚本未跟单人契约：first-run 登录 404、multiuser 注册 405/登录 404
连锁、deployed console 判定未跟 ui2 + artifact 未落盘 + audit 会话
关联 0。钉住重定向后的契约面，防止旧账号树驱动复活。
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_first_run_uses_local_session_not_deleted_login():
    s = _read("scripts/verify_first_run_e2e.py")
    assert '"/v1/auth/local-session"' in s
    assert '"Origin": base' in s
    assert "register_admin" not in s
    # 登录路由只许出现在「删除面保持 404」负测里，不作会话路径。
    assert s.count('"/v1/auth/login"') == 1
    assert "无密码登录面" in s


def test_multiuser_redirected_to_single_user_space_acceptance():
    entry = _read("scripts/acceptance/run_multiuser_acceptance.py")
    assert "single_user_space_e2e" in entry
    assert "account_tree_e2e" not in entry
    e2e = _read("scripts/acceptance/single_user_space_e2e.py")
    # Space 隔离负测保留：互不可见 + 伪造 404 + 无令牌 401 + 假成员拒。
    for marker in ("乙 Space 看不见甲的记录", "伪造 Space 读记录中性 404",
                   "无令牌读 Space 记录被拒", "加不存在的成员被拒",
                   '"/v1/auth/local-session"'):
        assert marker in e2e, marker
    # 不再驱动已删账号树造数（注册/激活只许负测出现）。
    assert "/v1/accounts/activate" not in e2e
    export = _read("scripts/acceptance/readable_export_e2e.py")
    assert '"/v1/owner/export/all"' in export
    assert "member1" not in export


def test_closure_audit_filter_reads_outcome_and_action(monkeypatch):
    mod = _load("closure_h", "scripts/verify_deployed_product_closure.py")
    events = [
        {"event_type": "access_allowed", "outcome": "local_session_issued",
         "principal_id": "owner", "correlation_id": "c1",
         "details": {"action": "local_session"}},
    ]
    monkeypatch.setattr(
        mod, "http_json",
        lambda method, path, token=None, **kw: (200, {"events": events}))
    rep = mod.Report()
    assert mod.assert_audit_tied_to_session(rep, "tok") is True
    assert not rep.failed


def test_local_session_audit_is_allowed_not_login_denied(monkeypatch):
    """产品侧根因：local_session_issued 曾记 access_denied/action=login。"""
    import src.gateway.auth as auth
    import src.kernels.audit as audit_pkg

    seen = {}

    def fake_log_event(*, event_type, principal_id, scope, outcome, details):
        seen.update(event_type=event_type, outcome=outcome, details=details)

    monkeypatch.setattr(audit_pkg, "log_event", fake_log_event)
    assert auth._audit("local_session_issued", "owner", {"client": "web"}) is True
    assert seen["event_type"] == audit_pkg.AuditEventType.ACCESS_ALLOWED
    assert seen["details"]["action"] == "local_session"
    # 登录失败仍是 denied/login，不放松。
    assert auth._audit("login_denied", "owner", {"reason": "bad"}) is True
    assert seen["event_type"] == audit_pkg.AuditEventType.ACCESS_DENIED
    assert seen["details"]["action"] == "login"
