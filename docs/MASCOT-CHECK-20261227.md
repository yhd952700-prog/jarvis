# MASCOT-CHECK 2026-12-27 吉祥物核查续批登记

范围：吉祥物残留面——事件 payload/detail 密钥与 evil 映射、
表现 verdict 回填与入参、prune/subscribe 垃圾入参。首批
mascot-check 20261226、avatar-check 双引擎适配、persistence、
export-f 已判定面未重做，探针先实证。

## 真缺陷与修复（判定扩唯一权威 src/common/mascot_value.py）
1. payload/detail 密钥明文骑行：api_key/嵌套 token/password
   原样进事件、日志落盘、快照导出。现任意深度 secret 键丢弃
   （委托 log_value 判定，token_count 等普通键保活）。
2. evil dict 子类钩子：items()/get() 崩且 secret 原文外抛。
   现 payload/detail/activity 只认 plain dict/mappingproxy。
3. 表现 verdict 回填未判定：badge 容器、十万字 animation、
   static_badge="false"、未知 detail_keys 崩 KeyError、残缺
   activity_badge 原样进前端。现 presentation_verdict_or_none
   只认 TS 核真发形状，static 须等于状态中文标签，垃圾中性
   ValueError fail-closed；批量结果形状/长度同判定。
4. 表现入参垃圾：state 传字符串/None 崩 AttributeError、
   十万字 avatar_id 骑行、evil activity/detail 钩子崩。
   现 state 只认精确 AvatarState、avatar_id 有界判定读空、
   activity/detail 只认 plain dict。
5. prune_terminal 垃圾 before_ts 静默读 0、subscribe 容器
   agent_id 静默死订阅。现 epoch/id 判定中性拒绝。

验证：守卫先红 5 后绿 5；窄回归守卫+dual presentation 9、
mascot2026+avatar2027+persist 26 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
