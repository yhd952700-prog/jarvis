"""stitch-skills audit guard (queue 145, Apache-2.0 design learned).

google-labs-code/stitch-skills: 16 Agent Skills in 3 plugins
(design/build/utilities) driving Google Stitch through its
remote MCP server to generate/edit screens and turn designs
into code. Jarvis admits external design generation only
under stricter discipline: bound to a named Space, registered
provider and skill only, remote MCP and local-asset upload
need owner approval, API key only from vault/env (never
committed or inline), a bound design system, the locked
workbench shape checked, owner screenshot review planned
before anything ships, variants/screens bounded, publishing
needs owner approval. Garbage reads None and never generates.
"""
from src.common.design_value import (
    design_may_generate,
    judged_design_generation,
)

GOOD = dict(
    space_id="space-1",
    provider="stitch",
    skill="generate-design",
    remote_mcp=True,
    remote_approved=True,
    api_key_source="vault",
    uploads_local_assets=False,
    upload_approved=False,
    design_system_bound=True,
    shape_check_planned=True,
    owner_review_planned=True,
    variants=3,
    screens=5,
    publish=False,
    publish_approved=False,
)


def test_approved_bound_design_generates():
    assert judged_design_generation(**GOOD) == "generate"
    assert design_may_generate(**GOOD) is True
    assert judged_design_generation(
        **{**GOOD, "skill": "code-to-design",
           "uploads_local_assets": True,
           "upload_approved": True,
           "api_key_source": "env",
           "variants": 8, "screens": 50,
           "publish": True,
           "publish_approved": True}) == "generate"
    assert judged_design_generation(
        **{**GOOD, "provider": "local",
           "remote_mcp": False,
           "remote_approved": False,
           "api_key_source": "none"}) == "generate"


def test_unregistered_and_unapproved_refused():
    assert judged_design_generation(
        **{**GOOD, "provider": "any-mcp"}) == \
        "refuse_unregistered_provider"
    assert judged_design_generation(
        **{**GOOD, "skill": "install-all"}) == \
        "refuse_unregistered_skill"
    assert judged_design_generation(
        **{**GOOD, "remote_approved": False}) == \
        "refuse_remote_unapproved"
    assert judged_design_generation(
        **{**GOOD, "uploads_local_assets": True}) == \
        "refuse_upload_unapproved"


def test_key_and_discipline_refused():
    assert judged_design_generation(
        **{**GOOD, "api_key_source": "committed"}) == \
        "refuse_key_source"
    assert judged_design_generation(
        **{**GOOD, "api_key_source": "inline"}) == \
        "refuse_key_source"
    assert judged_design_generation(
        **{**GOOD, "design_system_bound": False}) == \
        "refuse_no_design_system"
    assert judged_design_generation(
        **{**GOOD, "shape_check_planned": False}) == \
        "refuse_no_shape_check"
    assert judged_design_generation(
        **{**GOOD, "owner_review_planned": False}) == \
        "refuse_no_owner_review"


def test_bounds_and_publish_refused():
    assert judged_design_generation(
        **{**GOOD, "variants": 9}) == "refuse_variants_out_of_bounds"
    assert judged_design_generation(
        **{**GOOD, "screens": 51}) == "refuse_screens_out_of_bounds"
    assert judged_design_generation(
        **{**GOOD, "screens": 0}) == "refuse_screens_out_of_bounds"
    assert judged_design_generation(
        **{**GOOD, "publish": True}) == "refuse_publish_unapproved"
    assert judged_design_generation(
        **{**GOOD, "space_id": "*"}) == "refuse_unnamed_space"


def test_garbage_reads_none_never_generates():
    assert judged_design_generation(
        **{**GOOD, "variants": True}) is None
    assert judged_design_generation(
        **{**GOOD, "remote_mcp": "yes"}) is None
    assert judged_design_generation(
        **{**GOOD, "space_id": None}) is None
    assert design_may_generate(**{**GOOD, "screens": -1}) is False
