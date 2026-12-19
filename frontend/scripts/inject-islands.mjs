// Inject built islands bundle between markers in ui2-clean/index.html.
import { readFileSync, writeFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const bundle = readFileSync(resolve(root, "frontend/dist-islands/islands.js"), "utf8");
const target = resolve(root, "ui2-clean/index.html");
let html = readFileSync(target, "utf8");
const START = "/*__JARVIS_ISLANDS_START__*/", END = "/*__JARVIS_ISLANDS_END__*/";
const block = START + "\n" + bundle.replaceAll("</script", "<\\/script") + "\n" + END;
if (html.includes(START)) {
  html = html.replace(new RegExp(START.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "[\\s\\S]*?" + END.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")), () => block);
} else {
  html = html.replace("</head>", () => "<script>\n" + block + "\n</script>\n</head>");
}
writeFileSync(target, html);
console.log("injected", bundle.length, "bytes");
