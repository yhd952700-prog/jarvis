// i18n 唯一权威：i18next（MIT）核心 + en 词典资源。
// 界面文案仍以中文为源键（keySeparator/nsSeparator 关闭，整串为键）；
// en 模式下对 DOM 文本节点与 title/placeholder/aria-label 做精确匹配
// 替换；地基不变量禁 DOM 变更观察器，en 模式以 1 秒节流重应用
// 跟随动态渲染（中文模式零开销）。用户内容区（聊天消息、
// 房间消息、代码、输入区、data-no-i18n）永不翻译。切回中文即停
// 观察并由宿主重渲染恢复源文案（宿主 renderSettings 等全量重绘）。
import i18next from "i18next";

// The English dictionary (~220KB, 3279 entries) ships as the lazy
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

function ensureDict(): Promise<boolean> {
  if (!dictLoad) {
    let base = window.location.pathname.replace(/\/index\.html$/, "/");
    if (!base.endsWith("/")) base += "/";
    dictLoad = import(/* @vite-ignore */ base + "assets/en-dict.js")
      .then((mod: { dict: Record<string, string> }) => {
        i18next.addResourceBundle("en", "translation", mod.dict, true, true);
        return true;
      })
      .catch(() => { dictLoad = null; return false; });
  }
  return dictLoad;
}

const SKIP = "script,style,code,pre,textarea,[contenteditable],[data-no-i18n],.ic-msg,.jc-room-msg";

function translateString(text: string): string {
  const trimmed = text.trim();
  if (!trimmed || !/[\u4e00-\u9fff]/.test(trimmed)) return text;
  const hit = i18next.t(trimmed, { defaultValue: "" });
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
