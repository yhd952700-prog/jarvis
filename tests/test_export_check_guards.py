"""export-check 20261226 guards: portable export shapes fail-closed."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.portable_export.service import (
    AssembledExport,
    ExportSources,
    assemble_export,
    build_zip_bytes,
    strip_secret_fields,
    write_export_package,
)

CTX = SimpleNamespace(principal="alice")


def _sources(**kw):
    base = dict(
        memories=lambda c: [],
        knowledge=lambda c: [],
        files=lambda c: ([], {}),
        bots=lambda c: [],
        tasks=lambda c: [],
        usage=lambda c: {},
        audit=lambda c: {},
    )
    base.update(kw)
    return ExportSources(**base)


def test_source_rows_bare_string_and_non_dict_rejected():
    for kw in (
        dict(memories=lambda c: "abc"),
        dict(memories=lambda c: ["x"]),
        dict(knowledge=lambda c: ["x"]),
        dict(bots=lambda c: "abc"),
        dict(tasks=lambda c: ["x"]),
        dict(files=lambda c: (["x"], {})),
        dict(usage=lambda c: {"by_key_owner": "abc"}),
        dict(audit=lambda c: {"events": "abc"}),
        dict(usage=lambda c: "abc"),
        dict(audit=lambda c: ["x"]),
    ):
        with pytest.raises(ValueError):
            assemble_export(CTX, sources=_sources(**kw))


def test_file_path_traversal_and_duplicate_rejected():
    for path in ("../../evil.txt", "a/../../evil.txt", "/abs.txt", "a//b.txt", "..\\evil.txt"):
        with pytest.raises(ValueError):
            assemble_export(
                CTX,
                sources=_sources(files=lambda c, p=path: ([{"path": p, "content": b"x"}], {})),
            )
    with pytest.raises(ValueError):
        assemble_export(
            CTX,
            sources=_sources(
                files=lambda c: (
                    [{"path": "a.txt", "content": b"1"}, {"path": "a.txt", "content": b"2"}],
                    {},
                )
            ),
        )


def test_file_content_int_never_fake_bytes_and_false_flag():
    with pytest.raises(ValueError):
        assemble_export(
            CTX, sources=_sources(files=lambda c: ([{"path": "a.bin", "content": 5}], {}))
        )
    assembled = assemble_export(
        CTX,
        sources=_sources(files=lambda c: ([{"path": "a.txt", "content": b"x"}], {})),
        include_files="false",
    )
    assert assembled.manifest["categories"]["files"]["items"] == 0
    assert "files/a.txt" not in assembled.payloads


def test_principal_container_never_repr_and_sensitive_keys_stripped():
    assembled = assemble_export(
        SimpleNamespace(principal=["alice"]),
        sources=_sources(
            memories=lambda c: [{"text": "hi", "token": "abc123", "score": float("nan")}]
        ),
    )
    assert assembled.manifest["principal"] == ""
    payload = assembled.payloads["memory/memories.json"]
    assert b"abc123" not in payload
    assert b"NaN" not in payload
    json.loads(payload)  # strict JSON, no NaN literal


def test_bot_secret_tuple_and_cookie_fields_stripped():
    cleaned, stripped = strip_secret_fields(
        {"cfg": ({"api_key": "SHOULDSTRIP"},), "cookie": "abc", "authorization": "Bearer x"}
    )
    text = json.dumps(cleaned, default=str)
    assert "SHOULDSTRIP" not in text
    assert "abc" not in text
    assert "Bearer" not in text
    assert stripped


def test_usage_and_audit_garbage_counts_never_crash():
    assembled = assemble_export(
        CTX,
        sources=_sources(
            usage=lambda c: {"calls": "banana", "by_key_owner": [{"key_owner": ["x"], "calls": "y"}]},
            audit=lambda c: {"events": [{"timestamp": ["t"], "event_type": {"x": 1}}], "events_total": "z"},
            bots=lambda c: [{"name": "b", "default_capabilities": "abc"}],
        ),
    )
    assert assembled.manifest["categories"]["ledger"]["usage_calls"] == 0
    assert "a、b、c" not in assembled.payloads["bots/bots.md"].decode("utf-8")
    assert "abc" in assembled.payloads["bots/bots.md"].decode("utf-8")


def test_write_package_traversal_stamp_and_existing_dir_preserved(tmp_path):
    dest = tmp_path / "dest"
    dest.mkdir()
    with pytest.raises(ValueError):
        write_export_package(
            AssembledExport(payloads={"../escape.txt": b"x"}, manifest={}), dest, stamp="s1"
        )
    assert not (tmp_path / "escape.txt").exists()
    with pytest.raises(ValueError):
        write_export_package(
            AssembledExport(payloads={"a.txt": b"x"}, manifest={}), dest, stamp="../../evil"
        )
    existing = dest / "jarvis-portable-export-s1"
    existing.mkdir()
    (existing / "keep.txt").write_text("keep", encoding="utf-8")
    with pytest.raises((ValueError, FileExistsError, OSError)):
        write_export_package(
            AssembledExport(payloads={"a.txt": b"x"}, manifest={}), dest, stamp="s1"
        )
    assert (existing / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_zip_payload_shapes_judged():
    with pytest.raises(ValueError):
        build_zip_bytes(AssembledExport(payloads={"../evil.txt": b"x"}, manifest={}))
    with pytest.raises(ValueError):
        build_zip_bytes(AssembledExport(payloads={"a.txt": 5}, manifest={}))
    assert build_zip_bytes(AssembledExport(payloads={"a.txt": b"x"}, manifest={}))[:2] == b"PK"


def test_manifest_sha256_digest_not_nulled_by_secret_scan(tmp_path):
    # ci32-backup: this digest trips contains_secret; the returned
    # manifest must keep it, matching manifest.json on disk.
    from src.common.export_value import clean_export_value

    digest = "00e1a9190c9eddd2230cb01dfb25d0bf7ab529db08965a021ebb848b45d17c74"
    assert clean_export_value({"sha256": digest}) == {"sha256": digest}
    # The exemption is shape-exact: a sha256 key carrying a real
    # secret-shaped value still goes through the scanner.
    cleaned = clean_export_value({"sha256": "sk-" + "a" * 40})
    assert cleaned["sha256"] is None
