# BACKUP-CHECK-G 2026-12-28

范围：备份残留新形状；backup a/b/c/d/e/f、drill a-d 已判定面
未重做，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/backup_value.py`（影子键委托 catalog `squashed_key`/
`shadow_known_key`，secret 委托 session/audit 既有权威），
不另立副本。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：
垃圾前缀藏真行、secret 照骑路径、清单编码穿越、evil 容器崩判定。

## 真缺陷与修复
1. 元数据垃圾前缀：300 条 secret 行吃光 256 帽，author 真行被藏
   （嵌套同病）。现有界扫描 100000 收集判定行至帽。
2. 路径 secret/填充/影子空白照骑，evil Path 子类 `__str__`
   回吐 secret 路径。现 exact Path 类型、填充/影子空白/secret
   路径拒绝；带空格真路径保留。optional 路径同判。
3. 清单编码穿越/ADS/设备/尾点尾空格：`%2e%2e/evil`、`a/%2fetc`、
   `a/b:c`、`a/CON.txt`、`a/file.` 照作清单路径。现拒绝；
   `.hidden`、`a/my file.txt` 保留。
4. JSON 影子重复键（a/全角 a、user_name/userName）第二载荷、
   secret 文本、-0.0 照骑判定对象。现拒绝；`100% coverage` 保留。
5. sources/params evil 容器崩判定、sources 无界、params 影子
   special 键（全角 TREE）与 max_age 额外 secret 字段照骑。
   现 exact 容器有界、影子 special 拒绝、max_age 逐 kind
   精确生产形状判定（hex/bits/digits 真字段保留）。
6. DR age_bits 上标数字崩 int()、全角/前导零第二拼写；
   rewrite tree 2000 深崩 RecursionError。现规范 ASCII 数字、
   深度封顶 200 fail-closed。

## 验证
守卫 `tests/test_backup_check_g_20261228.py` 先红 6 后绿 7
（含 max_age 真形状保留）；窄回归 backup 各批+drill
61 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。
部署注意：secret/填充路径、编码穿越清单路径、影子重复
JSON 键今后拒绝；max_age 额外字段拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号恢复。
