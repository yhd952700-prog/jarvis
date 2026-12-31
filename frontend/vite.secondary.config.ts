import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// Secondary islands lazy chunk (settings/profile/org/skills/apps/
// connect/usage/calendar/files/task): standalone ES module (own
// React copy), dynamic-imported by the first-screen shell only when
// one of those surfaces first opens. Lands in ui2-clean/assets/ and
// is synced to ui2-workbench/assets/ by ui2-clean/sync-workbench.py.
// emptyOutDir stays false so sibling lazy chunks are never wiped.
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/secondary-chunk.tsx"),
      formats: ["es"],
      fileName: () => "secondary-islands.js",
    },
  },
});
