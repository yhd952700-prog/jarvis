import { defineConfig } from "vite";
import { resolve } from "path";
// Boot lazy chunks: boot-animation.js is the failure fallback mount
// (K0); jarvis-mascot-family-boot-override.js is Hughes's
// 2026-12-21 mascot-family startup animation, loaded right after
// it by the host loader and replacing window.__JARVIS_BOOT_MOUNT__.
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
        "jarvis-mascot-family-boot-override": resolve(
          __dirname, "src/workbench/jarvis-mascot-family-boot-override.js"),
      },
      formats: ["es"],
      fileName: (_format, entryName) => entryName + ".js",
    },
  },
});
