"""model-check c guard: pick/reference verdict backfill + settings read."""
import os

import pytest

from src.ai import auto_pick as ap

POOL = [
    {"model_id": "a", "model_name": "A", "price_per_1k_tokens": 1.0},
    {"model_id": "b", "model_name": "B", "price_per_1k_tokens": 9.0},
]
REF = {"model_id": "b", "model_name": "B", "price_per_1k_tokens": 9.0}
BASE = dict(
    difficulty="light", empty=False, picked_index=0,
    picked_is_reference=False, reference_index=None,
    reason_kind="light_cheapest",
    savings={"kind": "finite", "value": 2.048, "neg_zero": False},
    price_known=True, note_kind="none", error=None, error_stage=None,
)


def _pick(monkeypatch, verdict):
    monkeypatch.setattr(ap, "_pick_call", lambda m, f: verdict)
    return ap.pick_model(
        "hi", candidates=[dict(x) for x in POOL], default_model=dict(REF))


def test_legit_verdict_passes(monkeypatch):
    # tokens: estimate("hi")+256; savings=(9-1)*tokens/1000 rounded 6.
    # Compute expected via the real token estimate to stay exact.
    from src.ai.context_budget import estimate_tokens
    tokens = estimate_tokens("hi") + 256
    verdict = dict(BASE, savings={
        "kind": "finite", "value": round(8.0 * tokens / 1000.0, 6),
        "neg_zero": False})
    out = _pick(monkeypatch, verdict)
    assert out["model_id"] == "a" and out["price_known"] is True


@pytest.mark.parametrize("verdict", [
    dict(BASE, picked_index=-1),
    dict(BASE, picked_index=999),
    dict(BASE, picked_index=1),  # expensive, not cheapest
    dict(BASE, picked_is_reference="false"),
    dict(BASE, difficulty={"api_key": "SECRET"}),
    dict(BASE, reason_kind="bogus"),
    dict(BASE, price_known="false"),
    dict(BASE, note_kind="bogus"),
    dict(BASE, api_key="SECRET"),
    dict(BASE, error="SECRET-ERR", error_stage="selection"),
    dict(BASE, savings={"kind": "finite", "value": 999.0,
                        "neg_zero": False}),
    "notdict",
    None,
])
def test_tampered_pick_verdict_rejected(monkeypatch, verdict):
    with pytest.raises(ValueError) as exc:
        _pick(monkeypatch, verdict)
    assert "SECRET" not in str(exc.value)


@pytest.mark.parametrize("verdict", [
    {"reference_index": -1, "error": None},
    {"reference_index": 999, "error": None},
    {"reference_index": 0, "error": None},  # most expensive is 1
    {"reference_index": 1, "error": "SECRET"},
    {"reference_index": 1, "error": None, "api_key": "SECRET"},
    "notdict",
])
def test_tampered_reference_verdict_rejected(monkeypatch, verdict):
    monkeypatch.setattr(ap, "_pick_call", lambda m, f: verdict)
    with pytest.raises(ValueError) as exc:
        ap._discover_default([dict(x) for x in POOL])
    assert "SECRET" not in str(exc.value)


def test_legit_reference_verdict_passes(monkeypatch):
    monkeypatch.setattr(
        ap, "_pick_call",
        lambda m, f: {"reference_index": 1, "error": None})
    assert ap._discover_default(
        [dict(x) for x in POOL])["model_id"] == "b"


def test_settings_strict_read(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"enabled":false,"enabled":true}')
    assert ap.get_auto_pick_settings(str(p)) == {"enabled": False}
    p.write_text('{"enabled":true,"pad":"' + "x" * 200000 + '"}')
    assert ap.get_auto_pick_settings(str(p)) == {"enabled": False}
    target = tmp_path / "t.json"
    target.write_text('{"enabled":true}')
    link = tmp_path / "link.json"
    os.symlink(target, link)
    assert ap.get_auto_pick_settings(str(link)) == {"enabled": False}
    p.write_text('{"enabled":true}')
    assert ap.get_auto_pick_settings(str(p)) == {"enabled": True}
