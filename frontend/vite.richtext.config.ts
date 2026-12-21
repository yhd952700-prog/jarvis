import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// Rich-text lazy chunk build: independent ES module (own React,
// react-markdown + remark-gfm + rehype-highlight) landing in
// ui2-clean/assets/, synced to ui2-workbench/assets/ by
// ui2-clean/sync-workbench.py and dynamic-imported same-origin
// from /ui2 only when a rich surface (chat / kind card / task
// review) first mounts. The first-screen islands IIFE
// (vite.islands.config.ts) imports this entry type-only, so the
// Markdown stack adds zero first-screen weight.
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
      entry: resolve(__dirname, "src/workbench/rich-text.tsx"),
      formats: ["es"],
      fileName: () => "rich-text.js",
    },
  },
});
