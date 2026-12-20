// Post-minify the Monaco lazy chunk. Vite library mode deliberately
// leaves ES-format output unminified (consumers minify), but this
// chunk ships as-is under /ui2/assets/, so minification is part of
// the canonical build:monaco chain. Also extracts the codicon font
// from its base64 data URI in monaco.css into a sibling .ttf so
// the stylesheet stays small and the font caches separately.
import { readdirSync, readFileSync, writeFileSync } from "fs";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import { transformSync } from "esbuild";

const assets = resolve(
  dirname(fileURLToPath(import.meta.url)),
  "../../ui2-clean/assets",
);

for (const name of readdirSync(assets).sort()) {
  const path = resolve(assets, name);
  if (name.startsWith("monaco") && name.endsWith(".js")) {
    const code = readFileSync(path, "utf8");
    const out = transformSync(code, {
      loader: "js",
      minify: true,
      target: "es2020",
    }).code;
    writeFileSync(path, out);
    console.log(`minified ${name} ${code.length} -> ${out.length}`);
  }
}

const cssPath = resolve(assets, "monaco.css");
let css = readFileSync(cssPath, "utf8");
const fontMatch = css.match(/url\(data:font\/ttf;base64,([A-Za-z0-9+/=]+)\)/);
if (fontMatch) {
  writeFileSync(
    resolve(assets, "monaco-codicon.ttf"),
    Buffer.from(fontMatch[1], "base64"),
  );
  css = css.replace(fontMatch[0], "url(./monaco-codicon.ttf)");
  console.log("extracted monaco-codicon.ttf from monaco.css data URI");
}
const minCss = transformSync(css, { loader: "css", minify: true }).code;
writeFileSync(cssPath, minCss);
console.log(`minified monaco.css ${css.length} -> ${minCss.length}`);
