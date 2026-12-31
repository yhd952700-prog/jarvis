# OWNER-CHECK-C 2026-12-27 主人核查续批 c

范围：`src/gateway/owner.py` 残留呈现/门禁面 + `_accounts.public_member`
公共投影。owner-check（human/decider/approvers/建公司/渠道/runtime）、
owner-check-b（治理/运营/桌面旗标）、goal-check-c（owner 目标快照）
已判定面未重做，探针先实证。存量坏行只清洗不回写不删（Hughes 已批
删坏行，须备份+清单+CI 绿轮，本线未删数据）。

## 真缺陷与修复（扩唯一权威 src/common/owner_value.py）

判定新增 `owner_label`（委托 profile_value.judge_single_line）、
`owner_subtree`、`owner_warnings`、`owner_count`；旗标复用
`owner_flag`，secret 清洗委托 `log_value.judged_jsonable`。

1. **假主人门**：`require_owner` 的 `is_root="false"`/容器真值放行
   Owner 面。现只认真 True，拒绝审计 actor 判定、日志不带 repr。
2. **来源面骑行/崩**：容器 root principal/created_at repr（含
   secret）上屏、裸串 warnings 逐字拆、容器 warning 无界骑行、
   非节点 root 崩。现全判定，warnings 封顶 50、迁移来源优先。
3. **成员投影骑行**：`public_member` 容器 principal/status/
   created_at repr 上屏、裸串 permissions 逐字拆、容器权限条目
   骑行；`_member_entry is_root="false"` 读假 owner。现判定投影
   （权限委托 identity_value.permissions_or_empty）、旗标只认真 True。
4. **总览/我崩与骑行**：篡改节点 sort/by_status 崩、usage summary
   secret 键骑行、`standalone="false"` 读真、裸串 subtree 长度当
   成员数、容器 principal 上屏。现全判定清洗。
5. **审计范围子串绕过**：裸串 subtree 时 `"alice" in "alicebob"`
   子串命中且 scope 逐字拆；篡改事件行崩、secret 键骑行、垃圾
   limit/reverse 照收。现 subtree 判定、事件行判定清洗、参数判定。
6. **假审计成功**：`_audit_owner` 容器 actor/target/details 骑行
   审计链、record_event 回 `"false"` 读成功；`_audit_count` 裸串/
   容器 principals 照查。现全判定，只认真 True。

验证：守卫 `tests/test_owner_check_c_20261227.py` 先红 6 后绿 6；
回归 owner 三批+goal-check-c 25 passed、member-check 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）；owner6 守卫 7 红为
稀疏树缺 ui2-clean/index.html 既有环境；ruff F,E9 净。

如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
