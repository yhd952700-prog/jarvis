# VERIFIER-CHECK 2026-12-28

范围：Verifier 残留新形状；execution-check-b（values_match/criteria/output/artifact 目录冒充）已判定面未重做。探针只临时目录先实证全中。判定归唯一权威 `src/common/executor_value.py`（新增 `merged_criteria_or_empty`、保留键规范化），不另立副本。24 家嘲讽按 Hughes 令一直开到他们嘲我们变态真狠，本批还账点：零条判据被查也能满分成功、空文件/链接也能证明写过。

## 真缺陷与修复

1. **content-only 零查满分**：判据只有 `{"content": ...}` 且无 claimed artifact 时，content 被 dict-match 排除后 total=0、score=1.0 SUCCESS——零条被查读满分。现 content 真读回匹配才 SUCCESS，无 artifact 读 FAILED 待重规划；影子拼写 `Content` 同判（保留键 content/written/path/file 规范化）。
2. **空文件/符号链接证明写过**：Verifier 只查 isfile，空文件与指向既有文件的 symlink 都 SUCCESS，而 `artifact_currently_exists` 读空文件未证明——两套判定。现统一：非空普通文件、永不 symlink（显式空 content 匹配是唯一空文件证明）；`artifact_currently_exists` 同拒 symlink。
3. **篡改 success/error**：构造后 `success="false"`/1 bool() 读成功照 SUCCESS；evil/container error 崩 verify 或 repr 骑 feedback。现 verify 内再判定：只有真 True 算成功，error 经 `error_text_or_none`（secret 打码、容器/evil 读中性文案、诚实错误文本保留）。
4. **影子判据合并双份**：goal `Status` + task `status` 两行矛盾判据并存，task 覆盖从未覆盖只稀释分数。现 `merged_criteria_or_empty` 影子折叠合并、task 拼写胜、一行一判据。

## 验证

守卫 `tests/test_verifier_check_20261228.py` 先红 4 后绿 4；窄回归 verifier+execution-check-b+defect-e 16 passed，execution/executor 守卫批 24 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：content-only 无 artifact 今后 FAILED、空/symlink claimed 文件今后不证明、篡改 success 今后不算成功。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
