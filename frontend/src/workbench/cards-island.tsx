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
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";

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
}
export interface OwnQuickSnapshot {
  vaultPick: OwnPickSnapshot;
  connPick: OwnPickSnapshot;
}
export interface BcTasksSnapshot {
  live: boolean;
  loading: boolean;
  tasks: { id: string; title: string; status: string; error: string; open: boolean }[];
  currentTitle: string;
}
export type CardSnapshot =
  | PluginSnapshot | PushSnapshot | ReminderSnapshot | FileSnapshot
  | OwnQuickSnapshot | BcTasksSnapshot | OwnPickSnapshot;
export interface CardBridge {
  onAct(act: string, arg?: string, arg2?: string, arg3?: string): void;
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
    inner = <div className="plugin-rows"><p className="sub">原型模式未连接后端，连接后展开这里查看插件启动状态真值。</p></div>;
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
          <b>系统推送（这台设备）</b> <span className="chip">{snap.label}</span>
          <span>{snap.detail}{snap.counts ? " " + snap.counts : ""}</span>
        </div>
        <div className="set-ctl">
          {snap.actions.map((a) => (
            <button key={a.act + a.text} className="chip"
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
      <EmptyState text={snap.live ? "暂无"
        : "原型模式未连接后端，连接后在这里新建，不显示假数据。"} />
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
        <div><b>提醒与例程</b><span>在当前空间创建就归当前空间；全部空间创建为全局</span></div>
      </div>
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
        <div><b>新建例程</b><span>名字、时间、要做的事</span></div>
        <div className="set-ctl">
          {inp("routineName", "例程名字")}
          {inp("routineWhen", "每天早上8点")}
          {inp("routineAction", "要做的事")}
          <button className="set-btn" onClick={() => bridge.onAct(
            "rrCreateRoutine", vals.routineName ?? "",
            vals.routineWhen ?? "", vals.routineAction ?? "")}>
            新建例程
          </button>
        </div>
      </div>
      <ReminderList rows={snap.routines} kind="routine" snap={snap} bridge={bridge} />
      <div className="set-line">
        <div><b>示教草案</b><span>桌面示教录制生成的例程草案，未确认永不生效；确认后每天 09:00 运行、首跑必审</span></div>
      </div>
      {!snap.live ? (
        <p className="sub">原型模式未连接后端，连接后在这里确认示教草案，不显示假数据。</p>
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
              title="确认成例程：每天 09:00 运行，归属当前空间（全部空间为全局），首跑必审"
              onClick={() => bridge.onAct("teachConfirm", d.id)}>
              {snap.teach?.busy === d.id ? "处理中…" : "确认成例程"}</button>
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
  return (
    <div className="set-row" style={row.kind === "file" ? { flexWrap: "wrap" } : undefined}>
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
    </div>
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
        <div className="set-ctl">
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
        <div className="set-ctl">
          <OwnPick snap={snap.connPick} />
          {secret("ownNotionToken", "Notion 令牌（只写不回显）")}
          <button className="set-btn" onClick={() => bridge.onAct("ownQuickConnect", "notion")}>
            连Notion
          </button>
        </div>
      </div>
      <div className="set-line">
        <div><b>连接 Slack</b><span>令牌与签名密钥只写不回显</span></div>
        <div className="set-ctl">
          {secret("ownSlackToken", "Slack 机器人令牌")}
          {secret("ownSlackSecret", "Slack 签名密钥")}
          <button className="set-btn" onClick={() => bridge.onAct("ownQuickConnect", "slack")}>
            连 Slack
          </button>
        </div>
      </div>
      <div className="set-line">
        <div><b>连接 WordPress</b><span>应用密码只写不回显</span></div>
        <div className="set-ctl">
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

function BcTasks({ snap, bridge }: { snap: BcTasksSnapshot; bridge: CardBridge }) {
  if (!snap.live || (!snap.loading && !snap.tasks.length))
    return (
      <details className="bc-sec bc-fold" data-bc-zone="tasks">
        <summary>任务</summary>
      </details>
    );
  return (
    <section className="bc-sec" data-bc-zone="tasks">
      <h4>任务</h4>
      {snap.loading && !snap.tasks.length
        ? <LoadingSkeleton label="正在读取任务…" rows={2} className="bc-note" />
        : snap.tasks.slice(0, 8).map((t) => (
          <div className="bc-item" key={t.id}>
            <b>{t.title}</b>
            <small>状态：{t.status || "未知"}{t.error ? " · " + t.error : ""}</small>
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
    case "ownPick":
      return renderInto(id, <OwnPick snap={snap as OwnPickSnapshot} />);
    default:
      return false;
  }
}
