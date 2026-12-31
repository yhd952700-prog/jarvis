# DISPATCH-CHECK-D 20261227

派活残留面续批 d。dispatch a（队列+Paperclip 写面）/
b（governance 契约+读面）/c（编排池/classify/AutoGen）/
delegate/queue/semaphore 未重做；本批查 goal 派活认领/
结算、tasks retry/wake/dispatch/status、human_hold 门，
探针只临时目录先实证。判定扩唯一权威
`src/common/dispatch_value.py`。

真缺陷与修复：
1. 篡改台账行容器 space/agent `str()` repr（含 secret）
   进派单店、非 dict task/assignee 崩认领。现
   `dispatch_task_facts` 判定（space/agent 判定 id、
   assignee 精确 dict），goal/tasks 两面同判。
2. `human_hold="false"`/1 真值读成人工接管，假阻断
   retry/replan/派发；篡改非 dict 行崩接管门。现只认
   真 True，垃圾行接管门 fail-closed 503。
3. 结算垃圾 entry/state 崩在 settle 前被吞，认领永活、
   后续派发永久被挡；容器 error repr secret 进结算。
   现 `dispatch_settle_facts`：只有精确文本非终态保持
   live，垃圾结算 failed，error 判定文本。
4. wake/claim 结果篡改形状索引崩（`wake["wake_id"]`/
   `claimed["claim"]["run_id"]`）。现判定归一，垃圾/
   无 run_id 读未认领中性 reason，不双跑不崩。
5. 判定器 evil str/dict 子类钩子崩且 secret 外抛
   （text/approval/level/item/member/spec/verdict/
   kwargs/overflow/last-message）。现精确类型，钩子不跑。

验证：守卫先红 4 后绿 4 passed；窄回归 dispatch
四批 + paperclip 派单 35 passed / 2 error 为
--noconftest 缺 conftest 环境注入（审计/数据目录，
高载标注，终态以 CI 为准）；ruff F,E9 净。
如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号派活。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
