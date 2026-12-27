# RISK-CHECK 20261227

范围：合同审查风险 verdict 回填残留面（gate action、findings
category/risk/offset/证据窗、not_found_categories、
high_risk_count、title_len）。双引擎信封（contract-check-b）、
kernel 风险分类、approval risk_level、终端 risk 已判定面未重做。
探针假 _judge、只临时目录先实证。

真缺陷与修复（判定扩唯一权威 src/common/contract_value.py：
review_gate_action_or_none / review_verdict_or_none，只认 TS 核
真发形状且与探针事实一致，垃圾中性 ContractError fail-closed）：
1. gate 垃圾 action 照走、非 dict verdict 裸崩。现 exact
   {action} 且与 stripped_len 事实一致。
2. 容器 category/risk（含 secret 形状）原样进审查输出、假
   risk 分档照收。现 findings 须为首命中类、清单序、核心
   分档（high/review）精确形状。
3. 负 offset 证据摘录回绕、巨 offset 照收。现 offset/证据窗
   须与探针命中事实精确一致。
4. high_risk_count 999/"false"、title_len 负/容器、裸串
   not_found、额外 secret 键照骑行。现计数须等于 high
   findings、title_len=min(事实,120)、not_found 为精确补集、
   顶层键集精确。

验证：守卫先红 2 后绿 3 passed；窄回归守卫+dual
contract_review+contract guards+b 共 18 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 见
journal；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
