# OpenClaw 核心融合（2026-12-19）

基线 integration HEAD 07e5ba16；上游 openclaw/openclaw 66c4daa（MIT，
LICENSE.txt 逐字在包内）。预检先行：
jarvis-2.0-programme/PRECHECK-corefusion-openclaw-20261219.md。

## 上游审计结论
上游是 TypeScript 网关/渠道/会话/allowlist/retry 大系统
（src/channels、src/gateway、packages/retry、normalization-core）。
JARVIS 是 Python 模块化单体，自有白名单/审批/Space 权威；整包移植
会造第二权威与 Node 运行时，不做。已移植三件中 balanced_json /
utf16_slice 是 normalization-core 代码级重写，channel_envelope 是
渠道信封/会话锁设计移植。本片把 envelope 去重做完整并替换重复实现。

## 默认生效（三模块逐项评审后默认开）
- balanced_json → planner/parser：默认开；候选选择优先含
  tasks/clarification_needed 的 fence/fragment，示例 dict 不抢占
  真实计划；移植出错 fail-open 回贪婪 regex。
- utf16_slice → ai/channels 外发截断（4096/1600）：默认开；审批卡
  先截可变字段、尾部审批号/「允许 <id>」完整保留；出错 fail-open
  原文直发。渠道本身仍默认关，Hughes 逐个开，不自动接通。
- channel_envelope → deliver_inbound 去重：默认开；白名单仍唯一
  授权权威且在去重前重算；出错 fail-open 投递。
- 回滚：每模块 env 显式 0/false/no/off 回旧行为（已测）。

## 核心件替换与删除
- ChannelRouter 有界 LRU claim 表：claim/complete/release，只淘汰
  已完成最旧项，claim 中不淘汰，routes/delivery 同 cap。
- 删除 channels.py 满 10000 整表重置与私有 _seen.pop 回滚重复实现。
- 落盘收件箱去重作重启第二线：tri-state（True 已落盘 / False 已知
  重复丢弃 / None 存储不可用 fail-open），失败删 claim 可重试；
  落盘键改复合 channel:sender:message_id，删旧不复合键。
- InboundMessage.session_id 会话锁，默认 sink 不中途重读 principal。
- WhatsApp 任务草稿改 deliver 先行，duplicate 不建草稿（旧顺序
  重投必重复建草稿）。

## fail-closed / fail-open 语义
fail-closed：白名单授权、webhook 验签、未绑定路由、secret 类
metadata。fail-open：三移植模块自身故障回旧路（理由：可选移植
故障不阻断 Owner 消息/计划；代价故障窗口可能重复，审批状态机
兜底）。无 message_id 消息无法去重，明示残余。

## 测试
先写负测红 21 → 实施后绿。相关回归 212 passed（新预检 32 +
wire/hardening/whitelist/parser/openclaw_ports/true/true2/合规
子集，sparse --noconftest）。合规全量与 inbox_sources 因 sparse
缺 gateway 文件未跑，合并后须全量跑。旧状态实测：旧
channels/whitelist/inbox 文件启动投递通过。

## 剩余风险
群聊 chat_id 身份口径（既有设计，未改以免破坏绑定）；无 id 消息
去重不能；落盘不可用时仅内存去重；升级前旧 id 格式消息重启重投
窗口；check_reply_lock 无异步生产调用点（replier 同步闭包锁定
发件人），未做同值自检；预算 N/A（三模块不触预算）；桌面/手机
无前端改动，channel_statuses 形状不变已测。

## 第二批四风险根治（2026-12-19，顺序：先上游移植、再 Space/审批层）
上游移植段：persistent-dedupe 语义完整落 JARVIS——claim/commit/
release/forget、key+seen_at+state+ttl、warmup、legacy import 核对
（plugin-sdk/persistent-dedupe.types.ts、channel-replay-guard.ts）；
telegram dispatch dedupe 键 account+chat+message_id、TTL 7d
（extensions/telegram/message-dispatch-dedupe.ts）；无 id 指纹键
sender+conversation+内容哈希+时间窗（feishu dedupe-key.ts
text-retry 键含 createTime 的本地等价）。落盘 inbox_external.json
同文件 dedupe 表与收件箱条目一次原子写，cap 10000、claimed 租约
300s 可重领、committed TTL 内防重放；旧两代 id 键 claim 时核对。
Space/审批段：身份唯一口径 sender=实际用户（from.id/From）、
conversation=会话（chat.id/GroupId），白名单/审批只认 sender，
群 chat_id 入白名单不再授权任何人（旧绑定须改填本人 user id，
私聊 chat_id=user id 不受影响）；route 键含 conversation+sender，
employee/space 绑定锁定、改绑冲突 fail-closed；回复发回
conversation。落盘不可用：Owner fail-closed 抛
ChannelPersistenceUnavailable 待渠道重试（不执行、不静默丢），
非 Owner 参考消息显式 degraded 标记+审计告警；commit 失败同
标记。渠道本身仍默认关；flag 显式 0 回滚旧行为。
剩余：无 id 指纹窗内合法同文重复会被丢弃（120s/审批 600s，
指纹含 sender+conversation+内容，不同人/不同群不误杀）；
claimed 租约内崩溃且渠道不重投则消息等租约后重投才达；
旧代码回滚会丢 dedupe 表（messages 保留）。
