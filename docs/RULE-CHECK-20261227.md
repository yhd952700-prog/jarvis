# RULE-CHECK 20261227

范围：规则残留面——双引擎 alert_rule（alert.rule）与
email_rules（email.rules）适配层
envelope/build/unwrap/client/sidecar/judge。首批 rule-check
20261226 已判定纠正/邮件规则存量与写面、correction-check
已判定 correction.rules 适配层，未重做；TS 核心仍是裁决
唯一权威，探针先实证。

## 真缺陷与修复（判定扩唯一权威 src/common/rule_value.py，委托 failure_value）
1. 容器 space str() repr（含 secret）进 IPC 信封、十万字 space 照收。
   现只认有界单 token，垃圾信封读 global_legacy，垃圾 build Space
   仍 MissingSpaceError。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、
   secret 键 params 原样进请求。现全判定 fail-closed 中性报错，
   secret 键丢弃，真 typed 事实（布尔/计数/阈值/operator）保活。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr
   回吐、拒绝 params secret 骑行。现中性判定，真 TS 拒绝仍 typed
   带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达
   sidecar、非映射 outcome 崩。现只留类型名，垃圾信封零触达
   sidecar，malformed fail-closed；judge() params 同判定不裸 dict()。

## 验证
守卫先红 6 后绿 7 passed（tests/test_rule_check_guards.py）；
回归守卫+首批 rule+双引擎 alert/email+correction 守卫
26 passed（--noconftest 高载标注，终态以 CI 为准；稀疏树
补 sidecar/ 后全绿）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
