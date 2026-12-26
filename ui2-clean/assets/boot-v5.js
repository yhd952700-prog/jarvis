(function() {
  window.__JARVIS_BOOT_MOUNT__ = function(j) {
    j = j || {};
    var e = j.overlay, N = j.mode || "on", V = Array.isArray(j.mascots) ? j.mascots : [];
    if (!e || !e.isConnected) return;
    var f = !1;
    try {
      f = N === "simple" || !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) || document.body.classList.contains("reduce-motion");
    } catch {
      f = N === "simple";
    }
    var O = (navigator.hardwareConcurrency || 8) <= 4, l = [];
    try {
      typeof AVATARS < "u" && Array.isArray(AVATARS) && (l = AVATARS.slice(0, 14).map(function(t, a) {
        return {
          src: t && t.src ? t.src : V[a],
          name: t && t.name ? String(t.name) : "吉祥物伙伴 " + (a + 1)
        };
      }).filter(function(t) {
        return !!t.src;
      }));
    } catch {
    }
    l.length || (l = V.slice(0, 14).map(function(t, a) {
      return { src: t, name: "吉祥物伙伴 " + (a + 1) };
    }).filter(function(t) {
      return !!t.src;
    }));
    var M = [
      ["CEO", "指挥全局"],
      ["负责人", "看板派活"],
      ["工程师", "敲键盘"],
      ["财务", "算账"],
      ["客服", "打电话"],
      ["设计", "画图"],
      ["文案", "写作"],
      ["数据", "分析"],
      ["运营", "排期"],
      ["质检", "检查"],
      ["仓库", "打包"],
      ["翻译", "翻文档"],
      ["研究", "查资料"],
      ["助理", "抱文件"]
    ], I = [
      "#e8b4b8",
      "#a8c3a0",
      "#9db8d2",
      "#e6c98a",
      "#c3aed6",
      "#f2a65a",
      "#8ecae6",
      "#b5d99c",
      "#ffb4a2",
      "#a2d2ff",
      "#ffc8dd",
      "#cdb4db",
      "#90e0a8",
      "#ffd6a5"
    ], J = [
      ["晨会角 · 一起定今天的事", 0, 5],
      ["工位区 · 各干各的", 5, 12],
      ["茶水间旁 · 抱着文件跑", 12, 14]
    ], v = document.getElementById("jarvis-boot-v5-style");
    v || (v = document.createElement("style"), v.id = "jarvis-boot-v5-style", v.textContent = `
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
      `, document.head.appendChild(v)), e.classList.add("jb5-boot"), e.setAttribute("role", "status"), e.setAttribute("aria-label", "JARVIS 正在启动"), e.setAttribute("aria-live", "polite");
    var T = (/* @__PURE__ */ new Date()).getHours(), F = (T < 6 ? "夜深了" : T < 12 ? "早上好" : T < 18 ? "下午好" : "晚上好") + "，今天也一起干活";
    e.innerHTML = '<div class="jb5-sun" aria-hidden="true"></div><canvas class="jb5-cv" aria-hidden="true"></canvas><div class="jb5-greet"></div><div class="jb5-bands"></div><div class="jb5-caption">J A R V I S</div><div class="jb5-sub">14 家族 · 各就各位 · 开工</div><div class="jb5-status" data-state="checking"><span class="jb5-status-dot"></span><span class="jb5-status-text">正在唤醒 JARVIS 核心…</span></div><button class="jb5-skip" type="button">跳过动画</button>', e.querySelector(".jb5-greet").textContent = F;
    var W = e.querySelector(".jb5-bands"), z = [];
    J.forEach(function(t) {
      var a = document.createElement("div");
      a.className = "jb5-band";
      var r = document.createElement("div");
      r.className = "jb5-scene", r.textContent = t[0], a.appendChild(r);
      var o = document.createElement("div"), s = t[2] - t[1];
      o.className = "jb5-row" + (s === 2 ? " jb5-two" : s < 7 ? " jb5-five" : "");
      for (var n = t[1]; n < t[2]; n++) {
        var b = document.createElement("div");
        b.className = "jb5-card";
        var c = document.createElement("img");
        c.alt = l[n] ? l[n].name : M[n][0], c.decoding = "async", c.loading = "eager", c.addEventListener("error", function() {
          this.style.visibility = "hidden";
        }), l[n] && (c.src = l[n].src), b.appendChild(c);
        var m = document.createElement("div");
        m.className = "jb5-role", m.textContent = M[n][0], b.appendChild(m);
        var C = document.createElement("div");
        C.className = "jb5-work", C.textContent = M[n][1] + " ";
        var R = document.createElement("span");
        R.className = "jb5-dots", R.innerHTML = "<i></i><i></i><i></i>", C.appendChild(R), b.appendChild(C), function(L) {
          L.addEventListener("click", function() {
            L.classList.remove("jb5-jump"), L.offsetWidth, L.classList.add("jb5-jump");
          });
        }(b), o.appendChild(b), z[n] = b;
      }
      a.appendChild(o), W.appendChild(a);
    });
    var _ = e.querySelector(".jb5-status"), y = e.querySelector(".jb5-status-text"), w = e.querySelector(".jb5-cv"), i = w.getContext ? w.getContext("2d") : null, x = 0, A = 0, E = [], S = [], k = 0, d = [], u = !1, p = null, h = null;
    function q() {
      x = w.width = window.innerWidth, A = w.height = window.innerHeight;
    }
    function U() {
      E = [];
      for (var t = f ? 0 : O ? 600 : 1600, a = 0; a < t; a++)
        E.push({
          a: Math.random() * Math.PI * 2,
          r: Math.min(x, A) * (0.16 + Math.random() * 0.24),
          sp: 5e-3 + Math.random() * 0.011,
          c: I[a % 14],
          s: 1 + Math.random() * 2.6,
          ph: Math.random() * 6.28
        });
    }
    function D(t, a) {
      if (!(f || !t))
        for (var r = t.getBoundingClientRect(), o = r.left + r.width / 2, s = r.top + r.height / 2, n = O ? 14 : 34, b = 0; b < n; b++) {
          var c = Math.random() * Math.PI * 2, m = 40 + Math.random() * 90;
          S.push({
            x: o + Math.cos(c) * m,
            y: s + Math.sin(c) * m,
            tx: o,
            ty: s,
            c: a,
            s: 1 + Math.random() * 2.4,
            t: 0
          });
        }
    }
    function Y(t) {
      if (!(!i || u)) {
        i.clearRect(0, 0, x, A);
        var a = x / 2, r = A * 0.44;
        E.forEach(function(o) {
          o.a += o.sp;
          var s = o.r + Math.sin(t / 650 + o.ph) * 9;
          i.beginPath(), i.arc(
            a + Math.cos(o.a) * s,
            r + Math.sin(o.a) * s * 0.7,
            o.s,
            0,
            6.29
          ), i.fillStyle = o.c, i.globalAlpha = 0.7, i.fill();
        }), S = S.filter(function(o) {
          return o.t < 1;
        }), S.forEach(function(o) {
          o.t += 0.045;
          var s = o.x + (o.tx - o.x) * o.t, n = o.y + (o.ty - o.y) * o.t - Math.sin(o.t * Math.PI) * 16;
          i.beginPath(), i.arc(s, n, o.s * (1 - o.t * 0.5), 0, 6.29), i.fillStyle = o.c, i.globalAlpha = 1 - o.t * 0.6, i.fill();
        }), i.globalAlpha = 1, k = window.requestAnimationFrame(Y);
      }
    }
    function B() {
      e.querySelector(".jb5-sun").classList.add("jb5-in"), e.querySelector(".jb5-greet").classList.add("jb5-in"), e.querySelectorAll(".jb5-band").forEach(function(t) {
        t.classList.add("jb5-in");
      }), z.forEach(function(t) {
        t && t.classList.add("jb5-in");
      }), e.querySelector(".jb5-caption").classList.add("jb5-in"), e.querySelector(".jb5-sub").classList.add("jb5-in");
    }
    function g() {
      if (!u) {
        if (u = !0, d.forEach(function(t) {
          window.clearTimeout(t);
        }), d = [], k && window.cancelAnimationFrame(k), h && window.clearTimeout(h), p)
          try {
            p.abort();
          } catch {
          }
        window.removeEventListener("resize", q), document.removeEventListener("keydown", P, !0), e.classList.add("jb5-leaving"), window.setTimeout(function() {
          e && e.parentNode && e.parentNode.removeChild(e);
        }, 580);
      }
    }
    function P(t) {
      t.key === "Escape" && g();
    }
    if (e.querySelector(".jb5-skip").addEventListener("click", g, { once: !0 }), document.addEventListener("keydown", P, !0), typeof AbortController < "u") {
      p = new AbortController(), h = window.setTimeout(function() {
        try {
          p.abort();
        } catch {
        }
      }, 1250);
      try {
        fetch("/v1/health", {
          method: "GET",
          credentials: "same-origin",
          cache: "no-store",
          signal: p.signal
        }).then(function(t) {
          if (!t.ok)
            throw new Error("health endpoint returned " + t.status);
          u || (_.dataset.state = "ok", y.textContent = "服务接口已响应 · 正在进入工作台");
        }).catch(function() {
          u || (_.dataset.state = "offline", y.textContent = "后端暂不可达 · 仍将打开工作台");
        }).finally(function() {
          h && window.clearTimeout(h);
        });
      } catch {
        _.dataset.state = "offline", y.textContent = "后端暂不可达 · 仍将打开工作台";
      }
    }
    return window.addEventListener("resize", q), q(), f ? (e.classList.add("jb5-simple", "jb5-visible"), B(), y.textContent = "JARVIS 正在打开工作台…", d.push(window.setTimeout(g, 1050))) : (window.requestAnimationFrame(function() {
      u || e.classList.add("jb5-visible");
    }), U(), i && (k = window.requestAnimationFrame(Y)), d.push(window.setTimeout(function() {
      e.querySelector(".jb5-sun").classList.add("jb5-in"), e.querySelector(".jb5-greet").classList.add("jb5-in");
    }, 350)), J.forEach(function(t, a) {
      d.push(window.setTimeout(function() {
        e.querySelectorAll(".jb5-band")[a].classList.add("jb5-in");
      }, 650 + a * 950));
    }), z.forEach(function(t, a) {
      d.push(window.setTimeout(function() {
        D(t, I[a]), t && t.classList.add("jb5-in");
      }, 800 + a * 150));
    }), d.push(window.setTimeout(function() {
      E.forEach(function(t) {
        t.sp *= 0.15;
      });
    }, 800 + 14 * 150)), d.push(window.setTimeout(B, 800 + 14 * 150 + 1e3)), d.push(window.setTimeout(g, 800 + 14 * 150 + 1600))), g;
  };
  try {
    Object.defineProperty(
      window.__JARVIS_BOOT_MOUNT__,
      "name",
      { value: "mountJarvisBootV5" }
    );
  } catch {
  }
})();
