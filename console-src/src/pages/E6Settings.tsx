import React from "react";
import { useApi } from "../lib/api";
import { e4store } from "../lib/e4store";
import { e6store, fmtDate, applyFontFamily } from "../lib/e6store";
/* E6 子批 1（551–575）设置聚合：556 通知设置 / 557 日期格式 / 558 时区（表单在
   设置页下方既有 TimezoneForm）/ 559 字体 / 560 快捷键 / 561 数据 / 562 隐私 /
   563 关于 / 564 检查更新（既有区块在下方）/ 565 反馈入口（仅本机，后端工单属 E20）。 */
const KIND_LABEL: Record<string, string> = { done: "已完成", stuck: "卡住了", needs_decision: "要拍板" };
export default function E6Settings() {
  const [msg, setMsg] = React.useState("");
  const [levels, setLevels] = React.useState(() => e4store.notifLevels);
  const [dnd, setDnd] = React.useState(() => e4store.dnd);
  const [sound, setSound] = React.useState(() => e6store.notifSound);
  const [dateFmt, setDateFmt] = React.useState(() => e6store.dateFormat);
  const [fontFam, setFontFam] = React.useState(() => e6store.fontFamily);
  const [shortcut, setShortcut] = React.useState(() => e6store.searchShortcut);
  const [shortcutsOn, setShortcutsOn] = React.useState(() => e6store.shortcutsEnabled);
  const [fbKind, setFbKind] = React.useState("建议");
  const [fbText, setFbText] = React.useState("");
  const [feedback, setFeedback] = React.useState(() => e6store.feedback());
  const about = useApi("/v1/about");
  const version = (about.data as any)?.version || (about.data as any)?.app_version || "";
  const submitFeedback = () => {
    if (!fbText.trim()) { setMsg("反馈入口：请先写下反馈内容。"); return; }
    e6store.addFeedback(fbKind, fbText.trim());
    setFeedback(e6store.feedback()); setFbText("");
    setMsg("反馈已保存在本机（后端工单未接入，见下方说明）。");
  };
  const exportFeedback = () => {
    const blob = new Blob([JSON.stringify(feedback, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob); const a = document.createElement("a");
    a.href = url; a.download = "jarvis-feedback.json"; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
    setMsg("反馈记录已导出为 JSON。");
  };
  return <>
    <section id="settings-account-e6"><h2>账号设置（551）</h2>
      <p className="a3-sub">账号信息、改密、双重验证、登录设备与退出登录在「我的账号与安全」页。</p>
      <p><a href="#/p/MyAccountSecurity">去账号与安全</a></p></section>
    <section id="settings-notifications-e6"><h2>通知设置（556）</h2>
      <div className="a3-row" aria-label="通知级别开关">{Object.keys(KIND_LABEL).map((k) => <label key={k}><input type="checkbox" aria-label={"显示" + KIND_LABEL[k] + "通知"} checked={levels[k] !== false} onChange={(e) => { const v = { ...levels, [k]: e.target.checked }; setLevels(v); e4store.setNotifLevels(v); setMsg("通知级别已保存（仅本机）。"); }} /> {KIND_LABEL[k]}</label>)}</div>
      <div className="a3-row"><label><input type="checkbox" aria-label="启用免打扰" checked={dnd.enabled} onChange={(e) => { const v = { ...dnd, enabled: e.target.checked }; setDnd(v); e4store.setDnd(v); }} /> 启用免打扰</label>
        <label>开始<input type="time" aria-label="免打扰开始" value={dnd.start} onChange={(e) => { const v = { ...dnd, start: e.target.value }; setDnd(v); e4store.setDnd(v); }} /></label>
        <label>结束<input type="time" aria-label="免打扰结束" value={dnd.end} onChange={(e) => { const v = { ...dnd, end: e.target.value }; setDnd(v); e4store.setDnd(v); }} /></label>
        <label><input type="checkbox" aria-label="通知声音" checked={sound} onChange={(e) => { setSound(e.target.checked); e6store.setNotifSound(e.target.checked); setMsg(e.target.checked ? "通知声音已开（仅本机）。" : "通知声音已关。"); }} /> 通知声音</label></div>
      <p><a href="#/p/Notifications">去通知中心</a></p></section>
    <section id="settings-date-e6"><h2>日期格式（557）</h2>
      <div className="a3-row"><label>日期格式<select aria-label="日期格式" value={dateFmt} onChange={(e) => { setDateFmt(e.target.value); e6store.setDateFormat(e.target.value); setMsg("日期格式已保存（仅本机），预览：" + fmtDate(Date.now())); }}>
        <option>YYYY-MM-DD</option><option>DD/MM/YYYY</option><option>MM/DD/YYYY</option><option>YYYY年MM月DD日</option></select></label>
        <span aria-label="日期预览">{fmtDate(Date.now())}</span></div></section>
    <section id="settings-timezone-e6"><h2>时区设置（558）</h2>
      <p className="a3-sub">时区表单在本页下方「时区」区块，保存后提醒与安排按此时区计算。</p></section>
    <section id="settings-font-e6"><h2>字体设置（559）</h2>
      <div className="a3-row"><label>字体<select aria-label="字体" value={fontFam} onChange={(e) => { setFontFam(e.target.value); e6store.setFontFamily(e.target.value); applyFontFamily(); setMsg("字体已改：" + e.target.value + "（仅本机，立即生效）。"); }}>
        <option>系统默认</option><option>衬线</option><option>等宽</option><option>圆体</option></select></label>
        <span className="a3-sub">字号在上方「显示与护眼」区块调整。</span></div></section>
    <section id="settings-shortcuts-e6"><h2>快捷键设置（560）</h2>
      <div className="a3-row"><label><input type="checkbox" aria-label="启用快捷键" checked={shortcutsOn} onChange={(e) => { setShortcutsOn(e.target.checked); e6store.setShortcutsEnabled(e.target.checked); setMsg(e.target.checked ? "快捷键已启用（仅本机）。" : "快捷键已停用。"); }} /> 启用快捷键</label>
        <label>全局搜索快捷键 Ctrl/⌘ +<input aria-label="搜索快捷键字母" maxLength={1} size={2} value={shortcut} onChange={(e) => { const v = e.target.value.toLowerCase().replace(/[^a-z0-9]/g, ""); setShortcut(v); if (v) { e6store.setSearchShortcut(v); setMsg("搜索快捷键已保存：Ctrl/⌘+" + v.toUpperCase() + "（仅本机）。"); } }} /></label></div>
      <p className="a3-sub">当前：Ctrl/⌘+{shortcut.toUpperCase() || "K"} 打开全局搜索并聚焦搜索框。</p></section>
    <section id="settings-data-e6"><h2>数据设置（561）</h2>
      <p className="a3-sub">导出我的数据归档、导出聊天记录、删除我的数据在「我的数据」页（后端真实端点）；跨机迁移核心数据请用 JARVIS 核心数据迁移包。</p>
      <p><a href="#/p/MyData">去我的数据</a></p></section>
    <section id="settings-privacy-e6"><h2>隐私设置（562）</h2>
      <p className="a3-sub">敏感信息打码在上方「显示与护眼」；联网检索开关在下方「联网检索」；出站清单在「关于与隐私」页实时渲染。</p>
      <p><a href="#/p/About">去关于与隐私</a></p></section>
    <section id="settings-about-e6"><h2>关于（563）</h2>
      <p className="a3-sub">Jarvis · 贾维斯{version ? "，版本 " + version : ""}。版本、许可证与出站清单见关于页。</p>
      <p><a href="#/p/About">查看关于</a></p></section>
    <section id="settings-update-e6"><h2>检查更新（564）</h2>
      <p className="a3-sub">更新状态与「检查更新」按钮在本页下方区块，由后端实时返回。</p></section>
    <section id="settings-feedback-e6"><h2>反馈入口（565）</h2>
      <p className="a3-sub">后端工单未接入（属 E20 另线）：反馈先保存在本机，可导出 JSON 交给维护者，绝不冒充已提交到服务器。</p>
      <div className="a3-row"><label>类型<select aria-label="反馈类型" value={fbKind} onChange={(e) => setFbKind(e.target.value)}>
        <option>建议</option><option>问题</option><option>其他</option></select></label></div>
      <div className="a3-row"><label>反馈内容<textarea aria-label="反馈内容" rows={3} cols={48} value={fbText} onChange={(e) => setFbText(e.target.value)} placeholder="写下你的建议或遇到的问题" /></label></div>
      <div className="wb-page-actions"><button type="button" className="wb-primary-btn" onClick={submitFeedback}>保存反馈（仅本机）</button>
        <button type="button" className="wb-quiet-btn" disabled={feedback.length === 0} onClick={exportFeedback}>导出反馈记录</button>
        <span role="status">{msg}</span></div>
      {feedback.length > 0 && <ul aria-label="本机反馈记录">{feedback.map((f) => <li key={f.id}>{f.kind} · {fmtDate(f.at)} · {f.text} <button type="button" className="wb-quiet-btn" aria-label={"删除反馈 " + f.text} onClick={() => { e6store.deleteFeedback(f.id); setFeedback(e6store.feedback()); }}>删除</button></li>)}</ul>}
    </section>
  </>;
}
