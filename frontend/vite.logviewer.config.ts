import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// Log viewer lazy chunk build: independent ES module (own React,
// @tanstack/react-virtual + anser) landing in ui2-clean/assets/,
// synced to ui2-workbench/assets/ by ui2-clean/sync-workbench.py
// and dynamic-imported same-origin from /ui2 only when a log face
// opens (settings audit log / task execution log modal). The
// first-screen islands IIFE (vite.islands.config.ts) never imports
// this entry, so the viewer adds zero first-screen weight.
// emptyOutDir stays false: sibling lazy chunks share
// ui2-clean/assets/.
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    assetsInlineLimit: 100000000,
    lib: {
      entry: resolve(__dirname, "src/workbench/log-viewer.tsx"),
      formats: ["es"],
      fileName: () => "log-viewer.js",
    },
  },
});
