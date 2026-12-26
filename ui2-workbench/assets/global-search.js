/* JARVIS 命令面板模块（ci-e1 2026-12-21 自 ui2-clean/index.html
   内联 script 逐字抽出，懒加载 chunk 唯一源；index 内 loader 桩
   首次调用 jcGlobalSearch/jcShortcuts 时 dynamic import 本文件并
   按序重放排队调用。Ctrl+K/? 监听、搜索入口钮、globalsearch 注册
   在 index 桩内单权威，本文件不重复。sync-workbench.py 同步副本。 */
/* 命令面板:员工/对话/任务/设置/页面,Ctrl/Cmd+K 打开,上下回车直达。
   面板核心 downshift useCombobox(command-palette island);宿主只做数据合并——本地
   员工/设置/页面即时出,后端命中走 adapter 单通道 globalSearch
   (bots/sessions/tasks),不另开搜索通道、不扫内存聊天冒充后端。 */
(function(){
"use strict";
var byId={},open=false;
function mobile(){return document.body.classList.contains("mobile")}
function goBot(id){
 if(typeof sel!=="undefined")sel=id;
 if(mobile()){if(typeof phShow==="function")phShow("detail")}
 else if(typeof show==="function")show("chat");
 if(typeof renderAll==="function")renderAll();
}
function goView(v){
 if(mobile()){if(typeof phShow==="function")phShow(v)}
 else if(typeof show==="function")show(v);
}
function collectLocal(q,items,seen){
 var H=JarvisClean.hermes;
 function scored(hay){return q?H.fuzzyScoreMulti(hay,q):{score:0}}
 var emps=[];try{emps=(typeof state!=="undefined"&&state.employees)||[]}catch(e){}
 emps.forEach(function(e){
  var m=scored(e.name+" "+(e.role||"")+" "+(e.desc||"")+" "+(e.dept||""));
  if(m&&!seen["bot:"+e.id]){seen["bot:"+e.id]=1;
   items.push({id:"bot:"+e.id,g:"员工",t:e.name,s:e.role||e.desc||"",
    score:m.score,fn:function(){goBot(e.id)}});}
 });
  /* 按键合并（button-opt B）：命令面板补齐统一动作入口（创建/派任务
     走既有 openCreate/jcDispatch 真通道）与工作页签直达
     （JarvisWork.openTab），员工/任务/成果/模型/连接一处可达；
     保险库唯一入口直达内页（查看/使用/锁定/新增都在内页）。 */
  [["创建员工","打开创建表单",function(){if(typeof openCreate==="function")openCreate()}],
   ["派任务","给当前员工派任务",function(){if(window.jcDispatch)jcDispatch()}],
   ["成果中心","成果列表与下载",function(){if(window.JarvisWork&&JarvisWork.openTab)JarvisWork.openTab("files");else goView("work")}],
   ["审批聚合","待批准事项",function(){if(window.JarvisClean&&JarvisClean.ownerSummary&&JarvisClean.ownerSummary.openApprovals)JarvisClean.ownerSummary.openApprovals();else{goView("settings");if(typeof setGroup==="function")setGroup("perm")}}],
   ["复制任务深链","复制当前工作页链接",function(){var u=location.href.split("#")[0]+"#work/tasks";if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).then(function(){if(window.toast)toast("任务深链已复制")},function(){if(window.toast)toast(u)});else if(window.toast)toast(u)}],
   ["用量下钻","单次调用用量",function(){goView("settings");if(typeof setGroup==="function")setGroup("usage")}],
   ["终端","电脑区终端 · 每命令逐条审批",function(){if(window.jcOpenTerminalPanel)jcOpenTerminalPanel()}],
   ["日志","当前任务回放日志",function(){if(window.jcOpenLogPanel)jcOpenLogPanel()}],
   ["连接健康全检","逐个检查已连接应用",function(){if(!(window.JarvisAdapter&&JarvisAdapter.listAppAccounts&&JarvisAdapter.healthCheckApp)){goView("apps");return}JarvisAdapter.listAppAccounts().then(function(d){var rows=(d&&(d.accounts||d.items||d))||[];if(!Array.isArray(rows))rows=[];return Promise.all(rows.map(function(a){return JarvisAdapter.healthCheckApp(a.id).then(function(){return 1},function(){return 0})})).then(function(r){var ok=r.reduce(function(x,y){return x+y},0);if(window.toast)toast("连接健康全检完成："+ok+"/"+rows.length+" 通过")})}).catch(function(){goView("apps")})}]
  ].forEach(function(p){
   if(!emps.length&&["派任务","终端","日志"].indexOf(p[0])>=0)return;
   var m=scored(p[0]+" "+p[1]);
   if(m)items.push({id:"act:"+p[0],g:"动作",t:p[0],s:p[1],score:m.score,fn:p[2]});
  });
  [["任务","tasks"],["日历","calendar"],["例行","routines"],
   ["记忆","memory"],["文件与成果","files"]].forEach(function(p){
   var m=scored(p[0]+" 工作");
   if(m)items.push({id:"work:"+p[1],g:"工作",t:p[0],s:"工作",score:m.score,
    fn:function(){if(window.JarvisWork&&JarvisWork.openTab)JarvisWork.openTab(p[1]);
     else goView("work")}});
  });
  [["通用","general","设置"],["员工设置","bot","设置"],["权限","perm","设置"],
   ["用量","usage","设置"]].forEach(function(p){
   var m=scored(p[0]+" 设置");
   if(m)items.push({id:"set:"+p[1],g:"设置",t:p[0],s:p[2],score:m.score,
    fn:function(){goView("settings");
     if(typeof setGroup==="function")setGroup(p[1]);}});
  });
  [["工作","work",""],["组织架构","org",""],["连接模型","models",""],
   ["连接应用","apps",""],["技能","skills",""],["工具","tools",""],
   ["保险库","vault","查看 / 申请使用 / 锁定 / 新增 / 掩码导出"]].forEach(function(p){
   var m=scored(p[0]);
   if(m)items.push({id:"page:"+p[1],g:"页面",t:p[0],s:p[2],score:m.score,
    fn:function(){goView(p[1])}});
  });
 return emps;
}
function collect(q){
 q=(q||"").trim();
 var items=[],seen={};
 var emps=collectLocal(q,items,seen);
 function finish(){
  var order={"动作":0,"员工":1,"对话":2,"任务":3,"工作":4,"设置":5,"页面":6,"后端":7};
  items.sort(function(a,b){
   return (order[a.g]-order[b.g])||(b.score-a.score)});
  items=items.slice(0,60);
  byId={};items.forEach(function(it){byId[it.id]=it});
  return items.map(function(it){
   return {id:it.id,g:it.g,t:it.t,s:it.s}});
 }
 var live=(typeof LIVE!=="undefined"&&LIVE&&window.JarvisAdapter&&
  JarvisAdapter.globalSearch);
 if(!q||!live)return Promise.resolve(finish());
 return JarvisAdapter.globalSearch(q,10,
  (typeof curSpaceId==="function"?curSpaceId():undefined)).then(function(d){
  (d.bots||[]).forEach(function(b){
   var id=b.id||b.bot_id;if(!id||seen["bot:"+id])return;
   seen["bot:"+id]=1;
   items.push({id:"bot:"+id,g:"员工",t:b.name||String(id),
    s:b.role||b.description||"",score:5,
    fn:function(){goBot(id)}});
  });
  (d.sessions||[]).forEach(function(r){
   var sid=String(r.session_id||r.sessionId||"");
   var botId=sid.indexOf("workbench-")===0?sid.slice(10):"";
   var emp=emps.filter(function(x){return x.id===botId})[0];
   var tx=String(r.snippet||r.title||r.text||"").trim();
   if(!tx)return;
   items.push({id:"chat:"+sid+":"+items.length,g:"对话",
    t:tx.slice(0,60),s:emp?emp.name:"",score:5,
    fn:function(){if(botId)goBot(botId);else goView("work")}});
  });
  (d.tasks||[]).forEach(function(r){
   var tid=r.id||r.task_id||"";
   var title=String(r.title||r.instruction||r.name||"").trim();
   if(!title)return;
   items.push({id:"task:"+(tid||title),g:"任务",t:title.slice(0,60),
    s:[r.status,r.assignee_name].filter(Boolean).join(" · "),score:5,
    fn:function(){goView("work")}});
  });
  var errs=d.errors?Object.keys(d.errors):[];
  if(errs.length)items.push({id:"backend:notice",g:"后端",
   t:"部分后端搜索未返回（"+errs.join("/")+"）",
   s:"本地结果仍可直达",score:-1,fn:function(){}});
  return finish();
 },function(){
  items.push({id:"backend:notice",g:"后端",t:"后端搜索未连接",
   s:"本地结果仍可直达",score:-1,fn:function(){}});
  return finish();
 });
}
var gsUnmount=null;
function closeGs(){open=false;var d=document.getElementById("jcGs");
 if(d)d.classList.remove("on");
 if(gsUnmount){try{gsUnmount()}catch(e){}gsUnmount=null}}
function pick(id){var it=byId[id];if(!it)return;closeGs();it.fn()}
window.jcGlobalSearch=function(){
 var boot=window.JarvisIslandsBoot;
 if(!boot||!boot.mountGlobalSearch)return;
 var d=document.getElementById("jcGs");
 if(!d)return;
 if(gsUnmount){try{gsUnmount()}catch(e){}gsUnmount=null}
 open=true;d.classList.add("on");
 gsUnmount=boot.mountGlobalSearch(d,{
  onQuery:collect,onPick:pick,onClose:closeGs});
};
 window.jcShortcuts=function(){var boot=window.JarvisIslandsBoot,m=document.getElementById("modal"),sc=document.getElementById("scrim");
  if(!boot||!boot.mountShortcuts||!m||!sc){if(window.toast)toast("快捷键总览组件未就绪");return}
  var unmount=null;
  function cleanup(){if(offScrim)offScrim();if(unmount){try{unmount()}catch(e){}unmount=null}m.replaceChildren();sc.classList.remove("on")}
  function onScrim(e){if(e.target===sc)cleanup()}
  m.replaceChildren();
  unmount=boot.mountShortcuts(m,{onClose:cleanup});
 if(window.jcRegisterModalCleanup)jcRegisterModalCleanup(cleanup);
  var offScrim=JarvisClean.on(sc,"click",onScrim);
  sc.classList.add("on")};
})();
