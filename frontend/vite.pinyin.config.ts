import { defineConfig } from "vite";
import { resolve } from "path";
// Pinyin lazy chunk (pinyin-pro dictionary): standalone ES module
// dynamic-imported only for @mention search over Chinese names.
// Lands in ui2-clean/assets/, synced to ui2-workbench/assets/.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/pinyin-chunk.ts"),
      formats: ["es"],
      fileName: () => "pinyin.js",
    },
  },
});
