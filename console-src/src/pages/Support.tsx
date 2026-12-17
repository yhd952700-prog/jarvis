import React,{useState} from "react";
import {api,useApi} from "../lib/api";
import {States} from "../lib/ui";
interface Ticket{id:string;subject:string;body:string;category:string;status:string;created_at:string}
export default function Support(){
  const q=useApi("/v1/support/tickets");
  const [subject,setSubject]=useState("");
  const [body,setBody]=useState("");
  const [msg,setMsg]=useState("");
  const tickets:Ticket[]=(q.data as any)?.tickets??[];
  async function submit(){
    if(!subject.trim()){setMsg("请先填写标题");return}
    try{
      await api("/v1/support/feedback",{method:"POST",body:JSON.stringify({subject,body,category:"feedback"})});
      setSubject("");setBody("");setMsg("反馈已提交，工单已生成");
      location.reload();
    }catch(e:any){setMsg(String(e?.message||e))}
  }
  async function close(id:string){
    try{await api(`/v1/support/tickets/${id}/close`,{method:"POST",body:"{}"});location.reload()}
    catch(e:any){setMsg(String(e?.message||e))}
  }
  return <section className="wb-page wb-page-support" data-page="Support">
    <h1>反馈与支持</h1>
    <p>提交反馈会生成一张工单，可在下方查询与关闭。公开社区未开放。</p>
    <div>
      <label>标题<input aria-label="标题" value={subject} onChange={e=>setSubject(e.target.value)}/></label>
      <label>内容<textarea aria-label="内容" value={body} onChange={e=>setBody(e.target.value)}/></label>
      <button type="button" onClick={submit}>提交反馈</button>
      {msg?<p role="status">{msg}</p>:null}
    </div>
    <States loading={q.loading} error={q.error} empty={!q.loading&&!q.error&&tickets.length===0}/>
    <ul>{tickets.map(t=><li key={t.id}>
      <strong>{t.subject}</strong> <span>{t.status}</span> <span>{t.created_at}</span>
      {t.status!=="closed"?<button type="button" onClick={()=>close(t.id)}>关闭工单</button>:null}
    </li>)}</ul>
  </section>;
}
