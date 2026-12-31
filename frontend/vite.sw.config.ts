import { createHash } from "crypto";
import { readFileSync } from "fs";
import { resolve } from "path";
import { defineConfig } from "vite";

// Workbox service-worker build: src/sw.ts -> ../ui2-workbench/sw.js
// (the file the gateway serves at /ui2/sw.js). Precache revisions are
// content hashes of the shell files, so any shell change produces a
// new sw.js and Workbox drops the superseded precache on activate.
const shellFiles: Array<[string, string]> = [
  ["/ui2/", "../ui2-clean/index.html"],
  ["/ui2/index.html", "../ui2-clean/index.html"],
  ["/ui2/manifest.webmanifest", "../ui2-workbench/manifest.webmanifest"],
  ["/ui2/icons/icon-192.png", "../ui2-workbench/icons/icon-192.png"],
  ["/ui2/icons/icon-512.png", "../ui2-workbench/icons/icon-512.png"],
  ["/ui2/icons/icon-512-maskable.png", "../ui2-workbench/icons/icon-512-maskable.png"],
];
const manifest = shellFiles.map(([url, file]) => ({
  url,
  revision: createHash("sha256")
    .update(readFileSync(resolve(__dirname, file)))
    .digest("hex")
    .slice(0, 16),
}));

const banner =
  "/* JARVIS workbench SW — built by frontend/vite.sw.config.ts " +
  "from frontend/src/sw.ts with Workbox 7.4.1 (Google, MIT). " +
  "Do not hand-edit; run `npm run build:sw` in frontend/. */\n";

export default defineConfig({
  plugins: [
    {
      name: "jarvis-sw-banner",
      generateBundle(_options, bundle) {
        for (const chunk of Object.values(bundle)) {
          if (chunk.type === "chunk") chunk.code = banner + chunk.code;
        }
      },
    },
  ],
  define: {
    "process.env.NODE_ENV": '"production"',
    __PRECACHE_MANIFEST__: JSON.stringify(manifest),
  },
  build: {
    outDir: resolve(__dirname, "../ui2-workbench"),
    // outDir is the live workbench directory: only sw.js is written.
    emptyOutDir: false,
    minify: "esbuild",
    lib: {
      entry: resolve(__dirname, "src/sw.ts"),
      formats: ["iife"],
      name: "JarvisWorkbenchSW",
      fileName: () => "sw.js",
    },
  },
});
