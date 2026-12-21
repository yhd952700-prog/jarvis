"""Dual-engine console contract core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.console_contract as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


CONSOLE = {"console/index.html": b"<html>v2</html>"}
UI2 = {"ui2-workbench/index.html": b"<html>ui2</html>"}
BACKEND = {"src/gateway/contract.py": b'API_CONTRACT_VERSION = "1"\n'}


def test_stamp_and_verify_through_ts_core(ts_core):
    from src.upgrade.console_contract import (
        FRONTEND_CONTRACT_RELPATH,
        FrontendContractError,
        build_stamp,
        verify_console_set,
        verify_health_contract,
    )

    stamp = build_stamp(CONSOLE, backend_contract="1", version="0.2.0",
                        ui2_files=UI2)
    assert stamp["console_files"] == 1
    assert stamp["ui2_files"] == 1
    files = {**CONSOLE, **UI2, **BACKEND,
             FRONTEND_CONTRACT_RELPATH: json.dumps(stamp).encode()}
    assert verify_console_set(files, version="0.2.0")["api_contract"] == "1"
    verify_health_contract(stamp, {"api_contract": "1"})
    with pytest.raises(FrontendContractError, match="不一致"):
        verify_health_contract(stamp, {"api_contract": "2"})
    with pytest.raises(FrontendContractError, match="控制台产物为空"):
        build_stamp({}, backend_contract="1", version="0.2.0")
    unsigned = build_stamp(CONSOLE, backend_contract="1", version="0.2.0")
    files[FRONTEND_CONTRACT_RELPATH] = json.dumps(unsigned).encode()
    with pytest.raises(FrontendContractError, match="ui2 产物未签章"):
        verify_console_set(files, version="0.2.0")


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.console_contract as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.upgrade.console_contract import (
        FrontendContractError,
        build_stamp,
        verify_health_contract,
        verify_installed,
    )

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(FrontendContractError):
        build_stamp(CONSOLE, backend_contract="1", version="0.2.0")
    with pytest.raises(FrontendContractError):
        verify_health_contract({"api_contract": "1"}, {"api_contract": "1"})
    with pytest.raises(FrontendContractError):
        verify_installed("/nonexistent-jarvis-root")
