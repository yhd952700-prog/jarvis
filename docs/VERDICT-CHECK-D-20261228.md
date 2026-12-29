# VERDICT-CHECK-D 2026-12-28

裁决残留新形状；verdict 首批/b/c、envelope a/b/c 已判定面未重做。
判定仍归唯一权威 `src/common/verdict_value.py`（解码键身份委托
protocol、信封副本委托 audit、params 清洗委托 failure）。

真缺陷与修复（探针只临时目录先实证）：
1. Space 实体/注入/大小写第二身份：`&#110;ull`、`role&#58;alice`、
   `alice&#59;bob`、`global&#95;legacy` 照骑；`alice;bob`/`alice|bob`/
   `alice/bob`/`alice:bob` 等注入分隔照骑；`GLOBAL_LEGACY` 是
   `global_legacy` 桶旁的第二身份。现解码拼写与注入分隔拒绝，
   大小写桶归一 `global_legacy`，café 保留。
2. outcome 活别名 + 第二载荷：判定后改 outcome 即改已接受结果，
   未知 `error` 字段旁 outcome 读成功，NaN/巨整数照骑。现委托
   audit 信封判定：未知/编码拒绝、界内确切副本、-0.0 归一。
3. params 编码重复键与 Space 不一致：`a` 旁 `&#97;` 第二身份；
   params `space_id` 与信封 Space 不一致照骑 IPC。现编码重复拒绝，
   不一致在 build/sidecar 面零触碰拒绝（既有 TS 拒绝测试配套改
   契约错误，仍 fail-closed）。
4. evil params 键钩子：failure 入口 `dict(value)` 重哈希 evil
   str 子类键跑钩子。现直接交 `_clean_params`（dict.items +
   确切名副本，不改原映射）。
5. 影子错误名丢拒绝分类：同形字/实体拼写的
   VerificationVerdictCoreError 读通用错误。现归一核心名，
   typed refusal 分类恢复。

验证：守卫 `tests/test_verdict_check_d_20261228.py` 先红 5 后绿 5；
窄回归 verdict-d + envelope-c + dual verdict 12 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除（一处预期配套：Space 不一致改契约错误）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：实体/注入分隔 Space、编码重复 params 键、不一致
params Space 今后拒绝；GLOBAL_LEGACY 读 global_legacy。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar。
