"""头像图片编辑契约（fe-suggest2-c，2026-12-19）。

建议 #8：选图 -> 裁剪缩放平移 + 圆形预览 + 压缩 -> adapter 单
通道真接后端头像接口。裁剪核心 react-easy-crop 6.2.5（MIT）唯一
权威；旧直传原图形态删除。本文件锁：

1. 编辑器源契约（圆形裁剪/缩放/压缩上限/预览/禁运行时注入样式）；
2. profile 选图先进编辑器、确认后才上传，未接 adapter 时不显
   上传入口（删旧未接文案/静默返回）；
3. 作者源计数 innerHTML0/data-act0/addEventListener0/!important0；
4. 后端头像三端点全走 Space/owner 门，压缩产物（WebP）过后端
   校验，非 owner set/clear 负测。
"""

from __future__ import annotations

import io
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "frontend/src/workbench/avatar-editor.tsx"
PROFILE = ROOT / "frontend/src/workbench/profile-island.tsx"
INDEX = ROOT / "ui2-clean/index.html"
WORKBENCH_API = ROOT / "src/gateway/workbench.py"


def test_editor_crop_core_and_compression_contract():
    src = EDITOR.read_text(encoding="utf-8")
    assert 'from "react-easy-crop"' in src
    assert 'cropShape="round"' in src
    assert "aspect={1}" in src
    assert "onCropChange={setCrop}" in src  # 平移
    assert "onZoomChange={setZoom}" in src  # 缩放（滚轮/捏合）
    assert 'type="range"' in src  # 缩放滑杆（手机可用）
    assert "disableAutomaticStylesInjection" in src
    assert "jc-avatar-preview" in src  # 圆形预览
    assert "Math.min(512" in src  # 压缩边长上限
    assert '"image/webp", 0.85' in src  # 压缩格式/质量
    assert '"image/jpeg", 0.88' in src  # 无 WebP 编码浏览器回退
    # 编辑器只产 File，不直发请求：上传单通道在 host adapter。
    assert "fetch(" not in src
    assert "XMLHttpRequest" not in src


def test_profile_pick_opens_editor_before_upload():
    src = PROFILE.read_text(encoding="utf-8")
    assert "setPendingAvatar(file)" in src
    assert "<AvatarEditor" in src
    # 确认回调里才上传裁剪产物；选图 onChange 不再直传原图。
    confirm = src.split("onConfirm={async (cropped)")[1].split("}}")[0]
    assert "bridge.onUploadAvatar!(cropped)" in confirm
    picker = src.split('aria-label="上传自定义头像"')[1].split("</label>")[0]
    assert "onUploadAvatar(file)" not in picker
    # 未接 adapter 时不渲染上传入口（删旧未接文案/静默 return）。
    assert "{bridge.onUploadAvatar ? (" in src
    # 动图裁剪会丢帧：入口只收静态图，与编辑器校验一致。
    assert 'accept="image/png,image/jpeg,image/webp"' in src
    assert "image/gif" not in src


def test_authored_source_counts_zero():
    for path in (EDITOR,):
        src = path.read_text(encoding="utf-8")
        assert src.count("innerHTML") == 0
        assert src.count("data-act") == 0
        assert src.count("addEventListener") == 0
        assert src.count("!important") == 0
    profile = PROFILE.read_text(encoding="utf-8")
    assert profile.count("innerHTML") == 0
    assert profile.count("!important") == 0


def test_editor_styles_in_single_stylesheet():
    html = INDEX.read_text(encoding="utf-8")
    for cls in (".jc-avatar-editor{", ".jc-avatar-stage{",
                ".jc-avatar-preview{", ".reactEasyCrop_Container{",
                ".reactEasyCrop_CropAreaRound{border-radius:50%}"):
        assert cls in html, cls
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    assert author.count("!important") == 10  # bundle vendor excluded


def test_avatar_endpoints_all_space_owner_gated():
    src = WORKBENCH_API.read_text(encoding="utf-8")
    for route in ('@router.post("/bots/{bot_id}/avatar")',
                  '@router.get("/bots/{bot_id}/avatar")',
                  '@router.delete("/bots/{bot_id}/avatar")'):
        body = src.split(route, 1)[1][:900]
        assert "_visible_bot_or_404(context, bot_id, space_id)" in body, route


def test_compressed_webp_passes_backend_validation():
    from PIL import Image

    from src.workbench.store import MAX_AVATAR_BYTES, validate_avatar_bytes

    buffer = io.BytesIO()
    Image.new("RGB", (512, 512), (200, 120, 40)).save(
        buffer, "WEBP", quality=85)
    data = buffer.getvalue()
    assert len(data) < MAX_AVATAR_BYTES
    assert validate_avatar_bytes(data) == "webp"


def test_avatar_owner_negative(tmp_path):
    from src.workbench.store import WorkbenchStore

    store = WorkbenchStore(str(tmp_path / "workbench.db"))
    bot = store.create_bot("alice", {"name": "头像负测"})
    assert store.set_bot_avatar(["bob"], bot["id"]) is None
    assert store.clear_bot_avatar(["bob"], bot["id"]) is None
    assert store.set_bot_avatar(["alice"], bot["id"]) is not None
    with pytest.raises(ValueError):
        from src.workbench.store import validate_avatar_bytes

        validate_avatar_bytes(b"not an image")
