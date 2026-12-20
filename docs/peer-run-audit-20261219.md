# Peer-run 过滤等价物审计（第三批分片 C，2026-12-19）

结论：**无等价物，不移植、不冒充。** Rakazo 的 peer-run 过滤依赖
「消息行带 runId + run.trigger + 结构化 blocks」三件套；Jarvis
transcript 三件套全缺，硬套过滤只会造假开关。等 Jarvis 出现
bot-to-bot 运行消息进 transcript 的真实生产者（带 run 归属列）
时，再按上游语义移植。

## 上游语义（Rakazo 1cf4ae3，Apache-2.0+NOTICE）

`apps/api/src/threads/thread-message-pages.ts`（Git 对象实读）：
`loadMessagePage(..., includePeerRuns=false, includePeerReceipts=false)`；
`withoutPeerRunMessages` 按 `message.runId → run.trigger` 分类：
`bot_message` = peer run（只留 bot_message_sent/received 回执、
ask、peer reply、app 块，其余 peer 活动出 transcript，完整历史
走 bot-messages overlay 的 includePeerRuns）；background trigger
只留用户输入卡；普通 run 全留。另有 receipt-only 页跨页携带、
`createThreadRunClassifier`、`shouldForwardPeerThreadEvent` /
`shouldForwardBackgroundThreadEvent`（SSE 转发过滤）。
相关路径：`packages/core/src/peers/{peer-messages,peer-history,
peer-exchanges}.ts`、`packages/core/src/messages/message-pages.ts`、
`packages/contracts/src/threads/thread-message.ts`、
`apps/web/src/pages/settings/PeerMessagesOverlay.tsx`、
`apps/api/src/threads/chat-export.ts`（isPeerReceiptBlocks 导出剔除）。

## 五家查了哪些路径（Git 对象，enterprise/ 排除未读）

方法：`git ls-tree -r --name-only HEAD` 路径名检索
peer/transcript/message-page/peer-run/peer_run/without-peer/
peer-receipt + 候选文件 `git show HEAD:<path>` 实读。注：上游为
partial clone，全仓 `git grep HEAD` 需拉全部 blob、本机配额下
失败，故以路径清单 + 候选实读为准，不声称全仓内容检索。

- rakazo 1cf4ae3：上节全部路径，peer-run 过滤本体在此。
- paperclip 76e93e6：`server/src/__tests__/agent-chat-peer-messages.test.ts`
  实读——agent 间聊天消息的投递/权限，不是 transcript 分页过滤；
  `packages/shared/src/paperclip-peer.ts`、transcript-model 为
  runner 实时转录模型，无 peer-run 页过滤。
- hermes-agent f475d8c：`apps/desktop/src/api/session-transcript-paging.test.ts`
  实读——会话分页归属/回填，无 peer 概念；
  `tests/gateway/test_bot_peer_runtime_notices.py` 为 peer 设备
  运行时通知，非 transcript 过滤。
- openclaw 66c4daa：`apps/ios/Tests/ChatPeerAuthorsTests.swift`
  实读——群聊 peer 作者署名/间距呈现，不是运行过滤；
  transcript 路径为移动端缓存/导出，无 peer-run 页过滤。
- openmausbot a6a2b8b（enterprise/ 未碰）：
  `server/host/message-pages.ts` 实读——分页 + 工具输出预览裁剪，
  relay/comm/roomRequest 行整行保留，无 peer-run 剔除；
  `server/host/room-transcript.ts`、`leftover-peer-cards.ts`
  路径在清单内（配额下 blob 拉取失败，未实读，不冒充已读）。

## Jarvis 侧实查（基线 351a257e）

- `conversation_turns` 列：seq/principal_id/turn/role/content/
  created_at/client_request_id/owner_principal/status/attachments
  ——无 run_id、无 trigger、无 blocks，peer 行无从识别。
- bot-to-bot delegate（`src/gateway/a2b.py:delegate_subtask`）落
  审批卡 + delegations 状态，不写 transcript；协作名单
  `peer_agent_ids` 只做 delegate 授权判定。
- `shared_thread_messages`（多 Bot 话题）kind=message/event，
  交接事件可见一行，与 peer-run 隐藏语义相反且是独立面。
- 已移植的 `src/integrations/rakazo/message_pages.py` 只做游标
  分页核心，docstring 已登记 peer-run 无等价物未冒充。

## 处置

不新增 includePeerRuns 参数、不造过滤开关（无生产者时恒空转 =
假生效）。唯一权威计数：聊天分页 1（message_pages），peer-run
过滤 0（无等价物登记）。触发条件：transcript 出现带 run 归属
的 bot-to-bot 消息生产者时，按 Rakazo 语义移植并补
NOTICE/SBOM 与负测。
