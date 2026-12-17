"""OpenMausBot creation-draft design-port contract tests.

Wired into the workbench draft/confirm endpoints
(feature/openmaus-wire): flag defaults ON, explicit 0 disables.
"""

import pytest

from src.integrations.openmausbot import (
    STATUS_CONFIRMED,
    STATUS_DISCARDED,
    STATUS_DRAFT,
    DraftStateError,
    OpenMausBotCreationDraftDisabled,
    confirm_creation_draft,
    create_creation_draft,
    creation_draft_enabled,
    discard_creation_draft,
    normalize_avatar_id,
)

ENV = "JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED"


@pytest.fixture()
def enabled(monkeypatch):
    monkeypatch.setenv(ENV, "1")


def test_flag_defaults_on_and_explicit_off_disables(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert creation_draft_enabled() is True
    assert create_creation_draft("整理客户询盘").status == STATUS_DRAFT
    monkeypatch.setenv(ENV, "0")
    assert creation_draft_enabled() is False
    with pytest.raises(OpenMausBotCreationDraftDisabled):
        create_creation_draft("整理客户询盘")


def test_draft_allocates_no_employee(enabled):
    draft = create_creation_draft("整理客户询盘并起草回复", name="询盘助理", avatar_id=3)
    assert draft.status == STATUS_DRAFT
    assert draft.employee_id is None
    assert draft.avatar_id == "03"
    assert draft.draft_id.startswith("draft-")


def test_avatar_family_only_body_not_selectable(enabled):
    assert normalize_avatar_id("14") == "14"
    assert normalize_avatar_id(1) == "01"
    assert normalize_avatar_id(None) is None
    with pytest.raises(ValueError):
        normalize_avatar_id(0)
    with pytest.raises(ValueError):
        normalize_avatar_id("00")
    with pytest.raises(ValueError):
        normalize_avatar_id(15)


def test_duty_required_and_bounded(enabled):
    with pytest.raises(ValueError):
        create_creation_draft("   ")
    with pytest.raises(ValueError):
        create_creation_draft("x" * 501)


def test_advanced_whitelist_and_secret_rejection(enabled):
    draft = create_creation_draft(
        "做报表",
        advanced={"department": "运营", "parent_agent_id": "emp-0001"},
    )
    assert draft.advanced["department"] == "运营"
    with pytest.raises(ValueError):
        create_creation_draft("做报表", advanced={"api_key": "nope"})
    with pytest.raises(ValueError):
        create_creation_draft("做报表", advanced={"unknown_field": 1})


def test_confirm_calls_employee_create_once(enabled):
    calls = []

    def employee_create(payload):
        calls.append(payload)
        return {"employee_id": "emp-0042"}

    draft = create_creation_draft("整理询盘", name="助理", avatar_id="07")
    employee_id = confirm_creation_draft(draft, employee_create)
    assert employee_id == "emp-0042"
    assert draft.status == STATUS_CONFIRMED
    assert draft.employee_id == "emp-0042"
    assert len(calls) == 1
    assert calls[0]["avatar_id"] == "07"
    with pytest.raises(DraftStateError):
        confirm_creation_draft(draft, employee_create)
    assert len(calls) == 1


def test_discard_zero_residue_and_blocks_confirm(enabled):
    draft = create_creation_draft("临时想法")
    discard_creation_draft(draft)
    assert draft.status == STATUS_DISCARDED
    assert draft.employee_id is None
    with pytest.raises(DraftStateError):
        confirm_creation_draft(draft, lambda payload: {"employee_id": "emp-1"})


def test_confirmed_draft_cannot_be_discarded(enabled):
    draft = create_creation_draft("长期员工")
    confirm_creation_draft(draft, lambda payload: "emp-0009")
    with pytest.raises(DraftStateError):
        discard_creation_draft(draft)


def test_confirm_requires_employee_id_from_registry(enabled):
    draft = create_creation_draft("无编号")
    with pytest.raises(DraftStateError):
        confirm_creation_draft(draft, lambda payload: {})
    assert draft.status == STATUS_DRAFT
