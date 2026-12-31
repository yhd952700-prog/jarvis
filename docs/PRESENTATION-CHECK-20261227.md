# presentation-check 20261227

范围：双引擎 forecast presentation 适配层
envelope/build/unwrap/client/sidecar + verdict/gate 回填 +
事实捕获残留面。mascot presentation verdict
（mascot-check）、avatar 双引擎适配（avatar-check）、
metrics a/b/c 已判定面未重做，TS 判定核心未动，
探针先实证。

真缺陷与修复（判定扩唯一权威
`src/common/metrics_value.py`，信封委托
`failure_value` 不另立副本）：

1. 容器 space `str()` repr（含 secret）进 IPC 信封、
   十万字 space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍
   `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐。现中性判定，真 TS 拒绝仍
   typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar、非映射 outcome 崩。现只留类型名，
   垃圾零触达 sidecar，malformed fail-closed。
5. verdict 回填未判定：非映射崩、容器
   sample/note/trend/label 骑行、未知 status 照收、
   裸串 projected 逐字拆、容器 projected 元素骑行、
   容器 error 崩。现 `presentation_verdict_or_none`
   只认 TS 核真发形状（status 枚举、sample 真 int、
   canonical decimal 串含 nan/inf、projected/interval
   等长且 step 顺序、note/basis/trend 有界文本），
   垃圾中性 contract error fail-closed；注入
   forecaster 的 trend/label/steps 回填同判定。
6. gate `proceed="false"` 真值跑注入 forecaster。现
   `presentation_gate_or_none` 只认 exact bool，垃圾
   verdict 零运行。
7. 事实捕获 secret 骑行：转换异常原文（如 secret
   串元素）与 steps 容器 repr 进 IPC facts。现只留
   异常/类型名。

验证：守卫先红 6 后绿 7 passed；窄回归守卫 + dual
forecast presentation（真 TS 核形状保活）+ metrics
a/b/c 共 32 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
