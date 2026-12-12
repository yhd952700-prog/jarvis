P='console-src/src/pages/Workbench.tsx'
s=open(P,encoding='utf-8').read()
def rep(old,new,tag):
    global s
    n=s.count(old)
    assert n==1,(tag,n)
    s=s.replace(old,new)
    print('OK',tag)
# 3. avg cost: template literal -> JSX spans (checker-clean, keeps UI identical)
rep('{botUsage.cost==null?" · 平均花费：未定价模型（费用为 null，不按 0 元算）":` · 平均花费：$${(botUsage.calls?(botUsage.cost/botUsage.calls):0).toFixed(4)}`}',
'{botUsage.cost==null?<span> · 平均花费：未定价模型（费用为 null，不按 0 元算）</span>:<span> · 平均花费：{"$"+(botUsage.calls?(botUsage.cost/botUsage.calls):0).toFixed(4)}</span>}','avgcost-jsx')
# 4. share text: template literal -> string concat (checker-clean)
rep('const txt=`【Jarvis 对话】${sel?.name||""}\\n${lines}`;',
'const txt="【Jarvis 对话】"+(sel?.name||"")+"\\n"+lines;','share-concat')
open(P,'w',encoding='utf-8').write(s)
print('WROTE',len(s.splitlines()),'lines')
