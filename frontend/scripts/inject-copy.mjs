// Generate ui2-clean/copy.inline.js from frontend/src/workbench/copy.ts
// (sole copy authority) and inject it verbatim into ui2-clean/index.html
// between /*__JARVIS_COPY_START__*/ and /*__JARVIS_COPY_END__*/ markers,
// after the foundation script and before the hermes script. Idempotent:
// rerunning with unchanged copy.ts rewrites identical bytes.
// Only COPY is generated (status label tables stay island-side; host
// volume budget). build-candidate.py validate_source asserts the
// generated file is present verbatim in index.html (drift guard).
import { readFileSync, writeFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import { transformSync } from "esbuild";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const copyTs = readFileSync(
  resolve(root, "frontend/src/workbench/copy.ts"), "utf8");
// copy.ts is pure data exports; strip types with esbuild and evaluate
// the CommonJS output to read COPY (no hand-rolled TS parsing).
const { code } = transformSync(copyTs, { loader: "ts", format: "cjs" });
const mod = { exports: {} };
new Function("module", "exports", code)(mod, mod.exports);
const COPY = mod.exports.COPY;
if (!COPY || typeof COPY !== "object" || !Object.keys(COPY).length)
  throw new Error("inject-copy: COPY export missing/empty in copy.ts");
for (const [k, v] of Object.entries(COPY))
  if (typeof v !== "string" || !v)
    throw new Error(`inject-copy: COPY.${k} is not a non-empty string`);

const generated =
  `JarvisClean.register("copy",Object.freeze(${
    JSON.stringify(COPY).replaceAll("</script", "<\\/script")}));\n`;
const inlinePath = resolve(root, "ui2-clean/copy.inline.js");
writeFileSync(inlinePath, generated);

const target = resolve(root, "ui2-clean/index.html");
let html = readFileSync(target, "utf8");
const START = "/*__JARVIS_COPY_START__*/", END = "/*__JARVIS_COPY_END__*/";
const block = START + "\n" + generated + END;
const count = (s) => html.split(s).length - 1;
if (count(START) === 1 && count(END) === 1) {
  const a = html.indexOf(START), b = html.indexOf(END);
  if (b < a) throw new Error("inject-copy: COPY markers out of order");
  html = html.slice(0, a) + block + html.slice(b + END.length);
} else if (count(START) === 0 && count(END) === 0) {
  const anchor = "<script>\n/* JarvisClean.hermes";
  if (count(anchor) !== 1)
    throw new Error("inject-copy: hermes anchor not unique");
  html = html.replace(anchor,
    () => "<script>\n" + block + "\n</script>\n" + anchor);
} else {
  throw new Error("inject-copy: COPY markers duplicated/incomplete");
}
writeFileSync(target, html);
console.log("copy.inline.js", Buffer.byteLength(generated), "bytes,",
  Object.keys(COPY).length, "entries injected");
