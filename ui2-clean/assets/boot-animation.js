var Yp = Object.defineProperty;
var _u = (s) => {
  throw TypeError(s);
};
var Zp = (s, e, t) => e in s ? Yp(s, e, { enumerable: !0, configurable: !0, writable: !0, value: t }) : s[e] = t;
var d = (s, e, t) => Zp(s, typeof e != "symbol" ? e + "" : e, t), Lc = (s, e, t) => e.has(s) || _u("Cannot " + t);
var c = (s, e, t) => (Lc(s, e, "read from private field"), t ? t.call(s) : e.get(s)), y = (s, e, t) => e.has(s) ? _u("Cannot add the same private member more than once") : e instanceof WeakSet ? e.add(s) : e.set(s, t), m = (s, e, t, i) => (Lc(s, e, "write to private field"), i ? i.call(s, t) : e.set(s, t), t), b = (s, e, t) => (Lc(s, e, "access private method"), t);
var Nt = (s, e, t, i) => ({
  set _(n) {
    m(s, e, n, t);
  },
  get _() {
    return c(s, e, i);
  }
});
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Is = typeof window < "u", Fc = Is ? (
  /** @type {AnimeJSWindow} */
  /** @type {unknown} */
  window
) : null, _r = Is ? document : null, we = {
  OBJECT: 0,
  ATTRIBUTE: 1,
  CSS: 2,
  TRANSFORM: 3,
  CSS_VAR: 4
}, U = {
  NUMBER: 0,
  UNIT: 1,
  COLOR: 2,
  COMPLEX: 3
}, It = {
  NONE: 0,
  AUTO: 1,
  FORCE: 2
}, ot = {
  replace: 0,
  none: 1,
  blend: 2
}, Ou = Symbol(), or = Symbol(), ih = Symbol(), Pc = Symbol(), Kp = Symbol(), V = 1e-11, ml = 1e12, Et = 1e3, gl = 240, In = "", Jp = "var(", Oa = [], sh = /* @__PURE__ */ (() => {
  const s = /* @__PURE__ */ new Map();
  return s.set("x", "translateX"), s.set("y", "translateY"), s.set("z", "translateZ"), s;
})(), oc = [
  "perspective",
  "translateX",
  "translateY",
  "translateZ",
  "rotate",
  "rotateX",
  "rotateY",
  "rotateZ",
  "scale",
  "scaleX",
  "scaleY",
  "scaleZ",
  "skew",
  "skewX",
  "skewY"
], Qp = /* @__PURE__ */ oc.reduce((s, e) => ({ ...s, [e]: e + "(" }), {}), Rt = () => {
}, em = (s) => s, tm = /\)\s*[-.\d]/, im = /(^#([\da-f]{3}){1,2}$)|(^#([\da-f]{4}){1,2}$)/i, sm = /rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)/i, nm = /rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(-?\d+|-?\d*.\d+)\s*\)/i, om = /hsl\(\s*(-?\d+|-?\d*.\d+)\s*,\s*(-?\d+|-?\d*.\d+)%\s*,\s*(-?\d+|-?\d*.\d+)%\s*\)/i, rm = /hsla\(\s*(-?\d+|-?\d*.\d+)\s*,\s*(-?\d+|-?\d*.\d+)%\s*,\s*(-?\d+|-?\d*.\d+)%\s*,\s*(-?\d+|-?\d*.\d+)\s*\)/i, Du = /[-+]?\d*\.?\d+(?:e[-+]?\d)?/gi, nh = /^([-+]?\d*\.?\d+(?:e[-+]?\d+)?)([a-z]+|%)$/i, am = /([a-z])([A-Z])/g, cm = /(\*=|\+=|-=)/, lm = /var\(\s*(--[\w-]+)(?:\s*,\s*([^)]+))?\s*\)/;
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const rc = {
  id: null,
  keyframes: null,
  playbackEase: null,
  playbackRate: 1,
  frameRate: gl,
  loop: 0,
  reversed: !1,
  alternate: !1,
  autoplay: !0,
  persist: !1,
  duration: Et,
  delay: 0,
  loopDelay: 0,
  ease: "out(2)",
  composition: ot.replace,
  modifier: em,
  onBegin: Rt,
  onBeforeUpdate: Rt,
  onUpdate: Rt,
  onLoop: Rt,
  onPause: Rt,
  onComplete: Rt,
  onRender: Rt
}, um = {
  /** @type {Document|DOMTarget} */
  root: _r
}, le = {
  /** @type {DefaultsParams} */
  defaults: rc,
  /** @type {Number} */
  precision: 4,
  /** @type {Number} equals 1 in ms mode, 0.001 in s mode */
  timeScale: 1,
  /** @type {Number} */
  tickThreshold: 200,
  /** @type {EditorGlobals|null} */
  editor: null
}, oh = { version: "4.5.0", engine: null };
Is && (Fc.AnimeJS || (Fc.AnimeJS = []), Fc.AnimeJS.push(oh));
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const rh = (s) => s.replace(am, "$1-$2").toLowerCase(), Vi = (s, e) => s.indexOf(e) === 0, rr = Date.now, $i = Array.isArray, kr = (s) => s && s.constructor === Object, pi = (s) => typeof s == "number" && !isNaN(s), _s = (s) => typeof s == "string", Hi = (s) => typeof s == "function", L = (s) => typeof s > "u", co = (s) => L(s) || s === null, ah = (s) => Is && s instanceof SVGElement, ch = (s) => im.test(s), lh = (s) => Vi(s, "rgb"), uh = (s) => Vi(s, "hsl"), dm = (s) => ch(s) || (lh(s) || uh(s)) && (s[s.length - 1] === ")" || !tm.test(s)), Wa = (s) => !le.defaults.hasOwnProperty(s), hm = ["opacity", "rotate", "overflow", "color"], fm = (s, e) => {
  if (hm.includes(e)) return !1;
  if (s.getAttribute(e) || e in s) {
    if (e === "scale") {
      const t = (
        /** @type {SVGGeometryElement} */
        /** @type {DOMTarget} */
        s.parentNode
      );
      return t && t.tagName === "filter";
    }
    return !0;
  }
}, Ac = (s) => _s(s) ? parseFloat(
  /** @type {String} */
  s
) : (
  /** @type {Number} */
  s
), qs = Math.pow, Fi = Math.sqrt, dh = Math.sin, hh = Math.cos, br = Math.abs, Da = Math.exp, xr = Math.floor, pm = Math.asin, Ai = Math.PI, Ru = Math.round, he = (s, e, t) => s < e ? e : s > t ? t : s, ie = (s, e) => {
  if (e < 0) return s;
  if (!e) return Ru(s);
  const t = 10 ** e;
  return Ru(s * t) / t;
}, Xa = (s, e, t) => t === 1 ? e : t === 0 ? s : s + (e - s) * t, Cc = (s) => s === 1 / 0 ? ml : s === -1 / 0 ? -ml : s, lo = (s) => s <= V ? V : Cc(ie(s, 11)), st = (s) => $i(s) ? [...s] : s, fh = (s, e) => {
  const t = (
    /** @type {T & U} */
    { ...s }
  );
  for (let i in e) {
    const n = (
      /** @type {T & U} */
      s[i]
    );
    t[i] = L(n) ? (
      /** @type {T & U} */
      e[i]
    ) : n;
  }
  return t;
}, Me = (s, e, t, i = "_prev", n = "_next") => {
  let o = s._head, r = n;
  for (t && (o = s._tail, r = i); o; ) {
    const a = o[r];
    e(o), o = a;
  }
}, Us = (s, e, t = "_prev", i = "_next") => {
  const n = e[t], o = e[i];
  n ? n[i] = o : s._head = o, o ? o[t] = n : s._tail = n, e[t] = null, e[i] = null;
}, Hs = (s, e, t, i = "_prev", n = "_next") => {
  let o = s._tail;
  for (; o && t && t(o, e); ) o = o[i];
  const r = o ? o[n] : s._head;
  o ? o[n] = e : s._head = e, r ? r[i] = e : s._tail = e, e[i] = o, e[n] = r;
};
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const mm = (s, e, t) => {
  const i = s.style.transform;
  if (i) {
    const n = s[Pc];
    let o = 0;
    const r = i.length;
    let a;
    for (; o < r; ) {
      for (; o < r && i.charCodeAt(o) === 32; ) o++;
      if (o >= r) break;
      const u = o;
      for (; o < r && i.charCodeAt(o) !== 40; ) o++;
      if (o >= r) break;
      const h = i.substring(u, o);
      let f = 1;
      const p = o + 1;
      let g = -1, v = -1;
      for (o++; o < r && f > 0; ) {
        const M = i.charCodeAt(o);
        M === 40 ? f++ : M === 41 ? f-- : M === 44 && f === 1 && (g === -1 ? g = o : v === -1 && (v = o)), o++;
      }
      const x = o - 1;
      h === "translate" || h === "translate3d" ? (g === -1 ? n.translateX = i.substring(p, x).trim() : (n.translateX = i.substring(p, g).trim(), v === -1 ? n.translateY = i.substring(g + 1, x).trim() : (n.translateY = i.substring(g + 1, v).trim(), n.translateZ = i.substring(v + 1, x).trim())), a = i.substring(p, x)) : h === "scale" || h === "scale3d" ? g === -1 ? n.scale = i.substring(p, x).trim() : (n.scaleX = i.substring(p, g).trim(), v === -1 ? n.scaleY = i.substring(g + 1, x).trim() : (n.scaleY = i.substring(g + 1, v).trim(), n.scaleZ = i.substring(v + 1, x).trim())) : n[h] = i.substring(p, x);
    }
    if (e === "translate3d" && a)
      return t && (t[e] = a), a;
    const l = n[e];
    if (!L(l))
      return t && (t[e] = l), l;
  }
  return e === "translate3d" ? "0px, 0px, 0px" : e === "rotate3d" ? "0, 0, 0, 0deg" : Vi(e, "scale") ? "1" : Vi(e, "rotate") || Vi(e, "skew") ? "0deg" : "0px";
}, ph = (s) => {
  let e = In;
  for (let t = 0, i = oc.length; t < i; t++) {
    const n = oc[t], o = s[n];
    if (o !== void 0) {
      if (n === "translateX") {
        const r = s.translateY;
        if (r !== void 0) {
          const a = s.translateZ;
          a !== void 0 ? (e += `translate3d(${o},${r},${a}) `, t += 2) : (e += `translate(${o},${r}) `, t += 1);
          continue;
        }
      }
      if (n === "scaleX" && s.scale === void 0) {
        const r = s.scaleY;
        if (r !== void 0) {
          const a = s.scaleZ;
          a !== void 0 ? (e += `scale3d(${o},${r},${a}) `, t += 2) : (e += `scale(${o},${r}) `, t += 1);
          continue;
        }
      }
      e += `${Qp[n]}${o}) `;
    }
    n === "rotateZ" && s.rotate3d !== void 0 && (e += `rotate3d(${s.rotate3d}) `);
  }
  return s.matrix !== void 0 && (e += `matrix(${s.matrix}) `), s.matrix3d !== void 0 && (e += `matrix3d(${s.matrix3d}) `), e;
};
/**
 * Anime.js - adapters - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Nc = (
  /** @type {Adapter[]} */
  []
);
function mh(s, e) {
  if (!s) return null;
  const t = Nc.length;
  e: for (let i = 0; i < t; i++) {
    const n = Nc[i];
    if (n.detect && !n.detect(s)) continue;
    const o = n.targetAdapters;
    for (let r = 0, a = o.length; r < a; r++) {
      const l = o[r];
      if (l.detect(s)) {
        const u = l.props[e];
        if (u && (!u.gate || u.gate(s))) return u;
        break e;
      }
    }
  }
  for (let i = 0; i < t; i++) {
    const n = Nc[i];
    if (n.detect && !n.detect(s)) continue;
    const o = n.propertyResolvers;
    for (let r = 0, a = o.length; r < a; r++) {
      const l = o[r](s, e);
      if (l) return l;
    }
  }
  return null;
}
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const gm = (s) => {
  const e = sm.exec(s) || nm.exec(s), t = L(e[4]) ? 1 : +e[4];
  return [
    +e[1],
    +e[2],
    +e[3],
    t
  ];
}, ym = (s) => {
  const e = s.length, t = e === 4 || e === 5;
  return [
    +("0x" + s[1] + s[t ? 1 : 2]),
    +("0x" + s[t ? 2 : 3] + s[t ? 2 : 4]),
    +("0x" + s[t ? 3 : 5] + s[t ? 3 : 6]),
    e === 5 || e === 9 ? +(+("0x" + s[t ? 4 : 7] + s[t ? 4 : 8]) / 255).toFixed(3) : 1
  ];
}, qc = (s, e, t) => (t < 0 && (t += 1), t > 1 && (t -= 1), t < 1 / 6 ? s + (e - s) * 6 * t : t < 1 / 2 ? e : t < 2 / 3 ? s + (e - s) * (2 / 3 - t) * 6 : s), vm = (s) => {
  const e = om.exec(s) || rm.exec(s), t = +e[1] / 360, i = +e[2] / 100, n = +e[3] / 100, o = L(e[4]) ? 1 : +e[4];
  let r, a, l;
  if (i === 0)
    r = a = l = n;
  else {
    const u = n < 0.5 ? n * (1 + i) : n + i - n * i, h = 2 * n - u;
    r = ie(qc(h, u, t + 1 / 3) * 255, 0), a = ie(qc(h, u, t) * 255, 0), l = ie(qc(h, u, t - 1 / 3) * 255, 0);
  }
  return [r, a, l, o];
}, bm = (s) => lh(s) ? gm(s) : ch(s) ? ym(s) : uh(s) ? vm(s) : [0, 0, 0, 1];
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const te = (s, e) => L(s) ? e : s, Eu = (s, e) => {
  var o;
  const t = s.match(lm), i = e[or] ? e : document.documentElement;
  let n = (o = getComputedStyle(
    /** @type {HTMLElement} */
    i
  )) == null ? void 0 : o.getPropertyValue(t[1]);
  return (!n || n.trim() === In) && t[2] && (n = t[2].trim()), n || 0;
}, Li = (s, e, t, i, n, o) => {
  if (Hi(s)) {
    if (!n) {
      const a = (
        /** @type {Function} */
        s(e, t, i, o)
      );
      return isNaN(+a) ? a || 0 : +a;
    }
    const r = () => {
      const a = (
        /** @type {Function} */
        s(e, t, i, o)
      );
      return isNaN(+a) ? a || 0 : +a;
    };
    return n.func = r, r();
  }
  if (_s(s) && Vi(s, Jp)) {
    if (!n) return Eu(
      /** @type {String} */
      s,
      e
    );
    const r = () => Eu(
      /** @type {String} */
      s,
      e
    );
    return n.func = r, r();
  }
  return s;
}, gh = (s, e) => s[or] ? (
  // Handle SVG attributes
  s[ih] && fm(s, e) ? we.ATTRIBUTE : (
    // Handle CSS Transform properties differently than CSS to allow individual animations
    oc.includes(e) || sh.get(e) ? we.TRANSFORM : (
      // CSS variables
      Vi(e, "--") ? we.CSS_VAR : (
        // All other CSS properties
        e in /** @type {DOMTarget} */
        s.style ? we.CSS : (
          // Handle other DOM Attributes
          e in s ? we.OBJECT : we.ATTRIBUTE
        )
      )
    )
  )
) : we.OBJECT, Iu = (s, e, t) => {
  const i = s.style[e];
  i && t && (t[e] = i);
  const n = i || getComputedStyle(s[Kp] || s).getPropertyValue(e);
  return n === "auto" ? "0" : n;
}, so = (s, e, t, i) => {
  const n = L(t) ? gh(s, e) : t, o = mh(s, e);
  if (o) {
    const r = o.get(s);
    return r && i && (i[e] = r), r ?? 0;
  }
  if (n === we.OBJECT) {
    const r = s[e];
    return r && i && (i[e] = r), r || 0;
  }
  if (n === we.ATTRIBUTE) {
    const r = (
      /** @type {DOMTarget} */
      s.getAttribute(e)
    );
    return r && i && (i[e] = r), r;
  }
  return n === we.TRANSFORM ? mm(
    /** @type {DOMTarget} */
    s,
    e,
    i
  ) : n === we.CSS_VAR ? Iu(
    /** @type {DOMTarget} */
    s,
    e,
    i
  ).trimStart() : Iu(
    /** @type {DOMTarget} */
    s,
    e,
    i
  );
}, Ga = (s, e, t) => t === "-" ? s - e : t === "+" ? s + e : s * e, uu = () => ({
  /** @type {valueTypes} */
  t: U.NUMBER,
  n: 0,
  u: null,
  o: null,
  d: null,
  s: null
}), qt = (s, e) => {
  if (e.t = U.NUMBER, e.n = 0, e.u = null, e.o = null, e.d = null, e.s = null, !s) return e;
  const t = +s;
  if (!isNaN(t))
    return e.n = t, e;
  let i = (
    /** @type {String} */
    s
  );
  i[1] === "=" && (e.o = i[0], i = i.slice(2));
  const n = i.includes(" ") ? !1 : nh.exec(i);
  if (n)
    return e.t = U.UNIT, e.n = +n[1], e.u = n[2], e;
  if (e.o)
    return e.n = +i, e;
  if (dm(i))
    return e.t = U.COLOR, e.d = bm(i), e;
  {
    const o = i.match(Du);
    return e.t = U.COMPLEX, e.d = o ? o.map(Number) : [], e.s = i.split(Du) || [], e;
  }
}, zu = (s, e) => (e.t = s._valueType, e.n = s._toNumber, e.u = s._unit, e.o = null, e.d = st(s._toNumbers), e.s = st(s._strings), e), ni = uu(), yh = (s, e, t) => {
  const i = s._modifier, n = s._fromNumbers, o = s._toNumbers, r = s._strings;
  let a = r[0];
  for (let l = 0, u = o.length; l < u; l++) {
    const h = (
      /** @type {Number} */
      i(ie(Xa(n[l], o[l], e), t))
    ), f = r[l + 1];
    a += `${f ? h + f : h}`, s._numbers[l] = h;
  }
  return a;
};
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Ya = (s, e, t, i, n) => {
  const o = s.parent, r = s.duration, a = s.completed, l = s.iterationDuration, u = s.iterationCount, h = s._currentIteration, f = s._loopDelay, p = s._reversed, g = s._alternate, v = s._hasChildren, x = s._delay, M = s._currentTime, P = x + l, C = e - x, k = he(M, -x, r), O = he(C, -x, r), E = C - M, _ = O > 0, ne = O >= r, A = r <= V, oe = n === It.FORCE;
  let re = 0, ge = C, ke = 0;
  if (u > 1) {
    const bt = l + (ne ? 0 : f), Ne = ~~(O / bt);
    s._currentIteration = he(Ne, 0, u), ne && s._currentIteration--, re = s._currentIteration % 2, ge = O - Ne * bt || 0;
  }
  const Xe = p ^ (g && re), Fe = (
    /** @type {Renderable} */
    s._ease
  );
  let ye = ne ? Xe ? 0 : r : Xe ? l - ge : ge;
  Fe && (ye = l * Fe(ye / l) || 0);
  const be = (o ? o.backwards : C < M) ? !Xe : !!Xe;
  if (s._currentTime = C, s._iterationTime = ye, s.backwards = be, _ && !s.began ? (s.began = !0, !t && !(o && (be || !o.began)) && s.onBegin(
    /** @type {CallbackArgument} */
    s
  )) : C <= 0 && (s.began = !1), !t && !v && _ && s._currentIteration !== h && s.onLoop(
    /** @type {CallbackArgument} */
    s
  ), oe || n === It.AUTO && // Timeline children render from their offset instead of their delay so the gap left by a truncated sibling is covered on seek.
  (e >= (o && x > 0 ? 0 : x) && e <= P || // Normal render
  e <= x && k > x || // Playhead is before the animation start time so make sure the animation is at its initial state
  e >= P && k !== r) || ye >= P && k !== r || // iterationTime is per-iteration, compared to the delay to catch a backward seek into a looped iteration's delay region. Exclude the final settled end, where iterationTime clamps to duration and would falsely match the delay region when the delay exceeds the duration.
  ye <= x && k > 0 && !ne || e <= k && k === r && a || // Force a render if a seek occurs on an completed animation
  ne && !a && A) {
    if (_ && (s.computeDeltaTime(k), t || s.onBeforeUpdate(
      /** @type {CallbackArgument} */
      s
    )), !v) {
      const bt = oe || (be ? E * -1 : E) >= le.tickThreshold, Ne = ie(s._offset + (o ? o._offset : 0) + x + ye, 12);
      let S = (
        /** @type {Tween} */
        /** @type {JSAnimation} */
        s._head
      ), H, Re, ut, ji, li = 0;
      for (; S; ) {
        const dt = S._composition, j = S._currentTime, Tt = S._changeDuration, et = S._absoluteStartTime + S._changeDuration, G = S._nextRep, tt = S._prevRep, Ge = dt !== ot.none, B = tt ? tt._absoluteStartTime + tt._changeDuration : 0, ce = tt && tt.parent !== S.parent, Ve = !G || G._isOverridden ? et : G.parent === S.parent ? et + G._delay : G._absoluteStartTime < G._absoluteUpdateStartTime ? G._absoluteStartTime : G._absoluteUpdateStartTime;
        if ((bt || // Tail keyframes always re-evaluate the gate so an earlier keyframe cannot leave the target stale by writing past its own range after a backward seek.
        (j !== Tt || Ne <= Ve || tt && !ce && (!G || G.parent !== S.parent)) && // A cross parent tween re-renders its from value from the previous sibling truncated end so the handoff gap holds.
        // A keyframe re-renders its from revert while the next keyframe time is stale so a backward jump over its range cannot leave the next value in place.
        (j !== 0 || Ne >= S._absoluteStartTime || ce && !S._hasFromValue && !tt._isOverridden && Ne >= B || G && !G._isOverridden && G.parent === S.parent && G._currentTime !== 0 && ye < G._startTime)) && // Non-first keyframes wait until the iteration reaches their own start before rendering, so the previous keyframe can handle the from-revert when scrubbed backward past this tween's range.
        (!tt || ce || ye >= S._startTime) && (!Ge || !S._isOverridden && (!S._isOverlapped || Ne <= et) && // The next sibling owns the value past its takeover point, so yielding there keeps writes single owner in both directions.
        (!G || G._isOverridden || Ne <= Ve) && // The previous sibling owns the value up to its truncated end.
        // Cross parent tweens take over the hold from that point, explicit from values wait for their own start.
        (!tt || tt._isOverridden || (ce ? Ne >= S._absoluteStartTime || !S._hasFromValue && Ne >= B : Ne >= B + S._delay)))) {
          const $e = S._currentTime = he(ye - S._startTime, 0, Tt), de = S._ease($e / S._updateDuration), Se = S._modifier, qe = S._valueType, Ae = S._tweenType, xt = Ae === we.OBJECT, Ee = qe === U.NUMBER, Be = Ee && xt || de === 0 || de === 1 ? -1 : le.precision;
          let $, xe;
          if (Ee)
            $ = xe = /** @type {Number} */
            Se(ie(Xa(S._fromNumber, S._toNumber, de), Be));
          else if (qe === U.UNIT)
            xe = /** @type {Number} */
            Se(ie(Xa(S._fromNumber, S._toNumber, de), Be)), $ = `${xe}${S._unit}`;
          else if (qe === U.COLOR) {
            const ee = S._numbers, Te = S._fromNumbers, Y = S._toNumbers, Ue = 1 - de, Ie = Te[0], Wi = Te[1], ei = Te[2], Hn = Y[0], zs = Y[1], mr = Y[2];
            ee[0] = /** @type {Number} */
            Se(Math.sqrt(Ie * Ie * Ue + Hn * Hn * de)), ee[1] = /** @type {Number} */
            Se(Math.sqrt(Wi * Wi * Ue + zs * zs * de)), ee[2] = /** @type {Number} */
            Se(Math.sqrt(ei * ei * Ue + mr * mr * de)), ee[3] = /** @type {Number} */
            Se(Xa(Te[3], Y[3], de)), (!S._setter || i) && ($ = `rgba(${ie(ee[0], 0)},${ie(ee[1], 0)},${ie(ee[2], 0)},${ee[3]})`);
          } else qe === U.COMPLEX && ($ = yh(S, de, Be));
          if (Ge && (S._number = xe), !i && dt !== ot.blend) {
            const ee = S.property;
            H = S.target, S._setter ? S._setter(H, xe, S) : xt ? H[ee] = $ : Ae === we.ATTRIBUTE ? H.setAttribute(
              ee,
              /** @type {String} */
              $
            ) : (Re = /** @type {DOMTarget} */
            H.style, Ae === we.TRANSFORM ? (H !== ut && (ut = H, ji = H[Pc]), ji[ee] = $, li = 1) : Ae === we.CSS ? Re[ee] = $ : Ae === we.CSS_VAR && Re.setProperty(
              ee,
              /** @type {String} */
              $
            )), _ && (ke = 1);
          } else
            S._value = $;
        } else j && tt && !ce && ye < S._startTime && (S._currentTime = 0);
        li && S._renderTransforms && (Re.transform = ph(ji), li = 0), S = S._next;
      }
      !t && ke && s.onRender(
        /** @type {JSAnimation} */
        s
      );
    }
    !t && _ && s.onUpdate(
      /** @type {CallbackArgument} */
      s
    );
  }
  return o && A ? !t && // (tickableAbsoluteTime > 0 instead) of (tickableAbsoluteTime >= duration) to prevent floating point precision issues
  // see: https://github.com/juliangarnier/anime/issues/1088
  (o.began && !be && C > 0 && !a || be && C <= V && a) && (s.onComplete(
    /** @type {CallbackArgument} */
    s
  ), s.completed = !be) : _ && ne ? u === 1 / 0 ? s._startTime += s.duration : s._currentIteration >= u - 1 && (s.paused = !0, !a && !v && (s.completed = !0, !t && !(o && (be || !o.began)) && (s.onComplete(
    /** @type {CallbackArgument} */
    s
  ), s._resolve(
    /** @type {CallbackArgument} */
    s
  )))) : s.completed = !1, ke;
}, Bs = (s, e, t, i, n) => {
  const o = s._currentIteration;
  if (Ya(s, e, t, i, n), s._hasChildren) {
    const r = (
      /** @type {Timeline} */
      s
    ), a = r.backwards, l = i ? e : r._iterationTime, u = rr();
    let h = 0, f = !0;
    if (!i && r._currentIteration !== o) {
      const p = r.iterationDuration;
      Me(r, (g) => {
        if (!a)
          !g.completed && !g.backwards && g._currentTime < g.iterationDuration && Ya(g, p, t, 1, It.FORCE), g.began = !1, g.completed = !1;
        else {
          const v = g.duration, x = g._offset + g._delay, M = x + v;
          !t && v <= V && (!x || M === p) && g.onComplete(g);
        }
      }), t || r.onLoop(
        /** @type {CallbackArgument} */
        r
      );
    }
    Me(r, (p) => {
      const g = ie((l - p._offset) * p._speed, 12);
      if (a && g > p._delay + p.duration) return;
      const v = p._fps < r._fps ? p.requestTick(u) : n;
      h += Ya(p, g, t, i, v), !p.completed && f && (f = !1);
    }, a), !t && h && r.onRender(
      /** @type {CallbackArgument} */
      r
    ), (f || a) && r._currentTime >= r.duration && (r.paused = !0, r.completed || (r.completed = !0, t || (r.onComplete(
      /** @type {CallbackArgument} */
      r
    ), r._resolve(
      /** @type {CallbackArgument} */
      r
    ))));
  }
};
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Lu = {}, vh = (s, e, t) => {
  if (t === we.TRANSFORM) {
    const i = sh.get(s);
    return i || s;
  } else if (t === we.CSS || // Handle special cases where properties like "strokeDashoffset" needs to be set as "stroke-dashoffset"
  // but properties like "baseFrequency" should stay in lowerCamelCase
  t === we.ATTRIBUTE && ah(e) && s in /** @type {DOMTarget} */
  e.style) {
    const i = Lu[s];
    if (i)
      return i;
    {
      const n = s && rh(s);
      return Lu[s] = n, n;
    }
  } else
    return s;
}, du = (s, e = !1) => {
  if (s._hasChildren)
    Me(s, (t) => du(t, e), !0);
  else {
    const t = (
      /** @type {JSAnimation} */
      s
    );
    t.pause(), Me(t, (i) => {
      const n = i.property, o = i.target, r = i._tweenType, a = i._inlineValue, l = co(a) || a === In;
      if (i._setter) {
        if (!e && !l) {
          if (qt(a, ni), ni.d) {
            const u = ni.d, h = i._numbers;
            for (let f = 0, p = u.length; f < p; f++) h[f] = u[f];
          } else
            i._number = ni.n;
          i._setter(i.target, i._number, i);
        }
      } else if (r === we.OBJECT)
        !e && !l && (o[n] = a);
      else if (o[or])
        if (r === we.ATTRIBUTE)
          e || (l ? o.removeAttribute(n) : o.setAttribute(
            n,
            /** @type {String} */
            a
          ));
        else {
          const u = (
            /** @type {DOMTarget} */
            o.style
          );
          if (r === we.TRANSFORM) {
            const h = o[Pc];
            l ? delete h[n] : h[n] = a, i._renderTransforms && (Object.keys(h).length ? u.transform = ph(h) : u.removeProperty("transform"));
          } else
            l ? u.removeProperty(rh(n)) : u[n] = a;
        }
      o[or] && t._tail === i && t.targets.forEach((u) => {
        u.getAttribute && u.getAttribute("style") === In && u.removeAttribute("style");
      });
    });
  }
  return s;
};
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
class bh {
  /** @param {Number} [initTime] */
  constructor(e = 0) {
    this.deltaTime = 0, this._currentTime = e, this._lastTickTime = e, this._startTime = e, this._lastTime = e, this._frameDuration = Et / gl, this._fps = gl, this._speed = 1, this._hasChildren = !1, this._head = null, this._tail = null;
  }
  get fps() {
    return this._fps;
  }
  set fps(e) {
    const t = +e, i = t < V ? V : t, n = Et / i;
    i > rc.frameRate && (rc.frameRate = i), this._fps = i, this._frameDuration = n;
  }
  get speed() {
    return this._speed;
  }
  set speed(e) {
    const t = +e;
    this._speed = t < V ? V : t;
  }
  /**
   * @param  {Number} time
   * @return {tickModes}
   */
  requestTick(e) {
    const t = this._frameDuration, i = e - this._lastTickTime, n = t * 0.25, o = n < 4 ? n : 4;
    return i + o < t ? It.NONE : (this._lastTickTime = i >= t ? e - i % t : e, It.AUTO);
  }
  /**
   * @param  {Number} time
   * @return {Number}
   */
  computeDeltaTime(e) {
    const t = e - this._lastTime;
    return this.deltaTime = t, this._lastTime = e, t;
  }
}
/**
 * Anime.js - animation - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const uo = {
  animation: null,
  update: Rt
}, xm = (s) => {
  let e = uo.animation;
  return e || (e = {
    duration: V,
    computeDeltaTime: Rt,
    _offset: 0,
    _delay: 0,
    _head: null,
    _tail: null
  }, uo.animation = e, uo.update = () => {
    s.forEach((t) => {
      for (let i in t) {
        const n = t[i], o = n._head;
        if (o) {
          const r = o._valueType, a = r === U.COMPLEX || r === U.COLOR ? st(o._fromNumbers) : null;
          let l = o._fromNumber, u = n._tail;
          for (; u && u !== o; ) {
            if (a)
              for (let h = 0, f = u._numbers.length; h < f; h++) a[h] += u._numbers[h];
            else
              l += u._number;
            u = u._prevAdd;
          }
          o._toNumber = l, o._toNumbers = a;
        }
      }
    }), Ya(e, 1, 1, 0, It.FORCE);
  }), e;
};
/**
 * Anime.js - engine - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const xh = Is ? requestAnimationFrame : setImmediate, wm = Is ? cancelAnimationFrame : clearImmediate;
let Mm = class extends bh {
  /** @param {Number} [initTime] */
  constructor(e) {
    super(e), this.useDefaultMainLoop = !0, this.pauseOnDocumentHidden = !0, this.defaults = rc, this.paused = !0, this.reqId = 0;
  }
  update() {
    const e = this._currentTime = rr();
    if (this.requestTick(e)) {
      this.computeDeltaTime(e);
      const t = this._speed, i = this._fps;
      let n = (
        /** @type {Tickable} */
        this._head
      );
      for (; n; ) {
        const o = n._next;
        n.paused ? (Us(this, n), this._hasChildren = !!this._tail, n._running = !1, n.completed && !n._cancelled && n.cancel()) : Bs(
          n,
          (e - n._startTime) * n._speed * t,
          0,
          // !muteCallbacks
          0,
          // !internalRender
          n._fps < i ? n.requestTick(e) : It.AUTO
        ), n = o;
      }
      uo.update();
    }
  }
  wake() {
    return this.useDefaultMainLoop && !this.reqId && (this.requestTick(rr()), this.reqId = xh(wh)), this;
  }
  pause() {
    if (this.reqId)
      return this.paused = !0, Pm();
  }
  resume() {
    if (this.paused)
      return this.paused = !1, Me(this, (e) => e.resetTime()), this.wake();
  }
  // Getter and setter for speed
  get speed() {
    return this._speed * (le.timeScale === 1 ? 1 : Et);
  }
  set speed(e) {
    const t = e * le.timeScale;
    this._speed !== t && (this._speed = t, Me(this, (i) => i.speed = i._speed));
  }
  // Getter and setter for timeUnit
  get timeUnit() {
    return le.timeScale === 1 ? "ms" : "s";
  }
  set timeUnit(e) {
    const i = e === "s", n = i ? 1e-3 : 1;
    if (le.timeScale !== n) {
      le.timeScale = n, le.tickThreshold = 200 * n;
      const o = i ? 1e-3 : Et;
      this.defaults.duration *= o, this._speed *= o;
    }
  }
  // Getter and setter for precision
  get precision() {
    return le.precision;
  }
  set precision(e) {
    le.precision = e;
  }
};
const Je = /* @__PURE__ */ (() => {
  const s = new Mm(rr());
  return Is && (oh.engine = s, _r.addEventListener("visibilitychange", () => {
    s.pauseOnDocumentHidden && (_r.hidden ? s.pause() : s.resume());
  })), s;
})(), wh = () => {
  Je._head ? (Je.reqId = xh(wh), Je.update()) : Je.reqId = 0;
}, Pm = () => (wm(
  /** @type {NodeJS.Immediate & Number} */
  Je.reqId
), Je.reqId = 0, Je);
/**
 * Anime.js - animation - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const ac = {
  /** @type {TweenReplaceLookups} */
  _rep: /* @__PURE__ */ new WeakMap(),
  /** @type {TweenAdditiveLookups} */
  _add: /* @__PURE__ */ new Map()
}, hu = (s, e, t = "_rep") => {
  const i = ac[t];
  let n = i.get(s);
  return n || (n = {}, i.set(s, n)), n[e] ? n[e] : n[e] = {
    _head: null,
    _tail: null
  };
}, Cm = (s, e) => s._isOverridden || s._absoluteStartTime > e._absoluteStartTime, Za = (s) => {
  s._isOverlapped = 1, s._isOverridden = 1, s._changeDuration = V, s._currentTime = V;
}, Mh = (s, e) => {
  const t = s._composition;
  if (t === ot.replace) {
    const i = s._absoluteStartTime;
    Hs(e, s, Cm, "_prevRep", "_nextRep");
    const n = s._prevRep;
    if (n) {
      const o = n.parent, r = n._absoluteEndTime;
      if (
        // Check if the previous tween is from a different animation
        s.parent.id !== o.id && // Check if the animation has loops
        o.iterationCount > 1 && // Check if _absoluteChangeEndTime of last loop overlaps the current tween
        r + (o.duration - o.iterationDuration) > i
      ) {
        Za(n);
        let u = n._prevRep;
        for (; u && u.parent.id === o.id; )
          Za(u), u = u._prevRep;
      }
      const a = s._absoluteUpdateStartTime;
      if (r > a) {
        const u = n._startTime, h = r - (u + n._updateDuration), f = ie(a - h - u, 12);
        n._changeDuration = f, n._currentTime = f, n._isOverlapped = 1, f < V && Za(n);
      }
      const l = s.parent.parent;
      if (!l || l !== o.parent) {
        let u = !0;
        if (Me(o, (h) => {
          h._isOverlapped || (u = !1);
        }), u) {
          const h = o.parent;
          if (h) {
            let f = !0;
            Me(h, (p) => {
              p !== o && Me(p, (g) => {
                g._isOverlapped || (f = !1);
              });
            }), f && h.cancel();
          } else
            o.cancel();
        }
      }
    }
  } else if (t === ot.blend) {
    const i = hu(s.target, s.property, "_add"), n = xm(ac._add);
    let o = i._head;
    o || (o = { ...s }, o._composition = ot.replace, o._updateDuration = V, o._startTime = 0, o._numbers = st(s._fromNumbers), o._number = 0, o._next = null, o._prev = null, Hs(i, o), Hs(n, o));
    const r = s._toNumber;
    if (s._fromNumber = o._fromNumber - r, s._toNumber = 0, s._numbers = st(s._fromNumbers), s._number = 0, o._fromNumber = r, s._toNumbers.length) {
      const a = st(s._toNumbers);
      a.forEach((l, u) => {
        s._fromNumbers[u] = o._fromNumbers[u] - l, s._toNumbers[u] = 0;
      }), o._fromNumbers = a;
    }
    Hs(i, s, null, "_prevAdd", "_nextAdd");
  }
  return s;
}, Ph = (s) => {
  const e = s._composition;
  if (e !== ot.none) {
    const t = s.target, i = s.property, r = ac._rep.get(t)[i];
    if (Us(r, s, "_prevRep", "_nextRep"), e === ot.blend) {
      const a = ac._add, l = a.get(t);
      if (!l) return;
      const u = l[i], h = uo.animation;
      Us(u, s, "_prevAdd", "_nextAdd");
      const f = u._head;
      if (f && f === u._tail) {
        Us(u, f, "_prevAdd", "_nextAdd"), Us(h, f);
        let p = !0;
        for (let g in l)
          if (l[g]._head) {
            p = !1;
            break;
          }
        p && a.delete(t);
      }
    }
  }
  return s;
}, Fu = (s, e, t) => {
  let i = !1;
  return Me(e, (n) => {
    const o = n.target;
    if (s.includes(o)) {
      const r = n.property, a = n._tweenType, l = vh(t, o, a);
      (!l || l && l === r) && (n.parent._tail === n && n._tweenType === we.TRANSFORM && n._prev && n._prev._tweenType === we.TRANSFORM && (n._prev._renderTransforms = 1), Us(e, n), Ph(n), i = !0);
    }
  }, !0), i;
}, Ch = (s, e, t) => {
  const i = (
    /** @type {Renderable|typeof engine} **/
    e || Je
  );
  let n;
  if (i._hasChildren) {
    let o = 0;
    Me(i, (r) => {
      if (!r._hasChildren)
        if (n = Fu(
          s,
          /** @type {JSAnimation} */
          r,
          t
        ), n && !r._head)
          r.cancel(), Us(i, r);
        else {
          const l = r._offset + r._delay + r.duration;
          l > o && (o = l);
        }
      r._head ? Ch(s, r, t) : r._hasChildren = !1;
    }, !0), L(
      /** @type {Renderable} */
      i.iterationDuration
    ) || (i.iterationDuration = o);
  } else
    n = Fu(
      s,
      /** @type {JSAnimation} */
      i,
      t
    );
  n && !i._head && (i._hasChildren = !1, /** @type {Renderable} */
  i.cancel && i.cancel());
};
/**
 * Anime.js - timer - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Au = (s) => (s.paused = !0, s.began = !1, s.completed = !1, s), yl = (s) => (s._cancelled && (s._hasChildren ? Me(s, yl) : Me(s, (e) => {
  e._composition !== ot.none && Mh(e, hu(e.target, e.property));
}), s._cancelled = 0), s);
let Nu = 0;
const Sm = (s, e) => s._priority > e._priority;
class fu extends bh {
  /**
   * @param {TimerParams} [parameters]
   * @param {Timeline} [parent]
   * @param {Number} [parentPosition]
   */
  constructor(e = {}, t = null, i = 0) {
    super(0), ++Nu;
    const {
      id: n,
      delay: o,
      duration: r,
      reversed: a,
      alternate: l,
      loop: u,
      loopDelay: h,
      autoplay: f,
      frameRate: p,
      playbackRate: g,
      priority: v,
      onComplete: x,
      onLoop: M,
      onPause: P,
      onBegin: C,
      onBeforeUpdate: k,
      onUpdate: O
    } = e, E = t ? 0 : Je._lastTickTime, _ = t ? t.defaults : le.defaults, ne = (
      /** @type {Number} */
      Hi(o) || L(o) ? _.delay : +o
    ), A = Hi(r) || L(r) ? 1 / 0 : +r, oe = te(u, _.loop), re = te(h, _.loopDelay);
    let ge = oe === !0 || oe === 1 / 0 || /** @type {Number} */
    oe < 0 ? 1 / 0 : (
      /** @type {Number} */
      oe + 1
    ), ke = 0;
    t ? ke = i : (Je.reqId || Je.requestTick(rr()), ke = (Je._lastTickTime - Je._startTime) * le.timeScale), this.id = L(n) ? Nu : n, this.parent = t, this.duration = Cc((A + re) * ge - re) || V, this.backwards = !1, this.paused = !0, this.began = !1, this.completed = !1, this.onBegin = C || _.onBegin, this.onBeforeUpdate = k || _.onBeforeUpdate, this.onUpdate = O || _.onUpdate, this.onLoop = M || _.onLoop, this.onPause = P || _.onPause, this.onComplete = x || _.onComplete, this.iterationDuration = A, this.iterationCount = ge, this._autoplay = t ? !1 : te(f, _.autoplay), this._offset = ke, this._delay = ne, this._loopDelay = re, this._iterationTime = 0, this._currentIteration = 0, this._resolve = Rt, this._running = !1, this._reversed = +te(a, _.reversed), this._reverse = this._reversed, this._cancelled = 0, this._alternate = te(l, _.alternate), this._prev = null, this._next = null, this._lastTickTime = E, this._startTime = E, this._lastTime = E, this._fps = te(p, _.frameRate), this._speed = te(g, _.playbackRate), this._priority = +te(v, 1);
  }
  get cancelled() {
    return !!this._cancelled;
  }
  set cancelled(e) {
    e ? this.cancel() : this.reset(!0).play();
  }
  get currentTime() {
    return he(ie(this._currentTime, le.precision), -this._delay, this.duration);
  }
  set currentTime(e) {
    const t = this.paused;
    this.pause().seek(+e), t || this.resume();
  }
  get iterationCurrentTime() {
    return he(ie(this._iterationTime, le.precision), 0, this.iterationDuration);
  }
  set iterationCurrentTime(e) {
    this.currentTime = this.iterationDuration * this._currentIteration + e;
  }
  get progress() {
    return he(ie(this._currentTime / this.duration, 10), 0, 1);
  }
  set progress(e) {
    this.currentTime = this.duration * e;
  }
  get iterationProgress() {
    return he(ie(this._iterationTime / this.iterationDuration, 10), 0, 1);
  }
  set iterationProgress(e) {
    const t = this.iterationDuration;
    this.currentTime = t * this._currentIteration + t * e;
  }
  get currentIteration() {
    return this._currentIteration;
  }
  set currentIteration(e) {
    this.currentTime = this.iterationDuration * he(+e, 0, this.iterationCount - 1);
  }
  get reversed() {
    return !!this._reversed;
  }
  set reversed(e) {
    e ? this.reverse() : this.play();
  }
  get speed() {
    return super.speed;
  }
  set speed(e) {
    super.speed = e, this.resetTime();
  }
  /**
   * @param  {Boolean} [softReset]
   * @return {this}
   */
  reset(e = !1) {
    return yl(this), this._reversed && !this._reverse && (this.reversed = !1), this._iterationTime = this.iterationDuration, Bs(this, 0, 1, ~~e, It.FORCE), Au(this), this._hasChildren && Me(this, Au), this;
  }
  /**
   * @param  {Boolean} internalRender
   * @return {this}
   */
  init(e = !1) {
    this.fps = this._fps, this.speed = this._speed, !e && this._hasChildren && Bs(this, this.duration, 1, ~~e, It.FORCE), this.reset(e);
    const t = this._autoplay;
    return t === !0 ? this.resume() : t && !L(
      /** @type {ScrollObserver} */
      t.linked
    ) && t.link(this), this;
  }
  /** @return {this} */
  resetTime() {
    const e = 1 / (this._speed * Je._speed);
    return this._startTime = rr() - (this._currentTime + this._delay) * e, this;
  }
  /** @return {this} */
  pause() {
    return this.paused ? this : (this.paused = !0, this.onPause(this), this);
  }
  /** @return {this} */
  resume() {
    return this.paused ? (this.paused = !1, this.duration <= V && !this._hasChildren ? Bs(this, V, 0, 0, It.FORCE) : (this._running || (Hs(Je, this, Sm), Je._hasChildren = !0, this._running = !0), this.resetTime(), this._startTime -= 12, Je.wake()), this) : this;
  }
  /** @return {this} */
  restart() {
    return this.reset().resume();
  }
  /**
   * @param  {Number} time
   * @param  {Boolean|Number} [muteCallbacks]
   * @param  {Boolean|Number} [internalRender]
   * @return {this}
   */
  seek(e, t = 0, i = 0) {
    yl(this), this.completed = !1;
    const n = this.paused;
    return this.paused = !0, Bs(this, e + this._delay, ~~t, ~~i, It.AUTO), n ? this : this.resume();
  }
  /** @return {this} */
  alternate() {
    const e = this._reversed, t = this.iterationCount, i = this.iterationDuration, n = t === 1 / 0 ? xr(ml / i) : t;
    return this._reversed = +(this._alternate && !(n % 2) ? e : !e), t === 1 / 0 ? this.iterationProgress = this._reversed ? 1 - this.iterationProgress : this.iterationProgress : this.seek(i * n - this._currentTime), this.resetTime(), this;
  }
  /** @return {this} */
  play() {
    return this._reversed && this.alternate(), this.resume();
  }
  /** @return {this} */
  reverse() {
    return this._reversed || this.alternate(), this.resume();
  }
  // TODO: Move all the animation / tweens / children related code to Animation / Timeline
  /** @return {this} */
  cancel() {
    return this._hasChildren ? Me(this, (e) => e.cancel(), !0) : Me(this, Ph), this._cancelled = 1, this.pause();
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(e) {
    const t = this.duration, i = lo(e);
    if (t === i) return this;
    const n = e / t, o = e <= V;
    return this.duration = o ? V : i, this.iterationDuration = o ? V : lo(this.iterationDuration * n), this._offset *= n, this._delay *= n, this._loopDelay *= n, this;
  }
  /**
    * Cancels the timer by seeking it back to 0 and reverting the attached scroller if necessary
    * @return {this}
    */
  revert() {
    Bs(this, 0, 1, 0, It.AUTO);
    const e = (
      /** @type {ScrollObserver} */
      this._autoplay
    );
    return e && e.linked && e.linked === this && e.revert(), this.cancel();
  }
  /**
    * Imediatly completes the timer, cancels it and triggers the onComplete callback
    * @param  {Boolean|Number} [muteCallbacks]
    * @return {this}
    */
  complete(e = 0) {
    return this.seek(this.duration, e).cancel();
  }
  /**
   * @typedef {this & {then: null}} ResolvedTimer
   */
  /**
   * @param  {Callback<ResolvedTimer>} [callback]
   * @return Promise<this>
   */
  then(e = Rt) {
    const t = this.then, i = () => {
      this.then = null, e(
        /** @type {ResolvedTimer} */
        this
      ), this.then = t, this._resolve = Rt;
    };
    return new Promise((n) => (this._resolve = () => n(i()), this.completed && this._resolve(), this));
  }
}
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
function qu(s) {
  const e = _s(s) ? um.root.querySelectorAll(s) : s;
  if (e instanceof NodeList || e instanceof HTMLCollection) return e;
}
function vl(s) {
  if (co(s)) return (
    /** @type {TargetsArray} */
    []
  );
  if (!Is) return (
    /** @type {JSTargetsArray} */
    $i(s) && s.flat(1 / 0) || [s]
  );
  if ($i(s)) {
    const t = s.flat(1 / 0), i = [];
    for (let n = 0, o = t.length; n < o; n++) {
      const r = t[n];
      if (!co(r)) {
        const a = qu(r);
        if (a)
          for (let l = 0, u = a.length; l < u; l++) {
            const h = a[l];
            if (!co(h)) {
              let f = !1;
              for (let p = 0, g = i.length; p < g; p++)
                if (i[p] === h) {
                  f = !0;
                  break;
                }
              f || i.push(h);
            }
          }
        else {
          let l = !1;
          for (let u = 0, h = i.length; u < h; u++)
            if (i[u] === r) {
              l = !0;
              break;
            }
          l || i.push(r);
        }
      }
    }
    return i;
  }
  const e = qu(s);
  return e ? (
    /** @type {DOMTargetsArray} */
    Array.from(e)
  ) : (
    /** @type {TargetsArray} */
    [s]
  );
}
function Sh(s) {
  const e = vl(s), t = e.length;
  for (let i = 0; i < t; i++) {
    const n = e[i];
    if (!n[Ou]) {
      n[Ou] = !0;
      const o = ah(n);
      /** @type {DOMTarget} */
      (n.nodeType || o) && (n[or] = !0, n[ih] = o, n[Pc] = {});
    }
  }
  return e;
}
/**
 * Anime.js - core - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Bc = { deg: 1, rad: 180 / Ai, turn: 360 }, Bu = {}, Vu = (s, e, t, i = !1) => {
  const n = e.u, o = e.n;
  if (e.t === U.UNIT && n === t)
    return e;
  const r = o + n + t, a = Bu[r];
  if (!L(a) && !i)
    e.n = a;
  else {
    let l;
    if (n in Bc)
      l = o * Bc[n] / Bc[t];
    else {
      const h = (
        /** @type {DOMTarget} */
        s.cloneNode()
      ), f = s.parentNode, p = f && f !== _r ? f : _r.body;
      p.appendChild(h);
      const g = h.style;
      g.width = 100 + n;
      const v = (
        /** @type {HTMLElement} */
        h.offsetWidth || 100
      );
      g.width = 100 + t;
      const x = (
        /** @type {HTMLElement} */
        h.offsetWidth || 100
      ), M = v / x;
      p.removeChild(h), l = M * o;
    }
    e.n = l, Bu[r] = l;
  }
  return e.t, U.UNIT, e.u = t, e;
};
/**
 * Anime.js - easings - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Os = (s) => s;
/**
 * Anime.js - easings - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const yr = (s = 1.68) => (e) => qs(e, +s), bl = {
  in: (s) => (e) => s(e),
  out: (s) => (e) => 1 - s(1 - e),
  inOut: (s) => (e) => e < 0.5 ? s(e * 2) / 2 : 1 - s(e * -2 + 2) / 2,
  outIn: (s) => (e) => e < 0.5 ? (1 - s(1 - e * 2)) / 2 : (s(e * 2 - 1) + 1) / 2
}, km = Ai / 2, $u = Ai * 2, Uu = {
  [In]: yr,
  Quad: yr(2),
  Cubic: yr(3),
  Quart: yr(4),
  Quint: yr(5),
  /** @type {EasingFunction} */
  Sine: (s) => 1 - hh(s * km),
  /** @type {EasingFunction} */
  Circ: (s) => 1 - Fi(1 - s * s),
  /** @type {EasingFunction} */
  Expo: (s) => s ? qs(2, 10 * s - 10) : 0,
  /** @type {EasingFunction} */
  Bounce: (s) => {
    let e, t = 4;
    for (; s < ((e = qs(2, --t)) - 1) / 11; ) ;
    return 1 / qs(4, 3 - t) - 7.5625 * qs((e * 3 - 2) / 22 - s, 2);
  },
  /** @type {BackEasing} */
  Back: (s = 1.7) => (e) => (+s + 1) * e * e * e - +s * e * e,
  /** @type {ElasticEasing} */
  Elastic: (s = 1, e = 0.3) => {
    const t = he(+s, 1, 10), i = he(+e, V, 2), n = i / $u * pm(1 / t), o = $u / i;
    return (r) => r === 0 || r === 1 ? r : -t * qs(2, -10 * (1 - r)) * dh((1 - r - n) * o);
  }
}, Vc = /* @__PURE__ */ (() => {
  const s = { linear: Os, none: Os };
  for (let e in bl)
    for (let t in Uu) {
      const i = Uu[t], n = bl[e];
      s[e + t] = /** @type {EasingFunctionWithParams|EasingFunction} */
      t === In || t === "Back" || t === "Elastic" ? (o, r) => n(
        /** @type {EasingFunctionWithParams} */
        i(o, r)
      ) : n(
        /** @type {EasingFunction} */
        i
      );
    }
  return (
    /** @type {EasesFunctions} */
    s
  );
})(), Ra = { linear: Os, none: Os }, Tm = (s) => {
  if (Ra[s]) return Ra[s];
  if (s.indexOf("(") <= -1) {
    const t = (
      /** @type {EasingFunction} */
      bl[s] || s.includes("Back") || s.includes("Elastic") ? (
        /** @type {EasingFunctionWithParams} */
        Vc[s]()
      ) : Vc[s]
    );
    return t ? Ra[s] = t : Os;
  } else {
    const e = s.slice(0, -1).split("("), t = (
      /** @type {EasingFunctionWithParams} */
      Vc[e[0]]
    );
    return t ? Ra[s] = t(...e[1].split(",")) : Os;
  }
}, Hu = ["steps(", "irregular(", "linear(", "cubicBezier("], cc = (s) => {
  if (_s(s)) {
    for (let t = 0, i = Hu.length; t < i; t++)
      if (Vi(s, Hu[t]))
        return console.warn(`String syntax for \`ease: "${s}"\` has been removed from the core and replaced by importing and passing the easing function directly: \`ease: ${s}\``), Os;
  }
  return Hi(s) ? s : _s(s) ? Tm(
    /** @type {String} */
    s
  ) : Os;
};
/**
 * Anime.js - animation - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const I = uu(), N = uu(), jn = {}, Ea = { func: null }, Ia = { func: null }, za = [null], Wn = [null, null], La = { to: null };
let _m = 0, ju = 0, Xi, ui;
const Om = (s, e) => {
  const t = {};
  if ($i(s)) {
    const i = [].concat(.../** @type {DurationKeyframes} */
    s.map((n) => Object.keys(n))).filter(Wa);
    for (let n = 0, o = i.length; n < o; n++) {
      const r = i[n], a = (
        /** @type {DurationKeyframes} */
        s.map((l) => {
          const u = {};
          for (let h in l) {
            const f = (
              /** @type {TweenPropValue} */
              l[h]
            );
            Wa(h) ? h === r && (u.to = f) : u[h] = f;
          }
          return u;
        })
      );
      t[r] = /** @type {ArraySyntaxValue} */
      a;
    }
  } else {
    const i = (
      /** @type {Number} */
      te(e.duration, le.defaults.duration)
    );
    Object.keys(s).map((o) => ({ o: parseFloat(o) / 100, p: s[o] })).sort((o, r) => o.o - r.o).forEach((o) => {
      const r = o.o, a = o.p;
      for (let l in a)
        if (Wa(l)) {
          let u = (
            /** @type {Array} */
            t[l]
          );
          u || (u = t[l] = []);
          const h = r * i;
          let f = u.length, p = u[f - 1];
          const g = { to: a[l] };
          let v = 0;
          for (let x = 0; x < f; x++)
            v += u[x].duration;
          f === 1 && (g.from = p.to), a.ease && (g.ease = a.ease), g.duration = h - (f ? v : 0), u.push(g);
        }
      return o;
    });
    for (let o in t) {
      const r = (
        /** @type {Array} */
        t[o]
      );
      let a;
      for (let l = 0, u = r.length; l < u; l++) {
        const h = r[l], f = h.ease;
        h.ease = a || void 0, a = f;
      }
      r[0].duration || r.shift();
    }
  }
  return t;
};
class Dm extends fu {
  /**
   * @param {TargetsParam} targets
   * @param {AnimationParams} parameters
   * @param {Timeline} [parent]
   * @param {Number} [parentPosition]
   * @param {Boolean} [fastSet=false]
   * @param {Number} [index=0]
   * @param {TargetsArray} [allTargets]
   */
  constructor(e, t, i, n, o = !1, r = 0, a) {
    super(
      /** @type {TimerParams & AnimationParams} */
      t,
      i,
      n
    ), this._head, this._tail, ++ju;
    const l = Sh(e), u = l.length, h = (
      /** @type {AnimationParams} */
      t.keyframes
    ), f = (
      /** @type {AnimationParams} */
      h ? fh(Om(
        /** @type {DurationKeyframes} */
        h,
        t
      ), t) : t
    ), {
      id: p,
      delay: g,
      duration: v,
      ease: x,
      playbackEase: M,
      modifier: P,
      composition: C,
      onRender: k
    } = f, O = i ? i.defaults : le.defaults, E = te(x, O.ease), _ = te(M, O.playbackEase), ne = _ ? cc(_) : null, A = !L(
      /** @type {Spring} */
      E.ease
    ), oe = A ? (
      /** @type {Spring} */
      E.ease
    ) : te(x, ne ? "linear" : O.ease), re = A ? (
      /** @type {Spring} */
      E.settlingDuration
    ) : te(v, O.duration), ge = te(g, O.delay), ke = P || O.modifier, Xe = L(C) && u >= Et ? ot.none : L(C) ? O.composition : C, Fe = this._offset + (i ? i._offset : 0);
    A && (E.parent = this);
    let ye = NaN, be = NaN, bt = 0, Ne = 0;
    for (let S = 0; S < u; S++) {
      const H = l[S], Re = r || S, ut = a || l;
      let ji = NaN, li = NaN;
      for (let dt in f)
        if (Wa(dt)) {
          const j = gh(H, dt), Tt = mh(H, dt), et = vh(dt, H, j);
          let G = f[dt];
          const tt = $i(G);
          if (o && !tt && (Wn[0] = G, Wn[1] = G, G = Wn), tt) {
            const de = (
              /** @type {Array} */
              G.length
            ), Se = !kr(G[0]);
            de === 2 && Se ? (La.to = /** @type {TweenParamValue} */
            /** @type {unknown} */
            G, za[0] = La, Xi = za) : de > 2 && Se ? (Xi = [], G.forEach((qe, Ae) => {
              Ae ? Ae === 1 ? (Wn[1] = qe, Xi.push(Wn)) : Xi.push(qe) : Wn[0] = qe;
            })) : Xi = /** @type {Array.<TweenKeyValue>} */
            G;
          } else
            za[0] = G, Xi = za;
          let Ge = null, B = null, ce = NaN, Ve = 0, $e = 0;
          for (let de = Xi.length; $e < de; $e++) {
            const Se = Xi[$e];
            kr(Se) ? ui = Se : (La.to = /** @type {TweenParamValue} */
            Se, ui = La), Ea.func = null, Ia.func = null;
            const qe = Li(te(ui.composition, Xe), H, Re, ut, null, null), Ae = pi(qe) ? qe : ot[qe];
            !Ge && Ae !== ot.none && (Ge = hu(H, et));
            const xt = Ge ? Ge._tail : null, Ee = i && xt && xt.parent.parent === i ? xt : B, Be = Li(ui.to, H, Re, ut, Ea, Ee);
            let $;
            kr(Be) && !L(Be.to) ? (ui = Be, $ = Be.to) : $ = Be;
            const xe = Li(ui.from, H, Re, ut, Ia, Ee), ee = ui.ease || oe, Te = Li(ee, H, Re, ut, null, Ee), Y = Hi(Te) || _s(Te) ? Te : ee, Ue = !L(Y) && !L(
              /** @type {Spring} */
              Y.ease
            ), Ie = Ue ? (
              /** @type {Spring} */
              Y.ease
            ) : Y, Wi = Ue ? (
              /** @type {Spring} */
              Y.settlingDuration
            ) : Li(te(ui.duration, de > 1 ? Li(re, H, Re, ut, null, Ee) / de : re), H, Re, ut, null, Ee), ei = Li(te(ui.delay, $e ? 0 : ge), H, Re, ut, null, Ee), Hn = ui.modifier || ke, zs = !L(xe), mr = !L($), gr = $i($), jp = gr || zs && mr, Wp = B ? Ve : 0, Rc = B ? Ve + ei : ei, Ec = ie(Fe + Rc, 12), Xp = ie(Fe + Wp, 12);
            !Ne && (zs || gr) && (Ne = 1);
            let At = B;
            if (Ae !== ot.none) {
              let W = Ge._head;
              for (; W && W._absoluteStartTime <= Ec; )
                if (W._isOverridden || (At = W), W = W._nextRep, W && W._absoluteStartTime >= Ec)
                  for (; W; )
                    Za(W), W = W._nextRep;
            }
            if (jp) {
              qt(gr ? Li($[0], H, Re, ut, Ia, Ee) : xe, I), qt(gr ? Li($[1], H, Re, ut, Ea, Ee) : $, N);
              const W = so(H, et, j, jn);
              I.t === U.NUMBER && (At ? At._valueType === U.UNIT && (I.t = U.UNIT, I.u = At._unit) : (qt(
                W,
                ni
              ), ni.t === U.UNIT && (I.t = U.UNIT, I.u = ni.u)));
            } else
              mr ? qt($, N) : B ? zu(B, N) : qt(i && At && At.parent.parent === i ? At._value : so(H, et, j, jn), N), zs ? qt(xe, I) : B ? zu(B, I) : qt(i && At && At.parent.parent === i ? At._value : so(H, et, j, jn), I);
            if (I.o && (I.n = Ga(
              At ? At._toNumber : qt(
                so(H, et, j, jn),
                ni
              ).n,
              I.n,
              I.o
            )), N.o && (N.n = Ga(I.n, N.n, N.o)), I.t !== N.t) {
              if (I.t === U.COMPLEX || N.t === U.COMPLEX) {
                const W = I.t === U.COMPLEX ? I : N, ht = I.t === U.COMPLEX ? N : I;
                ht.t = U.COMPLEX, ht.s = st(W.s), ht.d = W.d.map(() => ht.n);
              } else if (I.t === U.UNIT || N.t === U.UNIT) {
                const W = I.t === U.UNIT ? I : N, ht = I.t === U.UNIT ? N : I;
                ht.t = U.UNIT, ht.u = W.u;
              } else if (I.t === U.COLOR || N.t === U.COLOR) {
                const W = I.t === U.COLOR ? I : N, ht = I.t === U.COLOR ? N : I;
                ht.t = U.COLOR, ht.d = W.d.map(() => 0);
              }
            }
            if (I.u !== N.u) {
              let W = N.u ? I : N;
              W = Vu(
                /** @type {DOMTarget} */
                H,
                W,
                N.u ? N.u : I.u,
                !1
              );
            }
            if (N.d && I.d && N.d.length !== I.d.length) {
              const W = I.d.length > N.d.length ? I : N, ht = W === I ? N : I;
              ht.d = W.d.map((W0, Tu) => L(ht.d[Tu]) ? 0 : ht.d[Tu]), ht.s = st(W.s);
            }
            const Ic = ie(+Wi || V, 12);
            let Cu = jn[et];
            co(Cu) || (jn[et] = null);
            const Gp = Tt ? Tt.set : null;
            Ve = ie(Rc + Ic, 12);
            const _a = I.d, Su = N.d, ku = N.s, _t = {
              parent: this,
              id: _m++,
              property: et,
              target: H,
              _value: null,
              _toFunc: Ea.func,
              _fromFunc: Ia.func,
              _ease: cc(Ie),
              _fromNumbers: _a ? st(_a) : Oa,
              _toNumbers: Su ? st(Su) : Oa,
              _strings: ku ? st(ku) : Oa,
              _fromNumber: I.n,
              _toNumber: N.n,
              _numbers: _a ? st(_a) : Oa,
              // For additive tween and animatables
              _number: I.n,
              // For additive tween and animatables
              _unit: N.u,
              _modifier: Hn,
              _currentTime: 0,
              _startTime: Rc,
              _delay: +ei,
              _updateDuration: Ic,
              _changeDuration: Ic,
              _absoluteStartTime: Ec,
              _absoluteUpdateStartTime: Xp,
              _absoluteEndTime: ie(Fe + Ve, 12),
              _hasFromValue: zs || gr ? 1 : 0,
              // NOTE: Investigate bit packing to stores ENUM / BOOL
              _tweenType: j,
              _setter: Gp,
              _valueType: N.t,
              _composition: Ae,
              _isOverlapped: 0,
              _isOverridden: 0,
              _renderTransforms: 0,
              _inlineValue: Cu,
              _prevRep: null,
              // For replaced tween
              _nextRep: null,
              // For replaced tween
              _prevAdd: null,
              // For additive tween
              _nextAdd: null,
              // For additive tween
              _prev: null,
              _next: null
            };
            Ae !== ot.none && Mh(_t, Ge);
            const zc = _t._valueType;
            if (zc === U.COMPLEX)
              _t._value = yh(_t, 1, -1);
            else if (zc === U.UNIT)
              _t._value = `${Hn(_t._toNumber)}${_t._unit}`;
            else if (zc === U.COLOR) {
              const W = N.d;
              _t._value = `rgba(${ie(W[0], 0)},${ie(W[1], 0)},${ie(W[2], 0)},${W[3]})`;
            } else
              _t._value = Hn(_t._toNumber);
            isNaN(ce) && (ce = _t._startTime), B = _t, bt++, Hs(this, _t);
          }
          (isNaN(be) || ce < be) && (be = ce), (isNaN(ye) || Ve > ye) && (ye = Ve), j === we.TRANSFORM && (ji = bt - $e, li = bt);
        }
      if (!isNaN(ji)) {
        let dt = 0;
        Me(this, (j) => {
          dt >= ji && dt < li && (j._renderTransforms = 1, j._composition === ot.blend && Me(uo.animation, (Tt) => {
            Tt.id === j.id && (Tt._renderTransforms = 1);
          })), dt++;
        });
      }
    }
    u || console.warn("No target found. Make sure the element you're trying to animate is accessible before creating your animation."), be ? (Me(this, (S) => {
      S._startTime - S._delay || (S._delay -= be), S._startTime -= be;
    }), ye -= be) : be = 0, ye || (ye = V, this.iterationCount = 0), this.targets = l, this.id = L(p) ? ju : p, this.duration = ye === V ? V : Cc((ye + this._loopDelay) * this.iterationCount - this._loopDelay) || V, this.onRender = k || O.onRender, this._ease = ne, this._delay = be, this.iterationDuration = ye, !this._autoplay && Ne && this.onRender(this);
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(e) {
    const t = this.duration;
    if (t === lo(e)) return this;
    const i = e / t;
    return Me(this, (n) => {
      n._updateDuration = lo(n._updateDuration * i), n._changeDuration = lo(n._changeDuration * i), n._currentTime *= i, n._delay *= i, n._startTime *= i, n._absoluteStartTime *= i, n._absoluteUpdateStartTime *= i, n._absoluteEndTime *= i;
    }), super.stretch(e);
  }
  /**
   * @return {this}
   */
  refresh() {
    return Me(this, (e) => {
      const t = e._toFunc, i = e._fromFunc;
      (t || i) && (i ? (qt(i(), I), I.u !== e._unit && e.target[or] && Vu(
        /** @type {DOMTarget} */
        e.target,
        I,
        e._unit,
        !0
      ), e._fromNumbers = st(I.d), e._fromNumber = I.n) : t && (qt(so(e.target, e.property, e._tweenType), ni), e._fromNumbers = st(ni.d), e._fromNumber = ni.n), t && (qt(t(), N), e._toNumbers = st(N.d), e._strings = st(N.s), e._toNumber = N.o ? Ga(e._fromNumber, N.n, N.o) : N.n));
    }), this.duration === V && this.restart(), this;
  }
  /**
   * Cancel the animation and revert all the values affected by this animation to their original state
   * @return {this}
   */
  revert() {
    return super.revert(), du(this);
  }
  /**
   * @typedef {this & {then: null}} ResolvedJSAnimation
   */
  /**
   * @param  {Callback<ResolvedJSAnimation>} [callback]
   * @return Promise<this>
   */
  then(e) {
    return super.then(e);
  }
}
/**
 * Anime.js - timeline - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Rm = (s, e) => {
  if (Vi(e, "<")) {
    const t = e[1] === "<", i = (
      /** @type {Tickable} */
      s._tail
    ), n = i ? i._offset + i._delay : 0;
    return t ? n : n + i.duration;
  }
}, wr = (s, e) => {
  let t = s.iterationDuration;
  if (t === V && (t = 0), L(e)) return t;
  if (pi(+e)) return +e;
  const i = (
    /** @type {String} */
    e
  ), n = s ? s.labels : null, o = !co(n), r = Rm(s, i), a = !L(r), l = cm.exec(i);
  if (l) {
    const u = l[0], h = i.split(u), f = o && h[0] ? n[h[0]] : t, p = a ? r : o ? f : t, g = +h[1];
    return Ga(p, g, u[0]);
  } else
    return a ? r : o ? L(n[i]) ? t : n[i] : t;
};
/**
 * Anime.js - timeline - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
function Em(s) {
  return Cc((s.iterationDuration + s._loopDelay) * s.iterationCount - s._loopDelay) || V;
}
function $c(s, e, t, i, n, o) {
  const a = pi(s.duration) && /** @type {Number} */
  s.duration <= V ? t - V : t;
  e.composition && Bs(e, a, 1, 1, It.AUTO);
  const l = i ? new Dm(
    i,
    /** @type {AnimationParams} */
    s,
    e,
    a,
    !1,
    n,
    o
  ) : new fu(
    /** @type {TimerParams} */
    s,
    e,
    a
  );
  return e.composition && l.init(!0), Hs(e, l), Me(e, (u) => {
    const f = u._offset + u._delay + u.duration;
    f > e.iterationDuration && (e.iterationDuration = f);
  }), e.duration = Em(e), e;
}
let Wu = 0;
class Im extends fu {
  /**
   * @param {TimelineParams} [parameters]
   */
  constructor(e = {}) {
    super(
      /** @type {TimerParams&TimelineParams} */
      e,
      null,
      0
    ), ++Wu, this.id = L(e.id) ? Wu : e.id, this.duration = 0, this.labels = {};
    const t = e.defaults, i = le.defaults;
    this.defaults = t ? fh(t, i) : i, this.composition = te(e.composition, !0), this.onRender = e.onRender || i.onRender;
    const n = te(e.playbackEase, i.playbackEase);
    this._ease = n ? cc(n) : null, this.iterationDuration = 0;
  }
  /**
   * @overload
   * @param {TargetsParam} a1
   * @param {AnimationParams} a2
   * @param {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [a3]
   * @return {this}
   *
   * @overload
   * @param {TimerParams} a1
   * @param {TimelinePosition} [a2]
   * @return {this}
   *
   * @param {TargetsParam|TimerParams} a1
   * @param {TimelinePosition|AnimationParams} a2
   * @param {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [a3]
   */
  add(e, t, i) {
    const n = kr(t), o = kr(e);
    if (n || o) {
      if (this._hasChildren = !0, n) {
        const r = (
          /** @type {AnimationParams} */
          t
        ), a = i && /** @type {TweakRegister} */
        i.type === "Stagger" && le.editor, l = Hi(i) ? i : null;
        if (l || a) {
          const u = vl(
            /** @type {TargetsParam} */
            e
          ), h = this.duration, f = this.iterationDuration, p = r.id;
          let g = 0;
          u.length;
          const v = l || le.editor.resolveStagger(
            /** @type {TweakRegister} */
            i.defaultValue
          );
          u.forEach((x) => {
            const M = { ...r };
            this.duration = h, this.iterationDuration = f, L(p) || (M.id = p + "-" + g);
            const P = wr(this, v(x, g, u, null, this));
            $c(
              M,
              this,
              P,
              x,
              g,
              u
            ), g++;
          });
        } else {
          const u = r, h = i && /** @type {*} */
          i.type ? (
            /** @type {*} */
            i.defaultValue
          ) : i;
          $c(
            u,
            this,
            wr(this, h),
            /** @type {TargetsParam} */
            e
          );
        }
      } else
        $c(
          /** @type TimerParams */
          e,
          this,
          wr(this, t)
        );
      return this.composition && this.init(!0), this;
    }
  }
  /**
   * @overload
   * @param {Tickable} [synced]
   * @param {TimelinePosition} [position]
   * @return {this}
   *
   * @overload
   * @param {globalThis.Animation} [synced]
   * @param {TimelinePosition} [position]
   * @return {this}
   *
   * @overload
   * @param {WAAPIAnimation} [synced]
   * @param {TimelinePosition} [position]
   * @return {this}
   *
   * @param {Tickable|WAAPIAnimation|globalThis.Animation} [synced]
   * @param {TimelinePosition} [position]
   */
  sync(e, t) {
    if (L(e) || e && L(e.pause)) return this;
    e.pause();
    const i = +/** @type {globalThis.Animation} */
    (e.effect ? (
      /** @type {globalThis.Animation} */
      e.effect.getTiming().duration
    ) : (
      /** @type {Tickable} */
      e.duration
    ));
    return !L(e) && !L(
      /** @type {WAAPIAnimation} */
      e.persist
    ) && (e.persist = !0), this.add(e, { currentTime: [0, i], duration: i, delay: 0, ease: "linear", playbackEase: "linear" }, t);
  }
  /**
   * @param  {TargetsParam} targets
   * @param  {AnimationParams} parameters
   * @param  {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [position]
   * @return {this}
   */
  set(e, t, i) {
    return L(t) ? this : (t.duration = V, t.composition = ot.replace, this.add(e, t, i));
  }
  /**
   * @param {Callback<Timer>} callback
   * @param {TimelinePosition} [position]
   * @return {this}
   */
  call(e, t) {
    return L(e) || e && !Hi(e) ? this : this.add({ duration: 0, delay: 0, onComplete: () => e(this) }, t);
  }
  /**
   * @param {String} labelName
   * @param {TimelinePosition} [position]
   * @return {this}
   *
   */
  label(e, t) {
    return L(e) || e && !_s(e) ? this : (this.labels[e] = wr(this, t), this);
  }
  /**
   * @param  {TargetsParam} targets
   * @param  {String} [propertyName]
   * @return {this}
   */
  remove(e, t) {
    return Ch(vl(e), this, t), this;
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(e) {
    const t = this.duration;
    if (t === lo(e)) return this;
    const i = e / t, n = this.labels;
    Me(this, (o) => o.stretch(o.duration * i));
    for (let o in n) n[o] *= i;
    return super.stretch(e);
  }
  /**
   * @return {this}
   */
  refresh() {
    return Me(this, (e) => {
      /** @type {JSAnimation} */
      e.refresh && e.refresh();
    }), this;
  }
  /**
   * @return {this}
   */
  revert() {
    return super.revert(), Me(this, (e) => e.revert, !0), du(this);
  }
  /**
   * @typedef {this & {then: null}} ResolvedTimeline
   */
  /**
   * @param  {Callback<ResolvedTimeline>} [callback]
   * @return Promise<this>
   */
  then(e) {
    return super.then(e);
  }
}
const zm = (s) => new Im(s).init();
/**
 * Anime.js - easings - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const wt = Et * 10;
class Lm {
  /**
   * @param {SpringParams} [parameters]
   */
  constructor(e = {}) {
    const t = !L(e.bounce) || !L(e.duration);
    this.timeStep = 0.02, this.restThreshold = 5e-4, this.restDuration = 200, this.maxDuration = 6e4, this.maxRestSteps = this.restDuration / this.timeStep / Et, this.maxIterations = this.maxDuration / this.timeStep / Et, this.bn = he(te(e.bounce, 0.5), -1, 1), this.pd = he(te(e.duration, 628), 10 * le.timeScale, wt * le.timeScale), this.m = he(te(e.mass, 1), 1, wt), this.s = he(te(e.stiffness, 100), V, wt), this.d = he(te(e.damping, 10), V, wt), this.v = he(te(e.velocity, 0), -wt, wt), this.w0 = 0, this.zeta = 0, this.wd = 0, this.b = 0, this.completed = !1, this.solverDuration = 0, this.settlingDuration = 0, this.parent = null, this.onComplete = e.onComplete || Rt, t && this.calculateSDFromBD(), this.compute(), this.ease = (i) => {
      const n = i * this.settlingDuration, o = this.completed, r = this.pd;
      return n >= r && !o && (this.completed = !0, this.onComplete(this.parent)), n < r && o && (this.completed = !1), i === 0 || i === 1 ? i : this.solve(i * this.solverDuration);
    };
  }
  /** @type {EasingFunction} */
  solve(e) {
    const { zeta: t, w0: i, wd: n, b: o } = this;
    let r = e;
    return t < 1 ? r = Da(-r * t * i) * (1 * hh(n * r) + o * dh(n * r)) : t === 1 ? r = (1 + o * r) * Da(-r * i) : r = ((1 + o) * Da((-t * i + n) * r) + (1 - o) * Da((-t * i - n) * r)) / 2, 1 - r;
  }
  calculateSDFromBD() {
    const e = le.timeScale === 1 ? this.pd / Et : this.pd;
    this.m = 1, this.v = 0, this.s = qs(2 * Ai / e, 2), this.bn >= 0 ? this.d = (1 - this.bn) * 4 * Ai / e : this.d = 4 * Ai / (e * (1 + this.bn)), this.s = ie(he(this.s, V, wt), 3), this.d = ie(he(this.d, V, 300), 3);
  }
  calculateBDFromSD() {
    const e = 2 * Ai / Fi(this.s);
    this.pd = e * (le.timeScale === 1 ? Et : 1), this.d / (2 * Fi(this.s)) <= 1 ? this.bn = 1 - this.d * e / (4 * Ai) : this.bn = 4 * Ai / (this.d * e) - 1, this.bn = ie(he(this.bn, -1, 1), 3), this.pd = ie(he(this.pd, 10 * le.timeScale, wt * le.timeScale), 3);
  }
  compute() {
    const { maxRestSteps: e, maxIterations: t, restThreshold: i, timeStep: n, m: o, d: r, s: a, v: l } = this, u = this.w0 = he(Fi(a / o), V, Et), h = this.zeta = r / (2 * Fi(a * o));
    h < 1 ? (this.wd = u * Fi(1 - h * h), this.b = (h * u + -l) / this.wd) : h === 1 ? (this.wd = 0, this.b = -l + u) : (this.wd = u * Fi(h * h - 1), this.b = (h * u + -l) / this.wd);
    let f = 0, p = 0, g = 0;
    for (; p <= e && g <= t; )
      br(1 - this.solve(f)) < i ? p++ : p = 0, this.solverDuration = f, f += n, g++;
    this.settlingDuration = ie(this.solverDuration * Et, 0) * le.timeScale;
  }
  get bounce() {
    return this.bn;
  }
  set bounce(e) {
    this.bn = he(te(e, 1), -1, 1), this.calculateSDFromBD(), this.compute();
  }
  get duration() {
    return this.pd;
  }
  set duration(e) {
    this.pd = he(te(e, 1), 10 * le.timeScale, wt * le.timeScale), this.calculateSDFromBD(), this.compute();
  }
  get stiffness() {
    return this.s;
  }
  set stiffness(e) {
    this.s = he(te(e, 100), V, wt), this.calculateBDFromSD(), this.compute();
  }
  get damping() {
    return this.d;
  }
  set damping(e) {
    this.d = he(te(e, 10), V, wt), this.calculateBDFromSD(), this.compute();
  }
  get mass() {
    return this.m;
  }
  set mass(e) {
    this.m = he(te(e, 1), 1, wt), this.compute();
  }
  get velocity() {
    return this.v;
  }
  set velocity(e) {
    this.v = he(te(e, 0), -wt, wt), this.compute();
  }
}
const Fm = (s) => new Lm(s);
/**
 * Anime.js - utils - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const kh = (s = 0, e = 1, t = 0) => {
  const i = 10 ** t;
  return Math.floor((Math.random() * (e - s + 1 / i) + s) * i) / i;
};
let Am = 0;
const Nm = (s, e = 0, t = 1, i = 0) => {
  let n = s === void 0 ? Am++ : s;
  return (o = e, r = t, a = i) => {
    n += 1831565813, n = Math.imul(n ^ n >>> 15, n | 1), n ^= n + Math.imul(n ^ n >>> 7, n | 61);
    const l = 10 ** a;
    return Math.floor((((n ^ n >>> 14) >>> 0) / 4294967296 * (r - o + 1 / l) + o) * l) / l;
  };
}, qm = (s, e = kh) => {
  let t = s.length, i, n;
  for (; t; )
    n = e(0, --t), i = s[t], s[t] = s[n], s[n] = i;
  return s;
};
/**
 * Anime.js - utils - ESM
 * @version v4.5.0
 * @license MIT
 * @copyright 2026 - Julian Garnier
 */
const Uc = (s, e = {}) => {
  let t = [], i = 0, n, o = null;
  const r = e.from, a = e.reversed, l = e.ease, u = !L(l), f = u && !L(
    /** @type {Spring} */
    l.ease
  ) ? (
    /** @type {Spring} */
    l.ease
  ) : u ? cc(l) : null, p = e.grid, g = p === !0, v = e.axis, x = e.total, M = L(r) || r === 0 || r === "first", P = r === "center", C = r === "last", k = r === "random", O = $i(r), E = $i(s), _ = e.use, ne = Ac(E ? s[0] : s), A = E ? Ac(s[1]) : 0, oe = nh.exec((E ? s[1] : s) + In), re = e.start || 0 + (E ? ne : 0), ge = e.seed, Xe = !L(ge) && ge !== !1 ? Nm(ge === !0 ? 0 : (
    /** @type {Number} */
    ge
  )) : kh, Fe = e.jitter, ye = !L(Fe), be = $i(Fe), bt = be ? (
    /** @type {[Number,Number]} */
    Fe[0]
  ) : (
    /** @type {Number} */
    Fe || 0
  ), Ne = be ? (
    /** @type {[Number,Number]} */
    Fe[1]
  ) : (
    /** @type {Number} */
    Fe || 0
  );
  let S = M ? 0 : pi(r) ? r : 0;
  return (H, Re, ut, ji, li) => {
    const [dt] = Sh(H), j = L(x) ? ut.length : x, Tt = L(_) ? !1 : Hi(_) ? _(dt, Re, j) : so(dt, _), et = pi(Tt) || _s(Tt) && pi(+Tt) ? +Tt : Re, G = et >= 0 && et < j ? et : Re;
    if (P && (S = (j - 1) / 2), C && (S = j - 1), !t.length) {
      if (g) {
        let B = !0, ce = !1, Ve = 1 / 0, $e = 1 / 0, de = 1 / 0, Se = -1 / 0, qe = -1 / 0, Ae = -1 / 0;
        const xt = [], Ee = [], Be = [];
        for (let $ = 0; $ < j; $++) {
          const xe = ut[$];
          let ee = 0, Te = 0, Y = 0, Ue = !1;
          if (xe && Hi(xe.getBoundingClientRect)) {
            const Ie = xe.getBoundingClientRect();
            ee = Ie.left + Ie.width / 2, Te = Ie.top + Ie.height / 2, Ue = !0;
          } else {
            const Ie = (
              /** @type {JSTarget} */
              xe
            );
            Ie && pi(Ie.x) && pi(Ie.y) && (ee = Ie.x, Te = Ie.y, pi(Ie.z) && (Y = Ie.z, ce = !0), Ue = !0);
          }
          if (!Ue) {
            B = !1;
            break;
          }
          xt.push(ee), Ee.push(Te), Be.push(Y), ee < Ve && (Ve = ee), Te < $e && ($e = Te), Y < de && (de = Y), ee > Se && (Se = ee), Te > qe && (qe = Te), Y > Ae && (Ae = Y);
        }
        if (B) {
          let $ = xt[0], xe = Ee[0], ee = Be[0];
          O ? ($ = Ve + r[0] * (Se - Ve), xe = $e + r[1] * (qe - $e), ee = ce ? de + (r.length >= 3 ? r[2] : 0.5) * (Ae - de) : 0) : P ? ($ = (Ve + Se) / 2, xe = ($e + qe) / 2, ee = (de + Ae) / 2) : C ? ($ = xt[j - 1], xe = Ee[j - 1], ee = Be[j - 1]) : pi(r) && ($ = xt[r], xe = Ee[r], ee = Be[r]);
          for (let Y = 0; Y < j; Y++) {
            const Ue = $ - xt[Y], Ie = xe - Ee[Y], Wi = ee - Be[Y];
            let ei = Fi(Ue * Ue + Ie * Ie + (ce ? Wi * Wi : 0));
            v === "x" && (ei = -Ue), v === "y" && (ei = -Ie), v === "z" && (ei = -Wi), t.push(ei);
          }
          let Te = 1 / 0;
          for (let Y = 0; Y < j; Y++) {
            const Ue = br(t[Y]);
            Ue > 0 && Ue < Te && (Te = Ue);
          }
          if (Te > 0 && Te < 1 / 0)
            for (let Y = 0; Y < j; Y++)
              t[Y] = t[Y] / Te;
        } else
          for (let $ = 0; $ < j; $++)
            t.push(br(S - $));
      } else
        for (let B = 0; B < j; B++)
          if (!p)
            t.push(br(S - B));
          else {
            const ce = p.length, Ve = p[0] * p[1];
            let $e, de, Se;
            O ? ($e = r[0] * (p[0] - 1), de = r[1] * (p[1] - 1), Se = ce === 3 ? (r.length >= 3 ? r[2] : 0.5) * (p[2] - 1) : 0) : P ? ($e = (p[0] - 1) / 2, de = (p[1] - 1) / 2, Se = ce === 3 ? (p[2] - 1) / 2 : 0) : ($e = S % p[0], de = xr(S / p[0]) % p[1], Se = ce === 3 ? xr(S / Ve) : 0);
            const qe = B % p[0], Ae = xr(B / p[0]) % p[1], xt = ce === 3 ? xr(B / Ve) : 0, Ee = $e - qe, Be = de - Ae, $ = Se - xt;
            let xe = Fi(Ee * Ee + Be * Be + (ce === 3 ? $ * $ : 0));
            v === "x" && (xe = -Ee), v === "y" && (xe = -Be), v === "z" && (xe = -$), t.push(xe);
          }
      i = t[0];
      for (let B = 1; B < j; B++) t[B] > i && (i = t[B]);
      if (f || a)
        for (let B = 0; B < j; B++) {
          let ce = t[B];
          f && (ce = f(ce / i) * i), a && (ce = v ? -ce : br(i - ce)), t[B] = ce;
        }
      if (ye) {
        o = new Array(j);
        for (let B = 0; B < j; B++) o[B] = Xe(-1, 1, 4);
      }
      k && (t = qm(t, Xe));
    }
    const tt = E ? (A - ne) / i : ne;
    L(n) && (n = li ? wr(li, L(e.start) ? li.iterationDuration : re) : (
      /** @type {Number} */
      re
    ));
    let Ge = n + (tt * ie(t[G], 2) || 0);
    if (ye) {
      const B = i ? t[G] / i : 0, ce = bt + (Ne - bt) * B;
      Ge = /** @type {Number} */
      Ge + o[G] * ce;
    }
    return e.modifier && (Ge = e.modifier(
      /** @type {Number} */
      Ge
    )), oe && (Ge = `${Ge}${oe[2]}`), Ge;
  };
}, Bm = "tsParticles - Error", Vm = /^\[tsParticles Error (TSP-\d+)\]\s*/, $m = 0, Xu = 1, Xn = (s) => (...e) => {
  s(...e);
}, Um = {
  debug: Xn(console.debug),
  error: (s, ...e) => {
    if (typeof s == "string") {
      const t = Vm.exec(s);
      if (t != null && t[Xu]) {
        console.error(`tsParticles - ${t[Xu]} - ${s.slice(t[$m].length)}`, ...e);
        return;
      }
    }
    console.error(`${Bm} - ${s}`, ...e);
  },
  info: Xn(console.info),
  log: Xn(console.log),
  trace: Xn(console.trace),
  verbose: Xn(console.log),
  warning: Xn(console.warn)
};
function Ui() {
  return Um;
}
var Ke;
(function(s) {
  s.bottom = "bottom", s.bottomLeft = "bottom-left", s.bottomRight = "bottom-right", s.left = "left", s.none = "none", s.right = "right", s.top = "top", s.topLeft = "top-left", s.topRight = "top-right", s.outside = "outside", s.inside = "inside";
})(Ke || (Ke = {}));
const Zi = "generated", Fa = "100%", Th = "source-over", Hm = "resize", _h = "visibilitychange", ks = 100, z = 0.5, He = 1e3, q = {
  x: 0,
  y: 0,
  z: 0
}, Aa = {
  a: 1,
  b: 0,
  c: 0,
  d: 1
}, ar = "random", Ka = "mid", X = 2, Ts = Math.PI * X, Hc = 60, Pa = 1, xl = "true", Gu = "false", jc = "canvas", jm = 0, pu = 2, Yu = 100, Wm = 1, ho = 1, Zu = 1, wl = 1, ae = 255, zt = 360, zn = 100, Ln = 100, lc = 0, Fn = 0, Xm = 60, Gm = 0, Ml = 0.25, Ku = z + Ml, Ce = 0, Na = 0, ri = 0, Ym = 1, Zm = 0, Oh = 1, Ri = 1, Wc = 1, Km = 0, Jm = 120, Qm = 0, eg = 0, Ju = 1e4, Qu = 0, jt = 1, Oe = 0, Dh = 1, tg = 1, ig = 0, Gn = 0, ed = 1, Vs = 0, Ot = 0, sg = 1, Xc = 1, Tr = 1, nt = 0, fe = 1, td = 0, id = 1, Sc = 0, mu = 400, Or = 3, Gc = 6, Rh = 1, Eh = 1, ng = 0, og = 0, rg = 0, ag = 0, Ih = 1;
function Ls(s) {
  return "z" in s ? s.z : q.z;
}
var Ir, Pl;
const Vt = class Vt {
  constructor(e = q.x, t = q.y, i = q.z) {
    y(this, Ir);
    d(this, "x");
    d(this, "y");
    d(this, "z");
    this.x = e, this.y = t, this.z = i;
  }
  static get origin() {
    return Vt.create(q.x, q.y, q.z);
  }
  get angle() {
    return Math.atan2(this.y, this.x);
  }
  set angle(e) {
    b(this, Ir, Pl).call(this, e, this.length);
  }
  get length() {
    return Math.sqrt(this.getLengthSq());
  }
  set length(e) {
    b(this, Ir, Pl).call(this, this.angle, e);
  }
  static clone(e) {
    return Vt.create(e.x, e.y, Ls(e));
  }
  static create(e, t, i) {
    return typeof e == "number" ? new Vt(e, t ?? q.y, i ?? q.z) : new Vt(e.x, e.y, Ls(e));
  }
  add(e) {
    return Vt.create(this.x + e.x, this.y + e.y, this.z + Ls(e));
  }
  addTo(e) {
    this.x += e.x, this.y += e.y, this.z += Ls(e);
  }
  copy() {
    return Vt.clone(this);
  }
  div(e) {
    return Vt.create(this.x / e, this.y / e, this.z / e);
  }
  getLengthSq() {
    return this.x * this.x + this.y * this.y;
  }
  mult(e) {
    return Vt.create(this.x * e, this.y * e, this.z * e);
  }
  multTo(e) {
    this.x *= e, this.y *= e, this.z *= e;
  }
  normalize() {
    const e = this.length;
    e !== Oe && this.multTo(wl / e);
  }
  rotate(e) {
    return Vt.create(this.x * Math.cos(e) - this.y * Math.sin(e), this.x * Math.sin(e) + this.y * Math.cos(e), q.z);
  }
  setTo(e) {
    this.x = e.x, this.y = e.y, this.z = Ls(e);
  }
  sub(e) {
    return Vt.create(this.x - e.x, this.y - e.y, this.z - Ls(e));
  }
  subFrom(e) {
    this.x -= e.x, this.y -= e.y, this.z -= Ls(e);
  }
};
Ir = new WeakSet(), Pl = function(e, t) {
  this.x = Math.cos(e) * t, this.y = Math.sin(e) * t;
};
let js = Vt;
class rt extends js {
  constructor(e = q.x, t = q.y) {
    super(e, t, q.z);
  }
  static get origin() {
    return rt.create(q.x, q.y);
  }
  static clone(e) {
    return rt.create(e.x, e.y);
  }
  static create(e, t) {
    return typeof e == "number" ? new rt(e, t ?? q.y) : new rt(e.x, e.y);
  }
}
function uc(s) {
  return typeof s == "boolean";
}
function An(s) {
  return typeof s == "string";
}
function Ds(s) {
  return typeof s == "number";
}
function zh(s, e) {
  return Object.values(s).some((t) => t === e);
}
function Dr(s, e, t) {
  return zh(s, e) ? e : t;
}
function Rn(s) {
  return typeof s == "object" && s !== null;
}
function at(s) {
  return Array.isArray(s);
}
function R(s) {
  return s == null;
}
const cg = 180, lg = Math.PI / cg;
let ug = Math.random;
const Lh = {
  nextFrame: (s) => requestAnimationFrame(s),
  cancel: (s) => {
    cancelAnimationFrame(s);
  }
};
function ue() {
  return Z(ug(), 0, 1 - Number.EPSILON);
}
function Fh(s, e) {
  return ue() * (e - s) + s;
}
function dg(s) {
  return Lh.nextFrame(s);
}
function sd(s) {
  Lh.cancel(s);
}
function Z(s, e, t) {
  return Math.min(Math.max(s, e), t);
}
function Yc(s, e, t, i) {
  return Math.floor((s * t + e * i) / (t + i));
}
function Ei(s) {
  const e = kc(s), t = 0;
  let i = gu(s);
  return e === i && (i = t), Fh(i, e);
}
function T(s) {
  return Ds(s) ? s : Ei(s);
}
function gu(s) {
  return Ds(s) ? s : s.min;
}
function kc(s) {
  return Ds(s) ? s : s.max;
}
function Nn(s, e) {
  if (s === e || e === void 0 && Ds(s))
    return s;
  const t = gu(s), i = kc(s);
  return e !== void 0 ? {
    min: Math.min(t, e),
    max: Math.max(i, e)
  } : Nn(t, i);
}
function Ah(s, e) {
  return Math.sqrt(s * s + e * e);
}
function Ca(s, e) {
  const t = s.x - e.x, i = s.y - e.y;
  return t * t + i * i;
}
function Sa(s, e) {
  return Math.sqrt(Ca(s, e));
}
function hg(s, e, t) {
  return Ca(s, e) <= t * t;
}
function En(s) {
  return s * lg;
}
function fg(s, e, t) {
  if (Ds(s))
    return En(s);
  switch (s) {
    case Ke.top:
      return -Math.PI * z;
    case Ke.topRight:
      return -Math.PI * Ml;
    case Ke.right:
      return Gm;
    case Ke.bottomRight:
      return Math.PI * Ml;
    case Ke.bottom:
      return Math.PI * z;
    case Ke.bottomLeft:
      return Math.PI * Ku;
    case Ke.left:
      return Math.PI;
    case Ke.topLeft:
      return -Math.PI * Ku;
    case Ke.inside:
      return Math.atan2(t.y - e.y, t.x - e.x);
    case Ke.outside:
      return Math.atan2(e.y - t.y, e.x - t.x);
    default:
      return ue() * Ts;
  }
}
function pg(s) {
  const e = rt.origin;
  return e.length = 1, e.angle = s, e;
}
function nd(s, e, t, i) {
  return rt.create(s.x * (t - i) / (t + i) + e.x * X * i / (t + i), s.y);
}
function mg(s) {
  const { position: e, size: t } = s;
  return {
    x: (e == null ? void 0 : e.x) ?? ue() * t.width,
    y: (e == null ? void 0 : e.y) ?? ue() * t.height
  };
}
function Nh(s) {
  return s ? s.endsWith("%") ? Number.parseFloat(s) / ks : Number.parseFloat(s) : Pa;
}
const Qe = {
  engineVersionMismatch: "TSP-1001",
  particlePositionNotFound: "TSP-1002",
  pluginRegisterAfterLoad: "TSP-1003",
  offscreenCanvasUnsupported: "TSP-1101",
  offscreenCanvasTransferFailed: "TSP-1102",
  hdrEnableInvalid: "TSP-1201",
  hdrModeInvalid: "TSP-1202",
  hdrPeakNitsInvalid: "TSP-1203"
}, gg = {
  [Qe.engineVersionMismatch]: "The tsParticles version is different from the loaded plugins version. Engine version: {0}. Plugin version: {1}",
  [Qe.particlePositionNotFound]: "a valid position cannot be found for particle",
  [Qe.pluginRegisterAfterLoad]: "Registration APIs must be called before engine initialization; plugins must be added from a registered loader",
  [Qe.offscreenCanvasUnsupported]: "OffscreenCanvas is required but not supported by this browser",
  [Qe.offscreenCanvasTransferFailed]: "OffscreenCanvas transfer failed",
  [Qe.hdrEnableInvalid]: 'Invalid HDR "enable" value: expected a boolean, got "{0}"',
  [Qe.hdrModeInvalid]: 'Invalid HDR "mode" value: expected one of {0}, got "{1}"',
  [Qe.hdrPeakNitsInvalid]: 'Invalid HDR "peakNits" value: expected a positive number, got "{0}"'
};
let od;
const yg = () => (od ?? (od = new Map(Object.entries(gg))), od), vg = (s) => String(s), bg = (s, e) => s.replace(/\{(\d+)\}/g, (t, i) => {
  const n = e[Number(i)];
  return n === void 0 ? t : vg(n);
});
function ct(s, ...e) {
  if (typeof process < "u")
    return `[tsParticles Error ${s}] https://particles.js.org/errors/#${s}`;
  const t = yg().get(s) ?? `Unknown error code ${s}`;
  return bg(t, e);
}
var pe;
(function(s) {
  s.bottom = "bottom", s.left = "left", s.right = "right", s.top = "top";
})(pe || (pe = {}));
var dc;
(function(s) {
  s.precise = "precise", s.percent = "percent";
})(dc || (dc = {}));
function rd(s) {
  return s === "__proto__" || s === "constructor" || s === "prototype";
}
function xg() {
  return typeof matchMedia < "u";
}
function Gt() {
  return globalThis.document;
}
function qa(s) {
  if (xg())
    return matchMedia(s);
}
function wg(s) {
  if (!(typeof MutationObserver > "u"))
    return new MutationObserver(s);
}
function me(s, e) {
  return s === e || at(e) && e.includes(s);
}
function Tc(s, e, t = !0) {
  return s[e !== void 0 && t ? e % s.length : Math.floor(ue() * s.length)];
}
function Mg(s, e, t, i, n) {
  return Pg(ka(s, i ?? ri), e, t, n);
}
function Pg(s, e, t, i) {
  let n = !0;
  return (!i || i === pe.bottom) && (n = s.top < e.height + t.x), n && (!i || i === pe.left) && (n = s.right > t.x), n && (!i || i === pe.right) && (n = s.left < e.width + t.y), n && (!i || i === pe.top) && (n = s.bottom > t.y), n;
}
function ka(s, e) {
  return {
    bottom: s.y + e,
    left: s.x - e,
    right: s.x + e,
    top: s.y - e
  };
}
function Lt(s, ...e) {
  for (const t of e) {
    if (R(t))
      continue;
    if (!Rn(t)) {
      s = t;
      continue;
    }
    Array.isArray(t) ? Array.isArray(s) || (s = []) : (!Rn(s) || Array.isArray(s)) && (s = /* @__PURE__ */ Object.create(null));
    const i = Object.keys(t);
    if (!i.some((o) => {
      const r = t[o];
      return Rn(r) || Array.isArray(r);
    })) {
      const o = t, r = s;
      for (const a of i) {
        if (rd(a))
          continue;
        const l = o[a];
        l !== void 0 && (r[a] = l);
      }
      continue;
    }
    for (const o of i) {
      if (rd(o))
        continue;
      const r = t, a = s, l = r[o];
      a[o] = Array.isArray(l) ? l.map((u) => Lt(void 0, u)) : Lt(a[o], l);
    }
  }
  return s;
}
function Cl(s) {
  return {
    position: s.getPosition(),
    radius: s.getRadius(),
    mass: s.getMass(),
    velocity: s.velocity,
    factor: rt.create(T(s.options.bounce.horizontal.value), T(s.options.bounce.vertical.value))
  };
}
function qh(s, e) {
  const { x: t, y: i } = s.velocity.sub(e.velocity), [n, o] = [s.position, e.position], r = o.x - n.x, a = o.y - n.y;
  if (t * r + i * a < 0)
    return;
  const u = -Math.atan2(a, r), h = s.mass, f = e.mass, p = s.velocity.rotate(u), g = e.velocity.rotate(u), v = nd(p, g, h, f), x = nd(g, p, h, f), M = v.rotate(-u), P = x.rotate(-u);
  s.velocity.x = M.x * s.factor.x, s.velocity.y = M.y * s.factor.y, e.velocity.x = P.x * e.factor.x, e.velocity.y = P.y * e.factor.y;
}
function Jt(s, e) {
  return at(s) ? s.map((i, n) => e(i, n)) : e(s, 0);
}
function Wt(s, e, t) {
  return at(s) ? Tc(s, e, t) : s;
}
function Cg(s, e) {
  if (!(s.mode === dc.percent)) {
    const { mode: n, ...o } = s;
    return o;
  }
  return "x" in s ? {
    x: s.x / ks * e.width,
    y: s.y / ks * e.height
  } : {
    width: s.width / ks * e.width,
    height: s.height / ks * e.height
  };
}
function Sg(s, e) {
  return Cg(s, e);
}
function kg(s) {
  var t, i;
  const e = Gt().createElement("div").style;
  for (const n in s) {
    const o = s[n];
    if (!(n in s) || R(o))
      continue;
    const r = (t = s.getPropertyValue) == null ? void 0 : t.call(s, o);
    if (!r)
      continue;
    const a = (i = s.getPropertyPriority) == null ? void 0 : i.call(s, o);
    a ? e.setProperty(o, r, a) : e.setProperty(o, r);
  }
  return e;
}
let ad, Zc;
function Tg(s) {
  if (ad !== s || !Zc) {
    ad = s;
    const e = Gt().createElement("div").style, t = 10, i = {
      width: "100%",
      height: "100%",
      margin: "0",
      padding: "0",
      borderWidth: "0",
      position: "fixed",
      zIndex: s.toString(t),
      "z-index": s.toString(t),
      top: "0",
      left: "0",
      "pointer-events": "none"
    };
    for (const n in i) {
      const o = i[n];
      o !== void 0 && e.setProperty(n, o);
    }
    Zc = e;
  }
  return Zc;
}
function Bt(s, e, t, i, n) {
  if (i) {
    let o = { passive: !0 };
    uc(n) ? o.capture = n : n !== void 0 && (o = n), s.addEventListener(e, t, o);
  } else {
    const o = n;
    s.removeEventListener(e, t, o);
  }
}
async function Bh(s, e) {
  return await Promise.all([...e.values()].map((t) => t(s)));
}
async function Sl(s, e) {
  const t = await Promise.all([...e.entries()].map(([i, n]) => n(s).then((o) => [i, o])));
  return new Map(t);
}
async function _g(s) {
  const e = Wt(s.url, s.index);
  if (!e)
    return s.fallback;
  try {
    const t = await fetch(e);
    if (t.ok) {
      const i = await t.json();
      if (Og(i))
        return i;
      Ui().error("invalid configuration data while retrieving config file");
    } else
      Ui().error(`${t.status.toString()} while retrieving config file`);
  } catch (t) {
    Ui().error(`error while retrieving config file: ${t}`);
  }
  return s.fallback;
}
function Og(s) {
  return at(s) ? s.every((e) => Rn(e) && !at(e)) : Rn(s) && !at(s);
}
function Dg(s) {
  var n, o, r, a, l;
  let e;
  const t = Gt();
  if (s instanceof HTMLCanvasElement || s.tagName.toLowerCase() === jc)
    e = s, (n = e.dataset)[Zi] ?? (n[Zi] = Gu), e.dataset[Zi] === xl && ((o = e.style).width || (o.width = Fa), (r = e.style).height || (r.height = Fa), e.style.pointerEvents = "none", e.style.setProperty("pointer-events", "none"));
  else {
    const u = s.getElementsByTagName(jc), h = u.item(eg);
    h ? (e = h, e.dataset[Zi] = Gu) : (e = t.createElement(jc), e.dataset[Zi] = xl, s.appendChild(e)), (a = e.style).width || (a.width = Fa), (l = e.style).height || (l.height = Fa), e.style.pointerEvents = "none", e.style.setProperty("pointer-events", "none");
  }
  return e;
}
function Rg(s, e) {
  const t = Gt();
  let i = e ?? t.getElementById(s);
  return i || (i = t.createElement("canvas"), i.id = s, i.dataset[Zi] = xl, t.body.append(i), i);
}
var Dt;
class Eg {
  constructor() {
    y(this, Dt);
    m(this, Dt, /* @__PURE__ */ new Map());
  }
  addEventListener(e, t) {
    this.removeEventListener(e, t);
    const i = c(this, Dt).get(e);
    c(this, Dt).set(e, i ? [...i, t] : [t]);
  }
  dispatchEvent(e, t) {
    const i = c(this, Dt).get(e);
    i == null || i.forEach((n) => {
      n(t);
    });
  }
  hasEventListener(e) {
    return !!c(this, Dt).get(e);
  }
  removeAllEventListeners(e) {
    e ? c(this, Dt).delete(e) : m(this, Dt, /* @__PURE__ */ new Map());
  }
  removeEventListener(e, t) {
    const i = c(this, Dt).get(e);
    if (!i)
      return;
    const n = i.length, o = i.indexOf(t);
    o < Ot || (n === Tr ? c(this, Dt).delete(e) : c(this, Dt).set(e, [...i.slice(Ot, o), ...i.slice(o + Tr)]));
  }
}
Dt = new WeakMap();
var kt;
(function(s) {
  s.configAdded = "configAdded", s.containerInit = "containerInit", s.particlesSetup = "particlesSetup", s.containerStarted = "containerStarted", s.containerStopped = "containerStopped", s.containerDestroyed = "containerDestroyed", s.containerPaused = "containerPaused", s.containerPlay = "containerPlay", s.containerBuilt = "containerBuilt", s.particleAdded = "particleAdded", s.particleDestroyed = "particleDestroyed", s.particleRemoved = "particleRemoved";
})(kt || (kt = {}));
var yo, Ki, zr, Lr, vo, Xs, Gs, Ji, Ys, Fr, Zs, bo, Ar, yt, hi, kl;
class Ig {
  constructor(e) {
    y(this, yt);
    d(this, "colorManagers", /* @__PURE__ */ new Map());
    d(this, "easingFunctions", /* @__PURE__ */ new Map());
    d(this, "initializers", {
      effects: /* @__PURE__ */ new Map(),
      shapes: /* @__PURE__ */ new Map(),
      updaters: /* @__PURE__ */ new Map()
    });
    d(this, "palettes", /* @__PURE__ */ new Map());
    d(this, "presets", /* @__PURE__ */ new Map());
    y(this, yo, 0);
    y(this, Ki, /* @__PURE__ */ new Set());
    y(this, zr, /* @__PURE__ */ new Map());
    y(this, Lr);
    y(this, vo, /* @__PURE__ */ new Set());
    y(this, Xs, /* @__PURE__ */ new Set());
    y(this, Gs, !1);
    y(this, Ji);
    y(this, Ys, !1);
    y(this, Fr);
    y(this, Zs, /* @__PURE__ */ new Set());
    y(this, bo, []);
    y(this, Ar);
    m(this, Lr, e);
    const t = /* @__PURE__ */ new WeakMap(), i = () => c(this, yo) > 0 ? Promise.resolve() : e.init();
    m(this, Fr, new Proxy(e, {
      get: (n, o) => {
        if (o === "init")
          return i;
        const r = Reflect.get(n, o, n);
        if (typeof r != "function")
          return r;
        let a = t.get(r);
        return a || (a = (...l) => Reflect.apply(r, n, l), t.set(r, a)), a;
      }
    }));
  }
  get configs() {
    const e = {};
    for (const [t, i] of c(this, zr))
      e[t] = i;
    return e;
  }
  get initialized() {
    return c(this, Gs);
  }
  get plugins() {
    return c(this, Ar) ?? m(this, Ar, Object.freeze([...c(this, bo)]));
  }
  addColorManager(e, t) {
    b(this, yt, hi).call(this), this.colorManagers.set(e, t);
  }
  addConfig(e) {
    b(this, yt, hi).call(this);
    const t = e.key ?? e.name ?? "default";
    c(this, zr).set(t, e), c(this, Lr).dispatchEvent(kt.configAdded, { data: { name: t, config: e } });
  }
  addEasing(e, t) {
    b(this, yt, hi).call(this), !this.easingFunctions.get(e) && this.easingFunctions.set(e, t);
  }
  addEffect(e, t) {
    b(this, yt, hi).call(this), this.initializers.effects.set(e, t);
  }
  addPalette(e, t) {
    b(this, yt, hi).call(this), this.palettes.set(e, t);
  }
  addParticleUpdater(e, t) {
    b(this, yt, hi).call(this), this.initializers.updaters.set(e, t);
  }
  addPlugin(e) {
    if (!c(this, Ys))
      throw new Error(ct(Qe.pluginRegisterAfterLoad));
    this.getPlugin(e.id) || (c(this, bo).push(e), m(this, Ar, void 0));
  }
  addPreset(e, t, i = !1) {
    b(this, yt, hi).call(this), (i || !this.getPreset(e)) && this.presets.set(e, t);
  }
  addShape(e, t) {
    b(this, yt, hi).call(this);
    for (const i of e)
      this.initializers.shapes.set(i, t);
  }
  getEasing(e) {
    return this.easingFunctions.get(e) ?? ((t) => t);
  }
  getPalette(e) {
    return this.palettes.get(e);
  }
  getPlugin(e) {
    return c(this, bo).find((t) => t.id === e);
  }
  getPreset(e) {
    return this.presets.get(e);
  }
  async init() {
    if (!c(this, Gs))
      return c(this, Ji) ? c(this, Ji) : (m(this, Ji, Promise.resolve().then(async () => {
        m(this, Ys, !0), m(this, Ki, new Set(c(this, Zs)));
        try {
          for (; c(this, Xs).size > 0 || [...c(this, Ki)].some((e) => !c(this, vo).has(e)); ) {
            for (const t of c(this, Ki))
              await b(this, yt, kl).call(this, t, c(this, vo), c(this, Ki));
            const e = [...c(this, Xs)];
            e.length && await Promise.all(e);
          }
          c(this, Zs).clear(), m(this, Gs, !0);
        } finally {
          m(this, Ys, !1), m(this, Ji, void 0);
        }
      })), c(this, Ji));
  }
  async register(...e) {
    b(this, yt, hi).call(this);
    for (const t of e)
      c(this, Ys) ? (c(this, Zs).add(t), await b(this, yt, kl).call(this, t, c(this, vo), c(this, Ki))) : c(this, Zs).add(t);
  }
}
yo = new WeakMap(), Ki = new WeakMap(), zr = new WeakMap(), Lr = new WeakMap(), vo = new WeakMap(), Xs = new WeakMap(), Gs = new WeakMap(), Ji = new WeakMap(), Ys = new WeakMap(), Fr = new WeakMap(), Zs = new WeakMap(), bo = new WeakMap(), Ar = new WeakMap(), yt = new WeakSet(), hi = function() {
  if (c(this, Gs))
    throw new Error(ct(Qe.pluginRegisterAfterLoad));
}, kl = async function(e, t, i) {
  if (t.has(e))
    return;
  t.add(e), i.add(e), Nt(this, yo)._++;
  const n = (async () => e(c(this, Fr)))();
  c(this, Xs).add(n);
  try {
    await n;
  } catch (o) {
    throw t.delete(e), o;
  } finally {
    Nt(this, yo)._--, c(this, Xs).delete(n);
  }
};
var fc, Nr, pc, xo, qr, mc, Ks, ur, Vh, $h;
class zg {
  constructor() {
    y(this, ur);
    d(this, "pluginManager", new Ig(this));
    y(this, fc, 0);
    y(this, Nr, /* @__PURE__ */ new WeakMap());
    y(this, pc, []);
    y(this, xo, new Eg());
    y(this, qr, !1);
    y(this, mc, 0);
    y(this, Ks, /* @__PURE__ */ new Map());
  }
  get items() {
    return c(this, pc);
  }
  get version() {
    return "4.6.0";
  }
  addEventListener(e, t) {
    c(this, xo).addEventListener(e, t);
  }
  checkVersion(e) {
    if (this.version !== e)
      throw new Error(ct(Qe.engineVersionMismatch, this.version, e));
  }
  dispatchEvent(e, t) {
    c(this, xo).dispatchEvent(e, t);
  }
  async init() {
    c(this, qr) || (await this.pluginManager.init(), m(this, qr, !0));
  }
  item(e) {
    const t = this.items, i = t[e];
    if (i != null && i.destroyed) {
      t.splice(e, Wc);
      return;
    }
    return i;
  }
  async load(e) {
    let t;
    typeof HTMLElement < "u" && e.element instanceof HTMLElement && (t = e.element);
    const i = e.id ?? (t ? b(this, ur, $h).call(this, t) : void 0) ?? `tsparticles${Math.floor(ue() * Ju).toString()}`, n = ++Nt(this, mc)._;
    c(this, Ks).set(i, n);
    try {
      await this.init();
      const { Container: o } = await Promise.resolve().then(() => p0), { index: r, url: a } = e, l = a ? await _g({ fallback: e.options, url: a, index: r }) : e.options;
      if (c(this, Ks).get(i) !== n)
        return;
      const u = Wt(l, r), { items: h } = this, f = h.findIndex((v) => v.id.description === i), p = new o({
        dispatchCallback: (v, x) => {
          this.dispatchEvent(v, x);
        },
        id: i,
        onDestroy: (v) => {
          if (!v)
            return;
          const x = this.items, M = x.indexOf(p);
          M >= Km && x.splice(M, Wc);
        },
        pluginManager: this.pluginManager,
        sourceOptions: u
      });
      if (f >= Qu) {
        const v = this.item(f), x = v ? jt : Oe;
        v && !v.destroyed && v.destroy(!1), h.splice(f, x, p);
      } else
        h.push(p);
      const g = typeof OffscreenCanvas < "u" && e.element instanceof OffscreenCanvas ? e.element : Dg(Rg(i, t));
      p.canvas.loadCanvas(g);
      try {
        await p.start();
      } catch (v) {
        p.destroy(!1);
        const x = h.indexOf(p);
        throw x >= Qu && h.splice(x, Wc), v;
      }
      return p.destroyed ? void 0 : p;
    } finally {
      c(this, Ks).get(i) === n && c(this, Ks).delete(i);
    }
  }
  async refresh(e = !0) {
    e && await Promise.all(this.items.map((t) => t.refresh()));
  }
  removeEventListener(e, t) {
    c(this, xo).removeEventListener(e, t);
  }
}
fc = new WeakMap(), Nr = new WeakMap(), pc = new WeakMap(), xo = new WeakMap(), qr = new WeakMap(), mc = new WeakMap(), Ks = new WeakMap(), ur = new WeakSet(), Vh = function(e) {
  let t = c(this, Nr).get(e);
  return t || (t = `tsparticles${Math.floor(ue() * Ju).toString()}_${Nt(this, fc)._++}`, c(this, Nr).set(e, t)), t;
}, $h = function(e) {
  return e.id.length ? e.id : b(this, ur, Vh).call(this, e);
};
function Lg() {
  const s = globalThis.tsParticles;
  return s != null && s.pluginManager ? s : new zg();
}
var fo;
(function(s) {
  s.circle = "circle", s.rectangle = "rectangle";
})(fo || (fo = {}));
class Uh {
  constructor(e, t, i) {
    d(this, "position");
    d(this, "type");
    this.position = {
      x: e,
      y: t
    }, this.type = i;
  }
  _resetPosition(e, t) {
    this.position.x = e, this.position.y = t;
  }
}
class je extends Uh {
  constructor(t, i, n) {
    super(t, i, fo.circle);
    d(this, "radius");
    this.radius = n;
  }
  contains(t) {
    return hg(t, this.position, this.radius);
  }
  intersects(t) {
    const i = this.position, n = t.position, o = this.radius, r = n.x - i.x, a = n.y - i.y;
    if (t instanceof je || t.type === fo.circle) {
      const l = t, u = o + l.radius;
      return u > 0 && r * r + a * a < u * u;
    } else if (t instanceof ai || t.type === fo.rectangle) {
      const l = t, { width: u, height: h } = l.size, f = Math.abs(r), p = Math.abs(a), g = f - u, v = p - h;
      return g * g + v * v <= o * o || f <= o + u && p <= o + h || f <= u || p <= h;
    }
    return !1;
  }
  reset(t, i, n) {
    return this._resetPosition(t, i), this.radius = n, this;
  }
}
class ai extends Uh {
  constructor(t, i, n, o) {
    super(t, i, fo.rectangle);
    d(this, "size");
    this.size = {
      height: o,
      width: n
    };
  }
  contains(t) {
    const i = this.size.width, n = this.size.height, o = this.position;
    return t.x >= o.x && t.x <= o.x + i && t.y >= o.y && t.y <= o.y + n;
  }
  intersects(t) {
    if (t instanceof je)
      return t.intersects(this);
    if (!(t instanceof ai))
      return !1;
    const i = this.size.width, n = this.size.height, o = this.position, r = t.position, a = t.size, l = a.width, u = a.height;
    return r.x < o.x + i && r.x + l > o.x && r.y < o.y + n && r.y + u > o.y;
  }
  reset(t, i, n, o) {
    return this._resetPosition(t, i), this.size.width = n, this.size.height = o, this;
  }
}
var oi;
(function(s) {
  s.clockwise = "clockwise", s.counterClockwise = "counter-clockwise", s.random = "random";
})(oi || (oi = {}));
var Ws;
(function(s) {
  s.auto = "auto", s.increase = "increase", s.decrease = "decrease", s.random = "random";
})(Ws || (Ws = {}));
var Pe;
(function(s) {
  s.standard = "standard", s.natural = "natural", s.vivid = "vivid", s.cinematic = "cinematic", s.dynamic = "dynamic";
})(Pe || (Pe = {}));
var ti;
(function(s) {
  s.delete = "delete", s.wait = "wait";
})(ti || (ti = {}));
var ze;
(function(s) {
  s.bounce = "bounce", s.none = "none", s.out = "out", s.destroy = "destroy", s.split = "split";
})(ze || (ze = {}));
var Tl;
(function(s) {
  s.darken = "darken", s.enlighten = "enlighten";
})(Tl || (Tl = {}));
var qn;
(function(s) {
  s.none = "none", s.max = "max", s.min = "min";
})(qn || (qn = {}));
var cd;
(function(s) {
  s.linear = "linear", s.radial = "radial", s.random = "random";
})(cd || (cd = {}));
var zi;
(function(s) {
  s.normal = "normal", s.inside = "inside", s.outside = "outside";
})(zi || (zi = {}));
var po;
(function(s) {
  s.max = "max", s.min = "min", s.random = "random";
})(po || (po = {}));
var De;
(function(s) {
  s.increasing = "increasing", s.decreasing = "decreasing";
})(De || (De = {}));
var ft;
(function(s) {
  s[s.BackgroundElement = 0] = "BackgroundElement", s[s.BackgroundDraw = 1] = "BackgroundDraw", s[s.BackgroundMask = 2] = "BackgroundMask", s[s.CanvasSetup = 3] = "CanvasSetup", s[s.PluginContent = 4] = "PluginContent", s[s.Particles = 5] = "Particles", s[s.CanvasCleanup = 6] = "CanvasCleanup", s[s.Foreground = 7] = "Foreground";
})(ft || (ft = {}));
function w(s, e, t) {
  t !== void 0 && (s[e] = t);
}
function K(s, e, t) {
  t !== void 0 && (s[e] = Nn(t));
}
function Fg(s, e, t) {
  t !== void 0 && s[e].load(t);
}
function ld(s, e, t, i) {
  if (t !== void 0) {
    const n = s;
    n[e] ?? (n[e] = i()), n[e].load(t);
  }
}
function We(s, e, t, ...i) {
  const n = s;
  n[e] ?? (n[e] = new t());
  const o = n[e];
  for (const r of i)
    o.load(r == null ? void 0 : r[e]);
}
class ve {
  load(e) {
    R(e) || this.doLoad(e);
  }
}
function Hh(s, ...e) {
  for (const t of e)
    s.load(t);
}
class yu extends ve {
  constructor() {
    super(...arguments);
    d(this, "count", 0);
    d(this, "decay", 0);
    d(this, "delay", 0);
    d(this, "enable", !1);
    d(this, "speed", 1);
    d(this, "sync", !1);
  }
  doLoad(t) {
    K(this, "count", t.count), w(this, "enable", t.enable), K(this, "speed", t.speed), K(this, "decay", t.decay), K(this, "delay", t.delay), w(this, "sync", t.sync);
  }
}
class vu extends yu {
  constructor() {
    super(...arguments);
    d(this, "mode", Ws.auto);
    d(this, "startValue", po.random);
  }
  doLoad(t) {
    super.doLoad(t), w(this, "mode", t.mode), w(this, "startValue", t.startValue);
  }
}
class Kc extends yu {
  constructor(t, i) {
    super();
    d(this, "max");
    d(this, "min");
    d(this, "offset", 0);
    d(this, "sync", !0);
    this.min = t, this.max = i;
  }
  doLoad(t) {
    super.doLoad(t), w(this, "max", t.max), w(this, "min", t.min), K(this, "offset", t.offset);
  }
}
class Ag extends ve {
  constructor() {
    super(...arguments);
    d(this, "h", new Kc(lc, zt));
    d(this, "l", new Kc(Sc, Ln));
    d(this, "s", new Kc(Fn, zn));
  }
  doLoad(t) {
    this.h.load(t.h), this.s.load(t.s), this.l.load(t.l);
  }
}
class Yt extends ve {
  constructor() {
    super(...arguments);
    d(this, "value", "");
  }
  static create(t, i) {
    const n = new Yt();
    return n.load(t), i !== void 0 && (An(i) || at(i) ? n.load({ value: i }) : n.load(i)), n;
  }
  doLoad(t) {
    R(t.value) || (this.value = t.value);
  }
}
class Ii extends Yt {
  constructor() {
    super(...arguments);
    d(this, "animation", new Ag());
  }
  static create(t, i) {
    const n = new Ii();
    return n.load(t), i !== void 0 && (An(i) || at(i) ? n.load({ value: i }) : n.load(i)), n;
  }
  doLoad(t) {
    super.doLoad(t);
    const i = t.animation;
    i !== void 0 && (i.enable === void 0 ? this.animation.load(t.animation) : this.animation.h.load(i));
  }
}
class Ng extends ve {
  constructor() {
    super();
    d(this, "color");
    d(this, "draw");
    d(this, "element");
    d(this, "image", "");
    d(this, "opacity", 1);
    d(this, "position", "");
    d(this, "repeat", "");
    d(this, "size", "");
    this.color = new Yt(), this.color.value = "";
  }
  doLoad(t) {
    t.color !== void 0 && (this.color = Yt.create(this.color, t.color)), w(this, "element", t.element), w(this, "draw", t.draw), w(this, "image", t.image), w(this, "position", t.position), w(this, "repeat", t.repeat), w(this, "size", t.size), w(this, "opacity", t.opacity);
  }
}
class qg extends ve {
  constructor() {
    super(...arguments);
    d(this, "enable", !0);
    d(this, "zIndex", 0);
  }
  doLoad(t) {
    w(this, "enable", t.enable), w(this, "zIndex", t.zIndex);
  }
}
const Bg = 400, Vg = 0, $g = (s) => String(s);
class Ug extends ve {
  constructor() {
    super(...arguments);
    d(this, "enable", !0);
    d(this, "mode", Pe.standard);
    d(this, "peakNits", Bg);
  }
  doLoad(t) {
    if (t.enable !== void 0 && !uc(t.enable))
      throw new Error(ct(Qe.hdrEnableInvalid, String(t.enable)));
    if (t.mode !== void 0 && !zh(Pe, t.mode))
      throw new Error(ct(Qe.hdrModeInvalid, Object.values(Pe).join(", "), $g(t.mode)));
    if (t.peakNits !== void 0 && (!Ds(t.peakNits) || !Number.isFinite(t.peakNits) || t.peakNits <= Vg))
      throw new Error(ct(Qe.hdrPeakNitsInvalid, String(t.peakNits)));
    w(this, "enable", t.enable), w(this, "mode", t.mode), w(this, "peakNits", t.peakNits);
  }
}
class Hg extends ve {
  constructor() {
    super(...arguments);
    d(this, "delay", 0.5);
    d(this, "enable", !0);
  }
  doLoad(t) {
    w(this, "delay", t.delay), w(this, "enable", t.enable);
  }
}
class jg extends ve {
  constructor() {
    super(...arguments);
    d(this, "close", !0);
    d(this, "options", {});
    d(this, "type", []);
  }
  doLoad(t) {
    const i = t.options;
    if (i !== void 0)
      for (const n in i) {
        const o = i[n];
        o && (this.options[n] = Lt(this.options[n] ?? {}, o));
      }
    w(this, "close", t.close), w(this, "type", t.type);
  }
}
class jh extends ve {
  constructor() {
    super(...arguments);
    d(this, "color");
    d(this, "enable", !0);
    d(this, "opacity", 1);
  }
  doLoad(t) {
    t.color !== void 0 && (this.color = Ii.create(this.color, t.color)), w(this, "enable", t.enable), K(this, "opacity", t.opacity);
  }
}
class Wg extends ve {
  constructor() {
    super(...arguments);
    d(this, "offset", 0);
    d(this, "value", 90);
  }
  doLoad(t) {
    K(this, "offset", t.offset), K(this, "value", t.value);
  }
}
class Xg extends ve {
  constructor() {
    super(...arguments);
    d(this, "mode", dc.percent);
    d(this, "radius", 0);
    d(this, "x", 50);
    d(this, "y", 50);
  }
  doLoad(t) {
    w(this, "x", t.x), w(this, "y", t.y), w(this, "mode", t.mode), w(this, "radius", t.radius);
  }
}
class Gg extends ve {
  constructor() {
    super(...arguments);
    d(this, "acceleration", 9.81);
    d(this, "enable", !1);
    d(this, "inverse", !1);
    d(this, "maxSpeed", 50);
  }
  doLoad(t) {
    K(this, "acceleration", t.acceleration), w(this, "enable", t.enable), w(this, "inverse", t.inverse), K(this, "maxSpeed", t.maxSpeed);
  }
}
class Un extends ve {
  constructor() {
    super(...arguments);
    d(this, "value", 0);
  }
  doLoad(t) {
    R(t.value) || (this.value = Nn(t.value));
  }
}
class Yg extends Un {
  constructor() {
    super(...arguments);
    d(this, "animation", new yu());
  }
  doLoad(t) {
    super.doLoad(t), Fg(this, "animation", t.animation);
  }
}
class Wh extends Yg {
  constructor() {
    super(...arguments);
    d(this, "animation", new vu());
  }
}
class Zg extends ve {
  constructor() {
    super(...arguments);
    d(this, "clamp", !0);
    d(this, "delay", new Un());
    d(this, "enable", !1);
    d(this, "generator");
    d(this, "options", {});
  }
  doLoad(t) {
    w(this, "clamp", t.clamp), this.delay.load(t.delay), w(this, "enable", t.enable), this.generator = t.generator, t.options && (this.options = Lt(this.options, t.options));
  }
}
class Kg extends ve {
  constructor() {
    super(...arguments);
    d(this, "bottom");
    d(this, "default", ze.out);
    d(this, "left");
    d(this, "right");
    d(this, "top");
  }
  doLoad(t) {
    t.default !== void 0 && (this.default = t.default), this.bottom = t.bottom ?? t.default, this.left = t.left ?? t.default, this.right = t.right ?? t.default, this.top = t.top ?? t.default;
  }
}
class Jg extends ve {
  constructor() {
    super(...arguments);
    d(this, "acceleration", 0);
    d(this, "enable", !1);
    d(this, "position");
  }
  doLoad(t) {
    K(this, "acceleration", t.acceleration), w(this, "enable", t.enable), t.position && (this.position = Lt({}, t.position));
  }
}
class Qg extends ve {
  constructor() {
    super(...arguments);
    d(this, "angle", new Wg());
    d(this, "center", new Xg());
    d(this, "decay", 0);
    d(this, "direction", Ke.none);
    d(this, "distance", {});
    d(this, "drift", 0);
    d(this, "enable", !1);
    d(this, "gravity", new Gg());
    d(this, "outModes", new Kg());
    d(this, "path", new Zg());
    d(this, "random", !1);
    d(this, "size", !1);
    d(this, "speed", 2);
    d(this, "spin", new Jg());
    d(this, "straight", !1);
    d(this, "vibrate", !1);
    d(this, "warp", !1);
  }
  doLoad(t) {
    this.angle.load(Ds(t.angle) ? { value: t.angle } : t.angle), this.center.load(t.center), K(this, "decay", t.decay), w(this, "direction", t.direction), t.distance !== void 0 && (this.distance = Ds(t.distance) ? {
      horizontal: t.distance,
      vertical: t.distance
    } : { ...t.distance }), K(this, "drift", t.drift), w(this, "enable", t.enable), this.gravity.load(t.gravity);
    const i = t.outModes;
    i !== void 0 && (Rn(i) ? this.outModes.load(i) : this.outModes.load({
      default: i
    })), this.path.load(t.path), w(this, "random", t.random), w(this, "size", t.size), K(this, "speed", t.speed), this.spin.load(t.spin), w(this, "straight", t.straight), w(this, "vibrate", t.vibrate), w(this, "warp", t.warp);
  }
}
class ey extends ve {
  constructor() {
    super(...arguments);
    d(this, "color");
    d(this, "opacity");
    d(this, "width", 0);
  }
  doLoad(t) {
    t.color !== void 0 && (this.color = Ii.create(this.color, t.color)), K(this, "width", t.width), K(this, "opacity", t.opacity);
  }
}
class Jc extends ve {
  constructor() {
    super(...arguments);
    d(this, "color");
    d(this, "fill");
    d(this, "stroke");
  }
  doLoad(t) {
    t.color !== void 0 && (this.color = Ii.create(this.color, t.color)), ld(this, "fill", t.fill, () => new jh()), ld(this, "stroke", t.stroke, () => new ey());
  }
}
class ud extends Un {
  constructor() {
    super(...arguments);
    d(this, "value", 1);
  }
}
class Xh extends ve {
  constructor() {
    super(...arguments);
    d(this, "horizontal", new ud());
    d(this, "vertical", new ud());
  }
  doLoad(t) {
    this.horizontal.load(t.horizontal), this.vertical.load(t.vertical);
  }
}
class ty extends ve {
  constructor() {
    super(...arguments);
    d(this, "enable", !1);
    d(this, "height", 1080);
    d(this, "width", 1920);
  }
  doLoad(t) {
    w(this, "enable", t.enable), w(this, "width", t.width), w(this, "height", t.height);
  }
}
class iy extends ve {
  constructor() {
    super(...arguments);
    d(this, "mode", ti.delete);
    d(this, "value", 0);
  }
  doLoad(t) {
    w(this, "mode", t.mode), w(this, "value", t.value);
  }
}
class sy extends ve {
  constructor() {
    super(...arguments);
    d(this, "density", new ty());
    d(this, "limit", new iy());
    d(this, "value", 0);
  }
  doLoad(t) {
    this.density.load(t.density), this.limit.load(t.limit), w(this, "value", t.value);
  }
}
class ny extends ve {
  constructor() {
    super(...arguments);
    d(this, "close", !0);
    d(this, "options", {});
    d(this, "type", "circle");
  }
  doLoad(t) {
    const i = t.options;
    if (i !== void 0)
      for (const n in i) {
        const o = i[n];
        o && (this.options[n] = Lt(this.options[n] ?? {}, o));
      }
    w(this, "close", t.close), w(this, "type", t.type);
  }
}
class oy extends Un {
  constructor() {
    super(...arguments);
    d(this, "opacityRate", 1);
    d(this, "sizeRate", 1);
    d(this, "velocityRate", 1);
  }
  doLoad(t) {
    super.doLoad(t), w(this, "opacityRate", t.opacityRate), w(this, "sizeRate", t.sizeRate), w(this, "velocityRate", t.velocityRate);
  }
}
var Js, wo, gc, Gh;
class ry extends ve {
  constructor(t, i) {
    super();
    y(this, gc);
    d(this, "bounce", new Xh());
    d(this, "effect", new jg());
    d(this, "groups", {});
    d(this, "move", new Qg());
    d(this, "number", new sy());
    d(this, "paint");
    d(this, "palette");
    d(this, "reduceDuplicates", !1);
    d(this, "shape", new ny());
    d(this, "zIndex", new oy());
    y(this, Js);
    y(this, wo);
    m(this, wo, t), m(this, Js, i), this.paint = new Jc(), this.paint.color = new Ii(), this.paint.color.value = "#fff", this.paint.fill = new jh(), this.paint.fill.enable = !0;
  }
  doLoad(t) {
    if (t.palette && (this.palette = t.palette, b(this, gc, Gh).call(this, this.palette)), t.groups !== void 0)
      for (const n of Object.keys(t.groups)) {
        if (!(n in t.groups))
          continue;
        const o = t.groups[n];
        o !== void 0 && (this.groups[n] = Lt(this.groups[n] ?? {}, o));
      }
    t.reduceDuplicates !== void 0 && (this.reduceDuplicates = t.reduceDuplicates), this.bounce.load(t.bounce), this.effect.load(t.effect), this.move.load(t.move), this.number.load(t.number);
    const i = t.paint;
    if (i && (at(i) ? this.paint = Jt(i, (n) => {
      const o = new Jc();
      return o.load(n), o;
    }) : at(this.paint) ? (this.paint = new Jc(), this.paint.load(i)) : this.paint.load(i)), this.shape.load(t.shape), this.zIndex.load(t.zIndex), c(this, Js)) {
      for (const o of c(this, wo).plugins)
        o.loadParticlesOptions && o.loadParticlesOptions(c(this, Js), this, t);
      const n = c(this, Js).particleUpdaters;
      for (const o of n)
        o.loadOptions && o.loadOptions(this, t);
    }
  }
}
Js = new WeakMap(), wo = new WeakMap(), gc = new WeakSet(), Gh = function(t) {
  const i = c(this, wo).getPalette(t);
  if (!i)
    return;
  const n = i.colors, o = 0, r = 1, a = 0, l = {}, u = at(n) ? n : [n], h = u.flatMap((p) => {
    const g = p.fill, v = p.stroke, x = g ? {
      color: {
        value: g.value
      },
      enable: g.enable,
      opacity: g.opacity
    } : void 0;
    return v ? [
      {
        fill: x,
        stroke: {
          color: {
            value: v.value
          },
          opacity: v.opacity,
          width: v.width || o
        }
      }
    ] : [
      {
        fill: x
      }
    ];
  }), f = h.length > r ? h : h[a] ?? l;
  this.load({
    paint: f,
    blend: {
      enable: !0,
      mode: i.blendMode
    }
  });
};
function hc(s, e, ...t) {
  const i = new ry(s, e);
  return Hh(i, ...t), i;
}
var Mo, Qi, dr, Yh, Zh;
class ay extends ve {
  constructor(t, i) {
    super();
    y(this, dr);
    d(this, "autoPlay", !0);
    d(this, "background");
    d(this, "clear", !0);
    d(this, "defaultThemes", {});
    d(this, "delay", 0);
    d(this, "detectRetina", !0);
    d(this, "duration", 0);
    d(this, "fpsLimit", 120);
    d(this, "fullScreen");
    d(this, "hdr");
    d(this, "key");
    d(this, "name");
    d(this, "palette");
    d(this, "particles");
    d(this, "pauseOnBlur", !0);
    d(this, "pauseOnOutsideViewport", !0);
    d(this, "preset");
    d(this, "resize");
    d(this, "smooth", !1);
    d(this, "style", {});
    d(this, "zLayers", 100);
    y(this, Mo);
    y(this, Qi);
    m(this, Qi, t), m(this, Mo, i), this.background = new Ng(), this.fullScreen = new qg(), this.hdr = new Ug(), this.particles = hc(c(this, Qi), c(this, Mo)), this.resize = new Hg();
  }
  doLoad(t) {
    t.preset !== void 0 && (this.preset = t.preset, Jt(this.preset, (o) => {
      b(this, dr, Zh).call(this, o);
    })), t.palette !== void 0 && (this.palette = t.palette, b(this, dr, Yh).call(this, this.palette)), w(this, "autoPlay", t.autoPlay), w(this, "clear", t.clear), w(this, "key", t.key), w(this, "name", t.name), K(this, "delay", t.delay), w(this, "detectRetina", t.detectRetina), K(this, "duration", t.duration), w(this, "fpsLimit", t.fpsLimit);
    const i = t.hdr;
    uc(i) ? (this.hdr.enable = i, this.hdr.mode = Pe.standard, this.hdr.peakNits = 400) : this.hdr.load(i), w(this, "pauseOnBlur", t.pauseOnBlur), w(this, "pauseOnOutsideViewport", t.pauseOnOutsideViewport), w(this, "zLayers", t.zLayers), this.background.load(t.background);
    const n = t.fullScreen;
    uc(n) ? this.fullScreen.enable = n : this.fullScreen.load(n), this.particles.load(t.particles), this.resize.load(t.resize), this.style = Lt(this.style, t.style), w(this, "smooth", t.smooth), c(this, Qi).plugins.forEach((o) => {
      o.loadOptions(c(this, Mo), this, t);
    });
  }
}
Mo = new WeakMap(), Qi = new WeakMap(), dr = new WeakSet(), Yh = function(t) {
  const i = c(this, Qi).getPalette(t);
  i && this.load({
    background: {
      color: i.background
    },
    blend: {
      enable: !0,
      mode: i.blendMode
    },
    particles: {
      palette: t
    }
  });
}, Zh = function(t) {
  this.load(c(this, Qi).getPreset(t));
};
const Ba = /* @__PURE__ */ new Map(), cy = 2e3, ly = 2, uy = 2, dy = 4, hy = 4, fy = 203, py = 2.51, my = 0.03, gy = 2.43, yy = 0.59, vy = 0.14, Yn = 1.15, Zn = 1.05, by = 1.05, xy = 0.95, Qc = 1.1, Kh = 0.2126, Jh = 0.7152, Qh = 0.0722, wy = 2, el = 3, My = 0.04045, Py = 12.92, ef = 0.055, tf = 1.055, sf = 2.4, Cy = 31308e-7, Sy = 12.92;
function nf(s, e) {
  let t = Ba.get(s);
  return t || (t = e(), Ba.size > cy && Ba.clear(), Ba.set(s, t)), t;
}
function dd(s) {
  return Z(s * (py * s + my) / (s * (gy * s + yy) + vy), Oe, jt);
}
function Kn(s) {
  return s <= My ? s / Py : Math.pow((s + ef) / tf, sf);
}
function tl(s) {
  return s <= Cy ? s * Sy : tf * Math.pow(s, jt / sf) - ef;
}
function ky(s, e, t, i, n) {
  switch (i) {
    case Pe.vivid: {
      const o = (s + e + t) / el;
      return {
        b: Z(Z(o + (t - o) * Yn, Oe, n) * Zn, Oe, n),
        g: Z(Z(o + (e - o) * Yn, Oe, n) * Zn, Oe, n),
        r: Z(Z(o + (s - o) * Yn, Oe, n) * Zn, Oe, n)
      };
    }
    case Pe.cinematic: {
      const o = s * by, r = t * xy, a = (o + e + r) / el;
      return {
        b: Z(a + (r - a) * Qc, Oe, n),
        g: Z(a + (e - a) * Qc, Oe, n),
        r: Z(a + (o - a) * Qc, Oe, n)
      };
    }
    case Pe.dynamic: {
      const o = Kh * s + Jh * e + Qh * t, r = Math.min(jt, o * wy), a = jt - r, l = (s + e + t) / el, u = Z(l + (s - l) * Yn, Oe, n) * Zn, h = Z(l + (e - l) * Yn, Oe, n) * Zn, f = Z(l + (t - l) * Yn, Oe, n) * Zn;
      return {
        b: Z(t * a + f * r, Oe, n),
        g: Z(e * a + h * r, Oe, n),
        r: Z(s * a + u * r, Oe, n)
      };
    }
    case Pe.standard:
      return { b: t, g: e, r: s };
    case Pe.natural:
    default:
      return { b: t, g: e, r: s };
  }
}
function Ty(s, e) {
  if (e) {
    for (const t of s.colorManagers.values())
      if (t.accepts(e))
        return t.parseString(e);
  }
}
function Bn(s, e, t, i = !0) {
  if (!e)
    return;
  const n = An(e) ? { value: e } : e;
  if (An(n.value))
    return of(s, n.value, t, i);
  if (at(n.value)) {
    const o = Tc(n.value, t, i);
    return o ? Bn(s, {
      value: o
    }) : void 0;
  }
  for (const o of s.colorManagers.values()) {
    const r = o.handleRangeColor(n);
    if (r)
      return r;
  }
}
function of(s, e, t, i = !0) {
  if (!e)
    return;
  const n = An(e) ? { value: e } : e;
  if (An(n.value))
    return n.value === ar ? af() : _y(s, n.value);
  if (at(n.value)) {
    const o = Tc(n.value, t, i);
    return o ? of(s, {
      value: o
    }) : void 0;
  }
  for (const o of s.colorManagers.values()) {
    const r = o.handleColor(n);
    if (r)
      return r;
  }
}
function Rr(s, e, t, i = !0) {
  const n = Bn(s, e, t, i);
  return n ? rf(n) : void 0;
}
function rf(s) {
  const e = s.r / ae, t = s.g / ae, i = s.b / ae, n = Math.max(e, t, i), o = Math.min(e, t, i), r = {
    h: lc,
    l: (n + o) * z,
    s: Fn
  };
  return n !== o && (r.s = r.l < z ? (n - o) / (n + o) : (n - o) / (X - n - o), e === n ? r.h = (t - i) / (n - o) : t === n ? r.h = X + (i - e) / (n - o) : r.h = X * X + (e - t) / (n - o)), r.l *= Ln, r.s *= zn, r.h *= Xm, r.h < lc && (r.h += zt), r.h >= zt && (r.h -= zt), r;
}
function _y(s, e) {
  return Ty(s, e);
}
function mo(s, e, t) {
  if (t < 0 && t++, t > 1 && t--, t * Gc < 1)
    return s + (e - s) * Gc * t;
  if (t * X < 1)
    return e;
  if (t * Or < 1 * X) {
    const o = X / Or;
    return s + (e - s) * (o - t) * Gc;
  }
  return s;
}
function cr(s) {
  const e = (s.h % zt + zt) % zt, t = Math.max(Fn, Math.min(zn, s.s)), i = Math.max(Sc, Math.min(Ln, s.l)), n = e / zt, o = t / zn, r = i / Ln;
  if (t === Fn) {
    const g = Math.round(r * ae);
    return { r: g, g, b: g };
  }
  const a = r < z ? r * (Rh + o) : r + o - r * o, l = X * r - a, u = Eh / Or, h = Math.min(ae, ae * mo(l, a, n + u)), f = Math.min(ae, ae * mo(l, a, n)), p = Math.min(ae, ae * mo(l, a, n - u));
  return { r: Math.round(h), g: Math.round(f), b: Math.round(p) };
}
function _l(s) {
  const e = (s.h % zt + zt) % zt, t = Math.max(Fn, Math.min(zn, s.s)), i = Math.max(Sc, Math.min(Ln, s.l)), n = e / zt, o = t / zn, r = i / Ln;
  if (t === Fn) {
    const g = r * ae;
    return { r: g, g, b: g };
  }
  const a = r < z ? r * (Rh + o) : r + o - r * o, l = X * r - a, u = Eh / Or, h = Math.min(ae, ae * mo(l, a, n + u)), f = Math.min(ae, ae * mo(l, a, n)), p = Math.min(ae, ae * mo(l, a, n - u));
  return { r: h, g: f, b: p };
}
function Oy(s) {
  const e = cr(s);
  return {
    a: s.a,
    b: e.b,
    g: e.g,
    r: e.r
  };
}
function af(s, e) {
  const t = ng, i = ae + fe, n = () => Math.floor(Fh(t, i));
  return {
    b: n(),
    g: n(),
    r: n()
  };
}
function Ta(s, e, t, i, n) {
  const o = e ? dy : ly, r = t ?? Ri, a = e ? `rgb-${s.r.toFixed(o)}-${s.g.toFixed(o)}-${s.b.toFixed(o)}-hdr-${r.toString()}-${(i ?? mu).toString()}-${n ?? Pe.standard}` : `rgb-${s.r.toFixed(o)}-${s.g.toFixed(o)}-${s.b.toFixed(o)}-sdr-${r.toString()}`;
  return nf(a, () => e ? Dy(s, t, i, n) : Iy(s, t));
}
function Dy(s, e, t = mu, i = Pe.standard) {
  const n = t / fy, o = 0.18, r = Ry(s, n, o, i);
  return `color(display-p3 ${r.r.toString()} ${r.g.toString()} ${r.b.toString()} / ${(e ?? Ri).toString()})`;
}
function Ry(s, e, t, i) {
  const n = s.r / ae, o = s.g / ae, r = s.b / ae;
  if (i !== Pe.natural && i !== Pe.vivid && i !== Pe.cinematic && i !== Pe.dynamic)
    return { b: r, g: o, r: n };
  const a = Math.max(jt, e), l = Kh * n + Jh * o + Qh * r, u = Ey(l, e, t), h = l > Oe ? u / l : jt;
  return ky(Z(n * h, Oe, a), Z(o * h, Oe, a), Z(r * h, Oe, a), i, a);
}
function Ey(s, e, t) {
  if (s <= t)
    return dd(s);
  const i = s + (s - t) * (e - jt);
  return dd(i);
}
function Iy(s, e) {
  return `rgba(${s.r.toString()}, ${s.g.toString()}, ${s.b.toString()}, ${(e ?? Ri).toString()})`;
}
function Er(s, e, t, i, n) {
  const o = e ? hy : uy, r = t ?? Ri, a = e ? `hsl-${s.h.toFixed(o)}-${s.s.toFixed(o)}-${s.l.toFixed(o)}-hdr-${r.toString()}-${(i ?? mu).toString()}-${n ?? Pe.standard}` : `hsl-${s.h.toFixed(o)}-${s.s.toFixed(o)}-${s.l.toFixed(o)}-sdr-${r.toString()}`;
  return nf(a, () => e ? Ta(_l(s), !0, t, i, n) : `hsla(${s.h.toString()}, ${s.s.toString()}%, ${s.l.toString()}%, ${r.toString()})`);
}
function bu(s, e, t, i, n) {
  let o = s, r = e;
  if ("r" in o || (o = n ? _l(s) : cr(s)), "r" in r || (r = n ? _l(e) : cr(e)), n) {
    const a = {
      b: Kn(o.b / ae),
      g: Kn(o.g / ae),
      r: Kn(o.r / ae)
    }, l = {
      b: Kn(r.b / ae),
      g: Kn(r.g / ae),
      r: Kn(r.r / ae)
    }, u = t + i;
    return {
      b: tl((a.b * t + l.b * i) / u) * ae,
      g: tl((a.g * t + l.g * i) / u) * ae,
      r: tl((a.r * t + l.r * i) / u) * ae
    };
  }
  return {
    b: Yc(o.b, r.b, t, i),
    g: Yc(o.g, r.g, t, i),
    r: Yc(o.r, r.r, t, i)
  };
}
function xu(s, e, t, i) {
  if (t === ar)
    return af();
  if (t === Ka) {
    const n = s.getFillColor() ?? s.getStrokeColor(), o = (e == null ? void 0 : e.getFillColor()) ?? (e == null ? void 0 : e.getStrokeColor());
    if (n && o && e)
      return bu(n, o, s.getRadius(), e.getRadius(), i);
    {
      const r = n ?? o;
      if (r)
        return cr(r);
    }
  } else
    return t;
}
function cf(s, e, t, i) {
  const n = An(e) ? e : e.value;
  return n === ar ? i ? Bn(s, {
    value: n
  }) : t ? ar : Ka : n === Ka ? Ka : Bn(s, {
    value: n
  });
}
function hd(s) {
  return s === void 0 ? void 0 : {
    h: s.h.value,
    s: s.s.value,
    l: s.l.value
  };
}
function fd(s, e, t) {
  const i = {
    h: {
      enable: !1,
      value: s.h,
      min: lc,
      max: zt
    },
    s: {
      enable: !1,
      value: s.s,
      min: Fn,
      max: zn
    },
    l: {
      enable: !1,
      value: s.l,
      min: Sc,
      max: Ln
    }
  };
  return e && (il(i.h, e.h, t), il(i.s, e.s, t), il(i.l, e.l, t)), i;
}
function il(s, e, t) {
  s.enable = e.enable, s.min = e.min, s.max = e.max, s.enable ? (s.velocity = T(e.speed) / ks * t, s.decay = Dh - T(e.decay), s.status = De.increasing, s.loops = rg, s.maxLoops = T(e.count), s.time = ag, s.delayTime = T(e.delay) * He, e.sync || (s.velocity *= ue(), s.value *= ue()), s.initialValue = s.value, s.offset = Nn(e.offset)) : s.velocity = og;
}
function sl(s, e, t, i) {
  if (!s.enable || (s.maxLoops ?? 0) > 0 && (s.loops ?? 0) > (s.maxLoops ?? 0) || (s.time ?? (s.time = 0), (s.delayTime ?? 0) > 0 && s.time < (s.delayTime ?? 0) && (s.time += t.value), (s.delayTime ?? 0) > 0 && s.time < (s.delayTime ?? 0)))
    return;
  const h = s.offset ? Ei(s.offset) : 0, f = (s.velocity ?? 0) * t.factor + h * 3.6, p = s.decay ?? 1, g = s.max, v = s.min;
  !e || s.status === De.increasing ? (s.value += f, s.value > g && (s.loops ?? (s.loops = 0), s.loops++, e ? s.status = De.decreasing : s.value -= g)) : (s.value -= f, s.value < v && (s.loops ?? (s.loops = 0), s.loops++, s.status = De.increasing)), s.velocity && p !== 1 && (s.velocity *= p), s.value = Z(s.value, v, g);
}
function pd(s, e, t) {
  if (!s)
    return;
  const { h: i, s: n, l: o } = s;
  sl(i, !1, e), sl(n, !0, e), sl(o, !0, e);
}
function zy(s, e, t) {
  return {
    h: s.h,
    s: s.s,
    l: s.l + (e === Tl.darken ? -id : id) * t
  };
}
const md = Lg();
class gd {
  constructor() {
    d(this, "enable", !1);
    d(this, "mode", "destination-out");
  }
  load(e) {
    R(e) || (w(this, "mode", e.mode), w(this, "enable", e.enable));
  }
}
function nl(s) {
  if (!s || typeof s != "object" || !("blend" in s))
    return !1;
  const e = s.blend;
  return !!e && typeof e == "object" && "enable" in e && !!e.enable;
}
class Ly {
  constructor() {
    d(this, "id", "blend");
  }
  async getPlugin(e) {
    const { BlendPluginInstance: t } = await Promise.resolve().then(() => g0);
    return new t(e);
  }
  loadOptions(e, t, i) {
    if (!this.needsPlugin(t) && !this.needsPlugin(i))
      return;
    let n = t.blend;
    n != null && n.load || (t.blend = n = new gd()), n.load(i == null ? void 0 : i.blend);
  }
  loadParticlesOptions(e, t, i) {
    t.blend ?? (t.blend = new gd()), t.blend.load(i == null ? void 0 : i.blend);
  }
  needsPlugin(e) {
    var n, o, r, a;
    if ((n = e == null ? void 0 : e.blend) != null && n.enable || (r = (o = e == null ? void 0 : e.particles) == null ? void 0 : o.blend) != null && r.enable || Object.values(((a = e == null ? void 0 : e.particles) == null ? void 0 : a.groups) ?? {}).some(nl))
      return !0;
    const t = e == null ? void 0 : e.emitters;
    let i = [];
    return Array.isArray(t) ? i = t : t && (i = [t]), i.some((l) => {
      if (!l || typeof l != "object" || !("particles" in l))
        return !1;
      const u = l.particles;
      return Array.isArray(u) ? u.some(nl) : nl(u);
    });
  }
}
async function Fy(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addPlugin(new Ly());
  });
}
const Ay = 0;
function Ny(s) {
  const { context: e, particle: t, radius: i } = s;
  t.circleRange ?? (t.circleRange = { min: Ay, max: Ts });
  const n = t.circleRange;
  e.arc(q.x, q.y, i, n.min, n.max, !1);
}
const qy = 12, By = 360, yd = 0;
class Vy {
  draw(e) {
    Ny(e);
  }
  getSidesCount() {
    return qy;
  }
  particleInit(e, t) {
    const i = t.shapeData, n = (i == null ? void 0 : i.angle) ?? {
      max: By,
      min: yd
    };
    t.circleRange = Rn(n) ? { min: En(n.min), max: En(n.max) } : {
      min: yd,
      max: En(n)
    };
  }
}
async function $y(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["circle"], () => Promise.resolve(new Vy()));
  });
}
var $s;
(function(s) {
  s[s.r = 1] = "r", s[s.g = 2] = "g", s[s.b = 3] = "b", s[s.a = 4] = "a";
})($s || ($s = {}));
const Uy = /^#?([a-f\d])([a-f\d])([a-f\d])([a-f\d])?$/i, Hy = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})?$/i, Va = 16, jy = 255;
var Po, Ja;
class Wy {
  constructor() {
    y(this, Po);
  }
  accepts(e) {
    return e.startsWith("#");
  }
  handleColor(e) {
    return b(this, Po, Ja).call(this, e.value);
  }
  handleRangeColor(e) {
    return b(this, Po, Ja).call(this, e.value);
  }
  parseString(e) {
    return b(this, Po, Ja).call(this, e);
  }
}
Po = new WeakSet(), Ja = function(e) {
  if (typeof e != "string" || !this.accepts(e))
    return;
  const t = e.replace(Uy, (n, o, r, a, l) => o + o + r + r + a + a + (l === void 0 ? "" : l + l)), i = Hy.exec(t);
  return i ? {
    a: i[$s.a] ? Number.parseInt(i[$s.a], Va) / jy : Pa,
    b: Number.parseInt(i[$s.b] ?? "0", Va),
    g: Number.parseInt(i[$s.g] ?? "0", Va),
    r: Number.parseInt(i[$s.r] ?? "0", Va)
  } : void 0;
};
async function Xy(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addColorManager("hex", new Wy());
  });
}
var ro;
(function(s) {
  s[s.h = 1] = "h", s[s.s = 2] = "s", s[s.l = 3] = "l", s[s.a = 5] = "a";
})(ro || (ro = {}));
const Gy = /hsla?\(\s*(\d+)\s*[\s,]\s*(\d+)%\s*[\s,]\s*(\d+)%\s*([\s,]\s*(0|1|0?\.\d+|(\d{1,3})%)\s*)?\)/i;
class Yy {
  accepts(e) {
    return e.startsWith("hsl");
  }
  handleColor(e) {
    const t = e.value, i = t.hsl ?? e.value;
    if (!(!("h" in i) || !("s" in i) || !("l" in i)))
      return cr(i);
  }
  handleRangeColor(e) {
    const t = e.value, i = t.hsl ?? e.value;
    if (!(!("h" in i) || !("s" in i) || !("l" in i)))
      return cr({
        h: T(i.h),
        l: T(i.l),
        s: T(i.s)
      });
  }
  parseString(e) {
    if (!this.accepts(e))
      return;
    const t = Gy.exec(e), i = 4, n = 10;
    return t ? Oy({
      a: t.length > i ? Nh(t[ro.a]) : Pa,
      h: Number.parseInt(t[ro.h] ?? "0", n),
      l: Number.parseInt(t[ro.l] ?? "0", n),
      s: Number.parseInt(t[ro.s] ?? "0", n)
    }) : void 0;
  }
}
async function Zy(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addColorManager("hsl", new Yy());
  });
}
var Br;
class Ky {
  constructor(e) {
    d(this, "id", "move");
    y(this, Br);
    m(this, Br, e);
  }
  async getPlugin(e) {
    const { MovePluginInstance: t } = await Promise.resolve().then(() => T0);
    return new t(c(this, Br), e);
  }
  loadOptions() {
  }
  needsPlugin() {
    return !0;
  }
}
Br = new WeakMap();
async function Jy(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var n;
    const t = e, i = t.pluginManager;
    (n = i.initializers).pathGenerators ?? (n.pathGenerators = /* @__PURE__ */ new Map()), i.addPathGenerator = (o, r) => {
      var a;
      i.initialized || ((a = i.initializers).pathGenerators ?? (a.pathGenerators = /* @__PURE__ */ new Map()), i.initializers.pathGenerators.set(o, r));
    }, e.pluginManager.addPlugin(new Ky(e.pluginManager));
  });
}
function Qy(s, e, t, i, n) {
  switch (e) {
    case qn.max:
      t >= n && s.destroy();
      break;
    case qn.min:
      t <= i && s.destroy();
      break;
  }
}
function lf(s, e) {
  const t = s.value, i = s.animation, n = {
    delayTime: T(i.delay) * He,
    enable: i.enable,
    value: T(s.value) * e,
    max: kc(t) * e,
    min: gu(t) * e,
    loops: 0,
    maxLoops: T(i.count),
    time: 0
  }, o = 1;
  if (i.enable) {
    switch (n.decay = o - T(i.decay), i.mode) {
      case Ws.increase:
        n.status = De.increasing;
        break;
      case Ws.decrease:
        n.status = De.decreasing;
        break;
      case Ws.random:
        n.status = ue() >= z ? De.increasing : De.decreasing;
        break;
    }
    const r = i.mode === Ws.auto;
    switch (i.startValue) {
      case po.min:
        n.value = n.min, r && (n.status = De.increasing);
        break;
      case po.max:
        n.value = n.max, r && (n.status = De.decreasing);
        break;
      case po.random:
      default:
        n.value = Ei(n), r && (n.status = ue() >= z ? De.increasing : De.decreasing);
        break;
    }
  }
  return n.initialValue = n.value, n;
}
function wu(s, e, t, i, n) {
  if (s.destroyed || !e.enable || (e.maxLoops ?? 0) > 0 && (e.loops ?? 0) > (e.maxLoops ?? 0))
    return;
  const h = (e.velocity ?? 0) * n.factor, f = e.min, p = e.max, g = e.decay ?? 1;
  e.time ?? (e.time = 0);
  const v = e.delayTime ?? 0;
  if (!(v > 0 && e.time < v && (e.time += n.value, e.time < v))) {
    switch (e.status) {
      case De.increasing:
        e.value += h;
        break;
      case De.decreasing:
        e.value -= h;
        break;
    }
    switch (e.velocity && g !== 1 && (e.velocity *= g), e.status) {
      case De.increasing:
        e.value >= p && (t ? e.status = De.decreasing : e.value -= p, e.loops ?? (e.loops = 0), e.loops++);
        break;
      case De.decreasing:
        e.value <= f && (t ? e.status = De.increasing : e.value += p, e.loops ?? (e.loops = 0), e.loops++);
        break;
    }
    Qy(s, i, e.value, f, p), s.destroyed || (e.value = Z(e.value, f, p));
  }
}
class ev extends vu {
  constructor() {
    super(...arguments);
    d(this, "destroy", qn.none);
  }
  load(t) {
    super.load(t), !R(t) && w(this, "destroy", t.destroy);
  }
}
class tv extends Wh {
  constructor() {
    super(...arguments);
    d(this, "animation", new ev());
    d(this, "value", 1);
  }
  load(t) {
    if (R(t))
      return;
    super.load(t);
    const i = t.animation;
    i !== void 0 && this.animation.load(i);
  }
}
var Vr;
class iv {
  constructor(e) {
    y(this, Vr);
    m(this, Vr, e);
  }
  init(e) {
    const t = e.options.opacity, i = 1;
    if (!t)
      return;
    e.opacity = lf(t, i);
    const n = t.animation;
    n.enable && (e.opacity.velocity = T(n.speed) / ks * c(this, Vr).retina.reduceFactor, n.sync || (e.opacity.velocity *= ue()));
  }
  isEnabled(e) {
    return !e.destroyed && !e.spawning && !!e.opacity && e.opacity.enable && ((e.opacity.maxLoops ?? 0) <= 0 || (e.opacity.maxLoops ?? 0) > 0 && (e.opacity.loops ?? 0) < (e.opacity.maxLoops ?? 0));
  }
  loadOptions(e, ...t) {
    We(e, "opacity", tv, ...t);
  }
  reset(e) {
    e.opacity && (e.opacity.time = 0, e.opacity.loops = 0);
  }
  update(e, t) {
    !this.isEnabled(e) || !e.opacity || !e.options.opacity || wu(e, e.opacity, !0, e.options.opacity.animation.destroy, t);
  }
}
Vr = new WeakMap();
async function sv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("opacity", (t) => Promise.resolve(new iv(t)));
  });
}
const nv = 0, vd = {
  [pe.left]: {
    axis: "x",
    canvas: "width",
    bounce: "horizontal",
    negativeEdge: "right",
    positiveEdge: "left",
    negative: !0
  },
  [pe.right]: {
    axis: "x",
    canvas: "width",
    bounce: "horizontal",
    negativeEdge: "right",
    positiveEdge: "left",
    negative: !1
  },
  [pe.top]: {
    axis: "y",
    canvas: "height",
    bounce: "vertical",
    negativeEdge: "bottom",
    positiveEdge: "top",
    negative: !0
  },
  [pe.bottom]: {
    axis: "y",
    canvas: "height",
    bounce: "vertical",
    negativeEdge: "bottom",
    positiveEdge: "top",
    negative: !1
  }
};
function ov(s) {
  if (s.outMode !== ze.bounce && s.outMode !== ze.split || !(s.direction in vd))
    return;
  const e = vd[s.direction], t = s.bounds, i = s.canvasSize[e.canvas], n = s.particle.position, o = s.particle.velocity[e.axis];
  if (e.negative && t[e.negativeEdge] < nv ? n[e.axis] = s.size + s.offset[e.axis] : !e.negative && t[e.positiveEdge] > i && (n[e.axis] = i - s.size - s.offset[e.axis]), s.outOfCanvas && (e.negative && o < Ce || !e.negative && o > Ce))
    s.particle.velocity[e.axis] *= -T(s.particle.options.bounce[e.bounce].value);
  else
    return;
  const r = s.offset[e.axis] + s.size;
  n[e.axis] = e.negative ? r : i - r, s.outMode === ze.split && s.particle.destroy();
}
var $r, Ur;
class rv {
  constructor(e) {
    d(this, "modes");
    y(this, $r);
    y(this, Ur);
    m(this, $r, e), this.modes = [
      ze.bounce,
      ze.split
    ], m(this, Ur, e.plugins.filter((t) => !!t.particleBounce));
  }
  update(e, t, i, n) {
    var f;
    if (!this.modes.includes(n))
      return;
    for (const p of c(this, Ur))
      if ((f = p.particleBounce) != null && f.call(p, e, i, t))
        return;
    const o = e.getPosition(), r = e.offset, a = e.getRadius(), l = ka(o, a), u = c(this, $r).canvas.size, h = !e.isInsideCanvasForOutMode(n, t);
    ov({ particle: e, outMode: n, direction: t, bounds: l, canvasSize: u, offset: r, outOfCanvas: h, size: a });
  }
}
$r = new WeakMap(), Ur = new WeakMap();
class av {
  constructor(e) {
    d(this, "modes");
    this.modes = [ze.destroy];
  }
  update(e, t, i, n) {
    if (this.modes.includes(n)) {
      switch (e.outType) {
        case zi.normal:
        case zi.outside:
          if (e.isInsideCanvasForOutMode(n, t))
            return;
          break;
        case zi.inside: {
          const o = e.position.x - e.moveCenter.x, r = e.position.y - e.moveCenter.y, { x: a, y: l } = e.velocity;
          if (a < Ce && o > e.moveCenter.radius || l < Ce && r > e.moveCenter.radius || a >= Ce && o < -e.moveCenter.radius || l >= Ce && r < -e.moveCenter.radius)
            return;
          break;
        }
      }
      e.destroy(!0);
    }
  }
}
var Hr;
class cv {
  constructor(e) {
    d(this, "modes");
    y(this, Hr);
    m(this, Hr, e), this.modes = [ze.none];
  }
  update(e, t, i, n) {
    if (!this.modes.includes(n) || ((e.options.move.distance.horizontal && (t === pe.left || t === pe.right)) ?? (e.options.move.distance.vertical && (t === pe.top || t === pe.bottom))))
      return;
    const o = e.options.move.gravity, r = c(this, Hr), a = r.canvas.size, l = e.getRadius();
    if (o.enable) {
      const u = e.position;
      (!o.inverse && u.y > a.height + l && t === pe.bottom || o.inverse && u.y < -l && t === pe.top) && e.destroy();
    } else {
      if (e.velocity.y > Ce && e.position.y <= a.height + l || e.velocity.y < Ce && e.position.y >= -l || e.velocity.x > Ce && e.position.x <= a.width + l || e.velocity.x < Ce && e.position.x >= -l)
        return;
      Mg(e.position, r.canvas.size, q, l, t) || e.destroy();
    }
  }
}
Hr = new WeakMap();
const Jn = rt.origin;
var jr, Es, uf, df, hf;
class lv {
  constructor(e) {
    y(this, Es);
    d(this, "modes");
    y(this, jr);
    m(this, jr, e), this.modes = [ze.out];
  }
  update(e, t, i, n) {
    if (!this.modes.includes(n))
      return;
    const o = c(this, jr);
    if (e.outType === zi.inside)
      b(this, Es, uf).call(this, e, o);
    else {
      if (e.isInsideCanvasForOutMode(n, t))
        return;
      e.outType === zi.outside ? b(this, Es, hf).call(this, e) : b(this, Es, df).call(this, e, o, t);
    }
  }
}
jr = new WeakMap(), Es = new WeakSet(), uf = function(e, t) {
  const { x: i, y: n } = e.velocity;
  Jn.setTo(q), Jn.length = e.moveCenter.radius, Jn.angle = e.velocity.angle + Math.PI, Jn.addTo(e.moveCenter);
  const o = e.position.x - Jn.x, r = e.position.y - Jn.y;
  if (i <= Ce && o >= Na || n <= Ce && r >= Na || i >= Ce && o <= Na || n >= Ce && r <= Na)
    return;
  e.position.x = Math.floor(Ei({
    min: 0,
    max: t.canvas.size.width
  })), e.position.y = Math.floor(Ei({
    min: 0,
    max: t.canvas.size.height
  }));
  const a = e.position.x - e.moveCenter.x, l = e.position.y - e.moveCenter.y;
  e.direction = Math.atan2(-l, -a), e.velocity.angle = e.direction, e.justWarped = !0;
}, df = function(e, t, i) {
  const n = e.options.move.warp, o = t.canvas.size, r = e.getRadius(), a = {
    bottom: o.height + r + e.offset.y,
    left: -r - e.offset.x,
    right: o.width + r + e.offset.x,
    top: -r - e.offset.y
  }, l = ka(e.position, r);
  i === pe.right && l.left > o.width + e.offset.x ? (e.position.x = a.left, e.initialPosition.x = e.position.x, n || (e.position.y = ue() * o.height, e.initialPosition.y = e.position.y), e.justWarped = !0) : i === pe.left && l.right < -e.offset.x && (e.position.x = a.right, e.initialPosition.x = e.position.x, n || (e.position.y = ue() * o.height, e.initialPosition.y = e.position.y), e.justWarped = !0), i === pe.bottom && l.top > o.height + e.offset.y ? (n || (e.position.x = ue() * o.width, e.initialPosition.x = e.position.x), e.position.y = a.top, e.initialPosition.y = e.position.y, e.justWarped = !0) : i === pe.top && l.bottom < -e.offset.y && (n || (e.position.x = ue() * o.width, e.initialPosition.x = e.position.x), e.position.y = a.bottom, e.initialPosition.y = e.position.y, e.justWarped = !0);
}, hf = function(e) {
  e.position.x = Math.floor(Ei({
    min: -e.moveCenter.radius,
    max: e.moveCenter.radius
  })) + e.moveCenter.x, e.position.y = Math.floor(Ei({
    min: -e.moveCenter.radius,
    max: e.moveCenter.radius
  })) + e.moveCenter.y;
  const t = e.position.x - e.moveCenter.x, i = e.position.y - e.moveCenter.y;
  e.moveCenter.radius && (e.direction = Math.atan2(i, t), e.velocity.angle = e.direction), e.justWarped = !0;
};
const uv = (s, e) => s.default === e || s.bottom === e || s.left === e || s.right === e || s.top === e;
var Wr, Xt, Mr, Pr;
class dv {
  constructor(e) {
    y(this, Xt);
    d(this, "updaters");
    y(this, Wr);
    m(this, Wr, e), this.updaters = /* @__PURE__ */ new Map();
  }
  init(e) {
    b(this, Xt, Mr).call(this, e, ze.bounce, (t) => new rv(t)), b(this, Xt, Mr).call(this, e, ze.out, (t) => new lv(t)), b(this, Xt, Mr).call(this, e, ze.destroy, (t) => new av(t)), b(this, Xt, Mr).call(this, e, ze.none, (t) => new cv(t));
  }
  isEnabled(e) {
    return !e.destroyed && !e.spawning;
  }
  update(e, t) {
    const i = e.options.move.outModes;
    e.justWarped = !1, b(this, Xt, Pr).call(this, e, t, i.bottom ?? i.default, pe.bottom), b(this, Xt, Pr).call(this, e, t, i.left ?? i.default, pe.left), b(this, Xt, Pr).call(this, e, t, i.right ?? i.default, pe.right), b(this, Xt, Pr).call(this, e, t, i.top ?? i.default, pe.top);
  }
}
Wr = new WeakMap(), Xt = new WeakSet(), Mr = function(e, t, i) {
  const n = e.options.move.outModes;
  !this.updaters.has(t) && uv(n, t) && this.updaters.set(t, i(c(this, Wr)));
}, Pr = function(e, t, i, n) {
  for (const o of this.updaters.values())
    o.update(e, n, t, i);
};
async function hv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("outModes", (t) => Promise.resolve(new dv(t)));
  });
}
const ol = 1;
var Qs, Co, hr, ff, pf;
class fv {
  constructor(e, t) {
    y(this, hr);
    y(this, Qs);
    y(this, Co);
    m(this, Qs, t), m(this, Co, e);
  }
  init(e) {
    const t = c(this, Qs), i = e.options, n = Wt(i.paint, e.id, i.reduceDuplicates);
    b(this, hr, ff).call(this, n, e, t), b(this, hr, pf).call(this, n, e, t);
  }
  isEnabled(e) {
    const { fillAnimation: t, fillColor: i, strokeAnimation: n, strokeColor: o } = e, r = !!t && ((i == null ? void 0 : i.h.value) !== void 0 && i.h.enable || (i == null ? void 0 : i.s.value) !== void 0 && i.s.enable || (i == null ? void 0 : i.l.value) !== void 0 && i.l.enable), a = !!n && ((o == null ? void 0 : o.h.value) !== void 0 && o.h.enable || (o == null ? void 0 : o.s.value) !== void 0 && o.s.enable || (o == null ? void 0 : o.l.value) !== void 0 && o.l.enable);
    return !e.destroyed && !e.spawning && (r || a);
  }
  update(e, t) {
    this.isEnabled(e) && (pd(e.fillColor, t, c(this, Qs).hdr), pd(e.strokeColor, t, c(this, Qs).hdr));
  }
}
Qs = new WeakMap(), Co = new WeakMap(), hr = new WeakSet(), ff = function(e, t, i) {
  const n = e == null ? void 0 : e.fill, o = e == null ? void 0 : e.color, r = o ?? void 0;
  if (!n) {
    t.fillEnabled = !1, t.fillAnimation = void 0, t.fillColor = void 0, t.fillOpacity = ol;
    return;
  }
  const a = Ii.create(r === void 0 ? void 0 : Ii.create(void 0, r), n.color);
  t.fillEnabled = n.enable, t.fillOpacity = T(n.opacity), t.fillAnimation = a.animation;
  const l = Rr(c(this, Co), a);
  l && (t.fillColor = fd(l, t.fillAnimation, i.retina.reduceFactor));
}, pf = function(e, t, i) {
  const n = e == null ? void 0 : e.stroke, o = e == null ? void 0 : e.color, r = o ?? void 0;
  if (!n) {
    t.strokeAnimation = void 0, t.strokeColor = void 0, t.strokeOpacity = ol, t.strokeWidth = 0;
    return;
  }
  const a = Ii.create(r === void 0 ? void 0 : Ii.create(void 0, r), n.color);
  t.strokeWidth = T(n.width) * i.retina.pixelRatio, t.strokeOpacity = T(n.opacity ?? ol), t.strokeAnimation = a.animation;
  const l = Rr(c(this, Co), a) ?? t.getFillColor();
  l && (t.strokeColor = fd(l, t.strokeAnimation, i.retina.reduceFactor));
};
async function mf(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("paint", (t) => Promise.resolve(new fv(e.pluginManager, t)));
  });
}
var ao;
(function(s) {
  s[s.r = 1] = "r", s[s.g = 2] = "g", s[s.b = 3] = "b", s[s.a = 5] = "a";
})(ao || (ao = {}));
const pv = /rgba?\(\s*(\d{1,3})\s*[\s,]\s*(\d{1,3})\s*[\s,]\s*(\d{1,3})\s*([\s,]\s*(0|1|0?\.\d+|(\d{1,3})%)\s*)?\)/i;
class mv {
  accepts(e) {
    return e.startsWith("rgb");
  }
  handleColor(e) {
    const t = e.value, i = t.rgb ?? e.value;
    if (!(!("r" in i) || !("g" in i) || !("b" in i)))
      return i;
  }
  handleRangeColor(e) {
    const t = e.value, i = t.rgb ?? e.value;
    if (!(!("r" in i) || !("g" in i) || !("b" in i)))
      return {
        r: T(i.r),
        g: T(i.g),
        b: T(i.b)
      };
  }
  parseString(e) {
    if (!this.accepts(e))
      return;
    const t = pv.exec(e), i = 10;
    return t ? {
      a: t.length > 4 ? Nh(t[ao.a]) : Pa,
      b: parseInt(t[ao.b] ?? "0", i),
      g: parseInt(t[ao.g] ?? "0", i),
      r: parseInt(t[ao.r] ?? "0", i)
    } : void 0;
  }
}
async function gv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addColorManager("rgb", new mv());
  });
}
class yv extends vu {
  constructor() {
    super(...arguments);
    d(this, "destroy", qn.none);
  }
  load(t) {
    super.load(t), !R(t) && w(this, "destroy", t.destroy);
  }
}
class vv extends Wh {
  constructor() {
    super(...arguments);
    d(this, "animation", new yv());
    d(this, "value", 3);
  }
  load(t) {
    if (super.load(t), R(t))
      return;
    const i = t.animation;
    i !== void 0 && this.animation.load(i);
  }
}
const Qn = 0;
var So;
class bv {
  constructor(e) {
    y(this, So);
    m(this, So, e);
  }
  init(e) {
    const t = c(this, So), i = e.options.size;
    if (!i)
      return;
    const n = i.animation;
    n.enable && (e.size.velocity = e.retina.sizeAnimationSpeed / ks * t.retina.reduceFactor, !n.sync && (e.size.velocity *= ue()));
  }
  isEnabled(e) {
    return !e.destroyed && !e.spawning && e.size.enable && ((e.size.maxLoops ?? Qn) <= Qn || (e.size.maxLoops ?? Qn) > Qn && (e.size.loops ?? Qn) < (e.size.maxLoops ?? Qn));
  }
  loadOptions(e, ...t) {
    We(e, "size", vv, ...t);
  }
  preInit(e) {
    const t = c(this, So).retina.pixelRatio, i = e.options, n = i.size;
    n && (e.size = lf(n, t), e.retina.sizeAnimationSpeed = T(n.animation.speed) * t);
  }
  reset(e) {
    e.size.time = 0, e.size.loops = 0;
  }
  update(e, t) {
    !this.isEnabled(e) || !e.options.size || wu(e, e.size, !0, e.options.size.animation.destroy, t);
  }
}
So = new WeakMap();
async function xv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("size", (t) => Promise.resolve(new bv(t)));
  });
}
async function wv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register(async (e) => {
    await Promise.all([
      Fy(e),
      Xy(e),
      Zy(e),
      gv(e),
      Jy(e),
      $y(e),
      mf(e),
      sv(e),
      hv(e),
      xv(e)
    ]);
  });
}
const _c = /* @__PURE__ */ new Map();
_c.set("ease-in-quad", (s) => s ** 2);
_c.set("ease-out-quad", (s) => 1 - (1 - s) ** 2);
_c.set("ease-in-out-quad", (s) => s < 0.5 ? 2 * s ** 2 : 1 - (-2 * s + 2) ** 2 / 2);
async function Mv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    for (const [t, i] of _c)
      e.pluginManager.addEasing(t, i);
  });
}
const Ol = ["emoji"];
function Pv(s, e) {
  const { context: t, opacity: i } = s, n = t.globalAlpha, o = e.width, r = o * z;
  t.globalAlpha = i, t.drawImage(e, -r, -r, o, o), t.globalAlpha = n;
}
function gf(s, e, t) {
  s.beginPath(), s.moveTo(e.x, e.y), s.lineTo(t.x, t.y), s.closePath();
}
async function bd(s, e) {
  try {
    await Gt().fonts.load(`${e ?? "400"} 36px '${s ?? "Verdana"}'`);
  } catch {
  }
}
const rl = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif', xd = 0, Cv = 0;
var es;
class Sv {
  constructor() {
    y(this, es, /* @__PURE__ */ new Map());
  }
  destroy() {
    for (const [e, t] of c(this, es))
      t instanceof ImageBitmap && t.close(), c(this, es).delete(e);
  }
  draw(e) {
    const t = e.particle.emojiDataKey;
    if (!t)
      return;
    const i = c(this, es).get(t);
    i && Pv(e, i);
  }
  async init(e) {
    const t = e.actualOptions, i = t.particles.shape;
    if (!Ol.some((r) => me(r, i.type)))
      return;
    const n = [bd(rl)], o = Ol.map((r) => i.options[r])[Cv];
    Jt(o, (r) => {
      r.font && n.push(bd(r.font));
    }), await Promise.all(n);
  }
  particleDestroy(e) {
    e.emojiDataKey = void 0;
  }
  particleInit(e, t) {
    const i = t.shapeData;
    if (!i.value)
      return;
    const n = Wt(i.value, t.randomIndexData);
    if (!n)
      return;
    const o = typeof n == "string" ? {
      font: i.font ?? rl,
      padding: i.padding ?? xd,
      value: n
    } : {
      font: rl,
      padding: xd,
      ...i,
      ...n
    }, r = o.font, a = o.value, l = `${a}_${r}`;
    if (c(this, es).has(l)) {
      t.emojiDataKey = l;
      return;
    }
    const u = o.padding * X, h = kc(t.size.value), f = h + u, p = f * X, g = new OffscreenCanvas(p, p), v = g.getContext("2d", e.canvas.render.settings);
    if (!v)
      return;
    v.font = `400 ${(h * X).toString()}px ${r}`, v.textBaseline = "middle", v.textAlign = "center", v.fillText(a, f, f);
    const x = g instanceof HTMLCanvasElement ? g : g.transferToImageBitmap();
    c(this, es).set(l, x), t.emojiDataKey = l;
  }
}
es = new WeakMap();
async function kv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(Ol, () => Promise.resolve(new Sv()));
  });
}
const yf = {
  interactivityPluginNotLoaded: "TSP-3201",
  interactivityClickHandlerNotSet: "TSP-3202"
};
class Tv {
  constructor() {
    d(this, "enable", !1);
    d(this, "mode", []);
  }
  load(e) {
    R(e) || (w(this, "enable", e.enable), w(this, "mode", e.mode));
  }
}
var Vn;
(function(s) {
  s.circle = "circle", s.rectangle = "rectangle";
})(Vn || (Vn = {}));
class wd {
  constructor() {
    d(this, "enable", !1);
    d(this, "mode", []);
    d(this, "selectors", []);
    d(this, "type", Vn.circle);
  }
  load(e) {
    R(e) || (w(this, "selectors", e.selectors), w(this, "enable", e.enable), w(this, "mode", e.mode), w(this, "type", e.type));
  }
}
class _v {
  constructor() {
    d(this, "enable", !1);
    d(this, "mode", []);
  }
  load(e) {
    R(e) || (w(this, "enable", e.enable), w(this, "mode", e.mode));
  }
}
class Ov {
  constructor() {
    d(this, "onClick", new Tv());
    d(this, "onDiv", new wd());
    d(this, "onHover", new _v());
  }
  load(e) {
    if (R(e))
      return;
    this.onClick.load(e.onClick);
    const t = e.onDiv;
    t !== void 0 && (this.onDiv = Jt(t, (i) => {
      const n = new wd();
      return n.load(i), n;
    })), this.onHover.load(e.onHover);
  }
}
var go;
(function(s) {
  s.canvas = "canvas", s.parent = "parent", s.window = "window";
})(go || (go = {}));
var ko;
class Dv {
  constructor(e) {
    y(this, ko);
    m(this, ko, e);
  }
  load(e) {
    var i;
    if (R(e) || !c(this, ko))
      return;
    const t = ((i = c(this, ko).interactionManager) == null ? void 0 : i.interactors) ?? [];
    for (const n of t)
      n.loadModeOptions && n.loadModeOptions(this, e);
  }
}
ko = new WeakMap();
class vf {
  constructor(e) {
    d(this, "detectsOn", go.window);
    d(this, "events", new Ov());
    d(this, "modes");
    this.modes = new Dv(e);
  }
  load(e) {
    if (R(e))
      return;
    const t = e.detectsOn;
    t !== void 0 && (this.detectsOn = t), this.events.load(e.events), this.modes.load(e.modes);
  }
}
var Xr;
class Rv {
  constructor(e) {
    d(this, "id", "interactivity");
    y(this, Xr);
    m(this, Xr, e);
  }
  async getPlugin(e) {
    const { InteractivityPluginInstance: t } = await Promise.resolve().then(() => L0);
    return new t(c(this, Xr), e);
  }
  loadOptions(e, t, i) {
    var r;
    if (!this.needsPlugin())
      return;
    let n = t.interactivity;
    n != null && n.load || (t.interactivity = n = new vf(e)), n.load(i == null ? void 0 : i.interactivity);
    const o = (r = e.interactionManager) == null ? void 0 : r.interactors;
    if (o)
      for (const a of o)
        a.loadOptions && a.loadOptions(t, i);
  }
  loadParticlesOptions(e, t, i) {
    var o, r;
    i != null && i.interactivity && (t.interactivity = Lt({}, i.interactivity));
    const n = (o = e.interactionManager) == null ? void 0 : o.interactors;
    if (n)
      for (const a of n)
        (r = a.loadParticlesOptions) == null || r.call(a, t, i);
  }
  needsPlugin() {
    return !0;
  }
}
Xr = new WeakMap();
var lr;
(function(s) {
  s.external = "external", s.particles = "particles";
})(lr || (lr = {}));
class Qt {
  constructor(e) {
    d(this, "type", lr.external);
    d(this, "container");
    this.container = e;
  }
}
class Mu {
  constructor(e) {
    d(this, "type", lr.particles);
    d(this, "container");
    this.container = e;
  }
}
const Ev = "click", Iv = "pointerdown", zv = "pointerup", Dl = "pointerleave", Rs = "pointermove", bf = "touchstart", Rl = "touchend", xf = "touchmove", wf = "touchcancel";
function Mf(s, e) {
  return at(s) ? s.find((i, n) => e(i, n)) : e(s, 0) ? s : void 0;
}
function Lv(s, e) {
  const t = Jt(e, (i) => s.matches(i));
  return at(t) ? t.some((i) => i) : t;
}
function Oc(s, e) {
  return !!Mf(e, (t) => t.enable && me(s, t.mode));
}
function Dc(s, e, t) {
  Jt(e, (i) => {
    const n = i.mode;
    i.enable && me(s, n) && Fv(i, t);
  });
}
function Fv(s, e) {
  const t = s.selectors;
  Jt(t, (i) => {
    e(i, s);
  });
}
function Pf(s, e) {
  if (!(!e || !s))
    return Mf(s, (t) => Lv(e, t.selectors));
}
async function Av(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var n;
    const t = e, i = t.pluginManager;
    i.addPlugin(new Rv(i)), (n = i.initializers).interactors ?? (n.interactors = /* @__PURE__ */ new Map()), i.addInteractor = (o, r) => {
      var a;
      i.initialized || ((a = i.initializers).interactors ?? (a.interactors = /* @__PURE__ */ new Map()), i.initializers.interactors.set(o, r));
    }, i.setOnClickHandler = (o) => {
      const { items: r } = t;
      if (!r.length)
        throw new Error(ct(yf.interactivityClickHandlerNotSet));
      r.forEach((a) => {
        var u;
        const l = a;
        (u = l.addClickHandler) == null || u.call(l, o);
      });
    };
  });
}
function vt(s) {
  if (!s.pluginManager.addInteractor)
    throw new Error(ct(yf.interactivityPluginNotLoaded));
}
const Nv = 1, al = rt.origin;
function Cf(s, e, t, i, n, o, r) {
  var u;
  const a = (u = e.actualOptions.interactivity) == null ? void 0 : u.modes.attract;
  if (!a)
    return;
  const l = e.particles.grid.query(n, o);
  for (const h of l) {
    const f = h.position.x - t.x, p = h.position.y - t.y, g = Ah(f, p), v = a.speed * a.factor, x = Z(s.getEasing(a.easing)(fe - g / i) * v, Nv, a.maxSpeed);
    al.x = g ? f / g * x : v, al.y = g ? p / g * x : v, r == null || r(h), h.position.subFrom(al);
  }
}
function qv(s, e, t, i, n) {
  e.attract ?? (e.attract = { particles: [] });
  const { attract: o } = e;
  if (o.finish || (o.count ?? (o.count = 0), o.count++, o.count === e.particles.count && (o.finish = !0)), o.clicking) {
    const r = t.mouse.clickPosition, a = e.retina.attractModeDistance;
    if (!a || a < ri || !r)
      return;
    Cf(s, e, r, a, new je(r.x, r.y, a), (l) => i(l), n);
  } else o.clicking === !1 && (o.particles = []);
}
function Bv(s, e, t, i, n) {
  const o = t.mouse.position, r = e.retina.attractModeDistance;
  !r || r < ri || !o || Cf(s, e, o, r, new je(o.x, o.y, r), (a) => i(a), n);
}
let Vv = class {
  constructor() {
    d(this, "distance", 200);
    d(this, "duration", 0.4);
    d(this, "easing", "ease-out-quad");
    d(this, "factor", 1);
    d(this, "maxSpeed", 50);
    d(this, "restore");
    d(this, "speed", 1);
    this.restore = {
      enable: !1,
      delay: 0,
      speed: 0.08,
      follow: !0
    };
  }
  load(e) {
    R(e) || (w(this, "distance", e.distance), w(this, "duration", e.duration), e.easing !== void 0 && (this.easing = e.easing), w(this, "factor", e.factor), e.maxSpeed !== void 0 && (this.maxSpeed = e.maxSpeed), w(this, "speed", e.speed), e.restore !== void 0 && (this.restore.enable = e.restore.enable ?? this.restore.enable, this.restore.delay = e.restore.delay ?? this.restore.delay, this.restore.speed = e.restore.speed ?? this.restore.speed, this.restore.follow = e.restore.follow ?? this.restore.follow));
  }
};
const vr = "attract", $v = 0, Uv = 1e-3, Hv = 1, Md = 0.5;
var en, To, _o, mi, $n, Sf, El, th;
let jv = (th = class extends Qt {
  constructor(t, i) {
    super(i);
    y(this, $n);
    d(this, "handleClickMode");
    y(this, en);
    y(this, To);
    y(this, _o);
    y(this, mi);
    m(this, _o, t), m(this, To, 0), m(this, en, /* @__PURE__ */ new Set()), m(this, mi, /* @__PURE__ */ new Map()), i.attract ?? (i.attract = { particles: [] }), this.handleClickMode = (n, o) => {
      var l;
      const r = this.container.actualOptions, a = (l = r.interactivity) == null ? void 0 : l.modes.attract;
      if (!(!a || n !== vr)) {
        i.attract ?? (i.attract = { particles: [] }), i.attract.clicking = !0, i.attract.count = 0;
        for (const u of i.attract.particles)
          this.isEnabled(o, u) && u.velocity.setTo(u.initialVelocity);
        i.attract.particles = [], i.attract.finish = !1, setTimeout(() => {
          i.destroyed || (i.attract ?? (i.attract = { particles: [] }), i.attract.clicking = !1);
        }, a.duration * He);
      }
    };
  }
  get maxDistance() {
    return c(this, To);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.attract;
    i && (m(this, To, i.distance), t.retina.attractModeDistance = i.distance * t.retina.pixelRatio);
  }
  interact(t) {
    var f;
    c(this, en).clear();
    const i = this.container, n = i.actualOptions, o = t.status === Rs, r = (f = n.interactivity) == null ? void 0 : f.events;
    if (!r)
      return;
    const { enable: a, mode: l } = r.onHover, { enable: u, mode: h } = r.onClick;
    o && a && me(vr, l) ? Bv(c(this, _o), this.container, t, (p) => this.isEnabled(t, p), (p) => {
      b(this, $n, El).call(this, p);
    }) : u && me(vr, h) && qv(c(this, _o), this.container, t, (p) => this.isEnabled(t, p), (p) => {
      b(this, $n, El).call(this, p);
    }), b(this, $n, Sf).call(this);
  }
  isEnabled(t, i) {
    var h;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (h = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : h.events;
    if ((!r.position || !(a != null && a.onHover.enable)) && (!r.clickPosition || !(a != null && a.onClick.enable)))
      return !1;
    const l = a.onHover.mode, u = a.onClick.mode;
    return me(vr, l) || me(vr, u);
  }
  loadModeOptions(t, ...i) {
    We(t, "attract", Vv, ...i);
  }
  reset() {
  }
}, en = new WeakMap(), To = new WeakMap(), _o = new WeakMap(), mi = new WeakMap(), $n = new WeakSet(), Sf = function() {
  var r, a;
  const t = (a = (r = this.container.actualOptions.interactivity) == null ? void 0 : r.modes.attract) == null ? void 0 : a.restore;
  if (!(t != null && t.enable) || !c(this, mi).size)
    return;
  const i = Date.now(), n = t.delay * He, o = Math.max(Uv, Math.min(Hv, t.speed));
  for (const [l, u] of c(this, mi)) {
    if (c(this, en).has(l))
      continue;
    if (l.destroyed) {
      c(this, mi).delete(l);
      continue;
    }
    const h = u.target;
    if (i - u.lastInteractionTime < n)
      continue;
    let f = h.x - l.position.x, p = h.y - l.position.y, g = h.z - l.position.z;
    if (t.follow && l.options.move.enable) {
      const { x: v, y: x, z: M } = l.velocity, P = v * v + x * x + M * M;
      if (P > $v) {
        const C = (f * v + p * x + g * M) / P;
        f -= v * C, p -= x * C, g -= M * C;
      }
    }
    if (l.position.x += f * o, l.position.y += p * o, l.position.z += g * o, Math.abs(f) <= Md && Math.abs(p) <= Md) {
      l.position.x = h.x, l.position.y = h.y, l.position.z = h.z, c(this, mi).delete(l);
      continue;
    }
  }
}, El = function(t) {
  var r, a;
  c(this, en).add(t);
  const i = (a = (r = this.container.actualOptions.interactivity) == null ? void 0 : r.modes.attract) == null ? void 0 : a.restore;
  if (!(i != null && i.enable))
    return;
  const n = Date.now();
  let o = c(this, mi).get(t);
  o || (o = {
    target: t.position.copy(),
    lastInteractionTime: n
  }, c(this, mi).set(t, o)), o.lastInteractionTime = n;
}, th);
async function Wv(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalAttract", (n) => Promise.resolve(new jv(e.pluginManager, n)));
  });
}
const Xv = Math.PI * z, kf = 10;
function Tf(s, e, t, i, n) {
  const o = s.particles.grid.query(i, n);
  for (const r of o)
    i instanceof je ? qh(Cl(r), {
      position: e,
      mass: t ** pu * Xv,
      velocity: rt.origin,
      factor: rt.origin
    }) : i instanceof ai && Kv(r, ka(e, t));
}
function Gv(s, e, t, i) {
  const n = Gt().querySelectorAll(e);
  n.length && n.forEach((o) => {
    const r = o, a = s.retina.pixelRatio, l = {
      x: (r.offsetLeft + r.offsetWidth * z) * a,
      y: (r.offsetTop + r.offsetHeight * z) * a
    }, u = r.offsetWidth * z * a, h = kf * a, f = t.type === Vn.circle ? new je(l.x, l.y, u + h) : new ai(r.offsetLeft * a - h, r.offsetTop * a - h, r.offsetWidth * a + h * X, r.offsetHeight * a + h * X);
    i(l, u, f);
  });
}
function Yv(s, e, t, i) {
  Dc(t, e, (n, o) => {
    Gv(s, n, o, (r, a, l) => {
      Tf(s, r, a, l, i);
    });
  });
}
function Zv(s, e, t) {
  const i = s.retina.pixelRatio, n = kf * i, o = e.mouse.position, r = s.retina.bounceModeDistance;
  !r || r < ri || !o || Tf(s, o, r, new je(o.x, o.y, r + n), t);
}
function Pd(s) {
  const e = { bounced: !1 }, { pSide: t, pOtherSide: i, rectSide: n, rectOtherSide: o, velocity: r, factor: a } = s;
  return i.min < o.min || i.min > o.max || i.max < o.min || i.max > o.max || (t.max >= n.min && t.max <= (n.max + n.min) * z && r > Ce || t.min <= n.max && t.min > (n.max + n.min) * z && r < Ce) && (e.velocity = r * -a, e.bounced = !0), e;
}
function Kv(s, e) {
  const t = s.getPosition(), i = s.getRadius(), n = ka(t, i), o = s.options.bounce, r = Pd({
    pSide: {
      min: n.left,
      max: n.right
    },
    pOtherSide: {
      min: n.top,
      max: n.bottom
    },
    rectSide: {
      min: e.left,
      max: e.right
    },
    rectOtherSide: {
      min: e.top,
      max: e.bottom
    },
    velocity: s.velocity.x,
    factor: T(o.horizontal.value)
  });
  r.bounced && (r.velocity !== void 0 && (s.velocity.x = r.velocity), r.position !== void 0 && (s.position.x = r.position));
  const a = Pd({
    pSide: {
      min: n.top,
      max: n.bottom
    },
    pOtherSide: {
      min: n.left,
      max: n.right
    },
    rectSide: {
      min: e.top,
      max: e.bottom
    },
    rectOtherSide: {
      min: e.left,
      max: e.right
    },
    velocity: s.velocity.y,
    factor: T(o.vertical.value)
  });
  a.bounced && (a.velocity !== void 0 && (s.velocity.y = a.velocity), a.position !== void 0 && (s.position.y = a.position));
}
class Jv {
  constructor() {
    d(this, "distance", 200);
  }
  load(e) {
    R(e) || w(this, "distance", e.distance);
  }
}
const $a = "bounce";
var Oo;
class Qv extends Qt {
  constructor(t) {
    super(t);
    y(this, Oo);
    m(this, Oo, 0);
  }
  get maxDistance() {
    return c(this, Oo);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.bounce;
    i && (m(this, Oo, i.distance), t.retina.bounceModeDistance = i.distance * t.retina.pixelRatio);
  }
  interact(t) {
    var h;
    const i = this.container, n = i.actualOptions, o = (h = n.interactivity) == null ? void 0 : h.events, r = t.status === Rs;
    if (!o)
      return;
    const a = o.onHover.enable, l = o.onHover.mode, u = o.onDiv;
    r && a && me($a, l) ? Zv(this.container, t, (f) => this.isEnabled(t, f)) : Yv(this.container, u, $a, (f) => this.isEnabled(t, f));
  }
  isEnabled(t, i) {
    var u;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (u = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : u.events;
    if (!a)
      return !1;
    const l = a.onDiv;
    return !!r.position && a.onHover.enable && me($a, a.onHover.mode) || Oc($a, l);
  }
  loadModeOptions(t, ...i) {
    We(t, "bounce", Jv, ...i);
  }
  reset() {
  }
}
Oo = new WeakMap();
async function eb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalBounce", (n) => Promise.resolve(new Qv(n)));
  });
}
class _f {
  constructor() {
    d(this, "color");
    d(this, "distance", 200);
    d(this, "duration", 0.4);
    d(this, "mix", !1);
    d(this, "opacity");
    d(this, "size");
  }
  load(e) {
    if (!R(e)) {
      if (w(this, "distance", e.distance), w(this, "duration", e.duration), w(this, "mix", e.mix), K(this, "opacity", e.opacity), e.color !== void 0) {
        const t = at(this.color) ? void 0 : this.color;
        this.color = Jt(e.color, (i) => Yt.create(t, i));
      }
      w(this, "size", e.size);
    }
  }
}
class tb extends _f {
  constructor() {
    super(...arguments);
    d(this, "selectors", []);
  }
  load(t) {
    super.load(t), !R(t) && w(this, "selectors", t.selectors);
  }
}
class ib extends _f {
  constructor() {
    super(...arguments);
    d(this, "divs");
  }
  load(t) {
    super.load(t), !R(t) && (this.divs = Jt(t.divs, (i) => {
      const n = new tb();
      return n.load(i), n;
    }));
  }
}
class sb {
  constructor() {
    d(this, "div");
    d(this, "enabled", !1);
    d(this, "fillColor");
    d(this, "finalColor");
    d(this, "id", "bubble");
    d(this, "inRange", !1);
    d(this, "opacity");
    d(this, "priority", 100);
    d(this, "radius");
    d(this, "strokeColor");
  }
}
var fi;
(function(s) {
  s.color = "color", s.opacity = "opacity", s.size = "size";
})(fi || (fi = {}));
function Cd(s, e, t, i) {
  if (e >= t) {
    const n = s + (e - t) * i;
    return Z(n, s, e);
  } else if (e < t) {
    const n = s - (t - e) * i;
    return Z(n, e, s);
  }
}
const Gi = "bubble", cl = 0, nb = 0, Ua = 1, Sd = 1, ob = 0, rb = 0;
var Do, ts, Gr, Le, Of, Df, Qa, Il, zl, Ll, Rf;
class ab extends Qt {
  constructor(t, i) {
    super(i);
    y(this, Le);
    d(this, "handleClickMode");
    y(this, Do);
    y(this, ts, /* @__PURE__ */ new WeakMap());
    y(this, Gr);
    m(this, Gr, t), m(this, Do, 0), i.bubble ?? (i.bubble = {}), this.handleClickMode = (n) => {
      n === Gi && (i.bubble ?? (i.bubble = {}), i.bubble.clicking = !0);
    };
  }
  get maxDistance() {
    return c(this, Do);
  }
  clear(t, i, n) {
    const o = c(this, ts).get(t);
    o != null && o.inRange && !n || (t.removeModifier(Gi), c(this, ts).delete(t));
  }
  getOrCreateModifier(t) {
    let i = c(this, ts).get(t);
    return i || (i = new sb(), c(this, ts).set(t, i)), t.getModifier(i.id) !== i && t.addModifier(i), i;
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.bubble;
    i && (m(this, Do, i.distance), t.retina.bubbleModeDistance = i.distance * t.retina.pixelRatio, i.size !== void 0 && (t.retina.bubbleModeSize = i.size * t.retina.pixelRatio));
  }
  interact(t, i) {
    var g;
    const n = this.container.actualOptions, o = (g = n.interactivity) == null ? void 0 : g.events;
    if (!o)
      return;
    const r = o.onHover, a = o.onClick, l = r.enable, u = r.mode, h = a.enable, f = a.mode, p = o.onDiv;
    l && me(Gi, u) ? b(this, Le, Df).call(this, t) : h && me(Gi, f) ? b(this, Le, Of).call(this, t) : Dc(Gi, p, (v, x) => {
      b(this, Le, Rf).call(this, t, i, v, x);
    });
  }
  isEnabled(t, i) {
    var p;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (p = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : p.events;
    if (!a)
      return !1;
    const { onClick: l, onDiv: u, onHover: h } = a, f = Oc(Gi, u);
    return f || h.enable && r.position || l.enable && r.clickPosition ? me(Gi, h.mode) || me(Gi, l.mode) || f : !1;
  }
  loadModeOptions(t, ...i) {
    We(t, "bubble", ib, ...i);
  }
  reset(t, i) {
    const n = c(this, ts).get(i);
    n && (n.enabled = !1, n.inRange = !1);
  }
}
Do = new WeakMap(), ts = new WeakMap(), Gr = new WeakMap(), Le = new WeakSet(), Of = function(t) {
  var f, p, g;
  const i = this.container, n = i.actualOptions, o = t.mouse.clickPosition, r = (f = n.interactivity) == null ? void 0 : f.modes.bubble;
  if (!r || !o)
    return;
  i.bubble ?? (i.bubble = {});
  const a = i.retina.bubbleModeDistance;
  if (!a || a < cl)
    return;
  const l = a * a, u = i.particles.grid.queryCircle(o, a, (v) => this.isEnabled(t, v)), { bubble: h } = i;
  for (const v of u) {
    if (!h.clicking)
      continue;
    const x = this.getOrCreateModifier(v);
    x.enabled = !h.durationEnd, x.inRange = !h.durationEnd;
    const M = v.getPosition(), P = Ca(M, o), C = (performance.now() - (t.mouse.clickTime ?? nb)) / He;
    C > r.duration && (h.durationEnd = !0), C > r.duration * X && (h.clicking = !1, h.durationEnd = !1);
    const k = {
      bubbleObj: {
        optValue: i.retina.bubbleModeSize,
        value: x.radius
      },
      particlesObj: {
        optValue: v.size.max,
        value: v.size.value
      },
      type: fi.size
    };
    b(this, Le, Ll).call(this, v, P, C, k);
    const O = {
      bubbleObj: {
        optValue: r.opacity,
        value: x.opacity
      },
      particlesObj: {
        optValue: ((p = v.opacity) == null ? void 0 : p.max) ?? Ua,
        value: ((g = v.opacity) == null ? void 0 : g.value) ?? Ua
      },
      type: fi.opacity
    };
    b(this, Le, Ll).call(this, v, P, C, O), !h.durationEnd && P <= l ? b(this, Le, Qa).call(this, v, Math.sqrt(P)) : (x.fillColor = void 0, x.strokeColor = void 0);
  }
}, Df = function(t) {
  const i = this.container, n = t.mouse.position, o = i.retina.bubbleModeDistance;
  if (!o || o < cl || !n)
    return;
  const r = i.particles.grid.queryCircle(n, o, (a) => this.isEnabled(t, a));
  for (const a of r) {
    const l = this.getOrCreateModifier(a);
    l.enabled = !0, l.inRange = !0;
    const u = a.getPosition(), h = Sa(u, n), f = Sd - h / o;
    h <= o ? f >= rb && t.status === Rs && (b(this, Le, zl).call(this, a, f), b(this, Le, Il).call(this, a, f), b(this, Le, Qa).call(this, a, f)) : this.reset(t, a), t.status === Dl && this.reset(t, a);
  }
}, Qa = function(t, i, n) {
  var l;
  const o = this.container.actualOptions, r = n ?? ((l = o.interactivity) == null ? void 0 : l.modes.bubble), a = this.getOrCreateModifier(t);
  if (r) {
    if (!a.finalColor) {
      const u = r.color;
      if (!u)
        return;
      const h = Wt(u);
      a.finalColor = Rr(c(this, Gr), h);
    }
    if (a.finalColor)
      if (r.mix) {
        a.fillColor = void 0, a.strokeColor = void 0;
        const u = t.getFillColor();
        if (u) {
          const h = rf(bu(u, a.finalColor, Sd - i, i, this.container.hdr));
          a.fillColor = h, a.strokeColor = h;
        } else
          a.fillColor = a.finalColor, a.strokeColor = a.finalColor;
      } else
        a.fillColor = a.finalColor, a.strokeColor = a.finalColor;
  }
}, Il = function(t, i, n) {
  var h, f, p, g;
  const o = this.container, r = o.actualOptions, a = (n == null ? void 0 : n.opacity) ?? ((f = (h = r.interactivity) == null ? void 0 : h.modes.bubble) == null ? void 0 : f.opacity);
  if (!a)
    return;
  const l = ((p = t.opacity) == null ? void 0 : p.value) ?? Ua, u = Cd(l, a, ((g = t.opacity) == null ? void 0 : g.max) ?? Ua, i);
  if (u !== void 0) {
    const v = this.getOrCreateModifier(t);
    v.opacity = u;
  }
}, zl = function(t, i, n) {
  const o = this.container, r = n != null && n.size ? n.size * o.retina.pixelRatio : o.retina.bubbleModeSize;
  if (r === void 0)
    return;
  const a = t.size.value, l = Cd(a, r, t.size.max, i);
  if (l !== void 0) {
    const u = this.getOrCreateModifier(t);
    u.radius = l;
  }
}, Ll = function(t, i, n, o) {
  var P;
  const r = this.container, a = o.bubbleObj.optValue, l = r.actualOptions, u = (P = l.interactivity) == null ? void 0 : P.modes.bubble;
  if (!u || a === void 0)
    return;
  const h = u.duration, f = r.retina.bubbleModeDistance, p = o.particlesObj.optValue, g = o.bubbleObj.value, v = o.particlesObj.value ?? ob, x = o.type;
  if (!f || f < cl || a === p)
    return;
  r.bubble ?? (r.bubble = {});
  const M = this.getOrCreateModifier(t);
  if (r.bubble.durationEnd)
    g && (x === fi.size && (M.radius = void 0), x === fi.opacity && (M.opacity = void 0));
  else if (i <= f * f) {
    if ((g ?? v) !== a) {
      const k = v - n * (v - a) / h;
      x === fi.size && (M.radius = k), x === fi.opacity && (M.opacity = k);
    }
  } else
    x === fi.size && (M.radius = void 0), x === fi.opacity && (M.opacity = void 0);
}, Rf = function(t, i, n, o) {
  var u;
  const r = this.container, a = Gt().querySelectorAll(n), l = (u = r.actualOptions.interactivity) == null ? void 0 : u.modes.bubble;
  !l || !a.length || a.forEach((h) => {
    const f = h, p = r.retina.pixelRatio, g = {
      x: (f.offsetLeft + f.offsetWidth * z) * p,
      y: (f.offsetTop + f.offsetHeight * z) * p
    }, v = f.offsetWidth * z * p, x = o.type === Vn.circle ? new je(g.x, g.y, v) : new ai(f.offsetLeft * p, f.offsetTop * p, f.offsetWidth * p, f.offsetHeight * p), M = r.particles.grid.query(x, (P) => this.isEnabled(t, P));
    for (const P of M) {
      if (!x.contains(P.getPosition()))
        continue;
      let C = this.getOrCreateModifier(P);
      C.enabled = !0, C.inRange = !0;
      const k = l.divs, O = Pf(k, f);
      (!C.div || C.div !== f) && (this.clear(P, i, !0), C = this.getOrCreateModifier(P), C.enabled = !0, C.inRange = !0, C.div = f), b(this, Le, zl).call(this, P, ho, O), b(this, Le, Il).call(this, P, ho, O), b(this, Le, Qa).call(this, P, ho, O);
    }
  });
};
async function cb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalBubble", (n) => Promise.resolve(new ab(e.pluginManager, n)));
  });
}
class lb {
  constructor() {
    d(this, "opacity", 0.5);
  }
  load(e) {
    R(e) || K(this, "opacity", e.opacity);
  }
}
class ub {
  constructor() {
    d(this, "distance", 80);
    d(this, "links", new lb());
    d(this, "radius", 60);
  }
  load(e) {
    R(e) || (w(this, "distance", e.distance), this.links.load(e.links), w(this, "radius", e.radius));
  }
}
const kd = 0, Td = 1, db = 0;
function hb(s, e, t, i, n) {
  const o = Math.floor(i.getRadius() / t.getRadius()), r = t.getFillColor(), a = i.getFillColor();
  if (!r || !a)
    return;
  const l = t.getPosition(), u = i.getPosition(), h = bu(r, a, t.getRadius(), i.getRadius(), s.hdr), f = e.createLinearGradient(l.x, l.y, u.x, u.y);
  return f.addColorStop(kd, Er(r, s.hdr, n, s.peakNits, s.hdrMode)), f.addColorStop(Z(o, kd, Td), Ta(h, s.hdr, n, s.peakNits, s.hdrMode)), f.addColorStop(Td, Er(a, s.hdr, n, s.peakNits, s.hdrMode)), f;
}
function fb(s, e, t, i, n) {
  gf(s, i, n), s.lineWidth = e, s.strokeStyle = t, s.stroke();
}
function pb(s, e, t, i) {
  var r;
  const n = s.actualOptions, o = (r = n.interactivity) == null ? void 0 : r.modes.connect;
  if (o)
    return hb(s, e, t, i, o.links.opacity);
}
function mb(s, e, t) {
  s.canvas.render.draw((i) => {
    const n = pb(s, i, e, t);
    if (!n)
      return;
    const o = e.getPosition(), r = t.getPosition();
    fb(i, e.retina.linksWidth ?? db, n, o, r);
  });
}
const gb = "connect", _d = 0;
var Ro;
class yb extends Qt {
  constructor(t) {
    super(t);
    y(this, Ro);
    m(this, Ro, 0);
  }
  get maxDistance() {
    return c(this, Ro);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.connect;
    i && (m(this, Ro, i.distance), t.retina.connectModeDistance = i.distance * t.retina.pixelRatio, t.retina.connectModeRadius = i.radius * t.retina.pixelRatio);
  }
  interact(t) {
    var o;
    const i = this.container;
    if ((o = i.actualOptions.interactivity) != null && o.events.onHover.enable && t.status === "pointermove") {
      const r = t.mouse.position, { connectModeDistance: a, connectModeRadius: l } = i.retina;
      if (!a || a < _d || !l || l < _d || !r)
        return;
      const u = Math.abs(l), h = i.particles.grid.queryCircle(r, u, (f) => this.isEnabled(t, f));
      h.forEach((f, p) => {
        const g = f.getPosition(), v = 1;
        for (const x of h.slice(p + v)) {
          const M = x.getPosition(), P = Math.abs(a), C = Math.abs(g.x - M.x), k = Math.abs(g.y - M.y);
          C < P && k < P && mb(i, f, x);
        }
      });
    }
  }
  isEnabled(t, i) {
    var a;
    const n = this.container, o = t.mouse, r = (a = (i == null ? void 0 : i.interactivity) ?? n.actualOptions.interactivity) == null ? void 0 : a.events;
    return r != null && r.onHover.enable && o.position ? me(gb, r.onHover.mode) : !1;
  }
  loadModeOptions(t, ...i) {
    We(t, "connect", ub, ...i);
  }
  reset() {
  }
}
Ro = new WeakMap();
async function vb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalConnect", (n) => Promise.resolve(new yb(n)));
  });
}
const Ef = 10;
function If(s, e) {
  const t = s.particles.grid.query(e);
  for (const i of t)
    i.destroy();
}
function bb(s, e, t) {
  const i = Gt().querySelectorAll(e);
  i.length && i.forEach((n) => {
    const o = n, r = s.retina.pixelRatio, a = {
      x: (o.offsetLeft + o.offsetWidth * z) * r,
      y: (o.offsetTop + o.offsetHeight * z) * r
    }, l = o.offsetWidth * z * r, u = Ef * r, h = t.type === Vn.circle ? new je(a.x, a.y, l + u) : new ai(o.offsetLeft * r - u, o.offsetTop * r - u, o.offsetWidth * r + u * X, o.offsetHeight * r + u * X);
    If(s, h);
  });
}
function xb(s, e, t) {
  Dc(t, e, (i, n) => {
    bb(s, i, n);
  });
}
function wb(s, e) {
  const t = s.retina.pixelRatio, i = Ef * t, n = e.mouse.position, o = s.retina.destroyModeDistance;
  !o || o < ri || !n || If(s, new je(n.x, n.y, o + i));
}
class Mb {
  constructor() {
    d(this, "distance", 200);
  }
  load(e) {
    R(e) || w(this, "distance", e.distance);
  }
}
const Ha = "destroy";
var Eo;
class Pb extends Qt {
  constructor(t) {
    super(t);
    y(this, Eo);
    m(this, Eo, 0);
  }
  get maxDistance() {
    return c(this, Eo);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.destroy;
    i && (m(this, Eo, i.distance), t.retina.destroyModeDistance = i.distance * t.retina.pixelRatio);
  }
  interact(t) {
    var h;
    const i = this.container, n = i.actualOptions, o = (h = n.interactivity) == null ? void 0 : h.events, r = t.status === Rs;
    if (!o)
      return;
    const a = o.onHover.enable, l = o.onHover.mode, u = o.onDiv;
    r && a && me(Ha, l) ? wb(this.container, t) : xb(this.container, u, Ha);
  }
  isEnabled(t, i) {
    var u;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (u = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : u.events;
    if (!a)
      return !1;
    const l = a.onDiv;
    return !!r.position && a.onHover.enable && me(Ha, a.onHover.mode) || Oc(Ha, l);
  }
  loadModeOptions(t, ...i) {
    We(t, "destroy", Mb, ...i);
  }
  reset() {
  }
}
Eo = new WeakMap();
async function Cb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalDestroy", async (n) => Promise.resolve(new Pb(n)));
  });
}
class Sb {
  constructor() {
    d(this, "blink", !1);
    d(this, "color");
    d(this, "consent", !1);
    d(this, "opacity", 1);
  }
  load(e) {
    R(e) || (w(this, "blink", e.blink), e.color !== void 0 && (this.color = Yt.create(this.color, e.color)), w(this, "consent", e.consent), K(this, "opacity", e.opacity));
  }
}
class kb {
  constructor() {
    d(this, "distance", 100);
    d(this, "links", new Sb());
  }
  load(e) {
    R(e) || (w(this, "distance", e.distance), this.links.load(e.links));
  }
}
const Tb = 0;
function _b(s, e, t, i, n, o, r = !1, a, l) {
  gf(s, t, i), s.strokeStyle = Ta(n, r, o, a, l), s.lineWidth = e, s.stroke();
}
function Ob(s, e, t, i, n) {
  s.canvas.render.draw((o) => {
    const r = e.getPosition();
    _b(o, e.retina.linksWidth ?? Tb, r, n, t, i, s.hdr, s.peakNits, s.hdrMode);
  });
}
const Db = "grab", Rb = 0, Eb = 0;
var Io, Yr;
class Ib extends Qt {
  constructor(t, i) {
    super(i);
    y(this, Io);
    y(this, Yr);
    m(this, Yr, t), m(this, Io, 0);
  }
  get maxDistance() {
    return c(this, Io);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.grab;
    i && (m(this, Io, i.distance), t.retina.grabModeDistance = i.distance * t.retina.pixelRatio);
  }
  interact(t) {
    var u;
    const i = this.container, n = i.actualOptions, o = n.interactivity;
    if (!(o != null && o.modes.grab) || !o.events.onHover.enable || t.status !== Rs)
      return;
    const r = t.mouse.position;
    if (!r)
      return;
    const a = i.retina.grabModeDistance;
    if (!a || a < Rb)
      return;
    const l = i.particles.grid.queryCircle(r, a, (h) => this.isEnabled(t, h));
    for (const h of l) {
      const f = h.getPosition(), p = Sa(f, r);
      if (p > a)
        continue;
      const g = o.modes.grab.links, v = g.opacity, x = v - p * v / a;
      if (x <= Eb)
        continue;
      const M = g.color ?? ((u = h.options.links) == null ? void 0 : u.color);
      if (!i.particles.grabLineColor && M) {
        const C = o.modes.grab.links;
        i.particles.grabLineColor = cf(c(this, Yr), M, C.blink, C.consent);
      }
      const P = xu(h, void 0, i.particles.grabLineColor, i.hdr);
      P && Ob(i, h, P, x, r);
    }
  }
  isEnabled(t, i) {
    var a;
    const n = this.container, o = t.mouse, r = (a = (i == null ? void 0 : i.interactivity) ?? n.actualOptions.interactivity) == null ? void 0 : a.events;
    return !!(r != null && r.onHover.enable) && !!o.position && me(Db, r.onHover.mode);
  }
  loadModeOptions(t, ...i) {
    We(t, "grab", kb, ...i);
  }
  reset() {
  }
}
Io = new WeakMap(), Yr = new WeakMap();
async function zb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalGrab", (n) => Promise.resolve(new Ib(e.pluginManager, n)));
  });
}
class Lb {
  constructor() {
    d(this, "force", 2);
    d(this, "smooth", 10);
  }
  load(e) {
    R(e) || (w(this, "force", e.force), w(this, "smooth", e.smooth));
  }
}
const Fb = "parallax";
var yc, zf;
class Ab extends Qt {
  constructor(t) {
    super(t);
    y(this, yc);
    d(this, "maxDistance", 0);
  }
  clear() {
  }
  init() {
  }
  interact(t) {
    for (const i of this.container.particles.filter((n) => this.isEnabled(t, n)))
      b(this, yc, zf).call(this, t, i);
  }
  isEnabled(t, i) {
    var a;
    const n = this.container, o = t.mouse, r = (a = (i == null ? void 0 : i.interactivity) ?? n.actualOptions.interactivity) == null ? void 0 : a.events;
    return !!(r != null && r.onHover.enable) && !!o.position && me(Fb, r.onHover.mode);
  }
  loadModeOptions(t, ...i) {
    We(t, "parallax", Lb, ...i);
  }
  reset() {
  }
}
yc = new WeakSet(), zf = function(t, i) {
  var x;
  if (!this.isEnabled(t, i))
    return;
  const n = this.container, o = n.actualOptions, r = (x = o.interactivity) == null ? void 0 : x.modes.parallax;
  if (!r)
    return;
  const a = r.force, l = t.mouse.position;
  if (!l)
    return;
  const u = n.canvas.size, h = {
    x: u.width * z,
    y: u.height * z
  }, f = r.smooth, p = i.getRadius() / a, g = {
    x: (l.x - h.x) * p,
    y: (l.y - h.y) * p
  }, { offset: v } = i;
  v.x += (g.x - v.x) / f, v.y += (g.y - v.y) / f;
};
async function Nb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalParallax", (n) => Promise.resolve(new Ab(n)));
  });
}
const Od = "pause";
class qb extends Qt {
  constructor(t) {
    super(t);
    d(this, "handleClickMode");
    d(this, "maxDistance", 0);
    this.handleClickMode = (i) => {
      if (i !== Od)
        return;
      const n = this.container;
      n.animationStatus ? n.pause() : n.play();
    };
  }
  clear() {
  }
  init() {
  }
  interact() {
  }
  isEnabled(t, i) {
    var a;
    const n = this.container, o = n.actualOptions, r = (a = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : a.events;
    return !!r && me(Od, r.onClick.mode);
  }
  reset() {
  }
}
async function Bb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalPause", (n) => Promise.resolve(new qb(n)));
  });
}
class Vb {
  constructor() {
    d(this, "default", !0);
    d(this, "groups", []);
    d(this, "particles");
    d(this, "quantity", 4);
  }
  load(e) {
    R(e) || (w(this, "default", e.default), e.groups !== void 0 && (this.groups = e.groups.map((t) => t)), this.groups.length || (this.default = !0), K(this, "quantity", e.quantity), this.particles = Jt(e.particles, (t) => Lt({}, t)));
  }
}
const Dd = "push", $b = 0;
class Ub extends Qt {
  constructor(t) {
    super(t);
    d(this, "handleClickMode");
    d(this, "maxDistance", 0);
    this.handleClickMode = (i, n) => {
      var g;
      if (i !== Dd)
        return;
      const o = this.container, r = o.actualOptions, a = (g = r.interactivity) == null ? void 0 : g.modes.push;
      if (!a)
        return;
      const l = T(a.quantity);
      if (l <= $b)
        return;
      const u = Tc([void 0, ...a.groups]), h = u !== void 0 ? o.actualOptions.particles.groups[u] : void 0, f = Wt(a.particles), p = Lt(h, f);
      o.particles.push(l, n.mouse.position, p, u);
    };
  }
  clear() {
  }
  init() {
  }
  interact() {
  }
  isEnabled(t, i) {
    var l;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (l = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : l.events;
    return !!a && r.clicking && r.inside && !!r.position && me(Dd, a.onClick.mode);
  }
  loadModeOptions(t, ...i) {
    We(t, "push", Vb, ...i);
  }
  reset() {
  }
}
async function Hb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalPush", (n) => Promise.resolve(new Ub(n)));
  });
}
class jb {
  constructor() {
    d(this, "quantity", 2);
  }
  load(e) {
    R(e) || K(this, "quantity", e.quantity);
  }
}
const Rd = "remove";
class Wb extends Qt {
  constructor(t) {
    super(t);
    d(this, "handleClickMode");
    d(this, "maxDistance", 0);
    this.handleClickMode = (i) => {
      var a, l;
      const n = this.container, o = n.actualOptions;
      if (!((a = o.interactivity) != null && a.modes.remove) || i !== Rd)
        return;
      const r = T(o.interactivity.modes.remove.quantity);
      for (let u = 0; u < r; u++)
        (l = n.particles.get(u)) == null || l.destroy();
    };
  }
  clear() {
  }
  init() {
  }
  interact() {
  }
  isEnabled(t, i) {
    var l;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (l = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : l.events;
    return !!a && r.clicking && r.inside && !!r.position && me(Rd, a.onClick.mode);
  }
  loadModeOptions(t, ...i) {
    We(t, "remove", jb, ...i);
  }
  reset() {
  }
}
async function Xb(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalRemove", (n) => Promise.resolve(new Wb(n)));
  });
}
class Lf {
  constructor() {
    d(this, "distance", 200);
    d(this, "duration", 0.4);
    d(this, "easing", "ease-out-quad");
    d(this, "factor", 100);
    d(this, "maxSpeed", 50);
    d(this, "restore");
    d(this, "speed", 1);
    this.restore = {
      enable: !1,
      delay: 0,
      speed: 0.08,
      follow: !0
    };
  }
  load(e) {
    R(e) || (w(this, "distance", e.distance), w(this, "duration", e.duration), w(this, "easing", e.easing), w(this, "factor", e.factor), w(this, "speed", e.speed), w(this, "maxSpeed", e.maxSpeed), e.restore !== void 0 && (this.restore.enable = e.restore.enable ?? this.restore.enable, this.restore.delay = e.restore.delay ?? this.restore.delay, this.restore.speed = e.restore.speed ?? this.restore.speed, this.restore.follow = e.restore.follow ?? this.restore.follow));
  }
}
class Gb extends Lf {
  constructor() {
    super(...arguments);
    d(this, "selectors", []);
  }
  load(t) {
    super.load(t), !R(t) && w(this, "selectors", t.selectors);
  }
}
class Yb extends Lf {
  constructor() {
    super(...arguments);
    d(this, "divs");
  }
  load(t) {
    super.load(t), !R(t) && (this.divs = Jt(t.divs, (i) => {
      const n = new Gb();
      return n.load(i), n;
    }));
  }
}
const Fs = "repulse", ll = 0, Zb = 6, Kb = 3, ul = 0, Jb = 1, Qb = 1e-3, ex = 1, Ed = 0.5;
var tn, sn, zo, nn, Zr, gi, lt, Ff, Af, Fl, Nf, qf, Al;
class tx extends Qt {
  constructor(t, i) {
    super(i);
    y(this, lt);
    d(this, "handleClickMode");
    y(this, tn);
    y(this, sn);
    y(this, zo);
    y(this, nn);
    y(this, Zr);
    y(this, gi);
    m(this, Zr, t), m(this, zo, 0), m(this, nn, rt.origin), m(this, sn, /* @__PURE__ */ new Set()), m(this, tn, rt.origin), m(this, gi, /* @__PURE__ */ new Map()), i.repulse ?? (i.repulse = { particles: [] }), this.handleClickMode = (n, o) => {
      var u;
      const r = this.container.actualOptions, a = (u = r.interactivity) == null ? void 0 : u.modes.repulse;
      if (!a || n !== Fs)
        return;
      i.repulse ?? (i.repulse = { particles: [] });
      const l = i.repulse;
      l.clicking = !0, l.count = 0;
      for (const h of i.repulse.particles)
        this.isEnabled(o, h) && h.velocity.setTo(h.initialVelocity);
      l.particles = [], l.finish = !1, setTimeout(() => {
        i.destroyed || (l.clicking = !1);
      }, a.duration * He);
    };
  }
  get maxDistance() {
    return c(this, zo);
  }
  clear() {
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.repulse;
    i && (m(this, zo, i.distance), t.retina.repulseModeDistance = i.distance * t.retina.pixelRatio);
  }
  interact(t) {
    var v;
    c(this, sn).clear();
    const i = this.container, n = i.actualOptions, o = t.status === Rs, r = (v = n.interactivity) == null ? void 0 : v.events;
    if (!r)
      return;
    const a = r.onHover, l = a.enable, u = a.mode, h = r.onClick, f = h.enable, p = h.mode, g = r.onDiv;
    o && l && me(Fs, u) ? b(this, lt, Af).call(this, t) : f && me(Fs, p) ? b(this, lt, Ff).call(this, t) : Dc(Fs, g, (x, M) => {
      b(this, lt, qf).call(this, t, x, M);
    }), b(this, lt, Nf).call(this);
  }
  isEnabled(t, i) {
    var v;
    const n = this.container, o = n.actualOptions, r = t.mouse, a = (v = (i == null ? void 0 : i.interactivity) ?? o.interactivity) == null ? void 0 : v.events;
    if (!a)
      return !1;
    const l = a.onDiv, u = a.onHover, h = a.onClick, f = Oc(Fs, l);
    if (!(f || u.enable && r.position || h.enable && r.clickPosition))
      return !1;
    const p = u.mode, g = h.mode;
    return me(Fs, p) || me(Fs, g) || f;
  }
  loadModeOptions(t, ...i) {
    We(t, "repulse", Yb, ...i);
  }
  reset() {
  }
}
tn = new WeakMap(), sn = new WeakMap(), zo = new WeakMap(), nn = new WeakMap(), Zr = new WeakMap(), gi = new WeakMap(), lt = new WeakSet(), Ff = function(t) {
  var r;
  const i = this.container, n = (r = i.actualOptions.interactivity) == null ? void 0 : r.modes.repulse;
  if (!n)
    return;
  const o = i.repulse ?? { particles: [] };
  if (o.finish || (o.count ?? (o.count = 0), o.count++, o.count === i.particles.count && (o.finish = !0)), o.clicking) {
    const a = i.retina.repulseModeDistance;
    if (!a || a < ll)
      return;
    const l = Math.pow(a / Zb, Kb), u = t.mouse.clickPosition;
    if (u === void 0)
      return;
    const h = i.particles.grid.queryCircle(u, l, (p) => this.isEnabled(t, p)), f = l * n.speed;
    for (const p of h) {
      const g = p.position.x - u.x, v = p.position.y - u.y, x = g * g + v * v;
      if (x <= l) {
        b(this, lt, Al).call(this, p), o.particles.push(p);
        const M = x > ll ? 1 / Math.sqrt(x) : ul, P = x > ll ? f / x : ul;
        c(this, tn).x = g * M * P, c(this, tn).y = v * M * P, p.velocity.setTo(c(this, tn));
      }
    }
  } else if (o.clicking === !1) {
    for (const a of o.particles)
      a.velocity.setTo(a.initialVelocity);
    o.particles = [];
  }
}, Af = function(t) {
  const i = this.container, n = t.mouse.position, o = i.retina.repulseModeDistance;
  !o || o < ri || !n || b(this, lt, Fl).call(this, t, n, o, new je(n.x, n.y, o));
}, Fl = function(t, i, n, o, r) {
  var M;
  const a = this.container, l = a.particles.grid.query(o, (P) => this.isEnabled(t, P)), u = (M = a.actualOptions.interactivity) == null ? void 0 : M.modes.repulse;
  if (!u)
    return;
  const { easing: h, speed: f, factor: p, maxSpeed: g } = u, v = c(this, Zr).getEasing(h), x = ((r == null ? void 0 : r.speed) ?? f) * p;
  for (const P of l) {
    const C = P.position.x - i.x, k = P.position.y - i.y, O = Ah(C, k), E = Z(v(Jb - O / n) * x, ul, g);
    c(this, nn).x = O ? C / O * E : x, c(this, nn).y = O ? k / O * E : x, b(this, lt, Al).call(this, P), P.position.addTo(c(this, nn));
  }
}, Nf = function() {
  var r, a;
  const t = (a = (r = this.container.actualOptions.interactivity) == null ? void 0 : r.modes.repulse) == null ? void 0 : a.restore;
  if (!(t != null && t.enable) || !c(this, gi).size)
    return;
  const i = Date.now(), n = t.delay * He, o = Math.max(Qb, Math.min(ex, t.speed));
  for (const [l, u] of c(this, gi)) {
    if (c(this, sn).has(l))
      continue;
    if (l.destroyed) {
      c(this, gi).delete(l);
      continue;
    }
    const h = u.target;
    if (i - u.lastInteractionTime < n)
      continue;
    t.follow && l.options.move.enable && (h.x += l.velocity.x, h.y += l.velocity.y, h.z += l.velocity.z);
    const f = h.x - l.position.x, p = h.y - l.position.y, g = h.z - l.position.z;
    if (l.position.x += f * o, l.position.y += p * o, l.position.z += g * o, Math.abs(f) <= Ed && Math.abs(p) <= Ed) {
      l.position.x = h.x, l.position.y = h.y, l.position.z = h.z, c(this, gi).delete(l);
      continue;
    }
  }
}, qf = function(t, i, n) {
  var l;
  const o = this.container, r = (l = o.actualOptions.interactivity) == null ? void 0 : l.modes.repulse;
  if (!r)
    return;
  const a = Gt().querySelectorAll(i);
  a.length && a.forEach((u) => {
    const h = u, f = o.retina.pixelRatio, p = {
      x: (h.offsetLeft + h.offsetWidth * z) * f,
      y: (h.offsetTop + h.offsetHeight * z) * f
    }, g = h.offsetWidth * z * f, v = n.type === Vn.circle ? new je(p.x, p.y, g) : new ai(h.offsetLeft * f, h.offsetTop * f, h.offsetWidth * f, h.offsetHeight * f), x = r.divs, M = Pf(x, h);
    b(this, lt, Fl).call(this, t, p, g, v, M);
  });
}, Al = function(t) {
  var r, a;
  c(this, sn).add(t);
  const i = (a = (r = this.container.actualOptions.interactivity) == null ? void 0 : r.modes.repulse) == null ? void 0 : a.restore;
  if (!(i != null && i.enable))
    return;
  const n = Date.now();
  let o = c(this, gi).get(t);
  o || (o = {
    target: t.position.copy(),
    lastInteractionTime: n
  }, c(this, gi).set(t, o)), o.lastInteractionTime = n, i.follow && t.options.move.enable && (o.target.x += t.velocity.x, o.target.y += t.velocity.y, o.target.z += t.velocity.z);
};
async function ix(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var i;
    vt(e);
    const t = e.pluginManager;
    (i = t.addInteractor) == null || i.call(t, "externalRepulse", (n) => Promise.resolve(new tx(t, n)));
  });
}
class sx {
  constructor() {
    d(this, "factor", 3);
    d(this, "radius", 200);
  }
  load(e) {
    R(e) || (w(this, "factor", e.factor), w(this, "radius", e.radius));
  }
}
class nx {
  constructor() {
    d(this, "enabled", !1);
    d(this, "id", "slow");
    d(this, "priority", 100);
    d(this, "speedFactor", 1);
  }
}
const Id = "slow";
var Lo, is;
class ox extends Qt {
  constructor(t) {
    super(t);
    y(this, Lo);
    y(this, is, /* @__PURE__ */ new WeakMap());
    m(this, Lo, 0);
  }
  get maxDistance() {
    return c(this, Lo);
  }
  clear(t, i, n) {
    const o = c(this, is).get(t);
    o != null && o.enabled && !n || (t.removeModifier(Id), c(this, is).delete(t));
  }
  getOrCreateModifier(t) {
    let i = c(this, is).get(t);
    return i || (i = new nx(), c(this, is).set(t, i)), t.getModifier(i.id) !== i && t.addModifier(i), i;
  }
  init() {
    var n;
    const t = this.container, i = (n = t.actualOptions.interactivity) == null ? void 0 : n.modes.slow;
    i && (m(this, Lo, i.radius), t.retina.slowModeRadius = i.radius * t.retina.pixelRatio);
  }
  interact() {
  }
  isEnabled(t, i) {
    var a;
    const n = this.container, o = t.mouse, r = (a = (i == null ? void 0 : i.interactivity) ?? n.actualOptions.interactivity) == null ? void 0 : a.events;
    return !!(r != null && r.onHover.enable) && !!o.position && me(Id, r.onHover.mode);
  }
  loadModeOptions(t, ...i) {
    We(t, "slow", sx, ...i);
  }
  reset(t, i) {
    var x;
    const n = c(this, is).get(i);
    n && (n.enabled = !1);
    const o = this.container, r = o.actualOptions, a = t.mouse.position, l = o.retina.slowModeRadius, u = (x = r.interactivity) == null ? void 0 : x.modes.slow;
    if (!u || !l || l < ri || !a)
      return;
    const h = i.getPosition(), f = Sa(a, h), p = f / l, g = u.factor;
    if (f > l)
      return;
    const v = this.getOrCreateModifier(i);
    v.enabled = !0, v.speedFactor = p / g;
  }
}
Lo = new WeakMap(), is = new WeakMap();
async function rx(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "externalSlow", (n) => Promise.resolve(new ox(n)));
  });
}
const Bf = ["image", "images"], ax = 0, cx = 1, lx = /(#(?:[0-9a-f]{2}){2,4}|(#[0-9a-f]{3})|(rgb|hsl)a?\((-?\d+%?[,\s]+){2,3}\s*[\d.]+%?\))|currentcolor/gi;
function ux(s, e, t, i = !1, n, o) {
  const { svgData: r } = s;
  if (!r)
    return "";
  const a = Er(e, i, t, n, o);
  if (r.includes("fill"))
    return r.replaceAll(lx, () => a);
  const l = r.indexOf(">");
  return `${r.substring(ax, l)} fill="${a}"${r.substring(l)}`;
}
async function Pu(s) {
  return new Promise((e) => {
    s.loading = !0;
    const t = new Image();
    s.element = t, t.addEventListener("load", () => {
      s.loading = !1, e();
    }), t.addEventListener("error", () => {
      s.element = void 0, s.error = !0, s.loading = !1, Ui().error(`Error loading image: ${s.source}`), e();
    }), t.src = s.source;
  });
}
async function dx(s) {
  if (s.type !== "svg") {
    await Pu(s);
    return;
  }
  s.loading = !0;
  const e = await fetch(s.source);
  e.ok ? s.svgData = await e.text() : (Ui().error("Image not found"), s.error = !0), s.loading = !1;
}
function hx(s, e, t, i, n = !1, o, r) {
  var u;
  const a = ux(s, t, ((u = i.opacity) == null ? void 0 : u.value) ?? cx, n, o, r), l = {
    color: t,
    data: {
      ...s,
      svgData: a
    },
    loaded: !1,
    ratio: e.width / e.height,
    replaceColor: e.replaceColor,
    source: e.src
  };
  return new Promise((h) => {
    const f = new Blob([a], { type: "image/svg+xml" }), p = URL.createObjectURL(f), g = new Image();
    g.addEventListener("load", () => {
      l.loaded = !0, l.element = g, h(l), URL.revokeObjectURL(p);
    });
    const v = async () => {
      URL.revokeObjectURL(p);
      const x = {
        ...s,
        error: !1,
        loading: !0
      };
      await Pu(x), l.loaded = !0, l.element = x.element, h(l);
    };
    g.addEventListener("error", () => void v()), g.src = p;
  });
}
const ec = {
  imageCollectionNotFound: "TSP-2001",
  imageSourceNotFound: "TSP-2002",
  imageNotFound: "TSP-2003",
  imageShapeNotInitialized: "TSP-2004"
}, fx = 12;
var Kr, yi, vc;
class px {
  constructor(e, t) {
    y(this, Kr);
    y(this, yi);
    y(this, vc, async (e, t) => {
      if (!c(this, yi).loadImage)
        throw new Error(ct(ec.imageShapeNotInitialized));
      await c(this, yi).loadImage(e, {
        name: t.name,
        replaceColor: t.replaceColor,
        src: t.src
      });
    });
    m(this, yi, e), m(this, Kr, t);
  }
  draw(e) {
    const { context: t, radius: i, particle: n, opacity: o } = e, r = n.image, a = r == null ? void 0 : r.element;
    if (r) {
      if (t.globalAlpha = o, a) {
        const l = r.ratio, u = {
          x: -i,
          y: -i
        }, h = i * X;
        t.drawImage(a, u.x, u.y, h, h / l);
      }
      t.globalAlpha = Pa;
    }
  }
  getSidesCount() {
    return fx;
  }
  async init(e) {
    const t = e.actualOptions;
    if (!t.preload || !c(this, yi).loadImage)
      return;
    const i = [];
    for (const n of t.preload)
      i.push(c(this, yi).loadImage(e, n));
    await Promise.all(i);
  }
  loadShape(e) {
    var r, a;
    const t = c(this, Kr);
    if (!e.shape || !Bf.includes(e.shape))
      return;
    const i = e.shapeData;
    if (!i)
      return;
    const n = (a = (r = c(this, yi)).getImages) == null ? void 0 : a.call(r, t);
    n != null && n.find((l) => l.name === i.name || l.source === i.src) || c(this, vc).call(this, t, i).then(() => {
      this.loadShape(e);
    });
  }
  particleInit(e, t) {
    var l, u;
    if (t.shape !== "image" && t.shape !== "images")
      return;
    const i = (u = (l = c(this, yi)).getImages) == null ? void 0 : u.call(l, e), n = t.shapeData;
    if (!n)
      return;
    const o = t.getFillColor(), r = i == null ? void 0 : i.find((h) => h.name === n.name || h.source === n.src);
    if (!r)
      return;
    const a = n.replaceColor;
    if (r.loading) {
      setTimeout(() => {
        this.particleInit(e, t);
      });
      return;
    }
    (async () => {
      let h;
      r.svgData && o ? h = await hx(r, n, o, t, e.hdr, e.peakNits, e.hdrMode) : h = {
        color: o,
        data: r,
        element: r.element,
        loaded: !0,
        ratio: n.width && n.height ? n.width / n.height : r.ratio ?? ho,
        replaceColor: a,
        source: n.src
      }, h.ratio || (h.ratio = 1);
      const f = n.close ?? t.shapeClose, p = {
        image: h,
        close: f
      };
      t.image = p.image, t.shapeClose = p.close;
    })();
  }
}
Kr = new WeakMap(), yi = new WeakMap(), vc = new WeakMap();
class mx {
  constructor() {
    d(this, "height");
    d(this, "name");
    d(this, "replaceColor");
    d(this, "src", "");
    d(this, "width");
  }
  load(e) {
    R(e) || (w(this, "height", e.height), w(this, "name", e.name), w(this, "replaceColor", e.replaceColor), w(this, "src", e.src), w(this, "width", e.width));
  }
}
var Jr;
class gx {
  constructor(e) {
    d(this, "id", "image-preloader");
    y(this, Jr);
    m(this, Jr, e);
  }
  async getPlugin(e) {
    const { ImagePreloaderInstance: t } = await Promise.resolve().then(() => A0);
    return new t(c(this, Jr), e);
  }
  loadOptions(e, t, i) {
    if (!(i != null && i.preload))
      return;
    t.preload ?? (t.preload = []);
    const n = t.preload;
    for (const o of i.preload) {
      const r = n.find((a) => a.name === o.name || a.src === o.src);
      if (r)
        r.load(o);
      else {
        const a = new mx();
        a.load(o), n.push(a);
      }
    }
  }
  needsPlugin() {
    return !0;
  }
}
Jr = new WeakMap();
const yx = 3;
function vx(s) {
  s.getImages ?? (s.getImages = (e) => {
    s.images ?? (s.images = /* @__PURE__ */ new Map());
    let t = s.images.get(e);
    return t || (t = [], s.images.set(e, t)), t;
  }), s.loadImage ?? (s.loadImage = async (e, t) => {
    if (!s.getImages)
      throw new Error(ct(ec.imageCollectionNotFound));
    if (!t.name && !t.src)
      throw new Error(ct(ec.imageSourceNotFound));
    s.images ?? (s.images = /* @__PURE__ */ new Map());
    const i = s.getImages(e);
    if (!i.some((n) => n.name === t.name || n.source === t.src))
      try {
        const n = {
          name: t.name ?? t.src,
          source: t.src,
          type: t.src.substring(t.src.length - yx),
          error: !1,
          loading: !0,
          replaceColor: t.replaceColor,
          ratio: t.width && t.height ? t.width / t.height : void 0
        };
        i.push(n), s.images.set(e, i);
        let o;
        t.replaceColor ? o = dx : o = Pu, await o(n);
      } catch {
        throw new Error(ct(ec.imageNotFound, t.name ?? t.src));
      }
  });
}
async function bx(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    vx(e), e.pluginManager.addPlugin(new gx(e)), e.pluginManager.addShape(Bf, (t) => Promise.resolve(new px(e, t)));
  });
}
class xx extends Un {
  constructor() {
    super(...arguments);
    d(this, "sync", !1);
  }
  load(t) {
    R(t) || (super.load(t), w(this, "sync", t.sync));
  }
}
class wx extends Un {
  constructor() {
    super(...arguments);
    d(this, "sync", !1);
  }
  load(t) {
    R(t) || (super.load(t), w(this, "sync", t.sync));
  }
}
class Mx {
  constructor() {
    d(this, "count", 0);
    d(this, "delay", new xx());
    d(this, "duration", new wx());
  }
  load(e) {
    R(e) || (w(this, "count", e.count), this.delay.load(e.delay), this.duration.load(e.duration));
  }
}
const eo = 0, Px = -1, zd = 0, Ld = 0;
function Cx(s, e, t) {
  if (!s.life)
    return;
  const i = s.life;
  let n = !1;
  if (s.spawning)
    if (i.delayTime += e.value, i.delayTime >= s.life.delay)
      n = !0, s.spawning = !1, i.delayTime = eo, i.time = eo;
    else
      return;
  if (i.duration === Px || (n ? i.time = eo : i.time += e.value, i.time < i.duration))
    return;
  if (i.time = eo, s.life.count > zd && s.life.count--, s.life.count === zd) {
    s.destroy();
    return;
  }
  const o = Nn(Ld, t.width), r = Nn(Ld, t.height);
  s.position.x = Ei(o), s.position.y = Ei(r), s.spawning = !0, i.delayTime = eo, i.time = eo, s.reset();
  const a = s.options.life;
  a && (i.delay = T(a.delay.value) * He, i.duration = T(a.duration.value) * He);
}
const As = 0, Fd = 1, Ad = -1;
var Fo;
class Sx {
  constructor(e) {
    y(this, Fo);
    m(this, Fo, e);
  }
  init(e) {
    const t = c(this, Fo), i = e.options, n = i.life;
    if (!n)
      return;
    const o = n.delay.sync ? Fd : ue(), r = n.duration.sync ? Fd : ue();
    e.life = {
      delay: t.retina.reduceFactor ? T(n.delay.value) * o / t.retina.reduceFactor * He : As,
      delayTime: As,
      duration: t.retina.reduceFactor ? T(n.duration.value) * r / t.retina.reduceFactor * He : As,
      time: As,
      count: n.count
    }, e.life.duration <= As && (e.life.duration = Ad), e.life.count <= As && (e.life.count = Ad), e.spawning = e.life.delay > As;
  }
  isEnabled(e) {
    return !e.destroyed;
  }
  loadOptions(e, ...t) {
    We(e, "life", Mx, ...t);
  }
  update(e, t) {
    !this.isEnabled(e) || !e.life || Cx(e, t, c(this, Fo).canvas.size);
  }
}
Fo = new WeakMap();
async function kx(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("life", (t) => Promise.resolve(new Sx(t)));
  });
}
function Tx(s) {
  const { context: e, particle: t, radius: i } = s, n = t.shapeData, o = 0;
  e.moveTo(-i, o), e.lineTo(i, o), e.lineCap = (n == null ? void 0 : n.cap) ?? "butt";
}
const _x = 1;
class Ox {
  draw(e) {
    Tx(e);
  }
  getSidesCount() {
    return _x;
  }
}
async function Dx(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["line"], () => Promise.resolve(new Ox()));
  });
}
class Rx {
  constructor() {
    d(this, "distance", 200);
    d(this, "enable", !1);
    d(this, "rotate");
    this.rotate = {
      x: 3e3,
      y: 3e3
    };
  }
  load(e) {
    if (!R(e) && (K(this, "distance", e.distance), w(this, "enable", e.enable), e.rotate)) {
      const t = e.rotate.x;
      t !== void 0 && (this.rotate.x = t);
      const i = e.rotate.y;
      i !== void 0 && (this.rotate.y = i);
    }
  }
}
const Nd = 1e3, Ex = 1;
var on;
class Ix extends Mu {
  constructor(t) {
    super(t);
    y(this, on);
    m(this, on, 0);
  }
  get maxDistance() {
    return c(this, on);
  }
  clear() {
  }
  init() {
  }
  interact(t) {
    var a, l;
    if (!((a = t.options.attract) != null && a.enable))
      return;
    const i = this.container;
    if (R(t.attractDistance)) {
      const u = T(t.options.attract.distance);
      u > c(this, on) && m(this, on, u), t.attractDistance = u * i.retina.pixelRatio;
    }
    const n = t.attractDistance, o = t.getPosition(), r = i.particles.grid.queryCircle(o, n);
    for (const u of r) {
      if (t === u || !((l = u.options.attract) != null && l.enable) || u.destroyed || u.spawning)
        continue;
      const h = u.getPosition(), f = o.x - h.x, p = o.y - h.y, g = t.options.attract.rotate, v = f / (g.x * Nd), x = p / (g.y * Nd), M = u.size.value / t.size.value, P = Ex / M;
      t.velocity.x -= v * M, t.velocity.y -= x * M, u.velocity.x += v * P, u.velocity.y += x * P;
    }
  }
  isEnabled(t) {
    var i;
    return ((i = t.options.attract) == null ? void 0 : i.enable) ?? !1;
  }
  loadParticlesOptions(t, ...i) {
    We(t, "attract", Rx, ...i);
  }
  reset() {
  }
}
on = new WeakMap();
async function zx(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "particlesAttract", (n) => Promise.resolve(new Ix(n)));
  });
}
var Bi;
(function(s) {
  s.absorb = "absorb", s.bounce = "bounce", s.destroy = "destroy", s.fluid = "fluid";
})(Bi || (Bi = {}));
class Lx {
  constructor() {
    d(this, "speed", 2);
  }
  load(e) {
    R(e) || w(this, "speed", e.speed);
  }
}
class Fx {
  constructor() {
    d(this, "maxForce", 2.5);
    d(this, "maxNeighbors", 64);
    d(this, "nearStiffness", 0.5);
    d(this, "radius", 30);
    d(this, "restDensity", 3);
    d(this, "stiffness", 0.5);
  }
  load(e) {
    R(e) || (K(this, "maxForce", e.maxForce), w(this, "maxNeighbors", e.maxNeighbors), K(this, "nearStiffness", e.nearStiffness), K(this, "radius", e.radius), K(this, "restDensity", e.restDensity), K(this, "stiffness", e.stiffness));
  }
}
class Ax {
  constructor() {
    d(this, "enable", !0);
    d(this, "retries", 0);
  }
  load(e) {
    R(e) || (w(this, "enable", e.enable), w(this, "retries", e.retries));
  }
}
class Nx {
  constructor() {
    d(this, "absorb", new Lx());
    d(this, "bounce", new Xh());
    d(this, "enable", !1);
    d(this, "fluid", new Fx());
    d(this, "maxSpeed", 50);
    d(this, "mode", Bi.bounce);
    d(this, "overlap", new Ax());
  }
  load(e) {
    R(e) || (this.absorb.load(e.absorb), this.bounce.load(e.bounce), w(this, "enable", e.enable), this.fluid.load(e.fluid), K(this, "maxSpeed", e.maxSpeed), w(this, "mode", e.mode), this.overlap.load(e.overlap));
  }
}
const qx = 0.15, qd = 0.1, Bx = 5, ja = z, dl = 1e-4, Vx = 3, $x = 3;
function Ux(s, e, t, i) {
  s.x < e ? s.x += (e - s.x) * ja : s.x > t && (s.x -= (s.x - t) * ja), s.y < e ? s.y += (e - s.y) * ja : s.y > i && (s.y -= (s.y - i) * ja);
}
function Bd(s, e, t, i) {
  s.x < e ? s.x = e : s.x > t && (s.x = t), s.y < e ? s.y = e : s.y > i && (s.y = i);
}
var vi, Qr, ea, Ni, ta, ia, ci, Vf, $f, Uf, Nl;
class Hx {
  constructor() {
    y(this, ci);
    y(this, vi, rt.origin);
    y(this, Qr);
    y(this, ea, Vs);
    y(this, Ni, []);
    y(this, ta);
    y(this, ia, nt);
    m(this, Qr, (e) => {
      var o;
      const t = c(this, ta), i = e;
      if (!t || c(this, Ni).length >= c(this, ea) || i === t || i.destroyed || i.spawning || !((o = i.options.collisions) != null && o.enable) || i.options.collisions.mode !== Bi.fluid)
        return !1;
      const n = t.getRadius();
      return Math.abs(Math.round(c(this, ia)) - Math.round(i.getPosition().z)) <= n + i.getRadius();
    });
  }
  separateOverlaps(e, t, i, n, o) {
    const r = c(this, Ni), a = e.position;
    a.setTo(t);
    for (let l = 0; l < $x; l++)
      for (const u of r)
        b(this, ci, Uf).call(this, e, u);
    i !== void 0 && n !== void 0 && o !== void 0 && Bd(a, i, n, o);
  }
  solve(e, t) {
    const i = t.options.collisions;
    if (!i)
      return;
    const n = i.fluid, o = e.retina.pixelRatio, r = T(n.radius) * o, a = r * Math.abs(r), l = T(n.stiffness), u = T(n.nearStiffness), h = T(n.restDensity), f = T(n.maxForce), p = n.maxNeighbors, g = t.getRadius(), v = t.position, x = e.canvas.size, M = x.width > ri && x.height > ri, P = M ? g * qx : ri, C = x.width - P, k = x.height - P, O = c(this, Ni);
    m(this, ta, t), m(this, ea, p), m(this, ia, t.getPosition().z), b(this, ci, Nl).call(this, e, t, r, p);
    for (let E = 0; E < Vx; E++) {
      const _ = t.getPosition();
      let ne = 0, A = 0;
      for (const ge of O) {
        const ke = Sa(_, ge.getPosition()), Xe = fe - ke / r, Fe = Xe * Xe;
        ne += Fe, A += Fe * Xe;
      }
      const oe = (ne - h) * l * z, re = A * u * z;
      M && Ux(v, P, C, k);
      for (const ge of O) {
        const ke = ge.getPosition(), Xe = ke.x - _.x, Fe = ke.y - _.y, ye = Xe * Xe + Fe * Fe;
        if (ye > a)
          continue;
        const be = Math.sqrt(ye), bt = fe - be / r, Ne = Z(oe + re * bt, -f, f), S = g + ge.getRadius(), H = Math.max(bt * Ne * z, S - be);
        if (be > dl) {
          const Re = wl / be;
          c(this, vi).x = Xe * Re * H, c(this, vi).y = Fe * Re * H;
        } else
          c(this, vi).x = (t.id + ge.id) % X === Vs ? fe : -fe, c(this, vi).y = nt, c(this, vi).multTo(H);
        v.x -= c(this, vi).x, v.y -= c(this, vi).y;
      }
    }
    b(this, ci, Nl).call(this, e, t, r, p), M && Bd(v, P, C, k), this.separateOverlaps(t, v, M ? P : void 0, C, k), b(this, ci, $f).call(this, t), M && b(this, ci, Vf).call(this, t, P, C, k);
  }
}
vi = new WeakMap(), Qr = new WeakMap(), ea = new WeakMap(), Ni = new WeakMap(), ta = new WeakMap(), ia = new WeakMap(), ci = new WeakSet(), Vf = function(e, t, i, n) {
  const o = e.position, r = e.velocity;
  (o.x <= t || o.x >= i) && (r.x = nt), (o.y <= t || o.y >= n) && (r.y = nt);
}, $f = function(e) {
  const t = c(this, Ni), i = e.position, n = e.velocity;
  let o = Vs;
  for (const r of t) {
    const a = r.getPosition(), l = i.x - a.x, u = i.y - a.y, h = l * l + u * u, f = e.getRadius() + r.getRadius();
    if (!(h >= f * f || h <= dl) && !(++o < Bx)) {
      n.x *= qd, n.y *= qd;
      return;
    }
  }
}, Uf = function(e, t) {
  const i = e.position, n = t.position, o = i.x - n.x, r = i.y - n.y, a = o * o + r * r, l = e.getRadius() + t.getRadius();
  if (!(a >= l * l))
    if (a > dl) {
      const u = Math.sqrt(a), h = wl / u, f = l - u;
      i.x += o * h * f, i.y += r * h * f;
    } else {
      const u = (e.id + t.id) % X === Vs ? fe : -fe;
      i.x += u * l;
    }
}, Nl = function(e, t, i, n) {
  c(this, Ni).length = 0, !(i <= ri || n <= Vs) && e.particles.grid.queryCircle(t.getPosition(), i, c(this, Qr), c(this, Ni));
};
const jx = 0;
function Vd(s, e, t, i, n, o) {
  if (!s.options.collisions || !t.options.collisions)
    return;
  const r = s.options.collisions.absorb.speed, a = Z(r * n.factor, jx, i);
  s.size.value = Math.sqrt(e * e + a * a), t.size.value -= a, t.size.value <= o && (t.size.value = 0, t.destroy());
}
function Wx(s, e, t, i) {
  const n = s.getRadius(), o = e.getRadius();
  !n && o ? s.destroy() : n && !o ? e.destroy() : n && o && (n >= o ? Vd(s, n, e, o, t, i) : Vd(e, o, s, n, t, i));
}
const Xx = 1e-6, Gx = 1e-4, Yx = 1, $d = (s) => {
  if (!s.options.collisions)
    return;
  s.collisionMaxSpeed ?? (s.collisionMaxSpeed = T(s.options.collisions.maxSpeed));
  const e = s.collisionMaxSpeed;
  s.velocity.getLengthSq() > e * Math.abs(e) && (s.velocity.length = e);
};
function Hf(s, e) {
  const t = s.getMass(), i = e.getMass(), n = t * s.velocity.getLengthSq() + i * e.velocity.getLengthSq();
  qh(Cl(s), Cl(e));
  const o = s.velocity.getLengthSq(), r = e.velocity.getLengthSq(), a = t * o + i * r;
  if (a > n * Xx) {
    const l = Math.sqrt(n / a);
    Math.abs(l - Yx) > Gx && (s.velocity.length = Math.sqrt(o) * l, e.velocity.length = Math.sqrt(r) * l);
  }
  $d(s), $d(e);
}
function Zx(s, e) {
  !s.unbreakable && !e.unbreakable && Hf(s, e);
  const t = s.getRadius(), i = e.getRadius();
  !t && i ? s.destroy() : t && !i ? e.destroy() : t && i && (s.getRadius() >= e.getRadius() ? e : s).destroy();
}
function Kx(s, e, t, i) {
  if (!(!s.options.collisions || !e.options.collisions))
    switch (s.options.collisions.mode) {
      case Bi.absorb: {
        Wx(s, e, t, i);
        break;
      }
      case Bi.bounce: {
        Hf(s, e);
        break;
      }
      case Bi.destroy: {
        Zx(s, e);
        break;
      }
      case Bi.fluid:
        break;
    }
}
var sa, rn;
class Jx extends Mu {
  constructor(t) {
    super(t);
    y(this, sa);
    y(this, rn);
    m(this, sa, new Hx()), m(this, rn, 0);
  }
  get maxDistance() {
    return c(this, rn);
  }
  clear() {
  }
  init() {
  }
  interact(t, i, n) {
    var h;
    if (t.destroyed || t.spawning)
      return;
    const o = t.options.collisions;
    if (!(o != null && o.enable))
      return;
    if (o.mode === Bi.fluid) {
      const f = T(o.fluid.radius);
      f > c(this, rn) && m(this, rn, f), c(this, sa).solve(this.container, t);
      return;
    }
    const r = this.container, a = t.getPosition(), l = t.getRadius(), u = r.particles.grid.queryCircle(a, l * X);
    for (const f of u) {
      if (t === f || !((h = f.options.collisions) != null && h.enable) || o.mode !== f.options.collisions.mode || f.destroyed || f.spawning)
        continue;
      const p = f.getPosition(), g = f.getRadius();
      if (l < g || l === g && t.id > f.id)
        continue;
      const v = l + g;
      v < 0 || Math.abs(Math.round(a.z) - Math.round(p.z)) > v || Ca(a, p) > v * v || Kx(t, f, n, r.retina.pixelRatio);
    }
  }
  isEnabled(t) {
    var i;
    return !!((i = t.options.collisions) != null && i.enable);
  }
  loadParticlesOptions(t, ...i) {
    We(t, "collisions", Nx, ...i);
  }
  reset(t, i) {
  }
}
sa = new WeakMap(), rn = new WeakMap();
const Qx = {
  overlapNotPlaced: "TSP-4001"
};
class ew {
  constructor() {
    d(this, "id", "overlap");
  }
  async getPlugin(e) {
    const { OverlapPluginInstance: t } = await Promise.resolve().then(() => B0);
    return new t(e);
  }
  loadOptions() {
  }
  needsPlugin() {
    return !0;
  }
}
async function tw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var t, i;
    vt(e), e.pluginManager.addPlugin(new ew()), (i = (t = e.pluginManager).addInteractor) == null || i.call(t, "particlesCollisions", (n) => Promise.resolve(new Jx(n)));
  });
}
var an;
class iw extends je {
  constructor(t, i, n, o) {
    super(t, i, n);
    y(this, an);
    m(this, an, o);
  }
  contains(t) {
    const i = this.position, n = t.x - i.x, o = t.y - i.y, r = n * n, a = o * o, l = this.radius * this.radius;
    if (r + a <= l)
      return !0;
    const { width: u, height: h } = c(this, an), f = t.x - u - i.x, p = t.x + u - i.x, g = t.y - h - i.y, v = t.y + h - i.y;
    return Math.min(r, f * f, p * p) + Math.min(a, g * g, v * v) <= l;
  }
  intersects(t) {
    if (super.intersects(t))
      return !0;
    const { width: i, height: n } = c(this, an), o = t.position, r = [
      { x: -i, y: 0 },
      { x: i, y: 0 },
      { x: 0, y: -n },
      { x: 0, y: n },
      { x: -i, y: -n },
      { x: i, y: n },
      { x: -i, y: n },
      { x: i, y: -n }
    ];
    for (const a of r) {
      const l = { x: o.x + a.x, y: o.y + a.y };
      let u;
      if (t instanceof je)
        u = new je(l.x, l.y, t.radius);
      else {
        const h = t;
        u = new ai(l.x, l.y, h.size.width, h.size.height);
      }
      if (super.intersects(u))
        return !0;
    }
    return !1;
  }
  query(t) {
    const { x: i, y: n } = this.position, { width: o, height: r } = c(this, an), a = this.radius, l = i - a <= q.x, u = i + a >= o, h = n - a <= q.y, f = n + a >= r;
    if (!l && !u && !h && !f)
      return t.query(this);
    const p = [q.x], g = [q.y];
    l && p.push(o), u && p.push(-o), h && g.push(r), f && g.push(-r);
    const v = /* @__PURE__ */ new Set();
    for (const x of p)
      for (const M of g)
        for (const P of t.queryCircle({ x: i + x, y: n + M }, a))
          v.add(P);
    return [...v];
  }
}
an = new WeakMap();
class sw {
  constructor() {
    d(this, "blur", 5);
    d(this, "color", new Yt());
    d(this, "enable", !1);
    this.color.value = "#000";
  }
  load(e) {
    R(e) || (w(this, "blur", e.blur), this.color = Yt.create(this.color, e.color), w(this, "enable", e.enable));
  }
}
class nw {
  constructor() {
    d(this, "color");
    d(this, "enable", !1);
    d(this, "frequency", 1);
    d(this, "opacity");
  }
  load(e) {
    R(e) || (e.color !== void 0 && (this.color = Yt.create(this.color, e.color)), w(this, "enable", e.enable), w(this, "frequency", e.frequency), w(this, "opacity", e.opacity));
  }
}
class ow {
  constructor() {
    d(this, "blink", !1);
    d(this, "color", new Yt());
    d(this, "consent", !1);
    d(this, "distance", 100);
    d(this, "enable", !1);
    d(this, "frequency", 1);
    d(this, "id");
    d(this, "opacity", 1);
    d(this, "shadow", new sw());
    d(this, "triangles", new nw());
    d(this, "warp", !1);
    d(this, "width", 1);
    this.color.value = "#fff";
  }
  load(e) {
    R(e) || (w(this, "id", e.id), w(this, "blink", e.blink), this.color = Yt.create(this.color, e.color), w(this, "consent", e.consent), w(this, "distance", e.distance), w(this, "enable", e.enable), w(this, "frequency", e.frequency), w(this, "opacity", e.opacity), this.shadow.load(e.shadow), this.triangles.load(e.triangles), w(this, "width", e.width), w(this, "warp", e.warp));
  }
}
const rw = 1, aw = 0;
function cw(s, e, t) {
  const i = Math.abs(s), n = Math.abs(e), o = Math.min(i, t.width - i), r = Math.min(n, t.height - n);
  return o * o + r * r;
}
var cn, na, fr, jf, Wf;
class lw extends Mu {
  constructor(t, i) {
    super(i);
    y(this, fr);
    y(this, cn);
    y(this, na);
    m(this, na, t), m(this, cn, 0);
  }
  get maxDistance() {
    return c(this, cn);
  }
  clear() {
  }
  init() {
    this.container.particles.linksColor = void 0, this.container.particles.linksColors = /* @__PURE__ */ new Map();
  }
  interact(t) {
    if (!t.options.links)
      return;
    t.links = [], t.linksDistance && t.linksDistance > c(this, cn) && m(this, cn, t.linksDistance);
    const i = t.getPosition(), n = this.container, o = n.canvas.size;
    if (i.x < q.x || i.y < q.y || i.x > o.width || i.y > o.height)
      return;
    const r = t.options.links, a = r.opacity, l = t.retina.linksDistance ?? aw, u = l * Math.abs(l), h = r.warp, f = h ? new iw(i.x, i.y, l, o).query(n.particles.grid) : n.particles.grid.queryCircle(i, l);
    for (const p of f) {
      const g = p.options.links;
      if (t === p || !(g != null && g.enable) || r.id !== g.id || p.spawning || p.destroyed || !p.links || t.links.some((_) => _.destination === p) || p.links.some((_) => _.destination === t))
        continue;
      const v = p.getPosition();
      if (v.x < q.x || v.y < q.y || v.x > o.width || v.y > o.height)
        continue;
      const x = i.x - v.x, M = i.y - v.y, P = x * x + M * M, C = h && g.warp ? cw(x, M, o) : P, k = Math.min(P, C);
      if (k > u)
        continue;
      const O = Math.sqrt(k), E = (rw - O / l) * a;
      b(this, fr, Wf).call(this, t), t.links.push({
        destination: p,
        opacity: E,
        color: b(this, fr, jf).call(this, t, p),
        isWarped: C < P
      });
    }
  }
  isEnabled(t) {
    var i;
    return !!((i = t.options.links) != null && i.enable);
  }
  loadParticlesOptions(t, ...i) {
    We(t, "links", ow, ...i);
  }
  reset() {
  }
}
cn = new WeakMap(), na = new WeakMap(), fr = new WeakSet(), jf = function(t, i) {
  const n = this.container, o = t.options.links;
  if (!o)
    return;
  const r = o.id !== void 0 ? n.particles.linksColors.get(o.id) : n.particles.linksColor;
  return xu(t, i, r, n.hdr);
}, Wf = function(t) {
  if (!t.options.links)
    return;
  const i = this.container, n = t.options.links;
  let o = n.id === void 0 ? i.particles.linksColor : i.particles.linksColors.get(n.id);
  o || (o = cf(c(this, na), n.color, n.blink, n.consent), n.id === void 0 ? i.particles.linksColor = o : i.particles.linksColors.set(n.id, o));
};
var oa;
class uw {
  constructor(e) {
    d(this, "id", "links");
    y(this, oa);
    m(this, oa, e);
  }
  async getPlugin(e) {
    const { LinkInstance: t } = await Promise.resolve().then(() => j0);
    return new t(c(this, oa), e);
  }
  loadOptions() {
  }
  needsPlugin() {
    return !0;
  }
}
oa = new WeakMap();
async function dw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    var i;
    const t = e.pluginManager;
    vt(e), t.addPlugin(new uw(t)), (i = t.addInteractor) == null || i.call(t, "particlesLinks", (n) => Promise.resolve(new lw(t, n)));
  });
}
const Ud = /* @__PURE__ */ new Map(), hw = 0;
function fw(s) {
  const e = Ud.get(s);
  if (e)
    return e;
  const t = Ts / s, i = !!(s % X), n = (-Math.PI + (i ? hw : t)) * z, o = [];
  for (let r = 0; r < s; r++) {
    const a = n + r * t;
    o[r] = {
      x: Math.cos(a),
      y: Math.sin(a)
    };
  }
  return Ud.set(s, o), o;
}
function pw(s, e) {
  const { context: t, radius: i } = s, n = e.count.numerator / e.count.denominator, o = fw(n);
  t.beginPath();
  for (let r = 0; r < o.length; r++) {
    const a = o[r];
    if (!a)
      continue;
    const l = a.x * i, u = a.y * i;
    r ? t.lineTo(l, u) : t.moveTo(l, u);
  }
  t.closePath();
}
const mw = 5;
class Xf {
  draw(e) {
    const { particle: t, radius: i } = e, n = this.getSidesData(t, i);
    pw(e, n);
  }
  getSidesCount(e) {
    const t = e.shapeData;
    return Math.round(T((t == null ? void 0 : t.sides) ?? mw));
  }
}
const gw = 2.66, yw = 3;
class vw extends Xf {
  getSidesData(e, t) {
    const { sides: i } = e;
    return {
      count: {
        denominator: 1,
        numerator: i
      },
      length: t * gw / (i / yw)
    };
  }
}
const hl = 3, bw = 2.66, xw = 3;
class ww extends Xf {
  getSidesCount() {
    return hl;
  }
  getSidesData(e, t) {
    return {
      count: {
        denominator: 1,
        numerator: hl
      },
      length: t * bw / (hl / xw)
    };
  }
}
async function Mw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["polygon"], () => Promise.resolve(new vw()));
  });
}
async function Pw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["triangle"], () => Promise.resolve(new ww()));
  });
}
async function Cw(s) {
  s.checkVersion("4.6.0"), await Promise.all([
    Mw(s),
    Pw(s)
  ]);
}
class Sw {
  constructor() {
    d(this, "decay", 0);
    d(this, "enable", !1);
    d(this, "speed", 0);
    d(this, "sync", !1);
  }
  load(e) {
    R(e) || (w(this, "enable", e.enable), K(this, "speed", e.speed), K(this, "decay", e.decay), w(this, "sync", e.sync));
  }
}
class kw extends Un {
  constructor() {
    super(...arguments);
    d(this, "animation", new Sw());
    d(this, "direction", oi.clockwise);
    d(this, "path", !1);
  }
  load(t) {
    R(t) || (super.load(t), w(this, "direction", t.direction), this.animation.load(t.animation), w(this, "path", t.path));
  }
}
const Tw = 360;
var ra;
class _w {
  constructor(e) {
    y(this, ra);
    m(this, ra, e);
  }
  init(e) {
    const t = e.options.rotate;
    if (!t)
      return;
    e.rotate = {
      enable: t.animation.enable,
      value: En(T(t.value)),
      min: 0,
      max: Ts
    }, e.pathRotation = t.path;
    let i = t.direction;
    switch (i === oi.random && (i = Math.floor(ue() * X) > Ot ? oi.counterClockwise : oi.clockwise), i) {
      case oi.counterClockwise:
      case "counterClockwise":
        e.rotate.status = De.decreasing;
        break;
      case oi.clockwise:
        e.rotate.status = De.increasing;
        break;
    }
    const n = t.animation;
    n.enable && (e.rotate.decay = fe - T(n.decay), e.rotate.velocity = T(n.speed) / Tw * c(this, ra).retina.reduceFactor, n.sync || (e.rotate.velocity *= ue())), e.rotation = e.rotate.value;
  }
  isEnabled(e) {
    const t = e.options.rotate;
    return t ? !e.destroyed && !e.spawning && (!!t.value || t.animation.enable || t.path) : !1;
  }
  loadOptions(e, ...t) {
    We(e, "rotate", kw, ...t);
  }
  update(e, t) {
    this.isEnabled(e) && (e.isRotating = !!e.rotate, e.rotate && (wu(e, e.rotate, !1, qn.none, t), e.rotation = e.rotate.value));
  }
}
ra = new WeakMap();
async function Ow(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addParticleUpdater("rotate", (t) => Promise.resolve(new _w(t)));
  });
}
function Dw(s) {
  const { context: e, radius: t } = s, i = t * Math.SQRT1_2, n = i * X;
  e.rect(-i, -i, n, n);
}
const Rw = 4;
class Ew {
  draw(e) {
    Dw(e);
  }
  getSidesCount() {
    return Rw;
  }
}
async function Iw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["edge", "square"], () => Promise.resolve(new Ew()));
  });
}
const zw = 2, to = { x: 0, y: 0 };
function Lw(s) {
  const { context: e, particle: t, radius: i } = s, n = t.sides, o = t.starInset ?? zw;
  e.moveTo(to.x, to.y - i);
  for (let r = 0; r < n; r++)
    e.rotate(Math.PI / n), e.lineTo(to.x, to.y - i * o), e.rotate(Math.PI / n), e.lineTo(to.x, to.y - i);
}
const Fw = 2, Aw = 5;
class Nw {
  draw(e) {
    Lw(e);
  }
  getSidesCount(e) {
    const t = e.shapeData;
    return Math.round(T((t == null ? void 0 : t.sides) ?? Aw));
  }
  particleInit(e, t) {
    const i = t.shapeData;
    t.starInset = T((i == null ? void 0 : i.inset) ?? Fw);
  }
}
async function qw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register((e) => {
    e.pluginManager.addShape(["star"], () => Promise.resolve(new Nw()));
  });
}
async function Bw(s) {
  s.checkVersion("4.6.0"), await s.pluginManager.register(async (e) => {
    const t = async (i) => {
      await Av(i), await Promise.all([
        Nb(i),
        Wv(i),
        eb(i),
        cb(i),
        vb(i),
        Cb(i),
        zb(i),
        Bb(i),
        Hb(i),
        Xb(i),
        ix(i),
        rx(i),
        zx(i),
        tw(i),
        dw(i)
      ]);
    };
    await Promise.all([
      wv(e),
      t(e),
      Mv(e),
      kv(e),
      bx(e),
      Dx(e),
      Cw(e),
      Iw(e),
      qw(e),
      kx(e),
      mf(e),
      Ow(e)
    ]);
  });
}
const Vw = 2500, $w = 3600;
function K0(s) {
  const { mascots: e, mode: t, overlay: i } = s, n = t === "simple" || window.matchMedia("(prefers-reduced-motion: reduce)").matches || document.body.classList.contains("reduce-motion");
  performance.now();
  let o = !1, r = null, a = null, l = !1, u = !1;
  i.innerHTML = '<div class="jb-particles" id="jarvis-boot-particles"></div><div class="jb-stage"><div><div class="jb-logo" aria-label="JARVIS"></div><div class="jb-family"></div><div class="jb-sub" role="status">正在唤醒 AI 员工…</div></div></div><button type="button" class="jb-skip">跳过</button>';
  const h = i.querySelector(".jb-logo");
  "JARVIS".split("").forEach((A) => {
    const oe = document.createElement("span");
    oe.textContent = A, h.appendChild(oe);
  });
  const f = i.querySelector(".jb-family"), p = Math.min(window.innerWidth * 0.115, 84), g = 6, v = 7 * p + 6 * g, x = 2 * p + g;
  f.style.width = v + "px", f.style.height = x + "px";
  const M = e.slice(0, 14).map((A, oe) => {
    const re = document.createElement("img");
    re.src = A, re.alt = "";
    const ge = oe % 7 * (p + g), ke = Math.floor(oe / 7) * (p + g);
    return re.style.width = p + "px", re.style.height = p + "px", re.style.left = ge + "px", re.style.top = ke + "px", re.dataset.dx = String(v / 2 - p / 2 - ge), re.dataset.dy = String(x / 2 - p / 2 - ke), f.appendChild(re), re;
  }), P = i.querySelector(".jb-sub"), C = (A) => {
    o || (P.textContent = A);
  }, k = () => {
    if (!o) {
      o = !0;
      try {
        r == null || r.pause();
      } catch {
      }
      try {
        a == null || a.destroy();
      } catch {
      }
      i.classList.add("jb-done"), window.setTimeout(() => i.remove(), 220), document.removeEventListener("keydown", E);
    }
  }, O = () => {
    u && l && k();
  }, E = (A) => {
    A.key === "Escape" && k();
  };
  document.addEventListener("keydown", E), i.querySelector(".jb-skip").addEventListener(
    "click",
    k
  ), window.setTimeout(k, $w);
  const _ = new AbortController(), ne = window.setTimeout(
    () => _.abort(),
    Vw
  );
  return fetch("/v1/health", { signal: _.signal }).then((A) => {
    C(A.ok ? "后端已连接，点亮办公室…" : "后端未就绪，进入工作台…");
  }).catch(() => C("未连接后端，进入工作台…")).finally(() => {
    window.clearTimeout(ne), l = !0, O();
  }), n ? (h.querySelectorAll("span").forEach(
    (A) => A.style.opacity = "1"
  ), M.forEach((A) => A.style.opacity = "1"), window.setTimeout(() => {
    u = !0, O(), window.setTimeout(k, 800);
  }, 400), k) : ((async () => {
    try {
      await Bw(md), a = await md.load({
        id: "jarvis-boot-particles",
        options: {
          fpsLimit: 60,
          particles: {
            number: { value: 90, density: { enable: !0 } },
            color: { value: ["#8ecbff", "#ffe9a8", "#ffffff"] },
            opacity: { value: 0.85 },
            size: { value: { min: 1, max: 3 } },
            links: {
              enable: !0,
              distance: 130,
              color: "#8ecbff",
              opacity: 0.35,
              width: 1
            },
            move: {
              enable: !0,
              speed: 1.6,
              outModes: { default: "bounce" }
            }
          }
        }
      });
    } catch {
    }
    if (o) return;
    M.forEach((oe, re) => {
      oe.style.transform = `translate(${oe.dataset.dx}px,${oe.dataset.dy}px) rotate(${(re % 5 - 2) * 7}deg) scale(.9)`;
    });
    const A = zm({
      defaults: { ease: "outCubic" },
      onComplete: () => {
        u = !0, O();
      }
    });
    r = A, A.add(".jb-logo span", {
      opacity: [0, 1],
      translateY: [18, 0],
      delay: Uc(55),
      duration: 520,
      ease: "outBack(1.8)"
    }, 0).add(M, {
      opacity: [0, 1],
      duration: 260,
      delay: Uc(45)
    }, 350).add(M, {
      translateX: 0,
      translateY: 0,
      rotate: 0,
      scale: 1,
      delay: Uc(55, { grid: [7, 2], from: "center" }),
      duration: 780,
      ease: Fm({ stiffness: 150, damping: 14, mass: 0.9 })
    }, 1050).add(".jb-sub", { opacity: [0, 0.85], duration: 300 }, 1700).add(".jb-stage > div", {
      scale: [1, 1.03],
      duration: 380,
      ease: "inCubic"
    }, 2450);
  })(), k);
}
const Uw = 0, Hw = 1;
function jw(s, e, t) {
  const i = e[t];
  i !== void 0 && (s[t] = (s[t] ?? Ym) * i);
}
var bi, ln, ss, Mt, ns, xi, os, aa, rs, as, cs, ls, Ao, us, ds, bc, No, xc, F, Gf, Yf, Zf, Kf, Jf, Qf, ep, tp, ip, Ns, sp, np, op, ql, Bl, no;
class Ww {
  constructor(e, t, i) {
    y(this, F);
    y(this, bi);
    y(this, ln);
    y(this, ss);
    y(this, Mt);
    y(this, ns);
    y(this, xi);
    y(this, os);
    y(this, aa);
    y(this, rs);
    y(this, as);
    y(this, cs);
    y(this, ls);
    y(this, Ao);
    y(this, us);
    y(this, ds);
    y(this, bc, {});
    y(this, No, [void 0, void 0]);
    y(this, xc, {});
    m(this, Ao, e), m(this, xi, t), m(this, Mt, i), m(this, os, null), m(this, bi, null), m(this, ln, /* @__PURE__ */ new Set()), m(this, ds, []), m(this, us, []), m(this, ss, []), m(this, ns, []), m(this, rs, []), m(this, as, []), m(this, cs, []), m(this, ls, {
      0: [],
      1: [],
      2: [],
      3: [],
      4: [],
      5: [],
      6: [],
      7: []
    });
  }
  get settings() {
    return c(this, aa);
  }
  canvasClear() {
    c(this, xi).actualOptions.clear && this.draw((e) => {
      e.clearRect(q.x, q.y, c(this, Mt).size.width, c(this, Mt).size.height);
    });
  }
  clear() {
    var t, i;
    const e = /* @__PURE__ */ new Set();
    for (const n of c(this, ss))
      if (e.add(n), ((t = n.canvasClear) == null ? void 0 : t.call(n)) ?? !1)
        return n;
    for (const n of Object.values(ft))
      if (typeof n == "number") {
        for (const o of b(this, F, Ns).call(this, n))
          if (!e.has(o) && (e.add(o), ((i = o.canvasClear) == null ? void 0 : i.call(o)) ?? !1))
            return o;
      }
    this.canvasClear();
  }
  destroy() {
    this.stop(), m(this, bi, null), c(this, ln).clear(), m(this, ds, []), m(this, us, []), m(this, ss, []), m(this, ns, []), m(this, rs, []), m(this, as, []), m(this, cs, []);
    for (const e of Object.values(ft))
      typeof e == "number" && (c(this, ls)[e] = []);
  }
  draw(e) {
    const t = c(this, os);
    if (t)
      return e(t);
  }
  drawParticle(e, t) {
    if (e.spawning || e.destroyed)
      return;
    const i = e.getRadius();
    if (i <= Zm)
      return;
    const n = e.getFillColor(), o = e.getStrokeColor();
    let [r, a] = b(this, F, sp).call(this, e);
    if (r ?? (r = n), a ?? (a = o), !r && !a)
      return;
    const l = c(this, xi), u = e.options.zIndex, h = Oh - e.zIndexFactor, { fillOpacity: f, opacity: p, strokeOpacity: g } = e.getOpacity(), v = c(this, xc), x = c(this, bc), M = r ? Er(r, l.hdr, f * p, l.peakNits, l.hdrMode) : void 0, P = a ? Er(a, l.hdr, g * p, l.peakNits, l.hdrMode) : M;
    v.a = v.b = v.c = v.d = void 0, x.fill = M, x.stroke = P, this.draw((C) => {
      var k, O;
      for (const E of c(this, cs))
        (k = E.drawParticleSetup) == null || k.call(E, C, e, t);
      b(this, F, Yf).call(this, C, e, i, p, x, v), b(this, F, Jf).call(this, {
        container: l,
        context: C,
        particle: e,
        delta: t,
        colorStyles: x,
        radius: i * h ** u.sizeRate,
        opacity: p,
        transform: v
      }), b(this, F, Gf).call(this, e);
      for (const E of c(this, as))
        (O = E.drawParticleCleanup) == null || O.call(E, C, e, t);
    });
  }
  drawParticlePlugins(e, t) {
    this.draw((i) => {
      for (const n of c(this, rs))
        b(this, F, Qf).call(this, i, n, e, t);
    });
  }
  drawParticles(e) {
    const { particles: t, actualOptions: i } = c(this, xi);
    this.clear(), t.update(e), this.draw((n) => {
      var l, u, h, f, p;
      const o = c(this, Mt).size.width, r = c(this, Mt).size.height;
      if (c(this, bi))
        try {
          n.drawImage(c(this, bi), q.x, q.y, o, r);
        } catch {
          b(this, F, no).call(this, "background-element-draw-error", "Error drawing background element onto canvas");
        }
      const a = i.background;
      if (a.draw)
        try {
          a.draw(n, e);
        } catch {
          b(this, F, no).call(this, "background-draw-error", "Error in background.draw callback");
        }
      for (const g of b(this, F, Ns).call(this, ft.BackgroundMask))
        (l = g.canvasPaint) == null || l.call(g);
      for (const g of b(this, F, Ns).call(this, ft.CanvasSetup))
        (u = g.drawSettingsSetup) == null || u.call(g, n, e);
      for (const g of b(this, F, Ns).call(this, ft.PluginContent))
        (h = g.draw) == null || h.call(g, n, e);
      t.drawParticles(e);
      for (const g of b(this, F, Ns).call(this, ft.CanvasCleanup))
        (f = g.clearDraw) == null || f.call(g, n, e), (p = g.drawSettingsCleanup) == null || p.call(g, n, e);
    });
  }
  init() {
    this.initUpdaters(), this.initPlugins(), b(this, F, Bl).call(this), this.paint();
  }
  initPlugins() {
    m(this, ss, []), m(this, ns, []), m(this, rs, []), m(this, cs, []), m(this, as, []);
    for (const e of Object.values(ft))
      typeof e == "number" && (c(this, ls)[e] = []);
    b(this, F, op).call(this);
  }
  initUpdaters() {
    m(this, ds, []), m(this, us, []);
    for (const e of c(this, xi).particleUpdaters)
      e.afterDraw && c(this, us).push(e), (e.getColorStyles ?? e.getTransformValues ?? e.beforeDraw) && c(this, ds).push(e);
  }
  paint() {
    var t;
    let e = !1;
    for (const i of b(this, F, Ns).call(this, ft.BackgroundMask))
      if (e = ((t = i.canvasPaint) == null ? void 0 : t.call(i)) ?? !1, e)
        break;
    e || this.paintBase();
  }
  paintBase(e) {
    this.draw((t) => {
      t.fillStyle = e ?? "rgba(0,0,0,0)", t.fillRect(q.x, q.y, c(this, Mt).size.width, c(this, Mt).size.height);
    });
  }
  paintImage(e, t) {
    this.draw((i) => {
      if (!e)
        return;
      const n = i.globalAlpha;
      i.globalAlpha = t, i.drawImage(e, q.x, q.y, c(this, Mt).size.width, c(this, Mt).size.height), i.globalAlpha = n;
    });
  }
  setContext(e) {
    m(this, os, e), c(this, os) && (c(this, os).globalCompositeOperation = Th);
  }
  setContextSettings(e) {
    m(this, aa, e);
  }
  stop() {
    this.draw((e) => {
      e.clearRect(q.x, q.y, c(this, Mt).size.width, c(this, Mt).size.height);
    });
  }
  updateBackgroundElement() {
    b(this, F, Bl).call(this);
  }
}
bi = new WeakMap(), ln = new WeakMap(), ss = new WeakMap(), Mt = new WeakMap(), ns = new WeakMap(), xi = new WeakMap(), os = new WeakMap(), aa = new WeakMap(), rs = new WeakMap(), as = new WeakMap(), cs = new WeakMap(), ls = new WeakMap(), Ao = new WeakMap(), us = new WeakMap(), ds = new WeakMap(), bc = new WeakMap(), No = new WeakMap(), xc = new WeakMap(), F = new WeakSet(), Gf = function(e) {
  var t;
  for (const i of c(this, us))
    (t = i.afterDraw) == null || t.call(i, e);
}, Yf = function(e, t, i, n, o, r) {
  var a;
  for (const l of c(this, ds)) {
    if (l.getColorStyles) {
      const { fill: u, stroke: h } = l.getColorStyles(t, e, i, n);
      u && (o.fill = u), h && (o.stroke = h);
    }
    if (l.getTransformValues) {
      const u = l.getTransformValues(t);
      for (const h in u)
        jw(r, u, h);
    }
    (a = l.beforeDraw) == null || a.call(l, t);
  }
}, Zf = function(e, t) {
  if (!(e != null && e.drawAfter))
    return;
  const { particle: i } = t;
  i.effect && e.drawAfter(t);
}, Kf = function(e, t) {
  if (!(e != null && e.drawBefore))
    return;
  const { particle: i } = t;
  i.effect && e.drawBefore(t);
}, Jf = function(e) {
  var E;
  const { container: t, context: i, particle: n, delta: o, colorStyles: r, radius: a, opacity: l, transform: u } = e, { effectDrawers: h, shapeDrawers: f } = t, p = n.getPosition(), g = n.getTransformData(u), v = Ih, x = {
    x: p.x,
    y: p.y
  };
  i.setTransform(g.a, g.b, g.c, g.d, p.x, p.y), r.fill && (i.fillStyle = r.fill);
  const M = !!n.fillEnabled, P = n.strokeWidth ?? td;
  i.lineWidth = P, r.stroke && (i.strokeStyle = r.stroke);
  const C = {
    context: i,
    particle: n,
    radius: a,
    drawRadius: a * v,
    opacity: l,
    delta: o,
    pixelRatio: t.retina.pixelRatio,
    fill: M,
    stroke: P > td,
    transformData: g,
    position: { ...p },
    drawPosition: x,
    drawScale: v
  };
  for (const _ of t.plugins)
    (E = _.drawParticleTransform) == null || E.call(_, C);
  const k = n.effect ? h.get(n.effect) : void 0, O = n.shape ? f.get(n.shape) : void 0;
  b(this, F, Kf).call(this, k, C), b(this, F, ip).call(this, O, C), b(this, F, ep).call(this, O, C), b(this, F, tp).call(this, O, C), b(this, F, Zf).call(this, k, C), i.resetTransform();
}, Qf = function(e, t, i, n) {
  t.drawParticle && t.drawParticle(e, i, n);
}, ep = function(e, t) {
  if (!e)
    return;
  const { context: i, fill: n, particle: o, stroke: r } = t;
  o.shape && (i.beginPath(), e.draw(t), o.shapeClose && i.closePath(), n && i.fill(), r && i.stroke());
}, tp = function(e, t) {
  if (!(e != null && e.afterDraw))
    return;
  const { particle: i } = t;
  i.shape && e.afterDraw(t);
}, ip = function(e, t) {
  if (!(e != null && e.beforeDraw))
    return;
  const { particle: i } = t;
  i.shape && e.beforeDraw(t);
}, Ns = function(e) {
  return c(this, ls)[e];
}, sp = function(e) {
  let t, i;
  for (const n of c(this, ns))
    if (!t && n.particleFillColor && (t = Rr(c(this, Ao), n.particleFillColor(e))), !i && n.particleStrokeColor && (i = Rr(c(this, Ao), n.particleStrokeColor(e))), t && i)
      break;
  return c(this, No)[Uw] = t, c(this, No)[Hw] = i, c(this, No);
}, np = function(e) {
  const t = [
    [ft.BackgroundMask, !!e.canvasPaint],
    [ft.CanvasSetup, !!e.drawSettingsSetup],
    [ft.PluginContent, !!e.draw],
    [ft.CanvasCleanup, !!(e.clearDraw ?? e.drawSettingsCleanup)]
  ];
  for (const [i, n] of t)
    n && c(this, ls)[i].push(e);
}, op = function() {
  for (const e of c(this, xi).plugins)
    (e.particleFillColor ?? e.particleStrokeColor) && c(this, ns).push(e), e.drawParticle && c(this, rs).push(e), e.drawParticleSetup && c(this, cs).push(e), e.drawParticleCleanup && c(this, as).push(e), e.canvasClear && c(this, ss).push(e), b(this, F, np).call(this, e);
}, ql = function(e) {
  return typeof HTMLCanvasElement < "u" && e instanceof HTMLCanvasElement || typeof OffscreenCanvas < "u" && e instanceof OffscreenCanvas || typeof HTMLVideoElement < "u" && e instanceof HTMLVideoElement || typeof HTMLImageElement < "u" && e instanceof HTMLImageElement;
}, Bl = function() {
  const e = c(this, xi).actualOptions.background;
  if (m(this, bi, null), !!e.element)
    if (typeof e.element == "string") {
      if (typeof document < "u") {
        let t;
        try {
          t = document.querySelector(e.element);
        } catch {
          b(this, F, no).call(this, "background-element-invalid-selector", `Background element selector "${e.element}" is invalid`);
          return;
        }
        t && b(this, F, ql).call(this, t) ? m(this, bi, t) : t ? b(this, F, no).call(this, "background-element-not-supported", `Background element "${e.element}" is not a supported drawable element (canvas, video, or img)`) : b(this, F, no).call(this, "background-element-not-found", `Background element selector "${e.element}" not found`);
      }
    } else b(this, F, ql).call(this, e.element) && m(this, bi, e.element);
}, no = function(e, t) {
  c(this, ln).has(e) || (c(this, ln).add(e), Ui().warning(t));
};
const Hd = /* @__PURE__ */ new WeakMap(), Xw = (s) => {
  const e = Hd.get(s);
  if (e)
    return e;
  if (typeof s.transferControlToOffscreen != "function")
    throw new TypeError(ct(Qe.offscreenCanvasUnsupported));
  try {
    const t = s.transferControlToOffscreen();
    return Hd.set(s, t), t;
  } catch {
    throw new TypeError(ct(Qe.offscreenCanvasTransferFailed));
  }
}, Gw = (s) => typeof HTMLCanvasElement < "u" && s instanceof HTMLCanvasElement, Yw = (s) => {
  var t;
  if (!s)
    return;
  const e = s;
  return ((t = e.getContextAttributes) == null ? void 0 : t.call(e).colorSpace) ?? void 0;
};
function jd(s, e, t = !1) {
  if (!e)
    return;
  const i = s, n = i.style, o = /* @__PURE__ */ new Set();
  for (let r = 0; r < n.length; r++) {
    const a = n.item(r);
    a && o.add(a);
  }
  for (let r = 0; r < e.length; r++) {
    const a = e.item(r);
    a && o.add(a);
  }
  for (const r of o) {
    const a = e.getPropertyValue(r);
    a ? n.setProperty(r, a, t ? "important" : "") : n.removeProperty(r);
  }
}
var pt, un, dn, hn, ca, la, qo, hs, fn, Bo, se, rp, ap, Vl, cp, $l, Ul, Hl, jl, oo, lp;
class Zw {
  constructor(e, t) {
    y(this, se);
    d(this, "domElement");
    d(this, "render");
    d(this, "renderCanvas");
    d(this, "size");
    d(this, "zoom", Ih);
    y(this, pt);
    y(this, un);
    y(this, dn);
    y(this, hn);
    y(this, ca);
    y(this, la);
    y(this, qo);
    y(this, hs);
    y(this, fn);
    y(this, Bo);
    m(this, la, e), m(this, pt, t), this.render = new Ww(e, t, this), m(this, fn, {
      height: 0,
      width: 0
    });
    const i = t.retina.pixelRatio, n = c(this, fn);
    this.size = {
      height: n.height * i,
      width: n.width * i
    }, m(this, un, !1), m(this, hs, []), m(this, qo, "none");
  }
  destroy() {
    if (this.stop(), c(this, un)) {
      const e = this.domElement;
      e == null || e.remove(), this.domElement = void 0, this.renderCanvas = void 0;
    } else
      b(this, se, jl).call(this);
    this.render.destroy(), m(this, hs, []);
  }
  getZoomCenter() {
    const e = c(this, pt).retina.pixelRatio, { width: t, height: i } = this.size;
    return c(this, Bo) ? c(this, Bo) : {
      x: t * z / e,
      y: i * z / e
    };
  }
  init() {
    b(this, se, oo).call(this, (e) => {
      e.disconnect();
    }), m(this, hn, wg((e) => {
      for (const t of e)
        t.type === "attributes" && t.attributeName === "style" && b(this, se, Hl).call(this);
    })), this.resize(), b(this, se, $l).call(this), b(this, se, oo).call(this, (e) => {
      const t = this.domElement;
      !t || !(t instanceof Node) || e.observe(t, { attributes: !0 });
    }), this.initPlugins(), b(this, se, Vl).call(this), this.initBackground(), b(this, se, cp).call(this), this.render.init();
  }
  initBackground() {
    const e = c(this, pt), t = e.actualOptions, i = t.background, n = this.domElement;
    if (!n)
      return;
    const o = n.style, r = Bn(c(this, la), i.color);
    if (r) {
      const a = e.actualOptions.hdr;
      o.backgroundColor = Ta(r, e.hdr, i.opacity, a.peakNits, Dr(Pe, a.mode, Pe.standard));
    } else
      o.backgroundColor = "";
    o.backgroundImage = i.image || "", o.backgroundPosition = i.position || "", o.backgroundRepeat = i.repeat || "", o.backgroundSize = i.size || "";
  }
  initPlugins() {
    m(this, hs, []);
    for (const e of c(this, pt).plugins)
      e.resize && c(this, hs).push(e);
  }
  loadCanvas(e) {
    c(this, un) && this.domElement && this.domElement.remove();
    const t = Gw(e) ? e : void 0;
    this.domElement = t, m(this, un, t ? t.dataset[Zi] === "true" : !1), this.renderCanvas = t ? Xw(t) : e;
    const i = this.domElement;
    i && (i.ariaHidden = "true", m(this, ca, kg(i.style)));
    const n = c(this, fn), o = this.renderCanvas;
    i ? (n.height = i.offsetHeight, n.width = i.offsetWidth) : (n.height = o.height, n.width = o.width);
    const r = c(this, pt).retina.pixelRatio, a = this.size;
    o.height = a.height = n.height * r, o.width = a.width = n.width * r;
  }
  resize() {
    const e = this.domElement;
    if (!e)
      return !1;
    const t = c(this, pt), i = this.renderCanvas;
    if (i === void 0)
      return !1;
    const n = c(t.canvas, fn), o = {
      width: e.offsetWidth,
      height: e.offsetHeight
    }, r = t.retina.pixelRatio, a = {
      width: o.width * r,
      height: o.height * r
    };
    if (o.height === n.height && o.width === n.width && a.height === i.height && a.width === i.width)
      return !1;
    const l = { ...n };
    n.height = o.height, n.width = o.width;
    const u = this.size;
    return i.width = u.width = a.width, i.height = u.height = a.height, c(this, pt).started && t.particles.setResizeFactor({
      width: n.width / l.width,
      height: n.height / l.height
    }), !0;
  }
  setPointerEvents(e) {
    this.domElement && (m(this, qo, e), b(this, se, Hl).call(this));
  }
  setZoom(e, t) {
    this.zoom = e, m(this, Bo, t);
  }
  stop() {
    b(this, se, oo).call(this, (e) => {
      e.disconnect();
    }), m(this, hn, void 0), b(this, se, Ul).call(this), this.render.stop();
  }
  async windowResize() {
    if (!this.domElement || !this.resize())
      return;
    const e = c(this, pt), t = e.updateActualOptions();
    e.particles.setDensity(), b(this, se, ap).call(this), t && await e.refresh();
  }
}
pt = new WeakMap(), un = new WeakMap(), dn = new WeakMap(), hn = new WeakMap(), ca = new WeakMap(), la = new WeakMap(), qo = new WeakMap(), hs = new WeakMap(), fn = new WeakMap(), Bo = new WeakMap(), se = new WeakSet(), rp = function() {
  return c(this, pt).actualOptions.fullScreen.enable;
}, ap = function() {
  var e;
  for (const t of c(this, hs))
    (e = t.resize) == null || e.call(t);
}, Vl = function() {
  var o, r;
  const e = c(this, pt), t = e.actualOptions.hdr.enable && ((o = qa("(color-gamut: p3)")) == null ? void 0 : o.matches) && ((r = qa("(dynamic-range: high)")) == null ? void 0 : r.matches);
  e.hdrMode = Dr(Pe, e.actualOptions.hdr.mode, Pe.standard), e.peakNits = e.actualOptions.hdr.peakNits;
  const i = this.renderCanvas;
  if (!i) {
    e.hdr = t ?? !1;
    return;
  }
  this.render.setContextSettings({
    alpha: !0,
    desynchronized: !0,
    willReadFrequently: !1,
    ...t ? { colorSpace: "display-p3", colorType: "float16" } : { colorSpace: "srgb" }
  });
  let n;
  try {
    n = i.getContext("2d", this.render.settings);
  } catch {
    n = null;
  }
  if (t && !n) {
    const a = {
      alpha: !0,
      desynchronized: !0,
      willReadFrequently: !1,
      colorSpace: "srgb"
    };
    this.render.setContextSettings(a);
    try {
      n = i.getContext("2d", a);
    } catch {
      n = null;
    }
  }
  if (this.render.setContext(n), n) {
    const a = Yw(n);
    a !== void 0 && (e.hdr = a === "display-p3");
  }
}, cp = function() {
  b(this, se, Ul).call(this);
  const e = qa("(color-gamut: p3)"), t = qa("(dynamic-range: high)"), i = () => {
    b(this, se, Vl).call(this), this.initBackground();
  }, n = [];
  e && (e.addEventListener("change", i), n.push({ handler: i, mql: e })), t && (t.addEventListener("change", i), n.push({ handler: i, mql: t })), m(this, dn, n);
}, $l = function() {
  const e = this.domElement, t = c(this, pt).actualOptions;
  if (e) {
    c(this, se, rp) ? b(this, se, lp).call(this) : b(this, se, jl).call(this);
    for (const i in t.style) {
      if (!i || !(i in t.style))
        continue;
      const n = t.style[i];
      n && e.style.setProperty(i, n, "important");
    }
  }
}, Ul = function() {
  if (c(this, dn)) {
    for (const { handler: e, mql: t } of c(this, dn))
      t.removeEventListener("change", e);
    m(this, dn, void 0);
  }
}, Hl = function() {
  const e = this.domElement;
  if (!e)
    return;
  b(this, se, oo).call(this, (i) => {
    i.disconnect();
  }), b(this, se, $l).call(this), this.initBackground();
  const t = c(this, qo);
  e.style.pointerEvents = t, e.style.setProperty("pointer-events", t), b(this, se, oo).call(this, (i) => {
    e instanceof Node && i.observe(e, { attributes: !0 });
  });
}, jl = function() {
  const e = this.domElement, t = c(this, ca);
  !e || !t || jd(e, t, !0);
}, oo = function(e) {
  c(this, hn) && e(c(this, hn));
}, lp = function() {
  const e = this.domElement;
  e && jd(e, Tg(c(this, pt).actualOptions.fullScreen.zIndex), !0);
};
var fs, Vo, wi, Mi, Zt, up, Wl, Xl, dp;
class Kw {
  constructor(e) {
    y(this, Zt);
    y(this, fs);
    y(this, Vo);
    y(this, wi);
    y(this, Mi);
    m(this, fs, e), m(this, Vo, {
      visibilityChange: () => {
        b(this, Zt, up).call(this);
      },
      resize: () => {
        b(this, Zt, Wl).call(this);
      }
    });
  }
  addListeners() {
    b(this, Zt, Xl).call(this, !0);
  }
  removeListeners() {
    c(this, Mi) !== void 0 && (clearTimeout(c(this, Mi)), m(this, Mi, void 0)), b(this, Zt, Xl).call(this, !1);
  }
}
fs = new WeakMap(), Vo = new WeakMap(), wi = new WeakMap(), Mi = new WeakMap(), Zt = new WeakSet(), up = function() {
  const e = c(this, fs);
  e.actualOptions.pauseOnBlur && (Gt().hidden ? (e.pageHidden = !0, e.pause()) : (e.pageHidden = !1, e.animationStatus ? e.play(!0) : e.draw(!0)));
}, Wl = function() {
  c(this, Mi) && (clearTimeout(c(this, Mi)), m(this, Mi, void 0));
  const e = async () => {
    await c(this, fs).canvas.windowResize();
  };
  m(this, Mi, setTimeout(() => void e(), c(this, fs).actualOptions.resize.delay * He));
}, Xl = function(e) {
  const t = c(this, Vo);
  b(this, Zt, dp).call(this, e), typeof document < "u" && Bt(document, _h, t.visibilityChange, e, !1);
}, dp = function(e) {
  const t = c(this, Vo), i = c(this, fs);
  if (!i.actualOptions.resize.enable)
    return;
  if (typeof ResizeObserver > "u") {
    Bt(globalThis, Hm, t.resize, e);
    return;
  }
  const o = i.canvas.domElement;
  c(this, wi) && !e ? (o && c(this, wi).unobserve(o), c(this, wi).disconnect(), m(this, wi, void 0)) : !c(this, wi) && e && o && (m(this, wi, new ResizeObserver((r) => {
    r.some((l) => l.target === o) && b(this, Zt, Wl).call(this);
  })), c(this, wi).observe(o));
};
function Jw(s, e, t, i) {
  const n = e.options[s];
  return Lt({
    close: e.close
  }, Wt(n, t, i));
}
function Qw(s, e, t, i) {
  const n = e.options[s];
  return Lt({
    close: e.close
  }, Wt(n, t, i));
}
function Wd(s) {
  if (!me(s.outMode, s.checkModes))
    return;
  const e = s.radius * X;
  s.coord > s.maxCoord - e ? s.setCb(-s.radius) : s.coord < e && s.setCb(s.radius);
}
function fl(s, e) {
  const t = s % e;
  return t < nt ? t + e : t;
}
function e0(s, e, t) {
  s.id = e, s.group = t, s.justWarped = !1, s.effectClose = !0, s.shapeClose = !0, s.pathRotation = !1, s.lastPathTime = 0, s.destroyed = !1, s.unbreakable = !1, s.isRotating = !1, s.rotation = 0, s.misplaced = !1, s.retina = {
    maxDistance: {},
    maxSpeed: 0,
    moveDrift: 0,
    moveSpeed: 0,
    sizeAnimationSpeed: 0
  }, s.size = {
    value: 1,
    max: 1,
    min: 1,
    enable: !1
  }, s.outType = zi.normal, s.ignoresResizeRatio = !0;
}
function t0(s, e, t, i) {
  const n = e.actualOptions, o = hc(t, e, n.particles), r = o.reduceDuplicates;
  s.effect = Wt(o.effect.type, s.id, r), s.shape = Wt(o.shape.type, s.id, r);
  const a = o.effect, l = o.shape;
  if (i) {
    if (i.effect) {
      const f = i.effect.type;
      if (f && f !== s.effect) {
        const p = Wt(f, s.id, r);
        p && (s.effect = p);
      }
      a.load(i.effect);
    }
    if (i.shape) {
      const f = i.shape.type;
      if (f && f !== s.shape) {
        const p = Wt(f, s.id, r);
        p && (s.shape = p);
      }
      l.load(i.shape);
    }
  }
  if (s.effect === ar) {
    const f = [...e.effectDrawers.keys()];
    s.effect = f[Math.floor(ue() * f.length)];
  }
  if (s.shape === ar) {
    const f = [...e.shapeDrawers.keys()];
    s.shape = f[Math.floor(ue() * f.length)];
  }
  s.effectData = s.effect ? Jw(s.effect, a, s.id, r) : void 0, s.shapeData = s.shape ? Qw(s.shape, l, s.id, r) : void 0, o.load(i);
  const u = s.effectData, h = s.shapeData;
  return u && o.load(u.particles), h && o.load(h.particles), s.effectClose = (u == null ? void 0 : u.close) ?? o.effect.close, s.shapeClose = (h == null ? void 0 : h.close) ?? o.shape.close, o;
}
function i0(s, e) {
  let t, i;
  s.effect && (t = e.effectDrawers.get(s.effect)), t != null && t.loadEffect && t.loadEffect(s), s.shape && (i = e.shapeDrawers.get(s.shape)), i != null && i.loadShape && i.loadShape(s);
  const n = i == null ? void 0 : i.getSidesCount;
  n && (s.sides = n(s));
}
function s0(s, e) {
  var t;
  for (const i of s)
    (t = i.preInit) == null || t.call(i, e);
}
function n0(s, e) {
  for (const t of s)
    t.init(e);
}
function o0(s, e) {
  var n, o;
  const t = e.shape ? s.shapeDrawers.get(e.shape) : void 0, i = e.effect ? s.effectDrawers.get(e.effect) : void 0;
  (n = i == null ? void 0 : i.particleInit) == null || n.call(i, s, e), (o = t == null ? void 0 : t.particleInit) == null || o.call(t, s, e);
}
function r0(s, e) {
  var t;
  for (const i of s.particleCreatedPlugins)
    (t = i.particleCreated) == null || t.call(i, e);
}
var pn, mn, $o, ps, it, Pi, ua, J, Cr, hp, fp, Gl, Yl, pp, mp, Zl, Kl, gp, Jl;
class a0 {
  constructor(e, t) {
    y(this, J);
    d(this, "backColor");
    d(this, "destroyed");
    d(this, "direction");
    d(this, "effect");
    d(this, "effectClose");
    d(this, "effectData");
    d(this, "fillColor");
    d(this, "fillEnabled");
    d(this, "fillOpacity");
    d(this, "group");
    d(this, "id");
    d(this, "ignoresResizeRatio");
    d(this, "initialPosition");
    d(this, "initialVelocity");
    d(this, "isRotating");
    d(this, "justWarped");
    d(this, "lastPathTime");
    d(this, "misplaced");
    d(this, "moveCenter");
    d(this, "offset");
    d(this, "opacity");
    d(this, "options");
    d(this, "outType");
    d(this, "pathRotation");
    d(this, "position");
    d(this, "randomIndexData");
    d(this, "retina");
    d(this, "roll");
    d(this, "rotation");
    d(this, "shape");
    d(this, "shapeClose");
    d(this, "shapeData");
    d(this, "sides");
    d(this, "size");
    d(this, "spawning");
    d(this, "strokeColor");
    d(this, "strokeOpacity");
    d(this, "strokeWidth");
    d(this, "unbreakable");
    d(this, "velocity");
    d(this, "zIndexFactor");
    y(this, pn, {
      fillOpacity: Ri,
      opacity: Ri,
      strokeOpacity: Ri
    });
    y(this, mn, js.origin);
    y(this, $o, { sin: 0, cos: 0 });
    y(this, ps, {
      a: 1,
      b: 0,
      c: 0,
      d: 1
    });
    y(this, it);
    y(this, Pi, []);
    y(this, ua);
    m(this, ua, e), m(this, it, t);
  }
  addModifier(e) {
    c(this, Pi).push(e), c(this, Pi).sort((t, i) => t.priority - i.priority);
  }
  clearModifiers() {
    c(this, Pi).length = 0;
  }
  destroy(e) {
    var n, o, r;
    if (this.unbreakable || this.destroyed)
      return;
    this.destroyed = !0, this.clearModifiers();
    const t = c(this, it), i = this.shape ? t.shapeDrawers.get(this.shape) : void 0;
    (n = i == null ? void 0 : i.particleDestroy) == null || n.call(i, this);
    for (const a of t.particleDestroyedPlugins)
      (o = a.particleDestroyed) == null || o.call(a, this, e);
    for (const a of t.particleUpdaters)
      (r = a.particleDestroyed) == null || r.call(a, this, e);
    c(this, it).dispatchEvent(kt.particleDestroyed, {
      particle: this
    });
  }
  draw(e) {
    const t = c(this, it), i = t.canvas.render;
    i.drawParticlePlugins(this, e), i.drawParticle(this, e);
  }
  getAngle() {
    return this.rotation + (this.pathRotation ? this.velocity.angle : nt);
  }
  getFillColor() {
    return b(this, J, Kl).call(this, b(this, J, Cr).call(this, hd(this.fillColor), (e) => e.fillColor));
  }
  getMass() {
    return this.getRadius() ** pu * Math.PI * z;
  }
  getModifier(e) {
    return c(this, Pi).find((t) => t.id === e);
  }
  getOpacity() {
    var a;
    const e = this.options.zIndex, t = Oh - this.zIndexFactor, i = t ** e.opacityRate, n = T(((a = this.opacity) == null ? void 0 : a.value) ?? Ri), o = b(this, J, Cr).call(this, void 0, (l) => l.opacity), r = o ?? n;
    return c(this, pn).fillOpacity = this.fillOpacity ?? Ri, c(this, pn).opacity = r * i, c(this, pn).strokeOpacity = this.strokeOpacity ?? Ri, c(this, pn);
  }
  getPosition() {
    return c(this, mn).x = this.position.x + this.offset.x, c(this, mn).y = this.position.y + this.offset.y, c(this, mn).z = this.position.z, c(this, mn);
  }
  getRadius() {
    return b(this, J, Cr).call(this, this.size.value, (e) => e.radius);
  }
  getRotateData() {
    const e = this.getAngle();
    return c(this, $o).sin = Math.sin(e), c(this, $o).cos = Math.cos(e), c(this, $o);
  }
  getStrokeColor() {
    return b(this, J, Kl).call(this, b(this, J, Cr).call(this, hd(this.strokeColor), (e) => e.strokeColor));
  }
  getTransformData(e) {
    const t = this.getRotateData(), i = this.isRotating;
    return c(this, ps).a = t.cos * (e.a ?? Aa.a), c(this, ps).b = i ? t.sin * (e.b ?? fe) : e.b ?? Aa.b, c(this, ps).c = i ? -t.sin * (e.c ?? fe) : e.c ?? Aa.c, c(this, ps).d = t.cos * (e.d ?? Aa.d), c(this, ps);
  }
  init(e, t, i, n) {
    const o = c(this, it);
    e0(this, e, n), this.options = t0(this, o, c(this, ua), i), o.retina.initParticle(this), s0(o.particleUpdaters, this), b(this, J, gp).call(this, t), this.initialVelocity = b(this, J, fp).call(this), this.velocity = this.initialVelocity.copy(), this.zIndexFactor = this.position.z / o.zLayers, this.sides = 24, i0(this, o), this.spawning = !1, n0(o.particleUpdaters, this), o0(o, this), r0(o, this);
  }
  isInsideCanvas(e) {
    return b(this, J, Zl).call(this, e).inside;
  }
  isInsideCanvasForOutMode(e, t) {
    return b(this, J, Zl).call(this, t, e).inside;
  }
  isShowingBack() {
    if (!this.roll)
      return !1;
    const e = this.roll.angle;
    if (this.roll.horizontal && this.roll.vertical) {
      const t = fl(e, Ts);
      return t >= Math.PI * z && t < Math.PI * Or * z;
    }
    if (this.roll.horizontal) {
      const t = fl(e + Math.PI * z, Ts);
      return t >= Math.PI && t < Math.PI * X;
    }
    if (this.roll.vertical) {
      const t = fl(e, Ts);
      return t >= Math.PI && t < Math.PI * X;
    }
    return !1;
  }
  isVisible() {
    return !this.destroyed && !this.spawning && this.isInsideCanvas();
  }
  removeModifier(e) {
    const t = c(this, Pi).findIndex((i) => i.id === e);
    t >= nt && c(this, Pi).splice(t, fe);
  }
  reset() {
    var e;
    for (const t of c(this, it).particleUpdaters)
      (e = t.reset) == null || e.call(t, this);
  }
}
pn = new WeakMap(), mn = new WeakMap(), $o = new WeakMap(), ps = new WeakMap(), it = new WeakMap(), Pi = new WeakMap(), ua = new WeakMap(), J = new WeakSet(), Cr = function(e, t) {
  let i = e;
  for (const n of c(this, Pi))
    if (n.enabled) {
      const o = t(n);
      o !== void 0 && (i = o);
    }
  return i;
}, hp = function(e, t) {
  var h, f;
  let i = jm, n = e ? js.create(e.x, e.y, t) : void 0;
  const o = c(this, it), r = o.particlePositionPlugins, a = this.options.move.outModes, l = this.getRadius(), u = o.canvas.size;
  for (; ; ) {
    for (const x of r) {
      const M = (h = x.particlePosition) == null ? void 0 : h.call(x, n, this);
      if (M)
        return js.create(M.x, M.y, t);
    }
    const p = mg({
      size: u,
      position: n
    }), g = js.create(p.x, p.y, t);
    b(this, J, Gl).call(this, g, l, a.left ?? a.default), b(this, J, Gl).call(this, g, l, a.right ?? a.default), b(this, J, Yl).call(this, g, l, a.top ?? a.default), b(this, J, Yl).call(this, g, l, a.bottom ?? a.default);
    let v = !0;
    for (const x of o.particles.checkParticlePositionPlugins)
      if (v = ((f = x.checkParticlePosition) == null ? void 0 : f.call(x, this, g, i)) ?? !0, !v)
        break;
    if (v)
      return g;
    i += tg, n = void 0;
  }
}, fp = function() {
  const e = this.options.move, t = pg(this.direction), i = t.copy();
  if (e.direction === Ke.inside || e.direction === Ke.outside)
    return i;
  const n = En(T(e.angle.value)), o = En(T(e.angle.offset)), r = {
    left: o - n * z,
    right: o + n * z
  };
  return e.straight || (i.angle += Ei(Nn(r.left, r.right))), e.random && typeof e.speed == "number" && (i.length *= ue()), i;
}, Gl = function(e, t, i) {
  Wd({
    outMode: i,
    checkModes: [ze.bounce],
    coord: e.x,
    maxCoord: c(this, it).canvas.size.width,
    setCb: (n) => e.x += n,
    radius: t
  });
}, Yl = function(e, t, i) {
  Wd({
    outMode: i,
    checkModes: [ze.bounce],
    coord: e.y,
    maxCoord: c(this, it).canvas.size.height,
    setCb: (n) => e.y += n,
    radius: t
  });
}, pp = function(e, t) {
  const i = this.getRadius(), n = c(this, it).canvas.size, o = t === ze.bounce || t === ze.split, r = o ? this.getPosition() : this.position;
  return e === pe.bottom ? {
    inside: o ? r.y + i < n.height : r.y - i < n.height,
    reason: "default"
  } : e === pe.left ? {
    inside: o ? r.x - i > nt : r.x + i > nt,
    reason: "default"
  } : e === pe.right ? {
    inside: o ? r.x + i < n.width : r.x - i < n.width,
    reason: "default"
  } : e === pe.top ? {
    inside: o ? r.y - i > nt : r.y + i > nt,
    reason: "default"
  } : {
    inside: r.x >= -i && r.y >= -i && r.y <= n.height + i && r.x <= n.width + i,
    reason: "default"
  };
}, mp = function(e, t) {
  return {
    canvasSize: c(this, it).canvas.size,
    direction: e,
    outMode: t,
    particle: this,
    radius: this.getRadius()
  };
}, Zl = function(e, t) {
  const i = b(this, J, pp).call(this, e, t), n = c(this, it), o = this.shape ? n.shapeDrawers.get(this.shape) : void 0, r = this.effect ? n.effectDrawers.get(this.effect) : void 0;
  if (!(o != null && o.isInsideCanvas) && !(r != null && r.isInsideCanvas))
    return i;
  const a = b(this, J, mp).call(this, e, t), l = o != null && o.isInsideCanvas ? b(this, J, Jl).call(this, o.isInsideCanvas(a), "shape") : void 0, u = r != null && r.isInsideCanvas ? b(this, J, Jl).call(this, r.isInsideCanvas(a), "effect") : void 0;
  if (l && u) {
    const h = Math.max(l.margin ?? nt, u.margin ?? nt);
    return {
      inside: t === ze.destroy || t === ze.out ? l.inside || u.inside : l.inside && u.inside,
      margin: h > nt ? h : void 0,
      reason: "combined"
    };
  }
  return l ?? u ?? i;
}, Kl = function(e) {
  return !e || !this.roll || !this.backColor && !this.roll.alter || !this.isShowingBack() ? e : this.backColor ? this.backColor : this.roll.alter ? zy(e, this.roll.alter.type, this.roll.alter.value) : e;
}, gp = function(e) {
  const t = c(this, it), i = Math.floor(T(this.options.zIndex.value)), n = b(this, J, hp).call(this, e, Z(i, ig, t.zLayers));
  if (!n)
    throw new Error(ct(Qe.particlePositionNotFound));
  this.position = n, this.initialPosition = this.position.copy();
  const o = t.canvas.size;
  switch (this.moveCenter = {
    ...Sg(this.options.move.center, o),
    radius: this.options.move.center.radius,
    mode: this.options.move.center.mode
  }, this.direction = fg(this.options.move.direction, this.position, this.moveCenter), this.options.move.direction) {
    case Ke.inside:
      this.outType = zi.inside;
      break;
    case Ke.outside:
      this.outType = zi.outside;
      break;
  }
  this.offset = rt.origin;
}, Jl = function(e, t) {
  return typeof e == "boolean" ? {
    inside: e,
    reason: t
  } : {
    inside: e.inside,
    margin: e.margin,
    reason: e.reason ?? t
  };
};
const c0 = 16, l0 = 64;
var ii, $t, da, Uo, Ho, ha, jo, Ft, yp, vp, bp, xp, Ql;
class Xd {
  constructor(e) {
    y(this, Ft);
    y(this, ii, /* @__PURE__ */ new Map());
    y(this, $t);
    y(this, da, []);
    y(this, Uo);
    y(this, Ho);
    y(this, ha, []);
    y(this, jo);
    m(this, $t, e), m(this, Uo, 0), m(this, jo, 0);
  }
  get cellSize() {
    return c(this, $t);
  }
  set cellSize(e) {
    m(this, Ho, e);
  }
  clear() {
    c(this, ii).clear();
    const e = c(this, Ho);
    e && m(this, $t, e), m(this, Ho, void 0);
  }
  insert(e) {
    var o;
    const { x: t, y: i } = e.getPosition(), n = b(this, Ft, bp).call(this, t, i);
    c(this, ii).has(n) || c(this, ii).set(n, []), (o = c(this, ii).get(n)) == null || o.push(e);
  }
  query(e, t, i = []) {
    const n = b(this, Ft, xp).call(this, e);
    if (!n || !c(this, ii).size)
      return i;
    const o = Math.floor(n.minX / c(this, $t)), r = Math.floor(n.maxX / c(this, $t)), a = Math.floor(n.minY / c(this, $t)), l = Math.floor(n.maxY / c(this, $t));
    if (!Number.isSafeInteger(o) || !Number.isSafeInteger(r) || !Number.isSafeInteger(a) || !Number.isSafeInteger(l) || o > r || a > l)
      return i;
    if (!t && (r - o + 1) * (l - a + 1) > Math.max(l0, c(this, ii).size * c0)) {
      const u = [];
      for (const h of c(this, ii).keys()) {
        const f = h.indexOf("_"), p = Number(h.slice(0, f)), g = Number(h.slice(f + 1));
        p >= o && p <= r && g >= a && g <= l && u.push({ x: p, y: g });
      }
      u.sort((h, f) => h.x === f.x ? h.y - f.y : h.x - f.x);
      for (const { x: h, y: f } of u)
        b(this, Ft, Ql).call(this, h, f, e, void 0, i);
      return i;
    }
    for (let u = o; u <= r; u++)
      for (let h = a; h <= l; h++)
        b(this, Ft, Ql).call(this, u, h, e, t, i);
    return i;
  }
  queryCircle(e, t, i, n = []) {
    const o = b(this, Ft, yp).call(this, e.x, e.y, t);
    try {
      return this.query(o, i, n);
    } finally {
      Nt(this, Uo)._--;
    }
  }
  queryRectangle(e, t, i, n = []) {
    const o = b(this, Ft, vp).call(this, e.x, e.y, t.width, t.height);
    try {
      return this.query(o, i, n);
    } finally {
      Nt(this, jo)._--;
    }
  }
}
ii = new WeakMap(), $t = new WeakMap(), da = new WeakMap(), Uo = new WeakMap(), Ho = new WeakMap(), ha = new WeakMap(), jo = new WeakMap(), Ft = new WeakSet(), yp = function(e, t, i) {
  const n = Nt(this, Uo)._++;
  let o = c(this, da)[n];
  return o || (o = new je(e, t, i), c(this, da)[n] = o), o.reset(e, t, i);
}, vp = function(e, t, i, n) {
  const o = Nt(this, jo)._++;
  let r = c(this, ha)[o];
  return r || (r = new ai(e, t, i, n), c(this, ha)[o] = r), r.reset(e, t, i, n);
}, bp = function(e, t) {
  const i = Math.floor(e / c(this, $t)), n = Math.floor(t / c(this, $t));
  return `${i}_${n}`;
}, xp = function(e) {
  if (e instanceof je) {
    const t = e.radius, { x: i, y: n } = e.position;
    return {
      minX: i - t,
      maxX: i + t,
      minY: n - t,
      maxY: n + t
    };
  }
  if (e instanceof ai) {
    const { x: t, y: i } = e.position, { width: n, height: o } = e.size;
    return {
      minX: t,
      maxX: t + n,
      minY: i,
      maxY: i + o
    };
  }
  return null;
}, Ql = function(e, t, i, n, o) {
  const r = c(this, ii).get(`${e}_${t}`);
  if (r)
    for (const a of r)
      n && !n(a) || i.contains(a.getPosition()) && o.push(a);
};
var Ye, _e, ms, Ci, gn, Wo, Pt, gs, ys, yn, vs, bs, xs, Xo, ws, mt, D, wp, eu, tc, Mp, ic, tu, sc, Pp, Cp, Sp, kp, iu, Tp, _p, Op, su, Dp, Rp, Ep;
class u0 {
  constructor(e, t) {
    y(this, D);
    d(this, "checkParticlePositionPlugins");
    y(this, Ye);
    y(this, _e);
    y(this, ms);
    y(this, Ci);
    y(this, gn);
    y(this, Wo);
    y(this, Pt);
    y(this, gs);
    y(this, ys);
    y(this, yn);
    y(this, vs);
    y(this, bs);
    y(this, xs);
    y(this, Xo);
    y(this, ws);
    y(this, mt);
    m(this, yn, e), m(this, _e, t), m(this, Wo, 0), m(this, Ye, []), m(this, vs, []), m(this, gn, 0), m(this, Ci, /* @__PURE__ */ new Map()), m(this, Pt, /* @__PURE__ */ new Map()), m(this, mt, b(this, D, tu).call(this, c(this, _e).zLayers)), m(this, ms, new Xd(Yu)), this.checkParticlePositionPlugins = [], m(this, gs, []), m(this, ys, []), m(this, xs, []), m(this, bs, []), m(this, ws, []);
  }
  get count() {
    return c(this, Ye).length;
  }
  get grid() {
    return c(this, ms);
  }
  addParticle(e, t, i, n) {
    if (!b(this, D, Mp).call(this, i, this.count))
      try {
        const o = c(this, vs).pop() ?? new a0(c(this, yn), c(this, _e));
        o.init(c(this, Wo), e, t, i);
        let r = !0;
        if (n && (r = n(o)), !r) {
          c(this, vs).push(o);
          return;
        }
        return c(this, Ye).push(o), b(this, D, iu).call(this, o), Nt(this, Wo)._++, c(this, _e).dispatchEvent(kt.particleAdded, {
          particle: o
        }), o;
      } catch (o) {
        Ui().warning(`error adding particle: ${o}`);
      }
  }
  clear() {
    m(this, Ye, []), c(this, Pt).clear(), b(this, D, su).call(this, c(this, _e).zLayers);
  }
  destroy() {
    m(this, Ye, []), c(this, vs).length = 0, c(this, Pt).clear(), m(this, mt, []), this.checkParticlePositionPlugins = [], m(this, gs, []), m(this, ys, []), m(this, xs, []), m(this, bs, []), m(this, ws, []);
  }
  drawParticles(e) {
    for (let t = c(this, mt).length - jt; t >= Ot; t--) {
      const i = c(this, mt)[t];
      if (i)
        for (const n of i)
          n.draw(e);
    }
  }
  filter(e) {
    return c(this, Ye).filter(e);
  }
  find(e) {
    return c(this, Ye).find(e);
  }
  get(e) {
    return c(this, Ye)[e];
  }
  async init() {
    const e = c(this, _e);
    this.checkParticlePositionPlugins = [], m(this, ws, []), m(this, ys, []), m(this, xs, []), m(this, gs, []), m(this, bs, []), c(this, Pt).clear(), b(this, D, su).call(this, e.zLayers), m(this, ms, new Xd(Yu * e.retina.pixelRatio)), b(this, D, tc).call(this, e.actualOptions.particles);
    const t = e.actualOptions.particles, i = t.groups;
    for (const n in i) {
      const o = i[n];
      o && b(this, D, tc).call(this, hc(c(this, yn), c(this, _e), o), n, o);
    }
    await b(this, D, Sp).call(this);
  }
  push(e, t, i, n) {
    for (let o = 0; o < e; o++)
      this.addParticle(t, i, n);
  }
  async redraw() {
    this.clear(), await this.init(), c(this, _e).canvas.render.drawParticles({ value: 0, factor: 0 });
  }
  remove(e, t, i) {
    this.removeAt(c(this, Ye).indexOf(e), void 0, t, i);
  }
  removeAt(e, t = Wm, i, n, o = !0) {
    if (e < Ot || e > this.count)
      return;
    let r = 0;
    for (let a = e; r < t && a < this.count; a++)
      b(this, D, _p).call(this, a, i, n, o) && (a--, r++);
  }
  removeQuantity(e, t) {
    this.removeAt(Ot, e, t);
  }
  setDensity() {
    const e = c(this, _e).actualOptions, t = e.particles.groups;
    let i = 0;
    for (const n of c(this, _e).plugins)
      n.particlesDensityCount && (i += n.particlesDensityCount());
    for (const n in t) {
      const o = t[n];
      if (!o)
        continue;
      const r = hc(c(this, yn), c(this, _e), o);
      b(this, D, eu).call(this, r, i, n);
    }
    b(this, D, eu).call(this, e.particles, i);
  }
  setResizeFactor(e) {
    m(this, Xo, e);
  }
  update(e) {
    var i, n;
    c(this, ms).clear();
    for (const o of c(this, ws))
      (i = o.update) == null || i.call(o, e);
    const t = b(this, D, Rp).call(this, e);
    for (const o of c(this, xs))
      (n = o.postUpdate) == null || n.call(o, e);
    if (b(this, D, Ep).call(this, e, t), t.size)
      for (const o of t)
        this.remove(o, o.group);
    m(this, Xo, void 0);
  }
}
Ye = new WeakMap(), _e = new WeakMap(), ms = new WeakMap(), Ci = new WeakMap(), gn = new WeakMap(), Wo = new WeakMap(), Pt = new WeakMap(), gs = new WeakMap(), ys = new WeakMap(), yn = new WeakMap(), vs = new WeakMap(), bs = new WeakMap(), xs = new WeakMap(), Xo = new WeakMap(), ws = new WeakMap(), mt = new WeakMap(), D = new WeakSet(), wp = function(...e) {
  c(this, vs).push(...e);
}, eu = function(e, t, i, n) {
  const o = e.number;
  if (!o.density.enable) {
    b(this, D, tc).call(this, e, i, n);
    return;
  }
  const r = b(this, D, Pp).call(this, o.density), a = o.value, l = o.limit.value > Gn ? o.limit.value : a, u = Math.round(Math.min(a, l) * r + t), h = b(this, D, ic).call(this, i);
  i === void 0 ? m(this, gn, o.limit.value * r) : c(this, Ci).set(i, {
    limit: o.limit.value * r,
    mode: Dr(ti, o.limit.mode, ti.delete)
  }), h < u ? this.push(Math.abs(u - h), void 0, e, i) : h > u && this.removeQuantity(h - u, i);
}, tc = function(e, t, i) {
  var n, o, r, a;
  if (t === void 0) {
    m(this, gn, e.number.limit.value);
    const l = c(this, _e).actualOptions.particles.groups;
    for (const u of c(this, Ci).keys())
      u in l || c(this, Ci).delete(u);
  } else {
    const l = ((o = (n = i == null ? void 0 : i.number) == null ? void 0 : n.limit) == null ? void 0 : o.value) ?? e.number.limit.value;
    l > Gn ? c(this, Ci).set(t, {
      limit: l,
      mode: Dr(ti, ((a = (r = i == null ? void 0 : i.number) == null ? void 0 : r.limit) == null ? void 0 : a.mode) ?? e.number.limit.mode, ti.delete)
    }) : c(this, Ci).delete(t);
  }
}, Mp = function(e, t) {
  const i = c(this, gn), n = c(this, _e).actualOptions.particles.number.limit.mode;
  if (i > Gn && n === ti.wait && t >= i)
    return !0;
  const o = e === void 0 ? void 0 : c(this, Ci).get(e);
  if (o && o.limit > Gn && o.mode === ti.wait && b(this, D, ic).call(this, e) >= o.limit)
    return !0;
  if (o && o.limit > Gn && o.mode === ti.delete) {
    const r = b(this, D, ic).call(this, e) + ed - o.limit;
    r > Vs && this.removeQuantity(r, e);
  }
  if (i > Gn && n === ti.delete) {
    const r = this.count + ed - i;
    r > Vs && b(this, D, Tp).call(this, r);
  }
  return !1;
}, ic = function(e) {
  let t = 0;
  for (const i of c(this, Ye))
    i.group === e && t++;
  return t;
}, tu = function(e) {
  const t = Math.max(Math.floor(e), jt);
  return Array.from({ length: t }, () => []);
}, sc = function(e) {
  const t = c(this, mt).length - jt;
  return t <= Ot ? Ot : Math.min(Math.max(Math.floor(e), Ot), t);
}, Pp = function(e) {
  const t = c(this, _e);
  if (!e.enable)
    return Xc;
  const i = t.canvas.size, n = t.retina.pixelRatio;
  if (!Number.isFinite(i.width) || !Number.isFinite(i.height) || i.width <= 0 || i.height <= 0 || !Number.isFinite(e.width) || !Number.isFinite(e.height) || e.width <= 0 || e.height <= 0 || !Number.isFinite(n) || n <= 0)
    return Xc;
  const o = i.width * i.height / (e.height * e.width * n ** pu);
  return Number.isFinite(o) && o >= 0 ? o : Xc;
}, Cp = async function() {
  var t, i;
  const e = c(this, _e);
  await e.initDrawersAndUpdaters(), e.canvas.render.initUpdaters();
  for (const n of e.effectDrawers.values())
    await ((t = n.init) == null ? void 0 : t.call(n, e));
  for (const n of e.shapeDrawers.values())
    await ((i = n.init) == null ? void 0 : i.call(n, e));
}, Sp = async function() {
  var o;
  await b(this, D, kp).call(this), await b(this, D, Cp).call(this);
  let e = !1;
  const t = c(this, _e);
  for (const r of t.plugins)
    if (e = ((o = r.particlesInitialization) == null ? void 0 : o.call(r)) ?? e, e)
      break;
  if (e)
    return;
  const i = t.actualOptions.particles, n = i.groups;
  for (const r in n) {
    const a = n[r];
    if (a)
      for (let l = this.count, u = 0; u < a.number.value && l < i.number.value; l++, u++)
        this.addParticle(void 0, a, r);
  }
  for (let r = this.count; r < i.number.value; r++)
    this.addParticle();
}, kp = async function() {
  const e = c(this, _e);
  for (const t of e.plugins)
    t.redrawInit && await t.redrawInit(), t.checkParticlePosition && this.checkParticlePositionPlugins.push(t), t.update && c(this, ws).push(t), t.particleUpdate && c(this, ys).push(t), t.postUpdate && c(this, xs).push(t), t.particleReset && c(this, gs).push(t), t.postParticleUpdate && c(this, bs).push(t);
}, iu = function(e) {
  const t = b(this, D, sc).call(this, e.position.z), i = c(this, mt)[t];
  i && (i.push(e), c(this, Pt).set(e.id, t));
}, Tp = function(e) {
  this.removeAt(Ot, e, void 0, void 0, !1);
}, _p = function(e, t, i, n = !0) {
  const o = c(this, Ye)[e];
  return !o || n && o.group !== t ? !1 : (c(this, Ye).splice(e, Tr), b(this, D, Op).call(this, o), o.destroy(i), c(this, _e).dispatchEvent(kt.particleRemoved, {
    particle: o
  }), b(this, D, wp).call(this, o), !0);
}, Op = function(e) {
  const t = c(this, Pt).get(e.id) ?? b(this, D, sc).call(this, e.position.z), i = c(this, mt)[t];
  if (!i) {
    c(this, Pt).delete(e.id);
    return;
  }
  const n = i.findIndex((o) => o.id === e.id);
  n >= Ot && i.splice(n, Tr), c(this, Pt).delete(e.id);
}, su = function(e) {
  const t = Math.max(Math.floor(e), jt);
  if (c(this, mt).length !== t) {
    m(this, mt, b(this, D, tu).call(this, t));
    return;
  }
  for (const i of c(this, mt))
    i.length = Ot;
}, Dp = function(e) {
  const t = b(this, D, sc).call(this, e.position.z), i = c(this, Pt).get(e.id);
  if (i === void 0) {
    b(this, D, iu).call(this, e);
    return;
  }
  if (i === t)
    return;
  const n = c(this, mt)[i];
  if (n) {
    const r = n.findIndex((a) => a.id === e.id);
    r >= Ot && n.splice(r, Tr);
  }
  const o = c(this, mt)[t];
  if (!o) {
    c(this, Pt).set(e.id, t);
    return;
  }
  if (o.push(e), o.length >= X) {
    const r = o[o.length - X];
    r && e.id < r.id && o.sort((a, l) => a.id - l.id);
  }
  c(this, Pt).set(e.id, t);
}, Rp = function(e) {
  var n, o;
  const t = /* @__PURE__ */ new Set(), i = c(this, Xo);
  for (const r of c(this, Ye)) {
    i && !r.ignoresResizeRatio && (r.position.x *= i.width, r.position.y *= i.height, r.initialPosition.x *= i.width, r.initialPosition.y *= i.height), r.ignoresResizeRatio = !1;
    for (const a of c(this, gs))
      (n = a.particleReset) == null || n.call(a, r);
    for (const a of c(this, ys)) {
      if (r.destroyed)
        break;
      (o = a.particleUpdate) == null || o.call(a, r, e);
    }
    if (r.destroyed) {
      t.add(r);
      continue;
    }
    c(this, ms).insert(r);
  }
  return t;
}, Ep = function(e, t) {
  var i;
  for (const n of c(this, Ye)) {
    if (n.destroyed) {
      t.add(n);
      continue;
    }
    for (const o of c(this, _e).particleUpdaters)
      o.update(n, e);
    if (!n.spawning)
      for (const o of c(this, bs))
        (i = o.postParticleUpdate) == null || i.call(o, n, e);
    b(this, D, Dp).call(this, n);
  }
};
var fa;
class d0 {
  constructor(e) {
    d(this, "pixelRatio");
    d(this, "reduceFactor");
    y(this, fa);
    m(this, fa, e), this.pixelRatio = ho, this.reduceFactor = Zu;
  }
  init() {
    const e = c(this, fa), t = e.actualOptions;
    this.pixelRatio = t.detectRetina ? devicePixelRatio : ho, this.reduceFactor = Zu;
    const i = this.pixelRatio, n = e.canvas, o = n.domElement;
    o && (n.size.width = o.offsetWidth * i, n.size.height = o.offsetHeight * i);
  }
  initParticle(e) {
    const t = e.options, i = this.pixelRatio, n = t.move, o = n.distance, r = e.retina;
    r.maxSpeed = T(n.gravity.maxSpeed) * i, r.moveDrift = T(n.drift) * i, r.moveSpeed = T(n.speed) * i;
    const a = r.maxDistance;
    a.horizontal = o.horizontal === void 0 ? void 0 : o.horizontal * i, a.vertical = o.vertical === void 0 ? void 0 : o.vertical * i;
  }
}
fa = new WeakMap();
function di(s) {
  return !s.destroyed;
}
function h0(s, e, t = Hc, i = !1) {
  s.value = e, s.factor = i ? Hc / t : Hc * e / He;
}
function io(s, e, ...t) {
  const i = new ay(s, e);
  return Hh(i, ...t), i;
}
const Yi = Object.freeze([]);
var Go, vn, Ms, bn, pa, si, xn, Yo, wn, Mn, Si, Pn, ma, ki, Zo, Ko, Jo, Ti, Ct, Qo, Cn, Sn, kn, Ze, qi, pr, Ip, zp;
class f0 {
  constructor(e) {
    y(this, pr);
    d(this, "actualOptions");
    d(this, "canvas");
    d(this, "destroyed");
    d(this, "effectDrawers");
    d(this, "fpsLimit");
    d(this, "hdr");
    d(this, "hdrMode");
    d(this, "id");
    d(this, "pageHidden");
    d(this, "particles");
    d(this, "particleUpdaters");
    d(this, "peakNits");
    d(this, "retina");
    d(this, "shapeDrawers");
    d(this, "started");
    d(this, "zLayers");
    y(this, Go);
    y(this, vn);
    y(this, Ms);
    y(this, bn, { value: 0, factor: 0 });
    y(this, pa);
    y(this, si);
    y(this, xn);
    y(this, Yo);
    y(this, wn);
    y(this, Mn);
    y(this, Si);
    y(this, Pn);
    y(this, ma);
    y(this, ki);
    y(this, Zo, Yi);
    y(this, Ko, Yi);
    y(this, Jo, Yi);
    y(this, Ti);
    y(this, Ct);
    y(this, Qo, Yi);
    y(this, Cn);
    y(this, Sn);
    y(this, kn);
    y(this, Ze, 0);
    y(this, qi);
    const { dispatchCallback: t, pluginManager: i, id: n, onDestroy: o, sourceOptions: r } = e;
    m(this, Ct, i), m(this, pa, t), m(this, ma, o), this.id = Symbol(n), this.fpsLimit = 120, this.hdr = !1, this.hdrMode = Pe.standard, this.peakNits = 400, m(this, Cn, !1), m(this, Go, 0), m(this, xn, 0), m(this, Pn, 0), m(this, wn, !0), this.started = !1, this.destroyed = !1, m(this, Ti, !0), m(this, Si, 0), this.zLayers = 100, this.pageHidden = !1, m(this, Sn, r), m(this, Mn, r), this.effectDrawers = /* @__PURE__ */ new Map(), this.shapeDrawers = /* @__PURE__ */ new Map(), this.particleUpdaters = [], this.retina = new d0(this), this.canvas = new Zw(c(this, Ct), this), this.particles = new u0(c(this, Ct), this), m(this, ki, io(c(this, Ct), this)), this.actualOptions = io(c(this, Ct), this), m(this, Yo, new Kw(this)), this.dispatchEvent(kt.containerBuilt);
  }
  get animationStatus() {
    return !c(this, Ti) && !this.pageHidden && di(this);
  }
  get options() {
    return c(this, ki);
  }
  get particleCreatedPlugins() {
    return c(this, Zo);
  }
  get particleDestroyedPlugins() {
    return c(this, Ko);
  }
  get particlePositionPlugins() {
    return c(this, Jo);
  }
  get plugins() {
    return c(this, Qo);
  }
  get sourceOptions() {
    return c(this, Sn);
  }
  addLifeTime(e) {
    m(this, Pn, c(this, Pn) + e);
  }
  alive() {
    return !c(this, xn) || c(this, Pn) <= c(this, xn);
  }
  destroy(e = !0) {
    var t, i, n;
    if (di(this)) {
      this.stop(), this.particles.destroy(), this.canvas.destroy();
      for (const [, o] of this.effectDrawers)
        (t = o.destroy) == null || t.call(o, this);
      for (const [, o] of this.shapeDrawers)
        (i = o.destroy) == null || i.call(o, this);
      for (const o of this.plugins)
        (n = o.destroy) == null || n.call(o);
      this.effectDrawers = /* @__PURE__ */ new Map(), this.shapeDrawers = /* @__PURE__ */ new Map(), this.particleUpdaters = [], m(this, Qo, Yi), this.destroyed = !0, c(this, ma).call(this, e), this.dispatchEvent(kt.containerDestroyed);
    }
  }
  dispatchEvent(e, t) {
    c(this, pa).call(this, e, {
      container: this,
      data: t
    });
  }
  draw(e) {
    if (!di(this))
      return;
    if (c(this, si) !== void 0) {
      if (!e)
        return;
      sd(c(this, si)), m(this, si, void 0);
    }
    let t = e;
    m(this, si, dg((i) => {
      m(this, si, void 0), t && (m(this, Si, void 0), t = !1), b(this, pr, zp).call(this, i);
    }));
  }
  async export(e, t = {}) {
    for (const i of this.plugins) {
      if (!i.export)
        continue;
      const n = await i.export(e, t);
      if (n.supported)
        return n.blob;
    }
    Ui().error(`Export plugin with type ${e} not found`);
  }
  async init() {
    var u, h;
    if (!di(this))
      return;
    const e = c(this, Ze), t = /* @__PURE__ */ new Map();
    for (const f of c(this, Ct).plugins) {
      const p = await f.getPlugin(this);
      if (e !== c(this, Ze) || this.destroyed || p.preInit && (await p.preInit(), e !== c(this, Ze)))
        return;
      t.set(f, p);
    }
    if (await this.initDrawersAndUpdaters(), e !== c(this, Ze))
      return;
    m(this, ki, io(c(this, Ct), this, c(this, Mn), this.sourceOptions)), this.actualOptions = io(c(this, Ct), this, c(this, ki)), b(this, pr, Ip).call(this, t), this.retina.init(), this.canvas.init(), this.updateActualOptions(), this.canvas.initBackground(), this.canvas.resize();
    const { delay: i, duration: n, fpsLimit: o, smooth: r, zLayers: a } = this.actualOptions, l = this.actualOptions.hdr;
    this.hdrMode = Dr(Pe, l.mode, Pe.standard), this.peakNits = l.peakNits, this.zLayers = a, m(this, xn, T(n) * He), m(this, Go, T(i) * He), m(this, Pn, 0), this.fpsLimit = o > Qm ? o : Jm, m(this, Cn, r);
    for (const f of this.plugins)
      if (await ((u = f.init) == null ? void 0 : u.call(f)), e !== c(this, Ze))
        return;
    if (await this.particles.init(), e === c(this, Ze)) {
      this.dispatchEvent(kt.containerInit), this.particles.setDensity();
      for (const f of this.plugins)
        (h = f.particlesSetup) == null || h.call(f);
      this.dispatchEvent(kt.particlesSetup);
    }
  }
  async initDrawersAndUpdaters() {
    const e = c(this, Ct);
    this.effectDrawers = await Sl(this, e.initializers.effects), this.shapeDrawers = await Sl(this, e.initializers.shapes), this.particleUpdaters = await Bh(this, e.initializers.updaters);
  }
  pause() {
    var e;
    if (di(this) && (c(this, si) !== void 0 && (sd(c(this, si)), m(this, si, void 0)), !c(this, Ti))) {
      for (const t of this.plugins)
        (e = t.pause) == null || e.call(t);
      this.pageHidden || m(this, Ti, !0), this.dispatchEvent(kt.containerPaused);
    }
  }
  play(e) {
    if (!di(this))
      return;
    const t = c(this, Ti) || e;
    if (c(this, wn) && !this.actualOptions.autoPlay) {
      m(this, wn, !1);
      return;
    }
    if (c(this, Ti) && m(this, Ti, !1), t)
      for (const i of this.plugins)
        i.play && i.play();
    this.dispatchEvent(kt.containerPlay), this.draw(t ?? !1);
  }
  async refresh() {
    if (di(this))
      return this.stop(), this.start();
  }
  async reset(e) {
    if (di(this))
      return m(this, Mn, e), m(this, Sn, e), m(this, ki, io(c(this, Ct), this, c(this, Mn), this.sourceOptions)), this.actualOptions = io(c(this, Ct), this, c(this, ki)), this.refresh();
  }
  async start() {
    if (!di(this) || this.started)
      return;
    if (c(this, qi))
      return c(this, qi);
    const e = ++Nt(this, Ze)._;
    let t;
    const i = new Promise((n) => {
      t = n;
    });
    return m(this, kn, t), m(this, qi, (async () => {
      try {
        if (await Promise.race([this.init(), i]), e !== c(this, Ze) || (this.started = !0, await Promise.race([
          new Promise((o) => {
            m(this, vn, o), m(this, Ms, setTimeout(() => {
              m(this, Ms, void 0), m(this, vn, void 0), o();
            }, c(this, Go)));
          }),
          i
        ]), e !== c(this, Ze) || this.destroyed))
          return;
        c(this, Yo).addListeners();
        const n = async () => {
          var o;
          for (const r of this.plugins) {
            if (e !== c(this, Ze))
              return;
            await ((o = r.start) == null ? void 0 : o.call(r));
          }
        };
        if (await Promise.race([n(), i]), e !== c(this, Ze))
          return;
        this.dispatchEvent(kt.containerStarted), this.play();
      } catch (n) {
        throw e === c(this, Ze) && !this.destroyed && this.stop(), n;
      } finally {
        e === c(this, Ze) && (m(this, qi, void 0), m(this, kn, void 0));
      }
    })()), c(this, qi);
  }
  stop() {
    var e, t, i;
    if (di(this) && (Nt(this, Ze)._++, (e = c(this, kn)) == null || e.call(this), m(this, kn, void 0), m(this, qi, void 0), !!this.started)) {
      c(this, Ms) !== void 0 && (clearTimeout(c(this, Ms)), m(this, Ms, void 0), (t = c(this, vn)) == null || t.call(this), m(this, vn, void 0)), m(this, wn, !0), this.started = !1, c(this, Yo).removeListeners(), this.pause(), this.particles.clear(), this.canvas.stop();
      for (const n of this.plugins)
        (i = n.stop) == null || i.call(n);
      m(this, Zo, Yi), m(this, Ko, Yi), m(this, Jo, Yi), m(this, Sn, c(this, ki)), this.dispatchEvent(kt.containerStopped);
    }
  }
  updateActualOptions() {
    let e = !1;
    for (const t of this.plugins)
      t.updateActualOptions && (e = t.updateActualOptions() || e);
    return this.canvas.render.updateBackgroundElement(), e;
  }
}
Go = new WeakMap(), vn = new WeakMap(), Ms = new WeakMap(), bn = new WeakMap(), pa = new WeakMap(), si = new WeakMap(), xn = new WeakMap(), Yo = new WeakMap(), wn = new WeakMap(), Mn = new WeakMap(), Si = new WeakMap(), Pn = new WeakMap(), ma = new WeakMap(), ki = new WeakMap(), Zo = new WeakMap(), Ko = new WeakMap(), Jo = new WeakMap(), Ti = new WeakMap(), Ct = new WeakMap(), Qo = new WeakMap(), Cn = new WeakMap(), Sn = new WeakMap(), kn = new WeakMap(), Ze = new WeakMap(), qi = new WeakMap(), pr = new WeakSet(), Ip = function(e) {
  const t = [], i = [], n = [], o = [];
  for (const [r, a] of e)
    r.needsPlugin(this.actualOptions) && (t.push(a), a.particleCreated && i.push(a), a.particleDestroyed && n.push(a), a.particlePosition && o.push(a));
  m(this, Qo, Object.freeze(t)), m(this, Zo, Object.freeze(i)), m(this, Ko, Object.freeze(n)), m(this, Jo, Object.freeze(o));
}, zp = function(e) {
  try {
    if (!c(this, Cn) && c(this, Si) !== void 0 && e < c(this, Si) + He / this.fpsLimit) {
      this.draw(!1);
      return;
    }
    if (c(this, Si) ?? m(this, Si, e), h0(c(this, bn), e - c(this, Si), this.fpsLimit, c(this, Cn)), this.addLifeTime(c(this, bn).value), m(this, Si, e), c(this, bn).value > He) {
      this.draw(!1);
      return;
    }
    if (this.canvas.render.drawParticles(c(this, bn)), !this.alive()) {
      this.destroy();
      return;
    }
    this.animationStatus && this.draw(!1);
  } catch (t) {
    Ui().error("error in animation loop", t);
  }
};
const p0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  Container: f0
}, Symbol.toStringTag, { value: "Module" }));
var ga, er;
class m0 {
  constructor(e) {
    d(this, "layer", ft.CanvasSetup);
    y(this, ga);
    y(this, er);
    m(this, ga, e);
  }
  drawParticleCleanup(e, t) {
    var i;
    (i = t.options.blend) != null && i.enable && (e.globalCompositeOperation = t.originalBlendMode ?? Th, t.originalBlendMode = void 0);
  }
  drawParticleSetup(e, t) {
    var i;
    (i = t.options.blend) != null && i.enable && (t.originalBlendMode = e.globalCompositeOperation, e.globalCompositeOperation = t.options.blend.mode);
  }
  drawSettingsCleanup(e) {
    c(this, er) && (e.globalCompositeOperation = c(this, er));
  }
  drawSettingsSetup(e) {
    const t = e.globalCompositeOperation, i = c(this, ga).actualOptions.blend;
    m(this, er, t), e.globalCompositeOperation = i != null && i.enable ? i.mode : t;
  }
}
ga = new WeakMap(), er = new WeakMap();
const g0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  BlendPluginInstance: m0
}, Symbol.toStringTag, { value: "Module" })), Gd = 60, Yd = 0, y0 = 0.01, v0 = 0, pl = 1;
function b0(s) {
  const e = s.initialPosition, t = e.x - s.position.x, i = e.y - s.position.y, n = Math.abs(t), o = Math.abs(i), { maxDistance: r } = s.retina, a = r.horizontal, l = r.vertical;
  if (!a && !l)
    return;
  const u = (a && n >= a) ?? !1, h = (l && o >= l) ?? !1;
  if ((u || h) && !s.misplaced)
    s.misplaced = !!a && n > a || !!l && o > l, a && (s.velocity.x = s.velocity.y * z - s.velocity.x), l && (s.velocity.y = s.velocity.x * z - s.velocity.y);
  else if ((!a || n < a) && (!l || o < l) && s.misplaced)
    s.misplaced = !1;
  else if (s.misplaced) {
    const f = s.position, p = s.velocity;
    a && (f.x < e.x && p.x < Ce || f.x > e.x && p.x > Ce) && (p.x *= -ue()), l && (f.y < e.y && p.y < Ce || f.y > e.y && p.y > Ce) && (p.y *= -ue());
  }
}
function x0(s, e, t, i, n, o, r) {
  M0(s, r);
  const a = s.gravity, l = a != null && a.enable && a.inverse ? -fe : fe, u = s.velocity.x, h = s.velocity.y, f = r.factor || fe, p = s.moveDecay ?? pl, g = p < 0 ? p : p ** f, v = n && t ? n / (Gd * t) : 0, x = a != null && a.enable && t ? l * a.acceleration / (Gd * t) : 0, M = (ne) => p <= 0 || p === pl ? ne * f : ne * (fe - g) / -Math.log(p);
  p > 0 && s.velocity.multTo(g), s.velocity.x += M(v), s.velocity.y += M(x), p <= 0 && s.velocity.multTo(g);
  const P = s.velocity.mult(t);
  let C = !1;
  a != null && a.enable && i > Ce && (!a.inverse && P.y >= Ce && P.y >= i || a.inverse && P.y <= Ce && P.y <= -i) && (P.y = l * i, C = !0, t && (s.velocity.y = P.y / t));
  const k = p > 0 && p < pl;
  if (k) {
    const ne = -Math.log(p), A = (fe - g) / ne, oe = (f - A) / ne;
    P.x = (u * A + v * oe) * t, P.y = C ? s.velocity.y * t * f : (h * A + x * oe) * t;
  }
  const O = s.options.zIndex, E = (fe - s.zIndexFactor) ** O.velocityRate;
  P.multTo(E), P.multTo(o), k || P.multTo(f);
  const { position: _ } = s;
  _.addTo(P), e.vibrate && (_.x += Math.sin(_.x * Math.cos(_.y)) * o, _.y += Math.cos(_.y * Math.sin(_.x)) * o);
}
function w0(s, e, t, i) {
  if (!e.spin)
    return;
  const n = e.spin.direction === oi.clockwise, o = {
    x: n ? Math.cos : Math.sin,
    y: n ? Math.sin : Math.cos
  };
  e.position.x = e.spin.center.x + e.spin.radius * o.x(e.spin.angle) * i, e.position.y = e.spin.center.y + e.spin.radius * o.y(e.spin.angle) * i, e.spin.radius += e.spin.acceleration * i;
  const r = Math.max(s.canvas.size.width, s.canvas.size.height), a = r * z;
  e.spin.radius > a ? (e.spin.radius = a, e.spin.acceleration *= -fe) : e.spin.radius < Yd && (e.spin.radius = Yd, e.spin.acceleration *= -fe), e.spin.angle += t * y0 * (fe - e.spin.radius / r);
}
function M0(s, e) {
  var a;
  const t = s.options, i = t.move.path;
  if (!i.enable)
    return;
  const o = s.pathDelay ?? v0;
  if (s.lastPathTime <= o) {
    s.lastPathTime += e.value;
    return;
  }
  const r = (a = s.pathGenerator) == null ? void 0 : a.generate(s, e);
  r && s.velocity.addTo(r), i.clamp && (s.velocity.x = Z(s.velocity.x, -fe, fe), s.velocity.y = Z(s.velocity.y, -fe, fe)), s.lastPathTime -= o;
}
function P0(s) {
  const e = s.getModifier("slow");
  return e != null && e.enabled ? e.speedFactor ?? fe : fe;
}
function C0(s, e) {
  const t = e.options, i = t.move.spin;
  if (!i.enable)
    return;
  const n = i.position ?? { x: 50, y: 50 }, o = 0.01, r = {
    x: n.x * o * s.canvas.size.width,
    y: n.y * o * s.canvas.size.height
  }, a = e.getPosition(), l = Sa(a, r), u = T(i.acceleration);
  e.retina.spinAcceleration = u * s.retina.pixelRatio, e.spin = {
    center: r,
    direction: e.velocity.x >= Ce ? oi.clockwise : oi.counterClockwise,
    angle: ue() * Ts,
    radius: l,
    acceleration: e.retina.spinAcceleration
  };
}
const S0 = 1;
var Tn, ya, va, nu;
class k0 {
  constructor(e, t) {
    y(this, va);
    d(this, "availablePathGenerators");
    d(this, "pathGenerators");
    y(this, Tn);
    y(this, ya);
    m(this, ya, e), m(this, Tn, t), this.availablePathGenerators = /* @__PURE__ */ new Map(), this.pathGenerators = /* @__PURE__ */ new Map();
  }
  destroy() {
    this.availablePathGenerators = /* @__PURE__ */ new Map(), this.pathGenerators = /* @__PURE__ */ new Map();
  }
  isEnabled(e) {
    return !e.destroyed && e.options.move.enable;
  }
  particleCreated(e) {
    const t = e.options, i = t.move, n = i.gravity, o = i.path;
    if (e.moveDecay = Dh - T(i.decay), e.pathDelay = T(o.delay.value) * He, o.generator) {
      let r = this.pathGenerators.get(o.generator);
      r || (r = this.availablePathGenerators.get(o.generator), r && (this.pathGenerators.set(o.generator, r), r.init())), e.pathGenerator = r;
    }
    e.gravity = {
      enable: n.enable,
      acceleration: T(n.acceleration),
      inverse: n.inverse
    }, C0(c(this, Tn), e);
  }
  particleDestroyed(e) {
    const t = e.pathGenerator;
    t == null || t.reset(e);
  }
  particleUpdate(e, t) {
    const i = e.options, n = i.move;
    if (!n.enable)
      return;
    const o = c(this, Tn), r = P0(e), a = o.retina.reduceFactor, l = e.retina.moveSpeed, u = e.retina.moveDrift, h = e.size.max, f = n.size ? e.getRadius() / h : S0, p = l * f * r * z, g = e.retina.maxSpeed;
    n.spin.enable ? w0(o, e, p * (t.factor || fe), a) : x0(e, n, p, g, u, a, t), b0(e);
  }
  preInit() {
    return b(this, va, nu).call(this);
  }
  redrawInit() {
    return b(this, va, nu).call(this);
  }
  update() {
    for (const e of this.pathGenerators.values())
      e.update();
  }
}
Tn = new WeakMap(), ya = new WeakMap(), va = new WeakSet(), nu = async function() {
  const e = c(this, ya);
  if (e.initializers.pathGenerators) {
    this.availablePathGenerators = await Sl(c(this, Tn), e.initializers.pathGenerators), this.pathGenerators = /* @__PURE__ */ new Map();
    for (const t of this.pathGenerators.values())
      t.init();
  }
};
const T0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  MovePluginInstance: k0
}, Symbol.toStringTag, { value: "Module" })), _0 = 500;
var tr, _n, _i, ir, Ut, On, Q, Lp, Fp, Ap, ou, Np, ru, Sr, nc, au, qp, Bp;
class O0 {
  constructor(e, t) {
    y(this, Q);
    y(this, tr, !0);
    y(this, _n);
    y(this, _i);
    y(this, ir);
    y(this, Ut);
    y(this, On);
    m(this, _i, e), m(this, _n, []), m(this, Ut, t), m(this, On, /* @__PURE__ */ new Map()), m(this, ir, {
      mouseDown: () => {
        b(this, Q, Np).call(this);
      },
      mouseLeave: () => {
        b(this, Q, Sr).call(this);
      },
      mouseMove: (i) => {
        b(this, Q, nc).call(this, i);
      },
      mouseUp: (i) => {
        b(this, Q, ru).call(this, i);
      },
      touchStart: (i) => {
        b(this, Q, Bp).call(this, i);
      },
      touchMove: (i) => {
        b(this, Q, nc).call(this, i);
      },
      touchEnd: (i) => {
        b(this, Q, au).call(this, i);
      },
      touchCancel: (i) => {
        b(this, Q, au).call(this, i);
      },
      touchEndClick: (i) => {
        b(this, Q, qp).call(this, i);
      },
      visibilityChange: () => {
        b(this, Q, Fp).call(this);
      }
    });
  }
  addListeners() {
    b(this, Q, ou).call(this, !0);
  }
  init() {
    c(this, _n).length = 0;
    for (const e of c(this, _i).plugins.filter((t) => !!t.clickPositionValid))
      c(this, _n).push(e);
  }
  removeListeners() {
    b(this, Q, ou).call(this, !1);
  }
}
tr = new WeakMap(), _n = new WeakMap(), _i = new WeakMap(), ir = new WeakMap(), Ut = new WeakMap(), On = new WeakMap(), Q = new WeakSet(), Lp = function(e) {
  var o;
  const t = c(this, _i), i = c(this, Ut), n = t.actualOptions;
  if (c(this, tr)) {
    const r = i.interactivityData.mouse, a = r.position;
    if (!a)
      return;
    r.clickPosition = { ...a }, r.clickTime = performance.now();
    const l = (o = n.interactivity) == null ? void 0 : o.events.onClick;
    if (!(l != null && l.mode))
      return;
    Jt(l.mode, (u) => {
      i.handleClickMode(u);
    });
  }
  e.type === "touchend" && setTimeout(() => {
    b(this, Q, Sr).call(this);
  }, _0);
}, Fp = function() {
  b(this, Q, Sr).call(this);
}, Ap = function(e) {
  var h;
  const t = c(this, ir), i = c(this, _i), n = c(this, Ut), o = i.actualOptions, r = n.interactivityData.element;
  if (!r)
    return;
  const a = r, l = i.canvas;
  l.setPointerEvents(a === l.domElement ? "initial" : "none"), Bt(r, Rs, t.mouseMove, e), Bt(r, bf, t.touchStart, e), Bt(r, xf, t.touchMove, e);
  const u = !!((h = o.interactivity) != null && h.events.onClick.enable);
  Bt(r, Rl, t.touchEndClick, e && u), Bt(r, Rl, t.touchEnd, e && !u), Bt(r, zv, t.mouseUp, e), Bt(r, Iv, t.mouseDown, e), Bt(r, Dl, t.mouseLeave, e), Bt(r, wf, t.touchCancel, e);
}, ou = function(e) {
  var l;
  const t = c(this, ir), i = c(this, _i), n = c(this, Ut), o = i.actualOptions, r = (l = o.interactivity) == null ? void 0 : l.detectsOn, a = i.canvas.domElement;
  r === go.window ? n.interactivityData.element = Gt() : r === go.parent && a ? n.interactivityData.element = a.parentElement ?? a.parentNode : n.interactivityData.element = a, b(this, Q, Ap).call(this, e), Bt(document, _h, t.visibilityChange, e, !1);
}, Np = function() {
  const { interactivityData: e } = c(this, Ut), { mouse: t } = e;
  t.clicking = !0, t.downPosition = t.position;
}, ru = function(e) {
  var a, l;
  const t = c(this, _i), i = c(this, Ut), n = t.actualOptions, { mouse: o } = i.interactivityData;
  o.inside = !0;
  const r = o.position;
  if (r && ((a = n.interactivity) != null && a.events.onClick.enable)) {
    let u = !1;
    for (const h of c(this, _n))
      if (u = ((l = h.clickPositionValid) == null ? void 0 : l.call(h, r)) ?? !1, u)
        break;
    u || b(this, Q, Lp).call(this, e);
  }
  o.clicking = !1;
}, Sr = function() {
  const { interactivityData: e } = c(this, Ut), { mouse: t } = e;
  delete t.position, delete t.clickPosition, delete t.downPosition, e.status = Dl, t.inside = !1, t.clicking = !1;
}, nc = function(e) {
  var u;
  const t = c(this, _i), i = c(this, Ut), n = t.actualOptions, o = i.interactivityData, r = t.canvas.domElement;
  if (!o.element)
    return;
  o.mouse.inside = !0;
  let a;
  if (e.type.startsWith("pointer")) {
    m(this, tr, !0);
    const h = e;
    if (o.element === Gt()) {
      if (r) {
        const f = r.getBoundingClientRect();
        a = {
          x: h.clientX - f.left,
          y: h.clientY - f.top
        };
      }
    } else if (((u = n.interactivity) == null ? void 0 : u.detectsOn) === go.parent) {
      const f = h.target, p = h.currentTarget;
      if (r) {
        const g = f.getBoundingClientRect(), v = p.getBoundingClientRect(), x = r.getBoundingClientRect();
        a = {
          x: h.offsetX + X * g.left - (v.left + x.left),
          y: h.offsetY + X * g.top - (v.top + x.top)
        };
      } else
        a = {
          x: h.offsetX,
          y: h.offsetY
        };
    } else h.target === r && (a = {
      x: h.offsetX,
      y: h.offsetY
    });
  } else if (m(this, tr, e.type !== "touchmove"), r) {
    const h = e, f = h.touches[h.touches.length - sg], p = r.getBoundingClientRect();
    if (!f)
      return;
    a = {
      x: f.clientX - p.left,
      y: f.clientY - p.top
    };
  }
  const l = t.retina.pixelRatio;
  a && (a.x *= l, a.y *= l), o.mouse.position = a, o.status = Rs;
}, au = function(e) {
  const t = e, i = Array.from(t.changedTouches);
  for (const n of i)
    c(this, On).delete(n.identifier);
  b(this, Q, Sr).call(this);
}, qp = function(e) {
  const t = e, i = Array.from(t.changedTouches);
  for (const n of i)
    c(this, On).delete(n.identifier);
  b(this, Q, ru).call(this, e);
}, Bp = function(e) {
  const t = e, i = Array.from(t.changedTouches);
  for (const o of i)
    c(this, On).set(o.identifier, performance.now());
  b(this, Q, nc).call(this, e);
  const { mouse: n } = c(this, Ut).interactivityData;
  n.clicking = !0, n.downPosition = n.position;
};
const D0 = 1, R0 = 1, Zd = 0;
function E0(s) {
  if (!(typeof IntersectionObserver > "u"))
    return new IntersectionObserver(s);
}
var Ht, Oi, Dn, Di, Ps, Cs, ba, wc, Vp;
class I0 {
  constructor(e, t) {
    y(this, wc);
    d(this, "interactivityData");
    d(this, "interactors");
    y(this, Ht);
    y(this, Oi);
    y(this, Dn);
    y(this, Di);
    y(this, Ps);
    y(this, Cs);
    y(this, ba);
    m(this, Oi, t), m(this, ba, e), this.interactors = [], m(this, Di, []), m(this, Cs, []), m(this, Ht, /* @__PURE__ */ new Map()), m(this, Dn, new O0(t, this)), this.interactivityData = {
      mouse: {
        clicking: !1,
        inside: !1
      }
    }, m(this, Ps, E0((i) => {
      b(this, wc, Vp).call(this, i);
    }));
  }
  addClickHandler(e) {
    const t = c(this, Oi), i = this.interactivityData;
    if (t.destroyed)
      return;
    const n = i.element;
    if (!n)
      return;
    const o = (g, v, x) => {
      if (t.destroyed)
        return;
      const M = t.retina.pixelRatio, P = {
        x: v.x * M,
        y: v.y * M
      }, C = t.particles.grid.queryCircle(P, x * M);
      e(g, C);
    }, r = (g) => {
      if (t.destroyed)
        return;
      const v = g, x = {
        x: v.offsetX,
        y: v.offsetY
      };
      o(g, x, D0);
    }, a = () => {
      t.destroyed || (f = !0, p = !1);
    }, l = () => {
      t.destroyed || (p = !0);
    }, u = (g) => {
      if (!t.destroyed) {
        if (f && !p) {
          const v = g, x = v.touches[v.touches.length - R0];
          if (!x)
            return;
          const M = t.canvas.domElement, P = M ? M.getBoundingClientRect() : void 0, C = {
            x: x.clientX - (P ? P.left : Zd),
            y: x.clientY - (P ? P.top : Zd)
          };
          o(g, C, Math.max(x.radiusX, x.radiusY));
        }
        f = !1, p = !1;
      }
    }, h = () => {
      t.destroyed || (f = !1, p = !1);
    };
    let f = !1, p = !1;
    c(this, Ht).set(Ev, r), c(this, Ht).set(bf, a), c(this, Ht).set(xf, l), c(this, Ht).set(Rl, u), c(this, Ht).set(wf, h);
    for (const [g, v] of c(this, Ht))
      n.addEventListener(g, v);
  }
  addListeners() {
    c(this, Dn).addListeners();
  }
  clearClickHandlers() {
    var i;
    const e = c(this, Oi), t = this.interactivityData;
    if (!e.destroyed) {
      for (const [n, o] of c(this, Ht))
        (i = t.element) == null || i.removeEventListener(n, o);
      c(this, Ht).clear();
    }
  }
  externalInteract(e) {
    for (const t of c(this, Di)) {
      const i = this.interactivityData;
      t.isEnabled(i) && t.interact(i, e);
    }
  }
  handleClickMode(e) {
    var i;
    if (c(this, Oi).destroyed)
      return;
    const t = this.interactivityData;
    for (const n of c(this, Di))
      (i = n.handleClickMode) == null || i.call(n, e, t);
  }
  init() {
    c(this, Dn).init();
    for (const e of this.interactors) {
      switch (e.type) {
        case lr.external:
          c(this, Di).push(e);
          break;
        case lr.particles:
          c(this, Cs).push(e);
          break;
      }
      e.init();
    }
  }
  async initInteractors() {
    const e = c(this, ba);
    e.initializers.interactors && (this.interactors = await Bh(c(this, Oi), e.initializers.interactors), m(this, Di, []), m(this, Cs, []));
  }
  particlesInteract(e, t) {
    const i = this.interactivityData;
    for (const n of c(this, Di))
      n.clear(e, t);
    for (const n of c(this, Cs))
      n.isEnabled(e, i) && n.interact(e, i, t);
  }
  removeListeners() {
    c(this, Dn).removeListeners();
  }
  reset(e) {
    const t = this.interactivityData;
    for (const i of c(this, Di))
      i.isEnabled(t) && i.reset(t, e);
    for (const i of c(this, Cs))
      i.isEnabled(e, t) && i.reset(t, e);
  }
  startObserving() {
    const e = this.interactivityData;
    e.element instanceof HTMLElement && c(this, Ps) && c(this, Ps).observe(e.element);
  }
  stopObserving() {
    const e = this.interactivityData;
    e.element instanceof HTMLElement && c(this, Ps) && c(this, Ps).unobserve(e.element);
  }
  updateMaxDistance() {
    let e = 0;
    for (const i of this.interactors)
      i.maxDistance > e && (e = i.maxDistance);
    const t = c(this, Oi);
    t.particles.grid.cellSize = e * t.retina.pixelRatio;
  }
}
Ht = new WeakMap(), Oi = new WeakMap(), Dn = new WeakMap(), Di = new WeakMap(), Ps = new WeakMap(), Cs = new WeakMap(), ba = new WeakMap(), wc = new WeakSet(), Vp = function(e) {
  const t = c(this, Oi);
  if (!(t.destroyed || !t.actualOptions.pauseOnOutsideViewport))
    for (const i of e)
      i.target === this.interactivityData.element && (i.isIntersecting ? t.play() : t.pause());
};
var gt;
class z0 {
  constructor(e, t) {
    y(this, gt);
    t.addClickHandler = (i) => {
      var n;
      (n = t.interactionManager) == null || n.addClickHandler(i);
    }, t.interactionManager = new I0(e, t), m(this, gt, t);
  }
  addClickHandler(e) {
    var t;
    (t = c(this, gt).interactionManager) == null || t.addClickHandler(e);
  }
  clearClickHandlers() {
    var e;
    (e = c(this, gt).interactionManager) == null || e.clearClickHandlers();
  }
  destroy() {
    this.clearClickHandlers();
  }
  particleCreated(e) {
    const t = e, i = c(this, gt), n = new vf(i);
    n.load(i.actualOptions.interactivity), n.load(t.options.interactivity), t.interactivity = n;
  }
  particleReset(e) {
    var t;
    (t = c(this, gt).interactionManager) == null || t.reset(e);
  }
  postParticleUpdate(e, t) {
    var i;
    (i = c(this, gt).interactionManager) == null || i.particlesInteract(e, t);
  }
  postUpdate(e) {
    var i, n;
    const t = c(this, gt);
    (i = t.interactionManager) == null || i.externalInteract(e), (n = t.interactionManager) == null || n.updateMaxDistance();
  }
  async preInit() {
    var t, i;
    const e = c(this, gt);
    await ((t = e.interactionManager) == null ? void 0 : t.initInteractors()), (i = e.interactionManager) == null || i.init();
  }
  async redrawInit() {
    var t, i;
    const e = c(this, gt);
    await ((t = e.interactionManager) == null ? void 0 : t.initInteractors()), (i = e.interactionManager) == null || i.init();
  }
  start() {
    var t, i;
    const e = c(this, gt);
    return (t = e.interactionManager) == null || t.addListeners(), (i = e.interactionManager) == null || i.startObserving(), Promise.resolve();
  }
  stop() {
    var e, t;
    (e = c(this, gt).interactionManager) == null || e.removeListeners(), (t = c(this, gt).interactionManager) == null || t.stopObserving();
  }
}
gt = new WeakMap();
const L0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  InteractivityPluginInstance: z0
}, Symbol.toStringTag, { value: "Module" }));
var xa, wa;
class F0 {
  constructor(e, t) {
    y(this, xa);
    y(this, wa);
    m(this, wa, e), m(this, xa, t);
  }
  destroy() {
    var e;
    (e = c(this, wa).images) == null || e.delete(c(this, xa));
  }
}
xa = new WeakMap(), wa = new WeakMap();
const A0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  ImagePreloaderInstance: F0
}, Symbol.toStringTag, { value: "Module" })), N0 = 0;
var Ma, Mc, $p;
class q0 {
  constructor(e) {
    y(this, Mc);
    y(this, Ma);
    m(this, Ma, e);
  }
  checkParticlePosition(e, t, i) {
    return !b(this, Mc, $p).call(this, e, t, i);
  }
}
Ma = new WeakMap(), Mc = new WeakSet(), $p = function(e, t, i) {
  const n = e.options.collisions;
  if (!(n != null && n.enable))
    return !1;
  const o = n.overlap;
  if (o.enable)
    return !1;
  const r = o.retries;
  if (r >= N0 && i > r)
    throw new Error(ct(Qx.overlapNotPlaced));
  return !!c(this, Ma).particles.find((a) => {
    const l = e.getRadius() + a.getRadius();
    return l > 0 && Ca(t, a.position) < l * l;
  });
};
const B0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  OverlapPluginInstance: q0
}, Symbol.toStringTag, { value: "Module" }));
function V0(s) {
  return [...s].sort((e, t) => e - t).join("_");
}
function Kd(s, e) {
  const t = V0(s.map((n) => n.id));
  let i = e.get(t);
  return i === void 0 && (i = ue(), e.set(t, i)), i;
}
const Jd = 0, Qd = 0, eh = 0, $0 = 1, U0 = 0;
var sr, St, Ss, nr, Kt, Up, cu, lu, Hp;
class H0 {
  constructor(e, t) {
    y(this, Kt);
    y(this, sr, /* @__PURE__ */ new Map());
    y(this, St);
    y(this, Ss);
    y(this, nr);
    m(this, nr, e), m(this, St, t), m(this, Ss, { links: /* @__PURE__ */ new Map(), triangles: /* @__PURE__ */ new Map() });
  }
  drawParticle(e, t) {
    var P;
    const { links: i, options: n } = t;
    if (!(i != null && i.length) || !n.links)
      return;
    const o = n.links, r = t.retina.linksWidth ?? Qd, a = t.getPosition(), l = (P = t.options.twinkle) == null ? void 0 : P.links, u = o.triangles.enable, h = u ? new Set(i.map((C) => C.destination.id)) : null, f = e.globalAlpha;
    let p = "", g = -1, v = -1, x = !1;
    const M = () => {
      x && (e.stroke(), x = !1);
    };
    for (const C of i) {
      if (o.frequency < $0 && b(this, Kt, lu).call(this, t, C.destination) > o.frequency)
        continue;
      const k = C.destination.getPosition();
      if (u && !C.isWarped && h && (M(), b(this, Kt, Up).call(this, n, t, C, h, a, k, e)), C.opacity <= Jd || r <= Qd || !o.enable)
        continue;
      let O = C.opacity, E = C.color;
      const _ = l != null && l.enable && ue() < l.frequency ? Bn(c(this, nr), l.color) : void 0;
      if (l && _ && (E = _, O = T(l.opacity)), !E) {
        const A = o.id !== void 0 ? c(this, St).particles.linksColors.get(o.id) : c(this, St).particles.linksColor;
        E = xu(t, C.destination, A);
      }
      if (!E)
        continue;
      const ne = b(this, Kt, cu).call(this, E);
      if ((ne !== p || r !== g || O !== v) && (M(), e.strokeStyle = ne, e.lineWidth = r, e.globalAlpha = O, p = ne, g = r, v = O, e.beginPath(), x = !0), C.isWarped) {
        const A = c(this, St).canvas.size, oe = k.x - a.x, re = k.y - a.y;
        let ge = q.x, ke = q.y;
        Math.abs(oe) > A.width * z && (ge = oe > eh ? -A.width : A.width), Math.abs(re) > A.height * z && (ke = re > eh ? -A.height : A.height), e.moveTo(a.x, a.y), e.lineTo(k.x + ge, k.y + ke), e.moveTo(a.x - ge, a.y - ke), e.lineTo(k.x, k.y);
      } else
        e.moveTo(a.x, a.y), e.lineTo(k.x, k.y);
    }
    M(), e.globalAlpha = f;
  }
  init() {
    return c(this, Ss).links.clear(), c(this, Ss).triangles.clear(), c(this, sr).clear(), Promise.resolve();
  }
  particleCreated(e) {
    if (e.links = [], !e.options.links)
      return;
    e.linksDistance = e.options.links.distance, e.linksWidth = e.options.links.width;
    const t = c(this, St).retina.pixelRatio;
    e.retina.linksDistance = e.linksDistance * t, e.retina.linksWidth = e.linksWidth * t;
  }
  particleDestroyed(e) {
    e.links = [];
  }
}
sr = new WeakMap(), St = new WeakMap(), Ss = new WeakMap(), nr = new WeakMap(), Kt = new WeakSet(), Up = function(e, t, i, n, o, r, a) {
  var f, p, g;
  const l = i.destination, u = (f = e.links) == null ? void 0 : f.triangles;
  if (!(u != null && u.enable) || !((p = l.options.links) != null && p.triangles.enable))
    return;
  const h = l.links;
  if (h != null && h.length)
    for (const v of h) {
      if (v.isWarped || b(this, Kt, lu).call(this, l, v.destination) > l.options.links.frequency || !n.has(v.destination.id))
        continue;
      const x = v.destination;
      if (b(this, Kt, Hp).call(this, t, l, x) > (((g = e.links) == null ? void 0 : g.triangles.frequency) ?? U0))
        continue;
      const M = u.opacity ?? (i.opacity + v.opacity) * z, P = Bn(c(this, nr), u.color) ?? i.color;
      if (!P || M <= Jd)
        continue;
      const C = x.getPosition();
      a.save(), a.fillStyle = b(this, Kt, cu).call(this, P), a.globalAlpha = M, a.beginPath(), a.moveTo(o.x, o.y), a.lineTo(r.x, r.y), a.lineTo(C.x, C.y), a.closePath(), a.fill(), a.restore();
    }
}, cu = function(e) {
  const t = `${e.r},${e.g},${e.b}-${c(this, St).hdr}-${c(this, St).peakNits}-${c(this, St).hdrMode}`;
  let i = c(this, sr).get(t);
  return i || (i = Ta(e, c(this, St).hdr, void 0, c(this, St).peakNits, c(this, St).hdrMode), c(this, sr).set(t, i)), i;
}, lu = function(e, t) {
  return Kd([e, t], c(this, Ss).links);
}, Hp = function(e, t, i) {
  return Kd([e, t, i], c(this, Ss).triangles);
};
const j0 = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  LinkInstance: H0
}, Symbol.toStringTag, { value: "Module" }));
export {
  K0 as mountBootAnimation
};
