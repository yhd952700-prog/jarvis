// Islands-side rich-text mount: lazy-loads the rich-text chunk
// (react-markdown + remark-gfm + lowlight, own React) the
// first time a rich surface mounts, then updates it in place as
// streaming text grows. This module imports the chunk type-only,
// so the first-screen islands bundle carries none of the Markdown
// stack. Before the chunk arrives -- or if it cannot load
// (standalone single-file delivery has no assets/) -- the plain
// text is shown verbatim: fail-closed, never raw HTML, and the
// message is never blank while loading.
import React, { useEffect, useRef, useState } from "react";
import type {
  RichSource,
  RichTextHandle,
  RichTextProps,
} from "./rich-text";

export type { RichSource };

type RichTextModule = {
  mount: (el: HTMLElement, props: RichTextProps) => RichTextHandle;
};

let richTextModule: Promise<RichTextModule> | null = null;

export function loadRichText(): Promise<RichTextModule> {
  if (!richTextModule) {
    const url = new URL("assets/rich-text.js", document.baseURI).href;
    richTextModule = import(/* @vite-ignore */ url) as Promise<RichTextModule>;
    // A failed load must not poison later mounts (e.g. assets
    // become reachable); clear the cache so the next mount retries.
    richTextModule.catch(() => {
      richTextModule = null;
    });
  }
  return richTextModule;
}

export function RichTextMount({
  text,
  sources,
}: {
  text: string;
  sources?: RichSource[];
}) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const handleRef = useRef<RichTextHandle | null>(null);
  const [ready, setReady] = useState(false);
  const propsRef = useRef<RichTextProps>({ text, sources });
  propsRef.current = { text, sources };

  useEffect(() => {
    let alive = true;
    loadRichText()
      .then((mod) => {
        if (!alive || !hostRef.current || handleRef.current) return;
        handleRef.current = mod.mount(hostRef.current, propsRef.current);
        setReady(true);
      })
      .catch(() => {
        /* plain-text fallback stays; fail-closed */
      });
    return () => {
      alive = false;
      if (handleRef.current) {
        try {
          handleRef.current.unmount();
        } catch {
          /* container already replaced by host render */
        }
        handleRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    if (handleRef.current) handleRef.current.update({ text, sources });
  }, [text, sources]);

  // The chunk mounts into the inner host div only; the fallback
  // span is an islands-owned sibling, so the two React roots never
  // fight over the same child nodes.
  return (
    <div className="jc-rich-host">
      {!ready && <span className="jc-rich-plain">{text}</span>}
      <div ref={hostRef} />
    </div>
  );
}
