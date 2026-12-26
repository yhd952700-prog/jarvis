(function() {
  window.__JARVIS_BOOT_MOUNT__ = function(i) {
    i = i || {};
    var o = i.overlay, v = i.mode || "on", u = Array.isArray(i.mascots) ? i.mascots : [];
    if (!o || !o.isConnected) return;
    var g = !1;
    try {
      g = v === "simple" || !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) || document.body.classList.contains("reduce-motion");
    } catch {
      g = v === "simple";
    }
    var b = [];
    try {
      typeof AVATARS < "u" && Array.isArray(AVATARS) && (b = AVATARS.slice(0, 14).map(function(t, r) {
        return {
          src: t && t.src ? t.src : u[r],
          name: t && t.name ? String(t.name) : "吉祥物伙伴 " + (r + 1)
        };
      }).filter(function(t) {
        return !!t.src;
      }));
    } catch {
    }
    b.length || (b = u.slice(0, 14).map(function(t, r) {
      return { src: t, name: "吉祥物伙伴 " + (r + 1) };
    }).filter(function(t) {
      return !!t.src;
    }));
    var a = {
      fade: ".55s ease",
      brand: ".9s cubic-bezier(.2,.8,.2,1) .12s",
      divider: ".7s ease .62s",
      familyTitle: ".55s ease .78s",
      mascot: ".72s cubic-bezier(.16,1,.3,1)",
      caption: ".65s ease 1.75s",
      status: ".55s ease 1.95s",
      progress: ".5s ease 2.08s",
      scan: "1.55s ease-in-out"
    }, s = document.getElementById("jarvis-mascot-boot-style");
    s || (s = document.createElement("style"), s.id = "jarvis-mascot-boot-style", s.textContent = `
        /* --jm-* 启动屏专用命名空间登记（design-system P2-12）：
           只在 #jarvis-boot.jm-boot 内定义/使用，不进全局令牌层，
           与工作台 --amber 等令牌互不覆盖；跳过键高 44px。 */
        #jarvis-boot.jm-boot {
          --jm-gold:#e9c98a; --jm-gold-soft:#b89055; --jm-green:#65c79a;
          --jm-ink:#f8f4e9; --jm-muted:rgba(238,235,220,.68);
          position:fixed; inset:0; z-index:9999; overflow:hidden;
          display:grid; place-items:center; color:var(--jm-ink);
          background:
            radial-gradient(ellipse at 50% 38%,rgba(36,91,69,.42) 0%,transparent 42%),
            radial-gradient(ellipse at 18% 84%,rgba(174,126,62,.15) 0%,transparent 35%),
            linear-gradient(145deg,#07120f 0%,#0b1d17 48%,#111810 100%);
          font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
          opacity:0; transition:opacity ${a.fade};
        }
        #jarvis-boot.jm-boot.jm-visible{opacity:1}
        #jarvis-boot.jm-boot.jm-leaving{opacity:0; pointer-events:none}
        #jarvis-boot.jm-boot *{box-sizing:border-box}
        #jarvis-boot.jm-boot .jm-grain{
          position:absolute;inset:0;pointer-events:none;opacity:.2;
          background-image:radial-gradient(rgba(255,255,255,.2) .55px,transparent .7px);
          background-size:5px 5px;mask-image:linear-gradient(transparent,#000 18%,#000 82%,transparent)
        }
        #jarvis-boot.jm-boot .jm-orbit{
          position:absolute;width:min(76vw,760px);aspect-ratio:1;border:1px solid rgba(221,190,126,.13);
          border-radius:50%;left:50%;top:43%;transform:translate(-50%,-50%);
          box-shadow:0 0 80px rgba(88,177,133,.08),inset 0 0 80px rgba(88,177,133,.04);
          pointer-events:none
        }
        #jarvis-boot.jm-boot .jm-orbit:before,#jarvis-boot.jm-boot .jm-orbit:after{
          content:"";position:absolute;inset:12%;border:1px solid rgba(221,190,126,.12);border-radius:50%;transform:rotate(-24deg) scaleY(.42)
        }
        #jarvis-boot.jm-boot .jm-orbit:after{inset:22%;transform:rotate(32deg) scaleY(.55);border-color:rgba(101,199,154,.16)}
        #jarvis-boot.jm-boot .jm-light{
          position:absolute;width:44vw;height:44vw;max-width:520px;max-height:520px;left:50%;top:37%;
          transform:translate(-50%,-50%);border-radius:50%;pointer-events:none;
          background:radial-gradient(circle,rgba(231,196,127,.12),rgba(75,157,117,.06) 38%,transparent 70%);
          filter:blur(12px)
        }
        #jarvis-boot.jm-boot .jm-wrap{
          position:relative;z-index:1;width:min(940px,calc(100vw - 44px));padding:38px 18px 34px;
          display:flex;flex-direction:column;align-items:center;text-align:center
        }
        #jarvis-boot.jm-boot .jm-brand{
          display:flex;flex-direction:column;align-items:center;opacity:0;transform:translateY(12px) scale(.97)
        }
        #jarvis-boot.jm-boot.jm-visible .jm-brand{animation:jm-brand-in ${a.brand} forwards}
        #jarvis-boot.jm-boot .jm-mark{
          width:72px;height:72px;display:grid;place-items:center;position:relative;margin-bottom:9px;
          border:1px solid rgba(233,201,138,.32);border-radius:23px;
          background:linear-gradient(145deg,rgba(255,255,255,.11),rgba(255,255,255,.025));
          box-shadow:0 0 44px rgba(213,173,99,.13),inset 0 1px rgba(255,255,255,.16)
        }
        #jarvis-boot.jm-boot .jm-mark:before{content:"";position:absolute;inset:-7px;border:1px solid rgba(101,199,154,.17);border-radius:28px}
        #jarvis-boot.jm-boot .jm-mark svg{width:43px;height:43px;filter:drop-shadow(0 0 13px rgba(233,201,138,.32))}
        #jarvis-boot.jm-boot .jm-wordmark{font-size:clamp(31px,5vw,49px);font-weight:650;letter-spacing:.34em;padding-left:.34em;line-height:1.12;color:#f2dfb8;text-shadow:0 2px 26px rgba(224,185,112,.18)}
        #jarvis-boot.jm-boot .jm-tagline{margin-top:9px;font-size:11px;letter-spacing:.28em;text-transform:uppercase;color:rgba(221,205,170,.72)}
        #jarvis-boot.jm-boot .jm-divider{width:92px;height:1px;margin:21px auto 17px;background:linear-gradient(90deg,transparent,rgba(233,201,138,.68),transparent);opacity:0}
        #jarvis-boot.jm-boot.jm-visible .jm-divider{animation:jm-fade-in ${a.divider} forwards}
        #jarvis-boot.jm-boot .jm-family-title{font-size:10px;letter-spacing:.3em;color:rgba(229,216,188,.72);margin-bottom:15px;opacity:0}
        #jarvis-boot.jm-boot.jm-visible .jm-family-title{animation:jm-fade-in ${a.familyTitle} forwards}
        #jarvis-boot.jm-boot .jm-family{
          width:min(780px,100%);display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:12px;
          perspective:700px
        }
        #jarvis-boot.jm-boot .jm-mascot{
          min-width:0;aspect-ratio:1;position:relative;display:grid;place-items:center;
          border:1px solid rgba(221,190,126,.17);border-radius:18px;
          background:linear-gradient(145deg,rgba(255,255,255,.105),rgba(255,255,255,.025));
          box-shadow:0 8px 25px rgba(0,0,0,.18),inset 0 1px rgba(255,255,255,.1);
          opacity:0;transform:translateY(20px) scale(.82) rotateX(12deg);overflow:hidden
        }
        #jarvis-boot.jm-boot.jm-visible .jm-mascot{animation:jm-mascot-in ${a.mascot} both;animation-delay:var(--jm-delay,1s)}
        #jarvis-boot.jm-boot .jm-mascot:after{content:"";position:absolute;inset:0;background:radial-gradient(circle at 50% 15%,rgba(255,255,255,.13),transparent 62%);pointer-events:none}
        #jarvis-boot.jm-boot .jm-mascot img{width:100%;height:100%;padding:5px;object-fit:contain;display:block;filter:drop-shadow(0 4px 8px rgba(0,0,0,.22))}
        #jarvis-boot.jm-boot .jm-caption{margin-top:17px;font-size:clamp(13px,1.7vw,16px);letter-spacing:.08em;color:#f0e4ca;opacity:0;transform:translateY(8px)}
        #jarvis-boot.jm-boot.jm-visible .jm-caption{animation:jm-fade-up ${a.caption} forwards}
        #jarvis-boot.jm-boot .jm-status{display:flex;align-items:center;gap:9px;margin-top:18px;font-size:12px;color:var(--jm-muted);min-height:20px;opacity:0}
        #jarvis-boot.jm-boot.jm-visible .jm-status{animation:jm-fade-in ${a.status} forwards}
        #jarvis-boot.jm-boot .jm-status-dot{width:7px;height:7px;border-radius:50%;background:var(--jm-gold);box-shadow:0 0 12px rgba(233,201,138,.65);flex:none}
        #jarvis-boot.jm-boot .jm-status[data-state="ok"] .jm-status-dot{background:var(--jm-green);box-shadow:0 0 12px rgba(101,199,154,.75)}
        #jarvis-boot.jm-boot .jm-status[data-state="offline"] .jm-status-dot{background:#d4a25c;box-shadow:0 0 10px rgba(212,162,92,.5)}
        #jarvis-boot.jm-boot .jm-progress{height:2px;width:min(280px,58vw);margin-top:16px;border-radius:10px;background:rgba(255,255,255,.12);overflow:hidden;opacity:0}
        #jarvis-boot.jm-boot.jm-visible .jm-progress{animation:jm-fade-in ${a.progress} forwards}
        #jarvis-boot.jm-boot .jm-progress:before{content:"";display:block;width:34%;height:100%;border-radius:10px;background:linear-gradient(90deg,transparent,#e9c98a,#65c79a,transparent);animation:jm-scan ${a.scan} infinite}
        #jarvis-boot.jm-boot .jm-skip{
          position:absolute;right:20px;bottom:18px;z-index:4;min-height:44px;padding:8px 16px;
          color:rgba(246,239,221,.8);font-size:12px;letter-spacing:.06em;
          border:1px solid rgba(233,201,138,.25);border-radius:999px;background:rgba(255,255,255,.055);
          cursor:pointer;backdrop-filter:blur(12px)
        }
        #jarvis-boot.jm-boot .jm-skip:hover{background:rgba(255,255,255,.12);border-color:rgba(233,201,138,.5)}
        #jarvis-boot.jm-boot .jm-skip:focus-visible{outline:2px solid var(--jm-gold);outline-offset:2px}
        @keyframes jm-brand-in{to{opacity:1;transform:translateY(0) scale(1)}}
        @keyframes jm-fade-in{to{opacity:1}}
        @keyframes jm-fade-up{to{opacity:1;transform:translateY(0)}}
        @keyframes jm-mascot-in{to{opacity:1;transform:translateY(0) scale(1) rotateX(0)}}
        @keyframes jm-scan{0%{transform:translateX(-130%)}100%{transform:translateX(390%)}}
        @media(max-width:620px){
          #jarvis-boot.jm-boot .jm-wrap{width:calc(100vw - 28px);padding:26px 6px 54px}
          #jarvis-boot.jm-boot .jm-mark{width:58px;height:58px;border-radius:19px}
          #jarvis-boot.jm-boot .jm-mark svg{width:35px;height:35px}
          #jarvis-boot.jm-boot .jm-family{gap:4px}
          #jarvis-boot.jm-boot .jm-mascot{border-radius:12px}
          #jarvis-boot.jm-boot .jm-mascot img{padding:2px}
          #jarvis-boot.jm-boot .jm-caption{font-size:12px;margin-top:14px}
          #jarvis-boot.jm-boot .jm-orbit{width:120vw;top:42%}
        }
        @media(max-width:360px){#jarvis-boot.jm-boot .jm-family{gap:4px}#jarvis-boot.jm-boot .jm-mascot{border-radius:9px}}
        #jarvis-boot.jm-boot.jm-simple *,#jarvis-boot.jm-boot.jm-simple *:before,#jarvis-boot.jm-boot.jm-simple *:after{animation:none;transition:none}
        @media(prefers-reduced-motion:reduce){#jarvis-boot.jm-boot *,#jarvis-boot.jm-boot *:before,#jarvis-boot.jm-boot *:after{animation:none;transition:none}}
      `, document.head.appendChild(s)), o.classList.add("jm-boot"), o.setAttribute("role", "status"), o.setAttribute("aria-label", "JARVIS 正在启动"), o.setAttribute("aria-live", "polite"), o.innerHTML = `
      <div class="jm-grain" aria-hidden="true"></div>
      <div class="jm-light" aria-hidden="true"></div>
      <div class="jm-orbit" aria-hidden="true"></div>
      <main class="jm-wrap">
        <header class="jm-brand">
          <div class="jm-mark" aria-hidden="true">
            <svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
              <defs><linearGradient id="jm-gold" x1="8" y1="4" x2="55" y2="60" gradientUnits="userSpaceOnUse"><stop stop-color="#fff0c8"/><stop offset=".48" stop-color="#e9c98a"/><stop offset="1" stop-color="#65c79a"/></linearGradient></defs>
              <path d="M43 9v30.5C43 49 36.7 55 27.4 55c-7.1 0-12.1-3.2-15.4-8.9l8.4-5.1c1.8 3.1 3.8 4.6 6.9 4.6 4.2 0 6.7-2.5 6.7-7.2V9h9Z" fill="url(#jm-gold)"/>
              <path d="M8 26.5c8.5-8.8 27.4-13.1 43.8-6.9" stroke="#e9c98a" stroke-width="2" stroke-linecap="round" opacity=".75"/>
            </svg>
          </div>
          <div class="jm-wordmark">JARVIS</div>
          <div class="jm-tagline">YOUR AI WORKSPACE</div>
        </header>
        <div class="jm-divider" aria-hidden="true"></div>
        <div class="jm-family-title">THE MASCOT FAMILY</div>
        <section class="jm-family" aria-label="JARVIS 吉祥物家族"></section>
        <div class="jm-caption">14 位伙伴 · 同一支 AI 团队</div>
        <div class="jm-status" data-state="checking"><span class="jm-status-dot"></span><span class="jm-status-text">正在唤醒 JARVIS 核心…</span></div>
        <div class="jm-progress" aria-hidden="true"></div>
      </main>
      <button class="jm-skip" type="button">跳过动画</button>
    `;
    var y = o.querySelector(".jm-family");
    b.slice(0, 14).forEach(function(t, r) {
      var j = document.createElement("div");
      j.className = "jm-mascot", j.style.setProperty("--jm-delay", 0.88 + r * 0.055 + "s");
      var e = document.createElement("img");
      e.addEventListener("error", function() {
        e.style.visibility = "hidden";
      }), e.src = t.src, e.alt = t.name, e.decoding = "async", e.loading = "eager", j.appendChild(e), y.appendChild(j);
    });
    var f = o.querySelector(".jm-status"), p = o.querySelector(".jm-status-text"), n = !1, m = null, d = null, c = null;
    function l() {
      if (!n) {
        if (n = !0, c && window.clearTimeout(c), d && window.clearTimeout(d), m)
          try {
            m.abort();
          } catch {
          }
        document.removeEventListener("keydown", x, !0), o.classList.add("jm-leaving"), window.setTimeout(function() {
          o && o.parentNode && o.parentNode.removeChild(o);
        }, 580);
      }
    }
    function x(t) {
      t.key === "Escape" && l();
    }
    var w = o.querySelector(".jm-skip");
    if (w.addEventListener("click", l, { once: !0 }), document.addEventListener("keydown", x, !0), typeof AbortController < "u") {
      m = new AbortController(), d = window.setTimeout(function() {
        try {
          m.abort();
        } catch {
        }
      }, 1250);
      try {
        fetch("/v1/health", {
          method: "GET",
          credentials: "same-origin",
          cache: "no-store",
          signal: m.signal
        }).then(function(t) {
          if (!t.ok) throw new Error("health endpoint returned " + t.status);
          n || (f.dataset.state = "ok", p.textContent = "服务接口已响应 · 正在进入工作台");
        }).catch(function() {
          n || (f.dataset.state = "offline", p.textContent = "后端暂不可达 · 仍将打开工作台");
        }).finally(function() {
          d && window.clearTimeout(d);
        });
      } catch {
        f.dataset.state = "offline", p.textContent = "后端暂不可达 · 仍将打开工作台";
      }
    }
    return g ? (o.classList.add("jm-simple", "jm-visible"), p.textContent = "JARVIS 正在打开工作台…", c = window.setTimeout(l, 1050)) : (window.requestAnimationFrame(function() {
      n || o.classList.add("jm-visible");
    }), c = window.setTimeout(l, 4200)), l;
  };
  try {
    Object.defineProperty(
      window.__JARVIS_BOOT_MOUNT__,
      "name",
      { value: "mountJarvisMascotFamilyBoot" }
    );
  } catch {
  }
})();
