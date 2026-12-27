"""Config residual guards (config-check-c 20261227).

Registration: docs/CONFIG-CHECK-C-20261227.md
Model-config (config-check-b) and routine-config faces not redone;
this covers advanced-config write/read shapes and config-manager
env priority / stock key shapes.
"""
import pytest

import src.workbench.advanced_config as adv
from src.workbench.advanced_config import (
    AdvancedConfigError, app_allowed, budget_status,
    collaboration_allowed, derive_memory_scope, memory_visible_to,
    skill_enabled, validate_advanced_config,
)

SECRET = {"api_key": "SECRET"}


@pytest.fixture(autouse=True)
def _ratio(monkeypatch):
    # TS ratio core may be unavailable in sparse trees; judgement
    # shape here is the config surface, not the ratio verdict.
    monkeypatch.setattr(
        adv, "bounded_ratio",
        lambda v, low=0.0, high=1.0: float(v)
        if isinstance(v, (int, float)) and not isinstance(v, bool)
        and low <= v <= high else None)


def test_write_face_containers_never_repr_into_saved_config():
    for raw in (
        {"skills_tools": {"disabled_skills": [SECRET]}},
        {"skills_tools": {"disabled_apps": "gmail"}},
        {"identity": {"position": SECRET}},
        {"collaboration": {"mode": "selected",
                           "peer_agent_ids": [SECRET]}},
        {1: {}, "x": {}},
    ):
        with pytest.raises(AdvancedConfigError) as exc:
            validate_advanced_config(raw)
        assert "SECRET" not in str(exc.value)
    cfg = validate_advanced_config(
        {"identity": {"position": "盯竞品"},
         "skills_tools": {"disabled_skills": ["翻译", "翻译"]}})
    assert cfg["identity"]["position"] == "盯竞品"
    assert cfg["skills_tools"]["disabled_skills"] == ["翻译"]


def test_collaboration_read_face_fail_closed_no_substring():
    sel = {"collaboration": {"mode": "selected",
                             "peer_agent_ids": "agent-1"}}
    assert collaboration_allowed(sel, "agent", same_space=True) is False
    assert collaboration_allowed(sel, "agent-1", same_space=True) is True
    assert collaboration_allowed(
        {"collaboration": {"mode": "bogus"}}, "any",
        same_space=True) is False
    assert collaboration_allowed("junk", "any", same_space=True) is False
    assert collaboration_allowed(
        {"collaboration": {"mode": "same_space"}}, "any",
        same_space=True) is True
    assert collaboration_allowed(
        {"collaboration": {"mode": "same_space"}}, "any",
        same_space=False) is False


def test_memory_sharing_only_real_true():
    cfg = {"model_memory": {"memory": {"company_knowledge": "false",
                                       "space_knowledge": 1,
                                       "department_shared": [True]}}}
    assert memory_visible_to(cfg, same_department=True, same_space=True,
                             same_company=True, is_self=False) is False
    assert derive_memory_scope(cfg["model_memory"]["memory"]) == "private"
    ok = {"model_memory": {"memory": {"company_knowledge": True}}}
    assert memory_visible_to(ok, same_department=False, same_space=False,
                             same_company=True, is_self=False) is True
    assert memory_visible_to("junk", same_department=True, same_space=True,
                             same_company=True, is_self=False) is False


def test_app_skill_bare_string_is_one_entry():
    cfg = {"skills_tools": {"disabled_apps": "gmail",
                            "disabled_skills": "translate"}}
    assert app_allowed(cfg, "mail") is True
    assert app_allowed(cfg, "gmail") is False
    assert skill_enabled(cfg, "trans") is True
    assert skill_enabled(cfg, "translate") is False
    assert app_allowed("junk", "gmail") is True
    assert app_allowed(cfg, "") is False
    assert skill_enabled(cfg, SECRET) is False


def test_budget_status_garbage_inputs_never_crash():
    cfg = {"budget": {"soft_limit_usd": 10, "warn_at_ratio": 0.8,
                      "monthly_token_limit": 100}}
    out = budget_status(cfg, spent_usd=SECRET, tokens_used="x",
                        unpriced_event_count=SECRET,
                        agent_id=SECRET, space_id=SECRET)
    assert out["blocks_work"] is False
    assert out["spent_usd"] is None
    out = budget_status("junk", spent_usd=float("inf"),
                        tokens_used=True)
    assert out["level"] == "ok" and out["blocks_work"] is False


def test_config_manager_env_priority_and_stock_shapes():
    from src.config_manager import ConfigManager
    cm = object.__new__(ConfigManager)
    cm._env_configs = {"AI_PROVIDER_TYPE": "envtype"}
    cm._file_configs = {"x": {1: "a", "LIUHAO_FOO": "b"}}
    cm._configs = {}
    cm._final_config = {}
    cm._apply_legacy_aliases()  # int YAML key must not crash
    assert cm._file_configs["x"]["JARVIS_FOO"] == "b"
    cm._merge_configs()
    assert cm.get("ai_provider_type") == "envtype"
    assert cm.get([]) is None
    assert ([] in cm) is False
    cm._final_config = {"a": {"b": 1}}
    cm.get_all()["a"]["b"] = 99
    assert cm._final_config["a"]["b"] == 1
    cm._final_config = {"ai_provider_type": SECRET,
                        "ai_provider_model": "m"}
    with pytest.raises(Exception):
        cm._validate_configs()
