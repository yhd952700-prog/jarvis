"""Dual-engine 189A: skill frontmatter judgement TS sole authority.

The frontmatter verdicts (first-line boundary, split-failure
mapping, load-error classification, none/empty/error/ok status
and error-text selection, body-source selection) live only in
sidecar/src/skill-frontmatter-judgement.ts;
src/common/skill_frontmatter.py is a thin adapter extracting
typed facts. Skill text/YAML data/body never cross IPC.
python-frontmatter/PyYAML hardened parsing stays Python data
plane. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest


def test_contract_envelope_and_space_guard():
    from src.dual_engine import skill_frontmatter_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "skill_frontmatter_judgement", contract.GLOBAL_SPACE,
        {"phase": "boundary"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.SkillFrontmatterContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_parse_ok_empty_none_error_through_ts_core():
    from src.common.skill_frontmatter import parse_skill_frontmatter

    ok = parse_skill_frontmatter(
        "---\nname: demo\ndescription: hi\n---\nBody text\n")
    assert ok.status == "ok"
    assert ok.data == {"name": "demo", "description": "hi"}
    assert ok.body == "Body text"
    assert ok.error is None

    bom = parse_skill_frontmatter("\ufeff---\nname: yes\n---\nB")
    assert bom.status == "ok"
    assert bom.data == {"name": "yes"}

    empty = parse_skill_frontmatter("---\n---\nBody")
    assert empty.status == "empty"
    assert empty.data is None
    assert empty.body == "Body"

    none = parse_skill_frontmatter("no frontmatter\n---\nname: x\n---\n")
    assert none.status == "none"
    assert none.body.startswith("no frontmatter")

    four = parse_skill_frontmatter("----\nname: x\n----\nBody")
    assert four.status == "none"

    unclosed = parse_skill_frontmatter("---\nname: x\nBody")
    assert unclosed.status == "none"

    bad = parse_skill_frontmatter("---\nname: [unclosed\n---\nBody")
    assert bad.status == "error"
    assert bad.error == "frontmatter is not valid YAML"
    assert bad.body == "Body"

    not_map = parse_skill_frontmatter("---\n- just\n- a list\n---\nBody")
    assert not_map.status == "error"
    assert not_map.error == "frontmatter must be a YAML mapping"

    alias = parse_skill_frontmatter(
        "---\nname: &a demo\nother: *a\n---\nBody")
    assert alias.status == "error"
    assert alias.error == "frontmatter aliases are not allowed"

    non_text = parse_skill_frontmatter(None)
    assert non_text.status == "none"
    assert non_text.body == ""


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.skill_frontmatter_judgement as contract
    from src.common.skill_frontmatter import parse_skill_frontmatter

    def boom(*args, **kwargs):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "judge", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        parse_skill_frontmatter("---\nname: x\n---\nBody")
