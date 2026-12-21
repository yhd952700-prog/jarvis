import React, {useEffect, useState} from "react";
import {useApi,api} from "../lib/api";
import {States,DataView,Actions,type ActionItem} from "../lib/ui";
import BotModelPicker from "../components/BotModelPicker";
const GET=['/api/v2/model-hub/models', '/api/v2/model-hub/presets']; const ACTS:ActionItem[]=[['发现模型', 'POST', '/api/v2/model-hub/discover-preview', [{key:'adapter_type',label:'提供方类型',placeholder:'如 deepseek / openai / ollama',required:true},{key:'base_url',label:'自定义端点（可选）',placeholder:'留空用默认端点'},{key:'api_key',label:'API Key（可选，只用于本次发现）',placeholder:'不保存、不回显',type:'password'}]]];
/* C-1613: 本地模型缺失是显式降级态 —— Ollama 在跑、零模型时页面必须明说，
   不静默、不把用户引向手填模型名死路。B-13 调用方清零：探活改走
   Model Hub discover-preview（adapter_type=ollama，真请求本机
   Ollama）；发现成功且模型数为 0 才渲染降级横幅，服务没跑（error）
   /有模型/其他态不渲染，零噪音。 */
function LocalDegraded(){const[count,setCount]=useState<number|null>(null);useEffect(()=>{let live=true;api('/api/v2/model-hub/discover-preview',{method:"POST",body:JSON.stringify({adapter_type:"ollama"})}).then((d:any)=>{if(live&&!d?.error&&Array.isArray(d?.models))setCount(d.models.length)}).catch(()=>{});return()=>{live=false}},[]);if(count!==0)return null;return <div className="wb-notice" role="alert"><strong>本地模型未装：</strong>本地模型服务正在运行，但还没有安装任何本地模型（本地模型 {count} 个）。请先在本机拉取一个本地模型，例如 ollama pull qwen2.5:3b，拉取后点「重新检查」或下方「发现模型」重新探测。 <button type="button" className="wb-primary-btn" onClick={()=>location.reload()}>重新检查</button></div>}
export default function ModelManager(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-modelmanager" data-page="ModelManager"><h1>模型管理</h1><LocalDegraded/><BotModelPicker/><AutoPickSection/><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
/* v1.0 302：自动选模型 —— 开关（GET/PUT /api/v2/model-hub/auto-pick/settings）
   + 试算框（POST /api/v2/model-hub/auto-pick：输一句话任务，看选中模型与节省）。
   开关开时聊天在用户没显式指定模型时按任务难度自动选；显式 model_id
   永远优先。节省按估算 token 数算，价格未知时后端报 null，前端写「未知价」。 */
function AutoPickSection(){
 const settings=useApi('/api/v2/model-hub/auto-pick/settings');
 const[task,setTask]=useState("");const[result,setResult]=useState<any>(null);const[busy,setBusy]=useState(false);const[msg,setMsg]=useState("");
 const enabled=(settings.data as any)?.enabled===true;
 async function toggle(){setBusy(true);setMsg("");try{await api('/api/v2/model-hub/auto-pick/settings',{method:"PUT",body:JSON.stringify({enabled:!enabled})});setMsg(enabled?"已关闭自动选模型。":"已开启自动选模型：聊天在没指定模型时按任务难度自动选。");location.reload()}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy(false)}}
 async function trial(){if(!task.trim()){setMsg("先写一句话任务。");return}setBusy(true);setMsg("");try{const d:any=await api('/api/v2/model-hub/auto-pick',{method:"POST",body:JSON.stringify({task_text:task.trim()})});setResult(d)}catch(e:any){setMsg(e.message||"未成功，请稍后重试")}finally{setBusy(false)}}
 return <section className="a3-panel"><h2>自动选模型</h2>
 <p className="a3-sub">按任务难度自动挑模型：轻活（问候/翻译/摘要）用最便宜的够用模型，重活（分析/规划/长文）用默认最强模型；节省按估算 token 数算，价格未知时如实写「未知价」。</p>
 <p>当前状态：{settings.loading?"加载中…":(enabled?"开":"关")}</p>
 <div className="wb-page-actions"><button className="wb-primary-btn" disabled={busy||settings.loading} onClick={toggle}>{enabled?"关闭自动选模型":"开启自动选模型"}</button><span role="status">{msg}</span></div>
 <h3>试算</h3>
 <label className="a3-field">任务<input value={task} onChange={e=>setTask(e.target.value)} placeholder="例如：把这段话翻译成英文" maxLength={2000}/></label>
 <div className="wb-page-actions"><button className="wb-quiet-btn" disabled={busy} onClick={trial}>试算选哪个模型</button></div>
 {result&&<p>难度：{result.difficulty==="light"?"轻":"重"}　选中模型：{result.model_name||result.model_id||"—"}　预估节省：{result.estimated_savings_usd==null?"未知价":`约 $${result.estimated_savings_usd}`}　{result.reason||""}{result.note?`（${result.note}）`:""}</p>}
 </section>}
