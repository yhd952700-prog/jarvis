# 认证核查 2026-12-27（残留面）

范围：`src/security/authentication.py` JwtManager / AuthResult /
AuthEvent+AuthEventLogger / PasswordAuthenticator + 密码哈希回退
（`src/security/encryption.py`）。网关 auth 两扫、会话、TOTP、OAuth、
凭证、token 批已判定面不重做。探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/auth_value.py`（委托 session_value /
principal_names，不另立副本）。

1. **extra_claims 覆盖保留声明**：`payload.update(extra_claims)` 可把
   sub 改成 admin、type 改成 refresh、exp 改成永不过期、iss/jti
   伪造。现保留/密钥名声明丢弃，权威声明后写；scopes 裸串、容器
   user、空白/reserved user、巨型 claims 拒收。
2. **JwtManager 构造垃圾**：空/容器 secret、algorithm=none、NaN/bool
   ttl、容器 issuer 构造不崩、铸造才崩或 1 秒 token。现构造判定
   ValueError（小负 ttl 保留，已过期 token 既有口径）。
3. **revoke_all 假撤销**：只加无人检查的 marker 返回 1，token 照样
   有效。现按 user 记录撤销时刻，iat 不晚于撤销时刻一律拒绝；
   verify 判定 payload 形状（容器 type/scopes 裸串/无 sub refresh
   不再崩或放行）。
4. **事件日志垃圾照存**：容器 event_type/user、字符串 method/status、
   metadata api_key 明文、max_events=0/-5/str、limit=0 返回全部、
   limit/start 字符串崩、篡改行杀整表、failure_rate 字符串崩。
   现 AuthEvent/AuthResult 构造判定、密钥名 metadata 丢弃、limit 0
   读空、篡改行跳过。
5. **密码认证崩/假失败**：容器 user/password 崩、空白 user/空密码
   照存；且 argon2+bcrypt 均缺时回退哈希把 rounds 存进 iterations
   字段、verify 按 iterations 读，**正确密码永不通过**。现入口判定
   fail-closed 中性失败；回退存真 iterations，旧行 rounds<1000 按
   2**rounds 兼容，垃圾哈希读 False 不崩、iterations 封顶防 DoS。

## 验证

守卫 `tests/test_auth_check_20261227.py` 先红 6 后绿 6；回归会话+
tracker+本批守卫 28 passed（`--noconftest` 高载标注）；security
compliance 相关面红为稀疏树缺 sidecar 既有环境；ruff F,E9 净。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删）。
未验：CI 终态、全量 conftest、常驻旧树、真 argon2/bcrypt 环境、
Windows 真机、真账号。
