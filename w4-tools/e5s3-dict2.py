import json
P='console/theme/jarvis-i18n.js'
s=open(P,encoding='utf-8').read()
entries=[
("按 Bot 查本月花费上限：到上限或到 80% 预警线即示警。点一次查一次：先查待批审批关联的 Bot，没有关联时查全部 Bot。","Check each Bot's monthly spending cap: warns at the cap or the 80% warning line. One click checks once: first the Bots linked to pending approvals, or all Bots when none are linked."),
]
anchor='    "删除未成功，请稍后再试。": "Delete failed. Please try again later.",\n'
assert s.count(anchor)==1,'anchor'
block=''.join('    '+json.dumps(k,ensure_ascii=False)+': '+json.dumps(v,ensure_ascii=False)+',\n' for k,v in entries)
s=s.replace(anchor,anchor+block)
open(P,'w',encoding='utf-8').write(s)
print('DICT +',len(entries),'entries')
