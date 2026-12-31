# DECISION-CHECK 20261227

范围：决策孪生双引擎适配残留面 envelope/build/unwrap/client/sidecar/kind_fact + verdict 回填；twin-check 20261226、scenario-check 已判定面未重做，探针只临时目录实证。

真缺陷与修复（判定唯一权威 `src/common/decision_value.py`，信封委托 `failure_value` 不另立副本）：
1. secret 键 params 原样进 IPC 请求、evil dict params 钩子。现 plain dict 判定、secret 键丢弃。
2. evil str space 钩子崩且 secret 外抛、十万字 kind 文本进 IPC。现 exact 有界判定，kind 只认有界 exact 文本/Enum，垃圾读 other。
3. 非映射/evil response 崩 unwrap、容器 error name/message/reason repr 回吐。现 plain dict + error parts 判定，拒绝 reason 只认 TS 真发集，message 不回吐。
4. transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射 outcome。现只留类型名，垃圾零触达，malformed fail-closed。
5. verdict 回填未判定：额外 secret 键、容器 reason 原样回吐、`"false"` 布尔、evil dict verdict 崩。现 add/delete/clear/summary 只认 TS 核真发精确形状，垃圾中性 fail-closed。

验证：守卫先红 4 后绿 4；窄回归守卫+twin-check 非 sidecar 五测 9 passed（`--noconftest` 高载标注；含真 sidecar 的全量回归高载超时未终态，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、真 sidecar、常驻旧树、Windows 真机、真账号。
