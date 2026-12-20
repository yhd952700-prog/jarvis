// File-preview lazy chunk: PDF / spreadsheet / CSV rendering inside
// the workbench results zone (Hughes 2026-12-19, frontend suggestion
// B slice A). Mature open source only, no home-grown parsers:
//   - pdfjs-dist 6.5.438 (Apache-2.0, Mozilla PDF.js) renders PDF
//     pages to canvas; its worker ships as a sibling asset.
//   - read-excel-file 9.3.30 (MIT, catamphetamine; transitive
//     fflate/saxen/unzipper-esm/worker-f, all MIT) parses .xlsx.
//   - papaparse 5.7.2 (MIT, Matthew Holt) parses .csv.
// This entry is built as an independent ES chunk
// (frontend/vite.file-preview.config.ts) into ui2-clean/assets/,
// synced to ui2-workbench/assets/ by ui2-clean/sync-workbench.py,
// and dynamic-imported same-origin from /ui2 only when a PDF /
// spreadsheet / CSV preview opens -- the first-screen islands IIFE
// never imports it, so it adds zero first-screen weight.
//
// Bytes authority stays with the backend: the host page fetches the
// file through JarvisAdapter.downloadFile (GET /v1/files/download,
// Authorization header, Space decided server-side) and hands this
// chunk the resulting blob URL. The chunk only parses/renders those
// bytes; it never fetches /v1 itself and fabricates nothing --
// parse failures surface as honest errors with a download fallback
// in the host. Preview caps (pages/rows/columns) are labelled with
// the real totals.
import React, { useEffect, useRef, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { getDocument, GlobalWorkerOptions } from "pdfjs-dist";
import readXlsxFile from "read-excel-file/universal-single-thread";
import Papa from "papaparse";

// Worker asset sits beside this chunk (emitted by the vite config
// from pdfjs-dist's own pdf.worker.min.mjs); resolve relative to
// the chunk URL so any same-origin mount path works.
GlobalWorkerOptions.workerSrc = new URL(
  /* @vite-ignore */ "./file-preview-pdf.worker.js",
  import.meta.url,
).href;

export type FilePreviewKind = "pdf" | "sheet" | "csv";

export interface FilePreviewProps {
  kind: FilePreviewKind;
  name: string;
  /** Blob URL of bytes already fetched via the adapter single
   * channel (GET /v1/files/download); owned/revoked by the host. */
  url: string;
}

const MAX_PDF_PAGES = 30;
const MAX_ROWS = 300;
const MAX_COLS = 40;

type Cell = string | number | boolean | Date | null;
interface SheetView {
  name: string;
  rows: Cell[][];
}

function cellLabel(value: Cell): string {
  if (value == null) return "";
  if (value instanceof Date) return value.toLocaleString();
  return String(value);
}

function TableView({ sheets }: { sheets: SheetView[] }) {
  const [active, setActive] = useState(0);
  const sheet = sheets[Math.min(active, sheets.length - 1)];
  if (!sheet || sheet.rows.length === 0) {
    return <div className="bc-note">表格是空的，没有可预览的行。</div>;
  }
  const rows = sheet.rows.slice(0, MAX_ROWS);
  const colCount = Math.min(
    MAX_COLS,
    rows.reduce((max, row) => Math.max(max, row.length), 0),
  );
  const totalCols = sheet.rows.reduce(
    (max, row) => Math.max(max, row.length),
    0,
  );
  return (
    <>
      {sheets.length > 1 && (
        <div className="bc-acts" role="tablist" aria-label="工作表">
          {sheets.map((s, i) => (
            <button
              key={s.name + "|" + i}
              type="button"
              role="tab"
              aria-selected={i === active}
              onClick={() => setActive(i)}
            >
              {s.name || "工作表 " + (i + 1)}
            </button>
          ))}
        </div>
      )}
      <div className="bc-term-out" data-file-preview="table">
        <table>
          <tbody>
            {rows.map((row, r) => (
              <tr key={r}>
                {Array.from({ length: colCount }, (_, c) => (
                  <td key={c}>{cellLabel(row[c] ?? null)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {(sheet.rows.length > MAX_ROWS || totalCols > MAX_COLS) && (
        <div className="bc-note">
          预览只显示前 {Math.min(MAX_ROWS, sheet.rows.length)} 行 ×{" "}
          {colCount} 列（共 {sheet.rows.length} 行 × {totalCols}{" "}
          列），完整内容请下载。
        </div>
      )}
    </>
  );
}

function PdfView({ url, name }: { url: string; name: string }) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [state, setState] = useState<{
    loading: boolean;
    error: string;
    pages: number;
    shown: number;
  }>({ loading: true, error: "", pages: 0, shown: 0 });
  useEffect(() => {
    let alive = true;
    let destroy: (() => void) | null = null;
    (async () => {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error("读取文件字节失败（" + resp.status + "）");
      const data = new Uint8Array(await resp.arrayBuffer());
      const task = getDocument({ data });
      const pdf = await task.promise;
      destroy = () => {
        void task.destroy();
      };
      if (!alive) return;
      const shown = Math.min(pdf.numPages, MAX_PDF_PAGES);
      setState({ loading: false, error: "", pages: pdf.numPages, shown });
      const host = hostRef.current;
      if (!host) return;
      host.replaceChildren();
      const width = Math.max(240, host.clientWidth || 640);
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      for (let n = 1; n <= shown; n++) {
        if (!alive) return;
        const page = await pdf.getPage(n);
        const base = page.getViewport({ scale: 1 });
        const viewport = page.getViewport({
          scale: (width / base.width) * dpr,
        });
        const canvas = document.createElement("canvas");
        canvas.width = Math.floor(viewport.width);
        canvas.height = Math.floor(viewport.height);
        canvas.style.width = "100%";
        canvas.style.display = "block";
        canvas.setAttribute("aria-label", name + " 第 " + n + " 页");
        host.appendChild(canvas);
        const ctx = canvas.getContext("2d");
        if (!ctx) throw new Error("浏览器不支持 canvas，无法渲染 PDF");
        await page.render({ canvas, canvasContext: ctx, viewport }).promise;
      }
    })().catch((err: unknown) => {
      if (alive) {
        setState({
          loading: false,
          error:
            "PDF 预览失败：" +
            (err instanceof Error ? err.message : String(err)) +
            "。可下载查看。",
          pages: 0,
          shown: 0,
        });
      }
    });
    return () => {
      alive = false;
      if (destroy) destroy();
    };
  }, [url, name]);
  return (
    <>
      {state.loading && <div className="bc-note">正在渲染 PDF…</div>}
      {state.error && (
        <div className="bc-err" role="alert">
          {state.error}
        </div>
      )}
      {!state.loading && !state.error && state.pages > 0 && (
        <div className="bc-note">
          共 {state.pages} 页
          {state.shown < state.pages
            ? "，预览只显示前 " + state.shown + " 页，完整内容请下载。"
            : "。"}
        </div>
      )}
      <div ref={hostRef} data-file-preview="pdf" />
    </>
  );
}

function FilePreviewView({ kind, name, url }: FilePreviewProps) {
  const [sheets, setSheets] = useState<SheetView[] | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  useEffect(() => {
    if (kind === "pdf") return;
    let alive = true;
    setSheets(null);
    setError("");
    setNote("");
    (async () => {
      const resp = await fetch(url);
      if (!resp.ok) throw new Error("读取文件字节失败（" + resp.status + "）");
      const blob = await resp.blob();
      if (kind === "sheet") {
        const parsed = await readXlsxFile(blob);
        if (!alive) return;
        setSheets(
          parsed.map((s) => ({ name: s.sheet, rows: s.data as Cell[][] })),
        );
      } else {
        const text = await blob.text();
        const parsed = Papa.parse<string[]>(text, {
          skipEmptyLines: "greedy",
        });
        if (!alive) return;
        if (parsed.data.length === 0 && parsed.errors.length > 0) {
          throw new Error(parsed.errors[0].message);
        }
        if (parsed.errors.length > 0) {
          setNote(
            "CSV 有 " +
              parsed.errors.length +
              " 处解析提示（首处：" +
              parsed.errors[0].message +
              "），已按可解析部分预览。",
          );
        }
        setSheets([{ name: "CSV", rows: parsed.data as Cell[][] }]);
      }
    })().catch((err: unknown) => {
      if (alive) {
        setError(
          (kind === "sheet" ? "表格" : "CSV") +
            "预览失败：" +
            (err instanceof Error ? err.message : String(err)) +
            "。可下载查看。",
        );
      }
    });
    return () => {
      alive = false;
    };
  }, [kind, url]);
  if (kind === "pdf") return <PdfView url={url} name={name} />;
  if (error) {
    return (
      <div className="bc-err" role="alert">
        {error}
      </div>
    );
  }
  if (!sheets) {
    return (
      <div className="bc-note">
        正在解析{kind === "sheet" ? "表格" : " CSV"}…
      </div>
    );
  }
  return (
    <>
      {note && <div className="bc-note">{note}</div>}
      <TableView sheets={sheets} />
    </>
  );
}

export interface FilePreviewHandle {
  update(props: FilePreviewProps): void;
  unmount(): void;
}

export function mount(
  el: HTMLElement,
  props: FilePreviewProps,
): FilePreviewHandle {
  const root: Root = createRoot(el);
  root.render(<FilePreviewView {...props} />);
  return {
    update(next: FilePreviewProps) {
      root.render(<FilePreviewView {...next} />);
    },
    unmount() {
      root.unmount();
    },
  };
}
