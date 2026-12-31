"""第五轮美化批19守卫：设置深搜全量回归 + confirm 确认文案层。

批15锚点/批16标题/批17动作标签/批18字段逐层已钉；本批补
confirm 确认文案（目录单源运行时派生，不硬抄）并把四层总量
收进一条全量回归，任一层掉覆盖即红。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))

PANELS = [
    ("frontend/src/workbench/settings-island.tsx", "E_OPS_ACTIONS", "系统"),
    ("frontend/src/workbench/settings-island.tsx", "VOICE_ACTIONS", "语音管理"),
    ("frontend/src/workbench/settings-island.tsx", "OWNER_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-f-actions.tsx", "F_SETTINGS_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-h-actions.tsx", "H_SETTINGS_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-i-actions.tsx", "I_SETTINGS_ACTIONS", "审批与权限"),
]


def _body(fname, arr):
    src = (ROOT / fname).read_text(encoding="utf-8")
    return re.search(r"const " + arr + r"[^=]*= \[(.*?)\n\];", src, re.S).group(1)


def test_confirm_texts_derived_from_every_settings_panel():
    # derivation reads confirm alongside field labels/options
    assert "a.confirm" in SET
    for _fname, arr, anchor in PANELS:
        assert re.search(r'"' + anchor + r'":\s*\[[^\]]*' + arr, SET), arr
    assert "setFieldKw(a.label)" in SET


def test_confirm_texts_exist_and_have_en_mirror():
    total = 0
    for fname, arr, _anchor in PANELS:
        confirms = re.findall(r'"confirm": "([^"]+)"', _body(fname, arr))
        total += len(confirms)
        missing = [t for t in set(confirms) if t not in EN]
        assert missing == [], (arr, missing)
    assert total >= 39


def test_deep_search_full_regression_totals():
    anchors = re.findall(r'\{ label: "([^"]+)", kw: "([^"]+)", group: "', SET)
    assert len(anchors) >= 21
    actions = fields = 0
    for fname, arr, _anchor in PANELS:
        body = _body(fname, arr)
        actions += len(re.findall(r'\{"id": "[^"]+", "label": "', body))
        fields += len(re.findall(r'\{"k": "[^"]+", "label": "', body))
    assert actions >= 102
    assert fields >= 111
    # search semantics: case-insensitive, multi-token AND, honest empty
    assert "toLowerCase().split" in SET
    assert "toks.every" in SET
    assert "没有匹配的设置" in SET and "没有匹配的设置" in EN
