"""ci42-frontend guards (CI 52439047664 frontend cluster).

Root cause: author-comment trimming truncated marker suffixes, honest
copy and attribution lines that earlier guards anchor on, and the
code-copy button hand-rolled clipboard instead of the Rakazo
JarvisClean.copyText single authority. These locks keep the restored
anchors and the single-authority callsite from regressing silently.
Shape unchanged; gzip budget stays 640000 (pin <639000 in
test_frontend_gates).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
FOUNDATION = (ROOT / "ui2-clean/foundation.inline.js").read_text(
    encoding="utf-8")


def test_ci42_restored_marker_anchors():
    for marker in (
        "beauty6-b40 owner-eye",
        "unified back + breadcrumb",
        "beauty6-b65: provider-card",
        "if(_bt)_ca.appendChild(_bt)/* beauty6-b7",
        "beauty6-b8 offline spaces fallback",
        "beauty6-b8 local gen, no backend needed",
        "未连接只由连接条说一次",
        "不放假画面",
        "无事件不随机冒充：舞台只读员工 status/activity 字段。",
        "Copyright (c) 2026 OpenClaw Foundation",
        'btn.setAttribute("aria-label","返回上一级")',
    ):
        assert marker in INDEX, marker


def test_ci42_rakazo_attribution_and_copy_single_authority():
    commit = "1cf4ae3349e602973d8212eb30edb941a26698b3"
    assert commit in FOUNDATION and commit in INDEX
    for src in ("text-direction.ts", "copy-text.ts", "table-utils.ts"):
        assert src in FOUNDATION, src
    body = INDEX.split("var JC = {", 1)[1]
    assert "navigator.clipboard" not in body
    assert "JarvisClean.copyText(txt)" in INDEX
