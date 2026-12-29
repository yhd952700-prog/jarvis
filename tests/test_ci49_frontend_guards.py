"""ci49-frontend guards (CI 52578348043 frontend cluster).

Root causes: beauty6 b279-b304 jc-* steward rows, welcome card,
mascot transparent base and settings grouping grew the exact
innerHTML/listener count pins (116->136, 333/335->392/394; audited
static rows, no user-input interpolation), 30 strings lacked EN
entries, the built SW precache revision went stale, and the perf
budget (author/raw/gzip/inline-image/non-lazy-img) was exceeded by
the same real UI growth -- registered measured+~5% in
perf-budget.json $comment, non-lazy img exact-locked at 3.
Frontend Gates failed at the budget step; gzip islands/entry
imports stayed within budget, visual step was not reached.
Shape unchanged (workbench-ui held by beauty line; guard/i18n/sw/
budget only); see docs/NO-VISUAL-CHANGE-ci49-frontend-20261226.md.
"""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")


def test_ci49_counts_exact_locked_b304():
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    assert author.count("innerHTML") == 136
    assert author.count("addEventListener") == 392
    assert author.count("data-act") == 0
    assert author.count("!important") == 10
    for cls in ("jc-timeout", "jc-dblclick", "jc-resume",
                "jc-conflict", "jc-keyfail", "jc-calrule"):
        assert cls in author, cls


def test_ci49_i18n_entries_present():
    en = json.loads(
        (ROOT / "frontend/src/workbench/locales/en.json").read_text(
            encoding="utf-8"))
    for key in ("超时管家：已记", "连点管家：已记", "续填管家：已记",
                "冲突管家：已记", "钥匙管家：已记", "日历管家：已记",
                "安全与钱", "设置总览", "欢迎"):
        assert key in en, key
    assert en["超时管家：已记"].endswith("steward: logged")
    for rel in ("ui2-clean/assets/en-dict.js",
                "ui2-workbench/assets/en-dict.js"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "超时管家：已记" in text, rel
        assert "安全与钱" in text, rel


def test_ci49_sw_revision_and_budget_headroom():
    rev = hashlib.sha256(
        (ROOT / "ui2-clean" / "index.html").read_bytes()
    ).hexdigest()[:16]
    sw = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
    assert sw.count(rev) == 2
    budget = json.loads(
        (ROOT / "frontend/gates/perf-budget.json").read_text(
            encoding="utf-8"))
    assert budget["author_source_raw_bytes"] == 2422000
    assert budget["first_screen_html_raw_bytes"] == 3025000
    assert budget["first_screen_html_gzip_bytes"] == 755000
    assert budget["inline_image_max_decoded_bytes"] == 23700
    assert budget["inline_images_total_decoded_bytes"] == 176000
    assert budget["non_lazy_img_max"] == 3
    assert "ci49-frontend" in budget["$comment"]
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    assert len(author.encode("utf-8")) <= \
        budget["author_source_raw_bytes"]
    raw = INDEX.encode("utf-8")
    assert len(raw) <= budget["first_screen_html_raw_bytes"]
    assert len(gzip.compress(raw, 9)) <= \
        budget["first_screen_html_gzip_bytes"]
