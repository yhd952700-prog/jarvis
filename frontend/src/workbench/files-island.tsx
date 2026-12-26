// Files / deliverables island: per-bot artifact cards + preview.
//
// Artifact-card presentation adapted from Paperclip artifacts
// (MIT, Copyright (c) 2025 Paperclip AI; upstream 76e93e69) and the
// preview-pane shape from OpenMausBot file-viewers (Apache-2.0,
// Copyright 2026 Milind Soni and OpenMausBot contributors; upstream
// a6a2b8b4, enterprise/ not read): a card per deliverable with its
// source, and one preview pane that renders by kind (image / text /
// pdf / sheet / csv / other) instead of dumping raw HTML. PDF /
// spreadsheet / CSV rendering lives in the lazy file-preview chunk
// (pdfjs-dist Apache-2.0, read-excel-file MIT, papaparse MIT;
// file-preview-chunk.tsx), dynamic-imported only when such a
// preview opens so the first-screen bundle stays parser-free. Rendered in JARVIS form with
// the existing bc-* classes — no upstream navigation or theme.
//
// State authority stays with the page store (botconsole cache) +
// JarvisAdapter single channels: artifacts come from the bot's real
// tasks/detail (listBotTasks/getTask), text preview from
// readFileContent (GET /v1/files/content), download/image/PDF/sheet/CSV
// bytes from downloadFile (GET /v1/files/download) handed to the
// preview as a blob URL -- the chunk parses those bytes only and
// never fetches /v1 itself. The trash section is a
// secondary entry inside this results zone (no new top-level nav):
// entries come from listTrash (GET /v1/files/trash, account/Space
// visibility decided server-side) and restore goes through
// restoreTrash (POST /v1/files/trash/{backup_id}/restore).
// Text/code preview renders in Monaco (MIT, monaco-editor 0.58.0),
// a lazy ES chunk under /ui2/assets/ dynamic-imported only when a
// text preview opens — never in the first-screen islands bundle.
// Content still arrives through readFileContent above, which now
// also returns the server-decided writable flag + sha256: when
// writable, the editor is editable and saving goes through the
// host's saveFileContent single channel (PUT /v1/files/content,
// Space gate + optimistic-concurrency base_sha256 server-side);
// when not writable (viewer / subtree / other account) it stays
// read-only and labels that honestly instead of faking a save. If
// the chunk fails to load, the plain-text preview remains.
// Permanent delete goes through purgeTrash / purgeAllTrash
// (POST /v1/files/trash/{backup_id}/purge and .../purge-all,
// both requiring explicit confirm server-side); the island arms
// a second confirmation before emitting either intent. No files / not connected is an honest empty state;
// nothing is fabricated. The island renders a structured snapshot
// and emits intents. No HTML-string channel, no component-local
// style.
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import { EmptyState, ErrorRetry, LoadingSkeleton, NotConnectedState, VerificationLine } from "./state-island";
import { lazyImport } from "./lazy-chunk";
import { RichTextMount } from "./rich-text-mount";

export type ArtifactKind =
  | "image"
  | "text"
  | "pdf"
  | "sheet"
  | "csv"
  | "link"
  | "other";

export interface IslandArtifact {
  name: string;
  url: string;
  path: string;
  from: string;
  size: number | null;
  kind: ArtifactKind;
}

export interface ArtifactPreview {
  name: string;
  path: string;
  size: number | null;
  kind: ArtifactKind;
  content: string;
  /** Server-issued sha256 of the loaded content (save concurrency). */
  sha256?: string;
  /** Server-decided writability; absent/false = read-only preview. */
  writable?: boolean;
  /** Blob URL of adapter-fetched bytes (image/pdf/sheet/csv). */
  blobUrl: string;
  loading: boolean;
  error: string;
}

export interface ArtifactSource {
  from: string;
  items: unknown[];
}

export interface TrashEntry {
  backupId: string;
  path: string;
  kind: string;
  deletedBy: string;
  /** Epoch seconds from the backend record; null when absent. */
  deletedAt: number | null;
  area: string;
}

export interface TrashSnapshot {
  open: boolean;
  loading: boolean;
  loaded: boolean;
  error: string;
  entries: TrashEntry[];
  restoringId: string;
  purgingId: string;
  emptying: boolean;
}

export interface FilesSnapshot {
  verification?: import("./state-island").VerificationSnap | null;
  // Host outcome projection (W1): result body (null = backend
  // returned none, shown honestly), its label and error, verbatim.
  outcome?: {
    resultText?: string | null;
    label?: string;
    error?: string | null;
  } | null;
  live: boolean;
  loading: boolean;
  error: string;
  /** Raw artifact lists from the bot's real tasks/detail steps;
   * normalization/dedup/kind derivation lives in this island. */
  sources: ArtifactSource[];
  preview: ArtifactPreview | null;
  trash: TrashSnapshot;
}

/** Paperclip-artifacts-style normalization: string or object items,
 * dedup by name|url|path, kind from extension, size when the
 * backend actually gave one (never invented). */
export function normalizeArtifacts(sources: ArtifactSource[]): IslandArtifact[] {
  const out: IslandArtifact[] = [];
  const seen = new Set<string>();
  for (const source of sources || []) {
    for (const item of source.items || []) {
      if (item == null) continue;
      let name = "";
      let url = "";
      let path = "";
      let size: number | null = null;
      if (typeof item === "string") {
        name = item;
        if (/^https?:\/\//.test(item)) url = item;
        else path = item;
      } else if (typeof item === "object") {
        const a = item as Record<string, unknown>;
        name = String(a.name || a.title || a.path || a.file || a.url || "成果");
        url = String(
          a.url || a.href ||
            (/^https?:\/\//.test(String(a.path || "")) ? a.path : "") || "",
        );
        path = url ? "" : String(a.path || a.file || "");
        const rawSize = a.size != null ? a.size : a.bytes;
        size = rawSize == null ? null : Number(rawSize);
      } else {
        continue;
      }
      const key = name + "|" + url + "|" + path;
      if (!name || seen.has(key)) continue;
      seen.add(key);
      const ext = (name.split(".").pop() || "").toLowerCase();
      const kind: ArtifactKind = url
        ? "link"
        : /^(png|jpe?g|gif|webp|svg|bmp)$/.test(ext)
          ? "image"
          : ext === "pdf"
            ? "pdf"
            : ext === "xlsx"
              ? "sheet"
              : ext === "csv"
                ? "csv"
                : /^(txt|md|json|log|py|js|ts|tsx|html|css|ya?ml|toml|sh)$/.test(ext)
                  ? "text"
                  : "other";
      out.push({ name, url, path, from: source.from, size, kind });
    }
  }
  return out;
}

export interface FilesBridge {
  // Formatting single authority: host JarvisFormat (Intl), same channel
  // pattern as UsageBridge.formatCents. No island-local formatters.
  formatBytes(size: number | null): string;
  formatDateTime(epoch: number | null): string;
  onView(artifact: IslandArtifact): void;
  /** Save edited preview text via the host adapter single channel
   * (PUT /v1/files/content). Resolves on server success; rejects
   * with a human message (e.g. 409 changed-by-someone-else). */
  onSavePreview(text: string): Promise<void>;
  onDownload(artifact: IslandArtifact): void;
  onOpen(artifact: IslandArtifact): void;
  onClosePreview(): void;
  onTrashToggle(): void;
  onTrashRefresh(): void;
  onTrashRestore(entry: TrashEntry): void;
  onTrashPurge(entry: TrashEntry): void;
  onTrashEmpty(): void;
}

const KIND_LABEL: Record<ArtifactKind, string> = {
  image: "图片",
  text: "文本",
  pdf: "PDF",
  sheet: "表格",
  csv: "CSV 表格",
  link: "链接",
  other: "文件",
};

interface FilePreviewHandle {
  update(props: { kind: string; name: string; url: string }): void;
  unmount(): void;
}
interface FilePreviewModule {
  mount: (
    el: HTMLElement,
    props: { kind: string; name: string; url: string },
  ) => FilePreviewHandle;
}
let filePreviewModule: Promise<FilePreviewModule> | null = null;
function loadFilePreview(): Promise<FilePreviewModule> {
  if (!filePreviewModule) {
    filePreviewModule = lazyImport<FilePreviewModule>(
      "file-preview.js",
    ).catch((err) => {
      filePreviewModule = null;
      throw err;
    });
  }
  return filePreviewModule;
}

/** Host for the lazy file-preview chunk (own React, mount/update/
 * unmount). Load failure is an honest error with the download
 * fallback still available in the card actions -- never a fake
 * preview. */
function FilePreviewHost({ preview }: { preview: ArtifactPreview }) {
  const hostRef = React.useRef<HTMLDivElement | null>(null);
  const handleRef = React.useRef<FilePreviewHandle | null>(null);
  const [failed, setFailed] = React.useState("");
  const propsRef = React.useRef(preview);
  propsRef.current = preview;
  React.useEffect(() => {
    let alive = true;
    loadFilePreview()
      .then((mod) => {
        if (!alive || !hostRef.current) return;
        const p = propsRef.current;
        handleRef.current = mod.mount(hostRef.current, {
          kind: p.kind,
          name: p.name,
          url: p.blobUrl,
        });
      })
      .catch((err: unknown) => {
        if (alive) {
          setFailed(
            "预览组件加载失败：" +
              (err instanceof Error ? err.message : String(err)) +
              "。可下载查看。",
          );
        }
      });
    return () => {
      alive = false;
      handleRef.current?.unmount();
      handleRef.current = null;
    };
  }, []);
  React.useEffect(() => {
    handleRef.current?.update({
      kind: preview.kind,
      name: preview.name,
      url: preview.blobUrl,
    });
  }, [preview.kind, preview.name, preview.blobUrl]);
  if (failed) {
    return (
      <div className="bc-err" role="alert">
        {failed}
      </div>
    );
  }
  return <div ref={hostRef} data-bc-zone="file-preview" />;
}

const PREVIEW_CAP = 8000;

/** Same-origin URL of the lazy Monaco chunk. The workbench is
 * served under /ui2/ (ui2-workbench/assets/); other mounts fall
 * back to a document-relative assets/ path. */
export function resolveMonacoChunkUrl(
  loc: { pathname: string; href: string } = window.location,
): string {
  const marker = "/ui2/";
  const idx = loc.pathname.indexOf(marker);
  if (idx >= 0) {
    return loc.pathname.slice(0, idx + marker.length) + "assets/monaco.js";
  }
  if (loc.pathname.endsWith("/ui2")) {
    return loc.pathname + "/assets/monaco.js";
  }
  return new URL("assets/monaco.js", loc.href).href;
}

interface MonacoChunkModule {
  mount(
    el: HTMLElement,
    props: { name?: string; path?: string; content?: string },
    bridge?: Record<string, unknown>,
  ): Promise<{
    dispose(): void;
    save(): Promise<boolean>;
    readonly readOnly: boolean;
  }>;
}

function MonacoPreview({
  preview,
  bridge,
}: {
  preview: ArtifactPreview;
  bridge: FilesBridge;
}) {
  const hostRef = React.useRef<HTMLDivElement | null>(null);
  const handleRef = React.useRef<{
    dispose(): void;
    save(): Promise<boolean>;
    readonly readOnly: boolean;
  } | null>(null);
  const [state, setState] = React.useState<"loading" | "ready" | "failed">(
    "loading",
  );
  const [dirty, setDirty] = React.useState(false);
  const [saving, setSaving] = React.useState(false);
  const [saveMsg, setSaveMsg] = React.useState("");
  const editable = !!preview.writable && !!preview.sha256;
  const capped = preview.content.length > PREVIEW_CAP;
  React.useEffect(() => {
    let cancelled = false;
    let handle: {
      dispose(): void;
      save(): Promise<boolean>;
      readonly readOnly: boolean;
    } | null = null;
    setState("loading");
    setDirty(false);
    setSaveMsg("");
    import(/* @vite-ignore */ resolveMonacoChunkUrl())
      .then((mod: MonacoChunkModule) => {
        if (cancelled || !hostRef.current) return null;
        return mod.mount(
          hostRef.current,
          {
            name: preview.name,
            path: preview.path,
            content: preview.content,
          },
          editable
            ? {
                onSave: (text: string) => bridge.onSavePreview(text),
                onDirtyChange: (d: boolean) => {
                  setDirty(d);
                  if (d) setSaveMsg("");
                },
                onError: (m: string) => setSaveMsg("保存失败：" + m),
              }
            : {},
        );
      })
      .then((h) => {
        if (cancelled) {
          h?.dispose();
          return;
        }
        handle = h;
        handleRef.current = h;
        if (h) setState("ready");
      })
      .catch(() => {
        if (!cancelled) setState("failed");
      });
    return () => {
      cancelled = true;
      handle?.dispose();
      if (handleRef.current === handle) handleRef.current = null;
    };
    // bridge identity changes per host render; the save closure only
    // needs the current preview, which the host reads from its own
    // state at call time.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [preview.name, preview.path, preview.content, editable]);
  const doSave = () => {
    const h = handleRef.current;
    if (!h || saving) return;
    setSaving(true);
    setSaveMsg("");
    h.save()
      .then((did) => {
        if (did) setSaveMsg("已保存到服务端文件。");
      })
      .catch((err: unknown) =>
        setSaveMsg(
          "保存失败：" + (err instanceof Error ? err.message : String(err)),
        ),
      )
      .then(() => setSaving(false));
  };
  if (state === "failed") {
    return (
      <>
        <div className="bc-term-out">
          {capped ? preview.content.slice(0, PREVIEW_CAP) : preview.content}
        </div>
        <div className="bc-note">
          代码编辑器加载失败，已显示纯文本预览
          {capped ? `（前 ${PREVIEW_CAP} 字，完整内容请下载）` : ""}。
        </div>
      </>
    );
  }
  return (
    <>
      <div
        ref={hostRef}
        className="bc-monaco"
        role="region"
        aria-label={`代码预览：${preview.name}`}
      />
      <div className="bc-note">
        {state === "loading"
          ? "正在加载代码编辑器…"
          : editable
            ? dirty
              ? "有未保存修改：点「保存」或按 Ctrl+S 原地保存到服务端文件（保存前服务端会核对文件未被他人改动）。"
              : "可编辑：修改后点「保存」或按 Ctrl+S 原地保存到服务端文件。"
            : "只读预览：当前账号对这个文件只有读权限（只读成员或他人空间），修改请下载后处理。"}
        {saveMsg ? " " + saveMsg : ""}
      </div>
      {editable && state === "ready" && (
        <div className="bc-acts">
          <button type="button" disabled={!dirty || saving} onClick={doSave}>
            {saving ? "保存中…" : "保存"}
          </button>
        </div>
      )}
    </>
  );
}

function PreviewView({
  preview,
  bridge,
}: {
  preview: ArtifactPreview;
  bridge: FilesBridge;
}) {
  return (
    <div className="bc-item">
      <b>{preview.name}</b>
      <small>
        {KIND_LABEL[preview.kind]}
        {bridge.formatBytes(preview.size) ? " · " + bridge.formatBytes(preview.size) : ""}
        {preview.path ? " · " + preview.path : ""}
      </small>
      {preview.loading ? (
        <LoadingSkeleton label="正在读取预览…" rows={2} className="bc-note" />
      ) : preview.error ? (
        <ErrorRetry className="bc-err" text={preview.error} />
      ) : preview.kind === "image" && preview.blobUrl ? (
        <img className="frame" alt={preview.name} src={preview.blobUrl} />
      ) : (preview.kind === "pdf" ||
          preview.kind === "sheet" ||
          preview.kind === "csv") &&
        preview.blobUrl ? (
        <FilePreviewHost preview={preview} />
      ) : preview.content || preview.kind === "text" ? (
        <MonacoPreview preview={preview} bridge={bridge} />
      ) : (
        <div className="bc-note">后端未返回可预览内容，可下载查看。</div>
      )}
      <div className="bc-acts">
        <button type="button" onClick={() => bridge.onClosePreview()}>
          关闭预览
        </button>
      </div>
    </div>
  );
}

function TrashView({
  live,
  trash,
  bridge,
}: {
  live: boolean;
  trash: TrashSnapshot;
  bridge: FilesBridge;
}) {
  const [confirm, setConfirm] = React.useState("");
  const busy = !!trash.restoringId || !!trash.purgingId || trash.emptying;
  const count =
    trash.loaded && trash.entries.length > 0
      ? "（" + trash.entries.length + "）"
      : "";
  return (
    <div className="bc-item" data-bc-zone="trash">
      <div className="bc-acts">
        <button
          type="button"
          aria-expanded={trash.open}
          onClick={() => bridge.onTrashToggle()}
        >
          {trash.open ? "收起回收站" : "回收站" + count}
        </button>
        {trash.open && live && (
          <button
            type="button"
            disabled={trash.loading}
            onClick={() => bridge.onTrashRefresh()}
          >
            {trash.loading ? "读取中…" : "刷新回收站"}
          </button>
        )}
        {trash.open && live && trash.entries.length > 0 &&
          (confirm === "empty" ? (
            <>
              <button className="bc-danger"
                type="button"
                disabled={busy}
                onClick={() => {
                  setConfirm("");
                  bridge.onTrashEmpty();
                }}
              >
                {trash.emptying
                  ? "清空中…"
                  : "确认清空（" + trash.entries.length + " 条，不可恢复）"}
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => setConfirm("")}
              >
                取消
              </button>
            </>
          ) : (
            <button className="bc-danger"
              type="button"
              disabled={busy}
              onClick={() => setConfirm("empty")}
            >
              {trash.emptying ? "清空中…" : "清空回收站"}
            </button>
          ))}
      </div>
      {trash.open &&
        (!live ? (
          <NotConnectedState className="bc-note"
            text="回收站连接后显示。删除经审批执行后，文件会先移进回收站，可在这里恢复。" />
        ) : trash.loading && !trash.loaded ? (
          <LoadingSkeleton label="正在读取回收站…" rows={2} className="bc-note" />
        ) : trash.error ? (
          <ErrorRetry className="bc-err" text={trash.error}
            onRetry={() => bridge.onTrashRefresh()} />
        ) : trash.entries.length === 0 ? (
          <EmptyState className="bc-note"
            text="回收站是空的。删除经审批执行后，文件会先移进回收站，可在这里恢复到原位置。" />
        ) : (
          <>
            {trash.entries.map((entry) => {
              const name =
                entry.path.split("/").filter(Boolean).pop() || entry.path;
              const when = bridge.formatDateTime(entry.deletedAt);
              const restoring = trash.restoringId === entry.backupId;
              const purging = trash.purgingId === entry.backupId;
              const confirmingRestore = confirm === "restore:" + entry.backupId;
              const confirmingPurge = confirm === "purge:" + entry.backupId;
              return (
                <div className="bc-item" key={entry.backupId}>
                  <b>{name}</b>
                  <small>
                    {entry.kind || "文件"}
                    {entry.path ? " · " + entry.path : ""}
                    {entry.deletedBy ? " · 删除人：" + entry.deletedBy : ""}
                    {when ? " · " + when : ""}
                  </small>
                  <div className="bc-acts">
                    {confirmingRestore ? (
                      <>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setConfirm("");
                            bridge.onTrashRestore(entry);
                          }}
                        >
                          {restoring ? "恢复中…" : "确认恢复到原位置"}
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => setConfirm("")}
                        >
                          取消
                        </button>
                      </>
                    ) : confirmingPurge ? (
                      <>
                        <button className="bc-danger"
                          type="button"
                          disabled={busy}
                          onClick={() => {
                            setConfirm("");
                            bridge.onTrashPurge(entry);
                          }}
                        >
                          {purging ? "彻底删除中…" : "确认彻底删除（不可恢复）"}
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => setConfirm("")}
                        >
                          取消
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => setConfirm("restore:" + entry.backupId)}
                        >
                          {restoring ? "恢复中…" : "恢复"}
                        </button>
                        <button className="bc-danger"
                          type="button"
                          disabled={busy}
                          onClick={() => setConfirm("purge:" + entry.backupId)}
                        >
                          {purging ? "彻底删除中…" : "彻底删除"}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
            <div className="bc-note">
              恢复会把文件移回原位置；原位置已有同名文件时后端会拒绝，先改名或移走它再恢复。彻底删除不可恢复，删前会再确认一次；清空只删你有权删的条目，只读共享条目会跳过并如实报数。
            </div>
          </>
        ))}
    </div>
  );
}

export function FilesIslandView({
  snap,
  bridge,
}: {
  snap: FilesSnapshot;
  bridge: FilesBridge;
}) {
  const artifacts = normalizeArtifacts(snap.sources);
  const resultText = snap.outcome?.resultText;
  return (
    <section className="bc-sec" data-bc-zone="results">
      <div className="bc-sec-head"><h4>成果</h4></div>
      <VerificationLine snap={snap.verification} />
      {snap.live && snap.outcome && (
        <>
          {resultText ? (
            <div className="bc-item">
              <RichTextMount text={resultText} />
            </div>
          ) : (
            <div className="bc-note">后端未返回成果正文</div>
          )}
          {snap.outcome.error && (
            <div className="bc-err" role="alert">{snap.outcome.error}</div>
          )}
        </>
      )}
      {!snap.live ? (
        <NotConnectedState className="bc-note"
          text="成果连接后显示在这里，不显示假成果。" />
      ) : snap.loading && artifacts.length === 0 && !resultText ? (
        <LoadingSkeleton label="正在读取成果…" rows={2} className="bc-note" />
      ) : artifacts.length === 0 && !resultText ? (
        <EmptyState className="bc-note" title="还没有成果"
          text="任务产出的文件会沉淀在这里，点成果名可查看。" />
      ) : (
        artifacts.map((a, i) => (
          <div className="bc-item" key={a.name + "|" + a.path + "|" + a.url + "|" + i}>
            {a.url || a.path ? (
              <button type="button" className="work-task-open"
                title="查看成果"
                aria-label={"查看成果「" + a.name + "」"}
                onClick={() => (a.url ? bridge.onOpen(a) : bridge.onView(a))}>
                <span>{a.name}</span>
                <span aria-hidden="true">›</span>
              </button>
            ) : <b>{a.name}</b>}
            <small>
              {KIND_LABEL[a.kind]}
              {bridge.formatBytes(a.size) ? " · " + bridge.formatBytes(a.size) : ""}
              {" · 来自：" + a.from}
            </small>
            <div className="bc-acts">
              {a.url ? (
                <button type="button" onClick={() => bridge.onOpen(a)}>
                  打开链接
                </button>
              ) : a.path ? (
                <>
                  <button type="button" onClick={() => bridge.onView(a)}>
                    查看
                  </button>
                  <button type="button" onClick={() => bridge.onDownload(a)}>
                    下载
                  </button>
                </>
              ) : (
                <span className="bc-note">后端未给可打开链接或文件路径</span>
              )}
            </div>
          </div>
        ))
      )}
      {snap.error && (
        <div className="bc-err" role="alert">
          {snap.error}
        </div>
      )}
      {snap.preview && <PreviewView preview={snap.preview} bridge={bridge} />}
      {/* 定版右区无回收站入口（Hughes 2026-12-19 红框定版）：
          回收站底层接口与 TrashView 保留，入口不在右区呈现。 */}
    </section>
  );
}

const roots = new Map<string, Root>();
export function renderFilesIsland(
  id: string,
  snap: FilesSnapshot,
  bridge: FilesBridge,
): boolean {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) {
    try {
      root.unmount();
    } catch {
      /* already gone */
    }
    roots.delete(id);
    root = undefined;
  }
  if (!root || (root as any)._jcEl !== el) {
    if (root) {
      try {
        root.unmount();
      } catch {
        /* container already replaced */
      }
    }
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  root.render(<FilesIslandView snap={snap} bridge={bridge} />);
  return true;
}
