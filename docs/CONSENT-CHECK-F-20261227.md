# 同意核查续批 f 2026-12-27

范围：同意残留影子/隐形/一致性形状。consent 首批
（a3m opt-out、GDPR 行清洗、网关 StrictBool）、b（九处
JSON 确认门）、c（ConsentManager exact/epoch/撤回/副本）、
grant a–f、gdpr a–d 已判定面未重做；d/e 两次拦停未做，
本批即该残留面。探针只临时目录先实证全中。判定仍归
唯一权威 `src/common/grant_value.py`，消费面
`src/compliance/gdpr.py` ConsentManager。

真缺陷与修复：
1. 影子身份分裂：NBSP/表意空格/多空格拼写是两个
   user/purpose/scope 身份，空格拼写撤回撤不掉 NBSP
   授予。现 grant_id Zs 折叠+空白收敛，scope/map 同收敛；
   `human : alice` 影子归一 alice。
2. 非字符/无实质：U+FDD0–FDEF、U+FFFE/FFFF（各平面）、
   纯组合标记、纯标点照进身份。现拒绝（通配 `*` 合法
   授予保留，café/邮箱/版本号保留）。
3. 拆分 secret：空格/组合标记拆分 `sk- <token>` 绕 exact
   脱敏进身份/evidence/reason，非字符照骑 evidence/reason。
   现相邻 token 拼回+去标记同判。
4. 保留影子：`role : admin`/`principal : alice`（含 NBSP
   拼写）照作身份。现 squashed 保留判定拒绝。
5. 一致性：epoch -0.0 非规范；旧授予在新撤回后复活
   （has_consent/active 读旧行）；withdrawn_at 早于
   granted_at 照呈现；重复 consent_id 双呈现双计数。
   现 -0.0 归一、撤回取代此前授予（撤回后重授仍活、
   scope 累积不变）、withdrawn_at 钳到 granted_at、
   同 id 只呈现最后一行。

验证：守卫 tests/test_consent_check_f_20261227.py 先红 5
后绿 5；窄回归 consent 四批+grant 六批+gdpr 四批
115 passed / 1 红（grant-f 通配 `*`，批内修正后
consent-f+grant-f+rbac+hipaa 两批+desktop auto-login
50 passed/1 skipped/1 红为 tools venv 缺 sqlalchemy
既有环境，`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
