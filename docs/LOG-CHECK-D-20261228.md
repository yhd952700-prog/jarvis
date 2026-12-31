# LOG-CHECK-D 2026-12-28

日志残留新形状；log 首批/b/c 已判定面未重做，探针只临时
目录先实证全中。判定仍归唯一权威 `src/common/log_value.py`
（标注/空格 token 委托 mascot、影子词委托 retention
`shadow_word`、路径段委托 archive，不另立副本）。24 家嘲讽
按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **敏感同义词键照骑**：`bank_account`/`pin_code`/
   `magic_link`/`credit_score`/`ssh_key`（及编号拼写）照进
   log extras 与 IPC params。现整份丢弃；author/token_count
   保留。
2. **影子重复键第二数据集**：`author` 旁 `4uthor`/`Author`、
   `enabled` 旁 `en4bled` 双骑。现首拼写胜、影子重复丢弃。
3. **标注/空格 token 值与 message 照骑**：`my pin is 1234`/
   `teacher account:alice` 照进 extras（redact_text 不抓标注）
   与 message。现短值读 None、message 拒绝；token count 5 /
   bank account explained / password manager notes 散文保留。
4. **Space 第二身份**：变体/包裹/命名空间/空格 token 拼写
   照骑裸 id 旁。现拒绝；`global_legacy` 哨兵 exact 保留。
5. **ts 标注照骑、level 影子词读幻影**：标注 ts 照回吐；
   `ERR0R`/`【ERROR】` 读 INFO 静默降级。现 ts 拒绝、影子
   拼写读真词，未知仍 INFO。
6. **路径变体段**：`alice•bob`/`【alice】` 段照骑 log
   path/tail。现委托 archive 成员判定拒绝；普通路径保留。

## 验证

守卫 `tests/test_log_check_d_20261228.py` 先红 6 后绿 6；
窄回归 log 首批/b/c/d + diagnostics-b **28 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。部署注意：上述拼写/键今后拒绝/丢弃，散文与
哨兵保留。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
