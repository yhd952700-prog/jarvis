# TASK-CHECK 2026-12-27

范围：`src/gateway/tasks_api.py` 残留形状。台账核心/列表校验、
squad task、task_priority 已判定面未重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/task_value.py`）

文本判定委托 `open_value.judged_text`、HTTP 状态/错误码委托
`registry_value`、principal 集合委托
`catalog_value.principals_or_empty`，不双权威。

1. 生命周期事件骑行：容器 task_id/status/title 以 repr（含
   secret）进事件。现 id/状态/标题/事件全判定，垃圾 id 不发。
2. goal 异常翻译崩/骑行：容器 status_code 崩 `int()`、99999
   照过、容器 code/detail 骑行。现只认真 int 100..599 与单
   token code，垃圾读中性 500，不回吐。
3. retry claim 结算崩：非 dict task 崩、容器 run/space/outcome/
   error 照送。现全判定，垃圾 run 不结算、不崩。
4. 可见 owner 扩宽/崩：裸串 subtree 逐字拆单字母（可见范围
   扩宽）、容器 principal unhashable 崩。现裸串一个 principal，
   垃圾不授权。
5. 404 回吐：容器 task_id 以 repr（含 secret）进 404 消息；
   台账垃圾行照当任务。现 id 判定后才查、消息只带判定 id，
   非 dict 行读不存在。
6. 请求字段无界：BatchTasks assignee_id/name、rollback
   migration_id、子任务 status 10 万字照收。现与同面字段同
   上限（128/256/64）。

验证：守卫先红 6 后绿 6（`tests/test_task_check_guards.py`，
`--noconftest` 高载标注，终态以 CI 为准）。

## 任务表六件破坏性改动：清单与证据状态（未执行）

Hughes 2026-12-27 已批准六件（「5批了」）。本线**不执行**：
执行前须逐件清单 + 观察证据 + 整库备份（0600、恢复演练）+
residual_report 执行前后 diff，失败不删源、不半删。证据包
唯一权威 `docs/TASK-UNIFY-DESTRUCTIVE-APPROVAL-PACK-20261225.md`
（基线 2745c883b，执行轮须按当时 integration 头复核 file:line
与存量计数，旧基线数字不直接当执行依据）：

1. 删 space_records 任务墙写路径 + 存量记录（待批①）
2. goals_json 降执行句柄 + 冲突规则反转（待批②）
3. 删 legacy 只读面 + spaces.db 本体 + store.py 写本体（待批③）
4. 草稿确认直建台账 + task_drafts 加 task_id 列（待批④）
5. local_jobs 加 task_id 列 schema 迁移（待批⑤；生产入队
   payload 无 task_id 写入方、residual_report 无生产调用方，
   观察证据缺定期执行者，执行轮先补接线或如实标注）
6. 旧文件本体清除 / 备份名单改认（待批⑥）

建议执行顺序以证据包「建议批准顺序」节为准，执行轮逐件
备份→观察→删本体分步，不六件一锅。存量坏行只清洗不回写
（删数据 Hughes 已批，仍走备份+清单）。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
生产存量库实盘计数。

## 续批 b：双引擎任务契约残留面

范围：`task_dimensions` + `task_priority_judgement` 契约
（envelope/build/unwrap/transport/sidecar）+ verdict 解码 +
judge_* 提取；tasks_api（首批）、草稿、台账核心未重做，
探针先实证。判定扩唯一权威 `src/common/task_value.py`
（委托 `failure_value`，不另立副本）。

1. envelope 容器 space repr（含 secret）进 IPC、天文长度照收。
   现只认有界单 token，垃圾读 global_legacy。
2. build 容器 method unhashable 崩、裸串 params 崩、secret 键
   params 原样进请求。现判定 fail-closed 不回吐，secret 键丢弃。
3. unwrap 非映射 response/error 崩，容器 error name/message
   repr 进抛错；priority 拒绝 params secret 原样骑行。现全判定。
4. 非 callable transport、transport/sidecar 异常原文回吐、
   非映射 sidecar outcome 崩、容器 space/method 骑行。现只留
   类型名，malformed fail-closed。
5. verdict 解码：容器/垃圾数字 float() 崩、篡改计数照收、
   缺键 KeyError、容器 error unhashable 崩。现计数/数字判定
   （TS roundDecimal 数字串编码保留、垃圾串读 None）。
6. judge_* 提取：非 dict 任务行崩整表、容器 status/space/
   assignee repr 当分组键回前端。现坏行读空、键判定读
   unknown/no_space/unassigned。

验证：守卫先红 5 后绿 5（`tests/test_task_check_b_guards.py`）；
回归 task-check 首批+双引擎 dimensions/priority 共 18 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删；任务表六件破坏性改动未执行）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 sidecar 判定。

## 续批 c：task_value 本体残留 exact/secret/无界

范围：唯一权威 `src/common/task_value.py` 本体 + dimensions
distribution/groups index 面；首批/b 已判定面未重做，探针只
临时目录先实证全中。文本判定改委托
`catalog_value.label_or_none`（exact/NFC/secret/隐形/cap），
删 open_value 弱判定委托，不双权威。

1. evil str 子类 strip() 把垃圾造 "admin"，secret/bidi 文本
   骑行 title/error/id，CGJ 拆影子 id、NFD/NFC 分裂。现全拒/
   NFC 折叠；垃圾 cap 崩、天文 cap 扩宽现判定拒绝。
2. evil Mapping get() 造 "admin" 行，判定 mapping 别名调用方
   dict 可判定后回填。现只认 exact dict 有界拷贝、exact str 键。
3. evil int/float 钩子、巨 int 崩 count/number，阿拉伯数字/
   下划线数字串静默解析。现 exact 数值、bit_length 守卫、
   ASCII 数字串。
4. secret/容器 fallback 骑行 grouping key 与契约 error parts；
   owners extra evil 子类照授权。现 fallback 同判定、extra
   只认 exact str。
5. goal 异常 property 钩子崩且 secret 进错误，secret code/
   detail 骑行。现只读存储字段/普通类属性不跑描述符，code/
   message 同判定。
6. distribution/groups 垃圾 index 钳 0 编造首行、重复 index
   覆盖计数、行无界扫描。现 exact index/count、首行胜、
   封 10000 行。

验证：守卫先红 6 后绿 6（`tests/test_task_check_c_guards.py`）；
窄回归首批+b+c+dimensions 18 passed / 2 红为稀疏树缺
sidecar 入口（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。存量坏行只清洗不回写不删；任务表六件破坏性
改动未执行。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 sidecar/账号。

## 续批 d (2026-12-27)
残留影子/组合标记拆分 secret/verdict 一致性形状；a/b/c 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/task_value.py`。
1. 组合标记拆分 secret 绕 exact 脱敏进 text/id/goal message，现去标记 compact 同判，合法重音正文保留。
2. task_mapping 影子键（NFD/NBSP/secret/invisible）双呈现、嵌套行别名判定后回填，现 canonical 判定键首行胜 + plain 有界拷贝。
3. 天文 count 钳成编造十亿、分布巨 count 同钳，现 exact 有界拒绝/跳行；-0.0 归一、填充数字串拒绝。
4. completion verdict 编造（completed>total、rate 9.5/-1）照呈现，现 terminal=三部分、terminal+open≤total、rate 与计数对账（生产者 4 位舍入容差），不一致整份归零/rate 读空。
5. cycle 负小时/p50>p90/零样本带小时编造，现读空。
6. status evil eq/hash 钩子崩提取且 secret 进错误，现 exact str 才判定，judge_dimensions 复用同一判定，unhashable 类型名判定。
守卫 `tests/test_task_check_d_guards.py` 先红 6 后绿 6；窄回归 a/b/c/d+dimensions 24 passed / 2 红稀疏树缺 sidecar（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除（c 守卫 count 断言同步 fail-closed 只加强）。
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）；任务表六件破坏性未执行。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar/账号。
