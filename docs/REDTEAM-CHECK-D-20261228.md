# REDTEAM-CHECK-D 2026-12-28

Hughes批六块天花板+24家对手+红队续批：打空间隔离残留/
冒充残留/旧数据投毒。探针只临时目录先实证全中；判定仍归
唯一权威 `src/common/space_value.py` / `member_value.py`，
影子折叠委托 `principal_names.shadow_fold_text`，不另立副本。

## 打穿的洞与修复

1. **包围标记影子空间**：Me 类 / U+20D0–U+20F0 后缀
   （`space1\u20d0`、`s1\u0488`）照作 Space/bot/company
   身份与真空间并存，存量毒行读面照回（principal 面
   principal-check-j 已拒，space 面漏）。`_invisible_char`
   两处（member/space）补 Me 判定，名称面同判拒绝。
2. **joiner 第二主体**：`alice\u200d`/`alice\u200c`/
   `al\u200dice` 照骑 legacy 成员行与 file-map owner 行，
   公司 owner 面却拒绝——同一人两个主体。两面改走
   `company_owner_or_none` 同判。
3. **manifest 同形双文件**：`data/a.txt` 与西里尔
   `data/\u0430.txt` 同清单双骑，包围标记路径照骑。
   manifest 去重改影子折叠一身份，rel 路径拒 invisible。

真实身份保留：`space-1`、`café 团队`、`café` 成员、
`data/café.txt`/`data/团队.txt` 双文件。

## 验证

守卫 `tests/test_redteam_check_d_20261228.py` 先红 3 后绿
4 passed；窄回归 redteam a–d + space b/c + company b/c +
member 各批 + principal-j **67 passed**（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）；存量包围标记空间行/joiner 成员行今后读面
跳过。未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真账号。未推公开仓/tags。
