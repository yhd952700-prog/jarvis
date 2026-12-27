// Split-compare + print-export island (suggestions 9/10).
// beauty6-b9: empty print doc / <2 employees cannot print.
// Two-pane compare shape follows the mature split-view pattern used
// by Paperclip/Rakazo detail panes (MIT / Apache-2.0): two
// independent columns, each bound to one employee, swapped/picked
// without leaving the workbench. Print view is a plain document
// projection: the single @media print authority in the host
// stylesheet hides navigation/chrome and shows only .jc-print-doc;
// PDF is the browser print dialog (no second export pipeline —
// session text comes from the existing adapter exportChat).
// State authority stays with the host store + JarvisAdapter single
// channel (loadHistoryBySession with each employee's own spaceId,
// listBotTasks, exportChat); this island renders a structured
// snapshot and emits intents only. No HTML-string channel, no
// component-local style, no fake rows: demo/offline is labelled.
import React, { useEffect } from "react";
import { createRoot, type Root } from "react-dom/client";
import { flushSync } from "react-dom";
import { FormSelect } from "./form-island";
import { COPY } from "./copy";

export interface SplitEmployee {
  id: string; name: string; role: string;
}
export interface SplitMessage { role: string; text: string }
export interface SplitTask {
  id: string; title: string; statusLabel: string; result: string;
}
export interface SplitColumn {
  botId: string;
  name: string;
  role: string;
  loading: boolean;
  error: string;
  messages: SplitMessage[];
  tasks: SplitTask[];
}
export interface PrintSection { heading: string; body: string }
export interface SplitPrintSnapshot {
  live: boolean;
  mode: "compare" | "print";
  employees: SplitEmployee[];
  columns: [SplitColumn, SplitColumn];
  printTitle: string;
  printSubtitle: string;
  printSections: PrintSection[];
  printLoading: boolean;
  printError: string;
  notice: string;
}
export interface SplitPrintBridge {
  onPickColumn(side: 0 | 1, botId: string): void;
  onSwap(): void;
  onOpenWindow(botId: string): void;
  onPrintCompare(): void;
  onBackToCompare(): void;
  onDoPrint(): void;
  onClose(): void;
}

function ColumnView({ snap, bridge, side }:
  { snap: SplitPrintSnapshot; bridge: SplitPrintBridge; side: 0 | 1 }) {
  const col = snap.columns[side];
  return (
    <section className="jc-sp-col" aria-label={"对比列" + (side + 1)}>
      <div className="jc-sp-colhead">
        <FormSelect aria-label={"选择员工" + (side + 1)} value={col.botId}
          onValueChange={(v) => bridge.onPickColumn(side, v)}>
          {snap.employees.map((e) => (
            <option key={e.id} value={e.id}>{e.name} · {e.role}</option>
          ))}
        </FormSelect>
        <button type="button" className="chip"
          onClick={() => bridge.onOpenWindow(col.botId)}>新窗口打开</button>
      </div>
      {col.loading && <p className="jc-sp-note">{COPY.loadingBackend}</p>}
      {col.error && <p className="jc-sp-err" role="alert">{col.error}</p>}
      {!col.loading && !col.error && (
        <>
          <h4>最近任务（{col.tasks.length}）</h4>
          {col.tasks.length === 0 &&
            <p className="jc-sp-note">暂无任务记录。</p>}
          <ul className="jc-sp-tasks">
            {col.tasks.map((t) => (
              <li key={t.id}>
                <b>{t.title}</b>
                <span className="jc-sp-status">{t.statusLabel}</span>
                {t.result && <p>{t.result}</p>}
              </li>
            ))}
          </ul>
          <h4>最近对话（{col.messages.length} 条）</h4>
          {col.messages.length === 0 &&
            <p className="jc-sp-note">暂无对话记录。</p>}
          <div className="jc-sp-msgs">
            {col.messages.map((m, i) => (
              <p key={i} className={"jc-sp-msg " + m.role}>
                <b>{m.role === "user" ? "你" : col.name}：</b>{m.text}
              </p>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

export function SplitPrintView({ snap, bridge }:
  { snap: SplitPrintSnapshot; bridge: SplitPrintBridge }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.repeat) return; // b56
      if (e.key === "Escape") bridge.onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [bridge]);
  if (snap.mode === "print") {
    return (
      <div className="jc-sp">
        <div className="jc-sp-bar jc-sp-noprint">
          <b>打印导出视图</b>
          <span className="jc-sp-note">点打印后在浏览器里选「另存为 PDF」即可导出 PDF。</span>
          <span className="jc-sp-sp" />
          <button type="button" className="chip"
            onClick={() => bridge.onBackToCompare()}>返回分屏</button>
          <button type="button" className="chip jc-sp-primary"
            disabled={snap.printLoading || !!snap.printError || !snap.printSections.length}
            onClick={() => bridge.onDoPrint()}>打印 / 导出 PDF</button>
          <button type="button" className="chip"
            onClick={() => bridge.onClose()}>关闭</button>
        </div>
        {snap.printLoading &&
          <p className="jc-sp-note jc-sp-noprint">正在从后端读取导出内容…</p>}
        {snap.printError &&
          <p className="jc-sp-err jc-sp-noprint" role="alert">{snap.printError}</p>}
        <article className="jc-print-doc">
          <h1>{snap.printTitle}</h1>
          <p className="jc-print-sub">{snap.printSubtitle}</p>
          {!snap.printLoading && !snap.printSections.length &&
            <p className="jc-empty-line">还没有可打印的内容，先派一个任务或聊几句再来打印。</p>}
          {snap.printSections.map((s, i) => (
            <section key={i}>
              <h2>{s.heading}</h2>
              <pre>{s.body}</pre>
            </section>
          ))}
        </article>
      </div>
    );
  }
  return (
    <div className="jc-sp">
      <div className="jc-sp-bar">
        <b>分屏对比</b>
        <span className="jc-sp-note">
          {snap.live
            ? "两列都是后端真数据（各自空间门），可换员工、互换左右、新窗口打开。"
            : "未连接后端：连接后从后端读取，不显示假数据。"}
        </span>
        <span className="jc-sp-sp" />
        <button type="button" className="chip"
          onClick={() => bridge.onSwap()}>左右互换</button>
        <button type="button" className="chip jc-sp-primary"
          disabled={snap.employees.length < 2}
          title={snap.employees.length < 2
            ? "至少要有两位员工才能打印对比" : undefined}
          onClick={() => bridge.onPrintCompare()}>打印这两份结果</button>
        <button type="button" className="chip"
          onClick={() => bridge.onClose()}>关闭</button>
      </div>
      {snap.notice && <p className="jc-sp-note" role="status">{snap.notice}</p>}
      {snap.employees.length < 2
        ? <p className="jc-empty-line">至少要有两位员工才能分屏对比，先创建第二位员工。</p>
        : (
          <div className="jc-sp-grid">
            <ColumnView snap={snap} bridge={bridge} side={0} />
            <ColumnView snap={snap} bridge={bridge} side={1} />
          </div>
        )}
    </div>
  );
}

export function mountSplitPrintIsland(el: HTMLElement,
  bridge: SplitPrintBridge) {
  const root: Root = createRoot(el);
  return {
    render(snap: SplitPrintSnapshot) {
      flushSync(() => root.render(
        <SplitPrintView snap={snap} bridge={bridge} />));
    },
    unmount() { root.unmount(); },
  };
}
