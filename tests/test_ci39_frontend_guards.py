"""ci39-frontend exact locks: CI 52386924130 frontend shard.

Shape unchanged: b152 aria-invalid !important replaced by
specificity (author !important back to exact 10), ease keywords
tokenized (jc-idle-bob/jc-offline-pulse var(--ease-in-out),
jc-drop-in var(--ease-out)), transitions carry var(--ease-out),
line-height literals 1.4/1.6 merged to lh near tiers per
beauty5 batch28 mapping, sw.js rebuilt (build:sw) so precache
revisions match shell hashes, visual baseline follows CI
artifact 18087873987 (REGISTER.md ci39 entry).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
MIRROR = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def test_ci39_author_important_exact_10():
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("!important") == 10
    assert INDEX == MIRROR


def test_ci39_specificity_and_tokens_exact():
    for needle in (
        'html body [aria-invalid="true"][aria-invalid="true"]'
        "{border-color:var(--red);",
        "animation:jc-idle-bob 2.4s var(--ease-in-out) infinite",
        "animation:jc-offline-pulse 2s var(--ease-in-out) infinite",
        "animation:jc-drop-in .16s var(--ease-out)",
        "transition:opacity .16s var(--ease-out),"
        "display .16s var(--ease-out) allow-discrete",
        "transition:opacity .15s var(--ease-out)",
        ".jc-table thead th{transition:background "
        "var(--dur-fast) var(--ease-out)}",
    ):
        assert needle in INDEX, needle
    assert INDEX.count(
        "animation:jc-offline-pulse 2s var(--ease-in-out) infinite") == 2
    assert "line-height:1.4" not in INDEX
    assert "line-height:1.6" not in INDEX
