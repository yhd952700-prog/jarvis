# PRESET-CHECK 20261226 预设核查

新唯一权威 `src/common/preset_value.py`（标签/URL 判定委托
`catalog_value`）；catalog-check-b 已覆盖的自定义预设
insert/list/migrate 判定、厂商预设 TS 判定（`vendor.preset`）、
MCP 状态 TS 判定（`mcp.presets`）、角色预设判定均未重做。
本批查残留预设面：订阅预设、MCP 预置目录、厂商预设事实
提取/注册入口。

真缺陷与修复（探针先实证）：
1. 订阅预设 id 形状崩/回显无界：list/int id AttributeError
   崩面，10 万字 id 原样进错误消息。现 id 判定（容器读
   未知、strip+lower），错误只回有界 id/占位符。
2. 订阅预设可毒化共享目录：frozen dataclass 的
   `extra_authorize_params` 是活 dict，调用方可写
   `state=POISON` 改掉之后所有人的授权参数；构造形状
   无判定（list id、status 带空格、javascript: 端点、
   scopes 裸串逐字拆、保留参数 state 照收）。现构造判定
   （official 须 https 双端点、scopes 列表标签、保留参数
   拒绝），extra 参数不可变副本。
3. MCP 预置活别名：`get_preset` 返回目录活 dict，改
   command/args/env 即改掉之后所有 install 登记的命令；
   list id 被 str() 化。现判定 id + 判定副本，目录永不
   外借。
4. MCP 状态形状崩/骑行：servers/discovered 垃圾行
   AttributeError 崩整目录，工具名 list/500 字原样进
   payload，预设形状垃圾 KeyError。现垃圾行跳过、工具名
   判定（垃圾不算已发现）、预设形状判定拒绝、install
   未知 id 消息有界；网关 install 同一判定 id 走
   查询/消息/审计/回查（带空格 id 此前装上却回查不到）。
5. 厂商预设事实提取崩/拆字：表/条目非 dict
   AttributeError，`supported_providers="openai"` 裸串
   逐字拆成单字母、全表误报不支持，注册 item 非 dict
   崩、10 万字 id 进 TS 拒绝文。现形状判定抛 ValueError
   （网关 400 契约不变）、裸串是一个 provider、注册
   item 界与网关 payload 同口径；字段值判定仍归 TS 核心。

验证：守卫 `tests/test_preset_check_guards.py` 先红
（权威缺失）后绿 4；回归见 journal（`--noconftest`
高载如实标注，终态以 CI 为准）。

登记残留：存量坏行不回写（删数据待 Hughes 批）；
connect-apps 应用目录、自定义 OAuth 配置形状本体未重做。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真订阅授权/真 MCP 服务/真厂商 Key。
