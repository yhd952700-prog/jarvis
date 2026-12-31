# REFUSAL-CHECK 2026-12-28

拒绝残留影子/evil/secret 形状；verdict/sandbox/document 已判定面不重做，
探针只临时目录先实证。判定归唯一权威 `sandbox_value`/`document_value`，
文本委托 `failure_value`，split-secret 委托 `audit_value`，不另立副本。

## 真缺陷与修复
1. `sandbox_refusal_reason_or_none`：evil str 子类钩子崩；全角/ß 拼写
   （`islower` Unicode 宽）是第二身份；secret 形 token 照骑为 reason，
   与调用方 never-echo-secret 契约矛盾。现 exact str、NFKC 一拼写、
   ASCII snake_case token、split-secret 拒绝。
2. `sandbox_blocked_reason_or_invalid`：evil dict/str 钩子崩整轮判定；
   secret/bidi reason 原文照骑。现 exact dict，文本委托
   `failure_text_or_empty`，垃圾读 `invalid_verdict`（blocked）。
3. `unwrap_response` kind：secret/bidi/evil str 原样进
   `SecurityRefusalError.kind`。现 exact dict 读、委托同一 token 判定。
4. document refusal stage：`___`/尾下划线纯标点 token 照骑为 typed
   params。现 `[a-z]+(_[a-z]+)*`。

## 验证
守卫 `tests/test_refusal_check_20261228.py` 先红 4 后绿 4 passed；
窄回归 dual contract parity 8 passed / 5 红（stash 基线同红，稀疏树，
`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在树内未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar。
