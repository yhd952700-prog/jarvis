# SCHEDULER-CHECK 2026-12-27（排程核查）

范围：排程残留面——工作流调度器（`src/workflow/scheduler.py`
构造/tick/事件触发/订阅）、托管宿主（`src/tasks/scheduler_host.py`
根路径/停机超时/租约预检/握手预算）。cron 例程、workflow store、
LocalScheduler enqueue、worker 入口已覆盖面未重做，探针先实证。

新唯一权威 `src/common/scheduler_value.py`（原语委托
supervisor/workflow/worker 判定）。

## 真缺陷与修复

1. **假开**：`autostart="false"` 真值照起调度线程；
   定义 `enabled="false"` 的流程 tick/事件照触发。现 autostart
   只认真 True，enabled 只认真 True/1。
2. **间隔垃圾**：容器/字符串 interval 构造崩、Inf 拍间隔睡死。
   现有限正数封顶 3600、最小 1 秒、垃圾回默认 5 秒。
3. **坏行崩整轮**：due trigger 缺键 KeyError 饿死其余触发；
   容器 owner_account_id 原样进 start_run。现坏行只跳过本条，
   身份/键/类型全判定，垃圾 owner 读空。
4. **事件过滤 repr 冒充**：容器 filters 值 str() 化比较，
   payload 传 repr 字符串即匹配触发；payload 非 dict 崩。
   现过滤只认标量、config/payload 必须 dict、事件名判定。
   事件触发补 space_id（与 tick 同口径，原缺失）。
5. **订阅无界**：容器事件名 repr 订阅、subscribed 集合无界长。
   现事件名判定、封顶 1000；总线 payload 容器不骑行进 inputs。
6. **宿主根/超时垃圾**：容器 root 构造/claim 崩 TypeError；
   stop_timeout Inf 停机挂死、字符串照存。现根路径判定拒绝
   ValueError、超时有限封顶垃圾回默认；start(loop=垃圾)
   回 False+start_error 不崩。
7. **租约预检双跑口**：`held_by_self="false"` 真值读成自己持有
   直接放行（双宿主双跑）；status 非 dict 崩；owner 容器 repr
   进让位原因。现 held_by_self 只认真 True、status 必须 dict、
   owner/expires 判定不回吐。
8. **握手预算无上界**：env 总预算/次数无封顶可等到天荒地老。
   现总预算封顶 3600 秒、次数封顶 10。

## 验证

守卫 `tests/test_scheduler_check_20261227.py` 先红 7 后绿 7；
ruff F,E9 净。回归 workflow/cron/host/next-slice 在稀疏树
`--noconftest` 下多红，根因实证为双引擎 sidecar 不可用致
`bounded_duration(300)` fail-closed（LocalScheduler 构造即拒），
非本批面，终态以 CI 为准。

## 残留

存量坏行只跳过不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真账号/真流程触发。

## 续批 b（2026-12-27）

范围：排程残留面——LocalScheduler 存量 job 行读面/list 入参/
stats 呈现/redrive 复制、网关调度查询面 scope 与呈现、
预热排程（warmup_schedule）步表/关停/空闲窗形状。首批
workflow scheduler/host、cron/routine/office/intel 双引擎
判定面未重做，探针先实证。判定扩唯一权威
`src/common/scheduler_value.py`（job_fields/count/limit/
status/stats/name/payload，secret 清洗委托 log_value）。

真缺陷与修复：

1. **一坏行毒化整表**：payload/result 坏 JSON、attempts/id
   文本、短行让 list/get 全崩；payload secret 键原样上屏；
   reentrant="false" 读真、timeout inf/负照收、attempts
   负/天文照收、blob/容器字段骑行。现行判定：坏 id/短行
   跳过、坏 JSON 读空、secret 键丢弃、全字段有界判定。
2. **list 入参**：limit=-1 成 sqlite LIMIT -1 全表、垃圾
   limit/status 崩。现 limit 判定封顶 500、垃圾 status
   空结果；get/redrive id 只认真正 int（bool/容器拒）。
3. **stats 呈现**：status blob str() repr、count 文本崩、
   max_queue 容器骑行、shedding="false" 读 1。现全判定。
4. **redrive 复制**：容器 id 崩、错误文案回吐存量 status
   repr、存量数值字段 float()/int() 崩事务、payload 原样
   复制 secret。现 id/字段判定、payload 清洗重序列化、
   错误中性不回吐（网关 409/429 同口径）。
5. **网关 scope 假旗标绕过**：viewer is_root/standalone
   ="false" 真值读 root 全通 UNSCOPED；space_id 容器崩、
   天文长度照收；running="false" 读 True、db_path 容器
   repr（含 secret）上屏、timing/queue/shed/registered
   原样骑行、未知 status 文案回吐天文输入。现旗标只认
   真 True/1、space 判定 422、呈现全判定清洗。
6. **预热排程形状**：steps 裸串/None/dict 崩、坏步项崩、
   容器步名骑行、run_step/before_step 非 callable 崩、
   before_step 返回 "false" 真值照跑、stop_event/activity/
   thread 垃圾崩。现步表判定跳坏步封顶、门只认真 True、
   垃圾关停读 stopped/0 不崩。

验证：守卫 `tests/test_scheduler_check_b_20261227.py`
先红 5 后绿 5；回归 warmup+space-guard+首批守卫 26
passed、local_scheduler list/get/redrive/stats 子集 14
passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 与 premerge-gate 见 journal。

残留：存量坏行只跳过/清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号调度查询。

## 续批 c（schedule-check-b，2026-12-27）

范围：排程残留面——双引擎 office 排期判定契约
（`office_scheduling_judgement` envelope/build/unwrap/
transport/sidecar）、自然语言排程契约
（`natural_schedule` 同面 + 适配 outcome）、intel 周报
allow_network 显式门。scheduler a/b、cron/routine/
reminder/queue/interval 已判定面未重做，探针先实证。
判定扩唯一权威 `src/common/scheduler_value.py`
（judged_schedule_space/method/params、schedule_error_parts，
委托 `failure_value` 不另立副本，TS 判定不变）。

真缺陷与修复：

1. **信封 repr 骑行**：office/natural 容器 space `str()`
   repr（含 secret）进 IPC、天文长度照收。现只认有界
   单 token，垃圾读 `global_legacy`。
2. **build 崩/回吐/secret 骑行**：unhashable method 崩、
   未知 method 原样回吐、裸串 params 崩、secret 键
   params 原样进请求。现判定 fail-closed 中性报错，
   secret 键丢弃。
3. **unwrap 崩/repr 回吐**：非映射 response/error 崩，
   容器 error name/message repr 进抛错、拒绝 params
   secret 骑行。现全判定中性兜底，真拒绝仍 typed。
4. **transport/sidecar 原文回吐**：异常原文（含 secret）
   回吐、非 callable transport、非映射 outcome 崩、
   容器 space/method/params 骑行 sidecar。现只留类型名，
   malformed fail-closed，垃圾信封零触达 sidecar；
   natural 默认 supervisor 传输改走本地判定传输。
5. **intel 假网络许可**：`allow_network="false"`/容器/1
   真值读成允许联网。现只认真 True。
6. **natural outcome 无界**：cron/描述天文长度照收。
   现 cron 非空 ≤100、描述 ≤500，垃圾 503 fail-closed。

验证：守卫 `tests/test_schedule_check_b_20261227.py`
先红 5 后绿 5；回归 scheduler a/b+本批 17 passed、
dual office/natural/intel-weekly 13 passed
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真 sidecar 判定。

## 续批 c（schedule-check-c 2026-12-27）
范围：office 排期调用方入参、intel 周排程 register/seed/next/job_key、natural 解析 client 形状；scheduler a/b/c 双引擎、cron/calendar 已判定面未重做，探针先实证。
真缺陷：buffer/duration/step 串/NaN/Inf 裸崩、bool 读 1 分钟、天文缓冲照收、limit 串/bool/天文照收、裸串/dict events 静默读空、容器 id/title repr 骑行冲突结果、十万字标题照收；intel register 垃圾 scheduler 裸崩、registered 容器行照回、seed/next/job_key 垃圾 now 裸崩、enqueue 容器 job_id 照回；natural 垃圾 client 裸崩、文本无界。判定扩唯一权威 `src/common/scheduler_value.py`（minutes/slot_limit/events/event 标签/datetime/job_id/callable 形状），垃圾中性 OfficeError/ValueError/503 零回吐。
验证：守卫先红 4 后绿 4；回归 schedule b/c+office+intel+natural+scheduler a/b 52 passed（--noconftest 高载标注，终态 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号日历。

## 续批 d（schedule-check-d 2026-12-27）
范围：排期残留面——gateway status/health 排程呈现、external 跟进 due/reschedule、main 排程重试参数；scheduler a/b/c、cron/calendar/office/intel/natural 已判定面未重做，探针只临时目录先实证。判定扩唯一权威 `src/common/scheduler_value.py`（presentation_text/queue_dict/due_epoch_or_none/retry_seconds，stats secret 键丢弃）。
真缺陷：status running="false" 读 alive、registered/stats/queue 容器 secret 骑行、异常原文回吐、queue 串/负/天文计数；health wired/running="false" 读真、容器 start_error repr secret 骑行、reason 无界、timing 原样、boot is_alive 垃圾；external due bool=True 读 1970 立即到期、串/天文照收永不到期、存量 bool due 照过；重试 inf 预算/负 pause/handshake="false" 无限重试。现全判定 fail-closed 中性零回吐。
验证：守卫先红 5 后绿 6；窄回归 90 passed/5 skipped/15 errors（gateway_status fixture 须 conftest，--noconftest 高载标注，终态 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 e（scheduler-check-c 2026-12-27）
范围：调度残留面——`scheduler_value` exact/evil 形状（filter/stats/name/queue/count/limit/status/job 行 JSON）、workflow scheduler 篡改 store/runtime/thread/bus 面；a/b 与 schedule b/c/d 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/scheduler_value.py`（trigger_rows/judged_payload_dict/expired_run_ids，清洗委托 export 权威、严格 JSON 委托 atomic 权威）。
真缺陷：evil dict/list/int 钩子崩 filter/stats/name/queue、evil str `__str__` 冒充过滤值、secret 形过滤期望照匹配、job payload 重复键/NaN/无界 JSON 照收且 secret 形值骑行、篡改 store get_definition/mark/list 崩整轮 tick、secret config/payload/record 原样进 start_run、expire_overdue 容器 secret 回吐、5000 触发无界全跑、篡改 _thread/_stop/_subscribed 崩 start/stop/订阅、bus event property 钩子崩。现全 exact 判定、单条失败只跳过本条、config/payload/record 清洗副本、触发表封顶 1000、篡改属性重建/中性。
验证：守卫 `tests/test_scheduler_check_c_20261227.py` 先红 5 后绿 5；窄回归 scheduler a/b/c+schedule-b 19 passed/3 红为 stash 基线同红（稀疏树缺 sidecar，`--noconftest` 高载标注，终态 CI 为准）；ruff/premerge 见 journal。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真流程触发。

## 续批 f（schedule-check-e 2026-12-27）
范围：日程残留面——系统作业自续排 payload 形状（interval/slot/target_date/job_key/register/seed）、自然语言排程 outcome 形状；scheduler/schedule a-e、cron/calendar 已判定面未重做，探针只临时目录先实证。判定扩唯一权威 `src/common/scheduler_value.py`（judged_interval_seconds/judged_slot/judged_target_date/judged_cron_outcome）。
真缺陷：interval inf/nan/天文崩 Overflow、串照收、300.9 截断；slot 容器崩自续排链、job_key 容器/secret/bool/天文 repr 骑行进库；target_date 容器 repr 探针；audit/redteam job_key 垃圾 datetime 裸崩；register/seed 垃圾 scheduler 裸崩；natural outcome evil dict 钩子照跑、secret 形 cron/描述、换行 cron、bidi 描述骑行。现 exact 判定 fail-closed 中性，篡改 slot/target_date 读缺席按 now 派生链不断。
验证：守卫 `tests/test_schedule_check_e_20261227.py` 先红 5 后绿 6；窄回归 schedule b/c/d/e+scheduler a/b/c 36 passed/2 红为 stash 基线同红（`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 g（schedule-check-f 2026-12-27）
范围：排程残留面——唯一权威 `src/common/scheduler_value.py` 本体 exact/secret/无界形状；schedule a-e、scheduler a-c、cron/calendar/reminder 已判定面未重做，探针只临时目录先实证。secret 形委托 `session_value.secret_shaped_text`，无第二判定。
真缺陷：tick/stop/retry 垃圾 default（inf/secret/负/天文）原样回吐、count cap 串崩/负读负/bool 读 True、job_limit 垃圾 default -1/天文照回；minutes/due/retry 巨 int `float()` 裸崩、垃圾/inf maximum 崩或扩宽；presentation/event_title secret/bidi 骑行、垃圾 limit 崩/负截断，event_id secret/天文/负照收；target_date `banana`/假日期/bidi 照收，cron `banana`/隐形描述照收；filter 巨 int str 崩、inf 照匹配、secret 键照匹配，claimed rows 无界扫描，job last_error secret 骑行，stats 规范化重复后者覆盖，name_list 重复，error fallback secret 骑行。现全 exact 判定 fail-closed 中性：default/cap/bounds 判定、巨数 bit_length 先判、display secret 读空隐形剥离、真日期/cron 字段、过滤有界标量、扫描封顶、统计首行胜、名单去重。
验证：守卫 `tests/test_schedule_check_f_20261227.py` 先红 6 后绿 6；窄回归 schedule b-f+scheduler a-c 36 passed/8 红为 stash 基线同红（稀疏树缺 sidecar，`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 h（schedule-check-g 2026-12-27）
范围：排程残留影子/隐形/一致性形状；schedule a-f、scheduler a-c、cron/calendar/reminder 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/scheduler_value.py`。
真缺陷：NFD/NFC 与 NBSP 拼写是两个 job/stats/name/expired 身份，非字符/纯组合标记/纯 ZWJ 照进身份，空格拆分 secret 绕脱敏进 label/presentation/last_error/error fallback；status 影子拼写读空；cron `99 99 99 99 99`/`banana split foo bar baz` 照收；filter 影子键不匹配、bool 与 "True" 混同、拆分 secret 照匹配（"1" 匹配 1 为既有判定契约保留）；job 行 run_at/created/completed 假日期/未来照呈现、completed 早于 created、attempts 超 max_attempts、max 超生产者 1000；due 古代 epoch、datetime 0001/9999 年照收；claimed/trigger 重复 id/key 双执行/双触发；queue critical_reserve 超 max_queue。现 canonical NFC/Zs 身份、非字符/无可见基字/拆分 secret 拒绝、status 影子读真状态、cron 字段范围/名称/步长判定、filter canonical 键+bool exact、job 戳真日期/未来/先后对账+attempts 对账、due/datetime 年份界、claimed/trigger/expired 去重、reserve 钳制。
验证：守卫 `tests/test_schedule_check_g_20261227.py` 先红 7 后绿 7；窄回归 schedule b-g+scheduler a-c+cron-e+reminder-g 63 passed/1 红为 stash 基线同红（稀疏树缺 error_types，`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 i（scheduler-check-d 2026-12-27）
范围：调度残留影子/隐形/一致性形状；scheduler a-c、schedule a-h、cron/calendar/reminder 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/scheduler_value.py`。
真缺陷：CGJ/变体选择符（含 VS16）/补充变体选择符后缀照进 label 身份，name/stats/expired 同一视觉名双身份、filter 影子键不匹配、job status 影子呈现；cron outcome 描述空格/NBSP 拆分 secret 与非字符照骑、Unicode 数字/步长 cron 照收；存量戳 basic/空格格式原样呈现非规范、target_date 带时区按本地日期截断错日；trigger secret key/claimed secret id 行不去重双触发双执行；job_status secret 形状态照回、无界长状态串扫描；filter 0 与 -0.0、1 与 1.0 数值不一致不匹配；retry/minutes -0.0 非规范。现身份隐形拒绝（ZWNJ/ZWJ 合法名、emoji 显示面 VS 保留）、cron 拆分 secret/非字符拒绝+ASCII 数字、戳规范 isoformat、target 按 UTC 日期、垃圾 key/id 行跳过、status 有界+secret 拒绝、filter 数值相等、-0.0 归一。
验证：守卫 `tests/test_scheduler_check_d_20261227.py` 先红 6 后绿 6；窄回归 scheduler a-d+schedule b-g+cron-f 62 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 j（scheduler-check-e 2026-12-28）
范围：调度器生产者残留面——register/enqueue/converge 身份与 reentrant、payload、tick/run_at、claim 存量坏行；scheduler a-d2、schedule a-h、cron/calendar/reminder/timeout 已判定面未重做，探针只临时目录先实证全中。判定扩唯一权威 `src/common/scheduler_value.py`（judged_job_identity/reentrant_flag/judged_enqueue_payload/judged_tick_seconds/run_at_iso_or_none/judged_claimed_payload），本地 `_naive_utc` 副本删除。
真缺陷：register `reentrant="false"` 读 True（崩溃后重跑非幂等 handler）、影子/隐形/secret/天文名第二 handler；enqueue 全角 job_name/job_key/concurrency_key 第二身份（无人认领/双执行/串行组并行）、隐形 key 第二幂等键；payload secret 明文落盘、NaN 非法 JSON、2MB 无界、object repr 落盘；tick str/巨 int 裸崩、True 读 1、1e308 永不唤醒；run_at 9999/0001 年照收、secret 原文回吐错误；converge `reentrant="false"` 读 True、keep_if 返回 "false" 读合格保留旧链、存量行 payload/attempts 垃圾崩收敛；claim 存量坏 payload JSON 崩全部领任务、文本计数崩。现 canonical 身份一认领一幂等一串行组、exact bool reentrant/keep、严格有界 payload（secret 键值清洗）、tick/run_at 判定中性报错、坏 payload 行走未知 handler 死信不跑错副作用、计数清洗。
验证：守卫 `tests/test_scheduler_check_e_20261228.py` 先红 6 后绿 6；窄回归 scheduler a-e+schedule b-g 63 passed（`--noconftest` 高载标注，终态 CI 为准）；smoke 全量 conftest 子集高载 OOM 未完成如实；ruff F,E9 净；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：影子拼写今后折叠为同一身份，secret/隐形身份与非严格 JSON payload 今后拒绝，tick 上限 3600 秒，run_at 年份 1970-2100。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 k（scheduler-check-f 2026-12-28）
范围：调度器存量/终态残留面——影子存量状态、恢复坏行、result/error、redrive 存量、evil 生产者数值、payload 影子 space、converge 快照、claim 存量规范化、垃圾 id；scheduler a-e、schedule a-i、cron a-h、routine a-c 已判定面未重做，探针只临时目录先实证全中。判定扩唯一权威 `src/common/scheduler_value.py`（canonical_job_status/judged_result_text/judged_error_text/payload_space_ok/judged_job_dict，stats 影子状态合并）。
真缺陷：影子存量状态 `PENDING`/` pending ` 取消读不活动照跑、过滤列表/due 漏、stats 分裂、converge 看不见第二链、claim 旁影子串行组并行、垃圾 run_at 提前执行；恢复坏 payload/文本计数崩整轮回收、`reentrant="false"` 重跑不可重入 handler、回收数造假；handler result secret/NaN/object repr/无界落盘、循环 result 崩终态写卡 running、secret error 照骑存量/审计/hook/日志、垃圾 job dict/id 崩终态写；redrive 空/secret concurrency 崩 NOT NULL、巨 max_attempts 重试风暴、空名插入不可认领副本、垃圾 space 跨范围、timeout 0；enqueue evil int 子类绕 max_attempts 上限、payload `spaceId`/`SPACE_ID` 影子归属主张照过；converge keep_if 改 dict 伪造 keeper id 藏第二链。现 canonical 状态一判定、claim/recover 事务内有界规范化存量行（垃圾 run_at 死信不执行）、恢复判定行与真实回收数、result 严格有界清洗 JSON、error secret 扣留/脱敏、redrive 判定副本（空名/垃圾 space 拒绝）、exact 数值、影子 space 拒绝、keep_if 快照副本、垃圾 id 中性。
验证：守卫 `tests/test_scheduler_check_f_20261228.py` 先红 7 后绿 7；窄回归 scheduler e/f+schedule-i 19 passed、scheduler a-d+schedule b/g+cron-h+routine-c 46 passed/1 红（stats 通用首行胜契约，当轮修为只状态求和后复跑绿）（`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据；claim/recover 规范化只折影子拼写/垃圾 run_at 死信）。部署注意：影子状态今后读真状态，secret 形 result/error 不落盘，payload 影子 space 键拒绝，redrive 空名/垃圾 space 死信拒绝重投。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。

## 续批 l（scheduler-check-g 2026-12-28）
范围：调度残留新形状；scheduler a-f、schedule a-i、cron a-i、routine 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/scheduler_value.py`（命名实体委托 grant、解码委托 protocol，不另立副本）。
真缺陷：legacy 实体身份 `alice&ampbob`/`alice&copybob` 与逗号身份照作 job 身份第二账本，注入/实体 label 照进 stats/name/expired/trigger/claimed 垃圾前缀藏真行/真状态；payload 同义词 secret 键 jwt/database_url/one_time_code 与编码重复键 `&#97;`/`%62` 照骑落盘/网关，超 JS 安全整数照骑 payload/result；编码 space 键绕 payload 归属主张；影子实体状态 `pend&#105;ng` 读幻影；cron filler 描述照收；redrive 存量填充 space 被守卫规范化跨归属重投。现实体/注入/逗号/filler label 拒绝、编码 payload 键丢弃、同义词 secret 键丢弃、超安全整数丢弃/读空、编码 space 主张拒绝、实体状态读真状态、filler 描述拒绝、redrive 只认 exact space。
验证：守卫 `tests/test_scheduler_check_g_20261228.py` 先红 4 后绿 4；窄回归 scheduler e/f/g+schedule-i 24 passed、scheduler a-d+schedule b/g 35 passed（`--noconftest` 高载标注，终态 CI 为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：实体/注入/逗号 job 身份今后拒绝，编码 payload 键丢弃。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
