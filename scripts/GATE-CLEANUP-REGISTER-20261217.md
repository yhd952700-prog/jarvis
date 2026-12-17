# 门禁/验收脚本清理登记（2026-12-17，sup-gates）

基线 integration/jarvis-2.0@59bf4930。本文件登记本轮评估结论与未动项；
已修复项见分支提交。只动脚本与测试层，未删任何产品 API。

## 1. POST /v1/accounts(/register) 播种依赖评估（18 个脚本）

零账号播种 = `POST /v1/auth/local-session`（回环，自动预建本机主人根
账号，令牌与登录同形）。能换的前提：脚本只需要一个已鉴权根令牌，
不测账号语义本身、不依赖特定 principal 名/密码重登。

| 脚本 | 结论 | 原因 |
|---|---|---|
| scripts/load_soak_probe.py | **已换** | 只需根令牌；负载里的 login 换 local-session（同写审计）。实测 40/40 ok、ready 200 |
| acceptance/account_matrix_acceptance.py | 保留 | 账号树八项本身即验收对象 |
| acceptance/account_tree_e2e.py | 保留 | 账号树本身即验收对象 |
| acceptance/account_tree_edges_e2e.py | 保留 | 账号树边界本身即验收对象 |
| acceptance/multiuser_concurrency_e2e.py | 保留 | 并发注册只许一个根即验收对象 |
| acceptance/production_loopback_write_e2e.py | 保留 | 「能注册、能登录」即验收对象（含负向对照） |
| acceptance/production_lan_write_e2e.py | 保留 | 同上（LAN 写门禁） |
| acceptance/audit_traceability_e2e.py | 保留 | 建子账号+激活+权限变更令牌失效是链路一部分 |
| acceptance/readable_export_e2e.py | 保留 | 按账号导出/恢复语义 |
| acceptance/backup_migration_e2e.py | 保留 | 备份迁移后账号恢复登录 |
| acceptance/backup_scale_bench.py | 保留（可换未换） | 只需根令牌，但未实跑验证，不盲换 |
| acceptance/audit_chain_key_e2e.py | 保留（可换未换） | 重启后 login_only 可换 local-session，未实跑不盲换 |
| acceptance/egress_default_off_e2e.py | 保留（可换未换） | 登录步骤是「首屏→登录→发消息」用户链路的一部分，换了改变验收语义 |
| acceptance/local_attack_surface_e2e.py | 保留 | 备份/导出不含密钥等按账号面 |
| acceptance/session_scale_baseline.py | 保留 | 灌数据键口径绑定 principal=root1，换播种须同步改灌数 principal |
| acceptance/usage_ledger_reconciliation.py | 保留 | 按账号用量对账 |
| scripts/stress_goals_concurrency.py | 保留 | 多账号绕按账号限流 + 401 密码重登，零账号只有单根 |
| scripts/ops/backup_restore_drill.py | 保留 | 恢复后以 boss 密码登录验证恢复完整性 |

原则：可换未换的 3 个，换之前必须实跑该脚本证明仍有效，不凭推理盲换。

## 2. webhook 验签未挂载适配器（11 个）

airtable/asana/brevo/dropbox/figma/hubspot/linear/pagerduty/shopify/
stripe/trello：正例/错签正确，None/bytes/非 ASCII 签名抛
TypeError/AttributeError（已挂载 Slack 已硬化为返回 False）。
登记于 tests/test_webhook_verify_hardening_register.py（strict xfail）；
挂载任一适配器前必须先按 Slack 模式硬化（isinstance 守卫 + 按字节
compare_digest），修好后删 xfail。产品代码本轮未动。

## 3. 旧 console 引用：产品层 ratchet 未动项（9 文件 13 处）

verify_no_os_console.py 已能查字面/分段/反斜杠三种拼写；脚本与测试层
的 6 处已改指 console-src/ 或 console/。以下产品/打包层残留超出本轮
范围，登记在该脚本 REGISTERED_SEGMENT_REFS 精确计数 ratchet 中
（新文件/超数/条目过期均 FAIL），产品线改指后删条目：

- src/desktop/__init__.py CONSOLE_DIST、about.py、repair.py×3、
  service.py×2：指向不存在的 dist（构建时间/修复探测静默失效）。
- src/selfupgrade/gates.py：frontend.is_dir()=False，前端 vitest/build
  门禁被静默跳过；manifest.py 生成的版本断言、staging.py node_modules
  路径同理；tests/selfupgrade/test_selfupgrade.py 断言与之耦合。
- packaging/build_windows_installer.ps1：Join-Path 已删目录。

## 4. 过期断言 / 死脚本清单

已修过期断言：
- load_soak_probe「无 -shm/-wal sidecar」：avatar_state/model_hub 已
  文档化使用 WAL，改 KNOWN_WAL_STORES 登记制，未登记 sidecar 仍 FAIL
  （注入 rogue.db-wal 实测 FAIL）。
- butler_gateway linkify 断言指向已删旧页标记，改指 console-src
  Workbench linkify。
- account_matrix dist 文案扫描 dist 缺失时空过，改扫描 JS 数为 0 即
  失败。

死/疑似死（只登记，未删——删除需产品线确认无手工用途）：
- scripts/bench_baseline_STALE.json：无任何引用（现行基线
  bench_baseline.json）。
- scripts/_probe_*.py ×8：一次性探针，无 CI/Makefile/docs 引用。
- scripts/acceptance/ 33 个中 20 个无 CI/Makefile/docs 引用
  （a11y、account_tree_edges、audit_chain_key、audit_traceability、
  backup_cross_version、backup_migration、backup_scale、
  connect_apps_catalog_audit、console_dpr2、dpi_scaling、
  egress_default_off、install_no_d_drive、installed_copy_drift、
  log_leak_scan、multiuser_concurrency、production_loopback_write、
  run_dpi_acceptance、startup_reach_login、tray_survives_taskbar_restart、
  usage_ledger_reconciliation）：多为 Windows 手工验收（D:\ 默认路径、
  cmd.exe/taskkill），属手工门禁而非死脚本；建议逐个标注手工运行方式
  或接入 multiuser-acceptance 类 workflow。
- scripts/verify_*.py 80 个全部在 CI 中（实测 80/80），无死门禁。
- scripts/ 全部 .py compileall 通过（2026-12-17 实测）。
