# RECORD-CHECK 2026-12-26 记录核查

范围：公司 Space 记录墙 `space_records`（space_task/space_intro 行 + 网关
POST/GET /v1/company-spaces/{id}/records）写面/读面/改删面，及同店
`space_audit` 读面。已查安全未重做：Space 隔离与 bot 归属校验
（assert_bot_in_space）、网关 viewer 只读/member+ 写门、幂等回放、
RecordCreate 网关 cap（kind 32/payload 8000/bot_id 128）。

## 真缺陷与修复（新唯一权威 src/common/record_value.py）

1. **kind 注入审计 action**：kind 带换行原样拼进 `record.<kind>`
   审计行，可伪造审计记录；空 kind、十万字 kind 同样落盘。
   现 kind 单 token ≤64 判定，非法拒绝（ValueError，网关转 422）。
2. **写面无判定崩溃**：payload/bot_id/kind 为 list 时 sqlite
   ProgrammingError、payload None 撞 NOT NULL、NUL 与 50 万字
   payload 原样落盘。现 payload 有界多行判定（≤100000，原样保留
   不 strip，JSON 任务 payload 不变形；None 读未设 ""），
   bot_id/space_id 有界单 token。
3. **读面无界 + 存量坏行崩 JSON**：records() 无 LIMIT 全表回；
   存量 blob payload 原样进 dict，网关 json.dumps 崩。
   现 clamp_limit 默认 1000 上限 10000；坏 kind/坏 space_id 读
   空不崩；存量行 record_row_out 清洗（非字符串字段读 ""、
   坏 created_at 读 None），不回写不冒充。
4. **改删面无判定**：update/delete 的 list id/payload 绑参崩。
   现坏 id 读 False 与不存在同口径，坏 payload 拒绝不落半行。
5. **space_audit 读面**同口径有界 + 行清洗。

验证：tests/test_record_check_20261226.py 先红 4 后绿 4；
回归 record+guard+company_space+space_converge 18 passed
（guard 首红为本登记未落，落后绿）；--noconftest 主机高载
如实标注，终态以 CI 为准。

登记残留：存量坏 kind/payload 行不回写清洗（读面已防崩）；
records 默认上限 1000、升序返回，超量任务墙需分页口径另批；
_audit 写面 actor/action/detail 内部调用方未逐一判定
（record kind 注入面已封）；GDPR/合规记录、审计内核
src.kernels.audit、用量记录不在本批。
