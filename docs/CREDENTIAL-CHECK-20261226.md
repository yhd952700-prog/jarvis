# CREDENTIAL-CHECK 20261226

范围：网关凭据库残留面（`src/gateway/auth.py` hash/verify/describe/
CredentialFileStore set/get/remove/export/import）+ 连接中心内存
保险库（`InMemoryCredentialVault`）。vault/sentinel/key/oauth/token/
terminal 批已覆盖面未重做。探针先实证，守卫先红 6 后绿 6。
新唯一权威 `src/common/credential_value.py`，敏感键剥离委托
`memory_value.clean_context`。

## 真缺陷与修复

1. **弱哈希照存**：`iterations=True` 读成 1 次 PBKDF2 照存；
   容器 secret/salt、字符串/浮点 iterations 崩；空盐/1 字节盐照收。
   现 secret/iterations/salt 判定，垃圾 ValueError，盐 8..64 字节。
2. **巨值 iterations 登录挂死**：篡改/导入记录 iterations=10^12，
   verify 照算。现 iterations 只认真整数 1..5,000,000，超界拒绝；
   字符串 iterations 不再强转，salt/hash 只认文本、hash 须 32 字节。
3. **主体 repr 成身份**：`set_credential(['alice'],...)` 把
   `"['alice']"` 存成主体，换行主体照存，容器 secret 崩。
   现主体单行判定（strip、≤256、无控制字符），垃圾返回 False。
4. **读/删崩面与不一致**：`credential_for(['x'])`/`remove(['x'])`
   unhashable 崩；set strip、remove 不 strip 删不掉。
   现同判定，remove 与 set 同口径。
5. **导出裸串逐字拆**：`principals='carol'` 按字符过滤导空；
   容器条目 str() repr。现裸串是一个主体，条目逐个判定，
   非列表形状读空。
6. **导入明文骑行落盘**：entries 列表崩；垃圾记录含
   `password`/`token` 明文字段原样进凭据文件；空/元组/未 strip
   主体照存。现 entries 只认 dict、主体判定、记录敏感键递归剥离
   （algo/ownership 恢复字段保留，迁移不锁死）。
7. **describe 垃圾骑行**：algo/iterations 容器原样出。现判定读 None，
   salt/hash 永不出。
8. **内存保险库形状**：容器 name 崩、容器 value 照存回吐。
   现 name 单行判定、value 只认字符串，写面 ValueError、
   读面 None/False。

## 验证

守卫 `tests/test_credential_check_20261226.py` 先红 6 后绿 6
（`--noconftest` 高载标注，终态以 CI 为准）；回归见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）；真账号登录/迁移
恢复未验；CI 终态为准。
