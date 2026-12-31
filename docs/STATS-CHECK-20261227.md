# STATS-CHECK 20261227
范围: dashboard _scoped_audit_stats / event_breakdown 审计统计呈现面; descriptive/series/metrics/analytics/mlops stats 已判定未重做。探针只临时目录先实证全中。
真缺陷: raw get_stats 只 pop db_path, failure_alerts_file/quarantine_dir/segment/retention_anchor/backup/writer_id/unavailable_reason 骑行 HTTP; 容器/非 dict 计数崩 int(); 负数/bool/"false" 总数照收, noise>total/负 noise 造 business; breakdown 非 dict/非 str 键/容器计数崩, secret 形键骑行; 裸串 principals 逐字拆 SQL scope 数到账号 a/l, 容器 principal 崩绑定。
修复: 唯一权威 src/common/audit_value.py stats_presentation/stats_breakdown/stats_count/stats_principals allowlist 判定 (exact 计数封顶, breakdown 键有界无 secret 形封顶, 裸串一个 principal 垃圾丢弃去重封顶); dashboard 两消费面同判定。
验证: 守卫先红5后绿5; 窄回归守卫+dashboard_api+audit-check 两批 22 passed --noconftest 高载标注 (dashboard_analytics 稀疏树缺 error_types 环境红); ruff F,E9 净。
残留: 存量坏行不回写不删 (Hughes 已批, 备份+清单+CI 绿轮)。未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号。

## 续批 c (stats-check-c)
范围: 统计残留影子/隐形/一致性; 首批呈现/breakdown/count/principals 已判定未重做, b 两次执行风险停无代码。探针只临时目录先实证全中。判定仍归唯一权威 src/common/audit_value.py。
真缺陷: 全角影子字段 total_events/failures/breakdown 被忽略读 0, 全角 evidence_status 读 unavailable 藏住可用证据; breakdown 纯标点/分隔拆分 secret 骑行, 多空格/NBSP 双身份, 5000 空格填充合法键被原始长度误杀; 1000 垃圾 breakdown 行/10000 垃圾 principals 前缀遮住真实行; evil 键钩子。
修复: presentation 经 _shadow_fields 影子字段读真值、冲突/evil fail-closed; evidence 影子词读真状态; breakdown 须实质、拆分 secret 同判、空白收敛一身份、原始扫描有界 8192; breakdown/principals 有界扫描越过垃圾前缀、输出上限不变。
验证: 守卫 tests/test_stats_check_c_20261227.py 先红5后绿5; 窄回归 stats 首批+audit-e 15 passed、dashboard_api 6 passed (--noconftest 高载标注, 终态以 CI 为准); ruff F,E9 净; tests 零删除。
残留: 存量坏行不回写不删 (Hughes 已批, 备份+清单+CI 绿轮)。未验: CI 终态/全量 conftest/常驻旧树/Windows 真机/真账号。
