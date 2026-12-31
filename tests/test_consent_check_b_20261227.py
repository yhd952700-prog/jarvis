"""Consent-check-b guards: JSON confirm gates only accept true/false."""
import pytest
from pydantic import ValidationError

from src.gateway.automation import ActionRequestBody
from src.gateway.employees_ext import ImportRequest
from src.gateway.files import TrashPurgeRequest
from src.gateway.mcp import MCPExternalCallRequest
from src.gateway.models import ModelUpdatePayload
from src.gateway.policy import AuthorityModeRequest, PolicyApprovalRequest
from src.gateway.routines import RoutineCreateRequest, RoutineUpdateRequest

CASES = [
    (ActionRequestBody, {"action": "open"}, "confirmed"),
    (ImportRequest, {"config": {}}, "confirm"),
    (TrashPurgeRequest, {}, "confirm"),
    (MCPExternalCallRequest, {}, "confirm"),
    (ModelUpdatePayload, {}, "confirm_key_resend"),
    (AuthorityModeRequest, {"mode": "full"}, "confirm"),
    (PolicyApprovalRequest, {"actions": ["x"], "target": "*"}, "confirm_wildcard"),
    (RoutineCreateRequest, {"name": "x", "trigger_type": "cron", "action_kind": "chat"}, "confirm_duplicate"),
    (RoutineUpdateRequest, {}, "confirm_duplicate"),
]


@pytest.mark.parametrize("cls,kw,field", CASES)
@pytest.mark.parametrize("bad", [1, "true", "yes", "on"])
def test_confirm_gate_rejects_coerced_consent(cls, kw, field, bad):
    with pytest.raises(ValidationError):
        cls(**kw, **{field: bad})


@pytest.mark.parametrize("cls,kw,field", CASES)
def test_confirm_gate_accepts_real_bool(cls, kw, field):
    assert getattr(cls(**kw, **{field: True}), field) is True
    assert getattr(cls(**kw, **{field: False}), field) is False
