# MEDIA-CHECK 2026-12-26

范围：媒体残留面 `src/media/video.py`（image_to_video/MediaVideo）+
`src/ai/tools/media_tools.py` video_generate；image/vision/multimodal/
download 已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/media_value.py`，委托
image_value 路径/整数/token 判定；钳制/范围判定仍归 TS 核）：
1. `video_generate` 参数 `image_path` 遮蔽导入的形状函数，传源图/
   out_path 必崩 `TypeError: 'str' object is not callable`。现别名
   `_path_shape`，源图路径真可用。
2. duration bool 照收（True 变 1 秒）、容器崩形不一。现工具 fail 形；
   NaN/inf 保留 TS 范围门「1–30」口径。
3. `image_to_video` fps 浮点 int() 截断、bool duration/fps/zoom 照收。
   现只认真整数/有限数字，垃圾 ValueError。
4. 容器 src/out 路径、out 是现存目录、父路径是文件，原 TypeError/
   FileExistsError/ffmpeg 报错。现路径判定 ValueError。
5. 奇数尺寸源图在 ffmpeg 内失败（yuv420p 须偶数边）。现渲染边取偶。
6. 源图无像素上限。现 16M 像素封顶（与出图同口径）。
7. `MediaVideo` 直构垃圾照存。现 post-init 判定。

验证：守卫先红 5 后绿 5；回归 dual media video/tool/image + 守卫
15 passed（`--noconftest` 高载标注，CI 终态为准）；ruff F,E9 净。

残留：存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真账号媒体生成。
