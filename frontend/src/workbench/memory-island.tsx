// JARVIS memory/knowledge island (Hughes 2026-12-30 11:40 fifth
// page; 11:55 preview rejected as menu-photo-not-dish). True wiring:
// every row comes from GET /v1/memory/entries, search is the backend
// q filter, add/edit/delete call POST/PATCH/DELETE on the same
// single authority (account_memory.py). No hard-coded rows, no
// pinned counts, no toast-only buttons: a failed call keeps the row
// and shows the error. Unconnected backend is labelled honestly.
import React, { useCallback, useEffect, useState } from "react";
import { renderInto } from "./islands";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { FivePageShell } from "./five-pages-shell";

export interface MemoryEntry {
  id: string; text: string; source: string; tags: string[];
  created_at: string; account_id?: string;
}

type Phase = "loading" | "ready" | "error" | "offline";

async function api(path: string, init?: RequestInit): Promise<any> {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return res.status === 204 ? null : res.json();
}

function MemoryPage() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [entries, setEntries] = useState<MemoryEntry[]>([]);
  const [q, setQ] = useState("");
  const [draft, setDraft] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [editText, setEditText] = useState("");
  const [confirmDel, setConfirmDel] = useState<string | null>(null);
  const [err, setErr] = useState("");

  const load = useCallback(async (query: string) => {
    setPhase("loading"); setErr("");
    try {
      const data = await api("/v1/memory/entries?limit=100&q="
        + encodeURIComponent(query));
      setEntries(Array.isArray(data.entries) ? data.entries : []);
      setPhase("ready");
    } catch (e) {
      setPhase(String(e).includes("404") || String(e).includes("401")
        ? "offline" : "error");
    }
  }, []);

  useEffect(() => { load(""); }, [load]);

  async function act(fn: () => Promise<void>) {
    setErr("");
    try { await fn(); await load(q); }
    catch (e) { setErr("没保存上：" + String(e) + "，请重试。"); }
  }

  if (phase === "loading") {
    return <LoadingSkeleton label="正在读取贾维斯记住的事" rows={4} />;
  }
  if (phase === "offline") {
    return <EmptyState variant="page" title="未连接后端"
      text="连接真后端后，这里显示贾维斯真正记住你的事，可改可删。"
      actionLabel="重试" onAction={() => load(q)} />;
  }
  if (phase === "error") {
    return <ErrorRetry variant="page" title="记忆没打开"
      text="读取失败，没有显示假数据。" onRetry={() => load(q)} />;
  }
  return (
    <div className="jc-memory-page">
      <div className="jc-memory-bar">
        <input type="search" value={q} aria-label="搜索记忆"
          placeholder="搜索记住的事"
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") load(q); }} />
        <button type="button" className="chip" onClick={() => load(q)}>
          搜索</button>
      </div>
      {err && <p className="jc-modal-err" role="alert">{err}</p>}
      {entries.length === 0 ? (
        <EmptyState title="还没有记住的事"
          text="在下面写一条，贾维斯就记住了；记错了随时改、随时删。" />
      ) : (
        <ul className="jc-memory-list">
          {entries.map((en) => (
            <li key={en.id} className="jc-memory-row">
              {editing === en.id ? (
                <>
                  <textarea value={editText} aria-label="改这条记忆"
                    onChange={(e) => setEditText(e.target.value)} />
                  <button type="button" className="btn-p" onClick={() =>
                    act(async () => {
                      await api("/v1/memory/entries/" + en.id, {
                        method: "PATCH",
                        body: JSON.stringify({ text: editText }),
                      });
                      setEditing(null);
                    })}>保存</button>
                  <button type="button" className="btn-g"
                    onClick={() => setEditing(null)}>取消</button>
                </>
              ) : (
                <>
                  <p className="jc-memory-text">{en.text}</p>
                  <small>{en.source || "手动记的"} · {en.created_at}
                    {en.tags.length ? " · " + en.tags.join("、") : ""}</small>
                  <button type="button" className="chip" onClick={() => {
                    setEditing(en.id); setEditText(en.text);
                  }}>改</button>
                  {confirmDel === en.id ? (
                    <button type="button" className="chip" onClick={() =>
                      act(async () => {
                        await api("/v1/memory/entries/" + en.id,
                          { method: "DELETE" });
                        setConfirmDel(null);
                      })}>确认删掉</button>
                  ) : (
                    <button type="button" className="chip"
                      onClick={() => setConfirmDel(en.id)}>删</button>
                  )}
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      <div className="jc-memory-add">
        <textarea value={draft} aria-label="新记一条"
          placeholder="让贾维斯记住一件事"
          onChange={(e) => setDraft(e.target.value)} />
        <button type="button" className="btn-p" disabled={!draft.trim()}
          onClick={() => act(async () => {
            await api("/v1/memory/entries", {
              method: "POST",
              body: JSON.stringify({ text: draft.trim(), source: "记忆页" }),
            });
            setDraft("");
          })}>记住</button>
      </div>
    </div>
  );
}

export function mountMemoryIsland(id: string): boolean {
  return renderInto(id, <FivePageShell page="memory" title="记忆·知识" note="贾维斯真正记住你的事，可改可删；记错了随时纠正。"><MemoryPage /></FivePageShell>);
}
