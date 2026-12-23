// iface338 I cluster action catalogs (2026-12-23): upgrade/license,
// backup/restore, notifications, code graph (settings); teach
// recordings/drafts + external requests (work page); company office
// (org page). Entries render through the shared ActionPanel
// (org-stage-island); every action dispatches via the host bridge to
// a JarvisAdapter method that calls the real backend endpoint.
// Demo mode never renders these panels (host bridge absent /
// live=false), so no fake entry is shown. Workbench shape unchanged.
import type { OrgAction } from "./org-stage-island";

export const I_SETTINGS_ACTIONS: OrgAction[] = [
{"id": "getLicenseStatusI", "label": "授权状态", "group": "升级许可"},
{"id": "verifyLicenseI", "label": "校验许可证载荷", "group": "升级许可", "fields": [{"k": "body", "label": "许可证载荷 JSON", "type": "json", "req": true}]},
{"id": "applyUpgradeI", "label": "执行升级", "group": "升级许可", "fields": [{"k": "body.version", "label": "目标版本（空=最新）"}, {"k": "body.mode", "label": "升级模式（可选）"}, {"k": "body.confirm", "label": "确认执行升级", "type": "checkbox"}], "confirm": "确认执行升级？未勾选确认时后端只做预检不落盘。"},
{"id": "checkUpgradeI", "label": "检查可用升级", "group": "升级许可"},
{"id": "rollbackUpgradeI", "label": "回滚升级", "group": "升级许可", "fields": [{"k": "body.backup_id", "label": "回滚备份 ID（空=最近）"}, {"k": "body.confirm", "label": "确认回滚", "type": "checkbox"}], "confirm": "确认回滚到升级前版本？未勾选确认时后端不执行。"},
{"id": "getUpgradeStatusI", "label": "升级状态", "group": "升级许可"},
{"id": "drillBackupI", "label": "备份恢复演练", "group": "备份恢复", "confirm": "确认跑一次备份恢复演练？演练在隔离区验证，不覆盖现数据。"},
{"id": "listBackupsI", "label": "备份列表", "group": "备份恢复"},
{"id": "restoreBackupI", "label": "恢复指定备份", "group": "备份恢复", "fields": [{"k": "backupId", "label": "备份 ID", "req": true}], "confirm": "确认恢复该备份？当前数据将被备份内容覆盖，后端裁定执行。"},
{"id": "restoreLatestBackupI", "label": "恢复最近备份", "group": "备份恢复", "confirm": "确认恢复最近一份备份？当前数据将被覆盖，后端裁定执行。"},
{"id": "runBackupNowI", "label": "立即备份", "group": "备份恢复"},
{"id": "getBackupStatusI", "label": "备份状态", "group": "备份恢复"},
{"id": "listNotificationsI", "label": "通知列表", "group": "通知", "fields": [{"k": "onlyUnacked", "label": "只看未确认", "type": "checkbox"}]},
{"id": "createNotificationI", "label": "新建通知", "group": "通知", "fields": [{"k": "body.kind", "label": "类型"}, {"k": "body.title", "label": "标题"}, {"k": "body.body", "label": "正文", "type": "textarea"}]},
{"id": "ackAllNotificationsI", "label": "全部通知已确认", "group": "通知"},
{"id": "deleteNotificationI", "label": "删除通知", "group": "通知", "fields": [{"k": "noticeId", "label": "通知 ID", "req": true}], "confirm": "确认删除该通知？"},
{"id": "ackNotificationI", "label": "确认单条通知", "group": "通知", "fields": [{"k": "noticeId", "label": "通知 ID", "req": true}]},
{"id": "buildCodeGraphI", "label": "构建代码图谱", "group": "代码图谱", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.root", "label": "代码根目录（本机路径）", "req": true}], "confirm": "确认对该目录构建代码图谱？只读扫描，不改代码。"},
{"id": "codeGraphCallersI", "label": "查概念调用方", "group": "代码图谱", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}, {"k": "concept", "label": "概念/符号名", "req": true}]},
{"id": "codeGraphExplainI", "label": "解释概念关系", "group": "代码图谱", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}, {"k": "concept", "label": "概念/符号名", "req": true}]},
{"id": "codeGraphStatusI", "label": "代码图谱状态", "group": "代码图谱", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}]}
];

export const I_TASK_ACTIONS: OrgAction[] = [
{"id": "getTeachDraftI", "label": "示教草案详情", "group": "示教", "fields": [{"k": "draftId", "label": "草案 ID", "req": true}]},
{"id": "updateTeachDraftI", "label": "改示教草案", "group": "示教", "fields": [{"k": "draftId", "label": "草案 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.correction_note", "label": "订正说明", "type": "textarea"}, {"k": "body.steps", "label": "步骤 JSON 数组", "type": "json"}]},
{"id": "startTeachRecordingI", "label": "开始示教录制", "group": "示教", "fields": [{"k": "body.name", "label": "录制名"}, {"k": "body.note", "label": "说明", "type": "textarea"}]},
{"id": "getTeachRecordingI", "label": "示教录制详情", "group": "示教", "fields": [{"k": "sessionId", "label": "录制会话 ID", "req": true}]},
{"id": "addTeachRecordingEventI", "label": "录入示教事件", "group": "示教", "fields": [{"k": "sessionId", "label": "录制会话 ID", "req": true}, {"k": "body.kind", "label": "事件类型", "req": true}, {"k": "body.params", "label": "事件参数 JSON", "type": "json"}, {"k": "body.ts", "label": "时间戳（可选）", "type": "number"}]},
{"id": "stopTeachRecordingI", "label": "停止示教录制", "group": "示教", "fields": [{"k": "sessionId", "label": "录制会话 ID", "req": true}, {"k": "body.name", "label": "成稿名（可选）"}], "confirm": "确认停止录制并生成示教草案？"},
{"id": "listExternalRequestsI", "label": "对外请求列表", "group": "对外请求", "fields": [{"k": "spaceId", "label": "空间 ID", "req": true}]},
{"id": "updateExternalProfileI", "label": "更新对外资料", "group": "对外请求", "fields": [{"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.name", "label": "对外名"}, {"k": "body.catalog", "label": "目录 JSON 数组", "type": "json"}, {"k": "body.floor_margin", "label": "最低毛利（如 0.25）"}, {"k": "body.followup_days", "label": "跟进天数", "type": "number"}, {"k": "body.draft_template", "label": "草稿模板", "type": "textarea"}, {"k": "body.pricing_adapter", "label": "定价适配器（可选）"}]},
{"id": "getExternalRequestI", "label": "对外请求详情", "group": "对外请求", "fields": [{"k": "requestId", "label": "请求 ID", "req": true}, {"k": "spaceId", "label": "空间 ID", "req": true}]},
{"id": "followupExternalRequestI", "label": "安排对外跟进", "group": "对外请求", "fields": [{"k": "requestId", "label": "请求 ID", "req": true}, {"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.due_in_days", "label": "几天后跟进", "type": "number", "def": "3"}]},
{"id": "priceExternalRequestI", "label": "给对外请求定价", "group": "对外请求", "fields": [{"k": "requestId", "label": "请求 ID", "req": true}, {"k": "body.space_id", "label": "空间 ID", "req": true}, {"k": "body.sku", "label": "SKU", "req": true}, {"k": "body.unit_price", "label": "单价", "req": true}]}
];

export const I_ORG_ACTIONS: OrgAction[] = [
{"id": "getCompanyOfficeI", "label": "空间办公室", "group": "空间办公室", "fields": [{"k": "companyId", "label": "选择空间", "type": "space", "req": true}]},
{"id": "copyOfficeTemplateI", "label": "复制办公室模板", "group": "空间办公室", "fields": [{"k": "companyId", "label": "选择空间", "type": "space", "req": true}, {"k": "body.source_company_id", "label": "选择空间", "type": "space", "req": true}], "confirm": "确认把来源空间的办公室模板复制到目标空间？"},
{"id": "ensureCompanyOfficeI", "label": "确保办公室已建", "group": "空间办公室", "fields": [{"k": "companyId", "label": "选择空间", "type": "space", "req": true}]},
{"id": "updateOfficeLayoutI", "label": "更新办公室布局", "group": "空间办公室", "fields": [{"k": "companyId", "label": "选择空间", "type": "space", "req": true}, {"k": "body.expected_version", "label": "期望版本号", "type": "number", "req": true}, {"k": "body.layout", "label": "布局 JSON", "type": "json"}, {"k": "body.template", "label": "模板名（可选）"}], "confirm": "确认更新该空间办公室布局？版本不符后端会拒绝。"},
{"id": "listOfficeTemplatesI", "label": "办公室模板列表", "group": "空间办公室"}
];
