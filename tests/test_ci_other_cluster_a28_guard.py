"""Guard: image/video decode is pixel-capped before expansion.

screen_privacy and media/providers already judged pixels before
decode, but the same shape survived elsewhere: image_batch loaded
the whole image before its 40MP check, documents image_job (5
faces) and oss_tools image convert had no pixel cap at all (the
50MiB file cap does not stop a small file declaring huge
dimensions), the image plugin opened 10 faces uncapped, qrcode
decoded via cv2/pyzbar uncapped, and the video plugin read frames
before checking frame size. A small crafted file could expand
hundreds of MB in memory. All faces now cap at 40MP (16MP for
video frames, media_value MAX_PIXELS) before decode.
"""
import ast
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _src(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_pixel_cap_before_decode_faces():
    batch = _src("src/ai/image_batch.py")
    assert batch.index("pixel_over = width * height") < batch.index(
        "im.load()")

    job = _src("src/documents/image_job.py")
    assert "MAX_PIXELS = 40_000_000" in job
    assert job.count("_load_bounded(im)") == 5
    assert "im.load()" in job.split("def _load_bounded")[1].split(
        "\n\n\n")[0]
    assert job.count("im.load()") == 1  # only inside the helper

    oss = _src("src/ai/tools/oss_tools.py")
    assert oss.index("img.width * img.height > 40_000_000") < oss.index(
        "img.load()")

    plugin = _src("plugins/image/image_plugin.py")
    assert "with Image.open(" not in plugin
    assert plugin.count("with _open_bounded(") == 10
    assert "_MAX_PIXELS = 40_000_000" in plugin

    qr = _src("plugins/qrcode/qrcode_plugin.py")
    assert qr.count("40_000_000") >= 2  # cv2 probe + pyzbar face
    assert qr.index("40_000_000") < qr.index("img = cv2.imread")

    video = _src("plugins/video/video_plugin.py")
    assert video.count("if not _capture_dims_ok(cap, cv2):") == 3


def test_no_uncapped_image_open_sites():
    # Every Image.open in src/plugins is either capped in place,
    # capped by its caller/probe, or header-only. A new site must
    # be added here with its reason, not silently uncapped.
    allowed = {
        # DecompressionBombWarning as error, no pixel load.
        "src/common/image_format.py": 2,
        # Pixel cap before transpose.
        "src/common/screen_privacy.py": 1,
        # Pixel cap before load.
        "src/media/providers.py": 1,
        # Caller pixel-checks before render; other is header-only.
        "src/media/video.py": 2,
        # Probe pixel-checks before decode.
        "src/ocr/__init__.py": 1,
        # Capped in place (this batch).
        "src/ai/image_batch.py": 1,
        "src/ai/tools/oss_tools.py": 1,
        "src/documents/image_job.py": 5,
        # Only inside _open_bounded helper.
        "plugins/image/image_plugin.py": 1,
        # cv2 header probe + pyzbar face cap.
        "plugins/qrcode/qrcode_plugin.py": 2,
    }
    found = {}
    for base in ("src", "plugins"):
        for path in sorted((ROOT / base).rglob("*.py")):
            if "dual_engine" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            count = 0
            for node in ast.walk(tree):
                if (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "open"
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id in ("Image", "_PILImage")):
                    count += 1
            if count:
                found[path.relative_to(ROOT).as_posix()] = count
    assert found == allowed


def _bomb_png(width=10000, height=10000):  # 100MP > 40MP cap
    # Valid PNG signature + IHDR declaring huge dimensions, no
    # pixel data: header parses, decode would expand/fail.
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IEND", b""))


def test_image_job_refuses_bomb_before_decode(tmp_path):
    from src.documents.image_job import convert_images_webp

    src = tmp_path / "in"
    src.mkdir()
    (src / "bomb.png").write_bytes(_bomb_png())
    out = tmp_path / "out"
    result = convert_images_webp(src, out)
    assert result["failed"] == 1
    assert result["converted"] == 0
    assert "像素超上限" in result["files"][0]["error"]


def test_image_job_normal_image_still_converts(tmp_path):
    from PIL import Image

    from src.documents.image_job import convert_images_webp

    src = tmp_path / "in"
    src.mkdir()
    Image.new("RGB", (8, 8), (255, 0, 0)).save(src / "ok.png")
    out = tmp_path / "out"
    result = convert_images_webp(src, out)
    assert (out / "ok.webp").is_file()
    assert result["converted"] == 1
