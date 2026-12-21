import { defineConfig } from "vite";
import { resolve } from "path";
// Boot animation lazy chunk (anime.js + tsParticles slim): standalone
// ES module dynamic-imported by the host loader only on cold start
// when boot mode is on/simple. Lands in ui2-clean/assets/, synced to
// ui2-workbench/assets/ like the calendar chunk.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/boot-chunk.ts"),
      formats: ["es"],
      fileName: () => "boot-animation.js",
    },
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
});
