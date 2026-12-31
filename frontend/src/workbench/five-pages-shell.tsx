// JARVIS five-pages shell (Hughes 2026-12-30 five pages, batch 6).
// All five islands (连接应用/技能/工具/聊天渠道/记忆·知识) mount
// inside this one shell so the mascot family, page title and honest
// host-switch note are present in every state (loading / empty /
// error / offline / ready) instead of only on the ready surface.
// Mascot members come from the sole registry authority
// (mascot-family.ts: window.__JARVIS_MASCOT_FAMILY__, published by
// the host); member count is never hardcoded here. When the host
// has not published the registry yet, fall back to the shell's own
// brand image (same pattern as islands.tsx BrandAnchor) and render
// no broken-image placeholders. Theming is the host stylesheet's
// variables only (dark follows the host theme; mobile rules live
// beside .jc-apps-grid in ui2-clean/index.html) — no second style
// channel, no HTML-string channel. Shape unchanged (three zones /
// four entries); host page switch still waits for Hughes's nod and
// the 定版 workbench file is untouched.
import React, { useEffect, useState } from "react";
import {
  MASCOT_FAMILY_GLOBAL, type MascotFamilyMember,
} from "./mascot-family";

function useMascotFamily(): MascotFamilyMember[] {
  const [family, setFamily] = useState<MascotFamilyMember[]>([]);
  useEffect(() => {
    const reg = (window as any)[MASCOT_FAMILY_GLOBAL];
    if (Array.isArray(reg) && reg.length) {
      setFamily(reg.filter((m: any) => m && m.src));
      return;
    }
    const img = document.querySelector<HTMLImageElement>(
      ".side-brand img, .mp-h img");
    if (img?.src) setFamily([{ name: "贾维斯", src: img.src }]);
  }, []);
  return family;
}

export function FivePageShell({ page, title, note, children }: {
  page: string; title: string; note: string;
  children: React.ReactNode;
}) {
  const family = useMascotFamily();
  return (
    <section className="jc-five-page" data-jc-five-page={page}
      aria-label={title}>
      <header className="jc-five-head">
        <div className="jc-five-titles">
          <h2 className="jc-five-title">{title}</h2>
          <p className="sub jc-five-note">{note}</p>
        </div>
        {family.length > 0 && (
          <div className="jc-five-family" aria-label="吉祥物家族">
            {family.map((m, i) => (
              <img key={m.name + i} className="jc-five-mascot"
                src={m.src} alt={m.name} title={m.name}
                loading="lazy" decoding="async" />
            ))}
          </div>
        )}
      </header>
      {children}
    </section>
  );
}
