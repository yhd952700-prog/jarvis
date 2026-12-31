import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// xterm lazy chunk build: independent ES module (own React) landing
// in ui2-clean/assets/, synced to ui2-workbench/assets/ by
// ui2-clean/sync-workbench.py and dynamic-imported same-origin from
// /ui2 only when the right-zone terminal face opens. The first-screen
// islands IIFE (vite.islands.config.ts) never imports this entry, so
// xterm adds zero first-screen weight. emptyOutDir stays false:
// sibling lazy chunks share ui2-clean/assets/.
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    assetsInlineLimit: 100000000,
    lib: {
      entry: resolve(__dirname, "src/workbench/xterm-terminal.tsx"),
      formats: ["es"],
      fileName: () => "xterm-terminal.js",
    },
  },
});
