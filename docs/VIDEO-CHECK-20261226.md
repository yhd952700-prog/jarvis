# VIDEO-CHECK 2026-12-26

范围：视频残留面 `src/ai/perception.py` _extract_video_frames/
VideoPerceiver 解码面 + `src/ai/tools/oss_tools.py`
media_convert_ffmpeg 转换面；media-check 已覆盖
image_to_video/MediaVideo/video_generate，image/vision/
multimodal/download 不重做。探针先实证（真 ffmpeg 视频 +
随机损坏 40 例 + 8000x8000 帧）。

真缺陷与修复（形状判定扩唯一权威 `src/common/media_value.py`
video_max_frames/video_frame_ok，字节判定委托 vision_value）：
1. _extract_video_frames 直调 max_frames=0 ZeroDivision、-1/True
   读 1 帧、2.9 截断、"3" TypeError、99999 无上限。现真整数
   钳 1..60，垃圾 ValueError。
2. data 非字节/空/超 64MB 原样进 PyAV 读「解不开」掩盖形状。
   现 bytes_or_none 判定。
3. 解码中途损坏 InvalidDataError/DecoderNotFoundError 裸崩
   perceive（只接 EngineUnavailable/ValueError）。现统一
   ValueError「视频解不开」，不回吐底层原文；container.close
   异常不掩盖结果。
4. 8000x8000 帧（64M 像素）整帧解码 PNG 无封顶。现帧像素
   16M 封顶（与出图/推镜同口径）。
5. media_convert_ffmpeg 输出父路径是文件 FileExistsError 裸崩；
   out_format=" MP4 " 不归一被拒；输出与源文件相同 ffmpeg -y
   截断源。现 fail 形、格式 strip 归一、同路径拒绝源 intact；
   目标是目录/ffmpeg 启动 OSError 亦 fail 形。

验证：守卫先红 5 后绿 5；回归 video+media+vision+dual
media_video 20 passed（--noconftest 高载标注，CI 终态为准）；
真视频抽帧 10 帧、99999 钳制、big 帧封顶实测；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）；转换超时残留
部分文件未清。未验：CI 终态、全量 conftest、常驻旧树、
真账号视频生成。
