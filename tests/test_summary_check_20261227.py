"""summary-check guards: health summary shapes fail-closed."""
import json

import pytest

from src.ai import health_summary as hs


def test_container_space_metric_source_never_ride(tmp_path):
    p = tmp_path / "h.json"
    for kwargs in (
        dict(space_id={"token": "SECRET"}, metric="step_count"),
        dict(space_id="s", metric=["step_count"]),
        dict(space_id="s", metric={"token": "SECRET"}),
        dict(space_id="s", metric="step_count",
             source={"token": "SECRET"}),
        dict(space_id="s", metric="step_count",
             recorded_at={"token": "SECRET"}),
    ):
        kwargs.setdefault("value", 1)
        kwargs.setdefault("recorded_at", "2026-12-27")
        with pytest.raises(hs.HealthError) as exc:
            hs.add_point(path=p, **kwargs)
        assert "SECRET" not in str(exc.value)
    assert not p.exists() or "SECRET" not in p.read_text()


def test_garbage_value_and_date_rejected(tmp_path):
    p = tmp_path / "h.json"
    for value in (True, float("nan"), float("inf"), "5", {"x": 1},
                  None, 10 ** 30):
        with pytest.raises(hs.HealthError):
            hs.add_point(space_id="s", metric="step_count", value=value,
                         recorded_at="2026-12-27", path=p)
    for day in ("abcdefghij", "2026-13-40", "2026-12-27junk",
                "27-12-2026", ""):
        with pytest.raises(hs.HealthError):
            hs.add_point(space_id="s", metric="step_count", value=5,
                         recorded_at=day, path=p)


def test_valid_point_and_dedupe_still_work(tmp_path):
    p = tmp_path / "h.json"
    r = hs.add_point(space_id="s", metric="heart_rate", value=72,
                     recorded_at="2026-12-27T08:30:00", path=p)
    assert r["value"] == 72.0 and r["unit"] == "bpm"
    again = hs.add_point(space_id="s", metric="heart_rate", value=72.0,
                         recorded_at="2026-12-27T08:30:00", path=p)
    assert again["duplicate"] is True


def test_tampered_rows_skip_not_crash(tmp_path):
    p = tmp_path / "h.json"
    p.write_text(json.dumps({"points": [
        {"space_id": "s", "metric": "step_count", "value": "bad",
         "recorded_at": "2026-12-27"},
        "junk",
        {"space_id": "s", "metric": "unknown", "value": 1,
         "recorded_at": "2026-12-27", "unit": {"token": "SECRET"}},
        {"space_id": "s", "metric": "step_count", "value": 3},
        {"space_id": "s", "metric": "step_count", "value": float("nan"),
         "recorded_at": "2026-12-27"},
        {"space_id": "s", "metric": "step_count", "value": 100,
         "recorded_at": "2026-12-27", "unit": "forged",
         "source": {"token": "SECRET"}},
        {"space_id": "other", "metric": "step_count", "value": 9,
         "recorded_at": "2026-12-27"},
    ]}))
    s = hs.daily_summary(space_id="s", metric="step_count", path=p)
    assert s["days"] == [{"date": "2026-12-27", "count": 1,
                          "total": 100.0, "average": 100.0}]
    bundle = hs.export_fhir(space_id="s", path=p)
    assert len(bundle["entry"]) == 1
    res = bundle["entry"][0]["resource"]
    assert res["valueQuantity"] == {"value": 100.0, "unit": "count"}
    assert "SECRET" not in json.dumps(bundle)
    # delete removes this space's dict rows, keeps garbage/other rows
    assert hs.delete_all(space_id="s", path=p) == 5
    left = json.loads(p.read_text())["points"]
    assert "junk" in left
    assert any(isinstance(r, dict) and r.get("space_id") == "other"
               for r in left)


def test_import_csv_garbage_shapes(tmp_path):
    p = tmp_path / "h.json"
    with pytest.raises(hs.HealthError):
        hs.import_csv(space_id="s", csv_text={"token": "SECRET"}, path=p)
    with pytest.raises(hs.HealthError):
        hs.import_csv(space_id="s", csv_text="metric,value,recorded_at\n",
                      source={"token": "SECRET"}, path=p)
    r = hs.import_csv(
        space_id="s", path=p,
        csv_text=("metric,value,recorded_at\n"
                  "step_count,nan,2026-12-27\n"
                  "step_count,inf,2026-12-27\n"
                  "step_count,10,2026-12-27\n"))
    assert r["added"] == 1 and r["rejected"] == 2
