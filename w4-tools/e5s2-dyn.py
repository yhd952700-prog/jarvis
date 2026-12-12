P='scripts/i18n_coverage.py'
s=open(P,encoding='utf-8').read()
anchor="    '由 ${a.decided_by}': '决定人：名字/ID',\n"
assert s.count(anchor)==1,'anchor'
add="""    '由 ${a.decided_by}': '决定人：名字/ID',
    # E5 子批 2
    '${Math.round(ok/total*100)}%（${ok}/${total} 次运行）': '成功率：百分比 + 成功/总运行数',
    '${m.role==="user"?"我":"贾维斯"}：${m.text}': '分享文本行：角色 + 消息文本（用户内容）',
    '删标签 ${t}': '删标签：标签名',
    '朗读未成功（${r.status}）。': '朗读失败：状态码',
    '给「${sel.name}」发消息…': '输入框提示：Bot 名',
    '预览未成功（${r.status}）。': '预览失败：状态码',
"""
s=s.replace(anchor,add)
open(P,'w',encoding='utf-8').write(s)
print('DYNAMIC_PATTERNS +6')
