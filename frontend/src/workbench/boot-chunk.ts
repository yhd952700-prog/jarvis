// Boot mount fallback (Hughes 2026-12-21 mascot-family override).
// The sole startup animation is
// jarvis-mascot-family-boot-override.js, which replaces
// window.__JARVIS_BOOT_MOUNT__ after the host assignment
// (window.__JARVIS_BOOT_MOUNT__ = K0). This chunk is only the
// failure fallback: if the override asset cannot load, remove the
// overlay so the workbench (already initialising beneath) opens.
// The previous anime.js + tsParticles implementation was deleted
// with this change — no second reachable animation system remains.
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
