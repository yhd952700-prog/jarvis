# TOKEN-CHECK-I 2026-12-27

令牌残留 exact/secret/无界形状核查续批 i。判定仍归唯一权威
`src/common/token_value.py`（路径段委托 `path_value`、邀请时间戳
委托 `expiry_value`、secret 形委托 redaction compact 扫描）。
token b–h、jwt a–c、bearer、auth a–d 已判定面未重做；探针只
临时目录先实证全中。

## 真缺陷与修复

1. **隐形插入骑行**：CGJ/变体选择符/非字符进 presented token 与
   local-proof token，影子拼写；键盘行共享秘密以 CGJ 插入绕占位
   判定。现 token/proof 拒隐形，占位判定 compact 后判。
2. **NBSP 插入 secret 绕脱敏**：`sk-<NBSP>...` 进 subject、
   metadata、params。现 secret 形 compact（去空白/隐形插入）扫描。
3. **到期/TTL/bearer 界**：float `1e308` 到期不朽、TTL 0.5 读 0、
   bearer 百个 `=` 填充照过、revocation 巨 float now。现全有界
   判定（padding ≤2、TTL ≥1、到期 epoch 界、now 界）。
4. **params 无界/影子键**：300 键×10000 字骑 3M 字符（字符预算
   未扣）、CGJ/NBSP/`api key` 敏感影子键、`a `/`a` 重复键、Zl
   文本照过。现 canonical 键首行胜、敏感 compact 判定、字符预算
   真扣、隐形文本拒。search params evil str 键 eq 钩子、error
   fallback secret/巨文本原样回吐，现 exact 键 + fallback 判定。
5. **邀请行假时间戳**：`banana` created/expires、unused 行带
   used_at 照读有效。现委托 expiry 权威真日期判定 + 一致性
   （expires>created、created/used 不未来、expires ≤90d、
   used/used_at 对账）。
6. **store 路径别名 + metadata 敏感别名**：`CON.db`/ADS 冒号/
   尾空格/NBSP 段照写影子库；`signing_key`/`signing key`/`totp`/
   `pwd`/`private` metadata 照存。现段委托 path 权威 + NFC/Zs
   判定，敏感名 compact/段判定（author 保留）。
7. **JWT payload 额外面 + exact 面**：隐形/secret 额外键、良性键
   下 secret 值骑 judged payload（敏感键值仍由下游清洗，不整份
   拒）；algorithm/revocation-kind/hash 空格边缘洗白。现全拒绝/
   exact 拼写（大小写仍认）。

## 验证

守卫 `tests/test_token_check_i_20261227.py` 先红 6 后绿 6；
窄回归 token b/c/d/e/f/h/i + jwt a/b/c + bearer a/b 共 65 passed
/ 2 红，其中 leeway 红 stash 基线同红（jwt-c exp≤iat 与旧 fixture
冲突，既有），jwt strict 红为本批敏感键值口径修正后复跑绿；
invite a–d + auth c/d + jwt + 本批 44 passed（`--noconftest`
高载标注，终态以 CI 为准）；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号/IdP。
