// Single lazy-chunk entry for every on-demand workbench chunk.
//
// Gateway/desktop builds load chunks from assets/ next to index.html.
// The standalone single-file build (ui2-clean/build-standalone.py)
// inlines the same chunk sources and presets
// window.__JARVIS_LAZY__ = { "<chunk>.js": "<blob: url>" } before
// any loader runs, so a file:// copy with no neighbouring assets/
// folder still opens every surface instead of dying on
// "<file>.html/assets/secondary-islands.js" (Hughes 2026-12-21:
// menu/apps/settings clicks did nothing in the single file).
// One registry, one URL rule — loaders never compute paths again.
export function lazyChunkUrl(name: string): string {
  const preset = (window as unknown as {
    __JARVIS_LAZY__?: Record<string, string>;
  }).__JARVIS_LAZY__;
  if (preset && preset[name]) return preset[name];
  let base = window.location.pathname.replace(/\/index\.html$/, "/");
  if (!base.endsWith("/")) base += "/";
  return base + "assets/" + name;
}

export function lazyImport<T>(name: string): Promise<T> {
  return import(/* @vite-ignore */ lazyChunkUrl(name)) as Promise<T>;
}
