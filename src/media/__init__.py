"""图片/视频生成（能力阶段，宪章决定 ④ 第四项）。

出图：Pollinations（云端免费免 Key）+ PIL 程序化渲染（离线 fallback）；
视频：本机 ffmpeg Ken Burns 图片转视频；文生视频云端只做接口位置。
"""

from src.media.providers import (
    CLOUD_VIDEO_OPTIONS,
    MediaImage,
    generate_image,
    generate_video_cloud,
    list_providers,
    media_out_dir,
)
from src.media.video import MediaVideo, image_to_video

__all__ = [
    "CLOUD_VIDEO_OPTIONS",
    "MediaImage",
    "MediaVideo",
    "generate_image",
    "generate_video_cloud",
    "image_to_video",
    "list_providers",
    "media_out_dir",
]
