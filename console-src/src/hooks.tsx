import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./apiFaces";

export type LoadState<T> =
  | { kind: "loading" }
  | { kind: "error"; error: ApiError | Error }
  | { kind: "locked"; error: ApiError }
  | { kind: "ready"; data: T };

/** Load helper covering the four page states: loading / error /
 * locked (ops console 423) / ready. Empty and degraded are rendered
 * by each page from the ready payload. */
export function useLoad<T>(loader: () => Promise<T>, deps: unknown[] = []) {
  const [state, setState] = useState<LoadState<T>>({ kind: "loading" });
  const loaderRef = useRef(loader);
  loaderRef.current = loader;
  const reload = useCallback(() => {
    setState({ kind: "loading" });
    loaderRef.current().then(
      (data) => setState({ kind: "ready", data }),
      (error: ApiError | Error) => {
        if (error instanceof ApiError && error.status === 423) {
          setState({ kind: "locked", error });
        } else {
          setState({ kind: "error", error });
        }
      },
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(reload, [reload]);
  return { state, reload, setState };
}

const KV_LABELS: Record<string, string> = {
  bot_id: "助手", name: "名称", title: "事项", outputs: "产出", tokens: "用量",
  tokens_used: "用量", cost: "费用", rank: "名次", week: "周次",
  saved_ratio: "节省比例", provider: "服务商", model: "模型", task: "任务",
  task_id: "任务", state: "状态", status: "状态", at: "时间", date: "日期",
  worked_bots: "工作的助手", jobs_done: "完成事项", blocked_or_tripped: "被拦下",
  pending_approvals: "等你处理", pending_count: "等你处理", text: "小结",
  current_item_id: "正在处理", mode: "方式", read_only: "只读",
};

/** Render a payload as human-labelled lines — never raw field dumps. */
export function HumanKv({ data }: { data: unknown }) {
  if (data === null || data === undefined) return null;
  if (Array.isArray(data)) {
    return (
      <ul className="a3-list">
        {data.map((item, i) => (
          <li key={i} className="a3-card"><HumanKv data={item} /></li>
        ))}
      </ul>
    );
  }
  if (typeof data === "object") {
    const rows = Object.entries(data as Record<string, unknown>).filter(
      ([k]) => k in KV_LABELS,
    );
    if (rows.length === 0) return <span>已加载，暂无可显示的明细。</span>;
    return (
      <ul className="a3-list">
        {rows.map(([k, v]) => (
          <li key={k} className="a3-card">
            <span className="a3-tag">{KV_LABELS[k]}</span>
            <span>{typeof v === "object" ? JSON.stringify(v) : String(v ?? "未知")}</span>
          </li>
        ))}
      </ul>
    );
  }
  return <span>{String(data)}</span>;
}

export function StateView(props: {
  state: LoadState<unknown>;
  empty?: boolean;
  emptyText?: string;
  children: React.ReactNode;
}) {
  const { state } = props;
  if (state.kind === "loading") {
    return <div className="wb-empty" role="status">正在加载…</div>;
  }
  if (state.kind === "locked") {
    return (
      <div className="wb-empty" role="alert">
        这一页已上锁，先在下方解锁后才能继续查看。
      </div>
    );
  }
  if (state.kind === "error") {
    return (
      <div className="wb-empty" role="alert">
        没能加载这一页：{state.error.message}。请检查网络后重试。
      </div>
    );
  }
  if (props.empty) {
    return <div className="wb-empty">{props.emptyText || "这里还没有内容。"}</div>;
  }
  return <>{props.children}</>;
}
