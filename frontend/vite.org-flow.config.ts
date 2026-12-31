import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// React Flow lazy chunk: standalone ES module (own React copy),
// dynamic-imported by the islands shell when the org surface opens.
// Lands in ui2-clean/assets/ and is synced to ui2-workbench/assets/
// by ui2-clean/sync-workbench.py. emptyOutDir stays false so sibling
// lazy chunks (Monaco/xterm slices) are never wiped by this build.
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/org-flow-chunk.tsx"),
      formats: ["es"],
      fileName: () => "org-flow.js",
    },
  },
});
