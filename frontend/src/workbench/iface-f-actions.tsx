// iface338 F cluster action catalogs (2026-12-23): network/devices,
// local models, briefing/radar, memory, tools/MCP, task ledger.
// Entries render through the shared ActionPanel (org-stage-island);
// every action dispatches via the host bridge to a JarvisAdapter
// method that calls the real backend endpoint. Demo mode never
// renders these panels (host bridge absent / live=false), so no
// fake entry is shown. Workbench shape unchanged.
import type { OrgAction } from "./org-stage-island";

export const F_SETTINGS_ACTIONS: OrgAction[] = [
{"id": "getCrossDeviceSnapshot", "label": "跨设备同步快照", "group": "网络设备"},
{"id": "listLanDevices", "label": "局域网已配对设备", "group": "网络设备"},
{"id": "revokeAllLanDevices", "label": "撤销全部局域网设备", "group": "网络设备", "confirm": "确认撤销全部局域网设备？手机连接将全部断开。"},
{"id": "revokeLanDevice", "label": "撤销局域网设备", "group": "网络设备", "fields": [{"k": "deviceId", "label": "设备 ID", "req": true}], "confirm": "确认撤销该局域网设备？"},
{"id": "disableLanAccess", "label": "关闭局域网访问", "group": "网络设备", "confirm": "确认关闭局域网访问？所有手机连接将断开。"},
{"id": "enableLanAccess", "label": "开启局域网访问", "group": "网络设备", "fields": [{"k": "body.confirm_risk", "label": "我已确认局域网开放风险", "type": "checkbox"}], "confirm": "开启后同一局域网设备可尝试连接，确认开启？"},
{"id": "listNetworkMessages", "label": "网络总线消息", "group": "网络设备"},
{"id": "getNetworkResearch", "label": "联网检索开关状态", "group": "网络设备"},
{"id": "setNetworkResearch", "label": "设置联网检索开关", "group": "网络设备", "fields": [{"k": "body.enabled", "label": "允许联网检索", "type": "checkbox"}]},
{"id": "setRemoteAccessMode", "label": "设置远程访问模式", "group": "网络设备", "fields": [{"k": "body.mode", "label": "模式", "type": "select", "req": true, "def": "off", "options": ["off", "tailscale"]}], "confirm": "确认修改远程访问模式？"},
{"id": "adoptMemory", "label": "取用下级账号记忆", "group": "记忆", "fields": [{"k": "body.account_id", "label": "来源账号（空=整棵子树）"}], "confirm": "确认把下级账号记忆复制进主账号记忆库？"},
{"id": "getMemoryCustody", "label": "记忆代管开关状态", "group": "记忆"},
{"id": "setMemoryCustody", "label": "设置记忆代管开关", "group": "记忆", "fields": [{"k": "body.enabled", "label": "允许上级代管我的记忆", "type": "checkbox"}]},
{"id": "matchMemoryDecisions", "label": "匹配历史决定", "group": "记忆", "fields": [{"k": "q", "label": "要匹配的事项", "req": true}, {"k": "botId", "label": "员工 ID（可选）"}]},
{"id": "applyMemoryDecision", "label": "应用历史决定", "group": "记忆", "fields": [{"k": "decisionId", "label": "决定 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "importMemory", "label": "导入记忆条目", "group": "记忆", "fields": [{"k": "body.entries", "label": "记忆条目 JSON 数组", "type": "json", "req": true}], "confirm": "确认导入这些记忆条目到当前账号？"},
{"id": "deleteMemoryQuarantine", "label": "删除迁移隔离记录", "group": "记忆", "fields": [{"k": "quarantineId", "label": "隔离记录 ID", "req": true}], "confirm": "确认删除该迁移隔离记录？已导入记忆不受影响。"},
{"id": "listUnassignedMemory", "label": "无归属历史记忆与隔离区", "group": "记忆", "fields": [{"k": "limit", "label": "条数", "type": "number", "def": "50"}, {"k": "offset", "label": "偏移", "type": "number", "def": "0"}]},
{"id": "deleteUnassignedMemory", "label": "删除无归属历史记忆", "group": "记忆", "fields": [{"k": "entryId", "label": "记忆条目 ID", "req": true}], "confirm": "确认删除该无归属历史记忆？"}
];

export const F_CONNECT_ACTIONS: OrgAction[] = [
{"id": "registerLocalWeight", "label": "登记本地权重文件", "group": "本地模型", "fields": [{"k": "body.path", "label": "权重文件本机路径", "req": true}, {"k": "body.space_id", "label": "空间 ID（可选）"}]},
{"id": "listOfflineLocalModels", "label": "本地模型后端可用性", "group": "本地模型"},
{"id": "generateOfflineLocal", "label": "本地模型问答", "group": "本地模型", "fields": [{"k": "body.prompt", "label": "问题", "type": "textarea", "req": true}, {"k": "body.backend", "label": "后端（llama_cpp/ollama，空=自动）"}, {"k": "body.max_tokens", "label": "最多生成 token", "type": "number", "def": "128"}]},
{"id": "probeOffline", "label": "立即探测联网/离线状态", "group": "本地模型"}
];

export const F_TASK_ACTIONS: OrgAction[] = [
{"id": "startBriefingBroadcast", "label": "开始简报播报", "group": "简报雷达"},
{"id": "listBriefingPending", "label": "待播报简报", "group": "简报雷达"},
{"id": "stopBriefingBroadcast", "label": "停止简报播报", "group": "简报雷达"},
{"id": "getBriefingAudio", "label": "取简报音频段", "group": "简报雷达", "fields": [{"k": "broadcastId", "label": "播报 ID", "req": true}, {"k": "index", "label": "音频段序号", "type": "number", "req": true, "def": "0"}]},
{"id": "markBriefingPlayed", "label": "标记简报已播", "group": "简报雷达", "fields": [{"k": "broadcastId", "label": "播报 ID", "req": true}]},
{"id": "listRadarFindings", "label": "雷达发现列表", "group": "简报雷达", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}, {"k": "limit", "label": "条数", "type": "number", "def": "50"}]},
{"id": "scanRadar", "label": "立即扫描雷达信号", "group": "简报雷达"},
{"id": "ingestRadarSignal", "label": "录入雷达信号", "group": "简报雷达", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.kind", "label": "信号类型", "req": true}, {"k": "body.label", "label": "信号名", "req": true}, {"k": "body.values", "label": "数值 JSON 数组", "type": "json"}, {"k": "body.intervals", "label": "区间 JSON 数组", "type": "json"}, {"k": "body.file_path", "label": "文件路径（可选）"}, {"k": "body.favorable", "label": "有利方向", "type": "select", "def": "down", "options": ["down", "up"]}]},
{"id": "listSchedulerDeadLetters", "label": "调度死信列表", "group": "任务台账", "fields": [{"k": "limit", "label": "条数", "type": "number", "def": "100"}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "redriveSchedulerDeadLetter", "label": "重投调度死信", "group": "任务台账", "fields": [{"k": "jobId", "label": "作业 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}], "confirm": "确认重投该死信作业？"},
{"id": "listSchedulerJobs", "label": "调度作业列表", "group": "任务台账", "fields": [{"k": "status", "label": "状态（可选）"}, {"k": "limit", "label": "条数", "type": "number", "def": "100"}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "getSchedulerJob", "label": "调度作业详情", "group": "任务台账", "fields": [{"k": "jobId", "label": "作业 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "cancelSchedulerJob", "label": "取消调度作业", "group": "任务台账", "fields": [{"k": "jobId", "label": "作业 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}], "confirm": "确认取消该调度作业？"},
{"id": "getSchedulerStats", "label": "调度统计", "group": "任务台账", "fields": [{"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "migrateTaskLedger", "label": "迁移任务台账", "group": "任务台账", "fields": [{"k": "body.force", "label": "源未变也重跑", "type": "checkbox"}], "confirm": "确认执行任务台账迁移？同源重复迁移后端幂等处理。"},
{"id": "rollbackTaskLedger", "label": "回滚任务台账迁移", "group": "任务台账", "fields": [{"k": "body.migration_id", "label": "迁移 ID", "req": true}], "confirm": "确认回滚该次台账迁移？导入的台账行将被删除，源文件不受影响。"},
{"id": "setTaskPriorityF", "label": "改任务优先级", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.priority", "label": "优先级", "type": "select", "req": true, "def": "medium", "options": ["critical", "high", "medium", "low"]}]},
{"id": "reviewTaskF", "label": "提交任务审查票", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.votes", "label": "审查票 JSON 数组（reviewer_id/passed/reason）", "type": "json", "req": true}]},
{"id": "assignTaskReviewer", "label": "自动指派任务审查者", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "listTaskRunsF", "label": "任务执行记录", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "limit", "label": "条数", "type": "number", "def": "50"}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "listTaskStepsF", "label": "任务子步骤", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "createSubtaskF", "label": "新增子任务", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.name", "label": "子任务名", "req": true}, {"k": "body.description", "label": "说明", "type": "textarea"}, {"k": "body.status", "label": "状态", "type": "select", "def": "pending", "options": ["pending_assignment", "pending", "running", "reviewing", "completed", "failed", "cancelled"]}, {"k": "body.assignee_type", "label": "负责人类型", "def": "none"}, {"k": "body.assignee_id", "label": "负责人 ID"}, {"k": "body.assignee_name", "label": "负责人名"}]},
{"id": "deleteSubtaskF", "label": "删除子任务", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "stepKey", "label": "子步骤 key", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}], "confirm": "确认删除该子任务？"},
{"id": "updateSubtaskF", "label": "改子任务", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "stepKey", "label": "子步骤 key", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.name", "label": "新名"}, {"k": "body.description", "label": "新说明", "type": "textarea"}, {"k": "body.status", "label": "新状态", "type": "select", "options": ["pending_assignment", "pending", "running", "reviewing", "completed", "failed", "cancelled"]}, {"k": "body.assignee_type", "label": "负责人类型"}, {"k": "body.assignee_id", "label": "负责人 ID"}, {"k": "body.assignee_name", "label": "负责人名"}]},
{"id": "takeoverTaskF", "label": "人工接管任务", "group": "任务台账", "fields": [{"k": "taskId", "label": "任务 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.reason", "label": "接管原因"}], "confirm": "确认人工接管该任务？自动重试将停用。"}
];

export const F_SKILLS_ACTIONS: OrgAction[] = [
{"id": "listExternalPlugins", "label": "外部插件列表", "group": "工具MCP", "fields": [{"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "installExternalPlugin", "label": "安装外部插件包", "group": "工具MCP", "fields": [{"k": "body.source_dir", "label": "插件包本机目录（绝对路径）", "req": true}, {"k": "body.space_id", "label": "目标空间 ID（可选）"}], "confirm": "确认从该本机目录安装外部插件？安装不执行插件代码。"},
{"id": "deleteExternalPlugin", "label": "卸载外部插件", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}], "confirm": "确认卸载该外部插件？插件包目录与登记将被删除。"},
{"id": "getExternalPlugin", "label": "外部插件详情", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "approveExternalPlugin", "label": "批准外部插件运行", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.network", "label": "同时批准联网", "type": "checkbox"}], "confirm": "确认批准该外部插件首次运行？"},
{"id": "executeExternalPlugin", "label": "执行外部插件工具", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.tool", "label": "工具名", "req": true}, {"k": "body.params", "label": "参数 JSON", "type": "json"}, {"k": "body.agent_id", "label": "绑定员工 ID（插件需保险库凭证时必填）"}], "confirm": "确认执行该外部插件工具？后端沙箱与审批门照常裁定。"},
{"id": "registerExternalPlugin", "label": "注册外部插件工具", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}, {"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}]},
{"id": "callMcpInternal", "label": "调用 MCP 内部只读工具", "group": "工具MCP", "fields": [{"k": "body.tool", "label": "工具名", "req": true}, {"k": "body.arguments", "label": "参数 JSON", "type": "json"}, {"k": "body.agent_id", "label": "员工 ID（可选）"}, {"k": "body.space_id", "label": "空间 ID（可选）"}, {"k": "body.bot_id", "label": "归属员工 ID（可选）"}]},
{"id": "callMcpServer", "label": "调用 MCP 服务工具", "group": "工具MCP", "fields": [{"k": "name", "label": "MCP 服务名", "req": true}, {"k": "body.tool", "label": "工具名", "req": true}, {"k": "body.arguments", "label": "参数 JSON", "type": "json"}, {"k": "body.approval_id", "label": "审批单号（写类批准后回填）"}, {"k": "body.agent_id", "label": "员工 ID（可选）"}, {"k": "body.space_id", "label": "空间 ID（可选）"}, {"k": "body.bot_id", "label": "归属员工 ID（可选）"}], "confirm": "确认调用该 MCP 工具？写类调用会先建待批单，不会直接执行。"},
{"id": "getMcpManifest", "label": "MCP 服务工具清单", "group": "工具MCP", "fields": [{"k": "name", "label": "MCP 服务名", "req": true}]},
{"id": "translatePluginText", "label": "翻译文本", "group": "工具MCP", "fields": [{"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}, {"k": "body.text", "label": "待翻译文本", "type": "textarea", "req": true}, {"k": "body.target_language", "label": "目标语种（如 zh-CN/en/ja）", "req": true}, {"k": "body.source_language", "label": "源语种（空=自动检测）"}]},
{"id": "activatePlugin", "label": "激活插件", "group": "工具MCP", "fields": [{"k": "pluginId", "label": "插件 ID", "req": true}], "confirm": "确认激活该插件？"}
];

