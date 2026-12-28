# CREDENTIAL-CHECK-E 20261228

凭据残留影子/保留/一致性形状；credential 20261226/20261227/c/d、
vault/auth/key/secret/oauth/token/pkce 已判定面未重做，探针只临时
目录假值先实证全中。判定仍归唯一权威 `src/common/credential_value.py`，
影子折叠委托 principal_names、组件判定委托 path_value、敏感键剥离
委托 memory_value.clean_context，不另立副本。

## 真缺陷与修复
1. 全角第二身份：全角 principal/vault/permission 与真身份并存。
   现 NFKC 一身份。
2. 保留/同形/纯标点身份照骑：null/none/undefined/n/a/
   global_legacy/role:/principal:/__unassigned__、西里尔同形、
   纯标点照作凭据主体。现拒绝；café/中文保留。
3. 影子 password 漏剥：全角 password 键绕过 clean_context 敏感键
   剥离骑进导入记录。现键先 NFKC 规范再剥离，影子重复键整份拒绝；
   auto-login payload 影子重复字段整份拒绝。
4. plain_body/JSON 影子重复键双骑、-0.0 第二零。现拒绝/归一。
5. data_dir Windows 设备别名（CON/con.txt）照作数据目录。现委托
   path 组件判定拒绝。

## 验证
守卫 `tests/test_credential_check_e_20261228.py` 先红 5 后绿 5；
凭据五批窄回归 32 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；调用方导入 ok；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：全角身份今后规范为一身份，保留/同形身份拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
