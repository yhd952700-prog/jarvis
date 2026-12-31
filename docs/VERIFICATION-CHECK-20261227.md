# VERIFICATION-CHECK 2026-12-27

判定残留面：`src/ai/verification.py` 本体 result/criteria 与
ExperienceEngine extract/store/retrieve；双引擎 verdict
适配层（verdict-check）与 TS 判定核心未重做，探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/verification_value.py`
（bool 委托 `bool_value`，不另立副本）。

1. `success="false"`/容器 success 读 VERIFIED；`failed="false"`
   同理。现 flag 只认真 bool/0-1/常用拼写，垃圾 fail-closed。
2. criteria 为字符串/列表/数字崩 kernel 匹配。现非映射
   criteria 读 UNKNOWN，不假 VERIFIED、不崩；mismatch
   detail 键/值有界判定后才进 reasons。
3. extract 非映射崩、tags 字符串逐字拆、容器
   id/summary/owner/verdict 骑行。现全判定，垃圾读
   unknown/system/空标签。
4. from_payload 缺键/坏日期崩、tags 逐字拆、容器 owner
   骑行；一行坏存量拖垮整个 retrieve，retrieve 字符串
   tags 逐字拆。现篡改行判定 fail-closed、坏行不拖垮、
   字符串 tags 读无结果。
5. 容器 space_id `str()` 骑行；store 忽略内核失败回报
   假 True、tags 字符串逐字拆。现 space 有界单 token、
   store 如实回报内核结果。

## 验证

守卫 `tests/test_verification_check_20261227.py` 先红 6 后绿
6 passed；回归 verification+verdict-check+conclusion
26 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净（`--no-cache`，配额）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真模型/真账号、Windows 真机。
