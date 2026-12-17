P='console-src/src/pages/Workbench.tsx'
s=open(P,encoding='utf-8').read()
def rep(old,new,tag):
    global s
    n=s.count(old)
    assert n==1,(tag,n)
    s=s.replace(old,new)
    print('OK',tag)
# 1. speakMsg function -> speakOut (state speakMsg keeps its name)
rep('async function speakMsg(i:number,text:string){','async function speakOut(i:number,text:string){','speak-fn')
rep('onClick={()=>speakMsg(i,m.text)}','onClick={()=>speakOut(i,m.text)}','speak-call')
# 2. attachment block -> attChip helper (fixes possibly-undefined in closures)
rep('{m.attachment&&<div className="wb-attach-chip">附件：{isImgAtt(m.attachment)?<><button type="button" className="wb-quiet-btn" onClick={()=>setImgZoom({src:`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`,name:m.attachment.name})}>放大图片</button><a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} download={m.attachment.name}>下载图片</a></>:<><button type="button" className="wb-quiet-btn" onClick={()=>openPreview(m.attachment)}>预览文件</button><a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} download={m.attachment.name}>下载文件</a></>}<a href={`/v1/files/download?path=${encodeURIComponent(m.attachment.path)}`} target="_blank" rel="noreferrer">{m.attachment.name}</a></div>}',
'{attChip(m)}','attchip-use')
# insert attChip helper after isImgAtt definition line
lines=s.split('\n')
for idx,l in enumerate(lines):
    if 'function isImgAtt(a:any){' in l:
        lines.insert(idx+1,'function attChip(m:Msg){const a=m.attachment;if(!a)return null;return <div className="wb-attach-chip">附件：{isImgAtt(a)?<><button type="button" className="wb-quiet-btn" onClick={()=>setImgZoom({src:`/v1/files/download?path=${encodeURIComponent(a.path)}`,name:a.name})}>放大图片</button><a href={`/v1/files/download?path=${encodeURIComponent(a.path)}`} download={a.name}>下载图片</a></>:<><button type="button" className="wb-quiet-btn" onClick={()=>openPreview(a)}>预览文件</button><a href={`/v1/files/download?path=${encodeURIComponent(a.path)}`} download={a.name}>下载文件</a></>}<a href={`/v1/files/download?path=${encodeURIComponent(a.path)}`} target="_blank" rel="noreferrer">{a.name}</a></div>}')
        print('OK attchip-def')
        break
else:
    raise SystemExit('isImgAtt line not found')
s='\n'.join(lines)
# 3. JSX {id} literals -> {"{id}"}
rep('走 GET /v1/a2a/usage/bot/{id}（按模型 token','走 GET /v1/a2a/usage/bot/{"{id}"}（按模型 token','usage-id')
rep('画像编辑走 PATCH /v1/workbench/bots/{id}（角色/颜色/形状/模型）','画像编辑走 PATCH /v1/workbench/bots/{"{id}"}（角色/颜色/形状/模型）','profile-id')
open(P,'w',encoding='utf-8').write(s)
print('WROTE',len(s.splitlines()),'lines')
