# CAPACITY-CHECK 20261227
范围：工作记忆容量残留面；capacity-budget/retention/org capacity 已判定未重做，探针先实证。
真缺陷：WorkingMemory 容量/衰减/阈值原样存，容器容量（含 secret）进工具 total_capacity 回吐，bool/串/负/十亿容量照收。判定唯一权威 src/common/capacity_value.py，构造拒绝零回吐，stats/工具读面篡改清洗。
验证：守卫先红后绿 3 passed；回归 capacity+enhanced_memory 32 passed（--noconftest 高载标注）；ruff F,E9 净。
残留：存量坏行不删。未验：CI终态、全量conftest、常驻旧树、Windows真机、真sidecar（稀疏树缺）。
