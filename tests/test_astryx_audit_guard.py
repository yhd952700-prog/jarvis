"""Astryx audit guard (queue 144, design learned).

meta/astryx: Meta design system, MIT, beta, 150+ accessible
React 19 components, StyleX authored invisible to consumers,
theme as CSS custom property overrides, dark mode, typed
props, same docs/CLI for humans and agents, swizzle ejects
component source to own, guidance over enforcement (passed
values render as-is). Jarvis stricter: registered component
only, exact pinned version (beta churn, no latest/canary),
theme tokens only, light and dark both, accessible label,
typed props validated not rendered blind, swizzle needs
owner approval, console shape never overridden, garbage
None never renders.
"""
from src.common.render_value import (
    design_component_may_render,
    judged_design_system_component,
)

GOOD = dict(
    space_id="space-1",
    component="button",
    version="0.7.16",
    theme_tokens_only=True,
    light_mode=True,
    dark_mode=True,
    accessible_label=True,
    typed_props_valid=True,
    swizzle=False,
    swizzle_approved=False,
    overrides_shape=False,
    agent_docs_same_source=True,
)


def test_registered_component_renders():
    assert judged_design_system_component(**GOOD) == "render"
    assert design_component_may_render(**GOOD) is True
    for comp in ("input", "dialog", "table", "tabs", "menu",
                 "toast", "card", "form", "navigation"):
        assert judged_design_system_component(
            **{**GOOD, "component": comp}) == "render"


def test_beta_version_must_be_pinned():
    for bad in ("latest", "canary", "*", "^0.7.16", "~0.7",
                ">=0.7.16", ""):
        assert judged_design_system_component(
            **{**GOOD, "version": bad}
        ) == "refuse_unpinned_version"
    assert judged_design_system_component(
        **{**GOOD, "component": "carousel"}
    ) == "refuse_unregistered_component"
    assert judged_design_system_component(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_theme_modes_and_accessibility():
    assert judged_design_system_component(
        **{**GOOD, "theme_tokens_only": False}
    ) == "refuse_theme_not_tokens"
    assert judged_design_system_component(
        **{**GOOD, "dark_mode": False}
    ) == "refuse_single_mode"
    assert judged_design_system_component(
        **{**GOOD, "light_mode": False}
    ) == "refuse_single_mode"
    assert judged_design_system_component(
        **{**GOOD, "accessible_label": False}
    ) == "refuse_no_accessible_label"


def test_guidance_over_enforcement_refused():
    assert judged_design_system_component(
        **{**GOOD, "typed_props_valid": False}
    ) == "refuse_invalid_props_rendered"
    assert judged_design_system_component(
        **{**GOOD, "overrides_shape": True}
    ) == "refuse_shape_override"
    assert judged_design_system_component(
        **{**GOOD, "agent_docs_same_source": False}
    ) == "refuse_agent_docs_diverged"
    assert judged_design_system_component(
        **{**GOOD, "swizzle": True}
    ) == "refuse_swizzle_unapproved"
    assert judged_design_system_component(
        **{**GOOD, "swizzle": True, "swizzle_approved": True}
    ) == "render"


def test_garbage_none_never_renders():
    for bad in (None, True, 5, [], {}):
        assert judged_design_system_component(
            **{**GOOD, "component": bad}) is None
        assert design_component_may_render(
            **{**GOOD, "version": bad}) is False
    assert judged_design_system_component(
        **{**GOOD, "dark_mode": 1}) is None
