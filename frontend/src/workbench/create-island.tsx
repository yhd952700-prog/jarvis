// Create-Bot island. Form flow adapted from Rakazo create-bot-dialog and
// OpenMausBot NewBotDialog (Apache-2.0); JARVIS form stays name / one-line
// duty / mascot family, advanced settings remain in the profile page.
// Live path goes through the backend creation-drafts contract via bridge.
// Styling lives in the single ui2 stylesheet (modal/avgrid/avopt/modal-foot
// classes shared with the edit form) — no component-local style block.
import React, { useRef, useState } from "react";
import { useFocusTrap } from "./a11y";
import { createRoot } from "react-dom/client";
import { FormField } from "./form-island";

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
  const boxRef = useRef<HTMLDivElement>(null);
  useFocusTrap(boxRef, { initialFocus: "#fName" });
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
    <div className="jc-create" ref={boxRef} role="dialog"
      aria-modal="true" tabIndex={-1}
      aria-label={first ? "创建第一位 Bot" : "创建一位 AI 员工"}>
      <button type="button" className="modal-close" aria-label="关闭"
        onClick={() => bridge.onClose()}>×</button>
      <h3>{first ? "创建第一位 Bot" : "创建一位 AI 员工"}</h3>
      <p className="sub">名字、一句话职责、吉祥物都由你定。</p>
      <FormField label="名字" htmlFor="fName">
        <input id="fName" value={name} placeholder="例如：小秘"
          onChange={(e) => setName(e.target.value)} />
      </FormField>
      <button type="button" className="chip" onClick={() => setName(bridge.suggestName())}>随机名字</button>
      <FormField label="一句话职责" htmlFor="fDesc" error={err || undefined}>
        <input id="fDesc" value={desc} placeholder="例如：帮我处理客户询盘和报价"
          aria-invalid={err ? true : undefined}
          aria-describedby={err ? "fDesc-err" : undefined}
          onChange={(e) => setDesc(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") void confirm(); }} />
      </FormField>
      <div className="avgrid" id="avGrid" role="radiogroup" aria-label="吉祥物家族"
        onKeyDown={(e) => {
          if (!["ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp",
                "Home", "End"].includes(e.key)) return;
          e.preventDefault();
          const list = bridge.avatars;
          const cur = Math.max(0, list.findIndex((a) => a.id === avatarId));
          const next = e.key === "Home" ? 0
            : e.key === "End" ? list.length - 1
            : (cur + (e.key === "ArrowRight" || e.key === "ArrowDown"
                ? 1 : -1) + list.length) % list.length;
          setAvatarId(list[next].id);
          (e.currentTarget.querySelectorAll<HTMLButtonElement>(
            "button")[next])?.focus();
        }}>
        {bridge.avatars.map((a) => (
          <button key={a.id} type="button" role="radio" aria-checked={avatarId === a.id}
            tabIndex={avatarId === a.id ? 0 : -1}
            className={"avopt" + (avatarId === a.id ? " sel" : "")} title={a.name}
            aria-label={a.name}
            onClick={() => setAvatarId(a.id)}>
            <img loading="lazy" decoding="async" src={a.src} alt={a.name} />
            <span>{a.name}</span>
          </button>
        ))}
      </div>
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
