"""A22 guard: zip members are never whole-read unbounded.

Excel minimal reader reuses the spreadsheet declared-size authority
(150MiB) before parsing; export-archive verification caps member
count, bounds the manifest read and streams checksum hashing;
file-manifest hashing streams members instead of ``archive.read``.
"""
from __future__ import annotations

import hashlib
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_no_unbounded_archive_reads() -> None:
    for rel in ("src/gateway/be_suggest_c.py",
                "src/upgrade/filemanifest.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "archive.read(" not in text, rel
    excel = (ROOT / "plugins/excel/excel_plugin.py").read_text(
        encoding="utf-8")
    # import + both entry points (list_sheets, minimal reader)
    assert excel.count("check_xlsx_zip_declared_size") >= 3


def test_file_manifest_streams_members(tmp_path: Path) -> None:
    from src.upgrade.filemanifest import build_file_manifest_for_zip

    payload = b"x" * (3 * 1024 * 1024)
    path = tmp_path / "pkg.zip"
    path.write_bytes(_zip_bytes({"a.bin": payload, "b.txt": b"hi"}))
    entries = build_file_manifest_for_zip(path)
    by_path = {row["path"]: row for row in entries}
    assert by_path["a.bin"]["size"] == len(payload)
    assert by_path["a.bin"]["sha256"] == hashlib.sha256(payload).hexdigest()
    assert by_path["b.txt"]["size"] == 2


def test_export_archive_member_cap() -> None:
    from src.gateway.be_suggest_c import verify_export_archive

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for index in range(10002):
            archive.writestr(f"f{index}.txt", b"")
    out = verify_export_archive(buffer.getvalue())
    assert out["ok"] is False
    assert out["members"] == 10002


def test_excel_bomb_rejected_before_parse(tmp_path: Path) -> None:
    from plugins.excel.excel_plugin import ExcelPlugin, PluginExecutionError

    plugin = object.__new__(ExcelPlugin)
    plugin._has_openpyxl = False
    plugin._call_count = 0
    plugin._ensure_active = lambda: None
    plugin._increment_call_count = lambda: None
    bomb = tmp_path / "bomb.xlsx"
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", b"\0" * (151 * 1024 * 1024))
    result = plugin._read_xlsx_minimal(bomb, None, True, 1, None)
    assert result.rows == []
    assert result.warnings
    try:
        plugin.list_sheets(str(bomb))
    except PluginExecutionError:
        pass
    else:  # pragma: no cover
        raise AssertionError("list_sheets accepted a zip bomb")
