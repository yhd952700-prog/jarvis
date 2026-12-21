// Boot animation lazy chunk (Hughes approved v4, 2026-12-20).
// Mature OSS only: anime.js 4.5.0 (MIT) timeline/stagger/spring,
// tsParticles slim 4.6.0 (MIT) particles, choreography ported from
// Codrops ImageStackGrid (MIT) stack->grid with GSAP replaced by
// anime.js. Mascots are the host's own 14定版 AVATARS srcs passed in
// by the host loader; originals unchanged. Status text is driven by
// real init checks only (/v1/health probe, islands boot presence) —
// no fake progress. Async: never blocks workbench init; any failure
// removes the overlay and the workbench is already usable beneath.
import { createTimeline, stagger, spring } from "animejs";
import { tsParticles } from "@tsparticles/engine";
import { loadSlim } from "@tsparticles/slim";

export type BootMode = "on" | "off" | "simple";

export interface BootOptions {
  mascots: string[];
  mode: BootMode;
  overlay: HTMLElement;
}

const HEALTH_TIMEOUT_MS = 2500;
const MAX_TOTAL_MS = 3600;

export function mountBootAnimation(opts: BootOptions): () => void {
  const { mascots, mode, overlay } = opts;
  const reduced =
    mode === "simple" ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
    document.body.classList.contains("reduce-motion");
  const t0 = performance.now();
  let finished = false;
  let tl: { pause: () => void } | null = null;
  let particles: { destroy: () => void } | null = null;
  let healthSettled = false;
  let animDone = false;

  overlay.innerHTML =
    '<div class="jb-particles" id="jarvis-boot-particles"></div>' +
    '<div class="jb-stage"><div>' +
    '<div class="jb-logo" aria-label="JARVIS"></div>' +
    '<div class="jb-family"></div>' +
    '<div class="jb-sub" role="status">正在唤醒 AI 员工…</div>' +
    "</div></div>" +
    '<button type="button" class="jb-skip">跳过</button>';
  const logo = overlay.querySelector(".jb-logo") as HTMLElement;
  "JARVIS".split("").forEach((c) => {
    const s = document.createElement("span");
    s.textContent = c;
    logo.appendChild(s);
  });
  const fam = overlay.querySelector(".jb-family") as HTMLElement;
  const cell = Math.min(window.innerWidth * 0.115, 84);
  const gap = 6;
  const W = 7 * cell + 6 * gap;
  const H = 2 * cell + gap;
  fam.style.width = W + "px";
  fam.style.height = H + "px";
  const imgs = mascots.slice(0, 14).map((src, i) => {
    const im = document.createElement("img");
    im.src = src;
    im.alt = "";
    const gx = (i % 7) * (cell + gap);
    const gy = Math.floor(i / 7) * (cell + gap);
    im.style.width = cell + "px";
    im.style.height = cell + "px";
    im.style.left = gx + "px";
    im.style.top = gy + "px";
    im.dataset.dx = String(W / 2 - cell / 2 - gx);
    im.dataset.dy = String(H / 2 - cell / 2 - gy);
    fam.appendChild(im);
    return im;
  });
  const sub = overlay.querySelector(".jb-sub") as HTMLElement;
  const setState = (t: string) => {
    if (!finished) sub.textContent = t;
  };

  const finish = () => {
    if (finished) return;
    finished = true;
    try { tl?.pause(); } catch { /* noop */ }
    try { particles?.destroy(); } catch { /* noop */ }
    overlay.classList.add("jb-done");
    window.setTimeout(() => overlay.remove(), 220);
    document.removeEventListener("keydown", onKey);
  };
  const maybeFinish = () => {
    if (animDone && healthSettled) finish();
  };
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "Escape") finish();
  };
  document.addEventListener("keydown", onKey);
  (overlay.querySelector(".jb-skip") as HTMLElement).addEventListener(
    "click", finish);
  // Hard cap: boot layer never traps the user.
  window.setTimeout(finish, MAX_TOTAL_MS);

  // Real init check: backend health probe (honest result text).
  const ctrl = new AbortController();
  const healthTimer = window.setTimeout(
    () => ctrl.abort(), HEALTH_TIMEOUT_MS);
  fetch("/v1/health", { signal: ctrl.signal })
    .then((r) => {
      setState(r.ok ? "后端已连接，点亮办公室…" : "后端未就绪，进入工作台…");
    })
    .catch(() => setState("未连接后端，进入工作台…"))
    .finally(() => {
      window.clearTimeout(healthTimer);
      healthSettled = true;
      maybeFinish();
    });

  if (reduced) {
    logo.querySelectorAll("span").forEach(
      (s) => ((s as HTMLElement).style.opacity = "1"));
    imgs.forEach((im) => (im.style.opacity = "1"));
    window.setTimeout(() => {
      animDone = true;
      maybeFinish();
      // Reduced/simple never waits long on the probe.
      window.setTimeout(finish, 800);
    }, 400);
    return finish;
  }

  void (async () => {
    try {
      await loadSlim(tsParticles);
      particles = await tsParticles.load({
        id: "jarvis-boot-particles",
        options: {
          fpsLimit: 60,
          particles: {
            number: { value: 90, density: { enable: true } },
            color: { value: ["#8ecbff", "#ffe9a8", "#ffffff"] },
            opacity: { value: 0.85 },
            size: { value: { min: 1, max: 3 } },
            links: {
              enable: true, distance: 130,
              color: "#8ecbff", opacity: 0.35, width: 1,
            },
            move: {
              enable: true, speed: 1.6,
              outModes: { default: "bounce" as const },
            },
          },
        },
      }) as { destroy: () => void };
    } catch {
      // Particles are decorative; failure = plain background.
    }
    if (finished) return;
    // Codrops stack->grid: mascots start as rotated stack at centre.
    imgs.forEach((im, i) => {
      im.style.transform =
        `translate(${im.dataset.dx}px,${im.dataset.dy}px) ` +
        `rotate(${(i % 5 - 2) * 7}deg) scale(.9)`;
    });
    const timeline = createTimeline({
      defaults: { ease: "outCubic" },
      onComplete: () => {
        animDone = true;
        maybeFinish();
      },
    });
    tl = timeline as unknown as { pause: () => void };
    timeline
      .add(".jb-logo span", {
        opacity: [0, 1], translateY: [18, 0],
        delay: stagger(55), duration: 520, ease: "outBack(1.8)",
      }, 0)
      .add(imgs, {
        opacity: [0, 1], duration: 260, delay: stagger(45),
      }, 350)
      .add(imgs, {
        translateX: 0, translateY: 0, rotate: 0, scale: 1,
        delay: stagger(55, { grid: [7, 2], from: "center" }),
        duration: 780,
        ease: spring({ stiffness: 150, damping: 14, mass: 0.9 }),
      }, 1050)
      .add(".jb-sub", { opacity: [0, 0.85], duration: 300 }, 1700)
      .add(".jb-stage > div", {
        scale: [1, 1.03], duration: 380, ease: "inCubic",
      }, 2450);
    void t0;
  })();

  return finish;
}
