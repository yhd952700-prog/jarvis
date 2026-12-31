"""global29 shard D: English full-coverage continuation guard.

The dictionary (locales/en.json, Chinese source strings as keys) must
carry parameterized entries for dynamic sentences ({{vN}} placeholders
preserved verbatim in the English value, so the engine can fill values
via i18next interpolation instead of concatenating Chinese), fragment
keys for prefix/suffix composition, and no CJK left in any value.
i18n.ts must keep the three-tier matcher (exact -> pattern -> fragment)
wired to the lazy dictionary load.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "frontend/src/workbench/locales/en.json"
I18N = ROOT / "frontend/src/workbench/i18n.ts"
CJK = re.compile(r"[\u4e00-\u9fff]")


def _en():
    return json.loads(EN.read_text(encoding="utf-8"))


def test_dictionary_scale_and_no_cjk_values():
    en = _en()
    assert len(en) >= 4303
    assert [k for k, v in en.items() if CJK.search(v)] == []


def test_parameterized_entries_preserve_placeholders():
    en = _en()
    patterns = {k: v for k, v in en.items() if "{{" in k}
    assert len(patterns) >= 29
    for key, value in patterns.items():
        assert sorted(re.findall(r"\{\{v\d+\}\}", key)) == sorted(
            re.findall(r"\{\{v\d+\}\}", value)), key
        assert CJK.search(key), key


def test_fragment_keys_for_dynamic_composition():
    en = _en()
    prefix = [k for k in en if len(k) >= 2 and re.search(r"[：「（(:]$", k)]
    suffix = [k for k in en if len(k) >= 2 and re.match(r"[」）。，；、)]", k)]
    assert len(prefix) >= 300
    assert len(suffix) >= 200


def test_engine_three_tier_matcher_wired():
    src = I18N.read_text(encoding="utf-8")
    assert "buildIndexes(mod.dict)" in src
    assert "translateTrimmed" in src
    assert "prefixFrags" in src and "suffixFrags" in src
    assert "patterns" in src
    # User content zones stay untranslated.
    assert "data-no-i18n" in src and ".ic-msg" in src
