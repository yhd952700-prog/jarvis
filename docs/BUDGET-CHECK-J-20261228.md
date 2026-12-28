# BUDGET-CHECK-J (2026-12-28)

预算残留续批 j。判定仍归唯一权威 `src/common/budget_value.py`，
首批/a–i 与 redteam 已判定面未重做，探针只临时目录先实证。

## 真缺陷与修复
1. **数字影子拼写照铸限额**：`_fact` 的 Python `int()`/`float()`
   静默规范下划线与非 ASCII 数字拼写（`1_000`、全角、阿拉伯-印度
   数字），TS 核心读垃圾、探针却铸成真限额事实。现字符串数字事实
   只认 ASCII 规范拼写，影子拼写 int/float 事实皆空（fail-closed）；
   ` 5 `、`1.5`、`-3` 保留。
2. **backup 硬链接照收**：回滚只拒符号链接，硬链接到任意文件的
   同级 `*.bak-*` 照过——同一任意文件回滚换个名字。现要求单链接
   常规文件。
3. **release 行非整数截断呈现**：存量 `extra_calls=1.9` 视图截成
   1，呈现从未写过的授权。现计数只认整数（镜像
   `stored_count_or_none`），非整数读 0；`extra_cost` 小数保留。

## 验证
守卫 `tests/test_budget_check_j_20261228.py` 先红 3 后绿 3。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真结算。
