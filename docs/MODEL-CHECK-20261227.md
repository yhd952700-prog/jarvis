# MODEL-CHECK 20261227 模型核查

范围：模型残留面——gateway 模型注册表 + 扩展注册表 from_dict/查询/状态/成本；
config-check-b（模型配置中心）、hub-check（Model Hub runtime）、localmodel、
discovery、auto_pick 已判定面未重做，探针先实证。

## 真缺陷与修复（新唯一权威 src/common/model_value.py，文本委托 catalog_value、钱委托 money_amount）
1. 注册表 from_dict 容器 model_id/provider/status/owner 原样骑行（含 secret）、
   capabilities 非 dict/时间垃圾崩。现身份判定拒、status 只认词表读 active、
   owner/version 清洗、坏时间拒、caps 非 dict 读空。
2. 查询容器崩：get/unregister/get_by_provider/get_by_status/__contains__
   unhashable TypeError；register 容器 id 崩；update_status 容器 status 照写。
   现全判定，垃圾读 None/空/False，update_status 垃圾零写入（索引 quirk 双引擎 parity 保留）。
3. 注册表 from_dict 一坏行毒化整表。现坏行跳过不回写，好行保留。
4. 扩展注册表 from_dict：tier/status/capability 垃圾崩、裸串 capabilities 逐字拆、
   负数/NaN 成本照收估算负/NaN、tags 裸串、benchmarks secret 骑行、容器 id 骑行。
   现枚举垃圾读默认、裸串一个 capability、成本 finite_nonnegative 判定、
   tags/benchmarks/owner 清洗，estimate_cost token/成本判定。
5. 扩展 get/unregister 容器崩。现判定读 None/无操作。

## 验证
守卫先红 5 后绿 5 passed；回归 guard+dual-registry 11 passed
（--noconftest 高载标注，终态 CI）；ruff F,E9 净。
残留：存量坏行只跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows、真 provider。

## 续批 b（双引擎 model-pick 适配残留面）
范围：envelope/build/unwrap/client/sidecar；首批注册表、localmodel/
discovery/hub/auto_pick 已判定未重做，探针先实证。
真缺陷与修复（判定扩唯一权威 model_value，委托 failure_value）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space 照收。
   现只认有界单 token，垃圾信封读 global_legacy，垃圾 build Space
   仍 MissingSpaceError。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、
   secret 键 params 原样进请求。现全判定 fail-closed 中性报错，
   secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr
   回吐。现中性判定，真 TS 拒绝仍 typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达
   sidecar、非映射 outcome 崩。现只留类型名，垃圾零触达
   sidecar，malformed fail-closed。
验证：守卫先红 5 后绿 5 passed；回归 guard b+dual model-pick+
首批 guard 14 passed（--noconftest 高载标注，终态 CI）；
ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、Windows。
