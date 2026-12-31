# MEDIA-CHECK 2026-12-27

范围：双引擎 media_video 适配层 envelope/build/unwrap/client/
sidecar/judge 残留面；media-check 20261226（video.py/
video_generate）、video-check（抽帧/转换）、image-check
20261227（image_format/media_image）、tool-check-b
（media_tool）已判定面未重做。探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/media_value.py`：
`judged_media_space/method/params`、`media_error_parts`，
委托 `failure_value` 不另立副本）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现中性判定，真 TS
   拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾零
   触达 sidecar，malformed fail-closed。

验证：守卫先红 4 后绿 4；回归守卫+media/video 守卫+dual
media_video/tool/image+image 20261227 共 30 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机、真账号。
