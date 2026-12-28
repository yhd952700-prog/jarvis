# presentation-check-b 20261227

范围：forecast presentation 残留 exact/secret/无界形状。
presentation 首批、metrics a-e、mascot/avatar 已判定面
未重做，TS 判定核心未动，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/metrics_value.py`。

真缺陷与修复：

1. error parts secret 原文骑行：failure 文本判定不筛
   secret/bidi，plain-string secret message/reason 照进
   raised error 与 sidecar 拒绝信封。现
   `presentation_error_parts` 二次判定 name/message/reason，
   secret/bidi 读中性，真 TS 拒绝仍 typed。
2. evil Mapping 造信封：`unwrap_response`/sidecar
   request/outcome 的 `get()` 钩子伪造 ok/result。现只认
   exact dict + `dict.get`。
3. label/trend/steps 回填骑行：secret/bidi label、
   evil-len 长 label、evil-int steps 照进结果。现
   `presentation_refill_text` exact 有界 secret/bidi-free，
   steps 只认 exact int。
4. projected 事实捕获无界：注入 forecaster 的无限/巨
   projected 序列挂死。现封顶 1,000,000（对齐 forecast
   projected 权威），超限 error fact 核心拒绝。
5. 类型名 secret 骑行：secret 形模块/类名进 IPC facts、
   异常类型名进 unavailable/transport 报错。现
   `presentation_name_or` 只认有界标识符段。
6. verdict 形状不一致：有限 decimal 文本溢出 inf
   （`1e999`，非 canonical roundDecimal 输出）照收；
   ok verdict sample<4、insufficient sample>=4 或
   required_sample!=4、gate proceed sample<4 照过；
   evil-eq status/error 子类骑行。现全判定 fail-closed。

验证：守卫先红 4 后绿 4 passed；窄回归守卫 +
presentation 首批 + metrics d/e + dual forecast
presentation 共 25 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
