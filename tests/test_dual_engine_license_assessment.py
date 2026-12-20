"""Dual-engine license assessment core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.license_assessment import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_assess_and_decide_via_ts_core():
    from src.intel.licenses import (
        assess_and_decide,
        assess_license_text,
        decide_for_category,
        unknown_and_decide,
        unknown_assessment,
    )
    from src.intel.models import LicenseCategory, LicenseVerdict

    client = _oneshot()
    assessment = assess_license_text("MIT License", client=client)
    assert assessment.license_id == "MIT"
    assert assessment.verdict is LicenseVerdict.PERMISSIVE
    assert len(assessment.raw_sha256) == 64
    decision = decide_for_category(
        assessment, LicenseCategory.RUNTIME, client=client)
    assert decision.allowed is True
    assert decision.requires_note is False

    assessment, decision = assess_and_decide(
        "GNU GENERAL PUBLIC LICENSE\nVersion 3",
        LicenseCategory.RUNTIME,
        client=client,
    )
    assert assessment.license_id == "GPL-3.0"
    assert decision.allowed is False

    assessment, decision = assess_and_decide(
        "GNU LESSER GENERAL PUBLIC LICENSE\nVersion 3",
        LicenseCategory.TOOL,
        client=client,
    )
    assert decision.allowed is True
    assert decision.requires_note is True

    unknown = unknown_assessment("license_not_fetched", client=client)
    assert unknown.license_id == "unknown"
    assert unknown.raw_sha256 == ""
    assert unknown.matched_evidence == "license_not_fetched"
    _assessment, decision = unknown_and_decide(
        "license_not_fetched", LicenseCategory.BUILD, client=client)
    assert decision.allowed is False
    assert "unknown" in decision.reason

    with pytest.raises(ValueError, match="not a valid LicenseCategory"):
        decide_for_category(assessment, "bogus", client=client)


def test_core_unavailable_fails_closed():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.license_assessment import LicenseAssessmentClient
    from src.intel.licenses import assess_and_decide
    from src.intel.models import LicenseCategory

    def dead(_request):
        raise RuntimeError("sidecar down")

    client = LicenseAssessmentClient(dead)
    with pytest.raises(SidecarUnavailableError):
        assess_and_decide("MIT License", LicenseCategory.RUNTIME, client=client)


def test_space_claim_mismatch_refused():
    from src.dual_engine.license_assessment import (
        LicenseAssessmentRefusalError,
    )
    from src.intel.licenses import assess_license_text

    client = _oneshot()
    # Adapter sends the envelope Space; a payload claim is only
    # possible through the raw client, which the core must refuse.
    with pytest.raises(LicenseAssessmentRefusalError):
        client.call(
            "assess", "space-a",
            {"text": "MIT License", "license_space_id": "space-b"})
    assessment = assess_license_text(
        "MIT License", client=client, space_id="space-a")
    assert assessment.license_id == "MIT"
