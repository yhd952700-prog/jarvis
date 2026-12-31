/* JARVIS 宿主设置模块（host-modular 2026-12-20 自 ui2-clean/index.html
   内联 script 逐字抽出，懒加载 chunk 唯一源；index 内 loader 桩
   首次调用时 dynamic import 本文件并按序重放排队调用。
   设置五组/ops 状态面/plugin 卡/指点聊天/导入导出唯一权威在此，
   禁在 index 内再写第二份。sync-workbench.py 同步到运行时副本。 */
(function(){
var GROUPS=[["general","通用"],["bot","员工"],["perm","权限"],["vault","保险库"],["usage","用量"]];
var cur="general";
var foldOpen={};
var pluginSt={open:false,loading:false,data:null,err:"",tries:0,timer:null};
var PLUGIN_STATUS={idle:"待命",disabled:"已停用",pending:"待激活",running:"激活中",done:"已完成",failed:"失败",unknown:"未知"};
function pluginNum(v){return v==null?"未知":v}
window.__jcCards=window.__jcCards||{};
window.__jcCards.plugin={
 snap:function(){var d=pluginSt.data||{};
  return{live:!!(window.JarvisAdapter&&JarvisAdapter.live),
   open:pluginSt.open,loading:pluginSt.loading,err:pluginSt.err,
   missing:!!d.missing,hasData:!!pluginSt.data,
   status:d.status||"",statusLabel:PLUGIN_STATUS[d.status]||PLUGIN_STATUS.unknown,
   total:String(pluginNum(d.total)),activated:String(pluginNum(d.activated)),
   pending:String(pluginNum(d.pending)),failed:String(pluginNum(d.failed)),
   failures:(d.failures||[]).map(function(f){
     return{pluginId:String(f.pluginId||"未知插件"),
       error:String(f.error||"未提供原因")}})}} ,
 bridge:{onAct:function(act){if(act==="pluginRetry")window.pluginRetry()},
  onPluginToggle:function(open){window.pluginToggle(open)},
  onFileUpload:function(){},onFileSearchInput:function(){},
  onFileSearch:function(){},onFileSearchAll:function(){}}};
function pluginLoad(){
 if(pluginSt.loading||!(window.JarvisAdapter&&JarvisAdapter.live&&JarvisAdapter.startupPlugins))return;
 pluginSt.loading=true;
 JarvisAdapter.startupPlugins().then(function(d){
  pluginSt.loading=false;pluginSt.data=d;pluginSt.err="";
  if(window.renderSettings)renderSettings();
  if(pluginSt.open&&(d.status==="running"||d.status==="pending")&&pluginSt.tries<30){
   pluginSt.tries++;clearTimeout(pluginSt.timer);
   pluginSt.timer=setTimeout(pluginLoad,2000);}
 }).catch(function(e){
  pluginSt.loading=false;pluginSt.err=_zhErr(e);
  if(window.renderSettings)renderSettings();});
}
window.pluginToggle=function(open){
 pluginSt.open=!!open;
 /* Beauty5 batch8: programmatic toggle must re-render when DOM
    disagrees (same class as batch7 onFold); manual toggle matches. */
 var el=document.querySelector('details[data-fold-id="plugin"]');
 if(el&&el.open!==pluginSt.open&&window.renderSettings)window.renderSettings();
 if(!open){clearTimeout(pluginSt.timer);return}
 if(!pluginSt.data&&!pluginSt.err)pluginLoad();
};
window.pluginRetry=function(){pluginSt.err="";pluginSt.tries=0;pluginLoad()};
function pointPref(k,d){var v=localStorage.getItem(k);return v===null?d:v}
window.setPointPref=function(k){
 var on=localStorage.getItem(k)!=="1";
 localStorage.setItem(k,on?"1":"0");
 window.renderSettings();
};
window.pointChatOpen=function(){
 if(document.querySelector(".point-bar"))return;
 var bar=document.createElement("div");bar.className="point-bar";
 var tip=document.createElement("span");
 tip.textContent="指点聊天：点击页面任意内容，或直接语音/打字提问";
 var x=document.createElement("button");
 x.setAttribute("aria-label","关闭指点聊天");x.textContent="✕";
 bar.appendChild(tip);bar.appendChild(x); document.body.appendChild(bar);
 var off=null;
 var close=function(){bar.remove();if(off){off();off=null}};
 x.onclick=close;
 function pick(e){
  if(bar.contains(e.target))return;
  e.preventDefault();e.stopPropagation();
  var t=((e.target.innerText||e.target.value||"")+"").trim().slice(0,80);
  close();
  var inp=document.body.classList.contains("mobile")
   ?document.getElementById("phInput"):document.getElementById("input");
  if(inp){inp.value=(t?("关于「"+t+"」："):"")+inp.value;inp.focus()}
  if(localStorage.getItem("jarvis-point-voice")==="1"){
   var vb=document.querySelector(".jc-mic");if(vb)vb.click()}
 }
 off=JarvisClean.onClick(pick,true);
};
JarvisClean.on(document,"keydown",function(e){
 if(localStorage.getItem("jarvis-point-chat")!=="1")return;
 var combo=localStorage.getItem("jarvis-point-combo")||"alt-space";
 var hit=(combo==="alt-space"&&e.altKey&&e.code==="Space")
  ||(combo==="ctrl-space"&&e.ctrlKey&&e.code==="Space")
  ||(combo==="alt-j"&&e.altKey&&e.code==="KeyJ");
 if(hit){e.preventDefault();window.pointChatOpen()}
});
window.setClearLocal=function(){
 if(!confirm("清除本机演示数据？员工名单与本机偏好会被清掉，后端数据不受影响。"))return;
 ["jarvis-avatar-studio-employees-v1","jarvis-companies-v1","jarvis-lang",
  "jarvis-datefmt","jarvis-enter-send","jarvis-reduce-motion","jarvis-perf-mode","jarvis-tz",
  "jarvis-approval-mode","jarvis-point-chat","jarvis-point-combo",
  "jarvis-point-voice","jarvis-bot-prefs-v1"]
  .forEach(function(k){try{localStorage.removeItem(k)}catch(e){}});
 toast("本机演示数据已清除，正在刷新");
 setTimeout(function(){location.reload()},600);
};
var APPR_TIERS=[["ask_first","先询问"],["run_all","全部运行"],["never_ask","从不询问"],["purchase_always","购买始终问"]];
var apprTierSt={loaded:false,loading:false,tier:"",err:"",busy:false};
function apprTierCode(v){for(var i=0;i<APPR_TIERS.length;i++){if(APPR_TIERS[i][0]===v||APPR_TIERS[i][1]===v)return APPR_TIERS[i][0]}return ""}
function apprTierLive(){return !!(window.JarvisAdapter&&JarvisAdapter.live&&JarvisAdapter.getApprovalTier)}
window.apprTierLoad=function(){
 if(!apprTierLive()||apprTierSt.loaded||apprTierSt.loading)return;
 apprTierSt.loading=true;apprTierSt.err="";
 JarvisAdapter.getApprovalTier().then(function(d){
  var local="";try{local=localStorage.getItem("jarvis-approval-mode")||""}catch(e){}
  var code=apprTierCode(local);
  var finish=function(tier){
   apprTierSt.tier=tier||"ask_first";apprTierSt.loaded=true;apprTierSt.loading=false;
   try{localStorage.removeItem("jarvis-approval-mode")}catch(e){}
   if(cur==="perm")window.renderSettings();
  };
  if(code&&!(d&&d.approval_tier_set)){
   /* 旧本地偏好一次性迁移到后端,迁完删本地,不双源 */
   return JarvisAdapter.putApprovalTier(code).then(function(r){
    finish((r&&r.approval_tier)||code);
    toast("审批档位已迁移到后端保存");
   });
  }
  finish(d&&d.approval_tier);
 }).catch(function(e){
  apprTierSt.loading=false;apprTierSt.err=_zhErr(e);
  if(cur==="perm")window.renderSettings();
 });
};
window.apprTierRetry=function(){apprTierSt.loaded=false;apprTierSt.err="";window.apprTierLoad();window.renderSettings()};
window.apprTierSet=function(code){
 code=apprTierCode(code);if(!code)return;
 if(!apprTierLive()){
  var label=APPR_TIERS.filter(function(t){return t[0]===code})[0][1];
  try{localStorage.setItem("jarvis-approval-mode",label)}catch(e){}
  toast("演示模式：审批档位只保存在本机，保留边界始终先问");window.renderSettings();return;
 }
 if(apprTierSt.busy)return;
 apprTierSt.busy=true;window.renderSettings();
 JarvisAdapter.putApprovalTier(code).then(function(r){
  apprTierSt.tier=(r&&r.approval_tier)||code;apprTierSt.loaded=true;
  apprTierSt.busy=false;apprTierSt.err="";
  try{localStorage.removeItem("jarvis-approval-mode")}catch(e){}
  toast("审批档位已保存到后端，对外发送/发布与保留边界始终先问");
  window.renderSettings();
 }).catch(function(e){
  apprTierSt.busy=false;apprTierSt.err=_zhErr(e);
  toast("审批档位保存失败："+_zhErr(e));
  window.renderSettings();
 });
};
function apprTierMount(){
 var el=document.getElementById("apprTierIsland");
 if(!el||!window.JarvisIslandsBoot)return;
 var live=apprTierLive();
 window.JarvisIslandsBoot.mountApprovalTierIsland(el,{
  live:live,loaded:apprTierSt.loaded,busy:apprTierSt.busy,err:apprTierSt.err,
  tier:live?apprTierSt.tier:(apprTierCode(localStorage.getItem("jarvis-approval-mode")||"")||"ask_first"),
  tiers:APPR_TIERS},
  {onChange:function(code){window.apprTierSet(code)},
   onRetry:function(){window.apprTierRetry()}})}
/* 设置五组结构化快照 + 意图桥：settings-island 唯一渲染面（旧
   body/html/tag/line HTML 字符串函数与属性动作分发已删）。业务
   状态仍 adapter/store 与各模块状态，island 不存业务数据。 */
/* 跟随系统主题（Hughes 2026-12-27 定版默认跟随系统）：未改设置
   （无值/垃圾值）与 system 同口径按系统解析，light/dark 手动固定
   尊重选择；system 时按
   prefers-color-scheme 解析，系统切换时实时跟随；light/dark
   为手动固定。boot 脚本同口径防闪烁。 */
function applyTheme(value){
 var dark=value==="dark"||(value==="system"&&window.matchMedia
  &&matchMedia("(prefers-color-scheme: dark)").matches);
 if(dark)document.documentElement.dataset.theme="dark";
 else delete document.documentElement.dataset.theme;
 /*beauty6-b150 titlebar*/var _tm=document.querySelector('meta[name="theme-color"]');
 if(_tm)_tm.content=dark?"#0f141b":"#f4f6f8"}
try{
 var _mq=matchMedia("(prefers-color-scheme: dark)");
 var _onMq=function(){if(localStorage.getItem("jarvis-theme")!=="light"&&localStorage.getItem("jarvis-theme")!=="dark")
  applyTheme("system")};
 if(_mq.addEventListener)_mq.addEventListener("change",_onMq);
 else if(_mq.addListener)_mq.addListener(_onMq);
}catch(e){}
/* 多窗口偏好同步（beauty6-b50，30类#26 残留）：另一窗口改主题/
   语言/日期/时区/开机模式后本窗口即时跟随，不等刷新；只应用
   不回写 localStorage/后端、不 toast（发起窗口已做），防乒乓；
   垃圾值忽略保现状。设置快照重读 localStorage 故重渲设置页。 */
function jcPrefStorageSync(e){
 if(!e)return;var v=e.newValue;
 if(e.key==="jarvis-theme"){
  if(v===null)v="system";if(v!=="dark"&&v!=="light"&&v!=="system")return;applyTheme(v);
 }else if(e.key==="jarvis-lang"){
  if(v!=="en"&&v!=="zh-CN")return;
  document.documentElement.lang=v==="en"?"en":"zh-CN";
  if(window.JarvisI18n)JarvisI18n.setLanguage(v);
 }else if(e.key!=="jarvis-datefmt"&&e.key!=="jarvis-tz"
  &&e.key!=="jarvis-boot-mode"&&e.key!=="jarvis-boot-sound")return;
 if(window.renderSettings)window.renderSettings();
}
JarvisClean.on(window,"storage",jcPrefStorageSync);
/* 账号设置真状态（beauty6-b18）：每日摘要/成本路由/离席锁从后端
   读真值显示，开关写后端确认后才更新，不盲切换。 */
var acctSet={loaded:false,loading:false,digest:null,cost:null,idle:null,err:"",busy:""};
function acctSetLoad(){
 if(acctSet.loaded||acctSet.loading)return;
 if(!(window.JarvisAdapter&&JarvisAdapter.live))return;
 acctSet.loading=true;
 JarvisAdapter.accountSettings().then(function(d){
  acctSet.digest=!!(d&&d.daily_digest_enabled);
  acctSet.cost=!!(d&&d.cost_routing_enabled);
  return JarvisAdapter.idleLockStatus?JarvisAdapter.idleLockStatus():null;
 }).then(function(d){
  if(d)acctSet.idle=(typeof d.idle_timeout_seconds==="number")?d.idle_timeout_seconds:null;
  acctSet.loaded=true;acctSet.loading=false;acctSet.err="";
  if(window.renderSettings)renderSettings();
 }).catch(function(e){
  acctSet.loading=false;acctSet.err=JarvisAdapter.errorText?JarvisAdapter.errorText(e):String(e);
  if(window.renderSettings)renderSettings()})}
function acctSetToggle(field){
 if(acctSet.busy)return;acctSet.busy=field;window.renderSettings();
 var cur=field==="daily_digest_enabled"?acctSet.digest:acctSet.cost;
 var patch={};patch[field]=!cur;
 JarvisAdapter.updateAccountSettings(patch).then(function(d){
  acctSet.digest=!!(d&&d.daily_digest_enabled);
  acctSet.cost=!!(d&&d.cost_routing_enabled);
  acctSet.busy="";toast((field==="daily_digest_enabled"?"每日摘要":"成本路由")
   +"已"+(patch[field]?"开启":"关闭")+"（后端已确认）");window.renderSettings();
 }).catch(function(e){acctSet.busy="";
  toast("保存失败："+(JarvisAdapter.errorText?JarvisAdapter.errorText(e):e));
  window.renderSettings()})}
/* beauty6-b23 后端所有前端体现: 没体现5族状态+动作
   (图片理解/多端同步/技术运维/信任状态/工作区名字)。
   状态只读后端真值, 动作写后端确认后才更新, 未连接诚实标注。 */
var b23St={loaded:false,loading:false,multimodal:"",sync:"",
 syncEnabled:null,workspace:"",msg:"",busy:""};
function b23Brief(d,n){try{return JSON.stringify(d).slice(0,n||240)}
 catch(e){return String(d).slice(0,n||240)}}
function b23Load(){
 if(b23St.loaded||b23St.loading)return;
 if(!(window.JarvisAdapter&&JarvisAdapter.live))return;
 b23St.loading=true;
 Promise.allSettled([JarvisAdapter.multimodalStatus(),
  JarvisAdapter.syncStatus(),JarvisAdapter.workspaceName()])
 .then(function(rs){
  var mm=rs[0],sy=rs[1],ws=rs[2];
  b23St.multimodal=mm.status==="fulfilled"
   ?"本机识别引擎状态："+b23Brief(mm.value,200)
   :"读取失败："+(JarvisAdapter.errorText?JarvisAdapter.errorText(mm.reason):mm.reason);
  if(sy.status==="fulfilled"){var d=sy.value||{};
   b23St.syncEnabled=d.enabled===true;
   b23St.sync="同步"+(b23St.syncEnabled?"已开启":"未开启")
    +" · 对端 "+((d.peers||[]).length)+" 台"
    +(d.last_sync_at?" · 上次同步 "+String(d.last_sync_at).slice(0,16):"");
  }else b23St.sync="读取失败："
   +(JarvisAdapter.errorText?JarvisAdapter.errorText(sy.reason):sy.reason);
  b23St.workspace=ws.status==="fulfilled"
   ?"当前名字："+((ws.value&&(ws.value.lockup||ws.value.name_zh))||"—")
   :"读取失败："+(JarvisAdapter.errorText?JarvisAdapter.errorText(ws.reason):ws.reason);
  b23St.loaded=true;b23St.loading=false;
  if(window.renderSettings)renderSettings()})}
function b23Action(act,p){
 p=p||{};
 if(!(window.JarvisAdapter&&JarvisAdapter.live)){
  b23St.msg="还没连接后端，连接后才能用这一项，不显示假结果。";
  window.renderSettings();return}
 if(b23St.busy)return;
 var A=JarvisAdapter,run=null,label="";
 if(act==="perceive"){if(!p.file){b23St.msg="先选一张图片或一段音频/视频再理解。";window.renderSettings();return}
  label="图片理解";run=A.multimodalPerceive(p.file,p.note||"")}
 else if(act==="sync-toggle"){label=b23St.syncEnabled?"关闭多端同步":"开启多端同步";
  run=A.syncEnable(!b23St.syncEnabled)}
 else if(act==="sync-token"){label="生成配对令牌";run=A.syncPairingToken()}
 else if(act==="sync-peer"){label="登记对端";
  run=A.syncAddPeer(p.name,p.url,p.token)}
 else if(act==="sync-run"){label="立即同步";run=A.syncRun(p.peer||"")}
 else if(act==="tech-log"){label="日志分析";
  run=A.techOpsLogAnalyze(curSpaceId(),
   String(p.lines||"").split("\n").filter(Boolean))}
 else if(act==="tech-api"){label="接口调试";
  run=A.techOpsApiDebug(curSpaceId(),p.method||"GET",p.url)}
 else if(act==="tech-db"){label="只读查询";
  run=A.techOpsDbQuery(curSpaceId(),p.db,p.sql)}
 else if(act==="trust"){label="信任状态";run=A.trustStatus(p.entity)}
 else if(act==="workspace-name"){label="保存工作区名字";
  run=A.workspaceNameSet(p.nameZh,p.nameEn||"")}
 else return;
 b23St.busy=act;b23St.msg=label+"中…";window.renderSettings();
 run.then(function(d){
  b23St.busy="";
  if(act==="sync-token")b23St.msg="配对令牌（只显示这一次，抄到另一台设备登记）："
   +((d&&d.token)||"后端未返回")+"。"+((d&&d.note)||"");
  else b23St.msg=label+"完成（后端已确认）："+b23Brief(d,300);
  b23St.loaded=false;b23Load();window.renderSettings();
 }).catch(function(e){b23St.busy="";
  b23St.msg=label+"失败："+(A.errorText?A.errorText(e):e);
  window.renderSettings()})}
function settingsSnapshot(){
 var live=!!(window.JarvisAdapter&&JarvisAdapter.live);
 if(live)acctSetLoad();
 return {cur:cur,live:live,foldOpen:foldOpen,
  prefs:{datefmt:(window.jcDateFmt?jcDateFmt():(localStorage.getItem("jarvis-datefmt")||"iso")),
   tz:localStorage.getItem("jarvis-tz")||"America/Tijuana",
   motion:window.JarvisPerf?JarvisPerf.manualReduced()
    :document.body.classList.contains("reduce-motion"),
   perfFull:window.JarvisPerf?JarvisPerf.mode()==="full":false,
   perfTier:window.JarvisPerf?JarvisPerf.tier():"full",
   enterSend:localStorage.getItem("jarvis-enter-send")!=="0",
   pointChat:localStorage.getItem("jarvis-point-chat")==="1",
   pointCombo:localStorage.getItem("jarvis-point-combo")||"alt-space",
   pointVoice:localStorage.getItem("jarvis-point-voice")==="1",
   theme:(function(){var t=localStorage.getItem("jarvis-theme");return t==="dark"||t==="light"?t:"system"})(),
   lang:localStorage.getItem("jarvis-lang")==="en"?"en":"zh-CN",
   bootMode:(function(){var b=localStorage.getItem("jarvis-boot-mode");
    return b==="simple"||b==="off"?b:"on"})(),
   bootSound:localStorage.getItem("jarvis-boot-sound")==="on"?"on":"off",
   digest:acctSet.digest,costRouting:acctSet.cost,
   idleLock:acctSet.idle,acctErr:acctSet.err,acctBusy:acctSet.busy},
  modelDefaultDesc:(function(){
   if(!live)return "新员工默认使用的模型（还没连接后端，连接后显示真实默认）";
   var nameOf=function(pk){if(!pk)return "";
    var ps=(typeof providers!=="undefined")?providers:[];
    for(var i=0;i<ps.length;i++){var ms=ps[i].models||[];
     for(var j=0;j<ms.length;j++)if(ms[j]&&ms[j].model_pk===pk)
      return (ps[i].display_name||ps[i].provider_type)+" · "+(ms[j].upstream_model_id||"");}
    return "已设置（模型不在当前空间列表）"};
   var d=nameOf(window.__mhGlobalPk),f=nameOf(window.__mhFallbackPk);
   if(!d)return "新员工默认使用的模型：尚未设置全局默认，去连接模型设置";
   return "新员工默认使用的模型：默认 "+d+(f?" · 备用 "+f:" · 未设置备用")})(),
  apprDesc:"员工做事前要不要先问你"
   +(live?(apprTierSt.loaded?"（后端保存，重启保留）"
    :(apprTierSt.err?"（读取失败："+apprTierSt.err+"）":"（正在读取后端档位…）")):""),
  ops:live?opsSnapshot():null,
  legacy:window.legacyClaimSnapshot?legacyClaimSnapshot():null,
  exportClaim:window.exportClaimSnapshot?exportClaimSnapshot():null,
  p35:window.p35Snapshot?p35Snapshot():null,
  ops35:window.p35OpsSnapshot?p35OpsSnapshot():null,
  pwa:window.pwaSnapshot?pwaSnapshot():null,
  pair:window.pairSnapshot?pairSnapshot():null,
  b23:(function(){if(live)b23Load();return{multimodal:b23St.multimodal,sync:b23St.sync,syncEnabled:b23St.syncEnabled,workspace:b23St.workspace,msg:b23St.msg,busy:b23St.busy}})()}}
var settingsBridge={
 onGroup:function(g){window.setGroup(g)},
 onFold:function(id,open){
  if(foldOpen[id]===open)return;foldOpen[id]=open;
  if(id==="system"&&open&&!opsSt.loaded)opsLoad();
  if(id==="p35f"&&open&&window.p35fHealthStart)p35fHealthStart();
  /* Beauty5 batch7: programmatic open (settings deep-search anchor)
     must re-render, else the details stays closed while state says
     open. Manual toggle already matches DOM, so no render there. */
  var el=document.querySelector('details[data-fold-id="'+id+'"]');
  if(el&&el.open!==open&&window.renderSettings)window.renderSettings()},
 onPref:function(key,value){
  if(key==="jarvis-tz"){window.setTzSync(value);window.renderSettings();return}
  try{localStorage.setItem(key,value)}catch(e){}
  if(key==="jarvis-theme"){applyTheme(value);toast(value==="dark"?"已切换深色外观":value==="system"?"已跟随系统外观":"已切换浅色外观");window.renderSettings();
   if(window.JarvisAdapter&&JarvisAdapter.live)JarvisAdapter.updateAccountSettings({theme:value==="system"?null:value}).catch(function(e){toast("主题同步后端失败："+JarvisAdapter.errorText(e)+"（本机选择已保存）")});return}
  if(key==="jarvis-lang"){document.documentElement.lang=value==="en"?"en":"zh-CN";if(window.JarvisI18n)JarvisI18n.setLanguage(value);toast("语言已保存");window.renderSettings();
   if(window.JarvisAdapter&&JarvisAdapter.live)JarvisAdapter.updateAccountSettings({language:value==="en"?"en":"zh"}).catch(function(e){toast("语言同步后端失败："+JarvisAdapter.errorText(e)+"（本机选择已保存）")});return}
  if(key==="jarvis-boot-mode"){toast("开机动画已保存");window.renderSettings();return}
  if(key==="jarvis-boot-sound"){toast("开机音效已保存");window.renderSettings();return}
  if(key==="jarvis-idle-lock"){
   if(!(window.JarvisAdapter&&JarvisAdapter.live&&JarvisAdapter.idleLockSet)){toast("还没连接后端，离席锁未保存");window.renderSettings();return}
   JarvisAdapter.idleLockSet(Number(value)).then(function(d){
    acctSet.idle=(d&&typeof d.idle_timeout_seconds==="number")?d.idle_timeout_seconds:Number(value);
    toast(acctSet.idle?"离席锁已保存（后端已确认）":"离席锁已关闭（后端已确认）");
    window.renderSettings()}).catch(function(e){
    toast("离席锁保存失败："+JarvisAdapter.errorText(e));window.renderSettings()});
   return}
  if(key==="jarvis-datefmt"){toast("日期格式已保存");window.renderSettings()}},
 onTogglePref:function(key){
  if(key==="jarvis-reduce-motion"){window.setMotion();return}
  if(key==="jarvis-perf-full"){window.setPerfFull();return}
  if(key==="jarvis-enter-send"){window.setToggle(key);return}
  if(key==="jarvis-daily-digest"){acctSetToggle("daily_digest_enabled");return}
  if(key==="jarvis-cost-routing"){acctSetToggle("cost_routing_enabled");return}
  window.setPointPref(key)},
 onGo:function(view){
  window.setGo(document.body.classList.contains("mobile")?"phShow":"show",view)},
 onSimple:function(act){
  if(act==="search"&&window.jcGlobalSearch)jcGlobalSearch();
  else if(act==="notify"&&window.jcOpenNotify)jcOpenNotify();
  else if(act==="approvals"&&window.JarvisClean&&JarvisClean.ownerSummary&&JarvisClean.ownerSummary.openApprovals)JarvisClean.ownerSummary.openApprovals();
  else if(act==="point-open")window.pointChatOpen();
  else if(act==="export")window.setExport();
  else if(act==="clear-local")window.setClearLocal();
  else if(act==="routines"&&window.openRoutinesPage)openRoutinesPage();
  else if(act==="devices"){cur="general";foldOpen.pair=true;window.renderSettings();
  setTimeout(function(){var el=document.querySelector(
   'details[data-fold-id="pair"]');
   if(el&&el.offsetParent!==null)el.scrollIntoView({block:"start"})},80)}},
 onImport:function(file){window.setImport(file)},
 onOps:function(act,id){opsAction(act,id||"")},
 onFAction:function(a,p){return window.jcFActionDispatch?jcFActionDispatch(a,p):Promise.reject(new Error("管理分发未就绪"))},
 onHAction:function(a,p){return window.jcHActionDispatch?jcHActionDispatch(a,p):Promise.reject(new Error("管理分发未就绪"))},
 onIAction:function(a,p){return window.jcIActionDispatch?jcIActionDispatch(a,p):Promise.reject(new Error("管理分发未就绪"))},
 onLegacy:function(act,kind,id,spaceId){
  if(window.legacyAction)legacyAction(act,kind,id,spaceId)},
 onExportClaim:function(act,kind,id,owner){
  if(window.exportClaimAction)exportClaimAction(act,kind,id,owner)},
 onP35:function(group,kind,value){if(window.p35Action)p35Action(group,kind,value)},
 onP35Ops:function(p){return window.p35OpsAction?p35OpsAction(p):undefined},
 onPair:function(act,a,b){if(window.pairAction)pairAction(act,a,b)},
 onPwa:function(act){if(window.pwaAction)pwaAction(act)},
 onB23:function(act,p){b23Action(act,p)},
 onOwnerAction:function(a,p){
  if(!window.jcOwnerActionDispatch)
   return Promise.reject(new Error("主人隐私/语音管理未就绪，请重新打开设置页"));
  return window.jcOwnerActionDispatch(a,p)},
 onEAction:function(a,p){return window.jcEActionDispatch(a,p)}};
window.setGroup=function(g){cur=g;if(window.jcClosePops)jcClosePops();
 window.renderSettings()};
var opsSt={rssSubs:[],rssEntries:[],rssMsg:"",triageItems:[],triageMsg:"",triageErr:"",loaded:false,health:null,healthErr:"",subsystems:null,subsystemsErr:"",scheduler:null,schedulerErr:"",tracing:null,tracingErr:"",notify:null,notifyErr:"",mediaTools:null,mediaToolsErr:"",logs:null,logsErr:"",egress:null,egressErr:"",identity:null,identityErr:"",plugins:null,pluginsErr:"",fleet:null,fleetErr:"",routing:null,routingErr:"",daily:null,dailyErr:"",ranking:null,rankingErr:"",inbox:null,inboxErr:"",kb:null,kbErr:"",kbScoped:false,kbDetail:"",kbDocs:"",memGraph:null,memGraphErr:"",memGraphScoped:false,identityDetail:"",identityPerms:"",readyDetail:"",desktopDetail:"",ledger:null,ledgerErr:"",skillRun:null,skillRunErr:"",routineRun:null,routineRunErr:"",auditTrend:null,auditTrendErr:"",about:null,up:null,upErr:"",backup:null,list:null,audit:null,auditErr:"",devices:null,err:"",confirm:"",pair:"",busy:""};
function _zhErr(e){var _code=e&&e.code;if(_code==="ops_locked")return "操作台已锁定，先到设置里解锁操作台再接管或操作";if(_code==="not_owner")return "只有 Hughes（Owner）能用操作台和接管功能";return window.JarvisAdapter?JarvisAdapter.errorText(e):((e&&e.message)||"操作失败")}
function opsEsc(x){return String(x==null?"":x).replace(/[<>&"]/g,function(c){return{"<":"&lt;",">":"&gt;",'&':"&amp;",'"':"&quot;"}[c]})}
/* 结构化快照供 settings-island（旧 opsRender HTML 字符串已删）。 */
function opsUpdateView(){
 var d=opsSt.up;
 if(opsSt.upErr)return{state:"error",tag:"读取失败",
  text:"读不到更新状态："+opsSt.upErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回更新状态":"正在读取…"};
 var st={idle:"空闲",checking:"检查中",applying:"升级中",
  available:"有可用更新",applied:"已升级",
  rolled_back:"已回滚",failed:"升级失败"}[d.state]||"状态未知";
 var lc=d.last_check||{},lo=d.last_operation||null;
 var bk=d.backup||{};
 var bkCount=Number(bk.backup_count||0);
 var text="当前 "+(d.current_version||"未知")
  +" · 最新 "+(d.latest_version||"未查到")
  +(d.update_available?" · 有可用更新":"")
  +" · 状态 "+st
  +(d.channel?(" · 通道 "+(d.channel==="stable"?"稳定版":"其他")):"")
  +(lc.checked_at?(" · 上次检查 "+String(lc.checked_at).slice(0,10)
    +(lc.offline?"（离线未完成）":"")):" · 尚未检查")
  +(lo?(" · 上次操作 "+(lo.kind==="rollback"?"回滚":"升级")
    +" "+({completed:"已完成",failed:"失败",
      rolled_back:"已回滚"}[lo.status]||"状态未知")
    +(lo.created_at?(" "+String(lo.created_at).slice(0,10)):"")):"")
  +" · 升级备份 "+bkCount+" 份"
  +(bk.last_backup_at?(" · 上次备份 "
    +String(bk.last_backup_at).slice(0,10)):"")
  +(bk.cross_disk?" · 跨盘备份":bk.same_volume?" · 备份与数据同盘":"")
  +" · 只读计数不摊路径与名单，检查走本行按钮、不自动安装";
 if(d.state==="failed"||d.error)
  return{state:"warning",tag:"升级失败",text:text};
 if(d.state==="rolled_back")
  return{state:"warning",tag:"已回滚",text:text};
 if(d.state==="applying")
  return{state:"warning",tag:"升级中",text:text};
 if(d.update_available||d.state==="available")
  return{state:"warning",tag:"有可用更新",text:text};
 if(d.state==="checking")
  return{state:"warning",tag:"检查中",text:text};
 if(d.source_configured===false)
  return{state:"warning",tag:"未配置更新源",text:text};
 if(bk.available===false)
  return{state:"warning",tag:"备份未启用",text:text};
 if(bk.same_volume)
  return{state:"warning",tag:"备份与数据同盘",text:text};
 if(bkCount<=0)
  return{state:"warning",tag:"暂无升级备份",text:text};
 return{state:"ok",
  tag:d.latest_version?"已是最新":"状态正常",text:text};
}
function opsEvolutionView(){
  var d=opsSt.evolution;
  if(opsSt.evolutionErr)return{state:"error",tag:"读取失败",
   text:"读不到进化中心："+opsSt.evolutionErr};
  if(!d)return{state:"loading",tag:"读取中",
   text:opsSt.loaded?"后端未返回进化中心":"正在读取…"};
  return{state:"ok",tag:"分级审批",
   text:"自改代码提案 "+(d.total||0)+" 个 · 待处理 "+(d.pending||0)
    +" · 已应用 "+(d.applied||0)+" · 沙盒演练通过 "+(d.rehearsed||0)
    +" · 决策回放验真 "+(d.replay_ok||0)+" · 核心/安全/动钱类须你批准"};
}
function opsTwinView(){
  var d=opsSt.twin;
  if(opsSt.twinErr)return{state:"error",tag:"读取失败",
   text:"读不到推演与孪生："+opsSt.twinErr};
  if(!d)return{state:"loading",tag:"读取中",
   text:opsSt.loaded?"后端未返回推演与孪生":"正在读取…"};
  var c=(d.summary&&d.summary.counts)||{};
  return{state:"ok",tag:"同意才记",
   text:"情景推演可比多方案成本/交期/风险 · 决策风格 "+(c.decision_style||0)
    +" 条 · 关系 "+(c.relationship||0)+" 条 · 边界 "+(c.boundary||0)
    +" 条 · 只记你允许记的，可查可删"};
}
function opsBeSuggestCView(){
  var d=opsSt.beC;
  if(opsSt.beCErr)return{state:"error",tag:"读取失败",text:"读不到迁移与投递状态："+opsSt.beCErr};
  if(!d)return{state:"loading",tag:"读取中",text:opsSt.loaded?"后端未返回状态":"正在读取…"};
  var w=d.webhook_deliveries||{};
  return{state:(w.dead>0?"warning":"ok"),tag:"五面已接",
   text:"整包验证 · 插件套件 · Webhook 待投 "+(w.pending||0)+" 已投 "+(w.delivered||0)+" 死信 "+(w.dead||0)+" · 邮件日历 · 浏览器隔离"};
}
function opsRssView(){
 var d=opsSt.rss;
 if(opsSt.rssNoSpace)return{state:"warning",tag:"先选空间",
  text:"订阅监测按空间看，先选一个空间再读，不空打后端"};
 if(opsSt.rssErr)return{state:"error",tag:"读取失败",
  text:"读不到订阅监测："+opsSt.rssErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回订阅监测":"正在读取…"};
 var text="订阅源 "+Number(d.subscriptions||0)+" 个 · 条目 "
  +Number(d.entries||0)+" 条"
  +(d.latest_title?" · 最近："+String(d.latest_title).slice(0,40):"")
  +(Number(d.failing||0)>0?" · "+Number(d.failing)+" 个源拉取失败":"")
  +" · 新条目只提醒，不代对外发送";
 if(Number(d.failing||0)>0)return{state:"warning",tag:"有源失败",text:text};
 if(Number(d.entries||0)>0)return{state:"ok",tag:"有新条目",text:text};
 return{state:"ok",tag:"监测中",text:text};
}
function opsTriageView(){
 if(opsSt.triageErr)return{state:"error",tag:"读取失败",
  text:"读不到外部请求分诊："+opsSt.triageErr};
 var items=opsSt.triageItems||[];
 var active=items.filter(function(x){return x.status!=="archived"&&x.status!=="sent"});
 var attn=items.filter(function(x){return x.attention}).length;
 var text="待处理 "+active.length+" 条 · 共 "+items.length+" 条"
  +(attn?" · "+attn+" 条含指令性文本已旗标":"")
  +" · 分类/要点/草稿已备，对外发送恒审批";
 if(attn)return{state:"warning",tag:"需注意",text:text};
 return{state:"ok",tag:"分诊",text:text};
}
function opsTriageItemsView(){
 return (opsSt.triageItems||[]).slice(0,50).map(function(x){
  return{id:String(x.id||""),title:String(x.title||"（无标题）"),
   sender:String(x.sender||""),category:String(x.category||"other"),
   priority:String(x.priority||"normal"),status:String(x.status||"new"),
   points:(x.points||[]).map(String),draft:String(x.draft_reply||""),
   todo:String(x.todo||""),approvalId:String(x.approval_id||""),
   attention:!!x.needs_owner_attention}})}
function triageCall(act,payload){
 var A=window.JarvisAdapter;return A.opsTriage(curSpaceId(),act,payload)}
function triageReload(msg){
 return triageCall("list").then(function(d){
  opsSt.triageItems=(d&&d.items)||[];opsSt.triageErr="";opsSt.busy="";
  if(msg)opsSt.triageMsg=msg;opsRender()})}
function triageFail(e){opsSt.busy="";
 opsSt.triageMsg="操作失败："+_zhErr(e);opsRender()}
function opsEnterpriseMailView(){
 var d=opsSt.enterpriseMail;
 if(opsSt.mailNoSpace)return{state:"warning",tag:"先选空间",
  text:"企业邮箱按空间看，先选一个空间再读，不空打后端"};
 if(opsSt.enterpriseMailErr)return{state:"error",tag:"读取失败",
  text:"读不到企业邮箱："+opsSt.enterpriseMailErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回企业邮箱":"正在读取…"};
 return{state:"ok",tag:"可连接",
  text:"通用邮箱（IMAP 收信 / SMTP 发信）已接通 · 密码只用于本次连接不存储 · 发信恒经你审批"};
}
function opsSelfHealView(){
 var d=opsSt.selfHeal;
 if(opsSt.selfHealErr)return{state:"error",tag:"读取失败",
  text:"读不到故障自愈看护："+opsSt.selfHealErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回故障自愈看护":"正在读取…"};
 var comps=d.components||[];
 var bad=comps.filter(function(c){return c.state!=="ok"});
 var text=comps.map(function(c){return c.label+" "+c.state}).join(" · ")
  +" · 死了有界自动拉起，急停时不拉，事故入账";
 if(d.overall==="down")return{state:"error",tag:"有组件倒下",text:text};
 if(bad.length)return{state:"warning",tag:"部分异常",text:text};
 return{state:"ok",tag:"看护正常",text:text};
}
function opsRedteamView(){
  var d=opsSt.redteam;
  if(opsSt.redteamErr)return{state:"error",tag:"读取失败",
   text:"读不到自我安检："+opsSt.redteamErr};
  if(!d)return{state:"loading",tag:"读取中",
   text:opsSt.loaded?"后端未返回自我安检":"正在读取…"};
  if(d.state==="never_run")return{state:"warning",tag:"尚未运行",
   text:"每日自动自查越权、泄密、绕审批、跨空间；首次运行在今晚排程"};
  if(d.state==="error")return{state:"error",tag:"安检出错",
   text:"安检自身出错（"+(d.errors||[]).join("、")+"），已进重试/死信，不冒充通过"};
  if(d.state==="findings")return{state:"warning",tag:"发现问题",
   text:"查出 "+(d.findings||0)+" 个问题（"+(d.finding_checks||[]).join("、")
    +"），已自动建修复任务 "+(d.tasks_created||0)+" 个"};
  return{state:"ok",tag:"安检通过",
   text:"越权、泄密、绕审批、跨空间四类自查全过 · 检查 "
    +(d.checks_run||0)+" 类 · 发现 0"};
}
function opsRadarView(){
 var d=opsSt.radar;
 if(opsSt.radarErr)return{state:"error",tag:"读取失败",
  text:"读不到机会风险雷达："+opsSt.radarErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回机会风险雷达":"正在读取…"};
 var text="盯守信号 "+Number(d.signals||0)+" 条 · 机会 "
  +Number(d.opportunities||0)+" · 风险 "+Number(d.risks||0)
  +" · 留意 "+Number(d.watches||0)
  +" · 待你批准 "+Number(d.awaiting_approval||0)
  +" · 先备方案再提醒，不代执行";
 if(Number(d.risks||0)>0)return{state:"warning",tag:"有风险",text:text};
 if(Number(d.opportunities||0)>0)return{state:"ok",tag:"有机会",text:text};
 return{state:"ok",tag:"盯守中",text:text};
}
function opsFederationView(){
  var d=opsSt.federation;
  if(d&&d.unavailable)return{state:"warning",tag:"尚未接通",
   text:"外部协作与成本路由尚未接通后端，不显示假状态；对外发送永远先审批"};
  if(opsSt.federationErr)return{state:"error",tag:"读取失败",
   text:"读不到外部协作状态："+opsSt.federationErr};
  if(!d)return{state:"loading",tag:"读取中",
   text:opsSt.loaded?"后端未返回外部协作状态":"正在读取…"};
  var q=d.routing_quality||{},j=q.judgement||{};
  var verdict={improved:"轻档质量可信达标",regressed:"轻档质量跌破八成已停降级",
   inconclusive:"轻档样本还判不准",insufficient:"轻档样本不足"}[j.verdict]||"未知";
  var text="外部 AI 对端 "+Number(d.peers||0)+" 个 · 谈事 "
   +Number(d.negotiations||0)+" 条 · 待你批准 "
   +Number(d.pending_approval||0)+" · 已发送 "+Number(d.sent||0)
   +" · 对外发送永远先审批 · 成本路由："+verdict
   +(q.estimated_savings_usd!=null
     ?" · 估算已省 $"+Number(q.estimated_savings_usd).toFixed(4)
     :" · 节省未知价不报 0");
  if(j.verdict==="regressed")return{state:"warning",tag:"已停降级",text:text};
  return{state:"ok",tag:"审批把关",text:text};
}
function opsGoldenView(){
  var d=opsSt.golden;
  if(opsSt.goldenErr)return{state:"error",tag:"读取失败",
   text:"读不到黄金回归："+opsSt.goldenErr};
  if(!d)return{state:"loading",tag:"读取中",
   text:opsSt.loaded?"后端未返回黄金回归":"正在读取…"};
  function fmt(v){return v==null?"暂无":(Math.round(Number(v)*1000)/10)+"%"}
  var when=d.last_run_at?new Date(Number(d.last_run_at)*1000):null;
  var text="黄金考题 "+Number(d.cases||0)+" 道 · 基线分 "+fmt(d.baseline_score)
   +(d.baseline_model?("（"+d.baseline_model+"）"):"")
   +" · 最近分 "+fmt(d.last_score)
   +(d.last_model?(" · 答题模型 "+d.last_model):"")
   +((when&&!isNaN(when))?(" · 上次运行 "+when.toISOString().slice(0,10)):" · 尚未运行")
   +" · 只读计数不摊考题名单，分数回落即阻断换模型/技能/升级";
  if(d.blocked)return{state:"warning",tag:"已阻断",text:text};
  if(d.last_score==null)return{state:"warning",tag:"尚未运行",text:text};
  if(d.baseline_score!=null&&Number(d.last_score)<Number(d.baseline_score))
   return{state:"warning",tag:"分数回落",text:text};
  return{state:"ok",tag:"回归通过",text:text};
}
function opsLearningView(){
 var d=opsSt.learning;
 if(opsSt.learningErr)return{state:"error",tag:"读取失败",
  text:"读不到学习成效："+opsSt.learningErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回学习成效":"正在读取…"};
 var j=d.approval_judgement||{};
 var verdict={improved:"批准率可信高于五成",regressed:"批准率可信低于五成",
  inconclusive:"样本还判不准",insufficient:"样本不足"}[j.verdict]||"未知";
 var text="自学草稿 "+Number(d.learned_total||0)+" 份 · 已批准 "
  +Number(d.approved||0)+" · 已拒绝 "+Number(d.rejected||0)
  +" · 待审 "+Number(d.pending||0)+" · 判定："+verdict
  +(j.rate!=null?"（批准率 "+Math.round(j.rate*100)+"%）":"")
  +" · 只读计数不摊草稿名单，审核走技能页";
 if(j.verdict==="improved")return{state:"ok",tag:"学习有效",text:text};
 if(j.verdict==="regressed")return{state:"warning",tag:"学习待改进",text:text};
 return{state:"warning",tag:verdict,text:text};
}
function opsMemorySleepView(){
 var d=opsSt.memorySleep;
 if(opsSt.memorySleepErr)return{state:"error",tag:"读取失败",
  text:"读不到记忆睡眠整理："+opsSt.memorySleepErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回记忆睡眠整理":"正在读取…"};
 if(!d.ran)return{state:"warning",tag:"尚未整理",
  text:"本空间记忆 "+Number(d.total_entries||0)+" 条 · 每夜 03:45 自动整理"
   +"（合并重复、删过期、沉淀偏好决定）· 只读计数不摊记忆内容"};
 return{state:"ok",tag:"夜间整理",
  text:"上次整理 "+String(d.ran_at||"").slice(0,16).replace("T"," ")
   +" · 扫描 "+Number(d.scanned||0)+" 条 · 合并重复 "
   +Number(d.merged_away||0)+" 条 · 删过期 "+Number(d.expired_removed||0)
   +" 条 · 沉淀偏好决定 "+Number(d.preference_sedimented||0)
   +" 组 · 现有记忆 "+Number(d.total_entries||0)
   +" 条 · 只读计数不摊记忆内容"};
}
/* 审计日志查看器行（脱敏）：只摊时间/动作枚举/分类/详情项数，
   不摊操作者/对象/详情原串；与计数行共用 opsAudit 单通道数据。 */
function opsAuditLines(){
 var d=opsSt.audit;
 var rows=(d&&Array.isArray(d.entries))?d.entries:[];
 return rows.map(function(x){
  var a=String((x&&x.action)||"");
  var cat=a.indexOf("a3m.member.")===0?"member"
   :a.indexOf("a3m.bot.")===0?"bot"
   :a.indexOf("a3m.absorption.")===0?"absorb":"other";
  var det=(x&&x.details&&typeof x.details==="object")
   ?Object.keys(x.details).length:0;
  return {ts:String((x&&x.created_at)||"").replace("T"," ").slice(0,19),
   action:a,cat:cat,detailCount:det}});
}
function opsAuditRecordView(){
 var d=opsSt.audit;
 if(opsSt.auditErr){
  var err=opsSt.auditErr;
  if(err.indexOf("没有权限")>=0
   ||err.indexOf("A3M_OWNER_ONLY")>=0)
   return{state:"not_owner",tag:"仅主账号可见",
    text:"读不到审计记录：仅主账号可见，当前账号无权读取"};
  return{state:"error",tag:"读取失败",
   text:"读不到审计记录："+err};}
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回审计记录":"正在读取…"};
 var rows=Array.isArray(d.entries)?d.entries:[];
 var total=Number(d.count!=null?d.count:rows.length);
 function n(pre){return rows.filter(function(x){
  return String((x&&x.action)||"").indexOf(pre)===0}).length}
 var member=n("a3m.member."),bot=n("a3m.bot.");
 var absorb=n("a3m.absorption.");
 var other=rows.length-member-bot-absorb;
 var latest=rows.length&&rows[0].created_at
  ?String(rows[0].created_at).slice(0,10):"";
 var capped=total>=500;
 var text="最近审计记录 "+total+" 条"
  +"（单次读取上限 500 条）· 成员操作 "+member
  +" 条 · Bot 操作 "+bot+" 条 · 记忆吸收 "+absorb
  +" 条 · 其他 "+other+" 条"
  +(latest?(" · 最近一条 "+latest):"")
  +" · 只读计数不摊操作者与对象名单，趋势走上方审计趋势行";
 if(capped)return{state:"warning",
  tag:"已达读取上限",text:text};
 return{state:"ok",
  tag:total>0?"审计正常":"暂无审计记录",text:text};
}
function opsBrowserSyncView(){
 var b=opsSt.backup;
 if(!b||!b.protection)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回加密状态":"正在读取…"};
 var pr=b.protection,br=pr.browser||{};
 function n(v){return v==null?"测不到":Number(v)}
 var text="备份已加密 "+n(pr.backup_encrypted)+" 份 · 未加密 "
  +n(pr.backup_plain)+" 份 · 同步"
  +(pr.sync_enabled==null?"状态测不到":pr.sync_enabled?"已开启":"未开启")
  +"（对端 "+n(pr.sync_peers)+" 台 · 令牌机器绑定 "
  +n(pr.sync_token_wrapped)+" 台 · 明文旧令牌 "
  +n(pr.sync_token_plaintext)+" 台 · 传输 X25519+AES-GCM 信封）"
  +" · 浏览器引擎 Playwright "
  +(br.engine_available==null?"测不到":br.engine_available?"可用":"未安装")
  +"（会话 "+n(br.sessions_started)+" 个在跑 · 标签 "+n(br.tabs)
  +" 个 · 下载 "+n(br.downloads)+" 份）"
  +" · 只读计数不摊名单";
 if(Number(pr.backup_plain||0)>0||Number(pr.sync_token_plaintext||0)>0)
  return{state:"warning",tag:"有明文风险",text:text};
 if(br.engine_available===false)
  return{state:"warning",tag:"浏览器引擎未安装",text:text};
 if(pr.sync_enabled===false)
  return{state:"ok",tag:"同步未开启",text:text};
 return{state:"ok",tag:"加密正常",text:text};
}
function opsBackupSnapView(){
 var d=opsSt.list;
 if(opsSt.listErr)return{state:"error",tag:"读取失败",
  text:"读不到备份清单："+opsSt.listErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回备份清单":"正在读取…"};
 var backups=Array.isArray(d.backups)?d.backups
  :(Array.isArray(d.items)?d.items:[]);
 var snapshots=Array.isArray(d.snapshots)?d.snapshots:[];
 var backupCount=Number(d.backup_count!=null
  ?d.backup_count:backups.length);
 var snapshotCount=Number(d.snapshot_count!=null
  ?d.snapshot_count:snapshots.length);
 var all=backups.concat(snapshots);
 var encrypted=all.filter(function(x){return x&&x.encrypted}).length;
 var plain=all.length-encrypted;
 var bytes=all.reduce(function(a,x){
  return a+Number((x&&x.size_bytes)||0)},0);
 var text="可恢复备份 "+backupCount+" 份 · 恢复前快照 "
  +snapshotCount+" 份 · 合计 "
  +window.JarvisFormat.formatBytes(bytes)+" · 已加密 "+encrypted
  +" 份 · 未加密 "+plain+" 份"
  +" · 只读计数不摊备份名单，恢复走下方备份行";
 if(backupCount<=0)return{state:"warning",
  tag:"暂无可恢复备份",text:text};
 if(plain>0)return{state:"warning",
  tag:"未加密 "+plain+" 份",text:text};
 return{state:"ok",tag:"备份正常",text:text};
}
function opsSubsystemsView(){
 var r=opsSt.subsystems;
 if(opsSt.subsystemsErr)return{state:"error",tag:"读取失败",
  text:"读不到子系统状态："+opsSt.subsystemsErr};
 if(!r)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回子系统状态":"正在读取…"};
 var list=Array.isArray(r.subsystems)?r.subsystems:[];
 var c=r.counts||{};
 var bad=list.filter(function(x){return x&&x.status!=="healthy"});
 var text=(Number(r.total||list.length)||0)+" 个子系统 · 正常 "
  +Number(c.healthy||0)+" · 降级 "+Number(c.degraded||0)
  +" · 不可用 "+Number(c.unavailable||0);
 if(bad.length)text+="；需关注："+bad.slice(0,6).map(function(x){
   return (x.display_name||x.name||"子系统")
    +"（"+(x.status_label||x.status||"未知")+"）"}).join("、")
  +(bad.length>6?" 等 "+bad.length+" 个":"");
 if(Number(c.unavailable||0)>0)
  return{state:"not_ready",tag:"有不可用",text:text};
 if(Number(c.degraded||0)>0)
  return{state:"degraded",tag:"有降级",text:text+" · 降级不阻断运行"};
 return{state:"ready",tag:"全部正常",text:text};
}
function opsSchedulerView(){
 var s=opsSt.scheduler;
 if(opsSt.schedulerErr)return{state:"error",tag:"读取失败",
  text:"读不到排程队列状态："+opsSt.schedulerErr};
 if(!s||!s.runners)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回排程队列状态":"正在读取…"};
 var r=s.runners,q=s.queue||{},by=r.by_status||{};
 if(r.status==="unknown")return{state:"unknown",tag:"未托管",
  text:"本进程未托管本地排程器，队列不在此可见，不以 0 冒充"};
 var dead=Number(r.dead_letters||0);
 var bp=q.by_priority||{};
 var prio=(bp.critical||bp.high||bp.medium||bp.low)
  ?" · 优先级 紧急 "+Number(bp.critical||0)+" / 高 "+Number(bp.high||0)
   +" / 普通 "+Number(bp.medium||0)+" / 低 "+Number(bp.low||0):"";
 var text="排队 "+Number(q.depth||0)+"（待执行 "+Number(by.pending||0)
  +" · 等待重试 "+Number(by.retry_wait||0)+"）· 在跑 "
  +Number(by.running||0)+" · 死信 "+dead+prio
  +" · 注册作业 "+(Array.isArray(r.registered_jobs)?r.registered_jobs.length:0)+" 类";
 if(r.running===false||r.status==="stopped")
  return{state:"stopped",tag:"已停止",text:"排程器已停止 · "+text};
 if(dead>0)return{state:"dead-letters",tag:"有死信",
  text:"运行中 · "+text+" · 死信为重试耗尽的作业，需关注"};
 return{state:"running",tag:"运行中",text:"运行中 · "+text};
}
function opsTracingView(){
 var t=opsSt.tracing;
 if(opsSt.tracingErr)return{state:"error",tag:"读取失败",
  text:"读不到追踪状态："+opsSt.tracingErr};
 if(!t)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回追踪状态":"正在读取…"};
 var svc=t.service_name?(" · 服务 "+t.service_name):"";
 if(t.available===false)return{state:"unavailable",tag:"不可用",
  text:"OpenTelemetry 组件不可用，当前不产生链路追踪"+svc};
 if(t.sdk_disabled)return{state:"disabled",tag:"已禁用",
  text:"追踪已被配置禁用（OTEL_SDK_DISABLED），不导出"+svc};
 if(t.provider_configured&&t.endpoint_configured)
  return{state:"exporting",tag:"导出中",
   text:"正在向已配置的追踪端点导出链路数据"+svc};
 if(t.provider_configured)return{state:"local",tag:"本地记录",
  text:"本地记录链路，未配置导出端点，不出网"+svc};
 if(t.endpoint_configured)return{state:"pending",tag:"待初始化",
  text:"已配置追踪端点，首次追踪时初始化导出"+svc};
 return{state:"off",tag:"未启用导出",
  text:"未配置追踪端点，链路数据不出网"+svc};
}
function opsLogsView(){
 var l=opsSt.logs;
 if(opsSt.logsErr)return{state:"error",tag:"读取失败",days:0,capMiB:0,
  daysLocked:true,capLocked:true,
  text:"读不到日志状态："+opsSt.logsErr};
 if(!l)return{state:"loading",tag:"读取中",days:0,capMiB:0,
  daysLocked:true,capLocked:true,
  text:opsSt.loaded?"后端未返回日志状态":"正在读取…"};
 var env=l.env_override||{};
 var days=Number(l.retention_days||0),cap=Number(l.max_total_bytes||0);
 var locked=!!(env.retention_days||env.max_total_bytes);
 var text="占用 "+window.JarvisFormat.formatBytes(l.total_bytes,true)+"（活动 "+window.JarvisFormat.formatBytes(l.active_bytes,true)
  +" · 备份 "+window.JarvisFormat.formatBytes(l.backup_bytes,true)+" / "+Number(l.backup_count||0)+" 个）"
  +" · 保留 "+(days>0?days+" 天":"不按天清理")
  +" · 上限 "+(cap>0?window.JarvisFormat.formatBytes(cap,true):"不按总量清理")
  +(locked?" · 环境变量锁定，界面改了不生效":"")
  +" · 只清理旧备份，不删正在写入的日志";
 return{state:locked?"env-locked":"ok",
  tag:locked?"环境变量锁定":"保留中",
  days:days,capMiB:Math.round(cap/1048576),
  daysLocked:!!env.retention_days,capLocked:!!env.max_total_bytes,
  text:text};
}
/* 双引擎状态人话（只渲染后端真状态：state/emergency/needs_manual_
   restart 全来自 /v1/system/health 的 sidecar 快照，前端不判定、
   不伪造 ok；缺失即如实报未知）。 */
function sidecarLabel(sc){
 if(!sc||!sc.state)return "状态未知";
 if(sc.emergency_stopped)return "已急停锁定（判定暂停，需手动重启）";
 if(sc.global_emergency_stop)return sc.state==="not_started"?"全局急停中（不会自动启动）":"全局急停中（判定暂停）";
 if(sc.orphaned_pids&&sc.orphaned_pids.length)return "旧进程未结束（需手动重启）";
 if(sc.state==="running"&&sc.health_probe_failures)return "探针失败（看门狗恢复中）";
 return {running:"运行中",starting:"启动中",restarting:"崩溃后自动恢复中",
  stopping:"停止中",not_started:"待首次启动",stopped:"已停止（需手动重启）",
  failed:"已失败（需手动重启）"}[sc.state]||("状态 "+sc.state)}
function opsEgressView(){
 var e=opsSt.egress;
 if(opsSt.egressErr)return{state:"error",tag:"读取失败",
  text:"读不到出网登记："+opsSt.egressErr};
 if(!e)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回出网登记":"正在读取…"};
 var groups=Array.isArray(e.groups)?e.groups:[];
 var entries=[];
 groups.forEach(function(g){(g.entries||[]).forEach(function(x){entries.push(x)})});
 var personal=entries.filter(function(x){
  var pd=String(x.personal_data||"");return pd.indexOf("是")===0||pd.indexOf("视配置")===0}).length;
 var text="登记 "+Number(e.total||0)+" 个主机 · 真实出站 "
  +Number(e.egress_count||entries.length)+" 处"
  +(groups.length?("（"+groups.map(function(g){
    return g.name+" "+(g.entries||[]).length}).join("、")+"）"):"")
  +" · 可能含个人信息 "+personal+" 处"
  +" · 登记表为单一事实来源，默认关闭/未配置即关闭的不配置不出网";
 return{state:"ok",tag:Number(e.egress_count||entries.length)+" 处出站",text:text};
}
function opsIdentityView(){
 var d=opsSt.identity;
 if(opsSt.identityErr)return{state:"error",tag:"读取失败",
  text:"读不到身份账本："+opsSt.identityErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回身份账本":"正在读取…"};
 var kind=d.by_kind||{},st=d.by_status||{},reg=d.registry||{};
 var warns=Array.isArray(d.warnings)?d.warnings:[];
 var refused=Array.isArray(reg.rows_refused)?reg.rows_refused.length:0;
 var other=Number(d.total_principals||0)-Number(kind.human||0)
  -Number(kind.agent||0)-Number(kind.service||0);
 var text="可见主体 "+Number(d.total_principals||0)+" 个（人类 "
  +Number(kind.human||0)+" · 代理 "+Number(kind.agent||0)
  +" · 服务 "+Number(kind.service||0)
  +(other>0?(" · 其他 "+other):"")+"）· 启用 "
  +Number(st.active||0)+" · 暂停 "+Number(st.suspended||0)
  +" · 已停用 "+Number(st.deactivated||0)
  +" · 权限授予共 "+Number(d.total_grants||0)+" 条"
  +" · 只读账本，本行不赋权";
 if(warns.length||refused>0||(reg.configured&&!reg.integrity_enforced))
  return{state:"warning",tag:"有提醒",
   text:text+"；注册表有 "+warns.length
    +" 条提醒，清单可能不完整（被拒登记 "+refused+" 个）"};
 return{state:"ok",tag:"只读账本",text:text};
}
function opsPluginsView(){
 var d=opsSt.plugins;
 if(opsSt.pluginsErr)return{state:"error",tag:"读取失败",
  text:"读不到插件登记："+opsSt.pluginsErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回插件登记":"正在读取…"};
 var rows=Array.isArray(d.plugins)?d.plugins:[];
 var builtin=rows.filter(function(x){return x.builtin}).length;
 var pending=rows.filter(function(x){return x.activatable&&!x.active}).length;
 var failed=rows.filter(function(x){return x.error}).length;
 var hidden=Number(d.hidden||0);
 var text="登记 "+Number(d.total||rows.length)+" 个可加载插件 · 已激活 "
  +Number(d.active||0)+" 个 · 内置 "+builtin+" 个 · 待激活 "+pending+" 个"
  +(hidden>0?(" · 另有 "+hidden+" 个历史占位登记不可激活，未列入"):"")
  +" · 本行只读，激活走管理员流程";
 if(failed>0)return{state:"warning",tag:"有错误",
  text:text+"；"+failed+" 个插件带错误状态"};
 return{state:"ok",
  tag:Number(d.active||0)>0?("已激活 "+Number(d.active||0)+" 个"):"无已激活",
  text:text};
}
function opsFleetView(){
 var f=opsSt.fleet,r=opsSt.routing;
 var fe=opsSt.fleetErr,re=opsSt.routingErr;
 if(fe&&re){
  var err=fe;
  if(err.indexOf("已锁定")>=0)return{state:"locked",tag:"已锁定",
   text:"读不到操作台舰队与路由："+err+"；解锁后本行显示舰队与路由计数"};
  if(err.indexOf("只有 Hughes")>=0)return{state:"not_owner",tag:"仅 Owner",
   text:"读不到操作台舰队与路由："+err};
  return{state:"error",tag:"读取失败",
   text:"读不到操作台舰队与路由："+err};}
 if(!f&&!r&&!fe&&!re)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回操作台舰队与路由":"正在读取…"};
 var parts=[],warn=false;
 if(f){
  var rows=Array.isArray(f.bots)?f.bots:[];
  var paused=rows.filter(function(x){return x.paused}).length;
  var taken=rows.filter(function(x){return x.taken_over}).length;
  var prob=rows.filter(function(x){
   return x.probation_state==="probation"
    ||x.probation_state==="supervised"}).length;
  var pend=rows.reduce(function(s,x){
   return s+Number(x.pending_approvals||0)},0);
  if(taken>0)warn=true;
  parts.push("舰队 "+Number(f.count||rows.length)+" 名员工 · 暂停 "
   +paused+" · 被接管 "+taken+" · 试用/监督中 "+prob
   +" · 待审批 "+pend);
 }else if(fe)parts.push("舰队读取失败："+fe);
 if(r){
  var keys=Array.isArray(r.keys)?r.keys:[];
  var en=keys.filter(function(x){return x.enabled}).length;
  var present=keys.filter(function(x){return x.key_present}).length;
  var bad=keys.filter(function(x){
   return x.validity==="invalid"||x.validity==="missing"}).length;
  if(bad>0)warn=true;
  parts.push("模型路由"+(r.router_enabled?"开":"关")
   +" · 密钥配置 "+keys.length+" 个 · 已启用 "+en
   +" · 已填密钥 "+present+" · 失效/缺失 "+bad);
 }else if(re)parts.push("路由读取失败："+re);
 var partial=!!(fe||re);
 return{state:(warn||partial)?"warning":"ok",
  tag:partial?"部分读取":(warn?"有需关注"
   :(r&&r.router_enabled?"路由开":"路由关")),
  text:parts.join("；")
   +" · 本行只读计数，不摊员工与密钥名单，暂停/接管/解锁走既有操作台流程"};
}
function opsDailyView(){
 var d=opsSt.daily,r=opsSt.ranking;
 var de=opsSt.dailyErr,re=opsSt.rankingErr;
 if(de&&re){
  var err=de;
  if(err.indexOf("已锁定")>=0)return{state:"locked",tag:"已锁定",
   text:"读不到操作台日报与令牌排行："+err+"；解锁后本行显示日报与排行计数"};
  if(err.indexOf("只有 Hughes")>=0)return{state:"not_owner",tag:"仅 Owner",
   text:"读不到操作台日报与令牌排行："+err};
  return{state:"error",tag:"读取失败",
   text:"读不到操作台日报与令牌排行："+err};}
 if(!d&&!r&&!de&&!re)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回操作台日报与令牌排行":"正在读取…"};
 var parts=[],warn=false,pending=0;
 if(d){
  var worked=Array.isArray(d.worked_bots)?d.worked_bots.length:0;
  var done=Array.isArray(d.jobs_done)?d.jobs_done.length:0;
  var blocked=Array.isArray(d.blocked_or_tripped)
   ?d.blocked_or_tripped.length:0;
  pending=Number(d.pending_count||0);
  if(blocked>0||pending>0)warn=true;
  parts.push((d.date?String(d.date)+" ":"")+"日报 · 产出 "
   +Number(d.outputs||0)+" 件 · 参与员工 "+worked+" 名"
   +" · 完成事项 "+done+" 类 · 用量 "+Number(d.tokens_used||0)
   +" 个令牌 · 被拦下 "+blocked+" 类 · 待处理 "+pending+" 件");
 }else if(de)parts.push("日报读取失败："+de);
 if(r){
  var rows=Array.isArray(r.ranking)?r.ranking:[];
  var sugg=Array.isArray(r.suggestions)?r.suggestions.length:0;
  if(sugg>0)warn=true;
  if(rows.length){
   var per=rows.map(function(x){return Number(x.tokens_per_output||0)});
   parts.push("令牌效率排行 "+rows.length+" 名员工"
    +" · 每产出令牌最低 "+Math.min.apply(null,per)
    +" · 最高 "+Math.max.apply(null,per)
    +" · 优化建议 "+sugg+" 条（只建议、不自动调整）");
  }else parts.push("令牌效率排行暂无数据 · 优化建议 "+sugg+" 条");
 }else if(re)parts.push("排行读取失败："+re);
 var partial=!!(de||re);
 return{state:(warn||partial)?"warning":"ok",
  tag:partial?"部分读取":(warn?"有需关注"
   :(d?("产出 "+Number(d.outputs||0)+" 件"):"已读取")),
  text:parts.join("；")
   +" · 本行只读计数，不摊员工名单，日报生成与效率调整走既有操作台流程"};
}
/* fe17/buttons: global15/c opsInbox + global16/c 企业知识状态岛面
   已合入,宿主接线在合并中丢失(快照字段未供),本批恢复单通道。 */
function opsInboxView(){
 var d=opsSt.inbox;
 if(opsSt.inboxErr){
  var err=opsSt.inboxErr;
  if(err.indexOf("已锁定")>=0)return{state:"locked",tag:"已锁定",
   text:"读不到操作台待办汇总："+err+"；解锁后本行显示待办计数"};
  if(err.indexOf("只有 Hughes")>=0)return{state:"not_owner",tag:"仅 Owner",
   text:"读不到操作台待办汇总："+err};
  return{state:"error",tag:"读取失败",
   text:"读不到操作台待办汇总："+err};}
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回操作台待办汇总":"正在读取…"};
 var rows=Array.isArray(d.items)?d.items:[];
 function n(k){return rows.filter(function(x){return x.kind===k}).length}
 var total=Number(d.count!=null?d.count:rows.length);
 var text="待处理共 "+total+" 件（工作流 "+n("workflow")
  +" · 审批门 "+n("gate")+" · 试用/监督 "+n("probation")+"）"
  +" · 只读汇总不摊标题与员工名单，处理走既有审批与通知面";
 return{state:total>0?"warning":"ok",
  tag:total>0?("待处理 "+total+" 件"):"无待处理",text:text};
}
function opsKbView(){
 var d=opsSt.kb;
 if(opsSt.kbErr)return{state:"error",tag:"读取失败",
  text:"读不到企业知识库状态："+opsSt.kbErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回企业知识库状态":"正在读取…"};
 var expired=Number(d.expired||0),expiring=Number(d.expiring||0);
 var text="文档 "+Number(d.documents||0)+" 篇 · 分块 "
  +Number(d.chunks||0)+" 块 · 分类 "+Number(d.categories||0)+" 个"
  +" · 已过期 "+expired+" 篇 · 30 天内临期 "+expiring+" 篇"
  +" · "+(opsSt.kbScoped?"当前空间口径，后端验成员":"全部可见口径")
  +((d.supported_types&&d.supported_types.length)
    ?" · 支持格式 "+d.supported_types.join(" / "):"")
  +(d.retrieval&&d.retrieval.engine
    ?" · 检索引擎 "+(d.retrieval.available
      ?"tantivy（中文 bigram BM25，FTS5 降级保留）"
      :"tantivy 不可用，已降级 FTS5"):"")
  +"，计数行不摊文档名单，临期名单点「看临期文档」，文档处理走既有知识中心面";
 if(expired>0||expiring>0)return{state:"warning",
  tag:expired>0?("已过期 "+expired+" 篇"):("临期 "+expiring+" 篇"),
  text:text};
 return{state:"ok",tag:"无过期临期",text:text};
}
function opsMemoryGraphView(){
 var d=opsSt.memGraph;
 if(opsSt.memGraphErr)return{state:"error",tag:"读取失败",
  text:"读不到时序图谱状态："+opsSt.memGraphErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回时序图谱状态":"正在读取…"};
 var g=d.layers&&d.layers.graph;
 if(!g)return{state:"warning",tag:"无图谱层",
  text:"记忆分层未返回时序图谱层（graphiti-relate 后端未接线）"};
 if(g.status==="unavailable"||g.available===false)
  return{state:"warning",tag:"图谱不可用",
   text:"时序知识图谱后端（graphiti-relate 嵌入式）不可用，记忆条目层不受影响"};
 if(g.status==="not_opened")
  return{state:"ok",tag:"未打开",
   text:"时序知识图谱后端可用、尚未打开（首次写入事实时懒打开），"
    +"实体/关系按 Space 隔离，计数走记忆分层单通道"};
 var text="时序知识图谱（graphiti-relate 嵌入式，Space 隔离）";
 if(Number(g.count)>=0)text+=" · 实体 "+Number(g.entities||0)
  +" 个 · 事实 "+Number(g.count||0)+" 条 · 生效中 "
  +Number(g.active_facts||0)+" 条 · "
  +(opsSt.memGraphScoped?"当前空间口径，后端验成员":"全部可见口径");
 else text+=" · 已打开，计数须带当前空间读取（跨空间总数不显示）";
 return{state:"ok",tag:"图谱正常",text:text};
}
function opsLedgerView(){
 var d=opsSt.ledger,err=opsSt.ledgerErr;
 if(err){
  if(err.indexOf("已锁定")>=0)return{state:"locked",tag:"已锁定",
   text:"读不到操作台账本："+err+"；解锁后本行显示账本计数"};
  if(err.indexOf("只有 Hughes")>=0)return{state:"not_owner",tag:"仅 Owner",
   text:"读不到操作台账本："+err};
  return{state:"error",tag:"读取失败",
   text:"读不到操作台账本："+err};}
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回操作台账本":"正在读取…"};
 var rows=Array.isArray(d.items)?d.items:[];
 var count=Number(d.count!=null?d.count:rows.length);
 var priced=rows.filter(function(x){
  return x.pricing_status==="priced"}).length;
 var unknown=rows.length-priced;
 var capped=count>=200;
 var text="账本记录 "+count+" 条 · 令牌合计 "
  +Number(d.total_tokens||0)+" · 已定价 "+priced
  +" 条 · 价格未知 "+unknown+" 条"
  +(capped?"（单次读取上限 200 条，合计只含本批）":"")
  +" · 只读计数不摊员工/模型/密钥名单，明细导出走既有我的数据面";
 if(capped)return{state:"warning",tag:"已达读取上限",text:text};
 if(unknown>0)return{state:"warning",
  tag:"价格未知 "+unknown+" 条",text:text};
 return{state:"ok",tag:count>0?"账本正常":"暂无记录",text:text};
}
function opsSkillRunView(){
 var d=opsSt.skillRun;
 if(opsSt.skillRunErr)return{state:"error",tag:"读取失败",
  text:"读不到技能运行用量："+opsSt.skillRunErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回技能运行用量":"正在读取…"};
 var rows=Array.isArray(d.skills)?d.skills:[];
 function sum(k){return rows.reduce(function(a,x){
  return a+Number(x[k]||0)},0)}
 var started=Number(d.total_runs_started!=null
  ?d.total_runs_started:sum("runs_started"));
 var finished=Number(d.total_runs_finished!=null
  ?d.total_runs_finished:sum("runs_finished"));
 var ok=sum("runs_ok"),failed=sum("runs_failed");
 var approvals=sum("approval_requests");
 var text="有运行记录的技能 "+rows.length+" 个 · 已启动 "
  +started+" 次 · 已结束 "+finished+" 次 · 成功 "+ok
  +" 次 · 失败 "+failed+" 次 · 审批请求 "+approvals+" 次"
  +" · 只读计数不摊技能名单，技能管理走既有技能面";
 if(failed>0)return{state:"warning",
  tag:"失败 "+failed+" 次",text:text};
 if(started>finished)return{state:"warning",
  tag:"未结束 "+(started-finished)+" 次",text:text};
 return{state:"ok",tag:started>0?"运行正常":"暂无运行记录",text:text};
}
function opsRoutineRunView(){
 var d=opsSt.routineRun;
 if(opsSt.routineRunErr)return{state:"error",tag:"读取失败",
  text:"读不到例行运行汇总："+opsSt.routineRunErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回例行运行汇总":"正在读取…"};
 var total=Number(d.total||0),enabled=Number(d.enabled||0);
 var autoPaused=Number(d.auto_paused||0);
 var failed=Number(d.failed_24h||0);
 var pausedAll=!!d.paused_all;
 var text="例行 "+total+" 个 · 已启用 "+enabled
  +" 个 · 自动暂停 "+autoPaused+" 个 · 近24小时失败 "
  +failed+" 次 · 全部暂停："+(pausedAll?"是":"否")
  +" · 只读计数不摊例行名单，例行管理走既有例行面";
 if(pausedAll)return{state:"warning",tag:"全部暂停中",text:text};
 if(failed>0)return{state:"warning",
  tag:"近24小时失败 "+failed+" 次",text:text};
 if(autoPaused>0)return{state:"warning",
  tag:"自动暂停 "+autoPaused+" 个",text:text};
 return{state:"ok",tag:total>0?"运行正常":"暂无例行",text:text};
}
function opsProactiveView(){
 var d=opsSt.proactive;
 if(opsSt.proactiveErr)return{state:"error",tag:"读取失败",
  text:"读不到主动盯守状态："+opsSt.proactiveErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回主动盯守状态":"正在读取…"};
 var c=d.counts||{};
 var total=Number(c.total||0),overdue=Number(c.overdue||0);
 var stalled=Number(c.stalled||0),ok=Number(c.ok||0);
 var terminal=Number(c.terminal||0),err=Number(c.error||0);
 var text="盯守目标 "+total+" 个 · 到期未完成 "+overdue
  +" 个 · 长时间无进展 "+stalled+" 个 · 正常推进 "+ok
  +" 个 · 已结束 "+terminal+" 个"
  +(err?(" · 判定失败 "+err+" 个"):"")
  +" · 只读计数不摊目标名单，提醒走巡检既有通知";
 if(err)return{state:"warning",tag:"判定失败 "+err+" 个",text:text};
 if(overdue)return{state:"warning",tag:"到期 "+overdue+" 个",text:text};
 if(stalled)return{state:"warning",tag:"无进展 "+stalled+" 个",text:text};
 return{state:"ok",tag:total>0?"盯守正常":"暂无目标",text:text};
}
function opsAuditTrendView(){
 var d=opsSt.auditTrend;
 if(opsSt.auditTrendErr)return{state:"error",tag:"读取失败",
  text:"读不到审计趋势汇总："+opsSt.auditTrendErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回审计趋势汇总":"正在读取…"};
 var ts=d.timeseries||{},bd=d.breakdown||{};
 var days=Array.isArray(ts.days)?ts.days:[];
 function sum(k){return days.reduce(function(a,x){
  return a+Number(x[k]||0)},0)}
 var actual=Number(ts.actual_events||0);
 var sampled=Number(ts.sampled_events||0);
 var allowed=sum("allowed"),denied=sum("denied");
 var totalEvents=Number(bd.total_events||0);
 var excluded=Number(bd.excluded_noise_events||0);
 var trend=ts.available===false?"近14天趋势暂时读不到"
  :"近14天审计事件 "+actual+" 条 · 已采样 "+sampled
   +" 条 · 允许 "+allowed+" 次 · 拒绝 "+denied+" 次";
 var text=trend+" · 累计事件 "+totalEvents
  +" 条 · 已排除噪声 "+excluded+" 条"
  +" · 只读计数不摊事件名单，审计明细走既有审计记录行";
 if(ts.available===false&&bd.available===false)
  return{state:"warning",tag:"统计不完整",text:text};
 if(ts.truncated)return{state:"warning",
  tag:"已达采样上限",text:text};
 if(ts.available===false||bd.available===false)
  return{state:"warning",tag:"统计不完整",text:text};
 if(denied>0)return{state:"warning",
  tag:"拒绝 "+denied+" 次",text:text};
 return{state:"ok",
  tag:actual>0?"审计正常":"暂无审计事件",text:text};
}
function opsHealthView(){
 var d=opsSt.health;
 if(opsSt.healthErr)return{state:"error",tag:"读取失败",
  text:"读不到系统健康："+opsSt.healthErr};
 if(!d)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回系统健康":"正在读取…"};
 function num(v){return v==null||Number(v)<0?null:Number(v)}
 var cpu=num(d.cpu_percent),mem=num(d.memory_percent);
 var diskUsed=num(d.disk_used_percent),diskFree=num(d.disk_free_gb);
 var missing=[cpu,mem,diskUsed,diskFree]
  .filter(function(v){return v==null}).length;
 function pct(v){return v==null?"测不到":v+"%"}
 var up=Number(d.uptime_seconds||0);
 var upText=up>=86400?(up/86400).toFixed(1)+" 天"
  :up>=3600?(up/3600).toFixed(1)+" 小时"
  :up>=60?Math.round(up/60)+" 分钟":Math.round(up)+" 秒";
 var gw=d.gateway_status==="ok"?"正常"
  :d.gateway_status==="degraded"?"降级"
  :(d.gateway_status||"未知");
 var go=d.go_engine||null;
 var goText=go?("Go 引擎 "+(go.available?"可用":"未找到")
   +"（"+(go.running?"运行中":"未运行")+"，"
   +(Array.isArray(go.methods)?go.methods.length:0)+" 个方法）")
  :"Go 引擎 状态未返回";
 var text="网关 "+gw
  +(d.gateway_port?("（端口 "+Number(d.gateway_port)+"）"):"")
  +" · CPU "+pct(cpu)+" · 内存 "+pct(mem)
  +" · 磁盘已用 "+pct(diskUsed)
  +" · 磁盘可用 "+(diskFree==null?"测不到":diskFree+" GB")
  +" · 已运行 "+upText
  +" · 双引擎 "+sidecarLabel(d.sidecar)
  +" · "+goText
  +(d.backend_suggest_a?(" · 契约 "+Number((d.backend_suggest_a.contract||{}).operations||0)
    +" 操作 · 备份文件 "+Number((d.backend_suggest_a.backup_drill||{}).backup_files||0)
    +" · 内容库 "+Number((d.backend_suggest_a.content_store||{}).blobs||0)+" 块"):"")
  +(opsSt.sec?(" · 上传扫描 "+(opsSt.sec.upload_scan?"开":"关")+" · 密钥轮换策略 "+Number(opsSt.sec.key_rotation_policies||0)+" 类"):" · 安全面状态未返回")
  +" · 只读计数不摊方法名单，刷新走本行按钮";
 var sc=d.sidecar||{};
 if(d.gateway_status==="degraded")
  return{state:"warning",tag:"网关降级",text:text};
 if(sc.emergency_stopped||sc.global_emergency_stop
  ||sc.needs_manual_restart
  ||(sc.orphaned_pids&&sc.orphaned_pids.length))
  return{state:"warning",tag:"双引擎需处理",text:text};
 if(missing>0)return{state:"warning",
  tag:missing+" 项测不到",text:text};
 if(!go||go.available===false)
  return{state:"warning",tag:"Go 引擎未找到",text:text};
 return{state:"ok",tag:"健康正常",text:text};
}
function opsNotifyView(){
 var n=opsSt.notify;
 if(opsSt.notifyErr)return{state:"error",tag:"读取失败",
  text:"读不到告警通知状态："+opsSt.notifyErr};
 if(!n)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回告警通知状态":"正在读取…"};
 if(!n.configured)return{state:"off",tag:"未配置",
  text:"未配置通知渠道，系统告警只落盘与控制台日志，不外发；"
   +"渠道由环境变量配置（JARVIS_NOTIFY_URLS），界面不摊地址与凭证"};
 var types=Array.isArray(n.channel_types)?n.channel_types:[];
 var last={never:"尚未投递",success:"最近投递成功",
  failed:"最近投递失败"}[n.last_delivery_status]||"投递状态未知";
 var text="已配置 "+Number(n.channel_count||0)+" 个渠道"
  +(types.length?("（"+types.join("、")+"）"):"")
  +(n.legacy_webhook_migrated?" · 含旧 webhook 自动迁移":"")
  +(Number(n.rejected_count||0)>0
    ?(" · "+Number(n.rejected_count)+" 条配置无效已忽略"):"")
  +" · "+last+"（成功 "+Number(n.delivery_successes||0)
  +" · 失败 "+Number(n.delivery_failures||0)+"）"
  +" · 只报计数与类型，不摊渠道地址与凭证；系统告警通道与 Bot 对外发送分开";
 if(n.last_delivery_status==="failed")
  return{state:"warning",tag:"投递失败",text:text};
 return{state:"ok",tag:Number(n.channel_count||0)+" 个渠道",text:text};
}
function opsMediaToolsView(){
 var m=opsSt.mediaTools;
 if(opsSt.mediaToolsErr)return{state:"error",tag:"读取失败",
  text:"读不到条码与 PDF 状态："+opsSt.mediaToolsErr};
 if(!m)return{state:"loading",tag:"读取中",
  text:opsSt.loaded?"后端未返回条码与 PDF 状态":"正在读取…"};
 var b=m.barcode||{},r=m.pdf_render||{};
 var text="条码解码 "+(b.enabled?("已启用（zxing-cpp"+(b.version?" "+b.version:"")+"，图片上限 "+Number(b.max_image_mb||0)+"MB，只回文本与格式）"):"未启用")
  +" · PDF 页图渲染 "+(r.enabled?("已启用（pypdfium2"+(r.version?" "+r.version:"")+"，上限 "+Number(r.max_pdf_mb||0)+"MB / "+Number(r.max_pages||0)+" 页）"):"未启用")
  +" · 扫描 PDF 渲染后 OCR 入库，文本层仍归 pypdf；文件只在本机处理";
 if(!b.enabled||!r.enabled)return{state:"warning",tag:"部分未启用",text:text};
 return{state:"ok",tag:"已启用",text:text};
}
function opsSnapshot(){
 var h=opsSt.health,a=opsSt.about,u=opsSt.up,b=opsSt.backup;
 var ss=opsSubsystemsView();
 var sc=opsSchedulerView();
 var tr=opsTracingView();
 var ntf=opsNotifyView();
 var mtf=opsMediaToolsView();
 var lg=opsLogsView();
 var eg=opsEgressView();
 var idn=opsIdentityView();
 var plg=opsPluginsView();
 var flt=opsFleetView();
 var dly=opsDailyView();
 var inb=opsInboxView();
 var kb=opsKbView();
 var mg=opsMemoryGraphView();
 var led=opsLedgerView();
 var skr=opsSkillRunView();
 var rtr=opsRoutineRunView();
 var pro=opsProactiveView();
 var atr=opsAuditTrendView();
 var bsn=opsBackupSnapView();
 var bsv=opsBrowserSyncView();
 var lrn=opsLearningView();  var evo=opsEvolutionView();  var gld=opsGoldenView();  var fed=opsFederationView();  var msl=opsMemorySleepView(); var rad=opsRadarView();  var rss=opsRssView(); var trg=opsTriageView();  var shl=opsSelfHealView(); var ent=opsEnterpriseMailView();  var rdt=opsRedteamView(); var bec=opsBeSuggestCView();  var twn=opsTwinView();
 var lst=(opsSt.list&&(opsSt.list.backups||opsSt.list.items))||[];
 var devs=(opsSt.devices&&opsSt.devices.devices)||[];
 var arc=opsAuditRecordView();
 var hl=opsHealthView();
 var upd=opsUpdateView();
 return {loaded:opsSt.loaded,busy:opsSt.busy,confirm:opsSt.confirm,
  pair:opsSt.pair,err:opsSt.err||"",
  health:hl.text,healthState:hl.state,healthTag:hl.tag,
  sidecarRestart:!!(h&&h.sidecar&&h.sidecar.needs_manual_restart),
  subsystems:ss.text,subsystemsState:ss.state,subsystemsTag:ss.tag,
  scheduler:sc.text,schedulerState:sc.state,schedulerTag:sc.tag,
  tracing:tr.text,tracingState:tr.state,tracingTag:tr.tag,
  notify:ntf.text,notifyState:ntf.state,notifyTag:ntf.tag,
  mediaTools:mtf.text,mediaToolsState:mtf.state,mediaToolsTag:mtf.tag,
  logs:lg.text,logsState:lg.state,logsTag:lg.tag,
  logsDays:lg.days,logsCapMiB:lg.capMiB,
  logsDaysLocked:lg.daysLocked,logsCapLocked:lg.capLocked,
  egress:eg.text,egressState:eg.state,egressTag:eg.tag,
  identity:idn.text,identityState:idn.state,identityTag:idn.tag,
  plugins:plg.text,pluginsState:plg.state,pluginsTag:plg.tag,
  fleet:flt.text,fleetState:flt.state,fleetTag:flt.tag,
  daily:dly.text,dailyState:dly.state,dailyTag:dly.tag,
  inbox:inb.text,inboxState:inb.state,inboxTag:inb.tag,
  kb:kb.text,kbState:kb.state,kbTag:kb.tag,kbDetail:opsSt.kbDetail||"",kbDocs:opsSt.kbDocs||"",memoryGraph:mg.text,memoryGraphState:mg.state,memoryGraphTag:mg.tag,identityDetail:opsSt.identityDetail||"",identityPerms:opsSt.identityPerms||"",readyDetail:opsSt.readyDetail||"",desktop:"电脑操控会话与锁状态（Owner 门，后端裁定）",desktopDetail:opsSt.desktopDetail||"",
   ledger:led.text,ledgerState:led.state,ledgerTag:led.tag,
  skillRun:skr.text,skillRunState:skr.state,skillRunTag:skr.tag,
   routineRun:rtr.text,routineRunState:rtr.state,routineRunTag:rtr.tag,proactive:pro.text,proactiveState:pro.state,proactiveTag:pro.tag,auditTrend:atr.text,auditTrendState:atr.state,auditTrendTag:atr.tag,
  backupSnap:bsn.text,backupSnapState:bsn.state,backupSnapTag:bsn.tag,
  browserSync:bsv.text,browserSyncState:bsv.state,browserSyncTag:bsv.tag,
  learning:lrn.text,learningState:lrn.state,learningTag:lrn.tag,
   evolution:evo.text,evolutionState:evo.state,evolutionTag:evo.tag,
  golden:gld.text,goldenState:gld.state,goldenTag:gld.tag,
  federation:fed.text,federationState:fed.state,federationTag:fed.tag,
  memorySleep:msl.text,memorySleepState:msl.state,memorySleepTag:msl.tag,
   radar:rad.text,radarState:rad.state,radarTag:rad.tag,
   rss:rss.text,rssState:rss.state,rssTag:rss.tag,rssSubs:opsRssSubsView(),rssEntries:opsRssEntriesView(),rssMsg:opsSt.rssMsg||"",triage:trg.text,triageState:trg.state,triageTag:trg.tag,triageItems:opsTriageItemsView(),triageMsg:opsSt.triageMsg||"",    selfHeal:shl.text,selfHealState:shl.state,selfHealTag:shl.tag,
   enterpriseMail:ent.text,enterpriseMailState:ent.state,enterpriseMailTag:ent.tag,
   redteam:rdt.text,redteamState:rdt.state,redteamTag:rdt.tag,beSuggestC:bec.text,beSuggestCState:bec.state,beSuggestCTag:bec.tag,
  twin:twn.text,twinState:twn.state,twinTag:twn.tag,
  about:a?("JARVIS "+(a.version||"2.0")+(a.commit?" · "+String(a.commit).slice(0,8):"")
   +(a.build_time?" · "+a.build_time:"")):"JARVIS 2.0",
  version:"JARVIS "+((a&&a.version)||"2.0"),
  update:upd.text,updateState:upd.state,updateTag:upd.tag,
  backup:b?(b.message||b.status||("最近备份 "+(b.last_backup_at||b.latest||"暂无")))
   :(opsSt.loaded?"备份状态未返回":"正在读取备份状态…"),
  backups:lst.slice(0,5).map(function(x){
   return {id:x.backup_id||x.id||"",
    label:String(x.timestamp||x.created_at||"")
     +(x.size_bytes?" · "+window.JarvisFormat.formatBytes(x.size_bytes,true):"")}}),
  devices:devs.length?devs.map(function(d){
   return (d.name||d.device_id)+(d.revoked?"（已撤销）":"")}).join(" · ")
   :(opsSt.devices?"暂无已配对设备":"正在读取设备…"),
  revokes:devs.filter(function(d){return d.can_revoke}).map(function(d){
   return {id:d.device_id,name:d.name||d.device_id}}),
  audit:arc.text,auditState:arc.state,auditTag:arc.tag,
  auditLines:opsAuditLines(),
  auditRows:((opsSt.audit&&Array.isArray(opsSt.audit.entries))
   ?opsSt.audit.entries:[]).map(function(x,i){
    var act=String((x&&x.action)||"");
    return {id:String((x&&x.id)||i)+":"+act,action:act||"—",
     category:act.indexOf("a3m.member.")===0?"成员操作"
      :act.indexOf("a3m.bot.")===0?"Bot 操作"
      :act.indexOf("a3m.absorption.")===0?"记忆吸收":"其他",
     at:x&&x.created_at?String(x.created_at).slice(0,16).replace("T"," "):"—"}}),
  backendD:{loaded:!!opsSt.backendD,error:opsSt.backendDErr||"",
   items:((opsSt.backendD&&opsSt.backendD.items)||[]).map(function(x){
    return {id:String(x.id||""),label:String(x.label||x.id||""),
     tier:String(x.tier||"error"),
     count:(x.count==null?null:Number(x.count)),
     countLabel:String(x.count_label||""),detail:String(x.detail||"")}})}};
}
function opsRender(){if(cur==="general")window.renderSettings()}
function opsLoad(){
 if(!(window.JarvisAdapter&&JarvisAdapter.live))return;
 var A=JarvisAdapter;
 function keep(p,k){return p.then(function(d){opsSt[k]=d}).catch(function(e){if(!opsSt.err)opsSt.err=_zhErr(e)})}
 Promise.all([A.systemHealth().then(function(d){opsSt.health=d;opsSt.healthErr=""})
   .catch(function(e){opsSt.health=null;opsSt.healthErr=_zhErr(e)}),
  A.opsSubsystems().then(function(d){opsSt.subsystems=d;opsSt.subsystemsErr=""})
   .catch(function(e){opsSt.subsystems=null;opsSt.subsystemsErr=_zhErr(e)}),
  A.opsScheduler().then(function(d){opsSt.scheduler=d;opsSt.schedulerErr=""})
   .catch(function(e){opsSt.scheduler=null;opsSt.schedulerErr=_zhErr(e)}),
  A.opsTracing().then(function(d){opsSt.tracing=d&&d.tracing;
    opsSt.notify=d&&d.notify;opsSt.mediaTools=d&&d.media_tools;
    opsSt.tracingErr="";opsSt.notifyErr="";opsSt.mediaToolsErr=""})
   .catch(function(e){opsSt.tracing=null;opsSt.notify=null;opsSt.mediaTools=null;
    opsSt.tracingErr=_zhErr(e);opsSt.notifyErr=_zhErr(e);opsSt.mediaToolsErr=_zhErr(e)}),
  A.opsLogs().then(function(d){opsSt.logs=d;opsSt.logsErr=""})
   .catch(function(e){opsSt.logs=null;opsSt.logsErr=_zhErr(e)}),
  A.networkEgress().then(function(d){opsSt.egress=d;opsSt.egressErr=""})
   .catch(function(e){opsSt.egress=null;opsSt.egressErr=_zhErr(e)}),
  A.identitySummary().then(function(d){opsSt.identity=d;opsSt.identityErr=""})
   .catch(function(e){opsSt.identity=null;opsSt.identityErr=_zhErr(e)}),
  A.listPlugins().then(function(d){opsSt.plugins=d;opsSt.pluginsErr=""})
   .catch(function(e){opsSt.plugins=null;opsSt.pluginsErr=_zhErr(e)}),
  A.opsFleet().then(function(d){opsSt.fleet=d;opsSt.fleetErr=""})
   .catch(function(e){opsSt.fleet=null;opsSt.fleetErr=_zhErr(e)}),
  A.opsRouting().then(function(d){opsSt.routing=d;opsSt.routingErr=""})
   .catch(function(e){opsSt.routing=null;opsSt.routingErr=_zhErr(e)}),
  A.opsDailySummary().then(function(d){opsSt.daily=d;opsSt.dailyErr=""})
   .catch(function(e){opsSt.daily=null;opsSt.dailyErr=_zhErr(e)}),
  A.opsTokenRanking().then(function(d){opsSt.ranking=d;opsSt.rankingErr=""})
   .catch(function(e){opsSt.ranking=null;opsSt.rankingErr=_zhErr(e)}),
  A.opsInbox().then(function(d){opsSt.inbox=d;opsSt.inboxErr=""})
   .catch(function(e){opsSt.inbox=null;opsSt.inboxErr=_zhErr(e)}),
  A.knowledgeEnterpriseStatus(curSpaceId())
   .then(function(d){opsSt.kb=d;opsSt.kbErr="";
    opsSt.kbScoped=!!curSpaceId()})
   .catch(function(e){opsSt.kb=null;opsSt.kbErr=_zhErr(e)}),
  A.memoryLayers(curSpaceId())
   .then(function(d){opsSt.memGraph=d;opsSt.memGraphErr="";
    opsSt.memGraphScoped=!!curSpaceId()})
   .catch(function(e){opsSt.memGraph=null;opsSt.memGraphErr=_zhErr(e)}),
  A.opsLedgerDrilldown().then(function(d){opsSt.ledger=d;opsSt.ledgerErr=""})
   .catch(function(e){opsSt.ledger=null;opsSt.ledgerErr=_zhErr(e)}),
  A.skillLibraryUsage().then(function(d){opsSt.skillRun=d;opsSt.skillRunErr=""})
   .catch(function(e){opsSt.skillRun=null;opsSt.skillRunErr=_zhErr(e)}),
  A.routinesSummary().then(function(d){opsSt.routineRun=d;opsSt.routineRunErr=""})
   .catch(function(e){opsSt.routineRun=null;opsSt.routineRunErr=_zhErr(e)}),
  A.proactiveGoalWatch().then(function(d){opsSt.proactive=d;opsSt.proactiveErr=""})
   .catch(function(e){opsSt.proactive=null;opsSt.proactiveErr=_zhErr(e)}),
  A.dashboardAnalytics().then(function(d){opsSt.auditTrend=d;opsSt.auditTrendErr=""})
   .catch(function(e){opsSt.auditTrend=null;opsSt.auditTrendErr=_zhErr(e)}),
  keep(A.aboutInfo(),"about"),
  A.opsBeSuggestC().then(function(d){opsSt.beC=d;opsSt.beCErr=""})
   .catch(function(e){opsSt.beC=null;opsSt.beCErr=_zhErr(e)}),
  A.opsUpgradeStatus().then(function(d){opsSt.up=d;opsSt.upErr=""})
   .catch(function(e){opsSt.up=null;opsSt.upErr=_zhErr(e)}),
  keep(A.backupStatus(),"backup"),
  A.opsBackupList().then(function(d){opsSt.list=d;opsSt.listErr=""})
   .catch(function(e){opsSt.list=null;opsSt.listErr=_zhErr(e)}),
  A.opsLearningStats().then(function(d){opsSt.learning=d;opsSt.learningErr=""})
   .catch(function(e){opsSt.learning=null;opsSt.learningErr=_zhErr(e)}),
  A.opsMemorySleep(curSpaceId()).then(function(d){opsSt.memorySleep=d;opsSt.memorySleepErr=""})
   .catch(function(e){opsSt.memorySleep=null;opsSt.memorySleepErr=_zhErr(e)}),
   A.opsEvolution().then(function(d){opsSt.evolution=d;opsSt.evolutionErr=""})
    .catch(function(e){opsSt.evolution=null;opsSt.evolutionErr=_zhErr(e)}),
  A.opsGoldenStatus().then(function(d){opsSt.golden=d;opsSt.goldenErr=""})
   .catch(function(e){opsSt.golden=null;opsSt.goldenErr=_zhErr(e)}),
  Promise.resolve().then(function(){opsSt.federation={unavailable:true};opsSt.federationErr=""}),
   A.opsRadar().then(function(d){opsSt.radar=d;opsSt.radarErr=""})
    .catch(function(e){opsSt.radar=null;opsSt.radarErr=_zhErr(e)}),
   (curSpaceId()?rssCall("manage"):Promise.reject({noSpace:true})).then(function(d){opsSt.rssNoSpace=false;opsSt.rss=d.status;opsSt.rssSubs=d.subscriptions;opsSt.rssEntries=d.entries;opsSt.rssErr=""})
    .catch(function(e){if(e&&e.noSpace){opsSt.rssNoSpace=true;opsSt.rss=null;opsSt.rssSubs=[];opsSt.rssEntries=[];opsSt.rssErr=""}else{opsSt.rssNoSpace=false;opsSt.rss=null;opsSt.rssSubs=[];opsSt.rssEntries=[];opsSt.rssErr=_zhErr(e)}}),
   triageCall("list").then(function(d){opsSt.triageItems=(d&&d.items)||[];opsSt.triageErr=""})
    .catch(function(e){opsSt.triageItems=[];opsSt.triageErr=_zhErr(e)}),
   (curSpaceId()?A.opsEnterpriseMail(curSpaceId()):Promise.reject({noSpace:true})).then(function(d){opsSt.mailNoSpace=false;opsSt.enterpriseMail=d;opsSt.enterpriseMailErr=""})
    .catch(function(e){if(e&&e.noSpace){opsSt.mailNoSpace=true;opsSt.enterpriseMail=null;opsSt.enterpriseMailErr=""}else{opsSt.mailNoSpace=false;opsSt.enterpriseMail=null;opsSt.enterpriseMailErr=_zhErr(e)}}),
  A.opsSelfHeal().then(function(d){opsSt.selfHeal=d;opsSt.selfHealErr=""})    .catch(function(e){opsSt.selfHeal=null;opsSt.selfHealErr=_zhErr(e)}),   A.opsRedteamStatus().then(function(d){opsSt.redteam=d;opsSt.redteamErr=""})
   .catch(function(e){opsSt.redteam=null;opsSt.redteamErr=_zhErr(e)}),
  A.opsTwin().then(function(d){opsSt.twin=d;opsSt.twinErr=""})
   .catch(function(e){opsSt.twin=null;opsSt.twinErr=_zhErr(e)}),
  A.opsAudit().then(function(d){opsSt.audit=d;opsSt.auditErr=""})
   .catch(function(e){opsSt.audit=null;opsSt.auditErr=_zhErr(e)}),
  A.opsBackendDStatus().then(function(d){opsSt.backendD=d;opsSt.backendDErr=""})
   .catch(function(e){opsSt.backendD=null;opsSt.backendDErr=_zhErr(e)}),
  A.opsSecuritySurfaces().then(function(d){opsSt.sec=d;opsSt.secErr=""}).catch(function(e){opsSt.sec=null;opsSt.secErr=_zhErr(e)}),
  keep(A.listPairedDevices().then(function(devices){var ntf=opsNotifyView();
 return{devices:devices}}),"devices")])
  .then(function(){opsSt.loaded=true;opsRender()});
}
function rssCall(act,payload){
 var A=window.JarvisAdapter;return A.opsRss(curSpaceId(),act,payload)}
function rssReload(msg){
 return rssCall("manage").then(function(d){
  opsSt.rss=d.status;opsSt.rssSubs=d.subscriptions;
  opsSt.rssEntries=d.entries;opsSt.rssErr="";opsSt.busy="";
  if(msg)opsSt.rssMsg=msg;opsRender()})}
function rssFail(e){opsSt.busy="";
 opsSt.rssMsg="操作失败："+_zhErr(e);opsRender()}
function opsRssSubsView(){
 var zh={ok:"上次拉取成功",not_modified:"上次确认无新内容",
  http_error:"上次拉取失败（服务器错误）",
  network_error:"上次拉取失败（网络）",
  parse_error:"上次拉取失败（内容无法解析）",
  ssrf_blocked:"上次拉取被安全策略拒绝"};
 return (opsSt.rssSubs||[]).map(function(x){
  var mins=Math.max(5,Math.round(Number(x.interval_seconds||3600)/60));
  var detail="每 "+mins+" 分钟巡检 · "
   +(x.last_status?(zh[x.last_status]||x.last_status):"还没拉取过")
   +(Number(x.consecutive_failures||0)>0
     ?" · 连续失败 "+Number(x.consecutive_failures)+" 次":"")
   +(x.last_error?" · "+String(x.last_error).slice(0,80):"");
  return{id:String(x.id||""),name:String(x.name||"未命名"),
   url:String(x.url||""),intervalMin:mins,enabled:!!x.enabled,
   detail:detail}})}
function opsRssEntriesView(){
 return (opsSt.rssEntries||[]).slice(0,20).map(function(e){
  var ts=Number(e.published_at||e.fetched_at||0);
  var link=/^https?:\/\//.test(String(e.link||""))?String(e.link):"";
  return{id:String(e.id||e.key||e.title||""),
   title:String(e.title||"未命名条目"),link:link,
   source:String(e.source_name||"订阅源"),
   at:ts?new Date(ts*1000).toISOString().slice(0,16).replace("T"," "):""}})}
function opsAction(act,id){
 var A=window.JarvisAdapter;if(!A||!A.live)return;
 function fail(e){opsSt.err=_zhErr(e);opsSt.busy="";opsRender()}
 if(act==="refresh"){opsSt.err="";opsLoad();return}
 if(act==="rss-refresh"){opsSt.busy="rss-refresh";opsRender();
  rssReload("已刷新订阅清单。").catch(rssFail);return}
 if(act==="rss-add"||act==="rss-update"){
  var rp={};try{rp=JSON.parse(String(id||"{}"))}catch(e){rp={}}
  var mins=Number(rp.intervalMin||60);
  if(!String(rp.name||"").trim()||!String(rp.url||"").trim()){
   opsSt.rssMsg="订阅源名称和地址都要填。";opsRender();return}
  if(!(mins>=5&&mins<=10080)){
   opsSt.rssMsg="拉取间隔请填 5–10080 分钟。";opsRender();return}
  opsSt.busy=act;opsSt.rssMsg="";opsRender();
  rssCall(act==="rss-add"?"add":"update",
   {id:rp.id,name:String(rp.name).trim(),url:String(rp.url).trim(),
    interval_seconds:Math.round(mins*60),enabled:!!rp.enabled})
   .then(function(){return rssReload(
     act==="rss-add"?"订阅源已添加，点「立即拉取」可马上抓一次。"
                    :"订阅源修改已保存。")})
   .catch(rssFail);return}
 if(act==="rss-toggle"){
  var sub=(opsSt.rssSubs||[]).filter(function(x){
   return String(x.id)===String(id)})[0];
  if(!sub){opsSt.rssMsg="找不到这个订阅源，请刷新。";opsRender();return}
  opsSt.busy="rss-toggle";opsRender();
  rssCall("toggle",{id:id,enabled:!sub.enabled})
   .then(function(){return rssReload(
     sub.enabled?"订阅源已停用，不再巡检拉取。":"订阅源已启用。")})
   .catch(rssFail);return}
 if(act==="rss-fetch"){opsSt.busy="rss-fetch";
  opsSt.rssMsg="正在拉取…";opsRender();
  rssCall("fetch",{id:id}).then(function(d){
   var msg;
   if(d&&d.status==="ok")msg="拉取完成：新条目 "
     +Number(d.new_entries||0)+" 条（共 "+Number(d.total_entries||0)+" 条）。";
   else if(d&&d.status==="not_modified")
     msg="服务器确认内容未变化，没有新条目。";
   else msg="拉取未成功（"+String((d&&d.status)||"未知")+"）"
     +((d&&d.error)?"："+String(d.error).slice(0,120):"");
   return rssReload(msg)}).catch(rssFail);return}
 if(act==="rss-delete-ask"){opsSt.confirm="rss-delete:"+id;opsRender();return}
 if(act==="rss-delete"){opsSt.busy="rss-delete";opsSt.confirm="";opsRender();
  rssCall("delete",{id:id})
   .then(function(){return rssReload("订阅源已删除，其条目一并移除。")})
   .catch(rssFail);return}
 if(act==="triage-refresh"){opsSt.busy="triage-refresh";opsRender();
  triageReload("已刷新分诊清单。").catch(triageFail);return}
 if(act==="triage-run"){opsSt.busy="triage-run";opsRender();
  triageCall("run",{}).then(function(d){
   return triageReload("分诊完成：新分诊 "+Number((d&&d.triaged)||0)+" 条。")})
   .catch(triageFail);return}
 if(act==="triage-save"){var tp={};try{tp=JSON.parse(String(id||"{}"))}catch(e){tp={}}
  opsSt.busy="triage-save";opsRender();
  triageCall("save",{id:tp.id,draft:String(tp.draft||"")})
   .then(function(){return triageReload("草稿已保存。")})
   .catch(triageFail);return}
 if(act==="triage-request-send"){opsSt.busy="triage-request-send";opsRender();
  triageCall("request-send",{id:id}).then(function(d){
   return triageReload("已建发送审批单 "+String((d&&d.approval_id)||"")
    +"，去审批中心批准后回来点「已批准，发送」。")})
   .catch(triageFail);return}
 if(act==="triage-send"){var sp={};try{sp=JSON.parse(String(id||"{}"))}catch(e){sp={}}
  opsSt.busy="triage-send";opsRender();
  triageCall("send",{id:sp.id,approval_id:sp.approvalId})
   .then(function(){return triageReload("回复已发送并归档。")})
   .catch(triageFail);return}
 if(act==="triage-archive"){opsSt.busy="triage-archive";opsRender();
  triageCall("archive",{id:id})
   .then(function(){return triageReload("已归档。")})
   .catch(triageFail);return}
 if(act==="chaos-drill"){opsSt.busy="chaos-drill";opsRender();
  A.opsChaosDrill().then(function(d){opsSt.busy="";
   var c=(d&&d.counts)||{};
   toast("隔离演练完成："+Number(c.passed||0)+"/"+Number(c.total||0)+" 项通过（真数据零触碰）");
   opsLoad()}).catch(fail);return}
 if(act==="sidecar-restart"){opsSt.busy="sidecar-restart";opsRender();
  A.opsSidecarRestart().then(function(){opsSt.busy="";toast("双引擎已重启");opsLoad()}).catch(fail);return}
 if(act==="logs-save"){var parts=String(id||"").split(":");
  var days=parseInt(parts[0],10),capMiB=parseFloat(parts[1]);
  if(!(days>=0&&days<=3650)||!(capMiB>=0)){
   opsSt.err="日志保留请填 0–3650 天与不小于 0 的 MiB 上限";opsRender();return}
  opsSt.busy="logs-save";opsRender();
  A.opsLogsSave(days,Math.round(capMiB*1048576))
   .then(function(d){opsSt.busy="";opsSt.logs=d;opsSt.logsErr="";
    toast("日志保留已保存");opsRender()}).catch(fail);return}
 if(act==="logs-prune"){opsSt.busy="logs-prune";opsRender();
  A.opsLogsPrune().then(function(d){opsSt.busy="";
   if(d&&d.state){opsSt.logs=d.state;opsSt.logsErr=""}
   var del=(d&&d.report&&d.report.deleted)||[];
   toast(del.length?("已清理 "+del.length+" 个旧日志备份"):"没有需要清理的旧日志备份");
   opsRender()}).catch(fail);return}
 if(act==="kb-expiring"){opsSt.busy="kb-expiring";opsSt.kbDetail="正在读取临期文档…";opsRender();
  A.expiringEnterpriseDocuments(30,20,curSpaceId()).then(function(d){
   opsSt.busy="";var rows=(d&&d.documents)||[],cnt=(d&&d.counts)||{};
   opsSt.kbDetail="临期文档（30 天内，"+(curSpaceId()?"当前空间口径，后端验成员":"全部可见口径")
    +"）：已过期 "+Number(cnt.expired||0)+" 篇 · 临期 "+Number(cnt.expiring||0)+" 篇"
    +(rows.length?"："+rows.slice(0,5).map(function(x){
      return "「"+(x.title||"未命名")+"」"+(x.expiry_state==="expired"?"已过期":"临期")
       +(x.expires_at?"（到期 "+String(x.expires_at).slice(0,10)+"）":"")}).join("、")
     +(rows.length>5?" 等共 "+rows.length+" 篇":""):"（暂无）");
   opsRender()}).catch(function(e){opsSt.busy="";
   opsSt.kbDetail="读不到临期文档："+_zhErr(e);opsRender()});return}
 if(act==="kb-docs"){opsSt.busy="kb-docs";opsSt.kbDocs="正在读取文档名单…";opsRender();
  A.listEnterpriseDocuments({limit:20,offset:0,spaceId:curSpaceId()}).then(function(d){
   opsSt.busy="";var rows=(d&&d.documents)||[];
   opsSt.kbDocs="文档名单（"+(curSpaceId()?"当前空间口径，后端验成员":"全部可见口径")
    +"）：共 "+Number((d&&d.total)||rows.length)+" 篇"
    +(rows.length?"："+rows.slice(0,5).map(function(x){
      return "「"+(x.title||"未命名")+"」"}).join("、")
     +(rows.length>5?" 等本页 "+rows.length+" 篇":""):"（暂无）");
   opsRender()}).catch(function(e){opsSt.busy="";
   opsSt.kbDocs="读不到文档名单："+_zhErr(e);opsRender()});return}
 if(act==="identity-list"){opsSt.busy="identity-list";
  opsSt.identityDetail="正在读取身份名单…";opsRender();
  A.identityPrincipals().then(function(d){
   opsSt.busy="";var rows=(d&&d.principals)||[];
   opsSt.identityDetail="身份名单（账号作用域内，后端裁定）：共 "
    +Number((d&&d.total)||rows.length)+" 个主体"
    +(rows.length?"："+rows.slice(0,5).map(function(x){
      return (x.kind||"主体")+":"+(x.principal||x.id||"未命名")}).join("、")
     +(rows.length>5?" 等本页 "+rows.length+" 个":""):"（暂无）");
   opsRender()}).catch(function(e){opsSt.busy="";
   opsSt.identityDetail="读不到身份名单："+_zhErr(e);opsRender()});return}
 if(act==="identity-perms"){opsSt.busy="identity-perms";
  opsSt.identityPerms="正在读取权限名单…";opsRender();
  A.identityPermissions().then(function(d){
   opsSt.busy="";var rows=(d&&d.grants)||[];
   opsSt.identityPerms="权限名单（账号作用域内，后端裁定，只读）：共 "
    +Number((d&&d.count)||rows.length)+" 条授权"
    +(d&&d.truncated?"（已达上限截断）":"")
    +(rows.length?"："+rows.slice(0,5).map(function(x){
      return (x.principal||"主体")+" → "+(x.permission||"权限")}).join("、")
     +(rows.length>5?" 等本页 "+rows.length+" 条":""):"（暂无）");
   opsRender()}).catch(function(e){opsSt.busy="";
   opsSt.identityPerms="读不到权限名单："+_zhErr(e);opsRender()});return}
 if(act==="ready-check"){opsSt.busy="ready-check";
  opsSt.readyDetail="正在做就绪检查…";opsRender();
  function showReady(d){
   opsSt.busy="";var checks=(d&&d.checks)||{};
   var names=Object.keys(checks);
   var bad=names.filter(function(k){
     return checks[k]&&checks[k].status&&checks[k].status!=="healthy"});
   opsSt.readyDetail="就绪状态："+((d&&d.user_message)||
     ((d&&d.status)==="ready"?"系统就绪":"系统未完全就绪"))
    +"（检查 "+names.length+" 项"
    +(bad.length?"，需关注 "+bad.length+" 项："+bad.slice(0,5).join("、"):"，全部通过")
    +"）";
   opsRender()}
  A.readyCheck().then(showReady).catch(function(e){
   if(e&&e.body&&e.body.status){showReady(e.body);return}
   opsSt.busy="";
   opsSt.readyDetail="读不到就绪状态："+_zhErr(e);opsRender()});return}
 if(act==="desktop-status"){opsSt.busy="desktop-status";
  opsSt.desktopDetail="正在读取会话状态…";opsRender();
  A.desktopStatus().then(function(d){
   opsSt.busy="";var rows=(d&&d.sessions)||[];
   var holder=d&&d.desktop_held_by_other;
   opsSt.desktopDetail="会话状态（Owner 门，后端裁定）：共 "+rows.length+" 个会话"
    +(holder?" · 桌面锁被占用":" · 桌面锁未被占用")
    +(rows.length?"："+rows.slice(0,5).map(function(x){
      return (x.bot_key||x.session_id||"会话")+"（"+(x.status||"未知")+"）"}).join("、")
     +(rows.length>5?" 等共 "+rows.length+" 个":""):"（暂无会话）");
   opsRender()}).catch(function(e){opsSt.busy="";
   opsSt.desktopDetail="读不到会话状态："+_zhErr(e);opsRender()});return}
 if(act==="cancel"){opsSt.confirm="";opsRender();return}
 if(act==="copyver"){var v=opsSnapshot().version;
   JarvisClean.copyText(v).then(function(ok){toast(ok?"版本已复制":"复制失败："+v)});return}
 if(act==="restore-ask"){opsSt.confirm="restore:"+id;opsRender();return}
 if(act==="revoke-ask"){opsSt.confirm="revoke:"+id;opsRender();return}
 if(act==="check"){opsSt.busy="check";opsRender();
   A.opsUpgradeCheck().then(function(d){opsSt.busy="";opsSt.up=(d&&d.status)||opsSt.up;opsSt.upErr="";
     toast(d&&d.check&&d.check.message?d.check.message:"检查完成");opsRender()}).catch(function(e){opsSt.upErr=_zhErr(e);fail(e)});return}
 if(act==="backup"){opsSt.busy="backup";opsRender();
   A.backupRunNow().then(function(d){opsSt.busy="";toast((d&&d.message)||"备份完成");opsLoad()}).catch(fail);return}
 if(act==="drill"){A.opsBackupDrill().then(function(){toast("恢复演练完成")}).catch(fail);return}
 if(act==="restore"){opsSt.confirm="";A.opsBackupRestore(id).then(function(){toast("已恢复备份");opsLoad()}).catch(fail);return}
 if(act==="pair"){A.createPairingCode().then(function(d){opsSt.pair=(d&&d.code)||"";toast("配对码已生成，只显示这一次");opsRender()}).catch(fail);return}
 if(act==="revoke"){opsSt.confirm="";A.revokePairedDevice(id).then(function(){toast("设备已撤销");opsLoad()}).catch(fail);return}
 if(act==="diag"){A.opsDiagnostics().then(function(blob){
   var a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="jarvis-diagnostics.zip";
   document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500);
   toast("诊断包导出已开始")}).catch(fail);return}
}
window.opsHook=function(){if(cur==="general"&&!opsSt.loaded)opsLoad()};
if(window.JarvisClean&&JarvisClean.register)JarvisClean.register("ops",{load:opsLoad,render:opsRender});
window.setGo=function(go,v){if(go==="phShow")phShow(v);else show(v)};
window.setToggle=function(k){var off=localStorage.getItem(k)==="0";localStorage.setItem(k,off?"1":"0");window.renderSettings()};
window.setMotion=function(){if(window.JarvisPerf)JarvisPerf.setManualReduced(!JarvisPerf.manualReduced());window.renderSettings()};
window.setPerfFull=function(){if(window.JarvisPerf)JarvisPerf.setMode(JarvisPerf.mode()==="full"?"auto":"full");window.renderSettings()};
window.setExport=function(){try{var list=(state.employees||[]).map(function(e){return{name:e.name,role:e.role,desc:e.desc,dept:e.dept,avatar_id:e.avatar_id}});var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(list,null,2)],{type:"application/json"}));a.download="jarvis-bots.json";a.click();toast("已导出 "+list.length+" 位员工（不含密钥）")}catch(e){toast("导出失败")}};
/* 第十二批片A 导入 Bot 真接:live 经 adapter createEmployee 逐个真落库到
   当前空间(_spaceFilter/company+space 双传,后端 _resolve_company_space
   门照旧,跨空间/不存在空间逐条失败报真因不冒充);同名(已有/文件内)
   跳过,单次上限 100,成功/跳过/失败计数如实 toast。演示模式本机导入
   同口径去重并明示只存本机。导出格式 name/role/desc/dept/avatar_id。 */
window.setImport=function(f){if(!f)return;f.text().then(async function(t){
 var list;try{var a=JSON.parse(t);list=Array.isArray(a)?a:(a.employees||[])}
 catch(e){toast("导入失败：文件不是有效的员工名单");return}
 var named=(Array.isArray(list)?list:[]).filter(function(e){
  return e&&String(e.name||"").trim()});
 var over=Math.max(0,named.length-100);
 var seen=new Set((state.employees||[]).map(function(e){return e.name}));
 var skipped=0,rows=[];
 named.slice(0,100).forEach(function(e){var n=String(e.name).trim();
  if(seen.has(n)){skipped++;return}seen.add(n);rows.push(e)});
 if(!rows.length){toast("导入完成：没有可导入的员工"
  +(skipped?"，同名跳过 "+skipped+" 位":""));return}
 var avatarOf=function(e){var id=String(e.avatar_id||"");
  return (id&&id!=="jarvis-family-00"&&typeof AVATARS!=="undefined"
   &&AVATARS.some(function(x){return x.id===id}))?id:"jarvis-family-01"};
 var tail=(skipped?"，同名跳过 "+skipped+" 位":"")
  +(over?"，超过单次上限未导入 "+over+" 位":"");
 if(window.JarvisAdapter&&JarvisAdapter.live){
  var companyId=window._spaceFilter||null;
  var spaceId=(companyId&&window.JarvisClean&&JarvisClean.space)
   ?JarvisClean.space.spaceIdOf(companyId):null;
  var ok=0,failed=0,firstErr="";
  toast("正在导入 "+rows.length+" 位员工…");
  for(var i=0;i<rows.length;i++){var e=rows[i];
   try{var created=await JarvisAdapter.createEmployee({
     name:String(e.name).trim(),desc:String(e.desc||""),
     role:String(e.role||""),dept:String(e.dept||""),
     avatar_id:avatarOf(e),companyId:companyId,spaceId:spaceId,
     model:"继承全局默认",backupModel:"继承全局默认",
     memoryScope:"private"});
    state.employees.push(created);
    state.chats=state.chats||{};state.chats[created.id]=state.chats[created.id]||[];
    ok++}
   catch(err){failed++;if(!firstErr)firstErr=JarvisAdapter.errorText(err)}}
  renderAll();
  toast("已导入 "+ok+" 位员工"+tail
   +(failed?"，失败 "+failed+" 位："+firstErr:""));
  return}
 rows.forEach(function(e,i){state.employees.push({
  id:"imp-"+Date.now()+"-"+i,name:String(e.name).trim(),
  role:String(e.role||e.desc||""),desc:String(e.desc||""),
  avatar_id:avatarOf(e),dept:e.dept||"未分部门",
  companyId:window._spaceFilter||""})});
 save();renderAll();
 toast("已导入 "+rows.length+" 位员工（演示模式只存本机）"+tail)})};
window.renderSettings=function(){
 if(window.JarvisPerf)JarvisPerf.apply();
 var a=document.getElementById("settingsWrap"),b=document.getElementById("phSettingsWrap");
 var _m=document.body.classList.contains("mobile");
 var _o=_m?a:b;if(_o)_o.textContent="";
 var _t=_m?b:a;
 if(_t&&window.JarvisIslandsBoot&&JarvisIslandsBoot.mountSettingsIsland)
  JarvisIslandsBoot.mountSettingsIsland(_t,settingsSnapshot(),settingsBridge);
 if(cur==="general"){if(window.pushEnsureLoad)pushEnsureLoad();
  if(window.legacyEnsureLoad)legacyEnsureLoad();
  if(window.exportClaimEnsureLoad)exportClaimEnsureLoad()}
 if(cur==="bot"&&window.rrEnsureLoad)rrEnsureLoad();
 if(cur==="usage"&&window.JarvisUsage)JarvisUsage.open();
 if(cur==="perm")apprTierMount();
 jcMountCards(_t||document);
 if(window.opsHook)opsHook();
 if(cur==="perm"&&window.apprTierLoad)apprTierLoad();
 JarvisClean.runRenderHooks("renderSettings");
 /* 同 work/skills render：异步 load 后 renderSettings 重绘，
    触发 enhancer 使 en 模式渲染后 rAF 即应用，免节流竞态。 */
 if(window.JarvisClean)JarvisClean.runEnhancers();
};
})();
