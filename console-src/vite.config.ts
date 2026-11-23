import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Build output goes ONLY to console-next/ (never console/ — the shipped
// wb dist tree). See FRONTEND-CANON.md.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "../console-next", emptyOutDir: true },
});
