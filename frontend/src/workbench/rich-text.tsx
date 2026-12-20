// Rich-text lazy chunk: the sole Markdown rendering authority for
// chat messages, kind cards (task/tool/result) and task review
// summaries. Mature open source, no hand-rolled parser:
// - react-markdown 10.1.0 (MIT) Markdown -> React nodes; raw HTML
//   is never rendered as HTML (no rehype-raw anywhere; raw tags
//   show as escaped text), so there is no HTML-string channel.
// - remark-gfm 4.0.1 (MIT) tables, task lists, strikethrough,
//   autolinks and footnotes (citation sources in Markdown).
// - lowlight 3.3.0 (MIT) over a registered subset of
//   highlight.js grammars (BSD-3-Clause) for code highlighting
//   as structured spans (hast-util-to-jsx-runtime 2.3.7, MIT);
//   unregistered languages render as plain code, never guessed.
// Streaming: the existing OpenMausBot splitMarkdownBlocks cuts the
// text at closed block boundaries; each block is a memoised
// component keyed by position, so completed blocks never re-parse
// or re-mount while the tail block grows -- incremental tokens do
// not flicker earlier content. Text that uses document-wide syntax
// (reference/footnote definitions) renders as one block, exactly
// as splitMarkdownBlocks contracts.
// Built as an independent ES module (own React) to
// ui2-clean/assets/rich-text.js, synced to ui2-workbench/assets/
// by ui2-clean/sync-workbench.py and dynamic-imported same-origin
// only when a rich surface first mounts; the first-screen islands
// IIFE never imports this entry (type-only), so it adds zero
// first-screen weight. Until the chunk arrives -- or if it cannot
// load (standalone single file) -- the islands side shows the
// plain text verbatim: fail-closed, never raw HTML.
import React from "react";
import { createRoot, type Root } from "react-dom/client";
import Markdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { createLowlight } from "lowlight";
import { toJsxRuntime } from "hast-util-to-jsx-runtime";
import { Fragment, jsx, jsxs } from "react/jsx-runtime";
import bash from "highlight.js/lib/languages/bash";
import css from "highlight.js/lib/languages/css";
import diff from "highlight.js/lib/languages/diff";
import go from "highlight.js/lib/languages/go";
import java from "highlight.js/lib/languages/java";
import javascript from "highlight.js/lib/languages/javascript";
import json from "highlight.js/lib/languages/json";
import markdown from "highlight.js/lib/languages/markdown";
import python from "highlight.js/lib/languages/python";
import rust from "highlight.js/lib/languages/rust";
import sql from "highlight.js/lib/languages/sql";
import typescript from "highlight.js/lib/languages/typescript";
import xml from "highlight.js/lib/languages/xml";
import yaml from "highlight.js/lib/languages/yaml";
import { splitMarkdownBlocks } from "./markdown-stream-blocks";

export interface RichSource {
  label: string;
  url?: string;
}
export interface RichTextProps {
  text: string;
  sources?: RichSource[];
}

const lowlight = createLowlight({
  bash, css, diff, go, java, javascript, json, markdown, python,
  rust, sql, typescript, xml, yaml,
});
lowlight.registerAlias({ javascript: ["js"], typescript: ["ts"],
  python: ["py"], bash: ["sh", "shell"], xml: ["html"], yaml: ["yml"] });

const SAFE_SCHEME = /^(https?:|mailto:)/i;

// Fail-closed URL gate for links, images and structured sources:
// only http/https/mailto (and in-page anchors) survive; anything
// else (javascript:, data:, vbscript:, protocol-relative) is
// dropped to plain text by the component overrides below.
export function safeUrl(url: string | undefined): string | null {
  const u = String(url || "").trim();
  if (!u) return null;
  if (u.startsWith("#")) return u;
  return SAFE_SCHEME.test(u) ? u : null;
}

function urlTransform(url: string): string {
  return safeUrl(url) ?? "";
}

const components: Components = {
  a({ href, children }) {
    const safe = safeUrl(href);
    if (!safe) return <span>{children}</span>;
    if (safe.startsWith("#")) return <a href={safe}>{children}</a>;
    return (
      <a href={safe} target="_blank" rel="noopener noreferrer">
        {children}
      </a>
    );
  },
  // External images are not auto-loaded (tracking / mixed content);
  // they render as a labelled link the user chooses to open.
  img({ src, alt }) {
    const safe = safeUrl(src);
    const label = alt ? "图片：" + alt : "图片";
    if (!safe || safe.startsWith("#")) return <span>[{label}]</span>;
    return (
      <a href={safe} target="_blank" rel="noopener noreferrer">
        [{label}]
      </a>
    );
  },
  table({ children }) {
    return (
      <div className="md-tablewrap">
        <table className="md-table">{children}</table>
      </div>
    );
  },
  pre({ children }) {
    const code = React.Children.only(children) as React.ReactElement<{
      className?: string;
      children?: React.ReactNode;
    }>;
    const lang = /language-([\w-]+)/.exec(code.props.className || "")?.[1];
    const text = String(code.props.children ?? "").replace(/\n$/, "");
    if (lang && lowlight.registered(lang)) {
      const tree = lowlight.highlight(lang, text);
      return (
        <pre className="md-code" data-lang={lang}>
          <code className={"hljs language-" + lang}>
            {toJsxRuntime(tree, { Fragment, jsx, jsxs })}
          </code>
        </pre>
      );
    }
    return (
      <pre className="md-code" data-lang={lang || undefined}>
        <code>{text}</code>
      </pre>
    );
  },
  h1: ({ children }) => <h3 className="md-h">{children}</h3>,
  h2: ({ children }) => <h4 className="md-h">{children}</h4>,
  h3: ({ children }) => <h5 className="md-h">{children}</h5>,
  h4: ({ children }) => <h6 className="md-h">{children}</h6>,
  h5: ({ children }) => <h6 className="md-h">{children}</h6>,
  h6: ({ children }) => <h6 className="md-h">{children}</h6>,
  input({ checked }) {
    return <input type="checkbox" checked={!!checked} disabled readOnly />;
  },
};

const Block = React.memo(function Block({ text }: { text: string }) {
  return (
    <Markdown
      remarkPlugins={[remarkGfm]}
      remarkRehypeOptions={{ footnoteLabel: "引用来源" }}
      urlTransform={urlTransform}
      components={components}
    >
      {text}
    </Markdown>
  );
});

export function RichText({ text, sources }: RichTextProps) {
  const blocks = splitMarkdownBlocks(String(text ?? ""));
  const parts = blocks && blocks.length ? blocks : [String(text ?? "")];
  const cleanSources = (sources || []).filter(
    (s) => s && typeof s.label === "string" && s.label.trim(),
  );
  return (
    <div className="jc-rich md">
      {parts.map((part, i) => (
        <Block key={i} text={part} />
      ))}
      {cleanSources.length > 0 && (
        <div className="jc-rich-sources">
          <span className="jc-rich-sources-k">来源</span>
          {cleanSources.map((s, i) => {
            const safe = safeUrl(s.url);
            return safe && !safe.startsWith("#") ? (
              <a
                key={i}
                href={safe}
                target="_blank"
                rel="noopener noreferrer"
              >
                {s.label}
              </a>
            ) : (
              <span key={i}>{s.label}</span>
            );
          })}
        </div>
      )}
    </div>
  );
}

export interface RichTextHandle {
  update(props: RichTextProps): void;
  unmount(): void;
}

export function mount(el: HTMLElement, props: RichTextProps): RichTextHandle {
  const root: Root = createRoot(el);
  root.render(<RichText {...props} />);
  return {
    update(next: RichTextProps) {
      root.render(<RichText {...next} />);
    },
    unmount() {
      root.unmount();
    },
  };
}
