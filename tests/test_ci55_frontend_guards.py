"""ci55-frontend guards (CI 52690274909 frontend cluster).

Root: beauty b332 reintroduced a mobile jcAppsPop
``left:12px!important`` after ci52 removed the desktop twin by
moving anchoring into JS, pushing author !important 10 -> 11 and
cascading ~38 exact-count guards. Fix is the same root move:
JS sets mobile left=12, CSS keeps only the width, no !important.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _author():
    s = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
    return s, s.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        s.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]


def test_ci55_author_important_exact_10():
    _, author = _author()
    assert author.count("!important") == 10


def test_ci55_mobile_apps_pop_anchor_in_js_not_important():
    s, _ = _author()
    assert "body.mobile #jcAppsPop{width:calc(100vw - 24px)}" in s
    assert "left:12px!important" not in s
    assert 'appsPop.style.left=Math.max(12,r.right-appsPop.offsetWidth)+"px"' in s  # ci-cluster12 右缘对齐, 仍JS锚定无!important


def test_ci55_sw_revision_matches_index():
    import hashlib
    rev = hashlib.sha256(
        (ROOT / "ui2-clean" / "index.html").read_bytes()
    ).hexdigest()[:16]
    sw = (ROOT / "ui2-workbench" / "sw.js").read_text(encoding="utf-8")
    assert sw.count(rev) == 2
