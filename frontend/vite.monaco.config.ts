import { defineConfig } from "vite";
import { resolve } from "path";
// Monaco lazy chunk build (trigger-fe slice B): a standalone ES
// module under ui2-clean/assets/, dynamic-imported by the files
// island when a text/code preview opens. The first-screen islands
// IIFE (vite.islands.config.ts) is untouched; ui2-clean/
// sync-workbench.py mirrors assets/ into ui2-workbench/assets/ for
// the /ui2 same-origin mount. Language definitions code-split into
// monaco-<lang>-<hash>.js and load on demand; the editor worker is
// a sibling file Monaco spawns only when needed.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  resolve: {
    alias: [
      {
        // Monaco vendors DOMPurify 3.4.17 inside its esm tree, so the
        // package.json override never reaches the bundle. Point the
        // vendored module at the installed dompurify 3.5.0 (same
        // default-export shape) so the shipped bundle is patched.
        find: /.*\/dompurify\/dompurify\.js$/,
        replacement: resolve(
          __dirname, "node_modules/dompurify/dist/purify.es.mjs"),
      },
    ],
  },
  worker: {
    format: "es",
    rollupOptions: {
      output: {
        entryFileNames: "monaco-editor.worker.js",
        chunkFileNames: "monaco-worker-[name]-[hash].js",
      },
    },
  },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    cssCodeSplit: false,
    // Codicon font as a sibling file, not base64-inlined into CSS.
    assetsInlineLimit: 0,
    lib: {
      entry: resolve(__dirname, "src/lazy/monaco-editor.ts"),
      formats: ["es"],
      fileName: () => "monaco.js",
    },
    rollupOptions: {
      output: {
        chunkFileNames: "monaco-[name]-[hash].js",
        assetFileNames: (info) =>
          info.name && info.name.endsWith(".css")
            ? "monaco.css"
            : "monaco-[name]-[hash][extname]",
      },
    },
  },
});
