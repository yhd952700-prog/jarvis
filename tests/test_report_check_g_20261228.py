"""report-check-g guards: namespace/alias identities, shadow
text, all-separator split secrets, verdict/summary consistency."""
from src.common.report_value import (
    clean_kpi_report_row, clean_seo_report_row,
    judged_report_cell, judged_report_verdict,
    judged_summary_agg, report_mapping, report_text,
    report_text_list)

TOK = "A" * 24


def test_identity_fields_refuse_second_identities():
    row = clean_kpi_report_row({
        "employee_name": "agent:alice",
        "agent_types": ["researcher", "human/bob", "CON",
                        "llama3:8b"],
        "agent_stats": {
            "alice": {"agent_type": "researcher",
                      "completed": 1, "failed": 0},
            "human/alice": {"agent_type": "researcher",
                            "completed": 9, "failed": 0},
            "alice:ads": {"agent_type": "researcher",
                          "completed": 9, "failed": 0},
            "alice%3aads": {"agent_type": "researcher",
                            "completed": 9, "failed": 0},
            "con.txt": {"agent_type": "researcher",
                        "completed": 9, "failed": 0},
        }})
    assert row["employee_name"] == ""
    assert row["agent_types"] == ["researcher", "llama3:8b"]
    assert list(row["agent_stats"]) == ["alice"]
    seo = clean_seo_report_row(
        {"id": "agent:alice", "space_id": "s1", "engine": "CON",
         "title": "T", "word_count": 1, "score": 50,
         "issues": []}, "s1")
    assert seo["id"] == "" and seo["engine"] == ""
    assert list(report_mapping(
        {"alice": 1, "agent:alice": 2, "alice.": 3,
         "null": 4})) == ["alice"]
    assert report_text_list(["alice", "agent:alice"]) == ["alice"]
    # Generic text keeps colon spellings that are not identities.
    assert report_text("llama3:8b") == "llama3:8b"
    assert report_text("read:docs") == "read:docs"
    assert report_text("café") == "café"


def test_shadow_text_and_all_separator_split_secrets():
    for bad in ("\u0301alice", "alice\u20d0", "alice\ue000",
                "alice\u0378", "alice\ufe20"):
        assert report_text(bad) == "", repr(bad)
        assert judged_report_cell(bad) == "", repr(bad)
    for sep in "@#+=~%._|/:":
        assert report_text(f"sk{sep}-{TOK}") == "", sep
        assert judged_report_cell(f"sk{sep}-{TOK}") == "", sep
    assert report_text(f"ghp@_{TOK}") == ""
    assert report_text("100% coverage") == "100% coverage"
    assert report_text("gpt-4.1") == "gpt-4.1"


def test_verdict_content_never_rides_unjudged():
    assert judged_report_verdict(
        {"action": "csv_prefixes",
         "prefixes": [True, 123]}) is None
    assert judged_report_verdict(
        {"action": "summary",
         "summary": {f"sk-{TOK}": "v"}}) is None
    assert judged_report_verdict(
        {"action": "summary", "source": f"sk-{TOK}",
         "summary": {"count": 1}}) is None
    ok = judged_report_verdict(
        {"action": "csv_prefixes", "prefixes": [True, False]})
    assert ok["prefixes"] == [True, False]


def test_summary_specials_must_agree():
    base = {"count": 2, "sum": {"value": 10},
            "avg": {"value": 5}, "min": {"value": 0},
            "max": {"value": 10}}
    assert judged_summary_agg(base, 2) is not None
    nan_avg = dict(base, avg={"special": "nan"})
    assert judged_summary_agg(nan_avg, 2) is None
    inf_sum = dict(base, sum={"special": "inf"})
    assert judged_summary_agg(inf_sum, 2) is None
    all_nan = {"count": 2, "sum": {"special": "nan"},
               "avg": {"special": "nan"},
               "min": {"special": "nan"},
               "max": {"special": "nan"}}
    agg = judged_summary_agg(all_nan, 2)
    assert agg is not None and agg["avg"] != agg["avg"]
