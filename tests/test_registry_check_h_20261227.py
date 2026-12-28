"""registry-check-h guards: models/registry residual shapes."""
import json

import pytest

from src.models.registry import ModelRegistry

SECRET = "sk-proj-" + "A" * 40


def _reg(tmp_path):
    return ModelRegistry(
        storage_path=str(tmp_path / "r.json"),
        pricing_path=str(tmp_path / "p.json"))


def test_register_rejects_garbage_and_secret(tmp_path):
    r = _reg(tmp_path)
    for call in (
        lambda: r.register_model(["x"], "llm"),
        lambda: r.register_model(SECRET, "llm", version="v1"),
        lambda: r.register_model("m", "llm", version="v1", status="banana"),
        lambda: r.register_model("m", "llm", version="v1", status="archived"),
        lambda: r.register_model("m", "llm", version="v1", max_tokens=-5),
        lambda: r.register_model("m", "llm", version="v1",
                                 temperature=float("nan")),
        lambda: r.register_model("m", "llm", version="v1",
                                 estimated_cost_per_1k=-3),
        lambda: r.register_model("m", "llm", version="v1", tags="abc"),
        lambda: r.register_model("m", "llm", version="v1",
                                 eval_metrics={SECRET: 1.0}),
        lambda: r.register_model("m", "llm", version="v1", bogus=1),
        lambda: r.register_model("m", "llm", version=["v1"]),
    ):
        with pytest.raises(ValueError):
            call()
    ok = r.register_model("good", "llm", version="v1", tags=["a"],
                          eval_metrics={"acc": 0.5})
    assert ok.model_id == "good-v1"
    assert SECRET not in (tmp_path / "r.json").read_text()


def test_duplicate_register_index_and_lifecycle(tmp_path):
    r = _reg(tmp_path)
    m = r.register_model("dup", "llm", version="v1")
    r.register_model("dup", "llm", version="v1")
    assert [x.model_id for x in r.get_model_by_name("dup")] == ["dup-v1"]
    assert r.archive_model(m.model_id) is True
    assert r.activate_model(m.model_id) is False  # archived never revives
    assert r.get_model(m.model_id).status == "archived"
    r._name_index["dup"].append("ghost")
    m2 = r.register_model("dup", "llm", version="v2")
    assert r.activate_model(m2.model_id) is True  # ghost index no crash


def test_read_faces_exact_and_tamper(tmp_path):
    r = _reg(tmp_path)
    m = r.register_model("a", "llm", version="v1", tags=["x"],
                         eval_metrics={"acc": 1.0})
    evil = type("E", (), {"__eq__": lambda s, o: True})()
    assert r.get_model(["x"]) is None
    assert r.list_models(status=evil) == []
    assert r.list_models(tags="x") == []
    assert [x.model_id for x in r.list_models(tags=["x"])] == [m.model_id]
    got = r.get_model(m.model_id)
    got.status = "banana"
    assert r.get_model(m.model_id).status == "registered"  # copy, not live
    r._models[m.model_id].eval_metrics = {SECRET: 1.0}
    other = r.register_model("b", "llm", version="v1",
                             eval_metrics={"acc": 2.0})
    assert SECRET not in json.dumps(r.compare_models(m.model_id,
                                                     other.model_id))


def test_pricing_and_import_strict_json(tmp_path):
    r = _reg(tmp_path)
    (tmp_path / "p.json").write_text(
        '{"m": 1.0, "m": 999.0}')
    r.reload()
    assert r.get_model("m") is None  # duplicate keys reject whole file
    (tmp_path / "p.json").write_text(
        json.dumps({"m": 1.5, "n": float("nan")}, allow_nan=True))
    r.reload()
    assert r.get_model("m") is None  # NaN rejects whole strict file
    (tmp_path / "p.json").write_text(
        json.dumps({"m": 1.5, SECRET: 5.0}))
    r.reload()
    assert r.get_model("m").estimated_cost_per_1k == 1.5
    assert r.get_model(SECRET) is None
    (tmp_path / "i.json").write_text(
        '{"models":[{"model_id":"i1","version":"v1","model_type":"llm",'
        '"name":"i1","estimated_cost_per_1k":1,'
        '"estimated_cost_per_1k":999}]}')
    assert r.import_registry(str(tmp_path / "i.json")) == 0
    assert r.get_model("i1") is None


def test_save_never_persists_secret_or_nan(tmp_path):
    r = _reg(tmp_path)
    r.register_model("a", "llm", version="v1")
    data = json.loads((tmp_path / "r.json").read_text())
    data["models"].append({"model_id": SECRET, "name": SECRET,
                           "api_key": SECRET})
    (tmp_path / "r.json").write_text(json.dumps(data))
    r._models["a-v1"].temperature = float("nan")
    r.register_model("b", "llm", version="v1")
    text = (tmp_path / "r.json").read_text()
    assert SECRET not in text and "NaN" not in text
