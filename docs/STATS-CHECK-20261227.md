# STATS-CHECK 20261227
范围: dashboard _scoped_audit_stats / event_breakdown 审计统计呈现面; descriptive/series/metrics/analytics/mlops stats 已判定未重做。探针只临时目录先实证全中。
真缺陷: raw get_stats 只 pop db_path, failure_alerts_file/quarantine_dir/segment/retention_anchor/backup/writer_id/unavailable_reason 骑行 HTTP; 容器/非 dict 计数崩 int(); 负数/bool/"false" 总数照收, noise>total/负 noise 造 business; breakdown 非 dict/非 str 键/容器计数崩, secret 形键骑行; 裸串 principals 逐字拆 SQL scope 数到账号 a/l, 容器 principal 崩绑定。
修复: 唯一权威 src/common/audit_value.py stats_presentation/stats_breakdown/stats_count/stats_principals allowlist 判定 (exact 计数封顶, breakdown 键有界无 secret 形封顶, 裸串一个 principal 垃圾丢弃去重封顶); dashboard 两消费面同判定。
验证: 守卫先红5后绿5; 窄回归守卫+dashboard_api+audit-check 两批 22 passed --noconftest 高载标注 (dashboard_analytics 稀疏树缺 error_types 环境红); ruff F,E9 净。
残留: 存量坏行不回写不删 (Hughes 已批, 备份+清单+CI 绿轮)。未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号。
