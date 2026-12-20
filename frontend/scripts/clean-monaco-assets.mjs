// Remove previously built Monaco chunk files (hashed language/worker
// chunks) before a rebuild so stale files never ship. Only
// monaco* files in ui2-clean/assets are touched; other lazy chunks
// (React Flow / xterm slices) are left alone.
import { readdirSync, rmSync, mkdirSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
const assets = resolve(
  dirname(fileURLToPath(import.meta.url)),
  "../../ui2-clean/assets",
);
mkdirSync(assets, { recursive: true });
for (const name of readdirSync(assets)) {
  if (name.startsWith("monaco")) rmSync(resolve(assets, name));
}
console.log("cleaned monaco assets in", assets);
