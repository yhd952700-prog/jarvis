# FILETYPE-CHECK 2026-12-27

范围：文件类型残留面——提取器 dispatch（文件名/来源/限额/
旗标/回调）、邮件附件行、知识图片分支、提取错误形状；
knowledge-d 适配信封、text-check 调用方 verdict/提取形状
已判定面未重做，探针只临时目录先实证全中。

判定唯一权威 `src/common/filetype_value.py`（文件名/精确文本
委托 `text_value`，不另立副本）。

真缺陷与修复：
1. 容器/evil/十万字/控制字符文件名与垃圾来源裸崩，超长
   不支持后缀无界回吐。现 exact 有界判定，中性拒绝，后缀
   只认有界形状、垃圾读未知。
2. 篡改限额开 cap：`max_file_bytes=inf` 照收、字符串 cap
   崩、垃圾 limits 对象 AttributeError。现逐字段判定，垃圾
   字段读出厂默认，非 limits 对象中性拒绝，小 cap 照 honoured。
3. `allow_low_quality="false"` 真值放行乱码，垃圾回调骑行。
   现旗标只认真 True，回调只认 callable/is_set。
4. 附件行：容器名崩、十万字名骑行 sections/records、evil
   名钩子 secret 外抛、非字节 data 原文回吐、裸串附件崩。
   现逐行判定，垃圾行可见失败记录，错误中性文案。
5. 图片分支整文件无界读、OSError 路径原文回吐。现有界
   20MB 读、超限 413、中性 422。
6. `TextExtractionError` 容器 message repr（含 secret）+
   垃圾 code/status 骑行 HTTP。现形状判定回落默认。

验证：守卫先红 5 后绿 5 passed；窄回归守卫+text-check+
dual filetype 13 passed（`--noconftest` 高载标注，终态以
CI 为准）；document_import 11 红/11 error 为 tools-venv 缺
pypdf 既有环境，stash 对照同红；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 OCR/真账号。
