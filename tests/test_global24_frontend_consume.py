"""全球扩展第二十四批分片C契约测试：备份清单计数面真接。

逐项复核（基线 72f70293）见 REGISTRY 第二十四批分片C增补：
adapter 宿主零调用全量重数 25 名（fe20 已先行真接
identityPermissions/readyCheck/desktopStatus，登记口径
27→25），内部组合/重复通道已消费 10，真未消费 15，
或动作/明细/重复通道不属既有 ops 行。真缺口一处：
GET /v1/a2a/backup/list 已由 opsBackupList 单通道加载，
但恢复前快照（snapshots/snapshot_count）与加密分档
宿主零呈现（snapshot_count/snapshots/encrypted 计数
全为 0），用户看不到可恢复备份与快照的真实构成。
本批经既有单通道真接设置>通用>系统 ops 行「备份清单」
计数-only，不新增 adapter 调用（A.opsBackupList() 与
A.backupList() 合计恰好 1，backupList 仍登记重复通道
零调用不造假消费），不摊备份名单。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_backup_list_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 岛行在位（桌面/手机同一岛，不新增一级入口）
    assert 't="备份清单"' in island
    assert "backupSnap" in island
    # 宿主 view + 快照字段接线
    assert "function opsBackupSnapView()" in page
    assert "backupSnap:bsn.text" in page
    assert "opsSt.listErr" in page
    # 单通道防重复消费：同端点两 adapter 合计恰好一处调用
    assert page.count("A.opsBackupList()") == 1
    assert page.count("A.backupList()") == 0
    assert page.count('request("/v1/a2a/backup/list")') == 1  # ci-i single
    # 计数-only 文案与 warning 如实分档
    for label in ("可恢复备份 ", "恢复前快照 ", "已加密 ",
                  "未加密 ", "暂无可恢复备份", "读不到备份清单",
                  "只读计数不摊备份名单"):
        assert label in page, label
    # 不读名单明细字段入计数文案（description 不呈现）
    view = page[page.index("function opsBackupSnapView()"):]
    view = view[:view.index("function opsSubsystemsView()", 10)]
    assert "description" not in view
    assert "backup_id" not in view
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_backup_list_shape_consistent():
    """后端 backup/list 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/a2a.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index("def list_local_backups()")
    body = text[start:start + 700]
    for field in ('"backups"', '"snapshots"',
                  '"backup_count"', '"snapshot_count"'):
        assert field in body, field
    auto = (ROOT / "src/backup/auto_backup.py").read_text(
        encoding="utf-8")
    start = auto.index("def _backup_item")
    body = auto[start:start + 700]
    for field in ('"size_bytes"', '"encrypted"'):
        assert field in body, field
