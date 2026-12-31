# ALERT-CHECK-D 2026-12-27

范围：双引擎告警适配残留面（alert_sinks / alerts_list /
balance_alerts 的 envelope/build/unwrap/client/sidecar/judge）；
首批成本/推送/预算、续批 b 告警库、续批 c AlertManager 模型、
rule-check 双引擎适配已判定未重做。探针先实证。

## 真缺陷与修复（判定扩唯一权威 src/common/alert_value.py，委托 failure_value）
1. envelope_space_id 容器 str() repr（含 secret）进信封、十万字
   space 照收。现只认有界单 token，垃圾读 global_legacy，
   垃圾 build Space 仍 MissingSpaceError；sinks 补 envelope_space_id。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、
   secret 键 params 原样进请求。现全判定 fail-closed 中性报错，
   secret 键丢弃，真 typed 事实保活；judge() params 同判定不裸 dict()。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr
   回吐、拒绝 params secret 骑行。现中性判定，真 TS 拒绝仍 typed
   带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达
   sidecar 构造、非映射 outcome 崩。现只留类型名，垃圾零触达
   sidecar，malformed fail-closed。

## 验证
守卫 tests/test_alert_check_d_20261227.py 先红 4 后绿 4；
回归 alert 四批+双引擎三套+幂等 31 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
真 sidecar 判定、Windows 真机、真投递。
