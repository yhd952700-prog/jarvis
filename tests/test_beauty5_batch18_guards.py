"""第五轮美化批18守卫：设置三层字段深搜（ActionPanel 字段标签+选项可搜）。

字段词不硬抄进锚点 kw（会漂移），运行时从动作目录单源派生；
本守卫钉住派生接线与字段总量，目录新增字段自动入搜。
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


def _fields(fname, arr):
    src = (ROOT / fname).read_text(encoding="utf-8")
    body = re.search(r"const " + arr + r"[^=]*= \[(.*?)\n\];", src, re.S).group(1)
    labels = re.findall(r'\{"k": "[^"]+", "label": "([^"]+)"', body)
    options = [o for grp in re.findall(r'"options": \[([^\]]+)\]', body)
               for o in re.findall(r'"([^"]+)"', grp)]
    return labels, options


def test_field_kw_derived_from_every_settings_panel():
    # derivation helper reads field labels + options from the catalogs
    assert "setFieldKw" in SET
    assert "f.label" in SET and "f.options" in SET
    for _fname, arr, anchor in PANELS:
        assert re.search(r'"' + anchor + r'":\s*\[[^\]]*' + arr, SET), arr
    # search hay includes the derived field words
    assert "setFieldKw(a.label)" in SET


def test_settings_field_labels_exist_and_have_en_mirror():
    total = 0
    for fname, arr, _anchor in PANELS:
        labels, _options = _fields(fname, arr)
        total += len(labels)
        missing = [t for t in set(labels) if t not in EN]
        assert missing == [], (arr, missing)
    assert total >= 111
