// JARVIS skills true-invocation island (Hughes 2026-12-30 five pages).
// Backend already owns POST /v1/skills/{id}/run + approvals + /test
// (src/gateway/skills.py, SkillRuntime single authority); the skills
// detail used to say scripts do not run here, so invocation was a
// menu photo. This island lists only skills the backend reports with
// runtime entrypoints, runs them for real, and surfaces
// pending_approval honestly: nothing executes before Hughes
// approves (确认前不会启动任何进程), approve once/always and reject
// call the same backend, run output is the backend's own record.
// No hard-coded rows, no pinned counts, no fake success.
import React, { useCallback, useEffect, useState } from "react";
import { renderInto } from "./islands";
import { EmptyState, ErrorRetry, LoadingSkeleton } from "./state-island";
import { FivePageShell } from "./five-pages-shell";

export interface SkillEntrypoint {
  id: string; label: string; interpreter: string; script: string;
  network: boolean; approved: boolean;
}
export interface RunnableSkill {
  id: string; name: string; description: string; enabled: boolean;
  execution_allowed: boolean;
  runtime: { state: string; detail: string;
             entrypoints: SkillEntrypoint[] };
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

function SkillRunPage() {
  const [phase, setPhase] = useState<Phase>("loading");
  const [skills, setSkills] = useState<RunnableSkill[]>([]);
  const [total, setTotal] = useState(0);
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState<Record<string, string>>({});
  const [pending, setPending] = useState<Record<string, any>>({});
  const [busy, setBusy] = useState("");

  const load = useCallback(async () => {
    setPhase("loading"); setErr("");
    try {
      const data = await api("/v1/skills");
      const all: RunnableSkill[] = Array.isArray(data.skills)
        ? data.skills : [];
      setTotal(typeof data.total === "number" ? data.total : all.length);
      setSkills(all.filter(
        (s) => (s.runtime?.entrypoints || []).length > 0));
      setPhase("ready");
    } catch (e) {
      setPhase(String(e).includes("404") || String(e).includes("401")
        ? "offline" : "error");
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function run(skill: RunnableSkill, ep: SkillEntrypoint) {
    const key = skill.id + "/" + ep.id;
    setBusy(key); setErr("");
    try {
      const data = await api(
        "/v1/skills/" + encodeURIComponent(skill.id) + "/run", {
          method: "POST",
          body: JSON.stringify({ entrypoint: ep.id, params: {} }),
        });
      if (data.state === "pending_approval") {
        setPending({ ...pending, [key]: data.approval });
        setNotice({ ...notice, [key]: String(data.notice
          || "首次运行需要你确认。确认前不会启动任何进程。") });
      } else {
        const r = data.run || {};
        setNotice({ ...notice, [key]:
          "已真跑：" + (r.status || data.state)
          + (r.exit_code != null ? "，退出码 " + r.exit_code : "")
          + (r.summary ? "。" + r.summary : "")
          + (r.stdout ? "\n" + String(r.stdout).slice(0, 2000) : "") });
        setPending({ ...pending, [key]: null });
      }
    } catch (e) {
      setErr("没跑起来：" + String(e instanceof Error ? e.message : e));
    } finally { setBusy(""); }
  }

  async function decide(key: string, approvalId: string,
                        action: "approve-once" | "approve-always"
                        | "reject") {
    setBusy(key); setErr("");
    try {
      if (action === "reject") {
        await api("/v1/skills/approvals/"
          + encodeURIComponent(approvalId) + "/reject",
          { method: "POST" });
        setNotice({ ...notice, [key]: "已拒绝，这次没有运行。" });
      } else {
        const data = await api("/v1/skills/approvals/"
          + encodeURIComponent(approvalId) + "/approve", {
            method: "POST",
            body: JSON.stringify(
              { mode: action === "approve-always" ? "always" : "once" }),
          });
        setNotice({ ...notice, [key]: String(data.next
          || "已批准，请再点一次运行。") });
      }
      setPending({ ...pending, [key]: null });
      await load();
    } catch (e) {
      setErr("没处理上：" + String(e instanceof Error ? e.message : e));
    } finally { setBusy(""); }
  }

  async function test(skill: RunnableSkill) {
    setBusy(skill.id + "/test"); setErr("");
    try {
      const data = await api(
        "/v1/skills/" + encodeURIComponent(skill.id) + "/test",
        { method: "POST" });
      setNotice({ ...notice, [skill.id + "/test"]:
        (data.passed === true ? "核对通过："
          : data.passed === false ? "核对没过：" : "无法验证：")
        + String(data.detail || "") });
    } catch (e) {
      setErr("核对失败：" + String(e instanceof Error ? e.message : e));
    } finally { setBusy(""); }
  }

  if (phase === "loading") {
    return <LoadingSkeleton label="正在读取可运行技能" rows={4} />;
  }
  if (phase === "offline") {
    return <EmptyState variant="page" title="未连接后端"
      text="连接真后端后，这里才能真调用技能；没连上绝不假装跑过。"
      actionLabel="重试" onAction={load} />;
  }
  if (phase === "error") {
    return <ErrorRetry variant="page" title="技能没打开"
      text="读取失败，没有显示假数据。" onRetry={load} />;
  }
  return (
    <div className="jc-skill-run-page">
      <p className="sub">
        后端共 {total} 个技能，其中 {skills.length} 个带可运行入口。
        首次运行要你确认，确认前不会启动任何进程；批准后真跑，
        结果是后端运行记录原文，不编造。
      </p>
      {err && <p className="jc-modal-err" role="alert">{err}</p>}
      {skills.length === 0 ? (
        <EmptyState title="还没有可运行的技能"
          text="后端没有返回带运行入口的技能；只有说明文档的技能在这里跑不了，不假装能跑。" />
      ) : (
        <ul className="jc-skill-run-list">
          {skills.map((s) => (
            <li key={s.id} className="jc-skill-run-row">
              <b>{s.name || s.id}</b>
              <span className="chip">
                {s.enabled ? "已启用" : "未启用"}</span>
              <span className="chip">
                {s.execution_allowed ? "可运行（已授权）"
                  : "运行需确认"}</span>
              <p className="sub">{s.description}</p>
              {s.runtime.detail && (
                <p className="sub">{s.runtime.detail}</p>)}
              {s.runtime.entrypoints.map((ep) => {
                const key = s.id + "/" + ep.id;
                const ap = pending[key];
                return (
                  <div key={ep.id} className="jc-skill-run-entry">
                    <span>{ep.label || ep.id}
                      {ep.network ? "（会联网）" : ""}
                      {ep.approved ? " · 已授权" : ""}</span>
                    <button type="button" className="btn-p"
                      disabled={busy === key || !s.enabled}
                      onClick={() => run(s, ep)}>
                      {busy === key ? "运行中…" : "真运行"}</button>
                    {ap && (
                      <>
                        <button type="button" className="btn-p"
                          disabled={busy === key}
                          onClick={() => decide(
                            key, ap.approval_id, "approve-once")}>
                          只批准这次</button>
                        <button type="button" className="btn-g"
                          disabled={busy === key}
                          onClick={() => decide(
                            key, ap.approval_id, "approve-always")}>
                          记住授权</button>
                        <button type="button" className="btn-g"
                          disabled={busy === key}
                          onClick={() => decide(
                            key, ap.approval_id, "reject")}>
                          拒绝</button>
                      </>)}
                    {notice[key] && (
                      <p className="sub" role="status">{notice[key]}</p>)}
                  </div>
                );
              })}
              <button type="button" className="chip"
                disabled={busy === s.id + "/test"}
                onClick={() => test(s)}>核对能不能跑</button>
              {notice[s.id + "/test"] && (
                <p className="sub" role="status">
                  {notice[s.id + "/test"]}</p>)}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function mountSkillRunIsland(id: string): boolean {
  return renderInto(id, <FivePageShell page="skills" title="技能" note="真调用技能，首次运行要你确认后才启动。"><SkillRunPage /></FivePageShell>);
}
