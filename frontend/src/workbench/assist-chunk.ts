// Assist lazy chunk: pairing QR + fuzzy mention ranking.
// uqr 0.1.3 (MIT, Copyright Project Nayuki / Anthony Fu) is the sole
// QR encoder; fuse.js 7.5.0 (Apache-2.0) is the sole fuzzy matcher.
// Ships as a standalone ES chunk (ui2-clean/assets/assist.js, synced
// to ui2-workbench/assets/) dynamic-imported only when a pairing code
// is shown or an @mention query is typed, so the first-screen islands
// bundle stays free of both. No state authority lives here: the QR
// payload is the existing one-time pairing code text (backend pairing
// contract unchanged, no deep link is invented) and fuzzy ranking only
// orders the host-provided employee names.
import { renderSVG } from "uqr";
import Fuse from "fuse.js";

export function pairingQrDataUri(code: string): string {
  const svg = renderSVG(code, { border: 2 });
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}

export function fuzzyRank(names: string[], query: string,
  limit: number): string[] {
  if (!query) return names.slice(0, limit);
  const fuse = new Fuse(names, {
    includeScore: true, threshold: 0.45, ignoreLocation: true,
  });
  return fuse.search(query, { limit }).map((r) => r.item);
}
