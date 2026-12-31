# GRANT-CHECK-D 20261227

授权核查续批 d：grant/b/c（connect-apps/RBAC/GDPR、export/sovereignty/
governance/identity/etcd/desktop、auto-login/HIPAA/GDPR）已判定面未重做。
探针只临时目录先实证，判定扩唯一权威 `src/common/grant_value.py`，
治理键归 `governance_value`，重复键拒绝（NaN 垃圾仍逐字段清洗），
secret 形委托 redaction `contains_secret`。

## 真缺陷与修复
1. grant_value exact 形状：evil-eq actor/reason 读空、evil list 子类
   `__len__` 谎报 1 迭代 5000 个 id、evil float/str 子类钩子、
   evil dict 子类 consent map 照回。现全 exact 类型判定。
2. 治理工具白名单存量篡改：5000 工具、5000 字/换行/secret 形工具名
   照授权，secret 形 bot 键照存。现 bot/tool 有界判定、secret 形
   丢弃、条数封顶 1000。
3. 治理状态重复键翻转：`{"estop":{"active":true},"estop":{"active":false}}`
   后者胜读全清，paused_all 同。现 4MiB 有界读+重复键拒绝，重复键/
   非对象/超限 fail-closed 急停。
4. governance_value exact：str 子类 `strip()` 返回 secret 作判定键、
   scope 子类钩子。现 exact str + 代理字符拒绝，时间/提示容器 exact。
5. 导出授权：evil-eq scope、未来 created_at 照 active、expires 早于
   created 照收、容器 expires/evil now 崩。现 exact scope、未来
   （>1 天时钟偏差）拒绝、时间序对账、垃圾 fail-closed。
   部分 `_is_active({"expires_at":...})` 既有语义保留。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
