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

## 续批 c（evil 子类 / transport / 重复残留面，20261227）
discovery a/b、model-check-d discovery verdict/envelope 已判定不重做；探针只临时目录先实证全中。判定仍归 `discovery_value` / `provider_value` / `provider_normalization` 唯一权威，上游错误脱敏委托 `redaction.redact_text`。
1. **evil 子类冒充/泄漏**：str 子类 strip()/lower() 返回 secret 作判定 protocol 并回显进不支持错误；evil provider_type strip 返回 ollama 读本地类型放行私网 LAN；api_key/model 子类钩子照跑。现全 exact 类型，协议名绝不回显（secret 形 exact 协议也不回吐）。
2. **transport 垃圾崩/回吐**：transport 抛通用异常（含 secret）、非 callable、resp 属性钩子抛错全裸崩，违「永不抛业务异常」。现结构化 network_error 零回吐；ai 侧 http/json 通用异常同结构化，failure kind 判定未知读 upstream_error。
3. **重复模型 id + evil dict**：hub 四协议解析重复 id 照收（目录重复）、evil dict get 造行。现 exact dict/list/item、id 去重保序。
4. **上游错误 secret 形态漏脱敏**：AIza/x-api-key:/api_key=/ghp_ 原样回 UI。现委托 redaction 唯一权威；上游文本封顶 4096 再清洗。
5. **ai 候选 evil + 垃圾 base 回落默认端点**：evil dict get 造模型名、evil list __contains__ 假 generateContent；base_url=[] 假值回落官方默认端点带 Key 发送。现 exact 判定，垃圾 base 拒绝零发送。
验证：守卫先红 5 后绿 13 passed；窄回归 discovery+dual+preview+oauth_discovery+provider-f+normalization 111 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游账号。
