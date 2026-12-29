# Webhook 核查续批 f（2026-12-28）

范围：webhook 残留新形状；首批/b/c 已判定面未重做，d/e 停线未开工，本批接管 e。探针只临时目录先实证全中。判定仍归唯一权威 `src/common/callback_value.py`（第二身份委托 metrics、敏感键委托 privacy、标注/secret/命名空间词干委托 mascot，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：包裹/变体/空格 token 第二身份、payload/query 敏感键与标注值照骑投递存储、命名空间 hook/counts 读丢。

真缺陷与修复：
1. **包裹/变体/空格 token 第二身份照骑**：`【alice】`/`alice•bob` id、`teacher account:alice`/`team nu11` 标签、`【appr-9】` 审批 id 照作第二身份与裸名并存。现拒绝；Alice Smith/café/裸电话/whatsapp canonical 保留（电话 id 此前被上游 usage 收紧误拒读空，一并在权威先判保留）。
2. **payload 敏感键/标注值照骑**：`bank_account`/`pin_code`/`credit_score`、嵌套 `ssh_key`、`my pin is 1234`/`teacher account:alice`/secret 形值照进投递存储。现整份拒绝（payload 契约不静默改写发送方内容）；author/token_count/散文保留。
3. **URL query 敏感/标注照骑**：敏感 query 键与标注/空格 token query 值照进存储的投递 URL。现拒绝；author query 保留。
4. **命名空间 hook/counts 读丢**：`account:on_start` hook 静默不触发、`tenant:delivered` 计数静默丢。现读真词/真计数；未知命名空间尾仍未知。

验证：守卫 `tests/test_webhook_check_f_20261228.py` 先红 4 后绿 4；窄回归 callback/webhook/telegram/whatsapp 43 passed / 5 红（tenacity 本地缺失基线）、channel 全批 24 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：上述拼写今后拒绝/读真词，含敏感键的存量 payload/URL 今后入队拒绝须改发送方。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真平台推送。
