# DEFINITION-CHECK 2026-12-27

范围：定义残留面——工作流定义适配 normalise 结果/异常、ErrorDefinition/JarvisErrorCodeError 直接构造、ErrorCodeRegistry 批量/篡改/create_error。workflow-check-d 定义适配判定、registry-check 注册表判定、template-check 模板判定未重做，探针先实证。

判定唯一权威 `src/common/definition_value.py`（委托 registry/error/log value）。

真缺陷与修复：
1. 核心原始异常/契约异常原文（含 secret）传播或回吐，evil client property 崩。现全中性 503。
2. 核心结果额外 api_key、variables secret 键、foreign space/owner 照收进存储。现白名单键、变量清洗、身份以已判定入参覆盖。
3. ErrorDefinition 直接构造垃圾 code/category/severity/message/http/retryable 照收 repr 骑行。现 code/枚举垃圾中性拒绝（枚举名/值文本规范化），余 fail-closed。
4. JarvisErrorCodeError 垃圾 category/severity/details 致 to_dict/repr 崩、details secret 骑行。现全判定，篡改属性复判。
5. register_many 重复部分注册（违原子）。现批量内+既有重复先查，零部分。
6. create_error 垃圾 message_params 崩、custom 容器/details secret 骑行。现参数清洗（secret 键丢）、custom 判定、details 清洗。
7. 篡改 _definitions count 读字符串长、list/get/to_dict 崩。现读空。

验证：守卫先红 8 后绿 8；回归守卫+error_codes_comprehensive+dual workflow definition 49 passed / 3 红为稀疏树缺 sidecar 既有环境（stash 对照同红，--noconftest 高载标注，终态 CI）。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar、Windows 真机。
