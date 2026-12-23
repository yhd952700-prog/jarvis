// iface338 G cluster action catalogs (2026-12-23): skills library,
// approval center, right-zone computer. Entries render through the
// shared ActionPanel (org-stage-island); every action dispatches via
// the host bridge to a JarvisAdapter method that calls the real
// backend endpoint. Demo mode never renders these panels (host bridge
// absent / live=false), so no fake entry is shown. Workbench shape
// unchanged. Stock already-wired rows of the cluster are not repeated
// here (no duplicate entry).
import type { OrgAction } from "./org-stage-island";

export const G_SKILLS_ACTIONS: OrgAction[] = [
{"id": "inspectSkillPackage", "label": "安装前预览技能包", "group": "技能库", "fields": [{"k": "file", "label": "技能包文件（.zip/.md/.json）", "type": "file", "req": true}]},
{"id": "installLocalSkill", "label": "从本机路径安装技能", "group": "技能库", "fields": [{"k": "body.path", "label": "本机路径（目录/.zip/.md/.json）", "req": true}], "confirm": "确认从该本机路径安装技能？装后默认未启用。"},
{"id": "importSkillSharePackage", "label": "导入签名分享包", "group": "技能库", "fields": [{"k": "file", "label": "分享包 .zip", "type": "file", "req": true}, {"k": "spaceId", "label": "目标空间 ID", "req": true}, {"k": "trustedFingerprint", "label": "受信签名者指纹（可选）"}, {"k": "confirmPermissions", "label": "已确认分享包声明的权限", "type": "checkbox"}], "confirm": "确认验签导入该分享包？装后仍未启用，脚本首跑仍需单独授权。"},
{"id": "exportSkillSharePackage", "label": "导出签名分享包", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}, {"k": "spaceId", "label": "绑定空间 ID", "req": true}]},
{"id": "upgradeSkillPackage", "label": "升级技能包", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}, {"k": "file", "label": "新版技能包（.zip/.md/.json）", "type": "file", "req": true}, {"k": "confirmPermissions", "label": "已确认新版声明的权限", "type": "checkbox"}], "confirm": "确认用新包覆盖该技能？包哈希变化后，记住的运行授权自动失效。"},
{"id": "listSkillFiles", "label": "技能包文件清单", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}]},
{"id": "rateSkill", "label": "给技能评分", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}, {"k": "body.stars", "label": "星级（1-5）", "type": "number", "req": true, "def": "5"}, {"k": "body.comment", "label": "评价"}]},
{"id": "runSkillEntrypoint", "label": "运行技能入口", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}, {"k": "body.entrypoint", "label": "入口 ID", "req": true}, {"k": "body.params", "label": "参数 JSON", "type": "json"}, {"k": "body.employee", "label": "归属员工（可选）"}], "confirm": "确认运行该技能入口？未授权时后端只建待批单，不直接执行。"},
{"id": "getSkillRun", "label": "技能运行记录", "group": "技能库", "fields": [{"k": "runId", "label": "运行记录 ID", "req": true}]},
{"id": "listSkillApprovals", "label": "技能运行授权清单", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}]},
{"id": "approveSkillRunApproval", "label": "批准技能运行申请", "group": "技能库", "fields": [{"k": "approvalId", "label": "申请 ID", "req": true}, {"k": "body.mode", "label": "放行方式", "type": "select", "req": true, "def": "once", "options": ["once", "always"]}], "confirm": "确认批准该技能运行申请？always 会记住授权 90 天。"},
{"id": "rejectSkillRunApproval", "label": "拒绝技能运行申请", "group": "技能库", "fields": [{"k": "approvalId", "label": "申请 ID", "req": true}], "confirm": "确认拒绝该技能运行申请？"},
{"id": "deleteSkillApproval", "label": "清除一条记住的技能授权", "group": "技能库", "fields": [{"k": "approvalId", "label": "授权 ID", "req": true}], "confirm": "确认清除该记住的授权？之后该入口再次运行需重新确认。"},
{"id": "deleteSkillApprovals", "label": "清除技能全部记住的授权", "group": "技能库", "fields": [{"k": "skillId", "label": "技能 ID", "req": true}], "confirm": "确认清掉该技能全部记住的授权？"}
];

export const G_TASK_ACTIONS: OrgAction[] = [
{"id": "createApprovalCard", "label": "建危险动作确认卡", "group": "审批中心", "fields": [{"k": "body.title", "label": "标题", "req": true}, {"k": "body.action_text", "label": "动作原文", "type": "textarea", "req": true}, {"k": "body.targets", "label": "目标清单（每行一项，须逐项真实目标）", "type": "list", "req": true}, {"k": "body.risk_note", "label": "风险说明", "type": "textarea"}, {"k": "body.impact", "label": "影响范围", "type": "textarea"}, {"k": "body.consequence", "label": "后果说明", "type": "textarea"}, {"k": "body.proposer", "label": "提议者", "def": "jarvis"}, {"k": "body.source", "label": "动作来源", "type": "select", "req": true, "def": "user_said", "options": ["user_said"]}], "confirm": "确认建这张确认卡？30 分钟过期，超时默认拒绝，建卡不执行动作。"},
{"id": "approveApprovalCard", "label": "批准审批卡", "group": "审批中心", "fields": [{"k": "approvalId", "label": "审批 ID", "req": true}, {"k": "body.comment", "label": "批注"}], "confirm": "确认批准该审批？批准后后端按原动作执行。"},
{"id": "rejectApprovalCard", "label": "拒绝审批卡", "group": "审批中心", "fields": [{"k": "approvalId", "label": "审批 ID", "req": true}, {"k": "body.comment", "label": "批注"}], "confirm": "确认拒绝该审批？"},
{"id": "allowAlwaysApproval", "label": "批准并记住同类（常驻规则）", "group": "审批中心", "fields": [{"k": "approvalId", "label": "审批 ID", "req": true}, {"k": "body.comment", "label": "批注"}], "confirm": "确认批准并建常驻规则？之后同指纹同类动作可被规则自动批准，保留边界操作后端仍拒绝。"},
{"id": "listApprovalRules", "label": "常驻允许规则清单", "group": "审批中心"},
{"id": "deleteApprovalRule", "label": "撤销常驻允许规则", "group": "审批中心", "fields": [{"k": "ruleId", "label": "规则 ID", "req": true}], "confirm": "确认撤销该常驻规则？"},
{"id": "applyApprovalRules", "label": "用常驻规则处理待批单", "group": "审批中心", "fields": [{"k": "body.comment", "label": "批注"}], "confirm": "确认立即用常驻规则匹配全部待批单？命中的会被批准。"},
{"id": "listGateApprovals", "label": "闸门待批单清单", "group": "审批中心"},
{"id": "getGateApproval", "label": "闸门待批单详情", "group": "审批中心", "fields": [{"k": "approvalId", "label": "闸门审批 ID（apr_*）", "req": true}]},
{"id": "approveGateApproval", "label": "批准闸门待批单", "group": "审批中心", "fields": [{"k": "approvalId", "label": "闸门审批 ID（apr_*）", "req": true}, {"k": "body.reason", "label": "理由"}], "confirm": "确认批准该闸门待批单？"},
{"id": "rejectGateApproval", "label": "拒绝闸门待批单", "group": "审批中心", "fields": [{"k": "approvalId", "label": "闸门审批 ID（apr_*）", "req": true}, {"k": "body.reason", "label": "理由"}], "confirm": "确认拒绝该闸门待批单？"}
];

export const G_COMPUTER_ACTIONS: OrgAction[] = [
{"id": "getBotBrowser", "label": "员工浏览器状态", "group": "右区电脑", "fields": [{"k": "botKey", "label": "员工标识", "req": true}]},
{"id": "getBotTerminalSession", "label": "终端会话状态", "group": "右区电脑", "fields": [{"k": "botKey", "label": "员工标识", "req": true}, {"k": "sessionId", "label": "终端会话 ID", "req": true}]},
{"id": "runDesktopSessionAction", "label": "桌面会话动作", "group": "右区电脑", "fields": [{"k": "sessionId", "label": "桌面会话 ID", "req": true}, {"k": "body.kind", "label": "动作类型", "req": true}, {"k": "body.params", "label": "动作参数 JSON", "type": "json"}, {"k": "body.approval_id", "label": "审批单号（写类批准后回填）"}], "confirm": "确认在该桌面会话执行此动作？后端审批门照常裁定。"},
{"id": "getDesktopSessionAudit", "label": "桌面会话审计", "group": "右区电脑", "fields": [{"k": "sessionId", "label": "桌面会话 ID", "req": true}]}
];
