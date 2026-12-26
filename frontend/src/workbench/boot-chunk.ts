// Boot mount fallback. The sole startup animation is boot-v5.js
// (Hughes 2026-12-26 picked preview v5), which replaces
// window.__JARVIS_BOOT_MOUNT__ after the host assignment
// (window.__JARVIS_BOOT_MOUNT__ = K0). This chunk is only the
// failure fallback: if the override asset cannot load, remove the
// overlay so the workbench (already initialising beneath) opens.
// Earlier boot implementations were deleted when replaced —
// no second reachable animation system remains.
export type BootMode = "on" | "off" | "simple";

export interface BootOptions {
  mascots: string[];
  mode: BootMode;
  overlay: HTMLElement;
}

export function mountBootAnimation(opts: BootOptions): () => void {
  const finish = () => {
    try { opts.overlay.remove(); } catch { /* already gone */ }
  };
  finish();
  return finish;
}
