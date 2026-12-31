# KEY-CHECK-F 2026-12-28

范围：密钥残留命名空间/包围标记/镜像形状；key a–e 已判定面未重做，
探针只临时目录假值先实证全中。判定仍归唯一权威
`src/common/key_value.py`，不另立副本。

## 真缺陷与修复

1. **命名空间前缀第二身份**：`agent:`/`space:`/`bot:`/`user:`/
   `owner:`/`company:`/`system:`（含全角）照作 config/model 身份，
   与裸名并存——被限额/撤销的影子行对真 config 读作无行。
   现委托 approval `_reserved_identity` 拒绝；`llama3:8b` 真模型名、
   café/中文保留。
2. **包围标记/隐形影子**：enclosing（U+20D0–U+20F0）/CGJ/VS/joiner
   照骑 config/model 身份、完整性密钥、密钥路径段，且 status/state
   影子折叠读真值。现委托 approval `_invisible` 拒绝（路径段保留
   合法 ZWNJ 人名）；全角 status 仍读真值。
3. **镜像可预测密钥**：镜像两半的签名密钥猜一半得全部。现委托
   PKCE `_predictable_run`（≥12 拒绝），随机生成密钥不受影响。

## 验证

守卫 `tests/test_key_check_f_20261228.py` 先红 3 后绿 3；
窄回归 key a–e 抽出复跑 27 passed/1 红，单跑绿（既有随机
auth-token flaky，非本批路径，`--noconftest` 高载标注）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间前缀 config/model 身份、包围标记影子、镜像密钥
今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Key。
