# DISCOVERY-CHECK 20261226（模型发现核查）
provider-check B 已覆盖 discovery/config repr 形状，本批查未覆盖面，探针先实证：
1. base_url 带 userinfo/query/fragment 被 provider_value 唯一权威照收：凭据会骑进 endpoint 回显，query 破坏路径拼接且可带 secret。现一律拒绝，与网关保存路径同口径。
2. 上游返回两万条模型时 parse_items IPC 超限崩 SidecarUnavailable。现条目进 IPC 前封顶 1000。
守卫 tests/test_discovery_check_guards.py 先红 2 后绿 3；回归 provider+discovery 17 passed（--noconftest 高载标注，终态以 CI 为准）。
残留：存量已保存带 query 的 base_url 读面读作无（不回写删数据，待 Hughes 批）；真上游未验。

## 续批 b（model_hub 发现残留面）
前批 ai/model_discovery base_url/条目封顶与 oauth-check OIDC discovery 已覆盖不重做；本批查 model_hub/discovery 残留，探针先实证。新唯一形状权威 `src/common/discovery_value.py`（base/key/model/timeout 委托 provider_value、context_length 委托 catalog_value）。
1. 入口垃圾崩/照发：protocol/base_url 容器 AttributeError 崩，userinfo/query base_url 照发（凭据骑 endpoint），api_key 容器 repr/CRLF 照进 Authorization 头与 Gemini 查询串，timeout NaN 照传 transport。现全判定，垃圾 base 零发送 invalid_config，垃圾 key 读无 key，垃圾 timeout 回 10s。
2. 解析容器骑行/无界：id/name 容器 str() repr 进模型目录，display_name 容器照出，context_length bool/负/天文照存，两万条无封顶。现真模型 id 才收、display 清洗回落 id、context 判定、条目封顶 1000。
3. families 裸串子串误判：`"clip" in "eclipse"` 读 vision provider。现只有真列表字符串集判定，垃圾读 unknown 默认。
4. 响应/上游错误垃圾：transport 回无 status_code 对象崩，status 字符串读 upstream_error，上游 error message 容器 repr（含 token 字段）回吐。现 status 判定垃圾读 network_error，错误文本只认真字符串。
验证：守卫先红 5 后绿 8 passed；回归 oauth_discovery+provider+discovery 47 passed 1 红（gemini 订阅 pending 既有红，stash 父树同红实证，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写（删数据待 Hughes 批）。如实未验：CI 终态、全量 conftest、常驻旧树、真上游账号（Hughes 安装后自己接通）。
