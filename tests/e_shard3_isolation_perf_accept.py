import json,threading,http.server,functools,sys,time
from playwright.sync_api import sync_playwright
ROOT=sys.argv[1] if len(sys.argv)>1 else "/home/hatch/workspace/recovery/YHD-e-shard3"
PORT=18771; results=[]
def check(n,name,ok,detail=""):
    results.append((n,name,bool(ok),str(detail)));print(f"{'PASS' if ok else 'FAIL'} #{n} {name} {detail}",flush=True)
def seed(n_a,n_b,desk=None):
    d=f"localStorage.setItem('jarvis-desk-order-v1',JSON.stringify({json.dumps(desk)}));" if desk else ""
    return f"""(()=>{{const emps=[];const mk=(i,sp,co)=>({{id:'00000000-0000-4000-8000-'+String(i).padStart(12,'0'),name:(sp==='space-a'?'A':'B')+'-emp-'+i,role:'员工',dept:'部门',desc:'职责',status:'idle',spaceId:sp,companyId:co,avatar_id:'jarvis-family-'+String((i%14)+1).padStart(2,'0'),parentAgentId:'jarvis',sessionId:'sess-'+i}});
for(let i=0;i<{n_a};i++)emps.push(mk(i,'space-a','comp-a'));
for(let i=0;i<{n_b};i++)emps.push(mk(1000+i,'space-b','comp-b'));
localStorage.setItem('jarvis-avatar-studio-employees-v1',JSON.stringify({{employees:emps,chats:{{jarvis:[]}},archived:[],companies:[{{companyId:'comp-a',name:'Space A',spaceId:'space-a'}},{{companyId:'comp-b',name:'Space B',spaceId:'space-b'}}],curCompanyId:'comp-a'}}));{d}}})();"""
SNAP="""()=>{const btns=[...document.querySelectorAll('.stage-emp')];const ids=btns.map(b=>b.dataset.botId);
const num=x=>{const m=/-(\\d{12})$/.exec(x);return m?+m[1]:-1};const st=JarvisRigStageUI.stats();
return{btns:btns.length,a:ids.filter(x=>num(x)>=0&&num(x)<1000).length,b:ids.filter(x=>num(x)>=1000).length,
rigOn:btns.filter(b=>b.classList.contains('rig-on')).length,canvas:document.querySelectorAll('canvas.rig-canvas').length,
allCanvas:document.querySelectorAll('canvas').length,stage:st.stage,totalTex:st.totalTextures,
texMB:+(st.totalTextureBytes/1048576).toFixed(2),dom:document.querySelectorAll('*').length,
heapMB:performance.memory?+(performance.memory.usedJSHeapSize/1048576).toFixed(1):null,
space:(document.querySelector('.stage')||{}).dataset?.spaceStage||null,ids:ids.slice(0,6),
paused:!!(JarvisRigStageUI.stageRec?.stage?._paused)};}"""
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=ROOT)
srv=http.server.ThreadingHTTPServer(("127.0.0.1",PORT),handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=["--enable-unsafe-swiftshader","--enable-precise-memory-info"])
    pg=b.new_page(viewport={"width":1440,"height":900});errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
    # desk order seeded: emp2, emp0 first in A
    desk={"space-a":["00000000-0000-4000-8000-000000000002","00000000-0000-4000-8000-000000000000"]}
    pg.add_init_script(seed(150,150,desk))
    t0=time.time();pg.goto(f"http://127.0.0.1:{PORT}/ui2-workbench/index.html?live=0");pg.wait_for_timeout(500)
    pg.evaluate("()=>show('space')")
    try:pg.wait_for_function("()=>document.querySelectorAll('.stage-emp.rig-on').length>=140",timeout=90000)
    except Exception as e:print("wait rigOn timeout",flush=True)
    mount=time.time()-t0;pg.wait_for_timeout(2500);s=pg.evaluate(SNAP)
    print("iso settled",json.dumps(s),f"mount={mount:.1f}s",flush=True)
    check(1,"Space A 舞台只含 A+JARVIS",s["a"]==150 and s["b"]==0 and s["btns"]==151,s)
    check(2,"工位持久化顺序生效(emp2,emp0居前)",s["ids"][1].endswith("0002") and s["ids"][2].endswith("0000"),s["ids"])
    check(3,"单 rig canvas",s["canvas"]==1,f"allCanvas={s['allCanvas']}")
    check(4,"纹理去重(15 rig/75 tex/25MB上限)",s["totalTex"]<=75 and s["texMB"]<=25.1,f"{s['totalTex']}tex {s['texMB']}MB")
    r=pg.evaluate("""()=>{const before=document.querySelector('.stage').innerHTML;
      JarvisLivingSpace.applyState({bot_id:'00000000-0000-4000-8000-000000001000',state:'error',activity:{type:'collaborating',collaborators:['00000000-0000-4000-8000-000000000000']},detail:{},blocked_tasks:[{reason:'B-SECRET'}]});
      return{unchanged:before===document.querySelector('.stage').innerHTML,leak:document.body.innerText.includes('B-SECRET')}}""")
    pg.wait_for_timeout(400);s2=pg.evaluate(SNAP)
    check(5,"B 状态事件不串 A 舞台",r["unchanged"] and not r["leak"] and s2["b"]==0,r)
    # reload desk persistence (init script reseeds employees+desk each load; order still from desk key)
    pg.reload();pg.wait_for_timeout(500);pg.evaluate("()=>show('space')");pg.wait_for_timeout(1200);s=pg.evaluate(SNAP)
    check(6,"刷新后工位顺序保持",s["ids"][1].endswith("0002") and s["ids"][2].endswith("0000"),s["ids"])
    # switch cycles leak
    pg.evaluate("async()=>{await switchCompany('comp-b')}");pg.wait_for_timeout(2500);sb=pg.evaluate(SNAP)
    check(7,"切 B 只含 B",sb["b"]==150 and sb["a"]==0 and sb["space"]=="space-b",sb["space"])
    heap0=sb["heapMB"]
    for i in range(4):
        pg.evaluate("async()=>{await switchCompany('comp-a')}");pg.wait_for_timeout(900)
        pg.evaluate("async()=>{await switchCompany('comp-b')}");pg.wait_for_timeout(900)
    pg.wait_for_timeout(2000);sb2=pg.evaluate(SNAP);print("after cycles",json.dumps(sb2),flush=True)
    check(8,"切空间x5 canvas/纹理不增",sb2["canvas"]==1 and sb2["totalTex"]<=75,f"tex={sb2['totalTex']} heap {heap0}->{sb2['heapMB']}")
    check(9,"切空间 chars 不残留旧空间",sb2["stage"] and sb2["stage"]["chars"]<=151,sb2["stage"])
    # off-view pause + switch off-view stale clear
    pg.evaluate("()=>show('chat')");pg.wait_for_timeout(600)
    f1=pg.evaluate("()=>JarvisRigStageUI.stats().stage?.frames||0");pg.wait_for_timeout(2000)
    s=pg.evaluate(SNAP);f2=s["stage"]["frames"] if s["stage"] else 0
    check(10,"离屏舞台暂停绘制(frames不涨)",s["paused"] and f2-f1<=2,f"frames {f1}->{f2} paused={s['paused']}")
    pg.evaluate("async()=>{await switchCompany('comp-a')}");pg.wait_for_timeout(600);s=pg.evaluate(SNAP)
    check(11,"离屏切空间清旧舞台DOM/chars",s["btns"]==0 and (not s["stage"] or s["stage"]["chars"]==0),f"btns={s['btns']} chars={s['stage'] and s['stage']['chars']}")
    pg.evaluate("()=>show('space')");pg.wait_for_timeout(2500);s=pg.evaluate(SNAP)
    check(12,"回空间页按新空间重挂",s["a"]==150 and s["b"]==0 and s["canvas"]==1,s["space"])
    # mobile single canvas migration
    pg.evaluate("()=>setMobile(true)");pg.wait_for_timeout(400);pg.evaluate("()=>phShow('space')");pg.wait_for_timeout(2000);s=pg.evaluate(SNAP)
    check(13,"手机舞台单 canvas 不串空间",s["canvas"]==1 and s["a"]==150 and s["b"]==0,f"canvas={s['canvas']} a={s['a']} b={s['b']}")
    pg.evaluate("()=>setMobile(false)");pg.wait_for_timeout(1200)
    # destroy release
    r=pg.evaluate("""()=>{const st=JarvisRigStageUI.stageRec.stage;const before=st.textureStats();st.destroy();return{before,after:st.textureStats()}}""")
    check(14,"destroy 释放纹理归零",r["after"]["textures"]==0 and r["after"]["textureBytes"]==0,r)
    b.close()
    # 300 stage
    b=pw.chromium.launch(args=["--enable-unsafe-swiftshader","--enable-precise-memory-info"])
    pg=b.new_page(viewport={"width":1440,"height":900});errs2=[];pg.on("pageerror",lambda e:errs2.append(str(e)))
    pg.add_init_script(seed(300,0));t0=time.time()
    pg.goto(f"http://127.0.0.1:{PORT}/ui2-workbench/index.html?live=0");pg.wait_for_timeout(500);pg.evaluate("()=>show('space')")
    try:pg.wait_for_function("()=>document.querySelectorAll('.stage-emp.rig-on').length>=290",timeout=120000)
    except Exception:print("300 wait timeout",flush=True)
    mount=time.time()-t0;pg.wait_for_timeout(3000);s=pg.evaluate(SNAP)
    print("300 settled",json.dumps(s),f"mount={mount:.1f}s errs={errs2[:2]}",flush=True)
    churn=pg.evaluate("""()=>{const a=performance.now();for(let i=0;i<60;i++)JarvisLivingSpace.applyState({bot_id:'00000000-0000-4000-8000-'+String(i).padStart(12,'0'),state:i%2?'working':'thinking',detail:{}});return+(performance.now()-a).toFixed(1)}""")
    pg.wait_for_timeout(2500);s2=pg.evaluate(SNAP)
    check(15,"300舞台单canvas+视口裁剪(draw<<1800)",s["btns"]==301 and s["canvas"]==1 and s["stage"] and s["stage"]["drawCalls"]<600,f"draw={s['stage'] and s['stage']['drawCalls']} culled={s['stage'] and s['stage']['culled']} fps={s['stage'] and round(s['stage']['fps'],2)} jsMs={s['stage'] and round(s['stage']['jsMs'],2)} mount={mount:.1f}s heap={s['heapMB']}")
    check(16,"300状态churn合并(60条同步<500ms)",churn<500,f"{churn}ms heapAfter={s2['heapMB']}")
    b.close()
print("SUMMARY",sum(1 for r in results if r[2]),"/",len(results))
srv.shutdown()
