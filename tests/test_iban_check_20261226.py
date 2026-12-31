"""iban-check guards: docs/IBAN-CHECK-20261226.md"""
from src.common.redaction import pii_violations, redact_pii_obj, redact_pii_text
from src.common.screen_privacy import contains_sensitive, mask_sensitive_text
from src.knowledge import pii as kp

VALID = [
    "DE89370400440532013000",
    "DE89 3704 0044 0532 0130 00",
    "de89370400440532013000",
    "De89 3704 0044 0532 0130 00",
    "DE89-3704-0044-0532-0130-00",
    "DE89.3704.0044.0532.0130.00",
    "DE89\t3704\t0044\t0532\t0130\t00",
    "gb29nwbk60161331926819",
    "GB29 NWBK 6016 1331 9268 19",
    "ＤＥ８９３７０４００４４０５３２０１３０００",
    "NO9386011117947",
]


def test_iban_shapes_masked_all_surfaces():
    for raw in VALID:
        out = redact_pii_text(f"pay {raw} end")
        assert "3704" not in out and "6016" not in out, raw
        assert pii_violations(raw), raw
        assert pii_violations(out) == [], raw
        masked, report = mask_sensitive_text(f"pay {raw} end")
        assert report.iban == 1, raw
        assert "3704" not in masked and "6016" not in masked, raw
        assert contains_sensitive(raw), raw
        kout = kp.redact_text(f"pay {raw} end")
        assert "3704" not in kout and "6016" not in kout, raw
        assert "DE89" not in kout and "de89" not in kout, raw


def test_iban_invalid_checksum_bare_not_masked():
    raw = "ref DE88 3704 0044 0532 0130 00 end"
    assert "DE88" in redact_pii_text(raw)
    assert pii_violations(raw) == []
    _, report = mask_sensitive_text(raw)
    assert report.iban == 0


def test_iban_labelled_and_structured_masked():
    for raw in ("IBAN: DE00370400440532013000",
                "IBAN号：de89-3704-0044-0532-0130-00"):
        out = redact_pii_text(raw)
        assert "3704" not in out, raw
        assert pii_violations(raw), raw
    out = redact_pii_obj({
        "iban": "DE00370400440532013000",
        "bank_iban": "de89-3704-0044-0532-0130-00",
        "note": "de89370400440532013000",
    })
    assert "3704" not in str(out)


def test_screen_privacy_non_text_not_str_ified():
    masked, report = mask_sensitive_text(["DE89370400440532013000"])
    assert masked == "" and report.total == 0
    # screen-check 同轮：不可扫描读有（contains_secret 口径），不静默放行
    assert contains_sensitive(["DE89370400440532013000"]) is True
    assert contains_sensitive(None) is False
