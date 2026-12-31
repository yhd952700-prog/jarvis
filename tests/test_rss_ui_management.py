"""RSS 订阅管理 UI（能力扩展第二轮分片B）。

设置内「订阅监测」行展开管理面：增删改订阅源表单（名称/URL/
间隔/启停）、手动拉取、条目列表；全部走既有 /v1/rss API 与
adapter 单通道 opsRss 扩展，不新增一级入口、形态不变。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _page() -> str:
    # ci-i: settings host actions/snapshot live in the lazy
    # host-settings asset; adapter definition stays in index.
    return ((ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
            + (ROOT / "ui2-clean/assets/host-settings.js")
            .read_text(encoding="utf-8"))


def _island() -> str:
    return (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")


def test_adapter_single_channel_covers_management_crud():
    page = _page()
    # 单通道：宿主只调 A.opsRss 一处，管理动作经 act 参数分发
    assert page.count("A.opsRss(") == 1
    assert "function opsRss(spaceId, act, payload)" in page
    for endpoint in ('"/v1/rss/status"', '"/v1/rss/subscriptions"',
                     '"/v1/rss/entries"'):
        assert page.count(endpoint) == 1, endpoint
    for method in ('method: "POST"', 'method: "PATCH"',
                   'method: "DELETE"'):
        assert method in page
    assert '"/fetch"' in page


def test_host_management_actions_and_snapshot():
    page = _page()
    for act in ("rss-add", "rss-update", "rss-toggle", "rss-fetch",
                "rss-delete-ask", "rss-delete", "rss-refresh"):
        assert f'act==="{act}"' in page, act
    # 快照带结构化订阅源与条目列表给 island
    assert "rssSubs:" in page and "rssEntries:" in page
    assert "rssMsg:" in page
    # 删除走既有 confirm 二段确认口径
    assert '"rss-delete:"+' in page or "'rss-delete:'+" in page \
        or 'confirm==="rss-delete:"' in page


def test_island_management_form_and_entries():
    island = _island()
    assert 't="订阅监测"' in island
    for label in ("管理订阅", "订阅源名称", "订阅源地址",
                  "拉取间隔（分钟）", "添加订阅源", "保存修改",
                  "立即拉取", "最新条目", "暂无订阅源", "暂无条目"):
        assert label in island, label
    for act in ("rss-add", "rss-update", "rss-toggle", "rss-fetch",
                "rss-delete-ask", "rss-delete"):
        assert f'"{act}"' in island, act
    # 启停开关与编辑回填
    assert "rssSubs" in island and "rssEntries" in island


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_ops_snapshot_notify_view_defined():
    # 基线快照构建引用 ntf 但未定义，设置面抛 ReferenceError；
    # 管理面展开依赖同一快照，定义必须在位（真网关截图实证）。
    page = _page()
    assert "var ntf=opsNotifyView();" in page
