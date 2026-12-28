"""ci27-frontend exact locks: CI 52201837018 frontend shard.

Shape unchanged: beauty6 b106-b111 literal px tokenized at exact
values, added !important replaced by specificity (or dropped where
superseded / already winning), author !important back to exact 10.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def test_ci27_author_important_exact_10():
    author = INDEX.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        INDEX.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("!important") == 10


def test_ci27_tokenized_literals_exact():
    for needle in (
        "padding-right:calc(var(--sp-10) + var(--sp-6))",
        "font-size:calc(var(--fs-24) + var(--sp-1))",
        "gap:var(--sp-10);justify-content:center",
        "padding:calc(var(--sp-3) + var(--spx-2))",
        "column-gap:var(--sp-3)",
    ):
        assert needle in INDEX, needle


def test_ci27_specificity_replaces_important():
    for needle in (
        "html body.no-emp:not(.mobile):has(#phone) "
        ".roster-empty-note.roster-empty-note.roster-empty-note"
        "{min-height:656px}",
        "body.mobile .roster-empty-note.roster-empty-note"
        "{min-height:calc(100dvh - 190px);",
        ".roster-empty-note.roster-empty-note "
        ".roster-empty-brand.roster-empty-brand{display:none}",
        ".jc-cal .fc-view-harness,"
        ".jc-cal .fc-scrollgrid-sync-table{height:auto}",
    ):
        assert needle in INDEX, needle
