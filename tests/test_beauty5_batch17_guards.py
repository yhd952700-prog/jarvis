"""第五轮美化批17守卫：设置二层动作标签深搜（ActionPanel 每动作可搜）。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))

# settings second-layer panels: array -> anchor that must carry its labels
PANELS = [
    ("frontend/src/workbench/settings-island.tsx", "E_OPS_ACTIONS", "系统"),
    ("frontend/src/workbench/settings-island.tsx", "VOICE_ACTIONS", "语音管理"),
    ("frontend/src/workbench/settings-island.tsx", "OWNER_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-f-actions.tsx", "F_SETTINGS_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-h-actions.tsx", "H_SETTINGS_ACTIONS", "审批与权限"),
    ("frontend/src/workbench/iface-i-actions.tsx", "I_SETTINGS_ACTIONS", "审批与权限"),
]


def _anchors():
    return {label: kw for label, kw in re.findall(
        r'\{ label: "([^"]+)", kw: "([^"]+)", group: "[^"]+"', SET)}


def _actions(fname, arr):
    src = (ROOT / fname).read_text(encoding="utf-8")
    body = re.search(r"const " + arr + r"[^=]*= \[(.*?)\n\];", src, re.S).group(1)
    return re.findall(r'\{"id": "[^"]+", "label": "([^"]+)", "group": "([^"]+)"', body)


def test_every_settings_action_label_searchable_in_its_anchor():
    anchors = _anchors()
    total = 0
    for fname, arr, anchor in PANELS:
        hay = anchor + " " + anchors[anchor]
        pairs = _actions(fname, arr)
        total += len(pairs)
        missing = [t for pair in pairs for t in pair if t not in hay]
        assert missing == [], (arr, missing)
    assert total >= 102


def test_anchor_keywords_have_en_mirror():
    for label, kw in _anchors().items():
        assert kw in EN, (label, kw)
        assert not re.search(r"[\u4e00-\u9fff]", EN[kw]), label
