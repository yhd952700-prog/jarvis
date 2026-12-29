"""Design generation judgement sole authority.

stitch-skills audit (queue 145, Apache-2.0 design learned):
google-labs-code/stitch-skills ships 16 Agent Skills in 3
plugins (design/build/utilities) driving Google Stitch
through its remote MCP server to generate/edit screens,
extract design systems, upload local assets and turn designs
into code. The skills are Apache-2.0; the hosted Stitch
service and its API key are not taken. Jarvis admits
external design generation only under stricter discipline:
bound to a named Space, registered provider and skill only,
remote MCP and local-asset upload need owner approval, the
API key comes only from the vault or environment (never
committed, inline or read out of local config), a design
system must be bound, the locked workbench shape must be
checked, owner screenshot review must be planned before
anything ships, variants/screens are bounded, publishing
needs owner approval. Garbage reads None and never
generates.
"""
from __future__ import annotations

__all__ = [
    "DESIGN_PROVIDERS",
    "DESIGN_SKILLS",
    "DESIGN_KEY_SOURCES",
    "DESIGN_MAX_VARIANTS",
    "DESIGN_MAX_SCREENS",
    "judged_design_generation",
    "design_may_generate",
]

DESIGN_PROVIDERS = ("stitch", "local")
DESIGN_SKILLS = (
    "generate-design",
    "code-to-design",
    "design-to-code",
    "manage-design-system",
    "extract-design-md",
    "extract-static-html",
    "upload-to-stitch",
)
DESIGN_KEY_SOURCES = ("vault", "env", "none")
DESIGN_MAX_VARIANTS = 8
DESIGN_MAX_SCREENS = 50


def judged_design_generation(*, space_id, provider, skill,
                             remote_mcp, remote_approved,
                             api_key_source,
                             uploads_local_assets,
                             upload_approved,
                             design_system_bound,
                             shape_check_planned,
                             owner_review_planned,
                             variants, screens,
                             publish, publish_approved):
    if type(space_id) is not str or type(provider) is not str \
            or type(skill) is not str \
            or type(api_key_source) is not str:
        return None
    if type(variants) is not int or type(screens) is not int:
        return None
    if variants < 0 or screens < 0:
        return None
    for flag in (remote_mcp, remote_approved,
                 uploads_local_assets, upload_approved,
                 design_system_bound, shape_check_planned,
                 owner_review_planned, publish,
                 publish_approved):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if provider not in DESIGN_PROVIDERS:
        return "refuse_unregistered_provider"
    if skill not in DESIGN_SKILLS:
        return "refuse_unregistered_skill"
    if remote_mcp and not remote_approved:
        return "refuse_remote_unapproved"
    if uploads_local_assets and not upload_approved:
        return "refuse_upload_unapproved"
    if api_key_source not in DESIGN_KEY_SOURCES:
        return "refuse_key_source"
    if remote_mcp and api_key_source == "none":
        return "refuse_key_source"
    if not design_system_bound:
        return "refuse_no_design_system"
    if not shape_check_planned:
        return "refuse_no_shape_check"
    if not owner_review_planned:
        return "refuse_no_owner_review"
    if not 1 <= variants <= DESIGN_MAX_VARIANTS:
        return "refuse_variants_out_of_bounds"
    if not 1 <= screens <= DESIGN_MAX_SCREENS:
        return "refuse_screens_out_of_bounds"
    if publish and not publish_approved:
        return "refuse_publish_unapproved"
    return "generate"


def design_may_generate(**kwargs) -> bool:
    return judged_design_generation(**kwargs) == "generate"
