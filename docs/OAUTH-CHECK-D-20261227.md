# OAUTH-CHECK-D 2026-12-27

授权登录核查续批 d：影子/隐形/一致性残留。判定仍归唯一权威
`src/common/oauth_value.py`，同形折叠委托
`principal_names.shadow_fold_text` 唯一影子权威。

## 真缺陷与修复

1. **影子身份分裂**：全角 client_id/secret_ref 是第二身份，
   西里尔同形、盲文空白/韩文填充符、纯标点照作身份。
   现 NFKC 规范身份，同形/填充影子与无实质拒绝，café 保留。
2. **scopes/declared 影子重复**：全角 scope 与判定 scope 双行。
   现规范身份去重（config 重复拒绝、discovery 去重）。
3. **保留键影子**：全角 `state` extra param 绕保留表、
   影子重复键双存。现规范键同判、重复拒绝。
4. **拆分 secret**：空格拆分 `sk- <token>` 照进 extra 值、
   错误消息、token scope。现相邻 token 拼回同判。
5. **token_type/scope 影子**：全角 Bearer 读非 Bearer、
   scope 影子重复双行。现规范判定去重。
6. **巨 int 崩**：timeout/pending_created 巨 int 在
   `float()` 裸崩 OverflowError。现界先判。
7. **pending 记录**：空格 redirect 照收、custom/ownership
   别名返回可回填、evil 键钩子。现 exact 键、endpoint/
   identity/label 字段判定、custom/ownership 有界深拷贝
   （secret/隐形/影子重复键拒绝）。
8. **endpoint 影子/编码 secret**：全角 host 是第二 endpoint、
   百分号编码 secret 照骑。现 NFKC 不一致拒绝（redirect
   精确匹配不静默改写）、解码后 secret 同判。

## 验证

守卫 `tests/test_oauth_check_d_20261227.py` 先红 7 后绿 7；
窄回归 oauth 首批/b/c/d 33 passed，pkce 4 红为稀疏树缺
sidecar 既有环境（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
真厂商账号、Windows 真机。
