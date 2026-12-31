import hashlib, json
from src.documents.markdown_job import convert_markdown_folder

def test_markdown_to_html_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "报告2026.md").write_text("# 标题一\n\n正文 **加粗** 与 [链接](https://example.com)\n\n- 甲\n- 乙\n\n<script>alert(1)</script>\n", encoding="utf-8")
    (src / "坏文件.md").write_bytes(b"\xff\xfe\x00bad")
    (src / "跳过.png").write_bytes(b"\x89PNG")
    out = tmp_path / "out"
    m = convert_markdown_folder(src, out)
    html = (out / "报告2026.html").read_text(encoding="utf-8")
    assert m["converted"] == 1 and m["failed"] == 1 and m["skipped"] == 1
    assert "<h1>标题一</h1>" in html and "<strong>加粗</strong>" in html
    assert '<a href="https://example.com">链接</a>' in html and "<li>甲</li>" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<!DOCTYPE html>" in html and 'charset="utf-8"' in html
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    entry = [e for e in man["entries"] if e["status"] == "converted"][0]
    assert entry["output_sha256"] == hashlib.sha256((out / "报告2026.html").read_bytes()).hexdigest()

def test_markdown_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.md").write_text("# x", encoding="utf-8")
    try:
        convert_markdown_folder(src, src / "out"); assert False
    except ValueError:
        pass
