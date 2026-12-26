# 会话核查续 2026-12-26

范围：会话面本体判定——自动化会话
（`src/automation/sessions.py` 注册表/计划/确认/执行/回滚）、
终端会话（`src/computer/terminal/service.py`）、设备会话换发
（`src/gateway/device_sessions.py`）、语音会话绑定
（`src/voice/session.py`）。首派 session-check 被系统执行风险
检查拦下未实施，本批续做。已查安全未重做：聊天消息判定
（chat-check）、JWT/吊销/配对码（token-check-b）、本机会话
来源判定（gateway/auth local-session 回环/Host/Origin 多重
约束）、终端审批/Space/硬线门、设备撤销竞态吊销。

## 真缺陷与修复

新唯一权威 `src/common/session_value.py`（principal 判定委托
`principal_names`、标签委托 `draft_value`）：会话/bot/space
单 token id、principal 规范化、kind token、单行标签、理由
清洗、preview、JSON 原生有界 params、严格有限 timeout、
secret 名单（裸字符串是一个名）、device id、存量配置
principal、表头文本清洗。

1. **自动化会话 str() 化身份**：list principal 变 repr 主体
   `"['alice']"`、空 principal 照开会话、`role:admin` 保留名
   可开、list session_id 照收、list kind 变 repr。现构造即
   判定拒绝（`invalid_principal`/`invalid_session_id`），
   kind 垃圾读 `unknown` 关闭。注册表 get/close_all/status
   对 list id/principal 曾 str() 化匹配 repr 会话，现垃圾
   读无/空。注册表无上限，现封顶 1000（先回收已关闭）；
   已执行步骤记录封顶 1000，淘汰后回滚如实读未执行。
2. **计划形状无判定**：`plan(["click"])`、字符串 target、
   list params、object 参数（repr 进指纹/审计）照收；直构
   ActionRequest 可绕过 plan()（bool step_no、list action）。
   现 plan 与确认/说明/执行/回滚同走形状判定；preview
   list/超长拒绝。close/freeze 理由 list 曾存 repr，现清洗
   为空且关闭/冻结本身永不因理由垃圾失败。verify/回滚
   `ok="false"` 曾 bool() 读成功，现只认真 True。
3. **终端会话形状**：list bot_key/owner 变 repr 进会话与
   审批 approvers；list session_id str() 化可命中 repr 会话；
   解析器返回 list space 变 repr 工作目录；命令 list str()
   化执行；**secret_names 裸字符串 `"API_KEY"` 被逐字拆成
   `['A','P','I',...]` 进 vault 查找**；timeout NaN 穿过
   min/max 钳制进审批哈希与 runner、bool 读 1 秒、字符串
   照收；approval_timeout 字符串构造崩/bool 读 1。现逐项
   判定拒绝，裸 secret 名是一个名。已关闭会话在新开时
   回收，已消费批准集封顶 10000（pending 指纹核对仍是
   重放门）。
4. **设备会话存量配置崩面**：`lan_access.json` 为 JSON
   list 时 `_device_principal` AttributeError 崩换令牌；
   principal 为 list 时 str() 化成 repr 主体签发。现存量
   配置判定，坏配置回落根账号。device_id/device_name
   换行/控制字符照进注册表，现判定 422。中继密钥文件
   内容含空白/超长（表头永不可能匹配）曾永久拒所有中继，
   现重新生成。换令牌频率历史按 device 无界累积，现过期
   条目回收、跟踪设备封顶 1000。来源表头 device/ip 控制
   字符曾进审计，现清洗。
5. **语音会话绑定**：list agent_id str() 化成 repr 绑 11
   状态、空白 agent_id 静默落回 Jarvis 本体冒充聆听。现
   构造判定拒绝。settings 非 dict 曾崩 status()，现读空；
   state_seconds 时钟垃圾曾出 NaN，现有限清洗。

## 登记残留

- 存量坏行/坏配置不回写清洗（删数据待 Hughes 批）；设备
  注册表存量坏行归 device 面既有权威。
- 终端已消费批准集封顶淘汰后，pending 指纹核对仍拦重放；
  批准单本身过期/状态核对不变。
- 自动化会话无过期回收（只有注册表封顶+关闭回收）；
  语音 TurnRecord 内部字段未逐项判定（内部构造面）。

## 验证

守卫 `tests/test_session_check_b_20261226.py` 先红 5 后绿 5；
回归 terminal authority + voice session 25 passed、
automation batch2 42 passed（`--noconftest` 主机高载如实
标注，终态以 CI 为准）。automation groundwork 同文件
父树 stash 对照同红（父 4 红/本批 5 红，高载顺序污染
既有面，单例复跑绿）。CI 终态、全量 conftest、常驻旧树、
真机终端/手机中继/语音未验。
