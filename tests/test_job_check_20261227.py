"""job-check guards: finetune job shapes fail-closed."""
import hashlib
import math

import pytest

from src.ai import distill_finetune as ft

S = {"api_key": "SECRET123"}
_JSONL = '{"messages":[{"role":"user","content":"q"},{"role":"assistant","content":"a"}]}\n'
SNAP = {"version": "ds-1",
        "sha256": hashlib.sha256(_JSONL.encode()).hexdigest(),
        "count": 1, "jsonl": _JSONL}


def _store(tmp_path):
    return ft.FineTuneJobStore(str(tmp_path / "j.db"))


def test_channel_false_strings_never_available(monkeypatch):
    monkeypatch.setitem(ft.CHANNEL_VERIFICATIONS, "deepseek", {
        "finetuning_offered": "false", "available_to_us": "false",
        "terms_ok_for_teacher_outputs": True,
        "checked_on": S, "note": S})
    ch = ft.FineTuneChannel()
    ch.name = "deepseek"
    ch.configured = "false"
    ok, reason = ch.is_available()
    assert ok is False
    assert "SECRET123" not in reason
    ch2 = ft.FineTuneChannel()
    ch2.name = S
    ok, reason = ch2.is_available()
    assert ok is False and "SECRET123" not in reason


def test_allow_stub_false_string_refused(tmp_path):
    svc = ft.FineTuneService(_store(tmp_path))
    for bad in ("false", 1, S, None):
        out = svc.submit_job(ft.StubChannel(), dict(SNAP), allow_stub=bad)
        assert out["submitted"] is False
    out = svc.submit_job(ft.StubChannel(), dict(SNAP), allow_stub=True)
    assert out["submitted"] is True and out["job"]["is_stub"] is True


def test_record_garbage_refused_neutral(tmp_path):
    st = _store(tmp_path)
    bad_jobs = [
        {}, S, {"job_id": S, "channel": "stub"},
        {"job_id": "j1", "channel": S},
        {"job_id": "j1", "channel": "x" * 100000},
        {"job_id": "j1", "channel": "stub", "is_stub": "false"},
        {"job_id": "j1", "channel": "stub", "dataset_count": -5},
        {"job_id": "j1", "channel": "stub", "dataset_count": True},
        {"job_id": "j1", "channel": "stub", "estimated_cost_usd": -1},
        {"job_id": "j1", "channel": "stub",
         "estimated_cost_usd": float("nan")},
        {"job_id": "j1", "channel": "stub", "created_at": float("inf")},
        {"job_id": "j1", "channel": "stub", "base_model": S},
    ]
    for job in bad_jobs:
        with pytest.raises(ValueError) as ei:
            st.record(job)
        assert "SECRET123" not in str(ei.value)
    assert st.list_jobs() == []
    good = st.record({"job_id": "j1", "channel": "stub", "is_stub": True,
                      "dataset_count": 2, "estimated_cost_usd": 0.0,
                      "status": "submitted"})
    assert good["is_stub"] is True
    assert st.get("j1")["dataset_count"] == 2
    assert st.get(S) is None


def test_tampered_row_cleaned_on_read(tmp_path):
    st = _store(tmp_path)
    st._conn.execute(
        "INSERT INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        ("j3", repr(S), "m", "v", "h", "notint", "nantext",
         "succeeded", "out", "false", "inftext"))
    st._conn.execute(
        "INSERT INTO finetune_jobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (S.__repr__(), "stub", "", "", "", 0, None, "", "", 0, 1.0))
    st._conn.commit()
    row = st.get("j3")
    assert row["is_stub"] is False
    assert row["dataset_count"] == 0
    assert row["estimated_cost_usd"] is None
    assert row["created_at"] == 0.0
    assert "SECRET123" not in repr(row)
    assert all("SECRET123" not in repr(r) for r in st.list_jobs())


def test_submit_garbage_channel_and_snapshot_no_orphan(tmp_path):
    st = _store(tmp_path)
    svc = ft.FineTuneService(st)
    assert svc.submit_job(object(), dict(SNAP))["submitted"] is False

    class Fake:
        is_stub = False
        name = S
        configured = True

        def is_available(self):
            return ("false", S)

        def price_per_1k_tokens(self):
            return 0.0

        def submit(self, snapshot, *, base_model, epochs):
            raise AssertionError("must not submit")

    out = svc.submit_job(Fake(), dict(SNAP), base_model=S)
    assert out["submitted"] is False and "SECRET123" not in repr(out)

    stub = ft.StubChannel()
    out = svc.submit_job(stub, {"jsonl": "hi"}, allow_stub=True)
    assert out["submitted"] is False and stub._jobs == {}
    out = svc.submit_job(ft.StubChannel(), dict(SNAP), base_model=S,
                         allow_stub=True)
    assert out["submitted"] is False
    assert st.list_jobs() == []


def test_submit_container_job_id_not_recorded(tmp_path):
    st = _store(tmp_path)
    svc = ft.FineTuneService(st)

    class Fake:
        is_stub = True
        name = "stub"
        configured = True

        def price_per_1k_tokens(self):
            return 0.0

        def submit(self, snapshot, *, base_model, epochs):
            return S

    out = svc.submit_job(Fake(), dict(SNAP), allow_stub=True)
    assert out["submitted"] is False
    assert "SECRET123" not in repr(out)
    assert st.list_jobs() == []


def test_register_student_garbage_refused():
    class Reg:
        def register_model(self, **kw):
            assert math.isfinite(kw["eval_metrics"]["student_pass_rate"])
            return type("M", (), {"model_id": S})()

    for report, snap, model in [
        (S, {"sha256": "b" * 64}, "m"),
        ({"passed": True, "student_pass_rate": "nan"}, {"sha256": "b" * 64}, "m"),
        ({"passed": True, "student_pass_rate": float("inf")},
         {"sha256": "b" * 64}, "m"),
        ({"passed": True, "student_pass_rate": 0.9}, {"sha256": S}, "m"),
        ({"passed": True, "student_pass_rate": 0.9}, {"sha256": "b" * 64}, S),
        ({"passed": "false"}, {"sha256": "b" * 64}, "m"),
    ]:
        out = ft.register_student(Reg(), output_model=model,
                                  exam_report=report, dataset_snapshot=snap,
                                  is_stub="false")
        assert out["registered"] is False
        assert "SECRET123" not in repr(out)
    # garbage model_id from registry never rides as success
    out = ft.register_student(
        Reg(), output_model="m",
        exam_report={"passed": True, "student_pass_rate": 0.9,
                     "teacher_pass_rate": 0.95},
        dataset_snapshot={"sha256": "b" * 64})
    assert out["registered"] is False
    assert "SECRET123" not in repr(out)
