import { defineConfig } from "vite";
import { resolve } from "path";
// English dictionary lazy chunk: standalone ES module dynamic-
// imported by i18n.ts only in English mode. Lands in
// ui2-clean/assets/ and is synced to ui2-workbench/assets/ by
// ui2-clean/sync-workbench.py. emptyOutDir stays false so sibling
// lazy chunks are never wiped by this build.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/locales/en-dict.ts"),
      formats: ["es"],
      fileName: () => "en-dict.js",
    },
  },
});
