// iface338 H cluster action catalogs (2026-12-23): plans/goals,
// projects, evidence (task island) and global permission policy,
// chat extensions, inbox sync (settings island). Entries render
// through the shared ActionPanel (org-stage-island); every action
// dispatches via the host bridge to a JarvisAdapter method that
// calls the real backend endpoint. Demo mode never renders these
// panels (live=false / bridge absent), so no fake entry is shown.
// Workbench shape unchanged.
import type { OrgAction } from "./org-stage-island";

export const H_TASK_ACTIONS: OrgAction[] = [
{"id": "createPlanH", "label": "新建计划", "group": "计划目标", "fields": [{"k": "body.title", "label": "计划标题", "req": true}, {"k": "body.goal", "label": "计划目标", "type": "textarea", "req": true}, {"k": "body.steps", "label": "步骤 JSON 数组（每步含 title 等）", "type": "json", "req": true}, {"k": "body.bot_id", "label": "派给员工 ID/名字（可选）"}]},
{"id": "listPlansH", "label": "计划列表", "group": "计划目标", "fields": [{"k": "status", "label": "状态（可选）"}, {"k": "limit", "label": "条数", "type": "number", "def": "100"}, {"k": "offset", "label": "偏移", "type": "number", "def": "0"}]},
{"id": "getPlanH", "label": "计划详情", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}]},
{"id": "submitPlanH", "label": "提交计划审批", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}], "confirm": "确认把该草稿计划提交审批？"},
{"id": "approvePlanH", "label": "批准计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}, {"k": "body.comment", "label": "批准意见（可选）"}], "confirm": "确认批准该计划？批准后可开始执行。"},
{"id": "rejectPlanH", "label": "驳回计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}, {"k": "body.comment", "label": "驳回意见（可选）"}], "confirm": "确认驳回该计划？"},
{"id": "amendPlanH", "label": "修改计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}, {"k": "body.title", "label": "新标题（可选）"}, {"k": "body.goal", "label": "新目标（可选）", "type": "textarea"}, {"k": "body.steps", "label": "新步骤 JSON 数组（可选）", "type": "json"}, {"k": "body.bot_id", "label": "改派员工 ID/名字（可选）"}]},
{"id": "startPlanH", "label": "开始执行计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}], "confirm": "确认开始执行该已批准计划？"},
{"id": "setPlanStepStatusH", "label": "改计划步骤状态", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}, {"k": "stepN", "label": "步骤序号", "type": "number", "req": true}, {"k": "body.status", "label": "步骤状态", "type": "select", "req": true, "def": "running", "options": ["pending", "running", "done", "failed", "skipped", "cancelled"]}, {"k": "body.note", "label": "备注（可选）"}]},
{"id": "completePlanH", "label": "完成计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}], "confirm": "确认把该执行中计划标记完成？"},
{"id": "cancelPlanH", "label": "叫停计划", "group": "计划目标", "fields": [{"k": "planId", "label": "计划 ID", "req": true}, {"k": "body.reason", "label": "叫停原因（可选）"}], "confirm": "确认叫停该执行中计划？后端会出叫停报告，回滚不擅自执行。"},
{"id": "listGoalsH", "label": "目标列表", "group": "计划目标"},
{"id": "createGoalH", "label": "新建并执行目标", "group": "计划目标", "fields": [{"k": "body.natural_language", "label": "目标描述", "type": "textarea", "req": true}, {"k": "body.scope", "label": "执行范围", "type": "select", "def": "L1", "options": ["L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7"]}, {"k": "body.plan_mode", "label": "计划模式", "type": "select", "def": "auto", "options": ["auto", "manual"]}, {"k": "body.project_id", "label": "归属项目 ID（可选，须已存在）"}, {"k": "body.employee_name", "label": "指名员工（可选）"}, {"k": "body.priority", "label": "优先级", "type": "select", "options": ["critical", "high", "medium", "low"]}, {"k": "body.background", "label": "后台执行（立即返回，可叫停）", "type": "checkbox"}], "confirm": "确认新建并执行该目标？后端审批与权限门照常裁定。"},
{"id": "getGoalH", "label": "目标详情", "group": "计划目标", "fields": [{"k": "goalId", "label": "目标 ID", "req": true}]},
{"id": "replanGoalH", "label": "目标重新规划", "group": "计划目标", "fields": [{"k": "goalId", "label": "目标 ID", "req": true}], "confirm": "确认让该目标重新规划？"},
{"id": "stopGoalH", "label": "停止目标", "group": "计划目标", "fields": [{"k": "goalId", "label": "目标 ID", "req": true}], "confirm": "确认停止该目标？"},
{"id": "createProjectH", "label": "新建项目", "group": "项目", "fields": [{"k": "body.name", "label": "项目名称", "req": true}, {"k": "body.description", "label": "项目描述（可选）", "type": "textarea"}]},
{"id": "listProjectsH", "label": "项目列表", "group": "项目", "fields": [{"k": "includeArchived", "label": "包含已归档", "type": "checkbox"}, {"k": "viewAccount", "label": "按成员账号视角过滤（可选）"}]},
{"id": "getProjectH", "label": "项目详情", "group": "项目", "fields": [{"k": "projectId", "label": "项目 ID", "req": true}]},
{"id": "archiveProjectH", "label": "归档项目", "group": "项目", "fields": [{"k": "projectId", "label": "项目 ID", "req": true}], "confirm": "确认归档该项目？只是从默认列表隐藏，可恢复。"},
{"id": "restoreProjectH", "label": "恢复归档项目", "group": "项目", "fields": [{"k": "projectId", "label": "项目 ID", "req": true}]},
{"id": "deleteProjectH", "label": "删除项目", "group": "项目", "fields": [{"k": "projectId", "label": "项目 ID", "req": true}, {"k": "force", "label": "目标仍关联也强制删除", "type": "checkbox"}], "confirm": "确认删除该项目？其下目标的项目归属会被清理。"},
{"id": "getEvidenceStatusH", "label": "证据链状态", "group": "证据验证", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}]},
{"id": "listEvidenceRunsH", "label": "证据记录列表", "group": "证据验证", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}, {"k": "taskId", "label": "任务 ID（可选）"}, {"k": "sessionId", "label": "会话 ID（可选）"}, {"k": "limit", "label": "条数", "type": "number", "def": "50"}]},
{"id": "getEvidenceRunH", "label": "证据记录详情", "group": "证据验证", "fields": [{"k": "runId", "label": "证据记录 ID", "req": true}, {"k": "spaceId", "label": "空间 ID", "req": true}]},
{"id": "createEvidenceRunH", "label": "落一轮证据记录", "group": "证据验证", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.question", "label": "问题/结论", "type": "textarea", "req": true}, {"k": "body.claims", "label": "结论与来源 JSON 数组", "type": "json"}, {"k": "body.task_id", "label": "任务 ID（可选）"}, {"k": "body.session_id", "label": "会话 ID（可选）"}]},
{"id": "runEvidenceResearchH", "label": "真研究并落证据", "group": "证据验证", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.question", "label": "研究问题", "type": "textarea", "req": true}, {"k": "body.claims", "label": "待核结论 JSON 数组（可选）", "type": "json"}, {"k": "body.max_results", "label": "最多结果数", "type": "number", "def": "6"}, {"k": "body.include_scholarly", "label": "含学术来源", "type": "checkbox"}, {"k": "body.deep_read_top", "label": "深读前几条", "type": "number", "def": "3"}], "confirm": "确认发起真研究？失败会诚实降级，不编来源。"}
];

export const H_SETTINGS_ACTIONS: OrgAction[] = [
{"id": "getPolicyEnforcementH", "label": "内核拦截配置", "group": "全局权限策略"},
{"id": "getAuthorityModeH", "label": "当前运行模式", "group": "全局权限策略"},
{"id": "setAuthorityModeH", "label": "切换运行模式", "group": "全局权限策略", "fields": [{"k": "body.mode", "label": "模式", "type": "select", "req": true, "def": "standard", "options": ["standard", "full"]}, {"k": "body.reason", "label": "切换理由（记入审计）"}, {"k": "body.confirm", "label": "我确认开启全权会放开高风险逐次确认", "type": "checkbox"}], "confirm": "确认切换运行模式？收回立即生效，开启全权重启后生效且须机主二次确认。"},
{"id": "getHostCommandConfirmationH", "label": "危险命令确认开关状态", "group": "全局权限策略"},
{"id": "setHostCommandConfirmationH", "label": "开关危险命令确认", "group": "全局权限策略", "fields": [{"k": "body.enabled", "label": "执行前确认", "type": "checkbox"}, {"k": "body.reason", "label": "关闭/恢复理由（记入审计）"}], "confirm": "确认修改危险命令确认开关？关闭后危险命令不再逐次询问。"},
{"id": "presaveChatH", "label": "即时保存一条用户消息", "group": "聊天扩展", "fields": [{"k": "body.message", "label": "用户消息", "type": "textarea", "req": true}, {"k": "body.session_id", "label": "会话 ID（可选）"}, {"k": "body.client_request_id", "label": "客户端请求 ID（可选，幂等）"}, {"k": "spaceId", "label": "空间 ID（可选）"}]},
{"id": "retractPresaveChatH", "label": "撤回未认领的即时保存", "group": "聊天扩展", "fields": [{"k": "body.session_id", "label": "会话 ID（可选）"}, {"k": "body.client_request_id", "label": "客户端请求 ID", "req": true}], "confirm": "确认撤回该条尚未认领的即时保存？已完成轮次不动。"},
{"id": "getChatStatsH", "label": "会话统计", "group": "聊天扩展", "fields": [{"k": "sessionId", "label": "会话 ID（可选）"}]},
{"id": "openViewByChatH", "label": "用一句话打开页面", "group": "聊天扩展", "fields": [{"k": "body.text", "label": "要打开什么（如：打开设置）", "req": true}]},
{"id": "syncInboxGmailH", "label": "同步 Gmail 到收件箱", "group": "收件箱", "fields": [{"k": "spaceId", "label": "空间 ID（可选，后端裁定可见性）"}], "confirm": "确认手动同步一次 Gmail？未接通时后端如实返回未连接，不编条目。"}
];
