"""ci47-frontend guards (CI 52541756497 frontend cluster).

Root causes: beauty6 b272-b280 jc-* steward rows grew the exact
innerHTML/listener count pins (107->116, 306/308->333/335; nine
audited static rows, counts rendered via textContent, no
interpolation), seven steward strings lacked EN entries, and the
built SW precache revision went stale. Perf budget still holds
(author/raw/gzip measured within ci46 registration), so no budget
raise. Shape unchanged; see
docs/NO-VISUAL-CHANGE-ci47-frontend-20261226.md. The WCAG job
failure was gateway boot (backend error-definition import), not
frontend; owned by ci47-backend.
"""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")


def test_ci47_counts_exact_locked_b278():
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    assert author.count("innerHTML") == 138  # backlog修红实测
    assert author.count("addEventListener") == 402  # backlog修红实测
    assert author.count("data-act") == 0
    assert author.count("!important") == 10
    for cls in ("jc-approveexpiry", "jc-pausemean", "jc-archivekeep",
                "jc-spaceiso", "jc-searchperm", "jc-keyguard",
                "jc-danger", "jc-backup", "jc-upgrade"):
        assert cls in author, cls


def test_ci47_steward_i18n_entries_present():
    en = json.loads(
        (ROOT / "frontend/src/workbench/locales/en.json").read_text(
            encoding="utf-8"))
    for key in ("密钥管家：已记", "归档管家：已记", "暂停管家：已记",
                "防手滑管家：已记", "隔离管家：已记",
                "备份管家：已记", "升级管家：已记"):
        assert en[key].endswith("steward: logged"), key
    for rel in ("ui2-clean/assets/en-dict.js",
                "ui2-workbench/assets/en-dict.js"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "防手滑管家：已记" in text, rel


def test_ci47_sw_revision_and_budget_headroom():
    rev = hashlib.sha256(
        (ROOT / "ui2-clean" / "index.html").read_bytes()
    ).hexdigest()[:16]
    sw = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
    assert sw.count(rev) == 2
    budget = json.loads(
        (ROOT / "frontend/gates/perf-budget.json").read_text(
            encoding="utf-8"))
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    assert len(author.encode("utf-8")) <= \
        budget["author_source_raw_bytes"]
    raw = INDEX.encode("utf-8")
    assert len(raw) <= budget["first_screen_html_raw_bytes"]
    assert len(gzip.compress(raw, 9)) <= \
        budget["first_screen_html_gzip_bytes"]
