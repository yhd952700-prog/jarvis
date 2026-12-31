"""candidate-check-c guard: candidate residual shapes fail closed."""
import os
import tempfile

import pytest

from src.ai import auto_pick as ap
from src.common.candidate_value import judged_candidate, path_or_none


def test_secret_shaped_identity_never_rides():
    for bad in ({"model_id": "m1", "model_name": "sk-SECRETSECRETSECRET"},
                {"model_id": "api_key=SECRETSECRET", "model_name": "M"}):
        assert judged_candidate(bad) is None, bad
    ok = judged_candidate({"model_id": "openai:gpt-5-mini",
                           "model_name": "gpt-5-mini",
                           "price_per_1k_tokens": 0.1})
    assert ok["model_id"] == "openai:gpt-5-mini"


def test_surrogate_path_reads_invalid_not_crash():
    bad = "/tmp/cand-\ud800.json"
    assert path_or_none(bad) is None
    assert ap.get_auto_pick_settings(bad) == {"enabled": False}
    with pytest.raises(ValueError):
        ap.set_auto_pick_settings(True, bad)


def test_settings_write_error_neutral_no_path_echo():
    d = tempfile.mkdtemp()
    parent = os.path.join(d, "file")
    with open(parent, "w") as fh:
        fh.write("x")
    with pytest.raises(ValueError) as exc:
        ap.set_auto_pick_settings(
            True, os.path.join(parent, "SECRETdir", "s.json"))
    assert "SECRET" not in str(exc.value)
    assert d not in str(exc.value)


def test_default_garbage_first_valid_second_and_disabled_skipped(monkeypatch):
    import src.ai.model_config as mc

    class Store:
        def list_models(self):
            return [
                {"id": ["SECRET"], "model": "X", "is_default": True,
                 "enabled": True},
                {"id": "defd", "model": "DefD", "is_default": True,
                 "enabled": False},
                {"id": "def2", "model": "Def2", "is_default": True,
                 "enabled": True},
            ]

    monkeypatch.setattr(mc, "get_model_config_store", lambda: Store())
    monkeypatch.setattr(ap, "_registry_price", lambda name: 0.5)
    ref = ap._discover_default(
        [{"model_id": "x", "model_name": "X",
          "price_per_1k_tokens": 0.1, "price_source": "registry"}])
    assert ref["model_id"] == "def2"


def test_discover_scan_bounded(monkeypatch):
    import src.ai.model_router as mr
    from src.common.candidate_value import MAX_SCAN

    class Bad:
        n = 0

        @property
        def model_id(self):
            Bad.n += 1
            raise RuntimeError("x")

    monkeypatch.setattr(
        mr, "catalog_from_store",
        lambda: {f"b{i}": Bad() for i in range(MAX_SCAN + 5000)})
    out = ap._discover_candidates()
    assert Bad.n <= MAX_SCAN
    assert out  # static catalog fallback still honest


def test_default_scan_bounded(monkeypatch):
    import src.ai.model_config as mc
    from src.common.candidate_value import MAX_SCAN

    class Store:
        def list_models(self):
            rows = [{"id": f"m{i}", "model": "M", "is_default": False}
                    for i in range(MAX_SCAN + 5000)]
            rows.append({"id": "late", "model": "Late",
                         "is_default": True, "enabled": True})
            return rows

    monkeypatch.setattr(mc, "get_model_config_store", lambda: Store())
    ref = ap._discover_default(
        [{"model_id": "x", "model_name": "X",
          "price_per_1k_tokens": 0.1, "price_source": "registry"}])
    # beyond scan cap: honest fallback, never unbounded scan
    assert ref["model_id"] == "x"
