import hashlib, json
from src.documents.text_job import merge_texts

def test_merge_texts_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "02-第二章.md").write_text("第二章正文\n", encoding="utf-8")
    (src / "01-第一章.txt").write_text("第一章正文\n", encoding="utf-8")
    (src / "坏文件.txt").write_bytes(b"\xff\xfe\x00bad")
    (src / "跳过.png").write_bytes(b"\x89PNG")
    out = tmp_path / "合集.md"
    m = merge_texts(src, out)
    body = out.read_text(encoding="utf-8")
    assert m["merged"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert body.index("第一章正文") < body.index("第二章正文")
    assert "01-第一章.txt" in body and "02-第二章.md" in body
    man = json.loads((tmp_path / "合集.md.manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert man["total_chars"] > 0

def test_merge_texts_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.txt").write_text("x", encoding="utf-8")
    try:
        merge_texts(src, src / "out.md"); assert False
    except ValueError:
        pass
