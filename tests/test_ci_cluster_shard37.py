"""shard37 guard: task_result_text JSON face vs secret/PII key drop.

CI 52734254767 red: generic-dict test used payload {"key": "value"}
and expected full JSON round-trip, but execution-check judgement
drops secret/PII-named keys (key/name/api_key) before rendering.
The production drop is intended fail-closed; the old test never
followed same-batch. Pin both faces so neither regresses: innocuous
keys round-trip as JSON, secret/PII-named keys never ride the text.
"""
from __future__ import annotations

import json

from src.kernels.execution import task_result_text


def test_innocuous_dict_round_trips_as_json():
    payload = {"label": "value", "nested": {"n": 1}}
    text = task_result_text(payload)
    assert text is not None
    assert json.loads(text) == payload


def test_secret_and_pii_named_keys_drop_before_rendering():
    text = task_result_text(
        {"key": "v1", "name": "v2", "api_key": "v3",
         "label": "keep", "nested": {"password": "v4", "n": 1}})
    assert text is not None
    parsed = json.loads(text)
    assert parsed == {"label": "keep", "nested": {"n": 1}}
    for leaked in ("v1", "v2", "v3", "v4"):
        assert leaked not in text
