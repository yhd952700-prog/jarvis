"""Selfdev-b frontend: date/time, bytes and number formatting have one
authority (host JarvisFormat on platform Intl). Hand-rolled padStart
concatenation and the three byte formatters are deleted, islands carry
no local formatters and consume the existing bridge channel."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
AUTHOR = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
    HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
FILES = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
    encoding="utf-8")
USAGE = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(
    encoding="utf-8")


def test_intl_single_authority():
    assert AUTHOR.count("window.JarvisFormat={") == 1
    for term in ("new Intl.DateTimeFormat(", "new Intl.NumberFormat(",
                 "formatTime(v)", "formatDateTime(v)",
                 "formatNumber(n)", "formatBytes(n,compact)"):
        assert term in AUTHOR, term
    # Cached formatter instances, not per-call construction in helpers.
    assert AUTHOR.count("new Intl.DateTimeFormat(") == 2
    assert AUTHOR.count("new Intl.NumberFormat(") == 2


def test_handrolled_formatters_deleted():
    for term in ("function _fmtBytes", "function sizeLabel",
                 "function trashTimeLabel",
                 'String(d.getHours()).padStart(2, "0")',
                 'String(d.getHours()).padStart(2,"0")',
                 "function p(n){return (n<10?"):
        assert term not in AUTHOR, term
        assert term not in FILES, term
    assert "toLocaleString" not in FILES
    assert "toLocaleString" not in USAGE
    assert 'const num = (n: number)' not in USAGE


def test_islands_consume_bridge_channel():
    assert "formatBytes(size: number | null): string;" in FILES
    assert "formatDateTime(epoch: number | null): string;" in FILES
    assert FILES.count("bridge.formatBytes(") >= 4
    assert FILES.count("bridge.formatDateTime(") >= 1
    assert "formatNumber(n: number): string;" in USAGE
    assert USAGE.count("bridge.formatNumber(") >= 8
    # Host side of both bridges delegates to the single authority.
    assert "formatNumber:function(n){return window.JarvisFormat" \
        ".formatNumber(n)}" in AUTHOR
    assert "window.JarvisFormat.formatBytes(n)" in AUTHOR
    assert "window.JarvisFormat.formatDateTime(v)" in AUTHOR


def test_counts_no_regression():
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 138  # b357/b358 panels +2
    assert AUTHOR.count("data-act") == 0
    assert AUTHOR.count("!important") == 10
