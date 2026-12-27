# ERRORCODE-CHECK 2026-12-27

范围：错误码残留面——根级 error_types JarvisError/Provider*/
classify_error、ErrorCodeRegistry 篡改 _lock、默认注册表篡改。
CodedError（error-check）、ErrorDefinition/JarvisErrorCodeError/
register_many/create_error（definition-check）已判定面未重做，
探针先实证。

真缺陷与修复（判定唯一权威 `src/common/errorcode_value.py`，
code/status 委托 registry_value、文本脱敏委托 redaction）：

1. JarvisError/Provider/Config/Memory 容器 message/provider/
   code/severity/config_key/backend 原样照收，容器 repr（含
   secret）进异常文本，20 万字无界。现全判定 fail-closed，
   合法值不变。
2. ProviderAPIError status bool/串/99999 照收；RateLimit
   retry_after 负数/容器/inf 照收；EmptyResponse attempts
   容器/0 照收拼进用户文案。现 status 只认真 int 100..599、
   retry 只认有限正数、attempts 只认真 int 1..1000。
3. classify_error evil property/__str__ 裸崩原文外抛、None/
   非异常读 "None"、容器 retry_after/status bool 照传、上游
   消息 secret 明文透传。现属性/文本安全读取+脱敏，垃圾
   fail-closed，机器信号分支不变。
4. 篡改 _lock 崩全部 registry 读面；篡改 _default_registry
   原样回吐、module create_error 裸崩。现坏锁换真锁、垃圾
   默认注册表重建。

验证：守卫先红 7 后绿 7；回归守卫+error_types authority+
error_codes comprehensive+empty-response 65 passed
（--noconftest 高载标注，终态以 CI 为准）；definition/
error/container 21 passed / 2 红为稀疏树缺 sidecar/Dockerfile
既有环境（stash 对照同红）；facade/provider-classification
红为稀疏树缺 packages/sidecar 既有环境。ruff F,E9 净；
premerge-gate 见 journal。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
