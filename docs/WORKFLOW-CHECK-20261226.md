# WORKFLOW-CHECK 2026-12-26 工作流核查

范围：workflow store 本体面——定义（create/update/get/list/
启停）、运行（create/get/list/节点/变量认领/durable/收尾）、
触发器（sync/due/event/list/mark）与概览 summary。
定义图判定（节点/连线/条件/触发器规范化）仍归 TS 核心
`sidecar/src/workflow-definition.ts`，未重做；步骤面归
step-check、审批面归审批核查，未重做。

唯一权威：`src/common/workflow_value.py`（原语判定委托
`src/common/step_value.py`，不建第二份）。

## 真缺陷与修复（探针实证）

1. 定义写面无判定：非 dict 定义 TypeError、list name/owner
   sqlite 绑参崩、`enabled="false"` 落盘读回启用。现定义
   必须有界严格 JSON dict，name/description/owner/creator
   有界判定，enabled 只认真 bool/0/1，非法 422。
2. 触发器垃圾崩在定义落盘之后：interval `every_seconds=
   "abc"`/巨值、daily `99:99` 让 create 先插入定义再在
   sync_triggers 崩，留半成品定义；未知触发器类型落死行。
   现触发器先判定（类型词表、interval 1..7 天真整数、
   daily HH:MM、event 名/filters 有界，与 TS 核心界一致）
   再落任何行，sync 先判定再删旧行，拒绝零写入。
3. owners 裸字符串逐字拆：`owners="alice"` 查不到 alice
   的定义/运行/概览，owner `"a"` 反而可见；list owner
   绑参崩；visible_space_ids 裸字符串同病。现裸字符串是
   一个 owner/Space，坏形状读空 fail-closed。
4. 运行写面无判定：list inputs 崩、list trigger_payload/
   owner/space 落盘或绑参崩、未知 trigger_type、字符串
   def_version int() 崩、durable_state 任意词。现逐字段
   判定拒绝，space 不再 str() 化成 repr 身份。
5. 变量面：update_run_variables list 原样落盘、claim
   list key 崩 unhashable、list claim value 落盘、release
   list token 形状未判。现 variables/claim 必须 dict、
   key 有界标签、release 坏形状读 False。
6. 收尾面：finish outcome/error list 绑参崩、finish 到
   pending 可复活、不存在的 run 静默回 `{}`。现只收
   终态、文本有界判定、不存在 404。
7. 存量坏行：`enabled='false'` 让 get/list 定义 int()
   崩、非 dict definition/inputs/variables/config JSON
   原样读出崩消费方 `.get`、垃圾 version/segment/时刻
   原样骑行、summary 把未知 status 塞进计数。现读面
   清洗不回写，summary 只计已知状态。
8. 触发器读/标记面：due now 垃圾 float() 崩、list kind
   绑参崩、存量非 dict config 崩 event/mark、
   `retire="false"` 读成退役。现坏形状读空/拒绝，
   mark 按权威重算 next_due，list 上限 10000。

## 验证

守卫 `tests/test_workflow_check_20261226.py` 先红 3 后绿 3
（`--noconftest` 主机高载如实标注，终态以 CI 为准）。

## 残留

- 存量坏行不回写清洗（删数据待 Hughes 批）；未知存量
  run status 如实读出字符串，summary 不计数。
- run 状态机迁移（终态后 mark_running 等）属引擎语义，
  本批只判形状未改迁移口径。
- variables 值仍 `_dumps` 宽容序列化（引擎输出形状），
  只判容器/键/大小。

## 续批 b（2026-12-27）引擎执行残留面

范围：`WorkflowRuntime` 构造/start_run/审批决定/取消/过期/
恢复入口、节点 config 与 bridge 回包、definition 图查询与
条件求值。store 本体（首批）、step、scheduler 已覆盖面未重做，
探针先实证。判定扩唯一权威 `src/common/workflow_value.py`
（max_steps/now/timeout/segment），engine/definition 委托。

真缺陷与修复：

1. **停用流程直跑**：`start_run(enabled="false")`/容器真值照跑
   （scheduler 只修了 tick 面）；记录非 dict AttributeError、
   缺 def_id KeyError、version 字符串 ValueError 裸崩、
   `background="false"` 真值后台跑、space 容器 str() 成 repr
   身份落盘。现记录/enabled/def_id/version/background/space
   全判定，垃圾 StoreError 中性拒绝、零建 run。
2. **构造垃圾照存**：max_steps NaN 让死循环守卫永不触发、
   字符串在 walk 崩、天文值守卫失效；store/bridge/sleep/
   durable_db_dir 垃圾照存待深处崩。现入口判定拒绝。
3. **决定/取消身份崩骑行**：approval_id 容器 sqlite
   ProgrammingError 裸崩，decided_by/comment/cancelled_by/
   reason 容器 repr 进审计与错误；expire now 字符串崩、
   NaN 静默永不过期；recovery/resume 容器 id/space repr
   进错误。现全判定中性拒绝，审批保持 pending、运行不取消。
4. **节点 config 垃圾执行**：config 非 dict 崩、instruction
   容器 repr 当指令真执行、timeout 字符串崩/天文/负数照传
   bridge、approvers 容器条目、bridge 非 dict 回包 `**` 崩。
   现 config/文本判定（垃圾指令读空不执行）、timeout 垃圾回
   默认 600 且钳 [1,86400]、approvers 只认标签、回包非 dict
   节点失败不回吐。
5. **图查询/条件崩**：definition/nodes/edges 垃圾
   AttributeError 崩运行线程，contains 不可哈希 TypeError。
   现读空/不成立 fail-closed。

验证：守卫 `tests/test_workflow_check_b_20261227.py` 先红 6
后绿 6；+首批守卫 9 passed；引擎回归 9 passed + 2 红为
`--noconftest` 缺 AUDIT_DB_PATH 既有环境，带临时 env 复跑
2 passed（高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；bridge 回包
dict 内字段形状归执行层各面。未验：CI 终态、全量 conftest、
常驻旧树、真 durable/真账号。

## 续批 c（2026-12-27）网关呈现 / Activepieces / durable 残留面

范围：`gateway/workflow` summary/http 翻译/claim_space/owners、
Activepieces piece-http 适配入口与回包、durable segment/id。
store 本体（首批）、引擎执行（续批 b）、step/scheduler 未重做，
探针先实证。判定扩唯一权威 `src/common/workflow_value.py`
（graph_out/space/http_error_parts/segment_strict）；HTTP 头/
方法/URL/params/timeout 委托 `http_value` 既有唯一权威。

真缺陷与修复：

1. **网关 summary 崩/骑行**：definition 非 dict、nodes 非 dict 行、
   version/schema_version 容器让 list/get 定义与运行 500；
   inputs/trigger_payload 非 dict、容器 name/space repr 上屏。
   现 graph 清洗（节点/连线/触发器 dict 行封顶 200/400/200
   镜像 TS 核心、type 判定、space 判定），文本/字典字段判定。
2. **错误翻译崩/回吐**：`status_code="banana"` 在错误路径
   `int()` 再崩、99999 照出、异常原文（含 secret）回吐客户端。
   现判定 status 400–599/code 标签，余中性 500；CodedError
   既有判定面不变。claim_space 容器 space_id str() 成 repr
   身份、天文长度照收，现判定拒绝同形 404；owners 子树裸串
   逐字拆、容器条目 str() 化，现委托 owners_or_none。
3. **Activepieces 入口无判定**：headers 非 dict 崩、容器键/值
   str() 成 repr 头、百万字头照发、url 容器崩、runtime 容器
   bin 崩、method/agent/account 容器 str() 化、timeout 垃圾
   深处崩、query_params 非 dict 照进审批参数、decision 非 dict
   /allowed 假值、result status 垃圾 int() 崩、子进程错误原文
   回吐。现入口全判定（策略判定前移至账号查询之前，垃圾零
   触达授权面），头数/值长封顶，allowed 只认真 True，status
   判定 0–599，错误中性。
4. **durable segment/id**：segment 字符串/bool/float/天文值
   int() 崩或截断成假分段，id 校验错误回吐容器 repr（含
   secret），parse 天文 segment 照收。现 segment 严格有界
   真整数，id 只认真文本且错误不回吐，parse 封顶。

验证：守卫 `tests/test_workflow_check_c_20261227.py` 先红 5
后绿 5；+首批/续批 b 守卫 14 passed；workflow api+engine+
engine_durable 回归 24 passed 8 skipped（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）；piece 真子进程/真账号、CI 终态、全量
conftest、常驻旧树、Windows 真机未验。

## 续批 d（2026-12-27）definition 适配 / 条件 / lazy store 残留面

范围：`normalise_definition` 身份/client/回包形状、条件
truthy/eq、start id、lazy store 注入。首批/b/c 已判定面未重做，
探针先实证。判定扩唯一权威 `src/common/workflow_value.py`
（core_definition/condition_truthy/condition_eq/store_like）。

真缺陷与修复：

1. **身份垃圾照发核心**：owner/created_by 容器（含 secret）原样
   进 params。现标签判定，垃圾拒绝零调用。
2. **client/回包假规范化**：client 非 callable AttributeError 裸崩；
   回包 definition 节点字符串、enabled="false"、容器 name 照收
   当规范化定义落店。现 client 判定 503、回包形状判定（节点/
   连线/触发器 dict 行封顶镜像 TS、enabled 真 bool、身份标签），
   垃圾 503 中性。
3. **条件假值选分支**：actual="false" truthy 读真选分支；
   eq 1==True。现 false 拼写读假、bool 与 int 不等。
4. **start id 无界、lazy 垃圾 store**：十万字 start id 照回；
   注入字符串/int store 照 handed 审批调用方崩。现 id 判定、
   store 须 create/get_approval 可调用否则读 None fail-closed。

验证：守卫 `tests/test_workflow_check_d_20261227.py` 先红 5
后绿 5；+首批/b/c 共 19 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）；CI 终态、全量 conftest、常驻旧树、真账号、
Windows 真机未验。

## 续批 e（2026-12-27）exact 形状 / 桥接回包 / 运行上下文残留面

范围：`workflow_value` exact 判定、Gateway 桥接 goal 回包、
retry、审计回执、员工归属、`_RunContext`/`_next_node_id`。
首批/b/c/d、export 已判定面未重做，探针只临时目录实证。
判定扩唯一权威 `src/common/workflow_value.py`
（retry/goal/receipt/attribution），secret 形委托 redaction、
图行清洗委托 export_value。

真缺陷与修复：

1. **evil 子类钩子照跑**：evil int `__eq__` 让 bool 判定读真、
   evil str `strip()` 返回 secret 作标签、evil list 迭代造
   5000 owners、evil dict/graph 行骑行。现全 exact 类型，
   owners 封顶 1000、secret 形身份拒绝，图行 export 清洗。
2. **payload 假严格 JSON**：NaN/Infinity 照收、代理字符、
   深嵌套递归。现 exact 深走（深度/节点封顶、有限数、
   代理拒绝）+ `allow_nan=False`。
3. **条件/属性钩子**：evil container truthy、evil `__eq__`
   冒充 approved、status_code/create_approval property 崩
   回吐 secret。现 exact 条件、安全属性读 fail-closed。
4. **桥接回包垃圾**：非 dict goal 崩、容器 id/state str()
   成 secret 身份、容器 error/summary 进 NodeFailure/结果、
   artifacts secret dict 骑行、retry 字符串/evil dict 照认。
   现 goal/outcome/retry 判定，中性失败、secret 剥离。
5. **回执/归属/上下文崩骑行**：evil dict/property 回执、
   secret/超长 bot/task 归属、节点缺 id/重复/垃圾行崩
   `_RunContext`、边缺 to/容器 to 崩或 repr 身份。现判定
   回执/归属，上下文只认首个有效节点，下一节点只认 id。

验证：守卫 `tests/test_workflow_check_e_20261227.py` 先红 5
后绿 5；窄回归首批/b/c/d/e+engine+api 42 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）；CI 终态、全量 conftest、常驻旧树、真账号/
真执行层、Windows 真机未验。

## 续批 f（2026-12-27）canonical 身份 / 界 / 别名 / 一致性残留面

范围：`workflow_value` 身份与正文、数值界、payload、触发器、
存量读面、图呈现、TS 核心回包、条件、retry、goal 回包、
回执/归属。首批/b/c/d/e 已判定面未重做，探针只临时目录
实证。判定仍归唯一权威 `src/common/workflow_value.py`；
标签原语委托 catalog 唯一权威，条件成员判定同归 workflow
权威，definition 只适配。

真缺陷与修复：

1. **影子身份分裂**：NFD/NFC 与 NBSP/表意空格拼写的 id/
   name/owner/Space/approver 是两个身份，CGJ/变体选择符/
   Zl/Zp/非字符/纯组合标记照进身份，空格/NBSP 拆分 secret
   绕 exact 脱敏。现 canonical NFC+Zs 折叠、隐形/无实质/
   拆分 secret 拒绝；ZWNJ/ZWJ 合法人名保留。description/
   comment/reason/error 正文同判 secret/隐形，emoji 变体
   选择符与家庭 ZWJ 保留。
2. **数值界崩/垃圾参数**：`workflow_now_or_none(10**400)`
   与条件巨 int 在 `math.isfinite` 裸崩，9999 年戳钉死行
   永鲜，timeout 垃圾 default 原样回吐、垃圾 low 崩、
   天文 default 照出，retry float/inf 截断或钳成最大。
   现时刻封 2100、存量戳未来读空（next_due 保留 7 天窗）、
   timeout default/low 同判定钳制、retry 只认真整数。
3. **payload 别名/影子键/无界扫描**：判定返回调用方 dict，
   判定后回填即改已接受 payload；NFD/NFC 与 NBSP 键双存，
   隐形键/值骑行，巨 list 先整表物化才查节点界。现判定
   拷贝（canonical 键/字符串、影子重复拒绝、-0.0 归一），
   节点/字符预算先判。
4. **触发器 now/filters**：now NaN 照算 next_due、字符串
   now 在 daily 崩，filters 影子重复键双存、secret 键照收，
   触发器 dict 别名回填。现 now 判定、filters canonical
   去重、行判定拷贝、daily 时刻规范形。
5. **存量读面影子/未来/不一致**：status `completed`+零宽
   读非终态、trigger/durable 影子词照骑、未来 created
   照呈现、finished 早于 created 照呈现、error/current
   node secret 照出、嵌套 definition/inputs 别名。现影子
   词读真状态、词表外 trigger/durable 读空、未来/先后
   不一致读空、嵌套判定拷贝；未知 status 仍如实保留。
6. **图/核心回包一致性**：重复节点、缺失端点边、未知
   节点类型、未知触发器、垃圾 Space 照当 TS 规范化定义
   落店，图呈现重复节点/坏边计数，核心回包别名。现核心
   回包判定拷贝并对账节点唯一/类型词表/边端点/触发器/
   Space，图呈现 canonical 去重、坏边不呈现。
7. **条件/goal 影子**：`false`+零宽/CGJ/变体选择符/全角
   读真选分支，eq/in/contains 影子拼写不匹配、evil 容器
   `__contains__` 造真，goal `completed`+零宽读 running、
   未知 state 照骑、summary/artifacts 拆分 secret 照出。
   现条件 canonical 判定，goal 状态词表判定、拆分 secret
   剥离。

验证：守卫 `tests/test_workflow_check_f_20261227.py` 先红
6 后绿 6；窄回归 workflow 首批/b/c/d/e/f+engine+api+
token 51 passed，authority 补稀疏文件后 4 passed，
scheduler/schedule/catalog 相关 17 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）；CI 终态、全量 conftest、常驻旧树、真账号/
真执行层、Windows 真机未验。

## 续批 g（2026-12-28）实体/注入身份、填充/编码 secret、垃圾前缀残留面

范围：`workflow_value` 身份/正文/payload/图呈现/条件/影子词/
goal artifacts/owners。首批/b/c/d/e/f 已判定面未重做，探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/workflow_value.py`（实体委托 grant、填充委托
path、解码委托 protocol、影子折叠委托 principal、标签委托
catalog，不另立副本）。24 家嘲讽常开到变态真狠，本批还账点：
实体身份第二账本、编码 secret 照骑、垃圾前缀藏真行。

真缺陷与修复：

1. **实体/注入/边缘身份第二账本**：`alice&ampbob`/
   `alice&copybob`/`alice&sol;bob`/`caf&eacute;`/`alice;bob`/
   `alice|bob`/`alice,bob`/`[alice]`/`.alice`/`alice..bob`
   照作 id/owner/Space/event/归属/节点 id 与裸名并存。现
   拒绝；AT&T/café/`llama3:8b` 保留，描述性 workflow 名字
   保留标点（实体仍拒）。
2. **填充字形正文 + 编码/Unicode 连字符 secret**：Hangul/
   braille filler、对象替换字形照存全隐形 description/error；
   `%73k-...`/`sk&#45;...`/`sk‐...` 照骑正文。现拒绝；
   `fish & chips`/`100% coverage`/emoji ZWJ 保留。payload
   填充键/值、实体键同拒。
3. **payload 编码/影子重复键 + 超安全整数**：`&#97;`/`%61`
   旁 `a`、全角 `enabled` 旁 exact、`Name`/`name` 双存第二
   身份；`9007199254740993` 跨 JS sidecar 读回变数。现
   拒绝；安全整数与 `{"token":"t"}` 变量保留。条件整数
   同界。
4. **垃圾前缀藏真行**：图 nodes/edges/triggers 只切原始帽，
   200/400 条垃圾行藏掉真节点/边/触发器；goal artifacts
   20 条空行藏真 artifact；owners 1000 空/重复行藏真 owner
   读拒绝。现有界宽扫收集判定行至帽，判定 owner 超
   1000 仍拒绝。
5. **编码影子词/条件**：`&#99;ompleted`/`%63ompleted`/
   filler/homoglyph status 读幻影未知；`&#102;alse`/
   `%66alse`/`false`+filler 读真选分支。现解码+折叠读真
   词/假值，eq/contains 编码拼写同一值。

验证：守卫 `tests/test_workflow_check_g_20261228.py` 先红 5
后绿 5；窄回归 workflow 首批/b/c/d/e/f/g+engine+api+token
53 passed / 2 红（api 审批时序红，基线文件对照同红，
`--noconftest` AUDIT_DB_PATH 环境基线，非本批引入）；
scheduler-g 4 passed；ruff F,E9 净；premerge 脚本不在稀疏
树未跑如实；tests 零删除。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：实体/注入/边缘
身份、填充正文、编码 secret、编码/影子重复 payload 键、
超安全整数今后拒绝。未验：CI 终态、全量 conftest、常驻
旧树、真账号/真执行层、Windows 真机。

## 续批 h（2026-12-28）

范围：工作流残留新形状；首批–g 已判定面不重做，探针只
临时目录先实证全中。判定仍归唯一权威
`src/common/workflow_value.py`（secret 委托 compliance
joined-secret、影子键委托 catalog `decoded_squashed_key`，
不另立副本）。24 家嘲讽常开到变态真狠，本批还账点：
leet/同义词/QP secret 照骑正文与 payload、QP/变体影子键
第二身份、QP/变体/leet 词表读幻影、影子触发器类型整份
拒绝、垃圾前缀藏真 artifact。

真缺陷与修复：

1. **leet/同义词/QP secret 照骑**：`p@ssword <v>` /
   `s3cret=` / `magic_link <v>` / `token∶ <v>` / `=73k-...` /
   `sk_-...` 照骑 description/error，且 payload 字符串值
   （inputs/variables/definition 节点 label）明文 secret
   照存照回吐，图 variables 却早已清洗。现委托 compliance
   joined-secret 权威同判正文与 payload 值；图 node/edge/
   trigger 文本字段与 variables 同判。`password manager` /
   `token count is 3` / `{"token":"t"}` 保留。
2. **QP/变体影子重复 payload 键**：`a` 旁 `=61`、
   `enabled` 旁 `enabl=65d` / `enabled。` 第二身份。现键
   身份委托 catalog `decoded_squashed_key`；孤编码键与纯
   标点键保留。
3. **QP/变体/包裹/leet 词表与条件**：`compl=65ted` /
   `completed。` / `[completed]` / `c0mpleted` status 读
   未知/running；`f=61lse` / `f@lse` / `fa1se` / `false。` /
   `[false]` / `n0` / `0ff` 读真选分支；空 contains 恒真。
   现 QP 解码+变体标点折叠+包裹剥离+leet 折叠读真词/
   假值，eq/contains QP/变体拼写同一值，空 contains 假。
4. **影子触发器类型/daily 时间**：编码 `interv&#97;l`
   触发器整份定义拒绝，影子 node type/存量 trigger type
   却早已读真词；全角 `０９：00` daily 拒绝。现类型走
   同一影子词判定并规范化，daily 时间 NFKC+变体冒号折叠。
5. **垃圾前缀藏真 artifact**：10000 条 null 吃光扫描切片，
   真 artifact 消失。现宽扫 100000 收集判定行至帽。

验证：守卫 `tests/test_workflow_check_h_20261228.py` 先红 5
后绿 5；窄回归 workflow 首批/b/c/d/e/f/g/h+engine+api
55 passed / 3 红（api 审批三红，基线树同跑同红，
`--noconftest` AUDIT_DB_PATH 环境基线，非本批引入）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：leet/同义词/QP
secret 正文与 payload 值、QP/变体影子重复键今后拒绝，
QP/变体/leet status/trigger type 今后读真词。未验：CI
终态、全量 conftest、常驻旧树、真账号/真执行层、
Windows 真机。

## 续批 i（2026-12-28）

范围：工作流残留新形状；首批-h 已判定面不重做，探针只
临时目录先实证。判定仍归唯一权威 `workflow_value`
（空格 token/标注/命名空间委托 mascot、敏感键委托
privacy、影子键委托 retention，不另立副本）。

真缺陷与修复：

1. **空格 token/命名空间第二身份照骑**：
   `teacher account:alice` / `team nu11` /
   `lead human密alice` 照骑 label/name/text/payload/owner，
   `account:alice` / `tenant:alice` / `human:alice` 照作
   id/space/attribution/receipt 第二身份。现委托 mascot/
   principal 权威拒绝；Alice Smith / `read:docs` /
   `llama3:8b` / `docs/guide` / token count / bank account
   explained / password manager notes 保留。
2. **敏感/leet 影子 payload 键照骑**：`bank_account` /
   `pin_code` / 嵌套 `ssh_key` / `magic_link` /
   `credit_score` 照进 inputs/variables/节点 config，
   `author` 旁 `4uthor`、`enabled` 旁 `en4bled` 第二键。
   现敏感键委托 privacy 权威、影子键委托 retention
   shadow 折叠，整份拒绝；author/token_count/
   country_code 保留。
3. **未知键标注照骑读面**：definition/run/trigger/graph/
   goal 的未知键 `evil={"note":"my pin is 1234"}` /
   `bank_account` / `note="teacher account:alice"` 原样
   回吐 beside 已清洗已知字段。现敏感键删、未知值走同一
   text/payload 判定清洗，干净事实保留。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：上述拼写/键
今后拒绝，存量未知键读面清洗。未验：CI 终态、全量
conftest、常驻旧树、真账号/真执行层、Windows 真机。

验证：守卫 `tests/test_workflow_check_i_20261228.py` 先红 3
后绿 3；窄回归 g/h/i 13 passed（`--noconftest` 高载标注，
终态以 CI 为准；首批-f 高载 300s 超时无红未跑完如实，
engine_authority 2 红为稀疏树缺 MAPPING.md 基线）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。途中配套误伤 `{"token":"t"}`（g/h 定版
保留）已收窄复绿。
