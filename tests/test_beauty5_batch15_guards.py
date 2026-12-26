"""第五轮美化批15守卫：深搜锚点全折叠覆盖+折叠面在位+截断明示。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
USAGE = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json").read_text(encoding="utf-8"))

ANCHOR_FOLDS = ["pair", "pwa", "point", "system", "data", "advanced",
                "p35a", "p35b", "p35c", "p35d", "p35e", "p35f",
                "legacy", "export-claim"]


def test_deep_search_anchors_cover_every_settings_fold():
    for fold in ANCHOR_FOLDS:
        assert f'fold: "{fold}"' in SET, fold
    # every literal Fold id in settings is reachable from deep search
    fold_ids = set(re.findall(r'<Fold id="([^"]+)"', SET))
    fold_ids |= {"p35" + g for g in "abcd"}  # P35Card dynamic id
    fold_ids |= {"p35e", "p35f"}  # P35OpsFold literal ids
    assert fold_ids <= set(ANCHOR_FOLDS), fold_ids - set(ANCHOR_FOLDS)


def test_anchor_keywords_have_en_mirror():
    kws = re.findall(r'kw: "([^"]+)"', SET)
    assert len(kws) >= 19
    for kw in kws:
        assert kw in EN, kw


def test_daily_by_model_truncation_stated():
    assert "dailyByModel.slice(0, 7)" in USAGE
    assert "dailyByModel.length > 7" in USAGE
    assert "这里先显示 7 条" in USAGE
    assert "条，这里先显示 7 条。" in EN
