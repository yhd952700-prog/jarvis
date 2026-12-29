# APPROVAL-CHECK-P 2026-12-28

审批核查续批 p。approval a-o 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/approval_value.py`（leet 保留委托 catalog、
非 ASCII 分隔委托 grant、标注值委托 redaction/retention/privacy、敏感键委托
event/redaction，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. 非 ASCII 命名空间 / leet 保留第二身份：`human密alice`、
   `role😀alice`、`nu11`、`n0ne`、`undef1ned`、`gl0bal_legacy`
   照作 identity/space/approval/exact-token 与裸名并存。现拒绝；
   `alice密bob`/mary-ann/alice.bob/café/AT&T 保留。
2. 裸邮箱被拒（基线回归）：`alice@example.com` 被 secret/PII 形状
   读空，与 principal/label/space 保留定版矛盾。现 identity/space/
   subject/targets/decision author/rule created_by 保留，标注邮箱
   仍拒绝。
3. 连字符标注值照骑：身份证号-<号码>、magic_link-<值>、
   invite_code-<值>、取件码-<码>、credit-score-750 及 leet 敏感
   passw0rd/s3cret/t0ken 照骑 subject/identity/targets/decision
   note。现拒绝；password manager/password-manager review、
   credit score explained、token count、token_count/author 保留。
4. decision 嵌套敏感/PII 键照骑：`{"x": {"magic_link": ...}}`、
   invite_code/reset_code/passw0rd/s3cret/voter_id/credit_score
   嵌套照进执行 payload，顶层早已拒绝。现整份拒绝；
   cmd/author/token_count 保留。
5. 命名空间影子键照骑：`human密space_id`/`human:space_id`/
   `role:agent_id`/`human:consumed` 旁真字段呈现第二 scope/
   binding 声明。现整份拒绝；普通 extra key note 保留。

## 验证

守卫 `tests/test_approval_check_p_20261228.py` 先红 5 后绿 5。
窄回归与 ruff 见 journal（--noconftest 高载标注，终态以 CI 为准）。
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：上述拼写今后拒绝，裸邮箱身份保留。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
