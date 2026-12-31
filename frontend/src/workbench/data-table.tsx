// Sole data-table authority for the workbench (task / usage / audit).
//
// Engine: TanStack Table v8 (@tanstack/react-table, MIT, Copyright
// Tanner Linsley) — headless sorting / filtering / pagination / row
// selection; JARVIS renders it with the existing card/chip classes and
// the .jc-table rules in the single author stylesheet. Replaces the
// hand-written task work-row list, usage Line rows and the audit
// count-only line; no second table implementation may be added.
// State authority stays with the page store + adapter snapshots: this
// component holds only view state (sort/filter/page/selection) and
// emits bulk intents through the caller's callback; the server remains
// the permission authority for every bulk action.
import React, { useMemo, useState } from "react";
import {
  flexRender, getCoreRowModel, getFilteredRowModel,
  getPaginationRowModel, getSortedRowModel, useReactTable,
  type ColumnDef, type RowSelectionState, type SortingState,
} from "@tanstack/react-table";
import { EmptyState } from "./state-island";

export type { ColumnDef };
// Batch partial-success result shape (backend spec src/common/batch_result.py):
// never a bare success/failure — counts plus per-item error/retryable.
export interface BatchItemResult {
  id: string; status: "ok" | "error" | "skipped";
  error?: string | null; retryable?: boolean;
}
export interface BatchResult {
  status: "success" | "failure" | "partial" | "empty";
  total: number; succeeded: number; failed: number; skipped: number;
  items: BatchItemResult[]; retryableIds?: string[];
}
export interface DataTableProps<T> {
  ariaLabel: string;
  data: T[];
  columns: ColumnDef<T, any>[];
  getRowId: (row: T) => string;
  filterPlaceholder?: string;
  pageSize?: number;
  emptyText?: string;
  // Long-list contract (backend spec src/common/pagination.py): when the
  // server total exceeds loaded rows the truncation is stated, never
  // silent, and 加载更多 fetches the next offset page via the caller.
  serverTotal?: number | null;
  hasMore?: boolean;
  loadingMore?: boolean;
  onLoadMore?: () => void;
  // Bulk actions render only when selectable rows exist; the callback
  // receives selected row ids and must route through the adapter. It may
  // return a BatchResult, rendered as the partial-success surface below.
  // Confirm-first bulk flow: host re-renders remount this table and
  // selection resets, so a pending confirmation count keeps the
  // button enabled for the confirming second click (ids held host-side).
  confirmCount?: number;
  // Host-persisted batch result (survives island remount on refresh).
  externalBatch?: { label: string; result: BatchResult } | null;
  onRetryExternal?: (ids: string[]) => void;
  onCloseExternal?: () => void;
  bulkActions?: {
    label: string;
    onRun: (ids: string[]) => Promise<BatchResult | void> | BatchResult | void;
  }[];
  selectable?: (row: T) => boolean;
}

export function DataTable<T>(props: DataTableProps<T>) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [filter, setFilter] = useState("");
  const [selection, setSelection] = useState<RowSelectionState>({});
  const [batch, setBatch] = useState<{
    label: string; result: BatchResult;
    onRun: (ids: string[]) => Promise<BatchResult | void> | BatchResult | void;
  } | null>(null);
  const [batchBusy, setBatchBusy] = useState(false);
  const runBulk = async (
    a: NonNullable<DataTableProps<T>["bulkActions"]>[number], ids: string[],
  ) => {
    if ((!ids.length && !props.confirmCount) || batchBusy) return;
    setBatchBusy(true);
    try {
      const r = await a.onRun(ids);
      if (r && typeof r === "object" && "items" in r) {
        setBatch({ label: a.label, result: r, onRun: a.onRun });
        // Full success clears; partial keeps failed rows selected.
        const keep: RowSelectionState = {};
        r.items.filter((i) => i.status === "error")
          .forEach((i) => { keep[i.id] = true; });
        setSelection(keep);
      }
      // Void actions (e.g. confirm-first) keep selection so the
      // confirming second click still sees the same ids.
    } finally { setBatchBusy(false); }
  };
  const columns = useMemo<ColumnDef<T, any>[]>(() => {
    if (!props.bulkActions?.length) return props.columns;
    const selectCol: ColumnDef<T, any> = {
      id: "__select", enableSorting: false, enableGlobalFilter: false,
      header: ({ table }) => (
        <input type="checkbox" aria-label="全选本页"
          checked={table.getIsAllPageRowsSelected()}
          onChange={table.getToggleAllPageRowsSelectedHandler()} />
      ),
      cell: ({ row }) => (
        <input type="checkbox" aria-label="选择行"
          disabled={!row.getCanSelect()}
          checked={row.getIsSelected()}
          onChange={row.getToggleSelectedHandler()} />
      ),
    };
    return [selectCol, ...props.columns];
  }, [props.columns, props.bulkActions]);
  const table = useReactTable({
    data: props.data, columns,
    state: { sorting, globalFilter: filter, rowSelection: selection },
    onSortingChange: setSorting, onGlobalFilterChange: setFilter,
    onRowSelectionChange: setSelection,
    getRowId: (row) => props.getRowId(row),
    enableRowSelection: (row) =>
      props.selectable ? props.selectable(row.original) : true,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: props.pageSize ?? 10 } },
  });
  const selectedIds = Object.keys(selection).filter((k) => selection[k]);
  const pageCount = table.getPageCount();
  return (
    <div className="jc-table-wrap">
      <div className="work-form" role="group" aria-label={props.ariaLabel + "工具栏"}>
        <input type="search" value={filter}
          aria-label={props.ariaLabel + "筛选"}
          placeholder={props.filterPlaceholder ?? "筛选…"}
          onChange={(e) => { setFilter(e.target.value); table.setPageIndex(0); }} />
        {(props.bulkActions ?? []).map((a) => (
          <button key={a.label} className="chip" type="button"
            disabled={(!selectedIds.length && !props.confirmCount) || batchBusy}
            aria-busy={batchBusy || undefined}
            onClick={() => void runBulk(a, selectedIds)}>
            {a.label}{selectedIds.length ? "（" + selectedIds.length + "）"
              : props.confirmCount ? "（确认" + props.confirmCount + "）" : ""}
          </button>
        ))}
        <span className="sub" role="status">
          {props.serverTotal != null && props.serverTotal > props.data.length
            ? `共 ${props.serverTotal} 条，已加载 ${props.data.length} 条，未加载完`
            : `共 ${table.getFilteredRowModel().rows.length} 条`}
        </span>
        {props.hasMore && props.onLoadMore && (
          <button className="chip" type="button"
            disabled={!!props.loadingMore}
            aria-busy={props.loadingMore || undefined}
            onClick={() => props.onLoadMore?.()}>
            {props.loadingMore ? "加载中…" : "加载更多"}
          </button>
        )}
      </div>
      {(batch || props.externalBatch) && (() => {
        const shown = batch ?? {
          label: props.externalBatch!.label,
          result: props.externalBatch!.result,
          onRun: async (ids: string[]) => { props.onRetryExternal?.(ids); },
        };
        return (
        <div className="sub" role={shown.result.failed ? "alert" : "status"}
          aria-label={shown.label + "结果"}>
          {shown.label}：成功 {shown.result.succeeded}
          {shown.result.failed ? `，失败 ${shown.result.failed}` : ""}
          {shown.result.skipped ? `，跳过 ${shown.result.skipped}` : ""}
          （共 {shown.result.total}）
          {shown.result.items.filter((i) => i.status === "error").map((i) => (
            <div key={i.id}>{i.id}：{i.error || "失败"}</div>
          ))}
          {(shown.result.retryableIds?.length ?? 0) > 0 && (
            <button className="chip" type="button" disabled={batchBusy}
              onClick={() => void runBulk(
                { label: shown.label, onRun: shown.onRun },
                shown.result.retryableIds ?? [])}>
              重试失败项（{shown.result.retryableIds?.length}）
            </button>
          )}
          <button className="chip" type="button"
            onClick={() => { setBatch(null); props.onCloseExternal?.(); }}>关闭结果</button>
        </div>
        );
      })()}
      {!table.getFilteredRowModel().rows.length ? (
        <EmptyState className="sub" text={props.emptyText ?? "暂无数据。"} />
      ) : (
        <div className="jc-table-scroll">
          <table className="jc-table" aria-label={props.ariaLabel}>
            <thead>
              {table.getHeaderGroups().map((hg) => (
                <tr key={hg.id}>
                  {hg.headers.map((h) => (
                    <th key={h.id} scope="col"
                      aria-sort={h.column.getIsSorted() === "asc" ? "ascending"
                        : h.column.getIsSorted() === "desc" ? "descending" : undefined}>
                      {h.column.getCanSort() ? (
                        <button type="button" className="jc-th-sort"
                          onClick={h.column.getToggleSortingHandler()}>
                          {flexRender(h.column.columnDef.header, h.getContext())}
                          {h.column.getIsSorted() === "asc" ? " ↑"
                            : h.column.getIsSorted() === "desc" ? " ↓" : ""}
                        </button>
                      ) : flexRender(h.column.columnDef.header, h.getContext())}
                    </th>
                  ))}
                </tr>
              ))}
            </thead>
            <tbody>
              {table.getRowModel().rows.map((row) => (
                <tr key={row.id} aria-selected={row.getIsSelected() || undefined}>
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id}>
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pageCount > 1 && (
        <div className="work-form" role="group" aria-label={props.ariaLabel + "分页"}>
          <button className="chip" type="button"
            disabled={!table.getCanPreviousPage()}
            onClick={() => table.previousPage()}>上一页</button>
          <span className="sub">
            第 {table.getState().pagination.pageIndex + 1} / {pageCount} 页
          </span>
          <button className="chip" type="button"
            disabled={!table.getCanNextPage()}
            onClick={() => table.nextPage()}>下一页</button>
        </div>
      )}
    </div>
  );
}
