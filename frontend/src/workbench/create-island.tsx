// Create-Bot island. Form flow adapted from Rakazo create-bot-dialog and
// OpenMausBot NewBotDialog (Apache-2.0); JARVIS form stays name / one-line
// duty / mascot family, advanced settings remain in the profile page.
// Live path goes through the backend creation-drafts contract via bridge.
import React, { useState } from "react";
import { createRoot } from "react-dom/client";

export interface CreateBridge {
  avatars: { id: string; name: string; html: string }[];
  suggestName(): string;
  onConfirm(form: { name: string; desc: string; avatarId: string }): Promise<void>;
  onClose(): void;
}

function CreateForm({ bridge, first }: { bridge: CreateBridge; first: boolean }) {
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [avatarId, setAvatarId] = useState(bridge.avatars[0]?.id ?? "");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const valid = name.trim().length > 0 && desc.trim().length > 0;
  async function confirm() {
    if (!valid || busy) return;
    setBusy(true); setErr("");
    try {
      await bridge.onConfirm({ name: name.trim(), desc: desc.trim(), avatarId });
    } catch (e: any) {
      setErr("创建失败：" + (e?.message ?? e) + "。可修改后重试。");
      setBusy(false);
    }
  }
  return (
    <div className="jc-create">
      <style>{`.jc-create label{display:block;margin:12px 0 4px;font-size:13px;color:var(--ink2)}
.jc-create input{width:100%;box-sizing:border-box;margin-top:4px}
.jc-create .av-grid{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin:14px 0}
.jc-create .av-cell{padding:2px;border:2px solid transparent;border-radius:12px;background:var(--surface2,#f3efe6);cursor:pointer}
.jc-create .av-cell.on{border-color:var(--accent,#b06a2c)}
.jc-create .av-cell img{width:100%;height:auto;display:block;border-radius:10px}
.jc-create .acts{display:flex;justify-content:flex-end;gap:8px;margin-top:8px}
.jc-create .err{color:var(--red,#c0392b);font-size:13px}
@media(max-width:640px){.jc-create .av-grid{grid-template-columns:repeat(4,1fr)}}`}</style>
      <h3>{first ? "创建第一位 Bot" : "创建一位 AI 员工"}</h3>
      <p className="sub">名字、一句话职责、吉祥物都由你定。</p>
      <label>名字
        <input id="fName" value={name} autoFocus placeholder="例如：小秘"
          onChange={(e) => setName(e.target.value)} />
      </label>
      <button type="button" className="chip" onClick={() => setName(bridge.suggestName())}>随机名字</button>
      <label>一句话职责
        <input id="fDesc" value={desc} placeholder="例如：帮我处理客户询盘和报价"
          onChange={(e) => setDesc(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") void confirm(); }} />
      </label>
      <div className="av-grid" id="avGrid" role="radiogroup" aria-label="吉祥物家族">
        {bridge.avatars.map((a) => (
          <button key={a.id} type="button" role="radio" aria-checked={avatarId === a.id}
            className={"av-cell" + (avatarId === a.id ? " on" : "")} title={a.name}
            onClick={() => setAvatarId(a.id)}
            dangerouslySetInnerHTML={{ __html: a.html }} />
        ))}
      </div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="acts">
        <button type="button" className="btn-g" onClick={() => bridge.onClose()}>取消</button>
        <button type="button" className="btn-p" disabled={!valid || busy} onClick={() => void confirm()}>
          {busy ? "创建中…" : "确认创建"}
        </button>
      </div>
    </div>
  );
}

export function mountCreateIsland(el: HTMLElement, bridge: CreateBridge, first: boolean) {
  const root = createRoot(el);
  root.render(<CreateForm bridge={bridge} first={first} />);
  return () => root.unmount();
}
