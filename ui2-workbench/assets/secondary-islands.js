var hh = (e) => {
  throw TypeError(e);
};
var mh = (e, t, n) => t.has(e) || hh("Cannot " + n);
var Ue = (e, t, n) => (mh(e, t, "read from private field"), n ? n.call(e) : t.get(e)), gh = (e, t, n) => t.has(e) ? hh("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(e) : t.set(e, n), vc = (e, t, n, r) => (mh(e, t, "write to private field"), r ? r.call(e, n) : t.set(e, n), n);
function Rj(e, t) {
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
function Gg(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Kg = { exports: {} }, Na = {}, Xg = { exports: {} }, oe = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var xs = Symbol.for("react.element"), Nj = Symbol.for("react.portal"), Pj = Symbol.for("react.fragment"), _j = Symbol.for("react.strict_mode"), Ij = Symbol.for("react.profiler"), Dj = Symbol.for("react.provider"), Tj = Symbol.for("react.context"), Mj = Symbol.for("react.forward_ref"), Fj = Symbol.for("react.suspense"), Aj = Symbol.for("react.memo"), Oj = Symbol.for("react.lazy"), vh = Symbol.iterator;
function Lj(e) {
  return e === null || typeof e != "object" ? null : (e = vh && e[vh] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Yg = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, qg = Object.assign, Qg = {};
function qo(e, t, n) {
  this.props = e, this.context = t, this.refs = Qg, this.updater = n || Yg;
}
qo.prototype.isReactComponent = {};
qo.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
qo.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function Zg() {
}
Zg.prototype = qo.prototype;
function mf(e, t, n) {
  this.props = e, this.context = t, this.refs = Qg, this.updater = n || Yg;
}
var gf = mf.prototype = new Zg();
gf.constructor = mf;
qg(gf, qo.prototype);
gf.isPureReactComponent = !0;
var yh = Array.isArray, Jg = Object.prototype.hasOwnProperty, vf = { current: null }, ev = { key: !0, ref: !0, __self: !0, __source: !0 };
function tv(e, t, n) {
  var r, o = {}, s = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (s = "" + t.key), t) Jg.call(t, r) && !ev.hasOwnProperty(r) && (o[r] = t[r]);
  var a = arguments.length - 2;
  if (a === 1) o.children = n;
  else if (1 < a) {
    for (var c = Array(a), u = 0; u < a; u++) c[u] = arguments[u + 2];
    o.children = c;
  }
  if (e && e.defaultProps) for (r in a = e.defaultProps, a) o[r] === void 0 && (o[r] = a[r]);
  return { $$typeof: xs, type: e, key: s, ref: l, props: o, _owner: vf.current };
}
function zj(e, t) {
  return { $$typeof: xs, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function yf(e) {
  return typeof e == "object" && e !== null && e.$$typeof === xs;
}
function $j(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var xh = /\/+/g;
function yc(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? $j("" + e.key) : t.toString(36);
}
function ml(e, t, n, r, o) {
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
        case xs:
        case Nj:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + yc(l, 0) : r, yh(o) ? (n = "", e != null && (n = e.replace(xh, "$&/") + "/"), ml(o, t, n, "", function(u) {
    return u;
  })) : o != null && (yf(o) && (o = zj(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(xh, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", yh(e)) for (var a = 0; a < e.length; a++) {
    s = e[a];
    var c = r + yc(s, a);
    l += ml(s, t, n, c, o);
  }
  else if (c = Lj(e), typeof c == "function") for (e = c.call(e), a = 0; !(s = e.next()).done; ) s = s.value, c = r + yc(s, a++), l += ml(s, t, n, c, o);
  else if (s === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return l;
}
function Fs(e, t, n) {
  if (e == null) return e;
  var r = [], o = 0;
  return ml(e, r, "", "", function(s) {
    return t.call(n, s, o++);
  }), r;
}
function Vj(e) {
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
var ot = { current: null }, gl = { transition: null }, Bj = { ReactCurrentDispatcher: ot, ReactCurrentBatchConfig: gl, ReactCurrentOwner: vf };
function nv() {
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
  if (!yf(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
oe.Component = qo;
oe.Fragment = Pj;
oe.Profiler = Ij;
oe.PureComponent = mf;
oe.StrictMode = _j;
oe.Suspense = Fj;
oe.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Bj;
oe.act = nv;
oe.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = qg({}, e.props), o = e.key, s = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (s = t.ref, l = vf.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var a = e.type.defaultProps;
    for (c in t) Jg.call(t, c) && !ev.hasOwnProperty(c) && (r[c] = t[c] === void 0 && a !== void 0 ? a[c] : t[c]);
  }
  var c = arguments.length - 2;
  if (c === 1) r.children = n;
  else if (1 < c) {
    a = Array(c);
    for (var u = 0; u < c; u++) a[u] = arguments[u + 2];
    r.children = a;
  }
  return { $$typeof: xs, type: e.type, key: o, ref: s, props: r, _owner: l };
};
oe.createContext = function(e) {
  return e = { $$typeof: Tj, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: Dj, _context: e }, e.Consumer = e;
};
oe.createElement = tv;
oe.createFactory = function(e) {
  var t = tv.bind(null, e);
  return t.type = e, t;
};
oe.createRef = function() {
  return { current: null };
};
oe.forwardRef = function(e) {
  return { $$typeof: Mj, render: e };
};
oe.isValidElement = yf;
oe.lazy = function(e) {
  return { $$typeof: Oj, _payload: { _status: -1, _result: e }, _init: Vj };
};
oe.memo = function(e, t) {
  return { $$typeof: Aj, type: e, compare: t === void 0 ? null : t };
};
oe.startTransition = function(e) {
  var t = gl.transition;
  gl.transition = {};
  try {
    e();
  } finally {
    gl.transition = t;
  }
};
oe.unstable_act = nv;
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
Xg.exports = oe;
var m = Xg.exports;
const q = /* @__PURE__ */ Gg(m), hn = /* @__PURE__ */ Rj({
  __proto__: null,
  default: q
}, [m]);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Hj = m, Uj = Symbol.for("react.element"), Wj = Symbol.for("react.fragment"), Gj = Object.prototype.hasOwnProperty, Kj = Hj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Xj = { key: !0, ref: !0, __self: !0, __source: !0 };
function rv(e, t, n) {
  var r, o = {}, s = null, l = null;
  n !== void 0 && (s = "" + n), t.key !== void 0 && (s = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) Gj.call(t, r) && !Xj.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: Uj, type: e, key: s, ref: l, props: o, _owner: Kj.current };
}
Na.Fragment = Wj;
Na.jsx = rv;
Na.jsxs = rv;
Kg.exports = Na;
var i = Kg.exports, ov = { exports: {} }, bt = {}, iv = { exports: {} }, sv = {};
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
  function t(D, A) {
    var I = D.length;
    D.push(A);
    e: for (; 0 < I; ) {
      var $ = I - 1 >>> 1, F = D[$];
      if (0 < o(F, A)) D[$] = A, D[I] = F, I = $;
      else break e;
    }
  }
  function n(D) {
    return D.length === 0 ? null : D[0];
  }
  function r(D) {
    if (D.length === 0) return null;
    var A = D[0], I = D.pop();
    if (I !== A) {
      D[0] = I;
      e: for (var $ = 0, F = D.length, V = F >>> 1; $ < V; ) {
        var W = 2 * ($ + 1) - 1, H = D[W], U = W + 1, Y = D[U];
        if (0 > o(H, I)) U < F && 0 > o(Y, H) ? (D[$] = Y, D[U] = I, $ = U) : (D[$] = H, D[W] = I, $ = W);
        else if (U < F && 0 > o(Y, I)) D[$] = Y, D[U] = I, $ = U;
        else break e;
      }
    }
    return A;
  }
  function o(D, A) {
    var I = D.sortIndex - A.sortIndex;
    return I !== 0 ? I : D.id - A.id;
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
  var c = [], u = [], f = 1, d = null, h = 3, p = !1, v = !1, S = !1, j = typeof setTimeout == "function" ? setTimeout : null, g = typeof clearTimeout == "function" ? clearTimeout : null, y = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function x(D) {
    for (var A = n(u); A !== null; ) {
      if (A.callback === null) r(u);
      else if (A.startTime <= D) r(u), A.sortIndex = A.expirationTime, t(c, A);
      else break;
      A = n(u);
    }
  }
  function C(D) {
    if (S = !1, x(D), !v) if (n(c) !== null) v = !0, L(b);
    else {
      var A = n(u);
      A !== null && O(C, A.startTime - D);
    }
  }
  function b(D, A) {
    v = !1, S && (S = !1, g(w), w = -1), p = !0;
    var I = h;
    try {
      for (x(A), d = n(c); d !== null && (!(d.expirationTime > A) || D && !T()); ) {
        var $ = d.callback;
        if (typeof $ == "function") {
          d.callback = null, h = d.priorityLevel;
          var F = $(d.expirationTime <= A);
          A = e.unstable_now(), typeof F == "function" ? d.callback = F : d === n(c) && r(c), x(A);
        } else r(c);
        d = n(c);
      }
      if (d !== null) var V = !0;
      else {
        var W = n(u);
        W !== null && O(C, W.startTime - A), V = !1;
      }
      return V;
    } finally {
      d = null, h = I, p = !1;
    }
  }
  var E = !1, k = null, w = -1, M = 5, N = -1;
  function T() {
    return !(e.unstable_now() - N < M);
  }
  function z() {
    if (k !== null) {
      var D = e.unstable_now();
      N = D;
      var A = !0;
      try {
        A = k(!0, D);
      } finally {
        A ? P() : (E = !1, k = null);
      }
    } else E = !1;
  }
  var P;
  if (typeof y == "function") P = function() {
    y(z);
  };
  else if (typeof MessageChannel < "u") {
    var R = new MessageChannel(), _ = R.port2;
    R.port1.onmessage = z, P = function() {
      _.postMessage(null);
    };
  } else P = function() {
    j(z, 0);
  };
  function L(D) {
    k = D, E || (E = !0, P());
  }
  function O(D, A) {
    w = j(function() {
      D(e.unstable_now());
    }, A);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(D) {
    D.callback = null;
  }, e.unstable_continueExecution = function() {
    v || p || (v = !0, L(b));
  }, e.unstable_forceFrameRate = function(D) {
    0 > D || 125 < D ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : M = 0 < D ? Math.floor(1e3 / D) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return h;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(c);
  }, e.unstable_next = function(D) {
    switch (h) {
      case 1:
      case 2:
      case 3:
        var A = 3;
        break;
      default:
        A = h;
    }
    var I = h;
    h = A;
    try {
      return D();
    } finally {
      h = I;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(D, A) {
    switch (D) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        D = 3;
    }
    var I = h;
    h = D;
    try {
      return A();
    } finally {
      h = I;
    }
  }, e.unstable_scheduleCallback = function(D, A, I) {
    var $ = e.unstable_now();
    switch (typeof I == "object" && I !== null ? (I = I.delay, I = typeof I == "number" && 0 < I ? $ + I : $) : I = $, D) {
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
    return F = I + F, D = { id: f++, callback: A, priorityLevel: D, startTime: I, expirationTime: F, sortIndex: -1 }, I > $ ? (D.sortIndex = I, t(u, D), n(c) === null && D === n(u) && (S ? (g(w), w = -1) : S = !0, O(C, I - $))) : (D.sortIndex = F, t(c, D), v || p || (v = !0, L(b))), D;
  }, e.unstable_shouldYield = T, e.unstable_wrapCallback = function(D) {
    var A = h;
    return function() {
      var I = h;
      h = A;
      try {
        return D.apply(this, arguments);
      } finally {
        h = I;
      }
    };
  };
})(sv);
iv.exports = sv;
var Yj = iv.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var qj = m, jt = Yj;
function B(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var lv = /* @__PURE__ */ new Set(), Gi = {};
function Yr(e, t) {
  Lo(e, t), Lo(e + "Capture", t);
}
function Lo(e, t) {
  for (Gi[e] = t, e = 0; e < t.length; e++) lv.add(t[e]);
}
var kn = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Pu = Object.prototype.hasOwnProperty, Qj = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, wh = {}, Sh = {};
function Zj(e) {
  return Pu.call(Sh, e) ? !0 : Pu.call(wh, e) ? !1 : Qj.test(e) ? Sh[e] = !0 : (wh[e] = !0, !1);
}
function Jj(e, t, n, r) {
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
function e0(e, t, n, r) {
  if (t === null || typeof t > "u" || Jj(e, t, n, r)) return !0;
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
var xf = /[\-:]([a-z])/g;
function wf(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    xf,
    wf
  );
  Ke[t] = new it(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(xf, wf);
  Ke[t] = new it(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(xf, wf);
  Ke[t] = new it(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Ke[e] = new it(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Ke.xlinkHref = new it("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Ke[e] = new it(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function Sf(e, t, n, r) {
  var o = Ke.hasOwnProperty(t) ? Ke[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (e0(t, n, o, r) && (n = null), r || o === null ? Zj(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Tn = qj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, As = Symbol.for("react.element"), vo = Symbol.for("react.portal"), yo = Symbol.for("react.fragment"), jf = Symbol.for("react.strict_mode"), _u = Symbol.for("react.profiler"), av = Symbol.for("react.provider"), cv = Symbol.for("react.context"), Cf = Symbol.for("react.forward_ref"), Iu = Symbol.for("react.suspense"), Du = Symbol.for("react.suspense_list"), bf = Symbol.for("react.memo"), Un = Symbol.for("react.lazy"), uv = Symbol.for("react.offscreen"), jh = Symbol.iterator;
function ci(e) {
  return e === null || typeof e != "object" ? null : (e = jh && e[jh] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Re = Object.assign, xc;
function Ni(e) {
  if (xc === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    xc = t && t[1] || "";
  }
  return `
` + xc + e;
}
var wc = !1;
function Sc(e, t) {
  if (!e || wc) return "";
  wc = !0;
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
    wc = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? Ni(e) : "";
}
function t0(e) {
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
      return e = Sc(e.type, !1), e;
    case 11:
      return e = Sc(e.type.render, !1), e;
    case 1:
      return e = Sc(e.type, !0), e;
    default:
      return "";
  }
}
function Tu(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case yo:
      return "Fragment";
    case vo:
      return "Portal";
    case _u:
      return "Profiler";
    case jf:
      return "StrictMode";
    case Iu:
      return "Suspense";
    case Du:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case cv:
      return (e.displayName || "Context") + ".Consumer";
    case av:
      return (e._context.displayName || "Context") + ".Provider";
    case Cf:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case bf:
      return t = e.displayName || null, t !== null ? t : Tu(e.type) || "Memo";
    case Un:
      t = e._payload, e = e._init;
      try {
        return Tu(e(t));
      } catch {
      }
  }
  return null;
}
function n0(e) {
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
      return Tu(t);
    case 8:
      return t === jf ? "StrictMode" : "Mode";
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
function dr(e) {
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
function dv(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function r0(e) {
  var t = dv(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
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
  e._valueTracker || (e._valueTracker = r0(e));
}
function fv(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = dv(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function Vl(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function Mu(e, t) {
  var n = t.checked;
  return Re({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
}
function Ch(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = dr(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function pv(e, t) {
  t = t.checked, t != null && Sf(e, "checked", t, !1);
}
function Fu(e, t) {
  pv(e, t);
  var n = dr(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? Au(e, t.type, n) : t.hasOwnProperty("defaultValue") && Au(e, t.type, dr(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function bh(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function Au(e, t, n) {
  (t !== "number" || Vl(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var Pi = Array.isArray;
function Po(e, t, n, r) {
  if (e = e.options, t) {
    t = {};
    for (var o = 0; o < n.length; o++) t["$" + n[o]] = !0;
    for (n = 0; n < e.length; n++) o = t.hasOwnProperty("$" + e[n].value), e[n].selected !== o && (e[n].selected = o), o && r && (e[n].defaultSelected = !0);
  } else {
    for (n = "" + dr(n), t = null, o = 0; o < e.length; o++) {
      if (e[o].value === n) {
        e[o].selected = !0, r && (e[o].defaultSelected = !0);
        return;
      }
      t !== null || e[o].disabled || (t = e[o]);
    }
    t !== null && (t.selected = !0);
  }
}
function Ou(e, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(B(91));
  return Re({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function kh(e, t) {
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
  e._wrapperState = { initialValue: dr(n) };
}
function hv(e, t) {
  var n = dr(t.value), r = dr(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function Eh(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function mv(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function Lu(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? mv(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var Ls, gv = function(e) {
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
var Di = {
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
}, o0 = ["Webkit", "ms", "Moz", "O"];
Object.keys(Di).forEach(function(e) {
  o0.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), Di[t] = Di[e];
  });
});
function vv(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Di.hasOwnProperty(e) && Di[e] ? ("" + t).trim() : t + "px";
}
function yv(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = vv(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var i0 = Re({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function zu(e, t) {
  if (t) {
    if (i0[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(B(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(B(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(B(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(B(62));
  }
}
function $u(e, t) {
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
var Vu = null;
function kf(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Bu = null, _o = null, Io = null;
function Rh(e) {
  if (e = js(e)) {
    if (typeof Bu != "function") throw Error(B(280));
    var t = e.stateNode;
    t && (t = Ta(t), Bu(e.stateNode, e.type, t));
  }
}
function xv(e) {
  _o ? Io ? Io.push(e) : Io = [e] : _o = e;
}
function wv() {
  if (_o) {
    var e = _o, t = Io;
    if (Io = _o = null, Rh(e), t) for (e = 0; e < t.length; e++) Rh(t[e]);
  }
}
function Sv(e, t) {
  return e(t);
}
function jv() {
}
var jc = !1;
function Cv(e, t, n) {
  if (jc) return e(t, n);
  jc = !0;
  try {
    return Sv(e, t, n);
  } finally {
    jc = !1, (_o !== null || Io !== null) && (jv(), wv());
  }
}
function Xi(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Ta(n);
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
var Hu = !1;
if (kn) try {
  var ui = {};
  Object.defineProperty(ui, "passive", { get: function() {
    Hu = !0;
  } }), window.addEventListener("test", ui, ui), window.removeEventListener("test", ui, ui);
} catch {
  Hu = !1;
}
function s0(e, t, n, r, o, s, l, a, c) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, u);
  } catch (f) {
    this.onError(f);
  }
}
var Ti = !1, Bl = null, Hl = !1, Uu = null, l0 = { onError: function(e) {
  Ti = !0, Bl = e;
} };
function a0(e, t, n, r, o, s, l, a, c) {
  Ti = !1, Bl = null, s0.apply(l0, arguments);
}
function c0(e, t, n, r, o, s, l, a, c) {
  if (a0.apply(this, arguments), Ti) {
    if (Ti) {
      var u = Bl;
      Ti = !1, Bl = null;
    } else throw Error(B(198));
    Hl || (Hl = !0, Uu = u);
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
function bv(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function Nh(e) {
  if (qr(e) !== e) throw Error(B(188));
}
function u0(e) {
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
        if (s === n) return Nh(o), e;
        if (s === r) return Nh(o), t;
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
function kv(e) {
  return e = u0(e), e !== null ? Ev(e) : null;
}
function Ev(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Ev(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Rv = jt.unstable_scheduleCallback, Ph = jt.unstable_cancelCallback, d0 = jt.unstable_shouldYield, f0 = jt.unstable_requestPaint, _e = jt.unstable_now, p0 = jt.unstable_getCurrentPriorityLevel, Ef = jt.unstable_ImmediatePriority, Nv = jt.unstable_UserBlockingPriority, Ul = jt.unstable_NormalPriority, h0 = jt.unstable_LowPriority, Pv = jt.unstable_IdlePriority, Pa = null, un = null;
function m0(e) {
  if (un && typeof un.onCommitFiberRoot == "function") try {
    un.onCommitFiberRoot(Pa, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var Xt = Math.clz32 ? Math.clz32 : y0, g0 = Math.log, v0 = Math.LN2;
function y0(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (g0(e) / v0 | 0) | 0;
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
function Wl(e, t) {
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
function x0(e, t) {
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
function w0(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, s = e.pendingLanes; 0 < s; ) {
    var l = 31 - Xt(s), a = 1 << l, c = o[l];
    c === -1 ? (!(a & n) || a & r) && (o[l] = x0(a, t)) : c <= t && (e.expiredLanes |= a), s &= ~a;
  }
}
function Wu(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function _v() {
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
function S0(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - Xt(n), s = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~s;
  }
}
function Rf(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - Xt(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var fe = 0;
function Iv(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Dv, Nf, Tv, Mv, Fv, Gu = !1, Vs = [], er = null, tr = null, nr = null, Yi = /* @__PURE__ */ new Map(), qi = /* @__PURE__ */ new Map(), Xn = [], j0 = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function _h(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      er = null;
      break;
    case "dragenter":
    case "dragleave":
      tr = null;
      break;
    case "mouseover":
    case "mouseout":
      nr = null;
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
  return e === null || e.nativeEvent !== s ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: s, targetContainers: [o] }, t !== null && (t = js(t), t !== null && Nf(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function C0(e, t, n, r, o) {
  switch (t) {
    case "focusin":
      return er = di(er, e, t, n, r, o), !0;
    case "dragenter":
      return tr = di(tr, e, t, n, r, o), !0;
    case "mouseover":
      return nr = di(nr, e, t, n, r, o), !0;
    case "pointerover":
      var s = o.pointerId;
      return Yi.set(s, di(Yi.get(s) || null, e, t, n, r, o)), !0;
    case "gotpointercapture":
      return s = o.pointerId, qi.set(s, di(qi.get(s) || null, e, t, n, r, o)), !0;
  }
  return !1;
}
function Av(e) {
  var t = Dr(e.target);
  if (t !== null) {
    var n = qr(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = bv(n), t !== null) {
          e.blockedOn = t, Fv(e.priority, function() {
            Tv(n);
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
function vl(e) {
  if (e.blockedOn !== null) return !1;
  for (var t = e.targetContainers; 0 < t.length; ) {
    var n = Ku(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      Vu = r, n.target.dispatchEvent(r), Vu = null;
    } else return t = js(n), t !== null && Nf(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function Ih(e, t, n) {
  vl(e) && n.delete(t);
}
function b0() {
  Gu = !1, er !== null && vl(er) && (er = null), tr !== null && vl(tr) && (tr = null), nr !== null && vl(nr) && (nr = null), Yi.forEach(Ih), qi.forEach(Ih);
}
function fi(e, t) {
  e.blockedOn === t && (e.blockedOn = null, Gu || (Gu = !0, jt.unstable_scheduleCallback(jt.unstable_NormalPriority, b0)));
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
  for (er !== null && fi(er, e), tr !== null && fi(tr, e), nr !== null && fi(nr, e), Yi.forEach(t), qi.forEach(t), n = 0; n < Xn.length; n++) r = Xn[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < Xn.length && (n = Xn[0], n.blockedOn === null); ) Av(n), n.blockedOn === null && Xn.shift();
}
var Do = Tn.ReactCurrentBatchConfig, Gl = !0;
function k0(e, t, n, r) {
  var o = fe, s = Do.transition;
  Do.transition = null;
  try {
    fe = 1, Pf(e, t, n, r);
  } finally {
    fe = o, Do.transition = s;
  }
}
function E0(e, t, n, r) {
  var o = fe, s = Do.transition;
  Do.transition = null;
  try {
    fe = 4, Pf(e, t, n, r);
  } finally {
    fe = o, Do.transition = s;
  }
}
function Pf(e, t, n, r) {
  if (Gl) {
    var o = Ku(e, t, n, r);
    if (o === null) Tc(e, t, r, Kl, n), _h(e, r);
    else if (C0(o, e, t, n, r)) r.stopPropagation();
    else if (_h(e, r), t & 4 && -1 < j0.indexOf(e)) {
      for (; o !== null; ) {
        var s = js(o);
        if (s !== null && Dv(s), s = Ku(e, t, n, r), s === null && Tc(e, t, r, Kl, n), s === o) break;
        o = s;
      }
      o !== null && r.stopPropagation();
    } else Tc(e, t, r, null, n);
  }
}
var Kl = null;
function Ku(e, t, n, r) {
  if (Kl = null, e = kf(r), e = Dr(e), e !== null) if (t = qr(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = bv(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Kl = e, null;
}
function Ov(e) {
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
      switch (p0()) {
        case Ef:
          return 1;
        case Nv:
          return 4;
        case Ul:
        case h0:
          return 16;
        case Pv:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var Qn = null, _f = null, yl = null;
function Lv() {
  if (yl) return yl;
  var e, t = _f, n = t.length, r, o = "value" in Qn ? Qn.value : Qn.textContent, s = o.length;
  for (e = 0; e < n && t[e] === o[e]; e++) ;
  var l = n - e;
  for (r = 1; r <= l && t[n - r] === o[s - r]; r++) ;
  return yl = o.slice(e, 1 < r ? 1 - r : void 0);
}
function xl(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function Bs() {
  return !0;
}
function Dh() {
  return !1;
}
function kt(e) {
  function t(n, r, o, s, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = s, this.target = l, this.currentTarget = null;
    for (var a in e) e.hasOwnProperty(a) && (n = e[a], this[a] = n ? n(s) : s[a]);
    return this.isDefaultPrevented = (s.defaultPrevented != null ? s.defaultPrevented : s.returnValue === !1) ? Bs : Dh, this.isPropagationStopped = Dh, this;
  }
  return Re(t.prototype, { preventDefault: function() {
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
}, defaultPrevented: 0, isTrusted: 0 }, If = kt(Qo), Ss = Re({}, Qo, { view: 0, detail: 0 }), R0 = kt(Ss), bc, kc, pi, _a = Re({}, Ss, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: Df, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== pi && (pi && e.type === "mousemove" ? (bc = e.screenX - pi.screenX, kc = e.screenY - pi.screenY) : kc = bc = 0, pi = e), bc);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : kc;
} }), Th = kt(_a), N0 = Re({}, _a, { dataTransfer: 0 }), P0 = kt(N0), _0 = Re({}, Ss, { relatedTarget: 0 }), Ec = kt(_0), I0 = Re({}, Qo, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), D0 = kt(I0), T0 = Re({}, Qo, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), M0 = kt(T0), F0 = Re({}, Qo, { data: 0 }), Mh = kt(F0), A0 = {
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
}, O0 = {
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
}, L0 = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function z0(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = L0[e]) ? !!t[e] : !1;
}
function Df() {
  return z0;
}
var $0 = Re({}, Ss, { key: function(e) {
  if (e.key) {
    var t = A0[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = xl(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? O0[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: Df, charCode: function(e) {
  return e.type === "keypress" ? xl(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? xl(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), V0 = kt($0), B0 = Re({}, _a, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Fh = kt(B0), H0 = Re({}, Ss, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: Df }), U0 = kt(H0), W0 = Re({}, Qo, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), G0 = kt(W0), K0 = Re({}, _a, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), X0 = kt(K0), Y0 = [9, 13, 27, 32], Tf = kn && "CompositionEvent" in window, Mi = null;
kn && "documentMode" in document && (Mi = document.documentMode);
var q0 = kn && "TextEvent" in window && !Mi, zv = kn && (!Tf || Mi && 8 < Mi && 11 >= Mi), Ah = " ", Oh = !1;
function $v(e, t) {
  switch (e) {
    case "keyup":
      return Y0.indexOf(t.keyCode) !== -1;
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
function Vv(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var xo = !1;
function Q0(e, t) {
  switch (e) {
    case "compositionend":
      return Vv(t);
    case "keypress":
      return t.which !== 32 ? null : (Oh = !0, Ah);
    case "textInput":
      return e = t.data, e === Ah && Oh ? null : e;
    default:
      return null;
  }
}
function Z0(e, t) {
  if (xo) return e === "compositionend" || !Tf && $v(e, t) ? (e = Lv(), yl = _f = Qn = null, xo = !1, e) : null;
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
      return zv && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var J0 = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Lh(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!J0[e.type] : t === "textarea";
}
function Bv(e, t, n, r) {
  xv(r), t = Xl(t, "onChange"), 0 < t.length && (n = new If("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var Fi = null, Zi = null;
function eC(e) {
  Jv(e, 0);
}
function Ia(e) {
  var t = jo(e);
  if (fv(t)) return e;
}
function tC(e, t) {
  if (e === "change") return t;
}
var Hv = !1;
if (kn) {
  var Rc;
  if (kn) {
    var Nc = "oninput" in document;
    if (!Nc) {
      var zh = document.createElement("div");
      zh.setAttribute("oninput", "return;"), Nc = typeof zh.oninput == "function";
    }
    Rc = Nc;
  } else Rc = !1;
  Hv = Rc && (!document.documentMode || 9 < document.documentMode);
}
function $h() {
  Fi && (Fi.detachEvent("onpropertychange", Uv), Zi = Fi = null);
}
function Uv(e) {
  if (e.propertyName === "value" && Ia(Zi)) {
    var t = [];
    Bv(t, Zi, e, kf(e)), Cv(eC, t);
  }
}
function nC(e, t, n) {
  e === "focusin" ? ($h(), Fi = t, Zi = n, Fi.attachEvent("onpropertychange", Uv)) : e === "focusout" && $h();
}
function rC(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ia(Zi);
}
function oC(e, t) {
  if (e === "click") return Ia(t);
}
function iC(e, t) {
  if (e === "input" || e === "change") return Ia(t);
}
function sC(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var Qt = typeof Object.is == "function" ? Object.is : sC;
function Ji(e, t) {
  if (Qt(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var o = n[r];
    if (!Pu.call(t, o) || !Qt(e[o], t[o])) return !1;
  }
  return !0;
}
function Vh(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Bh(e, t) {
  var n = Vh(e);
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
    n = Vh(n);
  }
}
function Wv(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Wv(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Gv() {
  for (var e = window, t = Vl(); t instanceof e.HTMLIFrameElement; ) {
    try {
      var n = typeof t.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) e = t.contentWindow;
    else break;
    t = Vl(e.document);
  }
  return t;
}
function Mf(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function lC(e) {
  var t = Gv(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Wv(n.ownerDocument.documentElement, n)) {
    if (r !== null && Mf(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var o = n.textContent.length, s = Math.min(r.start, o);
        r = r.end === void 0 ? s : Math.min(r.end, o), !e.extend && s > r && (o = r, r = s, s = o), o = Bh(n, s);
        var l = Bh(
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
var aC = kn && "documentMode" in document && 11 >= document.documentMode, wo = null, Xu = null, Ai = null, Yu = !1;
function Hh(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  Yu || wo == null || wo !== Vl(r) || (r = wo, "selectionStart" in r && Mf(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Ai && Ji(Ai, r) || (Ai = r, r = Xl(Xu, "onSelect"), 0 < r.length && (t = new If("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = wo)));
}
function Hs(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var So = { animationend: Hs("Animation", "AnimationEnd"), animationiteration: Hs("Animation", "AnimationIteration"), animationstart: Hs("Animation", "AnimationStart"), transitionend: Hs("Transition", "TransitionEnd") }, Pc = {}, Kv = {};
kn && (Kv = document.createElement("div").style, "AnimationEvent" in window || (delete So.animationend.animation, delete So.animationiteration.animation, delete So.animationstart.animation), "TransitionEvent" in window || delete So.transitionend.transition);
function Da(e) {
  if (Pc[e]) return Pc[e];
  if (!So[e]) return e;
  var t = So[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Kv) return Pc[e] = t[n];
  return e;
}
var Xv = Da("animationend"), Yv = Da("animationiteration"), qv = Da("animationstart"), Qv = Da("transitionend"), Zv = /* @__PURE__ */ new Map(), Uh = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function vr(e, t) {
  Zv.set(e, t), Yr(t, [e]);
}
for (var _c = 0; _c < Uh.length; _c++) {
  var Ic = Uh[_c], cC = Ic.toLowerCase(), uC = Ic[0].toUpperCase() + Ic.slice(1);
  vr(cC, "on" + uC);
}
vr(Xv, "onAnimationEnd");
vr(Yv, "onAnimationIteration");
vr(qv, "onAnimationStart");
vr("dblclick", "onDoubleClick");
vr("focusin", "onFocus");
vr("focusout", "onBlur");
vr(Qv, "onTransitionEnd");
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
var Ii = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), dC = new Set("cancel close invalid load scroll toggle".split(" ").concat(Ii));
function Wh(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, c0(r, t, void 0, e), e.currentTarget = null;
}
function Jv(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var s = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var a = r[l], c = a.instance, u = a.currentTarget;
        if (a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Wh(o, a, u), s = c;
      }
      else for (l = 0; l < r.length; l++) {
        if (a = r[l], c = a.instance, u = a.currentTarget, a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Wh(o, a, u), s = c;
      }
    }
  }
  if (Hl) throw e = Uu, Hl = !1, Uu = null, e;
}
function Se(e, t) {
  var n = t[ed];
  n === void 0 && (n = t[ed] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (ey(t, e, 2, !1), n.add(r));
}
function Dc(e, t, n) {
  var r = 0;
  t && (r |= 4), ey(n, e, r, t);
}
var Us = "_reactListening" + Math.random().toString(36).slice(2);
function es(e) {
  if (!e[Us]) {
    e[Us] = !0, lv.forEach(function(n) {
      n !== "selectionchange" && (dC.has(n) || Dc(n, !1, e), Dc(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[Us] || (t[Us] = !0, Dc("selectionchange", !1, t));
  }
}
function ey(e, t, n, r) {
  switch (Ov(t)) {
    case 1:
      var o = k0;
      break;
    case 4:
      o = E0;
      break;
    default:
      o = Pf;
  }
  n = o.bind(null, t, n, e), o = void 0, !Hu || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
}
function Tc(e, t, n, r, o) {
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
        if (l = Dr(a), l === null) return;
        if (c = l.tag, c === 5 || c === 6) {
          r = s = l;
          continue e;
        }
        a = a.parentNode;
      }
    }
    r = r.return;
  }
  Cv(function() {
    var u = s, f = kf(n), d = [];
    e: {
      var h = Zv.get(e);
      if (h !== void 0) {
        var p = If, v = e;
        switch (e) {
          case "keypress":
            if (xl(n) === 0) break e;
          case "keydown":
          case "keyup":
            p = V0;
            break;
          case "focusin":
            v = "focus", p = Ec;
            break;
          case "focusout":
            v = "blur", p = Ec;
            break;
          case "beforeblur":
          case "afterblur":
            p = Ec;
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
            p = Th;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            p = P0;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            p = U0;
            break;
          case Xv:
          case Yv:
          case qv:
            p = D0;
            break;
          case Qv:
            p = G0;
            break;
          case "scroll":
            p = R0;
            break;
          case "wheel":
            p = X0;
            break;
          case "copy":
          case "cut":
          case "paste":
            p = M0;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            p = Fh;
        }
        var S = (t & 4) !== 0, j = !S && e === "scroll", g = S ? h !== null ? h + "Capture" : null : h;
        S = [];
        for (var y = u, x; y !== null; ) {
          x = y;
          var C = x.stateNode;
          if (x.tag === 5 && C !== null && (x = C, g !== null && (C = Xi(y, g), C != null && S.push(ts(y, C, x)))), j) break;
          y = y.return;
        }
        0 < S.length && (h = new p(h, v, null, n, f), d.push({ event: h, listeners: S }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (h = e === "mouseover" || e === "pointerover", p = e === "mouseout" || e === "pointerout", h && n !== Vu && (v = n.relatedTarget || n.fromElement) && (Dr(v) || v[En])) break e;
        if ((p || h) && (h = f.window === f ? f : (h = f.ownerDocument) ? h.defaultView || h.parentWindow : window, p ? (v = n.relatedTarget || n.toElement, p = u, v = v ? Dr(v) : null, v !== null && (j = qr(v), v !== j || v.tag !== 5 && v.tag !== 6) && (v = null)) : (p = null, v = u), p !== v)) {
          if (S = Th, C = "onMouseLeave", g = "onMouseEnter", y = "mouse", (e === "pointerout" || e === "pointerover") && (S = Fh, C = "onPointerLeave", g = "onPointerEnter", y = "pointer"), j = p == null ? h : jo(p), x = v == null ? h : jo(v), h = new S(C, y + "leave", p, n, f), h.target = j, h.relatedTarget = x, C = null, Dr(f) === u && (S = new S(g, y + "enter", v, n, f), S.target = x, S.relatedTarget = j, C = S), j = C, p && v) t: {
            for (S = p, g = v, y = 0, x = S; x; x = so(x)) y++;
            for (x = 0, C = g; C; C = so(C)) x++;
            for (; 0 < y - x; ) S = so(S), y--;
            for (; 0 < x - y; ) g = so(g), x--;
            for (; y--; ) {
              if (S === g || g !== null && S === g.alternate) break t;
              S = so(S), g = so(g);
            }
            S = null;
          }
          else S = null;
          p !== null && Gh(d, h, p, S, !1), v !== null && j !== null && Gh(d, j, v, S, !0);
        }
      }
      e: {
        if (h = u ? jo(u) : window, p = h.nodeName && h.nodeName.toLowerCase(), p === "select" || p === "input" && h.type === "file") var b = tC;
        else if (Lh(h)) if (Hv) b = iC;
        else {
          b = rC;
          var E = nC;
        }
        else (p = h.nodeName) && p.toLowerCase() === "input" && (h.type === "checkbox" || h.type === "radio") && (b = oC);
        if (b && (b = b(e, u))) {
          Bv(d, b, n, f);
          break e;
        }
        E && E(e, h, u), e === "focusout" && (E = h._wrapperState) && E.controlled && h.type === "number" && Au(h, "number", h.value);
      }
      switch (E = u ? jo(u) : window, e) {
        case "focusin":
          (Lh(E) || E.contentEditable === "true") && (wo = E, Xu = u, Ai = null);
          break;
        case "focusout":
          Ai = Xu = wo = null;
          break;
        case "mousedown":
          Yu = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Yu = !1, Hh(d, n, f);
          break;
        case "selectionchange":
          if (aC) break;
        case "keydown":
        case "keyup":
          Hh(d, n, f);
      }
      var k;
      if (Tf) e: {
        switch (e) {
          case "compositionstart":
            var w = "onCompositionStart";
            break e;
          case "compositionend":
            w = "onCompositionEnd";
            break e;
          case "compositionupdate":
            w = "onCompositionUpdate";
            break e;
        }
        w = void 0;
      }
      else xo ? $v(e, n) && (w = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (w = "onCompositionStart");
      w && (zv && n.locale !== "ko" && (xo || w !== "onCompositionStart" ? w === "onCompositionEnd" && xo && (k = Lv()) : (Qn = f, _f = "value" in Qn ? Qn.value : Qn.textContent, xo = !0)), E = Xl(u, w), 0 < E.length && (w = new Mh(w, e, null, n, f), d.push({ event: w, listeners: E }), k ? w.data = k : (k = Vv(n), k !== null && (w.data = k)))), (k = q0 ? Q0(e, n) : Z0(e, n)) && (u = Xl(u, "onBeforeInput"), 0 < u.length && (f = new Mh("onBeforeInput", "beforeinput", null, n, f), d.push({ event: f, listeners: u }), f.data = k));
    }
    Jv(d, t);
  });
}
function ts(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function Xl(e, t) {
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
function Gh(e, t, n, r, o) {
  for (var s = t._reactName, l = []; n !== null && n !== r; ) {
    var a = n, c = a.alternate, u = a.stateNode;
    if (c !== null && c === r) break;
    a.tag === 5 && u !== null && (a = u, o ? (c = Xi(n, s), c != null && l.unshift(ts(n, c, a))) : o || (c = Xi(n, s), c != null && l.push(ts(n, c, a)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var fC = /\r\n?/g, pC = /\u0000|\uFFFD/g;
function Kh(e) {
  return (typeof e == "string" ? e : "" + e).replace(fC, `
`).replace(pC, "");
}
function Ws(e, t, n) {
  if (t = Kh(t), Kh(e) !== t && n) throw Error(B(425));
}
function Yl() {
}
var qu = null, Qu = null;
function Zu(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var Ju = typeof setTimeout == "function" ? setTimeout : void 0, hC = typeof clearTimeout == "function" ? clearTimeout : void 0, Xh = typeof Promise == "function" ? Promise : void 0, mC = typeof queueMicrotask == "function" ? queueMicrotask : typeof Xh < "u" ? function(e) {
  return Xh.resolve(null).then(e).catch(gC);
} : Ju;
function gC(e) {
  setTimeout(function() {
    throw e;
  });
}
function Mc(e, t) {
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
function rr(e) {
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
function Yh(e) {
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
var Zo = Math.random().toString(36).slice(2), ln = "__reactFiber$" + Zo, ns = "__reactProps$" + Zo, En = "__reactContainer$" + Zo, ed = "__reactEvents$" + Zo, vC = "__reactListeners$" + Zo, yC = "__reactHandles$" + Zo;
function Dr(e) {
  var t = e[ln];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[En] || n[ln]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = Yh(e); e !== null; ) {
        if (n = e[ln]) return n;
        e = Yh(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function js(e) {
  return e = e[ln] || e[En], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function jo(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(B(33));
}
function Ta(e) {
  return e[ns] || null;
}
var td = [], Co = -1;
function yr(e) {
  return { current: e };
}
function je(e) {
  0 > Co || (e.current = td[Co], td[Co] = null, Co--);
}
function xe(e, t) {
  Co++, td[Co] = e.current, e.current = t;
}
var fr = {}, et = yr(fr), ut = yr(!1), Lr = fr;
function zo(e, t) {
  var n = e.type.contextTypes;
  if (!n) return fr;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var o = {}, s;
  for (s in n) o[s] = t[s];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = o), o;
}
function dt(e) {
  return e = e.childContextTypes, e != null;
}
function ql() {
  je(ut), je(et);
}
function qh(e, t, n) {
  if (et.current !== fr) throw Error(B(168));
  xe(et, t), xe(ut, n);
}
function ty(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(B(108, n0(e) || "Unknown", o));
  return Re({}, n, r);
}
function Ql(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || fr, Lr = et.current, xe(et, e), xe(ut, ut.current), !0;
}
function Qh(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(B(169));
  n ? (e = ty(e, t, Lr), r.__reactInternalMemoizedMergedChildContext = e, je(ut), je(et), xe(et, e)) : je(ut), xe(ut, n);
}
var Sn = null, Ma = !1, Fc = !1;
function ny(e) {
  Sn === null ? Sn = [e] : Sn.push(e);
}
function xC(e) {
  Ma = !0, ny(e);
}
function xr() {
  if (!Fc && Sn !== null) {
    Fc = !0;
    var e = 0, t = fe;
    try {
      var n = Sn;
      for (fe = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      Sn = null, Ma = !1;
    } catch (o) {
      throw Sn !== null && (Sn = Sn.slice(e + 1)), Rv(Ef, xr), o;
    } finally {
      fe = t, Fc = !1;
    }
  }
  return null;
}
var bo = [], ko = 0, Zl = null, Jl = 0, Pt = [], _t = 0, zr = null, jn = 1, Cn = "";
function Nr(e, t) {
  bo[ko++] = Jl, bo[ko++] = Zl, Zl = e, Jl = t;
}
function ry(e, t, n) {
  Pt[_t++] = jn, Pt[_t++] = Cn, Pt[_t++] = zr, zr = e;
  var r = jn;
  e = Cn;
  var o = 32 - Xt(r) - 1;
  r &= ~(1 << o), n += 1;
  var s = 32 - Xt(t) + o;
  if (30 < s) {
    var l = o - o % 5;
    s = (r & (1 << l) - 1).toString(32), r >>= l, o -= l, jn = 1 << 32 - Xt(t) + o | n << o | r, Cn = s + e;
  } else jn = 1 << s | n << o | r, Cn = e;
}
function Ff(e) {
  e.return !== null && (Nr(e, 1), ry(e, 1, 0));
}
function Af(e) {
  for (; e === Zl; ) Zl = bo[--ko], bo[ko] = null, Jl = bo[--ko], bo[ko] = null;
  for (; e === zr; ) zr = Pt[--_t], Pt[_t] = null, Cn = Pt[--_t], Pt[_t] = null, jn = Pt[--_t], Pt[_t] = null;
}
var St = null, wt = null, be = !1, Gt = null;
function oy(e, t) {
  var n = Dt(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function Zh(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, St = e, wt = rr(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, St = e, wt = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = zr !== null ? { id: jn, overflow: Cn } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = Dt(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, St = e, wt = null, !0) : !1;
    default:
      return !1;
  }
}
function nd(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function rd(e) {
  if (be) {
    var t = wt;
    if (t) {
      var n = t;
      if (!Zh(e, t)) {
        if (nd(e)) throw Error(B(418));
        t = rr(n.nextSibling);
        var r = St;
        t && Zh(e, t) ? oy(r, n) : (e.flags = e.flags & -4097 | 2, be = !1, St = e);
      }
    } else {
      if (nd(e)) throw Error(B(418));
      e.flags = e.flags & -4097 | 2, be = !1, St = e;
    }
  }
}
function Jh(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  St = e;
}
function Gs(e) {
  if (e !== St) return !1;
  if (!be) return Jh(e), be = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !Zu(e.type, e.memoizedProps)), t && (t = wt)) {
    if (nd(e)) throw iy(), Error(B(418));
    for (; t; ) oy(e, t), t = rr(t.nextSibling);
  }
  if (Jh(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(B(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              wt = rr(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      wt = null;
    }
  } else wt = St ? rr(e.stateNode.nextSibling) : null;
  return !0;
}
function iy() {
  for (var e = wt; e; ) e = rr(e.nextSibling);
}
function $o() {
  wt = St = null, be = !1;
}
function Of(e) {
  Gt === null ? Gt = [e] : Gt.push(e);
}
var wC = Tn.ReactCurrentBatchConfig;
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
function em(e) {
  var t = e._init;
  return t(e._payload);
}
function sy(e) {
  function t(g, y) {
    if (e) {
      var x = g.deletions;
      x === null ? (g.deletions = [y], g.flags |= 16) : x.push(y);
    }
  }
  function n(g, y) {
    if (!e) return null;
    for (; y !== null; ) t(g, y), y = y.sibling;
    return null;
  }
  function r(g, y) {
    for (g = /* @__PURE__ */ new Map(); y !== null; ) y.key !== null ? g.set(y.key, y) : g.set(y.index, y), y = y.sibling;
    return g;
  }
  function o(g, y) {
    return g = lr(g, y), g.index = 0, g.sibling = null, g;
  }
  function s(g, y, x) {
    return g.index = x, e ? (x = g.alternate, x !== null ? (x = x.index, x < y ? (g.flags |= 2, y) : x) : (g.flags |= 2, y)) : (g.flags |= 1048576, y);
  }
  function l(g) {
    return e && g.alternate === null && (g.flags |= 2), g;
  }
  function a(g, y, x, C) {
    return y === null || y.tag !== 6 ? (y = Bc(x, g.mode, C), y.return = g, y) : (y = o(y, x), y.return = g, y);
  }
  function c(g, y, x, C) {
    var b = x.type;
    return b === yo ? f(g, y, x.props.children, C, x.key) : y !== null && (y.elementType === b || typeof b == "object" && b !== null && b.$$typeof === Un && em(b) === y.type) ? (C = o(y, x.props), C.ref = hi(g, y, x), C.return = g, C) : (C = El(x.type, x.key, x.props, null, g.mode, C), C.ref = hi(g, y, x), C.return = g, C);
  }
  function u(g, y, x, C) {
    return y === null || y.tag !== 4 || y.stateNode.containerInfo !== x.containerInfo || y.stateNode.implementation !== x.implementation ? (y = Hc(x, g.mode, C), y.return = g, y) : (y = o(y, x.children || []), y.return = g, y);
  }
  function f(g, y, x, C, b) {
    return y === null || y.tag !== 7 ? (y = Or(x, g.mode, C, b), y.return = g, y) : (y = o(y, x), y.return = g, y);
  }
  function d(g, y, x) {
    if (typeof y == "string" && y !== "" || typeof y == "number") return y = Bc("" + y, g.mode, x), y.return = g, y;
    if (typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case As:
          return x = El(y.type, y.key, y.props, null, g.mode, x), x.ref = hi(g, null, y), x.return = g, x;
        case vo:
          return y = Hc(y, g.mode, x), y.return = g, y;
        case Un:
          var C = y._init;
          return d(g, C(y._payload), x);
      }
      if (Pi(y) || ci(y)) return y = Or(y, g.mode, x, null), y.return = g, y;
      Ks(g, y);
    }
    return null;
  }
  function h(g, y, x, C) {
    var b = y !== null ? y.key : null;
    if (typeof x == "string" && x !== "" || typeof x == "number") return b !== null ? null : a(g, y, "" + x, C);
    if (typeof x == "object" && x !== null) {
      switch (x.$$typeof) {
        case As:
          return x.key === b ? c(g, y, x, C) : null;
        case vo:
          return x.key === b ? u(g, y, x, C) : null;
        case Un:
          return b = x._init, h(
            g,
            y,
            b(x._payload),
            C
          );
      }
      if (Pi(x) || ci(x)) return b !== null ? null : f(g, y, x, C, null);
      Ks(g, x);
    }
    return null;
  }
  function p(g, y, x, C, b) {
    if (typeof C == "string" && C !== "" || typeof C == "number") return g = g.get(x) || null, a(y, g, "" + C, b);
    if (typeof C == "object" && C !== null) {
      switch (C.$$typeof) {
        case As:
          return g = g.get(C.key === null ? x : C.key) || null, c(y, g, C, b);
        case vo:
          return g = g.get(C.key === null ? x : C.key) || null, u(y, g, C, b);
        case Un:
          var E = C._init;
          return p(g, y, x, E(C._payload), b);
      }
      if (Pi(C) || ci(C)) return g = g.get(x) || null, f(y, g, C, b, null);
      Ks(y, C);
    }
    return null;
  }
  function v(g, y, x, C) {
    for (var b = null, E = null, k = y, w = y = 0, M = null; k !== null && w < x.length; w++) {
      k.index > w ? (M = k, k = null) : M = k.sibling;
      var N = h(g, k, x[w], C);
      if (N === null) {
        k === null && (k = M);
        break;
      }
      e && k && N.alternate === null && t(g, k), y = s(N, y, w), E === null ? b = N : E.sibling = N, E = N, k = M;
    }
    if (w === x.length) return n(g, k), be && Nr(g, w), b;
    if (k === null) {
      for (; w < x.length; w++) k = d(g, x[w], C), k !== null && (y = s(k, y, w), E === null ? b = k : E.sibling = k, E = k);
      return be && Nr(g, w), b;
    }
    for (k = r(g, k); w < x.length; w++) M = p(k, g, w, x[w], C), M !== null && (e && M.alternate !== null && k.delete(M.key === null ? w : M.key), y = s(M, y, w), E === null ? b = M : E.sibling = M, E = M);
    return e && k.forEach(function(T) {
      return t(g, T);
    }), be && Nr(g, w), b;
  }
  function S(g, y, x, C) {
    var b = ci(x);
    if (typeof b != "function") throw Error(B(150));
    if (x = b.call(x), x == null) throw Error(B(151));
    for (var E = b = null, k = y, w = y = 0, M = null, N = x.next(); k !== null && !N.done; w++, N = x.next()) {
      k.index > w ? (M = k, k = null) : M = k.sibling;
      var T = h(g, k, N.value, C);
      if (T === null) {
        k === null && (k = M);
        break;
      }
      e && k && T.alternate === null && t(g, k), y = s(T, y, w), E === null ? b = T : E.sibling = T, E = T, k = M;
    }
    if (N.done) return n(
      g,
      k
    ), be && Nr(g, w), b;
    if (k === null) {
      for (; !N.done; w++, N = x.next()) N = d(g, N.value, C), N !== null && (y = s(N, y, w), E === null ? b = N : E.sibling = N, E = N);
      return be && Nr(g, w), b;
    }
    for (k = r(g, k); !N.done; w++, N = x.next()) N = p(k, g, w, N.value, C), N !== null && (e && N.alternate !== null && k.delete(N.key === null ? w : N.key), y = s(N, y, w), E === null ? b = N : E.sibling = N, E = N);
    return e && k.forEach(function(z) {
      return t(g, z);
    }), be && Nr(g, w), b;
  }
  function j(g, y, x, C) {
    if (typeof x == "object" && x !== null && x.type === yo && x.key === null && (x = x.props.children), typeof x == "object" && x !== null) {
      switch (x.$$typeof) {
        case As:
          e: {
            for (var b = x.key, E = y; E !== null; ) {
              if (E.key === b) {
                if (b = x.type, b === yo) {
                  if (E.tag === 7) {
                    n(g, E.sibling), y = o(E, x.props.children), y.return = g, g = y;
                    break e;
                  }
                } else if (E.elementType === b || typeof b == "object" && b !== null && b.$$typeof === Un && em(b) === E.type) {
                  n(g, E.sibling), y = o(E, x.props), y.ref = hi(g, E, x), y.return = g, g = y;
                  break e;
                }
                n(g, E);
                break;
              } else t(g, E);
              E = E.sibling;
            }
            x.type === yo ? (y = Or(x.props.children, g.mode, C, x.key), y.return = g, g = y) : (C = El(x.type, x.key, x.props, null, g.mode, C), C.ref = hi(g, y, x), C.return = g, g = C);
          }
          return l(g);
        case vo:
          e: {
            for (E = x.key; y !== null; ) {
              if (y.key === E) if (y.tag === 4 && y.stateNode.containerInfo === x.containerInfo && y.stateNode.implementation === x.implementation) {
                n(g, y.sibling), y = o(y, x.children || []), y.return = g, g = y;
                break e;
              } else {
                n(g, y);
                break;
              }
              else t(g, y);
              y = y.sibling;
            }
            y = Hc(x, g.mode, C), y.return = g, g = y;
          }
          return l(g);
        case Un:
          return E = x._init, j(g, y, E(x._payload), C);
      }
      if (Pi(x)) return v(g, y, x, C);
      if (ci(x)) return S(g, y, x, C);
      Ks(g, x);
    }
    return typeof x == "string" && x !== "" || typeof x == "number" ? (x = "" + x, y !== null && y.tag === 6 ? (n(g, y.sibling), y = o(y, x), y.return = g, g = y) : (n(g, y), y = Bc(x, g.mode, C), y.return = g, g = y), l(g)) : n(g, y);
  }
  return j;
}
var Vo = sy(!0), ly = sy(!1), ea = yr(null), ta = null, Eo = null, Lf = null;
function zf() {
  Lf = Eo = ta = null;
}
function $f(e) {
  var t = ea.current;
  je(ea), e._currentValue = t;
}
function od(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function To(e, t) {
  ta = e, Lf = Eo = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (ct = !0), e.firstContext = null);
}
function Ft(e) {
  var t = e._currentValue;
  if (Lf !== e) if (e = { context: e, memoizedValue: t, next: null }, Eo === null) {
    if (ta === null) throw Error(B(308));
    Eo = e, ta.dependencies = { lanes: 0, firstContext: e };
  } else Eo = Eo.next = e;
  return t;
}
var Tr = null;
function Vf(e) {
  Tr === null ? Tr = [e] : Tr.push(e);
}
function ay(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Vf(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Rn(e, r);
}
function Rn(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Wn = !1;
function Bf(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function cy(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function bn(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function or(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ce & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Rn(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Vf(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Rn(e, n);
}
function wl(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Rf(e, n);
  }
}
function tm(e, t) {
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
function na(e, t, n, r) {
  var o = e.updateQueue;
  Wn = !1;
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
      var h = a.lane, p = a.eventTime;
      if ((r & h) === h) {
        f !== null && (f = f.next = {
          eventTime: p,
          lane: 0,
          tag: a.tag,
          payload: a.payload,
          callback: a.callback,
          next: null
        });
        e: {
          var v = e, S = a;
          switch (h = t, p = n, S.tag) {
            case 1:
              if (v = S.payload, typeof v == "function") {
                d = v.call(p, d, h);
                break e;
              }
              d = v;
              break e;
            case 3:
              v.flags = v.flags & -65537 | 128;
            case 0:
              if (v = S.payload, h = typeof v == "function" ? v.call(p, d, h) : v, h == null) break e;
              d = Re({}, d, h);
              break e;
            case 2:
              Wn = !0;
          }
        }
        a.callback !== null && a.lane !== 0 && (e.flags |= 64, h = o.effects, h === null ? o.effects = [a] : h.push(a));
      } else p = { eventTime: p, lane: h, tag: a.tag, payload: a.payload, callback: a.callback, next: null }, f === null ? (u = f = p, c = d) : f = f.next = p, l |= h;
      if (a = a.next, a === null) {
        if (a = o.shared.pending, a === null) break;
        h = a, a = h.next, h.next = null, o.lastBaseUpdate = h, o.shared.pending = null;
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
function nm(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], o = r.callback;
    if (o !== null) {
      if (r.callback = null, r = n, typeof o != "function") throw Error(B(191, o));
      o.call(r);
    }
  }
}
var Cs = {}, dn = yr(Cs), rs = yr(Cs), os = yr(Cs);
function Mr(e) {
  if (e === Cs) throw Error(B(174));
  return e;
}
function Hf(e, t) {
  switch (xe(os, t), xe(rs, e), xe(dn, Cs), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : Lu(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = Lu(t, e);
  }
  je(dn), xe(dn, t);
}
function Bo() {
  je(dn), je(rs), je(os);
}
function uy(e) {
  Mr(os.current);
  var t = Mr(dn.current), n = Lu(t, e.type);
  t !== n && (xe(rs, e), xe(dn, n));
}
function Uf(e) {
  rs.current === e && (je(dn), je(rs));
}
var ke = yr(0);
function ra(e) {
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
var Ac = [];
function Wf() {
  for (var e = 0; e < Ac.length; e++) Ac[e]._workInProgressVersionPrimary = null;
  Ac.length = 0;
}
var Sl = Tn.ReactCurrentDispatcher, Oc = Tn.ReactCurrentBatchConfig, $r = 0, Ee = null, De = null, ze = null, oa = !1, Oi = !1, is = 0, SC = 0;
function Ye() {
  throw Error(B(321));
}
function Gf(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!Qt(e[n], t[n])) return !1;
  return !0;
}
function Kf(e, t, n, r, o, s) {
  if ($r = s, Ee = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, Sl.current = e === null || e.memoizedState === null ? kC : EC, e = n(r, o), Oi) {
    s = 0;
    do {
      if (Oi = !1, is = 0, 25 <= s) throw Error(B(301));
      s += 1, ze = De = null, t.updateQueue = null, Sl.current = RC, e = n(r, o);
    } while (Oi);
  }
  if (Sl.current = ia, t = De !== null && De.next !== null, $r = 0, ze = De = Ee = null, oa = !1, t) throw Error(B(300));
  return e;
}
function Xf() {
  var e = is !== 0;
  return is = 0, e;
}
function sn() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return ze === null ? Ee.memoizedState = ze = e : ze = ze.next = e, ze;
}
function At() {
  if (De === null) {
    var e = Ee.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = De.next;
  var t = ze === null ? Ee.memoizedState : ze.next;
  if (t !== null) ze = t, De = e;
  else {
    if (e === null) throw Error(B(310));
    De = e, e = { memoizedState: De.memoizedState, baseState: De.baseState, baseQueue: De.baseQueue, queue: De.queue, next: null }, ze === null ? Ee.memoizedState = ze = e : ze = ze.next = e;
  }
  return ze;
}
function ss(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function Lc(e) {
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
        c === null ? (a = c = d, l = r) : c = c.next = d, Ee.lanes |= f, Vr |= f;
      }
      u = u.next;
    } while (u !== null && u !== s);
    c === null ? l = r : c.next = a, Qt(r, t.memoizedState) || (ct = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = c, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    o = e;
    do
      s = o.lane, Ee.lanes |= s, Vr |= s, o = o.next;
    while (o !== e);
  } else o === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function zc(e) {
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
function dy() {
}
function fy(e, t) {
  var n = Ee, r = At(), o = t(), s = !Qt(r.memoizedState, o);
  if (s && (r.memoizedState = o, ct = !0), r = r.queue, Yf(my.bind(null, n, r, e), [e]), r.getSnapshot !== t || s || ze !== null && ze.memoizedState.tag & 1) {
    if (n.flags |= 2048, ls(9, hy.bind(null, n, r, o, t), void 0, null), Be === null) throw Error(B(349));
    $r & 30 || py(n, t, o);
  }
  return o;
}
function py(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = Ee.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Ee.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function hy(e, t, n, r) {
  t.value = n, t.getSnapshot = r, gy(t) && vy(e);
}
function my(e, t, n) {
  return n(function() {
    gy(t) && vy(e);
  });
}
function gy(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !Qt(e, n);
  } catch {
    return !0;
  }
}
function vy(e) {
  var t = Rn(e, 1);
  t !== null && Yt(t, e, 1, -1);
}
function rm(e) {
  var t = sn();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: ss, lastRenderedState: e }, t.queue = e, e = e.dispatch = bC.bind(null, Ee, e), [t.memoizedState, e];
}
function ls(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = Ee.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Ee.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function yy() {
  return At().memoizedState;
}
function jl(e, t, n, r) {
  var o = sn();
  Ee.flags |= e, o.memoizedState = ls(1 | t, n, void 0, r === void 0 ? null : r);
}
function Fa(e, t, n, r) {
  var o = At();
  r = r === void 0 ? null : r;
  var s = void 0;
  if (De !== null) {
    var l = De.memoizedState;
    if (s = l.destroy, r !== null && Gf(r, l.deps)) {
      o.memoizedState = ls(t, n, s, r);
      return;
    }
  }
  Ee.flags |= e, o.memoizedState = ls(1 | t, n, s, r);
}
function om(e, t) {
  return jl(8390656, 8, e, t);
}
function Yf(e, t) {
  return Fa(2048, 8, e, t);
}
function xy(e, t) {
  return Fa(4, 2, e, t);
}
function wy(e, t) {
  return Fa(4, 4, e, t);
}
function Sy(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function jy(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Fa(4, 4, Sy.bind(null, t, e), n);
}
function qf() {
}
function Cy(e, t) {
  var n = At();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Gf(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function by(e, t) {
  var n = At();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Gf(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function ky(e, t, n) {
  return $r & 21 ? (Qt(n, t) || (n = _v(), Ee.lanes |= n, Vr |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, ct = !0), e.memoizedState = n);
}
function jC(e, t) {
  var n = fe;
  fe = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = Oc.transition;
  Oc.transition = {};
  try {
    e(!1), t();
  } finally {
    fe = n, Oc.transition = r;
  }
}
function Ey() {
  return At().memoizedState;
}
function CC(e, t, n) {
  var r = sr(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Ry(e)) Ny(t, n);
  else if (n = ay(e, t, n, r), n !== null) {
    var o = rt();
    Yt(n, e, r, o), Py(n, t, r);
  }
}
function bC(e, t, n) {
  var r = sr(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Ry(e)) Ny(t, o);
  else {
    var s = e.alternate;
    if (e.lanes === 0 && (s === null || s.lanes === 0) && (s = t.lastRenderedReducer, s !== null)) try {
      var l = t.lastRenderedState, a = s(l, n);
      if (o.hasEagerState = !0, o.eagerState = a, Qt(a, l)) {
        var c = t.interleaved;
        c === null ? (o.next = o, Vf(t)) : (o.next = c.next, c.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = ay(e, t, o, r), n !== null && (o = rt(), Yt(n, e, r, o), Py(n, t, r));
  }
}
function Ry(e) {
  var t = e.alternate;
  return e === Ee || t !== null && t === Ee;
}
function Ny(e, t) {
  Oi = oa = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Py(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Rf(e, n);
  }
}
var ia = { readContext: Ft, useCallback: Ye, useContext: Ye, useEffect: Ye, useImperativeHandle: Ye, useInsertionEffect: Ye, useLayoutEffect: Ye, useMemo: Ye, useReducer: Ye, useRef: Ye, useState: Ye, useDebugValue: Ye, useDeferredValue: Ye, useTransition: Ye, useMutableSource: Ye, useSyncExternalStore: Ye, useId: Ye, unstable_isNewReconciler: !1 }, kC = { readContext: Ft, useCallback: function(e, t) {
  return sn().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: Ft, useEffect: om, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, jl(
    4194308,
    4,
    Sy.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return jl(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return jl(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = sn();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = sn();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = CC.bind(null, Ee, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = sn();
  return e = { current: e }, t.memoizedState = e;
}, useState: rm, useDebugValue: qf, useDeferredValue: function(e) {
  return sn().memoizedState = e;
}, useTransition: function() {
  var e = rm(!1), t = e[0];
  return e = jC.bind(null, e[1]), sn().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = Ee, o = sn();
  if (be) {
    if (n === void 0) throw Error(B(407));
    n = n();
  } else {
    if (n = t(), Be === null) throw Error(B(349));
    $r & 30 || py(r, t, n);
  }
  o.memoizedState = n;
  var s = { value: n, getSnapshot: t };
  return o.queue = s, om(my.bind(
    null,
    r,
    s,
    e
  ), [e]), r.flags |= 2048, ls(9, hy.bind(null, r, s, n, t), void 0, null), n;
}, useId: function() {
  var e = sn(), t = Be.identifierPrefix;
  if (be) {
    var n = Cn, r = jn;
    n = (r & ~(1 << 32 - Xt(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = is++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = SC++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, EC = {
  readContext: Ft,
  useCallback: Cy,
  useContext: Ft,
  useEffect: Yf,
  useImperativeHandle: jy,
  useInsertionEffect: xy,
  useLayoutEffect: wy,
  useMemo: by,
  useReducer: Lc,
  useRef: yy,
  useState: function() {
    return Lc(ss);
  },
  useDebugValue: qf,
  useDeferredValue: function(e) {
    var t = At();
    return ky(t, De.memoizedState, e);
  },
  useTransition: function() {
    var e = Lc(ss)[0], t = At().memoizedState;
    return [e, t];
  },
  useMutableSource: dy,
  useSyncExternalStore: fy,
  useId: Ey,
  unstable_isNewReconciler: !1
}, RC = { readContext: Ft, useCallback: Cy, useContext: Ft, useEffect: Yf, useImperativeHandle: jy, useInsertionEffect: xy, useLayoutEffect: wy, useMemo: by, useReducer: zc, useRef: yy, useState: function() {
  return zc(ss);
}, useDebugValue: qf, useDeferredValue: function(e) {
  var t = At();
  return De === null ? t.memoizedState = e : ky(t, De.memoizedState, e);
}, useTransition: function() {
  var e = zc(ss)[0], t = At().memoizedState;
  return [e, t];
}, useMutableSource: dy, useSyncExternalStore: fy, useId: Ey, unstable_isNewReconciler: !1 };
function Ht(e, t) {
  if (e && e.defaultProps) {
    t = Re({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function id(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : Re({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var Aa = { isMounted: function(e) {
  return (e = e._reactInternals) ? qr(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = rt(), o = sr(e), s = bn(r, o);
  s.payload = t, n != null && (s.callback = n), t = or(e, s, o), t !== null && (Yt(t, e, o, r), wl(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = rt(), o = sr(e), s = bn(r, o);
  s.tag = 1, s.payload = t, n != null && (s.callback = n), t = or(e, s, o), t !== null && (Yt(t, e, o, r), wl(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = rt(), r = sr(e), o = bn(n, r);
  o.tag = 2, t != null && (o.callback = t), t = or(e, o, r), t !== null && (Yt(t, e, r, n), wl(t, e, r));
} };
function im(e, t, n, r, o, s, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, s, l) : t.prototype && t.prototype.isPureReactComponent ? !Ji(n, r) || !Ji(o, s) : !0;
}
function _y(e, t, n) {
  var r = !1, o = fr, s = t.contextType;
  return typeof s == "object" && s !== null ? s = Ft(s) : (o = dt(t) ? Lr : et.current, r = t.contextTypes, s = (r = r != null) ? zo(e, o) : fr), t = new t(n, s), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = Aa, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = s), t;
}
function sm(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && Aa.enqueueReplaceState(t, t.state, null);
}
function sd(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Bf(e);
  var s = t.contextType;
  typeof s == "object" && s !== null ? o.context = Ft(s) : (s = dt(t) ? Lr : et.current, o.context = zo(e, s)), o.state = e.memoizedState, s = t.getDerivedStateFromProps, typeof s == "function" && (id(e, t, s, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && Aa.enqueueReplaceState(o, o.state, null), na(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Ho(e, t) {
  try {
    var n = "", r = t;
    do
      n += t0(r), r = r.return;
    while (r);
    var o = n;
  } catch (s) {
    o = `
Error generating stack: ` + s.message + `
` + s.stack;
  }
  return { value: e, source: t, stack: o, digest: null };
}
function $c(e, t, n) {
  return { value: e, source: null, stack: n ?? null, digest: t ?? null };
}
function ld(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var NC = typeof WeakMap == "function" ? WeakMap : Map;
function Iy(e, t, n) {
  n = bn(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    la || (la = !0, vd = r), ld(e, t);
  }, n;
}
function Dy(e, t, n) {
  n = bn(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var o = t.value;
    n.payload = function() {
      return r(o);
    }, n.callback = function() {
      ld(e, t);
    };
  }
  var s = e.stateNode;
  return s !== null && typeof s.componentDidCatch == "function" && (n.callback = function() {
    ld(e, t), typeof r != "function" && (ir === null ? ir = /* @__PURE__ */ new Set([this]) : ir.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function lm(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new NC();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = BC.bind(null, e, t, n), t.then(e, e));
}
function am(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function cm(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = bn(-1, 1), t.tag = 2, or(n, t, 1))), n.lanes |= 1), e);
}
var PC = Tn.ReactCurrentOwner, ct = !1;
function nt(e, t, n, r) {
  t.child = e === null ? ly(t, null, n, r) : Vo(t, e.child, n, r);
}
function um(e, t, n, r, o) {
  n = n.render;
  var s = t.ref;
  return To(t, o), r = Kf(e, t, n, r, s, o), n = Xf(), e !== null && !ct ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Nn(e, t, o)) : (be && n && Ff(t), t.flags |= 1, nt(e, t, r, o), t.child);
}
function dm(e, t, n, r, o) {
  if (e === null) {
    var s = n.type;
    return typeof s == "function" && !op(s) && s.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = s, Ty(e, t, s, r, o)) : (e = El(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (s = e.child, !(e.lanes & o)) {
    var l = s.memoizedProps;
    if (n = n.compare, n = n !== null ? n : Ji, n(l, r) && e.ref === t.ref) return Nn(e, t, o);
  }
  return t.flags |= 1, e = lr(s, r), e.ref = t.ref, e.return = t, t.child = e;
}
function Ty(e, t, n, r, o) {
  if (e !== null) {
    var s = e.memoizedProps;
    if (Ji(s, r) && e.ref === t.ref) if (ct = !1, t.pendingProps = r = s, (e.lanes & o) !== 0) e.flags & 131072 && (ct = !0);
    else return t.lanes = e.lanes, Nn(e, t, o);
  }
  return ad(e, t, n, r, o);
}
function My(e, t, n) {
  var r = t.pendingProps, o = r.children, s = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, xe(No, yt), yt |= n;
  else {
    if (!(n & 1073741824)) return e = s !== null ? s.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, xe(No, yt), yt |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = s !== null ? s.baseLanes : n, xe(No, yt), yt |= r;
  }
  else s !== null ? (r = s.baseLanes | n, t.memoizedState = null) : r = n, xe(No, yt), yt |= r;
  return nt(e, t, o, n), t.child;
}
function Fy(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function ad(e, t, n, r, o) {
  var s = dt(n) ? Lr : et.current;
  return s = zo(t, s), To(t, o), n = Kf(e, t, n, r, s, o), r = Xf(), e !== null && !ct ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Nn(e, t, o)) : (be && r && Ff(t), t.flags |= 1, nt(e, t, n, o), t.child);
}
function fm(e, t, n, r, o) {
  if (dt(n)) {
    var s = !0;
    Ql(t);
  } else s = !1;
  if (To(t, o), t.stateNode === null) Cl(e, t), _y(t, n, r), sd(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, a = t.memoizedProps;
    l.props = a;
    var c = l.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = Ft(u) : (u = dt(n) ? Lr : et.current, u = zo(t, u));
    var f = n.getDerivedStateFromProps, d = typeof f == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    d || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== r || c !== u) && sm(t, l, r, u), Wn = !1;
    var h = t.memoizedState;
    l.state = h, na(t, r, l, o), c = t.memoizedState, a !== r || h !== c || ut.current || Wn ? (typeof f == "function" && (id(t, n, f, r), c = t.memoizedState), (a = Wn || im(t, n, a, r, h, c, u)) ? (d || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = c), l.props = r, l.state = c, l.context = u, r = a) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, cy(e, t), a = t.memoizedProps, u = t.type === t.elementType ? a : Ht(t.type, a), l.props = u, d = t.pendingProps, h = l.context, c = n.contextType, typeof c == "object" && c !== null ? c = Ft(c) : (c = dt(n) ? Lr : et.current, c = zo(t, c));
    var p = n.getDerivedStateFromProps;
    (f = typeof p == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== d || h !== c) && sm(t, l, r, c), Wn = !1, h = t.memoizedState, l.state = h, na(t, r, l, o);
    var v = t.memoizedState;
    a !== d || h !== v || ut.current || Wn ? (typeof p == "function" && (id(t, n, p, r), v = t.memoizedState), (u = Wn || im(t, n, u, r, h, v, c) || !1) ? (f || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, v, c), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, v, c)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && h === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && h === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = v), l.props = r, l.state = v, l.context = c, r = u) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && h === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && h === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return cd(e, t, n, r, s, o);
}
function cd(e, t, n, r, o, s) {
  Fy(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && Qh(t, n, !1), Nn(e, t, s);
  r = t.stateNode, PC.current = t;
  var a = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Vo(t, e.child, null, s), t.child = Vo(t, null, a, s)) : nt(e, t, a, s), t.memoizedState = r.state, o && Qh(t, n, !0), t.child;
}
function Ay(e) {
  var t = e.stateNode;
  t.pendingContext ? qh(e, t.pendingContext, t.pendingContext !== t.context) : t.context && qh(e, t.context, !1), Hf(e, t.containerInfo);
}
function pm(e, t, n, r, o) {
  return $o(), Of(o), t.flags |= 256, nt(e, t, n, r), t.child;
}
var ud = { dehydrated: null, treeContext: null, retryLane: 0 };
function dd(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function Oy(e, t, n) {
  var r = t.pendingProps, o = ke.current, s = !1, l = (t.flags & 128) !== 0, a;
  if ((a = l) || (a = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), a ? (s = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), xe(ke, o & 1), e === null)
    return rd(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, s ? (r = t.mode, s = t.child, l = { mode: "hidden", children: l }, !(r & 1) && s !== null ? (s.childLanes = 0, s.pendingProps = l) : s = za(l, r, 0, null), e = Or(e, r, n, null), s.return = t, e.return = t, s.sibling = e, t.child = s, t.child.memoizedState = dd(n), t.memoizedState = ud, e) : Qf(t, l));
  if (o = e.memoizedState, o !== null && (a = o.dehydrated, a !== null)) return _C(e, t, l, r, a, o, n);
  if (s) {
    s = r.fallback, l = t.mode, o = e.child, a = o.sibling;
    var c = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = c, t.deletions = null) : (r = lr(o, c), r.subtreeFlags = o.subtreeFlags & 14680064), a !== null ? s = lr(a, s) : (s = Or(s, l, n, null), s.flags |= 2), s.return = t, r.return = t, r.sibling = s, t.child = r, r = s, s = t.child, l = e.child.memoizedState, l = l === null ? dd(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, s.memoizedState = l, s.childLanes = e.childLanes & ~n, t.memoizedState = ud, r;
  }
  return s = e.child, e = s.sibling, r = lr(s, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function Qf(e, t) {
  return t = za({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function Xs(e, t, n, r) {
  return r !== null && Of(r), Vo(t, e.child, null, n), e = Qf(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function _C(e, t, n, r, o, s, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = $c(Error(B(422))), Xs(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (s = r.fallback, o = t.mode, r = za({ mode: "visible", children: r.children }, o, 0, null), s = Or(s, o, l, null), s.flags |= 2, r.return = t, s.return = t, r.sibling = s, t.child = r, t.mode & 1 && Vo(t, e.child, null, l), t.child.memoizedState = dd(l), t.memoizedState = ud, s);
  if (!(t.mode & 1)) return Xs(e, t, l, null);
  if (o.data === "$!") {
    if (r = o.nextSibling && o.nextSibling.dataset, r) var a = r.dgst;
    return r = a, s = Error(B(419)), r = $c(s, r, void 0), Xs(e, t, l, r);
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
      o = o & (r.suspendedLanes | l) ? 0 : o, o !== 0 && o !== s.retryLane && (s.retryLane = o, Rn(e, o), Yt(r, e, o, -1));
    }
    return rp(), r = $c(Error(B(421))), Xs(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = HC.bind(null, e), o._reactRetry = t, null) : (e = s.treeContext, wt = rr(o.nextSibling), St = t, be = !0, Gt = null, e !== null && (Pt[_t++] = jn, Pt[_t++] = Cn, Pt[_t++] = zr, jn = e.id, Cn = e.overflow, zr = t), t = Qf(t, r.children), t.flags |= 4096, t);
}
function hm(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), od(e.return, t, n);
}
function Vc(e, t, n, r, o) {
  var s = e.memoizedState;
  s === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (s.isBackwards = t, s.rendering = null, s.renderingStartTime = 0, s.last = r, s.tail = n, s.tailMode = o);
}
function Ly(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, s = r.tail;
  if (nt(e, t, r.children, n), r = ke.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && hm(e, n, t);
      else if (e.tag === 19) hm(e, n, t);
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
  if (xe(ke, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (o) {
    case "forwards":
      for (n = t.child, o = null; n !== null; ) e = n.alternate, e !== null && ra(e) === null && (o = n), n = n.sibling;
      n = o, n === null ? (o = t.child, t.child = null) : (o = n.sibling, n.sibling = null), Vc(t, !1, o, n, s);
      break;
    case "backwards":
      for (n = null, o = t.child, t.child = null; o !== null; ) {
        if (e = o.alternate, e !== null && ra(e) === null) {
          t.child = o;
          break;
        }
        e = o.sibling, o.sibling = n, n = o, o = e;
      }
      Vc(t, !0, n, null, s);
      break;
    case "together":
      Vc(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function Cl(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function Nn(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), Vr |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(B(153));
  if (t.child !== null) {
    for (e = t.child, n = lr(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = lr(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function IC(e, t, n) {
  switch (t.tag) {
    case 3:
      Ay(t), $o();
      break;
    case 5:
      uy(t);
      break;
    case 1:
      dt(t.type) && Ql(t);
      break;
    case 4:
      Hf(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      xe(ea, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (xe(ke, ke.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? Oy(e, t, n) : (xe(ke, ke.current & 1), e = Nn(e, t, n), e !== null ? e.sibling : null);
      xe(ke, ke.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return Ly(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), xe(ke, ke.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, My(e, t, n);
  }
  return Nn(e, t, n);
}
var zy, fd, $y, Vy;
zy = function(e, t) {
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
fd = function() {
};
$y = function(e, t, n, r) {
  var o = e.memoizedProps;
  if (o !== r) {
    e = t.stateNode, Mr(dn.current);
    var s = null;
    switch (n) {
      case "input":
        o = Mu(e, o), r = Mu(e, r), s = [];
        break;
      case "select":
        o = Re({}, o, { value: void 0 }), r = Re({}, r, { value: void 0 }), s = [];
        break;
      case "textarea":
        o = Ou(e, o), r = Ou(e, r), s = [];
        break;
      default:
        typeof o.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Yl);
    }
    zu(n, r);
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
Vy = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function mi(e, t) {
  if (!be) switch (e.tailMode) {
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
function DC(e, t, n) {
  var r = t.pendingProps;
  switch (Af(t), t.tag) {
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
      return dt(t.type) && ql(), qe(t), null;
    case 3:
      return r = t.stateNode, Bo(), je(ut), je(et), Wf(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Gs(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Gt !== null && (wd(Gt), Gt = null))), fd(e, t), qe(t), null;
    case 5:
      Uf(t);
      var o = Mr(os.current);
      if (n = t.type, e !== null && t.stateNode != null) $y(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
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
              Ch(r, s), Se("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!s.multiple }, Se("invalid", r);
              break;
            case "textarea":
              kh(r, s), Se("invalid", r);
          }
          zu(n, s), o = null;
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
              Os(r), bh(r, s, !0);
              break;
            case "textarea":
              Os(r), Eh(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof s.onClick == "function" && (r.onclick = Yl);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = mv(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[ln] = t, e[ns] = r, zy(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = $u(n, r), n) {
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
                Ch(e, r), o = Mu(e, r), Se("invalid", e);
                break;
              case "option":
                o = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, o = Re({}, r, { value: void 0 }), Se("invalid", e);
                break;
              case "textarea":
                kh(e, r), o = Ou(e, r), Se("invalid", e);
                break;
              default:
                o = r;
            }
            zu(n, o), a = o;
            for (s in a) if (a.hasOwnProperty(s)) {
              var c = a[s];
              s === "style" ? yv(e, c) : s === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, c != null && gv(e, c)) : s === "children" ? typeof c == "string" ? (n !== "textarea" || c !== "") && Ki(e, c) : typeof c == "number" && Ki(e, "" + c) : s !== "suppressContentEditableWarning" && s !== "suppressHydrationWarning" && s !== "autoFocus" && (Gi.hasOwnProperty(s) ? c != null && s === "onScroll" && Se("scroll", e) : c != null && Sf(e, s, c, l));
            }
            switch (n) {
              case "input":
                Os(e), bh(e, r, !1);
                break;
              case "textarea":
                Os(e), Eh(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + dr(r.value));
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
                typeof o.onClick == "function" && (e.onclick = Yl);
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
      if (e && t.stateNode != null) Vy(e, t, e.memoizedProps, r);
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
      if (je(ke), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (be && wt !== null && t.mode & 1 && !(t.flags & 128)) iy(), $o(), t.flags |= 98560, s = !1;
        else if (s = Gs(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!s) throw Error(B(318));
            if (s = t.memoizedState, s = s !== null ? s.dehydrated : null, !s) throw Error(B(317));
            s[ln] = t;
          } else $o(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          qe(t), s = !1;
        } else Gt !== null && (wd(Gt), Gt = null), s = !0;
        if (!s) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || ke.current & 1 ? Fe === 0 && (Fe = 3) : rp())), t.updateQueue !== null && (t.flags |= 4), qe(t), null);
    case 4:
      return Bo(), fd(e, t), e === null && es(t.stateNode.containerInfo), qe(t), null;
    case 10:
      return $f(t.type._context), qe(t), null;
    case 17:
      return dt(t.type) && ql(), qe(t), null;
    case 19:
      if (je(ke), s = t.memoizedState, s === null) return qe(t), null;
      if (r = (t.flags & 128) !== 0, l = s.rendering, l === null) if (r) mi(s, !1);
      else {
        if (Fe !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = ra(e), l !== null) {
            for (t.flags |= 128, mi(s, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) s = n, e = r, s.flags &= 14680066, l = s.alternate, l === null ? (s.childLanes = 0, s.lanes = e, s.child = null, s.subtreeFlags = 0, s.memoizedProps = null, s.memoizedState = null, s.updateQueue = null, s.dependencies = null, s.stateNode = null) : (s.childLanes = l.childLanes, s.lanes = l.lanes, s.child = l.child, s.subtreeFlags = 0, s.deletions = null, s.memoizedProps = l.memoizedProps, s.memoizedState = l.memoizedState, s.updateQueue = l.updateQueue, s.type = l.type, e = l.dependencies, s.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return xe(ke, ke.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        s.tail !== null && _e() > Uo && (t.flags |= 128, r = !0, mi(s, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = ra(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), mi(s, !0), s.tail === null && s.tailMode === "hidden" && !l.alternate && !be) return qe(t), null;
        } else 2 * _e() - s.renderingStartTime > Uo && n !== 1073741824 && (t.flags |= 128, r = !0, mi(s, !1), t.lanes = 4194304);
        s.isBackwards ? (l.sibling = t.child, t.child = l) : (n = s.last, n !== null ? n.sibling = l : t.child = l, s.last = l);
      }
      return s.tail !== null ? (t = s.tail, s.rendering = t, s.tail = t.sibling, s.renderingStartTime = _e(), t.sibling = null, n = ke.current, xe(ke, r ? n & 1 | 2 : n & 1), t) : (qe(t), null);
    case 22:
    case 23:
      return np(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? yt & 1073741824 && (qe(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : qe(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(B(156, t.tag));
}
function TC(e, t) {
  switch (Af(t), t.tag) {
    case 1:
      return dt(t.type) && ql(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Bo(), je(ut), je(et), Wf(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return Uf(t), null;
    case 13:
      if (je(ke), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(B(340));
        $o();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return je(ke), null;
    case 4:
      return Bo(), null;
    case 10:
      return $f(t.type._context), null;
    case 22:
    case 23:
      return np(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Ys = !1, Ze = !1, MC = typeof WeakSet == "function" ? WeakSet : Set, K = null;
function Ro(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    Ne(e, t, r);
  }
  else n.current = null;
}
function pd(e, t, n) {
  try {
    n();
  } catch (r) {
    Ne(e, t, r);
  }
}
var mm = !1;
function FC(e, t) {
  if (qu = Gl, e = Gv(), Mf(e)) {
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
        var l = 0, a = -1, c = -1, u = 0, f = 0, d = e, h = null;
        t: for (; ; ) {
          for (var p; d !== n || o !== 0 && d.nodeType !== 3 || (a = l + o), d !== s || r !== 0 && d.nodeType !== 3 || (c = l + r), d.nodeType === 3 && (l += d.nodeValue.length), (p = d.firstChild) !== null; )
            h = d, d = p;
          for (; ; ) {
            if (d === e) break t;
            if (h === n && ++u === o && (a = l), h === s && ++f === r && (c = l), (p = d.nextSibling) !== null) break;
            d = h, h = d.parentNode;
          }
          d = p;
        }
        n = a === -1 || c === -1 ? null : { start: a, end: c };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (Qu = { focusedElem: e, selectionRange: n }, Gl = !1, K = t; K !== null; ) if (t = K, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, K = e;
  else for (; K !== null; ) {
    t = K;
    try {
      var v = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (v !== null) {
            var S = v.memoizedProps, j = v.memoizedState, g = t.stateNode, y = g.getSnapshotBeforeUpdate(t.elementType === t.type ? S : Ht(t.type, S), j);
            g.__reactInternalSnapshotBeforeUpdate = y;
          }
          break;
        case 3:
          var x = t.stateNode.containerInfo;
          x.nodeType === 1 ? x.textContent = "" : x.nodeType === 9 && x.documentElement && x.removeChild(x.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(B(163));
      }
    } catch (C) {
      Ne(t, t.return, C);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, K = e;
      break;
    }
    K = t.return;
  }
  return v = mm, mm = !1, v;
}
function Li(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var o = r = r.next;
    do {
      if ((o.tag & e) === e) {
        var s = o.destroy;
        o.destroy = void 0, s !== void 0 && pd(t, n, s);
      }
      o = o.next;
    } while (o !== r);
  }
}
function Oa(e, t) {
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
function hd(e) {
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
function By(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, By(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[ln], delete t[ns], delete t[ed], delete t[vC], delete t[yC])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Hy(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function gm(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Hy(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function md(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Yl));
  else if (r !== 4 && (e = e.child, e !== null)) for (md(e, t, n), e = e.sibling; e !== null; ) md(e, t, n), e = e.sibling;
}
function gd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (gd(e, t, n), e = e.sibling; e !== null; ) gd(e, t, n), e = e.sibling;
}
var We = null, Wt = !1;
function Bn(e, t, n) {
  for (n = n.child; n !== null; ) Uy(e, t, n), n = n.sibling;
}
function Uy(e, t, n) {
  if (un && typeof un.onCommitFiberUnmount == "function") try {
    un.onCommitFiberUnmount(Pa, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      Ze || Ro(n, t);
    case 6:
      var r = We, o = Wt;
      We = null, Bn(e, t, n), We = r, Wt = o, We !== null && (Wt ? (e = We, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : We.removeChild(n.stateNode));
      break;
    case 18:
      We !== null && (Wt ? (e = We, n = n.stateNode, e.nodeType === 8 ? Mc(e.parentNode, n) : e.nodeType === 1 && Mc(e, n), Qi(e)) : Mc(We, n.stateNode));
      break;
    case 4:
      r = We, o = Wt, We = n.stateNode.containerInfo, Wt = !0, Bn(e, t, n), We = r, Wt = o;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Ze && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var s = o, l = s.destroy;
          s = s.tag, l !== void 0 && (s & 2 || s & 4) && pd(n, t, l), o = o.next;
        } while (o !== r);
      }
      Bn(e, t, n);
      break;
    case 1:
      if (!Ze && (Ro(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (a) {
        Ne(n, t, a);
      }
      Bn(e, t, n);
      break;
    case 21:
      Bn(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (Ze = (r = Ze) || n.memoizedState !== null, Bn(e, t, n), Ze = r) : Bn(e, t, n);
      break;
    default:
      Bn(e, t, n);
  }
}
function vm(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new MC()), t.forEach(function(r) {
      var o = UC.bind(null, e, r);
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
      Uy(s, l, o), We = null, Wt = !1;
      var c = o.alternate;
      c !== null && (c.return = null), o.return = null;
    } catch (u) {
      Ne(o, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Wy(t, e), t = t.sibling;
}
function Wy(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if ($t(t, e), rn(e), r & 4) {
        try {
          Li(3, e, e.return), Oa(3, e);
        } catch (S) {
          Ne(e, e.return, S);
        }
        try {
          Li(5, e, e.return);
        } catch (S) {
          Ne(e, e.return, S);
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
        } catch (S) {
          Ne(e, e.return, S);
        }
      }
      if (r & 4 && (o = e.stateNode, o != null)) {
        var s = e.memoizedProps, l = n !== null ? n.memoizedProps : s, a = e.type, c = e.updateQueue;
        if (e.updateQueue = null, c !== null) try {
          a === "input" && s.type === "radio" && s.name != null && pv(o, s), $u(a, l);
          var u = $u(a, s);
          for (l = 0; l < c.length; l += 2) {
            var f = c[l], d = c[l + 1];
            f === "style" ? yv(o, d) : f === "dangerouslySetInnerHTML" ? gv(o, d) : f === "children" ? Ki(o, d) : Sf(o, f, d, u);
          }
          switch (a) {
            case "input":
              Fu(o, s);
              break;
            case "textarea":
              hv(o, s);
              break;
            case "select":
              var h = o._wrapperState.wasMultiple;
              o._wrapperState.wasMultiple = !!s.multiple;
              var p = s.value;
              p != null ? Po(o, !!s.multiple, p, !1) : h !== !!s.multiple && (s.defaultValue != null ? Po(
                o,
                !!s.multiple,
                s.defaultValue,
                !0
              ) : Po(o, !!s.multiple, s.multiple ? [] : "", !1));
          }
          o[ns] = s;
        } catch (S) {
          Ne(e, e.return, S);
        }
      }
      break;
    case 6:
      if ($t(t, e), rn(e), r & 4) {
        if (e.stateNode === null) throw Error(B(162));
        o = e.stateNode, s = e.memoizedProps;
        try {
          o.nodeValue = s;
        } catch (S) {
          Ne(e, e.return, S);
        }
      }
      break;
    case 3:
      if ($t(t, e), rn(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Qi(t.containerInfo);
      } catch (S) {
        Ne(e, e.return, S);
      }
      break;
    case 4:
      $t(t, e), rn(e);
      break;
    case 13:
      $t(t, e), rn(e), o = e.child, o.flags & 8192 && (s = o.memoizedState !== null, o.stateNode.isHidden = s, !s || o.alternate !== null && o.alternate.memoizedState !== null || (ep = _e())), r & 4 && vm(e);
      break;
    case 22:
      if (f = n !== null && n.memoizedState !== null, e.mode & 1 ? (Ze = (u = Ze) || f, $t(t, e), Ze = u) : $t(t, e), rn(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !f && e.mode & 1) for (K = e, f = e.child; f !== null; ) {
          for (d = K = f; K !== null; ) {
            switch (h = K, p = h.child, h.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                Li(4, h, h.return);
                break;
              case 1:
                Ro(h, h.return);
                var v = h.stateNode;
                if (typeof v.componentWillUnmount == "function") {
                  r = h, n = h.return;
                  try {
                    t = r, v.props = t.memoizedProps, v.state = t.memoizedState, v.componentWillUnmount();
                  } catch (S) {
                    Ne(r, n, S);
                  }
                }
                break;
              case 5:
                Ro(h, h.return);
                break;
              case 22:
                if (h.memoizedState !== null) {
                  xm(d);
                  continue;
                }
            }
            p !== null ? (p.return = h, K = p) : xm(d);
          }
          f = f.sibling;
        }
        e: for (f = null, d = e; ; ) {
          if (d.tag === 5) {
            if (f === null) {
              f = d;
              try {
                o = d.stateNode, u ? (s = o.style, typeof s.setProperty == "function" ? s.setProperty("display", "none", "important") : s.display = "none") : (a = d.stateNode, c = d.memoizedProps.style, l = c != null && c.hasOwnProperty("display") ? c.display : null, a.style.display = vv("display", l));
              } catch (S) {
                Ne(e, e.return, S);
              }
            }
          } else if (d.tag === 6) {
            if (f === null) try {
              d.stateNode.nodeValue = u ? "" : d.memoizedProps;
            } catch (S) {
              Ne(e, e.return, S);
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
      $t(t, e), rn(e), r & 4 && vm(e);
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
          if (Hy(n)) {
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
          var s = gm(e);
          gd(e, s, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, a = gm(e);
          md(e, a, l);
          break;
        default:
          throw Error(B(161));
      }
    } catch (c) {
      Ne(e, e.return, c);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function AC(e, t, n) {
  K = e, Gy(e);
}
function Gy(e, t, n) {
  for (var r = (e.mode & 1) !== 0; K !== null; ) {
    var o = K, s = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || Ys;
      if (!l) {
        var a = o.alternate, c = a !== null && a.memoizedState !== null || Ze;
        a = Ys;
        var u = Ze;
        if (Ys = l, (Ze = c) && !u) for (K = o; K !== null; ) l = K, c = l.child, l.tag === 22 && l.memoizedState !== null ? wm(o) : c !== null ? (c.return = l, K = c) : wm(o);
        for (; s !== null; ) K = s, Gy(s), s = s.sibling;
        K = o, Ys = a, Ze = u;
      }
      ym(e);
    } else o.subtreeFlags & 8772 && s !== null ? (s.return = o, K = s) : ym(e);
  }
}
function ym(e) {
  for (; K !== null; ) {
    var t = K;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Ze || Oa(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !Ze) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : Ht(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var s = t.updateQueue;
            s !== null && nm(t, s, r);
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
              nm(t, l, n);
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
        Ze || t.flags & 512 && hd(t);
      } catch (h) {
        Ne(t, t.return, h);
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
function xm(e) {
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
function wm(e) {
  for (; K !== null; ) {
    var t = K;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            Oa(4, t);
          } catch (c) {
            Ne(t, n, c);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var o = t.return;
            try {
              r.componentDidMount();
            } catch (c) {
              Ne(t, o, c);
            }
          }
          var s = t.return;
          try {
            hd(t);
          } catch (c) {
            Ne(t, s, c);
          }
          break;
        case 5:
          var l = t.return;
          try {
            hd(t);
          } catch (c) {
            Ne(t, l, c);
          }
      }
    } catch (c) {
      Ne(t, t.return, c);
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
var OC = Math.ceil, sa = Tn.ReactCurrentDispatcher, Zf = Tn.ReactCurrentOwner, Mt = Tn.ReactCurrentBatchConfig, ce = 0, Be = null, Ie = null, Ge = 0, yt = 0, No = yr(0), Fe = 0, as = null, Vr = 0, La = 0, Jf = 0, zi = null, at = null, ep = 0, Uo = 1 / 0, xn = null, la = !1, vd = null, ir = null, qs = !1, Zn = null, aa = 0, $i = 0, yd = null, bl = -1, kl = 0;
function rt() {
  return ce & 6 ? _e() : bl !== -1 ? bl : bl = _e();
}
function sr(e) {
  return e.mode & 1 ? ce & 2 && Ge !== 0 ? Ge & -Ge : wC.transition !== null ? (kl === 0 && (kl = _v()), kl) : (e = fe, e !== 0 || (e = window.event, e = e === void 0 ? 16 : Ov(e.type)), e) : 1;
}
function Yt(e, t, n, r) {
  if (50 < $i) throw $i = 0, yd = null, Error(B(185));
  ws(e, n, r), (!(ce & 2) || e !== Be) && (e === Be && (!(ce & 2) && (La |= n), Fe === 4 && Yn(e, Ge)), ft(e, r), n === 1 && ce === 0 && !(t.mode & 1) && (Uo = _e() + 500, Ma && xr()));
}
function ft(e, t) {
  var n = e.callbackNode;
  w0(e, t);
  var r = Wl(e, e === Be ? Ge : 0);
  if (r === 0) n !== null && Ph(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Ph(n), t === 1) e.tag === 0 ? xC(Sm.bind(null, e)) : ny(Sm.bind(null, e)), mC(function() {
      !(ce & 6) && xr();
    }), n = null;
    else {
      switch (Iv(r)) {
        case 1:
          n = Ef;
          break;
        case 4:
          n = Nv;
          break;
        case 16:
          n = Ul;
          break;
        case 536870912:
          n = Pv;
          break;
        default:
          n = Ul;
      }
      n = ex(n, Ky.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Ky(e, t) {
  if (bl = -1, kl = 0, ce & 6) throw Error(B(327));
  var n = e.callbackNode;
  if (Mo() && e.callbackNode !== n) return null;
  var r = Wl(e, e === Be ? Ge : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = ca(e, r);
  else {
    t = r;
    var o = ce;
    ce |= 2;
    var s = Yy();
    (Be !== e || Ge !== t) && (xn = null, Uo = _e() + 500, Ar(e, t));
    do
      try {
        $C();
        break;
      } catch (a) {
        Xy(e, a);
      }
    while (!0);
    zf(), sa.current = s, ce = o, Ie !== null ? t = 0 : (Be = null, Ge = 0, t = Fe);
  }
  if (t !== 0) {
    if (t === 2 && (o = Wu(e), o !== 0 && (r = o, t = xd(e, o))), t === 1) throw n = as, Ar(e, 0), Yn(e, r), ft(e, _e()), n;
    if (t === 6) Yn(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !LC(o) && (t = ca(e, r), t === 2 && (s = Wu(e), s !== 0 && (r = s, t = xd(e, s))), t === 1)) throw n = as, Ar(e, 0), Yn(e, r), ft(e, _e()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(B(345));
        case 2:
          Pr(e, at, xn);
          break;
        case 3:
          if (Yn(e, r), (r & 130023424) === r && (t = ep + 500 - _e(), 10 < t)) {
            if (Wl(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              rt(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = Ju(Pr.bind(null, e, at, xn), t);
            break;
          }
          Pr(e, at, xn);
          break;
        case 4:
          if (Yn(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, o = -1; 0 < r; ) {
            var l = 31 - Xt(r);
            s = 1 << l, l = t[l], l > o && (o = l), r &= ~s;
          }
          if (r = o, r = _e() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * OC(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = Ju(Pr.bind(null, e, at, xn), r);
            break;
          }
          Pr(e, at, xn);
          break;
        case 5:
          Pr(e, at, xn);
          break;
        default:
          throw Error(B(329));
      }
    }
  }
  return ft(e, _e()), e.callbackNode === n ? Ky.bind(null, e) : null;
}
function xd(e, t) {
  var n = zi;
  return e.current.memoizedState.isDehydrated && (Ar(e, t).flags |= 256), e = ca(e, t), e !== 2 && (t = at, at = n, t !== null && wd(t)), e;
}
function wd(e) {
  at === null ? at = e : at.push.apply(at, e);
}
function LC(e) {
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
function Yn(e, t) {
  for (t &= ~Jf, t &= ~La, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - Xt(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function Sm(e) {
  if (ce & 6) throw Error(B(327));
  Mo();
  var t = Wl(e, 0);
  if (!(t & 1)) return ft(e, _e()), null;
  var n = ca(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = Wu(e);
    r !== 0 && (t = r, n = xd(e, r));
  }
  if (n === 1) throw n = as, Ar(e, 0), Yn(e, t), ft(e, _e()), n;
  if (n === 6) throw Error(B(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, Pr(e, at, xn), ft(e, _e()), null;
}
function tp(e, t) {
  var n = ce;
  ce |= 1;
  try {
    return e(t);
  } finally {
    ce = n, ce === 0 && (Uo = _e() + 500, Ma && xr());
  }
}
function Br(e) {
  Zn !== null && Zn.tag === 0 && !(ce & 6) && Mo();
  var t = ce;
  ce |= 1;
  var n = Mt.transition, r = fe;
  try {
    if (Mt.transition = null, fe = 1, e) return e();
  } finally {
    fe = r, Mt.transition = n, ce = t, !(ce & 6) && xr();
  }
}
function np() {
  yt = No.current, je(No);
}
function Ar(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, hC(n)), Ie !== null) for (n = Ie.return; n !== null; ) {
    var r = n;
    switch (Af(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && ql();
        break;
      case 3:
        Bo(), je(ut), je(et), Wf();
        break;
      case 5:
        Uf(r);
        break;
      case 4:
        Bo();
        break;
      case 13:
        je(ke);
        break;
      case 19:
        je(ke);
        break;
      case 10:
        $f(r.type._context);
        break;
      case 22:
      case 23:
        np();
    }
    n = n.return;
  }
  if (Be = e, Ie = e = lr(e.current, null), Ge = yt = t, Fe = 0, as = null, Jf = La = Vr = 0, at = zi = null, Tr !== null) {
    for (t = 0; t < Tr.length; t++) if (n = Tr[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var o = r.next, s = n.pending;
      if (s !== null) {
        var l = s.next;
        s.next = o, r.next = l;
      }
      n.pending = r;
    }
    Tr = null;
  }
  return e;
}
function Xy(e, t) {
  do {
    var n = Ie;
    try {
      if (zf(), Sl.current = ia, oa) {
        for (var r = Ee.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        oa = !1;
      }
      if ($r = 0, ze = De = Ee = null, Oi = !1, is = 0, Zf.current = null, n === null || n.return === null) {
        Fe = 1, as = t, Ie = null;
        break;
      }
      e: {
        var s = e, l = n.return, a = n, c = t;
        if (t = Ge, a.flags |= 32768, c !== null && typeof c == "object" && typeof c.then == "function") {
          var u = c, f = a, d = f.tag;
          if (!(f.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var h = f.alternate;
            h ? (f.updateQueue = h.updateQueue, f.memoizedState = h.memoizedState, f.lanes = h.lanes) : (f.updateQueue = null, f.memoizedState = null);
          }
          var p = am(l);
          if (p !== null) {
            p.flags &= -257, cm(p, l, a, s, t), p.mode & 1 && lm(s, u, t), t = p, c = u;
            var v = t.updateQueue;
            if (v === null) {
              var S = /* @__PURE__ */ new Set();
              S.add(c), t.updateQueue = S;
            } else v.add(c);
            break e;
          } else {
            if (!(t & 1)) {
              lm(s, u, t), rp();
              break e;
            }
            c = Error(B(426));
          }
        } else if (be && a.mode & 1) {
          var j = am(l);
          if (j !== null) {
            !(j.flags & 65536) && (j.flags |= 256), cm(j, l, a, s, t), Of(Ho(c, a));
            break e;
          }
        }
        s = c = Ho(c, a), Fe !== 4 && (Fe = 2), zi === null ? zi = [s] : zi.push(s), s = l;
        do {
          switch (s.tag) {
            case 3:
              s.flags |= 65536, t &= -t, s.lanes |= t;
              var g = Iy(s, c, t);
              tm(s, g);
              break e;
            case 1:
              a = c;
              var y = s.type, x = s.stateNode;
              if (!(s.flags & 128) && (typeof y.getDerivedStateFromError == "function" || x !== null && typeof x.componentDidCatch == "function" && (ir === null || !ir.has(x)))) {
                s.flags |= 65536, t &= -t, s.lanes |= t;
                var C = Dy(s, a, t);
                tm(s, C);
                break e;
              }
          }
          s = s.return;
        } while (s !== null);
      }
      Qy(n);
    } catch (b) {
      t = b, Ie === n && n !== null && (Ie = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Yy() {
  var e = sa.current;
  return sa.current = ia, e === null ? ia : e;
}
function rp() {
  (Fe === 0 || Fe === 3 || Fe === 2) && (Fe = 4), Be === null || !(Vr & 268435455) && !(La & 268435455) || Yn(Be, Ge);
}
function ca(e, t) {
  var n = ce;
  ce |= 2;
  var r = Yy();
  (Be !== e || Ge !== t) && (xn = null, Ar(e, t));
  do
    try {
      zC();
      break;
    } catch (o) {
      Xy(e, o);
    }
  while (!0);
  if (zf(), ce = n, sa.current = r, Ie !== null) throw Error(B(261));
  return Be = null, Ge = 0, Fe;
}
function zC() {
  for (; Ie !== null; ) qy(Ie);
}
function $C() {
  for (; Ie !== null && !d0(); ) qy(Ie);
}
function qy(e) {
  var t = Jy(e.alternate, e, yt);
  e.memoizedProps = e.pendingProps, t === null ? Qy(e) : Ie = t, Zf.current = null;
}
function Qy(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = TC(n, t), n !== null) {
        n.flags &= 32767, Ie = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Fe = 6, Ie = null;
        return;
      }
    } else if (n = DC(n, t, yt), n !== null) {
      Ie = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      Ie = t;
      return;
    }
    Ie = t = e;
  } while (t !== null);
  Fe === 0 && (Fe = 5);
}
function Pr(e, t, n) {
  var r = fe, o = Mt.transition;
  try {
    Mt.transition = null, fe = 1, VC(e, t, n, r);
  } finally {
    Mt.transition = o, fe = r;
  }
  return null;
}
function VC(e, t, n, r) {
  do
    Mo();
  while (Zn !== null);
  if (ce & 6) throw Error(B(327));
  n = e.finishedWork;
  var o = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(B(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var s = n.lanes | n.childLanes;
  if (S0(e, s), e === Be && (Ie = Be = null, Ge = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || qs || (qs = !0, ex(Ul, function() {
    return Mo(), null;
  })), s = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || s) {
    s = Mt.transition, Mt.transition = null;
    var l = fe;
    fe = 1;
    var a = ce;
    ce |= 4, Zf.current = null, FC(e, n), Wy(n, e), lC(Qu), Gl = !!qu, Qu = qu = null, e.current = n, AC(n), f0(), ce = a, fe = l, Mt.transition = s;
  } else e.current = n;
  if (qs && (qs = !1, Zn = e, aa = o), s = e.pendingLanes, s === 0 && (ir = null), m0(n.stateNode), ft(e, _e()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (la) throw la = !1, e = vd, vd = null, e;
  return aa & 1 && e.tag !== 0 && Mo(), s = e.pendingLanes, s & 1 ? e === yd ? $i++ : ($i = 0, yd = e) : $i = 0, xr(), null;
}
function Mo() {
  if (Zn !== null) {
    var e = Iv(aa), t = Mt.transition, n = fe;
    try {
      if (Mt.transition = null, fe = 16 > e ? 16 : e, Zn === null) var r = !1;
      else {
        if (e = Zn, Zn = null, aa = 0, ce & 6) throw Error(B(331));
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
                    var h = f.sibling, p = f.return;
                    if (By(f), f === u) {
                      K = null;
                      break;
                    }
                    if (h !== null) {
                      h.return = p, K = h;
                      break;
                    }
                    K = p;
                  }
                }
              }
              var v = s.alternate;
              if (v !== null) {
                var S = v.child;
                if (S !== null) {
                  v.child = null;
                  do {
                    var j = S.sibling;
                    S.sibling = null, S = j;
                  } while (S !== null);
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
            var g = s.sibling;
            if (g !== null) {
              g.return = s.return, K = g;
              break e;
            }
            K = s.return;
          }
        }
        var y = e.current;
        for (K = y; K !== null; ) {
          l = K;
          var x = l.child;
          if (l.subtreeFlags & 2064 && x !== null) x.return = l, K = x;
          else e: for (l = y; K !== null; ) {
            if (a = K, a.flags & 2048) try {
              switch (a.tag) {
                case 0:
                case 11:
                case 15:
                  Oa(9, a);
              }
            } catch (b) {
              Ne(a, a.return, b);
            }
            if (a === l) {
              K = null;
              break e;
            }
            var C = a.sibling;
            if (C !== null) {
              C.return = a.return, K = C;
              break e;
            }
            K = a.return;
          }
        }
        if (ce = o, xr(), un && typeof un.onPostCommitFiberRoot == "function") try {
          un.onPostCommitFiberRoot(Pa, e);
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
function jm(e, t, n) {
  t = Ho(n, t), t = Iy(e, t, 1), e = or(e, t, 1), t = rt(), e !== null && (ws(e, 1, t), ft(e, t));
}
function Ne(e, t, n) {
  if (e.tag === 3) jm(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      jm(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (ir === null || !ir.has(r))) {
        e = Ho(n, e), e = Dy(t, e, 1), t = or(t, e, 1), e = rt(), t !== null && (ws(t, 1, e), ft(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function BC(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = rt(), e.pingedLanes |= e.suspendedLanes & n, Be === e && (Ge & n) === n && (Fe === 4 || Fe === 3 && (Ge & 130023424) === Ge && 500 > _e() - ep ? Ar(e, 0) : Jf |= n), ft(e, t);
}
function Zy(e, t) {
  t === 0 && (e.mode & 1 ? (t = $s, $s <<= 1, !($s & 130023424) && ($s = 4194304)) : t = 1);
  var n = rt();
  e = Rn(e, t), e !== null && (ws(e, t, n), ft(e, n));
}
function HC(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), Zy(e, n);
}
function UC(e, t) {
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
  r !== null && r.delete(t), Zy(e, n);
}
var Jy;
Jy = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || ut.current) ct = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return ct = !1, IC(e, t, n);
    ct = !!(e.flags & 131072);
  }
  else ct = !1, be && t.flags & 1048576 && ry(t, Jl, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      Cl(e, t), e = t.pendingProps;
      var o = zo(t, et.current);
      To(t, n), o = Kf(null, t, r, e, o, n);
      var s = Xf();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, dt(r) ? (s = !0, Ql(t)) : s = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Bf(t), o.updater = Aa, t.stateNode = o, o._reactInternals = t, sd(t, r, e, n), t = cd(null, t, r, !0, s, n)) : (t.tag = 0, be && s && Ff(t), nt(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch (Cl(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = GC(r), e = Ht(r, e), o) {
          case 0:
            t = ad(null, t, r, e, n);
            break e;
          case 1:
            t = fm(null, t, r, e, n);
            break e;
          case 11:
            t = um(null, t, r, e, n);
            break e;
          case 14:
            t = dm(null, t, r, Ht(r.type, e), n);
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
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), ad(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), fm(e, t, r, o, n);
    case 3:
      e: {
        if (Ay(t), e === null) throw Error(B(387));
        r = t.pendingProps, s = t.memoizedState, o = s.element, cy(e, t), na(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, s.isDehydrated) if (s = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = s, t.memoizedState = s, t.flags & 256) {
          o = Ho(Error(B(423)), t), t = pm(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Ho(Error(B(424)), t), t = pm(e, t, r, n, o);
          break e;
        } else for (wt = rr(t.stateNode.containerInfo.firstChild), St = t, be = !0, Gt = null, n = ly(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if ($o(), r === o) {
            t = Nn(e, t, n);
            break e;
          }
          nt(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return uy(t), e === null && rd(t), r = t.type, o = t.pendingProps, s = e !== null ? e.memoizedProps : null, l = o.children, Zu(r, o) ? l = null : s !== null && Zu(r, s) && (t.flags |= 32), Fy(e, t), nt(e, t, l, n), t.child;
    case 6:
      return e === null && rd(t), null;
    case 13:
      return Oy(e, t, n);
    case 4:
      return Hf(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Vo(t, null, r, n) : nt(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), um(e, t, r, o, n);
    case 7:
      return nt(e, t, t.pendingProps, n), t.child;
    case 8:
      return nt(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return nt(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, s = t.memoizedProps, l = o.value, xe(ea, r._currentValue), r._currentValue = l, s !== null) if (Qt(s.value, l)) {
          if (s.children === o.children && !ut.current) {
            t = Nn(e, t, n);
            break e;
          }
        } else for (s = t.child, s !== null && (s.return = t); s !== null; ) {
          var a = s.dependencies;
          if (a !== null) {
            l = s.child;
            for (var c = a.firstContext; c !== null; ) {
              if (c.context === r) {
                if (s.tag === 1) {
                  c = bn(-1, n & -n), c.tag = 2;
                  var u = s.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var f = u.pending;
                    f === null ? c.next = c : (c.next = f.next, f.next = c), u.pending = c;
                  }
                }
                s.lanes |= n, c = s.alternate, c !== null && (c.lanes |= n), od(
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
            l.lanes |= n, a = l.alternate, a !== null && (a.lanes |= n), od(l, n, t), l = s.sibling;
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
      return o = t.type, r = t.pendingProps.children, To(t, n), o = Ft(o), r = r(o), t.flags |= 1, nt(e, t, r, n), t.child;
    case 14:
      return r = t.type, o = Ht(r, t.pendingProps), o = Ht(r.type, o), dm(e, t, r, o, n);
    case 15:
      return Ty(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), Cl(e, t), t.tag = 1, dt(r) ? (e = !0, Ql(t)) : e = !1, To(t, n), _y(t, r, o), sd(t, r, o, n), cd(null, t, r, !0, e, n);
    case 19:
      return Ly(e, t, n);
    case 22:
      return My(e, t, n);
  }
  throw Error(B(156, t.tag));
};
function ex(e, t) {
  return Rv(e, t);
}
function WC(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Dt(e, t, n, r) {
  return new WC(e, t, n, r);
}
function op(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function GC(e) {
  if (typeof e == "function") return op(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === Cf) return 11;
    if (e === bf) return 14;
  }
  return 2;
}
function lr(e, t) {
  var n = e.alternate;
  return n === null ? (n = Dt(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function El(e, t, n, r, o, s) {
  var l = 2;
  if (r = e, typeof e == "function") op(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case yo:
      return Or(n.children, o, s, t);
    case jf:
      l = 8, o |= 8;
      break;
    case _u:
      return e = Dt(12, n, t, o | 2), e.elementType = _u, e.lanes = s, e;
    case Iu:
      return e = Dt(13, n, t, o), e.elementType = Iu, e.lanes = s, e;
    case Du:
      return e = Dt(19, n, t, o), e.elementType = Du, e.lanes = s, e;
    case uv:
      return za(n, o, s, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case av:
          l = 10;
          break e;
        case cv:
          l = 9;
          break e;
        case Cf:
          l = 11;
          break e;
        case bf:
          l = 14;
          break e;
        case Un:
          l = 16, r = null;
          break e;
      }
      throw Error(B(130, e == null ? e : typeof e, ""));
  }
  return t = Dt(l, n, t, o), t.elementType = e, t.type = r, t.lanes = s, t;
}
function Or(e, t, n, r) {
  return e = Dt(7, e, r, t), e.lanes = n, e;
}
function za(e, t, n, r) {
  return e = Dt(22, e, r, t), e.elementType = uv, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function Bc(e, t, n) {
  return e = Dt(6, e, null, t), e.lanes = n, e;
}
function Hc(e, t, n) {
  return t = Dt(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function KC(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = Cc(0), this.expirationTimes = Cc(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Cc(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function ip(e, t, n, r, o, s, l, a, c) {
  return e = new KC(e, t, n, a, c), t === 1 ? (t = 1, s === !0 && (t |= 8)) : t = 0, s = Dt(3, null, null, t), e.current = s, s.stateNode = e, s.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Bf(s), e;
}
function XC(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: vo, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function tx(e) {
  if (!e) return fr;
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
    if (dt(n)) return ty(e, n, t);
  }
  return t;
}
function nx(e, t, n, r, o, s, l, a, c) {
  return e = ip(n, r, !0, e, o, s, l, a, c), e.context = tx(null), n = e.current, r = rt(), o = sr(n), s = bn(r, o), s.callback = t ?? null, or(n, s, o), e.current.lanes = o, ws(e, o, r), ft(e, r), e;
}
function $a(e, t, n, r) {
  var o = t.current, s = rt(), l = sr(o);
  return n = tx(n), t.context === null ? t.context = n : t.pendingContext = n, t = bn(s, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = or(o, t, l), e !== null && (Yt(e, o, l, s), wl(e, o, l)), l;
}
function ua(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function Cm(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function sp(e, t) {
  Cm(e, t), (e = e.alternate) && Cm(e, t);
}
function YC() {
  return null;
}
var rx = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function lp(e) {
  this._internalRoot = e;
}
Va.prototype.render = lp.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(B(409));
  $a(e, t, null, null);
};
Va.prototype.unmount = lp.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Br(function() {
      $a(null, e, null, null);
    }), t[En] = null;
  }
};
function Va(e) {
  this._internalRoot = e;
}
Va.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = Mv();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < Xn.length && t !== 0 && t < Xn[n].priority; n++) ;
    Xn.splice(n, 0, e), n === 0 && Av(e);
  }
};
function ap(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ba(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function bm() {
}
function qC(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var s = r;
      r = function() {
        var u = ua(l);
        s.call(u);
      };
    }
    var l = nx(t, r, e, 0, null, !1, !1, "", bm);
    return e._reactRootContainer = l, e[En] = l.current, es(e.nodeType === 8 ? e.parentNode : e), Br(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var a = r;
    r = function() {
      var u = ua(c);
      a.call(u);
    };
  }
  var c = ip(e, 0, !1, null, null, !1, !1, "", bm);
  return e._reactRootContainer = c, e[En] = c.current, es(e.nodeType === 8 ? e.parentNode : e), Br(function() {
    $a(t, c, n, r);
  }), c;
}
function Ha(e, t, n, r, o) {
  var s = n._reactRootContainer;
  if (s) {
    var l = s;
    if (typeof o == "function") {
      var a = o;
      o = function() {
        var c = ua(l);
        a.call(c);
      };
    }
    $a(t, l, e, o);
  } else l = qC(n, t, e, o, r);
  return ua(l);
}
Dv = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = _i(t.pendingLanes);
        n !== 0 && (Rf(t, n | 1), ft(t, _e()), !(ce & 6) && (Uo = _e() + 500, xr()));
      }
      break;
    case 13:
      Br(function() {
        var r = Rn(e, 1);
        if (r !== null) {
          var o = rt();
          Yt(r, e, 1, o);
        }
      }), sp(e, 1);
  }
};
Nf = function(e) {
  if (e.tag === 13) {
    var t = Rn(e, 134217728);
    if (t !== null) {
      var n = rt();
      Yt(t, e, 134217728, n);
    }
    sp(e, 134217728);
  }
};
Tv = function(e) {
  if (e.tag === 13) {
    var t = sr(e), n = Rn(e, t);
    if (n !== null) {
      var r = rt();
      Yt(n, e, t, r);
    }
    sp(e, t);
  }
};
Mv = function() {
  return fe;
};
Fv = function(e, t) {
  var n = fe;
  try {
    return fe = e, t();
  } finally {
    fe = n;
  }
};
Bu = function(e, t, n) {
  switch (t) {
    case "input":
      if (Fu(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Ta(r);
            if (!o) throw Error(B(90));
            fv(r), Fu(r, o);
          }
        }
      }
      break;
    case "textarea":
      hv(e, n);
      break;
    case "select":
      t = n.value, t != null && Po(e, !!n.multiple, t, !1);
  }
};
Sv = tp;
jv = Br;
var QC = { usingClientEntryPoint: !1, Events: [js, jo, Ta, xv, wv, tp] }, gi = { findFiberByHostInstance: Dr, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, ZC = { bundleType: gi.bundleType, version: gi.version, rendererPackageName: gi.rendererPackageName, rendererConfig: gi.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Tn.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = kv(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: gi.findFiberByHostInstance || YC, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Qs = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Qs.isDisabled && Qs.supportsFiber) try {
    Pa = Qs.inject(ZC), un = Qs;
  } catch {
  }
}
bt.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = QC;
bt.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!ap(t)) throw Error(B(200));
  return XC(e, t, null, n);
};
bt.createRoot = function(e, t) {
  if (!ap(e)) throw Error(B(299));
  var n = !1, r = "", o = rx;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = ip(e, 1, !1, null, null, n, !1, r, o), e[En] = t.current, es(e.nodeType === 8 ? e.parentNode : e), new lp(t);
};
bt.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(B(188)) : (e = Object.keys(e).join(","), Error(B(268, e)));
  return e = kv(t), e = e === null ? null : e.stateNode, e;
};
bt.flushSync = function(e) {
  return Br(e);
};
bt.hydrate = function(e, t, n) {
  if (!Ba(t)) throw Error(B(200));
  return Ha(null, e, t, !0, n);
};
bt.hydrateRoot = function(e, t, n) {
  if (!ap(e)) throw Error(B(405));
  var r = n != null && n.hydratedSources || null, o = !1, s = "", l = rx;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (s = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = nx(t, null, e, 1, n ?? null, o, !1, s, l), e[En] = t.current, es(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
    n,
    o
  );
  return new Va(t);
};
bt.render = function(e, t, n) {
  if (!Ba(t)) throw Error(B(200));
  return Ha(null, e, t, !1, n);
};
bt.unmountComponentAtNode = function(e) {
  if (!Ba(e)) throw Error(B(40));
  return e._reactRootContainer ? (Br(function() {
    Ha(null, null, e, !1, function() {
      e._reactRootContainer = null, e[En] = null;
    });
  }), !0) : !1;
};
bt.unstable_batchedUpdates = tp;
bt.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ba(n)) throw Error(B(200));
  if (e == null || e._reactInternals === void 0) throw Error(B(38));
  return Ha(e, t, n, !1, r);
};
bt.version = "18.3.1-next-f1338f8080-20240426";
function ox() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(ox);
    } catch (e) {
      console.error(e);
    }
}
ox(), ov.exports = bt;
var Tt = ov.exports, ix = !!(typeof window < "u" && window.document && window.document.createElement), JC = Object.defineProperty, Jo = (e, t) => JC(e, "name", { value: t, configurable: !0 });
function ve(e, t, { checkForDefaultPrevented: n = !0 } = {}) {
  return /* @__PURE__ */ Jo(function(o) {
    if (e == null || e(o), n === !1 || !o || !o.defaultPrevented)
      return t == null ? void 0 : t(o);
  }, "handleEvent");
}
Jo(ve, "composeEventHandlers");
function eb(e) {
  var t;
  if (!ix)
    throw new Error("Cannot access window outside of the DOM");
  return ((t = e == null ? void 0 : e.ownerDocument) == null ? void 0 : t.defaultView) ?? window;
}
Jo(eb, "getOwnerWindow");
function Sd(e) {
  if (!ix)
    throw new Error("Cannot access document outside of the DOM");
  return (e == null ? void 0 : e.ownerDocument) ?? document;
}
Jo(Sd, "getOwnerDocument");
function sx(e, t = !1) {
  const { activeElement: n } = Sd(e);
  if (!(n != null && n.nodeName))
    return null;
  if (lx(n) && n.contentDocument)
    return sx(n.contentDocument.body, t);
  if (t) {
    const r = n.getAttribute("aria-activedescendant");
    if (r) {
      const o = Sd(n).getElementById(r);
      if (o)
        return o;
    }
  }
  return n;
}
Jo(sx, "getActiveElement");
function lx(e) {
  return e.tagName === "IFRAME";
}
Jo(lx, "isFrame");
var tb = Object.defineProperty, It = (e, t) => tb(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function nb(e, t) {
  const n = m.createContext(t);
  n.displayName = e + "Context";
  const r = /* @__PURE__ */ It((s) => {
    const { children: l, ...a } = s, c = m.useMemo(() => a, Object.values(a));
    return /* @__PURE__ */ i.jsx(n.Provider, { value: c, children: l });
  }, "Provider");
  r.displayName = e + "Provider";
  function o(s, l = {}) {
    const { optional: a = !1 } = l, c = m.useContext(n);
    if (c) return c;
    if (t !== void 0) return t;
    if (!a)
      throw new Error(`\`${s}\` must be used within \`${e}\``);
  }
  return It(o, "useContext"), [r, o];
}
It(nb, "createContext");
// @__NO_SIDE_EFFECTS__
function wr(e, t = []) {
  let n = [];
  function r(s, l) {
    const a = m.createContext(l);
    a.displayName = s + "Context";
    const c = n.length;
    n = [...n, l];
    const u = /* @__PURE__ */ It((d) => {
      var g;
      const { scope: h, children: p, ...v } = d, S = ((g = h == null ? void 0 : h[e]) == null ? void 0 : g[c]) || a, j = m.useMemo(() => v, Object.values(v));
      return /* @__PURE__ */ i.jsx(S.Provider, { value: j, children: p });
    }, "Provider");
    u.displayName = s + "Provider";
    function f(d, h, p = {}) {
      var g;
      const { optional: v = !1 } = p, S = ((g = h == null ? void 0 : h[e]) == null ? void 0 : g[c]) || a, j = m.useContext(S);
      if (j) return j;
      if (l !== void 0) return l;
      if (!v)
        throw new Error(`\`${d}\` must be used within \`${s}\``);
    }
    return It(f, "useContext"), [u, f];
  }
  It(r, "createContext");
  const o = /* @__PURE__ */ It(() => {
    const s = n.map((l) => m.createContext(l));
    return /* @__PURE__ */ It(function(a) {
      const c = (a == null ? void 0 : a[e]) || s;
      return m.useMemo(
        () => ({ [`__scope${e}`]: { ...a, [e]: c } }),
        [a, c]
      );
    }, "useScope");
  }, "createScope");
  return o.scopeName = e, [r, ax(o, ...t)];
}
It(wr, "createContextScope");
function ax(...e) {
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
      return m.useMemo(() => ({ [`__scope${t.scopeName}`]: l }), [l]);
    }, "useComposedScopes");
  }, "createScope");
  return n.scopeName = t.scopeName, n;
}
It(ax, "composeContextScopes");
var rb = Object.defineProperty, cp = (e, t) => rb(e, "name", { value: t, configurable: !0 });
function jd(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
cp(jd, "setRef");
function Hr(...e) {
  return (t) => {
    let n = !1;
    const r = e.map((o) => {
      const s = jd(o, t);
      return !n && typeof s == "function" && (n = !0), s;
    });
    if (n)
      return () => {
        for (let o = 0; o < r.length; o++) {
          const s = r[o];
          typeof s == "function" ? s() : jd(e[o], null);
        }
      };
  };
}
cp(Hr, "composeRefs");
function we(...e) {
  return m.useCallback(Hr(...e), e);
}
cp(we, "useComposedRefs");
var ob = Object.defineProperty, cx = (e, t) => ob(e, "name", { value: t, configurable: !0 });
function ib(e) {
  return !(!e || {}.toString.call(e) !== "[object Function]");
}
cx(ib, "isFunction");
function ux(e) {
  return typeof e == "object" && e !== null && "then" in e;
}
cx(ux, "isPromiseLike");
var sb = Object.defineProperty, dx = (e, t) => sb(e, "name", { value: t, configurable: !0 }), km = hn[" use ".trim().toString()], lb = Symbol.for("react.lazy");
function up(e) {
  return e != null && typeof e == "object" && "$$typeof" in e && e.$$typeof === lb && "_payload" in e && ux(e._payload);
}
dx(up, "isLazyComponent");
function fx(e) {
  let t = e;
  for (; up(t) && typeof km == "function"; )
    t = km(t._payload);
  return t;
}
dx(fx, "useUnwrappedLazy");
var ab = Object.defineProperty, mn = (e, t) => ab(e, "name", { value: t, configurable: !0 }), Em = hn[" use ".trim().toString()];
// @__NO_SIDE_EFFECTS__
function Pn(e) {
  const t = m.forwardRef((n, r) => {
    let { children: o, ...s } = n, l = null, a = !1;
    const c = [];
    o = fx(o), m.Children.forEach(o, (h) => {
      var p;
      if (gx(h)) {
        a = !0;
        const v = h;
        let S = "child" in v.props ? v.props.child : v.props.children;
        for (; up(S) && typeof Em == "function"; )
          S = Em(S._payload);
        l = ub(v, S), c.push((p = l == null ? void 0 : l.props) == null ? void 0 : p.children);
      } else
        c.push(h);
    }), l ? l = m.cloneElement(l, void 0, c) : (
      // A `Slottable` was found but it didn't resolve to a single element (e.g.
      // it wrapped multiple elements, text, or a render-prop `child` that
      // wasn't an element). Don't fall back to treating the `Slottable` wrapper
      // itself as the slot target — throw a descriptive error below instead.
      !a && m.Children.count(o) === 1 && m.isValidElement(o) && (l = o)
    );
    const u = l ? mx(l) : void 0, f = we(r, u);
    if (!l) {
      if (o || o === 0)
        throw new Error(
          a ? fb(e) : db(e)
        );
      return o;
    }
    const d = hx(s, l.props ?? {});
    return l.type !== m.Fragment && (d.ref = r ? f : u), m.cloneElement(l, d);
  });
  return t.displayName = `${e}.Slot`, t;
}
mn(Pn, "createSlot");
var px = Symbol.for("radix.slottable");
// @__NO_SIDE_EFFECTS__
function cb(e) {
  const t = /* @__PURE__ */ mn((n) => "child" in n ? n.children(n.child) : n.children, "Slottable");
  return t.displayName = `${e}.Slottable`, t.__radixId = px, t;
}
mn(cb, "createSlottable");
var ub = /* @__PURE__ */ mn((e, t) => "child" in e.props ? m.isValidElement(t) ? m.cloneElement(t, void 0, e.props.children(t.props.children)) : null : m.isValidElement(t) ? t : null, "getSlottableElementFromSlottable");
function hx(e, t) {
  const n = { ...t };
  for (const r in t) {
    const o = e[r], s = t[r];
    /^on[A-Z]/.test(r) ? o && s ? n[r] = (...a) => {
      const c = s(...a);
      return o(...a), c;
    } : o && (n[r] = o) : r === "style" ? n[r] = { ...o, ...s } : r === "className" ? n[r] = [o, s].filter(Boolean).join(" ") : r === "aria-describedby" && (n[r] = vx(s, o));
  }
  return { ...e, ...n };
}
mn(hx, "mergeProps");
function mx(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
mn(mx, "getElementRef");
function gx(e) {
  return m.isValidElement(e) && typeof e.type == "function" && "__radixId" in e.type && e.type.__radixId === px;
}
mn(gx, "isSlottable");
function vx(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
mn(vx, "concatAriaDescribedby");
var db = /* @__PURE__ */ mn((e) => `${e} failed to slot onto its children. Expected a single React element child or \`Slottable\`.`, "createSlotError"), fb = /* @__PURE__ */ mn((e) => `${e} failed to slot onto its \`Slottable\`. Expected \`Slottable\` to receive a single React element child.`, "createSlottableError"), Ve = globalThis != null && globalThis.document ? m.useLayoutEffect : () => {
}, pb = Object.defineProperty, Me = (e, t) => pb(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function yx(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ wr(t), [o, s] = n(
    t,
    { collectionRef: { current: null }, itemMap: /* @__PURE__ */ new Map() }
  ), l = /* @__PURE__ */ Me((S) => {
    const { scope: j, children: g } = S, y = m.useRef(null), x = m.useRef(/* @__PURE__ */ new Map()).current;
    return /* @__PURE__ */ i.jsx(o, { scope: j, itemMap: x, collectionRef: y, children: g });
  }, "CollectionProvider");
  l.displayName = t;
  const a = e + "CollectionSlot", c = /* @__PURE__ */ Pn(a), u = m.forwardRef(
    (S, j) => {
      const { scope: g, children: y } = S, x = s(a, g), C = we(j, x.collectionRef);
      return /* @__PURE__ */ i.jsx(c, { ref: C, children: y });
    }
  );
  u.displayName = a;
  const f = e + "CollectionItemSlot", d = "data-radix-collection-item", h = /* @__PURE__ */ Pn(f), p = m.forwardRef(
    (S, j) => {
      const { scope: g, children: y, ...x } = S, C = m.useRef(null), b = we(j, C), E = s(f, g);
      return m.useEffect(() => (E.itemMap.set(C, { ref: C, ...x }), () => void E.itemMap.delete(C))), /* @__PURE__ */ i.jsx(h, { [d]: "", ref: b, children: y });
    }
  );
  p.displayName = f;
  function v(S) {
    const j = s(e + "CollectionConsumer", S);
    return m.useCallback(() => {
      const y = j.collectionRef.current;
      if (!y) return [];
      const x = Array.from(y.querySelectorAll(`[${d}]`));
      return Array.from(j.itemMap.values()).sort(
        (E, k) => x.indexOf(E.ref.current) - x.indexOf(k.ref.current)
      );
    }, [j.collectionRef, j.itemMap]);
  }
  return Me(v, "useCollection"), [
    { Provider: l, Slot: u, ItemSlot: p },
    v,
    r
  ];
}
Me(yx, "createCollection");
var Rm = /* @__PURE__ */ new WeakMap(), Pe, xt, Zs = (xt = class extends Map {
  constructor(n) {
    super(n);
    gh(this, Pe);
    vc(this, Pe, [...super.keys()]), Rm.set(this, !0);
  }
  set(n, r) {
    return Rm.get(this) && !this.has(n) && Ue(this, Pe).push(n), super.set(n, r), this;
  }
  /**
   * Sets a key-value pair so that it ends up at the given index.
   * - Existing keys are moved
   * - Negative indices count from the end of the resulting dictionary, so
   *   inserting at -1 makes the item the last one, -2 the second to last, etc.
   * - Out-of-range indices are clamped
   */
  insert(n, r, o) {
    const s = this.has(r), l = s ? this.size : this.size + 1, a = dp(n), c = a >= 0 ? Math.min(a, l - 1) : Math.max(l + a, 0);
    if (s ? Ue(this, Pe).indexOf(r) === c : c === this.size)
      return this.set(r, o), this;
    const u = Ue(this, Pe).filter((d) => d !== r);
    u.splice(c, 0, r);
    const f = u.map((d) => [
      d,
      d === r ? o : this.get(d)
    ]);
    this.clear();
    for (const [d, h] of f)
      this.set(d, h);
    return this;
  }
  with(n, r, o) {
    const s = new xt(this);
    return s.insert(n, r, o), s;
  }
  before(n) {
    const r = Ue(this, Pe).indexOf(n) - 1;
    if (!(r < 0))
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position before the given key.
   */
  setBefore(n, r, o) {
    const s = Ue(this, Pe).indexOf(n);
    if (s === -1)
      return this;
    const l = Ue(this, Pe).indexOf(r), a = l !== -1 && l < s ? s - 1 : s;
    return this.insert(a, r, o);
  }
  after(n) {
    let r = Ue(this, Pe).indexOf(n);
    if (r = r === -1 || r === this.size - 1 ? -1 : r + 1, r !== -1)
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position after the given key.
   */
  setAfter(n, r, o) {
    const s = Ue(this, Pe).indexOf(n);
    if (s === -1)
      return this;
    const l = Ue(this, Pe).indexOf(r), a = l !== -1 && l <= s ? s : s + 1;
    return this.insert(a, r, o);
  }
  first() {
    return this.entryAt(0);
  }
  last() {
    return this.entryAt(-1);
  }
  clear() {
    return vc(this, Pe, []), super.clear();
  }
  delete(n) {
    const r = super.delete(n);
    return r && Ue(this, Pe).splice(Ue(this, Pe).indexOf(n), 1), r;
  }
  deleteAt(n) {
    const r = this.keyAt(n);
    return r !== void 0 ? this.delete(r) : !1;
  }
  at(n) {
    const r = Rl(Ue(this, Pe), n);
    if (r !== void 0)
      return this.get(r);
  }
  entryAt(n) {
    const r = Rl(Ue(this, Pe), n);
    if (r !== void 0)
      return [r, this.get(r)];
  }
  indexOf(n) {
    return Ue(this, Pe).indexOf(n);
  }
  keyAt(n) {
    return Rl(Ue(this, Pe), n);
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
    return new xt(o);
  }
  map(n, r) {
    const o = [];
    let s = 0;
    for (const l of this)
      o.push([l[0], Reflect.apply(n, r, [l, s, this])]), s++;
    return new xt(o);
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
    return new xt(r);
  }
  toReversed() {
    const n = new xt();
    for (let r = this.size - 1; r >= 0; r--) {
      const o = this.keyAt(r), s = this.get(o);
      n.set(o, s);
    }
    return n;
  }
  toSpliced(...n) {
    const r = [...this.entries()];
    return r.splice(...n), new xt(r);
  }
  slice(n, r) {
    const o = new xt();
    for (const s of Ue(this, Pe).slice(n, r))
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
}, Pe = new WeakMap(), Me(xt, "OrderedDict"), xt);
function Rl(e, t) {
  if ("at" in Array.prototype)
    return Array.prototype.at.call(e, t);
  const n = xx(e, t);
  return n === -1 ? void 0 : e[n];
}
Me(Rl, "at");
function xx(e, t) {
  const n = e.length, r = dp(t), o = r >= 0 ? r : n + r;
  return o < 0 || o >= n ? -1 : o;
}
Me(xx, "toSafeIndex");
function dp(e) {
  return e !== e || e === 0 ? 0 : Math.trunc(e);
}
Me(dp, "toSafeInteger");
// @__NO_SIDE_EFFECTS__
function hb(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ wr(t), [o, s] = n(t);
  o.displayName = e + "CollectionStableContextProvider";
  const [l, a] = n(t);
  l.displayName = e + "CollectionStatefulContextProvider";
  const c = /* @__PURE__ */ Me(({ state: E, ...k }) => E ? /* @__PURE__ */ i.jsx(f, { ...k, state: E }) : /* @__PURE__ */ i.jsx(u, { ...k }), "CollectionProvider");
  c.displayName = t;
  const u = /* @__PURE__ */ Me((E) => {
    const k = y();
    return /* @__PURE__ */ i.jsx(f, { ...E, state: k });
  }, "CollectionInit");
  u.displayName = e + "CollectionInit";
  const f = /* @__PURE__ */ Me((E) => {
    const { scope: k, children: w, state: M } = E, N = m.useRef(null), [T, z] = m.useState(
      null
    ), P = we(N, z), [R, _] = M, L = m.useRef(
      new Zs()
    ), O = m.useCallback(() => {
      const D = L.current;
      return jx(D) || D.sort(Nl), D;
    }, []);
    return m.useEffect(() => {
      if (!T)
        return;
      const D = Cx(() => {
        _((A) => {
          const I = A.toSorted(Nl);
          return I.some(([F], V) => A.keyAt(V) !== F) ? I : A;
        });
      });
      return D.observe(T, {
        childList: !0,
        subtree: !0
      }), () => {
        D.disconnect();
      };
    }, [T, _]), /* @__PURE__ */ i.jsx(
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
            collectionElement: T,
            collection: R,
            children: w
          }
        )
      }
    );
  }, "CollectionProviderImpl");
  f.displayName = e + "CollectionProviderImpl";
  const d = e + "CollectionSlot", h = /* @__PURE__ */ Pn(d), p = m.forwardRef(
    (E, k) => {
      const { scope: w, children: M } = E, N = s(d, w), T = we(k, N.collectionElementRef);
      return /* @__PURE__ */ i.jsx(h, { ref: T, children: M });
    }
  );
  p.displayName = d;
  const v = e + "CollectionItemSlot", S = "data-radix-collection-item", j = /* @__PURE__ */ Pn(v), g = m.forwardRef(
    (E, k) => {
      const { scope: w, children: M, ...N } = E, T = m.useRef(null), z = s(v, w), { setCollection: P, registryRef: R } = z, _ = m.useRef(N);
      wx(_.current, N) || (_.current = N);
      const L = _.current, O = m.useCallback(
        (I) => {
          const $ = R.current;
          I ? $.set(I, {
            ..._.current,
            element: I
          }) : T.current && $.delete(T.current);
        },
        [R]
      ), D = we(k, O, T);
      Ve(() => {
        const I = T.current, $ = R.current;
        I && $.has(I) && $.set(I, { ...L, element: I });
      }, [L, R]);
      const A = m.useRef(null);
      return m.useEffect(() => {
        const I = T.current, $ = A.current;
        (($ == null ? void 0 : $.element) ?? null) === I && (!I || ($ == null ? void 0 : $.itemData) === L) || (A.current = I ? { element: I, itemData: L } : null, P((F) => {
          const V = new Zs(F);
          return $ && $.element !== I && V.delete($.element), I && V.set(I, { ...L, element: I }), V.sort(Nl);
        }));
      }), m.useEffect(() => () => {
        const I = A.current;
        A.current = null, I && P(($) => {
          if (!$.has(I.element))
            return $;
          const F = new Zs($);
          return F.delete(I.element), F;
        });
      }, [P]), /* @__PURE__ */ i.jsx(j, { [S]: "", ref: D, children: M });
    }
  );
  g.displayName = v;
  function y() {
    return m.useState(new Zs());
  }
  Me(y, "useInitCollection");
  function x(E) {
    const { collection: k } = a(e + "CollectionConsumer", E);
    return k;
  }
  Me(x, "useCollection");
  function C(E) {
    const { getCollection: k } = s(e + "CollectionConsumer", E);
    return k;
  }
  return Me(C, "useGetCollection"), [
    { Provider: c, Slot: p, ItemSlot: g },
    {
      createCollectionScope: r,
      useCollection: x,
      useGetCollection: C,
      useInitCollection: y
    }
  ];
}
Me(hb, "createCollection");
function wx(e, t) {
  if (e === t) return !0;
  if (typeof e != "object" || typeof t != "object" || e == null || t == null) return !1;
  const n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (const o of n)
    if (!Object.prototype.hasOwnProperty.call(t, o) || e[o] !== t[o]) return !1;
  return !0;
}
Me(wx, "shallowEqual");
function Sx(e, t) {
  return !!(t.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_PRECEDING);
}
Me(Sx, "isElementPreceding");
function jx(e) {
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
Me(jx, "isInDocumentOrder");
function Nl(e, t) {
  return !e[1].element || !t[1].element ? 0 : Sx(e[1].element, t[1].element) ? -1 : 1;
}
Me(Nl, "sortByDocumentPosition");
function Cx(e) {
  return new MutationObserver((n) => {
    for (const r of n)
      if (r.type === "childList") {
        e();
        return;
      }
  });
}
Me(Cx, "getChildListObserver");
var mb = Object.defineProperty, gb = (e, t) => mb(e, "name", { value: t, configurable: !0 }), vb = {
  LTR: "ltr"
}, yb = m.createContext(void 0);
function bx(e) {
  const t = m.useContext(yb);
  return e || t || vb.LTR;
}
gb(bx, "useDirection");
var xb = Object.defineProperty, wb = (e, t) => xb(e, "name", { value: t, configurable: !0 }), Sb = [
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
], ye = Sb.reduce((e, t) => {
  const n = /* @__PURE__ */ Pn(`Primitive.${t}`), r = m.forwardRef((o, s) => {
    const { asChild: l, ...a } = o, c = l ? n : t;
    return typeof window < "u" && (window[Symbol.for("radix-ui")] = !0), /* @__PURE__ */ i.jsx(c, { ...a, ref: s });
  });
  return r.displayName = `Primitive.${t}`, { ...e, [t]: r };
}, {});
function kx(e, t) {
  e && Tt.flushSync(() => e.dispatchEvent(t));
}
wb(kx, "dispatchDiscreteCustomEvent");
var jb = Object.defineProperty, Cb = (e, t) => jb(e, "name", { value: t, configurable: !0 }), Nm = hn[" useInsertionEffect ".trim().toString()];
function pn(e) {
  const t = m.useRef(e);
  return typeof Nm == "function" ? Nm(() => {
    t.current = e;
  }) : Ve(() => {
    t.current = e;
  }), m.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
Cb(pn, "useCallbackRef");
var bb = Object.defineProperty, Ce = (e, t) => bb(e, "name", { value: t, configurable: !0 }), Cd = "dismissableLayer.update", kb = "dismissableLayer.pointerDownOutside", Eb = "dismissableLayer.focusOutside", Pm, Ex = m.createContext({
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
}), _m = m.createContext(null), fp = /* @__PURE__ */ m.forwardRef(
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
    } = t, d = m.useContext(Ex), h = m.useContext(_m), [p, v] = m.useState(null), S = m.useRef(null), j = (p == null ? void 0 : p.ownerDocument) ?? (globalThis == null ? void 0 : globalThis.document), [, g] = m.useState({}), y = we(n, v, S), x = Array.from(d.layers), C = Math.max(
      -1,
      ...Array.from(
        d.layersWithOutsidePointerEventsDisabled,
        (R) => x.indexOf(R)
      )
    ), b = p ? x.indexOf(p) : -1, E = d.layersWithOutsidePointerEventsDisabled.size > 0 || r, k = b >= C, w = m.useRef(!1), M = Ix(
      (R) => {
        l == null || l(R), c == null || c(R), R.defaultPrevented || u == null || u();
      },
      {
        ownerDocument: j,
        deferPointerDownOutside: o,
        isDeferredPointerDownOutsideRef: w,
        dismissableSurfaces: d.dismissableSurfaces,
        shouldHandlePointerDownOutside: m.useCallback(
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
    ), N = m.useRef(!0);
    m.useEffect(() => {
      N.current = !0;
      const R = window.setTimeout(() => {
        N.current = !1;
      }, 0);
      return () => window.clearTimeout(R);
    }, []);
    const T = Dx((R) => {
      if (o && w.current)
        return;
      const _ = R.target;
      [...d.branches].some((O) => O.contains(_)) || N.current && Nx(d.parentLayerRefs, h, _) || (a == null || a(R), c == null || c(R), R.defaultPrevented || u == null || u());
    }, j), z = p ? b === x.length - 1 : !1, P = pn((R) => {
      R.key === "Escape" && (R.isComposing || R.keyCode === 229 || (s == null || s(R), !R.defaultPrevented && u && (R.preventDefault(), u())));
    });
    return m.useEffect(() => {
      if (z)
        return j.addEventListener("keydown", P, { capture: !0 }), () => j.removeEventListener("keydown", P, { capture: !0 });
    }, [j, z, P]), m.useEffect(() => {
      if (p)
        return r && (d.layersWithOutsidePointerEventsDisabled.size === 0 && (Pm = j.body.style.pointerEvents, j.body.style.pointerEvents = "none"), d.layersWithOutsidePointerEventsDisabled.add(p)), Rx(d, p, h), bd(), () => {
          r && (d.layersWithOutsidePointerEventsDisabled.delete(p), d.layersWithOutsidePointerEventsDisabled.size === 0 && (j.body.style.pointerEvents = Pm));
        };
    }, [p, j, r, d, h]), m.useEffect(() => () => {
      p && (d.layers.delete(p), d.layersWithOutsidePointerEventsDisabled.delete(p), d.parentLayerRefs.delete(p), bd());
    }, [p, d]), m.useEffect(() => {
      const R = /* @__PURE__ */ Ce(() => g({}), "handleUpdate");
      return document.addEventListener(Cd, R), () => document.removeEventListener(Cd, R);
    }, []), /* @__PURE__ */ i.jsx(_m.Provider, { value: S, children: /* @__PURE__ */ i.jsx(
      ye.div,
      {
        ...f,
        ref: y,
        style: {
          pointerEvents: E ? k ? "auto" : "none" : void 0,
          ...t.style
        },
        onFocusCapture: ve(t.onFocusCapture, T.onFocusCapture),
        onBlurCapture: ve(t.onBlurCapture, T.onBlurCapture),
        onPointerDownCapture: ve(
          t.onPointerDownCapture,
          M.onPointerDownCapture
        )
      }
    ) });
  }, "DismissableLayer")
);
function Rx(e, t, n) {
  if (n && e.parentLayerRefs.set(t, n), e.layers.has(t))
    return;
  const r = [...e.layers], o = r.findIndex(
    (s) => Px(e.parentLayerRefs, s, t)
  );
  if (o === -1) {
    e.layers.add(t);
    return;
  }
  r.splice(o, 0, t), e.layers.clear();
  for (const s of r)
    e.layers.add(s);
}
Ce(Rx, "addLayer");
function Nx(e, t, n) {
  var o;
  let r = t == null ? void 0 : t.current;
  for (; r; ) {
    if (r.contains(n))
      return !0;
    r = (o = e.get(r)) == null ? void 0 : o.current;
  }
  return !1;
}
Ce(Nx, "isInsideAncestorLayer");
function Px(e, t, n) {
  var o, s;
  let r = (o = e.get(t)) == null ? void 0 : o.current;
  for (; r; ) {
    if (r === n)
      return !0;
    r = (s = e.get(r)) == null ? void 0 : s.current;
  }
  return !1;
}
Ce(Px, "isNestedLayer");
var Im = /* @__PURE__ */ Ce(() => {
}, "NOOP_CLICK_LISTENER_FOR_IOS_SAFARI_TAPS");
function _x() {
  const e = m.useContext(Ex), [t, n] = m.useState(null);
  return m.useEffect(() => {
    if (t)
      return e.dismissableSurfaces.add(t), t.addEventListener("click", Im), () => {
        e.dismissableSurfaces.delete(t), t.removeEventListener("click", Im);
      };
  }, [t, e.dismissableSurfaces]), n;
}
Ce(_x, "useDismissableLayerSurface");
var Rb = /* @__PURE__ */ Ce(() => !0, "IS_TRUE");
function Ix(e, t) {
  const {
    ownerDocument: n = globalThis == null ? void 0 : globalThis.document,
    deferPointerDownOutside: r = !1,
    isDeferredPointerDownOutsideRef: o,
    dismissableSurfaces: s,
    shouldHandlePointerDownOutside: l = Rb
  } = t, a = pn(e), c = m.useRef(!1), u = m.useRef(!1), f = m.useRef(/* @__PURE__ */ new Map()), d = m.useRef((h) => {
  });
  return m.useEffect(() => {
    let h = !0;
    const p = /* @__PURE__ */ new Set();
    function v() {
      u.current = !1, o.current = !1, f.current.clear();
    }
    Ce(v, "resetOutsideInteraction");
    function S() {
      return Array.from(f.current.values()).some(Boolean);
    }
    Ce(S, "isOutsideInteractionIntercepted");
    function j(b) {
      if (!u.current)
        return;
      const E = b.target;
      if (E instanceof Node && [...s].some((w) => w.contains(E)) || f.current.set(b.type, !0), b.type === "click") {
        const w = window.setTimeout(() => {
          p.delete(w), u.current && d.current(b);
        }, 0);
        p.add(w);
      }
    }
    Ce(j, "handleInteractionCapture");
    function g(b) {
      u.current && f.current.set(b.type, !1);
    }
    Ce(g, "handleInteractionBubble");
    const y = /* @__PURE__ */ Ce((b) => {
      if (b.target && !c.current) {
        let E = function() {
          n.removeEventListener("click", d.current);
          const w = S();
          v(), w || pp(
            kb,
            a,
            k,
            { discrete: !0 }
          );
        };
        if (Ce(E, "handleAndDispatchPointerDownOutsideEvent"), !l(b.target)) {
          n.removeEventListener("click", d.current), v(), c.current = !1;
          return;
        }
        const k = { originalEvent: b };
        u.current = !0, o.current = r && b.button === 0, f.current.clear(), !r || b.button !== 0 ? E() : (n.removeEventListener("click", d.current), d.current = (w) => {
          if (w.isTrusted) {
            E();
            return;
          }
          queueMicrotask(() => {
            h && u.current && E();
          });
        }, n.addEventListener("click", d.current, { once: !0 }));
      } else
        n.removeEventListener("click", d.current), v();
      c.current = !1;
    }, "handlePointerDown"), x = [
      "pointerup",
      "mousedown",
      "mouseup",
      "touchstart",
      "touchend",
      "click"
    ];
    for (const b of x)
      n.addEventListener(b, j, !0), n.addEventListener(b, g);
    const C = window.setTimeout(() => {
      p.delete(C), n.addEventListener("pointerdown", y);
    }, 0);
    return p.add(C), () => {
      h = !1, v();
      for (const b of p)
        window.clearTimeout(b);
      n.removeEventListener("pointerdown", y), n.removeEventListener("click", d.current);
      for (const b of x)
        n.removeEventListener(b, j, !0), n.removeEventListener(b, g);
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
Ce(Ix, "usePointerDownOutside");
function Dx(e, t = globalThis == null ? void 0 : globalThis.document) {
  const n = pn(e), r = m.useRef(!1), o = m.useRef(null);
  return m.useEffect(() => {
    const s = t.defaultView;
    let l;
    const a = /* @__PURE__ */ Ce((f) => {
      f.target && !r.current && f.target !== o.current && pp(Eb, n, { originalEvent: f }, {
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
Ce(Dx, "useFocusOutside");
function bd() {
  const e = new CustomEvent(Cd);
  document.dispatchEvent(e);
}
Ce(bd, "dispatchUpdate");
function pp(e, t, n, { discrete: r }) {
  const o = n.originalEvent.target, s = new CustomEvent(e, { bubbles: !1, cancelable: !0, detail: n });
  t && o.addEventListener(e, t, { once: !0 }), r ? kx(o, s) : o.dispatchEvent(s);
}
Ce(pp, "handleAndDispatchCustomEvent");
var Nb = Object.defineProperty, hp = (e, t) => Nb(e, "name", { value: t, configurable: !0 }), Js = 0, on = null;
function Pb(e) {
  return bs(), e.children;
}
hp(Pb, "FocusGuards");
function bs() {
  m.useEffect(() => {
    on || (on = { start: kd(), end: kd() });
    const { start: e, end: t } = on;
    return document.body.firstElementChild !== e && document.body.insertAdjacentElement("afterbegin", e), document.body.lastElementChild !== t && document.body.insertAdjacentElement("beforeend", t), Js++, () => {
      Js === 1 && (on == null || on.start.remove(), on == null || on.end.remove(), on = null), Js = Math.max(0, Js - 1);
    };
  }, []);
}
hp(bs, "useFocusGuards");
function kd() {
  const e = document.createElement("span");
  return e.setAttribute("data-radix-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
hp(kd, "createFocusGuard");
var _b = Object.defineProperty, ge = (e, t) => _b(e, "name", { value: t, configurable: !0 }), Uc = "focusScope.autoFocusOnMount", Wc = "focusScope.autoFocusOnUnmount", Dm = { bubbles: !1, cancelable: !0 }, Ed = m.createContext(null);
Ed.displayName = "ParentFocusScopeContext";
var mp = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ ge(function(t, n) {
    const {
      loop: r = !1,
      trapped: o = !1,
      branches: s,
      onMountAutoFocus: l,
      onUnmountAutoFocus: a,
      ...c
    } = t, [u, f] = m.useState(null), d = pn(l), h = pn(a), p = m.useRef(null), v = we(n, f), S = m.useRef(s);
    m.useEffect(() => {
      S.current = s;
    });
    const j = m.useCallback(
      (b) => {
        if (!b)
          return !1;
        if (u != null && u.contains(b))
          return !0;
        const E = S.current;
        return E ? E.some((k) => k.contains(b)) : !1;
      },
      [u]
    ), g = m.useRef({
      paused: !1,
      pause() {
        this.paused = !0;
      },
      resume() {
        this.paused = !1;
      }
    }).current, y = m.useContext(Ed), x = m.useRef({
      isMounted: !1,
      pendingNestedMounts: /* @__PURE__ */ new Set()
    }).current;
    m.useEffect(() => {
      if (!o)
        return;
      let b = !1;
      function E() {
        if (!b) {
          b = !0;
          try {
            Gn(p.current, { select: !0 });
          } finally {
            b = !1;
          }
        }
      }
      ge(E, "restoreFocus");
      function k(T) {
        if (g.paused || !u)
          return;
        const z = T.target;
        j(z) ? p.current = z : E();
      }
      ge(k, "handleFocusIn");
      function w(T) {
        if (g.paused || !u)
          return;
        const z = T.relatedTarget;
        z !== null && (j(z) || E());
      }
      ge(w, "handleFocusOut");
      function M(T) {
        if (document.activeElement === document.body && !j(p.current)) {
          for (const P of T)
            if (P.removedNodes.length > 0) {
              Gn(u);
              return;
            }
        }
      }
      ge(M, "handleMutations"), document.addEventListener("focusin", k), document.addEventListener("focusout", w);
      const N = new MutationObserver(M);
      return u && N.observe(u, { childList: !0, subtree: !0 }), () => {
        document.removeEventListener("focusin", k), document.removeEventListener("focusout", w), N.disconnect();
      };
    }, [o, u, g.paused, j]), m.useEffect(() => {
      let b;
      function E(w) {
        const M = w ? w.focusedElementBeforeMount : document.activeElement;
        u && (b = k(u, M, !!w)), x.isMounted = !0;
        for (const N of x.pendingNestedMounts)
          N({ focusedElementBeforeMount: M });
        x.pendingNestedMounts.clear();
      }
      ge(E, "mount");
      function k(w, M, N) {
        el.add(g);
        const T = document.activeElement, z = w.contains(M), P = w.contains(T) ? M : T;
        if (!z) {
          const L = new CustomEvent(Uc, Dm);
          w.addEventListener(Uc, d), w.dispatchEvent(L), L.defaultPrevented || (Fx($x(yp(w)), { select: !0 }), document.activeElement === T && !w.contains(T) && Gn(w));
        }
        const R = w.ownerDocument;
        let _;
        if (N && !j(R.activeElement)) {
          el.remove(g), g.pause();
          const L = /* @__PURE__ */ ge(() => {
            _ == null || _(), g.resume(), el.add(g);
          }, "activate"), O = /* @__PURE__ */ ge((A) => {
            j(A.relatedTarget) && L();
          }, "handleFocusOut"), D = /* @__PURE__ */ ge((A) => {
            j(A.target) && L();
          }, "handleFocusIn");
          R.addEventListener("focusout", O, { capture: !0 }), R.addEventListener("focusin", D, { capture: !0 }), _ = /* @__PURE__ */ ge(() => {
            R.removeEventListener("focusout", O, { capture: !0 }), R.removeEventListener("focusin", D, { capture: !0 }), _ = void 0;
          }, "stopWaitingForFocus");
        }
        return () => {
          _ == null || _(), w.removeEventListener(Uc, d);
          const L = CustomEvent;
          setTimeout(() => {
            const O = new L(Wc, Dm);
            w.addEventListener(Wc, h), w.dispatchEvent(O), O.defaultPrevented || Gn(P ?? R.body, { select: !0 }), w.removeEventListener(Wc, h), el.remove(g);
          }, 0);
        };
      }
      return ge(k, "mountFocusScope"), y && !y.isMounted ? y.pendingNestedMounts.add(E) : E(), () => {
        y == null || y.pendingNestedMounts.delete(E), x.isMounted = !1, b == null || b();
      };
    }, [
      u,
      d,
      h,
      g,
      x,
      y,
      j
    ]);
    const C = m.useCallback(
      (b) => {
        if (!r && !o || g.paused || b.nativeEvent.isComposing || b.keyCode === 229)
          return;
        const E = b.key === "Tab" && !b.altKey && !b.ctrlKey && !b.metaKey, k = document.activeElement;
        if (E && k) {
          const w = b.currentTarget, [M, N] = Ax(w);
          M && N ? !b.shiftKey && k === N ? (b.preventDefault(), r && Gn(M, { select: !0 })) : b.shiftKey && k === M && (b.preventDefault(), r && Gn(N, { select: !0 })) : k === w && b.preventDefault();
        }
      },
      [r, o, g.paused]
    );
    return /* @__PURE__ */ i.jsx(Ed.Provider, { value: x, children: /* @__PURE__ */ i.jsx(ye.div, { tabIndex: -1, ...c, ref: v, onKeyDown: C }) });
  }, "FocusScope")
), Tx = m.createContext(null);
function gp({ registry: e, children: t }) {
  return e ? /* @__PURE__ */ i.jsx(Tx.Provider, { value: e, children: t }) : t;
}
ge(gp, "FocusScopeBranchProvider");
function vp() {
  const [e, t] = m.useState([]), n = m.useMemo(
    () => ({
      add: /* @__PURE__ */ ge((r) => t((o) => o.includes(r) ? o : [...o, r]), "add"),
      remove: /* @__PURE__ */ ge((r) => t((o) => o.filter((s) => s !== r)), "remove")
    }),
    []
  );
  return { nodes: e, registry: n };
}
ge(vp, "useFocusScopeBranchRegistry");
function Mx(e) {
  const t = m.useContext(Tx);
  m.useEffect(() => {
    if (!(!e || !t))
      return t.add(e), () => t.remove(e);
  }, [e, t]);
}
ge(Mx, "useFocusScopeBranch");
function Fx(e, { select: t = !1 } = {}) {
  const n = document.activeElement;
  for (const r of e)
    if (Gn(r, { select: t }), document.activeElement !== n) return;
}
ge(Fx, "focusFirst");
function Ax(e) {
  const t = yp(e), n = Rd(t, e), r = Rd(t.reverse(), e);
  return [n, r];
}
ge(Ax, "getTabbableEdges");
function yp(e) {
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
ge(yp, "getTabbableCandidates");
function Rd(e, t) {
  const n = typeof t.checkVisibility == "function" && t.checkVisibility({ checkVisibilityCSS: !0 });
  for (const r of e)
    if (!(n ? !r.checkVisibility({ checkVisibilityCSS: !0 }) : Ox(r, { upTo: t })))
      return r;
}
ge(Rd, "findVisible");
function Ox(e, { upTo: t }) {
  if (getComputedStyle(e).visibility === "hidden") return !0;
  for (; e; ) {
    if (t !== void 0 && e === t) return !1;
    if (getComputedStyle(e).display === "none") return !0;
    e = e.parentElement;
  }
  return !1;
}
ge(Ox, "isHidden");
function Lx(e) {
  return e.tagName === "INPUT" && typeof e.select == "function";
}
ge(Lx, "isSelectableInput");
function Gn(e, { select: t = !1 } = {}) {
  if (e && e.focus) {
    const r = (e.ownerDocument ?? document).activeElement;
    e.focus({ preventScroll: !0 }), e !== r && Lx(e) && t && e.select();
  }
}
ge(Gn, "focus");
var el = zx();
function zx() {
  let e = [];
  return {
    add(t) {
      const n = e[0];
      t !== n && (n == null || n.pause()), e = Nd(e, t), e.unshift(t);
    },
    remove(t) {
      var n;
      e = Nd(e, t), (n = e[0]) == null || n.resume();
    }
  };
}
ge(zx, "createFocusScopesStack");
function Nd(e, t) {
  const n = [...e], r = n.indexOf(t);
  return r !== -1 && n.splice(r, 1), n;
}
ge(Nd, "arrayRemove");
function $x(e) {
  return e.filter((t) => t.tagName !== "A");
}
ge($x, "removeLinks");
var Ib = Object.defineProperty, Vx = (e, t) => Ib(e, "name", { value: t, configurable: !0 }), Bx = hn[" useId ".trim().toString()], Db = 0;
function Hx(e) {
  const t = Bx();
  return e || `radix-${t}`;
}
Vx(Hx, "useIdModern");
function Ux(e) {
  const [t, n] = m.useState(void 0);
  return Ve(() => {
    e || n((r) => r ?? String(Db++));
  }, [e]), e || (t ? `radix-${t}` : "");
}
Vx(Ux, "useIdLegacy");
var pt = typeof Bx == "function" ? Hx : Ux;
const Tb = ["top", "right", "bottom", "left"], Ur = Math.min, ar = Math.max, da = Math.round, tl = Math.floor, cr = (e) => ({
  x: e,
  y: e
}), Mb = {
  left: "right",
  right: "left",
  bottom: "top",
  top: "bottom"
};
function xp(e, t, n) {
  return ar(e, Ur(t, n));
}
function _n(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Wr(e) {
  return e.split("-")[0];
}
function ei(e) {
  return e.split("-")[1];
}
function wp(e) {
  return e === "x" ? "y" : "x";
}
function fa(e) {
  return e === "y" ? "height" : "width";
}
function Kt(e) {
  const t = e[0];
  return t === "t" || t === "b" ? "y" : "x";
}
function Sp(e) {
  return wp(Kt(e));
}
function Fb(e, t, n) {
  n === void 0 && (n = !1);
  const r = ei(e), o = Sp(e), s = fa(o);
  let l = o === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
  return t.reference[s] > t.floating[s] && (l = pa(l)), [l, pa(l)];
}
function Ab(e) {
  const t = pa(e);
  return [Pd(e), t, Pd(t)];
}
function Pd(e) {
  return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
function Ob(e, t, n) {
  return Kt(e) === "y" ? t !== !!n ? ["left", "right"] : ["right", "left"] : t ? ["top", "bottom"] : ["bottom", "top"];
}
function Lb(e, t, n, r) {
  const o = ei(e);
  let s = Ob(e, n === "start", r);
  return o && (s = s.map((l) => l + "-" + o), t && (s = s.concat(s.map(Pd)))), s;
}
function pa(e) {
  const t = Wr(e);
  return Mb[t] + e.slice(t.length);
}
function zb(e) {
  var t, n, r, o;
  return {
    top: (t = e.top) != null ? t : 0,
    right: (n = e.right) != null ? n : 0,
    bottom: (r = e.bottom) != null ? r : 0,
    left: (o = e.left) != null ? o : 0
  };
}
function Wx(e) {
  return typeof e != "number" ? zb(e) : {
    top: e,
    right: e,
    bottom: e,
    left: e
  };
}
function ha(e) {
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
function Tm(e, t, n) {
  let {
    reference: r,
    floating: o
  } = e;
  const s = Kt(t), l = Sp(t), a = fa(s), c = fa(l), u = Wr(t), f = ei(t), d = r[c] / 2 - o[c] / 2;
  return {
    [s]: u === "top" || u === "left" ? r[s] - o[a] : r[s] + r[a],
    [l]: r[l] + r[c] / 2 - o[c] / 2 + (f ? d * (f === "end" ? 1 : -1) * (n && s === "y" ? -1 : 1) : 0)
  };
}
async function $b(e, t) {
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
    altBoundary: h = !1,
    padding: p = 0
  } = _n(t, e), v = Wx(p), j = a[h ? d === "floating" ? "reference" : "floating" : d], g = ha(await s.getClippingRect({
    element: (n = await (s.isElement == null ? void 0 : s.isElement(j))) == null || n ? j : j.contextElement || await (s.getDocumentElement == null ? void 0 : s.getDocumentElement(a.floating)),
    boundary: u,
    rootBoundary: f,
    strategy: c
  })), y = d === "floating" ? {
    x: r,
    y: o,
    width: l.floating.width,
    height: l.floating.height
  } : l.reference, x = await (s.getOffsetParent == null ? void 0 : s.getOffsetParent(a.floating)), C = ha(s.convertOffsetParentRelativeRectToViewportRelativeRect ? await s.convertOffsetParentRelativeRectToViewportRelativeRect({
    elements: a,
    rect: y,
    offsetParent: x,
    strategy: c
  }) : y), b = y.width ? C.width / y.width : 0, E = y.height ? C.height / y.height : 0, k = await (s.isElement == null ? void 0 : s.isElement(x)) && await (s.getScale == null ? void 0 : s.getScale(x)) || {
    x: b || E || 1,
    y: E || b || 1
  };
  return {
    top: (g.top - C.top + v.top) / k.y,
    bottom: (C.bottom - g.bottom + v.bottom) / k.y,
    left: (g.left - C.left + v.left) / k.x,
    right: (C.right - g.right + v.right) / k.x
  };
}
const Vb = 50, Bb = async (e, t, n) => {
  const {
    placement: r = "bottom",
    strategy: o = "absolute",
    middleware: s = [],
    platform: l
  } = n, a = l.detectOverflow ? l : {
    ...l,
    detectOverflow: $b
  }, c = await (l.isRTL == null ? void 0 : l.isRTL(t));
  let u = await l.getElementRects({
    reference: e,
    floating: t,
    strategy: o
  }), {
    x: f,
    y: d
  } = Tm(u, r, c), h = r, p = 0;
  const v = {};
  for (let S = 0; S < s.length; S++) {
    const j = s[S];
    if (!j)
      continue;
    const {
      name: g,
      fn: y
    } = j, {
      x,
      y: C,
      data: b,
      reset: E
    } = await y({
      x: f,
      y: d,
      initialPlacement: r,
      placement: h,
      strategy: o,
      middlewareData: v,
      rects: u,
      platform: a,
      elements: {
        reference: e,
        floating: t
      }
    });
    f = x ?? f, d = C ?? d, v[g] = {
      ...v[g],
      ...b
    }, E && p < Vb && (p++, typeof E == "object" && (E.placement && (h = E.placement), E.rects && (u = E.rects === !0 ? await l.getElementRects({
      reference: e,
      floating: t,
      strategy: o
    }) : E.rects), {
      x: f,
      y: d
    } = Tm(u, h, c)), S = -1);
  }
  return {
    x: f,
    y: d,
    placement: h,
    strategy: o,
    middlewareData: v
  };
}, Hb = (e) => ({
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
    } = _n(e, t) || {};
    if (a == null)
      return {};
    const u = Wx(c), f = Sp(n), d = fa(f), h = await o.getDimensions(a), p = f === "y", v = p ? "top" : "left", S = p ? "bottom" : "right", j = p ? "clientHeight" : "clientWidth", g = r.reference[d] + r.reference[f] - t[f] - r.floating[d], y = t[f] - r.reference[f], x = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(a));
    let C = x ? x[j] : 0;
    (!C || !await (o.isElement == null ? void 0 : o.isElement(x))) && (C = s.floating[j] || r.floating[d]);
    const b = g / 2 - y / 2, E = C / 2 - h[d] / 2 - 1, k = Ur(u[v], E), w = Ur(u[S], E), M = C - h[d] - w, N = C / 2 - h[d] / 2 + b, T = xp(k, N, M), z = !l.arrow && ei(n) != null && N !== T && r.reference[d] / 2 - (N < k ? k : w) - h[d] / 2 < 0, P = z ? N < k ? N - k : N - M : 0;
    return {
      [f]: t[f] + P,
      data: {
        [f]: T,
        centerOffset: N - T - P,
        ...z && {
          alignmentOffset: P
        }
      },
      reset: z
    };
  }
}), Ub = function(e) {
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
        fallbackPlacements: h,
        fallbackStrategy: p = "bestFit",
        fallbackAxisSideDirection: v = "none",
        flipAlignment: S = !0,
        ...j
      } = _n(e, t);
      if ((n = s.arrow) != null && n.alignmentOffset)
        return {};
      const g = Wr(o), y = Kt(a), x = Wr(a) === a, C = await (c.isRTL == null ? void 0 : c.isRTL(u.floating)), b = h || (x || !S ? [pa(a)] : Ab(a)), E = v !== "none";
      !h && E && b.push(...Lb(a, S, v, C));
      const k = [a, ...b], w = await c.detectOverflow(t, j), M = [];
      let N = ((r = s.flip) == null ? void 0 : r.overflows) || [];
      if (f && M.push(w[g]), d) {
        const R = Fb(o, l, C);
        M.push(w[R[0]], w[R[1]]);
      }
      if (N = [...N, {
        placement: o,
        overflows: M
      }], !M.every((R) => R <= 0)) {
        var T, z;
        const R = (((T = s.flip) == null ? void 0 : T.index) || 0) + 1, _ = k[R];
        if (_ && (!(d === "alignment" ? y !== Kt(_) : !1) || // We leave the current main axis only if every placement on that axis
        // overflows the main axis.
        N.every((D) => Kt(D.placement) === y ? D.overflows[0] > 0 : !0)))
          return {
            data: {
              index: R,
              overflows: N
            },
            reset: {
              placement: _
            }
          };
        let L = (z = N.filter((O) => O.overflows[0] <= 0).sort((O, D) => O.overflows[1] - D.overflows[1])[0]) == null ? void 0 : z.placement;
        if (!L)
          if (p === "bestFit") {
            var P;
            L = (P = N.filter((O) => {
              const D = Kt(O.placement);
              return !E || D === y || // Create a bias to the `y` side axis due to horizontal
              // reading directions favoring greater width.
              D === "y";
            }).map((O) => [O.placement, O.overflows.reduce((D, A) => D + (A > 0 ? A : 0), 0)]).sort((O, D) => O[1] - D[1])[0]) == null ? void 0 : P[0];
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
function Wb(e, t) {
  return {
    top: e.top - t.height,
    right: e.right - t.width,
    bottom: e.bottom - t.height,
    left: e.left - t.width
  };
}
function Gb(e) {
  return Tb.some((t) => e[t] >= 0);
}
const Kb = function(e) {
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
      } = _n(e, t), l = o === "escaped", a = await r.detectOverflow(t, {
        ...s,
        ...l ? {
          altBoundary: !0
        } : {
          elementContext: "reference"
        }
      }), c = Wb(a, l ? n.floating : n.reference);
      return {
        data: {
          [o + "Offsets"]: c,
          [o]: Gb(c)
        }
      };
    }
  };
}, Gx = /* @__PURE__ */ new Set(["left", "top"]);
async function Xb(e, t) {
  const {
    placement: n,
    platform: r,
    elements: o
  } = e, s = await (r.isRTL == null ? void 0 : r.isRTL(o.floating)), l = Wr(n), a = ei(n), c = Kt(n) === "y", u = Gx.has(l) ? -1 : 1, f = s && c ? -1 : 1, d = _n(t, e);
  let h, p = 0, v;
  return typeof d == "number" ? h = d : (h = d.mainAxis || 0, p = d.crossAxis || 0, v = d.alignmentAxis), a && typeof v == "number" && (p = a === "end" ? v * -1 : v), c ? {
    x: p * f,
    y: h * u
  } : {
    x: h * u,
    y: p * f
  };
}
const Yb = function(e) {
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
      } = t, c = await Xb(t, e);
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
}, qb = function(e) {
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
          fn: (g) => {
            let {
              x: y,
              y: x
            } = g;
            return {
              x: y,
              y: x
            };
          }
        },
        ...u
      } = _n(e, t), f = await s.detectOverflow(t, u), d = Kt(o), h = wp(d);
      let p = t[h], v = t[d];
      const S = (g, y) => xp(y + f[g === "y" ? "top" : "left"], y, y - f[g === "y" ? "bottom" : "right"]);
      l && (p = S(h, p)), a && (v = S(d, v));
      const j = c.fn({
        ...t,
        [h]: p,
        [d]: v
      });
      return {
        ...j,
        data: {
          x: j.x - n,
          y: j.y - r,
          enabled: {
            [h]: l,
            [d]: a
          }
        }
      };
    }
  };
}, Qb = function(e) {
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
      } = _n(e, t), c = Kt(n), u = wp(c);
      let f = t[u], d = t[c];
      const h = _n(s, t), {
        mainAxis: p = 0,
        crossAxis: v = 0
      } = typeof h == "number" ? {
        mainAxis: h
      } : h;
      if (l) {
        const j = u === "y" ? "height" : "width", g = r.reference[u] - r.floating[j] + p, y = r.reference[u] + r.reference[j] - p;
        f < g ? f = g : f > y && (f = y);
      }
      if (a) {
        var S;
        const j = u === "y" ? "width" : "height", g = Gx.has(Wr(n)), y = ((S = o.offset) == null ? void 0 : S[c]) || 0, x = r.reference[c] - r.floating[j] + (g ? y : v), C = r.reference[c] + r.reference[j] + (g ? -v : y);
        d < x ? d = x : d > C && (d = C);
      }
      return {
        [u]: f,
        [c]: d
      };
    }
  };
}, Zb = function(e) {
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
      } = _n(e, t), c = await o.detectOverflow(t, a), u = Wr(n), f = ei(n), d = Kt(n) === "y", {
        width: h,
        height: p
      } = r.floating;
      let v, S;
      d ? (v = u, S = f === (await (o.isRTL == null ? void 0 : o.isRTL(s.floating)) ? "start" : "end") ? "left" : "right") : (S = u, v = f === "end" ? "top" : "bottom");
      const j = p - c.top - c.bottom, g = h - c.left - c.right, y = Ur(p - c[v], j), x = Ur(h - c[S], g), C = t.middlewareData.shift, b = !C;
      let E = y, k = x;
      C != null && C.enabled.x && (k = g), C != null && C.enabled.y && (E = j), b && !f && (d ? k = h - 2 * ar(c.left, c.right) : E = p - 2 * ar(c.top, c.bottom)), await l({
        ...t,
        availableWidth: k,
        availableHeight: E
      });
      const w = await o.getDimensions(s.floating);
      return h !== w.width || p !== w.height ? {
        reset: {
          rects: !0
        }
      } : {};
    }
  };
};
function Ua() {
  return typeof window < "u";
}
function ks(e) {
  return Kx(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function ht(e) {
  var t;
  return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function gn(e) {
  var t;
  return (t = (Kx(e) ? e.ownerDocument : e.document) || window.document) == null ? void 0 : t.documentElement;
}
function Kx(e) {
  return Ua() ? e instanceof Node || e instanceof ht(e).Node : !1;
}
function Ot(e) {
  return Ua() ? e instanceof Element || e instanceof ht(e).Element : !1;
}
function Sr(e) {
  return Ua() ? e instanceof HTMLElement || e instanceof ht(e).HTMLElement : !1;
}
function Mm(e) {
  return !Ua() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof ht(e).ShadowRoot;
}
function Wa(e) {
  const {
    overflow: t,
    overflowX: n,
    overflowY: r,
    display: o
  } = Zt(e);
  return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && o !== "inline" && o !== "contents";
}
function Jb(e) {
  return /^(table|td|th)$/.test(ks(e));
}
const Gc = [":popover-open", ":modal"];
function Ga(e) {
  if (typeof e.matches != "function")
    return !1;
  for (let t = 0; t < Gc.length; )
    try {
      if (e.matches(Gc[t]))
        return !0;
      t++;
    } catch {
      Gc.splice(t, 1);
    }
  return !1;
}
const ek = /transform|translate|scale|rotate|perspective|filter/, tk = /paint|layout|strict|content/, kr = (e) => !!e && e !== "none";
let Kc;
function jp(e) {
  const t = Ot(e) ? Zt(e) : e;
  return kr(t.transform) || kr(t.translate) || kr(t.scale) || kr(t.rotate) || kr(t.perspective) || !Cp() && (kr(t.backdropFilter) || kr(t.filter)) || ek.test(t.willChange || "") || tk.test(t.contain || "");
}
function nk(e) {
  let t = Gr(e);
  for (; Sr(t) && !Wo(t); ) {
    if (jp(t))
      return t;
    if (Ga(t))
      return null;
    t = Gr(t);
  }
  return null;
}
function Cp() {
  return Kc == null && (Kc = typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none")), Kc;
}
function Wo(e) {
  return /^(html|body|#document)$/.test(ks(e));
}
function Zt(e) {
  return ht(e).getComputedStyle(e);
}
function bp(e) {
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
    Mm(e) && e.host || // Fallback.
    gn(e)
  );
  return Mm(t) ? t.host : t;
}
function Xx(e) {
  const t = Gr(e);
  return Wo(t) ? (e.ownerDocument || e).body || gn(e) : Sr(t) && Wa(t) ? t : Xx(t);
}
function Go(e, t, n) {
  var r;
  t === void 0 && (t = []), n === void 0 && (n = !0);
  const o = Xx(e), s = o === ((r = e.ownerDocument) == null ? void 0 : r.body) || o === gn(e), l = ht(o);
  if (s) {
    const a = _d(l);
    return t.concat(
      l,
      l.visualViewport || [],
      // A template content document has neither a body nor a document element.
      o && Wa(o) ? o : [],
      a && n ? Go(a) : []
    );
  } else
    return t.concat(o, Go(o, [], n));
}
function _d(e) {
  return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
function Yx(e) {
  const t = Zt(e);
  let n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0;
  const o = Sr(e), s = o ? e.offsetWidth : n, l = o ? e.offsetHeight : r, a = da(n) !== s || da(r) !== l;
  return a && (n = s, r = l), {
    width: n,
    height: r,
    $: a
  };
}
function kp(e) {
  return Ot(e) ? e : e.contextElement;
}
function cs(e) {
  const t = kp(e);
  if (!Sr(t))
    return cr(1);
  const n = t.getBoundingClientRect(), {
    width: r,
    height: o,
    $: s
  } = Yx(t), l = (s ? da(n.width) : n.width) / r, a = (s ? da(n.height) : n.height) / o;
  return {
    x: l && Number.isFinite(l) ? l : 1,
    y: a && Number.isFinite(a) ? a : 1
  };
}
const rk = /* @__PURE__ */ cr(0);
function qx(e) {
  const t = ht(e);
  return !Cp() || !t.visualViewport ? rk : {
    x: t.visualViewport.offsetLeft,
    y: t.visualViewport.offsetTop
  };
}
function ok(e, t, n) {
  return t === void 0 && (t = !1), !!n && t && n === ht(e);
}
function us(e, t, n, r) {
  t === void 0 && (t = !1), n === void 0 && (n = !1);
  const o = e.getBoundingClientRect(), s = kp(e), l = t && (!r || Ot(r)) ? cs(r || e) : cr(1), a = ok(s, n, r) ? qx(s) : cr(0);
  let c = (o.left + a.x) / l.x, u = (o.top + a.y) / l.y, f = o.width / l.x, d = o.height / l.y;
  if (s && r) {
    const h = ht(s), p = Ot(r) ? ht(r) : r;
    let v = h, S = _d(v);
    for (; S && p !== v; ) {
      const j = cs(S), g = S.getBoundingClientRect(), y = Zt(S), x = g.left + (S.clientLeft + parseFloat(y.paddingLeft)) * j.x, C = g.top + (S.clientTop + parseFloat(y.paddingTop)) * j.y;
      c *= j.x, u *= j.y, f *= j.x, d *= j.y, c += x, u += C, v = ht(S), S = _d(v);
    }
  }
  return ha({
    width: f,
    height: d,
    x: c,
    y: u
  });
}
function ma(e) {
  return e.currentCSSZoom || 1;
}
function Ka(e, t) {
  return t === void 0 && (t = e.getBoundingClientRect()), t.left + e.scrollLeft;
}
function Qx(e, t) {
  const n = e.getBoundingClientRect(), r = n.left + t.scrollLeft - Ka(e, n), o = n.top + t.scrollTop;
  return {
    x: r,
    y: o
  };
}
function ik(e) {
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
  }, c = cr(1), u = 0, f = 0;
  const d = Sr(r);
  if ((d || !s) && ((ks(r) !== "body" || Wa(l)) && (a = bp(r)), d)) {
    const p = us(r);
    c = cs(r), u = p.x + r.clientLeft * c.x, f = p.y + r.clientTop * c.y;
  }
  const h = !d && !s ? Qx(l, a) : cr(0);
  return !Ot(r) && t && (c = cr(ma(t.floating))), {
    width: n.width * c.x,
    height: n.height * c.y,
    x: n.x * c.x - a.scrollLeft * (d ? c.x : 1) + u + h.x,
    y: n.y * c.y - a.scrollTop * (d ? c.y : 1) + f + h.y
  };
}
function sk(e) {
  return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function lk(e) {
  const t = bp(e), n = e.ownerDocument.body || e, r = ar(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), o = ar(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight);
  let s = -t.scrollLeft + Ka(e);
  const l = -t.scrollTop;
  return Zt(n).direction === "rtl" && (s += ar(e.clientWidth, n.clientWidth) - r), {
    width: r,
    height: o,
    x: s,
    y: l
  };
}
const ak = 25;
function ck(e, t, n) {
  n === void 0 && (n = "viewport");
  const r = n === "layoutViewport", o = ht(e), s = gn(e), l = o.visualViewport;
  let a = s.clientWidth, c = s.clientHeight, u = 0, f = 0;
  if (l) {
    const v = !Cp() || t === "fixed";
    r ? v || (u = -l.offsetLeft, f = -l.offsetTop) : (a = l.width, c = l.height, v && (u = l.offsetLeft, f = l.offsetTop));
  }
  const d = s.getBoundingClientRect(), h = Ka(s, d), p = o.document.compatMode === "BackCompat" ? a - s.clientWidth : s.clientWidth - s.offsetWidth * ma(s);
  if (h <= 0 && p > 0 && p / ma(s.ownerDocument.body || s) <= ak) {
    const v = Zt(s).scrollbarGutter;
    v && v !== "auto" && (a -= p);
  }
  return {
    width: a,
    height: c,
    x: u,
    y: f
  };
}
function uk(e, t) {
  const n = us(e, !0, t === "fixed"), r = n.top + e.clientTop, o = n.left + e.clientLeft, s = cs(e), l = e.clientWidth * s.x, a = e.clientHeight * s.y, c = o * s.x, u = r * s.y;
  return {
    width: l,
    height: a,
    x: c,
    y: u
  };
}
function Fm(e, t, n) {
  let r;
  if (t === "viewport" || t === "layoutViewport")
    r = ck(e, n, t);
  else if (t === "document")
    r = lk(gn(e));
  else if (Ot(t))
    r = uk(t, n);
  else {
    const o = qx(e);
    r = {
      x: t.x - o.x,
      y: t.y - o.y,
      width: t.width,
      height: t.height
    };
  }
  return ha(r);
}
function dk(e, t) {
  const n = t.get(e);
  if (n)
    return n;
  let r = Go(e, [], !1).filter((a) => Ot(a) && !Wo(a)), o = null;
  const s = Zt(e).position === "fixed";
  let l = s ? Gr(e) : e;
  for (; Ot(l) && !Wo(l); ) {
    const a = Zt(l), c = jp(l), u = o ? o.position : s ? "fixed" : "";
    if (!c && (u === "fixed" || u === "absolute" && a.position === "static") ? r = r.filter((d) => d !== l) : o = a, Ga(l)) {
      const d = Go(l, [], !1);
      r = r.filter((h) => !d.includes(h));
      break;
    }
    l = Gr(l);
  }
  return t.set(e, r), r;
}
function fk(e) {
  let {
    element: t,
    boundary: n,
    rootBoundary: r,
    strategy: o
  } = e;
  const l = [...n === "clippingAncestors" ? Ga(t) ? [] : dk(t, this._c) : [].concat(n), r], a = Fm(t, l[0], o);
  let c = a.top, u = a.right, f = a.bottom, d = a.left;
  for (let h = 1; h < l.length; h++) {
    const p = Fm(t, l[h], o);
    c = ar(p.top, c), u = Ur(p.right, u), f = Ur(p.bottom, f), d = ar(p.left, d);
  }
  return {
    width: u - d,
    height: f - c,
    x: d,
    y: c
  };
}
function pk(e) {
  const {
    width: t,
    height: n
  } = Yx(e);
  return {
    width: t,
    height: n
  };
}
function hk(e, t, n, r) {
  const o = Sr(t), s = gn(t), l = n === "fixed", a = us(e, !0, l, t);
  let c = {
    scrollLeft: 0,
    scrollTop: 0
  }, u = 0, f = 0;
  if ((o || !l) && ((ks(t) !== "body" || Wa(s)) && (c = bp(t)), o)) {
    const p = us(t, !0, l, t);
    u = p.x + t.clientLeft, f = p.y + t.clientTop;
  }
  o || (u = Ka(s));
  const d = !o && !l ? Qx(s, c) : cr(0), h = Ot(t) ? 1 : ma(r);
  return {
    x: (a.left + c.scrollLeft - u - d.x) / h,
    y: (a.top + c.scrollTop - f - d.y) / h,
    width: a.width / h,
    height: a.height / h
  };
}
function Xc(e) {
  return Zt(e).position === "static";
}
function Am(e, t) {
  if (!Sr(e) || Zt(e).position === "fixed")
    return null;
  if (t)
    return t(e);
  let n = e.offsetParent;
  return gn(e) === n && (n = n.ownerDocument.body), n;
}
function Zx(e, t) {
  const n = ht(e);
  if (Ga(e))
    return n;
  if (!Sr(e)) {
    let o = Gr(e);
    for (; o && !Wo(o); ) {
      if (Ot(o) && !Xc(o))
        return o;
      o = Gr(o);
    }
    return n;
  }
  let r = Am(e, t);
  for (; r && Jb(r) && Xc(r); )
    r = Am(r, t);
  return r && Wo(r) && Xc(r) && !jp(r) ? n : r || nk(e) || n;
}
const mk = async function(e) {
  const t = this.getOffsetParent || Zx, n = this.getDimensions, r = await n(e.floating);
  return {
    reference: hk(e.reference, await t(e.floating), e.strategy, e.floating),
    floating: {
      x: 0,
      y: 0,
      width: r.width,
      height: r.height
    }
  };
};
function gk(e) {
  return Zt(e).direction === "rtl";
}
const vk = {
  convertOffsetParentRelativeRectToViewportRelativeRect: ik,
  getDocumentElement: gn,
  getClippingRect: fk,
  getOffsetParent: Zx,
  getElementRects: mk,
  getClientRects: sk,
  getDimensions: pk,
  getScale: cs,
  isElement: Ot,
  isRTL: gk
};
function Jx(e, t) {
  return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function yk(e, t, n) {
  let r = null, o;
  const s = gn(e);
  function l() {
    var f;
    clearTimeout(o), (f = r) == null || f.disconnect(), r = null;
  }
  function a(f, d) {
    f === void 0 && (f = !1), d === void 0 && (d = 1), l();
    const h = e.getBoundingClientRect(), {
      left: p,
      top: v,
      width: S,
      height: j
    } = h;
    if (f || t(), !S || !j)
      return;
    const g = tl(v), y = tl(s.clientWidth - (p + S)), x = tl(s.clientHeight - (v + j)), C = tl(p), E = {
      rootMargin: -g + "px " + -y + "px " + -x + "px " + -C + "px",
      threshold: xp(0, d, 1) || 1
    };
    let k = !0;
    function w(M) {
      const N = M[0].intersectionRatio;
      if (!Jx(h, e.getBoundingClientRect()))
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
      r = new IntersectionObserver(w, {
        ...E,
        // Handle <iframe>s
        root: s.ownerDocument
      });
    } catch {
      r = new IntersectionObserver(w, E);
    }
    r.observe(e);
  }
  const c = ht(e), u = () => a(n);
  return c.addEventListener("resize", u), a(!0), () => {
    c.removeEventListener("resize", u), l();
  };
}
function xk(e, t, n, r) {
  r === void 0 && (r = {});
  const {
    ancestorScroll: o = !0,
    ancestorResize: s = !0,
    elementResize: l = typeof ResizeObserver == "function",
    layoutShift: a = typeof IntersectionObserver == "function",
    animationFrame: c = !1
  } = r, u = kp(e), f = o || s ? [...u ? Go(u) : [], ...t ? Go(t) : []] : [];
  f.forEach((b) => {
    o && b.addEventListener("scroll", n), s && b.addEventListener("resize", n);
  });
  const d = u && a ? yk(u, n, s) : null;
  let h = -1, p = null, v = -1, S = -1, j = !1;
  l && (p = new ResizeObserver((b) => {
    let E = !1, k = !1;
    b.forEach((w) => {
      let {
        target: M,
        contentRect: N
      } = w;
      if (M !== t) {
        E = !0, k = !0;
        return;
      }
      j && (j = !1, E = !0);
      const {
        width: T,
        height: z
      } = N;
      (T !== v || z !== S) && (E = !0), v = T, S = z;
    }), E && (p && t && (p.unobserve(t), cancelAnimationFrame(h), h = requestAnimationFrame(() => {
      var w;
      (w = p) == null || w.observe(t);
    }), j = k), n());
  }), u && !c && p.observe(u), t && p.observe(t));
  let g, y = null, x = !1;
  c && C();
  function C() {
    const b = us(e);
    y && !Jx(y, b) && n(), y = b, x || (g = requestAnimationFrame(C));
  }
  return n(), () => {
    var b;
    f.forEach((E) => {
      o && E.removeEventListener("scroll", n), s && E.removeEventListener("resize", n);
    }), d == null || d(), (b = p) == null || b.disconnect(), p = null, c && (x = !0, cancelAnimationFrame(g));
  };
}
const wk = Yb, Sk = qb, jk = Ub, Ck = Zb, bk = Kb, kk = Hb, Ek = Qb, Rk = (e, t, n) => {
  const r = /* @__PURE__ */ new Map(), o = n ?? {}, s = {
    ...vk,
    ...o.platform,
    _c: r
  };
  return Bb(e, t, {
    ...o,
    platform: s
  });
};
var Nk = typeof document < "u", Pk = function() {
}, nl = Nk ? m.useLayoutEffect : Pk;
function ga(e, t) {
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
        if (!ga(e[r], t[r]))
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
      if (!(s === "_owner" && e.$$typeof) && !ga(e[s], t[s]))
        return !1;
    }
    return !0;
  }
  return e !== e && t !== t;
}
function ew(e) {
  return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function Om(e, t) {
  const n = ew(e);
  return Math.round(t * n) / n;
}
const _k = {
  ...hn
}, Ik = _k.useInsertionEffect || ((e) => e());
function Lm(e) {
  const t = m.useRef(e);
  return Ik(() => {
    t.current = e;
  }), t;
}
function Dk(e) {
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
  } = e, [f, d] = m.useState({
    x: 0,
    y: 0,
    strategy: n,
    placement: t,
    middlewareData: {},
    isPositioned: !1
  }), [h, p] = m.useState(r);
  ga(h, r) || p(r);
  const [v, S] = m.useState(null), [j, g] = m.useState(null), y = m.useCallback((D) => {
    D !== E.current && (E.current = D, S(D));
  }, []), x = m.useCallback((D) => {
    D !== k.current && (k.current = D, g(D));
  }, []), C = s || v, b = l || j, E = m.useRef(null), k = m.useRef(null), w = m.useRef(f), M = c != null, N = Lm(c), T = Lm({
    placement: t,
    strategy: n,
    middleware: h,
    ...o && {
      platform: o
    },
    open: u
  }), z = m.useCallback(() => {
    !E.current || !k.current || Rk(E.current, k.current, T.current).then((D) => {
      const A = {
        ...D,
        // The floating element's position may be recomputed while it's closed
        // but still mounted (such as when transitioning out). To ensure
        // `isPositioned` will be `false` initially on the next open, avoid
        // setting it to `true` when `open === false` (must be specified).
        isPositioned: T.current.open !== !1
      };
      P.current && !ga(w.current, A) && (w.current = A, Tt.flushSync(() => {
        d(A);
      }));
    });
  }, [T]);
  nl(() => {
    u === !1 && w.current.isPositioned && (w.current.isPositioned = !1, d((D) => ({
      ...D,
      isPositioned: !1
    })));
  }, [u]);
  const P = m.useRef(!1);
  nl(() => (P.current = !0, () => {
    P.current = !1;
  }), []);
  const R = m.useRef(!1);
  nl(() => {
    if (C && (E.current = C), b && (k.current = b), C && b) {
      if (R.current = !0, N.current)
        return N.current(C, b, z);
      z();
    }
  }, [C, b, z, N, M]), nl(() => {
    C && b && !R.current && z(), R.current = !1;
  }, [C, b, z, M, t, n, h]);
  const _ = m.useMemo(() => ({
    reference: E,
    floating: k,
    setReference: y,
    setFloating: x
  }), [y, x]), L = m.useMemo(() => ({
    reference: C,
    floating: b
  }), [C, b]), O = m.useMemo(() => {
    const D = {
      position: n,
      left: 0,
      top: 0
    };
    if (!L.floating)
      return D;
    const A = Om(L.floating, f.x), I = Om(L.floating, f.y);
    return a ? {
      ...D,
      transform: "translate(" + A + "px, " + I + "px)",
      ...ew(L.floating) >= 1.5 && {
        willChange: "transform"
      }
    } : {
      position: n,
      left: A,
      top: I
    };
  }, [n, a, L.floating, f.x, f.y]);
  return m.useMemo(() => ({
    ...f,
    update: z,
    refs: _,
    elements: L,
    floatingStyles: O
  }), [f, z, _, L, O]);
}
function Tk(e) {
  return {}.hasOwnProperty.call(e, "current");
}
const Mk = (e) => ({
  name: "arrow",
  options: e,
  fn(t) {
    const {
      element: n,
      padding: r
    } = typeof e == "function" ? e(t) : e, o = n && Tk(n) ? n.current : n;
    return o ? kk({
      element: o,
      padding: r
    }).fn(t) : {};
  }
}), Qr = (e) => (t, n) => ({
  ...e(t),
  options: [t, n]
}), Fk = /* @__PURE__ */ Qr(wk), Ak = /* @__PURE__ */ Qr(Sk), Ok = /* @__PURE__ */ Qr(Ek), Lk = /* @__PURE__ */ Qr(jk), zk = /* @__PURE__ */ Qr(Ck), $k = /* @__PURE__ */ Qr(bk), Vk = /* @__PURE__ */ Qr(Mk);
var Bk = Object.defineProperty, Hk = (e, t) => Bk(e, "name", { value: t, configurable: !0 });
function Ep(e) {
  const [t, n] = m.useState(void 0);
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
          let d, h;
          if ("borderBoxSize" in f) {
            const p = f.borderBoxSize, v = Array.isArray(p) ? p[0] : p;
            d = v.inlineSize, h = v.blockSize;
          } else
            d = e.offsetWidth, h = e.offsetHeight;
          d === s && h === l || (s = d, l = h, n({ width: d, height: h }));
        });
      });
      return c.observe(e, { box: "border-box" }), () => {
        window.cancelAnimationFrame(a), c.unobserve(e);
      };
    } else
      n(void 0);
  }, [e]), t;
}
Hk(Ep, "useSize");
var Uk = Object.defineProperty, ur = (e, t) => Uk(e, "name", { value: t, configurable: !0 }), zm = {
  Partial: "partial"
}, Yc = {
  Flip: "flip",
  Shift: "shift"
}, $m = {
  Optimized: "optimized",
  Always: "always"
}, tw = "Popper", [nw, Xa] = /* @__PURE__ */ wr(tw), [Wk, rw] = nw(tw), ow = /* @__PURE__ */ ur((e) => {
  const { __scopePopper: t, children: n } = e, r = m.useRef(null), [o] = m.useState(() => /* @__PURE__ */ new Set()), [s, l] = m.useState(void 0), a = m.useCallback(
    (u) => {
      r.current = u;
      for (const f of o)
        f(u);
    },
    [o]
  ), c = m.useCallback(
    (u) => (o.add(u), () => {
      o.delete(u);
    }),
    [o]
  );
  return /* @__PURE__ */ i.jsx(
    Wk,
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
}, "Popper"), Gk = "PopperAnchor", iw = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ ur(function(t, n) {
    const { __scopePopper: r, virtualRef: o, ...s } = t, l = rw(Gk, r), a = m.useRef(null), c = l.onAnchorChange, u = m.useCallback(
      (v) => {
        a.current = v, v && c(v);
      },
      [c]
    ), f = we(n, u);
    m.useEffect(() => {
      const v = (o == null ? void 0 : o.current) || a.current;
      l.anchorRef.current !== v && c(v);
    });
    const d = l.placementState && Ya(l.placementState), h = d == null ? void 0 : d[0], p = d == null ? void 0 : d[1];
    return o ? null : /* @__PURE__ */ i.jsx(
      ye.div,
      {
        "data-radix-popper-side": h,
        "data-radix-popper-align": p,
        ...s,
        ref: f
      }
    );
  }, "PopperAnchor")
), sw = "PopperContent", [Kk, YD] = nw(sw), lw = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ ur(function(t, n) {
    var ae, ne, te, pe, vn, ro, Lt;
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
      collisionStrategy: h = Yc.Flip,
      sticky: p = zm.Partial,
      hideWhenDetached: v = !1,
      updatePositionStrategy: S = $m.Optimized,
      onPlaced: j,
      ...g
    } = t, y = rw(sw, r), [x, C] = m.useState(null), { anchorRef: b, subscribeToAnchorChange: E } = y;
    Ve(() => (C(b.current), E(C)), [b, E]);
    const [k, w] = m.useState(null), M = we(n, w), [N, T] = m.useState(null), z = Ep(N), P = (z == null ? void 0 : z.width) ?? 0, R = (z == null ? void 0 : z.height) ?? 0, _ = o + (l !== "center" ? "-" + l : ""), L = typeof d == "number" ? d : { top: 0, right: 0, bottom: 0, left: 0, ...d }, O = Array.isArray(f) ? f : [f], D = O.length > 0, A = {
      padding: L,
      boundary: O.filter(aw),
      // with `strategy: 'fixed'`, this is the only way to get it to respect boundaries
      altBoundary: D
    }, { refs: I, floatingStyles: $, placement: F, isPositioned: V, middlewareData: W } = Dk({
      // default to `fixed` strategy so users don't have to pick and we also avoid focus scroll issues
      strategy: "fixed",
      placement: _,
      whileElementsMounted: /* @__PURE__ */ ur((...On) => xk(...On, {
        animationFrame: S === $m.Always
      }), "whileElementsMounted"),
      elements: {
        reference: x
      },
      middleware: [
        Fk({ mainAxis: s + R, alignmentAxis: a }),
        u && Ak({
          mainAxis: !0,
          crossAxis: h === Yc.Shift,
          // Spread rather than passing `limiter: undefined`, which
          // `exactOptionalPropertyTypes` rejects for Floating UI's optional option.
          ...p === zm.Partial ? { limiter: Ok() } : {},
          ...A
        }),
        u && h === Yc.Flip && Lk({ ...A }),
        zk({
          ...A,
          apply: /* @__PURE__ */ ur(({ elements: On, rects: br, availableWidth: Ts, availableHeight: Ms }) => {
            const { width: pc, height: hc } = br.reference, zt = On.floating.style;
            zt.setProperty("--radix-popper-available-width", `${Ts}px`), zt.setProperty("--radix-popper-available-height", `${Ms}px`), zt.setProperty("--radix-popper-anchor-width", `${pc}px`), zt.setProperty("--radix-popper-anchor-height", `${hc}px`);
          }, "apply")
        }),
        N && Vk({ element: N, padding: c }),
        Xk({ arrowWidth: P, arrowHeight: R }),
        v && // `hide` detects whether the anchor (reference) is clipped, so when
        // no explicit `collisionBoundary` is set we omit `boundary` entirely
        // and fall back to Floating UI's default clipping ancestors (e.g. a
        // scrollable menu). This lets an occluded submenu hide once its anchor
        // scrolls out of view (#3237). The collision/size middlewares
        // deliberately keep the viewport-based default to avoid clamping
        // content rendered inside transformed or overflow-clipping portal
        // containers. The key is omitted rather than set to `undefined`
        // because `exactOptionalPropertyTypes` rejects the explicit value.
        $k(
          D ? { strategy: "referenceHidden", ...A } : {
            strategy: "referenceHidden",
            padding: A.padding,
            altBoundary: A.altBoundary
          }
        )
      ]
    }), H = y.setPlacementState;
    Ve(() => (H(F), () => {
      H(void 0);
    }), [F, H]);
    const [U, Y] = Ya(F), se = pn(j);
    Ve(() => {
      V && (se == null || se());
    }, [V, se]);
    const re = (ae = W.arrow) == null ? void 0 : ae.x, he = (ne = W.arrow) == null ? void 0 : ne.y, An = ((te = W.arrow) == null ? void 0 : te.centerOffset) !== 0, [X, le] = m.useState();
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
            (vn = W.transformOrigin) == null ? void 0 : vn.y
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
          Kk,
          {
            scope: r,
            placedSide: U,
            placedAlign: Y,
            onArrowChange: T,
            arrowX: re,
            arrowY: he,
            shouldHideArrow: An,
            children: /* @__PURE__ */ i.jsx(
              ye.div,
              {
                "data-side": U,
                "data-align": Y,
                ...g,
                ref: M,
                style: {
                  ...g.style,
                  // if the PopperContent hasn't been placed yet (not all
                  // measurements done) we prevent animations so that users'
                  // animations don't kick in too early from the wrong sides.
                  animation: V ? (Lt = g.style) == null ? void 0 : Lt.animation : "none"
                }
              }
            )
          }
        )
      }
    );
  }, "PopperContent")
);
function aw(e) {
  return e !== null;
}
ur(aw, "isNotNull");
var Xk = /* @__PURE__ */ ur((e) => ({
  name: "transformOrigin",
  options: e,
  fn(t) {
    var j, g, y;
    const { placement: n, rects: r, middlewareData: o } = t, l = ((j = o.arrow) == null ? void 0 : j.centerOffset) !== 0, a = l ? 0 : e.arrowWidth, c = l ? 0 : e.arrowHeight, [u, f] = Ya(n), d = { start: "0%", center: "50%", end: "100%" }[f], h = (((g = o.arrow) == null ? void 0 : g.x) ?? 0) + a / 2, p = (((y = o.arrow) == null ? void 0 : y.y) ?? 0) + c / 2;
    let v = "", S = "";
    return u === "bottom" ? (v = l ? d : `${h}px`, S = `${-c}px`) : u === "top" ? (v = l ? d : `${h}px`, S = `${r.floating.height + c}px`) : u === "right" ? (v = `${-c}px`, S = l ? d : `${p}px`) : u === "left" && (v = `${r.floating.width + c}px`, S = l ? d : `${p}px`), { data: { x: v, y: S } };
  }
}), "transformOrigin");
function Ya(e) {
  const [t, n = "center"] = e.split("-");
  return [t, n];
}
ur(Ya, "getSideAndAlignFromPlacement");
var Yk = Object.defineProperty, Zr = (e, t) => Yk(e, "name", { value: t, configurable: !0 }), qk = m.createContext(null), Rp = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ Zr(function(t, n) {
    var h;
    const { container: r, ...o } = t, s = m.useContext(qk), l = m.useContext(Np), a = m.useRef(null), c = m.useCallback(
      (p) => {
        var v;
        (v = a.current) == null || v.call(a), a.current = p && l ? l.register(p) : null;
      },
      [l]
    ), u = we(n, c);
    if (!Qk())
      return null;
    const d = r || s || ((h = globalThis == null ? void 0 : globalThis.document) == null ? void 0 : h.body) || null;
    return d ? Tt.createPortal(/* @__PURE__ */ i.jsx(ye.div, { ...o, ref: u }), d) : null;
  }, "Portal")
), Np = m.createContext(null);
function qa({ registry: e, children: t }) {
  return /* @__PURE__ */ i.jsx(Np.Provider, { value: e, children: t });
}
Zr(qa, "PortalRegistryProvider");
function Qa() {
  const e = m.useContext(Np), [t] = m.useState(() => {
    const n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set();
    return {
      elements: n,
      register(o) {
        n.add(o);
        for (const l of r)
          Id(l, o);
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
          Id(s, l);
        return () => {
          r.delete(s);
        };
      }
    };
  });
  return t;
}
Zr(Qa, "usePortalRegistry");
function Id(e, t) {
  const n = e.listener(t);
  n && e.cleanups.set(t, n);
}
Zr(Id, "notifySubscription");
var cw = hn[" useSyncExternalStore ".trim().toString()];
function uw() {
  return () => {
  };
}
Zr(uw, "subscribe");
function dw() {
  return cw(
    uw,
    () => !0,
    () => !1
  );
}
Zr(dw, "useIsHydratedModern");
function fw() {
  const [e, t] = m.useState(!1);
  return Ve(() => t(!0), []), e;
}
Zr(fw, "useIsHydratedLegacy");
var Qk = typeof cw == "function" ? dw : fw, Zk = Object.defineProperty, In = (e, t) => Zk(e, "name", { value: t, configurable: !0 });
function pw(e, t) {
  const [n, r] = m.useState(e), o = m.useRef(n), s = m.useCallback(
    (l) => {
      const c = t[o.current][l];
      c !== void 0 && (o.current = c, r(c));
    },
    [t]
  );
  return [n, s];
}
In(pw, "useStateMachine");
var ti = /* @__PURE__ */ In((e) => {
  const { present: t, children: n } = e, r = hw(t), o = typeof n == "function" ? n({ present: r.isPresent }) : m.Children.only(n), s = mw(r.ref, gw(o));
  return typeof n == "function" || r.isPresent ? m.cloneElement(o, { ref: s }) : null;
}, "Presence"), Jk = {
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
function hw(e) {
  const [t, n] = m.useState(), r = m.useRef(null), o = m.useRef(e), s = m.useRef("none"), l = m.useRef(void 0), a = e ? "mounted" : "unmounted", [c, u] = pw(a, Jk);
  return m.useEffect(() => {
    c === "mounted" ? (s.current = l.current ?? ho(r.current), l.current = void 0) : s.current = "none";
  }, [c]), Ve(() => {
    const f = r.current, d = o.current;
    if (d !== e) {
      const p = s.current, v = ho(f);
      e ? (l.current = v, u("MOUNT")) : v === "none" || (f == null ? void 0 : f.display) === "none" ? u("UNMOUNT") : u(d && p !== v ? "ANIMATION_OUT" : "UNMOUNT"), o.current = e;
    }
  }, [e, u]), Ve(() => {
    if (t) {
      let f;
      const d = t.ownerDocument.defaultView ?? window, h = /* @__PURE__ */ In((v) => {
        const j = ho(r.current).includes(CSS.escape(v.animationName));
        if (v.target === t && j && (u("ANIMATION_END"), !o.current)) {
          const g = t.style.animationFillMode;
          t.style.animationFillMode = "forwards", f = d.setTimeout(() => {
            t.style.animationFillMode === "forwards" && (t.style.animationFillMode = g);
          });
        }
      }, "handleAnimationEnd"), p = /* @__PURE__ */ In((v) => {
        v.target === t && (s.current = ho(r.current));
      }, "handleAnimationStart");
      return t.addEventListener("animationstart", p), t.addEventListener("animationcancel", h), t.addEventListener("animationend", h), () => {
        d.clearTimeout(f), t.removeEventListener("animationstart", p), t.removeEventListener("animationcancel", h), t.removeEventListener("animationend", h);
      };
    } else
      u("ANIMATION_END");
  }, [t, u]), {
    isPresent: ["mounted", "unmountSuspended"].includes(c),
    ref: m.useCallback((f) => {
      if (f) {
        const d = getComputedStyle(f);
        r.current = d, l.current = ho(d);
      } else
        r.current = null;
      n(f);
    }, [])
  };
}
In(hw, "usePresence");
function Pl(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
In(Pl, "setRef");
function mw(...e) {
  const t = m.useRef(e);
  t.current = e;
  const n = m.useRef([]);
  return m.useCallback((r) => {
    if (r === null) {
      const a = n.current;
      n.current = [];
      for (const c of a)
        Pl(c, null);
      return;
    }
    const o = t.current;
    n.current = o;
    let s = !1;
    const l = o.map((a) => {
      const c = Pl(a, r);
      return !s && typeof c == "function" && (s = !0), c;
    });
    if (s)
      return () => {
        n.current = [];
        for (let a = 0; a < l.length; a++) {
          const c = l[a];
          typeof c == "function" ? c() : Pl(o[a], null);
        }
      };
  }, []);
}
In(mw, "useStableComposedRefs");
function ho(e) {
  return (e == null ? void 0 : e.animationName) || "none";
}
In(ho, "getAnimationName");
function gw(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
In(gw, "getElementRef");
var eE = Object.defineProperty, tE = (e, t) => eE(e, "name", { value: t, configurable: !0 }), Vm = hn[" useEffectEvent ".trim().toString()], Bm = hn[" useInsertionEffect ".trim().toString()];
function vw(e) {
  if (typeof Vm == "function")
    return Vm(e);
  const t = m.useRef(() => {
    throw new Error("Cannot call an event handler while rendering.");
  });
  return typeof Bm == "function" ? Bm(() => {
    t.current = e;
  }) : Ve(() => {
    t.current = e;
  }), m.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
tE(vw, "useEffectEvent");
var nE = Object.defineProperty, Es = (e, t) => nE(e, "name", { value: t, configurable: !0 }), rE = hn[" useInsertionEffect ".trim().toString()] || Ve;
function Ko({
  prop: e,
  defaultProp: t,
  onChange: n = /* @__PURE__ */ Es(() => {
  }, "onChange"),
  caller: r
}) {
  const [o, s, l] = yw({
    defaultProp: t,
    onChange: n
  }), a = e !== void 0, c = a ? e : o, u = m.useCallback(
    (f) => {
      var d;
      if (a) {
        const h = xw(f) ? f(e) : f;
        h !== e && ((d = l.current) == null || d.call(l, h));
      } else
        s(f);
    },
    [a, e, s, l]
  );
  return [c, u];
}
Es(Ko, "useControllableState");
function yw({
  defaultProp: e,
  onChange: t
}) {
  const [n, r] = m.useState(e), o = m.useRef(n), s = m.useRef(t);
  return rE(() => {
    s.current = t;
  }, [t]), m.useEffect(() => {
    var l;
    o.current !== n && ((l = s.current) == null || l.call(s, n), o.current = n);
  }, [n, o]), [n, r, s];
}
Es(yw, "useUncontrolledState");
function xw(e) {
  return typeof e == "function";
}
Es(xw, "isFunction");
var Hm = Symbol("RADIX:SYNC_STATE");
function oE(e, t, n, r) {
  const { prop: o, defaultProp: s, onChange: l, caller: a } = t, c = o !== void 0, u = vw(l), f = [{ ...n, state: s }];
  r && f.push(r);
  const [d, h] = m.useReducer(
    (j, g) => {
      if (g.type === Hm)
        return { ...j, state: g.state };
      const y = e(j, g);
      return c && !Object.is(y.state, j.state) && u(y.state), y;
    },
    ...f
  ), p = d.state, v = m.useRef(p);
  m.useEffect(() => {
    v.current !== p && (v.current = p, c || u(p));
  }, [p, v, c]);
  const S = m.useMemo(() => o !== void 0 ? { ...d, state: o } : d, [d, o]);
  return m.useEffect(() => {
    c && !Object.is(o, d.state) && h({ type: Hm, state: o });
  }, [o, d.state, c]), [S, h];
}
Es(oE, "useControllableStateReducer");
var iE = Object.freeze({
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
}), sE = Object.defineProperty, ie = (e, t) => sE(e, "name", { value: t, configurable: !0 }), vi = /* @__PURE__ */ new WeakMap(), rl = /* @__PURE__ */ new WeakMap(), qc = 0, Qc = /* @__PURE__ */ new Map(), lE = /* @__PURE__ */ new Set([
  //
  "link",
  "meta",
  "noscript",
  "script",
  "style",
  "template"
]), Um = "[aria-live], [data-radix-aria-hidden-exclude]", Dd = "radix-aria-hidden-exclude-mount", Td = "radix-aria-hidden-exclude-unmount";
function aE(e) {
  Ip(
    e,
    new Event(Dd, { bubbles: !0, composed: !0 })
  );
}
ie(aE, "notifyExcludedElementMounted");
function cE(e) {
  Ip(
    e,
    new Event(Td, { bubbles: !0, composed: !0 })
  );
}
ie(cE, "notifyExcludedElementUnmounting");
var Wm;
function ww() {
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
ie(ww, "getNativeDomMembers");
function Oe() {
  return Wm ?? (Wm = ww()), Wm;
}
ie(Oe, "getNativeDom");
function Za(e) {
  return Oe().nodeType.call(e) === Node.ELEMENT_NODE;
}
ie(Za, "isElement");
function ds(e) {
  return Oe().parentNode.call(e);
}
ie(ds, "getParentNode");
function Sw(e) {
  return Oe().parentElement.call(e);
}
ie(Sw, "getParentElement");
function _l(e) {
  return Oe().isConnected.call(e);
}
ie(_l, "isConnected");
function Rt(e, t) {
  return Oe().contains.call(e, t);
}
ie(Rt, "contains");
function va(e) {
  return Oe().localName.call(e);
}
ie(va, "getLocalName");
function Pp(e) {
  return Za(e) ? Oe().firstElementChild.call(e) : e.firstElementChild;
}
ie(Pp, "getFirstElementChild");
function _p(e) {
  return Oe().nextElementSibling.call(e);
}
ie(_p, "getNextElementSibling");
function jw(e, t) {
  return Oe().getAttribute.call(e, t);
}
ie(jw, "getAttribute");
function Md(e, t, n) {
  Oe().setAttribute.call(e, t, n);
}
ie(Md, "setAttribute");
function Fd(e, t) {
  Oe().removeAttribute.call(e, t);
}
ie(Fd, "removeAttribute");
function Ad(e, t) {
  return Za(e) ? Oe().querySelectorAll.call(e, t) : e.querySelectorAll(t);
}
ie(Ad, "querySelectorAll");
function Il(e) {
  const t = [], n = /* @__PURE__ */ ie((r) => {
    "assignedNodes" in r && typeof r.assignedNodes == "function" && r.assignedNodes().length > 0 && t.push(r);
  }, "addIfRendering");
  Za(e) && va(e) === "slot" && n(e);
  for (let r = Pp(e); r !== null; r = _p(r)) {
    va(r) === "slot" && n(r);
    for (const o of Oe().getElementsByTagName.call(r, "slot"))
      n(o);
  }
  return t;
}
ie(Il, "getRenderingSlots");
function Od(e, t, n) {
  Oe().addEventListener.call(e, t, n);
}
ie(Od, "addEventListener");
function Ld(e, t, n) {
  Oe().removeEventListener.call(e, t, n);
}
ie(Ld, "removeEventListener");
function Ip(e, t) {
  Oe().dispatchEvent.call(e, t);
}
ie(Ip, "dispatchEvent");
function Fr(e) {
  const t = ds(e);
  return t ? Oe().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ? t : null : Fr(t) : null;
}
ie(Fr, "getContainingShadowRoot");
function Cw(e) {
  var t;
  return ((t = Fr(e)) == null ? void 0 : t.host) ?? null;
}
ie(Cw, "unwrapHost");
function zd(e) {
  return e.composedPath()[0] ?? e.target;
}
ie(zd, "getEventTarget");
function bw(e) {
  const t = ds(e);
  return t && Oe().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ?? null : Sw(e);
}
ie(bw, "getComposedParentElement");
function Dp(e, t) {
  if (Rt(e, t))
    return t;
  const n = Cw(t);
  return n && Rt(e, n) ? n : null;
}
ie(Dp, "getCorrectedTarget");
function kw(e, t) {
  const n = /* @__PURE__ */ new Map();
  for (const r of t) {
    const o = Dp(e, r);
    o && n.set(r, o);
  }
  return n;
}
ie(kw, "correctTargets");
function Tp(e, t, n, r) {
  const o = kw(t, e), s = Qc.get(n) ?? /* @__PURE__ */ new WeakMap();
  Qc.set(n, s);
  const l = /* @__PURE__ */ new Set(), a = /* @__PURE__ */ new WeakSet(), c = new Map(o);
  for (const P of Ad(t, Um))
    c.set(P, P);
  const u = /* @__PURE__ */ new Set();
  for (const [P, R] of o) {
    if (R === P)
      continue;
    a.add(R);
    const _ = Fr(P);
    _ && !y(R) && (u.add(_), S(_));
  }
  let f = /* @__PURE__ */ new Set(), d = /* @__PURE__ */ new Set(), h = !1;
  v(t, c.values());
  for (const P of u)
    j(P);
  return qc++, Od(t, Dd, E), Od(t, Td, k), Object.assign(/* @__PURE__ */ ie(() => {
    h = !0, Ld(t, Dd, E), Ld(t, Td, k);
    for (const P of l)
      C(P);
    qc--, qc || (vi = /* @__PURE__ */ new WeakMap(), rl = /* @__PURE__ */ new WeakMap(), Qc.clear());
  }, "undo"), {
    keep(P) {
      return h || w(P), () => M(P);
    }
  });
  function v(P, R) {
    f = /* @__PURE__ */ new Set(), d = new Set(c.keys());
    for (const _ of R)
      T(_);
    z(P), f.clear(), d.clear();
  }
  function S(P) {
    a.add(P.host);
    for (const R of Ad(P, Um))
      c.has(R) || c.set(R, P.host);
  }
  function j(P) {
    const R = Il(P);
    for (const _ of c.keys())
      Rt(P, _) && R.push(_);
    v(P, R);
  }
  function g(P, R) {
    return P !== null && Rt(P, R) && Il(R).length > 0;
  }
  function y(P) {
    for (const R of c.keys())
      if (Rt(R, P))
        return !0;
    return !1;
  }
  function x(P) {
    const R = jw(P, r), _ = r === "inert" ? R !== null : R !== null && R !== "false", L = (vi.get(P) || 0) + 1, O = (s.get(P) || 0) + 1;
    vi.set(P, L), s.set(P, O), l.add(P), L === 1 && _ && rl.set(P, !0), O === 1 && Md(P, n, "true"), _ || Md(P, r, "true");
  }
  function C(P) {
    const R = vi.get(P) - 1, _ = s.get(P) - 1;
    vi.set(P, R), s.set(P, _), l.delete(P), R || (rl.has(P) || Fd(P, r), rl.delete(P)), _ || Fd(P, n);
  }
  function b(P) {
    for (const [R, _] of c)
      if (Rt(P, R) || _ !== R && Rt(P, _))
        return !0;
    return !1;
  }
  function E(P) {
    w(zd(P));
  }
  function k(P) {
    M(zd(P));
  }
  function w(P) {
    if (c.has(P))
      return;
    const R = Dp(t, P);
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
    if (C(_), Rt(_, P)) {
      const A = Fr(_) !== null;
      v(_, [
        P,
        ...A ? Il(_) : []
      ]);
      return;
    }
    const D = Fr(P);
    D && S(D), v(_, [R]), D && j(D);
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
      if (h || _l(P))
        return;
      c.delete(P);
      for (const [I, $] of c)
        $ !== I && !_l(I) && c.delete(I);
      let D = null;
      for (const I of _)
        if (_l(I)) {
          if (b(I) || y(I))
            break;
          a.has(I) && !g(O, I) && (D = I);
        }
      if (!D)
        return;
      const A = O !== null && Rt(D, R);
      for (const I of l)
        (Rt(D, I) || A && Rt(O, I)) && C(I);
      x(D);
    });
  }
  function N(P) {
    return ds(P) === t ? null : bw(P);
  }
  function T(P) {
    !P || f.has(P) || (f.add(P), T(ds(P)));
  }
  function z(P) {
    if (!(!P || d.has(P))) {
      a.add(P);
      for (let R = Pp(P); R !== null; R = _p(R))
        if (!lE.has(va(R)))
          if (f.has(R))
            z(R);
          else
            try {
              x(R);
            } catch {
            }
    }
  }
}
ie(Tp, "applyAttributeToOthers");
function Rs(e, t, n = "data-aria-hidden") {
  return Tp(e, t, n, "aria-hidden");
}
ie(Rs, "hideOthers");
function Ew(e, t, n = "data-inert-ed") {
  return Tp(e, t, n, "inert");
}
ie(Ew, "inertOthers");
function Rw() {
  return typeof HTMLElement < "u" && HTMLElement.prototype.hasOwnProperty("inert");
}
ie(Rw, "supportsInert");
function uE(e, t, n = "data-suppressed") {
  return (Rw() ? Ew : Rs)(e, t, n);
}
ie(uE, "suppressOthers");
var dE = Object.defineProperty, Nw = (e, t) => dE(e, "name", { value: t, configurable: !0 });
function fE(e, t) {
  return e.width === t.width && e.height === t.height && e.top === t.top && e.right === t.right && e.bottom === t.bottom && e.left === t.left;
}
Nw(fE, "rectEquals");
function $d(e, [t, n]) {
  return Math.min(n, Math.max(t, e));
}
Nw($d, "clamp");
var an = function() {
  return an = Object.assign || function(t) {
    for (var n, r = 1, o = arguments.length; r < o; r++) {
      n = arguments[r];
      for (var s in n) Object.prototype.hasOwnProperty.call(n, s) && (t[s] = n[s]);
    }
    return t;
  }, an.apply(this, arguments);
};
function Pw(e, t) {
  var n = {};
  for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
  if (e != null && typeof Object.getOwnPropertySymbols == "function")
    for (var o = 0, r = Object.getOwnPropertySymbols(e); o < r.length; o++)
      t.indexOf(r[o]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[o]) && (n[r[o]] = e[r[o]]);
  return n;
}
function pE(e, t, n) {
  if (n || arguments.length === 2) for (var r = 0, o = t.length, s; r < o; r++)
    (s || !(r in t)) && (s || (s = Array.prototype.slice.call(t, 0, r)), s[r] = t[r]);
  return e.concat(s || Array.prototype.slice.call(t));
}
var Dl = "right-scroll-bar-position", Tl = "width-before-scroll-bar", hE = "with-scroll-bars-hidden", mE = "--removed-body-scroll-bar-size";
function Zc(e, t) {
  return typeof e == "function" ? e(t) : e && (e.current = t), e;
}
function gE(e, t) {
  var n = m.useState(function() {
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
var vE = typeof window < "u" ? m.useLayoutEffect : m.useEffect, Gm = /* @__PURE__ */ new WeakMap();
function yE(e, t) {
  var n = gE(null, function(r) {
    return e.forEach(function(o) {
      return Zc(o, r);
    });
  });
  return vE(function() {
    var r = Gm.get(n);
    if (r) {
      var o = new Set(r), s = new Set(e), l = n.current;
      o.forEach(function(a) {
        s.has(a) || Zc(a, null);
      }), s.forEach(function(a) {
        o.has(a) || Zc(a, l);
      });
    }
    Gm.set(n, e);
  }, [e]), n;
}
function xE(e) {
  return e;
}
function wE(e, t) {
  t === void 0 && (t = xE);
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
function SE(e) {
  e === void 0 && (e = {});
  var t = wE(null);
  return t.options = an({ async: !0, ssr: !1 }, e), t;
}
var _w = function(e) {
  var t = e.sideCar, n = Pw(e, ["sideCar"]);
  if (!t)
    throw new Error("Sidecar: please provide `sideCar` property to import the right car");
  var r = t.read();
  if (!r)
    throw new Error("Sidecar medium not found");
  return m.createElement(r, an({}, n));
};
_w.isSideCarExport = !0;
function jE(e, t) {
  return e.useMedium(t), _w;
}
var Iw = SE(), Jc = function() {
}, Ja = m.forwardRef(function(e, t) {
  var n = m.useRef(null), r = m.useState({
    onScrollCapture: Jc,
    onWheelCapture: Jc,
    onTouchMoveCapture: Jc
  }), o = r[0], s = r[1], l = e.forwardProps, a = e.children, c = e.className, u = e.removeScrollBar, f = e.enabled, d = e.shards, h = e.sideCar, p = e.noRelative, v = e.noIsolation, S = e.inert, j = e.allowPinchZoom, g = e.as, y = g === void 0 ? "div" : g, x = e.gapMode, C = Pw(e, ["forwardProps", "children", "className", "removeScrollBar", "enabled", "shards", "sideCar", "noRelative", "noIsolation", "inert", "allowPinchZoom", "as", "gapMode"]), b = h, E = yE([n, t]), k = an(an({}, C), o);
  return m.createElement(
    m.Fragment,
    null,
    f && m.createElement(b, { sideCar: Iw, removeScrollBar: u, shards: d, noRelative: p, noIsolation: v, inert: S, setCallbacks: s, allowPinchZoom: !!j, lockRef: n, gapMode: x }),
    l ? m.cloneElement(m.Children.only(a), an(an({}, k), { ref: E })) : m.createElement(y, an({}, k, { className: c, ref: E }), a)
  );
});
Ja.defaultProps = {
  enabled: !0,
  removeScrollBar: !0,
  inert: !1
};
Ja.classNames = {
  fullWidth: Tl,
  zeroRight: Dl
};
var CE = function() {
  if (typeof __webpack_nonce__ < "u")
    return __webpack_nonce__;
};
function bE() {
  if (!document)
    return null;
  var e = document.createElement("style");
  e.type = "text/css";
  var t = CE();
  return t && e.setAttribute("nonce", t), e;
}
function kE(e, t) {
  e.styleSheet ? e.styleSheet.cssText = t : e.appendChild(document.createTextNode(t));
}
function EE(e) {
  var t = document.head || document.getElementsByTagName("head")[0];
  t.appendChild(e);
}
var RE = function() {
  var e = 0, t = null;
  return {
    add: function(n) {
      e == 0 && (t = bE()) && (kE(t, n), EE(t)), e++;
    },
    remove: function() {
      e--, !e && t && (t.parentNode && t.parentNode.removeChild(t), t = null);
    }
  };
}, NE = function() {
  var e = RE();
  return function(t, n) {
    m.useEffect(function() {
      return e.add(t), function() {
        e.remove();
      };
    }, [t && n]);
  };
}, Dw = function() {
  var e = NE(), t = function(n) {
    var r = n.styles, o = n.dynamic;
    return e(r, o), null;
  };
  return t;
}, PE = {
  left: 0,
  top: 0,
  right: 0,
  gap: 0
}, eu = function(e) {
  return parseInt(e || "", 10) || 0;
}, _E = function(e) {
  var t = window.getComputedStyle(document.body), n = t[e === "padding" ? "paddingLeft" : "marginLeft"], r = t[e === "padding" ? "paddingTop" : "marginTop"], o = t[e === "padding" ? "paddingRight" : "marginRight"];
  return [eu(n), eu(r), eu(o)];
}, IE = function(e) {
  if (e === void 0 && (e = "margin"), typeof window > "u")
    return PE;
  var t = _E(e), n = document.documentElement.clientWidth, r = window.innerWidth;
  return {
    left: t[0],
    top: t[1],
    right: t[2],
    gap: Math.max(0, r - n + t[2] - t[0])
  };
}, DE = Dw(), Fo = "data-scroll-locked", TE = function(e, t, n, r) {
  var o = e.left, s = e.top, l = e.right, a = e.gap;
  return n === void 0 && (n = "margin"), `
  .`.concat(hE, ` {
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
  
  .`).concat(Tl, ` {
    margin-right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Dl, " .").concat(Dl, ` {
    right: 0 `).concat(r, `;
  }
  
  .`).concat(Tl, " .").concat(Tl, ` {
    margin-right: 0 `).concat(r, `;
  }
  
  body[`).concat(Fo, `] {
    `).concat(mE, ": ").concat(a, `px;
  }
`);
}, Km = function() {
  var e = parseInt(document.body.getAttribute(Fo) || "0", 10);
  return isFinite(e) ? e : 0;
}, ME = function() {
  m.useEffect(function() {
    return document.body.setAttribute(Fo, (Km() + 1).toString()), function() {
      var e = Km() - 1;
      e <= 0 ? document.body.removeAttribute(Fo) : document.body.setAttribute(Fo, e.toString());
    };
  }, []);
}, FE = function(e) {
  var t = e.noRelative, n = e.noImportant, r = e.gapMode, o = r === void 0 ? "margin" : r;
  ME();
  var s = m.useMemo(function() {
    return IE(o);
  }, [o]);
  return m.createElement(DE, { styles: TE(s, !t, o, n ? "" : "!important") });
}, Vd = !1;
if (typeof window < "u")
  try {
    var ol = Object.defineProperty({}, "passive", {
      get: function() {
        return Vd = !0, !0;
      }
    });
    window.addEventListener("test", ol, ol), window.removeEventListener("test", ol, ol);
  } catch {
    Vd = !1;
  }
var lo = Vd ? { passive: !1 } : !1, AE = function(e) {
  return e.tagName === "TEXTAREA";
}, Tw = function(e, t) {
  if (!(e instanceof Element))
    return !1;
  var n = window.getComputedStyle(e);
  return (
    // not-not-scrollable
    n[t] !== "hidden" && // contains scroll inside self
    !(n.overflowY === n.overflowX && !AE(e) && n[t] === "visible")
  );
}, OE = function(e) {
  return Tw(e, "overflowY");
}, LE = function(e) {
  return Tw(e, "overflowX");
}, Xm = function(e, t) {
  var n = t.ownerDocument, r = t;
  do {
    typeof ShadowRoot < "u" && r instanceof ShadowRoot && (r = r.host);
    var o = Mw(e, r);
    if (o) {
      var s = Fw(e, r), l = s[1], a = s[2];
      if (l > a)
        return !0;
    }
    r = r.parentNode;
  } while (r && r !== n.body);
  return !1;
}, zE = function(e) {
  var t = e.scrollTop, n = e.scrollHeight, r = e.clientHeight;
  return [
    t,
    n,
    r
  ];
}, $E = function(e) {
  var t = e.scrollLeft, n = e.scrollWidth, r = e.clientWidth;
  return [
    t,
    n,
    r
  ];
}, Mw = function(e, t) {
  return e === "v" ? OE(t) : LE(t);
}, Fw = function(e, t) {
  return e === "v" ? zE(t) : $E(t);
}, VE = function(e, t) {
  return e === "h" && t === "rtl" ? -1 : 1;
}, BE = function(e, t, n, r, o) {
  var s = VE(e, window.getComputedStyle(t).direction), l = s * r, a = n.target, c = t.contains(a), u = !1, f = l > 0, d = 0, h = 0;
  do {
    if (!a)
      break;
    var p = Fw(e, a), v = p[0], S = p[1], j = p[2], g = S - j - s * v;
    (v || g) && Mw(e, a) && (d += g, h += v);
    var y = a.parentNode;
    a = y && y.nodeType === Node.DOCUMENT_FRAGMENT_NODE ? y.host : y;
  } while (
    // portaled content
    !c && a !== document.body || // self content
    c && (t.contains(a) || t === a)
  );
  return (f && Math.abs(d) < 1 || !f && Math.abs(h) < 1) && (u = !0), u;
}, il = function(e) {
  return "changedTouches" in e ? [e.changedTouches[0].clientX, e.changedTouches[0].clientY] : [0, 0];
}, Ym = function(e) {
  return [e.deltaX, e.deltaY];
}, qm = function(e) {
  return e && "current" in e ? e.current : e;
}, HE = function(e, t) {
  return e[0] === t[0] && e[1] === t[1];
}, UE = function(e) {
  return `
  .block-interactivity-`.concat(e, ` {pointer-events: none;}
  .allow-interactivity-`).concat(e, ` {pointer-events: all;}
`);
}, WE = 0, ao = [];
function GE(e) {
  var t = m.useRef([]), n = m.useRef([0, 0]), r = m.useRef(), o = m.useState(WE++)[0], s = m.useState(Dw)[0], l = m.useRef(e);
  m.useEffect(function() {
    l.current = e;
  }, [e]), m.useEffect(function() {
    if (e.inert) {
      document.body.classList.add("block-interactivity-".concat(o));
      var S = pE([e.lockRef.current], (e.shards || []).map(qm), !0).filter(Boolean);
      return S.forEach(function(j) {
        return j.classList.add("allow-interactivity-".concat(o));
      }), function() {
        document.body.classList.remove("block-interactivity-".concat(o)), S.forEach(function(j) {
          return j.classList.remove("allow-interactivity-".concat(o));
        });
      };
    }
  }, [e.inert, e.lockRef.current, e.shards]);
  var a = m.useCallback(function(S, j) {
    if ("touches" in S && S.touches.length === 2 || S.type === "wheel" && S.ctrlKey)
      return !l.current.allowPinchZoom;
    var g = il(S), y = n.current, x = "deltaX" in S ? S.deltaX : y[0] - g[0], C = "deltaY" in S ? S.deltaY : y[1] - g[1], b, E = S.target, k = Math.abs(x) > Math.abs(C) ? "h" : "v";
    if ("touches" in S && k === "h" && E.type === "range")
      return !1;
    var w = window.getSelection(), M = w && w.anchorNode, N = M ? M === E || M.contains(E) : !1;
    if (N)
      return !1;
    var T = Xm(k, E);
    if (!T)
      return !0;
    if (T ? b = k : (b = k === "v" ? "h" : "v", T = Xm(k, E)), !T)
      return !1;
    if (!r.current && "changedTouches" in S && (x || C) && (r.current = b), !b)
      return !0;
    var z = r.current || b;
    return BE(z, j, S, z === "h" ? x : C);
  }, []), c = m.useCallback(function(S) {
    var j = S;
    if (!(!ao.length || ao[ao.length - 1] !== s)) {
      var g = "deltaY" in j ? Ym(j) : il(j), y = t.current.filter(function(b) {
        return b.name === j.type && (b.target === j.target || j.target === b.shadowParent) && HE(b.delta, g);
      })[0];
      if (y && y.should) {
        j.cancelable && j.preventDefault();
        return;
      }
      if (!y) {
        var x = (l.current.shards || []).map(qm).filter(Boolean).filter(function(b) {
          return b.contains(j.target);
        }), C = x.length > 0 ? a(j, x[0]) : !l.current.noIsolation;
        C && j.cancelable && j.preventDefault();
      }
    }
  }, []), u = m.useCallback(function(S, j, g, y) {
    var x = { name: S, delta: j, target: g, should: y, shadowParent: KE(g) };
    t.current.push(x), setTimeout(function() {
      t.current = t.current.filter(function(C) {
        return C !== x;
      });
    }, 1);
  }, []), f = m.useCallback(function(S) {
    n.current = il(S), r.current = void 0;
  }, []), d = m.useCallback(function(S) {
    u(S.type, Ym(S), S.target, a(S, e.lockRef.current));
  }, []), h = m.useCallback(function(S) {
    u(S.type, il(S), S.target, a(S, e.lockRef.current));
  }, []);
  m.useEffect(function() {
    return ao.push(s), e.setCallbacks({
      onScrollCapture: d,
      onWheelCapture: d,
      onTouchMoveCapture: h
    }), document.addEventListener("wheel", c, lo), document.addEventListener("touchmove", c, lo), document.addEventListener("touchstart", f, lo), function() {
      ao = ao.filter(function(S) {
        return S !== s;
      }), document.removeEventListener("wheel", c, lo), document.removeEventListener("touchmove", c, lo), document.removeEventListener("touchstart", f, lo);
    };
  }, []);
  var p = e.removeScrollBar, v = e.inert;
  return m.createElement(
    m.Fragment,
    null,
    v ? m.createElement(s, { styles: UE(o) }) : null,
    p ? m.createElement(FE, { noRelative: e.noRelative, gapMode: e.gapMode }) : null
  );
}
function KE(e) {
  for (var t = null; e !== null; )
    e instanceof ShadowRoot && (t = e.host, e = e.host), e = e.parentNode;
  return t;
}
const XE = jE(Iw, GE);
var ec = m.forwardRef(function(e, t) {
  return m.createElement(Ja, an({}, e, { ref: t, sideCar: XE }));
});
ec.classNames = Ja.classNames;
var YE = Object.defineProperty, de = (e, t) => YE(e, "name", { value: t, configurable: !0 }), Qm = {
  ItemAligned: "item-aligned",
  Popper: "popper"
}, qE = {
  RTL: "rtl"
}, QE = [" ", "Enter", "ArrowUp", "ArrowDown"], ZE = [" ", "Enter"], Xo = "Select", [tc, Mp, JE] = /* @__PURE__ */ yx(Xo), [Jr, qD] = /* @__PURE__ */ wr(Xo, [
  JE,
  Xa
]), Fp = Xa(), [eR, eo] = Jr(Xo), [tR, nR] = Jr(Xo);
function Aw(e) {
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
    disabled: h,
    required: p,
    form: v,
    // @ts-expect-error internal render prop used by `Select` to compose its default parts
    internal_do_not_use_render: S
  } = e, j = Fp(t), [g, y] = m.useState(null), [x, C] = m.useState(null), [b, E] = m.useState(!1), k = bx(u), [w, M] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Xo
  }), [N, T] = Ko({
    prop: l,
    defaultProp: a,
    onChange: c,
    caller: Xo
  }), z = m.useRef(null), P = m.useRef(!1), [R, _] = m.useState(null), L = /* @__PURE__ */ de((U) => {
    _({
      value: U,
      hasConsumerStoppedPropagation: P.current
    }), T(U);
  }, "handleUserSelect"), O = m.useRef(N);
  m.useEffect(() => {
    const U = v ? g == null ? void 0 : g.ownerDocument.getElementById(v) : g == null ? void 0 : g.form;
    if (U instanceof HTMLFormElement) {
      const Y = /* @__PURE__ */ de(() => T(O.current), "reset");
      return U.addEventListener("reset", Y), () => U.removeEventListener("reset", Y);
    }
  }, [v, g, T]);
  const D = g ? !!v || !!g.closest("form") : !0, [A, I] = m.useState(/* @__PURE__ */ new Set()), $ = pt(), F = Array.from(A).map((U) => U.props.value).join(";"), V = m.useCallback((U) => {
    I((Y) => new Set(Y).add(U));
  }, []), W = m.useCallback((U) => {
    I((Y) => {
      const se = new Set(Y);
      return se.delete(U), se;
    });
  }, []), H = {
    required: p,
    trigger: g,
    onTriggerChange: y,
    valueNode: x,
    onValueNodeChange: C,
    valueNodeHasChildren: b,
    onValueNodeHasChildrenChange: E,
    contentId: $,
    value: N,
    onValueChange: T,
    hasConsumerStoppedPropagationRef: P,
    userSelection: R,
    onUserSelect: L,
    open: w,
    onOpenChange: M,
    dir: k,
    triggerPointerDownPosRef: z,
    disabled: h,
    name: f,
    autoComplete: d,
    form: v,
    nativeOptions: A,
    nativeSelectKey: F,
    isFormControl: D
  };
  return /* @__PURE__ */ i.jsx(ow, { ...j, children: /* @__PURE__ */ i.jsx(eR, { scope: t, ...H, children: /* @__PURE__ */ i.jsx(tc.Provider, { scope: t, children: /* @__PURE__ */ i.jsx(
    tR,
    {
      scope: t,
      onNativeOptionAdd: V,
      onNativeOptionRemove: W,
      children: zw(S) ? S(H) : n
    }
  ) }) }) });
}
de(Aw, "SelectProvider");
var rR = /* @__PURE__ */ de((e) => {
  const { __scopeSelect: t, children: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(
    Aw,
    {
      __scopeSelect: t,
      ...r,
      internal_do_not_use_render: ({ isFormControl: o }) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        n,
        o ? /* @__PURE__ */ i.jsx(
          _R,
          {
            __scopeSelect: t
          }
        ) : null
      ] })
    }
  );
}, "Select"), oR = "SelectTrigger", iR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, disabled: o = !1, ...s } = t, l = Fp(r), a = eo(oR, r), c = a.disabled || o, u = we(n, a.onTriggerChange), f = Mp(r), d = m.useRef("touch"), [h, p, v] = Ap((j) => {
      const g = f().filter((C) => !C.disabled), y = g.find((C) => C.value === a.value), x = Op(g, j, y);
      x !== void 0 && a.onUserSelect(x.value);
    }), S = /* @__PURE__ */ de((j) => {
      c || (a.onOpenChange(!0), v()), j && (a.triggerPointerDownPosRef.current = {
        x: Math.round(j.pageX),
        y: Math.round(j.pageY)
      });
    }, "handleOpen");
    return /* @__PURE__ */ i.jsx(iw, { asChild: !0, ...l, children: /* @__PURE__ */ i.jsx(
      ye.button,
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
        "data-placeholder": rc(a.value) ? "" : void 0,
        ...s,
        ref: u,
        onClick: ve(s.onClick, (j) => {
          j.currentTarget.focus(), d.current !== "mouse" && S(j);
        }),
        onPointerDown: ve(s.onPointerDown, (j) => {
          d.current = j.pointerType;
          const g = j.target;
          g.hasPointerCapture(j.pointerId) && g.releasePointerCapture(j.pointerId), j.button === 0 && j.ctrlKey === !1 && j.pointerType === "mouse" && (S(j), j.preventDefault());
        }),
        onKeyDown: ve(s.onKeyDown, (j) => {
          const g = h.current !== "";
          !(j.ctrlKey || j.altKey || j.metaKey) && j.key.length === 1 && (a.hasConsumerStoppedPropagationRef.current = j.isPropagationStopped(), p(j.key)), !(g && j.key === " ") && QE.includes(j.key) && (S(), j.preventDefault());
        })
      }
    ) });
  }, "SelectTrigger")
), sR = "SelectPortal", [lR, aR] = Jr(sR, {
  forceMount: void 0
}), cR = /* @__PURE__ */ de((e) => {
  const { __scopeSelect: t, forceMount: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(lR, { scope: e.__scopeSelect, forceMount: n, children: /* @__PURE__ */ i.jsx(Rp, { asChild: !0, ...r }) });
}, "SelectPortal"), Kr = "SelectContent", uR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const r = aR(Kr, t.__scopeSelect), { forceMount: o = r.forceMount, ...s } = t, l = eo(Kr, t.__scopeSelect), [a, c] = m.useState();
    return Ve(() => {
      c(new DocumentFragment());
    }, []), /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: ({ present: u }) => u ? /* @__PURE__ */ i.jsx(pR, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(dR, { ...s, fragment: a }) });
  }, "SelectContent")
), dR = /* @__PURE__ */ m.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const { __scopeSelect: r, children: o, fragment: s } = t;
  return s ? Tt.createPortal(
    /* @__PURE__ */ i.jsx(Ow, { scope: r, children: /* @__PURE__ */ i.jsx(tc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx("div", { ref: n, children: o }) }) }),
    s
  ) : null;
}, "SelectContentFragment")), Bt = 10, [Ow, nc] = Jr(Kr), fR = /* @__PURE__ */ Pn("SelectContent.RemoveScroll"), pR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r } = t, {
      position: o = Qm.ItemAligned,
      onCloseAutoFocus: s,
      onEscapeKeyDown: l,
      onPointerDownOutside: a,
      //
      // PopperContent props
      side: c,
      sideOffset: u,
      align: f,
      alignOffset: d,
      arrowPadding: h,
      collisionBoundary: p,
      collisionPadding: v,
      collisionStrategy: S,
      sticky: j,
      hideWhenDetached: g,
      avoidCollisions: y,
      //
      ...x
    } = t, C = eo(Kr, r), [b, E] = m.useState(null), [k, w] = m.useState(null), M = we(n, E), [N, T] = m.useState(null), [z, P] = m.useState(
      null
    ), R = Mp(r), [_, L] = m.useState(!1), O = m.useRef(!1), D = m.useRef(!1), A = m.useRef(!1), I = Qa();
    m.useEffect(() => {
      if (b) {
        const X = b.ownerDocument, le = [...I.elements].filter(
          (te) => te.ownerDocument === X
        ), ae = Rs(
          /* @__PURE__ */ new Set([b, ...le]),
          X.body
        ), ne = I.subscribe((te) => {
          if (te.ownerDocument === X)
            return ae.keep(te);
        });
        return () => {
          ne(), ae();
        };
      }
    }, [b, I]), bs();
    const $ = m.useCallback(
      (X) => {
        const [le, ...ae] = R().map((pe) => pe.ref.current), [ne] = ae.slice(-1), te = document.activeElement;
        for (const pe of X)
          if (pe === te || (pe == null || pe.scrollIntoView({ block: "nearest" }), pe === le && k && (k.scrollTop = 0), pe === ne && k && (k.scrollTop = k.scrollHeight), pe == null || pe.focus(), document.activeElement !== te)) return;
      },
      [R, k]
    ), F = m.useCallback(
      () => $([N, b]),
      [$, N, b]
    );
    m.useEffect(() => {
      _ && F();
    }, [_, F]);
    const { onOpenChange: V, triggerPointerDownPosRef: W } = C;
    m.useEffect(() => {
      if (b) {
        let X = { x: 0, y: 0 };
        const le = /* @__PURE__ */ de((ne) => {
          var te, pe;
          X = {
            x: Math.abs(Math.round(ne.pageX) - (((te = W.current) == null ? void 0 : te.x) ?? 0)),
            y: Math.abs(Math.round(ne.pageY) - (((pe = W.current) == null ? void 0 : pe.y) ?? 0))
          };
        }, "handlePointerMove"), ae = /* @__PURE__ */ de((ne) => {
          X.x <= 10 && X.y <= 10 ? ne.preventDefault() : ne.composedPath().includes(b) || V(!1), document.removeEventListener("pointermove", le), W.current = null;
        }, "handlePointerUp");
        return W.current !== null && (document.addEventListener("pointermove", le), document.addEventListener("pointerup", ae, { capture: !0, once: !0 })), () => {
          document.removeEventListener("pointermove", le), document.removeEventListener("pointerup", ae, { capture: !0 });
        };
      }
    }, [b, V, W]), m.useEffect(() => {
      const X = /* @__PURE__ */ de(() => V(!1), "close");
      return window.addEventListener("blur", X), window.addEventListener("resize", X), () => {
        window.removeEventListener("blur", X), window.removeEventListener("resize", X);
      };
    }, [V]);
    const [H, U] = Ap((X) => {
      const le = R().filter((te) => !te.disabled), ae = le.find((te) => te.ref.current === document.activeElement), ne = Op(le, X, ae);
      ne && setTimeout(() => {
        var te;
        return (te = ne.ref.current) == null ? void 0 : te.focus();
      });
    }), Y = m.useCallback(
      (X, le, ae) => {
        const ne = !D.current;
        ne && (D.current = !0);
        const te = !O.current && !ae;
        C.value !== void 0 && C.value === le || te ? (T(X), te && (O.current = !0)) : ne && T(X);
      },
      [C.value]
    ), se = m.useCallback(() => b == null ? void 0 : b.focus(), [b]), re = m.useCallback(
      (X, le, ae) => {
        if (!X) return;
        const ne = !A.current;
        ne && (A.current = !0);
        const te = !O.current && !ae;
        (C.value !== void 0 && C.value === le || te || ne) && P(X);
      },
      [C.value]
    ), he = o === Qm.Popper ? Zm : hR, An = he === Zm ? {
      side: c,
      sideOffset: u,
      align: f,
      alignOffset: d,
      arrowPadding: h,
      collisionBoundary: p,
      collisionPadding: v,
      collisionStrategy: S,
      sticky: j,
      hideWhenDetached: g,
      avoidCollisions: y
    } : {};
    return /* @__PURE__ */ i.jsx(
      Ow,
      {
        scope: r,
        content: b,
        viewport: k,
        onViewportChange: w,
        itemRefCallback: Y,
        selectedItem: N,
        onItemLeave: se,
        itemTextRefCallback: re,
        focusSelectedItem: F,
        selectedItemText: z,
        position: o,
        isPositioned: _,
        searchRef: H,
        children: /* @__PURE__ */ i.jsx(qa, { registry: I, children: /* @__PURE__ */ i.jsx(ec, { as: fR, allowPinchZoom: !0, children: /* @__PURE__ */ i.jsx(
          mp,
          {
            asChild: !0,
            trapped: C.open,
            onMountAutoFocus: (X) => {
              X.preventDefault();
            },
            onUnmountAutoFocus: ve(s, (X) => {
              var le;
              (le = C.trigger) == null || le.focus({ preventScroll: !0 }), X.preventDefault();
            }),
            children: /* @__PURE__ */ i.jsx(
              fp,
              {
                asChild: !0,
                disableOutsidePointerEvents: !0,
                onEscapeKeyDown: l,
                onPointerDownOutside: a,
                onFocusOutside: (X) => X.preventDefault(),
                onDismiss: () => C.onOpenChange(!1),
                children: /* @__PURE__ */ i.jsx(
                  he,
                  {
                    role: "listbox",
                    id: C.contentId,
                    "data-state": C.open ? "open" : "closed",
                    dir: C.dir,
                    onContextMenu: (X) => X.preventDefault(),
                    ...x,
                    ...An,
                    onPlaced: () => L(!0),
                    ref: M,
                    style: {
                      // flex layout so we can place the scroll buttons properly
                      display: "flex",
                      flexDirection: "column",
                      // reset the outline by default as the content MAY get focused
                      outline: "none",
                      ...x.style
                    },
                    onKeyDown: ve(x.onKeyDown, (X) => {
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
), hR = /* @__PURE__ */ m.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const { __scopeSelect: r, onPlaced: o, ...s } = t, l = eo(Kr, r), a = nc(Kr, r), [c, u] = m.useState(null), [f, d] = m.useState(null), h = we(n, d), p = Mp(r), v = m.useRef(!1), S = m.useRef(!0), { viewport: j, selectedItem: g, selectedItemText: y, focusSelectedItem: x } = a, C = m.useCallback(() => {
    if (l.trigger && l.valueNode && c && f && j && g && y) {
      const w = l.trigger.getBoundingClientRect(), M = f.getBoundingClientRect(), N = l.valueNode.getBoundingClientRect(), T = y.getBoundingClientRect();
      if (l.dir !== qE.RTL) {
        const X = T.left - M.left, le = N.left - X, ae = w.left - le, ne = w.width + ae, te = Math.max(ne, M.width), pe = window.innerWidth - Bt, vn = $d(le, [
          Bt,
          // Prevents the content from going off the starting edge of the
          // viewport. It may still go off the ending edge, but this can be
          // controlled by the user since they may want to manage overflow in a
          // specific way.
          // https://github.com/radix-ui/primitives/issues/2049
          Math.max(Bt, pe - te)
        ]);
        c.style.minWidth = ne + "px", c.style.left = vn + "px";
      } else {
        const X = M.right - T.right, le = window.innerWidth - N.right - X, ae = window.innerWidth - w.right - le, ne = w.width + ae, te = Math.max(ne, M.width), pe = window.innerWidth - Bt, vn = $d(le, [
          Bt,
          Math.max(Bt, pe - te)
        ]);
        c.style.minWidth = ne + "px", c.style.right = vn + "px";
      }
      const z = p(), P = window.innerHeight - Bt * 2, R = j.scrollHeight, _ = window.getComputedStyle(f), L = parseInt(_.borderTopWidth, 10), O = parseInt(_.paddingTop, 10), D = parseInt(_.borderBottomWidth, 10), A = parseInt(_.paddingBottom, 10), I = L + O + R + A + D, $ = Math.min(g.offsetHeight * 5, I), F = window.getComputedStyle(j), V = parseInt(F.paddingTop, 10), W = parseInt(F.paddingBottom, 10), H = w.top + w.height / 2 - Bt, U = P - H, Y = g.offsetHeight / 2, se = g.offsetTop + Y, re = L + O + se, he = I - re;
      if (re <= H) {
        const X = z.length > 0 && g === z[z.length - 1].ref.current;
        c.style.bottom = "0px";
        const le = f.clientHeight - j.offsetTop - j.offsetHeight, ae = Math.max(
          U,
          Y + // viewport might have padding bottom, include it to avoid a scrollable viewport
          (X ? W : 0) + le + D
        ), ne = re + ae;
        c.style.height = ne + "px";
      } else {
        const X = z.length > 0 && g === z[0].ref.current;
        c.style.top = "0px";
        const ae = Math.max(
          H,
          L + j.offsetTop + // viewport might have padding top, include it to avoid a scrollable viewport
          (X ? V : 0) + Y
        ) + he;
        c.style.height = ae + "px", j.scrollTop = re - H + j.offsetTop;
      }
      c.style.margin = `${Bt}px 0`, c.style.minHeight = $ + "px", c.style.maxHeight = P + "px", o == null || o(), requestAnimationFrame(() => v.current = !0);
    }
  }, [
    p,
    l.trigger,
    l.valueNode,
    c,
    f,
    j,
    g,
    y,
    l.dir,
    o
  ]);
  Ve(() => C(), [C]);
  const [b, E] = m.useState();
  Ve(() => {
    f && E(window.getComputedStyle(f).zIndex);
  }, [f]);
  const k = m.useCallback(
    (w) => {
      w && S.current === !0 && (C(), x == null || x(), S.current = !1);
    },
    [C, x]
  );
  return /* @__PURE__ */ i.jsx(
    mR,
    {
      scope: r,
      contentWrapper: c,
      shouldExpandOnScrollRef: v,
      onScrollButtonChange: k,
      children: /* @__PURE__ */ i.jsx(
        "div",
        {
          ref: u,
          style: {
            display: "flex",
            flexDirection: "column",
            position: "fixed",
            zIndex: b
          },
          children: /* @__PURE__ */ i.jsx(
            ye.div,
            {
              ...s,
              ref: h,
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
}, "SelectItemAlignedPosition")), Zm = /* @__PURE__ */ m.forwardRef(/* @__PURE__ */ de(function(t, n) {
  const {
    __scopeSelect: r,
    align: o = "start",
    collisionPadding: s = Bt,
    ...l
  } = t, a = Fp(r);
  return /* @__PURE__ */ i.jsx(
    lw,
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
}, "SelectPopperPosition")), [mR, gR] = Jr(Kr, {}), Jm = "SelectViewport", vR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, nonce: o, ...s } = t, l = nc(Jm, r), a = gR(Jm, r), c = we(n, l.onViewportChange), u = m.useRef(0);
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
      /* @__PURE__ */ i.jsx(tc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx(
        ye.div,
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
            const d = f.currentTarget, { contentWrapper: h, shouldExpandOnScrollRef: p } = a;
            if (p != null && p.current && h) {
              const v = Math.abs(u.current - d.scrollTop);
              if (v > 0) {
                const S = window.innerHeight - Bt * 2, j = parseFloat(h.style.minHeight), g = parseFloat(h.style.height), y = Math.max(j, g);
                if (y < S) {
                  const x = y + v, C = Math.min(S, x), b = x - C;
                  h.style.height = C + "px", h.style.bottom === "0px" && (d.scrollTop = b > 0 ? b : 0, h.style.justifyContent = "flex-end");
                }
              }
            }
            u.current = d.scrollTop;
          })
        }
      ) })
    ] });
  }, "SelectViewport")
), yR = "SelectGroup", [xR, wR] = Jr(yR), SR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = pt();
    return /* @__PURE__ */ i.jsx(xR, { scope: r, id: s, children: /* @__PURE__ */ i.jsx(ye.div, { role: "group", "aria-labelledby": s, ...o, ref: n }) });
  }, "SelectGroup")
), jR = "SelectLabel", CR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = wR(jR, r);
    return /* @__PURE__ */ i.jsx(ye.div, { id: s.id, ...o, ref: n });
  }, "SelectLabel")
), Bd = "SelectItem", [bR, Lw] = Jr(Bd), kR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const {
      __scopeSelect: r,
      value: o,
      disabled: s = !1,
      textValue: l,
      ...a
    } = t, c = eo(Bd, r), u = s || c.disabled === !0, f = nc(Bd, r), d = c.value === o, [h, p] = m.useState(l ?? ""), [v, S] = m.useState(!1), j = pn(
      (b) => {
        var E;
        return (E = f.itemRefCallback) == null ? void 0 : E.call(f, b, o, u);
      }
    ), g = we(n, j), y = pt(), x = m.useRef("touch");
    function C(b) {
      c.hasConsumerStoppedPropagationRef.current = b.isPropagationStopped(), c.onUserSelect(o), c.onOpenChange(!1);
    }
    return de(C, "handleSelect"), /* @__PURE__ */ i.jsx(
      bR,
      {
        scope: r,
        value: o,
        disabled: u,
        textId: y,
        isSelected: d,
        onItemTextChange: m.useCallback((b) => {
          p((E) => E || ((b == null ? void 0 : b.textContent) ?? "").trim());
        }, []),
        children: /* @__PURE__ */ i.jsx(
          tc.ItemSlot,
          {
            scope: r,
            value: o,
            disabled: u,
            textValue: h,
            children: /* @__PURE__ */ i.jsx(
              ye.div,
              {
                role: "option",
                "aria-labelledby": y,
                "data-highlighted": v ? "" : void 0,
                "aria-selected": d && v,
                "data-state": d ? "checked" : "unchecked",
                "aria-disabled": u || void 0,
                "data-disabled": u ? "" : void 0,
                tabIndex: u ? void 0 : -1,
                ...a,
                ref: g,
                onFocus: ve(a.onFocus, () => S(!0)),
                onBlur: ve(a.onBlur, () => S(!1)),
                onClick: ve(a.onClick, (b) => {
                  u || x.current !== "mouse" && C(b);
                }),
                onPointerUp: ve(a.onPointerUp, (b) => {
                  u || x.current === "mouse" && C(b);
                }),
                onPointerDown: ve(a.onPointerDown, (b) => {
                  x.current = b.pointerType;
                }),
                onPointerMove: ve(a.onPointerMove, (b) => {
                  var E;
                  x.current = b.pointerType, u ? (E = f.onItemLeave) == null || E.call(f) : x.current === "mouse" && b.currentTarget.focus({ preventScroll: !0 });
                }),
                onPointerLeave: ve(a.onPointerLeave, (b) => {
                  var E;
                  b.currentTarget === document.activeElement && ((E = f.onItemLeave) == null || E.call(f));
                }),
                onKeyDown: ve(a.onKeyDown, (b) => {
                  var k;
                  u || b.target !== b.currentTarget || ((k = f.searchRef) == null ? void 0 : k.current) !== "" && b.key === " " || (ZE.includes(b.key) && C(b), b.key === " " && b.preventDefault());
                })
              }
            )
          }
        )
      }
    );
  }, "SelectItem")
), sl = "SelectItemText", ER = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, className: o, style: s, ...l } = t, a = eo(sl, r), c = nc(sl, r), u = Lw(sl, r), f = nR(sl, r), [d, h] = m.useState(null), p = pn(
      (x) => {
        var C;
        return (C = c.itemTextRefCallback) == null ? void 0 : C.call(c, x, u.value, u.disabled);
      }
    ), v = we(
      n,
      h,
      u.onItemTextChange,
      p
    ), S = d == null ? void 0 : d.textContent, j = m.useMemo(
      () => /* @__PURE__ */ i.jsx("option", { value: u.value, disabled: u.disabled, children: S }, u.value),
      [u.disabled, u.value, S]
    ), { onNativeOptionAdd: g, onNativeOptionRemove: y } = f;
    return Ve(() => (g(j), () => y(j)), [g, y, j]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(ye.span, { id: u.textId, ...l, ref: v }),
      u.isSelected && a.valueNode && !a.valueNodeHasChildren && !rc(a.value) ? Tt.createPortal(l.children, a.valueNode) : null
    ] });
  }, "SelectItemText")
), RR = "SelectItemIndicator", NR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function(t, n) {
    const { __scopeSelect: r, ...o } = t;
    return Lw(RR, r).isSelected ? /* @__PURE__ */ i.jsx(ye.span, { "aria-hidden": !0, ...o, ref: n }) : null;
  }, "SelectItemIndicator")
), PR = "SelectBubbleInput", _R = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ de(function({ __scopeSelect: t, ...n }, r) {
    const o = eo(PR, t), { value: s, onValueChange: l, required: a, disabled: c, name: u, autoComplete: f, form: d, userSelection: h } = o, { nativeOptions: p, nativeSelectKey: v } = o, S = m.useRef(null), j = we(r, S), g = s ?? "", y = m.useRef(g), x = m.useRef(h), C = m.useRef(!1), b = Array.from(p).some(
      (E) => (E.props.value ?? "") === ""
    );
    return m.useEffect(() => {
      const E = S.current;
      if (!E) return;
      const k = window.HTMLSelectElement.prototype, M = Object.getOwnPropertyDescriptor(
        k,
        "value"
      ).set, N = h !== null && h !== x.current;
      x.current = h;
      const T = y.current !== g;
      y.current = g;
      const z = N && T;
      if (N && !T && h.value !== g && !h.hasConsumerStoppedPropagation && M) {
        C.current = !0;
        try {
          M.call(E, h.value), E.dispatchEvent(new Event("change", { bubbles: !0 }));
        } finally {
          C.current = !1, M.call(E, g);
        }
        return;
      }
      const P = z && !h.hasConsumerStoppedPropagation;
      if (T && M) {
        const R = new Event("change", { bubbles: P });
        M.call(E, g), E.dispatchEvent(R);
      }
    }, [g, h]), /* @__PURE__ */ i.jsxs(
      ye.select,
      {
        "aria-hidden": !0,
        required: a,
        tabIndex: -1,
        name: u,
        autoComplete: f,
        disabled: c,
        form: d,
        onChange: (E) => {
          C.current || l(E.target.value);
        },
        ...n,
        style: { ...iE, ...n.style },
        ref: j,
        defaultValue: g,
        children: [
          rc(s) && !b ? /* @__PURE__ */ i.jsx("option", { value: "" }) : null,
          Array.from(p)
        ]
      },
      v
    );
  }, "SelectBubbleInput")
);
function zw(e) {
  return typeof e == "function";
}
de(zw, "isFunction");
function rc(e) {
  return e === "" || e === void 0;
}
de(rc, "shouldShowPlaceholder");
function Ap(e) {
  const t = pn(e), n = m.useRef(""), r = m.useRef(0), o = m.useCallback(
    (l) => {
      const a = n.current + l;
      t(a);
      function c(u) {
        n.current = u, window.clearTimeout(r.current), u !== "" && (r.current = window.setTimeout(() => c(""), 1e3));
      }
      de(c, "updateSearch"), c(a);
    },
    [t]
  ), s = m.useCallback(() => {
    n.current = "", window.clearTimeout(r.current);
  }, []);
  return m.useEffect(() => () => window.clearTimeout(r.current), []), [n, o, s];
}
de(Ap, "useTypeaheadSearch");
function Op(e, t, n) {
  const o = t.length > 1 && Array.from(t).every((u) => u === t[0]) ? t[0] : t, s = n ? e.indexOf(n) : -1;
  let l = $w(e, Math.max(s, 0));
  o.length === 1 && (l = l.filter((u) => u !== n));
  const c = l.find(
    (u) => u.textValue.toLowerCase().startsWith(o.toLowerCase())
  );
  return c !== n ? c : void 0;
}
de(Op, "findNextItem");
function $w(e, t) {
  return e.map((n, r) => e[(t + r) % e.length]);
}
de($w, "wrapArray");
var IR = Object.defineProperty, Lp = (e, t) => IR(e, "name", { value: t, configurable: !0 }), tu = !1;
function Vw() {
  const [e, t] = m.useState(tu);
  return m.useEffect(() => {
    tu || (tu = !0, t(!0));
  }, []), e;
}
Lp(Vw, "useIsHydrated");
var Bw = hn[" useSyncExternalStore ".trim().toString()];
function Hw() {
  return () => {
  };
}
Lp(Hw, "subscribe");
function Uw() {
  return Bw(
    Hw,
    () => !0,
    () => !1
  );
}
Lp(Uw, "useIsHydratedModern");
var DR = typeof Bw == "function" ? Uw : Vw, TR = Object.defineProperty, pr = (e, t) => TR(e, "name", { value: t, configurable: !0 }), zp = "Switch", [MR, QD] = /* @__PURE__ */ wr(zp), [FR, $p] = MR(zp);
function Ww(e) {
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
  } = e, [h, p] = Ko({
    prop: n,
    defaultProp: o ?? !1,
    onChange: c,
    caller: zp
  }), [v, S] = m.useState(null), [j, g] = m.useState(null), [y, x] = m.useState(null), C = DR(), b = v ? !!l || !!v.closest("form") : (
    // We set this to true by default so that events bubble to forms without JS (SSR)
    !C
  ), E = {
    checked: h,
    setChecked: p,
    disabled: s,
    control: v,
    setControl: S,
    name: a,
    form: l,
    value: f,
    userClick: y,
    onUserClick: x,
    required: u,
    defaultChecked: o,
    isFormControl: b,
    bubbleInput: j,
    setBubbleInput: g
  };
  return /* @__PURE__ */ i.jsx(FR, { scope: t, ...E, children: Gw(d) ? d(E) : r });
}
pr(Ww, "SwitchProvider");
var AR = "SwitchTrigger", OR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ pr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      form: l,
      value: a,
      disabled: c,
      checked: u,
      required: f,
      setControl: d,
      setChecked: h,
      onUserClick: p,
      isFormControl: v,
      bubbleInput: S
    } = $p(AR, t), j = we(o, d), g = m.useRef(u);
    return m.useEffect(() => {
      const y = l ? s == null ? void 0 : s.ownerDocument.getElementById(l) : s == null ? void 0 : s.form;
      if (y instanceof HTMLFormElement) {
        const x = /* @__PURE__ */ pr(() => h(g.current), "reset");
        return y.addEventListener("reset", x), () => y.removeEventListener("reset", x);
      }
    }, [s, l, h]), /* @__PURE__ */ i.jsx(
      ye.button,
      {
        type: "button",
        role: "switch",
        "aria-checked": u,
        "aria-required": f,
        "data-state": Vp(u),
        "data-disabled": c ? "" : void 0,
        disabled: c,
        value: a,
        ...r,
        ref: j,
        onClick: ve(n, (y) => {
          const x = y.isPropagationStopped();
          p({ requestedChecked: !u, hasConsumerStoppedPropagation: x }), h((C) => !C), S && v && (x || y.stopPropagation());
        })
      }
    );
  }, "SwitchTrigger")
), LR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ pr(function(t, n) {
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
      ...h
    } = t;
    return /* @__PURE__ */ i.jsx(
      Ww,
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
            OR,
            {
              ...h,
              ref: n,
              __scopeSwitch: r
            }
          ),
          p && /* @__PURE__ */ i.jsx(
            BR,
            {
              __scopeSwitch: r
            }
          )
        ] })
      }
    );
  }, "Switch")
), zR = "SwitchThumb", $R = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ pr(function(t, n) {
    const { __scopeSwitch: r, ...o } = t, s = $p(zR, r);
    return /* @__PURE__ */ i.jsx(
      ye.span,
      {
        "data-state": Vp(s.checked),
        "data-disabled": s.disabled ? "" : void 0,
        ...o,
        ref: n
      }
    );
  }, "SwitchThumb")
), VR = "SwitchBubbleInput", BR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ pr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      userClick: l,
      checked: a,
      defaultChecked: c,
      required: u,
      disabled: f,
      name: d,
      value: h,
      form: p,
      bubbleInput: v,
      setBubbleInput: S
    } = $p(VR, t), j = we(o, S), g = Ep(s), y = m.useRef(!1), x = m.useRef(a), C = m.useRef(l), b = m.useRef(null);
    m.useEffect(() => {
      const k = v;
      if (!k) return;
      const w = window.HTMLInputElement.prototype, N = Object.getOwnPropertyDescriptor(
        w,
        "checked"
      ).set;
      if (!N)
        return;
      const T = x.current !== a;
      x.current = a;
      const z = l !== null && l !== C.current;
      if (C.current = l, z)
        b.current = T ? null : l, T && N.call(k, a), k.dispatchEvent(
          new Event("click", { bubbles: !l.hasConsumerStoppedPropagation })
        );
      else if (T) {
        const P = b.current;
        b.current = null;
        const R = (P == null ? void 0 : P.requestedChecked) === a;
        y.current = !0, N.call(k, a), k.dispatchEvent(
          new Event("click", {
            bubbles: !(R && P.hasConsumerStoppedPropagation)
          })
        ), y.current = !1;
      }
    }, [v, a, l]);
    const E = m.useRef(a);
    return /* @__PURE__ */ i.jsx(
      ye.input,
      {
        type: "checkbox",
        "aria-hidden": !0,
        defaultChecked: c ?? E.current,
        required: u,
        disabled: f,
        name: d,
        value: h,
        form: p,
        ...r,
        tabIndex: -1,
        ref: j,
        onClick: ve(n, (k) => {
          y.current && k.stopPropagation();
        }),
        style: {
          ...r.style,
          ...g,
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
function Gw(e) {
  return typeof e == "function";
}
pr(Gw, "isFunction");
function Vp(e) {
  return e ? "checked" : "unchecked";
}
pr(Vp, "getState");
var HR = Object.defineProperty, Mn = (e, t) => HR(e, "name", { value: t, configurable: !0 }), Bp = "Popover", [Kw, ZD] = /* @__PURE__ */ wr(Bp, [
  Xa
]), Hp = Xa(), [UR, ni] = Kw(Bp), WR = /* @__PURE__ */ Mn((e) => {
  const {
    __scopePopover: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !1
  } = e, a = Hp(t), c = m.useRef(null), [u, f] = m.useState(!1), [d, h] = m.useState(0), [p, v] = m.useState(0), [S, j] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Bp
  });
  return /* @__PURE__ */ i.jsx(ow, { ...a, children: /* @__PURE__ */ i.jsx(
    UR,
    {
      scope: t,
      contentId: pt(),
      titleId: pt(),
      descriptionId: pt(),
      titlePresent: d > 0,
      descriptionPresent: p > 0,
      setTitleCount: h,
      setDescriptionCount: v,
      triggerRef: c,
      open: S,
      onOpenChange: j,
      onOpenToggle: m.useCallback(() => j((g) => !g), [j]),
      hasCustomAnchor: u,
      onCustomAnchorAdd: m.useCallback(() => f(!0), []),
      onCustomAnchorRemove: m.useCallback(() => f(!1), []),
      modal: l,
      children: n
    }
  ) });
}, "Popover"), GR = "PopoverTrigger", KR = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ Mn(function(t, n) {
    const { __scopePopover: r, ...o } = t, s = ni(GR, r), l = Hp(r), a = we(n, s.triggerRef), c = /* @__PURE__ */ i.jsx(
      ye.button,
      {
        type: "button",
        "aria-haspopup": "dialog",
        "aria-expanded": s.open,
        "aria-controls": s.open ? s.contentId : void 0,
        "data-state": Up(s.open),
        ...o,
        ref: a,
        onClick: ve(t.onClick, s.onOpenToggle)
      }
    );
    return s.hasCustomAnchor ? c : /* @__PURE__ */ i.jsx(iw, { asChild: !0, ...l, children: c });
  }, "PopoverTrigger")
), Xw = "PopoverPortal", [XR, YR] = Kw(Xw, {
  forceMount: void 0
}), qR = /* @__PURE__ */ Mn((e) => {
  const { __scopePopover: t, forceMount: n, children: r, container: o } = e, s = ni(Xw, t);
  return /* @__PURE__ */ i.jsx(XR, { scope: t, forceMount: n, children: /* @__PURE__ */ i.jsx(ti, { present: n || s.open, children: /* @__PURE__ */ i.jsx(Rp, { asChild: !0, container: o, children: r }) }) });
}, "PopoverPortal"), fs = "PopoverContent", QR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Mn(function(t, n) {
    const r = YR(fs, t.__scopePopover), { forceMount: o = r.forceMount, ...s } = t, l = ni(fs, t.__scopePopover);
    return /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(JR, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(eN, { ...s, ref: n }) });
  }, "PopoverContent")
), ZR = /* @__PURE__ */ Pn("PopoverContent.RemoveScroll"), JR = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Mn(function(t, n) {
    const r = ni(fs, t.__scopePopover), o = m.useRef(null), s = we(n, o), l = m.useRef(!1);
    bs();
    const { nodes: a, registry: c } = vp(), u = Qa();
    return m.useEffect(() => {
      const f = o.current;
      if (f) {
        const d = f.ownerDocument, h = [...u.elements].filter(
          (S) => S.ownerDocument === d
        ), p = Rs(
          /* @__PURE__ */ new Set([f, ...h]),
          d.body
        ), v = u.subscribe((S) => {
          if (S.ownerDocument === d)
            return p.keep(S);
        });
        return () => {
          v(), p();
        };
      }
    }, [u]), /* @__PURE__ */ i.jsx(qa, { registry: u, children: /* @__PURE__ */ i.jsx(
      ec,
      {
        as: ZR,
        allowPinchZoom: !0,
        shards: m.useMemo(
          () => [o, ...a.map((f) => ({ current: f }))],
          [o, a]
        ),
        children: /* @__PURE__ */ i.jsx(
          Yw,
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
                const d = f.detail.originalEvent, h = d.button === 0 && d.ctrlKey === !0, p = d.button === 2 || h;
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
), eN = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Mn(function(t, n) {
    const r = ni(fs, t.__scopePopover), o = m.useRef(!1), s = m.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      Yw,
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
), Yw = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Mn(function(t, n) {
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
      "aria-describedby": h,
      branchNodes: p,
      branchRegistry: v,
      ...S
    } = t, j = ni(fs, r), g = Hp(r), [y, x] = m.useState(null), C = we(n, x);
    return Mx(y), /* @__PURE__ */ i.jsx(gp, { registry: v, children: /* @__PURE__ */ i.jsx(
      mp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: p,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          fp,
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
              lw,
              {
                "data-state": Up(j.open),
                role: "dialog",
                id: j.contentId,
                "aria-labelledby": j.titlePresent ? j.titleId : void 0,
                "aria-describedby": j.descriptionPresent ? qw(h, j.descriptionId) : h,
                ...g,
                ...S,
                ref: C,
                style: {
                  ...S.style,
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
function Up(e) {
  return e ? "open" : "closed";
}
Mn(Up, "getState");
function qw(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
Mn(qw, "concatAriaDescribedby");
var eg = 1, tN = 0.9, nN = 0.8, rN = 0.17, nu = 0.1, ru = 0.999, oN = 0.9999, iN = 0.99, sN = /[\\\/_+.#"@\[\(\{&]/, lN = /[\\\/_+.#"@\[\(\{&]/g, aN = /[\s-]/, Qw = /[\s-]/g;
function Hd(e, t, n, r, o, s, l) {
  if (s === t.length) return o === e.length ? eg : iN;
  var a = `${o},${s}`;
  if (l[a] !== void 0) return l[a];
  for (var c = r.charAt(s), u = n.indexOf(c, o), f = 0, d, h, p, v; u >= 0; ) d = Hd(e, t, n, r, u + 1, s + 1, l), d > f && (u === o ? d *= eg : sN.test(e.charAt(u - 1)) ? (d *= nN, p = e.slice(o, u - 1).match(lN), p && o > 0 && (d *= Math.pow(ru, p.length))) : aN.test(e.charAt(u - 1)) ? (d *= tN, v = e.slice(o, u - 1).match(Qw), v && o > 0 && (d *= Math.pow(ru, v.length))) : (d *= rN, o > 0 && (d *= Math.pow(ru, u - o))), e.charAt(u) !== t.charAt(s) && (d *= oN)), (d < nu && n.charAt(u - 1) === r.charAt(s + 1) || r.charAt(s + 1) === r.charAt(s) && n.charAt(u - 1) !== r.charAt(s)) && (h = Hd(e, t, n, r, u + 1, s + 2, l), h * nu > d && (d = h * nu)), d > f && (f = d), u = n.indexOf(c, u + 1);
  return l[a] = f, f;
}
function tg(e) {
  return e.toLowerCase().replace(Qw, " ");
}
function cN(e, t, n) {
  return e = n && n.length > 0 ? `${e + " " + n.join(" ")}` : e, Hd(e, t, tg(e), tg(t), 0, 0, {});
}
var uN = Object.defineProperty, en = (e, t) => uN(e, "name", { value: t, configurable: !0 }), Wp = "Dialog", [Zw, JD] = /* @__PURE__ */ wr(Wp), [dN, to] = Zw(Wp), fN = /* @__PURE__ */ en((e) => {
  const {
    __scopeDialog: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !0
  } = e, a = m.useRef(null), c = m.useRef(null), { nodes: u, registry: f } = vp(), [d, h] = Ko({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Wp
  }), p = pt(), v = pt(), [S, j] = m.useState(p), [g, y] = m.useState(v), [x, C] = m.useState(() => /* @__PURE__ */ new Set()), [b, E] = m.useState(0);
  return /* @__PURE__ */ i.jsx(
    dN,
    {
      scope: t,
      triggerRef: a,
      contentRef: c,
      contentId: g || v,
      setContentId: y,
      titleId: S || p,
      setTitleId: j,
      descriptionIds: x,
      setDescriptionIds: C,
      titlePresent: b > 0,
      descriptionPresent: x.size > 0,
      setTitleCount: E,
      open: d,
      onOpenChange: h,
      onOpenToggle: m.useCallback(() => h((k) => !k), [h]),
      modal: l,
      branchNodes: u,
      branchRegistry: f,
      children: n
    }
  );
}, "Dialog"), Jw = "DialogPortal", [pN, eS] = Zw(Jw, {
  forceMount: void 0
}), hN = /* @__PURE__ */ en((e) => {
  const { __scopeDialog: t, forceMount: n, children: r, container: o } = e, s = to(Jw, t);
  return /* @__PURE__ */ i.jsx(pN, { scope: t, forceMount: n, children: m.Children.map(r, (l) => /* @__PURE__ */ i.jsx(ti, { present: n || s.open, children: /* @__PURE__ */ i.jsx(Rp, { asChild: !0, container: o, children: l }) })) });
}, "DialogPortal"), Ud = "DialogOverlay", mN = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ en(function(t, n) {
    const r = eS(Ud, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = to(Ud, t.__scopeDialog);
    return l.modal ? /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: /* @__PURE__ */ i.jsx(vN, { ...s, ref: n }) }) : null;
  }, "DialogOverlay")
), gN = /* @__PURE__ */ Pn("DialogOverlay.RemoveScroll"), vN = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const { __scopeDialog: r, ...o } = t, s = to(Ud, r), l = _x(), a = we(n, l);
    return (
      // Make sure `Content` is scrollable even when it doesn't live inside
      // `RemoveScroll` (eg. when `Overlay` and `Content` are siblings). Nested
      // layers are registered as branches and added as shards so they remain
      // scrollable too. See https://github.com/radix-ui/primitives/issues/3423
      /* @__PURE__ */ i.jsx(
        ec,
        {
          as: gN,
          allowPinchZoom: !0,
          shards: m.useMemo(
            () => [s.contentRef, ...s.branchNodes.map((c) => ({ current: c }))],
            [s.contentRef, s.branchNodes]
          ),
          children: /* @__PURE__ */ i.jsx(
            ye.div,
            {
              "data-state": Gp(s.open),
              ...o,
              ref: a,
              style: { pointerEvents: "auto", ...o.style }
            }
          )
        }
      )
    );
  }, "DialogOverlayImpl")
), ps = "DialogContent", yN = /* @__PURE__ */ m.forwardRef(
  /* @__PURE__ */ en(function(t, n) {
    const r = eS(ps, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = to(ps, t.__scopeDialog);
    return /* @__PURE__ */ i.jsx(ti, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(xN, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(wN, { ...s, ref: n }) });
  }, "DialogContent")
), xN = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const r = to(ps, t.__scopeDialog), o = m.useRef(null), s = we(n, r.contentRef, o), l = Qa();
    return m.useEffect(() => {
      const a = o.current;
      if (a) {
        const c = a.ownerDocument, u = [...l.elements].filter(
          (h) => h.ownerDocument === c
        ), f = Rs(
          /* @__PURE__ */ new Set([a, ...u]),
          c.body
        ), d = l.subscribe((h) => {
          if (h.ownerDocument === c)
            return f.keep(h);
        });
        return () => {
          d(), f();
        };
      }
    }, [l]), /* @__PURE__ */ i.jsx(qa, { registry: l, children: /* @__PURE__ */ i.jsx(
      tS,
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
), wN = /* @__PURE__ */ m.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ en(function(t, n) {
    const r = to(ps, t.__scopeDialog), o = m.useRef(!1), s = m.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      tS,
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
), tS = /* @__PURE__ */ m.forwardRef(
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
    bs();
    const { setContentId: h } = d;
    return Ve(() => (h(rS(u) || void 0), () => h(void 0)), [u, h]), /* @__PURE__ */ i.jsx(gp, { registry: d.branchRegistry, children: /* @__PURE__ */ i.jsx(
      mp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: d.branchNodes,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          fp,
          {
            role: "dialog",
            id: d.contentId,
            "aria-labelledby": d.titlePresent ? d.titleId : void 0,
            "aria-describedby": d.descriptionPresent ? nS(a, ...d.descriptionIds) : a,
            "data-state": Gp(d.open),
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
function nS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of n.trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
en(nS, "concatAriaDescribedby");
function Gp(e) {
  return e ? "open" : "closed";
}
en(Gp, "getState");
function rS(e) {
  return typeof e == "number" ? String(e) : e;
}
en(rS, "toValidId");
var yi = '[cmdk-group=""]', ou = '[cmdk-group-items=""]', SN = '[cmdk-group-heading=""]', oS = '[cmdk-item=""]', ng = `${oS}:not([aria-disabled="true"])`, Wd = "cmdk-item-select", mo = "data-value", jN = (e, t, n) => cN(e, t, n), iS = m.createContext(void 0), Ns = () => m.useContext(iS), sS = m.createContext(void 0), Kp = () => m.useContext(sS), lS = m.createContext(void 0), aS = m.forwardRef((e, t) => {
  let n = go(() => {
    var F, V;
    return { search: "", value: (V = (F = e.value) != null ? F : e.defaultValue) != null ? V : "", selectedItemId: void 0, filtered: { count: 0, items: /* @__PURE__ */ new Map(), groups: /* @__PURE__ */ new Set() } };
  }), r = go(() => /* @__PURE__ */ new Set()), o = go(() => /* @__PURE__ */ new Map()), s = go(() => /* @__PURE__ */ new Map()), l = go(() => /* @__PURE__ */ new Set()), a = cS(e), { label: c, children: u, value: f, onValueChange: d, filter: h, shouldFilter: p, loop: v, disablePointerSelection: S = !1, vimBindings: j = !0, ...g } = e, y = pt(), x = pt(), C = pt(), b = m.useRef(null), E = TN();
  Xr(() => {
    if (f !== void 0) {
      let F = f.trim();
      n.current.value = F, k.emit();
    }
  }, [f]), Xr(() => {
    E(6, P);
  }, []);
  let k = m.useMemo(() => ({ subscribe: (F) => (l.current.add(F), () => l.current.delete(F)), snapshot: () => n.current, setState: (F, V, W) => {
    var H, U, Y, se;
    if (!Object.is(n.current[F], V)) {
      if (n.current[F] = V, F === "search") z(), N(), E(1, T);
      else if (F === "value") {
        if (document.activeElement.hasAttribute("cmdk-input") || document.activeElement.hasAttribute("cmdk-root")) {
          let re = document.getElementById(C);
          re ? re.focus() : (H = document.getElementById(y)) == null || H.focus();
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
  } }), []), w = m.useMemo(() => ({ value: (F, V, W) => {
    var H;
    V !== ((H = s.current.get(F)) == null ? void 0 : H.value) && (s.current.set(F, { value: V, keywords: W }), n.current.filtered.items.set(F, M(V, W)), E(2, () => {
      N(), k.emit();
    }));
  }, item: (F, V) => (r.current.add(F), V && (o.current.has(V) ? o.current.get(V).add(F) : o.current.set(V, /* @__PURE__ */ new Set([F]))), E(3, () => {
    z(), N(), n.current.value || T(), k.emit();
  }), () => {
    s.current.delete(F), r.current.delete(F), n.current.filtered.items.delete(F);
    let W = R();
    E(4, () => {
      z(), (W == null ? void 0 : W.getAttribute("id")) === F && T(), k.emit();
    });
  }), group: (F) => (o.current.has(F) || o.current.set(F, /* @__PURE__ */ new Set()), () => {
    s.current.delete(F), o.current.delete(F);
  }), filter: () => a.current.shouldFilter, label: c || e["aria-label"], getDisablePointerSelection: () => a.current.disablePointerSelection, listId: y, inputId: C, labelId: x, listInnerRef: b }), []);
  function M(F, V) {
    var W, H;
    let U = (H = (W = a.current) == null ? void 0 : W.filter) != null ? H : jN;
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
    let W = b.current;
    _().sort((H, U) => {
      var Y, se;
      let re = H.getAttribute("id"), he = U.getAttribute("id");
      return ((Y = F.get(he)) != null ? Y : 0) - ((se = F.get(re)) != null ? se : 0);
    }).forEach((H) => {
      let U = H.closest(ou);
      U ? U.appendChild(H.parentElement === U ? H : H.closest(`${ou} > *`)) : W.appendChild(H.parentElement === W ? H : H.closest(`${ou} > *`));
    }), V.sort((H, U) => U[1] - H[1]).forEach((H) => {
      var U;
      let Y = (U = b.current) == null ? void 0 : U.querySelector(`${yi}[${mo}="${encodeURIComponent(H[0])}"]`);
      Y == null || Y.parentElement.appendChild(Y);
    });
  }
  function T() {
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
    H && (((F = H.parentElement) == null ? void 0 : F.firstChild) === H && ((W = (V = H.closest(yi)) == null ? void 0 : V.querySelector(SN)) == null || W.scrollIntoView({ block: "nearest" })), H.scrollIntoView({ block: "nearest" }));
  }
  function R() {
    var F;
    return (F = b.current) == null ? void 0 : F.querySelector(`${oS}[aria-selected="true"]`);
  }
  function _() {
    var F;
    return Array.from(((F = b.current) == null ? void 0 : F.querySelectorAll(ng)) || []);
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
  function D(F) {
    let V = R(), W = V == null ? void 0 : V.closest(yi), H;
    for (; W && !H; ) W = F > 0 ? IN(W, yi) : DN(W, yi), H = W == null ? void 0 : W.querySelector(ng);
    H ? k.setState("value", H.getAttribute(mo)) : O(F);
  }
  let A = () => L(_().length - 1), I = (F) => {
    F.preventDefault(), F.metaKey ? A() : F.altKey ? D(1) : O(1);
  }, $ = (F) => {
    F.preventDefault(), F.metaKey ? L(0) : F.altKey ? D(-1) : O(-1);
  };
  return m.createElement(ye.div, { ref: t, tabIndex: -1, ...g, "cmdk-root": "", onKeyDown: (F) => {
    var V;
    (V = g.onKeyDown) == null || V.call(g, F);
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
          let U = new Event(Wd);
          H.dispatchEvent(U);
        }
      }
    }
  } }, m.createElement("label", { "cmdk-label": "", htmlFor: w.inputId, id: w.labelId, style: FN }, c), oc(e, (F) => m.createElement(sS.Provider, { value: k }, m.createElement(iS.Provider, { value: w }, F))));
}), CN = m.forwardRef((e, t) => {
  var n, r;
  let o = pt(), s = m.useRef(null), l = m.useContext(lS), a = Ns(), c = cS(e), u = (r = (n = c.current) == null ? void 0 : n.forceMount) != null ? r : l == null ? void 0 : l.forceMount;
  Xr(() => {
    if (!u) return a.item(o, l == null ? void 0 : l.id);
  }, [u]);
  let f = uS(o, s, [e.value, e.children, s], e.keywords), d = Kp(), h = hr((E) => E.value && E.value === f.current), p = hr((E) => u || a.filter() === !1 ? !0 : E.search ? E.filtered.items.get(o) > 0 : !0);
  m.useEffect(() => {
    let E = s.current;
    if (!(!E || e.disabled)) return E.addEventListener(Wd, v), () => E.removeEventListener(Wd, v);
  }, [p, e.onSelect, e.disabled]);
  function v() {
    var E, k;
    S(), (k = (E = c.current).onSelect) == null || k.call(E, f.current);
  }
  function S() {
    d.setState("value", f.current, !0);
  }
  if (!p) return null;
  let { disabled: j, value: g, onSelect: y, forceMount: x, keywords: C, ...b } = e;
  return m.createElement(ye.div, { ref: Hr(s, t), ...b, id: o, "cmdk-item": "", role: "option", "aria-disabled": !!j, "aria-selected": !!h, "data-disabled": !!j, "data-selected": !!h, onPointerMove: j || a.getDisablePointerSelection() ? void 0 : S, onClick: j ? void 0 : v }, e.children);
}), bN = m.forwardRef((e, t) => {
  let { heading: n, children: r, forceMount: o, ...s } = e, l = pt(), a = m.useRef(null), c = m.useRef(null), u = pt(), f = Ns(), d = hr((p) => o || f.filter() === !1 ? !0 : p.search ? p.filtered.groups.has(l) : !0);
  Xr(() => f.group(l), []), uS(l, a, [e.value, e.heading, c]);
  let h = m.useMemo(() => ({ id: l, forceMount: o }), [o]);
  return m.createElement(ye.div, { ref: Hr(a, t), ...s, "cmdk-group": "", role: "presentation", hidden: d ? void 0 : !0 }, n && m.createElement("div", { ref: c, "cmdk-group-heading": "", "aria-hidden": !0, id: u }, n), oc(e, (p) => m.createElement("div", { "cmdk-group-items": "", role: "group", "aria-labelledby": n ? u : void 0 }, m.createElement(lS.Provider, { value: h }, p))));
}), kN = m.forwardRef((e, t) => {
  let { alwaysRender: n, ...r } = e, o = m.useRef(null), s = hr((l) => !l.search);
  return !n && !s ? null : m.createElement(ye.div, { ref: Hr(o, t), ...r, "cmdk-separator": "", role: "separator" });
}), EN = m.forwardRef((e, t) => {
  let { onValueChange: n, ...r } = e, o = e.value != null, s = Kp(), l = hr((u) => u.search), a = hr((u) => u.selectedItemId), c = Ns();
  return m.useEffect(() => {
    e.value != null && s.setState("search", e.value);
  }, [e.value]), m.createElement(ye.input, { ref: t, ...r, "cmdk-input": "", autoComplete: "off", autoCorrect: "off", spellCheck: !1, "aria-autocomplete": "list", role: "combobox", "aria-expanded": !0, "aria-controls": c.listId, "aria-labelledby": c.labelId, "aria-activedescendant": a, id: c.inputId, type: "text", value: o ? e.value : l, onChange: (u) => {
    o || s.setState("search", u.target.value), n == null || n(u.target.value);
  } });
}), RN = m.forwardRef((e, t) => {
  let { children: n, label: r = "Suggestions", ...o } = e, s = m.useRef(null), l = m.useRef(null), a = hr((u) => u.selectedItemId), c = Ns();
  return m.useEffect(() => {
    if (l.current && s.current) {
      let u = l.current, f = s.current, d, h = new ResizeObserver(() => {
        d = requestAnimationFrame(() => {
          let p = u.offsetHeight;
          f.style.setProperty("--cmdk-list-height", p.toFixed(1) + "px");
        });
      });
      return h.observe(u), () => {
        cancelAnimationFrame(d), h.unobserve(u);
      };
    }
  }, []), m.createElement(ye.div, { ref: Hr(s, t), ...o, "cmdk-list": "", role: "listbox", tabIndex: -1, "aria-activedescendant": a, "aria-label": r, id: c.listId }, oc(e, (u) => m.createElement("div", { ref: Hr(l, c.listInnerRef), "cmdk-list-sizer": "" }, u)));
}), NN = m.forwardRef((e, t) => {
  let { open: n, onOpenChange: r, overlayClassName: o, contentClassName: s, container: l, ...a } = e;
  return m.createElement(fN, { open: n, onOpenChange: r }, m.createElement(hN, { container: l }, m.createElement(mN, { "cmdk-overlay": "", className: o }), m.createElement(yN, { "aria-label": e.label, "cmdk-dialog": "", className: s }, m.createElement(aS, { ref: t, ...a }))));
}), PN = m.forwardRef((e, t) => hr((n) => n.filtered.count === 0) ? m.createElement(ye.div, { ref: t, ...e, "cmdk-empty": "", role: "presentation" }) : null), _N = m.forwardRef((e, t) => {
  let { progress: n, children: r, label: o = "Loading...", ...s } = e;
  return m.createElement(ye.div, { ref: t, ...s, "cmdk-loading": "", role: "progressbar", "aria-valuenow": n, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": o }, oc(e, (l) => m.createElement("div", { "aria-hidden": !0 }, l)));
}), co = Object.assign(aS, { List: RN, Item: CN, Input: EN, Group: bN, Separator: kN, Dialog: NN, Empty: PN, Loading: _N });
function IN(e, t) {
  let n = e.nextElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.nextElementSibling;
  }
}
function DN(e, t) {
  let n = e.previousElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.previousElementSibling;
  }
}
function cS(e) {
  let t = m.useRef(e);
  return Xr(() => {
    t.current = e;
  }), t;
}
var Xr = typeof window > "u" ? m.useEffect : m.useLayoutEffect;
function go(e) {
  let t = m.useRef();
  return t.current === void 0 && (t.current = e()), t;
}
function hr(e) {
  let t = Kp(), n = () => e(t.snapshot());
  return m.useSyncExternalStore(t.subscribe, n, n);
}
function uS(e, t, n, r = []) {
  let o = m.useRef(), s = Ns();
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
var TN = () => {
  let [e, t] = m.useState(), n = go(() => /* @__PURE__ */ new Map());
  return Xr(() => {
    n.current.forEach((r) => r()), n.current = /* @__PURE__ */ new Map();
  }, [e]), (r, o) => {
    n.current.set(r, o), t({});
  };
};
function MN(e) {
  let t = e.type;
  return typeof t == "function" ? t(e.props) : "render" in t ? t.render(e.props) : e;
}
function oc({ asChild: e, children: t }, n) {
  return e && m.isValidElement(t) ? m.cloneElement(MN(t), { ref: t.ref }, n(t.props.children)) : n(t);
}
var FN = { position: "absolute", width: "1px", height: "1px", padding: "0", margin: "-1px", overflow: "hidden", clip: "rect(0, 0, 0, 0)", whiteSpace: "nowrap", borderWidth: "0" };
const dS = "__jf_empty__", rg = (e) => e === "" ? dS : e, AN = (e) => e === dS ? "" : e;
function Gd(e) {
  return e == null || typeof e == "boolean" ? "" : typeof e == "string" || typeof e == "number" ? String(e) : Array.isArray(e) ? e.map(Gd).join("") : q.isValidElement(e) ? Gd(e.props.children) : "";
}
function ON(e) {
  const t = [], n = (r, o) => {
    q.Children.forEach(r, (s) => {
      if (!q.isValidElement(s)) return;
      const l = s.props;
      if (s.type === "option") {
        const a = Gd(l.children).trim();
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
  const t = m.useMemo(
    () => ON(e.children),
    [e.children]
  ), [n, r] = m.useState(e.defaultValue ?? ""), o = e.value !== void 0 ? e.value : n, [s, l] = m.useState(!1), a = (p) => {
    var v;
    e.value === void 0 && r(p), (v = e.onValueChange) == null || v.call(e, p);
  }, c = t.find((p) => p.value === o), u = ((e.className ?? "") + " jf-select").trim(), f = /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-val", children: c ? c.label : e.placeholder ?? "" }),
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-chev", "aria-hidden": "true" })
  ] }), d = [];
  for (const p of t) {
    const v = d[d.length - 1];
    v && v.label === p.group ? v.items.push(p) : d.push({ label: p.group, items: [p] });
  }
  if (e.searchable)
    return /* @__PURE__ */ i.jsxs(WR, { open: s, onOpenChange: l, children: [
      /* @__PURE__ */ i.jsx(KR, { asChild: !0, children: /* @__PURE__ */ i.jsx(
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
      /* @__PURE__ */ i.jsx(qR, { children: /* @__PURE__ */ i.jsx(
        QR,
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
              d.map((p, v) => /* @__PURE__ */ i.jsx(
                co.Group,
                {
                  heading: p.label,
                  className: "jf-select-group",
                  children: p.items.map((S) => /* @__PURE__ */ i.jsxs(
                    co.Item,
                    {
                      className: "jf-select-item",
                      disabled: S.disabled,
                      value: S.label + " " + S.value,
                      "data-checked": S.value === o || void 0,
                      onSelect: () => {
                        a(S.value), l(!1);
                      },
                      children: [
                        /* @__PURE__ */ i.jsx("span", { className: "jf-select-item-label", children: S.label }),
                        S.value === o ? /* @__PURE__ */ i.jsx("span", { className: "jf-select-check", "aria-hidden": "true", children: "✓" }) : null
                      ]
                    },
                    S.value + "\0" + S.label
                  ))
                },
                v
              ))
            ] })
          ] })
        }
      ) })
    ] });
  const h = t.some((p) => p.value === o);
  return /* @__PURE__ */ i.jsxs(
    rR,
    {
      value: h ? rg(o) : void 0,
      disabled: e.disabled,
      onValueChange: (p) => a(AN(p)),
      children: [
        /* @__PURE__ */ i.jsx(
          iR,
          {
            id: e.id,
            className: u,
            style: e.style,
            "aria-label": e["aria-label"],
            "data-jf-value": o,
            children: f
          }
        ),
        /* @__PURE__ */ i.jsx(cR, { children: /* @__PURE__ */ i.jsx(
          uR,
          {
            className: "jf-select-content",
            position: "popper",
            sideOffset: 4,
            children: /* @__PURE__ */ i.jsx(vR, { className: "jf-select-viewport", children: d.map((p, v) => {
              const S = p.items.map((j) => /* @__PURE__ */ i.jsxs(
                kR,
                {
                  className: "jf-select-item",
                  value: rg(j.value),
                  disabled: j.disabled,
                  children: [
                    /* @__PURE__ */ i.jsx(ER, { children: j.label }),
                    /* @__PURE__ */ i.jsx(NR, { className: "jf-select-check", children: "✓" })
                  ]
                },
                j.value + "\0" + j.label
              ));
              return p.label ? /* @__PURE__ */ i.jsxs(SR, { className: "jf-select-group", children: [
                /* @__PURE__ */ i.jsx(CR, { className: "jf-select-group-label", children: p.label }),
                S
              ] }, v) : /* @__PURE__ */ i.jsx(q.Fragment, { children: S }, v);
            }) })
          }
        ) })
      ]
    }
  );
}
function fS(e) {
  const t = ((e.className ?? "") + (e.checked && !e.children ? " on" : "")).trim();
  return /* @__PURE__ */ i.jsx(
    LR,
    {
      type: "button",
      className: t,
      checked: e.checked,
      disabled: e.disabled,
      "aria-label": e["aria-label"],
      onCheckedChange: e.onCheckedChange,
      children: e.children ?? /* @__PURE__ */ i.jsx($R, { asChild: !0, children: /* @__PURE__ */ i.jsx("span", {}) })
    }
  );
}
var jr, og = Tt;
jr = og.createRoot, og.hydrateRoot;
let xi = null;
function LN() {
  return xi || (xi = import(new URL("assets/rich-text.js", document.baseURI).href), xi.catch(() => {
    xi = null;
  })), xi;
}
function zN({
  text: e,
  sources: t
}) {
  const n = m.useRef(null), r = m.useRef(null), [o, s] = m.useState(!1), l = m.useRef({ text: e, sources: t });
  return l.current = { text: e, sources: t }, m.useEffect(() => {
    let a = !0;
    return LN().then((c) => {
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
  }, []), m.useEffect(() => {
    r.current && r.current.update({ text: e, sources: t });
  }, [e, t]), /* @__PURE__ */ i.jsxs("div", { className: "jc-rich-host", children: [
    !o && /* @__PURE__ */ i.jsx("span", { className: "jc-rich-plain", children: e }),
    /* @__PURE__ */ i.jsx("div", { ref: n })
  ] });
}
function Fn({ label: e, rows: t = 3, className: n }) {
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
function Ae({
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
function Cr({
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
const iu = /* @__PURE__ */ new Map();
function no(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = iu.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    iu.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = jr(n), r._jcEl = n, iu.set(e, r)), Tt.flushSync(() => r.render(/* @__PURE__ */ i.jsx(i.Fragment, { children: t }))), !0;
}
function Kd({ snap: e }) {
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
function $N({ snap: e }) {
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
function VN({ snap: e }) {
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
function Jn(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Ct(e, t) {
  return (n) => {
    t.setState((r) => ({
      ...r,
      [e]: Jn(n, r[e])
    }));
  };
}
function ic(e) {
  return e instanceof Function;
}
function BN(e) {
  return Array.isArray(e) && e.every((t) => typeof t == "number");
}
function HN(e, t) {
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
      const f = Math.round((Date.now() - l) * 100) / 100, d = Math.round((Date.now() - u) * 100) / 100, h = d / 16, p = (v, S) => {
        for (v = String(v); v.length < S; )
          v = " " + v;
        return v;
      };
      console.info(`%c⏱ ${p(d, 5)} /${p(f, 5)} ms`, `
            font-size: .6rem;
            font-weight: bold;
            color: hsl(${Math.max(0, Math.min(120 - 120 * h, 120))}deg 100% 31%);`, n == null ? void 0 : n.key);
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
function UN(e, t, n, r) {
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
function WN(e, t, n, r) {
  var o, s;
  const a = {
    ...e._getDefaultColumnDef(),
    ...t
  }, c = a.accessorKey;
  let u = (o = (s = a.id) != null ? s : c ? typeof String.prototype.replaceAll == "function" ? c.replaceAll(".", "_") : c.replace(/\./g, "_") : void 0) != null ? o : typeof a.header == "string" ? a.header : void 0, f;
  if (a.accessorFn ? f = a.accessorFn : c && (c.includes(".") ? f = (h) => {
    let p = h;
    for (const S of c.split(".")) {
      var v;
      p = (v = p) == null ? void 0 : v[S];
    }
    return p;
  } : f = (h) => h[a.accessorKey]), !u)
    throw new Error();
  let d = {
    id: `${String(u)}`,
    accessorFn: f,
    parent: r,
    depth: n,
    columnDef: a,
    columns: [],
    getFlatColumns: Q(() => [!0], () => {
      var h;
      return [d, ...(h = d.columns) == null ? void 0 : h.flatMap((p) => p.getFlatColumns())];
    }, Z(e.options, "debugColumns")),
    getLeafColumns: Q(() => [e._getOrderColumnsFn()], (h) => {
      var p;
      if ((p = d.columns) != null && p.length) {
        let v = d.columns.flatMap((S) => S.getLeafColumns());
        return h(v);
      }
      return [d];
    }, Z(e.options, "debugColumns"))
  };
  for (const h of e._features)
    h.createColumn == null || h.createColumn(d, e);
  return d;
}
const Qe = "debugHeaders";
function ig(e, t, n) {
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
const GN = {
  createTable: (e) => {
    e.getHeaderGroups = Q(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => {
      var s, l;
      const a = (s = r == null ? void 0 : r.map((d) => n.find((h) => h.id === d)).filter(Boolean)) != null ? s : [], c = (l = o == null ? void 0 : o.map((d) => n.find((h) => h.id === d)).filter(Boolean)) != null ? l : [], u = n.filter((d) => !(r != null && r.includes(d.id)) && !(o != null && o.includes(d.id)));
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
  const a = function(h, p) {
    p === void 0 && (p = 1), l = Math.max(l, p), h.filter((v) => v.getIsVisible()).forEach((v) => {
      var S;
      (S = v.columns) != null && S.length && a(v.columns, p + 1);
    }, 0);
  };
  a(e);
  let c = [];
  const u = (h, p) => {
    const v = {
      depth: p,
      id: [r, `${p}`].filter(Boolean).join("_"),
      headers: []
    }, S = [];
    h.forEach((j) => {
      const g = [...S].reverse()[0], y = j.column.depth === v.depth;
      let x, C = !1;
      if (y && j.column.parent ? x = j.column.parent : (x = j.column, C = !0), g && (g == null ? void 0 : g.column) === x)
        g.subHeaders.push(j);
      else {
        const b = ig(n, x, {
          id: [r, p, x.id, j == null ? void 0 : j.id].filter(Boolean).join("_"),
          isPlaceholder: C,
          placeholderId: C ? `${S.filter((E) => E.column === x).length}` : void 0,
          depth: p,
          index: S.length
        });
        b.subHeaders.push(j), S.push(b);
      }
      v.headers.push(j), j.headerGroup = v;
    }), c.push(v), p > 0 && u(S, p - 1);
  }, f = t.map((h, p) => ig(n, h, {
    depth: l,
    index: p
  }));
  u(f, l - 1), c.reverse();
  const d = (h) => h.filter((v) => v.column.getIsVisible()).map((v) => {
    let S = 0, j = 0, g = [0];
    v.subHeaders && v.subHeaders.length ? (g = [], d(v.subHeaders).forEach((x) => {
      let {
        colSpan: C,
        rowSpan: b
      } = x;
      S += C, g.push(b);
    })) : S = 1;
    const y = Math.min(...g);
    return j = j + y, v.colSpan = S, v.rowSpan = j, {
      colSpan: S,
      rowSpan: j
    };
  });
  return d((o = (s = c[0]) == null ? void 0 : s.headers) != null ? o : []), c;
}
const Xp = (e, t, n, r, o, s, l) => {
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
    getLeafRows: () => HN(a.subRows, (c) => c.subRows),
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
    getAllCells: Q(() => [e.getAllLeafColumns()], (c) => c.map((u) => UN(e, a, u, u.id)), Z(e.options, "debugRows")),
    _getAllCellsByColumnId: Q(() => [a.getAllCells()], (c) => c.reduce((u, f) => (u[f.column.id] = f, u), {}), Z(e.options, "debugRows"))
  };
  for (let c = 0; c < e._features.length; c++) {
    const u = e._features[c];
    u == null || u.createRow == null || u.createRow(a, e);
  }
  return a;
}, KN = {
  createColumn: (e, t) => {
    e._getFacetedRowModel = t.options.getFacetedRowModel && t.options.getFacetedRowModel(t, e.id), e.getFacetedRowModel = () => e._getFacetedRowModel ? e._getFacetedRowModel() : t.getPreFilteredRowModel(), e._getFacetedUniqueValues = t.options.getFacetedUniqueValues && t.options.getFacetedUniqueValues(t, e.id), e.getFacetedUniqueValues = () => e._getFacetedUniqueValues ? e._getFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getFacetedMinMaxValues = t.options.getFacetedMinMaxValues && t.options.getFacetedMinMaxValues(t, e.id), e.getFacetedMinMaxValues = () => {
      if (e._getFacetedMinMaxValues)
        return e._getFacetedMinMaxValues();
    };
  }
}, pS = (e, t, n) => {
  var r, o;
  const s = n == null || (r = n.toString()) == null ? void 0 : r.toLowerCase();
  return !!(!((o = e.getValue(t)) == null || (o = o.toString()) == null || (o = o.toLowerCase()) == null) && o.includes(s));
};
pS.autoRemove = (e) => qt(e);
const hS = (e, t, n) => {
  var r;
  return !!(!((r = e.getValue(t)) == null || (r = r.toString()) == null) && r.includes(n));
};
hS.autoRemove = (e) => qt(e);
const mS = (e, t, n) => {
  var r;
  return ((r = e.getValue(t)) == null || (r = r.toString()) == null ? void 0 : r.toLowerCase()) === (n == null ? void 0 : n.toLowerCase());
};
mS.autoRemove = (e) => qt(e);
const gS = (e, t, n) => {
  var r;
  return (r = e.getValue(t)) == null ? void 0 : r.includes(n);
};
gS.autoRemove = (e) => qt(e);
const vS = (e, t, n) => !n.some((r) => {
  var o;
  return !((o = e.getValue(t)) != null && o.includes(r));
});
vS.autoRemove = (e) => qt(e) || !(e != null && e.length);
const yS = (e, t, n) => n.some((r) => {
  var o;
  return (o = e.getValue(t)) == null ? void 0 : o.includes(r);
});
yS.autoRemove = (e) => qt(e) || !(e != null && e.length);
const xS = (e, t, n) => e.getValue(t) === n;
xS.autoRemove = (e) => qt(e);
const wS = (e, t, n) => e.getValue(t) == n;
wS.autoRemove = (e) => qt(e);
const Yp = (e, t, n) => {
  let [r, o] = n;
  const s = e.getValue(t);
  return s >= r && s <= o;
};
Yp.resolveFilterValue = (e) => {
  let [t, n] = e, r = typeof t != "number" ? parseFloat(t) : t, o = typeof n != "number" ? parseFloat(n) : n, s = t === null || Number.isNaN(r) ? -1 / 0 : r, l = n === null || Number.isNaN(o) ? 1 / 0 : o;
  if (s > l) {
    const a = s;
    s = l, l = a;
  }
  return [s, l];
};
Yp.autoRemove = (e) => qt(e) || qt(e[0]) && qt(e[1]);
const wn = {
  includesString: pS,
  includesStringSensitive: hS,
  equalsString: mS,
  arrIncludes: gS,
  arrIncludesAll: vS,
  arrIncludesSome: yS,
  equals: xS,
  weakEquals: wS,
  inNumberRange: Yp
};
function qt(e) {
  return e == null || e === "";
}
const XN = {
  getDefaultColumnDef: () => ({
    filterFn: "auto"
  }),
  getInitialState: (e) => ({
    columnFilters: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnFiltersChange: Ct("columnFilters", e),
    filterFromLeafRows: !1,
    maxLeafRowFilterDepth: 100
  }),
  createColumn: (e, t) => {
    e.getAutoFilterFn = () => {
      const n = t.getCoreRowModel().flatRows[0], r = n == null ? void 0 : n.getValue(e.id);
      return typeof r == "string" ? wn.includesString : typeof r == "number" ? wn.inNumberRange : typeof r == "boolean" || r !== null && typeof r == "object" ? wn.equals : Array.isArray(r) ? wn.arrIncludes : wn.weakEquals;
    }, e.getFilterFn = () => {
      var n, r;
      return ic(e.columnDef.filterFn) ? e.columnDef.filterFn : e.columnDef.filterFn === "auto" ? e.getAutoFilterFn() : (
        // @ts-ignore
        (n = (r = t.options.filterFns) == null ? void 0 : r[e.columnDef.filterFn]) != null ? n : wn[e.columnDef.filterFn]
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
        const o = e.getFilterFn(), s = r == null ? void 0 : r.find((f) => f.id === e.id), l = Jn(n, s ? s.value : void 0);
        if (sg(o, l, e)) {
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
        return (s = Jn(t, o)) == null ? void 0 : s.filter((l) => {
          const a = n.find((c) => c.id === l.id);
          if (a) {
            const c = a.getFilterFn();
            if (sg(c, l.value, a))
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
function sg(e, t, n) {
  return (e && e.autoRemove ? e.autoRemove(t, n) : !1) || typeof t > "u" || typeof t == "string" && !t;
}
const YN = (e, t, n) => n.reduce((r, o) => {
  const s = o.getValue(e);
  return r + (typeof s == "number" ? s : 0);
}, 0), qN = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r > s || r === void 0 && s >= s) && (r = s);
  }), r;
}, QN = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r < s || r === void 0 && s >= s) && (r = s);
  }), r;
}, ZN = (e, t, n) => {
  let r, o;
  return n.forEach((s) => {
    const l = s.getValue(e);
    l != null && (r === void 0 ? l >= l && (r = o = l) : (r > l && (r = l), o < l && (o = l)));
  }), [r, o];
}, JN = (e, t) => {
  let n = 0, r = 0;
  if (t.forEach((o) => {
    let s = o.getValue(e);
    s != null && (s = +s) >= s && (++n, r += s);
  }), n) return r / n;
}, e1 = (e, t) => {
  if (!t.length)
    return;
  const n = t.map((s) => s.getValue(e));
  if (!BN(n))
    return;
  if (n.length === 1)
    return n[0];
  const r = Math.floor(n.length / 2), o = n.sort((s, l) => s - l);
  return n.length % 2 !== 0 ? o[r] : (o[r - 1] + o[r]) / 2;
}, t1 = (e, t) => Array.from(new Set(t.map((n) => n.getValue(e))).values()), n1 = (e, t) => new Set(t.map((n) => n.getValue(e))).size, r1 = (e, t) => t.length, su = {
  sum: YN,
  min: qN,
  max: QN,
  extent: ZN,
  mean: JN,
  median: e1,
  unique: t1,
  uniqueCount: n1,
  count: r1
}, o1 = {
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
    onGroupingChange: Ct("grouping", e),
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
        return su.sum;
      if (Object.prototype.toString.call(r) === "[object Date]")
        return su.extent;
    }, e.getAggregationFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return ic(e.columnDef.aggregationFn) ? e.columnDef.aggregationFn : e.columnDef.aggregationFn === "auto" ? e.getAutoAggregationFn() : (n = (r = t.options.aggregationFns) == null ? void 0 : r[e.columnDef.aggregationFn]) != null ? n : su[e.columnDef.aggregationFn];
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
function i1(e, t, n) {
  if (!(t != null && t.length) || !n)
    return e;
  const r = e.filter((s) => !t.includes(s.id));
  return n === "remove" ? r : [...t.map((s) => e.find((l) => l.id === s)).filter(Boolean), ...r];
}
const s1 = {
  getInitialState: (e) => ({
    columnOrder: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnOrderChange: Ct("columnOrder", e)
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
      return i1(s, n, r);
    }, Z(e.options, "debugTable"));
  }
}, lu = () => ({
  left: [],
  right: []
}), l1 = {
  getInitialState: (e) => ({
    columnPinning: lu(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnPinningChange: Ct("columnPinning", e)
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
      return e.setColumnPinning(t ? lu() : (n = (r = e.initialState) == null ? void 0 : r.columnPinning) != null ? n : lu());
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
function a1(e) {
  return e || (typeof document < "u" ? document : null);
}
const al = {
  size: 150,
  minSize: 20,
  maxSize: Number.MAX_SAFE_INTEGER
}, au = () => ({
  startOffset: null,
  startSize: null,
  deltaOffset: null,
  deltaPercentage: null,
  isResizingColumn: !1,
  columnSizingStart: []
}), c1 = {
  getDefaultColumnDef: () => al,
  getInitialState: (e) => ({
    columnSizing: {},
    columnSizingInfo: au(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    columnResizeMode: "onEnd",
    columnResizeDirection: "ltr",
    onColumnSizingChange: Ct("columnSizing", e),
    onColumnSizingInfoChange: Ct("columnSizingInfo", e)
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
        if (!r || !o || (s.persist == null || s.persist(), cu(s) && s.touches && s.touches.length > 1))
          return;
        const l = e.getSize(), a = e ? e.getLeafHeaders().map((g) => [g.column.id, g.column.getSize()]) : [[r.id, r.getSize()]], c = cu(s) ? Math.round(s.touches[0].clientX) : s.clientX, u = {}, f = (g, y) => {
          typeof y == "number" && (t.setColumnSizingInfo((x) => {
            var C, b;
            const E = t.options.columnResizeDirection === "rtl" ? -1 : 1, k = (y - ((C = x == null ? void 0 : x.startOffset) != null ? C : 0)) * E, w = Math.max(k / ((b = x == null ? void 0 : x.startSize) != null ? b : 0), -0.999999);
            return x.columnSizingStart.forEach((M) => {
              let [N, T] = M;
              u[N] = Math.round(Math.max(T + T * w, 0) * 100) / 100;
            }), {
              ...x,
              deltaOffset: k,
              deltaPercentage: w
            };
          }), (t.options.columnResizeMode === "onChange" || g === "end") && t.setColumnSizing((x) => ({
            ...x,
            ...u
          })));
        }, d = (g) => f("move", g), h = (g) => {
          f("end", g), t.setColumnSizingInfo((y) => ({
            ...y,
            isResizingColumn: !1,
            startOffset: null,
            startSize: null,
            deltaOffset: null,
            deltaPercentage: null,
            columnSizingStart: []
          }));
        }, p = a1(n), v = {
          moveHandler: (g) => d(g.clientX),
          upHandler: (g) => {
            p == null || p.removeEventListener("mousemove", v.moveHandler), p == null || p.removeEventListener("mouseup", v.upHandler), h(g.clientX);
          }
        }, S = {
          moveHandler: (g) => (g.cancelable && (g.preventDefault(), g.stopPropagation()), d(g.touches[0].clientX), !1),
          upHandler: (g) => {
            var y;
            p == null || p.removeEventListener("touchmove", S.moveHandler), p == null || p.removeEventListener("touchend", S.upHandler), g.cancelable && (g.preventDefault(), g.stopPropagation()), h((y = g.touches[0]) == null ? void 0 : y.clientX);
          }
        }, j = u1() ? {
          passive: !1
        } : !1;
        cu(s) ? (p == null || p.addEventListener("touchmove", S.moveHandler, j), p == null || p.addEventListener("touchend", S.upHandler, j)) : (p == null || p.addEventListener("mousemove", v.moveHandler, j), p == null || p.addEventListener("mouseup", v.upHandler, j)), t.setColumnSizingInfo((g) => ({
          ...g,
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
      e.setColumnSizingInfo(t ? au() : (n = e.initialState.columnSizingInfo) != null ? n : au());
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
function u1() {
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
function cu(e) {
  return e.type === "touchstart";
}
const d1 = {
  getInitialState: (e) => ({
    columnVisibility: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnVisibilityChange: Ct("columnVisibility", e)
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
const f1 = {
  createTable: (e) => {
    e._getGlobalFacetedRowModel = e.options.getFacetedRowModel && e.options.getFacetedRowModel(e, "__global__"), e.getGlobalFacetedRowModel = () => e.options.manualFiltering || !e._getGlobalFacetedRowModel ? e.getPreFilteredRowModel() : e._getGlobalFacetedRowModel(), e._getGlobalFacetedUniqueValues = e.options.getFacetedUniqueValues && e.options.getFacetedUniqueValues(e, "__global__"), e.getGlobalFacetedUniqueValues = () => e._getGlobalFacetedUniqueValues ? e._getGlobalFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getGlobalFacetedMinMaxValues = e.options.getFacetedMinMaxValues && e.options.getFacetedMinMaxValues(e, "__global__"), e.getGlobalFacetedMinMaxValues = () => {
      if (e._getGlobalFacetedMinMaxValues)
        return e._getGlobalFacetedMinMaxValues();
    };
  }
}, p1 = {
  getInitialState: (e) => ({
    globalFilter: void 0,
    ...e
  }),
  getDefaultOptions: (e) => ({
    onGlobalFilterChange: Ct("globalFilter", e),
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
    e.getGlobalAutoFilterFn = () => wn.includesString, e.getGlobalFilterFn = () => {
      var t, n;
      const {
        globalFilterFn: r
      } = e.options;
      return ic(r) ? r : r === "auto" ? e.getGlobalAutoFilterFn() : (t = (n = e.options.filterFns) == null ? void 0 : n[r]) != null ? t : wn[r];
    }, e.setGlobalFilter = (t) => {
      e.options.onGlobalFilterChange == null || e.options.onGlobalFilterChange(t);
    }, e.resetGlobalFilter = (t) => {
      e.setGlobalFilter(t ? void 0 : e.initialState.globalFilter);
    };
  }
}, h1 = {
  getInitialState: (e) => ({
    expanded: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onExpandedChange: Ct("expanded", e),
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
}, Xd = 0, Yd = 10, uu = () => ({
  pageIndex: Xd,
  pageSize: Yd
}), m1 = {
  getInitialState: (e) => ({
    ...e,
    pagination: {
      ...uu(),
      ...e == null ? void 0 : e.pagination
    }
  }),
  getDefaultOptions: (e) => ({
    onPaginationChange: Ct("pagination", e)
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
      const o = (s) => Jn(r, s);
      return e.options.onPaginationChange == null ? void 0 : e.options.onPaginationChange(o);
    }, e.resetPagination = (r) => {
      var o;
      e.setPagination(r ? uu() : (o = e.initialState.pagination) != null ? o : uu());
    }, e.setPageIndex = (r) => {
      e.setPagination((o) => {
        let s = Jn(r, o.pageIndex);
        const l = typeof e.options.pageCount > "u" || e.options.pageCount === -1 ? Number.MAX_SAFE_INTEGER : e.options.pageCount - 1;
        return s = Math.max(0, Math.min(s, l)), {
          ...o,
          pageIndex: s
        };
      });
    }, e.resetPageIndex = (r) => {
      var o, s;
      e.setPageIndex(r ? Xd : (o = (s = e.initialState) == null || (s = s.pagination) == null ? void 0 : s.pageIndex) != null ? o : Xd);
    }, e.resetPageSize = (r) => {
      var o, s;
      e.setPageSize(r ? Yd : (o = (s = e.initialState) == null || (s = s.pagination) == null ? void 0 : s.pageSize) != null ? o : Yd);
    }, e.setPageSize = (r) => {
      e.setPagination((o) => {
        const s = Math.max(1, Jn(r, o.pageSize)), l = o.pageSize * o.pageIndex, a = Math.floor(l / s);
        return {
          ...o,
          pageIndex: a,
          pageSize: s
        };
      });
    }, e.setPageCount = (r) => e.setPagination((o) => {
      var s;
      let l = Jn(r, (s = e.options.pageCount) != null ? s : -1);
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
}, du = () => ({
  top: [],
  bottom: []
}), g1 = {
  getInitialState: (e) => ({
    rowPinning: du(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onRowPinningChange: Ct("rowPinning", e)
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
          var d, h;
          return {
            top: ((d = c == null ? void 0 : c.top) != null ? d : []).filter((S) => !(a != null && a.has(S))),
            bottom: [...((h = c == null ? void 0 : c.bottom) != null ? h : []).filter((S) => !(a != null && a.has(S))), ...Array.from(a)]
          };
        }
        if (n === "top") {
          var p, v;
          return {
            top: [...((p = c == null ? void 0 : c.top) != null ? p : []).filter((S) => !(a != null && a.has(S))), ...Array.from(a)],
            bottom: ((v = c == null ? void 0 : c.bottom) != null ? v : []).filter((S) => !(a != null && a.has(S)))
          };
        }
        return {
          top: ((u = c == null ? void 0 : c.top) != null ? u : []).filter((S) => !(a != null && a.has(S))),
          bottom: ((f = c == null ? void 0 : c.bottom) != null ? f : []).filter((S) => !(a != null && a.has(S)))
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
      return e.setRowPinning(t ? du() : (n = (r = e.initialState) == null ? void 0 : r.rowPinning) != null ? n : du());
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
}, v1 = {
  getInitialState: (e) => ({
    rowSelection: {},
    ...e
  }),
  getDefaultOptions: (e) => ({
    onRowSelectionChange: Ct("rowSelection", e),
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
        qd(o, s.id, r, !0, e);
      }), o;
    }), e.getPreSelectedRowModel = () => e.getCoreRowModel(), e.getSelectedRowModel = Q(() => [e.getState().rowSelection, e.getCoreRowModel()], (t, n) => Object.keys(t).length ? fu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, Z(e.options, "debugTable")), e.getFilteredSelectedRowModel = Q(() => [e.getState().rowSelection, e.getFilteredRowModel()], (t, n) => Object.keys(t).length ? fu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, Z(e.options, "debugTable")), e.getGroupedSelectedRowModel = Q(() => [e.getState().rowSelection, e.getSortedRowModel()], (t, n) => Object.keys(t).length ? fu(e, n) : {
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
        return qd(a, e.id, n, (l = r == null ? void 0 : r.selectChildren) != null ? l : !0, t), a;
      });
    }, e.getIsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return qp(e, n);
    }, e.getIsSomeSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return Qd(e, n) === "some";
    }, e.getIsAllSubRowsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return Qd(e, n) === "all";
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
}, qd = (e, t, n, r, o) => {
  var s;
  const l = o.getRow(t, !0);
  n ? (l.getCanMultiSelect() || Object.keys(e).forEach((a) => delete e[a]), l.getCanSelect() && (e[t] = !0)) : delete e[t], r && (s = l.subRows) != null && s.length && l.getCanSelectSubRows() && l.subRows.forEach((a) => qd(e, a.id, n, r, o));
};
function fu(e, t) {
  const n = e.getState().rowSelection, r = [], o = {}, s = function(l, a) {
    return l.map((c) => {
      var u;
      const f = qp(c, n);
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
function qp(e, t) {
  var n;
  return (n = t[e.id]) != null ? n : !1;
}
function Qd(e, t, n) {
  var r;
  if (!((r = e.subRows) != null && r.length)) return !1;
  let o = !0, s = !1;
  return e.subRows.forEach((l) => {
    if (!(s && !o) && (l.getCanSelect() && (qp(l, t) ? s = !0 : o = !1), l.subRows && l.subRows.length)) {
      const a = Qd(l, t);
      a === "all" ? s = !0 : (a === "some" && (s = !0), o = !1);
    }
  }), o ? "all" : s ? "some" : !1;
}
const Zd = /([0-9]+)/gm, y1 = (e, t, n) => SS(mr(e.getValue(n)).toLowerCase(), mr(t.getValue(n)).toLowerCase()), x1 = (e, t, n) => SS(mr(e.getValue(n)), mr(t.getValue(n))), w1 = (e, t, n) => Qp(mr(e.getValue(n)).toLowerCase(), mr(t.getValue(n)).toLowerCase()), S1 = (e, t, n) => Qp(mr(e.getValue(n)), mr(t.getValue(n))), j1 = (e, t, n) => {
  const r = e.getValue(n), o = t.getValue(n);
  return r > o ? 1 : r < o ? -1 : 0;
}, C1 = (e, t, n) => Qp(e.getValue(n), t.getValue(n));
function Qp(e, t) {
  return e === t ? 0 : e > t ? 1 : -1;
}
function mr(e) {
  return typeof e == "number" ? isNaN(e) || e === 1 / 0 || e === -1 / 0 ? "" : String(e) : typeof e == "string" ? e : "";
}
function SS(e, t) {
  const n = e.split(Zd).filter(Boolean), r = t.split(Zd).filter(Boolean);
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
  alphanumeric: y1,
  alphanumericCaseSensitive: x1,
  text: w1,
  textCaseSensitive: S1,
  datetime: j1,
  basic: C1
}, b1 = {
  getInitialState: (e) => ({
    sorting: [],
    ...e
  }),
  getDefaultColumnDef: () => ({
    sortingFn: "auto",
    sortUndefined: 1
  }),
  getDefaultOptions: (e) => ({
    onSortingChange: Ct("sorting", e),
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
        if (typeof s == "string" && (r = !0, s.split(Zd).length > 1))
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
      return ic(e.columnDef.sortingFn) ? e.columnDef.sortingFn : e.columnDef.sortingFn === "auto" ? e.getAutoSortingFn() : (n = (r = t.options.sortingFns) == null ? void 0 : r[e.columnDef.sortingFn]) != null ? n : wi[e.columnDef.sortingFn];
    }, e.toggleSorting = (n, r) => {
      const o = e.getNextSortingOrder(), s = typeof n < "u" && n !== null;
      t.setSorting((l) => {
        const a = l == null ? void 0 : l.find((p) => p.id === e.id), c = l == null ? void 0 : l.findIndex((p) => p.id === e.id);
        let u = [], f, d = s ? n : o === "desc";
        if (l != null && l.length && e.getCanMultiSort() && r ? a ? f = "toggle" : f = "add" : l != null && l.length && c !== l.length - 1 ? f = "replace" : a ? f = "toggle" : f = "replace", f === "toggle" && (s || o || (f = "remove")), f === "add") {
          var h;
          u = [...l, {
            id: e.id,
            desc: d
          }], u.splice(0, u.length - ((h = t.options.maxMultiSortColCount) != null ? h : Number.MAX_SAFE_INTEGER));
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
}, k1 = [
  GN,
  d1,
  s1,
  l1,
  KN,
  XN,
  f1,
  //depends on ColumnFaceting
  p1,
  //depends on ColumnFiltering
  b1,
  o1,
  //depends on RowSorting
  h1,
  m1,
  g1,
  v1,
  c1
];
function E1(e) {
  var t, n;
  const r = [...k1, ...(t = e._features) != null ? t : []];
  let o = {
    _features: r
  };
  const s = o._features.reduce((h, p) => Object.assign(h, p.getDefaultOptions == null ? void 0 : p.getDefaultOptions(o)), {}), l = (h) => o.options.mergeOptions ? o.options.mergeOptions(s, h) : {
    ...s,
    ...h
  };
  let c = {
    ...{},
    ...(n = e.initialState) != null ? n : {}
  };
  o._features.forEach((h) => {
    var p;
    c = (p = h.getInitialState == null ? void 0 : h.getInitialState(c)) != null ? p : c;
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
    _queue: (h) => {
      u.push(h), f || (f = !0, Promise.resolve().then(() => {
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
    setOptions: (h) => {
      const p = Jn(h, o.options);
      o.options = l(p);
    },
    getState: () => o.options.state,
    setState: (h) => {
      o.options.onStateChange == null || o.options.onStateChange(h);
    },
    _getRowId: (h, p, v) => {
      var S;
      return (S = o.options.getRowId == null ? void 0 : o.options.getRowId(h, p, v)) != null ? S : `${v ? [v.id, p].join(".") : p}`;
    },
    getCoreRowModel: () => (o._getCoreRowModel || (o._getCoreRowModel = o.options.getCoreRowModel(o)), o._getCoreRowModel()),
    // The final calls start at the bottom of the model,
    // expanded rows, which then work their way up
    getRowModel: () => o.getPaginationRowModel(),
    //in next version, we should just pass in the row model as the optional 2nd arg
    getRow: (h, p) => {
      let v = (p ? o.getPrePaginationRowModel() : o.getRowModel()).rowsById[h];
      if (!v && (v = o.getCoreRowModel().rowsById[h], !v))
        throw new Error();
      return v;
    },
    _getDefaultColumnDef: Q(() => [o.options.defaultColumn], (h) => {
      var p;
      return h = (p = h) != null ? p : {}, {
        header: (v) => {
          const S = v.header.column.columnDef;
          return S.accessorKey ? S.accessorKey : S.accessorFn ? S.id : null;
        },
        // footer: props => props.header.column.id,
        cell: (v) => {
          var S, j;
          return (S = (j = v.renderValue()) == null || j.toString == null ? void 0 : j.toString()) != null ? S : null;
        },
        ...o._features.reduce((v, S) => Object.assign(v, S.getDefaultColumnDef == null ? void 0 : S.getDefaultColumnDef()), {}),
        ...h
      };
    }, Z(e, "debugColumns")),
    _getColumnDefs: () => o.options.columns,
    getAllColumns: Q(() => [o._getColumnDefs()], (h) => {
      const p = function(v, S, j) {
        return j === void 0 && (j = 0), v.map((g) => {
          const y = WN(o, g, j, S), x = g;
          return y.columns = x.columns ? p(x.columns, y, j + 1) : [], y;
        });
      };
      return p(h);
    }, Z(e, "debugColumns")),
    getAllFlatColumns: Q(() => [o.getAllColumns()], (h) => h.flatMap((p) => p.getFlatColumns()), Z(e, "debugColumns")),
    _getAllFlatColumnsById: Q(() => [o.getAllFlatColumns()], (h) => h.reduce((p, v) => (p[v.id] = v, p), {}), Z(e, "debugColumns")),
    getAllLeafColumns: Q(() => [o.getAllColumns(), o._getOrderColumnsFn()], (h, p) => {
      let v = h.flatMap((S) => S.getLeafColumns());
      return p(v);
    }, Z(e, "debugColumns")),
    getColumn: (h) => o._getAllFlatColumnsById()[h]
  };
  Object.assign(o, d);
  for (let h = 0; h < o._features.length; h++) {
    const p = o._features[h];
    p == null || p.createTable == null || p.createTable(o);
  }
  return o;
}
function R1() {
  return (e) => Q(() => [e.options.data], (t) => {
    const n = {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, r = function(o, s, l) {
      s === void 0 && (s = 0);
      const a = [];
      for (let u = 0; u < o.length; u++) {
        const f = Xp(e, e._getRowId(o[u], u, l), o[u], u, s, void 0, l == null ? void 0 : l.id);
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
function N1(e) {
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
function P1(e, t, n) {
  return n.options.filterFromLeafRows ? _1(e, t, n) : I1(e, t, n);
}
function _1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const f = [];
    for (let h = 0; h < c.length; h++) {
      var d;
      let p = c[h];
      const v = Xp(n, p.id, p.original, p.index, p.depth, void 0, p.parentId);
      if (v.columnFilters = p.columnFilters, (d = p.subRows) != null && d.length && u < l) {
        if (v.subRows = a(p.subRows, u + 1), p = v, t(p) && !v.subRows.length) {
          f.push(p), s[p.id] = p, o.push(p);
          continue;
        }
        if (t(p) || v.subRows.length) {
          f.push(p), s[p.id] = p, o.push(p);
          continue;
        }
      } else
        p = v, t(p) && (f.push(p), s[p.id] = p, o.push(p));
    }
    return f;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: s
  };
}
function I1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const f = [];
    for (let h = 0; h < c.length; h++) {
      let p = c[h];
      if (t(p)) {
        var d;
        if ((d = p.subRows) != null && d.length && u < l) {
          const S = Xp(n, p.id, p.original, p.index, p.depth, void 0, p.parentId);
          S.subRows = a(p.subRows, u + 1), p = S;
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
function D1() {
  return (e) => Q(() => [e.getPreFilteredRowModel(), e.getState().columnFilters, e.getState().globalFilter], (t, n, r) => {
    if (!t.rows.length || !(n != null && n.length) && !r) {
      for (let h = 0; h < t.flatRows.length; h++)
        t.flatRows[h].columnFilters = {}, t.flatRows[h].columnFiltersMeta = {};
      return t;
    }
    const o = [], s = [];
    (n ?? []).forEach((h) => {
      var p;
      const v = e.getColumn(h.id);
      if (!v)
        return;
      const S = v.getFilterFn();
      S && o.push({
        id: h.id,
        filterFn: S,
        resolvedValue: (p = S.resolveFilterValue == null ? void 0 : S.resolveFilterValue(h.value)) != null ? p : h.value
      });
    });
    const l = (n ?? []).map((h) => h.id), a = e.getGlobalFilterFn(), c = e.getAllLeafColumns().filter((h) => h.getCanGlobalFilter());
    r && a && c.length && (l.push("__global__"), c.forEach((h) => {
      var p;
      s.push({
        id: h.id,
        filterFn: a,
        resolvedValue: (p = a.resolveFilterValue == null ? void 0 : a.resolveFilterValue(r)) != null ? p : r
      });
    }));
    let u, f;
    for (let h = 0; h < t.flatRows.length; h++) {
      const p = t.flatRows[h];
      if (p.columnFilters = {}, o.length)
        for (let v = 0; v < o.length; v++) {
          u = o[v];
          const S = u.id;
          p.columnFilters[S] = u.filterFn(p, S, u.resolvedValue, (j) => {
            p.columnFiltersMeta[S] = j;
          });
        }
      if (s.length) {
        for (let v = 0; v < s.length; v++) {
          f = s[v];
          const S = f.id;
          if (f.filterFn(p, S, f.resolvedValue, (j) => {
            p.columnFiltersMeta[S] = j;
          })) {
            p.columnFilters.__global__ = !0;
            break;
          }
        }
        p.columnFilters.__global__ !== !0 && (p.columnFilters.__global__ = !1);
      }
    }
    const d = (h) => {
      for (let p = 0; p < l.length; p++)
        if (h.columnFilters[l[p]] === !1)
          return !1;
      return !0;
    };
    return P1(t.rows, d, e);
  }, Z(e.options, "debugTable", "getFilteredRowModel", () => e._autoResetPageIndex()));
}
function T1(e) {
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
    } : d = N1({
      rows: l,
      flatRows: a,
      rowsById: c
    }), d.flatRows = [];
    const h = (p) => {
      d.flatRows.push(p), p.subRows.length && p.subRows.forEach(h);
    };
    return d.rows.forEach(h), d;
  }, Z(t.options, "debugTable"));
}
function M1() {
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
          var h;
          const v = s[p], S = l[v.id], j = S.sortUndefined, g = (h = v == null ? void 0 : v.desc) != null ? h : !1;
          let y = 0;
          if (j) {
            const x = f.getValue(v.id), C = d.getValue(v.id), b = x === void 0, E = C === void 0;
            if (b || E) {
              if (j === "first") return b ? -1 : 1;
              if (j === "last") return b ? 1 : -1;
              y = b && E ? 0 : b ? j : -j;
            }
          }
          if (y === 0 && (y = S.sortingFn(f, d, v.id)), y !== 0)
            return g && (y *= -1), S.invertSorting && (y *= -1), y;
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
function pu(e, t) {
  return e ? F1(e) ? /* @__PURE__ */ m.createElement(e, t) : e : null;
}
function F1(e) {
  return A1(e) || typeof e == "function" || O1(e);
}
function A1(e) {
  return typeof e == "function" && (() => {
    const t = Object.getPrototypeOf(e);
    return t.prototype && t.prototype.isReactComponent;
  })();
}
function O1(e) {
  return typeof e == "object" && typeof e.$$typeof == "symbol" && ["react.memo", "react.forward_ref"].includes(e.$$typeof.description);
}
function L1(e) {
  const t = {
    state: {},
    // Dummy state
    onStateChange: () => {
    },
    // noop
    renderFallbackValue: null,
    ...e
  }, [n] = m.useState(() => ({
    current: E1(t)
  })), [r, o] = m.useState(() => n.current.initialState);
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
function Zp(e) {
  const [t, n] = m.useState([]), [r, o] = m.useState(""), [s, l] = m.useState({}), a = m.useMemo(() => {
    var h;
    return (h = e.bulkActions) != null && h.length ? [{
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
  }, [e.columns, e.bulkActions]), c = L1({
    data: e.data,
    columns: a,
    state: { sorting: t, globalFilter: r, rowSelection: s },
    onSortingChange: n,
    onGlobalFilterChange: o,
    onRowSelectionChange: l,
    getRowId: (d) => e.getRowId(d),
    enableRowSelection: (d) => e.selectable ? e.selectable(d.original) : !0,
    getCoreRowModel: R1(),
    getSortedRowModel: M1(),
    getFilteredRowModel: D1(),
    getPaginationRowModel: T1(),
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
      /* @__PURE__ */ i.jsx("thead", { children: c.getHeaderGroups().map((d) => /* @__PURE__ */ i.jsx("tr", { children: d.headers.map((h) => /* @__PURE__ */ i.jsx(
        "th",
        {
          scope: "col",
          "aria-sort": h.column.getIsSorted() === "asc" ? "ascending" : h.column.getIsSorted() === "desc" ? "descending" : void 0,
          children: h.column.getCanSort() ? /* @__PURE__ */ i.jsxs(
            "button",
            {
              type: "button",
              className: "jc-th-sort",
              onClick: h.column.getToggleSortingHandler(),
              children: [
                pu(h.column.columnDef.header, h.getContext()),
                h.column.getIsSorted() === "asc" ? " ↑" : h.column.getIsSorted() === "desc" ? " ↓" : ""
              ]
            }
          ) : pu(h.column.columnDef.header, h.getContext())
        },
        h.id
      )) }, d.id)) }),
      /* @__PURE__ */ i.jsx("tbody", { children: c.getRowModel().rows.map((d) => /* @__PURE__ */ i.jsx("tr", { "aria-selected": d.getIsSelected() || void 0, children: d.getVisibleCells().map((h) => /* @__PURE__ */ i.jsx("td", { children: pu(h.column.columnDef.cell, h.getContext()) }, h.id)) }, d.id)) })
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
const Ut = "\x1B[", hu = Ut + "0m", lg = Ut + "2m", z1 = Ut + "1m", ag = {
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
}, cg = {
  member: "成员",
  bot: "Bot",
  absorb: "记忆吸收",
  other: "其他"
};
function $1(e) {
  return e.map((t) => {
    const n = cg[t.cat] || cg.other, r = ag[t.cat] || ag.other, o = t.detailCount > 0 ? " · 详情 " + t.detailCount + " 项" : "";
    return {
      ansi: lg + t.ts + hu + " " + r + z1 + n + hu + " " + t.action + lg + o + hu,
      plain: t.ts + " " + n + " " + t.action + o,
      level: n
    };
  });
}
let mu = null;
function V1() {
  return mu || (mu = import(new URL("assets/log-viewer.js", document.baseURI).href)), mu;
}
let Si = null;
function jS() {
  if (!Si) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), Si = import(e + "assets/assist.js"), Si.catch(() => {
      Si = null;
    });
  }
  return Si;
}
const B1 = [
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
function H1({ rows: e }) {
  const t = m.useRef(null), [n, r] = m.useState(""), o = $1(e), s = o.length + ":" + (o.length ? o[0].plain + "|" + o[o.length - 1].plain : "");
  return m.useEffect(() => {
    let l = null, a = !0;
    return V1().then((c) => {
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
function U1({ snap: e, bridge: t }) {
  var c, u, f;
  const n = e.ops, r = m.useRef(null), o = m.useRef(null), [s, l] = m.useState(!1);
  if (!e.live || !n)
    return /* @__PURE__ */ i.jsx(G, { t: "关于", d: "JARVIS 2.0 · 演示状态：单文件预览未连接后端，健康 / 备份 / 审计 / 设备连接后显示真实状态", children: /* @__PURE__ */ i.jsx(J, { t: "演示" }) });
  const a = (d, h, p = "", v = !1) => /* @__PURE__ */ i.jsx("button", { className: "set-btn", disabled: v, onClick: () => t.onOps(d, p), children: h });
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
        var d, h;
        return t.onOps(
          "logs-save",
          (((d = r.current) == null ? void 0 : d.value) ?? "") + ":" + (((h = o.current) == null ? void 0 : h.value) ?? "")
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
    /* @__PURE__ */ i.jsx(G, { t: "订阅监测", d: n.rss, state: n.rssState, children: /* @__PURE__ */ i.jsx(J, { t: n.rssTag }) }),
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
      Zp,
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
    s && /* @__PURE__ */ i.jsx(H1, { rows: n.auditLines || [] }),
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
      const h = {
        ready: "就绪",
        degraded: "需关注",
        unavailable: "未就绪",
        not_configured: "未配置",
        not_run: "未运行",
        error: "读取失败"
      }, p = d.tier === "ready" ? "ok" : d.tier === "error" ? "error" : "warning", v = d.count === null ? "计数读不到" : d.count + d.countLabel;
      return /* @__PURE__ */ i.jsxs(
        G,
        {
          t: d.label,
          d: v + " · " + d.detail,
          state: p,
          children: [
            /* @__PURE__ */ i.jsx(J, { t: h[d.tier] || d.tier }),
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
function W1({ snap: e, bridge: t }) {
  const n = e.legacy, [r, o] = m.useState({});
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
          Cr,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onLegacy("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(Fn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
        ] }) : /* @__PURE__ */ i.jsx(Ae, { text: "暂无待认领记忆。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onLegacy("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属记忆。" }) })
    }
  );
}
function G1({ snap: e, bridge: t }) {
  const n = e.exportClaim, [r, o] = m.useState({});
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
          Cr,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onExportClaim("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(Fn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsx(i.Fragment, { children: n.items.map((l) => {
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
        }) }) : /* @__PURE__ */ i.jsx(Ae, { text: "暂无待认领目标/员工。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onExportClaim("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属目标/员工。" }) })
    }
  );
}
const K1 = {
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
  const r = t.p35, [o, s] = m.useState(""), [l, a] = m.useState("");
  if (!r) return null;
  const c = r[e], u = K1[e], f = (h) => c.kind === h && c.text ? /* @__PURE__ */ i.jsx("p", { className: "sub p35-note", role: "status", children: c.text }) : null, d = (h, p = "查看", v = "") => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: !!c.busy,
      "aria-expanded": c.kind === h && !!c.text,
      onClick: () => n.onP35(e, h, v),
      children: c.busy === h ? "读取中…" : p
    }
  );
  return /* @__PURE__ */ i.jsx(fn, { id: "p35" + e, summary: u.title, snap: t, bridge: n, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    u.rows.map(([h, p, v]) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
      /* @__PURE__ */ i.jsx(Je, { label: p, sub: v, children: d(h) }),
      f(h)
    ] }, h)),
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
            onChange: (h) => s(h.target.value)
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
            onChange: (h) => a(h.target.value)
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
function ug({ group: e, snap: t, bridge: n }) {
  const r = t.ops35, [o, s] = m.useState((r == null ? void 0 : r.forms) ?? {}), [l, a] = m.useState({}), [c, u] = m.useState(null), f = m.useRef((r == null ? void 0 : r.forms) ?? {});
  if (m.useEffect(() => {
    if (!r) return;
    const k = f.current;
    f.current = r.forms, s((w) => {
      let M = w;
      for (const N of Object.keys(r.forms))
        k[N] !== r.forms[N] && w[N] !== r.forms[N] && (M = { ...M, [N]: r.forms[N] });
      return M;
    });
  }, [r]), !r) return null;
  const d = !!r.busy, h = (k, w, M) => {
    const N = n.onP35Ops({ act: k, kind: w, idx: M, forms: o, secrets: l, file: c }), T = () => {
      a({}), u(null);
    };
    N && typeof N.finally == "function" ? N.finally(T) : T();
  }, p = (k, w, M, N) => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: d,
      onClick: () => h(w, M, N),
      children: k
    }
  ), v = (k, w, M = 220) => /* @__PURE__ */ i.jsx(
    "input",
    {
      "data-p35e": k,
      "aria-label": w,
      placeholder: w,
      value: o[k] ?? "",
      style: { maxWidth: M },
      onChange: (N) => s({ ...o, [k]: N.target.value })
    }
  ), S = (k, w, M = 200) => /* @__PURE__ */ i.jsx(
    "input",
    {
      type: "password",
      "data-p35f-secret": k,
      "aria-label": w,
      placeholder: w,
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
  }, children: k }), g = (k, w, M, N = !1) => /* @__PURE__ */ i.jsx(Je, { label: k, sub: w, children: p("刷新列表", N ? "fload" : "load", M) }), y = (k, w, M) => /* @__PURE__ */ i.jsx(Je, { label: k, sub: w, children: j(M) }), x = (k, w) => {
    const M = r.lists[k];
    return M ? M.length ? M.map((N, T) => /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
      /* @__PURE__ */ i.jsx("div", { className: "tx", children: /* @__PURE__ */ i.jsx("b", { children: N.label }) }),
      j(w(N, T))
    ] }, k + T)) : /* @__PURE__ */ i.jsx(Ae, { text: "（暂无）" }) : null;
  }, C = r.text ? /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: r.text }) : null, b = r.live ? null : /* @__PURE__ */ i.jsx("p", { className: "sub", children: "原型模式未连接后端：下面的操作按钮点了只会明示未连接， 不会假装成功；连接后端后全部走真接口，危险动作二次/双确认， 凭据输入不留存。" });
  if (e === "e")
    return /* @__PURE__ */ i.jsx(
      fn,
      {
        id: "p35e",
        snap: t,
        bridge: n,
        summary: "可操作 · 提醒/例行/通知/反馈/备份/治理/技能/搜索/共享话题/保险库/连接",
        children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          b,
          g("提醒", "一句话新建（按后端时区解析），列表可删除", "reminders"),
          y("新建提醒", "例如：明天下午3点提醒我开会", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            v("reminderText", "明天下午3点提醒我开会"),
            p("新建提醒", "do", "reminder-create")
          ] })),
          x("reminders", (k, w) => p("删除", "act", "reminders-delete", w)),
          g("例行程序", "启停/手动跑/跳过下次/删除；新建/改名/运行记录在下一卡", "routines"),
          y("全部例行", r.routinesPausedAll ? "当前全部暂停中" : "暂停后例行不自动执行", /* @__PURE__ */ i.jsx(i.Fragment, { children: p(r.routinesPausedAll ? "恢复全部" : "暂停全部", "do", "routines-pause-all") })),
          x("routines", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p(k.enabled ? "停用" : "启用", "act", "routines-toggle", w),
            p("手动跑", "act", "routines-run", w),
            p("跳过下次", "act", "routines-skip", w),
            p("删除", "act", "routines-delete", w)
          ] })),
          g("通知", "确认/全部确认/删除", "notices"),
          y(
            "全部通知",
            "一键确认全部未确认通知",
            p("全部确认", "do", "notices-ack-all")
          ),
          x("notices", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            !k.acked && p("确认", "act", "notices-ack", w),
            p("删除", "act", "notices-delete", w)
          ] })),
          g("收件箱", "消息列表标已读", "inbox"),
          x("inbox", (k, w) => p("标已读", "act", "inbox-read", w)),
          g("反馈与支持", "提交反馈生成后端工单，工单可关闭", "tickets"),
          y("提交反馈", "主题必填，内容可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            v("fbSubject", "反馈主题", 160),
            v("fbBody", "反馈内容", 200),
            p("提交反馈", "do", "feedback")
          ] })),
          x("tickets", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("看详情", "act", "tickets-detail", w),
            k.status !== "closed" && p("关闭", "act", "tickets-close", w)
          ] })),
          y("备份与恢复", "立即备份；恢复最近备份双确认（回退后端数据）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "backup"),
            p("立即备份", "do", "backup-run"),
            p("恢复最近备份", "do", "backup-restore")
          ] })),
          y(
            "时区同步到后端",
            "把本机时区选择（" + r.tzLabel + "）写入后端，提醒/例行按它走",
            p("同步时区", "do", "timezone-sync")
          ),
          y(
            "每日摘要 / 成本路由",
            "账号级开关（只影响自己）：点按即按后端当前状态取反并回读确认",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              p("每日摘要开关", "do", "digest-toggle"),
              p("成本路由开关", "do", "cost-routing-toggle")
            ] })
          ),
          y(
            "权限试算",
            "只读判定能不能做（不建审批单）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              v("permAgent", "员工编号", 110),
              v("permCategory", "类别如filesystem", 135),
              v("permAction", "动作如read", 95),
              p("试算权限", "do", "perm-evaluate")
            ] })
          ),
          y(
            "成员邮箱检查",
            "拼写与允许域名（只建议、不阻断）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              v("memberEmail", "成员邮箱", 160),
              v("memberDomains", "允许域名逗号分隔可空", 160),
              p("检查邮箱", "do", "member-email-check")
            ] })
          ),
          y(
            "按任务用量",
            "当前空间任务用量全量（前50，未定价费用标未知）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              v("usageDays", "天数可空如30", 110),
              p("看任务用量", "do", "usage-by-task")
            ] })
          ),
          x("usageTasks", () => null),
          y(
            "吉祥物状态快照",
            "一次性读后端真实状态（只看得见自己账号下的员工）",
            p("看状态快照", "do", "avatar-snapshot")
          ),
          x("avatarStates", () => null),
          y("治理", "全局暂停/恢复；紧急停止双确认，解除需确认", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "governance"),
            p("全局暂停", "do", "gov-pause"),
            p("恢复执行", "do", "gov-resume"),
            p("紧急停止", "do", "gov-estop"),
            p("解除急停", "do", "gov-estop-clear")
          ] })),
          g("能力中心（技能）", "启停真开关；高危/风险未知启用须确认并复述风险档位", "skills"),
          x("skills", (k, w) => p(k.enabled ? "停用" : "启用", "act", "skills-toggle", w)),
          y("记忆 / 知识 / 文件搜索", "三源真搜索，单源失败明示；记忆与知识结果可删除", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            v("searchQ", "搜索词", 160),
            p("三源搜索", "do", "search")
          ] })),
          x("memory", (k, w) => p("遗忘", "act", "memory-delete", w)),
          x("knowledge", (k, w) => p("删除", "act", "knowledge-delete", w)),
          x("files", () => null),
          g("共享话题", "新建（参与员工逗号分隔）/以参与者身份发言", "shared"),
          y("新建话题", "标题可空，参与员工必填", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            v("sharedTitle", "话题标题", 140),
            v("sharedBots", "参与员工，逗号分隔", 180),
            p("新建话题", "do", "shared-create")
          ] })),
          y("发言", "填发言员工（须为参与者）与内容，再点话题行的发言", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            v("sharedBot", "发言员工", 120),
            v("sharedText", "发言内容", 200)
          ] })),
          x("shared", (k, w) => p("发言", "act", "shared-send", w)),
          y("后端保险库", "锁定需确认；解锁/条目增删/生成密码在下一卡，完整凭据不在此显示", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            p("查看状态", "load", "vault"),
            p("锁定保险库", "do", "vault-lock")
          ] })),
          g("连接中心", "已连接服务可撤销授权（二次确认）；OAuth/token 连接表单在下一卡", "connections"),
          x("connections", (k, w) => k.connected ? p("撤销连接", "act", "connections-revoke", w) : null),
          /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "剩余项已在下一卡「可操作二」逐项真接（例行新建/白名单/自改批准/ 我的数据删除与下载/保险库条目/连接表单）；E6 本机偏好无后端契约， 仅本机。" }),
          C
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
        b,
        y("新建例行", "名字+时间（自然语言）+要做的事；列表行可改名/看运行记录（先在上一卡刷新例行列表）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("routineName", "例行名字", 140),
          v("routineWhen", "每天早上8点", 140),
          v("routineAction", "要做的事", 200),
          p("新建例行", "fdo", "routine-create")
        ] })),
        y(
          "例行改名/记录",
          "填新名字后点例行行的改名（例行行在上一卡，此处按刷新顺序操作前 8 条）",
          v("routineNewName", "新名字", 140)
        ),
        x("routines", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("改名", "fact", "routines-rename", w),
          p("运行记录", "fact", "routines-runs", w)
        ] })),
        y("验证清单逐条打勾", "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("verRunId", "任务编号", 180),
          p("读取清单", "fdo", "verification-load")
        ] })),
        x("verItems", (k, w) => k.status === "pending" ? p("打勾", "fact", "verItems-check", w) : null),
        y(
          "共享话题交接",
          "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
          v("sharedHandoffTo", "交接给员工", 140)
        ),
        x("shared", (k, w) => p("交接", "fact", "shared-handoff", w)),
        y("技能绑定/解绑/导入", "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("skillEmp", "员工名", 130),
          p("查绑定", "fload", "bindings"),
          v("skillBindId", "技能编号", 130),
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
                var w;
                return u(((w = k.target.files) == null ? void 0 : w[0]) ?? null);
              }
            }
          ),
          p("导入技能", "fdo", "skill-import")
        ] })),
        x("skills", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("绑定", "fact", "skills-bind", w),
          p("解绑", "fact", "skills-unbind", w)
        ] })),
        x("bindings", () => null),
        y("主机命令白名单", "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("刷新列表", "fload", "allowlist"),
          v("allowId", "条目id如git-status", 150),
          v("allowProgram", "程序如git", 110),
          v("allowSubs", "子命令如status,pull", 150),
          v("allowDesc", "说明", 120),
          p("新增条目", "fdo", "allowlist-add"),
          v("allowVersion", "旧版本名", 150),
          p("回滚", "fdo", "allowlist-rollback")
        ] })),
        x("allowlist", (k, w) => p("删除", "fact", "allowlist-delete", w)),
        y("操作台锁", r.lockText || "先刷新ops读锁状态；未设密码不能锁定", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("刷新ops", "fload", "ops"),
          p("锁定操作台", "fdo", "ops-lock"),
          S("opsUnlockPw", "解锁密码", 150),
          p("解锁", "fdo", "ops-unlock")
        ] })),
        y("设锁密码", "改/解除先填当前密码", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          S("opsCurrentPw", "当前锁密码", 150),
          S("opsNewPw", "新锁密码（至少6位）", 150),
          S("opsNewPw2", "再输一次新密码", 150),
          p("设锁/改密码", "fdo", "ops-set-password"),
          p("解除锁密码", "fdo", "ops-clear-password")
        ] })),
        y("预算/控制", "成本真读；预算超限派活被挡", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("budgetEmp", "员工名/ID", 130),
          v("budgetCost", "费用上限", 110),
          p("设置预算", "fdo", "ops-budget"),
          v("opsControlAction", "pause/resume", 120),
          p("执行控制", "fdo", "ops-control")
        ] })),
        y("余额告警设置", "到上限比例时告警，只告警不自动充值", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("balanceProvider", "余额告警供应商", 130),
          v("balanceCap", "花费上限", 100),
          v("balanceRatio", "告警比例%（0-100）", 130),
          p("设置余额告警", "fdo", "ops-balance")
        ] })),
        y("治理认领/工具名单", "认领真读；工具授予/撤销确认后真触发", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("查认领", "fload", "claims"),
          v("govBot", "员工标识", 130),
          v("govTool", "工具名", 130),
          p("查工具名单", "fdo", "gov-tool-list"),
          p("授予工具", "fdo", "gov-tool-grant"),
          p("撤销工具", "fdo", "gov-tool-revoke")
        ] })),
        x("claims", () => null),
        y(
          "自改批准链",
          "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
          p("刷新提案", "fload", "selfmod")
        ),
        x("selfmod", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("详情", "fact", "selfmod-detail", w),
          p("确认副本测试", "fact", "selfmod-test", w),
          p("确认合入", "fact", "selfmod-promote", w),
          p("回滚", "fact", "selfmod-rollback", w)
        ] })),
        r.diffText ? /* @__PURE__ */ i.jsx(
          X1,
          {
            title: r.diffTitle || "自改提案 diff",
            text: r.diffText
          }
        ) : null,
        y("我的数据导出/下载", "ZIP/JSON/会话/账本CSV/记忆均为后端真数据下载", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("下载ZIP", "fdo", "mydata-export-zip"),
          p("下载JSON", "fdo", "mydata-export-json"),
          p("导出会话", "fdo", "chat-export"),
          p("账本CSV", "fdo", "ledger-export"),
          p("导出记忆", "fdo", "memory-export"),
          p("记忆分层", "fload", "memoryInfo"),
          p("记忆决定", "fload", "memoryDecisions")
        ] })),
        y("删除我的数据（两段）", "先预览（不删除），再打字+双确认才真删；建议先导出备份", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("删除预览", "fdo", "mydata-delete-preview"),
          v("mydataDeleteType", "打字：删除我的数据", 170),
          p("删除我的数据", "fdo", "mydata-delete")
        ] })),
        y("备份迁移包", "口令只发后端不留存，导出文件下载到本机", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          S("bundlePass", "迁移包口令"),
          p("导出迁移包", "fdo", "backup-bundle")
        ] })),
        y("后端保险库条目", "解锁确认；新增登录条目密码只发后端、归属空间右侧选择（不选=所有空间都能用）；生成密码一次显示可清除；强度只评分不保存", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Kd, { snap: r.vaultPick }),
          p("解锁保险库", "fdo", "vault-unlock"),
          p("刷新条目", "fload", "vaultEntries"),
          v("vaultLabel", "条目名称", 130),
          v("vaultUser", "用户名", 130),
          S("vaultEntryPw", "条目密码"),
          p("新增条目", "fdo", "vault-entry-add"),
          p("生成强密码", "fdo", "vault-generate"),
          S("vaultStrengthPw", "测强度的密码"),
          p("测强度", "fdo", "vault-strength"),
          p("掩码导出", "fdo", "vault-export-masked")
        ] })),
        r.secretShown ? y(
          "刚生成的密码（一次显示）",
          "用完立即清除；不存本机、不进日志",
          /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx("code", { children: r.secretShown }),
            p("清除显示", "secret-clear", "")
          ] })
        ) : null,
        x("vaultEntries", (k, w) => p("删除", "fact", "vaultEntries-delete", w)),
        y(
          "连接表单",
          "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
          v("connVisibleBots", "可见员工，逗号分隔", 180)
        ),
        x("connections", (k, w) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          p("详情", "fact", "connections-detail", w),
          p("设可见员工", "fact", "connections-visible", w),
          p("OAuth连接", "fact", "connections-oauth", w)
        ] })),
        y("连接 Notion", "凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Kd, { snap: r.connPick }),
          S("notionToken", "Notion 令牌（只写不回显）"),
          p("连Notion", "fdo", "conn-notion")
        ] })),
        y("连接 Slack", "令牌与签名密钥只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          S("slackToken", "Slack 机器人令牌"),
          S("slackSecret", "Slack 签名密钥"),
          p("连 Slack", "fdo", "conn-slack")
        ] })),
        y("连接 WordPress", "应用密码只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("wpSite", "WordPress 站点地址"),
          v("wpUser", "WordPress 用户名"),
          S("wpAppPw", "WordPress 应用密码"),
          p("连 WordPress", "fdo", "conn-wordpress")
        ] })),
        y(
          "工单状态",
          "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
          v("ticketStatus", "in_progress", 130)
        ),
        x("tickets", (k, w) => p("设状态", "fact", "tickets-status", w)),
        y(
          "运行概况真读",
          "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
          p("读取概况", "fload", "overview")
        ),
        y("全局搜索（历史/收藏本机）", "员工/会话/文件/记忆四源真搜索；历史与收藏只存本浏览器", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          v("globalQ", "全局搜索词", 160),
          /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: d, onClick: () => {
            const k = (o.globalQ ?? "").trim();
            k && s({ ...o, globalQ: k }), h("fdo", "global-search");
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
        C
      ] })
    }
  );
}
function X1({ title: e, text: t }) {
  const [n, r] = m.useState(null), [o, s] = m.useState(!1);
  m.useEffect(() => {
    let a = !1;
    return r(null), s(!1), jS().then((c) => {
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
        u.lines.map((d, h) => /* @__PURE__ */ i.jsx("span", { style: l(d.kind), children: (d.kind === "add" ? "+" : d.kind === "del" ? "-" : " ") + d.text }, h))
      ] }, f)) })
    ] }, c)) : /* @__PURE__ */ i.jsx("small", { children: "后端未返回 diff 内容。" }) : /* @__PURE__ */ i.jsx("small", { role: "status", children: "diff 解析中…" })
  ] }) });
}
function Y1({ code: e }) {
  const [t, n] = m.useState(""), [r, o] = m.useState(!1);
  return m.useEffect(() => {
    let s = !1;
    return n(""), o(!1), jS().then((l) => {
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
function q1({ snap: e, bridge: t }) {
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
      /* @__PURE__ */ i.jsx(Y1, { code: n.code }),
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
    n.devices === null ? n.busy === "load" ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取已配对设备…", rows: 2 }) : /* @__PURE__ */ i.jsx(Ae, { text: "已配对设备尚未读取。" }) : n.devices.length ? n.devices.map((o) => /* @__PURE__ */ i.jsxs(q.Fragment, { children: [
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
    ] }, o.id)) : /* @__PURE__ */ i.jsx(Ae, { text: "暂无已配对设备。手机配对后会出现在这里，可随时撤销。" }),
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
function Q1({ snap: e, bridge: t }) {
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
function Z1({ snap: e, bridge: t }) {
  const n = e.prefs, r = (o, s) => /* @__PURE__ */ i.jsx(
    fS,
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
      /* @__PURE__ */ i.jsx(U1, { snap: e, bridge: t }),
      /* @__PURE__ */ i.jsx(G, { t: "版本更新", d: "检查新版本，只检查不自动安装", children: e.live ? /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onOps("check", ""), children: "检查更新" }) : /* @__PURE__ */ i.jsx(J, { t: "未连接" }) }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "plugin" }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "file" })
    ] }) }),
    /* @__PURE__ */ i.jsx(ul, { group: "a", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "b", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "c", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ul, { group: "d", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ug, { group: "e", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(ug, { group: "f", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(W1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(G1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(q1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(Q1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fn, { id: "data", summary: "数据与隐私", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(G, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
      /* @__PURE__ */ i.jsx(G, { t: "清除本机演示数据", d: "清掉本机员工名单与偏好，后端数据不受影响", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("clear-local"), children: "清除" }) })
    ] }) })
  ] });
}
function J1({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-wrap", children: [
    /* @__PURE__ */ i.jsx("nav", { className: "set-nav", children: B1.map(([n, r]) => /* @__PURE__ */ i.jsx(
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
      e.cur === "general" && /* @__PURE__ */ i.jsx(Z1, { snap: e, bridge: t }),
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
function eT(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(J1, { snap: t, bridge: n }));
}
var dg = !1, _r, Jd, ef, Ml, Fl, CS, Al, tf, nf, rf, bS, of, sf, kS, ES;
function lt() {
  if (!dg) {
    dg = !0;
    var e = navigator.userAgent, t = /(?:MSIE.(\d+\.\d+))|(?:(?:Firefox|GranParadiso|Iceweasel).(\d+\.\d+))|(?:Opera(?:.+Version.|.)(\d+\.\d+))|(?:AppleWebKit.(\d+(?:\.\d+)?))|(?:Trident\/\d+\.\d+.*rv:(\d+\.\d+))/.exec(e), n = /(Mac OS X)|(Windows)|(Linux)/.exec(e);
    if (of = /\b(iPhone|iP[ao]d)/.exec(e), sf = /\b(iP[ao]d)/.exec(e), rf = /Android/i.exec(e), kS = /FBAN\/\w+;/i.exec(e), ES = /Mobile/i.exec(e), bS = !!/Win64/.exec(e), t) {
      _r = t[1] ? parseFloat(t[1]) : t[5] ? parseFloat(t[5]) : NaN, _r && document && document.documentMode && (_r = document.documentMode);
      var r = /(?:Trident\/(\d+.\d+))/.exec(e);
      CS = r ? parseFloat(r[1]) + 4 : _r, Jd = t[2] ? parseFloat(t[2]) : NaN, ef = t[3] ? parseFloat(t[3]) : NaN, Ml = t[4] ? parseFloat(t[4]) : NaN, Ml ? (t = /(?:Chrome\/(\d+\.\d+))/.exec(e), Fl = t && t[1] ? parseFloat(t[1]) : NaN) : Fl = NaN;
    } else
      _r = Jd = ef = Fl = Ml = NaN;
    if (n) {
      if (n[1]) {
        var o = /(?:Mac OS X (\d+(?:[._]\d+)?))/.exec(e);
        Al = o ? parseFloat(o[1].replace("_", ".")) : !0;
      } else
        Al = !1;
      tf = !!n[2], nf = !!n[3];
    } else
      Al = tf = nf = !1;
  }
}
var lf = {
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
    return lt() || CS > _r;
  },
  /**
   * Whether the browser is 64-bit IE.  Really, this is kind of weak sauce;  we
   * only need this because Skype can't handle 64-bit IE yet.  We need to remove
   * this when we don't need it -- tracked by #601957.
   */
  ie64: function() {
    return lf.ie() && bS;
  },
  /**
   *  Check if the UA is Firefox.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  firefox: function() {
    return lt() || Jd;
  },
  /**
   *  Check if the UA is Opera.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  opera: function() {
    return lt() || ef;
  },
  /**
   *  Check if the UA is WebKit.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  webkit: function() {
    return lt() || Ml;
  },
  /**
   *  For Push
   *  WILL BE REMOVED VERY SOON. Use UserAgent_DEPRECATED.webkit
   */
  safari: function() {
    return lf.webkit();
  },
  /**
   *  Check if the UA is a Chrome browser.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  chrome: function() {
    return lt() || Fl;
  },
  /**
   *  Check if the user is running Windows.
   *
   *  @return bool `true' if the user's OS is Windows.
   */
  windows: function() {
    return lt() || tf;
  },
  /**
   *  Check if the user is running Mac OS X.
   *
   *  @return float|bool   Returns a float if a version number is detected,
   *                       otherwise true/false.
   */
  osx: function() {
    return lt() || Al;
  },
  /**
   * Check if the user is running Linux.
   *
   * @return bool `true' if the user's OS is some flavor of Linux.
   */
  linux: function() {
    return lt() || nf;
  },
  /**
   * Check if the user is running on an iPhone or iPod platform.
   *
   * @return bool `true' if the user is running some flavor of the
   *    iPhone OS.
   */
  iphone: function() {
    return lt() || of;
  },
  mobile: function() {
    return lt() || of || sf || rf || ES;
  },
  nativeApp: function() {
    return lt() || kS;
  },
  android: function() {
    return lt() || rf;
  },
  ipad: function() {
    return lt() || sf;
  }
}, eP = lf, tP = !!(typeof window < "u" && window.document && window.document.createElement), nP = {
  canUseDOM: tP
}, rP = nP, RS = rP, NS;
RS.canUseDOM && (NS = document.implementation && document.implementation.hasFeature && // always returns true in newer browsers as per the standard.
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
function oP(e, t) {
  if (!RS.canUseDOM || t && !("addEventListener" in document))
    return !1;
  var n = "on" + e, r = n in document;
  if (!r) {
    var o = document.createElement("div");
    o.setAttribute(n, "return;"), r = typeof o[n] == "function";
  }
  return !r && NS && e === "wheel" && (r = document.implementation.hasFeature("Events.wheel", "3.0")), r;
}
var iP = oP, sP = eP, lP = iP, fg = 10, pg = 40, hg = 800;
function PS(e) {
  var t = 0, n = 0, r = 0, o = 0;
  return "detail" in e && (n = e.detail), "wheelDelta" in e && (n = -e.wheelDelta / 120), "wheelDeltaY" in e && (n = -e.wheelDeltaY / 120), "wheelDeltaX" in e && (t = -e.wheelDeltaX / 120), "axis" in e && e.axis === e.HORIZONTAL_AXIS && (t = n, n = 0), r = t * fg, o = n * fg, "deltaY" in e && (o = e.deltaY), "deltaX" in e && (r = e.deltaX), (r || o) && e.deltaMode && (e.deltaMode == 1 ? (r *= pg, o *= pg) : (r *= hg, o *= hg)), r && !t && (t = r < 1 ? -1 : 1), o && !n && (n = o < 1 ? -1 : 1), {
    spinX: t,
    spinY: n,
    pixelX: r,
    pixelY: o
  };
}
PS.getEventType = function() {
  return sP.firefox() ? "DOMMouseScroll" : lP("wheel") ? "wheel" : "mousewheel";
};
var aP = PS, cP = aP;
const uP = /* @__PURE__ */ Gg(cP);
function hs(e) {
  "@babel/helpers - typeof";
  return hs = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, hs(e);
}
function dP(e, t) {
  if (hs(e) != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (hs(r) != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function fP(e) {
  var t = dP(e, "string");
  return hs(t) == "symbol" ? t : t + "";
}
function pP(e, t, n) {
  return (t = fP(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function mg(e, t) {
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
    t % 2 ? mg(Object(n), !0).forEach(function(r) {
      pP(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : mg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function hP(e, t, n, r, o, s = 0) {
  const { width: l, height: a } = Yo(e, t, s), c = Math.min(l, n), u = Math.min(a, r);
  return c > u * o ? {
    width: u * o,
    height: u
  } : {
    width: c,
    height: c / o
  };
}
function mP(e) {
  return e.width > e.height ? e.width / e.naturalWidth : e.height / e.naturalHeight;
}
function ji(e, t, n, r, o = 0) {
  const { width: s, height: l } = Yo(t.width, t.height, o);
  return {
    x: gg(e.x, s, n.width, r),
    y: gg(e.y, l, n.height, r)
  };
}
function gg(e, t, n, r) {
  const o = Math.abs(t * r / 2 - n / 2);
  return sc(e, -o, o);
}
function vg(e, t) {
  return Math.sqrt(Math.pow(e.y - t.y, 2) + Math.pow(e.x - t.x, 2));
}
function yg(e, t) {
  return Math.atan2(t.y - e.y, t.x - e.x) * 180 / Math.PI;
}
function gP(e, t, n, r, o, s = 0, l = !0) {
  const a = l ? vP : yP, c = Yo(t.width, t.height, s), u = Yo(t.naturalWidth, t.naturalHeight, s), f = {
    x: a(100, ((c.width - n.width / o) / 2 - e.x / o) / c.width * 100),
    y: a(100, ((c.height - n.height / o) / 2 - e.y / o) / c.height * 100),
    width: a(100, n.width / c.width * 100 / o),
    height: a(100, n.height / c.height * 100 / o)
  }, d = Math.round(a(u.width, f.width * u.width / 100)), h = Math.round(a(u.height, f.height * u.height / 100)), p = u.width >= u.height * r ? {
    width: Math.round(h * r),
    height: h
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
function vP(e, t) {
  return Math.min(e, Math.max(0, t));
}
function yP(e, t) {
  return t;
}
function xP(e, t, n, r, o, s) {
  const l = Yo(t.width, t.height, n), a = sc(r.width / l.width * (100 / e.width), o, s);
  return {
    crop: {
      x: a * l.width / 2 - r.width / 2 - l.width * a * (e.x / 100),
      y: a * l.height / 2 - r.height / 2 - l.height * a * (e.y / 100)
    },
    zoom: a
  };
}
function wP(e, t, n) {
  const r = mP(t);
  return n.height > n.width ? n.height / (e.height * r) : n.width / (e.width * r);
}
function SP(e, t, n = 0, r, o, s) {
  const l = Yo(t.naturalWidth, t.naturalHeight, n), a = sc(wP(e, t, r), o, s), c = r.height > r.width ? r.height / e.height : r.width / e.width;
  return {
    crop: {
      x: ((l.width - e.width) / 2 - e.x) * c,
      y: ((l.height - e.height) / 2 - e.y) * c
    },
    zoom: a
  };
}
function xg(e, t) {
  return {
    x: (t.x + e.x) / 2,
    y: (t.y + e.y) / 2
  };
}
function jP(e) {
  return e * Math.PI / 180;
}
function Yo(e, t, n) {
  const r = jP(n);
  return {
    width: Math.abs(Math.cos(r) * e) + Math.abs(Math.sin(r) * t),
    height: Math.abs(Math.sin(r) * e) + Math.abs(Math.cos(r) * t)
  };
}
function sc(e, t, n) {
  return Math.min(Math.max(e, t), n);
}
function dl(...e) {
  return e.filter((t) => typeof t == "string" && t.length > 0).join(" ").trim();
}
var CP = `.reactEasyCrop_Container {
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
const bP = 250, kP = 1, EP = 3, RP = 1;
var lc = class Vt extends m.Component {
  constructor(...t) {
    super(...t), this.cropperRef = m.createRef(), this.imageRef = m.createRef(), this.videoRef = m.createRef(), this.containerPosition = {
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
        const { crop: r, zoom: o } = xP(this.props.initialCroppedAreaPercentages, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      } else if (this.props.initialCroppedAreaPixels) {
        const { crop: r, zoom: o } = SP(this.props.initialCroppedAreaPixels, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      }
    }, this.computeSizes = ({ isResizeTriggered: n = !1 } = {}) => {
      const r = this.imageRef.current || this.videoRef.current;
      if (r && this.containerRef) {
        var o, s, l, a, c, u;
        this.containerRect = this.containerRef.getBoundingClientRect(), this.saveContainerPosition();
        const d = this.containerRect.width / this.containerRect.height, h = ((o = this.imageRef.current) === null || o === void 0 ? void 0 : o.naturalWidth) || ((s = this.videoRef.current) === null || s === void 0 ? void 0 : s.videoWidth) || 0, p = ((l = this.imageRef.current) === null || l === void 0 ? void 0 : l.naturalHeight) || ((a = this.videoRef.current) === null || a === void 0 ? void 0 : a.videoHeight) || 0, v = r.offsetWidth < h || r.offsetHeight < p, S = h / p;
        let j;
        if (v) {
          var f;
          switch ((f = this.state.mediaObjectFit) !== null && f !== void 0 ? f : this.getObjectFit()) {
            default:
            case "contain":
              j = d > S ? {
                width: this.containerRect.height * S,
                height: this.containerRect.height
              } : {
                width: this.containerRect.width,
                height: this.containerRect.width / S
              };
              break;
            case "horizontal-cover":
              j = {
                width: this.containerRect.width,
                height: this.containerRect.width / S
              };
              break;
            case "vertical-cover":
              j = {
                width: this.containerRect.height * S,
                height: this.containerRect.height
              };
              break;
          }
        } else j = {
          width: r.offsetWidth,
          height: r.offsetHeight
        };
        this.mediaSize = Le(Le({}, j), {}, {
          naturalWidth: h,
          naturalHeight: p
        }), this.props.setMediaSize && this.props.setMediaSize(this.mediaSize);
        const g = this.props.cropSize ? this.props.cropSize : hP(this.mediaSize.width, this.mediaSize.height, this.containerRect.width, this.containerRect.height, this.props.aspect, this.props.rotation);
        return (((c = this.state.cropSize) === null || c === void 0 ? void 0 : c.height) !== g.height || ((u = this.state.cropSize) === null || u === void 0 ? void 0 : u.width) !== g.width) && this.props.onCropSizeChange && this.props.onCropSizeChange(g), this.setState({ cropSize: g }, () => this.recomputeCropPosition({ isResizeTriggered: n })), this.props.setCropSize && this.props.setCropSize(g), g;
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
      const r = Vt.getMousePoint(n), { pixelY: o } = uP(n), s = this.props.zoom - o * this.props.zoomSpeed / 200;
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
      const s = sc(n, this.props.minZoom, this.props.maxZoom);
      if (o) {
        const l = this.getPointOnContainer(r, this.containerPosition), a = this.getPointOnMedia(l), c = {
          x: a.x * s - l.x,
          y: a.y * s - l.y
        }, u = this.props.restrictPosition ? ji(c, this.mediaSize, this.state.cropSize, s, this.props.rotation) : c;
        this.props.onCropChange(u);
      }
      this.props.onZoomChange(s);
    }, this.getCropData = () => this.state.cropSize ? gP(this.props.restrictPosition ? ji(this.props.crop, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : this.props.crop, this.mediaSize, this.state.cropSize, this.getAspect(), this.props.zoom, this.props.rotation, this.props.restrictPosition) : null, this.emitCropData = () => {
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
      }, bP));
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
    !this.currentDoc || !this.currentWindow || (this.containerRef && (this.containerRef.ownerDocument && (this.currentDoc = this.containerRef.ownerDocument), this.currentDoc.defaultView && (this.currentWindow = this.currentDoc.defaultView), this.initResizeObserver(), typeof window.ResizeObserver > "u" && this.currentWindow.addEventListener("resize", this.onWindowResize), this.props.zoomWithScroll && this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }), this.containerRef.addEventListener("gesturestart", this.onGestureStart)), this.currentDoc.addEventListener("scroll", this.onScroll), this.props.disableAutomaticStylesInjection || (this.styleRef = this.currentDoc.createElement("style"), this.styleRef.setAttribute("type", "text/css"), this.props.nonce && this.styleRef.setAttribute("nonce", this.props.nonce), this.styleRef.innerHTML = CP, this.currentDoc.head.appendChild(this.styleRef)), this.imageRef.current && this.imageRef.current.complete && this.onMediaLoad(), this.props.setImageRef && this.props.setImageRef(this.imageRef), this.props.setVideoRef && this.props.setVideoRef(this.videoRef), this.props.setCropperRef && this.props.setCropperRef(this.cropperRef));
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
    this.lastPinchDistance = vg(n, r), this.lastPinchRotation = yg(n, r), this.onDragStart(xg(n, r), "touch");
  }
  onPinchMove(t) {
    if (!this.currentDoc || !this.currentWindow) return;
    const n = Vt.getTouchPoint(t.touches[0]), r = Vt.getTouchPoint(t.touches[1]), o = xg(n, r);
    this.onDrag(o), this.rafPinchTimeout && this.currentWindow.cancelAnimationFrame(this.rafPinchTimeout), this.rafPinchTimeout = this.currentWindow.requestAnimationFrame(() => {
      const s = vg(n, r), l = this.props.zoom * (s / this.lastPinchDistance);
      this.setNewZoom(l, o, { shouldUpdatePosition: !1 }), this.lastPinchDistance = s;
      const a = yg(n, r), c = this.props.rotation + (a - this.lastPinchRotation);
      this.props.onRotationChange && this.props.onRotationChange(c), this.lastPinchRotation = a;
    });
  }
  render() {
    var t;
    const { image: n, video: r, mediaProps: o, cropperProps: s, transform: l, crop: { x: a, y: c }, rotation: u, zoom: f, cropShape: d, showGrid: h, roundCropAreaPixels: p, style: { containerStyle: v, cropAreaStyle: S, mediaStyle: j }, classes: { containerClassName: g, cropAreaClassName: y, mediaClassName: x } } = this.props, C = (t = this.state.mediaObjectFit) !== null && t !== void 0 ? t : this.getObjectFit();
    return /* @__PURE__ */ m.createElement("div", {
      onMouseDown: this.onMouseDown,
      onTouchStart: this.onTouchStart,
      ref: (b) => this.containerRef = b,
      "data-testid": "container",
      style: v,
      className: dl("reactEasyCrop_Container", g)
    }, n ? /* @__PURE__ */ m.createElement("img", Le(Le({
      alt: "",
      className: dl("reactEasyCrop_Image", C === "contain" && "reactEasyCrop_Contain", C === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", C === "vertical-cover" && "reactEasyCrop_Cover_Vertical", x)
    }, o), {}, {
      src: n,
      ref: this.imageRef,
      style: Le(Le({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${f})` }),
      onLoad: this.onMediaLoad
    })) : r && /* @__PURE__ */ m.createElement("video", Le(Le({
      autoPlay: !0,
      playsInline: !0,
      loop: !0,
      muted: !0,
      className: dl("reactEasyCrop_Video", C === "contain" && "reactEasyCrop_Contain", C === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", C === "vertical-cover" && "reactEasyCrop_Cover_Vertical", x)
    }, o), {}, {
      ref: this.videoRef,
      onLoadedMetadata: this.onMediaLoad,
      style: Le(Le({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${f})` }),
      controls: !1
    }), (Array.isArray(r) ? r : [{ src: r }]).map((b) => /* @__PURE__ */ m.createElement("source", Le({ key: b.src }, b)))), this.state.cropSize && /* @__PURE__ */ m.createElement("div", Le({
      ref: this.cropperRef,
      style: Le(Le({}, S), {}, {
        width: p ? Math.round(this.state.cropSize.width) : this.state.cropSize.width,
        height: p ? Math.round(this.state.cropSize.height) : this.state.cropSize.height
      }),
      tabIndex: 0,
      onKeyDown: this.onKeyDown,
      onKeyUp: this.onKeyUp,
      "data-testid": "cropper",
      className: dl("reactEasyCrop_CropArea", d === "round" && "reactEasyCrop_CropAreaRound", h && "reactEasyCrop_CropAreaGrid", y)
    }, s)));
  }
};
lc.defaultProps = {
  zoom: 1,
  rotation: 0,
  aspect: 4 / 3,
  maxZoom: EP,
  minZoom: kP,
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
  keyboardStep: RP
};
lc.getMousePoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
lc.getTouchPoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
var NP = lc;
function PP(e) {
  const t = Math.round(Math.min(e.width, e.height));
  return Math.max(64, Math.min(512, t || 512));
}
const _P = 20 * 1024 * 1024, IP = ["image/png", "image/jpeg", "image/webp"];
async function _S(e, t, n) {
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
async function DP(e, t) {
  const n = PP(t), r = await _S(e, t, n), o = await new Promise((l) => r.toBlob(l, "image/webp", 0.85));
  if (o && o.type === "image/webp")
    return new File([o], "avatar.webp", { type: "image/webp" });
  const s = await new Promise((l) => r.toBlob(l, "image/jpeg", 0.88));
  if (!s) throw new Error("图片压缩失败，换一张试试");
  return new File([s], "avatar.jpg", { type: "image/jpeg" });
}
function TP({ file: e, onCancel: t, onConfirm: n }) {
  const [r, o] = m.useState(""), [s, l] = m.useState({ x: 0, y: 0 }), [a, c] = m.useState(1), [u, f] = m.useState(null), [d, h] = m.useState(""), [p, v] = m.useState(""), [S, j] = m.useState(!1), g = m.useRef(!0);
  m.useEffect(() => {
    g.current = !0;
    const x = URL.createObjectURL(e);
    return o(x), () => {
      g.current = !1, URL.revokeObjectURL(x);
    };
  }, [e]), m.useEffect(() => {
    if (!r || !u) return;
    let x = !1;
    return _S(r, u, 128).then((C) => {
      !x && g.current && h(C.toDataURL("image/webp", 0.8));
    }).catch(() => {
    }), () => {
      x = !0;
    };
  }, [r, u]);
  async function y() {
    if (!(S || !r || !u)) {
      j(!0), v("");
      try {
        const x = await DP(r, u);
        await n(x);
      } catch (x) {
        g.current && (v(String((x == null ? void 0 : x.message) ?? x)), j(!1));
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor", role: "group", "aria-label": "编辑头像图片", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor-head", children: [
      /* @__PURE__ */ i.jsx("b", { children: "裁剪头像" }),
      /* @__PURE__ */ i.jsx("span", { children: "拖动平移，滚轮或滑杆缩放，圆形内就是最终头像" })
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "jc-avatar-stage", children: r ? /* @__PURE__ */ i.jsx(
      NP,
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
        onCropComplete: (x, C) => f(C),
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
            onChange: (x) => c(Number(x.target.value))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: S,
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
          disabled: S,
          onClick: t,
          children: "取消"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          disabled: S || !u,
          onClick: y,
          children: S ? "上传中…" : "使用这张头像"
        }
      )
    ] })
  ] });
}
const MP = "付款 / 购买 / 合同 / 支出 / API Key 是保留边界，始终需 Hughes 确认，不在「全部开放」范围内，不得擅自放宽";
function FP(e, t) {
  const n = "保留边界：" + MP + "。敏感类：对外发送 / 发布始终先经你批准。" + (t ? "权限与审批保存到真实后端。" : "演示模式只保存选择，不真实放行。");
  return (e || "").indexOf("全部开放") === 0 ? "已选全部开放：保留边界与敏感类以外的动作不再逐项等你审批，直接执行。" + n : "审批规则决定动作执行前要不要等你批准；权限方案决定它能做什么，两者分开设置。" + n;
}
function AP(e) {
  return /全部开放/.test(e) ? "全部开放（当前环境实际支持的权限；保留边界仍需确认）" : /只读/.test(e) ? "安全默认（只读与拟稿优先）" : "可执行本地工具，重要动作先批准";
}
function OP(e) {
  return e = e || "", e.indexOf("全部开放") === 0 ? "全部开放" : e.indexOf("全部动作") === 0 ? "全部动作先批" : e.indexOf("重要动作") === 0 ? "重要动作先批" : "保留边界始终确认";
}
function LP(e) {
  const t = String(e || "").match(/已关闭：([^）)]+)/);
  return t ? t[1].split(/[、,，]/).map((n) => n.trim()).filter(Boolean) : [];
}
function zP(e) {
  return e.length ? "全部可用（已关闭：" + e.join("、") + "）" : "全部可用";
}
function Ol(e) {
  return !!e && typeof e == "object" && !Array.isArray(e);
}
function Er(e, t = "") {
  return typeof e == "string" && e ? e : t;
}
function Ci(e) {
  return Array.isArray(e) ? e.filter((t) => typeof t == "string") : [];
}
function IS(e) {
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
  }, n = Ol(e.advancedConfig) ? e.advancedConfig : null;
  if (!n) return t;
  const r = (u, f) => ({ ...u, ...Ol(f) ? f : {} }), o = r(t.identity, n.identity);
  o.position = Er(o.position), o.collaboration_role = ["chief", "lead"].includes(o.collaboration_role) ? o.collaboration_role : o.is_chief ? "chief" : "member", o.is_chief = o.collaboration_role === "chief";
  const s = r(t.security, n.security);
  s.reserved_boundary = Ci(s.reserved_boundary).length ? Ci(s.reserved_boundary) : t.security.reserved_boundary, s.permission_profile = Er(s.permission_profile, t.security.permission_profile), s.approval_policy = Er(s.approval_policy, t.security.approval_policy);
  const l = r(t.collaboration, n.collaboration);
  l.mode = Er(l.mode, t.collaboration.mode), l.scope = Er(l.scope, t.collaboration.scope), l.peer_agent_ids = Ci(l.peer_agent_ids);
  const a = r(t.budget, n.budget);
  a.soft_limit_usd = Number.isFinite(a.soft_limit_usd) ? a.soft_limit_usd : null, a.warn_at_ratio = Number.isFinite(a.warn_at_ratio) ? a.warn_at_ratio : t.budget.warn_at_ratio, a.monthly_token_limit = Number.isFinite(a.monthly_token_limit) ? a.monthly_token_limit : null, a.model_resource_note = Er(a.model_resource_note);
  const c = Ol(n.skills_tools) ? n.skills_tools : {};
  return {
    version: 1,
    identity: o,
    model_memory: {
      provider_id: Er((n.model_memory || {}).provider_id),
      memory: r(t.model_memory.memory, (n.model_memory || {}).memory)
    },
    skills_tools: {
      disabled_skills: Ci(c.disabled_skills),
      disabled_apps: Ci(c.disabled_apps),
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
function $P({ bridge: e, data: t, onEdit: n }) {
  const [r, o] = m.useState(null), [s, l] = m.useState(""), [a, c] = m.useState(""), [u, f] = m.useState(!1);
  m.useEffect(() => {
    if (!e.live) return;
    let O = !0;
    return e.loadSections().then((D) => {
      O && o(D);
    }).catch((D) => {
      O && l(String((D == null ? void 0 : D.message) ?? D));
    }), () => {
      O = !1;
    };
  }, [t.id]);
  const d = IS(t), h = d.identity.collaboration_role === "chief", p = h ? "总负责人" : d.identity.collaboration_role === "lead" ? "空间主管" : "成员", v = d.model_memory.memory, S = (O) => O ? "开" : "关", j = "私有 " + S(v.private !== !1) + " · 部门共享 " + S(v.department_shared) + " · 空间知识 " + S(v.space_knowledge) + " · 空间共享知识 " + S(v.company_knowledge), g = d.skills_tools.disabled_skills || [], y = d.skills_tools.tool_categories || {}, x = [
    ["browser", "浏览器"],
    ["computer", "电脑"],
    ["terminal", "终端"],
    ["files", "文件"],
    ["mcp", "扩展"],
    ["plugins", "插件"]
  ].map(([O, D]) => D + (O === "terminal" ? "(后端开关控制)" : "") + " " + S(y[O])).join(" · "), C = {
    inherit_global: "继承全局默认",
    readonly: "只读与拟稿",
    all_open: "全部开放(保留边界审批不变)",
    custom: "自定义"
  }[d.security.permission_profile] || d.security.permission_profile, b = {
    ask_risky: "重要动作先经你批准",
    ask_all: "全部动作先经你批准",
    auto_all: "全部开放(保留边界仍需确认)"
  }[d.security.approval_policy] || d.security.approval_policy, E = {
    payment: "付款",
    purchase: "购买",
    contract: "合同",
    spending: "支出",
    credential: "API Key"
  }, k = (d.security.reserved_boundary || []).map((O) => E[O] || O).join(" / ") || "付款 / 购买 / 合同 / 支出 / API Key", w = d.collaboration, M = (w.peer_agent_ids || []).map((O) => {
    const D = e.peers.find((A) => A.id === O);
    return D ? D.name : "已不在当前名单:" + String(O).slice(0, 13) + "…";
  }).join("、"), N = w.mode === "none" ? "不协作" : w.mode === "selected" ? "只与指定员工协作" + (M ? ":" + M : "(未指定)") : "同空间员工可协作", T = w.notifications || {}, z = [
    ["completed", "任务完成"],
    ["blocked", "受阻"],
    ["approval", "待审批"],
    ["budget", "预算提醒"]
  ].map(([O, D]) => D + " " + S(T[O])).join(" · "), P = d.budget, R = P.soft_limit_usd != null ? "软上限 $" + P.soft_limit_usd + " · " + Math.round((P.warn_at_ratio || 0.8) * 100) + "% 提醒" : "未设软上限", _ = t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述";
  async function L(O) {
    if (!u) {
      f(!0);
      try {
        const D = await O();
        o((A) => A && { ...A, curated: D, curatedError: "" }), c("");
      } catch (D) {
        o((A) => A && { ...A, curatedError: String((D == null ? void 0 : D.message) ?? D) });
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
      /* @__PURE__ */ i.jsx(ue, { k: "岗位", v: h ? "JARVIS" : t.role || "未设置" }),
      /* @__PURE__ */ i.jsx(ue, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ i.jsx(ue, { k: "归属空间", v: h ? "全部空间" : t.spaceLabel }),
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
      /* @__PURE__ */ i.jsx(ue, { k: "Skills", v: g.length ? "已关闭:" + g.join("、") : "全部可用" }),
      /* @__PURE__ */ i.jsx(ue, { k: "连接应用", v: (d.skills_tools.disabled_apps || []).length ? "已关闭:" + (d.skills_tools.disabled_apps || []).join("、") : "全部默认可用" }),
      /* @__PURE__ */ i.jsx(ue, { k: "插件 / 扩展", v: "插件 " + S(d.skills_tools.plugins_enabled) + " · 扩展 " + S(d.skills_tools.mcp_enabled) }),
      /* @__PURE__ */ i.jsx(ue, { k: "工具", v: x })
    ] }),
    /* @__PURE__ */ i.jsxs(Rr, { n: 4, title: "4 安全与审批", children: [
      /* @__PURE__ */ i.jsx(ue, { k: "权限", v: (r == null ? void 0 : r.permissionLabel) || C }),
      /* @__PURE__ */ i.jsx(ue, { k: "审批", v: (r == null ? void 0 : r.approvalLabel) || b }),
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
    /* @__PURE__ */ i.jsx(Rr, { n: 7, title: "7 记忆精选", children: e.live ? !r && !s ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取…", rows: 2 }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
      ] }, O)) : r && !r.curatedError && /* @__PURE__ */ i.jsx(Ae, { text: "暂无精选记忆。" }),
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
function VP(e) {
  const t = IS(e);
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
    disabledSkills: LP(e.skills),
    permProfile: r,
    approval: n,
    collaborators: [...e.collaborators],
    collabScope: t.collaboration.mode || "same_space",
    monthlyToken: t.budget.monthly_token_limit == null ? "" : String(t.budget.monthly_token_limit),
    notifyEvents: e.notifyEvents.length ? [...e.notifyEvents] : ["completed", "blocked", "awaiting_approval", "budget_alert"],
    budgetAlert: e.budgetAlertUSD == null ? "" : String(e.budgetAlertUSD)
  };
}
function BP(e, t) {
  const n = Ol(e.advancedConfig) ? e.advancedConfig : {}, r = /全部开放/.test(t.permProfile) ? "all_open" : /只读/.test(t.permProfile) ? "readonly" : /开发|运营/.test(t.permProfile) ? "custom" : "inherit_global", o = /全部动作/.test(t.approval) ? "ask_all" : /全部开放/.test(t.approval) ? "auto_all" : "ask_risky", s = t.monthlyToken !== "" ? Number(t.monthlyToken) : null, l = (c) => t.notifyEvents.includes(c);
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
    skills: zP(t.disabledSkills),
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
    toolPerm: AP(t.permProfile),
    permProfile: t.permProfile,
    approval: t.approval,
    perm: t.approval,
    avatar_id: t.avatarId || null,
    custom_avatar: t.customAvatar || null
  };
}
function HP({ bridge: e, data: t, onSaved: n, onCancel: r }) {
  const [o, s] = m.useState(() => VP(t)), [l, a] = m.useState(""), [c, u] = m.useState(!1), [f, d] = m.useState(null), [h, p] = m.useState(-1), v = (w) => s((M) => ({ ...M, ...w })), S = (w, M) => w.includes(M) ? w.filter((N) => N !== M) : [...w, M];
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
        const w = await e.onSave(BP(t, o));
        n(w);
      } catch (w) {
        a(String((w == null ? void 0 : w.message) ?? w)), u(!1);
      }
    }
  }
  const g = "模型：" + (o.model === "inherit" ? "继承全局默认" : o.model) + " · 权限：" + o.permProfile + " · 审批：" + OP(o.approval), y = (w, M, N) => /* @__PURE__ */ i.jsxs(
    "details",
    {
      className: "adv-sub",
      open: h === w,
      onToggle: (T) => {
        T.target.open && p(w);
      },
      children: [
        /* @__PURE__ */ i.jsx("summary", { children: M }),
        N
      ]
    }
  ), [x, C] = m.useState(""), b = (w, M) => {
    const N = !!M && w === M && w !== "继承全局默认";
    return /* @__PURE__ */ i.jsx("option", { value: w, disabled: N, children: w }, w);
  }, E = (w, M, N, T) => /* @__PURE__ */ i.jsx(ee, { id: w, value: M, onValueChange: (z) => N(z), searchable: !0, "aria-label": "模型", children: e.modelGroups.map((z) => z.label ? /* @__PURE__ */ i.jsx("optgroup", { label: z.label, children: z.options.map((P) => b(P, T)) }, z.label) : z.options.map((P) => b(P, T))) }), k = (w) => {
    w !== "继承全局默认" && o.backupModel === w ? (v({ model: w, backupModel: "继承全局默认" }), C("备用模型不能与主模型相同，已改回继承全局默认。")) : (v({ model: w }), C(""));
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
          onChange: (w) => v({ name: w.target.value })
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
          onChange: (w) => v({ desc: w.target.value })
        }
      )
    ] }),
    /* @__PURE__ */ i.jsx("label", { children: "吉祥物头像" }),
    /* @__PURE__ */ i.jsx("div", { className: "avgrid", id: "avGrid", role: "radiogroup", "aria-label": "吉祥物家族", children: e.avatars.map((w) => /* @__PURE__ */ i.jsxs(
      "button",
      {
        type: "button",
        role: "radio",
        "aria-checked": o.avatarId === w.id,
        className: "avopt" + (o.avatarId === w.id ? " sel" : ""),
        "aria-label": w.name,
        onClick: () => v({ avatarId: w.id, customAvatar: null }),
        children: [
          /* @__PURE__ */ i.jsx("img", { loading: "lazy", decoding: "async", src: w.src, alt: w.name }),
          /* @__PURE__ */ i.jsx("span", { children: w.name })
        ]
      },
      w.id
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
            onChange: (w) => {
              const M = w.target.files && w.target.files[0];
              if (w.target.value = "", !!M) {
                if (!IP.includes(M.type)) {
                  a("头像只支持 PNG / JPG / WebP 图片");
                  return;
                }
                if (M.size > _P) {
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
        a(""), e.onDeleteAvatar().then(() => v({
          customAvatar: null,
          avatarId: e.avatars[0] ? e.avatars[0].id : null
        })).catch((w) => a(String((w == null ? void 0 : w.message) ?? w)));
      }, children: "删除自定义头像" }) : null,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "avshuffle",
          onClick: () => {
            const w = e.avatars[Math.floor(Math.random() * e.avatars.length)];
            w && v({ avatarId: w.id, customAvatar: null });
          },
          children: "随机一款"
        }
      )
    ] }),
    f && e.onUploadAvatar ? /* @__PURE__ */ i.jsx(
      TP,
      {
        file: f,
        onCancel: () => d(null),
        onConfirm: async (w) => {
          const M = await e.onUploadAvatar(w);
          v({ customAvatar: M, avatarId: null }), d(null);
        }
      }
    ) : null,
    /* @__PURE__ */ i.jsxs("details", { className: "adv", children: [
      /* @__PURE__ */ i.jsxs("summary", { children: [
        "高级设置",
        /* @__PURE__ */ i.jsx("span", { className: "adv-summary", id: "advSummary", children: g })
      ] }),
      y(0, "身份组织", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "职位",
          /* @__PURE__ */ i.jsx("input", { id: "fRole", value: o.role, onChange: (w) => v({ role: w.target.value }) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "所属空间",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fCompany",
              value: o.companyId,
              onValueChange: (w) => v({ companyId: w }),
              searchable: !0,
              "aria-label": "所属空间",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "暂不入职" }),
                e.companies.map((w) => /* @__PURE__ */ i.jsx("option", { value: w.id, children: w.name }, w.id)),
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
            onChange: (w) => v({ companyNewName: w.target.value })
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
                onChange: (w) => v({ dept: w.target.value })
              }
            )
          ] }),
          /* @__PURE__ */ i.jsx("datalist", { id: "deptList", children: e.deptOptions.map((w) => /* @__PURE__ */ i.jsx("option", { value: w }, w)) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "汇报对象",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fBoss",
              value: o.parentAgentId,
              onValueChange: (w) => v({ parentAgentId: w }),
              searchable: !0,
              "aria-label": "汇报对象",
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "直接向 Hughes 汇报" }),
                e.bosses.map((w) => /* @__PURE__ */ i.jsx("option", { value: w.id, children: w.name }, w.id))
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
      y(1, "模型与记忆", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "主模型",
          E("fModel", o.model, k)
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "备用模型",
          E(
            "fBackup",
            o.backupModel,
            (w) => {
              v({ backupModel: w }), C("");
            },
            o.model
          )
        ] }),
        x && /* @__PURE__ */ i.jsx("div", { className: "mh-note", role: "status", children: x }),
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
              onValueChange: (w) => v({ memoryScope: w }),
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
      y(2, "技能与应用", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("label", { children: "技能" }),
        /* @__PURE__ */ i.jsx("div", { className: "field-hint", style: { fontSize: "var(--fs-14)", color: "var(--ink)" }, children: "全部技能默认可用。" }),
        /* @__PURE__ */ i.jsxs("details", { className: "adv", style: { marginTop: "var(--spx-6)" }, children: [
          /* @__PURE__ */ i.jsx("summary", { children: "关闭个别技能（可选）" }),
          /* @__PURE__ */ i.jsx("div", { className: "skill-chips", children: e.allSkills.map((w) => /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              "aria-pressed": o.disabledSkills.includes(w) ? "false" : "true",
              onClick: () => v({ disabledSkills: S(o.disabledSkills, w) }),
              children: w
            },
            w
          )) })
        ] })
      ] })),
      y(3, "安全与审批", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "权限（它能做什么）",
          /* @__PURE__ */ i.jsx(
            ee,
            {
              id: "fPermProfile",
              value: o.permProfile,
              onValueChange: (w) => v({ permProfile: w }),
              "aria-label": "权限档位",
              children: [
                "安全默认",
                "只读与拟稿",
                "开发工程师",
                "运营执行",
                "全部开放（权限范围；保留边界审批不变）"
              ].map((w) => /* @__PURE__ */ i.jsx("option", { value: w, children: w }, w))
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
              onValueChange: (w) => v({ approval: w }),
              "aria-label": "审批档位",
              children: e.approvalOptions.map((w) => /* @__PURE__ */ i.jsx("option", { value: w, children: w }, w))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", id: "approvalHint", children: FP(o.approval, e.live) })
      ] })),
      y(4, "协作与通知", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("label", { children: "协作名单" }),
        /* @__PURE__ */ i.jsx("div", { className: "skill-chips", id: "fCollab", children: e.peers.filter((w) => w.id !== t.id).length ? e.peers.filter((w) => w.id !== t.id).map((w) => /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.collaborators.includes(w.id) ? "true" : "false",
            onClick: () => v({ collaborators: S(o.collaborators, w.id) }),
            children: w.name
          },
          w.id
        )) : /* @__PURE__ */ i.jsx("span", { className: "field-hint", children: "还没有其他员工，创建同事后可在这里勾选。" }) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "协作范围（只同空间，禁跨空间）",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fCollabScope",
              value: o.collabScope,
              onValueChange: (w) => v({ collabScope: w }),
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
      y(5, "预算与限制", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
              onChange: (w) => v({ monthlyToken: w.target.value })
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
        ].map(([w, M]) => /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.notifyEvents.includes(w) ? "true" : "false",
            onClick: () => v({ notifyEvents: S(o.notifyEvents, w) }),
            children: M
          },
          w
        )) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "预算提醒（每月，只提醒不暂停）",
          /* @__PURE__ */ i.jsxs(
            ee,
            {
              id: "fBudgetAlert",
              value: o.budgetAlert,
              onValueChange: (w) => v({ budgetAlert: w }),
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
function UP({ bridge: e, initialMode: t }) {
  const [n, r] = m.useState(e.data), [o, s] = m.useState(t);
  return o === "edit" ? /* @__PURE__ */ i.jsx(
    HP,
    {
      bridge: e,
      data: n,
      onSaved: (l) => {
        r(l), s("view");
      },
      onCancel: () => s("view")
    }
  ) : /* @__PURE__ */ i.jsx($P, { bridge: e, data: n, onEdit: () => s("edit") });
}
function tT(e, t, n) {
  const r = jr(e);
  return r.render(/* @__PURE__ */ i.jsx(UP, { bridge: t, initialMode: n })), () => r.unmount();
}
const ac = typeof window < "u" && typeof window.document < "u" && typeof window.document.createElement < "u";
function ri(e) {
  const t = Object.prototype.toString.call(e);
  return t === "[object Window]" || // In Electron context the Window object serializes to [object global]
  t === "[object global]";
}
function Jp(e) {
  return "nodeType" in e;
}
function st(e) {
  var t, n;
  return e ? ri(e) ? e : Jp(e) && (t = (n = e.ownerDocument) == null ? void 0 : n.defaultView) != null ? t : window : window;
}
function eh(e) {
  const {
    Document: t
  } = st(e);
  return e instanceof t;
}
function Ps(e) {
  return ri(e) ? !1 : e instanceof st(e).HTMLElement;
}
function DS(e) {
  return e instanceof st(e).SVGElement;
}
function oi(e) {
  return e ? ri(e) ? e.document : Jp(e) ? eh(e) ? e : Ps(e) || DS(e) ? e.ownerDocument : document : document : document;
}
const Dn = ac ? m.useLayoutEffect : m.useEffect;
function cc(e) {
  const t = m.useRef(e);
  return Dn(() => {
    t.current = e;
  }), m.useCallback(function() {
    for (var n = arguments.length, r = new Array(n), o = 0; o < n; o++)
      r[o] = arguments[o];
    return t.current == null ? void 0 : t.current(...r);
  }, []);
}
function WP() {
  const e = m.useRef(null), t = m.useCallback((r, o) => {
    e.current = setInterval(r, o);
  }, []), n = m.useCallback(() => {
    e.current !== null && (clearInterval(e.current), e.current = null);
  }, []);
  return [t, n];
}
function ms(e, t) {
  t === void 0 && (t = [e]);
  const n = m.useRef(e);
  return Dn(() => {
    n.current !== e && (n.current = e);
  }, t), n;
}
function _s(e, t) {
  const n = m.useRef();
  return m.useMemo(
    () => {
      const r = e(n.current);
      return n.current = r, r;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
function ya(e) {
  const t = cc(e), n = m.useRef(null), r = m.useCallback(
    (o) => {
      o !== n.current && (t == null || t(o, n.current)), n.current = o;
    },
    //eslint-disable-next-line
    []
  );
  return [n, r];
}
function xa(e) {
  const t = m.useRef();
  return m.useEffect(() => {
    t.current = e;
  }, [e]), t.current;
}
let gu = {};
function uc(e, t) {
  return m.useMemo(() => {
    if (t)
      return t;
    const n = gu[e] == null ? 0 : gu[e] + 1;
    return gu[e] = n, e + "-" + n;
  }, [e, t]);
}
function TS(e) {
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
const Ao = /* @__PURE__ */ TS(1), wa = /* @__PURE__ */ TS(-1);
function GP(e) {
  return "clientX" in e && "clientY" in e;
}
function th(e) {
  if (!e)
    return !1;
  const {
    KeyboardEvent: t
  } = st(e.target);
  return t && e instanceof t;
}
function KP(e) {
  if (!e)
    return !1;
  const {
    TouchEvent: t
  } = st(e.target);
  return t && e instanceof t;
}
function Sa(e) {
  if (KP(e)) {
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
  return GP(e) ? {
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
}), wg = "a,frame,iframe,input:not([type=hidden]):not(:disabled),select:not(:disabled),textarea:not(:disabled),button:not(:disabled),*[tabindex]";
function XP(e) {
  return e.matches(wg) ? e : e.querySelector(wg);
}
const YP = {
  display: "none"
};
function qP(e) {
  let {
    id: t,
    value: n
  } = e;
  return q.createElement("div", {
    id: t,
    style: YP
  }, n);
}
function QP(e) {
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
function ZP() {
  const [e, t] = m.useState("");
  return {
    announce: m.useCallback((r) => {
      r != null && t(r);
    }, []),
    announcement: e
  };
}
const MS = /* @__PURE__ */ m.createContext(null);
function JP(e) {
  const t = m.useContext(MS);
  m.useEffect(() => {
    if (!t)
      throw new Error("useDndMonitor must be used within a children of <DndContext>");
    return t(e);
  }, [e, t]);
}
function e_() {
  const [e] = m.useState(() => /* @__PURE__ */ new Set()), t = m.useCallback((r) => (e.add(r), () => e.delete(r)), [e]);
  return [m.useCallback((r) => {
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
const t_ = {
  draggable: `
    To pick up a draggable item, press the space bar.
    While dragging, use the arrow keys to move the item.
    Press space again to drop the item in its new position, or press escape to cancel.
  `
}, n_ = {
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
function r_(e) {
  let {
    announcements: t = n_,
    container: n,
    hiddenTextDescribedById: r,
    screenReaderInstructions: o = t_
  } = e;
  const {
    announce: s,
    announcement: l
  } = ZP(), a = uc("DndLiveRegion"), [c, u] = m.useState(!1);
  if (m.useEffect(() => {
    u(!0);
  }, []), JP(m.useMemo(() => ({
    onDragStart(d) {
      let {
        active: h
      } = d;
      s(t.onDragStart({
        active: h
      }));
    },
    onDragMove(d) {
      let {
        active: h,
        over: p
      } = d;
      t.onDragMove && s(t.onDragMove({
        active: h,
        over: p
      }));
    },
    onDragOver(d) {
      let {
        active: h,
        over: p
      } = d;
      s(t.onDragOver({
        active: h,
        over: p
      }));
    },
    onDragEnd(d) {
      let {
        active: h,
        over: p
      } = d;
      s(t.onDragEnd({
        active: h,
        over: p
      }));
    },
    onDragCancel(d) {
      let {
        active: h,
        over: p
      } = d;
      s(t.onDragCancel({
        active: h,
        over: p
      }));
    }
  }), [s, t])), !c)
    return null;
  const f = q.createElement(q.Fragment, null, q.createElement(qP, {
    id: r,
    value: o.draggable
  }), q.createElement(QP, {
    id: a,
    announcement: l
  }));
  return n ? Tt.createPortal(f, n) : f;
}
var Te;
(function(e) {
  e.DragStart = "dragStart", e.DragMove = "dragMove", e.DragEnd = "dragEnd", e.DragCancel = "dragCancel", e.DragOver = "dragOver", e.RegisterDroppable = "registerDroppable", e.SetDroppableDisabled = "setDroppableDisabled", e.UnregisterDroppable = "unregisterDroppable";
})(Te || (Te = {}));
function ja() {
}
function Sg(e, t) {
  return m.useMemo(
    () => ({
      sensor: e,
      options: t ?? {}
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e, t]
  );
}
function o_() {
  for (var e = arguments.length, t = new Array(e), n = 0; n < e; n++)
    t[n] = arguments[n];
  return m.useMemo(
    () => [...t].filter((r) => r != null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
const Jt = /* @__PURE__ */ Object.freeze({
  x: 0,
  y: 0
});
function i_(e, t) {
  return Math.sqrt(Math.pow(e.x - t.x, 2) + Math.pow(e.y - t.y, 2));
}
function s_(e, t) {
  const n = Sa(e);
  if (!n)
    return "0 0";
  const r = {
    x: (n.x - t.left) / t.width * 100,
    y: (n.y - t.top) / t.height * 100
  };
  return r.x + "% " + r.y + "%";
}
function l_(e, t) {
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
function a_(e, t) {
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
function c_(e) {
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
function u_(e, t) {
  if (!e || e.length === 0)
    return null;
  const [n] = e;
  return n[t];
}
function d_(e, t) {
  const n = Math.max(t.top, e.top), r = Math.max(t.left, e.left), o = Math.min(t.left + t.width, e.left + e.width), s = Math.min(t.top + t.height, e.top + e.height), l = o - r, a = s - n;
  if (r < o && n < s) {
    const c = t.width * t.height, u = e.width * e.height, f = l * a, d = f / (c + u - f);
    return Number(d.toFixed(4));
  }
  return 0;
}
const FS = (e) => {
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
      const c = d_(a, t);
      c > 0 && o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: c
        }
      });
    }
  }
  return o.sort(a_);
};
function f_(e, t) {
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t;
  return n <= e.y && e.y <= o && r <= e.x && e.x <= s;
}
const p_ = (e) => {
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
    if (a && f_(r, a)) {
      const u = c_(a).reduce((d, h) => d + i_(r, h), 0), f = Number((u / 4).toFixed(4));
      o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: f
        }
      });
    }
  }
  return o.sort(l_);
};
function h_(e, t, n) {
  return {
    ...e,
    scaleX: t && n ? t.width / n.width : 1,
    scaleY: t && n ? t.height / n.height : 1
  };
}
function AS(e, t) {
  return e && t ? {
    x: e.left - t.left,
    y: e.top - t.top
  } : Jt;
}
function m_(e) {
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
const g_ = /* @__PURE__ */ m_(1);
function OS(e) {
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
function v_(e, t, n) {
  const r = OS(t);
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
const y_ = {
  ignoreTransform: !1
};
function Is(e, t) {
  t === void 0 && (t = y_);
  let n = e.getBoundingClientRect();
  if (t.ignoreTransform) {
    const {
      transform: u,
      transformOrigin: f
    } = st(e).getComputedStyle(e);
    u && (n = v_(n, u, f));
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
function jg(e) {
  return Is(e, {
    ignoreTransform: !0
  });
}
function x_(e) {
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
function w_(e, t) {
  return t === void 0 && (t = st(e).getComputedStyle(e)), t.position === "fixed";
}
function S_(e, t) {
  t === void 0 && (t = st(e).getComputedStyle(e));
  const n = /(auto|scroll|overlay)/;
  return ["overflow", "overflowX", "overflowY"].some((o) => {
    const s = t[o];
    return typeof s == "string" ? n.test(s) : !1;
  });
}
function nh(e, t) {
  const n = [];
  function r(o) {
    if (t != null && n.length >= t || !o)
      return n;
    if (eh(o) && o.scrollingElement != null && !n.includes(o.scrollingElement))
      return n.push(o.scrollingElement), n;
    if (!Ps(o) || DS(o) || n.includes(o))
      return n;
    const s = st(e).getComputedStyle(o);
    return o !== e && S_(o, s) && n.push(o), w_(o, s) ? n : r(o.parentNode);
  }
  return e ? r(e) : n;
}
function LS(e) {
  const [t] = nh(e, 1);
  return t ?? null;
}
function vu(e) {
  return !ac || !e ? null : ri(e) ? e : Jp(e) ? eh(e) || e === oi(e).scrollingElement ? window : Ps(e) ? e : null : null;
}
function zS(e) {
  return ri(e) ? e.scrollX : e.scrollLeft;
}
function $S(e) {
  return ri(e) ? e.scrollY : e.scrollTop;
}
function af(e) {
  return {
    x: zS(e),
    y: $S(e)
  };
}
var $e;
(function(e) {
  e[e.Forward = 1] = "Forward", e[e.Backward = -1] = "Backward";
})($e || ($e = {}));
function VS(e) {
  return !ac || !e ? !1 : e === document.scrollingElement;
}
function BS(e) {
  const t = {
    x: 0,
    y: 0
  }, n = VS(e) ? {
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
const j_ = {
  x: 0.2,
  y: 0.2
};
function C_(e, t, n, r, o) {
  let {
    top: s,
    left: l,
    right: a,
    bottom: c
  } = n;
  r === void 0 && (r = 10), o === void 0 && (o = j_);
  const {
    isTop: u,
    isBottom: f,
    isLeft: d,
    isRight: h
  } = BS(e), p = {
    x: 0,
    y: 0
  }, v = {
    x: 0,
    y: 0
  }, S = {
    height: t.height * o.y,
    width: t.width * o.x
  };
  return !u && s <= t.top + S.height ? (p.y = $e.Backward, v.y = r * Math.abs((t.top + S.height - s) / S.height)) : !f && c >= t.bottom - S.height && (p.y = $e.Forward, v.y = r * Math.abs((t.bottom - S.height - c) / S.height)), !h && a >= t.right - S.width ? (p.x = $e.Forward, v.x = r * Math.abs((t.right - S.width - a) / S.width)) : !d && l <= t.left + S.width && (p.x = $e.Backward, v.x = r * Math.abs((t.left + S.width - l) / S.width)), {
    direction: p,
    speed: v
  };
}
function b_(e) {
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
function HS(e) {
  return e.reduce((t, n) => Ao(t, af(n)), Jt);
}
function k_(e) {
  return e.reduce((t, n) => t + zS(n), 0);
}
function E_(e) {
  return e.reduce((t, n) => t + $S(n), 0);
}
function US(e, t) {
  if (t === void 0 && (t = Is), !e)
    return;
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t(e);
  LS(e) && (o <= 0 || s <= 0 || n >= window.innerHeight || r >= window.innerWidth) && e.scrollIntoView({
    block: "center",
    inline: "center"
  });
}
const R_ = [["x", ["left", "right"], k_], ["y", ["top", "bottom"], E_]];
class rh {
  constructor(t, n) {
    this.rect = void 0, this.width = void 0, this.height = void 0, this.top = void 0, this.bottom = void 0, this.right = void 0, this.left = void 0;
    const r = nh(n), o = HS(r);
    this.rect = {
      ...t
    }, this.width = t.width, this.height = t.height;
    for (const [s, l, a] of R_)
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
function N_(e) {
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
function Cg(e) {
  e.preventDefault();
}
function P_(e) {
  e.stopPropagation();
}
var me;
(function(e) {
  e.Space = "Space", e.Down = "ArrowDown", e.Right = "ArrowRight", e.Left = "ArrowLeft", e.Up = "ArrowUp", e.Esc = "Escape", e.Enter = "Enter", e.Tab = "Tab";
})(me || (me = {}));
const WS = {
  start: [me.Space, me.Enter],
  cancel: [me.Esc],
  end: [me.Space, me.Enter, me.Tab]
}, __ = (e, t) => {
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
class oh {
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
    r && US(r), n(Jt);
  }
  handleKeyDown(t) {
    if (th(t)) {
      const {
        active: n,
        context: r,
        options: o
      } = this.props, {
        keyboardCodes: s = WS,
        coordinateGetter: l = __,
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
        const h = wa(d, f), p = {
          x: 0,
          y: 0
        }, {
          scrollableAncestors: v
        } = r.current;
        for (const S of v) {
          const j = t.code, {
            isTop: g,
            isRight: y,
            isLeft: x,
            isBottom: C,
            maxScroll: b,
            minScroll: E
          } = BS(S), k = b_(S), w = {
            x: Math.min(j === me.Right ? k.right - k.width / 2 : k.right, Math.max(j === me.Right ? k.left : k.left + k.width / 2, d.x)),
            y: Math.min(j === me.Down ? k.bottom - k.height / 2 : k.bottom, Math.max(j === me.Down ? k.top : k.top + k.height / 2, d.y))
          }, M = j === me.Right && !y || j === me.Left && !x, N = j === me.Down && !C || j === me.Up && !g;
          if (M && w.x !== d.x) {
            const T = S.scrollLeft + h.x, z = j === me.Right && T <= b.x || j === me.Left && T >= E.x;
            if (z && !h.y) {
              S.scrollTo({
                left: T,
                behavior: a
              });
              return;
            }
            z ? p.x = S.scrollLeft - T : p.x = j === me.Right ? S.scrollLeft - b.x : S.scrollLeft - E.x, p.x && S.scrollBy({
              left: -p.x,
              behavior: a
            });
            break;
          } else if (N && w.y !== d.y) {
            const T = S.scrollTop + h.y, z = j === me.Down && T <= b.y || j === me.Up && T >= E.y;
            if (z && !h.x) {
              S.scrollTo({
                top: T,
                behavior: a
              });
              return;
            }
            z ? p.y = S.scrollTop - T : p.y = j === me.Down ? S.scrollTop - b.y : S.scrollTop - E.y, p.y && S.scrollBy({
              top: -p.y,
              behavior: a
            });
            break;
          }
        }
        this.handleMove(t, Ao(wa(d, this.referenceCoordinates), p));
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
oh.activators = [{
  eventName: "onKeyDown",
  handler: (e, t, n) => {
    let {
      keyboardCodes: r = WS,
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
function bg(e) {
  return !!(e && "distance" in e);
}
function kg(e) {
  return !!(e && "delay" in e);
}
class ih {
  constructor(t, n, r) {
    var o;
    r === void 0 && (r = N_(t.event.target)), this.props = void 0, this.events = void 0, this.autoScrollEnabled = !0, this.document = void 0, this.activated = !1, this.initialCoordinates = void 0, this.timeoutId = null, this.listeners = void 0, this.documentListeners = void 0, this.windowListeners = void 0, this.props = t, this.events = n;
    const {
      event: s
    } = t, {
      target: l
    } = s;
    this.props = t, this.events = n, this.document = oi(l), this.documentListeners = new Bi(this.document), this.listeners = new Bi(r), this.windowListeners = new Bi(st(l)), this.initialCoordinates = (o = Sa(s)) != null ? o : Jt, this.handleStart = this.handleStart.bind(this), this.handleMove = this.handleMove.bind(this), this.handleEnd = this.handleEnd.bind(this), this.handleCancel = this.handleCancel.bind(this), this.handleKeydown = this.handleKeydown.bind(this), this.removeTextSelection = this.removeTextSelection.bind(this), this.attach();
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
    }), this.listeners.add(t.end.name, this.handleEnd), t.cancel && this.listeners.add(t.cancel.name, this.handleCancel), this.windowListeners.add(Nt.Resize, this.handleCancel), this.windowListeners.add(Nt.DragStart, Cg), this.windowListeners.add(Nt.VisibilityChange, this.handleCancel), this.windowListeners.add(Nt.ContextMenu, Cg), this.documentListeners.add(Nt.Keydown, this.handleKeydown), n) {
      if (r != null && r({
        event: this.props.event,
        activeNode: this.props.activeNode,
        options: this.props.options
      }))
        return this.handleStart();
      if (kg(n)) {
        this.timeoutId = setTimeout(this.handleStart, n.delay), this.handlePending(n);
        return;
      }
      if (bg(n)) {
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
    t && (this.activated = !0, this.documentListeners.add(Nt.Click, P_, {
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
    const c = (n = Sa(t)) != null ? n : Jt, u = wa(o, c);
    if (!r && a) {
      if (bg(a)) {
        if (a.tolerance != null && yu(u, a.tolerance))
          return this.handleCancel();
        if (yu(u, a.distance))
          return this.handleStart();
      }
      if (kg(a) && yu(u, a.tolerance))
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
const I_ = {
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
class sh extends ih {
  constructor(t) {
    const {
      event: n
    } = t, r = oi(n.target);
    super(t, I_, r);
  }
}
sh.activators = [{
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
const D_ = {
  move: {
    name: "mousemove"
  },
  end: {
    name: "mouseup"
  }
};
var cf;
(function(e) {
  e[e.RightClick = 2] = "RightClick";
})(cf || (cf = {}));
class T_ extends ih {
  constructor(t) {
    super(t, D_, oi(t.event.target));
  }
}
T_.activators = [{
  eventName: "onMouseDown",
  handler: (e, t) => {
    let {
      nativeEvent: n
    } = e, {
      onActivation: r
    } = t;
    return n.button === cf.RightClick ? !1 : (r == null || r({
      event: n
    }), !0);
  }
}];
const xu = {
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
class M_ extends ih {
  constructor(t) {
    super(t, xu);
  }
  static setup() {
    return window.addEventListener(xu.move.name, t, {
      capture: !1,
      passive: !1
    }), function() {
      window.removeEventListener(xu.move.name, t);
    };
    function t() {
    }
  }
}
M_.activators = [{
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
function F_(e) {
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
    threshold: h
  } = e;
  const p = O_({
    delta: d,
    disabled: !s
  }), [v, S] = WP(), j = m.useRef({
    x: 0,
    y: 0
  }), g = m.useRef({
    x: 0,
    y: 0
  }), y = m.useMemo(() => {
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
  }, [n, o, c]), x = m.useRef(null), C = m.useCallback(() => {
    const E = x.current;
    if (!E)
      return;
    const k = j.current.x * g.current.x, w = j.current.y * g.current.y;
    E.scrollBy(k, w);
  }, []), b = m.useMemo(() => a === Ca.TreeOrder ? [...u].reverse() : u, [a, u]);
  m.useEffect(
    () => {
      if (!s || !u.length || !y) {
        S();
        return;
      }
      for (const E of b) {
        if ((r == null ? void 0 : r(E)) === !1)
          continue;
        const k = u.indexOf(E), w = f[k];
        if (!w)
          continue;
        const {
          direction: M,
          speed: N
        } = C_(E, w, y, t, h);
        for (const T of ["x", "y"])
          p[T][M[T]] || (N[T] = 0, M[T] = 0);
        if (N.x > 0 || N.y > 0) {
          S(), x.current = E, v(C, l), j.current = N, g.current = M;
          return;
        }
      }
      j.current = {
        x: 0,
        y: 0
      }, g.current = {
        x: 0,
        y: 0
      }, S();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      t,
      C,
      r,
      S,
      s,
      l,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(y),
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(p),
      v,
      u,
      b,
      f,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(h)
    ]
  );
}
const A_ = {
  x: {
    [$e.Backward]: !1,
    [$e.Forward]: !1
  },
  y: {
    [$e.Backward]: !1,
    [$e.Forward]: !1
  }
};
function O_(e) {
  let {
    delta: t,
    disabled: n
  } = e;
  const r = xa(t);
  return _s((o) => {
    if (n || !r || !o)
      return A_;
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
function L_(e, t) {
  const n = t != null ? e.get(t) : void 0, r = n ? n.node.current : null;
  return _s((o) => {
    var s;
    return t == null ? null : (s = r ?? o) != null ? s : null;
  }, [r, t]);
}
function z_(e, t) {
  return m.useMemo(() => e.reduce((n, r) => {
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
var uf;
(function(e) {
  e.Optimized = "optimized";
})(uf || (uf = {}));
const Eg = /* @__PURE__ */ new Map();
function $_(e, t) {
  let {
    dragging: n,
    dependencies: r,
    config: o
  } = t;
  const [s, l] = m.useState(null), {
    frequency: a,
    measure: c,
    strategy: u
  } = o, f = m.useRef(e), d = j(), h = ms(d), p = m.useCallback(function(g) {
    g === void 0 && (g = []), !h.current && l((y) => y === null ? g : y.concat(g.filter((x) => !y.includes(x))));
  }, [h]), v = m.useRef(null), S = _s((g) => {
    if (d && !n)
      return Eg;
    if (!g || g === Eg || f.current !== e || s != null) {
      const y = /* @__PURE__ */ new Map();
      for (let x of e) {
        if (!x)
          continue;
        if (s && s.length > 0 && !s.includes(x.id) && x.rect.current) {
          y.set(x.id, x.rect.current);
          continue;
        }
        const C = x.node.current, b = C ? new rh(c(C), C) : null;
        x.rect.current = b, b && y.set(x.id, b);
      }
      return y;
    }
    return g;
  }, [e, s, n, d, c]);
  return m.useEffect(() => {
    f.current = e;
  }, [e]), m.useEffect(
    () => {
      d || p();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n, d]
  ), m.useEffect(
    () => {
      s && s.length > 0 && l(null);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(s)]
  ), m.useEffect(
    () => {
      d || typeof a != "number" || v.current !== null || (v.current = setTimeout(() => {
        p(), v.current = null;
      }, a));
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [a, d, p, ...r]
  ), {
    droppableRects: S,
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
function lh(e, t) {
  return _s((n) => e ? n || (typeof t == "function" ? t(e) : e) : null, [t, e]);
}
function V_(e, t) {
  return lh(e, t);
}
function B_(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = cc(t), o = m.useMemo(() => {
    if (n || typeof window > "u" || typeof window.MutationObserver > "u")
      return;
    const {
      MutationObserver: s
    } = window;
    return new s(r);
  }, [r, n]);
  return m.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function dc(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = cc(t), o = m.useMemo(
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
  return m.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function H_(e) {
  return new rh(Is(e), e);
}
function Rg(e, t, n) {
  t === void 0 && (t = H_);
  const [r, o] = m.useState(null);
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
  const l = B_({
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
  }), a = dc({
    callback: s
  });
  return Dn(() => {
    s(), e ? (a == null || a.observe(e), l == null || l.observe(document.body, {
      childList: !0,
      subtree: !0
    })) : (a == null || a.disconnect(), l == null || l.disconnect());
  }, [e]), r;
}
function U_(e) {
  const t = lh(e);
  return AS(e, t);
}
const Ng = [];
function W_(e) {
  const t = m.useRef(e), n = _s((r) => e ? r && r !== Ng && e && t.current && e.parentNode === t.current.parentNode ? r : nh(e) : Ng, [e]);
  return m.useEffect(() => {
    t.current = e;
  }, [e]), n;
}
function G_(e) {
  const [t, n] = m.useState(null), r = m.useRef(e), o = m.useCallback((s) => {
    const l = vu(s.target);
    l && n((a) => a ? (a.set(l, af(l)), new Map(a)) : null);
  }, []);
  return m.useEffect(() => {
    const s = r.current;
    if (e !== s) {
      l(s);
      const a = e.map((c) => {
        const u = vu(c);
        return u ? (u.addEventListener("scroll", o, {
          passive: !0
        }), [u, af(u)]) : null;
      }).filter((c) => c != null);
      n(a.length ? new Map(a) : null), r.current = e;
    }
    return () => {
      l(e), l(s);
    };
    function l(a) {
      a.forEach((c) => {
        const u = vu(c);
        u == null || u.removeEventListener("scroll", o);
      });
    }
  }, [o, e]), m.useMemo(() => e.length ? t ? Array.from(t.values()).reduce((s, l) => Ao(s, l), Jt) : HS(e) : Jt, [e, t]);
}
function Pg(e, t) {
  t === void 0 && (t = []);
  const n = m.useRef(null);
  return m.useEffect(
    () => {
      n.current = null;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    t
  ), m.useEffect(() => {
    const r = e !== Jt;
    r && !n.current && (n.current = e), !r && n.current && (n.current = null);
  }, [e]), n.current ? wa(e, n.current) : Jt;
}
function K_(e) {
  m.useEffect(
    () => {
      if (!ac)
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
function X_(e, t) {
  return m.useMemo(() => e.reduce((n, r) => {
    let {
      eventName: o,
      handler: s
    } = r;
    return n[o] = (l) => {
      s(l, t);
    }, n;
  }, {}), [e, t]);
}
function GS(e) {
  return m.useMemo(() => e ? x_(e) : null, [e]);
}
const _g = [];
function Y_(e, t) {
  t === void 0 && (t = Is);
  const [n] = e, r = GS(n ? st(n) : null), [o, s] = m.useState(_g);
  function l() {
    s(() => e.length ? e.map((c) => VS(c) ? r : new rh(t(c), c)) : _g);
  }
  const a = dc({
    callback: l
  });
  return Dn(() => {
    a == null || a.disconnect(), l(), e.forEach((c) => a == null ? void 0 : a.observe(c));
  }, [e]), o;
}
function KS(e) {
  if (!e)
    return null;
  if (e.children.length > 1)
    return e;
  const t = e.children[0];
  return Ps(t) ? t : e;
}
function q_(e) {
  let {
    measure: t
  } = e;
  const [n, r] = m.useState(null), o = m.useCallback((u) => {
    for (const {
      target: f
    } of u)
      if (Ps(f)) {
        r((d) => {
          const h = t(f);
          return d ? {
            ...d,
            width: h.width,
            height: h.height
          } : h;
        });
        break;
      }
  }, [t]), s = dc({
    callback: o
  }), l = m.useCallback((u) => {
    const f = KS(u);
    s == null || s.disconnect(), f && (s == null || s.observe(f)), r(f ? t(f) : null);
  }, [t, s]), [a, c] = ya(l);
  return m.useMemo(() => ({
    nodeRef: a,
    rect: n,
    setRef: c
  }), [n, a, c]);
}
const Q_ = [{
  sensor: sh,
  options: {}
}, {
  sensor: oh,
  options: {}
}], Z_ = {
  current: {}
}, Ll = {
  draggable: {
    measure: jg
  },
  droppable: {
    measure: jg,
    strategy: vs.WhileDragging,
    frequency: uf.Optimized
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
const J_ = {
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
    setRef: ja
  },
  scrollableAncestors: [],
  scrollableAncestorRects: [],
  measuringConfiguration: Ll,
  measureDroppableContainers: ja,
  windowRect: null,
  measuringScheduled: !1
}, XS = {
  activatorEvent: null,
  activators: [],
  active: null,
  activeNodeRect: null,
  ariaDescribedById: {
    draggable: ""
  },
  dispatch: ja,
  draggableNodes: /* @__PURE__ */ new Map(),
  over: null,
  measureDroppableContainers: ja
}, Ds = /* @__PURE__ */ m.createContext(XS), YS = /* @__PURE__ */ m.createContext(J_);
function eI() {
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
function tI(e, t) {
  switch (t.type) {
    case Te.DragStart:
      return {
        ...e,
        draggable: {
          ...e.draggable,
          initialCoordinates: t.initialCoordinates,
          active: t.active
        }
      };
    case Te.DragMove:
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
    case Te.DragEnd:
    case Te.DragCancel:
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
    case Te.RegisterDroppable: {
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
    case Te.SetDroppableDisabled: {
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
    case Te.UnregisterDroppable: {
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
function nI(e) {
  let {
    disabled: t
  } = e;
  const {
    active: n,
    activatorEvent: r,
    draggableNodes: o
  } = m.useContext(Ds), s = xa(r), l = xa(n == null ? void 0 : n.id);
  return m.useEffect(() => {
    if (!t && !r && s && l != null) {
      if (!th(s) || document.activeElement === s.target)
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
          const d = XP(f);
          if (d) {
            d.focus();
            break;
          }
        }
      });
    }
  }, [r, t, o, l, s]), null;
}
function qS(e, t) {
  let {
    transform: n,
    ...r
  } = t;
  return e != null && e.length ? e.reduce((o, s) => s({
    transform: o,
    ...r
  }), n) : n;
}
function rI(e) {
  return m.useMemo(
    () => ({
      draggable: {
        ...Ll.draggable,
        ...e == null ? void 0 : e.draggable
      },
      droppable: {
        ...Ll.droppable,
        ...e == null ? void 0 : e.droppable
      },
      dragOverlay: {
        ...Ll.dragOverlay,
        ...e == null ? void 0 : e.dragOverlay
      }
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e == null ? void 0 : e.draggable, e == null ? void 0 : e.droppable, e == null ? void 0 : e.dragOverlay]
  );
}
function oI(e) {
  let {
    activeNode: t,
    measure: n,
    initialRect: r,
    config: o = !0
  } = e;
  const s = m.useRef(!1), {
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
    const f = n(u), d = AS(f, r);
    if (l || (d.x = 0), a || (d.y = 0), s.current = !0, Math.abs(d.x) > 0 || Math.abs(d.y) > 0) {
      const h = LS(u);
      h && h.scrollBy({
        top: d.y,
        left: d.x
      });
    }
  }, [t, l, a, r, n]);
}
const fc = /* @__PURE__ */ m.createContext({
  ...Jt,
  scaleX: 1,
  scaleY: 1
});
var Kn;
(function(e) {
  e[e.Uninitialized = 0] = "Uninitialized", e[e.Initializing = 1] = "Initializing", e[e.Initialized = 2] = "Initialized";
})(Kn || (Kn = {}));
const QS = /* @__PURE__ */ m.memo(function(t) {
  var n, r, o, s;
  let {
    id: l,
    accessibility: a,
    autoScroll: c = !0,
    children: u,
    sensors: f = Q_,
    collisionDetection: d = FS,
    measuring: h,
    modifiers: p,
    ...v
  } = t;
  const S = m.useReducer(tI, void 0, eI), [j, g] = S, [y, x] = e_(), [C, b] = m.useState(Kn.Uninitialized), E = C === Kn.Initialized, {
    draggable: {
      active: k,
      nodes: w,
      translate: M
    },
    droppable: {
      containers: N
    }
  } = j, T = k != null ? w.get(k) : null, z = m.useRef({
    initial: null,
    translated: null
  }), P = m.useMemo(() => {
    var Xe;
    return k != null ? {
      id: k,
      // It's possible for the active node to unmount while dragging
      data: (Xe = T == null ? void 0 : T.data) != null ? Xe : Z_,
      rect: z
    } : null;
  }, [k, T]), R = m.useRef(null), [_, L] = m.useState(null), [O, D] = m.useState(null), A = ms(v, Object.values(v)), I = uc("DndDescribedBy", l), $ = m.useMemo(() => N.getEnabled(), [N]), F = rI(h), {
    droppableRects: V,
    measureDroppableContainers: W,
    measuringScheduled: H
  } = $_($, {
    dragging: E,
    dependencies: [M.x, M.y],
    config: F.droppable
  }), U = L_(w, k), Y = m.useMemo(() => O ? Sa(O) : null, [O]), se = Ej(), re = V_(U, F.draggable.measure);
  oI({
    activeNode: k != null ? w.get(k) : null,
    config: se.layoutShiftCompensation,
    initialRect: re,
    measure: F.draggable.measure
  });
  const he = Rg(U, F.draggable.measure, re), An = Rg(U ? U.parentElement : null), X = m.useRef({
    activatorEvent: null,
    active: null,
    activeNode: U,
    collisionRect: null,
    collisions: null,
    droppableRects: V,
    draggableNodes: w,
    draggingNode: null,
    draggingNodeRect: null,
    droppableContainers: N,
    over: null,
    scrollableAncestors: [],
    scrollAdjustedTranslate: null
  }), le = N.getNodeFor((n = X.current.over) == null ? void 0 : n.id), ae = q_({
    measure: F.dragOverlay.measure
  }), ne = (r = ae.nodeRef.current) != null ? r : U, te = E ? (o = ae.rect) != null ? o : he : null, pe = !!(ae.nodeRef.current && ae.rect), vn = U_(pe ? null : he), ro = GS(ne ? st(ne) : null), Lt = W_(E ? le ?? U : null), On = Y_(Lt), br = qS(p, {
    transform: {
      x: M.x - vn.x,
      y: M.y - vn.y,
      scaleX: 1,
      scaleY: 1
    },
    activatorEvent: O,
    active: P,
    activeNodeRect: he,
    containerNodeRect: An,
    draggingNodeRect: te,
    over: X.current.over,
    overlayNodeRect: ae.rect,
    scrollableAncestors: Lt,
    scrollableAncestorRects: On,
    windowRect: ro
  }), Ts = Y ? Ao(Y, M) : null, Ms = G_(Lt), pc = Pg(Ms), hc = Pg(Ms, [he]), zt = Ao(br, pc), oo = te ? g_(te, br) : null, ii = P && oo ? d({
    active: P,
    collisionRect: oo,
    droppableRects: V,
    droppableContainers: $,
    pointerCoordinates: Ts
  }) : null, uh = u_(ii, "id"), [Ln, dh] = m.useState(null), Sj = pe ? br : Ao(br, hc), jj = h_(Sj, (s = Ln == null ? void 0 : Ln.rect) != null ? s : null, he), mc = m.useRef(null), fh = m.useCallback(
    (Xe, mt) => {
      let {
        sensor: gt,
        options: zn
      } = mt;
      if (R.current == null)
        return;
      const Et = w.get(R.current);
      if (!Et)
        return;
      const vt = Xe.nativeEvent, tn = new gt({
        active: R.current,
        activeNode: Et,
        event: vt,
        options: zn,
        // Sensors need to be instantiated with refs for arguments that change over time
        // otherwise they are frozen in time with the stale arguments
        context: X,
        onAbort(He) {
          if (!w.get(He))
            return;
          const {
            onDragAbort: nn
          } = A.current, yn = {
            id: He
          };
          nn == null || nn(yn), y({
            type: "onDragAbort",
            event: yn
          });
        },
        onPending(He, $n, nn, yn) {
          if (!w.get(He))
            return;
          const {
            onDragPending: li
          } = A.current, Vn = {
            id: He,
            constraint: $n,
            initialCoordinates: nn,
            offset: yn
          };
          li == null || li(Vn), y({
            type: "onDragPending",
            event: Vn
          });
        },
        onStart(He) {
          const $n = R.current;
          if ($n == null)
            return;
          const nn = w.get($n);
          if (!nn)
            return;
          const {
            onDragStart: yn
          } = A.current, si = {
            activatorEvent: vt,
            active: {
              id: $n,
              data: nn.data,
              rect: z
            }
          };
          Tt.unstable_batchedUpdates(() => {
            yn == null || yn(si), b(Kn.Initializing), g({
              type: Te.DragStart,
              initialCoordinates: He,
              active: $n
            }), y({
              type: "onDragStart",
              event: si
            }), L(mc.current), D(vt);
          });
        },
        onMove(He) {
          g({
            type: Te.DragMove,
            coordinates: He
          });
        },
        onEnd: io(Te.DragEnd),
        onCancel: io(Te.DragCancel)
      });
      mc.current = tn;
      function io(He) {
        return async function() {
          const {
            active: nn,
            collisions: yn,
            over: si,
            scrollAdjustedTranslate: li
          } = X.current;
          let Vn = null;
          if (nn && li) {
            const {
              cancelDrop: ai
            } = A.current;
            Vn = {
              activatorEvent: vt,
              active: nn,
              collisions: yn,
              delta: li,
              over: si
            }, He === Te.DragEnd && typeof ai == "function" && await Promise.resolve(ai(Vn)) && (He = Te.DragCancel);
          }
          R.current = null, Tt.unstable_batchedUpdates(() => {
            g({
              type: He
            }), b(Kn.Uninitialized), dh(null), L(null), D(null), mc.current = null;
            const ai = He === Te.DragEnd ? "onDragEnd" : "onDragCancel";
            if (Vn) {
              const gc = A.current[ai];
              gc == null || gc(Vn), y({
                type: ai,
                event: Vn
              });
            }
          });
        };
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [w]
  ), Cj = m.useCallback((Xe, mt) => (gt, zn) => {
    const Et = gt.nativeEvent, vt = w.get(zn);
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
    }, R.current = zn, fh(gt, mt));
  }, [w, fh]), ph = z_(f, Cj);
  K_(f), Dn(() => {
    he && C === Kn.Initializing && b(Kn.Initialized);
  }, [he, C]), m.useEffect(
    () => {
      const {
        onDragMove: Xe
      } = A.current, {
        active: mt,
        activatorEvent: gt,
        collisions: zn,
        over: Et
      } = X.current;
      if (!mt || !gt)
        return;
      const vt = {
        active: mt,
        activatorEvent: gt,
        collisions: zn,
        delta: {
          x: zt.x,
          y: zt.y
        },
        over: Et
      };
      Tt.unstable_batchedUpdates(() => {
        Xe == null || Xe(vt), y({
          type: "onDragMove",
          event: vt
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [zt.x, zt.y]
  ), m.useEffect(
    () => {
      const {
        active: Xe,
        activatorEvent: mt,
        collisions: gt,
        droppableContainers: zn,
        scrollAdjustedTranslate: Et
      } = X.current;
      if (!Xe || R.current == null || !mt || !Et)
        return;
      const {
        onDragOver: vt
      } = A.current, tn = zn.get(uh), io = tn && tn.rect.current ? {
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
      Tt.unstable_batchedUpdates(() => {
        dh(io), vt == null || vt(He), y({
          type: "onDragOver",
          event: He
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [uh]
  ), Dn(() => {
    X.current = {
      activatorEvent: O,
      active: P,
      activeNode: U,
      collisionRect: oo,
      collisions: ii,
      droppableRects: V,
      draggableNodes: w,
      draggingNode: ne,
      draggingNodeRect: te,
      droppableContainers: N,
      over: Ln,
      scrollableAncestors: Lt,
      scrollAdjustedTranslate: zt
    }, z.current = {
      initial: te,
      translated: oo
    };
  }, [P, U, ii, oo, w, ne, te, V, N, Ln, Lt, zt]), F_({
    ...se,
    delta: M,
    draggingRect: oo,
    pointerCoordinates: Ts,
    scrollableAncestors: Lt,
    scrollableAncestorRects: On
  });
  const bj = m.useMemo(() => ({
    active: P,
    activeNode: U,
    activeNodeRect: he,
    activatorEvent: O,
    collisions: ii,
    containerNodeRect: An,
    dragOverlay: ae,
    draggableNodes: w,
    droppableContainers: N,
    droppableRects: V,
    over: Ln,
    measureDroppableContainers: W,
    scrollableAncestors: Lt,
    scrollableAncestorRects: On,
    measuringConfiguration: F,
    measuringScheduled: H,
    windowRect: ro
  }), [P, U, he, O, ii, An, ae, w, N, V, Ln, W, Lt, On, F, H, ro]), kj = m.useMemo(() => ({
    activatorEvent: O,
    activators: ph,
    active: P,
    activeNodeRect: he,
    ariaDescribedById: {
      draggable: I
    },
    dispatch: g,
    draggableNodes: w,
    over: Ln,
    measureDroppableContainers: W
  }), [O, ph, P, he, g, I, w, Ln, W]);
  return q.createElement(MS.Provider, {
    value: x
  }, q.createElement(Ds.Provider, {
    value: kj
  }, q.createElement(YS.Provider, {
    value: bj
  }, q.createElement(fc.Provider, {
    value: jj
  }, u)), q.createElement(nI, {
    disabled: (a == null ? void 0 : a.restoreFocus) === !1
  })), q.createElement(r_, {
    ...a,
    hiddenTextDescribedById: I
  }));
  function Ej() {
    const Xe = (_ == null ? void 0 : _.autoScrollEnabled) === !1, mt = typeof c == "object" ? c.enabled === !1 : c === !1, gt = E && !Xe && !mt;
    return typeof c == "object" ? {
      ...c,
      enabled: gt
    } : {
      enabled: gt
    };
  }
}), iI = /* @__PURE__ */ m.createContext(null), Ig = "button", sI = "Draggable";
function ZS(e) {
  let {
    id: t,
    data: n,
    disabled: r = !1,
    attributes: o
  } = e;
  const s = uc(sI), {
    activators: l,
    activatorEvent: a,
    active: c,
    activeNodeRect: u,
    ariaDescribedById: f,
    draggableNodes: d,
    over: h
  } = m.useContext(Ds), {
    role: p = Ig,
    roleDescription: v = "draggable",
    tabIndex: S = 0
  } = o ?? {}, j = (c == null ? void 0 : c.id) === t, g = m.useContext(j ? fc : iI), [y, x] = ya(), [C, b] = ya(), E = X_(l, t), k = ms(n);
  Dn(
    () => (d.set(t, {
      id: t,
      key: s,
      node: y,
      activatorNode: C,
      data: k
    }), () => {
      const M = d.get(t);
      M && M.key === s && d.delete(t);
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [d, t]
  );
  const w = m.useMemo(() => ({
    role: p,
    tabIndex: S,
    "aria-disabled": r,
    "aria-pressed": j && p === Ig ? !0 : void 0,
    "aria-roledescription": v,
    "aria-describedby": f.draggable
  }), [r, p, S, j, v, f.draggable]);
  return {
    active: c,
    activatorEvent: a,
    activeNodeRect: u,
    attributes: w,
    isDragging: j,
    listeners: r ? void 0 : E,
    node: y,
    over: h,
    setNodeRef: x,
    setActivatorNodeRef: b,
    transform: g
  };
}
function lI() {
  return m.useContext(YS);
}
const aI = "Droppable", cI = {
  timeout: 25
};
function ah(e) {
  let {
    data: t,
    disabled: n = !1,
    id: r,
    resizeObserverConfig: o
  } = e;
  const s = uc(aI), {
    active: l,
    dispatch: a,
    over: c,
    measureDroppableContainers: u
  } = m.useContext(Ds), f = m.useRef({
    disabled: n
  }), d = m.useRef(!1), h = m.useRef(null), p = m.useRef(null), {
    disabled: v,
    updateMeasurementsFor: S,
    timeout: j
  } = {
    ...cI,
    ...o
  }, g = ms(S ?? r), y = m.useCallback(
    () => {
      if (!d.current) {
        d.current = !0;
        return;
      }
      p.current != null && clearTimeout(p.current), p.current = setTimeout(() => {
        u(Array.isArray(g.current) ? g.current : [g.current]), p.current = null;
      }, j);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [j]
  ), x = dc({
    callback: y,
    disabled: v || !l
  }), C = m.useCallback((w, M) => {
    x && (M && (x.unobserve(M), d.current = !1), w && x.observe(w));
  }, [x]), [b, E] = ya(C), k = ms(t);
  return m.useEffect(() => {
    !x || !b.current || (x.disconnect(), d.current = !1, x.observe(b.current));
  }, [b, x]), m.useEffect(
    () => (a({
      type: Te.RegisterDroppable,
      element: {
        id: r,
        key: s,
        disabled: n,
        node: b,
        rect: h,
        data: k
      }
    }), () => a({
      type: Te.UnregisterDroppable,
      key: s,
      id: r
    })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [r]
  ), m.useEffect(() => {
    n !== f.current.disabled && (a({
      type: Te.SetDroppableDisabled,
      id: r,
      key: s,
      disabled: n
    }), f.current.disabled = n);
  }, [r, s, n, a]), {
    active: l,
    rect: h,
    isOver: (c == null ? void 0 : c.id) === r,
    node: b,
    over: c,
    setNodeRef: E
  };
}
function uI(e) {
  let {
    animation: t,
    children: n
  } = e;
  const [r, o] = m.useState(null), [s, l] = m.useState(null), a = xa(n);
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
  }, [t, r, s]), q.createElement(q.Fragment, null, n, r ? m.cloneElement(r, {
    ref: l
  }) : null);
}
const dI = {
  x: 0,
  y: 0,
  scaleX: 1,
  scaleY: 1
};
function fI(e) {
  let {
    children: t
  } = e;
  return q.createElement(Ds.Provider, {
    value: XS
  }, q.createElement(fc.Provider, {
    value: dI
  }, t));
}
const pI = {
  position: "fixed",
  touchAction: "none"
}, hI = (e) => th(e) ? "transform 250ms ease" : void 0, mI = /* @__PURE__ */ m.forwardRef((e, t) => {
  let {
    as: n,
    activatorEvent: r,
    adjustScale: o,
    children: s,
    className: l,
    rect: a,
    style: c,
    transform: u,
    transition: f = hI
  } = e;
  if (!a)
    return null;
  const d = o ? u : {
    ...u,
    scaleX: 1,
    scaleY: 1
  }, h = {
    ...pI,
    width: a.width,
    height: a.height,
    top: a.top,
    left: a.left,
    transform: gs.Transform.toString(d),
    transformOrigin: o && r ? s_(r, a) : void 0,
    transition: typeof f == "function" ? f(r) : f,
    ...c
  };
  return q.createElement(n, {
    className: l,
    style: h,
    ref: t
  }, s);
}), gI = (e) => (t) => {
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
}, vI = (e) => {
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
}, yI = {
  duration: 250,
  easing: "ease",
  keyframes: vI,
  sideEffects: /* @__PURE__ */ gI({
    styles: {
      active: {
        opacity: "0"
      }
    }
  })
};
function xI(e) {
  let {
    config: t,
    draggableNodes: n,
    droppableContainers: r,
    measuringConfiguration: o
  } = e;
  return cc((s, l) => {
    if (t === null)
      return;
    const a = n.get(s);
    if (!a)
      return;
    const c = a.node.current;
    if (!c)
      return;
    const u = KS(l);
    if (!u)
      return;
    const {
      transform: f
    } = st(l).getComputedStyle(l), d = OS(f);
    if (!d)
      return;
    const h = typeof t == "function" ? t : wI(t);
    return US(c, o.draggable.measure), h({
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
function wI(e) {
  const {
    duration: t,
    easing: n,
    sideEffects: r,
    keyframes: o
  } = {
    ...yI,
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
    }, h = {
      x: c.x - f.x,
      y: c.y - f.y,
      ...d
    }, p = o({
      ...u,
      active: l,
      dragOverlay: a,
      transform: {
        initial: c,
        final: h
      }
    }), [v] = p, S = p[p.length - 1];
    if (JSON.stringify(v) === JSON.stringify(S))
      return;
    const j = r == null ? void 0 : r({
      active: l,
      dragOverlay: a,
      ...u
    }), g = a.node.animate(p, {
      duration: t,
      easing: n,
      fill: "forwards"
    });
    return new Promise((y) => {
      g.onfinish = () => {
        j == null || j(), y();
      };
    });
  };
}
let Dg = 0;
function SI(e) {
  return m.useMemo(() => {
    if (e != null)
      return Dg++, Dg;
  }, [e]);
}
const JS = /* @__PURE__ */ q.memo((e) => {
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
    activeNodeRect: h,
    containerNodeRect: p,
    draggableNodes: v,
    droppableContainers: S,
    dragOverlay: j,
    over: g,
    measuringConfiguration: y,
    scrollableAncestors: x,
    scrollableAncestorRects: C,
    windowRect: b
  } = lI(), E = m.useContext(fc), k = SI(d == null ? void 0 : d.id), w = qS(l, {
    activatorEvent: f,
    active: d,
    activeNodeRect: h,
    containerNodeRect: p,
    draggingNodeRect: j.rect,
    over: g,
    overlayNodeRect: j.rect,
    scrollableAncestors: x,
    scrollableAncestorRects: C,
    transform: E,
    windowRect: b
  }), M = lh(h), N = xI({
    config: r,
    draggableNodes: v,
    droppableContainers: S,
    measuringConfiguration: y
  }), T = M ? j.setRef : void 0;
  return q.createElement(fI, null, q.createElement(uI, {
    animation: N
  }, d && k ? q.createElement(mI, {
    key: k,
    id: d.id,
    ref: T,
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
    transform: w
  }, n) : null));
});
function ej() {
  return o_(
    Sg(sh, {
      activationConstraint: { distance: 6 }
    }),
    Sg(oh)
  );
}
function tj(e) {
  return {
    onDragStart: ({ active: t }) => `已拿起${e(String(t.id))}。`,
    onDragOver: ({ active: t, over: n }) => n ? `${e(String(t.id))}已移到${e(String(n.id))}上方。` : `${e(String(t.id))}不在可放下的位置上方。`,
    onDragEnd: ({ active: t, over: n }) => n ? `${e(String(t.id))}已放下到${e(String(n.id))}。` : `${e(String(t.id))}已放回原处。`,
    onDragCancel: ({ active: t }) => `已取消拖动，${e(String(t.id))}回到原处。`
  };
}
const nj = "按空格或回车拿起，用方向键移动，再按空格或回车放下，按 Esc 取消。", rj = (e) => {
  const t = p_(e);
  return t.length > 0 ? t : FS(e);
};
function oj({ nodes: e }) {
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
const jI = {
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
function CI({ view: e }) {
  return /* @__PURE__ */ i.jsx("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.9", children: jI[e] });
}
function df(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function ij(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => ij(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function wu(e, t, n) {
  const r = [];
  for (let a = 0; a < e.length; a += t) r.push(e.slice(a, a + t));
  const o = Math.max(0, ...r.map((a) => a.reduce((c, u) => c + u.width, 0) + (a.length - 1) * n));
  let s = 0;
  const l = [];
  for (const a of r) {
    let c = 0;
    for (const u of a)
      u.roots.forEach((f) => {
        df(f, c, s), l.push(f);
      }), c += u.width + n;
    s += Math.max(...a.map((u) => u.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, s - n) };
}
function bI(e, t, n) {
  let r = 0;
  const o = (S) => {
    r++;
    const { reports: j, ...g } = S;
    return { ...g, reports: j.map(o) };
  }, s = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), a = n.sparsePadding + (n.padding - n.sparsePadding) * l, c = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!s.length) return { roots: [], width: 0, height: 0, maxFitZoom: c };
  const u = Math.max(1, t.width - n.padding), f = Math.max(1, t.height - n.padding), d = (S) => Math.min(u / S.width, f / S.height, c), h = (S) => {
    const j = (y, x) => {
      const C = y.reports, b = C.length > 0, E = b ? x === 0 ? 1 : 2 : 3, k = E === 1 ? n.leaderWidth : E === 2 ? n.managerWidth : n.memberWidth, w = E === 1 ? n.leaderHeight : E === 2 ? n.managerHeight : n.memberHeight, M = C.map((_) => j(_, x + 1)), N = M.filter((_) => _.roots[0].leader), T = M.filter((_) => !_.roots[0].leader), z = N.length && T.length ? [...N, wu(T, 1, n.gap)] : M, P = wu(z, S, n.gap), R = Math.max(k, P.width);
      return P.roots.forEach((_) => df(_, (R - P.width) / 2, w + n.levelGap)), {
        roots: [{
          id: y.id,
          name: y.name,
          role: y.role,
          status: y.status,
          emp: y.emp,
          x: (R - k) / 2,
          y: 0,
          width: k,
          height: w,
          depth: x,
          tier: E,
          leader: b,
          children: P.roots
        }],
        width: R,
        height: w + (P.roots.length ? n.levelGap + P.height : 0)
      };
    }, g = wu(s.map((y) => j(y, 0)), S, n.levelGap);
    return { ...g, width: g.width + a * 2, height: g.height + a * 2 };
  };
  let p = h(1), v = -1 / 0;
  for (let S = 1; S <= 6; S++) {
    const j = S === 1 ? p : h(S), g = d(j), y = j.width * j.height * g * g / Math.max(1, t.width * t.height), x = g * (0.8 + y * 0.2);
    x > v && (p = j, v = x);
  }
  return p.roots.forEach((S) => {
    df(S, a, a), ij(S);
  }), { ...p, maxFitZoom: c };
}
function kI(e, t) {
  const n = [], r = (o) => {
    if (!o.children.length) return;
    const s = /* @__PURE__ */ new Map();
    for (const h of o.children) {
      const p = s.get(h.x) ?? [];
      p.push(h), s.set(h.x, p);
    }
    const l = [];
    for (const h of s.values())
      h.sort((p, v) => p.y - v.y), h.forEach((p, v) => l.push({
        child: p,
        x: p.x - t * (v + 1) / (h.length + 1),
        port: 0
      }));
    l.sort((h, p) => h.x - p.x), l.forEach((h, p) => {
      h.port = o.x + t / 2 + (o.width - t) * (p + 1) / (l.length + 1);
    });
    const a = l.filter((h) => h.x < h.port), c = l.filter((h) => h.x >= h.port).reverse(), u = [...a, ...c], f = o.y + o.height, d = Math.min(...o.children.map((h) => h.y));
    u.forEach((h, p) => {
      const v = f + (d - f) * (p + 1) / (u.length + 1), S = h.child.y + h.child.height / 2, j = [
        { x: h.port, y: f },
        { x: h.port, y: v },
        { x: h.x, y: v },
        { x: h.x, y: S },
        { x: h.child.x, y: S }
      ];
      n.push({
        parent: o,
        child: h.child,
        points: j,
        path: j.map((g, y) => `${y ? "L" : "M"} ${g.x} ${g.y}`).join(" ")
      });
    }), o.children.forEach(r);
  };
  return e.forEach(r), n;
}
function sj(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function EI(e, t) {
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
    sj(c, n, t) ? o.push(u) : r.get(c.parentAgentId).reports.push(u);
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
function RI(e, t, n) {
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
function lj(e, t) {
  const n = new Map(e.map((r) => [r.id, r]));
  return !e.some((r) => sj(r, n, t) && /总负责人/.test(r.role || ""));
}
const Tg = {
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
}, NI = [
  { view: "work", label: "工作" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" }
];
function PI({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsx(i.Fragment, { children: NI.map((n) => /* @__PURE__ */ i.jsxs(
    "button",
    {
      type: "button",
      "data-v": n.view,
      className: n.view === e.current ? "on" : "",
      onClick: () => t.onShow(n.view),
      children: [
        /* @__PURE__ */ i.jsx(CI, { view: n.view }),
        n.label
      ]
    },
    n.view
  )) });
}
function Mg({ id: e, name: t }) {
  const { isOver: n, setNodeRef: r } = ah({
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
function _I({
  node: e,
  snap: t,
  bridge: n
}) {
  const r = e.emp, o = RI(t.employees, r.id, t.jarvisId), s = o.length ? o.map((f) => f.name).join(" ← ") : "JARVIS 总负责人", { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = ZS({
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
                /* @__PURE__ */ i.jsx(VN, { snap: {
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
function Fg({ snap: e, bridge: t }) {
  const n = ej(), [r, o] = m.useState(""), s = lj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "var(--sp-2) 0 var(--sp-4)" }, children: [
    /* @__PURE__ */ i.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ i.jsx("div", { style: { color: "var(--ink3)", fontSize: "var(--fs-13)" }, children: "管理所有空间与员工" })
  ] }) : null, l = e.formationText ? /* @__PURE__ */ i.jsx("div", { className: "next-steps", role: "status", children: e.formationText }) : null;
  if (!e.employees.length)
    return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      s,
      l,
      /* @__PURE__ */ i.jsx(
        Ae,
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
  const a = EI(e.employees, e.jarvisId), c = bI(
    a,
    { width: e.availWidth, height: 720 },
    Tg
  ), u = kI(c.roots, Tg.gap), f = [];
  (function j(g) {
    for (const y of g)
      f.push(y), j(y.children);
  })(c.roots);
  const d = Math.max(0.45, Math.min(1, e.availWidth / c.width)), h = (j) => {
    var g, y;
    if (j.startsWith("emp:"))
      return "员工" + (((g = e.employees.find((x) => x.id === j.slice(4))) == null ? void 0 : g.name) ?? "");
    if (j.startsWith("space:")) {
      const x = j.slice(6);
      return x ? "空间" + (((y = e.spaces.find((C) => C.id === x)) == null ? void 0 : y.name) ?? "") : "暂不归属空间";
    }
    return j;
  };
  function p(j) {
    o(String(j.active.id));
  }
  function v(j) {
    var E;
    o("");
    const g = String(((E = j.active.data.current) == null ? void 0 : E.employeeId) ?? ""), y = j.over;
    if (!g || !y) return;
    const x = y.data.current || {};
    if (x.kind !== "space") return;
    const C = e.employees.find((k) => k.id === g), b = String(x.companyId ?? "");
    C && C.companyId !== b && t.onMoveEmployee(g, b);
  }
  const S = e.employees.find(
    (j) => "emp:" + j.id === r
  );
  return /* @__PURE__ */ i.jsxs(
    QS,
    {
      sensors: n,
      collisionDetection: rj,
      onDragStart: p,
      onDragEnd: v,
      onDragCancel: () => o(""),
      accessibility: {
        announcements: tj(h),
        screenReaderInstructions: { draggable: nj }
      },
      children: [
        s,
        l,
        e.spaces.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖员工到空间改归属", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "拖员工到空间改归属：" }),
          e.spaces.map((j) => /* @__PURE__ */ i.jsx(Mg, { id: j.id, name: j.name }, j.id)),
          /* @__PURE__ */ i.jsx(Mg, { id: "", name: "暂不归属空间" })
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "org-scroll", children: /* @__PURE__ */ i.jsx("div", { className: "org-sizer", style: {
          width: Math.round(c.width * d),
          height: Math.round(c.height * d)
        }, children: /* @__PURE__ */ i.jsxs("div", { className: "org-canvas", style: {
          width: c.width,
          height: c.height,
          transform: `scale(${d})`
        }, children: [
          /* @__PURE__ */ i.jsx("svg", { className: "org-edges", width: c.width, height: c.height, "aria-hidden": "true", children: u.map((j, g) => /* @__PURE__ */ i.jsx("path", { d: j.path }, g)) }),
          f.map((j) => /* @__PURE__ */ i.jsx(_I, { node: j, snap: e, bridge: t }, j.id))
        ] }) }) }),
        /* @__PURE__ */ i.jsx(JS, { children: S ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: S.name }) }) : null })
      ]
    }
  );
}
let bi = null;
function II() {
  if (!bi) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), bi = import(e + "assets/org-flow.js"), bi.catch(() => {
      bi = null;
    });
  }
  return bi;
}
function DI({ snap: e, bridge: t }) {
  const n = m.useRef(null), r = m.useRef(null), o = m.useRef(e);
  o.current = e;
  const s = m.useRef(t);
  s.current = t;
  const [l, a] = m.useState("loading"), c = e.employees.length > 0;
  if (m.useEffect(() => {
    if (!c) return;
    let f = !1;
    return II().then((d) => {
      f || !n.current || (r.current ? r.current.update(o.current) : r.current = d.mount(n.current, o.current, {
        onPick: (h) => s.current.onPick(h)
      }), a("ready"));
    }).catch(() => {
      f || a("failed");
    }), () => {
      f = !0;
    };
  }, [c, e]), m.useEffect(() => () => {
    var f;
    (f = r.current) == null || f.unmount(), r.current = null;
  }, []), !c) return /* @__PURE__ */ i.jsx(Fg, { snap: e, bridge: t });
  const u = lj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "8px 0 16px" }, children: [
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
      /* @__PURE__ */ i.jsx(Fg, { snap: e, bridge: t })
    ] }) : null
  ] });
}
function TI({ items: e, bridge: t }) {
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
function MI({ cards: e, bridge: t }) {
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
      Ae,
      {
        variant: "page",
        title: "还没有空间",
        text: "点左上角空间菜单里的「＋ 建空间」创建第一个。"
      }
    )
  ] });
}
function FI(e, t) {
  m.useEffect(() => {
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
      for (const g of u)
        if (a.get(g) && g !== c.dataset.emp) {
          f = a.get(g);
          break;
        }
      if (f || n.querySelectorAll(
        '.ls-actor[data-activity="collaborating"]'
      ).forEach((y) => {
        !f && y !== c && (f = y);
      }), !f) return;
      const d = c.getBoundingClientRect(), h = f.getBoundingClientRect();
      if (!d.width || !h.width) return;
      const p = (h.left + h.width / 2 - (d.left + d.width / 2)) * 0.32;
      let v = Math.max(-64, Math.min(64, p));
      Math.abs(v) < 22 && (v = (c.dataset.emp || "") < (f.dataset.emp || "") ? 26 : -26);
      const S = Math.max(-16, Math.min(
        16,
        (h.top + h.height / 2 - (d.top + d.height / 2)) * 0.18
      ));
      c.style.transform = `translate(${v.toFixed(1)}px,${S.toFixed(1)}px)`;
      const j = c.querySelector(".ls-face");
      j && (j.style.transform = v < -4 ? "scaleX(-1)" : "");
    }), l;
  }, [e, t]);
}
function AI({ snap: e, bridge: t }) {
  const n = m.useRef(null);
  return FI(n, JSON.stringify(e.zones)), /* @__PURE__ */ i.jsxs("div", { className: "ls-stage", "data-company": e.id, ref: n, children: [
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
      Ae,
      {
        className: "ls-empty",
        text: "这个空间还没有 Bot。创建员工时选这个空间，吉祥物会自动出现在舞台上。"
      }
    )
  ] });
}
const fl = { color: "var(--ink3)", fontSize: "var(--fs-13)" };
function OI({ snap: e, bridge: t }) {
  const [n, r] = m.useState(""), [o, s] = m.useState(""), l = () => {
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
    /* @__PURE__ */ i.jsx(AI, { snap: e, bridge: t }),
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
const Su = {
  display: "flex",
  gap: "var(--sp-2)",
  flexWrap: "wrap",
  alignItems: "center",
  marginBottom: "var(--sp-3)"
};
function LI({ snap: e, bridge: t }) {
  const [n, r] = m.useState(e.q);
  return m.useEffect(() => {
    r(e.q);
  }, [e.q]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("div", { style: Su, children: [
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
    /* @__PURE__ */ i.jsxs("div", { style: Su, children: [
      /* @__PURE__ */ i.jsx("span", { children: "导入归属空间" }),
      /* @__PURE__ */ i.jsx(Kd, { snap: {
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
    /* @__PURE__ */ i.jsxs("div", { style: Su, children: [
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
      Cr,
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
    e.live && e.locked ? /* @__PURE__ */ i.jsx(Ae, { variant: "page", title: "保险库已锁定", text: "解锁后才能查看条目列表。" }) : e.entries.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.entries.map((o) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-vault-entry": o.id, children: [
      /* @__PURE__ */ i.jsxs("div", { style: {
        display: "flex",
        gap: "var(--sp-3)",
        alignItems: "center",
        flexWrap: "wrap"
      }, children: [
        /* @__PURE__ */ i.jsx("b", { style: { flex: "1 1 160px", minWidth: 0 }, children: o.label }),
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: o.typeLabel }),
        /* @__PURE__ */ i.jsx($N, { snap: {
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
      Ae,
      {
        variant: "page",
        title: "还没有条目",
        text: "添加第一条登录信息、支付卡、联系信息或环境密钥。"
      }
    )
  ] });
}
const ju = /* @__PURE__ */ new Map();
function uo(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = ju.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    ju.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = jr(n), r._jcEl = n, ju.set(e, r)), r.render(t), !0;
}
function nT(e) {
  return {
    renderNav(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(PI, { snap: n, bridge: e.nav }));
    },
    renderOrg(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(DI, { snap: n, bridge: e.org }));
    },
    renderSpaces(t, n) {
      return uo(t, /* @__PURE__ */ i.jsx(TI, { items: n, bridge: e.spaces }));
    },
    renderSpacePage(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(MI, { cards: n, bridge: e.spaces }) : null);
    },
    renderCompany(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(OI, { snap: n, bridge: e.company }) : null);
    },
    renderVault(t, n) {
      return uo(t, n ? /* @__PURE__ */ i.jsx(LI, { snap: n, bridge: e.vault }) : null);
    }
  };
}
/*!
* tabbable 6.5.3
* @license MIT, https://github.com/focus-trap/tabbable/blob/master/LICENSE
*/
var aj = [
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
], ba = /* @__PURE__ */ aj.join(","), cj = typeof Element > "u", gr = cj ? function() {
} : Element.prototype.matches || Element.prototype.msMatchesSelector || Element.prototype.webkitMatchesSelector, uj = !cj && Element.prototype.getRootNode ? function(e) {
  return e == null || e.getRootNode == null ? void 0 : e.getRootNode();
} : function(e) {
  return e == null ? void 0 : e.ownerDocument;
}, ys = function(t, n) {
  n === void 0 && (n = !0);
  var r = !!(t != null && t.hasAttribute != null && t.hasAttribute("inert")), o = r || n && t && // closest does not exist on shadow roots, so we fall back to a manual
  // lookup upward, in case it is not defined.
  (typeof t.closest == "function" ? t.closest("[inert]") : ys(t.parentNode));
  return o;
}, zI = function(t) {
  if (t.tagName !== "DIALOG" || !t.open)
    return !1;
  try {
    return gr.call(t, ":modal");
  } catch {
    return !1;
  }
}, dj = function(t) {
  for (var n = t; n; ) {
    if (ys(n, !1))
      return !0;
    if (zI(n))
      return !1;
    var r = n.assignedSlot || n.parentNode;
    n = (r == null ? void 0 : r.nodeType) === 11 && r.host ? r.host : r;
  }
  return !1;
}, $I = function(t) {
  var n, r = t == null || t.getAttribute == null || (n = t.getAttribute("contenteditable")) == null ? void 0 : n.toLowerCase();
  return r === "" || r === "true" || r === "plaintext-only";
}, fj = function(t, n, r) {
  if (ys(t))
    return [];
  var o = Array.prototype.slice.apply(t.querySelectorAll(ba));
  return n && gr.call(t, ba) && o.unshift(t), o = o.filter(r), o;
}, ka = function(t, n, r) {
  for (var o = [], s = Array.from(t); s.length; ) {
    var l = s.shift();
    if (!ys(l, !1))
      if (l.tagName === "SLOT") {
        var a = l.assignedElements(), c = a.length ? a : l.children, u = ka(c, !0, r);
        r.flatten ? o.push.apply(o, u) : o.push({
          scopeParent: l,
          candidates: u
        });
      } else {
        var f = gr.call(l, ba);
        f && r.filter(l) && (n || !t.includes(l)) && o.push(l);
        var d = l.shadowRoot || // check for an undisclosed shadow
        typeof r.getShadowRoot == "function" && r.getShadowRoot(l), h = !ys(d, !1) && (!r.shadowRootFilter || r.shadowRootFilter(l));
        if (d && h) {
          var p = ka(d === !0 ? l.children : d.children, !0, r);
          r.flatten ? o.push.apply(o, p) : o.push({
            scopeParent: l,
            candidates: p
          });
        } else
          s.unshift.apply(s, l.children);
      }
  }
  return o;
}, pj = function(t) {
  return !isNaN(parseInt(t.getAttribute("tabindex"), 10));
}, Ir = function(t) {
  if (!t)
    throw new Error("No node provided");
  return t.tabIndex < 0 && (/^(AUDIO|VIDEO|DETAILS)$/.test(t.tagName) || $I(t)) && !pj(t) ? 0 : t.tabIndex;
}, VI = function(t, n) {
  var r = Ir(t);
  return r < 0 && n && !pj(t) ? 0 : r;
}, BI = function(t, n) {
  return t.tabIndex === n.tabIndex ? t.documentOrder - n.documentOrder : t.tabIndex - n.tabIndex;
}, hj = function(t) {
  return t.tagName === "INPUT";
}, HI = function(t) {
  return hj(t) && t.type === "hidden";
}, UI = function(t) {
  var n = t.tagName === "DETAILS" && Array.prototype.slice.apply(t.children).some(function(r) {
    return r.tagName === "SUMMARY";
  });
  return n;
}, WI = function(t, n) {
  for (var r = 0; r < t.length; r++)
    if (t[r].checked && t[r].form === n)
      return t[r];
}, GI = function(t) {
  if (!t.name)
    return !0;
  var n = t.form || uj(t), r = function(a) {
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
  var s = WI(o, t.form);
  return !s || s === t;
}, KI = function(t) {
  return hj(t) && t.type === "radio";
}, XI = function(t) {
  return KI(t) && !GI(t);
}, Ag = function(t) {
  var n = t.getBoundingClientRect(), r = n.width, o = n.height;
  return r === 0 && o === 0;
}, YI = function(t, n) {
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
  var c = gr.call(t, "details>summary:first-of-type"), u = c ? t.parentElement : t;
  if (gr.call(u, "details:not([open]) *"))
    return !0;
  if (!r || r === "full" || // full-native can run this branch when it falls through in case
  // Element#checkVisibility is unsupported
  r === "full-native" || r === "legacy-full") {
    if (typeof o == "function") {
      for (var f = t; t; ) {
        var d = t.parentElement, h = uj(t);
        if (d && !d.shadowRoot && o(d) === !0)
          return Ag(t);
        t.assignedSlot ? t = t.assignedSlot : !d && h !== t.ownerDocument ? t = h.host : t = d;
      }
      t = f;
    }
    if (t.isConnected)
      return !t.getClientRects().length;
    if (r !== "legacy-full")
      return !0;
  } else if (r === "non-zero-area")
    return Ag(t);
  return !1;
}, qI = function(t) {
  if (/^(INPUT|BUTTON|SELECT|TEXTAREA)$/.test(t.tagName))
    for (var n = t.parentElement; n; ) {
      if (n.tagName === "FIELDSET" && n.disabled) {
        for (var r = 0; r < n.children.length; r++) {
          var o = n.children.item(r);
          if (o.tagName === "LEGEND")
            return gr.call(n, "fieldset[disabled] *") ? !0 : !o.contains(t);
        }
        return !0;
      }
      n = n.parentElement;
    }
  return !1;
}, Ea = function(t, n) {
  return !(n.disabled || HI(n) || YI(n, t) || // For a details element with a summary, the summary element gets the focus
  UI(n) || qI(n));
}, ff = function(t, n) {
  return !(XI(n) || Ir(n) < 0 || !Ea(t, n));
}, QI = function(t) {
  var n = parseInt(t.getAttribute("tabindex"), 10);
  return !!(isNaN(n) || n >= 0);
}, mj = function(t) {
  var n = [], r = [];
  return t.forEach(function(o, s) {
    var l = !!o.scopeParent, a = l ? o.scopeParent : o, c = VI(a, l), u = l ? mj(o.candidates) : a;
    c === 0 ? l ? n.push.apply(n, u) : n.push(a) : r.push({
      documentOrder: s,
      tabIndex: c,
      item: o,
      isScope: l,
      content: u
    });
  }), r.sort(BI).reduce(function(o, s) {
    return s.isScope ? o.push.apply(o, s.content) : o.push(s.content), o;
  }, []).concat(n);
}, ZI = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = ka([t], n.includeContainer, {
    filter: ff.bind(null, n),
    flatten: !1,
    getShadowRoot: n.getShadowRoot,
    shadowRootFilter: QI
  }) : r = fj(t, n.includeContainer, ff.bind(null, n)), mj(r);
}, JI = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = ka([t], n.includeContainer, {
    filter: Ea.bind(null, n),
    flatten: !0,
    getShadowRoot: n.getShadowRoot
  }) : r = fj(t, n.includeContainer, Ea.bind(null, n)), r;
}, fo = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return gr.call(t, ba) === !1 || dj(t) ? !1 : ff(n, t);
}, eD = /* @__PURE__ */ aj.concat("iframe:not([inert]):not([inert] *)").join(","), Cu = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return gr.call(t, eD) === !1 || dj(t) ? !1 : Ea(n, t);
};
/*!
* focus-trap 8.2.6
* @license MIT, https://github.com/focus-trap/focus-trap/blob/master/LICENSE
*/
function pf(e, t) {
  (t == null || t > e.length) && (t = e.length);
  for (var n = 0, r = Array(t); n < t; n++) r[n] = e[n];
  return r;
}
function tD(e) {
  if (Array.isArray(e)) return pf(e);
}
function Og(e, t) {
  var n = typeof Symbol < "u" && e[Symbol.iterator] || e["@@iterator"];
  if (!n) {
    if (Array.isArray(e) || (n = gj(e)) || t) {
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
function nD(e, t, n) {
  return (t = lD(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function rD(e) {
  if (typeof Symbol < "u" && e[Symbol.iterator] != null || e["@@iterator"] != null) return Array.from(e);
}
function oD() {
  throw new TypeError(`Invalid attempt to spread non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function Lg(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function zg(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? Lg(Object(n), !0).forEach(function(r) {
      nD(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : Lg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function iD(e) {
  return tD(e) || rD(e) || gj(e) || oD();
}
function sD(e, t) {
  if (typeof e != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (typeof r != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function lD(e) {
  var t = sD(e, "string");
  return typeof t == "symbol" ? t : t + "";
}
function gj(e, t) {
  if (e) {
    if (typeof e == "string") return pf(e, t);
    var n = {}.toString.call(e).slice(8, -1);
    return n === "Object" && e.constructor && (n = e.constructor.name), n === "Map" || n === "Set" ? Array.from(e) : n === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(n) ? pf(e, t) : void 0;
  }
}
var ki = /* @__PURE__ */ new WeakMap(), qn = /* @__PURE__ */ new WeakMap(), bu = function(t) {
  var n = t == null ? void 0 : t.preexistingTrap;
  if (n) {
    var r = qn.get(n);
    r === 1 ? qn.delete(n) : qn.set(n, r - 1), t.preexistingTrap = void 0;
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
}, aD = function(t) {
  return t.tagName && t.tagName.toLowerCase() === "input" && typeof t.select == "function";
}, cD = function(t) {
  return (t == null ? void 0 : t.key) === "Escape" || (t == null ? void 0 : t.key) === "Esc" || (t == null ? void 0 : t.keyCode) === 27;
}, Wi = function(t) {
  return (t == null ? void 0 : t.key) === "Tab" || (t == null ? void 0 : t.keyCode) === 9;
}, uD = function(t) {
  return Wi(t) && !t.shiftKey;
}, dD = function(t) {
  return Wi(t) && t.shiftKey;
}, $g = function(t) {
  return setTimeout(t, 0);
}, Ei = function(t) {
  for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
    r[o - 1] = arguments[o];
  return typeof t == "function" ? t.apply(void 0, r) : t;
}, pl = function(t) {
  return t.target.shadowRoot && typeof t.composedPath == "function" ? t.composedPath()[0] : t.target;
}, fD = [], pD = function(t, n) {
  var r = (n == null ? void 0 : n.document) || document, o = (n == null ? void 0 : n.trapStack) || fD, s = zg({
    returnFocusOnDeactivate: !0,
    escapeDeactivates: !0,
    delayInitialFocus: !0,
    delayReturnFocus: !0,
    isolateSubtrees: !1,
    isKeyForward: uD,
    isKeyBackward: dD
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
      var D = O.container, A = O.tabbableNodes;
      return D.contains(R) || // fall back to explicit tabbable search which will take into consideration any
      //  web components if the `tabbableOptions.getShadowRoot` option was used for
      //  the trap, enabling shadow DOM support in tabbable (`Node.contains()` doesn't
      //  look inside web components even if open)
      (L == null ? void 0 : L.includes(D)) || A.find(function(I) {
        return I === R;
      });
    });
  }, f = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : {}, L = _.hasFallback, O = L === void 0 ? !1 : L, D = _.params, A = D === void 0 ? [] : D, I = s[R];
    if (typeof I == "function" && (I = I.apply(void 0, iD(A))), I === !0 && (I = void 0), !I) {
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
  }, h = function() {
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
      var _ = ZI(R, s.tabbableOptions), L = JI(R, s.tabbableOptions), O = _.length > 0 ? _[0] : void 0, D = _.length > 0 ? _[_.length - 1] : void 0, A = L.find(function(F) {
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
        lastTabbableNode: D,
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
  }, v = function(R) {
    if (R !== !1) {
      if (R === d(r)) {
        l.mostRecentlyFocusedNode = R;
        return;
      }
      if (!R || !R.focus) {
        v(h());
        return;
      }
      R.focus({
        preventScroll: !!s.preventScroll
      }), l.mostRecentlyFocusedNode = R, aD(R) && R.select();
    }
  }, S = function(R) {
    var _ = f("setReturnFocus", {
      params: [R]
    });
    return _ || (_ === !1 ? !1 : R);
  }, j = function(R) {
    var _ = R.target, L = R.event, O = R.isBackward, D = O === void 0 ? !1 : O;
    _ = _ || pl(L), p();
    var A = null;
    if (l.tabbableGroups.length > 0) {
      var I = u(_, L), $ = I >= 0 ? l.containerGroups[I] : void 0;
      if (I < 0)
        D ? A = l.tabbableGroups[l.tabbableGroups.length - 1].lastTabbableNode : A = l.tabbableGroups[0].firstTabbableNode;
      else if (D) {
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
  }, g = function(R) {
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
  }, y = function(R) {
    var _ = pl(R), L = u(_, R) >= 0;
    if (L || _ instanceof Document)
      L && (l.mostRecentlyFocusedNode = _);
    else {
      R.stopImmediatePropagation();
      var O, D = !0;
      if (l.mostRecentlyFocusedNode)
        if (Ir(l.mostRecentlyFocusedNode) > 0) {
          var A = u(l.mostRecentlyFocusedNode), I = l.containerGroups[A].tabbableNodes;
          if (I.length > 0) {
            var $ = I.findIndex(function(F) {
              return F === l.mostRecentlyFocusedNode;
            });
            $ >= 0 && (s.isKeyForward(l.recentNavEvent) ? $ + 1 < I.length && (O = I[$ + 1], D = !1) : $ - 1 >= 0 && (O = I[$ - 1], D = !1));
          }
        } else
          l.containerGroups.some(function(F) {
            return F.tabbableNodes.some(function(V) {
              return Ir(V) > 0;
            });
          }) || (D = !1);
      else
        D = !1;
      D && (O = j({
        // move FROM the MRU node, not event-related node (which will be the node that is
        //  outside the trap causing the focus escape we're trying to fix)
        target: l.mostRecentlyFocusedNode,
        isBackward: s.isKeyBackward(l.recentNavEvent)
      })), v(O || l.mostRecentlyFocusedNode || h());
    }
    l.recentNavEvent = void 0;
  }, x = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !1;
    l.recentNavEvent = R;
    var L = j({
      event: R,
      isBackward: _
    });
    L && (Wi(R) && R.preventDefault(), v(L));
  }, C = function(R) {
    (s.isKeyForward(R) || s.isKeyBackward(R)) && x(R, s.isKeyBackward(R));
  }, b = function(R) {
    cD(R) && Ei(s.escapeDeactivates, R) !== !1 && (R.preventDefault(), a.deactivate());
  }, E = function(R) {
    var _ = pl(R);
    u(_, R) >= 0 || Ei(s.clickOutsideDeactivates, R) || Ei(s.allowOutsideClick, R) || (R.preventDefault(), R.stopImmediatePropagation());
  }, k = function() {
    if (l.active && (cn.activateTrap(o, a), !l.paused)) {
      var R;
      if (s.delayInitialFocus)
        R = new Promise(function(_) {
          l.delayInitialFocusTimer = $g(function() {
            v(h()), _();
          });
        });
      else if (v(h()), !l.active || l.paused)
        return;
      return r.addEventListener("focusin", y, !0), r.addEventListener("mousedown", g, {
        capture: !0,
        passive: !1
      }), r.addEventListener("touchstart", g, {
        capture: !0,
        passive: !1
      }), r.addEventListener("click", E, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", C, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", b), R;
    }
  }, w = function(R) {
    l.active && !l.paused && a._setSubtreeIsolation(!1), l.adjacentElements.clear(), l.alreadySilent.clear();
    var _ = /* @__PURE__ */ new Set(), L = /* @__PURE__ */ new Set(), O = Og(R), D;
    try {
      for (O.s(); !(D = O.n()).done; ) {
        var A = D.value;
        _.add(A);
        for (var I = typeof ShadowRoot < "u" && A.getRootNode() instanceof ShadowRoot, $ = A; $; ) {
          _.add($);
          var F = $.parentElement, V = [];
          F ? V = F.children : !F && I && (V = $.getRootNode().children, F = $.getRootNode().host, I = typeof ShadowRoot < "u" && F.getRootNode() instanceof ShadowRoot);
          var W = Og(V), H;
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
      return r.removeEventListener("focusin", y, !0), r.removeEventListener("mousedown", g, !0), r.removeEventListener("touchstart", g, !0), r.removeEventListener("click", E, !0), r.removeEventListener("keydown", C, !0), r.removeEventListener("keydown", b), a;
  }, N = function(R) {
    var _ = l.mostRecentlyFocusedNode;
    if (_) {
      var L = R.some(function(D) {
        var A = Array.from(D.removedNodes);
        return A.some(function(I) {
          return I === _ || typeof I.contains == "function" && I.contains(_);
        });
      });
      if (L && l.containers.some(function(D) {
        return D == null ? void 0 : D.isConnected;
      })) {
        p();
        var O = h();
        v(O);
      }
    }
  }, T = typeof window < "u" && "MutationObserver" in window ? new MutationObserver(N) : void 0, z = function() {
    T && (T.disconnect(), l.active && !l.paused && l.containers.map(function(R) {
      T.observe(R, {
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
      var L = c(R, "onActivate"), O = c(R, "onPostActivate"), D = c(R, "checkCanFocusTrap"), A = cn.getActiveTrap(o), I = !1;
      if (A && !A.paused) {
        var $;
        ($ = A._setSubtreeIsolation) === null || $ === void 0 || $.call(A, !1), I = !0, _.preexistingTrap = A, qn.set(A, (qn.get(A) || 0) + 1);
      }
      try {
        D || p(), l.active = !0, l.paused = !1, l.nodeFocusedBeforeActivation = d(r), L == null || L({
          trap: a
        });
        var F = function() {
          if (!(!l.active || l.activation !== _)) {
            D && p();
            var H = function() {
              !l.active || l.activation !== _ || (l.paused || a._setSubtreeIsolation(!0), z(), O == null || O({
                trap: a
              }));
            };
            bu(_);
            var U = k();
            U ? U.then(H) : H();
          }
        };
        if (D)
          return D(l.containers.concat()).then(F, F), this;
        F();
      } catch (W) {
        if (bu(_), A === cn.getActiveTrap(o) && I && !qn.has(A)) {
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
      var L = zg({
        onDeactivate: s.onDeactivate,
        onPostDeactivate: s.onPostDeactivate,
        checkCanReturnFocus: s.checkCanReturnFocus
      }, R);
      clearTimeout(l.delayInitialFocusTimer), l.delayInitialFocusTimer = void 0, l.unpausing = void 0, l.paused || a._setSubtreeIsolation(!1), l.alreadySilent.clear(), M(), l.active = !1, l.paused = !1, z();
      var O = l.activation, D = {};
      ki.set(r, D), cn.deactivateTrap(o, a);
      var A = (_ = l.activation) === null || _ === void 0 ? void 0 : _.preexistingTrap;
      if (bu(l.activation), !qn.has(A) && A === cn.getActiveTrap(o) && A !== null && A !== void 0 && A.active && !A.paused) {
        var I;
        (I = A._setSubtreeIsolation) === null || I === void 0 || I.call(A, !0);
      }
      var $ = c(L, "onDeactivate"), F = c(L, "onPostDeactivate"), V = c(L, "checkCanReturnFocus"), W = c(L, "delayReturnFocus"), H = c(L, "returnFocus", "returnFocusOnDeactivate");
      $ == null || $({
        trap: a
      });
      var U = function() {
        if (H && l.activation === O && ki.get(r) === D) {
          var re = S(l.nodeFocusedBeforeActivation);
          l.activation === O && ki.get(r) === D && v(re);
        }
        F == null || F({
          trap: a
        });
      }, Y = function() {
        W && H ? $g(U) : U();
      };
      return H && V ? (V(S(l.nodeFocusedBeforeActivation)).then(Y, Y), this) : (Y(), this);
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
      }), s.isolateSubtrees && w(l.containers), l.active && (p(), l.paused || a._setSubtreeIsolation(!0)), z(), this;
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
          var D = c(_, "onUnpause"), A = c(_, "onPostUnpause"), I = {};
          if (l.unpausing = I, D == null || D({
            trap: a
          }), l.unpausing !== I)
            return this;
          var $ = function() {
            if (!(!l.active || l.paused)) {
              p();
              var V = function() {
                l.unpausing === I && (qn.has(a) || a._setSubtreeIsolation(!0), z(), A == null || A({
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
function vj(e, t) {
  m.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = pD(n, {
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
function Vg({ title: e, items: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("h3", { children: e }),
    /* @__PURE__ */ i.jsx("div", { className: "cards", children: t.map((r) => /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
        /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: r.icon.length ? /* @__PURE__ */ i.jsx(oj, { nodes: r.icon }) : r.name.charAt(0) }),
        /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: r.name }),
        /* @__PURE__ */ i.jsx(
          fS,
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
function hD({ k: e, snap: t, bridge: n }) {
  const [r, o] = m.useState(""), s = e.usedBy == null ? "绑定表读取失败" : e.usedBy.length ? "已绑：" + e.usedBy.join("、") : "未绑定员工", l = t.employees.some((c) => c.id === r) ? r : t.employees[0] ? t.employees[0].id : "", a = (c) => {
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
function Bg({ preview: e, truncated: t }) {
  return e ? /* @__PURE__ */ i.jsxs("details", { className: "adv-group jc-draft-preview", children: [
    /* @__PURE__ */ i.jsx("summary", { children: "草稿内容" }),
    /* @__PURE__ */ i.jsxs("pre", { className: "jc-draft-pre", children: [
      e,
      t ? `
…（预览截断，全文在后端）` : ""
    ] })
  ] }) : null;
}
function mD({ d: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("details", { className: "adv-group jc-draft-box", open: e.open, children: [
      /* @__PURE__ */ i.jsx("summary", { children: e.live ? e.head : "待审草稿" }),
      e.live ? e.error ? /* @__PURE__ */ i.jsx(
        Cr,
        {
          className: "sub jc-mt2",
          text: "草稿队列读取失败：" + e.error,
          onRetry: () => t.onDraftRetry()
        }
      ) : e.loaded ? !e.pending.length && !e.cards.length ? /* @__PURE__ */ i.jsx(
        Ae,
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
              Bg,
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
            Bg,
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
      ] }) : /* @__PURE__ */ i.jsx(Fn, { label: "正在从后端读取…", rows: 2, className: "jc-mt2" }) : /* @__PURE__ */ i.jsx("p", { className: "sub jc-mt2", children: "原型模式未连接后端，连接后在这里审核员工自写的技能草稿。" })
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
function gD({ snap: e, bridge: t }) {
  const [n, r] = m.useState(e.q), [o, s] = m.useState("");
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
    e.tab === "skills" && e.drafts ? /* @__PURE__ */ i.jsx(mD, { d: e.drafts, bridge: t }) : null,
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
      e.skills.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.skills.map((l) => /* @__PURE__ */ i.jsx(hD, { k: l, snap: e, bridge: t }, l.id)) }) : n ? /* @__PURE__ */ i.jsx(Ae, { variant: "page", title: "没找到这个技能" }) : null,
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
        Vg,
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
        Vg,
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
        Ae,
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
function rT(e, t, n) {
  return no(e, /* @__PURE__ */ i.jsx(gD, { snap: t, bridge: n }));
}
function Hn({ title: e, err: t, children: n, acts: r }) {
  const o = m.useRef(null);
  return vj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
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
function vD({ modal: e, live: t, bridge: n }) {
  const r = e.kind === "mcp-edit" ? e.server : null, [o, s] = m.useState(""), [l, a] = m.useState(r ? r.name : ""), [c, u] = m.useState(""), [f, d] = m.useState(
    r && r.transport || "stdio"
  ), [h, p] = m.useState(r ? r.command : ""), [v, S] = m.useState(r ? r.url : ""), [j, g] = m.useState(r ? r.spaceId : ""), y = async (w) => s(await w), x = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" }), C = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), [b, E] = m.useState("");
  if (e.kind === "skill-detail") {
    const w = e.skill, M = w.usedBy == null ? "绑定表读取失败" : w.usedBy.length ? "已绑：" + w.usedBy.join("、") : "未绑定员工";
    return /* @__PURE__ */ i.jsxs(Hn, { title: w.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      x,
      w.enabled ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillDisable(w.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onSkillEnable(w.id),
          children: "启用"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillTest(w.id),
          children: "测试"
        }
      ),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => {
        E("正在读取审计记录…"), n.onSkillAudit(w.id).then(E);
      }, children: "审计记录" })
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: w.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        "风险：",
        w.riskLabel || "未知",
        " · ",
        w.enabled ? "已启用" : "已停用",
        " · ",
        w.executionAllowed ? "可运行（已授权）" : "不可直接运行"
      ] }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        M,
        w.permissions.length ? " · 权限：" + w.permissions.join("、") : "",
        w.riskNote ? " · " + w.riskNote : ""
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: "技能脚本不在此直接运行：首跑走审批，批准后才执行。" }),
      b && b.split(`
`).map((N, T) => /* @__PURE__ */ i.jsx("p", { children: N }, T))
    ] });
  }
  if (e.kind === "library-detail") {
    const w = e.item;
    return /* @__PURE__ */ i.jsxs(Hn, { title: w.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      x,
      !w.installed || w.updateAvailable ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onLibraryInstall(w.name),
          children: w.installed ? "更新" : "安装"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: w.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        w.version ? "版本 " + w.version + " · " : "",
        w.installed ? "已安装" : "未安装",
        w.updateAvailable ? " · 有更新" : ""
      ] }),
      /* @__PURE__ */ i.jsx("p", { children: "安装后未启用，首跑须你批准。" })
    ] });
  }
  if (e.kind === "tool-detail") {
    const w = e.tool;
    return /* @__PURE__ */ i.jsxs(Hn, { title: w.name + " · 工具详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      x,
      w.available ? w.enabled ? /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onToolDisable(w.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onToolEnable(w.id),
          children: "启用"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ i.jsx("p", { children: w.description }),
      /* @__PURE__ */ i.jsxs("p", { children: [
        w.grade,
        " 档 · ",
        w.riskLabel,
        " · ",
        w.available ? w.enabled ? "已启用" : "已停用" : "暂未开放"
      ] }),
      !w.available && w.unavailableReason ? /* @__PURE__ */ i.jsx("p", { children: w.unavailableReason }) : null,
      w.permission ? /* @__PURE__ */ i.jsx("p", { children: w.permission }) : null
    ] });
  }
  if (e.kind === "skill-add")
    return /* @__PURE__ */ i.jsxs(Hn, { title: "新建技能", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      C,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void y(n.onSkillAddSave(l, c)),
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
          onChange: (w) => a(w.target.value)
        }
      ),
      /* @__PURE__ */ i.jsx("label", { children: "说明" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          "aria-label": "说明",
          type: "text",
          value: c,
          onChange: (w) => u(w.target.value)
        }
      )
    ] });
  if (e.kind === "skill-enable-confirm")
    return /* @__PURE__ */ i.jsx(
      Hn,
      {
        title: "确认启用" + e.riskLabel + "技能",
        err: o,
        acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          C,
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "btn-p",
              onClick: () => void y(n.onSkillEnableConfirm(e.id)),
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
    return /* @__PURE__ */ i.jsx(Hn, { title: "确认启用 C 档工具", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      C,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void y(n.onToolEnableConfirm(e.id)),
          children: "我确认，启用"
        }
      )
    ] }), children: /* @__PURE__ */ i.jsxs("p", { children: [
      "「",
      e.name,
      "」可操控电脑或看屏幕。确认后下一句话生效。"
    ] }) });
  if (e.kind === "mcp-delete")
    return /* @__PURE__ */ i.jsx(Hn, { title: "删除 MCP 服务", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      C,
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void y(n.onMcpDeleteConfirm(e.name)),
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
    Hn,
    {
      title: r ? "编辑 MCP 服务" : "添加 MCP 服务",
      err: o,
      acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        C,
        /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => void y(r ? n.onMcpEditSave(
          r.name,
          { transport: f, command: h, url: v, spaceId: j }
        ) : n.onMcpAddSave({ name: l, transport: f, command: h, url: v, spaceId: j })), children: r ? "保存" : "添加" })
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
            onChange: (w) => a(w.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx("label", { children: "方式" }),
        /* @__PURE__ */ i.jsxs(ee, { value: f, onValueChange: (w) => d(w), "aria-label": "传输方式", children: [
          /* @__PURE__ */ i.jsx("option", { value: "stdio", children: "本机命令" }),
          /* @__PURE__ */ i.jsx("option", { value: "http", children: "网络地址" })
        ] }),
        /* @__PURE__ */ i.jsx("label", { children: "命令（本机方式）" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "命令（本机方式）",
            type: "text",
            value: h,
            onChange: (w) => p(w.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx("label", { children: "地址（网络方式）" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "地址（网络方式）",
            type: "text",
            value: v,
            onChange: (w) => S(w.target.value)
          }
        ),
        k.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx("label", { children: "绑定空间（可选）" }),
          /* @__PURE__ */ i.jsxs(ee, { value: j, onValueChange: (w) => g(w), searchable: !0, "aria-label": "绑定空间", children: [
            /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（机主专用）" }),
            k.map((w) => /* @__PURE__ */ i.jsx("option", { value: w.spaceId, children: w.name }, w.spaceId))
          ] })
        ] }) : null
      ]
    }
  );
}
function oT(e, t, n, r) {
  const o = jr(e);
  return o.render(/* @__PURE__ */ i.jsx(vD, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function yD({ row: e, bridge: t }) {
  const [n, r] = m.useState(e.ownSpaceId || "");
  return /* @__PURE__ */ i.jsxs("div", { className: "app-card jc-apps-row", "data-app-id": e.id, children: [
    /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: e.icon.length ? /* @__PURE__ */ i.jsx(oj, { nodes: e.icon }) : e.name.charAt(0) }),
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
function xD({ snap: e, bridge: t }) {
  const [n, r] = m.useState(e.q);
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
      /* @__PURE__ */ i.jsx("div", { className: "jc-apps-grid", children: o.rows.map((s) => /* @__PURE__ */ i.jsx(yD, { row: s, bridge: t }, o.key + ":" + s.id)) })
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
function iT(e, t, n) {
  return no(e, /* @__PURE__ */ i.jsx(xD, { snap: t, bridge: n }));
}
function sT(e, t) {
  return no(e, /* @__PURE__ */ i.jsx(
    Cr,
    {
      variant: "page",
      title: "连接应用没打开",
      text: "请点下面重试。",
      onRetry: () => t.onRetry()
    }
  ));
}
function Ri({ title: e, err: t, children: n, acts: r }) {
  const o = m.useRef(null);
  return vj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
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
function wD({ modal: e, live: t, bridge: n }) {
  const [r, o] = m.useState(""), [s, l] = m.useState(
    e.kind === "add" && e.services[0] ? e.services[0].id : ""
  ), [a, c] = m.useState(""), [u, f] = m.useState(""), [d, h] = m.useState(""), [p, v] = m.useState(""), [S, j] = m.useState(
    e.kind === "detail" && e.spaces[0] ? e.spaces[0].spaceId : ""
  ), [g, y] = m.useState("read"), [x, C] = m.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [b, E] = m.useState("*"), [k, w] = m.useState("read"), [M, N] = m.useState("allow"), [T, z] = m.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [P, R] = m.useState("read"), [_, L] = m.useState(""), O = async (I) => o(await I), D = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), A = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" });
  return e.kind === "add" ? /* @__PURE__ */ i.jsxs(Ri, { title: "添加连接账号", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    D,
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
    /* @__PURE__ */ i.jsxs(ee, { value: d, onValueChange: (I) => h(I), searchable: !0, "aria-label": "绑定空间", children: [
      /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（未隔离）" }),
      e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId))
    ] })
  ] }) : e.kind === "key" ? /* @__PURE__ */ i.jsxs(Ri, { title: "连接 Key · " + e.title, err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    D,
    /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => {
      const I = p;
      v(""), O(n.onKeySave(e.id, I));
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
        onChange: (I) => v(I.target.value)
      }
    )
  ] }) : e.kind === "revoke" ? /* @__PURE__ */ i.jsx(Ri, { title: "撤销连接", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    D,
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
      /* @__PURE__ */ i.jsx(ee, { value: S, onValueChange: (I) => j(I), searchable: !0, "aria-label": "空间", children: e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId)) }),
      /* @__PURE__ */ i.jsx("label", { children: "上限" }),
      /* @__PURE__ */ i.jsxs(ee, { value: g, onValueChange: (I) => y(I), "aria-label": "最高权限", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "可写" }),
        /* @__PURE__ */ i.jsx("option", { value: "none", children: "禁止" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantSpace(e.id, S, g)
      ), children: "保存空间授权" })
    ] }) : /* @__PURE__ */ i.jsx("p", { children: "先建空间再授权。" }),
    /* @__PURE__ */ i.jsx("h4", { children: "员工授权（第三级勾选）" }),
    e.toolGrants.length ? e.toolGrants.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) : /* @__PURE__ */ i.jsx("p", { children: "暂无员工授权（没勾选的员工不能用）" }),
    e.employees.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(ee, { value: x, onValueChange: (I) => C(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ i.jsx("label", { children: "工具 ID（* 为全部）" }),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          "aria-label": "工具 ID（* 为全部）",
          type: "text",
          value: b,
          onChange: (I) => E(I.target.value)
        }
      ),
      /* @__PURE__ */ i.jsx("label", { children: "读写" }),
      /* @__PURE__ */ i.jsxs(ee, { value: k, onValueChange: (I) => w(I), "aria-label": "访问级别", children: [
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
        n.onGrantTool(e.id, x, b, k, M)
      ), children: "保存员工授权" }),
      /* @__PURE__ */ i.jsx("h4", { children: "试一下能不能用" }),
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(ee, { value: T, onValueChange: (I) => z(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ i.jsx("label", { children: "操作" }),
      /* @__PURE__ */ i.jsxs(ee, { value: P, onValueChange: (I) => R(I), "aria-label": "操作", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "写" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => {
        n.onAuthorize(e.id, T, P).then(L);
      }, children: "裁定" }),
      /* @__PURE__ */ i.jsx("p", { children: _ })
    ] }) : /* @__PURE__ */ i.jsx("p", { children: "先创建员工再勾选授权。" })
  ] });
}
function lT(e, t, n, r) {
  const o = jr(e);
  return o.render(/* @__PURE__ */ i.jsx(wD, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function SD(e, t) {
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
function zl({ id: e, label: t, value: n, spaces: r, onChange: o }) {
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
function jD({ p: e, snap: t, bridge: n }) {
  const [r, o] = m.useState(e.spaceId);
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
          /* @__PURE__ */ i.jsx(zl, { label: "供应商归属空间", value: r, spaces: t.spaces, onChange: o })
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
function CD({ snap: e, bridge: t }) {
  var M;
  const [n, r] = m.useState("choose"), o = (N) => r((T) => SD(T, N)), s = n === "discovering" || n === "submitting" || n === "oauth-starting", [l, a] = m.useState(e.defaultSpaceId), [c, u] = m.useState(""), [f, d] = m.useState(""), [h, p] = m.useState(!1), [v, S] = m.useState({
    name: "",
    authorizationUrl: "",
    tokenUrl: "",
    clientId: "",
    scopes: "",
    issuer: "",
    baseUrl: "",
    protocol: "openai_chat",
    spaceId: e.defaultSpaceId
  }), j = (N) => (T) => S((z) => ({ ...z, [N]: T.target.value })), [g, y] = m.useState({
    type: ((M = e.providerTypes[0]) == null ? void 0 : M[0]) ?? "openai",
    name: "",
    baseUrl: "",
    protocol: "openai-compatible",
    apiKey: "",
    modelId: "",
    spaceId: e.defaultSpaceId
  }), [x, C] = m.useState(null), b = m.useRef(0);
  async function E() {
    if (s) return;
    o("discover");
    const N = ++b.current, T = { ...g };
    y((z) => ({ ...z, apiKey: "", keyPresent: z.keyPresent || !!T.apiKey.trim() }));
    try {
      const z = await t.onDiscoverKey(T);
      if (N !== b.current) return;
      C(z), o(z.error ? "fail" : "discovered");
    } catch (z) {
      if (N !== b.current) return;
      C({ models: [], error: String((z == null ? void 0 : z.message) ?? z) }), o("fail");
    }
  }
  async function k() {
    if (s) return;
    o("submit");
    const N = { ...g };
    y((T) => ({ ...T, apiKey: "" }));
    try {
      await t.onAddProvider(N), C(null), o("succeed");
    } catch {
      o("fail");
    }
  }
  async function w() {
    try {
      const N = await t.onOidcFill(v.issuer.trim());
      S((T) => ({
        ...T,
        authorizationUrl: N.authorizationUrl,
        tokenUrl: N.tokenUrl,
        scopes: T.scopes.trim() ? T.scopes : N.scopes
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
      /* @__PURE__ */ i.jsx("div", { className: "sub-grid", children: e.subs.map(({ name: N, supported: T }) => /* @__PURE__ */ i.jsxs(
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
            /* @__PURE__ */ i.jsx("small", { children: e.live ? T === null ? "正在读取订阅入口…" : T ? "官方授权 · 授权后自动回本页" : "后端未提供入口（无可用应用 ID）· 先用 API Key" : "官方授权 · 连接后端后可用" })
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
            /* @__PURE__ */ i.jsx(zl, { label: "订阅归属空间", value: l, spaces: e.spaces, onChange: a }),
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
      h && /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "订阅名称" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "订阅名称", placeholder: "例如：某供应商订阅", value: v.name, onChange: j("name") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "授权地址（Authorization URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "授权地址（Authorization URL）", placeholder: "https://…/oauth/authorize", value: v.authorizationUrl, onChange: j("authorizationUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Token 地址（Token URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Token 地址（Token URL）", placeholder: "https://…/oauth/token", value: v.tokenUrl, onChange: j("tokenUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "应用编号" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "应用编号", autoComplete: "off", placeholder: "供应商官方发放的 应用编号", value: v.clientId, onChange: j("clientId") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Scopes（空格分隔）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Scopes（空格分隔）", placeholder: "例如：openid profile model.read", value: v.scopes, onChange: j("scopes") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "自动识别地址（OIDC Issuer，可选）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "自动识别地址（OIDC Issuer，可选）", placeholder: "https://…（issuer 根地址）", value: v.issuer, onChange: j("issuer") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型接口地址（接口地址，授权后发现模型用）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "模型接口地址（接口地址，授权后发现模型用）", placeholder: "https://api.example.com/v1", value: v.baseUrl, onChange: j("baseUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型协议" }),
            /* @__PURE__ */ i.jsxs(ee, { value: v.protocol, onValueChange: (N) => S((T) => ({ ...T, protocol: N })), "aria-label": "协议", children: [
              /* @__PURE__ */ i.jsx("option", { value: "openai_chat", children: "OpenAI 兼容" }),
              /* @__PURE__ */ i.jsx("option", { value: "anthropic_messages", children: "Anthropic" }),
              /* @__PURE__ */ i.jsx("option", { value: "gemini_generate", children: "Gemini" })
            ] })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
            /* @__PURE__ */ i.jsx(
              zl,
              {
                label: "供应商归属空间",
                value: v.spaceId,
                spaces: e.spaces,
                onChange: (N) => S((T) => ({ ...T, spaceId: N }))
              }
            ),
            /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
          ] })
        ] }),
        /* @__PURE__ */ i.jsxs("div", { className: "mh-actions", children: [
          /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", onClick: () => void w(), children: "从自动识别地址填" }),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              className: "chip disc-btn",
              disabled: s,
              onClick: () => {
                o("oauth"), t.onCustomSub({ ...v }), o("reset");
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
              value: g.type,
              onValueChange: (N) => {
                b.current++, C(null), y((T) => ({ ...T, type: N, apiKey: "", keyPresent: !1 })), o("reset");
              },
              searchable: !0,
              "aria-label": "供应商类型",
              children: e.providerTypes.map(([N, T]) => /* @__PURE__ */ i.jsx("option", { value: N, children: T }, N))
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
              value: g.name,
              onChange: (N) => y((T) => ({ ...T, name: N.target.value }))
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
                value: g.baseUrl,
                onChange: (N) => y((T) => ({ ...T, baseUrl: N.target.value }))
              }
            )
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "协议" }),
            /* @__PURE__ */ i.jsxs(ee, { value: g.protocol, onValueChange: (N) => y((T) => ({ ...T, protocol: N })), "aria-label": "协议", children: [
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
              value: g.apiKey,
              onChange: (N) => y((T) => ({ ...T, apiKey: N.target.value }))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
          /* @__PURE__ */ i.jsx(
            zl,
            {
              label: "供应商归属空间",
              value: g.spaceId,
              spaces: e.spaces,
              onChange: (N) => y((T) => ({ ...T, spaceId: N }))
            }
          ),
          /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void E(), children: n === "discovering" ? "正在查询可用模型…" : "获取可用模型" }) }),
      x && /* @__PURE__ */ i.jsx("div", { children: x.error ? /* @__PURE__ */ i.jsx("div", { className: "mh-err", children: x.error }) : x.note ? /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: x.note }) : x.models.map((N) => /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "disc-item",
          "aria-pressed": g.modelId === N,
          onClick: () => y((T) => ({ ...T, modelId: N })),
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
            value: g.modelId,
            onChange: (N) => y((T) => ({ ...T, modelId: N.target.value }))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void k(), children: n === "submitting" ? "添加中…" : "添加供应商" }) })
    ] }),
    e.providers.map((N) => /* @__PURE__ */ i.jsx(jD, { p: N, snap: e, bridge: t }, N.id))
  ] });
}
function aT(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(CD, { snap: t, bridge: n }));
}
function Ra(e, t, n, r) {
  const o = (s) => s !== 0 && Math.abs(s) < 0.01 ? "$" + s.toFixed(4) : e.formatCents(Math.round(s * 100));
  return t == null ? "未知价" + (r ? "（已知 " + o(r) + "）" : "") : o(t) + (n === !1 ? "（已知部分）" : "");
}
const bD = {
  display: "flex",
  justifyContent: "space-between",
  gap: "var(--sp-3)",
  padding: "var(--spx-6) 0",
  borderBottom: "1px solid var(--line)",
  fontSize: "var(--fs-13)"
};
function tt({ a: e, b: t }) {
  return /* @__PURE__ */ i.jsxs("div", { style: bD, children: [
    /* @__PURE__ */ i.jsx("span", { children: e }),
    /* @__PURE__ */ i.jsx("b", { children: t })
  ] });
}
const kD = (e) => Number(e || 0).toLocaleString("zh-CN");
function ED({ title: e, rows: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: e }),
    /* @__PURE__ */ i.jsx(
      Zp,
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
            cell: ({ getValue: r }) => kD(Number(r() || 0))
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
            cell: ({ row: r }) => Ra(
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
const po = (e) => e.cost != null ? e.cost : e.costKnown ?? null, Hg = (e) => e.split(" · ")[0], RD = {
  position: "absolute",
  width: 1,
  height: 1,
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap"
};
function ku({ title: e, rows: t, bridge: n, daily: r }) {
  const o = q.useRef(null), [s, l] = q.useState(""), [a, c] = q.useState(!1), u = t.some((g) => po(g) != null), f = r ? t : [...t].sort(
    (g, y) => u ? (po(y) ?? -1) - (po(g) ?? -1) : y.tokens - g.tokens
  ), d = r ? f : f.slice(0, 10), h = t.filter((g) => po(g) == null).length, p = t.some((g) => g.cost == null && g.costKnown != null), v = (g) => u ? Ra(n, g.cost, g.costComplete, g.costKnown) : n.formatTokens(g.tokens) + " Token", S = u ? "柱为已知费用" + (h ? "；" + h + " 项未定价，图中留空不按 0" : "") + (p ? "；含未定价的只画已知部分" : "") : "费用未定价（未知，不按 0），改按 Token 显示", j = d.map((g) => g.label + "|" + (u ? po(g) : g.tokens)).join(";");
  return q.useEffect(() => {
    const g = o.current;
    if (!g || !d.length) return;
    let y = !1, x = null, C = null;
    return import("./uPlot.esm-B2xbhHIO.js").then((b) => {
      if (y || !o.current) return;
      const E = b.default, k = getComputedStyle(document.documentElement), w = (z, P) => k.getPropertyValue(z).trim() || P, M = d.map((z, P) => {
        if (!r) return P;
        const R = Date.parse(Hg(z.label));
        return Number.isNaN(R) ? P : R / 1e3;
      }), N = d.map((z) => u ? po(z) : z.tokens), T = 180;
      x = new E({
        width: Math.max(240, g.clientWidth),
        height: T,
        legend: { show: !1 },
        cursor: { points: { show: !1 } },
        scales: { x: r ? { time: !0 } : { time: !1, range: [-0.6, Math.max(0.4, d.length - 0.4)] }, y: { range: (z, P, R) => [0, R > 0 ? R * 1.15 : 1] } },
        axes: [
          {
            stroke: w("--ink2", "#5c5648"),
            grid: { show: !1 },
            space: r ? 64 : 48,
            font: "11px system-ui, sans-serif",
            values: (z, P) => {
              const R = /* @__PURE__ */ new Set();
              return P.map((_) => {
                if (r) {
                  const D = new Date(_ * 1e3), A = D.getMonth() + 1 + "-" + D.getDate();
                  return R.has(A) ? "" : (R.add(A), A);
                }
                const L = d[Math.round(_)];
                if (!L || Math.abs(_ - Math.round(_)) > 0.01) return "";
                const O = Hg(L.label);
                return O.length > 10 ? O.slice(0, 10) + "…" : O;
              });
            }
          },
          {
            stroke: w("--ink2", "#5c5648"),
            grid: { stroke: w("--line", "#e6ddc9"), width: 1 },
            font: "11px system-ui, sans-serif",
            size: 56,
            values: (z, P) => P.map((R) => u ? R !== 0 && Math.abs(R) < 0.01 ? "$" + R.toFixed(3) : n.formatCents(Math.round(R * 100)) : n.formatTokens(R))
          }
        ],
        series: [{}, {
          label: e,
          stroke: w("--amber", "#9d5a17"),
          fill: w("--amber2", "#e8a04c"),
          width: 1,
          points: { show: !1 },
          paths: E.paths.bars({ size: [0.62, 48] })
        }],
        hooks: {
          setCursor: [(z) => {
            const P = z.cursor.idx, R = P == null ? null : d[P];
            l(R ? R.label + "：" + v(R) : "");
          }]
        }
      }, [M, N], g), C = new ResizeObserver(() => {
        x && g.clientWidth > 0 && x.setSize({ width: g.clientWidth, height: T });
      }), C.observe(g);
    }).catch(() => {
      y || c(!0);
    }), () => {
      y = !0, C == null || C.disconnect(), x == null || x.destroy();
    };
  }, [j]), t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
      e,
      u ? "（费用）" : "（Token）"
    ] }),
    a ? d.map((g, y) => /* @__PURE__ */ i.jsx(tt, { a: g.label, b: v(g) }, y)) : /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: o,
        className: "usage-chart",
        role: "img",
        "aria-label": e + "柱状图，" + S,
        style: { marginTop: 8 }
      }
    ),
    /* @__PURE__ */ i.jsxs("p", { style: { fontSize: 12, color: "var(--ink2)", marginTop: 6 }, children: [
      s || S,
      !r && f.length > d.length ? "；只画前 " + d.length + " 项，共 " + f.length + " 项" : ""
    ] }),
    /* @__PURE__ */ i.jsx("ul", { style: RD, children: f.map((g, y) => /* @__PURE__ */ i.jsxs("li", { children: [
      g.label,
      "：",
      v(g)
    ] }, y)) })
  ] }) : null;
}
function yj({ snap: e, bridge: t }) {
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
function Ug({ snap: e, bridge: t, withSoft: n }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(
      Ae,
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
      n && /* @__PURE__ */ i.jsx(yj, { snap: e, bridge: t })
    ] })
  ] });
}
function ND({ snap: e, bridge: t }) {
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
      Cr,
      {
        text: e.err,
        onRetry: () => t.onRefresh(),
        retryLabel: "重试读取"
      }
    ),
    e.live ? e.loading && !r ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取真实用量…" }) : r ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      !r.calls && /* @__PURE__ */ i.jsx(
        Ae,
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
          /* @__PURE__ */ i.jsx("div", { className: "big", style: { fontSize: "var(--fs-22)" }, children: Ra(t, r.cost, r.costComplete, r.costKnown) }),
          /* @__PURE__ */ i.jsx("p", { children: r.costComplete ? "已全部定价" : "未定价模型：" + (r.unknownModels.join("、") || "未知") + "，费用不完整" })
        ] }),
        /* @__PURE__ */ i.jsx(yj, { snap: e, bridge: t })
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
      /* @__PURE__ */ i.jsx(ku, { title: "按模型", rows: r.byModel, bridge: t }),
      /* @__PURE__ */ i.jsx(ku, { title: "按员工", rows: r.byBot, bridge: t }),
      /* @__PURE__ */ i.jsx(ED, { title: "按任务/会话", rows: r.byTask, bridge: t }),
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
        /* @__PURE__ */ i.jsx(ku, { title: "按日", rows: e.rep.daily, bridge: t, daily: !0 })
      ] }),
      ((l = e.policy) == null ? void 0 : l.ownerCap) && /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "后端每月总上限（硬上限）" }),
        /* @__PURE__ */ i.jsx(tt, { a: "上限", b: e.policy.ownerCap.capUsd == null ? "未设置" : "$" + e.policy.ownerCap.capUsd }),
        /* @__PURE__ */ i.jsx(tt, { a: "本月已花", b: Ra(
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
    ] }) : /* @__PURE__ */ i.jsx(Ug, { snap: e, bridge: t, withSoft: !0 }) : /* @__PURE__ */ i.jsx(Ug, { snap: e, bridge: t, withSoft: !0 })
  ] });
}
function cT(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(ND, { snap: t, bridge: n }));
}
function PD({ snap: e, bridge: t }) {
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
function uT(e, t, n) {
  return no(e.id, /* @__PURE__ */ i.jsx(PD, { snap: t, bridge: n }));
}
function _D(e) {
  const t = [], n = /* @__PURE__ */ new Set();
  for (const r of e || [])
    for (const o of r.items || []) {
      if (o == null) continue;
      let s = "", l = "", a = "", c = null;
      if (typeof o == "string")
        s = o, /^https?:\/\//.test(o) ? l = o : a = o;
      else if (typeof o == "object") {
        const h = o;
        s = String(h.name || h.title || h.path || h.file || h.url || "成果"), l = String(
          h.url || h.href || (/^https?:\/\//.test(String(h.path || "")) ? h.path : "") || ""
        ), a = l ? "" : String(h.path || h.file || "");
        const p = h.size != null ? h.size : h.bytes;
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
const xj = {
  image: "图片",
  text: "文本",
  pdf: "PDF",
  sheet: "表格",
  csv: "CSV 表格",
  link: "链接",
  other: "文件"
};
let hl = null;
function ID() {
  return hl || (hl = import(new URL("assets/file-preview.js", document.baseURI).href).catch((t) => {
    throw hl = null, t;
  })), hl;
}
function DD({ preview: e }) {
  const t = q.useRef(null), n = q.useRef(null), [r, o] = q.useState(""), s = q.useRef(e);
  return s.current = e, q.useEffect(() => {
    let l = !0;
    return ID().then((a) => {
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
const Eu = 8e3;
function TD(e = window.location) {
  const t = "/ui2/", n = e.pathname.indexOf(t);
  return n >= 0 ? e.pathname.slice(0, n + t.length) + "assets/monaco.js" : e.pathname.endsWith("/ui2") ? e.pathname + "/assets/monaco.js" : new URL("assets/monaco.js", e.href).href;
}
function MD({
  preview: e,
  bridge: t
}) {
  const n = q.useRef(null), r = q.useRef(null), [o, s] = q.useState(
    "loading"
  ), [l, a] = q.useState(!1), [c, u] = q.useState(!1), [f, d] = q.useState(""), h = !!e.writable && !!e.sha256, p = e.content.length > Eu;
  q.useEffect(() => {
    let S = !1, j = null;
    return s("loading"), a(!1), d(""), import(
      /* @vite-ignore */
      TD()
    ).then((g) => S || !n.current ? null : g.mount(
      n.current,
      {
        name: e.name,
        path: e.path,
        content: e.content
      },
      h ? {
        onSave: (y) => t.onSavePreview(y),
        onDirtyChange: (y) => {
          a(y), y && d("");
        },
        onError: (y) => d("保存失败：" + y)
      } : {}
    )).then((g) => {
      if (S) {
        g == null || g.dispose();
        return;
      }
      j = g, r.current = g, g && s("ready");
    }).catch(() => {
      S || s("failed");
    }), () => {
      S = !0, j == null || j.dispose(), r.current === j && (r.current = null);
    };
  }, [e.name, e.path, e.content, h]);
  const v = () => {
    const S = r.current;
    !S || c || (u(!0), d(""), S.save().then((j) => {
      j && d("已保存到服务端文件。");
    }).catch(
      (j) => d(
        "保存失败：" + (j instanceof Error ? j.message : String(j))
      )
    ).then(() => u(!1)));
  };
  return o === "failed" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("div", { className: "bc-term-out", children: p ? e.content.slice(0, Eu) : e.content }),
    /* @__PURE__ */ i.jsxs("div", { className: "bc-note", children: [
      "代码编辑器加载失败，已显示纯文本预览",
      p ? `（前 ${Eu} 字，完整内容请下载）` : "",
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
      o === "loading" ? "正在加载代码编辑器…" : h ? l ? "有未保存修改：点「保存」或按 Ctrl+S 原地保存到服务端文件（保存前服务端会核对文件未被他人改动）。" : "可编辑：修改后点「保存」或按 Ctrl+S 原地保存到服务端文件。" : "只读预览：当前账号对这个文件只有读权限（只读成员或他人空间），修改请下载后处理。",
      f ? " " + f : ""
    ] }),
    h && o === "ready" && /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", disabled: !l || c, onClick: v, children: c ? "保存中…" : "保存" }) })
  ] });
}
function FD({
  preview: e,
  bridge: t
}) {
  return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
    /* @__PURE__ */ i.jsx("b", { children: e.name }),
    /* @__PURE__ */ i.jsxs("small", { children: [
      xj[e.kind],
      t.formatBytes(e.size) ? " · " + t.formatBytes(e.size) : "",
      e.path ? " · " + e.path : ""
    ] }),
    e.loading ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取预览…", rows: 2, className: "bc-note" }) : e.error ? /* @__PURE__ */ i.jsx(Cr, { className: "bc-err", text: e.error }) : e.kind === "image" && e.blobUrl ? /* @__PURE__ */ i.jsx("img", { className: "frame", alt: e.name, src: e.blobUrl }) : (e.kind === "pdf" || e.kind === "sheet" || e.kind === "csv") && e.blobUrl ? /* @__PURE__ */ i.jsx(DD, { preview: e }) : e.content || e.kind === "text" ? /* @__PURE__ */ i.jsx(MD, { preview: e, bridge: t }) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "后端未返回可预览内容，可下载查看。" }),
    /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onClosePreview(), children: "关闭预览" }) })
  ] });
}
function AD({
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
    t.open && (e ? t.loading && !t.loaded ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取回收站…", rows: 2, className: "bc-note" }) : t.error ? /* @__PURE__ */ i.jsx(
      Cr,
      {
        className: "bc-err",
        text: t.error,
        onRetry: () => n.onTrashRefresh()
      }
    ) : t.entries.length === 0 ? /* @__PURE__ */ i.jsx(
      Ae,
      {
        className: "bc-note",
        text: "回收站是空的。删除经审批执行后，文件会先移进回收站，可在这里恢复到原位置。"
      }
    ) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      t.entries.map((a) => {
        const c = a.path.split("/").filter(Boolean).pop() || a.path, u = n.formatDateTime(a.deletedAt), f = t.restoringId === a.backupId, d = t.purgingId === a.backupId, h = r === "restore:" + a.backupId, p = r === "purge:" + a.backupId;
        return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
          /* @__PURE__ */ i.jsx("b", { children: c }),
          /* @__PURE__ */ i.jsxs("small", { children: [
            a.kind || "文件",
            a.path ? " · " + a.path : "",
            a.deletedBy ? " · 删除人：" + a.deletedBy : "",
            u ? " · " + u : ""
          ] }),
          /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: h ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
function OD({
  snap: e,
  bridge: t
}) {
  const n = _D(e.sources);
  return /* @__PURE__ */ i.jsxs("section", { className: "bc-sec", "data-bc-zone": "results", children: [
    /* @__PURE__ */ i.jsx("h4", { children: "成果" }),
    e.live ? e.loading && n.length === 0 ? /* @__PURE__ */ i.jsx(Fn, { label: "正在读取成果…", rows: 2, className: "bc-note" }) : n.length === 0 ? /* @__PURE__ */ i.jsx(
      Ae,
      {
        className: "bc-note",
        text: "还没有成果。任务产出的文件会沉淀在这里。"
      }
    ) : n.map((r, o) => /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
      /* @__PURE__ */ i.jsx("b", { children: r.name }),
      /* @__PURE__ */ i.jsxs("small", { children: [
        xj[r.kind],
        t.formatBytes(r.size) ? " · " + t.formatBytes(r.size) : "",
        " · 来自：" + r.from
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: r.url ? /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onOpen(r), children: "打开链接" }) : r.path ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onView(r), children: "查看" }),
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onDownload(r), children: "下载" })
      ] }) : /* @__PURE__ */ i.jsx("span", { className: "bc-note", children: "后端未给可打开链接或文件路径" }) })
    ] }, r.name + "|" + r.path + "|" + r.url + "|" + o)) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "未连接后端，成果连接后显示。" }),
    e.error && /* @__PURE__ */ i.jsx("div", { className: "bc-err", role: "alert", children: e.error }),
    e.preview && /* @__PURE__ */ i.jsx(FD, { preview: e.preview, bridge: t }),
    /* @__PURE__ */ i.jsx(AD, { live: e.live, trash: e.trash, bridge: t })
  ] });
}
const Ru = /* @__PURE__ */ new Map();
function dT(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = Ru.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    Ru.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = jr(r), o._jcEl = r, Ru.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(OD, { snap: t, bridge: n })), !0;
}
const wj = ["pending", "pending_assignment", "running", "reviewing"], ch = [
  ["", "全部"],
  ["pending_assignment", "待指派"],
  ["pending", "待执行"],
  ["running", "执行中"],
  ["reviewing", "复核中"],
  ["completed", "已完成"],
  ["failed", "失败"],
  ["cancelled", "已取消"]
], LD = [
  ["priority", "重要先做"],
  ["newest", "最新创建"],
  ["oldest", "最早创建"],
  ["updated", "最近更新"],
  ["title", "按标题"]
];
function zD({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务状态筛选", children: [
    ch.map(([n, r]) => /* @__PURE__ */ i.jsx(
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
        children: LD.map(([n, r]) => /* @__PURE__ */ i.jsx("option", { value: n, children: r }, n))
      }
    )
  ] });
}
function $D({ snap: e, bridge: t }) {
  const [n, r] = m.useState(""), [o, s] = m.useState(""), [l, a] = m.useState(!1);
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
function VD({ snap: e, bridge: t }) {
  const [n, r] = m.useState(""), o = e.market;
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
const hf = {
  pending_assignment: ["pending", "cancelled"],
  pending: ["pending_assignment", "cancelled"],
  running: ["cancelled"],
  reviewing: ["cancelled"],
  failed: [],
  completed: [],
  cancelled: []
}, $l = ["pending_assignment", "pending", "failed"], Oo = Object.fromEntries(
  ch.filter(([e]) => e)
);
function BD({
  employee: e
}) {
  const { isOver: t, setNodeRef: n } = ah({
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
function HD({
  task: e,
  snap: t,
  pending: n,
  onReassign: r,
  onSetStatus: o
}) {
  const s = (hf[e.status] || []).length > 0 || $l.includes(e.status), { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = ZS({
    id: "task:" + e.id,
    data: { kind: "task", taskId: e.id },
    disabled: !s || n
  }), f = hf[e.status] || [];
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
        ($l.includes(e.status) || f.length > 0) && /* @__PURE__ */ i.jsxs("div", { className: "dnd-card-acts", children: [
          $l.includes(e.status) && t.employees.length > 0 && /* @__PURE__ */ i.jsxs(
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
function UD({
  status: e,
  tasks: t,
  snap: n,
  pendingIds: r,
  onReassign: o,
  onSetStatus: s
}) {
  const l = ["pending_assignment", "pending", "cancelled"].includes(e), { isOver: a, setNodeRef: c } = ah({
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
          HD,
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
function WD({ snap: e, bridge: t }) {
  const n = ej(), [r, o] = m.useState({}), [s, l] = m.useState(/* @__PURE__ */ new Set()), [a, c] = m.useState(""), [u, f] = m.useState(""), d = e.tasks.map((x) => {
    const C = r[x.id];
    return C ? {
      ...x,
      status: C.status ?? x.status,
      statusLabel: Oo[C.status ?? x.status] ?? x.statusLabel,
      assigneeId: C.assigneeId ?? x.assigneeId,
      assigneeName: C.assigneeName ?? x.assigneeName
    } : x;
  }), h = (x) => {
    var C, b;
    return x.startsWith("task:") ? "任务「" + (((C = d.find((E) => E.id === x.slice(5))) == null ? void 0 : C.title) ?? "") + "」" : x.startsWith("emp:") ? "员工" + (((b = e.employees.find((E) => E.id === x.slice(4))) == null ? void 0 : b.name) ?? "") : x.startsWith("col:") ? (Oo[x.slice(4)] ?? "") + "列" : x;
  };
  async function p(x, C, b) {
    c(""), o((k) => ({ ...k, [x.id]: C })), l((k) => new Set(k).add(x.id));
    let E = !1;
    try {
      E = await b();
    } catch {
      E = !1;
    }
    l((k) => {
      const w = new Set(k);
      return w.delete(x.id), w;
    }), E || (o((k) => {
      const w = { ...k };
      return delete w[x.id], w;
    }), c("保存失败，任务「" + x.title + "」已回到原处。"));
  }
  function v(x, C) {
    const b = e.employees.find((E) => E.id === C);
    if (b) {
      if (!$l.includes(x.status)) {
        c("任务「" + x.title + "」正在执行或已结束，不能改派。");
        return;
      }
      C !== x.assigneeId && p(
        x,
        { assigneeId: b.id, assigneeName: b.name },
        () => t.onReassign(x.id, b.id)
      );
    }
  }
  function S(x, C) {
    if (C !== x.status) {
      if (!(hf[x.status] || []).includes(C)) {
        c(
          "「" + (Oo[C] ?? C) + "」由执行和验证决定，不能拖动改成这个状态。"
        );
        return;
      }
      if (C === "pending" && !x.assigneeId && !x.assigneeName) {
        c("任务「" + x.title + "」还没有负责人，先拖到员工改派。");
        return;
      }
      p(x, { status: C }, () => t.onSetStatus(x.id, C));
    }
  }
  function j(x) {
    f(String(x.active.id)), c("");
  }
  function g(x) {
    var w;
    f("");
    const C = String(((w = x.active.data.current) == null ? void 0 : w.taskId) ?? ""), b = d.find((M) => M.id === C), E = x.over;
    if (!b || !E) return;
    const k = E.data.current || {};
    k.kind === "employee" ? v(b, String(k.employeeId)) : k.kind === "column" && S(b, String(k.status));
  }
  const y = d.find((x) => "task:" + x.id === u);
  return /* @__PURE__ */ i.jsxs(
    QS,
    {
      sensors: n,
      collisionDetection: rj,
      onDragStart: j,
      onDragEnd: g,
      onDragCancel: () => f(""),
      accessibility: {
        announcements: tj(h),
        screenReaderInstructions: { draggable: nj }
      },
      children: [
        /* @__PURE__ */ i.jsxs("p", { className: "sub dnd-hint", children: [
          "把任务卡拖到员工身上改派，拖到状态列改状态； 执行中、复核中、已完成、失败由系统和验证决定，不能拖入。",
          !e.live && "演示模式：拖动只改本机演示数据。"
        ] }),
        e.employees.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖到员工改派", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "改派给：" }),
          e.employees.map((x) => /* @__PURE__ */ i.jsx(BD, { employee: x }, x.id))
        ] }),
        a && /* @__PURE__ */ i.jsx("p", { className: "dnd-error", role: "alert", children: a }),
        /* @__PURE__ */ i.jsx("div", { className: "dnd-cols", children: ch.filter(([x]) => x).map(([x]) => /* @__PURE__ */ i.jsx(
          UD,
          {
            status: x,
            tasks: d.filter((C) => C.status === x),
            snap: e,
            pendingIds: s,
            onReassign: v,
            onSetStatus: S
          },
          x
        )) }),
        /* @__PURE__ */ i.jsx(JS, { children: y ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: y.title }) }) : null })
      ]
    }
  );
}
let Wg = !1;
function GD({ snap: e, bridge: t }) {
  const [n, r] = m.useState(Wg);
  function o(s) {
    Wg = s, r(s), s && e.statusFilter && t.onFilter("", e.sort);
  }
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx($D, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(VD, { snap: e, bridge: t }),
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
    n ? /* @__PURE__ */ i.jsx(WD, { snap: e, bridge: t }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(zD, { snap: e, bridge: t }),
      e.tasks.length ? /* @__PURE__ */ i.jsx("div", { className: "card", children: /* @__PURE__ */ i.jsx(
        Zp,
        {
          ariaLabel: "任务表",
          data: e.tasks,
          getRowId: (s) => s.id,
          filterPlaceholder: "筛选任务…",
          emptyText: e.statusFilter ? "暂无此状态的任务" : "暂无任务",
          selectable: (s) => e.live ? wj.includes(s.status) : s.status !== "completed",
          bulkActions: e.live ? [{ label: "批量取消", onRun: t.onBatchCancel }] : [{ label: "批量标记完成", onRun: t.onBatchDemoDone }],
          columns: KD(e, t)
        }
      ) }) : /* @__PURE__ */ i.jsx(
        Ae,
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
        /* @__PURE__ */ i.jsx("small", { children: /* @__PURE__ */ i.jsx(zN, { text: s.summary }) })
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
function KD(e, t) {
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
          wj.includes(r.status) && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onCancel(r.id), children: e.confirmCancelId === r.id ? "确认取消" : "取消" })
        ] }) : /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onDemoDone(r.id), children: r.status === "completed" ? "已完成" : "标记完成" }) });
      }
    }
  ];
}
const Nu = /* @__PURE__ */ new Map();
function fT(e, t, n) {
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
    o = jr(r), o._jcEl = r, Nu.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(GD, { snap: t, bridge: n })), !0;
}
export {
  uT as mountApprovalTierIsland,
  sT as mountAppsError,
  iT as mountAppsIsland,
  lT as mountAppsModal,
  aT as mountConnectIsland,
  nT as mountOrgStageIsland,
  tT as mountProfileIsland,
  eT as mountSettingsIsland,
  rT as mountSkillsIsland,
  oT as mountSkillsModal,
  cT as mountUsageIsland,
  dT as renderFilesIsland,
  fT as renderTaskIsland
};
