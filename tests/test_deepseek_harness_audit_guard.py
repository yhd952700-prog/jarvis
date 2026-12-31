"""DeepSeek Harness audit guard (queue 135, MIT design learned).

dsh: everything-is-a-plugin on Cordis; a profile is a named
composition of ordered bundles, patch layers replace whole rows
by id (later wins), sandbox and approval are independent knobs,
external plugins run trusted host code. Jarvis stricter: named
profile bound to a Space, registered bundles only in order with
the base first, patches replace whole rows and can never patch
away the approval/sandbox/spend core rows, external plugin
install is code deployment needing owner approval + exact pin +
licence check, full-access with approval-never refused, garbage
reads None and never boots.
"""
from src.common.plugin_value import (
    judged_plugin_composition,
    plugin_composition_may_boot,
)

GOOD = dict(
    profile="web",
    space_id="space-1",
    bundles=["base", "tools", "ui"],
    patch_targets=["tools.shell"],
    patch_removes=[],
    external_plugins=[],
    owner_approved_external=False,
    sandbox_mode="workspace-write",
    approval_policy="ask",
)


def test_named_composition_boots():
    assert judged_plugin_composition(**GOOD) == "boot"
    assert plugin_composition_may_boot(**GOOD) is True


def test_profile_and_space_required():
    assert judged_plugin_composition(
        **{**GOOD, "profile": "  "}) is None
    assert judged_plugin_composition(
        **{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"
    assert judged_plugin_composition(
        **{**GOOD, "space_id": ""}) is None


def test_bundles_ordered_registered_base_first():
    assert judged_plugin_composition(
        **{**GOOD, "bundles": []}) == "refuse_no_bundles"
    assert judged_plugin_composition(
        **{**GOOD, "bundles": ["tools", "base"]}) == \
        "refuse_base_not_first"
    assert judged_plugin_composition(
        **{**GOOD, "bundles": ["base", "base"]}) == \
        "refuse_duplicate_bundle"
    assert judged_plugin_composition(
        **{**GOOD, "bundles": ["base", "*"]}) == \
        "refuse_unregistered_bundle"
    assert judged_plugin_composition(
        **{**GOOD, "bundles": ["base"] * 33}) == \
        "refuse_too_many_bundles"


def test_patch_cannot_remove_core_rows():
    for row in ("approval", "sandbox", "spend-cap"):
        assert judged_plugin_composition(
            **{**GOOD, "patch_removes": [row]}) == \
            "refuse_patch_removes_core"
    assert judged_plugin_composition(
        **{**GOOD, "patch_targets": ["approval"]}) == \
        "refuse_patch_removes_core"


def test_external_plugin_is_code_deployment():
    ext = [dict(name="acme/tool", version="1.2.3",
                licence_checked=True)]
    assert judged_plugin_composition(
        **{**GOOD, "external_plugins": ext}) == \
        "refuse_external_not_approved"
    assert judged_plugin_composition(
        **{**GOOD, "external_plugins": ext,
           "owner_approved_external": True}) == "boot"
    for bad in ("latest", "^1.2.3", "~1.2", ""):
        row = [dict(name="acme/tool", version=bad,
                    licence_checked=True)]
        assert judged_plugin_composition(
            **{**GOOD, "external_plugins": row,
               "owner_approved_external": True}) == \
            "refuse_unpinned_external"
    row = [dict(name="acme/tool", version="1.2.3",
                licence_checked=False)]
    assert judged_plugin_composition(
        **{**GOOD, "external_plugins": row,
           "owner_approved_external": True}) == \
        "refuse_licence_unchecked"


def test_sandbox_and_approval_independent():
    assert judged_plugin_composition(
        **{**GOOD, "sandbox_mode": "danger-full-access",
           "approval_policy": "never"}) == \
        "refuse_full_access_no_approval"
    assert judged_plugin_composition(
        **{**GOOD, "sandbox_mode": "none"}) == \
        "refuse_unknown_sandbox"
    assert judged_plugin_composition(
        **{**GOOD, "approval_policy": "sometimes"}) == \
        "refuse_unknown_approval"


def test_garbage_reads_none():
    for key, bad in (("bundles", "base"), ("bundles", [1]),
                     ("patch_targets", "x"),
                     ("external_plugins", [1]),
                     ("owner_approved_external", 1),
                     ("profile", 3), ("sandbox_mode", None)):
        assert judged_plugin_composition(
            **{**GOOD, key: bad}) is None
        assert plugin_composition_may_boot(
            **{**GOOD, key: bad}) is False
