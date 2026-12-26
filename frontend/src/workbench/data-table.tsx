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
export interface DataTableProps<T> {
  ariaLabel: string;
  data: T[];
  columns: ColumnDef<T, any>[];
  getRowId: (row: T) => string;
  filterPlaceholder?: string;
  pageSize?: number;
  emptyText?: string;
  // Bulk actions render only when selectable rows exist; the callback
  // receives selected row ids and must route through the adapter.
  bulkActions?: { label: string; onRun: (ids: string[]) => void }[];
  selectable?: (row: T) => boolean;
}

export function DataTable<T>(props: DataTableProps<T>) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [filter, setFilter] = useState("");
  const [selection, setSelection] = useState<RowSelectionState>({});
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
            disabled={!selectedIds.length}
            onClick={() => { a.onRun(selectedIds); setSelection({}); }}>
            {a.label}{selectedIds.length ? "（" + selectedIds.length + "）" : ""}
          </button>
        ))}
        <span className="sub">共 {table.getFilteredRowModel().rows.length} 条</span>
      </div>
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
