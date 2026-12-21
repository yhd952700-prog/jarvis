import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
// Calendar lazy chunk (FullCalendar): standalone ES module,
// dynamic-imported only when the calendar first renders. Lands in
// ui2-clean/assets/, synced to ui2-workbench/assets/.
export default defineConfig({
  plugins: [react()],
  define: { "process.env.NODE_ENV": '"production"' },
  build: {
    outDir: resolve(__dirname, "../ui2-clean/assets"),
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/workbench/calendar-chunk.tsx"),
      formats: ["es"],
      fileName: () => "calendar-island.js",
    },
  },
});
