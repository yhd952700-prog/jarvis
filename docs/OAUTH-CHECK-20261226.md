# OAUTH-CHECK 20261226 OAuth 核查

唯一形状权威 `src/common/oauth_value.py`（config 字段/scopes/
extra 参数/state/challenge/code/secret 名与 ref/timeout/status/
错误码与文案/token 载荷白名单/discovery 声明判定，通用
label/token 委托 catalog/hub）。hub bundle/config-dict、preset、
proxy、PKCE 已覆盖面未重做；本批查残留：直构 config、授权 URL、
token 端点载荷、OIDC discovery 文档。

真缺陷与修复（探针先实证）：
1. 直构 config 崩/逐字拆：name/client_id 容器 AttributeError
   崩面，scopes 裸串 "openid" 照收（join 成 "o p e n i d"），
   extra 列表崩、整数/元组键与 CRLF 值照收，name/client_id/
   secret_ref 控制字符照收。现全判定 OAuthError 拒绝，
   scopes/extra 判定副本防调用方事后篡改。
2. state/challenge repr 骑行：容器 state 拼进授权 URL 成
   repr，控制字符照收。现不透明值判定拒绝。
3. 假 token：token 端点 access_token 容器/数字/布尔/带空格
   照存 SecretStore 冒充凭证，token_type/scope/refresh
   容器骑行返回与落库。现载荷白名单判定，容器 access 即
   token_exchange_failed 不落库，垃圾可选字段回退默认。
4. 入参垃圾照发/崩面：code 容器照发、verifier 容器
   TypeError 崩、secret_name 容器崩/空名照存、timeout
   垃圾照传 transport。现零 transport 拒绝。
5. discovery 裸串声明跳检：response_types/methods 裸串
   静默跳过 code 流程与 PKCE S256 检查，issuer/端点容器
   str() 化，scopes_supported 巨长/控制/重复照回，垃圾
   status repr 进错误文案。现声明判定拒绝、scopes 清洗
   去重封顶、status 判定不 repr。OAuthError 容器
   code/message 同判定。

验证：守卫 `tests/test_oauth_check_guards.py` 先红 10 后绿
10 passed；回归守卫+oauth_discovery+hub+preset 56 passed
（--noconftest 高载如实标注，终态以 CI 为准）；oauth_e2e
9 passed + 2 红（稀疏树缺 ui2-workbench/index.html 既有
环境红，父树同红实证）；ruff F,E9 净。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；
state/challenge 只判形状不判长度（网关生成面既有契约）。
如实未验：CI 终态、全量 conftest、常驻旧树、真厂商账号。
