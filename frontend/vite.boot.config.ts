import { defineConfig } from "vite";
import { resolve } from "path";
// Boot lazy chunks: boot-animation.js is the failure fallback mount
// (K0); boot-v5.js is the sole formal boot animation (Hughes
// 2026-12-26 picked preview v5), loaded right after it by the
// host loader and replacing window.__JARVIS_BOOT_MOUNT__.
// Both land in ui2-clean/assets/, synced to ui2-workbench/assets/.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: {
        "boot-animation": resolve(__dirname, "src/workbench/boot-chunk.ts"),
        "boot-v5": resolve(__dirname, "src/workbench/boot-v5.js"),
      },
      formats: ["es"],
      fileName: (_format, entryName) => entryName + ".js",
    },
  },
});
