// JARVIS chat-channels island (Hughes 2026-12-30 11:40 five pages).
// True wiring: rows come from GET /v1/channels (single authority
// src/ai/channels.py via gateway router); enable/disable(=pause) and
// whitelist add/remove call the same backend. No hard-coded rows, no
// fake connected state: not_connected/configured/ready are shown as
// the backend reports them, enable refusal (409) is surfaced, never
// swallowed. Reply rules (backend-enforced in deliver_inbound +
// chat_reply.handle_external): incoming messages are visible to
// Hughes in the inbox, auto-reply only by his rules, beyond the
// rules hold and ask him (超规则停问), pausable via disable.
import React, { useCallback, useEffect, useState } from "react";
import { renderInto } from "./islands";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { FivePageShell } from "./five-pages-shell";
import { COPY } from "./copy";

export interface ChannelItem {
  name: string; display_name: string; note: string;
  wired: boolean; configured: boolean; enabled: boolean;
  switch_on: boolean; whitelist_count: number; whitelist: string[];
  status: string; setup_steps: string[];
}

type Phase = "loading" | "ready" | "error" | "offline";

async function api(path: string, init?: RequestInit): Promise<any> {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let msg = "HTTP " + res.status;
    try {
      const body = await res.json();
      msg = body?.detail?.message || body?.detail || msg;
    } catch { /* keep status */ }
    throw new Error(String(msg));
  }
  return res.status === 204 ? null : res.json();
}

const STATUS_ZH: Record<string, string> = {
  ready: "已接通，可收发",
  configured: "凭证已配，还没开",
  not_connected: COPY.unconnected,
};

function ChannelsPage() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [channels, setChannels] = useState<ChannelItem[]>([]);
  const [err, setErr] = useState("");
  const [member, setMember] = useState<Record<string, string>>({});

  const load = useCallback(async () => {
    setPhase("loading"); setErr("");
    try {
      const data = await api("/v1/channels");
      setChannels(Array.isArray(data.channels) ? data.channels : []);
      setPhase("ready");
    } catch (e) {
      setPhase(String(e).includes("404") || String(e).includes("401")
        ? "offline" : "error");
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function act(fn: () => Promise<void>) {
    setErr("");
    try { await fn(); await load(); }
    catch (e) { setErr(String(e instanceof Error ? e.message : e)); }
  }

  if (phase === "loading") {
    return <LoadingSkeleton label="正在读取聊天渠道" rows={4} />;
  }
  if (phase === "offline") {
    return <EmptyState variant="page" title="未连接后端"
      text="连接真后端后，这里显示每个渠道的真实状态；没连上绝不假装已连接。"
      actionLabel="重试" onAction={load} />;
  }
  if (phase === "error") {
    return <ErrorRetry variant="page" title="聊天渠道没打开"
      text="读取失败，没有显示假数据。" onRetry={load} />;
  }
  return (
    <div className="jc-channels-page">
      <p className="sub">
        进来的消息你都看得见；自动回复只按你的规则回，
        超规则就停下来问你、绝不自作主张发；每个渠道随时可暂停。
      </p>
      {err && <p className="jc-modal-err" role="alert">{err}</p>}
      {channels.length === 0 ? (
        <EmptyState title="还没有渠道"
          text="后端没有返回任何渠道，不编造列表。" />
      ) : (
        <ul className="jc-channels-list">
          {channels.map((ch) => (
            <li key={ch.name} className="jc-channels-row">
              <b>{ch.display_name || ch.name}</b>
              <span className="chip">
                {STATUS_ZH[ch.status] || ch.status}</span>
              <p className="sub">{ch.note}</p>
              {!ch.wired && (
                <p className="sub">这个渠道还没接入，不能开。</p>)}
              {ch.wired && !ch.configured && ch.setup_steps.length > 0 && (
                <ol className="jc-channels-steps">
                  {ch.setup_steps.map((s, i) => <li key={i}>{s}</li>)}
                </ol>)}
              {ch.wired && (
                <>
                  <p className="sub">
                    白名单 {ch.whitelist_count} 人
                    {ch.whitelist.length
                      ? "：" + ch.whitelist.join("、") : "（空的开不起来）"}
                  </p>
                  <input type="text" aria-label={ch.display_name + "白名单账号"}
                    placeholder="加一个白名单账号"
                    value={member[ch.name] || ""}
                    onChange={(e) => setMember(
                      { ...member, [ch.name]: e.target.value })} />
                  <button type="button" className="chip"
                    disabled={!(member[ch.name] || "").trim()}
                    onClick={() => act(async () => {
                      await api("/v1/channels/" + ch.name + "/whitelist", {
                        method: "POST",
                        body: JSON.stringify(
                          { sender_id: (member[ch.name] || "").trim() }),
                      });
                      setMember({ ...member, [ch.name]: "" });
                    })}>加进白名单</button>
                  {ch.whitelist.map((m) => (
                    <button key={m} type="button" className="chip"
                      aria-label={"移出白名单 " + m}
                      onClick={() => act(async () => {
                        await api(
                          "/v1/channels/" + ch.name + "/whitelist/remove", {
                            method: "POST",
                            body: JSON.stringify({ sender_id: m }),
                          });
                      })}>移出 {m}</button>
                  ))}
                  {ch.enabled || ch.switch_on ? (
                    <button type="button" className="btn-g"
                      onClick={() => act(async () => {
                        await api("/v1/channels/" + ch.name + "/disable",
                          { method: "POST" });
                      })}>暂停这个渠道</button>
                  ) : (
                    <button type="button" className="btn-p"
                      onClick={() => act(async () => {
                        await api("/v1/channels/" + ch.name + "/enable",
                          { method: "POST" });
                      })}>开启</button>
                  )}
                </>)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function mountChannelsIsland(id: string): boolean {
  return renderInto(id, <FivePageShell page="channels" title="聊天渠道" note="进来的消息你都看得见，自动回复只按你的规则。"><ChannelsPage /></FivePageShell>);
}
