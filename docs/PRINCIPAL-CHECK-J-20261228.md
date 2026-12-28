# PRINCIPAL-CHECK-J 20261228

主体残留影子/保留形状；principal 首批/b/e/f/g/h、owner/session 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/principal_names.py`。

## 真缺陷与修复
1. 保留占位照骑：`null`/`none`/`undefined`/`n/a`（含全角/大小写/human: 拼写）照建主体。现 squashed 影子判定拒绝；`null corp` 保留。
2. 混排同形影子：西里尔/希腊同形混 ASCII 名（`аlice`）与真 `alice` 并存。现拒绝；纯脚本名（`анна`）、`café 团队` 保留。
3. 兼容拼写第二身份：全角/数学粗体 `alice` 是第二个主体。`normalize_principal` NFC→NFKC，一身份。
4. 包围标记影子后缀：U+20D0–U+20F0/Me 类不可见填充。现拒绝。

## 验证
守卫 `tests/test_principal_check_j_20261228.py` 先红 4 后绿 4 passed；稀疏树窄回归仅守卫（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：占位/混排同形主体今后拒绝，全角拼写规范为一身份。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
