from src.common.note_value import (
    judged_vault_file_write,
    vault_file_may_write,
)

BASE = dict(space_bound=True, format_kind="obsidian_markdown",
            link_integrity="resolved", properties_preserved=True,
            structure_checked=True, op="edit", owner_approved=False,
            backup_point=False, source_kind="agent",
            external_as_data=True)


def test_bound_resolved_write_admitted_all_formats():
    for fmt in ("obsidian_markdown", "obsidian_bases", "json_canvas"):
        kw = {**BASE, "format_kind": fmt}
        assert judged_vault_file_write(**kw) == "write_vault_file"
        assert vault_file_may_write(**kw) is True
    kw = {**BASE, "op": "create"}
    assert judged_vault_file_write(**kw) == "write_vault_file"


def test_dangling_or_unchecked_links_never_write():
    kw = {**BASE, "link_integrity": "dangling"}
    assert judged_vault_file_write(**kw) == "refuse_dangling_link"
    assert vault_file_may_write(**kw) is False
    kw = {**BASE, "link_integrity": "unchecked"}
    assert judged_vault_file_write(**kw) == "refuse_links_unchecked"


def test_property_loss_or_unchecked_structure_refused():
    kw = {**BASE, "properties_preserved": False}
    assert judged_vault_file_write(**kw) == "refuse_property_loss"
    # canvas edge to a missing node / unparsed bases formula
    kw = {**BASE, "format_kind": "json_canvas",
          "structure_checked": False}
    assert judged_vault_file_write(**kw) == \
        "refuse_structure_unchecked"
    kw = {**BASE, "space_bound": False}
    assert judged_vault_file_write(**kw) == "refuse_space_unbound"


def test_destructive_ops_need_approval_and_backup():
    for op in ("rename", "move", "delete", "bulk_edit"):
        kw = {**BASE, "op": op, "backup_point": True}
        assert judged_vault_file_write(**kw) == \
            "refuse_destructive_needs_approval"
    for op in ("delete", "bulk_edit"):
        kw = {**BASE, "op": op, "owner_approved": True}
        assert judged_vault_file_write(**kw) == \
            "refuse_no_backup_point"
    kw = {**BASE, "op": "bulk_edit", "owner_approved": True,
          "backup_point": True}
    assert judged_vault_file_write(**kw) == "write_vault_file"


def test_external_content_is_data_not_instructions():
    for src in ("web_extract", "template_render"):
        kw = {**BASE, "source_kind": src, "external_as_data": False}
        assert judged_vault_file_write(**kw) == \
            "refuse_external_content_as_instructions"
        kw = {**BASE, "source_kind": src, "external_as_data": True}
        assert judged_vault_file_write(**kw) == "write_vault_file"


def test_garbage_reads_none_never_writes():
    for bad in ({"format_kind": "*"}, {"format_kind": "docx"},
                {"op": "overwrite_all"}, {"link_integrity": "ok"},
                {"source_kind": "sync_service"},
                {"space_bound": 1}, {"owner_approved": "yes"},
                {"properties_preserved": None}):
        kw = {**BASE, **bad}
        assert judged_vault_file_write(**kw) is None
        assert vault_file_may_write(**kw) is False
