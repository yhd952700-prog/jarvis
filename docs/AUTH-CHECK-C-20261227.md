# 认证核查续批 c 2026-12-27

范围：`src/common/auth_value.py` 唯一权威本体 exact/secret 残留形状；
auth 首批（JwtManager/事件/密码）、auth-check-b（api_keys）、
session/oauth/token 已判定面不重做。探针只临时目录先实证。

## 真缺陷与修复

判定仍归唯一权威 `src/common/auth_value.py`（secret 形委托
`session_value.secret_shaped_text`）。

1. **evil 算法 "none" 过白名单**：str 子类 `__eq__/__hash__` 把
   `none` 读成 HS256 照收为 JwtManager 算法；evil strip/__len__
   让空白/超长 secret、token、password 照收。现全 exact str、
   长度先判。
2. **evil 数值造假**：evil float 把 ttl/window 1 造 99999999、
   evil int 把 count 10^9 读进 cap 10、evil cap 放行超限。
   现数值与 cap/minimum 全 exact int/float，巨 int 不溢出崩。
3. **evil scopes 造 admin**：evil list `__iter__` 从空列表造出
   `["admin"]` scope；evil event_type/secret 形事件名照存。
   现 exact 容器、事件名拒 secret 形。
4. **payload evil dict 崩/secret 骑行**：evil dict `get()` 造
   payload 后 KeyError 崩 verify；evil-eq type 骑 refresh；
   额外 secret 名/secret 形 claim 原样出 verify。现 exact dict，
   iss/aud/scopes/epoch 判定，额外 claim 按铸造口径清洗
   （secret 形值整 payload 拒绝、secret 名键丢弃）。
5. **claims 保留名大小写/allowed 造 scope**：`Sub`/`EXP` 骑行；
   evil `__contains__` allowed 授予任意 api-key scope。现保留名
   大小写不敏感丢弃，allowed 只认 exact 容器 exact str 条目。

## 验证

守卫 `tests/test_auth_check_c_20261227.py` 先红 5 后绿 5；窄回归
守卫+auth 首批/b+session-f **22 passed**（`--noconftest` 高载
标注，终态以 CI 为准；稀疏树须含 sidecar，否则 expiry 核心
fail-closed 假红，补检出后绿）；ruff F,E9 净；premerge 脚本不在
树内未跑如实，tests 零删除。
存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
