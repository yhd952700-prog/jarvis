# AGENT-CHECK 20261226
智能体残留面（lifecycle-check 已覆盖 execute/checkpoint/recover，delegate/dispatch/kernel 未重做）：agent 绑定面（AgentMemory/AgentPolicy/economy_inputs）+ 权威注册表（agent_registry/require_agent）。
唯一权威 `src/common/agent_value.py`（principal 委托 principal_names、scope 委托 identity_value、单行文本委托 profile_value、金额委托 money_amount）。

真缺陷与修复（探针先实证，守卫先红6后绿6）：
1. 容器 principal 成记忆标签 `agent:['alice']` repr 身份、容器 space_id 骑行、裸串 tags 逐字拆、unhashable tags 崩、容器 key/tier 骑行。现直构+变异同判定，写面 ValueError、读面回 None/{}，裸串一个标签。
2. 裸串 capabilities 逐字拆成单字能力；容器 action/risk/required/NaN estimated_cost/垃圾 resource 骑行进策略引擎（list risk 绕 HIGH/CRITICAL 主权门）。现判定拒绝，risk 归一、scope L0..L7。
3. `is_allowed` 返回真值字符串 `"false"`。现只有真 True。
4. economy_inputs 垃圾 token `int()` 强转（"5"/True 照算、NaN 崩后静默省略成本）、容器 principal 配额查找崩后省略、垃圾 principal 还能拿 system 配额。现垃圾形状省略对应侧、垃圾 principal 无配额归属、价格/可用额有限判定。
5. 注册表 `str()` 化：`__str__` 返回 jarvis 的对象冒充贾维斯、checker 返回 `"false"` 放行幽灵员工、容器 db_path 崩、错误 repr 骑行。现 id 只认有界单行字符串、存在性只有真 True、db_path 判定回落默认。

验证：守卫6 + agent_bindings/quota/model_pricing 回归69 passed（--noconftest 高载标注，CI终局）。

## 续批 20261227 员工本体面
Employee 构造/任务/目标计数残留（20261226 绑定/注册表面未重做）：容器 name 成员工、agent_count 串崩/bool/0/负数照收、裸串 agent_types/capabilities 逐字拆、model/owner 容器 str() 骑行 secret、last_activity list 崩、record_activity 容器描述骑行+NaN 时刻、add_task 容器描述/串 priority/裸串 depends、目标完成重复计数、容器 goal_id 照收、add_tasks/distribute 垃圾行崩。现判定扩唯一权威 agent_value（name/count/text/activity/priority/epoch/prompts），垃圾 name 拒绝、其余清洗/钳位、目标终态只计一次。
验证：守卫先红5后绿6；回归 ai_employee+agent-check 双批 15 passed（--noconftest 高载标注，CI终局）；ruff F,E9 净。

## 续批 b 20261228 运行时残留面
agent 绑定/员工本体已判定面未重做；本批 agent_value 残留 + AgentRuntime 入口/重规划/学习阻断/trace/observer/record/persist。判定仍归唯一权威 `src/common/agent_value.py`（身份委托 principal、Space 委托 space_value、secret 委托 distill，不另立副本）。24 家嘲讽常开到变态真狠。
真缺陷：影子/边缘/secret agent 与 Space 第二身份、entries/registry 影子双份与垃圾前缀藏真行、secret/bidi 文本照骑 prompts/activity/record、拆分 secret 照骑 clean_record、容器 space_id str 化 repr Space、enable_model_planning "false" 读开、垃圾 max_replans 崩/无界、list goal_id 崩调用方、容器/secret 目标照执行落记忆、persist "false" 照落盘、replan 字符串计数/界崩、学习指令 list 崩/裸串 tags 子串误阻/secret 指令回吐、needs_replan "false" 读真、trace 篡改崩与 secret error 照骑、observer list 载荷丢事件与容器 id 照骑、record 容器/secret 冒充谁做的。
现全判定 fail-closed：影子一身份、边缘/secret 拒绝、垃圾前缀有界扫收集、secret 文本不骑、exact True 开关/旗标、replan 界钳 0..10 垃圾界禁止、垃圾目标/标识诚实 FAILED 不执行、学习指令 exact 容器与不回吐 secret。
验证：守卫先红 7 后绿 7；agent 三批 19 passed、employee/lifecycle-d/pool-c/bindings 27 passed、cancel+runtime_scope 15+1 红（AUDIT_DB_PATH 环境，带临时路径复跑 runtime_scope 10 passed）（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；tests 零删除。存量坏行不回写不删。部署注意：secret 形目标拒绝执行、影子 scope 读 L1 不放大、容器 space_id 构造拒绝、垃圾 replan 界禁止重跑。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。

## 续批 c 20261228 实体/填充残留面
agent 绑定/员工本体/运行时已判定面未重做；本批 agent_value 残留新形状。判定仍归唯一权威 `src/common/agent_value.py`（实体委托 grant、填充委托 path、解码委托 protocol，不另立副本）。24 家嘲讽常开到变态真狠。
真缺陷：实体/legacy/注入/Unicode 句点身份（alice&ampbob/alice&copybob/alice;bob/alice|bob/alice,bob）照作 agent/Space/run/entries/registry/prompts 第二账本与裸名并存；填充字形（Hangul/Braille blank/对象替换）照骑 bounded/goal/prompts/trace 全隐形文本；编码枚举（h&#105;gh/short&#95;term/&#76;1/comp&#108;eted）读幻影未知、HIGH+填充读垃圾；clean_record 影子重复键 Name/name 双存、超 JS 安全整数照骑 sidecar 读回变数、填充值照骑、1000 条 secret 键前缀藏掉真行；result_row 填充 task 照骑、实体 agent_id 照骑。
现全判定 fail-closed：实体/注入身份拒绝（AT&T/café/llama3:8b 保留）、填充文本拒绝（fish & chips 保留）、编码/填充枚举读真词、clean_record 影子键首拼写胜/填充与超安全整数丢弃（列表读 None 保计数）/整表交 log 权威扫过垃圾前缀、result_row 填充 task 回落调用方任务。
验证：守卫先红 4 后绿 4；窄回归 agent 四批+bindings+employee+pool-c+lifecycle-d+tray-b 56 passed（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。存量坏行不回写不删。部署注意：实体/注入 agent/Space/run 身份、填充文本今后拒绝，编码枚举今后读真词。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。

## 续批 d 20261228 变体分隔/标注值残留面
agent 绑定/员工本体/运行时/实体填充已判定面未重做；本批 agent_value 残留新形状。判定仍归唯一权威 `src/common/agent_value.py`（标注委托 mascot，标注折叠修在 mascot 唯一权威，不另立副本）。24 家嘲讽常开到变态真狠。
真缺陷：变体分隔身份（alice•bob/alice·bob/alice⁄bob/alice：bob/alice／bob/alice＼bob/alice－bob/alice＿bob/alice．bob）照骑 run/key/entries/prompts 与 ASCII 拼写并存，agent/Space/backup 面早已拒绝；pool 空格 token 命名空间/leet（teacher account:alice/lead human密alice/team nu11）照骑 pool key 与裸名并存；标注 bank/pin/PII 值（my pin is 1234/信用分750）照骑 clean_record/response 记录，bounded/activity/prompt 文本早已拒绝；粘连标注文本（credit score750/pin code1234）照骑 bounded/goal，空格拼写早已拒绝；outcome 1-as-i leet（fa1led）读幻影 idle，risk h1gh 早已读真。
现全判定 fail-closed：变体分隔粘连词字符拒绝（modern • calm/café ★/docs/guide/read:docs/llama3:8b/裸邮箱/mary-ann/a_b/a.b 保留）、pool 空格 token 命名空间/leet 拒绝（Alice Smith 保留）、record/response 标注值丢弃（列表读 None 保计数，bank account explained/token count 5/credit score explained 散文保留）、粘连标注拒绝（score750 单 token/token count 5/version 1.2.3 保留）、outcome leet 读真词。
验证：守卫先红 4 后绿 4；窄回归见 journal（--noconftest 高载标注，CI 终态为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。存量坏行不回写不删。部署注意：上述拼写今后拒绝/丢弃，outcome leet 今后读真词。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/provider。
