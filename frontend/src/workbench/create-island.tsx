// Create-Bot island. Form flow adapted from Rakazo create-bot-dialog and
// OpenMausBot NewBotDialog (Apache-2.0); JARVIS form stays name / one-line
// duty / mascot family, advanced settings remain in the profile page.
// Live path goes through the backend creation-drafts contract via bridge.
// Styling lives in the single ui2 stylesheet (modal/avgrid/avopt/modal-foot
// classes shared with the edit form) — no component-local style block.
import React, { useState } from "react";
import { createRoot } from "react-dom/client";

export interface CreateBridge {
  avatars: { id: string; name: string; src: string }[];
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
      <button type="button" className="modal-close" aria-label="关闭"
        onClick={() => bridge.onClose()}>×</button>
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
      <div className="avgrid" id="avGrid" role="radiogroup" aria-label="吉祥物家族">
        {bridge.avatars.map((a) => (
          <button key={a.id} type="button" role="radio" aria-checked={avatarId === a.id}
            className={"avopt" + (avatarId === a.id ? " sel" : "")} title={a.name}
            aria-label={a.name}
            onClick={() => setAvatarId(a.id)}>
            <img loading="lazy" decoding="async" src={a.src} alt={a.name} />
            <span>{a.name}</span>
          </button>
        ))}
      </div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="modal-foot">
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
