# REPORT-CHECK-K 2026-12-28

报告残留新形状续批 k（接管停线 j）。report a-i 已判定面未重做（j 停线未改码），探针只临时目录先实证全中。判定仍归唯一权威 `src/common/report_value.py`（身份形状委托 grant、标注文本委托 mascot、词表影子委托 retention `shadow_word`、集合影子去重委托 grant `_shadow_dup`、裸邮箱委托 approval `_bare_email`，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：同义词命名空间第二身份、标注 PII 照骑、裸邮箱被拒、包裹词表读未知。

## 真缺陷与修复
1. **同义词/非 ASCII 命名空间、leet 保留、变体分隔身份照骑**：`account:`/`person:`/`identity:`/`contact:`/`operator:`/`sender:`/`author:`/`creator:`/`approver:`/`reviewer:`/`manager:`/`leader:`/`staff:`/`worker:alice`、`human密alice`/`role😀alice`、`nu11`/`n0ne`/`undef1ned`/`gl0bal_legacy`、`alice•bob`/`alice⁄bob` 照作报告身份与裸名并存。现委托 grant 身份形状权威拒绝；`read:docs`/`llama3:8b`/café/`memory.search`/`mary-ann` 保留。
2. **标注 PII/bank-pin/leet 敏感照骑**：身份证号标注值/`magic_link-<值>`/`invite_code-<值>`/`bank_account-<数字>`/`pin code 1234`/`my pin is 1234`/`credit-score-750`/`信用分 750`/`passw0rd`/`s3cret`/`t0ken` 照进 report_text/title/cell。现委托 mascot 标注权威拒绝；`token count 5`/`password manager notes`/`bank account explained`/裸 `magic_link` 散文保留。
3. **裸邮箱被拒（基线回归）**：`alice@example.com` 被 secret 形状读空，report-i 守卫在基线红。现精确裸邮箱保留，标注邮箱仍判定。
4. **包裹/leet 词表读未知**：`[pending]`/`pending。`/`[approved]`/`appr0ved` 读未知藏状态。现委托 retention `shadow_word` 读真词；垃圾仍拒绝。
5. **leet 影子行双存**：`alice`/`4lice` 在 mapping/list 两行。现委托 grant `_shadow_dup` 一身份首拼写胜；`mary-ann`/`maryann` 分隔拼写仍 distinct。

## 验证
守卫 `tests/test_report_check_k_20261228.py` 先红 5 后绿 5；窄回归 report 首批–i+k **62 passed**（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝，包裹/leet 词表今后读真词，裸邮箱保留。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
