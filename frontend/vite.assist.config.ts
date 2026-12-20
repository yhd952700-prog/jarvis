import { defineConfig } from "vite";
import { resolve } from "path";
// Assist lazy chunk (uqr pairing QR + fuse.js fuzzy mention ranking):
// standalone ES module, dynamic-imported by the islands shell only
// when a pairing code is shown or an @mention query is typed. Lands
// in ui2-clean/assets/ and is synced to ui2-workbench/assets/ by
// ui2-clean/sync-workbench.py. emptyOutDir stays false so sibling
// lazy chunks are never wiped by this build.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/assist-chunk.ts"),
      formats: ["es"],
      fileName: () => "assist.js",
    },
  },
});
