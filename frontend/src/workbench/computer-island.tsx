// Computer panel island: the single right-zone computer surface.
// Panel/state derivation adapted from OpenMausBot ComputerPanel /
// ComputerPanelHeading @ a6a2b8b4 (Apache-2.0, enterprise/ not read):
// one phase derived from real status, screen shown only when a real
// frame exists, takeover/estop as explicit controls. Status shape is
// the Rakazo ComputerStatus contract @ 1cf4ae33 (Apache-2.0) already
// served by the backend; activity rows are the OpenMausBot ActivityRow
// format. No session => state "stopped", screenAvailable false, and
// the panel says so — no fabricated screen, cursor or lease.
// Backend contract (all owner-gated server-side):
//   GET  /v1/desktop-control/bots/{id}/computer  (Rakazo status + browser/terminal/sessions)
//   GET  /v1/workbench/bots/{id}/activity?space_id=  (Space-visible only, 404 otherwise)
//   POST /v1/desktop-control/bots/{id}/browser/navigate|close, GET .../browser/screen
//   POST /v1/desktop-control/sessions, .../sessions/{sid}/pause|resume|close, GET .../screen
//   POST /v1/ops/bots/{id}/takeover|release, /v1/governance/control/emergency-stop[/clear]
//   terminal: POST .../bots/{id}/terminal/sessions[/{sid}/commands|close]
//     (flag off by default; every command needs its own approval_id)
// Team/personal scope switching is preserved; team list is already
// Space-filtered by the bridge.
import React, { useEffect, useState } from "react";
import { FormSegmented } from "./form-island";
import { TerminalView, type TerminalSnapshot } from "./terminal-island";
import { createRoot, type Root } from "react-dom/client";
import { EmptyState, LoadingSkeleton, NotConnectedState } from "./state-island";
import { ActionPanel, type OrgActionFn } from "./org-stage-island";
import { G_COMPUTER_ACTIONS } from "./iface-g-actions";
import { TerminalIcon } from "./icons";
import { COMPUTER_OUTCOME_LABEL, COMPUTER_STATE_LABEL } from "./copy";

export interface ComputerStatus {
  botId: string; mode: string; kind: string; state: string;
  controlHolder: string; controlBotId: string | null;
  takeoverRequested: boolean; screenAvailable: boolean;
  busyBotName: string | null; terminalAvailable: boolean;
}
export interface ActivityRow {
  at: string; label: string; outcome: string; summary: string;
}
export interface TeamMember {
  id: string; name: string; role: string; dept: string;
  status: string; statusLabel: string; avatarSrc: string; avatarAlt: string;
}
export interface ComputerSnapshot {
  scope: "personal" | "team";
  live: boolean;
  spaceLabel: string;
  employee: { id: string; name: string; status: string; statusLabel: string;
    avatarSrc: string; avatarAlt: string; permProfile: string; approval: string } | null;
  team: TeamMember[];
  // T2 CEO roll-up: real roster counts, CEO only (null otherwise).
  ceoRollup: { spaces: number; leads: number; members: number;
    unassignedLeads?: number; unassignedMembers?: number;
    pending: number } | null;
  // T3 lead workspace: member list + Space task roll-up, lead only.
  leadRollup: { spaceLabel: string;
    members: { id: string; name: string; statusLabel: string }[];
    waiting: number; blocked: number } | null;
  // T4 member workspace: boss + duty + narrower scope, member only.
  memberRollup: { bossName: string; duty: string } | null;
  loading: boolean;
  error: string;
  status: ComputerStatus | null;
  browser: { started: boolean; title: string; url: string } | null;
  desktop: { active: boolean; paused: boolean; backendReal: boolean } | null;
  terminal: TerminalSnapshot | null;
  takenOver: boolean;
  estopActive: boolean;
  govLabel: string;
  activityState: string;
  activityRows: ActivityRow[];
  frameUrl: string;
  frameError: string;
  waiting: { prompt: string; taskId: string }[];
  blocked: { reason: string; waitingOn: string; taskId: string; canSupply: boolean }[];
  materialMsg: string;
  materialError: boolean;
}
export interface ComputerBridge {
  onScope(scope: "personal" | "team"): void;
  onPickPersonal(id: string): void;
  onClose(): void;
  onExpand(): void;
  onAction(kind: string, arg?: string): void;
  onSupplyMaterial(taskId: string): void;
  // iface338 G: right-zone computer management panel.
  onGAction?: OrgActionFn;
}

export function ComputerIslandView({ snap, bridge }: { snap: ComputerSnapshot; bridge: ComputerBridge }) {
  const [url, setUrl] = useState("");
  const [confirmReset, setConfirmReset] = useState(false);
  const [termOpen, setTermOpen] = useState(false);
  // Eleventh batch B: computer reset is a real composition of the
  // existing close/restart contracts (host: close terminal, browser
  // and desktop session, then reopen a fresh desktop session in the
  // same Space). Offered only when something is actually running;
  // inline two-step confirm because unsaved page state is dropped.
  const canReset = !!(snap.desktop?.active || snap.browser?.started
    || snap.terminal?.sessionActive);
  useEffect(() => {
    if (!canReset) setConfirmReset(false);
  }, [canReset]);
  const e = snap.employee;
  const scopeTabs = (
    <FormSegmented className="comp-scope" aria-label="电脑区范围"
      value={snap.scope}
      options={[
        { value: "personal", label: e ? e.name + " 的电脑" : "个人电脑" },
        { value: "team", label: "团队电脑" },
      ]}
      onValueChange={(v) => bridge.onScope(v as "personal" | "team")} />
  );
  if (snap.scope === "team") {
    return (
      <>
        <div className="comp-h">
          <div><h2>团队电脑区</h2>
            <p>{snap.spaceLabel || "全部空间全员"} · 全员电脑状态 · 点成员看个人电脑</p></div>
          <button type="button" className="bc-comp-close" aria-label="关闭电脑区"
            onClick={() => bridge.onClose()}>×</button>
        </div>
        {scopeTabs}
        {snap.team.length === 0 ? (
          <EmptyState variant="page" title="这个空间还没有成员"
            text="创建员工后，这里显示全员的电脑状态。" />
        ) : (
          <>
            {snap.team.map((x) => (
              <button type="button" className="team-row" key={x.id}
                onClick={() => bridge.onPickPersonal(x.id)}>
                <span className={"face av-anim-" + x.status}><img loading="lazy" decoding="async"
                  src={x.avatarSrc} alt={x.avatarAlt} /></span>
                <span><b>{x.name}</b><small>{x.dept ? x.role + " · " + x.dept : x.role}</small></span>
                <span className="st">{x.statusLabel}{snap.live ? "" : " · 电脑未连接"}</span>
              </button>
            ))}
            <p className="st">点一位成员，进入他的个人电脑区。每位员工的电脑互相隔离，只能看自己的。
              {snap.live ? "" : "还没连接后端，所以每台都显示未连接；连接后显示各自真实画面。"}</p>
          </>
        )}
      </>
    );
  }
  const cs = snap.status;
  const stopped = !snap.live || !cs || cs.state === "stopped";
  return (
    <>
      <div className="comp-h">
        <div><h2>{e ? e.name + " 的工作空间" : "团队电脑区"}</h2>
          <p>独立工作空间 · 与其他员工隔离</p></div>
        <button type="button" className="bc-comp-close" aria-label="关闭电脑区"
          onClick={() => bridge.onClose()}>×</button>
      </div>
      {scopeTabs}
      <div className="screen" tabIndex={0} role="button" aria-label="展开或收起电脑区"
        onClick={() => bridge.onExpand()}
        onKeyDown={(ev) => {
          if (!ev.repeat && ev.target === ev.currentTarget && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); bridge.onExpand(); } /* b58 */
        }}>
        {snap.frameUrl ? (
          <img className="frame" alt="电脑真实画面" src={snap.frameUrl} />
        ) : (
          <div>
            {e && (
              <div className={"bigav av-anim-" + e.status}>
                <img loading="lazy" decoding="async" src={e.avatarSrc} alt={e.avatarAlt} />
              </div>
            )}
            <b>{stopped ? "电脑未连接" : "画面未取到"}</b>
            <p>{stopped
              ? "还没有活跃会话，连接后显示真实画面"
              : "点下方按钮取真实画面，不显示假画面"}</p>
          </div>
        )}
      </div>
      {snap.ceoRollup && (
        <section className="bc-sec" aria-label="全空间总览">
          <h4>全空间总览</h4>
          <div className="st">
            {snap.ceoRollup.spaces === 0
              ? "还没有空间"
              : "空间 " + snap.ceoRollup.spaces + " 个"}
            {" · 空间负责人 " + snap.ceoRollup.leads + " 位"
              + (snap.ceoRollup.unassignedLeads
                ? "（未归属 " + snap.ceoRollup.unassignedLeads + " 位）" : "")
              + " · 成员 " + snap.ceoRollup.members + " 位"
              + (snap.ceoRollup.unassignedMembers
                ? "（未归属 " + snap.ceoRollup.unassignedMembers + " 位）" : "")}
            {snap.live ? " · 待批准 " + snap.ceoRollup.pending + " 件" : ""}
          </div>
          {(snap.ceoRollup.unassignedLeads || snap.ceoRollup.unassignedMembers) ? (
            <div className="bc-note">未归属就是还没放进任何空间；建空间时选上他们，就完成归属。</div>
          ) : null}
          {!snap.live && (
            <div className="bc-note">连接后端后显示各空间待批准与任务汇总；现在只数本机名册，不显示假数。</div>
          )}
        </section>
      )}
      {snap.leadRollup && (
        <section className="bc-sec" aria-label="负责人工作面">
          <h4>负责人工作面</h4>
          {snap.leadRollup.spaceLabel ? (
            <div className="st">空间「{snap.leadRollup.spaceLabel}」· 成员 {snap.leadRollup.members.length} 位</div>
          ) : (
            <>
              <div className="bc-note">还没指派空间：负责人先有空间，才能管成员和任务。建空间时选上这位负责人，就完成指派。</div>
              <button type="button" className="bc-btn"
                onClick={() => bridge.onAction("lead-space")}>建空间并指派</button>
            </>
          )}
          {snap.leadRollup.members.length === 0 ? (
            <div className="st">还没有成员向这位负责人汇报。</div>
          ) : snap.leadRollup.members.map((m) => (
            <div className="bc-item" key={m.id}><b>{m.name}</b>
              <small>{m.statusLabel}</small>
              <small><button type="button" className="bc-btn"
                aria-label={"派活给" + m.name}
                onClick={() => bridge.onAction("lead-dispatch", m.id)}>派活给{m.name}</button></small>
            </div>
          ))}
          <div className="st">{snap.live
            ? "本空间任务：等待输入 " + snap.leadRollup.waiting + " 件 · 受阻 " + snap.leadRollup.blocked + " 件"
            : "连接后端后显示本空间任务汇总；现在只数本机名册，不显示假数。"}</div>
        </section>
      )}
      {snap.memberRollup && (
        <section className="bc-sec" aria-label="成员工作面">
          <h4>成员工作面</h4>
          <div className="st">向{snap.memberRollup.bossName || "负责人"}汇报
            {snap.memberRollup.duty ? " · 职责：" + snap.memberRollup.duty : ""}</div>
          <div className="bc-note">成员范围：只处理派给自己的任务；对外发送和重要动作先经批准。暂停、停止、接管、终端是 Hughes 的控制键，不是成员自己的权限。</div>
          <button type="button" className="bc-btn"
            onClick={() => bridge.onAction("member-escalate")}>请示负责人</button>
        </section>
      )}
      <div className="jc-comp">
        {/* 定版紧凑卡：只留当前员工/权限/审批三行；电脑控制细节折叠，
            不重复说明卡（Hughes 2026-12-19 红框定版）。 */}
        {e && <div className="st">当前员工：{e.name} · {e.statusLabel}
          <br />权限：{e.permProfile}<br />审批：{e.approval}</div>}
        {/* 终端真入口（2026-12-24）：不再藏在电脑控制折叠里、未连接
            也可见；状态如实（未连接/未启用/已启用/会话中），展开后
            仍走 TerminalView 逐命令审批，绝不绕批准号。 */}
        <div className="jc-term-entry" data-jc-terminal="">
          <button type="button" className="jc-term-btn"
            data-jc-term-entry="" aria-expanded={termOpen}
            onClick={() => setTermOpen(!termOpen)}>
            <span className="jc-term-ico" aria-hidden="true">
              <TerminalIcon /></span>
            <span className="jc-term-lb">终端</span>
            <span className="jc-term-st">{
              !snap.live ? "连接后可用"
              : snap.terminal?.sessionActive ? "会话进行中 · 每命令逐条审批"
              : snap.terminal?.enabled ? "已启用 · 每命令逐条审批"
              : "未启用 · 后端开关默认关"}</span>
            <span className="jc-term-chev" aria-hidden="true">
              {termOpen ? "▾" : "›"}</span>
          </button>
          {termOpen && (!snap.live || !snap.terminal ? (
            <NotConnectedState className="st jc-term-off" title="终端未连接"
              text="连接后端后这里才能建会话；后端开关 JARVIS_BOT_TERMINAL_ENABLED 默认关，开启后每条命令仍须逐条审批，未批准不执行。现在不假装已接通。" />
          ) : (
            <TerminalView
              snap={snap.terminal}
              bridge={{
                onStart: () => bridge.onAction("term-start"),
                onClose: () => bridge.onAction("term-close"),
                onSubmit: (cmd) => bridge.onAction("term-cmd", cmd),
                onExecute: (cmd, appr) =>
                  bridge.onAction("term-exec", cmd + "\n" + appr),
              }}
            />
          ))}
        </div>
        {!snap.live ? null : snap.loading && !cs ? (
          <LoadingSkeleton label="正在读取电脑状态…" rows={2} className="st" />
        ) : (
          <details className="adv"><summary>电脑控制</summary>
            {snap.error && <div className="err" role="alert">{snap.error}</div>}
            <div className="st">
              电脑状态：{cs ? (COMPUTER_STATE_LABEL[cs.state] || "状态未知") : COMPUTER_STATE_LABEL.stopped}
              {cs?.busyBotName ? "（忙碌）" : ""}
              {cs?.screenAvailable ? " · 画面可用" : " · 画面不可用"}
              {cs?.takeoverRequested ? " · 等待接管确认" : ""}<br />
              浏览器：{snap.browser?.started
                ? "已打开 " + (snap.browser.title || snap.browser.url) : "未打开"}<br />
              桌面会话：{snap.desktop?.active
                ? (snap.desktop.paused ? "已暂停" : "进行中") +
                  (snap.desktop.backendReal ? "" : "（当前系统无真画面）")
                : "未开启"}<br />
              终端：{snap.terminal?.sessionActive ? "会话进行中（每命令须逐条审批）"
                : snap.terminal?.enabled ? "已启用，未建会话" : "未接通"}<br />
              接管：{snap.takenOver ? "我接管中，派工已阻断" : "未接管"}<br />
              急停：{snap.govLabel || "运行中"}
            </div>
            {snap.frameError && <div className="err" role="alert">{snap.frameError}</div>}
            <div className="row2">
              <input value={url} placeholder="输入网址打开" aria-label="网址"
                onChange={(ev) => setUrl(ev.target.value)} />
              <button type="button" className="primary"
                onClick={() => bridge.onAction("nav", url)}>打开网页</button>
            </div>
            <div className="row2">
              <button type="button" onClick={() => bridge.onAction("bscreen")}>看浏览器画面</button>
              <button type="button" onClick={() => bridge.onAction("bclose")}>关闭浏览器</button>
              {snap.desktop?.active ? (
                <>
                  <button type="button" onClick={() => bridge.onAction("dscreen")}>看桌面画面</button>
                  <button type="button" onClick={() => bridge.onAction("stream")}>画面流真帧</button>
                  {snap.desktop.paused
                    ? <button type="button" onClick={() => bridge.onAction("resume")}>继续桌面</button>
                    : <button type="button" onClick={() => bridge.onAction("pause")}>暂停桌面</button>}
                  <button type="button" onClick={() => bridge.onAction("close")}>关闭桌面</button>
                </>
              ) : (
                <button type="button" onClick={() => bridge.onAction("open")}>开启桌面</button>
              )}
            </div>
            <div className="row2">
              {snap.takenOver
                ? <button type="button" onClick={() => bridge.onAction("release")}>交还派工</button>
                : <button type="button" onClick={() => bridge.onAction("takeover")}>接管</button>}
              {snap.estopActive
                ? <button type="button" onClick={() => bridge.onAction("estopclear")}>解除急停</button>
                : <button type="button" className="danger"
                    onClick={() => bridge.onAction("estop")}>急停</button>}
              <button type="button" onClick={() => bridge.onAction("refresh")}>刷新状态</button>
              <button type="button"
                title="把电脑画面区全屏显示（浏览器全屏，Esc 退出）"
                onClick={() => bridge.onAction("fullscreen")}>全屏画面</button>
              {canReset && !confirmReset && (
                <button type="button"
                  title="关闭终端、浏览器与桌面会话，再重新开启桌面"
                  onClick={() => setConfirmReset(true)}>重置电脑</button>
              )}
            </div>
            {canReset && confirmReset && (
              <div className="row2" role="alert">
                <span className="st">重置会关闭终端、浏览器与桌面会话并重新开启桌面，未保存的页面状态会丢。</span>
                <button type="button" className="danger"
                  onClick={() => {
                    setConfirmReset(false);
                    bridge.onAction("reset");
                  }}>确认重置</button>
                <button type="button"
                  onClick={() => setConfirmReset(false)}>取消</button>
              </div>
            )}
            <h4>活动{snap.activityState ? " · " + snap.activityState : ""}</h4>
            {snap.activityRows.length === 0 ? (
              <EmptyState className="st" text="暂无真实活动事件。" />
            ) : snap.activityRows.slice(0, 8).map((r, i) => (
              <div className="bc-item" key={i}>
                <b>{r.label}</b>
                <small>{COMPUTER_OUTCOME_LABEL[r.outcome] || "状态未知"}
                  {r.summary ? " · " + r.summary : ""}
                  {r.at ? " · " + r.at.replace("T", " ").slice(0, 19) : ""}</small>
              </div>
            ))}
            {snap.activityRows.length > 8 && (
              <div className="bc-note">共 {snap.activityRows.length} 条活动，这里先显示 8 条。</div>
            )}
          </details>
        )}
        {snap.waiting.map((t, i) => (
          <section className="bc-sec" key={"w" + i}>
            <h4>等待输入<span className="bc-tag">{snap.live ? "真实状态事件" : "未接通"}</span></h4>
            <div className="bc-item"><b>等待输入</b>{t.prompt ? "：" + t.prompt : ""}
              {t.taskId && <small>任务 {t.taskId}</small>}
              <small>在该员工聊天里回复/补信息后自动退出等待</small></div>
          </section>
        ))}
        {snap.live && bridge.onGAction && (
          <ActionPanel title="电脑会话管理" actions={G_COMPUTER_ACTIONS}
            onAction={bridge.onGAction} />
        )}
        {(snap.blocked.length > 0 || snap.materialMsg) && (
          <section className="bc-sec">
            <h4>受阻任务<span className="bc-tag">{snap.live ? "真实状态事件" : "未接通"}</span></h4>
            {snap.blocked.map((t, i) => (
              <div className="bc-item" key={i}><b>受阻</b>
                {t.reason ? "：" + t.reason : ""}
                {t.waitingOn && <small>等 {t.waitingOn}</small>}
                {t.canSupply
                  ? <small><button type="button" className="bc-btn"
                      onClick={() => bridge.onSupplyMaterial(t.taskId)}>材料已补齐，继续</button></small>
                  : snap.live && t.waitingOn && t.waitingOn !== "Hughes"
                    ? <small>不是等补材料，补齐入口不适用</small> : null}
              </div>
            ))}
            {snap.materialMsg && (
              <div className={snap.materialError ? "bc-err" : "bc-note"}>{snap.materialMsg}</div>
            )}
          </section>
        )}
      </div>
    </>
  );
}

const roots = new Map<string, Root>();
export function mountComputerIsland(bridge: ComputerBridge) {
  return {
    renderComputer(id: string, snap: ComputerSnapshot) {
      const el = document.getElementById(id);
      if (!el) return false;
      let root = roots.get(id);
      if (root && !el.firstChild) { try { root.unmount(); } catch { /* gone */ } roots.delete(id); root = undefined; }
      if (!root || (root as any)._jcEl !== el) {
        root = createRoot(el);
        (root as any)._jcEl = el;
        roots.set(id, root);
      }
      root.render(<ComputerIslandView snap={snap} bridge={bridge} />);
      return true;
    },
  };
}
