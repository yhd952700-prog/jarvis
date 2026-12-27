# COUNTER-CHECK 20261227
范围：计数残留面——reliability Counter inc/set/sample/registry、员工单调计数合并（snapshot/delta/merge）、审计失败计数 record/get/alerts limit；metrics/gauge/observability 已判定面未重做，探针先实证。
新唯一权威 src/common/counter_value.py（有限判定委托 gauge_value）。
真缺陷：Counter 有限增量溢出暴露 +Inf；篡改 name/_metric 崩；员工计数 NaN/inf 组件崩（转换在 try 外）、bool 照计、负结果、容器 agent id 崩 snapshot；审计失败计数文档永不抛实抛（垃圾 affected_writes）、裸串 callers 逐字拆、天文 affected 无界分配、篡改总数原样返回、alerts 垃圾 limit 崩切片。
修复：溢出先拒不碰 counter、篡改中性 ValueError/TypeError 无 repr、合并组件全判定（垃圾 memory 保 disk、垃圾 disk 保 memory、垃圾 baseline 取单调 max、结果钳非负）、id 只认有界文本、失败描述判定封顶 10000、总数只认真非负 int。
验证：守卫先红 6 后绿 7；回归见 journal（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9。
残留：存量坏行只清洗不回写（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Prometheus 抓取。
