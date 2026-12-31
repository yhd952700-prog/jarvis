// i18n 唯一权威：i18next（MIT）核心 + en 词典资源。
// 界面文案仍以中文为源键（keySeparator/nsSeparator 关闭，整串为键）；
// en 模式下对 DOM 文本节点与 title/placeholder/aria-label 做三级匹配
// 替换：整串精确 → 参数化词条（键含 {{v1}} 占位，动态句不拼中文，
// 捕获值经 i18next interpolation 填回）→ 前缀/后缀碎片组合（词典里
// 以 ：「（ 结尾、以 」）。， 开头的碎片键，覆盖「前缀+动态值+后缀」
// 拼接句，动态值本身不译）→ 分段组合（「 · 」拼接的复合行逐段递归
// 匹配，段内数据值如空间名不译；「：」标签:值须各段全译才组合）。
// 地基不变量禁 DOM 变更观察器：en 模式注册宿主 enhancer（renderAll/
// show/phShow 等同步渲染后 rAF 即应用）+ 250ms 节流重应用跟随异步
// 渲染（work/skills/settings 的 load 完成渲染不走 enhancer；旧 1 秒
// 节流与宿主周期重渲染竞态，实拍整页中文即此相位，中文模式零开销）。
// 用户内容区（聊天
// 消息、房间消息、代码、输入区、data-no-i18n）永不翻译。切回中文即
// 停观察并由宿主重渲染恢复源文案（宿主 renderSettings 等全量重绘）。
import i18next from "i18next";
import { lazyImport } from "./lazy-chunk";

// The English dictionary (~560KB, 7590 entries) ships as the lazy
// assets/en-dict.js chunk and loads only in English mode, keeping
// it out of the first-screen islands bundle (Chinese default pays
// zero; performance-budget root-cause fix 2026-12-20). Until it
// loads, English mode honestly shows source text, then applies.
let timer: number | null = null;
let applying = false;
let dictLoad: Promise<boolean> | null = null;
let dictLoaded = false;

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
    dictLoad = lazyImport<{ dict: Record<string, string> }>("en-dict.js")
      .then((mod: { dict: Record<string, string> }) => {
        i18next.addResourceBundle("en", "translation", mod.dict, true, true);
        buildIndexes(mod.dict);
        dictLoaded = true;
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
    p.vars.forEach((name, i) => {
      // 捕获值本身是界面词（空间名「全部空间」、状态「已暂停」、
      // 模型「继承全局默认」）时递归翻译再填回，否则参数化词条
      // 只译骨架、值仍中文（chatState 拼接行实拍残留）；捕获值
      // 严格短于整串，递归必终止，数据名译不出则原样保留。
      const val = m[i + 1];
      vars[name] = /[\u4e00-\u9fff]/.test(val)
        ? (translateTrimmed(val) ?? val) : val;
    });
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
  // 分段组合：「CEO · 全部空间 · 已暂停 · 当前模型 继承全局默认」
  // 这类宿主以「 · 」拼的复合行整串无词条，逐段递归三级匹配；
  // 段是数据值（自定义空间名/员工名）时保留原样，任一段译出即组合。
  if (trimmed.includes(" · ")) {
    let changed = false;
    const segs = trimmed.split(" · ").map((seg) => {
      if (!/[\u4e00-\u9fff]/.test(seg)) return seg;
      const inner = translateTrimmed(seg);
      if (inner && inner !== seg) { changed = true; return inner; }
      return seg;
    });
    if (changed) return segs.join(" · ");
  }
  // 「状态：待执行」标签:值拼接：各 CJK 段全译才组合，避免把
  // 用户文本里的冒号句半译。
  if (trimmed.includes("：")) {
    const parts = trimmed.split("：");
    if (parts.length >= 2 && parts.every((p) => p.trim())) {
      let changed = false;
      let ok = true;
      const segs = parts.map((seg) => {
        if (!/[\u4e00-\u9fff]/.test(seg)) return seg;
        const inner = translateTrimmed(seg.trim());
        if (inner && inner !== seg.trim()) { changed = true; return inner; }
        ok = false;
        return seg;
      });
      if (ok && changed) return segs.join(": ");
    }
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
      // 先判 CJK 再 closest：250ms 跟随下全 DOM 扫描以无中文节点
      // 为主，closest 祖先链只对候选节点付。
      if (!/[\u4e00-\u9fff]/.test(node.data)) continue;
      const parent = node.parentElement;
      if (!parent || parent.closest(SKIP)) continue;
      const next = translateString(node.data);
      if (next !== node.data) node.data = next;
    }
    if (root instanceof Element || root instanceof Document) {
      const scope = root instanceof Document ? root.body : root;
      scope?.querySelectorAll("[title],[placeholder],[aria-label]").forEach((el) => {
        // A textarea's own aria-label/placeholder is UI copy, not user
        // content: only skip when a SKIP ancestor wraps it (round3
        // batch1: 文档内容 aria stayed Chinese in English mode).
        const skipEl = el.closest(SKIP);
        if (skipEl && skipEl !== el) return;
        if (skipEl === el && el.tagName !== "TEXTAREA") return;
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
  // 250ms：宿主异步 load 渲染（work/skills/settings）与周期重渲染
  // 不走 enhancer，旧 1 秒节流下中文相位长达 1 秒，实拍整页中文；
  // applyTo 已做 CJK 先判 + 结果缓存，单次全扫为毫秒级。页面隐藏
  // （最小化/切标签/整夜长开）时跳 tick 不杀定时器，回页下一 tick
  // 自恢复（b51 三处宿主轮询同口径，本处为 islands 残留）。
  timer = window.setInterval(() => {
    if (document.hidden) return;
    applyTo(document);
  }, 250);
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
  // 宿主同步渲染（renderAll/show/phShow/openCreate 等尾部
  // runEnhancers，rAF 合并）后立即应用，不等节流跟随；order 90
  // 殿后，等其它 enhancer 的 DOM 修补落定。词典未载或中文模式
  // 不跑（防空结果进缓存、中文零开销）。
  const clean = (window as any).JarvisClean;
  if (clean && typeof clean.addEnhancer === "function") {
    clean.addEnhancer(() => {
      if (dictLoaded && i18next.language === "en") applyTo(document);
    }, 90);
  }
  // 隐藏期跳过的异步渲染在回页瞬间补应用，不等 250ms tick，
  // 回页用户不见中文闪帧；中文模式/词典未载不跑。
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && dictLoaded && i18next.language === "en") {
      applyTo(document);
    }
  });
  if (storedLang() === "en") {
    const boot = () => {
      void ensureDict().then(() => { applyTo(document); startFollow(); });
    };
    if (document.body) boot();
    else document.addEventListener("DOMContentLoaded", boot, { once: true });
  }
}
