// JARVIS misc cards island: plugin status, system push row, reminders /
// routines, file area card, vault quick-connect card, computer-console
// task section, ownership badge/picker and employee state badge.
//
// Card/row presentation adapted from Paperclip settings + issue surfaces
// (MIT, Copyright (c) 2025 Paperclip AI; upstream 76e93e69) and Rakazo
// settings sections (Apache-2.0, upstream 1cf4ae33), rendered in JARVIS
// form with the existing set-*/card/chip classes — no upstream navigation
// or theme. State authority stays with the page store + JarvisAdapter
// single channels (startupPlugins, push subscription, reminders/routines,
// files, vault/connect); the island renders structured snapshots and
// emits intents through one bridge. Credentials are memory-only form
// fields read by the host on submit and cleared there; nothing is
// persisted or logged here. No HTML-string channel, no component-local
// style block, no second event/state channel: refresh flows through the
// existing renderSettings / live-updates paths. Dual-engine note: this
// is the Node/Vite-built component layer; a future Node sidecar runtime
// talks to the same adapter/event contract and must not add a second
// renderer or state store for these cards. Space ownership labels are
// display only — the server remains the isolation authority.
import React, { useState } from "react";
import { FormSelect } from "./form-island";
import { renderInto } from "./islands";
import { EmptyState, ErrorRetry, LoadingSkeleton, VerificationLine, type VerificationSnap } from "./state-island";

export interface OwnPickSnapshot {
  cls: string;
  label: string;
  selected: string;
  options: { value: string; label: string }[];
}
export interface OwnBadgeSnapshot {
  scope: string;
  spaceId: string;
  label: string;
}
export interface StateBadgeSnapshot {
  state: string;
  label: string;
  color: string;
  title: string;
}
export interface PluginSnapshot {
  live: boolean;
  open: boolean;
  loading: boolean;
  err: string;
  missing: boolean;
  statusLabel: string;
  status: string;
  total: string;
  activated: string;
  pending: string;
  failed: string;
  failures: { pluginId: string; error: string }[];
  hasData: boolean;
}
export interface PushSnapshot {
  label: string;
  detail: string;
  counts: string;
  busy: boolean;
  msg: string;
  error: string;
  actions: { text: string; act: string; disabled: boolean }[];
}
export interface ReminderRow {
  id: string;
  name: string;
  sub: string;
}
export interface TeachDraftRow {
  id: string;
  name: string;
  status: string;
  steps: string[];
  risks: string[];
}
export interface ReminderSnapshot {
  live: boolean;
  loading: boolean;
  error: string;
  reminders: ReminderRow[];
  routines: ReminderRow[];
  // Thirteenth batch A: Teach draft review (existing /v1/teach
  // contract, previously no UI). Recording capture is the desktop
  // EXEC hook (real-machine input hook not landed), so there is no
  // record button here — drafts arrive for owner confirmation and
  // never take effect unconfirmed.
  teach?: {
    loading: boolean;
    error: string;
    busy: string;
    drafts: TeachDraftRow[];
  };
  // 已响未确认投递（/v1/reminders/pending 真值）：pendingId 为空
  // 表示暂无；计数来自后端 counts，前端不推算。
  pendingId: string;
  pendingTitle: string;
  pendingAck: number;
  upcoming: number;
  pendingError: string;
  ackBusy: boolean;
}
export interface FileEntryRow {
  kind: "entry" | "dir" | "file" | "hit";
  label: string;
  sub: string;
  path: string;
  name: string;
}
export interface FileSnapshot {
  busy: string;
  loaded: boolean;
  headSub: string;
  refreshLabel: string;
  spaceRows: FileEntryRow[];
  path: string;
  entryCount: number;
  parent: string | null;
  viewerShared: boolean;
  entries: FileEntryRow[];
  preview: { path: string; size: number | null; content: string } | null;
  noSpaces: boolean;
  searchQ: string;
  searchResults: FileEntryRow[] | null;
  searchNote?: string;
  msg: string;
  // ifaceC: 回收站入口落文件区卡（定版右区无回收站入口不变）；
  // 恢复/彻底删除经二次确认后才发意图，账号/Space 可见性服务端裁定。
  trash?: {
    open: boolean;
    loading: boolean;
    error: string;
    entries: TrashRow[];
    busyId: string;
  };
}
export interface OwnQuickSnapshot {
  vaultPick: OwnPickSnapshot;
  connPick: OwnPickSnapshot;
}
export interface BcTasksSnapshot {
  live: boolean;
  loading: boolean;
  verification?: VerificationSnap | null;
  tasks: { id: string; title: string; status: string; error: string; open: boolean }[];
  currentTitle: string;
}
export type CardSnapshot =
  | PluginSnapshot | PushSnapshot | ReminderSnapshot | FileSnapshot
  | OwnQuickSnapshot | BcTasksSnapshot | OwnPickSnapshot
  | KnowledgeSnapshot;
export interface TrashRow {
  backupId: string;
  label: string;
  sub: string;
}
export interface KnowledgeRow {
  id: string;
  label: string;
  sub: string;
}
export interface KnowledgeSnapshot {
  live: boolean;
  busy: string;
  msg: string;
  detail: string;
  jobId: string;
  docs: KnowledgeRow[];
  categories: KnowledgeRow[];
  entDocs: KnowledgeRow[];
  memories: KnowledgeRow[];
  grants: KnowledgeRow[];
}
export interface CardBridge {
  onAct(act: string, arg?: string, arg2?: string, arg3?: string): void;
  onToolFile?(file: File | null, action: string, page: string): void;
  onKnowledgeFile?(file: File | null, mode: string): void;
  onPluginToggle(open: boolean): void;
  onFileUpload(file: File | null): void;
  onFileSearchInput(value: string): void;
  onFileSearch(): void;
  onFileSearchAll(): void;
}

export function OwnPick({ snap }: { snap: OwnPickSnapshot }) {
  return (
    <FormSelect className={snap.cls + " set-sel"} aria-label={snap.label}
      style={{ maxWidth: 230, minHeight: 44 }} defaultValue={snap.selected} searchable>
      {snap.options.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </FormSelect>
  );
}

export function OwnBadge({ snap }: { snap: OwnBadgeSnapshot }) {
  return (
    <span className={"chip vault-badge" + (snap.spaceId ? " ok" : "")}
      data-ownership-scope={snap.scope}
      title={snap.spaceId
        ? "仅本空间可见可用，他空间不可见不可用"
        : "所有空间都能用，未限定空间"}>
      {snap.label}
    </span>
  );
}

export function StateBadge({ snap }: { snap: StateBadgeSnapshot }) {
  return (
    <span className={"state-badge state-badge-" + snap.state}
      data-state={snap.state} style={{ color: snap.color }} title={snap.title}>
      {snap.label}
    </span>
  );
}

function PluginCard({ snap, bridge }: { snap: PluginSnapshot; bridge: CardBridge }) {
  let inner: React.ReactNode;
  if (!snap.live)
    inner = <div className="plugin-rows"><p className="sub">还没连接后端，连接后展开这里查看插件启动状态。</p></div>;
  else if (snap.loading && !snap.hasData)
    inner = <div className="plugin-rows"><LoadingSkeleton label="正在读取插件启动状态…" rows={2} /></div>;
  else if (snap.err)
    inner = (
      <div className="plugin-rows">
        <ErrorRetry text={"插件启动状态读取失败：" + snap.err}
          buttonClassName="set-btn"
          onRetry={() => bridge.onAct("pluginRetry")} />
      </div>
    );
  else if (!snap.hasData)
    inner = <div className="plugin-rows"><p className="sub">展开后读取插件启动状态。</p></div>;
  else if (snap.missing)
    inner = <div className="plugin-rows"><p className="sub">后端这次没有提供插件启动状态。</p></div>;
  else
    inner = (
      <div className="plugin-rows">
        状态：{snap.statusLabel}
        <br />插件总数 {snap.total} · 已激活 {snap.activated}
        {" "}· 待激活 {snap.pending} · 激活失败 {snap.failed}
        {(snap.status === "running" || snap.status === "pending") && (
          <p className="sub">核心功能已可用，插件还在逐个激活，状态会自动刷新。</p>
        )}
        {snap.failures.length > 0 && (
          <>
            <br />失败明细：
            {snap.failures.map((f, i) => (
              <span key={i}><br />{f.pluginId}：{f.error}</span>
            ))}
          </>
        )}
      </div>
    );
  return (
    <details className="adv-group" open={snap.open}
      onToggle={(e) => bridge.onPluginToggle((e.target as HTMLDetailsElement).open)}>
      <summary>插件启动状态</summary>
      {inner}
    </details>
  );
}

function PushRow({ snap, bridge }: { snap: PushSnapshot; bridge: CardBridge }) {
  return (
    <>
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div>
          <b>系统推送（这台设备）</b> <span className="set-state-badge">{snap.label}</span>
          <span>{snap.detail}{snap.counts ? " " + snap.counts : ""}</span>
        </div>
        <div className="set-ctl">
          {snap.actions.map((a) => (
            <button key={a.act + a.text} className="set-btn"
              disabled={a.disabled || snap.busy}
              onClick={() => bridge.onAct(a.act)}>
              {snap.busy ? "处理中…" : a.text}
            </button>
          ))}
        </div>
      </div>
      {snap.msg && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{snap.msg}</p>}
      {snap.error && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{snap.error}</p>}
    </>
  );
}

function ReminderList({ rows, kind, snap, bridge }:
  { rows: ReminderRow[]; kind: string; snap: ReminderSnapshot; bridge: CardBridge }) {
  const [editId, setEditId] = useState("");
  const [editText, setEditText] = useState("");
  if (!rows.length) {
    if (snap.live && snap.loading)
      return <LoadingSkeleton label="正在从后端读取…" rows={2} />;
    return (
      <EmptyState text="暂无" />
    );
  }
  return (
    <>
      {rows.map((r) => (
        <div className="set-line" key={kind + r.id} style={{ flexWrap: "wrap" }}>
          <div><b>{r.name}</b><span>{r.sub}</span></div>
          <div className="set-ctl">
            {kind === "reminder" && editId !== r.id && (
              <button className="chip" onClick={() => {
                setEditId(r.id); setEditText("");
              }}>编辑</button>
            )}
            <button className="chip" onClick={() => bridge.onAct("rrDelete", kind, r.id)}>
              删除
            </button>
          </div>
          {kind === "reminder" && editId === r.id && (
            <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
              <input className="set-sel" style={{ maxWidth: 260 }}
                aria-label="改提醒：重说一遍时间和内容"
                placeholder="重说一遍，如「明天下午4点提醒我开会」"
                value={editText}
                onChange={(e) => setEditText(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") {
                  bridge.onAct("rrUpdateReminder", r.id, editText);
                  setEditId(""); } }} />
              <button className="chip" onClick={() => {
                bridge.onAct("rrUpdateReminder", r.id, editText);
                setEditId("");
              }}>保存修改</button>
              <button className="chip" onClick={() => setEditId("")}>取消</button>
            </span>
          )}
        </div>
      ))}
    </>
  );
}

function ReminderCard({ snap, bridge }: { snap: ReminderSnapshot; bridge: CardBridge }) {
  const [vals, setVals] = useState<Record<string, string>>({});
  const inp = (k: string, ph: string) => (
    <input className="set-in" id={"rr" + k[0].toUpperCase() + k.slice(1)}
      aria-label={ph} placeholder={ph} style={{ minHeight: 44 }}
      value={vals[k] ?? ""}
      onChange={(e) => setVals({ ...vals, [k]: e.target.value })} />
  );
  return (
    <>
      <div className="set-line">
        <div><b>提醒与例行</b><span>在当前空间创建就归当前空间；全部空间创建为全局</span></div>
      </div>
      {!snap.live && (
        <p className="sub">还没连接后端：提醒与例行连接后在这里新建和查看，
          不显示假数据。</p>)}
      {snap.error && <p className="sub" role="alert">{snap.error}</p>}
      {snap.live && (
        <div className="set-line" data-state={snap.pendingId ? "pending" : "ok"}>
          <div>
            <b>已响待确认</b>
            <span>
              {snap.pendingError
                ? "读不到待确认提醒：" + snap.pendingError
                : snap.pendingId
                  ? snap.pendingTitle + " · 共 " + snap.pendingAck +
                    " 条待确认 · 未到期 " + snap.upcoming + " 条"
                  : "暂无已响待确认 · 未到期 " + snap.upcoming + " 条"}
            </span>
          </div>
          {snap.pendingId && (
            <div className="set-ctl">
              <button className="set-btn" disabled={snap.ackBusy}
                onClick={() => bridge.onAct("rrAckPending", snap.pendingId)}>
                {snap.ackBusy ? "确认中…" : "知道了"}
              </button>
              <button className="chip" disabled={snap.ackBusy}
                onClick={() => bridge.onAct("rrClosePending", snap.pendingId, "done")}>
                已完成
              </button>
              <button className="chip" disabled={snap.ackBusy}
                onClick={() => bridge.onAct("rrClosePending", snap.pendingId, "snooze")}>
                10 分钟后再提醒
              </button>
              <button className="chip" disabled={snap.ackBusy}
                onClick={() => bridge.onAct("rrClosePending", snap.pendingId, "dismiss")}>
                不用了
              </button>
            </div>
          )}
        </div>
      )}
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div><b>新建提醒</b><span>例如「明天下午3点提醒我开会」</span></div>
        <div className="set-ctl">
          {inp("reminderText", "提醒内容")}
          <button className="set-btn"
            onClick={() => bridge.onAct("rrCreateReminder", vals.reminderText ?? "")}>
            新建提醒
          </button>
        </div>
      </div>
      <ReminderList rows={snap.reminders} kind="reminder" snap={snap} bridge={bridge} />
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div><b>新建例行</b><span>名字、时间、要做的事</span></div>
        <div className="set-ctl set-ctl-grid">
          {inp("routineName", "例行名字")}
          {inp("routineWhen", "每天早上8点")}
          {inp("routineAction", "要做的事")}
          <button className="set-btn" onClick={() => bridge.onAct(
            "rrCreateRoutine", vals.routineName ?? "",
            vals.routineWhen ?? "", vals.routineAction ?? "")}>
            新建例行
          </button>
        </div>
      </div>
      <ReminderList rows={snap.routines} kind="routine" snap={snap} bridge={bridge} />
      <div className="set-line">
        <div><b>示教草案</b><span>桌面示教录制生成的例行草案，未确认永不生效；确认后每天 09:00 运行、首跑必审</span></div>
      </div>
      {!snap.live ? (
        <p className="sub">连接后端后在这里确认示教草案。</p>
      ) : snap.teach?.error ? (
        <ErrorRetry text={snap.teach.error}
          onRetry={() => bridge.onAct("teachRetryLoad")} />
      ) : snap.teach?.loading && !snap.teach.drafts.length ? (
        <LoadingSkeleton label="正在从后端读取示教草案…" rows={2} />
      ) : !snap.teach?.drafts.length ? (
        <EmptyState text="暂无待确认的示教草案。录制需桌面端示教录制产生（真机输入钩子），草案会出现在这里待你确认。" />
      ) : snap.teach.drafts.map((d) => (
        <div className="set-line" key={"teach" + d.id} style={{ flexWrap: "wrap" }}>
          <div>
            <b>{d.name}</b>
            <span>{d.steps.length} 步：{d.steps.join(" → ")}</span>
            {d.risks.length > 0 && <span>{d.risks.join("；")}</span>}
          </div>
          <div className="set-ctl">
            <button className="chip" disabled={!!snap.teach?.busy}
              title="确认成例行：每天 09:00 运行，归属当前空间（全部空间为全局），首跑必审"
              onClick={() => bridge.onAct("teachConfirm", d.id)}>
              {snap.teach?.busy === d.id ? "处理中…" : "确认成例行"}</button>
            <button className="chip" disabled={!!snap.teach?.busy}
              onClick={() => bridge.onAct("teachDiscard", d.id)}>
              丢弃草案</button>
          </div>
        </div>
      ))}
    </>
  );
}

function FileRow({ row, busy, bridge }:
  { row: FileEntryRow; busy: string; bridge: CardBridge }) {
  const [renaming, setRenaming] = useState(false);
  const [newName, setNewName] = useState("");
  return (
    <div className="set-row" style={{ flexWrap: "wrap" }}>
      <div className="tx"><b>{row.label}</b><small>{row.sub}</small></div>
      {row.kind === "hit" ? null : row.kind === "file" ? (
        <>
          <button className="chip" disabled={!!busy}
            onClick={() => bridge.onAct("filePreview", row.path)}>预览</button>
          <button className="chip" disabled={!!busy}
            onClick={() => bridge.onAct("fileDownload", row.path, row.name)}>下载</button>
        </>
      ) : (
        <button className="chip" disabled={!!busy}
          onClick={() => bridge.onAct("fileNav", row.path)}>
          {row.kind === "entry" ? "进入" : "打开"}
        </button>
      )}
      {(row.kind === "file" || row.kind === "dir") && !renaming && (
        <button className="chip" disabled={!!busy}
          onClick={() => { setRenaming(true); setNewName(row.name); }}>
          改名
        </button>
      )}
      {renaming && (
        <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
          <input className="set-sel" style={{ maxWidth: 220 }}
            aria-label="新名字（只要名，不要路径）" value={newName}
            onChange={(e) => setNewName(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") {
              bridge.onAct("fileRename", row.path, newName);
              setRenaming(false); } }} />
          <button className="chip" disabled={!!busy || !newName.trim()}
            onClick={() => {
              bridge.onAct("fileRename", row.path, newName);
              setRenaming(false);
            }}>保存新名</button>
          <button className="chip" onClick={() => setRenaming(false)}>取消</button>
        </span>
      )}
    </div>
  );
}

function FileCard({ snap, bridge }: { snap: FileSnapshot; bridge: CardBridge }) {
  const busy = snap.busy;
  return (
    <div className="card" data-file-area="1">
      <div className="k">文件区 · 空间共享 / 私有</div>
      <div className="set-row">
        <div className="tx"><b>文件区</b><small>{snap.headSub}</small></div>
        <button className="chip" disabled={!!busy}
          onClick={() => bridge.onAct("fileNavParent")}>{snap.refreshLabel}</button>
      </div>
      {snap.spaceRows.map((r, i) => <FileRow key={i} row={r} busy={busy} bridge={bridge} />)}
      {snap.loaded && (
        <>
          <div className="set-row" style={{ flexWrap: "wrap" }}>
            <div className="tx">
              <b>{snap.path || "根目录"}</b><small>共 {snap.entryCount} 项</small>
            </div>
            {snap.parent !== null && (
              <button className="chip" disabled={!!busy}
                onClick={() => bridge.onAct("fileNav", snap.parent ?? "")}>上级</button>
            )}
            {snap.viewerShared
              ? <span className="vault-badge">只读成员，不能上传</span>
              : (
                <label className="chip" style={{ cursor: "pointer" }}>
                  上传到当前目录
                  <input type="file" data-file-upload="1" style={{ display: "none" }}
                    onChange={(e) => {
                      bridge.onFileUpload(e.target.files && e.target.files[0]);
                      e.target.value = "";
                    }} />
                </label>
              )}
          </div>
          {snap.entries.map((r, i) => <FileRow key={i} row={r} busy={busy} bridge={bridge} />)}
          {!snap.entries.length && (
            <EmptyState className="sub p35-note"
              text="这个目录暂无文件（后端真列表为空）。" />
          )}
          {snap.preview && (
            <>
              <div className="set-row">
                <div className="tx">
                  <b>预览：{snap.preview.path}</b>
                  <small>
                    {snap.preview.size != null ? snap.preview.size + " 字节" : ""}
                    {snap.preview.content.length > 8000
                      ? " · 只显示前 8000 字，完整内容请下载" : ""}
                  </small>
                </div>
                <button className="chip" onClick={() => bridge.onAct("filePreviewClose")}>
                  关闭预览
                </button>
              </div>
              <pre className="sub" style={{
                whiteSpace: "pre-wrap", wordBreak: "break-word",
                maxHeight: 320, overflow: "auto",
              }}>{snap.preview.content.slice(0, 8000)}</pre>
            </>
          )}
        </>
      )}
      {snap.noSpaces && <p className="sub p35-note">无空间文件区，旧账号区口径</p>}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx">
          <b>搜索文件</b><small>按文件名搜索；三库搜索一次查工作区文件、知识库、企业知识库，带当前空间提示由后端验成员</small>
        </div>
        <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center" }}>
          <input className="set-sel" style={{ maxWidth: 170 }} aria-label="搜索文件"
            placeholder="文件名关键词" defaultValue={snap.searchQ}
            onInput={(e) => bridge.onFileSearchInput((e.target as HTMLInputElement).value)}
            onKeyDown={(e) => { if (e.key === "Enter") bridge.onFileSearch(); }} />
          <button className="chip" disabled={!!busy} onClick={() => bridge.onFileSearch()}>
            搜索
          </button>
          <button className="chip" disabled={!!busy}
            onClick={() => bridge.onFileSearchAll()}>
            三库搜索
          </button>
        </span>
      </div>
      {snap.searchResults && (
        <>
          {snap.searchResults.map((r, i) => (
            <FileRow key={i} row={r} busy={busy} bridge={bridge} />
          ))}
          {!snap.searchResults.length && (
            <EmptyState className="sub p35-note"
              text="没有搜到匹配文件（后端真搜索为空）。" />
          )}
          {snap.searchNote && (
            <p className="sub p35-note">{snap.searchNote}</p>
          )}
        </>
      )}
      {snap.msg && <p className="sub p35-note" role="status">{snap.msg}</p>}
      <FileToolsSection snap={snap} bridge={bridge} />
    </div>
  );
}

// ifaceC 文件簇补接区：新建文件夹/回收站恢复与彻底删除/执行已批
// 删除/图片与 PDF 识别/生成 PDF·表格·演示。全部只发意图给宿主，
// 宿主经 JarvisAdapter 单通道真调后端；只读共享区禁用写动作，
// 危险动作（彻底删除/执行删除）二次确认，失败由宿主如实回 msg。
function FileToolsSection({ snap, bridge }:
  { snap: FileSnapshot; bridge: CardBridge }) {
  const busy = snap.busy;
  const [dirName, setDirName] = useState("");
  const [approvalId, setApprovalId] = useState("");
  const [toolFile, setToolFile] = useState<File | null>(null);
  const [pdfPage, setPdfPage] = useState("0");
  const [docTitle, setDocTitle] = useState("");
  const [docText, setDocText] = useState("");
  const [confirm, setConfirm] = useState("");
  const trash = snap.trash;
  const toolBtn = (action: string, label: string) => (
    <button className="chip" disabled={!!busy || !toolFile}
      onClick={() => bridge.onToolFile && bridge.onToolFile(toolFile, action, pdfPage)}>
      {label}
    </button>
  );
  return (
    <>
      {snap.loaded && !snap.viewerShared && (
        <div className="set-row" style={{ flexWrap: "wrap" }}>
          <div className="tx">
            <b>新建文件夹</b><small>建在当前目录下；同名已存在时后端如实返回未新建</small>
          </div>
          <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
            <input className="set-sel" style={{ maxWidth: 200 }}
              aria-label="新文件夹名字" placeholder="文件夹名字" value={dirName}
              onChange={(e) => setDirName(e.target.value)} />
            <button className="chip" disabled={!!busy || !dirName.trim()}
              onClick={() => { bridge.onAct("fileMkdir", dirName); setDirName(""); }}>
              新建
            </button>
          </span>
        </div>
      )}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx">
          <b>回收站</b>
          <small>删除经审批执行后文件先移进回收站；恢复回原位置，彻底删除不可恢复</small>
        </div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          <button className="chip" disabled={!!busy}
            onClick={() => bridge.onAct("trashToggle")}>
            {trash && trash.open ? "收起回收站" : "打开回收站"}
          </button>
          {trash && trash.open && (
            <button className="chip" disabled={!!busy || trash.loading}
              onClick={() => bridge.onAct("trashRefresh")}>
              {trash.loading ? "读取中…" : "刷新"}
            </button>
          )}
        </span>
      </div>
      {trash && trash.open && (
        trash.error ? (
          <p className="sub p35-note" role="alert">{trash.error}</p>
        ) : trash.loading && !trash.entries.length ? (
          <LoadingSkeleton label="正在读取回收站…" rows={2} />
        ) : !trash.entries.length ? (
          <EmptyState className="sub p35-note"
            text="回收站是空的（后端真列表为空）。" />
        ) : trash.entries.map((entry) => (
          <div className="set-row" key={entry.backupId} style={{ flexWrap: "wrap" }}>
            <div className="tx"><b>{entry.label}</b><small>{entry.sub}</small></div>
            {confirm === "restore:" + entry.backupId ? (
              <>
                <button className="chip" disabled={!!busy || !!trash.busyId}
                  onClick={() => { setConfirm(""); bridge.onAct("trashRestore", entry.backupId); }}>
                  确认恢复到原位置
                </button>
                <button className="chip" onClick={() => setConfirm("")}>取消</button>
              </>
            ) : confirm === "purge:" + entry.backupId ? (
              <>
                <button className="chip" disabled={!!busy || !!trash.busyId}
                  onClick={() => { setConfirm(""); bridge.onAct("trashPurge", entry.backupId); }}>
                  确认彻底删除（不可恢复）
                </button>
                <button className="chip" onClick={() => setConfirm("")}>取消</button>
              </>
            ) : (
              <>
                <button className="chip" disabled={!!busy || !!trash.busyId}
                  onClick={() => setConfirm("restore:" + entry.backupId)}>恢复</button>
                <button className="chip" disabled={!!busy || !!trash.busyId}
                  onClick={() => setConfirm("purge:" + entry.backupId)}>彻底删除</button>
              </>
            )}
          </div>
        ))
      )}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx">
          <b>执行已批准的删除</b>
          <small>填删除审批编号；未批准或不是删除审批后端会拒绝，不会误删</small>
        </div>
        <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
          <input className="set-sel" style={{ maxWidth: 220 }}
            aria-label="删除审批编号" placeholder="审批编号" value={approvalId}
            onChange={(e) => setApprovalId(e.target.value)} />
          {confirm === "execDel" ? (
            <>
              <button className="chip" disabled={!!busy || !approvalId.trim()}
                onClick={() => { setConfirm(""); bridge.onAct("fileExecDeletion", approvalId); }}>
                确认执行（移进回收站）
              </button>
              <button className="chip" onClick={() => setConfirm("")}>取消</button>
            </>
          ) : (
            <button className="chip" disabled={!!busy || !approvalId.trim()}
              onClick={() => setConfirm("execDel")}>执行删除</button>
          )}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx">
          <b>图片 / PDF 识别</b>
          <small>选一个文件后点动作；OCR 结果请核对，引擎未装时后端如实报安装提示</small>
        </div>
        <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
          <label className="chip" style={{ cursor: "pointer" }}>
            {toolFile ? toolFile.name : "选择文件"}
            <input type="file" style={{ display: "none" }}
              onChange={(e) => setToolFile(e.target.files && e.target.files[0])} />
          </label>
          {toolBtn("ocr", "OCR 识字")}
          {toolBtn("barcode", "扫条码/二维码")}
          {toolBtn("pdfInfo", "PDF 信息")}
          <input className="set-sel" style={{ maxWidth: 80 }} type="number" min="0"
            aria-label="PDF 页码（从 0 开始）" value={pdfPage}
            onChange={(e) => setPdfPage(e.target.value)} />
          {toolBtn("pdfRender", "渲染该页为图片")}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx">
          <b>生成文档</b>
          <small>标题 + 每行一段/一行表格（逗号分列）/一张幻灯片，生成后直接下载</small>
        </div>
        <span style={{ display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }}>
          <input className="set-sel" style={{ maxWidth: 200 }}
            aria-label="文档标题" placeholder="文档标题" value={docTitle}
            onChange={(e) => setDocTitle(e.target.value)} />
          <textarea className="set-sel" style={{ maxWidth: 320, minHeight: 44 }}
            aria-label="文档内容，每行一段" placeholder="每行一段内容"
            value={docText} onChange={(e) => setDocText(e.target.value)} />
          {(["pdf", "xlsx", "pptx"] as const).map((kind) => (
            <button key={kind} className="chip"
              disabled={!!busy || !docTitle.trim()}
              onClick={() => bridge.onAct("docGenerate", kind, docTitle, docText)}>
              生成 {kind === "pdf" ? "PDF" : kind === "xlsx" ? "表格" : "演示"}
            </button>
          ))}
        </span>
      </div>
    </>
  );
}

function OwnQuickCard({ snap, bridge }: { snap: OwnQuickSnapshot; bridge: CardBridge }) {
  const secret = (id: string, ph: string) => (
    <input className="set-in" id={id} type="password" placeholder={ph}
      autoComplete="off" style={{ minHeight: 44 }} />
  );
  const text = (id: string, ph: string) => (
    <input className="set-in" id={id} placeholder={ph} style={{ minHeight: 44 }} />
  );
  return (
    <div className="set-card">
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div>
          <b>后端保险库条目</b>
          <span>新增登录条目密码只发后端、归属空间右侧选择（不选=所有空间都能用）</span>
        </div>
        <div className="set-ctl set-ctl-grid">
          <OwnPick snap={snap.vaultPick} />
          {text("ownVaultLabel", "条目名称")}
          {text("ownVaultUser", "用户名")}
          {secret("ownVaultPw", "密码（只发后端）")}
          <button className="set-btn" onClick={() => bridge.onAct("ownQuickVaultAdd")}>
            新增条目
          </button>
        </div>
      </div>
      <div className="set-line">
        <div>
          <b>连接 Notion</b>
          <span>凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属</span>
        </div>
        <div className="set-ctl set-ctl-grid">
          <OwnPick snap={snap.connPick} />
          {secret("ownNotionToken", "Notion 令牌（只写不回显）")}
          <button className="set-btn" onClick={() => bridge.onAct("ownQuickConnect", "notion")}>
            连Notion
          </button>
        </div>
      </div>
      <div className="set-line">
        <div><b>连接 Slack</b><span>令牌与签名密钥只写不回显</span></div>
        <div className="set-ctl set-ctl-grid">
          {secret("ownSlackToken", "Slack 机器人令牌")}
          {secret("ownSlackSecret", "Slack 签名密钥")}
          <button className="set-btn" onClick={() => bridge.onAct("ownQuickConnect", "slack")}>
            连 Slack
          </button>
        </div>
      </div>
      <div className="set-line">
        <div><b>连接 WordPress</b><span>应用密码只写不回显</span></div>
        <div className="set-ctl set-ctl-grid">
          {text("ownWpSite", "WordPress 站点地址")}
          {text("ownWpUser", "WordPress 用户名")}
          {secret("ownWpPw", "应用密码（只写不回显）")}
          <button className="set-btn"
            onClick={() => bridge.onAct("ownQuickConnect", "wordpress")}>
            连 WordPress
          </button>
        </div>
      </div>
    </div>
  );
}

const BC_TASK_STATUS: Record<string, string> = {
  pending_assignment: "待指派", pending: "待执行", queued: "排队中",
  running: "执行中", in_progress: "执行中", reviewing: "复核中",
  waiting: "等待中", completed: "已完成", failed: "失败",
  cancelled: "已取消",
};

function BcTasks({ snap, bridge }: { snap: BcTasksSnapshot; bridge: CardBridge }) {
  return (
    <section className="bc-sec" data-bc-zone="tasks">
      <div className="bc-sec-head">
        <h4>任务</h4>
        <button type="button" className="chip bc-alltasks"
          onClick={() => bridge.onAct("bcAllTasks")}>全部任务 ›</button>
      </div>
      <VerificationLine snap={snap.verification} />
      {!snap.live ? (
        <div className="bc-note">未连接后端，任务连接后显示。</div>
      ) : snap.loading && !snap.tasks.length ? (
        <LoadingSkeleton label="正在读取任务…" rows={2} className="bc-note" />
      ) : !snap.tasks.length ? (
        <EmptyState className="bc-note"
          text="还没有任务。派出的任务会显示在这里。" />
      ) : snap.tasks.slice(0, 8).map((t) => (
        <div className="bc-item" key={t.id}>
          <button type="button" className="bc-task-open"
            title="查看任务详情"
            onClick={() => bridge.onAct("bcTaskDetail", t.id)}>
            <b>{t.title}</b><span aria-hidden="true">›</span>
          </button>
          <small>状态：{BC_TASK_STATUS[t.status] || "状态未知"}{t.error ? " · " + t.error : ""}</small>
          {t.open && (
            <div className="bc-acts">
              <button onClick={() => bridge.onAct("bcStopTask", t.id)}>停止</button>
            </div>
          )}
        </div>
      ))}
      {snap.currentTitle && (
        <div className="bc-note">当前任务：{snap.currentTitle}</div>
      )}
    </section>
  );
}


// ifaceC 知识簇卡（工作页「知识」二级页）：个人知识库 / 企业知识库 /
// 企业记忆。只渲染宿主快照 + 发意图，宿主经 JarvisAdapter 单通道
// 真调后端并带当前 Space；危险动作（删除分类/记忆、撤销授权、
// 重建索引、执行迁移）二次确认；原型模式明示未连接不摆假数据。
function KnowledgeCard({ snap, bridge }:
  { snap: KnowledgeSnapshot; bridge: CardBridge }) {
  const [vals, setVals] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState("");
  const v = (k: string) => vals[k] ?? "";
  const set = (k: string, value: string) => setVals({ ...vals, [k]: value });
  const busy = !!snap.busy;
  const inp = (k: string, ph: string, wide?: boolean) => (
    <input className="set-sel" style={{ maxWidth: wide ? 320 : 200, minHeight: 44 }}
      aria-label={ph} placeholder={ph} value={v(k)}
      onChange={(e) => set(k, e.target.value)} />
  );
  const area = (k: string, ph: string) => (
    <textarea className="set-sel" style={{ maxWidth: 360, minHeight: 44 }}
      aria-label={ph} placeholder={ph} value={v(k)}
      onChange={(e) => set(k, e.target.value)} />
  );
  const btn = (label: string, act: string, a?: string, b?: string,
    c?: string, need?: string) => (
    <button className="chip" disabled={busy || (!!need && !v(need).trim())}
      onClick={() => bridge.onAct(act, a, b, c)}>
      {label}
    </button>
  );
  const dangerBtn = (label: string, key: string, act: string,
    a?: string, b?: string) => confirm === key ? (
      <>
        <button className="chip" disabled={busy}
          onClick={() => { setConfirm(""); bridge.onAct(act, a, b); }}>
          确认{label}
        </button>
        <button className="chip" onClick={() => setConfirm("")}>取消</button>
      </>
    ) : (
      <button className="chip" disabled={busy}
        onClick={() => setConfirm(key)}>{label}</button>
    );
  const fileBtn = (label: string, mode: string) => (
    <label className="chip" style={{ cursor: "pointer" }}>
      {label}
      <input type="file" style={{ display: "none" }}
        onChange={(e) => {
          bridge.onKnowledgeFile && bridge.onKnowledgeFile(
            e.target.files && e.target.files[0], mode);
          e.target.value = "";
        }} />
    </label>
  );
  const rowLine = (r: KnowledgeRow, acts: React.ReactNode) => (
    <div className="set-row" key={r.id + r.label} style={{ flexWrap: "wrap" }}>
      <div className="tx"><b>{r.label}</b><small>{r.sub}</small></div>
      {acts}
    </div>
  );
  if (!snap.live)
    return (
      <div className="card" data-knowledge-area="1">
        <div className="k">知识库</div>
        <p className="sub">原型模式未连接后端，连接后在这里管理个人与企业知识库，不显示假数据。</p>
      </div>
    );
  return (
    <div className="card" data-knowledge-area="1">
      <div className="k">知识库 · 当前空间口径（后端验成员）</div>
      {snap.msg && <p className="sub" role="status">{snap.msg}</p>}
      {snap.busy && <p className="sub">正在{snap.busy}…</p>}

      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>个人知识库 · 入库</b>
          <small>文件同步入库或排队异步入库；文本也可排队入库，任务可查可取消</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {fileBtn("上传文件入库", "upload")}
          {fileBtn("排队上传入库", "uploadJob")}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        {area("ingestText", "要入库的文本")}
        {btn("排队文本入库", "knIngestJob", v("ingestText"), undefined, undefined, "ingestText")}
      </div>
      {snap.jobId && (
        <div className="set-row" style={{ flexWrap: "wrap" }}>
          <div className="tx"><b>入库任务</b><small>{snap.jobId}</small></div>
          {btn("查进度", "knJobStatus", snap.jobId)}
          {btn("取消任务", "knJobCancel", snap.jobId)}
        </div>
      )}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        {inp("query", "检索问题（仅检索，不生成回答）", true)}
        {btn("检索", "knQuery", v("query"), undefined, undefined, "query")}
        {btn("导出知识库 JSON", "knExport")}
        {fileBtn("导入导出 JSON", "import")}
      </div>
      {snap.docs.length ? snap.docs.map((r) => rowLine(r, (
        <>{btn("看分块", "knChunks", r.id)}</>
      ))) : <EmptyState className="sub p35-note" text="个人知识库暂无文档（后端真列表为空）。" />}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>维护</b>
          <small>无归属历史文档只读查看；重建索引按当前向量模型重算；迁移旧文档编号先预览再执行</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {btn("看无归属文档", "knUnassigned")}
          {dangerBtn("重建索引", "reindex", "knReindex")}
          {btn("预览编号迁移", "knMigrateDry")}
          {dangerBtn("执行编号迁移", "migrate", "knMigrate")}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>导出授权</b>
          <small>把自己知识库的导出权授给本账号树内的人，可随时撤销</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {inp("grantee", "被授权人账号")}
          {btn("授予导出权", "knGrantCreate", v("grantee"), undefined, undefined, "grantee")}
          {btn("刷新授权列表", "knGrantList")}
        </span>
      </div>
      {snap.grants.map((r) => rowLine(r, (
        <>{dangerBtn("撤销授权", "grant:" + r.id, "knGrantRevoke", r.id)}</>
      )))}

      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>企业知识库 · 分类</b>
          <small>分类按当前账号可见范围由后端裁定</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {inp("catName", "新分类名字")}
          {btn("新建分类", "entCatCreate", v("catName"), undefined, undefined, "catName")}
        </span>
      </div>
      {snap.categories.length ? snap.categories.map((r) => rowLine(r, (
        <>
          {btn("改名", "entCatRename", r.id, v("catName"))}
          {dangerBtn("删除分类", "cat:" + r.id, "entCatDelete", r.id)}
        </>
      ))) : <EmptyState className="sub p35-note" text="暂无企业分类（后端真列表为空）。" />}
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>企业文档入库</b>
          <small>上传文件或粘贴文本，归当前空间</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {inp("entTitle", "文档标题")}
          {fileBtn("上传企业文档", "entUpload")}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        {area("entText", "企业文档正文")}
        {btn("文本入库", "entTextIngest", v("entTitle"), v("entText"), undefined, "entText")}
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        {inp("entQuery", "企业知识检索", true)}
        {btn("检索企业知识", "entSearch", v("entQuery"), undefined, undefined, "entQuery")}
        {inp("verFrom", "起始版本")}
        {inp("verTo", "目标版本")}
      </div>
      {snap.entDocs.length ? snap.entDocs.map((r) => rowLine(r, (
        <>
          {btn("看版本", "entVersion", r.id, v("verTo") || "1")}
          {btn("版本对比", "entDiff", r.id, v("verFrom") || "1", v("verTo") || "2")}
          {btn("下载原文件", "entDownload", r.id)}
        </>
      ))) : <EmptyState className="sub p35-note" text="暂无企业文档（后端真列表为空）。" />}

      <div className="set-row" style={{ flexWrap: "wrap" }}>
        <div className="tx"><b>企业记忆</b>
          <small>归当前空间；可看视图汇总、详情、修改与删除</small></div>
        <span style={{ display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }}>
          {btn("看记忆视图", "entMemViews")}
          {inp("memTitle", "记忆标题")}
        </span>
      </div>
      <div className="set-row" style={{ flexWrap: "wrap" }}>
        {area("memText", "要记住的内容")}
        {btn("新增记忆", "entMemCreate", v("memTitle"), v("memText"), undefined, "memText")}
      </div>
      {snap.memories.length ? snap.memories.map((r) => rowLine(r, (
        <>
          {btn("详情", "entMemGet", r.id)}
          {btn("按上方内容修改", "entMemUpdate", r.id, v("memText"))}
          {dangerBtn("删除记忆", "mem:" + r.id, "entMemDelete", r.id)}
        </>
      ))) : <EmptyState className="sub p35-note" text="暂无企业记忆（后端真列表为空）。" />}
      {snap.detail && (
        <pre className="sub" style={{
          whiteSpace: "pre-wrap", wordBreak: "break-word",
          maxHeight: 360, overflow: "auto",
        }}>{snap.detail}</pre>
      )}
    </div>
  );
}

export function renderCardIsland(
  id: string, kind: string, snap: CardSnapshot, bridge: CardBridge,
) {
  switch (kind) {
    case "plugin":
      return renderInto(id, <PluginCard snap={snap as PluginSnapshot} bridge={bridge} />);
    case "push":
      return renderInto(id, <PushRow snap={snap as PushSnapshot} bridge={bridge} />);
    case "reminder":
      return renderInto(id, <ReminderCard snap={snap as ReminderSnapshot} bridge={bridge} />);
    case "file":
      return renderInto(id, <FileCard snap={snap as FileSnapshot} bridge={bridge} />);
    case "ownQuick":
      return renderInto(id, <OwnQuickCard snap={snap as OwnQuickSnapshot} bridge={bridge} />);
    case "bcTasks":
      return renderInto(id, <BcTasks snap={snap as BcTasksSnapshot} bridge={bridge} />);
    case "knowledge":
      return renderInto(id, <KnowledgeCard snap={snap as KnowledgeSnapshot} bridge={bridge} />);
    case "ownPick":
      return renderInto(id, <OwnPick snap={snap as OwnPickSnapshot} />);
    default:
      return false;
  }
}
