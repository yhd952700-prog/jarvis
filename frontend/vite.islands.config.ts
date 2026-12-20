import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// Workbench islands build: React component layer bundled for inlining into
// ui2-clean/index.html by scripts/inject-islands.mjs (single-file delivery
// kept; source of truth is frontend/src/workbench, never hand-edit bundle).
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: "dist-islands",
    emptyOutDir: true,
    minify: "esbuild",
    // 与 frontend/gates/perf-budget.json islands_bundle_raw_bytes(405000)
    // 对齐的构建期警戒线；真正阻断在 scripts/frontend_gates.py budget。
    chunkSizeWarningLimit: 395,
    lib: { entry: resolve(__dirname, "src/workbench/entry.ts"), formats: ["iife"], name: "JarvisIslandsBundle", fileName: () => "islands.js" },
  },
});
