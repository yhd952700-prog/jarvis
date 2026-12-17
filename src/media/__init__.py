"""图片/视频生成（能力阶段，宪章决定 ④ 第四项）。

出图：Pollinations（云端免费免 Key）+ PIL 程序化渲染（离线 fallback）；
视频：本机 ffmpeg Ken Burns 图片转视频；云端文生视频未提供（Phase 4
stubs 线已删接口位置与价目表，不留“配个 Key 就能用”的壳）。
"""

from src.media.providers import (
    MediaImage,
    generate_image,
    list_providers,
    media_out_dir,
)
from src.media.video import MediaVideo, image_to_video

__all__ = [
    "MediaImage",
    "MediaVideo",
    "generate_image",
    "image_to_video",
    "list_providers",
    "media_out_dir",
]
