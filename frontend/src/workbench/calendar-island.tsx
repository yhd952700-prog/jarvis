// Calendar timeline island: routines / tasks / approval deadlines in
// one view on the work page.
//
// Engine: FullCalendar v6 (@fullcalendar/react + daygrid + list, MIT,
// Copyright Adam Shaw) — month grid + list timeline, zh-cn locale.
// Events come only from the host snapshot, which the page store fills
// from the real adapter (listRoutines next_run_at, listTasks
// created_at, listApprovalRequests expires_at/created_at); demo mode
// is labelled local and shows only local demo routines/tasks, never
// fabricated approvals. No HTML-string channel, no component-local
// style; FullCalendar injects its own styles and .jc-cal in the
// single author stylesheet only maps it onto JARVIS variables.
import React, { useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import listPlugin from "@fullcalendar/list";
import zhCn from "@fullcalendar/core/locales/zh-cn";

export interface CalendarEvent {
  id: string;
  title: string;
  start: string; // ISO string from the backend snapshot
  kind: "routine" | "task" | "approval" | "event" | "meeting";
}
export interface CalendarRow {
  id: string;
  label: string;
  sub: string;
}
export interface CalendarSnapshot {
  live: boolean;
  err: string;
  events: CalendarEvent[];
  // ifaceC 日历/会议簇：本机日程与会议真列表（账号域服务端裁定），
  // 动作只发意图给宿主，宿主经 JarvisAdapter 单通道真调后端。
  msg?: string;
  calEvents?: CalendarRow[];
  due?: CalendarRow[];
  meetings?: CalendarRow[];
  upcoming?: CalendarRow[];
  google?: CalendarRow[];
  googleNote?: string;
  platforms?: string;
  detail?: string;
}
export interface CalendarBridge {
  onAct(act: string, arg?: string, arg2?: string, arg3?: string,
    arg4?: string): void;
  onImportIcs(file: File | null): void;
}

const KIND_LABEL: Record<CalendarEvent["kind"], string> = {
  routine: "例行", task: "任务", approval: "审批到期",
  event: "日程", meeting: "会议",
};

function CalendarControls({ snap, bridge }:
  { snap: CalendarSnapshot; bridge: CalendarBridge }) {
  const [vals, setVals] = useState<Record<string, string>>({});
  const [confirm, setConfirm] = useState("");
  const v = (k: string) => vals[k] ?? "";
  const set = (k: string, value: string) => setVals({ ...vals, [k]: value });
  const inp = (k: string, ph: string, type?: string) => (
    <input className="set-sel jc-mw220 jc-ctl-h"
      type="text" inputMode={type === "datetime-local" ? "numeric" : undefined}
      lang={document.documentElement.lang || "zh-CN"} aria-label={ph}
      placeholder={type === "datetime-local" ? new Date().toLocaleDateString("en-CA") + (k === "end" ? " 10:00" : " 09:00") : ph} value={v(k)}
      onChange={(e) => set(k, e.target.value)} />
  );
  const normDt = (x: string) => x.trim().replace(" ", "T");
  const rows = (list: CalendarRow[] | undefined, empty: string,
    acts: (r: CalendarRow) => React.ReactNode) => (
    list && list.length ? list.map((r) => (
      <div className="set-row jc-wrap" key={r.id + r.label}>
        <div className="tx"><b>{r.label}</b><small>{r.sub}</small></div>
        {acts(r)}
      </div>
    )) : <div className="jc-empty-line">{empty}</div>
  );
  return (
    <>
      {snap.msg && <p className="sub" role="status">{snap.msg}</p>}
      <div className="set-row jc-wrap">
        <div className="tx"><b>添加一条日程</b>
          <small>保存到本机日历；与已有日程撞时间时后端会如实提示冲突</small></div>
        <span className="jc-inline-acts">
          {inp("title", "日程标题")}
          {inp("start", "开始时间", "datetime-local")}
          {inp("end", "结束时间（可空）", "datetime-local")}
          {inp("location", "地点（可空）")}
          <button className="chip" disabled={!v("title").trim() || !v("start")}
            onClick={() => bridge.onAct("calCreate", v("title"), normDt(v("start")),
              normDt(v("end")), v("location"))}>
            新建日程
          </button>
        </span>
      </div>
      <div className="set-row jc-wrap">
        <div className="tx"><b>日程导入导出</b>
          <small>导出 .ics 文件；导入 .ics 把外部日程并入本机日历</small></div>
        <span className="jc-inline-acts">
          <button className="chip" onClick={() => bridge.onAct("calExport")}>
            导出 .ics
          </button>
          <label className="chip jc-file-chip">
            导入 .ics
            <input type="file" accept=".ics" className="jc-hidden-input"
              onChange={(e) => {
                bridge.onImportIcs(e.target.files && e.target.files[0]);
                e.target.value = "";
              }} />
          </label>
          <button className="chip" onClick={() => bridge.onAct("calDue")}>
            查未来 24 小时到期
          </button>
        </span>
      </div>
      <details className="adv-group">
        <summary>从 CalDAV 服务同步</summary>
        <div className="set-row jc-wrap">
          <div className="tx"><b>CalDAV 同步</b>
            <small>密码只用于本次连接拉取日程，不存储、不回显</small></div>
          <span className="jc-inline-acts">
            {inp("davUrl", "CalDAV 地址")}
            {inp("davUser", "用户名")}
            <input className="set-sel jc-mw200 jc-ctl-h"
              type="password" autoComplete="off" aria-label="CalDAV 密码（只用本次）"
              placeholder="密码（只用本次）" value={v("davPw")}
              onChange={(e) => set("davPw", e.target.value)} />
            <button className="chip"
              disabled={!v("davUrl").trim() || !v("davUser").trim() || !v("davPw")}
              onClick={() => {
                bridge.onAct("caldavSync", v("davUrl"), v("davUser"), v("davPw"));
                set("davPw", "");
              }}>
              同步
            </button>
          </span>
        </div>
      </details>
      <h3 className="jc-sec-h">本机日程</h3>
      {rows(snap.calEvents, "暂无日程（后端真列表为空）。", (r) => (
        confirm === "del:" + r.id ? (
          <>
            <button className="chip chip-danger"
              onClick={() => { setConfirm(""); bridge.onAct("calDelete", r.id); }}>
              确认删除
            </button>
            <button className="chip" onClick={() => setConfirm("")}>取消</button>
          </>
        ) : (
          <button className="chip chip-danger"
            onClick={() => setConfirm("del:" + r.id)}>
            删除
          </button>
        )
      ))}
      {!!(snap.due && snap.due.length) && (
        <>
          <h3 className="jc-sec-h">未来 24 小时到期</h3>
          {rows(snap.due, "", () => null)}
        </>
      )}
      <h3 className="jc-sec-h">会议</h3>
      <p className="sub">
        会议从本机日历识别（含 Meet/Teams/Zoom 链接）；员工不进会，
        会后整理依据你提交的记录，不伪造参会。
        {snap.platforms ? " 平台限制：" + snap.platforms : ""}
      </p>
      <div className="set-row jc-wrap">
        <span className="jc-inline-acts">
          <button className="chip" onClick={() => bridge.onAct("meetUpcoming")}>
            查即将开始的会议
          </button>
          <button className="chip" onClick={() => bridge.onAct("meetGoogle")}>
            查 Google 日历会议
          </button>
          <button className="chip" onClick={() => bridge.onAct("meetPlatforms")}>
            看平台限制
          </button>
        </span>
      </div>
      {rows(snap.meetings, "暂无会议（后端真列表为空）。", (r) => (
        <>
          <button className="chip" onClick={() => bridge.onAct("meetDetail", r.id)}>
            详情
          </button>
          <button className="chip" onClick={() => bridge.onAct("meetWrapGet", r.id)}>
            看会后整理
          </button>
          <button className="chip"
            onClick={() => set("wrapFor", r.id)}>
            写会后整理
          </button>
        </>
      ))}
      {!!(snap.upcoming && snap.upcoming.length) && (
        <>
          <h3 className="jc-sec-h">即将开始</h3>
          {rows(snap.upcoming, "", () => null)}
        </>
      )}
      {snap.googleNote && <p className="sub" role="status">{snap.googleNote}</p>}
      {!!(snap.google && snap.google.length) && (
        <>
          <h3 className="jc-sec-h">Google 日历会议</h3>
          {rows(snap.google, "", () => null)}
        </>
      )}
      {v("wrapFor") && (
        <div className="set-row jc-wrap">
          <div className="tx"><b>会后整理</b>
            <small>决策每行一条；跟进每行「标题」或「标题|负责人」，会建成真实小队任务</small></div>
          <span className="jc-inline-acts">
            <textarea className="set-sel jc-mw300 jc-ctl-h"
              aria-label="决策，每行一条" placeholder="决策，每行一条"
              value={v("decisions")}
              onChange={(e) => set("decisions", e.target.value)} />
            <textarea className="set-sel jc-mw300 jc-ctl-h"
              aria-label="跟进任务，每行一条" placeholder="跟进，每行一条"
              value={v("followUps")}
              onChange={(e) => set("followUps", e.target.value)} />
            {inp("wrapNotes", "备注（可空）")}
            <button className="chip"
              onClick={() => bridge.onAct("meetWrapSave", v("wrapFor"),
                v("decisions"), v("followUps"), v("wrapNotes"))}>
              保存整理
            </button>
            <button className="chip" onClick={() => set("wrapFor", "")}>取消</button>
          </span>
        </div>
      )}
      {snap.detail && (
        <pre className="sub jc-pre-scroll">{snap.detail}</pre>
      )}
    </>
  );
}

function CalendarView({ snap, bridge }:
  { snap: CalendarSnapshot; bridge?: CalendarBridge }) {
  const [sel, setSel] = useState<CalendarEvent | null>(null);
  const today = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  const todayKey = today.getFullYear() + "-" + pad(today.getMonth() + 1)
    + "-" + pad(today.getDate());
  const [day, setDay] = useState(todayKey);
  const dayEvents = snap.events.filter((e) => e.start.slice(0, 10) === day);
  return (
    <div className="card jc-cal">
      <p className="sub">
        {snap.live
          ? "点日期看当天日程，下面可新建。"
          : "还没连接后端：只显示本机例行与任务，不显示假日程。"}
      </p>
      {snap.err ? <p className="sub" role="alert">{snap.err}</p> : null}
      {/* Day click: @fullcalendar/interaction is not a dependency, so
          the day-click prop is a type error and a runtime no-op.
          Capture the click on the calendar wrapper and read the
          day cell's data-date instead (event clicks keep their own
          handler below and are excluded here). */}
      <div onClick={(e) => {
        const t = e.target as HTMLElement;
        if (t.closest(".fc-event")) return;
        const cell = t.closest("[data-date]");
        const d = cell ? cell.getAttribute("data-date") : null;
        if (d) { setDay(d.slice(0, 10)); setSel(null); }
      }}>
      <FullCalendar
        plugins={[dayGridPlugin, listPlugin]}
        initialView="dayGridMonth"
        locale={zhCn}
        headerToolbar={{
          left: "prev,next today", center: "title",
          right: "dayGridMonth,listWeek",
        }}
        buttonText={{ today: "今天", month: "月", week: "列表" }}
        noEventsText="这段时间没有例行、任务、审批到期、日程或会议"
        height="auto"
        dayMaxEvents={3}
        events={snap.events.map((e) => ({
          id: e.id, start: e.start,
          title: KIND_LABEL[e.kind] + " · " + e.title,
          classNames: ["jc-cal-" + e.kind],
        }))}
        eventClick={(info) => {
          const hit = snap.events.find((e) => e.id === info.event.id);
          if (hit) { setSel(hit); setDay(hit.start.slice(0, 10)); }
        }}
      />
      </div>
      <h3 className="jc-sec-h">{day} 当天日程{day === todayKey ? "（今天）" : ""}</h3>
      {dayEvents.length ? dayEvents.map((e) => (
        <div className="set-row jc-wrap" key={e.id}>
          <div className="tx"><b>{KIND_LABEL[e.kind]} · {e.title}</b>
            <small>{e.start.replace("T", " ").slice(0, 16)}</small></div>
        </div>
      )) : <div className="jc-empty-line">这一天没有日程。点下面新建日程，它会标到月历格里。</div>}
      {sel ? (
        <div className="jc-detail-rows" role="status">
          <div className="jc-detail-row"><span>{KIND_LABEL[sel.kind]}</span>
            <b>{sel.title}</b></div>
          <div className="jc-detail-row"><span>时间</span>
            <b>{sel.start.replace("T", " ").slice(0, 16)}</b></div>
          <button type="button" className="chip"
            onClick={() => setSel(null)}>收起</button>
        </div>
      ) : null}
      {bridge && <CalendarControls snap={snap} bridge={bridge} />}
    </div>
  );
}

const roots = new Map<string, Root>();
export function renderCalendarIsland(
  id: string, snap: CalendarSnapshot, bridge?: CalendarBridge,
): boolean {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) {
    try { root.unmount(); } catch { /* already gone */ }
    roots.delete(id); root = undefined;
  }
  if (!root || (root as any)._jcEl !== el) {
    if (root) {
      try { root.unmount(); } catch { /* container replaced */ }
    }
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(<CalendarView snap={snap} bridge={bridge} />);
  return true;
}
