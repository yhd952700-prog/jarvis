# GAUGE-CHECK 20261227
范围：仪表残留面——reliability Gauge inc/dec、provider active-requests gauge、checkpointer status gauge、MetricRegistry collect；metrics/observability 已判定面未重做，探针先实证。
新唯一权威 src/common/gauge_value.py（finite_number/delta/stepped/start_time_or_none）。
真缺陷：inc(-3) 静默减、dec(-5) 静默增；有限增量溢出 gauge=inf；垃圾值/指标名 repr 骑行错误（含 secret）；active-requests exit无enter/双exit/中途改provider 读负数、篡改 start_time 崩；set_checkpointer_status 文档永不抛实抛；篡改 registry 混合键 collect 崩。
修复：增量只认非负有限、溢出先拒不碰 gauge、错误中性无 repr、enter 快照 label+entered 旗、start 判定、checkpointer 吞指标异常、registry 篡改清洗。
验证：守卫先红7后绿7；回归 reliability metrics+metrics-check+守卫 25 passed（--noconftest 高载标注，终态以CI为准）；ruff F,E9 净。
残留：存量坏行不回写（删数据待Hughes批）。未验：CI终态、全量conftest、常驻旧树、Windows真机、真Prometheus抓取。
