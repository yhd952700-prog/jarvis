// JARVIS skills/tools/MCP island: capability catalog, detail, MCP form.
// Presentation adapted from Hermes capabilities surfaces (MIT, upstream
// f475d8c5: catalog + detail + enable/test/bind) and Rakazo plugins
// (Apache-2.0, upstream 1cf4ae33: plugin rows with switches, MCP add
// form), in JARVIS form with existing classes — no upstream navigation
// or theme. State authority stays with the page store + JarvisAdapter
// single channels (/v1/skills, /v1/skills/chat-tools,
// /v1/skills/library, /v1/mcp/servers, skill drafts); structured
// snapshot in, intents out. Honest states: test passed=null shows
// 无法验证, unavailable tools have no switch, unbound MCP servers are
// owner-only, demo mode labelled local. No HTML-string channel, no
// component-local style.
import React, { useRef, useState } from "react";
import { COPY } from "./copy";
import { SKILL_CATALOG } from "./skill-catalog";
import { TOOL_CATALOG } from "./tool-catalog";
import { useFocusTrap } from "./a11y";
import { FormSelect, FormSwitch } from "./form-island";
import { createRoot } from "react-dom/client";
import { renderInto } from "./islands";
import { IconSvg, type IconNode } from "./icons";
export { IconSvg, type IconNode };
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { ActionPanel, type OrgActionFn } from "./org-stage-island";
import { F_SKILLS_ACTIONS } from "./iface-f-actions";
import { G_SKILLS_ACTIONS } from "./iface-g-actions";

const SKILL_CAT_ZH: Record<string, string> = {
  development: "开发", operations: "运营", creation: "创作",
  engineering: "工程", general: "通用", security: "安全",
  data: "数据", research: "调研", documents: "文档",
  trade: "贸易", productivity: "效率", marketing: "营销",
};
const SKILL_PAGE = 24;
export interface SkillItem {
  id: string; name: string; description: string; risk: string;
  riskLabel: string; enabled: boolean; executionAllowed: boolean;
  usedBy: string[] | null; permissions: string[]; riskNote: string;
  runtimeDetail: string; testResult: string;
}
export interface LibraryItem {
  name: string; description: string; version: string;
  installed: boolean; updateAvailable: boolean;
}
export interface ToolItem {
  id: string; name: string; description: string; grade: string;
  riskLabel: string; available: boolean; unavailableReason: string;
  permission: string; enabled: boolean;
}
export interface McpPresetItem {
  id: string; name: string; title: string; description: string;
  commandLine: string; status: string; added: boolean; enabled: boolean;
  discoveredTools: string[]; requiresCredential: boolean;
  credentialConfigured: boolean | null;
}
export interface McpItem {
  name: string; transport: string; enabled: boolean; bound: boolean;
  discoveredTools: string[]; url: string; command: string;
  spaceId: string;
}
export interface BuiltinItem {
  kind: string; name: string; category: string; description: string;
  on: boolean; onLabel: string; bg: string; fg: string; icon: IconNode[];
}
export interface DraftItem {
  id: string; name: string; description: string; meta: string;
  blocked: boolean; preview: string; previewTruncated: boolean; busy: boolean;
}
export interface DraftCard {
  approvalId: string; title: string; description: string; reason: string;
  meta: string; blocked: boolean; preview: string;
  previewTruncated: boolean; busy: boolean;
  // Card's own Space (approvals-center truth); the host asserts it
  // on dispose so a cross-Space card neutral-404s server-side.
  spaceId: string;
}
export interface DraftSection {
  live: boolean; loaded: boolean; loading: boolean; error: string;
  head: string; open: boolean; pending: DraftItem[]; cards: DraftCard[];
  approved: { name: string; description: string }[];
}
export interface SkillsSnapshot {
  live: boolean; tab: string; q: string; err: string;
  skills: SkillItem[]; library: LibraryItem[]; tools: ToolItem[];
  servers: McpItem[]; presets: McpPresetItem[]; presetsErr: string;
  employees: { id: string; name: string }[];
  builtinSkills: BuiltinItem[]; builtinTools: BuiltinItem[];
  drafts: DraftSection | null;
}
export type SkillsModal =
  | { kind: "skill-detail"; skill: SkillItem }
  | { kind: "library-detail"; item: LibraryItem }
  | { kind: "tool-detail"; tool: ToolItem }
  | { kind: "builtin-detail"; item: BuiltinItem; live: boolean }
  | { kind: "skill-add" }
  | { kind: "skill-enable-confirm"; id: string; name: string; riskLabel: string }
  | { kind: "tool-enable-confirm"; id: string; name: string }
  | { kind: "mcp-add"; spaces: { spaceId: string; name: string }[] }
  | { kind: "mcp-edit"; server: McpItem;
      spaces: { spaceId: string; name: string }[] }
  | { kind: "mcp-delete"; name: string };
export interface SkillsBridge {
  onTab(tab: string): void; onSearch(q: string): void;
  onGoApps?: () => void;
  onSkillDetail(name: string): void; onToolDetail(name: string): void;
  onSkillAdd(): void; onSkillEnable(id: string): void;
  onSkillDisable(id: string): void; onSkillTest(id: string): void;
  onSkillAudit(id: string): Promise<string>;
  onSkillBind(id: string, employeeId: string): void;
  onSkillUnbind(id: string, employeeName: string): void;
  onLibraryInstall(name: string): void;
  onLibraryStats(): Promise<string>;
  onToolEnable(id: string): void; onToolDisable(id: string): void;
  onMcpAdd(): void; onMcpEnable(name: string, enabled: boolean): void;
  onMcpDiscover(name: string): void; onMcpDelete(name: string): void;
  onMcpEdit(name: string): void; onMcpPresetInstall(id: string): void;
  onBuiltinToggle(kind: string, name: string): void;
  onBuiltinDetail?(kind: string, name: string): void;
  onDraftRetry(): void; onDraftDecide(id: string, ok: boolean): void;
  onDraftCardDecide(approvalId: string, ok: boolean): void;
  onDraftCardDispose(approvalId: string,
    action: "invalidate" | "delete"): void;
  onModalClose(): void;
  onSkillAddSave(name: string, description: string): Promise<string>;
  onSkillEnableConfirm(id: string): Promise<string>;
  onToolEnableConfirm(id: string): Promise<string>;
  onMcpAddSave(form: { name: string; transport: string; command: string;
    url: string; spaceId: string }): Promise<string>;
  onMcpEditSave(name: string, form: { transport: string; command: string;
    url: string; spaceId: string }): Promise<string>;
  onMcpDeleteConfirm(name: string): Promise<string>;
  // iface338 F: external plugins / MCP call / translate panel.
  onFAction?: OrgActionFn;
  // iface338 G: skills library management panel.
  onGAction?: OrgActionFn;
}

function BuiltinCards({ title, items, live, bridge }:
  { title: string; items: BuiltinItem[]; live: boolean;
    bridge: SkillsBridge }) {
  // Hughes 2026-12-27: the 8 built-in categories are installed and
  // default ON (green); the switch is the owner's preference,
  // persisted on this device (host jcBuiltinOff/Toggle) and kept
  // across refresh. Yellow is only for truly unconnected items,
  // which built-in categories are not.
  if (!items.length) return null;
  return (<>
    <h3 className="jc-sec-h">{title}</h3>
    {!live && <p className="sub">{title}默认开启（绿色），点开关可关、再点开，刷新不丢；还没连接后端时开关先存这台设备。</p>}
    <div className="cards jc-builtin-compact">
      {items.map((it) => (
        <div className="card tap-card jc-builtin-card" key={it.kind + ":" + it.name}
          tabIndex={0} role="button"
          aria-label={it.name + "，查看详情"}
          onClick={(e) => {
            if ((e.target as HTMLElement)
              .closest("button,select,input,a")) return;
            bridge.onBuiltinDetail?.(it.kind, it.name); }}
          onKeyDown={(e) => { if (!e.repeat && e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { /* b58 */
            e.preventDefault();
            bridge.onBuiltinDetail?.(it.kind, it.name); } }}>
          <div className="jc-card-head">
            <span className="jc-apps-ico" aria-hidden="true">
              {it.icon.length ? <IconSvg nodes={it.icon} /> : it.name.charAt(0)}
            </span>
            <b className="jc-grow">{it.name}</b>
            <FormSwitch className="jc-switch" checked={it.on}
              aria-label={it.name + "开关"}
              onCheckedChange={() => bridge.onBuiltinToggle(it.kind, it.name)} />
          </div>
          <p>{it.description}</p>
          <div className="jc-builtin-foot">
            {it.category ? <span className="jc-builtin-cat">{it.category}</span> : null}
            <span className="jc-builtin-status">
              <span className={"jc-builtin-dot" + (it.on ? "" : " off")} aria-hidden="true" />
              {it.on ? it.onLabel : "已停用"}</span>
            <button type="button" className="chip jc-builtin-detail"
              aria-label={it.name + "，查看详情"}
              onClick={() => bridge.onBuiltinDetail?.(it.kind, it.name)}>查看详情</button>
          </div>
        </div>
      ))}
    </div>
  </>);
}

function SkillCard({ k, snap, bridge }:
  { k: SkillItem; snap: SkillsSnapshot; bridge: SkillsBridge }) {
  const [empId, setEmpId] = useState("");
  const used = k.usedBy == null ? "绑定表读取失败"
    : k.usedBy.length ? "已绑：" + k.usedBy.join("、") : "未绑定员工";
  const selected = snap.employees.some((e) => e.id === empId)
    ? empId : (snap.employees[0] ? snap.employees[0].id : "");
  const open = (e: React.SyntheticEvent) => {
    if ((e.target as HTMLElement).closest("button,select,input,a")) return;
    bridge.onSkillDetail(k.name);
  };
  return (
    <div className="app-card tap-card" tabIndex={0} role="button"
      aria-label={k.name + "，" + k.riskLabel + "，查看详情"}
      data-skill-id={k.name} data-sk-skill={k.id} onClick={open}
      onKeyDown={(e) => { if (!e.repeat && e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { /* b58 */
        e.preventDefault(); bridge.onSkillDetail(k.name); } }}>
      <div className="jc-card-head">
        <b className="jc-grow">{k.name}</b>
        <span className="chip" data-sk-risk={k.risk}>{k.riskLabel}</span>
        <span className={"chip " + (k.enabled ? "chip-ok" : "chip-off")}>{k.enabled ? "已启用" : "已停用"}</span>
        <span className="chip">
          {k.executionAllowed ? "可运行（已授权）" : "不可直接运行"}</span>
      </div>
      <p>{k.description}</p>
      <p>{used}
        {k.permissions.length ? " · 权限：" + k.permissions.join("、") : ""}
        {k.riskNote ? " · " + k.riskNote : ""}
        {k.runtimeDetail ? " · " + k.runtimeDetail : ""}</p>
      {k.testResult ? <p data-sk-test={k.id}>测试：{k.testResult}</p> : null}
      <div className="jc-card-acts">
        <button className="chip tap-main"
          onClick={() => bridge.onSkillDetail(k.name)}>查看详情</button>
        {k.enabled
          ? <button className="chip"
              onClick={() => bridge.onSkillDisable(k.id)}>停用</button>
          : <button className="chip"
              onClick={() => bridge.onSkillEnable(k.id)}>启用</button>}
        <button className="chip"
          onClick={() => bridge.onSkillTest(k.id)}>测试</button>
        {snap.employees.length ? (<>
          <FormSelect aria-label="绑定员工" value={selected}
            onValueChange={(v) => setEmpId(v)} searchable>
            {snap.employees.map((e) => (
              <option key={e.id} value={e.id}>{e.name}</option>))}
          </FormSelect>
          <button className="chip"
            onClick={() => bridge.onSkillBind(k.id, selected)}>绑定员工</button>
        </>) : null}
        {(k.usedBy || []).map((n) => (
          <button className="chip" key={n}
            onClick={() => bridge.onSkillUnbind(k.id, n)}>解绑 {n}</button>))}
      </div>
    </div>
  );
}

function DraftPreview({ preview, truncated }:
  { preview: string; truncated: boolean }) {
  if (!preview) return null;
  return (
    <details className="adv-group jc-draft-preview">
      <summary>草稿内容</summary>
      <pre className="jc-draft-pre">
        {preview}{truncated ? "\n…（预览截断，全文在后端）" : ""}</pre>
    </details>
  );
}
function Drafts({ d, bridge }: { d: DraftSection; bridge: SkillsBridge }) {
  return (<>
    <details className="adv-group jc-draft-box" open={d.open}>
      <summary>{d.live ? d.head : "待审草稿"}</summary>
      {!d.live ? (
        <p className="sub jc-mt2">
          还没连接后端，连接后在这里审核员工自写的技能草稿。</p>
      ) : d.error ? (
        <ErrorRetry className="sub jc-mt2" text={"草稿队列读取失败：" + d.error}
          onRetry={() => bridge.onDraftRetry()} />
      ) : !d.loaded ? (
        <LoadingSkeleton label={COPY.loadingBackend} rows={2} className="jc-mt2" />
      ) : !d.pending.length && !d.cards.length ? (
        <EmptyState className="sub jc-mt2"
          text="暂无待审草稿。员工自写的技能草稿经校验后会出现在这里，批准后员工默认可用。" />
      ) : (<>
        {d.pending.map((it) => (
          <div className="set-row jc-draft-row" key={it.id}>
            <div className="tx">
              <b>{it.name}</b>
              {it.blocked ? <span className="chip">不可批</span> : null}
              <small>{it.description}</small>
              <small>{it.meta}</small>
              <DraftPreview preview={it.preview}
                truncated={it.previewTruncated} />
            </div>
            <span className="jc-draft-acts">
              <button className="chip primary" disabled={it.blocked || it.busy}
                onClick={() => bridge.onDraftDecide(it.id, true)}>
                {it.busy ? "处理中…" : "批准"}</button>
              <button className="chip" disabled={it.busy}
                onClick={() => bridge.onDraftDecide(it.id, false)}>拒绝</button>
            </span>
          </div>
        ))}
        {d.cards.map((c) => (
          <div className="card" key={c.approvalId} data-approval-id={c.approvalId}>
            <div className="k">技能草稿待审{c.blocked ? " · 不可批" : ""}</div>
            <b>{c.title}</b>
            {c.description ? <div>{c.description}</div> : null}
            <div className="jc-draft-meta">
              {c.reason}{c.meta ? " · " + c.meta : ""}</div>
            <DraftPreview preview={c.preview}
              truncated={c.previewTruncated} />
            <div className="mh-actions">
              <button className="chip primary" disabled={c.blocked || c.busy}
                onClick={() => bridge.onDraftCardDecide(c.approvalId, true)}>
                {c.busy ? "处理中…" : "批准"}</button>
              <button className="chip" disabled={c.busy}
                onClick={() => bridge.onDraftCardDecide(c.approvalId, false)}>
                拒绝</button>
              <button className="chip chip-danger" disabled={c.busy}
                title="把这张待审卡置为失效终态（记录保留）"
                onClick={() => bridge.onDraftCardDispose(
                  c.approvalId, "invalidate")}>失效</button>
              <button className="chip chip-danger" disabled={c.busy}
                title="真删除这张待审卡（审计留痕）"
                onClick={() => bridge.onDraftCardDispose(
                  c.approvalId, "delete")}>删除</button>
            </div>
          </div>
        ))}
      </>)}
    </details>
    {d.approved.length ? (<>
      <h3 className="jc-sec-h">自写技能（已批准，默认可用）</h3>
      <div className="cards">
        {d.approved.map((s) => (
          <div className="card" key={s.name}>
            <b>{s.name}</b>
            <p>自写技能 · {s.description || "已批准注册"}</p>
            <span className="chip">默认可用</span>
          </div>
        ))}
      </div>
    </>) : null}
  </>);
}

function SkillsPage({ snap, bridge }:
  { snap: SkillsSnapshot; bridge: SkillsBridge }) {
  const [q, setQ] = useState(snap.q);
  const [libStats, setLibStats] = useState("");
  const [cat, setCat] = useState("all");
  const [shown, setShown] = useState(SKILL_PAGE);
  const catCounts = SKILL_CATALOG.reduce<Record<string, number>>(
    (acc, c) => { acc[c[1]] = (acc[c[1]] || 0) + 1; return acc; }, {});
  const catalogHits = SKILL_CATALOG.filter((c) =>
    (cat === "all" || c[1] === cat) && (!q
      || (c[0] + c[1] + c[2] + c[3] + c[4]
        + (SKILL_CAT_ZH[c[1]] || "")).toLowerCase()
        .includes(q.toLowerCase())));
  return (<>
    {snap.err ? <p role="alert">{snap.err}</p> : null}
    <p className="sub">{snap.tab === "skills" ? "技能是员工的工作手册，已经装好；你派活时员工会自动调用，不用逐个点。下面「常用能力」是开关，「全部技能」是目录，查员工有什么本事。" : "工具管干活的家伙：浏览器、电脑、文件、终端和外部接口在这里开关。聊天渠道在应用菜单里，管对话。"}</p>
    {snap.tab === "skills" && snap.drafts
      ? <Drafts d={snap.drafts} bridge={bridge} /> : null}
    {snap.tab === "skills" ? (<>
      <div className="jc-card-acts jc-mb">
        <input className="jc-sk-q" type="search" placeholder="搜索技能（中文或英文）"
          aria-label="搜索技能" value={q}
          onChange={(e) => { setQ(e.target.value); setShown(SKILL_PAGE); if (e.target.value) setCat("all");
            bridge.onSearch(e.target.value); }} />
        <button className="btn-p jc-btn-inline" title={snap.live ? "新建一个技能" : "还没连接后端：可以先写草稿，连接后才能启用"} onClick={() => bridge.onSkillAdd()}>
          ＋ 新建技能</button>
        <button className="chip" onClick={() => {
          setLibStats("正在读取技能库分类与用量…");
          void bridge.onLibraryStats().then(setLibStats);
        }}>技能库分类与用量</button>
      </div>
      {libStats ? libStats.split("\n").map((line, i) => (
        <p key={i} role="status">{line}</p>)) : null}
      {snap.skills.length ? (
        <div className="cards">
          {snap.skills.map((k) => (
            <SkillCard key={k.id} k={k} snap={snap} bridge={bridge} />))}
        </div>
      ) : q ? (
        <EmptyState variant="page" title="没找到这个技能"
          text="换个关键词看看，或点上方新建技能。" />
      ) : !snap.builtinSkills.length && !snap.library.length ? (
        <EmptyState variant="page" title="还没有技能"
          text="点上方新建技能；现在只显示本机内置目录。" />
      ) : null}
      {snap.live && snap.library.length ? (<>
        <h3 className="jc-sec-h">已安装技能</h3>
        <div className="cards">
          {snap.library.map((s) => (
            <div className="app-card tap-card" key={s.name} tabIndex={0}
              role="button" data-skill-id={s.name}
              aria-label={s.name + "，已安装技能，查看详情"}
              onClick={(e) => {
                if ((e.target as HTMLElement)
                  .closest("button,select,input,a")) return;
                bridge.onSkillDetail(s.name); }}
              onKeyDown={(e) => { if (!e.repeat && e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { /* b58 */
                e.preventDefault(); bridge.onSkillDetail(s.name); } }}>
              <b>{s.name}</b>
              <p>{s.description}</p>
              <span className="jc-builtin-status"><span className={"jc-builtin-dot" + (s.installed ? "" : " off")} aria-hidden="true" />{s.installed ? "已安装" : "未安装"}</span>
              {s.updateAvailable
                ? <span className="chip">有更新</span> : null}
            </div>
          ))}
        </div>
      </>) : null}
      <BuiltinCards title="常用能力" items={snap.builtinSkills}
        live={snap.live} bridge={bridge} />
      <h3 className="jc-sec-h">全部技能（{SKILL_CATALOG.length} 个）</h3>
      <p className="sub">这是目录：按分类找或搜索（中文英文都行）看员工有什么本事，不用在这里逐个启用，派活时自动调用；未连接也能看全，连接后端后可在这里开关、绑定员工。</p>
      <div className="jc-skill-cats" role="tablist" aria-label="技能分类">
        <button className={"chip" + (cat === "all" ? " chip-ok" : "")}
          aria-pressed={cat === "all"}
          onClick={() => { setCat("all"); setShown(SKILL_PAGE); }}>
          全部 {SKILL_CATALOG.length}</button>
        {Object.keys(catCounts).sort(
          (a, b) => catCounts[b] - catCounts[a]).map((c) => (
          <button key={c} aria-pressed={cat === c}
            className={"chip" + (cat === c ? " chip-ok" : "")}
            onClick={() => { setCat(c); setShown(SKILL_PAGE); }}>
            {SKILL_CAT_ZH[c] || c} {catCounts[c]}</button>))}
      </div>
      {catalogHits.length ? (<>
        <div className="cards">
          {catalogHits.slice(0, shown).map((c) => (
            <div className="app-card jc-skill-card" key={c[0]}>
              <b className="jc-skill-zh">{c[3]}</b>
              <small className="jc-skill-en">{c[0]}</small>
              <p>{c[4]}</p>
              <span className="chip">{SKILL_CAT_ZH[c[1]] || c[1]}</span>
            </div>
          ))}
        </div>
        <p className="sub">已显示 {Math.min(shown, catalogHits.length)} / {catalogHits.length} 个</p>
        {shown < catalogHits.length ? (
          <button className="chip jc-btn-inline"
            onClick={() => setShown(shown + SKILL_PAGE)}>
            显示更多（还剩 {catalogHits.length - shown} 个）</button>
        ) : null}
      </>) : (
        <EmptyState variant="page" title="没找到这个技能"
          text="换个分类或关键词看看。" />
      )}
</>) : snap.tab === "tools" ? (<>
      {snap.tools.length ? (
        <div className="cards">
          {snap.tools.map((t) => (
            <div className="app-card tap-card" key={t.id} tabIndex={0}
              role="button" data-tool-id={t.name} data-sk-tool={t.id}
              aria-label={t.name + "，查看详情"}
              onClick={(e) => {
                if ((e.target as HTMLElement)
                  .closest("button,select,input,a")) return;
                bridge.onToolDetail(t.name); }}
              onKeyDown={(e) => { if (!e.repeat && e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { /* b58 */
                e.preventDefault(); bridge.onToolDetail(t.name); } }}>
              <div className="jc-card-head">
                <b className="jc-grow">{t.name}</b>
                <span className="chip">{t.grade} 档 · {t.riskLabel}</span>
                {!t.available
                  ? <span className="chip">暂未开放</span>
                  : <span className="chip">
                      {t.enabled ? "已启用" : "已停用"}</span>}
              </div>
              <p>{t.description}</p>
              {!t.available && t.unavailableReason
                ? <p>{t.unavailableReason}</p> : null}
              {t.permission ? <p>{t.permission}</p> : null}
              <div className="jc-card-acts">
                <button className="chip tap-main"
                  onClick={() => bridge.onToolDetail(t.name)}>查看详情</button>
                {t.available ? (t.enabled
                  ? <button className="chip"
                      onClick={() => bridge.onToolDisable(t.id)}>停用</button>
                  : <button className="chip"
                      onClick={() => bridge.onToolEnable(t.id)}>启用</button>)
                  : null}
              </div>
            </div>
          ))}
        </div>
      ) : null}
      {!snap.tools.length && !snap.builtinTools.length ? (
        <EmptyState variant="page" title="还没有工具"
          text="现在只显示本机内置目录；连接后这里显示真实工具与权限。" />
      ) : null}
      <BuiltinCards title="内置工具" items={snap.builtinTools}
        live={snap.live} bridge={bridge} />
      <h3 className="jc-sec-h">全部工具目录（{TOOL_CATALOG.length} 个）</h3>
      <p className="sub">后端登记的全部工具都在这里（含图片/视频生成，视频走本机 FFmpeg；OCR 与下载在文件/浏览器工具里），未连接也能看全；连接后在这里开关。来源：后端工具登记表。</p>
      <div className="cards">
        {TOOL_CATALOG.map((c) => (
          <div className="app-card" key={c[0]}>
            <b>{c[0]}</b>
            <p>{c[2]}</p>
            <span className="chip">{c[1]} 档</span>
            <span className="chip">{c[3] ? "本机目录" : "暂未开放"}</span>
          </div>
        ))}
      </div>
      <h3 className="jc-sec-h">外部工具接口</h3>
      <p className="sub">给工具接外部服务用的接口（MCP）：未绑定的服务只有你能用，员工看不到。</p>
      <div className="jc-mb">
        <button className="btn-p" onClick={() => bridge.onMcpAdd()}>
          ＋ 添加外部工具接口</button>
      </div>
      {!snap.servers.length ? (
        <EmptyState variant="page" title="还没有外部工具接口"
          text="从下方常用服务添加，或点上方添加自定义。未绑定的服务只有你能用，员工看不到；密钥走保险库，不在此填写。" />
      ) : (
        <div className="cards">
          {snap.servers.map((sv) => (
            <div className="card" key={sv.name} data-sk-server={sv.name}>
              <div className="jc-card-head">
                <b className="jc-grow">{sv.name}</b>
                <span className="chip">{sv.transport || "stdio"}</span>
                <span className="chip">{sv.enabled ? "已启用" : "已停用"}</span>
                <span className="chip">
                  {sv.bound ? "已绑空间/员工" : "只有你能用（未绑空间）"}</span>
              </div>
              <p>{sv.discoveredTools.length
                ? "已发现工具：" + sv.discoveredTools.join("、")
                : "尚未发现工具"}
                {sv.url ? " · " + sv.url : ""}
                {sv.command ? " · " + sv.command : ""}</p>
              <div className="jc-card-acts">
                {sv.enabled
                  ? <button className="chip"
                      onClick={() => bridge.onMcpEnable(sv.name, false)}>
                      停用</button>
                  : <button className="chip"
                      onClick={() => bridge.onMcpEnable(sv.name, true)}>
                      启用</button>}
                <button className="chip"
                  onClick={() => bridge.onMcpDiscover(sv.name)}>发现工具</button>
                <button className="chip"
                  onClick={() => bridge.onMcpEdit(sv.name)}>编辑</button>
                <button className="chip chip-danger"
                  onClick={() => bridge.onMcpDelete(sv.name)}>删除</button>
              </div>
            </div>
          ))}
        </div>
      )}
      {snap.presetsErr ? <p role="alert">{snap.presetsErr}</p> : null}
      {snap.presets.length ? (<>
        <h3 className="jc-sec-h">常用服务</h3>
        <div className="cards">
          {snap.presets.map((d) => (
            <div className="card" key={d.id} data-mcp-preset={d.id}>
              <div className="jc-card-head">
                <b className="jc-grow">{d.title}</b>
                <span className="chip">{
                  d.status === "connected"
                    ? "已连接 · " + d.discoveredTools.length + " 个工具"
                    : d.status === "enabled_undiscovered"
                      ? "已启用 · 未发现工具"
                      : d.status === "added_disabled"
                        ? "已添加 · 已停用" : COPY.unconnected}</span>
                {d.requiresCredential ? <span className="chip">{
                  d.credentialConfigured === true
                    ? "令牌已存保险库"
                    : d.credentialConfigured === false
                      ? "需令牌 · 保险库未配" : "需令牌 · 无法确认"}</span>
                  : null}
              </div>
              <p>{d.description} · {d.commandLine}</p>
              <div className="jc-card-acts">
                {d.added
                  ? <button className="chip" disabled>已添加</button>
                  : <button className="chip"
                      onClick={() => bridge.onMcpPresetInstall(d.id)}>
                      添加</button>}
              </div>
            </div>
          ))}
        </div>
      </>) : snap.live ? null : (
        <p className="sub">还没连接后端，常用服务目录不显示假数据。</p>)}
    </>) : null}
    {snap.live && bridge.onFAction ? (
      <ActionPanel title={COPY.externalPluginsMcp}
        sub="外部插件与外部工具接口（MCP）调用都走后端真调用；删除与停用类动作执行前先确认。"
        actions={F_SKILLS_ACTIONS} onAction={bridge.onFAction} />
    ) : null}
    {snap.live && bridge.onGAction ? (
      <ActionPanel title="技能库管理"
        sub="技能库的安装、更新与审核都走后端真调用；删除类动作执行前先确认。"
        actions={G_SKILLS_ACTIONS} onAction={bridge.onGAction} />
    ) : null}
    {!snap.live ? (
      <div className="card jc-honest">
        <b className="jc-card-title">外部插件、外部工具接口（MCP）与技能库管理</b>
        <p className="sub jc-card-sub">还没连接后端：连接后在这里管理外部插件、外部工具接口和技能库，现在不显示假数据。上面开关也一样，连接后才能打开。</p>
      </div>
    ) : null}
  </>);
}

export function mountSkillsIsland(id: string, snap: SkillsSnapshot,
  bridge: SkillsBridge): boolean {
  return renderInto(id, <SkillsPage snap={snap} bridge={bridge} />);
}

function ModalShell({ title, err, children, acts }:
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
function SkillsModalView({ modal, live, bridge }:
  { modal: SkillsModal; live: boolean; bridge: SkillsBridge }) {
  const editing = modal.kind === "mcp-edit" ? modal.server : null;
  const [err, setErr] = useState("");
  const [name, setName] = useState(editing ? editing.name : "");
  const [desc, setDesc] = useState("");
  const [transport, setTransport] = useState(
    editing ? editing.transport || "stdio" : "stdio");
  const [command, setCommand] = useState(editing ? editing.command : "");
  const [url, setUrl] = useState(editing ? editing.url : "");
  const [spaceId, setSpaceId] = useState(editing ? editing.spaceId : "");
  const [busy, setBusy] = useState(false); // b59 double-submit guard
  const busyRef = useRef(false);
  const run = async (fn: () => Promise<string>) => {
    if (busyRef.current) return;
    busyRef.current = true; setBusy(true);
    try { setErr(await fn()); }
    finally { busyRef.current = false; setBusy(false); }
  };
  const close = (
    <button className="btn-g" onClick={() => bridge.onModalClose()}>关闭</button>
  );
  const cancel = (
    <button className="btn-g" onClick={() => bridge.onModalClose()}>取消</button>
  );
  const [audit, setAudit] = useState("");
  if (modal.kind === "skill-detail") {
    const k = modal.skill;
    const used = k.usedBy == null ? "绑定表读取失败"
      : k.usedBy.length ? "已绑：" + k.usedBy.join("、") : "未绑定员工";
    return (
      <ModalShell title={k.name + " · 技能详情"} err={err} acts={<>
        {close}
        {k.enabled
          ? <button className="btn-g"
              onClick={() => bridge.onSkillDisable(k.id)}>停用</button>
          : <button className="btn-p"
              onClick={() => bridge.onSkillEnable(k.id)}>启用</button>}
        <button className="btn-g"
          onClick={() => bridge.onSkillTest(k.id)}>测试</button>
        <button className="btn-g" onClick={() => {
          setAudit("正在读取审计记录…");
          void bridge.onSkillAudit(k.id).then(setAudit);
        }}>审计记录</button>
      </>}>
        <p className="sub jc-modal-sub">{k.description || "暂无说明。"}</p>
        <div className="jc-detail-rows">
          <div className="jc-detail-row"><span>风险</span>
            <b>{k.riskLabel || "未知"}</b></div>
          <div className="jc-detail-row"><span>状态</span>
            <b>{k.enabled ? "已启用" : "已停用"}</b></div>
          <div className="jc-detail-row"><span>运行</span>
            <b>{k.executionAllowed ? "可运行（已授权）" : "不可直接运行"}</b></div>
          <div className="jc-detail-row"><span>绑定员工</span><b>{used}</b></div>
          {k.permissions.length ? (
            <div className="jc-detail-row"><span>权限</span>
              <b>{k.permissions.join("、")}</b></div>) : null}
          {k.riskNote ? (
            <div className="jc-detail-row"><span>风险说明</span>
              <b>{k.riskNote}</b></div>) : null}
        </div>
        <p className="sub jc-modal-sub">技能脚本不在此直接运行：首跑走审批，批准后才执行。</p>
        {audit ? <div className="jc-detail-card">
          {audit.split("\n").map((line, i) => <p key={i}>{line}</p>)}
        </div> : null}
      </ModalShell>
    );
  }
  if (modal.kind === "library-detail") {
    const s = modal.item;
    return (
      <ModalShell title={s.name + " · 技能库详情"} err={err} acts={<>
        {close}
        {!s.installed || s.updateAvailable ? (
          <button className="btn-p"
            onClick={() => bridge.onLibraryInstall(s.name)}>
            {s.installed ? "更新" : "安装"}</button>
        ) : null}
      </>}>
        <p className="sub jc-modal-sub">{s.description || "暂无说明。"}</p>
        <div className="jc-detail-rows">
          {s.version ? <div className="jc-detail-row"><span>版本</span>
            <b>{s.version}</b></div> : null}
          <div className="jc-detail-row"><span>状态</span>
            <b>{s.installed ? "已安装" : "未安装"}</b></div>
          <div className="jc-detail-row"><span>更新</span>
            <b>{s.updateAvailable ? "有更新" : "暂无更新"}</b></div>
        </div>
        <p className="sub jc-modal-sub">安装后未启用，首跑须你批准。</p>
      </ModalShell>
    );
  }
  if (modal.kind === "tool-detail") {
    const t = modal.tool;
    return (
      <ModalShell title={t.name + " · 工具详情"} err={err} acts={<>
        {close}
        {!t.available ? null : t.enabled
          ? <button className="btn-g"
              onClick={() => bridge.onToolDisable(t.id)}>停用</button>
          : <button className="btn-p"
              onClick={() => bridge.onToolEnable(t.id)}>启用</button>}
      </>}>
        <p className="sub jc-modal-sub">{t.description || "后端未返回这个工具的说明。"}</p>
        <div className="jc-detail-rows">
          <div className="jc-detail-row"><span>档位</span>
            <b>{t.grade} 档</b></div>
          <div className="jc-detail-row"><span>风险</span>
            <b>{t.riskLabel}</b></div>
          <div className="jc-detail-row"><span>状态</span>
            <b>{!t.available ? "暂未开放" : t.enabled ? "已启用" : "已停用"}</b></div>
          <div className="jc-detail-row"><span>权限</span>
            <b>{t.permission || "后端未返回单独权限说明，启用与执行仍走审批。"}</b></div>
        </div>
        {!t.available && t.unavailableReason
          ? <p className="jc-empty-line">{t.unavailableReason}</p> : null}
      </ModalShell>
    );
  }
  if (modal.kind === "builtin-detail") {
    const it = modal.item;
    return (
      <ModalShell title={it.name + (it.kind === "tool" ? " · 工具详情" : " · 技能详情")}
        err={err} acts={<>{close}</>}>
        <p className="sub jc-modal-sub">{it.description || "暂无说明。"}</p>
        <div className="jc-detail-rows">
          <div className="jc-detail-row"><span>类型</span>
            <b>{it.kind === "tool" ? "内置工具" : "内置技能"}</b></div>
          {it.category ? <div className="jc-detail-row"><span>分类</span>
            <b>{it.category}</b></div> : null}
          <div className="jc-detail-row"><span>状态</span>
            <b>{it.on ? it.onLabel : "已停用"}</b></div>
        </div>
        <p className="sub jc-modal-sub">{modal.live
          ? "开关在卡片上调整；执行仍走审批，不在此直接运行。"
          : "这是本机内置目录，状态只保存在本机。"}</p>
      </ModalShell>
    );
  }
  if (modal.kind === "skill-add") {
    return (
      <ModalShell title="新建技能" err={err} acts={<>
        {cancel}
        <button className="btn-p" disabled={busy}
          onClick={() => void run(() => bridge.onSkillAddSave(name, desc))}>
          新建</button>
      </>}>
        <p className="sub jc-modal-sub">{live ? "先登记名称与说明，启用与首跑另行审批。"
          : "技能只留本机，不保存到后端。"}</p>
        <label>名称 *</label>
        <input aria-label="名称" type="text" value={name}
          placeholder="例如：查订单技能"
          onChange={(e) => setName(e.target.value)} />
        <label>说明</label>
        <textarea aria-label="说明" rows={3} value={desc}
          placeholder="这个技能能做什么"
          onChange={(e) => setDesc(e.target.value)} />
      </ModalShell>
    );
  }
  if (modal.kind === "skill-enable-confirm") {
    return (
      <ModalShell title={"确认启用" + modal.riskLabel + "技能"} err={err}
        acts={<>
          {cancel}
          <button className="btn-p ic-danger" disabled={busy}
            onClick={() => void run(() => bridge.onSkillEnableConfirm(modal.id))}>
            我确认，启用</button>
        </>}>
        <div className="jc-detail-rows">
          <div className="jc-detail-row"><span>技能</span>
            <b>{modal.name}</b></div>
          <div className="jc-detail-row"><span>风险</span>
            <b>{modal.riskLabel}</b></div>
          <div className="jc-detail-row"><span>首跑</span>
            <b>确认后启用；脚本首跑仍须你批准。</b></div>
        </div>
      </ModalShell>
    );
  }
  if (modal.kind === "tool-enable-confirm") {
    return (
      <ModalShell title="确认启用 C 档工具" err={err} acts={<>
        {cancel}
        <button className="btn-p ic-danger" disabled={busy}
          onClick={() => void run(() => bridge.onToolEnableConfirm(modal.id))}>
          我确认，启用</button>
      </>}>
        <div className="jc-detail-rows">
          <div className="jc-detail-row"><span>工具</span>
            <b>{modal.name}</b></div>
          <div className="jc-detail-row"><span>风险</span>
            <b>可操控电脑或看屏幕。确认后下一句话生效。</b></div>
        </div>
      </ModalShell>
    );
  }
  if (modal.kind === "mcp-delete") {
    return (
      <ModalShell title="删除 MCP 服务" err={err} acts={<>
        {cancel}
        <button className="btn-p ic-danger" disabled={busy}
          onClick={() => void run(() => bridge.onMcpDeleteConfirm(modal.name))}>
          确认删除</button>
      </>}>
        <p className="sub jc-modal-sub">确定删除「{modal.name}」？员工将立即不能再用它的工具。</p>
      </ModalShell>
    );
  }
  // mcp-add and mcp-edit share one form (ninth batch C): edit prefills
  // from the server row and saves via PATCH /v1/mcp/servers/{name}
  // through the host bridge; the name is the backend key, read-only.
  const mcpSpaces = modal.kind === "mcp-add" || modal.kind === "mcp-edit"
    ? modal.spaces : [];
  return (
    <ModalShell title={editing ? "编辑 MCP 服务" : "添加 MCP 服务"}
      err={err} acts={<>
      {cancel}
      <button className="btn-p" disabled={busy} onClick={() => void run(() => editing
        ? bridge.onMcpEditSave(editing.name,
            { transport, command, url, spaceId })
        : bridge.onMcpAddSave({ name, transport, command, url, spaceId }))}>
        {editing ? "保存" : "添加"}</button>
    </>}>
      <p className="sub jc-modal-sub">{live
        ? "密钥不在此填写（走保险库/后端配置）。未绑空间的服务只有你能用。"
        : "服务只留本机。密钥不在此填写（走保险库/后端配置）。"}</p>
      <label>名称{editing ? "（不可改）" : " *"}</label>
      <input type="text" value={name} readOnly={!!editing}
        placeholder="例如：本地文件服务"
        aria-label={editing ? "名称（不可改）" : "名称"}
        onChange={(e) => setName(e.target.value)} />
      {editing
        ? <p className="sub jc-modal-sub">名称是后端标识，不能修改。</p> : null}
      <label>方式</label>
      <FormSelect value={transport} onValueChange={(v) => setTransport(v)} aria-label="传输方式">
        <option value="stdio">本机命令</option>
        <option value="http">网络地址</option>
      </FormSelect>
      {transport === "stdio" ? (<>
        <label>命令（本机方式）*</label>
        <input aria-label="命令（本机方式）" type="text" value={command}
          placeholder="例如：npx -y local-files"
          onChange={(e) => setCommand(e.target.value)} />
      </>) : (<>
        <label>地址（网络方式）*</label>
        <input aria-label="地址（网络方式）" type="text" value={url}
          placeholder="例如：https://example.com/mcp"
          onChange={(e) => setUrl(e.target.value)} />
      </>)}
      {mcpSpaces.length ? (<>
        <label>绑定空间（可选）</label>
        <FormSelect value={spaceId} onValueChange={(v) => setSpaceId(v)} searchable aria-label="绑定空间">
          <option value="">不绑空间（只有你能用）</option>
          {mcpSpaces.map((s) => (
            <option key={s.spaceId} value={s.spaceId}>{s.name}</option>))}
        </FormSelect>
      </>) : null}
    </ModalShell>
  );
}

export function mountSkillsModal(el: HTMLElement, modal: SkillsModal,
  live: boolean, bridge: SkillsBridge) {
  const root = createRoot(el);
  root.render(<SkillsModalView modal={modal} live={live} bridge={bridge} />);
  return () => root.unmount();
}
