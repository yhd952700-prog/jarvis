import { defineConfig } from "vite";
import { resolve } from "path";
// 3D Living lazy chunk (Three.js): standalone ES module dynamic-
// imported by the host only when the user opens the 3D office
// secondary view. Lands in ui2-clean/assets/, synced to
// ui2-workbench/assets/ like the boot chunk. Scene GLB assets live
// in assets/living3d/ and load on open only.
export default defineConfig({
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/living3d-chunk.ts"),
      formats: ["es"],
      fileName: () => "living-3d.js",
    },
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
});
