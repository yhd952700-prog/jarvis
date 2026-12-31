# CATALOG-CHECK-D 20261227 目录核查续批
范围：技能目录残留面（catalog_dir env、resolved_tier、scan_catalog 错误面）；catalog 三批已覆盖面未重做，探针先实证。
真缺陷：空白 env 当目录扫；容器 source_tier/source repr 骑行、非 dict 记录崩；坏包 error 带异常原文（含 secret）。
修复：判定委托 catalog_value.label_or_empty；空白/控制字符 env 回落默认；error 只留类型名。
验证：守卫先红 4 后绿 4；回归 catalog 四批 18 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
