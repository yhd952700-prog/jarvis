"""Dual-engine intel proposal core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.intel_proposal import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def _candidate():
    from src.intel.models import Candidate

    return Candidate(
        repo_url="https://github.com/acme/lib", name="acme-lib",
        first_seen_at="t", last_assessed_at="t")


def _decision(allowed=True, requires_note=False):
    from src.intel.licenses import LicenseDecision
    from src.intel.models import LicenseCategory, LicenseVerdict

    return LicenseDecision(
        allowed=allowed,
        category=LicenseCategory.RUNTIME,
        reason="宽松许可证",
        requires_note=requires_note,
        license_id="MIT",
        verdict=LicenseVerdict.PERMISSIVE,
    )


def _gap(status):
    from src.intel.proposals import GapFindingLike

    return GapFindingLike(capability="c", status=status)


def test_build_via_ts_core():
    from src.intel.proposals import build_proposal, list_adoptable

    client = _oneshot()
    adopt = build_proposal(
        _candidate(), _decision(), [_gap("missing")], "t", client=client)
    assert adopt.strategy == "采用"
    assert adopt.effort == "高"
    assert adopt.adoptable is True
    assert adopt.risk == "低"

    adapt = build_proposal(
        _candidate(), _decision(requires_note=True), [_gap("partial")],
        "t", client=client)
    assert adapt.strategy == "改造"
    assert adapt.effort == "中"
    assert adapt.risk == "中：许可证需要注明约束"
    assert adapt.license_conclusion == "MIT / permissive / runtime：宽松许可证"

    borrow = build_proposal(
        _candidate(), _decision(), [_gap("existing")], "t", client=client)
    assert borrow.strategy == "仅借鉴设计"
    assert borrow.effort == "低"

    refused = build_proposal(
        _candidate(), _decision(allowed=False), [_gap("missing")],
        "t", client=client)
    assert refused.adoptable is False
    assert refused.strategy == "仅借鉴设计"
    assert refused.risk == "高：许可证不可采用"
    assert list_adoptable(
        [adopt, refused, adapt], client=client) == [adopt, adapt]


def test_core_unavailable_fails_closed():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.intel_proposal import IntelProposalClient
    from src.intel.proposals import build_proposal

    def dead(_request):
        raise RuntimeError("sidecar down")

    client = IntelProposalClient(dead)
    with pytest.raises(SidecarUnavailableError):
        build_proposal(
            _candidate(), _decision(), [], "t", client=client)


def test_space_claim_mismatch_refused():
    from src.dual_engine.intel_proposal import IntelProposalRefusalError
    from src.intel.proposals import build_proposal

    client = _oneshot()
    with pytest.raises(IntelProposalRefusalError):
        client.call(
            "build", "space-a",
            {"candidate": {"name": "x", "repo_url": "u"},
             "decision": {"allowed": True, "requires_note": False,
                          "license_id": "MIT", "verdict": "permissive",
                          "category": "runtime", "reason": "r"},
             "findings": [], "created_at": "t",
             "proposal_space_id": "space-b"})
    proposal = build_proposal(
        _candidate(), _decision(), [], "t",
        client=client, space_id="space-a")
    assert proposal.adoptable is True
