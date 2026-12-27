# ATTACHMENT-CHECK 2026-12-27

范围：附件残留面——聊天附件校验/回填与模型形状、邮件附件元数据
staging/verdict 回填；filetype 邮件附件行、upload/tus、download、
chat 存储判定已判定面未重做。探针只临时目录先实证全中。
判定唯一权威 `src/common/attachment_value.py`，TS 核不动。

## 真缺陷与修复
1. **客户端 name/size 照信**：文档称服务端磁盘实测回填，实际
   换行/五千字 name、假/负/bool size 原样进存储轮次，容器
   name/size 原始崩。现只取客户端 path，name=磁盘 basename
   判定、size=磁盘实测。
2. 附件形状：裸串逐字拆、dict 拆键、容器/evil/五千字/控制
   字符 path、垃圾行照进校验。现 exact 有界判定，垃圾 422
   中性不回吐，封顶 10。
3. 模型强转：size `"5"`/`True` 强转、name 换行、path 控制
   字符、5000 附件照收。现 StrictInt、path/name 判定、
   两请求 attachments max_length=10。
4. **邮件容器 repr 骑行**：容器 filename/mime `str()` 化
   （含 secret）进邮箱，垃圾 size 原始探针错误重抛。
   现 exact 有界判定，垃圾读未选/空/0，零回吐。
5. **verdict 回填未判定**：index=-1 回绕选他人附件、垃圾
   mime_source/filename_take 崩、天文/负 size 照报、裸串
   selected 崩、额外 secret 键骑行、error_source 垃圾
   KeyError。现只认与 staged facts 精确一致的 TS verdict，
   垃圾中性 contract 拒绝。
6. 名单无界：5000 附件全 staging。现封顶 100。

## 验证
守卫先红 6 后绿 6 passed；窄回归守卫+be_suggest_c+
files_space_migrate 附件例+dual suggest-c email 真 TS
（`--noconftest` 高载标注，终态以 CI 为准）；webhook 例
venv 缺 tenacity 既有红，stash 对照同红；chat 附件 http
两例 --noconftest 缺 fixture error 未终态如实标注；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真邮件。
