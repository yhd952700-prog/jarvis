// Modal / form / space-menu island. Dialog form flow adapted from
// Rakazo create-bot-dialog (1cf4ae33, Apache-2.0) and OpenMausBot
// NewBotDialog (a6a2b8b4, Apache-2.0); confirm-dialog shape follows
// Paperclip (76e93e69, MIT). Structured snapshots only: the host
// (adapter/store) stays the single business-state authority and every
// submit goes back through the existing single adapter channel via
// bridge callbacks that resolve "" on success or an error message.
// Styling lives in the single ui2 stylesheet (modal/modal-foot/
// jc-space-menu/ic-* classes) — no component-local style block,
// no HTML-string channel. Secret form values live only in component
// state and are cleared on submit/unmount, never persisted/logged.
import React, { useEffect, useRef, useState } from "react";
import { DispatchForm, FormSelect } from "./form-island";
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { OwnPick, type OwnPickSnapshot } from "./cards-island";
import { SearchIcon } from "./icons";
import { loadLogViewer, stepLogLines } from "./log-lines";
import { useFocusTrap, menuKeyDown, focusFirstMenuItem,
  menuFocusRestore } from "./a11y";
import { loadAssist } from "./assist-loader";

export interface VaultFieldSnap {
  key: string; label: string; required: boolean;
  inputType: string; value: string; placeholder: string;
}
export type ModalSnap =
  | { kind: "confirm"; eggSrc?: string; title: string; body: string[];
      confirmLabel: string; cancelLabel?: string; danger?: boolean }
  | { kind: "dispatch"; name: string; employees?: { id: string; name: string }[];
      employeeId?: string; spaceLabel?: string; initialText?: string }
  | { kind: "space-create"; existingNames?: string[];
      members: { id: string; name: string; identity?: string;
        role?: string }[] }
  | { kind: "draft-create"; leaderName: string; desc: string;
      lockedSpaceName?: string; spaces: { id: string; name: string }[] }
  | { kind: "staged-confirm"; name: string; desc: string;
      leaderName?: string; stagedSkills: string[];
      stagedRoutines: string[] }
  | { kind: "staged-result"; name: string; leaderName?: string;
      skills: { name: string; status: string; enabled: boolean }[];
      routines: { name: string; enabled: boolean;
        webhookSecret?: string }[] }
  | { kind: "vault-form"; live: boolean; entryId: string; label: string;
      type: string; typeLocked: boolean;
      types: { id: string; label: string }[];
      fieldsByType: Record<string, VaultFieldSnap[]>;
      ownPick: OwnPickSnapshot }
  | { kind: "vault-reveal"; title: string;
      rows: { label: string; value: string }[] }
  | { kind: "vault-use"; label: string;
      employees: { id: string; name: string }[] }
  | { kind: "log"; title: string; emptyText: string;
      steps: { title: string; sub: string }[] };

export interface ModalBridge {
  onClose(): void;
  onConfirm?(): Promise<string>;
  onDispatch?(employeeId: string, text: string): Promise<string>;
  onCreateSpace?(name: string, memberIds: string[]): Promise<string>;
  onDraftCreate?(form: { name: string; desc: string; companyId: string;
    avatarId: string }): Promise<string>;
  onStagedConfirm?(): Promise<string>;
  onStagedDiscard?(): void;
  onVaultSave?(form: { entryId: string; label: string; type: string;
    fields: Record<string, string> }): Promise<string>;
  onVaultGen?(): Promise<string>;
  onVaultUse?(agentId: string, purpose: string): Promise<string>;
}

// beauty6-b70: one-time secret / revealed value copy must answer
// the click (186 logic 072/077). Routes through the sole clipboard
// authority (assist chunk copy-to-clipboard, same as the session
// island) and reports ok/failure on the button itself; the old
// fire-and-forget write swallowed rejections and stayed silent
// where the Clipboard API is absent. Label resets after 2s.
function CopyButton({ text, label }: { text: string; label: string }) {
  const [state, setState] = useState("");
  const timer = useRef<number | undefined>(undefined);
  useEffect(() => () => window.clearTimeout(timer.current), []);
  function go() {
    loadAssist()
      .then((mod) => mod.copyText(text))
      .then((ok) => setState(ok ? "已复制" : "复制失败：浏览器拒绝剪贴板"))
      .catch(() => setState("复制失败：剪贴板组件加载失败"))
      .finally(() => {
        window.clearTimeout(timer.current);
        timer.current = window.setTimeout(() => setState(""), 2000);
      });
  }
  return (
    <button type="button" className="chip" onClick={go}>
      {state || label}
    </button>
  );
}
function useSubmit() {
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  async function run(fn: () => Promise<string>) {
    if (busy) return;
    setBusy(true); setErr("");
    try {
      const msg = await fn();
      if (msg) { setErr(msg); setBusy(false); }
    } catch (e: any) {
      setErr(String(e?.message ?? e)); setBusy(false);
    }
  }
  return { err, setErr, busy, run };
}

function Foot({ bridge, confirmLabel, cancelLabel, danger, busy, onConfirm }:
  { bridge: ModalBridge; confirmLabel: string; cancelLabel?: string;
    danger?: boolean; busy?: boolean; onConfirm(): void }) {
  return (
    <div className="modal-foot">
      <button type="button" className="btn-g" disabled={busy} onClick={() => bridge.onClose()}>
        {cancelLabel ?? "取消"}
      </button>
      <button type="button" disabled={busy}
        className={"btn-p" + (danger ? " ic-danger" : "")}
        onClick={onConfirm}>
        {busy ? "处理中…" : confirmLabel}
      </button>
    </div>
  );
}

function ConfirmModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "confirm" }>; bridge: ModalBridge }) {
  const { err, busy, run } = useSubmit();
  // beauty6-b9: explicit cancel focus (trap alone left focus on opener).
  useEffect(() => {
    const t = setTimeout(() => document.querySelector<HTMLElement>(
      '[role="dialog"] .modal-foot .btn-g')?.focus(), 400);
    return () => clearTimeout(t);
  }, []);
  return (<>
    {snap.eggSrc ? <img className="egg" src={snap.eggSrc} alt="" /> : null}
    <h3>{snap.title}</h3>
    {snap.body.map((line, i) => <p key={i}>{line}</p>)}
    {err && <p className="jc-modal-err" role="alert">{err}</p>}
    <Foot bridge={bridge} confirmLabel={snap.confirmLabel}
      cancelLabel={snap.cancelLabel} danger={snap.danger} busy={busy}
      onConfirm={() => void run(async () =>
        bridge.onConfirm ? bridge.onConfirm() : "")} />
  </>);
}

function DispatchModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "dispatch" }>; bridge: ModalBridge }) {
  const employees = snap.employees && snap.employees.length
    ? snap.employees : [{ id: snap.employeeId || "", name: snap.name }];
  return (<>
    <h3>派任务</h3>
    <p className="sub">派出后员工开始处理，进度在任务页看；未连接后端时不派出。</p>
    <DispatchForm employees={employees} employeeId={snap.employeeId}
      spaceLabel={snap.spaceLabel} initialText={snap.initialText}
      submitLabel="派出"
      onSubmit={(employeeId, text) =>
        bridge.onDispatch ? bridge.onDispatch(employeeId, text) : Promise.resolve("")} />
    <div className="modal-foot">
      <button type="button" className="btn-g"
        onClick={() => bridge.onClose()}>取消</button>
    </div>
  </>);
}

function SpaceCreateModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "space-create" }>; bridge: ModalBridge }) {
  const [name, setName] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const { err, setErr, busy, run } = useSubmit();
  // CEO manages every space and is never a space member; listing
  // the CEO as pickable put the CEO inside one space (Hughes
  // 2026-12-26 space page showed the CEO as a member).
  const pickable = snap.members.filter((m) => m.identity !== "chief"
    && m.role !== "CEO");
  const dup = !!name.trim()
    && (snap.existingNames ?? []).includes(name.trim());
  const leaderPicked = pickable.some((m) => picked.includes(m.id)
    && (m.identity === "lead" || /负责人/.test(m.role ?? "")));
  function go() {
    const n = name.trim();
    if (!n) { setErr("先填空间名称"); return; }
    if (dup) { setErr("已经有这个空间了，换个名字"); return; }
    void run(async () =>
      bridge.onCreateSpace ? bridge.onCreateSpace(n, picked) : "");
  }
  return (<>
    <h3>创建空间</h3>
    <p className="sub">空间把员工、任务与记录分开，互不串扰。贾维斯管全部空间，不用放进来。</p>
    <label>空间名称 *
      <input id="coName" value={name} maxLength={32}
        placeholder="例如：市场空间"
        onChange={(e) => { setName(e.target.value); setErr(""); }} />
    </label>
    <label>哪些员工在这个空间（可不选，之后再加）
      {picked.length ? " · 已选 " + picked.length + " 位" : ""}</label>
    <div id="coMembers">
      {pickable.length ? pickable.map((m) => (
        <button key={m.id} type="button" data-mid={m.id}
          aria-pressed={picked.includes(m.id)}
          className={"sp-chip" + (picked.includes(m.id) ? " on" : "")}
          onClick={() => setPicked(picked.includes(m.id)
            ? picked.filter((x) => x !== m.id) : [...picked, m.id])}>
          {picked.includes(m.id) ? "✓ " : ""}{m.name}
          {m.role ? " · " + m.role : ""}
        </button>
      )) : <span className="sub">还没有员工，可先建空间，之后再加成员。</span>}
    </div>
    {pickable.length && !leaderPicked
      ? <p className="sub">还没有空间负责人也没关系：可先建空间，之后创建负责人时选这个空间。</p>
      : null}
    {dup && !err
      ? <div className="jc-modal-err" role="alert">已经有这个空间了，换个名字</div>
      : null}
    {err && <div className="jc-modal-err" role="alert">{err}</div>}
    <div className="modal-foot">
      <button type="button" className="btn-g"
        onClick={() => bridge.onClose()}>取消</button>
      <button type="button" className="btn-p"
        disabled={busy || !name.trim() || dup}
        title={!name.trim() ? "先填空间名称"
          : dup ? "已经有这个空间了，换个名字" : undefined}
        onClick={go}>
        {busy ? "处理中…" : "创建空间"}
      </button>
    </div>
  </>);
}

function DraftCreateModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "draft-create" }>; bridge: ModalBridge }) {
  const [name, setName] = useState("");
  const [desc, setDesc] = useState(snap.desc);
  const [companyId, setCompanyId] = useState("");
  const [avatarId, setAvatarId] = useState("jarvis-family-01");
  const { err, setErr, busy, run } = useSubmit();
  function go() {
    if (!name.trim() || !desc.trim()) { setErr("名字和职责都要填"); return; }
    void run(async () => bridge.onDraftCreate
      ? bridge.onDraftCreate({ name: name.trim(), desc: desc.trim(),
          companyId: snap.lockedSpaceName !== undefined ? "" : companyId,
          avatarId })
      : "");
  }
  return (<>
    <h3>创建员工草稿</h3>
    <p>{snap.leaderName} 拟的草稿，你确认后才真创建。汇报对象：{snap.leaderName}。</p>
    <label>员工名称
      <input id="jcDraftName" value={name} placeholder="给它起个名字"
        onChange={(e) => setName(e.target.value)} />
    </label>
    <label>一句话职责
      <textarea id="jcDraftDesc" rows={2} value={desc}
        onChange={(e) => setDesc(e.target.value)} />
    </label>
    {snap.lockedSpaceName !== undefined ? (<>
      <label>所属空间
        <input value={snap.lockedSpaceName} readOnly />
      </label>
      <p className="sub">空间负责人只能在本空间创建员工。</p>
    </>) : (
      <label>所属空间
        <FormSelect id="jcDraftSpace" value={companyId}
          onValueChange={(v) => setCompanyId(v)} searchable aria-label="所属空间">
          <option value="">暂不归属</option>
          {snap.spaces.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </FormSelect>
      </label>
    )}
    <label>吉祥物头像
      <FormSelect id="jcDraftAvatar" value={avatarId}
        onValueChange={(v) => setAvatarId(v)} searchable aria-label="吉祥物头像">
        {Array.from({ length: ((window as any).__JARVIS_MASCOT_FAMILY__?.length || 14) }, (_, i) => {
          const n = String(i + 1).padStart(2, "0");
          return (
            <option key={n} value={"jarvis-family-" + n}>吉祥物 {n}</option>
          );
        })}
      </FormSelect>
    </label>
    {err && <p className="jc-modal-err" role="alert">{err}</p>}
    <Foot bridge={bridge} confirmLabel="确认创建" busy={busy} onConfirm={go} />
  </>);
}

// Staged creation confirm/result (corefusion4final shard B): the host
// staged flow owns the draft; this island only renders the staged
// skills/routines names before confirm and the applied results after.
// Confirming creation never approves a staged skill (pending queue).
function StagedConfirmModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "staged-confirm" }>;
    bridge: ModalBridge }) {
  const { err, busy, run } = useSubmit();
  return (<>
    <h3>确认创建员工</h3>
    <p>{snap.name} · {snap.desc}
      {snap.leaderName ? "。汇报对象：" + snap.leaderName + "。" : ""}
      确认后才真创建；取消会丢弃草稿，不留半成品。</p>
    <div className="set-card">
      <p><b>暂存技能（{snap.stagedSkills.length}）</b></p>
      {snap.stagedSkills.length ? (<>
        <ul>{snap.stagedSkills.map((n) => <li key={n}>{n}</li>)}</ul>
        <p className="sub">确认后进入技能待审队列，批准前不启用；
          确认创建不等于批准技能。</p>
      </>) : <p className="sub">无暂存技能。</p>}
      <p><b>暂存例行（{snap.stagedRoutines.length}）</b></p>
      {snap.stagedRoutines.length ? (<>
        <ul>{snap.stagedRoutines.map((n) => <li key={n}>{n}</li>)}</ul>
        <p className="sub">确认后将创建以上例行，绑定新员工与其所属空间。</p>
      </>) : <p className="sub">无暂存例行。</p>}
    </div>
    {err && <p className="jc-modal-err" role="alert">{err}</p>}
    <div className="modal-foot">
      <button type="button" className="btn-g" disabled={busy}
        onClick={() => bridge.onStagedDiscard?.()}>
        取消并丢弃草稿</button>
      <button type="button" className="btn-p" disabled={busy}
        onClick={() => void run(async () =>
          bridge.onStagedConfirm ? bridge.onStagedConfirm() : "")}>
        {busy ? "处理中…" : "确认创建"}</button>
    </div>
  </>);
}

function StagedResultModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "staged-result" }>;
    bridge: ModalBridge }) {
  return (<>
    <h3>已创建员工「{snap.name}」</h3>
    {snap.leaderName ? <p>向 {snap.leaderName} 汇报。</p> : null}
    <div className="set-card">
      <p><b>暂存技能结果（{snap.skills.length}）</b></p>
      {snap.skills.length ? snap.skills.map((x) => (
        <p key={x.name}>{x.name}：{x.status}
          {x.enabled ? "，已启用" : "，未启用"}</p>
      )) : <p className="sub">无暂存技能。</p>}
      <p><b>暂存例行结果（{snap.routines.length}）</b></p>
      {snap.routines.length ? snap.routines.map((x) => (
        <p key={x.name}>{x.name}：已创建，{x.enabled ? "已启用" : "已停用"}
          {x.webhookSecret ? (<><br />
            Webhook 密钥（只显示这一次，请立即保存）：
            <code>{x.webhookSecret}</code>{" "}
            <CopyButton text={x.webhookSecret!} label="复制密钥" />
            </>) : null}</p>
      )) : <p className="sub">无暂存例行。</p>}
    </div>
    <div className="modal-foot">
      <button type="button" className="btn-p"
        onClick={() => bridge.onClose()}>完成</button>
    </div>
  </>);
}

function VaultFormModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "vault-form" }>; bridge: ModalBridge }) {
  const [label, setLabel] = useState(snap.label);
  const [type, setType] = useState(snap.type);
  const [values, setValues] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const f of snap.fieldsByType[snap.type] ?? []) init[f.key] = f.value;
    return init;
  });
  const { err, setErr, busy, run } = useSubmit();
  const fields = snap.fieldsByType[type] ?? [];
  function changeType(next: string) {
    setType(next);
    const init: Record<string, string> = {};
    for (const f of snap.fieldsByType[next] ?? []) init[f.key] = f.value;
    setValues(init);
  }
  function go() {
    const missing = fields.find((f) => f.required && !(values[f.key] ?? "").trim());
    if (!label.trim()) { setErr("请填名称"); return; }
    if (!snap.entryId && missing) {
      setErr("请填必填项：" + missing.label); return;
    }
    const out: Record<string, string> = {};
    for (const f of fields) out[f.key] = (values[f.key] ?? "").trim();
    void run(async () => {
      const msg = bridge.onVaultSave
        ? await bridge.onVaultSave({ entryId: snap.entryId,
            label: label.trim(), type, fields: out })
        : "";
      if (!msg) setValues({});
      return msg;
    });
  }
  return (<>
    <h3>{snap.entryId ? "编辑保险库条目" : "添加保险库条目"}</h3>
    <p className="sub jc-modal-sub">{snap.live
      ? "凭据只进后端加密存储，列表恒掩码。"
      : "未连接后端：不保存凭据明文，只留掩码条目在本机。"}</p>
    <label>名称 *
      <input id="jcVaultLabel" value={label} autoComplete="off"
        onChange={(e) => setLabel(e.target.value)} />
    </label>
    <label>类型
      <FormSelect id="jcVaultType" value={type} disabled={snap.typeLocked}
        onValueChange={(v) => changeType(v)} aria-label="条目类型">
        {snap.types.map((t) => (
          <option key={t.id} value={t.id}>{t.label}</option>
        ))}
      </FormSelect>
    </label>
    <div id="jcVaultFields">
      {fields.map((f) => (
        <label key={f.key}>
          {f.label}{f.required && !snap.entryId ? " *" : ""}
          <input id={"jcVaultF_" + f.key} type={f.inputType}
            value={values[f.key] ?? ""} placeholder={f.placeholder}
            autoComplete="off"
            onChange={(e) => setValues({ ...values, [f.key]: e.target.value })} />
        </label>
      ))}
    </div>
    <label>归属空间</label>
    <OwnPick snap={snap.ownPick} />
    <p className="sub jc-modal-sub">选了空间就只有那个空间能用；不选则所有空间都能用。</p>
    {type === "login" && (
      <button type="button" className="btn-g jc-block-btn" onClick={() => {
        void (async () => {
          const pw = bridge.onVaultGen ? await bridge.onVaultGen() : "";
          if (pw) setValues((v) => ({ ...v, password: pw }));
        })();
      }}>生成强密码</button>
    )}
    {err && <div id="jcVaultErr" className="jc-modal-err" role="alert">{err}</div>}
    <div className="modal-foot">
      <button type="button" className="btn-g"
        onClick={() => bridge.onClose()}>取消</button>
      <button type="button" className="btn-p" disabled={busy} onClick={go}>
        {busy ? "处理中…" : "保存"}
      </button>
    </div>
  </>);
}

function VaultRevealModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "vault-reveal" }>; bridge: ModalBridge }) {
  return (<>
    <h3>查看保险库条目</h3>
    <p className="sub jc-modal-sub">明文只在此弹窗短暂显示，关闭即清除。</p>
    <div className="jc-detail-rows">
      <div className="jc-detail-row"><span>条目</span><b>{snap.title}</b></div>
      {snap.rows.map((r) => (
        <div className="jc-detail-row" key={r.label}>
          <span>{r.label}</span><b>{r.value}</b>
          <CopyButton text={r.value} label="复制" />
        </div>
      ))}
    </div>
    {!snap.rows.length
      ? <p className="jc-empty-line">还没有可查看的内容。</p> : null}
    <div className="modal-foot">
      <button type="button" className="btn-p"
        onClick={() => bridge.onClose()}>关闭并清除</button>
    </div>
  </>);
}

function VaultUseModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "vault-use" }>; bridge: ModalBridge }) {
  const [agentId, setAgentId] = useState(snap.employees[0]?.id ?? "");
  const [purpose, setPurpose] = useState("");
  const { err, busy, run } = useSubmit();
  return (<>
    <h3>申请使用保险库条目</h3>
    <p className="sub jc-modal-sub">将生成保留边界审批，你批准后员工下次使用时一次性放行，明文不经浏览器。</p>
    {snap.label ? <p className="sub jc-modal-sub">条目：{snap.label}</p> : null}
    {!snap.employees.length
      ? <p className="jc-empty-line">先创建一位员工，再申请使用这条凭据。</p> : null}
    <label>员工
      <FormSelect id="jcVaultAgent" value={agentId}
        onValueChange={(v) => setAgentId(v)} searchable aria-label="员工">
        {snap.employees.map((e) => (
          <option key={e.id} value={e.id}>{e.name}</option>
        ))}
      </FormSelect>
    </label>
    <label>用途
      <input id="jcVaultPurpose" value={purpose} autoComplete="off"
        placeholder="例如：登录供应商后台查订单"
        onChange={(e) => setPurpose(e.target.value)} />
    </label>
    {err && <div id="jcVaultErr2" className="jc-modal-err" role="alert">{err}</div>}
    <div className="modal-foot">
      <button type="button" className="btn-g"
        onClick={() => bridge.onClose()}>取消</button>
      <button type="button" className="btn-p"
        disabled={busy || !snap.employees.length}
        onClick={() => void run(async () =>
          bridge.onVaultUse ? bridge.onVaultUse(agentId, purpose) : "")}>
        {busy ? "处理中…" : "提交审批"}
      </button>
    </div>
  </>);
}

// Task execution log: rendered by the sole log viewer chunk
// (@tanstack/react-virtual + anser, lazy ES module); the old
// hand-written step list is deleted. Chunk load failure is shown
// honestly with the plain lines, never a fabricated viewer.
function LogModal({ snap, bridge }:
  { snap: Extract<ModalSnap, { kind: "log" }>; bridge: ModalBridge }) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [loadErr, setLoadErr] = useState("");
  const lines = stepLogLines(snap.steps);
  useEffect(() => {
    let unmount: (() => void) | null = null;
    let alive = true;
    loadLogViewer()
      .then((mod) => {
        if (alive && hostRef.current) {
          unmount = mod.mount(hostRef.current,
            { lines, emptyText: snap.emptyText, height: 360 });
        }
      })
      .catch(() => { if (alive) setLoadErr("日志组件加载失败"); });
    return () => { alive = false; if (unmount) unmount(); };
    // Lines are a snapshot for this modal instance.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (<>
    <h3>{snap.title}</h3>
    {loadErr ? (<>
      {lines.length ? (<>
        <p className="bc-note">{loadErr}，以下为同一后端记录的纯文本行。</p>
        <pre className="jc-log-plain">
          {lines.map((l) => l.plain).join("\n")}</pre>
      </>) : <p className="jc-empty-line">{snap.emptyText}</p>}
    </>) : lines.length
      ? <div ref={hostRef} />
      : <p className="jc-empty-line">{snap.emptyText}</p>}
    <div className="modal-foot">
      <button type="button" className="btn-g"
        onClick={() => bridge.onClose()}>关闭</button>
    </div>
  </>);
}

const MODAL_LABEL: Record<ModalSnap["kind"], string> = {
  confirm: "确认", dispatch: "派任务", "space-create": "创建空间",
  "draft-create": "创建员工", "staged-confirm": "确认创建",
  "staged-result": "创建结果", "vault-form": "保险库条目",
  "vault-reveal": "查看保险库条目", "vault-use": "申请使用保险库条目",
  log: "记录",
};
function ModalView({ snap, bridge }: { snap: ModalSnap; bridge: ModalBridge }) {
  // Close affordance is rendered by the island itself (sixth batch B:
  // the walkfix enhanceModal enhancer that injected .modal-close into
  // every modal is deleted; each modal island owns its close button).
  // Focus trap/restore: shared focus-trap core (a11y.tsx).
  const ref = useRef<HTMLDivElement>(null);
  // beauty6-b9: delete/danger confirm must land focus on cancel,
  // never on confirm or the opener row (Enter would delete).
  useFocusTrap(ref, { initialFocus: snap.kind === "confirm"
    ? ".modal-foot .btn-g" : "input, textarea, select" });
  return (
    <div ref={ref} role="dialog" aria-modal="true" tabIndex={-1}
      aria-label={"title" in snap && snap.title
        ? snap.title : MODAL_LABEL[snap.kind]}>
      <button type="button" className="modal-close" aria-label="关闭"
        title="关闭（Esc）" aria-keyshortcuts="Escape"
        onClick={() => bridge.onClose()}>×</button>
      <ModalBody snap={snap} bridge={bridge} />
    </div>
  );
}

function ModalBody({ snap, bridge }: { snap: ModalSnap; bridge: ModalBridge }) {
  switch (snap.kind) {
    case "confirm": return <ConfirmModal snap={snap} bridge={bridge} />;
    case "dispatch": return <DispatchModal snap={snap} bridge={bridge} />;
    case "space-create":
      return <SpaceCreateModal snap={snap} bridge={bridge} />;
    case "draft-create":
      return <DraftCreateModal snap={snap} bridge={bridge} />;
    case "staged-confirm":
      return <StagedConfirmModal snap={snap} bridge={bridge} />;
    case "staged-result":
      return <StagedResultModal snap={snap} bridge={bridge} />;
    case "vault-form": return <VaultFormModal snap={snap} bridge={bridge} />;
    case "vault-reveal":
      return <VaultRevealModal snap={snap} bridge={bridge} />;
    case "vault-use": return <VaultUseModal snap={snap} bridge={bridge} />;
    case "log": return <LogModal snap={snap} bridge={bridge} />;
  }
}

export function mountModalIsland(el: HTMLElement, snap: ModalSnap,
  bridge: ModalBridge) {
  const root = createRoot(el);
  flushSync(() => root.render(<ModalView snap={snap} bridge={bridge} />));
  return () => root.unmount();
}

// Space selector menu (jcSpaceMenu): host owns placement via the
// existing pickerPlacement contract and outside-click dismissal;
// the island renders the structured items and emits the pick intent.
export interface SpaceMenuSnap {
  items: { val: string; name: string; sub?: string; on?: boolean;
    disabled?: boolean }[];
}
export function mountSpaceMenu(el: HTMLElement, snap: SpaceMenuSnap,
  bridge: { onPick(val: string): void; onClose?: () => void }) {
  function View() {
    const ref = useRef<HTMLDivElement>(null);
    useEffect(() => { focusFirstMenuItem(ref.current); }, []);
    return (
      <div ref={ref} role="menu" aria-label="选择空间"
        onKeyDown={(e) => menuKeyDown(e, bridge.onClose)}>
    {snap.items.map((it) => (
      <button key={it.val || "__all"} type="button" role="menuitem"
        data-space-val={it.val}
        className={"jc-space-item"
          + (it.val === "__new" ? " jc-space-new" : "")
          + (it.on ? " on" : "")}
        aria-current={it.on ? "true" : undefined}
        disabled={it.disabled}
        onClick={() => bridge.onPick(it.val)}>
        <span>{it.name}</span>
        {it.sub ? <small>{it.sub}</small> : null}
        {it.on ? <span className="jc-space-check" aria-hidden="true">✓</span> : null}
      </button>
    ))}
      </div>
    );
  }
  const restore = menuFocusRestore(el);
  const root = createRoot(el);
  flushSync(() => root.render(<View />));
  return () => { root.unmount(); restore(); };
}

// Inline confirm dialog (replaces native confirm): focus lands on
// cancel for dangerous actions, Escape cancels, Enter confirms.
export function mountInlineConfirm(el: HTMLElement,
  snap: { msg: string; danger: boolean },
  bridge: { onDone(ok: boolean): void }) {
  function View() {
    const cancelRef = useRef<HTMLButtonElement>(null);
    const okRef = useRef<HTMLButtonElement>(null);
    const doneRef = useRef(false);
    function done(v: boolean) {
      if (doneRef.current) return;
      doneRef.current = true;
      bridge.onDone(v);
    }
    const boxRef = useRef<HTMLDivElement>(null);
    useFocusTrap(boxRef, {
      initialFocus: snap.danger ? ".ic-cancel" : ".ic-ok",
    });
    useEffect(() => {
      function onKey(e: KeyboardEvent) {
        if (e.isComposing || e.repeat) return; // b56
        if (e.key === "Escape") {
          e.preventDefault(); e.stopPropagation(); done(false);
        } else if (e.key === "Enter" && !snap.danger
          && document.activeElement !== cancelRef.current
          && document.activeElement !== okRef.current) {
          e.preventDefault(); done(true);
        }
      }
      document.addEventListener("keydown", onKey, true);
      return () => document.removeEventListener("keydown", onKey, true);
    }, []);
    return (
      <div className="modal ic-modal" ref={boxRef} role="alertdialog"
        aria-modal="true" aria-label={snap.msg} tabIndex={-1}>
        <p className="ic-msg">{snap.msg}</p>
        <div className="ic-acts">
          <button type="button" className="btn-g ic-cancel" ref={cancelRef}
            onClick={() => done(false)}>取消</button>
          <button type="button" ref={okRef}
            className={"btn-p ic-ok" + (snap.danger ? " ic-danger" : "")}
            onClick={() => done(true)}>确认</button>
        </div>
      </div>
    );
  }
  const root = createRoot(el);
  flushSync(() => root.render(<View />));
  return () => root.unmount();
}
