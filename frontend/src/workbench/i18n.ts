// i18n 唯一权威：i18next（MIT）核心 + en 词典资源。
// 界面文案仍以中文为源键（keySeparator/nsSeparator 关闭，整串为键）；
// en 模式下对 DOM 文本节点与 title/placeholder/aria-label 做三级匹配
// 替换：整串精确 → 参数化词条（键含 {{v1}} 占位，动态句不拼中文，
// 捕获值经 i18next interpolation 填回）→ 前缀/后缀碎片组合（词典里
// 以 ：「（ 结尾、以 」）。， 开头的碎片键，覆盖「前缀+动态值+后缀」
// 拼接句，动态值本身不译）。地基不变量禁 DOM 变更观察器，en 模式以
// 1 秒节流重应用跟随动态渲染（中文模式零开销）。用户内容区（聊天
// 消息、房间消息、代码、输入区、data-no-i18n）永不翻译。切回中文即
// 停观察并由宿主重渲染恢复源文案（宿主 renderSettings 等全量重绘）。
import i18next from "i18next";

// The English dictionary (~290KB, 4303 entries) ships as the lazy
// assets/en-dict.js chunk and loads only in English mode, keeping
// it out of the first-screen islands bundle (Chinese default pays
// zero; performance-budget root-cause fix 2026-12-20). Until it
// loads, English mode honestly shows source text, then applies.
let timer: number | null = null;
let applying = false;
let dictLoad: Promise<boolean> | null = null;

function storedLang(): string {
  try { return localStorage.getItem("jarvis-lang") === "en" ? "en" : "zh-CN"; }
  catch { return "zh-CN"; }
}

void i18next.init({
  lng: storedLang(),
  fallbackLng: "zh-CN",
  keySeparator: false,
  nsSeparator: false,
  resources: { en: { translation: {} }, "zh-CN": { translation: {} } },
  interpolation: { escapeValue: false },
});

// --- 动态句索引（词典加载后构建一次；按首/尾字分桶，1 秒重应用不全表扫） ---
interface PatternEntry { key: string; re: RegExp; vars: string[]; probe: string }
let patterns: PatternEntry[] = [];
let prefixFrags = new Map<string, string[]>();
let suffixFrags = new Map<string, string[]>();
const resultCache = new Map<string, string>();

function buildIndexes(dict: Record<string, string>): void {
  patterns = [];
  prefixFrags = new Map();
  suffixFrags = new Map();
  resultCache.clear();
  for (const key of Object.keys(dict)) {
    if (key.includes("{{")) {
      const vars: string[] = [];
      const parts = key.split(/\{\{(v\d+)\}\}/);
      let src = "^";
      let probe = "";
      const varTotal = (parts.length - 1) / 2;
      for (let i = 0; i < parts.length; i++) {
        if (i % 2 === 1) {
          vars.push(parts[i]);
          // 末捕获贪婪，避免尾值被非贪婪截断。
          src += vars.length === varTotal ? "(.+)" : "(.+?)";
        } else {
          src += parts[i].replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          if (parts[i].length > probe.length) probe = parts[i];
        }
      }
      src += "$";
      if (vars.length && probe) {
        patterns.push({ key, re: new RegExp(src), vars, probe });
      }
      continue;
    }
    if (key.length >= 2 && /[：「（(:]$/.test(key)) {
      const bucket = prefixFrags.get(key[0]) ?? [];
      bucket.push(key);
      prefixFrags.set(key[0], bucket);
    }
    if (key.length >= 2 && /^[」）。，；、)]/.test(key)) {
      const last = key[key.length - 1];
      const bucket = suffixFrags.get(last) ?? [];
      bucket.push(key);
      suffixFrags.set(last, bucket);
    }
  }
  patterns.sort((a, b) => b.probe.length - a.probe.length);
  for (const bucket of prefixFrags.values()) bucket.sort((a, b) => b.length - a.length);
  for (const bucket of suffixFrags.values()) bucket.sort((a, b) => b.length - a.length);
}

function ensureDict(): Promise<boolean> {
  if (!dictLoad) {
    let base = window.location.pathname.replace(/\/index\.html$/, "/");
    if (!base.endsWith("/")) base += "/";
    dictLoad = import(/* @vite-ignore */ base + "assets/en-dict.js")
      .then((mod: { dict: Record<string, string> }) => {
        i18next.addResourceBundle("en", "translation", mod.dict, true, true);
        buildIndexes(mod.dict);
        return true;
      })
      .catch(() => { dictLoad = null; return false; });
  }
  return dictLoad;
}

const SKIP = "script,style,code,pre,textarea,[contenteditable],[data-no-i18n],.ic-msg,.jc-room-msg";

function translateTrimmed(trimmed: string): string | null {
  const hit = i18next.t(trimmed, { defaultValue: "" });
  if (hit && hit !== trimmed) return hit;
  // 参数化词条：整句动态模板（值经 interpolation 填回，不拼中文）。
  for (const p of patterns) {
    if (!trimmed.includes(p.probe)) continue;
    const m = p.re.exec(trimmed);
    if (!m) continue;
    const vars: Record<string, string> = {};
    p.vars.forEach((name, i) => { vars[name] = m[i + 1]; });
    const out = i18next.t(p.key, { ...vars, defaultValue: "" });
    if (out && out !== p.key) return out;
  }
  // 碎片组合：「前缀碎片 + 动态值 + 后缀碎片」拼接句。
  let rest = trimmed;
  let head = "";
  let tail = "";
  const preBucket = prefixFrags.get(rest[0]);
  if (preBucket) {
    for (const frag of preBucket) {
      if (rest.length > frag.length && rest.startsWith(frag)) {
        const v = i18next.t(frag, { defaultValue: "" });
        if (v && v !== frag) { head = v; rest = rest.slice(frag.length); break; }
      }
    }
  }
  const sufBucket = suffixFrags.get(rest[rest.length - 1]);
  if (sufBucket) {
    for (const frag of sufBucket) {
      if (rest.length > frag.length && rest.endsWith(frag)) {
        const v = i18next.t(frag, { defaultValue: "" });
        if (v && v !== frag) { tail = v; rest = rest.slice(0, -frag.length); break; }
      }
    }
  }
  if (head || tail) {
    // 中间段仍含中文（如后端错误句式「后端返回 HTTP 501（http_501）」）
    // 时递归三级匹配；rest 严格短于原文，递归必终止。
    if (/[\u4e00-\u9fff]/.test(rest)) {
      const inner = translateTrimmed(rest);
      if (inner) rest = inner;
    }
    return head + rest + tail;
  }
  return null;
}

function translateString(text: string): string {
  const trimmed = text.trim();
  if (!trimmed || !/[\u4e00-\u9fff]/.test(trimmed)) return text;
  let hit = resultCache.get(trimmed);
  if (hit === undefined) {
    hit = translateTrimmed(trimmed) ?? "";
    if (resultCache.size > 4000) resultCache.clear();
    resultCache.set(trimmed, hit);
  }
  if (!hit || hit === trimmed) return text;
  return text.replace(trimmed, hit);
}

function applyTo(root: Node): void {
  if (applying) return;
  applying = true;
  try {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes: Text[] = [];
    let n: Node | null;
    while ((n = walker.nextNode())) nodes.push(n as Text);
    for (const node of nodes) {
      const parent = node.parentElement;
      if (!parent || parent.closest(SKIP)) continue;
      const next = translateString(node.data);
      if (next !== node.data) node.data = next;
    }
    if (root instanceof Element || root instanceof Document) {
      const scope = root instanceof Document ? root.body : root;
      scope?.querySelectorAll("[title],[placeholder],[aria-label]").forEach((el) => {
        if (el.closest(SKIP)) return;
        for (const attr of ["title", "placeholder", "aria-label"]) {
          const v = el.getAttribute(attr);
          if (v) {
            const next = translateString(v);
            if (next !== v) el.setAttribute(attr, next);
          }
        }
      });
    }
  } finally { applying = false; }
}

function startFollow(): void {
  if (timer !== null) return;
  timer = window.setInterval(() => applyTo(document), 1000);
}

function stopFollow(): void {
  if (timer !== null) window.clearInterval(timer);
  timer = null;
}

export function setLanguage(lang: string): void {
  const target = lang === "en" ? "en" : "zh-CN";
  const ready = target === "en" ? ensureDict() : Promise.resolve(true);
  void ready.then(() => i18next.changeLanguage(target)).then(() => {
    if (target === "en") { applyTo(document); startFollow(); }
    else stopFollow();
  });
}

export function initI18n(): void {
  (window as any).JarvisI18n = {
    setLanguage,
    get language() { return i18next.language; },
    t: (key: string) => i18next.t(key),
  };
  if (storedLang() === "en") {
    const boot = () => {
      void ensureDict().then(() => { applyTo(document); startFollow(); });
    };
    if (document.body) boot();
    else document.addEventListener("DOMContentLoaded", boot, { once: true });
  }
}
