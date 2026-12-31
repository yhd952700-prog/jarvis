# ALERT-CHECK 2026-12-27 提醒核查

范围：提醒残留面——成本提醒本体/读面、提醒推送负载与熔断
事件 id、预算提醒入口形状。通知中心（notify-check）、系统
告警（warning-check）、投递（delivery-check）、监控
（monitor-check）已判定面未重做，探针先实证。

新唯一权威 `src/common/alert_value.py`（文本委托
warning_value）：名/正文有界真文本、有限真数值、epoch、
tag 封顶、计数、旗标只认真 True。

## 真缺陷与修复
1. CostAlert 垃圾照收：容器 budget_name/message（含 secret）
   原样进 to_dict、NaN/inf 数值、串 level 崩 to_dict。现构造
   全判定 ValueError 不回吐，to_dict 篡改复判。
2. recent_alerts 篡改崩：alerts 裸串/坏行/坏 timestamp 排序
   崩。现只留判定行，垃圾读空。
3. 提醒推送容器骑行：bot_id/subject 容器 repr（含 secret）进
   标题/正文/tag，tag 原样无界带换行，recovered="false" 假
   恢复。现身份判定、tag 封顶 128、旗标只认真 True；巡检
   文案同口径；notify_event kind/event_id/account 判定；
   机主解析只认真 True 根/活跃、容器 principal 不骑行。
4. 熔断事件 id 崩/骑行：opens 垃圾 int() 崩、容器 subject
   repr 进 id。现计数判定、身份判定封顶；监听器事件形状/
   recovered/计数同判定。
5. 预算提醒入口崩：bot 非 dict、owner/id 容器、month/usage
   垃圾崩；archived="false" 假归档跳过；state budget_alerts
   非 dict、存量 record 非 dict 崩；approval_error 异常原文
   骑行。现全判定，错误只留类型名，抑制旗标只认真 True。

## 验证
守卫 tests/test_alert_check_20261227.py 先红 5 后绿 5；
回归 cost/budget/notify/warning 守卫同跑绿，radar-alert
4 红 stash 前后同红（台账状态既有，--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行只跳过不回写（删数据 Hughes 已批，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真推送到达。

## 续批 b（observability 告警库残留面）
范围：AlertStore 路径/存量 hash 字段/过滤/统计/dispatch 旗标；
成本提醒/推送/预算（首批）、warning/delivery/notify 已判定面未重做。
判定扩唯一权威 alert_value（store_path/hash_alg/chain/filters）。
1. 容器/空/int 路径崩或读 cwd。现判定 ValueError 不回吐。
2. 存量 hash_alg 容器/未知串、hash_chain 容器环骑行。现只认
   sha256 与有界十六进制环，垃圾读 None 未验不回落；坏行日志
   不再带行键、加载失败只留异常类型名。
3. filters 非 dict/容器键/非白名单键、统计篡改行崩。现白名单
   过滤垃圾读空、快照只留真 Alert、severity 名判定。
4. dispatch="false"/1 真值误投递。现旗标只认真 True。
验证：守卫先红 4 后绿 4；回归 alert 首批+规则幂等 11 passed
（--noconftest 高载标注）；ruff F,E9 净。存量坏行不回写不删。
未验：CI 终态、全量 conftest、常驻旧树、Windows、真投递。

## 续批 c（提醒规则模型层残留面）
范围：AlertManager 注册表/AlertRule.evaluate/evaluate_all/
Alert/AlertRule/AlertThreshold to_dict 篡改面；首批成本/推送/
预算、续批 b 告警库、rule-check 双引擎适配已判定未重做。
判定扩唯一权威 alert_value（operator_fact/metrics_or_empty）。
1. add_rule 垃圾/容器 id 崩且毒化注册表；remove/get/resolve
   unhashable 崩。现 validate 拒绝、id 判定、篡改行跳过。
2. enabled="false" bool() 假启用真触发；operator 容器骑行
   IPC 与告警文案；name 容器 secret 进 message。现 evaluate
   先 validate fail-closed、旗标只认真 True、算子判定事实。
3. evaluate_all metrics 非 dict/单条容器值整批崩、篡改 rule
   崩。现指标判定读空、坏规则跳过、坏指标读缺指标；
   dispatch/history 只认真 True。
4. to_dict 容器 secret 骑行、枚举串崩、threshold NaN 照出；
   validate 漏 evaluation_interval。现 to_dict 先 validate、
   阈值判定、interval 有界判定。
5. from_dict threshold=[]/"gt" 静默默认阈值。现垃圾拒绝，
   缺 threshold 仍默认（存量兼容）。
验证：守卫先红 5 后绿 5；回归 alert 三批+幂等+双引擎 20
passed、gateway 真告警+duration 25 passed（--noconftest
高载标注）；ruff F,E9 净。存量坏行不回写不删。
未验：CI 终态、全量 conftest、常驻旧树、Windows、真投递。
