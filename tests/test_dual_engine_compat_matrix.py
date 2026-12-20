"""Dual-engine compat matrix core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
from dataclasses import replace

import pytest


def _oneshot():
    from src.dual_engine.compat_matrix import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.compat_matrix as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_validate_judges_through_ts_core(ts_core):
    from src.upgrade.compat_matrix import MATRIX, render_markdown, validate_matrix

    validate_matrix()
    assert render_markdown().count("\n") == 10
    with pytest.raises(
            ValueError,
            match=r"compat matrix missing surfaces: \['signing'\]"):
        validate_matrix(MATRIX[:-1])
    rows = list(MATRIX)
    rows[3] = replace(rows[3], evidence="  ")
    rows[1] = replace(rows[1], note="")
    with pytest.raises(ValueError, match="lacks note/evidence") as exc:
        validate_matrix(tuple(rows))
    assert MATRIX[1].component in str(exc.value)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.compat_matrix as contract
    from src.dual_engine.compat_matrix import CompatMatrixClient
    from src.upgrade.compat_matrix import validate_matrix

    def down(request):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(
        contract, "default_client", lambda: CompatMatrixClient(down))
    with pytest.raises(Exception, match="sidecar down|unavailable"):
        validate_matrix()
