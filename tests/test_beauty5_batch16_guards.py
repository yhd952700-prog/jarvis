"""第五轮美化批16守卫：设置深搜全覆盖（每行标题可搜）+定位修复。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
USAGE = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))


def _anchors():
    return re.findall(
        r'\{ label: "([^"]+)", kw: "([^"]+)", group: "([^"]+)"'
        r'(?:, fold: "([^"]+)")?(?:, sel: \'([^\']+)\')? \}', SET)


def _titles():
    titles = []
    for pat in (r'<Line t="([^"]+)"', r'<SetRow label="([^"]+)"',
                r'\brow\("([^"]+)"', r'\bhead\("([^"]+)"',
                r'ActionPanel title="([^"]+)"',
                r'<div className="k">([^<]+)</div>'):
        titles += re.findall(pat, SET)
    m = re.search(r"const P35_ROWS.*?^};", SET, re.S | re.M)
    titles += re.findall(r'\["\w+", "([^"]+)"', m.group(0))
    titles += re.findall(r'<div className="k">([^<{]+)</div>', USAGE)
    return list(dict.fromkeys(titles))


def test_every_settings_title_is_searchable():
    hay = " ".join(a[0] + " " + a[1] for a in _anchors())
    missing = [t for t in _titles() if t not in hay]
    assert missing == [], missing


def test_anchor_keywords_have_en_mirror():
    anchors = _anchors()
    assert len(anchors) >= 21
    for _label, kw, *_rest in anchors:
        assert kw in EN, kw
        assert not re.search(r"[\u4e00-\u9fff]", EN[kw]), kw


def test_search_case_insensitive_multi_token_and_locators():
    assert "toLowerCase().split" in SET
    assert "toks.every" in SET
    # general group cards are .card, not .set-card: fallback must cover both
    assert '".set-card, .set-wrap .card"' in SET
    for sel in ("notify-input", "voice"):
        assert f'data-set-card="{sel}"' in SET
        assert f"[data-set-card=\"{sel}\"]" in SET
