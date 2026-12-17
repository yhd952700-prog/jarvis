import { useState } from "react";
import { api } from "../apiFaces";
import { StateView, useLoad } from "../hooks";

// 治理面 (S3-4 GOV): status overview, pause/resume with scope,
// global emergency stop + owner recovery, per-helper tool list
// view + grant/revoke, and the ledger claim view. All wording is
// plain owner language. Granting a first tool makes that helper's
// list explicit — afterwards anything not listed is off — and the
// UI says so before the owner confirms.

type GovStatus = {
  emergency_stopped: boolean;
  // 三态：running | stop_requested（停止请求中，在途未确认停止）| stopped
  stop_state?: string;
  pending_inflight_count?: number;
  coverage?: { wired: string[]; exception: string[]; note?: string };
  paused_all: boolean;
  pause_reason?: string;
  paused_bots?: string[];
  paused_tasks?: string[];
  message?: string;
  // Present only if the status file could not be read: the backend
  // treats that as already stopped, and so does this page.
  degraded?: boolean;
};

type Whitelist = { bot_key: string; explicit: boolean; tools: string[] };
type Claims = { claims: Array<{ item_id: string; bot_key: string; at?: number | null }>; count: number };

export default function GovernancePage() {
  const status = useLoad<GovStatus>(() => api.get<GovStatus>("/v1/governance/control/status"));
  const claims = useLoad<Claims>(() => api.get<Claims>("/v1/governance/claims"));
  const [notice, setNotice] = useState("");
  const [scope, setScope] = useState("all");
  const [target, setTarget] = useState("");
  const [reason, setReason] = useState("");
  const [botKey, setBotKey] = useState("");
  const [toolName, setToolName] = useState("");
  const [list, setList] = useState<Whitelist | null>(null);

  async function act(path: string, body?: unknown, okText?: string) {
    setNotice("");
    try {
      await api.post(path, body);
      if (okText) setNotice(okText);
      status.reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "操作没成功。");
    }
  }
  async function loadList() {
    if (!botKey.trim()) { setNotice("先填助手编号，再查看名单。"); return; }
    try {
      setList(await api.get<Whitelist>(`/v1/governance/tool-whitelist/${encodeURIComponent(botKey)}`));
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "名单没能打开。");
    }
  }
  async function changeTool(kind: "grant" | "revoke") {
    if (!botKey.trim()) { setNotice("先填助手编号，再改名单。"); return; }
    try {
      await api.post(`/v1/governance/tool-whitelist/${kind}`, { bot_key: botKey, tool_name: toolName });
      setNotice(kind === "grant" ? "已把这个工具加进名单。" : "已把这个工具移出名单。");
      await loadList();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "名单没改成功。");
    }
  }

  const s = status.state.kind === "ready" ? status.state.data : null;
  // Degraded state: if the status payload is missing or flags a
  // problem, present it as already stopped — never as "all fine".
  const stopped = s ? s.emergency_stopped || !!s.degraded : false;
  const stopRequested = !!s && (s.stop_state === "stop_requested" || !!s.degraded);

  return (
    <section className="a3-page">
      <h1>治理面</h1>
      <p className="a3-sub">这里管的是全局开关：暂停、急停、每个助手能用哪些工具，以及工作被谁领走。</p>
      {notice && <div className="wb-notice" role="status">{notice}</div>}

      <div className="a3-panel">
        <h2>当前状态</h2>
        <StateView state={status.state}>
          {s && (
            <>
              <p className="a3-big">
                {stopRequested
                  ? `停止请求中：已接线执行面已拦新任务与工具调用，${s.pending_inflight_count ?? 0} 项在途操作尚未确认停止，等机主解除。`
                  : stopped
                    ? "已急停：已接线执行面停止（工具调用/例程/常驻泵/a2a），等机主解除。"
                    : s.paused_all ? "全局暂停中：等机主恢复。" : "运行中：没有全局暂停，也没有急停。"}
              </p>
              {stopped && (
                <p>尚未接入急停总入口的执行面不受此闸保护（工作流/调度/智能体运行时/团队派发/自修改/桌面自动化，V2.0 前补齐）；机主本人纯文本聊天可继续。</p>
              )}
              {s.pause_reason && <p>暂停原因：{s.pause_reason}</p>}
              {(s.paused_bots || []).length > 0 && <p>单独暂停的助手：{(s.paused_bots || []).join("、")}</p>}
              {(s.paused_tasks || []).length > 0 && <p>单独暂停的任务：{(s.paused_tasks || []).join("、")}</p>}
            </>
          )}
        </StateView>
        {status.state.kind === "error" && (
          <p className="a3-big">状态暂时读不到。按最稳妥的口径，先当作已经急停处理，不要以为一切正常。</p>
        )}
      </div>

      <div className="a3-panel">
        <h2>暂停与恢复</h2>
        <label className="a3-field">范围
          <select value={scope} onChange={(e) => setScope(e.target.value)}>
            <option value="all">全部</option>
            <option value="bot">某个助手</option>
            <option value="task">某个任务</option>
          </select>
        </label>
        {scope !== "all" && (
          <label className="a3-field">助手或任务编号<input value={target} onChange={(e) => setTarget(e.target.value)} /></label>
        )}
        <label className="a3-field">原因（可留空）<input value={reason} onChange={(e) => setReason(e.target.value)} /></label>
        <div className="a3-row">
          <button type="button" className="wb-quiet-btn" onClick={() => act("/v1/governance/control/pause", { scope, target, reason }, "已暂停。")}>暂停</button>
          <button type="button" className="wb-primary-btn" onClick={() => act("/v1/governance/control/resume", { scope, target }, "已恢复。")}>恢复</button>
        </div>
        <p>发现异常时谁都可以先暂停；恢复只能由机主本人操作。</p>
      </div>

      <div className="a3-panel">
        <h2>全局急停</h2>
        <p>急停会立刻拦下已接线执行面的新任务与工具调用，并对在途操作发取消请求；不可取消的在途操作会显示「停止请求中」，直到它实际结束。尚未接入的执行面不受此闸保护。只有机主本人能在这里解除，排队任务不会自动恢复。</p>
        <div className="a3-row">
          <button type="button" className="wb-primary-btn" onClick={() => act("/v1/governance/control/emergency-stop", { reason }, "急停已触发，状态见上方（停止请求中不等于已停止）。")}>立即急停</button>
          <button type="button" className="wb-quiet-btn" onClick={() => act("/v1/governance/control/emergency-stop/clear", undefined, "急停已解除。")}>解除急停（机主恢复）</button>
        </div>
      </div>

      <div className="a3-panel">
        <h2>助手能用的工具</h2>
        <label className="a3-field">助手编号<input value={botKey} onChange={(e) => setBotKey(e.target.value)} /></label>
        <button type="button" className="wb-quiet-btn" onClick={loadList}>查看名单</button>
        {list && (
          <>
            <p>{list.explicit ? `已逐项定名单，目前能用：${list.tools.join("、") || "（空，一个都不能用）"}` : "还没有逐项定名单：日常工具默认能用，但对外发送、删文件、操控电脑这三类默认不能用，要逐项加进来才行。"}</p>
            <label className="a3-field">工具名<input value={toolName} onChange={(e) => setToolName(e.target.value)} /></label>
            <div className="a3-row">
              <button type="button" className="wb-primary-btn" onClick={() => changeTool("grant")}>加进名单</button>
              <button type="button" className="wb-quiet-btn" onClick={() => changeTool("revoke")}>移出名单</button>
            </div>
            {!list.explicit && (
              <p><strong>先说清后果：</strong>一旦给这个助手加进第一个工具，它的名单就变成逐项名单——名单里没写的工具，从此全都不能用了（包括原来默认能用的日常工具），要用的都得逐项加回来。</p>
            )}
          </>
        )}
      </div>

      <div className="a3-panel">
        <h2>工作认领情况</h2>
        <StateView state={claims.state} empty={claims.state.kind === "ready" && claims.state.data.count === 0} emptyText="现在没有工作被认领。">
          {claims.state.kind === "ready" && (
            <ul className="a3-list">
              {claims.state.data.claims.map((c) => (
                <li key={c.item_id} className="a3-card">
                  <span className="a3-card-title">{c.item_id}</span>
                  <span>由 {c.bot_key} 领走</span>
                </li>
              ))}
            </ul>
          )}
        </StateView>
        <p>同一件工作只能被一个助手领走，领走后别人领不到，避免两边重复做。</p>
      </div>
    </section>
  );
}
