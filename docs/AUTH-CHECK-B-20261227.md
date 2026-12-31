# 认证核查续批 b 2026-12-27

范围：`src/security/api_keys.py` API-key 残留面。首批 auth-check
（JwtManager/事件/密码）、key-check、rotation、policy a–f 已判定面
不重做。探针先实证。

## 真缺陷与修复

判定扩唯一权威 `src/common/auth_value.py`
（`api_key_id/hash/metadata/scopes_or_none`，委托 session_value）。

1. **metadata secret 落盘**：`{"api_key":...,"nested":{"token":...}}`
   原样存、浅拷贝别名回写、五十万字无界、evil dict 子类钩子崩且
   secret 外抛。现 plain dict 有界深拷贝、任意深度 secret 键丢弃、
   垃圾中性 ValueError；未知 scope 错误不再回吐原值。
2. **篡改 status/scopes 假有效**：`status="active"` 纯字符串
   is_valid/validate 照过；`scopes="admin"` 裸串子串匹配 has_scope
   全真。现只认精确 KeyStatus/KeyScope 枚举成员。
3. **篡改行崩/假验证**：`_keys` 混入 dict 行崩 validate/list/stats；
   APIKey 子类覆写 is_valid 恒真、revoked 照验证；get_key unhashable
   崩；rotate 未知容器 id 把 secret repr 进 KeyError。现只认精确
   APIKey 行、id 先判定、错误中性零回吐；validate 保存被拒
   fail-closed 读 None。
4. **存量行无界**：十万字 id/rotated_from、换行 name、一万 scopes、
   metadata secret 照收。现 id/hash/name/scopes/status 全判定去重
   封顶，metadata 清洗，垃圾 expiry 仍 fail-closed。
5. **serialize/init 垃圾**：篡改 status/scopes serialize AttributeError
   崩、metadata secret 可落盘；storage_path 容器崩 TypeError、
   master_key 字符串 secret 照存。现 serialize 判定中性拒绝、
   init 入参判定；注册表读 16MiB 有界、行数封顶。

## 验证

守卫 `tests/test_auth_check_b_20261227.py` 先红 5 后绿 5；窄回归
auth 首批+本批+key+rotation+registry lockdown 25 passed，
sec05/06 api_key 12 passed（`--noconftest` 高载标注，终态 CI 为准）；
ruff F,E9 净。存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
