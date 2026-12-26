// Unified state components — sole authority for loading skeleton /
// empty / error-retry / offline banner surfaces across all islands.
//
// Form follows the mature open-source patterns instead of hand-rolled
// per-island markup (不要自研先): shadcn/ui Skeleton + Alert and
// Radix Toast/Alert semantics (both MIT; shadcn/ui is copy-in source,
// Radix primitives are MIT — no new dependency is added, the pattern
// is adopted into the existing single ui2 stylesheet, morphology and
// class names of the host are preserved). Empty-state follows the
// host's existing V-9 template (title + one line + one action).
//
// Notification stays on its single existing channel (notify-island
// panel/toasts + host toast); this file creates no second toast or
// notification channel. Retry always calls the one bridge callback
// the host already owns for that surface — no new fetch/poll/SSE here.
// Offline judgement is owned solely by the host JarvisPwa module
// (fe-suggest2-c); this file subscribes, never reads the flag itself.
import React, { useEffect, useRef, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { flushSync } from "react-dom";

/** shadcn Skeleton form: pulsing bars, aria-hidden; the honest
 * loading label stays visible + role=status for screen readers. */
/** Skeleton bars only appear after this delay (beauty4 batch2,
 * beauty3 C-2): a load that finishes sooner never flashes bars.
 * The honest label + aria-busy are present from the first frame. */
export const SKELETON_DELAY_MS = 400;

export function LoadingSkeleton({ label, rows = 3, className }: {
  label: string; rows?: number; className?: string;
}) {
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const id = window.setTimeout(() => setShown(true), SKELETON_DELAY_MS);
    return () => window.clearTimeout(id);
  }, []);
  return (
    <div className={"jc-state-loading" + (className ? " " + className : "")}
      role="status" aria-label={label} aria-busy="true"
      data-jc-state="loading">
      <p className="sub jc-state-loading-label">{label}</p>
      {shown && (
        <div className="jc-skeleton" aria-hidden="true"
          data-jc-skeleton-delay={SKELETON_DELAY_MS}>
          {Array.from({ length: rows }, (_, i) => (
            <span key={i} className="jc-skeleton-bar"
              style={{ width: i === rows - 1 ? "55%" : "100%" }} />
          ))}
        </div>
      )}
    </div>
  );
}

/** Empty state. variant=page keeps the host .empty-state morphology
 * (h3 + p + one primary action); variant=inline keeps the small
 * .sub/.st/.bc-note line morphology of list surfaces. */
export function EmptyState({ title, text, actionLabel, onAction,
  variant = "inline", className, children }: {
  title?: string; text?: string; actionLabel?: string;
  onAction?: () => void; variant?: "page" | "inline";
  className?: string; children?: React.ReactNode;
}) {
  if (variant === "page") {
    return (
      <div className={"empty-state" + (className ? " " + className : "")}
        data-jc-state="empty">
        {title && <h3>{title}</h3>}
        {text && <p>{text}</p>}
        {actionLabel && onAction && (
          <button type="button" className="btn-p" onClick={onAction}>
            {actionLabel}</button>
        )}
        {children}
      </div>
    );
  }
  return (
    <p className={className || "sub"} data-jc-state="empty">
      {title ? <><b>{title}</b>{text ? " " + text : ""}</> : text}
      {children}
      {actionLabel && onAction && (
        <> <button type="button" className="chip" onClick={onAction}>
          {actionLabel}</button></>
      )}
    </p>
  );
}

/** Error + retry (shadcn Alert form: role=alert, one action).
 * variant=page for whole-surface failure, inline for list rows.
 * onRetry is the host's existing single retry channel for the
 * surface; this component never fetches on its own. */
export function ErrorRetry({ title, text, onRetry, retryLabel = "重试",
  variant = "inline", className, buttonClassName }: {
  title?: string; text: string;
  onRetry?: () => void | Promise<void>;
  retryLabel?: string; variant?: "page" | "inline" | "card";
  className?: string; buttonClassName?: string;
}) {
  // Retry in flight: button disabled + aria-busy, no double-fire
  // (beauty4 batch2). Sync callbacks settle on the next microtask.
  const [retrying, setRetrying] = useState(false);
  const fire = () => {
    if (!onRetry || retrying) return;
    setRetrying(true);
    Promise.resolve()
      .then(() => onRetry())
      .catch(() => { /* host surface owns the failure message */ })
      .finally(() => setRetrying(false));
  };
  const btn = onRetry && (
    <button type="button" className={buttonClassName || "chip"}
      disabled={retrying} aria-busy={retrying || undefined}
      title={retrying ? "重试中，请稍候" : undefined}
      onClick={fire}>{retrying ? "重试中…" : retryLabel}</button>
  );
  if (variant === "page") {
    return (
      <div className={"empty-state" + (className ? " " + className : "")}
        role="alert" data-jc-state="error">
        {title && <h3>{title}</h3>}
        <p>{text}</p>
        {onRetry && (
          <button type="button" className={buttonClassName || "btn-p"}
            disabled={retrying} aria-busy={retrying || undefined}
            title={retrying ? "重试中，请稍候" : undefined}
            onClick={fire}>{retrying ? "重试中…" : retryLabel}</button>
        )}
      </div>
    );
  }
  if (variant === "card") {
    return (
      <div className={className || "card"} role="alert" data-jc-state="error">
        {title && <b>{title}</b>}
        <p>{text}</p>
        {btn}
      </div>
    );
  }
  return (
    <p className={className || "sub"} role="alert" data-jc-state="error">
      {title ? title + "：" : ""}{text}{btn ? <>{" "}{btn}</> : null}
    </p>
  );
}

/** Single reason copy for not-connected disabled keys (beauty4
 * batch2, audit A13): a disabled key always says why. */
export const NOT_CONNECTED_REASON = "未连接后端，连接后可用";

/** Not-connected state: same morphology as EmptyState inline/page,
 * but data-jc-state="offline" so empty vs offline stay distinct
 * for guards, styling (warm tint) and screen readers. */
export function NotConnectedState({ title = "", text,
  actionLabel, onAction, variant = "inline", className }: {
  title?: string; text: string; actionLabel?: string;
  onAction?: () => void; variant?: "page" | "inline";
  className?: string;
}) {
  if (variant === "page") {
    return (
      <div className={"empty-state jc-state--offline"
        + (className ? " " + className : "")} data-jc-state="offline">
        <h3>{title || "连接后可用"}</h3>
        <p>{text}</p>
        {actionLabel && onAction && (
          <button type="button" className="btn-p" onClick={onAction}>
            {actionLabel}</button>
        )}
      </div>
    );
  }
  return (
    <p className={className || "sub"} data-jc-state="offline">
      {title ? <b>{title}</b> : null}{text ? (title ? " " : "") + text : ""}
      {actionLabel && onAction && (
        <> <button type="button" className="chip" onClick={onAction}>
          {actionLabel}</button></>
      )}
    </p>
  );
}

/** Verification conclusion line (2026-12-24): one-line projection of
 * GET /v1/tasks/{id} verification {state,label,sentence,basis_counts}
 * computed by the backend task_ledger single authority. The island
 * never derives a verdict itself: no field => renders nothing, so an
 * unconnected / old-backend surface shows no fabricated conclusion.
 * basis_counts stays expandable (and in title) for the owner check. */
export interface VerificationSnap {
  state: string; label: string; sentence: string; basisText?: string;
}
export function VerificationLine({ snap }: {
  snap?: VerificationSnap | null;
}) {
  if (!snap || !snap.sentence || !snap.label) return null;
  const known = ["verified_pass", "verification_failed",
    "insufficient_evidence", "unverified"].includes(snap.state);
  const state = known ? snap.state : "unverified";
  return (
    <div className={"jc-verify jc-verify-" + state}
      data-verification-state={state}
      title={snap.basisText || snap.sentence}>
      <span className="jc-verify-badge">{snap.label}</span>
      <span className="jc-verify-sentence">{snap.sentence}</span>
      {snap.basisText ? (
        <details className="jc-verify-basis">
          <summary>依据计数</summary>
          <span>{snap.basisText}</span>
        </details>
      ) : null}
    </div>
  );
}

/** Real online status from the host JarvisPwa single authority
 * (isOnline + onChange subscription). No own flag read, no own
 * online/offline listeners, no polling. */
export function useOnlineStatus(): boolean {
  const pwa = () => (window as any).JarvisPwa;
  const [online, setOnline] = useState(
    () => !pwa() || pwa().isOnline());
  useEffect(() => {
    if (!pwa()) return;
    setOnline(pwa().isOnline());
    pwa().onChange((v: boolean) => setOnline(v));
  }, []);
  return online;
}

export interface LiveBannerBridge {
  /** The host's single reconnect channel (liveBoot). */
  onRetry(): void;
  /** Direct route to the Connect Models page (no-model banner). */
  onGoModels(): void;
}
interface BannerSnap { cls: string; text: string; retry: boolean; action?: string; }

/** Offline banner + host connection banner, one surface: renders
 * into the existing #liveBanner element keeping its morphology
 * (dot + text + retry, .on/.ok/.bad classes). While offline the
 * offline message wins; on reconnect it calls the host's single
 * onRetry channel once. Host liveBanner(cls,text,retry) calls are
 * forwarded here — there is no second banner. */
export function LiveBannerView({ snap, bridge, hostEl }: {
  snap: BannerSnap; bridge: LiveBannerBridge; hostEl: HTMLElement;
}) {
  const online = useOnlineStatus();
  const wasOffline = useRef(!online);
  useEffect(() => {
    if (!online) { wasOffline.current = true; return; }
    if (wasOffline.current) {
      wasOffline.current = false;
      bridge.onRetry();
    }
  }, [online, bridge]);
  const shown: BannerSnap = !online
    ? {
        cls: "bad", retry: true,
        text: "当前离线：未能连接后端，不显示假数据；恢复网络后自动重新连接。",
      }
    : snap;
  useEffect(() => {
    hostEl.className = shown.text ? "on " + shown.cls : "";
    hostEl.dataset.jcState = !online ? "offline" : shown.text ? "banner" : "";
    // 双横幅叠放：健康/安装横幅在上时本横幅按其实测高度下移，
    // 手机换行变高也不重叠（第八批 110）。
    const place = () => {
      const pwa = document.getElementById("pwaBanner");
      hostEl.style.top = pwa && pwa.classList.contains("on")
        ? 16 + pwa.offsetHeight + 8 + "px" : "";
    };
    place();
    const pwa = document.getElementById("pwaBanner");
    const mo = pwa ? new MutationObserver(place) : null;
    if (pwa && mo) mo.observe(pwa, { attributes: true, attributeFilter: ["class"] });
    window.addEventListener("resize", place);
    return () => { mo?.disconnect(); window.removeEventListener("resize", place); };
  }, [hostEl, shown.cls, shown.text, online]);
  if (!shown.text) return null;
  return (
    <>
      <span className="dot2" />
      <span id="liveBannerText">{shown.text}</span>
      {shown.retry && (
        <button type="button" onClick={() => bridge.onRetry()}>
          重试连接</button>
      )}
      {shown.action === "models" && (
        <button type="button" onClick={() => bridge.onGoModels()}>
          去连接模型</button>
      )}
    </>
  );
}

const bannerRoots = new Map<string, Root>();
export function mountLiveBanner(id: string, bridge: LiveBannerBridge) {
  const el = document.getElementById(id);
  if (!el) return null;
  let root = bannerRoots.get(id);
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    bannerRoots.set(id, root);
  }
  const r = root;
  return {
    render(cls: string, text: string, retry: boolean, action?: string) {
      // flushSync: banner + online/offline listeners are live before
      // the host continues (same pattern as islands.tsx renderInto).
      flushSync(() => {
        r.render(
          <LiveBannerView snap={{ cls, text, retry, action }} bridge={bridge}
            hostEl={el} />);
      });
    },
  };
}
