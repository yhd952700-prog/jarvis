// JARVIS virtual rows: sole long-list rendering authority for the
// roster, chat transcript and task list islands.
//
// Core: TanStack Virtual (@tanstack/react-virtual 3.15.4 +
// @tanstack/virtual-core 3.22.2, MIT, headless, dynamic measurement)
// — chosen over react-window / react-virtuoso for variable-height
// chat rows at the smallest bundle cost. Only rows inside (or near)
// the visible viewport mount; the host snapshot stays the full
// backend-backed list and remains the state authority. The scroll
// element is the island's existing scrollable ancestor in the
// workbench shell (.roster/.ph-list, .stream/.ph-stream,
// .page/.ph-view) — no new scroll container, no visual change:
// rows keep their existing classes and are positioned inside a
// spacer of the full list height.
import React, { useLayoutEffect, useRef, useState } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";

function scrollAncestor(el: HTMLElement | null): HTMLElement | null {
  let node = el?.parentElement ?? null;
  while (node) {
    const overflowY = getComputedStyle(node).overflowY;
    if (overflowY === "auto" || overflowY === "scroll") return node;
    node = node.parentElement;
  }
  return null;
}

export interface VirtualRowsProps {
  count: number;
  estimateSize: (index: number) => number;
  getItemKey: (index: number) => string;
  gap?: number;
  overscan?: number;
  renderRow: (index: number) => React.ReactNode;
}

export function VirtualRows(props: VirtualRowsProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [scrollEl, setScrollEl] = useState<HTMLElement | null>(null);
  const [scrollMargin, setScrollMargin] = useState(0);

  useLayoutEffect(() => {
    const host = hostRef.current;
    const scroller = scrollAncestor(host);
    setScrollEl(scroller);
    if (host && scroller) {
      // Offset of the list start inside the scroller's content box,
      // so rows above the list (task form/filter, chat padding)
      // are accounted for by the virtualizer.
      const margin =
        host.getBoundingClientRect().top -
        scroller.getBoundingClientRect().top +
        scroller.scrollTop;
      setScrollMargin(Math.max(0, Math.round(margin)));
    }
  }, []);

  const virtualizer = useVirtualizer({
    count: props.count,
    getScrollElement: () => scrollEl,
    estimateSize: props.estimateSize,
    getItemKey: props.getItemKey,
    gap: props.gap ?? 0,
    overscan: props.overscan ?? 8,
    scrollMargin,
  });

  return (
    <div
      ref={hostRef}
      style={{ height: virtualizer.getTotalSize(), position: "relative", width: "100%" }}
    >
      {virtualizer.getVirtualItems().map((row) => (
        <div
          key={row.key}
          data-index={row.index}
          ref={virtualizer.measureElement}
          style={{
            position: "absolute",
            top: 0,
            left: 0,
            width: "100%",
            transform: `translateY(${row.start - scrollMargin}px)`,
          }}
        >
          {props.renderRow(row.index)}
        </div>
      ))}
    </div>
  );
}
