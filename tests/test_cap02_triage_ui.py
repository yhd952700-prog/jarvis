"""CAP-02 分诊 UI：设置内「外部请求分诊」展开面。

分类/要点/草稿/申请审批/发送/归档全部走 /v1/inbox/triage 与
adapter 单通道 opsTriage，不新增一级入口；桌面与手机同组件同
宿主（settings island + host-settings 双入口 md5 一致）。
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


def test_adapter_single_channel_covers_triage():
    page = _page()
    assert page.count("A.opsTriage(") == 1
    assert "function opsTriage(spaceId, act, payload)" in page
    assert page.count('"/v1/inbox/triage"') == 1
    for suffix in ('"/run"', '"/request-send"', '"/send"', '"/archive"'):
        assert suffix in page, suffix
    assert 'method: "PATCH"' in page


def test_host_actions_and_snapshot():
    page = _page()
    for act in ("triage-run", "triage-refresh", "triage-save",
                "triage-request-send", "triage-send", "triage-archive"):
        assert f'act==="{act}"' in page, act
    assert "triageItems:" in page and "triageMsg:" in page
    host = (ROOT / "ui2-clean/assets/host-settings.js") \
        .read_text(encoding="utf-8")
    for act in ("triage-run", "triage-send"):
        assert f'act==="{act}"' in host, act


def test_island_panel_labels_and_actions():
    island = _island()
    assert 't="外部请求分诊"' in island
    for label in ("打开分诊", "运行分诊", "保存草稿", "申请发送审批",
                  "已批准，发送", "归档", "暂无待分诊的外部请求",
                  "对外发送永远先经你审批"):
        assert label in island, label
    for act in ("triage-run", "triage-save", "triage-request-send",
                "triage-send", "triage-archive"):
        assert f'"{act}"' in island, act
    bundle = (ROOT / "ui2-clean/assets/secondary-islands.js") \
        .read_text(encoding="utf-8", errors="ignore")
    assert "triage-run" in bundle


def test_dual_entry_md5_identical():
    for rel in ("index.html", "assets/host-settings.js",
                "assets/secondary-islands.js"):
        clean = hashlib.md5(
            (ROOT / "ui2-clean" / rel).read_bytes()).hexdigest()
        bench = hashlib.md5(
            (ROOT / "ui2-workbench" / rel).read_bytes()).hexdigest()
        assert clean == bench, rel
