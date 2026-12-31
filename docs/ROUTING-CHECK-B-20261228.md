# ROUTING-CHECK-B 2026-12-28
路由残留影子/隐形/evil 形状；router a-e 已判定面未重做。判定归唯一权威 src/common/router_value.py。
- 全角 task/enum/grade/scope 第二身份或读垃圾，现 NFKC+Zs 折叠一身份。
- 全角/零宽敏感标记读不敏感（隐私 fail-open，敏感数据可能改走云端），影子 sensitivity 键不认；现折叠读真标记，fail-closed。
- evil str/int 子类钩子崩判定，现 exact 类型。
- headers 影子重复键静默覆盖，现冲突拒绝；message bidi 剥除；cost/savings -0.0 归一。
守卫 tests/test_routing_check_b_20261228.py 红5绿5；回归 router a-e+本批 28 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型。
