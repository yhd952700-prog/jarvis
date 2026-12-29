"""restore-check-i: entity/injection/QP identity, encoded vocab,
archive shadow keys + extra secret + content reconciliation,
drill/evidence encoded shadow contradiction."""
import hashlib

from src.common.restore_value import (
    clean_archive_data, clean_drill_record, clean_trash_record,
    judged_collection, judged_drill_evidence_ok, judged_entry_path,
    judged_restore_id, judged_sources,
)

TOK = "A" * 24
SECRET = f"sk-{TOK}"
AT = "2026-01-01T00:00:00"


def _arc(data, **extra):
    payload = {"data": data}
    payload.update(extra)
    return clean_archive_data(payload)


def _file(**kw):
    entry = {"exists": True, "type": "file", "content": "hi"}
    entry.update(kw)
    return {"s": entry}


def test_entity_injection_identity_second_ledger():
    for bad in ("alice&ampbob", "alice&copybob", "caf&eacute;",
                "alice;bob", "alice|bob", "alice,bob",
                "alice?bob", "alice#bob", "alice。bob",
                "alice‐bob", "alice·bob", "alice=20bob",
                "%61lice", "alice\\u0062ob"):
        assert judged_restore_id(bad) is None, bad
        assert judged_sources([bad]) is None, bad
    assert clean_trash_record(
        {"account": "alice&ampbob"})["account"] == ""
    for good in ("AT&T", "café", "alice.bob", "mary-ann",
                 "docs/guide", "100% coverage"):
        assert judged_sources([good]) == [good], good


def test_encoded_vocab_reads_true_word():
    assert judged_collection("pre&#45;restore") == "pre-restore"
    assert judged_collection("pre%2drestore") == "pre-restore"
    assert judged_collection("=70re-restore") == "pre-restore"
    assert judged_collection("pre-restore") == "pre-restore"
    assert judged_collection("junk") is None
    assert _arc({"s": {"exists": True, "type": "f&#105;le",
                       "content": "hi"}}) is not None
    assert judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "status": "p&#97;ssed"})
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True}}, "status": "f&#97;iled"})


def test_archive_shadow_keys_and_extra_secret():
    assert _arc(_file()) is not None
    assert _arc(_file(), api_key=SECRET) is None
    assert _arc(_file(), note=f"=73k-{TOK}") is None
    assert clean_archive_data(
        {"data": _file(),
         "d&#97;ta": {"evil": {"exists": True, "type": "file",
                               "content": "x"}}}) is None
    assert _arc(_file(**{"exist&#115;": False})) is None
    assert _arc(_file(**{"typ&#101;": "directory"})) is None
    assert _arc(_file(api_key=SECRET)) is None
    assert _arc({"s": {"exists": False, "type": "file",
                       "files": {"x": {"content": SECRET}}}}) is None
    assert _arc({"s": {"exists": True, "type": "directory",
                       "files": {"alice&ampbob.txt":
                                 {"content": "1"}}}}) is None


def test_archive_content_reconciled():
    assert _arc(_file(size_bytes=2)) is not None
    assert _arc(_file(size_bytes=999)) is None
    digest = hashlib.sha256(b"hi").hexdigest()
    assert _arc(_file(sha256=digest)) is not None
    assert _arc(_file(sha256="0" * 64)) is None
    assert _arc(_file(content_b64="aGk=")) is None  # both spellings
    only_b64 = {"s": {"exists": True, "type": "file",
                      "content_b64": "aGk=", "size_bytes": 2}}
    assert _arc(only_b64) is not None


def test_drill_evidence_encoded_shadow_contradiction():
    base = {"ok": True, "backup_id": "b1", "restored_files": 1,
            "restored_bytes": 1}
    assert clean_drill_record(dict(base), at=AT)["ok"] is True
    assert clean_drill_record(
        {**base, "&#111;k": False}, at=AT)["ok"] is False
    assert clean_drill_record(
        {**base, "detail": {"api_key": SECRET}}, at=AT)["ok"] is False
    assert clean_drill_record(
        {**base, "detail": {"note": "plain"}}, at=AT)["ok"] is True
    assert not judged_drill_evidence_ok(
        {"checks": {"a": {"ok": True, "&#111;k": False}}})
    assert judged_drill_evidence_ok({"checks": {"a": {"ok": True}}})


def test_path_shadow_traversal():
    for bad in ("..&#47;evil", "。。/evil", "..／evil",
                "alice&ampbob.txt", f"=73k-{TOK}"):
        assert judged_entry_path(bad) is None, bad
    for good in ("docs/guide.txt", "café.txt", "a b.txt",
                 "/tmp/x.txt"):
        assert judged_entry_path(good) == good, good
