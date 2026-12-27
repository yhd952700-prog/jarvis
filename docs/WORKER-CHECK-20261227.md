# WORKER-CHECK 2026-12-27

范围：工人残留面 `src/workers/runner.py` + `scheduler.py` + `_support.py`（process_supervisor 已 supervisor-check 覆盖，不重做）。探针先实证，新唯一权威 `src/common/worker_value.py`（时长委托 supervisor_value）。

## 真缺陷与修复
1. 假启用：`enabled="false"`/`with_local_scheduler="false"` 真值照启动本地排程器（探针实证真去抢锁启动）。现只有真 True。
2. 轮询垃圾：`--poll-interval nan/inf/1e400` 过 `<=0` 检查照收（NaN 立即超时忙转、Inf 永不复查崩溃的排程器）；宿主 poll 容器裸 TypeError、负数忙转。现有限正数封顶 3600，CLI parser 人话报错，宿主/_run 入口 ValueError。
3. 审计伪造/骑行：details 的 `action` 覆盖真 action 进审计；容器 action/outcome/correlation 原样骑行；非 dict details 裸 TypeError。现判定归一、details action 剥掉调用方胜出、垃圾 ValueError 不落账。
4. 空白审计库：`AUDIT_DB_PATH="  "` 照过 fail-closed 门。现空白拒绝。
5. 启动扫描崩/骑行：存量 execution_id 容器在 join 处崩整个 worker 启动（只读扫描本不该阻断）；checkpoints 无界、verify/checkpoint 错误原文（含密钥）进审计。现 id 判定跳垃圾、报告封顶 20、错误只报类型、checkpoint 非 dict 判定。
6. 信号宿主垃圾 loop 照收待信号时崩。现入口判定 ValueError。

## 验证
- 守卫 `tests/test_worker_check_guards.py` 先红 6 后绿 6。
- 回归 workers supervisor/death_report/supervisor 守卫（--noconftest 高载标注，终态以 CI 为准）。

如实未验：CI 终态、全量 conftest、常驻旧树、真账号、Windows 真机。存量坏行只跳过不回写（删数据待 Hughes 批）。

## 续批 b（2026-12-27）
范围：details 值/checkpoint 渲染/error 原文/rc/扫描计数/AUDIT_DB_PATH 形状残留，探针先实证，判定扩唯一权威 `worker_value.py`。
1. details 值无界骑行：容器 secret、10 万字文本、NaN/Inf、万项列表原样进审计。现深清洗有界（键64/项64/深4/文本512），敏感键脱敏，垃圾读 None。
2. checkpoint to_dict 原样进审计（secret+无界）。现 clean_checkpoint 同口径清洗。
3. AUDIT_DB_PATH 控制字符/天文长度照过。现单行有界判定拒绝。
4. host rc 垃圾（dict 含 secret）照返照审计、冒充结果。现 clean_rc 只认真 int [0,255]，垃圾读 1 失败。
5. 扫描计数垃圾骑行、宿主 stop error 原文进审计/日志、stats/dead_letters/db_path 未判定。现 clean_found/error_label/clean_detail_value。
验证：守卫 `tests/test_worker_check_b_guards.py` 先红 5 后绿 5；首批守卫同跑绿（--noconftest 高载标注）；entrypoints 1 红为 sparse 树缺 config/supervisor.conf 既有环境。ruff F,E9 净。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。存量坏行不回写（删数据待 Hughes 批）。

## 续批 c（2026-12-27）
范围：verify 结果/扫描坏行/敏感键变体/main argv/宿主清理残留，探针先实证，判定扩唯一权威 `worker_value.py`。
1. 假验证：verify 返回 False/None/垃圾照报 verified=True。现 clean_verified 只认真 True 或 checkpoint 本体（真契约），余读未验证。
2. 扫描坏行/假空表：属性爆炸存量行拖垮整表 -1、生成器读空表假成功、重复 id 重复计数。现 clean_scan_ids 可迭代有界逐行清洗去重，坏行跳过，垃圾容器读失败不读空。
3. 敏感键变体骑行：bearer/cookie/session/auth/x-api-key 原样进审计，detail 文本控制字符、天文 float 照收。现按段判定脱敏，控制字符剥除，float 有界。
4. main argv 垃圾裸崩：42/[42]/裸串 TypeError。现 clean_argv 判定，parser 人话报错 exit 2。
5. 宿主清理泄漏/掩盖：build 抛错 guard 不释放、lease 忙 close 抛错 guard 泄漏、finally stats/stop/close 抛错掩盖原错误且 guard 永不释放、错误原文含密钥上抛。现 setup+清理全步安全收敛只报类型，guard 必释放，原错误定 rc。
验证：守卫 `tests/test_worker_check_c_guards.py` 先红 6 后绿 6；a+b+c 共 17 passed（--noconftest 高载标注）；entrypoints 2 红 stash 前后同红为 sparse 缺 sidecar 既有环境。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。存量坏行只跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
