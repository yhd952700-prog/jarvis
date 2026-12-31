# LOGIN-CHECK 20261227

范围：桌面登录桥残留面——JS 桥 `remember_login`、auth 事件/
`_remember_login`、托盘令牌 `_set_token`、免密 bootstrap 会话、
`session_bootstrap_js` localStorage 注入、`auth_hook_js` fetch
钩子。credential-check-b（auto_login 本体）、auth/key/secret/
oauth/token/vault 已判定面未重做。探针只临时对象先实证，
守卫先红 5 后绿 5。判定唯一权威 `src/common/login_value.py`
（委托 credential_value / expiry_value，不另立副本）。

## 真缺陷与修复

1. **容器 repr 进队列/令牌**：桥与 `_remember_login` 对容器
   principal/secret/token `str()` 化，secret repr 进事件队列；
   `_set_token` 容器令牌原样存托盘。现三字段全判定，任一垃圾
   整单读空，令牌只认 exact str 单行有界。
2. **evil str 钩子崩桥**：str 子类 `__str__` 抛错带 secret
   外抛。现 exact 类型判定，钩子不跑。
3. **超长静默截断**：主体 256/口令 1024/令牌 4096 截断后
   当真保存（截断口令下次免密必失败且冒充已保存）。现超长
   整单拒绝不截断；合法长口令完整传递。
4. **非 dict 崩**：auth 事件/remember/bootstrap 会话非 dict
   AttributeError，bootstrap 容器 expiresAt float() 崩。现
   exact dict 判定，垃圾读空/None，过期只认有限 epoch。
5. **注入 JS 密钥骑行**：`session_bootstrap_js` 原样 dump
   会话，extra password/api_key 进 localStorage，NaN 产出
   非法 JSON，非 dict 崩。现白名单 Session 字段清洗，
   allow_nan=False，垃圾读空会话。
6. **钩子子串匹配**：任意含 `/v1/auth/login` 的 URL（异源/
   后缀）都捕获凭据，对象凭据 String() 成 "[object Object]"
   交桥，登出同理误触发。现同源精确 pathname，凭据只认
   有界 string，body 有界。

## 验证

守卫 `tests/test_login_check_20261227.py` 先红 5 后绿 5；
回归守卫+desktop auto-login 28 passed/1 skipped，
credential 两批+auth 首批 19 passed（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows WebView2 真机、真账号登录。
