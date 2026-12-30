// JARVIS tools true-run island (Hughes 2026-12-30 five pages).
// Backend already owns GET /v1/text-tools/catalog +
// POST /v1/text-tools/run/{id} (src/gateway/text_tools_api.py,
// single authority, per-tool example fields in the catalog); the
// five-pages tools surface had no island calling them, so running
// a tool here was a menu photo. This island lists the real
// catalog (live count from the backend, search over the real
// rows), prefills the backend's own example text/options, runs
// for real, and shows the backend result verbatim. 400 (bad
// input) and 503 (library absent) surface honestly:
// 算不了不假装. No hard-coded rows, no pinned counts, no fake
// success. Shape unchanged; host page switch waits for Hughes.
import React, { useCallback, useEffect, useState } from "react";
import { renderInto } from "./islands";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { FivePageShell } from "./five-pages-shell";

export interface TextTool {
  id: string; title: string; library: string; licence: string;
  api_connected: boolean;
  frontend_entry: {
    method: string; endpoint: string; fields: string[];
    text_placeholder: string; example_text: string;
    example_options: Record<string, unknown>;
  };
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

function ToolsRunPage() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [tools, setTools] = useState<TextTool[]>([]);
  const [total, setTotal] = useState(0);
  const [connected, setConnected] = useState(0);
  const [query, setQuery] = useState("");
  const [picked, setPicked] = useState<TextTool | null>(null);
  const [text, setText] = useState("");
  const [options, setOptions] = useState("{}");
  const [result, setResult] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setPhase("loading"); setErr("");
    try {
      const data = await api("/v1/text-tools/catalog");
      const all: TextTool[] = Array.isArray(data.tools) ? data.tools : [];
      setTools(all);
      setTotal(typeof data.total === "number" ? data.total : all.length);
      setConnected(typeof data.api_connected === "number"
        ? data.api_connected
        : all.filter((t) => t.api_connected).length);
      setPhase("ready");
    } catch (e) {
      setPhase(String(e).includes("404") || String(e).includes("401")
        ? "offline" : "error");
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  function pick(tool: TextTool) {
    setPicked(tool); setResult(""); setErr("");
    setText(tool.frontend_entry?.example_text || "");
    setOptions(JSON.stringify(
      tool.frontend_entry?.example_options || {}, null, 2));
  }

  async function run() {
    if (!picked) return;
    let opts: Record<string, unknown>;
    try {
      opts = JSON.parse(options || "{}");
    } catch {
      setErr("选项不是合法 JSON，没发给后端，算不了不假装。");
      return;
    }
    setBusy(true); setErr(""); setResult("");
    try {
      const data = await api(
        "/v1/text-tools/run/" + encodeURIComponent(picked.id), {
          method: "POST",
          body: JSON.stringify({ text, options: opts }),
        });
      setResult(JSON.stringify(data.result ?? data, null, 2));
    } catch (e) {
      setErr("没算出来：" + String(e instanceof Error ? e.message : e)
        + "。算不了不假装，没有编造结果。");
    } finally { setBusy(false); }
  }

  if (phase === "loading") {
    return <LoadingSkeleton label="正在读取工具目录" rows={4} />;
  }
  if (phase === "offline") {
    return <EmptyState variant="page" title="未连接后端"
      text="连接真后端后，这里才能真运行工具；没连上绝不假装算过。"
      actionLabel="重试" onAction={load} />;
  }
  if (phase === "error") {
    return <ErrorRetry variant="page" title="工具没打开"
      text="读取失败，没有显示假数据。" onRetry={load} />;
  }
  const shown = tools.filter((t) => {
    const q = query.trim().toLowerCase();
    return !q || (t.title + " " + t.id + " " + t.library)
      .toLowerCase().includes(q);
  });
  return (
    <div className="jc-tools-run-page">
      <p className="sub">
        后端共 {total} 个工具，其中 {connected} 个可真运行。
        点一个工具，用后端给的示例改成你的内容再运行，
        结果是后端算出的原文；输入不对或库没装会如实报错，
        算不了不假装。
      </p>
      {err && <p className="jc-modal-err" role="alert">{err}</p>}
      <label className="sub">
        搜工具
        <input type="search" value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="名字 / 编号 / 库" />
      </label>
      {shown.length === 0 ? (
        <EmptyState title="没有匹配的工具"
          text="后端目录里没有符合搜索的工具，换个词试试；不编造工具。" />
      ) : (
        <ul className="jc-tools-run-list">
          {shown.map((t) => (
            <li key={t.id} className="jc-tools-run-row">
              <button type="button" className="btn-g"
                aria-pressed={picked?.id === t.id}
                disabled={!t.api_connected}
                onClick={() => pick(t)}>
                {t.title}</button>
              <span className="chip">{t.library} · {t.licence}</span>
              <span className="chip">
                {t.api_connected ? "可真运行" : "还没接通，跑不了"}</span>
            </li>
          ))}
        </ul>
      )}
      {picked && (
        <div className="jc-tools-run-form">
          <p className="sub">正在用：{picked.title}（{picked.id}）</p>
          <label className="sub">
            输入
            <textarea value={text} rows={4}
              placeholder={picked.frontend_entry?.text_placeholder || ""}
              onChange={(e) => setText(e.target.value)} />
          </label>
          <label className="sub">
            选项（JSON）
            <textarea value={options} rows={3}
              onChange={(e) => setOptions(e.target.value)} />
          </label>
          <button type="button" className="btn-p" disabled={busy}
            onClick={run}>
            {busy ? "运行中…" : "真运行"}</button>
          {result && (
            <pre className="jc-tools-run-result" role="status">
              {result}</pre>)}
        </div>
      )}
    </div>
  );
}

export function mountToolsRunIsland(id: string): boolean {
  return renderInto(id, <FivePageShell page="tools" title="工具" note="真运行工具，结果是后端原文，算不了不假装。"><ToolsRunPage /></FivePageShell>);
}
