# KEY-CHECK-C 20261227 密钥限额表写/读形状

范围：`src/ai/key_limits.py` store 写/读/legacy 迁移残留面；
spend-check-b verdict/status、key-check-b integrity-key 已判定面未重做。
判定扩唯一权威 `src/common/key_value.py`。

真缺陷（探针临时目录实证）：容器 config_id/reason repr（含 secret）
落表、evil str 钩子崩且 secret 外抛、五千字/换行 id、十万字 reason、
evil-eq status 照收存垃圾、allowed_models 5000 项/五千字/换行照存、
evil float cap 钩子崩、legacy 路径含 `?` 时 URI 注入迁不进且垃圾行
照迁、blob status_reason repr 回吐且不标 invalid。

修复：exact 类型判定（config_id/status/reason/allowed/cap/period，
钩子不跑、零回吐）、legacy URI quote + 只迁判定行封顶 10000、
存量行 reason/updated/config 判定标 invalid 不回写不删。

验证：守卫先红 6 后绿 6（--noconftest 高载标注）；ruff F,E9 净。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/Key。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
