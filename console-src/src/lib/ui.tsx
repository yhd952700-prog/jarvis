import React from "react";
export function States(p:{loading:boolean;error:string;empty:boolean}){if(p.loading)return <Skeleton/>;if(p.error)return <div className="wb-notice" role="alert">{p.error}</div>;if(p.empty)return <EmptyState/>;return null}
/* R5 Fix-C (R-13/F07): 加载态骨架屏（骨架块 + 进度文字）；R-12 空态带
   引导动作（刷新 / 返回工作台），不再只说「这里还没有内容。」。 */
export function Skeleton({text}:{text?:string}){return <div className="wb-skeleton" role="status"><div className="wb-skeleton-line wb-skeleton-title"/><div className="wb-skeleton-line"/><div className="wb-skeleton-line wb-skeleton-short"/><span className="wb-skeleton-note">{text||"正在加载…"}</span></div>}
export function EmptyState({text}:{text?:string}){return <div className="wb-empty" role="status"><p>{text||"这里还没有内容。"}</p><div className="wb-empty-actions"><button type="button" className="wb-quiet-btn" onClick={()=>location.reload()}>刷新</button><a className="wb-quiet-btn" href="#/p/workbench">返回工作台</a></div></div>}
/* R1 G1 bounded generic layer: DataView is the ONE shared data view for
   the thin sub-pages, so internal-field filtering + human key labels +
   audit event-code labels live here once and benefit every page that
   renders through it. Raw JSON is never dumped to the owner any more. */
const INTERNAL_KEYS=new Set(["event_hash","prev_event_hash","correlation_id","writer_fence","writer_fence_total","lease_identity_mode","event_bus_history","integrity","integrity_tag","_integrity"]);
function isInternalKey(k:string){return INTERNAL_KEYS.has(k)||k.startsWith("_")||/hash/i.test(k)||/fence/i.test(k)||/correlation/i.test(k)}
/* R6 closing fix A (W02): 计数聚合口径的键是 snake_case（后端
   /v1/notifications/summary 一带：reminders_pending_ack 等），旧映射
   只有带空格版，humanKey 兜底把下划线换空格直出英文；三键补齐。 */
const KEY_LABELS:Record<string,string>={name:"名称",title:"标题",status:"状态",state:"状态",principal:"账号",owner:"归属账号",owner_account_id:"归属账号",display_name:"显示名",scope:"权限级别",permissions:"权限",created_at:"创建时间",updated_at:"更新时间",registered_at:"登记时间",count:"数量",total:"总计",pending:"待处理",pending_count:"待处理数量",approved:"已批准",rejected:"已拒绝",expired:"已过期",superseded:"已作废",kind:"类型",type:"类型",source:"来源",actor:"执行者",bot_id:"助手编号",bots:"助手",members:"成员",humans:"成员",accounts:"账号",items:"条目",results:"结果",message:"说明",detail:"详情",description:"说明",reason:"原因",outcome:"结果",action:"操作",event_type:"事件",timestamp:"时间",time:"时间",date:"日期",enabled:"已启用",active:"生效中",version:"版本",id:"编号",approval_id:"审批编号",run_id:"运行编号",expires_at:"到期时间",remaining_seconds:"剩余秒数",can_decide:"可由你处理",text:"内容",summary:"小结",daily_digest_enabled:"每日小结",language:"语言",timezone:"时区",theme:"外观",cost_routing_enabled:"成本路由",notifications_read:"通知已读",password_set:"已设密码",locked:"已上锁",fingerprint_enrolled:"已登记指纹",running_bots:"正在工作的助手",today_outputs:"今日产出",today_tokens:"今日用量",pending_approvals:"等你处理",notifications:"通知",counts:"计数",reminders:"提醒","pending ack":"待确认","approvals pending":"待批","notifications unacked":"未读通知","reminders_pending_ack":"待确认提醒","approvals_pending":"待批","notifications_unacked":"未读通知",events:"事件",limit:"条数上限",truncated:"已截断",durable:"持久化",note:"备注",outputs:"产出",cost:"费用"};
export function humanKey(k:string){return KEY_LABELS[k]||k.replace(/_/g," ")}
const EVENT_LABELS:Record<string,string>={access_allowed:"放行访问",access_check:"访问检查",access_denied:"拒绝访问",policy_eval:"策略评估",permission_check:"权限核查",role_grant:"授予角色",role_revoke:"收回角色",state_change:"状态变更",host_command_executed:"执行主机命令",login_throttled:"登录限流",automation_action:"自动操作",phase_gate:"阶段门禁"};
export function humanEventCode(v:string){return EVENT_LABELS[v]}
const INTERNAL_VALUES=new Set(["event_bus_history"]);
/* R5 Fix-C (R-02): 值本身就是内部标识（event_bus_history）即整行隐藏；
   内部路径（/v1/…）只拦 source/endpoint/url/path/href/route 六键。 */
function isInternalValue(k:string,v:unknown){if(typeof v!=="string")return false;if(INTERNAL_VALUES.has(v))return true;return (k==="source"||k==="endpoint"||k==="url"||k==="path"||k==="href"||k==="route")&&v.startsWith("/v1/")}
/* R5 Fix-C (R-02): 长文案句中的 /v1/… 子串脱敏（金图 note 句含
   /v1/events/history，整行拦不住时至少不露原始路径）。 */
function redactInternalPaths(s:string){return s.replace(/\/v1\/[A-Za-z0-9_\/.-]*/g,"历史记录")}
function scalarText(k:string,v:unknown):string{if(typeof v==="boolean")return v?"是":"否";if(typeof v==="number"){if(/(^|_)(at|timestamp|time)$/.test(k)&&v>1e9&&v<1e11)return new Date(v*1000).toLocaleString();return String(v)}if(typeof v==="string"){return redactInternalPaths(humanEventCode(v)||v)}return String(v)}
function KvRows({obj,depth}:{obj:Record<string,unknown>;depth:number}){const entries=Object.entries(obj).filter(([k,v])=>!isInternalKey(k)&&!isInternalValue(k,v)&&v!==null&&v!==undefined);if(!entries.length)return <EmptyState text="没有可显示的内容。"/>;return <dl className="wb-kv">{entries.map(([k,v])=><div key={k} className="wb-kv-row"><dt>{humanKey(k)}</dt><dd>{typeof v==="object"?<DataNode data={v} depth={depth+1}/>:scalarText(k,v)}</dd></div>)}</dl>}
function DataNode({data,depth}:{data:unknown;depth:number}){if(data==null)return null;if(Array.isArray(data)){if(!data.length)return <EmptyState/>;return <div className="wb-page-list">{data.map((x,i)=><article key={i} className="wb-result-card">{typeof x==="object"&&x!==null?<KvRows obj={x as Record<string,unknown>} depth={depth}/>:<p>{scalarText("",x)}</p>}</article>)}</div>}if(typeof data==="object"){if(depth>3)return <p>共 {Object.keys(data as object).length} 项（展开请看详情）。</p>;return <article className="wb-result-card"><KvRows obj={data as Record<string,unknown>} depth={depth}/></article>}return <article className="wb-result-card"><p>{scalarText("",data)}</p></article>}
export function DataView({data}:{data:unknown}){return <DataNode data={data} depth={0}/>}
/* Wave 2（422 修）：ACTS 按钮不再一律发 {}——需要必填字段的端点改为
   行内小表单，先填字段再发；无字段的按钮保持原样（act 发 {}）。
   字段形：{key, label, placeholder?, type?('text'|'password'|'checkbox'), required?}。
   修的 7 项（E1 裁定记录）：Allowlist 新增/回滚、Members 新建成员、
   ModelManager 发现/测试模型、MyAccountSecurity 关闭两步验证、MyEmployees 新建员工。 */
export type ActionField={key:string;label:string;placeholder?:string;type?:string;required?:boolean};
export type ActionItem=[string,string,string,ActionField[]?];
export function Actions({items}:{items:ActionItem[]}){
 const [msg,setMsg]=React.useState("");
 const [open,setOpen]=React.useState<Record<string,boolean>>({});
 const [vals,setVals]=React.useState<Record<string,Record<string,string|boolean>>>({});
 async function submit(label:string,m:string,path:string,fields?:ActionField[]){
  const v=vals[label+path]||{};
  const body:Record<string,unknown>={};
  for(const f of fields||[]){
   const raw=v[f.key];
   if(f.type==="checkbox"){body[f.key]=raw===true;continue}
   const s=typeof raw==="string"?raw.trim():"";
   if(!s){if(f.required){setMsg(label+"：请先填“"+f.label+"”。");return}continue}
   body[f.key]=s;
  }
  try{
   const {api}=await import("./api");
   await api(path,{method:m,body:JSON.stringify(body)});
   setMsg(label+"已提交");
  }catch(e){setMsg(label+"未成功，请稍后重试")}
 }
 return <div className="wb-page-actions">{items.map(([label,m,path,fields])=>{
  if(!fields||!fields.length)
   return <button key={label+path} className="wb-primary-btn" onClick={async()=>{try{await import("./api").then(s=>s.act(m,path));setMsg(label+"已提交")}catch(e){setMsg(label+"未成功，请稍后重试")}}}>{label}</button>;
  const key=label+path;const isOpen=!!open[key];const v=vals[key]||{};
  return <span key={key} className="wb-act-form">
   <button type="button" className="wb-primary-btn" onClick={()=>setOpen(o=>({...o,[key]:!isOpen}))}>{label}</button>
   {isOpen&&<span className="wb-act-fields" role="group" aria-label={label}>
    {fields.map(f=>f.type==="checkbox"
     ?<label key={f.key} className="wb-act-check"><input type="checkbox" checked={v[f.key]===true} onChange={e=>setVals(o=>({...o,[key]:{...v,[f.key]:e.target.checked}}))}/>{f.label}</label>
     :<label key={f.key} className="wb-act-field">{f.label}<input type={f.type||"text"} value={typeof v[f.key]==="string"?String(v[f.key]):""} placeholder={f.placeholder||""} onChange={e=>setVals(o=>({...o,[key]:{...v,[f.key]:e.target.value}}))}/></label>)}
    <button type="button" className="wb-primary-btn" onClick={()=>submit(label,m,path,fields)}>提交</button>
   </span>}
  </span>})}<span role="status">{msg}</span></div>}
