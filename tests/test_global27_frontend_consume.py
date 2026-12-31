"""全球扩展第二十七批分片C契约测试：更新状态计数面真接。

逐项复核（基线 681ca196）见 JOURNAL 第二十七批分片C选面：
adapter 宿主零调用全量重数 18 名，内部组合/重复通道已消费 7，
真未消费 11；fe22/fe23 合并后 checkMemberEmail/
evaluatePermission/usageByTask/testConnection 各 count 1。
真缺口一处：GET /v1/upgrade/status 已由 opsUpgradeStatus
单通道加载，但「更新」行只拼当前/最新版/未配置更新源，
state/update_available/上次检查/上次操作/升级备份计数/
同盘风险不可见，读取失败被 keep 吞入通用提示且行恒显
「只检查，不自动安装」误导。本批经既有单通道真接该行
计数-only，不新增 adapter 调用（A.opsUpgradeStatus()
恰好 2：设置更新行 + stock16 看更新状态动作，ci-cz 登记），
不摊名单、不读路径/盘符/原串。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_upgrade_status_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 岛行在位（桌面/手机同一岛，不新增一级入口）
    assert 't="更新"' in island
    assert "updateState" in island
    assert "updateTag" in island
    # 宿主 view + 字段接线（旧直拼/恒显文案已删）
    assert "function opsUpdateView()" in page
    assert "update:upd.text" in page
    assert "updateState:upd.state" in page
    assert "updateTag:upd.tag" in page
    assert "opsSt.upErr" in page
    assert '"只检查，不自动安装"' not in page
    # 单通道防重复消费：宿主同端点恰好两处显式调用（设置行+stock16 动作）
    assert page.count("A.opsUpgradeStatus()") == 2  # ci-cz: 设置更新行 + stock16 看更新状态动作，两处显式消费同一单通道
    # 计数-only 文案与 warning 如实分档
    for label in ("当前 ", "最新 ", "上次检查 ", "上次操作 ",
                  "升级备份 ", "份", "上次备份 ", "跨盘备份",
                  "只读计数不摊路径与名单",
                  "读不到更新状态", "升级失败", "已回滚",
                  "升级中", "有可用更新", "未配置更新源",
                  "备份未启用", "备份与数据同盘",
                  "暂无升级备份", "已是最新"):
        assert label in page, label
    # 不摊名单/路径/原串：view 不读路径盘符与技术原文
    view = page[page.index("function opsUpdateView()"):]
    view = view[:view.index("function opsEvolutionView()")]
    assert "backup_count" in view
    for leaked in ("backup.root", "data_dir", "data_drive",
                   "backup_drive", "last_backup_id",
                   "technical_detail", ".reason", "d.source)",
                   "d.message", "migration"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_upgrade_status_shape_consistent():
    """后端 upgrade/status 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/upgrade/api.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index("def _status_payload(")
    body = text[start:start + 5200]
    for field in ('"source_configured"', '"state"',
                  '"current_version"', '"latest_version"',
                  '"update_available"', '"last_check"',
                  '"last_operation"', '"backup"', '"channel"',
                  '"error"'):
        assert field in body, field
    # 成员版裁剪：路径/盘符不进成员载荷（前端亦不读）
    mstart = text.index("def _member_status_payload(")
    mbody = text[mstart:mstart + 1800]
    assert '"source"' not in mbody
    mgr = ROOT / "src/upgrade/manager.py"
    if mgr.exists():
        gtext = mgr.read_text(encoding="utf-8")
        gstart = gtext.index("def backup_summary(")
        gbody = gtext[gstart:gstart + 1800]
        for field in ('"backup_count"', '"last_backup_at"',
                      '"same_volume"', '"cross_disk"',
                      '"available"'):
            assert field in gbody, field
