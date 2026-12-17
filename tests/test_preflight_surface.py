"""`/v1/production/preflight` 的产品面：后端真的发，分色逻辑真的跑，且不撒谎。

本文件守住的两处
--------------
1. **后端真的发这个形状**（``TestBackendActuallySendsThePreflightShape``）：
   顶层字段、ok 与 critical_count 的一致性、字段齐全、鉴权与中文拒绝理由。
2. **分色/结论逻辑真的被执行**（``TestPreflightLogicRunsForReal``）：node 真跑
   ``lib/preflightLogic.ts`` 及其 6 个 node 测试，而不是读源码猜它对不对。

已正式放弃（FULLMARKS Step2-Early E1 §12-2 清单，主线裁定 2026-12-09）
------------------------------------------------------------------------
* 2-3 前端渲染接线（``TestConsoleActuallyRendersIt``，7 测试）：console-src
  无 Preflight 渲染页（Overview 仅链接端点），无物可断言；后端断言与
  ``tests/preflight_logic.test.mjs``（6/6）仍在跑。
* 2-4 实时响应与契约声明逐字一致：``lib/contracts.ts`` 已随 consoleos 线删除，
  无契约声明文件可供比对。

为什么用静态断言而不是"渲染一次看看"
------------------------------------
本机没有浏览器，任何"渲染后截图 / DOM 断言"都只能是我编的。静态断言至少是
**可复现的真相**：端点路径、字段名、字面量在不在源码里是二值事实。
运行时呈现因此标注为 NOT VERIFIED，而不是假装验过。
"""

from __future__ import annotations

import pathlib
import subprocess

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app

#: 真实执行前端纯逻辑用的 node 测试（Node 22 内置 strip-types + node:test，零新依赖）
_NODE_TEST = pathlib.Path(__file__).resolve().parent / "preflight_logic.test.mjs"
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

_CONSOLE_SRC = pathlib.Path(__file__).resolve().parents[1] / (
    "console-src/src"
)


def _console_files() -> list[pathlib.Path]:
    if not _CONSOLE_SRC.is_dir():  # pragma: no cover
        pytest.skip(f"console source not present at {_CONSOLE_SRC}")
    return sorted(
        p
        for p in _CONSOLE_SRC.rglob("*")
        if p.suffix in {".ts", ".tsx"} and "node_modules" not in p.parts
    )


@pytest.fixture
def client(auth_headers):
    with TestClient(get_app(), headers=auth_headers) as c:
        yield c


class TestBackendActuallySendsThePreflightShape:
    """后端真的发这个形状 —— 契约不是照着想象写的。"""

    def test_endpoint_returns_the_declared_top_level_fields(self, client):
        response = client.get("/v1/production/preflight")
        assert response.status_code == 200, response.text
        body = response.json()
        for key in ("ok", "app_env", "critical_count", "warning_count", "findings"):
            assert key in body, (
                f"preflight 响应缺少 {key!r}：前端契约声明了它，"
                f"后端不发就会渲染成 undefined。实际键={sorted(body)}"
            )

    def test_ok_agrees_with_critical_count(self, client):
        """``ok`` 不是独立判据 —— 它必须**恒等于** critical_count == 0。

        两者若能各说各话，界面就会出现"显示通过但下面列着严重问题"的自相矛盾
        （这正是 /v1/ready 曾经踩过的坑）。
        """
        body = client.get("/v1/production/preflight").json()
        assert body["ok"] is (body["critical_count"] == 0), (
            f"ok={body['ok']!r} 与 critical_count={body['critical_count']} 矛盾"
        )

    def test_counts_match_the_findings_actually_present(self, client):
        """计数必须数的是**真实列表**，不是另一套算出来的数字。"""
        body = client.get("/v1/production/preflight").json()
        findings = body["findings"]
        critical = sum(1 for f in findings if f["severity"] == "critical")
        warning = sum(1 for f in findings if f["severity"] == "warning")
        assert body["critical_count"] == critical, (
            f"critical_count={body['critical_count']} 但列表里真有 {critical} 条"
        )
        assert body["warning_count"] == warning, (
            f"warning_count={body['warning_count']} 但列表里真有 {warning} 条"
        )

    def test_findings_carry_key_severity_code_message(self, client):
        """每条发现必须能让人"照着做"：变量名 + 代码 + 说明，缺一不可。"""
        body = client.get("/v1/production/preflight").json()
        for finding in body["findings"]:
            for key in ("key", "severity", "code", "message"):
                assert key in finding, (
                    f"finding 缺少 {key!r}：没有它运维无法定位。实际={finding}"
                )
            assert finding["severity"] in {"critical", "warning"}, (
                f"severity 只应是 critical/warning，实际={finding['severity']!r}"
            )

    def test_endpoint_requires_a_principal(self):
        """无令牌必须 401 —— 这是"预检信息只给人类主体"的边界证据。"""
        with TestClient(get_app()) as anon:
            assert anon.get("/v1/production/preflight").status_code == 401

    def test_member_is_forbidden_with_chinese_reason(self):
        """成员（L1）读整机预检必须 403，且只给中文原因、不回显内部路径/堆栈。

        预检会回传安全配置姿势（例如「SECRET_KEY 是占位符」），因此按管理员专属
        收紧；控制台的 Preflight 页本就 ``requires: 'root'``，成员界面不可达。
        """
        from src.security.jwt_handler import create_access_token

        token, _ = create_access_token(
            "test-member", metadata={"kind": "human", "scope": "L1"}
        )
        headers = {"Authorization": f"Bearer {token}"}
        with TestClient(get_app(), headers=headers) as member:
            response = member.get("/v1/production/preflight")

        assert response.status_code == 403, response.text
        detail = response.json()["detail"]
        assert isinstance(detail, str), detail
        assert "管理员权限" in detail
        for leak in ("Traceback", "src/gateway", "src\\gateway", ".py", "C:\\", "/Users/"):
            assert leak not in response.text, f"403 响应泄漏了内部信息：{leak!r}"

    def test_admin_can_still_read(self, auth_headers):
        """管理员（L0）仍能读 —— 收紧不能把 root 运维面锁死。"""
        with TestClient(get_app(), headers=auth_headers) as admin:
            response = admin.get("/v1/production/preflight")
        assert response.status_code == 200, response.text


class TestPreflightLogicRunsForReal:
    """**真正执行**前端分色/结论逻辑，而不是读源码猜它对不对。

    为什么这一节存在（"文本断言守不住行为"）
    -------------------------------------------
    本文件此前用**正则从页面源码抠出函数体**来断言 fail-closed 行为。这类断言
    可被**构造反例**骗过（下面是构造体，**并非某次真实提交的历史**）：保留被断言的
    三元文本、但实际无条件 ``return 'warn'``::

        function severityTone(severity: string): 'danger' | 'warn' {
          void (severity === 'warning' ? 'warn' : 'danger')  // 诱饵
          return 'warn'                                       // 真实行为：fail-open
        }

    对该构造体，旧断言的两条（``warning``/``danger`` 两词俱在 + 正则命中）实测
    **都为真 ⇒ 假绿**，而这行代码对任何输入都返回 ``'warn'``。

    文本解析类断言的失效方向通常是**假绿**：它验证"源码长得像不像"，
    于是会在代码写错时照样通过，并让人误以为这里有人看着。假绿比假红危险，
    因为假红会让人去查代码，假绿让人去**改正确的东西**。

    修法不是把正则写得更巧，而是**换成执行**：Node 22 自带
    ``--experimental-strip-types`` 与 ``node:test``，零新依赖即可真跑
    ``lib/preflightLogic.ts``。本节只做跨工具链的那一跳。
    """

    def test_node_executes_the_real_logic_module(self):
        node_test = pathlib.Path(__file__).resolve().parent / "preflight_logic.test.mjs"
        logic = _CONSOLE_SRC / "lib" / "preflightLogic.ts"
        if not node_test.is_file():  # pragma: no cover
            pytest.skip("preflight_logic.test.mjs not present")
        if not logic.is_file():  # pragma: no cover
            pytest.skip("lib/preflightLogic.ts not present")

        result = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                "--test",
                str(node_test),
            ],
            cwd=pathlib.Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=180,
        )
        assert result.returncode == 0, (
            "真实执行 preflightLogic 的 node 测试失败 —— fail-closed 行为可能已被破坏。\n"
            f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-2000:]}"
        )
