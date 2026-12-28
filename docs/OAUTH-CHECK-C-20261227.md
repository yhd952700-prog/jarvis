# OAUTH-CHECK-C 20261227 授权核查续批

范围：oauth 残留 exact/secret/重复键形状——oauth_value 本体、
model_hub oauth 消费面、网关 pending 记录。oauth-check/b、
pkce、integration 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/oauth_value.py`（secret 形委托
redaction.contains_secret，严格 JSON 委托 atomic_value）。

真缺陷与修复：
1. evil 子类钩子造 secret：str strip 把 client_id 读成
   secret 形、evil list/dict 造 scopes/extra/token payload、
   evil float 把 inf 超时/未来 pending 读合法、HttpResponse
   evil text 切片造正文。现全 exact 类型，钩子永不跑。
2. secret 形骑行：name/client_id/secret_ref/secret_name/
   extra 值/scope/错误文案 secret 形照进 URL/表单/落库；
   端点/回调 secret query 照收。现身份面判定拒绝，端点
   endpoint_text_or_none 判定（真 access/refresh token 与
   Bearer token_type 为合法 secret 单独放行）。
3. 重复键换 token：落库束/refresh 束/上游应答重复键
   last-wins 换 access/refresh token、NaN 照载。现严格
   JSON（strict_json_loads），重复键整束拒绝零 transport。
4. evil 配置/应答：配置子类 property 造 client_id secret、
   应答 evil dict 造 access_token。现读实例字典并重建
   exact 配置、应答字段无 property 钩子、payload exact dict。
5. 网关 pending 篡改：缺键记录 callback KeyError 崩、
   容器/secret 字段骑进建 provider。现 pending_record_or_none
   全字段判定，篡改读 invalid_state；prune exact dict。

验证：守卫 `tests/test_oauth_check_c_20261227.py` 7 passed；
窄回归本批+oauth 首批/b 26 passed，hub/pkce 5 红为 stash
基线同红（稀疏树缺 sidecar 等既有，--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、真厂商账号、Windows 真机。
