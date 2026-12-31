# GRAPH-CHECK-B 20261227

范围：graph_value 残留 exact/secret/无界/一致性；首批
graph_summary 适配信封/verdict、code_graph dedupe、
goal_task_graph 已判定面未重做。探针只临时目录实证。

真缺陷与修复（唯一权威 src/common/graph_value.py，
secret 形委托 session_value.secret_shaped_text）：
1. build_outcome evil-eq 对象冒充 success 照收，现
   exact str。
2. 判定返回调用方 dict 别名，判定后回填改已接受
   verdict（含 chosen 列表），现全返回判定拷贝。
3. secret 形/10 万字 error 经 facts 骑行 verdict，
   现 error 封 256 且 secret 形拒绝；rows 扫描封
   100000、去重后才查 secret。
4. evil str 子类 facts 键 endswith 钩子崩出，现
   exact 键先判、钩子不运行。
5. refuse_field 任意 field_index 照收，现与 facts
   rows missing_field 对账。
6. 无界/巨数：summary chosen/ranked 20 万、entry_index
   10^30、status nodes 10^30 照收，现 int 列表封
   100000、index <1000000、count ≤1e9。

验证：守卫 tests/test_graph_check_b_20261227.py 先红
4 后绿 4 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净；tests 零删除。存量坏行不回写
不删。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
