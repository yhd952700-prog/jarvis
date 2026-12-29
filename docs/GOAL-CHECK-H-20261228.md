# GOAL-CHECK-H 20261228

目标残留新形状核查（goal a-g 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/goal_value.py`（非 ASCII 分隔委托 grant、保留词委托
principal、影子词委托 retention、标注 PII 委托 redaction、Space 委托 space，
不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 非 ASCII 命名空间身份照骑：`human密alice`/`role😀alice` 与裸名并存。现拒绝；`alice密bob`/café/llama3:8b 保留。
2. leet 保留占位照骑：`gl0bal_legacy`/`nu11`/`n0ne`/`undef1ned`。现拒绝。
3. 裸邮箱 id 被拒：`alice@example.com` 被 split-secret PII 扫描读空。现保留，标注邮箱仍拒绝。
4. 包裹/leet 枚举读默认：`[completed]`/`c0mpleted`/`f41led`/`h1gh` 读 pending/medium，终态复活。现读真词，垃圾仍默认。
5. metadata/result 影子重复键双存：`4uthor` 旁 `author` 两身份。现一身份 first-wins；`token_count` 真计数保留（此前被敏感键判定丢弃）。
6. 连字符标注值照骑：`身份证号-<号码>`/`magic_link-<值>` 照骑 metadata/title/error。现拒绝；裸主题词/password manager 散文/Weekly report 保留。
7. 全角/包裹计数读 0：`４００`/`[400]`。现读 400。
8. 包裹 Space 照骑：`[Acme]`/`Acme•`/`human密alice`。现拒绝；`space-1`/`global_legacy` 哨兵保留。

## 验证
守卫 `tests/test_goal_check_h_guards.py` 先红 6 后绿 6。窄回归与 ruff 见 journal。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
部署注意：上述拼写今后拒绝/读真词，裸邮箱 id 与 token_count 保留。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
