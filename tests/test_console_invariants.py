"""控制台前端不变量 —— 锁死「每一条规格/门禁都依赖的事实」。

浏览器端到端在本机跑不起来（无浏览器），EAP 的 Playwright 规格
（``eap/01-browser-click-through/specs/*.spec.ts``）虽然把这些边界写成了真实
断言，但它们**只在有浏览器时**才提供证据。CI 与本地默认路径里，这些事实实际上
无人看守。

这里用**静态源码断言**把同一批不变量钉住：它是可复现的二值事实（字段/字面量在
不在源码里），不依赖"我声称自己跑过浏览器"，因此能在无浏览器环境下充当守门人。
它与 Playwright 规格是互补而非重复：Playwright 证明**运行时**行为，本文件证明
**契约字面量**没有被悄悄改掉。

本文件现状（FULLMARKS Step2-Early E1 §12-2 清单 2-1，主线裁定 2026-12-09）
------------------------------------------------------------------------
os 世代整文件跳过已解除。原四组中三组正式放弃（目标已不存在，实测依据见下），
一组按 console-src 的 hash 路由重推导：

* 正式放弃 2-1(a) 错误可读 + trace_id：console-src 无 errorMessage/trace_id
  模块（``lib/api.ts`` 无此导入）；若要立新规，须另写 console-src 的错误文案
  新断言（不在本项内）。
* 正式放弃 2-1(b) P5 审批按钮「记录授权」：``Approvals.tsx`` 按钮文案为
  「仅这一次 / 以后都允许 / 拒绝」，走
  ``/v1/approvals-center/.../allow-once|allow-always|deny``，与 os 语义不同；
  新语义的按钮-后端一致断言须另立规格。
* 正式放弃 2-1(c) P9 Identity 严格只读：console-src 无 Identity 页。
* 附带放弃（同文件第五组，未在清单单列，同一依据）：目标 ↔ 项目归属三断言——
  ``lib/operator.ts`` 与 ``pages/Goals.tsx`` 在 console-src 中均不存在。
* 重推导 2-1(d)：路由无 ``/console/`` 前缀 → hash 路由 ``#/p/<id>``（见下）。

这些断言只**读**他人源码，不修改它们；本文件只对我自己新增/认领的前端事实负责。
"""

from __future__ import annotations

import pathlib
import re

#: 独立于产品代码推导的路径：``tests/`` → 仓库根 → 前端src。
_CONSOLE_SRC = pathlib.Path(__file__).resolve().parents[1] / (
    "console-src/src"
)


def _files() -> list[pathlib.Path]:
    if not _CONSOLE_SRC.is_dir():  # pragma: no cover - 仅检出不全时
        raise AssertionError(f"console source not present at {_CONSOLE_SRC}")
    return sorted(
        p
        for p in _CONSOLE_SRC.rglob("*")
        if p.suffix in {".ts", ".tsx"} and "node_modules" not in p.parts
    )


def _read(rel: str) -> str:
    path = _CONSOLE_SRC / rel
    if not path.is_file():  # pragma: no cover
        raise AssertionError(f"{rel} not present at {path}")
    return path.read_text(encoding="utf-8")


def _code_only(text: str) -> str:
    """剥掉块注释与行注释，只留下真正会执行/显示的代码。

    否定断言（"不该出现 X"）必须走这里：``preflightLogic.ts`` 与
    ``uiCopyGate.ts`` 的文件头注释为说明来源，正当写着已删 os 树的
    ``apps/console/...`` 已删除历史路径 —— 那段说明必须保留，不能被当成违规。
    顺序必须是「先行注释、后块注释」（行注释里的孤立 ``/*`` 会吃掉配对）。
    """
    text = re.sub(r"^\s*//.*$", "", text, flags=re.M)
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


class TestHashRoutingHasNoConsolePrefix:
    """控制台是单端口应用：根路径返回 index.html，页面靠 hash 路由切换。

    os 世代用 ``?p=<key>``；console-src 只读 ``location.hash``（``App.tsx``），
    页面 id 的唯一真相是 ``pages/registry.ts`` 的 PAGES 表。任何硬编码
    ``/console/`` 都会 404 并悄悄回落 workbench；任何残留的 ``?p=`` 路由
    都不会被解析，点开也是默认页（manifest 快捷方式即因此修过，见 §12-3）。
    """

    def test_no_hardcoded_console_prefix(self):
        offenders = [
            p.name
            for p in _files()
            if "/console/" in _code_only(p.read_text(encoding="utf-8"))
        ]
        assert not offenders, (
            f"{offenders} 硬编码了 /console/ 前缀 —— 单端口下会 404 并悄悄回落 workbench"
        )

    def test_app_reads_the_hash_route(self):
        app = _read("App.tsx")
        assert "location.hash.match(/#\\/p\\/(\\w+)/)" in app, (
            "App.tsx 不再从 location.hash 解析 #/p/<id> —— hash 路由的读口已丢"
        )
        assert '"workbench"' in app, (
            "无 hash 匹配时 App 应默认回落 workbench"
        )

    def test_registry_ids_are_the_hash_truth(self):
        registry = _read("pages/registry.ts")
        ids = set(re.findall(r'id:\s*"([^"]+)"', registry))
        assert len(ids) >= 20, f"registry 解析出的页面 key 明显不完整：{sorted(ids)}"
        assert {"workbench", "settings", "approvals", "Overview", "SystemDiagnostics"} <= ids, (
            "registry 缺少 manifest 快捷方式指向的页或核心页："
            f"{sorted({'workbench', 'settings', 'approvals', 'Overview', 'SystemDiagnostics'} - ids)}"
        )
        assert "location.hash=`#/p/${id}`" in registry.replace(" ", ""), (
            "registry 的 navTo 不再以 #/p/<id> 写 hash —— 跳转与 App 的读口不一致"
        )

    def test_no_query_param_routing_remains(self):
        offenders = [
            p.name
            for p in _files()
            if "?p=" in _code_only(p.read_text(encoding="utf-8"))
        ]
        assert not offenders, (
            f"{offenders} 仍含 ?p= 路由 —— console-src 从不解析 ?p=，此类链接只会落到默认页"
        )
