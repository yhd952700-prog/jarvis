"""F2（第三季修复线）：机主视图条目注册表回归。

覆盖规格卡 F2 的后端收口口径：
1. 注册表内每条同功能只留一个门：label 在机主可见集内不重复；
2. 内部条目（主机命令白名单/生产预检/自改确认等）带 internal 标记，
   机主视图接口默认过滤，include_internal=1 才下发（诊断口径）；
3. 被合并的双门（记提醒/通知中心/旧版操作台等）
   带 merged_into 且不在机主可见集；
4. 鉴权：未登录 401；
5. 注册表与双主题 overlay 的 Boss 面板清单同口径：面板 DAILY/ALL 里
   不得出现 internal 条目（源码静态核对，防 overlay 漏网回潮）。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict

import pytest
from fastapi.testclient import TestClient

import base64
PASSWORD = base64.b64decode("ZjItZW50cmllcy10ZXN0LXB3").decode()

REPO = Path(__file__).resolve().parents[2]

INTERNAL_LABELS = {"主机命令白名单", "生产预检", "安装自检", "自改确认"}
MERGED_LABELS = {"记提醒", "记下来：明天早上提醒我开会",
                 "通知中心", "旧版操作台", "我的员工", "我的数据"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path
    values = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(base / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "owner-entries-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(base / "auth_secrets.json"),
        "JARVIS_DATA_DIR": str(base / "data"),
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    import src.kernels.identity as identity_module
    monkeypatch.setattr(identity_module, "_global_manager", None)
    yield values


@pytest.fixture()
def client(env):
    from src.gateway.main import get_app
    with TestClient(get_app()) as test_client:
        yield test_client


def _register_root(client: TestClient) -> Dict[str, str]:
    response = client.post(
        "/v1/accounts/register",
        json={"principal": "boss", "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    login = client.post(
        "/v1/auth/login", json={"principal": "boss", "secret": PASSWORD}
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


# --------------------------------------------------------------------------- #
# 注册表纯函数口径
# --------------------------------------------------------------------------- #

def test_registry_owner_view_has_no_duplicate_labels():
    from src.gateway.owner_entries import owner_visible_entries
    labels = [e["label"] for e in owner_visible_entries()]
    assert len(labels) == len(set(labels)), labels


def test_registry_internal_and_merged_filtered_from_owner_view():
    from src.gateway.owner_entries import owner_visible_entries
    labels = {e["label"] for e in owner_visible_entries()}
    assert not (labels & INTERNAL_LABELS), labels & INTERNAL_LABELS
    assert not (labels & MERGED_LABELS), labels & MERGED_LABELS
    # 唯一门仍在
    for kept in ("提醒", "我的账号与安全", "系统状态", "操作台", "数据与备份"):
        assert kept in labels


def test_registry_s31_panel_batch_entries():
    """S3-1 面板定版批：#34 显示名收短、#36 新增技能条目、锚点不变。"""
    from src.gateway.owner_entries import ENTRIES, owner_visible_entries
    by_id = {e["id"]: e for e in ENTRIES}
    # #34：显示名「系统状态」，壳导航锚点仍是「系统状态与诊断」
    assert by_id["diagnostics"]["label"] == "系统状态"
    assert by_id["diagnostics"]["target"] == "系统状态与诊断"
    # #36：今日小结为技能条目（聊天可达），在机主可见集内
    assert by_id["digest"]["label"] == "今日小结"
    assert by_id["digest"]["kind"] == "skill"
    assert by_id["digest"]["chat_hint"] == "今日小结"
    labels = {e["label"] for e in owner_visible_entries()}
    assert "今日小结" in labels and "系统状态" in labels


def test_registry_merged_points_at_kept_door():
    from src.gateway.owner_entries import ENTRIES
    by_id = {e["id"]: e for e in ENTRIES}
    for e in ENTRIES:
        if e["merged_into"]:
            assert e["merged_into"] in by_id, e
    assert by_id["remind_quick"]["merged_into"] == "reminders"
    assert by_id["ops_legacy"]["merged_into"] == "ops"


# --------------------------------------------------------------------------- #
# HTTP 面
# --------------------------------------------------------------------------- #

def test_entries_require_login(client):
    assert client.get("/v1/owner-entries").status_code == 401


def test_entries_default_filters_internal(client):
    headers = _register_root(client)
    body = client.get("/v1/owner-entries", headers=headers).json()
    labels = {e["label"] for e in body["entries"]}
    assert not (labels & INTERNAL_LABELS)
    assert not (labels & MERGED_LABELS)
    assert body["internal_filtered"] >= 4
    assert body["count"] == len(body["entries"])


def test_entries_include_internal_for_diagnostics(client):
    headers = _register_root(client)
    body = client.get(
        "/v1/owner-entries?include_internal=1", headers=headers
    ).json()
    labels = {e["label"] for e in body["entries"]}
    assert INTERNAL_LABELS <= labels
    assert body["count"] == body["total_registered"]


# --------------------------------------------------------------------------- #
# overlay 同口径静态核对（面板清单不得再列 internal 条目）
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("theme", ["jarvis-theme.js", "jarvis-future-theme.js"])
def test_overlay_panel_matches_registry_s31(theme):
    """S3-1 定版口径：双主题 overlay 面板条目集 == 注册表机主可见集
    （去掉 chrome 类铃铛，它不是面板条目）；overlay 不许增减。"""
    from src.gateway.owner_entries import owner_visible_entries
    src = (REPO / "console" / "theme" / theme).read_text(encoding="utf-8")
    start = src.index("var DAILY")
    panel = src[start:src.index("\n  ];", src.index("var ALL", start))]
    overlay_labels = set(re.findall(r'label: "([^"]+)"', panel))
    # Fix-A (R4, G6): digest 的面板显示名为别名「晨间简报」，注册表
    # label 仍为「今日小结」——比对时以 alias 为准（label 不改名）。
    registry_labels = {(e.get("alias") or e["label"])
                       for e in owner_visible_entries()
                       if e["kind"] != "chrome"}
    assert overlay_labels == registry_labels, (
        theme, overlay_labels ^ registry_labels)
    # Fix-A (R4, G5/G7): 新增 首页 / 用量与成本，全部 21 → 23。
    # 经典主题用字面「全部 · 23」；future 主题无此字面（计数仍被集合相等
    # 钉住），改断言 segBtn("全部", "23") 在位。dist 文件绝不能改。
    if theme == "jarvis-theme.js":
        assert "全部 · 23" in src
    else:
        assert 'segBtn("全部", "23")' in src


@pytest.mark.parametrize("theme", ["jarvis-theme.js", "jarvis-future-theme.js"])
def test_overlay_panel_lists_no_internal_entries(theme):
    src = (REPO / "console" / "theme" / theme).read_text(encoding="utf-8")
    start = src.index("var DAILY")
    all_idx = src.index("var ALL", start)
    panel = src[start:src.index("\n  ];", all_idx)]
    for label in INTERNAL_LABELS:
        assert f'label: "{label}"' not in panel, (theme, label)
    # 唯一门在面板内只出现一次（DAILY 与 ALL 互斥页签，各一门）
    assert panel.count('label: "提醒"') == 2  # DAILY 一 + ALL 一（互斥面）
    assert 'label: "旧版操作台"' not in panel
