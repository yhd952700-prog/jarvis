// JARVIS connect-apps island: app catalog center + account management.
//
// State-machine presentation adapted from Paperclip features/connections
// (MIT, upstream 76e93e69: connection status machine — not_connected /
// pending_authorization / saved_unverified / connected only when
// verified, degraded/expired/invalid/revoked/disabled — with honest
// unverified labelling), in JARVIS Grok-form catalog (category preview
// 6 + 查看全部, two-column rows, connected count, search, categories).
// State authority stays with the page store + JarvisAdapter single
// channel /v1/connect-apps (+ loadConnections ownership read); this
// island renders a structured snapshot and emits intents. Connected is
// shown only for verified accounts; Google Drive has no connect entry
// per Hughes ruling; OAuth without a backend authorize URL is reported
// as not started, never faked connected. API Key lives only in modal
// form state, is sent once to the backend bridge and cleared, never
// persisted or echoed. No HTML-string channel, no component-local style.
//
// Activepieces (global3 shard B): true status from
// GET /v1/connect-apps/activepieces/status — connected only
// when the account is connected AND the version-lock probe
// passes right now; otherwise the backend status label is
// shown as-is (未连接/异常降级…). Connect goes through
// POST /v1/connect-apps/activepieces/connect (connect_apps
// single channel, no fake credential). Local-runtime accounts
// never offer Key/OAuth entry — that old presentation is gone.
import React, { useRef, useState } from "react";
import { useFocusTrap } from "./a11y";
import { FormSelect } from "./form-island";
import { createRoot } from "react-dom/client";
import { renderInto } from "./islands";
import { IconSvg, type IconNode } from "./icons";
import { EmptyState, ErrorRetry } from "./state-island";
import { FivePageShell } from "./five-pages-shell";
import { COPY } from "./copy";

export interface AppRow {
  id: string; serviceId: string; name: string; description: string;
  icon: IconNode[]; connected: boolean; isDrive: boolean;
  ownershipLabel: string; ownershipScope: string;
  ownSpaceId: string | null; // null = no ownership control
  spaces: { spaceId: string; name: string }[];
}
export interface AppSection {
  title: string; key: string; open: boolean; total: number; rows: AppRow[];
}
export interface AppAccount {
  id: string; title: string; status: string; statusLabel: string;
  spaceLabel: string; credentialLine: string; isDrive: boolean;
  canConnect: boolean; canOAuth: boolean; connectLabel: string;
  metaLine: string;
  canHealth: boolean; canDisable: boolean;
  canEnable: boolean; canRevoke: boolean; canConnectRuntime: boolean;
}
export interface ActivepiecesSnap {
  status: string; statusLabel: string; detail: string;
  canConnect: boolean;
}
export interface AppException {
  id: string; title: string; detail: string;
}
export interface AppsSnapshot {
  live: boolean; q: string; filter: string; cat: string; err: string;
  connectedCount: number; totalApps: number;
  categories: { name: string; count: number }[];
  sections: AppSection[]; showAllApps: boolean;
  accounts: AppAccount[]; exceptions: AppException[];
  activepieces: ActivepiecesSnap | null;
}
export type AppsModal =
  | { kind: "add"; services: { id: string; name: string }[];
      spaces: { spaceId: string; name: string }[] }
  | { kind: "key"; id: string; title: string; serviceId: string }
  | { kind: "detail"; id: string; title: string; statusLabel: string;
      spaceGrants: string[]; toolGrants: string[];
      employees: { id: string; name: string }[];
      spaces: { spaceId: string; name: string }[] }
  | { kind: "app-detail"; title: string; lines: string[];
      canAdd: boolean }
  | { kind: "revoke"; id: string; title: string };
export interface AppsBridge {
  onGoSkills?: () => void; onGoTools?: () => void;
  // 第 4 页签「外部工具接口」：宿主须接线到技能岛 mcp 页签
  // （show skills 后 JarvisSkills.openTab("mcp")）；未接线时与
  // onGoSkills/onGoTools 同为可选回调，不假装已打开。
  onGoMcp?: () => void;
  onSearch(q: string): void;
  onFilter(filter: string): void;
  onCat(cat: string): void;
  onExpand(key: string): void;
  onAppDetail(serviceId: string): void;
  onOwnership(serviceId: string, spaceId: string): void;
  onAccountDetail(id: string): void;
  onConnectRuntime(): void;
  onKey(id: string): void;
  onOAuth(id: string): void;
  onHealth(id: string): void;
  onDisable(id: string, disabled: boolean): void;
  onRevoke(id: string): void;
  onAdd(): void;
  onRetry(): void;
  onException(id: string, resolve: boolean): void;
  onModalClose(): void;
  onAddSave(form: { serviceId: string; customId: string; label: string;
    spaceId: string }): Promise<string>;
  onKeySave(id: string, fields: Record<string, string>): Promise<string>;
  onRevokeConfirm(id: string): Promise<string>;
  onGrantSpace(id: string, spaceId: string, maxAccess: string): Promise<string>;
  onGrantTool(id: string, agentId: string, toolId: string, access: string,
    policy: string): Promise<string>;
  onAuthorize(id: string, agentId: string, operation: string): Promise<string>;
}

function Row({ row, bridge }: { row: AppRow; bridge: AppsBridge }) {
  const [spaceId, setSpaceId] = useState(row.ownSpaceId || "");
  return (
    <div className="app-card jc-apps-row" data-app-id={row.id}>
      <span className="jc-apps-ico" aria-hidden="true">
        {row.icon.length ? <IconSvg nodes={row.icon} /> : row.name.charAt(0)}
      </span>
      <span className="jc-apps-meta">
        <span className="jc-apps-nameline"><b>{row.name}</b>
          {row.connected ? (
            <span className="jc-apps-st">已连接</span>
          ) : row.isDrive ? (
            <span className="jc-apps-st">已跳过（可恢复）</span>
          ) : null}</span>
        <p className="jc-apps-desc">{row.description}</p>
      </span>
      {row.ownershipLabel ? (
        <span className="chip vault-badge"
          data-ownership-scope={row.ownershipScope}
          title={row.ownSpaceId
            ? COPY.spaceOnlyTitle
            : COPY.allSpacesTitle}>
          {row.ownershipLabel}</span>
      ) : null}
      {row.connected ? null : (
        <button className="jc-apps-conn" aria-label={"连接 " + row.name}
          onClick={() => bridge.onAppDetail(row.serviceId)}>连接</button>
      )}
      {row.ownSpaceId != null ? (
        <div className="jc-card-acts">
          <span>归属空间</span>
          <FormSelect className="set-sel jc-own-sel" aria-label="连接归属空间"
            value={spaceId} onValueChange={(v) => setSpaceId(v)} searchable>
            <option value="">{COPY.allSpacesOption}</option>
            {row.spaces.map((s) => (
              <option key={s.spaceId} value={s.spaceId}>
                空间「{s.name}」</option>
            ))}
          </FormSelect>
          <button className="chip"
            onClick={() => bridge.onOwnership(row.serviceId, spaceId)}>
            改归属</button>
        </div>
      ) : null}
    </div>
  );
}

function AppsPage({ snap, bridge }:
  { snap: AppsSnapshot; bridge: AppsBridge }) {
  const [q, setQ] = useState(snap.q);
  const [openSec, setOpenSec] = useState<Record<string, boolean>>({});
  const secOpen = (sec: AppSection) =>
    q || snap.cat !== "全部" || snap.filter !== "all"
      ? true
      : (openSec[sec.key] ?? sec.key === "__rec");
  return (<>
    {snap.err ? <p role="alert">{snap.err}</p> : null}
    {!snap.live ? (
      <p className="sub">还没连接后端，不显示假连接。</p>
    ) : null}
    <div className="jc-card-acts jc-mb jc-apps-tools">
      <input className="jc-apps-q" type="search" placeholder="在应用中搜索"
        aria-label="搜索应用" value={q}
        onChange={(e) => { setQ(e.target.value);
          bridge.onSearch(e.target.value); }} />
      {[["all", "发现"], ["connected", "已连接"],
        ["attention", "需要处理"]].map((t) => (
        <button key={t[0]}
          className={"chip" + (snap.filter === t[0] ? " on" : "")}
          aria-pressed={snap.filter === t[0]}
          onClick={() => bridge.onFilter(t[0])}>{t[1]}</button>
      ))}
    </div>
    <div className="jc-apps-pills" aria-label="按分类筛选">
      <span className="jc-filter-lab">分类</span>
      <button className={"chip" + (snap.cat === "全部" ? " on" : "")}
        aria-pressed={snap.cat === "全部"}
        onClick={() => bridge.onCat("全部")}>全部 {snap.totalApps}</button>
      {snap.categories.map((c) => (
        <button key={c.name}
          className={"chip" + (snap.cat === c.name ? " on" : "")}
          aria-pressed={snap.cat === c.name}
          onClick={() => bridge.onCat(c.name)}>{c.name} {c.count}</button>
      ))}
    </div>
    {!snap.sections.some((sec) => sec.rows.length) ? (
      <EmptyState variant="page"
        title={q ? "没找到这个应用"
          : snap.filter === "connected" ? "还没有已连接的应用"
          : snap.filter === "attention" ? "没有需要处理的应用"
          : "这个分类暂无应用"}
        text={q ? "换个关键词或分类看看；已连接的应用在「已连接」里。"
          : snap.filter === "connected"
            ? "在「发现」里点连接，真验通过后会出现在这里。"
            : snap.filter === "attention"
              ? "连接异常或待处理的应用会出现在这里。"
              : "换个分类看看，或点下方添加自定义连接器。"} />
    ) : null}
    {snap.sections.map((sec) => (
      <React.Fragment key={sec.key}>
        <div className="jc-sec-row jc-sec-fold">
          <h3 className="jc-sec-h">{sec.title}</h3>
          {!secOpen(sec) && sec.rows.length ? (
            <span className="jc-sec-preview">{sec.rows.slice(0, 4).map((r) => r.name).join(" · ")}</span>) : null}
          <button className="jc-apps-all" aria-expanded={secOpen(sec)}
            onClick={() => setOpenSec((m) => ({
              ...m, [sec.key]: !secOpen(sec) }))}>
            {secOpen(sec) ? "收起" : "展开"}</button>
        </div>
        <div className="jc-apps-grid" hidden={!secOpen(sec)}>
          {sec.rows.map((r) => (
            <Row key={sec.key + ":" + r.id} row={r} bridge={bridge} />))}
        </div>
      </React.Fragment>
    ))}
    {snap.showAllApps ? (
      <div className="jc-mb">
        <button className="chip" onClick={() => bridge.onCat("全部")}>
          查看全部应用</button>
      </div>
    ) : null}
    {snap.live && snap.activepieces ? (<>
      <h3 className="jc-sec-h">本地自动化</h3>
      <div className="cards">
        <div className="card" data-activepieces-status={snap.activepieces.status}>
          <div className="jc-card-head">
            <b className="jc-grow">Activepieces</b>
            <span className="chip">{snap.activepieces.statusLabel}</span>
          </div>
          <p>{snap.activepieces.detail}</p>
          {snap.activepieces.canConnect ? (
            <div className="jc-card-acts">
              <button className="chip"
                onClick={() => bridge.onConnectRuntime()}>
                连接本地运行时</button>
            </div>
          ) : null}
        </div>
      </div>
    </>) : null}
    {snap.accounts.length ? (<>
      <h3 className="jc-sec-h">我的账号</h3>
      <div className="cards">
        {snap.accounts.map((a) => (
          <div className="card" key={a.id} data-apps-acct={a.id}>
            <div className="jc-card-head">
              <b className="jc-grow">{a.title}</b>
              <span className="chip" data-apps-status={a.status}>
                {a.statusLabel}</span>
              <span className="chip">{a.spaceLabel}</span>
            </div>
            <p>{a.credentialLine}</p>
            {a.metaLine ? <p className="sub">{a.metaLine}</p> : null}
            {a.isDrive ? (
              <p>Google Drive 已跳过（可恢复）：要连时先备好 OAuth 应用编号与密钥，再用测试账号授权开通。</p>
            ) : null}
            <div className="jc-card-acts">
              <button className="chip"
                onClick={() => bridge.onAccountDetail(a.id)}>
                详情与授权</button>
              {a.canConnectRuntime ? (
                <button className="chip"
                  onClick={() => bridge.onConnectRuntime()}>
                  连接本地运行时</button>
              ) : a.canConnect ? (<>
                <button className="chip"
                  onClick={() => bridge.onKey(a.id)}>{a.connectLabel}</button>
                {a.canOAuth ? (
                <button className="chip"
                  onClick={() => bridge.onOAuth(a.id)}>OAuth 授权</button>
                ) : null}
              </>) : null}
              {a.canHealth ? (
                <button className="chip"
                  onClick={() => bridge.onHealth(a.id)}>健康检查</button>
              ) : null}
              {a.canEnable ? (
                <button className="chip"
                  onClick={() => bridge.onDisable(a.id, false)}>恢复</button>
              ) : a.canDisable ? (
                <button className="chip"
                  onClick={() => bridge.onDisable(a.id, true)}>停用</button>
              ) : null}
              {a.canRevoke ? (
                <button className="chip chip-danger"
                  onClick={() => bridge.onRevoke(a.id)}>撤销</button>
              ) : null}
            </div>
          </div>
        ))}
      </div>
    </>) : null}
    {snap.exceptions.length ? (<>
      <h3 className="jc-sec-h">异常中心</h3>
      <div className="cards">
        {snap.exceptions.map((e) => (
          <div className="card" key={e.id}>
            <b>{e.title}</b>
            <p>{e.detail}</p>
            <div className="jc-card-acts">
              <button className="chip"
                onClick={() => bridge.onException(e.id, false)}>确认</button>
              <button className="chip"
                onClick={() => bridge.onException(e.id, true)}>关闭异常</button>
            </div>
          </div>
        ))}
      </div>
    </>) : null}
    <div className="jc-add-row">
      <button className="btn-p" onClick={() => bridge.onAdd()}>
        ＋ 添加自定义连接器</button>
    </div>
  </>);
}

export function mountAppsIsland(id: string, snap: AppsSnapshot,
  bridge: AppsBridge): boolean {
  return renderInto(id, <FivePageShell page="apps" title="连接应用" note="连接你的应用账号，已连接只认验证通过的。"><AppsPage snap={snap} bridge={bridge} /></FivePageShell>);
}
export function mountAppsError(id: string, bridge: AppsBridge): boolean {
  return renderInto(id, (
    <ErrorRetry variant="page" title="连接应用没打开" text="请点下面重试。"
      onRetry={() => bridge.onRetry()} />
  ));
}

function Shell({ title, err, children, acts }:
  { title: string; err: string; children: React.ReactNode;
    acts: React.ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useFocusTrap(ref, { initialFocus: "input, textarea, select" });
  return (
    <div ref={ref} role="dialog" aria-modal="true" aria-label={title}
      tabIndex={-1}>
      <h3>{title}</h3>
      {children}
      {err && <p className="jc-modal-err" role="alert">{err}</p>}
      <div className="modal-foot">{acts}</div>
    </div>
  );
}
function AppsModalView({ modal, live, bridge }:
  { modal: AppsModal; live: boolean; bridge: AppsBridge }) {
  const [err, setErr] = useState("");
  const [serviceId, setServiceId] = useState(
    modal.kind === "add" && modal.services[0] ? modal.services[0].id : "");
  const [customId, setCustomId] = useState("");
  const [label, setLabel] = useState("");
  const [spaceId, setSpaceId] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [f1, setF1] = useState("");
  const [f2, setF2] = useState("");
  const [gSpace, setGSpace] = useState(
    modal.kind === "detail" && modal.spaces[0] ? modal.spaces[0].spaceId : "");
  const [gMax, setGMax] = useState("read");
  const [gEmp, setGEmp] = useState(
    modal.kind === "detail" && modal.employees[0]
      ? modal.employees[0].id : "");
  const [gTool, setGTool] = useState("*");
  const [gAccess, setGAccess] = useState("read");
  const [gPolicy, setGPolicy] = useState("allow");
  const [aEmp, setAEmp] = useState(
    modal.kind === "detail" && modal.employees[0]
      ? modal.employees[0].id : "");
  const [aOp, setAOp] = useState("read");
  const [authResult, setAuthResult] = useState("");
  const [busy, setBusy] = useState(false); // b59 double-submit guard
  const busyRef = useRef(false);
  const run = async (fn: () => Promise<string>) => {
    if (busyRef.current) return;
    busyRef.current = true; setBusy(true);
    try { setErr(await fn()); }
    finally { busyRef.current = false; setBusy(false); }
  };
  const cancel = (
    <button className="btn-g" onClick={() => bridge.onModalClose()}>取消</button>
  );
  const close = (
    <button className="btn-g" onClick={() => bridge.onModalClose()}>关闭</button>
  );
  if (modal.kind === "add") {
    return (
      <Shell title="添加连接账号" err={err} acts={<>
        {cancel}
        <button className="btn-p" disabled={busy} onClick={() => void run(
          () => bridge.onAddSave({ serviceId, customId, label, spaceId }))}>
          添加</button>
      </>}>
        <p className="sub jc-modal-sub">{live ? "账号先建为未连接，连接真验通过才显示已连接。"
          : "未连接后端：账号只留本机，不保存凭据。"}
          {" "}Google Drive 已跳过（可恢复）：要连时先备好 OAuth 应用编号与密钥，再用测试账号授权开通。</p>
        <label>服务</label>
        <FormSelect value={serviceId}
          onValueChange={(v) => setServiceId(v)} searchable aria-label="选择服务">
          {modal.services.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>))}
          <option value="__custom">自定义服务…</option>
        </FormSelect>
        {serviceId === "__custom" ? (<>
          <label>自定义服务 ID</label>
          <input aria-label="自定义服务 ID" type="text" placeholder="例如 my-service" value={customId}
            onChange={(e) => setCustomId(e.target.value)} />
        </>) : null}
        <label>账号备注名</label>
        <input aria-label="账号备注名" type="text" placeholder="例如 主账号" value={label}
          onChange={(e) => setLabel(e.target.value)} />
        <label>绑定空间（可选）</label>
        <FormSelect value={spaceId} onValueChange={(v) => setSpaceId(v)} searchable aria-label="绑定空间">
          <option value="">不绑空间（所有空间可见）</option>
          {modal.spaces.map((s) => (
            <option key={s.spaceId} value={s.spaceId}>{s.name}</option>))}
        </FormSelect>
      </Shell>
    );
  }
  if (modal.kind === "key") {
    const svc = modal.serviceId;
    const multi = svc === "wordpress" || svc === "slack"
      || svc === "whatsapp";
    const labels: Record<string, [string, string, string]> = {
      wordpress: ["站点地址", "用户名", "应用密码"],
      slack: ["Bot Token（xoxb- 开头）", "Signing Secret", ""],
      whatsapp: ["Twilio Account SID", "Auth Token", ""],
    };
    const lb = labels[svc] || ["API Key", "", ""];
    const fields = (): Record<string, string> =>
      svc === "wordpress"
        ? { site_url: f1, username: f2, app_password: apiKey }
        : svc === "slack"
          ? { bot_token: f1, signing_secret: f2 }
          : svc === "whatsapp"
            ? { account_sid: f1, auth_token: f2 }
            : { api_key: apiKey };
    return (
      <Shell title={"连接 · " + modal.title} err={err} acts={<>
        {cancel}
        <button className="btn-p" disabled={busy} onClick={() => {
          const body = fields();
          setApiKey(""); setF1(""); setF2("");
          void run(() => bridge.onKeySave(modal.id, body));
        }}>连接</button>
      </>}>
        <p className="sub jc-modal-sub">{multi
          ? "这个服务要成对填写下面几项，只填一个 Key 连不上。凭据只进后端加密存储，输入后立即清空，员工看不到。真验通过才显示已连接，无法确认显示已保存待验证。"
          : "Key 只进后端加密存储，输入后立即清空，员工看不到。真验通过才显示已连接，无法确认显示已保存待验证。"}</p>
        {multi ? (<>
          <label>{lb[0]}</label>
          <input aria-label={lb[0]} type="text" autoComplete="off"
            value={f1} onChange={(e) => setF1(e.target.value)} />
          <label>{lb[1]}</label>
          <input aria-label={lb[1]}
            type={svc === "wordpress" ? "text" : "password"}
            autoComplete="off" value={f2}
            onChange={(e) => setF2(e.target.value)} />
          {lb[2] ? (<>
            <label>{lb[2]}</label>
            <input aria-label={lb[2]} type="password" autoComplete="off"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)} />
          </>) : null}
        </>) : (<>
          <label>API Key</label>
          <input aria-label="API Key" type="password" autoComplete="off" placeholder="粘贴 Key" value={apiKey}
            onChange={(e) => setApiKey(e.target.value)} />
        </>)}
      </Shell>
    );
  }
  if (modal.kind === "revoke") {
    return (
      <Shell title="撤销连接" err={err} acts={<>
        {cancel}
        <button className="btn-p ic-danger" disabled={busy}
          onClick={() => void run(() => bridge.onRevokeConfirm(modal.id))}>
          确认撤销</button>
      </>}>
        <p className="sub jc-modal-sub">确定撤销「{modal.title}」？凭据删除，旧 Key 不能重连，员工立即不能用。</p>
      </Shell>
    );
  }
  if (modal.kind === "app-detail") {
    return (
      <Shell title={modal.title} err={err} acts={<>
        {close}
        {modal.canAdd ? (
          <button className="btn-p" onClick={() => bridge.onAdd()}>
            添加账号</button>
        ) : null}
      </>}>
        <div className="jc-detail-card">
          {modal.lines.map((l, i) => <p key={i}>{l}</p>)}
        </div>
      </Shell>
    );
  }
  return (
    <Shell title={modal.title + " · 详情与授权"} err={err} acts={close}>
      <div className="jc-detail-rows">
        <div className="jc-detail-row"><span>状态</span>
          <b>{modal.statusLabel}</b></div>
        <div className="jc-detail-row"><span>权限</span>
          <b>三级权限默认拒绝：账号状态、空间上限、员工勾选任一不过都不能用；员工看不到 Token。</b></div>
      </div>
      <h4 className="jc-modal-h4">空间授权（第二级上限）</h4>
      {modal.spaceGrants.length
        ? <div className="jc-detail-rows">{modal.spaceGrants.map((g, i) => (
            <div className="jc-detail-row" key={i}><span>授权</span><b>{g}</b></div>))}
          </div>
        : <EmptyState className="jc-empty-line" text="暂无空间授权。" />}
      {modal.spaces.length ? (<>
        <label>空间</label>
        <FormSelect value={gSpace} onValueChange={(v) => setGSpace(v)} searchable aria-label="空间">
          {modal.spaces.map((s) => (
            <option key={s.spaceId} value={s.spaceId}>{s.name}</option>))}
        </FormSelect>
        <label>上限</label>
        <FormSelect value={gMax} onValueChange={(v) => setGMax(v)} aria-label="最高权限">
          <option value="read">只读</option>
          <option value="write">可写</option>
          <option value="none">禁止</option>
        </FormSelect>
        <button className="btn-g jc-block-btn" disabled={busy} onClick={() => void run(
          () => bridge.onGrantSpace(modal.id, gSpace, gMax))}>
          保存空间授权</button>
      </>) : <p className="jc-empty-line">先建空间再授权。</p>}
      <h4 className="jc-modal-h4">员工授权（第三级勾选）</h4>
      {modal.toolGrants.length
        ? <div className="jc-detail-rows">{modal.toolGrants.map((g, i) => (
            <div className="jc-detail-row" key={i}><span>授权</span><b>{g}</b></div>))}
          </div>
        : <EmptyState className="jc-empty-line" text="暂无员工授权（没勾选的员工不能用）。" />}
      {modal.employees.length ? (<>
        <label>员工</label>
        <FormSelect value={gEmp} onValueChange={(v) => setGEmp(v)} searchable aria-label="员工">
          {modal.employees.map((e) => (
            <option key={e.id} value={e.id}>{e.name}</option>))}
        </FormSelect>
        <label>工具 ID（* 为全部）</label>
        <input aria-label="工具 ID（* 为全部）" type="text" value={gTool}
          onChange={(e) => setGTool(e.target.value)} />
        <label>读写</label>
        <FormSelect value={gAccess} onValueChange={(v) => setGAccess(v)} aria-label="访问级别">
          <option value="read">只读</option>
          <option value="write">可写</option>
        </FormSelect>
        <label>策略</label>
        <FormSelect value={gPolicy} onValueChange={(v) => setGPolicy(v)} aria-label="审批策略">
          <option value="allow">允许</option>
          <option value="ask_each_time">每次询问你</option>
          <option value="read_only">只读</option>
          <option value="deny">禁止</option>
        </FormSelect>
        <button className="btn-g jc-block-btn" disabled={busy} onClick={() => void run(
          () => bridge.onGrantTool(modal.id, gEmp, gTool, gAccess, gPolicy))}>
          保存员工授权</button>
        <h4 className="jc-modal-h4">试一下能不能用</h4>
        <label>员工</label>
        <FormSelect value={aEmp} onValueChange={(v) => setAEmp(v)} searchable aria-label="员工">
          {modal.employees.map((e) => (
            <option key={e.id} value={e.id}>{e.name}</option>))}
        </FormSelect>
        <label>操作</label>
        <FormSelect value={aOp} onValueChange={(v) => setAOp(v)} aria-label="操作">
          <option value="read">读</option>
          <option value="write">写</option>
        </FormSelect>
        <button className="btn-g jc-block-btn" onClick={() => {
          void bridge.onAuthorize(modal.id, aEmp, aOp).then(setAuthResult);
        }}>批准</button>
        {authResult
          ? <p className="jc-detail-line" role="status">{authResult}</p> : null}
      </>) : <p className="jc-empty-line">先创建员工再勾选授权。</p>}
    </Shell>
  );
}

export function mountAppsModal(el: HTMLElement, modal: AppsModal,
  live: boolean, bridge: AppsBridge) {
  const root = createRoot(el);
  root.render(<AppsModalView modal={modal} live={live} bridge={bridge} />);
  return () => root.unmount();
}
