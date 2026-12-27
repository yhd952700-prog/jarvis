# OWNER-CHECK-D 2026-12-27 — 主人残留面判定

范围：approvals owner 门（`_owners_for`/`_principal`/`_is_root`/
`require_root_principal`）+ owner_summary 五数（root 标记/计数/
日志/now）+ `src/common/owner_value.py` 残留界。owner-check
a/b/c、admin-check 已判定面未重做。探针先实证，判定唯一权威
`owner_value`（owner_flag/owner_principal_or_none/owner_subtree/
owner_count），不另立副本。

## 真缺陷与修复

1. **owner 门真值绕过**：`is_root="false"`/`1`/`"yes"` 真值过
   `require_root_principal`，且返回容器 principal 原样（含
   secret）。现 `_is_root` 走 `owner_flag` 严格 bool，principal
   判定为空一律 403。
2. **owners 形状**：裸串 subtree 逐字拆成单字母 owners，容器/
   None/123 条目 `str()` 化进 owners，`standalone="false"` 照加
   local-default，容器 principal 裸崩 unhashable。现
   `owner_subtree` + 判定 principal + `owner_flag(standalone)`。
3. **_principal repr**：`str()` 容器 principal 骑行。现判定或空。
4. **汇总假计数/日志泄漏**：`_record` 以 `int()` 强转
   True/3.9/-5/"7" 为真数；`_task_count` 错误 repr 含 secret 且
   logger `exc_info` 原文进日志；`_unread` root/standalone 真值
   （"false" 读 root 通知范围）、容器 principal 直达通知查询；
   `now` 字符串强转/容器裸崩。现计数走 `owner_count`、错误中性
   零回吐、日志只留异常类型名、标记走 `owner_flag`、principal
   判定、now 只认真数值。
5. **telegram sender int 无界**：`10**5000` 裸崩 ValueError，
   `0` 读 owner sender `"0"`。现非零且 `abs < 10**19`。
6. **approvers 无上限**：5000 照收，与 MAX_PRINCIPALS=1000
   口径不一致。现超限读 None fail-closed。
7. **actor max_len 垃圾**：容器裸崩、负数切片读近似文本。现
   垃圾回落默认界 200。

## 验证

守卫 `tests/test_owner_check_d_20261227.py` 先红 7 后绿 7；
回归 owner-d + admin + scope 20 passed（`--noconftest` 高载
标注，终态以 CI 为准）；account-scope 三层套件收集红为稀疏树
缺 `tests.auth_fixture` 既有环境；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿
轮，本线未删数据）。如实未验：CI 终态、全量 conftest、常驻
旧树、真账号/真通知、Windows 真机。
