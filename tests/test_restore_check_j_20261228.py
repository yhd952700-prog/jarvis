"""restore-check-j: variant/wrapped identity, labelled PII,
wrapped vocab phantom, variant path, shadow wrapped keys."""
from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    judged_collection, judged_drill_evidence_ok, judged_restore_id,
    judged_row_text, judged_sources)


def test_variant_wrapped_namespace_identity_refused():
    for bad in ("alice•bob", "alice⁄bob", "alice⧵bob", "[alice]",
                "«alice»", "alice•", "a\u0336lice", "subject:alice",
                "login:alice", "human•alice", "agent•alice"):
        assert judged_restore_id(bad) is None, bad
        assert judged_sources([bad]) is None, bad
    trash = clean_trash_record(
        {"backup_id": "alice•bob", "space_id": "[s1]",
         "account": "subject:alice"})
    assert trash["backup_id"] == trash["space_id"] == ""
    assert trash["account"] == ""
    for good in ("alice.bob", "mary-ann", "café", "read:docs",
                 "llama3:8b"):
        assert judged_restore_id(good) == good, good


def test_labelled_pii_metadata_refused():
    for bad in ("身份证号: 110101199001011234", "手机号: 13800138000",
                "voter id: ABC123456", "取件码: 123456"):
        assert judged_row_text({"note": bad}, "note") == "", bad
        assert not judged_drill_evidence_ok(
            {"checks": {"a": {"ok": True, "note": bad}}}), bad
        record = clean_drill_record(
            {"ok": True, "backup_id": "b1", "restored_files": 1,
             "restored_bytes": 1, "note": bad},
            at="2026-01-01T00:00:00")
        assert record["ok"] is False, bad
        assert clean_archive_data({"data": {"src": {
            "exists": True, "type": "file", "content": "hi",
            "note": bad}}}) is None, bad
    assert judged_row_text({"note": "password manager"}, "note")
    assert judged_row_text({"note": "token count is 3"}, "note")


def test_wrapped_vocab_reads_true_word():
    assert judged_collection("[auto]") == "auto"
    assert judged_collection("aut0") == "auto"
    assert judged_collection("auto。") == "auto"
    assert judged_collection("[pre-restore]") == "pre-restore"
    assert judged_collection("garbage") is None
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "[file]", "content": "hi"}}})
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "status": "[passed]"})


def test_variant_path_and_shadow_wrapped_key_refused():
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "files": {"a•b.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "files": {"a⧸b.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "file", "content": "hi",
        "[content]": "evil"}}}) is None
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "[ok]": False}}})
    assert not judged_drill_evidence_ok(
        {"checks": {"a•b": {"ok": True}}})
    # legit names keep
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "files": {"v1.2.txt": {"content": "x"},
                  "fish & chips.txt": {"content": "y"}}}}})


def test_case_duplicate_sources_one_identity():
    assert judged_sources(["alice", "Alice"]) == ["alice"]
    assert clean_archive_data({"data": {
        "Src": {"exists": False}, "src": {"exists": False}}}) is None
