# CONTEXT-CHECK-B 2026-12-27

上下文残留面（context_compression + context_budget verdict 回填）；
context 首批（request/personal）、factory 上下文工厂、budget/savings/
telemetry 已判定面未重做。判定扩唯一权威 `src/common/context_value.py`
（exact_text/bounded_id/verdict_int/verdict_indices/strict_json_object，
严格 JSON 委托 atomic_value）。探针只临时目录先实证全中。

## 真缺陷与修复
1. evil str 子类钩子：classify/estimate_tokens 崩且 secret 外抛。
   现 exact 拷贝判定，钩子不跑；retrieve_token 容器照哈希，现拒绝。
2. 引擎回包 evil property 崩 compress（承诺绝不抛）；available
   返回 "false" 真值照压。现回包判定中立失败、只认真 True；
   审计 space/principal/tool 100k 照骑行，现 256 有界。
3. 原文存储：符号链接读目录外文件、重复键复活过期条目、
   5MB put/20MB get 无界、100k space 照存、垃圾 base 构造照收
   后崩。现链接拒绝、严格 JSON、put/get 有界、id 有界、
   base 构造判定。
4. 预算 verdict 回填未判定：bogus env source 返回 (None,"env")、
   summary/trim index -1 回绕他条消息、垃圾 window 原文进
   ValueError、summarize 非 callable 裸崩。现 verdict 精确判定
   中性 TypeError 零回吐，summarize 构造判定。

## 验证
守卫先红 5 后绿 6 passed；窄回归 context 两批+dual context-budget
17 passed、savings+telemetry+personal 42 passed（--noconftest
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 headroom。
