# OAUTH-CHECK-E 2026-12-28

授权登录核查续批 e：保留占位身份/影子重复键/垃圾时钟残留。
判定仍归唯一权威 `src/common/oauth_value.py`，影子折叠委托
`principal_names.shadow_fold_text`，不另立副本。

## 真缺陷与修复

1. **保留占位作身份**：`null`/`none`/`undefined`/`n/a`/
   `global_legacy`/`__unassigned__`/`role:`/`principal:`/
   `human:`（含全角/大小写）照作 client_id、secret_ref、
   secret_name 与 pending preset/protocol/client 身份。
   现身份面拒绝；café/中文保留；OIDC response_type
   `none` 是声明非身份，declared 仍通过。
2. **影子重复键静默忽略**：token payload、pending 记录、
   custom/stored 配置 dict 中 exact+全角影子字段并存时
   影子被静默忽略，evil str 键钩子崩 token 判定。现
   `known_fields_or_none` exact dict/str 键、影子已知字段
   整 dict 拒绝，未知 exact 字段仍透传。
3. **secret_ref 第二身份落库**：全角 client_secret_ref
   判定规范后仍原样存入配置，与 SecretStore 真键分裂。
   现存判定规范拼写。
4. **垃圾 pending 时钟**：`now` 为 NaN/inf 时未来/TTL
   比较恒假，篡改未来戳照过。现有限界内才判。
5. **标点影子键双骑**：pending custom `!!!` 与全角
   拼写双键并存。现标点键 NFKC 规范一身份，重复拒绝。

## 验证

守卫 `tests/test_oauth_check_e_20261228.py` 先红 6 后绿 6；
窄回归 oauth 首批/b/c/d/e 39 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在树内未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：保留占位身份今后
拒绝。未验：CI 终态、全量 conftest、常驻旧树、
真厂商账号、Windows 真机。
