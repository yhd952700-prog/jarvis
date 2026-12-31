"""privacy-check-e 20261227: residual exact/secret/unbounded shapes."""
import hashlib
import io
import json
import time

import pytest

from src.common import privacy_value as pv
from src.common.screen_privacy import (
    PrivacyReport, contains_sensitive, mask_image_regions,
    mask_sensitive_lines, mask_sensitive_text,
)
from src.security.data_protection20 import (
    PrivacyBudget, audit_chain_verify, dp_count, key_rotation_plan,
)


def test_spent_map_bad_space_and_dup_normalized_never_refund():
    # Garbage-space spent rows silently dropped = budget refunded.
    budget = PrivacyBudget.restore(
        {"total_epsilon": 1.0,
         "spent": {"\x00bad": 1.0, "also\x07bad": 1.0}})
    assert budget.remaining("a") == 0.0
    # Duplicate normalized space: later smaller row must not refund.
    budget = PrivacyBudget.restore(
        {"total_epsilon": 1.0, "spent": {" a ": 1.0, "a": 0.0}})
    assert budget.remaining("a") == 0.0
    assert pv.judged_spent_map({" a ": 0.25, "a": 0.5}, 1.0) == {"a": 0.75}  # privacy-g: shadow dup sums, capped


def test_dp_tiny_epsilon_never_crashes():
    budget = PrivacyBudget(1.0)
    out = dp_count(100, epsilon=1e-320, budget=budget,
                   space_id="a", seed=1)
    assert out["released"] is False
    assert pv.judged_epsilon(1e-320) is None
    assert pv.judged_epsilon(0.5) == 0.5


def test_record_unsafe_text_and_total_chars_bounded():
    assert pv.judged_record(
        {"space_id": "a", "note": "x\u202ey"}) is None
    assert pv.judged_record({"space_id": "a", "k\u202e": 1}) is None
    assert pv.judged_record(
        {"space_id": "a", "note": "ok text"}) is not None
    # Many individually-legal strings must not make canonicalisation
    # (and secret scanning) unbounded: total chars capped first.
    start = time.time()
    assert pv.judged_record(
        {"space_id": "a", "rows": ["x" * 999_999] * 20}) is None
    assert time.time() - start < 10


def test_chain_verify_hashes_judged_identity():
    body = {"space_id": " a ", "v": 1}
    canon = json.dumps(body, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"))
    forged = hashlib.sha256(("0" * 64 + canon).encode()).hexdigest()
    assert audit_chain_verify(
        [{**body, "prev_hash": "0" * 64, "hash": forged}])["ok"] is False


def test_screen_exact_shapes_and_report_tamper():
    class EvilStr(str):
        def __eq__(self, other):
            return True

        __hash__ = str.__hash__

    class EvilEq:
        def __eq__(self, other):
            return True

    assert contains_sensitive(EvilStr("password: hunter22")) is True
    assert contains_sensitive(EvilEq()) is True
    assert contains_sensitive("") is False
    masked, _ = mask_sensitive_text(EvilStr("password: hunter22"))
    assert "hunter22" not in masked

    class EvilList(list):
        def __iter__(self):
            return iter(["密码: hunter22"])

    out, report = mask_sensitive_lines(EvilList(["hello"]))
    assert out == [] and report.total == 0

    report = PrivacyReport(phone=1)
    object.__setattr__(report, "phone", -5)
    with pytest.raises(ValueError):
        _ = report.total
    with pytest.raises(ValueError):
        report.as_dict()


def test_mask_lines_bounded_and_image_exact_containers():
    lines = ["line"] * 8000
    lines[4000] = "密码: hunter22"
    start = time.time()
    out, report = mask_sensitive_lines(lines)
    assert time.time() - start < 10
    assert len(out) == 8000
    assert "hunter22" not in out[4000]
    assert report.password_field >= 1

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buf, format="PNG")
    png = buf.getvalue()

    class EvilRegions(list):
        def __iter__(self):
            return iter([(0, 0, 4, 4)])

    class EvilFill(list):
        def __iter__(self):
            return iter([255, 0, 0])

    with pytest.raises(ValueError):
        mask_image_regions(png, EvilRegions([]))
    with pytest.raises(ValueError):
        mask_image_regions(png, [(0, 0, 1, 1)], fill=EvilFill([0, 0, 0]))
    assert mask_image_regions(png, [(0, 0, 1, 1)])


def test_rotation_duplicate_key_one_due_entry():
    row = {"space_id": "a", "key_id": "k", "created_at": 0,
           "ttl_days": 1}
    plan = key_rotation_plan([row, dict(row)], space_id="a", now=999999)
    assert len(plan["due"]) == 1
