# FORECAST-CHECK 20261227

范围：双引擎 series forecast 适配 envelope/build/unwrap/client/sidecar + steps 事实 + verdict 回填；forecast presentation、metrics a/b/c 已判定面未重做，探针只临时目录先实证全中。

真缺陷与修复（判定唯一权威 `src/common/forecast_value.py`，信封委托 `failure_value` 不另立副本）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space 照收 → 只认有界单 token，垃圾读 `global_legacy`，垃圾 build Space 仍拒。
2. unhashable method 崩、未知 method 回吐、裸串 params 崩、secret 键 params 骑行、evil dict 子类钩子 → 全判定 fail-closed，secret 键丢弃，钩子不跑。
3. 非映射 response/error 崩 unwrap、容器 error repr 回吐 → 中性判定，真 TS 拒绝仍 typed 带 reason。
4. transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射 outcome 崩 → 只留类型名，垃圾零触达，malformed fail-closed。
5. steps 事实 repr 骑行容器/字符串内容、天文 int 巨文本进 IPC → 只送类型名/有界文本，bool/有限 float 安全 repr 保活。
6. verdict 回填未判定：裸串 projected 逐字拆、负/bool 投影、长度与步数不符、NaN confidence、inf slope、容器 trend、bool basis、额外键 secret、非映射崩 → `forecast_verdict_or_none` 只认 TS 核真发形状（六键精确、投影非负有限且长度等于步数、confidence 0..1、trend 枚举、basis 一致性含空/单样本不编造、趋势与斜率一致），垃圾中性 `ForecastError`。

验证见 journal。存量坏行不删；CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号未验。
