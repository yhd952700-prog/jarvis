# PKCE-CHECK 20261226 PKCE 核查

唯一形状权威 `src/common/pkce_value.py`（verifier 43-128
unreserved、S256 challenge 43 字符 base64url 摘要形含末字符
约束、method 只认 S256）。S256 计算权威仍 `src/common/pkce`
（Authlib），verifier TS 判定核心不重做；oauth-check 已覆盖面
不重做，本批查 PKCE 残留与两条连接 OAuth 全链。

真缺陷与修复（探针先实证）：
1. 授权 URL challenge 只查不透明：垃圾 "x"、86 字符明文
   verifier 本身都照拼进 URL 标 S256——verifier 进 URL 即
   PKCE 作废。现只认真 S256 摘要形，垃圾/明文拒绝。
2. 保留参数大小写走私：extra 参数 `Code_Challenge` /
   `CODE_CHALLENGE_METHOD=plain` 照收（oauth_value 与
   preset_value 两面）。现保留键大小写不敏感拒绝。
3. 连接中心 OAuth 整条无 PKCE：ConnectionCenter 与
   ConnectAppsService 的 begin 无 code_challenge、兑换无
   code_verifier（GitHub/Google 两路）。现全链 S256：
   challenge 进授权 URL，verifier 只进 token 兑换、永不
   返回/落日志；ConnectionCenter 存内存 pending，
   ConnectApps 存 vault（键按 state_hash，DB 永不见明文），
   一次性消费，撤销清 vault 残留，begin 失败回滚 vault。
4. 降级兑换：PKCE 前铸的 pending 行无 verifier 时照样
   无 verifier 兑换。现拒绝并要求重新发起，零 token 调用。
5. exchange_code verifier 正则双权威：改委托 pkce_value，
   尾换行 fullmatch 拒绝。

残留：存量坏行不回写（删数据待 Hughes 批）；真供应商账号
未验（GitHub/Google 真授权待 Hughes 本人操作）；CI 终态、
全量 conftest、常驻旧树未含修复。
