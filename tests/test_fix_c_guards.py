"""Fix batch C guards (34-item 11,12,13, 2026-12-26).

11: engineering registry cards no longer dump under the
tasks/calendar/files/memory owner pages; they live in one
collapsed advanced corner (更多工具（高级）) at the page
bottom, capability kept, fold state survives re-render.
12: registry copy in plain words (no 入口登记面/唯一权威/
Hermes 有界层/存量权威/核登记/差分隐私预算 owner jargon).
13: no demo-file entry in the real product; files empty
state points at real files.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _body_fn():
    return HTML.split("function body(mountId){", 1)[1].split(
        "\nfunction render(){", 1)[0]


def test_11_registry_in_collapsed_advanced_corner():
    body = _body_fn()
    # one collapsed advanced corner, plain summary
    assert "更多工具（高级）" in body
    assert "advTools" in HTML
    # registry cards appended into the fold, not dumped on page
    for fn in ("officeBody()", "dataBody()", "lifeBody()",
               "intelBody()", "bizBody()", "securityBody()",
               "stock16Body()", "createBody()", "musicBody()"):
        assert f"frag.appendChild({fn})" not in body, fn
        assert fn in body, fn
    # fold open state remembered across re-render
    assert "st.advTools" in HTML
    assert "toggle" in body


def test_12_registry_copy_plain_words():
    for jargon in ("入口登记面", "Hermes 有界层", "存量权威",
                   "核登记", "差分隐私预算", "未建登记"):
        assert jargon not in HTML, jargon
    # stock16 notes no longer lead with engineer authority talk
    assert "唯一权威 performance" not in HTML
    assert "唯一权威 sync" not in HTML
    assert "唯一权威 Alembic" not in HTML


def test_13_no_demo_file_entry():
    assert "添加演示文件" not in HTML
    assert "data-wk-demo-file" not in HTML
    assert "demoFiles" not in HTML
    # empty state points at real files, connected or not
    assert "任务产出或上传的文件会出现在这里" in HTML
