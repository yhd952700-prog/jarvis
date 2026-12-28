# BUDGET-CHECK-I-20261228

预算残留保留占位/包围标记/Windows 别名形状；首批/a-h 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/budget_value.py`。

## 真缺陷与修复
1. 保留占位身份：`null`/`none`（含全角）/`undefined`/`n/a` 照作 task/agent/space/reservation id 与 seq tag，与真身份并存。现拒绝（session 权威同集）；`null corp`/`café 团队` 保留。（rebase 时 redteam-check-e 已先合此项与下项，冲突解为保留其版本，本批守卫复跑绿。）
2. 包围标记影子：U+20D0–U+20F0/Me 类不可见填充造第二身份（`alice⃐`≠`alice`），照进 id/reason/verdict 键。现 `_unsafe_text` 同判拒绝。
3. release row id：`null` 照呈现。现 id 委托 `task_id_or_none` 判定，reason 包围标记读空。
4. backup 后缀 Windows 别名：尾点/`2026:ads`/`con `/`null`/包围标记后缀照作自有备份。现拒绝；正常日期后缀保留。

## 验证
守卫 `tests/test_budget_check_i_20261228.py` 先红 4 后绿 4。窄回归 budget 首批+a-i 68 passed / 1 baseline-red（`test_container_identity_rejected_not_repr_stored`，stash 后同红，--noconftest 状态，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：保留占位/包围标记预算身份今后拒绝。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型结算。
