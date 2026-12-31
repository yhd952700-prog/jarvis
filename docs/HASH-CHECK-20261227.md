# HASH-CHECK 20261227

范围：哈希残留面——权重下载期望哈希/verify 登记哈希、加密备份
payload_sha256、技能 runtime/sandbox 脚本哈希、file_hash 空间标识。
chain/hub/index/vault/token/crypto 已覆盖面未重做，探针先实证。

真缺陷与修复（新唯一权威 `src/common/hash_value.py`：
`judged_sha256`/`sha256_matches`，真 64hex 归一小写）
1. 权重 download 容器/bool/int expected_sha256 裸崩 TypeError。
   现判定，垃圾 WeightsError bad_sha256，下载前拒绝。
2. 权重 verify 登记 sha 空/None 读 available+verified（假校验），
   大写真哈希误 corrupt。现空/垃圾 corrupt，大写归一匹配。
3. 加密备份 payload_sha256 被剥/置空照开（写方恒盖章）。
   现缺失/垃圾拒绝，大写归一匹配。
4. 技能 runtime/sandbox script_sha256 缺失/垃圾跳过校验照跑
   （安装恒盖章）。现缺失/垃圾拒绝运行。
5. file_hash 垃圾 space_id（容器/空/带空格斜杠）原样进 Go
   引擎信封。现单 token 判定，碰引擎前拒绝。

验证：守卫先红 5 后绿 5 passed；backup_kdf 回归 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）。
残留：存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
