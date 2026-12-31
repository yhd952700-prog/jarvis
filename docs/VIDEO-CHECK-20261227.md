# VIDEO-CHECK 2026-12-27

范围：`plugins/video/video_plugin.py` VideoPlugin 残留面；
video-check 20261226（perception 抽帧/ffmpeg 转换）、
media-check 20261226/27 已判定面未重做。探针先实证
（探针只用临时目录文件，绝不碰系统文件）。

真缺陷与修复（判定扩唯一权威 `src/common/media_value.py`：
video_flag/source_path/out_file/timestamp/interval/
dimension/track_index/frame_format/extract_max）：
1. 字幕提取读已有输出文件假成功、track_index=-1 假成功、
   输出=源文件读回二进制。现源/轨道/输出全判定，ffmpeg
   结果核实后才成功；**输出已存在一律拒绝**（含默认 .srt
   与符号链接），落盘用 link 原子发布，竞态下也不覆盖
   任何已有文件。
2. extract_frame 写失败仍 True。现 imwrite 结果核实，
   帧尺寸判定。
3. max_frames=0 无限、interval=0 死循环。现全有界判定，
   0 帧即 0 帧。
4. get_info 对目录/文本文件假报 VideoInfo。现源路径+
   格式判定，垃圾中性报错不回吐路径/secret。
5. 负/NaN/字符串时间戳崩或照收、缩略图垃圾尺寸在
   OpenCV 内崩。现调用前判定。
6. 篡改 _has_opencv/_has_ffmpeg="false" 读可用、垃圾
   config、异常原文回吐。现标志判定、config 形状判定、
   错误只留类型名。

验证：守卫先红 6 后绿 6（含已有输出拒绝、新输出成功、
二次提取拒绝）；窄回归守卫+video/media 守卫+dual
media_video 共 23 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号、真 ffmpeg 字幕轨。
