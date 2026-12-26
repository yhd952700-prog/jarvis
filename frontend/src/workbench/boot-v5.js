/*
 * JARVIS 2.0 — Boot animation, fifth version (sole authority).
 * Hughes 2026-12-26 tentatively picked preview v5 and approved
 * swapping it in as the formal boot animation. The previous
 * mascot-family override code is deleted, not layered under this.
 *
 * Choreography (learned from Pokemon openings, nothing copied):
 * 14-colour particle ring -> mascots reassemble from particles one
 * by one (the one Digimon technique Hughes approved borrowing) ->
 * three vignette bands (morning meeting corner / desk area / tea
 * corner), each mascot doing its own work -> time-of-day greeting
 * -> group freeze + JARVIS, then the workbench opens.
 *
 * Host contract (unchanged): the loader assigns the failure
 * fallback to window.__JARVIS_BOOT_MOUNT__ first, then loads this
 * file, which replaces it. Single-file build inlines this source
 * right after that assignment. Uses the host's existing 14
 * AVATARS[].src assets; no redraw, no new library, no network
 * asset. Backend status comes only from the real /v1/health
 * response; never fake readiness.
 */
(function installJarvisBootV5() {
  "use strict";

  window.__JARVIS_BOOT_MOUNT__ = function mountJarvisBootV5(options) {
    options = options || {};
    var overlay = options.overlay;
    var mode = options.mode || "on";
    var suppliedMascots = Array.isArray(options.mascots)
      ? options.mascots : [];
    if (!overlay || !overlay.isConnected) return;

    var reducedMotion = false;
    try {
      reducedMotion = mode === "simple" ||
        !!(window.matchMedia &&
           window.matchMedia("(prefers-reduced-motion: reduce)").matches) ||
        document.body.classList.contains("reduce-motion");
    } catch (_) {
      reducedMotion = mode === "simple";
    }
    var lowSpec = (navigator.hardwareConcurrency || 8) <= 4;

    var mascotRecords = [];
    try {
      if (typeof AVATARS !== "undefined" && Array.isArray(AVATARS)) {
        mascotRecords = AVATARS.slice(0, 14).map(function (avatar, index) {
          return {
            src: avatar && avatar.src ? avatar.src : suppliedMascots[index],
            name: avatar && avatar.name
              ? String(avatar.name) : "吉祥物伙伴 " + (index + 1)
          };
        }).filter(function (item) { return !!item.src; });
      }
    } catch (_) { /* use host-provided sources below */ }
    if (!mascotRecords.length) {
      mascotRecords = suppliedMascots.slice(0, 14).map(function (src, index) {
        return { src: src, name: "吉祥物伙伴 " + (index + 1) };
      }).filter(function (item) { return !!item.src; });
    }

    var ROLES = [["CEO", "指挥全局"], ["负责人", "看板派活"],
      ["工程师", "敲键盘"], ["财务", "算账"], ["客服", "打电话"],
      ["设计", "画图"], ["文案", "写作"], ["数据", "分析"],
      ["运营", "排期"], ["质检", "检查"], ["仓库", "打包"],
      ["翻译", "翻文档"], ["研究", "查资料"], ["助理", "抱文件"]];
    var COLORS = ["#e8b4b8", "#a8c3a0", "#9db8d2", "#e6c98a", "#c3aed6",
      "#f2a65a", "#8ecae6", "#b5d99c", "#ffb4a2", "#a2d2ff", "#ffc8dd",
      "#cdb4db", "#90e0a8", "#ffd6a5"];
    var SCENES = [["晨会角 · 一起定今天的事", 0, 5],
      ["工位区 · 各干各的", 5, 12], ["茶水间旁 · 抱着文件跑", 12, 14]];

    var style = document.getElementById("jarvis-boot-v5-style");
    if (!style) {
      style = document.createElement("style");
      style.id = "jarvis-boot-v5-style";
      style.textContent = `
        /* --jb5-* 启动屏专用命名空间登记：只在 #jarvis-boot.jb5-boot
           内定义/使用，不进全局令牌层；跳过键高 44px。 */
        #jarvis-boot.jb5-boot{
          --jb5-ink:#2b2620; --jb5-muted:#8a7f70; --jb5-greet:#8a6f4d;
          position:fixed; inset:0; z-index:9999; overflow:hidden;
          color:var(--jb5-ink);
          background:radial-gradient(120vmin 90vmin at 50% 30%,
            #fff8ec,#f7ead2 55%,#efe0c8);
          font-family:system-ui,-apple-system,"PingFang SC",
            "Microsoft YaHei",sans-serif;
          opacity:0; transition:opacity .55s ease;
        }
        #jarvis-boot.jb5-boot.jb5-visible{opacity:1}
        #jarvis-boot.jb5-boot.jb5-leaving{opacity:0;pointer-events:none}
        #jarvis-boot.jb5-boot *{box-sizing:border-box}
        #jarvis-boot.jb5-boot .jb5-sun{
          position:absolute;left:50%;top:16%;width:34vmin;height:34vmin;
          transform:translate(-50%,-50%);border-radius:50%;
          background:radial-gradient(circle,#fff3d6 0%,#ffe3ae55 45%,
            transparent 70%);
          opacity:0;transition:opacity 1.2s;pointer-events:none}
        #jarvis-boot.jb5-boot .jb5-sun.jb5-in{opacity:1}
        #jarvis-boot.jb5-boot canvas.jb5-cv{
          position:absolute;inset:0;width:100%;height:100%;
          pointer-events:none}
        #jarvis-boot.jb5-boot .jb5-greet{
          position:absolute;left:0;right:0;top:3vmin;z-index:4;
          text-align:center;font-size:clamp(15px,2.4vmin,22px);
          color:var(--jb5-greet);font-weight:600;letter-spacing:.12em;
          opacity:0;transition:opacity .8s}
        #jarvis-boot.jb5-boot .jb5-greet.jb5-in{opacity:1}
        #jarvis-boot.jb5-boot .jb5-bands{
          position:absolute;left:50%;top:47%;
          transform:translate(-50%,-50%);width:min(92vmin,98vw);
          display:flex;flex-direction:column;gap:1.6vmin}
        #jarvis-boot.jb5-boot .jb5-band{
          border-radius:22px;padding:1.4vmin 1.6vmin;opacity:0;
          transform:translateY(14px);transition:all .7s ease}
        #jarvis-boot.jb5-boot .jb5-band.jb5-in{opacity:1;transform:none}
        #jarvis-boot.jb5-boot .jb5-band:nth-child(1){
          background:linear-gradient(90deg,#fdeeda,#fdf3e3)}
        #jarvis-boot.jb5-boot .jb5-band:nth-child(2){
          background:linear-gradient(90deg,#eaf2e4,#f2f6ec)}
        #jarvis-boot.jb5-boot .jb5-band:nth-child(3){
          background:linear-gradient(90deg,#e8eef7,#f0f3fa)}
        #jarvis-boot.jb5-boot .jb5-scene{
          font-size:clamp(10px,1.4vmin,13px);color:#9a8a72;
          font-weight:600;letter-spacing:.18em;margin-bottom:.6vmin}
        #jarvis-boot.jb5-boot .jb5-row{
          display:grid;grid-template-columns:repeat(7,1fr);gap:1.2vmin}
        #jarvis-boot.jb5-boot .jb5-row.jb5-five{
          grid-template-columns:repeat(5,1fr);width:72%;margin:0 auto}
        #jarvis-boot.jb5-boot .jb5-row.jb5-two{
          grid-template-columns:repeat(2,1fr);width:30%;margin:0 auto}
        @media(max-width:640px){
          #jarvis-boot.jb5-boot .jb5-greet{top:1.5vmin}
          #jarvis-boot.jb5-boot .jb5-bands{top:48%;gap:1vmin}
          #jarvis-boot.jb5-boot .jb5-band{padding:1vmin 1.2vmin}
          #jarvis-boot.jb5-boot .jb5-row{
            grid-template-columns:repeat(4,1fr);gap:.8vmin}
          #jarvis-boot.jb5-boot .jb5-row.jb5-five{
            grid-template-columns:repeat(3,1fr);width:100%}
          #jarvis-boot.jb5-boot .jb5-row.jb5-two{width:52%}
          #jarvis-boot.jb5-boot .jb5-caption{bottom:7vmin}
          #jarvis-boot.jb5-boot .jb5-sub{display:none}}
        #jarvis-boot.jb5-boot .jb5-card{
          opacity:0;transform:translateY(30px) scale(.5) rotate(-5deg);
          transition:all .5s cubic-bezier(.2,1.7,.4,1);
          text-align:center;cursor:pointer}
        #jarvis-boot.jb5-boot .jb5-card.jb5-in{opacity:1;transform:none}
        #jarvis-boot.jb5-boot .jb5-card img{
          width:100%;aspect-ratio:1;object-fit:contain;border-radius:16px;
          mix-blend-mode:multiply;
          animation:jb5-bob 1.15s ease-in-out infinite alternate;
          transition:transform .25s}
        #jarvis-boot.jb5-boot .jb5-card:nth-child(odd) img{
          animation-duration:.95s}
        #jarvis-boot.jb5-boot .jb5-card:nth-child(3n) img{
          animation-name:jb5-sway}
        #jarvis-boot.jb5-boot .jb5-card:hover img{
          transform:scale(1.12) rotate(-3deg)}
        #jarvis-boot.jb5-boot .jb5-card.jb5-jump img{
          animation:jb5-jump .55s ease}
        @keyframes jb5-bob{from{transform:translateY(0)}
          to{transform:translateY(-6px)}}
        @keyframes jb5-sway{from{transform:rotate(-3deg)}
          to{transform:rotate(3deg)}}
        @keyframes jb5-jump{0%{transform:translateY(0)}
          40%{transform:translateY(-18px) scale(1.08)}
          100%{transform:translateY(0)}}
        #jarvis-boot.jb5-boot .jb5-role{
          font-size:clamp(10px,1.5vmin,14px);font-weight:600;margin-top:2px}
        #jarvis-boot.jb5-boot .jb5-work{
          font-size:clamp(9px,1.3vmin,12px);color:var(--jb5-muted)}
        #jarvis-boot.jb5-boot .jb5-dots i{
          display:inline-block;width:4px;height:4px;border-radius:50%;
          background:#b09a7a;margin:0 1px;animation:jb5-blink .8s infinite}
        #jarvis-boot.jb5-boot .jb5-dots i:nth-child(2){animation-delay:.2s}
        #jarvis-boot.jb5-boot .jb5-dots i:nth-child(3){animation-delay:.4s}
        @keyframes jb5-blink{0%,100%{opacity:.2}50%{opacity:1}}
        #jarvis-boot.jb5-boot .jb5-caption{
          position:absolute;left:0;right:0;bottom:9vmin;text-align:center;
          font-size:clamp(22px,4.5vmin,42px);letter-spacing:.45em;
          font-weight:700;opacity:0;transform:scale(.8);
          transition:all .6s cubic-bezier(.2,1.6,.4,1)}
        #jarvis-boot.jb5-boot .jb5-caption.jb5-in{opacity:1;transform:none}
        #jarvis-boot.jb5-boot .jb5-sub{
          position:absolute;left:0;right:0;bottom:5.5vmin;
          text-align:center;font-size:13px;color:var(--jb5-muted);
          opacity:0;transition:opacity .6s}
        #jarvis-boot.jb5-boot .jb5-sub.jb5-in{opacity:1}
        #jarvis-boot.jb5-boot .jb5-status{
          position:absolute;left:18px;bottom:20px;z-index:5;
          display:flex;align-items:center;gap:8px;font-size:12px;
          color:var(--jb5-muted)}
        #jarvis-boot.jb5-boot .jb5-status-dot{
          width:7px;height:7px;border-radius:50%;background:#d4a25c;flex:none}
        #jarvis-boot.jb5-boot .jb5-status[data-state="ok"] .jb5-status-dot{
          background:#65c79a}
        #jarvis-boot.jb5-boot .jb5-skip{
          position:absolute;right:18px;bottom:16px;z-index:5;
          min-height:44px;padding:9px 18px;font-size:14px;cursor:pointer;
          border:1px solid #d8cfc2;background:#fffdf9;border-radius:999px;
          color:var(--jb5-ink)}
        #jarvis-boot.jb5-boot .jb5-skip:focus-visible{
          outline:2px solid var(--jb5-greet);outline-offset:2px}
        #jarvis-boot.jb5-boot.jb5-simple *,
        #jarvis-boot.jb5-boot.jb5-simple *:before,
        #jarvis-boot.jb5-boot.jb5-simple *:after{
          animation:none;transition:none}
        @media(prefers-reduced-motion:reduce){
          #jarvis-boot.jb5-boot .jb5-card img,
          #jarvis-boot.jb5-boot .jb5-dots i{animation:none}
          #jarvis-boot.jb5-boot .jb5-card,
          #jarvis-boot.jb5-boot .jb5-band{transition:none}}
      `;
      document.head.appendChild(style);
    }

    overlay.classList.add("jb5-boot");
    overlay.setAttribute("role", "status");
    overlay.setAttribute("aria-label", "JARVIS 正在启动");
    overlay.setAttribute("aria-live", "polite");
    var hour = new Date().getHours();
    var greeting = (hour < 6 ? "夜深了" : hour < 12 ? "早上好"
      : hour < 18 ? "下午好" : "晚上好") + "，今天也一起干活";
    overlay.innerHTML =
      '<div class="jb5-sun" aria-hidden="true"></div>' +
      '<canvas class="jb5-cv" aria-hidden="true"></canvas>' +
      '<div class="jb5-greet"></div>' +
      '<div class="jb5-bands"></div>' +
      '<div class="jb5-caption">J A R V I S</div>' +
      '<div class="jb5-sub">14 家族 · 各就各位 · 开工</div>' +
      '<div class="jb5-status" data-state="checking">' +
      '<span class="jb5-status-dot"></span>' +
      '<span class="jb5-status-text">正在唤醒 JARVIS 核心…</span></div>' +
      '<button class="jb5-skip" type="button">跳过动画</button>';
    overlay.querySelector(".jb5-greet").textContent = greeting;

    var bandsEl = overlay.querySelector(".jb5-bands");
    var cards = [];
    SCENES.forEach(function (scene) {
      var band = document.createElement("div");
      band.className = "jb5-band";
      var label = document.createElement("div");
      label.className = "jb5-scene";
      label.textContent = scene[0];
      band.appendChild(label);
      var row = document.createElement("div");
      var count = scene[2] - scene[1];
      row.className = "jb5-row" +
        (count === 2 ? " jb5-two" : count < 7 ? " jb5-five" : "");
      for (var i = scene[1]; i < scene[2]; i++) {
        var card = document.createElement("div");
        card.className = "jb5-card";
        var img = document.createElement("img");
        img.alt = mascotRecords[i] ? mascotRecords[i].name : ROLES[i][0];
        img.decoding = "async";
        img.loading = "eager";
        img.addEventListener("error", function () {
          this.style.visibility = "hidden";
        });
        if (mascotRecords[i]) img.src = mascotRecords[i].src;
        card.appendChild(img);
        var role = document.createElement("div");
        role.className = "jb5-role";
        role.textContent = ROLES[i][0];
        card.appendChild(role);
        var work = document.createElement("div");
        work.className = "jb5-work";
        work.textContent = ROLES[i][1] + " ";
        var dots = document.createElement("span");
        dots.className = "jb5-dots";
        dots.innerHTML = "<i></i><i></i><i></i>";
        work.appendChild(dots);
        card.appendChild(work);
        (function (el) {
          el.addEventListener("click", function () {
            el.classList.remove("jb5-jump");
            void el.offsetWidth;
            el.classList.add("jb5-jump");
          });
        })(card);
        row.appendChild(card);
        cards[i] = card;
      }
      band.appendChild(row);
      bandsEl.appendChild(band);
    });

    var status = overlay.querySelector(".jb5-status");
    var statusText = overlay.querySelector(".jb5-status-text");
    var canvas = overlay.querySelector(".jb5-cv");
    var ctx = canvas.getContext ? canvas.getContext("2d") : null;
    var W = 0, H = 0, parts = [], bursts = [], raf = 0, timers = [];
    var done = false, healthController = null, healthTimer = null;

    function resize() {
      W = canvas.width = window.innerWidth;
      H = canvas.height = window.innerHeight;
    }
    function ring() {
      parts = [];
      var n = reducedMotion ? 0 : (lowSpec ? 600 : 1600);
      for (var i = 0; i < n; i++) {
        parts.push({
          a: Math.random() * Math.PI * 2,
          r: Math.min(W, H) * (0.16 + Math.random() * 0.24),
          sp: 0.005 + Math.random() * 0.011,
          c: COLORS[i % 14], s: 1 + Math.random() * 2.6,
          ph: Math.random() * 6.28
        });
      }
    }
    function burst(card, color) {
      if (reducedMotion || !card) return;
      var r = card.getBoundingClientRect();
      var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      var n = lowSpec ? 14 : 34;
      for (var i = 0; i < n; i++) {
        var a = Math.random() * Math.PI * 2, d = 40 + Math.random() * 90;
        bursts.push({ x: cx + Math.cos(a) * d, y: cy + Math.sin(a) * d,
          tx: cx, ty: cy, c: color, s: 1 + Math.random() * 2.4, t: 0 });
      }
    }
    function draw(t) {
      if (!ctx || done) return;
      ctx.clearRect(0, 0, W, H);
      var cx = W / 2, cy = H * 0.44;
      parts.forEach(function (p) {
        p.a += p.sp;
        var rr = p.r + Math.sin(t / 650 + p.ph) * 9;
        ctx.beginPath();
        ctx.arc(cx + Math.cos(p.a) * rr, cy + Math.sin(p.a) * rr * 0.7,
          p.s, 0, 6.29);
        ctx.fillStyle = p.c; ctx.globalAlpha = 0.7; ctx.fill();
      });
      bursts = bursts.filter(function (b) { return b.t < 1; });
      bursts.forEach(function (b) {
        b.t += 0.045;
        var x = b.x + (b.tx - b.x) * b.t;
        var y = b.y + (b.ty - b.y) * b.t - Math.sin(b.t * Math.PI) * 16;
        ctx.beginPath();
        ctx.arc(x, y, b.s * (1 - b.t * 0.5), 0, 6.29);
        ctx.fillStyle = b.c; ctx.globalAlpha = 1 - b.t * 0.6; ctx.fill();
      });
      ctx.globalAlpha = 1;
      raf = window.requestAnimationFrame(draw);
    }
    function showAll() {
      overlay.querySelector(".jb5-sun").classList.add("jb5-in");
      overlay.querySelector(".jb5-greet").classList.add("jb5-in");
      overlay.querySelectorAll(".jb5-band").forEach(function (b) {
        b.classList.add("jb5-in");
      });
      cards.forEach(function (c) { if (c) c.classList.add("jb5-in"); });
      overlay.querySelector(".jb5-caption").classList.add("jb5-in");
      overlay.querySelector(".jb5-sub").classList.add("jb5-in");
    }
    function finish() {
      if (done) return;
      done = true;
      timers.forEach(function (id) { window.clearTimeout(id); });
      timers = [];
      if (raf) window.cancelAnimationFrame(raf);
      if (healthTimer) window.clearTimeout(healthTimer);
      if (healthController) {
        try { healthController.abort(); } catch (_) {}
      }
      window.removeEventListener("resize", resize);
      document.removeEventListener("keydown", onKeydown, true);
      overlay.classList.add("jb5-leaving");
      window.setTimeout(function () {
        if (overlay && overlay.parentNode) {
          overlay.parentNode.removeChild(overlay);
        }
      }, 580);
    }
    function onKeydown(event) {
      if (event.key === "Escape") finish();
    }
    overlay.querySelector(".jb5-skip")
      .addEventListener("click", finish, { once: true });
    document.addEventListener("keydown", onKeydown, true);

    // Only report the actual health endpoint response.
    if (typeof AbortController !== "undefined") {
      healthController = new AbortController();
      healthTimer = window.setTimeout(function () {
        try { healthController.abort(); } catch (_) {}
      }, 1250);
      try {
        fetch("/v1/health", {
          method: "GET", credentials: "same-origin", cache: "no-store",
          signal: healthController.signal
        }).then(function (response) {
          if (!response.ok) {
            throw new Error("health endpoint returned " + response.status);
          }
          if (done) return;
          status.dataset.state = "ok";
          statusText.textContent = "服务接口已响应 · 正在进入工作台";
        }).catch(function () {
          if (done) return;
          status.dataset.state = "offline";
          statusText.textContent = "后端暂不可达 · 仍将打开工作台";
        }).finally(function () {
          if (healthTimer) window.clearTimeout(healthTimer);
        });
      } catch (_) {
        status.dataset.state = "offline";
        statusText.textContent = "后端暂不可达 · 仍将打开工作台";
      }
    }

    window.addEventListener("resize", resize);
    resize();
    if (reducedMotion) {
      overlay.classList.add("jb5-simple", "jb5-visible");
      showAll();
      statusText.textContent = "JARVIS 正在打开工作台…";
      timers.push(window.setTimeout(finish, 1050));
    } else {
      window.requestAnimationFrame(function () {
        if (!done) overlay.classList.add("jb5-visible");
      });
      ring();
      if (ctx) raf = window.requestAnimationFrame(draw);
      timers.push(window.setTimeout(function () {
        overlay.querySelector(".jb5-sun").classList.add("jb5-in");
        overlay.querySelector(".jb5-greet").classList.add("jb5-in");
      }, 350));
      SCENES.forEach(function (scene, bi) {
        timers.push(window.setTimeout(function () {
          overlay.querySelectorAll(".jb5-band")[bi]
            .classList.add("jb5-in");
        }, 650 + bi * 950));
      });
      cards.forEach(function (card, i) {
        timers.push(window.setTimeout(function () {
          burst(card, COLORS[i]);
          if (card) card.classList.add("jb5-in");
        }, 800 + i * 150));
      });
      timers.push(window.setTimeout(function () {
        parts.forEach(function (p) { p.sp *= 0.15; });
      }, 800 + 14 * 150));
      timers.push(window.setTimeout(showAll, 800 + 14 * 150 + 1000));
      timers.push(window.setTimeout(finish, 800 + 14 * 150 + 1600));
    }
    return finish;
  };
  try {
    Object.defineProperty(window.__JARVIS_BOOT_MOUNT__, "name",
      { value: "mountJarvisBootV5" });
  } catch (_) { /* name is diagnostic only */ }
})();
