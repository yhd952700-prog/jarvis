"""Pillow ICO 唯一权威等价/负测（全球扩展第十批分片 A）。

此前 ``src/desktop/tray.write_state_icon`` 手写 ICO 编码器（ICONDIR +
32bpp DIB + AND 掩码逐像素拼装），注释理由是「不用 Pillow / 不引入新
依赖」；Pillow 现已是运行期直接声明（pyproject ``Pillow>=13.0.0``、
锁 pillow==13.0.0、media 面顶层 import PIL），该理由过期。本测试钉住
替换后的对外契约：多尺寸条目、圆点颜色/透明角、非法输入 fail-closed、
手写编码器不再存在。
"""
from __future__ import annotations

import struct
from pathlib import Path

import pytest
from PIL import Image

from src.desktop import tray

REPO_ROOT = Path(__file__).resolve().parent.parent


def _ico_entries(data: bytes) -> list[tuple[int, int, int]]:
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1)
    entries = []
    for index in range(count):
        base = 6 + 16 * index
        width = data[base] or 256
        height = data[base + 1] or 256
        bytes_in_res, offset = struct.unpack("<II", data[base + 8 : base + 16])
        assert 0 < bytes_in_res
        assert 6 + 16 * count <= offset
        assert offset + bytes_in_res <= len(data)
        entries.append((width, height, offset))
    return entries


@pytest.mark.parametrize("state,rgb", sorted(tray.STATE_COLORS.items()))
def test_state_icons_multi_size_circle_contract(tmp_path: Path, state, rgb):
    path = tray.write_state_icon(tmp_path / f"{state}.ico", rgb)
    assert path == tmp_path / f"{state}.ico"
    entries = _ico_entries(path.read_bytes())
    assert [w for w, _h, _o in entries] == list(tray._ICON_SIZES)
    assert all(w == h for w, h, _o in entries)
    with Image.open(path) as icon:
        assert icon.format == "ICO"
        assert sorted(icon.ico.sizes()) == [(s, s) for s in tray._ICON_SIZES]
        largest = icon.ico.getimage((256, 256)).convert("RGBA")
    # 圆心是状态色且不透明；四角透明（圆外）。
    assert largest.getpixel((128, 128)) == (*rgb, 255)
    for corner in ((0, 0), (255, 0), (0, 255), (255, 255)):
        assert largest.getpixel(corner)[3] == 0
    # 半径约 0.44*size：0.40 处在圆内、0.48 处在圆外。
    assert largest.getpixel((128 + int(256 * 0.40), 128))[3] == 255
    assert largest.getpixel((128 + int(256 * 0.48), 128))[3] == 0


def test_custom_sizes_single_and_unsorted(tmp_path: Path):
    path = tray.write_state_icon(tmp_path / "one.ico", (10, 20, 30), sizes=(32,))
    assert [w for w, _h, _o in _ico_entries(path.read_bytes())] == [32]
    path = tray.write_state_icon(
        tmp_path / "two.ico", (10, 20, 30), sizes=(48, 16, 48)
    )
    # 重复/乱序归一为升序唯一档，不产重复条目。
    assert [w for w, _h, _o in _ico_entries(path.read_bytes())] == [16, 48]


@pytest.mark.parametrize(
    "sizes", [(), (0,), (-16,), (257,), (16, 0), ("16",), (16.5,), (True,)]
)
def test_invalid_sizes_fail_closed(tmp_path: Path, sizes):
    target = tmp_path / "bad.ico"
    with pytest.raises(ValueError):
        tray.write_state_icon(target, (1, 2, 3), sizes=sizes)
    assert not target.exists()


@pytest.mark.parametrize(
    "rgb", [(256, 0, 0), (-1, 0, 0), (1, 2), (1, 2, 3, 4), ("r", 0, 0), None]
)
def test_invalid_rgb_fail_closed(tmp_path: Path, rgb):
    target = tmp_path / "bad.ico"
    with pytest.raises(ValueError):
        tray.write_state_icon(target, rgb)
    assert not target.exists()


def test_handwritten_ico_encoder_deleted():
    source = (REPO_ROOT / "src/desktop/tray.py").read_text(encoding="utf-8")
    assert "_icon_image" not in source
    assert "BITMAPINFOHEADER" not in source
    assert "from PIL import" in source or "import PIL" in source
