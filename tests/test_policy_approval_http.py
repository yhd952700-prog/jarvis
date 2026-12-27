"""Policy C-4 at the HTTP boundary — the approval channel's real contract.

The grant *semantics* are already pinned in process: 22 cases in
``tests/kernels/test_sovereignty_grants.py`` and the in-process harness
``scripts/verify_c4_approval_channel.py``. Neither ever comes through the
gateway. These tests do, because the console's 「审批中心」 panel is wired to
exactly these three endpoints — and a panel may only claim what is true over
HTTP.

Pinned here:

* **The principal is token-only.** A body that names an approver is not
  believed; the token's ``sub`` is. This is the whole reason the panel needs a
  token input rather than a principal field.
* **The posture snapshot is authenticated.** ``GET /v1/policy/enforcement``
  enumerates the *armed* surface, which is a map of what is **not** gated. It
  must not be readable anonymously.
* **The surface is exactly five endpoints, and none of them executes.** No
  "execute a kernel action over HTTP" route may appear without this list
  changing — design decision §10.8.3-1 deliberately refuses remote
  kernel-action execution. The fifth entry (``GET
  /v1/policy/approvals/pending``, added 2026-11-06) is a read-only queue of
  actions already blocked by policy: admin-gated, no execution, no state
  change. Registering it is the decision §10.8.3-1 requires; it does not
  reverse that decision.
* **The loop is honest.** Issuing a grant does **not** make an HTTP retry
  succeed; execution stays in-process inside ``grant_window``. Measured
  2026-09-12: ``no-grant=defer`` -> ``after-grant=defer`` ->
  ``inside-window=allow``. That is why the 409 body must name the real
  mechanism instead of promising a retry that cannot work.
"""

from __future__ import annotations


import os
import pathlib
import re
import sys

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.kernels import _enforcement as enf
from src.kernels import _sovereignty as sov
from src.kernels._crosscutting import PolicyDeferredError, kernel_action
from src.kernels.identity import IdentityManager, IdentityScope, IdentityStatus
from src.security.jwt_handler import create_access_token

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

GATED_ACTION = "capability.retire"          # CRITICAL
LOW_ACTION = "event.publish"                # LOW -- never enforcement-gated


# Mandatory target for /v1/policy/approvals (governance ruling
# 2026-10-05). A single concrete target is enough here; target-binding
# semantics are covered in tests/kernels/test_sovereignty_target_binding.py.
_T = "kernel-target:demo"


@pytest.fixture(autouse=True)
def clean_switch(monkeypatch):
    """Start unarmed, with no leftover grants, and with the switch restored."""
    monkeypatch.delenv(enf.ENV_VAR, raising=False)
    enf.reload()
    sov.clear_grants()
    yield
    enf.reload()
    sov.clear_grants()


@pytest.fixture
def human(monkeypatch):
    """Isolated IdentityManager holding one ACTIVE human identity."""
    mgr = IdentityManager()
    person = mgr.create_identity(
        "human-r76-approver", scope=IdentityScope.L0, metadata={"kind": "human"}
    )
    assert person.status == IdentityStatus.ACTIVE
    monkeypatch.setattr("src.kernels.identity.get_identity_manager", lambda: mgr)
    return person


@pytest.fixture
def service(monkeypatch):
    """Isolated IdentityManager holding one ACTIVE *service* identity."""
    mgr = IdentityManager()
    account = mgr.create_identity(
        "svc-r76-robot", scope=IdentityScope.L1, metadata={"kind": "service"}
    )
    monkeypatch.setattr("src.kernels.identity.get_identity_manager", lambda: mgr)
    return account


@pytest.fixture
def app():
    """A real gateway app. Tests that add probe routes must use *this* one."""
    return get_app()


@pytest.fixture
def client(app):
    # raise_server_exceptions=False so an *unhandled* error surfaces as a 500
    # response we can assert against, rather than escaping as an exception.
    return TestClient(app, raise_server_exceptions=False)


def _token(subject: str, ttl: int = 600) -> str:
    """Mint a real ACCESS token for ``subject`` using the gateway's own handler.

    Write endpoints (grant/revoke) now require an administrative claim
    (``require_human_principal``, 2026-11-04). These tests exercise the grant
    lifecycle over HTTP, so the token carries ``admin``. The service-account
    case is still rejected by the handler on identity kind -- the claim does
    not let a service account hold sovereignty.
    """
    # ``require_human_principal``（src/gateway/policy.py:133-143）现在从**令牌
    # 声明**判定主体类型：metadata.kind 不是 "human" 直接 403。这不是新加的
    # 授权，而是把「令牌是唯一主体来源」写进契约；服务账号必须显式是 service，
    # 人类必须显式是 human。测试令牌因此必须带上同样的声明，否则测的是
    # 「没声明 kind 的令牌被拒」，而不是下面要断言的 grant 生命周期。
    metadata = (
        {"kind": "service"} if subject.startswith("svc-")
        else {"kind": "human", "scope": "L0"}
    )
    token, _payload = create_access_token(
        subject, roles=["admin"], ttl=ttl, metadata=metadata
    )
    return token


def _auth(subject: str) -> dict:
    return {"Authorization": f"Bearer {_token(subject)}"}


def _http_surface(app) -> list:
    """Every ``(path, methods)`` the app actually serves.

    FastAPI 0.141 no longer flattens ``include_router`` into ``app.routes``:
    an included router is stored as a ``_IncludedRouter`` wrapper carrying no
    ``path``, and the real routes hang off its ``original_router``. An audit
    that walks ``app.routes`` naively therefore sees only the four built-in
    docs routes and reports "nothing suspicious" -- a false negative, not a
    pass. Measured 2026-09-12 on fastapi 0.141.1 / starlette 1.6.0.
    """
    found: list = []
    stack = list(app.routes)
    seen: set = set()
    while stack:
        route = stack.pop()
        if id(route) in seen:
            continue
        seen.add(id(route))

        children = getattr(route, "routes", None)
        if children is None:
            original = getattr(route, "original_router", None)
            children = getattr(original, "routes", None)
        if children:
            stack.extend(children)
            continue

        path = getattr(route, "path", None)
        if path:
            found.append((path, frozenset(getattr(route, "methods", None) or ())))
    return found


class TestPrincipalIsTokenOnly:
    """The approver can only ever be whoever the token says it is."""

    def test_missing_token_is_401(self, client):
        resp = client.post("/v1/policy/approvals", json={"target": _T, "actions": [GATED_ACTION]})
        assert resp.status_code == 401, resp.text

    def test_non_bearer_scheme_is_401(self, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers={"Authorization": "Basic YWRtaW46YWRtaW4="},
        )
        assert resp.status_code == 401, resp.text

    def test_garbage_token_is_401(self, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers={"Authorization": "Bearer not.a.jwt"},
        )
        assert resp.status_code == 401, resp.text

    def test_empty_bearer_token_is_401(self, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers={"Authorization": "Bearer "},
        )
        assert resp.status_code == 401, resp.text

    def test_body_cannot_name_the_approver(self, human, client):
        # The single most important property of this channel: a caller must not
        # be able to approve *as somebody else*. The request model has no such
        # field, and an extra key is ignored by pydantic rather than honoured.
        resp = client.post(
            "/v1/policy/approvals",
            json={
                "target": _T, "actions": [GATED_ACTION],
                "principal": "somebody-else-entirely",
                "issued_by": "somebody-else-entirely",
            },
            headers=_auth(human.id),
        )
        assert resp.status_code == 200, resp.text
        grant = resp.json()["grant"]
        assert grant["principal"] == human.id
        assert grant["issued_by"] == human.id
        assert "somebody-else-entirely" not in str(grant)

    def test_request_model_has_no_approver_field(self):
        # Guards the test above from rotting: if someone adds ``principal`` to
        # the model, the body would start winning and this fails loudly.
        from src.gateway.policy import PolicyApprovalRequest

        fields = set(PolicyApprovalRequest.model_fields)
        # Exact set (still fails loudly on any unexpected field). ``target`` and
        # ``confirm_wildcard`` are the governance-required authorisation scope
        # (2026-10-05): the grant names the resource it covers, and an all-target
        # grant needs explicit secondary confirmation.
        assert fields == {
            "actions",
            "target",
            "confirm_wildcard",
            "reason",
            "ttl_seconds",
            # 审批中心卡片 id（2026-11-11）：只用于「同一张卡片重复点击复用
            # 同一条凭据」，不让一次批准叠加出第二份授权。它不是主体字段，
            # 换成别的 pending_id 也不会改变 principal（主体仍只取令牌）。
            "pending_id",
        }, fields
        assert "principal" not in fields and "approver" not in fields, fields

    def test_token_for_an_unknown_principal_is_400(self, human, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers=_auth("no-such-identity"),
        )
        assert resp.status_code == 400, resp.text
        detail = resp.json()["detail"]
        assert "还没有登记" in detail
        assert "unknown principal" not in detail.lower()

    def test_service_identity_may_not_hold_sovereignty(self, service, client):
        # OD-010: a service account must never be able to approve its own
        # HIGH/CRITICAL action -- that would make the gate self-releasing.
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers=_auth(service.id),
        )
        assert resp.status_code == 400, resp.text
        detail = resp.json()["detail"]
        assert "机器账号" in detail
        assert "sovereignty" not in detail.lower()

    def test_reads_are_authenticated_too(self, client):
        for path in ("/v1/policy/approvals", "/v1/policy/enforcement"):
            assert client.get(path).status_code == 401, path


class TestPostureSnapshotIsAuthenticated:
    """The enforcement snapshot is a map of what is *not* gated."""

    def test_enforcement_reports_the_real_arming(self, human, client, monkeypatch):
        # Use monkeypatch (auto-restored) instead of a bare os.environ write:
        # a direct assignment leaks into later modules and makes
        # test_default_is_off order-dependent (a broken default could then pass
        # after an armed test). The channel is correct; only the test hygiene was.
        monkeypatch.setenv(enf.ENV_VAR, "CRITICAL")
        enf.reload()
        body = client.get("/v1/policy/enforcement", headers=_auth(human.id)).json()
        assert body["enabled"] is True
        assert body["spec"] == "CRITICAL"
        assert GATED_ACTION in body["enforced_actions"]
        assert body["config_error"] is None

    def test_unarmed_reports_record_only(self, human, client):
        body = client.get("/v1/policy/enforcement", headers=_auth(human.id)).json()
        assert body["enabled"] is False
        assert body["enforced_actions"] == []


class TestGrantLifecycleOverHttp:
    def test_issue_then_list_then_fetch(self, human, client):
        created = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION], "reason": "quarterly cleanup"},
            headers=_auth(human.id),
        )
        assert created.status_code == 200, created.text
        assert created.json()["approved"] is True
        grant_id = created.json()["grant"]["grant_id"]

        listed = client.get("/v1/policy/approvals", headers=_auth(human.id)).json()
        assert listed["count"] == 1
        assert listed["grants"][0]["grant_id"] == grant_id
        # The list response also carries the posture, so the panel needs one
        # round trip rather than two.
        assert "enforcement" in listed
        assert listed["enforcement"]["env_var"] == enf.ENV_VAR

        fetched = client.get(
            f"/v1/policy/approvals/{grant_id}", headers=_auth(human.id)
        ).json()
        assert fetched["grant_id"] == grant_id
        assert fetched["actions"] == [GATED_ACTION]
        assert fetched["is_active"] is True
        assert fetched["remaining_seconds"] > 0

    def test_ttl_ceiling_is_enforced_over_http(self, human, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION], "ttl_seconds": sov.MAX_GRANT_TTL_SECONDS + 1},
            headers=_auth(human.id),
        )
        assert resp.status_code == 422, resp.text

    def test_a_low_action_cannot_be_granted(self, human, client):
        # A grant for a never-escalated action would look like authority while
        # doing nothing -- refuse it rather than record a no-op.
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [LOW_ACTION]},
            headers=_auth(human.id),
        )
        assert resp.status_code == 400, resp.text
        assert "不需要审批" in resp.json()["detail"]

    def test_an_unknown_action_cannot_be_granted(self, human, client):
        resp = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": ["totally.made.up"]},
            headers=_auth(human.id),
        )
        assert resp.status_code == 400, resp.text
        assert "动作不存在" in resp.json()["detail"]

    def test_empty_action_list_is_rejected(self, human, client):
        resp = client.post(
            "/v1/policy/approvals", json={"target": _T, "actions": []}, headers=_auth(human.id)
        )
        assert resp.status_code == 422, resp.text

    def test_revoke_then_hidden_from_the_default_listing(self, human, client):
        grant_id = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers=_auth(human.id),
        ).json()["grant"]["grant_id"]

        revoked = client.delete(
            f"/v1/policy/approvals/{grant_id}?reason=changed+my+mind",
            headers=_auth(human.id),
        )
        assert revoked.status_code == 200, revoked.text
        assert revoked.json()["revoked"] is True
        assert revoked.json()["grant"]["revoked_at"] is not None

        assert client.get("/v1/policy/approvals", headers=_auth(human.id)).json()["count"] == 0
        with_revoked = client.get(
            "/v1/policy/approvals?include_revoked=true", headers=_auth(human.id)
        ).json()
        assert with_revoked["count"] == 1
        # Still fetchable by id -- a revoked grant is history, not a 404.
        assert (
            client.get(f"/v1/policy/approvals/{grant_id}", headers=_auth(human.id))
            .json()["revoked_at"]
            is not None
        )

    def test_revoke_is_idempotent(self, human, client):
        grant_id = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers=_auth(human.id),
        ).json()["grant"]["grant_id"]
        first = client.delete(
            f"/v1/policy/approvals/{grant_id}", headers=_auth(human.id)
        ).json()["grant"]["revoked_at"]
        second = client.delete(
            f"/v1/policy/approvals/{grant_id}", headers=_auth(human.id)
        ).json()["grant"]["revoked_at"]
        assert first == second, "re-revoking must not move the revocation time"

    def test_unknown_grant_is_404(self, human, client):
        assert (
            client.get("/v1/policy/approvals/nope", headers=_auth(human.id)).status_code
            == 404
        )
        assert (
            client.delete("/v1/policy/approvals/nope", headers=_auth(human.id)).status_code
            == 404
        )


class TestTheLoopIsHonestOverHttp:
    """A grant is an audited authorization record, not a key to the gate."""

    def test_grant_does_not_open_the_gate_for_an_http_retry(
        self, human, client, app, monkeypatch
    ):
        # Measured 2026-09-12. Kept as a test because the moment this becomes
        # *false* the console may start promising that a retry works -- and it
        # is design decision §10.8.3-1 that it must not.
        monkeypatch.setenv(enf.ENV_VAR, "CRITICAL")
        enf.reload()

        @kernel_action(GATED_ACTION)  # NOTE: enforce NOT set -- the switch decides
        def retire():
            return {"retired": True}

        @app.post("/_test/r76/retire")
        async def _retire():
            return retire()

        first = client.post("/_test/r76/retire")
        assert first.status_code == 409, first.text
        assert first.json()["error"] == "policy_approval_required"
        assert first.json()["verdict"] == "defer"

        issued = client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION], "reason": "r76 loop probe"},
            headers=_auth(human.id),
        )
        assert issued.status_code == 200

        second = client.post("/_test/r76/retire")
        assert second.status_code == 409, (
            "the gate opened on an HTTP retry -- if this is now intended, the "
            "409 body and the console copy must change with it\n" + second.text
        )

    def test_the_409_detail_names_the_real_mechanism(self, client, app, monkeypatch):
        # The old copy said "issue a grant ... then retry inside its window",
        # which no HTTP client can do. The replacement must name the actual
        # remedy, and must not survive as a promise.
        monkeypatch.setenv(enf.ENV_VAR, "CRITICAL")
        enf.reload()

        @app.get("/_test/r76/hint")
        async def _hint():
            raise PolicyDeferredError(GATED_ACTION, "default_deny")

        detail = client.get("/_test/r76/hint").json()["detail"]
        assert "审批中心" in detail, "must still point at the entry point"
        assert "不会直接放行" in detail, (
            "must say that recording the authorisation does not unblock a retry"
        )
        # 内部编号与实现机制名不上屏。
        assert "OD-010" not in detail
        assert "grant_window" not in detail
        assert "/v1/policy" not in detail

    def test_issuing_a_grant_arms_nothing(self, human, client):
        # A grant must not widen the gate: the posture snapshot is unchanged
        # and stays unchanged after a grant is issued.
        before = client.get("/v1/policy/enforcement", headers=_auth(human.id)).json()
        client.post(
            "/v1/policy/approvals",
            json={"target": _T, "actions": [GATED_ACTION]},
            headers=_auth(human.id),
        )
        after = client.get("/v1/policy/enforcement", headers=_auth(human.id)).json()
        assert before["enforced_actions"] == after["enforced_actions"]
        assert before["enabled"] == after["enabled"]


class TestThePolicySurfaceIsFixedAndHasNoExecutionRoute:
    """Design decision §10.8.3-1: no remote kernel-action execution, ever."""

    def test_no_extra_policy_route_appeared(self, app):
        surface = sorted(
            {
                (method, path)
                for path, methods in _http_surface(app)
                if path.startswith("/v1/policy")
                for method in methods
            }
        )
        assert surface == [
            ("DELETE", "/v1/policy/approvals/{grant_id}"),
            ("GET", "/v1/policy/approvals"),
            # 只读待办队列（2026-11-06 新增，审批中心显示"还在等我批什么"）：
            # 需要 admin 主体、不执行任何内核动作、不改状态，故不构成
            # §10.8.3-1 意义上的"远程执行路由"。把它登记在这里本身就是该
            # 设计条款要求的决定，而不是绕过它。
            ("GET", "/v1/policy/approvals/pending"),
            ("GET", "/v1/policy/approvals/{grant_id}"),
            # 0.3.0 新增，Boss 已批准：读当前运行模式（standard / full）与
            # 「启动值 / 重启后生效值」两个字段，供设置页显示。只读快照，
            # 不收任何动作参数、不执行内核动作，不构成 §10.8.3-1 的执行路由。
            ("GET", "/v1/policy/authority-mode"),
            ("GET", "/v1/policy/enforcement"),
            # 0.3.0 新增，Boss 已批准：读危险命令「一次确认」开关状态。只读，
            # 不执行命令、不改变权限，不构成 §10.8.3-1 的执行路由。
            ("GET", "/v1/policy/host-command-confirmation"),
            ("POST", "/v1/policy/approvals"),
            # 拒绝待处理动作（2026-11-11）：审批不能只有「同意」。它只写一条
            # 拒绝审计并让卡片退出等待队列，不签发凭据、不执行、不重放任何
            # 内核动作，因此同样不构成 §10.8.3-1 的"远程执行路由"。
            ("POST", "/v1/policy/approvals/reject"),
            # 0.3.0 新增，Boss 已批准：写入运行模式（管理员）。收紧立即生效、
            # 放宽需重启；只改一份模式配置并记审计，不接收、不执行任何内核
            # 动作名，因此不是 §10.8.3-1 意义上的执行路由。
            ("PUT", "/v1/policy/authority-mode"),
            # 0.3.0 新增，Boss 已批准：开关危险命令的一次确认（管理员）。
            # 只管「执行前要不要问」，不代替人执行命令，也不是执行路由。
            ("PUT", "/v1/policy/host-command-confirmation"),
        ], (
            "the policy surface changed. If this is a new *execution* route, it "
            "is a reversal of §10.8.3-1 and needs its own decision, not a test edit"
        )

    def test_no_route_takes_a_kernel_action_name_to_run(self, app):
        # Weaker but broader than the list above: nothing under /v1/ should be
        # shaped like "give me an action name and I'll call it".
        suspicious = [path for path, _ in _http_surface(app) if path.startswith("/v1/") and "execute" in path]
        # 0.4.6 新增两条**审批作用域**执行端点：路径里的 execute 只作用于一个
        # 已批准的 approval_id，不接收内核动作名，不是 §10.8.3-1 禁止的泛化
        # 执行面。除此之外的 execute 路由仍一律不许出现。
        approval_scoped = {
            "/v1/automation/shell/{approval_id}/execute",
            "/v1/files/deletions/{approval_id}/execute",
            # E24 登记：外部插件执行端点只作用于已注册且经机主批准
            # (approved) 的 plugin_id，工具名须在 manifest 声明内，
            # 入口哈希校验 + 沙箱运行 + admin 主体；不接收内核动作名，
            # 不是 §10.8.3-1 禁止的泛化执行面。登记本身即该条款要求的决定。
            "/v1/external-plugins/{plugin_id}/execute",
            # B15 登记：Activepieces piece-http 执行只作用于已授权
            # account_id + SpaceContext + 三级授权/审批，loopback-only；
            # 不接收内核动作名，不是泛化执行面。
            "/v1/connect-apps/activepieces/execute",
            # 技术组 API 调试只作用于 Space 写角色 + allowlist，
            # 本面永不传 approved=True，外发目标被审批门拒绝；
            # 不接收内核动作名，不是泛化执行面。
            "/v1/tech-ops/api-debug/execute",
        }
        assert set(suspicious) <= approval_scoped, suspicious

    def test_the_surface_walk_can_see_the_whole_app(self, app):
        # Guards the two tests above against a false negative. FastAPI 0.141
        # stopped flattening ``include_router`` into ``app.routes``: each
        # included router is a ``_IncludedRouter`` wrapper with no ``path``, so
        # a naive ``for r in app.routes`` audit sees almost nothing and passes
        # vacuously. Measured 2026-09-12 on fastapi 0.141.1 / starlette 1.6.0.
        surface = _http_surface(app)
        assert len(surface) > 20, (
            "the walk is collapsing -- an empty surface would make the two "
            "tests above trivially green"
        )
        assert any(p.startswith("/v1/chat") for p, _ in surface)
        assert any(p.startswith("/v1/policy") for p, _ in surface)


class TestTheConsoleContractStaysInStep:
    """The console is a consumer of these endpoints; its assumptions are pinned too."""

    def test_builtin_machine_principals_match_the_identity_kernel(self):
        # 重推导（FULLMARKS Step2-Early E1 §12-2 清单 2-6，主线裁定 2026-12-09）：
        # os 世代的 lib/policyClient.ts 已随 consoleos 线删除，console-src
        # 里没有内置机器主体清单可供比对——本测试改为钉死"控制台不声明清单"
        # 这一事实：console-src 全树不得出现 BUILTIN_MACHINE_PRINCIPALS /
        # INTERNAL_SERVICE_PRINCIPAL 字面量；若将来有人重新硬编码一份清单，
        # 本测试变红，逼他按内核常量对齐。内核侧常量仍在，作为对照锚点。
        from src.kernels.identity import INTERNAL_SERVICE_PRINCIPAL

        assert INTERNAL_SERVICE_PRINCIPAL == "jarvis-internal-service"
        # patch3 分片1：ui2 作者源 + frontend islands 必查（主面不声明
        # 清单），旧 console-src 在位才查（present-only）。
        surfaces = [
            REPO_ROOT / "ui2-clean" / "index.html",
            *sorted((REPO_ROOT / "frontend" / "src").rglob("*.ts*")),
            *sorted((REPO_ROOT / "console-src" / "src").rglob("*.ts*")),
        ]
        hits = [
            str(path)
            for path in surfaces
            if path.is_file()
            and ("BUILTIN_MACHINE_PRINCIPALS" in path.read_text(encoding="utf-8", errors="ignore")
                 or "INTERNAL_SERVICE_PRINCIPAL" in path.read_text(encoding="utf-8", errors="ignore"))
        ]
        assert not hits, (
            "the console re-introduced a built-in machine-principal list -- "
            "it must match the identity kernel (INTERNAL_SERVICE_PRINCIPAL = "
            f'"jarvis-internal-service"): {hits}'
        )

    def test_the_console_build_is_wired_into_ci(self):
        # patch3 分片1（console 十查·构建/测试）：CI 已脱离旧树构建
        # （分片C），前端覆盖改由 frontend-gates job 承担——钉 ui2
        # islands 构建+类型检查在 CI，旧 console-src 构建不得回潮。
        ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        assert "console-src" not in ci, "legacy console build returned to CI"
        assert "npm run build:islands" in ci, "frontend islands build step is gone"
        assert "npm run typecheck" in ci, "frontend type-check step is gone"
        # No lint/test assertion here: the test (`node --test
        # ../tests/preflight_logic.test.mjs`) and lint (`tsc --noEmit`)
        # scripts exist (FULLMARKS Step2-Early E1 §12-1 G6 A(a)) but are run
        # by the self-mod gate G6, not as CI steps.

    def test_the_console_declares_no_principal_field_on_the_write_path(self):
        # 重推导（FULLMARKS Step2-Early E1 §12-2 清单 2-6，主线裁定 2026-12-09）：
        # os 世代的 lib/policyClient.ts 已随 consoleos 线删除；写路径现为
        # Approvals.tsx 内联调用。Mirrors test_request_model_has_no_approver_field
        # on the client side: the panel must not offer a field the backend
        # would have to distrust — decide() 只发 comment、applyRules() 的请求体是空
        # JSON，revokeRule() 是无体 DELETE，主体只来自 token。
        #
        # 协调员裁定 W4M-2（2026-12-10，Wave 4 P1 加强验收邻域回归）：
        # 本测试在基底 aaac423b 上同样失败（同断言、同行号），属既存失败，
        # 与 P1 修复无关。根因是测试口径滞后：Wave 3 B 线 9d36a74f（E4 子批 2）
        # 起 decide() 即发 {comment}（拒绝须写原因），后端
        # src/gateway/approvals.py:156 接受 comment 字段并由
        # approvals_center.py 记入审批记录——comment 是合法后端字段，
        # 不是“后端不得不 distrust 的字段”。测试原断言“decide() 必须发空体”
        # 已与产品行为脱节，按现行设计更新本测试（仅测试，不动产品代码）。
        # patch3 分片1：ui2 作者源必查写路径（decideApprovalRequest
        # 只发 note、无 principal/approver 字段，主体只来自 token）；
        # 旧 Approvals.tsx 在位才查（present-only，删树不红）。
        ui2 = (REPO_ROOT / "ui2-clean" / "index.html").read_text(
            encoding="utf-8", errors="ignore")
        ui2_decide = next(
            line for line in ui2.splitlines()
            if "function decideApprovalRequest(" in line
            or 'body: { note: "" }' in line)
        assert 'body: { note: "" }' in ui2, (
            "ui2 decide must post only the note -- subject from token only")
        legacy_path = (
            REPO_ROOT / "console-src" / "src" / "pages" / "Approvals.tsx")
        if not legacy_path.is_file():
            return
        approvals_src = legacy_path.read_text(encoding="utf-8")
        lines = approvals_src.splitlines()
        decide = next(line for line in lines if "async function decide(" in line)
        assert "body:JSON.stringify({comment:comment||\"\"})" in decide, (
            "decide() must post only the comment -- the subject comes from the token only"
        )
        assert "principal" not in decide and "approver" not in decide, (
            "decide() must not offer a principal/approver field"
        )
        apply_rules = next(
            line for line in lines if "async function applyRules(" in line
        )
        assert "body:JSON.stringify({})" in apply_rules, (
            "applyRules() must post an empty body -- the subject comes from the token only"
        )
        revoke = next(line for line in lines if "async function revokeRule(" in line)
        assert 'method:"DELETE"' in revoke and "body:" not in revoke, (
            "revokeRule() must be a body-less DELETE"
        )
        assert "principal" not in approvals_src, (
            "the approvals write path must not mention a principal -- the subject "
            "comes from the token only"
        )


if __name__ == "__main__":  # pragma: no cover - manual run helper
    sys.exit(pytest.main([__file__, "-v"]))
