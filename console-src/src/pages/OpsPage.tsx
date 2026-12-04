import { useState } from "react";
import { api, ApiError } from "../apiFaces";
import { HumanKv, StateView, useLoad } from "../hooks";

// 操作台 (S3-4 OPS UI-READINESS): first screen is exactly the four
// Layer-0 numbers — nothing more, nothing less, and no developer
// metrics anywhere on the page. Observe and replay are one view with
// two modes; replay is read-only. While locked, only lock status and
// unlock are reachable; everything else answers 423 and the page
// shows the locked state.

type Layer0 = {
  running_bots: number;
  today_outputs: number;
  today_tokens: number;
  pending_approvals: number;
};
type Bot = {
  bot_id: string; name?: string; state?: string; paused?: boolean;
  pending_approvals?: number; current_item_id?: string | null;
  taken_over?: boolean;
};
type LockStatus = {
  locked: boolean; password_set: boolean;
  fingerprint_hook?: string; fingerprint_enrolled?: boolean;
};

function ObserveReplayView() {
  const [mode, setMode] = useState<"live" | "replay">("live");
  const [botId, setBotId] = useState("");
  const [taskId, setTaskId] = useState("");
  const [data, setData] = useState<unknown>(null);
  const [msg, setMsg] = useState("");
  async function load() {
    setMsg("");
    try {
      if (mode === "live") {
        setData(await api.get(`/v1/ops/bots/${encodeURIComponent(botId)}/observe`));
      } else {
        setData(await api.get(`/v1/ops/replay/${encodeURIComponent(taskId)}`));
      }
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "没能加载。");
    }
  }
  return (
    <div className="a3-panel">
      <h2>旁观与回放</h2>
      <div className="a3-row" role="tablist" aria-label="查看方式">
        <button type="button" className="wb-quiet-btn" aria-selected={mode === "live"} onClick={() => setMode("live")}>旁观（实时）</button>
        <button type="button" className="wb-quiet-btn" aria-selected={mode === "replay"} onClick={() => setMode("replay")}>回放（只读）</button>
      </div>
      {mode === "live" ? (
        <label className="a3-field">助手编号<input value={botId} onChange={(e) => setBotId(e.target.value)} /></label>
      ) : (
        <label className="a3-field">任务编号<input value={taskId} onChange={(e) => setTaskId(e.target.value)} /></label>
      )}
      <button type="button" className="wb-primary-btn" onClick={load}>查看</button>
      {mode === "replay" && <p>回放只能看，不能改动任何东西。</p>}
      {msg && <p role="alert">{msg}</p>}
      {data !== null && <HumanKv data={data} />}
    </div>
  );
}

type BotBudgetView = {
  configured?: boolean;
  policy?: { cost_limit?: number | null; period?: string };
  usage?: { cost?: number };
  remaining?: { cost?: number | null };
  exceeded?: boolean;
};

// v1.0 301：每助手费用上限设置面 —— 读 GET /v1/employees/{name}/budget
// （当前上限 + 本期已用 + 剩余 + 是否超限），写 PUT 同端点 {cost_limit}。
// 与旁边「加额度」（POST /v1/ops/control 加量）不同：这里是直接设上限值。
function BotBudget({ botId, botName }: { botId: string; botName: string }) {
  const budget = useLoad<BotBudgetView>(() => api.get<BotBudgetView>(`/v1/employees/${encodeURIComponent(botId)}/budget`));
  const [cap, setCap] = useState("");
  const [msg, setMsg] = useState("");
  async function setBudgetCap() {
    const value = Number(cap);
    if (!cap.trim() || Number.isNaN(value) || value < 0) { setMsg("先填一个大于等于 0 的上限金额。"); return; }
    setMsg("");
    try {
      await api.put(`/v1/employees/${encodeURIComponent(botId)}/budget`, { cost_limit: value });
      setCap("");
      setMsg("上限已设置。");
      budget.reload();
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "设置没成功。");
    }
  }
  const data = budget.state.kind === "ready" ? budget.state.data : null;
  const limit = data?.policy?.cost_limit;
  const used = data?.usage?.cost;
  const remaining = data?.remaining?.cost;
  return (
    <span className="a3-budget">
      {data && (
        <span>
          费用上限：{limit === null || limit === undefined ? "未设" : `${limit}`} · 本期已用：{used === undefined || used === null ? "—" : `${used}`} · 剩余：{remaining === null || remaining === undefined ? "—" : `${remaining}`}
          {data.exceeded ? " · 已超限" : ""}
        </span>
      )}
      {budget.state.kind === "error" && <span>上限读不到。</span>}
      <input aria-label={`给 ${botName} 设费用上限`} inputMode="decimal" value={cap} onChange={(e) => setCap(e.target.value)} placeholder="设费用上限" />
      <button type="button" className="wb-quiet-btn" onClick={setBudgetCap}>设上限</button>
      {msg && <span role="status">{msg}</span>}
    </span>
  );
}

export default function OpsPage() {
  const lock = useLoad<LockStatus>(() => api.get<LockStatus>("/v1/ops/lock/status"));
  const layer0 = useLoad<Layer0>(() => api.get<Layer0>("/v1/ops/layer0"));
  const fleet = useLoad<{ bots: Bot[] }>(() => api.get("/v1/ops/fleet"));
  const inbox = useLoad<{ items?: unknown[] }>(() => api.get("/v1/ops/inbox"));
  const unitCost = useLoad<{ rows?: Array<Record<string, unknown>>; bots?: Array<Record<string, unknown>> }>(
    () => api.get("/v1/ops/unit-cost"),
  );
  const routing = useLoad<{ router_enabled: boolean; keys: Array<Record<string, unknown>> }>(
    () => api.get("/v1/ops/routing"),
  );
  const summary = useLoad<Record<string, unknown>>(() => api.get("/v1/ops/daily-summary"));
  const weekly = useLoad<Record<string, unknown>>(() => api.get("/v1/ops/token-efficiency/weekly"));
  const ranking = useLoad<Record<string, unknown>>(() => api.get("/v1/ops/token-efficiency/ranking"));
  const alerts = useLoad<Record<string, unknown>>(() => api.get("/v1/ops/balance-alerts"));

  const [notice, setNotice] = useState("");
  const [unlockPw, setUnlockPw] = useState("");
  const [amounts, setAmounts] = useState<Record<string, string>>({});
  const [ledger, setLedger] = useState<unknown>(null);

  const locked = lock.state.kind === "ready" && lock.state.data.locked;

  async function unlock() {
    try {
      await api.post("/v1/ops/unlock", { password: unlockPw });
      setUnlockPw("");
      setNotice("已解锁。");
      lock.reload(); layer0.reload(); fleet.reload();
    } catch (err) {
      setNotice(err instanceof ApiError && err.status === 423 ? "还锁着：密码不对或尚未解锁。" : "解锁没成功。");
    }
  }
  async function engageLock() {
    try {
      await api.post("/v1/ops/lock", {});
      setNotice("操作台已上锁。");
      lock.reload();
    } catch {
      setNotice("上锁没成功：请先设置解锁密码。");
    }
  }
  async function control(botId: string, action: string) {
    setNotice("");
    try {
      if (action === "add_budget") {
        // Final field contract (verified against the backend):
        // the request carries only {action, amount}; the server adds
        // amount onto the current cap (cost_cap, falling back to
        // max_cost) and returns the updated budget view.
        const amount = Number(amounts[botId]);
        if (!amount || amount <= 0) { setNotice("请先填一个大于 0 的金额。"); return; }
        await api.post(`/v1/ops/control/${encodeURIComponent(botId)}`, { action, amount });
        setNotice("额度已加上。");
      } else {
        await api.post(`/v1/ops/control/${encodeURIComponent(botId)}`, { action });
        setNotice(action === "pause" ? "已暂停这个助手。" : "已恢复这个助手。");
      }
      fleet.reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "操作没成功。");
    }
  }
  async function drilldown() {
    try {
      setLedger(await api.get("/v1/ops/ledger/drilldown"));
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "账本没能打开。");
    }
  }
  // 303 接管 / 交还：控制面接管（后端拦派活 + 任务转人工），不是远程桌面。
  // 接管后行内显示「已接管 · 暂停派活」，交还后恢复派活。
  async function takeover(botId: string, takenOver: boolean) {
    setNotice("");
    try {
      if (takenOver) {
        await api.post(`/v1/ops/bots/${encodeURIComponent(botId)}/release`, {});
        setNotice("已交还，恢复派活。");
      } else {
        await api.post(`/v1/ops/bots/${encodeURIComponent(botId)}/takeover`, {});
        setNotice("已接管，这个助手暂停派活。");
      }
      fleet.reload();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "操作没成功。");
    }
  }

  const lockData = lock.state.kind === "ready" ? lock.state.data : null;

  return (
    <section className="a3-page">
      <h1 className="ji18n-skip">操作台</h1>
      {notice && <div className="wb-notice" role="status">{notice}</div>}

      {locked && lockData && (
        <div className="a3-lock-row">
          <span>操作台锁：当前已上锁，除了这里的解锁，其他内容都看不了、动不了。指纹解锁尚未接真实硬件，暂时只能用密码。</span>
          <input type="password" aria-label="解锁密码" value={unlockPw} onChange={(e) => setUnlockPw(e.target.value)} />
          <button type="button" className="wb-primary-btn" onClick={unlock}>解锁</button>
        </div>
      )}

      {!locked && (
        <>
          <StateView state={layer0.state}>
            {layer0.state.kind === "ready" && (
              <div className="a3-layer0" aria-label="今日概况">
                <div className="a3-num"><span className="a3-num-v">{layer0.state.data.running_bots}</span><span>正在工作的助手</span></div>
                <div className="a3-num"><span className="a3-num-v">{layer0.state.data.today_outputs}</span><span>今日产出</span></div>
                <div className="a3-num"><span className="a3-num-v">{layer0.state.data.today_tokens}</span><span>今日用量</span></div>
                <div className="a3-num"><span className="a3-num-v">{layer0.state.data.pending_approvals}</span><span>等你处理</span></div>
              </div>
            )}
          </StateView>

          {lockData && (
            <div className="a3-lock-row">
              <span>操作台锁：当前未上锁。</span>
              <button type="button" className="wb-quiet-btn" onClick={engageLock}>现在上锁</button>
            </div>
          )}

          <div className="a3-panel">
            <h2>助手一览</h2>

            <StateView state={fleet.state} empty={fleet.state.kind === "ready" && fleet.state.data.bots.length === 0} emptyText="现在没有助手在册。">
              {fleet.state.kind === "ready" && fleet.state.data.bots.map((b) => (
                <div key={b.bot_id} className="a3-card">
                  <span className="a3-card-title">{b.name || b.bot_id}</span>
                  <span className="a3-tag">{b.paused ? "已暂停" : (b.state || "工作中")}</span>
                  {b.taken_over && <span className="a3-tag">已接管 · 暂停派活</span>}
                  <span className="a3-tag">待处理 {b.pending_approvals ?? 0}</span>
                  <button type="button" className="wb-quiet-btn" onClick={() => control(b.bot_id, b.paused ? "resume" : "pause")}>{b.paused ? "恢复" : "暂停"}</button>
                  <button type="button" className="wb-quiet-btn" onClick={() => takeover(b.bot_id, !!b.taken_over)}>{b.taken_over ? "交还" : "接管"}</button>
                  <input aria-label={`给 ${b.name || b.bot_id} 加额度的金额`} inputMode="decimal" value={amounts[b.bot_id] || ""} onChange={(e) => setAmounts({ ...amounts, [b.bot_id]: e.target.value })} placeholder="金额" />
                  <button type="button" className="wb-quiet-btn" onClick={() => control(b.bot_id, "add_budget")}>加额度</button>
                  <BotBudget botId={b.bot_id} botName={b.name || b.bot_id} />
                </div>
              ))}
            </StateView>
          </div>

          <div className="a3-panel">
            <h2>等你处理</h2>
            <StateView state={inbox.state} empty={inbox.state.kind === "ready" && !(inbox.state.data.items || []).length} emptyText="没有等你处理的事情。">
              {inbox.state.kind === "ready" && <HumanKv data={inbox.state.data.items || []} />}
            </StateView>
          </div>

          <div className="a3-panel">
            <h2>每个助手的成本</h2>
            <StateView state={unitCost.state}>
              {unitCost.state.kind === "ready" && (
                <ul className="a3-list">
                  {(unitCost.state.data.rows || unitCost.state.data.bots || []).map((r, i) => (
                    <li key={i} className="a3-card">
                      <span className="a3-card-title">{String(r.name || r.bot_id || "助手")}</span>
                      <span>产出 {String(r.outputs ?? "—")}</span>
                      <span>费用 {r.cost === null || r.cost === undefined ? "未知" : String(r.cost)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </StateView>
            <p>费用显示「未知」表示这个助手用的服务还没有价格信息，不是免费。</p>
          </div>

          <div className="a3-panel">
            <h2>服务通道状态</h2>
            <StateView state={routing.state}>
              {routing.state.kind === "ready" && (
                <>
                  <p>自动选通道：{routing.state.data.router_enabled ? "开" : "关"}</p>
                  <ul className="a3-list">
                    {routing.state.data.keys.map((k, i) => (
                      <li key={i} className="a3-card">
                        <span className="a3-card-title">{String(k.name || k.id || "通道")}</span>
                        <span className="a3-tag">{k.key_present ? "已填入" : "未填入"}</span>
                        <span className="a3-tag">{String(k.validity || k.limit_status || "状态未知")}</span>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </StateView>
            <p>这里只看状态，不会显示任何密钥内容。</p>
          </div>

          <div className="a3-panel">
            <h2>余额提醒</h2>
            <StateView state={alerts.state}>
              {alerts.state.kind === "ready" && <HumanKv data={alerts.state.data} />}
            </StateView>
            <p>提醒只是做个标记提醒你，不会自动充值。</p>
          </div>

          <div className="a3-panel">
            <h2>账本</h2>
            <div className="a3-row">
              <button type="button" className="wb-quiet-btn" onClick={drilldown}>查看明细</button>
              <a className="wb-quiet-btn" href="/v1/ops/ledger/export?format=csv">导出表格</a>
              <a className="wb-quiet-btn" href="/v1/ops/ledger/export?format=json">导出数据文件</a>
            </div>
            {ledger !== null && <HumanKv data={ledger} />}
          </div>

          <ObserveReplayView />

          <div className="a3-panel">
            <h2>每日小结</h2>
            <StateView state={summary.state}>
              {summary.state.kind === "ready" && <p>{String(summary.state.data.text || "今天还没有小结。")}</p>}
            </StateView>
          </div>

          <div className="a3-panel">
            <h2>用量效率（每周）</h2>
            <StateView state={weekly.state}>
              {weekly.state.kind === "ready" && <HumanKv data={weekly.state.data} />}
            </StateView>
            <h3>效率排名</h3>
            <StateView state={ranking.state}>
              {ranking.state.kind === "ready" && <HumanKv data={ranking.state.data} />}
            </StateView>
            <p>排名和建议仅供参考，不会自动照着执行。</p>
          </div>
        </>
      )}
    </section>
  );
}
