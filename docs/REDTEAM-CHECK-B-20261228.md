# REDTEAM-CHECK-B 20261228

红队续批：审批绕过 / 空间隔离 / 预算超支 / 冒充。探针只临时目录，
先实证全中，守卫 `tests/test_redteam_check_b_20261228.py` 先红 4 后绿 4。

## 真洞与修复

1. **影子主体自批（审批绕过+冒充）**：approver `ａｌｉｃｅ` /
   `аlice`（西里尔 а）/ `ｈｕｍａｎ：ａｌｉｃｅ` 能批准 alice
   自己的请求。主体判定归唯一权威 `src/common/principal_names.py`
   （NFKC 全角一身份、混排同形/保留占位拒绝，principal-check-j
   同轮已合入，本批 rebase 对齐不重复）；本批补
   `owner_value.decider_allowed` 影子折叠比较，存量影子
   requester 行与规范 approver 同判自批拒绝。
2. **同形员工预算无限超支**：员工 `аlice` 的
   `require_employee_budget` 永远放行、`record_goal_usage` 丢账，
   用量永不累计。预算桶键改规范主体身份（`ai/budget._clean_name`
   委托 `principal_or_none`）：同形/保留名（role:/global_legacy/
   null/none/undefined/n/a）拒绝；require 对不可判定身份 fail-closed
   抛 `BudgetExceeded`；record 同判。
3. **影子第二预算桶**：`human:alice`/全角 alice 与 alice 分桶，
   现一桶；存量影子行（human:/全角/同形键或 employee_name）经
   `_find_key` 影子匹配归本员工用量，两行歧义 fail-closed，
   存量坏行不回写不删。
4. **空间隔离身份**：`principals_or_empty` 影子拼写一身份、
   同形丢弃，membership 判定不再认影子主体。

## 验证

- 守卫先红 4 后绿 4 passed。
- 窄回归 principal-h/owner-h/budget-h/approval-g/member-g/
  space-c/identity-e/grant-h/redteam 首批 42 passed
  （`--noconftest` 高载标注，终态以 CI 为准）。
- ruff F,E9 净；premerge 脚本不在稀疏树内未跑如实；tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：全角主体今后规范为一身份，混排同形主体拒绝；
同形员工名派活会被预算闸 fail-closed 拦下，须改名。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
