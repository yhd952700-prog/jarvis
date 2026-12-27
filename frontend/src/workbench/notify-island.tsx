// Notification island: panel + bell + transient toast cards.
// Rendering adapted from OpenMausBot inbox / Paperclip notifications
// shape (Apache-2.0 a6a2b8b4 / MIT 76e93e69): unread first-class,
// ack/delete per item, empty state is honest. Refresh is NOT owned
// here: the host subscribes once to the single live-updates layer
// (Paperclip LiveUpdates, batch 2A) and re-renders this snapshot; this
// island opens no SSE, WebSocket or poll loop of its own.
// Backend contract (existing adapter channel): GET /v1/a2a/notifications,
// POST .../{id}/ack, POST .../ack-all, DELETE .../{id}; push/voice/ocr
// status foot via pushStatus/voiceStatus/ocrStatus/voiceprintStatus
// (multimodal health surface incl. wake word from the voiceStatus
// payload and voiceprint enrollment: host precomputes honest tier
// labels, island only renders).
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import { BellIcon } from "./icons";

export interface NotifyItem {
  id: string; kindLabel: string; title: string; body: string;
  timeLabel: string; acked: boolean;
}
export interface NotifyFoot {
  live: boolean;
  push: { err: boolean; enabled: boolean; subscriptionsHere: number } | null;
  voice: { err: boolean; sttLabel: string; ttsLabel: string;
    wakeLabel: string; voiceprintLabel: string;
    duplexLabel?: string; interruptLabel?: string } | null;
  localModel?: { err: boolean; label: string } | null;
  ocr: { err: boolean; label: string; privacyLabel?: string } | null;
}
export interface NotifySnapshot {
  live: boolean;
  items: NotifyItem[];
  unread: number;
  foot: NotifyFoot;
}
export interface NotifyToast {
  id: string; title: string; body: string;
  avatarSrc: string; avatarAlt: string;
  // Sender's real status at toast time (host statusOf); absent
  // means no employee state to show, mascot stays still.
  status?: string;
  actionLabel: string; secondaryLabel: string; alert: boolean;
}
export interface NotifyBridge {
  onClose(): void;
  onAck(id: string): void;
  onAckAll(): void;
  onDelete(id: string): void;
  onPushToggle(): void;
  onPushSubscribe(): void;
  onPushTest(): void;
  onSpeak(): void;
  onBell(): void;
  onToastAction(id: string): void;
  onToastSecondary(id: string): void;
  onToastClose(id: string): void;
}

export function NotifyBellView({ unread, bridge }: { unread: number; bridge: NotifyBridge }) {
  return (
    <button className="jc-bell" type="button" aria-label="通知" title="通知"
      onClick={(e) => { e.stopPropagation(); bridge.onBell(); }}>
      <BellIcon /><span className="foot-lb">通知</span>
      <span className={"bdg" + (unread > 0 ? " on" : "")}>{unread > 99 ? "99+" : String(unread)}</span>
    </button>
  );
}

function Foot({ foot, bridge }: { foot: NotifyFoot; bridge: NotifyBridge }) {
  if (!foot.live) return null;
  const anyOk = (foot.push && !foot.push.err) || (foot.voice && !foot.voice.err)
    || (foot.localModel && !foot.localModel.err) || (foot.ocr && !foot.ocr.err);
  if (!anyOk) return (
    <div className="jc-nfoot">后端还没连上，推送、语音、本地小模型和拍照识字的状态连上后显示。</div>
  );
  return (
    <div className="jc-nfoot">
      {foot.push && !foot.push.err ? (
        <>
          浏览器推送：{foot.push.enabled ? "已开启" : "未开启"}，本机订阅 {foot.push.subscriptionsHere} 个。
          <div className="row2">
            <button type="button" onClick={() => bridge.onPushToggle()}>
              {foot.push.enabled ? "关闭推送" : "开启推送"}</button>
            <button type="button" onClick={() => bridge.onPushSubscribe()}>订阅通知</button>
            <button type="button" onClick={() => bridge.onPushTest()}>发测试推送</button>
          </div>
        </>
      ) : "浏览器推送状态读取中…"}
      {foot.voice && !foot.voice.err ? (
        <>
          <div className="jc-nvoice">
            语音输入：{foot.voice.sttLabel}
            <br />
            语音朗读：{foot.voice.ttsLabel}
            <br />
            唤醒词：{foot.voice.wakeLabel}
            <br />
            声纹认人：{foot.voice.voiceprintLabel}
            {foot.voice.duplexLabel ? <><br />全双工打断：{foot.voice.duplexLabel}</> : null}
            {foot.voice.interruptLabel ? <><br />插话打断：{foot.voice.interruptLabel}</> : null}
          </div>
          <div className="row2">
            <button type="button" onClick={() => bridge.onSpeak()}>试听语音</button>
          </div>
        </>
      ) : <div className="jc-nvoice">{foot.voice ? "语音状态读取失败（后端未返回）" : "语音状态读取中…"}</div>}
      {foot.localModel && !foot.localModel.err ? (
        <div className="jc-nvoice">本地小模型：{foot.localModel.label}</div>
      ) : foot.localModel ? <div className="jc-nvoice">本地模型状态读取失败（后端未返回）</div> : null}
      {foot.ocr && !foot.ocr.err ? (
        <div className="jc-nvoice">
          拍照识字：{foot.ocr.label}
          <br />
          屏幕隐私区：{foot.ocr.privacyLabel}
        </div>
      ) : <div className="jc-nvoice">{foot.ocr ? "拍照识字状态读取失败（后端未返回）" : "拍照识字状态读取中…"}</div>}
    </div>
  );
}

export function NotifyPanelView({ snap, bridge }: { snap: NotifySnapshot; bridge: NotifyBridge }) {
  return (
    <>
      <div className="hd">
        <h3>通知</h3><span className="sp" />
        {snap.unread > 0 && (
          <button type="button" onClick={() => bridge.onAckAll()}>全部已读</button>
        )}
        <button type="button" aria-label="关闭通知中心" onClick={() => bridge.onClose()}>×</button>
      </div>
      {snap.items.length === 0
        ? (<div className="jc-nempty" data-jc-state="empty">
            <span className="jc-nempty-ico" aria-hidden="true"><BellIcon /></span>
            <span>暂无通知</span>
            <small>待审批、任务结果和提醒会出现在这里</small>
          </div>)
        : snap.items.map((n) => (
          <div className={"jc-nitem" + (n.acked ? "" : " unread")} key={n.id}>
            <span className="kind">{n.kindLabel}</span><b>{n.title}</b>
            {n.body && <p>{n.body}</p>}
            <div className="tm">{n.timeLabel}</div>
            <div className="acts">
              {!n.acked && <button type="button" aria-label={"标为已读：" + n.title} onClick={() => bridge.onAck(n.id)}>已读</button>}
              <button type="button" aria-label={"删除通知：" + n.title} onClick={() => bridge.onDelete(n.id)}>删除</button>
            </div>
          </div>
        ))}
      <Foot foot={snap.foot} bridge={bridge} />
    </>
  );
}

export function NotifyToastsView({ toasts, bridge }: { toasts: NotifyToast[]; bridge: NotifyBridge }) {
  return (
    <>
      {toasts.map((t) => (
        <div className="notify-card" key={t.id} role={t.alert ? "alert" : undefined}>
          {t.avatarSrc && (
            <span className={"face av-anim-" + (t.status || "idle")}>
              <img src={t.avatarSrc} alt={t.avatarAlt} />
            </span>)}
          <div>
            <b>{t.title}</b>
            {t.body && <p>{t.body}</p>}
            {t.actionLabel && (
              <button className="nbtn" type="button" onClick={() => bridge.onToastAction(t.id)}>
                {t.actionLabel}</button>
            )}
            {t.secondaryLabel && (
              <button className="nbtn nbtn-ghost" type="button"
                onClick={() => bridge.onToastSecondary(t.id)}>{t.secondaryLabel}</button>
            )}
          </div>
          <button className="nx" type="button" aria-label="关闭通知"
            onClick={() => bridge.onToastClose(t.id)}>×</button>
        </div>
      ))}
    </>
  );
}

const roots = new Map<string, Root>();
function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) { try { root.unmount(); } catch { /* gone */ } roots.delete(id); root = undefined; }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(node);
  return true;
}

export function mountNotifyIsland(bridge: NotifyBridge) {
  return {
    renderPanel(id: string, snap: NotifySnapshot) {
      return renderInto(id, <NotifyPanelView snap={snap} bridge={bridge} />);
    },
    renderBell(id: string, unread: number) {
      return renderInto(id, <NotifyBellView unread={unread} bridge={bridge} />);
    },
    renderToasts(id: string, toasts: NotifyToast[]) {
      return renderInto(id, <NotifyToastsView toasts={toasts} bridge={bridge} />);
    },
  };
}
