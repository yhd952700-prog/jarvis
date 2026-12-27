"""Skill binding/library residual judgement guards (skill-check-b).

Probe-first (temp dirs, fake secret): both dual adapters
stringified a container space into IPC, a huge space rode,
unhashable method crashed, unknown method echoed, bare params
crashed, secret params rode, non-mapping response/error crashed
unwrap while container error reprs rode, transport/sidecar
exceptions echoed raw, a garbage envelope touched the sidecar,
and judge bare dict(params) crashed. Caller verdict backfill
was unjudged: indices=[-1] wrapped (rename renamed the wrong
employee), removed=999 faked, empty="false" read empty,
include=["false"] included, categories count 999 faked,
cmp=999 faked. Only exact TS shapes consistent with staged
facts may pass; garbage fails closed, nothing echoes.
"""
import json

import pytest

SECRET = "FAKESECRET123"
ROWS = [
    {"id": "1", "skill_id": "s1", "employee": "Alice",
     "employee_id": "a1", "created_at": "2026-01-01"},
    {"id": "2", "skill_id": "s2", "employee": "Bob",
     "employee_id": "b1", "created_at": "2026-01-02"},
]


def _modules():
    from src.dual_engine import skill_binding_judgement as binding
    from src.dual_engine import skill_library_judgement as library
    return binding, library


def test_envelope_shapes_judged():
    for mod in _modules():
        method = next(iter(mod.METHODS))
        assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
        assert mod.envelope_space_id("x" * 100000) == "global_legacy"
        assert mod.envelope_space_id(" team-1 ") == "team-1"
        for bad_method in (["x"], SECRET, None, 1):
            with pytest.raises(mod.__dict__[
                    [k for k in mod.__dict__
                     if k.endswith("ContractError")
                     and "Refusal" not in k][0]]) as exc:
                mod.build_request(bad_method, "global_legacy", {})
            assert SECRET not in str(exc.value)
        with pytest.raises(Exception) as exc:
            mod.build_request(method, "x" * 100000, {})
        assert "xxx" not in str(exc.value)
        with pytest.raises(Exception):
            mod.build_request(method, "global_legacy", "abc")
        req = mod.build_request(
            method, "global_legacy",
            {"phase": "x", "api_key": SECRET,
             "rows": [{"api_key": SECRET, "ok": True}]})
        assert SECRET not in json.dumps(req)
        assert req["params"]["rows"] == [{"ok": True}]
        with pytest.raises(Exception):
            mod.judge(method, "global_legacy", "abc")


def test_unwrap_and_transport_judged():
    for mod in _modules():
        contract = mod.__dict__[
            [k for k in mod.__dict__
             if k.endswith("ContractError")
             and "Refusal" not in k][0]]
        client_cls = mod.__dict__[
            [k for k in mod.__dict__ if k.endswith("Client")][0]]
        method = next(iter(mod.METHODS))
        with pytest.raises(contract):
            mod.unwrap_response("nope")
        with pytest.raises(contract) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": {"api_key": SECRET},
                "message": {"x": SECRET}, "reason": SECRET,
                "params": {"api_key": SECRET}}})
        assert SECRET not in str(exc.value)
        # Typed TS refusal stays typed, params cleaned.
        core = ("SkillBindingCoreError" if "binding" in mod.__name__
                else "SkillLibraryCoreError")
        with pytest.raises(contract) as exc:
            mod.unwrap_response({"ok": False, "error": {
                "name": core, "reason": "bad_facts",
                "message": "bad facts",
                "params": {"api_key": SECRET}}})
        assert exc.value.reason == "bad_facts"
        assert SECRET not in json.dumps(exc.value.params)

        def boom(request):
            raise RuntimeError(SECRET)
        with pytest.raises(Exception) as exc:
            client_cls(boom).call(method, "global_legacy", {})
        assert SECRET not in str(exc.value)

        touched = []

        class Side:
            def call(self, *args, **kwargs):
                touched.append(args)
                return "notmapping"
        with pytest.raises(Exception):
            mod.sidecar_transport(Side())({
                "space_id": {"api_key": SECRET},
                "method": SECRET, "params": {"api_key": SECRET}})
        assert touched == []
        with pytest.raises(Exception):
            mod.sidecar_transport(Side())({
                "space_id": "global_legacy", "method": method,
                "params": {}})

        class SideBoom:
            def call(self, *args, **kwargs):
                raise RuntimeError(SECRET)
        with pytest.raises(Exception) as exc:
            mod.sidecar_transport(SideBoom())({
                "space_id": "global_legacy", "method": method,
                "params": {}})
        assert SECRET not in str(exc.value)


def _store(tmp_path):
    from src.gateway.skill_bindings import SkillBindingStore
    path = tmp_path / "bindings.json"
    path.write_text(json.dumps(
        {"version": 1, "bindings": ROWS}), encoding="utf-8")
    return SkillBindingStore(str(path)), path


def test_binding_verdict_backfill_judged(tmp_path, monkeypatch):
    from src.dual_engine import skill_binding_judgement as contract
    store, path = _store(tmp_path)

    def fake(verdicts):
        def judge(method, space, params):
            return verdicts[params["phase"]]
        monkeypatch.setattr(contract, "judge", judge)

    fake({"list_all": {"action": "ok", "indices": [-1]}})
    with pytest.raises(Exception):
        store.list_all()
    fake({"target_gate": {"action": "ok", "empty": "false"}})
    with pytest.raises(Exception):
        store.skills_for_employee("Alice", "a1")
    # Tampered rename index must not rename Bob; file untouched.
    fake({"rename_gate": {"action": "ok", "proceed": True},
          "rename": {"action": "ok", "indices": [-1]}})
    with pytest.raises(Exception):
        store.rename_employee("Alice", "Alicia")
    rows = json.loads(path.read_text())["bindings"]
    assert [r["employee"] for r in rows] == ["Alice", "Bob"]
    fake({"remove_skill": {"action": "ok", "keep": [-1],
                            "removed": 999}})
    with pytest.raises(Exception):
        store.remove_skill("s1")
    rows = json.loads(path.read_text())["bindings"]
    assert len(rows) == 2
    # Extra secret key / non-mapping verdict fail closed.
    fake({"list_all": {"action": "ok", "indices": [0, 1],
                        "api_key": SECRET}})
    with pytest.raises(Exception) as exc:
        store.list_all()
    assert SECRET not in str(exc.value)
    fake({"list_all": "nope"})
    with pytest.raises(Exception):
        store.list_all()
    # Legit verdict passes.
    fake({"list_all": {"action": "ok", "indices": [0, 1]}})
    assert [r["id"] for r in store.list_all()] == ["1", "2"]


def test_library_verdict_backfill_judged(monkeypatch):
    from src.dual_engine import skill_library_judgement as contract
    from src.gateway import skill_library as lib

    def fake(verdict):
        monkeypatch.setattr(
            contract, "judge",
            lambda method, space, params: verdict)

    fake({"action": "display_category", "slot": SECRET})
    with pytest.raises(Exception) as exc:
        lib.display_category({"category": "cat"})
    assert SECRET not in str(exc.value)
    fake({"action": "filter", "include": ["false"]})
    with pytest.raises(Exception):
        lib.filter_records([{"name": "x"}])
    fake({"action": "categories",
          "categories": [{"id": -1, "count": 999}]})
    with pytest.raises(Exception):
        lib.list_categories([{"category": "cat"}])
    fake({"action": "compare_versions", "cmp": 999})
    with pytest.raises(Exception):
        lib.compare_versions("1.0", "2.0")
    fake({"action": "catalog", "rows": [
        {"record_index": -2, "update_status": SECRET}]})
    with pytest.raises(Exception) as exc:
        lib.catalog_with_install_state([])
    assert SECRET not in str(exc.value)
    # Legit verdicts pass.
    fake({"action": "display_category", "slot": "category"})
    assert lib.display_category({"category": "cat"}) == "cat"
    fake({"action": "compare_versions", "cmp": -1})
    assert lib.compare_versions("1.0", "2.0") == -1
