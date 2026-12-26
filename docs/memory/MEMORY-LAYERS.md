# 记忆与知识体系化（E14）

## 分层

| 层 | 内容 | 落盘 | 归属 | 读口 |
| --- | --- | --- | --- | --- |
| 会话记忆 | 一轮轮对话原文（带时间） | `conversation_store`（SQLite，键 `jarvis-<owner>-<session>`） | 按会话键归属账号 | `GET /v1/chat/history`、导出 |
| 长期记忆 | 用户教/记的事实、偏好、Bot 记忆 | `account_memory_entries`（SQLite） | `owner` 列；Bot 记忆另标 `source="bot"` + 标签 `bot:<id>` | `GET /v1/memory/entries`、`GET /v1/memory/search` |
| playbook | 教出来的例行程序（确认后的 routine，全 Bot 可用）+ 蒸馏示例 | `TeachStore`（routines）/ distill 示例库 | 按 `owners` 归属 | `GET /v1/teach/drafts`、routine 执行 |
| 决定规则 | 用户教的一条“以后都这样办” | `account_memory_decisions`（SQLite） | `owner` 列；`bot_id` 为空 = 全局，否则只用于该 Bot | `GET /v1/memory/decisions`、`/match` |

分层总览端点：`GET /v1/memory/layers`（四层计数；某层库不可用时计 `-1`
并标 `status: unavailable`，不阻断其它层）。

## 落盘格式

- 长期记忆导出：`jarvis.memory.export.v1`（`memories.json`，见
`data_portability.build_export_archive`）；单条字段
`{id, owner, text, source, tags, created_at, space_id, space_scope}`；
回导按（正文，来源，时间，Space）去重（`POST /v1/memory/import`）。
Space 归属随导出保留：导入者是该 Space 成员（或 root）才原样落回；
非成员/Space 不存在 fail-closed 降为 global_legacy 并在回导结果计
`space_downgraded`，绝不凭导入文件把记忆种进他人 Space（a2a 导入同门）。
- 决定规则不参与记忆导出（它是“规则”不是“事实”）；决定随账号删除
一并清除（E11 擦除覆盖 `account_memory_decisions`，按 owner 删）；
单独忘一条决定走 `DELETE /v1/memory/decisions/{id}`。
- playbook（routine）导出走 Owner 一键导出（`portable_export`），
不在“我的数据”ZIP 里。

## 跨 Bot 检索（615 口径）

`GET /v1/memory/search?q=...&limit=5`：只查本人的长期记忆；先按词项
LIKE 缩小候选，再用确定性打分排序（整句包含 +10，共享词项每项 +1，
低于 2 分不返回）；每条结果带 `bot_id`（记忆属于哪个 Bot）与
`matched_terms`，调用方能回答“这是哪个 Bot 记得的”。

匹配不走 embedding（OpenAI embedding 不做，等 Hughes 提供 Key）：
中文按单字（去虚词）+ 英文按单词切分；词项打分是确定性的，
同一问题同一排序，可单测复现。embedding 接入后，打分层可替换为
向量召回 + 同一套阈值，接口不变。

## 教一次，第二次自动执行（606 口径）

1. 教：`POST /v1/memory/decisions {trigger, action, bot_id?}` ——
例如 trigger“周报”，action“周报用中文写，先写结论再列三件事”。
2. 第二次：用户再发同类消息（“帮我写周报”），`chat._bot_prompt`
在本轮 system prompt 里注入“+ action”，模型按规则执行；命中即 `hits +1`。
3. 度量：`GET /v1/memory/decisions` 看 `hits`；`hits >= 1`
即“第二次已自动执行”。演示脚本 `scripts/e14_memory_demo.py`
用假 assistant 走完整两轮并打印注入前后的 system prompt。
4. 撤销：`DELETE /v1/memory/decisions/{id}`（遗忘）；`POST
/v1/memory/decisions/{id}/apply` 为手动计一次执行（演示/测试用）。

无 Bot 的普通会话只匹配全局决定（`bot_id` 为空）；Bot 会话匹配
全局 + 该 Bot 的决定。匹配/计分失败只丢决定段，绝不拖垮聊天主链。

## 遗忘 / 导出（与 E11、E6 对齐，不重复做 UI）

- 忘一条记忆：`DELETE /v1/memory/entries/{id}`（既有）。
- 忘一条决定：`DELETE /v1/memory/decisions/{id}`（本项新增）。
- 忘全部个人数据：`POST /v1/accounts/delete-my-data`（E11；删记忆条目、
决定规则、会话、知识库、员工、目标）。
- 导出记忆：`POST /v1/memory/export`（既有）与一键导出
`POST /v1/accounts/export/all`（E11）；记忆时间线 UI 在控制台
“记忆”页（E14 UI，`console-src/src/pages/Memory.tsx`）。

## Memory Space 列（P0，2026-12-17）

`account_memory_entries` 与 `account_memory_decisions` 均有
`space_id TEXT NOT NULL DEFAULT ''` 权威列（索引
`(owner, space_id)`）。`space_id=''` = global_legacy：账号级/
归属未定，不属于任何 Space，绝不猜、绝不跨 Space 生效；
非空 = 只属于该 Space。global 决定带 `space_id` 时只在该
Space 共享；legacy global（`space_id=''`）不对已绑 Space 的
Bot 生效，只保留无 Space 上下文的账号级会话兼容。API 只增
`space_id` / `space_scope`（`space`|`global_legacy`）字段，
旧字段不变；`POST /v1/memory/entries|decisions` 可带
`space_id`（服务端校验 Space 可见性，否则中性 404）。

迁移：连接时幂等补列（`_ensure_space_columns`），每库每进程
跑一次回填（`backfill_memory_space_ids`）：条目按
`bot:`/`employee:` 标签、决定按 `bot_id` 唯一解析到 Space
才填（bot_bindings 权威、workbench bots 行兜底）；无引用、
解析不到、多引用跨 Space 歧义一律留 `''` 并计数。写入路径
显式 `space_id` 优先，省略时由标签推导。Space 过滤（列表/
单条/检索/决定）一律认权威列；共享检索另校验条目 Space 与
reader 相容（公司知识同公司例外见 config_consumption）。

备份/回滚：回填有变更前整库备份
`<db>.bak-memory-space-<ts>`（SQLite backup API）；
`rollback_memory_space_backfill(backup_path)` 整库恢复。
只回退代码也可：新列有默认值，旧代码忽略该列、旧 INSERT
不受影响（但 Space 隔离随之失效，须知悉）。mem0/InMemory
后端同口径：`MemoryItem.space_id` 进 metadata，检索带
`space_id` 时上游过滤 + 精确后过滤 fail-closed。
