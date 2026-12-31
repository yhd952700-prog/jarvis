"""report-check-i guards: encoded secret text, identity
injection/invisible shadow spellings, markdown autolink/HTML,
summary impossible bounds, verdict summary consistency."""
from src.common import report_value as R

TOK = "abcdefghijklmnop"


def test_encoded_secret_never_rides_report_text():
    for bad in (f"&#115;k-{TOK}", f"&#x73;k-{TOK}",
                f"%73k-{TOK}", f"s%6b-{TOK}",
                f"&%23115;k-{TOK}"):
        assert R.report_text(bad) == "", bad
        assert R.judged_report_cell(bad) == "", bad
        assert R.judged_report_title(bad) == "", bad
    # Ordinary percent / entity prose keeps.
    assert R.report_text("100% coverage") == "100% coverage"
    assert R.report_text("fish &amp; chips") == "fish &amp; chips"


def test_identity_injection_and_invisible_shadow_refused():
    bad = ["alice;bob", "alice|bob", "alice<bob", "alice>bob",
           "alice?x=1", "alice#frag", "alice,bob",
           "alice\ufe0f", "alice\u034f", "alice\ufe00"]
    assert R.report_text_list(["alice", *bad]) == ["alice"]
    # Legit email / dotted / colon / accented identities keep.
    assert R.report_text_list(
        ["alice@example.com", "memory.search", "llama3:8b",
         "café ★"]) == ["alice@example.com", "memory.search",
                         "llama3:8b", "café ★"]


def test_markdown_autolink_and_raw_html_escaped():
    from src.data_ops.report_render import _markdown
    content = _markdown(
        "<https://evil.example/x>",
        [{"name": "<script>alert(1)</script>",
          "note": "a & b <3"}],
        ["name", "note"])
    assert "\\<https://evil.example" in content
    assert "| <script>" not in content
    assert "\\<script\\>" in content
    plain = _markdown("Report", [{"name": "alice"}], ["name"])
    assert "| alice |" in plain


def test_summary_impossible_bounds_refused():
    def fact(v):
        return {"value": v}

    # count=2, min=0, max=100: sum can only be 100.
    assert R.judged_summary_agg(
        {"count": 2, "sum": fact(150), "avg": fact(75),
         "min": fact(0), "max": fact(100)}, 2) is None
    assert R.judged_summary_agg(
        {"count": 2, "sum": fact(100), "avg": fact(50),
         "min": fact(0), "max": fact(100)}, 2) is not None
    # count=3, min=0, max=100: sum is at most 200.
    assert R.judged_summary_agg(
        {"count": 3, "sum": fact(290), "avg": fact(290 / 3),
         "min": fact(0), "max": fact(100)}, 3) is None
    assert R.judged_summary_agg(
        {"count": 3, "sum": fact(150), "avg": fact(50),
         "min": fact(0), "max": fact(100)}, 3) is not None


def test_verdict_summary_must_agree_with_itself():
    def fact(v):
        return {"kind": "float", "value": v}

    # min above max / count=1 four different numbers.
    assert R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 1, "sum": fact(5), "avg": fact(9),
            "min": fact(20), "max": fact(3)}}) is None
    # NaN avg beside finite sum/min/max.
    assert R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 2, "sum": fact(5),
            "avg": {"kind": "float", "special": "nan"},
            "min": fact(0), "max": fact(5)}}) is None
    # Impossible bounds ride the verdict face too.
    assert R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 2, "sum": fact(150), "avg": fact(75),
            "min": fact(0), "max": fact(100)}}) is None
    ok = R.judged_report_verdict(
        {"action": "summary", "summary": {
            "count": 2, "sum": fact(100), "avg": fact(50),
            "min": fact(0), "max": fact(100)}})
    assert ok is not None and ok["summary"]["count"] == 2
