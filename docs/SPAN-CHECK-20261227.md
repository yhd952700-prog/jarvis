# SPAN-CHECK 2026-12-27 跨度核查
范围：reliability TracingSpan 残留面（存储属性/set_attribute/add_event/record_exception/set_status/进出生命周期/篡改 start）；tracing/observability create_span 已判定面未重做，探针先实证。
真缺陷：token/password 属性原样存 .attributes 并进 span_end 日志；容器/NaN 属性照存；add_event/record_exception/set_status 垃圾透传 SDK；重复 __exit__ 双记 duration/日志；篡改 start 崩 exit。
修复：新唯一权威 src/common/span_value.py（属性判定委托 tracing_value 脱敏）；存储与日志只留判定属性，事件名/属性判定，异常只认真 BaseException，状态只认真 Status/文本码，exit 幂等，duration 判定。
验证：守卫先红2后绿3；回归 tracing+reliability+span 15 passed（--noconftest 高载标注，终态 CI）；ruff F,E9 净。
未验：CI终态、全量conftest、常驻旧树、Windows真机、真OTLP导出。
