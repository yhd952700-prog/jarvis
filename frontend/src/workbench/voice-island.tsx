// Voice island (mic button + listening bar). Seventh frontend-fusion
// batch A: replaces module 13's voice-bar and mic-button
// HTML-string rendering in the host author source. Morphology preserved
// (.jc-mic / .voice-bar / .voice-wave in the single ui2 stylesheet).
// The host stays the single authority for recording state, the real
// recorder stream and transcription through the existing single
// adapter channel; this island only renders a
// structured snapshot (which input is recording, elapsed seconds
// derived by the host from the real recording start time, and the
// host-computed STT availability tier from /v1/voice/status) and emits
// the toggle intent. No transport, no timer, no business state here:
// listening is shown only while the host reports a live recording,
// and the mic never presents as ready when STT is not connected or
// its model is not downloaded yet (honest tier in label + styling).
import React from "react";
import { createRoot, type Root } from "react-dom/client";

export type SttTier = "ready" | "model_pending" | "unavailable" | "unknown";
export interface VoiceSnapshot {
  recordingInputId: string | null;
  elapsedSec: number;
  sttTier: SttTier;
  sttLabel: string;
}
export interface VoiceBridge {
  onToggle(inputId: string): void;
}

export function MicView({ inputId, snap, bridge }: {
  inputId: string; snap: VoiceSnapshot; bridge: VoiceBridge;
}) {
  const rec = snap.recordingInputId === inputId;
  const off = !rec && snap.sttTier === "unavailable";
  const pending = !rec && snap.sttTier === "model_pending";
  const unknown = !rec && snap.sttTier === "unknown";
  const label = rec ? "停止语音输入"
    : off ? "语音输入未接通：" + snap.sttLabel
    : pending ? "语音输入（模型未下载，首次使用需联网下载一次）"
    : unknown ? "语音输入（状态读取中）"
    : "语音输入";
  return (
    <button type="button"
      className={"jc-mic" + (rec ? " rec" : off ? " off" : pending ? " pending" : "")}
      aria-label={label} title={label} aria-pressed={rec}
      aria-disabled={off || undefined} data-stt-tier={snap.sttTier}
      onClick={() => bridge.onToggle(inputId)}>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
        strokeWidth="1.9" strokeLinecap="round">
        <rect x="9" y="3" width="6" height="11" rx="3" />
        <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
      </svg>
    </button>
  );
}

export function VoiceBarView({ snap }: { snap: VoiceSnapshot }) {
  const sec = Math.max(0, Math.floor(snap.elapsedSec));
  const time = Math.floor(sec / 60) + ":" + String(sec % 60).padStart(2, "0");
  return (
    <div className="voice-bar" role="status" aria-live="polite">
      <span className="voice-wave" aria-hidden="true">
        <i /><i /><i /><i /><i />
      </span>
      <span>聆听中…再点麦克风停止</span>
      <span className="voice-time">{time}</span>
    </div>
  );
}

const roots = new Map<HTMLElement, Root>();
function renderInto(el: HTMLElement | null, node: React.ReactNode) {
  if (!el) return false;
  let root = roots.get(el);
  if (root && !el.firstChild && node !== null) {
    try { root.unmount(); } catch { /* gone */ }
    roots.delete(el); root = undefined;
  }
  if (!root) {
    root = createRoot(el);
    roots.set(el, root);
  }
  root.render(node);
  return true;
}

export function mountVoiceIsland(bridge: VoiceBridge) {
  return {
    renderMic(el: HTMLElement | null, inputId: string, snap: VoiceSnapshot) {
      return renderInto(el, <MicView inputId={inputId} snap={snap} bridge={bridge} />);
    },
    renderBar(el: HTMLElement | null, snap: VoiceSnapshot | null) {
      return renderInto(el, snap ? <VoiceBarView snap={snap} /> : null);
    },
  };
}
