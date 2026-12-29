"""job-check-g guards: synonym secret / PII text, status variant
vocabulary, snapshot messages shape, exact record keys, leet stub."""
import hashlib
import json

import pytest

from src.common.job_value import (
    clean_job_row, exam_report_or_none, job_snapshot_or_none,
    job_status_or_none, job_stub_named, job_text_or_none,
    judged_job_record,
)

BASE = {"job_id": "job-1", "channel": "openai", "base_model": "gpt-4",
        "dataset_version": "v1", "dataset_sha256": "a" * 64,
        "dataset_count": 3, "estimated_cost_usd": 1.0,
        "status": "succeeded", "output_model": "ft-1",
        "is_stub": False, "created_at": 1700000000}


def _snap(lines, **extra):
    jsonl = "\n".join(lines)
    snap = {"version": "v1",
            "sha256": hashlib.sha256(jsonl.encode()).hexdigest(),
            "count": len(lines), "jsonl": jsonl}
    snap.update(extra)
    return snap


def _line(messages, **extra):
    item = {"messages": messages}
    item.update(extra)
    return json.dumps(item)


GOOD = _line([{"role": "user", "content": "hi"},
              {"role": "assistant", "content": "hello"}])


def test_synonym_secret_and_pii_text_refused():
    for text in ("magic_link abcdefghij123456",
                 "invite_code abcdefghij123456",
                 "reset_code abcdefghij123456",
                 "verification_code 123456",
                 "身份证号：110101199001011234"):
        assert job_text_or_none(text) is None, text
    assert job_text_or_none("password manager") == "password manager"
    assert job_text_or_none("token count is 3") == "token count is 3"
    row = dict(BASE, output_model="magic_link abcdefghij123456")
    assert clean_job_row(row)["output_model"] == ""


def test_status_variant_wrapped_leet_reads_true_word():
    for raw in ("succeeded。", "[succeeded]", "«succeeded»",
                "succ33d3d", "5ucceeded", "succeeded•"):
        assert job_status_or_none(raw) == "succeeded", raw
    assert job_status_or_none("garbage") is None
    row = dict(BASE, status="succ33d3d")
    assert clean_job_row(row)["status"] == "succeeded"


def test_snapshot_messages_shape_judged():
    assert job_snapshot_or_none(_snap([GOOD])) is not None
    bad = [
        _line([]),
        _line([{"role": "user", "content": ""},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "user", "content": "   "},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "hacker", "content": "hi"},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "user", "content": "hi"}]),
        _line([{"role": "assistant", "content": "hi"}]),
        _line([{"role": "user", "content": "hi", "name": "alice"},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "user", "content": "hi"},
               {"role": "assistant", "content": "x"}], error="boom"),
        _line([{"role": "user",
                "content": "magic_link abcdefghij123456"},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "user",
                "content": "身份证号：110101199001011234"},
               {"role": "assistant", "content": "x"}]),
        _line([{"role": "user", "content": "hi\ufff9there"},
               {"role": "assistant", "content": "x"}]),
    ]
    for line in bad:
        assert job_snapshot_or_none(_snap([line])) is None, line


def test_record_exact_keys_and_leet_stub():
    for key in ("error", "note", "api_key"):
        with pytest.raises(ValueError):
            judged_job_record(dict(BASE, **{key: "x"}))
    assert job_stub_named("5tub-student") is True
    assert job_stub_named("stubx") is False
    with pytest.raises(ValueError):
        judged_job_record(dict(BASE, output_model="5tub-student"))


def test_exam_encoded_phase_and_secret_question():
    report = {"passed": True, "status": "evaluated", "phase": "S3-4",
              "total": 1, "student_pass_rate": 1.0,
              "teacher_pass_rate": 1.0, "student_cost_per_item": 0.1,
              "teacher_cost_per_item": 0.2, "student_cheaper": True,
              "results": [{"question": "alpha?",
                           "student_passed": True,
                           "teacher_passed": True}]}
    assert exam_report_or_none(report) is not None
    assert exam_report_or_none(dict(report, phase="S3=2D4")) is not None
    assert exam_report_or_none(dict(report, status="3valuat3d")) \
        is not None
    secret = dict(report, results=[{
        "question": "magic_link abcdefghij123456?",
        "student_passed": True, "teacher_passed": True}])
    assert exam_report_or_none(secret) is None
