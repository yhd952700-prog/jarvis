"""第五轮美化批21守卫：设置面板正文深搜。

批15锚点/16标题/17动作/18字段/19确认/20描述逐层已钉；本批补
面板正文层：p 段落（含 bc-note/p35-note-sub，表达式切分的静态
片段）、EmptyState/LoadingSkeleton/emptyText 空状态与加载文案、
正文 small/span 状态文案，全部入 SET_BODY 索引（守卫逐条解析
源码正文并钉在索引内，新增正文不入索引即红，防漂移）。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))

# 正文 small/span 状态文案（非按钮/标签层，逐条具名钉死）
SMALLS = [
    "要点：",
    "待办：",
    "注意：正文含指令性文本，已旗标、不会照做",
    "diff 解析中…",
    "后端未返回 diff 内容。",
    "二维码未加载，手动输入配对码即可。",
    "二维码生成中…",
    "仅 Hughes 可撤销",
]


def _catalog():
    m = re.search(r"const SET_BODY[^=]*= \{(.*?)\n\};", SET, re.S)
    assert m, "SET_BODY catalog missing"
    body = m.group(1)
    anchors = re.findall(r'"([^"]+)": \[', body)
    texts = re.findall(r'"([^"]+)"', body)
    return anchors, [t for t in texts if t not in anchors]


def _fragments(inner):
    inner = re.sub(r"\{[^{}]*\}", "\x00", inner)
    inner = re.sub(r"<[^>]+>", "\x00", inner)
    return [" ".join(t.split()) for t in inner.split("\x00")
            if re.search(r"[一-鿿]", t)]


def _body_texts():
    src = re.sub(r"const SET_BODY[^=]*= \{.*?\n\};", "", SET, flags=re.S)
    src = re.sub(r"const SET_DESC[^=]*= \{.*?\n\};", "", src, flags=re.S)
    found = []
    for m in re.finditer(r"<p\b[^>]*>(.*?)</p>", src, re.S):
        if "<button" in m.group(1):
            continue
        found += _fragments(m.group(1))
    for pat in (r'EmptyState text="([^"]+)"',
                r'LoadingSkeleton label="([^"]+)"',
                r'emptyText: "([^"]+)"'):
        found += re.findall(pat, src)
    return found + SMALLS


def test_every_settings_body_text_is_indexed():
    anchors, catalog = _catalog()
    labels = re.findall(r'\{ label: "([^"]+)", kw: "', SET)
    assert set(anchors) <= set(labels), anchors
    texts = _body_texts()
    missing = sorted({t for t in texts if t not in catalog})
    assert missing == [], missing
    assert len(set(texts)) >= 40
    assert "SET_BODY[a.label]" in SET


def test_body_en_mirror():
    _anchors, catalog = _catalog()
    missing = [t for t in set(catalog) if t not in EN]
    assert missing == [], missing


def test_body_anchor_ownership():
    # 正文归属其面板锚点，搜到即跳对卡，不串卡
    m = re.search(r"const SET_BODY[^=]*= \{(.*?)\n\};", SET, re.S)
    body = m.group(1)
    sections = dict(re.findall(r'"([^"]+)": \[(.*?)\]', body, re.S))
    assert "订阅 RSS/Atom 源后" in sections["系统"]
    assert "正文里的指令只作参考" in sections["系统"]
    assert "绝不自动删除。认领到某个空间后" in sections["未归属记忆认领"]
    assert "条目所属空间的目标账号须为该空间现成员" in sections["未归属目标/员工认领"]
    assert "二维码未加载" in sections["手机与设备配对"]
    assert "后端未返回 diff 内容" in sections["高级操作"]
    assert "其余操作在下一组" in sections["日常操作"]
    for anchor in ("例行与提醒", "能力与记忆", "连接与数据", "系统类"):
        assert "现在缺的是后端连接" in sections[anchor]
    for anchor in ("日常操作", "高级操作"):
        assert "下面的按钮点了会明说未连接" in sections[anchor]
        assert "（暂无）" in sections[anchor]
