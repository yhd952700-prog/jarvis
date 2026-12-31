# CLOUD-CHECK 20261226
snapshot-check 已覆盖 sidecar/settings 旗标与清单清洗，本批查残留面，探针先实证。
新唯一权威 `src/common/cloud_value.py`（委托 upgrade/snapshot 判定）。
1. 假上传：provider 返回 False/`ok="false"` 照报 uploaded，result 内 token/approval_id/嵌套骑行，provider 拿到带 token 的 meta。现只有 dict+ok真True 算成功，白名单标量回，meta 只给公开字段，provider 异常如实 failed 不泄细节。
2. settings 骑行：set_retention 保留盘上 token/approval_id/未知键落盘。现白名单两键判定后落盘。
3. 创建垃圾照过：容器 actor/scope、数字口令、is_root="false"、容器 label 全进 export。现导出前判定拒绝，scope 只认 all/self，口令 8-256 文本。
4. 删除容器 actor：repr 主体在零账号口径读 root。现 actor 先判定，坏形状中性 404 零副作用。
5. 工具包装 str() repr：action/passphrase/scope/label/snapshot_id 容器变 repr 文本。现文本判定，容器读空由核心拒绝。
验证：守卫先红4后绿，+snapshot 守卫 10 passed（--noconftest 高载，CI 终局）。
未验：真云盘 provider、CI 终态、全量 conftest、常驻旧树。存量坏行不回写（删数据待 Hughes 批）。
