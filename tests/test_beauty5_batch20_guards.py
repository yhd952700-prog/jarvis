"""第五轮美化批20守卫：设置描述文案深搜。

批15锚点/16标题/17动作/18字段/19确认逐层已钉；本批补描述层：
Line d / SetRow+ActionPanel sub / P35 head-row 描述 / fallback 与
三元描述 / fold 与配对 small，全部入 SET_DESC 索引（守卫逐条解析
源码描述并钉在索引内，新增描述不入索引即红，防漂移）；P35_ROWS
目录描述运行时派生不硬抄。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))

SMALLS = [
    "通知、反馈、备份、治理与连接",  # batch B dedup: 例行已移工作页
    "白名单、自改审查、我的数据与连接表单",
    "开机动画与吉祥物动态",
    "手机扫码读出配对码，或手动输入",
    "还没连接后端，绑定先禁用；连接后在这里把已配对设备绑定到员工，设备断连或恢复只通知绑定员工。",
    "一次性配对码，约",
    "分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。",
]


def _catalog():
    m = re.search(r"const SET_DESC[^=]*= \{(.*?)\n\};", SET, re.S)
    assert m, "SET_DESC catalog missing"
    body = m.group(1)
    anchors = re.findall(r'"([^"]+)": \[', body)
    descs = re.findall(r'"([^"]+)"', body)
    return anchors, [d for d in descs if d not in anchors]


def _descriptions():
    # source descriptions outside the SET_DESC catalog itself
    src = re.sub(r"const SET_DESC[^=]*= \{.*?\n\};", "", SET, flags=re.S)
    found = []
    for pat in (r'<Line t="[^"]+" d="([^"]+)"', r'\bsub="([^"]+)"'):
        found += re.findall(pat, src)
    for m in re.finditer(r'\b(head|row)\("([^"]+)",\s*', src):
        rest = src[m.end():m.end() + 500]
        if m.group(1) == "head":
            mm = re.match(r'"([^"]+)"', rest)
            if mm:
                found.append(mm.group(1))
            continue
        cut = re.search(r',\s*(?:<|btn\(|viewBtn|inp\(|sec\()', rest)
        expr = rest[:cut.start()] if cut else rest
        found += re.findall(r'"([^"]+)"', expr)
    for m in re.finditer(r'd=\{([^}]{0,400})\}', src, re.S):
        found += re.findall(r'"([^"]+)"', m.group(1))
    return [d for d in found if re.search(r"[一-鿿]", d)]


def test_every_settings_description_is_indexed():
    anchors, catalog = _catalog()
    labels = re.findall(r'\{ label: "([^"]+)", kw: "', SET)
    assert set(anchors) <= set(labels), anchors
    descs = _descriptions() + SMALLS
    missing = sorted({d for d in descs if d not in catalog})
    assert missing == [], missing
    assert len(set(descs)) == 139  # ci19: +2 b46 boot-sound/away-lock descriptions  # ci16: +13 backend-all descriptions  # b18 settings-vs-backend: +7 account-setting descriptions, -1 blind-toggle row, exact-locked
    assert "SET_DESC[a.label]" in SET


def test_description_en_mirror():
    _anchors, catalog = _catalog()
    missing = [d for d in set(catalog) if d not in EN]
    assert missing == [], missing


def test_p35_catalog_descriptions_derived_at_runtime():
    assert "P35_ROWS" in SET.split("function setFieldKw")[1].split("function SettingsSearch")[0]
    rows = re.findall(r'\["[^"]+", "[^"]+", "([^"]+)"\]', SET)
    subs = re.findall(r'\{ title: "[^"]+", sub: "([^"]+)"', SET)
    assert len(rows) == 19 and len(subs) == 4  # batch B dedup removed connections/backup duplicate rows (21->19), exact-locked
    assert [d for d in rows + subs if d not in EN] == []
