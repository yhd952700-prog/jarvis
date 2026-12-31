import hashlib, json
from PIL import Image

def test_images_webp_real_files(tmp_path):
    from src.documents.image_job import convert_images_webp
    src = tmp_path/"src"; out = tmp_path/"out"; src.mkdir()
    Image.new("RGBA",(64,48),(255,0,0,128)).save(src/"a.png")
    Image.new("RGB",(32,32),(0,255,0)).save(src/"b.jpg")
    (src/"bad.png").write_bytes(b"not an image")
    (src/"note.txt").write_text("x")
    m = convert_images_webp(src,out)
    assert m["converted"]==2 and m["failed"]==1 and m["skipped"]==1
    for name,size in (("a.webp",(64,48)),("b.webp",(32,32))):
        data=(out/name).read_bytes()
        assert data[:4]==b"RIFF" and data[8:12]==b"WEBP"
        with Image.open(out/name) as im:
            assert im.format=="WEBP" and im.size==size
    man=json.loads((out/"manifest.json").read_text())
    e=[x for x in man["files"] if x["status"]=="converted"][0]
    assert hashlib.sha256((out/e["output"]).read_bytes()).hexdigest()==e["output_sha256"]

def test_images_out_inside_src_refused(tmp_path):
    from src.documents.image_job import convert_images_webp
    import pytest
    src=tmp_path/"src"; src.mkdir()
    with pytest.raises(ValueError):
        convert_images_webp(src,src/"out")
