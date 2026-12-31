"""cluster33: evasion-view mirror audit (order/NFKC drift).

cluster32 pinned the shared tables equal, but the two evasion views
still differed in pipeline order: leak_scan NFKC-folded before the
spaced-label collapse while redaction only folded a fullwidth table
last, so a fullwidth spaced label and circled-letter label were
masked by neither redact_text nor leak_violations (only the export
scan caught them); conversely leak_scan never folded non-ASCII
decimal digits, and its NFKC broke the ligature label form redaction
already handled. Pin all three faces on those forms and benign prose
verbatim.
"""
from src.common.redaction import redact_text, leak_violations, REDACTION_VERSION
from src.common.leak_scan import scan_text, total_hits

V = "Ab3dEf7Gh9Jk2Mn5"


def test_compatibility_forms_seen_by_all_faces():
    forms = [
        " ".join("\uff50\uff41\uff53\uff53\uff57\uff4f\uff52\uff44")
        + f" = {V}",                                    # fullwidth spaced
        "\u24df\u24d0\u24e2\u24e2\u24e6\u24de\u24e1\u24d3=" + V,  # circled
        "pass\ufb02word=" + V,                          # ligature
    ]
    for s in forms:
        assert V not in redact_text(s), s
        assert leak_violations(s), s
        assert total_hits(scan_text(s)), s


def test_benign_compatibility_prose_verbatim():
    for s in ("全角标点：你好，世界！", "½ 杯水 x²", "①②③ 列表",
              "ｈｅｌｌｏ world", "密码学入门", "password manager guide"):
        assert redact_text(s) == s, s
        assert leak_violations(s) == [], s
        assert total_hits(scan_text(s)) == 0, s


def test_version_bumped_for_rescan():
    assert REDACTION_VERSION == "58"
