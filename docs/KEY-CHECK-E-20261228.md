# KEY-CHECK-E 20261228 密钥残留弱/保留/假标签

范围：密钥残留影子/保留/一致性形状；key a（过期/吊销）、
b（弱 env/容器）、c（限额表）、d（影子/隐形）已判定面未重做，
探针只临时目录假值先实证。判定仍归唯一权威
`src/common/key_value.py`，弱判定委托 token_value 共享秘密
权威，保留判定委托 session 身份权威，别名委托 path 权威。

真缺陷与修复：
1. 弱可预测签名密钥照用：`a`*16、`passwordpassword`、
   键盘序、leet 重复满足 16 字下限即签登记表。现委托
   `_placeholder_secret` 拒绝；生成密钥与强口令不受影响。
2. 账号树签名面绕过判定：`compute_account_tag` 只查非空，
   弱 `x` 照签照验、evil 子类 encode 钩子崩；行面却同判
   拒绝。现两面同走 `judged_integrity_key`。
3. 保留/别名 config 与模型身份照骑：`null`/`none`/
   `undefined`/`n/a`/全角拼写与 `CON`/`nul`/`COM1`/尾点
   建限额行，与真 config 并存第二身份。现拒绝；冒号标签
   模型名（ollama 式）保留。
4. 假完整性标签读 tagged：`!!!!`/`null`/短摘要/未知算法
   计入已签名并跳过补签。现只认
   `hmac-sha256:<64 位小写 hex>` 为 tagged，其余 invalid。

验证：守卫先红 4 后绿 4 passed（`--noconftest` 高载标注）；
窄回归 key a–e + cap-c 25 passed / 11 红，stash 基线同
11 红（稀疏树缺 sidecar 环境，终态以 CI 为准）；身份自举
10 passed / 2 红稀疏缺 scripts；旧弱夹具配套换强（只加强）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
部署注意：弱/可预测存量签名密钥今后读无效须轮换随机密钥；
假标签行今后读 invalid 不再计已签名。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Key。
