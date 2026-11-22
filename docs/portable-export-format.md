# 数据导出包格式（liuhao.portable-export v1）

> S3-4「数据可携带补齐」交付：记忆、文件、Bot 配置、台账一键导出为
> 开放格式，不被本程序锁死——任何人用文本编辑器、表格软件或任意
> JSON/CSV 工具即可读取；将来导入/迁移按本文档读回。
>
> 本文档描述的是 **Owner 一键导出**（`POST /v1/owner/export/portable`，
> 服务层 `src/portable_export/`）的格式。它与两件既有能力的区别：
>
> | 能力 | 定位 | 格式 |
> | ---- | ---- | ---- |
> | 备份（`src/backup`） | 给本程序恢复用的归档 | 程序私有归档（可加密） |
> | 个人导出（`gateway/data_portability`） | 账号本人「我的数据」自助导出与记忆/知识库回导 | ZIP（Markdown/JSON/CSV） |
> | **本格式** | Owner 一键带走四类数据，供人读、供其他工具读、供将来迁移读回 | 目录或 ZIP（JSON/CSV/Markdown + 原文件） |

## 1. 包结构

导出产物有两种等价形态：目录 `liuhao-portable-export-<YYYYMMDD-HHMMSS>/`
与同名 `.zip`（ZIP 内路径与目录内相对路径完全一致）。

```
liuhao-portable-export-20261122-120000/
├── manifest.json            机器可读清单（见第 3 节）
├── README.md                人读说明：包含什么、不包含什么
├── memory/
│   ├── memories.json        记忆条目（schema 同 liuhao.memory.export.v1）
│   ├── memories.md          记忆的人读版
│   ├── knowledge.json       知识库文档全文（schema 同 liuhao.knowledge.export.v1）
│   └── knowledge/
│       └── 001-<标题>.md    每篇知识库文档一份 Markdown（供阅读）
├── files/
│   └── <原相对路径>          用户名下工作区文件的原文件（字节不变）
├── bots/
│   ├── bots.json            Bot 配置（schema 见第 2 节）
│   └── bots.md              Bot 配置的人读版
└── ledger/
    ├── tasks.json           任务台账：按 execution 汇总 + 事件索引
    ├── tasks.csv            任务台账的表格版（每 execution 一行）
    ├── usage.json           用量汇总（与账号用量汇总同结构）
    ├── usage.csv            用量汇总的表格版
    ├── audit-summary.json   审计摘要：统计 + 事件索引（仅元数据）
    └── audit.md             审计摘要的人读版
```

## 2. 各文件 schema

所有 JSON 文件均为 UTF-8、`indent=2`；时间均为 UTC ISO 8601（审计事件
的 `timestamp` 为审计链原生的 epoch 秒数，保留原值不换算）。

### memory/memories.json

```json
{
  "format": "liuhao.memory.export.v1",
  "principal": "<账号标识>",
  "entries": [
    {"id": "…", "text": "…", "source": "…", "tags": ["…"],
     "created_at": "2026-11-01T09:00:00"}
  ]
}
```

与个人导出的记忆格式同 schema——S3-5 迁移演练可直接用既有
`POST /v1/memory/import` 回导（按内容去重）。

### memory/knowledge.json

```json
{
  "format": "liuhao.knowledge.export.v1",
  "principal": "<账号标识>",
  "documents": [
    {"document_id": "…", "title": "…", "source": "…",
     "chunks": 3, "text": "<全文，分块以空行拼接>"}
  ]
}
```

与个人导出的知识库格式同 schema，可用既有 `POST /v1/knowledge/import`
回导（按内容哈希去重）。

### files/

原文件字节不变，按其在工作区中的相对路径存放。文件的大小与 SHA-256
见 manifest 的 `categories.files.files[]`，可逐个复算校验。

### bots/bots.json

```json
{
  "format": "liuhao.bots.export.v1",
  "principal": "<账号标识>",
  "bots": [ <Bot 定义对象，字段与员工/Bot 实体一致> ],
  "secret_fields_stripped": 0
}
```

Bot 定义包含名称、角色描述、状态、能力（`default_capabilities`）、
统计等配置字段。**凭据类字段在入包前按字段名剥离**（字段名命中
`api_key / secret / password / credential / token / private_key /
*_enc` 等形态的键连同其值一并删除），`secret_fields_stripped` 记录
本次剥离的字段数——读回时据此知道哪些配置需要在目标环境重新填写。

### ledger/tasks.json

```json
{
  "format": "liuhao.ledger.tasks.v1",
  "executions": [
    {
      "journal": "execution | task",
      "execution_id": "…",
      "events": 12,
      "tasks_completed": 3,
      "tasks_failed": 0,
      "task_names": ["…"],
      "first_event_at": "…", "last_event_at": "…",
      "event_index": [
        {"seq": 1, "event_type": "task_completed",
         "task_name": "…", "ts": "…"}
      ]
    }
  ]
}
```

只含事件元数据，**不含事件 payload 原文**（payload 是自由文本，
台账摘要只需可对账的计数与时间线）。

### ledger/usage.json / usage.csv

用量汇总：`calls / tokens_in / tokens_out / total_tokens` 总量与
`by_key_owner` 分组行（只记 Key 的**归属**，永不记 Key 本身）。
CSV 列：类型、Key 归属、调用次数、输入 tokens、输出 tokens、总 tokens。
CSV 文本以 `= + - @` 开头时前置 `'` 防公式注入。

### ledger/audit-summary.json

```json
{
  "format": "liuhao.ledger.audit.v1",
  "stats": { "<审计链 get_stats() 的计数结构>" },
  "events": [
    {"event_id": "…", "event_type": "…", "timestamp": 1760000000.0,
     "source": "…", "user_id": "…", "severity": "…", "status": "…"}
  ],
  "events_total": 1234
}
```

只含事件元数据，**不含 message/details 原文**。

## 3. manifest.json

```json
{
  "format": "liuhao.portable-export",
  "format_version": 1,
  "exported_at": "2026-11-22T12:00:00+00:00",
  "principal": "<账号标识>",
  "categories": {
    "memory": {"items": 0, "bytes": 0,
               "files": [{"path": "memory/memories.json",
                          "bytes": 0, "sha256": "<hex>"}]},
    "files":  {"items": 0, "bytes": 0, "files": [ … ]},
    "bots":   {"items": 0, "bytes": 0, "files": [ … ]},
    "ledger": {"items": 0, "bytes": 0, "files": [ … ],
               "task_executions": 0, "usage_calls": 0, "audit_events": 0}
  },
  "totals": {"items": 0, "bytes": 0, "files": 0},
  "excluded": {
    "never_export_basenames": ["master.key", "master.kek",
                               "model_config.key", "model_registry.sqlite3"],
    "excluded_file_paths": [],
    "bot_secret_fields_stripped": 0
  },
  "credential_scan": {"performed": true, "scope": "all_files", "hits": 0},
  "privacy": {"credentials_or_keys": false,
              "login_tokens": false, "absolute_paths": false}
}
```

计数口径：

- `memory.items` = 记忆条目数 + 知识库文档数；
- `files.items` = 实际入包的文件数（被排除清单挡下的不计，路径记在
  `excluded.excluded_file_paths`）；
- `bots.items` = Bot 数；
- `ledger.items` = 任务 execution 数 + 审计事件索引条数（用量为汇总，
  其调用数单列 `usage_calls`）；
- 每类的 `bytes` = 该类文件在 `files[]` 中的字节数之和；
  `totals.bytes` = 包内全部文件（含 README.md，不含 manifest.json
  自身）的字节数；`totals.files` 同口径计数。

校验方法：对包内每个文件算 SHA-256 与字节数，与 manifest 对照，
全一致即包完整未被改动。

## 4. 凭据纪律（导出侧）

1. **文件名排除**：与备份同一份排除清单（`model_config.key`、
   `model_registry.sqlite3`、`master.key`、`master.kek` 永不入包），
   叠加凭据文件名启发式（`.env`、`.pem`、`.key`、`id_rsa` 等在采集
   阶段即跳过）。
2. **字段剥离**：Bot 配置的凭据类字段按字段名删除后才入包。
3. **内容哨兵**：全部待写文件在落盘前过全文扫描（厂商 Key 形态、
   PEM 私钥块、JWT、DPAPI 密文标记、加密 Key 字段、带引号的凭据
   赋值等高特异性形态）；任一命中即**中止整个导出**并报出类别、
   文件与形态（不回显原文），不产生任何导出文件（fail-closed）。

## 5. 将来导入/迁移如何读回（S3-5 衔接）

- 记忆与知识库：schema 与既有回导端点同构，直接复用
  `POST /v1/memory/import` 与 `POST /v1/knowledge/import`（均按内容
  去重，重复导入不产生副本）。
- 文件：按 `files/` 下相对路径拷回目标工作区；用 manifest 的
  SHA-256 逐个验完好后再启用。
- Bot 配置：按 `bots/bots.json` 的定义重建 Bot；被剥离的凭据字段
  （计数见 `secret_fields_stripped`）在目标环境重新填写——这与
  「备份不带 Key、换机重新填」的既有规矩一致。
- 台账：只读归档，供对账与审计追溯，不回导（任务/用量/审计由目标
  环境自己的运行自然产生）。
- 格式版本：`format_version` 递增表示不兼容变更；读回方应先验
  `format` 与 `format_version`，不认识的版本拒绝导入并报错，
  不猜测解析。
