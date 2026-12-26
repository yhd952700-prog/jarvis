// Evidence-chain island: conclusion claims with their sources.
//
// Presentation for the deep-research evidence chain (capability
// suggestions v2 item 1): every conclusion carries clickable source
// links back to the original, the verbatim excerpt, fetch time and a
// trust-tier badge; conflicting sources are shown side by side
// (supports vs contradicts) instead of being averaged away; a claim
// that could not be found says so explicitly, and "backend not
// connected yet" is a different, honest state from "searched, not
// found". File-version and screenshot citations open through the
// host bridge (the existing deliverables preview channel).
//
// Data authority stays with the backend evidence ledger via the
// JarvisAdapter single seam (listEvidence, GET /v1/evidence); the
// host normalises snake_case/camelCase into this snapshot. The
// island renders a structured snapshot and emits intents only.
// No HTML-string channel, no component-local style (jc-ev-* classes
// live in the single author stylesheet, mapped onto JARVIS tokens).
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import { EmptyState, ErrorRetry, LoadingSkeleton, NotConnectedState } from "./state-island";

export type EvidenceStatus =
  | "supported" | "conflict" | "not_found" | "unverified";
export type TrustTier =
  | "primary" | "authoritative" | "secondary" | "community" | "unknown";
export type SourceStance = "supports" | "contradicts" | "neutral";
export type SourceKind = "web" | "file" | "screenshot";

export interface EvidenceSource {
  id: string;
  title: string;
  url: string;
  publisher: string;
  excerpt: string;
  fetchedAt: string;
  publishedAt: string;
  trustTier: TrustTier;
  stance: SourceStance;
  kind: SourceKind;
  filePath: string;
  fileVersion: string;
  sha256: string;
  screenshotUrl: string;
}

export interface EvidenceClaim {
  id: string;
  text: string;
  status: EvidenceStatus;
  notFoundReason: string;
  sources: EvidenceSource[];
}

export interface EvidenceSnapshot {
  live: boolean;
  loading: boolean;
  /** 404: evidence API not wired, or current Space not a member. */
  notWired: boolean;
  /** No Space selected: host does not even send the request. */
  noSpace: boolean;
  question: string;
  notFoundReason: string;
  error: string;
  taskTitle: string;
  checkedAt: string;
  claims: EvidenceClaim[];
}

export interface EvidenceBridge {
  onOpenSource: (source: EvidenceSource) => void;
  onViewFile: (source: EvidenceSource) => void;
  onRefresh: () => void;
}

const STATUS_LABEL: Record<EvidenceStatus, string> = {
  supported: "有来源支持",
  conflict: "来源冲突",
  not_found: "查不到",
  unverified: "未核实",
};
const TIER_LABEL: Record<TrustTier, string> = {
  primary: "一手来源",
  authoritative: "权威来源",
  secondary: "二手来源",
  community: "社区来源",
  unknown: "靠不靠谱还没判断",
};
const STANCE_LABEL: Record<SourceStance, string> = {
  supports: "支持",
  contradicts: "反驳",
  neutral: "相关",
};

function fmtTime(v: string): string {
  if (!v) return "";
  const t = Date.parse(v);
  if (Number.isNaN(t)) return v;
  return new Date(t).toLocaleString("zh-CN", { hour12: false });
}

function SourceCard({ source, bridge }: {
  source: EvidenceSource; bridge: EvidenceBridge;
}) {
  const [open, setOpen] = React.useState(false);
  const fetched = fmtTime(source.fetchedAt);
  const published = fmtTime(source.publishedAt);
  return (
    <div className="jc-ev-src" data-stance={source.stance}>
      <div className="jc-ev-src-head">
        <span className={"jc-ev-badge jc-ev-tier-" + source.trustTier}>
          {TIER_LABEL[source.trustTier]}
        </span>
        <span className="jc-ev-badge jc-ev-stance">
          {STANCE_LABEL[source.stance]}
        </span>
        {source.kind === "file" ? (
          <span className="jc-ev-badge">文件版本</span>
        ) : source.kind === "screenshot" ? (
          <span className="jc-ev-badge">截图引用</span>
        ) : null}
      </div>
      {source.url ? (
        <a className="jc-ev-src-title" href={source.url}
          target="_blank" rel="noopener noreferrer"
          onClick={(e) => { e.preventDefault(); bridge.onOpenSource(source); }}>
          {source.title || source.url}
        </a>
      ) : (
        <span className="jc-ev-src-title">{source.title || "未命名来源"}</span>
      )}
      <div className="jc-ev-src-meta">
        {source.publisher ? <span>{source.publisher}</span> : null}
        {published ? <span>发布 {published}</span> : null}
        {fetched ? <span>读取 {fetched}</span> : null}
        {source.filePath ? <span>{source.filePath}</span> : null}
        {source.fileVersion ? <span>版本 {source.fileVersion}</span> : null}
        {source.sha256 ? (
          <span title={source.sha256}>
            文件指纹 {source.sha256.slice(0, 12)}…
          </span>
        ) : null}
      </div>
      {source.excerpt ? (
        <>
          <blockquote className={open ? "jc-ev-excerpt open" : "jc-ev-excerpt"}>
            {source.excerpt}
          </blockquote>
          {source.excerpt.length > 120 ? (
            <button type="button" className="jc-ev-more"
              aria-expanded={open} onClick={() => setOpen(!open)}>
              {open ? "收起原文" : "看原文里的话"}
            </button>
          ) : null}
        </>
      ) : (
        <p className="jc-ev-noexcerpt">没有保存原文里的话，点标题打开原文核对。</p>
      )}
      {source.kind !== "web" && (source.filePath || source.screenshotUrl) ? (
        <button type="button" className="jc-ev-more"
          onClick={() => bridge.onViewFile(source)}>
          {source.kind === "screenshot" ? "查看截图引用" : "查看文件版本"}
        </button>
      ) : null}
    </div>
  );
}

function ClaimCard({ claim, bridge }: {
  claim: EvidenceClaim; bridge: EvidenceBridge;
}) {
  const supports = claim.sources.filter((s) => s.stance === "supports");
  const contradicts = claim.sources.filter((s) => s.stance === "contradicts");
  const neutral = claim.sources.filter((s) => s.stance === "neutral");
  const conflict = claim.status === "conflict"
    || (supports.length > 0 && contradicts.length > 0);
  return (
    <article className="jc-ev-claim" data-status={claim.status}>
      <div className="jc-ev-claim-head">
        <span className={"jc-ev-badge jc-ev-status-" + claim.status}>
          {conflict && claim.status !== "conflict"
            ? STATUS_LABEL.conflict : STATUS_LABEL[claim.status]}
        </span>
        <span className="jc-ev-count">{claim.sources.length} 个来源</span>
      </div>
      <p className="jc-ev-claim-text">{claim.text}</p>
      {claim.status === "not_found" ? (
        <p className="jc-ev-notfound" role="status">
          查不到可靠来源{claim.notFoundReason
            ? "：" + claim.notFoundReason
            : "，这条结论没有来源支撑，不要当已核实使用。"}
        </p>
      ) : null}
      {conflict ? (
        <div className="jc-ev-compare">
          <section aria-label="支持的来源">
            <h5>支持（{supports.length}）</h5>
            {supports.map((s) => (
              <SourceCard key={s.id} source={s} bridge={bridge} />
            ))}
            {!supports.length ? <p className="jc-ev-empty">无</p> : null}
          </section>
          <section aria-label="反驳的来源">
            <h5>反驳（{contradicts.length}）</h5>
            {contradicts.map((s) => (
              <SourceCard key={s.id} source={s} bridge={bridge} />
            ))}
            {!contradicts.length ? <p className="jc-ev-empty">无</p> : null}
          </section>
        </div>
      ) : (
        claim.sources.map((s) => (
          <SourceCard key={s.id} source={s} bridge={bridge} />
        ))
      )}
      {conflict && neutral.length ? (
        <>
          <h5 className="jc-ev-neutral-h">相关来源（{neutral.length}）</h5>
          {neutral.map((s) => (
            <SourceCard key={s.id} source={s} bridge={bridge} />
          ))}
        </>
      ) : null}
      {claim.status !== "not_found" && !claim.sources.length ? (
        <p className="jc-ev-notfound" role="status">
          这条结论还没有挂来源，按未核实看待。
        </p>
      ) : null}
    </article>
  );
}

function EvidenceView({ snap, bridge }: {
  snap: EvidenceSnapshot; bridge: EvidenceBridge;
}) {
  const checked = fmtTime(snap.checkedAt);
  return (
    <section className="bc-sec jc-ev" aria-label="结论证据">
      <h4>结论证据
        <span className="bc-tag">每条结论从哪来，点开能核对</span>
        <span className="bc-tag">
          {snap.question || snap.taskTitle || "当前任务"}
          {checked ? " · 核查于 " + checked : ""}
        </span>
      </h4>
      {!snap.live ? (
        <NotConnectedState className="jc-ev-empty-state"
          text="连接后，这里会列出每条结论的来源和原文里的话；现在没有假证据。" />
      ) : snap.loading ? (
        <LoadingSkeleton label="正在读取证据…" rows={3} />
      ) : snap.noSpace ? (
        <EmptyState className="jc-ev-empty-state" title="未选择空间"
          text="先选择当前空间再看证据；没选时不读取、不显示假证据。"
          actionLabel="重新检查" onAction={bridge.onRefresh} />
      ) : snap.notWired ? (
        <EmptyState className="jc-ev-empty-state" title="证据暂时读不到"
          text="可能是证据功能还没接通，或你不在当前空间里。这不是查不到，结论先按没核实看待。"
          actionLabel="重新检查" onAction={bridge.onRefresh} />
      ) : snap.error ? (
        <ErrorRetry className="jc-ev-empty-state" title="证据读取失败" text={snap.error}
          onRetry={bridge.onRefresh} />
      ) : !snap.claims.length ? (
        <EmptyState className="jc-ev-empty-state" title="查不到证据记录"
          text={snap.notFoundReason
            || "这个任务还没有结论证据：可能还没做深度研究，或研究没找到可靠来源。没有来源的结论不要当已核实使用。"}
          actionLabel="刷新" onAction={bridge.onRefresh} />
      ) : (
        <>
          {snap.claims.map((c) => (
            <ClaimCard key={c.id} claim={c} bridge={bridge} />
          ))}
          <button type="button" className="jc-ev-more"
            onClick={bridge.onRefresh}>刷新证据</button>
        </>
      )}
    </section>
  );
}

const roots = new Map<string, Root>();
export function renderEvidenceIsland(
  id: string, snap: EvidenceSnapshot, bridge: EvidenceBridge,
): boolean {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) {
    try { root.unmount(); } catch { /* already gone */ }
    roots.delete(id); root = undefined;
  }
  if (!root || (root as any)._jcEl !== el) {
    if (root) {
      try { root.unmount(); } catch { /* container replaced */ }
    }
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(<EvidenceView snap={snap} bridge={bridge} />);
  return true;
}
