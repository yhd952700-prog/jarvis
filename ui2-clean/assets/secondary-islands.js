var vh = (e) => {
  throw TypeError(e);
};
var xh = (e, t, n) => t.has(e) || vh("Cannot " + n);
var Ue = (e, t, n) => (xh(e, t, "read from private field"), n ? n.call(e) : t.get(e)), yh = (e, t, n) => t.has(e) ? vh("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(e) : t.set(e, n), xc = (e, t, n, r) => (xh(e, t, "write to private field"), r ? r.call(e, n) : t.set(e, n), n);
function Ij(e, t) {
  for (var n = 0; n < t.length; n++) {
    const r = t[n];
    if (typeof r != "string" && !Array.isArray(r)) {
      for (const o in r)
        if (o !== "default" && !(o in e)) {
          const s = Object.getOwnPropertyDescriptor(r, o);
          s && Object.defineProperty(e, o, s.get ? s : {
            enumerable: !0,
            get: () => r[o]
          });
        }
    }
  }
  return Object.freeze(Object.defineProperty(e, Symbol.toStringTag, { value: "Module" }));
}
function qg(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Qg = { exports: {} }, Pa = {}, Zg = { exports: {} }, oe = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var ys = Symbol.for("react.element"), Tj = Symbol.for("react.portal"), Dj = Symbol.for("react.fragment"), Mj = Symbol.for("react.strict_mode"), Fj = Symbol.for("react.profiler"), Aj = Symbol.for("react.provider"), Oj = Symbol.for("react.context"), Lj = Symbol.for("react.forward_ref"), zj = Symbol.for("react.suspense"), $j = Symbol.for("react.memo"), Vj = Symbol.for("react.lazy"), wh = Symbol.iterator;
function Bj(e) {
  return e === null || typeof e != "object" ? null : (e = wh && e[wh] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Jg = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, ev = Object.assign, tv = {};
function qo(e, t, n) {
  this.props = e, this.context = t, this.refs = tv, this.updater = n || Jg;
}
qo.prototype.isReactComponent = {};
qo.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
qo.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function nv() {
}
nv.prototype = qo.prototype;
function xf(e, t, n) {
  this.props = e, this.context = t, this.refs = tv, this.updater = n || Jg;
}
var yf = xf.prototype = new nv();
yf.constructor = xf;
ev(yf, qo.prototype);
yf.isPureReactComponent = !0;
var Sh = Array.isArray, rv = Object.prototype.hasOwnProperty, wf = { current: null }, ov = { key: !0, ref: !0, __self: !0, __source: !0 };
function iv(e, t, n) {
  var r, o = {}, s = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (s = "" + t.key), t) rv.call(t, r) && !ov.hasOwnProperty(r) && (o[r] = t[r]);
  var a = arguments.length - 2;
  if (a === 1) o.children = n;
  else if (1 < a) {
    for (var c = Array(a), u = 0; u < a; u++) c[u] = arguments[u + 2];
    o.children = c;
  }
  if (e && e.defaultProps) for (r in a = e.defaultProps, a) o[r] === void 0 && (o[r] = a[r]);
  return { $$typeof: ys, type: e, key: s, ref: l, props: o, _owner: wf.current };
}
function Hj(e, t) {
  return { $$typeof: ys, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function Sf(e) {
  return typeof e == "object" && e !== null && e.$$typeof === ys;
}
function Uj(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var jh = /\/+/g;
function yc(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? Uj("" + e.key) : t.toString(36);
}
function gl(e, t, n, r, o) {
  var s = typeof e;
  (s === "undefined" || s === "boolean") && (e = null);
  var l = !1;
  if (e === null) l = !0;
  else switch (s) {
    case "string":
    case "number":
      l = !0;
      break;
    case "object":
      switch (e.$$typeof) {
        case ys:
        case Tj:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + yc(l, 0) : r, Sh(o) ? (n = "", e != null && (n = e.replace(jh, "$&/") + "/"), gl(o, t, n, "", function(u) {
    return u;
  })) : o != null && (Sf(o) && (o = Hj(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(jh, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", Sh(e)) for (var a = 0; a < e.length; a++) {
    s = e[a];
    var c = r + yc(s, a);
    l += gl(s, t, n, c, o);
  }
  else if (c = Bj(e), typeof c == "function") for (e = c.call(e), a = 0; !(s = e.next()).done; ) s = s.value, c = r + yc(s, a++), l += gl(s, t, n, c, o);
  else if (s === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return l;
}
function Fs(e, t, n) {
  if (e == null) return e;
  var r = [], o = 0;
  return gl(e, r, "", "", function(s) {
    return t.call(n, s, o++);
  }), r;
}
function Wj(e) {
  if (e._status === -1) {
    var t = e._result;
    t = t(), t.then(function(n) {
      (e._status === 0 || e._status === -1) && (e._status = 1, e._result = n);
    }, function(n) {
      (e._status === 0 || e._status === -1) && (e._status = 2, e._result = n);
    }), e._status === -1 && (e._status = 0, e._result = t);
  }
  if (e._status === 1) return e._result.default;
  throw e._result;
}
var ot = { current: null }, vl = { transition: null }, Gj = { ReactCurrentDispatcher: ot, ReactCurrentBatchConfig: vl, ReactCurrentOwner: wf };
function sv() {
  throw Error("act(...) is not supported in production builds of React.");
}
oe.Children = { map: Fs, forEach: function(e, t, n) {
  Fs(e, function() {
    t.apply(this, arguments);
  }, n);
}, count: function(e) {
  var t = 0;
  return Fs(e, function() {
    t++;
  }), t;
}, toArray: function(e) {
  return Fs(e, function(t) {
    return t;
  }) || [];
}, only: function(e) {
  if (!Sf(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
oe.Component = qo;
oe.Fragment = Dj;
oe.Profiler = Fj;
oe.PureComponent = xf;
oe.StrictMode = Mj;
oe.Suspense = zj;
oe.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Gj;
oe.act = sv;
oe.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = ev({}, e.props), o = e.key, s = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (s = t.ref, l = wf.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var a = e.type.defaultProps;
    for (c in t) rv.call(t, c) && !ov.hasOwnProperty(c) && (r[c] = t[c] === void 0 && a !== void 0 ? a[c] : t[c]);
  }
  var c = arguments.length - 2;
  if (c === 1) r.children = n;
  else if (1 < c) {
    a = Array(c);
    for (var u = 0; u < c; u++) a[u] = arguments[u + 2];
    r.children = a;
  }
  return { $$typeof: ys, type: e.type, key: o, ref: s, props: r, _owner: l };
};
oe.createContext = function(e) {
  return e = { $$typeof: Oj, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: Aj, _context: e }, e.Consumer = e;
};
oe.createElement = iv;
oe.createFactory = function(e) {
  var t = iv.bind(null, e);
  return t.type = e, t;
};
oe.createRef = function() {
  return { current: null };
};
oe.forwardRef = function(e) {
  return { $$typeof: Lj, render: e };
};
oe.isValidElement = Sf;
oe.lazy = function(e) {
  return { $$typeof: Vj, _payload: { _status: -1, _result: e }, _init: Wj };
};
oe.memo = function(e, t) {
  return { $$typeof: $j, type: e, compare: t === void 0 ? null : t };
};
oe.startTransition = function(e) {
  var t = vl.transition;
  vl.transition = {};
  try {
    e();
  } finally {
    vl.transition = t;
  }
};
oe.unstable_act = sv;
oe.useCallback = function(e, t) {
  return ot.current.useCallback(e, t);
};
oe.useContext = function(e) {
  return ot.current.useContext(e);
};
oe.useDebugValue = function() {
};
oe.useDeferredValue = function(e) {
  return ot.current.useDeferredValue(e);
};
oe.useEffect = function(e, t) {
  return ot.current.useEffect(e, t);
};
oe.useId = function() {
  return ot.current.useId();
};
oe.useImperativeHandle = function(e, t, n) {
  return ot.current.useImperativeHandle(e, t, n);
};
oe.useInsertionEffect = function(e, t) {
  return ot.current.useInsertionEffect(e, t);
};
oe.useLayoutEffect = function(e, t) {
  return ot.current.useLayoutEffect(e, t);
};
oe.useMemo = function(e, t) {
  return ot.current.useMemo(e, t);
};
oe.useReducer = function(e, t, n) {
  return ot.current.useReducer(e, t, n);
};
oe.useRef = function(e) {
  return ot.current.useRef(e);
};
oe.useState = function(e) {
  return ot.current.useState(e);
};
oe.useSyncExternalStore = function(e, t, n) {
  return ot.current.useSyncExternalStore(e, t, n);
};
oe.useTransition = function() {
  return ot.current.useTransition();
};
oe.version = "18.3.1";
Zg.exports = oe;
var h = Zg.exports;
const q = /* @__PURE__ */ qg(h), hn = /* @__PURE__ */ Ij({
  __proto__: null,
  default: q
}, [h]);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Kj = h, Xj = Symbol.for("react.element"), Yj = Symbol.for("react.fragment"), qj = Object.prototype.hasOwnProperty, Qj = Kj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Zj = { key: !0, ref: !0, __self: !0, __source: !0 };
function lv(e, t, n) {
  var r, o = {}, s = null, l = null;
  n !== void 0 && (s = "" + n), t.key !== void 0 && (s = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) qj.call(t, r) && !Zj.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: Xj, type: e, key: s, ref: l, props: o, _owner: Qj.current };
}
Pa.Fragment = Yj;
Pa.jsx = lv;
Pa.jsxs = lv;
Qg.exports = Pa;
var i = Qg.exports, av = { exports: {} }, Ct = {}, cv = { exports: {} }, uv = {};
/**
 * @license React
 * scheduler.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
(function(e) {
  function t(T, A) {
    var I = T.length;
    T.push(A);
    e: for (; 0 < I; ) {
      var $ = I - 1 >>> 1, F = T[$];
      if (0 < o(F, A)) T[$] = A, T[I] = F, I = $;
      else break e;
    }
  }
  function n(T) {
    return T.length === 0 ? null : T[0];
  }
  function r(T) {
    if (T.length === 0) return null;
    var A = T[0], I = T.pop();
    if (I !== A) {
      T[0] = I;
      e: for (var $ = 0, F = T.length, V = F >>> 1; $ < V; ) {
        var W = 2 * ($ + 1) - 1, H = T[W], U = W + 1, Y = T[U];
        if (0 > o(H, I)) U < F && 0 > o(Y, H) ? (T[$] = Y, T[U] = I, $ = U) : (T[$] = H, T[W] = I, $ = W);
        else if (U < F && 0 > o(Y, I)) T[$] = Y, T[U] = I, $ = U;
        else break e;
      }
    }
    return A;
  }
  function o(T, A) {
    var I = T.sortIndex - A.sortIndex;
    return I !== 0 ? I : T.id - A.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var s = performance;
    e.unstable_now = function() {
      return s.now();
    };
  } else {
    var l = Date, a = l.now();
    e.unstable_now = function() {
      return l.now() - a;
    };
  }
  var c = [], u = [], f = 1, d = null, m = 3, p = !1, x = !1, w = !1, j = typeof setTimeout == "function" ? setTimeout : null, v = typeof clearTimeout == "function" ? clearTimeout : null, g = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function y(T) {
    for (var A = n(u); A !== null; ) {
      if (A.callback === null) r(u);
      else if (A.startTime <= T) r(u), A.sortIndex = A.expirationTime, t(c, A);
      else break;
      A = n(u);
    }
  }
  function b(T) {
    if (w = !1, y(T), !x) if (n(c) !== null) x = !0, L(C);
    else {
      var A = n(u);
      A !== null && O(b, A.startTime - T);
    }
  }
  function C(T, A) {
    x = !1, w && (w = !1, v(S), S = -1), p = !0;
    var I = m;
    try {
      for (y(A), d = n(c); d !== null && (!(d.expirationTime > A) || T && !D()); ) {
        var $ = d.callback;
        if (typeof $ == "function") {
          d.callback = null, m = d.priorityLevel;
          var F = $(d.expirationTime <= A);
          A = e.unstable_now(), typeof F == "function" ? d.callback = F : d === n(c) && r(c), y(A);
        } else r(c);
        d = n(c);
      }
      if (d !== null) var V = !0;
      else {
        var W = n(u);
        W !== null && O(b, W.startTime - A), V = !1;
      }
      return V;
    } finally {
      d = null, m = I, p = !1;
    }
  }
  var E = !1, k = null, S = -1, M = 5, N = -1;
  function D() {
    return !(e.unstable_now() - N < M);
  }
  function z() {
    if (k !== null) {
      var T = e.unstable_now();
      N = T;
      var A = !0;
      try {
        A = k(!0, T);
      } finally {
        A ? P() : (E = !1, k = null);
      }
    } else E = !1;
  }
  var P;
  if (typeof g == "function") P = function() {
    g(z);
  };
  else if (typeof MessageChannel < "u") {
    var R = new MessageChannel(), _ = R.port2;
    R.port1.onmessage = z, P = function() {
      _.postMessage(null);
    };
  } else P = function() {
    j(z, 0);
  };
  function L(T) {
    k = T, E || (E = !0, P());
  }
  function O(T, A) {
    S = j(function() {
      T(e.unstable_now());
    }, A);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(T) {
    T.callback = null;
  }, e.unstable_continueExecution = function() {
    x || p || (x = !0, L(C));
  }, e.unstable_forceFrameRate = function(T) {
    0 > T || 125 < T ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : M = 0 < T ? Math.floor(1e3 / T) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return m;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(c);
  }, e.unstable_next = function(T) {
    switch (m) {
      case 1:
      case 2:
      case 3:
        var A = 3;
        break;
      default:
        A = m;
    }
    var I = m;
    m = A;
    try {
      return T();
    } finally {
      m = I;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(T, A) {
    switch (T) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        T = 3;
    }
    var I = m;
    m = T;
    try {
      return A();
    } finally {
      m = I;
    }
  }, e.unstable_scheduleCallback = function(T, A, I) {
    var $ = e.unstable_now();
    switch (typeof I == "object" && I !== null ? (I = I.delay, I = typeof I == "number" && 0 < I ? $ + I : $) : I = $, T) {
      case 1:
        var F = -1;
        break;
      case 2:
        F = 250;
        break;
      case 5:
        F = 1073741823;
        break;
      case 4:
        F = 1e4;
        break;
      default:
        F = 5e3;
    }
    return F = I + F, T = { id: f++, callback: A, priorityLevel: T, startTime: I, expirationTime: F, sortIndex: -1 }, I > $ ? (T.sortIndex = I, t(u, T), n(c) === null && T === n(u) && (w ? (v(S), S = -1) : w = !0, O(b, I - $))) : (T.sortIndex = F, t(c, T), x || p || (x = !0, L(C))), T;
  }, e.unstable_shouldYield = D, e.unstable_wrapCallback = function(T) {
    var A = m;
    return function() {
      var I = m;
      m = A;
      try {
        return T.apply(this, arguments);
      } finally {
        m = I;
      }
    };
  };
})(uv);
cv.exports = uv;
var Jj = cv.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var e0 = h, jt = Jj;
function B(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var dv = /* @__PURE__ */ new Set(), Gi = {};
function Yr(e, t) {
  Lo(e, t), Lo(e + "Capture", t);
}
function Lo(e, t) {
  for (Gi[e] = t, e = 0; e < t.length; e++) dv.add(t[e]);
}
var En = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Iu = Object.prototype.hasOwnProperty, t0 = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, bh = {}, Ch = {};
function n0(e) {
  return Iu.call(Ch, e) ? !0 : Iu.call(bh, e) ? !1 : t0.test(e) ? Ch[e] = !0 : (bh[e] = !0, !1);
}
function r0(e, t, n, r) {
  if (n !== null && n.type === 0) return !1;
  switch (typeof t) {
    case "function":
    case "symbol":
      return !0;
    case "boolean":
      return r ? !1 : n !== null ? !n.acceptsBooleans : (e = e.toLowerCase().slice(0, 5), e !== "data-" && e !== "aria-");
    default:
      return !1;
  }
}
function o0(e, t, n, r) {
  if (t === null || typeof t > "u" || r0(e, t, n, r)) return !0;
  if (r) return !1;
  if (n !== null) switch (n.type) {
    case 3:
      return !t;
    case 4:
      return t === !1;
    case 5:
      return isNaN(t);
    case 6:
      return isNaN(t) || 1 > t;
  }
  return !1;
}
function it(e, t, n, r, o, s, l) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = o, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = s, this.removeEmptyString = l;
}
var Ke = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  Ke[e] = new it(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var t = e[0];
  Ke[t] = new it(t, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  Ke[e] = new it(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  Ke[e] = new it(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  Ke[e] = new it(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  Ke[e] = new it(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  Ke[e] = new it(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  Ke[e] = new it(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  Ke[e] = new it(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var jf = /[\-:]([a-z])/g;
function bf(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    jf,
    bf
  );
  Ke[t] = new it(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(jf, bf);
  Ke[t] = new it(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(jf, bf);
  Ke[t] = new it(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Ke[e] = new it(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Ke.xlinkHref = new it("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Ke[e] = new it(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function Cf(e, t, n, r) {
  var o = Ke.hasOwnProperty(t) ? Ke[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (o0(t, n, o, r) && (n = null), r || o === null ? n0(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Mn = e0.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, As = Symbol.for("react.element"), vo = Symbol.for("react.portal"), xo = Symbol.for("react.fragment"), kf = Symbol.for("react.strict_mode"), Tu = Symbol.for("react.profiler"), fv = Symbol.for("react.provider"), pv = Symbol.for("react.context"), Ef = Symbol.for("react.forward_ref"), Du = Symbol.for("react.suspense"), Mu = Symbol.for("react.suspense_list"), Rf = Symbol.for("react.memo"), Gn = Symbol.for("react.lazy"), hv = Symbol.for("react.offscreen"), kh = Symbol.iterator;
function ci(e) {
  return e === null || typeof e != "object" ? null : (e = kh && e[kh] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Ne = Object.assign, wc;
function Ni(e) {
  if (wc === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    wc = t && t[1] || "";
  }
  return `
` + wc + e;
}
var Sc = !1;
function jc(e, t) {
  if (!e || Sc) return "";
  Sc = !0;
  var n = Error.prepareStackTrace;
  Error.prepareStackTrace = void 0;
  try {
    if (t) if (t = function() {
      throw Error();
    }, Object.defineProperty(t.prototype, "props", { set: function() {
      throw Error();
    } }), typeof Reflect == "object" && Reflect.construct) {
      try {
        Reflect.construct(t, []);
      } catch (u) {
        var r = u;
      }
      Reflect.construct(e, [], t);
    } else {
      try {
        t.call();
      } catch (u) {
        r = u;
      }
      e.call(t.prototype);
    }
    else {
      try {
        throw Error();
      } catch (u) {
        r = u;
      }
      e();
    }
  } catch (u) {
    if (u && r && typeof u.stack == "string") {
      for (var o = u.stack.split(`
`), s = r.stack.split(`
`), l = o.length - 1, a = s.length - 1; 1 <= l && 0 <= a && o[l] !== s[a]; ) a--;
      for (; 1 <= l && 0 <= a; l--, a--) if (o[l] !== s[a]) {
        if (l !== 1 || a !== 1)
          do
            if (l--, a--, 0 > a || o[l] !== s[a]) {
              var c = `
` + o[l].replace(" at new ", " at ");
              return e.displayName && c.includes("<anonymous>") && (c = c.replace("<anonymous>", e.displayName)), c;
            }
          while (1 <= l && 0 <= a);
        break;
      }
    }
  } finally {
    Sc = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? Ni(e) : "";
}
function i0(e) {
  switch (e.tag) {
    case 5:
      return Ni(e.type);
    case 16:
      return Ni("Lazy");
    case 13:
      return Ni("Suspense");
    case 19:
      return Ni("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = jc(e.type, !1), e;
    case 11:
      return e = jc(e.type.render, !1), e;
    case 1:
      return e = jc(e.type, !0), e;
    default:
      return "";
  }
}
function Fu(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case xo:
      return "Fragment";
    case vo:
      return "Portal";
    case Tu:
      return "Profiler";
    case kf:
      return "StrictMode";
    case Du:
      return "Suspense";
    case Mu:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case pv:
      return (e.displayName || "Context") + ".Consumer";
    case fv:
      return (e._context.displayName || "Context") + ".Provider";
    case Ef:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case Rf:
      return t = e.displayName || null, t !== null ? t : Fu(e.type) || "Memo";
    case Gn:
      t = e._payload, e = e._init;
      try {
        return Fu(e(t));
      } catch {
      }
  }
  return null;
}
function s0(e) {
  var t = e.type;
  switch (e.tag) {
    case 24:
      return "Cache";
    case 9:
      return (t.displayName || "Context") + ".Consumer";
    case 10:
      return (t._context.displayName || "Context") + ".Provider";
    case 18:
      return "DehydratedFragment";
    case 11:
      return e = t.render, e = e.displayName || e.name || "", t.displayName || (e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef");
    case 7:
      return "Fragment";
    case 5:
      return t;
    case 4:
      return "Portal";
    case 3:
      return "Root";
    case 6:
      return "Text";
    case 16:
      return Fu(t);
    case 8:
      return t === kf ? "StrictMode" : "Mode";
    case 22:
      return "Offscreen";
    case 12:
      return "Profiler";
    case 21:
      return "Scope";
    case 13:
      return "Suspense";
    case 19:
      return "SuspenseList";
    case 25:
      return "TracingMarker";
    case 1:
    case 0:
    case 17:
    case 2:
    case 14:
    case 15:
      if (typeof t == "function") return t.displayName || t.name || null;
      if (typeof t == "string") return t;
  }
  return null;
}
function pr(e) {
  switch (typeof e) {
    case "boolean":
    case "number":
    case "string":
    case "undefined":
      return e;
    case "object":
      return e;
    default:
      return "";
  }
}
function mv(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function l0(e) {
  var t = mv(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
  if (!e.hasOwnProperty(t) && typeof n < "u" && typeof n.get == "function" && typeof n.set == "function") {
    var o = n.get, s = n.set;
    return Object.defineProperty(e, t, { configurable: !0, get: function() {
      return o.call(this);
    }, set: function(l) {
      r = "" + l, s.call(this, l);
    } }), Object.defineProperty(e, t, { enumerable: n.enumerable }), { getValue: function() {
      return r;
    }, setValue: function(l) {
      r = "" + l;
    }, stopTracking: function() {
      e._valueTracker = null, delete e[t];
    } };
  }
}
function Os(e) {
  e._valueTracker || (e._valueTracker = l0(e));
}
function gv(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = mv(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function Bl(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function Au(e, t) {
  var n = t.checked;
  return Ne({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
}
function Eh(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = pr(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function vv(e, t) {
  t = t.checked, t != null && Cf(e, "checked", t, !1);
}
function Ou(e, t) {
  vv(e, t);
  var n = pr(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? Lu(e, t.type, n) : t.hasOwnProperty("defaultValue") && Lu(e, t.type, pr(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function Rh(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function Lu(e, t, n) {
  (t !== "number" || Bl(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var Pi = Array.isArray;
function Po(e, t, n, r) {
  if (e = e.options, t) {
    t = {};
    for (var o = 0; o < n.length; o++) t["$" + n[o]] = !0;
    for (n = 0; n < e.length; n++) o = t.hasOwnProperty("$" + e[n].value), e[n].selected !== o && (e[n].selected = o), o && r && (e[n].defaultSelected = !0);
  } else {
    for (n = "" + pr(n), t = null, o = 0; o < e.length; o++) {
      if (e[o].value === n) {
        e[o].selected = !0, r && (e[o].defaultSelected = !0);
        return;
      }
      t !== null || e[o].disabled || (t = e[o]);
    }
    t !== null && (t.selected = !0);
  }
}
function zu(e, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(B(91));
  return Ne({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function Nh(e, t) {
  var n = t.value;
  if (n == null) {
    if (n = t.children, t = t.defaultValue, n != null) {
      if (t != null) throw Error(B(92));
      if (Pi(n)) {
        if (1 < n.length) throw Error(B(93));
        n = n[0];
      }
      t = n;
    }
    t == null && (t = ""), n = t;
  }
  e._wrapperState = { initialValue: pr(n) };
}
function xv(e, t) {
  var n = pr(t.value), r = pr(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function Ph(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function yv(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function $u(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? yv(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var Ls, wv = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, o) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(t, n, r, o);
    });
  } : e;
}(function(e, t) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
  else {
    for (Ls = Ls || document.createElement("div"), Ls.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = Ls.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; t.firstChild; ) e.appendChild(t.firstChild);
  }
});
function Ki(e, t) {
  if (t) {
    var n = e.firstChild;
    if (n && n === e.lastChild && n.nodeType === 3) {
      n.nodeValue = t;
      return;
    }
  }
  e.textContent = t;
}
var Ti = {
  animationIterationCount: !0,
  aspectRatio: !0,
  borderImageOutset: !0,
  borderImageSlice: !0,
  borderImageWidth: !0,
  boxFlex: !0,
  boxFlexGroup: !0,
  boxOrdinalGroup: !0,
  columnCount: !0,
  columns: !0,
  flex: !0,
  flexGrow: !0,
  flexPositive: !0,
  flexShrink: !0,
  flexNegative: !0,
  flexOrder: !0,
  gridArea: !0,
  gridRow: !0,
  gridRowEnd: !0,
  gridRowSpan: !0,
  gridRowStart: !0,
  gridColumn: !0,
  gridColumnEnd: !0,
  gridColumnSpan: !0,
  gridColumnStart: !0,
  fontWeight: !0,
  lineClamp: !0,
  lineHeight: !0,
  opacity: !0,
  order: !0,
  orphans: !0,
  tabSize: !0,
  widows: !0,
  zIndex: !0,
  zoom: !0,
  fillOpacity: !0,
  floodOpacity: !0,
  stopOpacity: !0,
  strokeDasharray: !0,
  strokeDashoffset: !0,
  strokeMiterlimit: !0,
  strokeOpacity: !0,
  strokeWidth: !0
}, a0 = ["Webkit", "ms", "Moz", "O"];
Object.keys(Ti).forEach(function(e) {
  a0.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), Ti[t] = Ti[e];
  });
});
function Sv(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Ti.hasOwnProperty(e) && Ti[e] ? ("" + t).trim() : t + "px";
}
function jv(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = Sv(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var c0 = Ne({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function Vu(e, t) {
  if (t) {
    if (c0[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(B(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(B(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(B(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(B(62));
  }
}
function Bu(e, t) {
  if (e.indexOf("-") === -1) return typeof t.is == "string";
  switch (e) {
    case "annotation-xml":
    case "color-profile":
    case "font-face":
    case "font-face-src":
    case "font-face-uri":
    case "font-face-format":
    case "font-face-name":
    case "missing-glyph":
      return !1;
    default:
      return !0;
  }
}
var Hu = null;
function Nf(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Uu = null, _o = null, Io = null;
function _h(e) {
  if (e = js(e)) {
    if (typeof Uu != "function") throw Error(B(280));
    var t = e.stateNode;
    t && (t = Ma(t), Uu(e.stateNode, e.type, t));
  }
}
function bv(e) {
  _o ? Io ? Io.push(e) : Io = [e] : _o = e;
}
function Cv() {
  if (_o) {
    var e = _o, t = Io;
    if (Io = _o = null, _h(e), t) for (e = 0; e < t.length; e++) _h(t[e]);
  }
}
function kv(e, t) {
  return e(t);
}
function Ev() {
}
var bc = !1;
function Rv(e, t, n) {
  if (bc) return e(t, n);
  bc = !0;
  try {
    return kv(e, t, n);
  } finally {
    bc = !1, (_o !== null || Io !== null) && (Ev(), Cv());
  }
}
function Xi(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Ma(n);
  if (r === null) return null;
  n = r[t];
  e: switch (t) {
    case "onClick":
    case "onClickCapture":
    case "onDoubleClick":
    case "onDoubleClickCapture":
    case "onMouseDown":
    case "onMouseDownCapture":
    case "onMouseMove":
    case "onMouseMoveCapture":
    case "onMouseUp":
    case "onMouseUpCapture":
    case "onMouseEnter":
      (r = !r.disabled) || (e = e.type, r = !(e === "button" || e === "input" || e === "select" || e === "textarea")), e = !r;
      break e;
    default:
      e = !1;
  }
  if (e) return null;
  if (n && typeof n != "function") throw Error(B(231, t, typeof n));
  return n;
}
var Wu = !1;
if (En) try {
  var ui = {};
  Object.defineProperty(ui, "passive", { get: function() {
    Wu = !0;
  } }), window.addEventListener("test", ui, ui), window.removeEventListener("test", ui, ui);
} catch {
  Wu = !1;
}
function u0(e, t, n, r, o, s, l, a, c) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, u);
  } catch (f) {
    this.onError(f);
  }
}
var Di = !1, Hl = null, Ul = !1, Gu = null, d0 = { onError: function(e) {
  Di = !0, Hl = e;
} };
function f0(e, t, n, r, o, s, l, a, c) {
  Di = !1, Hl = null, u0.apply(d0, arguments);
}
function p0(e, t, n, r, o, s, l, a, c) {
  if (f0.apply(this, arguments), Di) {
    if (Di) {
      var u = Hl;
      Di = !1, Hl = null;
    } else throw Error(B(198));
    Ul || (Ul = !0, Gu = u);
  }
}
function qr(e) {
  var t = e, n = e;
  if (e.alternate) for (; t.return; ) t = t.return;
  else {
    e = t;
    do
      t = e, t.flags & 4098 && (n = t.return), e = t.return;
    while (e);
  }
  return t.tag === 3 ? n : null;
}
function Nv(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function Ih(e) {
  if (qr(e) !== e) throw Error(B(188));
}
function h0(e) {
  var t = e.alternate;
  if (!t) {
    if (t = qr(e), t === null) throw Error(B(188));
    return t !== e ? null : e;
  }
  for (var n = e, r = t; ; ) {
    var o = n.return;
    if (o === null) break;
    var s = o.alternate;
    if (s === null) {
      if (r = o.return, r !== null) {
        n = r;
        continue;
      }
      break;
    }
    if (o.child === s.child) {
      for (s = o.child; s; ) {
        if (s === n) return Ih(o), e;
        if (s === r) return Ih(o), t;
        s = s.sibling;
      }
      throw Error(B(188));
    }
    if (n.return !== r.return) n = o, r = s;
    else {
      for (var l = !1, a = o.child; a; ) {
        if (a === n) {
          l = !0, n = o, r = s;
          break;
        }
        if (a === r) {
          l = !0, r = o, n = s;
          break;
        }
        a = a.sibling;
      }
      if (!l) {
        for (a = s.child; a; ) {
          if (a === n) {
            l = !0, n = s, r = o;
            break;
          }
          if (a === r) {
            l = !0, r = s, n = o;
            break;
          }
          a = a.sibling;
        }
        if (!l) throw Error(B(189));
      }
    }
    if (n.alternate !== r) throw Error(B(190));
  }
  if (n.tag !== 3) throw Error(B(188));
  return n.stateNode.current === n ? e : t;
}
function Pv(e) {
  return e = h0(e), e !== null ? _v(e) : null;
}
function _v(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = _v(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Iv = jt.unstable_scheduleCallback, Th = jt.unstable_cancelCallback, m0 = jt.unstable_shouldYield, g0 = jt.unstable_requestPaint, Ie = jt.unstable_now, v0 = jt.unstable_getCurrentPriorityLevel, Pf = jt.unstable_ImmediatePriority, Tv = jt.unstable_UserBlockingPriority, Wl = jt.unstable_NormalPriority, x0 = jt.unstable_LowPriority, Dv = jt.unstable_IdlePriority, _a = null, un = null;
function y0(e) {
  if (un && typeof un.onCommitFiberRoot == "function") try {
    un.onCommitFiberRoot(_a, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var Xt = Math.clz32 ? Math.clz32 : j0, w0 = Math.log, S0 = Math.LN2;
function j0(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (w0(e) / S0 | 0) | 0;
}
var zs = 64, $s = 4194304;
function _i(e) {
  switch (e & -e) {
    case 1:
      return 1;
    case 2:
      return 2;
    case 4:
      return 4;
    case 8:
      return 8;
    case 16:
      return 16;
    case 32:
      return 32;
    case 64:
    case 128:
    case 256:
    case 512:
    case 1024:
    case 2048:
    case 4096:
    case 8192:
    case 16384:
    case 32768:
    case 65536:
    case 131072:
    case 262144:
    case 524288:
    case 1048576:
    case 2097152:
      return e & 4194240;
    case 4194304:
    case 8388608:
    case 16777216:
    case 33554432:
    case 67108864:
      return e & 130023424;
    case 134217728:
      return 134217728;
    case 268435456:
      return 268435456;
    case 536870912:
      return 536870912;
    case 1073741824:
      return 1073741824;
    default:
      return e;
  }
}
function Gl(e, t) {
  var n = e.pendingLanes;
  if (n === 0) return 0;
  var r = 0, o = e.suspendedLanes, s = e.pingedLanes, l = n & 268435455;
  if (l !== 0) {
    var a = l & ~o;
    a !== 0 ? r = _i(a) : (s &= l, s !== 0 && (r = _i(s)));
  } else l = n & ~o, l !== 0 ? r = _i(l) : s !== 0 && (r = _i(s));
  if (r === 0) return 0;
  if (t !== 0 && t !== r && !(t & o) && (o = r & -r, s = t & -t, o >= s || o === 16 && (s & 4194240) !== 0)) return t;
  if (r & 4 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - Xt(t), o = 1 << n, r |= e[n], t &= ~o;
  return r;
}
function b0(e, t) {
  switch (e) {
    case 1:
    case 2:
    case 4:
      return t + 250;
    case 8:
    case 16:
    case 32:
    case 64:
    case 128:
    case 256:
    case 512:
    case 1024:
    case 2048:
    case 4096:
    case 8192:
    case 16384:
    case 32768:
    case 65536:
    case 131072:
    case 262144:
    case 524288:
    case 1048576:
    case 2097152:
      return t + 5e3;
    case 4194304:
    case 8388608:
    case 16777216:
    case 33554432:
    case 67108864:
      return -1;
    case 134217728:
    case 268435456:
    case 536870912:
    case 1073741824:
      return -1;
    default:
      return -1;
  }
}
function C0(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, s = e.pendingLanes; 0 < s; ) {
    var l = 31 - Xt(s), a = 1 << l, c = o[l];
    c === -1 ? (!(a & n) || a & r) && (o[l] = b0(a, t)) : c <= t && (e.expiredLanes |= a), s &= ~a;
  }
}
function Ku(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Mv() {
  var e = zs;
  return zs <<= 1, !(zs & 4194240) && (zs = 64), e;
}
function Cc(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function ws(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - Xt(t), e[t] = n;
}
function k0(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - Xt(n), s = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~s;
  }
}
function _f(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - Xt(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var fe = 0;
function Fv(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Av, If, Ov, Lv, zv, Xu = !1, Vs = [], nr = null, rr = null, or = null, Yi = /* @__PURE__ */ new Map(), qi = /* @__PURE__ */ new Map(), qn = [], E0 = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function Dh(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      nr = null;
      break;
    case "dragenter":
    case "dragleave":
      rr = null;
      break;
    case "mouseover":
    case "mouseout":
      or = null;
      break;
    case "pointerover":
    case "pointerout":
      Yi.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      qi.delete(t.pointerId);
  }
}
function di(e, t, n, r, o, s) {
  return e === null || e.nativeEvent !== s ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: s, targetContainers: [o] }, t !== null && (t = js(t), t !== null && If(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function R0(e, t, n, r, o) {
  switch (t) {
    case "focusin":
      return nr = di(nr, e, t, n, r, o), !0;
    case "dragenter":
      return rr = di(rr, e, t, n, r, o), !0;
    case "mouseover":
      return or = di(or, e, t, n, r, o), !0;
    case "pointerover":
      var s = o.pointerId;
      return Yi.set(s, di(Yi.get(s) || null, e, t, n, r, o)), !0;
    case "gotpointercapture":
      return s = o.pointerId, qi.set(s, di(qi.get(s) || null, e, t, n, r, o)), !0;
  }
  return !1;
}
function $v(e) {
  var t = Tr(e.target);
  if (t !== null) {
    var n = qr(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = Nv(n), t !== null) {
          e.blockedOn = t, zv(e.priority, function() {
            Ov(n);
          });
          return;
        }
      } else if (t === 3 && n.stateNode.current.memoizedState.isDehydrated) {
        e.blockedOn = n.tag === 3 ? n.stateNode.containerInfo : null;
        return;
      }
    }
  }
  e.blockedOn = null;
}
function xl(e) {
  if (e.blockedOn !== null) return !1;
  for (var t = e.targetContainers; 0 < t.length; ) {
    var n = Yu(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      Hu = r, n.target.dispatchEvent(r), Hu = null;
    } else return t = js(n), t !== null && If(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function Mh(e, t, n) {
  xl(e) && n.delete(t);
}
function N0() {
  Xu = !1, nr !== null && xl(nr) && (nr = null), rr !== null && xl(rr) && (rr = null), or !== null && xl(or) && (or = null), Yi.forEach(Mh), qi.forEach(Mh);
}
function fi(e, t) {
  e.blockedOn === t && (e.blockedOn = null, Xu || (Xu = !0, jt.unstable_scheduleCallback(jt.unstable_NormalPriority, N0)));
}
function Qi(e) {
  function t(o) {
    return fi(o, e);
  }
  if (0 < Vs.length) {
    fi(Vs[0], e);
    for (var n = 1; n < Vs.length; n++) {
      var r = Vs[n];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (nr !== null && fi(nr, e), rr !== null && fi(rr, e), or !== null && fi(or, e), Yi.forEach(t), qi.forEach(t), n = 0; n < qn.length; n++) r = qn[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < qn.length && (n = qn[0], n.blockedOn === null); ) $v(n), n.blockedOn === null && qn.shift();
}
var To = Mn.ReactCurrentBatchConfig, Kl = !0;
function P0(e, t, n, r) {
  var o = fe, s = To.transition;
  To.transition = null;
  try {
    fe = 1, Tf(e, t, n, r);
  } finally {
    fe = o, To.transition = s;
  }
}
function _0(e, t, n, r) {
  var o = fe, s = To.transition;
  To.transition = null;
  try {
    fe = 4, Tf(e, t, n, r);
  } finally {
    fe = o, To.transition = s;
  }
}
function Tf(e, t, n, r) {
  if (Kl) {
    var o = Yu(e, t, n, r);
    if (o === null) Mc(e, t, r, Xl, n), Dh(e, r);
    else if (R0(o, e, t, n, r)) r.stopPropagation();
    else if (Dh(e, r), t & 4 && -1 < E0.indexOf(e)) {
      for (; o !== null; ) {
        var s = js(o);
        if (s !== null && Av(s), s = Yu(e, t, n, r), s === null && Mc(e, t, r, Xl, n), s === o) break;
        o = s;
      }
      o !== null && r.stopPropagation();
    } else Mc(e, t, r, null, n);
  }
}
var Xl = null;
function Yu(e, t, n, r) {
  if (Xl = null, e = Nf(r), e = Tr(e), e !== null) if (t = qr(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = Nv(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Xl = e, null;
}
function Vv(e) {
  switch (e) {
    case "cancel":
    case "click":
    case "close":
    case "contextmenu":
    case "copy":
    case "cut":
    case "auxclick":
    case "dblclick":
    case "dragend":
    case "dragstart":
    case "drop":
    case "focusin":
    case "focusout":
    case "input":
    case "invalid":
    case "keydown":
    case "keypress":
    case "keyup":
    case "mousedown":
    case "mouseup":
    case "paste":
    case "pause":
    case "play":
    case "pointercancel":
    case "pointerdown":
    case "pointerup":
    case "ratechange":
    case "reset":
    case "resize":
    case "seeked":
    case "submit":
    case "touchcancel":
    case "touchend":
    case "touchstart":
    case "volumechange":
    case "change":
    case "selectionchange":
    case "textInput":
    case "compositionstart":
    case "compositionend":
    case "compositionupdate":
    case "beforeblur":
    case "afterblur":
    case "beforeinput":
    case "blur":
    case "fullscreenchange":
    case "focus":
    case "hashchange":
    case "popstate":
    case "select":
    case "selectstart":
      return 1;
    case "drag":
    case "dragenter":
    case "dragexit":
    case "dragleave":
    case "dragover":
    case "mousemove":
    case "mouseout":
    case "mouseover":
    case "pointermove":
    case "pointerout":
    case "pointerover":
    case "scroll":
    case "toggle":
    case "touchmove":
    case "wheel":
    case "mouseenter":
    case "mouseleave":
    case "pointerenter":
    case "pointerleave":
      return 4;
    case "message":
      switch (v0()) {
        case Pf:
          return 1;
        case Tv:
          return 4;
        case Wl:
        case x0:
          return 16;
        case Dv:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var Jn = null, Df = null, yl = null;
function Bv() {
  if (yl) return yl;
  var e, t = Df, n = t.length, r, o = "value" in Jn ? Jn.value : Jn.textContent, s = o.length;
  for (e = 0; e < n && t[e] === o[e]; e++) ;
  var l = n - e;
  for (r = 1; r <= l && t[n - r] === o[s - r]; r++) ;
  return yl = o.slice(e, 1 < r ? 1 - r : void 0);
}
function wl(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function Bs() {
  return !0;
}
function Fh() {
  return !1;
}
function kt(e) {
  function t(n, r, o, s, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = s, this.target = l, this.currentTarget = null;
    for (var a in e) e.hasOwnProperty(a) && (n = e[a], this[a] = n ? n(s) : s[a]);
    return this.isDefaultPrevented = (s.defaultPrevented != null ? s.defaultPrevented : s.returnValue === !1) ? Bs : Fh, this.isPropagationStopped = Fh, this;
  }
  return Ne(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = Bs);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = Bs);
  }, persist: function() {
  }, isPersistent: Bs }), t;
}
var Qo = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, Mf = kt(Qo), Ss = Ne({}, Qo, { view: 0, detail: 0 }), I0 = kt(Ss), kc, Ec, pi, Ia = Ne({}, Ss, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: Ff, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== pi && (pi && e.type === "mousemove" ? (kc = e.screenX - pi.screenX, Ec = e.screenY - pi.screenY) : Ec = kc = 0, pi = e), kc);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : Ec;
} }), Ah = kt(Ia), T0 = Ne({}, Ia, { dataTransfer: 0 }), D0 = kt(T0), M0 = Ne({}, Ss, { relatedTarget: 0 }), Rc = kt(M0), F0 = Ne({}, Qo, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), A0 = kt(F0), O0 = Ne({}, Qo, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), L0 = kt(O0), z0 = Ne({}, Qo, { data: 0 }), Oh = kt(z0), $0 = {
  Esc: "Escape",
  Spacebar: " ",
  Left: "ArrowLeft",
  Up: "ArrowUp",
  Right: "ArrowRight",
  Down: "ArrowDown",
  Del: "Delete",
  Win: "OS",
  Menu: "ContextMenu",
  Apps: "ContextMenu",
  Scroll: "ScrollLock",
  MozPrintableKey: "Unidentified"
}, V0 = {
  8: "Backspace",
  9: "Tab",
  12: "Clear",
  13: "Enter",
  16: "Shift",
  17: "Control",
  18: "Alt",
  19: "Pause",
  20: "CapsLock",
  27: "Escape",
  32: " ",
  33: "PageUp",
  34: "PageDown",
  35: "End",
  36: "Home",
  37: "ArrowLeft",
  38: "ArrowUp",
  39: "ArrowRight",
  40: "ArrowDown",
  45: "Insert",
  46: "Delete",
  112: "F1",
  113: "F2",
  114: "F3",
  115: "F4",
  116: "F5",
  117: "F6",
  118: "F7",
  119: "F8",
  120: "F9",
  121: "F10",
  122: "F11",
  123: "F12",
  144: "NumLock",
  145: "ScrollLock",
  224: "Meta"
}, B0 = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function H0(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = B0[e]) ? !!t[e] : !1;
}
function Ff() {
  return H0;
}
var U0 = Ne({}, Ss, { key: function(e) {
  if (e.key) {
    var t = $0[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = wl(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? V0[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: Ff, charCode: function(e) {
  return e.type === "keypress" ? wl(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? wl(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), W0 = kt(U0), G0 = Ne({}, Ia, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Lh = kt(G0), K0 = Ne({}, Ss, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: Ff }), X0 = kt(K0), Y0 = Ne({}, Qo, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), q0 = kt(Y0), Q0 = Ne({}, Ia, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), Z0 = kt(Q0), J0 = [9, 13, 27, 32], Af = En && "CompositionEvent" in window, Mi = null;
En && "documentMode" in document && (Mi = document.documentMode);
var eb = En && "TextEvent" in window && !Mi, Hv = En && (!Af || Mi && 8 < Mi && 11 >= Mi), zh = " ", $h = !1;
function Uv(e, t) {
  switch (e) {
    case "keyup":
      return J0.indexOf(t.keyCode) !== -1;
    case "keydown":
      return t.keyCode !== 229;
    case "keypress":
    case "mousedown":
    case "focusout":
      return !0;
    default:
      return !1;
  }
}
function Wv(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var yo = !1;
function tb(e, t) {
  switch (e) {
    case "compositionend":
      return Wv(t);
    case "keypress":
      return t.which !== 32 ? null : ($h = !0, zh);
    case "textInput":
      return e = t.data, e === zh && $h ? null : e;
    default:
      return null;
  }
}
function nb(e, t) {
  if (yo) return e === "compositionend" || !Af && Uv(e, t) ? (e = Bv(), yl = Df = Jn = null, yo = !1, e) : null;
  switch (e) {
    case "paste":
      return null;
    case "keypress":
      if (!(t.ctrlKey || t.altKey || t.metaKey) || t.ctrlKey && t.altKey) {
        if (t.char && 1 < t.char.length) return t.char;
        if (t.which) return String.fromCharCode(t.which);
      }
      return null;
    case "compositionend":
      return Hv && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var rb = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Vh(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!rb[e.type] : t === "textarea";
}
function Gv(e, t, n, r) {
  bv(r), t = Yl(t, "onChange"), 0 < t.length && (n = new Mf("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var Fi = null, Zi = null;
function ob(e) {
  rx(e, 0);
}
function Ta(e) {
  var t = jo(e);
  if (gv(t)) return e;
}
function ib(e, t) {
  if (e === "change") return t;
}
var Kv = !1;
if (En) {
  var Nc;
  if (En) {
    var Pc = "oninput" in document;
    if (!Pc) {
      var Bh = document.createElement("div");
      Bh.setAttribute("oninput", "return;"), Pc = typeof Bh.oninput == "function";
    }
    Nc = Pc;
  } else Nc = !1;
  Kv = Nc && (!document.documentMode || 9 < document.documentMode);
}
function Hh() {
  Fi && (Fi.detachEvent("onpropertychange", Xv), Zi = Fi = null);
}
function Xv(e) {
  if (e.propertyName === "value" && Ta(Zi)) {
    var t = [];
    Gv(t, Zi, e, Nf(e)), Rv(ob, t);
  }
}
function sb(e, t, n) {
  e === "focusin" ? (Hh(), Fi = t, Zi = n, Fi.attachEvent("onpropertychange", Xv)) : e === "focusout" && Hh();
}
function lb(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ta(Zi);
}
function ab(e, t) {
  if (e === "click") return Ta(t);
}
function cb(e, t) {
  if (e === "input" || e === "change") return Ta(t);
}
function ub(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var Qt = typeof Object.is == "function" ? Object.is : ub;
function Ji(e, t) {
  if (Qt(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var o = n[r];
    if (!Iu.call(t, o) || !Qt(e[o], t[o])) return !1;
  }
  return !0;
}
function Uh(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Wh(e, t) {
  var n = Uh(e);
  e = 0;
  for (var r; n; ) {
    if (n.nodeType === 3) {
      if (r = e + n.textContent.length, e <= t && r >= t) return { node: n, offset: t - e };
      e = r;
    }
    e: {
      for (; n; ) {
        if (n.nextSibling) {
          n = n.nextSibling;
          break e;
        }
        n = n.parentNode;
      }
      n = void 0;
    }
    n = Uh(n);
  }
}
function Yv(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Yv(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function qv() {
  for (var e = window, t = Bl(); t instanceof e.HTMLIFrameElement; ) {
    try {
      var n = typeof t.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) e = t.contentWindow;
    else break;
    t = Bl(e.document);
  }
  return t;
}
function Of(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function db(e) {
  var t = qv(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Yv(n.ownerDocument.documentElement, n)) {
    if (r !== null && Of(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var o = n.textContent.length, s = Math.min(r.start, o);
        r = r.end === void 0 ? s : Math.min(r.end, o), !e.extend && s > r && (o = r, r = s, s = o), o = Wh(n, s);
        var l = Wh(
          n,
          r
        );
        o && l && (e.rangeCount !== 1 || e.anchorNode !== o.node || e.anchorOffset !== o.offset || e.focusNode !== l.node || e.focusOffset !== l.offset) && (t = t.createRange(), t.setStart(o.node, o.offset), e.removeAllRanges(), s > r ? (e.addRange(t), e.extend(l.node, l.offset)) : (t.setEnd(l.node, l.offset), e.addRange(t)));
      }
    }
    for (t = [], e = n; e = e.parentNode; ) e.nodeType === 1 && t.push({ element: e, left: e.scrollLeft, top: e.scrollTop });
    for (typeof n.focus == "function" && n.focus(), n = 0; n < t.length; n++) e = t[n], e.element.scrollLeft = e.left, e.element.scrollTop = e.top;
  }
}
var fb = En && "documentMode" in document && 11 >= document.documentMode, wo = null, qu = null, Ai = null, Qu = !1;
function Gh(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  Qu || wo == null || wo !== Bl(r) || (r = wo, "selectionStart" in r && Of(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Ai && Ji(Ai, r) || (Ai = r, r = Yl(qu, "onSelect"), 0 < r.length && (t = new Mf("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = wo)));
}
function Hs(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var So = { animationend: Hs("Animation", "AnimationEnd"), animationiteration: Hs("Animation", "AnimationIteration"), animationstart: Hs("Animation", "AnimationStart"), transitionend: Hs("Transition", "TransitionEnd") }, _c = {}, Qv = {};
En && (Qv = document.createElement("div").style, "AnimationEvent" in window || (delete So.animationend.animation, delete So.animationiteration.animation, delete So.animationstart.animation), "TransitionEvent" in window || delete So.transitionend.transition);
function Da(e) {
  if (_c[e]) return _c[e];
  if (!So[e]) return e;
  var t = So[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Qv) return _c[e] = t[n];
  return e;
}
var Zv = Da("animationend"), Jv = Da("animationiteration"), ex = Da("animationstart"), tx = Da("transitionend"), nx = /* @__PURE__ */ new Map(), Kh = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function yr(e, t) {
  nx.set(e, t), Yr(t, [e]);
}
for (var Ic = 0; Ic < Kh.length; Ic++) {
  var Tc = Kh[Ic], pb = Tc.toLowerCase(), hb = Tc[0].toUpperCase() + Tc.slice(1);
  yr(pb, "on" + hb);
}
yr(Zv, "onAnimationEnd");
yr(Jv, "onAnimationIteration");
yr(ex, "onAnimationStart");
yr("dblclick", "onDoubleClick");
yr("focusin", "onFocus");
yr("focusout", "onBlur");
yr(tx, "onTransitionEnd");
Lo("onMouseEnter", ["mouseout", "mouseover"]);
Lo("onMouseLeave", ["mouseout", "mouseover"]);
Lo("onPointerEnter", ["pointerout", "pointerover"]);
Lo("onPointerLeave", ["pointerout", "pointerover"]);
Yr("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
Yr("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
Yr("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
Yr("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
Yr("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
Yr("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var Ii = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), mb = new Set("cancel close invalid load scroll toggle".split(" ").concat(Ii));
function Xh(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, p0(r, t, void 0, e), e.currentTarget = null;
}
function rx(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var s = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var a = r[l], c = a.instance, u = a.currentTarget;
        if (a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Xh(o, a, u), s = c;
      }
      else for (l = 0; l < r.length; l++) {
        if (a = r[l], c = a.instance, u = a.currentTarget, a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Xh(o, a, u), s = c;
      }
    }
  }
  if (Ul) throw e = Gu, Ul = !1, Gu = null, e;
}
function Se(e, t) {
  var n = t[nd];
  n === void 0 && (n = t[nd] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (ox(t, e, 2, !1), n.add(r));
}
function Dc(e, t, n) {
  var r = 0;
  t && (r |= 4), ox(n, e, r, t);
}
var Us = "_reactListening" + Math.random().toString(36).slice(2);
function es(e) {
  if (!e[Us]) {
    e[Us] = !0, dv.forEach(function(n) {
      n !== "selectionchange" && (mb.has(n) || Dc(n, !1, e), Dc(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[Us] || (t[Us] = !0, Dc("selectionchange", !1, t));
  }
}
function ox(e, t, n, r) {
  switch (Vv(t)) {
    case 1:
      var o = P0;
      break;
    case 4:
      o = _0;
      break;
    default:
      o = Tf;
  }
  n = o.bind(null, t, n, e), o = void 0, !Wu || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
}
function Mc(e, t, n, r, o) {
  var s = r;
  if (!(t & 1) && !(t & 2) && r !== null) e: for (; ; ) {
    if (r === null) return;
    var l = r.tag;
    if (l === 3 || l === 4) {
      var a = r.stateNode.containerInfo;
      if (a === o || a.nodeType === 8 && a.parentNode === o) break;
      if (l === 4) for (l = r.return; l !== null; ) {
        var c = l.tag;
        if ((c === 3 || c === 4) && (c = l.stateNode.containerInfo, c === o || c.nodeType === 8 && c.parentNode === o)) return;
        l = l.return;
      }
      for (; a !== null; ) {
        if (l = Tr(a), l === null) return;
        if (c = l.tag, c === 5 || c === 6) {
          r = s = l;
          continue e;
        }
        a = a.parentNode;
      }
    }
    r = r.return;
  }
  Rv(function() {
    var u = s, f = Nf(n), d = [];
    e: {
      var m = nx.get(e);
      if (m !== void 0) {
        var p = Mf, x = e;
        switch (e) {
          case "keypress":
            if (wl(n) === 0) break e;
          case "keydown":
          case "keyup":
            p = W0;
            break;
          case "focusin":
            x = "focus", p = Rc;
            break;
          case "focusout":
            x = "blur", p = Rc;
            break;
          case "beforeblur":
          case "afterblur":
            p = Rc;
            break;
          case "click":
            if (n.button === 2) break e;
          case "auxclick":
          case "dblclick":
          case "mousedown":
          case "mousemove":
          case "mouseup":
          case "mouseout":
          case "mouseover":
          case "contextmenu":
            p = Ah;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            p = D0;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            p = X0;
            break;
          case Zv:
          case Jv:
          case ex:
            p = A0;
            break;
          case tx:
            p = q0;
            break;
          case "scroll":
            p = I0;
            break;
          case "wheel":
            p = Z0;
            break;
          case "copy":
          case "cut":
          case "paste":
            p = L0;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            p = Lh;
        }
        var w = (t & 4) !== 0, j = !w && e === "scroll", v = w ? m !== null ? m + "Capture" : null : m;
        w = [];
        for (var g = u, y; g !== null; ) {
          y = g;
          var b = y.stateNode;
          if (y.tag === 5 && b !== null && (y = b, v !== null && (b = Xi(g, v), b != null && w.push(ts(g, b, y)))), j) break;
          g = g.return;
        }
        0 < w.length && (m = new p(m, x, null, n, f), d.push({ event: m, listeners: w }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (m = e === "mouseover" || e === "pointerover", p = e === "mouseout" || e === "pointerout", m && n !== Hu && (x = n.relatedTarget || n.fromElement) && (Tr(x) || x[Rn])) break e;
        if ((p || m) && (m = f.window === f ? f : (m = f.ownerDocument) ? m.defaultView || m.parentWindow : window, p ? (x = n.relatedTarget || n.toElement, p = u, x = x ? Tr(x) : null, x !== null && (j = qr(x), x !== j || x.tag !== 5 && x.tag !== 6) && (x = null)) : (p = null, x = u), p !== x)) {
          if (w = Ah, b = "onMouseLeave", v = "onMouseEnter", g = "mouse", (e === "pointerout" || e === "pointerover") && (w = Lh, b = "onPointerLeave", v = "onPointerEnter", g = "pointer"), j = p == null ? m : jo(p), y = x == null ? m : jo(x), m = new w(b, g + "leave", p, n, f), m.target = j, m.relatedTarget = y, b = null, Tr(f) === u && (w = new w(v, g + "enter", x, n, f), w.target = y, w.relatedTarget = j, b = w), j = b, p && x) t: {
            for (w = p, v = x, g = 0, y = w; y; y = so(y)) g++;
            for (y = 0, b = v; b; b = so(b)) y++;
            for (; 0 < g - y; ) w = so(w), g--;
            for (; 0 < y - g; ) v = so(v), y--;
            for (; g--; ) {
              if (w === v || v !== null && w === v.alternate) break t;
              w = so(w), v = so(v);
            }
            w = null;
          }
          else w = null;
          p !== null && Yh(d, m, p, w, !1), x !== null && j !== null && Yh(d, j, x, w, !0);
        }
      }
      e: {
        if (m = u ? jo(u) : window, p = m.nodeName && m.nodeName.toLowerCase(), p === "select" || p === "input" && m.type === "file") var C = ib;
        else if (Vh(m)) if (Kv) C = cb;
        else {
          C = lb;
          var E = sb;
        }
        else (p = m.nodeName) && p.toLowerCase() === "input" && (m.type === "checkbox" || m.type === "radio") && (C = ab);
        if (C && (C = C(e, u))) {
          Gv(d, C, n, f);
          break e;
        }
        E && E(e, m, u), e === "focusout" && (E = m._wrapperState) && E.controlled && m.type === "number" && Lu(m, "number", m.value);
      }
      switch (E = u ? jo(u) : window, e) {
        case "focusin":
          (Vh(E) || E.contentEditable === "true") && (wo = E, qu = u, Ai = null);
          break;
        case "focusout":
          Ai = qu = wo = null;
          break;
        case "mousedown":
          Qu = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Qu = !1, Gh(d, n, f);
          break;
        case "selectionchange":
          if (fb) break;
        case "keydown":
        case "keyup":
          Gh(d, n, f);
      }
      var k;
      if (Af) e: {
        switch (e) {
          case "compositionstart":
            var S = "onCompositionStart";
            break e;
          case "compositionend":
            S = "onCompositionEnd";
            break e;
          case "compositionupdate":
            S = "onCompositionUpdate";
            break e;
        }
        S = void 0;
      }
      else yo ? Uv(e, n) && (S = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (S = "onCompositionStart");
      S && (Hv && n.locale !== "ko" && (yo || S !== "onCompositionStart" ? S === "onCompositionEnd" && yo && (k = Bv()) : (Jn = f, Df = "value" in Jn ? Jn.value : Jn.textContent, yo = !0)), E = Yl(u, S), 0 < E.length && (S = new Oh(S, e, null, n, f), d.push({ event: S, listeners: E }), k ? S.data = k : (k = Wv(n), k !== null && (S.data = k)))), (k = eb ? tb(e, n) : nb(e, n)) && (u = Yl(u, "onBeforeInput"), 0 < u.length && (f = new Oh("onBeforeInput", "beforeinput", null, n, f), d.push({ event: f, listeners: u }), f.data = k));
    }
    rx(d, t);
  });
}
function ts(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function Yl(e, t) {
  for (var n = t + "Capture", r = []; e !== null; ) {
    var o = e, s = o.stateNode;
    o.tag === 5 && s !== null && (o = s, s = Xi(e, n), s != null && r.unshift(ts(e, s, o)), s = Xi(e, t), s != null && r.push(ts(e, s, o))), e = e.return;
  }
  return r;
}
function so(e) {
  if (e === null) return null;
  do
    e = e.return;
  while (e && e.tag !== 5);
  return e || null;
}
function Yh(e, t, n, r, o) {
  for (var s = t._reactName, l = []; n !== null && n !== r; ) {
    var a = n, c = a.alternate, u = a.stateNode;
    if (c !== null && c === r) break;
    a.tag === 5 && u !== null && (a = u, o ? (c = Xi(n, s), c != null && l.unshift(ts(n, c, a))) : o || (c = Xi(n, s), c != null && l.push(ts(n, c, a)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var gb = /\r\n?/g, vb = /\u0000|\uFFFD/g;
function qh(e) {
  return (typeof e == "string" ? e : "" + e).replace(gb, `
`).replace(vb, "");
}
function Ws(e, t, n) {
  if (t = qh(t), qh(e) !== t && n) throw Error(B(425));
}
function ql() {
}
var Zu = null, Ju = null;
function ed(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var td = typeof setTimeout == "function" ? setTimeout : void 0, xb = typeof clearTimeout == "function" ? clearTimeout : void 0, Qh = typeof Promise == "function" ? Promise : void 0, yb = typeof queueMicrotask == "function" ? queueMicrotask : typeof Qh < "u" ? function(e) {
  return Qh.resolve(null).then(e).catch(wb);
} : td;
function wb(e) {
  setTimeout(function() {
    throw e;
  });
}
function Fc(e, t) {
  var n = t, r = 0;
  do {
    var o = n.nextSibling;
    if (e.removeChild(n), o && o.nodeType === 8) if (n = o.data, n === "/$") {
      if (r === 0) {
        e.removeChild(o), Qi(t);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = o;
  } while (n);
  Qi(t);
}
function ir(e) {
  for (; e != null; e = e.nextSibling) {
    var t = e.nodeType;
    if (t === 1 || t === 3) break;
    if (t === 8) {
      if (t = e.data, t === "$" || t === "$!" || t === "$?") break;
      if (t === "/$") return null;
    }
  }
  return e;
}
function Zh(e) {
  e = e.previousSibling;
  for (var t = 0; e; ) {
    if (e.nodeType === 8) {
      var n = e.data;
      if (n === "$" || n === "$!" || n === "$?") {
        if (t === 0) return e;
        t--;
      } else n === "/$" && t++;
    }
    e = e.previousSibling;
  }
  return null;
}
var Zo = Math.random().toString(36).slice(2), ln = "__reactFiber$" + Zo, ns = "__reactProps$" + Zo, Rn = "__reactContainer$" + Zo, nd = "__reactEvents$" + Zo, Sb = "__reactListeners$" + Zo, jb = "__reactHandles$" + Zo;
function Tr(e) {
  var t = e[ln];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[Rn] || n[ln]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = Zh(e); e !== null; ) {
        if (n = e[ln]) return n;
        e = Zh(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function js(e) {
  return e = e[ln] || e[Rn], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function jo(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(B(33));
}
function Ma(e) {
  return e[ns] || null;
}
var rd = [], bo = -1;
function wr(e) {
  return { current: e };
}
function je(e) {
  0 > bo || (e.current = rd[bo], rd[bo] = null, bo--);
}
function ye(e, t) {
  bo++, rd[bo] = e.current, e.current = t;
}
var hr = {}, et = wr(hr), ut = wr(!1), Lr = hr;
function zo(e, t) {
  var n = e.type.contextTypes;
  if (!n) return hr;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var o = {}, s;
  for (s in n) o[s] = t[s];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = o), o;
}
function dt(e) {
  return e = e.childContextTypes, e != null;
}
function Ql() {
  je(ut), je(et);
}
function Jh(e, t, n) {
  if (et.current !== hr) throw Error(B(168));
  ye(et, t), ye(ut, n);
}
function ix(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(B(108, s0(e) || "Unknown", o));
  return Ne({}, n, r);
}
function Zl(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || hr, Lr = et.current, ye(et, e), ye(ut, ut.current), !0;
}
function em(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(B(169));
  n ? (e = ix(e, t, Lr), r.__reactInternalMemoizedMergedChildContext = e, je(ut), je(et), ye(et, e)) : je(ut), ye(ut, n);
}
var jn = null, Fa = !1, Ac = !1;
function sx(e) {
  jn === null ? jn = [e] : jn.push(e);
}
function bb(e) {
  Fa = !0, sx(e);
}
function Sr() {
  if (!Ac && jn !== null) {
    Ac = !0;
    var e = 0, t = fe;
    try {
      var n = jn;
      for (fe = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      jn = null, Fa = !1;
    } catch (o) {
      throw jn !== null && (jn = jn.slice(e + 1)), Iv(Pf, Sr), o;
    } finally {
      fe = t, Ac = !1;
    }
  }
  return null;
}
var Co = [], ko = 0, Jl = null, ea = 0, Pt = [], _t = 0, zr = null, bn = 1, Cn = "";
function Nr(e, t) {
  Co[ko++] = ea, Co[ko++] = Jl, Jl = e, ea = t;
}
function lx(e, t, n) {
  Pt[_t++] = bn, Pt[_t++] = Cn, Pt[_t++] = zr, zr = e;
  var r = bn;
  e = Cn;
  var o = 32 - Xt(r) - 1;
  r &= ~(1 << o), n += 1;
  var s = 32 - Xt(t) + o;
  if (30 < s) {
    var l = o - o % 5;
    s = (r & (1 << l) - 1).toString(32), r >>= l, o -= l, bn = 1 << 32 - Xt(t) + o | n << o | r, Cn = s + e;
  } else bn = 1 << s | n << o | r, Cn = e;
}
function Lf(e) {
  e.return !== null && (Nr(e, 1), lx(e, 1, 0));
}
function zf(e) {
  for (; e === Jl; ) Jl = Co[--ko], Co[ko] = null, ea = Co[--ko], Co[ko] = null;
  for (; e === zr; ) zr = Pt[--_t], Pt[_t] = null, Cn = Pt[--_t], Pt[_t] = null, bn = Pt[--_t], Pt[_t] = null;
}
var St = null, wt = null, ke = !1, Gt = null;
function ax(e, t) {
  var n = Tt(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function tm(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, St = e, wt = ir(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, St = e, wt = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = zr !== null ? { id: bn, overflow: Cn } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = Tt(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, St = e, wt = null, !0) : !1;
    default:
      return !1;
  }
}
function od(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function id(e) {
  if (ke) {
    var t = wt;
    if (t) {
      var n = t;
      if (!tm(e, t)) {
        if (od(e)) throw Error(B(418));
        t = ir(n.nextSibling);
        var r = St;
        t && tm(e, t) ? ax(r, n) : (e.flags = e.flags & -4097 | 2, ke = !1, St = e);
      }
    } else {
      if (od(e)) throw Error(B(418));
      e.flags = e.flags & -4097 | 2, ke = !1, St = e;
    }
  }
}
function nm(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  St = e;
}
function Gs(e) {
  if (e !== St) return !1;
  if (!ke) return nm(e), ke = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !ed(e.type, e.memoizedProps)), t && (t = wt)) {
    if (od(e)) throw cx(), Error(B(418));
    for (; t; ) ax(e, t), t = ir(t.nextSibling);
  }
  if (nm(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(B(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              wt = ir(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      wt = null;
    }
  } else wt = St ? ir(e.stateNode.nextSibling) : null;
  return !0;
}
function cx() {
  for (var e = wt; e; ) e = ir(e.nextSibling);
}
function $o() {
  wt = St = null, ke = !1;
}
function $f(e) {
  Gt === null ? Gt = [e] : Gt.push(e);
}
var Cb = Mn.ReactCurrentBatchConfig;
function hi(e, t, n) {
  if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(B(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(B(147, e));
      var o = r, s = "" + e;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === s ? t.ref : (t = function(l) {
        var a = o.refs;
        l === null ? delete a[s] : a[s] = l;
      }, t._stringRef = s, t);
    }
    if (typeof e != "string") throw Error(B(284));
    if (!n._owner) throw Error(B(290, e));
  }
  return e;
}
function Ks(e, t) {
  throw e = Object.prototype.toString.call(t), Error(B(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
}
function rm(e) {
  var t = e._init;
  return t(e._payload);
}
function ux(e) {
  function t(v, g) {
    if (e) {
      var y = v.deletions;
      y === null ? (v.deletions = [g], v.flags |= 16) : y.push(g);
    }
  }
  function n(v, g) {
    if (!e) return null;
    for (; g !== null; ) t(v, g), g = g.sibling;
    return null;
  }
  function r(v, g) {
    for (v = /* @__PURE__ */ new Map(); g !== null; ) g.key !== null ? v.set(g.key, g) : v.set(g.index, g), g = g.sibling;
    return v;
  }
  function o(v, g) {
    return v = cr(v, g), v.index = 0, v.sibling = null, v;
  }
  function s(v, g, y) {
    return v.index = y, e ? (y = v.alternate, y !== null ? (y = y.index, y < g ? (v.flags |= 2, g) : y) : (v.flags |= 2, g)) : (v.flags |= 1048576, g);
  }
  function l(v) {
    return e && v.alternate === null && (v.flags |= 2), v;
  }
  function a(v, g, y, b) {
    return g === null || g.tag !== 6 ? (g = Hc(y, v.mode, b), g.return = v, g) : (g = o(g, y), g.return = v, g);
  }
  function c(v, g, y, b) {
    var C = y.type;
    return C === xo ? f(v, g, y.props.children, b, y.key) : g !== null && (g.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Gn && rm(C) === g.type) ? (b = o(g, y.props), b.ref = hi(v, g, y), b.return = v, b) : (b = Rl(y.type, y.key, y.props, null, v.mode, b), b.ref = hi(v, g, y), b.return = v, b);
  }
  function u(v, g, y, b) {
    return g === null || g.tag !== 4 || g.stateNode.containerInfo !== y.containerInfo || g.stateNode.implementation !== y.implementation ? (g = Uc(y, v.mode, b), g.return = v, g) : (g = o(g, y.children || []), g.return = v, g);
  }
  function f(v, g, y, b, C) {
    return g === null || g.tag !== 7 ? (g = Or(y, v.mode, b, C), g.return = v, g) : (g = o(g, y), g.return = v, g);
  }
  function d(v, g, y) {
    if (typeof g == "string" && g !== "" || typeof g == "number") return g = Hc("" + g, v.mode, y), g.return = v, g;
    if (typeof g == "object" && g !== null) {
      switch (g.$$typeof) {
        case As:
          return y = Rl(g.type, g.key, g.props, null, v.mode, y), y.ref = hi(v, null, g), y.return = v, y;
        case vo:
          return g = Uc(g, v.mode, y), g.return = v, g;
        case Gn:
          var b = g._init;
          return d(v, b(g._payload), y);
      }
      if (Pi(g) || ci(g)) return g = Or(g, v.mode, y, null), g.return = v, g;
      Ks(v, g);
    }
    return null;
  }
  function m(v, g, y, b) {
    var C = g !== null ? g.key : null;
    if (typeof y == "string" && y !== "" || typeof y == "number") return C !== null ? null : a(v, g, "" + y, b);
    if (typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case As:
          return y.key === C ? c(v, g, y, b) : null;
        case vo:
          return y.key === C ? u(v, g, y, b) : null;
        case Gn:
          return C = y._init, m(
            v,
            g,
            C(y._payload),
            b
          );
      }
      if (Pi(y) || ci(y)) return C !== null ? null : f(v, g, y, b, null);
      Ks(v, y);
    }
    return null;
  }
  function p(v, g, y, b, C) {
    if (typeof b == "string" && b !== "" || typeof b == "number") return v = v.get(y) || null, a(g, v, "" + b, C);
    if (typeof b == "object" && b !== null) {
      switch (b.$$typeof) {
        case As:
          return v = v.get(b.key === null ? y : b.key) || null, c(g, v, b, C);
        case vo:
          return v = v.get(b.key === null ? y : b.key) || null, u(g, v, b, C);
        case Gn:
          var E = b._init;
          return p(v, g, y, E(b._payload), C);
      }
      if (Pi(b) || ci(b)) return v = v.get(y) || null, f(g, v, b, C, null);
      Ks(g, b);
    }
    return null;
  }
  function x(v, g, y, b) {
    for (var C = null, E = null, k = g, S = g = 0, M = null; k !== null && S < y.length; S++) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var N = m(v, k, y[S], b);
      if (N === null) {
        k === null && (k = M);
        break;
      }
      e && k && N.alternate === null && t(v, k), g = s(N, g, S), E === null ? C = N : E.sibling = N, E = N, k = M;
    }
    if (S === y.length) return n(v, k), ke && Nr(v, S), C;
    if (k === null) {
      for (; S < y.length; S++) k = d(v, y[S], b), k !== null && (g = s(k, g, S), E === null ? C = k : E.sibling = k, E = k);
      return ke && Nr(v, S), C;
    }
    for (k = r(v, k); S < y.length; S++) M = p(k, v, S, y[S], b), M !== null && (e && M.alternate !== null && k.delete(M.key === null ? S : M.key), g = s(M, g, S), E === null ? C = M : E.sibling = M, E = M);
    return e && k.forEach(function(D) {
      return t(v, D);
    }), ke && Nr(v, S), C;
  }
  function w(v, g, y, b) {
    var C = ci(y);
    if (typeof C != "function") throw Error(B(150));
    if (y = C.call(y), y == null) throw Error(B(151));
    for (var E = C = null, k = g, S = g = 0, M = null, N = y.next(); k !== null && !N.done; S++, N = y.next()) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var D = m(v, k, N.value, b);
      if (D === null) {
        k === null && (k = M);
        break;
      }
      e && k && D.alternate === null && t(v, k), g = s(D, g, S), E === null ? C = D : E.sibling = D, E = D, k = M;
    }
    if (N.done) return n(
      v,
      k
    ), ke && Nr(v, S), C;
    if (k === null) {
      for (; !N.done; S++, N = y.next()) N = d(v, N.value, b), N !== null && (g = s(N, g, S), E === null ? C = N : E.sibling = N, E = N);
      return ke && Nr(v, S), C;
    }
    for (k = r(v, k); !N.done; S++, N = y.next()) N = p(k, v, S, N.value, b), N !== null && (e && N.alternate !== null && k.delete(N.key === null ? S : N.key), g = s(N, g, S), E === null ? C = N : E.sibling = N, E = N);
    return e && k.forEach(function(z) {
      return t(v, z);
    }), ke && Nr(v, S), C;
  }
  function j(v, g, y, b) {
    if (typeof y == "object" && y !== null && y.type === xo && y.key === null && (y = y.props.children), typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case As:
          e: {
            for (var C = y.key, E = g; E !== null; ) {
              if (E.key === C) {
                if (C = y.type, C === xo) {
                  if (E.tag === 7) {
                    n(v, E.sibling), g = o(E, y.props.children), g.return = v, v = g;
                    break e;
                  }
                } else if (E.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Gn && rm(C) === E.type) {
                  n(v, E.sibling), g = o(E, y.props), g.ref = hi(v, E, y), g.return = v, v = g;
                  break e;
                }
                n(v, E);
                break;
              } else t(v, E);
              E = E.sibling;
            }
            y.type === xo ? (g = Or(y.props.children, v.mode, b, y.key), g.return = v, v = g) : (b = Rl(y.type, y.key, y.props, null, v.mode, b), b.ref = hi(v, g, y), b.return = v, v = b);
          }
          return l(v);
        case vo:
          e: {
            for (E = y.key; g !== null; ) {
              if (g.key === E) if (g.tag === 4 && g.stateNode.containerInfo === y.containerInfo && g.stateNode.implementation === y.implementation) {
                n(v, g.sibling), g = o(g, y.children || []), g.return = v, v = g;
                break e;
              } else {
                n(v, g);
                break;
              }
              else t(v, g);
              g = g.sibling;
            }
            g = Uc(y, v.mode, b), g.return = v, v = g;
          }
          return l(v);
        case Gn:
          return E = y._init, j(v, g, E(y._payload), b);
      }
      if (Pi(y)) return x(v, g, y, b);
      if (ci(y)) return w(v, g, y, b);
      Ks(v, y);
    }
    return typeof y == "string" && y !== "" || typeof y == "number" ? (y = "" + y, g !== null && g.tag === 6 ? (n(v, g.sibling), g = o(g, y), g.return = v, v = g) : (n(v, g), g = Hc(y, v.mode, b), g.return = v, v = g), l(v)) : n(v, g);
  }
  return j;
}
var Vo = ux(!0), dx = ux(!1), ta = wr(null), na = null, Eo = null, Vf = null;
function Bf() {
  Vf = Eo = na = null;
}
function Hf(e) {
  var t = ta.current;
  je(ta), e._currentValue = t;
}
function sd(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function Do(e, t) {
  na = e, Vf = Eo = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (ct = !0), e.firstContext = null);
}
function Ft(e) {
  var t = e._currentValue;
  if (Vf !== e) if (e = { context: e, memoizedValue: t, next: null }, Eo === null) {
    if (na === null) throw Error(B(308));
    Eo = e, na.dependencies = { lanes: 0, firstContext: e };
  } else Eo = Eo.next = e;
  return t;
}
var Dr = null;
function Uf(e) {
  Dr === null ? Dr = [e] : Dr.push(e);
}
function fx(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Uf(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Nn(e, r);
}
function Nn(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Kn = !1;
function Wf(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function px(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function kn(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function sr(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ce & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Nn(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Uf(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Nn(e, n);
}
function Sl(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, _f(e, n);
  }
}
function om(e, t) {
  var n = e.updateQueue, r = e.alternate;
  if (r !== null && (r = r.updateQueue, n === r)) {
    var o = null, s = null;
    if (n = n.firstBaseUpdate, n !== null) {
      do {
        var l = { eventTime: n.eventTime, lane: n.lane, tag: n.tag, payload: n.payload, callback: n.callback, next: null };
        s === null ? o = s = l : s = s.next = l, n = n.next;
      } while (n !== null);
      s === null ? o = s = t : s = s.next = t;
    } else o = s = t;
    n = { baseState: r.baseState, firstBaseUpdate: o, lastBaseUpdate: s, shared: r.shared, effects: r.effects }, e.updateQueue = n;
    return;
  }
  e = n.lastBaseUpdate, e === null ? n.firstBaseUpdate = t : e.next = t, n.lastBaseUpdate = t;
}
function ra(e, t, n, r) {
  var o = e.updateQueue;
  Kn = !1;
  var s = o.firstBaseUpdate, l = o.lastBaseUpdate, a = o.shared.pending;
  if (a !== null) {
    o.shared.pending = null;
    var c = a, u = c.next;
    c.next = null, l === null ? s = u : l.next = u, l = c;
    var f = e.alternate;
    f !== null && (f = f.updateQueue, a = f.lastBaseUpdate, a !== l && (a === null ? f.firstBaseUpdate = u : a.next = u, f.lastBaseUpdate = c));
  }
  if (s !== null) {
    var d = o.baseState;
    l = 0, f = u = c = null, a = s;
    do {
      var m = a.lane, p = a.eventTime;
      if ((r & m) === m) {
        f !== null && (f = f.next = {
          eventTime: p,
          lane: 0,
          tag: a.tag,
          payload: a.payload,
          callback: a.callback,
          next: null
        });
        e: {
          var x = e, w = a;
          switch (m = t, p = n, w.tag) {
            case 1:
              if (x = w.payload, typeof x == "function") {
                d = x.call(p, d, m);
                break e;
              }
              d = x;
              break e;
            case 3:
              x.flags = x.flags & -65537 | 128;
            case 0:
              if (x = w.payload, m = typeof x == "function" ? x.call(p, d, m) : x, m == null) break e;
              d = Ne({}, d, m);
              break e;
            case 2:
              Kn = !0;
          }
        }
        a.callback !== null && a.lane !== 0 && (e.flags |= 64, m = o.effects, m === null ? o.effects = [a] : m.push(a));
      } else p = { eventTime: p, lane: m, tag: a.tag, payload: a.payload, callback: a.callback, next: null }, f === null ? (u = f = p, c = d) : f = f.next = p, l |= m;
      if (a = a.next, a === null) {
        if (a = o.shared.pending, a === null) break;
        m = a, a = m.next, m.next = null, o.lastBaseUpdate = m, o.shared.pending = null;
      }
    } while (!0);
    if (f === null && (c = d), o.baseState = c, o.firstBaseUpdate = u, o.lastBaseUpdate = f, t = o.shared.interleaved, t !== null) {
      o = t;
      do
        l |= o.lane, o = o.next;
      while (o !== t);
    } else s === null && (o.shared.lanes = 0);
    Vr |= l, e.lanes = l, e.memoizedState = d;
  }
}
function im(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], o = r.callback;
    if (o !== null) {
      if (r.callback = null, r = n, typeof o != "function") throw Error(B(191, o));
      o.call(r);
    }
  }
}
var bs = {}, dn = wr(bs), rs = wr(bs), os = wr(bs);
function Mr(e) {
  if (e === bs) throw Error(B(174));
  return e;
}
function Gf(e, t) {
  switch (ye(os, t), ye(rs, e), ye(dn, bs), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : $u(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = $u(t, e);
  }
  je(dn), ye(dn, t);
}
function Bo() {
  je(dn), je(rs), je(os);
}
function hx(e) {
  Mr(os.current);
  var t = Mr(dn.current), n = $u(t, e.type);
  t !== n && (ye(rs, e), ye(dn, n));
}
function Kf(e) {
  rs.current === e && (je(dn), je(rs));
}
var Ee = wr(0);
function oa(e) {
  for (var t = e; t !== null; ) {
    if (t.tag === 13) {
      var n = t.memoizedState;
      if (n !== null && (n = n.dehydrated, n === null || n.data === "$?" || n.data === "$!")) return t;
    } else if (t.tag === 19 && t.memoizedProps.revealOrder !== void 0) {
      if (t.flags & 128) return t;
    } else if (t.child !== null) {
      t.child.return = t, t = t.child;
      continue;
    }
    if (t === e) break;
    for (; t.sibling === null; ) {
      if (t.return === null || t.return === e) return null;
      t = t.return;
    }
    t.sibling.return = t.return, t = t.sibling;
  }
  return null;
}
var Oc = [];
function Xf() {
  for (var e = 0; e < Oc.length; e++) Oc[e]._workInProgressVersionPrimary = null;
  Oc.length = 0;
}
var jl = Mn.ReactCurrentDispatcher, Lc = Mn.ReactCurrentBatchConfig, $r = 0, Re = null, De = null, ze = null, ia = !1, Oi = !1, is = 0, kb = 0;
function Ye() {
  throw Error(B(321));
}
function Yf(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!Qt(e[n], t[n])) return !1;
  return !0;
}
function qf(e, t, n, r, o, s) {
  if ($r = s, Re = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, jl.current = e === null || e.memoizedState === null ? Pb : _b, e = n(r, o), Oi) {
    s = 0;
    do {
      if (Oi = !1, is = 0, 25 <= s) throw Error(B(301));
      s += 1, ze = De = null, t.updateQueue = null, jl.current = Ib, e = n(r, o);
    } while (Oi);
  }
  if (jl.current = sa, t = De !== null && De.next !== null, $r = 0, ze = De = Re = null, ia = !1, t) throw Error(B(300));
  return e;
}
function Qf() {
  var e = is !== 0;
  return is = 0, e;
}
function sn() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return ze === null ? Re.memoizedState = ze = e : ze = ze.next = e, ze;
}
function At() {
  if (De === null) {
    var e = Re.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = De.next;
  var t = ze === null ? Re.memoizedState : ze.next;
  if (t !== null) ze = t, De = e;
  else {
    if (e === null) throw Error(B(310));
    De = e, e = { memoizedState: De.memoizedState, baseState: De.baseState, baseQueue: De.baseQueue, queue: De.queue, next: null }, ze === null ? Re.memoizedState = ze = e : ze = ze.next = e;
  }
  return ze;
}
function ss(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function zc(e) {
  var t = At(), n = t.queue;
  if (n === null) throw Error(B(311));
  n.lastRenderedReducer = e;
  var r = De, o = r.baseQueue, s = n.pending;
  if (s !== null) {
    if (o !== null) {
      var l = o.next;
      o.next = s.next, s.next = l;
    }
    r.baseQueue = o = s, n.pending = null;
  }
  if (o !== null) {
    s = o.next, r = r.baseState;
    var a = l = null, c = null, u = s;
    do {
      var f = u.lane;
      if (($r & f) === f) c !== null && (c = c.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : e(r, u.action);
      else {
        var d = {
          lane: f,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        c === null ? (a = c = d, l = r) : c = c.next = d, Re.lanes |= f, Vr |= f;
      }
      u = u.next;
    } while (u !== null && u !== s);
    c === null ? l = r : c.next = a, Qt(r, t.memoizedState) || (ct = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = c, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    o = e;
    do
      s = o.lane, Re.lanes |= s, Vr |= s, o = o.next;
    while (o !== e);
  } else o === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function $c(e) {
  var t = At(), n = t.queue;
  if (n === null) throw Error(B(311));
  n.lastRenderedReducer = e;
  var r = n.dispatch, o = n.pending, s = t.memoizedState;
  if (o !== null) {
    n.pending = null;
    var l = o = o.next;
    do
      s = e(s, l.action), l = l.next;
    while (l !== o);
    Qt(s, t.memoizedState) || (ct = !0), t.memoizedState = s, t.baseQueue === null && (t.baseState = s), n.lastRenderedState = s;
  }
  return [s, r];
}
function mx() {
}
function gx(e, t) {
  var n = Re, r = At(), o = t(), s = !Qt(r.memoizedState, o);
  if (s && (r.memoizedState = o, ct = !0), r = r.queue, Zf(yx.bind(null, n, r, e), [e]), r.getSnapshot !== t || s || ze !== null && ze.memoizedState.tag & 1) {
    if (n.flags |= 2048, ls(9, xx.bind(null, n, r, o, t), void 0, null), Be === null) throw Error(B(349));
    $r & 30 || vx(n, t, o);
  }
  return o;
}
function vx(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function xx(e, t, n, r) {
  t.value = n, t.getSnapshot = r, wx(t) && Sx(e);
}
function yx(e, t, n) {
  return n(function() {
    wx(t) && Sx(e);
  });
}
function wx(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !Qt(e, n);
  } catch {
    return !0;
  }
}
function Sx(e) {
  var t = Nn(e, 1);
  t !== null && Yt(t, e, 1, -1);
}
function sm(e) {
  var t = sn();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: ss, lastRenderedState: e }, t.queue = e, e = e.dispatch = Nb.bind(null, Re, e), [t.memoizedState, e];
}
function ls(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function jx() {
  return At().memoizedState;
}
function bl(e, t, n, r) {
  var o = sn();
  Re.flags |= e, o.memoizedState = ls(1 | t, n, void 0, r === void 0 ? null : r);
}
function Aa(e, t, n, r) {
  var o = At();
  r = r === void 0 ? null : r;
  var s = void 0;
  if (De !== null) {
    var l = De.memoizedState;
    if (s = l.destroy, r !== null && Yf(r, l.deps)) {
      o.memoizedState = ls(t, n, s, r);
      return;
    }
  }
  Re.flags |= e, o.memoizedState = ls(1 | t, n, s, r);
}
function lm(e, t) {
  return bl(8390656, 8, e, t);
}
function Zf(e, t) {
  return Aa(2048, 8, e, t);
}
function bx(e, t) {
  return Aa(4, 2, e, t);
}
function Cx(e, t) {
  return Aa(4, 4, e, t);
}
function kx(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function Ex(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Aa(4, 4, kx.bind(null, t, e), n);
}
function Jf() {
}
function Rx(e, t) {
  var n = At();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Yf(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function Nx(e, t) {
  var n = At();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Yf(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function Px(e, t, n) {
  return $r & 21 ? (Qt(n, t) || (n = Mv(), Re.lanes |= n, Vr |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, ct = !0), e.memoizedState = n);
}
function Eb(e, t) {
  var n = fe;
  fe = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = Lc.transition;
  Lc.transition = {};
  try {
    e(!1), t();
  } finally {
    fe = n, Lc.transition = r;
  }
}
function _x() {
  return At().memoizedState;
}
function Rb(e, t, n) {
  var r = ar(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Ix(e)) Tx(t, n);
  else if (n = fx(e, t, n, r), n !== null) {
    var o = rt();
    Yt(n, e, r, o), Dx(n, t, r);
  }
}
function Nb(e, t, n) {
  var r = ar(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Ix(e)) Tx(t, o);
  else {
    var s = e.alternate;
    if (e.lanes === 0 && (s === null || s.lanes === 0) && (s = t.lastRenderedReducer, s !== null)) try {
      var l = t.lastRenderedState, a = s(l, n);
      if (o.hasEagerState = !0, o.eagerState = a, Qt(a, l)) {
        var c = t.interleaved;
        c === null ? (o.next = o, Uf(t)) : (o.next = c.next, c.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = fx(e, t, o, r), n !== null && (o = rt(), Yt(n, e, r, o), Dx(n, t, r));
  }
}
function Ix(e) {
  var t = e.alternate;
  return e === Re || t !== null && t === Re;
}
function Tx(e, t) {
  Oi = ia = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Dx(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, _f(e, n);
  }
}
var sa = { readContext: Ft, useCallback: Ye, useContext: Ye, useEffect: Ye, useImperativeHandle: Ye, useInsertionEffect: Ye, useLayoutEffect: Ye, useMemo: Ye, useReducer: Ye, useRef: Ye, useState: Ye, useDebugValue: Ye, useDeferredValue: Ye, useTransition: Ye, useMutableSource: Ye, useSyncExternalStore: Ye, useId: Ye, unstable_isNewReconciler: !1 }, Pb = { readContext: Ft, useCallback: function(e, t) {
  return sn().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: Ft, useEffect: lm, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, bl(
    4194308,
    4,
    kx.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return bl(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return bl(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = sn();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = sn();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = Rb.bind(null, Re, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = sn();
  return e = { current: e }, t.memoizedState = e;
}, useState: sm, useDebugValue: Jf, useDeferredValue: function(e) {
  return sn().memoizedState = e;
}, useTransition: function() {
  var e = sm(!1), t = e[0];
  return e = Eb.bind(null, e[1]), sn().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = Re, o = sn();
  if (ke) {
    if (n === void 0) throw Error(B(407));
    n = n();
  } else {
    if (n = t(), Be === null) throw Error(B(349));
    $r & 30 || vx(r, t, n);
  }
  o.memoizedState = n;
  var s = { value: n, getSnapshot: t };
  return o.queue = s, lm(yx.bind(
    null,
    r,
    s,
    e
  ), [e]), r.flags |= 2048, ls(9, xx.bind(null, r, s, n, t), void 0, null), n;
}, useId: function() {
  var e = sn(), t = Be.identifierPrefix;
  if (ke) {
    var n = Cn, r = bn;
    n = (r & ~(1 << 32 - Xt(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = is++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = kb++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, _b = {
  readContext: Ft,
  useCallback: Rx,
  useContext: Ft,
  useEffect: Zf,
  useImperativeHandle: Ex,
  useInsertionEffect: bx,
  useLayoutEffect: Cx,
  useMemo: Nx,
  useReducer: zc,
  useRef: jx,
  useState: function() {
    return zc(ss);
  },
  useDebugValue: Jf,
  useDeferredValue: function(e) {
    var t = At();
    return Px(t, De.memoizedState, e);
  },
  useTransition: function() {
    var e = zc(ss)[0], t = At().memoizedState;
    return [e, t];
  },
  useMutableSource: mx,
  useSyncExternalStore: gx,
  useId: _x,
  unstable_isNewReconciler: !1
}, Ib = { readContext: Ft, useCallback: Rx, useContext: Ft, useEffect: Zf, useImperativeHandle: Ex, useInsertionEffect: bx, useLayoutEffect: Cx, useMemo: Nx, useReducer: $c, useRef: jx, useState: function() {
  return $c(ss);
}, useDebugValue: Jf, useDeferredValue: function(e) {
  var t = At();
  return De === null ? t.memoizedState = e : Px(t, De.memoizedState, e);
}, useTransition: function() {
  var e = $c(ss)[0], t = At().memoizedState;
  return [e, t];
}, useMutableSource: mx, useSyncExternalStore: gx, useId: _x, unstable_isNewReconciler: !1 };
function Ht(e, t) {
  if (e && e.defaultProps) {
    t = Ne({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function ld(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : Ne({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var Oa = { isMounted: function(e) {
  return (e = e._reactInternals) ? qr(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = rt(), o = ar(e), s = kn(r, o);
  s.payload = t, n != null && (s.callback = n), t = sr(e, s, o), t !== null && (Yt(t, e, o, r), Sl(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = rt(), o = ar(e), s = kn(r, o);
  s.tag = 1, s.payload = t, n != null && (s.callback = n), t = sr(e, s, o), t !== null && (Yt(t, e, o, r), Sl(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = rt(), r = ar(e), o = kn(n, r);
  o.tag = 2, t != null && (o.callback = t), t = sr(e, o, r), t !== null && (Yt(t, e, r, n), Sl(t, e, r));
} };
function am(e, t, n, r, o, s, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, s, l) : t.prototype && t.prototype.isPureReactComponent ? !Ji(n, r) || !Ji(o, s) : !0;
}
function Mx(e, t, n) {
  var r = !1, o = hr, s = t.contextType;
  return typeof s == "object" && s !== null ? s = Ft(s) : (o = dt(t) ? Lr : et.current, r = t.contextTypes, s = (r = r != null) ? zo(e, o) : hr), t = new t(n, s), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = Oa, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = s), t;
}
function cm(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && Oa.enqueueReplaceState(t, t.state, null);
}
function ad(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Wf(e);
  var s = t.contextType;
  typeof s == "object" && s !== null ? o.context = Ft(s) : (s = dt(t) ? Lr : et.current, o.context = zo(e, s)), o.state = e.memoizedState, s = t.getDerivedStateFromProps, typeof s == "function" && (ld(e, t, s, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && Oa.enqueueReplaceState(o, o.state, null), ra(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Ho(e, t) {
  try {
    var n = "", r = t;
    do
      n += i0(r), r = r.return;
    while (r);
    var o = n;
  } catch (s) {
    o = `
Error generating stack: ` + s.message + `
` + s.stack;
  }
  return { value: e, source: t, stack: o, digest: null };
}
function Vc(e, t, n) {
  return { value: e, source: null, stack: n ?? null, digest: t ?? null };
}
function cd(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var Tb = typeof WeakMap == "function" ? WeakMap : Map;
function Fx(e, t, n) {
  n = kn(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    aa || (aa = !0, yd = r), cd(e, t);
  }, n;
}
function Ax(e, t, n) {
  n = kn(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var o = t.value;
    n.payload = function() {
      return r(o);
    }, n.callback = function() {
      cd(e, t);
    };
  }
  var s = e.stateNode;
  return s !== null && typeof s.componentDidCatch == "function" && (n.callback = function() {
    cd(e, t), typeof r != "function" && (lr === null ? lr = /* @__PURE__ */ new Set([this]) : lr.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function um(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new Tb();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = Gb.bind(null, e, t, n), t.then(e, e));
}
function dm(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function fm(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = kn(-1, 1), t.tag = 2, sr(n, t, 1))), n.lanes |= 1), e);
}
var Db = Mn.ReactCurrentOwner, ct = !1;
function nt(e, t, n, r) {
  t.child = e === null ? dx(t, null, n, r) : Vo(t, e.child, n, r);
}
function pm(e, t, n, r, o) {
  n = n.render;
  var s = t.ref;
  return Do(t, o), r = qf(e, t, n, r, s, o), n = Qf(), e !== null && !ct ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Pn(e, t, o)) : (ke && n && Lf(t), t.flags |= 1, nt(e, t, r, o), t.child);
}
function hm(e, t, n, r, o) {
  if (e === null) {
    var s = n.type;
    return typeof s == "function" && !lp(s) && s.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = s, Ox(e, t, s, r, o)) : (e = Rl(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (s = e.child, !(e.lanes & o)) {
    var l = s.memoizedProps;
    if (n = n.compare, n = n !== null ? n : Ji, n(l, r) && e.ref === t.ref) return Pn(e, t, o);
  }
  return t.flags |= 1, e = cr(s, r), e.ref = t.ref, e.return = t, t.child = e;
}
function Ox(e, t, n, r, o) {
  if (e !== null) {
    var s = e.memoizedProps;
    if (Ji(s, r) && e.ref === t.ref) if (ct = !1, t.pendingProps = r = s, (e.lanes & o) !== 0) e.flags & 131072 && (ct = !0);
    else return t.lanes = e.lanes, Pn(e, t, o);
  }
  return ud(e, t, n, r, o);
}
function Lx(e, t, n) {
  var r = t.pendingProps, o = r.children, s = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, ye(No, xt), xt |= n;
  else {
    if (!(n & 1073741824)) return e = s !== null ? s.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, ye(No, xt), xt |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = s !== null ? s.baseLanes : n, ye(No, xt), xt |= r;
  }
  else s !== null ? (r = s.baseLanes | n, t.memoizedState = null) : r = n, ye(No, xt), xt |= r;
  return nt(e, t, o, n), t.child;
}
function zx(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function ud(e, t, n, r, o) {
  var s = dt(n) ? Lr : et.current;
  return s = zo(t, s), Do(t, o), n = qf(e, t, n, r, s, o), r = Qf(), e !== null && !ct ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Pn(e, t, o)) : (ke && r && Lf(t), t.flags |= 1, nt(e, t, n, o), t.child);
}
function mm(e, t, n, r, o) {
  if (dt(n)) {
    var s = !0;
    Zl(t);
  } else s = !1;
  if (Do(t, o), t.stateNode === null) Cl(e, t), Mx(t, n, r), ad(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, a = t.memoizedProps;
    l.props = a;
    var c = l.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = Ft(u) : (u = dt(n) ? Lr : et.current, u = zo(t, u));
    var f = n.getDerivedStateFromProps, d = typeof f == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    d || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== r || c !== u) && cm(t, l, r, u), Kn = !1;
    var m = t.memoizedState;
    l.state = m, ra(t, r, l, o), c = t.memoizedState, a !== r || m !== c || ut.current || Kn ? (typeof f == "function" && (ld(t, n, f, r), c = t.memoizedState), (a = Kn || am(t, n, a, r, m, c, u)) ? (d || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = c), l.props = r, l.state = c, l.context = u, r = a) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, px(e, t), a = t.memoizedProps, u = t.type === t.elementType ? a : Ht(t.type, a), l.props = u, d = t.pendingProps, m = l.context, c = n.contextType, typeof c == "object" && c !== null ? c = Ft(c) : (c = dt(n) ? Lr : et.current, c = zo(t, c));
    var p = n.getDerivedStateFromProps;
    (f = typeof p == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== d || m !== c) && cm(t, l, r, c), Kn = !1, m = t.memoizedState, l.state = m, ra(t, r, l, o);
    var x = t.memoizedState;
    a !== d || m !== x || ut.current || Kn ? (typeof p == "function" && (ld(t, n, p, r), x = t.memoizedState), (u = Kn || am(t, n, u, r, m, x, c) || !1) ? (f || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, x, c), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, x, c)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = x), l.props = r, l.state = x, l.context = c, r = u) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return dd(e, t, n, r, s, o);
}
function dd(e, t, n, r, o, s) {
  zx(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && em(t, n, !1), Pn(e, t, s);
  r = t.stateNode, Db.current = t;
  var a = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Vo(t, e.child, null, s), t.child = Vo(t, null, a, s)) : nt(e, t, a, s), t.memoizedState = r.state, o && em(t, n, !0), t.child;
}
function $x(e) {
  var t = e.stateNode;
  t.pendingContext ? Jh(e, t.pendingContext, t.pendingContext !== t.context) : t.context && Jh(e, t.context, !1), Gf(e, t.containerInfo);
}
function gm(e, t, n, r, o) {
  return $o(), $f(o), t.flags |= 256, nt(e, t, n, r), t.child;
}
var fd = { dehydrated: null, treeContext: null, retryLane: 0 };
function pd(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function Vx(e, t, n) {
  var r = t.pendingProps, o = Ee.current, s = !1, l = (t.flags & 128) !== 0, a;
  if ((a = l) || (a = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), a ? (s = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), ye(Ee, o & 1), e === null)
    return id(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, s ? (r = t.mode, s = t.child, l = { mode: "hidden", children: l }, !(r & 1) && s !== null ? (s.childLanes = 0, s.pendingProps = l) : s = $a(l, r, 0, null), e = Or(e, r, n, null), s.return = t, e.return = t, s.sibling = e, t.child = s, t.child.memoizedState = pd(n), t.memoizedState = fd, e) : ep(t, l));
  if (o = e.memoizedState, o !== null && (a = o.dehydrated, a !== null)) return Mb(e, t, l, r, a, o, n);
  if (s) {
    s = r.fallback, l = t.mode, o = e.child, a = o.sibling;
    var c = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = c, t.deletions = null) : (r = cr(o, c), r.subtreeFlags = o.subtreeFlags & 14680064), a !== null ? s = cr(a, s) : (s = Or(s, l, n, null), s.flags |= 2), s.return = t, r.return = t, r.sibling = s, t.child = r, r = s, s = t.child, l = e.child.memoizedState, l = l === null ? pd(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, s.memoizedState = l, s.childLanes = e.childLanes & ~n, t.memoizedState = fd, r;
  }
  return s = e.child, e = s.sibling, r = cr(s, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function ep(e, t) {
  return t = $a({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function Xs(e, t, n, r) {
  return r !== null && $f(r), Vo(t, e.child, null, n), e = ep(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function Mb(e, t, n, r, o, s, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = Vc(Error(B(422))), Xs(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (s = r.fallback, o = t.mode, r = $a({ mode: "visible", children: r.children }, o, 0, null), s = Or(s, o, l, null), s.flags |= 2, r.return = t, s.return = t, r.sibling = s, t.child = r, t.mode & 1 && Vo(t, e.child, null, l), t.child.memoizedState = pd(l), t.memoizedState = fd, s);
  if (!(t.mode & 1)) return Xs(e, t, l, null);
  if (o.data === "$!") {
    if (r = o.nextSibling && o.nextSibling.dataset, r) var a = r.dgst;
    return r = a, s = Error(B(419)), r = Vc(s, r, void 0), Xs(e, t, l, r);
  }
  if (a = (l & e.childLanes) !== 0, ct || a) {
    if (r = Be, r !== null) {
      switch (l & -l) {
        case 4:
          o = 2;
          break;
        case 16:
          o = 8;
          break;
        case 64:
        case 128:
        case 256:
        case 512:
        case 1024:
        case 2048:
        case 4096:
        case 8192:
        case 16384:
        case 32768:
        case 65536:
        case 131072:
        case 262144:
        case 524288:
        case 1048576:
        case 2097152:
        case 4194304:
        case 8388608:
        case 16777216:
        case 33554432:
        case 67108864:
          o = 32;
          break;
        case 536870912:
          o = 268435456;
          break;
        default:
          o = 0;
      }
      o = o & (r.suspendedLanes | l) ? 0 : o, o !== 0 && o !== s.retryLane && (s.retryLane = o, Nn(e, o), Yt(r, e, o, -1));
    }
    return sp(), r = Vc(Error(B(421))), Xs(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Kb.bind(null, e), o._reactRetry = t, null) : (e = s.treeContext, wt = ir(o.nextSibling), St = t, ke = !0, Gt = null, e !== null && (Pt[_t++] = bn, Pt[_t++] = Cn, Pt[_t++] = zr, bn = e.id, Cn = e.overflow, zr = t), t = ep(t, r.children), t.flags |= 4096, t);
}
function vm(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), sd(e.return, t, n);
}
function Bc(e, t, n, r, o) {
  var s = e.memoizedState;
  s === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (s.isBackwards = t, s.rendering = null, s.renderingStartTime = 0, s.last = r, s.tail = n, s.tailMode = o);
}
function Bx(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, s = r.tail;
  if (nt(e, t, r.children, n), r = Ee.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && vm(e, n, t);
      else if (e.tag === 19) vm(e, n, t);
      else if (e.child !== null) {
        e.child.return = e, e = e.child;
        continue;
      }
      if (e === t) break e;
      for (; e.sibling === null; ) {
        if (e.return === null || e.return === t) break e;
        e = e.return;
      }
      e.sibling.return = e.return, e = e.sibling;
    }
    r &= 1;
  }
  if (ye(Ee, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (o) {
    case "forwards":
      for (n = t.child, o = null; n !== null; ) e = n.alternate, e !== null && oa(e) === null && (o = n), n = n.sibling;
      n = o, n === null ? (o = t.child, t.child = null) : (o = n.sibling, n.sibling = null), Bc(t, !1, o, n, s);
      break;
    case "backwards":
      for (n = null, o = t.child, t.child = null; o !== null; ) {
        if (e = o.alternate, e !== null && oa(e) === null) {
          t.child = o;
          break;
        }
        e = o.sibling, o.sibling = n, n = o, o = e;
      }
      Bc(t, !0, n, null, s);
      break;
    case "together":
      Bc(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function Cl(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function Pn(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), Vr |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(B(153));
  if (t.child !== null) {
    for (e = t.child, n = cr(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = cr(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function Fb(e, t, n) {
  switch (t.tag) {
    case 3:
      $x(t), $o();
      break;
    case 5:
      hx(t);
      break;
    case 1:
      dt(t.type) && Zl(t);
      break;
    case 4:
      Gf(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      ye(ta, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (ye(Ee, Ee.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? Vx(e, t, n) : (ye(Ee, Ee.current & 1), e = Pn(e, t, n), e !== null ? e.sibling : null);
      ye(Ee, Ee.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return Bx(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), ye(Ee, Ee.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, Lx(e, t, n);
  }
  return Pn(e, t, n);
}
var Hx, hd, Ux, Wx;
Hx = function(e, t) {
  for (var n = t.child; n !== null; ) {
    if (n.tag === 5 || n.tag === 6) e.appendChild(n.stateNode);
    else if (n.tag !== 4 && n.child !== null) {
      n.child.return = n, n = n.child;
      continue;
    }
    if (n === t) break;
    for (; n.sibling === null; ) {
      if (n.return === null || n.return === t) return;
      n = n.return;
    }
    n.sibling.return = n.return, n = n.sibling;
  }
};
hd = function() {
};
Ux = function(e, t, n, r) {
  var o = e.memoizedProps;
  if (o !== r) {
    e = t.stateNode, Mr(dn.current);
    var s = null;
    switch (n) {
      case "input":
        o = Au(e, o), r = Au(e, r), s = [];
        break;
      case "select":
        o = Ne({}, o, { value: void 0 }), r = Ne({}, r, { value: void 0 }), s = [];
        break;
      case "textarea":
        o = zu(e, o), r = zu(e, r), s = [];
        break;
      default:
        typeof o.onClick != "function" && typeof r.onClick == "function" && (e.onclick = ql);
    }
    Vu(n, r);
    var l;
    n = null;
    for (u in o) if (!r.hasOwnProperty(u) && o.hasOwnProperty(u) && o[u] != null) if (u === "style") {
      var a = o[u];
      for (l in a) a.hasOwnProperty(l) && (n || (n = {}), n[l] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Gi.hasOwnProperty(u) ? s || (s = []) : (s = s || []).push(u, null));
    for (u in r) {
      var c = r[u];
      if (a = o != null ? o[u] : void 0, r.hasOwnProperty(u) && c !== a && (c != null || a != null)) if (u === "style") if (a) {
        for (l in a) !a.hasOwnProperty(l) || c && c.hasOwnProperty(l) || (n || (n = {}), n[l] = "");
        for (l in c) c.hasOwnProperty(l) && a[l] !== c[l] && (n || (n = {}), n[l] = c[l]);
      } else n || (s || (s = []), s.push(
        u,
        n
      )), n = c;
      else u === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, a = a ? a.__html : void 0, c != null && a !== c && (s = s || []).push(u, c)) : u === "children" ? typeof c != "string" && typeof c != "number" || (s = s || []).push(u, "" + c) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Gi.hasOwnProperty(u) ? (c != null && u === "onScroll" && Se("scroll", e), s || a === c || (s = [])) : (s = s || []).push(u, c));
    }
    n && (s = s || []).push("style", n);
    var u = s;
    (t.updateQueue = u) && (t.flags |= 4);
  }
};
Wx = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function mi(e, t) {
  if (!ke) switch (e.tailMode) {
    case "hidden":
      t = e.tail;
      for (var n = null; t !== null; ) t.alternate !== null && (n = t), t = t.sibling;
      n === null ? e.tail = null : n.sibling = null;
      break;
    case "collapsed":
      n = e.tail;
      for (var r = null; n !== null; ) n.alternate !== null && (r = n), n = n.sibling;
      r === null ? t || e.tail === null ? e.tail = null : e.tail.sibling = null : r.sibling = null;
  }
}
function qe(e) {
  var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
  if (t) for (var o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags & 14680064, r |= o.flags & 14680064, o.return = e, o = o.sibling;
  else for (o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags, r |= o.flags, o.return = e, o = o.sibling;
  return e.subtreeFlags |= r, e.childLanes = n, t;
}
function Ab(e, t, n) {
  var r = t.pendingProps;
  switch (zf(t), t.tag) {
    case 2:
    case 16:
    case 15:
    case 0:
    case 11:
    case 7:
    case 8:
    case 12:
    case 9:
    case 14:
      return qe(t), null;
    case 1:
      return dt(t.type) && Ql(), qe(t), null;
    case 3:
      return r = t.stateNode, Bo(), je(ut), je(et), Xf(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Gs(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Gt !== null && (jd(Gt), Gt = null))), hd(e, t), qe(t), null;
    case 5:
      Kf(t);
      var o = Mr(os.current);
      if (n = t.type, e !== null && t.stateNode != null) Ux(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(B(166));
          return qe(t), null;
        }
        if (e = Mr(dn.current), Gs(t)) {
          r = t.stateNode, n = t.type;
          var s = t.memoizedProps;
          switch (r[ln] = t, r[ns] = s, e = (t.mode & 1) !== 0, n) {
            case "dialog":
              Se("cancel", r), Se("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              Se("load", r);
              break;
            case "video":
            case "audio":
              for (o = 0; o < Ii.length; o++) Se(Ii[o], r);
              break;
            case "source":
              Se("error", r);
              break;
            case "img":
            case "image":
            case "link":
              Se(
                "error",
                r
              ), Se("load", r);
              break;
            case "details":
              Se("toggle", r);
              break;
            case "input":
              Eh(r, s), Se("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!s.multiple }, Se("invalid", r);
              break;
            case "textarea":
              Nh(r, s), Se("invalid", r);
          }
          Vu(n, s), o = null;
          for (var l in s) if (s.hasOwnProperty(l)) {
            var a = s[l];
            l === "children" ? typeof a == "string" ? r.textContent !== a && (s.suppressHydrationWarning !== !0 && Ws(r.textContent, a, e), o = ["children", a]) : typeof a == "number" && r.textContent !== "" + a && (s.suppressHydrationWarning !== !0 && Ws(
              r.textContent,
              a,
              e
            ), o = ["children", "" + a]) : Gi.hasOwnProperty(l) && a != null && l === "onScroll" && Se("scroll", r);
          }
          switch (n) {
            case "input":
              Os(r), Rh(r, s, !0);
              break;
            case "textarea":
              Os(r), Ph(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof s.onClick == "function" && (r.onclick = ql);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = yv(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[ln] = t, e[ns] = r, Hx(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = Bu(n, r), n) {
              case "dialog":
                Se("cancel", e), Se("close", e), o = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                Se("load", e), o = r;
                break;
              case "video":
              case "audio":
                for (o = 0; o < Ii.length; o++) Se(Ii[o], e);
                o = r;
                break;
              case "source":
                Se("error", e), o = r;
                break;
              case "img":
              case "image":
              case "link":
                Se(
                  "error",
                  e
                ), Se("load", e), o = r;
                break;
              case "details":
                Se("toggle", e), o = r;
                break;
              case "input":
                Eh(e, r), o = Au(e, r), Se("invalid", e);
                break;
              case "option":
                o = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, o = Ne({}, r, { value: void 0 }), Se("invalid", e);
                break;
              case "textarea":
                Nh(e, r), o = zu(e, r), Se("invalid", e);
                break;
              default:
                o = r;
            }
            Vu(n, o), a = o;
            for (s in a) if (a.hasOwnProperty(s)) {
              var c = a[s];
              s === "style" ? jv(e, c) : s === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, c != null && wv(e, c)) : s === "children" ? typeof c == "string" ? (n !== "textarea" || c !== "") && Ki(e, c) : typeof c == "number" && Ki(e, "" + c) : s !== "suppressContentEditableWarning" && s !== "suppressHydrationWarning" && s !== "autoFocus" && (Gi.hasOwnProperty(s) ? c != null && s === "onScroll" && Se("scroll", e) : c != null && Cf(e, s, c, l));
            }
            switch (n) {
              case "input":
                Os(e), Rh(e, r, !1);
                break;
              case "textarea":
                Os(e), Ph(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + pr(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, s = r.value, s != null ? Po(e, !!r.multiple, s, !1) : r.defaultValue != null && Po(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof o.onClick == "function" && (e.onclick = ql);
            }
            switch (n) {
              case "button":
              case "input":
              case "select":
              case "textarea":
                r = !!r.autoFocus;
                break e;
              case "img":
                r = !0;
                break e;
              default:
                r = !1;
            }
          }
          r && (t.flags |= 4);
        }
        t.ref !== null && (t.flags |= 512, t.flags |= 2097152);
      }
      return qe(t), null;
    case 6:
      if (e && t.stateNode != null) Wx(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(B(166));
        if (n = Mr(os.current), Mr(dn.current), Gs(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[ln] = t, (s = r.nodeValue !== n) && (e = St, e !== null)) switch (e.tag) {
            case 3:
              Ws(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && Ws(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          s && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[ln] = t, t.stateNode = r;
      }
      return qe(t), null;
    case 13:
      if (je(Ee), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (ke && wt !== null && t.mode & 1 && !(t.flags & 128)) cx(), $o(), t.flags |= 98560, s = !1;
        else if (s = Gs(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!s) throw Error(B(318));
            if (s = t.memoizedState, s = s !== null ? s.dehydrated : null, !s) throw Error(B(317));
            s[ln] = t;
          } else $o(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          qe(t), s = !1;
        } else Gt !== null && (jd(Gt), Gt = null), s = !0;
        if (!s) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || Ee.current & 1 ? Ae === 0 && (Ae = 3) : sp())), t.updateQueue !== null && (t.flags |= 4), qe(t), null);
    case 4:
      return Bo(), hd(e, t), e === null && es(t.stateNode.containerInfo), qe(t), null;
    case 10:
      return Hf(t.type._context), qe(t), null;
    case 17:
      return dt(t.type) && Ql(), qe(t), null;
    case 19:
      if (je(Ee), s = t.memoizedState, s === null) return qe(t), null;
      if (r = (t.flags & 128) !== 0, l = s.rendering, l === null) if (r) mi(s, !1);
      else {
        if (Ae !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = oa(e), l !== null) {
            for (t.flags |= 128, mi(s, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) s = n, e = r, s.flags &= 14680066, l = s.alternate, l === null ? (s.childLanes = 0, s.lanes = e, s.child = null, s.subtreeFlags = 0, s.memoizedProps = null, s.memoizedState = null, s.updateQueue = null, s.dependencies = null, s.stateNode = null) : (s.childLanes = l.childLanes, s.lanes = l.lanes, s.child = l.child, s.subtreeFlags = 0, s.deletions = null, s.memoizedProps = l.memoizedProps, s.memoizedState = l.memoizedState, s.updateQueue = l.updateQueue, s.type = l.type, e = l.dependencies, s.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return ye(Ee, Ee.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        s.tail !== null && Ie() > Uo && (t.flags |= 128, r = !0, mi(s, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = oa(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), mi(s, !0), s.tail === null && s.tailMode === "hidden" && !l.alternate && !ke) return qe(t), null;
        } else 2 * Ie() - s.renderingStartTime > Uo && n !== 1073741824 && (t.flags |= 128, r = !0, mi(s, !1), t.lanes = 4194304);
        s.isBackwards ? (l.sibling = t.child, t.child = l) : (n = s.last, n !== null ? n.sibling = l : t.child = l, s.last = l);
      }
      return s.tail !== null ? (t = s.tail, s.rendering = t, s.tail = t.sibling, s.renderingStartTime = Ie(), t.sibling = null, n = Ee.current, ye(Ee, r ? n & 1 | 2 : n & 1), t) : (qe(t), null);
    case 22:
    case 23:
      return ip(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? xt & 1073741824 && (qe(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : qe(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(B(156, t.tag));
}
function Ob(e, t) {
  switch (zf(t), t.tag) {
    case 1:
      return dt(t.type) && Ql(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Bo(), je(ut), je(et), Xf(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return Kf(t), null;
    case 13:
      if (je(Ee), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(B(340));
        $o();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return je(Ee), null;
    case 4:
      return Bo(), null;
    case 10:
      return Hf(t.type._context), null;
    case 22:
    case 23:
      return ip(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Ys = !1, Ze = !1, Lb = typeof WeakSet == "function" ? WeakSet : Set, K = null;
function Ro(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    Pe(e, t, r);
  }
  else n.current = null;
}
function md(e, t, n) {
  try {
    n();
  } catch (r) {
    Pe(e, t, r);
  }
}
var xm = !1;
function zb(e, t) {
  if (Zu = Kl, e = qv(), Of(e)) {
    if ("selectionStart" in e) var n = { start: e.selectionStart, end: e.selectionEnd };
    else e: {
      n = (n = e.ownerDocument) && n.defaultView || window;
      var r = n.getSelection && n.getSelection();
      if (r && r.rangeCount !== 0) {
        n = r.anchorNode;
        var o = r.anchorOffset, s = r.focusNode;
        r = r.focusOffset;
        try {
          n.nodeType, s.nodeType;
        } catch {
          n = null;
          break e;
        }
        var l = 0, a = -1, c = -1, u = 0, f = 0, d = e, m = null;
        t: for (; ; ) {
          for (var p; d !== n || o !== 0 && d.nodeType !== 3 || (a = l + o), d !== s || r !== 0 && d.nodeType !== 3 || (c = l + r), d.nodeType === 3 && (l += d.nodeValue.length), (p = d.firstChild) !== null; )
            m = d, d = p;
          for (; ; ) {
            if (d === e) break t;
            if (m === n && ++u === o && (a = l), m === s && ++f === r && (c = l), (p = d.nextSibling) !== null) break;
            d = m, m = d.parentNode;
          }
          d = p;
        }
        n = a === -1 || c === -1 ? null : { start: a, end: c };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (Ju = { focusedElem: e, selectionRange: n }, Kl = !1, K = t; K !== null; ) if (t = K, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, K = e;
  else for (; K !== null; ) {
    t = K;
    try {
      var x = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (x !== null) {
            var w = x.memoizedProps, j = x.memoizedState, v = t.stateNode, g = v.getSnapshotBeforeUpdate(t.elementType === t.type ? w : Ht(t.type, w), j);
            v.__reactInternalSnapshotBeforeUpdate = g;
          }
          break;
        case 3:
          var y = t.stateNode.containerInfo;
          y.nodeType === 1 ? y.textContent = "" : y.nodeType === 9 && y.documentElement && y.removeChild(y.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(B(163));
      }
    } catch (b) {
      Pe(t, t.return, b);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, K = e;
      break;
    }
    K = t.return;
  }
  return x = xm, xm = !1, x;
}
function Li(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var o = r = r.next;
    do {
      if ((o.tag & e) === e) {
        var s = o.destroy;
        o.destroy = void 0, s !== void 0 && md(t, n, s);
      }
      o = o.next;
    } while (o !== r);
  }
}
function La(e, t) {
  if (t = t.updateQueue, t = t !== null ? t.lastEffect : null, t !== null) {
    var n = t = t.next;
    do {
      if ((n.tag & e) === e) {
        var r = n.create;
        n.destroy = r();
      }
      n = n.next;
    } while (n !== t);
  }
}
function gd(e) {
  var t = e.ref;
  if (t !== null) {
    var n = e.stateNode;
    switch (e.tag) {
      case 5:
        e = n;
        break;
      default:
        e = n;
    }
    typeof t == "function" ? t(e) : t.current = e;
  }
}
function Gx(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, Gx(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[ln], delete t[ns], delete t[nd], delete t[Sb], delete t[jb])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Kx(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function ym(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Kx(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function vd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = ql));
  else if (r !== 4 && (e = e.child, e !== null)) for (vd(e, t, n), e = e.sibling; e !== null; ) vd(e, t, n), e = e.sibling;
}
function xd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (xd(e, t, n), e = e.sibling; e !== null; ) xd(e, t, n), e = e.sibling;
}
var We = null, Wt = !1;
function Un(e, t, n) {
  for (n = n.child; n !== null; ) Xx(e, t, n), n = n.sibling;
}
function Xx(e, t, n) {
  if (un && typeof un.onCommitFiberUnmount == "function") try {
    un.onCommitFiberUnmount(_a, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      Ze || Ro(n, t);
    case 6:
      var r = We, o = Wt;
      We = null, Un(e, t, n), We = r, Wt = o, We !== null && (Wt ? (e = We, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : We.removeChild(n.stateNode));
      break;
    case 18:
      We !== null && (Wt ? (e = We, n = n.stateNode, e.nodeType === 8 ? Fc(e.parentNode, n) : e.nodeType === 1 && Fc(e, n), Qi(e)) : Fc(We, n.stateNode));
      break;
    case 4:
      r = We, o = Wt, We = n.stateNode.containerInfo, Wt = !0, Un(e, t, n), We = r, Wt = o;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Ze && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var s = o, l = s.destroy;
          s = s.tag, l !== void 0 && (s & 2 || s & 4) && md(n, t, l), o = o.next;
        } while (o !== r);
      }
      Un(e, t, n);
      break;
    case 1:
      if (!Ze && (Ro(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (a) {
        Pe(n, t, a);
      }
      Un(e, t, n);
      break;
    case 21:
      Un(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (Ze = (r = Ze) || n.memoizedState !== null, Un(e, t, n), Ze = r) : Un(e, t, n);
      break;
    default:
      Un(e, t, n);
  }
}
function wm(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new Lb()), t.forEach(function(r) {
      var o = Xb.bind(null, e, r);
      n.has(r) || (n.add(r), r.then(o, o));
    });
  }
}
function $t(e, t) {
  var n = t.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var o = n[r];
    try {
      var s = e, l = t, a = l;
      e: for (; a !== null; ) {
        switch (a.tag) {
          case 5:
            We = a.stateNode, Wt = !1;
            break e;
          case 3:
            We = a.stateNode.containerInfo, Wt = !0;
            break e;
          case 4:
            We = a.stateNode.containerInfo, Wt = !0;
            break e;
        }
        a = a.return;
      }
      if (We === null) throw Error(B(160));
      Xx(s, l, o), We = null, Wt = !1;
      var c = o.alternate;
      c !== null && (c.return = null), o.return = null;
    } catch (u) {
      Pe(o, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Yx(t, e), t = t.sibling;
}
function Yx(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if ($t(t, e), rn(e), r & 4) {
        try {
          Li(3, e, e.return), La(3, e);
        } catch (w) {
          Pe(e, e.return, w);
        }
        try {
          Li(5, e, e.return);
        } catch (w) {
          Pe(e, e.return, w);
        }
      }
      break;
    case 1:
      $t(t, e), rn(e), r & 512 && n !== null && Ro(n, n.return);
      break;
    case 5:
      if ($t(t, e), rn(e), r & 512 && n !== null && Ro(n, n.return), e.flags & 32) {
        var o = e.stateNode;
        try {
          Ki(o, "");
        } catch (w) {
          Pe(e, e.return, w);
        }
      }
      if (r & 4 && (o = e.stateNode, o != null)) {
        var s = e.memoizedProps, l = n !== null ? n.memoizedProps : s, a = e.type, c = e.updateQueue;
        if (e.updateQueue = null, c !== null) try {
          a === "input" && s.type === "radio" && s.name != null && vv(o, s), Bu(a, l);
          var u = Bu(a, s);
          for (l = 0; l < c.length; l += 2) {
            var f = c[l], d = c[l + 1];
            f === "style" ? jv(o, d) : f === "dangerouslySetInnerHTML" ? wv(o, d) : f === "children" ? Ki(o, d) : Cf(o, f, d, u);
          }
          switch (a) {
            case "input":
              Ou(o, s);
              break;
            case "textarea":
              xv(o, s);
              break;
            case "select":
              var m = o._wrapperState.wasMultiple;
              o._wrapperState.wasMultiple = !!s.multiple;
              var p = s.value;
              p != null ? Po(o, !!s.multiple, p, !1) : m !== !!s.multiple && (s.defaultValue != null ? Po(
                o,
                !!s.multiple,
                s.defaultValue,
                !0
              ) : Po(o, !!s.multiple, s.multiple ? [] : "", !1));
          }
          o[ns] = s;
        } catch (w) {
          Pe(e, e.return, w);
        }
      }
      break;
    case 6:
      if ($t(t, e), rn(e), r & 4) {
        if (e.stateNode === null) throw Error(B(162));
        o = e.stateNode, s = e.memoizedProps;
        try {
          o.nodeValue = s;
        } catch (w) {
          Pe(e, e.return, w);
        }
      }
      break;
    case 3:
      if ($t(t, e), rn(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Qi(t.containerInfo);
      } catch (w) {
        Pe(e, e.return, w);
      }
      break;
    case 4:
      $t(t, e), rn(e);
      break;
    case 13:
      $t(t, e), rn(e), o = e.child, o.flags & 8192 && (s = o.memoizedState !== null, o.stateNode.isHidden = s, !s || o.alternate !== null && o.alternate.memoizedState !== null || (rp = Ie())), r & 4 && wm(e);
      break;
    case 22:
      if (f = n !== null && n.memoizedState !== null, e.mode & 1 ? (Ze = (u = Ze) || f, $t(t, e), Ze = u) : $t(t, e), rn(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !f && e.mode & 1) for (K = e, f = e.child; f !== null; ) {
          for (d = K = f; K !== null; ) {
            switch (m = K, p = m.child, m.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                Li(4, m, m.return);
                break;
              case 1:
                Ro(m, m.return);
                var x = m.stateNode;
                if (typeof x.componentWillUnmount == "function") {
                  r = m, n = m.return;
                  try {
                    t = r, x.props = t.memoizedProps, x.state = t.memoizedState, x.componentWillUnmount();
                  } catch (w) {
                    Pe(r, n, w);
                  }
                }
                break;
              case 5:
                Ro(m, m.return);
                break;
              case 22:
                if (m.memoizedState !== null) {
                  jm(d);
                  continue;
                }
            }
            p !== null ? (p.return = m, K = p) : jm(d);
          }
          f = f.sibling;
        }
        e: for (f = null, d = e; ; ) {
          if (d.tag === 5) {
            if (f === null) {
              f = d;
              try {
                o = d.stateNode, u ? (s = o.style, typeof s.setProperty == "function" ? s.setProperty("display", "none", "important") : s.display = "none") : (a = d.stateNode, c = d.memoizedProps.style, l = c != null && c.hasOwnProperty("display") ? c.display : null, a.style.display = Sv("display", l));
              } catch (w) {
                Pe(e, e.return, w);
              }
            }
          } else if (d.tag === 6) {
            if (f === null) try {
              d.stateNode.nodeValue = u ? "" : d.memoizedProps;
            } catch (w) {
              Pe(e, e.return, w);
            }
          } else if ((d.tag !== 22 && d.tag !== 23 || d.memoizedState === null || d === e) && d.child !== null) {
            d.child.return = d, d = d.child;
            continue;
          }
          if (d === e) break e;
          for (; d.sibling === null; ) {
            if (d.return === null || d.return === e) break e;
            f === d && (f = null), d = d.return;
          }
          f === d && (f = null), d.sibling.return = d.return, d = d.sibling;
        }
      }
      break;
    case 19:
      $t(t, e), rn(e), r & 4 && wm(e);
      break;
    case 21:
      break;
    default:
      $t(
        t,
        e
      ), rn(e);
  }
}
function rn(e) {
  var t = e.flags;
  if (t & 2) {
    try {
      e: {
        for (var n = e.return; n !== null; ) {
          if (Kx(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(B(160));
      }
      switch (r.tag) {
        case 5:
          var o = r.stateNode;
          r.flags & 32 && (Ki(o, ""), r.flags &= -33);
          var s = ym(e);
          xd(e, s, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, a = ym(e);
          vd(e, a, l);
          break;
        default:
          throw Error(B(161));
      }
    } catch (c) {
      Pe(e, e.return, c);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function $b(e, t, n) {
  K = e, qx(e);
}
function qx(e, t, n) {
  for (var r = (e.mode & 1) !== 0; K !== null; ) {
    var o = K, s = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || Ys;
      if (!l) {
        var a = o.alternate, c = a !== null && a.memoizedState !== null || Ze;
        a = Ys;
        var u = Ze;
        if (Ys = l, (Ze = c) && !u) for (K = o; K !== null; ) l = K, c = l.child, l.tag === 22 && l.memoizedState !== null ? bm(o) : c !== null ? (c.return = l, K = c) : bm(o);
        for (; s !== null; ) K = s, qx(s), s = s.sibling;
        K = o, Ys = a, Ze = u;
      }
      Sm(e);
    } else o.subtreeFlags & 8772 && s !== null ? (s.return = o, K = s) : Sm(e);
  }
}
function Sm(e) {
  for (; K !== null; ) {
    var t = K;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Ze || La(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !Ze) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : Ht(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var s = t.updateQueue;
            s !== null && im(t, s, r);
            break;
          case 3:
            var l = t.updateQueue;
            if (l !== null) {
              if (n = null, t.child !== null) switch (t.child.tag) {
                case 5:
                  n = t.child.stateNode;
                  break;
                case 1:
                  n = t.child.stateNode;
              }
              im(t, l, n);
            }
            break;
          case 5:
            var a = t.stateNode;
            if (n === null && t.flags & 4) {
              n = a;
              var c = t.memoizedProps;
              switch (t.type) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  c.autoFocus && n.focus();
                  break;
                case "img":
                  c.src && (n.src = c.src);
              }
            }
            break;
          case 6:
            break;
          case 4:
            break;
          case 12:
            break;
          case 13:
            if (t.memoizedState === null) {
              var u = t.alternate;
              if (u !== null) {
                var f = u.memoizedState;
                if (f !== null) {
                  var d = f.dehydrated;
                  d !== null && Qi(d);
                }
              }
            }
            break;
          case 19:
          case 17:
          case 21:
          case 22:
          case 23:
          case 25:
            break;
          default:
            throw Error(B(163));
        }
        Ze || t.flags & 512 && gd(t);
      } catch (m) {
        Pe(t, t.return, m);
      }
    }
    if (t === e) {
      K = null;
      break;
    }
    if (n = t.sibling, n !== null) {
      n.return = t.return, K = n;
      break;
    }
    K = t.return;
  }
}
function jm(e) {
  for (; K !== null; ) {
    var t = K;
    if (t === e) {
      K = null;
      break;
    }
    var n = t.sibling;
    if (n !== null) {
      n.return = t.return, K = n;
      break;
    }
    K = t.return;
  }
}
function bm(e) {
  for (; K !== null; ) {
    var t = K;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            La(4, t);
          } catch (c) {
            Pe(t, n, c);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var o = t.return;
            try {
              r.componentDidMount();
            } catch (c) {
              Pe(t, o, c);
            }
          }
          var s = t.return;
          try {
            gd(t);
          } catch (c) {
            Pe(t, s, c);
          }
          break;
        case 5:
          var l = t.return;
          try {
            gd(t);
          } catch (c) {
            Pe(t, l, c);
          }
      }
    } catch (c) {
      Pe(t, t.return, c);
    }
    if (t === e) {
      K = null;
      break;
    }
    var a = t.sibling;
    if (a !== null) {
      a.return = t.return, K = a;
      break;
    }
    K = t.return;
  }
}
var Vb = Math.ceil, la = Mn.ReactCurrentDispatcher, tp = Mn.ReactCurrentOwner, Mt = Mn.ReactCurrentBatchConfig, ce = 0, Be = null, Te = null, Ge = 0, xt = 0, No = wr(0), Ae = 0, as = null, Vr = 0, za = 0, np = 0, zi = null, at = null, rp = 0, Uo = 1 / 0, wn = null, aa = !1, yd = null, lr = null, qs = !1, er = null, ca = 0, $i = 0, wd = null, kl = -1, El = 0;
function rt() {
  return ce & 6 ? Ie() : kl !== -1 ? kl : kl = Ie();
}
function ar(e) {
  return e.mode & 1 ? ce & 2 && Ge !== 0 ? Ge & -Ge : Cb.transition !== null ? (El === 0 && (El = Mv()), El) : (e = fe, e !== 0 || (e = window.event, e = e === void 0 ? 16 : Vv(e.type)), e) : 1;
}
function Yt(e, t, n, r) {
  if (50 < $i) throw $i = 0, wd = null, Error(B(185));
  ws(e, n, r), (!(ce & 2) || e !== Be) && (e === Be && (!(ce & 2) && (za |= n), Ae === 4 && Qn(e, Ge)), ft(e, r), n === 1 && ce === 0 && !(t.mode & 1) && (Uo = Ie() + 500, Fa && Sr()));
}
function ft(e, t) {
  var n = e.callbackNode;
  C0(e, t);
  var r = Gl(e, e === Be ? Ge : 0);
  if (r === 0) n !== null && Th(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Th(n), t === 1) e.tag === 0 ? bb(Cm.bind(null, e)) : sx(Cm.bind(null, e)), yb(function() {
      !(ce & 6) && Sr();
    }), n = null;
    else {
      switch (Fv(r)) {
        case 1:
          n = Pf;
          break;
        case 4:
          n = Tv;
          break;
        case 16:
          n = Wl;
          break;
        case 536870912:
          n = Dv;
          break;
        default:
          n = Wl;
      }
      n = oy(n, Qx.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Qx(e, t) {
  if (kl = -1, El = 0, ce & 6) throw Error(B(327));
  var n = e.callbackNode;
  if (Mo() && e.callbackNode !== n) return null;
  var r = Gl(e, e === Be ? Ge : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = ua(e, r);
  else {
    t = r;
    var o = ce;
    ce |= 2;
    var s = Jx();
    (Be !== e || Ge !== t) && (wn = null, Uo = Ie() + 500, Ar(e, t));
    do
      try {
        Ub();
        break;
      } catch (a) {
        Zx(e, a);
      }
    while (!0);
    Bf(), la.current = s, ce = o, Te !== null ? t = 0 : (Be = null, Ge = 0, t = Ae);
  }
  if (t !== 0) {
    if (t === 2 && (o = Ku(e), o !== 0 && (r = o, t = Sd(e, o))), t === 1) throw n = as, Ar(e, 0), Qn(e, r), ft(e, Ie()), n;
    if (t === 6) Qn(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !Bb(o) && (t = ua(e, r), t === 2 && (s = Ku(e), s !== 0 && (r = s, t = Sd(e, s))), t === 1)) throw n = as, Ar(e, 0), Qn(e, r), ft(e, Ie()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(B(345));
        case 2:
          Pr(e, at, wn);
          break;
        case 3:
          if (Qn(e, r), (r & 130023424) === r && (t = rp + 500 - Ie(), 10 < t)) {
            if (Gl(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              rt(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = td(Pr.bind(null, e, at, wn), t);
            break;
          }
          Pr(e, at, wn);
          break;
        case 4:
          if (Qn(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, o = -1; 0 < r; ) {
            var l = 31 - Xt(r);
            s = 1 << l, l = t[l], l > o && (o = l), r &= ~s;
          }
          if (r = o, r = Ie() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * Vb(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = td(Pr.bind(null, e, at, wn), r);
            break;
          }
          Pr(e, at, wn);
          break;
        case 5:
          Pr(e, at, wn);
          break;
        default:
          throw Error(B(329));
      }
    }
  }
  return ft(e, Ie()), e.callbackNode === n ? Qx.bind(null, e) : null;
}
function Sd(e, t) {
  var n = zi;
  return e.current.memoizedState.isDehydrated && (Ar(e, t).flags |= 256), e = ua(e, t), e !== 2 && (t = at, at = n, t !== null && jd(t)), e;
}
function jd(e) {
  at === null ? at = e : at.push.apply(at, e);
}
function Bb(e) {
  for (var t = e; ; ) {
    if (t.flags & 16384) {
      var n = t.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var o = n[r], s = o.getSnapshot;
        o = o.value;
        try {
          if (!Qt(s(), o)) return !1;
        } catch {
          return !1;
        }
      }
    }
    if (n = t.child, t.subtreeFlags & 16384 && n !== null) n.return = t, t = n;
    else {
      if (t === e) break;
      for (; t.sibling === null; ) {
        if (t.return === null || t.return === e) return !0;
        t = t.return;
      }
      t.sibling.return = t.return, t = t.sibling;
    }
  }
  return !0;
}
function Qn(e, t) {
  for (t &= ~np, t &= ~za, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - Xt(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function Cm(e) {
  if (ce & 6) throw Error(B(327));
  Mo();
  var t = Gl(e, 0);
  if (!(t & 1)) return ft(e, Ie()), null;
  var n = ua(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = Ku(e);
    r !== 0 && (t = r, n = Sd(e, r));
  }
  if (n === 1) throw n = as, Ar(e, 0), Qn(e, t), ft(e, Ie()), n;
  if (n === 6) throw Error(B(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, Pr(e, at, wn), ft(e, Ie()), null;
}
function op(e, t) {
  var n = ce;
  ce |= 1;
  try {
    return e(t);
  } finally {
    ce = n, ce === 0 && (Uo = Ie() + 500, Fa && Sr());
  }
}
function Br(e) {
  er !== null && er.tag === 0 && !(ce & 6) && Mo();
  var t = ce;
  ce |= 1;
  var n = Mt.transition, r = fe;
  try {
    if (Mt.transition = null, fe = 1, e) return e();
  } finally {
    fe = r, Mt.transition = n, ce = t, !(ce & 6) && Sr();
  }
}
function ip() {
  xt = No.current, je(No);
}
function Ar(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, xb(n)), Te !== null) for (n = Te.return; n !== null; ) {
    var r = n;
    switch (zf(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Ql();
        break;
      case 3:
        Bo(), je(ut), je(et), Xf();
        break;
      case 5:
        Kf(r);
        break;
      case 4:
        Bo();
        break;
      case 13:
        je(Ee);
        break;
      case 19:
        je(Ee);
        break;
      case 10:
        Hf(r.type._context);
        break;
      case 22:
      case 23:
        ip();
    }
    n = n.return;
  }
  if (Be = e, Te = e = cr(e.current, null), Ge = xt = t, Ae = 0, as = null, np = za = Vr = 0, at = zi = null, Dr !== null) {
    for (t = 0; t < Dr.length; t++) if (n = Dr[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var o = r.next, s = n.pending;
      if (s !== null) {
        var l = s.next;
        s.next = o, r.next = l;
      }
      n.pending = r;
    }
    Dr = null;
  }
  return e;
}
function Zx(e, t) {
  do {
    var n = Te;
    try {
      if (Bf(), jl.current = sa, ia) {
        for (var r = Re.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        ia = !1;
      }
      if ($r = 0, ze = De = Re = null, Oi = !1, is = 0, tp.current = null, n === null || n.return === null) {
        Ae = 1, as = t, Te = null;
        break;
      }
      e: {
        var s = e, l = n.return, a = n, c = t;
        if (t = Ge, a.flags |= 32768, c !== null && typeof c == "object" && typeof c.then == "function") {
          var u = c, f = a, d = f.tag;
          if (!(f.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var m = f.alternate;
            m ? (f.updateQueue = m.updateQueue, f.memoizedState = m.memoizedState, f.lanes = m.lanes) : (f.updateQueue = null, f.memoizedState = null);
          }
          var p = dm(l);
          if (p !== null) {
            p.flags &= -257, fm(p, l, a, s, t), p.mode & 1 && um(s, u, t), t = p, c = u;
            var x = t.updateQueue;
            if (x === null) {
              var w = /* @__PURE__ */ new Set();
              w.add(c), t.updateQueue = w;
            } else x.add(c);
            break e;
          } else {
            if (!(t & 1)) {
              um(s, u, t), sp();
              break e;
            }
            c = Error(B(426));
          }
        } else if (ke && a.mode & 1) {
          var j = dm(l);
          if (j !== null) {
            !(j.flags & 65536) && (j.flags |= 256), fm(j, l, a, s, t), $f(Ho(c, a));
            break e;
          }
        }
        s = c = Ho(c, a), Ae !== 4 && (Ae = 2), zi === null ? zi = [s] : zi.push(s), s = l;
        do {
          switch (s.tag) {
            case 3:
              s.flags |= 65536, t &= -t, s.lanes |= t;
              var v = Fx(s, c, t);
              om(s, v);
              break e;
            case 1:
              a = c;
              var g = s.type, y = s.stateNode;
              if (!(s.flags & 128) && (typeof g.getDerivedStateFromError == "function" || y !== null && typeof y.componentDidCatch == "function" && (lr === null || !lr.has(y)))) {
                s.flags |= 65536, t &= -t, s.lanes |= t;
                var b = Ax(s, a, t);
                om(s, b);
                break e;
              }
          }
          s = s.return;
        } while (s !== null);
      }
      ty(n);
    } catch (C) {
      t = C, Te === n && n !== null && (Te = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Jx() {
  var e = la.current;
  return la.current = sa, e === null ? sa : e;
}
function sp() {
  (Ae === 0 || Ae === 3 || Ae === 2) && (Ae = 4), Be === null || !(Vr & 268435455) && !(za & 268435455) || Qn(Be, Ge);
}
function ua(e, t) {
  var n = ce;
  ce |= 2;
  var r = Jx();
  (Be !== e || Ge !== t) && (wn = null, Ar(e, t));
  do
    try {
      Hb();
      break;
    } catch (o) {
      Zx(e, o);
    }
  while (!0);
  if (Bf(), ce = n, la.current = r, Te !== null) throw Error(B(261));
  return Be = null, Ge = 0, Ae;
}
function Hb() {
  for (; Te !== null; ) ey(Te);
}
function Ub() {
  for (; Te !== null && !m0(); ) ey(Te);
}
function ey(e) {
  var t = ry(e.alternate, e, xt);
  e.memoizedProps = e.pendingProps, t === null ? ty(e) : Te = t, tp.current = null;
}
function ty(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = Ob(n, t), n !== null) {
        n.flags &= 32767, Te = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Ae = 6, Te = null;
        return;
      }
    } else if (n = Ab(n, t, xt), n !== null) {
      Te = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      Te = t;
      return;
    }
    Te = t = e;
  } while (t !== null);
  Ae === 0 && (Ae = 5);
}
function Pr(e, t, n) {
  var r = fe, o = Mt.transition;
  try {
    Mt.transition = null, fe = 1, Wb(e, t, n, r);
  } finally {
    Mt.transition = o, fe = r;
  }
  return null;
}
function Wb(e, t, n, r) {
  do
    Mo();
  while (er !== null);
  if (ce & 6) throw Error(B(327));
  n = e.finishedWork;
  var o = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(B(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var s = n.lanes | n.childLanes;
  if (k0(e, s), e === Be && (Te = Be = null, Ge = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || qs || (qs = !0, oy(Wl, function() {
    return Mo(), null;
  })), s = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || s) {
    s = Mt.transition, Mt.transition = null;
    var l = fe;
    fe = 1;
    var a = ce;
    ce |= 4, tp.current = null, zb(e, n), Yx(n, e), db(Ju), Kl = !!Zu, Ju = Zu = null, e.current = n, $b(n), g0(), ce = a, fe = l, Mt.transition = s;
  } else e.current = n;
  if (qs && (qs = !1, er = e, ca = o), s = e.pendingLanes, s === 0 && (lr = null), y0(n.stateNode), ft(e, Ie()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (aa) throw aa = !1, e = yd, yd = null, e;
  return ca & 1 && e.tag !== 0 && Mo(), s = e.pendingLanes, s & 1 ? e === wd ? $i++ : ($i = 0, wd = e) : $i = 0, Sr(), null;
}
function Mo() {
  if (er !== null) {
    var e = Fv(ca), t = Mt.transition, n = fe;
    try {
      if (Mt.transition = null, fe = 16 > e ? 16 : e, er === null) var r = !1;
      else {
        if (e = er, er = null, ca = 0, ce & 6) throw Error(B(331));
        var o = ce;
        for (ce |= 4, K = e.current; K !== null; ) {
          var s = K, l = s.child;
          if (K.flags & 16) {
            var a = s.deletions;
            if (a !== null) {
              for (var c = 0; c < a.length; c++) {
                var u = a[c];
                for (K = u; K !== null; ) {
                  var f = K;
                  switch (f.tag) {
                    case 0:
                    case 11:
                    case 15:
                      Li(8, f, s);
                  }
                  var d = f.child;
                  if (d !== null) d.return = f, K = d;
                  else for (; K !== null; ) {
                    f = K;
                    var m = f.sibling, p = f.return;
                    if (Gx(f), f === u) {
                      K = null;
                      break;
                    }
                    if (m !== null) {
                      m.return = p, K = m;
                      break;
                    }
                    K = p;
                  }
                }
              }
              var x = s.alternate;
              if (x !== null) {
                var w = x.child;
                if (w !== null) {
                  x.child = null;
                  do {
                    var j = w.sibling;
                    w.sibling = null, w = j;
                  } while (w !== null);
                }
              }
              K = s;
            }
          }
          if (s.subtreeFlags & 2064 && l !== null) l.return = s, K = l;
          else e: for (; K !== null; ) {
            if (s = K, s.flags & 2048) switch (s.tag) {
              case 0:
              case 11:
              case 15:
                Li(9, s, s.return);
            }
            var v = s.sibling;
            if (v !== null) {
              v.return = s.return, K = v;
              break e;
            }
            K = s.return;
          }
        }
        var g = e.current;
        for (K = g; K !== null; ) {
          l = K;
          var y = l.child;
          if (l.subtreeFlags & 2064 && y !== null) y.return = l, K = y;
          else e: for (l = g; K !== null; ) {
            if (a = K, a.flags & 2048) try {
              switch (a.tag) {
                case 0:
                case 11:
                case 15:
                  La(9, a);
              }
            } catch (C) {
              Pe(a, a.return, C);
            }
            if (a === l) {
              K = null;
              break e;
            }
            var b = a.sibling;
            if (b !== null) {
              b.return = a.return, K = b;
              break e;
            }
            K = a.return;
          }
        }
        if (ce = o, Sr(), un && typeof un.onPostCommitFiberRoot == "function") try {
          un.onPostCommitFiberRoot(_a, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      fe = n, Mt.transition = t;
    }
  }
  return !1;
}
function km(e, t, n) {
  t = Ho(n, t), t = Fx(e, t, 1), e = sr(e, t, 1), t = rt(), e !== null && (ws(e, 1, t), ft(e, t));
}
function Pe(e, t, n) {
  if (e.tag === 3) km(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      km(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (lr === null || !lr.has(r))) {
        e = Ho(n, e), e = Ax(t, e, 1), t = sr(t, e, 1), e = rt(), t !== null && (ws(t, 1, e), ft(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function Gb(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = rt(), e.pingedLanes |= e.suspendedLanes & n, Be === e && (Ge & n) === n && (Ae === 4 || Ae === 3 && (Ge & 130023424) === Ge && 500 > Ie() - rp ? Ar(e, 0) : np |= n), ft(e, t);
}
function ny(e, t) {
  t === 0 && (e.mode & 1 ? (t = $s, $s <<= 1, !($s & 130023424) && ($s = 4194304)) : t = 1);
  var n = rt();
  e = Nn(e, t), e !== null && (ws(e, t, n), ft(e, n));
}
function Kb(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), ny(e, n);
}
function Xb(e, t) {
  var n = 0;
  switch (e.tag) {
    case 13:
      var r = e.stateNode, o = e.memoizedState;
      o !== null && (n = o.retryLane);
      break;
    case 19:
      r = e.stateNode;
      break;
    default:
      throw Error(B(314));
  }
  r !== null && r.delete(t), ny(e, n);
}
var ry;
ry = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || ut.current) ct = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return ct = !1, Fb(e, t, n);
    ct = !!(e.flags & 131072);
  }
  else ct = !1, ke && t.flags & 1048576 && lx(t, ea, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      Cl(e, t), e = t.pendingProps;
      var o = zo(t, et.current);
      Do(t, n), o = qf(null, t, r, e, o, n);
      var s = Qf();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, dt(r) ? (s = !0, Zl(t)) : s = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Wf(t), o.updater = Oa, t.stateNode = o, o._reactInternals = t, ad(t, r, e, n), t = dd(null, t, r, !0, s, n)) : (t.tag = 0, ke && s && Lf(t), nt(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch (Cl(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = qb(r), e = Ht(r, e), o) {
          case 0:
            t = ud(null, t, r, e, n);
            break e;
          case 1:
            t = mm(null, t, r, e, n);
            break e;
          case 11:
            t = pm(null, t, r, e, n);
            break e;
          case 14:
            t = hm(null, t, r, Ht(r.type, e), n);
            break e;
        }
        throw Error(B(
          306,
          r,
          ""
        ));
      }
      return t;
    case 0:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), ud(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), mm(e, t, r, o, n);
    case 3:
      e: {
        if ($x(t), e === null) throw Error(B(387));
        r = t.pendingProps, s = t.memoizedState, o = s.element, px(e, t), ra(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, s.isDehydrated) if (s = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = s, t.memoizedState = s, t.flags & 256) {
          o = Ho(Error(B(423)), t), t = gm(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Ho(Error(B(424)), t), t = gm(e, t, r, n, o);
          break e;
        } else for (wt = ir(t.stateNode.containerInfo.firstChild), St = t, ke = !0, Gt = null, n = dx(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if ($o(), r === o) {
            t = Pn(e, t, n);
            break e;
          }
          nt(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return hx(t), e === null && id(t), r = t.type, o = t.pendingProps, s = e !== null ? e.memoizedProps : null, l = o.children, ed(r, o) ? l = null : s !== null && ed(r, s) && (t.flags |= 32), zx(e, t), nt(e, t, l, n), t.child;
    case 6:
      return e === null && id(t), null;
    case 13:
      return Vx(e, t, n);
    case 4:
      return Gf(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Vo(t, null, r, n) : nt(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), pm(e, t, r, o, n);
    case 7:
      return nt(e, t, t.pendingProps, n), t.child;
    case 8:
      return nt(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return nt(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, s = t.memoizedProps, l = o.value, ye(ta, r._currentValue), r._currentValue = l, s !== null) if (Qt(s.value, l)) {
          if (s.children === o.children && !ut.current) {
            t = Pn(e, t, n);
            break e;
          }
        } else for (s = t.child, s !== null && (s.return = t); s !== null; ) {
          var a = s.dependencies;
          if (a !== null) {
            l = s.child;
            for (var c = a.firstContext; c !== null; ) {
              if (c.context === r) {
                if (s.tag === 1) {
                  c = kn(-1, n & -n), c.tag = 2;
                  var u = s.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var f = u.pending;
                    f === null ? c.next = c : (c.next = f.next, f.next = c), u.pending = c;
                  }
                }
                s.lanes |= n, c = s.alternate, c !== null && (c.lanes |= n), sd(
                  s.return,
                  n,
                  t
                ), a.lanes |= n;
                break;
              }
              c = c.next;
            }
          } else if (s.tag === 10) l = s.type === t.type ? null : s.child;
          else if (s.tag === 18) {
            if (l = s.return, l === null) throw Error(B(341));
            l.lanes |= n, a = l.alternate, a !== null && (a.lanes |= n), sd(l, n, t), l = s.sibling;
          } else l = s.child;
          if (l !== null) l.return = s;
          else for (l = s; l !== null; ) {
            if (l === t) {
              l = null;
              break;
            }
            if (s = l.sibling, s !== null) {
              s.return = l.return, l = s;
              break;
            }
            l = l.return;
          }
          s = l;
        }
        nt(e, t, o.children, n), t = t.child;
      }
      return t;
    case 9:
      return o = t.type, r = t.pendingProps.children, Do(t, n), o = Ft(o), r = r(o), t.flags |= 1, nt(e, t, r, n), t.child;
    case 14:
      return r = t.type, o = Ht(r, t.pendingProps), o = Ht(r.type, o), hm(e, t, r, o, n);
    case 15:
      return Ox(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), Cl(e, t), t.tag = 1, dt(r) ? (e = !0, Zl(t)) : e = !1, Do(t, n), Mx(t, r, o), ad(t, r, o, n), dd(null, t, r, !0, e, n);
    case 19:
      return Bx(e, t, n);
    case 22:
      return Lx(e, t, n);
  }
  throw Error(B(156, t.tag));
};
function oy(e, t) {
  return Iv(e, t);
}
function Yb(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Tt(e, t, n, r) {
  return new Yb(e, t, n, r);
}
function lp(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function qb(e) {
  if (typeof e == "function") return lp(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === Ef) return 11;
    if (e === Rf) return 14;
  }
  return 2;
}
function cr(e, t) {
  var n = e.alternate;
  return n === null ? (n = Tt(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Rl(e, t, n, r, o, s) {
  var l = 2;
  if (r = e, typeof e == "function") lp(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case xo:
      return Or(n.children, o, s, t);
    case kf:
      l = 8, o |= 8;
      break;
    case Tu:
      return e = Tt(12, n, t, o | 2), e.elementType = Tu, e.lanes = s, e;
    case Du:
      return e = Tt(13, n, t, o), e.elementType = Du, e.lanes = s, e;
    case Mu:
      return e = Tt(19, n, t, o), e.elementType = Mu, e.lanes = s, e;
    case hv:
      return $a(n, o, s, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case fv:
          l = 10;
          break e;
        case pv:
          l = 9;
          break e;
        case Ef:
          l = 11;
          break e;
        case Rf:
          l = 14;
          break e;
        case Gn:
          l = 16, r = null;
          break e;
      }
      throw Error(B(130, e == null ? e : typeof e, ""));
  }
  return t = Tt(l, n, t, o), t.elementType = e, t.type = r, t.lanes = s, t;
}
function Or(e, t, n, r) {
  return e = Tt(7, e, r, t), e.lanes = n, e;
}
function $a(e, t, n, r) {
  return e = Tt(22, e, r, t), e.elementType = hv, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function Hc(e, t, n) {
  return e = Tt(6, e, null, t), e.lanes = n, e;
}
function Uc(e, t, n) {
  return t = Tt(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function Qb(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = Cc(0), this.expirationTimes = Cc(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Cc(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function ap(e, t, n, r, o, s, l, a, c) {
  return e = new Qb(e, t, n, a, c), t === 1 ? (t = 1, s === !0 && (t |= 8)) : t = 0, s = Tt(3, null, null, t), e.current = s, s.stateNode = e, s.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Wf(s), e;
}
function Zb(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: vo, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function iy(e) {
  if (!e) return hr;
  e = e._reactInternals;
  e: {
    if (qr(e) !== e || e.tag !== 1) throw Error(B(170));
    var t = e;
    do {
      switch (t.tag) {
        case 3:
          t = t.stateNode.context;
          break e;
        case 1:
          if (dt(t.type)) {
            t = t.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      t = t.return;
    } while (t !== null);
    throw Error(B(171));
  }
  if (e.tag === 1) {
    var n = e.type;
    if (dt(n)) return ix(e, n, t);
  }
  return t;
}
function sy(e, t, n, r, o, s, l, a, c) {
  return e = ap(n, r, !0, e, o, s, l, a, c), e.context = iy(null), n = e.current, r = rt(), o = ar(n), s = kn(r, o), s.callback = t ?? null, sr(n, s, o), e.current.lanes = o, ws(e, o, r), ft(e, r), e;
}
function Va(e, t, n, r) {
  var o = t.current, s = rt(), l = ar(o);
  return n = iy(n), t.context === null ? t.context = n : t.pendingContext = n, t = kn(s, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = sr(o, t, l), e !== null && (Yt(e, o, l, s), Sl(e, o, l)), l;
}
function da(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function Em(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function cp(e, t) {
  Em(e, t), (e = e.alternate) && Em(e, t);
}
function Jb() {
  return null;
}
var ly = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function up(e) {
  this._internalRoot = e;
}
Ba.prototype.render = up.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(B(409));
  Va(e, t, null, null);
};
Ba.prototype.unmount = up.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Br(function() {
      Va(null, e, null, null);
    }), t[Rn] = null;
  }
};
function Ba(e) {
  this._internalRoot = e;
}
Ba.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = Lv();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < qn.length && t !== 0 && t < qn[n].priority; n++) ;
    qn.splice(n, 0, e), n === 0 && $v(e);
  }
};
function dp(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ha(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function Rm() {
}
function eC(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var s = r;
      r = function() {
        var u = da(l);
        s.call(u);
      };
    }
    var l = sy(t, r, e, 0, null, !1, !1, "", Rm);
    return e._reactRootContainer = l, e[Rn] = l.current, es(e.nodeType === 8 ? e.parentNode : e), Br(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var a = r;
    r = function() {
      var u = da(c);
      a.call(u);
    };
  }
  var c = ap(e, 0, !1, null, null, !1, !1, "", Rm);
  return e._reactRootContainer = c, e[Rn] = c.current, es(e.nodeType === 8 ? e.parentNode : e), Br(function() {
    Va(t, c, n, r);
  }), c;
}
function Ua(e, t, n, r, o) {
  var s = n._reactRootContainer;
  if (s) {
    var l = s;
    if (typeof o == "function") {
      var a = o;
      o = function() {
        var c = da(l);
        a.call(c);
      };
    }
    Va(t, l, e, o);
  } else l = eC(n, t, e, o, r);
  return da(l);
}
Av = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = _i(t.pendingLanes);
        n !== 0 && (_f(t, n | 1), ft(t, Ie()), !(ce & 6) && (Uo = Ie() + 500, Sr()));
      }
      break;
    case 13:
      Br(function() {
        var r = Nn(e, 1);
        if (r !== null) {
          var o = rt();
          Yt(r, e, 1, o);
        }
      }), cp(e, 1);
  }
};
If = function(e) {
  if (e.tag === 13) {
    var t = Nn(e, 134217728);
    if (t !== null) {
      var n = rt();
      Yt(t, e, 134217728, n);
    }
    cp(e, 134217728);
  }
};
Ov = function(e) {
  if (e.tag === 13) {
    var t = ar(e), n = Nn(e, t);
    if (n !== null) {
      var r = rt();
      Yt(n, e, t, r);
    }
    cp(e, t);
  }
};
Lv = function() {
  return fe;
};
zv = function(e, t) {
  var n = fe;
  try {
    return fe = e, t();
  } finally {
    fe = n;
  }
};
Uu = function(e, t, n) {
  switch (t) {
    case "input":
      if (Ou(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Ma(r);
            if (!o) throw Error(B(90));
            gv(r), Ou(r, o);
          }
        }
      }
      break;
    case "textarea":
      xv(e, n);
      break;
    case "select":
      t = n.value, t != null && Po(e, !!n.multiple, t, !1);
  }
};
kv = op;
Ev = Br;
var tC = { usingClientEntryPoint: !1, Events: [js, jo, Ma, bv, Cv, op] }, gi = { findFiberByHostInstance: Tr, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, nC = { bundleType: gi.bundleType, version: gi.version, rendererPackageName: gi.rendererPackageName, rendererConfig: gi.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Mn.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Pv(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: gi.findFiberByHostInstance || Jb, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Qs = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Qs.isDisabled && Qs.supportsFiber) try {
    _a = Qs.inject(nC), un = Qs;
  } catch {
  }
}
Ct.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = tC;
Ct.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!dp(t)) throw Error(B(200));
  return Zb(e, t, null, n);
};
Ct.createRoot = function(e, t) {
  if (!dp(e)) throw Error(B(299));
  var n = !1, r = "", o = ly;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = ap(e, 1, !1, null, null, n, !1, r, o), e[Rn] = t.current, es(e.nodeType === 8 ? e.parentNode : e), new up(t);
};
Ct.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(B(188)) : (e = Object.keys(e).join(","), Error(B(268, e)));
  return e = Pv(t), e = e === null ? null : e.stateNode, e;
};
Ct.flushSync = function(e) {
  return Br(e);
};
Ct.hydrate = function(e, t, n) {
  if (!Ha(t)) throw Error(B(200));
  return Ua(null, e, t, !0, n);
};
Ct.hydrateRoot = function(e, t, n) {
  if (!dp(e)) throw Error(B(405));
  var r = n != null && n.hydratedSources || null, o = !1, s = "", l = ly;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (s = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = sy(t, null, e, 1, n ?? null, o, !1, s, l), e[Rn] = t.current, es(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
    n,
    o
  );
  return new Ba(t);
};
Ct.render = function(e, t, n) {
  if (!Ha(t)) throw Error(B(200));
  return Ua(null, e, t, !1, n);
};
Ct.unmountComponentAtNode = function(e) {
  if (!Ha(e)) throw Error(B(40));
  return e._reactRootContainer ? (Br(function() {
    Ua(null, null, e, !1, function() {
      e._reactRootContainer = null, e[Rn] = null;
    });
  }), !0) : !1;
};
Ct.unstable_batchedUpdates = op;
Ct.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ha(n)) throw Error(B(200));
  if (e == null || e._reactInternals === void 0) throw Error(B(38));
  return Ua(e, t, n, !1, r);
};
Ct.version = "18.3.1-next-f1338f8080-20240426";
function ay() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(ay);
    } catch (e) {
      console.error(e);
    }
}
ay(), av.exports = Ct;
var Dt = av.exports, cy = !!(typeof window < "u" && window.document && window.document.createElement), rC = Object.defineProperty, Jo = (e, t) => rC(e, "name", { value: t, configurable: !0 });
function ve(e, t, { checkForDefaultPrevented: n = !0 } = {}) {
  return /* @__PURE__ */ Jo(function(o) {
    if (e == null || e(o), n === !1 || !o || !o.defaultPrevented)
      return t == null ? void 0 : t(o);
  }, "handleEvent");
}
Jo(ve, "composeEventHandlers");
function oC(e) {
  var t;
  if (!cy)
    throw new Error("Cannot access window outside of the DOM");
  return ((t = e == null ? void 0 : e.ownerDocument) == null ? void 0 : t.defaultView) ?? window;
}
Jo(oC, "getOwnerWindow");
function bd(e) {
  if (!cy)
    throw new Error("Cannot access document outside of the DOM");
  return (e == null ? void 0 : e.ownerDocument) ?? document;
}
Jo(bd, "getOwnerDocument");
function uy(e, t = !1) {
  const { activeElement: n } = bd(e);
  if (!(n != null && n.nodeName))
    return null;
  if (dy(n) && n.contentDocument)
    return uy(n.contentDocument.body, t);
  if (t) {
    const r = n.getAttribute("aria-activedescendant");
    if (r) {
      const o = bd(n).getElementById(r);
      if (o)
        return o;
    }
  }
  return n;
}
Jo(uy, "getActiveElement");
function dy(e) {
  return e.tagName === "IFRAME";
}
Jo(dy, "isFrame");
var iC = Object.defineProperty, It = (e, t) => iC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function sC(e, t) {
  const n = h.createContext(t);
  n.displayName = e + "Context";
  const r = /* @__PURE__ */ It((s) => {
    const { children: l, ...a } = s, c = h.useMemo(() => a, Object.values(a));
    return /* @__PURE__ */ i.jsx(n.Provider, { value: c, children: l });
  }, "Provider");
  r.displayName = e + "Provider";
  function o(s, l = {}) {
    const { optional: a = !1 } = l, c = h.useContext(n);
    if (c) return c;
    if (t !== void 0) return t;
    if (!a)
      throw new Error(`\`${s}\` must be used within \`${e}\``);
  }
  return It(o, "useContext"), [r, o];
}
It(sC, "createContext");
// @__NO_SIDE_EFFECTS__
function jr(e, t = []) {
  let n = [];
  function r(s, l) {
    const a = h.createContext(l);
    a.displayName = s + "Context";
    const c = n.length;
    n = [...n, l];
    const u = /* @__PURE__ */ It((d) => {
      var v;
      const { scope: m, children: p, ...x } = d, w = ((v = m == null ? void 0 : m[e]) == null ? void 0 : v[c]) || a, j = h.useMemo(() => x, Object.values(x));
      return /* @__PURE__ */ i.jsx(w.Provider, { value: j, children: p });
    }, "Provider");
    u.displayName = s + "Provider";
    function f(d, m, p = {}) {
      var v;
      const { optional: x = !1 } = p, w = ((v = m == null ? void 0 : m[e]) == null ? void 0 : v[c]) || a, j = h.useContext(w);
      if (j) return j;
      if (l !== void 0) return l;
      if (!x)
        throw new Error(`\`${d}\` must be used within \`${s}\``);
    }
    return It(f, "useContext"), [u, f];
  }
  It(r, "createContext");
  const o = /* @__PURE__ */ It(() => {
    const s = n.map((l) => h.createContext(l));
    return /* @__PURE__ */ It(function(a) {
      const c = (a == null ? void 0 : a[e]) || s;
      return h.useMemo(
        () => ({ [`__scope${e}`]: { ...a, [e]: c } }),
        [a, c]
      );
    }, "useScope");
  }, "createScope");
  return o.scopeName = e, [r, fy(o, ...t)];
}
It(jr, "createContextScope");
function fy(...e) {
  const t = e[0];
  if (e.length === 1) return t;
  const n = /* @__PURE__ */ It(() => {
    const r = e.map((o) => ({
      useScope: o(),
      scopeName: o.scopeName
    }));
    return /* @__PURE__ */ It(function(s) {
      const l = r.reduce((a, { useScope: c, scopeName: u }) => {
        const d = c(s)[`__scope${u}`];
        return { ...a, ...d };
      }, {});
      return h.useMemo(() => ({ [`__scope${t.scopeName}`]: l }), [l]);
    }, "useComposedScopes");
  }, "createScope");
  return n.scopeName = t.scopeName, n;
}
It(fy, "composeContextScopes");
var lC = Object.defineProperty, fp = (e, t) => lC(e, "name", { value: t, configurable: !0 });
function Cd(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
fp(Cd, "setRef");
function Hr(...e) {
  return (t) => {
    let n = !1;
    const r = e.map((o) => {
      const s = Cd(o, t);
      return !n && typeof s == "function" && (n = !0), s;
    });
    if (n)
      return () => {
        for (let o = 0; o < r.length; o++) {
          const s = r[o];
          typeof s == "function" ? s() : Cd(e[o], null);
        }
      };
  };
}
fp(Hr, "composeRefs");
function we(...e) {
  return h.useCallback(Hr(...e), e);
}
fp(we, "useComposedRefs");
var aC = Object.defineProperty, py = (e, t) => aC(e, "name", { value: t, configurable: !0 });
function cC(e) {
  return !(!e || {}.toString.call(e) !== "[object Function]");
}
py(cC, "isFunction");
function hy(e) {
  return typeof e == "object" && e !== null && "then" in e;
}
py(hy, "isPromiseLike");
var uC = Object.defineProperty, my = (e, t) => uC(e, "name", { value: t, configurable: !0 }), Nm = hn[" use ".trim().toString()], dC = Symbol.for("react.lazy");
function pp(e) {
  return e != null && typeof e == "object" && "$$typeof" in e && e.$$typeof === dC && "_payload" in e && hy(e._payload);
}
my(pp, "isLazyComponent");
function gy(e) {
  let t = e;
  for (; pp(t) && typeof Nm == "function"; )
    t = Nm(t._payload);
  return t;
}
my(gy, "useUnwrappedLazy");
var fC = Object.defineProperty, mn = (e, t) => fC(e, "name", { value: t, configurable: !0 }), Pm = hn[" use ".trim().toString()];
// @__NO_SIDE_EFFECTS__
function _n(e) {
  const t = h.forwardRef((n, r) => {
    let { children: o, ...s } = n, l = null, a = !1;
    const c = [];
    o = gy(o), h.Children.forEach(o, (m) => {
      var p;
      if (wy(m)) {
        a = !0;
        const x = m;
        let w = "child" in x.props ? x.props.child : x.props.children;
        for (; pp(w) && typeof Pm == "function"; )
          w = Pm(w._payload);
        l = hC(x, w), c.push((p = l == null ? void 0 : l.props) == null ? void 0 : p.children);
      } else
        c.push(m);
    }), l ? l = h.cloneElement(l, void 0, c) : (
      // A `Slottable` was found but it didn't resolve to a single element (e.g.
      // it wrapped multiple elements, text, or a render-prop `child` that
      // wasn't an element). Don't fall back to treating the `Slottable` wrapper
      // itself as the slot target — throw a descriptive error below instead.
      !a && h.Children.count(o) === 1 && h.isValidElement(o) && (l = o)
    );
    const u = l ? yy(l) : void 0, f = we(r, u);
    if (!l) {
      if (o || o === 0)
        throw new Error(
          a ? gC(e) : mC(e)
        );
      return o;
    }
    const d = xy(s, l.props ?? {});
    return l.type !== h.Fragment && (d.ref = r ? f : u), h.cloneElement(l, d);
  });
  return t.displayName = `${e}.Slot`, t;
}
mn(_n, "createSlot");
var vy = Symbol.for("radix.slottable");
// @__NO_SIDE_EFFECTS__
function pC(e) {
  const t = /* @__PURE__ */ mn((n) => "child" in n ? n.children(n.child) : n.children, "Slottable");
  return t.displayName = `${e}.Slottable`, t.__radixId = vy, t;
}
mn(pC, "createSlottable");
var hC = /* @__PURE__ */ mn((e, t) => "child" in e.props ? h.isValidElement(t) ? h.cloneElement(t, void 0, e.props.children(t.props.children)) : null : h.isValidElement(t) ? t : null, "getSlottableElementFromSlottable");
function xy(e, t) {
  const n = { ...t };
  for (const r in t) {
    const o = e[r], s = t[r];
    /^on[A-Z]/.test(r) ? o && s ? n[r] = (...a) => {
      const c = s(...a);
      return o(...a), c;
    } : o && (n[r] = o) : r === "style" ? n[r] = { ...o, ...s } : r === "className" ? n[r] = [o, s].filter(Boolean).join(" ") : r === "aria-describedby" && (n[r] = Sy(s, o));
  }
  return { ...e, ...n };
}
mn(xy, "mergeProps");
function yy(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
mn(yy, "getElementRef");
function wy(e) {
  return h.isValidElement(e) && typeof e.type == "function" && "__radixId" in e.type && e.type.__radixId === vy;
}
mn(wy, "isSlottable");
function Sy(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
mn(Sy, "concatAriaDescribedby");
var mC = /* @__PURE__ */ mn((e) => `${e} failed to slot onto its children. Expected a single React element child or \`Slottable\`.`, "createSlotError"), gC = /* @__PURE__ */ mn((e) => `${e} failed to slot onto its \`Slottable\`. Expected \`Slottable\` to receive a single React element child.`, "createSlottableError"), Ve = globalThis != null && globalThis.document ? h.useLayoutEffect : () => {
}, vC = Object.defineProperty, Fe = (e, t) => vC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function jy(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ jr(t), [o, s] = n(
    t,
    { collectionRef: { current: null }, itemMap: /* @__PURE__ */ new Map() }
  ), l = /* @__PURE__ */ Fe((w) => {
    const { scope: j, children: v } = w, g = h.useRef(null), y = h.useRef(/* @__PURE__ */ new Map()).current;
    return /* @__PURE__ */ i.jsx(o, { scope: j, itemMap: y, collectionRef: g, children: v });
  }, "CollectionProvider");
  l.displayName = t;
  const a = e + "CollectionSlot", c = /* @__PURE__ */ _n(a), u = h.forwardRef(
    (w, j) => {
      const { scope: v, children: g } = w, y = s(a, v), b = we(j, y.collectionRef);
      return /* @__PURE__ */ i.jsx(c, { ref: b, children: g });
    }
  );
  u.displayName = a;
  const f = e + "CollectionItemSlot", d = "data-radix-collection-item", m = /* @__PURE__ */ _n(f), p = h.forwardRef(
    (w, j) => {
      const { scope: v, children: g, ...y } = w, b = h.useRef(null), C = we(j, b), E = s(f, v);
      return h.useEffect(() => (E.itemMap.set(b, { ref: b, ...y }), () => void E.itemMap.delete(b))), /* @__PURE__ */ i.jsx(m, { [d]: "", ref: C, children: g });
    }
  );
  p.displayName = f;
  function x(w) {
    const j = s(e + "CollectionConsumer", w);
    return h.useCallback(() => {
      const g = j.collectionRef.current;
      if (!g) return [];
      const y = Array.from(g.querySelectorAll(`[${d}]`));
      return Array.from(j.itemMap.values()).sort(
        (E, k) => y.indexOf(E.ref.current) - y.indexOf(k.ref.current)
      );
    }, [j.collectionRef, j.itemMap]);
  }
  return Fe(x, "useCollection"), [
    { Provider: l, Slot: u, ItemSlot: p },
    x,
    r
  ];
}
Fe(jy, "createCollection");
var _m = /* @__PURE__ */ new WeakMap(), _e, yt, Zs = (yt = class extends Map {
  constructor(n) {
    super(n);
    yh(this, _e);
    xc(this, _e, [...super.keys()]), _m.set(this, !0);
  }
  set(n, r) {
    return _m.get(this) && !this.has(n) && Ue(this, _e).push(n), super.set(n, r), this;
  }
  /**
   * Sets a key-value pair so that it ends up at the given index.
   * - Existing keys are moved
   * - Negative indices count from the end of the resulting dictionary, so
   *   inserting at -1 makes the item the last one, -2 the second to last, etc.
   * - Out-of-range indices are clamped
   */
  insert(n, r, o) {
    const s = this.has(r), l = s ? this.size : this.size + 1, a = hp(n), c = a >= 0 ? Math.min(a, l - 1) : Math.max(l + a, 0);
    if (s ? Ue(this, _e).indexOf(r) === c : c === this.size)
      return this.set(r, o), this;
    const u = Ue(this, _e).filter((d) => d !== r);
    u.splice(c, 0, r);
    const f = u.map((d) => [
      d,
      d === r ? o : this.get(d)
    ]);
    this.clear();
    for (const [d, m] of f)
      this.set(d, m);
    return this;
  }
  with(n, r, o) {
    const s = new yt(this);
    return s.insert(n, r, o), s;
  }
  before(n) {
    const r = Ue(this, _e).indexOf(n) - 1;
    if (!(r < 0))
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position before the given key.
   */
  setBefore(n, r, o) {
    const s = Ue(this, _e).indexOf(n);
    if (s === -1)
      return this;
    const l = Ue(this, _e).indexOf(r), a = l !== -1 && l < s ? s - 1 : s;
    return this.insert(a, r, o);
  }
  after(n) {
    let r = Ue(this, _e).indexOf(n);
    if (r = r === -1 || r === this.size - 1 ? -1 : r + 1, r !== -1)
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position after the given key.
   */
  setAfter(n, r, o) {
    const s = Ue(this, _e).indexOf(n);
    if (s === -1)
      return this;
    const l = Ue(this, _e).indexOf(r), a = l !== -1 && l <= s ? s : s + 1;
    return this.insert(a, r, o);
  }
  first() {
    return this.entryAt(0);
  }
  last() {
    return this.entryAt(-1);
  }
  clear() {
    return xc(this, _e, []), super.clear();
  }
  delete(n) {
    const r = super.delete(n);
    return r && Ue(this, _e).splice(Ue(this, _e).indexOf(n), 1), r;
  }
  deleteAt(n) {
    const r = this.keyAt(n);
    return r !== void 0 ? this.delete(r) : !1;
  }
  at(n) {
    const r = Nl(Ue(this, _e), n);
    if (r !== void 0)
      return this.get(r);
  }
  entryAt(n) {
    const r = Nl(Ue(this, _e), n);
    if (r !== void 0)
      return [r, this.get(r)];
  }
  indexOf(n) {
    return Ue(this, _e).indexOf(n);
  }
  keyAt(n) {
    return Nl(Ue(this, _e), n);
  }
  from(n, r) {
    const o = this.indexOf(n);
    if (o === -1)
      return;
    let s = o + r;
    return s < 0 && (s = 0), s >= this.size && (s = this.size - 1), this.at(s);
  }
  keyFrom(n, r) {
    const o = this.indexOf(n);
    if (o === -1)
      return;
    let s = o + r;
    return s < 0 && (s = 0), s >= this.size && (s = this.size - 1), this.keyAt(s);
  }
  find(n, r) {
    let o = 0;
    for (const s of this) {
      if (Reflect.apply(n, r, [s, o, this]))
        return s;
      o++;
    }
  }
  findIndex(n, r) {
    let o = 0;
    for (const s of this) {
      if (Reflect.apply(n, r, [s, o, this]))
        return o;
      o++;
    }
    return -1;
  }
  filter(n, r) {
    const o = [];
    let s = 0;
    for (const l of this)
      Reflect.apply(n, r, [l, s, this]) && o.push(l), s++;
    return new yt(o);
  }
  map(n, r) {
    const o = [];
    let s = 0;
    for (const l of this)
      o.push([l[0], Reflect.apply(n, r, [l, s, this])]), s++;
    return new yt(o);
  }
  reduce(...n) {
    const [r, o] = n, s = n.length > 1;
    if (!s && this.size === 0)
      throw new TypeError("Reduce of empty OrderedDict with no initial value");
    let l = 0, a = o;
    for (const c of this)
      l === 0 && !s ? a = c : a = Reflect.apply(r, this, [a, c, l, this]), l++;
    return a;
  }
  reduceRight(...n) {
    const [r, o] = n, s = n.length > 1;
    if (!s && this.size === 0)
      throw new TypeError("Reduce of empty OrderedDict with no initial value");
    let l = o;
    for (let a = this.size - 1; a >= 0; a--) {
      const c = this.entryAt(a);
      a === this.size - 1 && !s ? l = c : l = Reflect.apply(r, this, [l, c, a, this]);
    }
    return l;
  }
  /**
   * Sorts the dictionary in place. This method mutates the dictionary and
   * returns a reference to the same object
   *
   * @param compareFn Function used to determine the order of the elements. It
   * is expected to return a negative value if the first argument is less than
   * the second argument, zero if they're equal, and a positive value otherwise.
   */
  sort(n) {
    if (typeof n != "function")
      throw new TypeError("OrderedDict.sort requires a compare function");
    const r = [...this.entries()].sort(n);
    this.clear();
    for (const [o, s] of r)
      this.set(o, s);
    return this;
  }
  /**
   * Returns a copy of the dictionary with its elements sorted.
   *
   * @param compareFn Function used to determine the order of the elements. It
   * is expected to return a negative value if the first argument is less than
   * the second argument, zero if they're equal, and a positive value otherwise.
   */
  toSorted(n) {
    if (typeof n != "function")
      throw new TypeError("OrderedDict.toSorted requires a compare function");
    const r = [...this.entries()].sort(n);
    return new yt(r);
  }
  toReversed() {
    const n = new yt();
    for (let r = this.size - 1; r >= 0; r--) {
      const o = this.keyAt(r), s = this.get(o);
      n.set(o, s);
    }
    return n;
  }
  toSpliced(...n) {
    const r = [...this.entries()];
    return r.splice(...n), new yt(r);
  }
  slice(n, r) {
    const o = new yt();
    for (const s of Ue(this, _e).slice(n, r))
      o.set(s, this.get(s));
    return o;
  }
  every(n, r) {
    let o = 0;
    for (const s of this) {
      if (!Reflect.apply(n, r, [s, o, this]))
        return !1;
      o++;
    }
    return !0;
  }
  some(n, r) {
    let o = 0;
    for (const s of this) {
      if (Reflect.apply(n, r, [s, o, this]))
        return !0;
      o++;
    }
    return !1;
  }
}, _e = new WeakMap(), Fe(yt, "OrderedDict"), yt);
function Nl(e, t) {
  if ("at" in Array.prototype)
    return Array.prototype.at.call(e, t);
  const n = by(e, t);
  return n === -1 ? void 0 : e[n];
}
Fe(Nl, "at");
function by(e, t) {
  const n = e.length, r = hp(t), o = r >= 0 ? r : n + r;
  return o < 0 || o >= n ? -1 : o;
}
Fe(by, "toSafeIndex");
function hp(e) {
  return e !== e || e === 0 ? 0 : Math.trunc(e);
}
Fe(hp, "toSafeInteger");
// @__NO_SIDE_EFFECTS__
function xC(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ jr(t), [o, s] = n(t);
  o.displayName = e + "CollectionStableContextProvider";
  const [l, a] = n(t);
  l.displayName = e + "CollectionStatefulContextProvider";
  const c = /* @__PURE__ */ Fe(({ state: E, ...k }) => E ? /* @__PURE__ */ i.jsx(f, { ...k, state: E }) : /* @__PURE__ */ i.jsx(u, { ...k }), "CollectionProvider");
  c.displayName = t;
  const u = /* @__PURE__ */ Fe((E) => {
    const k = g();
    return /* @__PURE__ */ i.jsx(f, { ...E, state: k });
  }, "CollectionInit");
  u.displayName = e + "CollectionInit";
  const f = /* @__PURE__ */ Fe((E) => {
    const { scope: k, children: S, state: M } = E, N = h.useRef(null), [D, z] = h.useState(
      null
    ), P = we(N, z), [R, _] = M, L = h.useRef(
      new Zs()
    ), O = h.useCallback(() => {
      const T = L.current;
      return Ey(T) || T.sort(Pl), T;
    }, []);
    return h.useEffect(() => {
      if (!D)
        return;
      const T = Ry(() => {
        _((A) => {
          const I = A.toSorted(Pl);
          return I.some(([F], V) => A.keyAt(V) !== F) ? I : A;
        });
      });
      return T.observe(D, {
        childList: !0,
        subtree: !0
      }), () => {
        T.disconnect();
      };
    }, [D, _]), /* @__PURE__ */ i.jsx(
      o,
      {
        scope: k,
        collectionElementRef: P,
        collectionElementRefObject: N,
        getCollection: O,
        setCollection: _,
        registryRef: L,
        children: /* @__PURE__ */ i.jsx(
          l,
          {
            scope: k,
            collectionElement: D,
            collection: R,
            children: S
          }
        )
      }
    );
  }, "CollectionProviderImpl");
  f.displayName = e + "CollectionProviderImpl";
  const d = e + "CollectionSlot", m = /* @__PURE__ */ _n(d), p = h.forwardRef(
    (E, k) => {
      const { scope: S, children: M } = E, N = s(d, S), D = we(k, N.collectionElementRef);
      return /* @__PURE__ */ i.jsx(m, { ref: D, children: M });
    }
  );
  p.displayName = d;
  const x = e + "CollectionItemSlot", w = "data-radix-collection-item", j = /* @__PURE__ */ _n(x), v = h.forwardRef(
    (E, k) => {
      const { scope: S, children: M, ...N } = E, D = h.useRef(null), z = s(x, S), { setCollection: P, registryRef: R } = z, _ = h.useRef(N);
      Cy(_.current, N) || (_.current = N);
      const L = _.current, O = h.useCallback(
        (I) => {
          const $ = R.current;
          I ? $.set(I, {
            ..._.current,
            element: I
          }) : D.current && $.delete(D.current);
        },
        [R]
      ), T = we(k, O, D);
      Ve(() => {
        const I = D.current, $ = R.current;
        I && $.has(I) && $.set(I, { ...L, element: I });
      }, [L, R]);
      const A = h.useRef(null);
      return h.useEffect(() => {
        const I = D.current, $ = A.current;
        (($ == null ? void 0 : $.element) ?? null) === I && (!I || ($ == null ? void 0 : $.itemData) === L) || (A.current = I ? { element: I, itemData: L } : null, P((F) => {
          const V = new Zs(F);
          return $ && $.element !== I && V.delete($.element), I && V.set(I, { ...L, element: I }), V.sort(Pl);
        }));
      }), h.useEffect(() => () => {
        const I = A.current;
        A.current = null, I && P(($) => {
          if (!$.has(I.element))
            return $;
          const F = new Zs($);
          return F.delete(I.element), F;
        });
      }, [P]), /* @__PURE__ */ i.jsx(j, { [w]: "", ref: T, children: M });
    }
  );
  v.displayName = x;
  function g() {
    return h.useState(new Zs());
  }
  Fe(g, "useInitCollection");
  function y(E) {
    const { collection: k } = a(e + "CollectionConsumer", E);
    return k;
  }
  Fe(y, "useCollection");
  function b(E) {
    const { getCollection: k } = s(e + "CollectionConsumer", E);
    return k;
  }
  return Fe(b, "useGetCollection"), [
    { Provider: c, Slot: p, ItemSlot: v },
    {
      createCollectionScope: r,
      useCollection: y,
      useGetCollection: b,
      useInitCollection: g
    }
  ];
}
Fe(xC, "createCollection");
function Cy(e, t) {
  if (e === t) return !0;
  if (typeof e != "object" || typeof t != "object" || e == null || t == null) return !1;
  const n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (const o of n)
    if (!Object.prototype.hasOwnProperty.call(t, o) || e[o] !== t[o]) return !1;
  return !0;
}
Fe(Cy, "shallowEqual");
function ky(e, t) {
  return !!(t.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_PRECEDING);
}
Fe(ky, "isElementPreceding");
function Ey(e) {
  let t;
  for (const n of e.keys()) {
    if (t) {
      const r = t.compareDocumentPosition(n);
      if (!(r & Node.DOCUMENT_POSITION_DISCONNECTED) && r & Node.DOCUMENT_POSITION_PRECEDING)
        return !1;
    }
    t = n;
  }
  return !0;
}
Fe(Ey, "isInDocumentOrder");
function Pl(e, t) {
  return !e[1].element || !t[1].element ? 0 : ky(e[1].element, t[1].element) ? -1 : 1;
}
Fe(Pl, "sortByDocumentPosition");
function Ry(e) {
  return new MutationObserver((n) => {
    for (const r of n)
      if (r.type === "childList") {
        e();
        return;
      }
  });
}
Fe(Ry, "getChildListObserver");
var yC = Object.defineProperty, wC = (e, t) => yC(e, "name", { value: t, configurable: !0 }), SC = {
  LTR: "ltr"
}, jC = h.createContext(void 0);
function Ny(e) {
  const t = h.useContext(jC);
  return e || t || SC.LTR;
}
wC(Ny, "useDirection");
var bC = Object.defineProperty, CC = (e, t) => bC(e, "name", { value: t, configurable: !0 }), kC = [
  "a",
  "button",
  "div",
  "form",
  "h2",
  "h3",
  "img",
  "input",
  "label",
  "li",
  "nav",
  "ol",
  "p",
  "select",
  "span",
  "svg",
  "ul"
], xe = kC.reduce((e, t) => {
  const n = /* @__PURE__ */ _n(`Primitive.${t}`), r = h.forwardRef((o, s) => {
    const { asChild: l, ...a } = o, c = l ? n : t;
    return typeof window < "u" && (window[Symbol.for("radix-ui")] = !0), /* @__PURE__ */ i.jsx(c, { ...a, ref: s });
  });
  return r.displayName = `Primitive.${t}`, { ...e, [t]: r };
}, {});
function Py(e, t) {
  e && Dt.flushSync(() => e.dispatchEvent(t));
}
CC(Py, "dispatchDiscreteCustomEvent");
var EC = Object.defineProperty, RC = (e, t) => EC(e, "name", { value: t, configurable: !0 }), Im = hn[" useInsertionEffect ".trim().toString()];
function pn(e) {
  const t = h.useRef(e);
  return typeof Im == "function" ? Im(() => {
    t.current = e;
  }) : Ve(() => {
    t.current = e;
  }), h.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
RC(pn, "useCallbackRef");
var NC = Object.defineProperty, Ce = (e, t) => NC(e, "name", { value: t, configurable: !0 }), kd = "dismissableLayer.update", PC = "dismissableLayer.pointerDownOutside", _C = "dismissableLayer.focusOutside", Tm, _y = h.createContext({
  layers: /* @__PURE__ */ new Set(),
  layersWithOutsidePointerEventsDisabled: /* @__PURE__ */ new Set(),
  branches: /* @__PURE__ */ new Set(),
  // Outside elements that belong to a layer's own dismiss affordance (eg, a
  // dialog overlay). Pressing them should dismiss the layer regardless of
  // whether or not they stop propagation.
  //
  // See https://github.com/radix-ui/primitives/issues/3346
  dismissableSurfaces: /* @__PURE__ */ new Set(),
  // The nearest ancestor layer of each layer in the React tree, used to keep
  // nested layers above their ancestors when they register first (eg. when
  // both mount in the same commit, since effects run from the inside out).
  //
  // See https://github.com/radix-ui/primitives/issues/4382
  parentLayerRefs: /* @__PURE__ */ new WeakMap()
}), Dm = h.createContext(null), mp = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Ce(function(t, n) {
    const {
      disableOutsidePointerEvents: r = !1,
      deferPointerDownOutside: o = !1,
      onEscapeKeyDown: s,
      onPointerDownOutside: l,
      onFocusOutside: a,
      onInteractOutside: c,
      onDismiss: u,
      ...f
    } = t, d = h.useContext(_y), m = h.useContext(Dm), [p, x] = h.useState(null), w = h.useRef(null), j = (p == null ? void 0 : p.ownerDocument) ?? (globalThis == null ? void 0 : globalThis.document), [, v] = h.useState({}), g = we(n, x, w), y = Array.from(d.layers), b = Math.max(
      -1,
      ...Array.from(
        d.layersWithOutsidePointerEventsDisabled,
        (R) => y.indexOf(R)
      )
    ), C = p ? y.indexOf(p) : -1, E = d.layersWithOutsidePointerEventsDisabled.size > 0 || r, k = C >= b, S = h.useRef(!1), M = Fy(
      (R) => {
        l == null || l(R), c == null || c(R), R.defaultPrevented || u == null || u();
      },
      {
        ownerDocument: j,
        deferPointerDownOutside: o,
        isDeferredPointerDownOutsideRef: S,
        dismissableSurfaces: d.dismissableSurfaces,
        shouldHandlePointerDownOutside: h.useCallback(
          (R) => {
            if (!(R instanceof Node))
              return !1;
            const _ = [...d.branches].some(
              (L) => L.contains(R)
            );
            return k && !_;
          },
          [d.branches, k]
        )
      }
    ), N = h.useRef(!0);
    h.useEffect(() => {
      N.current = !0;
      const R = window.setTimeout(() => {
        N.current = !1;
      }, 0);
      return () => window.clearTimeout(R);
    }, []);
    const D = Ay((R) => {
      if (o && S.current)
        return;
      const _ = R.target;
      [...d.branches].some((O) => O.contains(_)) || N.current && Ty(d.parentLayerRefs, m, _) || (a == null || a(R), c == null || c(R), R.defaultPrevented || u == null || u());
    }, j), z = p ? C === y.length - 1 : !1, P = pn((R) => {
      R.key === "Escape" && (R.isComposing || R.keyCode === 229 || (s == null || s(R), !R.defaultPrevented && u && (R.preventDefault(), u())));
    });
    return h.useEffect(() => {
      if (z)
        return j.addEventListener("keydown", P, { capture: !0 }), () => j.removeEventListener("keydown", P, { capture: !0 });
    }, [j, z, P]), h.useEffect(() => {
      if (p)
        return r && (d.layersWithOutsidePointerEventsDisabled.size === 0 && (Tm = j.body.style.pointerEvents, j.body.style.pointerEvents = "none"), d.layersWithOutsidePointerEventsDisabled.add(p)), Iy(d, p, m), Ed(), () => {
          r && (d.layersWithOutsidePointerEventsDisabled.delete(p), d.layersWithOutsidePointerEventsDisabled.size === 0 && (j.body.style.pointerEvents = Tm));
        };
    }, [p, j, r, d, m]), h.useEffect(() => () => {
      p && (d.layers.delete(p), d.layersWithOutsidePointerEventsDisabled.delete(p), d.parentLayerRefs.delete(p), Ed());
    }, [p, d]), h.useEffect(() => {
      const R = /* @__PURE__ */ Ce(() => v({}), "handleUpdate");
      return document.addEventListener(kd, R), () => document.removeEventListener(kd, R);
    }, []), /* @__PURE__ */ i.jsx(Dm.Provider, { value: w, children: /* @__PURE__ */ i.jsx(
      xe.div,
      {
        ...f,
        ref: g,
        style: {
          pointerEvents: E ? k ? "auto" : "none" : void 0,
          ...t.style
        },
        onFocusCapture: ve(t.onFocusCapture, D.onFocusCapture),
        onBlurCapture: ve(t.onBlurCapture, D.onBlurCapture),
        onPointerDownCapture: ve(
          t.onPointerDownCapture,
          M.onPointerDownCapture
        )
      }
    ) });
  }, "DismissableLayer")
);
function Iy(e, t, n) {
  if (n && e.parentLayerRefs.set(t, n), e.layers.has(t))
    return;
  const r = [...e.layers], o = r.findIndex(
    (s) => Dy(e.parentLayerRefs, s, t)
  );
  if (o === -1) {
    e.layers.add(t);
    return;
  }
  r.splice(o, 0, t), e.layers.clear();
  for (const s of r)
    e.layers.add(s);
}
Ce(Iy, "addLayer");
function Ty(e, t, n) {
  var o;
  let r = t == null ? void 0 : t.current;
  for (; r; ) {
    if (r.contains(n))
      return !0;
    r = (o = e.get(r)) == null ? void 0 : o.current;
  }
  return !1;
}
Ce(Ty, "isInsideAncestorLayer");
function Dy(e, t, n) {
  var o, s;
  let r = (o = e.get(t)) == null ? void 0 : o.current;
  for (; r; ) {
    if (r === n)
      return !0;
    r = (s = e.get(r)) == null ? void 0 : s.current;
  }
  return !1;
}
Ce(Dy, "isNestedLayer");
var Mm = /* @__PURE__ */ Ce(() => {
}, "NOOP_CLICK_LISTENER_FOR_IOS_SAFARI_TAPS");
function My() {
  const e = h.useContext(_y), [t, n] = h.useState(null);
  return h.useEffect(() => {
    if (t)
      return e.dismissableSurfaces.add(t), t.addEventListener("click", Mm), () => {
        e.dismissableSurfaces.delete(t), t.removeEventListener("click", Mm);
      };
  }, [t, e.dismissableSurfaces]), n;
}
Ce(My, "useDismissableLayerSurface");
var IC = /* @__PURE__ */ Ce(() => !0, "IS_TRUE");
function Fy(e, t) {
  const {
    ownerDocument: n = globalThis == null ? void 0 : globalThis.document,
    deferPointerDownOutside: r = !1,
    isDeferredPointerDownOutsideRef: o,
    dismissableSurfaces: s,
    shouldHandlePointerDownOutside: l = IC
  } = t, a = pn(e), c = h.useRef(!1), u = h.useRef(!1), f = h.useRef(/* @__PURE__ */ new Map()), d = h.useRef((m) => {
  });
  return h.useEffect(() => {
    let m = !0;
    const p = /* @__PURE__ */ new Set();
    function x() {
      u.current = !1, o.current = !1, f.current.clear();
    }
    Ce(x, "resetOutsideInteraction");
    function w() {
      return Array.from(f.current.values()).some(Boolean);
    }
    Ce(w, "isOutsideInteractionIntercepted");
    function j(C) {
      if (!u.current)
        return;
      const E = C.target;
      if (E instanceof Node && [...s].some((S) => S.contains(E)) || f.current.set(C.type, !0), C.type === "click") {
        const S = window.setTimeout(() => {
          p.delete(S), u.current && d.current(C);
        }, 0);
        p.add(S);
      }
    }
    Ce(j, "handleInteractionCapture");
    function v(C) {
      u.current && f.current.set(C.type, !1);
    }
    Ce(v, "handleInteractionBubble");
    const g = /* @__PURE__ */ Ce((C) => {
      if (C.target && !c.current) {
        let E = function() {
          n.removeEventListener("click", d.current);
          const S = w();
          x(), S || gp(
            PC,
            a,
            k,
            { discrete: !0 }
          );
        };
        if (Ce(E, "handleAndDispatchPointerDownOutsideEvent"), !l(C.target)) {
          n.removeEventListener("click", d.current), x(), c.current = !1;
          return;
        }
        const k = { originalEvent: C };
        u.current = !0, o.current = r && C.button === 0, f.current.clear(), !r || C.button !== 0 ? E() : (n.removeEventListener("click", d.current), d.current = (S) => {
          if (S.isTrusted) {
            E();
            return;
          }
          queueMicrotask(() => {
            m && u.current && E();
          });
        }, n.addEventListener("click", d.current, { once: !0 }));
      } else
        n.removeEventListener("click", d.current), x();
      c.current = !1;
    }, "handlePointerDown"), y = [
      "pointerup",
      "mousedown",
      "mouseup",
      "touchstart",
      "touchend",
      "click"
    ];
    for (const C of y)
      n.addEventListener(C, j, !0), n.addEventListener(C, v);
    const b = window.setTimeout(() => {
      p.delete(b), n.addEventListener("pointerdown", g);
    }, 0);
    return p.add(b), () => {
      m = !1, x();
      for (const C of p)
        window.clearTimeout(C);
      n.removeEventListener("pointerdown", g), n.removeEventListener("click", d.current);
      for (const C of y)
        n.removeEventListener(C, j, !0), n.removeEventListener(C, v);
    };
  }, [
    n,
    a,
    r,
    o,
    s,
    l
  ]), {
    // ensures we check React component tree (not just DOM tree)
    onPointerDownCapture: /* @__PURE__ */ Ce(() => c.current = !0, "onPointerDownCapture")
  };
}
Ce(Fy, "usePointerDownOutside");
function Ay(e, t = globalThis == null ? void 0 : globalThis.document) {
  const n = pn(e), r = h.useRef(!1), o = h.useRef(null);
  return h.useEffect(() => {
    const s = t.defaultView;
    let l;
    const a = /* @__PURE__ */ Ce((f) => {
      f.target && !r.current && f.target !== o.current && gp(_C, n, { originalEvent: f }, {
        discrete: !1
      });
    }, "handleFocus");
    if (t.addEventListener("focusin", a), !s)
      return () => {
        t.removeEventListener("focusin", a), o.current = null;
      };
    const c = /* @__PURE__ */ Ce(() => {
      l !== void 0 && (s.clearTimeout(l), l = void 0), o.current = t.activeElement;
    }, "handleWindowBlur"), u = /* @__PURE__ */ Ce(() => {
      l !== void 0 && s.clearTimeout(l), l = s.setTimeout(() => {
        o.current = null, l = void 0;
      }, 0);
    }, "handleWindowFocus");
    return s.addEventListener("blur", c), s.addEventListener("focus", u), () => {
      t.removeEventListener("focusin", a), s.removeEventListener("blur", c), s.removeEventListener("focus", u), l !== void 0 && s.clearTimeout(l), o.current = null;
    };
  }, [t, n]), {
    onFocusCapture: /* @__PURE__ */ Ce(() => r.current = !0, "onFocusCapture"),
    onBlurCapture: /* @__PURE__ */ Ce(() => r.current = !1, "onBlurCapture")
  };
}
Ce(Ay, "useFocusOutside");
function Ed() {
  const e = new CustomEvent(kd);
  document.dispatchEvent(e);
}
Ce(Ed, "dispatchUpdate");
function gp(e, t, n, { discrete: r }) {
  const o = n.originalEvent.target, s = new CustomEvent(e, { bubbles: !1, cancelable: !0, detail: n });
  t && o.addEventListener(e, t, { once: !0 }), r ? Py(o, s) : o.dispatchEvent(s);
}
Ce(gp, "handleAndDispatchCustomEvent");
var TC = Object.defineProperty, vp = (e, t) => TC(e, "name", { value: t, configurable: !0 }), Js = 0, on = null;
function DC(e) {
  return Cs(), e.children;
}
vp(DC, "FocusGuards");
function Cs() {
  h.useEffect(() => {
    on || (on = { start: Rd(), end: Rd() });
    const { start: e, end: t } = on;
    return document.body.firstElementChild !== e && document.body.insertAdjacentElement("afterbegin", e), document.body.lastElementChild !== t && document.body.insertAdjacentElement("beforeend", t), Js++, () => {
      Js === 1 && (on == null || on.start.remove(), on == null || on.end.remove(), on = null), Js = Math.max(0, Js - 1);
    };
  }, []);
}
vp(Cs, "useFocusGuards");
function Rd() {
  const e = document.createElement("span");
  return e.setAttribute("data-radix-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
vp(Rd, "createFocusGuard");
var MC = Object.defineProperty, ge = (e, t) => MC(e, "name", { value: t, configurable: !0 }), Wc = "focusScope.autoFocusOnMount", Gc = "focusScope.autoFocusOnUnmount", Fm = { bubbles: !1, cancelable: !0 }, Nd = h.createContext(null);
Nd.displayName = "ParentFocusScopeContext";
var xp = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ ge(function(t, n) {
    const {
      loop: r = !1,
      trapped: o = !1,
      branches: s,
      onMountAutoFocus: l,
      onUnmountAutoFocus: a,
      ...c
    } = t, [u, f] = h.useState(null), d = pn(l), m = pn(a), p = h.useRef(null), x = we(n, f), w = h.useRef(s);
    h.useEffect(() => {
      w.current = s;
    });
    const j = h.useCallback(
      (C) => {
        if (!C)
          return !1;
        if (u != null && u.contains(C))
          return !0;
        const E = w.current;
        return E ? E.some((k) => k.contains(C)) : !1;
      },
      [u]
    ), v = h.useRef({
      paused: !1,
      pause() {
        this.paused = !0;
      },
      resume() {
        this.paused = !1;
      }
    }).current, g = h.useContext(Nd), y = h.useRef({
      isMounted: !1,
      pendingNestedMounts: /* @__PURE__ */ new Set()
    }).current;
    h.useEffect(() => {
      if (!o)
        return;
      let C = !1;
      function E() {
        if (!C) {
          C = !0;
          try {
            Xn(p.current, { select: !0 });
          } finally {
            C = !1;
          }
        }
      }
      ge(E, "restoreFocus");
      function k(D) {
        if (v.paused || !u)
          return;
        const z = D.target;
        j(z) ? p.current = z : E();
      }
      ge(k, "handleFocusIn");
      function S(D) {
        if (v.paused || !u)
          return;
        const z = D.relatedTarget;
        z !== null && (j(z) || E());
      }
      ge(S, "handleFocusOut");
      function M(D) {
        if (document.activeElement === document.body && !j(p.current)) {
          for (const P of D)
            if (P.removedNodes.length > 0) {
              Xn(u);
              return;
            }
        }
      }
      ge(M, "handleMutations"), document.addEventListener("focusin", k), document.addEventListener("focusout", S);
      const N = new MutationObserver(M);
      return u && N.observe(u, { childList: !0, subtree: !0 }), () => {
        document.removeEventListener("focusin", k), document.removeEventListener("focusout", S), N.disconnect();
      };
    }, [o, u, v.paused, j]), h.useEffect(() => {
      let C;
      function E(S) {
        const M = S ? S.focusedElementBeforeMount : document.activeElement;
        u && (C = k(u, M, !!S)), y.isMounted = !0;
        for (const N of y.pendingNestedMounts)
          N({ focusedElementBeforeMount: M });
        y.pendingNestedMounts.clear();
      }
      ge(E, "mount");
      function k(S, M, N) {
        el.add(v);
        const D = document.activeElement, z = S.contains(M), P = S.contains(D) ? M : D;
        if (!z) {
          const L = new CustomEvent(Wc, Fm);
          S.addEventListener(Wc, d), S.dispatchEvent(L), L.defaultPrevented || (zy(Uy(Sp(S)), { select: !0 }), document.activeElement === D && !S.contains(D) && Xn(S));
        }
        const R = S.ownerDocument;
        let _;
        if (N && !j(R.activeElement)) {
          el.remove(v), v.pause();
          const L = /* @__PURE__ */ ge(() => {
            _ == null || _(), v.resume(), el.add(v);
          }, "activate"), O = /* @__PURE__ */ ge((A) => {
            j(A.relatedTarget) && L();
          }, "handleFocusOut"), T = /* @__PURE__ */ ge((A) => {
            j(A.target) && L();
          }, "handleFocusIn");
          R.addEventListener("focusout", O, { capture: !0 }), R.addEventListener("focusin", T, { capture: !0 }), _ = /* @__PURE__ */ ge(() => {
            R.removeEventListener("focusout", O, { capture: !0 }), R.removeEventListener("focusin", T, { capture: !0 }), _ = void 0;
          }, "stopWaitingForFocus");
        }
        return () => {
          _ == null || _(), S.removeEventListener(Wc, d);
          const L = CustomEvent;
          setTimeout(() => {
            const O = new L(Gc, Fm);
            S.addEventListener(Gc, m), S.dispatchEvent(O), O.defaultPrevented || Xn(P ?? R.body, { select: !0 }), S.removeEventListener(Gc, m), el.remove(v);
          }, 0);
        };
      }
      return ge(k, "mountFocusScope"), g && !g.isMounted ? g.pendingNestedMounts.add(E) : E(), () => {
        g == null || g.pendingNestedMounts.delete(E), y.isMounted = !1, C == null || C();
      };
    }, [
      u,
      d,
      m,
      v,
      y,
      g,
      j
    ]);
    const b = h.useCallback(
      (C) => {
        if (!r && !o || v.paused || C.nativeEvent.isComposing || C.keyCode === 229)
          return;
        const E = C.key === "Tab" && !C.altKey && !C.ctrlKey && !C.metaKey, k = document.activeElement;
        if (E && k) {
          const S = C.currentTarget, [M, N] = $y(S);
          M && N ? !C.shiftKey && k === N ? (C.preventDefault(), r && Xn(M, { select: !0 })) : C.shiftKey && k === M && (C.preventDefault(), r && Xn(N, { select: !0 })) : k === S && C.preventDefault();
        }
      },
      [r, o, v.paused]
    );
    return /* @__PURE__ */ i.jsx(Nd.Provider, { value: y, children: /* @__PURE__ */ i.jsx(xe.div, { tabIndex: -1, ...c, ref: x, onKeyDown: b }) });
  }, "FocusScope")
), Oy = h.createContext(null);
function yp({ registry: e, children: t }) {
  return e ? /* @__PURE__ */ i.jsx(Oy.Provider, { value: e, children: t }) : t;
}
ge(yp, "FocusScopeBranchProvider");
function wp() {
  const [e, t] = h.useState([]), n = h.useMemo(
    () => ({
      add: /* @__PURE__ */ ge((r) => t((o) => o.includes(r) ? o : [...o, r]), "add"),
      remove: /* @__PURE__ */ ge((r) => t((o) => o.filter((s) => s !== r)), "remove")
    }),
    []
  );
  return { nodes: e, registry: n };
}
ge(wp, "useFocusScopeBranchRegistry");
function Ly(e) {
  const t = h.useContext(Oy);
  h.useEffect(() => {
    if (!(!e || !t))
      return t.add(e), () => t.remove(e);
  }, [e, t]);
}
ge(Ly, "useFocusScopeBranch");
function zy(e, { select: t = !1 } = {}) {
  const n = document.activeElement;
  for (const r of e)
    if (Xn(r, { select: t }), document.activeElement !== n) return;
}
ge(zy, "focusFirst");
function $y(e) {
  const t = Sp(e), n = Pd(t, e), r = Pd(t.reverse(), e);
  return [n, r];
}
ge($y, "getTabbableEdges");
function Sp(e) {
  const t = [], r = e.ownerDocument.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, {
    acceptNode: /* @__PURE__ */ ge((o) => {
      const s = o.tagName === "INPUT" && o.type === "hidden";
      return o.disabled || o.hidden || s ? NodeFilter.FILTER_SKIP : o.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
    }, "acceptNode")
  });
  for (; r.nextNode(); )
    t.push(r.currentNode);
  return t;
}
ge(Sp, "getTabbableCandidates");
function Pd(e, t) {
  const n = typeof t.checkVisibility == "function" && t.checkVisibility({ checkVisibilityCSS: !0 });
  for (const r of e)
    if (!(n ? !r.checkVisibility({ checkVisibilityCSS: !0 }) : Vy(r, { upTo: t })))
      return r;
}
ge(Pd, "findVisible");
function Vy(e, { upTo: t }) {
  if (getComputedStyle(e).visibility === "hidden") return !0;
  for (; e; ) {
    if (t !== void 0 && e === t) return !1;
    if (getComputedStyle(e).display === "none") return !0;
    e = e.parentElement;
  }
  return !1;
}
ge(Vy, "isHidden");
function By(e) {
  return e.tagName === "INPUT" && typeof e.select == "function";
}
ge(By, "isSelectableInput");
function Xn(e, { select: t = !1 } = {}) {
  if (e && e.focus) {
    const r = (e.ownerDocument ?? document).activeElement;
    e.focus({ preventScroll: !0 }), e !== r && By(e) && t && e.select();
  }
}
ge(Xn, "focus");
var el = Hy();
function Hy() {
  let e = [];
  return {
    add(t) {
      const n = e[0];
      t !== n && (n == null || n.pause()), e = _d(e, t), e.unshift(t);
    },
    remove(t) {
      var n;
      e = _d(e, t), (n = e[0]) == null || n.resume();
    }
  };
}
ge(Hy, "createFocusScopesStack");
function _d(e, t) {
  const n = [...e], r = n.indexOf(t);
  return r !== -1 && n.splice(r, 1), n;
}
ge(_d, "arrayRemove");
function Uy(e) {
  return e.filter((t) => t.tagName !== "A");
}
ge(Uy, "removeLinks");
var FC = Object.defineProperty, Wy = (e, t) => FC(e, "name", { value: t, configurable: !0 }), Gy = hn[" useId ".trim().toString()], AC = 0;
function Ky(e) {
  const t = Gy();
  return e || `radix-${t}`;
}
Wy(Ky, "useIdModern");
function Xy(e) {
  const [t, n] = h.useState(void 0);
  return Ve(() => {
    e || n((r) => r ?? String(AC++));
  }, [e]), e || (t ? `radix-${t}` : "");
}
Wy(Xy, "useIdLegacy");
var pt = typeof Gy == "function" ? Ky : Xy;
const OC = ["top", "right", "bottom", "left"], Ur = Math.min, ur = Math.max, fa = Math.round, tl = Math.floor, dr = (e) => ({
  x: e,
  y: e
}), LC = {
  left: "right",
  right: "left",
  bottom: "top",
  top: "bottom"
};
function jp(e, t, n) {
  return ur(e, Ur(t, n));
}
function In(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Wr(e) {
  return e.split("-")[0];
}
function ei(e) {
  return e.split("-")[1];
}
function bp(e) {
  return e === "x" ? "y" : "x";
}
function pa(e) {
  return e === "y" ? "height" : "width";
}
function Kt(e) {
  const t = e[0];
  return t === "t" || t === "b" ? "y" : "x";
}
function Cp(e) {
  return bp(Kt(e));
}
function zC(e, t, n) {
  n === void 0 && (n = !1);
  const r = ei(e), o = Cp(e), s = pa(o);
  let l = o === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
  return t.reference[s] > t.floating[s] && (l = ha(l)), [l, ha(l)];
}
function $C(e) {
  const t = ha(e);
  return [Id(e), t, Id(t)];
}
function Id(e) {
  return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
function VC(e, t, n) {
  return Kt(e) === "y" ? t !== !!n ? ["left", "right"] : ["right", "left"] : t ? ["top", "bottom"] : ["bottom", "top"];
}
function BC(e, t, n, r) {
  const o = ei(e);
  let s = VC(e, n === "start", r);
  return o && (s = s.map((l) => l + "-" + o), t && (s = s.concat(s.map(Id)))), s;
}
function ha(e) {
  const t = Wr(e);
  return LC[t] + e.slice(t.length);
}
function HC(e) {
  var t, n, r, o;
  return {
    top: (t = e.top) != null ? t : 0,
    right: (n = e.right) != null ? n : 0,
    bottom: (r = e.bottom) != null ? r : 0,
    left: (o = e.left) != null ? o : 0
  };
}
function Yy(e) {
  return typeof e != "number" ? HC(e) : {
    top: e,
    right: e,
    bottom: e,
    left: e
  };
}
function ma(e) {
  const {
    x: t,
    y: n,
    width: r,
    height: o
  } = e;
  return {
    width: r,
    height: o,
    top: n,
    left: t,
    right: t + r,
    bottom: n + o,
    x: t,
    y: n
  };
}
function Am(e, t, n) {
  let {
    reference: r,
    floating: o
  } = e;
  const s = Kt(t), l = Cp(t), a = pa(s), c = pa(l), u = Wr(t), f = ei(t), d = r[c] / 2 - o[c] / 2;
  return {
    [s]: u === "top" || u === "left" ? r[s] - o[a] : r[s] + r[a],
    [l]: r[l] + r[c] / 2 - o[c] / 2 + (f ? d * (f === "end" ? 1 : -1) * (n && s === "y" ? -1 : 1) : 0)
  };
}
async function UC(e, t) {
  var n;
  t === void 0 && (t = {});
  const {
    x: r,
    y: o,
    platform: s,
    rects: l,
    elements: a,
    strategy: c
  } = e, {
    boundary: u = "clippingAncestors",
    rootBoundary: f = "viewport",
    elementContext: d = "floating",
    altBoundary: m = !1,
    padding: p = 0
  } = In(t, e), x = Yy(p), j = a[m ? d === "floating" ? "reference" : "floating" : d], v = ma(await s.getClippingRect({
    element: (n = await (s.isElement == null ? void 0 : s.isElement(j))) == null || n ? j : j.contextElement || await (s.getDocumentElement == null ? void 0 : s.getDocumentElement(a.floating)),
    boundary: u,
    rootBoundary: f,
    strategy: c
  })), g = d === "floating" ? {
    x: r,
    y: o,
    width: l.floating.width,
    height: l.floating.height
  } : l.reference, y = await (s.getOffsetParent == null ? void 0 : s.getOffsetParent(a.floating)), b = ma(s.convertOffsetParentRelativeRectToViewportRelativeRect ? await s.convertOffsetParentRelativeRectToViewportRelativeRect({
    elements: a,
    rect: g,
    offsetParent: y,
    strategy: c
  }) : g), C = g.width ? b.width / g.width : 0, E = g.height ? b.height / g.height : 0, k = await (s.isElement == null ? void 0 : s.isElement(y)) && await (s.getScale == null ? void 0 : s.getScale(y)) || {
    x: C || E || 1,
    y: E || C || 1
  };
  return {
    top: (v.top - b.top + x.top) / k.y,
    bottom: (b.bottom - v.bottom + x.bottom) / k.y,
    left: (v.left - b.left + x.left) / k.x,
    right: (b.right - v.right + x.right) / k.x
  };
}
const WC = 50, GC = async (e, t, n) => {
  const {
    placement: r = "bottom",
    strategy: o = "absolute",
    middleware: s = [],
    platform: l
  } = n, a = l.detectOverflow ? l : {
    ...l,
    detectOverflow: UC
  }, c = await (l.isRTL == null ? void 0 : l.isRTL(t));
  let u = await l.getElementRects({
    reference: e,
    floating: t,
    strategy: o
  }), {
    x: f,
    y: d
  } = Am(u, r, c), m = r, p = 0;
  const x = {};
  for (let w = 0; w < s.length; w++) {
    const j = s[w];
    if (!j)
      continue;
    const {
      name: v,
      fn: g
    } = j, {
      x: y,
      y: b,
      data: C,
      reset: E
    } = await g({
      x: f,
      y: d,
      initialPlacement: r,
      placement: m,
      strategy: o,
      middlewareData: x,
      rects: u,
      platform: a,
      elements: {
        reference: e,
        floating: t
      }
    });
    f = y ?? f, d = b ?? d, x[v] = {
      ...x[v],
      ...C
    }, E && p < WC && (p++, typeof E == "object" && (E.placement && (m = E.placement), E.rects && (u = E.rects === !0 ? await l.getElementRects({
      reference: e,
      floating: t,
      strategy: o
    }) : E.rects), {
      x: f,
      y: d
    } = Am(u, m, c)), w = -1);
  }
  return {
    x: f,
    y: d,
    placement: m,
    strategy: o,
    middlewareData: x
  };
}, KC = (e) => ({
  name: "arrow",
  options: e,
  async fn(t) {
    const {
      placement: n,
      rects: r,
      platform: o,
      elements: s,
      middlewareData: l
    } = t, {
      element: a,
      padding: c = 0
    } = In(e, t) || {};
    if (a == null)
      return {};
    const u = Yy(c), f = Cp(n), d = pa(f), m = await o.getDimensions(a), p = f === "y", x = p ? "top" : "left", w = p ? "bottom" : "right", j = p ? "clientHeight" : "clientWidth", v = r.reference[d] + r.reference[f] - t[f] - r.floating[d], g = t[f] - r.reference[f], y = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(a));
    let b = y ? y[j] : 0;
    (!b || !await (o.isElement == null ? void 0 : o.isElement(y))) && (b = s.floating[j] || r.floating[d]);
    const C = v / 2 - g / 2, E = b / 2 - m[d] / 2 - 1, k = Ur(u[x], E), S = Ur(u[w], E), M = b - m[d] - S, N = b / 2 - m[d] / 2 + C, D = jp(k, N, M), z = !l.arrow && ei(n) != null && N !== D && r.reference[d] / 2 - (N < k ? k : S) - m[d] / 2 < 0, P = z ? N < k ? N - k : N - M : 0;
    return {
      [f]: t[f] + P,
      data: {
        [f]: D,
        centerOffset: N - D - P,
        ...z && {
          alignmentOffset: P
        }
      },
      reset: z
    };
  }
}), XC = function(e) {
  return e === void 0 && (e = {}), {
    name: "flip",
    options: e,
    async fn(t) {
      var n, r;
      const {
        placement: o,
        middlewareData: s,
        rects: l,
        initialPlacement: a,
        platform: c,
        elements: u
      } = t, {
        mainAxis: f = !0,
        crossAxis: d = !0,
        fallbackPlacements: m,
        fallbackStrategy: p = "bestFit",
        fallbackAxisSideDirection: x = "none",
        flipAlignment: w = !0,
        ...j
      } = In(e, t);
      if ((n = s.arrow) != null && n.alignmentOffset)
        return {};
      const v = Wr(o), g = Kt(a), y = Wr(a) === a, b = await (c.isRTL == null ? void 0 : c.isRTL(u.floating)), C = m || (y || !w ? [ha(a)] : $C(a)), E = x !== "none";
      !m && E && C.push(...BC(a, w, x, b));
      const k = [a, ...C], S = await c.detectOverflow(t, j), M = [];
      let N = ((r = s.flip) == null ? void 0 : r.overflows) || [];
      if (f && M.push(S[v]), d) {
        const R = zC(o, l, b);
        M.push(S[R[0]], S[R[1]]);
      }
      if (N = [...N, {
        placement: o,
        overflows: M
      }], !M.every((R) => R <= 0)) {
        var D, z;
        const R = (((D = s.flip) == null ? void 0 : D.index) || 0) + 1, _ = k[R];
        if (_ && (!(d === "alignment" ? g !== Kt(_) : !1) || // We leave the current main axis only if every placement on that axis
        // overflows the main axis.
        N.every((T) => Kt(T.placement) === g ? T.overflows[0] > 0 : !0)))
          return {
            data: {
              index: R,
              overflows: N
            },
            reset: {
              placement: _
            }
          };
        let L = (z = N.filter((O) => O.overflows[0] <= 0).sort((O, T) => O.overflows[1] - T.overflows[1])[0]) == null ? void 0 : z.placement;
        if (!L)
          if (p === "bestFit") {
            var P;
            L = (P = N.filter((O) => {
              const T = Kt(O.placement);
              return !E || T === g || // Create a bias to the `y` side axis due to horizontal
              // reading directions favoring greater width.
              T === "y";
            }).map((O) => [O.placement, O.overflows.reduce((T, A) => T + (A > 0 ? A : 0), 0)]).sort((O, T) => O[1] - T[1])[0]) == null ? void 0 : P[0];
          } else p === "initialPlacement" && (L = a);
        if (o !== L)
          return {
            reset: {
              placement: L
            }
          };
      }
      return {};
    }
  };
};
function YC(e, t) {
  return {
    top: e.top - t.height,
    right: e.right - t.width,
    bottom: e.bottom - t.height,
    left: e.left - t.width
  };
}
function qC(e) {
  return OC.some((t) => e[t] >= 0);
}
const QC = function(e) {
  return e === void 0 && (e = {}), {
    name: "hide",
    options: e,
    async fn(t) {
      const {
        rects: n,
        platform: r
      } = t, {
        strategy: o = "referenceHidden",
        ...s
      } = In(e, t), l = o === "escaped", a = await r.detectOverflow(t, {
        ...s,
        ...l ? {
          altBoundary: !0
        } : {
          elementContext: "reference"
        }
      }), c = YC(a, l ? n.floating : n.reference);
      return {
        data: {
          [o + "Offsets"]: c,
          [o]: qC(c)
        }
      };
    }
  };
}, qy = /* @__PURE__ */ new Set(["left", "top"]);
async function ZC(e, t) {
  const {
    placement: n,
    platform: r,
    elements: o
  } = e, s = await (r.isRTL == null ? void 0 : r.isRTL(o.floating)), l = Wr(n), a = ei(n), c = Kt(n) === "y", u = qy.has(l) ? -1 : 1, f = s && c ? -1 : 1, d = In(t, e);
  let m, p = 0, x;
  return typeof d == "number" ? m = d : (m = d.mainAxis || 0, p = d.crossAxis || 0, x = d.alignmentAxis), a && typeof x == "number" && (p = a === "end" ? x * -1 : x), c ? {
    x: p * f,
    y: m * u
  } : {
    x: m * u,
    y: p * f
  };
}
const JC = function(e) {
  return e === void 0 && (e = 0), {
    name: "offset",
    options: e,
    async fn(t) {
      var n, r;
      const {
        x: o,
        y: s,
        placement: l,
        middlewareData: a
      } = t, c = await ZC(t, e);
      return l === ((n = a.offset) == null ? void 0 : n.placement) && (r = a.arrow) != null && r.alignmentOffset ? {} : {
        x: o + c.x,
        y: s + c.y,
        data: {
          ...c,
          placement: l
        }
      };
    }
  };
}, ek = function(e) {
  return e === void 0 && (e = {}), {
    name: "shift",
    options: e,
    async fn(t) {
      const {
        x: n,
        y: r,
        placement: o,
        platform: s
      } = t, {
        mainAxis: l = !0,
        crossAxis: a = !1,
        limiter: c = {
          fn: (v) => {
            let {
              x: g,
              y
            } = v;
            return {
              x: g,
              y
            };
          }
        },
        ...u
      } = In(e, t), f = await s.detectOverflow(t, u), d = Kt(o), m = bp(d);
      let p = t[m], x = t[d];
      const w = (v, g) => jp(g + f[v === "y" ? "top" : "left"], g, g - f[v === "y" ? "bottom" : "right"]);
      l && (p = w(m, p)), a && (x = w(d, x));
      const j = c.fn({
        ...t,
        [m]: p,
        [d]: x
      });
      return {
        ...j,
        data: {
          x: j.x - n,
          y: j.y - r,
          enabled: {
            [m]: l,
            [d]: a
          }
        }
      };
    }
  };
}, tk = function(e) {
  return e === void 0 && (e = {}), {
    options: e,
    fn(t) {
      const {
        placement: n,
        rects: r,
        middlewareData: o
      } = t, {
        offset: s = 0,
        mainAxis: l = !0,
        crossAxis: a = !0
      } = In(e, t), c = Kt(n), u = bp(c);
      let f = t[u], d = t[c];
      const m = In(s, t), {
        mainAxis: p = 0,
        crossAxis: x = 0
      } = typeof m == "number" ? {
        mainAxis: m
      } : m;
      if (l) {
        const j = u === "y" ? "height" : "width", v = r.reference[u] - r.floating[j] + p, g = r.reference[u] + r.reference[j] - p;
        f < v ? f = v : f > g && (f = g);
      }
      if (a) {
        var w;
        const j = u === "y" ? "width" : "height", v = qy.has(Wr(n)), g = ((w = o.offset) == null ? void 0 : w[c]) || 0, y = r.reference[c] - r.floating[j] + (v ? g : x), b = r.reference[c] + r.reference[j] + (v ? -x : g);
        d < y ? d = y : d > b && (d = b);
      }
      return {
        [u]: f,
        [c]: d
      };
    }
  };
}, nk = function(e) {
  return e === void 0 && (e = {}), {
    name: "size",
    options: e,
    async fn(t) {
      const {
        placement: n,
        rects: r,
        platform: o,
        elements: s
      } = t, {
        apply: l = () => {
        },
        ...a
      } = In(e, t), c = await o.detectOverflow(t, a), u = Wr(n), f = ei(n), d = Kt(n) === "y", {
        width: m,
        height: p
      } = r.floating;
      let x, w;
      d ? (x = u, w = f === (await (o.isRTL == null ? void 0 : o.isRTL(s.floating)) ? "start" : "end") ? "left" : "right") : (w = u, x = f === "end" ? "top" : "bottom");
      const j = p - c.top - c.bottom, v = m - c.left - c.right, g = Ur(p - c[x], j), y = Ur(m - c[w], v), b = t.middlewareData.shift, C = !b;
      let E = g, k = y;
      b != null && b.enabled.x && (k = v), b != null && b.enabled.y && (E = j), C && !f && (d ? k = m - 2 * ur(c.left, c.right) : E = p - 2 * ur(c.top, c.bottom)), await l({
        ...t,
        availableWidth: k,
        availableHeight: E
      });
      const S = await o.getDimensions(s.floating);
      return m !== S.width || p !== S.height ? {
        reset: {
          rects: !0
        }
      } : {};
    }
  };
};
function Wa() {
  return typeof window < "u";
}
function ks(e) {
  return Qy(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function ht(e) {
  var t;
  return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function gn(e) {
  var t;
  return (t = (Qy(e) ? e.ownerDocument : e.document) || window.document) == null ? void 0 : t.documentElement;
}
function Qy(e) {
  return Wa() ? e instanceof Node || e instanceof ht(e).Node : !1;
}
function Ot(e) {
  return Wa() ? e instanceof Element || e instanceof ht(e).Element : !1;
}
function br(e) {
  return Wa() ? e instanceof HTMLElement || e instanceof ht(e).HTMLElement : !1;
}
function Om(e) {
  return !Wa() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof ht(e).ShadowRoot;
}
function Ga(e) {
  const {
    overflow: t,
    overflowX: n,
    overflowY: r,
    display: o
  } = Zt(e);
  return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && o !== "inline" && o !== "contents";
}
function rk(e) {
  return /^(table|td|th)$/.test(ks(e));
}
const Kc = [":popover-open", ":modal"];
function Ka(e) {
  if (typeof e.matches != "function")
    return !1;
  for (let t = 0; t < Kc.length; )
    try {
      if (e.matches(Kc[t]))
        return !0;
      t++;
    } catch {
      Kc.splice(t, 1);
    }
  return !1;
}
const ok = /transform|translate|scale|rotate|perspective|filter/, ik = /paint|layout|strict|content/, kr = (e) => !!e && e !== "none";
let Xc;
function kp(e) {
  const t = Ot(e) ? Zt(e) : e;
  return kr(t.transform) || kr(t.translate) || kr(t.scale) || kr(t.rotate) || kr(t.perspective) || !Ep() && (kr(t.backdropFilter) || kr(t.filter)) || ok.test(t.willChange || "") || ik.test(t.contain || "");
}
function sk(e) {
  let t = Gr(e);
  for (; br(t) && !Wo(t); ) {
    if (kp(t))
      return t;
    if (Ka(t))
      return null;
    t = Gr(t);
  }
  return null;
}
function Ep() {
  return Xc == null && (Xc = typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none")), Xc;
}
function Wo(e) {
  return /^(html|body|#document)$/.test(ks(e));
}
function Zt(e) {
  return ht(e).getComputedStyle(e);
}
function Rp(e) {
  return Ot(e) ? {
    scrollLeft: e.scrollLeft,
    scrollTop: e.scrollTop
  } : {
    scrollLeft: e.scrollX,
    scrollTop: e.scrollY
  };
}
function Gr(e) {
  if (ks(e) === "html")
    return e;
  const t = (
    // Step into the shadow DOM of the parent of a slotted node.
    e.assignedSlot || // DOM Element detected.
    e.parentNode || // ShadowRoot detected.
    Om(e) && e.host || // Fallback.
    gn(e)
  );
  return Om(t) ? t.host : t;
}
function Zy(e) {
  const t = Gr(e);
  return Wo(t) ? (e.ownerDocument || e).body || gn(e) : br(t) && Ga(t) ? t : Zy(t);
}
function Go(e, t, n) {
  var r;
  t === void 0 && (t = []), n === void 0 && (n = !0);
  const o = Zy(e), s = o === ((r = e.ownerDocument) == null ? void 0 : r.body) || o === gn(e), l = ht(o);
  if (s) {
    const a = Td(l);
    return t.concat(
      l,
      l.visualViewport || [],
      // A template content document has neither a body nor a document element.
      o && Ga(o) ? o : [],
      a && n ? Go(a) : []
    );
  } else
    return t.concat(o, Go(o, [], n));
}
function Td(e) {
  return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
function Jy(e) {
  const t = Zt(e);
  let n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0;
  const o = br(e), s = o ? e.offsetWidth : n, l = o ? e.offsetHeight : r, a = fa(n) !== s || fa(r) !== l;
  return a && (n = s, r = l), {
    width: n,
    height: r,
    $: a
  };
}
function Np(e) {
  return Ot(e) ? e : e.contextElement;
}
function cs(e) {
  const t = Np(e);
  if (!br(t))
    return dr(1);
  const n = t.getBoundingClientRect(), {
    width: r,
    height: o,
    $: s
  } = Jy(t), l = (s ? fa(n.width) : n.width) / r, a = (s ? fa(n.height) : n.height) / o;
  return {
    x: l && Number.isFinite(l) ? l : 1,
    y: a && Number.isFinite(a) ? a : 1
  };
}
const lk = /* @__PURE__ */ dr(0);
function ew(e) {
  const t = ht(e);
  return !Ep() || !t.visualViewport ? lk : {
    x: t.visualViewport.offsetLeft,
    y: t.visualViewport.offsetTop
  };
}
function ak(e, t, n) {
  return t === void 0 && (t = !1), !!n && t && n === ht(e);
}
function us(e, t, n, r) {
  t === void 0 && (t = !1), n === void 0 && (n = !1);
  const o = e.getBoundingClientRect(), s = Np(e), l = t && (!r || Ot(r)) ? cs(r || e) : dr(1), a = ak(s, n, r) ? ew(s) : dr(0);
  let c = (o.left + a.x) / l.x, u = (o.top + a.y) / l.y, f = o.width / l.x, d = o.height / l.y;
  if (s && r) {
    const m = ht(s), p = Ot(r) ? ht(r) : r;
    let x = m, w = Td(x);
    for (; w && p !== x; ) {
      const j = cs(w), v = w.getBoundingClientRect(), g = Zt(w), y = v.left + (w.clientLeft + parseFloat(g.paddingLeft)) * j.x, b = v.top + (w.clientTop + parseFloat(g.paddingTop)) * j.y;
      c *= j.x, u *= j.y, f *= j.x, d *= j.y, c += y, u += b, x = ht(w), w = Td(x);
    }
  }
  return ma({
    width: f,
    height: d,
    x: c,
    y: u
  });
}
function ga(e) {
  return e.currentCSSZoom || 1;
}
function Xa(e, t) {
  return t === void 0 && (t = e.getBoundingClientRect()), t.left + e.scrollLeft;
}
function tw(e, t) {
  const n = e.getBoundingClientRect(), r = n.left + t.scrollLeft - Xa(e, n), o = n.top + t.scrollTop;
  return {
    x: r,
    y: o
  };
}
function ck(e) {
  let {
    elements: t,
    rect: n,
    offsetParent: r,
    strategy: o
  } = e;
  const s = o === "fixed", l = gn(r);
  if (r === l)
    return n;
  let a = {
    scrollLeft: 0,
    scrollTop: 0
  }, c = dr(1), u = 0, f = 0;
  const d = br(r);
  if ((d || !s) && ((ks(r) !== "body" || Ga(l)) && (a = Rp(r)), d)) {
    const p = us(r);
    c = cs(r), u = p.x + r.clientLeft * c.x, f = p.y + r.clientTop * c.y;
  }
  const m = !d && !s ? tw(l, a) : dr(0);
  return !Ot(r) && t && (c = dr(ga(t.floating))), {
    width: n.width * c.x,
    height: n.height * c.y,
    x: n.x * c.x - a.scrollLeft * (d ? c.x : 1) + u + m.x,
    y: n.y * c.y - a.scrollTop * (d ? c.y : 1) + f + m.y
  };
}
function uk(e) {
  return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function dk(e) {
  const t = Rp(e), n = e.ownerDocument.body || e, r = ur(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), o = ur(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight);
  let s = -t.scrollLeft + Xa(e);
  const l = -t.scrollTop;
  return Zt(n).direction === "rtl" && (s += ur(e.clientWidth, n.clientWidth) - r), {
    width: r,
    height: o,
    x: s,
    y: l
  };
}
const fk = 25;
function pk(e, t, n) {
  n === void 0 && (n = "viewport");
  const r = n === "layoutViewport", o = ht(e), s = gn(e), l = o.visualViewport;
  let a = s.clientWidth, c = s.clientHeight, u = 0, f = 0;
  if (l) {
    const x = !Ep() || t === "fixed";
    r ? x || (u = -l.offsetLeft, f = -l.offsetTop) : (a = l.width, c = l.height, x && (u = l.offsetLeft, f = l.offsetTop));
  }
  const d = s.getBoundingClientRect(), m = Xa(s, d), p = o.document.compatMode === "BackCompat" ? a - s.clientWidth : s.clientWidth - s.offsetWidth * ga(s);
  if (m <= 0 && p > 0 && p / ga(s.ownerDocument.body || s) <= fk) {
    const x = Zt(s).scrollbarGutter;
    x && x !== "auto" && (a -= p);
  }
  return {
    width: a,
    height: c,
    x: u,
    y: f
  };
}
function hk(e, t) {
  const n = us(e, !0, t === "fixed"), r = n.top + e.clientTop, o = n.left + e.clientLeft, s = cs(e), l = e.clientWidth * s.x, a = e.clientHeight * s.y, c = o * s.x, u = r * s.y;
  return {
    width: l,
    height: a,
    x: c,
    y: u
  };
}
function Lm(e, t, n) {
  let r;
  if (t === "viewport" || t === "layoutViewport")
    r = pk(e, n, t);
  else if (t === "document")
    r = dk(gn(e));
  else if (Ot(t))
    r = hk(t, n);
  else {
    const o = ew(e);
    r = {
      x: t.x - o.x,
      y: t.y - o.y,
      width: t.width,
      height: t.height
    };
  }
  return ma(r);
}
function mk(e, t) {
  const n = t.get(e);
  if (n)
    return n;
  let r = Go(e, [], !1).filter((a) => Ot(a) && !Wo(a)), o = null;
  const s = Zt(e).position === "fixed";
  let l = s ? Gr(e) : e;
  for (; Ot(l) && !Wo(l); ) {
    const a = Zt(l), c = kp(l), u = o ? o.position : s ? "fixed" : "";
    if (!c && (u === "fixed" || u === "absolute" && a.position === "static") ? r = r.filter((d) => d !== l) : o = a, Ka(l)) {
      const d = Go(l, [], !1);
      r = r.filter((m) => !d.includes(m));
      break;
    }
    l = Gr(l);
  }
  return t.set(e, r), r;
}
function gk(e) {
  let {
    element: t,
    boundary: n,
    rootBoundary: r,
    strategy: o
  } = e;
  const l = [...n === "clippingAncestors" ? Ka(t) ? [] : mk(t, this._c) : [].concat(n), r], a = Lm(t, l[0], o);
  let c = a.top, u = a.right, f = a.bottom, d = a.left;
  for (let m = 1; m < l.length; m++) {
    const p = Lm(t, l[m], o);
    c = ur(p.top, c), u = Ur(p.right, u), f = Ur(p.bottom, f), d = ur(p.left, d);
  }
  return {
    width: u - d,
    height: f - c,
    x: d,
    y: c
  };
}
function vk(e) {
  const {
    width: t,
    height: n
  } = Jy(e);
  return {
    width: t,
    height: n
  };
}
function xk(e, t, n, r) {
  const o = br(t), s = gn(t), l = n === "fixed", a = us(e, !0, l, t);
  let c = {
    scrollLeft: 0,
    scrollTop: 0
  }, u = 0, f = 0;
  if ((o || !l) && ((ks(t) !== "body" || Ga(s)) && (c = Rp(t)), o)) {
    const p = us(t, !0, l, t);
    u = p.x + t.clientLeft, f = p.y + t.clientTop;
  }
  o || (u = Xa(s));
  const d = !o && !l ? tw(s, c) : dr(0), m = Ot(t) ? 1 : ga(r);
  return {
    x: (a.left + c.scrollLeft - u - d.x) / m,
    y: (a.top + c.scrollTop - f - d.y) / m,
    width: a.width / m,
    height: a.height / m
  };
}
function Yc(e) {
  return Zt(e).position === "static";
}
function zm(e, t) {
  if (!br(e) || Zt(e).position === "fixed")
    return null;
  if (t)
    return t(e);
  let n = e.offsetParent;
  return gn(e) === n && (n = n.ownerDocument.body), n;
}
function nw(e, t) {
  const n = ht(e);
  if (Ka(e))
    return n;
  if (!br(e)) {
    let o = Gr(e);
    for (; o && !Wo(o); ) {
      if (Ot(o) && !Yc(o))
        return o;
      o = Gr(o);
    }
    return n;
  }
  let r = zm(e, t);
  for (; r && rk(r) && Yc(r); )
    r = zm(r, t);
  return r && Wo(r) && Yc(r) && !kp(r) ? n : r || sk(e) || n;
}
const yk = async function(e) {
  const t = this.getOffsetParent || nw, n = this.getDimensions, r = await n(e.floating);
  return {
    reference: xk(e.reference, await t(e.floating), e.strategy, e.floating),
    floating: {
      x: 0,
      y: 0,
      width: r.width,
      height: r.height
    }
  };
};
function wk(e) {
  return Zt(e).direction === "rtl";
}
const Sk = {
  convertOffsetParentRelativeRectToViewportRelativeRect: ck,
  getDocumentElement: gn,
  getClippingRect: gk,
  getOffsetParent: nw,
  getElementRects: yk,
  getClientRects: uk,
  getDimensions: vk,
  getScale: cs,
  isElement: Ot,
  isRTL: wk
};
function rw(e, t) {
  return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function jk(e, t, n) {
  let r = null, o;
  const s = gn(e);
  function l() {
    var f;
    clearTimeout(o), (f = r) == null || f.disconnect(), r = null;
  }
  function a(f, d) {
    f === void 0 && (f = !1), d === void 0 && (d = 1), l();
    const m = e.getBoundingClientRect(), {
      left: p,
      top: x,
      width: w,
      height: j
    } = m;
    if (f || t(), !w || !j)
      return;
    const v = tl(x), g = tl(s.clientWidth - (p + w)), y = tl(s.clientHeight - (x + j)), b = tl(p), E = {
      rootMargin: -v + "px " + -g + "px " + -y + "px " + -b + "px",
      threshold: jp(0, d, 1) || 1
    };
    let k = !0;
    function S(M) {
      const N = M[0].intersectionRatio;
      if (!rw(m, e.getBoundingClientRect()))
        return a();
      if (N !== d) {
        if (!k)
          return a();
        N ? a(!1, N) : o = setTimeout(() => {
          a(!1, 1e-7);
        }, 1e3);
      }
      k = !1;
    }
    try {
      r = new IntersectionObserver(S, {
        ...E,
        // Handle <iframe>s
        root: s.ownerDocument
      });
    } catch {
      r = new IntersectionObserver(S, E);
    }
    r.observe(e);
  }
  const c = ht(e), u = () => a(n);
  return c.addEventListener("resize", u), a(!0), () => {
    c.removeEventListener("resize", u), l();
  };
}
function bk(e, t, n, r) {
  r === void 0 && (r = {});
  const {
    ancestorScroll: o = !0,
    ancestorResize: s = !0,
    elementResize: l = typeof ResizeObserver == "function",
    layoutShift: a = typeof IntersectionObserver == "function",
    animationFrame: c = !1
  } = r, u = Np(e), f = o || s ? [...u ? Go(u) : [], ...t ? Go(t) : []] : [];
  f.forEach((C) => {
    o && C.addEventListener("scroll", n), s && C.addEventListener("resize", n);
  });
  const d = u && a ? jk(u, n, s) : null;
  let m = -1, p = null, x = -1, w = -1, j = !1;
  l && (p = new ResizeObserver((C) => {
    let E = !1, k = !1;
    C.forEach((S) => {
      let {
        target: M,
        contentRect: N
      } = S;
      if (M !== t) {
        E = !0, k = !0;
        return;
      }
      j && (j = !1, E = !0);
      const {
        width: D,
        height: z
      } = N;
      (D !== x || z !== w) && (E = !0), x = D, w = z;
    }), E && (p && t && (p.unobserve(t), cancelAnimationFrame(m), m = requestAnimationFrame(() => {
      var S;
      (S = p) == null || S.observe(t);
    }), j = k), n());
  }), u && !c && p.observe(u), t && p.observe(t));
  let v, g = null, y = !1;
  c && b();
  function b() {
    const C = us(e);
    g && !rw(g, C) && n(), g = C, y || (v = requestAnimationFrame(b));
  }
  return n(), () => {
    var C;
    f.forEach((E) => {
      o && E.removeEventListener("scroll", n), s && E.removeEventListener("resize", n);
    }), d == null || d(), (C = p) == null || C.disconnect(), p = null, c && (y = !0, cancelAnimationFrame(v));
  };
}
const Ck = JC, kk = ek, Ek = XC, Rk = nk, Nk = QC, Pk = KC, _k = tk, Ik = (e, t, n) => {
  const r = /* @__PURE__ */ new Map(), o = n ?? {}, s = {
    ...Sk,
    ...o.platform,
    _c: r
  };
  return GC(e, t, {
    ...o,
    platform: s
  });
};
var Tk = typeof document < "u", Dk = function() {
}, nl = Tk ? h.useLayoutEffect : Dk;
function va(e, t) {
  if (e === t)
    return !0;
  if (typeof e != typeof t)
    return !1;
  if (typeof e == "function" && e.toString() === t.toString())
    return !0;
  let n, r, o;
  if (e && t && typeof e == "object") {
    if (Array.isArray(e)) {
      if (n = e.length, n !== t.length) return !1;
      for (r = n; r-- !== 0; )
        if (!va(e[r], t[r]))
          return !1;
      return !0;
    }
    if (o = Object.keys(e), n = o.length, n !== Object.keys(t).length)
      return !1;
    for (r = n; r-- !== 0; )
      if (!{}.hasOwnProperty.call(t, o[r]))
        return !1;
    for (r = n; r-- !== 0; ) {
      const s = o[r];
      if (!(s === "_owner" && e.$$typeof) && !va(e[s], t[s]))
        return !1;
    }
    return !0;
  }
  return e !== e && t !== t;
}
function ow(e) {
  return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function $m(e, t) {
  const n = ow(e);
  return Math.round(t * n) / n;
}
const Mk = {
  ...hn
}, Fk = Mk.useInsertionEffect || ((e) => e());
function Vm(e) {
  const t = h.useRef(e);
  return Fk(() => {
    t.current = e;
  }), t;
}
function Ak(e) {
  e === void 0 && (e = {});
  const {
    placement: t = "bottom",
    strategy: n = "absolute",
    middleware: r = [],
    platform: o,
    elements: {
      reference: s,
      floating: l
    } = {},
    transform: a = !0,
    whileElementsMounted: c,
    open: u
  } = e, [f, d] = h.useState({
    x: 0,
    y: 0,
    strategy: n,
    placement: t,
    middlewareData: {},
    isPositioned: !1
  }), [m, p] = h.useState(r);
  va(m, r) || p(r);
  const [x, w] = h.useState(null), [j, v] = h.useState(null), g = h.useCallback((T) => {
    T !== E.current && (E.current = T, w(T));
  }, []), y = h.useCallback((T) => {
    T !== k.current && (k.current = T, v(T));
  }, []), b = s || x, C = l || j, E = h.useRef(null), k = h.useRef(null), S = h.useRef(f), M = c != null, N = Vm(c), D = Vm({
    placement: t,
    strategy: n,
    middleware: m,
    ...o && {
      platform: o
    },
    open: u
  }), z = h.useCallback(() => {
    !E.current || !k.current || Ik(E.current, k.current, D.current).then((T) => {
      const A = {
        ...T,
        // The floating element's position may be recomputed while it's closed
        // but still mounted (such as when transitioning out). To ensure
        // `isPositioned` will be `false` initially on the next open, avoid
        // setting it to `true` when `open === false` (must be specified).
        isPositioned: D.current.open !== !1
      };
      P.current && !va(S.current, A) && (S.current = A, Dt.flushSync(() => {
        d(A);
      }));
    });
  }, [D]);
  nl(() => {
    u === !1 && S.current.isPositioned && (S.current.isPositioned = !1, d((T) => ({
      ...T,
      isPositioned: !1
    })));
  }, [u]);
  const P = h.useRef(!1);
  nl(() => (P.current = !0, () => {
    P.current = !1;
  }), []);
  const R = h.useRef(!1);
  nl(() => {
    if (b && (E.current = b), C && (k.current = C), b && C) {
      if (R.current = !0, N.current)
        return N.current(b, C, z);
      z();
    }
  }, [b, C, z, N, M]), nl(() => {
    b && C && !R.current && z(), R.current = !1;
  }, [b, C, z, M, t, n, m]);
  const _ = h.useMemo(() => ({
    reference: E,
    floating: k,
    setReference: g,
    setFloating: y
  }), [g, y]), L = h.useMemo(() => ({
    reference: b,
    floating: C
  }), [b, C]), O = h.useMemo(() => {
    const T = {
      position: n,
      left: 0,
      top: 0
    };
    if (!L.floating)
      return T;
    const A = $m(L.floating, f.x), I = $m(L.floating, f.y);
    return a ? {
      ...T,
      transform: "translate(" + A + "px, " + I + "px)",
      ...ow(L.floating) >= 1.5 && {
        willChange: "transform"
      }
    } : {
      position: n,
      left: A,
      top: I
    };
  }, [n, a, L.floating, f.x, f.y]);
  return h.useMemo(() => ({
    ...f,
    update: z,
    refs: _,
    elements: L,
    floatingStyles: O
  }), [f, z, _, L, O]);
}
function Ok(e) {
  return {}.hasOwnProperty.call(e, "current");
}
const Lk = (e) => ({
  name: "arrow",
  options: e,
  fn(t) {
    const {
      element: n,
      padding: r
    } = typeof e == "function" ? e(t) : e, o = n && Ok(n) ? n.current : n;
    return o ? Pk({
      element: o,
      padding: r
    }).fn(t) : {};
  }
}), Qr = (e) => (t, n) => ({
  ...e(t),
  options: [t, n]
}), zk = /* @__PURE__ */ Qr(Ck), $k = /* @__PURE__ */ Qr(kk), Vk = /* @__PURE__ */ Qr(_k), Bk = /* @__PURE__ */ Qr(Ek), Hk = /* @__PURE__ */ Qr(Rk), Uk = /* @__PURE__ */ Qr(Nk), Wk = /* @__PURE__ */ Qr(Lk);
var Gk = Object.defineProperty, Kk = (e, t) => Gk(e, "name", { value: t, configurable: !0 });
function Pp(e) {
  const [t, n] = h.useState(void 0);
  return Ve(() => {
    if (e) {
      const r = e.offsetWidth, o = e.offsetHeight;
      n((u) => u && u.width === r && u.height === o ? u : { width: r, height: o });
      let s = r, l = o, a = 0;
      const c = new ResizeObserver((u) => {
        if (!Array.isArray(u) || !u.length)
          return;
        const f = u[0];
        window.cancelAnimationFrame(a), a = window.requestAnimationFrame(() => {
          let d, m;
          if ("borderBoxSize" in f) {
            const p = f.borderBoxSize, x = Array.isArray(p) ? p[0] : p;
            d = x.inlineSize, m = x.blockSize;
          } else
            d = e.offsetWidth, m = e.offsetHeight;
          d === s && m === l || (s = d, l = m, n({ width: d, height: m }));
        });
      });
      return c.observe(e, { box: "border-box" }), () => {
        window.cancelAnimationFrame(a), c.unobserve(e);
      };
    } else
      n(void 0);
  }, [e]), t;
}
Kk(Pp, "useSize");
var Xk = Object.defineProperty, fr = (e, t) => Xk(e, "name", { value: t, configurable: !0 }), Bm = {
  Partial: "partial"
}, qc = {
  Flip: "flip",
  Shift: "shift"
}, Hm = {
  Optimized: "optimized",
  Always: "always"
}, iw = "Popper", [sw, Ya] = /* @__PURE__ */ jr(iw), [Yk, lw] = sw(iw), aw = /* @__PURE__ */ fr((e) => {
  const { __scopePopper: t, children: n } = e, r = h.useRef(null), [o] = h.useState(() => /* @__PURE__ */ new Set()), [s, l] = h.useState(void 0), a = h.useCallback(
    (u) => {
      r.current = u;
      for (const f of o)
        f(u);
    },
    [o]
  ), c = h.useCallback(
    (u) => (o.add(u), () => {
      o.delete(u);
    }),
    [o]
  );
  return /* @__PURE__ */ i.jsx(
    Yk,
    {
      scope: t,
      anchorRef: r,
      onAnchorChange: a,
      subscribeToAnchorChange: c,
      placementState: s,
      setPlacementState: l,
      children: n
    }
  );
}, "Popper"), qk = "PopperAnchor", cw = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fr(function(t, n) {
    const { __scopePopper: r, virtualRef: o, ...s } = t, l = lw(qk, r), a = h.useRef(null), c = l.onAnchorChange, u = h.useCallback(
      (x) => {
        a.current = x, x && c(x);
      },
      [c]
    ), f = we(n, u);
    h.useEffect(() => {
      const x = (o == null ? void 0 : o.current) || a.current;
      l.anchorRef.current !== x && c(x);
    });
    const d = l.placementState && qa(l.placementState), m = d == null ? void 0 : d[0], p = d == null ? void 0 : d[1];
    return o ? null : /* @__PURE__ */ i.jsx(
      xe.div,
      {
        "data-radix-popper-side": m,
        "data-radix-popper-align": p,
        ...s,
        ref: f
      }
    );
  }, "PopperAnchor")
), uw = "PopperContent", [Qk, iD] = sw(uw), dw = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fr(function(t, n) {
    var ae, ne, te, pe, xn, ro, Lt;
    const {
      __scopePopper: r,
      side: o = "bottom",
      sideOffset: s = 0,
      align: l = "center",
      alignOffset: a = 0,
      arrowPadding: c = 0,
      avoidCollisions: u = !0,
      collisionBoundary: f = [],
      collisionPadding: d = 0,
      collisionStrategy: m = qc.Flip,
      sticky: p = Bm.Partial,
      hideWhenDetached: x = !1,
      updatePositionStrategy: w = Hm.Optimized,
      onPlaced: j,
      ...v
    } = t, g = lw(uw, r), [y, b] = h.useState(null), { anchorRef: C, subscribeToAnchorChange: E } = g;
    Ve(() => (b(C.current), E(b)), [C, E]);
    const [k, S] = h.useState(null), M = we(n, S), [N, D] = h.useState(null), z = Pp(N), P = (z == null ? void 0 : z.width) ?? 0, R = (z == null ? void 0 : z.height) ?? 0, _ = o + (l !== "center" ? "-" + l : ""), L = typeof d == "number" ? d : { top: 0, right: 0, bottom: 0, left: 0, ...d }, O = Array.isArray(f) ? f : [f], T = O.length > 0, A = {
      padding: L,
      boundary: O.filter(fw),
      // with `strategy: 'fixed'`, this is the only way to get it to respect boundaries
      altBoundary: T
    }, { refs: I, floatingStyles: $, placement: F, isPositioned: V, middlewareData: W } = Ak({
      // default to `fixed` strategy so users don't have to pick and we also avoid focus scroll issues
      strategy: "fixed",
      placement: _,
      whileElementsMounted: /* @__PURE__ */ fr((...zn) => bk(...zn, {
        animationFrame: w === Hm.Always
      }), "whileElementsMounted"),
      elements: {
        reference: y
      },
      middleware: [
        zk({ mainAxis: s + R, alignmentAxis: a }),
        u && $k({
          mainAxis: !0,
          crossAxis: m === qc.Shift,
          // Spread rather than passing `limiter: undefined`, which
          // `exactOptionalPropertyTypes` rejects for Floating UI's optional option.
          ...p === Bm.Partial ? { limiter: Vk() } : {},
          ...A
        }),
        u && m === qc.Flip && Bk({ ...A }),
        Hk({
          ...A,
          apply: /* @__PURE__ */ fr(({ elements: zn, rects: Cr, availableWidth: Ds, availableHeight: Ms }) => {
            const { width: hc, height: mc } = Cr.reference, zt = zn.floating.style;
            zt.setProperty("--radix-popper-available-width", `${Ds}px`), zt.setProperty("--radix-popper-available-height", `${Ms}px`), zt.setProperty("--radix-popper-anchor-width", `${hc}px`), zt.setProperty("--radix-popper-anchor-height", `${mc}px`);
          }, "apply")
        }),
        N && Wk({ element: N, padding: c }),
        Zk({ arrowWidth: P, arrowHeight: R }),
        x && // `hide` detects whether the anchor (reference) is clipped, so when
        // no explicit `collisionBoundary` is set we omit `boundary` entirely
        // and fall back to Floating UI's default clipping ancestors (e.g. a
        // scrollable menu). This lets an occluded submenu hide once its anchor
        // scrolls out of view (#3237). The collision/size middlewares
        // deliberately keep the viewport-based default to avoid clamping
        // content rendered inside transformed or overflow-clipping portal
        // containers. The key is omitted rather than set to `undefined`
        // because `exactOptionalPropertyTypes` rejects the explicit value.
        Uk(
          T ? { strategy: "referenceHidden", ...A } : {
            strategy: "referenceHidden",
            padding: A.padding,
            altBoundary: A.altBoundary
          }
        )
      ]
    }), H = g.setPlacementState;
    Ve(() => (H(F), () => {
      H(void 0);
    }), [F, H]);
    const [U, Y] = qa(F), se = pn(j);
    Ve(() => {
      V && (se == null || se());
    }, [V, se]);
    const re = (ae = W.arrow) == null ? void 0 : ae.x, he = (ne = W.arrow) == null ? void 0 : ne.y, Ln = ((te = W.arrow) == null ? void 0 : te.centerOffset) !== 0, [X, le] = h.useState();
    return Ve(() => {
      k && le(window.getComputedStyle(k).zIndex);
    }, [k]), /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: I.setFloating,
        "data-radix-popper-content-wrapper": "",
        style: {
          ...$,
          transform: V ? $.transform : "translate(0, -200%)",
          // keep off the page when measuring
          minWidth: "max-content",
          zIndex: X,
          "--radix-popper-transform-origin": [
            (pe = W.transformOrigin) == null ? void 0 : pe.x,
            (xn = W.transformOrigin) == null ? void 0 : xn.y
          ].join(" "),
          // hide the content if using the hide middleware and should be hidden
          // set visibility to hidden and disable pointer events so the UI behaves
          // as if the PopperContent isn't there at all
          ...((ro = W.hide) == null ? void 0 : ro.referenceHidden) && {
            visibility: "hidden",
            pointerEvents: "none"
          }
        },
        dir: t.dir,
        children: /* @__PURE__ */ i.jsx(
          Qk,
          {
            scope: r,
            placedSide: U,
            placedAlign: Y,
            onArrowChange: D,
            arrowX: re,
            arrowY: he,
            shouldHideArrow: Ln,
            children: /* @__PURE__ */ i.jsx(
              xe.div,
              {
                "data-side": U,
                "data-align": Y,
                ...v,
                ref: M,
                style: {
                  ...v.style,
                  // if the PopperContent hasn't been placed yet (not all
                  // measurements done) we prevent animations so that users'
                  // animations don't kick in too early from the wrong sides.
                  animation: V ? (Lt = v.style) == null ? void 0 : Lt.animation : "none"
                }
              }
            )
          }
        )
      }
    );
  }, "PopperContent")
);
function fw(e) {
  return e !== null;
}
fr(fw, "isNotNull");
var Zk = /* @__PURE__ */ fr((e) => ({
  name: "transformOrigin",
  options: e,
  fn(t) {
    var j, v, g;
    const { placement: n, rects: r, middlewareData: o } = t, l = ((j = o.arrow) == null ? void 0 : j.centerOffset) !== 0, a = l ? 0 : e.arrowWidth, c = l ? 0 : e.arrowHeight, [u, f] = qa(n), d = { start: "0%", center: "50%", end: "100%" }[f], m = (((v = o.arrow) == null ? void 0 : v.x) ?? 0) + a / 2, p = (((g = o.arrow) == null ? void 0 : g.y) ?? 0) + c / 2;
    let x = "", w = "";
    return u === "bottom" ? (x = l ? d : `${m}px`, w = `${-c}px`) : u === "top" ? (x = l ? d : `${m}px`, w = `${r.floating.height + c}px`) : u === "right" ? (x = `${-c}px`, w = l ? d : `${p}px`) : u === "left" && (x = `${r.floating.width + c}px`, w = l ? d : `${p}px`), { data: { x, y: w } };
  }
}), "transformOrigin");
function qa(e) {
  const [t, n = "center"] = e.split("-");
  return [t, n];
}
fr(qa, "getSideAndAlignFromPlacement");
var Jk = Object.defineProperty, Zr = (e, t) => Jk(e, "name", { value: t, configurable: !0 }), eE = h.createContext(null), _p = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ Zr(function(t, n) {
    var m;
    const { container: r, ...o } = t, s = h.useContext(eE), l = h.useContext(Ip), a = h.useRef(null), c = h.useCallback(
      (p) => {
        var x;
        (x = a.current) == null || x.call(a), a.current = p && l ? l.register(p) : null;
      },
      [l]
    ), u = we(n, c);
    if (!tE())
      return null;
    const d = r || s || ((m = globalThis == null ? void 0 : globalThis.document) == null ? void 0 : m.body) || null;
    return d ? Dt.createPortal(/* @__PURE__ */ i.jsx(xe.div, { ...o, ref: u }), d) : null;
  }, "Portal")
), Ip = h.createContext(null);
function Qa({ registry: e, children: t }) {
  return /* @__PURE__ */ i.jsx(Ip.Provider, { value: e, children: t });
}
Zr(Qa, "PortalRegistryProvider");
function Za() {
  const e = h.useContext(Ip), [t] = h.useState(() => {
    const n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set();
    return {
      elements: n,
      register(o) {
        n.add(o);
        for (const l of r)
          Dd(l, o);
        const s = e == null ? void 0 : e.register(o);
        return () => {
          var l;
          n.delete(o);
          for (const { cleanups: a } of r)
            (l = a.get(o)) == null || l(), a.delete(o);
          s == null || s();
        };
      },
      subscribe(o) {
        const s = { listener: o, cleanups: /* @__PURE__ */ new Map() };
        r.add(s);
        for (const l of n)
          Dd(s, l);
        return () => {
          r.delete(s);
        };
      }
    };
  });
  return t;
}
Zr(Za, "usePortalRegistry");
function Dd(e, t) {
  const n = e.listener(t);
  n && e.cleanups.set(t, n);
}
Zr(Dd, "notifySubscription");
var pw = hn[" useSyncExternalStore ".trim().toString()];
function hw() {
  return () => {
  };
}
Zr(hw, "subscribe");
function mw() {
  return pw(
    hw,
    () => !0,
    () => !1
  );
}
Zr(mw, "useIsHydratedModern");
function gw() {
  const [e, t] = h.useState(!1);
  return Ve(() => t(!0), []), e;
}
Zr(gw, "useIsHydratedLegacy");
var tE = typeof pw == "function" ? mw : gw, nE = Object.defineProperty, Tn = (e, t) => nE(e, "name", { value: t, configurable: !0 });
function vw(e, t) {
  const [n, r] = h.useState(e), o = h.useRef(n), s = h.useCallback(
    (l) => {
      const c = t[o.current][l];
      c !== void 0 && (o.current = c, r(c));
    },
    [t]
  );
  return [n, s];
}
Tn(vw, "useStateMachine");
var ti = /* @__PURE__ */ Tn((e) => {
  const { present: t, children: n } = e, r = xw(t), o = typeof n == "function" ? n({ present: r.isPresent }) : h.Children.only(n), s = yw(r.ref, ww(o));
  return typeof n == "function" || r.isPresent ? h.cloneElement(o, { ref: s }) : null;
}, "Presence"), rE = {
  mounted: {
    UNMOUNT: "unmounted",
    ANIMATION_OUT: "unmountSuspended"
  },
  unmountSuspended: {
    MOUNT: "mounted",
    ANIMATION_END: "unmounted"
  },
  unmounted: {
    MOUNT: "mounted"
  }
};
function xw(e) {
  const [t, n] = h.useState(), r = h.useRef(null), o = h.useRef(e), s = h.useRef("none"), l = h.useRef(void 0), a = e ? "mounted" : "unmounted", [c, u] = vw(a, rE);
  return h.useEffect(() => {
    c === "mounted" ? (s.current = l.current ?? ho(r.current), l.current = void 0) : s.current = "none";
  }, [c]), Ve(() => {
    const f = r.current, d = o.current;
    if (d !== e) {
      const p = s.current, x = ho(f);
      e ? (l.current = x, u("MOUNT")) : x === "none" || (f == null ? void 0 : f.display) === "none" ? u("UNMOUNT") : u(d && p !== x ? "ANIMATION_OUT" : "UNMOUNT"), o.current = e;
    }
  }, [e, u]), Ve(() => {
    if (t) {
      let f;
      const d = t.ownerDocument.defaultView ?? window, m = /* @__PURE__ */ Tn((x) => {
        const j = ho(r.current).includes(CSS.escape(x.animationName));
        if (x.target === t && j && (u("ANIMATION_END"), !o.current)) {
          const v = t.style.animationFillMode;
          t.style.animationFillMode = "forwards", f = d.setTimeout(() => {
            t.style.animationFillMode === "forwards" && (t.style.animationFillMode = v);
          });
        }
      }, "handleAnimationEnd"), p = /* @__PURE__ */ Tn((x) => {
        x.target === t && (s.current = ho(r.current));
      }, "handleAnimationStart");
      return t.addEventListener("animationstart", p), t.addEventListener("animationcancel", m), t.addEventListener("animationend", m), () => {
        d.clearTimeout(f), t.removeEventListener("animationstart", p), t.removeEventListener("animationcancel", m), t.removeEventListener("animationend", m);
      };
    } else
      u("ANIMATION_END");
  }, [t, u]), {
    isPresent: ["mounted", "unmountSuspended"].includes(c),
    ref: h.useCallback((f) => {
      if (f) {
        const d = getComputedStyle(f);
        r.current = d, l.current = ho(d);
      } else
        r.current = null;
      n(f);
    }, [])
  };
}
Tn(xw, "usePresence");
function _l(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
Tn(_l, "setRef");
function yw(...e) {
  const t = h.useRef(e);
  t.current = e;
  const n = h.useRef([]);
  return h.useCallback((r) => {
    if (r === null) {
      const a = n.current;
      n.current = [];
      for (const c of a)
        _l(c, null);
      return;
    }
    const o = t.current;
    n.current = o;
    let s = !1;
    const l = o.map((a) => {
      const c = _l(a, r);
      return !s && typeof c == "function" && (s = !0), c;
    });
    if (s)
      return () => {
        n.current = [];
        for (let a = 0; a < l.length; a++) {
          const c = l[a];
          typeof c == "function" ? c() : _l(o[a], null);
        }
      };
  }, []);
}
Tn(yw, "useStableComposedRefs");
function ho(e) {
  return (e == null ? void 0 : e.animationName) || "none";
}
Tn(ho, "getAnimationName");
function ww(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
Tn(ww, "getElementRef");
var oE = Object.defineProperty, iE = (e, t) => oE(e, "name", { value: t, configurable: !0 }), Um = hn[" useEffectEvent ".trim().toString()], Wm = hn[" useInsertionEffect ".trim().toString()];
function Sw(e) {
  if (typeof Um == "function")
    return Um(e);
  const t = h.useRef(() => {
    throw new Error("Cannot call an event handler while rendering.");
  });
  return typeof Wm == "function" ? Wm(() => {
    t.current = e;
  }) : Ve(() => {
    t.current = e;
  }), h.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
iE(Sw, "useEffectEvent");
var sE = Object.defineProperty, Es = (e, t) => sE(e, "name", { value: t, configurable: !0 }), lE = hn[" useInsertionEffect ".trim().toString()] || Ve;
function Ko({
  prop: e,
  defaultProp: t,
  onChange: n = /* @__PURE__ */ Es(() => {
  }, "onChange"),
  caller: r
}) {
  const [o, s, l] = jw({
    defaultProp: t,
    onChange: n
  }), a = e !== void 0, c = a ? e : o, u = h.useCallback(
    (f) => {
      var d;
      if (a) {
        const m = bw(f) ? f(e) : f;
        m !== e && ((d = l.current) == null || d.call(l, m));
      } else
        s(f);
    },
    [a, e, s, l]
  );
  return [c, u];
}
Es(Ko, "useControllableState");
function jw({
  defaultProp: e,
  onChange: t
}) {
  const [n, r] = h.useState(e), o = h.useRef(n), s = h.useRef(t);
  return lE(() => {
    s.current = t;
  }, [t]), h.useEffect(() => {
    var l;
    o.current !== n && ((l = s.current) == null || l.call(s, n), o.current = n);
  }, [n, o]), [n, r, s];
}
Es(jw, "useUncontrolledState");
function bw(e) {
  return typeof e == "function";
}
Es(bw, "isFunction");
var Gm = Symbol("RADIX:SYNC_STATE");
function aE(e, t, n, r) {
  const { prop: o, defaultProp: s, onChange: l, caller: a } = t, c = o !== void 0, u = Sw(l), f = [{ ...n, state: s }];
  r && f.push(r);
  const [d, m] = h.useReducer(
    (j, v) => {
      if (v.type === Gm)
        return { ...j, state: v.state };
      const g = e(j, v);
      return c && !Object.is(g.state, j.state) && u(g.state), g;
    },
    ...f
  ), p = d.state, x = h.useRef(p);
  h.useEffect(() => {
    x.current !== p && (x.current = p, c || u(p));
  }, [p, x, c]);
  const w = h.useMemo(() => o !== void 0 ? { ...d, state: o } : d, [d, o]);
  return h.useEffect(() => {
    c && !Object.is(o, d.state) && m({ type: Gm, state: o });
  }, [o, d.state, c]), [w, m];
}
Es(aE, "useControllableStateReducer");
var cE = Object.freeze({
  // See: https://github.com/twbs/bootstrap/blob/main/scss/mixins/_visually-hidden.scss
  position: "absolute",
  border: 0,
  width: 1,
  height: 1,
  padding: 0,
  margin: -1,
  overflow: "hidden",
  clip: "rect(0, 0, 0, 0)",
  whiteSpace: "nowrap",
  wordWrap: "normal"
}), uE = Object.defineProperty, ie = (e, t) => uE(e, "name", { value: t, configurable: !0 }), vi = /* @__PURE__ */ new WeakMap(), rl = /* @__PURE__ */ new WeakMap(), Qc = 0, Zc = /* @__PURE__ */ new Map(), dE = /* @__PURE__ */ new Set([
  //
  "link",
  "meta",
  "noscript",
  "script",
  "style",
  "template"
]), Km = "[aria-live], [data-radix-aria-hidden-exclude]", Md = "radix-aria-hidden-exclude-mount", Fd = "radix-aria-hidden-exclude-unmount";
function fE(e) {
  Mp(
    e,
    new Event(Md, { bubbles: !0, composed: !0 })
  );
}
ie(fE, "notifyExcludedElementMounted");
function pE(e) {
  Mp(
    e,
    new Event(Fd, { bubbles: !0, composed: !0 })
  );
}
ie(pE, "notifyExcludedElementUnmounting");
var Xm;
function Cw() {
  const e = /* @__PURE__ */ ie((t, n) => Object.getOwnPropertyDescriptor(t, n).get, "getNativeGetter");
  return {
    nodeType: e(Node.prototype, "nodeType"),
    parentNode: e(Node.prototype, "parentNode"),
    parentElement: e(Node.prototype, "parentElement"),
    isConnected: e(Node.prototype, "isConnected"),
    contains: Node.prototype.contains,
    localName: e(Element.prototype, "localName"),
    firstElementChild: e(Element.prototype, "firstElementChild"),
    nextElementSibling: e(Element.prototype, "nextElementSibling"),
    getAttribute: Element.prototype.getAttribute,
    setAttribute: Element.prototype.setAttribute,
    removeAttribute: Element.prototype.removeAttribute,
    querySelectorAll: Element.prototype.querySelectorAll,
    getElementsByTagName: Element.prototype.getElementsByTagName,
    addEventListener: EventTarget.prototype.addEventListener,
    removeEventListener: EventTarget.prototype.removeEventListener,
    dispatchEvent: EventTarget.prototype.dispatchEvent
  };
}
ie(Cw, "getNativeDomMembers");
function Oe() {
  return Xm ?? (Xm = Cw()), Xm;
}
ie(Oe, "getNativeDom");
function Ja(e) {
  return Oe().nodeType.call(e) === Node.ELEMENT_NODE;
}
ie(Ja, "isElement");
function ds(e) {
  return Oe().parentNode.call(e);
}
ie(ds, "getParentNode");
function kw(e) {
  return Oe().parentElement.call(e);
}
ie(kw, "getParentElement");
function Il(e) {
  return Oe().isConnected.call(e);
}
ie(Il, "isConnected");
function Rt(e, t) {
  return Oe().contains.call(e, t);
}
ie(Rt, "contains");
function xa(e) {
  return Oe().localName.call(e);
}
ie(xa, "getLocalName");
function Tp(e) {
  return Ja(e) ? Oe().firstElementChild.call(e) : e.firstElementChild;
}
ie(Tp, "getFirstElementChild");
function Dp(e) {
  return Oe().nextElementSibling.call(e);
}
ie(Dp, "getNextElementSibling");
function Ew(e, t) {
  return Oe().getAttribute.call(e, t);
}
ie(Ew, "getAttribute");
function Ad(e, t, n) {
  Oe().setAttribute.call(e, t, n);
}
ie(Ad, "setAttribute");
function Od(e, t) {
  Oe().removeAttribute.call(e, t);
}
ie(Od, "removeAttribute");
function Ld(e, t) {
  return Ja(e) ? Oe().querySelectorAll.call(e, t) : e.querySelectorAll(t);
}
ie(Ld, "querySelectorAll");
function Tl(e) {
  const t = [], n = /* @__PURE__ */ ie((r) => {
    "assignedNodes" in r && typeof r.assignedNodes == "function" && r.assignedNodes().length > 0 && t.push(r);
  }, "addIfRendering");
  Ja(e) && xa(e) === "slot" && n(e);
  for (let r = Tp(e); r !== null; r = Dp(r)) {
    xa(r) === "slot" && n(r);
    for (const o of Oe().getElementsByTagName.call(r, "slot"))
      n(o);
  }
  return t;
}
ie(Tl, "getRenderingSlots");
function zd(e, t, n) {
  Oe().addEventListener.call(e, t, n);
}
ie(zd, "addEventListener");
function $d(e, t, n) {
  Oe().removeEventListener.call(e, t, n);
}
ie($d, "removeEventListener");
function Mp(e, t) {
  Oe().dispatchEvent.call(e, t);
}
ie(Mp, "dispatchEvent");
function Fr(e) {
  const t = ds(e);
  return t ? Oe().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ? t : null : Fr(t) : null;
}
ie(Fr, "getContainingShadowRoot");
function Rw(e) {
  var t;
  return ((t = Fr(e)) == null ? void 0 : t.host) ?? null;
}
ie(Rw, "unwrapHost");
function Vd(e) {
  return e.composedPath()[0] ?? e.target;
}
ie(Vd, "getEventTarget");
function Nw(e) {
  const t = ds(e);
  return t && Oe().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ?? null : kw(e);
}
ie(Nw, "getComposedParentElement");
function Fp(e, t) {
  if (Rt(e, t))
    return t;
  const n = Rw(t);
  return n && Rt(e, n) ? n : null;
}
ie(Fp, "getCorrectedTarget");
function Pw(e, t) {
  const n = /* @__PURE__ */ new Map();
  for (const r of t) {
    const o = Fp(e, r);
    o && n.set(r, o);
  }
  return n;
}
ie(Pw, "correctTargets");
function Ap(e, t, n, r) {
  const o = Pw(t, e), s = Zc.get(n) ?? /* @__PURE__ */ new WeakMap();
  Zc.set(n, s);
  const l = /* @__PURE__ */ new Set(), a = /* @__PURE__ */ new WeakSet(), c = new Map(o);
  for (const P of Ld(t, Km))
    c.set(P, P);
  const u = /* @__PURE__ */ new Set();
  for (const [P, R] of o) {
    if (R === P)
      continue;
    a.add(R);
    const _ = Fr(P);
    _ && !g(R) && (u.add(_), w(_));
  }
  let f = /* @__PURE__ */ new Set(), d = /* @__PURE__ */ new Set(), m = !1;
  x(t, c.values());
  for (const P of u)
    j(P);
  return Qc++, zd(t, Md, E), zd(t, Fd, k), Object.assign(/* @__PURE__ */ ie(() => {
    m = !0, $d(t, Md, E), $d(t, Fd, k);
    for (const P of l)
      b(P);
    Qc--, Qc || (vi = /* @__PURE__ */ new WeakMap(), rl = /* @__PURE__ */ new WeakMap(), Zc.clear());
  }, "undo"), {
    keep(P) {
      return m || S(P), () => M(P);
    }
  });
  function x(P, R) {
    f = /* @__PURE__ */ new Set(), d = new Set(c.keys());
    for (const _ of R)
      D(_);
    z(P), f.clear(), d.clear();
  }
  function w(P) {
    a.add(P.host);
    for (const R of Ld(P, Km))
      c.has(R) || c.set(R, P.host);
  }
  function j(P) {
    const R = Tl(P);
    for (const _ of c.keys())
      Rt(P, _) && R.push(_);
    x(P, R);
  }
  function v(P, R) {
    return P !== null && Rt(P, R) && Tl(R).length > 0;
  }
  function g(P) {
    for (const R of c.keys())
      if (Rt(R, P))
        return !0;
    return !1;
  }
  function y(P) {
    const R = Ew(P, r), _ = r === "inert" ? R !== null : R !== null && R !== "false", L = (vi.get(P) || 0) + 1, O = (s.get(P) || 0) + 1;
    vi.set(P, L), s.set(P, O), l.add(P), L === 1 && _ && rl.set(P, !0), O === 1 && Ad(P, n, "true"), _ || Ad(P, r, "true");
  }
  function b(P) {
    const R = vi.get(P) - 1, _ = s.get(P) - 1;
    vi.set(P, R), s.set(P, _), l.delete(P), R || (rl.has(P) || Od(P, r), rl.delete(P)), _ || Od(P, n);
  }
  function C(P) {
    for (const [R, _] of c)
      if (Rt(P, R) || _ !== R && Rt(P, _))
        return !0;
    return !1;
  }
  function E(P) {
    S(Vd(P));
  }
  function k(P) {
    M(Vd(P));
  }
  function S(P) {
    if (c.has(P))
      return;
    const R = Fp(t, P);
    if (!R)
      return;
    let _ = null, L = !1, O = P;
    for (; O; ) {
      if (l.has(O)) {
        _ = O;
        break;
      }
      a.has(O) && (L = !0), O = N(O);
    }
    if (!_ && !L || (c.set(P, R), R !== P && a.add(R), !_))
      return;
    if (b(_), Rt(_, P)) {
      const A = Fr(_) !== null;
      x(_, [
        P,
        ...A ? Tl(_) : []
      ]);
      return;
    }
    const T = Fr(P);
    T && w(T), x(_, [R]), T && j(T);
  }
  function M(P) {
    const R = c.get(P);
    if (!R)
      return;
    const _ = [];
    let L = N(P);
    for (; L; )
      _.push(L), L = N(L);
    const O = R === P ? null : Fr(P);
    queueMicrotask(() => {
      if (m || Il(P))
        return;
      c.delete(P);
      for (const [I, $] of c)
        $ !== I && !Il(I) && c.delete(I);
      let T = null;
      for (const I of _)
        if (Il(I)) {
          if (C(I) || g(I))
            break;
          a.has(I) && !v(O, I) && (T = I);
        }
      if (!T)
        return;
      const A = O !== null && Rt(T, R);
      for (const I of l)
        (Rt(T, I) || A && Rt(O, I)) && b(I);
      y(T);
    });
  }
  function N(P) {
    return ds(P) === t ? null : Nw(P);
  }
  function D(P) {
    !P || f.has(P) || (f.add(P), D(ds(P)));
  }
  function z(P) {
    if (!(!P || d.has(P))) {
      a.add(P);
      for (let R = Tp(P); R !== null; R = Dp(R))
        if (!dE.has(xa(R)))
          if (f.has(R))
            z(R);
          else
            try {
              y(R);
            } catch {
            }
    }
  }
}
ie(Ap, "applyAttributeToOthers");
function Rs(e, t, n = "data-aria-hidden") {
  return Ap(e, t, n, "aria-hidden");
}
ie(Rs, "hideOthers");
function _w(e, t, n = "data-inert-ed") {
  return Ap(e, t, n, "inert");
}
ie(_w, "inertOthers");
function Iw() {
  return typeof HTMLElement < "u" && HTMLElement.prototype.hasOwnProperty("inert");
}
ie(Iw, "supportsInert");
function hE(e, t, n = "data-suppressed") {
  return (Iw() ? _w : Rs)(e, t, n);
}
ie(hE, "suppressOthers");
var mE = Object.defineProperty, Tw = (e, t) => mE(e, "name", { value: t, configurable: !0 });
function gE(e, t) {
  return e.width === t.width && e.height === t.height && e.top === t.top && e.right === t.right && e.bottom === t.bottom && e.left === t.left;
}
Tw(gE, "rectEquals");
function Bd(e, [t, n]) {
  return Math.min(n, Math.max(t, e));
}
Tw(Bd, "clamp");
var an = function() {
  return an = Object.assign || function(t) {
    for (var n, r = 1, o = arguments.length; r < o; r++) {
      n = arguments[r];
      for (var s in n) Object.prototype.hasOwnProperty.call(n, s) && (t[s] = n[s]);
    }
    return t;
  }, an.apply(this, arguments);
};
function Dw(e, t) {
  var n = {};
  for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
  if (e != null && typeof Object.getOwnPropertySymbols == "function")
    for (var o = 0, r = Object.getOwnPropertySymbols(e); o < r.length; o++)
      t.indexOf(r[o]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[o]) && (n[r[o]] = e[r[o]]);
  return n;
}
function vE(e, t, n) {
  if (n || arguments.length === 2) for (var r = 0, o = t.length, s; r < o; r++)
    (s || !(r in t)) && (s || (s = Array.prototype.slice.call(t, 0, r)), s[r] = t[r]);
  return e.concat(s || Array.prototype.slice.call(t));
}
var Dl = "right-scroll-bar-position", Ml = "width-before-scroll-bar", xE = "with-scroll-bars-hidden", yE = "--removed-body-scroll-bar-size";
function Jc(e, t) {
  return typeof e == "function" ? e(t) : e && (e.current = t), e;
}
function wE(e, t) {
  var n = h.useState(function() {
    return {
      // value
      value: e,
      // last callback
      callback: t,
      // "memoized" public interface
      facade: {
        get current() {
          return n.value;
        },
        set current(r) {
          var o = n.value;
          o !== r && (n.value = r, n.callback(r, o));
        }
      }
    };
  })[0];
  return n.callback = t, n.facade;
}
var SE = typeof window < "u" ? h.useLayoutEffect : h.useEffect, Ym = /* @__PURE__ */ new WeakMap();
function jE(e, t) {
  var n = wE(null, function(r) {
    return e.forEach(function(o) {
      return Jc(o, r);
    });
  });
  return SE(function() {
    var r = Ym.get(n);
    if (r) {
      var o = new Set(r), s = new Set(e), l = n.current;
      o.forEach(function(a) {
        s.has(a) || Jc(a, null);
      }), s.forEach(function(a) {
        o.has(a) || Jc(a, l);
      });
    }
    Ym.set(n, e);
  }, [e]), n;
}
function bE(e) {
  return e;
}
function CE(e, t) {
  t === void 0 && (t = bE);
  var n = [], r = !1, o = {
    read: function() {
      if (r)
        throw new Error("Sidecar: could not `read` from an `assigned` medium. `read` could be used only with `useMedium`.");
      return n.length ? n[n.length - 1] : e;
    },
    useMedium: function(s) {
      var l = t(s, r);
      return n.push(l), function() {
        n = n.filter(function(a) {
          return a !== l;
        });
      };
    },
    assignSyncMedium: function(s) {
      for (r = !0; n.length; ) {
        var l = n;
        n = [], l.forEach(s);
      }
      n = {
        push: function(a) {
          return s(a);
        },
        filter: function() {
          return n;
        }
      };
    },
    assignMedium: function(s) {
      r = !0;
      var l = [];
      if (n.length) {
        var a = n;
        n = [], a.forEach(s), l = n;
      }
      var c = function() {
        var f = l;
        l = [], f.forEach(s);
      }, u = function() {
        return Promise.resolve().then(c);
      };
      u(), n = {
        push: function(f) {
          l.push(f), u();
        },
        filter: function(f) {
          return l = l.filter(f), n;
        }
      };
    }
  };
  return o;
}
function kE(e) {
  e === void 0 && (e = {});
  var t = CE(null);
  return t.options = an({ async: !0, ssr: !1 }, e), t;
}
var Mw = function(e) {
  var t = e.sideCar, n = Dw(e, ["sideCar"]);
  if (!t)
    throw new Error("Sidecar: please provide `sideCar` property to import the right car");
  var r = t.read();
  if (!r)
    throw new Error("Sidecar medium not found");
  return h.createElement(r, an({}, n));
};
Mw.isSideCarExport = !0;
function EE(e, t) {
  return e.useMedium(t), Mw;
}
var Fw = kE(), eu = function() {
}, ec = h.forwardRef(function(e, t) {
  var n = h.useRef(null), r = h.useState({
    onScrollCapture: eu,
    onWheelCapture: eu,
    onTouchMoveCapture: eu
  }), o = r[0], s = r[1], l = e.forwardProps, a = e.children, c = e.className, u = e.removeScrollBar, f = e.enabled, d = e.shards, m = e.sideCar, p = e.noRelative, x = e.noIsolation, w = e.inert, j = e.allowPinchZoom, v = e.as, g = v === void 0 ? "div" : v, y = e.gapMode, b = Dw(e, ["forwardProps", "children", "className", "removeScrollBar", "enabled", "shards", "sideCar", "noRelative", "noIsolation", "inert", "allowPinchZoom", "as", "gapMode"]), C = m, E = jE([n, t]), k = an(an({}, b), o);
  return h.createElement(
    h.Fragment,
    null,
    f && h.createElement(C, { sideCar: Fw, removeScrollBar: u, shards: d, noRelative: p, noIsolation: x, inert: w, setCallbacks: s, allowPinchZoom: !!j, lockRef: n, gapMode: y }),
    l ? h.cloneElement(h.Children.only(a), an(an({}, k), { ref: E })) : h.createElement(g, an({}, k, { className: c, ref: E }), a)
  );
});
ec.defaultProps = {
  enabled: !0,
  removeScrollBar: !0,
  inert: !1
};
ec.classNames = {
  fullWidth: Ml,
  zeroRight: Dl
};
var RE = function() {
  if (typeof __webpack_nonce__ < "u")
    return __webpack_nonce__;
};
function NE() {
  if (!document)
    return null;
  var e = document.createElement("style");
  e.type = "text/css";
  var t = RE();
  return t && e.setAttribute("nonce", t), e;
}
function PE(e, t) {
  e.styleSheet ? e.styleSheet.cssText = t : e.appendChild(document.createTextNode(t));
}
function _E(e) {
  var t = document.head || document.getElementsByTagName("head")[0];
  t.appendChild(e);
}
var IE = function() {
  var e = 0, t = null;
  return {
    add: function(n) {
      e == 0 && (t = NE()) && (PE(t, n), _E(t)), e++;
    },
    remove: function() {
      e--, !e && t && (t.parentNode && t.parentNode.removeChild(t), t = null);
    }
  };
}, TE = function() {
  var e = IE();
  return function(t, n) {
    h.useEffect(function() {
      return e.add(t), function() {
        e.remove();
      };
    }, [t && n]);
  };
}, Aw = function() {
  var e = TE(), t = function(n) {
    var r = n.styles, o = n.dynamic;
    return e(r, o), null;
  };
  return t;
}, DE = {
  left: 0,
  top: 0,
  right: 0,
  gap: 0
}, tu = function(e) {
  return parseInt(e || "", 10) || 0;
}, ME = function(e) {
  var t = window.getComputedStyle(document.body), n = t[e === "padding" ? "paddingLeft" : "marginLeft"], r = t[e === "padding" ? "paddingTop" : "marginTop"], o = t[e === "padding" ? "paddingRight" : "marginRight"];
  return [tu(n), tu(r), tu(o)];
}, FE = function(e) {
  if (e === void 0 && (e = "margin"), typeof window > "u")
    return DE;
  var t = ME(e), n = document.documentElement.clientWidth, r = window.innerWidth;
  return {
    left: t[0],
    top: t[1],
    right: t[2],
    gap: Math.max(0, r - n + t[2] - t[0])
  };
}, AE = Aw(), Fo = "data-scroll-locked", OE = function(e, t, n, r) {
  var o = e.left, s = e.top, l = e.right, a = e.gap;
  return n === void 0 && (n = "margin"), `
  .`.concat(xE, ` {
   overflow: hidden `).concat(r, `;
   padding-right: `).concat(a, "px ").concat(r, `;
  }
  body[`).concat(Fo, `] {
    overflow: hidden `).concat(r, `;
    overscroll-behavior: contain;
    `).concat([
    t && "position: relative ".concat(r, ";"),
    n === "margin" && `
    padding-left: `.concat(o, `px;
    padding-top: `).concat(s, `px;
    padding-right: `).concat(l, `px;
    margin-left:0;
    margin-top:0;
    margin-right: `).concat(a, "px ").concat(r, `;
    `),
    n === "padding" && "padding-right: ".concat(a, "px ").concat(r, ";")
  ].filter(Boolean).join(""), `
  }
  
  .`).concat(Dl, ` {
    right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Ml, ` {
    margin-right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Dl, " .").concat(Dl, ` {
    right: 0 `).concat(r, `;
  }
  
  .`).concat(Ml, " .").concat(Ml, ` {
    margin-right: 0 `).concat(r, `;
  }
  
  body[`).concat(Fo, `] {
    `).concat(yE, ": ").concat(a, `px;
  }
`);
}, qm = function() {
  var e = parseInt(document.body.getAttribute(Fo) || "0", 10);
  return isFinite(e) ? e : 0;
}, LE = function() {
  h.useEffect(function() {
    return document.body.setAttribute(Fo, (qm() + 1).toString()), function() {
      var e = qm() - 1;
      e <= 0 ? document.body.removeAttribute(Fo) : document.body.setAttribute(Fo, e.toString());
    };
  }, []);
}, zE = function(e) {
  var t = e.noRelative, n = e.noImportant, r = e.gapMode, o = r === void 0 ? "margin" : r;
  LE();
  var s = h.useMemo(function() {
    return FE(o);
  }, [o]);
  return h.createElement(AE, { styles: OE(s, !t, o, n ? "" : "!important") });
}, Hd = !1;
if (typeof window < "u")
  try {
    var ol = Object.defineProperty({}, "passive", {
      get: function() {
        return Hd = !0, !0;
      }
    });
    window.addEventListener("test", ol, ol), window.removeEventListener("test", ol, ol);
  } catch {
    Hd = !1;
  }
var lo = Hd ? { passive: !1 } : !1, $E = function(e) {
  return e.tagName === "TEXTAREA";
}, Ow = function(e, t) {
  if (!(e instanceof Element))
    return !1;
  var n = window.getComputedStyle(e);
  return (
    // not-not-scrollable
    n[t] !== "hidden" && // contains scroll inside self
    !(n.overflowY === n.overflowX && !$E(e) && n[t] === "visible")
  );
}, VE = function(e) {
  return Ow(e, "overflowY");
}, BE = function(e) {
  return Ow(e, "overflowX");
}, Qm = function(e, t) {
  var n = t.ownerDocument, r = t;
  do {
    typeof ShadowRoot < "u" && r instanceof ShadowRoot && (r = r.host);
    var o = Lw(e, r);
    if (o) {
      var s = zw(e, r), l = s[1], a = s[2];
      if (l > a)
        return !0;
    }
    r = r.parentNode;
  } while (r && r !== n.body);
  return !1;
}, HE = function(e) {
  var t = e.scrollTop, n = e.scrollHeight, r = e.clientHeight;
  return [
    t,
    n,
    r
  ];
}, UE = function(e) {
  var t = e.scrollLeft, n = e.scrollWidth, r = e.clientWidth;
  return [
    t,
    n,
    r
  ];
}, Lw = function(e, t) {
  return e === "v" ? VE(t) : BE(t);
}, zw = function(e, t) {
  return e === "v" ? HE(t) : UE(t);
}, WE = function(e, t) {
  return e === "h" && t === "rtl" ? -1 : 1;
}, GE = function(e, t, n, r, o) {
  var s = WE(e, window.getComputedStyle(t).direction), l = s * r, a = n.target, c = t.contains(a), u = !1, f = l > 0, d = 0, m = 0;
  do {
    if (!a)
      break;
    var p = zw(e, a), x = p[0], w = p[1], j = p[2], v = w - j - s * x;
    (x || v) && Lw(e, a) && (d += v, m += x);
    var g = a.parentNode;
    a = g && g.nodeType === Node.DOCUMENT_FRAGMENT_NODE ? g.host : g;
  } while (
    // portaled content
    !c && a !== document.body || // self content
    c && (t.contains(a) || t === a)
  );
  return (f && Math.abs(d) < 1 || !f && Math.abs(m) < 1) && (u = !0), u;
}, il = function(e) {
  return "changedTouches" in e ? [e.changedTouches[0].clientX, e.changedTouches[0].clientY] : [0, 0];
}, Zm = function(e) {
  return [e.deltaX, e.deltaY];
}, Jm = function(e) {
  return e && "current" in e ? e.current : e;
}, KE = function(e, t) {
  return e[0] === t[0] && e[1] === t[1];
}, XE = function(e) {
  return `
  .block-interactivity-`.concat(e, ` {pointer-events: none;}
  .allow-interactivity-`).concat(e, ` {pointer-events: all;}
`);
}, YE = 0, ao = [];
function qE(e) {
  var t = h.useRef([]), n = h.useRef([0, 0]), r = h.useRef(), o = h.useState(YE++)[0], s = h.useState(Aw)[0], l = h.useRef(e);
  h.useEffect(function() {
    l.current = e;
  }, [e]), h.useEffect(function() {
    if (e.inert) {
      document.body.classList.add("block-interactivity-".concat(o));
      var w = vE([e.lockRef.current], (e.shards || []).map(Jm), !0).filter(Boolean);
      return w.forEach(function(j) {
        return j.classList.add("allow-interactivity-".concat(o));
      }), function() {
        document.body.classList.remove("block-interactivity-".concat(o)), w.forEach(function(j) {
          return j.classList.remove("allow-interactivity-".concat(o));
        });
      };
    }
  }, [e.inert, e.lockRef.current, e.shards]);
  var a = h.useCallback(function(w, j) {
    if ("touches" in w && w.touches.length === 2 || w.type === "wheel" && w.ctrlKey)
      return !l.current.allowPinchZoom;
    var v = il(w), g = n.current, y = "deltaX" in w ? w.deltaX : g[0] - v[0], b = "deltaY" in w ? w.deltaY : g[1] - v[1], C, E = w.target, k = Math.abs(y) > Math.abs(b) ? "h" : "v";
    if ("touches" in w && k === "h" && E.type === "range")
      return !1;
    var S = window.getSelection(), M = S && S.anchorNode, N = M ? M === E || M.contains(E) : !1;
    if (N)
      return !1;
    var D = Qm(k, E);
    if (!D)
      return !0;
    if (D ? C = k : (C = k === "v" ? "h" : "v", D = Qm(k, E)), !D)
      return !1;
    if (!r.current && "changedTouches" in w && (y || b) && (r.current = C), !C)
      return !0;
    var z = r.current || C;
    return GE(z, j, w, z === "h" ? y : b);
  }, []), c = h.useCallback(function(w) {
    var j = w;
    if (!(!ao.length || ao[ao.length - 1] !== s)) {
      var v = "deltaY" in j ? Zm(j) : il(j), g = t.current.filter(function(C) {
        return C.name === j.type && (C.target === j.target || j.target === C.shadowParent) && KE(C.delta, v);
      })[0];
      if (g && g.should) {
        j.cancelable && j.preventDefault();
        return;
      }
      if (!g) {
        var y = (l.current.shards || []).map(Jm).filter(Boolean).filter(function(C) {
          return C.contains(j.target);
        }), b = y.length > 0 ? a(j, y[0]) : !l.current.noIsolation;
        b && j.cancelable && j.preventDefault();
      }
    }
  }, []), u = h.useCallback(function(w, j, v, g) {
    var y = { name: w, delta: j, target: v, should: g, shadowParent: QE(v) };
    t.current.push(y), setTimeout(function() {
      t.current = t.current.filter(function(b) {
        return b !== y;
      });
    }, 1);
  }, []), f = h.useCallback(function(w) {
    n.current = il(w), r.current = void 0;
  }, []), d = h.useCallback(function(w) {
    u(w.type, Zm(w), w.target, a(w, e.lockRef.current));
  }, []), m = h.useCallback(function(w) {
    u(w.type, il(w), w.target, a(w, e.lockRef.current));
  }, []);
  h.useEffect(function() {
    return ao.push(s), e.setCallbacks({
      onScrollCapture: d,
      onWheelCapture: d,
      onTouchMoveCapture: m
    }), document.addEventListener("wheel", c, lo), document.addEventListener("touchmove", c, lo), document.addEventListener("touchstart", f, lo), function() {
      ao = ao.filter(function(w) {
        return w !== s;
      }), document.removeEventListener("wheel", c, lo), document.removeEventListener("touchmove", c, lo), document.removeEventListener("touchstart", f, lo);
    };
  }, []);
  var p = e.removeScrollBar, x = e.inert;
  return h.createElement(
    h.Fragment,
    null,
    x ? h.createElement(s, { styles: XE(o) }) : null,
    p ? h.createElement(zE, { noRelative: e.noRelative, gapMode: e.gapMode }) : null
  );
}
function QE(e) {
  for (var t = null; e !== null; )
    e instanceof ShadowRoot && (t = e.host, e = e.host), e = e.parentNode;
  return t;
}
const ZE = EE(Fw, qE);
var tc = h.forwardRef(function(e, t) {
  return h.createElement(ec, an({}, e, { ref: t, sideCar: ZE }));
});
tc.classNames = ec.classNames;
var JE = Object.defineProperty, de = (e, t) => JE(e, "name", { value: t, configurable: !0 }), eg = {
  ItemAligned: "item-aligned",
  Popper: "popper"
}, eR = {
  RTL: "rtl"
}, tR = [" ", "Enter", "ArrowUp", "ArrowDown"], nR = [" ", "Enter"], Xo = "Select", [nc, Op, rR] = /* @__PURE__ */ jy(Xo), [Jr, sD] = /* @__PURE__ */ jr(Xo, [
  rR,
  Ya
]), Lp = Ya(), [oR, eo] = Jr(Xo), [iR, sR] = Jr(Xo);
function $w(e) {
  const {
    __scopeSelect: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    value: l,
    defaultValue: a,
    onValueChange: c,
    dir: u,
    name: f,
    autoComplete: d,
    disabled: m,
    required: p,
    form: x,
    // @ts-expect-error internal render prop used by `Select` to compose its default parts
    internal_do_not_use_render: w
  } = e, j = Lp(t), [v, g] = h.useState(null), [y, b] = h.useState(null), [C, E] = h.useState(!1), k = Ny(u), [S, M] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Xo
  }), [N, D] = Ko({
    prop: l,
    defaultProp: a,
    onChange: c,
    caller: Xo
  }), z = h.useRef(null), P = h.useRef(!1), [R, _] = h.useState(null), L = /* @__PURE__ */ de((U) => {
    _({
      value: U,
      hasConsumerStoppedPropagation: P.current
    }), D(U);
  }, "handleUserSelect"), O = h.useRef(N);
  h.useEffect(() => {
    const U = x ? v == null ? void 0 : v.ownerDocument.getElementById(x) : v == null ? void 0 : v.form;
    if (U instanceof HTMLFormElement) {
      const Y = /* @__PURE__ */ de(() => D(O.current), "reset");
      return U.addEventListener("reset", Y), () => U.removeEventListener("reset", Y);
    }
  }, [x, v, D]);
  const T = v ? !!x || !!v.closest("form") : !0, [A, I] = h.useState(/* @__PURE__ */ new Set()), $ = pt(), F = Array.from(A).map((U) => U.props.value).join(";"), V = h.useCallback((U) => {
    I((Y) => new Set(Y).add(U));
  }, []), W = h.useCallback((U) => {
    I((Y) => {
      const se = new Set(Y);
      return se.delete(U), se;
    });
  }, []), H = {
    required: p,
    trigger: v,
    onTriggerChange: g,
    valueNode: y,
    onValueNodeChange: b,
    valueNodeHasChildren: C,
    onValueNodeHasChildrenChange: E,
    contentId: $,
    value: N,
    onValueChange: D,
    hasConsumerStoppedPropagationRef: P,
    userSelection: R,
    onUserSelect: L,
    open: S,
    onOpenChange: M,
    dir: k,
    triggerPointerDownPosRef: z,
    disabled: m,
    name: f,
    autoComplete: d,
    form: x,
    nativeOptions: A,
    nativeSelectKey: F,
    isFormControl: T
  };
  return /* @__PURE__ */ i.jsx(aw, { ...j, children: /* @__PURE__ */ i.jsx(oR, { scope: t, ...H, children: /* @__PURE__ */ i.jsx(nc.Provider, { scope: t, children: /* @__PURE__ */ i.jsx(
    iR,
    {
      scope: t,
      onNativeOptionAdd: V,
      onNativeOptionRemove: W,
      children: Hw(w) ? w(H) : n
    }
  ) }) }) });
}
de($w, "SelectProvider");
var lR = /* @__PURE__ */ de((e) => {
  const { __scopeSelect: t, children: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(
    $w,
    {
      __scopeSelect: t,
      ...r,
      internal_do_not_use_render: ({ isFormControl: o }) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        n,
        o ? /* @__PURE__ */ i.jsx(
          MR,
          {
            __scopeSelect: t
          }
        ) : null
      ] })
    }
  );
}, "Select"), aR = "SelectTrigger", cR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, disabled: o = !1, ...s } = t, l = Lp(r), a = eo(aR, r), c = a.disabled || o, u = we(n, a.onTriggerChange), f = Op(r), d = h.useRef("touch"), [m, p, x] = zp((j) => {
      const v = f().filter((b) => !b.disabled), g = v.find((b) => b.value === a.value), y = $p(v, j, g);
      y !== void 0 && a.onUserSelect(y.value);
    }), w = /* @__PURE__ */ de((j) => {
      c || (a.onOpenChange(!0), x()), j && (a.triggerPointerDownPosRef.current = {
        x: Math.round(j.pageX),
        y: Math.round(j.pageY)
      });
    }, "handleOpen");
    return /* @__PURE__ */ i.jsx(cw, { asChild: !0, ...l, children: /* @__PURE__ */ i.jsx(
      xe.button,
      {
        type: "button",
        role: "combobox",
        "aria-controls": a.open ? a.contentId : void 0,
        "aria-expanded": a.open,
        "aria-required": a.required,
        "aria-autocomplete": "none",
        dir: a.dir,
        "data-state": a.open ? "open" : "closed",
        disabled: c,
        "data-disabled": c ? "" : void 0,
        "data-placeholder": oc(a.value) ? "" : void 0,
        ...s,
        ref: u,
        onClick: ve(s.onClick, (j) => {
          j.currentTarget.focus(), d.current !== "mouse" && w(j);
        }),
        onPointerDown: ve(s.onPointerDown, (j) => {
          d.current = j.pointerType;
          const v = j.target;
          v.hasPointerCapture(j.pointerId) && v.releasePointerCapture(j.pointerId), j.button === 0 && j.ctrlKey === !1 && j.pointerType === "mouse" && (w(j), j.preventDefault());
        }),
        onKeyDown: ve(s.onKeyDown, (j) => {
          const v = m.current !== "";
          !(j.ctrlKey || j.altKey || j.metaKey) && j.key.length === 1 && (a.hasConsumerStoppedPropagationRef.current = j.isPropagationStopped(), p(j.key)), !(v && j.key === " ") && tR.includes(j.key) && (w(), j.preventDefault());
        })
      }
    ) });
  }, "SelectTrigger")
), uR = "SelectPortal", [dR, fR] = Jr(uR, {
  forceMount: void 0
}), pR = /* @__PURE__ */ de((e) => {
  const { __scopeSelect: t, forceMount: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(dR, { scope: e.__scopeSelect, forceMount: n, children: /* @__PURE__ */ i.jsx(_p, { asChild: !0, ...r }) });
}, "SelectPortal"), Kr = "SelectContent", hR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const r = fR(Kr, t.__scopeSelect), { forceMount: o = r.forceMount, ...s } = t, l = eo(Kr, t.__scopeSelect), [a, c] = h.useState();
    return Ve(() => {
      c(new DocumentFragment());
    }, []), /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: ({ present: u }) => u ? /* @__PURE__ */ i.jsx(vR, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(mR, { ...s, fragment: a }) });
  }, "SelectContent")
), mR = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const { __scopeSelect: r, children: o, fragment: s } = t;
  return s ? Dt.createPortal(
    /* @__PURE__ */ i.jsx(Vw, { scope: r, children: /* @__PURE__ */ i.jsx(nc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx("div", { ref: n, children: o }) }) }),
    s
  ) : null;
}, "SelectContentFragment")), Bt = 10, [Vw, rc] = Jr(Kr), gR = /* @__PURE__ */ _n("SelectContent.RemoveScroll"), vR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r } = t, {
      position: o = eg.ItemAligned,
      onCloseAutoFocus: s,
      onEscapeKeyDown: l,
      onPointerDownOutside: a,
      //
      // PopperContent props
      side: c,
      sideOffset: u,
      align: f,
      alignOffset: d,
      arrowPadding: m,
      collisionBoundary: p,
      collisionPadding: x,
      collisionStrategy: w,
      sticky: j,
      hideWhenDetached: v,
      avoidCollisions: g,
      //
      ...y
    } = t, b = eo(Kr, r), [C, E] = h.useState(null), [k, S] = h.useState(null), M = we(n, E), [N, D] = h.useState(null), [z, P] = h.useState(
      null
    ), R = Op(r), [_, L] = h.useState(!1), O = h.useRef(!1), T = h.useRef(!1), A = h.useRef(!1), I = Za();
    h.useEffect(() => {
      if (C) {
        const X = C.ownerDocument, le = [...I.elements].filter(
          (te) => te.ownerDocument === X
        ), ae = Rs(
          /* @__PURE__ */ new Set([C, ...le]),
          X.body
        ), ne = I.subscribe((te) => {
          if (te.ownerDocument === X)
            return ae.keep(te);
        });
        return () => {
          ne(), ae();
        };
      }
    }, [C, I]), Cs();
    const $ = h.useCallback(
      (X) => {
        const [le, ...ae] = R().map((pe) => pe.ref.current), [ne] = ae.slice(-1), te = document.activeElement;
        for (const pe of X)
          if (pe === te || (pe == null || pe.scrollIntoView({ block: "nearest" }), pe === le && k && (k.scrollTop = 0), pe === ne && k && (k.scrollTop = k.scrollHeight), pe == null || pe.focus(), document.activeElement !== te)) return;
      },
      [R, k]
    ), F = h.useCallback(
      () => $([N, C]),
      [$, N, C]
    );
    h.useEffect(() => {
      _ && F();
    }, [_, F]);
    const { onOpenChange: V, triggerPointerDownPosRef: W } = b;
    h.useEffect(() => {
      if (C) {
        let X = { x: 0, y: 0 };
        const le = /* @__PURE__ */ de((ne) => {
          var te, pe;
          X = {
            x: Math.abs(Math.round(ne.pageX) - (((te = W.current) == null ? void 0 : te.x) ?? 0)),
            y: Math.abs(Math.round(ne.pageY) - (((pe = W.current) == null ? void 0 : pe.y) ?? 0))
          };
        }, "handlePointerMove"), ae = /* @__PURE__ */ de((ne) => {
          X.x <= 10 && X.y <= 10 ? ne.preventDefault() : ne.composedPath().includes(C) || V(!1), document.removeEventListener("pointermove", le), W.current = null;
        }, "handlePointerUp");
        return W.current !== null && (document.addEventListener("pointermove", le), document.addEventListener("pointerup", ae, { capture: !0, once: !0 })), () => {
          document.removeEventListener("pointermove", le), document.removeEventListener("pointerup", ae, { capture: !0 });
        };
      }
    }, [C, V, W]), h.useEffect(() => {
      const X = /* @__PURE__ */ de(() => V(!1), "close");
      return window.addEventListener("blur", X), window.addEventListener("resize", X), () => {
        window.removeEventListener("blur", X), window.removeEventListener("resize", X);
      };
    }, [V]);
    const [H, U] = zp((X) => {
      const le = R().filter((te) => !te.disabled), ae = le.find((te) => te.ref.current === document.activeElement), ne = $p(le, X, ae);
      ne && setTimeout(() => {
        var te;
        return (te = ne.ref.current) == null ? void 0 : te.focus();
      });
    }), Y = h.useCallback(
      (X, le, ae) => {
        const ne = !T.current;
        ne && (T.current = !0);
        const te = !O.current && !ae;
        b.value !== void 0 && b.value === le || te ? (D(X), te && (O.current = !0)) : ne && D(X);
      },
      [b.value]
    ), se = h.useCallback(() => C == null ? void 0 : C.focus(), [C]), re = h.useCallback(
      (X, le, ae) => {
        if (!X) return;
        const ne = !A.current;
        ne && (A.current = !0);
        const te = !O.current && !ae;
        (b.value !== void 0 && b.value === le || te || ne) && P(X);
      },
      [b.value]
    ), he = o === eg.Popper ? tg : xR, Ln = he === tg ? {
      side: c,
      sideOffset: u,
      align: f,
      alignOffset: d,
      arrowPadding: m,
      collisionBoundary: p,
      collisionPadding: x,
      collisionStrategy: w,
      sticky: j,
      hideWhenDetached: v,
      avoidCollisions: g
    } : {};
    return /* @__PURE__ */ i.jsx(
      Vw,
      {
        scope: r,
        content: C,
        viewport: k,
        onViewportChange: S,
        itemRefCallback: Y,
        selectedItem: N,
        onItemLeave: se,
        itemTextRefCallback: re,
        focusSelectedItem: F,
        selectedItemText: z,
        position: o,
        isPositioned: _,
        searchRef: H,
        children: /* @__PURE__ */ i.jsx(Qa, { registry: I, children: /* @__PURE__ */ i.jsx(tc, { as: gR, allowPinchZoom: !0, children: /* @__PURE__ */ i.jsx(
          xp,
          {
            asChild: !0,
            trapped: b.open,
            onMountAutoFocus: (X) => {
              X.preventDefault();
            },
            onUnmountAutoFocus: ve(s, (X) => {
              var le;
              (le = b.trigger) == null || le.focus({ preventScroll: !0 }), X.preventDefault();
            }),
            children: /* @__PURE__ */ i.jsx(
              mp,
              {
                asChild: !0,
                disableOutsidePointerEvents: !0,
                onEscapeKeyDown: l,
                onPointerDownOutside: a,
                onFocusOutside: (X) => X.preventDefault(),
                onDismiss: () => b.onOpenChange(!1),
                children: /* @__PURE__ */ i.jsx(
                  he,
                  {
                    role: "listbox",
                    id: b.contentId,
                    "data-state": b.open ? "open" : "closed",
                    dir: b.dir,
                    onContextMenu: (X) => X.preventDefault(),
                    ...y,
                    ...Ln,
                    onPlaced: () => L(!0),
                    ref: M,
                    style: {
                      // flex layout so we can place the scroll buttons properly
                      display: "flex",
                      flexDirection: "column",
                      // reset the outline by default as the content MAY get focused
                      outline: "none",
                      ...y.style
                    },
                    onKeyDown: ve(y.onKeyDown, (X) => {
                      const le = X.ctrlKey || X.altKey || X.metaKey;
                      if (X.key === "Tab" && X.preventDefault(), !le && X.key.length === 1 && U(X.key), ["ArrowUp", "ArrowDown", "Home", "End"].includes(X.key)) {
                        let ne = R().filter((te) => !te.disabled).map((te) => te.ref.current);
                        if (["ArrowUp", "End"].includes(X.key) && (ne = ne.slice().reverse()), ["ArrowUp", "ArrowDown"].includes(X.key)) {
                          const te = X.target, pe = ne.indexOf(te);
                          ne = ne.slice(pe + 1);
                        }
                        setTimeout(() => $(ne)), X.preventDefault();
                      }
                    })
                  }
                )
              }
            )
          }
        ) }) })
      }
    );
  }, "SelectContentImpl")
), xR = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const { __scopeSelect: r, onPlaced: o, ...s } = t, l = eo(Kr, r), a = rc(Kr, r), [c, u] = h.useState(null), [f, d] = h.useState(null), m = we(n, d), p = Op(r), x = h.useRef(!1), w = h.useRef(!0), { viewport: j, selectedItem: v, selectedItemText: g, focusSelectedItem: y } = a, b = h.useCallback(() => {
    if (l.trigger && l.valueNode && c && f && j && v && g) {
      const S = l.trigger.getBoundingClientRect(), M = f.getBoundingClientRect(), N = l.valueNode.getBoundingClientRect(), D = g.getBoundingClientRect();
      if (l.dir !== eR.RTL) {
        const X = D.left - M.left, le = N.left - X, ae = S.left - le, ne = S.width + ae, te = Math.max(ne, M.width), pe = window.innerWidth - Bt, xn = Bd(le, [
          Bt,
          // Prevents the content from going off the starting edge of the
          // viewport. It may still go off the ending edge, but this can be
          // controlled by the user since they may want to manage overflow in a
          // specific way.
          // https://github.com/radix-ui/primitives/issues/2049
          Math.max(Bt, pe - te)
        ]);
        c.style.minWidth = ne + "px", c.style.left = xn + "px";
      } else {
        const X = M.right - D.right, le = window.innerWidth - N.right - X, ae = window.innerWidth - S.right - le, ne = S.width + ae, te = Math.max(ne, M.width), pe = window.innerWidth - Bt, xn = Bd(le, [
          Bt,
          Math.max(Bt, pe - te)
        ]);
        c.style.minWidth = ne + "px", c.style.right = xn + "px";
      }
      const z = p(), P = window.innerHeight - Bt * 2, R = j.scrollHeight, _ = window.getComputedStyle(f), L = parseInt(_.borderTopWidth, 10), O = parseInt(_.paddingTop, 10), T = parseInt(_.borderBottomWidth, 10), A = parseInt(_.paddingBottom, 10), I = L + O + R + A + T, $ = Math.min(v.offsetHeight * 5, I), F = window.getComputedStyle(j), V = parseInt(F.paddingTop, 10), W = parseInt(F.paddingBottom, 10), H = S.top + S.height / 2 - Bt, U = P - H, Y = v.offsetHeight / 2, se = v.offsetTop + Y, re = L + O + se, he = I - re;
      if (re <= H) {
        const X = z.length > 0 && v === z[z.length - 1].ref.current;
        c.style.bottom = "0px";
        const le = f.clientHeight - j.offsetTop - j.offsetHeight, ae = Math.max(
          U,
          Y + // viewport might have padding bottom, include it to avoid a scrollable viewport
          (X ? W : 0) + le + T
        ), ne = re + ae;
        c.style.height = ne + "px";
      } else {
        const X = z.length > 0 && v === z[0].ref.current;
        c.style.top = "0px";
        const ae = Math.max(
          H,
          L + j.offsetTop + // viewport might have padding top, include it to avoid a scrollable viewport
          (X ? V : 0) + Y
        ) + he;
        c.style.height = ae + "px", j.scrollTop = re - H + j.offsetTop;
      }
      c.style.margin = `${Bt}px 0`, c.style.minHeight = $ + "px", c.style.maxHeight = P + "px", o == null || o(), requestAnimationFrame(() => x.current = !0);
    }
  }, [
    p,
    l.trigger,
    l.valueNode,
    c,
    f,
    j,
    v,
    g,
    l.dir,
    o
  ]);
  Ve(() => b(), [b]);
  const [C, E] = h.useState();
  Ve(() => {
    f && E(window.getComputedStyle(f).zIndex);
  }, [f]);
  const k = h.useCallback(
    (S) => {
      S && w.current === !0 && (b(), y == null || y(), w.current = !1);
    },
    [b, y]
  );
  return /* @__PURE__ */ i.jsx(
    yR,
    {
      scope: r,
      contentWrapper: c,
      shouldExpandOnScrollRef: x,
      onScrollButtonChange: k,
      children: /* @__PURE__ */ i.jsx(
        "div",
        {
          ref: u,
          style: {
            display: "flex",
            flexDirection: "column",
            position: "fixed",
            zIndex: C
          },
          children: /* @__PURE__ */ i.jsx(
            xe.div,
            {
              ...s,
              ref: m,
              style: {
                // When we get the height of the content, it includes borders. If we were to set
                // the height without having `boxSizing: 'border-box'` it would be too big.
                boxSizing: "border-box",
                // We need to ensure the content doesn't get taller than the wrapper
                maxHeight: "100%",
                ...s.style
              }
            }
          )
        }
      )
    }
  );
}, "SelectItemAlignedPosition")), tg = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const {
    __scopeSelect: r,
    align: o = "start",
    collisionPadding: s = Bt,
    ...l
  } = t, a = Lp(r);
  return /* @__PURE__ */ i.jsx(
    dw,
    {
      ...a,
      ...l,
      ref: n,
      align: o,
      collisionPadding: s,
      style: {
        // Ensure border-box for floating-ui calculations
        boxSizing: "border-box",
        ...l.style,
        "--radix-select-content-transform-origin": "var(--radix-popper-transform-origin)",
        "--radix-select-content-available-width": "var(--radix-popper-available-width)",
        "--radix-select-content-available-height": "var(--radix-popper-available-height)",
        "--radix-select-trigger-width": "var(--radix-popper-anchor-width)",
        "--radix-select-trigger-height": "var(--radix-popper-anchor-height)"
      }
    }
  );
}, "SelectPopperPosition")), [yR, wR] = Jr(Kr, {}), ng = "SelectViewport", SR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, nonce: o, ...s } = t, l = rc(ng, r), a = wR(ng, r), c = we(n, l.onViewportChange), u = h.useRef(0);
    return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(
        "style",
        {
          dangerouslySetInnerHTML: {
            __html: "[data-radix-select-viewport]{scrollbar-width:none;-ms-overflow-style:none;-webkit-overflow-scrolling:touch;}[data-radix-select-viewport]::-webkit-scrollbar{display:none}"
          },
          nonce: o
        }
      ),
      /* @__PURE__ */ i.jsx(nc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx(
        xe.div,
        {
          "data-radix-select-viewport": "",
          role: "presentation",
          ...s,
          ref: c,
          style: {
            // we use position: 'relative' here on the `viewport` so that when we call
            // `selectedItem.offsetTop` in calculations, the offset is relative to the viewport
            // (independent of the scrollUpButton).
            position: "relative",
            flex: 1,
            // Viewport should only be scrollable in the vertical direction.
            // This won't work in vertical writing modes, so we'll need to
            // revisit this if/when that is supported
            // https://developer.chrome.com/blog/vertical-form-controls
            overflowX: "hidden",
            overflowY: "auto",
            ...s.style
          },
          onScroll: ve(s.onScroll, (f) => {
            const d = f.currentTarget, { contentWrapper: m, shouldExpandOnScrollRef: p } = a;
            if (p != null && p.current && m) {
              const x = Math.abs(u.current - d.scrollTop);
              if (x > 0) {
                const w = window.innerHeight - Bt * 2, j = parseFloat(m.style.minHeight), v = parseFloat(m.style.height), g = Math.max(j, v);
                if (g < w) {
                  const y = g + x, b = Math.min(w, y), C = y - b;
                  m.style.height = b + "px", m.style.bottom === "0px" && (d.scrollTop = C > 0 ? C : 0, m.style.justifyContent = "flex-end");
                }
              }
            }
            u.current = d.scrollTop;
          })
        }
      ) })
    ] });
  }, "SelectViewport")
), jR = "SelectGroup", [bR, CR] = Jr(jR), kR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = pt();
    return /* @__PURE__ */ i.jsx(bR, { scope: r, id: s, children: /* @__PURE__ */ i.jsx(xe.div, { role: "group", "aria-labelledby": s, ...o, ref: n }) });
  }, "SelectGroup")
), ER = "SelectLabel", RR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = CR(ER, r);
    return /* @__PURE__ */ i.jsx(xe.div, { id: s.id, ...o, ref: n });
  }, "SelectLabel")
), Ud = "SelectItem", [NR, Bw] = Jr(Ud), PR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const {
      __scopeSelect: r,
      value: o,
      disabled: s = !1,
      textValue: l,
      ...a
    } = t, c = eo(Ud, r), u = s || c.disabled === !0, f = rc(Ud, r), d = c.value === o, [m, p] = h.useState(l ?? ""), [x, w] = h.useState(!1), j = pn(
      (C) => {
        var E;
        return (E = f.itemRefCallback) == null ? void 0 : E.call(f, C, o, u);
      }
    ), v = we(n, j), g = pt(), y = h.useRef("touch");
    function b(C) {
      c.hasConsumerStoppedPropagationRef.current = C.isPropagationStopped(), c.onUserSelect(o), c.onOpenChange(!1);
    }
    return de(b, "handleSelect"), /* @__PURE__ */ i.jsx(
      NR,
      {
        scope: r,
        value: o,
        disabled: u,
        textId: g,
        isSelected: d,
        onItemTextChange: h.useCallback((C) => {
          p((E) => E || ((C == null ? void 0 : C.textContent) ?? "").trim());
        }, []),
        children: /* @__PURE__ */ i.jsx(
          nc.ItemSlot,
          {
            scope: r,
            value: o,
            disabled: u,
            textValue: m,
            children: /* @__PURE__ */ i.jsx(
              xe.div,
              {
                role: "option",
                "aria-labelledby": g,
                "data-highlighted": x ? "" : void 0,
                "aria-selected": d && x,
                "data-state": d ? "checked" : "unchecked",
                "aria-disabled": u || void 0,
                "data-disabled": u ? "" : void 0,
                tabIndex: u ? void 0 : -1,
                ...a,
                ref: v,
                onFocus: ve(a.onFocus, () => w(!0)),
                onBlur: ve(a.onBlur, () => w(!1)),
                onClick: ve(a.onClick, (C) => {
                  u || y.current !== "mouse" && b(C);
                }),
                onPointerUp: ve(a.onPointerUp, (C) => {
                  u || y.current === "mouse" && b(C);
                }),
                onPointerDown: ve(a.onPointerDown, (C) => {
                  y.current = C.pointerType;
                }),
                onPointerMove: ve(a.onPointerMove, (C) => {
                  var E;
                  y.current = C.pointerType, u ? (E = f.onItemLeave) == null || E.call(f) : y.current === "mouse" && C.currentTarget.focus({ preventScroll: !0 });
                }),
                onPointerLeave: ve(a.onPointerLeave, (C) => {
                  var E;
                  C.currentTarget === document.activeElement && ((E = f.onItemLeave) == null || E.call(f));
                }),
                onKeyDown: ve(a.onKeyDown, (C) => {
                  var k;
                  u || C.target !== C.currentTarget || ((k = f.searchRef) == null ? void 0 : k.current) !== "" && C.key === " " || (nR.includes(C.key) && b(C), C.key === " " && C.preventDefault());
                })
              }
            )
          }
        )
      }
    );
  }, "SelectItem")
), sl = "SelectItemText", _R = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, className: o, style: s, ...l } = t, a = eo(sl, r), c = rc(sl, r), u = Bw(sl, r), f = sR(sl, r), [d, m] = h.useState(null), p = pn(
      (y) => {
        var b;
        return (b = c.itemTextRefCallback) == null ? void 0 : b.call(c, y, u.value, u.disabled);
      }
    ), x = we(
      n,
      m,
      u.onItemTextChange,
      p
    ), w = d == null ? void 0 : d.textContent, j = h.useMemo(
      () => /* @__PURE__ */ i.jsx("option", { value: u.value, disabled: u.disabled, children: w }, u.value),
      [u.disabled, u.value, w]
    ), { onNativeOptionAdd: v, onNativeOptionRemove: g } = f;
    return Ve(() => (v(j), () => g(j)), [v, g, j]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(xe.span, { id: u.textId, ...l, ref: x }),
      u.isSelected && a.valueNode && !a.valueNodeHasChildren && !oc(a.value) ? Dt.createPortal(l.children, a.valueNode) : null
    ] });
  }, "SelectItemText")
), IR = "SelectItemIndicator", TR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t;
    return Bw(IR, r).isSelected ? /* @__PURE__ */ i.jsx(xe.span, { "aria-hidden": !0, ...o, ref: n }) : null;
  }, "SelectItemIndicator")
), DR = "SelectBubbleInput", MR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function({ __scopeSelect: t, ...n }, r) {
    const o = eo(DR, t), { value: s, onValueChange: l, required: a, disabled: c, name: u, autoComplete: f, form: d, userSelection: m } = o, { nativeOptions: p, nativeSelectKey: x } = o, w = h.useRef(null), j = we(r, w), v = s ?? "", g = h.useRef(v), y = h.useRef(m), b = h.useRef(!1), C = Array.from(p).some(
      (E) => (E.props.value ?? "") === ""
    );
    return h.useEffect(() => {
      const E = w.current;
      if (!E) return;
      const k = window.HTMLSelectElement.prototype, M = Object.getOwnPropertyDescriptor(
        k,
        "value"
      ).set, N = m !== null && m !== y.current;
      y.current = m;
      const D = g.current !== v;
      g.current = v;
      const z = N && D;
      if (N && !D && m.value !== v && !m.hasConsumerStoppedPropagation && M) {
        b.current = !0;
        try {
          M.call(E, m.value), E.dispatchEvent(new Event("change", { bubbles: !0 }));
        } finally {
          b.current = !1, M.call(E, v);
        }
        return;
      }
      const P = z && !m.hasConsumerStoppedPropagation;
      if (D && M) {
        const R = new Event("change", { bubbles: P });
        M.call(E, v), E.dispatchEvent(R);
      }
    }, [v, m]), /* @__PURE__ */ i.jsxs(
      xe.select,
      {
        "aria-hidden": !0,
        required: a,
        tabIndex: -1,
        name: u,
        autoComplete: f,
        disabled: c,
        form: d,
        onChange: (E) => {
          b.current || l(E.target.value);
        },
        ...n,
        style: { ...cE, ...n.style },
        ref: j,
        defaultValue: v,
        children: [
          oc(s) && !C ? /* @__PURE__ */ i.jsx("option", { value: "" }) : null,
          Array.from(p)
        ]
      },
      x
    );
  }, "SelectBubbleInput")
);
function Hw(e) {
  return typeof e == "function";
}
de(Hw, "isFunction");
function oc(e) {
  return e === "" || e === void 0;
}
de(oc, "shouldShowPlaceholder");
function zp(e) {
  const t = pn(e), n = h.useRef(""), r = h.useRef(0), o = h.useCallback(
    (l) => {
      const a = n.current + l;
      t(a);
      function c(u) {
        n.current = u, window.clearTimeout(r.current), u !== "" && (r.current = window.setTimeout(() => c(""), 1e3));
      }
      de(c, "updateSearch"), c(a);
    },
    [t]
  ), s = h.useCallback(() => {
    n.current = "", window.clearTimeout(r.current);
  }, []);
  return h.useEffect(() => () => window.clearTimeout(r.current), []), [n, o, s];
}
de(zp, "useTypeaheadSearch");
function $p(e, t, n) {
  const o = t.length > 1 && Array.from(t).every((u) => u === t[0]) ? t[0] : t, s = n ? e.indexOf(n) : -1;
  let l = Uw(e, Math.max(s, 0));
  o.length === 1 && (l = l.filter((u) => u !== n));
  const c = l.find(
    (u) => u.textValue.toLowerCase().startsWith(o.toLowerCase())
  );
  return c !== n ? c : void 0;
}
de($p, "findNextItem");
function Uw(e, t) {
  return e.map((n, r) => e[(t + r) % e.length]);
}
de(Uw, "wrapArray");
var FR = Object.defineProperty, Vp = (e, t) => FR(e, "name", { value: t, configurable: !0 }), nu = !1;
function Ww() {
  const [e, t] = h.useState(nu);
  return h.useEffect(() => {
    nu || (nu = !0, t(!0));
  }, []), e;
}
Vp(Ww, "useIsHydrated");
var Gw = hn[" useSyncExternalStore ".trim().toString()];
function Kw() {
  return () => {
  };
}
Vp(Kw, "subscribe");
function Xw() {
  return Gw(
    Kw,
    () => !0,
    () => !1
  );
}
Vp(Xw, "useIsHydratedModern");
var AR = typeof Gw == "function" ? Xw : Ww, OR = Object.defineProperty, mr = (e, t) => OR(e, "name", { value: t, configurable: !0 }), Bp = "Switch", [LR, lD] = /* @__PURE__ */ jr(Bp), [zR, Hp] = LR(Bp);
function Yw(e) {
  const {
    __scopeSwitch: t,
    checked: n,
    children: r,
    defaultChecked: o,
    disabled: s,
    form: l,
    name: a,
    onCheckedChange: c,
    required: u,
    value: f = "on",
    // @ts-expect-error
    internal_do_not_use_render: d
  } = e, [m, p] = Ko({
    prop: n,
    defaultProp: o ?? !1,
    onChange: c,
    caller: Bp
  }), [x, w] = h.useState(null), [j, v] = h.useState(null), [g, y] = h.useState(null), b = AR(), C = x ? !!l || !!x.closest("form") : (
    // We set this to true by default so that events bubble to forms without JS (SSR)
    !b
  ), E = {
    checked: m,
    setChecked: p,
    disabled: s,
    control: x,
    setControl: w,
    name: a,
    form: l,
    value: f,
    userClick: g,
    onUserClick: y,
    required: u,
    defaultChecked: o,
    isFormControl: C,
    bubbleInput: j,
    setBubbleInput: v
  };
  return /* @__PURE__ */ i.jsx(zR, { scope: t, ...E, children: qw(d) ? d(E) : r });
}
mr(Yw, "SwitchProvider");
var $R = "SwitchTrigger", VR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ mr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      form: l,
      value: a,
      disabled: c,
      checked: u,
      required: f,
      setControl: d,
      setChecked: m,
      onUserClick: p,
      isFormControl: x,
      bubbleInput: w
    } = Hp($R, t), j = we(o, d), v = h.useRef(u);
    return h.useEffect(() => {
      const g = l ? s == null ? void 0 : s.ownerDocument.getElementById(l) : s == null ? void 0 : s.form;
      if (g instanceof HTMLFormElement) {
        const y = /* @__PURE__ */ mr(() => m(v.current), "reset");
        return g.addEventListener("reset", y), () => g.removeEventListener("reset", y);
      }
    }, [s, l, m]), /* @__PURE__ */ i.jsx(
      xe.button,
      {
        type: "button",
        role: "switch",
        "aria-checked": u,
        "aria-required": f,
        "data-state": Up(u),
        "data-disabled": c ? "" : void 0,
        disabled: c,
        value: a,
        ...r,
        ref: j,
        onClick: ve(n, (g) => {
          const y = g.isPropagationStopped();
          p({ requestedChecked: !u, hasConsumerStoppedPropagation: y }), m((b) => !b), w && x && (y || g.stopPropagation());
        })
      }
    );
  }, "SwitchTrigger")
), BR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ mr(function(t, n) {
    const {
      __scopeSwitch: r,
      name: o,
      checked: s,
      defaultChecked: l,
      required: a,
      disabled: c,
      value: u,
      onCheckedChange: f,
      form: d,
      ...m
    } = t;
    return /* @__PURE__ */ i.jsx(
      Yw,
      {
        __scopeSwitch: r,
        checked: s,
        defaultChecked: l,
        disabled: c,
        required: a,
        onCheckedChange: f,
        name: o,
        form: d,
        value: u,
        internal_do_not_use_render: ({ isFormControl: p }) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(
            VR,
            {
              ...m,
              ref: n,
              __scopeSwitch: r
            }
          ),
          p && /* @__PURE__ */ i.jsx(
            GR,
            {
              __scopeSwitch: r
            }
          )
        ] })
      }
    );
  }, "Switch")
), HR = "SwitchThumb", UR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ mr(function(t, n) {
    const { __scopeSwitch: r, ...o } = t, s = Hp(HR, r);
    return /* @__PURE__ */ i.jsx(
      xe.span,
      {
        "data-state": Up(s.checked),
        "data-disabled": s.disabled ? "" : void 0,
        ...o,
        ref: n
      }
    );
  }, "SwitchThumb")
), WR = "SwitchBubbleInput", GR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ mr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      userClick: l,
      checked: a,
      defaultChecked: c,
      required: u,
      disabled: f,
      name: d,
      value: m,
      form: p,
      bubbleInput: x,
      setBubbleInput: w
    } = Hp(WR, t), j = we(o, w), v = Pp(s), g = h.useRef(!1), y = h.useRef(a), b = h.useRef(l), C = h.useRef(null);
    h.useEffect(() => {
      const k = x;
      if (!k) return;
      const S = window.HTMLInputElement.prototype, N = Object.getOwnPropertyDescriptor(
        S,
        "checked"
      ).set;
      if (!N)
        return;
      const D = y.current !== a;
      y.current = a;
      const z = l !== null && l !== b.current;
      if (b.current = l, z)
        C.current = D ? null : l, D && N.call(k, a), k.dispatchEvent(
          new Event("click", { bubbles: !l.hasConsumerStoppedPropagation })
        );
      else if (D) {
        const P = C.current;
        C.current = null;
        const R = (P == null ? void 0 : P.requestedChecked) === a;
        g.current = !0, N.call(k, a), k.dispatchEvent(
          new Event("click", {
            bubbles: !(R && P.hasConsumerStoppedPropagation)
          })
        ), g.current = !1;
      }
    }, [x, a, l]);
    const E = h.useRef(a);
    return /* @__PURE__ */ i.jsx(
      xe.input,
      {
        type: "checkbox",
        "aria-hidden": !0,
        defaultChecked: c ?? E.current,
        required: u,
        disabled: f,
        name: d,
        value: m,
        form: p,
        ...r,
        tabIndex: -1,
        ref: j,
        onClick: ve(n, (k) => {
          g.current && k.stopPropagation();
        }),
        style: {
          ...r.style,
          ...v,
          position: "absolute",
          pointerEvents: "none",
          opacity: 0,
          margin: 0,
          // We transform because the input is absolutely positioned but we have
          // rendered it **after** the button. This pulls it back to sit on top
          // of the button.
          transform: "translateX(-100%)"
        }
      }
    );
  }, "SwitchBubbleInput")
);
function qw(e) {
  return typeof e == "function";
}
mr(qw, "isFunction");
function Up(e) {
  return e ? "checked" : "unchecked";
}
mr(Up, "getState");
var KR = Object.defineProperty, Fn = (e, t) => KR(e, "name", { value: t, configurable: !0 }), Wp = "Popover", [Qw, aD] = /* @__PURE__ */ jr(Wp, [
  Ya
]), Gp = Ya(), [XR, ni] = Qw(Wp), YR = /* @__PURE__ */ Fn((e) => {
  const {
    __scopePopover: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !1
  } = e, a = Gp(t), c = h.useRef(null), [u, f] = h.useState(!1), [d, m] = h.useState(0), [p, x] = h.useState(0), [w, j] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Wp
  });
  return /* @__PURE__ */ i.jsx(aw, { ...a, children: /* @__PURE__ */ i.jsx(
    XR,
    {
      scope: t,
      contentId: pt(),
      titleId: pt(),
      descriptionId: pt(),
      titlePresent: d > 0,
      descriptionPresent: p > 0,
      setTitleCount: m,
      setDescriptionCount: x,
      triggerRef: c,
      open: w,
      onOpenChange: j,
      onOpenToggle: h.useCallback(() => j((v) => !v), [j]),
      hasCustomAnchor: u,
      onCustomAnchorAdd: h.useCallback(() => f(!0), []),
      onCustomAnchorRemove: h.useCallback(() => f(!1), []),
      modal: l,
      children: n
    }
  ) });
}, "Popover"), qR = "PopoverTrigger", QR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ Fn(function(t, n) {
    const { __scopePopover: r, ...o } = t, s = ni(qR, r), l = Gp(r), a = we(n, s.triggerRef), c = /* @__PURE__ */ i.jsx(
      xe.button,
      {
        type: "button",
        "aria-haspopup": "dialog",
        "aria-expanded": s.open,
        "aria-controls": s.open ? s.contentId : void 0,
        "data-state": Kp(s.open),
        ...o,
        ref: a,
        onClick: ve(t.onClick, s.onOpenToggle)
      }
    );
    return s.hasCustomAnchor ? c : /* @__PURE__ */ i.jsx(cw, { asChild: !0, ...l, children: c });
  }, "PopoverTrigger")
), Zw = "PopoverPortal", [ZR, JR] = Qw(Zw, {
  forceMount: void 0
}), eN = /* @__PURE__ */ Fn((e) => {
  const { __scopePopover: t, forceMount: n, children: r, container: o } = e, s = ni(Zw, t);
  return /* @__PURE__ */ i.jsx(ZR, { scope: t, forceMount: n, children: /* @__PURE__ */ i.jsx(ti, { present: n || s.open, children: /* @__PURE__ */ i.jsx(_p, { asChild: !0, container: o, children: r }) }) });
}, "PopoverPortal"), fs = "PopoverContent", tN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = JR(fs, t.__scopePopover), { forceMount: o = r.forceMount, ...s } = t, l = ni(fs, t.__scopePopover);
    return /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(rN, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(oN, { ...s, ref: n }) });
  }, "PopoverContent")
), nN = /* @__PURE__ */ _n("PopoverContent.RemoveScroll"), rN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = ni(fs, t.__scopePopover), o = h.useRef(null), s = we(n, o), l = h.useRef(!1);
    Cs();
    const { nodes: a, registry: c } = wp(), u = Za();
    return h.useEffect(() => {
      const f = o.current;
      if (f) {
        const d = f.ownerDocument, m = [...u.elements].filter(
          (w) => w.ownerDocument === d
        ), p = Rs(
          /* @__PURE__ */ new Set([f, ...m]),
          d.body
        ), x = u.subscribe((w) => {
          if (w.ownerDocument === d)
            return p.keep(w);
        });
        return () => {
          x(), p();
        };
      }
    }, [u]), /* @__PURE__ */ i.jsx(Qa, { registry: u, children: /* @__PURE__ */ i.jsx(
      tc,
      {
        as: nN,
        allowPinchZoom: !0,
        shards: h.useMemo(
          () => [o, ...a.map((f) => ({ current: f }))],
          [o, a]
        ),
        children: /* @__PURE__ */ i.jsx(
          Jw,
          {
            ...t,
            ref: s,
            branchNodes: a,
            branchRegistry: c,
            trapFocus: r.open,
            disableOutsidePointerEvents: !0,
            onCloseAutoFocus: ve(t.onCloseAutoFocus, (f) => {
              var d;
              f.preventDefault(), l.current || (d = r.triggerRef.current) == null || d.focus();
            }),
            onPointerDownOutside: ve(
              t.onPointerDownOutside,
              (f) => {
                const d = f.detail.originalEvent, m = d.button === 0 && d.ctrlKey === !0, p = d.button === 2 || m;
                l.current = p;
              },
              { checkForDefaultPrevented: !1 }
            ),
            onFocusOutside: ve(
              t.onFocusOutside,
              (f) => f.preventDefault(),
              { checkForDefaultPrevented: !1 }
            )
          }
        )
      }
    ) });
  }, "PopoverContentModal")
), oN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = ni(fs, t.__scopePopover), o = h.useRef(!1), s = h.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      Jw,
      {
        ...t,
        ref: n,
        trapFocus: !1,
        disableOutsidePointerEvents: !1,
        onCloseAutoFocus: (l) => {
          var a, c;
          (a = t.onCloseAutoFocus) == null || a.call(t, l), l.defaultPrevented || (o.current || (c = r.triggerRef.current) == null || c.focus(), l.preventDefault()), o.current = !1, s.current = !1;
        },
        onInteractOutside: (l) => {
          var u, f;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (s.current = !0));
          const a = l.target;
          ((f = r.triggerRef.current) == null ? void 0 : f.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && s.current && l.preventDefault();
        }
      }
    );
  }, "PopoverContentNonModal")
), Jw = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const {
      __scopePopover: r,
      trapFocus: o,
      onOpenAutoFocus: s,
      onCloseAutoFocus: l,
      disableOutsidePointerEvents: a,
      onEscapeKeyDown: c,
      onPointerDownOutside: u,
      onFocusOutside: f,
      onInteractOutside: d,
      "aria-describedby": m,
      branchNodes: p,
      branchRegistry: x,
      ...w
    } = t, j = ni(fs, r), v = Gp(r), [g, y] = h.useState(null), b = we(n, y);
    return Ly(g), /* @__PURE__ */ i.jsx(yp, { registry: x, children: /* @__PURE__ */ i.jsx(
      xp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: p,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          mp,
          {
            asChild: !0,
            disableOutsidePointerEvents: a,
            onInteractOutside: d,
            onEscapeKeyDown: c,
            onPointerDownOutside: u,
            onFocusOutside: f,
            onDismiss: () => j.onOpenChange(!1),
            deferPointerDownOutside: !0,
            children: /* @__PURE__ */ i.jsx(
              dw,
              {
                "data-state": Kp(j.open),
                role: "dialog",
                id: j.contentId,
                "aria-labelledby": j.titlePresent ? j.titleId : void 0,
                "aria-describedby": j.descriptionPresent ? eS(m, j.descriptionId) : m,
                ...v,
                ...w,
                ref: b,
                style: {
                  ...w.style,
                  "--radix-popover-content-transform-origin": "var(--radix-popper-transform-origin)",
                  "--radix-popover-content-available-width": "var(--radix-popper-available-width)",
                  "--radix-popover-content-available-height": "var(--radix-popper-available-height)",
                  "--radix-popover-trigger-width": "var(--radix-popper-anchor-width)",
                  "--radix-popover-trigger-height": "var(--radix-popper-anchor-height)"
                }
              }
            )
          }
        )
      }
    ) });
  }, "PopoverContentImpl")
);
function Kp(e) {
  return e ? "open" : "closed";
}
Fn(Kp, "getState");
function eS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
Fn(eS, "concatAriaDescribedby");
var rg = 1, iN = 0.9, sN = 0.8, lN = 0.17, ru = 0.1, ou = 0.999, aN = 0.9999, cN = 0.99, uN = /[\\\/_+.#"@\[\(\{&]/, dN = /[\\\/_+.#"@\[\(\{&]/g, fN = /[\s-]/, tS = /[\s-]/g;
function Wd(e, t, n, r, o, s, l) {
  if (s === t.length) return o === e.length ? rg : cN;
  var a = `${o},${s}`;
  if (l[a] !== void 0) return l[a];
  for (var c = r.charAt(s), u = n.indexOf(c, o), f = 0, d, m, p, x; u >= 0; ) d = Wd(e, t, n, r, u + 1, s + 1, l), d > f && (u === o ? d *= rg : uN.test(e.charAt(u - 1)) ? (d *= sN, p = e.slice(o, u - 1).match(dN), p && o > 0 && (d *= Math.pow(ou, p.length))) : fN.test(e.charAt(u - 1)) ? (d *= iN, x = e.slice(o, u - 1).match(tS), x && o > 0 && (d *= Math.pow(ou, x.length))) : (d *= lN, o > 0 && (d *= Math.pow(ou, u - o))), e.charAt(u) !== t.charAt(s) && (d *= aN)), (d < ru && n.charAt(u - 1) === r.charAt(s + 1) || r.charAt(s + 1) === r.charAt(s) && n.charAt(u - 1) !== r.charAt(s)) && (m = Wd(e, t, n, r, u + 1, s + 2, l), m * ru > d && (d = m * ru)), d > f && (f = d), u = n.indexOf(c, u + 1);
  return l[a] = f, f;
}
function og(e) {
  return e.toLowerCase().replace(tS, " ");
}
function pN(e, t, n) {
  return e = n && n.length > 0 ? `${e + " " + n.join(" ")}` : e, Wd(e, t, og(e), og(t), 0, 0, {});
}
var hN = Object.defineProperty, en = (e, t) => hN(e, "name", { value: t, configurable: !0 }), Xp = "Dialog", [nS, cD] = /* @__PURE__ */ jr(Xp), [mN, to] = nS(Xp), gN = /* @__PURE__ */ en((e) => {
  const {
    __scopeDialog: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !0
  } = e, a = h.useRef(null), c = h.useRef(null), { nodes: u, registry: f } = wp(), [d, m] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Xp
  }), p = pt(), x = pt(), [w, j] = h.useState(p), [v, g] = h.useState(x), [y, b] = h.useState(() => /* @__PURE__ */ new Set()), [C, E] = h.useState(0);
  return /* @__PURE__ */ i.jsx(
    mN,
    {
      scope: t,
      triggerRef: a,
      contentRef: c,
      contentId: v || x,
      setContentId: g,
      titleId: w || p,
      setTitleId: j,
      descriptionIds: y,
      setDescriptionIds: b,
      titlePresent: C > 0,
      descriptionPresent: y.size > 0,
      setTitleCount: E,
      open: d,
      onOpenChange: m,
      onOpenToggle: h.useCallback(() => m((k) => !k), [m]),
      modal: l,
      branchNodes: u,
      branchRegistry: f,
      children: n
    }
  );
}, "Dialog"), rS = "DialogPortal", [vN, oS] = nS(rS, {
  forceMount: void 0
}), xN = /* @__PURE__ */ en((e) => {
  const { __scopeDialog: t, forceMount: n, children: r, container: o } = e, s = to(rS, t);
  return /* @__PURE__ */ i.jsx(vN, { scope: t, forceMount: n, children: h.Children.map(r, (l) => /* @__PURE__ */ i.jsx(ti, { present: n || s.open, children: /* @__PURE__ */ i.jsx(_p, { asChild: !0, container: o, children: l }) })) });
}, "DialogPortal"), Gd = "DialogOverlay", yN = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ en(function(t, n) {
    const r = oS(Gd, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = to(Gd, t.__scopeDialog);
    return l.modal ? /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: /* @__PURE__ */ i.jsx(SN, { ...s, ref: n }) }) : null;
  }, "DialogOverlay")
), wN = /* @__PURE__ */ _n("DialogOverlay.RemoveScroll"), SN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const { __scopeDialog: r, ...o } = t, s = to(Gd, r), l = My(), a = we(n, l);
    return (
      // Make sure `Content` is scrollable even when it doesn't live inside
      // `RemoveScroll` (eg. when `Overlay` and `Content` are siblings). Nested
      // layers are registered as branches and added as shards so they remain
      // scrollable too. See https://github.com/radix-ui/primitives/issues/3423
      /* @__PURE__ */ i.jsx(
        tc,
        {
          as: wN,
          allowPinchZoom: !0,
          shards: h.useMemo(
            () => [s.contentRef, ...s.branchNodes.map((c) => ({ current: c }))],
            [s.contentRef, s.branchNodes]
          ),
          children: /* @__PURE__ */ i.jsx(
            xe.div,
            {
              "data-state": Yp(s.open),
              ...o,
              ref: a,
              style: { pointerEvents: "auto", ...o.style }
            }
          )
        }
      )
    );
  }, "DialogOverlayImpl")
), ps = "DialogContent", jN = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ en(function(t, n) {
    const r = oS(ps, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = to(ps, t.__scopeDialog);
    return /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(bN, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(CN, { ...s, ref: n }) });
  }, "DialogContent")
), bN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const r = to(ps, t.__scopeDialog), o = h.useRef(null), s = we(n, r.contentRef, o), l = Za();
    return h.useEffect(() => {
      const a = o.current;
      if (a) {
        const c = a.ownerDocument, u = [...l.elements].filter(
          (m) => m.ownerDocument === c
        ), f = Rs(
          /* @__PURE__ */ new Set([a, ...u]),
          c.body
        ), d = l.subscribe((m) => {
          if (m.ownerDocument === c)
            return f.keep(m);
        });
        return () => {
          d(), f();
        };
      }
    }, [l]), /* @__PURE__ */ i.jsx(Qa, { registry: l, children: /* @__PURE__ */ i.jsx(
      iS,
      {
        ...t,
        ref: s,
        trapFocus: r.open,
        disableOutsidePointerEvents: r.open,
        onCloseAutoFocus: ve(t.onCloseAutoFocus, (a) => {
          var c;
          a.preventDefault(), (c = r.triggerRef.current) == null || c.focus();
        }),
        onPointerDownOutside: ve(t.onPointerDownOutside, (a) => {
          const c = a.detail.originalEvent, u = c.button === 0 && c.ctrlKey === !0;
          (c.button === 2 || u) && a.preventDefault();
        }),
        onFocusOutside: ve(
          t.onFocusOutside,
          (a) => a.preventDefault()
        )
      }
    ) });
  }, "DialogContentModal")
), CN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const r = to(ps, t.__scopeDialog), o = h.useRef(!1), s = h.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      iS,
      {
        ...t,
        ref: n,
        trapFocus: !1,
        disableOutsidePointerEvents: !1,
        onCloseAutoFocus: (l) => {
          var a, c;
          (a = t.onCloseAutoFocus) == null || a.call(t, l), l.defaultPrevented || (o.current || (c = r.triggerRef.current) == null || c.focus(), l.preventDefault()), o.current = !1, s.current = !1;
        },
        onInteractOutside: (l) => {
          var u, f;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (s.current = !0));
          const a = l.target;
          ((f = r.triggerRef.current) == null ? void 0 : f.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && s.current && l.preventDefault();
        }
      }
    );
  }, "DialogContentNonModal")
), iS = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const {
      __scopeDialog: r,
      trapFocus: o,
      onOpenAutoFocus: s,
      onCloseAutoFocus: l,
      "aria-describedby": a,
      children: c,
      id: u,
      ...f
    } = t, d = to(ps, r);
    Cs();
    const { setContentId: m } = d;
    return Ve(() => (m(lS(u) || void 0), () => m(void 0)), [u, m]), /* @__PURE__ */ i.jsx(yp, { registry: d.branchRegistry, children: /* @__PURE__ */ i.jsx(
      xp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: d.branchNodes,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          mp,
          {
            role: "dialog",
            id: d.contentId,
            "aria-labelledby": d.titlePresent ? d.titleId : void 0,
            "aria-describedby": d.descriptionPresent ? sS(a, ...d.descriptionIds) : a,
            "data-state": Yp(d.open),
            ...f,
            ref: n,
            deferPointerDownOutside: !0,
            onDismiss: () => d.onOpenChange(!1),
            children: c
          }
        )
      }
    ) });
  }, "DialogContentImpl")
);
function sS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of n.trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
en(sS, "concatAriaDescribedby");
function Yp(e) {
  return e ? "open" : "closed";
}
en(Yp, "getState");
function lS(e) {
  return typeof e == "number" ? String(e) : e;
}
en(lS, "toValidId");
var xi = '[cmdk-group=""]', iu = '[cmdk-group-items=""]', kN = '[cmdk-group-heading=""]', aS = '[cmdk-item=""]', ig = `${aS}:not([aria-disabled="true"])`, Kd = "cmdk-item-select", mo = "data-value", EN = (e, t, n) => pN(e, t, n), cS = h.createContext(void 0), Ns = () => h.useContext(cS), uS = h.createContext(void 0), qp = () => h.useContext(uS), dS = h.createContext(void 0), fS = h.forwardRef((e, t) => {
  let n = go(() => {
    var F, V;
    return { search: "", value: (V = (F = e.value) != null ? F : e.defaultValue) != null ? V : "", selectedItemId: void 0, filtered: { count: 0, items: /* @__PURE__ */ new Map(), groups: /* @__PURE__ */ new Set() } };
  }), r = go(() => /* @__PURE__ */ new Set()), o = go(() => /* @__PURE__ */ new Map()), s = go(() => /* @__PURE__ */ new Map()), l = go(() => /* @__PURE__ */ new Set()), a = pS(e), { label: c, children: u, value: f, onValueChange: d, filter: m, shouldFilter: p, loop: x, disablePointerSelection: w = !1, vimBindings: j = !0, ...v } = e, g = pt(), y = pt(), b = pt(), C = h.useRef(null), E = ON();
  Xr(() => {
    if (f !== void 0) {
      let F = f.trim();
      n.current.value = F, k.emit();
    }
  }, [f]), Xr(() => {
    E(6, P);
  }, []);
  let k = h.useMemo(() => ({ subscribe: (F) => (l.current.add(F), () => l.current.delete(F)), snapshot: () => n.current, setState: (F, V, W) => {
    var H, U, Y, se;
    if (!Object.is(n.current[F], V)) {
      if (n.current[F] = V, F === "search") z(), N(), E(1, D);
      else if (F === "value") {
        if (document.activeElement.hasAttribute("cmdk-input") || document.activeElement.hasAttribute("cmdk-root")) {
          let re = document.getElementById(b);
          re ? re.focus() : (H = document.getElementById(g)) == null || H.focus();
        }
        if (E(7, () => {
          var re;
          n.current.selectedItemId = (re = R()) == null ? void 0 : re.id, k.emit();
        }), W || E(5, P), ((U = a.current) == null ? void 0 : U.value) !== void 0) {
          let re = V ?? "";
          (se = (Y = a.current).onValueChange) == null || se.call(Y, re);
          return;
        }
      }
      k.emit();
    }
  }, emit: () => {
    l.current.forEach((F) => F());
  } }), []), S = h.useMemo(() => ({ value: (F, V, W) => {
    var H;
    V !== ((H = s.current.get(F)) == null ? void 0 : H.value) && (s.current.set(F, { value: V, keywords: W }), n.current.filtered.items.set(F, M(V, W)), E(2, () => {
      N(), k.emit();
    }));
  }, item: (F, V) => (r.current.add(F), V && (o.current.has(V) ? o.current.get(V).add(F) : o.current.set(V, /* @__PURE__ */ new Set([F]))), E(3, () => {
    z(), N(), n.current.value || D(), k.emit();
  }), () => {
    s.current.delete(F), r.current.delete(F), n.current.filtered.items.delete(F);
    let W = R();
    E(4, () => {
      z(), (W == null ? void 0 : W.getAttribute("id")) === F && D(), k.emit();
    });
  }), group: (F) => (o.current.has(F) || o.current.set(F, /* @__PURE__ */ new Set()), () => {
    s.current.delete(F), o.current.delete(F);
  }), filter: () => a.current.shouldFilter, label: c || e["aria-label"], getDisablePointerSelection: () => a.current.disablePointerSelection, listId: g, inputId: b, labelId: y, listInnerRef: C }), []);
  function M(F, V) {
    var W, H;
    let U = (H = (W = a.current) == null ? void 0 : W.filter) != null ? H : EN;
    return F ? U(F, n.current.search, V) : 0;
  }
  function N() {
    if (!n.current.search || a.current.shouldFilter === !1) return;
    let F = n.current.filtered.items, V = [];
    n.current.filtered.groups.forEach((H) => {
      let U = o.current.get(H), Y = 0;
      U.forEach((se) => {
        let re = F.get(se);
        Y = Math.max(re, Y);
      }), V.push([H, Y]);
    });
    let W = C.current;
    _().sort((H, U) => {
      var Y, se;
      let re = H.getAttribute("id"), he = U.getAttribute("id");
      return ((Y = F.get(he)) != null ? Y : 0) - ((se = F.get(re)) != null ? se : 0);
    }).forEach((H) => {
      let U = H.closest(iu);
      U ? U.appendChild(H.parentElement === U ? H : H.closest(`${iu} > *`)) : W.appendChild(H.parentElement === W ? H : H.closest(`${iu} > *`));
    }), V.sort((H, U) => U[1] - H[1]).forEach((H) => {
      var U;
      let Y = (U = C.current) == null ? void 0 : U.querySelector(`${xi}[${mo}="${encodeURIComponent(H[0])}"]`);
      Y == null || Y.parentElement.appendChild(Y);
    });
  }
  function D() {
    let F = _().find((W) => W.getAttribute("aria-disabled") !== "true"), V = F == null ? void 0 : F.getAttribute(mo);
    k.setState("value", V || void 0);
  }
  function z() {
    var F, V, W, H;
    if (!n.current.search || a.current.shouldFilter === !1) {
      n.current.filtered.count = r.current.size;
      return;
    }
    n.current.filtered.groups = /* @__PURE__ */ new Set();
    let U = 0;
    for (let Y of r.current) {
      let se = (V = (F = s.current.get(Y)) == null ? void 0 : F.value) != null ? V : "", re = (H = (W = s.current.get(Y)) == null ? void 0 : W.keywords) != null ? H : [], he = M(se, re);
      n.current.filtered.items.set(Y, he), he > 0 && U++;
    }
    for (let [Y, se] of o.current) for (let re of se) if (n.current.filtered.items.get(re) > 0) {
      n.current.filtered.groups.add(Y);
      break;
    }
    n.current.filtered.count = U;
  }
  function P() {
    var F, V, W;
    let H = R();
    H && (((F = H.parentElement) == null ? void 0 : F.firstChild) === H && ((W = (V = H.closest(xi)) == null ? void 0 : V.querySelector(kN)) == null || W.scrollIntoView({ block: "nearest" })), H.scrollIntoView({ block: "nearest" }));
  }
  function R() {
    var F;
    return (F = C.current) == null ? void 0 : F.querySelector(`${aS}[aria-selected="true"]`);
  }
  function _() {
    var F;
    return Array.from(((F = C.current) == null ? void 0 : F.querySelectorAll(ig)) || []);
  }
  function L(F) {
    let V = _()[F];
    V && k.setState("value", V.getAttribute(mo));
  }
  function O(F) {
    var V;
    let W = R(), H = _(), U = H.findIndex((se) => se === W), Y = H[U + F];
    (V = a.current) != null && V.loop && (Y = U + F < 0 ? H[H.length - 1] : U + F === H.length ? H[0] : H[U + F]), Y && k.setState("value", Y.getAttribute(mo));
  }
  function T(F) {
    let V = R(), W = V == null ? void 0 : V.closest(xi), H;
    for (; W && !H; ) W = F > 0 ? FN(W, xi) : AN(W, xi), H = W == null ? void 0 : W.querySelector(ig);
    H ? k.setState("value", H.getAttribute(mo)) : O(F);
  }
  let A = () => L(_().length - 1), I = (F) => {
    F.preventDefault(), F.metaKey ? A() : F.altKey ? T(1) : O(1);
  }, $ = (F) => {
    F.preventDefault(), F.metaKey ? L(0) : F.altKey ? T(-1) : O(-1);
  };
  return h.createElement(xe.div, { ref: t, tabIndex: -1, ...v, "cmdk-root": "", onKeyDown: (F) => {
    var V;
    (V = v.onKeyDown) == null || V.call(v, F);
    let W = F.nativeEvent.isComposing || F.keyCode === 229;
    if (!(F.defaultPrevented || W)) switch (F.key) {
      case "n":
      case "j": {
        j && F.ctrlKey && I(F);
        break;
      }
      case "ArrowDown": {
        I(F);
        break;
      }
      case "p":
      case "k": {
        j && F.ctrlKey && $(F);
        break;
      }
      case "ArrowUp": {
        $(F);
        break;
      }
      case "Home": {
        F.preventDefault(), L(0);
        break;
      }
      case "End": {
        F.preventDefault(), A();
        break;
      }
      case "Enter": {
        F.preventDefault();
        let H = R();
        if (H) {
          let U = new Event(Kd);
          H.dispatchEvent(U);
        }
      }
    }
  } }, h.createElement("label", { "cmdk-label": "", htmlFor: S.inputId, id: S.labelId, style: zN }, c), ic(e, (F) => h.createElement(uS.Provider, { value: k }, h.createElement(cS.Provider, { value: S }, F))));
}), RN = h.forwardRef((e, t) => {
  var n, r;
  let o = pt(), s = h.useRef(null), l = h.useContext(dS), a = Ns(), c = pS(e), u = (r = (n = c.current) == null ? void 0 : n.forceMount) != null ? r : l == null ? void 0 : l.forceMount;
  Xr(() => {
    if (!u) return a.item(o, l == null ? void 0 : l.id);
  }, [u]);
  let f = hS(o, s, [e.value, e.children, s], e.keywords), d = qp(), m = gr((E) => E.value && E.value === f.current), p = gr((E) => u || a.filter() === !1 ? !0 : E.search ? E.filtered.items.get(o) > 0 : !0);
  h.useEffect(() => {
    let E = s.current;
    if (!(!E || e.disabled)) return E.addEventListener(Kd, x), () => E.removeEventListener(Kd, x);
  }, [p, e.onSelect, e.disabled]);
  function x() {
    var E, k;
    w(), (k = (E = c.current).onSelect) == null || k.call(E, f.current);
  }
  function w() {
    d.setState("value", f.current, !0);
  }
  if (!p) return null;
  let { disabled: j, value: v, onSelect: g, forceMount: y, keywords: b, ...C } = e;
  return h.createElement(xe.div, { ref: Hr(s, t), ...C, id: o, "cmdk-item": "", role: "option", "aria-disabled": !!j, "aria-selected": !!m, "data-disabled": !!j, "data-selected": !!m, onPointerMove: j || a.getDisablePointerSelection() ? void 0 : w, onClick: j ? void 0 : x }, e.children);
}), NN = h.forwardRef((e, t) => {
  let { heading: n, children: r, forceMount: o, ...s } = e, l = pt(), a = h.useRef(null), c = h.useRef(null), u = pt(), f = Ns(), d = gr((p) => o || f.filter() === !1 ? !0 : p.search ? p.filtered.groups.has(l) : !0);
  Xr(() => f.group(l), []), hS(l, a, [e.value, e.heading, c]);
  let m = h.useMemo(() => ({ id: l, forceMount: o }), [o]);
  return h.createElement(xe.div, { ref: Hr(a, t), ...s, "cmdk-group": "", role: "presentation", hidden: d ? void 0 : !0 }, n && h.createElement("div", { ref: c, "cmdk-group-heading": "", "aria-hidden": !0, id: u }, n), ic(e, (p) => h.createElement("div", { "cmdk-group-items": "", role: "group", "aria-labelledby": n ? u : void 0 }, h.createElement(dS.Provider, { value: m }, p))));
}), PN = h.forwardRef((e, t) => {
  let { alwaysRender: n, ...r } = e, o = h.useRef(null), s = gr((l) => !l.search);
  return !n && !s ? null : h.createElement(xe.div, { ref: Hr(o, t), ...r, "cmdk-separator": "", role: "separator" });
}), _N = h.forwardRef((e, t) => {
  let { onValueChange: n, ...r } = e, o = e.value != null, s = qp(), l = gr((u) => u.search), a = gr((u) => u.selectedItemId), c = Ns();
  return h.useEffect(() => {
    e.value != null && s.setState("search", e.value);
  }, [e.value]), h.createElement(xe.input, { ref: t, ...r, "cmdk-input": "", autoComplete: "off", autoCorrect: "off", spellCheck: !1, "aria-autocomplete": "list", role: "combobox", "aria-expanded": !0, "aria-controls": c.listId, "aria-labelledby": c.labelId, "aria-activedescendant": a, id: c.inputId, type: "text", value: o ? e.value : l, onChange: (u) => {
    o || s.setState("search", u.target.value), n == null || n(u.target.value);
  } });
}), IN = h.forwardRef((e, t) => {
  let { children: n, label: r = "Suggestions", ...o } = e, s = h.useRef(null), l = h.useRef(null), a = gr((u) => u.selectedItemId), c = Ns();
  return h.useEffect(() => {
    if (l.current && s.current) {
      let u = l.current, f = s.current, d, m = new ResizeObserver(() => {
        d = requestAnimationFrame(() => {
          let p = u.offsetHeight;
          f.style.setProperty("--cmdk-list-height", p.toFixed(1) + "px");
        });
      });
      return m.observe(u), () => {
        cancelAnimationFrame(d), m.unobserve(u);
      };
    }
  }, []), h.createElement(xe.div, { ref: Hr(s, t), ...o, "cmdk-list": "", role: "listbox", tabIndex: -1, "aria-activedescendant": a, "aria-label": r, id: c.listId }, ic(e, (u) => h.createElement("div", { ref: Hr(l, c.listInnerRef), "cmdk-list-sizer": "" }, u)));
}), TN = h.forwardRef((e, t) => {
  let { open: n, onOpenChange: r, overlayClassName: o, contentClassName: s, container: l, ...a } = e;
  return h.createElement(gN, { open: n, onOpenChange: r }, h.createElement(xN, { container: l }, h.createElement(yN, { "cmdk-overlay": "", className: o }), h.createElement(jN, { "aria-label": e.label, "cmdk-dialog": "", className: s }, h.createElement(fS, { ref: t, ...a }))));
}), DN = h.forwardRef((e, t) => gr((n) => n.filtered.count === 0) ? h.createElement(xe.div, { ref: t, ...e, "cmdk-empty": "", role: "presentation" }) : null), MN = h.forwardRef((e, t) => {
  let { progress: n, children: r, label: o = "Loading...", ...s } = e;
  return h.createElement(xe.div, { ref: t, ...s, "cmdk-loading": "", role: "progressbar", "aria-valuenow": n, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": o }, ic(e, (l) => h.createElement("div", { "aria-hidden": !0 }, l)));
}), co = Object.assign(fS, { List: IN, Item: RN, Input: _N, Group: NN, Separator: PN, Dialog: TN, Empty: DN, Loading: MN });
function FN(e, t) {
  let n = e.nextElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.nextElementSibling;
  }
}
function AN(e, t) {
  let n = e.previousElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.previousElementSibling;
  }
}
function pS(e) {
  let t = h.useRef(e);
  return Xr(() => {
    t.current = e;
  }), t;
}
var Xr = typeof window > "u" ? h.useEffect : h.useLayoutEffect;
function go(e) {
  let t = h.useRef();
  return t.current === void 0 && (t.current = e()), t;
}
function gr(e) {
  let t = qp(), n = () => e(t.snapshot());
  return h.useSyncExternalStore(t.subscribe, n, n);
}
function hS(e, t, n, r = []) {
  let o = h.useRef(), s = Ns();
  return Xr(() => {
    var l;
    let a = (() => {
      var u;
      for (let f of n) {
        if (typeof f == "string") return f.trim();
        if (typeof f == "object" && "current" in f) return f.current ? (u = f.current.textContent) == null ? void 0 : u.trim() : o.current;
      }
    })(), c = r.map((u) => u.trim());
    s.value(e, a, c), (l = t.current) == null || l.setAttribute(mo, a), o.current = a;
  }), o;
}
var ON = () => {
  let [e, t] = h.useState(), n = go(() => /* @__PURE__ */ new Map());
  return Xr(() => {
    n.current.forEach((r) => r()), n.current = /* @__PURE__ */ new Map();
  }, [e]), (r, o) => {
    n.current.set(r, o), t({});
  };
};
function LN(e) {
  let t = e.type;
  return typeof t == "function" ? t(e.props) : "render" in t ? t.render(e.props) : e;
}
function ic({ asChild: e, children: t }, n) {
  return e && h.isValidElement(t) ? h.cloneElement(LN(t), { ref: t.ref }, n(t.props.children)) : n(t);
}
var zN = { position: "absolute", width: "1px", height: "1px", padding: "0", margin: "-1px", overflow: "hidden", clip: "rect(0, 0, 0, 0)", whiteSpace: "nowrap", borderWidth: "0" };
const mS = "__jf_empty__", sg = (e) => e === "" ? mS : e, $N = (e) => e === mS ? "" : e;
function Xd(e) {
  return e == null || typeof e == "boolean" ? "" : typeof e == "string" || typeof e == "number" ? String(e) : Array.isArray(e) ? e.map(Xd).join("") : q.isValidElement(e) ? Xd(e.props.children) : "";
}
function VN(e) {
  const t = [], n = (r, o) => {
    q.Children.forEach(r, (s) => {
      if (!q.isValidElement(s)) return;
      const l = s.props;
      if (s.type === "option") {
        const a = Xd(l.children).trim();
        t.push({
          value: l.value != null ? String(l.value) : a,
          label: a,
          disabled: !!l.disabled,
          group: o
        });
      } else s.type === "optgroup" ? n(l.children, String(l.label ?? "")) : s.type === q.Fragment && n(l.children, o);
    });
  };
  return n(e), t;
}
function ee(e) {
  const t = h.useMemo(
    () => VN(e.children),
    [e.children]
  ), [n, r] = h.useState(e.defaultValue ?? ""), o = e.value !== void 0 ? e.value : n, [s, l] = h.useState(!1), a = (p) => {
    var x;
    e.value === void 0 && r(p), (x = e.onValueChange) == null || x.call(e, p);
  }, c = t.find((p) => p.value === o), u = ((e.className ?? "") + " jf-select").trim(), f = /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-val", children: c ? c.label : e.placeholder ?? "" }),
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-chev", "aria-hidden": "true" })
  ] }), d = [];
  for (const p of t) {
    const x = d[d.length - 1];
    x && x.label === p.group ? x.items.push(p) : d.push({ label: p.group, items: [p] });
  }
  if (e.searchable)
    return /* @__PURE__ */ i.jsxs(YR, { open: s, onOpenChange: l, children: [
      /* @__PURE__ */ i.jsx(QR, { asChild: !0, children: /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          id: e.id,
          className: u,
          style: e.style,
          disabled: e.disabled,
          "aria-label": e["aria-label"],
          "aria-haspopup": "listbox",
          "data-jf-value": o,
          children: f
        }
      ) }),
      /* @__PURE__ */ i.jsx(eN, { children: /* @__PURE__ */ i.jsx(
        tN,
        {
          className: "jf-select-content jf-search-content",
          align: "start",
          sideOffset: 4,
          onOpenAutoFocus: (p) => p.preventDefault(),
          children: /* @__PURE__ */ i.jsxs(co, { label: e["aria-label"] ?? "搜索选择", children: [
            /* @__PURE__ */ i.jsx(
              co.Input,
              {
                className: "jf-search-input",
                autoFocus: !0,
                placeholder: e.searchPlaceholder ?? "搜索…"
              }
            ),
            /* @__PURE__ */ i.jsxs(co.List, { className: "jf-search-list", children: [
              /* @__PURE__ */ i.jsx(co.Empty, { className: "jf-search-empty", children: "无匹配项" }),
              d.map((p, x) => /* @__PURE__ */ i.jsx(
                co.Group,
                {
                  heading: p.label,
                  className: "jf-select-group",
                  children: p.items.map((w) => /* @__PURE__ */ i.jsxs(
                    co.Item,
                    {
                      className: "jf-select-item",
                      disabled: w.disabled,
                      value: w.label + " " + w.value,
                      "data-checked": w.value === o || void 0,
                      onSelect: () => {
                        a(w.value), l(!1);
                      },
                      children: [
                        /* @__PURE__ */ i.jsx("span", { className: "jf-select-item-label", children: w.label }),
                        w.value === o ? /* @__PURE__ */ i.jsx("span", { className: "jf-select-check", "aria-hidden": "true", children: "✓" }) : null
                      ]
                    },
                    w.value + "\0" + w.label
                  ))
                },
                x
              ))
            ] })
          ] })
        }
      ) })
    ] });
  const m = t.some((p) => p.value === o);
  return /* @__PURE__ */ i.jsxs(
    lR,
    {
      value: m ? sg(o) : void 0,
      disabled: e.disabled,
      onValueChange: (p) => a($N(p)),
      children: [
        /* @__PURE__ */ i.jsx(
          cR,
          {
            id: e.id,
            className: u,
            style: e.style,
            "aria-label": e["aria-label"],
            "data-jf-value": o,
            children: f
          }
        ),
        /* @__PURE__ */ i.jsx(pR, { children: /* @__PURE__ */ i.jsx(
          hR,
          {
            className: "jf-select-content",
            position: "popper",
            sideOffset: 4,
            children: /* @__PURE__ */ i.jsx(SR, { className: "jf-select-viewport", children: d.map((p, x) => {
              const w = p.items.map((j) => /* @__PURE__ */ i.jsxs(
                PR,
                {
                  className: "jf-select-item",
                  value: sg(j.value),
                  disabled: j.disabled,
                  children: [
                    /* @__PURE__ */ i.jsx(_R, { children: j.label }),
                    /* @__PURE__ */ i.jsx(TR, { className: "jf-select-check", children: "✓" })
                  ]
                },
                j.value + "\0" + j.label
              ));
              return p.label ? /* @__PURE__ */ i.jsxs(kR, { className: "jf-select-group", children: [
                /* @__PURE__ */ i.jsx(RR, { className: "jf-select-group-label", children: p.label }),
                w
              ] }, x) : /* @__PURE__ */ i.jsx(q.Fragment, { children: w }, x);
            }) })
          }
        ) })
      ]
    }
  );
}
function gS(e) {
  const t = ((e.className ?? "") + (e.checked && !e.children ? " on" : "")).trim();
  return /* @__PURE__ */ i.jsx(
    BR,
    {
      type: "button",
      className: t,
      checked: e.checked,
      disabled: e.disabled,
      "aria-label": e["aria-label"],
      onCheckedChange: e.onCheckedChange,
      children: e.children ?? /* @__PURE__ */ i.jsx(UR, { asChild: !0, children: /* @__PURE__ */ i.jsx("span", {}) })
    }
  );
}
var An, lg = Dt;
An = lg.createRoot, lg.hydrateRoot;
let yi = null;
function BN() {
  return yi || (yi = import(new URL("assets/rich-text.js", document.baseURI).href), yi.catch(() => {
    yi = null;
  })), yi;
}
function HN({
  text: e,
  sources: t
}) {
  const n = h.useRef(null), r = h.useRef(null), [o, s] = h.useState(!1), l = h.useRef({ text: e, sources: t });
  return l.current = { text: e, sources: t }, h.useEffect(() => {
    let a = !0;
    return BN().then((c) => {
      !a || !n.current || r.current || (r.current = c.mount(n.current, l.current), s(!0));
    }).catch(() => {
    }), () => {
      if (a = !1, r.current) {
        try {
          r.current.unmount();
        } catch {
        }
        r.current = null;
      }
    };
  }, []), h.useEffect(() => {
    r.current && r.current.update({ text: e, sources: t });
  }, [e, t]), /* @__PURE__ */ i.jsxs("div", { className: "jc-rich-host", children: [
    !o && /* @__PURE__ */ i.jsx("span", { className: "jc-rich-plain", children: e }),
    /* @__PURE__ */ i.jsx("div", { ref: n })
  ] });
}
function vn({ label: e, rows: t = 3, className: n }) {
  return /* @__PURE__ */ i.jsxs(
    "div",
    {
      className: "jc-state-loading" + (n ? " " + n : ""),
      role: "status",
      "aria-label": e,
      "data-jc-state": "loading",
      children: [
        /* @__PURE__ */ i.jsx("p", { className: "sub jc-state-loading-label", children: e }),
        /* @__PURE__ */ i.jsx("div", { className: "jc-skeleton", "aria-hidden": "true", children: Array.from({ length: t }, (r, o) => /* @__PURE__ */ i.jsx(
          "span",
          {
            className: "jc-skeleton-bar",
            style: { width: o === t - 1 ? "55%" : "100%" }
          },
          o
        )) })
      ]
    }
  );
}
function be({
  title: e,
  text: t,
  actionLabel: n,
  onAction: r,
  variant: o = "inline",
  className: s,
  children: l
}) {
  return o === "page" ? /* @__PURE__ */ i.jsxs(
    "div",
    {
      className: "empty-state" + (s ? " " + s : ""),
      "data-jc-state": "empty",
      children: [
        e && /* @__PURE__ */ i.jsx("h3", { children: e }),
        t && /* @__PURE__ */ i.jsx("p", { children: t }),
        n && r && /* @__PURE__ */ i.jsx("button", { type: "button", className: "btn-p", onClick: r, children: n }),
        l
      ]
    }
  ) : /* @__PURE__ */ i.jsxs("p", { className: s || "sub", "data-jc-state": "empty", children: [
    e ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("b", { children: e }),
      t ? " " + t : ""
    ] }) : t,
    l,
    n && r && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      " ",
      /* @__PURE__ */ i.jsx("button", { type: "button", className: "chip", onClick: r, children: n })
    ] })
  ] });
}
function On({
  title: e,
  text: t,
  onRetry: n,
  retryLabel: r = "重试",
  variant: o = "inline",
  className: s,
  buttonClassName: l
}) {
  const a = n && /* @__PURE__ */ i.jsx(
    "button",
    {
      type: "button",
      className: l || "chip",
      onClick: n,
      children: r
    }
  );
  return o === "page" ? /* @__PURE__ */ i.jsxs(
    "div",
    {
      className: "empty-state" + (s ? " " + s : ""),
      role: "alert",
      "data-jc-state": "error",
      children: [
        e && /* @__PURE__ */ i.jsx("h3", { children: e }),
        /* @__PURE__ */ i.jsx("p", { children: t }),
        n && /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: l || "btn-p",
            onClick: n,
            children: r
          }
        )
      ]
    }
  ) : o === "card" ? /* @__PURE__ */ i.jsxs("div", { className: s || "card", role: "alert", "data-jc-state": "error", children: [
    e && /* @__PURE__ */ i.jsx("b", { children: e }),
    /* @__PURE__ */ i.jsx("p", { children: t }),
    a
  ] }) : /* @__PURE__ */ i.jsxs("p", { className: s || "sub", role: "alert", "data-jc-state": "error", children: [
    e ? e + "：" : "",
    t,
    a ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      " ",
      a
    ] }) : null
  ] });
}
const su = /* @__PURE__ */ new Map();
function no(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = su.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    su.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = An(n), r._jcEl = n, su.set(e, r)), Dt.flushSync(() => r.render(/* @__PURE__ */ i.jsx(i.Fragment, { children: t }))), !0;
}
function Yd({ snap: e }) {
  return /* @__PURE__ */ i.jsx(
    ee,
    {
      className: e.cls + " set-sel",
      "aria-label": e.label,
      style: { maxWidth: 230, minHeight: 44 },
      defaultValue: e.selected,
      searchable: !0,
      children: e.options.map((t) => /* @__PURE__ */ i.jsx("option", { value: t.value, children: t.label }, t.value))
    }
  );
}
function UN({ snap: e }) {
  return /* @__PURE__ */ i.jsx(
    "span",
    {
      className: "chip vault-badge" + (e.spaceId ? " ok" : ""),
      "data-ownership-scope": e.scope,
      title: e.spaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间",
      children: e.label
    }
  );
}
function WN({ snap: e }) {
  return /* @__PURE__ */ i.jsx(
    "span",
    {
      className: "state-badge state-badge-" + e.state,
      "data-state": e.state,
      style: { color: e.color },
      title: e.title,
      children: e.label
    }
  );
}
/**
   * table-core
   *
   * Copyright (c) TanStack
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE.md file in the root directory of this source tree.
   *
   * @license MIT
   */
function tr(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function bt(e, t) {
  return (n) => {
    t.setState((r) => ({
      ...r,
      [e]: tr(n, r[e])
    }));
  };
}
function sc(e) {
  return e instanceof Function;
}
function GN(e) {
  return Array.isArray(e) && e.every((t) => typeof t == "number");
}
function KN(e, t) {
  const n = [], r = (o) => {
    o.forEach((s) => {
      n.push(s);
      const l = t(s);
      l != null && l.length && r(l);
    });
  };
  return r(e), n;
}
function Q(e, t, n) {
  let r = [], o;
  return (s) => {
    let l;
    n.key && n.debug && (l = Date.now());
    const a = e(s);
    if (!(a.length !== r.length || a.some((f, d) => r[d] !== f)))
      return o;
    r = a;
    let u;
    if (n.key && n.debug && (u = Date.now()), o = t(...a), n == null || n.onChange == null || n.onChange(o), n.key && n.debug && n != null && n.debug()) {
      const f = Math.round((Date.now() - l) * 100) / 100, d = Math.round((Date.now() - u) * 100) / 100, m = d / 16, p = (x, w) => {
        for (x = String(x); x.length < w; )
          x = " " + x;
        return x;
      };
      console.info(`%c⏱ ${p(d, 5)} /${p(f, 5)} ms`, `
            font-size: .6rem;
            font-weight: bold;
            color: hsl(${Math.max(0, Math.min(120 - 120 * m, 120))}deg 100% 31%);`, n == null ? void 0 : n.key);
    }
    return o;
  };
}
function Z(e, t, n, r) {
  return {
    debug: () => {
      var o;
      return (o = e == null ? void 0 : e.debugAll) != null ? o : e[t];
    },
    key: !1,
    onChange: r
  };
}
function XN(e, t, n, r) {
  const o = () => {
    var l;
    return (l = s.getValue()) != null ? l : e.options.renderFallbackValue;
  }, s = {
    id: `${t.id}_${n.id}`,
    row: t,
    column: n,
    getValue: () => t.getValue(r),
    renderValue: o,
    getContext: Q(() => [e, n, t, s], (l, a, c, u) => ({
      table: l,
      column: a,
      row: c,
      cell: u,
      getValue: u.getValue,
      renderValue: u.renderValue
    }), Z(e.options, "debugCells"))
  };
  return e._features.forEach((l) => {
    l.createCell == null || l.createCell(s, n, t, e);
  }, {}), s;
}
function YN(e, t, n, r) {
  var o, s;
  const a = {
    ...e._getDefaultColumnDef(),
    ...t
  }, c = a.accessorKey;
  let u = (o = (s = a.id) != null ? s : c ? typeof String.prototype.replaceAll == "function" ? c.replaceAll(".", "_") : c.replace(/\./g, "_") : void 0) != null ? o : typeof a.header == "string" ? a.header : void 0, f;
  if (a.accessorFn ? f = a.accessorFn : c && (c.includes(".") ? f = (m) => {
    let p = m;
    for (const w of c.split(".")) {
      var x;
      p = (x = p) == null ? void 0 : x[w];
    }
    return p;
  } : f = (m) => m[a.accessorKey]), !u)
    throw new Error();
  let d = {
    id: `${String(u)}`,
    accessorFn: f,
    parent: r,
    depth: n,
    columnDef: a,
    columns: [],
    getFlatColumns: Q(() => [!0], () => {
      var m;
      return [d, ...(m = d.columns) == null ? void 0 : m.flatMap((p) => p.getFlatColumns())];
    }, Z(e.options, "debugColumns")),
    getLeafColumns: Q(() => [e._getOrderColumnsFn()], (m) => {
      var p;
      if ((p = d.columns) != null && p.length) {
        let x = d.columns.flatMap((w) => w.getLeafColumns());
        return m(x);
      }
      return [d];
    }, Z(e.options, "debugColumns"))
  };
  for (const m of e._features)
    m.createColumn == null || m.createColumn(d, e);
  return d;
}
const Qe = "debugHeaders";
function ag(e, t, n) {
  var r;
  let s = {
    id: (r = n.id) != null ? r : t.id,
    column: t,
    index: n.index,
    isPlaceholder: !!n.isPlaceholder,
    placeholderId: n.placeholderId,
    depth: n.depth,
    subHeaders: [],
    colSpan: 0,
    rowSpan: 0,
    headerGroup: null,
    getLeafHeaders: () => {
      const l = [], a = (c) => {
        c.subHeaders && c.subHeaders.length && c.subHeaders.map(a), l.push(c);
      };
      return a(s), l;
    },
    getContext: () => ({
      table: e,
      header: s,
      column: t
    })
  };
  return e._features.forEach((l) => {
    l.createHeader == null || l.createHeader(s, e);
  }), s;
}
const qN = {
  createTable: (e) => {
    e.getHeaderGroups = Q(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => {
      var s, l;
      const a = (s = r == null ? void 0 : r.map((d) => n.find((m) => m.id === d)).filter(Boolean)) != null ? s : [], c = (l = o == null ? void 0 : o.map((d) => n.find((m) => m.id === d)).filter(Boolean)) != null ? l : [], u = n.filter((d) => !(r != null && r.includes(d.id)) && !(o != null && o.includes(d.id)));
      return ll(t, [...a, ...u, ...c], e);
    }, Z(e.options, Qe)), e.getCenterHeaderGroups = Q(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => (n = n.filter((s) => !(r != null && r.includes(s.id)) && !(o != null && o.includes(s.id))), ll(t, n, e, "center")), Z(e.options, Qe)), e.getLeftHeaderGroups = Q(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left], (t, n, r) => {
      var o;
      const s = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return ll(t, s, e, "left");
    }, Z(e.options, Qe)), e.getRightHeaderGroups = Q(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.right], (t, n, r) => {
      var o;
      const s = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return ll(t, s, e, "right");
    }, Z(e.options, Qe)), e.getFooterGroups = Q(() => [e.getHeaderGroups()], (t) => [...t].reverse(), Z(e.options, Qe)), e.getLeftFooterGroups = Q(() => [e.getLeftHeaderGroups()], (t) => [...t].reverse(), Z(e.options, Qe)), e.getCenterFooterGroups = Q(() => [e.getCenterHeaderGroups()], (t) => [...t].reverse(), Z(e.options, Qe)), e.getRightFooterGroups = Q(() => [e.getRightHeaderGroups()], (t) => [...t].reverse(), Z(e.options, Qe)), e.getFlatHeaders = Q(() => [e.getHeaderGroups()], (t) => t.map((n) => n.headers).flat(), Z(e.options, Qe)), e.getLeftFlatHeaders = Q(() => [e.getLeftHeaderGroups()], (t) => t.map((n) => n.headers).flat(), Z(e.options, Qe)), e.getCenterFlatHeaders = Q(() => [e.getCenterHeaderGroups()], (t) => t.map((n) => n.headers).flat(), Z(e.options, Qe)), e.getRightFlatHeaders = Q(() => [e.getRightHeaderGroups()], (t) => t.map((n) => n.headers).flat(), Z(e.options, Qe)), e.getCenterLeafHeaders = Q(() => [e.getCenterFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), Z(e.options, Qe)), e.getLeftLeafHeaders = Q(() => [e.getLeftFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), Z(e.options, Qe)), e.getRightLeafHeaders = Q(() => [e.getRightFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), Z(e.options, Qe)), e.getLeafHeaders = Q(() => [e.getLeftHeaderGroups(), e.getCenterHeaderGroups(), e.getRightHeaderGroups()], (t, n, r) => {
      var o, s, l, a, c, u;
      return [...(o = (s = t[0]) == null ? void 0 : s.headers) != null ? o : [], ...(l = (a = n[0]) == null ? void 0 : a.headers) != null ? l : [], ...(c = (u = r[0]) == null ? void 0 : u.headers) != null ? c : []].map((f) => f.getLeafHeaders()).flat();
    }, Z(e.options, Qe));
  }
};
function ll(e, t, n, r) {
  var o, s;
  let l = 0;
  const a = function(m, p) {
    p === void 0 && (p = 1), l = Math.max(l, p), m.filter((x) => x.getIsVisible()).forEach((x) => {
      var w;
      (w = x.columns) != null && w.length && a(x.columns, p + 1);
    }, 0);
  };
  a(e);
  let c = [];
  const u = (m, p) => {
    const x = {
      depth: p,
      id: [r, `${p}`].filter(Boolean).join("_"),
      headers: []
    }, w = [];
    m.forEach((j) => {
      const v = [...w].reverse()[0], g = j.column.depth === x.depth;
      let y, b = !1;
      if (g && j.column.parent ? y = j.column.parent : (y = j.column, b = !0), v && (v == null ? void 0 : v.column) === y)
        v.subHeaders.push(j);
      else {
        const C = ag(n, y, {
          id: [r, p, y.id, j == null ? void 0 : j.id].filter(Boolean).join("_"),
          isPlaceholder: b,
          placeholderId: b ? `${w.filter((E) => E.column === y).length}` : void 0,
          depth: p,
          index: w.length
        });
        C.subHeaders.push(j), w.push(C);
      }
      x.headers.push(j), j.headerGroup = x;
    }), c.push(x), p > 0 && u(w, p - 1);
  }, f = t.map((m, p) => ag(n, m, {
    depth: l,
    index: p
  }));
  u(f, l - 1), c.reverse();
  const d = (m) => m.filter((x) => x.column.getIsVisible()).map((x) => {
    let w = 0, j = 0, v = [0];
    x.subHeaders && x.subHeaders.length ? (v = [], d(x.subHeaders).forEach((y) => {
      let {
        colSpan: b,
        rowSpan: C
      } = y;
      w += b, v.push(C);
    })) : w = 1;
    const g = Math.min(...v);
    return j = j + g, x.colSpan = w, x.rowSpan = j, {
      colSpan: w,
      rowSpan: j
    };
  });
  return d((o = (s = c[0]) == null ? void 0 : s.headers) != null ? o : []), c;
}
const Qp = (e, t, n, r, o, s, l) => {
  let a = {
    id: t,
    index: r,
    original: n,
    depth: o,
    parentId: l,
    _valuesCache: {},
    _uniqueValuesCache: {},
    getValue: (c) => {
      if (a._valuesCache.hasOwnProperty(c))
        return a._valuesCache[c];
      const u = e.getColumn(c);
      if (u != null && u.accessorFn)
        return a._valuesCache[c] = u.accessorFn(a.original, r), a._valuesCache[c];
    },
    getUniqueValues: (c) => {
      if (a._uniqueValuesCache.hasOwnProperty(c))
        return a._uniqueValuesCache[c];
      const u = e.getColumn(c);
      if (u != null && u.accessorFn)
        return u.columnDef.getUniqueValues ? (a._uniqueValuesCache[c] = u.columnDef.getUniqueValues(a.original, r), a._uniqueValuesCache[c]) : (a._uniqueValuesCache[c] = [a.getValue(c)], a._uniqueValuesCache[c]);
    },
    renderValue: (c) => {
      var u;
      return (u = a.getValue(c)) != null ? u : e.options.renderFallbackValue;
    },
    subRows: [],
    getLeafRows: () => KN(a.subRows, (c) => c.subRows),
    getParentRow: () => a.parentId ? e.getRow(a.parentId, !0) : void 0,
    getParentRows: () => {
      let c = [], u = a;
      for (; ; ) {
        const f = u.getParentRow();
        if (!f) break;
        c.push(f), u = f;
      }
      return c.reverse();
    },
    getAllCells: Q(() => [e.getAllLeafColumns()], (c) => c.map((u) => XN(e, a, u, u.id)), Z(e.options, "debugRows")),
    _getAllCellsByColumnId: Q(() => [a.getAllCells()], (c) => c.reduce((u, f) => (u[f.column.id] = f, u), {}), Z(e.options, "debugRows"))
  };
  for (let c = 0; c < e._features.length; c++) {
    const u = e._features[c];
    u == null || u.createRow == null || u.createRow(a, e);
  }
  return a;
}, QN = {
  createColumn: (e, t) => {
    e._getFacetedRowModel = t.options.getFacetedRowModel && t.options.getFacetedRowModel(t, e.id), e.getFacetedRowModel = () => e._getFacetedRowModel ? e._getFacetedRowModel() : t.getPreFilteredRowModel(), e._getFacetedUniqueValues = t.options.getFacetedUniqueValues && t.options.getFacetedUniqueValues(t, e.id), e.getFacetedUniqueValues = () => e._getFacetedUniqueValues ? e._getFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getFacetedMinMaxValues = t.options.getFacetedMinMaxValues && t.options.getFacetedMinMaxValues(t, e.id), e.getFacetedMinMaxValues = () => {
      if (e._getFacetedMinMaxValues)
        return e._getFacetedMinMaxValues();
    };
  }
}, vS = (e, t, n) => {
  var r, o;
  const s = n == null || (r = n.toString()) == null ? void 0 : r.toLowerCase();
  return !!(!((o = e.getValue(t)) == null || (o = o.toString()) == null || (o = o.toLowerCase()) == null) && o.includes(s));
};
vS.autoRemove = (e) => qt(e);
const xS = (e, t, n) => {
  var r;
  return !!(!((r = e.getValue(t)) == null || (r = r.toString()) == null) && r.includes(n));
};
xS.autoRemove = (e) => qt(e);
const yS = (e, t, n) => {
  var r;
  return ((r = e.getValue(t)) == null || (r = r.toString()) == null ? void 0 : r.toLowerCase()) === (n == null ? void 0 : n.toLowerCase());
};
yS.autoRemove = (e) => qt(e);
const wS = (e, t, n) => {
  var r;
  return (r = e.getValue(t)) == null ? void 0 : r.includes(n);
};
wS.autoRemove = (e) => qt(e);
const SS = (e, t, n) => !n.some((r) => {
  var o;
  return !((o = e.getValue(t)) != null && o.includes(r));
});
SS.autoRemove = (e) => qt(e) || !(e != null && e.length);
const jS = (e, t, n) => n.some((r) => {
  var o;
  return (o = e.getValue(t)) == null ? void 0 : o.includes(r);
});
jS.autoRemove = (e) => qt(e) || !(e != null && e.length);
const bS = (e, t, n) => e.getValue(t) === n;
bS.autoRemove = (e) => qt(e);
const CS = (e, t, n) => e.getValue(t) == n;
CS.autoRemove = (e) => qt(e);
const Zp = (e, t, n) => {
  let [r, o] = n;
  const s = e.getValue(t);
  return s >= r && s <= o;
};
Zp.resolveFilterValue = (e) => {
  let [t, n] = e, r = typeof t != "number" ? parseFloat(t) : t, o = typeof n != "number" ? parseFloat(n) : n, s = t === null || Number.isNaN(r) ? -1 / 0 : r, l = n === null || Number.isNaN(o) ? 1 / 0 : o;
  if (s > l) {
    const a = s;
    s = l, l = a;
  }
  return [s, l];
};
Zp.autoRemove = (e) => qt(e) || qt(e[0]) && qt(e[1]);
const Sn = {
  includesString: vS,
  includesStringSensitive: xS,
  equalsString: yS,
  arrIncludes: wS,
  arrIncludesAll: SS,
  arrIncludesSome: jS,
  equals: bS,
  weakEquals: CS,
  inNumberRange: Zp
};
function qt(e) {
  return e == null || e === "";
}
const ZN = {
  getDefaultColumnDef: () => ({
    filterFn: "auto"
  }),
  getInitialState: (e) => ({
    columnFilters: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnFiltersChange: bt("columnFilters", e),
    filterFromLeafRows: !1,
    maxLeafRowFilterDepth: 100
  }),
  createColumn: (e, t) => {
    e.getAutoFilterFn = () => {
      const n = t.getCoreRowModel().flatRows[0], r = n == null ? void 0 : n.getValue(e.id);
      return typeof r == "string" ? Sn.includesString : typeof r == "number" ? Sn.inNumberRange : typeof r == "boolean" || r !== null && typeof r == "object" ? Sn.equals : Array.isArray(r) ? Sn.arrIncludes : Sn.weakEquals;
    }, e.getFilterFn = () => {
      var n, r;
      return sc(e.columnDef.filterFn) ? e.columnDef.filterFn : e.columnDef.filterFn === "auto" ? e.getAutoFilterFn() : (
        // @ts-ignore
        (n = (r = t.options.filterFns) == null ? void 0 : r[e.columnDef.filterFn]) != null ? n : Sn[e.columnDef.filterFn]
      );
    }, e.getCanFilter = () => {
      var n, r, o;
      return ((n = e.columnDef.enableColumnFilter) != null ? n : !0) && ((r = t.options.enableColumnFilters) != null ? r : !0) && ((o = t.options.enableFilters) != null ? o : !0) && !!e.accessorFn;
    }, e.getIsFiltered = () => e.getFilterIndex() > -1, e.getFilterValue = () => {
      var n;
      return (n = t.getState().columnFilters) == null || (n = n.find((r) => r.id === e.id)) == null ? void 0 : n.value;
    }, e.getFilterIndex = () => {
      var n, r;
      return (n = (r = t.getState().columnFilters) == null ? void 0 : r.findIndex((o) => o.id === e.id)) != null ? n : -1;
    }, e.setFilterValue = (n) => {
      t.setColumnFilters((r) => {
        const o = e.getFilterFn(), s = r == null ? void 0 : r.find((f) => f.id === e.id), l = tr(n, s ? s.value : void 0);
        if (cg(o, l, e)) {
          var a;
          return (a = r == null ? void 0 : r.filter((f) => f.id !== e.id)) != null ? a : [];
        }
        const c = {
          id: e.id,
          value: l
        };
        if (s) {
          var u;
          return (u = r == null ? void 0 : r.map((f) => f.id === e.id ? c : f)) != null ? u : [];
        }
        return r != null && r.length ? [...r, c] : [c];
      });
    };
  },
  createRow: (e, t) => {
    e.columnFilters = {}, e.columnFiltersMeta = {};
  },
  createTable: (e) => {
    e.setColumnFilters = (t) => {
      const n = e.getAllLeafColumns(), r = (o) => {
        var s;
        return (s = tr(t, o)) == null ? void 0 : s.filter((l) => {
          const a = n.find((c) => c.id === l.id);
          if (a) {
            const c = a.getFilterFn();
            if (cg(c, l.value, a))
              return !1;
          }
          return !0;
        });
      };
      e.options.onColumnFiltersChange == null || e.options.onColumnFiltersChange(r);
    }, e.resetColumnFilters = (t) => {
      var n, r;
      e.setColumnFilters(t ? [] : (n = (r = e.initialState) == null ? void 0 : r.columnFilters) != null ? n : []);
    }, e.getPreFilteredRowModel = () => e.getCoreRowModel(), e.getFilteredRowModel = () => (!e._getFilteredRowModel && e.options.getFilteredRowModel && (e._getFilteredRowModel = e.options.getFilteredRowModel(e)), e.options.manualFiltering || !e._getFilteredRowModel ? e.getPreFilteredRowModel() : e._getFilteredRowModel());
  }
};
function cg(e, t, n) {
  return (e && e.autoRemove ? e.autoRemove(t, n) : !1) || typeof t > "u" || typeof t == "string" && !t;
}
const JN = (e, t, n) => n.reduce((r, o) => {
  const s = o.getValue(e);
  return r + (typeof s == "number" ? s : 0);
}, 0), e1 = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r > s || r === void 0 && s >= s) && (r = s);
  }), r;
}, t1 = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r < s || r === void 0 && s >= s) && (r = s);
  }), r;
}, n1 = (e, t, n) => {
  let r, o;
  return n.forEach((s) => {
    const l = s.getValue(e);
    l != null && (r === void 0 ? l >= l && (r = o = l) : (r > l && (r = l), o < l && (o = l)));
  }), [r, o];
}, r1 = (e, t) => {
  let n = 0, r = 0;
  if (t.forEach((o) => {
    let s = o.getValue(e);
    s != null && (s = +s) >= s && (++n, r += s);
  }), n) return r / n;
}, o1 = (e, t) => {
  if (!t.length)
    return;
  const n = t.map((s) => s.getValue(e));
  if (!GN(n))
    return;
  if (n.length === 1)
    return n[0];
  const r = Math.floor(n.length / 2), o = n.sort((s, l) => s - l);
  return n.length % 2 !== 0 ? o[r] : (o[r - 1] + o[r]) / 2;
}, i1 = (e, t) => Array.from(new Set(t.map((n) => n.getValue(e))).values()), s1 = (e, t) => new Set(t.map((n) => n.getValue(e))).size, l1 = (e, t) => t.length, lu = {
  sum: JN,
  min: e1,
  max: t1,
  extent: n1,
  mean: r1,
  median: o1,
  unique: i1,
  uniqueCount: s1,
  count: l1
}, a1 = {
  getDefaultColumnDef: () => ({
    aggregatedCell: (e) => {
      var t, n;
      return (t = (n = e.getValue()) == null || n.toString == null ? void 0 : n.toString()) != null ? t : null;
    },
    aggregationFn: "auto"
  }),
  getInitialState: (e) => ({
    grouping: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onGroupingChange: bt("grouping", e),
    groupedColumnMode: "reorder"
  }),
  createColumn: (e, t) => {
    e.toggleGrouping = () => {
      t.setGrouping((n) => n != null && n.includes(e.id) ? n.filter((r) => r !== e.id) : [...n ?? [], e.id]);
    }, e.getCanGroup = () => {
      var n, r;
      return ((n = e.columnDef.enableGrouping) != null ? n : !0) && ((r = t.options.enableGrouping) != null ? r : !0) && (!!e.accessorFn || !!e.columnDef.getGroupingValue);
    }, e.getIsGrouped = () => {
      var n;
      return (n = t.getState().grouping) == null ? void 0 : n.includes(e.id);
    }, e.getGroupedIndex = () => {
      var n;
      return (n = t.getState().grouping) == null ? void 0 : n.indexOf(e.id);
    }, e.getToggleGroupingHandler = () => {
      const n = e.getCanGroup();
      return () => {
        n && e.toggleGrouping();
      };
    }, e.getAutoAggregationFn = () => {
      const n = t.getCoreRowModel().flatRows[0], r = n == null ? void 0 : n.getValue(e.id);
      if (typeof r == "number")
        return lu.sum;
      if (Object.prototype.toString.call(r) === "[object Date]")
        return lu.extent;
    }, e.getAggregationFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return sc(e.columnDef.aggregationFn) ? e.columnDef.aggregationFn : e.columnDef.aggregationFn === "auto" ? e.getAutoAggregationFn() : (n = (r = t.options.aggregationFns) == null ? void 0 : r[e.columnDef.aggregationFn]) != null ? n : lu[e.columnDef.aggregationFn];
    };
  },
  createTable: (e) => {
    e.setGrouping = (t) => e.options.onGroupingChange == null ? void 0 : e.options.onGroupingChange(t), e.resetGrouping = (t) => {
      var n, r;
      e.setGrouping(t ? [] : (n = (r = e.initialState) == null ? void 0 : r.grouping) != null ? n : []);
    }, e.getPreGroupedRowModel = () => e.getFilteredRowModel(), e.getGroupedRowModel = () => (!e._getGroupedRowModel && e.options.getGroupedRowModel && (e._getGroupedRowModel = e.options.getGroupedRowModel(e)), e.options.manualGrouping || !e._getGroupedRowModel ? e.getPreGroupedRowModel() : e._getGroupedRowModel());
  },
  createRow: (e, t) => {
    e.getIsGrouped = () => !!e.groupingColumnId, e.getGroupingValue = (n) => {
      if (e._groupingValuesCache.hasOwnProperty(n))
        return e._groupingValuesCache[n];
      const r = t.getColumn(n);
      return r != null && r.columnDef.getGroupingValue ? (e._groupingValuesCache[n] = r.columnDef.getGroupingValue(e.original), e._groupingValuesCache[n]) : e.getValue(n);
    }, e._groupingValuesCache = {};
  },
  createCell: (e, t, n, r) => {
    e.getIsGrouped = () => t.getIsGrouped() && t.id === n.groupingColumnId, e.getIsPlaceholder = () => !e.getIsGrouped() && t.getIsGrouped(), e.getIsAggregated = () => {
      var o;
      return !e.getIsGrouped() && !e.getIsPlaceholder() && !!((o = n.subRows) != null && o.length);
    };
  }
};
function c1(e, t, n) {
  if (!(t != null && t.length) || !n)
    return e;
  const r = e.filter((s) => !t.includes(s.id));
  return n === "remove" ? r : [...t.map((s) => e.find((l) => l.id === s)).filter(Boolean), ...r];
}
const u1 = {
  getInitialState: (e) => ({
    columnOrder: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnOrderChange: bt("columnOrder", e)
  }),
  createColumn: (e, t) => {
    e.getIndex = Q((n) => [Vi(t, n)], (n) => n.findIndex((r) => r.id === e.id), Z(t.options, "debugColumns")), e.getIsFirstColumn = (n) => {
      var r;
      return ((r = Vi(t, n)[0]) == null ? void 0 : r.id) === e.id;
    }, e.getIsLastColumn = (n) => {
      var r;
      const o = Vi(t, n);
      return ((r = o[o.length - 1]) == null ? void 0 : r.id) === e.id;
    };
  },
  createTable: (e) => {
    e.setColumnOrder = (t) => e.options.onColumnOrderChange == null ? void 0 : e.options.onColumnOrderChange(t), e.resetColumnOrder = (t) => {
      var n;
      e.setColumnOrder(t ? [] : (n = e.initialState.columnOrder) != null ? n : []);
    }, e._getOrderColumnsFn = Q(() => [e.getState().columnOrder, e.getState().grouping, e.options.groupedColumnMode], (t, n, r) => (o) => {
      let s = [];
      if (!(t != null && t.length))
        s = o;
      else {
        const l = [...t], a = [...o];
        for (; a.length && l.length; ) {
          const c = l.shift(), u = a.findIndex((f) => f.id === c);
          u > -1 && s.push(a.splice(u, 1)[0]);
        }
        s = [...s, ...a];
      }
      return c1(s, n, r);
    }, Z(e.options, "debugTable"));
  }
}, au = () => ({
  left: [],
  right: []
}), d1 = {
  getInitialState: (e) => ({
    columnPinning: au(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnPinningChange: bt("columnPinning", e)
  }),
  createColumn: (e, t) => {
    e.pin = (n) => {
      const r = e.getLeafColumns().map((o) => o.id).filter(Boolean);
      t.setColumnPinning((o) => {
        var s, l;
        if (n === "right") {
          var a, c;
          return {
            left: ((a = o == null ? void 0 : o.left) != null ? a : []).filter((d) => !(r != null && r.includes(d))),
            right: [...((c = o == null ? void 0 : o.right) != null ? c : []).filter((d) => !(r != null && r.includes(d))), ...r]
          };
        }
        if (n === "left") {
          var u, f;
          return {
            left: [...((u = o == null ? void 0 : o.left) != null ? u : []).filter((d) => !(r != null && r.includes(d))), ...r],
            right: ((f = o == null ? void 0 : o.right) != null ? f : []).filter((d) => !(r != null && r.includes(d)))
          };
        }
        return {
          left: ((s = o == null ? void 0 : o.left) != null ? s : []).filter((d) => !(r != null && r.includes(d))),
          right: ((l = o == null ? void 0 : o.right) != null ? l : []).filter((d) => !(r != null && r.includes(d)))
        };
      });
    }, e.getCanPin = () => e.getLeafColumns().some((r) => {
      var o, s, l;
      return ((o = r.columnDef.enablePinning) != null ? o : !0) && ((s = (l = t.options.enableColumnPinning) != null ? l : t.options.enablePinning) != null ? s : !0);
    }), e.getIsPinned = () => {
      const n = e.getLeafColumns().map((a) => a.id), {
        left: r,
        right: o
      } = t.getState().columnPinning, s = n.some((a) => r == null ? void 0 : r.includes(a)), l = n.some((a) => o == null ? void 0 : o.includes(a));
      return s ? "left" : l ? "right" : !1;
    }, e.getPinnedIndex = () => {
      var n, r;
      const o = e.getIsPinned();
      return o ? (n = (r = t.getState().columnPinning) == null || (r = r[o]) == null ? void 0 : r.indexOf(e.id)) != null ? n : -1 : 0;
    };
  },
  createRow: (e, t) => {
    e.getCenterVisibleCells = Q(() => [e._getAllVisibleCells(), t.getState().columnPinning.left, t.getState().columnPinning.right], (n, r, o) => {
      const s = [...r ?? [], ...o ?? []];
      return n.filter((l) => !s.includes(l.column.id));
    }, Z(t.options, "debugRows")), e.getLeftVisibleCells = Q(() => [e._getAllVisibleCells(), t.getState().columnPinning.left], (n, r) => (r ?? []).map((s) => n.find((l) => l.column.id === s)).filter(Boolean).map((s) => ({
      ...s,
      position: "left"
    })), Z(t.options, "debugRows")), e.getRightVisibleCells = Q(() => [e._getAllVisibleCells(), t.getState().columnPinning.right], (n, r) => (r ?? []).map((s) => n.find((l) => l.column.id === s)).filter(Boolean).map((s) => ({
      ...s,
      position: "right"
    })), Z(t.options, "debugRows"));
  },
  createTable: (e) => {
    e.setColumnPinning = (t) => e.options.onColumnPinningChange == null ? void 0 : e.options.onColumnPinningChange(t), e.resetColumnPinning = (t) => {
      var n, r;
      return e.setColumnPinning(t ? au() : (n = (r = e.initialState) == null ? void 0 : r.columnPinning) != null ? n : au());
    }, e.getIsSomeColumnsPinned = (t) => {
      var n;
      const r = e.getState().columnPinning;
      if (!t) {
        var o, s;
        return !!((o = r.left) != null && o.length || (s = r.right) != null && s.length);
      }
      return !!((n = r[t]) != null && n.length);
    }, e.getLeftLeafColumns = Q(() => [e.getAllLeafColumns(), e.getState().columnPinning.left], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), Z(e.options, "debugColumns")), e.getRightLeafColumns = Q(() => [e.getAllLeafColumns(), e.getState().columnPinning.right], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), Z(e.options, "debugColumns")), e.getCenterLeafColumns = Q(() => [e.getAllLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r) => {
      const o = [...n ?? [], ...r ?? []];
      return t.filter((s) => !o.includes(s.id));
    }, Z(e.options, "debugColumns"));
  }
};
function f1(e) {
  return e || (typeof document < "u" ? document : null);
}
const al = {
  size: 150,
  minSize: 20,
  maxSize: Number.MAX_SAFE_INTEGER
}, cu = () => ({
  startOffset: null,
  startSize: null,
  deltaOffset: null,
  deltaPercentage: null,
  isResizingColumn: !1,
  columnSizingStart: []
}), p1 = {
  getDefaultColumnDef: () => al,
  getInitialState: (e) => ({
    columnSizing: {},
    columnSizingInfo: cu(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    columnResizeMode: "onEnd",
    columnResizeDirection: "ltr",
    onColumnSizingChange: bt("columnSizing", e),
    onColumnSizingInfoChange: bt("columnSizingInfo", e)
  }),
  createColumn: (e, t) => {
    e.getSize = () => {
      var n, r, o;
      const s = t.getState().columnSizing[e.id];
      return Math.min(Math.max((n = e.columnDef.minSize) != null ? n : al.minSize, (r = s ?? e.columnDef.size) != null ? r : al.size), (o = e.columnDef.maxSize) != null ? o : al.maxSize);
    }, e.getStart = Q((n) => [n, Vi(t, n), t.getState().columnSizing], (n, r) => r.slice(0, e.getIndex(n)).reduce((o, s) => o + s.getSize(), 0), Z(t.options, "debugColumns")), e.getAfter = Q((n) => [n, Vi(t, n), t.getState().columnSizing], (n, r) => r.slice(e.getIndex(n) + 1).reduce((o, s) => o + s.getSize(), 0), Z(t.options, "debugColumns")), e.resetSize = () => {
      t.setColumnSizing((n) => {
        let {
          [e.id]: r,
          ...o
        } = n;
        return o;
      });
    }, e.getCanResize = () => {
      var n, r;
      return ((n = e.columnDef.enableResizing) != null ? n : !0) && ((r = t.options.enableColumnResizing) != null ? r : !0);
    }, e.getIsResizing = () => t.getState().columnSizingInfo.isResizingColumn === e.id;
  },
  createHeader: (e, t) => {
    e.getSize = () => {
      let n = 0;
      const r = (o) => {
        if (o.subHeaders.length)
          o.subHeaders.forEach(r);
        else {
          var s;
          n += (s = o.column.getSize()) != null ? s : 0;
        }
      };
      return r(e), n;
    }, e.getStart = () => {
      if (e.index > 0) {
        const n = e.headerGroup.headers[e.index - 1];
        return n.getStart() + n.getSize();
      }
      return 0;
    }, e.getResizeHandler = (n) => {
      const r = t.getColumn(e.column.id), o = r == null ? void 0 : r.getCanResize();
      return (s) => {
        if (!r || !o || (s.persist == null || s.persist(), uu(s) && s.touches && s.touches.length > 1))
          return;
        const l = e.getSize(), a = e ? e.getLeafHeaders().map((v) => [v.column.id, v.column.getSize()]) : [[r.id, r.getSize()]], c = uu(s) ? Math.round(s.touches[0].clientX) : s.clientX, u = {}, f = (v, g) => {
          typeof g == "number" && (t.setColumnSizingInfo((y) => {
            var b, C;
            const E = t.options.columnResizeDirection === "rtl" ? -1 : 1, k = (g - ((b = y == null ? void 0 : y.startOffset) != null ? b : 0)) * E, S = Math.max(k / ((C = y == null ? void 0 : y.startSize) != null ? C : 0), -0.999999);
            return y.columnSizingStart.forEach((M) => {
              let [N, D] = M;
              u[N] = Math.round(Math.max(D + D * S, 0) * 100) / 100;
            }), {
              ...y,
              deltaOffset: k,
              deltaPercentage: S
            };
          }), (t.options.columnResizeMode === "onChange" || v === "end") && t.setColumnSizing((y) => ({
            ...y,
            ...u
          })));
        }, d = (v) => f("move", v), m = (v) => {
          f("end", v), t.setColumnSizingInfo((g) => ({
            ...g,
            isResizingColumn: !1,
            startOffset: null,
            startSize: null,
            deltaOffset: null,
            deltaPercentage: null,
            columnSizingStart: []
          }));
        }, p = f1(n), x = {
          moveHandler: (v) => d(v.clientX),
          upHandler: (v) => {
            p == null || p.removeEventListener("mousemove", x.moveHandler), p == null || p.removeEventListener("mouseup", x.upHandler), m(v.clientX);
          }
        }, w = {
          moveHandler: (v) => (v.cancelable && (v.preventDefault(), v.stopPropagation()), d(v.touches[0].clientX), !1),
          upHandler: (v) => {
            var g;
            p == null || p.removeEventListener("touchmove", w.moveHandler), p == null || p.removeEventListener("touchend", w.upHandler), v.cancelable && (v.preventDefault(), v.stopPropagation()), m((g = v.touches[0]) == null ? void 0 : g.clientX);
          }
        }, j = h1() ? {
          passive: !1
        } : !1;
        uu(s) ? (p == null || p.addEventListener("touchmove", w.moveHandler, j), p == null || p.addEventListener("touchend", w.upHandler, j)) : (p == null || p.addEventListener("mousemove", x.moveHandler, j), p == null || p.addEventListener("mouseup", x.upHandler, j)), t.setColumnSizingInfo((v) => ({
          ...v,
          startOffset: c,
          startSize: l,
          deltaOffset: 0,
          deltaPercentage: 0,
          columnSizingStart: a,
          isResizingColumn: r.id
        }));
      };
    };
  },
  createTable: (e) => {
    e.setColumnSizing = (t) => e.options.onColumnSizingChange == null ? void 0 : e.options.onColumnSizingChange(t), e.setColumnSizingInfo = (t) => e.options.onColumnSizingInfoChange == null ? void 0 : e.options.onColumnSizingInfoChange(t), e.resetColumnSizing = (t) => {
      var n;
      e.setColumnSizing(t ? {} : (n = e.initialState.columnSizing) != null ? n : {});
    }, e.resetHeaderSizeInfo = (t) => {
      var n;
      e.setColumnSizingInfo(t ? cu() : (n = e.initialState.columnSizingInfo) != null ? n : cu());
    }, e.getTotalSize = () => {
      var t, n;
      return (t = (n = e.getHeaderGroups()[0]) == null ? void 0 : n.headers.reduce((r, o) => r + o.getSize(), 0)) != null ? t : 0;
    }, e.getLeftTotalSize = () => {
      var t, n;
      return (t = (n = e.getLeftHeaderGroups()[0]) == null ? void 0 : n.headers.reduce((r, o) => r + o.getSize(), 0)) != null ? t : 0;
    }, e.getCenterTotalSize = () => {
      var t, n;
      return (t = (n = e.getCenterHeaderGroups()[0]) == null ? void 0 : n.headers.reduce((r, o) => r + o.getSize(), 0)) != null ? t : 0;
    }, e.getRightTotalSize = () => {
      var t, n;
      return (t = (n = e.getRightHeaderGroups()[0]) == null ? void 0 : n.headers.reduce((r, o) => r + o.getSize(), 0)) != null ? t : 0;
    };
  }
};
let cl = null;
function h1() {
  if (typeof cl == "boolean") return cl;
  let e = !1;
  try {
    const t = {
      get passive() {
        return e = !0, !1;
      }
    }, n = () => {
    };
    window.addEventListener("test", n, t), window.removeEventListener("test", n);
  } catch {
    e = !1;
  }
  return cl = e, cl;
}
function uu(e) {
  return e.type === "touchstart";
}
const m1 = {
  getInitialState: (e) => ({
    columnVisibility: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnVisibilityChange: bt("columnVisibility", e)
  }),
  createColumn: (e, t) => {
    e.toggleVisibility = (n) => {
      e.getCanHide() && t.setColumnVisibility((r) => ({
        ...r,
        [e.id]: n ?? !e.getIsVisible()
      }));
    }, e.getIsVisible = () => {
      var n, r;
      const o = e.columns;
      return (n = o.length ? o.some((s) => s.getIsVisible()) : (r = t.getState().columnVisibility) == null ? void 0 : r[e.id]) != null ? n : !0;
    }, e.getCanHide = () => {
      var n, r;
      return ((n = e.columnDef.enableHiding) != null ? n : !0) && ((r = t.options.enableHiding) != null ? r : !0);
    }, e.getToggleVisibilityHandler = () => (n) => {
      e.toggleVisibility == null || e.toggleVisibility(n.target.checked);
    };
  },
  createRow: (e, t) => {
    e._getAllVisibleCells = Q(() => [e.getAllCells(), t.getState().columnVisibility], (n) => n.filter((r) => r.column.getIsVisible()), Z(t.options, "debugRows")), e.getVisibleCells = Q(() => [e.getLeftVisibleCells(), e.getCenterVisibleCells(), e.getRightVisibleCells()], (n, r, o) => [...n, ...r, ...o], Z(t.options, "debugRows"));
  },
  createTable: (e) => {
    const t = (n, r) => Q(() => [r(), r().filter((o) => o.getIsVisible()).map((o) => o.id).join("_")], (o) => o.filter((s) => s.getIsVisible == null ? void 0 : s.getIsVisible()), Z(e.options, "debugColumns"));
    e.getVisibleFlatColumns = t("getVisibleFlatColumns", () => e.getAllFlatColumns()), e.getVisibleLeafColumns = t("getVisibleLeafColumns", () => e.getAllLeafColumns()), e.getLeftVisibleLeafColumns = t("getLeftVisibleLeafColumns", () => e.getLeftLeafColumns()), e.getRightVisibleLeafColumns = t("getRightVisibleLeafColumns", () => e.getRightLeafColumns()), e.getCenterVisibleLeafColumns = t("getCenterVisibleLeafColumns", () => e.getCenterLeafColumns()), e.setColumnVisibility = (n) => e.options.onColumnVisibilityChange == null ? void 0 : e.options.onColumnVisibilityChange(n), e.resetColumnVisibility = (n) => {
      var r;
      e.setColumnVisibility(n ? {} : (r = e.initialState.columnVisibility) != null ? r : {});
    }, e.toggleAllColumnsVisible = (n) => {
      var r;
      n = (r = n) != null ? r : !e.getIsAllColumnsVisible(), e.setColumnVisibility(e.getAllLeafColumns().reduce((o, s) => ({
        ...o,
        [s.id]: n || !(s.getCanHide != null && s.getCanHide())
      }), {}));
    }, e.getIsAllColumnsVisible = () => !e.getAllLeafColumns().some((n) => !(n.getIsVisible != null && n.getIsVisible())), e.getIsSomeColumnsVisible = () => e.getAllLeafColumns().some((n) => n.getIsVisible == null ? void 0 : n.getIsVisible()), e.getToggleAllColumnsVisibilityHandler = () => (n) => {
      var r;
      e.toggleAllColumnsVisible((r = n.target) == null ? void 0 : r.checked);
    };
  }
};
function Vi(e, t) {
  return t ? t === "center" ? e.getCenterVisibleLeafColumns() : t === "left" ? e.getLeftVisibleLeafColumns() : e.getRightVisibleLeafColumns() : e.getVisibleLeafColumns();
}
const g1 = {
  createTable: (e) => {
    e._getGlobalFacetedRowModel = e.options.getFacetedRowModel && e.options.getFacetedRowModel(e, "__global__"), e.getGlobalFacetedRowModel = () => e.options.manualFiltering || !e._getGlobalFacetedRowModel ? e.getPreFilteredRowModel() : e._getGlobalFacetedRowModel(), e._getGlobalFacetedUniqueValues = e.options.getFacetedUniqueValues && e.options.getFacetedUniqueValues(e, "__global__"), e.getGlobalFacetedUniqueValues = () => e._getGlobalFacetedUniqueValues ? e._getGlobalFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getGlobalFacetedMinMaxValues = e.options.getFacetedMinMaxValues && e.options.getFacetedMinMaxValues(e, "__global__"), e.getGlobalFacetedMinMaxValues = () => {
      if (e._getGlobalFacetedMinMaxValues)
        return e._getGlobalFacetedMinMaxValues();
    };
  }
}, v1 = {
  getInitialState: (e) => ({
    globalFilter: void 0,
    ...e
  }),
  getDefaultOptions: (e) => ({
    onGlobalFilterChange: bt("globalFilter", e),
    globalFilterFn: "auto",
    getColumnCanGlobalFilter: (t) => {
      var n;
      const r = (n = e.getCoreRowModel().flatRows[0]) == null || (n = n._getAllCellsByColumnId()[t.id]) == null ? void 0 : n.getValue();
      return typeof r == "string" || typeof r == "number";
    }
  }),
  createColumn: (e, t) => {
    e.getCanGlobalFilter = () => {
      var n, r, o, s;
      return ((n = e.columnDef.enableGlobalFilter) != null ? n : !0) && ((r = t.options.enableGlobalFilter) != null ? r : !0) && ((o = t.options.enableFilters) != null ? o : !0) && ((s = t.options.getColumnCanGlobalFilter == null ? void 0 : t.options.getColumnCanGlobalFilter(e)) != null ? s : !0) && !!e.accessorFn;
    };
  },
  createTable: (e) => {
    e.getGlobalAutoFilterFn = () => Sn.includesString, e.getGlobalFilterFn = () => {
      var t, n;
      const {
        globalFilterFn: r
      } = e.options;
      return sc(r) ? r : r === "auto" ? e.getGlobalAutoFilterFn() : (t = (n = e.options.filterFns) == null ? void 0 : n[r]) != null ? t : Sn[r];
    }, e.setGlobalFilter = (t) => {
      e.options.onGlobalFilterChange == null || e.options.onGlobalFilterChange(t);
    }, e.resetGlobalFilter = (t) => {
      e.setGlobalFilter(t ? void 0 : e.initialState.globalFilter);
    };
  }
}, x1 = {
  getInitialState: (e) => ({
    expanded: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onExpandedChange: bt("expanded", e),
    paginateExpandedRows: !0
  }),
  createTable: (e) => {
    let t = !1, n = !1;
    e._autoResetExpanded = () => {
      var r, o;
      if (!t) {
        e._queue(() => {
          t = !0;
        });
        return;
      }
      if ((r = (o = e.options.autoResetAll) != null ? o : e.options.autoResetExpanded) != null ? r : !e.options.manualExpanding) {
        if (n) return;
        n = !0, e._queue(() => {
          e.resetExpanded(), n = !1;
        });
      }
    }, e.setExpanded = (r) => e.options.onExpandedChange == null ? void 0 : e.options.onExpandedChange(r), e.toggleAllRowsExpanded = (r) => {
      r ?? !e.getIsAllRowsExpanded() ? e.setExpanded(!0) : e.setExpanded({});
    }, e.resetExpanded = (r) => {
      var o, s;
      e.setExpanded(r ? {} : (o = (s = e.initialState) == null ? void 0 : s.expanded) != null ? o : {});
    }, e.getCanSomeRowsExpand = () => e.getPrePaginationRowModel().flatRows.some((r) => r.getCanExpand()), e.getToggleAllRowsExpandedHandler = () => (r) => {
      r.persist == null || r.persist(), e.toggleAllRowsExpanded();
    }, e.getIsSomeRowsExpanded = () => {
      const r = e.getState().expanded;
      return r === !0 || Object.values(r).some(Boolean);
    }, e.getIsAllRowsExpanded = () => {
      const r = e.getState().expanded;
      return typeof r == "boolean" ? r === !0 : !(!Object.keys(r).length || e.getRowModel().flatRows.some((o) => !o.getIsExpanded()));
    }, e.getExpandedDepth = () => {
      let r = 0;
      return (e.getState().expanded === !0 ? Object.keys(e.getRowModel().rowsById) : Object.keys(e.getState().expanded)).forEach((s) => {
        const l = s.split(".");
        r = Math.max(r, l.length);
      }), r;
    }, e.getPreExpandedRowModel = () => e.getSortedRowModel(), e.getExpandedRowModel = () => (!e._getExpandedRowModel && e.options.getExpandedRowModel && (e._getExpandedRowModel = e.options.getExpandedRowModel(e)), e.options.manualExpanding || !e._getExpandedRowModel ? e.getPreExpandedRowModel() : e._getExpandedRowModel());
  },
  createRow: (e, t) => {
    e.toggleExpanded = (n) => {
      t.setExpanded((r) => {
        var o;
        const s = r === !0 ? !0 : !!(r != null && r[e.id]);
        let l = {};
        if (r === !0 ? Object.keys(t.getRowModel().rowsById).forEach((a) => {
          l[a] = !0;
        }) : l = r, n = (o = n) != null ? o : !s, !s && n)
          return {
            ...l,
            [e.id]: !0
          };
        if (s && !n) {
          const {
            [e.id]: a,
            ...c
          } = l;
          return c;
        }
        return r;
      });
    }, e.getIsExpanded = () => {
      var n;
      const r = t.getState().expanded;
      return !!((n = t.options.getIsRowExpanded == null ? void 0 : t.options.getIsRowExpanded(e)) != null ? n : r === !0 || r != null && r[e.id]);
    }, e.getCanExpand = () => {
      var n, r, o;
      return (n = t.options.getRowCanExpand == null ? void 0 : t.options.getRowCanExpand(e)) != null ? n : ((r = t.options.enableExpanding) != null ? r : !0) && !!((o = e.subRows) != null && o.length);
    }, e.getIsAllParentsExpanded = () => {
      let n = !0, r = e;
      for (; n && r.parentId; )
        r = t.getRow(r.parentId, !0), n = r.getIsExpanded();
      return n;
    }, e.getToggleExpandedHandler = () => {
      const n = e.getCanExpand();
      return () => {
        n && e.toggleExpanded();
      };
    };
  }
}, qd = 0, Qd = 10, du = () => ({
  pageIndex: qd,
  pageSize: Qd
}), y1 = {
  getInitialState: (e) => ({
    ...e,
    pagination: {
      ...du(),
      ...e == null ? void 0 : e.pagination
    }
  }),
  getDefaultOptions: (e) => ({
    onPaginationChange: bt("pagination", e)
  }),
  createTable: (e) => {
    let t = !1, n = !1;
    e._autoResetPageIndex = () => {
      var r, o;
      if (!t) {
        e._queue(() => {
          t = !0;
        });
        return;
      }
      if ((r = (o = e.options.autoResetAll) != null ? o : e.options.autoResetPageIndex) != null ? r : !e.options.manualPagination) {
        if (n) return;
        n = !0, e._queue(() => {
          e.resetPageIndex(), n = !1;
        });
      }
    }, e.setPagination = (r) => {
      const o = (s) => tr(r, s);
      return e.options.onPaginationChange == null ? void 0 : e.options.onPaginationChange(o);
    }, e.resetPagination = (r) => {
      var o;
      e.setPagination(r ? du() : (o = e.initialState.pagination) != null ? o : du());
    }, e.setPageIndex = (r) => {
      e.setPagination((o) => {
        let s = tr(r, o.pageIndex);
        const l = typeof e.options.pageCount > "u" || e.options.pageCount === -1 ? Number.MAX_SAFE_INTEGER : e.options.pageCount - 1;
        return s = Math.max(0, Math.min(s, l)), {
          ...o,
          pageIndex: s
        };
      });
    }, e.resetPageIndex = (r) => {
      var o, s;
      e.setPageIndex(r ? qd : (o = (s = e.initialState) == null || (s = s.pagination) == null ? void 0 : s.pageIndex) != null ? o : qd);
    }, e.resetPageSize = (r) => {
      var o, s;
      e.setPageSize(r ? Qd : (o = (s = e.initialState) == null || (s = s.pagination) == null ? void 0 : s.pageSize) != null ? o : Qd);
    }, e.setPageSize = (r) => {
      e.setPagination((o) => {
        const s = Math.max(1, tr(r, o.pageSize)), l = o.pageSize * o.pageIndex, a = Math.floor(l / s);
        return {
          ...o,
          pageIndex: a,
          pageSize: s
        };
      });
    }, e.setPageCount = (r) => e.setPagination((o) => {
      var s;
      let l = tr(r, (s = e.options.pageCount) != null ? s : -1);
      return typeof l == "number" && (l = Math.max(-1, l)), {
        ...o,
        pageCount: l
      };
    }), e.getPageOptions = Q(() => [e.getPageCount()], (r) => {
      let o = [];
      return r && r > 0 && (o = [...new Array(r)].fill(null).map((s, l) => l)), o;
    }, Z(e.options, "debugTable")), e.getCanPreviousPage = () => e.getState().pagination.pageIndex > 0, e.getCanNextPage = () => {
      const {
        pageIndex: r
      } = e.getState().pagination, o = e.getPageCount();
      return o === -1 ? !0 : o === 0 ? !1 : r < o - 1;
    }, e.previousPage = () => e.setPageIndex((r) => r - 1), e.nextPage = () => e.setPageIndex((r) => r + 1), e.firstPage = () => e.setPageIndex(0), e.lastPage = () => e.setPageIndex(e.getPageCount() - 1), e.getPrePaginationRowModel = () => e.getExpandedRowModel(), e.getPaginationRowModel = () => (!e._getPaginationRowModel && e.options.getPaginationRowModel && (e._getPaginationRowModel = e.options.getPaginationRowModel(e)), e.options.manualPagination || !e._getPaginationRowModel ? e.getPrePaginationRowModel() : e._getPaginationRowModel()), e.getPageCount = () => {
      var r;
      return (r = e.options.pageCount) != null ? r : Math.ceil(e.getRowCount() / e.getState().pagination.pageSize);
    }, e.getRowCount = () => {
      var r;
      return (r = e.options.rowCount) != null ? r : e.getPrePaginationRowModel().rows.length;
    };
  }
}, fu = () => ({
  top: [],
  bottom: []
}), w1 = {
  getInitialState: (e) => ({
    rowPinning: fu(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onRowPinningChange: bt("rowPinning", e)
  }),
  createRow: (e, t) => {
    e.pin = (n, r, o) => {
      const s = r ? e.getLeafRows().map((c) => {
        let {
          id: u
        } = c;
        return u;
      }) : [], l = o ? e.getParentRows().map((c) => {
        let {
          id: u
        } = c;
        return u;
      }) : [], a = /* @__PURE__ */ new Set([...l, e.id, ...s]);
      t.setRowPinning((c) => {
        var u, f;
        if (n === "bottom") {
          var d, m;
          return {
            top: ((d = c == null ? void 0 : c.top) != null ? d : []).filter((w) => !(a != null && a.has(w))),
            bottom: [...((m = c == null ? void 0 : c.bottom) != null ? m : []).filter((w) => !(a != null && a.has(w))), ...Array.from(a)]
          };
        }
        if (n === "top") {
          var p, x;
          return {
            top: [...((p = c == null ? void 0 : c.top) != null ? p : []).filter((w) => !(a != null && a.has(w))), ...Array.from(a)],
            bottom: ((x = c == null ? void 0 : c.bottom) != null ? x : []).filter((w) => !(a != null && a.has(w)))
          };
        }
        return {
          top: ((u = c == null ? void 0 : c.top) != null ? u : []).filter((w) => !(a != null && a.has(w))),
          bottom: ((f = c == null ? void 0 : c.bottom) != null ? f : []).filter((w) => !(a != null && a.has(w)))
        };
      });
    }, e.getCanPin = () => {
      var n;
      const {
        enableRowPinning: r,
        enablePinning: o
      } = t.options;
      return typeof r == "function" ? r(e) : (n = r ?? o) != null ? n : !0;
    }, e.getIsPinned = () => {
      const n = [e.id], {
        top: r,
        bottom: o
      } = t.getState().rowPinning, s = n.some((a) => r == null ? void 0 : r.includes(a)), l = n.some((a) => o == null ? void 0 : o.includes(a));
      return s ? "top" : l ? "bottom" : !1;
    }, e.getPinnedIndex = () => {
      var n, r;
      const o = e.getIsPinned();
      if (!o) return -1;
      const s = (n = o === "top" ? t.getTopRows() : t.getBottomRows()) == null ? void 0 : n.map((l) => {
        let {
          id: a
        } = l;
        return a;
      });
      return (r = s == null ? void 0 : s.indexOf(e.id)) != null ? r : -1;
    };
  },
  createTable: (e) => {
    e.setRowPinning = (t) => e.options.onRowPinningChange == null ? void 0 : e.options.onRowPinningChange(t), e.resetRowPinning = (t) => {
      var n, r;
      return e.setRowPinning(t ? fu() : (n = (r = e.initialState) == null ? void 0 : r.rowPinning) != null ? n : fu());
    }, e.getIsSomeRowsPinned = (t) => {
      var n;
      const r = e.getState().rowPinning;
      if (!t) {
        var o, s;
        return !!((o = r.top) != null && o.length || (s = r.bottom) != null && s.length);
      }
      return !!((n = r[t]) != null && n.length);
    }, e._getPinnedRows = (t, n, r) => {
      var o;
      return ((o = e.options.keepPinnedRows) == null || o ? (
        //get all rows that are pinned even if they would not be otherwise visible
        //account for expanded parent rows, but not pagination or filtering
        (n ?? []).map((l) => {
          const a = e.getRow(l, !0);
          return a.getIsAllParentsExpanded() ? a : null;
        })
      ) : (
        //else get only visible rows that are pinned
        (n ?? []).map((l) => t.find((a) => a.id === l))
      )).filter(Boolean).map((l) => ({
        ...l,
        position: r
      }));
    }, e.getTopRows = Q(() => [e.getRowModel().rows, e.getState().rowPinning.top], (t, n) => e._getPinnedRows(t, n, "top"), Z(e.options, "debugRows")), e.getBottomRows = Q(() => [e.getRowModel().rows, e.getState().rowPinning.bottom], (t, n) => e._getPinnedRows(t, n, "bottom"), Z(e.options, "debugRows")), e.getCenterRows = Q(() => [e.getRowModel().rows, e.getState().rowPinning.top, e.getState().rowPinning.bottom], (t, n, r) => {
      const o = /* @__PURE__ */ new Set([...n ?? [], ...r ?? []]);
      return t.filter((s) => !o.has(s.id));
    }, Z(e.options, "debugRows"));
  }
}, S1 = {
  getInitialState: (e) => ({
    rowSelection: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onRowSelectionChange: bt("rowSelection", e),
    enableRowSelection: !0,
    enableMultiRowSelection: !0,
    enableSubRowSelection: !0
    // enableGroupingRowSelection: false,
    // isAdditiveSelectEvent: (e: unknown) => !!e.metaKey,
    // isInclusiveSelectEvent: (e: unknown) => !!e.shiftKey,
  }),
  createTable: (e) => {
    e.setRowSelection = (t) => e.options.onRowSelectionChange == null ? void 0 : e.options.onRowSelectionChange(t), e.resetRowSelection = (t) => {
      var n;
      return e.setRowSelection(t ? {} : (n = e.initialState.rowSelection) != null ? n : {});
    }, e.toggleAllRowsSelected = (t) => {
      e.setRowSelection((n) => {
        t = typeof t < "u" ? t : !e.getIsAllRowsSelected();
        const r = {
          ...n
        }, o = e.getPreGroupedRowModel().flatRows;
        return t ? o.forEach((s) => {
          s.getCanSelect() && (r[s.id] = !0);
        }) : o.forEach((s) => {
          delete r[s.id];
        }), r;
      });
    }, e.toggleAllPageRowsSelected = (t) => e.setRowSelection((n) => {
      const r = typeof t < "u" ? t : !e.getIsAllPageRowsSelected(), o = {
        ...n
      };
      return e.getRowModel().rows.forEach((s) => {
        Zd(o, s.id, r, !0, e);
      }), o;
    }), e.getPreSelectedRowModel = () => e.getCoreRowModel(), e.getSelectedRowModel = Q(() => [e.getState().rowSelection, e.getCoreRowModel()], (t, n) => Object.keys(t).length ? pu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, Z(e.options, "debugTable")), e.getFilteredSelectedRowModel = Q(() => [e.getState().rowSelection, e.getFilteredRowModel()], (t, n) => Object.keys(t).length ? pu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, Z(e.options, "debugTable")), e.getGroupedSelectedRowModel = Q(() => [e.getState().rowSelection, e.getSortedRowModel()], (t, n) => Object.keys(t).length ? pu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, Z(e.options, "debugTable")), e.getIsAllRowsSelected = () => {
      const t = e.getFilteredRowModel().flatRows, {
        rowSelection: n
      } = e.getState();
      let r = !!(t.length && Object.keys(n).length);
      return r && t.some((o) => o.getCanSelect() && !n[o.id]) && (r = !1), r;
    }, e.getIsAllPageRowsSelected = () => {
      const t = e.getPaginationRowModel().flatRows.filter((o) => o.getCanSelect()), {
        rowSelection: n
      } = e.getState();
      let r = !!t.length;
      return r && t.some((o) => !n[o.id]) && (r = !1), r;
    }, e.getIsSomeRowsSelected = () => {
      var t;
      const n = Object.keys((t = e.getState().rowSelection) != null ? t : {}).length;
      return n > 0 && n < e.getFilteredRowModel().flatRows.length;
    }, e.getIsSomePageRowsSelected = () => {
      const t = e.getPaginationRowModel().flatRows;
      return e.getIsAllPageRowsSelected() ? !1 : t.filter((n) => n.getCanSelect()).some((n) => n.getIsSelected() || n.getIsSomeSelected());
    }, e.getToggleAllRowsSelectedHandler = () => (t) => {
      e.toggleAllRowsSelected(t.target.checked);
    }, e.getToggleAllPageRowsSelectedHandler = () => (t) => {
      e.toggleAllPageRowsSelected(t.target.checked);
    };
  },
  createRow: (e, t) => {
    e.toggleSelected = (n, r) => {
      const o = e.getIsSelected();
      t.setRowSelection((s) => {
        var l;
        if (n = typeof n < "u" ? n : !o, e.getCanSelect() && o === n)
          return s;
        const a = {
          ...s
        };
        return Zd(a, e.id, n, (l = r == null ? void 0 : r.selectChildren) != null ? l : !0, t), a;
      });
    }, e.getIsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return Jp(e, n);
    }, e.getIsSomeSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return Jd(e, n) === "some";
    }, e.getIsAllSubRowsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return Jd(e, n) === "all";
    }, e.getCanSelect = () => {
      var n;
      return typeof t.options.enableRowSelection == "function" ? t.options.enableRowSelection(e) : (n = t.options.enableRowSelection) != null ? n : !0;
    }, e.getCanSelectSubRows = () => {
      var n;
      return typeof t.options.enableSubRowSelection == "function" ? t.options.enableSubRowSelection(e) : (n = t.options.enableSubRowSelection) != null ? n : !0;
    }, e.getCanMultiSelect = () => {
      var n;
      return typeof t.options.enableMultiRowSelection == "function" ? t.options.enableMultiRowSelection(e) : (n = t.options.enableMultiRowSelection) != null ? n : !0;
    }, e.getToggleSelectedHandler = () => {
      const n = e.getCanSelect();
      return (r) => {
        var o;
        n && e.toggleSelected((o = r.target) == null ? void 0 : o.checked);
      };
    };
  }
}, Zd = (e, t, n, r, o) => {
  var s;
  const l = o.getRow(t, !0);
  n ? (l.getCanMultiSelect() || Object.keys(e).forEach((a) => delete e[a]), l.getCanSelect() && (e[t] = !0)) : delete e[t], r && (s = l.subRows) != null && s.length && l.getCanSelectSubRows() && l.subRows.forEach((a) => Zd(e, a.id, n, r, o));
};
function pu(e, t) {
  const n = e.getState().rowSelection, r = [], o = {}, s = function(l, a) {
    return l.map((c) => {
      var u;
      const f = Jp(c, n);
      if (f && (r.push(c), o[c.id] = c), (u = c.subRows) != null && u.length && (c = {
        ...c,
        subRows: s(c.subRows)
      }), f)
        return c;
    }).filter(Boolean);
  };
  return {
    rows: s(t.rows),
    flatRows: r,
    rowsById: o
  };
}
function Jp(e, t) {
  var n;
  return (n = t[e.id]) != null ? n : !1;
}
function Jd(e, t, n) {
  var r;
  if (!((r = e.subRows) != null && r.length)) return !1;
  let o = !0, s = !1;
  return e.subRows.forEach((l) => {
    if (!(s && !o) && (l.getCanSelect() && (Jp(l, t) ? s = !0 : o = !1), l.subRows && l.subRows.length)) {
      const a = Jd(l, t);
      a === "all" ? s = !0 : (a === "some" && (s = !0), o = !1);
    }
  }), o ? "all" : s ? "some" : !1;
}
const ef = /([0-9]+)/gm, j1 = (e, t, n) => kS(vr(e.getValue(n)).toLowerCase(), vr(t.getValue(n)).toLowerCase()), b1 = (e, t, n) => kS(vr(e.getValue(n)), vr(t.getValue(n))), C1 = (e, t, n) => eh(vr(e.getValue(n)).toLowerCase(), vr(t.getValue(n)).toLowerCase()), k1 = (e, t, n) => eh(vr(e.getValue(n)), vr(t.getValue(n))), E1 = (e, t, n) => {
  const r = e.getValue(n), o = t.getValue(n);
  return r > o ? 1 : r < o ? -1 : 0;
}, R1 = (e, t, n) => eh(e.getValue(n), t.getValue(n));
function eh(e, t) {
  return e === t ? 0 : e > t ? 1 : -1;
}
function vr(e) {
  return typeof e == "number" ? isNaN(e) || e === 1 / 0 || e === -1 / 0 ? "" : String(e) : typeof e == "string" ? e : "";
}
function kS(e, t) {
  const n = e.split(ef).filter(Boolean), r = t.split(ef).filter(Boolean);
  for (; n.length && r.length; ) {
    const o = n.shift(), s = r.shift(), l = parseInt(o, 10), a = parseInt(s, 10), c = [l, a].sort();
    if (isNaN(c[0])) {
      if (o > s)
        return 1;
      if (s > o)
        return -1;
      continue;
    }
    if (isNaN(c[1]))
      return isNaN(l) ? -1 : 1;
    if (l > a)
      return 1;
    if (a > l)
      return -1;
  }
  return n.length - r.length;
}
const wi = {
  alphanumeric: j1,
  alphanumericCaseSensitive: b1,
  text: C1,
  textCaseSensitive: k1,
  datetime: E1,
  basic: R1
}, N1 = {
  getInitialState: (e) => ({
    sorting: [],
    ...e
  }),
  getDefaultColumnDef: () => ({
    sortingFn: "auto",
    sortUndefined: 1
  }),
  getDefaultOptions: (e) => ({
    onSortingChange: bt("sorting", e),
    isMultiSortEvent: (t) => t.shiftKey
  }),
  createColumn: (e, t) => {
    e.getAutoSortingFn = () => {
      const n = t.getFilteredRowModel().flatRows.slice(10);
      let r = !1;
      for (const o of n) {
        const s = o == null ? void 0 : o.getValue(e.id);
        if (Object.prototype.toString.call(s) === "[object Date]")
          return wi.datetime;
        if (typeof s == "string" && (r = !0, s.split(ef).length > 1))
          return wi.alphanumeric;
      }
      return r ? wi.text : wi.basic;
    }, e.getAutoSortDir = () => {
      const n = t.getFilteredRowModel().flatRows[0];
      return typeof (n == null ? void 0 : n.getValue(e.id)) == "string" ? "asc" : "desc";
    }, e.getSortingFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return sc(e.columnDef.sortingFn) ? e.columnDef.sortingFn : e.columnDef.sortingFn === "auto" ? e.getAutoSortingFn() : (n = (r = t.options.sortingFns) == null ? void 0 : r[e.columnDef.sortingFn]) != null ? n : wi[e.columnDef.sortingFn];
    }, e.toggleSorting = (n, r) => {
      const o = e.getNextSortingOrder(), s = typeof n < "u" && n !== null;
      t.setSorting((l) => {
        const a = l == null ? void 0 : l.find((p) => p.id === e.id), c = l == null ? void 0 : l.findIndex((p) => p.id === e.id);
        let u = [], f, d = s ? n : o === "desc";
        if (l != null && l.length && e.getCanMultiSort() && r ? a ? f = "toggle" : f = "add" : l != null && l.length && c !== l.length - 1 ? f = "replace" : a ? f = "toggle" : f = "replace", f === "toggle" && (s || o || (f = "remove")), f === "add") {
          var m;
          u = [...l, {
            id: e.id,
            desc: d
          }], u.splice(0, u.length - ((m = t.options.maxMultiSortColCount) != null ? m : Number.MAX_SAFE_INTEGER));
        } else f === "toggle" ? u = l.map((p) => p.id === e.id ? {
          ...p,
          desc: d
        } : p) : f === "remove" ? u = l.filter((p) => p.id !== e.id) : u = [{
          id: e.id,
          desc: d
        }];
        return u;
      });
    }, e.getFirstSortDir = () => {
      var n, r;
      return ((n = (r = e.columnDef.sortDescFirst) != null ? r : t.options.sortDescFirst) != null ? n : e.getAutoSortDir() === "desc") ? "desc" : "asc";
    }, e.getNextSortingOrder = (n) => {
      var r, o;
      const s = e.getFirstSortDir(), l = e.getIsSorted();
      return l ? l !== s && ((r = t.options.enableSortingRemoval) == null || r) && // If enableSortRemove, enable in general
      (!(n && (o = t.options.enableMultiRemove) != null) || o) ? !1 : l === "desc" ? "asc" : "desc" : s;
    }, e.getCanSort = () => {
      var n, r;
      return ((n = e.columnDef.enableSorting) != null ? n : !0) && ((r = t.options.enableSorting) != null ? r : !0) && !!e.accessorFn;
    }, e.getCanMultiSort = () => {
      var n, r;
      return (n = (r = e.columnDef.enableMultiSort) != null ? r : t.options.enableMultiSort) != null ? n : !!e.accessorFn;
    }, e.getIsSorted = () => {
      var n;
      const r = (n = t.getState().sorting) == null ? void 0 : n.find((o) => o.id === e.id);
      return r ? r.desc ? "desc" : "asc" : !1;
    }, e.getSortIndex = () => {
      var n, r;
      return (n = (r = t.getState().sorting) == null ? void 0 : r.findIndex((o) => o.id === e.id)) != null ? n : -1;
    }, e.clearSorting = () => {
      t.setSorting((n) => n != null && n.length ? n.filter((r) => r.id !== e.id) : []);
    }, e.getToggleSortingHandler = () => {
      const n = e.getCanSort();
      return (r) => {
        n && (r.persist == null || r.persist(), e.toggleSorting == null || e.toggleSorting(void 0, e.getCanMultiSort() ? t.options.isMultiSortEvent == null ? void 0 : t.options.isMultiSortEvent(r) : !1));
      };
    };
  },
  createTable: (e) => {
    e.setSorting = (t) => e.options.onSortingChange == null ? void 0 : e.options.onSortingChange(t), e.resetSorting = (t) => {
      var n, r;
      e.setSorting(t ? [] : (n = (r = e.initialState) == null ? void 0 : r.sorting) != null ? n : []);
    }, e.getPreSortedRowModel = () => e.getGroupedRowModel(), e.getSortedRowModel = () => (!e._getSortedRowModel && e.options.getSortedRowModel && (e._getSortedRowModel = e.options.getSortedRowModel(e)), e.options.manualSorting || !e._getSortedRowModel ? e.getPreSortedRowModel() : e._getSortedRowModel());
  }
}, P1 = [
  qN,
  m1,
  u1,
  d1,
  QN,
  ZN,
  g1,
  //depends on ColumnFaceting
  v1,
  //depends on ColumnFiltering
  N1,
  a1,
  //depends on RowSorting
  x1,
  y1,
  w1,
  S1,
  p1
];
function _1(e) {
  var t, n;
  const r = [...P1, ...(t = e._features) != null ? t : []];
  let o = {
    _features: r
  };
  const s = o._features.reduce((m, p) => Object.assign(m, p.getDefaultOptions == null ? void 0 : p.getDefaultOptions(o)), {}), l = (m) => o.options.mergeOptions ? o.options.mergeOptions(s, m) : {
    ...s,
    ...m
  };
  let c = {
    ...{},
    ...(n = e.initialState) != null ? n : {}
  };
  o._features.forEach((m) => {
    var p;
    c = (p = m.getInitialState == null ? void 0 : m.getInitialState(c)) != null ? p : c;
  });
  const u = [];
  let f = !1;
  const d = {
    _features: r,
    options: {
      ...s,
      ...e
    },
    initialState: c,
    _queue: (m) => {
      u.push(m), f || (f = !0, Promise.resolve().then(() => {
        for (; u.length; )
          u.shift()();
        f = !1;
      }).catch((p) => setTimeout(() => {
        throw p;
      })));
    },
    reset: () => {
      o.setState(o.initialState);
    },
    setOptions: (m) => {
      const p = tr(m, o.options);
      o.options = l(p);
    },
    getState: () => o.options.state,
    setState: (m) => {
      o.options.onStateChange == null || o.options.onStateChange(m);
    },
    _getRowId: (m, p, x) => {
      var w;
      return (w = o.options.getRowId == null ? void 0 : o.options.getRowId(m, p, x)) != null ? w : `${x ? [x.id, p].join(".") : p}`;
    },
    getCoreRowModel: () => (o._getCoreRowModel || (o._getCoreRowModel = o.options.getCoreRowModel(o)), o._getCoreRowModel()),
    // The final calls start at the bottom of the model,
    // expanded rows, which then work their way up
    getRowModel: () => o.getPaginationRowModel(),
    //in next version, we should just pass in the row model as the optional 2nd arg
    getRow: (m, p) => {
      let x = (p ? o.getPrePaginationRowModel() : o.getRowModel()).rowsById[m];
      if (!x && (x = o.getCoreRowModel().rowsById[m], !x))
        throw new Error();
      return x;
    },
    _getDefaultColumnDef: Q(() => [o.options.defaultColumn], (m) => {
      var p;
      return m = (p = m) != null ? p : {}, {
        header: (x) => {
          const w = x.header.column.columnDef;
          return w.accessorKey ? w.accessorKey : w.accessorFn ? w.id : null;
        },
        // footer: props => props.header.column.id,
        cell: (x) => {
          var w, j;
          return (w = (j = x.renderValue()) == null || j.toString == null ? void 0 : j.toString()) != null ? w : null;
        },
        ...o._features.reduce((x, w) => Object.assign(x, w.getDefaultColumnDef == null ? void 0 : w.getDefaultColumnDef()), {}),
        ...m
      };
    }, Z(e, "debugColumns")),
    _getColumnDefs: () => o.options.columns,
    getAllColumns: Q(() => [o._getColumnDefs()], (m) => {
      const p = function(x, w, j) {
        return j === void 0 && (j = 0), x.map((v) => {
          const g = YN(o, v, j, w), y = v;
          return g.columns = y.columns ? p(y.columns, g, j + 1) : [], g;
        });
      };
      return p(m);
    }, Z(e, "debugColumns")),
    getAllFlatColumns: Q(() => [o.getAllColumns()], (m) => m.flatMap((p) => p.getFlatColumns()), Z(e, "debugColumns")),
    _getAllFlatColumnsById: Q(() => [o.getAllFlatColumns()], (m) => m.reduce((p, x) => (p[x.id] = x, p), {}), Z(e, "debugColumns")),
    getAllLeafColumns: Q(() => [o.getAllColumns(), o._getOrderColumnsFn()], (m, p) => {
      let x = m.flatMap((w) => w.getLeafColumns());
      return p(x);
    }, Z(e, "debugColumns")),
    getColumn: (m) => o._getAllFlatColumnsById()[m]
  };
  Object.assign(o, d);
  for (let m = 0; m < o._features.length; m++) {
    const p = o._features[m];
    p == null || p.createTable == null || p.createTable(o);
  }
  return o;
}
function I1() {
  return (e) => Q(() => [e.options.data], (t) => {
    const n = {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, r = function(o, s, l) {
      s === void 0 && (s = 0);
      const a = [];
      for (let u = 0; u < o.length; u++) {
        const f = Qp(e, e._getRowId(o[u], u, l), o[u], u, s, void 0, l == null ? void 0 : l.id);
        if (n.flatRows.push(f), n.rowsById[f.id] = f, a.push(f), e.options.getSubRows) {
          var c;
          f.originalSubRows = e.options.getSubRows(o[u], u), (c = f.originalSubRows) != null && c.length && (f.subRows = r(f.originalSubRows, s + 1, f));
        }
      }
      return a;
    };
    return n.rows = r(t), n;
  }, Z(e.options, "debugTable", "getRowModel", () => e._autoResetPageIndex()));
}
function T1(e) {
  const t = [], n = (r) => {
    var o;
    t.push(r), (o = r.subRows) != null && o.length && r.getIsExpanded() && r.subRows.forEach(n);
  };
  return e.rows.forEach(n), {
    rows: t,
    flatRows: e.flatRows,
    rowsById: e.rowsById
  };
}
function D1(e, t, n) {
  return n.options.filterFromLeafRows ? M1(e, t, n) : F1(e, t, n);
}
function M1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const f = [];
    for (let m = 0; m < c.length; m++) {
      var d;
      let p = c[m];
      const x = Qp(n, p.id, p.original, p.index, p.depth, void 0, p.parentId);
      if (x.columnFilters = p.columnFilters, (d = p.subRows) != null && d.length && u < l) {
        if (x.subRows = a(p.subRows, u + 1), p = x, t(p) && !x.subRows.length) {
          f.push(p), s[p.id] = p, o.push(p);
          continue;
        }
        if (t(p) || x.subRows.length) {
          f.push(p), s[p.id] = p, o.push(p);
          continue;
        }
      } else
        p = x, t(p) && (f.push(p), s[p.id] = p, o.push(p));
    }
    return f;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: s
  };
}
function F1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const f = [];
    for (let m = 0; m < c.length; m++) {
      let p = c[m];
      if (t(p)) {
        var d;
        if ((d = p.subRows) != null && d.length && u < l) {
          const w = Qp(n, p.id, p.original, p.index, p.depth, void 0, p.parentId);
          w.subRows = a(p.subRows, u + 1), p = w;
        }
        f.push(p), o.push(p), s[p.id] = p;
      }
    }
    return f;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: s
  };
}
function A1() {
  return (e) => Q(() => [e.getPreFilteredRowModel(), e.getState().columnFilters, e.getState().globalFilter], (t, n, r) => {
    if (!t.rows.length || !(n != null && n.length) && !r) {
      for (let m = 0; m < t.flatRows.length; m++)
        t.flatRows[m].columnFilters = {}, t.flatRows[m].columnFiltersMeta = {};
      return t;
    }
    const o = [], s = [];
    (n ?? []).forEach((m) => {
      var p;
      const x = e.getColumn(m.id);
      if (!x)
        return;
      const w = x.getFilterFn();
      w && o.push({
        id: m.id,
        filterFn: w,
        resolvedValue: (p = w.resolveFilterValue == null ? void 0 : w.resolveFilterValue(m.value)) != null ? p : m.value
      });
    });
    const l = (n ?? []).map((m) => m.id), a = e.getGlobalFilterFn(), c = e.getAllLeafColumns().filter((m) => m.getCanGlobalFilter());
    r && a && c.length && (l.push("__global__"), c.forEach((m) => {
      var p;
      s.push({
        id: m.id,
        filterFn: a,
        resolvedValue: (p = a.resolveFilterValue == null ? void 0 : a.resolveFilterValue(r)) != null ? p : r
      });
    }));
    let u, f;
    for (let m = 0; m < t.flatRows.length; m++) {
      const p = t.flatRows[m];
      if (p.columnFilters = {}, o.length)
        for (let x = 0; x < o.length; x++) {
          u = o[x];
          const w = u.id;
          p.columnFilters[w] = u.filterFn(p, w, u.resolvedValue, (j) => {
            p.columnFiltersMeta[w] = j;
          });
        }
      if (s.length) {
        for (let x = 0; x < s.length; x++) {
          f = s[x];
          const w = f.id;
          if (f.filterFn(p, w, f.resolvedValue, (j) => {
            p.columnFiltersMeta[w] = j;
          })) {
            p.columnFilters.__global__ = !0;
            break;
          }
        }
        p.columnFilters.__global__ !== !0 && (p.columnFilters.__global__ = !1);
      }
    }
    const d = (m) => {
      for (let p = 0; p < l.length; p++)
        if (m.columnFilters[l[p]] === !1)
          return !1;
      return !0;
    };
    return D1(t.rows, d, e);
  }, Z(e.options, "debugTable", "getFilteredRowModel", () => e._autoResetPageIndex()));
}
function O1(e) {
  return (t) => Q(() => [t.getState().pagination, t.getPrePaginationRowModel(), t.options.paginateExpandedRows ? void 0 : t.getState().expanded], (n, r) => {
    if (!r.rows.length)
      return r;
    const {
      pageSize: o,
      pageIndex: s
    } = n;
    let {
      rows: l,
      flatRows: a,
      rowsById: c
    } = r;
    const u = o * s, f = u + o;
    l = l.slice(u, f);
    let d;
    t.options.paginateExpandedRows ? d = {
      rows: l,
      flatRows: a,
      rowsById: c
    } : d = T1({
      rows: l,
      flatRows: a,
      rowsById: c
    }), d.flatRows = [];
    const m = (p) => {
      d.flatRows.push(p), p.subRows.length && p.subRows.forEach(m);
    };
    return d.rows.forEach(m), d;
  }, Z(t.options, "debugTable"));
}
function L1() {
  return (e) => Q(() => [e.getState().sorting, e.getPreSortedRowModel()], (t, n) => {
    if (!n.rows.length || !(t != null && t.length))
      return n;
    const r = e.getState().sorting, o = [], s = r.filter((c) => {
      var u;
      return (u = e.getColumn(c.id)) == null ? void 0 : u.getCanSort();
    }), l = {};
    s.forEach((c) => {
      const u = e.getColumn(c.id);
      u && (l[c.id] = {
        sortUndefined: u.columnDef.sortUndefined,
        invertSorting: u.columnDef.invertSorting,
        sortingFn: u.getSortingFn()
      });
    });
    const a = (c) => {
      const u = c.map((f) => ({
        ...f
      }));
      return u.sort((f, d) => {
        for (let p = 0; p < s.length; p += 1) {
          var m;
          const x = s[p], w = l[x.id], j = w.sortUndefined, v = (m = x == null ? void 0 : x.desc) != null ? m : !1;
          let g = 0;
          if (j) {
            const y = f.getValue(x.id), b = d.getValue(x.id), C = y === void 0, E = b === void 0;
            if (C || E) {
              if (j === "first") return C ? -1 : 1;
              if (j === "last") return C ? 1 : -1;
              g = C && E ? 0 : C ? j : -j;
            }
          }
          if (g === 0 && (g = w.sortingFn(f, d, x.id)), g !== 0)
            return v && (g *= -1), w.invertSorting && (g *= -1), g;
        }
        return f.index - d.index;
      }), u.forEach((f) => {
        var d;
        o.push(f), (d = f.subRows) != null && d.length && (f.subRows = a(f.subRows));
      }), u;
    };
    return {
      rows: a(n.rows),
      flatRows: o,
      rowsById: n.rowsById
    };
  }, Z(e.options, "debugTable", "getSortedRowModel", () => e._autoResetPageIndex()));
}
/**
   * react-table
   *
   * Copyright (c) TanStack
   *
   * This source code is licensed under the MIT license found in the
   * LICENSE.md file in the root directory of this source tree.
   *
   * @license MIT
   */
function hu(e, t) {
  return e ? z1(e) ? /* @__PURE__ */ h.createElement(e, t) : e : null;
}
function z1(e) {
  return $1(e) || typeof e == "function" || V1(e);
}
function $1(e) {
  return typeof e == "function" && (() => {
    const t = Object.getPrototypeOf(e);
    return t.prototype && t.prototype.isReactComponent;
  })();
}
function V1(e) {
  return typeof e == "object" && typeof e.$$typeof == "symbol" && ["react.memo", "react.forward_ref"].includes(e.$$typeof.description);
}
function B1(e) {
  const t = {
    state: {},
    // Dummy state
    onStateChange: () => {
    },
    // noop
    renderFallbackValue: null,
    ...e
  }, [n] = h.useState(() => ({
    current: _1(t)
  })), [r, o] = h.useState(() => n.current.initialState);
  return n.current.setOptions((s) => ({
    ...s,
    ...e,
    state: {
      ...r,
      ...e.state
    },
    // Similarly, we'll maintain both our internal state and any user-provided
    // state.
    onStateChange: (l) => {
      o(l), e.onStateChange == null || e.onStateChange(l);
    }
  })), n.current;
}
function th(e) {
  const [t, n] = h.useState([]), [r, o] = h.useState(""), [s, l] = h.useState({}), a = h.useMemo(() => {
    var m;
    return (m = e.bulkActions) != null && m.length ? [{
      id: "__select",
      enableSorting: !1,
      enableGlobalFilter: !1,
      header: ({ table: p }) => /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "checkbox",
          "aria-label": "全选本页",
          checked: p.getIsAllPageRowsSelected(),
          onChange: p.getToggleAllPageRowsSelectedHandler()
        }
      ),
      cell: ({ row: p }) => /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "checkbox",
          "aria-label": "选择行",
          disabled: !p.getCanSelect(),
          checked: p.getIsSelected(),
          onChange: p.getToggleSelectedHandler()
        }
      )
    }, ...e.columns] : e.columns;
  }, [e.columns, e.bulkActions]), c = B1({
    data: e.data,
    columns: a,
    state: { sorting: t, globalFilter: r, rowSelection: s },
    onSortingChange: n,
    onGlobalFilterChange: o,
    onRowSelectionChange: l,
    getRowId: (d) => e.getRowId(d),
    enableRowSelection: (d) => e.selectable ? e.selectable(d.original) : !0,
    getCoreRowModel: I1(),
    getSortedRowModel: L1(),
    getFilteredRowModel: A1(),
    getPaginationRowModel: O1(),
    initialState: { pagination: { pageSize: e.pageSize ?? 10 } }
  }), u = Object.keys(s).filter((d) => s[d]), f = c.getPageCount();
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-table-wrap", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "工具栏", children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "search",
          value: r,
          "aria-label": e.ariaLabel + "筛选",
          placeholder: e.filterPlaceholder ?? "筛选…",
          onChange: (d) => {
            o(d.target.value), c.setPageIndex(0);
          }
        }
      ),
      (e.bulkActions ?? []).map((d) => /* @__PURE__ */ i.jsxs(
        "button",
        {
          className: "chip",
          type: "button",
          disabled: !u.length,
          onClick: () => {
            d.onRun(u), l({});
          },
          children: [
            d.label,
            u.length ? "（" + u.length + "）" : ""
          ]
        },
        d.label
      )),
      /* @__PURE__ */ i.jsxs("span", { className: "sub", children: [
        "共 ",
        c.getFilteredRowModel().rows.length,
        " 条"
      ] })
    ] }),
    c.getFilteredRowModel().rows.length ? /* @__PURE__ */ i.jsx("div", { className: "jc-table-scroll", children: /* @__PURE__ */ i.jsxs("table", { className: "jc-table", "aria-label": e.ariaLabel, children: [
      /* @__PURE__ */ i.jsx("thead", { children: c.getHeaderGroups().map((d) => /* @__PURE__ */ i.jsx("tr", { children: d.headers.map((m) => /* @__PURE__ */ i.jsx(
        "th",
        {
          scope: "col",
          "aria-sort": m.column.getIsSorted() === "asc" ? "ascending" : m.column.getIsSorted() === "desc" ? "descending" : void 0,
          children: m.column.getCanSort() ? /* @__PURE__ */ i.jsxs(
            "button",
            {
              type: "button",
              className: "jc-th-sort",
              onClick: m.column.getToggleSortingHandler(),
              children: [
                hu(m.column.columnDef.header, m.getContext()),
                m.column.getIsSorted() === "asc" ? " ↑" : m.column.getIsSorted() === "desc" ? " ↓" : ""
              ]
            }
          ) : hu(m.column.columnDef.header, m.getContext())
        },
        m.id
      )) }, d.id)) }),
      /* @__PURE__ */ i.jsx("tbody", { children: c.getRowModel().rows.map((d) => /* @__PURE__ */ i.jsx("tr", { "aria-selected": d.getIsSelected() || void 0, children: d.getVisibleCells().map((m) => /* @__PURE__ */ i.jsx("td", { children: hu(m.column.columnDef.cell, m.getContext()) }, m.id)) }, d.id)) })
    ] }) }) : /* @__PURE__ */ i.jsx("p", { className: "sub", children: e.emptyText ?? "暂无数据。" }),
    f > 1 && /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "分页", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          disabled: !c.getCanPreviousPage(),
          onClick: () => c.previousPage(),
          children: "上一页"
        }
      ),
      /* @__PURE__ */ i.jsxs("span", { className: "sub", children: [
        "第 ",
        c.getState().pagination.pageIndex + 1,
        " / ",
        f,
        " 页"
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          disabled: !c.getCanNextPage(),
          onClick: () => c.nextPage(),
          children: "下一页"
        }
      )
    ] })
  ] });
}
const Ut = "\x1B[", mu = Ut + "0m", ug = Ut + "2m", H1 = Ut + "1m", dg = {
  member: Ut + "36m",
  // cyan
  bot: Ut + "35m",
  // magenta
  absorb: Ut + "32m",
  // green
  other: Ut + "33m",
  // yellow
  ok: Ut + "32m",
  warn: Ut + "33m",
  error: Ut + "31m",
  // red
  info: Ut + "36m"
}, fg = {
  member: "成员",
  bot: "Bot",
  absorb: "记忆吸收",
  other: "其他"
};
function U1(e) {
  return e.map((t) => {
    const n = fg[t.cat] || fg.other, r = dg[t.cat] || dg.other, o = t.detailCount > 0 ? " · 详情 " + t.detailCount + " 项" : "";
    return {
      ansi: ug + t.ts + mu + " " + r + H1 + n + mu + " " + t.action + ug + o + mu,
      plain: t.ts + " " + n + " " + t.action + o,
      level: n
    };
  });
}
let gu = null;
function W1() {
  return gu || (gu = import(new URL("assets/log-viewer.js", document.baseURI).href)), gu;
}
let Si = null;
function ES() {
  if (!Si) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), Si = import(e + "assets/assist.js"), Si.catch(() => {
      Si = null;
    });
  }
  return Si;
}
const G1 = [
  ["general", "通用"],
  ["bot", "Bot"],
  ["perm", "权限"],
  ["vault", "保险库"],
  ["usage", "用量"]
];
function J({ t: e }) {
  return /* @__PURE__ */ i.jsx("span", { className: "set-tag", children: e });
}
function G({ t: e, d: t, state: n, children: r }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-line", "data-state": n, children: [
    /* @__PURE__ */ i.jsxs("div", { children: [
      /* @__PURE__ */ i.jsx("b", { children: e }),
      /* @__PURE__ */ i.jsx("span", { children: t })
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "set-ctl", children: r })
  ] });
}
function fn({ id: e, summary: t, snap: n, bridge: r, defaultOpen: o, children: s }) {
  const l = n.foldOpen[e] ?? !!o;
  return /* @__PURE__ */ i.jsxs(
    "details",
    {
      className: "adv-fold",
      "data-fold-id": e,
      open: l,
      onToggle: (a) => r.onFold(e, a.target.open),
      children: [
        /* @__PURE__ */ i.jsx("summary", { children: t }),
        s
      ]
    }
  );
}
function Je({ label: e, sub: t, children: n }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
      /* @__PURE__ */ i.jsx("b", { children: e }),
      /* @__PURE__ */ i.jsx("small", { children: t })
    ] }),
    n
  ] });
}
function K1({ rows: e }) {
  const t = h.useRef(null), [n, r] = h.useState(""), o = U1(e), s = o.length + ":" + (o.length ? o[0].plain + "|" + o[o.length - 1].plain : "");
  return h.useEffect(() => {
    let l = null, a = !0;
    return W1().then((c) => {
      a && t.current && (l = c.mount(
        t.current,
        { lines: o, emptyText: "暂无审计记录。", height: 320 }
      ));
    }).catch(() => {
      a && r("日志组件加载失败");
    }), () => {
      a = !1, l && l();
    };
  }, [s]), n ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("p", { className: "bc-note", children: [
      n,
      "，以下为同一后端记录的纯文本行。"
    ] }),
    o.length ? /* @__PURE__ */ i.jsx("pre", { style: { whiteSpace: "pre-wrap", fontSize: 12.5 }, children: o.map((l) => l.plain).join(`
`) }) : /* @__PURE__ */ i.jsx("p", { className: "bc-note", children: "暂无审计记录。" })
  ] }) : /* @__PURE__ */ i.jsx("div", { ref: t });
}
function X1({ snap: e, bridge: t }) {
  const n = e.ops, [r, o] = h.useState(!1), [s, l] = h.useState(""), [a, c] = h.useState(""), [u, f] = h.useState(""), [d, m] = h.useState("60"), [p, x] = h.useState(!0), w = n.busy.startsWith("rss-"), j = () => {
    l(""), c(""), f(""), m("60"), x(!0);
  }, v = () => {
    const g = JSON.stringify({
      id: s,
      name: a.trim(),
      url: u.trim(),
      intervalMin: Number(d) || 60,
      enabled: p
    });
    t.onOps(s ? "rss-update" : "rss-add", g), s || j();
  };
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(G, { t: "订阅监测", d: n.rss, state: n.rssState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.rssTag }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          "aria-expanded": r,
          onClick: () => o(!r),
          children: r ? "收起" : "管理订阅"
        }
      )
    ] }),
    r && /* @__PURE__ */ i.jsxs("div", { className: "card", "data-rss-manage": "1", children: [
      /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "订阅 RSS/Atom 源后，贾维斯会按间隔巡检拉取，新条目只提醒、 不代对外发送。地址只支持 http/https，指向内网/本机的地址 会被安全策略拒绝。" }),
      n.rssMsg && /* @__PURE__ */ i.jsx(
        "p",
        {
          className: "sub",
          role: "status",
          style: { marginTop: "var(--sp-2)" },
          children: n.rssMsg
        }
      ),
      /* @__PURE__ */ i.jsxs("div", { className: "set-row", style: {
        flexWrap: "wrap",
        alignItems: "flex-end",
        gap: "var(--sp-2)"
      }, children: [
        /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          "订阅源名称",
          /* @__PURE__ */ i.jsx("br", {}),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              "aria-label": "订阅源名称",
              placeholder: "如 行业新闻",
              value: a,
              maxLength: 80,
              onChange: (g) => c(g.target.value)
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)", flex: "1 1 240px" }, children: [
          "订阅源地址",
          /* @__PURE__ */ i.jsx("br", {}),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              "aria-label": "订阅源地址",
              style: { width: "100%" },
              placeholder: "https://example.com/feed.xml",
              value: u,
              onChange: (g) => f(g.target.value)
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          "拉取间隔（分钟）",
          /* @__PURE__ */ i.jsx("br", {}),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              "aria-label": "拉取间隔（分钟）",
              type: "number",
              min: "5",
              max: "10080",
              style: { maxWidth: 110 },
              value: d,
              onChange: (g) => m(g.target.value)
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          /* @__PURE__ */ i.jsx(
            "input",
            {
              type: "checkbox",
              "aria-label": "启用订阅源",
              checked: p,
              onChange: (g) => x(g.target.checked)
            }
          ),
          " 启用"
        ] }),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "set-btn",
            disabled: w || !a.trim() || !u.trim(),
            onClick: v,
            children: w ? "处理中…" : s ? "保存修改" : "添加订阅源"
          }
        ),
        s && /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "set-btn",
            disabled: w,
            onClick: j,
            children: "取消编辑"
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "set-btn",
            disabled: w,
            onClick: () => t.onOps("rss-refresh", ""),
            children: "刷新"
          }
        )
      ] }),
      (n.rssSubs || []).length ? (n.rssSubs || []).map((g) => /* @__PURE__ */ i.jsxs(
        "div",
        {
          className: "set-row",
          style: { alignItems: "flex-start", flexWrap: "wrap" },
          children: [
            /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
              /* @__PURE__ */ i.jsxs("b", { children: [
                g.name,
                g.enabled ? "" : "（已停用）"
              ] }),
              /* @__PURE__ */ i.jsx("small", { children: g.url }),
              /* @__PURE__ */ i.jsx("small", { children: g.detail })
            ] }),
            /* @__PURE__ */ i.jsxs("span", { style: {
              display: "flex",
              gap: "var(--sp-2)",
              flexWrap: "wrap"
            }, children: [
              /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: w,
                  onClick: () => {
                    l(g.id), c(g.name), f(g.url), m(String(g.intervalMin)), x(g.enabled);
                  },
                  children: "编辑"
                }
              ),
              /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: w,
                  onClick: () => t.onOps("rss-toggle", g.id),
                  children: g.enabled ? "停用" : "启用"
                }
              ),
              /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: w,
                  onClick: () => t.onOps("rss-fetch", g.id),
                  children: "立即拉取"
                }
              ),
              n.confirm === "rss-delete:" + g.id ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
                /* @__PURE__ */ i.jsx(
                  "button",
                  {
                    className: "set-btn",
                    disabled: w,
                    onClick: () => t.onOps("rss-delete", g.id),
                    children: "确认删除"
                  }
                ),
                /* @__PURE__ */ i.jsx(
                  "button",
                  {
                    className: "set-btn",
                    disabled: w,
                    onClick: () => t.onOps("cancel", ""),
                    children: "取消"
                  }
                )
              ] }) : /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: w,
                  onClick: () => t.onOps("rss-delete-ask", g.id),
                  children: "删除"
                }
              )
            ] })
          ]
        },
        g.id
      )) : /* @__PURE__ */ i.jsx(be, { text: "暂无订阅源，在上面添加第一个。" }),
      /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("b", { children: "最新条目" }) }),
      (n.rssEntries || []).length ? (n.rssEntries || []).map((g) => /* @__PURE__ */ i.jsx("div", { className: "set-row", children: /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { minWidth: 0 }, children: [
        g.link ? /* @__PURE__ */ i.jsx("a", { href: g.link, target: "_blank", rel: "noreferrer", children: /* @__PURE__ */ i.jsx("b", { children: g.title }) }) : /* @__PURE__ */ i.jsx("b", { children: g.title }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          g.source,
          g.at ? " · " + g.at : ""
        ] })
      ] }) }, g.id)) : /* @__PURE__ */ i.jsx(be, { text: "暂无条目，添加订阅源后点「立即拉取」。" })
    ] })
  ] });
}
function Y1({ snap: e, bridge: t }) {
  var c, u, f;
  const n = e.ops, r = h.useRef(null), o = h.useRef(null), [s, l] = h.useState(!1);
  if (!e.live || !n)
    return /* @__PURE__ */ i.jsx(G, { t: "关于", d: "JARVIS 2.0 · 演示状态：单文件预览未连接后端，健康 / 备份 / 审计 / 设备连接后显示真实状态", children: /* @__PURE__ */ i.jsx(J, { t: "演示" }) });
  const a = (d, m, p = "", x = !1) => /* @__PURE__ */ i.jsx("button", { className: "set-btn", disabled: x, onClick: () => t.onOps(d, p), children: m });
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(G, { t: "系统健康", d: n.health, state: n.healthState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.healthTag }),
      a("refresh", "刷新"),
      a(
        "ready-check",
        n.busy === "ready-check" ? "检查中…" : "就绪检查",
        "",
        n.busy === "ready-check"
      ),
      n.sidecarRestart && a(
        "sidecar-restart",
        n.busy === "sidecar-restart" ? "重启中…" : "重启双引擎",
        "",
        n.busy === "sidecar-restart"
      )
    ] }),
    n.readyDetail && /* @__PURE__ */ i.jsx(G, { t: "就绪状态", d: n.readyDetail }),
    /* @__PURE__ */ i.jsx(G, { t: "子系统", d: n.subsystems, state: n.subsystemsState, children: /* @__PURE__ */ i.jsx(J, { t: n.subsystemsTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "排程队列", d: n.scheduler, state: n.schedulerState, children: /* @__PURE__ */ i.jsx(J, { t: n.schedulerTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "链路追踪", d: n.tracing, state: n.tracingState, children: /* @__PURE__ */ i.jsx(J, { t: n.tracingTag }) }),
    /* @__PURE__ */ i.jsx(
      G,
      {
        t: "告警通知",
        d: n.notify || "多渠道通知状态待读取（系统告警单通道）",
        state: n.notifyState,
        children: /* @__PURE__ */ i.jsx(J, { t: n.notifyTag || "通知" })
      }
    ),
    /* @__PURE__ */ i.jsx(
      G,
      {
        t: "条码与 PDF",
        d: n.mediaTools || "条码解码与 PDF 页图渲染状态待读取",
        state: n.mediaToolsState,
        children: /* @__PURE__ */ i.jsx(J, { t: n.mediaToolsTag || "媒体" })
      }
    ),
    /* @__PURE__ */ i.jsxs(G, { t: "日志", d: n.logs, state: n.logsState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.logsTag }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 76 },
          type: "number",
          min: "0",
          max: "3650",
          "aria-label": "日志保留天数",
          title: "保留天数",
          ref: r,
          defaultValue: n.logsDays,
          disabled: n.logsDaysLocked
        },
        "d" + n.logsDays
      ),
      /* @__PURE__ */ i.jsx(J, { t: "天" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 86 },
          type: "number",
          min: "0",
          "aria-label": "日志总量上限 MiB",
          title: "总量上限 MiB",
          ref: o,
          defaultValue: n.logsCapMiB,
          disabled: n.logsCapLocked
        },
        "c" + n.logsCapMiB
      ),
      /* @__PURE__ */ i.jsx(J, { t: "MiB" }),
      /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => {
        var d, m;
        return t.onOps(
          "logs-save",
          (((d = r.current) == null ? void 0 : d.value) ?? "") + ":" + (((m = o.current) == null ? void 0 : m.value) ?? "")
        );
      }, children: "保存保留" }),
      a(
        "logs-prune",
        n.busy === "logs-prune" ? "清理中…" : "立即清理",
        "",
        n.busy === "logs-prune"
      )
    ] }),
    /* @__PURE__ */ i.jsx(G, { t: "出网登记", d: n.egress, state: n.egressState, children: /* @__PURE__ */ i.jsx(J, { t: n.egressTag }) }),
    /* @__PURE__ */ i.jsxs(G, { t: "身份账本", d: n.identity, state: n.identityState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.identityTag }),
      a(
        "identity-list",
        n.busy === "identity-list" ? "读取中…" : "看身份名单",
        "",
        n.busy === "identity-list"
      ),
      a(
        "identity-perms",
        n.busy === "identity-perms" ? "读取中…" : "看权限名单",
        "",
        n.busy === "identity-perms"
      )
    ] }),
    n.identityDetail && /* @__PURE__ */ i.jsx(G, { t: "身份名单", d: n.identityDetail }),
    n.identityPerms && /* @__PURE__ */ i.jsx(G, { t: "权限名单", d: n.identityPerms }),
    /* @__PURE__ */ i.jsx(G, { t: "插件登记", d: n.plugins, state: n.pluginsState, children: /* @__PURE__ */ i.jsx(J, { t: n.pluginsTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "操作台舰队", d: n.fleet, state: n.fleetState, children: /* @__PURE__ */ i.jsx(J, { t: n.fleetTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "操作台日报", d: n.daily, state: n.dailyState, children: /* @__PURE__ */ i.jsx(J, { t: n.dailyTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "操作台待办", d: n.inbox, state: n.inboxState, children: /* @__PURE__ */ i.jsx(J, { t: n.inboxTag }) }),
    /* @__PURE__ */ i.jsxs(G, { t: "企业知识库", d: n.kb, state: n.kbState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.kbTag }),
      a(
        "kb-expiring",
        n.busy === "kb-expiring" ? "读取中…" : "看临期文档",
        "",
        n.busy === "kb-expiring"
      ),
      a(
        "kb-docs",
        n.busy === "kb-docs" ? "读取中…" : "看文档名单",
        "",
        n.busy === "kb-docs"
      )
    ] }),
    n.kbDetail && /* @__PURE__ */ i.jsx(G, { t: "临期文档", d: n.kbDetail }),
    n.kbDocs && /* @__PURE__ */ i.jsx(G, { t: "文档名单", d: n.kbDocs }),
    /* @__PURE__ */ i.jsx(
      G,
      {
        t: "记忆图谱",
        d: n.memoryGraph || "时序图谱状态待读取（记忆分层单通道）",
        state: n.memoryGraphState,
        children: /* @__PURE__ */ i.jsx(J, { t: n.memoryGraphTag || "图谱" })
      }
    ),
    /* @__PURE__ */ i.jsx(G, { t: "操作台账本", d: n.ledger, state: n.ledgerState, children: /* @__PURE__ */ i.jsx(J, { t: n.ledgerTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "技能运行", d: n.skillRun, state: n.skillRunState, children: /* @__PURE__ */ i.jsx(J, { t: n.skillRunTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "例行运行", d: n.routineRun, state: n.routineRunState, children: /* @__PURE__ */ i.jsx(J, { t: n.routineRunTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "主动盯守", d: n.proactive, state: n.proactiveState, children: /* @__PURE__ */ i.jsx(J, { t: n.proactiveTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "审计趋势", d: n.auditTrend, state: n.auditTrendState, children: /* @__PURE__ */ i.jsx(J, { t: n.auditTrendTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "电脑操控", d: n.desktop, children: a(
      "desktop-status",
      n.busy === "desktop-status" ? "读取中…" : "看会话状态",
      "",
      n.busy === "desktop-status"
    ) }),
    n.desktopDetail && /* @__PURE__ */ i.jsx(G, { t: "会话状态", d: n.desktopDetail }),
    /* @__PURE__ */ i.jsx(G, { t: "关于", d: n.about, children: a("copyver", "复制版本") }),
    /* @__PURE__ */ i.jsxs(G, { t: "更新", d: n.update, state: n.updateState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.updateTag }),
      a("check", n.busy === "check" ? "检查中…" : "检查更新", "", n.busy === "check")
    ] }),
    /* @__PURE__ */ i.jsx(G, { t: "学习进化", d: n.learning, state: n.learningState, children: /* @__PURE__ */ i.jsx(J, { t: n.learningTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "进化中心", d: n.evolution, state: n.evolutionState, children: /* @__PURE__ */ i.jsx(J, { t: n.evolutionTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "外部协作与成本路由", d: n.federation, state: n.federationState, children: /* @__PURE__ */ i.jsx(J, { t: n.federationTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "记忆睡眠", d: n.memorySleep, state: n.memorySleepState, children: /* @__PURE__ */ i.jsx(J, { t: n.memorySleepTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "机会风险雷达", d: n.radar, state: n.radarState, children: /* @__PURE__ */ i.jsx(J, { t: n.radarTag }) }),
    /* @__PURE__ */ i.jsx(X1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(
      G,
      {
        t: "故障自愈",
        d: n.selfHeal || "网关/员工运行时/后台进程/连接器健康看护状态待读取",
        state: n.selfHealState,
        children: /* @__PURE__ */ i.jsx(J, { t: n.selfHealTag || "看护" })
      }
    ),
    /* @__PURE__ */ i.jsx(G, { t: "多模态理解", d: n.multimodal || "图 / 屏幕 / 语音 / 视频理解状态待读取（本机识别）", state: n.multimodalState, children: /* @__PURE__ */ i.jsx(J, { t: n.multimodalTag || "多模态" }) }),
    /* @__PURE__ */ i.jsx(G, { t: "企业邮箱", d: n.enterpriseMail || "通用邮箱（IMAP/SMTP）状态待读取", state: n.enterpriseMailState, children: /* @__PURE__ */ i.jsx(J, { t: n.enterpriseMailTag || "邮箱" }) }),
    /* @__PURE__ */ i.jsx(G, { t: "推演与孪生", d: n.twin, state: n.twinState, children: /* @__PURE__ */ i.jsx(J, { t: n.twinTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "迁移与投递", d: n.beSuggestC, state: n.beSuggestCState, children: /* @__PURE__ */ i.jsx(J, { t: n.beSuggestCTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "自我安检", d: n.redteam, state: n.redteamState, children: /* @__PURE__ */ i.jsx(J, { t: n.redteamTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "黄金回归", d: n.golden, state: n.goldenState, children: /* @__PURE__ */ i.jsx(J, { t: n.goldenTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "备份清单", d: n.backupSnap, state: n.backupSnapState, children: /* @__PURE__ */ i.jsx(J, { t: n.backupSnapTag }) }),
    /* @__PURE__ */ i.jsx(G, { t: "浏览器与同步加密", d: n.browserSync, state: n.browserSyncState, children: /* @__PURE__ */ i.jsx(J, { t: n.browserSyncTag }) }),
    /* @__PURE__ */ i.jsxs(G, { t: "备份", d: n.backup, children: [
      a("backup", "立即备份"),
      a("drill", "恢复演练")
    ] }),
    n.backups.map((d) => /* @__PURE__ */ i.jsx(G, { t: "备份 " + d.id, d: d.label, children: n.confirm === "restore:" + d.id ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      a("restore", "确认恢复", d.id),
      a("cancel", "取消")
    ] }) : a("restore-ask", "恢复", d.id) }, d.id)),
    /* @__PURE__ */ i.jsxs(G, { t: "设备", d: n.devices, children: [
      a("pair", "生成配对码"),
      n.pair && /* @__PURE__ */ i.jsx(J, { t: "配对码 " + n.pair })
    ] }),
    n.revokes.map((d) => /* @__PURE__ */ i.jsx(G, { t: "撤销 " + d.name, d: "撤销后该设备立即失效", children: n.confirm === "revoke:" + d.id ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      a("revoke", "确认撤销", d.id),
      a("cancel", "取消")
    ] }) : a("revoke-ask", "撤销", d.id) }, d.id)),
    /* @__PURE__ */ i.jsxs(G, { t: "审计记录", d: n.audit, state: n.auditState, children: [
      /* @__PURE__ */ i.jsx(J, { t: n.auditTag }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          "aria-expanded": s,
          onClick: () => l(!s),
          children: s ? "收起日志" : "查看日志"
        }
      ),
      a("refresh", "刷新")
    ] }),
    (n.auditRows || []).length > 0 && /* @__PURE__ */ i.jsx(
      th,
      {
        ariaLabel: "审计记录表",
        data: n.auditRows,
        getRowId: (d) => d.id,
        filterPlaceholder: "筛选审计动作…",
        pageSize: 5,
        columns: [
          { accessorKey: "at", header: "时间" },
          { accessorKey: "category", header: "类别" },
          { accessorKey: "action", header: "动作" }
        ]
      }
    ),
    s && /* @__PURE__ */ i.jsx(K1, { rows: n.auditLines || [] }),
    /* @__PURE__ */ i.jsx(G, { t: "诊断包", d: "导出日志与版本信息，自动剔除密钥", children: a("diag", "导出诊断包") }),
    !n.backendD || !n.backendD.loaded ? /* @__PURE__ */ i.jsx(
      G,
      {
        t: "后端能力",
        d: (c = n.backendD) != null && c.error ? "五项状态读取失败：" + n.backendD.error : "正在读取文档生成 / 语音 / 数据留存与删除 / 成本异常 / 故障自愈演练状态…",
        state: (u = n.backendD) != null && u.error ? "error" : "loading",
        children: /* @__PURE__ */ i.jsx(J, { t: (f = n.backendD) != null && f.error ? "读取失败" : "读取中" })
      }
    ) : n.backendD.items.map((d) => {
      const m = {
        ready: "就绪",
        degraded: "需关注",
        unavailable: "未就绪",
        not_configured: "未配置",
        not_run: "未运行",
        error: "读取失败"
      }, p = d.tier === "ready" ? "ok" : d.tier === "error" ? "error" : "warning", x = d.count === null ? "计数读不到" : d.count + d.countLabel;
      return /* @__PURE__ */ i.jsxs(
        G,
        {
          t: d.label,
          d: x + " · " + d.detail,
          state: p,
          children: [
            /* @__PURE__ */ i.jsx(J, { t: m[d.tier] || d.tier }),
            d.id === "chaos_drill" && a(
              "chaos-drill",
              n.busy === "chaos-drill" ? "演练中…" : "运行隔离演练",
              "",
              n.busy === "chaos-drill"
            )
          ]
        },
        d.id
      );
    }),
    n.err && /* @__PURE__ */ i.jsx(G, { t: "提示", d: n.err })
  ] });
}
function q1({ snap: e, bridge: t }) {
  const n = e.legacy, [r, o] = h.useState({});
  if (!n) return null;
  const s = "未归属记忆认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ i.jsx(
    fn,
    {
      id: "legacy",
      summary: s,
      snap: e,
      bridge: t,
      defaultOpen: n.items.length > 0 || !!n.error,
      children: /* @__PURE__ */ i.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
          "这些是还没有归属空间的旧记忆。登记后 ",
          n.claimWindowDays,
          " 天内可在此认领； 满 ",
          n.claimWindowDays,
          " 天未认领的，默认不可见（旧视图不再显示），但数据保留、 绝不自动删除。认领到某个空间后，它归该空间所有并恢复可见。"
        ] }),
        n.msg && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: n.msg }),
        n.error ? /* @__PURE__ */ i.jsx(
          On,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onLegacy("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(vn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          !n.spaces.length && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "还没有可认领到的空间，先创建一个空间再回来认领。" }),
          n.items.map((l) => {
            var u;
            const a = l.kind + ":" + l.id, c = n.busyId === a;
            return /* @__PURE__ */ i.jsxs(
              "div",
              {
                className: "set-row",
                style: { alignItems: "flex-start", flexWrap: "wrap" },
                children: [
                  /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
                    /* @__PURE__ */ i.jsx("b", { children: l.preview }),
                    /* @__PURE__ */ i.jsx("small", { children: l.meta }),
                    l.body && /* @__PURE__ */ i.jsx("small", { children: l.body })
                  ] }),
                  /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }, children: [
                    /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)", color: "var(--ink2)" }, children: [
                      "认领到",
                      " ",
                      /* @__PURE__ */ i.jsx(
                        ee,
                        {
                          className: "set-sel",
                          "aria-label": "认领到的空间",
                          disabled: !n.spaces.length || c,
                          value: r[a] ?? ((u = n.spaces[0]) == null ? void 0 : u.spaceId) ?? "",
                          onValueChange: (f) => o({ ...r, [a]: f }),
                          searchable: !0,
                          children: n.spaces.map((f) => /* @__PURE__ */ i.jsx("option", { value: f.spaceId, children: f.name }, f.spaceId))
                        }
                      )
                    ] }),
                    /* @__PURE__ */ i.jsx(
                      "button",
                      {
                        className: "chip",
                        disabled: c || !n.spaces.length,
                        onClick: () => {
                          var f;
                          return t.onLegacy(
                            "claim",
                            l.kind,
                            l.id,
                            r[a] ?? ((f = n.spaces[0]) == null ? void 0 : f.spaceId) ?? ""
                          );
                        },
                        children: c ? "认领中…" : "认领到此空间"
                      }
                    )
                  ] })
                ]
              },
              a
            );
          }),
          n.total > n.items.length && /* @__PURE__ */ i.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
            "共 ",
            n.total,
            " 条，这里先显示 ",
            n.items.length,
            " 条；认领后清单会自动刷新。"
          ] })
        ] }) : /* @__PURE__ */ i.jsx(be, { text: "暂无待认领记忆。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onLegacy("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属记忆。" }) })
    }
  );
}
function Q1({ snap: e, bridge: t }) {
  const n = e.exportClaim, [r, o] = h.useState({});
  if (!n) return null;
  const s = "未归属目标/员工认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ i.jsx(
    fn,
    {
      id: "export-claim",
      summary: s,
      snap: e,
      bridge: t,
      defaultOpen: n.items.length > 0 || !!n.error,
      children: /* @__PURE__ */ i.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
          "这些是还没有显式归属账号的旧目标/员工。登记后 ",
          n.claimWindowDays,
          " 天未认领的 默认不可见（旧视图不再显示），但数据保留、绝不自动删除，仍可在此认领回； 认领给某个账号后归该账号所有。条目所属空间的目标账号须为该空间现成员。"
        ] }),
        n.msg && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: n.msg }),
        n.error ? /* @__PURE__ */ i.jsx(
          On,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onExportClaim("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(vn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsx(i.Fragment, { children: n.items.map((l) => {
          var u;
          const a = l.kind + ":" + l.id, c = n.busyId === a;
          return /* @__PURE__ */ i.jsxs(
            "div",
            {
              className: "set-row",
              style: { alignItems: "flex-start", flexWrap: "wrap" },
              children: [
                /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
                  /* @__PURE__ */ i.jsx("b", { children: l.preview }),
                  /* @__PURE__ */ i.jsx("small", { children: l.meta })
                ] }),
                /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }, children: [
                  /* @__PURE__ */ i.jsxs("label", { style: { fontSize: "var(--fs-13)", color: "var(--ink2)" }, children: [
                    "认领给",
                    " ",
                    /* @__PURE__ */ i.jsx(
                      ee,
                      {
                        className: "set-sel",
                        "aria-label": "认领给的账号",
                        disabled: !n.accounts.length || c,
                        value: r[a] ?? ((u = n.accounts[0]) == null ? void 0 : u.principal) ?? "",
                        onValueChange: (f) => o({ ...r, [a]: f }),
                        searchable: !0,
                        children: n.accounts.map((f) => /* @__PURE__ */ i.jsx("option", { value: f.principal, children: f.principal }, f.principal))
                      }
                    )
                  ] }),
                  /* @__PURE__ */ i.jsx(
                    "button",
                    {
                      className: "chip",
                      disabled: c || !n.accounts.length,
                      onClick: () => {
                        var f;
                        return t.onExportClaim(
                          "claim",
                          l.kind,
                          l.id,
                          r[a] ?? ((f = n.accounts[0]) == null ? void 0 : f.principal) ?? ""
                        );
                      },
                      children: c ? "认领中…" : "认领给此账号"
                    }
                  )
                ] })
              ]
            },
            a
          );
        }) }) : /* @__PURE__ */ i.jsx(be, { text: "暂无待认领目标/员工。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onExportClaim("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属目标/员工。" }) })
    }
  );
}
const Z1 = {
  a: { title: "例行 · 提醒 · 收件箱 · 治理 · 验证", rows: [
    ["routines", "例行程序", "定时例行真列表（新建/启停/手动跑已接后端接口）"],
    ["reminders", "提醒", "待办提醒真列表"],
    ["inbox", "收件箱与通知", "统一收件箱未读汇总"],
    ["governance", "治理状态", "全局暂停/急停状态（急停动作需确认流程，不在此小卡触发）"]
  ] },
  b: { title: "能力 · 记忆 · 知识 · 文件 · 关于 · 系统状态", rows: [
    ["skills", "能力中心", "后端技能真列表（启停/绑定/审计已接后端接口，风险确认走后端门）"],
    ["memory", "记忆", "记忆条目真列表（搜索/分层/决定/导出/遗忘已接后端接口）"],
    ["knowledge", "知识中心", "知识库状态与文档真列表（检索/企业知识已接后端接口）"],
    ["files", "文件", "文件空间真目录（搜索/三库搜索已接后端接口）"],
    ["about", "关于与隐私", "版本与许可证真信息（出站清单已接后端接口）"],
    ["diagnostics", "系统状态", "宿主健康真测量（身份总览已接后端接口）"]
  ] },
  c: { title: "连接 · 操作台 · 白名单 · 备份 · 共享话题 · 支持 · 我的数据 · 运行概况 · 总览 · 自改审查", rows: [
    ["connections", "连接中心", "服务真列表（OAuth/撤销/可见员工/token 连接已接后端接口）"],
    ["ops", "操作台", "今日用量等四数字真汇总（舰队/账本/日报/锁/预算已接后端接口）"],
    ["allowlist", "主机命令白名单", "允许项真列表（新增/回滚需确认流程，已接后端接口）"],
    ["backup", "备份与恢复", "后端备份真状态（立即备份/恢复/迁移包已接后端接口）"],
    ["shared", "共享话题", "多员工共享话题真列表（新建/发言/交接已接后端接口）"],
    ["support", "反馈与支持", "支持工单真列表（提交反馈/关闭工单已接后端接口）"],
    ["mydata", "我的数据", "用量规则真查看（导出/删除预览+确认已接后端接口）"],
    ["operations", "运行概况", "汇总与告警真数据（分析/指标/就绪检查已接后端接口）"],
    ["overview", "总览", "员工名册真数据（动态/待审批/生产预检已接后端接口）"],
    ["selfmod", "自改审查", "自改提案真列表（确认链已接后端接口，不在此小卡批准）"]
  ] },
  d: { title: "保险库 · 时区 · 全局搜索 · 主机健康 · 桌面版 · 设置聚合", rows: [
    ["vault", "保险库（后端凭据库）", "锁定态与掩码条目真查看（锁/解锁/增删/生成密码/掩码导出已接后端接口，完整凭据不在此显示）"],
    ["timezone", "时区与账号设置", "后端时区/语言/摘要/成本路由真查看（保存时区已接后端接口）"]
  ] }
};
function ul({ group: e, snap: t, bridge: n }) {
  const r = t.p35, [o, s] = h.useState(""), [l, a] = h.useState("");
  if (!r) return null;
  const c = r[e], u = Z1[e], f = (m) => c.kind === m && c.text ? /* @__PURE__ */ i.jsx("p", { className: "sub p35-note", role: "status", children: c.text }) : null, d = (m, p = "查看", x = "") => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: !!c.busy,
      "aria-expanded": c.kind === m && !!c.text,
      onClick: () => n.onP35(e, m, x),
      children: c.busy === m ? "读取中…" : p
    }
  );
  return /* @__PURE__ */ i.jsx(fn, { id: "p35" + e, summary: u.title, snap: t, bridge: n, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    u.rows.map(([m, p, x]) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
      /* @__PURE__ */ i.jsx(Je, { label: p, sub: x, children: d(m) }),
      f(m)
    ] }, m)),
    e === "a" && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs(Je, { label: "验证交付清单", sub: "按任务编号查看交付验证项", children: [
        /* @__PURE__ */ i.jsx(
          "input",
          {
            className: "p35-run",
            placeholder: "任务编号",
            "aria-label": "任务编号",
            style: { maxWidth: 150 },
            value: o,
            onChange: (m) => s(m.target.value)
          }
        ),
        d("verification", "查看", o)
      ] }),
      f("verification")
    ] }),
    e === "d" && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs(Je, { label: "全局搜索", sub: "员工/会话/文件/记忆四源真搜索，单源失败明示（历史/收藏/快捷键为本机，未做）", children: [
        /* @__PURE__ */ i.jsx(
          "input",
          {
            className: "p35d-q",
            placeholder: "搜索词",
            "aria-label": "全局搜索词",
            style: { maxWidth: 150 },
            value: l,
            onChange: (m) => a(m.target.value)
          }
        ),
        d("search", "搜索", l)
      ] }),
      f("search"),
      /* @__PURE__ */ i.jsx(Je, { label: "主机健康", sub: "CPU/内存/磁盘/网关真测量（测量不可用显示 —，不伪造数值）", children: d("health") }),
      f("health"),
      /* @__PURE__ */ i.jsx(Je, { label: "桌面版下载", sub: "无后端契约，纯外链（网页端入口；桌面壳/手机端隐藏未做）", children: r.desktop && /* @__PURE__ */ i.jsx("a", { className: "chip", href: r.desktop.url, target: "_blank", rel: "noreferrer", children: r.desktop.label }) }),
      /* @__PURE__ */ i.jsx(Je, { label: "设置聚合", sub: "通知/日期格式/字体/快捷键为本机偏好，无后端同步；版本真查看", children: d("e6") }),
      f("e6")
    ] })
  ] }) });
}
function pg({ group: e, snap: t, bridge: n }) {
  const r = t.ops35, [o, s] = h.useState((r == null ? void 0 : r.forms) ?? {}), [l, a] = h.useState({}), [c, u] = h.useState(null), f = h.useRef((r == null ? void 0 : r.forms) ?? {});
  if (h.useEffect(() => {
    if (!r) return;
    const k = f.current;
    f.current = r.forms, s((S) => {
      let M = S;
      for (const N of Object.keys(r.forms))
        k[N] !== r.forms[N] && S[N] !== r.forms[N] && (M = { ...M, [N]: r.forms[N] });
      return M;
    });
  }, [r]), !r) return null;
  const d = !!r.busy, m = (k, S, M) => {
    const N = n.onP35Ops({ act: k, kind: S, idx: M, forms: o, secrets: l, file: c }), D = () => {
      a({}), u(null);
    };
    N && typeof N.finally == "function" ? N.finally(D) : D();
  }, p = (k, S, M, N) => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: d,
      onClick: () => m(S, M, N),
      children: k
    }
  ), x = (k, S, M = 220) => /* @__PURE__ */ i.jsx(
    "input",
    {
      "data-p35e": k,
      "aria-label": S,
      placeholder: S,
      value: o[k] ?? "",
      style: { maxWidth: M },
      onChange: (N) => s({ ...o, [k]: N.target.value })
    }
  ), w = (k, S, M = 200) => /* @__PURE__ */ i.jsx(
    "input",
    {
      type: "password",
      "data-p35f-secret": k,
      "aria-label": S,
      placeholder: S,
      autoComplete: "off",
      style: { maxWidth: M },
      value: l[k] ?? "",
      onChange: (N) => a({ ...l, [k]: N.target.value })
    }
  ), j = (k) => /* @__PURE__ */ i.jsx("span", { style: {
    display: "flex",
    gap: "var(--spx-6)",
    flexWrap: "wrap",
    justifyContent: "flex-end"
  }, children: k }), v = (k, S, M, N = !1) => /* @__PURE__ */ i.jsx(Je, { label: k, sub: S, children: p("刷新列表", N ? "fload" : "load", M) }), g = (k, S, M) => /* @__PURE__ */ i.jsx(Je, { label: k, sub: S, children: j(M) }), y = (k, S) => {
    const M = r.lists[k];
    return M ? M.length ? M.map((N, D) => /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
      /* @__PURE__ */ i.jsx("div", { className: "tx", children: /* @__PURE__ */ i.jsx("b", { children: N.label }) }),
      j(S(N, D))
    ] }, k + D)) : /* @__PURE__ */ i.jsx(be, { text: "（暂无）" }) : null;
  }, b = r.text ? /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: r.text }) : null, C = r.live ? null : /* @__PURE__ */ i.jsx("p", { className: "sub", children: "原型模式未连接后端：下面的操作按钮点了只会明示未连接， 不会假装成功；连接后端后全部走真接口，危险动作二次/双确认， 凭据输入不留存。" });
  if (e === "e")
    return /* @__PURE__ */ i.jsx(
      fn,
      {
        id: "p35e",
        snap: t,
        bridge: n,
        summary: "可操作 · 提醒/例行/通知/反馈/备份/治理/技能/搜索/共享话题/保险库/连接",
        children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          C,
          v("提醒", "一句话新建（按后端时区解析），列表可删除", "reminders"),
          g("新建提醒", "例如：明天下午3点提醒我开会", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            x("reminderText", "明天下午3点提醒我开会"),
            p("新建提醒", "do", "reminder-create")
          ] })),
          y("reminders", (k, S) => p("删除", "act", "reminders-delete", S)),
          v("例行程序", "启停/手动跑/跳过下次/删除；新建/改名/运行记录在下一卡", "routines"),
          g("全部例行", r.routinesPausedAll ? "当前全部暂停中" : "暂停后例行不自动执行", /* @__PURE__ */ i.jsx(i.Fragment, { children: p(r.routinesPausedAll ? "恢复全部" : "暂停全部", "do", "routines-pause-all") })),
          y("routines", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p(k.enabled ? "停用" : "启用", "act", "routines-toggle", S),
            p("手动跑", "act", "routines-run", S),
            p("跳过下次", "act", "routines-skip", S),
            p("删除", "act", "routines-delete", S)
          ] })),
          v("通知", "确认/全部确认/删除", "notices"),
          g(
            "全部通知",
            "一键确认全部未确认通知",
            p("全部确认", "do", "notices-ack-all")
          ),
          y("notices", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            !k.acked && p("确认", "act", "notices-ack", S),
            p("删除", "act", "notices-delete", S)
          ] })),
          v("收件箱", "消息列表标已读", "inbox"),
          y("inbox", (k, S) => p("标已读", "act", "inbox-read", S)),
          v("反馈与支持", "提交反馈生成后端工单，工单可关闭", "tickets"),
          g("提交反馈", "主题必填，内容可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            x("fbSubject", "反馈主题", 160),
            x("fbBody", "反馈内容", 200),
            p("提交反馈", "do", "feedback")
          ] })),
          y("tickets", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("看详情", "act", "tickets-detail", S),
            k.status !== "closed" && p("关闭", "act", "tickets-close", S)
          ] })),
          g("备份与恢复", "立即备份；恢复最近备份双确认（回退后端数据）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "backup"),
            p("立即备份", "do", "backup-run"),
            p("恢复最近备份", "do", "backup-restore")
          ] })),
          g(
            "时区同步到后端",
            "把本机时区选择（" + r.tzLabel + "）写入后端，提醒/例行按它走",
            p("同步时区", "do", "timezone-sync")
          ),
          g(
            "每日摘要 / 成本路由",
            "账号级开关（只影响自己）：点按即按后端当前状态取反并回读确认",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              p("每日摘要开关", "do", "digest-toggle"),
              p("成本路由开关", "do", "cost-routing-toggle")
            ] })
          ),
          g(
            "权限试算",
            "只读判定能不能做（不建审批单）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              x("permAgent", "员工编号", 110),
              x("permCategory", "类别如filesystem", 135),
              x("permAction", "动作如read", 95),
              p("试算权限", "do", "perm-evaluate")
            ] })
          ),
          g(
            "成员邮箱检查",
            "拼写与允许域名（只建议、不阻断）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              x("memberEmail", "成员邮箱", 160),
              x("memberDomains", "允许域名逗号分隔可空", 160),
              p("检查邮箱", "do", "member-email-check")
            ] })
          ),
          g(
            "按任务用量",
            "当前空间任务用量全量（前50，未定价费用标未知）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              x("usageDays", "天数可空如30", 110),
              p("看任务用量", "do", "usage-by-task")
            ] })
          ),
          y("usageTasks", () => null),
          g(
            "吉祥物状态快照",
            "一次性读后端真实状态（只看得见自己账号下的员工）",
            p("看状态快照", "do", "avatar-snapshot")
          ),
          y("avatarStates", () => null),
          g("治理", "全局暂停/恢复；紧急停止双确认，解除需确认", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "governance"),
            p("全局暂停", "do", "gov-pause"),
            p("恢复执行", "do", "gov-resume"),
            p("紧急停止", "do", "gov-estop"),
            p("解除急停", "do", "gov-estop-clear")
          ] })),
          v("能力中心（技能）", "启停真开关；高危/风险未知启用须确认并复述风险档位", "skills"),
          y("skills", (k, S) => p(k.enabled ? "停用" : "启用", "act", "skills-toggle", S)),
          g("记忆 / 知识 / 文件搜索", "三源真搜索，单源失败明示；记忆与知识结果可删除", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            x("searchQ", "搜索词", 160),
            p("三源搜索", "do", "search")
          ] })),
          y("memory", (k, S) => p("遗忘", "act", "memory-delete", S)),
          y("knowledge", (k, S) => p("删除", "act", "knowledge-delete", S)),
          y("files", () => null),
          v("共享话题", "新建（参与员工逗号分隔）/以参与者身份发言", "shared"),
          g("新建话题", "标题可空，参与员工必填", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            x("sharedTitle", "话题标题", 140),
            x("sharedBots", "参与员工，逗号分隔", 180),
            p("新建话题", "do", "shared-create")
          ] })),
          g("发言", "填发言员工（须为参与者）与内容，再点话题行的发言", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            x("sharedBot", "发言员工", 120),
            x("sharedText", "发言内容", 200)
          ] })),
          y("shared", (k, S) => p("发言", "act", "shared-send", S)),
          g("后端保险库", "锁定需确认；解锁/条目增删/生成密码在下一卡，完整凭据不在此显示", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "vault"),
            p("锁定保险库", "do", "vault-lock")
          ] })),
          v("连接中心", "已连接服务可撤销授权（二次确认）；OAuth/token 连接表单在下一卡", "connections"),
          y("connections", (k, S) => k.connected ? p("撤销连接", "act", "connections-revoke", S) : null),
          /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "剩余项已在下一卡「可操作二」逐项真接（例行新建/白名单/自改批准/ 我的数据删除与下载/保险库条目/连接表单）；E6 本机偏好无后端契约， 仅本机。" }),
          b
        ] })
      }
    );
  const E = [.../* @__PURE__ */ new Set([...r.searchFavs, ...r.searchHistory])];
  return /* @__PURE__ */ i.jsx(
    fn,
    {
      id: "p35f",
      snap: t,
      bridge: n,
      summary: "可操作二 · 例行新建/验证打勾/交接/技能绑定导入/白名单/ops锁预算/自改批准/我的数据/保险库条目/连接表单/全局搜索",
      children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
        C,
        g("新建例行", "名字+时间（自然语言）+要做的事；列表行可改名/看运行记录（先在上一卡刷新例行列表）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("routineName", "例行名字", 140),
          x("routineWhen", "每天早上8点", 140),
          x("routineAction", "要做的事", 200),
          p("新建例行", "fdo", "routine-create")
        ] })),
        g(
          "例行改名/记录",
          "填新名字后点例行行的改名（例行行在上一卡，此处按刷新顺序操作前 8 条）",
          x("routineNewName", "新名字", 140)
        ),
        y("routines", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("改名", "fact", "routines-rename", S),
          p("运行记录", "fact", "routines-runs", S)
        ] })),
        g("验证清单逐条打勾", "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("verRunId", "任务编号", 180),
          p("读取清单", "fdo", "verification-load")
        ] })),
        y("verItems", (k, S) => k.status === "pending" ? p("打勾", "fact", "verItems-check", S) : null),
        g(
          "共享话题交接",
          "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
          x("sharedHandoffTo", "交接给员工", 140)
        ),
        y("shared", (k, S) => p("交接", "fact", "shared-handoff", S)),
        g("技能绑定/解绑/导入", "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("skillEmp", "员工名", 130),
          p("查绑定", "fload", "bindings"),
          x("skillBindId", "技能编号", 130),
          p("查技能绑定", "fdo", "skill-bindings"),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              type: "file",
              "data-p35f-file": !0,
              accept: ".zip,.md,.json",
              "aria-label": "技能文件",
              style: { maxWidth: 180 },
              onChange: (k) => {
                var S;
                return u(((S = k.target.files) == null ? void 0 : S[0]) ?? null);
              }
            }
          ),
          p("导入技能", "fdo", "skill-import")
        ] })),
        y("skills", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("绑定", "fact", "skills-bind", S),
          p("解绑", "fact", "skills-unbind", S)
        ] })),
        y("bindings", () => null),
        g("主机命令白名单", "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("刷新列表", "fload", "allowlist"),
          x("allowId", "条目id如git-status", 150),
          x("allowProgram", "程序如git", 110),
          x("allowSubs", "子命令如status,pull", 150),
          x("allowDesc", "说明", 120),
          p("新增条目", "fdo", "allowlist-add"),
          x("allowVersion", "旧版本名", 150),
          p("回滚", "fdo", "allowlist-rollback")
        ] })),
        y("allowlist", (k, S) => p("删除", "fact", "allowlist-delete", S)),
        g("操作台锁", r.lockText || "先刷新ops读锁状态；未设密码不能锁定", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("刷新ops", "fload", "ops"),
          p("锁定操作台", "fdo", "ops-lock"),
          w("opsUnlockPw", "解锁密码", 150),
          p("解锁", "fdo", "ops-unlock")
        ] })),
        g("设锁密码", "改/解除先填当前密码", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          w("opsCurrentPw", "当前锁密码", 150),
          w("opsNewPw", "新锁密码（至少6位）", 150),
          w("opsNewPw2", "再输一次新密码", 150),
          p("设锁/改密码", "fdo", "ops-set-password"),
          p("解除锁密码", "fdo", "ops-clear-password")
        ] })),
        g("预算/控制", "成本真读；预算超限派活被挡", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("budgetEmp", "员工名/ID", 130),
          x("budgetCost", "费用上限", 110),
          p("设置预算", "fdo", "ops-budget"),
          x("opsControlAction", "pause/resume", 120),
          p("执行控制", "fdo", "ops-control")
        ] })),
        g("余额告警设置", "到上限比例时告警，只告警不自动充值", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("balanceProvider", "余额告警供应商", 130),
          x("balanceCap", "花费上限", 100),
          x("balanceRatio", "告警比例%（0-100）", 130),
          p("设置余额告警", "fdo", "ops-balance")
        ] })),
        g("治理认领/工具名单", "认领真读；工具授予/撤销确认后真触发", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("查认领", "fload", "claims"),
          x("govBot", "员工标识", 130),
          x("govTool", "工具名", 130),
          p("查工具名单", "fdo", "gov-tool-list"),
          p("授予工具", "fdo", "gov-tool-grant"),
          p("撤销工具", "fdo", "gov-tool-revoke")
        ] })),
        y("claims", () => null),
        g(
          "自改批准链",
          "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
          p("刷新提案", "fload", "selfmod")
        ),
        y("selfmod", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("详情", "fact", "selfmod-detail", S),
          p("确认副本测试", "fact", "selfmod-test", S),
          p("确认合入", "fact", "selfmod-promote", S),
          p("回滚", "fact", "selfmod-rollback", S)
        ] })),
        r.diffText ? /* @__PURE__ */ i.jsx(
          J1,
          {
            title: r.diffTitle || "自改提案 diff",
            text: r.diffText
          }
        ) : null,
        g("我的数据导出/下载", "ZIP/JSON/会话/账本CSV/记忆均为后端真数据下载", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("下载ZIP", "fdo", "mydata-export-zip"),
          p("下载JSON", "fdo", "mydata-export-json"),
          p("导出会话", "fdo", "chat-export"),
          p("账本CSV", "fdo", "ledger-export"),
          p("导出记忆", "fdo", "memory-export"),
          p("记忆分层", "fload", "memoryInfo"),
          p("记忆决定", "fload", "memoryDecisions")
        ] })),
        g("删除我的数据（两段）", "先预览（不删除），再打字+双确认才真删；建议先导出备份", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("删除预览", "fdo", "mydata-delete-preview"),
          x("mydataDeleteType", "打字：删除我的数据", 170),
          p("删除我的数据", "fdo", "mydata-delete")
        ] })),
        g("备份迁移包", "口令只发后端不留存，导出文件下载到本机", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          w("bundlePass", "迁移包口令"),
          p("导出迁移包", "fdo", "backup-bundle")
        ] })),
        g("后端保险库条目", "解锁确认；新增登录条目密码只发后端、归属空间右侧选择（不选=所有空间都能用）；生成密码一次显示可清除；强度只评分不保存", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Yd, { snap: r.vaultPick }),
          p("解锁保险库", "fdo", "vault-unlock"),
          p("刷新条目", "fload", "vaultEntries"),
          x("vaultLabel", "条目名称", 130),
          x("vaultUser", "用户名", 130),
          w("vaultEntryPw", "条目密码"),
          p("新增条目", "fdo", "vault-entry-add"),
          p("生成强密码", "fdo", "vault-generate"),
          w("vaultStrengthPw", "测强度的密码"),
          p("测强度", "fdo", "vault-strength"),
          p("掩码导出", "fdo", "vault-export-masked")
        ] })),
        r.secretShown ? g(
          "刚生成的密码（一次显示）",
          "用完立即清除；不存本机、不进日志",
          /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx("code", { children: r.secretShown }),
            p("清除显示", "secret-clear", "")
          ] })
        ) : null,
        y("vaultEntries", (k, S) => p("删除", "fact", "vaultEntries-delete", S)),
        g(
          "连接表单",
          "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
          x("connVisibleBots", "可见员工，逗号分隔", 180)
        ),
        y("connections", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("详情", "fact", "connections-detail", S),
          p("设可见员工", "fact", "connections-visible", S),
          p("OAuth连接", "fact", "connections-oauth", S)
        ] })),
        g("连接 Notion", "凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Yd, { snap: r.connPick }),
          w("notionToken", "Notion 令牌（只写不回显）"),
          p("连Notion", "fdo", "conn-notion")
        ] })),
        g("连接 Slack", "令牌与签名密钥只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          w("slackToken", "Slack 机器人令牌"),
          w("slackSecret", "Slack 签名密钥"),
          p("连 Slack", "fdo", "conn-slack")
        ] })),
        g("连接 WordPress", "应用密码只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("wpSite", "WordPress 站点地址"),
          x("wpUser", "WordPress 用户名"),
          w("wpAppPw", "WordPress 应用密码"),
          p("连 WordPress", "fdo", "conn-wordpress")
        ] })),
        g(
          "工单状态",
          "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
          x("ticketStatus", "in_progress", 130)
        ),
        y("tickets", (k, S) => p("设状态", "fact", "tickets-status", S)),
        g(
          "运行概况真读",
          "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
          p("读取概况", "fload", "overview")
        ),
        g("全局搜索（历史/收藏本机）", "员工/会话/文件/记忆四源真搜索；历史与收藏只存本浏览器", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("globalQ", "全局搜索词", 160),
          /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: d, onClick: () => {
            const k = (o.globalQ ?? "").trim();
            k && s({ ...o, globalQ: k }), m("fdo", "global-search");
          }, children: "执行搜索" })
        ] })),
        E.length ? /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ i.jsx("b", { children: "搜索历史/收藏（本机）" }),
            /* @__PURE__ */ i.jsx("small", { children: E.map((k) => k + (r.searchFavs.includes(k) ? " ★" : "")).join("、") })
          ] }),
          j(E.slice(0, 6).map((k) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
            /* @__PURE__ */ i.jsxs("button", { className: "chip", disabled: d, onClick: () => {
              s({ ...o, globalQ: k }), n.onP35Ops({
                act: "fdo",
                kind: "global-search",
                forms: { ...o, globalQ: k },
                secrets: {},
                file: null
              });
            }, children: [
              "搜「",
              k.slice(0, 12),
              "」"
            ] }),
            p(r.searchFavs.includes(k) ? "取消收藏" : "收藏", "fav", k)
          ] }, k)))
        ] }) : null,
        /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ i.jsx("b", { children: "主机健康（常驻轮询）" }),
            /* @__PURE__ */ i.jsx("small", { className: "p35f-health", children: r.healthText })
          ] }),
          p("立即刷新", "health", "")
        ] }),
        /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "仍未在此做（明示不造假）：E6 本机偏好与桌面下载外链（无后端契约，仅本机/ 外链）；时区改选已自动同步后端（失败会明示）。保险库卡/ 联系人表单与条目编辑在保险库页、例行分享/导入在工作页 定时任务、订阅 OAuth 授权后自动回本页完成。" }),
        b
      ] })
    }
  );
}
function J1({ title: e, text: t }) {
  const [n, r] = h.useState(null), [o, s] = h.useState(!1);
  h.useEffect(() => {
    let a = !1;
    return r(null), s(!1), ES().then((c) => {
      a || r(c.parseDiff(t));
    }).catch(() => {
      a || s(!0);
    }), () => {
      a = !0;
    };
  }, [t]);
  const l = (a) => ({
    display: "block",
    whiteSpace: "pre-wrap",
    wordBreak: "break-all",
    background: a === "add" ? "rgba(46,160,67,.14)" : a === "del" ? "rgba(248,81,73,.14)" : "transparent"
  });
  return /* @__PURE__ */ i.jsx("div", { className: "set-row", "data-diff-view": "selfmod", children: /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { width: "100%" }, children: [
    /* @__PURE__ */ i.jsx("b", { children: e }),
    o ? /* @__PURE__ */ i.jsx("pre", { style: { overflowX: "auto" }, children: t }) : n ? n.length ? n.map((a, c) => /* @__PURE__ */ i.jsxs("div", { style: { marginTop: "var(--sp-2)" }, children: [
      /* @__PURE__ */ i.jsxs("small", { children: [
        a.newName || a.oldName,
        " · +" + a.added + " / -" + a.removed
      ] }),
      /* @__PURE__ */ i.jsx("pre", { style: { overflowX: "auto", margin: 0 }, children: a.hunks.map((u, f) => /* @__PURE__ */ i.jsxs("span", { children: [
        /* @__PURE__ */ i.jsx("span", { style: { display: "block", opacity: 0.65 }, children: u.header }),
        u.lines.map((d, m) => /* @__PURE__ */ i.jsx("span", { style: l(d.kind), children: (d.kind === "add" ? "+" : d.kind === "del" ? "-" : " ") + d.text }, m))
      ] }, f)) })
    ] }, c)) : /* @__PURE__ */ i.jsx("small", { children: "后端未返回 diff 内容。" }) : /* @__PURE__ */ i.jsx("small", { role: "status", children: "diff 解析中…" })
  ] }) });
}
function eP({ code: e }) {
  const [t, n] = h.useState(""), [r, o] = h.useState(!1);
  return h.useEffect(() => {
    let s = !1;
    return n(""), o(!1), ES().then((l) => {
      s || n(l.pairingQrDataUri(e));
    }).catch(() => {
      s || o(!0);
    }), () => {
      s = !0;
    };
  }, [e]), r ? /* @__PURE__ */ i.jsx("small", { role: "status", children: "二维码未加载，手动输入配对码即可。" }) : t ? /* @__PURE__ */ i.jsxs("span", { style: {
    display: "inline-flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "var(--sp-1)"
  }, children: [
    /* @__PURE__ */ i.jsx(
      "img",
      {
        src: t,
        width: 132,
        height: 132,
        alt: "配对码二维码 " + e
      }
    ),
    /* @__PURE__ */ i.jsx("small", { children: "手机扫码读出配对码，或手动输入" })
  ] }) : /* @__PURE__ */ i.jsx("small", { role: "status", children: "二维码生成中…" });
}
function tP({ snap: e, bridge: t }) {
  const n = e.pair;
  if (!n) return null;
  const r = !!n.busy;
  return /* @__PURE__ */ i.jsx(fn, { id: "pair", summary: "手机与设备配对", snap: e, bridge: t, children: /* @__PURE__ */ i.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    n.code ? /* @__PURE__ */ i.jsxs("div", { className: "set-row", style: { flexWrap: "wrap", gap: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { minWidth: 180 }, children: [
        /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-26)", letterSpacing: "var(--spx-6)", fontVariantNumeric: "tabular-nums" }, children: n.code }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          "一次性配对码，约 ",
          n.codeMins,
          " 分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。"
        ] })
      ] }),
      /* @__PURE__ */ i.jsx(eP, { code: n.code }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          disabled: r,
          onClick: () => t.onPair("gen", "", ""),
          children: "重新生成"
        }
      )
    ] }) : /* @__PURE__ */ i.jsx(Je, { label: "生成配对码", sub: "8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。", children: /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        disabled: r,
        onClick: () => t.onPair("gen", "", ""),
        children: n.busy === "gen" ? "生成中…" : "生成配对码"
      }
    ) }),
    /* @__PURE__ */ i.jsx(Je, { label: "输入配对码", sub: "输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。", children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 150, letterSpacing: "var(--spx-3)" },
          "aria-label": "配对码",
          placeholder: "8 位配对码",
          maxLength: 32,
          inputMode: "numeric",
          autoComplete: "one-time-code",
          value: n.claimCode,
          onChange: (o) => t.onPair("claim-input", o.target.value, ""),
          onKeyDown: (o) => {
            o.key === "Enter" && t.onPair("claim", "", "");
          }
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          disabled: r,
          onClick: () => t.onPair("claim", "", ""),
          children: n.busy === "claim" ? "配对中…" : "配对"
        }
      )
    ] }) }),
    n.claimResult && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.claimResult }),
    n.claimError && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.claimError }),
    n.devices === null ? n.busy === "load" ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取已配对设备…", rows: 2 }) : /* @__PURE__ */ i.jsx(be, { text: "已配对设备尚未读取。" }) : n.devices.length ? n.devices.map((o) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
      /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
        /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
          /* @__PURE__ */ i.jsx("b", { children: o.name }),
          o.revoked && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            " ",
            /* @__PURE__ */ i.jsx("span", { className: "vault-badge", children: "已撤销" })
          ] }),
          /* @__PURE__ */ i.jsx("small", { children: o.meta })
        ] }),
        o.revoked ? null : o.canRevoke ? /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            disabled: r,
            style: { background: "var(--danger-bright)", color: "var(--on-accent)", borderColor: "var(--danger-bright)" },
            onClick: () => t.onPair("revoke", o.id, ""),
            children: n.busy === "revoke:" + o.id ? "撤销中…" : "撤销"
          }
        ) : /* @__PURE__ */ i.jsx("span", { className: "sub", children: "仅 Hughes 可撤销" })
      ] }),
      o.binds.map((s) => /* @__PURE__ */ i.jsx(
        Je,
        {
          label: "已绑定员工：" + s.label,
          sub: s.space + " · 设备真实断连/恢复只通知绑定员工",
          children: /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              disabled: r,
              onClick: () => t.onPair("unbind", o.id, s.agentId),
              children: n.busy === "unbind:" + o.id + ":" + s.agentId ? "解绑中…" : "解绑"
            }
          )
        },
        s.agentId
      )),
      !o.revoked && /* @__PURE__ */ i.jsxs("div", { className: "set-row", style: { flexWrap: "wrap" }, children: [
        /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { minWidth: 150 }, children: [
          /* @__PURE__ */ i.jsx("b", { children: "绑定员工到这台设备" }),
          /* @__PURE__ */ i.jsx("small", { children: o.candNote })
        ] }),
        /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }, children: [
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              className: "set-sel",
              style: { maxWidth: 210 },
              "aria-label": "选择要绑定的员工",
              disabled: r || !o.candidates.length,
              value: o.bindSel,
              onValueChange: (s) => t.onPair("bind-sel", o.id, s),
              searchable: !0,
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "选择员工" }),
                o.candidates.map((s) => /* @__PURE__ */ i.jsx("option", { value: s.id, children: s.label }, s.id))
              ]
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              disabled: r || !o.candidates.length,
              onClick: () => t.onPair("bind", o.id, ""),
              children: n.busy === "bind:" + o.id ? "绑定中…" : "绑定"
            }
          )
        ] })
      ] }),
      o.bindMsg && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: o.bindMsg }),
      o.bindError && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: o.bindError })
    ] }, o.id)) : /* @__PURE__ */ i.jsx(be, { text: "暂无已配对设备。手机配对后会出现在这里，可随时撤销。" }),
    n.error && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.error }),
    /* @__PURE__ */ i.jsx(Je, { label: "跨设备同步核对", sub: n.syncText, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onPair("sync", "", ""), children: "核对同步" }) }),
    /* @__PURE__ */ i.jsx(Je, { label: "刷新设备列表", sub: "撤销后该设备令牌立即失效，手机会被挡回配对页。", children: /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        disabled: r,
        onClick: () => t.onPair("load", "", ""),
        children: "刷新"
      }
    ) })
  ] }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("p", { className: "sub", children: "原型模式未连接后端，连接后在这里生成配对码、输入配对码配对、 管理已配对设备，不显示假数据。" }),
    /* @__PURE__ */ i.jsx(Je, { label: "输入配对码", sub: "原型模式未连接，输入与配对按钮已禁用；连接后端后在手机或桌面输入电脑上生成的配对码。", children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 150 },
          "aria-label": "配对码（原型模式未连接）",
          placeholder: "8 位配对码",
          disabled: !0
        }
      ),
      /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: !0, children: "配对" })
    ] }) }),
    /* @__PURE__ */ i.jsxs("div", { className: "set-row", style: { flexWrap: "wrap" }, children: [
      /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { minWidth: 150 }, children: [
        /* @__PURE__ */ i.jsx("b", { children: "绑定员工到设备" }),
        /* @__PURE__ */ i.jsx("small", { children: "原型模式未连接，绑定选择与按钮已禁用；连接后端后在这里把已配对设备绑定到员工，设备断连/恢复只通知绑定员工。" })
      ] }),
      /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
        /* @__PURE__ */ i.jsx(
          ee,
          {
            className: "set-sel",
            style: { maxWidth: 170 },
            "aria-label": "选择要绑定的员工（原型模式未连接）",
            disabled: !0,
            children: /* @__PURE__ */ i.jsx("option", { children: "选择员工" })
          }
        ),
        /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: !0, children: "绑定" })
      ] })
    ] })
  ] }) }) });
}
function nP({ snap: e, bridge: t }) {
  const n = e.pwa;
  return n ? /* @__PURE__ */ i.jsx(fn, { id: "pwa", summary: "安装与离线", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ i.jsx(Je, { label: "安装 JARVIS 到这台设备", sub: n.installText, children: n.installed ? /* @__PURE__ */ i.jsx(J, { t: "已安装" }) : /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        disabled: !n.installable,
        onClick: () => t.onPwa("install"),
        children: "安装"
      }
    ) }),
    /* @__PURE__ */ i.jsx(Je, { label: "网络与后端健康", sub: n.netText, children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: 8, alignItems: "center" }, children: [
      n.updateReady && /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => t.onPwa("reload"),
          children: "刷新使用新版本"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          disabled: !n.online || n.checking,
          onClick: () => t.onPwa("check"),
          children: n.checking ? "核对中…" : "重新核对"
        }
      )
    ] }) })
  ] }) }) : null;
}
function rP({ snap: e, bridge: t }) {
  const n = e.prefs, r = (o, s) => /* @__PURE__ */ i.jsx(
    gS,
    {
      className: "set-btn",
      checked: s,
      onCheckedChange: () => t.onTogglePref(o),
      children: s ? "已开启" : "已关闭"
    }
  );
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx("div", { className: "k", children: "外观" }),
      /* @__PURE__ */ i.jsx(G, { t: "主题", d: "浅色为默认形态，深色为可选外观", children: /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "set-sel",
          "aria-label": "主题",
          value: n.theme || "light",
          onValueChange: (o) => t.onPref("jarvis-theme", o),
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "light", children: "浅色" }),
            /* @__PURE__ */ i.jsx("option", { value: "dark", children: "深色" })
          ]
        }
      ) }),
      /* @__PURE__ */ i.jsx(G, { t: "语言", d: "界面语言", children: /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "set-sel",
          "aria-label": "语言",
          value: n.lang || "zh-CN",
          onValueChange: (o) => t.onPref("jarvis-lang", o),
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "zh-CN", children: "简体中文" }),
            /* @__PURE__ */ i.jsx("option", { value: "en", children: "English" })
          ]
        }
      ) }),
      /* @__PURE__ */ i.jsx(G, { t: "日期格式", d: "通知、生日等日期按此显示", children: /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "set-sel",
          "aria-label": "日期格式",
          value: n.datefmt,
          onValueChange: (o) => t.onPref("jarvis-datefmt", o),
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "iso", children: "2026-12-19（年-月-日）" }),
            /* @__PURE__ */ i.jsx("option", { value: "cn", children: "2026年12月19日" }),
            /* @__PURE__ */ i.jsx("option", { value: "us", children: "12/19/2026（月/日/年）" })
          ]
        }
      ) }),
      /* @__PURE__ */ i.jsx(G, { t: "时区", d: "排期与提醒使用的时区", children: /* @__PURE__ */ i.jsx(
        ee,
        {
          className: "set-sel",
          "aria-label": "时区",
          value: n.tz,
          onValueChange: (o) => t.onPref("jarvis-tz", o),
          children: ["America/Tijuana", "Asia/Shanghai", "Asia/Hong_Kong", "UTC"].map((o) => /* @__PURE__ */ i.jsx("option", { children: o }, o))
        }
      ) }),
      /* @__PURE__ */ i.jsx(G, { t: "界面动画", d: "减少界面动画", children: r("jarvis-reduce-motion", n.motion) }),
      /* @__PURE__ */ i.jsx(G, { t: "吉祥物全动态", d: n.perfTier === "static" ? "减少动画已生效（系统或手动），全动态不覆盖" : n.perfFull ? "已强制全动态，低配也不降帧率/阴影" : n.perfTier === "low" ? "自动分级：当前低配，只降帧率/阴影，不改形象与状态" : "自动分级：当前全动态；开启可强制全动态", children: r("jarvis-perf-full", n.perfFull) })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx("div", { className: "k", children: "通知与输入" }),
      /* @__PURE__ */ i.jsxs(G, { t: "通知提醒", d: "做完了 / 卡住了 / 要你拍板 / 预算提醒", children: [
        /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("search"), children: "搜索" }),
        /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onSimple("notify"), children: "前往通知中心 →" })
      ] }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "push" }),
      /* @__PURE__ */ i.jsx(G, { t: "回车发送", d: "输入框按回车发送消息", children: r("jarvis-enter-send", n.enterSend) }),
      /* @__PURE__ */ i.jsx(G, { t: "快捷键", d: "Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗" })
    ] }),
    /* @__PURE__ */ i.jsx(fn, { id: "point", summary: "指点聊天", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(G, { t: "键盘快捷键唤起", d: "指向屏幕内容时，无需动手即可与 Bot 对话", children: r("jarvis-point-chat", n.pointChat) }),
      /* @__PURE__ */ i.jsx(G, { t: "快捷键组合", d: "唤起后点击任意内容带入聊天框", children: /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "set-sel",
          "aria-label": "指点聊天快捷键",
          value: n.pointCombo,
          onValueChange: (o) => t.onPref("jarvis-point-combo", o),
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "alt-space", children: "Alt + Space" }),
            /* @__PURE__ */ i.jsx("option", { value: "ctrl-space", children: "Ctrl + Space" }),
            /* @__PURE__ */ i.jsx("option", { value: "alt-j", children: "Alt + J" })
          ]
        }
      ) }),
      /* @__PURE__ */ i.jsx(G, { t: "打开指点聊天时发起语音聊天", d: "唤起并点选内容后自动开始语音输入", children: r("jarvis-point-voice", n.pointVoice) }),
      /* @__PURE__ */ i.jsx(G, { t: "试一试", d: "立即打开指点聊天", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("point-open"), children: "打开" }) })
    ] }) }),
    /* @__PURE__ */ i.jsx(fn, { id: "system", summary: "系统", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(Y1, { snap: e, bridge: t }),
      /* @__PURE__ */ i.jsx(G, { t: "版本更新", d: "检查新版本，只检查不自动安装", children: e.live ? /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onOps("check", ""), children: "检查更新" }) : /* @__PURE__ */ i.jsx(J, { t: "未连接" }) }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "plugin" }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "file" })
    ] }) }),
    /* @__PURE__ */ i.jsx(ul, { group: "a", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "b", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "c", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "d", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(pg, { group: "e", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(pg, { group: "f", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(q1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(Q1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(tP, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(nP, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fn, { id: "data", summary: "数据与隐私", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(G, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
      /* @__PURE__ */ i.jsx(G, { t: "清除本机演示数据", d: "清掉本机员工名单与偏好，后端数据不受影响", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("clear-local"), children: "清除" }) })
    ] }) })
  ] });
}
function oP({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-wrap", children: [
    /* @__PURE__ */ i.jsx("nav", { className: "set-nav", children: G1.map(([n, r]) => /* @__PURE__ */ i.jsx(
      "button",
      {
        type: "button",
        className: e.cur === n ? "on" : "",
        onClick: () => t.onGroup(n),
        children: r
      },
      n
    )) }),
    /* @__PURE__ */ i.jsxs("div", { children: [
      e.cur === "general" && /* @__PURE__ */ i.jsx(rP, { snap: e, bridge: t }),
      e.cur === "bot" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(G, { t: "导入 Bot", d: e.live ? "从导出文件导入员工名单到当前空间（同名跳过，不含密钥）" : "从文件导入员工名单（演示模式只存本机）", children: /* @__PURE__ */ i.jsxs("label", { className: "set-btn", children: [
          "导入",
          /* @__PURE__ */ i.jsx(
            "input",
            {
              type: "file",
              accept: ".json",
              hidden: !0,
              onChange: (n) => {
                var o;
                const r = (o = n.target.files) == null ? void 0 : o[0];
                n.target.value = "", r && t.onImport(r);
              }
            }
          )
        ] }) }),
        /* @__PURE__ */ i.jsx(G, { t: "默认模型", d: "新 Bot 使用的模型", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("models"), children: "前往连接模型 →" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "记忆范围", d: "每位 Bot 私有记忆，空间内隔离", children: /* @__PURE__ */ i.jsx(J, { t: "私有" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "定时任务", d: "定时与重复任务", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onSimple("routines"), children: "前往定时任务 →" }) }),
        /* @__PURE__ */ i.jsx("div", { "data-jc-card": "reminder" }),
        /* @__PURE__ */ i.jsx(G, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "员工电脑", d: "在对话右侧看员工电脑画面", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onGo("chat"), children: "查看电脑" }) })
      ] }),
      e.cur === "perm" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(G, { t: "审批", d: e.apprDesc, children: /* @__PURE__ */ i.jsx("span", { id: "apprTierIsland" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "例外名单", d: "对外发送 / 发布、付款、购买、合同、支出、API Key 始终先批准", children: /* @__PURE__ */ i.jsx(J, { t: "恒先问" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "应用权限", d: "已连接应用的授权范围", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("apps"), children: "前往连接应用 →" }) }),
        /* @__PURE__ */ i.jsx(G, { t: "设备", d: "手机与手表等设备配对、绑定与撤销", children: /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            onClick: () => t.onSimple("devices"),
            children: "前往设备管理 →"
          }
        ) })
      ] }),
      e.cur === "vault" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(G, { t: "保险库", d: "登录信息 · 支付 · 联系信息 · 环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("vault"), children: "前往保险库 →" }) }),
        /* @__PURE__ */ i.jsx("div", { "data-jc-card": "ownQuick" })
      ] }),
      e.cur === "usage" && /* @__PURE__ */ i.jsx("div", { className: "set-card", children: /* @__PURE__ */ i.jsx("div", { id: "setUsageIsland" }) })
    ] })
  ] });
}
function uD(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(oP, { snap: t, bridge: n }));
}
var hg = !1, _r, tf, nf, Fl, Al, RS, Ol, rf, of, sf, NS, lf, af, PS, _S;
function lt() {
  if (!hg) {
    hg = !0;
    var e = navigator.userAgent, t = /(?:MSIE.(\d+\.\d+))|(?:(?:Firefox|GranParadiso|Iceweasel).(\d+\.\d+))|(?:Opera(?:.+Version.|.)(\d+\.\d+))|(?:AppleWebKit.(\d+(?:\.\d+)?))|(?:Trident\/\d+\.\d+.*rv:(\d+\.\d+))/.exec(e), n = /(Mac OS X)|(Windows)|(Linux)/.exec(e);
    if (lf = /\b(iPhone|iP[ao]d)/.exec(e), af = /\b(iP[ao]d)/.exec(e), sf = /Android/i.exec(e), PS = /FBAN\/\w+;/i.exec(e), _S = /Mobile/i.exec(e), NS = !!/Win64/.exec(e), t) {
      _r = t[1] ? parseFloat(t[1]) : t[5] ? parseFloat(t[5]) : NaN, _r && document && document.documentMode && (_r = document.documentMode);
      var r = /(?:Trident\/(\d+.\d+))/.exec(e);
      RS = r ? parseFloat(r[1]) + 4 : _r, tf = t[2] ? parseFloat(t[2]) : NaN, nf = t[3] ? parseFloat(t[3]) : NaN, Fl = t[4] ? parseFloat(t[4]) : NaN, Fl ? (t = /(?:Chrome\/(\d+\.\d+))/.exec(e), Al = t && t[1] ? parseFloat(t[1]) : NaN) : Al = NaN;
    } else
      _r = tf = nf = Al = Fl = NaN;
    if (n) {
      if (n[1]) {
        var o = /(?:Mac OS X (\d+(?:[._]\d+)?))/.exec(e);
        Ol = o ? parseFloat(o[1].replace("_", ".")) : !0;
      } else
        Ol = !1;
      rf = !!n[2], of = !!n[3];
    } else
      Ol = rf = of = !1;
  }
}
var cf = {
  /**
   *  Check if the UA is Internet Explorer.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  ie: function() {
    return lt() || _r;
  },
  /**
   * Check if we're in Internet Explorer compatibility mode.
   *
   * @return bool true if in compatibility mode, false if
   * not compatibility mode or not ie
   */
  ieCompatibilityMode: function() {
    return lt() || RS > _r;
  },
  /**
   * Whether the browser is 64-bit IE.  Really, this is kind of weak sauce;  we
   * only need this because Skype can't handle 64-bit IE yet.  We need to remove
   * this when we don't need it -- tracked by #601957.
   */
  ie64: function() {
    return cf.ie() && NS;
  },
  /**
   *  Check if the UA is Firefox.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  firefox: function() {
    return lt() || tf;
  },
  /**
   *  Check if the UA is Opera.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  opera: function() {
    return lt() || nf;
  },
  /**
   *  Check if the UA is WebKit.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  webkit: function() {
    return lt() || Fl;
  },
  /**
   *  For Push
   *  WILL BE REMOVED VERY SOON. Use UserAgent_DEPRECATED.webkit
   */
  safari: function() {
    return cf.webkit();
  },
  /**
   *  Check if the UA is a Chrome browser.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  chrome: function() {
    return lt() || Al;
  },
  /**
   *  Check if the user is running Windows.
   *
   *  @return bool `true' if the user's OS is Windows.
   */
  windows: function() {
    return lt() || rf;
  },
  /**
   *  Check if the user is running Mac OS X.
   *
   *  @return float|bool   Returns a float if a version number is detected,
   *                       otherwise true/false.
   */
  osx: function() {
    return lt() || Ol;
  },
  /**
   * Check if the user is running Linux.
   *
   * @return bool `true' if the user's OS is some flavor of Linux.
   */
  linux: function() {
    return lt() || of;
  },
  /**
   * Check if the user is running on an iPhone or iPod platform.
   *
   * @return bool `true' if the user is running some flavor of the
   *    iPhone OS.
   */
  iphone: function() {
    return lt() || lf;
  },
  mobile: function() {
    return lt() || lf || af || sf || _S;
  },
  nativeApp: function() {
    return lt() || PS;
  },
  android: function() {
    return lt() || sf;
  },
  ipad: function() {
    return lt() || af;
  }
}, iP = cf, sP = !!(typeof window < "u" && window.document && window.document.createElement), lP = {
  canUseDOM: sP
}, aP = lP, IS = aP, TS;
IS.canUseDOM && (TS = document.implementation && document.implementation.hasFeature && // always returns true in newer browsers as per the standard.
// @see http://dom.spec.whatwg.org/#dom-domimplementation-hasfeature
document.implementation.hasFeature("", "") !== !0);
/**
 * Checks if an event is supported in the current execution environment.
 *
 * NOTE: This will not work correctly for non-generic events such as `change`,
 * `reset`, `load`, `error`, and `select`.
 *
 * Borrows from Modernizr.
 *
 * @param {string} eventNameSuffix Event name, e.g. "click".
 * @param {?boolean} capture Check if the capture phase is supported.
 * @return {boolean} True if the event is supported.
 * @internal
 * @license Modernizr 3.0.0pre (Custom Build) | MIT
 */
function cP(e, t) {
  if (!IS.canUseDOM || t && !("addEventListener" in document))
    return !1;
  var n = "on" + e, r = n in document;
  if (!r) {
    var o = document.createElement("div");
    o.setAttribute(n, "return;"), r = typeof o[n] == "function";
  }
  return !r && TS && e === "wheel" && (r = document.implementation.hasFeature("Events.wheel", "3.0")), r;
}
var uP = cP, dP = iP, fP = uP, mg = 10, gg = 40, vg = 800;
function DS(e) {
  var t = 0, n = 0, r = 0, o = 0;
  return "detail" in e && (n = e.detail), "wheelDelta" in e && (n = -e.wheelDelta / 120), "wheelDeltaY" in e && (n = -e.wheelDeltaY / 120), "wheelDeltaX" in e && (t = -e.wheelDeltaX / 120), "axis" in e && e.axis === e.HORIZONTAL_AXIS && (t = n, n = 0), r = t * mg, o = n * mg, "deltaY" in e && (o = e.deltaY), "deltaX" in e && (r = e.deltaX), (r || o) && e.deltaMode && (e.deltaMode == 1 ? (r *= gg, o *= gg) : (r *= vg, o *= vg)), r && !t && (t = r < 1 ? -1 : 1), o && !n && (n = o < 1 ? -1 : 1), {
    spinX: t,
    spinY: n,
    pixelX: r,
    pixelY: o
  };
}
DS.getEventType = function() {
  return dP.firefox() ? "DOMMouseScroll" : fP("wheel") ? "wheel" : "mousewheel";
};
var pP = DS, hP = pP;
const mP = /* @__PURE__ */ qg(hP);
function hs(e) {
  "@babel/helpers - typeof";
  return hs = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, hs(e);
}
function gP(e, t) {
  if (hs(e) != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (hs(r) != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function vP(e) {
  var t = gP(e, "string");
  return hs(t) == "symbol" ? t : t + "";
}
function xP(e, t, n) {
  return (t = vP(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function xg(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function Le(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? xg(Object(n), !0).forEach(function(r) {
      xP(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : xg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function yP(e, t, n, r, o, s = 0) {
  const { width: l, height: a } = Yo(e, t, s), c = Math.min(l, n), u = Math.min(a, r);
  return c > u * o ? {
    width: u * o,
    height: u
  } : {
    width: c,
    height: c / o
  };
}
function wP(e) {
  return e.width > e.height ? e.width / e.naturalWidth : e.height / e.naturalHeight;
}
function ji(e, t, n, r, o = 0) {
  const { width: s, height: l } = Yo(t.width, t.height, o);
  return {
    x: yg(e.x, s, n.width, r),
    y: yg(e.y, l, n.height, r)
  };
}
function yg(e, t, n, r) {
  const o = Math.abs(t * r / 2 - n / 2);
  return lc(e, -o, o);
}
function wg(e, t) {
  return Math.sqrt(Math.pow(e.y - t.y, 2) + Math.pow(e.x - t.x, 2));
}
function Sg(e, t) {
  return Math.atan2(t.y - e.y, t.x - e.x) * 180 / Math.PI;
}
function SP(e, t, n, r, o, s = 0, l = !0) {
  const a = l ? jP : bP, c = Yo(t.width, t.height, s), u = Yo(t.naturalWidth, t.naturalHeight, s), f = {
    x: a(100, ((c.width - n.width / o) / 2 - e.x / o) / c.width * 100),
    y: a(100, ((c.height - n.height / o) / 2 - e.y / o) / c.height * 100),
    width: a(100, n.width / c.width * 100 / o),
    height: a(100, n.height / c.height * 100 / o)
  }, d = Math.round(a(u.width, f.width * u.width / 100)), m = Math.round(a(u.height, f.height * u.height / 100)), p = u.width >= u.height * r ? {
    width: Math.round(m * r),
    height: m
  } : {
    width: d,
    height: Math.round(d / r)
  };
  return {
    croppedAreaPercentages: f,
    croppedAreaPixels: Le(Le({}, p), {}, {
      x: Math.round(a(u.width - p.width, f.x * u.width / 100)),
      y: Math.round(a(u.height - p.height, f.y * u.height / 100))
    })
  };
}
function jP(e, t) {
  return Math.min(e, Math.max(0, t));
}
function bP(e, t) {
  return t;
}
function CP(e, t, n, r, o, s) {
  const l = Yo(t.width, t.height, n), a = lc(r.width / l.width * (100 / e.width), o, s);
  return {
    crop: {
      x: a * l.width / 2 - r.width / 2 - l.width * a * (e.x / 100),
      y: a * l.height / 2 - r.height / 2 - l.height * a * (e.y / 100)
    },
    zoom: a
  };
}
function kP(e, t, n) {
  const r = wP(t);
  return n.height > n.width ? n.height / (e.height * r) : n.width / (e.width * r);
}
function EP(e, t, n = 0, r, o, s) {
  const l = Yo(t.naturalWidth, t.naturalHeight, n), a = lc(kP(e, t, r), o, s), c = r.height > r.width ? r.height / e.height : r.width / e.width;
  return {
    crop: {
      x: ((l.width - e.width) / 2 - e.x) * c,
      y: ((l.height - e.height) / 2 - e.y) * c
    },
    zoom: a
  };
}
function jg(e, t) {
  return {
    x: (t.x + e.x) / 2,
    y: (t.y + e.y) / 2
  };
}
function RP(e) {
  return e * Math.PI / 180;
}
function Yo(e, t, n) {
  const r = RP(n);
  return {
    width: Math.abs(Math.cos(r) * e) + Math.abs(Math.sin(r) * t),
    height: Math.abs(Math.sin(r) * e) + Math.abs(Math.cos(r) * t)
  };
}
function lc(e, t, n) {
  return Math.min(Math.max(e, t), n);
}
function dl(...e) {
  return e.filter((t) => typeof t == "string" && t.length > 0).join(" ").trim();
}
var NP = `.reactEasyCrop_Container {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: hidden;
  user-select: none;
  touch-action: none;
  cursor: move;
  display: flex;
  justify-content: center;
  align-items: center;
}

.reactEasyCrop_Image,
.reactEasyCrop_Video {
  will-change: transform; /* this improves performances and prevent painting issues on iOS Chrome */
  max-width: unset; /* prevent global img/video reset rules from constraining the cropper media */
}

.reactEasyCrop_Contain {
  max-width: 100%;
  max-height: 100%;
  margin: auto;
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  right: 0;
}
.reactEasyCrop_Cover_Horizontal {
  width: 100%;
  height: auto;
}
.reactEasyCrop_Cover_Vertical {
  width: auto;
  height: 100%;
}

.reactEasyCrop_CropArea {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  border: 1px solid rgba(255, 255, 255, 0.5);
  box-sizing: border-box;
  box-shadow: 0 0 0 9999em;
  color: rgba(0, 0, 0, 0.5);
  overflow: hidden;
}

.reactEasyCrop_CropAreaRound {
  border-radius: 50%;
}

.reactEasyCrop_CropAreaGrid::before {
  content: ' ';
  box-sizing: border-box;
  position: absolute;
  border: 1px solid rgba(255, 255, 255, 0.5);
  top: 0;
  bottom: 0;
  left: 33.33%;
  right: 33.33%;
  border-top: 0;
  border-bottom: 0;
}

.reactEasyCrop_CropAreaGrid::after {
  content: ' ';
  box-sizing: border-box;
  position: absolute;
  border: 1px solid rgba(255, 255, 255, 0.5);
  top: 33.33%;
  bottom: 33.33%;
  left: 0;
  right: 0;
  border-left: 0;
  border-right: 0;
}
`;
const PP = 250, _P = 1, IP = 3, TP = 1;
var ac = class Vt extends h.Component {
  constructor(...t) {
    super(...t), this.cropperRef = h.createRef(), this.imageRef = h.createRef(), this.videoRef = h.createRef(), this.containerPosition = {
      x: 0,
      y: 0
    }, this.containerRef = null, this.styleRef = null, this.containerRect = null, this.mediaSize = {
      width: 0,
      height: 0,
      naturalWidth: 0,
      naturalHeight: 0
    }, this.dragStartPosition = {
      x: 0,
      y: 0
    }, this.dragStartCrop = {
      x: 0,
      y: 0
    }, this.gestureZoomStart = 0, this.gestureRotationStart = 0, this.isTouching = !1, this.lastPinchDistance = 0, this.lastPinchRotation = 0, this.rafDragTimeout = null, this.rafPinchTimeout = null, this.wheelTimer = null, this.resizeEmitTimer = null, this.currentDoc = typeof document < "u" ? document : null, this.currentWindow = typeof window < "u" ? window : null, this.resizeObserver = null, this.previousCropSize = null, this.isInitialized = !1, this.dragInteractionSource = null, this.state = {
      cropSize: null,
      hasWheelJustStarted: !1,
      mediaObjectFit: void 0
    }, this.initResizeObserver = () => {
      if (typeof window.ResizeObserver > "u" || !this.containerRef) return;
      let n = !0;
      this.resizeObserver = new window.ResizeObserver((r) => {
        if (n) {
          n = !1;
          return;
        }
        this.computeSizes({ isResizeTriggered: !0 });
      }), this.resizeObserver.observe(this.containerRef);
    }, this.onWindowResize = () => {
      this.computeSizes({ isResizeTriggered: !0 });
    }, this.preventZoomSafari = (n) => n.preventDefault(), this.cleanEvents = () => {
      this.currentDoc && (this.currentDoc.removeEventListener("mousemove", this.onMouseMove), this.currentDoc.removeEventListener("mouseup", this.onDragStopped), this.currentDoc.removeEventListener("touchmove", this.onTouchMove), this.currentDoc.removeEventListener("touchend", this.onDragStopped), this.currentDoc.removeEventListener("gesturechange", this.onGestureChange), this.currentDoc.removeEventListener("gestureend", this.onGestureEnd), this.currentDoc.removeEventListener("scroll", this.onScroll));
    }, this.clearScrollEvent = () => {
      this.containerRef && this.containerRef.removeEventListener("wheel", this.onWheel), this.wheelTimer && clearTimeout(this.wheelTimer);
    }, this.onMediaLoad = () => {
      const n = this.computeSizes();
      n && (this.previousCropSize = n, this.emitCropData(), this.setInitialCrop(n), this.isInitialized = !0), this.props.onMediaLoaded && this.props.onMediaLoaded(this.mediaSize);
    }, this.setInitialCrop = (n) => {
      if (this.props.initialCroppedAreaPercentages) {
        const { crop: r, zoom: o } = CP(this.props.initialCroppedAreaPercentages, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      } else if (this.props.initialCroppedAreaPixels) {
        const { crop: r, zoom: o } = EP(this.props.initialCroppedAreaPixels, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      }
    }, this.computeSizes = ({ isResizeTriggered: n = !1 } = {}) => {
      const r = this.imageRef.current || this.videoRef.current;
      if (r && this.containerRef) {
        var o, s, l, a, c, u;
        this.containerRect = this.containerRef.getBoundingClientRect(), this.saveContainerPosition();
        const d = this.containerRect.width / this.containerRect.height, m = ((o = this.imageRef.current) === null || o === void 0 ? void 0 : o.naturalWidth) || ((s = this.videoRef.current) === null || s === void 0 ? void 0 : s.videoWidth) || 0, p = ((l = this.imageRef.current) === null || l === void 0 ? void 0 : l.naturalHeight) || ((a = this.videoRef.current) === null || a === void 0 ? void 0 : a.videoHeight) || 0, x = r.offsetWidth < m || r.offsetHeight < p, w = m / p;
        let j;
        if (x) {
          var f;
          switch ((f = this.state.mediaObjectFit) !== null && f !== void 0 ? f : this.getObjectFit()) {
            default:
            case "contain":
              j = d > w ? {
                width: this.containerRect.height * w,
                height: this.containerRect.height
              } : {
                width: this.containerRect.width,
                height: this.containerRect.width / w
              };
              break;
            case "horizontal-cover":
              j = {
                width: this.containerRect.width,
                height: this.containerRect.width / w
              };
              break;
            case "vertical-cover":
              j = {
                width: this.containerRect.height * w,
                height: this.containerRect.height
              };
              break;
          }
        } else j = {
          width: r.offsetWidth,
          height: r.offsetHeight
        };
        this.mediaSize = Le(Le({}, j), {}, {
          naturalWidth: m,
          naturalHeight: p
        }), this.props.setMediaSize && this.props.setMediaSize(this.mediaSize);
        const v = this.props.cropSize ? this.props.cropSize : yP(this.mediaSize.width, this.mediaSize.height, this.containerRect.width, this.containerRect.height, this.props.aspect, this.props.rotation);
        return (((c = this.state.cropSize) === null || c === void 0 ? void 0 : c.height) !== v.height || ((u = this.state.cropSize) === null || u === void 0 ? void 0 : u.width) !== v.width) && this.props.onCropSizeChange && this.props.onCropSizeChange(v), this.setState({ cropSize: v }, () => this.recomputeCropPosition({ isResizeTriggered: n })), this.props.setCropSize && this.props.setCropSize(v), v;
      }
    }, this.saveContainerPosition = () => {
      if (this.containerRef) {
        const n = this.containerRef.getBoundingClientRect();
        this.containerPosition = {
          x: n.left,
          y: n.top
        };
      }
    }, this.onMouseDown = (n) => {
      this.currentDoc && (n.preventDefault(), this.currentDoc.addEventListener("mousemove", this.onMouseMove), this.currentDoc.addEventListener("mouseup", this.onDragStopped), this.saveContainerPosition(), this.onDragStart(Vt.getMousePoint(n), "mouse"));
    }, this.onMouseMove = (n) => this.onDrag(Vt.getMousePoint(n)), this.onScroll = (n) => {
      this.currentDoc && (n.preventDefault(), this.saveContainerPosition());
    }, this.onTouchStart = (n) => {
      this.currentDoc && (this.isTouching = !0, !(this.props.onTouchRequest && !this.props.onTouchRequest(n)) && (this.currentDoc.addEventListener("touchmove", this.onTouchMove, { passive: !1 }), this.currentDoc.addEventListener("touchend", this.onDragStopped), this.saveContainerPosition(), n.touches.length === 2 ? this.onPinchStart(n) : n.touches.length === 1 && this.onDragStart(Vt.getTouchPoint(n.touches[0]), "touch")));
    }, this.onTouchMove = (n) => {
      n.preventDefault(), n.touches.length === 2 ? this.onPinchMove(n) : n.touches.length === 1 && this.onDrag(Vt.getTouchPoint(n.touches[0]));
    }, this.onGestureStart = (n) => {
      this.currentDoc && (n.preventDefault(), this.currentDoc.addEventListener("gesturechange", this.onGestureChange), this.currentDoc.addEventListener("gestureend", this.onGestureEnd), this.gestureZoomStart = this.props.zoom, this.gestureRotationStart = this.props.rotation);
    }, this.onGestureChange = (n) => {
      if (n.preventDefault(), this.isTouching) return;
      const r = Vt.getMousePoint(n), o = this.gestureZoomStart - 1 + n.scale;
      if (this.setNewZoom(o, r, { shouldUpdatePosition: !0 }), this.props.onRotationChange) {
        const s = this.gestureRotationStart + n.rotation;
        this.props.onRotationChange(s);
      }
    }, this.onGestureEnd = (n) => {
      this.cleanEvents();
    }, this.onDragStart = ({ x: n, y: r }, o) => {
      var s, l;
      this.dragStartPosition = {
        x: n,
        y: r
      }, this.dragStartCrop = Le({}, this.props.crop), this.dragInteractionSource = o, (s = (l = this.props).onInteractionStart) === null || s === void 0 || s.call(l, { source: o });
    }, this.onDrag = ({ x: n, y: r }) => {
      this.currentWindow && (this.rafDragTimeout && this.currentWindow.cancelAnimationFrame(this.rafDragTimeout), this.rafDragTimeout = this.currentWindow.requestAnimationFrame(() => {
        if (!this.state.cropSize || n === void 0 || r === void 0) return;
        const o = n - this.dragStartPosition.x, s = r - this.dragStartPosition.y, l = {
          x: this.dragStartCrop.x + o,
          y: this.dragStartCrop.y + s
        }, a = this.props.restrictPosition ? ji(l, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : l;
        this.props.onCropChange(a);
      }));
    }, this.onDragStopped = () => {
      var n, r, o;
      this.isTouching = !1, this.cleanEvents(), this.emitCropData(), (n = (r = this.props).onInteractionEnd) === null || n === void 0 || n.call(r, { source: (o = this.dragInteractionSource) !== null && o !== void 0 ? o : "mouse" }), this.dragInteractionSource = null;
    }, this.onWheel = (n) => {
      if (!this.currentWindow || this.props.onWheelRequest && !this.props.onWheelRequest(n)) return;
      n.preventDefault();
      const r = Vt.getMousePoint(n), { pixelY: o } = mP(n), s = this.props.zoom - o * this.props.zoomSpeed / 200;
      this.setNewZoom(s, r, { shouldUpdatePosition: !0 }), this.state.hasWheelJustStarted || this.setState({ hasWheelJustStarted: !0 }, () => {
        var l, a;
        return (l = (a = this.props).onInteractionStart) === null || l === void 0 ? void 0 : l.call(a, { source: "wheel" });
      }), this.wheelTimer && clearTimeout(this.wheelTimer), this.wheelTimer = this.currentWindow.setTimeout(() => this.setState({ hasWheelJustStarted: !1 }, () => {
        var l, a;
        return (l = (a = this.props).onInteractionEnd) === null || l === void 0 ? void 0 : l.call(a, { source: "wheel" });
      }), 250);
    }, this.getPointOnContainer = ({ x: n, y: r }, o) => {
      if (!this.containerRect) throw new Error("The Cropper is not mounted");
      return {
        x: this.containerRect.width / 2 - (n - o.x),
        y: this.containerRect.height / 2 - (r - o.y)
      };
    }, this.getPointOnMedia = ({ x: n, y: r }) => {
      const { crop: o, zoom: s } = this.props;
      return {
        x: (n + o.x) / s,
        y: (r + o.y) / s
      };
    }, this.setNewZoom = (n, r, { shouldUpdatePosition: o = !0 } = {}) => {
      if (!this.state.cropSize || !this.props.onZoomChange) return;
      const s = lc(n, this.props.minZoom, this.props.maxZoom);
      if (o) {
        const l = this.getPointOnContainer(r, this.containerPosition), a = this.getPointOnMedia(l), c = {
          x: a.x * s - l.x,
          y: a.y * s - l.y
        }, u = this.props.restrictPosition ? ji(c, this.mediaSize, this.state.cropSize, s, this.props.rotation) : c;
        this.props.onCropChange(u);
      }
      this.props.onZoomChange(s);
    }, this.getCropData = () => this.state.cropSize ? SP(this.props.restrictPosition ? ji(this.props.crop, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : this.props.crop, this.mediaSize, this.state.cropSize, this.getAspect(), this.props.zoom, this.props.rotation, this.props.restrictPosition) : null, this.emitCropData = () => {
      this.resizeEmitTimer && (clearTimeout(this.resizeEmitTimer), this.resizeEmitTimer = null);
      const n = this.getCropData();
      if (!n) return;
      const { croppedAreaPercentages: r, croppedAreaPixels: o } = n;
      this.props.onCropComplete && this.props.onCropComplete(r, o), this.props.onCropAreaChange && this.props.onCropAreaChange(r, o);
    }, this.emitCropAreaChange = () => {
      const n = this.getCropData();
      if (!n) return;
      const { croppedAreaPercentages: r, croppedAreaPixels: o } = n;
      this.props.onCropAreaChange && this.props.onCropAreaChange(r, o);
    }, this.recomputeCropPosition = ({ isResizeTriggered: n = !1 } = {}) => {
      var r, o;
      if (!this.state.cropSize) return;
      let s = this.props.crop;
      if (this.isInitialized && (!((r = this.previousCropSize) === null || r === void 0) && r.width) && (!((o = this.previousCropSize) === null || o === void 0) && o.height) && (Math.abs(this.previousCropSize.width - this.state.cropSize.width) > 1e-6 || Math.abs(this.previousCropSize.height - this.state.cropSize.height) > 1e-6)) {
        const a = this.state.cropSize.width / this.previousCropSize.width, c = this.state.cropSize.height / this.previousCropSize.height;
        s = {
          x: this.props.crop.x * a,
          y: this.props.crop.y * c
        };
      }
      const l = this.props.restrictPosition ? ji(s, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : s;
      this.previousCropSize = this.state.cropSize, this.props.onCropChange(l), n ? this.debouncedEmitCropData() : this.emitCropData();
    }, this.debouncedEmitCropData = () => {
      this.currentWindow && (this.resizeEmitTimer && clearTimeout(this.resizeEmitTimer), this.resizeEmitTimer = this.currentWindow.setTimeout(() => {
        this.emitCropData();
      }, PP));
    }, this.onKeyDown = (n) => {
      const { crop: r, onCropChange: o, keyboardStep: s, zoom: l, rotation: a } = this.props;
      let c = s;
      if (!this.state.cropSize) return;
      n.shiftKey && (c *= 0.2);
      let u = Le({}, r);
      switch (n.key) {
        case "ArrowUp":
          u.y -= c, n.preventDefault();
          break;
        case "ArrowDown":
          u.y += c, n.preventDefault();
          break;
        case "ArrowLeft":
          u.x -= c, n.preventDefault();
          break;
        case "ArrowRight":
          u.x += c, n.preventDefault();
          break;
        default:
          return;
      }
      if (this.props.restrictPosition && (u = ji(u, this.mediaSize, this.state.cropSize, l, a)), !n.repeat) {
        var f, d;
        (f = (d = this.props).onInteractionStart) === null || f === void 0 || f.call(d, { source: "keyboard" });
      }
      o(u);
    }, this.onKeyUp = (n) => {
      var r, o;
      switch (n.key) {
        case "ArrowUp":
        case "ArrowDown":
        case "ArrowLeft":
        case "ArrowRight":
          n.preventDefault();
          break;
        default:
          return;
      }
      this.emitCropData(), (r = (o = this.props).onInteractionEnd) === null || r === void 0 || r.call(o, { source: "keyboard" });
    };
  }
  componentDidMount() {
    !this.currentDoc || !this.currentWindow || (this.containerRef && (this.containerRef.ownerDocument && (this.currentDoc = this.containerRef.ownerDocument), this.currentDoc.defaultView && (this.currentWindow = this.currentDoc.defaultView), this.initResizeObserver(), typeof window.ResizeObserver > "u" && this.currentWindow.addEventListener("resize", this.onWindowResize), this.props.zoomWithScroll && this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }), this.containerRef.addEventListener("gesturestart", this.onGestureStart)), this.currentDoc.addEventListener("scroll", this.onScroll), this.props.disableAutomaticStylesInjection || (this.styleRef = this.currentDoc.createElement("style"), this.styleRef.setAttribute("type", "text/css"), this.props.nonce && this.styleRef.setAttribute("nonce", this.props.nonce), this.styleRef.innerHTML = NP, this.currentDoc.head.appendChild(this.styleRef)), this.imageRef.current && this.imageRef.current.complete && this.onMediaLoad(), this.props.setImageRef && this.props.setImageRef(this.imageRef), this.props.setVideoRef && this.props.setVideoRef(this.videoRef), this.props.setCropperRef && this.props.setCropperRef(this.cropperRef));
  }
  componentWillUnmount() {
    var t;
    if (!(!this.currentDoc || !this.currentWindow)) {
      if (typeof window.ResizeObserver > "u" && this.currentWindow.removeEventListener("resize", this.onWindowResize), (t = this.resizeObserver) === null || t === void 0 || t.disconnect(), this.resizeEmitTimer && clearTimeout(this.resizeEmitTimer), this.containerRef && this.containerRef.removeEventListener("gesturestart", this.preventZoomSafari), this.styleRef) {
        var n;
        (n = this.styleRef.parentNode) === null || n === void 0 || n.removeChild(this.styleRef);
      }
      this.cleanEvents(), this.props.zoomWithScroll && this.clearScrollEvent();
    }
  }
  componentDidUpdate(t) {
    var n, r, o, s, l, a, c, u;
    if (t.rotation !== this.props.rotation ? (this.computeSizes(), this.recomputeCropPosition()) : t.aspect !== this.props.aspect ? this.computeSizes() : t.objectFit !== this.props.objectFit ? this.computeSizes() : t.zoom !== this.props.zoom ? this.recomputeCropPosition() : ((n = t.cropSize) === null || n === void 0 ? void 0 : n.height) !== ((r = this.props.cropSize) === null || r === void 0 ? void 0 : r.height) || ((o = t.cropSize) === null || o === void 0 ? void 0 : o.width) !== ((s = this.props.cropSize) === null || s === void 0 ? void 0 : s.width) ? this.computeSizes() : (((l = t.crop) === null || l === void 0 ? void 0 : l.x) !== ((a = this.props.crop) === null || a === void 0 ? void 0 : a.x) || ((c = t.crop) === null || c === void 0 ? void 0 : c.y) !== ((u = this.props.crop) === null || u === void 0 ? void 0 : u.y)) && this.emitCropAreaChange(), t.zoomWithScroll !== this.props.zoomWithScroll && this.containerRef && (this.props.zoomWithScroll ? this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }) : this.clearScrollEvent()), t.video !== this.props.video) {
      var f;
      (f = this.videoRef.current) === null || f === void 0 || f.load();
    }
    const d = this.getObjectFit();
    d !== this.state.mediaObjectFit && this.setState({ mediaObjectFit: d }, this.computeSizes);
  }
  getAspect() {
    const { cropSize: t, aspect: n } = this.props;
    return t ? t.width / t.height : n;
  }
  getObjectFit() {
    if (this.props.objectFit === "cover") {
      if ((this.imageRef.current || this.videoRef.current) && this.containerRef) {
        var t, n, r, o;
        this.containerRect = this.containerRef.getBoundingClientRect();
        const s = this.containerRect.width / this.containerRect.height;
        return (((t = this.imageRef.current) === null || t === void 0 ? void 0 : t.naturalWidth) || ((n = this.videoRef.current) === null || n === void 0 ? void 0 : n.videoWidth) || 0) / (((r = this.imageRef.current) === null || r === void 0 ? void 0 : r.naturalHeight) || ((o = this.videoRef.current) === null || o === void 0 ? void 0 : o.videoHeight) || 0) < s ? "horizontal-cover" : "vertical-cover";
      }
      return "horizontal-cover";
    }
    return this.props.objectFit;
  }
  onPinchStart(t) {
    const n = Vt.getTouchPoint(t.touches[0]), r = Vt.getTouchPoint(t.touches[1]);
    this.lastPinchDistance = wg(n, r), this.lastPinchRotation = Sg(n, r), this.onDragStart(jg(n, r), "touch");
  }
  onPinchMove(t) {
    if (!this.currentDoc || !this.currentWindow) return;
    const n = Vt.getTouchPoint(t.touches[0]), r = Vt.getTouchPoint(t.touches[1]), o = jg(n, r);
    this.onDrag(o), this.rafPinchTimeout && this.currentWindow.cancelAnimationFrame(this.rafPinchTimeout), this.rafPinchTimeout = this.currentWindow.requestAnimationFrame(() => {
      const s = wg(n, r), l = this.props.zoom * (s / this.lastPinchDistance);
      this.setNewZoom(l, o, { shouldUpdatePosition: !1 }), this.lastPinchDistance = s;
      const a = Sg(n, r), c = this.props.rotation + (a - this.lastPinchRotation);
      this.props.onRotationChange && this.props.onRotationChange(c), this.lastPinchRotation = a;
    });
  }
  render() {
    var t;
    const { image: n, video: r, mediaProps: o, cropperProps: s, transform: l, crop: { x: a, y: c }, rotation: u, zoom: f, cropShape: d, showGrid: m, roundCropAreaPixels: p, style: { containerStyle: x, cropAreaStyle: w, mediaStyle: j }, classes: { containerClassName: v, cropAreaClassName: g, mediaClassName: y } } = this.props, b = (t = this.state.mediaObjectFit) !== null && t !== void 0 ? t : this.getObjectFit();
    return /* @__PURE__ */ h.createElement("div", {
      onMouseDown: this.onMouseDown,
      onTouchStart: this.onTouchStart,
      ref: (C) => this.containerRef = C,
      "data-testid": "container",
      style: x,
      className: dl("reactEasyCrop_Container", v)
    }, n ? /* @__PURE__ */ h.createElement("img", Le(Le({
      alt: "",
      className: dl("reactEasyCrop_Image", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", y)
    }, o), {}, {
      src: n,
      ref: this.imageRef,
      style: Le(Le({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${f})` }),
      onLoad: this.onMediaLoad
    })) : r && /* @__PURE__ */ h.createElement("video", Le(Le({
      autoPlay: !0,
      playsInline: !0,
      loop: !0,
      muted: !0,
      className: dl("reactEasyCrop_Video", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", y)
    }, o), {}, {
      ref: this.videoRef,
      onLoadedMetadata: this.onMediaLoad,
      style: Le(Le({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${f})` }),
      controls: !1
    }), (Array.isArray(r) ? r : [{ src: r }]).map((C) => /* @__PURE__ */ h.createElement("source", Le({ key: C.src }, C)))), this.state.cropSize && /* @__PURE__ */ h.createElement("div", Le({
      ref: this.cropperRef,
      style: Le(Le({}, w), {}, {
        width: p ? Math.round(this.state.cropSize.width) : this.state.cropSize.width,
        height: p ? Math.round(this.state.cropSize.height) : this.state.cropSize.height
      }),
      tabIndex: 0,
      onKeyDown: this.onKeyDown,
      onKeyUp: this.onKeyUp,
      "data-testid": "cropper",
      className: dl("reactEasyCrop_CropArea", d === "round" && "reactEasyCrop_CropAreaRound", m && "reactEasyCrop_CropAreaGrid", g)
    }, s)));
  }
};
ac.defaultProps = {
  zoom: 1,
  rotation: 0,
  aspect: 4 / 3,
  maxZoom: IP,
  minZoom: _P,
  cropShape: "rect",
  objectFit: "contain",
  showGrid: !0,
  style: {},
  classes: {},
  mediaProps: {},
  cropperProps: {},
  zoomSpeed: 1,
  restrictPosition: !0,
  zoomWithScroll: !0,
  keyboardStep: TP
};
ac.getMousePoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
ac.getTouchPoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
var DP = ac;
function MP(e) {
  const t = Math.round(Math.min(e.width, e.height));
  return Math.max(64, Math.min(512, t || 512));
}
const FP = 20 * 1024 * 1024, AP = ["image/png", "image/jpeg", "image/webp"];
async function MS(e, t, n) {
  const r = new Image();
  await new Promise((l, a) => {
    r.onload = () => l(), r.onerror = () => a(new Error("图片读取失败，换一张试试")), r.src = e;
  });
  const o = document.createElement("canvas");
  o.width = n, o.height = n;
  const s = o.getContext("2d");
  if (!s) throw new Error("当前浏览器不支持图片裁剪");
  return s.fillStyle = "#ffffff", s.fillRect(0, 0, n, n), s.drawImage(
    r,
    t.x,
    t.y,
    t.width,
    t.height,
    0,
    0,
    n,
    n
  ), o;
}
async function OP(e, t) {
  const n = MP(t), r = await MS(e, t, n), o = await new Promise((l) => r.toBlob(l, "image/webp", 0.85));
  if (o && o.type === "image/webp")
    return new File([o], "avatar.webp", { type: "image/webp" });
  const s = await new Promise((l) => r.toBlob(l, "image/jpeg", 0.88));
  if (!s) throw new Error("图片压缩失败，换一张试试");
  return new File([s], "avatar.jpg", { type: "image/jpeg" });
}
function LP({ file: e, onCancel: t, onConfirm: n }) {
  const [r, o] = h.useState(""), [s, l] = h.useState({ x: 0, y: 0 }), [a, c] = h.useState(1), [u, f] = h.useState(null), [d, m] = h.useState(""), [p, x] = h.useState(""), [w, j] = h.useState(!1), v = h.useRef(!0);
  h.useEffect(() => {
    v.current = !0;
    const y = URL.createObjectURL(e);
    return o(y), () => {
      v.current = !1, URL.revokeObjectURL(y);
    };
  }, [e]), h.useEffect(() => {
    if (!r || !u) return;
    let y = !1;
    return MS(r, u, 128).then((b) => {
      !y && v.current && m(b.toDataURL("image/webp", 0.8));
    }).catch(() => {
    }), () => {
      y = !0;
    };
  }, [r, u]);
  async function g() {
    if (!(w || !r || !u)) {
      j(!0), x("");
      try {
        const y = await OP(r, u);
        await n(y);
      } catch (y) {
        v.current && (x(String((y == null ? void 0 : y.message) ?? y)), j(!1));
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor", role: "group", "aria-label": "编辑头像图片", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor-head", children: [
      /* @__PURE__ */ i.jsx("b", { children: "裁剪头像" }),
      /* @__PURE__ */ i.jsx("span", { children: "拖动平移，滚轮或滑杆缩放，圆形内就是最终头像" })
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "jc-avatar-stage", children: r ? /* @__PURE__ */ i.jsx(
      DP,
      {
        image: r,
        crop: s,
        zoom: a,
        aspect: 1,
        cropShape: "round",
        showGrid: !1,
        minZoom: 1,
        maxZoom: 3,
        disableAutomaticStylesInjection: !0,
        onCropChange: l,
        onZoomChange: c,
        onCropComplete: (y, b) => f(b),
        cropperProps: { "aria-label": "头像裁剪区，可拖动平移" }
      }
    ) : null }),
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-controls", children: [
      d ? /* @__PURE__ */ i.jsx(
        "img",
        {
          className: "jc-avatar-preview",
          src: d,
          alt: "圆形头像预览",
          width: 56,
          height: 56
        }
      ) : /* @__PURE__ */ i.jsx(
        "span",
        {
          className: "jc-avatar-preview jc-avatar-preview-empty",
          "aria-hidden": "true"
        }
      ),
      /* @__PURE__ */ i.jsxs("label", { className: "jc-avatar-zoom", children: [
        "缩放",
        /* @__PURE__ */ i.jsx(
          "input",
          {
            type: "range",
            min: 1,
            max: 3,
            step: 0.01,
            value: a,
            "aria-label": "头像缩放",
            onChange: (y) => c(Number(y.target.value))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: w,
          onClick: () => {
            l({ x: 0, y: 0 }), c(1);
          },
          children: "重置"
        }
      )
    ] }),
    p ? /* @__PURE__ */ i.jsx("div", { className: "mh-note", role: "alert", children: p }) : null,
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-actions", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-g",
          disabled: w,
          onClick: t,
          children: "取消"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          disabled: w || !u,
          onClick: g,
          children: w ? "上传中…" : "使用这张头像"
        }
      )
    ] })
  ] });
}
const zP = "付款 / 购买 / 合同 / 支出 / API Key 是保留边界，始终需 Hughes 确认，不在「全部开放」范围内，不得擅自放宽";
function $P(e, t) {
  const n = "保留边界：" + zP + "。敏感类：对外发送 / 发布始终先经你批准。" + (t ? "权限与审批保存到真实后端。" : "演示模式只保存选择，不真实放行。");
  return (e || "").indexOf("全部开放") === 0 ? "已选全部开放：保留边界与敏感类以外的动作不再逐项等你审批，直接执行。" + n : "审批规则决定动作执行前要不要等你批准；权限方案决定它能做什么，两者分开设置。" + n;
}
function VP(e) {
  return /全部开放/.test(e) ? "全部开放（当前环境实际支持的权限；保留边界仍需确认）" : /只读/.test(e) ? "安全默认（只读与拟稿优先）" : "可执行本地工具，重要动作先批准";
}
function BP(e) {
  return e = e || "", e.indexOf("全部开放") === 0 ? "全部开放" : e.indexOf("全部动作") === 0 ? "全部动作先批" : e.indexOf("重要动作") === 0 ? "重要动作先批" : "保留边界始终确认";
}
function HP(e) {
  const t = String(e || "").match(/已关闭：([^）)]+)/);
  return t ? t[1].split(/[、,，]/).map((n) => n.trim()).filter(Boolean) : [];
}
function UP(e) {
  return e.length ? "全部可用（已关闭：" + e.join("、") + "）" : "全部可用";
}
function Ll(e) {
  return !!e && typeof e == "object" && !Array.isArray(e);
}
function Er(e, t = "") {
  return typeof e == "string" && e ? e : t;
}
function bi(e) {
  return Array.isArray(e) ? e.filter((t) => typeof t == "string") : [];
}
function FS(e) {
  const t = {
    version: 1,
    identity: { position: "", collaboration_role: "member", is_chief: !1 },
    model_memory: { provider_id: "", memory: { private: !0, department_shared: !1, space_knowledge: !1, company_knowledge: !1 } },
    skills_tools: {
      disabled_skills: [],
      disabled_apps: [],
      plugins_enabled: !0,
      mcp_enabled: !0,
      tool_categories: { browser: !0, computer: !0, terminal: !1, files: !0, mcp: !0, plugins: !0 }
    },
    security: {
      permission_profile: "inherit_global",
      approval_policy: "ask_risky",
      reserved_boundary: ["payment", "purchase", "contract", "spending", "credential"]
    },
    collaboration: {
      mode: "same_space",
      peer_agent_ids: [],
      scope: "same_space",
      notifications: { completed: !0, blocked: !0, approval: !0, budget: !0 }
    },
    budget: {
      soft_limit_usd: null,
      warn_at_ratio: 0.8,
      monthly_token_limit: null,
      model_resource_note: "",
      soft_only: !0
    }
  }, n = Ll(e.advancedConfig) ? e.advancedConfig : null;
  if (!n) return t;
  const r = (u, f) => ({ ...u, ...Ll(f) ? f : {} }), o = r(t.identity, n.identity);
  o.position = Er(o.position), o.collaboration_role = ["chief", "lead"].includes(o.collaboration_role) ? o.collaboration_role : o.is_chief ? "chief" : "member", o.is_chief = o.collaboration_role === "chief";
  const s = r(t.security, n.security);
  s.reserved_boundary = bi(s.reserved_boundary).length ? bi(s.reserved_boundary) : t.security.reserved_boundary, s.permission_profile = Er(s.permission_profile, t.security.permission_profile), s.approval_policy = Er(s.approval_policy, t.security.approval_policy);
  const l = r(t.collaboration, n.collaboration);
  l.mode = Er(l.mode, t.collaboration.mode), l.scope = Er(l.scope, t.collaboration.scope), l.peer_agent_ids = bi(l.peer_agent_ids);
  const a = r(t.budget, n.budget);
  a.soft_limit_usd = Number.isFinite(a.soft_limit_usd) ? a.soft_limit_usd : null, a.warn_at_ratio = Number.isFinite(a.warn_at_ratio) ? a.warn_at_ratio : t.budget.warn_at_ratio, a.monthly_token_limit = Number.isFinite(a.monthly_token_limit) ? a.monthly_token_limit : null, a.model_resource_note = Er(a.model_resource_note);
  const c = Ll(n.skills_tools) ? n.skills_tools : {};
  return {
    version: 1,
    identity: o,
    model_memory: {
      provider_id: Er((n.model_memory || {}).provider_id),
      memory: r(t.model_memory.memory, (n.model_memory || {}).memory)
    },
    skills_tools: {
      disabled_skills: bi(c.disabled_skills),
      disabled_apps: bi(c.disabled_apps),
      plugins_enabled: c.plugins_enabled !== !1,
      mcp_enabled: c.mcp_enabled !== !1,
      tool_categories: r(t.skills_tools.tool_categories, c.tool_categories)
    },
    security: s,
    collaboration: {
      mode: l.mode,
      scope: l.scope,
      peer_agent_ids: l.peer_agent_ids,
      notifications: r(t.collaboration.notifications, l.notifications)
    },
    budget: a
  };
}
function ue({ k: e, v: t }) {
  return /* @__PURE__ */ i.jsx("div", { className: "set-line", children: /* @__PURE__ */ i.jsxs("div", { children: [
    /* @__PURE__ */ i.jsx("b", { children: e }),
    /* @__PURE__ */ i.jsx("span", { children: t })
  ] }) });
}
function Rr({ n: e, title: t, children: n }) {
  return /* @__PURE__ */ i.jsxs("details", { className: "bc-dgroup", "data-adv-group": e, children: [
    /* @__PURE__ */ i.jsx("summary", { children: t }),
    n
  ] });
}
function WP({ bridge: e, data: t, onEdit: n }) {
  const [r, o] = h.useState(null), [s, l] = h.useState(""), [a, c] = h.useState(""), [u, f] = h.useState(!1);
  h.useEffect(() => {
    if (!e.live) return;
    let O = !0;
    return e.loadSections().then((T) => {
      O && o(T);
    }).catch((T) => {
      O && l(String((T == null ? void 0 : T.message) ?? T));
    }), () => {
      O = !1;
    };
  }, [t.id]);
  const d = FS(t), m = d.identity.collaboration_role === "chief", p = m ? "总负责人" : d.identity.collaboration_role === "lead" ? "空间主管" : "成员", x = d.model_memory.memory, w = (O) => O ? "开" : "关", j = "私有 " + w(x.private !== !1) + " · 部门共享 " + w(x.department_shared) + " · 空间知识 " + w(x.space_knowledge) + " · 空间共享知识 " + w(x.company_knowledge), v = d.skills_tools.disabled_skills || [], g = d.skills_tools.tool_categories || {}, y = [
    ["browser", "浏览器"],
    ["computer", "电脑"],
    ["terminal", "终端"],
    ["files", "文件"],
    ["mcp", "扩展"],
    ["plugins", "插件"]
  ].map(([O, T]) => T + (O === "terminal" ? "(后端开关控制)" : "") + " " + w(g[O])).join(" · "), b = {
    inherit_global: "继承全局默认",
    readonly: "只读与拟稿",
    all_open: "全部开放(保留边界审批不变)",
    custom: "自定义"
  }[d.security.permission_profile] || d.security.permission_profile, C = {
    ask_risky: "重要动作先经你批准",
    ask_all: "全部动作先经你批准",
    auto_all: "全部开放(保留边界仍需确认)"
  }[d.security.approval_policy] || d.security.approval_policy, E = {
    payment: "付款",
    purchase: "购买",
    contract: "合同",
    spending: "支出",
    credential: "API Key"
  }, k = (d.security.reserved_boundary || []).map((O) => E[O] || O).join(" / ") || "付款 / 购买 / 合同 / 支出 / API Key", S = d.collaboration, M = (S.peer_agent_ids || []).map((O) => {
    const T = e.peers.find((A) => A.id === O);
    return T ? T.name : "已不在当前名单:" + String(O).slice(0, 13) + "…";
  }).join("、"), N = S.mode === "none" ? "不协作" : S.mode === "selected" ? "只与指定员工协作" + (M ? ":" + M : "(未指定)") : "同空间员工可协作", D = S.notifications || {}, z = [
    ["completed", "任务完成"],
    ["blocked", "受阻"],
    ["approval", "待审批"],
    ["budget", "预算提醒"]
  ].map(([O, T]) => T + " " + w(D[O])).join(" · "), P = d.budget, R = P.soft_limit_usd != null ? "软上限 $" + P.soft_limit_usd + " · " + Math.round((P.warn_at_ratio || 0.8) * 100) + "% 提醒" : "未设软上限", _ = t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述";
  async function L(O) {
    if (!u) {
      f(!0);
      try {
        const T = await O();
        o((A) => A && { ...A, curated: T, curatedError: "" }), c("");
      } catch (T) {
        o((A) => A && { ...A, curatedError: String((T == null ? void 0 : T.message) ?? T) });
      } finally {
        f(!1);
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-profile", children: [
    /* @__PURE__ */ i.jsx(
      "button",
      {
        type: "button",
        className: "modal-close",
        "aria-label": "关闭",
        onClick: () => e.onClose(),
        children: "×"
      }
    ),
    /* @__PURE__ */ i.jsxs("div", { style: { textAlign: "center", padding: "var(--spx-6) 0 var(--spx-2)" }, children: [
      /* @__PURE__ */ i.jsx("div", { className: "jc-profile-av", style: { width: 92, height: 92, margin: "0 auto" }, children: /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: t.avatarSrc, alt: t.avatarAlt }) }),
      /* @__PURE__ */ i.jsx("h3", { style: { margin: "var(--spx-10) 0 var(--spx-2)" }, children: t.name }),
      /* @__PURE__ */ i.jsx("p", { style: { color: "var(--ink2)", margin: 0 }, children: t.desc || t.role })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "set-card", style: { marginTop: "var(--spx-14)" }, children: [
      /* @__PURE__ */ i.jsx(ue, { k: "生日", v: t.birthday || "—" }),
      /* @__PURE__ */ i.jsx(ue, { k: "性格", v: _ }),
      /* @__PURE__ */ i.jsx(ue, { k: "职责", v: t.desc || t.role || "—" }),
      /* @__PURE__ */ i.jsx(ue, { k: "状态", v: t.statusLabel }),
      /* @__PURE__ */ i.jsx(ue, { k: "空间", v: t.spaceLabel }),
      /* @__PURE__ */ i.jsx(ue, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ i.jsx(ue, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ i.jsx(ue, { k: "模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(ue, { k: "用量", v: "见设置 · 用量" })
    ] }),
    /* @__PURE__ */ i.jsxs("p", { className: "sub", style: { margin: "var(--spx-10) 0 var(--sp-1)" }, children: [
      "高级配置来源：",
      t.configSource
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 1, title: "1 身份组织", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "岗位", v: m ? "JARVIS" : t.role || "未设置" }),
      /* @__PURE__ */ i.jsx(ue, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ i.jsx(ue, { k: "归属空间", v: m ? "全部空间" : t.spaceLabel }),
      /* @__PURE__ */ i.jsx(ue, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ i.jsx(ue, { k: "协作角色", v: p })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 2, title: "2 模型与记忆", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "供应商", v: t.providerId || (e.live ? "后端未提供 / 未设置" : "未设置（继承全局默认供应商）") }),
      /* @__PURE__ */ i.jsx(ue, { k: "当前模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(ue, { k: "备用模型", v: t.backupModel || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(ue, { k: "记忆范围", v: { private: "私有", department: "部门", global: "全局" }[t.memoryScope] || t.memoryScope || "私有" }),
      /* @__PURE__ */ i.jsx(ue, { k: "记忆开关", v: j })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 3, title: "3 技能与应用", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "Skills", v: v.length ? "已关闭:" + v.join("、") : "全部可用" }),
      /* @__PURE__ */ i.jsx(ue, { k: "连接应用", v: (d.skills_tools.disabled_apps || []).length ? "已关闭:" + (d.skills_tools.disabled_apps || []).join("、") : "全部默认可用" }),
      /* @__PURE__ */ i.jsx(ue, { k: "插件 / 扩展", v: "插件 " + w(d.skills_tools.plugins_enabled) + " · 扩展 " + w(d.skills_tools.mcp_enabled) }),
      /* @__PURE__ */ i.jsx(ue, { k: "工具", v: y })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 4, title: "4 安全与审批", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "权限", v: (r == null ? void 0 : r.permissionLabel) || b }),
      /* @__PURE__ */ i.jsx(ue, { k: "审批", v: (r == null ? void 0 : r.approvalLabel) || C }),
      /* @__PURE__ */ i.jsx(ue, { k: "保留边界", v: k + " 始终需 Hughes 确认" })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 5, title: "5 协作与通知", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "协作范围", v: N }),
      /* @__PURE__ */ i.jsx(ue, { k: "通知", v: z })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 6, title: "6 预算与限制", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "月预算", v: R + " · 软提醒不中断" }),
      /* @__PURE__ */ i.jsx(ue, { k: "月额度软上限", v: P.monthly_token_limit != null ? String(P.monthly_token_limit) : "未设" }),
      /* @__PURE__ */ i.jsx(ue, { k: "模型资源说明", v: P.model_resource_note || "未填写" }),
      e.live && /* @__PURE__ */ i.jsx(ue, { k: "后端硬预算", v: r ? r.budgetLabel : "正在读取…" })
    ] }),
    /* @__PURE__ */ i.jsx(Rr, { n: 7, title: "7 记忆精选", children: e.live ? !r && !s ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取…", rows: 2 }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      (s || (r == null ? void 0 : r.curatedError)) && /* @__PURE__ */ i.jsx("p", { className: "sub", role: "alert", children: s || (r == null ? void 0 : r.curatedError) }),
      r && r.curated.length ? r.curated.map((O) => /* @__PURE__ */ i.jsxs("div", { className: "set-line", children: [
        /* @__PURE__ */ i.jsx("div", { children: /* @__PURE__ */ i.jsx("span", { children: O }) }),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            disabled: u,
            onClick: () => void L(() => e.removeCurated(O)),
            children: "删除"
          }
        )
      ] }, O)) : r && !r.curatedError && /* @__PURE__ */ i.jsx(be, { text: "暂无精选记忆。" }),
      /* @__PURE__ */ i.jsxs("label", { children: [
        "新增精选记忆",
        /* @__PURE__ */ i.jsx(
          "input",
          {
            value: a,
            placeholder: "记一条精选记忆（有界，超限拒绝）",
            onChange: (O) => c(O.target.value)
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: u || !a.trim(),
          onClick: () => void L(() => e.addCurated(a.trim())),
          children: "记住"
        }
      )
    ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", children: "原型模式未连接后端，精选记忆不显示假数据。" }) }),
    /* @__PURE__ */ i.jsxs("details", { className: "jc-adv", children: [
      /* @__PURE__ */ i.jsx("summary", { children: "危险操作" }),
      /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }, children: [
        /* @__PURE__ */ i.jsx("button", { type: "button", className: "chip", onClick: () => e.onArchive(), children: "归档" }),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            style: { color: "var(--comp-danger)" },
            onClick: () => e.onDelete(),
            children: "删除"
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "modal-foot", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-g",
          onClick: () => e.onClose(),
          children: "关闭"
        }
      ),
      /* @__PURE__ */ i.jsx("button", { type: "button", className: "btn-p", onClick: n, children: "编辑" })
    ] })
  ] });
}
function GP(e) {
  const t = FS(e);
  let n = e.approval || "重要动作先经你批准";
  n.indexOf("全部开放") === 0 ? n = "全部开放（不逐项审批；付款 / 购买 / 合同 / 支出 / API Key 仍需 Hughes 确认）" : n.indexOf("全部动作") !== 0 && (n = "重要动作先经你批准");
  let r = e.permProfile || "安全默认";
  return r === "全部开放" && (r = "全部开放（权限范围；保留边界审批不变）"), {
    name: e.name,
    desc: e.desc,
    role: e.role,
    dept: e.dept && e.dept !== "未分部门" ? e.dept : "",
    companyId: e.companyId,
    companyNewName: "",
    parentAgentId: e.parentAgentId,
    avatarId: e.avatarId,
    customAvatar: e.customAvatar,
    model: e.model || "继承全局默认",
    backupModel: e.backupModel || "继承全局默认",
    memoryScope: e.memoryScope || "private",
    providerId: e.providerId || "",
    disabledSkills: HP(e.skills),
    permProfile: r,
    approval: n,
    collaborators: [...e.collaborators],
    collabScope: t.collaboration.mode || "same_space",
    monthlyToken: t.budget.monthly_token_limit == null ? "" : String(t.budget.monthly_token_limit),
    notifyEvents: e.notifyEvents.length ? [...e.notifyEvents] : ["completed", "blocked", "awaiting_approval", "budget_alert"],
    budgetAlert: e.budgetAlertUSD == null ? "" : String(e.budgetAlertUSD)
  };
}
function KP(e, t) {
  const n = Ll(e.advancedConfig) ? e.advancedConfig : {}, r = /全部开放/.test(t.permProfile) ? "all_open" : /只读/.test(t.permProfile) ? "readonly" : /开发|运营/.test(t.permProfile) ? "custom" : "inherit_global", o = /全部动作/.test(t.approval) ? "ask_all" : /全部开放/.test(t.approval) ? "auto_all" : "ask_risky", s = t.monthlyToken !== "" ? Number(t.monthlyToken) : null, l = (c) => t.notifyEvents.includes(c);
  return {
    advancedConfig: {
      version: 1,
      identity: {
        ...n.identity || {},
        position: t.role.trim(),
        collaboration_role: (n.identity || {}).collaboration_role || "member",
        is_chief: (n.identity || {}).collaboration_role === "chief"
      },
      model_memory: {
        provider_id: t.providerId.trim(),
        memory: {
          private: t.memoryScope === "private",
          department_shared: t.memoryScope === "department",
          space_knowledge: t.memoryScope === "global",
          company_knowledge: !!((n.model_memory || {}).memory || {}).company_knowledge
        }
      },
      skills_tools: {
        ...n.skills_tools || {},
        disabled_skills: t.disabledSkills,
        disabled_apps: (n.skills_tools || {}).disabled_apps || [],
        plugins_enabled: (n.skills_tools || {}).plugins_enabled !== !1,
        mcp_enabled: (n.skills_tools || {}).mcp_enabled !== !1,
        tool_categories: (n.skills_tools || {}).tool_categories || { browser: !0, computer: !0, terminal: !1, files: !0, mcp: !0, plugins: !0 }
      },
      security: {
        permission_profile: r,
        approval_policy: o,
        reserved_boundary: (n.security || {}).reserved_boundary || ["payment", "purchase", "contract", "spending", "credential"]
      },
      collaboration: {
        mode: t.collabScope,
        scope: "same_space",
        peer_agent_ids: t.collaborators,
        notifications: {
          completed: l("completed"),
          blocked: l("blocked"),
          approval: l("awaiting_approval"),
          budget: l("budget_alert")
        }
      },
      budget: {
        soft_limit_usd: t.budgetAlert !== "" ? Number(t.budgetAlert) : null,
        warn_at_ratio: (n.budget || {}).warn_at_ratio || 0.8,
        monthly_token_limit: s != null && Number.isFinite(s) ? s : null,
        model_resource_note: (n.budget || {}).model_resource_note || "",
        soft_only: !0
      }
    },
    name: t.name.trim(),
    desc: t.desc.trim(),
    role: t.role.trim(),
    dept: (t.dept.trim() === "未分部门" ? "" : t.dept.trim()) || "未分部门",
    parentAgentId: t.parentAgentId,
    model: t.model,
    backupModel: t.backupModel,
    memoryScope: t.memoryScope,
    providerId: t.providerId.trim(),
    skills: UP(t.disabledSkills),
    // Birthday is immutable and personality is never fabricated: both are
    // carried through unchanged from the snapshot.
    birthday: e.birthday,
    personality: e.personality.length ? e.personality : [],
    personalityDesc: e.personality.length ? e.personalityDesc : "",
    companyId: t.companyId === "__new" ? "" : t.companyId,
    companyNewName: t.companyId === "__new" ? t.companyNewName.trim() : "",
    collaborators: t.collaborators,
    notifyEvents: t.notifyEvents,
    budgetAlertUSD: t.budgetAlert !== "" ? Number(t.budgetAlert) : null,
    toolPerm: VP(t.permProfile),
    permProfile: t.permProfile,
    approval: t.approval,
    perm: t.approval,
    avatar_id: t.avatarId || null,
    custom_avatar: t.customAvatar || null
  };
}
function XP({ bridge: e, data: t, onSaved: n, onCancel: r }) {
  const [o, s] = h.useState(() => GP(t)), [l, a] = h.useState(""), [c, u] = h.useState(!1), [f, d] = h.useState(null), [m, p] = h.useState(-1), x = (S) => s((M) => ({ ...M, ...S })), w = (S, M) => S.includes(M) ? S.filter((N) => N !== M) : [...S, M];
  async function j() {
    if (!c) {
      if (!o.name.trim() || !o.desc.trim()) {
        a("名称和职责不能为空");
        return;
      }
      if (o.companyId === "__new") {
        a("编辑时新建空间请先建好再选");
        return;
      }
      u(!0), a("");
      try {
        const S = await e.onSave(KP(t, o));
        n(S);
      } catch (S) {
        a(String((S == null ? void 0 : S.message) ?? S)), u(!1);
      }
    }
  }
  const v = "模型：" + (o.model === "inherit" ? "继承全局默认" : o.model) + " · 权限：" + o.permProfile + " · 审批：" + BP(o.approval), g = (S, M, N) => /* @__PURE__ */ i.jsxs(
    "details",
    {
      className: "adv-sub",
      open: m === S,
      onToggle: (D) => {
        D.target.open && p(S);
      },
      children: [
        /* @__PURE__ */ i.jsx("summary", { children: M }),
        N
      ]
    }
  ), [y, b] = h.useState(""), C = (S, M) => {
    const N = !!M && S === M && S !== "继承全局默认";
    return /* @__PURE__ */ i.jsx("option", { value: S, disabled: N, children: S }, S);
  }, E = (S, M, N, D) => /* @__PURE__ */ i.jsx(ee, { id: S, value: M, onValueChange: (z) => N(z), searchable: !0, "aria-label": "模型", children: e.modelGroups.map((z) => z.label ? /* @__PURE__ */ i.jsx("optgroup", { label: z.label, children: z.options.map((P) => C(P, D)) }, z.label) : z.options.map((P) => C(P, D))) }), k = (S) => {
    S !== "继承全局默认" && o.backupModel === S ? (x({ model: S, backupModel: "继承全局默认" }), b("备用模型不能与主模型相同，已改回继承全局默认。")) : (x({ model: S }), b(""));
  };
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-profile-edit", children: [
    /* @__PURE__ */ i.jsx(
      "button",
      {
        type: "button",
        className: "modal-close",
        "aria-label": "关闭",
        onClick: () => e.onClose(),
        children: "×"
      }
    ),
    /* @__PURE__ */ i.jsxs("h3", { children: [
      "编辑员工 · ",
      t.name
    ] }),
    /* @__PURE__ */ i.jsxs("label", { children: [
      "名字",
      /* @__PURE__ */ i.jsx(
        "input",
        {
          id: "fName",
          value: o.name,
          placeholder: "给它起个名字",
          onChange: (S) => x({ name: S.target.value })
        }
      )
    ] }),
    /* @__PURE__ */ i.jsxs("label", { children: [
      "一句话职责",
      /* @__PURE__ */ i.jsx(
        "textarea",
        {
          id: "fDesc",
          rows: 2,
          value: o.desc,
          placeholder: "例如：负责市场调研，盯东南亚竞品",
          onChange: (S) => x({ desc: S.target.value })
        }
      )
    ] }),
    /* @__PURE__ */ i.jsx("label", { children: "吉祥物头像" }),
    /* @__PURE__ */ i.jsx("div", { className: "avgrid", id: "avGrid", role: "radiogroup", "aria-label": "吉祥物家族", children: e.avatars.map((S) => /* @__PURE__ */ i.jsxs(
      "button",
      {
        type: "button",
        role: "radio",
        "aria-checked": o.avatarId === S.id,
        className: "avopt" + (o.avatarId === S.id ? " sel" : ""),
        "aria-label": S.name,
        onClick: () => x({ avatarId: S.id, customAvatar: null }),
        children: [
          /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: S.src, alt: S.name }),
          /* @__PURE__ */ i.jsx("span", { children: S.name })
        ]
      },
      S.id
    )) }),
    /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", gap: "var(--sp-3)", alignItems: "center", flexWrap: "wrap" }, children: [
      o.customAvatar ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx(
          "img",
          {
            className: "jc-avatar-preview",
            src: o.customAvatar,
            alt: "当前自定义头像",
            width: 56,
            height: 56
          }
        ),
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: "当前显示自定义头像（优先于吉祥物）" })
      ] }) : null,
      e.onUploadAvatar ? /* @__PURE__ */ i.jsxs("label", { className: "chip", style: { cursor: "pointer" }, children: [
        "上传自定义头像",
        /* @__PURE__ */ i.jsx(
          "input",
          {
            type: "file",
            accept: "image/png,image/jpeg,image/webp",
            "aria-label": "上传自定义头像",
            style: { display: "none" },
            onChange: (S) => {
              const M = S.target.files && S.target.files[0];
              if (S.target.value = "", !!M) {
                if (!AP.includes(M.type)) {
                  a("头像只支持 PNG / JPG / WebP 图片");
                  return;
                }
                if (M.size > FP) {
                  a("原图超过 20MB，换一张小一点的");
                  return;
                }
                a(""), d(M);
              }
            }
          }
        )
      ] }) : null,
      o.customAvatar && e.onDeleteAvatar ? /* @__PURE__ */ i.jsx("button", { type: "button", className: "chip", onClick: () => {
        a(""), e.onDeleteAvatar().then(() => x({
          customAvatar: null,
          avatarId: e.avatars[0] ? e.avatars[0].id : null
        })).catch((S) => a(String((S == null ? void 0 : S.message) ?? S)));
      }, children: "删除自定义头像" }) : null,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "avshuffle",
          onClick: () => {
            const S = e.avatars[Math.floor(Math.random() * e.avatars.length)];
            S && x({ avatarId: S.id, customAvatar: null });
          },
          children: "随机一款"
        }
      )
    ] }),
    f && e.onUploadAvatar ? /* @__PURE__ */ i.jsx(
      LP,
      {
        file: f,
        onCancel: () => d(null),
        onConfirm: async (S) => {
          const M = await e.onUploadAvatar(S);
          x({ customAvatar: M, avatarId: null }), d(null);
        }
      }
    ) : null,
    /* @__PURE__ */ i.jsxs("details", { className: "adv", children: [
      /* @__PURE__ */ i.jsxs("summary", { children: [
        "高级设置",
        /* @__PURE__ */ i.jsx("span", { className: "adv-summary", id: "advSummary", children: v })
      ] }),
      g(0, "身份组织", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "职位",
          /* @__PURE__ */ i.jsx("input", { id: "fRole", value: o.role, onChange: (S) => x({ role: S.target.value }) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "所属空间",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fCompany",
              value: o.companyId,
              onValueChange: (S) => x({ companyId: S }),
              searchable: !0,
              "aria-label": "所属空间",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "暂不入职" }),
                e.companies.map((S) => /* @__PURE__ */ i.jsx("option", { value: S.id, children: S.name }, S.id)),
                /* @__PURE__ */ i.jsx("option", { value: "__new", children: "＋ 新建空间" })
              ]
            }
          )
        ] }),
        o.companyId === "__new" && /* @__PURE__ */ i.jsx(
          "input",
          {
            id: "fCompanyNew",
            placeholder: "新空间名称",
            value: o.companyNewName,
            style: { marginTop: "var(--sp-2)" },
            onChange: (S) => x({ companyNewName: S.target.value })
          }
        ),
        /* @__PURE__ */ i.jsxs("details", { className: "adv dept-opt", id: "fDeptWrap", children: [
          /* @__PURE__ */ i.jsxs("summary", { children: [
            "部门（可选）",
            /* @__PURE__ */ i.jsx("span", { className: "dept-opt-val", id: "fDeptSummary", children: o.dept.trim() || "直接在公司" })
          ] }),
          /* @__PURE__ */ i.jsxs("label", { children: [
            "所属部门（自己填写，填新名即创建新部门）",
            /* @__PURE__ */ i.jsx(
              "input",
              {
                id: "fDept",
                list: "deptList",
                value: o.dept,
                placeholder: "例如：增长 / 财务 / 你新建的部门",
                onChange: (S) => x({ dept: S.target.value })
              }
            )
          ] }),
          /* @__PURE__ */ i.jsx("datalist", { id: "deptList", children: e.deptOptions.map((S) => /* @__PURE__ */ i.jsx("option", { value: S }, S)) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "汇报对象",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fBoss",
              value: o.parentAgentId,
              onValueChange: (S) => x({ parentAgentId: S }),
              searchable: !0,
              "aria-label": "汇报对象",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "直接向 Hughes 汇报" }),
                e.bosses.map((S) => /* @__PURE__ */ i.jsx("option", { value: S.id, children: S.name }, S.id))
              ]
            }
          )
        ] }),
        /* @__PURE__ */ i.jsx("label", { children: "生日" }),
        /* @__PURE__ */ i.jsxs("div", { className: "field-hint", children: [
          t.birthday || "未设置",
          "（创建日，不可修改）"
        ] }),
        /* @__PURE__ */ i.jsx("label", { children: "性格" }),
        /* @__PURE__ */ i.jsx("div", { className: "field-hint", id: "fPersonalityAuto", children: t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述" })
      ] })),
      g(1, "模型与记忆", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "主模型",
          E("fModel", o.model, k)
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "备用模型",
          E(
            "fBackup",
            o.backupModel,
            (S) => {
              x({ backupModel: S }), b("");
            },
            o.model
          )
        ] }),
        y && /* @__PURE__ */ i.jsx("div", { className: "mh-note", role: "status", children: y }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", id: "modelSourceNote", children: e.hasApiModels ? "主模型和备用模型同源，每个都标注来源（订阅 / API Key·供应商）。订阅授权后自动拉取该账号真实可用模型。" : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          "还没有已连接的模型，现在只能继承全局默认。",
          /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              className: "chip",
              onClick: () => e.onShowModels(),
              children: "去连接模型"
            }
          ),
          " ",
          "连接后这里会出现真实模型名。"
        ] }) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "记忆范围",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fMemoryScope",
              value: o.memoryScope,
              onValueChange: (S) => x({ memoryScope: S }),
              "aria-label": "记忆范围",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "private", children: "私有：只属于它自己" }),
                /* @__PURE__ */ i.jsx("option", { value: "department", children: "部门：与同部门共享" }),
                /* @__PURE__ */ i.jsx("option", { value: "global", children: "全局：全团队共享" })
              ]
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "供应商标识（可选）",
          /* @__PURE__ */ i.jsx("input", { id: "fProviderId", value: o.providerId, placeholder: "可空，创建后不可改", readOnly: !0 })
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: "供应商标识 与员工名称、模型无关，是独立的不可变标识；留空表示不指定（继承全局默认供应商）。员工详情里只读显示，创建后不可在此修改。" })
      ] })),
      g(2, "技能与应用", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("label", { children: "技能" }),
        /* @__PURE__ */ i.jsx("div", { className: "field-hint", style: { fontSize: "var(--fs-14)", color: "var(--ink)" }, children: "全部技能默认可用。" }),
        /* @__PURE__ */ i.jsxs("details", { className: "adv", style: { marginTop: "var(--spx-6)" }, children: [
          /* @__PURE__ */ i.jsx("summary", { children: "关闭个别技能（可选）" }),
          /* @__PURE__ */ i.jsx("div", { className: "skill-chips", children: e.allSkills.map((S) => /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              "aria-pressed": o.disabledSkills.includes(S) ? "false" : "true",
              onClick: () => x({ disabledSkills: w(o.disabledSkills, S) }),
              children: S
            },
            S
          )) })
        ] })
      ] })),
      g(3, "安全与审批", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "权限（它能做什么）",
          /* @__PURE__ */ i.jsx(
            ee,
            {
              id: "fPermProfile",
              value: o.permProfile,
              onValueChange: (S) => x({ permProfile: S }),
              "aria-label": "权限档位",
              children: [
                "安全默认",
                "只读与拟稿",
                "开发工程师",
                "运营执行",
                "全部开放（权限范围；保留边界审批不变）"
              ].map((S) => /* @__PURE__ */ i.jsx("option", { value: S, children: S }, S))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "审批（做之前要不要等你批准）",
          /* @__PURE__ */ i.jsx(
            ee,
            {
              id: "fApproval",
              value: o.approval,
              onValueChange: (S) => x({ approval: S }),
              "aria-label": "审批档位",
              children: e.approvalOptions.map((S) => /* @__PURE__ */ i.jsx("option", { value: S, children: S }, S))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", id: "approvalHint", children: $P(o.approval, e.live) })
      ] })),
      g(4, "协作与通知", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("label", { children: "协作名单" }),
        /* @__PURE__ */ i.jsx("div", { className: "skill-chips", id: "fCollab", children: e.peers.filter((S) => S.id !== t.id).length ? e.peers.filter((S) => S.id !== t.id).map((S) => /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.collaborators.includes(S.id) ? "true" : "false",
            onClick: () => x({ collaborators: w(o.collaborators, S.id) }),
            children: S.name
          },
          S.id
        )) : /* @__PURE__ */ i.jsx("span", { className: "field-hint", children: "还没有其他员工，创建同事后可在这里勾选。" }) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "协作范围（只同空间，禁跨空间）",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fCollabScope",
              value: o.collabScope,
              onValueChange: (S) => x({ collabScope: S }),
              "aria-label": "协作范围",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "same_space", children: "同空间员工可协作" }),
                /* @__PURE__ */ i.jsx("option", { value: "selected", children: "只与指定员工协作" }),
                /* @__PURE__ */ i.jsx("option", { value: "none", children: "不协作" })
              ]
            }
          )
        ] })
      ] })),
      g(5, "预算与限制", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "月 Token 软上限（只提醒不中断，留空不设）",
          /* @__PURE__ */ i.jsx(
            "input",
            {
              id: "fMonthlyToken",
              type: "number",
              min: "0",
              value: o.monthlyToken,
              placeholder: "例如 1000000",
              onChange: (S) => x({ monthlyToken: S.target.value })
            }
          )
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: "配置生效：保存即落库，新消息/新任务起生效；运行中任务不热更新，按启动时配置跑完。" }),
        /* @__PURE__ */ i.jsx("label", { children: "通知方式" }),
        /* @__PURE__ */ i.jsx("div", { className: "skill-chips", id: "fNotify", children: [
          ["completed", "任务完成"],
          ["blocked", "受阻等待"],
          ["awaiting_approval", "等待审批"],
          ["budget_alert", "预算提醒"]
        ].map(([S, M]) => /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.notifyEvents.includes(S) ? "true" : "false",
            onClick: () => x({ notifyEvents: w(o.notifyEvents, S) }),
            children: M
          },
          S
        )) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "预算提醒（每月，只提醒不暂停）",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fBudgetAlert",
              value: o.budgetAlert,
              onValueChange: (S) => x({ budgetAlert: S }),
              "aria-label": "预算提醒",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "跟随用量区全局阈值" }),
                /* @__PURE__ */ i.jsx("option", { value: "0", children: "不提醒" }),
                /* @__PURE__ */ i.jsx("option", { value: "5", children: "$5" }),
                /* @__PURE__ */ i.jsx("option", { value: "10", children: "$10" }),
                /* @__PURE__ */ i.jsx("option", { value: "20", children: "$20" }),
                /* @__PURE__ */ i.jsx("option", { value: "50", children: "$50" }),
                /* @__PURE__ */ i.jsx("option", { value: "100", children: "$100" })
              ]
            }
          )
        ] })
      ] }))
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "付款 / 购买 / 合同 / API Key 始终需你确认。" }),
    /* @__PURE__ */ i.jsxs("div", { className: "danger-zone", children: [
      /* @__PURE__ */ i.jsx("div", { className: "dz-title", children: "危险操作" }),
      /* @__PURE__ */ i.jsx("div", { className: "dz-note", children: "归档保留记录、可恢复查看；删除会移除该员工及其聊天记录，操作前会再次确认。" }),
      /* @__PURE__ */ i.jsxs("div", { className: "dz-btns", children: [
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => e.onArchive(), children: "归档员工" }),
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => e.onDelete(), children: "删除员工" })
      ] })
    ] }),
    l && /* @__PURE__ */ i.jsx("p", { className: "err", role: "alert", children: l }),
    /* @__PURE__ */ i.jsxs("div", { className: "modal-foot", children: [
      /* @__PURE__ */ i.jsx("button", { type: "button", className: "btn-g", onClick: r, children: "取消" }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          disabled: c,
          onClick: () => void j(),
          children: c ? "保存中…" : "保存修改"
        }
      )
    ] })
  ] });
}
function YP({ bridge: e, initialMode: t }) {
  const [n, r] = h.useState(e.data), [o, s] = h.useState(t);
  return o === "edit" ? /* @__PURE__ */ i.jsx(
    XP,
    {
      bridge: e,
      data: n,
      onSaved: (l) => {
        r(l), s("view");
      },
      onCancel: () => s("view")
    }
  ) : /* @__PURE__ */ i.jsx(WP, { bridge: e, data: n, onEdit: () => s("edit") });
}
function dD(e, t, n) {
  const r = An(e);
  return r.render(/* @__PURE__ */ i.jsx(YP, { bridge: t, initialMode: n })), () => r.unmount();
}
const cc = typeof window < "u" && typeof window.document < "u" && typeof window.document.createElement < "u";
function ri(e) {
  const t = Object.prototype.toString.call(e);
  return t === "[object Window]" || // In Electron context the Window object serializes to [object global]
  t === "[object global]";
}
function nh(e) {
  return "nodeType" in e;
}
function st(e) {
  var t, n;
  return e ? ri(e) ? e : nh(e) && (t = (n = e.ownerDocument) == null ? void 0 : n.defaultView) != null ? t : window : window;
}
function rh(e) {
  const {
    Document: t
  } = st(e);
  return e instanceof t;
}
function Ps(e) {
  return ri(e) ? !1 : e instanceof st(e).HTMLElement;
}
function AS(e) {
  return e instanceof st(e).SVGElement;
}
function oi(e) {
  return e ? ri(e) ? e.document : nh(e) ? rh(e) ? e : Ps(e) || AS(e) ? e.ownerDocument : document : document : document;
}
const Dn = cc ? h.useLayoutEffect : h.useEffect;
function uc(e) {
  const t = h.useRef(e);
  return Dn(() => {
    t.current = e;
  }), h.useCallback(function() {
    for (var n = arguments.length, r = new Array(n), o = 0; o < n; o++)
      r[o] = arguments[o];
    return t.current == null ? void 0 : t.current(...r);
  }, []);
}
function qP() {
  const e = h.useRef(null), t = h.useCallback((r, o) => {
    e.current = setInterval(r, o);
  }, []), n = h.useCallback(() => {
    e.current !== null && (clearInterval(e.current), e.current = null);
  }, []);
  return [t, n];
}
function ms(e, t) {
  t === void 0 && (t = [e]);
  const n = h.useRef(e);
  return Dn(() => {
    n.current !== e && (n.current = e);
  }, t), n;
}
function _s(e, t) {
  const n = h.useRef();
  return h.useMemo(
    () => {
      const r = e(n.current);
      return n.current = r, r;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
function ya(e) {
  const t = uc(e), n = h.useRef(null), r = h.useCallback(
    (o) => {
      o !== n.current && (t == null || t(o, n.current)), n.current = o;
    },
    //eslint-disable-next-line
    []
  );
  return [n, r];
}
function wa(e) {
  const t = h.useRef();
  return h.useEffect(() => {
    t.current = e;
  }, [e]), t.current;
}
let vu = {};
function dc(e, t) {
  return h.useMemo(() => {
    if (t)
      return t;
    const n = vu[e] == null ? 0 : vu[e] + 1;
    return vu[e] = n, e + "-" + n;
  }, [e, t]);
}
function OS(e) {
  return function(t) {
    for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
      r[o - 1] = arguments[o];
    return r.reduce((s, l) => {
      const a = Object.entries(l);
      for (const [c, u] of a) {
        const f = s[c];
        f != null && (s[c] = f + e * u);
      }
      return s;
    }, {
      ...t
    });
  };
}
const Ao = /* @__PURE__ */ OS(1), Sa = /* @__PURE__ */ OS(-1);
function QP(e) {
  return "clientX" in e && "clientY" in e;
}
function oh(e) {
  if (!e)
    return !1;
  const {
    KeyboardEvent: t
  } = st(e.target);
  return t && e instanceof t;
}
function ZP(e) {
  if (!e)
    return !1;
  const {
    TouchEvent: t
  } = st(e.target);
  return t && e instanceof t;
}
function ja(e) {
  if (ZP(e)) {
    if (e.touches && e.touches.length) {
      const {
        clientX: t,
        clientY: n
      } = e.touches[0];
      return {
        x: t,
        y: n
      };
    } else if (e.changedTouches && e.changedTouches.length) {
      const {
        clientX: t,
        clientY: n
      } = e.changedTouches[0];
      return {
        x: t,
        y: n
      };
    }
  }
  return QP(e) ? {
    x: e.clientX,
    y: e.clientY
  } : null;
}
const gs = /* @__PURE__ */ Object.freeze({
  Translate: {
    toString(e) {
      if (!e)
        return;
      const {
        x: t,
        y: n
      } = e;
      return "translate3d(" + (t ? Math.round(t) : 0) + "px, " + (n ? Math.round(n) : 0) + "px, 0)";
    }
  },
  Scale: {
    toString(e) {
      if (!e)
        return;
      const {
        scaleX: t,
        scaleY: n
      } = e;
      return "scaleX(" + t + ") scaleY(" + n + ")";
    }
  },
  Transform: {
    toString(e) {
      if (e)
        return [gs.Translate.toString(e), gs.Scale.toString(e)].join(" ");
    }
  },
  Transition: {
    toString(e) {
      let {
        property: t,
        duration: n,
        easing: r
      } = e;
      return t + " " + n + "ms " + r;
    }
  }
}), bg = "a,frame,iframe,input:not([type=hidden]):not(:disabled),select:not(:disabled),textarea:not(:disabled),button:not(:disabled),*[tabindex]";
function JP(e) {
  return e.matches(bg) ? e : e.querySelector(bg);
}
const e_ = {
  display: "none"
};
function t_(e) {
  let {
    id: t,
    value: n
  } = e;
  return q.createElement("div", {
    id: t,
    style: e_
  }, n);
}
function n_(e) {
  let {
    id: t,
    announcement: n,
    ariaLiveType: r = "assertive"
  } = e;
  const o = {
    position: "fixed",
    top: 0,
    left: 0,
    width: 1,
    height: 1,
    margin: -1,
    border: 0,
    padding: 0,
    overflow: "hidden",
    clip: "rect(0 0 0 0)",
    clipPath: "inset(100%)",
    whiteSpace: "nowrap"
  };
  return q.createElement("div", {
    id: t,
    style: o,
    role: "status",
    "aria-live": r,
    "aria-atomic": !0
  }, n);
}
function r_() {
  const [e, t] = h.useState("");
  return {
    announce: h.useCallback((r) => {
      r != null && t(r);
    }, []),
    announcement: e
  };
}
const LS = /* @__PURE__ */ h.createContext(null);
function o_(e) {
  const t = h.useContext(LS);
  h.useEffect(() => {
    if (!t)
      throw new Error("useDndMonitor must be used within a children of <DndContext>");
    return t(e);
  }, [e, t]);
}
function i_() {
  const [e] = h.useState(() => /* @__PURE__ */ new Set()), t = h.useCallback((r) => (e.add(r), () => e.delete(r)), [e]);
  return [h.useCallback((r) => {
    let {
      type: o,
      event: s
    } = r;
    e.forEach((l) => {
      var a;
      return (a = l[o]) == null ? void 0 : a.call(l, s);
    });
  }, [e]), t];
}
const s_ = {
  draggable: `
    To pick up a draggable item, press the space bar.
    While dragging, use the arrow keys to move the item.
    Press space again to drop the item in its new position, or press escape to cancel.
  `
}, l_ = {
  onDragStart(e) {
    let {
      active: t
    } = e;
    return "Picked up draggable item " + t.id + ".";
  },
  onDragOver(e) {
    let {
      active: t,
      over: n
    } = e;
    return n ? "Draggable item " + t.id + " was moved over droppable area " + n.id + "." : "Draggable item " + t.id + " is no longer over a droppable area.";
  },
  onDragEnd(e) {
    let {
      active: t,
      over: n
    } = e;
    return n ? "Draggable item " + t.id + " was dropped over droppable area " + n.id : "Draggable item " + t.id + " was dropped.";
  },
  onDragCancel(e) {
    let {
      active: t
    } = e;
    return "Dragging was cancelled. Draggable item " + t.id + " was dropped.";
  }
};
function a_(e) {
  let {
    announcements: t = l_,
    container: n,
    hiddenTextDescribedById: r,
    screenReaderInstructions: o = s_
  } = e;
  const {
    announce: s,
    announcement: l
  } = r_(), a = dc("DndLiveRegion"), [c, u] = h.useState(!1);
  if (h.useEffect(() => {
    u(!0);
  }, []), o_(h.useMemo(() => ({
    onDragStart(d) {
      let {
        active: m
      } = d;
      s(t.onDragStart({
        active: m
      }));
    },
    onDragMove(d) {
      let {
        active: m,
        over: p
      } = d;
      t.onDragMove && s(t.onDragMove({
        active: m,
        over: p
      }));
    },
    onDragOver(d) {
      let {
        active: m,
        over: p
      } = d;
      s(t.onDragOver({
        active: m,
        over: p
      }));
    },
    onDragEnd(d) {
      let {
        active: m,
        over: p
      } = d;
      s(t.onDragEnd({
        active: m,
        over: p
      }));
    },
    onDragCancel(d) {
      let {
        active: m,
        over: p
      } = d;
      s(t.onDragCancel({
        active: m,
        over: p
      }));
    }
  }), [s, t])), !c)
    return null;
  const f = q.createElement(q.Fragment, null, q.createElement(t_, {
    id: r,
    value: o.draggable
  }), q.createElement(n_, {
    id: a,
    announcement: l
  }));
  return n ? Dt.createPortal(f, n) : f;
}
var Me;
(function(e) {
  e.DragStart = "dragStart", e.DragMove = "dragMove", e.DragEnd = "dragEnd", e.DragCancel = "dragCancel", e.DragOver = "dragOver", e.RegisterDroppable = "registerDroppable", e.SetDroppableDisabled = "setDroppableDisabled", e.UnregisterDroppable = "unregisterDroppable";
})(Me || (Me = {}));
function ba() {
}
function Cg(e, t) {
  return h.useMemo(
    () => ({
      sensor: e,
      options: t ?? {}
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e, t]
  );
}
function c_() {
  for (var e = arguments.length, t = new Array(e), n = 0; n < e; n++)
    t[n] = arguments[n];
  return h.useMemo(
    () => [...t].filter((r) => r != null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
const Jt = /* @__PURE__ */ Object.freeze({
  x: 0,
  y: 0
});
function u_(e, t) {
  return Math.sqrt(Math.pow(e.x - t.x, 2) + Math.pow(e.y - t.y, 2));
}
function d_(e, t) {
  const n = ja(e);
  if (!n)
    return "0 0";
  const r = {
    x: (n.x - t.left) / t.width * 100,
    y: (n.y - t.top) / t.height * 100
  };
  return r.x + "% " + r.y + "%";
}
function f_(e, t) {
  let {
    data: {
      value: n
    }
  } = e, {
    data: {
      value: r
    }
  } = t;
  return n - r;
}
function p_(e, t) {
  let {
    data: {
      value: n
    }
  } = e, {
    data: {
      value: r
    }
  } = t;
  return r - n;
}
function h_(e) {
  let {
    left: t,
    top: n,
    height: r,
    width: o
  } = e;
  return [{
    x: t,
    y: n
  }, {
    x: t + o,
    y: n
  }, {
    x: t,
    y: n + r
  }, {
    x: t + o,
    y: n + r
  }];
}
function m_(e, t) {
  if (!e || e.length === 0)
    return null;
  const [n] = e;
  return n[t];
}
function g_(e, t) {
  const n = Math.max(t.top, e.top), r = Math.max(t.left, e.left), o = Math.min(t.left + t.width, e.left + e.width), s = Math.min(t.top + t.height, e.top + e.height), l = o - r, a = s - n;
  if (r < o && n < s) {
    const c = t.width * t.height, u = e.width * e.height, f = l * a, d = f / (c + u - f);
    return Number(d.toFixed(4));
  }
  return 0;
}
const zS = (e) => {
  let {
    collisionRect: t,
    droppableRects: n,
    droppableContainers: r
  } = e;
  const o = [];
  for (const s of r) {
    const {
      id: l
    } = s, a = n.get(l);
    if (a) {
      const c = g_(a, t);
      c > 0 && o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: c
        }
      });
    }
  }
  return o.sort(p_);
};
function v_(e, t) {
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t;
  return n <= e.y && e.y <= o && r <= e.x && e.x <= s;
}
const x_ = (e) => {
  let {
    droppableContainers: t,
    droppableRects: n,
    pointerCoordinates: r
  } = e;
  if (!r)
    return [];
  const o = [];
  for (const s of t) {
    const {
      id: l
    } = s, a = n.get(l);
    if (a && v_(r, a)) {
      const u = h_(a).reduce((d, m) => d + u_(r, m), 0), f = Number((u / 4).toFixed(4));
      o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: f
        }
      });
    }
  }
  return o.sort(f_);
};
function y_(e, t, n) {
  return {
    ...e,
    scaleX: t && n ? t.width / n.width : 1,
    scaleY: t && n ? t.height / n.height : 1
  };
}
function $S(e, t) {
  return e && t ? {
    x: e.left - t.left,
    y: e.top - t.top
  } : Jt;
}
function w_(e) {
  return function(n) {
    for (var r = arguments.length, o = new Array(r > 1 ? r - 1 : 0), s = 1; s < r; s++)
      o[s - 1] = arguments[s];
    return o.reduce((l, a) => ({
      ...l,
      top: l.top + e * a.y,
      bottom: l.bottom + e * a.y,
      left: l.left + e * a.x,
      right: l.right + e * a.x
    }), {
      ...n
    });
  };
}
const S_ = /* @__PURE__ */ w_(1);
function VS(e) {
  if (e.startsWith("matrix3d(")) {
    const t = e.slice(9, -1).split(/, /);
    return {
      x: +t[12],
      y: +t[13],
      scaleX: +t[0],
      scaleY: +t[5]
    };
  } else if (e.startsWith("matrix(")) {
    const t = e.slice(7, -1).split(/, /);
    return {
      x: +t[4],
      y: +t[5],
      scaleX: +t[0],
      scaleY: +t[3]
    };
  }
  return null;
}
function j_(e, t, n) {
  const r = VS(t);
  if (!r)
    return e;
  const {
    scaleX: o,
    scaleY: s,
    x: l,
    y: a
  } = r, c = e.left - l - (1 - o) * parseFloat(n), u = e.top - a - (1 - s) * parseFloat(n.slice(n.indexOf(" ") + 1)), f = o ? e.width / o : e.width, d = s ? e.height / s : e.height;
  return {
    width: f,
    height: d,
    top: u,
    right: c + f,
    bottom: u + d,
    left: c
  };
}
const b_ = {
  ignoreTransform: !1
};
function Is(e, t) {
  t === void 0 && (t = b_);
  let n = e.getBoundingClientRect();
  if (t.ignoreTransform) {
    const {
      transform: u,
      transformOrigin: f
    } = st(e).getComputedStyle(e);
    u && (n = j_(n, u, f));
  }
  const {
    top: r,
    left: o,
    width: s,
    height: l,
    bottom: a,
    right: c
  } = n;
  return {
    top: r,
    left: o,
    width: s,
    height: l,
    bottom: a,
    right: c
  };
}
function kg(e) {
  return Is(e, {
    ignoreTransform: !0
  });
}
function C_(e) {
  const t = e.innerWidth, n = e.innerHeight;
  return {
    top: 0,
    left: 0,
    right: t,
    bottom: n,
    width: t,
    height: n
  };
}
function k_(e, t) {
  return t === void 0 && (t = st(e).getComputedStyle(e)), t.position === "fixed";
}
function E_(e, t) {
  t === void 0 && (t = st(e).getComputedStyle(e));
  const n = /(auto|scroll|overlay)/;
  return ["overflow", "overflowX", "overflowY"].some((o) => {
    const s = t[o];
    return typeof s == "string" ? n.test(s) : !1;
  });
}
function ih(e, t) {
  const n = [];
  function r(o) {
    if (t != null && n.length >= t || !o)
      return n;
    if (rh(o) && o.scrollingElement != null && !n.includes(o.scrollingElement))
      return n.push(o.scrollingElement), n;
    if (!Ps(o) || AS(o) || n.includes(o))
      return n;
    const s = st(e).getComputedStyle(o);
    return o !== e && E_(o, s) && n.push(o), k_(o, s) ? n : r(o.parentNode);
  }
  return e ? r(e) : n;
}
function BS(e) {
  const [t] = ih(e, 1);
  return t ?? null;
}
function xu(e) {
  return !cc || !e ? null : ri(e) ? e : nh(e) ? rh(e) || e === oi(e).scrollingElement ? window : Ps(e) ? e : null : null;
}
function HS(e) {
  return ri(e) ? e.scrollX : e.scrollLeft;
}
function US(e) {
  return ri(e) ? e.scrollY : e.scrollTop;
}
function uf(e) {
  return {
    x: HS(e),
    y: US(e)
  };
}
var $e;
(function(e) {
  e[e.Forward = 1] = "Forward", e[e.Backward = -1] = "Backward";
})($e || ($e = {}));
function WS(e) {
  return !cc || !e ? !1 : e === document.scrollingElement;
}
function GS(e) {
  const t = {
    x: 0,
    y: 0
  }, n = WS(e) ? {
    height: window.innerHeight,
    width: window.innerWidth
  } : {
    height: e.clientHeight,
    width: e.clientWidth
  }, r = {
    x: e.scrollWidth - n.width,
    y: e.scrollHeight - n.height
  }, o = e.scrollTop <= t.y, s = e.scrollLeft <= t.x, l = e.scrollTop >= r.y, a = e.scrollLeft >= r.x;
  return {
    isTop: o,
    isLeft: s,
    isBottom: l,
    isRight: a,
    maxScroll: r,
    minScroll: t
  };
}
const R_ = {
  x: 0.2,
  y: 0.2
};
function N_(e, t, n, r, o) {
  let {
    top: s,
    left: l,
    right: a,
    bottom: c
  } = n;
  r === void 0 && (r = 10), o === void 0 && (o = R_);
  const {
    isTop: u,
    isBottom: f,
    isLeft: d,
    isRight: m
  } = GS(e), p = {
    x: 0,
    y: 0
  }, x = {
    x: 0,
    y: 0
  }, w = {
    height: t.height * o.y,
    width: t.width * o.x
  };
  return !u && s <= t.top + w.height ? (p.y = $e.Backward, x.y = r * Math.abs((t.top + w.height - s) / w.height)) : !f && c >= t.bottom - w.height && (p.y = $e.Forward, x.y = r * Math.abs((t.bottom - w.height - c) / w.height)), !m && a >= t.right - w.width ? (p.x = $e.Forward, x.x = r * Math.abs((t.right - w.width - a) / w.width)) : !d && l <= t.left + w.width && (p.x = $e.Backward, x.x = r * Math.abs((t.left + w.width - l) / w.width)), {
    direction: p,
    speed: x
  };
}
function P_(e) {
  if (e === document.scrollingElement) {
    const {
      innerWidth: s,
      innerHeight: l
    } = window;
    return {
      top: 0,
      left: 0,
      right: s,
      bottom: l,
      width: s,
      height: l
    };
  }
  const {
    top: t,
    left: n,
    right: r,
    bottom: o
  } = e.getBoundingClientRect();
  return {
    top: t,
    left: n,
    right: r,
    bottom: o,
    width: e.clientWidth,
    height: e.clientHeight
  };
}
function KS(e) {
  return e.reduce((t, n) => Ao(t, uf(n)), Jt);
}
function __(e) {
  return e.reduce((t, n) => t + HS(n), 0);
}
function I_(e) {
  return e.reduce((t, n) => t + US(n), 0);
}
function XS(e, t) {
  if (t === void 0 && (t = Is), !e)
    return;
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t(e);
  BS(e) && (o <= 0 || s <= 0 || n >= window.innerHeight || r >= window.innerWidth) && e.scrollIntoView({
    block: "center",
    inline: "center"
  });
}
const T_ = [["x", ["left", "right"], __], ["y", ["top", "bottom"], I_]];
class sh {
  constructor(t, n) {
    this.rect = void 0, this.width = void 0, this.height = void 0, this.top = void 0, this.bottom = void 0, this.right = void 0, this.left = void 0;
    const r = ih(n), o = KS(r);
    this.rect = {
      ...t
    }, this.width = t.width, this.height = t.height;
    for (const [s, l, a] of T_)
      for (const c of l)
        Object.defineProperty(this, c, {
          get: () => {
            const u = a(r), f = o[s] - u;
            return this.rect[c] + f;
          },
          enumerable: !0
        });
    Object.defineProperty(this, "rect", {
      enumerable: !1
    });
  }
}
class Bi {
  constructor(t) {
    this.target = void 0, this.listeners = [], this.removeAll = () => {
      this.listeners.forEach((n) => {
        var r;
        return (r = this.target) == null ? void 0 : r.removeEventListener(...n);
      });
    }, this.target = t;
  }
  add(t, n, r) {
    var o;
    (o = this.target) == null || o.addEventListener(t, n, r), this.listeners.push([t, n, r]);
  }
}
function D_(e) {
  const {
    EventTarget: t
  } = st(e);
  return e instanceof t ? e : oi(e);
}
function yu(e, t) {
  const n = Math.abs(e.x), r = Math.abs(e.y);
  return typeof t == "number" ? Math.sqrt(n ** 2 + r ** 2) > t : "x" in t && "y" in t ? n > t.x && r > t.y : "x" in t ? n > t.x : "y" in t ? r > t.y : !1;
}
var Nt;
(function(e) {
  e.Click = "click", e.DragStart = "dragstart", e.Keydown = "keydown", e.ContextMenu = "contextmenu", e.Resize = "resize", e.SelectionChange = "selectionchange", e.VisibilityChange = "visibilitychange";
})(Nt || (Nt = {}));
function Eg(e) {
  e.preventDefault();
}
function M_(e) {
  e.stopPropagation();
}
var me;
(function(e) {
  e.Space = "Space", e.Down = "ArrowDown", e.Right = "ArrowRight", e.Left = "ArrowLeft", e.Up = "ArrowUp", e.Esc = "Escape", e.Enter = "Enter", e.Tab = "Tab";
})(me || (me = {}));
const YS = {
  start: [me.Space, me.Enter],
  cancel: [me.Esc],
  end: [me.Space, me.Enter, me.Tab]
}, F_ = (e, t) => {
  let {
    currentCoordinates: n
  } = t;
  switch (e.code) {
    case me.Right:
      return {
        ...n,
        x: n.x + 25
      };
    case me.Left:
      return {
        ...n,
        x: n.x - 25
      };
    case me.Down:
      return {
        ...n,
        y: n.y + 25
      };
    case me.Up:
      return {
        ...n,
        y: n.y - 25
      };
  }
};
class lh {
  constructor(t) {
    this.props = void 0, this.autoScrollEnabled = !1, this.referenceCoordinates = void 0, this.listeners = void 0, this.windowListeners = void 0, this.props = t;
    const {
      event: {
        target: n
      }
    } = t;
    this.props = t, this.listeners = new Bi(oi(n)), this.windowListeners = new Bi(st(n)), this.handleKeyDown = this.handleKeyDown.bind(this), this.handleCancel = this.handleCancel.bind(this), this.attach();
  }
  attach() {
    this.handleStart(), this.windowListeners.add(Nt.Resize, this.handleCancel), this.windowListeners.add(Nt.VisibilityChange, this.handleCancel), setTimeout(() => this.listeners.add(Nt.Keydown, this.handleKeyDown));
  }
  handleStart() {
    const {
      activeNode: t,
      onStart: n
    } = this.props, r = t.node.current;
    r && XS(r), n(Jt);
  }
  handleKeyDown(t) {
    if (oh(t)) {
      const {
        active: n,
        context: r,
        options: o
      } = this.props, {
        keyboardCodes: s = YS,
        coordinateGetter: l = F_,
        scrollBehavior: a = "smooth"
      } = o, {
        code: c
      } = t;
      if (s.end.includes(c)) {
        this.handleEnd(t);
        return;
      }
      if (s.cancel.includes(c)) {
        this.handleCancel(t);
        return;
      }
      const {
        collisionRect: u
      } = r.current, f = u ? {
        x: u.left,
        y: u.top
      } : Jt;
      this.referenceCoordinates || (this.referenceCoordinates = f);
      const d = l(t, {
        active: n,
        context: r.current,
        currentCoordinates: f
      });
      if (d) {
        const m = Sa(d, f), p = {
          x: 0,
          y: 0
        }, {
          scrollableAncestors: x
        } = r.current;
        for (const w of x) {
          const j = t.code, {
            isTop: v,
            isRight: g,
            isLeft: y,
            isBottom: b,
            maxScroll: C,
            minScroll: E
          } = GS(w), k = P_(w), S = {
            x: Math.min(j === me.Right ? k.right - k.width / 2 : k.right, Math.max(j === me.Right ? k.left : k.left + k.width / 2, d.x)),
            y: Math.min(j === me.Down ? k.bottom - k.height / 2 : k.bottom, Math.max(j === me.Down ? k.top : k.top + k.height / 2, d.y))
          }, M = j === me.Right && !g || j === me.Left && !y, N = j === me.Down && !b || j === me.Up && !v;
          if (M && S.x !== d.x) {
            const D = w.scrollLeft + m.x, z = j === me.Right && D <= C.x || j === me.Left && D >= E.x;
            if (z && !m.y) {
              w.scrollTo({
                left: D,
                behavior: a
              });
              return;
            }
            z ? p.x = w.scrollLeft - D : p.x = j === me.Right ? w.scrollLeft - C.x : w.scrollLeft - E.x, p.x && w.scrollBy({
              left: -p.x,
              behavior: a
            });
            break;
          } else if (N && S.y !== d.y) {
            const D = w.scrollTop + m.y, z = j === me.Down && D <= C.y || j === me.Up && D >= E.y;
            if (z && !m.x) {
              w.scrollTo({
                top: D,
                behavior: a
              });
              return;
            }
            z ? p.y = w.scrollTop - D : p.y = j === me.Down ? w.scrollTop - C.y : w.scrollTop - E.y, p.y && w.scrollBy({
              top: -p.y,
              behavior: a
            });
            break;
          }
        }
        this.handleMove(t, Ao(Sa(d, this.referenceCoordinates), p));
      }
    }
  }
  handleMove(t, n) {
    const {
      onMove: r
    } = this.props;
    t.preventDefault(), r(n);
  }
  handleEnd(t) {
    const {
      onEnd: n
    } = this.props;
    t.preventDefault(), this.detach(), n();
  }
  handleCancel(t) {
    const {
      onCancel: n
    } = this.props;
    t.preventDefault(), this.detach(), n();
  }
  detach() {
    this.listeners.removeAll(), this.windowListeners.removeAll();
  }
}
lh.activators = [{
  eventName: "onKeyDown",
  handler: (e, t, n) => {
    let {
      keyboardCodes: r = YS,
      onActivation: o
    } = t, {
      active: s
    } = n;
    const {
      code: l
    } = e.nativeEvent;
    if (r.start.includes(l)) {
      const a = s.activatorNode.current;
      return a && e.target !== a ? !1 : (e.preventDefault(), o == null || o({
        event: e.nativeEvent
      }), !0);
    }
    return !1;
  }
}];
function Rg(e) {
  return !!(e && "distance" in e);
}
function Ng(e) {
  return !!(e && "delay" in e);
}
class ah {
  constructor(t, n, r) {
    var o;
    r === void 0 && (r = D_(t.event.target)), this.props = void 0, this.events = void 0, this.autoScrollEnabled = !0, this.document = void 0, this.activated = !1, this.initialCoordinates = void 0, this.timeoutId = null, this.listeners = void 0, this.documentListeners = void 0, this.windowListeners = void 0, this.props = t, this.events = n;
    const {
      event: s
    } = t, {
      target: l
    } = s;
    this.props = t, this.events = n, this.document = oi(l), this.documentListeners = new Bi(this.document), this.listeners = new Bi(r), this.windowListeners = new Bi(st(l)), this.initialCoordinates = (o = ja(s)) != null ? o : Jt, this.handleStart = this.handleStart.bind(this), this.handleMove = this.handleMove.bind(this), this.handleEnd = this.handleEnd.bind(this), this.handleCancel = this.handleCancel.bind(this), this.handleKeydown = this.handleKeydown.bind(this), this.removeTextSelection = this.removeTextSelection.bind(this), this.attach();
  }
  attach() {
    const {
      events: t,
      props: {
        options: {
          activationConstraint: n,
          bypassActivationConstraint: r
        }
      }
    } = this;
    if (this.listeners.add(t.move.name, this.handleMove, {
      passive: !1
    }), this.listeners.add(t.end.name, this.handleEnd), t.cancel && this.listeners.add(t.cancel.name, this.handleCancel), this.windowListeners.add(Nt.Resize, this.handleCancel), this.windowListeners.add(Nt.DragStart, Eg), this.windowListeners.add(Nt.VisibilityChange, this.handleCancel), this.windowListeners.add(Nt.ContextMenu, Eg), this.documentListeners.add(Nt.Keydown, this.handleKeydown), n) {
      if (r != null && r({
        event: this.props.event,
        activeNode: this.props.activeNode,
        options: this.props.options
      }))
        return this.handleStart();
      if (Ng(n)) {
        this.timeoutId = setTimeout(this.handleStart, n.delay), this.handlePending(n);
        return;
      }
      if (Rg(n)) {
        this.handlePending(n);
        return;
      }
    }
    this.handleStart();
  }
  detach() {
    this.listeners.removeAll(), this.windowListeners.removeAll(), setTimeout(this.documentListeners.removeAll, 50), this.timeoutId !== null && (clearTimeout(this.timeoutId), this.timeoutId = null);
  }
  handlePending(t, n) {
    const {
      active: r,
      onPending: o
    } = this.props;
    o(r, t, this.initialCoordinates, n);
  }
  handleStart() {
    const {
      initialCoordinates: t
    } = this, {
      onStart: n
    } = this.props;
    t && (this.activated = !0, this.documentListeners.add(Nt.Click, M_, {
      capture: !0
    }), this.removeTextSelection(), this.documentListeners.add(Nt.SelectionChange, this.removeTextSelection), n(t));
  }
  handleMove(t) {
    var n;
    const {
      activated: r,
      initialCoordinates: o,
      props: s
    } = this, {
      onMove: l,
      options: {
        activationConstraint: a
      }
    } = s;
    if (!o)
      return;
    const c = (n = ja(t)) != null ? n : Jt, u = Sa(o, c);
    if (!r && a) {
      if (Rg(a)) {
        if (a.tolerance != null && yu(u, a.tolerance))
          return this.handleCancel();
        if (yu(u, a.distance))
          return this.handleStart();
      }
      if (Ng(a) && yu(u, a.tolerance))
        return this.handleCancel();
      this.handlePending(a, u);
      return;
    }
    t.cancelable && t.preventDefault(), l(c);
  }
  handleEnd() {
    const {
      onAbort: t,
      onEnd: n
    } = this.props;
    this.detach(), this.activated || t(this.props.active), n();
  }
  handleCancel() {
    const {
      onAbort: t,
      onCancel: n
    } = this.props;
    this.detach(), this.activated || t(this.props.active), n();
  }
  handleKeydown(t) {
    t.code === me.Esc && this.handleCancel();
  }
  removeTextSelection() {
    var t;
    (t = this.document.getSelection()) == null || t.removeAllRanges();
  }
}
const A_ = {
  cancel: {
    name: "pointercancel"
  },
  move: {
    name: "pointermove"
  },
  end: {
    name: "pointerup"
  }
};
class ch extends ah {
  constructor(t) {
    const {
      event: n
    } = t, r = oi(n.target);
    super(t, A_, r);
  }
}
ch.activators = [{
  eventName: "onPointerDown",
  handler: (e, t) => {
    let {
      nativeEvent: n
    } = e, {
      onActivation: r
    } = t;
    return !n.isPrimary || n.button !== 0 ? !1 : (r == null || r({
      event: n
    }), !0);
  }
}];
const O_ = {
  move: {
    name: "mousemove"
  },
  end: {
    name: "mouseup"
  }
};
var df;
(function(e) {
  e[e.RightClick = 2] = "RightClick";
})(df || (df = {}));
class L_ extends ah {
  constructor(t) {
    super(t, O_, oi(t.event.target));
  }
}
L_.activators = [{
  eventName: "onMouseDown",
  handler: (e, t) => {
    let {
      nativeEvent: n
    } = e, {
      onActivation: r
    } = t;
    return n.button === df.RightClick ? !1 : (r == null || r({
      event: n
    }), !0);
  }
}];
const wu = {
  cancel: {
    name: "touchcancel"
  },
  move: {
    name: "touchmove"
  },
  end: {
    name: "touchend"
  }
};
class z_ extends ah {
  constructor(t) {
    super(t, wu);
  }
  static setup() {
    return window.addEventListener(wu.move.name, t, {
      capture: !1,
      passive: !1
    }), function() {
      window.removeEventListener(wu.move.name, t);
    };
    function t() {
    }
  }
}
z_.activators = [{
  eventName: "onTouchStart",
  handler: (e, t) => {
    let {
      nativeEvent: n
    } = e, {
      onActivation: r
    } = t;
    const {
      touches: o
    } = n;
    return o.length > 1 ? !1 : (r == null || r({
      event: n
    }), !0);
  }
}];
var Hi;
(function(e) {
  e[e.Pointer = 0] = "Pointer", e[e.DraggableRect = 1] = "DraggableRect";
})(Hi || (Hi = {}));
var Ca;
(function(e) {
  e[e.TreeOrder = 0] = "TreeOrder", e[e.ReversedTreeOrder = 1] = "ReversedTreeOrder";
})(Ca || (Ca = {}));
function $_(e) {
  let {
    acceleration: t,
    activator: n = Hi.Pointer,
    canScroll: r,
    draggingRect: o,
    enabled: s,
    interval: l = 5,
    order: a = Ca.TreeOrder,
    pointerCoordinates: c,
    scrollableAncestors: u,
    scrollableAncestorRects: f,
    delta: d,
    threshold: m
  } = e;
  const p = B_({
    delta: d,
    disabled: !s
  }), [x, w] = qP(), j = h.useRef({
    x: 0,
    y: 0
  }), v = h.useRef({
    x: 0,
    y: 0
  }), g = h.useMemo(() => {
    switch (n) {
      case Hi.Pointer:
        return c ? {
          top: c.y,
          bottom: c.y,
          left: c.x,
          right: c.x
        } : null;
      case Hi.DraggableRect:
        return o;
    }
  }, [n, o, c]), y = h.useRef(null), b = h.useCallback(() => {
    const E = y.current;
    if (!E)
      return;
    const k = j.current.x * v.current.x, S = j.current.y * v.current.y;
    E.scrollBy(k, S);
  }, []), C = h.useMemo(() => a === Ca.TreeOrder ? [...u].reverse() : u, [a, u]);
  h.useEffect(
    () => {
      if (!s || !u.length || !g) {
        w();
        return;
      }
      for (const E of C) {
        if ((r == null ? void 0 : r(E)) === !1)
          continue;
        const k = u.indexOf(E), S = f[k];
        if (!S)
          continue;
        const {
          direction: M,
          speed: N
        } = N_(E, S, g, t, m);
        for (const D of ["x", "y"])
          p[D][M[D]] || (N[D] = 0, M[D] = 0);
        if (N.x > 0 || N.y > 0) {
          w(), y.current = E, x(b, l), j.current = N, v.current = M;
          return;
        }
      }
      j.current = {
        x: 0,
        y: 0
      }, v.current = {
        x: 0,
        y: 0
      }, w();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      t,
      b,
      r,
      w,
      s,
      l,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(g),
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(p),
      x,
      u,
      C,
      f,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(m)
    ]
  );
}
const V_ = {
  x: {
    [$e.Backward]: !1,
    [$e.Forward]: !1
  },
  y: {
    [$e.Backward]: !1,
    [$e.Forward]: !1
  }
};
function B_(e) {
  let {
    delta: t,
    disabled: n
  } = e;
  const r = wa(t);
  return _s((o) => {
    if (n || !r || !o)
      return V_;
    const s = {
      x: Math.sign(t.x - r.x),
      y: Math.sign(t.y - r.y)
    };
    return {
      x: {
        [$e.Backward]: o.x[$e.Backward] || s.x === -1,
        [$e.Forward]: o.x[$e.Forward] || s.x === 1
      },
      y: {
        [$e.Backward]: o.y[$e.Backward] || s.y === -1,
        [$e.Forward]: o.y[$e.Forward] || s.y === 1
      }
    };
  }, [n, t, r]);
}
function H_(e, t) {
  const n = t != null ? e.get(t) : void 0, r = n ? n.node.current : null;
  return _s((o) => {
    var s;
    return t == null ? null : (s = r ?? o) != null ? s : null;
  }, [r, t]);
}
function U_(e, t) {
  return h.useMemo(() => e.reduce((n, r) => {
    const {
      sensor: o
    } = r, s = o.activators.map((l) => ({
      eventName: l.eventName,
      handler: t(l.handler, r)
    }));
    return [...n, ...s];
  }, []), [e, t]);
}
var vs;
(function(e) {
  e[e.Always = 0] = "Always", e[e.BeforeDragging = 1] = "BeforeDragging", e[e.WhileDragging = 2] = "WhileDragging";
})(vs || (vs = {}));
var ff;
(function(e) {
  e.Optimized = "optimized";
})(ff || (ff = {}));
const Pg = /* @__PURE__ */ new Map();
function W_(e, t) {
  let {
    dragging: n,
    dependencies: r,
    config: o
  } = t;
  const [s, l] = h.useState(null), {
    frequency: a,
    measure: c,
    strategy: u
  } = o, f = h.useRef(e), d = j(), m = ms(d), p = h.useCallback(function(v) {
    v === void 0 && (v = []), !m.current && l((g) => g === null ? v : g.concat(v.filter((y) => !g.includes(y))));
  }, [m]), x = h.useRef(null), w = _s((v) => {
    if (d && !n)
      return Pg;
    if (!v || v === Pg || f.current !== e || s != null) {
      const g = /* @__PURE__ */ new Map();
      for (let y of e) {
        if (!y)
          continue;
        if (s && s.length > 0 && !s.includes(y.id) && y.rect.current) {
          g.set(y.id, y.rect.current);
          continue;
        }
        const b = y.node.current, C = b ? new sh(c(b), b) : null;
        y.rect.current = C, C && g.set(y.id, C);
      }
      return g;
    }
    return v;
  }, [e, s, n, d, c]);
  return h.useEffect(() => {
    f.current = e;
  }, [e]), h.useEffect(
    () => {
      d || p();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n, d]
  ), h.useEffect(
    () => {
      s && s.length > 0 && l(null);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(s)]
  ), h.useEffect(
    () => {
      d || typeof a != "number" || x.current !== null || (x.current = setTimeout(() => {
        p(), x.current = null;
      }, a));
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [a, d, p, ...r]
  ), {
    droppableRects: w,
    measureDroppableContainers: p,
    measuringScheduled: s != null
  };
  function j() {
    switch (u) {
      case vs.Always:
        return !1;
      case vs.BeforeDragging:
        return n;
      default:
        return !n;
    }
  }
}
function uh(e, t) {
  return _s((n) => e ? n || (typeof t == "function" ? t(e) : e) : null, [t, e]);
}
function G_(e, t) {
  return uh(e, t);
}
function K_(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = uc(t), o = h.useMemo(() => {
    if (n || typeof window > "u" || typeof window.MutationObserver > "u")
      return;
    const {
      MutationObserver: s
    } = window;
    return new s(r);
  }, [r, n]);
  return h.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function fc(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = uc(t), o = h.useMemo(
    () => {
      if (n || typeof window > "u" || typeof window.ResizeObserver > "u")
        return;
      const {
        ResizeObserver: s
      } = window;
      return new s(r);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n]
  );
  return h.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function X_(e) {
  return new sh(Is(e), e);
}
function _g(e, t, n) {
  t === void 0 && (t = X_);
  const [r, o] = h.useState(null);
  function s() {
    o((c) => {
      if (!e)
        return null;
      if (e.isConnected === !1) {
        var u;
        return (u = c ?? n) != null ? u : null;
      }
      const f = t(e);
      return JSON.stringify(c) === JSON.stringify(f) ? c : f;
    });
  }
  const l = K_({
    callback(c) {
      if (e)
        for (const u of c) {
          const {
            type: f,
            target: d
          } = u;
          if (f === "childList" && d instanceof HTMLElement && d.contains(e)) {
            s();
            break;
          }
        }
    }
  }), a = fc({
    callback: s
  });
  return Dn(() => {
    s(), e ? (a == null || a.observe(e), l == null || l.observe(document.body, {
      childList: !0,
      subtree: !0
    })) : (a == null || a.disconnect(), l == null || l.disconnect());
  }, [e]), r;
}
function Y_(e) {
  const t = uh(e);
  return $S(e, t);
}
const Ig = [];
function q_(e) {
  const t = h.useRef(e), n = _s((r) => e ? r && r !== Ig && e && t.current && e.parentNode === t.current.parentNode ? r : ih(e) : Ig, [e]);
  return h.useEffect(() => {
    t.current = e;
  }, [e]), n;
}
function Q_(e) {
  const [t, n] = h.useState(null), r = h.useRef(e), o = h.useCallback((s) => {
    const l = xu(s.target);
    l && n((a) => a ? (a.set(l, uf(l)), new Map(a)) : null);
  }, []);
  return h.useEffect(() => {
    const s = r.current;
    if (e !== s) {
      l(s);
      const a = e.map((c) => {
        const u = xu(c);
        return u ? (u.addEventListener("scroll", o, {
          passive: !0
        }), [u, uf(u)]) : null;
      }).filter((c) => c != null);
      n(a.length ? new Map(a) : null), r.current = e;
    }
    return () => {
      l(e), l(s);
    };
    function l(a) {
      a.forEach((c) => {
        const u = xu(c);
        u == null || u.removeEventListener("scroll", o);
      });
    }
  }, [o, e]), h.useMemo(() => e.length ? t ? Array.from(t.values()).reduce((s, l) => Ao(s, l), Jt) : KS(e) : Jt, [e, t]);
}
function Tg(e, t) {
  t === void 0 && (t = []);
  const n = h.useRef(null);
  return h.useEffect(
    () => {
      n.current = null;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    t
  ), h.useEffect(() => {
    const r = e !== Jt;
    r && !n.current && (n.current = e), !r && n.current && (n.current = null);
  }, [e]), n.current ? Sa(e, n.current) : Jt;
}
function Z_(e) {
  h.useEffect(
    () => {
      if (!cc)
        return;
      const t = e.map((n) => {
        let {
          sensor: r
        } = n;
        return r.setup == null ? void 0 : r.setup();
      });
      return () => {
        for (const n of t)
          n == null || n();
      };
    },
    // TO-DO: Sensors length could theoretically change which would not be a valid dependency
    // eslint-disable-next-line react-hooks/exhaustive-deps
    e.map((t) => {
      let {
        sensor: n
      } = t;
      return n;
    })
  );
}
function J_(e, t) {
  return h.useMemo(() => e.reduce((n, r) => {
    let {
      eventName: o,
      handler: s
    } = r;
    return n[o] = (l) => {
      s(l, t);
    }, n;
  }, {}), [e, t]);
}
function qS(e) {
  return h.useMemo(() => e ? C_(e) : null, [e]);
}
const Dg = [];
function eI(e, t) {
  t === void 0 && (t = Is);
  const [n] = e, r = qS(n ? st(n) : null), [o, s] = h.useState(Dg);
  function l() {
    s(() => e.length ? e.map((c) => WS(c) ? r : new sh(t(c), c)) : Dg);
  }
  const a = fc({
    callback: l
  });
  return Dn(() => {
    a == null || a.disconnect(), l(), e.forEach((c) => a == null ? void 0 : a.observe(c));
  }, [e]), o;
}
function QS(e) {
  if (!e)
    return null;
  if (e.children.length > 1)
    return e;
  const t = e.children[0];
  return Ps(t) ? t : e;
}
function tI(e) {
  let {
    measure: t
  } = e;
  const [n, r] = h.useState(null), o = h.useCallback((u) => {
    for (const {
      target: f
    } of u)
      if (Ps(f)) {
        r((d) => {
          const m = t(f);
          return d ? {
            ...d,
            width: m.width,
            height: m.height
          } : m;
        });
        break;
      }
  }, [t]), s = fc({
    callback: o
  }), l = h.useCallback((u) => {
    const f = QS(u);
    s == null || s.disconnect(), f && (s == null || s.observe(f)), r(f ? t(f) : null);
  }, [t, s]), [a, c] = ya(l);
  return h.useMemo(() => ({
    nodeRef: a,
    rect: n,
    setRef: c
  }), [n, a, c]);
}
const nI = [{
  sensor: ch,
  options: {}
}, {
  sensor: lh,
  options: {}
}], rI = {
  current: {}
}, zl = {
  draggable: {
    measure: kg
  },
  droppable: {
    measure: kg,
    strategy: vs.WhileDragging,
    frequency: ff.Optimized
  },
  dragOverlay: {
    measure: Is
  }
};
class Ui extends Map {
  get(t) {
    var n;
    return t != null && (n = super.get(t)) != null ? n : void 0;
  }
  toArray() {
    return Array.from(this.values());
  }
  getEnabled() {
    return this.toArray().filter((t) => {
      let {
        disabled: n
      } = t;
      return !n;
    });
  }
  getNodeFor(t) {
    var n, r;
    return (n = (r = this.get(t)) == null ? void 0 : r.node.current) != null ? n : void 0;
  }
}
const oI = {
  activatorEvent: null,
  active: null,
  activeNode: null,
  activeNodeRect: null,
  collisions: null,
  containerNodeRect: null,
  draggableNodes: /* @__PURE__ */ new Map(),
  droppableRects: /* @__PURE__ */ new Map(),
  droppableContainers: /* @__PURE__ */ new Ui(),
  over: null,
  dragOverlay: {
    nodeRef: {
      current: null
    },
    rect: null,
    setRef: ba
  },
  scrollableAncestors: [],
  scrollableAncestorRects: [],
  measuringConfiguration: zl,
  measureDroppableContainers: ba,
  windowRect: null,
  measuringScheduled: !1
}, ZS = {
  activatorEvent: null,
  activators: [],
  active: null,
  activeNodeRect: null,
  ariaDescribedById: {
    draggable: ""
  },
  dispatch: ba,
  draggableNodes: /* @__PURE__ */ new Map(),
  over: null,
  measureDroppableContainers: ba
}, Ts = /* @__PURE__ */ h.createContext(ZS), JS = /* @__PURE__ */ h.createContext(oI);
function iI() {
  return {
    draggable: {
      active: null,
      initialCoordinates: {
        x: 0,
        y: 0
      },
      nodes: /* @__PURE__ */ new Map(),
      translate: {
        x: 0,
        y: 0
      }
    },
    droppable: {
      containers: new Ui()
    }
  };
}
function sI(e, t) {
  switch (t.type) {
    case Me.DragStart:
      return {
        ...e,
        draggable: {
          ...e.draggable,
          initialCoordinates: t.initialCoordinates,
          active: t.active
        }
      };
    case Me.DragMove:
      return e.draggable.active == null ? e : {
        ...e,
        draggable: {
          ...e.draggable,
          translate: {
            x: t.coordinates.x - e.draggable.initialCoordinates.x,
            y: t.coordinates.y - e.draggable.initialCoordinates.y
          }
        }
      };
    case Me.DragEnd:
    case Me.DragCancel:
      return {
        ...e,
        draggable: {
          ...e.draggable,
          active: null,
          initialCoordinates: {
            x: 0,
            y: 0
          },
          translate: {
            x: 0,
            y: 0
          }
        }
      };
    case Me.RegisterDroppable: {
      const {
        element: n
      } = t, {
        id: r
      } = n, o = new Ui(e.droppable.containers);
      return o.set(r, n), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: o
        }
      };
    }
    case Me.SetDroppableDisabled: {
      const {
        id: n,
        key: r,
        disabled: o
      } = t, s = e.droppable.containers.get(n);
      if (!s || r !== s.key)
        return e;
      const l = new Ui(e.droppable.containers);
      return l.set(n, {
        ...s,
        disabled: o
      }), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: l
        }
      };
    }
    case Me.UnregisterDroppable: {
      const {
        id: n,
        key: r
      } = t, o = e.droppable.containers.get(n);
      if (!o || r !== o.key)
        return e;
      const s = new Ui(e.droppable.containers);
      return s.delete(n), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: s
        }
      };
    }
    default:
      return e;
  }
}
function lI(e) {
  let {
    disabled: t
  } = e;
  const {
    active: n,
    activatorEvent: r,
    draggableNodes: o
  } = h.useContext(Ts), s = wa(r), l = wa(n == null ? void 0 : n.id);
  return h.useEffect(() => {
    if (!t && !r && s && l != null) {
      if (!oh(s) || document.activeElement === s.target)
        return;
      const a = o.get(l);
      if (!a)
        return;
      const {
        activatorNode: c,
        node: u
      } = a;
      if (!c.current && !u.current)
        return;
      requestAnimationFrame(() => {
        for (const f of [c.current, u.current]) {
          if (!f)
            continue;
          const d = JP(f);
          if (d) {
            d.focus();
            break;
          }
        }
      });
    }
  }, [r, t, o, l, s]), null;
}
function ej(e, t) {
  let {
    transform: n,
    ...r
  } = t;
  return e != null && e.length ? e.reduce((o, s) => s({
    transform: o,
    ...r
  }), n) : n;
}
function aI(e) {
  return h.useMemo(
    () => ({
      draggable: {
        ...zl.draggable,
        ...e == null ? void 0 : e.draggable
      },
      droppable: {
        ...zl.droppable,
        ...e == null ? void 0 : e.droppable
      },
      dragOverlay: {
        ...zl.dragOverlay,
        ...e == null ? void 0 : e.dragOverlay
      }
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e == null ? void 0 : e.draggable, e == null ? void 0 : e.droppable, e == null ? void 0 : e.dragOverlay]
  );
}
function cI(e) {
  let {
    activeNode: t,
    measure: n,
    initialRect: r,
    config: o = !0
  } = e;
  const s = h.useRef(!1), {
    x: l,
    y: a
  } = typeof o == "boolean" ? {
    x: o,
    y: o
  } : o;
  Dn(() => {
    if (!l && !a || !t) {
      s.current = !1;
      return;
    }
    if (s.current || !r)
      return;
    const u = t == null ? void 0 : t.node.current;
    if (!u || u.isConnected === !1)
      return;
    const f = n(u), d = $S(f, r);
    if (l || (d.x = 0), a || (d.y = 0), s.current = !0, Math.abs(d.x) > 0 || Math.abs(d.y) > 0) {
      const m = BS(u);
      m && m.scrollBy({
        top: d.y,
        left: d.x
      });
    }
  }, [t, l, a, r, n]);
}
const pc = /* @__PURE__ */ h.createContext({
  ...Jt,
  scaleX: 1,
  scaleY: 1
});
var Yn;
(function(e) {
  e[e.Uninitialized = 0] = "Uninitialized", e[e.Initializing = 1] = "Initializing", e[e.Initialized = 2] = "Initialized";
})(Yn || (Yn = {}));
const tj = /* @__PURE__ */ h.memo(function(t) {
  var n, r, o, s;
  let {
    id: l,
    accessibility: a,
    autoScroll: c = !0,
    children: u,
    sensors: f = nI,
    collisionDetection: d = zS,
    measuring: m,
    modifiers: p,
    ...x
  } = t;
  const w = h.useReducer(sI, void 0, iI), [j, v] = w, [g, y] = i_(), [b, C] = h.useState(Yn.Uninitialized), E = b === Yn.Initialized, {
    draggable: {
      active: k,
      nodes: S,
      translate: M
    },
    droppable: {
      containers: N
    }
  } = j, D = k != null ? S.get(k) : null, z = h.useRef({
    initial: null,
    translated: null
  }), P = h.useMemo(() => {
    var Xe;
    return k != null ? {
      id: k,
      // It's possible for the active node to unmount while dragging
      data: (Xe = D == null ? void 0 : D.data) != null ? Xe : rI,
      rect: z
    } : null;
  }, [k, D]), R = h.useRef(null), [_, L] = h.useState(null), [O, T] = h.useState(null), A = ms(x, Object.values(x)), I = dc("DndDescribedBy", l), $ = h.useMemo(() => N.getEnabled(), [N]), F = aI(m), {
    droppableRects: V,
    measureDroppableContainers: W,
    measuringScheduled: H
  } = W_($, {
    dragging: E,
    dependencies: [M.x, M.y],
    config: F.droppable
  }), U = H_(S, k), Y = h.useMemo(() => O ? ja(O) : null, [O]), se = _j(), re = G_(U, F.draggable.measure);
  cI({
    activeNode: k != null ? S.get(k) : null,
    config: se.layoutShiftCompensation,
    initialRect: re,
    measure: F.draggable.measure
  });
  const he = _g(U, F.draggable.measure, re), Ln = _g(U ? U.parentElement : null), X = h.useRef({
    activatorEvent: null,
    active: null,
    activeNode: U,
    collisionRect: null,
    collisions: null,
    droppableRects: V,
    draggableNodes: S,
    draggingNode: null,
    draggingNodeRect: null,
    droppableContainers: N,
    over: null,
    scrollableAncestors: [],
    scrollAdjustedTranslate: null
  }), le = N.getNodeFor((n = X.current.over) == null ? void 0 : n.id), ae = tI({
    measure: F.dragOverlay.measure
  }), ne = (r = ae.nodeRef.current) != null ? r : U, te = E ? (o = ae.rect) != null ? o : he : null, pe = !!(ae.nodeRef.current && ae.rect), xn = Y_(pe ? null : he), ro = qS(ne ? st(ne) : null), Lt = q_(E ? le ?? U : null), zn = eI(Lt), Cr = ej(p, {
    transform: {
      x: M.x - xn.x,
      y: M.y - xn.y,
      scaleX: 1,
      scaleY: 1
    },
    activatorEvent: O,
    active: P,
    activeNodeRect: he,
    containerNodeRect: Ln,
    draggingNodeRect: te,
    over: X.current.over,
    overlayNodeRect: ae.rect,
    scrollableAncestors: Lt,
    scrollableAncestorRects: zn,
    windowRect: ro
  }), Ds = Y ? Ao(Y, M) : null, Ms = Q_(Lt), hc = Tg(Ms), mc = Tg(Ms, [he]), zt = Ao(Cr, hc), oo = te ? S_(te, Cr) : null, ii = P && oo ? d({
    active: P,
    collisionRect: oo,
    droppableRects: V,
    droppableContainers: $,
    pointerCoordinates: Ds
  }) : null, ph = m_(ii, "id"), [$n, hh] = h.useState(null), kj = pe ? Cr : Ao(Cr, mc), Ej = y_(kj, (s = $n == null ? void 0 : $n.rect) != null ? s : null, he), gc = h.useRef(null), mh = h.useCallback(
    (Xe, mt) => {
      let {
        sensor: gt,
        options: Vn
      } = mt;
      if (R.current == null)
        return;
      const Et = S.get(R.current);
      if (!Et)
        return;
      const vt = Xe.nativeEvent, tn = new gt({
        active: R.current,
        activeNode: Et,
        event: vt,
        options: Vn,
        // Sensors need to be instantiated with refs for arguments that change over time
        // otherwise they are frozen in time with the stale arguments
        context: X,
        onAbort(He) {
          if (!S.get(He))
            return;
          const {
            onDragAbort: nn
          } = A.current, yn = {
            id: He
          };
          nn == null || nn(yn), g({
            type: "onDragAbort",
            event: yn
          });
        },
        onPending(He, Bn, nn, yn) {
          if (!S.get(He))
            return;
          const {
            onDragPending: li
          } = A.current, Hn = {
            id: He,
            constraint: Bn,
            initialCoordinates: nn,
            offset: yn
          };
          li == null || li(Hn), g({
            type: "onDragPending",
            event: Hn
          });
        },
        onStart(He) {
          const Bn = R.current;
          if (Bn == null)
            return;
          const nn = S.get(Bn);
          if (!nn)
            return;
          const {
            onDragStart: yn
          } = A.current, si = {
            activatorEvent: vt,
            active: {
              id: Bn,
              data: nn.data,
              rect: z
            }
          };
          Dt.unstable_batchedUpdates(() => {
            yn == null || yn(si), C(Yn.Initializing), v({
              type: Me.DragStart,
              initialCoordinates: He,
              active: Bn
            }), g({
              type: "onDragStart",
              event: si
            }), L(gc.current), T(vt);
          });
        },
        onMove(He) {
          v({
            type: Me.DragMove,
            coordinates: He
          });
        },
        onEnd: io(Me.DragEnd),
        onCancel: io(Me.DragCancel)
      });
      gc.current = tn;
      function io(He) {
        return async function() {
          const {
            active: nn,
            collisions: yn,
            over: si,
            scrollAdjustedTranslate: li
          } = X.current;
          let Hn = null;
          if (nn && li) {
            const {
              cancelDrop: ai
            } = A.current;
            Hn = {
              activatorEvent: vt,
              active: nn,
              collisions: yn,
              delta: li,
              over: si
            }, He === Me.DragEnd && typeof ai == "function" && await Promise.resolve(ai(Hn)) && (He = Me.DragCancel);
          }
          R.current = null, Dt.unstable_batchedUpdates(() => {
            v({
              type: He
            }), C(Yn.Uninitialized), hh(null), L(null), T(null), gc.current = null;
            const ai = He === Me.DragEnd ? "onDragEnd" : "onDragCancel";
            if (Hn) {
              const vc = A.current[ai];
              vc == null || vc(Hn), g({
                type: ai,
                event: Hn
              });
            }
          });
        };
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [S]
  ), Rj = h.useCallback((Xe, mt) => (gt, Vn) => {
    const Et = gt.nativeEvent, vt = S.get(Vn);
    if (
      // Another sensor is already instantiating
      R.current !== null || // No active draggable
      !vt || // Event has already been captured
      Et.dndKit || Et.defaultPrevented
    )
      return;
    const tn = {
      active: vt
    };
    Xe(gt, mt.options, tn) === !0 && (Et.dndKit = {
      capturedBy: mt.sensor
    }, R.current = Vn, mh(gt, mt));
  }, [S, mh]), gh = U_(f, Rj);
  Z_(f), Dn(() => {
    he && b === Yn.Initializing && C(Yn.Initialized);
  }, [he, b]), h.useEffect(
    () => {
      const {
        onDragMove: Xe
      } = A.current, {
        active: mt,
        activatorEvent: gt,
        collisions: Vn,
        over: Et
      } = X.current;
      if (!mt || !gt)
        return;
      const vt = {
        active: mt,
        activatorEvent: gt,
        collisions: Vn,
        delta: {
          x: zt.x,
          y: zt.y
        },
        over: Et
      };
      Dt.unstable_batchedUpdates(() => {
        Xe == null || Xe(vt), g({
          type: "onDragMove",
          event: vt
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [zt.x, zt.y]
  ), h.useEffect(
    () => {
      const {
        active: Xe,
        activatorEvent: mt,
        collisions: gt,
        droppableContainers: Vn,
        scrollAdjustedTranslate: Et
      } = X.current;
      if (!Xe || R.current == null || !mt || !Et)
        return;
      const {
        onDragOver: vt
      } = A.current, tn = Vn.get(ph), io = tn && tn.rect.current ? {
        id: tn.id,
        rect: tn.rect.current,
        data: tn.data,
        disabled: tn.disabled
      } : null, He = {
        active: Xe,
        activatorEvent: mt,
        collisions: gt,
        delta: {
          x: Et.x,
          y: Et.y
        },
        over: io
      };
      Dt.unstable_batchedUpdates(() => {
        hh(io), vt == null || vt(He), g({
          type: "onDragOver",
          event: He
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [ph]
  ), Dn(() => {
    X.current = {
      activatorEvent: O,
      active: P,
      activeNode: U,
      collisionRect: oo,
      collisions: ii,
      droppableRects: V,
      draggableNodes: S,
      draggingNode: ne,
      draggingNodeRect: te,
      droppableContainers: N,
      over: $n,
      scrollableAncestors: Lt,
      scrollAdjustedTranslate: zt
    }, z.current = {
      initial: te,
      translated: oo
    };
  }, [P, U, ii, oo, S, ne, te, V, N, $n, Lt, zt]), $_({
    ...se,
    delta: M,
    draggingRect: oo,
    pointerCoordinates: Ds,
    scrollableAncestors: Lt,
    scrollableAncestorRects: zn
  });
  const Nj = h.useMemo(() => ({
    active: P,
    activeNode: U,
    activeNodeRect: he,
    activatorEvent: O,
    collisions: ii,
    containerNodeRect: Ln,
    dragOverlay: ae,
    draggableNodes: S,
    droppableContainers: N,
    droppableRects: V,
    over: $n,
    measureDroppableContainers: W,
    scrollableAncestors: Lt,
    scrollableAncestorRects: zn,
    measuringConfiguration: F,
    measuringScheduled: H,
    windowRect: ro
  }), [P, U, he, O, ii, Ln, ae, S, N, V, $n, W, Lt, zn, F, H, ro]), Pj = h.useMemo(() => ({
    activatorEvent: O,
    activators: gh,
    active: P,
    activeNodeRect: he,
    ariaDescribedById: {
      draggable: I
    },
    dispatch: v,
    draggableNodes: S,
    over: $n,
    measureDroppableContainers: W
  }), [O, gh, P, he, v, I, S, $n, W]);
  return q.createElement(LS.Provider, {
    value: y
  }, q.createElement(Ts.Provider, {
    value: Pj
  }, q.createElement(JS.Provider, {
    value: Nj
  }, q.createElement(pc.Provider, {
    value: Ej
  }, u)), q.createElement(lI, {
    disabled: (a == null ? void 0 : a.restoreFocus) === !1
  })), q.createElement(a_, {
    ...a,
    hiddenTextDescribedById: I
  }));
  function _j() {
    const Xe = (_ == null ? void 0 : _.autoScrollEnabled) === !1, mt = typeof c == "object" ? c.enabled === !1 : c === !1, gt = E && !Xe && !mt;
    return typeof c == "object" ? {
      ...c,
      enabled: gt
    } : {
      enabled: gt
    };
  }
}), uI = /* @__PURE__ */ h.createContext(null), Mg = "button", dI = "Draggable";
function nj(e) {
  let {
    id: t,
    data: n,
    disabled: r = !1,
    attributes: o
  } = e;
  const s = dc(dI), {
    activators: l,
    activatorEvent: a,
    active: c,
    activeNodeRect: u,
    ariaDescribedById: f,
    draggableNodes: d,
    over: m
  } = h.useContext(Ts), {
    role: p = Mg,
    roleDescription: x = "draggable",
    tabIndex: w = 0
  } = o ?? {}, j = (c == null ? void 0 : c.id) === t, v = h.useContext(j ? pc : uI), [g, y] = ya(), [b, C] = ya(), E = J_(l, t), k = ms(n);
  Dn(
    () => (d.set(t, {
      id: t,
      key: s,
      node: g,
      activatorNode: b,
      data: k
    }), () => {
      const M = d.get(t);
      M && M.key === s && d.delete(t);
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [d, t]
  );
  const S = h.useMemo(() => ({
    role: p,
    tabIndex: w,
    "aria-disabled": r,
    "aria-pressed": j && p === Mg ? !0 : void 0,
    "aria-roledescription": x,
    "aria-describedby": f.draggable
  }), [r, p, w, j, x, f.draggable]);
  return {
    active: c,
    activatorEvent: a,
    activeNodeRect: u,
    attributes: S,
    isDragging: j,
    listeners: r ? void 0 : E,
    node: g,
    over: m,
    setNodeRef: y,
    setActivatorNodeRef: C,
    transform: v
  };
}
function fI() {
  return h.useContext(JS);
}
const pI = "Droppable", hI = {
  timeout: 25
};
function dh(e) {
  let {
    data: t,
    disabled: n = !1,
    id: r,
    resizeObserverConfig: o
  } = e;
  const s = dc(pI), {
    active: l,
    dispatch: a,
    over: c,
    measureDroppableContainers: u
  } = h.useContext(Ts), f = h.useRef({
    disabled: n
  }), d = h.useRef(!1), m = h.useRef(null), p = h.useRef(null), {
    disabled: x,
    updateMeasurementsFor: w,
    timeout: j
  } = {
    ...hI,
    ...o
  }, v = ms(w ?? r), g = h.useCallback(
    () => {
      if (!d.current) {
        d.current = !0;
        return;
      }
      p.current != null && clearTimeout(p.current), p.current = setTimeout(() => {
        u(Array.isArray(v.current) ? v.current : [v.current]), p.current = null;
      }, j);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [j]
  ), y = fc({
    callback: g,
    disabled: x || !l
  }), b = h.useCallback((S, M) => {
    y && (M && (y.unobserve(M), d.current = !1), S && y.observe(S));
  }, [y]), [C, E] = ya(b), k = ms(t);
  return h.useEffect(() => {
    !y || !C.current || (y.disconnect(), d.current = !1, y.observe(C.current));
  }, [C, y]), h.useEffect(
    () => (a({
      type: Me.RegisterDroppable,
      element: {
        id: r,
        key: s,
        disabled: n,
        node: C,
        rect: m,
        data: k
      }
    }), () => a({
      type: Me.UnregisterDroppable,
      key: s,
      id: r
    })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [r]
  ), h.useEffect(() => {
    n !== f.current.disabled && (a({
      type: Me.SetDroppableDisabled,
      id: r,
      key: s,
      disabled: n
    }), f.current.disabled = n);
  }, [r, s, n, a]), {
    active: l,
    rect: m,
    isOver: (c == null ? void 0 : c.id) === r,
    node: C,
    over: c,
    setNodeRef: E
  };
}
function mI(e) {
  let {
    animation: t,
    children: n
  } = e;
  const [r, o] = h.useState(null), [s, l] = h.useState(null), a = wa(n);
  return !n && !r && a && o(a), Dn(() => {
    if (!s)
      return;
    const c = r == null ? void 0 : r.key, u = r == null ? void 0 : r.props.id;
    if (c == null || u == null) {
      o(null);
      return;
    }
    Promise.resolve(t(u, s)).then(() => {
      o(null);
    });
  }, [t, r, s]), q.createElement(q.Fragment, null, n, r ? h.cloneElement(r, {
    ref: l
  }) : null);
}
const gI = {
  x: 0,
  y: 0,
  scaleX: 1,
  scaleY: 1
};
function vI(e) {
  let {
    children: t
  } = e;
  return q.createElement(Ts.Provider, {
    value: ZS
  }, q.createElement(pc.Provider, {
    value: gI
  }, t));
}
const xI = {
  position: "fixed",
  touchAction: "none"
}, yI = (e) => oh(e) ? "transform 250ms ease" : void 0, wI = /* @__PURE__ */ h.forwardRef((e, t) => {
  let {
    as: n,
    activatorEvent: r,
    adjustScale: o,
    children: s,
    className: l,
    rect: a,
    style: c,
    transform: u,
    transition: f = yI
  } = e;
  if (!a)
    return null;
  const d = o ? u : {
    ...u,
    scaleX: 1,
    scaleY: 1
  }, m = {
    ...xI,
    width: a.width,
    height: a.height,
    top: a.top,
    left: a.left,
    transform: gs.Transform.toString(d),
    transformOrigin: o && r ? d_(r, a) : void 0,
    transition: typeof f == "function" ? f(r) : f,
    ...c
  };
  return q.createElement(n, {
    className: l,
    style: m,
    ref: t
  }, s);
}), SI = (e) => (t) => {
  let {
    active: n,
    dragOverlay: r
  } = t;
  const o = {}, {
    styles: s,
    className: l
  } = e;
  if (s != null && s.active)
    for (const [a, c] of Object.entries(s.active))
      c !== void 0 && (o[a] = n.node.style.getPropertyValue(a), n.node.style.setProperty(a, c));
  if (s != null && s.dragOverlay)
    for (const [a, c] of Object.entries(s.dragOverlay))
      c !== void 0 && r.node.style.setProperty(a, c);
  return l != null && l.active && n.node.classList.add(l.active), l != null && l.dragOverlay && r.node.classList.add(l.dragOverlay), function() {
    for (const [c, u] of Object.entries(o))
      n.node.style.setProperty(c, u);
    l != null && l.active && n.node.classList.remove(l.active);
  };
}, jI = (e) => {
  let {
    transform: {
      initial: t,
      final: n
    }
  } = e;
  return [{
    transform: gs.Transform.toString(t)
  }, {
    transform: gs.Transform.toString(n)
  }];
}, bI = {
  duration: 250,
  easing: "ease",
  keyframes: jI,
  sideEffects: /* @__PURE__ */ SI({
    styles: {
      active: {
        opacity: "0"
      }
    }
  })
};
function CI(e) {
  let {
    config: t,
    draggableNodes: n,
    droppableContainers: r,
    measuringConfiguration: o
  } = e;
  return uc((s, l) => {
    if (t === null)
      return;
    const a = n.get(s);
    if (!a)
      return;
    const c = a.node.current;
    if (!c)
      return;
    const u = QS(l);
    if (!u)
      return;
    const {
      transform: f
    } = st(l).getComputedStyle(l), d = VS(f);
    if (!d)
      return;
    const m = typeof t == "function" ? t : kI(t);
    return XS(c, o.draggable.measure), m({
      active: {
        id: s,
        data: a.data,
        node: c,
        rect: o.draggable.measure(c)
      },
      draggableNodes: n,
      dragOverlay: {
        node: l,
        rect: o.dragOverlay.measure(u)
      },
      droppableContainers: r,
      measuringConfiguration: o,
      transform: d
    });
  });
}
function kI(e) {
  const {
    duration: t,
    easing: n,
    sideEffects: r,
    keyframes: o
  } = {
    ...bI,
    ...e
  };
  return (s) => {
    let {
      active: l,
      dragOverlay: a,
      transform: c,
      ...u
    } = s;
    if (!t)
      return;
    const f = {
      x: a.rect.left - l.rect.left,
      y: a.rect.top - l.rect.top
    }, d = {
      scaleX: c.scaleX !== 1 ? l.rect.width * c.scaleX / a.rect.width : 1,
      scaleY: c.scaleY !== 1 ? l.rect.height * c.scaleY / a.rect.height : 1
    }, m = {
      x: c.x - f.x,
      y: c.y - f.y,
      ...d
    }, p = o({
      ...u,
      active: l,
      dragOverlay: a,
      transform: {
        initial: c,
        final: m
      }
    }), [x] = p, w = p[p.length - 1];
    if (JSON.stringify(x) === JSON.stringify(w))
      return;
    const j = r == null ? void 0 : r({
      active: l,
      dragOverlay: a,
      ...u
    }), v = a.node.animate(p, {
      duration: t,
      easing: n,
      fill: "forwards"
    });
    return new Promise((g) => {
      v.onfinish = () => {
        j == null || j(), g();
      };
    });
  };
}
let Fg = 0;
function EI(e) {
  return h.useMemo(() => {
    if (e != null)
      return Fg++, Fg;
  }, [e]);
}
const rj = /* @__PURE__ */ q.memo((e) => {
  let {
    adjustScale: t = !1,
    children: n,
    dropAnimation: r,
    style: o,
    transition: s,
    modifiers: l,
    wrapperElement: a = "div",
    className: c,
    zIndex: u = 999
  } = e;
  const {
    activatorEvent: f,
    active: d,
    activeNodeRect: m,
    containerNodeRect: p,
    draggableNodes: x,
    droppableContainers: w,
    dragOverlay: j,
    over: v,
    measuringConfiguration: g,
    scrollableAncestors: y,
    scrollableAncestorRects: b,
    windowRect: C
  } = fI(), E = h.useContext(pc), k = EI(d == null ? void 0 : d.id), S = ej(l, {
    activatorEvent: f,
    active: d,
    activeNodeRect: m,
    containerNodeRect: p,
    draggingNodeRect: j.rect,
    over: v,
    overlayNodeRect: j.rect,
    scrollableAncestors: y,
    scrollableAncestorRects: b,
    transform: E,
    windowRect: C
  }), M = uh(m), N = CI({
    config: r,
    draggableNodes: x,
    droppableContainers: w,
    measuringConfiguration: g
  }), D = M ? j.setRef : void 0;
  return q.createElement(vI, null, q.createElement(mI, {
    animation: N
  }, d && k ? q.createElement(wI, {
    key: k,
    id: d.id,
    ref: D,
    as: a,
    activatorEvent: f,
    adjustScale: t,
    className: c,
    transition: s,
    rect: M,
    style: {
      zIndex: u,
      ...o
    },
    transform: S
  }, n) : null));
});
function oj() {
  return c_(
    Cg(ch, {
      activationConstraint: { distance: 6 }
    }),
    Cg(lh)
  );
}
function ij(e) {
  return {
    onDragStart: ({ active: t }) => `已拿起${e(String(t.id))}。`,
    onDragOver: ({ active: t, over: n }) => n ? `${e(String(t.id))}已移到${e(String(n.id))}上方。` : `${e(String(t.id))}不在可放下的位置上方。`,
    onDragEnd: ({ active: t, over: n }) => n ? `${e(String(t.id))}已放下到${e(String(n.id))}。` : `${e(String(t.id))}已放回原处。`,
    onDragCancel: ({ active: t }) => `已取消拖动，${e(String(t.id))}回到原处。`
  };
}
const sj = "按空格或回车拿起，用方向键移动，再按空格或回车放下，按 Esc 取消。", lj = (e) => {
  const t = x_(e);
  return t.length > 0 ? t : zS(e);
};
function aj({ nodes: e }) {
  return /* @__PURE__ */ i.jsx(
    "svg",
    {
      viewBox: "0 0 24 24",
      width: "20",
      height: "20",
      fill: "none",
      stroke: "currentColor",
      strokeWidth: "1.8",
      strokeLinecap: "round",
      strokeLinejoin: "round",
      "aria-hidden": "true",
      children: e.map((t, n) => q.createElement(t.tag, { key: n, ...t.attrs }))
    }
  );
}
const RI = {
  work: /* @__PURE__ */ i.jsx("path", { d: "M4 6h16M4 12h16M4 18h10" }),
  org: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("circle", { cx: "12", cy: "5", r: "2.4" }),
    /* @__PURE__ */ i.jsx("circle", { cx: "5", cy: "19", r: "2.4" }),
    /* @__PURE__ */ i.jsx("circle", { cx: "19", cy: "19", r: "2.4" }),
    /* @__PURE__ */ i.jsx("path", { d: "M12 7.4V12m0 0H5v4.6M12 12h7v4.6" })
  ] }),
  models: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("rect", { x: "7", y: "7", width: "10", height: "10", rx: "2" }),
    /* @__PURE__ */ i.jsx("path", { d: "M10 2v3M14 2v3M10 19v3M14 19v3M2 10h3M2 14h3M19 10h3M19 14h3" })
  ] }),
  settings: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("circle", { cx: "12", cy: "12", r: "3.2" }),
    /* @__PURE__ */ i.jsx("path", { d: "M12 2.8v3M12 18.2v3M2.8 12h3M18.2 12h3M5.5 5.5l2.1 2.1M16.4 16.4l2.1 2.1M18.5 5.5l-2.1 2.1M7.6 16.4l-2.1 2.1" })
  ] })
};
function NI({ view: e }) {
  return /* @__PURE__ */ i.jsx("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.9", children: RI[e] });
}
function pf(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function cj(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => cj(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function Su(e, t, n) {
  const r = [];
  for (let a = 0; a < e.length; a += t) r.push(e.slice(a, a + t));
  const o = Math.max(0, ...r.map((a) => a.reduce((c, u) => c + u.width, 0) + (a.length - 1) * n));
  let s = 0;
  const l = [];
  for (const a of r) {
    let c = 0;
    for (const u of a)
      u.roots.forEach((f) => {
        pf(f, c, s), l.push(f);
      }), c += u.width + n;
    s += Math.max(...a.map((u) => u.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, s - n) };
}
function PI(e, t, n) {
  let r = 0;
  const o = (w) => {
    r++;
    const { reports: j, ...v } = w;
    return { ...v, reports: j.map(o) };
  }, s = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), a = n.sparsePadding + (n.padding - n.sparsePadding) * l, c = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!s.length) return { roots: [], width: 0, height: 0, maxFitZoom: c };
  const u = Math.max(1, t.width - n.padding), f = Math.max(1, t.height - n.padding), d = (w) => Math.min(u / w.width, f / w.height, c), m = (w) => {
    const j = (g, y) => {
      const b = g.reports, C = b.length > 0, E = C ? y === 0 ? 1 : 2 : 3, k = E === 1 ? n.leaderWidth : E === 2 ? n.managerWidth : n.memberWidth, S = E === 1 ? n.leaderHeight : E === 2 ? n.managerHeight : n.memberHeight, M = b.map((_) => j(_, y + 1)), N = M.filter((_) => _.roots[0].leader), D = M.filter((_) => !_.roots[0].leader), z = N.length && D.length ? [...N, Su(D, 1, n.gap)] : M, P = Su(z, w, n.gap), R = Math.max(k, P.width);
      return P.roots.forEach((_) => pf(_, (R - P.width) / 2, S + n.levelGap)), {
        roots: [{
          id: g.id,
          name: g.name,
          role: g.role,
          status: g.status,
          emp: g.emp,
          x: (R - k) / 2,
          y: 0,
          width: k,
          height: S,
          depth: y,
          tier: E,
          leader: C,
          children: P.roots
        }],
        width: R,
        height: S + (P.roots.length ? n.levelGap + P.height : 0)
      };
    }, v = Su(s.map((g) => j(g, 0)), w, n.levelGap);
    return { ...v, width: v.width + a * 2, height: v.height + a * 2 };
  };
  let p = m(1), x = -1 / 0;
  for (let w = 1; w <= 6; w++) {
    const j = w === 1 ? p : m(w), v = d(j), g = j.width * j.height * v * v / Math.max(1, t.width * t.height), y = v * (0.8 + g * 0.2);
    y > x && (p = j, x = y);
  }
  return p.roots.forEach((w) => {
    pf(w, a, a), cj(w);
  }), { ...p, maxFitZoom: c };
}
function _I(e, t) {
  const n = [], r = (o) => {
    if (!o.children.length) return;
    const s = /* @__PURE__ */ new Map();
    for (const m of o.children) {
      const p = s.get(m.x) ?? [];
      p.push(m), s.set(m.x, p);
    }
    const l = [];
    for (const m of s.values())
      m.sort((p, x) => p.y - x.y), m.forEach((p, x) => l.push({
        child: p,
        x: p.x - t * (x + 1) / (m.length + 1),
        port: 0
      }));
    l.sort((m, p) => m.x - p.x), l.forEach((m, p) => {
      m.port = o.x + t / 2 + (o.width - t) * (p + 1) / (l.length + 1);
    });
    const a = l.filter((m) => m.x < m.port), c = l.filter((m) => m.x >= m.port).reverse(), u = [...a, ...c], f = o.y + o.height, d = Math.min(...o.children.map((m) => m.y));
    u.forEach((m, p) => {
      const x = f + (d - f) * (p + 1) / (u.length + 1), w = m.child.y + m.child.height / 2, j = [
        { x: m.port, y: f },
        { x: m.port, y: x },
        { x: m.x, y: x },
        { x: m.x, y: w },
        { x: m.child.x, y: w }
      ];
      n.push({
        parent: o,
        child: m.child,
        points: j,
        path: j.map((v, g) => `${g ? "L" : "M"} ${v.x} ${v.y}`).join(" ")
      });
    }), o.children.forEach(r);
  };
  return e.forEach(r), n;
}
function uj(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function II(e, t) {
  const n = new Map(e.map((c) => [c.id, c])), r = new Map(e.map((c) => [c.id, {
    id: c.id,
    name: c.name,
    role: c.role,
    status: c.status,
    emp: c,
    reports: []
  }])), o = [];
  for (const c of e) {
    const u = r.get(c.id);
    uj(c, n, t) ? o.push(u) : r.get(c.parentAgentId).reports.push(u);
  }
  const s = /* @__PURE__ */ new Set(), l = (c) => s.has(c.id) ? null : (s.add(c.id), { ...c, reports: c.reports.map(l).filter(
    (u) => u !== null
  ) }), a = o.map(l).filter(
    (c) => c !== null
  );
  for (const c of e)
    if (!s.has(c.id)) {
      const u = l(r.get(c.id));
      u && a.push(u);
    }
  return a;
}
function TI(e, t, n) {
  var a;
  const r = new Map(e.map((c) => [c.id, c])), o = [], s = /* @__PURE__ */ new Set([t]);
  let l = ((a = r.get(t)) == null ? void 0 : a.parentAgentId) ?? "";
  for (; l && l !== n && !s.has(l) && o.length < 50; ) {
    s.add(l);
    const c = r.get(l);
    if (!c) break;
    o.push(c), l = c.parentAgentId;
  }
  return o;
}
function dj(e, t) {
  const n = new Map(e.map((r) => [r.id, r]));
  return !e.some((r) => uj(r, n, t) && /总负责人/.test(r.role || ""));
}
const Ag = {
  leaderWidth: 250,
  leaderHeight: 88,
  managerWidth: 250,
  managerHeight: 88,
  memberWidth: 250,
  memberHeight: 88,
  gap: 32,
  levelGap: 44,
  padding: 40,
  sparsePadding: 48,
  fitZoomMax: 1,
  sparseFitZoomMax: 1
}, DI = [
  { view: "work", label: "工作" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" }
];
function MI({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsx(i.Fragment, { children: DI.map((n) => /* @__PURE__ */ i.jsxs(
    "button",
    {
      type: "button",
      "data-v": n.view,
      className: n.view === e.current ? "on" : "",
      onClick: () => t.onShow(n.view),
      children: [
        /* @__PURE__ */ i.jsx(NI, { view: n.view }),
        n.label
      ]
    },
    n.view
  )) });
}
function Og({ id: e, name: t }) {
  const { isOver: n, setNodeRef: r } = dh({
    id: "space:" + e,
    data: { kind: "space", companyId: e }
  });
  return /* @__PURE__ */ i.jsx(
    "span",
    {
      ref: r,
      className: "dnd-drop dnd-space" + (n ? " is-over" : ""),
      "data-dnd-space": e,
      children: t
    }
  );
}
function FI({
  node: e,
  snap: t,
  bridge: n
}) {
  const r = e.emp, o = TI(t.employees, r.id, t.jarvisId), s = o.length ? o.map((f) => f.name).join(" ← ") : "JARVIS 总负责人", { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = nj({
    id: "emp:" + r.id,
    data: { kind: "employee", employeeId: r.id },
    disabled: !t.spaces.length
  });
  return /* @__PURE__ */ i.jsxs(
    "div",
    {
      ref: c,
      className: "org-node" + (u ? " is-dragging" : ""),
      style: {
        left: e.x,
        top: e.y,
        width: e.width,
        height: e.height
      },
      children: [
        /* @__PURE__ */ i.jsxs(
          "button",
          {
            type: "button",
            className: "node",
            onClick: () => n.onPick(r.id),
            "aria-label": `${r.name}，${r.role}，上级：${s}，点开独立聊天`,
            children: [
              /* @__PURE__ */ i.jsx("span", { className: "face", children: /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: r.avatarSrc, alt: r.avatarAlt }) }),
              /* @__PURE__ */ i.jsxs("span", { children: [
                /* @__PURE__ */ i.jsxs("b", { children: [
                  r.name,
                  r.paused ? "（已暂停）" : ""
                ] }),
                /* @__PURE__ */ i.jsxs("span", { children: [
                  r.role,
                  " · ",
                  r.dept
                ] }),
                /* @__PURE__ */ i.jsx(WN, { snap: {
                  state: r.status,
                  label: r.statusLabel,
                  color: r.statusColor,
                  title: r.statusTitle
                } })
              ] })
            ]
          }
        ),
        t.spaces.length > 0 && /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "dnd-handle org-drag-handle",
            "aria-label": "拖动" + r.name + "到空间改归属",
            title: "拖到上方空间改归属（也可右键员工选「移至」）",
            ...l,
            ...a,
            children: "⠿"
          }
        )
      ]
    }
  );
}
function Lg({ snap: e, bridge: t }) {
  const n = oj(), [r, o] = h.useState(""), s = dj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "var(--sp-2) 0 var(--sp-4)" }, children: [
    /* @__PURE__ */ i.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ i.jsx("div", { style: { color: "var(--ink3)", fontSize: "var(--fs-13)" }, children: "管理所有空间与员工" })
  ] }) : null, l = e.formationText ? /* @__PURE__ */ i.jsx("div", { className: "next-steps", role: "status", children: e.formationText }) : null;
  if (!e.employees.length)
    return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      s,
      l,
      /* @__PURE__ */ i.jsx(
        be,
        {
          variant: "page",
          text: "创建第一位员工后，组织图自动生成。",
          actionLabel: "＋ 创建 Bot",
          onAction: () => t.onCreate(),
          children: /* @__PURE__ */ i.jsxs("div", { className: "next-steps", children: [
            "下一步：",
            /* @__PURE__ */ i.jsx("b", { children: "1" }),
            " 创建第一位员工 → ",
            /* @__PURE__ */ i.jsx("b", { children: "2" }),
            " 在高级设置里定汇报对象 → ",
            /* @__PURE__ */ i.jsx("b", { children: "3" }),
            " 组织图自动生成。"
          ] })
        }
      )
    ] });
  const a = II(e.employees, e.jarvisId), c = PI(
    a,
    { width: e.availWidth, height: 720 },
    Ag
  ), u = _I(c.roots, Ag.gap), f = [];
  (function j(v) {
    for (const g of v)
      f.push(g), j(g.children);
  })(c.roots);
  const d = Math.max(0.45, Math.min(1, e.availWidth / c.width)), m = (j) => {
    var v, g;
    if (j.startsWith("emp:"))
      return "员工" + (((v = e.employees.find((y) => y.id === j.slice(4))) == null ? void 0 : v.name) ?? "");
    if (j.startsWith("space:")) {
      const y = j.slice(6);
      return y ? "空间" + (((g = e.spaces.find((b) => b.id === y)) == null ? void 0 : g.name) ?? "") : "暂不归属空间";
    }
    return j;
  };
  function p(j) {
    o(String(j.active.id));
  }
  function x(j) {
    var E;
    o("");
    const v = String(((E = j.active.data.current) == null ? void 0 : E.employeeId) ?? ""), g = j.over;
    if (!v || !g) return;
    const y = g.data.current || {};
    if (y.kind !== "space") return;
    const b = e.employees.find((k) => k.id === v), C = String(y.companyId ?? "");
    b && b.companyId !== C && t.onMoveEmployee(v, C);
  }
  const w = e.employees.find(
    (j) => "emp:" + j.id === r
  );
  return /* @__PURE__ */ i.jsxs(
    tj,
    {
      sensors: n,
      collisionDetection: lj,
      onDragStart: p,
      onDragEnd: x,
      onDragCancel: () => o(""),
      accessibility: {
        announcements: ij(m),
        screenReaderInstructions: { draggable: sj }
      },
      children: [
        s,
        l,
        e.spaces.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖员工到空间改归属", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "拖员工到空间改归属：" }),
          e.spaces.map((j) => /* @__PURE__ */ i.jsx(Og, { id: j.id, name: j.name }, j.id)),
          /* @__PURE__ */ i.jsx(Og, { id: "", name: "暂不归属空间" })
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "org-scroll", children: /* @__PURE__ */ i.jsx("div", { className: "org-sizer", style: {
          width: Math.round(c.width * d),
          height: Math.round(c.height * d)
        }, children: /* @__PURE__ */ i.jsxs("div", { className: "org-canvas", style: {
          width: c.width,
          height: c.height,
          transform: `scale(${d})`
        }, children: [
          /* @__PURE__ */ i.jsx("svg", { className: "org-edges", width: c.width, height: c.height, "aria-hidden": "true", children: u.map((j, v) => /* @__PURE__ */ i.jsx("path", { d: j.path }, v)) }),
          f.map((j) => /* @__PURE__ */ i.jsx(FI, { node: j, snap: e, bridge: t }, j.id))
        ] }) }) }),
        /* @__PURE__ */ i.jsx(rj, { children: w ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: w.name }) }) : null })
      ]
    }
  );
}
let Ci = null;
function AI() {
  if (!Ci) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), Ci = import(e + "assets/org-flow.js"), Ci.catch(() => {
      Ci = null;
    });
  }
  return Ci;
}
function OI({ snap: e, bridge: t }) {
  const n = h.useRef(null), r = h.useRef(null), o = h.useRef(e);
  o.current = e;
  const s = h.useRef(t);
  s.current = t;
  const [l, a] = h.useState("loading"), c = e.employees.length > 0;
  if (h.useEffect(() => {
    if (!c) return;
    let f = !1;
    return AI().then((d) => {
      f || !n.current || (r.current ? r.current.update(o.current) : r.current = d.mount(n.current, o.current, {
        onPick: (m) => s.current.onPick(m)
      }), a("ready"));
    }).catch(() => {
      f || a("failed");
    }), () => {
      f = !0;
    };
  }, [c, e]), h.useEffect(() => () => {
    var f;
    (f = r.current) == null || f.unmount(), r.current = null;
  }, []), !c) return /* @__PURE__ */ i.jsx(Lg, { snap: e, bridge: t });
  const u = dj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "8px 0 16px" }, children: [
    /* @__PURE__ */ i.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ i.jsx("div", { style: { color: "var(--ink3)", fontSize: 13 }, children: "管理所有空间与员工" })
  ] }) : null;
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    l === "ready" ? u : null,
    /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: n,
        className: "org-flow-host",
        "data-org-flow": l,
        style: { display: l === "ready" ? void 0 : "none" }
      }
    ),
    l !== "ready" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      l === "failed" ? /* @__PURE__ */ i.jsx("p", { className: "sub", role: "status", children: "组织图交互层未加载，已显示静态组织图。" }) : null,
      /* @__PURE__ */ i.jsx(Lg, { snap: e, bridge: t })
    ] }) : null
  ] });
}
function LI({ items: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("div", { className: "spaces-h", children: /* @__PURE__ */ i.jsx("span", { children: "空间" }) }),
    e.map((n) => /* @__PURE__ */ i.jsxs(
      "button",
      {
        type: "button",
        className: "space-item",
        onClick: () => t.onOpen(n.id),
        children: [
          /* @__PURE__ */ i.jsx("span", { className: "sic", children: "▦" }),
          /* @__PURE__ */ i.jsxs("span", { children: [
            n.name,
            /* @__PURE__ */ i.jsx("small", { children: n.sub })
          ] })
        ]
      },
      n.id
    ))
  ] });
}
function zI({ cards: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "page", children: [
    /* @__PURE__ */ i.jsx("h2", { children: "空间" }),
    /* @__PURE__ */ i.jsx("p", { className: "sub", children: "员工在空间里干活，成员、主管与任务状态一目了然。" }),
    e.length ? /* @__PURE__ */ i.jsx("div", { className: "jc-space-grid", children: e.map((n) => /* @__PURE__ */ i.jsxs(
      "div",
      {
        className: "jc-space-card",
        role: "button",
        tabIndex: 0,
        onClick: () => t.onOpen(n.id),
        onKeyDown: (r) => {
          r.key === "Enter" && t.onOpen(n.id);
        },
        children: [
          /* @__PURE__ */ i.jsx("h3", { children: n.name }),
          /* @__PURE__ */ i.jsx("div", { className: "jc-space-meta", children: n.meta.map((r, o) => /* @__PURE__ */ i.jsx("span", { children: r }, o)) }),
          /* @__PURE__ */ i.jsx("div", { className: "jc-space-members", children: n.names }),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              className: "btn-p",
              onClick: (r) => {
                r.stopPropagation(), t.onOpen(n.id);
              },
              children: "打开空间"
            }
          )
        ]
      },
      n.id
    )) }) : /* @__PURE__ */ i.jsx(
      be,
      {
        variant: "page",
        title: "还没有空间",
        text: "点左上角空间菜单里的「＋ 建空间」创建第一个。"
      }
    )
  ] });
}
function $I(e, t) {
  h.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = matchMedia("(prefers-reduced-motion: reduce)"), o = () => {
      const c = window.JarvisPerf;
      return c ? c.reducedMotion() : r.matches;
    }, s = () => {
      n.querySelectorAll(".ls-actor").forEach((c) => {
        o() ? c.style.transform && (c.dataset.lsLean = c.style.transform, c.style.transform = "") : c.dataset.lsLean && (c.style.transform = c.dataset.lsLean, delete c.dataset.lsLean);
      });
    };
    r.addEventListener("change", s), window.addEventListener("jarvis-perf-change", s);
    const l = () => {
      r.removeEventListener("change", s), window.removeEventListener("jarvis-perf-change", s);
    };
    if (o()) return l;
    const a = /* @__PURE__ */ new Map();
    return n.querySelectorAll(".ls-actor").forEach((c) => {
      c.dataset.emp && a.set(c.dataset.emp, c);
    }), n.querySelectorAll('.ls-actor[data-activity="collaborating"]').forEach((c) => {
      const u = (c.dataset.collabWith || "").split(",").filter(Boolean);
      let f;
      for (const v of u)
        if (a.get(v) && v !== c.dataset.emp) {
          f = a.get(v);
          break;
        }
      if (f || n.querySelectorAll(
        '.ls-actor[data-activity="collaborating"]'
      ).forEach((g) => {
        !f && g !== c && (f = g);
      }), !f) return;
      const d = c.getBoundingClientRect(), m = f.getBoundingClientRect();
      if (!d.width || !m.width) return;
      const p = (m.left + m.width / 2 - (d.left + d.width / 2)) * 0.32;
      let x = Math.max(-64, Math.min(64, p));
      Math.abs(x) < 22 && (x = (c.dataset.emp || "") < (f.dataset.emp || "") ? 26 : -26);
      const w = Math.max(-16, Math.min(
        16,
        (m.top + m.height / 2 - (d.top + d.height / 2)) * 0.18
      ));
      c.style.transform = `translate(${x.toFixed(1)}px,${w.toFixed(1)}px)`;
      const j = c.querySelector(".ls-face");
      j && (j.style.transform = x < -4 ? "scaleX(-1)" : "");
    }), l;
  }, [e, t]);
}
function VI({ snap: e, bridge: t }) {
  const n = h.useRef(null);
  return $I(n, JSON.stringify(e.zones)), /* @__PURE__ */ i.jsxs("div", { className: "ls-stage", "data-company": e.id, ref: n, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "ls-stage-h", children: [
      /* @__PURE__ */ i.jsxs("b", { children: [
        "🏠 ",
        e.name
      ] }),
      " ",
      /* @__PURE__ */ i.jsxs("small", { children: [
        "Bot 在工位活动，状态来自",
        e.stageNote,
        "；点 Bot 进它的独立聊天"
      ] })
    ] }),
    e.memberCount ? e.zones.map((r) => /* @__PURE__ */ i.jsxs("div", { className: "ls-zone", children: [
      /* @__PURE__ */ i.jsx("span", { className: "ls-zone-h", children: r.dept }),
      /* @__PURE__ */ i.jsx("div", { className: "ls-floor", children: r.actors.map((o) => /* @__PURE__ */ i.jsxs(
        "button",
        {
          type: "button",
          className: "ls-actor",
          "data-emp": o.id,
          "data-state": o.state,
          "data-activity": o.collaborating ? "collaborating" : void 0,
          "data-collab-with": o.collaborating ? o.collabWith.join(",") : void 0,
          "aria-label": `${o.name}，${o.badgeLabel}，点开独立聊天`,
          title: o.title,
          onClick: () => t.onPick(o.id),
          children: [
            o.bubble ? /* @__PURE__ */ i.jsx("span", { className: "ls-bubble", children: o.bubble }) : null,
            /* @__PURE__ */ i.jsx("span", { className: "ls-face", children: /* @__PURE__ */ i.jsx("span", { className: "ls-body " + o.anim, children: /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: o.avatarSrc, alt: o.avatarAlt }) }) }),
            /* @__PURE__ */ i.jsx("span", { className: "ls-shadow" }),
            /* @__PURE__ */ i.jsx("span", { className: "ls-desk" }),
            /* @__PURE__ */ i.jsx("span", { className: "ls-name", children: o.name }),
            /* @__PURE__ */ i.jsxs("span", { className: "ls-state", children: [
              /* @__PURE__ */ i.jsx("i", { style: { background: o.badgeColor } }),
              o.badgeLabel
            ] })
          ]
        },
        o.id
      )) })
    ] }, r.dept)) : /* @__PURE__ */ i.jsx(
      be,
      {
        className: "ls-empty",
        text: "这个空间还没有 Bot。创建员工时选这个空间，吉祥物会自动出现在舞台上。"
      }
    )
  ] });
}
const fl = { color: "var(--ink3)", fontSize: "var(--fs-13)" };
function BI({ snap: e, bridge: t }) {
  const [n, r] = h.useState(""), [o, s] = h.useState(""), l = () => {
    t.onAddTask(n), r("");
  }, a = () => {
    t.onSendMsg(o), s("");
  };
  return /* @__PURE__ */ i.jsxs("div", { className: "sp-wrap", children: [
    /* @__PURE__ */ i.jsx("button", { type: "button", className: "chip", onClick: () => t.onBack(), children: "‹ 返回" }),
    /* @__PURE__ */ i.jsxs("h2", { style: { margin: "var(--sp-3) 0 var(--spx-2)" }, children: [
      "▦ ",
      e.name
    ] }),
    /* @__PURE__ */ i.jsxs("p", { className: "sub", children: [
      "空间 · Bot 在这里干活，部门分组、状态可见。",
      e.live ? "成员归属与状态为真实后端数据；任务/动态/成果/空间聊天仍为本机数据。" : "本机数据。"
    ] }),
    /* @__PURE__ */ i.jsx(VI, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsxs("div", { className: "sp-grid", children: [
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "部门与成员状态" }),
        e.groups.map((c) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
          /* @__PURE__ */ i.jsx("div", { className: "sp-dept", children: c.dept }),
          c.members.map((u) => /* @__PURE__ */ i.jsxs(
            "button",
            {
              type: "button",
              className: "sp-member",
              style: {
                width: "100%",
                background: "none",
                border: 0,
                cursor: "pointer",
                textAlign: "left",
                font: "inherit",
                color: "inherit"
              },
              "aria-label": `${u.name}，点开独立聊天`,
              onClick: () => t.onPick(u.id),
              children: [
                /* @__PURE__ */ i.jsx("span", { className: "face", children: /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: u.avatarSrc, alt: u.avatarAlt }) }),
                /* @__PURE__ */ i.jsx("span", { style: { flex: 1 }, children: u.name }),
                /* @__PURE__ */ i.jsxs("span", { className: "sp-badge", children: [
                  /* @__PURE__ */ i.jsx("i", { style: { background: u.badgeColor } }),
                  u.badgeLabel
                ] })
              ]
            },
            u.id
          ))
        ] }, c.dept))
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "任务清单" }),
        e.tasks.length ? e.tasks.map((c, u) => /* @__PURE__ */ i.jsxs("label", { className: "sp-task" + (c.done ? " done" : ""), children: [
          /* @__PURE__ */ i.jsx(
            "input",
            {
              type: "checkbox",
              checked: c.done,
              onChange: () => t.onToggleTask(u)
            }
          ),
          /* @__PURE__ */ i.jsxs("span", { children: [
            c.text,
            c.ownerName ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              " ",
              /* @__PURE__ */ i.jsxs("small", { style: { color: "var(--ink3)" }, children: [
                "· ",
                c.ownerName
              ] })
            ] }) : null
          ] })
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: fl, children: "还没有任务，在下面派第一个活。" }),
        /* @__PURE__ */ i.jsxs("div", { className: "sp-row", children: [
          /* @__PURE__ */ i.jsx(
            "input",
            {
              className: "spTaskIn",
              "aria-label": "派个活",
              placeholder: "派个活，例如：调研竞品价格",
              value: n,
              onChange: (c) => r(c.target.value)
            }
          ),
          /* @__PURE__ */ i.jsx("button", { type: "button", className: "btn-p", onClick: l, children: "派活" })
        ] })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "协作动态" }),
        e.acts.length ? e.acts.map((c, u) => /* @__PURE__ */ i.jsxs("div", { className: "sp-act", children: [
          c.t,
          " · ",
          c.text
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: fl, children: "协作动态会出现在这里。" })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "成果区" }),
        e.outputs.length ? e.outputs.map((c, u) => /* @__PURE__ */ i.jsxs("div", { className: "sp-act", children: [
          "📄 ",
          c
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: fl, children: "成果会沉淀在这里。" })
      ] })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "sp-card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsx("h3", { children: "空间聊天" }),
      e.msgs.length ? e.msgs.map((c, u) => /* @__PURE__ */ i.jsxs("div", { className: "sp-msg" + (c.me ? " me" : ""), children: [
        /* @__PURE__ */ i.jsx("b", { children: c.fromName }),
        " ",
        /* @__PURE__ */ i.jsx("small", { style: { color: "var(--ink3)" }, children: c.t }),
        /* @__PURE__ */ i.jsx("div", { className: "bub", children: c.text })
      ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: fl, children: "在空间里说话，成员 Bot 都看得见。" }),
      /* @__PURE__ */ i.jsxs("div", { className: "sp-row", children: [
        /* @__PURE__ */ i.jsx(
          "input",
          {
            className: "spMsgIn",
            "aria-label": "空间聊天输入",
            placeholder: "在空间里说点什么…",
            value: o,
            onChange: (c) => s(c.target.value),
            onKeyDown: (c) => {
              c.key === "Enter" && !c.nativeEvent.isComposing && c.nativeEvent.keyCode !== 229 && a();
            }
          }
        ),
        /* @__PURE__ */ i.jsx("button", { type: "button", className: "btn-p", onClick: a, children: "发送" })
      ] })
    ] })
  ] });
}
const ju = {
  display: "flex",
  gap: "var(--sp-2)",
  flexWrap: "wrap",
  alignItems: "center",
  marginBottom: "var(--sp-3)"
};
function HI({ snap: e, bridge: t }) {
  const [n, r] = h.useState(e.q);
  return h.useEffect(() => {
    r(e.q);
  }, [e.q]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("div", { style: ju, children: [
      /* @__PURE__ */ i.jsx("span", { className: "chip", children: e.live ? "真接后端" : "演示 · 不保存凭据" }),
      e.live ? e.locked ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: "已锁定" }),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "btn-p",
            onClick: () => t.onAct("unlock", ""),
            children: "解锁保险库"
          }
        )
      ] }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("span", { className: "chip", children: [
          "已解锁",
          e.total == null ? "" : ` · 共 ${e.total} 条`
        ] }),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("lock", ""),
            children: "锁定"
          }
        )
      ] }) : null,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          onClick: () => t.onAct("add", ""),
          children: "＋ 添加条目"
        }
      )
    ] }),
    /* @__PURE__ */ i.jsxs("div", { style: ju, children: [
      /* @__PURE__ */ i.jsx("span", { children: "导入归属空间" }),
      /* @__PURE__ */ i.jsx(Yd, { snap: {
        cls: "vault-import-space",
        label: "导入归属空间",
        selected: e.importSel,
        options: [{ value: "", label: "所有空间都能用" }].concat(
          e.importSpaces.map((o) => ({
            value: o.spaceId,
            label: "空间「" + o.name + "」" + (o.current ? "（当前）" : "")
          }))
        )
      } }),
      /* @__PURE__ */ i.jsxs("label", { className: "chip", style: { cursor: "pointer" }, children: [
        "导入 JSON",
        /* @__PURE__ */ i.jsx(
          "input",
          {
            type: "file",
            accept: ".json",
            style: { display: "none" },
            onChange: (o) => {
              const s = o.target.files && o.target.files[0];
              s && t.onImport(s), o.target.value = "";
            }
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          onClick: () => t.onAct("export", ""),
          children: "导出掩码备份"
        }
      )
    ] }),
    /* @__PURE__ */ i.jsxs("div", { style: ju, children: [
      e.cats.map(([o, s]) => /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip" + (e.cat === o ? " on" : ""),
          onClick: () => t.onCat(o),
          children: s
        },
        o
      )),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "jc-vault-q",
          type: "search",
          placeholder: "搜索名称/账号",
          value: n,
          "aria-label": "搜索保险库",
          style: {
            minHeight: 44,
            border: "1px solid var(--line)",
            borderRadius: "var(--rd-12)",
            padding: "0 var(--sp-3)"
          },
          onChange: (o) => {
            r(o.target.value), t.onSearch(o.target.value);
          }
        }
      )
    ] }),
    e.err ? /* @__PURE__ */ i.jsx(
      On,
      {
        variant: "card",
        title: "保险库暂时不可用",
        text: e.err,
        onRetry: () => t.onAct("retry", "")
      }
    ) : null,
    e.corruptCount ? /* @__PURE__ */ i.jsxs("div", { className: "card", role: "alert", children: [
      /* @__PURE__ */ i.jsxs("b", { children: [
        e.corruptCount,
        " 条记录损坏"
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: "已隔离显示，不影响其他条目；原始数据未删除。" })
    ] }) : null,
    e.live && e.locked ? /* @__PURE__ */ i.jsx(be, { variant: "page", title: "保险库已锁定", text: "解锁后才能查看条目列表。" }) : e.entries.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.entries.map((o) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-vault-entry": o.id, children: [
      /* @__PURE__ */ i.jsxs("div", { style: {
        display: "flex",
        gap: "var(--sp-3)",
        alignItems: "center",
        flexWrap: "wrap"
      }, children: [
        /* @__PURE__ */ i.jsx("b", { style: { flex: "1 1 160px", minWidth: 0 }, children: o.label }),
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: o.typeLabel }),
        /* @__PURE__ */ i.jsx(UN, { snap: {
          scope: o.ownScope,
          spaceId: o.ownSpaceId,
          label: o.ownLabel
        } })
      ] }),
      o.sub ? /* @__PURE__ */ i.jsx("p", { children: o.sub }) : null,
      /* @__PURE__ */ i.jsx("p", { children: o.secretPresent ? "凭据已保存（掩码显示）" : "无凭据字段" }),
      /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }, children: [
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("reveal", o.id),
            children: "查看"
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("edit", o.id),
            children: "编辑"
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("use", o.id),
            children: "让员工使用"
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("del", o.id),
            children: "删除"
          }
        )
      ] })
    ] }, o.id)) }) : /* @__PURE__ */ i.jsx(
      be,
      {
        variant: "page",
        title: "还没有条目",
        text: "添加第一条登录信息、支付卡、联系信息或环境密钥。"
      }
    )
  ] });
}
const bu = /* @__PURE__ */ new Map();
function uo(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = bu.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    bu.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = An(n), r._jcEl = n, bu.set(e, r)), r.render(t), !0;
}
function fD(e) {
  return {
    renderNav(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(MI, { snap: n, bridge: e.nav }));
    },
    renderOrg(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(OI, { snap: n, bridge: e.org }));
    },
    renderSpaces(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(LI, { items: n, bridge: e.spaces }));
    },
    renderSpacePage(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(zI, { cards: n, bridge: e.spaces }) : null);
    },
    renderCompany(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(BI, { snap: n, bridge: e.company }) : null);
    },
    renderVault(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(HI, { snap: n, bridge: e.vault }) : null);
    }
  };
}
/*!
* tabbable 6.5.3
* @license MIT, https://github.com/focus-trap/tabbable/blob/master/LICENSE
*/
var fj = [
  "input:not([inert]):not([inert] *)",
  "select:not([inert]):not([inert] *)",
  "textarea:not([inert]):not([inert] *)",
  "a[href]:not([inert]):not([inert] *)",
  "area[href]:not([inert]):not([inert] *)",
  "button:not([inert]):not([inert] *)",
  "[tabindex]:not(slot):not([inert]):not([inert] *)",
  "audio[controls]:not([inert]):not([inert] *)",
  "video[controls]:not([inert]):not([inert] *)",
  // 🔺 CAREFUL: only the valid editable states make an element focusable on its own;
  //  an invalid value (e.g. 'bogus', 'inherit') means the element inherits its parent's
  //  state and isn't an editing host. Keep these in sync with `isContentEditable()`.
  '[contenteditable=""]:not([inert]):not([inert] *)',
  '[contenteditable="true" i]:not([inert]):not([inert] *)',
  '[contenteditable="plaintext-only" i]:not([inert]):not([inert] *)',
  "details>summary:first-of-type:not([inert]):not([inert] *)",
  "details:not([inert]):not([inert] *)"
], ka = /* @__PURE__ */ fj.join(","), pj = typeof Element > "u", xr = pj ? function() {
} : Element.prototype.matches || Element.prototype.msMatchesSelector || Element.prototype.webkitMatchesSelector, hj = !pj && Element.prototype.getRootNode ? function(e) {
  return e == null || e.getRootNode == null ? void 0 : e.getRootNode();
} : function(e) {
  return e == null ? void 0 : e.ownerDocument;
}, xs = function(t, n) {
  n === void 0 && (n = !0);
  var r = !!(t != null && t.hasAttribute != null && t.hasAttribute("inert")), o = r || n && t && // closest does not exist on shadow roots, so we fall back to a manual
  // lookup upward, in case it is not defined.
  (typeof t.closest == "function" ? t.closest("[inert]") : xs(t.parentNode));
  return o;
}, UI = function(t) {
  if (t.tagName !== "DIALOG" || !t.open)
    return !1;
  try {
    return xr.call(t, ":modal");
  } catch {
    return !1;
  }
}, mj = function(t) {
  for (var n = t; n; ) {
    if (xs(n, !1))
      return !0;
    if (UI(n))
      return !1;
    var r = n.assignedSlot || n.parentNode;
    n = (r == null ? void 0 : r.nodeType) === 11 && r.host ? r.host : r;
  }
  return !1;
}, WI = function(t) {
  var n, r = t == null || t.getAttribute == null || (n = t.getAttribute("contenteditable")) == null ? void 0 : n.toLowerCase();
  return r === "" || r === "true" || r === "plaintext-only";
}, gj = function(t, n, r) {
  if (xs(t))
    return [];
  var o = Array.prototype.slice.apply(t.querySelectorAll(ka));
  return n && xr.call(t, ka) && o.unshift(t), o = o.filter(r), o;
}, Ea = function(t, n, r) {
  for (var o = [], s = Array.from(t); s.length; ) {
    var l = s.shift();
    if (!xs(l, !1))
      if (l.tagName === "SLOT") {
        var a = l.assignedElements(), c = a.length ? a : l.children, u = Ea(c, !0, r);
        r.flatten ? o.push.apply(o, u) : o.push({
          scopeParent: l,
          candidates: u
        });
      } else {
        var f = xr.call(l, ka);
        f && r.filter(l) && (n || !t.includes(l)) && o.push(l);
        var d = l.shadowRoot || // check for an undisclosed shadow
        typeof r.getShadowRoot == "function" && r.getShadowRoot(l), m = !xs(d, !1) && (!r.shadowRootFilter || r.shadowRootFilter(l));
        if (d && m) {
          var p = Ea(d === !0 ? l.children : d.children, !0, r);
          r.flatten ? o.push.apply(o, p) : o.push({
            scopeParent: l,
            candidates: p
          });
        } else
          s.unshift.apply(s, l.children);
      }
  }
  return o;
}, vj = function(t) {
  return !isNaN(parseInt(t.getAttribute("tabindex"), 10));
}, Ir = function(t) {
  if (!t)
    throw new Error("No node provided");
  return t.tabIndex < 0 && (/^(AUDIO|VIDEO|DETAILS)$/.test(t.tagName) || WI(t)) && !vj(t) ? 0 : t.tabIndex;
}, GI = function(t, n) {
  var r = Ir(t);
  return r < 0 && n && !vj(t) ? 0 : r;
}, KI = function(t, n) {
  return t.tabIndex === n.tabIndex ? t.documentOrder - n.documentOrder : t.tabIndex - n.tabIndex;
}, xj = function(t) {
  return t.tagName === "INPUT";
}, XI = function(t) {
  return xj(t) && t.type === "hidden";
}, YI = function(t) {
  var n = t.tagName === "DETAILS" && Array.prototype.slice.apply(t.children).some(function(r) {
    return r.tagName === "SUMMARY";
  });
  return n;
}, qI = function(t, n) {
  for (var r = 0; r < t.length; r++)
    if (t[r].checked && t[r].form === n)
      return t[r];
}, QI = function(t) {
  if (!t.name)
    return !0;
  var n = t.form || hj(t), r = function(a) {
    return n.querySelectorAll('input[type="radio"][name="' + a + '"]');
  }, o;
  if (typeof window < "u" && typeof window.CSS < "u" && typeof window.CSS.escape == "function")
    o = r(window.CSS.escape(t.name));
  else
    try {
      o = r(t.name);
    } catch (l) {
      return console.error("Looks like you have a radio button with a name attribute containing invalid CSS selector characters and need the CSS.escape polyfill: %s", l.message), !1;
    }
  var s = qI(o, t.form);
  return !s || s === t;
}, ZI = function(t) {
  return xj(t) && t.type === "radio";
}, JI = function(t) {
  return ZI(t) && !QI(t);
}, zg = function(t) {
  var n = t.getBoundingClientRect(), r = n.width, o = n.height;
  return r === 0 && o === 0;
}, eT = function(t, n) {
  var r = n.displayCheck, o = n.getShadowRoot;
  if (r === "full-native" && "checkVisibility" in t) {
    var s = t.checkVisibility({
      // Checking opacity might be desirable for some use cases, but natively,
      // opacity zero elements _are_ focusable and tabbable.
      checkOpacity: !1,
      opacityProperty: !1,
      contentVisibilityAuto: !0,
      visibilityProperty: !0,
      // This is an alias for `visibilityProperty`. Contemporary browsers
      // support both. However, this alias has wider browser support (Chrome
      // >= 105 and Firefox >= 106, vs. Chrome >= 121 and Firefox >= 122), so
      // we include it anyway.
      checkVisibilityCSS: !0
    });
    return !s;
  }
  var l = getComputedStyle(t), a = l.visibility;
  if (a === "hidden" || a === "collapse")
    return !0;
  var c = xr.call(t, "details>summary:first-of-type"), u = c ? t.parentElement : t;
  if (xr.call(u, "details:not([open]) *"))
    return !0;
  if (!r || r === "full" || // full-native can run this branch when it falls through in case
  // Element#checkVisibility is unsupported
  r === "full-native" || r === "legacy-full") {
    if (typeof o == "function") {
      for (var f = t; t; ) {
        var d = t.parentElement, m = hj(t);
        if (d && !d.shadowRoot && o(d) === !0)
          return zg(t);
        t.assignedSlot ? t = t.assignedSlot : !d && m !== t.ownerDocument ? t = m.host : t = d;
      }
      t = f;
    }
    if (t.isConnected)
      return !t.getClientRects().length;
    if (r !== "legacy-full")
      return !0;
  } else if (r === "non-zero-area")
    return zg(t);
  return !1;
}, tT = function(t) {
  if (/^(INPUT|BUTTON|SELECT|TEXTAREA)$/.test(t.tagName))
    for (var n = t.parentElement; n; ) {
      if (n.tagName === "FIELDSET" && n.disabled) {
        for (var r = 0; r < n.children.length; r++) {
          var o = n.children.item(r);
          if (o.tagName === "LEGEND")
            return xr.call(n, "fieldset[disabled] *") ? !0 : !o.contains(t);
        }
        return !0;
      }
      n = n.parentElement;
    }
  return !1;
}, Ra = function(t, n) {
  return !(n.disabled || XI(n) || eT(n, t) || // For a details element with a summary, the summary element gets the focus
  YI(n) || tT(n));
}, hf = function(t, n) {
  return !(JI(n) || Ir(n) < 0 || !Ra(t, n));
}, nT = function(t) {
  var n = parseInt(t.getAttribute("tabindex"), 10);
  return !!(isNaN(n) || n >= 0);
}, yj = function(t) {
  var n = [], r = [];
  return t.forEach(function(o, s) {
    var l = !!o.scopeParent, a = l ? o.scopeParent : o, c = GI(a, l), u = l ? yj(o.candidates) : a;
    c === 0 ? l ? n.push.apply(n, u) : n.push(a) : r.push({
      documentOrder: s,
      tabIndex: c,
      item: o,
      isScope: l,
      content: u
    });
  }), r.sort(KI).reduce(function(o, s) {
    return s.isScope ? o.push.apply(o, s.content) : o.push(s.content), o;
  }, []).concat(n);
}, rT = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ea([t], n.includeContainer, {
    filter: hf.bind(null, n),
    flatten: !1,
    getShadowRoot: n.getShadowRoot,
    shadowRootFilter: nT
  }) : r = gj(t, n.includeContainer, hf.bind(null, n)), yj(r);
}, oT = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ea([t], n.includeContainer, {
    filter: Ra.bind(null, n),
    flatten: !0,
    getShadowRoot: n.getShadowRoot
  }) : r = gj(t, n.includeContainer, Ra.bind(null, n)), r;
}, fo = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return xr.call(t, ka) === !1 || mj(t) ? !1 : hf(n, t);
}, iT = /* @__PURE__ */ fj.concat("iframe:not([inert]):not([inert] *)").join(","), Cu = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return xr.call(t, iT) === !1 || mj(t) ? !1 : Ra(n, t);
};
/*!
* focus-trap 8.2.6
* @license MIT, https://github.com/focus-trap/focus-trap/blob/master/LICENSE
*/
function mf(e, t) {
  (t == null || t > e.length) && (t = e.length);
  for (var n = 0, r = Array(t); n < t; n++) r[n] = e[n];
  return r;
}
function sT(e) {
  if (Array.isArray(e)) return mf(e);
}
function $g(e, t) {
  var n = typeof Symbol < "u" && e[Symbol.iterator] || e["@@iterator"];
  if (!n) {
    if (Array.isArray(e) || (n = wj(e)) || t) {
      n && (e = n);
      var r = 0, o = function() {
      };
      return {
        s: o,
        n: function() {
          return r >= e.length ? {
            done: !0
          } : {
            done: !1,
            value: e[r++]
          };
        },
        e: function(c) {
          throw c;
        },
        f: o
      };
    }
    throw new TypeError(`Invalid attempt to iterate non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
  }
  var s, l = !0, a = !1;
  return {
    s: function() {
      n = n.call(e);
    },
    n: function() {
      var c = n.next();
      return l = c.done, c;
    },
    e: function(c) {
      a = !0, s = c;
    },
    f: function() {
      try {
        l || n.return == null || n.return();
      } finally {
        if (a) throw s;
      }
    }
  };
}
function lT(e, t, n) {
  return (t = fT(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function aT(e) {
  if (typeof Symbol < "u" && e[Symbol.iterator] != null || e["@@iterator"] != null) return Array.from(e);
}
function cT() {
  throw new TypeError(`Invalid attempt to spread non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function Vg(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function Bg(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? Vg(Object(n), !0).forEach(function(r) {
      lT(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : Vg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function uT(e) {
  return sT(e) || aT(e) || wj(e) || cT();
}
function dT(e, t) {
  if (typeof e != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (typeof r != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function fT(e) {
  var t = dT(e, "string");
  return typeof t == "symbol" ? t : t + "";
}
function wj(e, t) {
  if (e) {
    if (typeof e == "string") return mf(e, t);
    var n = {}.toString.call(e).slice(8, -1);
    return n === "Object" && e.constructor && (n = e.constructor.name), n === "Map" || n === "Set" ? Array.from(e) : n === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(n) ? mf(e, t) : void 0;
  }
}
var ki = /* @__PURE__ */ new WeakMap(), Zn = /* @__PURE__ */ new WeakMap(), ku = function(t) {
  var n = t == null ? void 0 : t.preexistingTrap;
  if (n) {
    var r = Zn.get(n);
    r === 1 ? Zn.delete(n) : Zn.set(n, r - 1), t.preexistingTrap = void 0;
  }
}, cn = {
  // Returns the trap from the top of the stack.
  getActiveTrap: function(t) {
    return (t == null ? void 0 : t.length) > 0 ? t[t.length - 1] : null;
  },
  // Pauses the currently active trap, then adds a new trap to the stack.
  activateTrap: function(t, n) {
    var r = cn.getActiveTrap(t);
    n !== r && cn.pauseTrap(t);
    var o = t.indexOf(n);
    o === -1 || t.splice(o, 1), t.push(n);
  },
  // Removes the trap from the top of the stack, then unpauses the next trap down.
  deactivateTrap: function(t, n) {
    var r = t.indexOf(n);
    r !== -1 && t.splice(r, 1), cn.unpauseTrap(t);
  },
  // Pauses the trap at the top of the stack.
  pauseTrap: function(t) {
    var n = cn.getActiveTrap(t);
    n == null || n._setPausedState(!0);
  },
  // Unpauses the trap at the top of the stack.
  unpauseTrap: function(t) {
    var n = cn.getActiveTrap(t);
    n && !n._isManuallyPaused() && n._setPausedState(!1);
  }
}, pT = function(t) {
  return t.tagName && t.tagName.toLowerCase() === "input" && typeof t.select == "function";
}, hT = function(t) {
  return (t == null ? void 0 : t.key) === "Escape" || (t == null ? void 0 : t.key) === "Esc" || (t == null ? void 0 : t.keyCode) === 27;
}, Wi = function(t) {
  return (t == null ? void 0 : t.key) === "Tab" || (t == null ? void 0 : t.keyCode) === 9;
}, mT = function(t) {
  return Wi(t) && !t.shiftKey;
}, gT = function(t) {
  return Wi(t) && t.shiftKey;
}, Hg = function(t) {
  return setTimeout(t, 0);
}, Ei = function(t) {
  for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
    r[o - 1] = arguments[o];
  return typeof t == "function" ? t.apply(void 0, r) : t;
}, pl = function(t) {
  return t.target.shadowRoot && typeof t.composedPath == "function" ? t.composedPath()[0] : t.target;
}, vT = [], xT = function(t, n) {
  var r = (n == null ? void 0 : n.document) || document, o = (n == null ? void 0 : n.trapStack) || vT, s = Bg({
    returnFocusOnDeactivate: !0,
    escapeDeactivates: !0,
    delayInitialFocus: !0,
    delayReturnFocus: !0,
    isolateSubtrees: !1,
    isKeyForward: mT,
    isKeyBackward: gT
  }, n), l = {
    // containers given to createFocusTrap()
    /** @type {Array<HTMLElement>} */
    containers: [],
    // list of objects identifying tabbable nodes in `containers` in the trap
    // NOTE: it's possible that a group has no tabbable nodes if nodes get removed while the trap
    //  is active, but the trap should never get to a state where there isn't at least one group
    //  with at least one tabbable node in it (that would lead to an error condition that would
    //  result in an error being thrown)
    /** @type {Array<{
     *    container: HTMLElement,
     *    tabbableNodes: Array<HTMLElement>, // empty if none
     *    focusableNodes: Array<HTMLElement>, // empty if none
     *    posTabIndexesFound: boolean,
     *    firstTabbableNode: HTMLElement|undefined,
     *    lastTabbableNode: HTMLElement|undefined,
     *    firstDomTabbableNode: HTMLElement|undefined,
     *    lastDomTabbableNode: HTMLElement|undefined,
     *    nextTabbableNode: (node: HTMLElement, forward: boolean) => HTMLElement|undefined
     *  }>}
     */
    containerGroups: [],
    // same order/length as `containers` list
    // references to objects in `containerGroups`, but only those that actually have
    //  tabbable nodes in them
    // NOTE: same order as `containers` and `containerGroups`, but __not necessarily__
    //  the same length
    tabbableGroups: [],
    // references to nodes that are siblings to the ancestors of this trap's containers.
    /** @type {Set<HTMLElement>} */
    adjacentElements: /* @__PURE__ */ new Set(),
    // references to nodes that were inert or aria-hidden before the trap was activated.
    /** @type {Set<HTMLElement>} */
    alreadySilent: /* @__PURE__ */ new Set(),
    subtreeIsolated: !1,
    // Tracks the current activation and any prior trap whose isolation it suspended.
    activation: void 0,
    nodeFocusedBeforeActivation: null,
    mostRecentlyFocusedNode: null,
    active: !1,
    paused: !1,
    manuallyPaused: !1,
    // timer ID for when delayInitialFocus is true and initial focus in this trap
    //  has been delayed during activation
    delayInitialFocusTimer: void 0,
    // unique token for the unpause in progress, if any, so a cancelled unpause (e.g. the trap
    //  was deactivated or paused again before it finished) doesn't finish later
    unpausing: void 0,
    // the most recent KeyboardEvent for the configured nav key (typically [SHIFT+]TAB), if any
    recentNavEvent: void 0
  }, a, c = function(R, _, L) {
    return R && R[_] !== void 0 ? R[_] : s[L || _];
  }, u = function(R, _) {
    var L = typeof (_ == null ? void 0 : _.composedPath) == "function" ? _.composedPath() : void 0;
    return l.containerGroups.findIndex(function(O) {
      var T = O.container, A = O.tabbableNodes;
      return T.contains(R) || // fall back to explicit tabbable search which will take into consideration any
      //  web components if the `tabbableOptions.getShadowRoot` option was used for
      //  the trap, enabling shadow DOM support in tabbable (`Node.contains()` doesn't
      //  look inside web components even if open)
      (L == null ? void 0 : L.includes(T)) || A.find(function(I) {
        return I === R;
      });
    });
  }, f = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : {}, L = _.hasFallback, O = L === void 0 ? !1 : L, T = _.params, A = T === void 0 ? [] : T, I = s[R];
    if (typeof I == "function" && (I = I.apply(void 0, uT(A))), I === !0 && (I = void 0), !I) {
      if (I === void 0 || I === !1)
        return I;
      throw new Error("`".concat(R, "` was specified but was not a node, or did not return a node"));
    }
    var $ = I;
    if (typeof I == "string") {
      try {
        $ = r.querySelector(I);
      } catch (F) {
        throw new Error("`".concat(R, '` appears to be an invalid selector; error="').concat(F.message, '"'), {
          cause: F
        });
      }
      if (!$ && !O)
        throw new Error("`".concat(R, "` as selector refers to no known node"));
    }
    return $;
  }, d = function(R) {
    var _ = R.activeElement;
    return _ ? _.shadowRoot && _.shadowRoot.activeElement !== null ? d(_.shadowRoot) : _ : null;
  }, m = function() {
    var R = f("initialFocus", {
      hasFallback: !0
    });
    if (R === !1)
      return !1;
    if (R === void 0 || R && !Cu(R, s.tabbableOptions)) {
      var _ = d(r);
      if (u(_) >= 0)
        R = _;
      else {
        var L = l.tabbableGroups[0], O = L && L.firstTabbableNode;
        R = O || f("fallbackFocus");
      }
    } else R === null && (R = f("fallbackFocus"));
    if (!R)
      throw new Error("Your focus-trap needs to have at least one focusable element");
    return R;
  }, p = function() {
    if (l.containerGroups = l.containers.map(function(R) {
      var _ = rT(R, s.tabbableOptions), L = oT(R, s.tabbableOptions), O = _.length > 0 ? _[0] : void 0, T = _.length > 0 ? _[_.length - 1] : void 0, A = L.find(function(F) {
        return fo(F);
      }), I = L.slice().reverse().find(function(F) {
        return fo(F);
      }), $ = !!_.find(function(F) {
        return Ir(F) > 0;
      });
      return {
        container: R,
        tabbableNodes: _,
        focusableNodes: L,
        /** True if at least one node with positive `tabindex` was found in this container. */
        posTabIndexesFound: $,
        /** First tabbable node in container, __tabindex__ order; `undefined` if none. */
        firstTabbableNode: O,
        /** Last tabbable node in container, __tabindex__ order; `undefined` if none. */
        lastTabbableNode: T,
        // NOTE: DOM order is NOT NECESSARILY "document position" order, but figuring that out
        //  would require more than just https://developer.mozilla.org/en-US/docs/Web/API/Node/compareDocumentPosition
        //  because that API doesn't work with Shadow DOM as well as it should (@see
        //  https://github.com/whatwg/dom/issues/320) and since this first/last is only needed, so far,
        //  to address an edge case related to positive tabindex support, this seems like a much easier,
        //  "close enough most of the time" alternative for positive tabindexes which should generally
        //  be avoided anyway...
        /** First tabbable node in container, __DOM__ order; `undefined` if none. */
        firstDomTabbableNode: A,
        /** Last tabbable node in container, __DOM__ order; `undefined` if none. */
        lastDomTabbableNode: I,
        /**
         * Finds the __tabbable__ node that follows the given node in the specified direction,
         *  in this container, if any.
         * @param {HTMLElement} node
         * @param {boolean} [forward] True if going in forward tab order; false if going
         *  in reverse.
         * @returns {HTMLElement|undefined} The next tabbable node, if any.
         */
        nextTabbableNode: function(V) {
          var W = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !0, H = _.indexOf(V);
          return H < 0 ? W ? L.slice(L.indexOf(V) + 1).find(function(U) {
            return fo(U);
          }) : L.slice(0, L.indexOf(V)).reverse().find(function(U) {
            return fo(U);
          }) : _[H + (W ? 1 : -1)];
        }
      };
    }), l.tabbableGroups = l.containerGroups.filter(function(R) {
      return R.tabbableNodes.length > 0;
    }), l.tabbableGroups.length <= 0 && !f("fallbackFocus"))
      throw new Error("Your focus-trap must have at least one container with at least one tabbable node in it at all times");
    if (l.containerGroups.find(function(R) {
      return R.posTabIndexesFound;
    }) && l.containerGroups.length > 1)
      throw new Error("At least one node with a positive tabindex was found in one of your focus-trap's multiple containers. Positive tabindexes are only supported in single-container focus-traps.");
  }, x = function(R) {
    if (R !== !1) {
      if (R === d(r)) {
        l.mostRecentlyFocusedNode = R;
        return;
      }
      if (!R || !R.focus) {
        x(m());
        return;
      }
      R.focus({
        preventScroll: !!s.preventScroll
      }), l.mostRecentlyFocusedNode = R, pT(R) && R.select();
    }
  }, w = function(R) {
    var _ = f("setReturnFocus", {
      params: [R]
    });
    return _ || (_ === !1 ? !1 : R);
  }, j = function(R) {
    var _ = R.target, L = R.event, O = R.isBackward, T = O === void 0 ? !1 : O;
    _ = _ || pl(L), p();
    var A = null;
    if (l.tabbableGroups.length > 0) {
      var I = u(_, L), $ = I >= 0 ? l.containerGroups[I] : void 0;
      if (I < 0)
        T ? A = l.tabbableGroups[l.tabbableGroups.length - 1].lastTabbableNode : A = l.tabbableGroups[0].firstTabbableNode;
      else if (T) {
        var F = l.tabbableGroups.findIndex(function(re) {
          var he = re.firstTabbableNode;
          return _ === he;
        });
        if (F < 0 && ($.container === _ || Cu(_, s.tabbableOptions) && !fo(_, s.tabbableOptions) && !$.nextTabbableNode(_, !1)) && (F = Math.max(0, l.tabbableGroups.findIndex(function(re) {
          return l.containerGroups.indexOf(re) >= I;
        }))), F >= 0) {
          var V = F === 0 ? l.tabbableGroups.length - 1 : F - 1, W = l.tabbableGroups[V];
          A = Ir(_) >= 0 ? W.lastTabbableNode : W.lastDomTabbableNode;
        } else Wi(L) || (A = $.nextTabbableNode(_, !1));
      } else {
        var H = l.tabbableGroups.findIndex(function(re) {
          var he = re.lastTabbableNode;
          return _ === he;
        });
        if (H < 0 && ($.container === _ || Cu(_, s.tabbableOptions) && !fo(_, s.tabbableOptions) && !$.nextTabbableNode(_))) {
          var U = l.tabbableGroups.findIndex(function(re) {
            return l.containerGroups.indexOf(re) > I;
          });
          H = U > 0 ? U - 1 : l.tabbableGroups.length - 1;
        }
        if (H >= 0) {
          var Y = H === l.tabbableGroups.length - 1 ? 0 : H + 1, se = l.tabbableGroups[Y];
          A = Ir(_) >= 0 ? se.firstTabbableNode : se.firstDomTabbableNode;
        } else Wi(L) || (A = $.nextTabbableNode(_));
      }
    } else
      A = f("fallbackFocus");
    return A;
  }, v = function(R) {
    var _ = pl(R);
    if (!(u(_, R) >= 0)) {
      if (Ei(s.clickOutsideDeactivates, R)) {
        a.deactivate({
          // NOTE: by setting `returnFocus: false`, deactivate() will do nothing,
          //  which will result in the outside click setting focus to the node
          //  that was clicked (and if not focusable, to "nothing"); by setting
          //  `returnFocus: true`, we'll attempt to re-focus the node originally-focused
          //  on activation (or the configured `setReturnFocus` node), whether the
          //  outside click was on a focusable node or not
          returnFocus: s.returnFocusOnDeactivate
        });
        return;
      }
      Ei(s.allowOutsideClick, R) || R.preventDefault();
    }
  }, g = function(R) {
    var _ = pl(R), L = u(_, R) >= 0;
    if (L || _ instanceof Document)
      L && (l.mostRecentlyFocusedNode = _);
    else {
      R.stopImmediatePropagation();
      var O, T = !0;
      if (l.mostRecentlyFocusedNode)
        if (Ir(l.mostRecentlyFocusedNode) > 0) {
          var A = u(l.mostRecentlyFocusedNode), I = l.containerGroups[A].tabbableNodes;
          if (I.length > 0) {
            var $ = I.findIndex(function(F) {
              return F === l.mostRecentlyFocusedNode;
            });
            $ >= 0 && (s.isKeyForward(l.recentNavEvent) ? $ + 1 < I.length && (O = I[$ + 1], T = !1) : $ - 1 >= 0 && (O = I[$ - 1], T = !1));
          }
        } else
          l.containerGroups.some(function(F) {
            return F.tabbableNodes.some(function(V) {
              return Ir(V) > 0;
            });
          }) || (T = !1);
      else
        T = !1;
      T && (O = j({
        // move FROM the MRU node, not event-related node (which will be the node that is
        //  outside the trap causing the focus escape we're trying to fix)
        target: l.mostRecentlyFocusedNode,
        isBackward: s.isKeyBackward(l.recentNavEvent)
      })), x(O || l.mostRecentlyFocusedNode || m());
    }
    l.recentNavEvent = void 0;
  }, y = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !1;
    l.recentNavEvent = R;
    var L = j({
      event: R,
      isBackward: _
    });
    L && (Wi(R) && R.preventDefault(), x(L));
  }, b = function(R) {
    (s.isKeyForward(R) || s.isKeyBackward(R)) && y(R, s.isKeyBackward(R));
  }, C = function(R) {
    hT(R) && Ei(s.escapeDeactivates, R) !== !1 && (R.preventDefault(), a.deactivate());
  }, E = function(R) {
    var _ = pl(R);
    u(_, R) >= 0 || Ei(s.clickOutsideDeactivates, R) || Ei(s.allowOutsideClick, R) || (R.preventDefault(), R.stopImmediatePropagation());
  }, k = function() {
    if (l.active && (cn.activateTrap(o, a), !l.paused)) {
      var R;
      if (s.delayInitialFocus)
        R = new Promise(function(_) {
          l.delayInitialFocusTimer = Hg(function() {
            x(m()), _();
          });
        });
      else if (x(m()), !l.active || l.paused)
        return;
      return r.addEventListener("focusin", g, !0), r.addEventListener("mousedown", v, {
        capture: !0,
        passive: !1
      }), r.addEventListener("touchstart", v, {
        capture: !0,
        passive: !1
      }), r.addEventListener("click", E, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", b, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", C), R;
    }
  }, S = function(R) {
    l.active && !l.paused && a._setSubtreeIsolation(!1), l.adjacentElements.clear(), l.alreadySilent.clear();
    var _ = /* @__PURE__ */ new Set(), L = /* @__PURE__ */ new Set(), O = $g(R), T;
    try {
      for (O.s(); !(T = O.n()).done; ) {
        var A = T.value;
        _.add(A);
        for (var I = typeof ShadowRoot < "u" && A.getRootNode() instanceof ShadowRoot, $ = A; $; ) {
          _.add($);
          var F = $.parentElement, V = [];
          F ? V = F.children : !F && I && (V = $.getRootNode().children, F = $.getRootNode().host, I = typeof ShadowRoot < "u" && F.getRootNode() instanceof ShadowRoot);
          var W = $g(V), H;
          try {
            for (W.s(); !(H = W.n()).done; ) {
              var U = H.value;
              L.add(U);
            }
          } catch (Y) {
            W.e(Y);
          } finally {
            W.f();
          }
          $ = F;
        }
      }
    } catch (Y) {
      O.e(Y);
    } finally {
      O.f();
    }
    _.forEach(function(Y) {
      L.delete(Y);
    }), l.adjacentElements = L;
  }, M = function() {
    if (l.active)
      return r.removeEventListener("focusin", g, !0), r.removeEventListener("mousedown", v, !0), r.removeEventListener("touchstart", v, !0), r.removeEventListener("click", E, !0), r.removeEventListener("keydown", b, !0), r.removeEventListener("keydown", C), a;
  }, N = function(R) {
    var _ = l.mostRecentlyFocusedNode;
    if (_) {
      var L = R.some(function(T) {
        var A = Array.from(T.removedNodes);
        return A.some(function(I) {
          return I === _ || typeof I.contains == "function" && I.contains(_);
        });
      });
      if (L && l.containers.some(function(T) {
        return T == null ? void 0 : T.isConnected;
      })) {
        p();
        var O = m();
        x(O);
      }
    }
  }, D = typeof window < "u" && "MutationObserver" in window ? new MutationObserver(N) : void 0, z = function() {
    D && (D.disconnect(), l.active && !l.paused && l.containers.map(function(R) {
      D.observe(R, {
        subtree: !0,
        childList: !0
      });
    }));
  };
  return a = {
    get active() {
      return l.active;
    },
    get paused() {
      return l.paused;
    },
    activate: function(R) {
      if (l.active)
        return this;
      var _ = {};
      l.activation = _, ki.set(r, {});
      var L = c(R, "onActivate"), O = c(R, "onPostActivate"), T = c(R, "checkCanFocusTrap"), A = cn.getActiveTrap(o), I = !1;
      if (A && !A.paused) {
        var $;
        ($ = A._setSubtreeIsolation) === null || $ === void 0 || $.call(A, !1), I = !0, _.preexistingTrap = A, Zn.set(A, (Zn.get(A) || 0) + 1);
      }
      try {
        T || p(), l.active = !0, l.paused = !1, l.nodeFocusedBeforeActivation = d(r), L == null || L({
          trap: a
        });
        var F = function() {
          if (!(!l.active || l.activation !== _)) {
            T && p();
            var H = function() {
              !l.active || l.activation !== _ || (l.paused || a._setSubtreeIsolation(!0), z(), O == null || O({
                trap: a
              }));
            };
            ku(_);
            var U = k();
            U ? U.then(H) : H();
          }
        };
        if (T)
          return T(l.containers.concat()).then(F, F), this;
        F();
      } catch (W) {
        if (ku(_), A === cn.getActiveTrap(o) && I && !Zn.has(A)) {
          var V;
          (V = A._setSubtreeIsolation) === null || V === void 0 || V.call(A, !0);
        }
        throw W;
      }
      return this;
    },
    deactivate: function(R) {
      var _;
      if (!l.active)
        return this;
      var L = Bg({
        onDeactivate: s.onDeactivate,
        onPostDeactivate: s.onPostDeactivate,
        checkCanReturnFocus: s.checkCanReturnFocus
      }, R);
      clearTimeout(l.delayInitialFocusTimer), l.delayInitialFocusTimer = void 0, l.unpausing = void 0, l.paused || a._setSubtreeIsolation(!1), l.alreadySilent.clear(), M(), l.active = !1, l.paused = !1, z();
      var O = l.activation, T = {};
      ki.set(r, T), cn.deactivateTrap(o, a);
      var A = (_ = l.activation) === null || _ === void 0 ? void 0 : _.preexistingTrap;
      if (ku(l.activation), !Zn.has(A) && A === cn.getActiveTrap(o) && A !== null && A !== void 0 && A.active && !A.paused) {
        var I;
        (I = A._setSubtreeIsolation) === null || I === void 0 || I.call(A, !0);
      }
      var $ = c(L, "onDeactivate"), F = c(L, "onPostDeactivate"), V = c(L, "checkCanReturnFocus"), W = c(L, "delayReturnFocus"), H = c(L, "returnFocus", "returnFocusOnDeactivate");
      $ == null || $({
        trap: a
      });
      var U = function() {
        if (H && l.activation === O && ki.get(r) === T) {
          var re = w(l.nodeFocusedBeforeActivation);
          l.activation === O && ki.get(r) === T && x(re);
        }
        F == null || F({
          trap: a
        });
      }, Y = function() {
        W && H ? Hg(U) : U();
      };
      return H && V ? (V(w(l.nodeFocusedBeforeActivation)).then(Y, Y), this) : (Y(), this);
    },
    pause: function(R) {
      return l.active ? (l.manuallyPaused = !0, this._setPausedState(!0, R)) : this;
    },
    unpause: function(R) {
      return l.active ? (l.manuallyPaused = !1, o[o.length - 1] !== this ? this : (l.paused && ki.set(r, {}), this._setPausedState(!1, R))) : this;
    },
    updateContainerElements: function(R) {
      var _ = [].concat(R).filter(Boolean);
      return l.containers = _.map(function(L) {
        return typeof L == "string" ? r.querySelector(L) : L;
      }), s.isolateSubtrees && S(l.containers), l.active && (p(), l.paused || a._setSubtreeIsolation(!0)), z(), this;
    }
  }, Object.defineProperties(a, {
    _isManuallyPaused: {
      value: function() {
        return l.manuallyPaused;
      }
    },
    _setPausedState: {
      value: function(R, _) {
        if (l.paused === R)
          return this;
        if (l.paused = R, R) {
          var L = c(_, "onPause"), O = c(_, "onPostPause");
          L == null || L({
            trap: a
          }), l.unpausing = void 0, M(), a._setSubtreeIsolation(!1), z(), O == null || O({
            trap: a
          });
        } else {
          var T = c(_, "onUnpause"), A = c(_, "onPostUnpause"), I = {};
          if (l.unpausing = I, T == null || T({
            trap: a
          }), l.unpausing !== I)
            return this;
          var $ = function() {
            if (!(!l.active || l.paused)) {
              p();
              var V = function() {
                l.unpausing === I && (Zn.has(a) || a._setSubtreeIsolation(!0), z(), A == null || A({
                  trap: a
                }));
              }, W = k();
              W ? W.then(V) : V();
            }
          };
          $();
        }
        return this;
      }
    },
    _setSubtreeIsolation: {
      value: function(R) {
        if (s.isolateSubtrees) {
          if (l.subtreeIsolated === R)
            return;
          l.subtreeIsolated = R, l.adjacentElements.forEach(function(_) {
            var L;
            if (R)
              switch (s.isolateSubtrees) {
                case "aria-hidden":
                  (_.ariaHidden === "true" || ((L = _.getAttribute("aria-hidden")) === null || L === void 0 ? void 0 : L.toLowerCase()) === "true") && l.alreadySilent.add(_), _.setAttribute("aria-hidden", "true");
                  break;
                default:
                  (_.inert || _.hasAttribute("inert")) && l.alreadySilent.add(_), _.setAttribute("inert", !0);
                  break;
              }
            else if (!l.alreadySilent.has(_)) switch (s.isolateSubtrees) {
              case "aria-hidden":
                _.removeAttribute("aria-hidden");
                break;
              default:
                _.removeAttribute("inert");
                break;
            }
          });
        }
      }
    }
  }), a.updateContainerElements(t), a;
};
function Sj(e, t) {
  h.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = xT(n, {
      initialFocus: t != null && t.initialFocus ? () => n.querySelector(t.initialFocus) ?? n : void 0,
      fallbackFocus: n,
      escapeDeactivates: !1,
      clickOutsideDeactivates: !1,
      allowOutsideClick: !0,
      returnFocusOnDeactivate: !0,
      delayInitialFocus: !1
    });
    return r.activate(), () => {
      r.deactivate();
    };
  }, []);
}
function Ug({ title: e, items: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("h3", { children: e }),
    /* @__PURE__ */ i.jsx("div", { className: "cards", children: t.map((r) => /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
        /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: r.icon.length ? /* @__PURE__ */ i.jsx(aj, { nodes: r.icon }) : r.name.charAt(0) }),
        /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: r.name }),
        /* @__PURE__ */ i.jsx(
          gS,
          {
            className: "jc-switch",
            checked: r.on,
            "aria-label": r.name + "开关",
            onCheckedChange: () => n.onBuiltinToggle(r.kind, r.name)
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: r.description }),
      r.category ? /* @__PURE__ */ i.jsx("span", { className: "chip", children: r.category }) : null,
      " ",
      /* @__PURE__ */ i.jsx("span", { className: "chip", children: r.on ? r.onLabel : "已停用" })
    ] }, r.kind + ":" + r.name)) })
  ] }) : null;
}
function yT({ k: e, snap: t, bridge: n }) {
  const [r, o] = h.useState(""), s = e.usedBy == null ? "绑定表读取失败" : e.usedBy.length ? "已绑：" + e.usedBy.join("、") : "未绑定员工", l = t.employees.some((c) => c.id === r) ? r : t.employees[0] ? t.employees[0].id : "", a = (c) => {
    c.target.closest("button,select,input,a") || n.onSkillDetail(e.name);
  };
  return /* @__PURE__ */ i.jsxs(
    "div",
    {
      className: "app-card tap-card",
      tabIndex: 0,
      role: "button",
      "aria-label": e.name + "，" + e.riskLabel + "，查看详情",
      "data-skill-id": e.name,
      "data-sk-skill": e.id,
      onClick: a,
      onKeyDown: (c) => {
        (c.key === "Enter" || c.key === " ") && (c.preventDefault(), n.onSkillDetail(e.name));
      },
      children: [
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: e.name }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", "data-sk-risk": e.risk, children: e.riskLabel }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: e.enabled ? "已启用" : "已停用" }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: e.executionAllowed ? "可运行（已授权）" : "不可直接运行" })
        ] }),
        /* @__PURE__ */ i.jsx("p", { children: e.description }),
        /* @__PURE__ */ i.jsxs("p", { children: [
          s,
          e.permissions.length ? " · 权限：" + e.permissions.join("、") : "",
          e.riskNote ? " · " + e.riskNote : "",
          e.runtimeDetail ? " · " + e.runtimeDetail : ""
        ] }),
        e.testResult ? /* @__PURE__ */ i.jsxs("p", { "data-sk-test": e.id, children: [
          "测试：",
          e.testResult
        ] }) : null,
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip tap-main",
              onClick: () => n.onSkillDetail(e.name),
              children: "查看详情"
            }
          ),
          e.enabled ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillDisable(e.id),
              children: "停用"
            }
          ) : /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillEnable(e.id),
              children: "启用"
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillTest(e.id),
              children: "测试"
            }
          ),
          t.employees.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              ee,
              {
                "aria-label": "绑定员工",
                value: l,
                onValueChange: (c) => o(c),
                searchable: !0,
                children: t.employees.map((c) => /* @__PURE__ */ i.jsx("option", { value: c.id, children: c.name }, c.id))
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                onClick: () => n.onSkillBind(e.id, l),
                children: "绑定员工"
              }
            )
          ] }) : null,
          (e.usedBy || []).map((c) => /* @__PURE__ */ i.jsxs(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillUnbind(e.id, c),
              children: [
                "解绑 ",
                c
              ]
            },
            c
          ))
        ] })
      ]
    }
  );
}
function Wg({ preview: e, truncated: t }) {
  return e ? /* @__PURE__ */ i.jsxs("details", { className: "adv-group jc-draft-preview", children: [
    /* @__PURE__ */ i.jsx("summary", { children: "草稿内容" }),
    /* @__PURE__ */ i.jsxs("pre", { className: "jc-draft-pre", children: [
      e,
      t ? `
…（预览截断，全文在后端）` : ""
    ] })
  ] }) : null;
}
function wT({ d: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("details", { className: "adv-group jc-draft-box", open: e.open, children: [
      /* @__PURE__ */ i.jsx("summary", { children: e.live ? e.head : "待审草稿" }),
      e.live ? e.error ? /* @__PURE__ */ i.jsx(
        On,
        {
          className: "sub jc-mt2",
          text: "草稿队列读取失败：" + e.error,
          onRetry: () => t.onDraftRetry()
        }
      ) : e.loaded ? !e.pending.length && !e.cards.length ? /* @__PURE__ */ i.jsx(
        be,
        {
          className: "sub jc-mt2",
          text: "暂无待审草稿。员工自写的技能草稿经校验后会出现在这里，批准后员工默认可用。"
        }
      ) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        e.pending.map((n) => /* @__PURE__ */ i.jsxs("div", { className: "set-row jc-draft-row", children: [
          /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ i.jsx("b", { children: n.name }),
            n.blocked ? /* @__PURE__ */ i.jsx("span", { className: "chip", children: "不可批" }) : null,
            /* @__PURE__ */ i.jsx("small", { children: n.description }),
            /* @__PURE__ */ i.jsx("small", { children: n.meta }),
            /* @__PURE__ */ i.jsx(
              Wg,
              {
                preview: n.preview,
                truncated: n.previewTruncated
              }
            )
          ] }),
          /* @__PURE__ */ i.jsxs("span", { className: "jc-draft-acts", children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip primary",
                disabled: n.blocked || n.busy,
                onClick: () => t.onDraftDecide(n.id, !0),
                children: n.busy ? "处理中…" : "批准"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                disabled: n.busy,
                onClick: () => t.onDraftDecide(n.id, !1),
                children: "拒绝"
              }
            )
          ] })
        ] }, n.id)),
        e.cards.map((n) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-approval-id": n.approvalId, children: [
          /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
            "技能草稿待审",
            n.blocked ? " · 不可批" : ""
          ] }),
          /* @__PURE__ */ i.jsx("b", { children: n.title }),
          n.description ? /* @__PURE__ */ i.jsx("div", { children: n.description }) : null,
          /* @__PURE__ */ i.jsxs("div", { className: "jc-draft-meta", children: [
            n.reason,
            n.meta ? " · " + n.meta : ""
          ] }),
          /* @__PURE__ */ i.jsx(
            Wg,
            {
              preview: n.preview,
              truncated: n.previewTruncated
            }
          ),
          /* @__PURE__ */ i.jsxs("div", { className: "mh-actions", children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip primary",
                disabled: n.blocked || n.busy,
                onClick: () => t.onDraftCardDecide(n.approvalId, !0),
                children: n.busy ? "处理中…" : "批准"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                disabled: n.busy,
                onClick: () => t.onDraftCardDecide(n.approvalId, !1),
                children: "拒绝"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                disabled: n.busy,
                title: "把这张待审卡置为失效终态（记录保留）",
                onClick: () => t.onDraftCardDispose(
                  n.approvalId,
                  "invalidate"
                ),
                children: "失效"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                disabled: n.busy,
                title: "真删除这张待审卡（审计留痕）",
                onClick: () => t.onDraftCardDispose(
                  n.approvalId,
                  "delete"
                ),
                children: "删除"
              }
            )
          ] })
        ] }, n.approvalId))
      ] }) : /* @__PURE__ */ i.jsx(vn, { label: "正在从后端读取…", rows: 2, className: "jc-mt2" }) : /* @__PURE__ */ i.jsx("p", { className: "sub jc-mt2", children: "原型模式未连接后端，连接后在这里审核员工自写的技能草稿。" })
    ] }),
    e.approved.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("h3", { children: "自写技能（已批准，默认可用）" }),
      /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.approved.map((n) => /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ i.jsx("b", { children: n.name }),
        /* @__PURE__ */ i.jsxs("p", { children: [
          "自写技能 · ",
          n.description || "已批准注册"
        ] }),
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: "默认可用" })
      ] }, n.name)) })
    ] }) : null
  ] });
}
function ST({ snap: e, bridge: t }) {
  const [n, r] = h.useState(e.q), [o, s] = h.useState("");
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    e.tab !== "skills" ? /* @__PURE__ */ i.jsx("div", { className: "jc-card-acts jc-mb", children: [["tools", "聊天工具"], ["mcp", "外部工具接口"]].map((l) => /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        "aria-pressed": e.tab === l[0],
        onClick: () => t.onTab(l[0]),
        children: l[1]
      },
      l[0]
    )) }) : null,
    e.err ? /* @__PURE__ */ i.jsx("p", { role: "alert", children: e.err }) : null,
    e.tab === "skills" && e.drafts ? /* @__PURE__ */ i.jsx(wT, { d: e.drafts, bridge: t }) : null,
    e.tab === "skills" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts jc-mb", children: [
        /* @__PURE__ */ i.jsx(
          "input",
          {
            className: "jc-sk-q",
            type: "search",
            placeholder: "搜索技能",
            "aria-label": "搜索技能",
            value: n,
            onChange: (l) => {
              r(l.target.value), t.onSearch(l.target.value);
            }
          }
        ),
        /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => t.onSkillAdd(), children: "＋ 新建技能" }),
        /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => {
          s("正在读取技能库分类与用量…"), t.onLibraryStats().then(s);
        }, children: "技能库分类与用量" })
      ] }),
      o ? o.split(`
`).map((l, a) => /* @__PURE__ */ i.jsx("p", { role: "status", children: l }, a)) : null,
      e.skills.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.skills.map((l) => /* @__PURE__ */ i.jsx(yT, { k: l, snap: e, bridge: t }, l.id)) }) : n ? /* @__PURE__ */ i.jsx(be, { variant: "page", title: "没找到这个技能" }) : null,
      e.live && e.library.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("h3", { children: "本地技能库" }),
        /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.library.map((l) => /* @__PURE__ */ i.jsxs(
          "div",
          {
            className: "app-card tap-card",
            tabIndex: 0,
            role: "button",
            "data-skill-id": l.name,
            "aria-label": l.name + "，本地技能库，查看详情",
            onClick: (a) => {
              a.target.closest("button,select,input,a") || t.onSkillDetail(l.name);
            },
            onKeyDown: (a) => {
              (a.key === "Enter" || a.key === " ") && (a.preventDefault(), t.onSkillDetail(l.name));
            },
            children: [
              /* @__PURE__ */ i.jsx("b", { children: l.name }),
              /* @__PURE__ */ i.jsx("p", { children: l.description }),
              /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.installed ? "已安装" : "未安装" }),
              l.updateAvailable ? /* @__PURE__ */ i.jsx("span", { className: "chip", children: "有更新" }) : null
            ]
          },
          l.name
        )) })
      ] }) : null,
      /* @__PURE__ */ i.jsx(
        Ug,
        {
          title: "内置技能",
          items: e.builtinSkills,
          bridge: t
        }
      )
    ] }) : e.tab === "tools" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      e.tools.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.tools.map((l) => /* @__PURE__ */ i.jsxs(
        "div",
        {
          className: "app-card tap-card",
          tabIndex: 0,
          role: "button",
          "data-tool-id": l.name,
          "data-sk-tool": l.id,
          "aria-label": l.name + "，查看详情",
          onClick: (a) => {
            a.target.closest("button,select,input,a") || t.onToolDetail(l.name);
          },
          onKeyDown: (a) => {
            (a.key === "Enter" || a.key === " ") && (a.preventDefault(), t.onToolDetail(l.name));
          },
          children: [
            /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
              /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: l.name }),
              /* @__PURE__ */ i.jsxs("span", { className: "chip", children: [
                l.grade,
                " 档 · ",
                l.riskLabel
              ] }),
              l.available ? /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.enabled ? "已启用" : "已停用" }) : /* @__PURE__ */ i.jsx("span", { className: "chip", children: "暂未开放" })
            ] }),
            /* @__PURE__ */ i.jsx("p", { children: l.description }),
            !l.available && l.unavailableReason ? /* @__PURE__ */ i.jsx("p", { children: l.unavailableReason }) : null,
            l.permission ? /* @__PURE__ */ i.jsx("p", { children: l.permission }) : null,
            /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
              /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "chip tap-main",
                  onClick: () => t.onToolDetail(l.name),
                  children: "查看详情"
                }
              ),
              l.available ? l.enabled ? /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "chip",
                  onClick: () => t.onToolDisable(l.id),
                  children: "停用"
                }
              ) : /* @__PURE__ */ i.jsx(
                "button",
                {
                  className: "chip",
                  onClick: () => t.onToolEnable(l.id),
                  children: "启用"
                }
              ) : null
            ] })
          ]
        },
        l.id
      )) }) : null,
      /* @__PURE__ */ i.jsx(
        Ug,
        {
          title: "内置工具",
          items: e.builtinTools,
          bridge: t
        }
      )
    ] }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("div", { className: "jc-mb", children: /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => t.onMcpAdd(), children: "＋ 添加外部工具接口" }) }),
      e.servers.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.servers.map((l) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-sk-server": l.name, children: [
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: l.name }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.transport || "stdio" }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.enabled ? "已启用" : "已停用" }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.bound ? "已绑空间/员工" : "机主专用（未绑定）" })
        ] }),
        /* @__PURE__ */ i.jsxs("p", { children: [
          l.discoveredTools.length ? "已发现工具：" + l.discoveredTools.join("、") : "尚未发现工具",
          l.url ? " · " + l.url : "",
          l.command ? " · " + l.command : ""
        ] }),
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
          l.enabled ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEnable(l.name, !1),
              children: "停用"
            }
          ) : /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEnable(l.name, !0),
              children: "启用"
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpDiscover(l.name),
              children: "发现工具"
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEdit(l.name),
              children: "编辑"
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpDelete(l.name),
              children: "删除"
            }
          )
        ] })
      ] }, l.name)) }) : /* @__PURE__ */ i.jsx(
        be,
        {
          variant: "page",
          title: "还没有外部工具接口",
          text: "从下方常用服务添加，或点上方添加自定义。未绑定的服务只有你能用，员工看不到；密钥走保险库，不在此填写。"
        }
      ),
      e.presetsErr ? /* @__PURE__ */ i.jsx("p", { role: "alert", children: e.presetsErr }) : null,
      e.presets.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("h3", { children: "常用服务" }),
        /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.presets.map((l) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-mcp-preset": l.id, children: [
          /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
            /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: l.title }),
            /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.status === "connected" ? "已连接 · " + l.discoveredTools.length + " 个工具" : l.status === "enabled_undiscovered" ? "已启用 · 未发现工具" : l.status === "added_disabled" ? "已添加 · 已停用" : "未连接" }),
            l.requiresCredential ? /* @__PURE__ */ i.jsx("span", { className: "chip", children: l.credentialConfigured === !0 ? "令牌已存保险库" : l.credentialConfigured === !1 ? "需令牌 · 保险库未配" : "需令牌 · 无法确认" }) : null
          ] }),
          /* @__PURE__ */ i.jsxs("p", { children: [
            l.description,
            " · ",
            l.commandLine
          ] }),
          /* @__PURE__ */ i.jsx("div", { className: "jc-card-acts", children: l.added ? /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: !0, children: "已添加" }) : /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpPresetInstall(l.id),
              children: "添加"
            }
          ) })
        ] }, l.id)) })
      ] }) : e.live ? null : /* @__PURE__ */ i.jsx("p", { children: "演示模式未连接后端，常用服务目录不显示假数据。" })
    ] })
  ] });
}
function pD(e, t, n) {
  return no(e, /* @__PURE__ */ i.jsx(ST, { snap: t, bridge: n }));
}
function Wn({ title: e, err: t, children: n, acts: r }) {
  const o = h.useRef(null);
  return Sj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
    "div",
    {
      ref: o,
      role: "dialog",
      "aria-modal": "true",
      "aria-label": e,
      tabIndex: -1,
      children: [
        /* @__PURE__ */ i.jsx("h3", { children: e }),
        n,
        /* @__PURE__ */ i.jsx("p", { role: "alert", children: t }),
        /* @__PURE__ */ i.jsx("div", { className: "acts jc-card-acts", children: r })
      ]
    }
  );
}
function jT({ modal: e, live: t, bridge: n }) {
  const r = e.kind === "mcp-edit" ? e.server : null, [o, s] = h.useState(""), [l, a] = h.useState(r ? r.name : ""), [c, u] = h.useState(""), [f, d] = h.useState(
    r && r.transport || "stdio"
  ), [m, p] = h.useState(r ? r.command : ""), [x, w] = h.useState(r ? r.url : ""), [j, v] = h.useState(r ? r.spaceId : ""), g = async (S) => s(await S), y = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" }), b = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), [C, E] = h.useState("");
  if (e.kind === "skill-detail") {
    const S = e.skill, M = S.usedBy == null ? "绑定表读取失败" : S.usedBy.length ? "已绑：" + S.usedBy.join("、") : "未绑定员工";
    return /* @__PURE__ */ i.jsxs(Wn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      y,
      S.enabled ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillDisable(S.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onSkillEnable(S.id),
          children: "启用"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillTest(S.id),
          children: "测试"
        }
      ),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => {
        E("正在读取审计记录…"), n.onSkillAudit(S.id).then(E);
      }, children: "审计记录" })
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: S.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        "风险：",
        S.riskLabel || "未知",
        " · ",
        S.enabled ? "已启用" : "已停用",
        " · ",
        S.executionAllowed ? "可运行（已授权）" : "不可直接运行"
      ] }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        M,
        S.permissions.length ? " · 权限：" + S.permissions.join("、") : "",
        S.riskNote ? " · " + S.riskNote : ""
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: "技能脚本不在此直接运行：首跑走审批，批准后才执行。" }),
      C && C.split(`
`).map((N, D) => /* @__PURE__ */ i.jsx("p", { children: N }, D))
    ] });
  }
  if (e.kind === "library-detail") {
    const S = e.item;
    return /* @__PURE__ */ i.jsxs(Wn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      y,
      !S.installed || S.updateAvailable ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onLibraryInstall(S.name),
          children: S.installed ? "更新" : "安装"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: S.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        S.version ? "版本 " + S.version + " · " : "",
        S.installed ? "已安装" : "未安装",
        S.updateAvailable ? " · 有更新" : ""
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: "安装后未启用，首跑须你批准。" })
    ] });
  }
  if (e.kind === "tool-detail") {
    const S = e.tool;
    return /* @__PURE__ */ i.jsxs(Wn, { title: S.name + " · 工具详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      y,
      S.available ? S.enabled ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onToolDisable(S.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onToolEnable(S.id),
          children: "启用"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: S.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        S.grade,
        " 档 · ",
        S.riskLabel,
        " · ",
        S.available ? S.enabled ? "已启用" : "已停用" : "暂未开放"
      ] }),
      !S.available && S.unavailableReason ? /* @__PURE__ */ i.jsx("p", { children: S.unavailableReason }) : null,
      S.permission ? /* @__PURE__ */ i.jsx("p", { children: S.permission }) : null
    ] });
  }
  if (e.kind === "skill-add")
    return /* @__PURE__ */ i.jsxs(Wn, { title: "新建技能", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      b,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onSkillAddSave(l, c)),
          children: "新建"
        }
      )
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: t ? "先登记名称与说明，启用与首跑另行审批。" : "演示模式只留本地内存。" }),
      /* @__PURE__ */ i.jsx("label", { children: "名称" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          "aria-label": "名称",
          type: "text",
          value: l,
          onChange: (S) => a(S.target.value)
        }
      ),
      /* @__PURE__ */ i.jsx("label", { children: "说明" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          "aria-label": "说明",
          type: "text",
          value: c,
          onChange: (S) => u(S.target.value)
        }
      )
    ] });
  if (e.kind === "skill-enable-confirm")
    return /* @__PURE__ */ i.jsx(
      Wn,
      {
        title: "确认启用" + e.riskLabel + "技能",
        err: o,
        acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          b,
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "btn-p",
              onClick: () => void g(n.onSkillEnableConfirm(e.id)),
              children: "我确认，启用"
            }
          )
        ] }),
        children: /* @__PURE__ */ i.jsxs("p", { children: [
          "「",
          e.name,
          "」风险为",
          e.riskLabel,
          "。确认后启用；脚本首跑仍须你批准。"
        ] })
      }
    );
  if (e.kind === "tool-enable-confirm")
    return /* @__PURE__ */ i.jsx(Wn, { title: "确认启用 C 档工具", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      b,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onToolEnableConfirm(e.id)),
          children: "我确认，启用"
        }
      )
    ] }), children: /* @__PURE__ */ i.jsxs("p", { children: [
      "「",
      e.name,
      "」可操控电脑或看屏幕。确认后下一句话生效。"
    ] }) });
  if (e.kind === "mcp-delete")
    return /* @__PURE__ */ i.jsx(Wn, { title: "删除 MCP 服务", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      b,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onMcpDeleteConfirm(e.name)),
          children: "确认删除"
        }
      )
    ] }), children: /* @__PURE__ */ i.jsxs("p", { children: [
      "确定删除「",
      e.name,
      "」？员工将立即不能再用它的工具。"
    ] }) });
  const k = e.kind === "mcp-add" || e.kind === "mcp-edit" ? e.spaces : [];
  return /* @__PURE__ */ i.jsxs(
    Wn,
    {
      title: r ? "编辑 MCP 服务" : "添加 MCP 服务",
      err: o,
      acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        b,
        /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => void g(r ? n.onMcpEditSave(
          r.name,
          { transport: f, command: m, url: x, spaceId: j }
        ) : n.onMcpAddSave({ name: l, transport: f, command: m, url: x, spaceId: j })), children: r ? "保存" : "添加" })
      ] }),
      children: [
        /* @__PURE__ */ i.jsx("p", { children: "密钥不在此填写（走保险库/后端配置）。未绑空间的服务只有你能用。" }),
        /* @__PURE__ */ i.jsx("label", { children: "名称" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            type: "text",
            value: l,
            readOnly: !!r,
            "aria-label": r ? "名称（不可改）" : "名称",
            onChange: (S) => a(S.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx("label", { children: "方式" }),
        /* @__PURE__ */ i.jsxs(ee, { value: f, onValueChange: (S) => d(S), "aria-label": "传输方式", children: [
          /* @__PURE__ */ i.jsx("option", { value: "stdio", children: "本机命令" }),
          /* @__PURE__ */ i.jsx("option", { value: "http", children: "网络地址" })
        ] }),
        /* @__PURE__ */ i.jsx("label", { children: "命令（本机方式）" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "命令（本机方式）",
            type: "text",
            value: m,
            onChange: (S) => p(S.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx("label", { children: "地址（网络方式）" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "地址（网络方式）",
            type: "text",
            value: x,
            onChange: (S) => w(S.target.value)
          }
        ),
        k.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx("label", { children: "绑定空间（可选）" }),
          /* @__PURE__ */ i.jsxs(ee, { value: j, onValueChange: (S) => v(S), searchable: !0, "aria-label": "绑定空间", children: [
            /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（机主专用）" }),
            k.map((S) => /* @__PURE__ */ i.jsx("option", { value: S.spaceId, children: S.name }, S.spaceId))
          ] })
        ] }) : null
      ]
    }
  );
}
function hD(e, t, n, r) {
  const o = An(e);
  return o.render(/* @__PURE__ */ i.jsx(jT, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function bT({ row: e, bridge: t }) {
  const [n, r] = h.useState(e.ownSpaceId || "");
  return /* @__PURE__ */ i.jsxs("div", { className: "app-card jc-apps-row", "data-app-id": e.id, children: [
    /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: e.icon.length ? /* @__PURE__ */ i.jsx(aj, { nodes: e.icon }) : e.name.charAt(0) }),
    /* @__PURE__ */ i.jsxs("span", { className: "jc-apps-meta", children: [
      /* @__PURE__ */ i.jsx("b", { children: e.name }),
      /* @__PURE__ */ i.jsx("p", { className: "jc-apps-desc", children: e.description })
    ] }),
    e.ownershipLabel ? /* @__PURE__ */ i.jsx(
      "span",
      {
        className: "chip vault-badge",
        "data-ownership-scope": e.ownershipScope,
        title: e.ownSpaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间",
        children: e.ownershipLabel
      }
    ) : null,
    e.isDrive ? /* @__PURE__ */ i.jsx("span", { className: "jc-apps-st", children: "先不连" }) : e.connected ? /* @__PURE__ */ i.jsx("span", { className: "jc-apps-st", children: "已连接" }) : /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "jc-apps-conn",
        "aria-label": "连接 " + e.name,
        onClick: () => t.onAppDetail(e.serviceId),
        children: "连接"
      }
    ),
    e.ownSpaceId != null ? /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
      /* @__PURE__ */ i.jsx("span", { children: "归属空间" }),
      /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "set-sel jc-own-sel",
          "aria-label": "连接归属空间",
          value: n,
          onValueChange: (o) => r(o),
          searchable: !0,
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "", children: "所有空间都能用" }),
            e.spaces.map((o) => /* @__PURE__ */ i.jsxs("option", { value: o.spaceId, children: [
              "空间「",
              o.name,
              "」"
            ] }, o.spaceId))
          ]
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => t.onOwnership(e.serviceId, n),
          children: "改归属"
        }
      )
    ] }) : null
  ] });
}
function CT({ snap: e, bridge: t }) {
  const [n, r] = h.useState(e.q);
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    e.err ? /* @__PURE__ */ i.jsx("p", { role: "alert", children: e.err }) : null,
    /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts jc-mb", children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "jc-apps-q",
          type: "search",
          placeholder: "在应用中搜索",
          "aria-label": "搜索应用",
          value: n,
          onChange: (o) => {
            r(o.target.value), t.onSearch(o.target.value);
          }
        }
      ),
      /* @__PURE__ */ i.jsxs("span", { className: "jc-apps-st", "aria-label": "已连接数量", children: [
        "已连接 ",
        e.connectedCount,
        " 个"
      ] }),
      [
        ["all", "发现"],
        ["connected", "已连接"],
        ["attention", "需要处理"]
      ].map((o) => /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip" + (e.filter === o[0] ? " on" : ""),
          "aria-pressed": e.filter === o[0],
          onClick: () => t.onFilter(o[0]),
          children: o[1]
        },
        o[0]
      ))
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "jc-apps-pills", children: [
      /* @__PURE__ */ i.jsxs(
        "button",
        {
          className: "chip" + (e.cat === "全部" ? " on" : ""),
          onClick: () => t.onCat("全部"),
          children: [
            "全部 ",
            e.totalApps
          ]
        }
      ),
      e.categories.map((o) => /* @__PURE__ */ i.jsxs(
        "button",
        {
          className: "chip" + (e.cat === o.name ? " on" : ""),
          onClick: () => t.onCat(o.name),
          children: [
            o.name,
            " ",
            o.count
          ]
        },
        o.name
      ))
    ] }),
    e.sections.map((o) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
      /* @__PURE__ */ i.jsxs("div", { className: "jc-sec-row", children: [
        /* @__PURE__ */ i.jsx("h3", { className: "jc-sec-h", children: o.title }),
        o.total > 6 ? /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "jc-apps-all",
            "aria-expanded": o.open,
            onClick: () => t.onExpand(o.key),
            children: o.open ? "收起" : "查看全部"
          }
        ) : null
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "jc-apps-grid", children: o.rows.map((s) => /* @__PURE__ */ i.jsx(bT, { row: s, bridge: t }, o.key + ":" + s.id)) })
    ] }, o.key)),
    e.showAllApps ? /* @__PURE__ */ i.jsx("div", { className: "jc-mb", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onCat("全部"), children: "查看全部应用" }) }) : null,
    e.live && e.activepieces ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("h3", { className: "jc-sec-h", children: "本地自动化" }),
      /* @__PURE__ */ i.jsx("div", { className: "cards", children: /* @__PURE__ */ i.jsxs("div", { className: "card", "data-activepieces-status": e.activepieces.status, children: [
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: "Activepieces" }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: e.activepieces.statusLabel })
        ] }),
        /* @__PURE__ */ i.jsx("p", { children: e.activepieces.detail }),
        e.activepieces.canConnect ? /* @__PURE__ */ i.jsx("div", { className: "jc-card-acts", children: /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            onClick: () => t.onConnectRuntime(),
            children: "连接本地运行时"
          }
        ) }) : null
      ] }) })
    ] }) : null,
    e.accounts.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("h3", { className: "jc-sec-h", children: "我的账号" }),
      /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.accounts.map((o) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-apps-acct": o.id, children: [
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: o.title }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", "data-apps-status": o.status, children: o.statusLabel }),
          /* @__PURE__ */ i.jsx("span", { className: "chip", children: o.spaceLabel })
        ] }),
        /* @__PURE__ */ i.jsx("p", { children: o.credentialLine }),
        o.isDrive ? /* @__PURE__ */ i.jsx("p", { children: "按裁定先不连 Drive；接通前置：OAuth 应用编号与密钥 与测试账号授权。" }) : null,
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onAccountDetail(o.id),
              children: "详情与授权"
            }
          ),
          o.canConnectRuntime ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onConnectRuntime(),
              children: "连接本地运行时"
            }
          ) : o.canConnect ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onKey(o.id),
                children: "连接 Key"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onOAuth(o.id),
                children: "OAuth 授权"
              }
            )
          ] }) : null,
          o.canHealth ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onHealth(o.id),
              children: "健康检查"
            }
          ) : null,
          o.canEnable ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onDisable(o.id, !1),
              children: "恢复"
            }
          ) : o.canDisable ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onDisable(o.id, !0),
              children: "停用"
            }
          ) : null,
          o.canRevoke ? /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onRevoke(o.id),
              children: "撤销"
            }
          ) : null
        ] })
      ] }, o.id)) })
    ] }) : null,
    e.exceptions.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("h3", { children: "异常中心" }),
      /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.exceptions.map((o) => /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ i.jsx("b", { children: o.title }),
        /* @__PURE__ */ i.jsx("p", { children: o.detail }),
        /* @__PURE__ */ i.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onException(o.id, !1),
              children: "确认"
            }
          ),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onException(o.id, !0),
              children: "关闭"
            }
          )
        ] })
      ] }, o.id)) })
    ] }) : null,
    /* @__PURE__ */ i.jsx("div", { className: "jc-add-row", children: /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => t.onAdd(), children: "＋ 添加自定义连接器" }) })
  ] });
}
function mD(e, t, n) {
  return no(e, /* @__PURE__ */ i.jsx(CT, { snap: t, bridge: n }));
}
function gD(e, t) {
  return no(e, /* @__PURE__ */ i.jsx(
    On,
    {
      variant: "page",
      title: "连接应用没打开",
      text: "请点下面重试。",
      onRetry: () => t.onRetry()
    }
  ));
}
function Ri({ title: e, err: t, children: n, acts: r }) {
  const o = h.useRef(null);
  return Sj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
    "div",
    {
      ref: o,
      role: "dialog",
      "aria-modal": "true",
      "aria-label": e,
      tabIndex: -1,
      children: [
        /* @__PURE__ */ i.jsx("h3", { children: e }),
        n,
        /* @__PURE__ */ i.jsx("p", { role: "alert", children: t }),
        /* @__PURE__ */ i.jsx("div", { className: "acts jc-card-acts", children: r })
      ]
    }
  );
}
function kT({ modal: e, live: t, bridge: n }) {
  const [r, o] = h.useState(""), [s, l] = h.useState(
    e.kind === "add" && e.services[0] ? e.services[0].id : ""
  ), [a, c] = h.useState(""), [u, f] = h.useState(""), [d, m] = h.useState(""), [p, x] = h.useState(""), [w, j] = h.useState(
    e.kind === "detail" && e.spaces[0] ? e.spaces[0].spaceId : ""
  ), [v, g] = h.useState("read"), [y, b] = h.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [C, E] = h.useState("*"), [k, S] = h.useState("read"), [M, N] = h.useState("allow"), [D, z] = h.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [P, R] = h.useState("read"), [_, L] = h.useState(""), O = async (I) => o(await I), T = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), A = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" });
  return e.kind === "add" ? /* @__PURE__ */ i.jsxs(Ri, { title: "添加连接账号", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    T,
    /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => void O(
      n.onAddSave({ serviceId: s, customId: a, label: u, spaceId: d })
    ), children: "添加" })
  ] }), children: [
    /* @__PURE__ */ i.jsxs("p", { children: [
      t ? "账号先建为未连接，连接真验通过才显示已连接。" : "演示模式只留内存账号，不保存凭据。",
      " ",
      "Google Drive 按裁定先不连，不在此添加。"
    ] }),
    /* @__PURE__ */ i.jsx("label", { children: "服务" }),
    /* @__PURE__ */ i.jsxs(
      ee,
      {
        value: s,
        onValueChange: (I) => l(I),
        searchable: !0,
        "aria-label": "选择服务",
        children: [
          e.services.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)),
          /* @__PURE__ */ i.jsx("option", { value: "__custom", children: "自定义服务…" })
        ]
      }
    ),
    /* @__PURE__ */ i.jsx("label", { children: "自定义服务 ID（选自定义时填）" }),
    /* @__PURE__ */ i.jsx(
      "input",
      {
        "aria-label": "自定义服务 ID（选自定义时填）",
        type: "text",
        placeholder: "例如 my-service",
        value: a,
        onChange: (I) => c(I.target.value)
      }
    ),
    /* @__PURE__ */ i.jsx("label", { children: "账号备注名" }),
    /* @__PURE__ */ i.jsx(
      "input",
      {
        "aria-label": "账号备注名",
        type: "text",
        placeholder: "例如 公司主账号",
        value: u,
        onChange: (I) => f(I.target.value)
      }
    ),
    /* @__PURE__ */ i.jsx("label", { children: "绑定空间（可选）" }),
    /* @__PURE__ */ i.jsxs(ee, { value: d, onValueChange: (I) => m(I), searchable: !0, "aria-label": "绑定空间", children: [
      /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（未隔离）" }),
      e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId))
    ] })
  ] }) : e.kind === "key" ? /* @__PURE__ */ i.jsxs(Ri, { title: "连接 Key · " + e.title, err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    T,
    /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => {
      const I = p;
      x(""), O(n.onKeySave(e.id, I));
    }, children: "连接" })
  ] }), children: [
    /* @__PURE__ */ i.jsx("p", { children: "Key 只进后端加密存储，输入后立即清空，员工看不到。真验通过才显示已连接，无法确认显示已保存待验证。" }),
    /* @__PURE__ */ i.jsx("label", { children: "API Key" }),
    /* @__PURE__ */ i.jsx(
      "input",
      {
        "aria-label": "API Key",
        type: "password",
        autoComplete: "off",
        value: p,
        onChange: (I) => x(I.target.value)
      }
    )
  ] }) : e.kind === "revoke" ? /* @__PURE__ */ i.jsx(Ri, { title: "撤销连接", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    T,
    /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "btn-p",
        onClick: () => void O(n.onRevokeConfirm(e.id)),
        children: "确认撤销"
      }
    )
  ] }), children: /* @__PURE__ */ i.jsxs("p", { children: [
    "确定撤销「",
    e.title,
    "」？凭据删除，旧 Key 不能重连，员工立即不能用。"
  ] }) }) : e.kind === "app-detail" ? /* @__PURE__ */ i.jsx(Ri, { title: e.title, err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    A,
    e.canAdd ? /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => n.onAdd(), children: "添加账号" }) : null
  ] }), children: e.lines.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) }) : /* @__PURE__ */ i.jsxs(Ri, { title: e.title + " · 详情与授权", err: r, acts: A, children: [
    /* @__PURE__ */ i.jsxs("p", { children: [
      "状态：",
      e.statusLabel,
      "。三级权限默认拒绝：账号状态、空间上限、员工勾选任一不过都不能用；员工看不到 Token。"
    ] }),
    /* @__PURE__ */ i.jsx("h4", { children: "空间授权（第二级上限）" }),
    e.spaceGrants.length ? e.spaceGrants.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) : /* @__PURE__ */ i.jsx("p", { children: "暂无空间授权" }),
    e.spaces.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("label", { children: "空间" }),
      /* @__PURE__ */ i.jsx(ee, { value: w, onValueChange: (I) => j(I), searchable: !0, "aria-label": "空间", children: e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId)) }),
      /* @__PURE__ */ i.jsx("label", { children: "上限" }),
      /* @__PURE__ */ i.jsxs(ee, { value: v, onValueChange: (I) => g(I), "aria-label": "最高权限", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "可写" }),
        /* @__PURE__ */ i.jsx("option", { value: "none", children: "禁止" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantSpace(e.id, w, v)
      ), children: "保存空间授权" })
    ] }) : /* @__PURE__ */ i.jsx("p", { children: "先建空间再授权。" }),
    /* @__PURE__ */ i.jsx("h4", { children: "员工授权（第三级勾选）" }),
    e.toolGrants.length ? e.toolGrants.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) : /* @__PURE__ */ i.jsx("p", { children: "暂无员工授权（没勾选的员工不能用）" }),
    e.employees.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(ee, { value: y, onValueChange: (I) => b(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ i.jsx("label", { children: "工具 ID（* 为全部）" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          "aria-label": "工具 ID（* 为全部）",
          type: "text",
          value: C,
          onChange: (I) => E(I.target.value)
        }
      ),
      /* @__PURE__ */ i.jsx("label", { children: "读写" }),
      /* @__PURE__ */ i.jsxs(ee, { value: k, onValueChange: (I) => S(I), "aria-label": "访问级别", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "可写" })
      ] }),
      /* @__PURE__ */ i.jsx("label", { children: "策略" }),
      /* @__PURE__ */ i.jsxs(ee, { value: M, onValueChange: (I) => N(I), "aria-label": "审批策略", children: [
        /* @__PURE__ */ i.jsx("option", { value: "allow", children: "允许" }),
        /* @__PURE__ */ i.jsx("option", { value: "ask_each_time", children: "每次询问你" }),
        /* @__PURE__ */ i.jsx("option", { value: "read_only", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "deny", children: "禁止" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantTool(e.id, y, C, k, M)
      ), children: "保存员工授权" }),
      /* @__PURE__ */ i.jsx("h4", { children: "试一下能不能用" }),
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(ee, { value: D, onValueChange: (I) => z(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ i.jsx("label", { children: "操作" }),
      /* @__PURE__ */ i.jsxs(ee, { value: P, onValueChange: (I) => R(I), "aria-label": "操作", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "写" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => {
        n.onAuthorize(e.id, D, P).then(L);
      }, children: "裁定" }),
      /* @__PURE__ */ i.jsx("p", { children: _ })
    ] }) : /* @__PURE__ */ i.jsx("p", { children: "先创建员工再勾选授权。" })
  ] });
}
function vD(e, t, n, r) {
  const o = An(e);
  return o.render(/* @__PURE__ */ i.jsx(kT, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function ET(e, t) {
  if (t === "reset") return "choose";
  switch (e) {
    case "choose":
    case "discovered":
    case "error":
    case "done":
      return t === "discover" ? "discovering" : t === "submit" ? "submitting" : t === "oauth" ? "oauth-starting" : e;
    case "discovering":
      return t === "discovered" ? "discovered" : t === "fail" ? "error" : e;
    case "submitting":
    case "oauth-starting":
      return t === "succeed" ? "done" : t === "fail" ? "error" : e;
  }
}
function $l({ id: e, label: t, value: n, spaces: r, onChange: o }) {
  return /* @__PURE__ */ i.jsxs(
    ee,
    {
      id: e,
      className: "set-sel",
      "aria-label": t,
      value: n,
      style: { maxWidth: 230, minHeight: 44 },
      onValueChange: (s) => o(s),
      searchable: !0,
      children: [
        /* @__PURE__ */ i.jsx("option", { value: "", children: "所有空间都能用" }),
        r.map((s) => /* @__PURE__ */ i.jsxs("option", { value: s.spaceId, children: [
          "空间「",
          s.name,
          "」",
          s.current ? "（当前）" : ""
        ] }, s.spaceId))
      ]
    }
  );
}
function RT({ p: e, snap: t, bridge: n }) {
  const [r, o] = h.useState(e.spaceId);
  return /* @__PURE__ */ i.jsxs("div", { className: "card", "data-provider": e.id, children: [
    /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", alignItems: "center", gap: "var(--sp-3)", flexWrap: "wrap" }, children: [
      /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-17)", flex: 1 }, children: e.name }),
      /* @__PURE__ */ i.jsx("span", { className: "mh-badge", style: { color: e.stateColor, borderColor: e.stateColor }, children: e.stateLabel })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "mh-meta", children: [
      "类型 ",
      e.type,
      " · 协议 ",
      e.protocol,
      /* @__PURE__ */ i.jsx("br", {}),
      "接口地址 ",
      e.baseUrl || "（默认）",
      " · 模型编号 ",
      e.modelId || "（未填）",
      /* @__PURE__ */ i.jsx("br", {}),
      "能力全部开放（自动识别） · 凭证 ",
      e.credentialPresent ? t.live ? "已存后端（加密）" : "已提供（原型未保存）" : "未提供",
      t.live && e.isGlobal && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        " · ",
        /* @__PURE__ */ i.jsx("b", { children: "全局默认" })
      ] }),
      t.live && e.isFallback && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        " · ",
        /* @__PURE__ */ i.jsx("b", { children: "全局备用" })
      ] })
    ] }),
    e.state === "failed" && e.error && /* @__PURE__ */ i.jsxs("div", { className: "mh-err", children: [
      "失败原因 ",
      e.error.code,
      "：",
      e.error.message
    ] }),
    e.state === "simulated_prototype" && /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: "未接通真实测试：原型模拟仅通过形状校验，不代表已连接。" }),
    t.live && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "改归属空间（只改标签，不触 Key）" }),
          /* @__PURE__ */ i.jsx($l, { label: "供应商归属空间", value: r, spaces: t.spaces, onChange: o })
        ] }),
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: " " }),
          /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onSaveOwnership(e.id, r), children: "保存归属" })
        ] })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "mh-meta", children: [
        "归属 ",
        /* @__PURE__ */ i.jsx(
          "span",
          {
            className: "chip vault-badge" + (e.spaceId ? " ok" : ""),
            "data-ownership-scope": e.ownershipScope,
            title: e.spaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间",
            children: e.ownershipLabel
          }
        )
      ] })
    ] }),
    e.models.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "mh-meta", children: [
      "可用模型",
      e.models.map((s) => /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }, children: [
        /* @__PURE__ */ i.jsx("span", { children: s.id }),
        t.live && s.isGlobal && /* @__PURE__ */ i.jsx("b", { children: "全局默认" }),
        t.live && s.isFallback && /* @__PURE__ */ i.jsx("b", { children: "全局备用" }),
        t.live && s.pk && !s.isGlobal && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onSetGlobal(e.id, s.pk), children: "设为默认" }),
        t.live && s.pk && !s.isFallback && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onSetFallback(e.id, s.pk), children: "设为备用" }),
        t.live && s.pk && s.isFallback && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onSetFallback(e.id, ""), children: "清除备用" })
      ] }, s.pk || s.id))
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "mh-actions", children: [
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onTest(e.id), children: "测试连接" }),
      t.live && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onDiscoverSaved(e.id), children: "发现模型" }),
      t.live && e.authKind === "subscription_oauth" && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onRefreshOAuth(e.id), children: "刷新订阅授权" }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onToggle(e.id), children: e.state === "disabled" ? "启用" : "停用" }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onRemove(e.id), children: "删除" })
    ] })
  ] });
}
function NT({ snap: e, bridge: t }) {
  var M;
  const [n, r] = h.useState("choose"), o = (N) => r((D) => ET(D, N)), s = n === "discovering" || n === "submitting" || n === "oauth-starting", [l, a] = h.useState(e.defaultSpaceId), [c, u] = h.useState(""), [f, d] = h.useState(""), [m, p] = h.useState(!1), [x, w] = h.useState({
    name: "",
    authorizationUrl: "",
    tokenUrl: "",
    clientId: "",
    scopes: "",
    issuer: "",
    baseUrl: "",
    protocol: "openai_chat",
    spaceId: e.defaultSpaceId
  }), j = (N) => (D) => w((z) => ({ ...z, [N]: D.target.value })), [v, g] = h.useState({
    type: ((M = e.providerTypes[0]) == null ? void 0 : M[0]) ?? "openai",
    name: "",
    baseUrl: "",
    protocol: "openai-compatible",
    apiKey: "",
    modelId: "",
    spaceId: e.defaultSpaceId
  }), [y, b] = h.useState(null), C = h.useRef(0);
  async function E() {
    if (s) return;
    o("discover");
    const N = ++C.current, D = { ...v };
    g((z) => ({ ...z, apiKey: "", keyPresent: z.keyPresent || !!D.apiKey.trim() }));
    try {
      const z = await t.onDiscoverKey(D);
      if (N !== C.current) return;
      b(z), o(z.error ? "fail" : "discovered");
    } catch (z) {
      if (N !== C.current) return;
      b({ models: [], error: String((z == null ? void 0 : z.message) ?? z) }), o("fail");
    }
  }
  async function k() {
    if (s) return;
    o("submit");
    const N = { ...v };
    g((D) => ({ ...D, apiKey: "" }));
    try {
      await t.onAddProvider(N), b(null), o("succeed");
    } catch {
      o("fail");
    }
  }
  async function S() {
    try {
      const N = await t.onOidcFill(x.issuer.trim());
      w((D) => ({
        ...D,
        authorizationUrl: N.authorizationUrl,
        tokenUrl: N.tokenUrl,
        scopes: D.scopes.trim() ? D.scopes : N.scopes
      }));
    } catch {
    }
  }
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    e.notice && /* @__PURE__ */ i.jsxs(
      "div",
      {
        className: "card",
        role: e.notice.kind === "ok" ? "status" : "alert",
        "data-oauth-notice": e.notice.kind,
        children: [
          /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: e.notice.kind === "ok" ? "订阅授权已完成" : "订阅授权未完成" }),
          /* @__PURE__ */ i.jsx("div", { className: e.notice.kind === "ok" ? "mh-note" : "mh-err", children: e.notice.text }),
          /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onDismissNotice(), children: "知道了" }) })
        ]
      }
    ),
    /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: "订阅连接" }),
      /* @__PURE__ */ i.jsx("div", { className: "sub-grid", children: e.subs.map(({ name: N, supported: D }) => /* @__PURE__ */ i.jsxs(
        "button",
        {
          className: "sub-btn",
          disabled: s,
          onClick: () => {
            o("oauth"), t.onSubConnect(N, {
              clientId: c.trim(),
              redirectUri: f.trim(),
              spaceId: l
            }), o("reset");
          },
          children: [
            /* @__PURE__ */ i.jsx("span", { className: "jc-sub-ico", children: N }),
            /* @__PURE__ */ i.jsx("small", { children: e.live ? D === null ? "正在读取订阅入口…" : D ? "官方授权 · 授权后自动回本页" : "后端未提供入口（无可用应用 ID）· 先用 API Key" : "官方授权 · 连接后端后可用" })
          ]
        },
        N
      )) }),
      /* @__PURE__ */ i.jsx("p", { className: "sub", style: { margin: "var(--spx-10) 0 0" }, children: e.live ? "订阅走官方授权；标「后端未提供入口」的订阅暂未接通（无可用应用 ID），请改用下方 API Key。" : "原型模式未连接后端，订阅授权连接后可用；先用下方 API Key 了解流程。" }),
      /* @__PURE__ */ i.jsxs("details", { className: "adv-group", children: [
        /* @__PURE__ */ i.jsx("summary", { children: "订阅高级设置" }),
        /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "订阅归属空间" }),
            /* @__PURE__ */ i.jsx($l, { label: "订阅归属空间", value: l, spaces: e.spaces, onChange: a }),
            /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "发起授权时选定，之后不能改；不选则所有空间都能用" })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "应用 ID（应用编号）" }),
            /* @__PURE__ */ i.jsx(
              "input",
              {
                "aria-label": "应用 ID（应用编号）",
                autoComplete: "off",
                placeholder: "供应商官方发放的应用 ID",
                value: c,
                onChange: (N) => u(N.target.value)
              }
            )
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "授权后返回地址（Redirect URI）" }),
            /* @__PURE__ */ i.jsx(
              "input",
              {
                "aria-label": "授权后返回地址（Redirect URI）",
                placeholder: "默认回本页",
                value: f,
                onChange: (N) => d(N.target.value)
              }
            )
          ] })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", onClick: () => p((N) => !N), children: "其他订阅" }) }),
      m && /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "订阅名称" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "订阅名称", placeholder: "例如：某供应商订阅", value: x.name, onChange: j("name") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "授权地址（Authorization URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "授权地址（Authorization URL）", placeholder: "https://…/oauth/authorize", value: x.authorizationUrl, onChange: j("authorizationUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Token 地址（Token URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Token 地址（Token URL）", placeholder: "https://…/oauth/token", value: x.tokenUrl, onChange: j("tokenUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "应用编号" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "应用编号", autoComplete: "off", placeholder: "供应商官方发放的 应用编号", value: x.clientId, onChange: j("clientId") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Scopes（空格分隔）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Scopes（空格分隔）", placeholder: "例如：openid profile model.read", value: x.scopes, onChange: j("scopes") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "自动识别地址（OIDC Issuer，可选）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "自动识别地址（OIDC Issuer，可选）", placeholder: "https://…（issuer 根地址）", value: x.issuer, onChange: j("issuer") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型接口地址（接口地址，授权后发现模型用）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "模型接口地址（接口地址，授权后发现模型用）", placeholder: "https://api.example.com/v1", value: x.baseUrl, onChange: j("baseUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型协议" }),
            /* @__PURE__ */ i.jsxs(ee, { value: x.protocol, onValueChange: (N) => w((D) => ({ ...D, protocol: N })), "aria-label": "协议", children: [
              /* @__PURE__ */ i.jsx("option", { value: "openai_chat", children: "OpenAI 兼容" }),
              /* @__PURE__ */ i.jsx("option", { value: "anthropic_messages", children: "Anthropic" }),
              /* @__PURE__ */ i.jsx("option", { value: "gemini_generate", children: "Gemini" })
            ] })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
            /* @__PURE__ */ i.jsx(
              $l,
              {
                label: "供应商归属空间",
                value: x.spaceId,
                spaces: e.spaces,
                onChange: (N) => w((D) => ({ ...D, spaceId: N }))
              }
            ),
            /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
          ] })
        ] }),
        /* @__PURE__ */ i.jsxs("div", { className: "mh-actions", children: [
          /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", onClick: () => void S(), children: "从自动识别地址填" }),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip disc-btn",
              disabled: s,
              onClick: () => {
                o("oauth"), t.onCustomSub({ ...x }), o("reset");
              },
              children: "添加并走官方授权"
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "safenote", children: e.live ? "订阅走官方授权页，授权后自动回本页完成连接；凭证只进后端加密存储。" : "未接通后端：订阅授权连接后可用，先用 API Key 连接。" })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: "API Key 连接" }),
      /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "供应商类型" }),
          /* @__PURE__ */ i.jsx(
            ee,
            {
              value: v.type,
              onValueChange: (N) => {
                C.current++, b(null), g((D) => ({ ...D, type: N, apiKey: "", keyPresent: !1 })), o("reset");
              },
              searchable: !0,
              "aria-label": "供应商类型",
              children: e.providerTypes.map(([N, D]) => /* @__PURE__ */ i.jsx("option", { value: N, children: D }, N))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "显示名称" }),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              "aria-label": "显示名称",
              placeholder: "例如：我的 OpenAI 账号",
              value: v.name,
              onChange: (N) => g((D) => ({ ...D, name: N.target.value }))
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ i.jsxs("details", { className: "jc-adv", children: [
        /* @__PURE__ */ i.jsx("summary", { children: "接口高级设置" }),
        /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "接口地址（可选）" }),
            /* @__PURE__ */ i.jsx(
              "input",
              {
                "aria-label": "接口地址（可选）",
                placeholder: "https://api.example.com/v1",
                value: v.baseUrl,
                onChange: (N) => g((D) => ({ ...D, baseUrl: N.target.value }))
              }
            )
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "协议" }),
            /* @__PURE__ */ i.jsxs(ee, { value: v.protocol, onValueChange: (N) => g((D) => ({ ...D, protocol: N })), "aria-label": "协议", children: [
              /* @__PURE__ */ i.jsx("option", { children: "openai-compatible" }),
              /* @__PURE__ */ i.jsx("option", { children: "anthropic" }),
              /* @__PURE__ */ i.jsx("option", { children: "gemini" }),
              /* @__PURE__ */ i.jsx("option", { children: "ollama" })
            ] })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "API Key" }),
          /* @__PURE__ */ i.jsx(
            "input",
            {
              "aria-label": "API Key",
              type: "password",
              autoComplete: "off",
              placeholder: "粘贴 API Key，保存后不回显",
              value: v.apiKey,
              onChange: (N) => g((D) => ({ ...D, apiKey: N.target.value }))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
          /* @__PURE__ */ i.jsx(
            $l,
            {
              label: "供应商归属空间",
              value: v.spaceId,
              spaces: e.spaces,
              onChange: (N) => g((D) => ({ ...D, spaceId: N }))
            }
          ),
          /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void E(), children: n === "discovering" ? "正在查询可用模型…" : "获取可用模型" }) }),
      y && /* @__PURE__ */ i.jsx("div", { children: y.error ? /* @__PURE__ */ i.jsx("div", { className: "mh-err", children: y.error }) : y.note ? /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: y.note }) : y.models.map((N) => /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "disc-item",
          "aria-pressed": v.modelId === N,
          onClick: () => g((D) => ({ ...D, modelId: N })),
          children: N
        },
        N
      )) }),
      /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsx("label", { children: "模型编号" }),
        /* @__PURE__ */ i.jsx("div", { className: "field-hint", children: "点选上方发现结果自动回填；供应商不支持发现时手动填写。" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "模型编号",
            placeholder: "例如：gpt-… / claude-…",
            value: v.modelId,
            onChange: (N) => g((D) => ({ ...D, modelId: N.target.value }))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void k(), children: n === "submitting" ? "添加中…" : "添加供应商" }) })
    ] }),
    e.providers.map((N) => /* @__PURE__ */ i.jsx(RT, { p: N, snap: e, bridge: t }, N.id))
  ] });
}
function xD(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(NT, { snap: t, bridge: n }));
}
function Na(e, t, n, r) {
  const o = (s) => s !== 0 && Math.abs(s) < 0.01 ? "$" + s.toFixed(4) : e.formatCents(Math.round(s * 100));
  return t == null ? "未知价" + (r ? "（已知 " + o(r) + "）" : "") : o(t) + (n === !1 ? "（已知部分）" : "");
}
const PT = {
  display: "flex",
  justifyContent: "space-between",
  gap: "var(--sp-3)",
  padding: "var(--spx-6) 0",
  borderBottom: "1px solid var(--line)",
  fontSize: "var(--fs-13)"
};
function tt({ a: e, b: t }) {
  return /* @__PURE__ */ i.jsxs("div", { style: PT, children: [
    /* @__PURE__ */ i.jsx("span", { children: e }),
    /* @__PURE__ */ i.jsx("b", { children: t })
  ] });
}
const _T = (e) => Number(e || 0).toLocaleString("zh-CN");
function IT({ title: e, rows: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: e }),
    /* @__PURE__ */ i.jsx(
      th,
      {
        ariaLabel: e + "用量表",
        data: t,
        getRowId: (r) => r.label,
        filterPlaceholder: "筛选…",
        pageSize: 5,
        columns: [
          { accessorKey: "label", header: "名称" },
          {
            accessorKey: "calls",
            header: "调用",
            cell: ({ getValue: r }) => _T(Number(r() || 0))
          },
          {
            accessorKey: "tokens",
            header: "Token",
            cell: ({ getValue: r }) => n.formatTokens(Number(r() || 0))
          },
          {
            id: "cost",
            header: "费用",
            accessorFn: (r) => r.cost ?? -1,
            cell: ({ row: r }) => Na(
              n,
              r.original.cost,
              r.original.costComplete,
              r.original.costKnown
            )
          }
        ]
      }
    )
  ] }) : null;
}
const po = (e) => e.cost != null ? e.cost : e.costKnown ?? null, Gg = (e) => e.split(" · ")[0], TT = {
  position: "absolute",
  width: 1,
  height: 1,
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap"
};
function Eu({ title: e, rows: t, bridge: n, daily: r }) {
  const o = q.useRef(null), [s, l] = q.useState(""), [a, c] = q.useState(!1), u = t.some((v) => po(v) != null), f = r ? t : [...t].sort(
    (v, g) => u ? (po(g) ?? -1) - (po(v) ?? -1) : g.tokens - v.tokens
  ), d = r ? f : f.slice(0, 10), m = t.filter((v) => po(v) == null).length, p = t.some((v) => v.cost == null && v.costKnown != null), x = (v) => u ? Na(n, v.cost, v.costComplete, v.costKnown) : n.formatTokens(v.tokens) + " Token", w = u ? "柱为已知费用" + (m ? "；" + m + " 项未定价，图中留空不按 0" : "") + (p ? "；含未定价的只画已知部分" : "") : "费用未定价（未知，不按 0），改按 Token 显示", j = d.map((v) => v.label + "|" + (u ? po(v) : v.tokens)).join(";");
  return q.useEffect(() => {
    const v = o.current;
    if (!v || !d.length) return;
    let g = !1, y = null, b = null;
    return import("./uPlot.esm-B2xbhHIO.js").then((C) => {
      if (g || !o.current) return;
      const E = C.default, k = getComputedStyle(document.documentElement), S = (z, P) => k.getPropertyValue(z).trim() || P, M = d.map((z, P) => {
        if (!r) return P;
        const R = Date.parse(Gg(z.label));
        return Number.isNaN(R) ? P : R / 1e3;
      }), N = d.map((z) => u ? po(z) : z.tokens), D = 180;
      y = new E({
        width: Math.max(240, v.clientWidth),
        height: D,
        legend: { show: !1 },
        cursor: { points: { show: !1 } },
        scales: { x: r ? { time: !0 } : { time: !1, range: [-0.6, Math.max(0.4, d.length - 0.4)] }, y: { range: (z, P, R) => [0, R > 0 ? R * 1.15 : 1] } },
        axes: [
          {
            stroke: S("--ink2", "#5c5648"),
            grid: { show: !1 },
            space: r ? 64 : 48,
            font: "11px system-ui, sans-serif",
            values: (z, P) => {
              const R = /* @__PURE__ */ new Set();
              return P.map((_) => {
                if (r) {
                  const T = new Date(_ * 1e3), A = T.getMonth() + 1 + "-" + T.getDate();
                  return R.has(A) ? "" : (R.add(A), A);
                }
                const L = d[Math.round(_)];
                if (!L || Math.abs(_ - Math.round(_)) > 0.01) return "";
                const O = Gg(L.label);
                return O.length > 10 ? O.slice(0, 10) + "…" : O;
              });
            }
          },
          {
            stroke: S("--ink2", "#5c5648"),
            grid: { stroke: S("--line", "#e6ddc9"), width: 1 },
            font: "11px system-ui, sans-serif",
            size: 56,
            values: (z, P) => P.map((R) => u ? R !== 0 && Math.abs(R) < 0.01 ? "$" + R.toFixed(3) : n.formatCents(Math.round(R * 100)) : n.formatTokens(R))
          }
        ],
        series: [{}, {
          label: e,
          stroke: S("--amber", "#9d5a17"),
          fill: S("--amber2", "#e8a04c"),
          width: 1,
          points: { show: !1 },
          paths: E.paths.bars({ size: [0.62, 48] })
        }],
        hooks: {
          setCursor: [(z) => {
            const P = z.cursor.idx, R = P == null ? null : d[P];
            l(R ? R.label + "：" + x(R) : "");
          }]
        }
      }, [M, N], v), b = new ResizeObserver(() => {
        y && v.clientWidth > 0 && y.setSize({ width: v.clientWidth, height: D });
      }), b.observe(v);
    }).catch(() => {
      g || c(!0);
    }), () => {
      g = !0, b == null || b.disconnect(), y == null || y.destroy();
    };
  }, [j]), t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
      e,
      u ? "（费用）" : "（Token）"
    ] }),
    a ? d.map((v, g) => /* @__PURE__ */ i.jsx(tt, { a: v.label, b: x(v) }, g)) : /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: o,
        className: "usage-chart",
        role: "img",
        "aria-label": e + "柱状图，" + w,
        style: { marginTop: 8 }
      }
    ),
    /* @__PURE__ */ i.jsxs("p", { style: { fontSize: 12, color: "var(--ink2)", marginTop: 6 }, children: [
      s || w,
      !r && f.length > d.length ? "；只画前 " + d.length + " 项，共 " + f.length + " 项" : ""
    ] }),
    /* @__PURE__ */ i.jsx("ul", { style: TT, children: f.map((v, g) => /* @__PURE__ */ i.jsxs("li", { children: [
      v.label,
      "：",
      x(v)
    ] }, g)) })
  ] }) : null;
}
function jj({ snap: e, bridge: t }) {
  const n = e.softUSD;
  return /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: "预算软提醒" }),
    /* @__PURE__ */ i.jsx("div", { className: "big", children: n > 0 ? t.formatCents(Math.round(n * 100)).replace(/\.00$/, "") : "不提醒" }),
    /* @__PURE__ */ i.jsx("p", { children: "超了只提醒，继续干活不中断" }),
    /* @__PURE__ */ i.jsxs("label", { style: { display: "block", marginTop: "var(--spx-10)", fontSize: "var(--fs-13)" }, children: [
      "提醒阈值（每月）",
      /* @__PURE__ */ i.jsx(
        ee,
        {
          value: String(n),
          onValueChange: (r) => t.onSoftThreshold(Number(r)),
          style: { display: "block", width: "100%", marginTop: 6, minHeight: 44 },
          "aria-label": "提醒阈值",
          children: [0, 5, 10, 20, 50, 100].map((r) => /* @__PURE__ */ i.jsx("option", { value: r, children: r === 0 ? "不提醒" : "$" + r }, r))
        }
      )
    ] })
  ] });
}
function Kg({ snap: e, bridge: t, withSoft: n }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(
      be,
      {
        variant: "page",
        className: "usage-empty",
        title: "暂无真实用量",
        text: "连接" + (e.live ? "模型" : "后端与模型") + "并开始工作后，这里按下面维度显示真实消耗。" + (e.live ? "上方筛选可切换时间与空间。" : ""),
        children: [
          /* @__PURE__ */ i.jsxs("div", { className: "dim-row", children: [
            /* @__PURE__ */ i.jsx("span", { children: "按模型" }),
            /* @__PURE__ */ i.jsx("span", { children: "按员工" }),
            /* @__PURE__ */ i.jsx("span", { children: "按任务" }),
            /* @__PURE__ */ i.jsx("span", { children: "按日" }),
            /* @__PURE__ */ i.jsx("span", { children: "费用" })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { className: "next-steps", children: [
            "下一步：",
            /* @__PURE__ */ i.jsx("b", { children: "1" }),
            " 去连接模型 → ",
            /* @__PURE__ */ i.jsx("b", { children: "2" }),
            " 创建员工派活 → ",
            /* @__PURE__ */ i.jsx("b", { children: "3" }),
            " 回这里看真实消耗与预算。"
          ] })
        ]
      }
    ),
    /* @__PURE__ */ i.jsxs("div", { className: "cards", children: [
      !e.live && /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "你的 AI 员工" }),
        /* @__PURE__ */ i.jsxs("div", { className: "big", children: [
          e.employeeCount,
          " 位"
        ] }),
        /* @__PURE__ */ i.jsx("p", { children: "本机名单" })
      ] }),
      n && /* @__PURE__ */ i.jsx(jj, { snap: e, bridge: t })
    ] })
  ] });
}
function DT({ snap: e, bridge: t }) {
  var o, s, l;
  const n = [[7, "近7天"], [30, "近30天"], [90, "近90天"], [0, "全部"]], r = e.sum;
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center", marginBottom: "var(--sp-3)" }, children: [
      n.map(([a, c]) => /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          "aria-pressed": e.days === a,
          onClick: () => t.onDays(a),
          children: c
        },
        a
      )),
      e.live && e.companies.length > 0 && /* @__PURE__ */ i.jsxs(
        ee,
        {
          className: "chip",
          "aria-label": "按空间筛选",
          style: { minHeight: 44 },
          value: e.spaceId,
          onValueChange: (a) => t.onSpace(a),
          searchable: !0,
          children: [
            /* @__PURE__ */ i.jsx("option", { value: "", children: "全部空间" }),
            e.companies.map((a) => /* @__PURE__ */ i.jsx("option", { value: a.spaceId, children: a.name }, a.spaceId))
          ]
        }
      ),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onRefresh(), children: "刷新" }),
      e.live && r && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onExport(), children: "导出 CSV" })
    ] }),
    e.err && /* @__PURE__ */ i.jsx(
      On,
      {
        text: e.err,
        onRetry: () => t.onRefresh(),
        retryLabel: "重试读取"
      }
    ),
    e.live ? e.loading && !r ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取真实用量…" }) : r ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      !r.calls && /* @__PURE__ */ i.jsx(
        be,
        {
          text: "这个范围暂无调用记录，下面是真实的零，不放假数字。"
        }
      ),
      /* @__PURE__ */ i.jsxs("div", { className: "cards", children: [
        /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ i.jsx("div", { className: "k", children: "调用次数" }),
          /* @__PURE__ */ i.jsx("div", { className: "big", children: t.formatNumber(r.calls) }),
          /* @__PURE__ */ i.jsxs("p", { children: [
            e.days ? "近" + e.days + "天" : "全部",
            e.spaceId ? " · 本空间" : ""
          ] })
        ] }),
        /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ i.jsx("div", { className: "k", children: "总 Token" }),
          /* @__PURE__ */ i.jsx("div", { className: "big", children: t.formatNumber(r.totalTokens) }),
          /* @__PURE__ */ i.jsxs("p", { children: [
            "输入 ",
            t.formatNumber(r.tokensIn),
            " · 输出 ",
            t.formatNumber(r.tokensOut)
          ] })
        ] }),
        /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ i.jsx("div", { className: "k", children: "费用" }),
          /* @__PURE__ */ i.jsx("div", { className: "big", style: { fontSize: "var(--fs-22)" }, children: Na(t, r.cost, r.costComplete, r.costKnown) }),
          /* @__PURE__ */ i.jsx("p", { children: r.costComplete ? "已全部定价" : "未定价模型：" + (r.unknownModels.join("、") || "未知") + "，费用不完整" })
        ] }),
        /* @__PURE__ */ i.jsx(jj, { snap: e, bridge: t })
      ] }),
      r.costMessage && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--spx-10)" }, children: r.costMessage }),
      r.budgetNote && /* @__PURE__ */ i.jsx("p", { className: "sub", children: r.budgetNote }),
      /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "LLM 评估（本地指标）" }),
        (o = e.llmEval) != null && o.unavailable ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "评估面暂不可用" }) : !e.llmEval || !e.llmEval.total ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "暂无评估记录" }) : e.llmEval.byMetric.map((a) => /* @__PURE__ */ i.jsx(
          tt,
          {
            a: `${a.metric} · ${t.formatNumber(a.count)} 次`,
            b: "均分 " + Number(a.avg).toFixed(3)
          },
          a.metric
        ))
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "分析报表（duckdb 只读聚合）" }),
        !e.analytics || !e.analytics.available ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: ((s = e.analytics) == null ? void 0 : s.reason) || "分析引擎未启用（analytics extra 未安装），其余用量数字不受影响" }) : e.analytics.calls ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "单次 Token p95",
              b: e.analytics.p95TotalTokens == null ? "—" : t.formatNumber(
                Math.round(e.analytics.p95TotalTokens)
              )
            }
          ),
          e.analytics.dailyByModel.slice(0, 7).map((a) => /* @__PURE__ */ i.jsx(
            tt,
            {
              a: `${a.date} · ${a.model} · ${t.formatNumber(a.calls)} 次`,
              b: t.formatTokens(a.totalTokens) + " Token"
            },
            a.date + "|" + a.model
          )),
          /* @__PURE__ */ i.jsxs("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: [
            "SQLite 用量账本为唯一真相，duckdb 只聚合不落账",
            e.analytics.costComplete ? "" : "；含未定价模型，费用只报已知部分"
          ] })
        ] }) : /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "暂无可分析的调用记录" })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "经营指标（口径可复算）" }),
        !e.metrics || e.metrics.unavailable ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "指标面暂不可用" }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "任务完成率（终态口径）",
              b: e.metrics.completionRate == null ? "暂无终态任务" : (e.metrics.completionRate * 100).toFixed(1) + "%（" + t.formatNumber(e.metrics.completed) + "/" + t.formatNumber(e.metrics.terminal) + "）"
            }
          ),
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "完成周期 p50 / p90",
              b: e.metrics.cycleP50Hours == null ? "暂无周期样本" : e.metrics.cycleP50Hours.toFixed(1) + "h / " + Number(e.metrics.cycleP90Hours || 0).toFixed(1) + "h（样本 " + t.formatNumber(e.metrics.cycleSample) + "）"
            }
          ),
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "成本占比最高模型",
              b: e.metrics.topModelShare == null ? (e.metrics.topModel || "暂无") + "（含未定价，占比未知）" : e.metrics.topModel + " · " + e.metrics.topModelShare.toFixed(1) + "%"
            }
          ),
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "异常日花费",
              b: e.metrics.flaggedDates.length ? e.metrics.flaggedDates.join("、") : "无"
            }
          ),
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "负载异常员工",
              b: e.metrics.overloaded.length ? e.metrics.overloaded.join("、") : "无"
            }
          ),
          /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.forecastNote }),
          /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.scenarioNote })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx(Eu, { title: "按模型", rows: r.byModel, bridge: t }),
      /* @__PURE__ */ i.jsx(Eu, { title: "按员工", rows: r.byBot, bridge: t }),
      /* @__PURE__ */ i.jsx(IT, { title: "按任务/会话", rows: r.byTask, bridge: t }),
      e.rep && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
          /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
            "趋势与预测（近",
            t.formatNumber(e.rep.days),
            "天）"
          ] }),
          /* @__PURE__ */ i.jsx(tt, { a: "与上一周期调用差", b: t.formatNumber(e.rep.callsDelta) }),
          /* @__PURE__ */ i.jsx(tt, { a: "与上一周期 Token 差", b: t.formatNumber(e.rep.tokensDelta) }),
          /* @__PURE__ */ i.jsx(
            tt,
            {
              a: "未来30天已知费用预测",
              b: "$" + Number(e.rep.forecast30dKnown || 0).toFixed(4)
            }
          ),
          /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.rep.forecastBasis }),
          e.rep.savingTips.map((a, c) => /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-13)", marginTop: "var(--spx-6)" }, children: a }, c)),
          /* @__PURE__ */ i.jsxs("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)", marginTop: "var(--spx-6)" }, children: [
            e.rep.freeQuotaNote,
            " ",
            e.rep.rechargeNote
          ] })
        ] }),
        /* @__PURE__ */ i.jsx(Eu, { title: "按日", rows: e.rep.daily, bridge: t, daily: !0 })
      ] }),
      ((l = e.policy) == null ? void 0 : l.ownerCap) && /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "后端每月总上限（硬上限）" }),
        /* @__PURE__ */ i.jsx(tt, { a: "上限", b: e.policy.ownerCap.capUsd == null ? "未设置" : "$" + e.policy.ownerCap.capUsd }),
        /* @__PURE__ */ i.jsx(tt, { a: "本月已花", b: Na(
          t,
          e.policy.ownerCap.cost,
          e.policy.ownerCap.costComplete,
          e.policy.ownerCap.cost
        ) }),
        e.policy.ownerCap.message && /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-13)" }, children: e.policy.ownerCap.message }),
        /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: "这是后端硬上限，到了会停；与上方软提醒不同，本页不新建硬上限。" })
      ] }),
      e.policy && !e.policy.ownerCap && e.policy.unlimited && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-3)" }, children: e.policy.message || "不设上限" }),
      e.hardBudgets.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "员工后端硬预算（已配置）" }),
        e.hardBudgets.map((a) => /* @__PURE__ */ i.jsx(
          tt,
          {
            a: `${a.name} · ${a.periodLabel} · 已用 ${t.formatNumber(a.calls)} 次${a.exceeded ? " · 已超限" : ""}`,
            b: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onRemoveBudget(a.name), children: e.confirmRemove === a.name ? "确认移除硬预算" : "移除硬预算" })
          },
          a.name
        )),
        /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: "硬预算超限会拦派活；软提醒定版下建议移除，只保留提醒。" })
      ] })
    ] }) : /* @__PURE__ */ i.jsx(Kg, { snap: e, bridge: t, withSoft: !0 }) : /* @__PURE__ */ i.jsx(Kg, { snap: e, bridge: t, withSoft: !0 })
  ] });
}
function yD(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(DT, { snap: t, bridge: n }));
}
function MT({ snap: e, bridge: t }) {
  const n = e.live && (!e.loaded || e.busy);
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx(
      ee,
      {
        className: "set-sel",
        "aria-label": "审批档位",
        disabled: n,
        value: e.tier,
        onValueChange: (r) => t.onChange(r),
        children: e.tiers.map(([r, o]) => /* @__PURE__ */ i.jsx("option", { value: r, children: o }, r))
      }
    ),
    e.live && e.err && /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onRetry(), children: "重试读取" })
  ] });
}
function wD(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(MT, { snap: t, bridge: n }));
}
function FT(e) {
  const t = [], n = /* @__PURE__ */ new Set();
  for (const r of e || [])
    for (const o of r.items || []) {
      if (o == null) continue;
      let s = "", l = "", a = "", c = null;
      if (typeof o == "string")
        s = o, /^https?:\/\//.test(o) ? l = o : a = o;
      else if (typeof o == "object") {
        const m = o;
        s = String(m.name || m.title || m.path || m.file || m.url || "成果"), l = String(
          m.url || m.href || (/^https?:\/\//.test(String(m.path || "")) ? m.path : "") || ""
        ), a = l ? "" : String(m.path || m.file || "");
        const p = m.size != null ? m.size : m.bytes;
        c = p == null ? null : Number(p);
      } else
        continue;
      const u = s + "|" + l + "|" + a;
      if (!s || n.has(u)) continue;
      n.add(u);
      const f = (s.split(".").pop() || "").toLowerCase(), d = l ? "link" : /^(png|jpe?g|gif|webp|svg|bmp)$/.test(f) ? "image" : f === "pdf" ? "pdf" : f === "xlsx" ? "sheet" : f === "csv" ? "csv" : /^(txt|md|json|log|py|js|ts|tsx|html|css|ya?ml|toml|sh)$/.test(f) ? "text" : "other";
      t.push({ name: s, url: l, path: a, from: r.from, size: c, kind: d });
    }
  return t;
}
const bj = {
  image: "图片",
  text: "文本",
  pdf: "PDF",
  sheet: "表格",
  csv: "CSV 表格",
  link: "链接",
  other: "文件"
};
let hl = null;
function AT() {
  return hl || (hl = import(new URL("assets/file-preview.js", document.baseURI).href).catch((t) => {
    throw hl = null, t;
  })), hl;
}
function OT({ preview: e }) {
  const t = q.useRef(null), n = q.useRef(null), [r, o] = q.useState(""), s = q.useRef(e);
  return s.current = e, q.useEffect(() => {
    let l = !0;
    return AT().then((a) => {
      if (!l || !t.current) return;
      const c = s.current;
      n.current = a.mount(t.current, {
        kind: c.kind,
        name: c.name,
        url: c.blobUrl
      });
    }).catch((a) => {
      l && o(
        "预览组件加载失败：" + (a instanceof Error ? a.message : String(a)) + "。可下载查看。"
      );
    }), () => {
      var a;
      l = !1, (a = n.current) == null || a.unmount(), n.current = null;
    };
  }, []), q.useEffect(() => {
    var l;
    (l = n.current) == null || l.update({
      kind: e.kind,
      name: e.name,
      url: e.blobUrl
    });
  }, [e.kind, e.name, e.blobUrl]), r ? /* @__PURE__ */ i.jsx("div", { className: "bc-err", role: "alert", children: r }) : /* @__PURE__ */ i.jsx("div", { ref: t, "data-bc-zone": "file-preview" });
}
const Ru = 8e3;
function LT(e = window.location) {
  const t = "/ui2/", n = e.pathname.indexOf(t);
  return n >= 0 ? e.pathname.slice(0, n + t.length) + "assets/monaco.js" : e.pathname.endsWith("/ui2") ? e.pathname + "/assets/monaco.js" : new URL("assets/monaco.js", e.href).href;
}
function zT({
  preview: e,
  bridge: t
}) {
  const n = q.useRef(null), r = q.useRef(null), [o, s] = q.useState(
    "loading"
  ), [l, a] = q.useState(!1), [c, u] = q.useState(!1), [f, d] = q.useState(""), m = !!e.writable && !!e.sha256, p = e.content.length > Ru;
  q.useEffect(() => {
    let w = !1, j = null;
    return s("loading"), a(!1), d(""), import(
      /* @vite-ignore */
      LT()
    ).then((v) => w || !n.current ? null : v.mount(
      n.current,
      {
        name: e.name,
        path: e.path,
        content: e.content
      },
      m ? {
        onSave: (g) => t.onSavePreview(g),
        onDirtyChange: (g) => {
          a(g), g && d("");
        },
        onError: (g) => d("保存失败：" + g)
      } : {}
    )).then((v) => {
      if (w) {
        v == null || v.dispose();
        return;
      }
      j = v, r.current = v, v && s("ready");
    }).catch(() => {
      w || s("failed");
    }), () => {
      w = !0, j == null || j.dispose(), r.current === j && (r.current = null);
    };
  }, [e.name, e.path, e.content, m]);
  const x = () => {
    const w = r.current;
    !w || c || (u(!0), d(""), w.save().then((j) => {
      j && d("已保存到服务端文件。");
    }).catch(
      (j) => d(
        "保存失败：" + (j instanceof Error ? j.message : String(j))
      )
    ).then(() => u(!1)));
  };
  return o === "failed" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("div", { className: "bc-term-out", children: p ? e.content.slice(0, Ru) : e.content }),
    /* @__PURE__ */ i.jsxs("div", { className: "bc-note", children: [
      "代码编辑器加载失败，已显示纯文本预览",
      p ? `（前 ${Ru} 字，完整内容请下载）` : "",
      "。"
    ] })
  ] }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: n,
        className: "bc-monaco",
        role: "region",
        "aria-label": `代码预览：${e.name}`
      }
    ),
    /* @__PURE__ */ i.jsxs("div", { className: "bc-note", children: [
      o === "loading" ? "正在加载代码编辑器…" : m ? l ? "有未保存修改：点「保存」或按 Ctrl+S 原地保存到服务端文件（保存前服务端会核对文件未被他人改动）。" : "可编辑：修改后点「保存」或按 Ctrl+S 原地保存到服务端文件。" : "只读预览：当前账号对这个文件只有读权限（只读成员或他人空间），修改请下载后处理。",
      f ? " " + f : ""
    ] }),
    m && o === "ready" && /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", disabled: !l || c, onClick: x, children: c ? "保存中…" : "保存" }) })
  ] });
}
function $T({
  preview: e,
  bridge: t
}) {
  return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
    /* @__PURE__ */ i.jsx("b", { children: e.name }),
    /* @__PURE__ */ i.jsxs("small", { children: [
      bj[e.kind],
      t.formatBytes(e.size) ? " · " + t.formatBytes(e.size) : "",
      e.path ? " · " + e.path : ""
    ] }),
    e.loading ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取预览…", rows: 2, className: "bc-note" }) : e.error ? /* @__PURE__ */ i.jsx(On, { className: "bc-err", text: e.error }) : e.kind === "image" && e.blobUrl ? /* @__PURE__ */ i.jsx("img", { className: "frame", alt: e.name, src: e.blobUrl }) : (e.kind === "pdf" || e.kind === "sheet" || e.kind === "csv") && e.blobUrl ? /* @__PURE__ */ i.jsx(OT, { preview: e }) : e.content || e.kind === "text" ? /* @__PURE__ */ i.jsx(zT, { preview: e, bridge: t }) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "后端未返回可预览内容，可下载查看。" }),
    /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onClosePreview(), children: "关闭预览" }) })
  ] });
}
function VT({
  live: e,
  trash: t,
  bridge: n
}) {
  const [r, o] = q.useState(""), s = !!t.restoringId || !!t.purgingId || t.emptying, l = t.loaded && t.entries.length > 0 ? "（" + t.entries.length + "）" : "";
  return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", "data-bc-zone": "trash", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "bc-acts", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          "aria-expanded": t.open,
          onClick: () => n.onTrashToggle(),
          children: t.open ? "收起回收站" : "回收站" + l
        }
      ),
      t.open && e && /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          disabled: t.loading,
          onClick: () => n.onTrashRefresh(),
          children: t.loading ? "读取中…" : "刷新回收站"
        }
      ),
      t.open && e && t.entries.length > 0 && (r === "empty" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            disabled: s,
            onClick: () => {
              o(""), n.onTrashEmpty();
            },
            children: t.emptying ? "清空中…" : "确认清空（" + t.entries.length + " 条，不可恢复）"
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            disabled: s,
            onClick: () => o(""),
            children: "取消"
          }
        )
      ] }) : /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          disabled: s,
          onClick: () => o("empty"),
          children: t.emptying ? "清空中…" : "清空回收站"
        }
      ))
    ] }),
    t.open && (e ? t.loading && !t.loaded ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取回收站…", rows: 2, className: "bc-note" }) : t.error ? /* @__PURE__ */ i.jsx(
      On,
      {
        className: "bc-err",
        text: t.error,
        onRetry: () => n.onTrashRefresh()
      }
    ) : t.entries.length === 0 ? /* @__PURE__ */ i.jsx(
      be,
      {
        className: "bc-note",
        text: "回收站是空的。删除经审批执行后，文件会先移进回收站，可在这里恢复到原位置。"
      }
    ) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      t.entries.map((a) => {
        const c = a.path.split("/").filter(Boolean).pop() || a.path, u = n.formatDateTime(a.deletedAt), f = t.restoringId === a.backupId, d = t.purgingId === a.backupId, m = r === "restore:" + a.backupId, p = r === "purge:" + a.backupId;
        return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
          /* @__PURE__ */ i.jsx("b", { children: c }),
          /* @__PURE__ */ i.jsxs("small", { children: [
            a.kind || "文件",
            a.path ? " · " + a.path : "",
            a.deletedBy ? " · 删除人：" + a.deletedBy : "",
            u ? " · " + u : ""
          ] }),
          /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: m ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => {
                  o(""), n.onTrashRestore(a);
                },
                children: f ? "恢复中…" : "确认恢复到原位置"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => o(""),
                children: "取消"
              }
            )
          ] }) : p ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => {
                  o(""), n.onTrashPurge(a);
                },
                children: d ? "彻底删除中…" : "确认彻底删除（不可恢复）"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => o(""),
                children: "取消"
              }
            )
          ] }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => o("restore:" + a.backupId),
                children: f ? "恢复中…" : "恢复"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => o("purge:" + a.backupId),
                children: d ? "彻底删除中…" : "彻底删除"
              }
            )
          ] }) })
        ] }, a.backupId);
      }),
      /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "恢复会把文件移回原位置；原位置已有同名文件时后端会拒绝，先改名或移走它再恢复。彻底删除不可恢复，删前会再确认一次；清空只删你有权删的条目，只读共享条目会跳过并如实报数。" })
    ] }) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "未连接后端，回收站连接后显示。删除经审批执行后，文件会先移进回收站，可在这里恢复。" }))
  ] });
}
function BT({
  snap: e,
  bridge: t
}) {
  const n = FT(e.sources);
  return /* @__PURE__ */ i.jsxs("section", { className: "bc-sec", "data-bc-zone": "results", children: [
    /* @__PURE__ */ i.jsx("h4", { children: "成果" }),
    e.live ? e.loading && n.length === 0 ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取成果…", rows: 2, className: "bc-note" }) : n.length === 0 ? /* @__PURE__ */ i.jsx(
      be,
      {
        className: "bc-note",
        text: "还没有成果。任务产出的文件会沉淀在这里。"
      }
    ) : n.map((r, o) => /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
      /* @__PURE__ */ i.jsx("b", { children: r.name }),
      /* @__PURE__ */ i.jsxs("small", { children: [
        bj[r.kind],
        t.formatBytes(r.size) ? " · " + t.formatBytes(r.size) : "",
        " · 来自：" + r.from
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: r.url ? /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onOpen(r), children: "打开链接" }) : r.path ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onView(r), children: "查看" }),
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onDownload(r), children: "下载" })
      ] }) : /* @__PURE__ */ i.jsx("span", { className: "bc-note", children: "后端未给可打开链接或文件路径" }) })
    ] }, r.name + "|" + r.path + "|" + r.url + "|" + o)) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "未连接后端，成果连接后显示。" }),
    e.error && /* @__PURE__ */ i.jsx("div", { className: "bc-err", role: "alert", children: e.error }),
    e.preview && /* @__PURE__ */ i.jsx($T, { preview: e.preview, bridge: t }),
    /* @__PURE__ */ i.jsx(VT, { live: e.live, trash: e.trash, bridge: t })
  ] });
}
const Nu = /* @__PURE__ */ new Map();
function SD(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = Nu.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    Nu.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = An(r), o._jcEl = r, Nu.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(BT, { snap: t, bridge: n })), !0;
}
const Cj = ["pending", "pending_assignment", "running", "reviewing"], fh = [
  ["", "全部"],
  ["pending_assignment", "待指派"],
  ["pending", "待执行"],
  ["running", "执行中"],
  ["reviewing", "复核中"],
  ["completed", "已完成"],
  ["failed", "失败"],
  ["cancelled", "已取消"]
], HT = [
  ["priority", "重要先做"],
  ["newest", "最新创建"],
  ["oldest", "最早创建"],
  ["updated", "最近更新"],
  ["title", "按标题"]
];
function UT({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务状态筛选", children: [
    fh.map(([n, r]) => /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        type: "button",
        "aria-pressed": e.statusFilter === n,
        onClick: () => t.onFilter(n, e.sort),
        children: r
      },
      n || "all"
    )),
    /* @__PURE__ */ i.jsx(
      ee,
      {
        "aria-label": "任务排序",
        value: e.sort,
        onValueChange: (n) => t.onFilter(e.statusFilter, n),
        children: HT.map(([n, r]) => /* @__PURE__ */ i.jsx("option", { value: n, children: r }, n))
      }
    )
  ] });
}
function WT({ snap: e, bridge: t }) {
  const [n, r] = h.useState(""), [o, s] = h.useState(""), [l, a] = h.useState(!1);
  if (!e.employees.length)
    return /* @__PURE__ */ i.jsx("p", { className: "sub", children: "先创建一位 AI 员工，再派任务。" });
  const c = e.employees.some((f) => f.id === n) ? n : e.employees[0].id;
  async function u() {
    const f = o.trim();
    if (!(!f || l)) {
      a(!0);
      try {
        await t.onAssign(c, f) && s("");
      } finally {
        a(!1);
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "work-form", children: [
    /* @__PURE__ */ i.jsx(
      ee,
      {
        "aria-label": "选择员工",
        value: c,
        onValueChange: (f) => r(f),
        searchable: !0,
        children: e.employees.map((f) => /* @__PURE__ */ i.jsx("option", { value: f.id, children: f.name }, f.id))
      }
    ),
    /* @__PURE__ */ i.jsx(
      "input",
      {
        placeholder: "派一个任务，例如：整理本周客户询盘",
        "aria-label": "任务内容",
        value: o,
        onChange: (f) => s(f.target.value),
        onKeyDown: (f) => {
          f.key === "Enter" && !f.nativeEvent.isComposing && u();
        }
      }
    ),
    /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: l, onClick: () => void u(), children: "派任务" })
  ] });
}
function GT({ snap: e, bridge: t }) {
  const [n, r] = h.useState(""), o = e.market;
  if (!e.live || !o) return null;
  const s = o.candidates.some((a) => a.id === n) ? n : (o.candidates.find((a) => a.available) || o.candidates[0] || { id: "" }).id, l = o.candidates.find((a) => a.id === s);
  return /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginBottom: 12 }, children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: "任务市场" }),
    o.err ? /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
      "任务市场读取失败",
      /* @__PURE__ */ i.jsx("small", { children: o.err })
    ] }) }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "审查独立性",
        /* @__PURE__ */ i.jsx("small", { children: o.reviewLabel })
      ] }) }),
      o.candidates.length ? o.candidates.map((a) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsx("b", { children: a.name }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          "信誉分 " + a.scoreLabel,
          " · 完成 " + a.completedLabel,
          " · 失败 " + a.failedLabel,
          " · 当前负载 " + a.loadLabel,
          a.available ? "" : " · 当前不可认领"
        ] })
      ] }) }, a.id)) : /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "暂无候选员工",
        /* @__PURE__ */ i.jsx("small", { children: "后端未返回可认领的员工。" })
      ] }) }),
      o.openTasks.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "work-form", children: [
          /* @__PURE__ */ i.jsx(
            ee,
            {
              searchable: !0,
              "aria-label": "认领员工",
              value: s,
              onValueChange: (a) => r(a),
              children: o.candidates.map((a) => /* @__PURE__ */ i.jsx("option", { value: a.id, children: a.name }, a.id))
            }
          ),
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "开放任务可认领给所选员工，或自动派工。" })
        ] }),
        o.openTasks.map((a) => /* @__PURE__ */ i.jsxs("div", { className: "work-row", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("b", { children: a.title }),
            /* @__PURE__ */ i.jsxs("small", { children: [
              a.statusLabel,
              a.priorityLabel ? " · " + a.priorityLabel : ""
            ] })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { className: "work-acts", children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                disabled: !s || !(l != null && l.available),
                onClick: () => t.onMarketClaim(a.id, s),
                children: "认领"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onMarketAutoAssign(a.id),
                children: "自动派工"
              }
            )
          ] })
        ] }, a.id))
      ] }) : /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "暂无开放任务",
        /* @__PURE__ */ i.jsx("small", { children: "有待指派任务时会出现在这里。" })
      ] }) })
    ] })
  ] });
}
function KT({ snap: e, bridge: t }) {
  const [n, r] = h.useState(""), [o, s] = h.useState(!1), l = e.inquiry;
  if (!e.live || !l) return null;
  async function a() {
    const c = n.trim();
    if (!(!c || o)) {
      s(!0);
      try {
        await t.onInquiryCreate(c) && r("");
      } finally {
        s(!1);
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginBottom: 12 }, children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: "外部请求" }),
    l.err ? /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
      "外部请求读取失败",
      /* @__PURE__ */ i.jsx("small", { children: l.err })
    ] }) }) : l.configured ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "请求处理",
        /* @__PURE__ */ i.jsx("small", { children: l.summaryLabel })
      ] }) }),
      /* @__PURE__ */ i.jsxs("div", { className: "work-form", children: [
        /* @__PURE__ */ i.jsx(
          "input",
          {
            placeholder: "粘贴外部请求文本（询盘/咨询）",
            "aria-label": "外部请求文本",
            value: n,
            onChange: (c) => r(c.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            disabled: o,
            onClick: () => void a(),
            children: "登记并出草稿"
          }
        )
      ] }),
      l.items.length ? l.items.map((c) => /* @__PURE__ */ i.jsxs("div", { className: "work-row", children: [
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("b", { children: c.contact || "外部请求" }),
          /* @__PURE__ */ i.jsx("small", { children: c.statusLabel + (c.lineLabel ? " · " + c.lineLabel : "") + (c.belowFloor ? " · 破底线标红" : "") })
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "work-acts", children: /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            disabled: c.belowFloor,
            onClick: () => t.onInquiryRequestSend(c.id),
            children: "申请发送审批"
          }
        ) })
      ] }, c.id)) : /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "暂无外部请求",
        /* @__PURE__ */ i.jsx("small", { children: "粘贴文本登记后，草稿与跟进会出现在这里。" })
      ] }) })
    ] }) : /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
      "尚未配置目录",
      /* @__PURE__ */ i.jsx("small", { children: "先为当前空间配置目录与定价，粘贴的请求才能匹配出草稿。" })
    ] }) })
  ] });
}
const gf = {
  pending_assignment: ["pending", "cancelled"],
  pending: ["pending_assignment", "cancelled"],
  running: ["cancelled"],
  reviewing: ["cancelled"],
  failed: [],
  completed: [],
  cancelled: []
}, Vl = ["pending_assignment", "pending", "failed"], Oo = Object.fromEntries(
  fh.filter(([e]) => e)
);
function XT({
  employee: e
}) {
  const { isOver: t, setNodeRef: n } = dh({
    id: "emp:" + e.id,
    data: { kind: "employee", employeeId: e.id }
  });
  return /* @__PURE__ */ i.jsx(
    "span",
    {
      ref: n,
      className: "dnd-drop dnd-emp" + (t ? " is-over" : ""),
      "data-dnd-employee": e.id,
      children: e.name
    }
  );
}
function YT({
  task: e,
  snap: t,
  pending: n,
  onReassign: r,
  onSetStatus: o
}) {
  const s = (gf[e.status] || []).length > 0 || Vl.includes(e.status), { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = nj({
    id: "task:" + e.id,
    data: { kind: "task", taskId: e.id },
    disabled: !s || n
  }), f = gf[e.status] || [];
  return /* @__PURE__ */ i.jsxs(
    "div",
    {
      ref: c,
      className: "dnd-card" + (u ? " is-dragging" : ""),
      "data-dnd-task": e.id,
      children: [
        /* @__PURE__ */ i.jsxs("div", { className: "dnd-card-head", children: [
          /* @__PURE__ */ i.jsx("b", { children: e.title }),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              className: "dnd-handle",
              disabled: !s || n,
              "aria-label": "拖动任务「" + e.title + "」改派或改状态",
              title: s ? "拖到员工改派，拖到状态列改状态" : "这个状态不能拖动改动",
              ...l,
              ...a,
              children: "⠿"
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          e.assigneeName || "未指派",
          e.priorityLabel ? " · " + e.priorityLabel : "",
          e.createdAt ? " · " + e.createdAt : "",
          n ? " · 保存中…" : ""
        ] }),
        (Vl.includes(e.status) || f.length > 0) && /* @__PURE__ */ i.jsxs("div", { className: "dnd-card-acts", children: [
          Vl.includes(e.status) && t.employees.length > 0 && /* @__PURE__ */ i.jsxs(
            ee,
            {
              searchable: !0,
              "aria-label": "改派任务「" + e.title + "」",
              value: "",
              disabled: n,
              onValueChange: (d) => {
                d && r(e, d);
              },
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "改派给…" }),
                t.employees.filter((d) => d.id !== e.assigneeId).map((d) => /* @__PURE__ */ i.jsx("option", { value: d.id, children: d.name }, d.id))
              ]
            }
          ),
          f.length > 0 && /* @__PURE__ */ i.jsxs(
            ee,
            {
              "aria-label": "改任务「" + e.title + "」状态",
              value: "",
              disabled: n,
              onValueChange: (d) => {
                d && o(e, d);
              },
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "改状态…" }),
                f.map((d) => /* @__PURE__ */ i.jsx("option", { value: d, children: Oo[d] }, d))
              ]
            }
          )
        ] })
      ]
    }
  );
}
function qT({
  status: e,
  tasks: t,
  snap: n,
  pendingIds: r,
  onReassign: o,
  onSetStatus: s
}) {
  const l = ["pending_assignment", "pending", "cancelled"].includes(e), { isOver: a, setNodeRef: c } = dh({
    id: "col:" + e,
    data: { kind: "column", status: e }
  });
  return /* @__PURE__ */ i.jsxs(
    "section",
    {
      ref: c,
      className: "dnd-col" + (a ? " is-over" : "") + (l ? "" : " is-system"),
      "data-dnd-column": e,
      "aria-label": Oo[e] + "列",
      children: [
        /* @__PURE__ */ i.jsxs("div", { className: "dnd-col-head", children: [
          /* @__PURE__ */ i.jsx("b", { children: Oo[e] }),
          /* @__PURE__ */ i.jsx("span", { children: t.length })
        ] }),
        !l && /* @__PURE__ */ i.jsx("p", { className: "dnd-col-note", children: "系统状态，不能拖入" }),
        t.map((u) => /* @__PURE__ */ i.jsx(
          YT,
          {
            task: u,
            snap: n,
            pending: r.has(u.id),
            onReassign: o,
            onSetStatus: s
          },
          u.id
        )),
        !t.length && /* @__PURE__ */ i.jsx("p", { className: "dnd-col-note", children: "暂无" })
      ]
    }
  );
}
function QT({ snap: e, bridge: t }) {
  const n = oj(), [r, o] = h.useState({}), [s, l] = h.useState(/* @__PURE__ */ new Set()), [a, c] = h.useState(""), [u, f] = h.useState(""), d = e.tasks.map((y) => {
    const b = r[y.id];
    return b ? {
      ...y,
      status: b.status ?? y.status,
      statusLabel: Oo[b.status ?? y.status] ?? y.statusLabel,
      assigneeId: b.assigneeId ?? y.assigneeId,
      assigneeName: b.assigneeName ?? y.assigneeName
    } : y;
  }), m = (y) => {
    var b, C;
    return y.startsWith("task:") ? "任务「" + (((b = d.find((E) => E.id === y.slice(5))) == null ? void 0 : b.title) ?? "") + "」" : y.startsWith("emp:") ? "员工" + (((C = e.employees.find((E) => E.id === y.slice(4))) == null ? void 0 : C.name) ?? "") : y.startsWith("col:") ? (Oo[y.slice(4)] ?? "") + "列" : y;
  };
  async function p(y, b, C) {
    c(""), o((k) => ({ ...k, [y.id]: b })), l((k) => new Set(k).add(y.id));
    let E = !1;
    try {
      E = await C();
    } catch {
      E = !1;
    }
    l((k) => {
      const S = new Set(k);
      return S.delete(y.id), S;
    }), E || (o((k) => {
      const S = { ...k };
      return delete S[y.id], S;
    }), c("保存失败，任务「" + y.title + "」已回到原处。"));
  }
  function x(y, b) {
    const C = e.employees.find((E) => E.id === b);
    if (C) {
      if (!Vl.includes(y.status)) {
        c("任务「" + y.title + "」正在执行或已结束，不能改派。");
        return;
      }
      b !== y.assigneeId && p(
        y,
        { assigneeId: C.id, assigneeName: C.name },
        () => t.onReassign(y.id, C.id)
      );
    }
  }
  function w(y, b) {
    if (b !== y.status) {
      if (!(gf[y.status] || []).includes(b)) {
        c(
          "「" + (Oo[b] ?? b) + "」由执行和验证决定，不能拖动改成这个状态。"
        );
        return;
      }
      if (b === "pending" && !y.assigneeId && !y.assigneeName) {
        c("任务「" + y.title + "」还没有负责人，先拖到员工改派。");
        return;
      }
      p(y, { status: b }, () => t.onSetStatus(y.id, b));
    }
  }
  function j(y) {
    f(String(y.active.id)), c("");
  }
  function v(y) {
    var S;
    f("");
    const b = String(((S = y.active.data.current) == null ? void 0 : S.taskId) ?? ""), C = d.find((M) => M.id === b), E = y.over;
    if (!C || !E) return;
    const k = E.data.current || {};
    k.kind === "employee" ? x(C, String(k.employeeId)) : k.kind === "column" && w(C, String(k.status));
  }
  const g = d.find((y) => "task:" + y.id === u);
  return /* @__PURE__ */ i.jsxs(
    tj,
    {
      sensors: n,
      collisionDetection: lj,
      onDragStart: j,
      onDragEnd: v,
      onDragCancel: () => f(""),
      accessibility: {
        announcements: ij(m),
        screenReaderInstructions: { draggable: sj }
      },
      children: [
        /* @__PURE__ */ i.jsxs("p", { className: "sub dnd-hint", children: [
          "把任务卡拖到员工身上改派，拖到状态列改状态； 执行中、复核中、已完成、失败由系统和验证决定，不能拖入。",
          !e.live && "演示模式：拖动只改本机演示数据。"
        ] }),
        e.employees.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖到员工改派", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "改派给：" }),
          e.employees.map((y) => /* @__PURE__ */ i.jsx(XT, { employee: y }, y.id))
        ] }),
        a && /* @__PURE__ */ i.jsx("p", { className: "dnd-error", role: "alert", children: a }),
        /* @__PURE__ */ i.jsx("div", { className: "dnd-cols", children: fh.filter(([y]) => y).map(([y]) => /* @__PURE__ */ i.jsx(
          qT,
          {
            status: y,
            tasks: d.filter((b) => b.status === y),
            snap: e,
            pendingIds: s,
            onReassign: x,
            onSetStatus: w
          },
          y
        )) }),
        /* @__PURE__ */ i.jsx(rj, { children: g ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: g.title }) }) : null })
      ]
    }
  );
}
let Xg = !1;
function ZT({ snap: e, bridge: t }) {
  const [n, r] = h.useState(Xg);
  function o(s) {
    Xg = s, r(s), s && e.statusFilter && t.onFilter("", e.sort);
  }
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx(WT, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(GT, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(KT, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务视图", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          "aria-pressed": !n,
          onClick: () => o(!1),
          children: "列表"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          "aria-pressed": n,
          onClick: () => o(!0),
          children: "看板（拖拽排任务）"
        }
      )
    ] }),
    n ? /* @__PURE__ */ i.jsx(QT, { snap: e, bridge: t }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(UT, { snap: e, bridge: t }),
      e.tasks.length ? /* @__PURE__ */ i.jsx("div", { className: "card", children: /* @__PURE__ */ i.jsx(
        th,
        {
          ariaLabel: "任务表",
          data: e.tasks,
          getRowId: (s) => s.id,
          filterPlaceholder: "筛选任务…",
          emptyText: e.statusFilter ? "暂无此状态的任务" : "暂无任务",
          selectable: (s) => e.live ? Cj.includes(s.status) : s.status !== "completed",
          bulkActions: e.live ? [{ label: "批量取消", onRun: t.onBatchCancel }] : [{ label: "批量标记完成", onRun: t.onBatchDemoDone }],
          columns: JT(e, t)
        }
      ) }) : /* @__PURE__ */ i.jsx(
        be,
        {
          variant: "page",
          title: e.statusFilter ? "暂无此状态的任务" : "暂无任务"
        }
      )
    ] }),
    e.detail && /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsx("div", { className: "k", children: "任务详情" }),
      /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsx("b", { children: e.detail.title }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          e.detail.statusLabel,
          e.detail.error ? " · " + e.detail.error : ""
        ] })
      ] }) }),
      e.detail.steps.map((s, l) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        s.name,
        /* @__PURE__ */ i.jsx("small", { children: s.statusLabel })
      ] }) }, "s" + l)),
      (e.detail.reviews || []).map((s, l) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "审查辩论 · ",
        s.verdictLabel,
        /* @__PURE__ */ i.jsx("small", { children: /* @__PURE__ */ i.jsx(HN, { text: s.summary }) })
      ] }) }, "v" + l)),
      e.detail.runs.map((s, l) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "执行记录",
        /* @__PURE__ */ i.jsxs("small", { children: [
          s.status,
          s.error ? " · " + s.error : ""
        ] })
      ] }) }, "r" + l))
    ] }),
    e.live && (e.recoveryRuns.length || e.recoveryErr) ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsx("div", { className: "k", children: "流程运行恢复" }),
      e.recoveryErr ? /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        "恢复状态读取失败",
        /* @__PURE__ */ i.jsx("small", { children: e.recoveryErr })
      ] }) }) : e.recoveryRuns.map((s) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsx("b", { children: s.name }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          s.statusLabel,
          " · ",
          /* @__PURE__ */ i.jsx("span", { "data-recovery-state": s.recoveryState, children: s.recoveryLabel })
        ] })
      ] }) }, s.id))
    ] }) : null
  ] });
}
function JT(e, t) {
  return [
    { accessorKey: "title", header: "任务" },
    { accessorKey: "statusLabel", header: "状态" },
    {
      accessorKey: "priorityLabel",
      header: "优先级",
      cell: ({ getValue: n }) => n() || "—"
    },
    {
      accessorKey: "assigneeName",
      header: "员工",
      cell: ({ getValue: n }) => n() || "—"
    },
    {
      accessorKey: "createdAt",
      header: "创建时间",
      cell: ({ getValue: n }) => n() || "—"
    },
    {
      id: "acts",
      header: "操作",
      enableSorting: !1,
      enableGlobalFilter: !1,
      cell: ({ row: n }) => {
        const r = n.original;
        return /* @__PURE__ */ i.jsx("div", { className: "work-acts", children: e.live ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onDetail(r.id), children: "详情" }),
          r.status === "failed" && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onRetry(r.id), children: "重试" }),
          Cj.includes(r.status) && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onCancel(r.id), children: e.confirmCancelId === r.id ? "确认取消" : "取消" })
        ] }) : /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onDemoDone(r.id), children: r.status === "completed" ? "已完成" : "标记完成" }) });
      }
    }
  ];
}
const Pu = /* @__PURE__ */ new Map();
function jD(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = Pu.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    Pu.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = An(r), o._jcEl = r, Pu.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(ZT, { snap: t, bridge: n })), !0;
}
const Yg = {
  supported: "有来源支持",
  conflict: "来源冲突",
  not_found: "查不到",
  unverified: "未核实"
}, eD = {
  primary: "一手来源",
  authoritative: "权威来源",
  secondary: "二手来源",
  community: "社区来源",
  unknown: "可信度未分档"
}, tD = {
  supports: "支持",
  contradicts: "反驳",
  neutral: "相关"
};
function vf(e) {
  if (!e) return "";
  const t = Date.parse(e);
  return Number.isNaN(t) ? e : new Date(t).toLocaleString("zh-CN", { hour12: !1 });
}
function ml({ source: e, bridge: t }) {
  const [n, r] = q.useState(!1), o = vf(e.fetchedAt), s = vf(e.publishedAt);
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-ev-src", "data-stance": e.stance, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "jc-ev-src-head", children: [
      /* @__PURE__ */ i.jsx("span", { className: "jc-ev-badge jc-ev-tier-" + e.trustTier, children: eD[e.trustTier] }),
      /* @__PURE__ */ i.jsx("span", { className: "jc-ev-badge jc-ev-stance", children: tD[e.stance] }),
      e.kind === "file" ? /* @__PURE__ */ i.jsx("span", { className: "jc-ev-badge", children: "文件版本" }) : e.kind === "screenshot" ? /* @__PURE__ */ i.jsx("span", { className: "jc-ev-badge", children: "截图引用" }) : null
    ] }),
    e.url ? /* @__PURE__ */ i.jsx(
      "a",
      {
        className: "jc-ev-src-title",
        href: e.url,
        target: "_blank",
        rel: "noopener noreferrer",
        onClick: (l) => {
          l.preventDefault(), t.onOpenSource(e);
        },
        children: e.title || e.url
      }
    ) : /* @__PURE__ */ i.jsx("span", { className: "jc-ev-src-title", children: e.title || "未命名来源" }),
    /* @__PURE__ */ i.jsxs("div", { className: "jc-ev-src-meta", children: [
      e.publisher ? /* @__PURE__ */ i.jsx("span", { children: e.publisher }) : null,
      s ? /* @__PURE__ */ i.jsxs("span", { children: [
        "发布 ",
        s
      ] }) : null,
      o ? /* @__PURE__ */ i.jsxs("span", { children: [
        "抓取 ",
        o
      ] }) : null,
      e.filePath ? /* @__PURE__ */ i.jsx("span", { children: e.filePath }) : null,
      e.fileVersion ? /* @__PURE__ */ i.jsxs("span", { children: [
        "版本 ",
        e.fileVersion
      ] }) : null,
      e.sha256 ? /* @__PURE__ */ i.jsxs("span", { title: e.sha256, children: [
        "sha256 ",
        e.sha256.slice(0, 12),
        "…"
      ] }) : null
    ] }),
    e.excerpt ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("blockquote", { className: n ? "jc-ev-excerpt open" : "jc-ev-excerpt", children: e.excerpt }),
      e.excerpt.length > 120 ? /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "jc-ev-more",
          "aria-expanded": n,
          onClick: () => r(!n),
          children: n ? "收起摘录" : "展开原文摘录"
        }
      ) : null
    ] }) : /* @__PURE__ */ i.jsx("p", { className: "jc-ev-noexcerpt", children: "后端未保存原文摘录，点标题打开原文核对。" }),
    e.kind !== "web" && (e.filePath || e.screenshotUrl) ? /* @__PURE__ */ i.jsx(
      "button",
      {
        type: "button",
        className: "jc-ev-more",
        onClick: () => t.onViewFile(e),
        children: e.kind === "screenshot" ? "查看截图引用" : "查看文件版本"
      }
    ) : null
  ] });
}
function nD({ claim: e, bridge: t }) {
  const n = e.sources.filter((l) => l.stance === "supports"), r = e.sources.filter((l) => l.stance === "contradicts"), o = e.sources.filter((l) => l.stance === "neutral"), s = e.status === "conflict" || n.length > 0 && r.length > 0;
  return /* @__PURE__ */ i.jsxs("article", { className: "jc-ev-claim", "data-status": e.status, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "jc-ev-claim-head", children: [
      /* @__PURE__ */ i.jsx("span", { className: "jc-ev-badge jc-ev-status-" + e.status, children: s && e.status !== "conflict" ? Yg.conflict : Yg[e.status] }),
      /* @__PURE__ */ i.jsxs("span", { className: "jc-ev-count", children: [
        e.sources.length,
        " 个来源"
      ] })
    ] }),
    /* @__PURE__ */ i.jsx("p", { className: "jc-ev-claim-text", children: e.text }),
    e.status === "not_found" ? /* @__PURE__ */ i.jsxs("p", { className: "jc-ev-notfound", role: "status", children: [
      "查不到可靠来源",
      e.notFoundReason ? "：" + e.notFoundReason : "，这条结论没有来源支撑，不要当已核实使用。"
    ] }) : null,
    s ? /* @__PURE__ */ i.jsxs("div", { className: "jc-ev-compare", children: [
      /* @__PURE__ */ i.jsxs("section", { "aria-label": "支持的来源", children: [
        /* @__PURE__ */ i.jsxs("h5", { children: [
          "支持（",
          n.length,
          "）"
        ] }),
        n.map((l) => /* @__PURE__ */ i.jsx(ml, { source: l, bridge: t }, l.id)),
        n.length ? null : /* @__PURE__ */ i.jsx("p", { className: "jc-ev-empty", children: "无" })
      ] }),
      /* @__PURE__ */ i.jsxs("section", { "aria-label": "反驳的来源", children: [
        /* @__PURE__ */ i.jsxs("h5", { children: [
          "反驳（",
          r.length,
          "）"
        ] }),
        r.map((l) => /* @__PURE__ */ i.jsx(ml, { source: l, bridge: t }, l.id)),
        r.length ? null : /* @__PURE__ */ i.jsx("p", { className: "jc-ev-empty", children: "无" })
      ] })
    ] }) : e.sources.map((l) => /* @__PURE__ */ i.jsx(ml, { source: l, bridge: t }, l.id)),
    s && o.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs("h5", { className: "jc-ev-neutral-h", children: [
        "相关来源（",
        o.length,
        "）"
      ] }),
      o.map((l) => /* @__PURE__ */ i.jsx(ml, { source: l, bridge: t }, l.id))
    ] }) : null,
    e.status !== "not_found" && !e.sources.length ? /* @__PURE__ */ i.jsx("p", { className: "jc-ev-notfound", role: "status", children: "这条结论还没有挂来源，按未核实看待。" }) : null
  ] });
}
function rD({ snap: e, bridge: t }) {
  const n = vf(e.checkedAt);
  return /* @__PURE__ */ i.jsxs("section", { className: "bc-sec jc-ev", "aria-label": "结论证据", children: [
    /* @__PURE__ */ i.jsxs("h4", { children: [
      "结论证据",
      /* @__PURE__ */ i.jsxs("span", { className: "bc-tag", children: [
        e.question || e.taskTitle || "当前任务",
        n ? " · 核查于 " + n : ""
      ] })
    ] }),
    e.live ? e.loading ? /* @__PURE__ */ i.jsx(vn, { label: "正在读取结论证据…", rows: 3 }) : e.noSpace ? /* @__PURE__ */ i.jsx(
      be,
      {
        title: "未选择 Space",
        text: "证据账本按 Space 隔离，先选择当前 Space 再看结论证据；未选时不发请求、不显示假证据。",
        actionLabel: "重新检查",
        onAction: t.onRefresh
      }
    ) : e.notWired ? /* @__PURE__ */ i.jsx(
      be,
      {
        title: "证据链未接通或无权读取",
        text: "后端没有证据账本接口，或当前 Space 不是成员无权读取（404）。这不是查不到，结论先按未核实看待。",
        actionLabel: "重新检查",
        onAction: t.onRefresh
      }
    ) : e.error ? /* @__PURE__ */ i.jsx(
      On,
      {
        title: "证据读取失败",
        text: e.error,
        onRetry: t.onRefresh
      }
    ) : e.claims.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      e.claims.map((r) => /* @__PURE__ */ i.jsx(nD, { claim: r, bridge: t }, r.id)),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "jc-ev-more",
          onClick: t.onRefresh,
          children: "刷新证据"
        }
      )
    ] }) : /* @__PURE__ */ i.jsx(
      be,
      {
        title: "查不到证据记录",
        text: e.notFoundReason || "这个任务还没有结论证据：可能还没做深度研究，或研究没找到可靠来源。没有来源的结论不要当已核实使用。",
        actionLabel: "刷新",
        onAction: t.onRefresh
      }
    ) : /* @__PURE__ */ i.jsx(
      be,
      {
        title: "未连接后端",
        text: "连接后端后，这里显示每条结论的来源链接、原文摘录与可信分档；现在不显示假证据。"
      }
    )
  ] });
}
const _u = /* @__PURE__ */ new Map();
function bD(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = _u.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    _u.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = An(r), o._jcEl = r, _u.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(rD, { snap: t, bridge: n })), !0;
}
export {
  wD as mountApprovalTierIsland,
  gD as mountAppsError,
  mD as mountAppsIsland,
  vD as mountAppsModal,
  xD as mountConnectIsland,
  fD as mountOrgStageIsland,
  dD as mountProfileIsland,
  uD as mountSettingsIsland,
  pD as mountSkillsIsland,
  hD as mountSkillsModal,
  yD as mountUsageIsland,
  bD as renderEvidenceIsland,
  SD as renderFilesIsland,
  jD as renderTaskIsland
};
