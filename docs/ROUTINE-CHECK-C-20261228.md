# ROUTINE-CHECK-C 2026-12-28（例程核查续批）

范围：例程残留新形状——本体身份/secret 文字、存储 JSON 列、
触发去重认领、运行记录一致性、存量坏行读面、窗口/费用/
触发/计划/E6 适配器精确提取。routine 首批本体判定、
routine-b 双引擎契约、fleet 例程节、cron/scheduler 已判定
面不重做。判定仍归唯一权威 `src/common/routine_value.py`
（身份委托 principal/space、secret 委托 distill，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：影子
身份看不见、secret 照骑聊天/台账、影子键重复触发。

## 真缺陷与修复

1. **身份第二拼写**：`human:alice` 与 `alice` 并存、百分/
   实体/包裹/边缘/ADS/`conin$`/`role:`/`null`/`alice;bob`
   照作 owner/created/agent/space，第二身份 owner 列表与
   Space 门都看不见。现 owner/created/agent 委托 principal
   判定（`human:` 折一身份），space 委托 Space 判定加形状/
   边缘拒绝；邮箱/café/中文/`email_rule:`/`routine:` 保留。
2. **secret 照骑**：明文/拆分 secret 照进 name/action_text/
   plan_title/source/agent_bot、plan_steps 键值、e6、artifacts、
   运行 result/error/reason，再进聊天与任务台账。现写面拒绝，
   运行文本清洗读空（失败记录仍记），存量读面清洗。
3. **JSON 列重复键/NaN**：plan_steps_json/e6_json 重复键
   last-wins、影子重复键（全角 notify beside notify）、NaN、
   secret/未知 e6 键照落盘。现严格 JSON（重复/影子重复/
   NaN 拒绝），e6 只认五键判定值，plan 步骤 secret 键值拒绝。
4. **evil 枚举冒充**：evil str 子类等值冒充 trigger/action/
   status 照存 `evil`。现 exact str 枚举；update 影子/未知键
   静默忽略假成功现拒绝；consecutive_failures 巨 int 崩
   sqlite 现有界拒绝。
5. **去重影子键重复触发**：claim source_key 百分/全角/包裹
   拼写各认领一次，同一邮件/事件重复触发。现规范键
   （解码+NFKC 折一键）认领，包裹/注入/secret 键不认领
   fail-closed。
6. **运行记录不一致/读面原样**：ended<started 照存；存量
   坏行 secret/垃圾 JSON/巨计数/inf 费用原样回吐；
   recent_failures 先 limit 后过滤，他人失败吃光限额藏掉
   本人失败。现 ended>=started、读面清洗、owner 过滤进 SQL、
   owners 名单有界去重规范化。
7. **适配器影子数字/强转**：window/cost 全角/阿拉伯/下划线/
   `+` 数字照读数、-0.0 照骑；trigger secret 关键词照存、
   minutes 巨 int 崩 ValueError；plan 容器 title `str()` 化、
   secret what/targets、`reversible="false"` 读 True；e6
   `notify="false"` 读 True、chain_to secret/容器照存、影子/
   未知键静默丢。现规范拼写/精确提取，范围判定仍归 TS 核心。

## 验证

守卫 `tests/test_routine_check_c_20261228.py` 先红 6 后绿 6；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI 为准；
tools venv 缺 croniter 的 cron 面为环境基线红）。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。部署注意：影子身份/secret
形例程文字今后拒绝，影子 claim 键折一键，update 未知键
拒绝，e6 未知键拒绝。未验：CI 终态、全量 conftest、常驻
旧树、真账号、Windows 真机。
