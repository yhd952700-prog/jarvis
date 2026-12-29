# PRINCIPAL-CHECK-N 20261228

主体残留新形状；principal 首批/b-m 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/principal_names.py`，不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 实体无分号拼写第二身份：`alice&ampbob`/`alice&copybob`/`&#97lice` 照作 principal 与裸名并存。现 `identity_shape_refused` 同拒；AT&T、fish & chips 保留。
2. 注入分隔符照骑：`alice;bob`/`alice|bob`/`alice,bob`/`alice?bob`/`alice#bob`。现 principal 面拒绝（标签面标点保留，不进 identity_shape）。
3. Unicode 句点/连字符第二身份：`alice。bob`/`alice‐bob`/`alice–bob`/`alice—bob`。现拒绝；alice.bob、alice-bob 保留。
4. QP 身份照骑：`alice=20bob`。现拒绝。
5. 小型大写/区域指示/Cherokee/Lisu 同形字混 ASCII 第二身份：`ᴀlice`/`🇦lice`/`Ꭺlice`/`ꓮlice`。现入影子折叠表同判；café 保留，纯同形字名保留。
6. 角色/actor 命名空间同义词第二身份：`subject:`/`login:`/`chief:`/`guest:`/`viewer:`/`assistant:` 前缀及 chief. 点式。现拒绝；humanity:alice、llama3:8b、jarvis.local.heartbeat 保留。account/actor/identity/tenant/org/workspace 不入表：其点式是规范 kernel 动作/事件名（identity.create_identity 实测误伤后撤下）。

## 验证
守卫 `tests/test_principal_check_n_20261228.py` 先红 6 后绿 6。窄回归 principal 全批+actor 两批 88 passed / 1 红（principal-e 删除证明 space_id 旧期望，基线同红已实证，非本批引入；`--noconftest` 高载标注，终态以 CI 为准）。ruff F,E9 净。premerge 脚本不在稀疏树未跑如实。tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：实体无分号/注入分隔/Unicode 句点连字符/QP 主体、角色命名空间同义词今后拒绝。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
