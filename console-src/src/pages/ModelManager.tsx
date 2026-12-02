import React from "react";
import {useApi} from "../lib/api";
import {States,DataView,Actions} from "../lib/ui";
const GET=['/v1/models', '/v1/models/presets']; const ACTS:[string,string,string][]=[['发现模型', 'POST', '/v1/models/discover'], ['测试模型', 'POST', '/v1/models/test']];
/* C-1613: 本地模型缺失是显式降级态 —— Ollama 在跑、零模型时页面必须明说，
   不静默、不把用户引向手填模型名死路。数据来自 GET /v1/models/local
   （与敏感任务同一探针口径）；只在 reason 为 local_model_missing 时渲染，
   可用/其他态不渲染，零噪音。文案是本页自己的（探针 message 是敏感任务
   口径），机器码 reason 与真值 count 来自后端。 */
type LocalStatus={reason:string;count:number};
function LocalDegraded(){const q=useApi('/v1/models/local');if(q.loading||q.error)return null;const d=q.data as LocalStatus|null;if(!d||d.reason!=='local_model_missing')return null;return <div className="wb-notice" role="alert"><strong>本地模型未装：</strong>本地模型服务正在运行，但还没有安装任何本地模型（本地模型 {d.count} 个）。请先在本机拉取一个本地模型，例如 ollama pull qwen2.5:3b，拉取后点「重新检查」或下方「发现模型」重新探测。 <button type="button" className="wb-primary-btn" onClick={()=>location.reload()}>重新检查</button></div>}
export default function ModelManager(){const primary=useApi(GET[0]);const rest=GET.slice(1);return <section className="wb-page wb-page-modelmanager" data-page="ModelManager"><h1>模型管理</h1><LocalDegraded/><States loading={primary.loading} error={primary.error} empty={!primary.loading&&!primary.error&&primary.data==null}/><DataView data={primary.data}/>{rest.map(p=><Extra key={p} path={p}/>)}<Actions items={ACTS}/></section>}
function Extra({path}:{path:string}){const q=useApi(path);if(q.loading)return <div className="wb-empty" role="status">正在加载…</div>;if(q.error)return <div className="wb-notice" role="alert">{q.error}</div>;return <DataView data={q.data}/>}
