# DISPATCH-CHECK 20261226

派活残留面核查。delegate-check 已覆盖委派登记/Bot 分派/
队长派活，未重做；本批查派活队列（a2a DispatchQueue）与
Paperclip 派单（TaskDispatchStore），探针先实证。

新唯一权威 `src/common/dispatch_value.py`（通用判定委托
delegate_value/memory_value）。

真缺陷与修复：
1. 队列构造垃圾崩/负上限照收：`"x"`/NaN ValueError、负数
   全进溢出、bool 读 1。现判定默认/钳制。
2. submit 非 dict 崩、容器 id 入队后 start_next unhashable
   崩、NaN created_at_epoch 毒排序、token 随条目进溢出
   落盘、同 id 重复入队位置错且可双派。现清洗剥敏感键、
   坏 id 换 uuid、时刻判定、同 id 回报 duplicate 不双派。
3. start_by_id/finish str() repr 匹配容器 id；溢出区盘上
   垃圾（非 list/坏条目）让 status/finish 崩或误数。现
   id 判定、溢出读面清洗只认判定 id 条目。
4. Paperclip `_s` 容器 str() repr 落盘（task_id/actor），
   now NaN 落库 IntegrityError、inf claim 永不过期、
   字符串时刻崩，force_fresh="false" 真值读成新边界，
   容器 approval_state repr 进 reason。现文本/时刻/旗标/
   审批判定，垃圾审批读 approval_pending 绝不放行。

验证：守卫先红 4 后绿 4 passed；回归 paperclip 派单+
优先级+delegate 守卫 33 passed（--noconftest 高载标注，
3 error 为 --noconftest 缺 conftest 环境注入，终态以 CI
为准）。如实未验：CI 终态、全量 conftest、常驻旧树、
真账号派活。存量坏行不回写（删数据待批）。
