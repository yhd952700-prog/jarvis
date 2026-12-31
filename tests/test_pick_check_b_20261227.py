"""pick-check-b 20261227 guard: residual pick shapes fail-closed.

Probed defects (temp-dir only): a duplicate-id unpriced first row
blocked a later priced row; the static catalog was list()-
materialised unbounded then read fake-empty; a real pathlib.Path
settings path was rejected; unwrap/sidecar evil Mapping and
exc.message property hooks ran (secret riding); negative savings
carried an empty note; settings write hand-rolled mkstemp/replace
instead of the atomic_write sole authority.
"""
import itertools
import os
from pathlib import Path

import pytest

from src.common.candidate_value import judged_pool, path_or_none
from src.ai import auto_pick as ap
from src.dual_engine.model_pick import (
    ModelPickContractError, sidecar_transport, unwrap_response)


def test_duplicate_id_priced_row_not_blocked_by_unpriced():
    pool = judged_pool([
        {"model_id": "m1", "model_name": "M1"},
        {"model_id": "m1", "model_name": "M1",
         "price_per_1k_tokens": 0.001},
        {"model_id": "m2", "model_name": "M2",
         "price_per_1k_tokens": 0.01},
        # a later duplicate must not replace the first priced row
        {"model_id": "m1", "model_name": "M1",
         "price_per_1k_tokens": 0.5},
    ])
    assert [c["model_id"] for c in pool] == ["m1", "m2"]
    assert pool[0]["price_per_1k_tokens"] == 0.001


def test_static_catalog_bounded_scan_not_materialised(monkeypatch):
    import src.ai.model_router as mr

    class Profile:
        model_id = "x:1"
        model_name = "x1"
        cost_per_1k_tokens = 0.001

    def infinite():
        for i in itertools.count():
            if i > 300_000:
                raise RuntimeError("materialised unbounded")
            yield Profile()

    monkeypatch.setattr(mr, "catalog_from_store", lambda: {})
    monkeypatch.setattr(mr, "DEFAULT_CATALOG", infinite())
    found = ap._discover_candidates()
    assert [c["model_id"] for c in found] == ["x:1"]


def test_real_path_settings_roundtrip(tmp_path):
    target = tmp_path / "settings.json"
    assert path_or_none(target) == str(target)
    assert ap.set_auto_pick_settings(True, target) == {"enabled": True}
    assert ap.get_auto_pick_settings(target) == {"enabled": True}

    class EvilPath(Path):
        def __str__(self):
            raise RuntimeError("sk-FAKE1234567890 hook")

    assert path_or_none(EvilPath(str(target))) is None


def test_unwrap_and_sidecar_hooks_never_run():
    class EvilMap(dict):
        def get(self, key, default=None):
            raise RuntimeError("sk-FAKE1234567890 hook")

    with pytest.raises(ModelPickContractError):
        unwrap_response(EvilMap())

    class HookExc(Exception):
        @property
        def message(self):
            raise RuntimeError("sk-FAKE1234567890 hook")

    class Sidecar:
        def call(self, *args, **kwargs):
            raise HookExc("x")

    request = {"method": "pick", "space_id": "global_legacy",
               "params": {}}
    with pytest.raises(Exception) as caught:
        sidecar_transport(Sidecar())(request)
    assert "sk-FAKE" not in str(caught.value)

    class EvilOutcome(dict):
        def __contains__(self, key):
            raise RuntimeError("sk-FAKE1234567890 hook")

    class Sidecar2:
        def call(self, *args, **kwargs):
            return EvilOutcome()

    with pytest.raises(Exception) as caught2:
        sidecar_transport(Sidecar2())(request)
    assert "sk-FAKE" not in str(caught2.value)


def test_negative_savings_note_honest(monkeypatch):
    monkeypatch.setattr(ap, "grade_turn", lambda **kw: "light")
    monkeypatch.setattr(ap, "_judged_pick", lambda *a: {
        "difficulty": "light", "empty": False, "picked_index": 0,
        "picked_is_reference": False, "reference_index": None,
        "reason_kind": "light_cheapest",
        "savings": {"kind": "finite", "value": -0.009,
                    "neg_zero": False},
        "price_known": True, "note_kind": "none",
        "error": None, "error_stage": None})
    result = ap.pick_model(
        "hi",
        candidates=[{"model_id": "m1", "model_name": "M1",
                     "price_per_1k_tokens": 0.01}],
        default_model={"model_id": "d", "model_name": "D",
                       "price_per_1k_tokens": 0.001})
    assert result["estimated_savings_usd"] == -0.009
    assert result["note"] and "贵" in result["note"]


def test_settings_write_uses_atomic_authority(tmp_path, monkeypatch):
    import src.common.atomic_write as aw

    calls = []
    real = aw.atomic_write_json

    def spy(path, payload, **kwargs):
        calls.append((str(path), payload))
        return real(path, payload, **kwargs)

    monkeypatch.setattr(aw, "atomic_write_json", spy)
    target = tmp_path / "s.json"
    assert ap.set_auto_pick_settings(True, str(target)) == {
        "enabled": True}
    assert calls and calls[0][1] == {"enabled": True}
    # symlink target is replaced, never followed into the victim
    victim = tmp_path / "victim.txt"
    victim.write_text("victim", encoding="utf-8")
    link = tmp_path / "link.json"
    os.symlink(victim, link)
    ap.set_auto_pick_settings(False, str(link))
    assert victim.read_text(encoding="utf-8") == "victim"
    assert not link.is_symlink()
