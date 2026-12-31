import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "fs";
import { resolve } from "path";
// File-preview lazy chunk build: independent ES module (own React)
// landing in ui2-clean/assets/, synced to ui2-workbench/assets/ by
// ui2-clean/sync-workbench.py and dynamic-imported same-origin from
// /ui2 only when a PDF / spreadsheet / CSV preview opens. The
// first-screen islands IIFE (vite.islands.config.ts) never imports
// this entry, so pdfjs-dist / read-excel-file / papaparse add zero
// first-screen weight. emptyOutDir stays false: sibling lazy chunks
// share ui2-clean/assets/.
//
// The pdf.js worker ships as pdfjs-dist's own prebuilt
// pdf.worker.min.mjs emitted verbatim as a sibling asset; the chunk
// resolves it relative to import.meta.url (vite ?worker would bake
// a root-absolute URL that breaks under the /ui2 mount).
function pdfWorkerAsset(): Plugin {
  return {
    name: "jarvis-pdf-worker-asset",
    generateBundle() {
      this.emitFile({
        type: "asset",
        fileName: "file-preview-pdf.worker.js",
        source: readFileSync(
          resolve(__dirname, "node_modules/pdfjs-dist/build/pdf.worker.min.mjs"),
        ),
      });
    },
  };
}
export default defineConfig({
  plugins: [react(), pdfWorkerAsset()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    assetsInlineLimit: 0,
    lib: {
      entry: resolve(__dirname, "src/workbench/file-preview-chunk.tsx"),
      formats: ["es"],
      fileName: () => "file-preview.js",
    },
  },
});
