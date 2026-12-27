"""tools-ax guards: image/probe/docx/xlsx/sqlite/backup/http/notify.

Hughes 2026-12-27 补工具并真试能不能用。能本地真试的真试
（Pillow/ffprobe/docx/openpyxl/sqlite/zip/http 本机服务），
notify-send 本机未装如实 unavailable 不假装。
"""
import sqlite3
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from src.ai.tools.oss_tools import (
    backup_zip_create, data_openpyxl_read, data_sqlite_readonly,
    document_docx_text, image_pillow_process, media_probe_ffprobe,
    network_http_probe, notify_desktop)

IDS = {"jarvis.tools.image_pillow", "jarvis.tools.probe",
       "jarvis.tools.docx", "jarvis.tools.xlsx",
       "jarvis.tools.sqlite", "jarvis.tools.backup_zip",
       "jarvis.tools.http_probe", "jarvis.tools.notify"}
NAMES = {"image_pillow_process", "media_probe_ffprobe",
         "document_docx_text", "data_openpyxl_read",
         "data_sqlite_readonly", "backup_zip_create",
         "network_http_probe", "notify_desktop"}


def test_shape_garbage_refused():
    assert image_pillow_process("")["success"] is False
    assert image_pillow_process(123)["success"] is False
    assert image_pillow_process("x.png", out_format="exe")["success"] is False
    assert media_probe_ffprobe("")["success"] is False
    assert document_docx_text("")["success"] is False
    assert data_openpyxl_read("", max_rows=0)["success"] is False
    assert data_sqlite_readonly("", "SELECT 1")["success"] is False
    assert backup_zip_create("")["success"] is False
    assert network_http_probe("ftp://x")["success"] is False
    assert network_http_probe("http://exa mple.com")["success"] is False
    assert notify_desktop("")["success"] is False
    assert notify_desktop("t" * 200)["success"] is False


def test_image_pillow_real(tmp_path, monkeypatch):
    from PIL import Image
    src = tmp_path / "in.png"
    Image.new("RGB", (64, 32), (200, 30, 30)).save(src)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    out = image_pillow_process(str(src), out_format="jpg", max_width=16)
    assert out["success"] is True, out
    assert out["width"] == 16 and out["height"] == 8
    assert out["bytes"] > 0


def test_media_probe_real(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe not installed")
    wav = tmp_path / "tone.wav"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-f", "lavfi",
         "-i", "sine=frequency=440:duration=1", str(wav)],
        capture_output=True, timeout=60, check=True)
    out = media_probe_ffprobe(str(wav))
    assert out["success"] is True, out
    assert out["streams"] and out["streams"][0]["codec_type"] == "audio"
    assert 0.5 < out["duration_seconds"] < 2.0


def test_docx_and_xlsx_real(tmp_path):
    docx = pytest.importorskip("docx")
    openpyxl = pytest.importorskip("openpyxl")
    doc_path = tmp_path / "a.docx"
    doc = docx.Document()
    doc.add_paragraph("你好贾维斯")
    doc.save(str(doc_path))
    out = document_docx_text(str(doc_path))
    assert out["success"] is True and "你好贾维斯" in out["text"]

    xlsx_path = tmp_path / "a.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "表一"
    ws.append(["名字", "数量"])
    ws.append(["苹果", 3])
    wb.save(str(xlsx_path))
    out = data_openpyxl_read(str(xlsx_path))
    assert out["success"] is True and out["sheet"] == "表一"
    assert out["rows"][1] == ["苹果", 3]


def test_sqlite_readonly_real(tmp_path):
    db = tmp_path / "t.db"
    conn = sqlite3.connect(str(db))
    conn.execute("CREATE TABLE t (name TEXT, n INTEGER)")
    conn.execute("INSERT INTO t VALUES ('苹果', 3)")
    conn.commit()
    conn.close()
    out = data_sqlite_readonly(str(db), "SELECT name, n FROM t")
    assert out["success"] is True and out["rows"] == [["苹果", 3]]
    assert data_sqlite_readonly(
        str(db), "DELETE FROM t")["success"] is False
    assert data_sqlite_readonly(
        str(db), "SELECT 1; DROP TABLE t")["success"] is False
    out = data_sqlite_readonly(str(db), "SELECT name FROM t")
    assert out["rows"] == [["苹果"]]


def test_backup_zip_real(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("hello", encoding="utf-8")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    out = backup_zip_create(str(src), name="试备份")
    assert out["success"] is True, out
    assert out["files"] == 1 and out["bytes"] > 0
    with zipfile.ZipFile(out["path"]) as zf:
        assert zf.read("a.txt") == b"hello"


def test_http_probe_real_local():
    class Handler(BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        out = network_http_probe(
            f"http://127.0.0.1:{server.server_port}/x")
    finally:
        server.shutdown()
    assert out["success"] is True, out
    assert out["status_code"] == 200


def test_notify_honest():
    import shutil
    out = notify_desktop("贾维斯", "测试通知")
    if shutil.which("notify-send"):
        assert out["success"] is True
    else:
        assert out["success"] is False
        assert out["status"] == "unavailable"


def test_catalog_and_grades_wired():
    from src.ai.tools.plugin_tools import PLUGIN_TOOL_CATALOG, build_plugin_tools
    from src.gateway.chat_tool_settings import CHAT_TOOL_GRADES

    catalog = {c["id"]: c for c in PLUGIN_TOOL_CATALOG}
    assert IDS <= set(catalog)
    for tid in IDS:
        assert catalog[tid]["grade"] == "B"
        assert CHAT_TOOL_GRADES[tid]["default_enabled"] is False
    names = {t.name for t in build_plugin_tools()}
    assert NAMES <= names
