// Monaco code editor/viewer — lazy ES chunk (trigger-fe slice B).
//
// Monaco Editor (MIT, Copyright (c) 2016 - present Microsoft
// Corporation; monaco-editor 0.58.0) is bundled as a standalone
// ES chunk (ui2-clean/assets/monaco.js, synced to
// ui2-workbench/assets/) and dynamic-imported by the files island
// only when a text/code preview opens. It is never part of the
// first-screen islands IIFE.
//
// Language support is trimmed to basic-languages definitions
// (syntax highlighting + bracket matching) for the file kinds the
// workbench previews; the TypeScript/CSS/HTML/JSON language
// services and their workers are deliberately not bundled. The
// single editor worker (word-based suggestions, diff, links) is
// loaded on demand by Monaco itself.
//
// File authority stays with the backend: the host passes content
// it fetched through the existing JarvisAdapter.readFileContent
// channel (GET /v1/files/content), or a bridge.loadContent that
// does so. Saving is only enabled when the host supplies
// bridge.onSave backed by a real backend write surface (approval
// and Space gates stay server-side); without it the editor is
// read-only and the host labels it as such. No fake save.
import * as monaco from "monaco-editor/editor/editor.api.js";
// Selected editor contributions only (find, folding, bracket
// matching, clipboard, hover, word highlight, core commands);
// editor.main would pull every language + language service.
// Codicon CSS via relative path: monaco-editor's exports map
// rewrites every subpath to *.js, so the package subpath for a
// .css file cannot resolve.
import "../../node_modules/monaco-editor/esm/vs/base/browser/ui/codicons/codicon/codicon.css";
import "../../node_modules/monaco-editor/esm/vs/base/browser/ui/codicons/codicon/codicon-modifiers.css";
import "monaco-editor/editor/browser/coreCommands.js";
import "monaco-editor/editor/contrib/find/browser/findController.js";
import "monaco-editor/editor/contrib/folding/browser/folding.js";
import "monaco-editor/editor/contrib/bracketMatching/browser/bracketMatching.js";
import "monaco-editor/editor/contrib/clipboard/browser/clipboard.js";
import "monaco-editor/editor/contrib/hover/browser/hoverContribution.js";
import "monaco-editor/editor/contrib/wordHighlighter/browser/wordHighlighter.js";
import "monaco-editor/editor/contrib/tokenization/browser/tokenization.js";
import "monaco-editor/editor/contrib/linesOperations/browser/linesOperations.js";
import "monaco-editor/editor/contrib/multicursor/browser/multicursor.js";
import "monaco-editor/languages/definitions/javascript/register.js";
import "monaco-editor/languages/definitions/typescript/register.js";
import "monaco-editor/languages/definitions/python/register.js";
import "monaco-editor/languages/definitions/markdown/register.js";
import "monaco-editor/languages/definitions/html/register.js";
import "monaco-editor/languages/definitions/css/register.js";
import "monaco-editor/languages/definitions/yaml/register.js";
import "monaco-editor/languages/definitions/shell/register.js";
import "monaco-editor/languages/definitions/sql/register.js";
import "monaco-editor/languages/definitions/go/register.js";
import "monaco-editor/languages/definitions/rust/register.js";
import "monaco-editor/languages/definitions/java/register.js";
import "monaco-editor/languages/definitions/cpp/register.js";
import "monaco-editor/languages/definitions/csharp/register.js";
import "monaco-editor/languages/definitions/php/register.js";
import "monaco-editor/languages/definitions/ruby/register.js";
import "monaco-editor/languages/definitions/xml/register.js";
import "monaco-editor/languages/definitions/ini/register.js";
import "monaco-editor/languages/definitions/dockerfile/register.js";
import "monaco-editor/languages/definitions/powershell/register.js";
import EditorWorker from "monaco-editor/editor/editor.worker.js?worker";

export interface MonacoMountProps {
  /** Display name (used for language detection when path absent). */
  name?: string;
  /** Backend logical path; language is derived from its extension. */
  path?: string;
  /** Explicit Monaco language id; overrides extension detection. */
  language?: string;
  /** File content already fetched by the host (readFileContent). */
  content?: string;
  /** Force read-only even when bridge.onSave exists. */
  readOnly?: boolean;
}

export interface MonacoBridge {
  /** Fetch content through the host's single backend channel
   * (JarvisAdapter.readFileContent) when props.content is absent. */
  loadContent?: () => Promise<
    { content: string; path?: string; size?: number } | string
  >;
  /** Real backend write surface. Absent = read-only viewer. */
  onSave?: (text: string) => Promise<void>;
  onDirtyChange?: (dirty: boolean) => void;
  onError?: (message: string) => void;
}

export interface MonacoHandle {
  dispose(): void;
  getValue(): string;
  setValue(text: string): void;
  focus(): void;
  /** Save via bridge.onSave; resolves false when read-only/clean. */
  save(): Promise<boolean>;
  readonly readOnly: boolean;
}

const EXT_LANGUAGE: Record<string, string> = {
  js: "javascript", mjs: "javascript", cjs: "javascript", jsx: "javascript",
  ts: "typescript", tsx: "typescript", mts: "typescript", cts: "typescript",
  // No JSON language service bundled; JavaScript highlighting is the
  // honest trimmed substitute for .json previews.
  json: "javascript", jsonc: "javascript",
  py: "python", pyw: "python",
  md: "markdown", markdown: "markdown",
  html: "html", htm: "html",
  css: "css", scss: "css", less: "css",
  yml: "yaml", yaml: "yaml",
  sh: "shell", bash: "shell", zsh: "shell",
  sql: "sql",
  go: "go",
  rs: "rust",
  java: "java",
  c: "cpp", h: "cpp", cpp: "cpp", cxx: "cpp", hpp: "cpp",
  cs: "csharp",
  php: "php",
  rb: "ruby",
  xml: "xml", svg: "xml",
  ini: "ini", toml: "ini", cfg: "ini", conf: "ini", env: "ini",
  ps1: "powershell", psm1: "powershell",
  txt: "plaintext", log: "plaintext", csv: "plaintext",
};

export function languageForPath(pathOrName: string): string {
  const base = String(pathOrName || "").split(/[\\/]/).pop() || "";
  if (/^dockerfile/i.test(base)) return "dockerfile";
  const ext = base.includes(".")
    ? base.split(".").pop()!.toLowerCase()
    : "";
  return EXT_LANGUAGE[ext] || "plaintext";
}

let environmentReady = false;
function ensureEnvironment(): void {
  if (environmentReady) return;
  environmentReady = true;
  (self as any).MonacoEnvironment = {
    getWorker: () => new EditorWorker(),
  };
}

// Workbench paper themes, defined from the live design tokens
// (--paper/--ink/--ink3/--surface-chip/--panel/--line on <html>)
// so the editor sits in the existing preview pane in both modes
// without importing an upstream theme or duplicating token values
// as literals here. Dark mode gets jarvis-paper-dark on the
// vs-dark base (syntax colors inherit from it); light keeps
// jarvis-paper on vs. Reading the tokens at define time means a
// theme switch redefines the incoming theme from the new token
// values, so the two can never drift apart.
function definePaperTheme(): string {
  const dark = document.documentElement.dataset.theme === "dark";
  const styles = getComputedStyle(document.documentElement);
  const token = (name: string) => styles.getPropertyValue(name).trim();
  const colors: Record<string, string> = {};
  const put = (key: string, value: string) => {
    if (value) colors[key] = value;
  };
  put("editor.background", token("--paper"));
  put("editor.foreground", token("--ink"));
  put("editorLineNumber.foreground", token("--ink3"));
  put("editorLineNumber.activeForeground", token("--ink"));
  put("editor.lineHighlightBackground", token("--surface-chip"));
  put("editorGutter.background", token("--paper"));
  put("editorWidget.background", token("--panel"));
  put("editorWidget.border", token("--line"));
  const name = dark ? "jarvis-paper-dark" : "jarvis-paper";
  const base: "vs" | "vs-dark" = dark ? "vs-dark" : "vs";
  monaco.editor.defineTheme(name, { base, inherit: true, rules: [], colors });
  return name;
}

let themeObserver: MutationObserver | null = null;
function ensureThemeSync(): void {
  if (themeObserver) return;
  // One observer for the chunk's lifetime, watching only the
  // data-theme attribute on <html> (no subtree/childList), so an
  // already-open editor follows a light/dark switch live.
  // setTheme is global in Monaco: every open editor follows.
  themeObserver = new MutationObserver(() => {
    monaco.editor.setTheme(definePaperTheme());
  });
  themeObserver.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
}

let cssPromise: Promise<void> | null = null;
function ensureStylesheet(): Promise<void> {
  if (cssPromise) return cssPromise;
  cssPromise = new Promise<void>((resolve) => {
    const href = new URL(/* @vite-ignore */ "./monaco.css", import.meta.url).href;
    const existing = document.querySelector<HTMLLinkElement>(
      'link[data-jarvis-monaco-css="1"]',
    );
    if (existing) {
      resolve();
      return;
    }
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = href;
    link.dataset.jarvisMonacoCss = "1";
    const done = () => resolve();
    link.addEventListener("load", done, { once: true });
    link.addEventListener("error", done, { once: true });
    // Never block the editor forever on a stylesheet hiccup.
    setTimeout(done, 3000);
    document.head.appendChild(link);
  });
  return cssPromise;
}

export async function mount(
  el: HTMLElement,
  props: MonacoMountProps = {},
  bridge: MonacoBridge = {},
): Promise<MonacoHandle> {
  ensureEnvironment();
  ensureThemeSync();
  await ensureStylesheet();
  let content = props.content;
  if (content == null && bridge.loadContent) {
    const loaded = await bridge.loadContent();
    content = typeof loaded === "string" ? loaded : loaded.content;
  }
  const readOnly = props.readOnly ?? !bridge.onSave;
  const language =
    props.language || languageForPath(props.path || props.name || "");
  el.textContent = "";
  const editor = monaco.editor.create(el, {
    value: content ?? "",
    language,
    theme: definePaperTheme(),
    readOnly,
    automaticLayout: true,
    minimap: { enabled: false },
    fontSize: 13,
    lineNumbers: "on",
    wordWrap: "on",
    scrollBeyondLastLine: false,
    renderWhitespace: "selection",
    folding: true,
    bracketPairColorization: { enabled: true },
    guides: { bracketPairs: true, indentation: true },
    padding: { top: 8, bottom: 8 },
    ariaLabel: props.name ? `代码预览：${props.name}` : "代码预览",
  });
  let savedValue = editor.getValue();
  let dirty = false;
  const setDirty = (next: boolean) => {
    if (dirty === next) return;
    dirty = next;
    bridge.onDirtyChange?.(dirty);
  };
  const changeSub = editor.onDidChangeModelContent(() => {
    setDirty(editor.getValue() !== savedValue);
  });
  const save = async (): Promise<boolean> => {
    if (readOnly || !bridge.onSave || !dirty) return false;
    const text = editor.getValue();
    await bridge.onSave(text);
    savedValue = text;
    setDirty(false);
    return true;
  };
  if (!readOnly) {
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
      save().catch((err) =>
        bridge.onError?.(err instanceof Error ? err.message : String(err)),
      );
    });
  }
  return {
    readOnly,
    getValue: () => editor.getValue(),
    setValue: (text: string) => {
      editor.setValue(text);
      savedValue = text;
      setDirty(false);
    },
    focus: () => editor.focus(),
    save,
    dispose: () => {
      changeSub.dispose();
      const model = editor.getModel();
      editor.dispose();
      model?.dispose();
      el.textContent = "";
    },
  };
}
