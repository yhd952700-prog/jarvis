import json
P='console/theme/jarvis-i18n.js'
s=open(P,encoding='utf-8').read()
entries=[
("全部类型","All kinds"),
("关键词","Keyword"),
("决定于","Decided at"),
("剩余时间最短优先","Soonest expiry first"),
("原因模板","Reason template"),
("备注（仅本机）","Note (this device only)"),
("审批备注","Approval note"),
("审批排序","Approval sorting"),
("审批筛选与排序","Filter and sort approvals"),
("审批详情","Approval details"),
("审计记录","Audit trail"),
("已到每月上限","Monthly cap reached"),
("按 Bot 查本月花费上限：到上限或到 80% 预警线即示警。点一次查一次，只查待批审批关联的 Bot。","Check each Bot's monthly spending cap: warns at the cap or the 80% warning line. One click checks once, only for Bots linked to pending approvals."),
("排序","Sort"),
("接近上限（已到 80% 预警线）","Near the cap (80% warning line reached)"),
("新建规则","New rule"),
("新建规则没有后端端点：要立新规则，请在待批卡上点「以后都允许」。","No backend endpoint for creating rules: to make a new rule, click \u201cAllow always\u201d on a pending card."),
("暂无审计记录。","No audit records."),
("暂无步骤。","No steps."),
("服务端顺序","Server order"),
("未到上限","Under the cap"),
("未接入：后端暂无审批附件字段","Not connected: the backend has no approval-attachment field"),
("未接入：后端暂无新建自动批准规则端点，请在待批卡上点“以后都允许”立规则","Not connected: the backend has no create-auto-approval-rule endpoint; click \u201cAllow always\u201d on a pending card to make a rule"),
("未设每月上限","No monthly cap set"),
("标题或描述里的词","A word from the title or description"),
("检查额度","Check caps"),
("模板已保存（仅本机）。","Template saved (this device only)."),
("步骤","Steps"),
("没有待批审批关联的 Bot，无额度可查。","No Bot is linked to a pending approval, so there is no cap to check."),
("没有符合筛选的待批请求。","No pending requests match the filter."),
("状态：","Status:"),
("由","By"),
("筛选与排序只在本机进行，不改后端顺序。","Filtering and sorting happen on this device only; the backend order is unchanged."),
("筛选关键词","Filter keyword"),
("筛选类型","Filter by kind"),
("给这项审批写一句备注，只保存在本机…","Write a note for this approval; saved on this device only\u2026"),
("详情加载失败，请稍后再试。","Failed to load details. Please try again later."),
("运行：","Run:"),
("选择模板…","Choose a template\u2026"),
("附件","Attachments"),
("额度已查（显式检查；已到上限时后端会发一条到上限通知）。","Caps checked (explicit check; the backend sends a cap-reached notice when a cap is reached)."),
("额度提醒","Cap reminders"),
("风险优先","Highest risk first"),
("，已用",", used"),
("，本月已花",", spent this month"),
("（上限","(Cap"),
]
anchor='    "删除未成功，请稍后再试。": "Delete failed. Please try again later.",\n'
assert s.count(anchor)==1,'anchor'
block=''.join('    '+json.dumps(k,ensure_ascii=False)+': '+json.dumps(v,ensure_ascii=False)+',\n' for k,v in entries)
s=s.replace(anchor,anchor+block)
open(P,'w',encoding='utf-8').write(s)
print('DICT +',len(entries),'entries')
