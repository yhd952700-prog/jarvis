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
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import listPlugin from "@fullcalendar/list";
import zhCn from "@fullcalendar/core/locales/zh-cn";

export interface CalendarEvent {
  id: string;
  title: string;
  start: string; // ISO string from the backend snapshot
  kind: "routine" | "task" | "approval";
}
export interface CalendarSnapshot {
  live: boolean;
  err: string;
  events: CalendarEvent[];
}

const KIND_LABEL: Record<CalendarEvent["kind"], string> = {
  routine: "例行", task: "任务", approval: "审批到期",
};

function CalendarView({ snap }: { snap: CalendarSnapshot }) {
  return (
    <div className="card jc-cal">
      <div className="k">日历时间线</div>
      <p className="sub">
        {snap.live
          ? "例行下次执行、任务创建与待审批到期，一图看清（后端数据）。"
          : "演示模式：只显示本机演示例行与任务，不显示假审批。"}
      </p>
      {snap.err ? <p className="sub" role="alert">{snap.err}</p> : null}
      <FullCalendar
        plugins={[dayGridPlugin, listPlugin]}
        initialView="listWeek"
        locale={zhCn}
        headerToolbar={{
          left: "prev,next today", center: "title",
          right: "dayGridMonth,listWeek",
        }}
        buttonText={{ today: "今天", month: "月", week: "列表" }}
        noEventsText="这段时间没有例行、任务或审批到期"
        height="auto"
        events={snap.events.map((e) => ({
          id: e.id, start: e.start,
          title: KIND_LABEL[e.kind] + " · " + e.title,
          classNames: ["jc-cal-" + e.kind],
        }))}
      />
    </div>
  );
}

const roots = new Map<string, Root>();
export function renderCalendarIsland(
  id: string, snap: CalendarSnapshot,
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
  root.render(<CalendarView snap={snap} />);
  return true;
}
