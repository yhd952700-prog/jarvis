// Assist lazy chunk: pairing QR + fuzzy/pinyin mention ranking +
// selfmod proposal diff parsing + clipboard copy.
// uqr 0.1.3 (MIT, Copyright Project Nayuki / Anthony Fu) is the sole
// QR encoder; fuse.js 7.5.0 (Apache-2.0) is the sole fuzzy matcher;
// diff 9.0.0 (BSD-3-Clause, Copyright Kevin Decker) is
// the sole unified-diff parser; copy-to-clipboard 4.0.2 (MIT,
// Copyright sudodoki) is the sole clipboard writer (async
// Clipboard API with execCommand fallback for non-secure
// LAN/localhost contexts, prompt fallback stays off). Ships as a standalone ES chunk
// (ui2-clean/assets/assist.js, synced to ui2-workbench/assets/)
// dynamic-imported only when a pairing code is shown, an @mention
// query is typed, or a selfmod proposal diff is opened, so the
// first-screen islands bundle stays free of all three. No state
// authority lives here: the QR payload is the existing one-time
// pairing code text (backend pairing contract unchanged), ranking
// only orders host-provided employee names, and diff parsing only
// structures the backend-returned unified diff text for display.
import { renderSVG } from "uqr";
import Fuse from "fuse.js";
import { parsePatch } from "diff";
import copy from "copy-to-clipboard";

export function pairingQrDataUri(code: string): string {
  const svg = renderSVG(code, { border: 2 });
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}

export interface PinyinKeys { full: string; initials: string }

export function fuzzyRank(names: string[], query: string,
  limit: number,
  keys?: Record<string, PinyinKeys>): string[] {
  if (!query) return names.slice(0, limit);
  const q = query.toLowerCase();
  const rows = names.map((name) => ({
    name, full: keys?.[name]?.full || "",
    initials: keys?.[name]?.initials || "",
  }));
  const fuse = new Fuse(rows, {
    includeScore: true, threshold: 0.45, ignoreLocation: true,
    keys: [
      { name: "name", weight: 2 },
      { name: "full", weight: 1 },
      { name: "initials", weight: 1 },
    ],
  });
  return fuse.search(q, { limit }).map((r) => r.item.name);
}

export interface DiffLine {
  kind: "add" | "del" | "ctx";
  text: string;
}
export interface DiffFile {
  oldName: string;
  newName: string;
  hunks: { header: string; lines: DiffLine[] }[];
  added: number;
  removed: number;
}

export function parseDiff(text: string): DiffFile[] {
  if (!text || !text.trim()) return [];
  return parsePatch(text).map((file) => {
    let added = 0;
    let removed = 0;
    const hunks = file.hunks.map((hunk) => ({
      header: "@@ -" + hunk.oldStart + "," + hunk.oldLines
        + " +" + hunk.newStart + "," + hunk.newLines + " @@",
      lines: hunk.lines.map((line): DiffLine => {
        if (line.startsWith("+")) {
          added += 1;
          return { kind: "add" as const, text: line.slice(1) };
        }
        if (line.startsWith("-")) {
          removed += 1;
          return { kind: "del" as const, text: line.slice(1) };
        }
        return {
          kind: "ctx" as const,
          text: line.startsWith(" ") ? line.slice(1) : line,
        };
      }),
    }));
    return {
      oldName: file.oldFileName || "",
      newName: file.newFileName || "",
      hunks, added, removed,
    };
  });
}

export function copyText(text: string): Promise<boolean> {
  return copy(text);
}
