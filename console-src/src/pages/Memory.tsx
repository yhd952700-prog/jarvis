import React from "react";
import {useApi, api} from "../lib/api";
import {States, DataView} from "../lib/ui";
/* E14（Wave 3，E6 打磨点：记忆导出 / 记忆时间线 / 遗忘）+ 记忆分层。
   后端：GET /v1/memory/layers（四层计数）、GET /v1/memory/entries
   （时间线，scope=self）、GET /v1/memory/decisions（决定规则）、
   POST /v1/memory/export（导出 JSON/Markdown）、DELETE
   /v1/memory/entries/{id}（遗忘单条）。与 E11 的“我的数据”导出不重复：
   这里只导记忆条目；整账号导出在“我的数据”页。删除整账号数据也在
   “我的数据”页（E11 删除端点），本页只做单条遗忘。 */
function download(filename: string, content: string, type: string) {
  const blob = new Blob([content], {type});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export default function Memory() {
  const layers = useApi("/v1/memory/layers");
  const [q, setQ] = React.useState("");
  const [scope, setScope] = React.useState("self");
  const entries = useApi(
    `/v1/memory/entries?scope=${scope}&limit=100&q=${encodeURIComponent(q)}`
  );
  const decisions = useApi("/v1/memory/decisions");
  const [msg, setMsg] = React.useState("");
  const [busy, setBusy] = React.useState("");
  const [confirmId, setConfirmId] = React.useState("");
  const list: any[] = (entries.data as any)?.entries || [];
  const rules: any[] = (decisions.data as any)?.decisions || [];
  async function doExport(fmt: string) {
    setBusy("export-" + fmt);
    setMsg("");
    try {
      const d: any = await api("/v1/memory/export", {
        method: "POST",
        body: JSON.stringify({scope, format: fmt}),
      });
      download(
        d.filename || `memory-${scope}.${fmt}`,
        d.content || "",
        fmt === "md" ? "text/markdown;charset=utf-8" : "application/json"
      );
      setMsg(`已导出 ${d.entries ?? 0} 条记忆。`);
    } catch {
      setMsg("导出未成功，请稍后重试");
    } finally {
      setBusy("");
    }
  }
  async function forget(id: string) {
    if (confirmId !== id) {
      setConfirmId(id);
      return;
    }
    setBusy("del-" + id);
    setMsg("");
    try {
      await api(`/v1/memory/entries/${encodeURIComponent(id)}`, {method: "DELETE"});
      setMsg("已遗忘该条记忆。");
      location.reload();
    } catch {
      setMsg("遗忘未成功，请稍后重试");
    } finally {
      setBusy("");
    }
  }
  return (
    <section className="wb-page wb-page-memory" data-page="Memory">
      <h1>记忆</h1>
      <p className="a3-sub">
        会话记忆、长期记忆、playbook 与决定规则分层存放；这里只列出你自己的记忆。整账号导出与删除在“我的数据”页。
      </p>
      <States loading={layers.loading} error={layers.error} empty={false} />
      <DataView data={layers.data} />
      <h2>决定规则</h2>
      <p className="a3-sub">教一次，第二次自动执行（命中时在对话里自动带上）。</p>
      <States loading={decisions.loading} error={decisions.error} empty={false} />
      {rules.length === 0 && !decisions.loading && !decisions.error ? (
        <p className="a3-sub">还没有决定规则。第一句话里交代的任务会写在这里。</p>
      ) : (
        rules.map((r: any) => (
          <div key={r.id} className="a3-card">
            <span className="a3-card-title">{r.trigger}</span>
            <span className="a3-tag">{r.scope === "bot" ? "单 Bot" : "全局"}</span>
            <span className="a3-sub">
              {r.action} · 命中 {r.hits ?? 0} 次
            </span>
          </div>
        ))
      )}
      <h2>记忆时间线</h2>
      <div className="wb-page-actions">
        <input
          aria-label="搜索记忆"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="搜索记忆…"
        />
        <select
          aria-label="记忆范围"
          value={scope}
          onChange={(e) => setScope(e.target.value)}
        >
          <option value="self">只看我的</option>
          <option value="subtree">含子树</option>
        </select>
        <button
          type="button"
          className="wb-primary-btn"
          disabled={busy === "export-json"}
          onClick={() => doExport("json")}
        >
          导出 JSON
        </button>
        <button
          type="button"
          className="wb-primary-btn"
          disabled={busy === "export-md"}
          onClick={() => doExport("md")}
        >
          导出 Markdown
        </button>
        <span role="status">{msg}</span>
      </div>
      <States
        loading={entries.loading}
        error={entries.error}
        empty={!entries.loading && !entries.error && list.length === 0}
      />
      {list.length === 0 && !entries.loading && !entries.error ? (
        <p className="a3-sub">还没有记忆。第一句话里交代的任务会写在这里。</p>
      ) : (
        list.map((e: any) => (
          <div key={e.id} className="a3-card">
            <span className="a3-card-title">{e.text}</span>
            <span className="a3-sub">
              {e.created_at || ""} · {e.source || ""} · {(e.tags || []).join("、")}
            </span>
            <button
              type="button"
              className="wb-quiet-btn"
              disabled={busy === "del-" + e.id}
              onClick={() => forget(e.id)}
            >
              {confirmId === e.id ? "确认遗忘？" : "遗忘"}
            </button>
          </div>
        ))
      )}
      {(entries.data as any)?.has_more ? (
        <p className="a3-sub">还有更多记忆，搜索可缩小范围。</p>
      ) : null}
    </section>
  );
}
