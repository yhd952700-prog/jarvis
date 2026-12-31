"""全球扩展第二十六批分片C契约测试：系统健康计数面真接。

逐项复核（基线 dfebde92）见 REGISTRY 第二十六批分片C增补：
adapter 宿主零调用全量重数 22 名与第二十五批登记同集，
内部组合/重复通道已消费 8，真未消费 14；fe22 未合并分支
已先行真接 evaluatePermission/checkMemberEmail，本批避开。
真缺口一处：GET /v1/system/health 已由 opsHealth 单通道
加载，但「系统健康」行只拼网关原值/CPU/内存/磁盘可用/
双引擎，测量不可用 -1.0 直印为「CPU -1%」误导、gateway
degraded 无 warning 分档、磁盘已用/端口/运行时长/Go 引擎
计数不可见。本批经既有单通道真接该行计数-only，
不新增 adapter 调用（fe26 起 canonical 名 systemHealth，
ops 面 A.systemHealth() 恰好 1、设置诊断面同通道另 1），不摊名单。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_system_health_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 岛行在位（桌面/手机同一岛，不新增一级入口）
    assert 't="系统健康"' in island
    assert "healthState" in island
    assert "healthTag" in island
    # 宿主 view + 字段接线（旧直拼 -1% 读法已删）
    assert "function opsHealthView()" in page
    assert "health:hl.text" in page
    assert "healthState:hl.state" in page
    assert "healthTag:hl.tag" in page
    assert "opsSt.healthErr" in page
    assert 'h.cpu_percent\n   +"% · 内存 "' not in page
    # 单通道防重复消费：fe26 删 opsHealth 重复包装，宿主两面
    # （ops 健康行 + 设置诊断）同走 systemHealth 单通道
    assert "opsHealth:" not in page
    assert page.count("A.systemHealth()") == 2
    # 计数-only 文案与 warning 如实分档
    for label in ("网关 ", "端口 ", "磁盘已用 ", "磁盘可用 ",
                  "已运行 ", "Go 引擎 ", "个方法",
                  "只读计数不摊方法名单",
                  "读不到系统健康", "网关降级",
                  "双引擎需处理", "项测不到",
                  "Go 引擎未找到", "健康正常", "测不到"):
        assert label in page, label
    # 不摊名单明细：view 只数 methods 个数，不读方法名/go 版本
    view = page[page.index("function opsHealthView()"):]
    view = view[:view.index("function opsNotifyView()", 10)]  # ci-i next view
    assert "methods.length" in view
    for leaked in ("go_version", ".join(", "orphaned_pids.join"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_system_health_shape_consistent():
    """后端 system/health 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/system_health.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index("async def system_health(")
    # 切到下一端点而非固定字符数：降级重构拉长函数体后 900 字符切片
    # 截不到 gateway_port（CI 51906100759），形状本身未缺字段。
    end = text.index('@router.get("/self-heal")', start)
    body = text[start:end]
    for field in ('"cpu_percent"', '"memory_percent"',
                  '"disk_used_percent"', '"disk_free_gb"',
                  '"gateway_status"', '"gateway_port"',
                  '"uptime_seconds"', '"sidecar"', '"go_engine"'):
        assert field in body, field
    # 测量不可用标记 -1.0（前端须分档为测不到，不直印 -1%）
    assert "_UNAVAILABLE = -1.0" in text
    go = ROOT / "src/common/go_engine.py"
    if go.exists():
        gtext = go.read_text(encoding="utf-8")
        start = gtext.index("def status()")
        gbody = gtext[start:start + 500]
        for field in ('"available"', '"running"', '"methods"'):
            assert field in gbody, field
