# REDTEAM-CHECK-H 2026-12-28

红队续批：审批残留 / 预算残留 / 前科复打。探针只临时目录先实证。

## 打穿的洞

1. **命名空间前缀第二身份**：`agent:`/`bot:`/`user:`/`owner:` 是
   tag/actor 命名空间，member_value 已拒绝作裸身份，但审批
   （identity/space/approval/binding/rule/scope）与预算
   （task/agent/space/reservation/seq tag/release row id）照收，
   与裸名并存——第二预算桶、第二审批身份。全角拼写同判。
2. **自批绕过**：`decider_allowed("alice", "agent:alice")` 放行，
   存量 `bot:alice` requester 也能被 `alice` 决定。
3. **targets 同形影子**：`["alice", "аlice"]`（西里尔 а）两个
   target 并存，混排同形影子未拒。

## 修复（唯一权威）

- `approval_value._reserved_identity` / `budget_value._reserved_identity`：
  前缀表补 `agent:`/`bot:`/`user:`/`owner:`（member 先例同口径）。
- `owner_value.decider_allowed`：比对前剥离命名空间前缀
  （human/agent/bot/user/owner/role/principal，影子折叠后），
  前缀拼写与裸名同一人；不同人仍可决定，human owner 例外保留。
- `approval_value.targets_or_none` / `rule_record_or_none` targets：
  混排同形委托 `path_value.mixed_homoglyph` 拒绝/丢弃；
  纯脚本名保留。

## 验证

- 守卫 `tests/test_redteam_check_h_20261228.py` 先红 4 后绿 5 passed。
- 窄回归 redteam 首批–f + approval-i + budget-i + h：
  41 passed（`--noconftest` 高载标注，终态以 CI 为准）。
- 前科复打：human:/reserved/包围标记/VS 形状仍闭（守卫第 5 例）。
- ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

## 残留 / 未验

- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
- 部署注意：`agent:` 等前缀身份今后在审批/预算面拒绝，
  存量此类行读面判无效/跳过；decider 前缀拼写按同一人判自批。
- 未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
