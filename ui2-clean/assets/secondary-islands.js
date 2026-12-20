var gh = (e) => {
  throw TypeError(e);
};
var vh = (e, t, n) => t.has(e) || gh("Cannot " + n);
var Ue = (e, t, n) => (vh(e, t, "read from private field"), n ? n.call(e) : t.get(e)), yh = (e, t, n) => t.has(e) ? gh("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(e) : t.set(e, n), xc = (e, t, n, r) => (vh(e, t, "write to private field"), r ? r.call(e, n) : t.set(e, n), n);
function Pj(e, t) {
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
function Xg(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Yg = { exports: {} }, _a = {}, qg = { exports: {} }, ie = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ss = Symbol.for("react.element"), _j = Symbol.for("react.portal"), Ij = Symbol.for("react.fragment"), Dj = Symbol.for("react.strict_mode"), Tj = Symbol.for("react.profiler"), Mj = Symbol.for("react.provider"), Fj = Symbol.for("react.context"), Aj = Symbol.for("react.forward_ref"), Oj = Symbol.for("react.suspense"), Lj = Symbol.for("react.memo"), zj = Symbol.for("react.lazy"), xh = Symbol.iterator;
function $j(e) {
  return e === null || typeof e != "object" ? null : (e = xh && e[xh] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Qg = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, Zg = Object.assign, Jg = {};
function Qo(e, t, n) {
  this.props = e, this.context = t, this.refs = Jg, this.updater = n || Qg;
}
Qo.prototype.isReactComponent = {};
Qo.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
Qo.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function ev() {
}
ev.prototype = Qo.prototype;
function vf(e, t, n) {
  this.props = e, this.context = t, this.refs = Jg, this.updater = n || Qg;
}
var yf = vf.prototype = new ev();
yf.constructor = vf;
Zg(yf, Qo.prototype);
yf.isPureReactComponent = !0;
var wh = Array.isArray, tv = Object.prototype.hasOwnProperty, xf = { current: null }, nv = { key: !0, ref: !0, __self: !0, __source: !0 };
function rv(e, t, n) {
  var r, o = {}, s = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (s = "" + t.key), t) tv.call(t, r) && !nv.hasOwnProperty(r) && (o[r] = t[r]);
  var a = arguments.length - 2;
  if (a === 1) o.children = n;
  else if (1 < a) {
    for (var c = Array(a), u = 0; u < a; u++) c[u] = arguments[u + 2];
    o.children = c;
  }
  if (e && e.defaultProps) for (r in a = e.defaultProps, a) o[r] === void 0 && (o[r] = a[r]);
  return { $$typeof: Ss, type: e, key: s, ref: l, props: o, _owner: xf.current };
}
function Vj(e, t) {
  return { $$typeof: Ss, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function wf(e) {
  return typeof e == "object" && e !== null && e.$$typeof === Ss;
}
function Bj(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var Sh = /\/+/g;
function wc(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? Bj("" + e.key) : t.toString(36);
}
function vl(e, t, n, r, o) {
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
        case Ss:
        case _j:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + wc(l, 0) : r, wh(o) ? (n = "", e != null && (n = e.replace(Sh, "$&/") + "/"), vl(o, t, n, "", function(u) {
    return u;
  })) : o != null && (wf(o) && (o = Vj(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(Sh, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", wh(e)) for (var a = 0; a < e.length; a++) {
    s = e[a];
    var c = r + wc(s, a);
    l += vl(s, t, n, c, o);
  }
  else if (c = $j(e), typeof c == "function") for (e = c.call(e), a = 0; !(s = e.next()).done; ) s = s.value, c = r + wc(s, a++), l += vl(s, t, n, c, o);
  else if (s === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return l;
}
function Os(e, t, n) {
  if (e == null) return e;
  var r = [], o = 0;
  return vl(e, r, "", "", function(s) {
    return t.call(n, s, o++);
  }), r;
}
function Hj(e) {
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
var it = { current: null }, yl = { transition: null }, Wj = { ReactCurrentDispatcher: it, ReactCurrentBatchConfig: yl, ReactCurrentOwner: xf };
function ov() {
  throw Error("act(...) is not supported in production builds of React.");
}
ie.Children = { map: Os, forEach: function(e, t, n) {
  Os(e, function() {
    t.apply(this, arguments);
  }, n);
}, count: function(e) {
  var t = 0;
  return Os(e, function() {
    t++;
  }), t;
}, toArray: function(e) {
  return Os(e, function(t) {
    return t;
  }) || [];
}, only: function(e) {
  if (!wf(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
ie.Component = Qo;
ie.Fragment = Ij;
ie.Profiler = Tj;
ie.PureComponent = vf;
ie.StrictMode = Dj;
ie.Suspense = Oj;
ie.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Wj;
ie.act = ov;
ie.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = Zg({}, e.props), o = e.key, s = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (s = t.ref, l = xf.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var a = e.type.defaultProps;
    for (c in t) tv.call(t, c) && !nv.hasOwnProperty(c) && (r[c] = t[c] === void 0 && a !== void 0 ? a[c] : t[c]);
  }
  var c = arguments.length - 2;
  if (c === 1) r.children = n;
  else if (1 < c) {
    a = Array(c);
    for (var u = 0; u < c; u++) a[u] = arguments[u + 2];
    r.children = a;
  }
  return { $$typeof: Ss, type: e.type, key: o, ref: s, props: r, _owner: l };
};
ie.createContext = function(e) {
  return e = { $$typeof: Fj, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: Mj, _context: e }, e.Consumer = e;
};
ie.createElement = rv;
ie.createFactory = function(e) {
  var t = rv.bind(null, e);
  return t.type = e, t;
};
ie.createRef = function() {
  return { current: null };
};
ie.forwardRef = function(e) {
  return { $$typeof: Aj, render: e };
};
ie.isValidElement = wf;
ie.lazy = function(e) {
  return { $$typeof: zj, _payload: { _status: -1, _result: e }, _init: Hj };
};
ie.memo = function(e, t) {
  return { $$typeof: Lj, type: e, compare: t === void 0 ? null : t };
};
ie.startTransition = function(e) {
  var t = yl.transition;
  yl.transition = {};
  try {
    e();
  } finally {
    yl.transition = t;
  }
};
ie.unstable_act = ov;
ie.useCallback = function(e, t) {
  return it.current.useCallback(e, t);
};
ie.useContext = function(e) {
  return it.current.useContext(e);
};
ie.useDebugValue = function() {
};
ie.useDeferredValue = function(e) {
  return it.current.useDeferredValue(e);
};
ie.useEffect = function(e, t) {
  return it.current.useEffect(e, t);
};
ie.useId = function() {
  return it.current.useId();
};
ie.useImperativeHandle = function(e, t, n) {
  return it.current.useImperativeHandle(e, t, n);
};
ie.useInsertionEffect = function(e, t) {
  return it.current.useInsertionEffect(e, t);
};
ie.useLayoutEffect = function(e, t) {
  return it.current.useLayoutEffect(e, t);
};
ie.useMemo = function(e, t) {
  return it.current.useMemo(e, t);
};
ie.useReducer = function(e, t, n) {
  return it.current.useReducer(e, t, n);
};
ie.useRef = function(e) {
  return it.current.useRef(e);
};
ie.useState = function(e) {
  return it.current.useState(e);
};
ie.useSyncExternalStore = function(e, t, n) {
  return it.current.useSyncExternalStore(e, t, n);
};
ie.useTransition = function() {
  return it.current.useTransition();
};
ie.version = "18.3.1";
qg.exports = ie;
var h = qg.exports;
const Q = /* @__PURE__ */ Xg(h), mn = /* @__PURE__ */ Pj({
  __proto__: null,
  default: Q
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
var Uj = h, Gj = Symbol.for("react.element"), Kj = Symbol.for("react.fragment"), Xj = Object.prototype.hasOwnProperty, Yj = Uj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, qj = { key: !0, ref: !0, __self: !0, __source: !0 };
function iv(e, t, n) {
  var r, o = {}, s = null, l = null;
  n !== void 0 && (s = "" + n), t.key !== void 0 && (s = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) Xj.call(t, r) && !qj.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: Gj, type: e, key: s, ref: l, props: o, _owner: Yj.current };
}
_a.Fragment = Kj;
_a.jsx = iv;
_a.jsxs = iv;
Yg.exports = _a;
var i = Yg.exports, sv = { exports: {} }, kt = {}, lv = { exports: {} }, av = {};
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
        var K = 2 * ($ + 1) - 1, W = D[K], G = K + 1, q = D[G];
        if (0 > o(W, I)) G < F && 0 > o(q, W) ? (D[$] = q, D[G] = I, $ = G) : (D[$] = W, D[K] = I, $ = K);
        else if (G < F && 0 > o(q, I)) D[$] = q, D[G] = I, $ = G;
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
  var c = [], u = [], p = 1, f = null, m = 3, d = !1, g = !1, x = !1, j = typeof setTimeout == "function" ? setTimeout : null, v = typeof clearTimeout == "function" ? clearTimeout : null, y = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function w(D) {
    for (var A = n(u); A !== null; ) {
      if (A.callback === null) r(u);
      else if (A.startTime <= D) r(u), A.sortIndex = A.expirationTime, t(c, A);
      else break;
      A = n(u);
    }
  }
  function b(D) {
    if (x = !1, w(D), !g) if (n(c) !== null) g = !0, L(C);
    else {
      var A = n(u);
      A !== null && O(b, A.startTime - D);
    }
  }
  function C(D, A) {
    g = !1, x && (x = !1, v(S), S = -1), d = !0;
    var I = m;
    try {
      for (w(A), f = n(c); f !== null && (!(f.expirationTime > A) || D && !T()); ) {
        var $ = f.callback;
        if (typeof $ == "function") {
          f.callback = null, m = f.priorityLevel;
          var F = $(f.expirationTime <= A);
          A = e.unstable_now(), typeof F == "function" ? f.callback = F : f === n(c) && r(c), w(A);
        } else r(c);
        f = n(c);
      }
      if (f !== null) var V = !0;
      else {
        var K = n(u);
        K !== null && O(b, K.startTime - A), V = !1;
      }
      return V;
    } finally {
      f = null, m = I, d = !1;
    }
  }
  var E = !1, k = null, S = -1, M = 5, N = -1;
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
    S = j(function() {
      D(e.unstable_now());
    }, A);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(D) {
    D.callback = null;
  }, e.unstable_continueExecution = function() {
    g || d || (g = !0, L(C));
  }, e.unstable_forceFrameRate = function(D) {
    0 > D || 125 < D ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : M = 0 < D ? Math.floor(1e3 / D) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return m;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(c);
  }, e.unstable_next = function(D) {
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
      return D();
    } finally {
      m = I;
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
    var I = m;
    m = D;
    try {
      return A();
    } finally {
      m = I;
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
    return F = I + F, D = { id: p++, callback: A, priorityLevel: D, startTime: I, expirationTime: F, sortIndex: -1 }, I > $ ? (D.sortIndex = I, t(u, D), n(c) === null && D === n(u) && (x ? (v(S), S = -1) : x = !0, O(b, I - $))) : (D.sortIndex = F, t(c, D), g || d || (g = !0, L(C))), D;
  }, e.unstable_shouldYield = T, e.unstable_wrapCallback = function(D) {
    var A = m;
    return function() {
      var I = m;
      m = A;
      try {
        return D.apply(this, arguments);
      } finally {
        m = I;
      }
    };
  };
})(av);
lv.exports = av;
var Qj = lv.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Zj = h, bt = Qj;
function H(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var cv = /* @__PURE__ */ new Set(), Xi = {};
function qr(e, t) {
  zo(e, t), zo(e + "Capture", t);
}
function zo(e, t) {
  for (Xi[e] = t, e = 0; e < t.length; e++) cv.add(t[e]);
}
var En = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Iu = Object.prototype.hasOwnProperty, Jj = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, jh = {}, bh = {};
function e0(e) {
  return Iu.call(bh, e) ? !0 : Iu.call(jh, e) ? !1 : Jj.test(e) ? bh[e] = !0 : (jh[e] = !0, !1);
}
function t0(e, t, n, r) {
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
function n0(e, t, n, r) {
  if (t === null || typeof t > "u" || t0(e, t, n, r)) return !0;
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
function st(e, t, n, r, o, s, l) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = o, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = s, this.removeEmptyString = l;
}
var Xe = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  Xe[e] = new st(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var t = e[0];
  Xe[t] = new st(t, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  Xe[e] = new st(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  Xe[e] = new st(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  Xe[e] = new st(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  Xe[e] = new st(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  Xe[e] = new st(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  Xe[e] = new st(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  Xe[e] = new st(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var Sf = /[\-:]([a-z])/g;
function jf(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    Sf,
    jf
  );
  Xe[t] = new st(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(Sf, jf);
  Xe[t] = new st(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(Sf, jf);
  Xe[t] = new st(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Xe[e] = new st(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Xe.xlinkHref = new st("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Xe[e] = new st(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function bf(e, t, n, r) {
  var o = Xe.hasOwnProperty(t) ? Xe[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (n0(t, n, o, r) && (n = null), r || o === null ? e0(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Mn = Zj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, Ls = Symbol.for("react.element"), yo = Symbol.for("react.portal"), xo = Symbol.for("react.fragment"), Cf = Symbol.for("react.strict_mode"), Du = Symbol.for("react.profiler"), uv = Symbol.for("react.provider"), dv = Symbol.for("react.context"), kf = Symbol.for("react.forward_ref"), Tu = Symbol.for("react.suspense"), Mu = Symbol.for("react.suspense_list"), Ef = Symbol.for("react.memo"), Un = Symbol.for("react.lazy"), fv = Symbol.for("react.offscreen"), Ch = Symbol.iterator;
function ui(e) {
  return e === null || typeof e != "object" ? null : (e = Ch && e[Ch] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Ne = Object.assign, Sc;
function _i(e) {
  if (Sc === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    Sc = t && t[1] || "";
  }
  return `
` + Sc + e;
}
var jc = !1;
function bc(e, t) {
  if (!e || jc) return "";
  jc = !0;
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
    jc = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? _i(e) : "";
}
function r0(e) {
  switch (e.tag) {
    case 5:
      return _i(e.type);
    case 16:
      return _i("Lazy");
    case 13:
      return _i("Suspense");
    case 19:
      return _i("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = bc(e.type, !1), e;
    case 11:
      return e = bc(e.type.render, !1), e;
    case 1:
      return e = bc(e.type, !0), e;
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
    case yo:
      return "Portal";
    case Du:
      return "Profiler";
    case Cf:
      return "StrictMode";
    case Tu:
      return "Suspense";
    case Mu:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case dv:
      return (e.displayName || "Context") + ".Consumer";
    case uv:
      return (e._context.displayName || "Context") + ".Provider";
    case kf:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case Ef:
      return t = e.displayName || null, t !== null ? t : Fu(e.type) || "Memo";
    case Un:
      t = e._payload, e = e._init;
      try {
        return Fu(e(t));
      } catch {
      }
  }
  return null;
}
function o0(e) {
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
      return t === Cf ? "StrictMode" : "Mode";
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
function fr(e) {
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
function pv(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function i0(e) {
  var t = pv(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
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
function zs(e) {
  e._valueTracker || (e._valueTracker = i0(e));
}
function hv(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = pv(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function Hl(e) {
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
function kh(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = fr(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function mv(e, t) {
  t = t.checked, t != null && bf(e, "checked", t, !1);
}
function Ou(e, t) {
  mv(e, t);
  var n = fr(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? Lu(e, t.type, n) : t.hasOwnProperty("defaultValue") && Lu(e, t.type, fr(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function Eh(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function Lu(e, t, n) {
  (t !== "number" || Hl(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var Ii = Array.isArray;
function _o(e, t, n, r) {
  if (e = e.options, t) {
    t = {};
    for (var o = 0; o < n.length; o++) t["$" + n[o]] = !0;
    for (n = 0; n < e.length; n++) o = t.hasOwnProperty("$" + e[n].value), e[n].selected !== o && (e[n].selected = o), o && r && (e[n].defaultSelected = !0);
  } else {
    for (n = "" + fr(n), t = null, o = 0; o < e.length; o++) {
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
  if (t.dangerouslySetInnerHTML != null) throw Error(H(91));
  return Ne({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function Rh(e, t) {
  var n = t.value;
  if (n == null) {
    if (n = t.children, t = t.defaultValue, n != null) {
      if (t != null) throw Error(H(92));
      if (Ii(n)) {
        if (1 < n.length) throw Error(H(93));
        n = n[0];
      }
      t = n;
    }
    t == null && (t = ""), n = t;
  }
  e._wrapperState = { initialValue: fr(n) };
}
function gv(e, t) {
  var n = fr(t.value), r = fr(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function Nh(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function vv(e) {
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
  return e == null || e === "http://www.w3.org/1999/xhtml" ? vv(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var $s, yv = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, o) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(t, n, r, o);
    });
  } : e;
}(function(e, t) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
  else {
    for ($s = $s || document.createElement("div"), $s.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = $s.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; t.firstChild; ) e.appendChild(t.firstChild);
  }
});
function Yi(e, t) {
  if (t) {
    var n = e.firstChild;
    if (n && n === e.lastChild && n.nodeType === 3) {
      n.nodeValue = t;
      return;
    }
  }
  e.textContent = t;
}
var Mi = {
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
}, s0 = ["Webkit", "ms", "Moz", "O"];
Object.keys(Mi).forEach(function(e) {
  s0.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), Mi[t] = Mi[e];
  });
});
function xv(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Mi.hasOwnProperty(e) && Mi[e] ? ("" + t).trim() : t + "px";
}
function wv(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = xv(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var l0 = Ne({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function Vu(e, t) {
  if (t) {
    if (l0[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(H(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(H(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(H(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(H(62));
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
function Rf(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Wu = null, Io = null, Do = null;
function Ph(e) {
  if (e = Cs(e)) {
    if (typeof Wu != "function") throw Error(H(280));
    var t = e.stateNode;
    t && (t = Fa(t), Wu(e.stateNode, e.type, t));
  }
}
function Sv(e) {
  Io ? Do ? Do.push(e) : Do = [e] : Io = e;
}
function jv() {
  if (Io) {
    var e = Io, t = Do;
    if (Do = Io = null, Ph(e), t) for (e = 0; e < t.length; e++) Ph(t[e]);
  }
}
function bv(e, t) {
  return e(t);
}
function Cv() {
}
var Cc = !1;
function kv(e, t, n) {
  if (Cc) return e(t, n);
  Cc = !0;
  try {
    return bv(e, t, n);
  } finally {
    Cc = !1, (Io !== null || Do !== null) && (Cv(), jv());
  }
}
function qi(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Fa(n);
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
  if (n && typeof n != "function") throw Error(H(231, t, typeof n));
  return n;
}
var Uu = !1;
if (En) try {
  var di = {};
  Object.defineProperty(di, "passive", { get: function() {
    Uu = !0;
  } }), window.addEventListener("test", di, di), window.removeEventListener("test", di, di);
} catch {
  Uu = !1;
}
function a0(e, t, n, r, o, s, l, a, c) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, u);
  } catch (p) {
    this.onError(p);
  }
}
var Fi = !1, Wl = null, Ul = !1, Gu = null, c0 = { onError: function(e) {
  Fi = !0, Wl = e;
} };
function u0(e, t, n, r, o, s, l, a, c) {
  Fi = !1, Wl = null, a0.apply(c0, arguments);
}
function d0(e, t, n, r, o, s, l, a, c) {
  if (u0.apply(this, arguments), Fi) {
    if (Fi) {
      var u = Wl;
      Fi = !1, Wl = null;
    } else throw Error(H(198));
    Ul || (Ul = !0, Gu = u);
  }
}
function Qr(e) {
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
function Ev(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function _h(e) {
  if (Qr(e) !== e) throw Error(H(188));
}
function f0(e) {
  var t = e.alternate;
  if (!t) {
    if (t = Qr(e), t === null) throw Error(H(188));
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
        if (s === n) return _h(o), e;
        if (s === r) return _h(o), t;
        s = s.sibling;
      }
      throw Error(H(188));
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
        if (!l) throw Error(H(189));
      }
    }
    if (n.alternate !== r) throw Error(H(190));
  }
  if (n.tag !== 3) throw Error(H(188));
  return n.stateNode.current === n ? e : t;
}
function Rv(e) {
  return e = f0(e), e !== null ? Nv(e) : null;
}
function Nv(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Nv(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Pv = bt.unstable_scheduleCallback, Ih = bt.unstable_cancelCallback, p0 = bt.unstable_shouldYield, h0 = bt.unstable_requestPaint, Ie = bt.unstable_now, m0 = bt.unstable_getCurrentPriorityLevel, Nf = bt.unstable_ImmediatePriority, _v = bt.unstable_UserBlockingPriority, Gl = bt.unstable_NormalPriority, g0 = bt.unstable_LowPriority, Iv = bt.unstable_IdlePriority, Ia = null, dn = null;
function v0(e) {
  if (dn && typeof dn.onCommitFiberRoot == "function") try {
    dn.onCommitFiberRoot(Ia, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var Yt = Math.clz32 ? Math.clz32 : w0, y0 = Math.log, x0 = Math.LN2;
function w0(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (y0(e) / x0 | 0) | 0;
}
var Vs = 64, Bs = 4194304;
function Di(e) {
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
function Kl(e, t) {
  var n = e.pendingLanes;
  if (n === 0) return 0;
  var r = 0, o = e.suspendedLanes, s = e.pingedLanes, l = n & 268435455;
  if (l !== 0) {
    var a = l & ~o;
    a !== 0 ? r = Di(a) : (s &= l, s !== 0 && (r = Di(s)));
  } else l = n & ~o, l !== 0 ? r = Di(l) : s !== 0 && (r = Di(s));
  if (r === 0) return 0;
  if (t !== 0 && t !== r && !(t & o) && (o = r & -r, s = t & -t, o >= s || o === 16 && (s & 4194240) !== 0)) return t;
  if (r & 4 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - Yt(t), o = 1 << n, r |= e[n], t &= ~o;
  return r;
}
function S0(e, t) {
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
function j0(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, s = e.pendingLanes; 0 < s; ) {
    var l = 31 - Yt(s), a = 1 << l, c = o[l];
    c === -1 ? (!(a & n) || a & r) && (o[l] = S0(a, t)) : c <= t && (e.expiredLanes |= a), s &= ~a;
  }
}
function Ku(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Dv() {
  var e = Vs;
  return Vs <<= 1, !(Vs & 4194240) && (Vs = 64), e;
}
function kc(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function js(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - Yt(t), e[t] = n;
}
function b0(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - Yt(n), s = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~s;
  }
}
function Pf(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - Yt(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var pe = 0;
function Tv(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Mv, _f, Fv, Av, Ov, Xu = !1, Hs = [], tr = null, nr = null, rr = null, Qi = /* @__PURE__ */ new Map(), Zi = /* @__PURE__ */ new Map(), Yn = [], C0 = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function Dh(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      tr = null;
      break;
    case "dragenter":
    case "dragleave":
      nr = null;
      break;
    case "mouseover":
    case "mouseout":
      rr = null;
      break;
    case "pointerover":
    case "pointerout":
      Qi.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      Zi.delete(t.pointerId);
  }
}
function fi(e, t, n, r, o, s) {
  return e === null || e.nativeEvent !== s ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: s, targetContainers: [o] }, t !== null && (t = Cs(t), t !== null && _f(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function k0(e, t, n, r, o) {
  switch (t) {
    case "focusin":
      return tr = fi(tr, e, t, n, r, o), !0;
    case "dragenter":
      return nr = fi(nr, e, t, n, r, o), !0;
    case "mouseover":
      return rr = fi(rr, e, t, n, r, o), !0;
    case "pointerover":
      var s = o.pointerId;
      return Qi.set(s, fi(Qi.get(s) || null, e, t, n, r, o)), !0;
    case "gotpointercapture":
      return s = o.pointerId, Zi.set(s, fi(Zi.get(s) || null, e, t, n, r, o)), !0;
  }
  return !1;
}
function Lv(e) {
  var t = Tr(e.target);
  if (t !== null) {
    var n = Qr(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = Ev(n), t !== null) {
          e.blockedOn = t, Ov(e.priority, function() {
            Fv(n);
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
    } else return t = Cs(n), t !== null && _f(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function Th(e, t, n) {
  xl(e) && n.delete(t);
}
function E0() {
  Xu = !1, tr !== null && xl(tr) && (tr = null), nr !== null && xl(nr) && (nr = null), rr !== null && xl(rr) && (rr = null), Qi.forEach(Th), Zi.forEach(Th);
}
function pi(e, t) {
  e.blockedOn === t && (e.blockedOn = null, Xu || (Xu = !0, bt.unstable_scheduleCallback(bt.unstable_NormalPriority, E0)));
}
function Ji(e) {
  function t(o) {
    return pi(o, e);
  }
  if (0 < Hs.length) {
    pi(Hs[0], e);
    for (var n = 1; n < Hs.length; n++) {
      var r = Hs[n];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (tr !== null && pi(tr, e), nr !== null && pi(nr, e), rr !== null && pi(rr, e), Qi.forEach(t), Zi.forEach(t), n = 0; n < Yn.length; n++) r = Yn[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < Yn.length && (n = Yn[0], n.blockedOn === null); ) Lv(n), n.blockedOn === null && Yn.shift();
}
var To = Mn.ReactCurrentBatchConfig, Xl = !0;
function R0(e, t, n, r) {
  var o = pe, s = To.transition;
  To.transition = null;
  try {
    pe = 1, If(e, t, n, r);
  } finally {
    pe = o, To.transition = s;
  }
}
function N0(e, t, n, r) {
  var o = pe, s = To.transition;
  To.transition = null;
  try {
    pe = 4, If(e, t, n, r);
  } finally {
    pe = o, To.transition = s;
  }
}
function If(e, t, n, r) {
  if (Xl) {
    var o = Yu(e, t, n, r);
    if (o === null) Fc(e, t, r, Yl, n), Dh(e, r);
    else if (k0(o, e, t, n, r)) r.stopPropagation();
    else if (Dh(e, r), t & 4 && -1 < C0.indexOf(e)) {
      for (; o !== null; ) {
        var s = Cs(o);
        if (s !== null && Mv(s), s = Yu(e, t, n, r), s === null && Fc(e, t, r, Yl, n), s === o) break;
        o = s;
      }
      o !== null && r.stopPropagation();
    } else Fc(e, t, r, null, n);
  }
}
var Yl = null;
function Yu(e, t, n, r) {
  if (Yl = null, e = Rf(r), e = Tr(e), e !== null) if (t = Qr(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = Ev(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Yl = e, null;
}
function zv(e) {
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
      switch (m0()) {
        case Nf:
          return 1;
        case _v:
          return 4;
        case Gl:
        case g0:
          return 16;
        case Iv:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var Zn = null, Df = null, wl = null;
function $v() {
  if (wl) return wl;
  var e, t = Df, n = t.length, r, o = "value" in Zn ? Zn.value : Zn.textContent, s = o.length;
  for (e = 0; e < n && t[e] === o[e]; e++) ;
  var l = n - e;
  for (r = 1; r <= l && t[n - r] === o[s - r]; r++) ;
  return wl = o.slice(e, 1 < r ? 1 - r : void 0);
}
function Sl(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function Ws() {
  return !0;
}
function Mh() {
  return !1;
}
function Et(e) {
  function t(n, r, o, s, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = s, this.target = l, this.currentTarget = null;
    for (var a in e) e.hasOwnProperty(a) && (n = e[a], this[a] = n ? n(s) : s[a]);
    return this.isDefaultPrevented = (s.defaultPrevented != null ? s.defaultPrevented : s.returnValue === !1) ? Ws : Mh, this.isPropagationStopped = Mh, this;
  }
  return Ne(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = Ws);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = Ws);
  }, persist: function() {
  }, isPersistent: Ws }), t;
}
var Zo = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, Tf = Et(Zo), bs = Ne({}, Zo, { view: 0, detail: 0 }), P0 = Et(bs), Ec, Rc, hi, Da = Ne({}, bs, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: Mf, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== hi && (hi && e.type === "mousemove" ? (Ec = e.screenX - hi.screenX, Rc = e.screenY - hi.screenY) : Rc = Ec = 0, hi = e), Ec);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : Rc;
} }), Fh = Et(Da), _0 = Ne({}, Da, { dataTransfer: 0 }), I0 = Et(_0), D0 = Ne({}, bs, { relatedTarget: 0 }), Nc = Et(D0), T0 = Ne({}, Zo, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), M0 = Et(T0), F0 = Ne({}, Zo, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), A0 = Et(F0), O0 = Ne({}, Zo, { data: 0 }), Ah = Et(O0), L0 = {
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
}, z0 = {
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
}, $0 = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function V0(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = $0[e]) ? !!t[e] : !1;
}
function Mf() {
  return V0;
}
var B0 = Ne({}, bs, { key: function(e) {
  if (e.key) {
    var t = L0[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = Sl(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? z0[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: Mf, charCode: function(e) {
  return e.type === "keypress" ? Sl(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? Sl(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), H0 = Et(B0), W0 = Ne({}, Da, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Oh = Et(W0), U0 = Ne({}, bs, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: Mf }), G0 = Et(U0), K0 = Ne({}, Zo, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), X0 = Et(K0), Y0 = Ne({}, Da, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), q0 = Et(Y0), Q0 = [9, 13, 27, 32], Ff = En && "CompositionEvent" in window, Ai = null;
En && "documentMode" in document && (Ai = document.documentMode);
var Z0 = En && "TextEvent" in window && !Ai, Vv = En && (!Ff || Ai && 8 < Ai && 11 >= Ai), Lh = " ", zh = !1;
function Bv(e, t) {
  switch (e) {
    case "keyup":
      return Q0.indexOf(t.keyCode) !== -1;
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
function Hv(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var wo = !1;
function J0(e, t) {
  switch (e) {
    case "compositionend":
      return Hv(t);
    case "keypress":
      return t.which !== 32 ? null : (zh = !0, Lh);
    case "textInput":
      return e = t.data, e === Lh && zh ? null : e;
    default:
      return null;
  }
}
function eb(e, t) {
  if (wo) return e === "compositionend" || !Ff && Bv(e, t) ? (e = $v(), wl = Df = Zn = null, wo = !1, e) : null;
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
      return Vv && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var tb = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function $h(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!tb[e.type] : t === "textarea";
}
function Wv(e, t, n, r) {
  Sv(r), t = ql(t, "onChange"), 0 < t.length && (n = new Tf("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var Oi = null, es = null;
function nb(e) {
  ty(e, 0);
}
function Ta(e) {
  var t = bo(e);
  if (hv(t)) return e;
}
function rb(e, t) {
  if (e === "change") return t;
}
var Uv = !1;
if (En) {
  var Pc;
  if (En) {
    var _c = "oninput" in document;
    if (!_c) {
      var Vh = document.createElement("div");
      Vh.setAttribute("oninput", "return;"), _c = typeof Vh.oninput == "function";
    }
    Pc = _c;
  } else Pc = !1;
  Uv = Pc && (!document.documentMode || 9 < document.documentMode);
}
function Bh() {
  Oi && (Oi.detachEvent("onpropertychange", Gv), es = Oi = null);
}
function Gv(e) {
  if (e.propertyName === "value" && Ta(es)) {
    var t = [];
    Wv(t, es, e, Rf(e)), kv(nb, t);
  }
}
function ob(e, t, n) {
  e === "focusin" ? (Bh(), Oi = t, es = n, Oi.attachEvent("onpropertychange", Gv)) : e === "focusout" && Bh();
}
function ib(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ta(es);
}
function sb(e, t) {
  if (e === "click") return Ta(t);
}
function lb(e, t) {
  if (e === "input" || e === "change") return Ta(t);
}
function ab(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var Zt = typeof Object.is == "function" ? Object.is : ab;
function ts(e, t) {
  if (Zt(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var o = n[r];
    if (!Iu.call(t, o) || !Zt(e[o], t[o])) return !1;
  }
  return !0;
}
function Hh(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Wh(e, t) {
  var n = Hh(e);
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
    n = Hh(n);
  }
}
function Kv(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Kv(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Xv() {
  for (var e = window, t = Hl(); t instanceof e.HTMLIFrameElement; ) {
    try {
      var n = typeof t.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) e = t.contentWindow;
    else break;
    t = Hl(e.document);
  }
  return t;
}
function Af(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function cb(e) {
  var t = Xv(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Kv(n.ownerDocument.documentElement, n)) {
    if (r !== null && Af(n)) {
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
var ub = En && "documentMode" in document && 11 >= document.documentMode, So = null, qu = null, Li = null, Qu = !1;
function Uh(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  Qu || So == null || So !== Hl(r) || (r = So, "selectionStart" in r && Af(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Li && ts(Li, r) || (Li = r, r = ql(qu, "onSelect"), 0 < r.length && (t = new Tf("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = So)));
}
function Us(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var jo = { animationend: Us("Animation", "AnimationEnd"), animationiteration: Us("Animation", "AnimationIteration"), animationstart: Us("Animation", "AnimationStart"), transitionend: Us("Transition", "TransitionEnd") }, Ic = {}, Yv = {};
En && (Yv = document.createElement("div").style, "AnimationEvent" in window || (delete jo.animationend.animation, delete jo.animationiteration.animation, delete jo.animationstart.animation), "TransitionEvent" in window || delete jo.transitionend.transition);
function Ma(e) {
  if (Ic[e]) return Ic[e];
  if (!jo[e]) return e;
  var t = jo[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Yv) return Ic[e] = t[n];
  return e;
}
var qv = Ma("animationend"), Qv = Ma("animationiteration"), Zv = Ma("animationstart"), Jv = Ma("transitionend"), ey = /* @__PURE__ */ new Map(), Gh = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function yr(e, t) {
  ey.set(e, t), qr(t, [e]);
}
for (var Dc = 0; Dc < Gh.length; Dc++) {
  var Tc = Gh[Dc], db = Tc.toLowerCase(), fb = Tc[0].toUpperCase() + Tc.slice(1);
  yr(db, "on" + fb);
}
yr(qv, "onAnimationEnd");
yr(Qv, "onAnimationIteration");
yr(Zv, "onAnimationStart");
yr("dblclick", "onDoubleClick");
yr("focusin", "onFocus");
yr("focusout", "onBlur");
yr(Jv, "onTransitionEnd");
zo("onMouseEnter", ["mouseout", "mouseover"]);
zo("onMouseLeave", ["mouseout", "mouseover"]);
zo("onPointerEnter", ["pointerout", "pointerover"]);
zo("onPointerLeave", ["pointerout", "pointerover"]);
qr("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
qr("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
qr("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
qr("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
qr("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
qr("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var Ti = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), pb = new Set("cancel close invalid load scroll toggle".split(" ").concat(Ti));
function Kh(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, d0(r, t, void 0, e), e.currentTarget = null;
}
function ty(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var s = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var a = r[l], c = a.instance, u = a.currentTarget;
        if (a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Kh(o, a, u), s = c;
      }
      else for (l = 0; l < r.length; l++) {
        if (a = r[l], c = a.instance, u = a.currentTarget, a = a.listener, c !== s && o.isPropagationStopped()) break e;
        Kh(o, a, u), s = c;
      }
    }
  }
  if (Ul) throw e = Gu, Ul = !1, Gu = null, e;
}
function je(e, t) {
  var n = t[nd];
  n === void 0 && (n = t[nd] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (ny(t, e, 2, !1), n.add(r));
}
function Mc(e, t, n) {
  var r = 0;
  t && (r |= 4), ny(n, e, r, t);
}
var Gs = "_reactListening" + Math.random().toString(36).slice(2);
function ns(e) {
  if (!e[Gs]) {
    e[Gs] = !0, cv.forEach(function(n) {
      n !== "selectionchange" && (pb.has(n) || Mc(n, !1, e), Mc(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[Gs] || (t[Gs] = !0, Mc("selectionchange", !1, t));
  }
}
function ny(e, t, n, r) {
  switch (zv(t)) {
    case 1:
      var o = R0;
      break;
    case 4:
      o = N0;
      break;
    default:
      o = If;
  }
  n = o.bind(null, t, n, e), o = void 0, !Uu || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
}
function Fc(e, t, n, r, o) {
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
  kv(function() {
    var u = s, p = Rf(n), f = [];
    e: {
      var m = ey.get(e);
      if (m !== void 0) {
        var d = Tf, g = e;
        switch (e) {
          case "keypress":
            if (Sl(n) === 0) break e;
          case "keydown":
          case "keyup":
            d = H0;
            break;
          case "focusin":
            g = "focus", d = Nc;
            break;
          case "focusout":
            g = "blur", d = Nc;
            break;
          case "beforeblur":
          case "afterblur":
            d = Nc;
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
            d = Fh;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            d = I0;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            d = G0;
            break;
          case qv:
          case Qv:
          case Zv:
            d = M0;
            break;
          case Jv:
            d = X0;
            break;
          case "scroll":
            d = P0;
            break;
          case "wheel":
            d = q0;
            break;
          case "copy":
          case "cut":
          case "paste":
            d = A0;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            d = Oh;
        }
        var x = (t & 4) !== 0, j = !x && e === "scroll", v = x ? m !== null ? m + "Capture" : null : m;
        x = [];
        for (var y = u, w; y !== null; ) {
          w = y;
          var b = w.stateNode;
          if (w.tag === 5 && b !== null && (w = b, v !== null && (b = qi(y, v), b != null && x.push(rs(y, b, w)))), j) break;
          y = y.return;
        }
        0 < x.length && (m = new d(m, g, null, n, p), f.push({ event: m, listeners: x }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (m = e === "mouseover" || e === "pointerover", d = e === "mouseout" || e === "pointerout", m && n !== Hu && (g = n.relatedTarget || n.fromElement) && (Tr(g) || g[Rn])) break e;
        if ((d || m) && (m = p.window === p ? p : (m = p.ownerDocument) ? m.defaultView || m.parentWindow : window, d ? (g = n.relatedTarget || n.toElement, d = u, g = g ? Tr(g) : null, g !== null && (j = Qr(g), g !== j || g.tag !== 5 && g.tag !== 6) && (g = null)) : (d = null, g = u), d !== g)) {
          if (x = Fh, b = "onMouseLeave", v = "onMouseEnter", y = "mouse", (e === "pointerout" || e === "pointerover") && (x = Oh, b = "onPointerLeave", v = "onPointerEnter", y = "pointer"), j = d == null ? m : bo(d), w = g == null ? m : bo(g), m = new x(b, y + "leave", d, n, p), m.target = j, m.relatedTarget = w, b = null, Tr(p) === u && (x = new x(v, y + "enter", g, n, p), x.target = w, x.relatedTarget = j, b = x), j = b, d && g) t: {
            for (x = d, v = g, y = 0, w = x; w; w = lo(w)) y++;
            for (w = 0, b = v; b; b = lo(b)) w++;
            for (; 0 < y - w; ) x = lo(x), y--;
            for (; 0 < w - y; ) v = lo(v), w--;
            for (; y--; ) {
              if (x === v || v !== null && x === v.alternate) break t;
              x = lo(x), v = lo(v);
            }
            x = null;
          }
          else x = null;
          d !== null && Xh(f, m, d, x, !1), g !== null && j !== null && Xh(f, j, g, x, !0);
        }
      }
      e: {
        if (m = u ? bo(u) : window, d = m.nodeName && m.nodeName.toLowerCase(), d === "select" || d === "input" && m.type === "file") var C = rb;
        else if ($h(m)) if (Uv) C = lb;
        else {
          C = ib;
          var E = ob;
        }
        else (d = m.nodeName) && d.toLowerCase() === "input" && (m.type === "checkbox" || m.type === "radio") && (C = sb);
        if (C && (C = C(e, u))) {
          Wv(f, C, n, p);
          break e;
        }
        E && E(e, m, u), e === "focusout" && (E = m._wrapperState) && E.controlled && m.type === "number" && Lu(m, "number", m.value);
      }
      switch (E = u ? bo(u) : window, e) {
        case "focusin":
          ($h(E) || E.contentEditable === "true") && (So = E, qu = u, Li = null);
          break;
        case "focusout":
          Li = qu = So = null;
          break;
        case "mousedown":
          Qu = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Qu = !1, Uh(f, n, p);
          break;
        case "selectionchange":
          if (ub) break;
        case "keydown":
        case "keyup":
          Uh(f, n, p);
      }
      var k;
      if (Ff) e: {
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
      else wo ? Bv(e, n) && (S = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (S = "onCompositionStart");
      S && (Vv && n.locale !== "ko" && (wo || S !== "onCompositionStart" ? S === "onCompositionEnd" && wo && (k = $v()) : (Zn = p, Df = "value" in Zn ? Zn.value : Zn.textContent, wo = !0)), E = ql(u, S), 0 < E.length && (S = new Ah(S, e, null, n, p), f.push({ event: S, listeners: E }), k ? S.data = k : (k = Hv(n), k !== null && (S.data = k)))), (k = Z0 ? J0(e, n) : eb(e, n)) && (u = ql(u, "onBeforeInput"), 0 < u.length && (p = new Ah("onBeforeInput", "beforeinput", null, n, p), f.push({ event: p, listeners: u }), p.data = k));
    }
    ty(f, t);
  });
}
function rs(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function ql(e, t) {
  for (var n = t + "Capture", r = []; e !== null; ) {
    var o = e, s = o.stateNode;
    o.tag === 5 && s !== null && (o = s, s = qi(e, n), s != null && r.unshift(rs(e, s, o)), s = qi(e, t), s != null && r.push(rs(e, s, o))), e = e.return;
  }
  return r;
}
function lo(e) {
  if (e === null) return null;
  do
    e = e.return;
  while (e && e.tag !== 5);
  return e || null;
}
function Xh(e, t, n, r, o) {
  for (var s = t._reactName, l = []; n !== null && n !== r; ) {
    var a = n, c = a.alternate, u = a.stateNode;
    if (c !== null && c === r) break;
    a.tag === 5 && u !== null && (a = u, o ? (c = qi(n, s), c != null && l.unshift(rs(n, c, a))) : o || (c = qi(n, s), c != null && l.push(rs(n, c, a)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var hb = /\r\n?/g, mb = /\u0000|\uFFFD/g;
function Yh(e) {
  return (typeof e == "string" ? e : "" + e).replace(hb, `
`).replace(mb, "");
}
function Ks(e, t, n) {
  if (t = Yh(t), Yh(e) !== t && n) throw Error(H(425));
}
function Ql() {
}
var Zu = null, Ju = null;
function ed(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var td = typeof setTimeout == "function" ? setTimeout : void 0, gb = typeof clearTimeout == "function" ? clearTimeout : void 0, qh = typeof Promise == "function" ? Promise : void 0, vb = typeof queueMicrotask == "function" ? queueMicrotask : typeof qh < "u" ? function(e) {
  return qh.resolve(null).then(e).catch(yb);
} : td;
function yb(e) {
  setTimeout(function() {
    throw e;
  });
}
function Ac(e, t) {
  var n = t, r = 0;
  do {
    var o = n.nextSibling;
    if (e.removeChild(n), o && o.nodeType === 8) if (n = o.data, n === "/$") {
      if (r === 0) {
        e.removeChild(o), Ji(t);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = o;
  } while (n);
  Ji(t);
}
function or(e) {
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
function Qh(e) {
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
var Jo = Math.random().toString(36).slice(2), an = "__reactFiber$" + Jo, os = "__reactProps$" + Jo, Rn = "__reactContainer$" + Jo, nd = "__reactEvents$" + Jo, xb = "__reactListeners$" + Jo, wb = "__reactHandles$" + Jo;
function Tr(e) {
  var t = e[an];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[Rn] || n[an]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = Qh(e); e !== null; ) {
        if (n = e[an]) return n;
        e = Qh(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function Cs(e) {
  return e = e[an] || e[Rn], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function bo(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(H(33));
}
function Fa(e) {
  return e[os] || null;
}
var rd = [], Co = -1;
function xr(e) {
  return { current: e };
}
function be(e) {
  0 > Co || (e.current = rd[Co], rd[Co] = null, Co--);
}
function we(e, t) {
  Co++, rd[Co] = e.current, e.current = t;
}
var pr = {}, tt = xr(pr), dt = xr(!1), zr = pr;
function $o(e, t) {
  var n = e.type.contextTypes;
  if (!n) return pr;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var o = {}, s;
  for (s in n) o[s] = t[s];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = o), o;
}
function ft(e) {
  return e = e.childContextTypes, e != null;
}
function Zl() {
  be(dt), be(tt);
}
function Zh(e, t, n) {
  if (tt.current !== pr) throw Error(H(168));
  we(tt, t), we(dt, n);
}
function ry(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(H(108, o0(e) || "Unknown", o));
  return Ne({}, n, r);
}
function Jl(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || pr, zr = tt.current, we(tt, e), we(dt, dt.current), !0;
}
function Jh(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(H(169));
  n ? (e = ry(e, t, zr), r.__reactInternalMemoizedMergedChildContext = e, be(dt), be(tt), we(tt, e)) : be(dt), we(dt, n);
}
var jn = null, Aa = !1, Oc = !1;
function oy(e) {
  jn === null ? jn = [e] : jn.push(e);
}
function Sb(e) {
  Aa = !0, oy(e);
}
function wr() {
  if (!Oc && jn !== null) {
    Oc = !0;
    var e = 0, t = pe;
    try {
      var n = jn;
      for (pe = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      jn = null, Aa = !1;
    } catch (o) {
      throw jn !== null && (jn = jn.slice(e + 1)), Pv(Nf, wr), o;
    } finally {
      pe = t, Oc = !1;
    }
  }
  return null;
}
var ko = [], Eo = 0, ea = null, ta = 0, _t = [], It = 0, $r = null, bn = 1, Cn = "";
function Pr(e, t) {
  ko[Eo++] = ta, ko[Eo++] = ea, ea = e, ta = t;
}
function iy(e, t, n) {
  _t[It++] = bn, _t[It++] = Cn, _t[It++] = $r, $r = e;
  var r = bn;
  e = Cn;
  var o = 32 - Yt(r) - 1;
  r &= ~(1 << o), n += 1;
  var s = 32 - Yt(t) + o;
  if (30 < s) {
    var l = o - o % 5;
    s = (r & (1 << l) - 1).toString(32), r >>= l, o -= l, bn = 1 << 32 - Yt(t) + o | n << o | r, Cn = s + e;
  } else bn = 1 << s | n << o | r, Cn = e;
}
function Of(e) {
  e.return !== null && (Pr(e, 1), iy(e, 1, 0));
}
function Lf(e) {
  for (; e === ea; ) ea = ko[--Eo], ko[Eo] = null, ta = ko[--Eo], ko[Eo] = null;
  for (; e === $r; ) $r = _t[--It], _t[It] = null, Cn = _t[--It], _t[It] = null, bn = _t[--It], _t[It] = null;
}
var jt = null, St = null, ke = !1, Kt = null;
function sy(e, t) {
  var n = Tt(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function em(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, jt = e, St = or(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, jt = e, St = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = $r !== null ? { id: bn, overflow: Cn } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = Tt(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, jt = e, St = null, !0) : !1;
    default:
      return !1;
  }
}
function od(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function id(e) {
  if (ke) {
    var t = St;
    if (t) {
      var n = t;
      if (!em(e, t)) {
        if (od(e)) throw Error(H(418));
        t = or(n.nextSibling);
        var r = jt;
        t && em(e, t) ? sy(r, n) : (e.flags = e.flags & -4097 | 2, ke = !1, jt = e);
      }
    } else {
      if (od(e)) throw Error(H(418));
      e.flags = e.flags & -4097 | 2, ke = !1, jt = e;
    }
  }
}
function tm(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  jt = e;
}
function Xs(e) {
  if (e !== jt) return !1;
  if (!ke) return tm(e), ke = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !ed(e.type, e.memoizedProps)), t && (t = St)) {
    if (od(e)) throw ly(), Error(H(418));
    for (; t; ) sy(e, t), t = or(t.nextSibling);
  }
  if (tm(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(H(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              St = or(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      St = null;
    }
  } else St = jt ? or(e.stateNode.nextSibling) : null;
  return !0;
}
function ly() {
  for (var e = St; e; ) e = or(e.nextSibling);
}
function Vo() {
  St = jt = null, ke = !1;
}
function zf(e) {
  Kt === null ? Kt = [e] : Kt.push(e);
}
var jb = Mn.ReactCurrentBatchConfig;
function mi(e, t, n) {
  if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(H(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(H(147, e));
      var o = r, s = "" + e;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === s ? t.ref : (t = function(l) {
        var a = o.refs;
        l === null ? delete a[s] : a[s] = l;
      }, t._stringRef = s, t);
    }
    if (typeof e != "string") throw Error(H(284));
    if (!n._owner) throw Error(H(290, e));
  }
  return e;
}
function Ys(e, t) {
  throw e = Object.prototype.toString.call(t), Error(H(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
}
function nm(e) {
  var t = e._init;
  return t(e._payload);
}
function ay(e) {
  function t(v, y) {
    if (e) {
      var w = v.deletions;
      w === null ? (v.deletions = [y], v.flags |= 16) : w.push(y);
    }
  }
  function n(v, y) {
    if (!e) return null;
    for (; y !== null; ) t(v, y), y = y.sibling;
    return null;
  }
  function r(v, y) {
    for (v = /* @__PURE__ */ new Map(); y !== null; ) y.key !== null ? v.set(y.key, y) : v.set(y.index, y), y = y.sibling;
    return v;
  }
  function o(v, y) {
    return v = ar(v, y), v.index = 0, v.sibling = null, v;
  }
  function s(v, y, w) {
    return v.index = w, e ? (w = v.alternate, w !== null ? (w = w.index, w < y ? (v.flags |= 2, y) : w) : (v.flags |= 2, y)) : (v.flags |= 1048576, y);
  }
  function l(v) {
    return e && v.alternate === null && (v.flags |= 2), v;
  }
  function a(v, y, w, b) {
    return y === null || y.tag !== 6 ? (y = Wc(w, v.mode, b), y.return = v, y) : (y = o(y, w), y.return = v, y);
  }
  function c(v, y, w, b) {
    var C = w.type;
    return C === xo ? p(v, y, w.props.children, b, w.key) : y !== null && (y.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Un && nm(C) === y.type) ? (b = o(y, w.props), b.ref = mi(v, y, w), b.return = v, b) : (b = Nl(w.type, w.key, w.props, null, v.mode, b), b.ref = mi(v, y, w), b.return = v, b);
  }
  function u(v, y, w, b) {
    return y === null || y.tag !== 4 || y.stateNode.containerInfo !== w.containerInfo || y.stateNode.implementation !== w.implementation ? (y = Uc(w, v.mode, b), y.return = v, y) : (y = o(y, w.children || []), y.return = v, y);
  }
  function p(v, y, w, b, C) {
    return y === null || y.tag !== 7 ? (y = Lr(w, v.mode, b, C), y.return = v, y) : (y = o(y, w), y.return = v, y);
  }
  function f(v, y, w) {
    if (typeof y == "string" && y !== "" || typeof y == "number") return y = Wc("" + y, v.mode, w), y.return = v, y;
    if (typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case Ls:
          return w = Nl(y.type, y.key, y.props, null, v.mode, w), w.ref = mi(v, null, y), w.return = v, w;
        case yo:
          return y = Uc(y, v.mode, w), y.return = v, y;
        case Un:
          var b = y._init;
          return f(v, b(y._payload), w);
      }
      if (Ii(y) || ui(y)) return y = Lr(y, v.mode, w, null), y.return = v, y;
      Ys(v, y);
    }
    return null;
  }
  function m(v, y, w, b) {
    var C = y !== null ? y.key : null;
    if (typeof w == "string" && w !== "" || typeof w == "number") return C !== null ? null : a(v, y, "" + w, b);
    if (typeof w == "object" && w !== null) {
      switch (w.$$typeof) {
        case Ls:
          return w.key === C ? c(v, y, w, b) : null;
        case yo:
          return w.key === C ? u(v, y, w, b) : null;
        case Un:
          return C = w._init, m(
            v,
            y,
            C(w._payload),
            b
          );
      }
      if (Ii(w) || ui(w)) return C !== null ? null : p(v, y, w, b, null);
      Ys(v, w);
    }
    return null;
  }
  function d(v, y, w, b, C) {
    if (typeof b == "string" && b !== "" || typeof b == "number") return v = v.get(w) || null, a(y, v, "" + b, C);
    if (typeof b == "object" && b !== null) {
      switch (b.$$typeof) {
        case Ls:
          return v = v.get(b.key === null ? w : b.key) || null, c(y, v, b, C);
        case yo:
          return v = v.get(b.key === null ? w : b.key) || null, u(y, v, b, C);
        case Un:
          var E = b._init;
          return d(v, y, w, E(b._payload), C);
      }
      if (Ii(b) || ui(b)) return v = v.get(w) || null, p(y, v, b, C, null);
      Ys(y, b);
    }
    return null;
  }
  function g(v, y, w, b) {
    for (var C = null, E = null, k = y, S = y = 0, M = null; k !== null && S < w.length; S++) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var N = m(v, k, w[S], b);
      if (N === null) {
        k === null && (k = M);
        break;
      }
      e && k && N.alternate === null && t(v, k), y = s(N, y, S), E === null ? C = N : E.sibling = N, E = N, k = M;
    }
    if (S === w.length) return n(v, k), ke && Pr(v, S), C;
    if (k === null) {
      for (; S < w.length; S++) k = f(v, w[S], b), k !== null && (y = s(k, y, S), E === null ? C = k : E.sibling = k, E = k);
      return ke && Pr(v, S), C;
    }
    for (k = r(v, k); S < w.length; S++) M = d(k, v, S, w[S], b), M !== null && (e && M.alternate !== null && k.delete(M.key === null ? S : M.key), y = s(M, y, S), E === null ? C = M : E.sibling = M, E = M);
    return e && k.forEach(function(T) {
      return t(v, T);
    }), ke && Pr(v, S), C;
  }
  function x(v, y, w, b) {
    var C = ui(w);
    if (typeof C != "function") throw Error(H(150));
    if (w = C.call(w), w == null) throw Error(H(151));
    for (var E = C = null, k = y, S = y = 0, M = null, N = w.next(); k !== null && !N.done; S++, N = w.next()) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var T = m(v, k, N.value, b);
      if (T === null) {
        k === null && (k = M);
        break;
      }
      e && k && T.alternate === null && t(v, k), y = s(T, y, S), E === null ? C = T : E.sibling = T, E = T, k = M;
    }
    if (N.done) return n(
      v,
      k
    ), ke && Pr(v, S), C;
    if (k === null) {
      for (; !N.done; S++, N = w.next()) N = f(v, N.value, b), N !== null && (y = s(N, y, S), E === null ? C = N : E.sibling = N, E = N);
      return ke && Pr(v, S), C;
    }
    for (k = r(v, k); !N.done; S++, N = w.next()) N = d(k, v, S, N.value, b), N !== null && (e && N.alternate !== null && k.delete(N.key === null ? S : N.key), y = s(N, y, S), E === null ? C = N : E.sibling = N, E = N);
    return e && k.forEach(function(z) {
      return t(v, z);
    }), ke && Pr(v, S), C;
  }
  function j(v, y, w, b) {
    if (typeof w == "object" && w !== null && w.type === xo && w.key === null && (w = w.props.children), typeof w == "object" && w !== null) {
      switch (w.$$typeof) {
        case Ls:
          e: {
            for (var C = w.key, E = y; E !== null; ) {
              if (E.key === C) {
                if (C = w.type, C === xo) {
                  if (E.tag === 7) {
                    n(v, E.sibling), y = o(E, w.props.children), y.return = v, v = y;
                    break e;
                  }
                } else if (E.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Un && nm(C) === E.type) {
                  n(v, E.sibling), y = o(E, w.props), y.ref = mi(v, E, w), y.return = v, v = y;
                  break e;
                }
                n(v, E);
                break;
              } else t(v, E);
              E = E.sibling;
            }
            w.type === xo ? (y = Lr(w.props.children, v.mode, b, w.key), y.return = v, v = y) : (b = Nl(w.type, w.key, w.props, null, v.mode, b), b.ref = mi(v, y, w), b.return = v, v = b);
          }
          return l(v);
        case yo:
          e: {
            for (E = w.key; y !== null; ) {
              if (y.key === E) if (y.tag === 4 && y.stateNode.containerInfo === w.containerInfo && y.stateNode.implementation === w.implementation) {
                n(v, y.sibling), y = o(y, w.children || []), y.return = v, v = y;
                break e;
              } else {
                n(v, y);
                break;
              }
              else t(v, y);
              y = y.sibling;
            }
            y = Uc(w, v.mode, b), y.return = v, v = y;
          }
          return l(v);
        case Un:
          return E = w._init, j(v, y, E(w._payload), b);
      }
      if (Ii(w)) return g(v, y, w, b);
      if (ui(w)) return x(v, y, w, b);
      Ys(v, w);
    }
    return typeof w == "string" && w !== "" || typeof w == "number" ? (w = "" + w, y !== null && y.tag === 6 ? (n(v, y.sibling), y = o(y, w), y.return = v, v = y) : (n(v, y), y = Wc(w, v.mode, b), y.return = v, v = y), l(v)) : n(v, y);
  }
  return j;
}
var Bo = ay(!0), cy = ay(!1), na = xr(null), ra = null, Ro = null, $f = null;
function Vf() {
  $f = Ro = ra = null;
}
function Bf(e) {
  var t = na.current;
  be(na), e._currentValue = t;
}
function sd(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function Mo(e, t) {
  ra = e, $f = Ro = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (ut = !0), e.firstContext = null);
}
function At(e) {
  var t = e._currentValue;
  if ($f !== e) if (e = { context: e, memoizedValue: t, next: null }, Ro === null) {
    if (ra === null) throw Error(H(308));
    Ro = e, ra.dependencies = { lanes: 0, firstContext: e };
  } else Ro = Ro.next = e;
  return t;
}
var Mr = null;
function Hf(e) {
  Mr === null ? Mr = [e] : Mr.push(e);
}
function uy(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Hf(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Nn(e, r);
}
function Nn(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Gn = !1;
function Wf(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function dy(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function kn(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function ir(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ue & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Nn(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Hf(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Nn(e, n);
}
function jl(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Pf(e, n);
  }
}
function rm(e, t) {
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
function oa(e, t, n, r) {
  var o = e.updateQueue;
  Gn = !1;
  var s = o.firstBaseUpdate, l = o.lastBaseUpdate, a = o.shared.pending;
  if (a !== null) {
    o.shared.pending = null;
    var c = a, u = c.next;
    c.next = null, l === null ? s = u : l.next = u, l = c;
    var p = e.alternate;
    p !== null && (p = p.updateQueue, a = p.lastBaseUpdate, a !== l && (a === null ? p.firstBaseUpdate = u : a.next = u, p.lastBaseUpdate = c));
  }
  if (s !== null) {
    var f = o.baseState;
    l = 0, p = u = c = null, a = s;
    do {
      var m = a.lane, d = a.eventTime;
      if ((r & m) === m) {
        p !== null && (p = p.next = {
          eventTime: d,
          lane: 0,
          tag: a.tag,
          payload: a.payload,
          callback: a.callback,
          next: null
        });
        e: {
          var g = e, x = a;
          switch (m = t, d = n, x.tag) {
            case 1:
              if (g = x.payload, typeof g == "function") {
                f = g.call(d, f, m);
                break e;
              }
              f = g;
              break e;
            case 3:
              g.flags = g.flags & -65537 | 128;
            case 0:
              if (g = x.payload, m = typeof g == "function" ? g.call(d, f, m) : g, m == null) break e;
              f = Ne({}, f, m);
              break e;
            case 2:
              Gn = !0;
          }
        }
        a.callback !== null && a.lane !== 0 && (e.flags |= 64, m = o.effects, m === null ? o.effects = [a] : m.push(a));
      } else d = { eventTime: d, lane: m, tag: a.tag, payload: a.payload, callback: a.callback, next: null }, p === null ? (u = p = d, c = f) : p = p.next = d, l |= m;
      if (a = a.next, a === null) {
        if (a = o.shared.pending, a === null) break;
        m = a, a = m.next, m.next = null, o.lastBaseUpdate = m, o.shared.pending = null;
      }
    } while (!0);
    if (p === null && (c = f), o.baseState = c, o.firstBaseUpdate = u, o.lastBaseUpdate = p, t = o.shared.interleaved, t !== null) {
      o = t;
      do
        l |= o.lane, o = o.next;
      while (o !== t);
    } else s === null && (o.shared.lanes = 0);
    Br |= l, e.lanes = l, e.memoizedState = f;
  }
}
function om(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], o = r.callback;
    if (o !== null) {
      if (r.callback = null, r = n, typeof o != "function") throw Error(H(191, o));
      o.call(r);
    }
  }
}
var ks = {}, fn = xr(ks), is = xr(ks), ss = xr(ks);
function Fr(e) {
  if (e === ks) throw Error(H(174));
  return e;
}
function Uf(e, t) {
  switch (we(ss, t), we(is, e), we(fn, ks), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : $u(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = $u(t, e);
  }
  be(fn), we(fn, t);
}
function Ho() {
  be(fn), be(is), be(ss);
}
function fy(e) {
  Fr(ss.current);
  var t = Fr(fn.current), n = $u(t, e.type);
  t !== n && (we(is, e), we(fn, n));
}
function Gf(e) {
  is.current === e && (be(fn), be(is));
}
var Ee = xr(0);
function ia(e) {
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
var Lc = [];
function Kf() {
  for (var e = 0; e < Lc.length; e++) Lc[e]._workInProgressVersionPrimary = null;
  Lc.length = 0;
}
var bl = Mn.ReactCurrentDispatcher, zc = Mn.ReactCurrentBatchConfig, Vr = 0, Re = null, Te = null, $e = null, sa = !1, zi = !1, ls = 0, bb = 0;
function qe() {
  throw Error(H(321));
}
function Xf(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!Zt(e[n], t[n])) return !1;
  return !0;
}
function Yf(e, t, n, r, o, s) {
  if (Vr = s, Re = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, bl.current = e === null || e.memoizedState === null ? Rb : Nb, e = n(r, o), zi) {
    s = 0;
    do {
      if (zi = !1, ls = 0, 25 <= s) throw Error(H(301));
      s += 1, $e = Te = null, t.updateQueue = null, bl.current = Pb, e = n(r, o);
    } while (zi);
  }
  if (bl.current = la, t = Te !== null && Te.next !== null, Vr = 0, $e = Te = Re = null, sa = !1, t) throw Error(H(300));
  return e;
}
function qf() {
  var e = ls !== 0;
  return ls = 0, e;
}
function ln() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return $e === null ? Re.memoizedState = $e = e : $e = $e.next = e, $e;
}
function Ot() {
  if (Te === null) {
    var e = Re.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = Te.next;
  var t = $e === null ? Re.memoizedState : $e.next;
  if (t !== null) $e = t, Te = e;
  else {
    if (e === null) throw Error(H(310));
    Te = e, e = { memoizedState: Te.memoizedState, baseState: Te.baseState, baseQueue: Te.baseQueue, queue: Te.queue, next: null }, $e === null ? Re.memoizedState = $e = e : $e = $e.next = e;
  }
  return $e;
}
function as(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function $c(e) {
  var t = Ot(), n = t.queue;
  if (n === null) throw Error(H(311));
  n.lastRenderedReducer = e;
  var r = Te, o = r.baseQueue, s = n.pending;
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
      var p = u.lane;
      if ((Vr & p) === p) c !== null && (c = c.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : e(r, u.action);
      else {
        var f = {
          lane: p,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        c === null ? (a = c = f, l = r) : c = c.next = f, Re.lanes |= p, Br |= p;
      }
      u = u.next;
    } while (u !== null && u !== s);
    c === null ? l = r : c.next = a, Zt(r, t.memoizedState) || (ut = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = c, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    o = e;
    do
      s = o.lane, Re.lanes |= s, Br |= s, o = o.next;
    while (o !== e);
  } else o === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function Vc(e) {
  var t = Ot(), n = t.queue;
  if (n === null) throw Error(H(311));
  n.lastRenderedReducer = e;
  var r = n.dispatch, o = n.pending, s = t.memoizedState;
  if (o !== null) {
    n.pending = null;
    var l = o = o.next;
    do
      s = e(s, l.action), l = l.next;
    while (l !== o);
    Zt(s, t.memoizedState) || (ut = !0), t.memoizedState = s, t.baseQueue === null && (t.baseState = s), n.lastRenderedState = s;
  }
  return [s, r];
}
function py() {
}
function hy(e, t) {
  var n = Re, r = Ot(), o = t(), s = !Zt(r.memoizedState, o);
  if (s && (r.memoizedState = o, ut = !0), r = r.queue, Qf(vy.bind(null, n, r, e), [e]), r.getSnapshot !== t || s || $e !== null && $e.memoizedState.tag & 1) {
    if (n.flags |= 2048, cs(9, gy.bind(null, n, r, o, t), void 0, null), He === null) throw Error(H(349));
    Vr & 30 || my(n, t, o);
  }
  return o;
}
function my(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function gy(e, t, n, r) {
  t.value = n, t.getSnapshot = r, yy(t) && xy(e);
}
function vy(e, t, n) {
  return n(function() {
    yy(t) && xy(e);
  });
}
function yy(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !Zt(e, n);
  } catch {
    return !0;
  }
}
function xy(e) {
  var t = Nn(e, 1);
  t !== null && qt(t, e, 1, -1);
}
function im(e) {
  var t = ln();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: as, lastRenderedState: e }, t.queue = e, e = e.dispatch = Eb.bind(null, Re, e), [t.memoizedState, e];
}
function cs(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function wy() {
  return Ot().memoizedState;
}
function Cl(e, t, n, r) {
  var o = ln();
  Re.flags |= e, o.memoizedState = cs(1 | t, n, void 0, r === void 0 ? null : r);
}
function Oa(e, t, n, r) {
  var o = Ot();
  r = r === void 0 ? null : r;
  var s = void 0;
  if (Te !== null) {
    var l = Te.memoizedState;
    if (s = l.destroy, r !== null && Xf(r, l.deps)) {
      o.memoizedState = cs(t, n, s, r);
      return;
    }
  }
  Re.flags |= e, o.memoizedState = cs(1 | t, n, s, r);
}
function sm(e, t) {
  return Cl(8390656, 8, e, t);
}
function Qf(e, t) {
  return Oa(2048, 8, e, t);
}
function Sy(e, t) {
  return Oa(4, 2, e, t);
}
function jy(e, t) {
  return Oa(4, 4, e, t);
}
function by(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function Cy(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Oa(4, 4, by.bind(null, t, e), n);
}
function Zf() {
}
function ky(e, t) {
  var n = Ot();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Xf(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function Ey(e, t) {
  var n = Ot();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Xf(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function Ry(e, t, n) {
  return Vr & 21 ? (Zt(n, t) || (n = Dv(), Re.lanes |= n, Br |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, ut = !0), e.memoizedState = n);
}
function Cb(e, t) {
  var n = pe;
  pe = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = zc.transition;
  zc.transition = {};
  try {
    e(!1), t();
  } finally {
    pe = n, zc.transition = r;
  }
}
function Ny() {
  return Ot().memoizedState;
}
function kb(e, t, n) {
  var r = lr(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Py(e)) _y(t, n);
  else if (n = uy(e, t, n, r), n !== null) {
    var o = ot();
    qt(n, e, r, o), Iy(n, t, r);
  }
}
function Eb(e, t, n) {
  var r = lr(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Py(e)) _y(t, o);
  else {
    var s = e.alternate;
    if (e.lanes === 0 && (s === null || s.lanes === 0) && (s = t.lastRenderedReducer, s !== null)) try {
      var l = t.lastRenderedState, a = s(l, n);
      if (o.hasEagerState = !0, o.eagerState = a, Zt(a, l)) {
        var c = t.interleaved;
        c === null ? (o.next = o, Hf(t)) : (o.next = c.next, c.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = uy(e, t, o, r), n !== null && (o = ot(), qt(n, e, r, o), Iy(n, t, r));
  }
}
function Py(e) {
  var t = e.alternate;
  return e === Re || t !== null && t === Re;
}
function _y(e, t) {
  zi = sa = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Iy(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Pf(e, n);
  }
}
var la = { readContext: At, useCallback: qe, useContext: qe, useEffect: qe, useImperativeHandle: qe, useInsertionEffect: qe, useLayoutEffect: qe, useMemo: qe, useReducer: qe, useRef: qe, useState: qe, useDebugValue: qe, useDeferredValue: qe, useTransition: qe, useMutableSource: qe, useSyncExternalStore: qe, useId: qe, unstable_isNewReconciler: !1 }, Rb = { readContext: At, useCallback: function(e, t) {
  return ln().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: At, useEffect: sm, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Cl(
    4194308,
    4,
    by.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return Cl(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return Cl(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = ln();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = ln();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = kb.bind(null, Re, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = ln();
  return e = { current: e }, t.memoizedState = e;
}, useState: im, useDebugValue: Zf, useDeferredValue: function(e) {
  return ln().memoizedState = e;
}, useTransition: function() {
  var e = im(!1), t = e[0];
  return e = Cb.bind(null, e[1]), ln().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = Re, o = ln();
  if (ke) {
    if (n === void 0) throw Error(H(407));
    n = n();
  } else {
    if (n = t(), He === null) throw Error(H(349));
    Vr & 30 || my(r, t, n);
  }
  o.memoizedState = n;
  var s = { value: n, getSnapshot: t };
  return o.queue = s, sm(vy.bind(
    null,
    r,
    s,
    e
  ), [e]), r.flags |= 2048, cs(9, gy.bind(null, r, s, n, t), void 0, null), n;
}, useId: function() {
  var e = ln(), t = He.identifierPrefix;
  if (ke) {
    var n = Cn, r = bn;
    n = (r & ~(1 << 32 - Yt(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = ls++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = bb++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, Nb = {
  readContext: At,
  useCallback: ky,
  useContext: At,
  useEffect: Qf,
  useImperativeHandle: Cy,
  useInsertionEffect: Sy,
  useLayoutEffect: jy,
  useMemo: Ey,
  useReducer: $c,
  useRef: wy,
  useState: function() {
    return $c(as);
  },
  useDebugValue: Zf,
  useDeferredValue: function(e) {
    var t = Ot();
    return Ry(t, Te.memoizedState, e);
  },
  useTransition: function() {
    var e = $c(as)[0], t = Ot().memoizedState;
    return [e, t];
  },
  useMutableSource: py,
  useSyncExternalStore: hy,
  useId: Ny,
  unstable_isNewReconciler: !1
}, Pb = { readContext: At, useCallback: ky, useContext: At, useEffect: Qf, useImperativeHandle: Cy, useInsertionEffect: Sy, useLayoutEffect: jy, useMemo: Ey, useReducer: Vc, useRef: wy, useState: function() {
  return Vc(as);
}, useDebugValue: Zf, useDeferredValue: function(e) {
  var t = Ot();
  return Te === null ? t.memoizedState = e : Ry(t, Te.memoizedState, e);
}, useTransition: function() {
  var e = Vc(as)[0], t = Ot().memoizedState;
  return [e, t];
}, useMutableSource: py, useSyncExternalStore: hy, useId: Ny, unstable_isNewReconciler: !1 };
function Wt(e, t) {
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
var La = { isMounted: function(e) {
  return (e = e._reactInternals) ? Qr(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = ot(), o = lr(e), s = kn(r, o);
  s.payload = t, n != null && (s.callback = n), t = ir(e, s, o), t !== null && (qt(t, e, o, r), jl(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = ot(), o = lr(e), s = kn(r, o);
  s.tag = 1, s.payload = t, n != null && (s.callback = n), t = ir(e, s, o), t !== null && (qt(t, e, o, r), jl(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = ot(), r = lr(e), o = kn(n, r);
  o.tag = 2, t != null && (o.callback = t), t = ir(e, o, r), t !== null && (qt(t, e, r, n), jl(t, e, r));
} };
function lm(e, t, n, r, o, s, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, s, l) : t.prototype && t.prototype.isPureReactComponent ? !ts(n, r) || !ts(o, s) : !0;
}
function Dy(e, t, n) {
  var r = !1, o = pr, s = t.contextType;
  return typeof s == "object" && s !== null ? s = At(s) : (o = ft(t) ? zr : tt.current, r = t.contextTypes, s = (r = r != null) ? $o(e, o) : pr), t = new t(n, s), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = La, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = s), t;
}
function am(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && La.enqueueReplaceState(t, t.state, null);
}
function ad(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Wf(e);
  var s = t.contextType;
  typeof s == "object" && s !== null ? o.context = At(s) : (s = ft(t) ? zr : tt.current, o.context = $o(e, s)), o.state = e.memoizedState, s = t.getDerivedStateFromProps, typeof s == "function" && (ld(e, t, s, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && La.enqueueReplaceState(o, o.state, null), oa(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Wo(e, t) {
  try {
    var n = "", r = t;
    do
      n += r0(r), r = r.return;
    while (r);
    var o = n;
  } catch (s) {
    o = `
Error generating stack: ` + s.message + `
` + s.stack;
  }
  return { value: e, source: t, stack: o, digest: null };
}
function Bc(e, t, n) {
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
var _b = typeof WeakMap == "function" ? WeakMap : Map;
function Ty(e, t, n) {
  n = kn(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    ca || (ca = !0, xd = r), cd(e, t);
  }, n;
}
function My(e, t, n) {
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
    cd(e, t), typeof r != "function" && (sr === null ? sr = /* @__PURE__ */ new Set([this]) : sr.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function cm(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new _b();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = Wb.bind(null, e, t, n), t.then(e, e));
}
function um(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function dm(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = kn(-1, 1), t.tag = 2, ir(n, t, 1))), n.lanes |= 1), e);
}
var Ib = Mn.ReactCurrentOwner, ut = !1;
function rt(e, t, n, r) {
  t.child = e === null ? cy(t, null, n, r) : Bo(t, e.child, n, r);
}
function fm(e, t, n, r, o) {
  n = n.render;
  var s = t.ref;
  return Mo(t, o), r = Yf(e, t, n, r, s, o), n = qf(), e !== null && !ut ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Pn(e, t, o)) : (ke && n && Of(t), t.flags |= 1, rt(e, t, r, o), t.child);
}
function pm(e, t, n, r, o) {
  if (e === null) {
    var s = n.type;
    return typeof s == "function" && !sp(s) && s.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = s, Fy(e, t, s, r, o)) : (e = Nl(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (s = e.child, !(e.lanes & o)) {
    var l = s.memoizedProps;
    if (n = n.compare, n = n !== null ? n : ts, n(l, r) && e.ref === t.ref) return Pn(e, t, o);
  }
  return t.flags |= 1, e = ar(s, r), e.ref = t.ref, e.return = t, t.child = e;
}
function Fy(e, t, n, r, o) {
  if (e !== null) {
    var s = e.memoizedProps;
    if (ts(s, r) && e.ref === t.ref) if (ut = !1, t.pendingProps = r = s, (e.lanes & o) !== 0) e.flags & 131072 && (ut = !0);
    else return t.lanes = e.lanes, Pn(e, t, o);
  }
  return ud(e, t, n, r, o);
}
function Ay(e, t, n) {
  var r = t.pendingProps, o = r.children, s = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, we(Po, xt), xt |= n;
  else {
    if (!(n & 1073741824)) return e = s !== null ? s.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, we(Po, xt), xt |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = s !== null ? s.baseLanes : n, we(Po, xt), xt |= r;
  }
  else s !== null ? (r = s.baseLanes | n, t.memoizedState = null) : r = n, we(Po, xt), xt |= r;
  return rt(e, t, o, n), t.child;
}
function Oy(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function ud(e, t, n, r, o) {
  var s = ft(n) ? zr : tt.current;
  return s = $o(t, s), Mo(t, o), n = Yf(e, t, n, r, s, o), r = qf(), e !== null && !ut ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Pn(e, t, o)) : (ke && r && Of(t), t.flags |= 1, rt(e, t, n, o), t.child);
}
function hm(e, t, n, r, o) {
  if (ft(n)) {
    var s = !0;
    Jl(t);
  } else s = !1;
  if (Mo(t, o), t.stateNode === null) kl(e, t), Dy(t, n, r), ad(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, a = t.memoizedProps;
    l.props = a;
    var c = l.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = At(u) : (u = ft(n) ? zr : tt.current, u = $o(t, u));
    var p = n.getDerivedStateFromProps, f = typeof p == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    f || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== r || c !== u) && am(t, l, r, u), Gn = !1;
    var m = t.memoizedState;
    l.state = m, oa(t, r, l, o), c = t.memoizedState, a !== r || m !== c || dt.current || Gn ? (typeof p == "function" && (ld(t, n, p, r), c = t.memoizedState), (a = Gn || lm(t, n, a, r, m, c, u)) ? (f || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = c), l.props = r, l.state = c, l.context = u, r = a) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, dy(e, t), a = t.memoizedProps, u = t.type === t.elementType ? a : Wt(t.type, a), l.props = u, f = t.pendingProps, m = l.context, c = n.contextType, typeof c == "object" && c !== null ? c = At(c) : (c = ft(n) ? zr : tt.current, c = $o(t, c));
    var d = n.getDerivedStateFromProps;
    (p = typeof d == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== f || m !== c) && am(t, l, r, c), Gn = !1, m = t.memoizedState, l.state = m, oa(t, r, l, o);
    var g = t.memoizedState;
    a !== f || m !== g || dt.current || Gn ? (typeof d == "function" && (ld(t, n, d, r), g = t.memoizedState), (u = Gn || lm(t, n, u, r, m, g, c) || !1) ? (p || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, g, c), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, g, c)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = g), l.props = r, l.state = g, l.context = c, r = u) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return dd(e, t, n, r, s, o);
}
function dd(e, t, n, r, o, s) {
  Oy(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && Jh(t, n, !1), Pn(e, t, s);
  r = t.stateNode, Ib.current = t;
  var a = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Bo(t, e.child, null, s), t.child = Bo(t, null, a, s)) : rt(e, t, a, s), t.memoizedState = r.state, o && Jh(t, n, !0), t.child;
}
function Ly(e) {
  var t = e.stateNode;
  t.pendingContext ? Zh(e, t.pendingContext, t.pendingContext !== t.context) : t.context && Zh(e, t.context, !1), Uf(e, t.containerInfo);
}
function mm(e, t, n, r, o) {
  return Vo(), zf(o), t.flags |= 256, rt(e, t, n, r), t.child;
}
var fd = { dehydrated: null, treeContext: null, retryLane: 0 };
function pd(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function zy(e, t, n) {
  var r = t.pendingProps, o = Ee.current, s = !1, l = (t.flags & 128) !== 0, a;
  if ((a = l) || (a = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), a ? (s = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), we(Ee, o & 1), e === null)
    return id(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, s ? (r = t.mode, s = t.child, l = { mode: "hidden", children: l }, !(r & 1) && s !== null ? (s.childLanes = 0, s.pendingProps = l) : s = Va(l, r, 0, null), e = Lr(e, r, n, null), s.return = t, e.return = t, s.sibling = e, t.child = s, t.child.memoizedState = pd(n), t.memoizedState = fd, e) : Jf(t, l));
  if (o = e.memoizedState, o !== null && (a = o.dehydrated, a !== null)) return Db(e, t, l, r, a, o, n);
  if (s) {
    s = r.fallback, l = t.mode, o = e.child, a = o.sibling;
    var c = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = c, t.deletions = null) : (r = ar(o, c), r.subtreeFlags = o.subtreeFlags & 14680064), a !== null ? s = ar(a, s) : (s = Lr(s, l, n, null), s.flags |= 2), s.return = t, r.return = t, r.sibling = s, t.child = r, r = s, s = t.child, l = e.child.memoizedState, l = l === null ? pd(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, s.memoizedState = l, s.childLanes = e.childLanes & ~n, t.memoizedState = fd, r;
  }
  return s = e.child, e = s.sibling, r = ar(s, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function Jf(e, t) {
  return t = Va({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function qs(e, t, n, r) {
  return r !== null && zf(r), Bo(t, e.child, null, n), e = Jf(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function Db(e, t, n, r, o, s, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = Bc(Error(H(422))), qs(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (s = r.fallback, o = t.mode, r = Va({ mode: "visible", children: r.children }, o, 0, null), s = Lr(s, o, l, null), s.flags |= 2, r.return = t, s.return = t, r.sibling = s, t.child = r, t.mode & 1 && Bo(t, e.child, null, l), t.child.memoizedState = pd(l), t.memoizedState = fd, s);
  if (!(t.mode & 1)) return qs(e, t, l, null);
  if (o.data === "$!") {
    if (r = o.nextSibling && o.nextSibling.dataset, r) var a = r.dgst;
    return r = a, s = Error(H(419)), r = Bc(s, r, void 0), qs(e, t, l, r);
  }
  if (a = (l & e.childLanes) !== 0, ut || a) {
    if (r = He, r !== null) {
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
      o = o & (r.suspendedLanes | l) ? 0 : o, o !== 0 && o !== s.retryLane && (s.retryLane = o, Nn(e, o), qt(r, e, o, -1));
    }
    return ip(), r = Bc(Error(H(421))), qs(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Ub.bind(null, e), o._reactRetry = t, null) : (e = s.treeContext, St = or(o.nextSibling), jt = t, ke = !0, Kt = null, e !== null && (_t[It++] = bn, _t[It++] = Cn, _t[It++] = $r, bn = e.id, Cn = e.overflow, $r = t), t = Jf(t, r.children), t.flags |= 4096, t);
}
function gm(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), sd(e.return, t, n);
}
function Hc(e, t, n, r, o) {
  var s = e.memoizedState;
  s === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (s.isBackwards = t, s.rendering = null, s.renderingStartTime = 0, s.last = r, s.tail = n, s.tailMode = o);
}
function $y(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, s = r.tail;
  if (rt(e, t, r.children, n), r = Ee.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && gm(e, n, t);
      else if (e.tag === 19) gm(e, n, t);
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
  if (we(Ee, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (o) {
    case "forwards":
      for (n = t.child, o = null; n !== null; ) e = n.alternate, e !== null && ia(e) === null && (o = n), n = n.sibling;
      n = o, n === null ? (o = t.child, t.child = null) : (o = n.sibling, n.sibling = null), Hc(t, !1, o, n, s);
      break;
    case "backwards":
      for (n = null, o = t.child, t.child = null; o !== null; ) {
        if (e = o.alternate, e !== null && ia(e) === null) {
          t.child = o;
          break;
        }
        e = o.sibling, o.sibling = n, n = o, o = e;
      }
      Hc(t, !0, n, null, s);
      break;
    case "together":
      Hc(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function kl(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function Pn(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), Br |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(H(153));
  if (t.child !== null) {
    for (e = t.child, n = ar(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = ar(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function Tb(e, t, n) {
  switch (t.tag) {
    case 3:
      Ly(t), Vo();
      break;
    case 5:
      fy(t);
      break;
    case 1:
      ft(t.type) && Jl(t);
      break;
    case 4:
      Uf(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      we(na, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (we(Ee, Ee.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? zy(e, t, n) : (we(Ee, Ee.current & 1), e = Pn(e, t, n), e !== null ? e.sibling : null);
      we(Ee, Ee.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return $y(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), we(Ee, Ee.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, Ay(e, t, n);
  }
  return Pn(e, t, n);
}
var Vy, hd, By, Hy;
Vy = function(e, t) {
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
By = function(e, t, n, r) {
  var o = e.memoizedProps;
  if (o !== r) {
    e = t.stateNode, Fr(fn.current);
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
        typeof o.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Ql);
    }
    Vu(n, r);
    var l;
    n = null;
    for (u in o) if (!r.hasOwnProperty(u) && o.hasOwnProperty(u) && o[u] != null) if (u === "style") {
      var a = o[u];
      for (l in a) a.hasOwnProperty(l) && (n || (n = {}), n[l] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Xi.hasOwnProperty(u) ? s || (s = []) : (s = s || []).push(u, null));
    for (u in r) {
      var c = r[u];
      if (a = o != null ? o[u] : void 0, r.hasOwnProperty(u) && c !== a && (c != null || a != null)) if (u === "style") if (a) {
        for (l in a) !a.hasOwnProperty(l) || c && c.hasOwnProperty(l) || (n || (n = {}), n[l] = "");
        for (l in c) c.hasOwnProperty(l) && a[l] !== c[l] && (n || (n = {}), n[l] = c[l]);
      } else n || (s || (s = []), s.push(
        u,
        n
      )), n = c;
      else u === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, a = a ? a.__html : void 0, c != null && a !== c && (s = s || []).push(u, c)) : u === "children" ? typeof c != "string" && typeof c != "number" || (s = s || []).push(u, "" + c) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Xi.hasOwnProperty(u) ? (c != null && u === "onScroll" && je("scroll", e), s || a === c || (s = [])) : (s = s || []).push(u, c));
    }
    n && (s = s || []).push("style", n);
    var u = s;
    (t.updateQueue = u) && (t.flags |= 4);
  }
};
Hy = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function gi(e, t) {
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
function Qe(e) {
  var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
  if (t) for (var o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags & 14680064, r |= o.flags & 14680064, o.return = e, o = o.sibling;
  else for (o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags, r |= o.flags, o.return = e, o = o.sibling;
  return e.subtreeFlags |= r, e.childLanes = n, t;
}
function Mb(e, t, n) {
  var r = t.pendingProps;
  switch (Lf(t), t.tag) {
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
      return Qe(t), null;
    case 1:
      return ft(t.type) && Zl(), Qe(t), null;
    case 3:
      return r = t.stateNode, Ho(), be(dt), be(tt), Kf(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Xs(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Kt !== null && (jd(Kt), Kt = null))), hd(e, t), Qe(t), null;
    case 5:
      Gf(t);
      var o = Fr(ss.current);
      if (n = t.type, e !== null && t.stateNode != null) By(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(H(166));
          return Qe(t), null;
        }
        if (e = Fr(fn.current), Xs(t)) {
          r = t.stateNode, n = t.type;
          var s = t.memoizedProps;
          switch (r[an] = t, r[os] = s, e = (t.mode & 1) !== 0, n) {
            case "dialog":
              je("cancel", r), je("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              je("load", r);
              break;
            case "video":
            case "audio":
              for (o = 0; o < Ti.length; o++) je(Ti[o], r);
              break;
            case "source":
              je("error", r);
              break;
            case "img":
            case "image":
            case "link":
              je(
                "error",
                r
              ), je("load", r);
              break;
            case "details":
              je("toggle", r);
              break;
            case "input":
              kh(r, s), je("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!s.multiple }, je("invalid", r);
              break;
            case "textarea":
              Rh(r, s), je("invalid", r);
          }
          Vu(n, s), o = null;
          for (var l in s) if (s.hasOwnProperty(l)) {
            var a = s[l];
            l === "children" ? typeof a == "string" ? r.textContent !== a && (s.suppressHydrationWarning !== !0 && Ks(r.textContent, a, e), o = ["children", a]) : typeof a == "number" && r.textContent !== "" + a && (s.suppressHydrationWarning !== !0 && Ks(
              r.textContent,
              a,
              e
            ), o = ["children", "" + a]) : Xi.hasOwnProperty(l) && a != null && l === "onScroll" && je("scroll", r);
          }
          switch (n) {
            case "input":
              zs(r), Eh(r, s, !0);
              break;
            case "textarea":
              zs(r), Nh(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof s.onClick == "function" && (r.onclick = Ql);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = vv(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[an] = t, e[os] = r, Vy(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = Bu(n, r), n) {
              case "dialog":
                je("cancel", e), je("close", e), o = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                je("load", e), o = r;
                break;
              case "video":
              case "audio":
                for (o = 0; o < Ti.length; o++) je(Ti[o], e);
                o = r;
                break;
              case "source":
                je("error", e), o = r;
                break;
              case "img":
              case "image":
              case "link":
                je(
                  "error",
                  e
                ), je("load", e), o = r;
                break;
              case "details":
                je("toggle", e), o = r;
                break;
              case "input":
                kh(e, r), o = Au(e, r), je("invalid", e);
                break;
              case "option":
                o = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, o = Ne({}, r, { value: void 0 }), je("invalid", e);
                break;
              case "textarea":
                Rh(e, r), o = zu(e, r), je("invalid", e);
                break;
              default:
                o = r;
            }
            Vu(n, o), a = o;
            for (s in a) if (a.hasOwnProperty(s)) {
              var c = a[s];
              s === "style" ? wv(e, c) : s === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, c != null && yv(e, c)) : s === "children" ? typeof c == "string" ? (n !== "textarea" || c !== "") && Yi(e, c) : typeof c == "number" && Yi(e, "" + c) : s !== "suppressContentEditableWarning" && s !== "suppressHydrationWarning" && s !== "autoFocus" && (Xi.hasOwnProperty(s) ? c != null && s === "onScroll" && je("scroll", e) : c != null && bf(e, s, c, l));
            }
            switch (n) {
              case "input":
                zs(e), Eh(e, r, !1);
                break;
              case "textarea":
                zs(e), Nh(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + fr(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, s = r.value, s != null ? _o(e, !!r.multiple, s, !1) : r.defaultValue != null && _o(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof o.onClick == "function" && (e.onclick = Ql);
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
      return Qe(t), null;
    case 6:
      if (e && t.stateNode != null) Hy(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(H(166));
        if (n = Fr(ss.current), Fr(fn.current), Xs(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[an] = t, (s = r.nodeValue !== n) && (e = jt, e !== null)) switch (e.tag) {
            case 3:
              Ks(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && Ks(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          s && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[an] = t, t.stateNode = r;
      }
      return Qe(t), null;
    case 13:
      if (be(Ee), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (ke && St !== null && t.mode & 1 && !(t.flags & 128)) ly(), Vo(), t.flags |= 98560, s = !1;
        else if (s = Xs(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!s) throw Error(H(318));
            if (s = t.memoizedState, s = s !== null ? s.dehydrated : null, !s) throw Error(H(317));
            s[an] = t;
          } else Vo(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          Qe(t), s = !1;
        } else Kt !== null && (jd(Kt), Kt = null), s = !0;
        if (!s) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || Ee.current & 1 ? Ae === 0 && (Ae = 3) : ip())), t.updateQueue !== null && (t.flags |= 4), Qe(t), null);
    case 4:
      return Ho(), hd(e, t), e === null && ns(t.stateNode.containerInfo), Qe(t), null;
    case 10:
      return Bf(t.type._context), Qe(t), null;
    case 17:
      return ft(t.type) && Zl(), Qe(t), null;
    case 19:
      if (be(Ee), s = t.memoizedState, s === null) return Qe(t), null;
      if (r = (t.flags & 128) !== 0, l = s.rendering, l === null) if (r) gi(s, !1);
      else {
        if (Ae !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = ia(e), l !== null) {
            for (t.flags |= 128, gi(s, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) s = n, e = r, s.flags &= 14680066, l = s.alternate, l === null ? (s.childLanes = 0, s.lanes = e, s.child = null, s.subtreeFlags = 0, s.memoizedProps = null, s.memoizedState = null, s.updateQueue = null, s.dependencies = null, s.stateNode = null) : (s.childLanes = l.childLanes, s.lanes = l.lanes, s.child = l.child, s.subtreeFlags = 0, s.deletions = null, s.memoizedProps = l.memoizedProps, s.memoizedState = l.memoizedState, s.updateQueue = l.updateQueue, s.type = l.type, e = l.dependencies, s.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return we(Ee, Ee.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        s.tail !== null && Ie() > Uo && (t.flags |= 128, r = !0, gi(s, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = ia(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), gi(s, !0), s.tail === null && s.tailMode === "hidden" && !l.alternate && !ke) return Qe(t), null;
        } else 2 * Ie() - s.renderingStartTime > Uo && n !== 1073741824 && (t.flags |= 128, r = !0, gi(s, !1), t.lanes = 4194304);
        s.isBackwards ? (l.sibling = t.child, t.child = l) : (n = s.last, n !== null ? n.sibling = l : t.child = l, s.last = l);
      }
      return s.tail !== null ? (t = s.tail, s.rendering = t, s.tail = t.sibling, s.renderingStartTime = Ie(), t.sibling = null, n = Ee.current, we(Ee, r ? n & 1 | 2 : n & 1), t) : (Qe(t), null);
    case 22:
    case 23:
      return op(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? xt & 1073741824 && (Qe(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : Qe(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(H(156, t.tag));
}
function Fb(e, t) {
  switch (Lf(t), t.tag) {
    case 1:
      return ft(t.type) && Zl(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Ho(), be(dt), be(tt), Kf(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return Gf(t), null;
    case 13:
      if (be(Ee), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(H(340));
        Vo();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return be(Ee), null;
    case 4:
      return Ho(), null;
    case 10:
      return Bf(t.type._context), null;
    case 22:
    case 23:
      return op(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Qs = !1, Je = !1, Ab = typeof WeakSet == "function" ? WeakSet : Set, X = null;
function No(e, t) {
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
var vm = !1;
function Ob(e, t) {
  if (Zu = Xl, e = Xv(), Af(e)) {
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
        var l = 0, a = -1, c = -1, u = 0, p = 0, f = e, m = null;
        t: for (; ; ) {
          for (var d; f !== n || o !== 0 && f.nodeType !== 3 || (a = l + o), f !== s || r !== 0 && f.nodeType !== 3 || (c = l + r), f.nodeType === 3 && (l += f.nodeValue.length), (d = f.firstChild) !== null; )
            m = f, f = d;
          for (; ; ) {
            if (f === e) break t;
            if (m === n && ++u === o && (a = l), m === s && ++p === r && (c = l), (d = f.nextSibling) !== null) break;
            f = m, m = f.parentNode;
          }
          f = d;
        }
        n = a === -1 || c === -1 ? null : { start: a, end: c };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (Ju = { focusedElem: e, selectionRange: n }, Xl = !1, X = t; X !== null; ) if (t = X, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, X = e;
  else for (; X !== null; ) {
    t = X;
    try {
      var g = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (g !== null) {
            var x = g.memoizedProps, j = g.memoizedState, v = t.stateNode, y = v.getSnapshotBeforeUpdate(t.elementType === t.type ? x : Wt(t.type, x), j);
            v.__reactInternalSnapshotBeforeUpdate = y;
          }
          break;
        case 3:
          var w = t.stateNode.containerInfo;
          w.nodeType === 1 ? w.textContent = "" : w.nodeType === 9 && w.documentElement && w.removeChild(w.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(H(163));
      }
    } catch (b) {
      Pe(t, t.return, b);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, X = e;
      break;
    }
    X = t.return;
  }
  return g = vm, vm = !1, g;
}
function $i(e, t, n) {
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
function za(e, t) {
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
function Wy(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, Wy(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[an], delete t[os], delete t[nd], delete t[xb], delete t[wb])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Uy(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function ym(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Uy(e.return)) return null;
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
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Ql));
  else if (r !== 4 && (e = e.child, e !== null)) for (vd(e, t, n), e = e.sibling; e !== null; ) vd(e, t, n), e = e.sibling;
}
function yd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (yd(e, t, n), e = e.sibling; e !== null; ) yd(e, t, n), e = e.sibling;
}
var Ge = null, Gt = !1;
function Hn(e, t, n) {
  for (n = n.child; n !== null; ) Gy(e, t, n), n = n.sibling;
}
function Gy(e, t, n) {
  if (dn && typeof dn.onCommitFiberUnmount == "function") try {
    dn.onCommitFiberUnmount(Ia, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      Je || No(n, t);
    case 6:
      var r = Ge, o = Gt;
      Ge = null, Hn(e, t, n), Ge = r, Gt = o, Ge !== null && (Gt ? (e = Ge, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : Ge.removeChild(n.stateNode));
      break;
    case 18:
      Ge !== null && (Gt ? (e = Ge, n = n.stateNode, e.nodeType === 8 ? Ac(e.parentNode, n) : e.nodeType === 1 && Ac(e, n), Ji(e)) : Ac(Ge, n.stateNode));
      break;
    case 4:
      r = Ge, o = Gt, Ge = n.stateNode.containerInfo, Gt = !0, Hn(e, t, n), Ge = r, Gt = o;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Je && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var s = o, l = s.destroy;
          s = s.tag, l !== void 0 && (s & 2 || s & 4) && md(n, t, l), o = o.next;
        } while (o !== r);
      }
      Hn(e, t, n);
      break;
    case 1:
      if (!Je && (No(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (a) {
        Pe(n, t, a);
      }
      Hn(e, t, n);
      break;
    case 21:
      Hn(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (Je = (r = Je) || n.memoizedState !== null, Hn(e, t, n), Je = r) : Hn(e, t, n);
      break;
    default:
      Hn(e, t, n);
  }
}
function xm(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new Ab()), t.forEach(function(r) {
      var o = Gb.bind(null, e, r);
      n.has(r) || (n.add(r), r.then(o, o));
    });
  }
}
function Vt(e, t) {
  var n = t.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var o = n[r];
    try {
      var s = e, l = t, a = l;
      e: for (; a !== null; ) {
        switch (a.tag) {
          case 5:
            Ge = a.stateNode, Gt = !1;
            break e;
          case 3:
            Ge = a.stateNode.containerInfo, Gt = !0;
            break e;
          case 4:
            Ge = a.stateNode.containerInfo, Gt = !0;
            break e;
        }
        a = a.return;
      }
      if (Ge === null) throw Error(H(160));
      Gy(s, l, o), Ge = null, Gt = !1;
      var c = o.alternate;
      c !== null && (c.return = null), o.return = null;
    } catch (u) {
      Pe(o, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Ky(t, e), t = t.sibling;
}
function Ky(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Vt(t, e), on(e), r & 4) {
        try {
          $i(3, e, e.return), za(3, e);
        } catch (x) {
          Pe(e, e.return, x);
        }
        try {
          $i(5, e, e.return);
        } catch (x) {
          Pe(e, e.return, x);
        }
      }
      break;
    case 1:
      Vt(t, e), on(e), r & 512 && n !== null && No(n, n.return);
      break;
    case 5:
      if (Vt(t, e), on(e), r & 512 && n !== null && No(n, n.return), e.flags & 32) {
        var o = e.stateNode;
        try {
          Yi(o, "");
        } catch (x) {
          Pe(e, e.return, x);
        }
      }
      if (r & 4 && (o = e.stateNode, o != null)) {
        var s = e.memoizedProps, l = n !== null ? n.memoizedProps : s, a = e.type, c = e.updateQueue;
        if (e.updateQueue = null, c !== null) try {
          a === "input" && s.type === "radio" && s.name != null && mv(o, s), Bu(a, l);
          var u = Bu(a, s);
          for (l = 0; l < c.length; l += 2) {
            var p = c[l], f = c[l + 1];
            p === "style" ? wv(o, f) : p === "dangerouslySetInnerHTML" ? yv(o, f) : p === "children" ? Yi(o, f) : bf(o, p, f, u);
          }
          switch (a) {
            case "input":
              Ou(o, s);
              break;
            case "textarea":
              gv(o, s);
              break;
            case "select":
              var m = o._wrapperState.wasMultiple;
              o._wrapperState.wasMultiple = !!s.multiple;
              var d = s.value;
              d != null ? _o(o, !!s.multiple, d, !1) : m !== !!s.multiple && (s.defaultValue != null ? _o(
                o,
                !!s.multiple,
                s.defaultValue,
                !0
              ) : _o(o, !!s.multiple, s.multiple ? [] : "", !1));
          }
          o[os] = s;
        } catch (x) {
          Pe(e, e.return, x);
        }
      }
      break;
    case 6:
      if (Vt(t, e), on(e), r & 4) {
        if (e.stateNode === null) throw Error(H(162));
        o = e.stateNode, s = e.memoizedProps;
        try {
          o.nodeValue = s;
        } catch (x) {
          Pe(e, e.return, x);
        }
      }
      break;
    case 3:
      if (Vt(t, e), on(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Ji(t.containerInfo);
      } catch (x) {
        Pe(e, e.return, x);
      }
      break;
    case 4:
      Vt(t, e), on(e);
      break;
    case 13:
      Vt(t, e), on(e), o = e.child, o.flags & 8192 && (s = o.memoizedState !== null, o.stateNode.isHidden = s, !s || o.alternate !== null && o.alternate.memoizedState !== null || (np = Ie())), r & 4 && xm(e);
      break;
    case 22:
      if (p = n !== null && n.memoizedState !== null, e.mode & 1 ? (Je = (u = Je) || p, Vt(t, e), Je = u) : Vt(t, e), on(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !p && e.mode & 1) for (X = e, p = e.child; p !== null; ) {
          for (f = X = p; X !== null; ) {
            switch (m = X, d = m.child, m.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                $i(4, m, m.return);
                break;
              case 1:
                No(m, m.return);
                var g = m.stateNode;
                if (typeof g.componentWillUnmount == "function") {
                  r = m, n = m.return;
                  try {
                    t = r, g.props = t.memoizedProps, g.state = t.memoizedState, g.componentWillUnmount();
                  } catch (x) {
                    Pe(r, n, x);
                  }
                }
                break;
              case 5:
                No(m, m.return);
                break;
              case 22:
                if (m.memoizedState !== null) {
                  Sm(f);
                  continue;
                }
            }
            d !== null ? (d.return = m, X = d) : Sm(f);
          }
          p = p.sibling;
        }
        e: for (p = null, f = e; ; ) {
          if (f.tag === 5) {
            if (p === null) {
              p = f;
              try {
                o = f.stateNode, u ? (s = o.style, typeof s.setProperty == "function" ? s.setProperty("display", "none", "important") : s.display = "none") : (a = f.stateNode, c = f.memoizedProps.style, l = c != null && c.hasOwnProperty("display") ? c.display : null, a.style.display = xv("display", l));
              } catch (x) {
                Pe(e, e.return, x);
              }
            }
          } else if (f.tag === 6) {
            if (p === null) try {
              f.stateNode.nodeValue = u ? "" : f.memoizedProps;
            } catch (x) {
              Pe(e, e.return, x);
            }
          } else if ((f.tag !== 22 && f.tag !== 23 || f.memoizedState === null || f === e) && f.child !== null) {
            f.child.return = f, f = f.child;
            continue;
          }
          if (f === e) break e;
          for (; f.sibling === null; ) {
            if (f.return === null || f.return === e) break e;
            p === f && (p = null), f = f.return;
          }
          p === f && (p = null), f.sibling.return = f.return, f = f.sibling;
        }
      }
      break;
    case 19:
      Vt(t, e), on(e), r & 4 && xm(e);
      break;
    case 21:
      break;
    default:
      Vt(
        t,
        e
      ), on(e);
  }
}
function on(e) {
  var t = e.flags;
  if (t & 2) {
    try {
      e: {
        for (var n = e.return; n !== null; ) {
          if (Uy(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(H(160));
      }
      switch (r.tag) {
        case 5:
          var o = r.stateNode;
          r.flags & 32 && (Yi(o, ""), r.flags &= -33);
          var s = ym(e);
          yd(e, s, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, a = ym(e);
          vd(e, a, l);
          break;
        default:
          throw Error(H(161));
      }
    } catch (c) {
      Pe(e, e.return, c);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function Lb(e, t, n) {
  X = e, Xy(e);
}
function Xy(e, t, n) {
  for (var r = (e.mode & 1) !== 0; X !== null; ) {
    var o = X, s = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || Qs;
      if (!l) {
        var a = o.alternate, c = a !== null && a.memoizedState !== null || Je;
        a = Qs;
        var u = Je;
        if (Qs = l, (Je = c) && !u) for (X = o; X !== null; ) l = X, c = l.child, l.tag === 22 && l.memoizedState !== null ? jm(o) : c !== null ? (c.return = l, X = c) : jm(o);
        for (; s !== null; ) X = s, Xy(s), s = s.sibling;
        X = o, Qs = a, Je = u;
      }
      wm(e);
    } else o.subtreeFlags & 8772 && s !== null ? (s.return = o, X = s) : wm(e);
  }
}
function wm(e) {
  for (; X !== null; ) {
    var t = X;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Je || za(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !Je) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : Wt(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var s = t.updateQueue;
            s !== null && om(t, s, r);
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
              om(t, l, n);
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
                var p = u.memoizedState;
                if (p !== null) {
                  var f = p.dehydrated;
                  f !== null && Ji(f);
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
            throw Error(H(163));
        }
        Je || t.flags & 512 && gd(t);
      } catch (m) {
        Pe(t, t.return, m);
      }
    }
    if (t === e) {
      X = null;
      break;
    }
    if (n = t.sibling, n !== null) {
      n.return = t.return, X = n;
      break;
    }
    X = t.return;
  }
}
function Sm(e) {
  for (; X !== null; ) {
    var t = X;
    if (t === e) {
      X = null;
      break;
    }
    var n = t.sibling;
    if (n !== null) {
      n.return = t.return, X = n;
      break;
    }
    X = t.return;
  }
}
function jm(e) {
  for (; X !== null; ) {
    var t = X;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            za(4, t);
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
      X = null;
      break;
    }
    var a = t.sibling;
    if (a !== null) {
      a.return = t.return, X = a;
      break;
    }
    X = t.return;
  }
}
var zb = Math.ceil, aa = Mn.ReactCurrentDispatcher, ep = Mn.ReactCurrentOwner, Ft = Mn.ReactCurrentBatchConfig, ue = 0, He = null, De = null, Ke = 0, xt = 0, Po = xr(0), Ae = 0, us = null, Br = 0, $a = 0, tp = 0, Vi = null, ct = null, np = 0, Uo = 1 / 0, wn = null, ca = !1, xd = null, sr = null, Zs = !1, Jn = null, ua = 0, Bi = 0, wd = null, El = -1, Rl = 0;
function ot() {
  return ue & 6 ? Ie() : El !== -1 ? El : El = Ie();
}
function lr(e) {
  return e.mode & 1 ? ue & 2 && Ke !== 0 ? Ke & -Ke : jb.transition !== null ? (Rl === 0 && (Rl = Dv()), Rl) : (e = pe, e !== 0 || (e = window.event, e = e === void 0 ? 16 : zv(e.type)), e) : 1;
}
function qt(e, t, n, r) {
  if (50 < Bi) throw Bi = 0, wd = null, Error(H(185));
  js(e, n, r), (!(ue & 2) || e !== He) && (e === He && (!(ue & 2) && ($a |= n), Ae === 4 && qn(e, Ke)), pt(e, r), n === 1 && ue === 0 && !(t.mode & 1) && (Uo = Ie() + 500, Aa && wr()));
}
function pt(e, t) {
  var n = e.callbackNode;
  j0(e, t);
  var r = Kl(e, e === He ? Ke : 0);
  if (r === 0) n !== null && Ih(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Ih(n), t === 1) e.tag === 0 ? Sb(bm.bind(null, e)) : oy(bm.bind(null, e)), vb(function() {
      !(ue & 6) && wr();
    }), n = null;
    else {
      switch (Tv(r)) {
        case 1:
          n = Nf;
          break;
        case 4:
          n = _v;
          break;
        case 16:
          n = Gl;
          break;
        case 536870912:
          n = Iv;
          break;
        default:
          n = Gl;
      }
      n = nx(n, Yy.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Yy(e, t) {
  if (El = -1, Rl = 0, ue & 6) throw Error(H(327));
  var n = e.callbackNode;
  if (Fo() && e.callbackNode !== n) return null;
  var r = Kl(e, e === He ? Ke : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = da(e, r);
  else {
    t = r;
    var o = ue;
    ue |= 2;
    var s = Qy();
    (He !== e || Ke !== t) && (wn = null, Uo = Ie() + 500, Or(e, t));
    do
      try {
        Bb();
        break;
      } catch (a) {
        qy(e, a);
      }
    while (!0);
    Vf(), aa.current = s, ue = o, De !== null ? t = 0 : (He = null, Ke = 0, t = Ae);
  }
  if (t !== 0) {
    if (t === 2 && (o = Ku(e), o !== 0 && (r = o, t = Sd(e, o))), t === 1) throw n = us, Or(e, 0), qn(e, r), pt(e, Ie()), n;
    if (t === 6) qn(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !$b(o) && (t = da(e, r), t === 2 && (s = Ku(e), s !== 0 && (r = s, t = Sd(e, s))), t === 1)) throw n = us, Or(e, 0), qn(e, r), pt(e, Ie()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(H(345));
        case 2:
          _r(e, ct, wn);
          break;
        case 3:
          if (qn(e, r), (r & 130023424) === r && (t = np + 500 - Ie(), 10 < t)) {
            if (Kl(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              ot(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = td(_r.bind(null, e, ct, wn), t);
            break;
          }
          _r(e, ct, wn);
          break;
        case 4:
          if (qn(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, o = -1; 0 < r; ) {
            var l = 31 - Yt(r);
            s = 1 << l, l = t[l], l > o && (o = l), r &= ~s;
          }
          if (r = o, r = Ie() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * zb(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = td(_r.bind(null, e, ct, wn), r);
            break;
          }
          _r(e, ct, wn);
          break;
        case 5:
          _r(e, ct, wn);
          break;
        default:
          throw Error(H(329));
      }
    }
  }
  return pt(e, Ie()), e.callbackNode === n ? Yy.bind(null, e) : null;
}
function Sd(e, t) {
  var n = Vi;
  return e.current.memoizedState.isDehydrated && (Or(e, t).flags |= 256), e = da(e, t), e !== 2 && (t = ct, ct = n, t !== null && jd(t)), e;
}
function jd(e) {
  ct === null ? ct = e : ct.push.apply(ct, e);
}
function $b(e) {
  for (var t = e; ; ) {
    if (t.flags & 16384) {
      var n = t.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var o = n[r], s = o.getSnapshot;
        o = o.value;
        try {
          if (!Zt(s(), o)) return !1;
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
function qn(e, t) {
  for (t &= ~tp, t &= ~$a, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - Yt(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function bm(e) {
  if (ue & 6) throw Error(H(327));
  Fo();
  var t = Kl(e, 0);
  if (!(t & 1)) return pt(e, Ie()), null;
  var n = da(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = Ku(e);
    r !== 0 && (t = r, n = Sd(e, r));
  }
  if (n === 1) throw n = us, Or(e, 0), qn(e, t), pt(e, Ie()), n;
  if (n === 6) throw Error(H(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, _r(e, ct, wn), pt(e, Ie()), null;
}
function rp(e, t) {
  var n = ue;
  ue |= 1;
  try {
    return e(t);
  } finally {
    ue = n, ue === 0 && (Uo = Ie() + 500, Aa && wr());
  }
}
function Hr(e) {
  Jn !== null && Jn.tag === 0 && !(ue & 6) && Fo();
  var t = ue;
  ue |= 1;
  var n = Ft.transition, r = pe;
  try {
    if (Ft.transition = null, pe = 1, e) return e();
  } finally {
    pe = r, Ft.transition = n, ue = t, !(ue & 6) && wr();
  }
}
function op() {
  xt = Po.current, be(Po);
}
function Or(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, gb(n)), De !== null) for (n = De.return; n !== null; ) {
    var r = n;
    switch (Lf(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Zl();
        break;
      case 3:
        Ho(), be(dt), be(tt), Kf();
        break;
      case 5:
        Gf(r);
        break;
      case 4:
        Ho();
        break;
      case 13:
        be(Ee);
        break;
      case 19:
        be(Ee);
        break;
      case 10:
        Bf(r.type._context);
        break;
      case 22:
      case 23:
        op();
    }
    n = n.return;
  }
  if (He = e, De = e = ar(e.current, null), Ke = xt = t, Ae = 0, us = null, tp = $a = Br = 0, ct = Vi = null, Mr !== null) {
    for (t = 0; t < Mr.length; t++) if (n = Mr[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var o = r.next, s = n.pending;
      if (s !== null) {
        var l = s.next;
        s.next = o, r.next = l;
      }
      n.pending = r;
    }
    Mr = null;
  }
  return e;
}
function qy(e, t) {
  do {
    var n = De;
    try {
      if (Vf(), bl.current = la, sa) {
        for (var r = Re.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        sa = !1;
      }
      if (Vr = 0, $e = Te = Re = null, zi = !1, ls = 0, ep.current = null, n === null || n.return === null) {
        Ae = 1, us = t, De = null;
        break;
      }
      e: {
        var s = e, l = n.return, a = n, c = t;
        if (t = Ke, a.flags |= 32768, c !== null && typeof c == "object" && typeof c.then == "function") {
          var u = c, p = a, f = p.tag;
          if (!(p.mode & 1) && (f === 0 || f === 11 || f === 15)) {
            var m = p.alternate;
            m ? (p.updateQueue = m.updateQueue, p.memoizedState = m.memoizedState, p.lanes = m.lanes) : (p.updateQueue = null, p.memoizedState = null);
          }
          var d = um(l);
          if (d !== null) {
            d.flags &= -257, dm(d, l, a, s, t), d.mode & 1 && cm(s, u, t), t = d, c = u;
            var g = t.updateQueue;
            if (g === null) {
              var x = /* @__PURE__ */ new Set();
              x.add(c), t.updateQueue = x;
            } else g.add(c);
            break e;
          } else {
            if (!(t & 1)) {
              cm(s, u, t), ip();
              break e;
            }
            c = Error(H(426));
          }
        } else if (ke && a.mode & 1) {
          var j = um(l);
          if (j !== null) {
            !(j.flags & 65536) && (j.flags |= 256), dm(j, l, a, s, t), zf(Wo(c, a));
            break e;
          }
        }
        s = c = Wo(c, a), Ae !== 4 && (Ae = 2), Vi === null ? Vi = [s] : Vi.push(s), s = l;
        do {
          switch (s.tag) {
            case 3:
              s.flags |= 65536, t &= -t, s.lanes |= t;
              var v = Ty(s, c, t);
              rm(s, v);
              break e;
            case 1:
              a = c;
              var y = s.type, w = s.stateNode;
              if (!(s.flags & 128) && (typeof y.getDerivedStateFromError == "function" || w !== null && typeof w.componentDidCatch == "function" && (sr === null || !sr.has(w)))) {
                s.flags |= 65536, t &= -t, s.lanes |= t;
                var b = My(s, a, t);
                rm(s, b);
                break e;
              }
          }
          s = s.return;
        } while (s !== null);
      }
      Jy(n);
    } catch (C) {
      t = C, De === n && n !== null && (De = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Qy() {
  var e = aa.current;
  return aa.current = la, e === null ? la : e;
}
function ip() {
  (Ae === 0 || Ae === 3 || Ae === 2) && (Ae = 4), He === null || !(Br & 268435455) && !($a & 268435455) || qn(He, Ke);
}
function da(e, t) {
  var n = ue;
  ue |= 2;
  var r = Qy();
  (He !== e || Ke !== t) && (wn = null, Or(e, t));
  do
    try {
      Vb();
      break;
    } catch (o) {
      qy(e, o);
    }
  while (!0);
  if (Vf(), ue = n, aa.current = r, De !== null) throw Error(H(261));
  return He = null, Ke = 0, Ae;
}
function Vb() {
  for (; De !== null; ) Zy(De);
}
function Bb() {
  for (; De !== null && !p0(); ) Zy(De);
}
function Zy(e) {
  var t = tx(e.alternate, e, xt);
  e.memoizedProps = e.pendingProps, t === null ? Jy(e) : De = t, ep.current = null;
}
function Jy(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = Fb(n, t), n !== null) {
        n.flags &= 32767, De = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Ae = 6, De = null;
        return;
      }
    } else if (n = Mb(n, t, xt), n !== null) {
      De = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      De = t;
      return;
    }
    De = t = e;
  } while (t !== null);
  Ae === 0 && (Ae = 5);
}
function _r(e, t, n) {
  var r = pe, o = Ft.transition;
  try {
    Ft.transition = null, pe = 1, Hb(e, t, n, r);
  } finally {
    Ft.transition = o, pe = r;
  }
  return null;
}
function Hb(e, t, n, r) {
  do
    Fo();
  while (Jn !== null);
  if (ue & 6) throw Error(H(327));
  n = e.finishedWork;
  var o = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(H(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var s = n.lanes | n.childLanes;
  if (b0(e, s), e === He && (De = He = null, Ke = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || Zs || (Zs = !0, nx(Gl, function() {
    return Fo(), null;
  })), s = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || s) {
    s = Ft.transition, Ft.transition = null;
    var l = pe;
    pe = 1;
    var a = ue;
    ue |= 4, ep.current = null, Ob(e, n), Ky(n, e), cb(Ju), Xl = !!Zu, Ju = Zu = null, e.current = n, Lb(n), h0(), ue = a, pe = l, Ft.transition = s;
  } else e.current = n;
  if (Zs && (Zs = !1, Jn = e, ua = o), s = e.pendingLanes, s === 0 && (sr = null), v0(n.stateNode), pt(e, Ie()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (ca) throw ca = !1, e = xd, xd = null, e;
  return ua & 1 && e.tag !== 0 && Fo(), s = e.pendingLanes, s & 1 ? e === wd ? Bi++ : (Bi = 0, wd = e) : Bi = 0, wr(), null;
}
function Fo() {
  if (Jn !== null) {
    var e = Tv(ua), t = Ft.transition, n = pe;
    try {
      if (Ft.transition = null, pe = 16 > e ? 16 : e, Jn === null) var r = !1;
      else {
        if (e = Jn, Jn = null, ua = 0, ue & 6) throw Error(H(331));
        var o = ue;
        for (ue |= 4, X = e.current; X !== null; ) {
          var s = X, l = s.child;
          if (X.flags & 16) {
            var a = s.deletions;
            if (a !== null) {
              for (var c = 0; c < a.length; c++) {
                var u = a[c];
                for (X = u; X !== null; ) {
                  var p = X;
                  switch (p.tag) {
                    case 0:
                    case 11:
                    case 15:
                      $i(8, p, s);
                  }
                  var f = p.child;
                  if (f !== null) f.return = p, X = f;
                  else for (; X !== null; ) {
                    p = X;
                    var m = p.sibling, d = p.return;
                    if (Wy(p), p === u) {
                      X = null;
                      break;
                    }
                    if (m !== null) {
                      m.return = d, X = m;
                      break;
                    }
                    X = d;
                  }
                }
              }
              var g = s.alternate;
              if (g !== null) {
                var x = g.child;
                if (x !== null) {
                  g.child = null;
                  do {
                    var j = x.sibling;
                    x.sibling = null, x = j;
                  } while (x !== null);
                }
              }
              X = s;
            }
          }
          if (s.subtreeFlags & 2064 && l !== null) l.return = s, X = l;
          else e: for (; X !== null; ) {
            if (s = X, s.flags & 2048) switch (s.tag) {
              case 0:
              case 11:
              case 15:
                $i(9, s, s.return);
            }
            var v = s.sibling;
            if (v !== null) {
              v.return = s.return, X = v;
              break e;
            }
            X = s.return;
          }
        }
        var y = e.current;
        for (X = y; X !== null; ) {
          l = X;
          var w = l.child;
          if (l.subtreeFlags & 2064 && w !== null) w.return = l, X = w;
          else e: for (l = y; X !== null; ) {
            if (a = X, a.flags & 2048) try {
              switch (a.tag) {
                case 0:
                case 11:
                case 15:
                  za(9, a);
              }
            } catch (C) {
              Pe(a, a.return, C);
            }
            if (a === l) {
              X = null;
              break e;
            }
            var b = a.sibling;
            if (b !== null) {
              b.return = a.return, X = b;
              break e;
            }
            X = a.return;
          }
        }
        if (ue = o, wr(), dn && typeof dn.onPostCommitFiberRoot == "function") try {
          dn.onPostCommitFiberRoot(Ia, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      pe = n, Ft.transition = t;
    }
  }
  return !1;
}
function Cm(e, t, n) {
  t = Wo(n, t), t = Ty(e, t, 1), e = ir(e, t, 1), t = ot(), e !== null && (js(e, 1, t), pt(e, t));
}
function Pe(e, t, n) {
  if (e.tag === 3) Cm(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      Cm(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (sr === null || !sr.has(r))) {
        e = Wo(n, e), e = My(t, e, 1), t = ir(t, e, 1), e = ot(), t !== null && (js(t, 1, e), pt(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function Wb(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = ot(), e.pingedLanes |= e.suspendedLanes & n, He === e && (Ke & n) === n && (Ae === 4 || Ae === 3 && (Ke & 130023424) === Ke && 500 > Ie() - np ? Or(e, 0) : tp |= n), pt(e, t);
}
function ex(e, t) {
  t === 0 && (e.mode & 1 ? (t = Bs, Bs <<= 1, !(Bs & 130023424) && (Bs = 4194304)) : t = 1);
  var n = ot();
  e = Nn(e, t), e !== null && (js(e, t, n), pt(e, n));
}
function Ub(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), ex(e, n);
}
function Gb(e, t) {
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
      throw Error(H(314));
  }
  r !== null && r.delete(t), ex(e, n);
}
var tx;
tx = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || dt.current) ut = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return ut = !1, Tb(e, t, n);
    ut = !!(e.flags & 131072);
  }
  else ut = !1, ke && t.flags & 1048576 && iy(t, ta, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      kl(e, t), e = t.pendingProps;
      var o = $o(t, tt.current);
      Mo(t, n), o = Yf(null, t, r, e, o, n);
      var s = qf();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, ft(r) ? (s = !0, Jl(t)) : s = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Wf(t), o.updater = La, t.stateNode = o, o._reactInternals = t, ad(t, r, e, n), t = dd(null, t, r, !0, s, n)) : (t.tag = 0, ke && s && Of(t), rt(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch (kl(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = Xb(r), e = Wt(r, e), o) {
          case 0:
            t = ud(null, t, r, e, n);
            break e;
          case 1:
            t = hm(null, t, r, e, n);
            break e;
          case 11:
            t = fm(null, t, r, e, n);
            break e;
          case 14:
            t = pm(null, t, r, Wt(r.type, e), n);
            break e;
        }
        throw Error(H(
          306,
          r,
          ""
        ));
      }
      return t;
    case 0:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Wt(r, o), ud(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Wt(r, o), hm(e, t, r, o, n);
    case 3:
      e: {
        if (Ly(t), e === null) throw Error(H(387));
        r = t.pendingProps, s = t.memoizedState, o = s.element, dy(e, t), oa(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, s.isDehydrated) if (s = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = s, t.memoizedState = s, t.flags & 256) {
          o = Wo(Error(H(423)), t), t = mm(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Wo(Error(H(424)), t), t = mm(e, t, r, n, o);
          break e;
        } else for (St = or(t.stateNode.containerInfo.firstChild), jt = t, ke = !0, Kt = null, n = cy(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (Vo(), r === o) {
            t = Pn(e, t, n);
            break e;
          }
          rt(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return fy(t), e === null && id(t), r = t.type, o = t.pendingProps, s = e !== null ? e.memoizedProps : null, l = o.children, ed(r, o) ? l = null : s !== null && ed(r, s) && (t.flags |= 32), Oy(e, t), rt(e, t, l, n), t.child;
    case 6:
      return e === null && id(t), null;
    case 13:
      return zy(e, t, n);
    case 4:
      return Uf(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Bo(t, null, r, n) : rt(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Wt(r, o), fm(e, t, r, o, n);
    case 7:
      return rt(e, t, t.pendingProps, n), t.child;
    case 8:
      return rt(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return rt(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, s = t.memoizedProps, l = o.value, we(na, r._currentValue), r._currentValue = l, s !== null) if (Zt(s.value, l)) {
          if (s.children === o.children && !dt.current) {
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
                    var p = u.pending;
                    p === null ? c.next = c : (c.next = p.next, p.next = c), u.pending = c;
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
            if (l = s.return, l === null) throw Error(H(341));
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
        rt(e, t, o.children, n), t = t.child;
      }
      return t;
    case 9:
      return o = t.type, r = t.pendingProps.children, Mo(t, n), o = At(o), r = r(o), t.flags |= 1, rt(e, t, r, n), t.child;
    case 14:
      return r = t.type, o = Wt(r, t.pendingProps), o = Wt(r.type, o), pm(e, t, r, o, n);
    case 15:
      return Fy(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Wt(r, o), kl(e, t), t.tag = 1, ft(r) ? (e = !0, Jl(t)) : e = !1, Mo(t, n), Dy(t, r, o), ad(t, r, o, n), dd(null, t, r, !0, e, n);
    case 19:
      return $y(e, t, n);
    case 22:
      return Ay(e, t, n);
  }
  throw Error(H(156, t.tag));
};
function nx(e, t) {
  return Pv(e, t);
}
function Kb(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Tt(e, t, n, r) {
  return new Kb(e, t, n, r);
}
function sp(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Xb(e) {
  if (typeof e == "function") return sp(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === kf) return 11;
    if (e === Ef) return 14;
  }
  return 2;
}
function ar(e, t) {
  var n = e.alternate;
  return n === null ? (n = Tt(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Nl(e, t, n, r, o, s) {
  var l = 2;
  if (r = e, typeof e == "function") sp(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case xo:
      return Lr(n.children, o, s, t);
    case Cf:
      l = 8, o |= 8;
      break;
    case Du:
      return e = Tt(12, n, t, o | 2), e.elementType = Du, e.lanes = s, e;
    case Tu:
      return e = Tt(13, n, t, o), e.elementType = Tu, e.lanes = s, e;
    case Mu:
      return e = Tt(19, n, t, o), e.elementType = Mu, e.lanes = s, e;
    case fv:
      return Va(n, o, s, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case uv:
          l = 10;
          break e;
        case dv:
          l = 9;
          break e;
        case kf:
          l = 11;
          break e;
        case Ef:
          l = 14;
          break e;
        case Un:
          l = 16, r = null;
          break e;
      }
      throw Error(H(130, e == null ? e : typeof e, ""));
  }
  return t = Tt(l, n, t, o), t.elementType = e, t.type = r, t.lanes = s, t;
}
function Lr(e, t, n, r) {
  return e = Tt(7, e, r, t), e.lanes = n, e;
}
function Va(e, t, n, r) {
  return e = Tt(22, e, r, t), e.elementType = fv, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function Wc(e, t, n) {
  return e = Tt(6, e, null, t), e.lanes = n, e;
}
function Uc(e, t, n) {
  return t = Tt(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function Yb(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = kc(0), this.expirationTimes = kc(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = kc(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function lp(e, t, n, r, o, s, l, a, c) {
  return e = new Yb(e, t, n, a, c), t === 1 ? (t = 1, s === !0 && (t |= 8)) : t = 0, s = Tt(3, null, null, t), e.current = s, s.stateNode = e, s.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Wf(s), e;
}
function qb(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: yo, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function rx(e) {
  if (!e) return pr;
  e = e._reactInternals;
  e: {
    if (Qr(e) !== e || e.tag !== 1) throw Error(H(170));
    var t = e;
    do {
      switch (t.tag) {
        case 3:
          t = t.stateNode.context;
          break e;
        case 1:
          if (ft(t.type)) {
            t = t.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      t = t.return;
    } while (t !== null);
    throw Error(H(171));
  }
  if (e.tag === 1) {
    var n = e.type;
    if (ft(n)) return ry(e, n, t);
  }
  return t;
}
function ox(e, t, n, r, o, s, l, a, c) {
  return e = lp(n, r, !0, e, o, s, l, a, c), e.context = rx(null), n = e.current, r = ot(), o = lr(n), s = kn(r, o), s.callback = t ?? null, ir(n, s, o), e.current.lanes = o, js(e, o, r), pt(e, r), e;
}
function Ba(e, t, n, r) {
  var o = t.current, s = ot(), l = lr(o);
  return n = rx(n), t.context === null ? t.context = n : t.pendingContext = n, t = kn(s, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = ir(o, t, l), e !== null && (qt(e, o, l, s), jl(e, o, l)), l;
}
function fa(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function km(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function ap(e, t) {
  km(e, t), (e = e.alternate) && km(e, t);
}
function Qb() {
  return null;
}
var ix = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function cp(e) {
  this._internalRoot = e;
}
Ha.prototype.render = cp.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(H(409));
  Ba(e, t, null, null);
};
Ha.prototype.unmount = cp.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Hr(function() {
      Ba(null, e, null, null);
    }), t[Rn] = null;
  }
};
function Ha(e) {
  this._internalRoot = e;
}
Ha.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = Av();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < Yn.length && t !== 0 && t < Yn[n].priority; n++) ;
    Yn.splice(n, 0, e), n === 0 && Lv(e);
  }
};
function up(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Wa(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function Em() {
}
function Zb(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var s = r;
      r = function() {
        var u = fa(l);
        s.call(u);
      };
    }
    var l = ox(t, r, e, 0, null, !1, !1, "", Em);
    return e._reactRootContainer = l, e[Rn] = l.current, ns(e.nodeType === 8 ? e.parentNode : e), Hr(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var a = r;
    r = function() {
      var u = fa(c);
      a.call(u);
    };
  }
  var c = lp(e, 0, !1, null, null, !1, !1, "", Em);
  return e._reactRootContainer = c, e[Rn] = c.current, ns(e.nodeType === 8 ? e.parentNode : e), Hr(function() {
    Ba(t, c, n, r);
  }), c;
}
function Ua(e, t, n, r, o) {
  var s = n._reactRootContainer;
  if (s) {
    var l = s;
    if (typeof o == "function") {
      var a = o;
      o = function() {
        var c = fa(l);
        a.call(c);
      };
    }
    Ba(t, l, e, o);
  } else l = Zb(n, t, e, o, r);
  return fa(l);
}
Mv = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = Di(t.pendingLanes);
        n !== 0 && (Pf(t, n | 1), pt(t, Ie()), !(ue & 6) && (Uo = Ie() + 500, wr()));
      }
      break;
    case 13:
      Hr(function() {
        var r = Nn(e, 1);
        if (r !== null) {
          var o = ot();
          qt(r, e, 1, o);
        }
      }), ap(e, 1);
  }
};
_f = function(e) {
  if (e.tag === 13) {
    var t = Nn(e, 134217728);
    if (t !== null) {
      var n = ot();
      qt(t, e, 134217728, n);
    }
    ap(e, 134217728);
  }
};
Fv = function(e) {
  if (e.tag === 13) {
    var t = lr(e), n = Nn(e, t);
    if (n !== null) {
      var r = ot();
      qt(n, e, t, r);
    }
    ap(e, t);
  }
};
Av = function() {
  return pe;
};
Ov = function(e, t) {
  var n = pe;
  try {
    return pe = e, t();
  } finally {
    pe = n;
  }
};
Wu = function(e, t, n) {
  switch (t) {
    case "input":
      if (Ou(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Fa(r);
            if (!o) throw Error(H(90));
            hv(r), Ou(r, o);
          }
        }
      }
      break;
    case "textarea":
      gv(e, n);
      break;
    case "select":
      t = n.value, t != null && _o(e, !!n.multiple, t, !1);
  }
};
bv = rp;
Cv = Hr;
var Jb = { usingClientEntryPoint: !1, Events: [Cs, bo, Fa, Sv, jv, rp] }, vi = { findFiberByHostInstance: Tr, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, eC = { bundleType: vi.bundleType, version: vi.version, rendererPackageName: vi.rendererPackageName, rendererConfig: vi.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Mn.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Rv(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: vi.findFiberByHostInstance || Qb, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Js = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Js.isDisabled && Js.supportsFiber) try {
    Ia = Js.inject(eC), dn = Js;
  } catch {
  }
}
kt.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Jb;
kt.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!up(t)) throw Error(H(200));
  return qb(e, t, null, n);
};
kt.createRoot = function(e, t) {
  if (!up(e)) throw Error(H(299));
  var n = !1, r = "", o = ix;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = lp(e, 1, !1, null, null, n, !1, r, o), e[Rn] = t.current, ns(e.nodeType === 8 ? e.parentNode : e), new cp(t);
};
kt.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(H(188)) : (e = Object.keys(e).join(","), Error(H(268, e)));
  return e = Rv(t), e = e === null ? null : e.stateNode, e;
};
kt.flushSync = function(e) {
  return Hr(e);
};
kt.hydrate = function(e, t, n) {
  if (!Wa(t)) throw Error(H(200));
  return Ua(null, e, t, !0, n);
};
kt.hydrateRoot = function(e, t, n) {
  if (!up(e)) throw Error(H(405));
  var r = n != null && n.hydratedSources || null, o = !1, s = "", l = ix;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (s = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = ox(t, null, e, 1, n ?? null, o, !1, s, l), e[Rn] = t.current, ns(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
    n,
    o
  );
  return new Ha(t);
};
kt.render = function(e, t, n) {
  if (!Wa(t)) throw Error(H(200));
  return Ua(null, e, t, !1, n);
};
kt.unmountComponentAtNode = function(e) {
  if (!Wa(e)) throw Error(H(40));
  return e._reactRootContainer ? (Hr(function() {
    Ua(null, null, e, !1, function() {
      e._reactRootContainer = null, e[Rn] = null;
    });
  }), !0) : !1;
};
kt.unstable_batchedUpdates = rp;
kt.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Wa(n)) throw Error(H(200));
  if (e == null || e._reactInternals === void 0) throw Error(H(38));
  return Ua(e, t, n, !1, r);
};
kt.version = "18.3.1-next-f1338f8080-20240426";
function sx() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(sx);
    } catch (e) {
      console.error(e);
    }
}
sx(), sv.exports = kt;
var Mt = sv.exports, lx = !!(typeof window < "u" && window.document && window.document.createElement), tC = Object.defineProperty, ei = (e, t) => tC(e, "name", { value: t, configurable: !0 });
function ye(e, t, { checkForDefaultPrevented: n = !0 } = {}) {
  return /* @__PURE__ */ ei(function(o) {
    if (e == null || e(o), n === !1 || !o || !o.defaultPrevented)
      return t == null ? void 0 : t(o);
  }, "handleEvent");
}
ei(ye, "composeEventHandlers");
function nC(e) {
  var t;
  if (!lx)
    throw new Error("Cannot access window outside of the DOM");
  return ((t = e == null ? void 0 : e.ownerDocument) == null ? void 0 : t.defaultView) ?? window;
}
ei(nC, "getOwnerWindow");
function bd(e) {
  if (!lx)
    throw new Error("Cannot access document outside of the DOM");
  return (e == null ? void 0 : e.ownerDocument) ?? document;
}
ei(bd, "getOwnerDocument");
function ax(e, t = !1) {
  const { activeElement: n } = bd(e);
  if (!(n != null && n.nodeName))
    return null;
  if (cx(n) && n.contentDocument)
    return ax(n.contentDocument.body, t);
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
ei(ax, "getActiveElement");
function cx(e) {
  return e.tagName === "IFRAME";
}
ei(cx, "isFrame");
var rC = Object.defineProperty, Dt = (e, t) => rC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function oC(e, t) {
  const n = h.createContext(t);
  n.displayName = e + "Context";
  const r = /* @__PURE__ */ Dt((s) => {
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
  return Dt(o, "useContext"), [r, o];
}
Dt(oC, "createContext");
// @__NO_SIDE_EFFECTS__
function Sr(e, t = []) {
  let n = [];
  function r(s, l) {
    const a = h.createContext(l);
    a.displayName = s + "Context";
    const c = n.length;
    n = [...n, l];
    const u = /* @__PURE__ */ Dt((f) => {
      var v;
      const { scope: m, children: d, ...g } = f, x = ((v = m == null ? void 0 : m[e]) == null ? void 0 : v[c]) || a, j = h.useMemo(() => g, Object.values(g));
      return /* @__PURE__ */ i.jsx(x.Provider, { value: j, children: d });
    }, "Provider");
    u.displayName = s + "Provider";
    function p(f, m, d = {}) {
      var v;
      const { optional: g = !1 } = d, x = ((v = m == null ? void 0 : m[e]) == null ? void 0 : v[c]) || a, j = h.useContext(x);
      if (j) return j;
      if (l !== void 0) return l;
      if (!g)
        throw new Error(`\`${f}\` must be used within \`${s}\``);
    }
    return Dt(p, "useContext"), [u, p];
  }
  Dt(r, "createContext");
  const o = /* @__PURE__ */ Dt(() => {
    const s = n.map((l) => h.createContext(l));
    return /* @__PURE__ */ Dt(function(a) {
      const c = (a == null ? void 0 : a[e]) || s;
      return h.useMemo(
        () => ({ [`__scope${e}`]: { ...a, [e]: c } }),
        [a, c]
      );
    }, "useScope");
  }, "createScope");
  return o.scopeName = e, [r, ux(o, ...t)];
}
Dt(Sr, "createContextScope");
function ux(...e) {
  const t = e[0];
  if (e.length === 1) return t;
  const n = /* @__PURE__ */ Dt(() => {
    const r = e.map((o) => ({
      useScope: o(),
      scopeName: o.scopeName
    }));
    return /* @__PURE__ */ Dt(function(s) {
      const l = r.reduce((a, { useScope: c, scopeName: u }) => {
        const f = c(s)[`__scope${u}`];
        return { ...a, ...f };
      }, {});
      return h.useMemo(() => ({ [`__scope${t.scopeName}`]: l }), [l]);
    }, "useComposedScopes");
  }, "createScope");
  return n.scopeName = t.scopeName, n;
}
Dt(ux, "composeContextScopes");
var iC = Object.defineProperty, dp = (e, t) => iC(e, "name", { value: t, configurable: !0 });
function Cd(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
dp(Cd, "setRef");
function Wr(...e) {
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
dp(Wr, "composeRefs");
function Se(...e) {
  return h.useCallback(Wr(...e), e);
}
dp(Se, "useComposedRefs");
var sC = Object.defineProperty, dx = (e, t) => sC(e, "name", { value: t, configurable: !0 });
function lC(e) {
  return !(!e || {}.toString.call(e) !== "[object Function]");
}
dx(lC, "isFunction");
function fx(e) {
  return typeof e == "object" && e !== null && "then" in e;
}
dx(fx, "isPromiseLike");
var aC = Object.defineProperty, px = (e, t) => aC(e, "name", { value: t, configurable: !0 }), Rm = mn[" use ".trim().toString()], cC = Symbol.for("react.lazy");
function fp(e) {
  return e != null && typeof e == "object" && "$$typeof" in e && e.$$typeof === cC && "_payload" in e && fx(e._payload);
}
px(fp, "isLazyComponent");
function hx(e) {
  let t = e;
  for (; fp(t) && typeof Rm == "function"; )
    t = Rm(t._payload);
  return t;
}
px(hx, "useUnwrappedLazy");
var uC = Object.defineProperty, gn = (e, t) => uC(e, "name", { value: t, configurable: !0 }), Nm = mn[" use ".trim().toString()];
// @__NO_SIDE_EFFECTS__
function _n(e) {
  const t = h.forwardRef((n, r) => {
    let { children: o, ...s } = n, l = null, a = !1;
    const c = [];
    o = hx(o), h.Children.forEach(o, (m) => {
      var d;
      if (yx(m)) {
        a = !0;
        const g = m;
        let x = "child" in g.props ? g.props.child : g.props.children;
        for (; fp(x) && typeof Nm == "function"; )
          x = Nm(x._payload);
        l = fC(g, x), c.push((d = l == null ? void 0 : l.props) == null ? void 0 : d.children);
      } else
        c.push(m);
    }), l ? l = h.cloneElement(l, void 0, c) : (
      // A `Slottable` was found but it didn't resolve to a single element (e.g.
      // it wrapped multiple elements, text, or a render-prop `child` that
      // wasn't an element). Don't fall back to treating the `Slottable` wrapper
      // itself as the slot target — throw a descriptive error below instead.
      !a && h.Children.count(o) === 1 && h.isValidElement(o) && (l = o)
    );
    const u = l ? vx(l) : void 0, p = Se(r, u);
    if (!l) {
      if (o || o === 0)
        throw new Error(
          a ? hC(e) : pC(e)
        );
      return o;
    }
    const f = gx(s, l.props ?? {});
    return l.type !== h.Fragment && (f.ref = r ? p : u), h.cloneElement(l, f);
  });
  return t.displayName = `${e}.Slot`, t;
}
gn(_n, "createSlot");
var mx = Symbol.for("radix.slottable");
// @__NO_SIDE_EFFECTS__
function dC(e) {
  const t = /* @__PURE__ */ gn((n) => "child" in n ? n.children(n.child) : n.children, "Slottable");
  return t.displayName = `${e}.Slottable`, t.__radixId = mx, t;
}
gn(dC, "createSlottable");
var fC = /* @__PURE__ */ gn((e, t) => "child" in e.props ? h.isValidElement(t) ? h.cloneElement(t, void 0, e.props.children(t.props.children)) : null : h.isValidElement(t) ? t : null, "getSlottableElementFromSlottable");
function gx(e, t) {
  const n = { ...t };
  for (const r in t) {
    const o = e[r], s = t[r];
    /^on[A-Z]/.test(r) ? o && s ? n[r] = (...a) => {
      const c = s(...a);
      return o(...a), c;
    } : o && (n[r] = o) : r === "style" ? n[r] = { ...o, ...s } : r === "className" ? n[r] = [o, s].filter(Boolean).join(" ") : r === "aria-describedby" && (n[r] = xx(s, o));
  }
  return { ...e, ...n };
}
gn(gx, "mergeProps");
function vx(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
gn(vx, "getElementRef");
function yx(e) {
  return h.isValidElement(e) && typeof e.type == "function" && "__radixId" in e.type && e.type.__radixId === mx;
}
gn(yx, "isSlottable");
function xx(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
gn(xx, "concatAriaDescribedby");
var pC = /* @__PURE__ */ gn((e) => `${e} failed to slot onto its children. Expected a single React element child or \`Slottable\`.`, "createSlotError"), hC = /* @__PURE__ */ gn((e) => `${e} failed to slot onto its \`Slottable\`. Expected \`Slottable\` to receive a single React element child.`, "createSlottableError"), Be = globalThis != null && globalThis.document ? h.useLayoutEffect : () => {
}, mC = Object.defineProperty, Fe = (e, t) => mC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function wx(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ Sr(t), [o, s] = n(
    t,
    { collectionRef: { current: null }, itemMap: /* @__PURE__ */ new Map() }
  ), l = /* @__PURE__ */ Fe((x) => {
    const { scope: j, children: v } = x, y = h.useRef(null), w = h.useRef(/* @__PURE__ */ new Map()).current;
    return /* @__PURE__ */ i.jsx(o, { scope: j, itemMap: w, collectionRef: y, children: v });
  }, "CollectionProvider");
  l.displayName = t;
  const a = e + "CollectionSlot", c = /* @__PURE__ */ _n(a), u = h.forwardRef(
    (x, j) => {
      const { scope: v, children: y } = x, w = s(a, v), b = Se(j, w.collectionRef);
      return /* @__PURE__ */ i.jsx(c, { ref: b, children: y });
    }
  );
  u.displayName = a;
  const p = e + "CollectionItemSlot", f = "data-radix-collection-item", m = /* @__PURE__ */ _n(p), d = h.forwardRef(
    (x, j) => {
      const { scope: v, children: y, ...w } = x, b = h.useRef(null), C = Se(j, b), E = s(p, v);
      return h.useEffect(() => (E.itemMap.set(b, { ref: b, ...w }), () => void E.itemMap.delete(b))), /* @__PURE__ */ i.jsx(m, { [f]: "", ref: C, children: y });
    }
  );
  d.displayName = p;
  function g(x) {
    const j = s(e + "CollectionConsumer", x);
    return h.useCallback(() => {
      const y = j.collectionRef.current;
      if (!y) return [];
      const w = Array.from(y.querySelectorAll(`[${f}]`));
      return Array.from(j.itemMap.values()).sort(
        (E, k) => w.indexOf(E.ref.current) - w.indexOf(k.ref.current)
      );
    }, [j.collectionRef, j.itemMap]);
  }
  return Fe(g, "useCollection"), [
    { Provider: l, Slot: u, ItemSlot: d },
    g,
    r
  ];
}
Fe(wx, "createCollection");
var Pm = /* @__PURE__ */ new WeakMap(), _e, wt, el = (wt = class extends Map {
  constructor(n) {
    super(n);
    yh(this, _e);
    xc(this, _e, [...super.keys()]), Pm.set(this, !0);
  }
  set(n, r) {
    return Pm.get(this) && !this.has(n) && Ue(this, _e).push(n), super.set(n, r), this;
  }
  /**
   * Sets a key-value pair so that it ends up at the given index.
   * - Existing keys are moved
   * - Negative indices count from the end of the resulting dictionary, so
   *   inserting at -1 makes the item the last one, -2 the second to last, etc.
   * - Out-of-range indices are clamped
   */
  insert(n, r, o) {
    const s = this.has(r), l = s ? this.size : this.size + 1, a = pp(n), c = a >= 0 ? Math.min(a, l - 1) : Math.max(l + a, 0);
    if (s ? Ue(this, _e).indexOf(r) === c : c === this.size)
      return this.set(r, o), this;
    const u = Ue(this, _e).filter((f) => f !== r);
    u.splice(c, 0, r);
    const p = u.map((f) => [
      f,
      f === r ? o : this.get(f)
    ]);
    this.clear();
    for (const [f, m] of p)
      this.set(f, m);
    return this;
  }
  with(n, r, o) {
    const s = new wt(this);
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
    const r = Pl(Ue(this, _e), n);
    if (r !== void 0)
      return this.get(r);
  }
  entryAt(n) {
    const r = Pl(Ue(this, _e), n);
    if (r !== void 0)
      return [r, this.get(r)];
  }
  indexOf(n) {
    return Ue(this, _e).indexOf(n);
  }
  keyAt(n) {
    return Pl(Ue(this, _e), n);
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
    return new wt(o);
  }
  map(n, r) {
    const o = [];
    let s = 0;
    for (const l of this)
      o.push([l[0], Reflect.apply(n, r, [l, s, this])]), s++;
    return new wt(o);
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
    return new wt(r);
  }
  toReversed() {
    const n = new wt();
    for (let r = this.size - 1; r >= 0; r--) {
      const o = this.keyAt(r), s = this.get(o);
      n.set(o, s);
    }
    return n;
  }
  toSpliced(...n) {
    const r = [...this.entries()];
    return r.splice(...n), new wt(r);
  }
  slice(n, r) {
    const o = new wt();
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
}, _e = new WeakMap(), Fe(wt, "OrderedDict"), wt);
function Pl(e, t) {
  if ("at" in Array.prototype)
    return Array.prototype.at.call(e, t);
  const n = Sx(e, t);
  return n === -1 ? void 0 : e[n];
}
Fe(Pl, "at");
function Sx(e, t) {
  const n = e.length, r = pp(t), o = r >= 0 ? r : n + r;
  return o < 0 || o >= n ? -1 : o;
}
Fe(Sx, "toSafeIndex");
function pp(e) {
  return e !== e || e === 0 ? 0 : Math.trunc(e);
}
Fe(pp, "toSafeInteger");
// @__NO_SIDE_EFFECTS__
function gC(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ Sr(t), [o, s] = n(t);
  o.displayName = e + "CollectionStableContextProvider";
  const [l, a] = n(t);
  l.displayName = e + "CollectionStatefulContextProvider";
  const c = /* @__PURE__ */ Fe(({ state: E, ...k }) => E ? /* @__PURE__ */ i.jsx(p, { ...k, state: E }) : /* @__PURE__ */ i.jsx(u, { ...k }), "CollectionProvider");
  c.displayName = t;
  const u = /* @__PURE__ */ Fe((E) => {
    const k = y();
    return /* @__PURE__ */ i.jsx(p, { ...E, state: k });
  }, "CollectionInit");
  u.displayName = e + "CollectionInit";
  const p = /* @__PURE__ */ Fe((E) => {
    const { scope: k, children: S, state: M } = E, N = h.useRef(null), [T, z] = h.useState(
      null
    ), P = Se(N, z), [R, _] = M, L = h.useRef(
      new el()
    ), O = h.useCallback(() => {
      const D = L.current;
      return Cx(D) || D.sort(_l), D;
    }, []);
    return h.useEffect(() => {
      if (!T)
        return;
      const D = kx(() => {
        _((A) => {
          const I = A.toSorted(_l);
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
            children: S
          }
        )
      }
    );
  }, "CollectionProviderImpl");
  p.displayName = e + "CollectionProviderImpl";
  const f = e + "CollectionSlot", m = /* @__PURE__ */ _n(f), d = h.forwardRef(
    (E, k) => {
      const { scope: S, children: M } = E, N = s(f, S), T = Se(k, N.collectionElementRef);
      return /* @__PURE__ */ i.jsx(m, { ref: T, children: M });
    }
  );
  d.displayName = f;
  const g = e + "CollectionItemSlot", x = "data-radix-collection-item", j = /* @__PURE__ */ _n(g), v = h.forwardRef(
    (E, k) => {
      const { scope: S, children: M, ...N } = E, T = h.useRef(null), z = s(g, S), { setCollection: P, registryRef: R } = z, _ = h.useRef(N);
      jx(_.current, N) || (_.current = N);
      const L = _.current, O = h.useCallback(
        (I) => {
          const $ = R.current;
          I ? $.set(I, {
            ..._.current,
            element: I
          }) : T.current && $.delete(T.current);
        },
        [R]
      ), D = Se(k, O, T);
      Be(() => {
        const I = T.current, $ = R.current;
        I && $.has(I) && $.set(I, { ...L, element: I });
      }, [L, R]);
      const A = h.useRef(null);
      return h.useEffect(() => {
        const I = T.current, $ = A.current;
        (($ == null ? void 0 : $.element) ?? null) === I && (!I || ($ == null ? void 0 : $.itemData) === L) || (A.current = I ? { element: I, itemData: L } : null, P((F) => {
          const V = new el(F);
          return $ && $.element !== I && V.delete($.element), I && V.set(I, { ...L, element: I }), V.sort(_l);
        }));
      }), h.useEffect(() => () => {
        const I = A.current;
        A.current = null, I && P(($) => {
          if (!$.has(I.element))
            return $;
          const F = new el($);
          return F.delete(I.element), F;
        });
      }, [P]), /* @__PURE__ */ i.jsx(j, { [x]: "", ref: D, children: M });
    }
  );
  v.displayName = g;
  function y() {
    return h.useState(new el());
  }
  Fe(y, "useInitCollection");
  function w(E) {
    const { collection: k } = a(e + "CollectionConsumer", E);
    return k;
  }
  Fe(w, "useCollection");
  function b(E) {
    const { getCollection: k } = s(e + "CollectionConsumer", E);
    return k;
  }
  return Fe(b, "useGetCollection"), [
    { Provider: c, Slot: d, ItemSlot: v },
    {
      createCollectionScope: r,
      useCollection: w,
      useGetCollection: b,
      useInitCollection: y
    }
  ];
}
Fe(gC, "createCollection");
function jx(e, t) {
  if (e === t) return !0;
  if (typeof e != "object" || typeof t != "object" || e == null || t == null) return !1;
  const n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (const o of n)
    if (!Object.prototype.hasOwnProperty.call(t, o) || e[o] !== t[o]) return !1;
  return !0;
}
Fe(jx, "shallowEqual");
function bx(e, t) {
  return !!(t.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_PRECEDING);
}
Fe(bx, "isElementPreceding");
function Cx(e) {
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
Fe(Cx, "isInDocumentOrder");
function _l(e, t) {
  return !e[1].element || !t[1].element ? 0 : bx(e[1].element, t[1].element) ? -1 : 1;
}
Fe(_l, "sortByDocumentPosition");
function kx(e) {
  return new MutationObserver((n) => {
    for (const r of n)
      if (r.type === "childList") {
        e();
        return;
      }
  });
}
Fe(kx, "getChildListObserver");
var vC = Object.defineProperty, yC = (e, t) => vC(e, "name", { value: t, configurable: !0 }), xC = {
  LTR: "ltr"
}, wC = h.createContext(void 0);
function Ex(e) {
  const t = h.useContext(wC);
  return e || t || xC.LTR;
}
yC(Ex, "useDirection");
var SC = Object.defineProperty, jC = (e, t) => SC(e, "name", { value: t, configurable: !0 }), bC = [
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
], xe = bC.reduce((e, t) => {
  const n = /* @__PURE__ */ _n(`Primitive.${t}`), r = h.forwardRef((o, s) => {
    const { asChild: l, ...a } = o, c = l ? n : t;
    return typeof window < "u" && (window[Symbol.for("radix-ui")] = !0), /* @__PURE__ */ i.jsx(c, { ...a, ref: s });
  });
  return r.displayName = `Primitive.${t}`, { ...e, [t]: r };
}, {});
function Rx(e, t) {
  e && Mt.flushSync(() => e.dispatchEvent(t));
}
jC(Rx, "dispatchDiscreteCustomEvent");
var CC = Object.defineProperty, kC = (e, t) => CC(e, "name", { value: t, configurable: !0 }), _m = mn[" useInsertionEffect ".trim().toString()];
function hn(e) {
  const t = h.useRef(e);
  return typeof _m == "function" ? _m(() => {
    t.current = e;
  }) : Be(() => {
    t.current = e;
  }), h.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
kC(hn, "useCallbackRef");
var EC = Object.defineProperty, Ce = (e, t) => EC(e, "name", { value: t, configurable: !0 }), kd = "dismissableLayer.update", RC = "dismissableLayer.pointerDownOutside", NC = "dismissableLayer.focusOutside", Im, Nx = h.createContext({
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
}), Dm = h.createContext(null), hp = /* @__PURE__ */ h.forwardRef(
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
      ...p
    } = t, f = h.useContext(Nx), m = h.useContext(Dm), [d, g] = h.useState(null), x = h.useRef(null), j = (d == null ? void 0 : d.ownerDocument) ?? (globalThis == null ? void 0 : globalThis.document), [, v] = h.useState({}), y = Se(n, g, x), w = Array.from(f.layers), b = Math.max(
      -1,
      ...Array.from(
        f.layersWithOutsidePointerEventsDisabled,
        (R) => w.indexOf(R)
      )
    ), C = d ? w.indexOf(d) : -1, E = f.layersWithOutsidePointerEventsDisabled.size > 0 || r, k = C >= b, S = h.useRef(!1), M = Tx(
      (R) => {
        l == null || l(R), c == null || c(R), R.defaultPrevented || u == null || u();
      },
      {
        ownerDocument: j,
        deferPointerDownOutside: o,
        isDeferredPointerDownOutsideRef: S,
        dismissableSurfaces: f.dismissableSurfaces,
        shouldHandlePointerDownOutside: h.useCallback(
          (R) => {
            if (!(R instanceof Node))
              return !1;
            const _ = [...f.branches].some(
              (L) => L.contains(R)
            );
            return k && !_;
          },
          [f.branches, k]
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
    const T = Mx((R) => {
      if (o && S.current)
        return;
      const _ = R.target;
      [...f.branches].some((O) => O.contains(_)) || N.current && _x(f.parentLayerRefs, m, _) || (a == null || a(R), c == null || c(R), R.defaultPrevented || u == null || u());
    }, j), z = d ? C === w.length - 1 : !1, P = hn((R) => {
      R.key === "Escape" && (R.isComposing || R.keyCode === 229 || (s == null || s(R), !R.defaultPrevented && u && (R.preventDefault(), u())));
    });
    return h.useEffect(() => {
      if (z)
        return j.addEventListener("keydown", P, { capture: !0 }), () => j.removeEventListener("keydown", P, { capture: !0 });
    }, [j, z, P]), h.useEffect(() => {
      if (d)
        return r && (f.layersWithOutsidePointerEventsDisabled.size === 0 && (Im = j.body.style.pointerEvents, j.body.style.pointerEvents = "none"), f.layersWithOutsidePointerEventsDisabled.add(d)), Px(f, d, m), Ed(), () => {
          r && (f.layersWithOutsidePointerEventsDisabled.delete(d), f.layersWithOutsidePointerEventsDisabled.size === 0 && (j.body.style.pointerEvents = Im));
        };
    }, [d, j, r, f, m]), h.useEffect(() => () => {
      d && (f.layers.delete(d), f.layersWithOutsidePointerEventsDisabled.delete(d), f.parentLayerRefs.delete(d), Ed());
    }, [d, f]), h.useEffect(() => {
      const R = /* @__PURE__ */ Ce(() => v({}), "handleUpdate");
      return document.addEventListener(kd, R), () => document.removeEventListener(kd, R);
    }, []), /* @__PURE__ */ i.jsx(Dm.Provider, { value: x, children: /* @__PURE__ */ i.jsx(
      xe.div,
      {
        ...p,
        ref: y,
        style: {
          pointerEvents: E ? k ? "auto" : "none" : void 0,
          ...t.style
        },
        onFocusCapture: ye(t.onFocusCapture, T.onFocusCapture),
        onBlurCapture: ye(t.onBlurCapture, T.onBlurCapture),
        onPointerDownCapture: ye(
          t.onPointerDownCapture,
          M.onPointerDownCapture
        )
      }
    ) });
  }, "DismissableLayer")
);
function Px(e, t, n) {
  if (n && e.parentLayerRefs.set(t, n), e.layers.has(t))
    return;
  const r = [...e.layers], o = r.findIndex(
    (s) => Ix(e.parentLayerRefs, s, t)
  );
  if (o === -1) {
    e.layers.add(t);
    return;
  }
  r.splice(o, 0, t), e.layers.clear();
  for (const s of r)
    e.layers.add(s);
}
Ce(Px, "addLayer");
function _x(e, t, n) {
  var o;
  let r = t == null ? void 0 : t.current;
  for (; r; ) {
    if (r.contains(n))
      return !0;
    r = (o = e.get(r)) == null ? void 0 : o.current;
  }
  return !1;
}
Ce(_x, "isInsideAncestorLayer");
function Ix(e, t, n) {
  var o, s;
  let r = (o = e.get(t)) == null ? void 0 : o.current;
  for (; r; ) {
    if (r === n)
      return !0;
    r = (s = e.get(r)) == null ? void 0 : s.current;
  }
  return !1;
}
Ce(Ix, "isNestedLayer");
var Tm = /* @__PURE__ */ Ce(() => {
}, "NOOP_CLICK_LISTENER_FOR_IOS_SAFARI_TAPS");
function Dx() {
  const e = h.useContext(Nx), [t, n] = h.useState(null);
  return h.useEffect(() => {
    if (t)
      return e.dismissableSurfaces.add(t), t.addEventListener("click", Tm), () => {
        e.dismissableSurfaces.delete(t), t.removeEventListener("click", Tm);
      };
  }, [t, e.dismissableSurfaces]), n;
}
Ce(Dx, "useDismissableLayerSurface");
var PC = /* @__PURE__ */ Ce(() => !0, "IS_TRUE");
function Tx(e, t) {
  const {
    ownerDocument: n = globalThis == null ? void 0 : globalThis.document,
    deferPointerDownOutside: r = !1,
    isDeferredPointerDownOutsideRef: o,
    dismissableSurfaces: s,
    shouldHandlePointerDownOutside: l = PC
  } = t, a = hn(e), c = h.useRef(!1), u = h.useRef(!1), p = h.useRef(/* @__PURE__ */ new Map()), f = h.useRef((m) => {
  });
  return h.useEffect(() => {
    let m = !0;
    const d = /* @__PURE__ */ new Set();
    function g() {
      u.current = !1, o.current = !1, p.current.clear();
    }
    Ce(g, "resetOutsideInteraction");
    function x() {
      return Array.from(p.current.values()).some(Boolean);
    }
    Ce(x, "isOutsideInteractionIntercepted");
    function j(C) {
      if (!u.current)
        return;
      const E = C.target;
      if (E instanceof Node && [...s].some((S) => S.contains(E)) || p.current.set(C.type, !0), C.type === "click") {
        const S = window.setTimeout(() => {
          d.delete(S), u.current && f.current(C);
        }, 0);
        d.add(S);
      }
    }
    Ce(j, "handleInteractionCapture");
    function v(C) {
      u.current && p.current.set(C.type, !1);
    }
    Ce(v, "handleInteractionBubble");
    const y = /* @__PURE__ */ Ce((C) => {
      if (C.target && !c.current) {
        let E = function() {
          n.removeEventListener("click", f.current);
          const S = x();
          g(), S || mp(
            RC,
            a,
            k,
            { discrete: !0 }
          );
        };
        if (Ce(E, "handleAndDispatchPointerDownOutsideEvent"), !l(C.target)) {
          n.removeEventListener("click", f.current), g(), c.current = !1;
          return;
        }
        const k = { originalEvent: C };
        u.current = !0, o.current = r && C.button === 0, p.current.clear(), !r || C.button !== 0 ? E() : (n.removeEventListener("click", f.current), f.current = (S) => {
          if (S.isTrusted) {
            E();
            return;
          }
          queueMicrotask(() => {
            m && u.current && E();
          });
        }, n.addEventListener("click", f.current, { once: !0 }));
      } else
        n.removeEventListener("click", f.current), g();
      c.current = !1;
    }, "handlePointerDown"), w = [
      "pointerup",
      "mousedown",
      "mouseup",
      "touchstart",
      "touchend",
      "click"
    ];
    for (const C of w)
      n.addEventListener(C, j, !0), n.addEventListener(C, v);
    const b = window.setTimeout(() => {
      d.delete(b), n.addEventListener("pointerdown", y);
    }, 0);
    return d.add(b), () => {
      m = !1, g();
      for (const C of d)
        window.clearTimeout(C);
      n.removeEventListener("pointerdown", y), n.removeEventListener("click", f.current);
      for (const C of w)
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
Ce(Tx, "usePointerDownOutside");
function Mx(e, t = globalThis == null ? void 0 : globalThis.document) {
  const n = hn(e), r = h.useRef(!1), o = h.useRef(null);
  return h.useEffect(() => {
    const s = t.defaultView;
    let l;
    const a = /* @__PURE__ */ Ce((p) => {
      p.target && !r.current && p.target !== o.current && mp(NC, n, { originalEvent: p }, {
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
Ce(Mx, "useFocusOutside");
function Ed() {
  const e = new CustomEvent(kd);
  document.dispatchEvent(e);
}
Ce(Ed, "dispatchUpdate");
function mp(e, t, n, { discrete: r }) {
  const o = n.originalEvent.target, s = new CustomEvent(e, { bubbles: !1, cancelable: !0, detail: n });
  t && o.addEventListener(e, t, { once: !0 }), r ? Rx(o, s) : o.dispatchEvent(s);
}
Ce(mp, "handleAndDispatchCustomEvent");
var _C = Object.defineProperty, gp = (e, t) => _C(e, "name", { value: t, configurable: !0 }), tl = 0, sn = null;
function IC(e) {
  return Es(), e.children;
}
gp(IC, "FocusGuards");
function Es() {
  h.useEffect(() => {
    sn || (sn = { start: Rd(), end: Rd() });
    const { start: e, end: t } = sn;
    return document.body.firstElementChild !== e && document.body.insertAdjacentElement("afterbegin", e), document.body.lastElementChild !== t && document.body.insertAdjacentElement("beforeend", t), tl++, () => {
      tl === 1 && (sn == null || sn.start.remove(), sn == null || sn.end.remove(), sn = null), tl = Math.max(0, tl - 1);
    };
  }, []);
}
gp(Es, "useFocusGuards");
function Rd() {
  const e = document.createElement("span");
  return e.setAttribute("data-radix-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
gp(Rd, "createFocusGuard");
var DC = Object.defineProperty, ve = (e, t) => DC(e, "name", { value: t, configurable: !0 }), Gc = "focusScope.autoFocusOnMount", Kc = "focusScope.autoFocusOnUnmount", Mm = { bubbles: !1, cancelable: !0 }, Nd = h.createContext(null);
Nd.displayName = "ParentFocusScopeContext";
var vp = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ ve(function(t, n) {
    const {
      loop: r = !1,
      trapped: o = !1,
      branches: s,
      onMountAutoFocus: l,
      onUnmountAutoFocus: a,
      ...c
    } = t, [u, p] = h.useState(null), f = hn(l), m = hn(a), d = h.useRef(null), g = Se(n, p), x = h.useRef(s);
    h.useEffect(() => {
      x.current = s;
    });
    const j = h.useCallback(
      (C) => {
        if (!C)
          return !1;
        if (u != null && u.contains(C))
          return !0;
        const E = x.current;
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
    }).current, y = h.useContext(Nd), w = h.useRef({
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
            Kn(d.current, { select: !0 });
          } finally {
            C = !1;
          }
        }
      }
      ve(E, "restoreFocus");
      function k(T) {
        if (v.paused || !u)
          return;
        const z = T.target;
        j(z) ? d.current = z : E();
      }
      ve(k, "handleFocusIn");
      function S(T) {
        if (v.paused || !u)
          return;
        const z = T.relatedTarget;
        z !== null && (j(z) || E());
      }
      ve(S, "handleFocusOut");
      function M(T) {
        if (document.activeElement === document.body && !j(d.current)) {
          for (const P of T)
            if (P.removedNodes.length > 0) {
              Kn(u);
              return;
            }
        }
      }
      ve(M, "handleMutations"), document.addEventListener("focusin", k), document.addEventListener("focusout", S);
      const N = new MutationObserver(M);
      return u && N.observe(u, { childList: !0, subtree: !0 }), () => {
        document.removeEventListener("focusin", k), document.removeEventListener("focusout", S), N.disconnect();
      };
    }, [o, u, v.paused, j]), h.useEffect(() => {
      let C;
      function E(S) {
        const M = S ? S.focusedElementBeforeMount : document.activeElement;
        u && (C = k(u, M, !!S)), w.isMounted = !0;
        for (const N of w.pendingNestedMounts)
          N({ focusedElementBeforeMount: M });
        w.pendingNestedMounts.clear();
      }
      ve(E, "mount");
      function k(S, M, N) {
        nl.add(v);
        const T = document.activeElement, z = S.contains(M), P = S.contains(T) ? M : T;
        if (!z) {
          const L = new CustomEvent(Gc, Mm);
          S.addEventListener(Gc, f), S.dispatchEvent(L), L.defaultPrevented || (Ox(Bx(wp(S)), { select: !0 }), document.activeElement === T && !S.contains(T) && Kn(S));
        }
        const R = S.ownerDocument;
        let _;
        if (N && !j(R.activeElement)) {
          nl.remove(v), v.pause();
          const L = /* @__PURE__ */ ve(() => {
            _ == null || _(), v.resume(), nl.add(v);
          }, "activate"), O = /* @__PURE__ */ ve((A) => {
            j(A.relatedTarget) && L();
          }, "handleFocusOut"), D = /* @__PURE__ */ ve((A) => {
            j(A.target) && L();
          }, "handleFocusIn");
          R.addEventListener("focusout", O, { capture: !0 }), R.addEventListener("focusin", D, { capture: !0 }), _ = /* @__PURE__ */ ve(() => {
            R.removeEventListener("focusout", O, { capture: !0 }), R.removeEventListener("focusin", D, { capture: !0 }), _ = void 0;
          }, "stopWaitingForFocus");
        }
        return () => {
          _ == null || _(), S.removeEventListener(Gc, f);
          const L = CustomEvent;
          setTimeout(() => {
            const O = new L(Kc, Mm);
            S.addEventListener(Kc, m), S.dispatchEvent(O), O.defaultPrevented || Kn(P ?? R.body, { select: !0 }), S.removeEventListener(Kc, m), nl.remove(v);
          }, 0);
        };
      }
      return ve(k, "mountFocusScope"), y && !y.isMounted ? y.pendingNestedMounts.add(E) : E(), () => {
        y == null || y.pendingNestedMounts.delete(E), w.isMounted = !1, C == null || C();
      };
    }, [
      u,
      f,
      m,
      v,
      w,
      y,
      j
    ]);
    const b = h.useCallback(
      (C) => {
        if (!r && !o || v.paused || C.nativeEvent.isComposing || C.keyCode === 229)
          return;
        const E = C.key === "Tab" && !C.altKey && !C.ctrlKey && !C.metaKey, k = document.activeElement;
        if (E && k) {
          const S = C.currentTarget, [M, N] = Lx(S);
          M && N ? !C.shiftKey && k === N ? (C.preventDefault(), r && Kn(M, { select: !0 })) : C.shiftKey && k === M && (C.preventDefault(), r && Kn(N, { select: !0 })) : k === S && C.preventDefault();
        }
      },
      [r, o, v.paused]
    );
    return /* @__PURE__ */ i.jsx(Nd.Provider, { value: w, children: /* @__PURE__ */ i.jsx(xe.div, { tabIndex: -1, ...c, ref: g, onKeyDown: b }) });
  }, "FocusScope")
), Fx = h.createContext(null);
function yp({ registry: e, children: t }) {
  return e ? /* @__PURE__ */ i.jsx(Fx.Provider, { value: e, children: t }) : t;
}
ve(yp, "FocusScopeBranchProvider");
function xp() {
  const [e, t] = h.useState([]), n = h.useMemo(
    () => ({
      add: /* @__PURE__ */ ve((r) => t((o) => o.includes(r) ? o : [...o, r]), "add"),
      remove: /* @__PURE__ */ ve((r) => t((o) => o.filter((s) => s !== r)), "remove")
    }),
    []
  );
  return { nodes: e, registry: n };
}
ve(xp, "useFocusScopeBranchRegistry");
function Ax(e) {
  const t = h.useContext(Fx);
  h.useEffect(() => {
    if (!(!e || !t))
      return t.add(e), () => t.remove(e);
  }, [e, t]);
}
ve(Ax, "useFocusScopeBranch");
function Ox(e, { select: t = !1 } = {}) {
  const n = document.activeElement;
  for (const r of e)
    if (Kn(r, { select: t }), document.activeElement !== n) return;
}
ve(Ox, "focusFirst");
function Lx(e) {
  const t = wp(e), n = Pd(t, e), r = Pd(t.reverse(), e);
  return [n, r];
}
ve(Lx, "getTabbableEdges");
function wp(e) {
  const t = [], r = e.ownerDocument.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, {
    acceptNode: /* @__PURE__ */ ve((o) => {
      const s = o.tagName === "INPUT" && o.type === "hidden";
      return o.disabled || o.hidden || s ? NodeFilter.FILTER_SKIP : o.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
    }, "acceptNode")
  });
  for (; r.nextNode(); )
    t.push(r.currentNode);
  return t;
}
ve(wp, "getTabbableCandidates");
function Pd(e, t) {
  const n = typeof t.checkVisibility == "function" && t.checkVisibility({ checkVisibilityCSS: !0 });
  for (const r of e)
    if (!(n ? !r.checkVisibility({ checkVisibilityCSS: !0 }) : zx(r, { upTo: t })))
      return r;
}
ve(Pd, "findVisible");
function zx(e, { upTo: t }) {
  if (getComputedStyle(e).visibility === "hidden") return !0;
  for (; e; ) {
    if (t !== void 0 && e === t) return !1;
    if (getComputedStyle(e).display === "none") return !0;
    e = e.parentElement;
  }
  return !1;
}
ve(zx, "isHidden");
function $x(e) {
  return e.tagName === "INPUT" && typeof e.select == "function";
}
ve($x, "isSelectableInput");
function Kn(e, { select: t = !1 } = {}) {
  if (e && e.focus) {
    const r = (e.ownerDocument ?? document).activeElement;
    e.focus({ preventScroll: !0 }), e !== r && $x(e) && t && e.select();
  }
}
ve(Kn, "focus");
var nl = Vx();
function Vx() {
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
ve(Vx, "createFocusScopesStack");
function _d(e, t) {
  const n = [...e], r = n.indexOf(t);
  return r !== -1 && n.splice(r, 1), n;
}
ve(_d, "arrayRemove");
function Bx(e) {
  return e.filter((t) => t.tagName !== "A");
}
ve(Bx, "removeLinks");
var TC = Object.defineProperty, Hx = (e, t) => TC(e, "name", { value: t, configurable: !0 }), Wx = mn[" useId ".trim().toString()], MC = 0;
function Ux(e) {
  const t = Wx();
  return e || `radix-${t}`;
}
Hx(Ux, "useIdModern");
function Gx(e) {
  const [t, n] = h.useState(void 0);
  return Be(() => {
    e || n((r) => r ?? String(MC++));
  }, [e]), e || (t ? `radix-${t}` : "");
}
Hx(Gx, "useIdLegacy");
var ht = typeof Wx == "function" ? Ux : Gx;
const FC = ["top", "right", "bottom", "left"], Ur = Math.min, cr = Math.max, pa = Math.round, rl = Math.floor, ur = (e) => ({
  x: e,
  y: e
}), AC = {
  left: "right",
  right: "left",
  bottom: "top",
  top: "bottom"
};
function Sp(e, t, n) {
  return cr(e, Ur(t, n));
}
function In(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Gr(e) {
  return e.split("-")[0];
}
function ti(e) {
  return e.split("-")[1];
}
function jp(e) {
  return e === "x" ? "y" : "x";
}
function ha(e) {
  return e === "y" ? "height" : "width";
}
function Xt(e) {
  const t = e[0];
  return t === "t" || t === "b" ? "y" : "x";
}
function bp(e) {
  return jp(Xt(e));
}
function OC(e, t, n) {
  n === void 0 && (n = !1);
  const r = ti(e), o = bp(e), s = ha(o);
  let l = o === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
  return t.reference[s] > t.floating[s] && (l = ma(l)), [l, ma(l)];
}
function LC(e) {
  const t = ma(e);
  return [Id(e), t, Id(t)];
}
function Id(e) {
  return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
function zC(e, t, n) {
  return Xt(e) === "y" ? t !== !!n ? ["left", "right"] : ["right", "left"] : t ? ["top", "bottom"] : ["bottom", "top"];
}
function $C(e, t, n, r) {
  const o = ti(e);
  let s = zC(e, n === "start", r);
  return o && (s = s.map((l) => l + "-" + o), t && (s = s.concat(s.map(Id)))), s;
}
function ma(e) {
  const t = Gr(e);
  return AC[t] + e.slice(t.length);
}
function VC(e) {
  var t, n, r, o;
  return {
    top: (t = e.top) != null ? t : 0,
    right: (n = e.right) != null ? n : 0,
    bottom: (r = e.bottom) != null ? r : 0,
    left: (o = e.left) != null ? o : 0
  };
}
function Kx(e) {
  return typeof e != "number" ? VC(e) : {
    top: e,
    right: e,
    bottom: e,
    left: e
  };
}
function ga(e) {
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
function Fm(e, t, n) {
  let {
    reference: r,
    floating: o
  } = e;
  const s = Xt(t), l = bp(t), a = ha(s), c = ha(l), u = Gr(t), p = ti(t), f = r[c] / 2 - o[c] / 2;
  return {
    [s]: u === "top" || u === "left" ? r[s] - o[a] : r[s] + r[a],
    [l]: r[l] + r[c] / 2 - o[c] / 2 + (p ? f * (p === "end" ? 1 : -1) * (n && s === "y" ? -1 : 1) : 0)
  };
}
async function BC(e, t) {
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
    rootBoundary: p = "viewport",
    elementContext: f = "floating",
    altBoundary: m = !1,
    padding: d = 0
  } = In(t, e), g = Kx(d), j = a[m ? f === "floating" ? "reference" : "floating" : f], v = ga(await s.getClippingRect({
    element: (n = await (s.isElement == null ? void 0 : s.isElement(j))) == null || n ? j : j.contextElement || await (s.getDocumentElement == null ? void 0 : s.getDocumentElement(a.floating)),
    boundary: u,
    rootBoundary: p,
    strategy: c
  })), y = f === "floating" ? {
    x: r,
    y: o,
    width: l.floating.width,
    height: l.floating.height
  } : l.reference, w = await (s.getOffsetParent == null ? void 0 : s.getOffsetParent(a.floating)), b = ga(s.convertOffsetParentRelativeRectToViewportRelativeRect ? await s.convertOffsetParentRelativeRectToViewportRelativeRect({
    elements: a,
    rect: y,
    offsetParent: w,
    strategy: c
  }) : y), C = y.width ? b.width / y.width : 0, E = y.height ? b.height / y.height : 0, k = await (s.isElement == null ? void 0 : s.isElement(w)) && await (s.getScale == null ? void 0 : s.getScale(w)) || {
    x: C || E || 1,
    y: E || C || 1
  };
  return {
    top: (v.top - b.top + g.top) / k.y,
    bottom: (b.bottom - v.bottom + g.bottom) / k.y,
    left: (v.left - b.left + g.left) / k.x,
    right: (b.right - v.right + g.right) / k.x
  };
}
const HC = 50, WC = async (e, t, n) => {
  const {
    placement: r = "bottom",
    strategy: o = "absolute",
    middleware: s = [],
    platform: l
  } = n, a = l.detectOverflow ? l : {
    ...l,
    detectOverflow: BC
  }, c = await (l.isRTL == null ? void 0 : l.isRTL(t));
  let u = await l.getElementRects({
    reference: e,
    floating: t,
    strategy: o
  }), {
    x: p,
    y: f
  } = Fm(u, r, c), m = r, d = 0;
  const g = {};
  for (let x = 0; x < s.length; x++) {
    const j = s[x];
    if (!j)
      continue;
    const {
      name: v,
      fn: y
    } = j, {
      x: w,
      y: b,
      data: C,
      reset: E
    } = await y({
      x: p,
      y: f,
      initialPlacement: r,
      placement: m,
      strategy: o,
      middlewareData: g,
      rects: u,
      platform: a,
      elements: {
        reference: e,
        floating: t
      }
    });
    p = w ?? p, f = b ?? f, g[v] = {
      ...g[v],
      ...C
    }, E && d < HC && (d++, typeof E == "object" && (E.placement && (m = E.placement), E.rects && (u = E.rects === !0 ? await l.getElementRects({
      reference: e,
      floating: t,
      strategy: o
    }) : E.rects), {
      x: p,
      y: f
    } = Fm(u, m, c)), x = -1);
  }
  return {
    x: p,
    y: f,
    placement: m,
    strategy: o,
    middlewareData: g
  };
}, UC = (e) => ({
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
    const u = Kx(c), p = bp(n), f = ha(p), m = await o.getDimensions(a), d = p === "y", g = d ? "top" : "left", x = d ? "bottom" : "right", j = d ? "clientHeight" : "clientWidth", v = r.reference[f] + r.reference[p] - t[p] - r.floating[f], y = t[p] - r.reference[p], w = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(a));
    let b = w ? w[j] : 0;
    (!b || !await (o.isElement == null ? void 0 : o.isElement(w))) && (b = s.floating[j] || r.floating[f]);
    const C = v / 2 - y / 2, E = b / 2 - m[f] / 2 - 1, k = Ur(u[g], E), S = Ur(u[x], E), M = b - m[f] - S, N = b / 2 - m[f] / 2 + C, T = Sp(k, N, M), z = !l.arrow && ti(n) != null && N !== T && r.reference[f] / 2 - (N < k ? k : S) - m[f] / 2 < 0, P = z ? N < k ? N - k : N - M : 0;
    return {
      [p]: t[p] + P,
      data: {
        [p]: T,
        centerOffset: N - T - P,
        ...z && {
          alignmentOffset: P
        }
      },
      reset: z
    };
  }
}), GC = function(e) {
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
        mainAxis: p = !0,
        crossAxis: f = !0,
        fallbackPlacements: m,
        fallbackStrategy: d = "bestFit",
        fallbackAxisSideDirection: g = "none",
        flipAlignment: x = !0,
        ...j
      } = In(e, t);
      if ((n = s.arrow) != null && n.alignmentOffset)
        return {};
      const v = Gr(o), y = Xt(a), w = Gr(a) === a, b = await (c.isRTL == null ? void 0 : c.isRTL(u.floating)), C = m || (w || !x ? [ma(a)] : LC(a)), E = g !== "none";
      !m && E && C.push(...$C(a, x, g, b));
      const k = [a, ...C], S = await c.detectOverflow(t, j), M = [];
      let N = ((r = s.flip) == null ? void 0 : r.overflows) || [];
      if (p && M.push(S[v]), f) {
        const R = OC(o, l, b);
        M.push(S[R[0]], S[R[1]]);
      }
      if (N = [...N, {
        placement: o,
        overflows: M
      }], !M.every((R) => R <= 0)) {
        var T, z;
        const R = (((T = s.flip) == null ? void 0 : T.index) || 0) + 1, _ = k[R];
        if (_ && (!(f === "alignment" ? y !== Xt(_) : !1) || // We leave the current main axis only if every placement on that axis
        // overflows the main axis.
        N.every((D) => Xt(D.placement) === y ? D.overflows[0] > 0 : !0)))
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
          if (d === "bestFit") {
            var P;
            L = (P = N.filter((O) => {
              const D = Xt(O.placement);
              return !E || D === y || // Create a bias to the `y` side axis due to horizontal
              // reading directions favoring greater width.
              D === "y";
            }).map((O) => [O.placement, O.overflows.reduce((D, A) => D + (A > 0 ? A : 0), 0)]).sort((O, D) => O[1] - D[1])[0]) == null ? void 0 : P[0];
          } else d === "initialPlacement" && (L = a);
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
function KC(e, t) {
  return {
    top: e.top - t.height,
    right: e.right - t.width,
    bottom: e.bottom - t.height,
    left: e.left - t.width
  };
}
function XC(e) {
  return FC.some((t) => e[t] >= 0);
}
const YC = function(e) {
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
      }), c = KC(a, l ? n.floating : n.reference);
      return {
        data: {
          [o + "Offsets"]: c,
          [o]: XC(c)
        }
      };
    }
  };
}, Xx = /* @__PURE__ */ new Set(["left", "top"]);
async function qC(e, t) {
  const {
    placement: n,
    platform: r,
    elements: o
  } = e, s = await (r.isRTL == null ? void 0 : r.isRTL(o.floating)), l = Gr(n), a = ti(n), c = Xt(n) === "y", u = Xx.has(l) ? -1 : 1, p = s && c ? -1 : 1, f = In(t, e);
  let m, d = 0, g;
  return typeof f == "number" ? m = f : (m = f.mainAxis || 0, d = f.crossAxis || 0, g = f.alignmentAxis), a && typeof g == "number" && (d = a === "end" ? g * -1 : g), c ? {
    x: d * p,
    y: m * u
  } : {
    x: m * u,
    y: d * p
  };
}
const QC = function(e) {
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
      } = t, c = await qC(t, e);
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
}, ZC = function(e) {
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
              x: y,
              y: w
            } = v;
            return {
              x: y,
              y: w
            };
          }
        },
        ...u
      } = In(e, t), p = await s.detectOverflow(t, u), f = Xt(o), m = jp(f);
      let d = t[m], g = t[f];
      const x = (v, y) => Sp(y + p[v === "y" ? "top" : "left"], y, y - p[v === "y" ? "bottom" : "right"]);
      l && (d = x(m, d)), a && (g = x(f, g));
      const j = c.fn({
        ...t,
        [m]: d,
        [f]: g
      });
      return {
        ...j,
        data: {
          x: j.x - n,
          y: j.y - r,
          enabled: {
            [m]: l,
            [f]: a
          }
        }
      };
    }
  };
}, JC = function(e) {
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
      } = In(e, t), c = Xt(n), u = jp(c);
      let p = t[u], f = t[c];
      const m = In(s, t), {
        mainAxis: d = 0,
        crossAxis: g = 0
      } = typeof m == "number" ? {
        mainAxis: m
      } : m;
      if (l) {
        const j = u === "y" ? "height" : "width", v = r.reference[u] - r.floating[j] + d, y = r.reference[u] + r.reference[j] - d;
        p < v ? p = v : p > y && (p = y);
      }
      if (a) {
        var x;
        const j = u === "y" ? "width" : "height", v = Xx.has(Gr(n)), y = ((x = o.offset) == null ? void 0 : x[c]) || 0, w = r.reference[c] - r.floating[j] + (v ? y : g), b = r.reference[c] + r.reference[j] + (v ? -g : y);
        f < w ? f = w : f > b && (f = b);
      }
      return {
        [u]: p,
        [c]: f
      };
    }
  };
}, ek = function(e) {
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
      } = In(e, t), c = await o.detectOverflow(t, a), u = Gr(n), p = ti(n), f = Xt(n) === "y", {
        width: m,
        height: d
      } = r.floating;
      let g, x;
      f ? (g = u, x = p === (await (o.isRTL == null ? void 0 : o.isRTL(s.floating)) ? "start" : "end") ? "left" : "right") : (x = u, g = p === "end" ? "top" : "bottom");
      const j = d - c.top - c.bottom, v = m - c.left - c.right, y = Ur(d - c[g], j), w = Ur(m - c[x], v), b = t.middlewareData.shift, C = !b;
      let E = y, k = w;
      b != null && b.enabled.x && (k = v), b != null && b.enabled.y && (E = j), C && !p && (f ? k = m - 2 * cr(c.left, c.right) : E = d - 2 * cr(c.top, c.bottom)), await l({
        ...t,
        availableWidth: k,
        availableHeight: E
      });
      const S = await o.getDimensions(s.floating);
      return m !== S.width || d !== S.height ? {
        reset: {
          rects: !0
        }
      } : {};
    }
  };
};
function Ga() {
  return typeof window < "u";
}
function Rs(e) {
  return Yx(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function mt(e) {
  var t;
  return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function vn(e) {
  var t;
  return (t = (Yx(e) ? e.ownerDocument : e.document) || window.document) == null ? void 0 : t.documentElement;
}
function Yx(e) {
  return Ga() ? e instanceof Node || e instanceof mt(e).Node : !1;
}
function Lt(e) {
  return Ga() ? e instanceof Element || e instanceof mt(e).Element : !1;
}
function jr(e) {
  return Ga() ? e instanceof HTMLElement || e instanceof mt(e).HTMLElement : !1;
}
function Am(e) {
  return !Ga() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof mt(e).ShadowRoot;
}
function Ka(e) {
  const {
    overflow: t,
    overflowX: n,
    overflowY: r,
    display: o
  } = Jt(e);
  return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && o !== "inline" && o !== "contents";
}
function tk(e) {
  return /^(table|td|th)$/.test(Rs(e));
}
const Xc = [":popover-open", ":modal"];
function Xa(e) {
  if (typeof e.matches != "function")
    return !1;
  for (let t = 0; t < Xc.length; )
    try {
      if (e.matches(Xc[t]))
        return !0;
      t++;
    } catch {
      Xc.splice(t, 1);
    }
  return !1;
}
const nk = /transform|translate|scale|rotate|perspective|filter/, rk = /paint|layout|strict|content/, Er = (e) => !!e && e !== "none";
let Yc;
function Cp(e) {
  const t = Lt(e) ? Jt(e) : e;
  return Er(t.transform) || Er(t.translate) || Er(t.scale) || Er(t.rotate) || Er(t.perspective) || !kp() && (Er(t.backdropFilter) || Er(t.filter)) || nk.test(t.willChange || "") || rk.test(t.contain || "");
}
function ok(e) {
  let t = Kr(e);
  for (; jr(t) && !Go(t); ) {
    if (Cp(t))
      return t;
    if (Xa(t))
      return null;
    t = Kr(t);
  }
  return null;
}
function kp() {
  return Yc == null && (Yc = typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none")), Yc;
}
function Go(e) {
  return /^(html|body|#document)$/.test(Rs(e));
}
function Jt(e) {
  return mt(e).getComputedStyle(e);
}
function Ep(e) {
  return Lt(e) ? {
    scrollLeft: e.scrollLeft,
    scrollTop: e.scrollTop
  } : {
    scrollLeft: e.scrollX,
    scrollTop: e.scrollY
  };
}
function Kr(e) {
  if (Rs(e) === "html")
    return e;
  const t = (
    // Step into the shadow DOM of the parent of a slotted node.
    e.assignedSlot || // DOM Element detected.
    e.parentNode || // ShadowRoot detected.
    Am(e) && e.host || // Fallback.
    vn(e)
  );
  return Am(t) ? t.host : t;
}
function qx(e) {
  const t = Kr(e);
  return Go(t) ? (e.ownerDocument || e).body || vn(e) : jr(t) && Ka(t) ? t : qx(t);
}
function Ko(e, t, n) {
  var r;
  t === void 0 && (t = []), n === void 0 && (n = !0);
  const o = qx(e), s = o === ((r = e.ownerDocument) == null ? void 0 : r.body) || o === vn(e), l = mt(o);
  if (s) {
    const a = Dd(l);
    return t.concat(
      l,
      l.visualViewport || [],
      // A template content document has neither a body nor a document element.
      o && Ka(o) ? o : [],
      a && n ? Ko(a) : []
    );
  } else
    return t.concat(o, Ko(o, [], n));
}
function Dd(e) {
  return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
function Qx(e) {
  const t = Jt(e);
  let n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0;
  const o = jr(e), s = o ? e.offsetWidth : n, l = o ? e.offsetHeight : r, a = pa(n) !== s || pa(r) !== l;
  return a && (n = s, r = l), {
    width: n,
    height: r,
    $: a
  };
}
function Rp(e) {
  return Lt(e) ? e : e.contextElement;
}
function ds(e) {
  const t = Rp(e);
  if (!jr(t))
    return ur(1);
  const n = t.getBoundingClientRect(), {
    width: r,
    height: o,
    $: s
  } = Qx(t), l = (s ? pa(n.width) : n.width) / r, a = (s ? pa(n.height) : n.height) / o;
  return {
    x: l && Number.isFinite(l) ? l : 1,
    y: a && Number.isFinite(a) ? a : 1
  };
}
const ik = /* @__PURE__ */ ur(0);
function Zx(e) {
  const t = mt(e);
  return !kp() || !t.visualViewport ? ik : {
    x: t.visualViewport.offsetLeft,
    y: t.visualViewport.offsetTop
  };
}
function sk(e, t, n) {
  return t === void 0 && (t = !1), !!n && t && n === mt(e);
}
function fs(e, t, n, r) {
  t === void 0 && (t = !1), n === void 0 && (n = !1);
  const o = e.getBoundingClientRect(), s = Rp(e), l = t && (!r || Lt(r)) ? ds(r || e) : ur(1), a = sk(s, n, r) ? Zx(s) : ur(0);
  let c = (o.left + a.x) / l.x, u = (o.top + a.y) / l.y, p = o.width / l.x, f = o.height / l.y;
  if (s && r) {
    const m = mt(s), d = Lt(r) ? mt(r) : r;
    let g = m, x = Dd(g);
    for (; x && d !== g; ) {
      const j = ds(x), v = x.getBoundingClientRect(), y = Jt(x), w = v.left + (x.clientLeft + parseFloat(y.paddingLeft)) * j.x, b = v.top + (x.clientTop + parseFloat(y.paddingTop)) * j.y;
      c *= j.x, u *= j.y, p *= j.x, f *= j.y, c += w, u += b, g = mt(x), x = Dd(g);
    }
  }
  return ga({
    width: p,
    height: f,
    x: c,
    y: u
  });
}
function va(e) {
  return e.currentCSSZoom || 1;
}
function Ya(e, t) {
  return t === void 0 && (t = e.getBoundingClientRect()), t.left + e.scrollLeft;
}
function Jx(e, t) {
  const n = e.getBoundingClientRect(), r = n.left + t.scrollLeft - Ya(e, n), o = n.top + t.scrollTop;
  return {
    x: r,
    y: o
  };
}
function lk(e) {
  let {
    elements: t,
    rect: n,
    offsetParent: r,
    strategy: o
  } = e;
  const s = o === "fixed", l = vn(r);
  if (r === l)
    return n;
  let a = {
    scrollLeft: 0,
    scrollTop: 0
  }, c = ur(1), u = 0, p = 0;
  const f = jr(r);
  if ((f || !s) && ((Rs(r) !== "body" || Ka(l)) && (a = Ep(r)), f)) {
    const d = fs(r);
    c = ds(r), u = d.x + r.clientLeft * c.x, p = d.y + r.clientTop * c.y;
  }
  const m = !f && !s ? Jx(l, a) : ur(0);
  return !Lt(r) && t && (c = ur(va(t.floating))), {
    width: n.width * c.x,
    height: n.height * c.y,
    x: n.x * c.x - a.scrollLeft * (f ? c.x : 1) + u + m.x,
    y: n.y * c.y - a.scrollTop * (f ? c.y : 1) + p + m.y
  };
}
function ak(e) {
  return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function ck(e) {
  const t = Ep(e), n = e.ownerDocument.body || e, r = cr(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), o = cr(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight);
  let s = -t.scrollLeft + Ya(e);
  const l = -t.scrollTop;
  return Jt(n).direction === "rtl" && (s += cr(e.clientWidth, n.clientWidth) - r), {
    width: r,
    height: o,
    x: s,
    y: l
  };
}
const uk = 25;
function dk(e, t, n) {
  n === void 0 && (n = "viewport");
  const r = n === "layoutViewport", o = mt(e), s = vn(e), l = o.visualViewport;
  let a = s.clientWidth, c = s.clientHeight, u = 0, p = 0;
  if (l) {
    const g = !kp() || t === "fixed";
    r ? g || (u = -l.offsetLeft, p = -l.offsetTop) : (a = l.width, c = l.height, g && (u = l.offsetLeft, p = l.offsetTop));
  }
  const f = s.getBoundingClientRect(), m = Ya(s, f), d = o.document.compatMode === "BackCompat" ? a - s.clientWidth : s.clientWidth - s.offsetWidth * va(s);
  if (m <= 0 && d > 0 && d / va(s.ownerDocument.body || s) <= uk) {
    const g = Jt(s).scrollbarGutter;
    g && g !== "auto" && (a -= d);
  }
  return {
    width: a,
    height: c,
    x: u,
    y: p
  };
}
function fk(e, t) {
  const n = fs(e, !0, t === "fixed"), r = n.top + e.clientTop, o = n.left + e.clientLeft, s = ds(e), l = e.clientWidth * s.x, a = e.clientHeight * s.y, c = o * s.x, u = r * s.y;
  return {
    width: l,
    height: a,
    x: c,
    y: u
  };
}
function Om(e, t, n) {
  let r;
  if (t === "viewport" || t === "layoutViewport")
    r = dk(e, n, t);
  else if (t === "document")
    r = ck(vn(e));
  else if (Lt(t))
    r = fk(t, n);
  else {
    const o = Zx(e);
    r = {
      x: t.x - o.x,
      y: t.y - o.y,
      width: t.width,
      height: t.height
    };
  }
  return ga(r);
}
function pk(e, t) {
  const n = t.get(e);
  if (n)
    return n;
  let r = Ko(e, [], !1).filter((a) => Lt(a) && !Go(a)), o = null;
  const s = Jt(e).position === "fixed";
  let l = s ? Kr(e) : e;
  for (; Lt(l) && !Go(l); ) {
    const a = Jt(l), c = Cp(l), u = o ? o.position : s ? "fixed" : "";
    if (!c && (u === "fixed" || u === "absolute" && a.position === "static") ? r = r.filter((f) => f !== l) : o = a, Xa(l)) {
      const f = Ko(l, [], !1);
      r = r.filter((m) => !f.includes(m));
      break;
    }
    l = Kr(l);
  }
  return t.set(e, r), r;
}
function hk(e) {
  let {
    element: t,
    boundary: n,
    rootBoundary: r,
    strategy: o
  } = e;
  const l = [...n === "clippingAncestors" ? Xa(t) ? [] : pk(t, this._c) : [].concat(n), r], a = Om(t, l[0], o);
  let c = a.top, u = a.right, p = a.bottom, f = a.left;
  for (let m = 1; m < l.length; m++) {
    const d = Om(t, l[m], o);
    c = cr(d.top, c), u = Ur(d.right, u), p = Ur(d.bottom, p), f = cr(d.left, f);
  }
  return {
    width: u - f,
    height: p - c,
    x: f,
    y: c
  };
}
function mk(e) {
  const {
    width: t,
    height: n
  } = Qx(e);
  return {
    width: t,
    height: n
  };
}
function gk(e, t, n, r) {
  const o = jr(t), s = vn(t), l = n === "fixed", a = fs(e, !0, l, t);
  let c = {
    scrollLeft: 0,
    scrollTop: 0
  }, u = 0, p = 0;
  if ((o || !l) && ((Rs(t) !== "body" || Ka(s)) && (c = Ep(t)), o)) {
    const d = fs(t, !0, l, t);
    u = d.x + t.clientLeft, p = d.y + t.clientTop;
  }
  o || (u = Ya(s));
  const f = !o && !l ? Jx(s, c) : ur(0), m = Lt(t) ? 1 : va(r);
  return {
    x: (a.left + c.scrollLeft - u - f.x) / m,
    y: (a.top + c.scrollTop - p - f.y) / m,
    width: a.width / m,
    height: a.height / m
  };
}
function qc(e) {
  return Jt(e).position === "static";
}
function Lm(e, t) {
  if (!jr(e) || Jt(e).position === "fixed")
    return null;
  if (t)
    return t(e);
  let n = e.offsetParent;
  return vn(e) === n && (n = n.ownerDocument.body), n;
}
function ew(e, t) {
  const n = mt(e);
  if (Xa(e))
    return n;
  if (!jr(e)) {
    let o = Kr(e);
    for (; o && !Go(o); ) {
      if (Lt(o) && !qc(o))
        return o;
      o = Kr(o);
    }
    return n;
  }
  let r = Lm(e, t);
  for (; r && tk(r) && qc(r); )
    r = Lm(r, t);
  return r && Go(r) && qc(r) && !Cp(r) ? n : r || ok(e) || n;
}
const vk = async function(e) {
  const t = this.getOffsetParent || ew, n = this.getDimensions, r = await n(e.floating);
  return {
    reference: gk(e.reference, await t(e.floating), e.strategy, e.floating),
    floating: {
      x: 0,
      y: 0,
      width: r.width,
      height: r.height
    }
  };
};
function yk(e) {
  return Jt(e).direction === "rtl";
}
const xk = {
  convertOffsetParentRelativeRectToViewportRelativeRect: lk,
  getDocumentElement: vn,
  getClippingRect: hk,
  getOffsetParent: ew,
  getElementRects: vk,
  getClientRects: ak,
  getDimensions: mk,
  getScale: ds,
  isElement: Lt,
  isRTL: yk
};
function tw(e, t) {
  return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function wk(e, t, n) {
  let r = null, o;
  const s = vn(e);
  function l() {
    var p;
    clearTimeout(o), (p = r) == null || p.disconnect(), r = null;
  }
  function a(p, f) {
    p === void 0 && (p = !1), f === void 0 && (f = 1), l();
    const m = e.getBoundingClientRect(), {
      left: d,
      top: g,
      width: x,
      height: j
    } = m;
    if (p || t(), !x || !j)
      return;
    const v = rl(g), y = rl(s.clientWidth - (d + x)), w = rl(s.clientHeight - (g + j)), b = rl(d), E = {
      rootMargin: -v + "px " + -y + "px " + -w + "px " + -b + "px",
      threshold: Sp(0, f, 1) || 1
    };
    let k = !0;
    function S(M) {
      const N = M[0].intersectionRatio;
      if (!tw(m, e.getBoundingClientRect()))
        return a();
      if (N !== f) {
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
  const c = mt(e), u = () => a(n);
  return c.addEventListener("resize", u), a(!0), () => {
    c.removeEventListener("resize", u), l();
  };
}
function Sk(e, t, n, r) {
  r === void 0 && (r = {});
  const {
    ancestorScroll: o = !0,
    ancestorResize: s = !0,
    elementResize: l = typeof ResizeObserver == "function",
    layoutShift: a = typeof IntersectionObserver == "function",
    animationFrame: c = !1
  } = r, u = Rp(e), p = o || s ? [...u ? Ko(u) : [], ...t ? Ko(t) : []] : [];
  p.forEach((C) => {
    o && C.addEventListener("scroll", n), s && C.addEventListener("resize", n);
  });
  const f = u && a ? wk(u, n, s) : null;
  let m = -1, d = null, g = -1, x = -1, j = !1;
  l && (d = new ResizeObserver((C) => {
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
        width: T,
        height: z
      } = N;
      (T !== g || z !== x) && (E = !0), g = T, x = z;
    }), E && (d && t && (d.unobserve(t), cancelAnimationFrame(m), m = requestAnimationFrame(() => {
      var S;
      (S = d) == null || S.observe(t);
    }), j = k), n());
  }), u && !c && d.observe(u), t && d.observe(t));
  let v, y = null, w = !1;
  c && b();
  function b() {
    const C = fs(e);
    y && !tw(y, C) && n(), y = C, w || (v = requestAnimationFrame(b));
  }
  return n(), () => {
    var C;
    p.forEach((E) => {
      o && E.removeEventListener("scroll", n), s && E.removeEventListener("resize", n);
    }), f == null || f(), (C = d) == null || C.disconnect(), d = null, c && (w = !0, cancelAnimationFrame(v));
  };
}
const jk = QC, bk = ZC, Ck = GC, kk = ek, Ek = YC, Rk = UC, Nk = JC, Pk = (e, t, n) => {
  const r = /* @__PURE__ */ new Map(), o = n ?? {}, s = {
    ...xk,
    ...o.platform,
    _c: r
  };
  return WC(e, t, {
    ...o,
    platform: s
  });
};
var _k = typeof document < "u", Ik = function() {
}, ol = _k ? h.useLayoutEffect : Ik;
function ya(e, t) {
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
        if (!ya(e[r], t[r]))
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
      if (!(s === "_owner" && e.$$typeof) && !ya(e[s], t[s]))
        return !1;
    }
    return !0;
  }
  return e !== e && t !== t;
}
function nw(e) {
  return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function zm(e, t) {
  const n = nw(e);
  return Math.round(t * n) / n;
}
const Dk = {
  ...mn
}, Tk = Dk.useInsertionEffect || ((e) => e());
function $m(e) {
  const t = h.useRef(e);
  return Tk(() => {
    t.current = e;
  }), t;
}
function Mk(e) {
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
  } = e, [p, f] = h.useState({
    x: 0,
    y: 0,
    strategy: n,
    placement: t,
    middlewareData: {},
    isPositioned: !1
  }), [m, d] = h.useState(r);
  ya(m, r) || d(r);
  const [g, x] = h.useState(null), [j, v] = h.useState(null), y = h.useCallback((D) => {
    D !== E.current && (E.current = D, x(D));
  }, []), w = h.useCallback((D) => {
    D !== k.current && (k.current = D, v(D));
  }, []), b = s || g, C = l || j, E = h.useRef(null), k = h.useRef(null), S = h.useRef(p), M = c != null, N = $m(c), T = $m({
    placement: t,
    strategy: n,
    middleware: m,
    ...o && {
      platform: o
    },
    open: u
  }), z = h.useCallback(() => {
    !E.current || !k.current || Pk(E.current, k.current, T.current).then((D) => {
      const A = {
        ...D,
        // The floating element's position may be recomputed while it's closed
        // but still mounted (such as when transitioning out). To ensure
        // `isPositioned` will be `false` initially on the next open, avoid
        // setting it to `true` when `open === false` (must be specified).
        isPositioned: T.current.open !== !1
      };
      P.current && !ya(S.current, A) && (S.current = A, Mt.flushSync(() => {
        f(A);
      }));
    });
  }, [T]);
  ol(() => {
    u === !1 && S.current.isPositioned && (S.current.isPositioned = !1, f((D) => ({
      ...D,
      isPositioned: !1
    })));
  }, [u]);
  const P = h.useRef(!1);
  ol(() => (P.current = !0, () => {
    P.current = !1;
  }), []);
  const R = h.useRef(!1);
  ol(() => {
    if (b && (E.current = b), C && (k.current = C), b && C) {
      if (R.current = !0, N.current)
        return N.current(b, C, z);
      z();
    }
  }, [b, C, z, N, M]), ol(() => {
    b && C && !R.current && z(), R.current = !1;
  }, [b, C, z, M, t, n, m]);
  const _ = h.useMemo(() => ({
    reference: E,
    floating: k,
    setReference: y,
    setFloating: w
  }), [y, w]), L = h.useMemo(() => ({
    reference: b,
    floating: C
  }), [b, C]), O = h.useMemo(() => {
    const D = {
      position: n,
      left: 0,
      top: 0
    };
    if (!L.floating)
      return D;
    const A = zm(L.floating, p.x), I = zm(L.floating, p.y);
    return a ? {
      ...D,
      transform: "translate(" + A + "px, " + I + "px)",
      ...nw(L.floating) >= 1.5 && {
        willChange: "transform"
      }
    } : {
      position: n,
      left: A,
      top: I
    };
  }, [n, a, L.floating, p.x, p.y]);
  return h.useMemo(() => ({
    ...p,
    update: z,
    refs: _,
    elements: L,
    floatingStyles: O
  }), [p, z, _, L, O]);
}
function Fk(e) {
  return {}.hasOwnProperty.call(e, "current");
}
const Ak = (e) => ({
  name: "arrow",
  options: e,
  fn(t) {
    const {
      element: n,
      padding: r
    } = typeof e == "function" ? e(t) : e, o = n && Fk(n) ? n.current : n;
    return o ? Rk({
      element: o,
      padding: r
    }).fn(t) : {};
  }
}), Zr = (e) => (t, n) => ({
  ...e(t),
  options: [t, n]
}), Ok = /* @__PURE__ */ Zr(jk), Lk = /* @__PURE__ */ Zr(bk), zk = /* @__PURE__ */ Zr(Nk), $k = /* @__PURE__ */ Zr(Ck), Vk = /* @__PURE__ */ Zr(kk), Bk = /* @__PURE__ */ Zr(Ek), Hk = /* @__PURE__ */ Zr(Ak);
var Wk = Object.defineProperty, Uk = (e, t) => Wk(e, "name", { value: t, configurable: !0 });
function Np(e) {
  const [t, n] = h.useState(void 0);
  return Be(() => {
    if (e) {
      const r = e.offsetWidth, o = e.offsetHeight;
      n((u) => u && u.width === r && u.height === o ? u : { width: r, height: o });
      let s = r, l = o, a = 0;
      const c = new ResizeObserver((u) => {
        if (!Array.isArray(u) || !u.length)
          return;
        const p = u[0];
        window.cancelAnimationFrame(a), a = window.requestAnimationFrame(() => {
          let f, m;
          if ("borderBoxSize" in p) {
            const d = p.borderBoxSize, g = Array.isArray(d) ? d[0] : d;
            f = g.inlineSize, m = g.blockSize;
          } else
            f = e.offsetWidth, m = e.offsetHeight;
          f === s && m === l || (s = f, l = m, n({ width: f, height: m }));
        });
      });
      return c.observe(e, { box: "border-box" }), () => {
        window.cancelAnimationFrame(a), c.unobserve(e);
      };
    } else
      n(void 0);
  }, [e]), t;
}
Uk(Np, "useSize");
var Gk = Object.defineProperty, dr = (e, t) => Gk(e, "name", { value: t, configurable: !0 }), Vm = {
  Partial: "partial"
}, Qc = {
  Flip: "flip",
  Shift: "shift"
}, Bm = {
  Optimized: "optimized",
  Always: "always"
}, rw = "Popper", [ow, qa] = /* @__PURE__ */ Sr(rw), [Kk, iw] = ow(rw), sw = /* @__PURE__ */ dr((e) => {
  const { __scopePopper: t, children: n } = e, r = h.useRef(null), [o] = h.useState(() => /* @__PURE__ */ new Set()), [s, l] = h.useState(void 0), a = h.useCallback(
    (u) => {
      r.current = u;
      for (const p of o)
        p(u);
    },
    [o]
  ), c = h.useCallback(
    (u) => (o.add(u), () => {
      o.delete(u);
    }),
    [o]
  );
  return /* @__PURE__ */ i.jsx(
    Kk,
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
}, "Popper"), Xk = "PopperAnchor", lw = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ dr(function(t, n) {
    const { __scopePopper: r, virtualRef: o, ...s } = t, l = iw(Xk, r), a = h.useRef(null), c = l.onAnchorChange, u = h.useCallback(
      (g) => {
        a.current = g, g && c(g);
      },
      [c]
    ), p = Se(n, u);
    h.useEffect(() => {
      const g = (o == null ? void 0 : o.current) || a.current;
      l.anchorRef.current !== g && c(g);
    });
    const f = l.placementState && Qa(l.placementState), m = f == null ? void 0 : f[0], d = f == null ? void 0 : f[1];
    return o ? null : /* @__PURE__ */ i.jsx(
      xe.div,
      {
        "data-radix-popper-side": m,
        "data-radix-popper-align": d,
        ...s,
        ref: p
      }
    );
  }, "PopperAnchor")
), aw = "PopperContent", [Yk, JD] = ow(aw), cw = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ dr(function(t, n) {
    var ce, re, ne, he, yn, oo, zt;
    const {
      __scopePopper: r,
      side: o = "bottom",
      sideOffset: s = 0,
      align: l = "center",
      alignOffset: a = 0,
      arrowPadding: c = 0,
      avoidCollisions: u = !0,
      collisionBoundary: p = [],
      collisionPadding: f = 0,
      collisionStrategy: m = Qc.Flip,
      sticky: d = Vm.Partial,
      hideWhenDetached: g = !1,
      updatePositionStrategy: x = Bm.Optimized,
      onPlaced: j,
      ...v
    } = t, y = iw(aw, r), [w, b] = h.useState(null), { anchorRef: C, subscribeToAnchorChange: E } = y;
    Be(() => (b(C.current), E(b)), [C, E]);
    const [k, S] = h.useState(null), M = Se(n, S), [N, T] = h.useState(null), z = Np(N), P = (z == null ? void 0 : z.width) ?? 0, R = (z == null ? void 0 : z.height) ?? 0, _ = o + (l !== "center" ? "-" + l : ""), L = typeof f == "number" ? f : { top: 0, right: 0, bottom: 0, left: 0, ...f }, O = Array.isArray(p) ? p : [p], D = O.length > 0, A = {
      padding: L,
      boundary: O.filter(uw),
      // with `strategy: 'fixed'`, this is the only way to get it to respect boundaries
      altBoundary: D
    }, { refs: I, floatingStyles: $, placement: F, isPositioned: V, middlewareData: K } = Mk({
      // default to `fixed` strategy so users don't have to pick and we also avoid focus scroll issues
      strategy: "fixed",
      placement: _,
      whileElementsMounted: /* @__PURE__ */ dr((...Ln) => Sk(...Ln, {
        animationFrame: x === Bm.Always
      }), "whileElementsMounted"),
      elements: {
        reference: w
      },
      middleware: [
        Ok({ mainAxis: s + R, alignmentAxis: a }),
        u && Lk({
          mainAxis: !0,
          crossAxis: m === Qc.Shift,
          // Spread rather than passing `limiter: undefined`, which
          // `exactOptionalPropertyTypes` rejects for Floating UI's optional option.
          ...d === Vm.Partial ? { limiter: zk() } : {},
          ...A
        }),
        u && m === Qc.Flip && $k({ ...A }),
        Vk({
          ...A,
          apply: /* @__PURE__ */ dr(({ elements: Ln, rects: kr, availableWidth: Fs, availableHeight: As }) => {
            const { width: mc, height: gc } = kr.reference, $t = Ln.floating.style;
            $t.setProperty("--radix-popper-available-width", `${Fs}px`), $t.setProperty("--radix-popper-available-height", `${As}px`), $t.setProperty("--radix-popper-anchor-width", `${mc}px`), $t.setProperty("--radix-popper-anchor-height", `${gc}px`);
          }, "apply")
        }),
        N && Hk({ element: N, padding: c }),
        qk({ arrowWidth: P, arrowHeight: R }),
        g && // `hide` detects whether the anchor (reference) is clipped, so when
        // no explicit `collisionBoundary` is set we omit `boundary` entirely
        // and fall back to Floating UI's default clipping ancestors (e.g. a
        // scrollable menu). This lets an occluded submenu hide once its anchor
        // scrolls out of view (#3237). The collision/size middlewares
        // deliberately keep the viewport-based default to avoid clamping
        // content rendered inside transformed or overflow-clipping portal
        // containers. The key is omitted rather than set to `undefined`
        // because `exactOptionalPropertyTypes` rejects the explicit value.
        Bk(
          D ? { strategy: "referenceHidden", ...A } : {
            strategy: "referenceHidden",
            padding: A.padding,
            altBoundary: A.altBoundary
          }
        )
      ]
    }), W = y.setPlacementState;
    Be(() => (W(F), () => {
      W(void 0);
    }), [F, W]);
    const [G, q] = Qa(F), le = hn(j);
    Be(() => {
      V && (le == null || le());
    }, [V, le]);
    const oe = (ce = K.arrow) == null ? void 0 : ce.x, me = (re = K.arrow) == null ? void 0 : re.y, On = ((ne = K.arrow) == null ? void 0 : ne.centerOffset) !== 0, [Y, ae] = h.useState();
    return Be(() => {
      k && ae(window.getComputedStyle(k).zIndex);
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
          zIndex: Y,
          "--radix-popper-transform-origin": [
            (he = K.transformOrigin) == null ? void 0 : he.x,
            (yn = K.transformOrigin) == null ? void 0 : yn.y
          ].join(" "),
          // hide the content if using the hide middleware and should be hidden
          // set visibility to hidden and disable pointer events so the UI behaves
          // as if the PopperContent isn't there at all
          ...((oo = K.hide) == null ? void 0 : oo.referenceHidden) && {
            visibility: "hidden",
            pointerEvents: "none"
          }
        },
        dir: t.dir,
        children: /* @__PURE__ */ i.jsx(
          Yk,
          {
            scope: r,
            placedSide: G,
            placedAlign: q,
            onArrowChange: T,
            arrowX: oe,
            arrowY: me,
            shouldHideArrow: On,
            children: /* @__PURE__ */ i.jsx(
              xe.div,
              {
                "data-side": G,
                "data-align": q,
                ...v,
                ref: M,
                style: {
                  ...v.style,
                  // if the PopperContent hasn't been placed yet (not all
                  // measurements done) we prevent animations so that users'
                  // animations don't kick in too early from the wrong sides.
                  animation: V ? (zt = v.style) == null ? void 0 : zt.animation : "none"
                }
              }
            )
          }
        )
      }
    );
  }, "PopperContent")
);
function uw(e) {
  return e !== null;
}
dr(uw, "isNotNull");
var qk = /* @__PURE__ */ dr((e) => ({
  name: "transformOrigin",
  options: e,
  fn(t) {
    var j, v, y;
    const { placement: n, rects: r, middlewareData: o } = t, l = ((j = o.arrow) == null ? void 0 : j.centerOffset) !== 0, a = l ? 0 : e.arrowWidth, c = l ? 0 : e.arrowHeight, [u, p] = Qa(n), f = { start: "0%", center: "50%", end: "100%" }[p], m = (((v = o.arrow) == null ? void 0 : v.x) ?? 0) + a / 2, d = (((y = o.arrow) == null ? void 0 : y.y) ?? 0) + c / 2;
    let g = "", x = "";
    return u === "bottom" ? (g = l ? f : `${m}px`, x = `${-c}px`) : u === "top" ? (g = l ? f : `${m}px`, x = `${r.floating.height + c}px`) : u === "right" ? (g = `${-c}px`, x = l ? f : `${d}px`) : u === "left" && (g = `${r.floating.width + c}px`, x = l ? f : `${d}px`), { data: { x: g, y: x } };
  }
}), "transformOrigin");
function Qa(e) {
  const [t, n = "center"] = e.split("-");
  return [t, n];
}
dr(Qa, "getSideAndAlignFromPlacement");
var Qk = Object.defineProperty, Jr = (e, t) => Qk(e, "name", { value: t, configurable: !0 }), Zk = h.createContext(null), Pp = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ Jr(function(t, n) {
    var m;
    const { container: r, ...o } = t, s = h.useContext(Zk), l = h.useContext(_p), a = h.useRef(null), c = h.useCallback(
      (d) => {
        var g;
        (g = a.current) == null || g.call(a), a.current = d && l ? l.register(d) : null;
      },
      [l]
    ), u = Se(n, c);
    if (!Jk())
      return null;
    const f = r || s || ((m = globalThis == null ? void 0 : globalThis.document) == null ? void 0 : m.body) || null;
    return f ? Mt.createPortal(/* @__PURE__ */ i.jsx(xe.div, { ...o, ref: u }), f) : null;
  }, "Portal")
), _p = h.createContext(null);
function Za({ registry: e, children: t }) {
  return /* @__PURE__ */ i.jsx(_p.Provider, { value: e, children: t });
}
Jr(Za, "PortalRegistryProvider");
function Ja() {
  const e = h.useContext(_p), [t] = h.useState(() => {
    const n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set();
    return {
      elements: n,
      register(o) {
        n.add(o);
        for (const l of r)
          Td(l, o);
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
          Td(s, l);
        return () => {
          r.delete(s);
        };
      }
    };
  });
  return t;
}
Jr(Ja, "usePortalRegistry");
function Td(e, t) {
  const n = e.listener(t);
  n && e.cleanups.set(t, n);
}
Jr(Td, "notifySubscription");
var dw = mn[" useSyncExternalStore ".trim().toString()];
function fw() {
  return () => {
  };
}
Jr(fw, "subscribe");
function pw() {
  return dw(
    fw,
    () => !0,
    () => !1
  );
}
Jr(pw, "useIsHydratedModern");
function hw() {
  const [e, t] = h.useState(!1);
  return Be(() => t(!0), []), e;
}
Jr(hw, "useIsHydratedLegacy");
var Jk = typeof dw == "function" ? pw : hw, eE = Object.defineProperty, Dn = (e, t) => eE(e, "name", { value: t, configurable: !0 });
function mw(e, t) {
  const [n, r] = h.useState(e), o = h.useRef(n), s = h.useCallback(
    (l) => {
      const c = t[o.current][l];
      c !== void 0 && (o.current = c, r(c));
    },
    [t]
  );
  return [n, s];
}
Dn(mw, "useStateMachine");
var ni = /* @__PURE__ */ Dn((e) => {
  const { present: t, children: n } = e, r = gw(t), o = typeof n == "function" ? n({ present: r.isPresent }) : h.Children.only(n), s = vw(r.ref, yw(o));
  return typeof n == "function" || r.isPresent ? h.cloneElement(o, { ref: s }) : null;
}, "Presence"), tE = {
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
function gw(e) {
  const [t, n] = h.useState(), r = h.useRef(null), o = h.useRef(e), s = h.useRef("none"), l = h.useRef(void 0), a = e ? "mounted" : "unmounted", [c, u] = mw(a, tE);
  return h.useEffect(() => {
    c === "mounted" ? (s.current = l.current ?? mo(r.current), l.current = void 0) : s.current = "none";
  }, [c]), Be(() => {
    const p = r.current, f = o.current;
    if (f !== e) {
      const d = s.current, g = mo(p);
      e ? (l.current = g, u("MOUNT")) : g === "none" || (p == null ? void 0 : p.display) === "none" ? u("UNMOUNT") : u(f && d !== g ? "ANIMATION_OUT" : "UNMOUNT"), o.current = e;
    }
  }, [e, u]), Be(() => {
    if (t) {
      let p;
      const f = t.ownerDocument.defaultView ?? window, m = /* @__PURE__ */ Dn((g) => {
        const j = mo(r.current).includes(CSS.escape(g.animationName));
        if (g.target === t && j && (u("ANIMATION_END"), !o.current)) {
          const v = t.style.animationFillMode;
          t.style.animationFillMode = "forwards", p = f.setTimeout(() => {
            t.style.animationFillMode === "forwards" && (t.style.animationFillMode = v);
          });
        }
      }, "handleAnimationEnd"), d = /* @__PURE__ */ Dn((g) => {
        g.target === t && (s.current = mo(r.current));
      }, "handleAnimationStart");
      return t.addEventListener("animationstart", d), t.addEventListener("animationcancel", m), t.addEventListener("animationend", m), () => {
        f.clearTimeout(p), t.removeEventListener("animationstart", d), t.removeEventListener("animationcancel", m), t.removeEventListener("animationend", m);
      };
    } else
      u("ANIMATION_END");
  }, [t, u]), {
    isPresent: ["mounted", "unmountSuspended"].includes(c),
    ref: h.useCallback((p) => {
      if (p) {
        const f = getComputedStyle(p);
        r.current = f, l.current = mo(f);
      } else
        r.current = null;
      n(p);
    }, [])
  };
}
Dn(gw, "usePresence");
function Il(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
Dn(Il, "setRef");
function vw(...e) {
  const t = h.useRef(e);
  t.current = e;
  const n = h.useRef([]);
  return h.useCallback((r) => {
    if (r === null) {
      const a = n.current;
      n.current = [];
      for (const c of a)
        Il(c, null);
      return;
    }
    const o = t.current;
    n.current = o;
    let s = !1;
    const l = o.map((a) => {
      const c = Il(a, r);
      return !s && typeof c == "function" && (s = !0), c;
    });
    if (s)
      return () => {
        n.current = [];
        for (let a = 0; a < l.length; a++) {
          const c = l[a];
          typeof c == "function" ? c() : Il(o[a], null);
        }
      };
  }, []);
}
Dn(vw, "useStableComposedRefs");
function mo(e) {
  return (e == null ? void 0 : e.animationName) || "none";
}
Dn(mo, "getAnimationName");
function yw(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
Dn(yw, "getElementRef");
var nE = Object.defineProperty, rE = (e, t) => nE(e, "name", { value: t, configurable: !0 }), Hm = mn[" useEffectEvent ".trim().toString()], Wm = mn[" useInsertionEffect ".trim().toString()];
function xw(e) {
  if (typeof Hm == "function")
    return Hm(e);
  const t = h.useRef(() => {
    throw new Error("Cannot call an event handler while rendering.");
  });
  return typeof Wm == "function" ? Wm(() => {
    t.current = e;
  }) : Be(() => {
    t.current = e;
  }), h.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
rE(xw, "useEffectEvent");
var oE = Object.defineProperty, Ns = (e, t) => oE(e, "name", { value: t, configurable: !0 }), iE = mn[" useInsertionEffect ".trim().toString()] || Be;
function Xo({
  prop: e,
  defaultProp: t,
  onChange: n = /* @__PURE__ */ Ns(() => {
  }, "onChange"),
  caller: r
}) {
  const [o, s, l] = ww({
    defaultProp: t,
    onChange: n
  }), a = e !== void 0, c = a ? e : o, u = h.useCallback(
    (p) => {
      var f;
      if (a) {
        const m = Sw(p) ? p(e) : p;
        m !== e && ((f = l.current) == null || f.call(l, m));
      } else
        s(p);
    },
    [a, e, s, l]
  );
  return [c, u];
}
Ns(Xo, "useControllableState");
function ww({
  defaultProp: e,
  onChange: t
}) {
  const [n, r] = h.useState(e), o = h.useRef(n), s = h.useRef(t);
  return iE(() => {
    s.current = t;
  }, [t]), h.useEffect(() => {
    var l;
    o.current !== n && ((l = s.current) == null || l.call(s, n), o.current = n);
  }, [n, o]), [n, r, s];
}
Ns(ww, "useUncontrolledState");
function Sw(e) {
  return typeof e == "function";
}
Ns(Sw, "isFunction");
var Um = Symbol("RADIX:SYNC_STATE");
function sE(e, t, n, r) {
  const { prop: o, defaultProp: s, onChange: l, caller: a } = t, c = o !== void 0, u = xw(l), p = [{ ...n, state: s }];
  r && p.push(r);
  const [f, m] = h.useReducer(
    (j, v) => {
      if (v.type === Um)
        return { ...j, state: v.state };
      const y = e(j, v);
      return c && !Object.is(y.state, j.state) && u(y.state), y;
    },
    ...p
  ), d = f.state, g = h.useRef(d);
  h.useEffect(() => {
    g.current !== d && (g.current = d, c || u(d));
  }, [d, g, c]);
  const x = h.useMemo(() => o !== void 0 ? { ...f, state: o } : f, [f, o]);
  return h.useEffect(() => {
    c && !Object.is(o, f.state) && m({ type: Um, state: o });
  }, [o, f.state, c]), [x, m];
}
Ns(sE, "useControllableStateReducer");
var lE = Object.freeze({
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
}), aE = Object.defineProperty, se = (e, t) => aE(e, "name", { value: t, configurable: !0 }), yi = /* @__PURE__ */ new WeakMap(), il = /* @__PURE__ */ new WeakMap(), Zc = 0, Jc = /* @__PURE__ */ new Map(), cE = /* @__PURE__ */ new Set([
  //
  "link",
  "meta",
  "noscript",
  "script",
  "style",
  "template"
]), Gm = "[aria-live], [data-radix-aria-hidden-exclude]", Md = "radix-aria-hidden-exclude-mount", Fd = "radix-aria-hidden-exclude-unmount";
function uE(e) {
  Tp(
    e,
    new Event(Md, { bubbles: !0, composed: !0 })
  );
}
se(uE, "notifyExcludedElementMounted");
function dE(e) {
  Tp(
    e,
    new Event(Fd, { bubbles: !0, composed: !0 })
  );
}
se(dE, "notifyExcludedElementUnmounting");
var Km;
function jw() {
  const e = /* @__PURE__ */ se((t, n) => Object.getOwnPropertyDescriptor(t, n).get, "getNativeGetter");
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
se(jw, "getNativeDomMembers");
function Le() {
  return Km ?? (Km = jw()), Km;
}
se(Le, "getNativeDom");
function ec(e) {
  return Le().nodeType.call(e) === Node.ELEMENT_NODE;
}
se(ec, "isElement");
function ps(e) {
  return Le().parentNode.call(e);
}
se(ps, "getParentNode");
function bw(e) {
  return Le().parentElement.call(e);
}
se(bw, "getParentElement");
function Dl(e) {
  return Le().isConnected.call(e);
}
se(Dl, "isConnected");
function Nt(e, t) {
  return Le().contains.call(e, t);
}
se(Nt, "contains");
function xa(e) {
  return Le().localName.call(e);
}
se(xa, "getLocalName");
function Ip(e) {
  return ec(e) ? Le().firstElementChild.call(e) : e.firstElementChild;
}
se(Ip, "getFirstElementChild");
function Dp(e) {
  return Le().nextElementSibling.call(e);
}
se(Dp, "getNextElementSibling");
function Cw(e, t) {
  return Le().getAttribute.call(e, t);
}
se(Cw, "getAttribute");
function Ad(e, t, n) {
  Le().setAttribute.call(e, t, n);
}
se(Ad, "setAttribute");
function Od(e, t) {
  Le().removeAttribute.call(e, t);
}
se(Od, "removeAttribute");
function Ld(e, t) {
  return ec(e) ? Le().querySelectorAll.call(e, t) : e.querySelectorAll(t);
}
se(Ld, "querySelectorAll");
function Tl(e) {
  const t = [], n = /* @__PURE__ */ se((r) => {
    "assignedNodes" in r && typeof r.assignedNodes == "function" && r.assignedNodes().length > 0 && t.push(r);
  }, "addIfRendering");
  ec(e) && xa(e) === "slot" && n(e);
  for (let r = Ip(e); r !== null; r = Dp(r)) {
    xa(r) === "slot" && n(r);
    for (const o of Le().getElementsByTagName.call(r, "slot"))
      n(o);
  }
  return t;
}
se(Tl, "getRenderingSlots");
function zd(e, t, n) {
  Le().addEventListener.call(e, t, n);
}
se(zd, "addEventListener");
function $d(e, t, n) {
  Le().removeEventListener.call(e, t, n);
}
se($d, "removeEventListener");
function Tp(e, t) {
  Le().dispatchEvent.call(e, t);
}
se(Tp, "dispatchEvent");
function Ar(e) {
  const t = ps(e);
  return t ? Le().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ? t : null : Ar(t) : null;
}
se(Ar, "getContainingShadowRoot");
function kw(e) {
  var t;
  return ((t = Ar(e)) == null ? void 0 : t.host) ?? null;
}
se(kw, "unwrapHost");
function Vd(e) {
  return e.composedPath()[0] ?? e.target;
}
se(Vd, "getEventTarget");
function Ew(e) {
  const t = ps(e);
  return t && Le().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ?? null : bw(e);
}
se(Ew, "getComposedParentElement");
function Mp(e, t) {
  if (Nt(e, t))
    return t;
  const n = kw(t);
  return n && Nt(e, n) ? n : null;
}
se(Mp, "getCorrectedTarget");
function Rw(e, t) {
  const n = /* @__PURE__ */ new Map();
  for (const r of t) {
    const o = Mp(e, r);
    o && n.set(r, o);
  }
  return n;
}
se(Rw, "correctTargets");
function Fp(e, t, n, r) {
  const o = Rw(t, e), s = Jc.get(n) ?? /* @__PURE__ */ new WeakMap();
  Jc.set(n, s);
  const l = /* @__PURE__ */ new Set(), a = /* @__PURE__ */ new WeakSet(), c = new Map(o);
  for (const P of Ld(t, Gm))
    c.set(P, P);
  const u = /* @__PURE__ */ new Set();
  for (const [P, R] of o) {
    if (R === P)
      continue;
    a.add(R);
    const _ = Ar(P);
    _ && !y(R) && (u.add(_), x(_));
  }
  let p = /* @__PURE__ */ new Set(), f = /* @__PURE__ */ new Set(), m = !1;
  g(t, c.values());
  for (const P of u)
    j(P);
  return Zc++, zd(t, Md, E), zd(t, Fd, k), Object.assign(/* @__PURE__ */ se(() => {
    m = !0, $d(t, Md, E), $d(t, Fd, k);
    for (const P of l)
      b(P);
    Zc--, Zc || (yi = /* @__PURE__ */ new WeakMap(), il = /* @__PURE__ */ new WeakMap(), Jc.clear());
  }, "undo"), {
    keep(P) {
      return m || S(P), () => M(P);
    }
  });
  function g(P, R) {
    p = /* @__PURE__ */ new Set(), f = new Set(c.keys());
    for (const _ of R)
      T(_);
    z(P), p.clear(), f.clear();
  }
  function x(P) {
    a.add(P.host);
    for (const R of Ld(P, Gm))
      c.has(R) || c.set(R, P.host);
  }
  function j(P) {
    const R = Tl(P);
    for (const _ of c.keys())
      Nt(P, _) && R.push(_);
    g(P, R);
  }
  function v(P, R) {
    return P !== null && Nt(P, R) && Tl(R).length > 0;
  }
  function y(P) {
    for (const R of c.keys())
      if (Nt(R, P))
        return !0;
    return !1;
  }
  function w(P) {
    const R = Cw(P, r), _ = r === "inert" ? R !== null : R !== null && R !== "false", L = (yi.get(P) || 0) + 1, O = (s.get(P) || 0) + 1;
    yi.set(P, L), s.set(P, O), l.add(P), L === 1 && _ && il.set(P, !0), O === 1 && Ad(P, n, "true"), _ || Ad(P, r, "true");
  }
  function b(P) {
    const R = yi.get(P) - 1, _ = s.get(P) - 1;
    yi.set(P, R), s.set(P, _), l.delete(P), R || (il.has(P) || Od(P, r), il.delete(P)), _ || Od(P, n);
  }
  function C(P) {
    for (const [R, _] of c)
      if (Nt(P, R) || _ !== R && Nt(P, _))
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
    const R = Mp(t, P);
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
    if (b(_), Nt(_, P)) {
      const A = Ar(_) !== null;
      g(_, [
        P,
        ...A ? Tl(_) : []
      ]);
      return;
    }
    const D = Ar(P);
    D && x(D), g(_, [R]), D && j(D);
  }
  function M(P) {
    const R = c.get(P);
    if (!R)
      return;
    const _ = [];
    let L = N(P);
    for (; L; )
      _.push(L), L = N(L);
    const O = R === P ? null : Ar(P);
    queueMicrotask(() => {
      if (m || Dl(P))
        return;
      c.delete(P);
      for (const [I, $] of c)
        $ !== I && !Dl(I) && c.delete(I);
      let D = null;
      for (const I of _)
        if (Dl(I)) {
          if (C(I) || y(I))
            break;
          a.has(I) && !v(O, I) && (D = I);
        }
      if (!D)
        return;
      const A = O !== null && Nt(D, R);
      for (const I of l)
        (Nt(D, I) || A && Nt(O, I)) && b(I);
      w(D);
    });
  }
  function N(P) {
    return ps(P) === t ? null : Ew(P);
  }
  function T(P) {
    !P || p.has(P) || (p.add(P), T(ps(P)));
  }
  function z(P) {
    if (!(!P || f.has(P))) {
      a.add(P);
      for (let R = Ip(P); R !== null; R = Dp(R))
        if (!cE.has(xa(R)))
          if (p.has(R))
            z(R);
          else
            try {
              w(R);
            } catch {
            }
    }
  }
}
se(Fp, "applyAttributeToOthers");
function Ps(e, t, n = "data-aria-hidden") {
  return Fp(e, t, n, "aria-hidden");
}
se(Ps, "hideOthers");
function Nw(e, t, n = "data-inert-ed") {
  return Fp(e, t, n, "inert");
}
se(Nw, "inertOthers");
function Pw() {
  return typeof HTMLElement < "u" && HTMLElement.prototype.hasOwnProperty("inert");
}
se(Pw, "supportsInert");
function fE(e, t, n = "data-suppressed") {
  return (Pw() ? Nw : Ps)(e, t, n);
}
se(fE, "suppressOthers");
var pE = Object.defineProperty, _w = (e, t) => pE(e, "name", { value: t, configurable: !0 });
function hE(e, t) {
  return e.width === t.width && e.height === t.height && e.top === t.top && e.right === t.right && e.bottom === t.bottom && e.left === t.left;
}
_w(hE, "rectEquals");
function Bd(e, [t, n]) {
  return Math.min(n, Math.max(t, e));
}
_w(Bd, "clamp");
var cn = function() {
  return cn = Object.assign || function(t) {
    for (var n, r = 1, o = arguments.length; r < o; r++) {
      n = arguments[r];
      for (var s in n) Object.prototype.hasOwnProperty.call(n, s) && (t[s] = n[s]);
    }
    return t;
  }, cn.apply(this, arguments);
};
function Iw(e, t) {
  var n = {};
  for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
  if (e != null && typeof Object.getOwnPropertySymbols == "function")
    for (var o = 0, r = Object.getOwnPropertySymbols(e); o < r.length; o++)
      t.indexOf(r[o]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[o]) && (n[r[o]] = e[r[o]]);
  return n;
}
function mE(e, t, n) {
  if (n || arguments.length === 2) for (var r = 0, o = t.length, s; r < o; r++)
    (s || !(r in t)) && (s || (s = Array.prototype.slice.call(t, 0, r)), s[r] = t[r]);
  return e.concat(s || Array.prototype.slice.call(t));
}
var Ml = "right-scroll-bar-position", Fl = "width-before-scroll-bar", gE = "with-scroll-bars-hidden", vE = "--removed-body-scroll-bar-size";
function eu(e, t) {
  return typeof e == "function" ? e(t) : e && (e.current = t), e;
}
function yE(e, t) {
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
var xE = typeof window < "u" ? h.useLayoutEffect : h.useEffect, Xm = /* @__PURE__ */ new WeakMap();
function wE(e, t) {
  var n = yE(null, function(r) {
    return e.forEach(function(o) {
      return eu(o, r);
    });
  });
  return xE(function() {
    var r = Xm.get(n);
    if (r) {
      var o = new Set(r), s = new Set(e), l = n.current;
      o.forEach(function(a) {
        s.has(a) || eu(a, null);
      }), s.forEach(function(a) {
        o.has(a) || eu(a, l);
      });
    }
    Xm.set(n, e);
  }, [e]), n;
}
function SE(e) {
  return e;
}
function jE(e, t) {
  t === void 0 && (t = SE);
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
        var p = l;
        l = [], p.forEach(s);
      }, u = function() {
        return Promise.resolve().then(c);
      };
      u(), n = {
        push: function(p) {
          l.push(p), u();
        },
        filter: function(p) {
          return l = l.filter(p), n;
        }
      };
    }
  };
  return o;
}
function bE(e) {
  e === void 0 && (e = {});
  var t = jE(null);
  return t.options = cn({ async: !0, ssr: !1 }, e), t;
}
var Dw = function(e) {
  var t = e.sideCar, n = Iw(e, ["sideCar"]);
  if (!t)
    throw new Error("Sidecar: please provide `sideCar` property to import the right car");
  var r = t.read();
  if (!r)
    throw new Error("Sidecar medium not found");
  return h.createElement(r, cn({}, n));
};
Dw.isSideCarExport = !0;
function CE(e, t) {
  return e.useMedium(t), Dw;
}
var Tw = bE(), tu = function() {
}, tc = h.forwardRef(function(e, t) {
  var n = h.useRef(null), r = h.useState({
    onScrollCapture: tu,
    onWheelCapture: tu,
    onTouchMoveCapture: tu
  }), o = r[0], s = r[1], l = e.forwardProps, a = e.children, c = e.className, u = e.removeScrollBar, p = e.enabled, f = e.shards, m = e.sideCar, d = e.noRelative, g = e.noIsolation, x = e.inert, j = e.allowPinchZoom, v = e.as, y = v === void 0 ? "div" : v, w = e.gapMode, b = Iw(e, ["forwardProps", "children", "className", "removeScrollBar", "enabled", "shards", "sideCar", "noRelative", "noIsolation", "inert", "allowPinchZoom", "as", "gapMode"]), C = m, E = wE([n, t]), k = cn(cn({}, b), o);
  return h.createElement(
    h.Fragment,
    null,
    p && h.createElement(C, { sideCar: Tw, removeScrollBar: u, shards: f, noRelative: d, noIsolation: g, inert: x, setCallbacks: s, allowPinchZoom: !!j, lockRef: n, gapMode: w }),
    l ? h.cloneElement(h.Children.only(a), cn(cn({}, k), { ref: E })) : h.createElement(y, cn({}, k, { className: c, ref: E }), a)
  );
});
tc.defaultProps = {
  enabled: !0,
  removeScrollBar: !0,
  inert: !1
};
tc.classNames = {
  fullWidth: Fl,
  zeroRight: Ml
};
var kE = function() {
  if (typeof __webpack_nonce__ < "u")
    return __webpack_nonce__;
};
function EE() {
  if (!document)
    return null;
  var e = document.createElement("style");
  e.type = "text/css";
  var t = kE();
  return t && e.setAttribute("nonce", t), e;
}
function RE(e, t) {
  e.styleSheet ? e.styleSheet.cssText = t : e.appendChild(document.createTextNode(t));
}
function NE(e) {
  var t = document.head || document.getElementsByTagName("head")[0];
  t.appendChild(e);
}
var PE = function() {
  var e = 0, t = null;
  return {
    add: function(n) {
      e == 0 && (t = EE()) && (RE(t, n), NE(t)), e++;
    },
    remove: function() {
      e--, !e && t && (t.parentNode && t.parentNode.removeChild(t), t = null);
    }
  };
}, _E = function() {
  var e = PE();
  return function(t, n) {
    h.useEffect(function() {
      return e.add(t), function() {
        e.remove();
      };
    }, [t && n]);
  };
}, Mw = function() {
  var e = _E(), t = function(n) {
    var r = n.styles, o = n.dynamic;
    return e(r, o), null;
  };
  return t;
}, IE = {
  left: 0,
  top: 0,
  right: 0,
  gap: 0
}, nu = function(e) {
  return parseInt(e || "", 10) || 0;
}, DE = function(e) {
  var t = window.getComputedStyle(document.body), n = t[e === "padding" ? "paddingLeft" : "marginLeft"], r = t[e === "padding" ? "paddingTop" : "marginTop"], o = t[e === "padding" ? "paddingRight" : "marginRight"];
  return [nu(n), nu(r), nu(o)];
}, TE = function(e) {
  if (e === void 0 && (e = "margin"), typeof window > "u")
    return IE;
  var t = DE(e), n = document.documentElement.clientWidth, r = window.innerWidth;
  return {
    left: t[0],
    top: t[1],
    right: t[2],
    gap: Math.max(0, r - n + t[2] - t[0])
  };
}, ME = Mw(), Ao = "data-scroll-locked", FE = function(e, t, n, r) {
  var o = e.left, s = e.top, l = e.right, a = e.gap;
  return n === void 0 && (n = "margin"), `
  .`.concat(gE, ` {
   overflow: hidden `).concat(r, `;
   padding-right: `).concat(a, "px ").concat(r, `;
  }
  body[`).concat(Ao, `] {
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
  
  .`).concat(Ml, ` {
    right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Fl, ` {
    margin-right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Ml, " .").concat(Ml, ` {
    right: 0 `).concat(r, `;
  }
  
  .`).concat(Fl, " .").concat(Fl, ` {
    margin-right: 0 `).concat(r, `;
  }
  
  body[`).concat(Ao, `] {
    `).concat(vE, ": ").concat(a, `px;
  }
`);
}, Ym = function() {
  var e = parseInt(document.body.getAttribute(Ao) || "0", 10);
  return isFinite(e) ? e : 0;
}, AE = function() {
  h.useEffect(function() {
    return document.body.setAttribute(Ao, (Ym() + 1).toString()), function() {
      var e = Ym() - 1;
      e <= 0 ? document.body.removeAttribute(Ao) : document.body.setAttribute(Ao, e.toString());
    };
  }, []);
}, OE = function(e) {
  var t = e.noRelative, n = e.noImportant, r = e.gapMode, o = r === void 0 ? "margin" : r;
  AE();
  var s = h.useMemo(function() {
    return TE(o);
  }, [o]);
  return h.createElement(ME, { styles: FE(s, !t, o, n ? "" : "!important") });
}, Hd = !1;
if (typeof window < "u")
  try {
    var sl = Object.defineProperty({}, "passive", {
      get: function() {
        return Hd = !0, !0;
      }
    });
    window.addEventListener("test", sl, sl), window.removeEventListener("test", sl, sl);
  } catch {
    Hd = !1;
  }
var ao = Hd ? { passive: !1 } : !1, LE = function(e) {
  return e.tagName === "TEXTAREA";
}, Fw = function(e, t) {
  if (!(e instanceof Element))
    return !1;
  var n = window.getComputedStyle(e);
  return (
    // not-not-scrollable
    n[t] !== "hidden" && // contains scroll inside self
    !(n.overflowY === n.overflowX && !LE(e) && n[t] === "visible")
  );
}, zE = function(e) {
  return Fw(e, "overflowY");
}, $E = function(e) {
  return Fw(e, "overflowX");
}, qm = function(e, t) {
  var n = t.ownerDocument, r = t;
  do {
    typeof ShadowRoot < "u" && r instanceof ShadowRoot && (r = r.host);
    var o = Aw(e, r);
    if (o) {
      var s = Ow(e, r), l = s[1], a = s[2];
      if (l > a)
        return !0;
    }
    r = r.parentNode;
  } while (r && r !== n.body);
  return !1;
}, VE = function(e) {
  var t = e.scrollTop, n = e.scrollHeight, r = e.clientHeight;
  return [
    t,
    n,
    r
  ];
}, BE = function(e) {
  var t = e.scrollLeft, n = e.scrollWidth, r = e.clientWidth;
  return [
    t,
    n,
    r
  ];
}, Aw = function(e, t) {
  return e === "v" ? zE(t) : $E(t);
}, Ow = function(e, t) {
  return e === "v" ? VE(t) : BE(t);
}, HE = function(e, t) {
  return e === "h" && t === "rtl" ? -1 : 1;
}, WE = function(e, t, n, r, o) {
  var s = HE(e, window.getComputedStyle(t).direction), l = s * r, a = n.target, c = t.contains(a), u = !1, p = l > 0, f = 0, m = 0;
  do {
    if (!a)
      break;
    var d = Ow(e, a), g = d[0], x = d[1], j = d[2], v = x - j - s * g;
    (g || v) && Aw(e, a) && (f += v, m += g);
    var y = a.parentNode;
    a = y && y.nodeType === Node.DOCUMENT_FRAGMENT_NODE ? y.host : y;
  } while (
    // portaled content
    !c && a !== document.body || // self content
    c && (t.contains(a) || t === a)
  );
  return (p && Math.abs(f) < 1 || !p && Math.abs(m) < 1) && (u = !0), u;
}, ll = function(e) {
  return "changedTouches" in e ? [e.changedTouches[0].clientX, e.changedTouches[0].clientY] : [0, 0];
}, Qm = function(e) {
  return [e.deltaX, e.deltaY];
}, Zm = function(e) {
  return e && "current" in e ? e.current : e;
}, UE = function(e, t) {
  return e[0] === t[0] && e[1] === t[1];
}, GE = function(e) {
  return `
  .block-interactivity-`.concat(e, ` {pointer-events: none;}
  .allow-interactivity-`).concat(e, ` {pointer-events: all;}
`);
}, KE = 0, co = [];
function XE(e) {
  var t = h.useRef([]), n = h.useRef([0, 0]), r = h.useRef(), o = h.useState(KE++)[0], s = h.useState(Mw)[0], l = h.useRef(e);
  h.useEffect(function() {
    l.current = e;
  }, [e]), h.useEffect(function() {
    if (e.inert) {
      document.body.classList.add("block-interactivity-".concat(o));
      var x = mE([e.lockRef.current], (e.shards || []).map(Zm), !0).filter(Boolean);
      return x.forEach(function(j) {
        return j.classList.add("allow-interactivity-".concat(o));
      }), function() {
        document.body.classList.remove("block-interactivity-".concat(o)), x.forEach(function(j) {
          return j.classList.remove("allow-interactivity-".concat(o));
        });
      };
    }
  }, [e.inert, e.lockRef.current, e.shards]);
  var a = h.useCallback(function(x, j) {
    if ("touches" in x && x.touches.length === 2 || x.type === "wheel" && x.ctrlKey)
      return !l.current.allowPinchZoom;
    var v = ll(x), y = n.current, w = "deltaX" in x ? x.deltaX : y[0] - v[0], b = "deltaY" in x ? x.deltaY : y[1] - v[1], C, E = x.target, k = Math.abs(w) > Math.abs(b) ? "h" : "v";
    if ("touches" in x && k === "h" && E.type === "range")
      return !1;
    var S = window.getSelection(), M = S && S.anchorNode, N = M ? M === E || M.contains(E) : !1;
    if (N)
      return !1;
    var T = qm(k, E);
    if (!T)
      return !0;
    if (T ? C = k : (C = k === "v" ? "h" : "v", T = qm(k, E)), !T)
      return !1;
    if (!r.current && "changedTouches" in x && (w || b) && (r.current = C), !C)
      return !0;
    var z = r.current || C;
    return WE(z, j, x, z === "h" ? w : b);
  }, []), c = h.useCallback(function(x) {
    var j = x;
    if (!(!co.length || co[co.length - 1] !== s)) {
      var v = "deltaY" in j ? Qm(j) : ll(j), y = t.current.filter(function(C) {
        return C.name === j.type && (C.target === j.target || j.target === C.shadowParent) && UE(C.delta, v);
      })[0];
      if (y && y.should) {
        j.cancelable && j.preventDefault();
        return;
      }
      if (!y) {
        var w = (l.current.shards || []).map(Zm).filter(Boolean).filter(function(C) {
          return C.contains(j.target);
        }), b = w.length > 0 ? a(j, w[0]) : !l.current.noIsolation;
        b && j.cancelable && j.preventDefault();
      }
    }
  }, []), u = h.useCallback(function(x, j, v, y) {
    var w = { name: x, delta: j, target: v, should: y, shadowParent: YE(v) };
    t.current.push(w), setTimeout(function() {
      t.current = t.current.filter(function(b) {
        return b !== w;
      });
    }, 1);
  }, []), p = h.useCallback(function(x) {
    n.current = ll(x), r.current = void 0;
  }, []), f = h.useCallback(function(x) {
    u(x.type, Qm(x), x.target, a(x, e.lockRef.current));
  }, []), m = h.useCallback(function(x) {
    u(x.type, ll(x), x.target, a(x, e.lockRef.current));
  }, []);
  h.useEffect(function() {
    return co.push(s), e.setCallbacks({
      onScrollCapture: f,
      onWheelCapture: f,
      onTouchMoveCapture: m
    }), document.addEventListener("wheel", c, ao), document.addEventListener("touchmove", c, ao), document.addEventListener("touchstart", p, ao), function() {
      co = co.filter(function(x) {
        return x !== s;
      }), document.removeEventListener("wheel", c, ao), document.removeEventListener("touchmove", c, ao), document.removeEventListener("touchstart", p, ao);
    };
  }, []);
  var d = e.removeScrollBar, g = e.inert;
  return h.createElement(
    h.Fragment,
    null,
    g ? h.createElement(s, { styles: GE(o) }) : null,
    d ? h.createElement(OE, { noRelative: e.noRelative, gapMode: e.gapMode }) : null
  );
}
function YE(e) {
  for (var t = null; e !== null; )
    e instanceof ShadowRoot && (t = e.host, e = e.host), e = e.parentNode;
  return t;
}
const qE = CE(Tw, XE);
var nc = h.forwardRef(function(e, t) {
  return h.createElement(tc, cn({}, e, { ref: t, sideCar: qE }));
});
nc.classNames = tc.classNames;
var QE = Object.defineProperty, fe = (e, t) => QE(e, "name", { value: t, configurable: !0 }), Jm = {
  ItemAligned: "item-aligned",
  Popper: "popper"
}, ZE = {
  RTL: "rtl"
}, JE = [" ", "Enter", "ArrowUp", "ArrowDown"], eR = [" ", "Enter"], Yo = "Select", [rc, Ap, tR] = /* @__PURE__ */ wx(Yo), [eo, eT] = /* @__PURE__ */ Sr(Yo, [
  tR,
  qa
]), Op = qa(), [nR, to] = eo(Yo), [rR, oR] = eo(Yo);
function Lw(e) {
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
    name: p,
    autoComplete: f,
    disabled: m,
    required: d,
    form: g,
    // @ts-expect-error internal render prop used by `Select` to compose its default parts
    internal_do_not_use_render: x
  } = e, j = Op(t), [v, y] = h.useState(null), [w, b] = h.useState(null), [C, E] = h.useState(!1), k = Ex(u), [S, M] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Yo
  }), [N, T] = Xo({
    prop: l,
    defaultProp: a,
    onChange: c,
    caller: Yo
  }), z = h.useRef(null), P = h.useRef(!1), [R, _] = h.useState(null), L = /* @__PURE__ */ fe((G) => {
    _({
      value: G,
      hasConsumerStoppedPropagation: P.current
    }), T(G);
  }, "handleUserSelect"), O = h.useRef(N);
  h.useEffect(() => {
    const G = g ? v == null ? void 0 : v.ownerDocument.getElementById(g) : v == null ? void 0 : v.form;
    if (G instanceof HTMLFormElement) {
      const q = /* @__PURE__ */ fe(() => T(O.current), "reset");
      return G.addEventListener("reset", q), () => G.removeEventListener("reset", q);
    }
  }, [g, v, T]);
  const D = v ? !!g || !!v.closest("form") : !0, [A, I] = h.useState(/* @__PURE__ */ new Set()), $ = ht(), F = Array.from(A).map((G) => G.props.value).join(";"), V = h.useCallback((G) => {
    I((q) => new Set(q).add(G));
  }, []), K = h.useCallback((G) => {
    I((q) => {
      const le = new Set(q);
      return le.delete(G), le;
    });
  }, []), W = {
    required: d,
    trigger: v,
    onTriggerChange: y,
    valueNode: w,
    onValueNodeChange: b,
    valueNodeHasChildren: C,
    onValueNodeHasChildrenChange: E,
    contentId: $,
    value: N,
    onValueChange: T,
    hasConsumerStoppedPropagationRef: P,
    userSelection: R,
    onUserSelect: L,
    open: S,
    onOpenChange: M,
    dir: k,
    triggerPointerDownPosRef: z,
    disabled: m,
    name: p,
    autoComplete: f,
    form: g,
    nativeOptions: A,
    nativeSelectKey: F,
    isFormControl: D
  };
  return /* @__PURE__ */ i.jsx(sw, { ...j, children: /* @__PURE__ */ i.jsx(nR, { scope: t, ...W, children: /* @__PURE__ */ i.jsx(rc.Provider, { scope: t, children: /* @__PURE__ */ i.jsx(
    rR,
    {
      scope: t,
      onNativeOptionAdd: V,
      onNativeOptionRemove: K,
      children: Vw(x) ? x(W) : n
    }
  ) }) }) });
}
fe(Lw, "SelectProvider");
var iR = /* @__PURE__ */ fe((e) => {
  const { __scopeSelect: t, children: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(
    Lw,
    {
      __scopeSelect: t,
      ...r,
      internal_do_not_use_render: ({ isFormControl: o }) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        n,
        o ? /* @__PURE__ */ i.jsx(
          DR,
          {
            __scopeSelect: t
          }
        ) : null
      ] })
    }
  );
}, "Select"), sR = "SelectTrigger", lR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, disabled: o = !1, ...s } = t, l = Op(r), a = to(sR, r), c = a.disabled || o, u = Se(n, a.onTriggerChange), p = Ap(r), f = h.useRef("touch"), [m, d, g] = Lp((j) => {
      const v = p().filter((b) => !b.disabled), y = v.find((b) => b.value === a.value), w = zp(v, j, y);
      w !== void 0 && a.onUserSelect(w.value);
    }), x = /* @__PURE__ */ fe((j) => {
      c || (a.onOpenChange(!0), g()), j && (a.triggerPointerDownPosRef.current = {
        x: Math.round(j.pageX),
        y: Math.round(j.pageY)
      });
    }, "handleOpen");
    return /* @__PURE__ */ i.jsx(lw, { asChild: !0, ...l, children: /* @__PURE__ */ i.jsx(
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
        "data-placeholder": ic(a.value) ? "" : void 0,
        ...s,
        ref: u,
        onClick: ye(s.onClick, (j) => {
          j.currentTarget.focus(), f.current !== "mouse" && x(j);
        }),
        onPointerDown: ye(s.onPointerDown, (j) => {
          f.current = j.pointerType;
          const v = j.target;
          v.hasPointerCapture(j.pointerId) && v.releasePointerCapture(j.pointerId), j.button === 0 && j.ctrlKey === !1 && j.pointerType === "mouse" && (x(j), j.preventDefault());
        }),
        onKeyDown: ye(s.onKeyDown, (j) => {
          const v = m.current !== "";
          !(j.ctrlKey || j.altKey || j.metaKey) && j.key.length === 1 && (a.hasConsumerStoppedPropagationRef.current = j.isPropagationStopped(), d(j.key)), !(v && j.key === " ") && JE.includes(j.key) && (x(), j.preventDefault());
        })
      }
    ) });
  }, "SelectTrigger")
), aR = "SelectPortal", [cR, uR] = eo(aR, {
  forceMount: void 0
}), dR = /* @__PURE__ */ fe((e) => {
  const { __scopeSelect: t, forceMount: n, ...r } = e;
  return /* @__PURE__ */ i.jsx(cR, { scope: e.__scopeSelect, forceMount: n, children: /* @__PURE__ */ i.jsx(Pp, { asChild: !0, ...r }) });
}, "SelectPortal"), Xr = "SelectContent", fR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const r = uR(Xr, t.__scopeSelect), { forceMount: o = r.forceMount, ...s } = t, l = to(Xr, t.__scopeSelect), [a, c] = h.useState();
    return Be(() => {
      c(new DocumentFragment());
    }, []), /* @__PURE__ */ i.jsx(ni, { present: o || l.open, children: ({ present: u }) => u ? /* @__PURE__ */ i.jsx(mR, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(pR, { ...s, fragment: a }) });
  }, "SelectContent")
), pR = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const { __scopeSelect: r, children: o, fragment: s } = t;
  return s ? Mt.createPortal(
    /* @__PURE__ */ i.jsx(zw, { scope: r, children: /* @__PURE__ */ i.jsx(rc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx("div", { ref: n, children: o }) }) }),
    s
  ) : null;
}, "SelectContentFragment")), Ht = 10, [zw, oc] = eo(Xr), hR = /* @__PURE__ */ _n("SelectContent.RemoveScroll"), mR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r } = t, {
      position: o = Jm.ItemAligned,
      onCloseAutoFocus: s,
      onEscapeKeyDown: l,
      onPointerDownOutside: a,
      //
      // PopperContent props
      side: c,
      sideOffset: u,
      align: p,
      alignOffset: f,
      arrowPadding: m,
      collisionBoundary: d,
      collisionPadding: g,
      collisionStrategy: x,
      sticky: j,
      hideWhenDetached: v,
      avoidCollisions: y,
      //
      ...w
    } = t, b = to(Xr, r), [C, E] = h.useState(null), [k, S] = h.useState(null), M = Se(n, E), [N, T] = h.useState(null), [z, P] = h.useState(
      null
    ), R = Ap(r), [_, L] = h.useState(!1), O = h.useRef(!1), D = h.useRef(!1), A = h.useRef(!1), I = Ja();
    h.useEffect(() => {
      if (C) {
        const Y = C.ownerDocument, ae = [...I.elements].filter(
          (ne) => ne.ownerDocument === Y
        ), ce = Ps(
          /* @__PURE__ */ new Set([C, ...ae]),
          Y.body
        ), re = I.subscribe((ne) => {
          if (ne.ownerDocument === Y)
            return ce.keep(ne);
        });
        return () => {
          re(), ce();
        };
      }
    }, [C, I]), Es();
    const $ = h.useCallback(
      (Y) => {
        const [ae, ...ce] = R().map((he) => he.ref.current), [re] = ce.slice(-1), ne = document.activeElement;
        for (const he of Y)
          if (he === ne || (he == null || he.scrollIntoView({ block: "nearest" }), he === ae && k && (k.scrollTop = 0), he === re && k && (k.scrollTop = k.scrollHeight), he == null || he.focus(), document.activeElement !== ne)) return;
      },
      [R, k]
    ), F = h.useCallback(
      () => $([N, C]),
      [$, N, C]
    );
    h.useEffect(() => {
      _ && F();
    }, [_, F]);
    const { onOpenChange: V, triggerPointerDownPosRef: K } = b;
    h.useEffect(() => {
      if (C) {
        let Y = { x: 0, y: 0 };
        const ae = /* @__PURE__ */ fe((re) => {
          var ne, he;
          Y = {
            x: Math.abs(Math.round(re.pageX) - (((ne = K.current) == null ? void 0 : ne.x) ?? 0)),
            y: Math.abs(Math.round(re.pageY) - (((he = K.current) == null ? void 0 : he.y) ?? 0))
          };
        }, "handlePointerMove"), ce = /* @__PURE__ */ fe((re) => {
          Y.x <= 10 && Y.y <= 10 ? re.preventDefault() : re.composedPath().includes(C) || V(!1), document.removeEventListener("pointermove", ae), K.current = null;
        }, "handlePointerUp");
        return K.current !== null && (document.addEventListener("pointermove", ae), document.addEventListener("pointerup", ce, { capture: !0, once: !0 })), () => {
          document.removeEventListener("pointermove", ae), document.removeEventListener("pointerup", ce, { capture: !0 });
        };
      }
    }, [C, V, K]), h.useEffect(() => {
      const Y = /* @__PURE__ */ fe(() => V(!1), "close");
      return window.addEventListener("blur", Y), window.addEventListener("resize", Y), () => {
        window.removeEventListener("blur", Y), window.removeEventListener("resize", Y);
      };
    }, [V]);
    const [W, G] = Lp((Y) => {
      const ae = R().filter((ne) => !ne.disabled), ce = ae.find((ne) => ne.ref.current === document.activeElement), re = zp(ae, Y, ce);
      re && setTimeout(() => {
        var ne;
        return (ne = re.ref.current) == null ? void 0 : ne.focus();
      });
    }), q = h.useCallback(
      (Y, ae, ce) => {
        const re = !D.current;
        re && (D.current = !0);
        const ne = !O.current && !ce;
        b.value !== void 0 && b.value === ae || ne ? (T(Y), ne && (O.current = !0)) : re && T(Y);
      },
      [b.value]
    ), le = h.useCallback(() => C == null ? void 0 : C.focus(), [C]), oe = h.useCallback(
      (Y, ae, ce) => {
        if (!Y) return;
        const re = !A.current;
        re && (A.current = !0);
        const ne = !O.current && !ce;
        (b.value !== void 0 && b.value === ae || ne || re) && P(Y);
      },
      [b.value]
    ), me = o === Jm.Popper ? eg : gR, On = me === eg ? {
      side: c,
      sideOffset: u,
      align: p,
      alignOffset: f,
      arrowPadding: m,
      collisionBoundary: d,
      collisionPadding: g,
      collisionStrategy: x,
      sticky: j,
      hideWhenDetached: v,
      avoidCollisions: y
    } : {};
    return /* @__PURE__ */ i.jsx(
      zw,
      {
        scope: r,
        content: C,
        viewport: k,
        onViewportChange: S,
        itemRefCallback: q,
        selectedItem: N,
        onItemLeave: le,
        itemTextRefCallback: oe,
        focusSelectedItem: F,
        selectedItemText: z,
        position: o,
        isPositioned: _,
        searchRef: W,
        children: /* @__PURE__ */ i.jsx(Za, { registry: I, children: /* @__PURE__ */ i.jsx(nc, { as: hR, allowPinchZoom: !0, children: /* @__PURE__ */ i.jsx(
          vp,
          {
            asChild: !0,
            trapped: b.open,
            onMountAutoFocus: (Y) => {
              Y.preventDefault();
            },
            onUnmountAutoFocus: ye(s, (Y) => {
              var ae;
              (ae = b.trigger) == null || ae.focus({ preventScroll: !0 }), Y.preventDefault();
            }),
            children: /* @__PURE__ */ i.jsx(
              hp,
              {
                asChild: !0,
                disableOutsidePointerEvents: !0,
                onEscapeKeyDown: l,
                onPointerDownOutside: a,
                onFocusOutside: (Y) => Y.preventDefault(),
                onDismiss: () => b.onOpenChange(!1),
                children: /* @__PURE__ */ i.jsx(
                  me,
                  {
                    role: "listbox",
                    id: b.contentId,
                    "data-state": b.open ? "open" : "closed",
                    dir: b.dir,
                    onContextMenu: (Y) => Y.preventDefault(),
                    ...w,
                    ...On,
                    onPlaced: () => L(!0),
                    ref: M,
                    style: {
                      // flex layout so we can place the scroll buttons properly
                      display: "flex",
                      flexDirection: "column",
                      // reset the outline by default as the content MAY get focused
                      outline: "none",
                      ...w.style
                    },
                    onKeyDown: ye(w.onKeyDown, (Y) => {
                      const ae = Y.ctrlKey || Y.altKey || Y.metaKey;
                      if (Y.key === "Tab" && Y.preventDefault(), !ae && Y.key.length === 1 && G(Y.key), ["ArrowUp", "ArrowDown", "Home", "End"].includes(Y.key)) {
                        let re = R().filter((ne) => !ne.disabled).map((ne) => ne.ref.current);
                        if (["ArrowUp", "End"].includes(Y.key) && (re = re.slice().reverse()), ["ArrowUp", "ArrowDown"].includes(Y.key)) {
                          const ne = Y.target, he = re.indexOf(ne);
                          re = re.slice(he + 1);
                        }
                        setTimeout(() => $(re)), Y.preventDefault();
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
), gR = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const { __scopeSelect: r, onPlaced: o, ...s } = t, l = to(Xr, r), a = oc(Xr, r), [c, u] = h.useState(null), [p, f] = h.useState(null), m = Se(n, f), d = Ap(r), g = h.useRef(!1), x = h.useRef(!0), { viewport: j, selectedItem: v, selectedItemText: y, focusSelectedItem: w } = a, b = h.useCallback(() => {
    if (l.trigger && l.valueNode && c && p && j && v && y) {
      const S = l.trigger.getBoundingClientRect(), M = p.getBoundingClientRect(), N = l.valueNode.getBoundingClientRect(), T = y.getBoundingClientRect();
      if (l.dir !== ZE.RTL) {
        const Y = T.left - M.left, ae = N.left - Y, ce = S.left - ae, re = S.width + ce, ne = Math.max(re, M.width), he = window.innerWidth - Ht, yn = Bd(ae, [
          Ht,
          // Prevents the content from going off the starting edge of the
          // viewport. It may still go off the ending edge, but this can be
          // controlled by the user since they may want to manage overflow in a
          // specific way.
          // https://github.com/radix-ui/primitives/issues/2049
          Math.max(Ht, he - ne)
        ]);
        c.style.minWidth = re + "px", c.style.left = yn + "px";
      } else {
        const Y = M.right - T.right, ae = window.innerWidth - N.right - Y, ce = window.innerWidth - S.right - ae, re = S.width + ce, ne = Math.max(re, M.width), he = window.innerWidth - Ht, yn = Bd(ae, [
          Ht,
          Math.max(Ht, he - ne)
        ]);
        c.style.minWidth = re + "px", c.style.right = yn + "px";
      }
      const z = d(), P = window.innerHeight - Ht * 2, R = j.scrollHeight, _ = window.getComputedStyle(p), L = parseInt(_.borderTopWidth, 10), O = parseInt(_.paddingTop, 10), D = parseInt(_.borderBottomWidth, 10), A = parseInt(_.paddingBottom, 10), I = L + O + R + A + D, $ = Math.min(v.offsetHeight * 5, I), F = window.getComputedStyle(j), V = parseInt(F.paddingTop, 10), K = parseInt(F.paddingBottom, 10), W = S.top + S.height / 2 - Ht, G = P - W, q = v.offsetHeight / 2, le = v.offsetTop + q, oe = L + O + le, me = I - oe;
      if (oe <= W) {
        const Y = z.length > 0 && v === z[z.length - 1].ref.current;
        c.style.bottom = "0px";
        const ae = p.clientHeight - j.offsetTop - j.offsetHeight, ce = Math.max(
          G,
          q + // viewport might have padding bottom, include it to avoid a scrollable viewport
          (Y ? K : 0) + ae + D
        ), re = oe + ce;
        c.style.height = re + "px";
      } else {
        const Y = z.length > 0 && v === z[0].ref.current;
        c.style.top = "0px";
        const ce = Math.max(
          W,
          L + j.offsetTop + // viewport might have padding top, include it to avoid a scrollable viewport
          (Y ? V : 0) + q
        ) + me;
        c.style.height = ce + "px", j.scrollTop = oe - W + j.offsetTop;
      }
      c.style.margin = `${Ht}px 0`, c.style.minHeight = $ + "px", c.style.maxHeight = P + "px", o == null || o(), requestAnimationFrame(() => g.current = !0);
    }
  }, [
    d,
    l.trigger,
    l.valueNode,
    c,
    p,
    j,
    v,
    y,
    l.dir,
    o
  ]);
  Be(() => b(), [b]);
  const [C, E] = h.useState();
  Be(() => {
    p && E(window.getComputedStyle(p).zIndex);
  }, [p]);
  const k = h.useCallback(
    (S) => {
      S && x.current === !0 && (b(), w == null || w(), x.current = !1);
    },
    [b, w]
  );
  return /* @__PURE__ */ i.jsx(
    vR,
    {
      scope: r,
      contentWrapper: c,
      shouldExpandOnScrollRef: g,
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
}, "SelectItemAlignedPosition")), eg = /* @__PURE__ */ h.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const {
    __scopeSelect: r,
    align: o = "start",
    collisionPadding: s = Ht,
    ...l
  } = t, a = Op(r);
  return /* @__PURE__ */ i.jsx(
    cw,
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
}, "SelectPopperPosition")), [vR, yR] = eo(Xr, {}), tg = "SelectViewport", xR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, nonce: o, ...s } = t, l = oc(tg, r), a = yR(tg, r), c = Se(n, l.onViewportChange), u = h.useRef(0);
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
      /* @__PURE__ */ i.jsx(rc.Slot, { scope: r, children: /* @__PURE__ */ i.jsx(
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
          onScroll: ye(s.onScroll, (p) => {
            const f = p.currentTarget, { contentWrapper: m, shouldExpandOnScrollRef: d } = a;
            if (d != null && d.current && m) {
              const g = Math.abs(u.current - f.scrollTop);
              if (g > 0) {
                const x = window.innerHeight - Ht * 2, j = parseFloat(m.style.minHeight), v = parseFloat(m.style.height), y = Math.max(j, v);
                if (y < x) {
                  const w = y + g, b = Math.min(x, w), C = w - b;
                  m.style.height = b + "px", m.style.bottom === "0px" && (f.scrollTop = C > 0 ? C : 0, m.style.justifyContent = "flex-end");
                }
              }
            }
            u.current = f.scrollTop;
          })
        }
      ) })
    ] });
  }, "SelectViewport")
), wR = "SelectGroup", [SR, jR] = eo(wR), bR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = ht();
    return /* @__PURE__ */ i.jsx(SR, { scope: r, id: s, children: /* @__PURE__ */ i.jsx(xe.div, { role: "group", "aria-labelledby": s, ...o, ref: n }) });
  }, "SelectGroup")
), CR = "SelectLabel", kR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t, s = jR(CR, r);
    return /* @__PURE__ */ i.jsx(xe.div, { id: s.id, ...o, ref: n });
  }, "SelectLabel")
), Wd = "SelectItem", [ER, $w] = eo(Wd), RR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const {
      __scopeSelect: r,
      value: o,
      disabled: s = !1,
      textValue: l,
      ...a
    } = t, c = to(Wd, r), u = s || c.disabled === !0, p = oc(Wd, r), f = c.value === o, [m, d] = h.useState(l ?? ""), [g, x] = h.useState(!1), j = hn(
      (C) => {
        var E;
        return (E = p.itemRefCallback) == null ? void 0 : E.call(p, C, o, u);
      }
    ), v = Se(n, j), y = ht(), w = h.useRef("touch");
    function b(C) {
      c.hasConsumerStoppedPropagationRef.current = C.isPropagationStopped(), c.onUserSelect(o), c.onOpenChange(!1);
    }
    return fe(b, "handleSelect"), /* @__PURE__ */ i.jsx(
      ER,
      {
        scope: r,
        value: o,
        disabled: u,
        textId: y,
        isSelected: f,
        onItemTextChange: h.useCallback((C) => {
          d((E) => E || ((C == null ? void 0 : C.textContent) ?? "").trim());
        }, []),
        children: /* @__PURE__ */ i.jsx(
          rc.ItemSlot,
          {
            scope: r,
            value: o,
            disabled: u,
            textValue: m,
            children: /* @__PURE__ */ i.jsx(
              xe.div,
              {
                role: "option",
                "aria-labelledby": y,
                "data-highlighted": g ? "" : void 0,
                "aria-selected": f && g,
                "data-state": f ? "checked" : "unchecked",
                "aria-disabled": u || void 0,
                "data-disabled": u ? "" : void 0,
                tabIndex: u ? void 0 : -1,
                ...a,
                ref: v,
                onFocus: ye(a.onFocus, () => x(!0)),
                onBlur: ye(a.onBlur, () => x(!1)),
                onClick: ye(a.onClick, (C) => {
                  u || w.current !== "mouse" && b(C);
                }),
                onPointerUp: ye(a.onPointerUp, (C) => {
                  u || w.current === "mouse" && b(C);
                }),
                onPointerDown: ye(a.onPointerDown, (C) => {
                  w.current = C.pointerType;
                }),
                onPointerMove: ye(a.onPointerMove, (C) => {
                  var E;
                  w.current = C.pointerType, u ? (E = p.onItemLeave) == null || E.call(p) : w.current === "mouse" && C.currentTarget.focus({ preventScroll: !0 });
                }),
                onPointerLeave: ye(a.onPointerLeave, (C) => {
                  var E;
                  C.currentTarget === document.activeElement && ((E = p.onItemLeave) == null || E.call(p));
                }),
                onKeyDown: ye(a.onKeyDown, (C) => {
                  var k;
                  u || C.target !== C.currentTarget || ((k = p.searchRef) == null ? void 0 : k.current) !== "" && C.key === " " || (eR.includes(C.key) && b(C), C.key === " " && C.preventDefault());
                })
              }
            )
          }
        )
      }
    );
  }, "SelectItem")
), al = "SelectItemText", NR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, className: o, style: s, ...l } = t, a = to(al, r), c = oc(al, r), u = $w(al, r), p = oR(al, r), [f, m] = h.useState(null), d = hn(
      (w) => {
        var b;
        return (b = c.itemTextRefCallback) == null ? void 0 : b.call(c, w, u.value, u.disabled);
      }
    ), g = Se(
      n,
      m,
      u.onItemTextChange,
      d
    ), x = f == null ? void 0 : f.textContent, j = h.useMemo(
      () => /* @__PURE__ */ i.jsx("option", { value: u.value, disabled: u.disabled, children: x }, u.value),
      [u.disabled, u.value, x]
    ), { onNativeOptionAdd: v, onNativeOptionRemove: y } = p;
    return Be(() => (v(j), () => y(j)), [v, y, j]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(xe.span, { id: u.textId, ...l, ref: g }),
      u.isSelected && a.valueNode && !a.valueNodeHasChildren && !ic(a.value) ? Mt.createPortal(l.children, a.valueNode) : null
    ] });
  }, "SelectItemText")
), PR = "SelectItemIndicator", _R = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t;
    return $w(PR, r).isSelected ? /* @__PURE__ */ i.jsx(xe.span, { "aria-hidden": !0, ...o, ref: n }) : null;
  }, "SelectItemIndicator")
), IR = "SelectBubbleInput", DR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function({ __scopeSelect: t, ...n }, r) {
    const o = to(IR, t), { value: s, onValueChange: l, required: a, disabled: c, name: u, autoComplete: p, form: f, userSelection: m } = o, { nativeOptions: d, nativeSelectKey: g } = o, x = h.useRef(null), j = Se(r, x), v = s ?? "", y = h.useRef(v), w = h.useRef(m), b = h.useRef(!1), C = Array.from(d).some(
      (E) => (E.props.value ?? "") === ""
    );
    return h.useEffect(() => {
      const E = x.current;
      if (!E) return;
      const k = window.HTMLSelectElement.prototype, M = Object.getOwnPropertyDescriptor(
        k,
        "value"
      ).set, N = m !== null && m !== w.current;
      w.current = m;
      const T = y.current !== v;
      y.current = v;
      const z = N && T;
      if (N && !T && m.value !== v && !m.hasConsumerStoppedPropagation && M) {
        b.current = !0;
        try {
          M.call(E, m.value), E.dispatchEvent(new Event("change", { bubbles: !0 }));
        } finally {
          b.current = !1, M.call(E, v);
        }
        return;
      }
      const P = z && !m.hasConsumerStoppedPropagation;
      if (T && M) {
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
        autoComplete: p,
        disabled: c,
        form: f,
        onChange: (E) => {
          b.current || l(E.target.value);
        },
        ...n,
        style: { ...lE, ...n.style },
        ref: j,
        defaultValue: v,
        children: [
          ic(s) && !C ? /* @__PURE__ */ i.jsx("option", { value: "" }) : null,
          Array.from(d)
        ]
      },
      g
    );
  }, "SelectBubbleInput")
);
function Vw(e) {
  return typeof e == "function";
}
fe(Vw, "isFunction");
function ic(e) {
  return e === "" || e === void 0;
}
fe(ic, "shouldShowPlaceholder");
function Lp(e) {
  const t = hn(e), n = h.useRef(""), r = h.useRef(0), o = h.useCallback(
    (l) => {
      const a = n.current + l;
      t(a);
      function c(u) {
        n.current = u, window.clearTimeout(r.current), u !== "" && (r.current = window.setTimeout(() => c(""), 1e3));
      }
      fe(c, "updateSearch"), c(a);
    },
    [t]
  ), s = h.useCallback(() => {
    n.current = "", window.clearTimeout(r.current);
  }, []);
  return h.useEffect(() => () => window.clearTimeout(r.current), []), [n, o, s];
}
fe(Lp, "useTypeaheadSearch");
function zp(e, t, n) {
  const o = t.length > 1 && Array.from(t).every((u) => u === t[0]) ? t[0] : t, s = n ? e.indexOf(n) : -1;
  let l = Bw(e, Math.max(s, 0));
  o.length === 1 && (l = l.filter((u) => u !== n));
  const c = l.find(
    (u) => u.textValue.toLowerCase().startsWith(o.toLowerCase())
  );
  return c !== n ? c : void 0;
}
fe(zp, "findNextItem");
function Bw(e, t) {
  return e.map((n, r) => e[(t + r) % e.length]);
}
fe(Bw, "wrapArray");
var TR = Object.defineProperty, $p = (e, t) => TR(e, "name", { value: t, configurable: !0 }), ru = !1;
function Hw() {
  const [e, t] = h.useState(ru);
  return h.useEffect(() => {
    ru || (ru = !0, t(!0));
  }, []), e;
}
$p(Hw, "useIsHydrated");
var Ww = mn[" useSyncExternalStore ".trim().toString()];
function Uw() {
  return () => {
  };
}
$p(Uw, "subscribe");
function Gw() {
  return Ww(
    Uw,
    () => !0,
    () => !1
  );
}
$p(Gw, "useIsHydratedModern");
var MR = typeof Ww == "function" ? Gw : Hw, FR = Object.defineProperty, hr = (e, t) => FR(e, "name", { value: t, configurable: !0 }), Vp = "Switch", [AR, tT] = /* @__PURE__ */ Sr(Vp), [OR, Bp] = AR(Vp);
function Kw(e) {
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
    value: p = "on",
    // @ts-expect-error
    internal_do_not_use_render: f
  } = e, [m, d] = Xo({
    prop: n,
    defaultProp: o ?? !1,
    onChange: c,
    caller: Vp
  }), [g, x] = h.useState(null), [j, v] = h.useState(null), [y, w] = h.useState(null), b = MR(), C = g ? !!l || !!g.closest("form") : (
    // We set this to true by default so that events bubble to forms without JS (SSR)
    !b
  ), E = {
    checked: m,
    setChecked: d,
    disabled: s,
    control: g,
    setControl: x,
    name: a,
    form: l,
    value: p,
    userClick: y,
    onUserClick: w,
    required: u,
    defaultChecked: o,
    isFormControl: C,
    bubbleInput: j,
    setBubbleInput: v
  };
  return /* @__PURE__ */ i.jsx(OR, { scope: t, ...E, children: Xw(f) ? f(E) : r });
}
hr(Kw, "SwitchProvider");
var LR = "SwitchTrigger", zR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ hr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      form: l,
      value: a,
      disabled: c,
      checked: u,
      required: p,
      setControl: f,
      setChecked: m,
      onUserClick: d,
      isFormControl: g,
      bubbleInput: x
    } = Bp(LR, t), j = Se(o, f), v = h.useRef(u);
    return h.useEffect(() => {
      const y = l ? s == null ? void 0 : s.ownerDocument.getElementById(l) : s == null ? void 0 : s.form;
      if (y instanceof HTMLFormElement) {
        const w = /* @__PURE__ */ hr(() => m(v.current), "reset");
        return y.addEventListener("reset", w), () => y.removeEventListener("reset", w);
      }
    }, [s, l, m]), /* @__PURE__ */ i.jsx(
      xe.button,
      {
        type: "button",
        role: "switch",
        "aria-checked": u,
        "aria-required": p,
        "data-state": Hp(u),
        "data-disabled": c ? "" : void 0,
        disabled: c,
        value: a,
        ...r,
        ref: j,
        onClick: ye(n, (y) => {
          const w = y.isPropagationStopped();
          d({ requestedChecked: !u, hasConsumerStoppedPropagation: w }), m((b) => !b), x && g && (w || y.stopPropagation());
        })
      }
    );
  }, "SwitchTrigger")
), $R = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ hr(function(t, n) {
    const {
      __scopeSwitch: r,
      name: o,
      checked: s,
      defaultChecked: l,
      required: a,
      disabled: c,
      value: u,
      onCheckedChange: p,
      form: f,
      ...m
    } = t;
    return /* @__PURE__ */ i.jsx(
      Kw,
      {
        __scopeSwitch: r,
        checked: s,
        defaultChecked: l,
        disabled: c,
        required: a,
        onCheckedChange: p,
        name: o,
        form: f,
        value: u,
        internal_do_not_use_render: ({ isFormControl: d }) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(
            zR,
            {
              ...m,
              ref: n,
              __scopeSwitch: r
            }
          ),
          d && /* @__PURE__ */ i.jsx(
            WR,
            {
              __scopeSwitch: r
            }
          )
        ] })
      }
    );
  }, "Switch")
), VR = "SwitchThumb", BR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ hr(function(t, n) {
    const { __scopeSwitch: r, ...o } = t, s = Bp(VR, r);
    return /* @__PURE__ */ i.jsx(
      xe.span,
      {
        "data-state": Hp(s.checked),
        "data-disabled": s.disabled ? "" : void 0,
        ...o,
        ref: n
      }
    );
  }, "SwitchThumb")
), HR = "SwitchBubbleInput", WR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ hr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: s,
      userClick: l,
      checked: a,
      defaultChecked: c,
      required: u,
      disabled: p,
      name: f,
      value: m,
      form: d,
      bubbleInput: g,
      setBubbleInput: x
    } = Bp(HR, t), j = Se(o, x), v = Np(s), y = h.useRef(!1), w = h.useRef(a), b = h.useRef(l), C = h.useRef(null);
    h.useEffect(() => {
      const k = g;
      if (!k) return;
      const S = window.HTMLInputElement.prototype, N = Object.getOwnPropertyDescriptor(
        S,
        "checked"
      ).set;
      if (!N)
        return;
      const T = w.current !== a;
      w.current = a;
      const z = l !== null && l !== b.current;
      if (b.current = l, z)
        C.current = T ? null : l, T && N.call(k, a), k.dispatchEvent(
          new Event("click", { bubbles: !l.hasConsumerStoppedPropagation })
        );
      else if (T) {
        const P = C.current;
        C.current = null;
        const R = (P == null ? void 0 : P.requestedChecked) === a;
        y.current = !0, N.call(k, a), k.dispatchEvent(
          new Event("click", {
            bubbles: !(R && P.hasConsumerStoppedPropagation)
          })
        ), y.current = !1;
      }
    }, [g, a, l]);
    const E = h.useRef(a);
    return /* @__PURE__ */ i.jsx(
      xe.input,
      {
        type: "checkbox",
        "aria-hidden": !0,
        defaultChecked: c ?? E.current,
        required: u,
        disabled: p,
        name: f,
        value: m,
        form: d,
        ...r,
        tabIndex: -1,
        ref: j,
        onClick: ye(n, (k) => {
          y.current && k.stopPropagation();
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
function Xw(e) {
  return typeof e == "function";
}
hr(Xw, "isFunction");
function Hp(e) {
  return e ? "checked" : "unchecked";
}
hr(Hp, "getState");
var UR = Object.defineProperty, Fn = (e, t) => UR(e, "name", { value: t, configurable: !0 }), Wp = "Popover", [Yw, nT] = /* @__PURE__ */ Sr(Wp, [
  qa
]), Up = qa(), [GR, ri] = Yw(Wp), KR = /* @__PURE__ */ Fn((e) => {
  const {
    __scopePopover: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !1
  } = e, a = Up(t), c = h.useRef(null), [u, p] = h.useState(!1), [f, m] = h.useState(0), [d, g] = h.useState(0), [x, j] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Wp
  });
  return /* @__PURE__ */ i.jsx(sw, { ...a, children: /* @__PURE__ */ i.jsx(
    GR,
    {
      scope: t,
      contentId: ht(),
      titleId: ht(),
      descriptionId: ht(),
      titlePresent: f > 0,
      descriptionPresent: d > 0,
      setTitleCount: m,
      setDescriptionCount: g,
      triggerRef: c,
      open: x,
      onOpenChange: j,
      onOpenToggle: h.useCallback(() => j((v) => !v), [j]),
      hasCustomAnchor: u,
      onCustomAnchorAdd: h.useCallback(() => p(!0), []),
      onCustomAnchorRemove: h.useCallback(() => p(!1), []),
      modal: l,
      children: n
    }
  ) });
}, "Popover"), XR = "PopoverTrigger", YR = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ Fn(function(t, n) {
    const { __scopePopover: r, ...o } = t, s = ri(XR, r), l = Up(r), a = Se(n, s.triggerRef), c = /* @__PURE__ */ i.jsx(
      xe.button,
      {
        type: "button",
        "aria-haspopup": "dialog",
        "aria-expanded": s.open,
        "aria-controls": s.open ? s.contentId : void 0,
        "data-state": Gp(s.open),
        ...o,
        ref: a,
        onClick: ye(t.onClick, s.onOpenToggle)
      }
    );
    return s.hasCustomAnchor ? c : /* @__PURE__ */ i.jsx(lw, { asChild: !0, ...l, children: c });
  }, "PopoverTrigger")
), qw = "PopoverPortal", [qR, QR] = Yw(qw, {
  forceMount: void 0
}), ZR = /* @__PURE__ */ Fn((e) => {
  const { __scopePopover: t, forceMount: n, children: r, container: o } = e, s = ri(qw, t);
  return /* @__PURE__ */ i.jsx(qR, { scope: t, forceMount: n, children: /* @__PURE__ */ i.jsx(ni, { present: n || s.open, children: /* @__PURE__ */ i.jsx(Pp, { asChild: !0, container: o, children: r }) }) });
}, "PopoverPortal"), hs = "PopoverContent", JR = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = QR(hs, t.__scopePopover), { forceMount: o = r.forceMount, ...s } = t, l = ri(hs, t.__scopePopover);
    return /* @__PURE__ */ i.jsx(ni, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(tN, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(nN, { ...s, ref: n }) });
  }, "PopoverContent")
), eN = /* @__PURE__ */ _n("PopoverContent.RemoveScroll"), tN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = ri(hs, t.__scopePopover), o = h.useRef(null), s = Se(n, o), l = h.useRef(!1);
    Es();
    const { nodes: a, registry: c } = xp(), u = Ja();
    return h.useEffect(() => {
      const p = o.current;
      if (p) {
        const f = p.ownerDocument, m = [...u.elements].filter(
          (x) => x.ownerDocument === f
        ), d = Ps(
          /* @__PURE__ */ new Set([p, ...m]),
          f.body
        ), g = u.subscribe((x) => {
          if (x.ownerDocument === f)
            return d.keep(x);
        });
        return () => {
          g(), d();
        };
      }
    }, [u]), /* @__PURE__ */ i.jsx(Za, { registry: u, children: /* @__PURE__ */ i.jsx(
      nc,
      {
        as: eN,
        allowPinchZoom: !0,
        shards: h.useMemo(
          () => [o, ...a.map((p) => ({ current: p }))],
          [o, a]
        ),
        children: /* @__PURE__ */ i.jsx(
          Qw,
          {
            ...t,
            ref: s,
            branchNodes: a,
            branchRegistry: c,
            trapFocus: r.open,
            disableOutsidePointerEvents: !0,
            onCloseAutoFocus: ye(t.onCloseAutoFocus, (p) => {
              var f;
              p.preventDefault(), l.current || (f = r.triggerRef.current) == null || f.focus();
            }),
            onPointerDownOutside: ye(
              t.onPointerDownOutside,
              (p) => {
                const f = p.detail.originalEvent, m = f.button === 0 && f.ctrlKey === !0, d = f.button === 2 || m;
                l.current = d;
              },
              { checkForDefaultPrevented: !1 }
            ),
            onFocusOutside: ye(
              t.onFocusOutside,
              (p) => p.preventDefault(),
              { checkForDefaultPrevented: !1 }
            )
          }
        )
      }
    ) });
  }, "PopoverContentModal")
), nN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ Fn(function(t, n) {
    const r = ri(hs, t.__scopePopover), o = h.useRef(!1), s = h.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      Qw,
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
          var u, p;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (s.current = !0));
          const a = l.target;
          ((p = r.triggerRef.current) == null ? void 0 : p.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && s.current && l.preventDefault();
        }
      }
    );
  }, "PopoverContentNonModal")
), Qw = /* @__PURE__ */ h.forwardRef(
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
      onFocusOutside: p,
      onInteractOutside: f,
      "aria-describedby": m,
      branchNodes: d,
      branchRegistry: g,
      ...x
    } = t, j = ri(hs, r), v = Up(r), [y, w] = h.useState(null), b = Se(n, w);
    return Ax(y), /* @__PURE__ */ i.jsx(yp, { registry: g, children: /* @__PURE__ */ i.jsx(
      vp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: d,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          hp,
          {
            asChild: !0,
            disableOutsidePointerEvents: a,
            onInteractOutside: f,
            onEscapeKeyDown: c,
            onPointerDownOutside: u,
            onFocusOutside: p,
            onDismiss: () => j.onOpenChange(!1),
            deferPointerDownOutside: !0,
            children: /* @__PURE__ */ i.jsx(
              cw,
              {
                "data-state": Gp(j.open),
                role: "dialog",
                id: j.contentId,
                "aria-labelledby": j.titlePresent ? j.titleId : void 0,
                "aria-describedby": j.descriptionPresent ? Zw(m, j.descriptionId) : m,
                ...v,
                ...x,
                ref: b,
                style: {
                  ...x.style,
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
function Gp(e) {
  return e ? "open" : "closed";
}
Fn(Gp, "getState");
function Zw(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
Fn(Zw, "concatAriaDescribedby");
var ng = 1, rN = 0.9, oN = 0.8, iN = 0.17, ou = 0.1, iu = 0.999, sN = 0.9999, lN = 0.99, aN = /[\\\/_+.#"@\[\(\{&]/, cN = /[\\\/_+.#"@\[\(\{&]/g, uN = /[\s-]/, Jw = /[\s-]/g;
function Ud(e, t, n, r, o, s, l) {
  if (s === t.length) return o === e.length ? ng : lN;
  var a = `${o},${s}`;
  if (l[a] !== void 0) return l[a];
  for (var c = r.charAt(s), u = n.indexOf(c, o), p = 0, f, m, d, g; u >= 0; ) f = Ud(e, t, n, r, u + 1, s + 1, l), f > p && (u === o ? f *= ng : aN.test(e.charAt(u - 1)) ? (f *= oN, d = e.slice(o, u - 1).match(cN), d && o > 0 && (f *= Math.pow(iu, d.length))) : uN.test(e.charAt(u - 1)) ? (f *= rN, g = e.slice(o, u - 1).match(Jw), g && o > 0 && (f *= Math.pow(iu, g.length))) : (f *= iN, o > 0 && (f *= Math.pow(iu, u - o))), e.charAt(u) !== t.charAt(s) && (f *= sN)), (f < ou && n.charAt(u - 1) === r.charAt(s + 1) || r.charAt(s + 1) === r.charAt(s) && n.charAt(u - 1) !== r.charAt(s)) && (m = Ud(e, t, n, r, u + 1, s + 2, l), m * ou > f && (f = m * ou)), f > p && (p = f), u = n.indexOf(c, u + 1);
  return l[a] = p, p;
}
function rg(e) {
  return e.toLowerCase().replace(Jw, " ");
}
function dN(e, t, n) {
  return e = n && n.length > 0 ? `${e + " " + n.join(" ")}` : e, Ud(e, t, rg(e), rg(t), 0, 0, {});
}
var fN = Object.defineProperty, tn = (e, t) => fN(e, "name", { value: t, configurable: !0 }), Kp = "Dialog", [eS, rT] = /* @__PURE__ */ Sr(Kp), [pN, no] = eS(Kp), hN = /* @__PURE__ */ tn((e) => {
  const {
    __scopeDialog: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: s,
    modal: l = !0
  } = e, a = h.useRef(null), c = h.useRef(null), { nodes: u, registry: p } = xp(), [f, m] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: s,
    caller: Kp
  }), d = ht(), g = ht(), [x, j] = h.useState(d), [v, y] = h.useState(g), [w, b] = h.useState(() => /* @__PURE__ */ new Set()), [C, E] = h.useState(0);
  return /* @__PURE__ */ i.jsx(
    pN,
    {
      scope: t,
      triggerRef: a,
      contentRef: c,
      contentId: v || g,
      setContentId: y,
      titleId: x || d,
      setTitleId: j,
      descriptionIds: w,
      setDescriptionIds: b,
      titlePresent: C > 0,
      descriptionPresent: w.size > 0,
      setTitleCount: E,
      open: f,
      onOpenChange: m,
      onOpenToggle: h.useCallback(() => m((k) => !k), [m]),
      modal: l,
      branchNodes: u,
      branchRegistry: p,
      children: n
    }
  );
}, "Dialog"), tS = "DialogPortal", [mN, nS] = eS(tS, {
  forceMount: void 0
}), gN = /* @__PURE__ */ tn((e) => {
  const { __scopeDialog: t, forceMount: n, children: r, container: o } = e, s = no(tS, t);
  return /* @__PURE__ */ i.jsx(mN, { scope: t, forceMount: n, children: h.Children.map(r, (l) => /* @__PURE__ */ i.jsx(ni, { present: n || s.open, children: /* @__PURE__ */ i.jsx(Pp, { asChild: !0, container: o, children: l }) })) });
}, "DialogPortal"), Gd = "DialogOverlay", vN = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ tn(function(t, n) {
    const r = nS(Gd, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = no(Gd, t.__scopeDialog);
    return l.modal ? /* @__PURE__ */ i.jsx(ni, { present: o || l.open, children: /* @__PURE__ */ i.jsx(xN, { ...s, ref: n }) }) : null;
  }, "DialogOverlay")
), yN = /* @__PURE__ */ _n("DialogOverlay.RemoveScroll"), xN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const { __scopeDialog: r, ...o } = t, s = no(Gd, r), l = Dx(), a = Se(n, l);
    return (
      // Make sure `Content` is scrollable even when it doesn't live inside
      // `RemoveScroll` (eg. when `Overlay` and `Content` are siblings). Nested
      // layers are registered as branches and added as shards so they remain
      // scrollable too. See https://github.com/radix-ui/primitives/issues/3423
      /* @__PURE__ */ i.jsx(
        nc,
        {
          as: yN,
          allowPinchZoom: !0,
          shards: h.useMemo(
            () => [s.contentRef, ...s.branchNodes.map((c) => ({ current: c }))],
            [s.contentRef, s.branchNodes]
          ),
          children: /* @__PURE__ */ i.jsx(
            xe.div,
            {
              "data-state": Xp(s.open),
              ...o,
              ref: a,
              style: { pointerEvents: "auto", ...o.style }
            }
          )
        }
      )
    );
  }, "DialogOverlayImpl")
), ms = "DialogContent", wN = /* @__PURE__ */ h.forwardRef(
  /* @__PURE__ */ tn(function(t, n) {
    const r = nS(ms, t.__scopeDialog), { forceMount: o = r.forceMount, ...s } = t, l = no(ms, t.__scopeDialog);
    return /* @__PURE__ */ i.jsx(ni, { present: o || l.open, children: l.modal ? /* @__PURE__ */ i.jsx(SN, { ...s, ref: n }) : /* @__PURE__ */ i.jsx(jN, { ...s, ref: n }) });
  }, "DialogContent")
), SN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const r = no(ms, t.__scopeDialog), o = h.useRef(null), s = Se(n, r.contentRef, o), l = Ja();
    return h.useEffect(() => {
      const a = o.current;
      if (a) {
        const c = a.ownerDocument, u = [...l.elements].filter(
          (m) => m.ownerDocument === c
        ), p = Ps(
          /* @__PURE__ */ new Set([a, ...u]),
          c.body
        ), f = l.subscribe((m) => {
          if (m.ownerDocument === c)
            return p.keep(m);
        });
        return () => {
          f(), p();
        };
      }
    }, [l]), /* @__PURE__ */ i.jsx(Za, { registry: l, children: /* @__PURE__ */ i.jsx(
      rS,
      {
        ...t,
        ref: s,
        trapFocus: r.open,
        disableOutsidePointerEvents: r.open,
        onCloseAutoFocus: ye(t.onCloseAutoFocus, (a) => {
          var c;
          a.preventDefault(), (c = r.triggerRef.current) == null || c.focus();
        }),
        onPointerDownOutside: ye(t.onPointerDownOutside, (a) => {
          const c = a.detail.originalEvent, u = c.button === 0 && c.ctrlKey === !0;
          (c.button === 2 || u) && a.preventDefault();
        }),
        onFocusOutside: ye(
          t.onFocusOutside,
          (a) => a.preventDefault()
        )
      }
    ) });
  }, "DialogContentModal")
), jN = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const r = no(ms, t.__scopeDialog), o = h.useRef(!1), s = h.useRef(!1);
    return /* @__PURE__ */ i.jsx(
      rS,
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
          var u, p;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (s.current = !0));
          const a = l.target;
          ((p = r.triggerRef.current) == null ? void 0 : p.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && s.current && l.preventDefault();
        }
      }
    );
  }, "DialogContentNonModal")
), rS = /* @__PURE__ */ h.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const {
      __scopeDialog: r,
      trapFocus: o,
      onOpenAutoFocus: s,
      onCloseAutoFocus: l,
      "aria-describedby": a,
      children: c,
      id: u,
      ...p
    } = t, f = no(ms, r);
    Es();
    const { setContentId: m } = f;
    return Be(() => (m(iS(u) || void 0), () => m(void 0)), [u, m]), /* @__PURE__ */ i.jsx(yp, { registry: f.branchRegistry, children: /* @__PURE__ */ i.jsx(
      vp,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: f.branchNodes,
        onMountAutoFocus: s,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ i.jsx(
          hp,
          {
            role: "dialog",
            id: f.contentId,
            "aria-labelledby": f.titlePresent ? f.titleId : void 0,
            "aria-describedby": f.descriptionPresent ? oS(a, ...f.descriptionIds) : a,
            "data-state": Xp(f.open),
            ...p,
            ref: n,
            deferPointerDownOutside: !0,
            onDismiss: () => f.onOpenChange(!1),
            children: c
          }
        )
      }
    ) });
  }, "DialogContentImpl")
);
function oS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of n.trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
tn(oS, "concatAriaDescribedby");
function Xp(e) {
  return e ? "open" : "closed";
}
tn(Xp, "getState");
function iS(e) {
  return typeof e == "number" ? String(e) : e;
}
tn(iS, "toValidId");
var xi = '[cmdk-group=""]', su = '[cmdk-group-items=""]', bN = '[cmdk-group-heading=""]', sS = '[cmdk-item=""]', og = `${sS}:not([aria-disabled="true"])`, Kd = "cmdk-item-select", go = "data-value", CN = (e, t, n) => dN(e, t, n), lS = h.createContext(void 0), _s = () => h.useContext(lS), aS = h.createContext(void 0), Yp = () => h.useContext(aS), cS = h.createContext(void 0), uS = h.forwardRef((e, t) => {
  let n = vo(() => {
    var F, V;
    return { search: "", value: (V = (F = e.value) != null ? F : e.defaultValue) != null ? V : "", selectedItemId: void 0, filtered: { count: 0, items: /* @__PURE__ */ new Map(), groups: /* @__PURE__ */ new Set() } };
  }), r = vo(() => /* @__PURE__ */ new Set()), o = vo(() => /* @__PURE__ */ new Map()), s = vo(() => /* @__PURE__ */ new Map()), l = vo(() => /* @__PURE__ */ new Set()), a = dS(e), { label: c, children: u, value: p, onValueChange: f, filter: m, shouldFilter: d, loop: g, disablePointerSelection: x = !1, vimBindings: j = !0, ...v } = e, y = ht(), w = ht(), b = ht(), C = h.useRef(null), E = FN();
  Yr(() => {
    if (p !== void 0) {
      let F = p.trim();
      n.current.value = F, k.emit();
    }
  }, [p]), Yr(() => {
    E(6, P);
  }, []);
  let k = h.useMemo(() => ({ subscribe: (F) => (l.current.add(F), () => l.current.delete(F)), snapshot: () => n.current, setState: (F, V, K) => {
    var W, G, q, le;
    if (!Object.is(n.current[F], V)) {
      if (n.current[F] = V, F === "search") z(), N(), E(1, T);
      else if (F === "value") {
        if (document.activeElement.hasAttribute("cmdk-input") || document.activeElement.hasAttribute("cmdk-root")) {
          let oe = document.getElementById(b);
          oe ? oe.focus() : (W = document.getElementById(y)) == null || W.focus();
        }
        if (E(7, () => {
          var oe;
          n.current.selectedItemId = (oe = R()) == null ? void 0 : oe.id, k.emit();
        }), K || E(5, P), ((G = a.current) == null ? void 0 : G.value) !== void 0) {
          let oe = V ?? "";
          (le = (q = a.current).onValueChange) == null || le.call(q, oe);
          return;
        }
      }
      k.emit();
    }
  }, emit: () => {
    l.current.forEach((F) => F());
  } }), []), S = h.useMemo(() => ({ value: (F, V, K) => {
    var W;
    V !== ((W = s.current.get(F)) == null ? void 0 : W.value) && (s.current.set(F, { value: V, keywords: K }), n.current.filtered.items.set(F, M(V, K)), E(2, () => {
      N(), k.emit();
    }));
  }, item: (F, V) => (r.current.add(F), V && (o.current.has(V) ? o.current.get(V).add(F) : o.current.set(V, /* @__PURE__ */ new Set([F]))), E(3, () => {
    z(), N(), n.current.value || T(), k.emit();
  }), () => {
    s.current.delete(F), r.current.delete(F), n.current.filtered.items.delete(F);
    let K = R();
    E(4, () => {
      z(), (K == null ? void 0 : K.getAttribute("id")) === F && T(), k.emit();
    });
  }), group: (F) => (o.current.has(F) || o.current.set(F, /* @__PURE__ */ new Set()), () => {
    s.current.delete(F), o.current.delete(F);
  }), filter: () => a.current.shouldFilter, label: c || e["aria-label"], getDisablePointerSelection: () => a.current.disablePointerSelection, listId: y, inputId: b, labelId: w, listInnerRef: C }), []);
  function M(F, V) {
    var K, W;
    let G = (W = (K = a.current) == null ? void 0 : K.filter) != null ? W : CN;
    return F ? G(F, n.current.search, V) : 0;
  }
  function N() {
    if (!n.current.search || a.current.shouldFilter === !1) return;
    let F = n.current.filtered.items, V = [];
    n.current.filtered.groups.forEach((W) => {
      let G = o.current.get(W), q = 0;
      G.forEach((le) => {
        let oe = F.get(le);
        q = Math.max(oe, q);
      }), V.push([W, q]);
    });
    let K = C.current;
    _().sort((W, G) => {
      var q, le;
      let oe = W.getAttribute("id"), me = G.getAttribute("id");
      return ((q = F.get(me)) != null ? q : 0) - ((le = F.get(oe)) != null ? le : 0);
    }).forEach((W) => {
      let G = W.closest(su);
      G ? G.appendChild(W.parentElement === G ? W : W.closest(`${su} > *`)) : K.appendChild(W.parentElement === K ? W : W.closest(`${su} > *`));
    }), V.sort((W, G) => G[1] - W[1]).forEach((W) => {
      var G;
      let q = (G = C.current) == null ? void 0 : G.querySelector(`${xi}[${go}="${encodeURIComponent(W[0])}"]`);
      q == null || q.parentElement.appendChild(q);
    });
  }
  function T() {
    let F = _().find((K) => K.getAttribute("aria-disabled") !== "true"), V = F == null ? void 0 : F.getAttribute(go);
    k.setState("value", V || void 0);
  }
  function z() {
    var F, V, K, W;
    if (!n.current.search || a.current.shouldFilter === !1) {
      n.current.filtered.count = r.current.size;
      return;
    }
    n.current.filtered.groups = /* @__PURE__ */ new Set();
    let G = 0;
    for (let q of r.current) {
      let le = (V = (F = s.current.get(q)) == null ? void 0 : F.value) != null ? V : "", oe = (W = (K = s.current.get(q)) == null ? void 0 : K.keywords) != null ? W : [], me = M(le, oe);
      n.current.filtered.items.set(q, me), me > 0 && G++;
    }
    for (let [q, le] of o.current) for (let oe of le) if (n.current.filtered.items.get(oe) > 0) {
      n.current.filtered.groups.add(q);
      break;
    }
    n.current.filtered.count = G;
  }
  function P() {
    var F, V, K;
    let W = R();
    W && (((F = W.parentElement) == null ? void 0 : F.firstChild) === W && ((K = (V = W.closest(xi)) == null ? void 0 : V.querySelector(bN)) == null || K.scrollIntoView({ block: "nearest" })), W.scrollIntoView({ block: "nearest" }));
  }
  function R() {
    var F;
    return (F = C.current) == null ? void 0 : F.querySelector(`${sS}[aria-selected="true"]`);
  }
  function _() {
    var F;
    return Array.from(((F = C.current) == null ? void 0 : F.querySelectorAll(og)) || []);
  }
  function L(F) {
    let V = _()[F];
    V && k.setState("value", V.getAttribute(go));
  }
  function O(F) {
    var V;
    let K = R(), W = _(), G = W.findIndex((le) => le === K), q = W[G + F];
    (V = a.current) != null && V.loop && (q = G + F < 0 ? W[W.length - 1] : G + F === W.length ? W[0] : W[G + F]), q && k.setState("value", q.getAttribute(go));
  }
  function D(F) {
    let V = R(), K = V == null ? void 0 : V.closest(xi), W;
    for (; K && !W; ) K = F > 0 ? TN(K, xi) : MN(K, xi), W = K == null ? void 0 : K.querySelector(og);
    W ? k.setState("value", W.getAttribute(go)) : O(F);
  }
  let A = () => L(_().length - 1), I = (F) => {
    F.preventDefault(), F.metaKey ? A() : F.altKey ? D(1) : O(1);
  }, $ = (F) => {
    F.preventDefault(), F.metaKey ? L(0) : F.altKey ? D(-1) : O(-1);
  };
  return h.createElement(xe.div, { ref: t, tabIndex: -1, ...v, "cmdk-root": "", onKeyDown: (F) => {
    var V;
    (V = v.onKeyDown) == null || V.call(v, F);
    let K = F.nativeEvent.isComposing || F.keyCode === 229;
    if (!(F.defaultPrevented || K)) switch (F.key) {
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
        let W = R();
        if (W) {
          let G = new Event(Kd);
          W.dispatchEvent(G);
        }
      }
    }
  } }, h.createElement("label", { "cmdk-label": "", htmlFor: S.inputId, id: S.labelId, style: ON }, c), sc(e, (F) => h.createElement(aS.Provider, { value: k }, h.createElement(lS.Provider, { value: S }, F))));
}), kN = h.forwardRef((e, t) => {
  var n, r;
  let o = ht(), s = h.useRef(null), l = h.useContext(cS), a = _s(), c = dS(e), u = (r = (n = c.current) == null ? void 0 : n.forceMount) != null ? r : l == null ? void 0 : l.forceMount;
  Yr(() => {
    if (!u) return a.item(o, l == null ? void 0 : l.id);
  }, [u]);
  let p = fS(o, s, [e.value, e.children, s], e.keywords), f = Yp(), m = mr((E) => E.value && E.value === p.current), d = mr((E) => u || a.filter() === !1 ? !0 : E.search ? E.filtered.items.get(o) > 0 : !0);
  h.useEffect(() => {
    let E = s.current;
    if (!(!E || e.disabled)) return E.addEventListener(Kd, g), () => E.removeEventListener(Kd, g);
  }, [d, e.onSelect, e.disabled]);
  function g() {
    var E, k;
    x(), (k = (E = c.current).onSelect) == null || k.call(E, p.current);
  }
  function x() {
    f.setState("value", p.current, !0);
  }
  if (!d) return null;
  let { disabled: j, value: v, onSelect: y, forceMount: w, keywords: b, ...C } = e;
  return h.createElement(xe.div, { ref: Wr(s, t), ...C, id: o, "cmdk-item": "", role: "option", "aria-disabled": !!j, "aria-selected": !!m, "data-disabled": !!j, "data-selected": !!m, onPointerMove: j || a.getDisablePointerSelection() ? void 0 : x, onClick: j ? void 0 : g }, e.children);
}), EN = h.forwardRef((e, t) => {
  let { heading: n, children: r, forceMount: o, ...s } = e, l = ht(), a = h.useRef(null), c = h.useRef(null), u = ht(), p = _s(), f = mr((d) => o || p.filter() === !1 ? !0 : d.search ? d.filtered.groups.has(l) : !0);
  Yr(() => p.group(l), []), fS(l, a, [e.value, e.heading, c]);
  let m = h.useMemo(() => ({ id: l, forceMount: o }), [o]);
  return h.createElement(xe.div, { ref: Wr(a, t), ...s, "cmdk-group": "", role: "presentation", hidden: f ? void 0 : !0 }, n && h.createElement("div", { ref: c, "cmdk-group-heading": "", "aria-hidden": !0, id: u }, n), sc(e, (d) => h.createElement("div", { "cmdk-group-items": "", role: "group", "aria-labelledby": n ? u : void 0 }, h.createElement(cS.Provider, { value: m }, d))));
}), RN = h.forwardRef((e, t) => {
  let { alwaysRender: n, ...r } = e, o = h.useRef(null), s = mr((l) => !l.search);
  return !n && !s ? null : h.createElement(xe.div, { ref: Wr(o, t), ...r, "cmdk-separator": "", role: "separator" });
}), NN = h.forwardRef((e, t) => {
  let { onValueChange: n, ...r } = e, o = e.value != null, s = Yp(), l = mr((u) => u.search), a = mr((u) => u.selectedItemId), c = _s();
  return h.useEffect(() => {
    e.value != null && s.setState("search", e.value);
  }, [e.value]), h.createElement(xe.input, { ref: t, ...r, "cmdk-input": "", autoComplete: "off", autoCorrect: "off", spellCheck: !1, "aria-autocomplete": "list", role: "combobox", "aria-expanded": !0, "aria-controls": c.listId, "aria-labelledby": c.labelId, "aria-activedescendant": a, id: c.inputId, type: "text", value: o ? e.value : l, onChange: (u) => {
    o || s.setState("search", u.target.value), n == null || n(u.target.value);
  } });
}), PN = h.forwardRef((e, t) => {
  let { children: n, label: r = "Suggestions", ...o } = e, s = h.useRef(null), l = h.useRef(null), a = mr((u) => u.selectedItemId), c = _s();
  return h.useEffect(() => {
    if (l.current && s.current) {
      let u = l.current, p = s.current, f, m = new ResizeObserver(() => {
        f = requestAnimationFrame(() => {
          let d = u.offsetHeight;
          p.style.setProperty("--cmdk-list-height", d.toFixed(1) + "px");
        });
      });
      return m.observe(u), () => {
        cancelAnimationFrame(f), m.unobserve(u);
      };
    }
  }, []), h.createElement(xe.div, { ref: Wr(s, t), ...o, "cmdk-list": "", role: "listbox", tabIndex: -1, "aria-activedescendant": a, "aria-label": r, id: c.listId }, sc(e, (u) => h.createElement("div", { ref: Wr(l, c.listInnerRef), "cmdk-list-sizer": "" }, u)));
}), _N = h.forwardRef((e, t) => {
  let { open: n, onOpenChange: r, overlayClassName: o, contentClassName: s, container: l, ...a } = e;
  return h.createElement(hN, { open: n, onOpenChange: r }, h.createElement(gN, { container: l }, h.createElement(vN, { "cmdk-overlay": "", className: o }), h.createElement(wN, { "aria-label": e.label, "cmdk-dialog": "", className: s }, h.createElement(uS, { ref: t, ...a }))));
}), IN = h.forwardRef((e, t) => mr((n) => n.filtered.count === 0) ? h.createElement(xe.div, { ref: t, ...e, "cmdk-empty": "", role: "presentation" }) : null), DN = h.forwardRef((e, t) => {
  let { progress: n, children: r, label: o = "Loading...", ...s } = e;
  return h.createElement(xe.div, { ref: t, ...s, "cmdk-loading": "", role: "progressbar", "aria-valuenow": n, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": o }, sc(e, (l) => h.createElement("div", { "aria-hidden": !0 }, l)));
}), uo = Object.assign(uS, { List: PN, Item: kN, Input: NN, Group: EN, Separator: RN, Dialog: _N, Empty: IN, Loading: DN });
function TN(e, t) {
  let n = e.nextElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.nextElementSibling;
  }
}
function MN(e, t) {
  let n = e.previousElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.previousElementSibling;
  }
}
function dS(e) {
  let t = h.useRef(e);
  return Yr(() => {
    t.current = e;
  }), t;
}
var Yr = typeof window > "u" ? h.useEffect : h.useLayoutEffect;
function vo(e) {
  let t = h.useRef();
  return t.current === void 0 && (t.current = e()), t;
}
function mr(e) {
  let t = Yp(), n = () => e(t.snapshot());
  return h.useSyncExternalStore(t.subscribe, n, n);
}
function fS(e, t, n, r = []) {
  let o = h.useRef(), s = _s();
  return Yr(() => {
    var l;
    let a = (() => {
      var u;
      for (let p of n) {
        if (typeof p == "string") return p.trim();
        if (typeof p == "object" && "current" in p) return p.current ? (u = p.current.textContent) == null ? void 0 : u.trim() : o.current;
      }
    })(), c = r.map((u) => u.trim());
    s.value(e, a, c), (l = t.current) == null || l.setAttribute(go, a), o.current = a;
  }), o;
}
var FN = () => {
  let [e, t] = h.useState(), n = vo(() => /* @__PURE__ */ new Map());
  return Yr(() => {
    n.current.forEach((r) => r()), n.current = /* @__PURE__ */ new Map();
  }, [e]), (r, o) => {
    n.current.set(r, o), t({});
  };
};
function AN(e) {
  let t = e.type;
  return typeof t == "function" ? t(e.props) : "render" in t ? t.render(e.props) : e;
}
function sc({ asChild: e, children: t }, n) {
  return e && h.isValidElement(t) ? h.cloneElement(AN(t), { ref: t.ref }, n(t.props.children)) : n(t);
}
var ON = { position: "absolute", width: "1px", height: "1px", padding: "0", margin: "-1px", overflow: "hidden", clip: "rect(0, 0, 0, 0)", whiteSpace: "nowrap", borderWidth: "0" };
const pS = "__jf_empty__", ig = (e) => e === "" ? pS : e, LN = (e) => e === pS ? "" : e;
function Xd(e) {
  return e == null || typeof e == "boolean" ? "" : typeof e == "string" || typeof e == "number" ? String(e) : Array.isArray(e) ? e.map(Xd).join("") : Q.isValidElement(e) ? Xd(e.props.children) : "";
}
function zN(e) {
  const t = [], n = (r, o) => {
    Q.Children.forEach(r, (s) => {
      if (!Q.isValidElement(s)) return;
      const l = s.props;
      if (s.type === "option") {
        const a = Xd(l.children).trim();
        t.push({
          value: l.value != null ? String(l.value) : a,
          label: a,
          disabled: !!l.disabled,
          group: o
        });
      } else s.type === "optgroup" ? n(l.children, String(l.label ?? "")) : s.type === Q.Fragment && n(l.children, o);
    });
  };
  return n(e), t;
}
function te(e) {
  const t = h.useMemo(
    () => zN(e.children),
    [e.children]
  ), [n, r] = h.useState(e.defaultValue ?? ""), o = e.value !== void 0 ? e.value : n, [s, l] = h.useState(!1), a = (d) => {
    var g;
    e.value === void 0 && r(d), (g = e.onValueChange) == null || g.call(e, d);
  }, c = t.find((d) => d.value === o), u = ((e.className ?? "") + " jf-select").trim(), p = /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-val", children: c ? c.label : e.placeholder ?? "" }),
    /* @__PURE__ */ i.jsx("span", { className: "jf-select-chev", "aria-hidden": "true" })
  ] }), f = [];
  for (const d of t) {
    const g = f[f.length - 1];
    g && g.label === d.group ? g.items.push(d) : f.push({ label: d.group, items: [d] });
  }
  if (e.searchable)
    return /* @__PURE__ */ i.jsxs(KR, { open: s, onOpenChange: l, children: [
      /* @__PURE__ */ i.jsx(YR, { asChild: !0, children: /* @__PURE__ */ i.jsx(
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
          children: p
        }
      ) }),
      /* @__PURE__ */ i.jsx(ZR, { children: /* @__PURE__ */ i.jsx(
        JR,
        {
          className: "jf-select-content jf-search-content",
          align: "start",
          sideOffset: 4,
          onOpenAutoFocus: (d) => d.preventDefault(),
          children: /* @__PURE__ */ i.jsxs(uo, { label: e["aria-label"] ?? "搜索选择", children: [
            /* @__PURE__ */ i.jsx(
              uo.Input,
              {
                className: "jf-search-input",
                autoFocus: !0,
                placeholder: e.searchPlaceholder ?? "搜索…"
              }
            ),
            /* @__PURE__ */ i.jsxs(uo.List, { className: "jf-search-list", children: [
              /* @__PURE__ */ i.jsx(uo.Empty, { className: "jf-search-empty", children: "无匹配项" }),
              f.map((d, g) => /* @__PURE__ */ i.jsx(
                uo.Group,
                {
                  heading: d.label,
                  className: "jf-select-group",
                  children: d.items.map((x) => /* @__PURE__ */ i.jsxs(
                    uo.Item,
                    {
                      className: "jf-select-item",
                      disabled: x.disabled,
                      value: x.label + " " + x.value,
                      "data-checked": x.value === o || void 0,
                      onSelect: () => {
                        a(x.value), l(!1);
                      },
                      children: [
                        /* @__PURE__ */ i.jsx("span", { className: "jf-select-item-label", children: x.label }),
                        x.value === o ? /* @__PURE__ */ i.jsx("span", { className: "jf-select-check", "aria-hidden": "true", children: "✓" }) : null
                      ]
                    },
                    x.value + "\0" + x.label
                  ))
                },
                g
              ))
            ] })
          ] })
        }
      ) })
    ] });
  const m = t.some((d) => d.value === o);
  return /* @__PURE__ */ i.jsxs(
    iR,
    {
      value: m ? ig(o) : void 0,
      disabled: e.disabled,
      onValueChange: (d) => a(LN(d)),
      children: [
        /* @__PURE__ */ i.jsx(
          lR,
          {
            id: e.id,
            className: u,
            style: e.style,
            "aria-label": e["aria-label"],
            "data-jf-value": o,
            children: p
          }
        ),
        /* @__PURE__ */ i.jsx(dR, { children: /* @__PURE__ */ i.jsx(
          fR,
          {
            className: "jf-select-content",
            position: "popper",
            sideOffset: 4,
            children: /* @__PURE__ */ i.jsx(xR, { className: "jf-select-viewport", children: f.map((d, g) => {
              const x = d.items.map((j) => /* @__PURE__ */ i.jsxs(
                RR,
                {
                  className: "jf-select-item",
                  value: ig(j.value),
                  disabled: j.disabled,
                  children: [
                    /* @__PURE__ */ i.jsx(NR, { children: j.label }),
                    /* @__PURE__ */ i.jsx(_R, { className: "jf-select-check", children: "✓" })
                  ]
                },
                j.value + "\0" + j.label
              ));
              return d.label ? /* @__PURE__ */ i.jsxs(bR, { className: "jf-select-group", children: [
                /* @__PURE__ */ i.jsx(kR, { className: "jf-select-group-label", children: d.label }),
                x
              ] }, g) : /* @__PURE__ */ i.jsx(Q.Fragment, { children: x }, g);
            }) })
          }
        ) })
      ]
    }
  );
}
function hS(e) {
  const t = ((e.className ?? "") + (e.checked && !e.children ? " on" : "")).trim();
  return /* @__PURE__ */ i.jsx(
    $R,
    {
      type: "button",
      className: t,
      checked: e.checked,
      disabled: e.disabled,
      "aria-label": e["aria-label"],
      onCheckedChange: e.onCheckedChange,
      children: e.children ?? /* @__PURE__ */ i.jsx(BR, { asChild: !0, children: /* @__PURE__ */ i.jsx("span", {}) })
    }
  );
}
var br, sg = Mt;
br = sg.createRoot, sg.hydrateRoot;
let wi = null;
function $N() {
  return wi || (wi = import(new URL("assets/rich-text.js", document.baseURI).href), wi.catch(() => {
    wi = null;
  })), wi;
}
function VN({
  text: e,
  sources: t
}) {
  const n = h.useRef(null), r = h.useRef(null), [o, s] = h.useState(!1), l = h.useRef({ text: e, sources: t });
  return l.current = { text: e, sources: t }, h.useEffect(() => {
    let a = !0;
    return $N().then((c) => {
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
function An({ label: e, rows: t = 3, className: n }) {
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
function Oe({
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
const lu = /* @__PURE__ */ new Map();
function ro(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = lu.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    lu.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = br(n), r._jcEl = n, lu.set(e, r)), Mt.flushSync(() => r.render(/* @__PURE__ */ i.jsx(i.Fragment, { children: t }))), !0;
}
function Yd({ snap: e }) {
  return /* @__PURE__ */ i.jsx(
    te,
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
function BN({ snap: e }) {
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
function HN({ snap: e }) {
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
function er(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Ct(e, t) {
  return (n) => {
    t.setState((r) => ({
      ...r,
      [e]: er(n, r[e])
    }));
  };
}
function lc(e) {
  return e instanceof Function;
}
function WN(e) {
  return Array.isArray(e) && e.every((t) => typeof t == "number");
}
function UN(e, t) {
  const n = [], r = (o) => {
    o.forEach((s) => {
      n.push(s);
      const l = t(s);
      l != null && l.length && r(l);
    });
  };
  return r(e), n;
}
function Z(e, t, n) {
  let r = [], o;
  return (s) => {
    let l;
    n.key && n.debug && (l = Date.now());
    const a = e(s);
    if (!(a.length !== r.length || a.some((p, f) => r[f] !== p)))
      return o;
    r = a;
    let u;
    if (n.key && n.debug && (u = Date.now()), o = t(...a), n == null || n.onChange == null || n.onChange(o), n.key && n.debug && n != null && n.debug()) {
      const p = Math.round((Date.now() - l) * 100) / 100, f = Math.round((Date.now() - u) * 100) / 100, m = f / 16, d = (g, x) => {
        for (g = String(g); g.length < x; )
          g = " " + g;
        return g;
      };
      console.info(`%c⏱ ${d(f, 5)} /${d(p, 5)} ms`, `
            font-size: .6rem;
            font-weight: bold;
            color: hsl(${Math.max(0, Math.min(120 - 120 * m, 120))}deg 100% 31%);`, n == null ? void 0 : n.key);
    }
    return o;
  };
}
function J(e, t, n, r) {
  return {
    debug: () => {
      var o;
      return (o = e == null ? void 0 : e.debugAll) != null ? o : e[t];
    },
    key: !1,
    onChange: r
  };
}
function GN(e, t, n, r) {
  const o = () => {
    var l;
    return (l = s.getValue()) != null ? l : e.options.renderFallbackValue;
  }, s = {
    id: `${t.id}_${n.id}`,
    row: t,
    column: n,
    getValue: () => t.getValue(r),
    renderValue: o,
    getContext: Z(() => [e, n, t, s], (l, a, c, u) => ({
      table: l,
      column: a,
      row: c,
      cell: u,
      getValue: u.getValue,
      renderValue: u.renderValue
    }), J(e.options, "debugCells"))
  };
  return e._features.forEach((l) => {
    l.createCell == null || l.createCell(s, n, t, e);
  }, {}), s;
}
function KN(e, t, n, r) {
  var o, s;
  const a = {
    ...e._getDefaultColumnDef(),
    ...t
  }, c = a.accessorKey;
  let u = (o = (s = a.id) != null ? s : c ? typeof String.prototype.replaceAll == "function" ? c.replaceAll(".", "_") : c.replace(/\./g, "_") : void 0) != null ? o : typeof a.header == "string" ? a.header : void 0, p;
  if (a.accessorFn ? p = a.accessorFn : c && (c.includes(".") ? p = (m) => {
    let d = m;
    for (const x of c.split(".")) {
      var g;
      d = (g = d) == null ? void 0 : g[x];
    }
    return d;
  } : p = (m) => m[a.accessorKey]), !u)
    throw new Error();
  let f = {
    id: `${String(u)}`,
    accessorFn: p,
    parent: r,
    depth: n,
    columnDef: a,
    columns: [],
    getFlatColumns: Z(() => [!0], () => {
      var m;
      return [f, ...(m = f.columns) == null ? void 0 : m.flatMap((d) => d.getFlatColumns())];
    }, J(e.options, "debugColumns")),
    getLeafColumns: Z(() => [e._getOrderColumnsFn()], (m) => {
      var d;
      if ((d = f.columns) != null && d.length) {
        let g = f.columns.flatMap((x) => x.getLeafColumns());
        return m(g);
      }
      return [f];
    }, J(e.options, "debugColumns"))
  };
  for (const m of e._features)
    m.createColumn == null || m.createColumn(f, e);
  return f;
}
const Ze = "debugHeaders";
function lg(e, t, n) {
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
const XN = {
  createTable: (e) => {
    e.getHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => {
      var s, l;
      const a = (s = r == null ? void 0 : r.map((f) => n.find((m) => m.id === f)).filter(Boolean)) != null ? s : [], c = (l = o == null ? void 0 : o.map((f) => n.find((m) => m.id === f)).filter(Boolean)) != null ? l : [], u = n.filter((f) => !(r != null && r.includes(f.id)) && !(o != null && o.includes(f.id)));
      return cl(t, [...a, ...u, ...c], e);
    }, J(e.options, Ze)), e.getCenterHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => (n = n.filter((s) => !(r != null && r.includes(s.id)) && !(o != null && o.includes(s.id))), cl(t, n, e, "center")), J(e.options, Ze)), e.getLeftHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left], (t, n, r) => {
      var o;
      const s = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return cl(t, s, e, "left");
    }, J(e.options, Ze)), e.getRightHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.right], (t, n, r) => {
      var o;
      const s = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return cl(t, s, e, "right");
    }, J(e.options, Ze)), e.getFooterGroups = Z(() => [e.getHeaderGroups()], (t) => [...t].reverse(), J(e.options, Ze)), e.getLeftFooterGroups = Z(() => [e.getLeftHeaderGroups()], (t) => [...t].reverse(), J(e.options, Ze)), e.getCenterFooterGroups = Z(() => [e.getCenterHeaderGroups()], (t) => [...t].reverse(), J(e.options, Ze)), e.getRightFooterGroups = Z(() => [e.getRightHeaderGroups()], (t) => [...t].reverse(), J(e.options, Ze)), e.getFlatHeaders = Z(() => [e.getHeaderGroups()], (t) => t.map((n) => n.headers).flat(), J(e.options, Ze)), e.getLeftFlatHeaders = Z(() => [e.getLeftHeaderGroups()], (t) => t.map((n) => n.headers).flat(), J(e.options, Ze)), e.getCenterFlatHeaders = Z(() => [e.getCenterHeaderGroups()], (t) => t.map((n) => n.headers).flat(), J(e.options, Ze)), e.getRightFlatHeaders = Z(() => [e.getRightHeaderGroups()], (t) => t.map((n) => n.headers).flat(), J(e.options, Ze)), e.getCenterLeafHeaders = Z(() => [e.getCenterFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), J(e.options, Ze)), e.getLeftLeafHeaders = Z(() => [e.getLeftFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), J(e.options, Ze)), e.getRightLeafHeaders = Z(() => [e.getRightFlatHeaders()], (t) => t.filter((n) => {
      var r;
      return !((r = n.subHeaders) != null && r.length);
    }), J(e.options, Ze)), e.getLeafHeaders = Z(() => [e.getLeftHeaderGroups(), e.getCenterHeaderGroups(), e.getRightHeaderGroups()], (t, n, r) => {
      var o, s, l, a, c, u;
      return [...(o = (s = t[0]) == null ? void 0 : s.headers) != null ? o : [], ...(l = (a = n[0]) == null ? void 0 : a.headers) != null ? l : [], ...(c = (u = r[0]) == null ? void 0 : u.headers) != null ? c : []].map((p) => p.getLeafHeaders()).flat();
    }, J(e.options, Ze));
  }
};
function cl(e, t, n, r) {
  var o, s;
  let l = 0;
  const a = function(m, d) {
    d === void 0 && (d = 1), l = Math.max(l, d), m.filter((g) => g.getIsVisible()).forEach((g) => {
      var x;
      (x = g.columns) != null && x.length && a(g.columns, d + 1);
    }, 0);
  };
  a(e);
  let c = [];
  const u = (m, d) => {
    const g = {
      depth: d,
      id: [r, `${d}`].filter(Boolean).join("_"),
      headers: []
    }, x = [];
    m.forEach((j) => {
      const v = [...x].reverse()[0], y = j.column.depth === g.depth;
      let w, b = !1;
      if (y && j.column.parent ? w = j.column.parent : (w = j.column, b = !0), v && (v == null ? void 0 : v.column) === w)
        v.subHeaders.push(j);
      else {
        const C = lg(n, w, {
          id: [r, d, w.id, j == null ? void 0 : j.id].filter(Boolean).join("_"),
          isPlaceholder: b,
          placeholderId: b ? `${x.filter((E) => E.column === w).length}` : void 0,
          depth: d,
          index: x.length
        });
        C.subHeaders.push(j), x.push(C);
      }
      g.headers.push(j), j.headerGroup = g;
    }), c.push(g), d > 0 && u(x, d - 1);
  }, p = t.map((m, d) => lg(n, m, {
    depth: l,
    index: d
  }));
  u(p, l - 1), c.reverse();
  const f = (m) => m.filter((g) => g.column.getIsVisible()).map((g) => {
    let x = 0, j = 0, v = [0];
    g.subHeaders && g.subHeaders.length ? (v = [], f(g.subHeaders).forEach((w) => {
      let {
        colSpan: b,
        rowSpan: C
      } = w;
      x += b, v.push(C);
    })) : x = 1;
    const y = Math.min(...v);
    return j = j + y, g.colSpan = x, g.rowSpan = j, {
      colSpan: x,
      rowSpan: j
    };
  });
  return f((o = (s = c[0]) == null ? void 0 : s.headers) != null ? o : []), c;
}
const qp = (e, t, n, r, o, s, l) => {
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
    getLeafRows: () => UN(a.subRows, (c) => c.subRows),
    getParentRow: () => a.parentId ? e.getRow(a.parentId, !0) : void 0,
    getParentRows: () => {
      let c = [], u = a;
      for (; ; ) {
        const p = u.getParentRow();
        if (!p) break;
        c.push(p), u = p;
      }
      return c.reverse();
    },
    getAllCells: Z(() => [e.getAllLeafColumns()], (c) => c.map((u) => GN(e, a, u, u.id)), J(e.options, "debugRows")),
    _getAllCellsByColumnId: Z(() => [a.getAllCells()], (c) => c.reduce((u, p) => (u[p.column.id] = p, u), {}), J(e.options, "debugRows"))
  };
  for (let c = 0; c < e._features.length; c++) {
    const u = e._features[c];
    u == null || u.createRow == null || u.createRow(a, e);
  }
  return a;
}, YN = {
  createColumn: (e, t) => {
    e._getFacetedRowModel = t.options.getFacetedRowModel && t.options.getFacetedRowModel(t, e.id), e.getFacetedRowModel = () => e._getFacetedRowModel ? e._getFacetedRowModel() : t.getPreFilteredRowModel(), e._getFacetedUniqueValues = t.options.getFacetedUniqueValues && t.options.getFacetedUniqueValues(t, e.id), e.getFacetedUniqueValues = () => e._getFacetedUniqueValues ? e._getFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getFacetedMinMaxValues = t.options.getFacetedMinMaxValues && t.options.getFacetedMinMaxValues(t, e.id), e.getFacetedMinMaxValues = () => {
      if (e._getFacetedMinMaxValues)
        return e._getFacetedMinMaxValues();
    };
  }
}, mS = (e, t, n) => {
  var r, o;
  const s = n == null || (r = n.toString()) == null ? void 0 : r.toLowerCase();
  return !!(!((o = e.getValue(t)) == null || (o = o.toString()) == null || (o = o.toLowerCase()) == null) && o.includes(s));
};
mS.autoRemove = (e) => Qt(e);
const gS = (e, t, n) => {
  var r;
  return !!(!((r = e.getValue(t)) == null || (r = r.toString()) == null) && r.includes(n));
};
gS.autoRemove = (e) => Qt(e);
const vS = (e, t, n) => {
  var r;
  return ((r = e.getValue(t)) == null || (r = r.toString()) == null ? void 0 : r.toLowerCase()) === (n == null ? void 0 : n.toLowerCase());
};
vS.autoRemove = (e) => Qt(e);
const yS = (e, t, n) => {
  var r;
  return (r = e.getValue(t)) == null ? void 0 : r.includes(n);
};
yS.autoRemove = (e) => Qt(e);
const xS = (e, t, n) => !n.some((r) => {
  var o;
  return !((o = e.getValue(t)) != null && o.includes(r));
});
xS.autoRemove = (e) => Qt(e) || !(e != null && e.length);
const wS = (e, t, n) => n.some((r) => {
  var o;
  return (o = e.getValue(t)) == null ? void 0 : o.includes(r);
});
wS.autoRemove = (e) => Qt(e) || !(e != null && e.length);
const SS = (e, t, n) => e.getValue(t) === n;
SS.autoRemove = (e) => Qt(e);
const jS = (e, t, n) => e.getValue(t) == n;
jS.autoRemove = (e) => Qt(e);
const Qp = (e, t, n) => {
  let [r, o] = n;
  const s = e.getValue(t);
  return s >= r && s <= o;
};
Qp.resolveFilterValue = (e) => {
  let [t, n] = e, r = typeof t != "number" ? parseFloat(t) : t, o = typeof n != "number" ? parseFloat(n) : n, s = t === null || Number.isNaN(r) ? -1 / 0 : r, l = n === null || Number.isNaN(o) ? 1 / 0 : o;
  if (s > l) {
    const a = s;
    s = l, l = a;
  }
  return [s, l];
};
Qp.autoRemove = (e) => Qt(e) || Qt(e[0]) && Qt(e[1]);
const Sn = {
  includesString: mS,
  includesStringSensitive: gS,
  equalsString: vS,
  arrIncludes: yS,
  arrIncludesAll: xS,
  arrIncludesSome: wS,
  equals: SS,
  weakEquals: jS,
  inNumberRange: Qp
};
function Qt(e) {
  return e == null || e === "";
}
const qN = {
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
      return typeof r == "string" ? Sn.includesString : typeof r == "number" ? Sn.inNumberRange : typeof r == "boolean" || r !== null && typeof r == "object" ? Sn.equals : Array.isArray(r) ? Sn.arrIncludes : Sn.weakEquals;
    }, e.getFilterFn = () => {
      var n, r;
      return lc(e.columnDef.filterFn) ? e.columnDef.filterFn : e.columnDef.filterFn === "auto" ? e.getAutoFilterFn() : (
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
        const o = e.getFilterFn(), s = r == null ? void 0 : r.find((p) => p.id === e.id), l = er(n, s ? s.value : void 0);
        if (ag(o, l, e)) {
          var a;
          return (a = r == null ? void 0 : r.filter((p) => p.id !== e.id)) != null ? a : [];
        }
        const c = {
          id: e.id,
          value: l
        };
        if (s) {
          var u;
          return (u = r == null ? void 0 : r.map((p) => p.id === e.id ? c : p)) != null ? u : [];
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
        return (s = er(t, o)) == null ? void 0 : s.filter((l) => {
          const a = n.find((c) => c.id === l.id);
          if (a) {
            const c = a.getFilterFn();
            if (ag(c, l.value, a))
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
function ag(e, t, n) {
  return (e && e.autoRemove ? e.autoRemove(t, n) : !1) || typeof t > "u" || typeof t == "string" && !t;
}
const QN = (e, t, n) => n.reduce((r, o) => {
  const s = o.getValue(e);
  return r + (typeof s == "number" ? s : 0);
}, 0), ZN = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r > s || r === void 0 && s >= s) && (r = s);
  }), r;
}, JN = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const s = o.getValue(e);
    s != null && (r < s || r === void 0 && s >= s) && (r = s);
  }), r;
}, e1 = (e, t, n) => {
  let r, o;
  return n.forEach((s) => {
    const l = s.getValue(e);
    l != null && (r === void 0 ? l >= l && (r = o = l) : (r > l && (r = l), o < l && (o = l)));
  }), [r, o];
}, t1 = (e, t) => {
  let n = 0, r = 0;
  if (t.forEach((o) => {
    let s = o.getValue(e);
    s != null && (s = +s) >= s && (++n, r += s);
  }), n) return r / n;
}, n1 = (e, t) => {
  if (!t.length)
    return;
  const n = t.map((s) => s.getValue(e));
  if (!WN(n))
    return;
  if (n.length === 1)
    return n[0];
  const r = Math.floor(n.length / 2), o = n.sort((s, l) => s - l);
  return n.length % 2 !== 0 ? o[r] : (o[r - 1] + o[r]) / 2;
}, r1 = (e, t) => Array.from(new Set(t.map((n) => n.getValue(e))).values()), o1 = (e, t) => new Set(t.map((n) => n.getValue(e))).size, i1 = (e, t) => t.length, au = {
  sum: QN,
  min: ZN,
  max: JN,
  extent: e1,
  mean: t1,
  median: n1,
  unique: r1,
  uniqueCount: o1,
  count: i1
}, s1 = {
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
        return au.sum;
      if (Object.prototype.toString.call(r) === "[object Date]")
        return au.extent;
    }, e.getAggregationFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return lc(e.columnDef.aggregationFn) ? e.columnDef.aggregationFn : e.columnDef.aggregationFn === "auto" ? e.getAutoAggregationFn() : (n = (r = t.options.aggregationFns) == null ? void 0 : r[e.columnDef.aggregationFn]) != null ? n : au[e.columnDef.aggregationFn];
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
function l1(e, t, n) {
  if (!(t != null && t.length) || !n)
    return e;
  const r = e.filter((s) => !t.includes(s.id));
  return n === "remove" ? r : [...t.map((s) => e.find((l) => l.id === s)).filter(Boolean), ...r];
}
const a1 = {
  getInitialState: (e) => ({
    columnOrder: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnOrderChange: Ct("columnOrder", e)
  }),
  createColumn: (e, t) => {
    e.getIndex = Z((n) => [Hi(t, n)], (n) => n.findIndex((r) => r.id === e.id), J(t.options, "debugColumns")), e.getIsFirstColumn = (n) => {
      var r;
      return ((r = Hi(t, n)[0]) == null ? void 0 : r.id) === e.id;
    }, e.getIsLastColumn = (n) => {
      var r;
      const o = Hi(t, n);
      return ((r = o[o.length - 1]) == null ? void 0 : r.id) === e.id;
    };
  },
  createTable: (e) => {
    e.setColumnOrder = (t) => e.options.onColumnOrderChange == null ? void 0 : e.options.onColumnOrderChange(t), e.resetColumnOrder = (t) => {
      var n;
      e.setColumnOrder(t ? [] : (n = e.initialState.columnOrder) != null ? n : []);
    }, e._getOrderColumnsFn = Z(() => [e.getState().columnOrder, e.getState().grouping, e.options.groupedColumnMode], (t, n, r) => (o) => {
      let s = [];
      if (!(t != null && t.length))
        s = o;
      else {
        const l = [...t], a = [...o];
        for (; a.length && l.length; ) {
          const c = l.shift(), u = a.findIndex((p) => p.id === c);
          u > -1 && s.push(a.splice(u, 1)[0]);
        }
        s = [...s, ...a];
      }
      return l1(s, n, r);
    }, J(e.options, "debugTable"));
  }
}, cu = () => ({
  left: [],
  right: []
}), c1 = {
  getInitialState: (e) => ({
    columnPinning: cu(),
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
            left: ((a = o == null ? void 0 : o.left) != null ? a : []).filter((f) => !(r != null && r.includes(f))),
            right: [...((c = o == null ? void 0 : o.right) != null ? c : []).filter((f) => !(r != null && r.includes(f))), ...r]
          };
        }
        if (n === "left") {
          var u, p;
          return {
            left: [...((u = o == null ? void 0 : o.left) != null ? u : []).filter((f) => !(r != null && r.includes(f))), ...r],
            right: ((p = o == null ? void 0 : o.right) != null ? p : []).filter((f) => !(r != null && r.includes(f)))
          };
        }
        return {
          left: ((s = o == null ? void 0 : o.left) != null ? s : []).filter((f) => !(r != null && r.includes(f))),
          right: ((l = o == null ? void 0 : o.right) != null ? l : []).filter((f) => !(r != null && r.includes(f)))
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
    e.getCenterVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.left, t.getState().columnPinning.right], (n, r, o) => {
      const s = [...r ?? [], ...o ?? []];
      return n.filter((l) => !s.includes(l.column.id));
    }, J(t.options, "debugRows")), e.getLeftVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.left], (n, r) => (r ?? []).map((s) => n.find((l) => l.column.id === s)).filter(Boolean).map((s) => ({
      ...s,
      position: "left"
    })), J(t.options, "debugRows")), e.getRightVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.right], (n, r) => (r ?? []).map((s) => n.find((l) => l.column.id === s)).filter(Boolean).map((s) => ({
      ...s,
      position: "right"
    })), J(t.options, "debugRows"));
  },
  createTable: (e) => {
    e.setColumnPinning = (t) => e.options.onColumnPinningChange == null ? void 0 : e.options.onColumnPinningChange(t), e.resetColumnPinning = (t) => {
      var n, r;
      return e.setColumnPinning(t ? cu() : (n = (r = e.initialState) == null ? void 0 : r.columnPinning) != null ? n : cu());
    }, e.getIsSomeColumnsPinned = (t) => {
      var n;
      const r = e.getState().columnPinning;
      if (!t) {
        var o, s;
        return !!((o = r.left) != null && o.length || (s = r.right) != null && s.length);
      }
      return !!((n = r[t]) != null && n.length);
    }, e.getLeftLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.left], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), J(e.options, "debugColumns")), e.getRightLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.right], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), J(e.options, "debugColumns")), e.getCenterLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r) => {
      const o = [...n ?? [], ...r ?? []];
      return t.filter((s) => !o.includes(s.id));
    }, J(e.options, "debugColumns"));
  }
};
function u1(e) {
  return e || (typeof document < "u" ? document : null);
}
const ul = {
  size: 150,
  minSize: 20,
  maxSize: Number.MAX_SAFE_INTEGER
}, uu = () => ({
  startOffset: null,
  startSize: null,
  deltaOffset: null,
  deltaPercentage: null,
  isResizingColumn: !1,
  columnSizingStart: []
}), d1 = {
  getDefaultColumnDef: () => ul,
  getInitialState: (e) => ({
    columnSizing: {},
    columnSizingInfo: uu(),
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
      return Math.min(Math.max((n = e.columnDef.minSize) != null ? n : ul.minSize, (r = s ?? e.columnDef.size) != null ? r : ul.size), (o = e.columnDef.maxSize) != null ? o : ul.maxSize);
    }, e.getStart = Z((n) => [n, Hi(t, n), t.getState().columnSizing], (n, r) => r.slice(0, e.getIndex(n)).reduce((o, s) => o + s.getSize(), 0), J(t.options, "debugColumns")), e.getAfter = Z((n) => [n, Hi(t, n), t.getState().columnSizing], (n, r) => r.slice(e.getIndex(n) + 1).reduce((o, s) => o + s.getSize(), 0), J(t.options, "debugColumns")), e.resetSize = () => {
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
        if (!r || !o || (s.persist == null || s.persist(), du(s) && s.touches && s.touches.length > 1))
          return;
        const l = e.getSize(), a = e ? e.getLeafHeaders().map((v) => [v.column.id, v.column.getSize()]) : [[r.id, r.getSize()]], c = du(s) ? Math.round(s.touches[0].clientX) : s.clientX, u = {}, p = (v, y) => {
          typeof y == "number" && (t.setColumnSizingInfo((w) => {
            var b, C;
            const E = t.options.columnResizeDirection === "rtl" ? -1 : 1, k = (y - ((b = w == null ? void 0 : w.startOffset) != null ? b : 0)) * E, S = Math.max(k / ((C = w == null ? void 0 : w.startSize) != null ? C : 0), -0.999999);
            return w.columnSizingStart.forEach((M) => {
              let [N, T] = M;
              u[N] = Math.round(Math.max(T + T * S, 0) * 100) / 100;
            }), {
              ...w,
              deltaOffset: k,
              deltaPercentage: S
            };
          }), (t.options.columnResizeMode === "onChange" || v === "end") && t.setColumnSizing((w) => ({
            ...w,
            ...u
          })));
        }, f = (v) => p("move", v), m = (v) => {
          p("end", v), t.setColumnSizingInfo((y) => ({
            ...y,
            isResizingColumn: !1,
            startOffset: null,
            startSize: null,
            deltaOffset: null,
            deltaPercentage: null,
            columnSizingStart: []
          }));
        }, d = u1(n), g = {
          moveHandler: (v) => f(v.clientX),
          upHandler: (v) => {
            d == null || d.removeEventListener("mousemove", g.moveHandler), d == null || d.removeEventListener("mouseup", g.upHandler), m(v.clientX);
          }
        }, x = {
          moveHandler: (v) => (v.cancelable && (v.preventDefault(), v.stopPropagation()), f(v.touches[0].clientX), !1),
          upHandler: (v) => {
            var y;
            d == null || d.removeEventListener("touchmove", x.moveHandler), d == null || d.removeEventListener("touchend", x.upHandler), v.cancelable && (v.preventDefault(), v.stopPropagation()), m((y = v.touches[0]) == null ? void 0 : y.clientX);
          }
        }, j = f1() ? {
          passive: !1
        } : !1;
        du(s) ? (d == null || d.addEventListener("touchmove", x.moveHandler, j), d == null || d.addEventListener("touchend", x.upHandler, j)) : (d == null || d.addEventListener("mousemove", g.moveHandler, j), d == null || d.addEventListener("mouseup", g.upHandler, j)), t.setColumnSizingInfo((v) => ({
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
      e.setColumnSizingInfo(t ? uu() : (n = e.initialState.columnSizingInfo) != null ? n : uu());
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
let dl = null;
function f1() {
  if (typeof dl == "boolean") return dl;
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
  return dl = e, dl;
}
function du(e) {
  return e.type === "touchstart";
}
const p1 = {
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
    e._getAllVisibleCells = Z(() => [e.getAllCells(), t.getState().columnVisibility], (n) => n.filter((r) => r.column.getIsVisible()), J(t.options, "debugRows")), e.getVisibleCells = Z(() => [e.getLeftVisibleCells(), e.getCenterVisibleCells(), e.getRightVisibleCells()], (n, r, o) => [...n, ...r, ...o], J(t.options, "debugRows"));
  },
  createTable: (e) => {
    const t = (n, r) => Z(() => [r(), r().filter((o) => o.getIsVisible()).map((o) => o.id).join("_")], (o) => o.filter((s) => s.getIsVisible == null ? void 0 : s.getIsVisible()), J(e.options, "debugColumns"));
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
function Hi(e, t) {
  return t ? t === "center" ? e.getCenterVisibleLeafColumns() : t === "left" ? e.getLeftVisibleLeafColumns() : e.getRightVisibleLeafColumns() : e.getVisibleLeafColumns();
}
const h1 = {
  createTable: (e) => {
    e._getGlobalFacetedRowModel = e.options.getFacetedRowModel && e.options.getFacetedRowModel(e, "__global__"), e.getGlobalFacetedRowModel = () => e.options.manualFiltering || !e._getGlobalFacetedRowModel ? e.getPreFilteredRowModel() : e._getGlobalFacetedRowModel(), e._getGlobalFacetedUniqueValues = e.options.getFacetedUniqueValues && e.options.getFacetedUniqueValues(e, "__global__"), e.getGlobalFacetedUniqueValues = () => e._getGlobalFacetedUniqueValues ? e._getGlobalFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getGlobalFacetedMinMaxValues = e.options.getFacetedMinMaxValues && e.options.getFacetedMinMaxValues(e, "__global__"), e.getGlobalFacetedMinMaxValues = () => {
      if (e._getGlobalFacetedMinMaxValues)
        return e._getGlobalFacetedMinMaxValues();
    };
  }
}, m1 = {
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
    e.getGlobalAutoFilterFn = () => Sn.includesString, e.getGlobalFilterFn = () => {
      var t, n;
      const {
        globalFilterFn: r
      } = e.options;
      return lc(r) ? r : r === "auto" ? e.getGlobalAutoFilterFn() : (t = (n = e.options.filterFns) == null ? void 0 : n[r]) != null ? t : Sn[r];
    }, e.setGlobalFilter = (t) => {
      e.options.onGlobalFilterChange == null || e.options.onGlobalFilterChange(t);
    }, e.resetGlobalFilter = (t) => {
      e.setGlobalFilter(t ? void 0 : e.initialState.globalFilter);
    };
  }
}, g1 = {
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
}, qd = 0, Qd = 10, fu = () => ({
  pageIndex: qd,
  pageSize: Qd
}), v1 = {
  getInitialState: (e) => ({
    ...e,
    pagination: {
      ...fu(),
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
      const o = (s) => er(r, s);
      return e.options.onPaginationChange == null ? void 0 : e.options.onPaginationChange(o);
    }, e.resetPagination = (r) => {
      var o;
      e.setPagination(r ? fu() : (o = e.initialState.pagination) != null ? o : fu());
    }, e.setPageIndex = (r) => {
      e.setPagination((o) => {
        let s = er(r, o.pageIndex);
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
        const s = Math.max(1, er(r, o.pageSize)), l = o.pageSize * o.pageIndex, a = Math.floor(l / s);
        return {
          ...o,
          pageIndex: a,
          pageSize: s
        };
      });
    }, e.setPageCount = (r) => e.setPagination((o) => {
      var s;
      let l = er(r, (s = e.options.pageCount) != null ? s : -1);
      return typeof l == "number" && (l = Math.max(-1, l)), {
        ...o,
        pageCount: l
      };
    }), e.getPageOptions = Z(() => [e.getPageCount()], (r) => {
      let o = [];
      return r && r > 0 && (o = [...new Array(r)].fill(null).map((s, l) => l)), o;
    }, J(e.options, "debugTable")), e.getCanPreviousPage = () => e.getState().pagination.pageIndex > 0, e.getCanNextPage = () => {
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
}, pu = () => ({
  top: [],
  bottom: []
}), y1 = {
  getInitialState: (e) => ({
    rowPinning: pu(),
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
        var u, p;
        if (n === "bottom") {
          var f, m;
          return {
            top: ((f = c == null ? void 0 : c.top) != null ? f : []).filter((x) => !(a != null && a.has(x))),
            bottom: [...((m = c == null ? void 0 : c.bottom) != null ? m : []).filter((x) => !(a != null && a.has(x))), ...Array.from(a)]
          };
        }
        if (n === "top") {
          var d, g;
          return {
            top: [...((d = c == null ? void 0 : c.top) != null ? d : []).filter((x) => !(a != null && a.has(x))), ...Array.from(a)],
            bottom: ((g = c == null ? void 0 : c.bottom) != null ? g : []).filter((x) => !(a != null && a.has(x)))
          };
        }
        return {
          top: ((u = c == null ? void 0 : c.top) != null ? u : []).filter((x) => !(a != null && a.has(x))),
          bottom: ((p = c == null ? void 0 : c.bottom) != null ? p : []).filter((x) => !(a != null && a.has(x)))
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
      return e.setRowPinning(t ? pu() : (n = (r = e.initialState) == null ? void 0 : r.rowPinning) != null ? n : pu());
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
    }, e.getTopRows = Z(() => [e.getRowModel().rows, e.getState().rowPinning.top], (t, n) => e._getPinnedRows(t, n, "top"), J(e.options, "debugRows")), e.getBottomRows = Z(() => [e.getRowModel().rows, e.getState().rowPinning.bottom], (t, n) => e._getPinnedRows(t, n, "bottom"), J(e.options, "debugRows")), e.getCenterRows = Z(() => [e.getRowModel().rows, e.getState().rowPinning.top, e.getState().rowPinning.bottom], (t, n, r) => {
      const o = /* @__PURE__ */ new Set([...n ?? [], ...r ?? []]);
      return t.filter((s) => !o.has(s.id));
    }, J(e.options, "debugRows"));
  }
}, x1 = {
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
        Zd(o, s.id, r, !0, e);
      }), o;
    }), e.getPreSelectedRowModel = () => e.getCoreRowModel(), e.getSelectedRowModel = Z(() => [e.getState().rowSelection, e.getCoreRowModel()], (t, n) => Object.keys(t).length ? hu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, J(e.options, "debugTable")), e.getFilteredSelectedRowModel = Z(() => [e.getState().rowSelection, e.getFilteredRowModel()], (t, n) => Object.keys(t).length ? hu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, J(e.options, "debugTable")), e.getGroupedSelectedRowModel = Z(() => [e.getState().rowSelection, e.getSortedRowModel()], (t, n) => Object.keys(t).length ? hu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, J(e.options, "debugTable")), e.getIsAllRowsSelected = () => {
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
      return Zp(e, n);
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
function hu(e, t) {
  const n = e.getState().rowSelection, r = [], o = {}, s = function(l, a) {
    return l.map((c) => {
      var u;
      const p = Zp(c, n);
      if (p && (r.push(c), o[c.id] = c), (u = c.subRows) != null && u.length && (c = {
        ...c,
        subRows: s(c.subRows)
      }), p)
        return c;
    }).filter(Boolean);
  };
  return {
    rows: s(t.rows),
    flatRows: r,
    rowsById: o
  };
}
function Zp(e, t) {
  var n;
  return (n = t[e.id]) != null ? n : !1;
}
function Jd(e, t, n) {
  var r;
  if (!((r = e.subRows) != null && r.length)) return !1;
  let o = !0, s = !1;
  return e.subRows.forEach((l) => {
    if (!(s && !o) && (l.getCanSelect() && (Zp(l, t) ? s = !0 : o = !1), l.subRows && l.subRows.length)) {
      const a = Jd(l, t);
      a === "all" ? s = !0 : (a === "some" && (s = !0), o = !1);
    }
  }), o ? "all" : s ? "some" : !1;
}
const ef = /([0-9]+)/gm, w1 = (e, t, n) => bS(gr(e.getValue(n)).toLowerCase(), gr(t.getValue(n)).toLowerCase()), S1 = (e, t, n) => bS(gr(e.getValue(n)), gr(t.getValue(n))), j1 = (e, t, n) => Jp(gr(e.getValue(n)).toLowerCase(), gr(t.getValue(n)).toLowerCase()), b1 = (e, t, n) => Jp(gr(e.getValue(n)), gr(t.getValue(n))), C1 = (e, t, n) => {
  const r = e.getValue(n), o = t.getValue(n);
  return r > o ? 1 : r < o ? -1 : 0;
}, k1 = (e, t, n) => Jp(e.getValue(n), t.getValue(n));
function Jp(e, t) {
  return e === t ? 0 : e > t ? 1 : -1;
}
function gr(e) {
  return typeof e == "number" ? isNaN(e) || e === 1 / 0 || e === -1 / 0 ? "" : String(e) : typeof e == "string" ? e : "";
}
function bS(e, t) {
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
const Si = {
  alphanumeric: w1,
  alphanumericCaseSensitive: S1,
  text: j1,
  textCaseSensitive: b1,
  datetime: C1,
  basic: k1
}, E1 = {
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
          return Si.datetime;
        if (typeof s == "string" && (r = !0, s.split(ef).length > 1))
          return Si.alphanumeric;
      }
      return r ? Si.text : Si.basic;
    }, e.getAutoSortDir = () => {
      const n = t.getFilteredRowModel().flatRows[0];
      return typeof (n == null ? void 0 : n.getValue(e.id)) == "string" ? "asc" : "desc";
    }, e.getSortingFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return lc(e.columnDef.sortingFn) ? e.columnDef.sortingFn : e.columnDef.sortingFn === "auto" ? e.getAutoSortingFn() : (n = (r = t.options.sortingFns) == null ? void 0 : r[e.columnDef.sortingFn]) != null ? n : Si[e.columnDef.sortingFn];
    }, e.toggleSorting = (n, r) => {
      const o = e.getNextSortingOrder(), s = typeof n < "u" && n !== null;
      t.setSorting((l) => {
        const a = l == null ? void 0 : l.find((d) => d.id === e.id), c = l == null ? void 0 : l.findIndex((d) => d.id === e.id);
        let u = [], p, f = s ? n : o === "desc";
        if (l != null && l.length && e.getCanMultiSort() && r ? a ? p = "toggle" : p = "add" : l != null && l.length && c !== l.length - 1 ? p = "replace" : a ? p = "toggle" : p = "replace", p === "toggle" && (s || o || (p = "remove")), p === "add") {
          var m;
          u = [...l, {
            id: e.id,
            desc: f
          }], u.splice(0, u.length - ((m = t.options.maxMultiSortColCount) != null ? m : Number.MAX_SAFE_INTEGER));
        } else p === "toggle" ? u = l.map((d) => d.id === e.id ? {
          ...d,
          desc: f
        } : d) : p === "remove" ? u = l.filter((d) => d.id !== e.id) : u = [{
          id: e.id,
          desc: f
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
}, R1 = [
  XN,
  p1,
  a1,
  c1,
  YN,
  qN,
  h1,
  //depends on ColumnFaceting
  m1,
  //depends on ColumnFiltering
  E1,
  s1,
  //depends on RowSorting
  g1,
  v1,
  y1,
  x1,
  d1
];
function N1(e) {
  var t, n;
  const r = [...R1, ...(t = e._features) != null ? t : []];
  let o = {
    _features: r
  };
  const s = o._features.reduce((m, d) => Object.assign(m, d.getDefaultOptions == null ? void 0 : d.getDefaultOptions(o)), {}), l = (m) => o.options.mergeOptions ? o.options.mergeOptions(s, m) : {
    ...s,
    ...m
  };
  let c = {
    ...{},
    ...(n = e.initialState) != null ? n : {}
  };
  o._features.forEach((m) => {
    var d;
    c = (d = m.getInitialState == null ? void 0 : m.getInitialState(c)) != null ? d : c;
  });
  const u = [];
  let p = !1;
  const f = {
    _features: r,
    options: {
      ...s,
      ...e
    },
    initialState: c,
    _queue: (m) => {
      u.push(m), p || (p = !0, Promise.resolve().then(() => {
        for (; u.length; )
          u.shift()();
        p = !1;
      }).catch((d) => setTimeout(() => {
        throw d;
      })));
    },
    reset: () => {
      o.setState(o.initialState);
    },
    setOptions: (m) => {
      const d = er(m, o.options);
      o.options = l(d);
    },
    getState: () => o.options.state,
    setState: (m) => {
      o.options.onStateChange == null || o.options.onStateChange(m);
    },
    _getRowId: (m, d, g) => {
      var x;
      return (x = o.options.getRowId == null ? void 0 : o.options.getRowId(m, d, g)) != null ? x : `${g ? [g.id, d].join(".") : d}`;
    },
    getCoreRowModel: () => (o._getCoreRowModel || (o._getCoreRowModel = o.options.getCoreRowModel(o)), o._getCoreRowModel()),
    // The final calls start at the bottom of the model,
    // expanded rows, which then work their way up
    getRowModel: () => o.getPaginationRowModel(),
    //in next version, we should just pass in the row model as the optional 2nd arg
    getRow: (m, d) => {
      let g = (d ? o.getPrePaginationRowModel() : o.getRowModel()).rowsById[m];
      if (!g && (g = o.getCoreRowModel().rowsById[m], !g))
        throw new Error();
      return g;
    },
    _getDefaultColumnDef: Z(() => [o.options.defaultColumn], (m) => {
      var d;
      return m = (d = m) != null ? d : {}, {
        header: (g) => {
          const x = g.header.column.columnDef;
          return x.accessorKey ? x.accessorKey : x.accessorFn ? x.id : null;
        },
        // footer: props => props.header.column.id,
        cell: (g) => {
          var x, j;
          return (x = (j = g.renderValue()) == null || j.toString == null ? void 0 : j.toString()) != null ? x : null;
        },
        ...o._features.reduce((g, x) => Object.assign(g, x.getDefaultColumnDef == null ? void 0 : x.getDefaultColumnDef()), {}),
        ...m
      };
    }, J(e, "debugColumns")),
    _getColumnDefs: () => o.options.columns,
    getAllColumns: Z(() => [o._getColumnDefs()], (m) => {
      const d = function(g, x, j) {
        return j === void 0 && (j = 0), g.map((v) => {
          const y = KN(o, v, j, x), w = v;
          return y.columns = w.columns ? d(w.columns, y, j + 1) : [], y;
        });
      };
      return d(m);
    }, J(e, "debugColumns")),
    getAllFlatColumns: Z(() => [o.getAllColumns()], (m) => m.flatMap((d) => d.getFlatColumns()), J(e, "debugColumns")),
    _getAllFlatColumnsById: Z(() => [o.getAllFlatColumns()], (m) => m.reduce((d, g) => (d[g.id] = g, d), {}), J(e, "debugColumns")),
    getAllLeafColumns: Z(() => [o.getAllColumns(), o._getOrderColumnsFn()], (m, d) => {
      let g = m.flatMap((x) => x.getLeafColumns());
      return d(g);
    }, J(e, "debugColumns")),
    getColumn: (m) => o._getAllFlatColumnsById()[m]
  };
  Object.assign(o, f);
  for (let m = 0; m < o._features.length; m++) {
    const d = o._features[m];
    d == null || d.createTable == null || d.createTable(o);
  }
  return o;
}
function P1() {
  return (e) => Z(() => [e.options.data], (t) => {
    const n = {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, r = function(o, s, l) {
      s === void 0 && (s = 0);
      const a = [];
      for (let u = 0; u < o.length; u++) {
        const p = qp(e, e._getRowId(o[u], u, l), o[u], u, s, void 0, l == null ? void 0 : l.id);
        if (n.flatRows.push(p), n.rowsById[p.id] = p, a.push(p), e.options.getSubRows) {
          var c;
          p.originalSubRows = e.options.getSubRows(o[u], u), (c = p.originalSubRows) != null && c.length && (p.subRows = r(p.originalSubRows, s + 1, p));
        }
      }
      return a;
    };
    return n.rows = r(t), n;
  }, J(e.options, "debugTable", "getRowModel", () => e._autoResetPageIndex()));
}
function _1(e) {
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
function I1(e, t, n) {
  return n.options.filterFromLeafRows ? D1(e, t, n) : T1(e, t, n);
}
function D1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const p = [];
    for (let m = 0; m < c.length; m++) {
      var f;
      let d = c[m];
      const g = qp(n, d.id, d.original, d.index, d.depth, void 0, d.parentId);
      if (g.columnFilters = d.columnFilters, (f = d.subRows) != null && f.length && u < l) {
        if (g.subRows = a(d.subRows, u + 1), d = g, t(d) && !g.subRows.length) {
          p.push(d), s[d.id] = d, o.push(d);
          continue;
        }
        if (t(d) || g.subRows.length) {
          p.push(d), s[d.id] = d, o.push(d);
          continue;
        }
      } else
        d = g, t(d) && (p.push(d), s[d.id] = d, o.push(d));
    }
    return p;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: s
  };
}
function T1(e, t, n) {
  var r;
  const o = [], s = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const p = [];
    for (let m = 0; m < c.length; m++) {
      let d = c[m];
      if (t(d)) {
        var f;
        if ((f = d.subRows) != null && f.length && u < l) {
          const x = qp(n, d.id, d.original, d.index, d.depth, void 0, d.parentId);
          x.subRows = a(d.subRows, u + 1), d = x;
        }
        p.push(d), o.push(d), s[d.id] = d;
      }
    }
    return p;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: s
  };
}
function M1() {
  return (e) => Z(() => [e.getPreFilteredRowModel(), e.getState().columnFilters, e.getState().globalFilter], (t, n, r) => {
    if (!t.rows.length || !(n != null && n.length) && !r) {
      for (let m = 0; m < t.flatRows.length; m++)
        t.flatRows[m].columnFilters = {}, t.flatRows[m].columnFiltersMeta = {};
      return t;
    }
    const o = [], s = [];
    (n ?? []).forEach((m) => {
      var d;
      const g = e.getColumn(m.id);
      if (!g)
        return;
      const x = g.getFilterFn();
      x && o.push({
        id: m.id,
        filterFn: x,
        resolvedValue: (d = x.resolveFilterValue == null ? void 0 : x.resolveFilterValue(m.value)) != null ? d : m.value
      });
    });
    const l = (n ?? []).map((m) => m.id), a = e.getGlobalFilterFn(), c = e.getAllLeafColumns().filter((m) => m.getCanGlobalFilter());
    r && a && c.length && (l.push("__global__"), c.forEach((m) => {
      var d;
      s.push({
        id: m.id,
        filterFn: a,
        resolvedValue: (d = a.resolveFilterValue == null ? void 0 : a.resolveFilterValue(r)) != null ? d : r
      });
    }));
    let u, p;
    for (let m = 0; m < t.flatRows.length; m++) {
      const d = t.flatRows[m];
      if (d.columnFilters = {}, o.length)
        for (let g = 0; g < o.length; g++) {
          u = o[g];
          const x = u.id;
          d.columnFilters[x] = u.filterFn(d, x, u.resolvedValue, (j) => {
            d.columnFiltersMeta[x] = j;
          });
        }
      if (s.length) {
        for (let g = 0; g < s.length; g++) {
          p = s[g];
          const x = p.id;
          if (p.filterFn(d, x, p.resolvedValue, (j) => {
            d.columnFiltersMeta[x] = j;
          })) {
            d.columnFilters.__global__ = !0;
            break;
          }
        }
        d.columnFilters.__global__ !== !0 && (d.columnFilters.__global__ = !1);
      }
    }
    const f = (m) => {
      for (let d = 0; d < l.length; d++)
        if (m.columnFilters[l[d]] === !1)
          return !1;
      return !0;
    };
    return I1(t.rows, f, e);
  }, J(e.options, "debugTable", "getFilteredRowModel", () => e._autoResetPageIndex()));
}
function F1(e) {
  return (t) => Z(() => [t.getState().pagination, t.getPrePaginationRowModel(), t.options.paginateExpandedRows ? void 0 : t.getState().expanded], (n, r) => {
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
    const u = o * s, p = u + o;
    l = l.slice(u, p);
    let f;
    t.options.paginateExpandedRows ? f = {
      rows: l,
      flatRows: a,
      rowsById: c
    } : f = _1({
      rows: l,
      flatRows: a,
      rowsById: c
    }), f.flatRows = [];
    const m = (d) => {
      f.flatRows.push(d), d.subRows.length && d.subRows.forEach(m);
    };
    return f.rows.forEach(m), f;
  }, J(t.options, "debugTable"));
}
function A1() {
  return (e) => Z(() => [e.getState().sorting, e.getPreSortedRowModel()], (t, n) => {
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
      const u = c.map((p) => ({
        ...p
      }));
      return u.sort((p, f) => {
        for (let d = 0; d < s.length; d += 1) {
          var m;
          const g = s[d], x = l[g.id], j = x.sortUndefined, v = (m = g == null ? void 0 : g.desc) != null ? m : !1;
          let y = 0;
          if (j) {
            const w = p.getValue(g.id), b = f.getValue(g.id), C = w === void 0, E = b === void 0;
            if (C || E) {
              if (j === "first") return C ? -1 : 1;
              if (j === "last") return C ? 1 : -1;
              y = C && E ? 0 : C ? j : -j;
            }
          }
          if (y === 0 && (y = x.sortingFn(p, f, g.id)), y !== 0)
            return v && (y *= -1), x.invertSorting && (y *= -1), y;
        }
        return p.index - f.index;
      }), u.forEach((p) => {
        var f;
        o.push(p), (f = p.subRows) != null && f.length && (p.subRows = a(p.subRows));
      }), u;
    };
    return {
      rows: a(n.rows),
      flatRows: o,
      rowsById: n.rowsById
    };
  }, J(e.options, "debugTable", "getSortedRowModel", () => e._autoResetPageIndex()));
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
function mu(e, t) {
  return e ? O1(e) ? /* @__PURE__ */ h.createElement(e, t) : e : null;
}
function O1(e) {
  return L1(e) || typeof e == "function" || z1(e);
}
function L1(e) {
  return typeof e == "function" && (() => {
    const t = Object.getPrototypeOf(e);
    return t.prototype && t.prototype.isReactComponent;
  })();
}
function z1(e) {
  return typeof e == "object" && typeof e.$$typeof == "symbol" && ["react.memo", "react.forward_ref"].includes(e.$$typeof.description);
}
function $1(e) {
  const t = {
    state: {},
    // Dummy state
    onStateChange: () => {
    },
    // noop
    renderFallbackValue: null,
    ...e
  }, [n] = h.useState(() => ({
    current: N1(t)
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
function eh(e) {
  const [t, n] = h.useState([]), [r, o] = h.useState(""), [s, l] = h.useState({}), a = h.useMemo(() => {
    var m;
    return (m = e.bulkActions) != null && m.length ? [{
      id: "__select",
      enableSorting: !1,
      enableGlobalFilter: !1,
      header: ({ table: d }) => /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "checkbox",
          "aria-label": "全选本页",
          checked: d.getIsAllPageRowsSelected(),
          onChange: d.getToggleAllPageRowsSelectedHandler()
        }
      ),
      cell: ({ row: d }) => /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "checkbox",
          "aria-label": "选择行",
          disabled: !d.getCanSelect(),
          checked: d.getIsSelected(),
          onChange: d.getToggleSelectedHandler()
        }
      )
    }, ...e.columns] : e.columns;
  }, [e.columns, e.bulkActions]), c = $1({
    data: e.data,
    columns: a,
    state: { sorting: t, globalFilter: r, rowSelection: s },
    onSortingChange: n,
    onGlobalFilterChange: o,
    onRowSelectionChange: l,
    getRowId: (f) => e.getRowId(f),
    enableRowSelection: (f) => e.selectable ? e.selectable(f.original) : !0,
    getCoreRowModel: P1(),
    getSortedRowModel: A1(),
    getFilteredRowModel: M1(),
    getPaginationRowModel: F1(),
    initialState: { pagination: { pageSize: e.pageSize ?? 10 } }
  }), u = Object.keys(s).filter((f) => s[f]), p = c.getPageCount();
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-table-wrap", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "工具栏", children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          type: "search",
          value: r,
          "aria-label": e.ariaLabel + "筛选",
          placeholder: e.filterPlaceholder ?? "筛选…",
          onChange: (f) => {
            o(f.target.value), c.setPageIndex(0);
          }
        }
      ),
      (e.bulkActions ?? []).map((f) => /* @__PURE__ */ i.jsxs(
        "button",
        {
          className: "chip",
          type: "button",
          disabled: !u.length,
          onClick: () => {
            f.onRun(u), l({});
          },
          children: [
            f.label,
            u.length ? "（" + u.length + "）" : ""
          ]
        },
        f.label
      )),
      /* @__PURE__ */ i.jsxs("span", { className: "sub", children: [
        "共 ",
        c.getFilteredRowModel().rows.length,
        " 条"
      ] })
    ] }),
    c.getFilteredRowModel().rows.length ? /* @__PURE__ */ i.jsx("div", { className: "jc-table-scroll", children: /* @__PURE__ */ i.jsxs("table", { className: "jc-table", "aria-label": e.ariaLabel, children: [
      /* @__PURE__ */ i.jsx("thead", { children: c.getHeaderGroups().map((f) => /* @__PURE__ */ i.jsx("tr", { children: f.headers.map((m) => /* @__PURE__ */ i.jsx(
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
                mu(m.column.columnDef.header, m.getContext()),
                m.column.getIsSorted() === "asc" ? " ↑" : m.column.getIsSorted() === "desc" ? " ↓" : ""
              ]
            }
          ) : mu(m.column.columnDef.header, m.getContext())
        },
        m.id
      )) }, f.id)) }),
      /* @__PURE__ */ i.jsx("tbody", { children: c.getRowModel().rows.map((f) => /* @__PURE__ */ i.jsx("tr", { "aria-selected": f.getIsSelected() || void 0, children: f.getVisibleCells().map((m) => /* @__PURE__ */ i.jsx("td", { children: mu(m.column.columnDef.cell, m.getContext()) }, m.id)) }, f.id)) })
    ] }) }) : /* @__PURE__ */ i.jsx("p", { className: "sub", children: e.emptyText ?? "暂无数据。" }),
    p > 1 && /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "分页", children: [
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
        p,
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
const Ut = "\x1B[", gu = Ut + "0m", cg = Ut + "2m", V1 = Ut + "1m", ug = {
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
}, dg = {
  member: "成员",
  bot: "Bot",
  absorb: "记忆吸收",
  other: "其他"
};
function B1(e) {
  return e.map((t) => {
    const n = dg[t.cat] || dg.other, r = ug[t.cat] || ug.other, o = t.detailCount > 0 ? " · 详情 " + t.detailCount + " 项" : "";
    return {
      ansi: cg + t.ts + gu + " " + r + V1 + n + gu + " " + t.action + cg + o + gu,
      plain: t.ts + " " + n + " " + t.action + o,
      level: n
    };
  });
}
let vu = null;
function H1() {
  return vu || (vu = import(new URL("assets/log-viewer.js", document.baseURI).href)), vu;
}
let ji = null;
function CS() {
  if (!ji) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), ji = import(e + "assets/assist.js"), ji.catch(() => {
      ji = null;
    });
  }
  return ji;
}
const W1 = [
  ["general", "通用"],
  ["bot", "Bot"],
  ["perm", "权限"],
  ["vault", "保险库"],
  ["usage", "用量"]
];
function ee({ t: e }) {
  return /* @__PURE__ */ i.jsx("span", { className: "set-tag", children: e });
}
function U({ t: e, d: t, state: n, children: r }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-line", "data-state": n, children: [
    /* @__PURE__ */ i.jsxs("div", { children: [
      /* @__PURE__ */ i.jsx("b", { children: e }),
      /* @__PURE__ */ i.jsx("span", { children: t })
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "set-ctl", children: r })
  ] });
}
function pn({ id: e, summary: t, snap: n, bridge: r, defaultOpen: o, children: s }) {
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
function et({ label: e, sub: t, children: n }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
      /* @__PURE__ */ i.jsx("b", { children: e }),
      /* @__PURE__ */ i.jsx("small", { children: t })
    ] }),
    n
  ] });
}
function U1({ rows: e }) {
  const t = h.useRef(null), [n, r] = h.useState(""), o = B1(e), s = o.length + ":" + (o.length ? o[0].plain + "|" + o[o.length - 1].plain : "");
  return h.useEffect(() => {
    let l = null, a = !0;
    return H1().then((c) => {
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
function G1({ snap: e, bridge: t }) {
  var m, d, g;
  const n = e.ops, r = h.useRef(null), o = h.useRef(null), s = h.useRef(null), l = h.useRef(null), a = h.useRef(null), c = h.useRef(null), [u, p] = h.useState(!1);
  if (!e.live || !n)
    return /* @__PURE__ */ i.jsx(U, { t: "关于", d: "JARVIS 2.0 · 演示状态：单文件预览未连接后端，健康 / 备份 / 审计 / 设备连接后显示真实状态", children: /* @__PURE__ */ i.jsx(ee, { t: "演示" }) });
  const f = (x, j, v = "", y = !1) => /* @__PURE__ */ i.jsx("button", { className: "set-btn", disabled: y, onClick: () => t.onOps(x, v), children: j });
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(U, { t: "系统健康", d: n.health, state: n.healthState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.healthTag }),
      f("refresh", "刷新"),
      f(
        "ready-check",
        n.busy === "ready-check" ? "检查中…" : "就绪检查",
        "",
        n.busy === "ready-check"
      ),
      n.sidecarRestart && f(
        "sidecar-restart",
        n.busy === "sidecar-restart" ? "重启中…" : "重启双引擎",
        "",
        n.busy === "sidecar-restart"
      )
    ] }),
    n.readyDetail && /* @__PURE__ */ i.jsx(U, { t: "就绪状态", d: n.readyDetail }),
    /* @__PURE__ */ i.jsx(U, { t: "子系统", d: n.subsystems, state: n.subsystemsState, children: /* @__PURE__ */ i.jsx(ee, { t: n.subsystemsTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "排程队列", d: n.scheduler, state: n.schedulerState, children: /* @__PURE__ */ i.jsx(ee, { t: n.schedulerTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "链路追踪", d: n.tracing, state: n.tracingState, children: /* @__PURE__ */ i.jsx(ee, { t: n.tracingTag }) }),
    /* @__PURE__ */ i.jsx(
      U,
      {
        t: "告警通知",
        d: n.notify || "多渠道通知状态待读取（系统告警单通道）",
        state: n.notifyState,
        children: /* @__PURE__ */ i.jsx(ee, { t: n.notifyTag || "通知" })
      }
    ),
    /* @__PURE__ */ i.jsx(
      U,
      {
        t: "条码与 PDF",
        d: n.mediaTools || "条码解码与 PDF 页图渲染状态待读取",
        state: n.mediaToolsState,
        children: /* @__PURE__ */ i.jsx(ee, { t: n.mediaToolsTag || "媒体" })
      }
    ),
    /* @__PURE__ */ i.jsxs(U, { t: "日志", d: n.logs, state: n.logsState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.logsTag }),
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
      /* @__PURE__ */ i.jsx(ee, { t: "天" }),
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
      /* @__PURE__ */ i.jsx(ee, { t: "MiB" }),
      /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => {
        var x, j;
        return t.onOps(
          "logs-save",
          (((x = r.current) == null ? void 0 : x.value) ?? "") + ":" + (((j = o.current) == null ? void 0 : j.value) ?? "")
        );
      }, children: "保存保留" }),
      f(
        "logs-prune",
        n.busy === "logs-prune" ? "清理中…" : "立即清理",
        "",
        n.busy === "logs-prune"
      )
    ] }),
    /* @__PURE__ */ i.jsx(U, { t: "出网登记", d: n.egress, state: n.egressState, children: /* @__PURE__ */ i.jsx(ee, { t: n.egressTag }) }),
    /* @__PURE__ */ i.jsxs(U, { t: "身份账本", d: n.identity, state: n.identityState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.identityTag }),
      f(
        "identity-list",
        n.busy === "identity-list" ? "读取中…" : "看身份名单",
        "",
        n.busy === "identity-list"
      ),
      f(
        "identity-perms",
        n.busy === "identity-perms" ? "读取中…" : "看权限名单",
        "",
        n.busy === "identity-perms"
      )
    ] }),
    n.identityDetail && /* @__PURE__ */ i.jsx(U, { t: "身份名单", d: n.identityDetail }),
    n.identityPerms && /* @__PURE__ */ i.jsx(U, { t: "权限名单", d: n.identityPerms }),
    /* @__PURE__ */ i.jsxs(
      U,
      {
        t: "本地模型权重",
        d: n.localWeights || "本地权重（GGUF 等）登记/续传/校验，未装不编造（连接模型可选本地供应商）",
        state: n.localWeightsState,
        children: [
          /* @__PURE__ */ i.jsx(ee, { t: n.localWeightsTag || "权重" }),
          f(
            "local-weights-list",
            n.busy === "local-weights" ? "读取中…" : "看权重清单",
            "",
            n.busy === "local-weights"
          ),
          f("local-weights-scan", "扫描登记", "", n.busy === "local-weights"),
          f("local-weights-cleanup", "清理残留", "", n.busy === "local-weights"),
          f("local-weights-provider", "登记为本地供应商", "", n.busy === "local-weights")
        ]
      }
    ),
    n.localWeightsDetail && /* @__PURE__ */ i.jsx(U, { t: "权重清单", d: n.localWeightsDetail }),
    /* @__PURE__ */ i.jsxs(U, { t: "下载权重", d: "填下载地址与文件名（可选 sha256 校验），中断可续传，校验失败不冒充完整", children: [
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 220 },
          type: "text",
          "aria-label": "权重下载地址",
          title: "下载地址",
          ref: s,
          placeholder: "https://…/model.gguf"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 150 },
          type: "text",
          "aria-label": "权重文件名",
          title: "文件名",
          ref: l,
          placeholder: "model.gguf"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 150 },
          type: "text",
          "aria-label": "权重 sha256",
          title: "sha256（可选）",
          ref: a,
          placeholder: "sha256（可选）"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var x, j, v;
            return t.onOps("local-weights-download", JSON.stringify({
              url: ((x = s.current) == null ? void 0 : x.value) ?? "",
              filename: ((j = l.current) == null ? void 0 : j.value) ?? "",
              sha256: ((v = a.current) == null ? void 0 : v.value) ?? ""
            }));
          },
          children: "下载（续传）"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 130 },
          type: "text",
          "aria-label": "权重 ID",
          title: "权重 ID",
          ref: c,
          placeholder: "权重 ID"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var x;
            return t.onOps(
              "local-weights-verify",
              ((x = c.current) == null ? void 0 : x.value) ?? ""
            );
          },
          children: "校验"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var x;
            return t.onOps(
              "local-weights-delete",
              ((x = c.current) == null ? void 0 : x.value) ?? ""
            );
          },
          children: "删除"
        }
      )
    ] }),
    /* @__PURE__ */ i.jsx(U, { t: "插件登记", d: n.plugins, state: n.pluginsState, children: /* @__PURE__ */ i.jsx(ee, { t: n.pluginsTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "操作台舰队", d: n.fleet, state: n.fleetState, children: /* @__PURE__ */ i.jsx(ee, { t: n.fleetTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "操作台日报", d: n.daily, state: n.dailyState, children: /* @__PURE__ */ i.jsx(ee, { t: n.dailyTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "操作台待办", d: n.inbox, state: n.inboxState, children: /* @__PURE__ */ i.jsx(ee, { t: n.inboxTag }) }),
    /* @__PURE__ */ i.jsxs(U, { t: "企业知识库", d: n.kb, state: n.kbState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.kbTag }),
      f(
        "kb-expiring",
        n.busy === "kb-expiring" ? "读取中…" : "看临期文档",
        "",
        n.busy === "kb-expiring"
      ),
      f(
        "kb-docs",
        n.busy === "kb-docs" ? "读取中…" : "看文档名单",
        "",
        n.busy === "kb-docs"
      )
    ] }),
    n.kbDetail && /* @__PURE__ */ i.jsx(U, { t: "临期文档", d: n.kbDetail }),
    n.kbDocs && /* @__PURE__ */ i.jsx(U, { t: "文档名单", d: n.kbDocs }),
    /* @__PURE__ */ i.jsx(
      U,
      {
        t: "记忆图谱",
        d: n.memoryGraph || "时序图谱状态待读取（记忆分层单通道）",
        state: n.memoryGraphState,
        children: /* @__PURE__ */ i.jsx(ee, { t: n.memoryGraphTag || "图谱" })
      }
    ),
    /* @__PURE__ */ i.jsx(U, { t: "操作台账本", d: n.ledger, state: n.ledgerState, children: /* @__PURE__ */ i.jsx(ee, { t: n.ledgerTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "技能运行", d: n.skillRun, state: n.skillRunState, children: /* @__PURE__ */ i.jsx(ee, { t: n.skillRunTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "例行运行", d: n.routineRun, state: n.routineRunState, children: /* @__PURE__ */ i.jsx(ee, { t: n.routineRunTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "主动盯守", d: n.proactive, state: n.proactiveState, children: /* @__PURE__ */ i.jsx(ee, { t: n.proactiveTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "审计趋势", d: n.auditTrend, state: n.auditTrendState, children: /* @__PURE__ */ i.jsx(ee, { t: n.auditTrendTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "电脑操控", d: n.desktop, children: f(
      "desktop-status",
      n.busy === "desktop-status" ? "读取中…" : "看会话状态",
      "",
      n.busy === "desktop-status"
    ) }),
    n.desktopDetail && /* @__PURE__ */ i.jsx(U, { t: "会话状态", d: n.desktopDetail }),
    /* @__PURE__ */ i.jsx(U, { t: "关于", d: n.about, children: f("copyver", "复制版本") }),
    /* @__PURE__ */ i.jsxs(U, { t: "更新", d: n.update, state: n.updateState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.updateTag }),
      f("check", n.busy === "check" ? "检查中…" : "检查更新", "", n.busy === "check")
    ] }),
    /* @__PURE__ */ i.jsx(U, { t: "学习进化", d: n.learning, state: n.learningState, children: /* @__PURE__ */ i.jsx(ee, { t: n.learningTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "进化中心", d: n.evolution, state: n.evolutionState, children: /* @__PURE__ */ i.jsx(ee, { t: n.evolutionTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "外部协作与成本路由", d: n.federation, state: n.federationState, children: /* @__PURE__ */ i.jsx(ee, { t: n.federationTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "记忆睡眠", d: n.memorySleep, state: n.memorySleepState, children: /* @__PURE__ */ i.jsx(ee, { t: n.memorySleepTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "机会风险雷达", d: n.radar, state: n.radarState, children: /* @__PURE__ */ i.jsx(ee, { t: n.radarTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "订阅监测", d: n.rss, state: n.rssState, children: /* @__PURE__ */ i.jsx(ee, { t: n.rssTag }) }),
    /* @__PURE__ */ i.jsx(
      U,
      {
        t: "故障自愈",
        d: n.selfHeal || "网关/员工运行时/后台进程/连接器健康看护状态待读取",
        state: n.selfHealState,
        children: /* @__PURE__ */ i.jsx(ee, { t: n.selfHealTag || "看护" })
      }
    ),
    /* @__PURE__ */ i.jsx(U, { t: "多模态理解", d: n.multimodal || "图 / 屏幕 / 语音 / 视频理解状态待读取（本机识别）", state: n.multimodalState, children: /* @__PURE__ */ i.jsx(ee, { t: n.multimodalTag || "多模态" }) }),
    /* @__PURE__ */ i.jsx(U, { t: "企业邮箱", d: n.enterpriseMail || "通用邮箱（IMAP/SMTP）状态待读取", state: n.enterpriseMailState, children: /* @__PURE__ */ i.jsx(ee, { t: n.enterpriseMailTag || "邮箱" }) }),
    /* @__PURE__ */ i.jsx(U, { t: "推演与孪生", d: n.twin, state: n.twinState, children: /* @__PURE__ */ i.jsx(ee, { t: n.twinTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "迁移与投递", d: n.beSuggestC, state: n.beSuggestCState, children: /* @__PURE__ */ i.jsx(ee, { t: n.beSuggestCTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "自我安检", d: n.redteam, state: n.redteamState, children: /* @__PURE__ */ i.jsx(ee, { t: n.redteamTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "黄金回归", d: n.golden, state: n.goldenState, children: /* @__PURE__ */ i.jsx(ee, { t: n.goldenTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "备份清单", d: n.backupSnap, state: n.backupSnapState, children: /* @__PURE__ */ i.jsx(ee, { t: n.backupSnapTag }) }),
    /* @__PURE__ */ i.jsx(U, { t: "浏览器与同步加密", d: n.browserSync, state: n.browserSyncState, children: /* @__PURE__ */ i.jsx(ee, { t: n.browserSyncTag }) }),
    /* @__PURE__ */ i.jsxs(U, { t: "备份", d: n.backup, children: [
      f("backup", "立即备份"),
      f("drill", "恢复演练")
    ] }),
    n.backups.map((x) => /* @__PURE__ */ i.jsx(U, { t: "备份 " + x.id, d: x.label, children: n.confirm === "restore:" + x.id ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      f("restore", "确认恢复", x.id),
      f("cancel", "取消")
    ] }) : f("restore-ask", "恢复", x.id) }, x.id)),
    /* @__PURE__ */ i.jsxs(U, { t: "设备", d: n.devices, children: [
      f("pair", "生成配对码"),
      n.pair && /* @__PURE__ */ i.jsx(ee, { t: "配对码 " + n.pair })
    ] }),
    n.revokes.map((x) => /* @__PURE__ */ i.jsx(U, { t: "撤销 " + x.name, d: "撤销后该设备立即失效", children: n.confirm === "revoke:" + x.id ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      f("revoke", "确认撤销", x.id),
      f("cancel", "取消")
    ] }) : f("revoke-ask", "撤销", x.id) }, x.id)),
    /* @__PURE__ */ i.jsxs(U, { t: "审计记录", d: n.audit, state: n.auditState, children: [
      /* @__PURE__ */ i.jsx(ee, { t: n.auditTag }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "set-btn",
          "aria-expanded": u,
          onClick: () => p(!u),
          children: u ? "收起日志" : "查看日志"
        }
      ),
      f("refresh", "刷新")
    ] }),
    (n.auditRows || []).length > 0 && /* @__PURE__ */ i.jsx(
      eh,
      {
        ariaLabel: "审计记录表",
        data: n.auditRows,
        getRowId: (x) => x.id,
        filterPlaceholder: "筛选审计动作…",
        pageSize: 5,
        columns: [
          { accessorKey: "at", header: "时间" },
          { accessorKey: "category", header: "类别" },
          { accessorKey: "action", header: "动作" }
        ]
      }
    ),
    u && /* @__PURE__ */ i.jsx(U1, { rows: n.auditLines || [] }),
    /* @__PURE__ */ i.jsx(U, { t: "诊断包", d: "导出日志与版本信息，自动剔除密钥", children: f("diag", "导出诊断包") }),
    !n.backendD || !n.backendD.loaded ? /* @__PURE__ */ i.jsx(
      U,
      {
        t: "后端能力",
        d: (m = n.backendD) != null && m.error ? "五项状态读取失败：" + n.backendD.error : "正在读取文档生成 / 语音 / 数据留存与删除 / 成本异常 / 故障自愈演练状态…",
        state: (d = n.backendD) != null && d.error ? "error" : "loading",
        children: /* @__PURE__ */ i.jsx(ee, { t: (g = n.backendD) != null && g.error ? "读取失败" : "读取中" })
      }
    ) : n.backendD.items.map((x) => {
      const j = {
        ready: "就绪",
        degraded: "需关注",
        unavailable: "未就绪",
        not_configured: "未配置",
        not_run: "未运行",
        error: "读取失败"
      }, v = x.tier === "ready" ? "ok" : x.tier === "error" ? "error" : "warning", y = x.count === null ? "计数读不到" : x.count + x.countLabel;
      return /* @__PURE__ */ i.jsxs(
        U,
        {
          t: x.label,
          d: y + " · " + x.detail,
          state: v,
          children: [
            /* @__PURE__ */ i.jsx(ee, { t: j[x.tier] || x.tier }),
            x.id === "chaos_drill" && f(
              "chaos-drill",
              n.busy === "chaos-drill" ? "演练中…" : "运行隔离演练",
              "",
              n.busy === "chaos-drill"
            )
          ]
        },
        x.id
      );
    }),
    n.err && /* @__PURE__ */ i.jsx(U, { t: "提示", d: n.err })
  ] });
}
function K1({ snap: e, bridge: t }) {
  const n = e.legacy, [r, o] = h.useState({});
  if (!n) return null;
  const s = "未归属记忆认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ i.jsx(
    pn,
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
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(An, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
                        te,
                        {
                          className: "set-sel",
                          "aria-label": "认领到的空间",
                          disabled: !n.spaces.length || c,
                          value: r[a] ?? ((u = n.spaces[0]) == null ? void 0 : u.spaceId) ?? "",
                          onValueChange: (p) => o({ ...r, [a]: p }),
                          searchable: !0,
                          children: n.spaces.map((p) => /* @__PURE__ */ i.jsx("option", { value: p.spaceId, children: p.name }, p.spaceId))
                        }
                      )
                    ] }),
                    /* @__PURE__ */ i.jsx(
                      "button",
                      {
                        className: "chip",
                        disabled: c || !n.spaces.length,
                        onClick: () => {
                          var p;
                          return t.onLegacy(
                            "claim",
                            l.kind,
                            l.id,
                            r[a] ?? ((p = n.spaces[0]) == null ? void 0 : p.spaceId) ?? ""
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
        ] }) : /* @__PURE__ */ i.jsx(Oe, { text: "暂无待认领记忆。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onLegacy("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属记忆。" }) })
    }
  );
}
function X1({ snap: e, bridge: t }) {
  const n = e.exportClaim, [r, o] = h.useState({});
  if (!n) return null;
  const s = "未归属目标/员工认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ i.jsx(
    pn,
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
        ) : n.loading || !n.loaded ? /* @__PURE__ */ i.jsx(An, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ i.jsx(i.Fragment, { children: n.items.map((l) => {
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
                      te,
                      {
                        className: "set-sel",
                        "aria-label": "认领给的账号",
                        disabled: !n.accounts.length || c,
                        value: r[a] ?? ((u = n.accounts[0]) == null ? void 0 : u.principal) ?? "",
                        onValueChange: (p) => o({ ...r, [a]: p }),
                        searchable: !0,
                        children: n.accounts.map((p) => /* @__PURE__ */ i.jsx("option", { value: p.principal, children: p.principal }, p.principal))
                      }
                    )
                  ] }),
                  /* @__PURE__ */ i.jsx(
                    "button",
                    {
                      className: "chip",
                      disabled: c || !n.accounts.length,
                      onClick: () => {
                        var p;
                        return t.onExportClaim(
                          "claim",
                          l.kind,
                          l.id,
                          r[a] ?? ((p = n.accounts[0]) == null ? void 0 : p.principal) ?? ""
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
        }) }) : /* @__PURE__ */ i.jsx(Oe, { text: "暂无待认领目标/员工。" }),
        /* @__PURE__ */ i.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onExportClaim("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属目标/员工。" }) })
    }
  );
}
const Y1 = {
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
function fl({ group: e, snap: t, bridge: n }) {
  const r = t.p35, [o, s] = h.useState(""), [l, a] = h.useState("");
  if (!r) return null;
  const c = r[e], u = Y1[e], p = (m) => c.kind === m && c.text ? /* @__PURE__ */ i.jsx("p", { className: "sub p35-note", role: "status", children: c.text }) : null, f = (m, d = "查看", g = "") => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: !!c.busy,
      "aria-expanded": c.kind === m && !!c.text,
      onClick: () => n.onP35(e, m, g),
      children: c.busy === m ? "读取中…" : d
    }
  );
  return /* @__PURE__ */ i.jsx(pn, { id: "p35" + e, summary: u.title, snap: t, bridge: n, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    u.rows.map(([m, d, g]) => /* @__PURE__ */ i.jsxs(Q.Fragment, { children: [
      /* @__PURE__ */ i.jsx(et, { label: d, sub: g, children: f(m) }),
      p(m)
    ] }, m)),
    e === "a" && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs(et, { label: "验证交付清单", sub: "按任务编号查看交付验证项", children: [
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
        f("verification", "查看", o)
      ] }),
      p("verification")
    ] }),
    e === "d" && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsxs(et, { label: "全局搜索", sub: "员工/会话/文件/记忆四源真搜索，单源失败明示（历史/收藏/快捷键为本机，未做）", children: [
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
        f("search", "搜索", l)
      ] }),
      p("search"),
      /* @__PURE__ */ i.jsx(et, { label: "主机健康", sub: "CPU/内存/磁盘/网关真测量（测量不可用显示 —，不伪造数值）", children: f("health") }),
      p("health"),
      /* @__PURE__ */ i.jsx(et, { label: "桌面版下载", sub: "无后端契约，纯外链（网页端入口；桌面壳/手机端隐藏未做）", children: r.desktop && /* @__PURE__ */ i.jsx("a", { className: "chip", href: r.desktop.url, target: "_blank", rel: "noreferrer", children: r.desktop.label }) }),
      /* @__PURE__ */ i.jsx(et, { label: "设置聚合", sub: "通知/日期格式/字体/快捷键为本机偏好，无后端同步；版本真查看", children: f("e6") }),
      p("e6")
    ] })
  ] }) });
}
function fg({ group: e, snap: t, bridge: n }) {
  const r = t.ops35, [o, s] = h.useState((r == null ? void 0 : r.forms) ?? {}), [l, a] = h.useState({}), [c, u] = h.useState(null), p = h.useRef((r == null ? void 0 : r.forms) ?? {});
  if (h.useEffect(() => {
    if (!r) return;
    const k = p.current;
    p.current = r.forms, s((S) => {
      let M = S;
      for (const N of Object.keys(r.forms))
        k[N] !== r.forms[N] && S[N] !== r.forms[N] && (M = { ...M, [N]: r.forms[N] });
      return M;
    });
  }, [r]), !r) return null;
  const f = !!r.busy, m = (k, S, M) => {
    const N = n.onP35Ops({ act: k, kind: S, idx: M, forms: o, secrets: l, file: c }), T = () => {
      a({}), u(null);
    };
    N && typeof N.finally == "function" ? N.finally(T) : T();
  }, d = (k, S, M, N) => /* @__PURE__ */ i.jsx(
    "button",
    {
      className: "chip",
      disabled: f,
      onClick: () => m(S, M, N),
      children: k
    }
  ), g = (k, S, M = 220) => /* @__PURE__ */ i.jsx(
    "input",
    {
      "data-p35e": k,
      "aria-label": S,
      placeholder: S,
      value: o[k] ?? "",
      style: { maxWidth: M },
      onChange: (N) => s({ ...o, [k]: N.target.value })
    }
  ), x = (k, S, M = 200) => /* @__PURE__ */ i.jsx(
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
  }, children: k }), v = (k, S, M, N = !1) => /* @__PURE__ */ i.jsx(et, { label: k, sub: S, children: d("刷新列表", N ? "fload" : "load", M) }), y = (k, S, M) => /* @__PURE__ */ i.jsx(et, { label: k, sub: S, children: j(M) }), w = (k, S) => {
    const M = r.lists[k];
    return M ? M.length ? M.map((N, T) => /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
      /* @__PURE__ */ i.jsx("div", { className: "tx", children: /* @__PURE__ */ i.jsx("b", { children: N.label }) }),
      j(S(N, T))
    ] }, k + T)) : /* @__PURE__ */ i.jsx(Oe, { text: "（暂无）" }) : null;
  }, b = r.text ? /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: r.text }) : null, C = r.live ? null : /* @__PURE__ */ i.jsx("p", { className: "sub", children: "原型模式未连接后端：下面的操作按钮点了只会明示未连接， 不会假装成功；连接后端后全部走真接口，危险动作二次/双确认， 凭据输入不留存。" });
  if (e === "e")
    return /* @__PURE__ */ i.jsx(
      pn,
      {
        id: "p35e",
        snap: t,
        bridge: n,
        summary: "可操作 · 提醒/例行/通知/反馈/备份/治理/技能/搜索/共享话题/保险库/连接",
        children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
          C,
          v("提醒", "一句话新建（按后端时区解析），列表可删除", "reminders"),
          y("新建提醒", "例如：明天下午3点提醒我开会", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            g("reminderText", "明天下午3点提醒我开会"),
            d("新建提醒", "do", "reminder-create")
          ] })),
          w("reminders", (k, S) => d("删除", "act", "reminders-delete", S)),
          v("例行程序", "启停/手动跑/跳过下次/删除；新建/改名/运行记录在下一卡", "routines"),
          y("全部例行", r.routinesPausedAll ? "当前全部暂停中" : "暂停后例行不自动执行", /* @__PURE__ */ i.jsx(i.Fragment, { children: d(r.routinesPausedAll ? "恢复全部" : "暂停全部", "do", "routines-pause-all") })),
          w("routines", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            d(k.enabled ? "停用" : "启用", "act", "routines-toggle", S),
            d("手动跑", "act", "routines-run", S),
            d("跳过下次", "act", "routines-skip", S),
            d("删除", "act", "routines-delete", S)
          ] })),
          v("通知", "确认/全部确认/删除", "notices"),
          y(
            "全部通知",
            "一键确认全部未确认通知",
            d("全部确认", "do", "notices-ack-all")
          ),
          w("notices", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            !k.acked && d("确认", "act", "notices-ack", S),
            d("删除", "act", "notices-delete", S)
          ] })),
          v("收件箱", "消息列表标已读", "inbox"),
          w("inbox", (k, S) => d("标已读", "act", "inbox-read", S)),
          v("反馈与支持", "提交反馈生成后端工单，工单可关闭", "tickets"),
          y("提交反馈", "主题必填，内容可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            g("fbSubject", "反馈主题", 160),
            g("fbBody", "反馈内容", 200),
            d("提交反馈", "do", "feedback")
          ] })),
          w("tickets", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            d("看详情", "act", "tickets-detail", S),
            k.status !== "closed" && d("关闭", "act", "tickets-close", S)
          ] })),
          y("备份与恢复", "立即备份；恢复最近备份双确认（回退后端数据）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            d("查看状态", "load", "backup"),
            d("立即备份", "do", "backup-run"),
            d("恢复最近备份", "do", "backup-restore")
          ] })),
          y(
            "时区同步到后端",
            "把本机时区选择（" + r.tzLabel + "）写入后端，提醒/例行按它走",
            d("同步时区", "do", "timezone-sync")
          ),
          y(
            "每日摘要 / 成本路由",
            "账号级开关（只影响自己）：点按即按后端当前状态取反并回读确认",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              d("每日摘要开关", "do", "digest-toggle"),
              d("成本路由开关", "do", "cost-routing-toggle")
            ] })
          ),
          y(
            "权限试算",
            "只读判定能不能做（不建审批单）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              g("permAgent", "员工编号", 110),
              g("permCategory", "类别如filesystem", 135),
              g("permAction", "动作如read", 95),
              d("试算权限", "do", "perm-evaluate")
            ] })
          ),
          y(
            "成员邮箱检查",
            "拼写与允许域名（只建议、不阻断）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              g("memberEmail", "成员邮箱", 160),
              g("memberDomains", "允许域名逗号分隔可空", 160),
              d("检查邮箱", "do", "member-email-check")
            ] })
          ),
          y(
            "按任务用量",
            "当前空间任务用量全量（前50，未定价费用标未知）",
            /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
              g("usageDays", "天数可空如30", 110),
              d("看任务用量", "do", "usage-by-task")
            ] })
          ),
          w("usageTasks", () => null),
          y(
            "吉祥物状态快照",
            "一次性读后端真实状态（只看得见自己账号下的员工）",
            d("看状态快照", "do", "avatar-snapshot")
          ),
          w("avatarStates", () => null),
          y("治理", "全局暂停/恢复；紧急停止双确认，解除需确认", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            d("查看状态", "load", "governance"),
            d("全局暂停", "do", "gov-pause"),
            d("恢复执行", "do", "gov-resume"),
            d("紧急停止", "do", "gov-estop"),
            d("解除急停", "do", "gov-estop-clear")
          ] })),
          v("能力中心（技能）", "启停真开关；高危/风险未知启用须确认并复述风险档位", "skills"),
          w("skills", (k, S) => d(k.enabled ? "停用" : "启用", "act", "skills-toggle", S)),
          y("记忆 / 知识 / 文件搜索", "三源真搜索，单源失败明示；记忆与知识结果可删除", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            g("searchQ", "搜索词", 160),
            d("三源搜索", "do", "search")
          ] })),
          w("memory", (k, S) => d("遗忘", "act", "memory-delete", S)),
          w("knowledge", (k, S) => d("删除", "act", "knowledge-delete", S)),
          w("files", () => null),
          v("共享话题", "新建（参与员工逗号分隔）/以参与者身份发言", "shared"),
          y("新建话题", "标题可空，参与员工必填", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            g("sharedTitle", "话题标题", 140),
            g("sharedBots", "参与员工，逗号分隔", 180),
            d("新建话题", "do", "shared-create")
          ] })),
          y("发言", "填发言员工（须为参与者）与内容，再点话题行的发言", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            g("sharedBot", "发言员工", 120),
            g("sharedText", "发言内容", 200)
          ] })),
          w("shared", (k, S) => d("发言", "act", "shared-send", S)),
          y("后端保险库", "锁定需确认；解锁/条目增删/生成密码在下一卡，完整凭据不在此显示", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            d("查看状态", "load", "vault"),
            d("锁定保险库", "do", "vault-lock")
          ] })),
          v("连接中心", "已连接服务可撤销授权（二次确认）；OAuth/token 连接表单在下一卡", "connections"),
          w("connections", (k, S) => k.connected ? d("撤销连接", "act", "connections-revoke", S) : null),
          /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "剩余项已在下一卡「可操作二」逐项真接（例行新建/白名单/自改批准/ 我的数据删除与下载/保险库条目/连接表单）；E6 本机偏好无后端契约， 仅本机。" }),
          b
        ] })
      }
    );
  const E = [.../* @__PURE__ */ new Set([...r.searchFavs, ...r.searchHistory])];
  return /* @__PURE__ */ i.jsx(
    pn,
    {
      id: "p35f",
      snap: t,
      bridge: n,
      summary: "可操作二 · 例行新建/验证打勾/交接/技能绑定导入/白名单/ops锁预算/自改批准/我的数据/保险库条目/连接表单/全局搜索",
      children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
        C,
        y("新建例行", "名字+时间（自然语言）+要做的事；列表行可改名/看运行记录（先在上一卡刷新例行列表）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("routineName", "例行名字", 140),
          g("routineWhen", "每天早上8点", 140),
          g("routineAction", "要做的事", 200),
          d("新建例行", "fdo", "routine-create")
        ] })),
        y(
          "例行改名/记录",
          "填新名字后点例行行的改名（例行行在上一卡，此处按刷新顺序操作前 8 条）",
          g("routineNewName", "新名字", 140)
        ),
        w("routines", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("改名", "fact", "routines-rename", S),
          d("运行记录", "fact", "routines-runs", S)
        ] })),
        y("验证清单逐条打勾", "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("verRunId", "任务编号", 180),
          d("读取清单", "fdo", "verification-load")
        ] })),
        w("verItems", (k, S) => k.status === "pending" ? d("打勾", "fact", "verItems-check", S) : null),
        y(
          "共享话题交接",
          "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
          g("sharedHandoffTo", "交接给员工", 140)
        ),
        w("shared", (k, S) => d("交接", "fact", "shared-handoff", S)),
        y("技能绑定/解绑/导入", "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("skillEmp", "员工名", 130),
          d("查绑定", "fload", "bindings"),
          g("skillBindId", "技能编号", 130),
          d("查技能绑定", "fdo", "skill-bindings"),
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
          d("导入技能", "fdo", "skill-import")
        ] })),
        w("skills", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("绑定", "fact", "skills-bind", S),
          d("解绑", "fact", "skills-unbind", S)
        ] })),
        w("bindings", () => null),
        y("主机命令白名单", "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("刷新列表", "fload", "allowlist"),
          g("allowId", "条目id如git-status", 150),
          g("allowProgram", "程序如git", 110),
          g("allowSubs", "子命令如status,pull", 150),
          g("allowDesc", "说明", 120),
          d("新增条目", "fdo", "allowlist-add"),
          g("allowVersion", "旧版本名", 150),
          d("回滚", "fdo", "allowlist-rollback")
        ] })),
        w("allowlist", (k, S) => d("删除", "fact", "allowlist-delete", S)),
        y("操作台锁", r.lockText || "先刷新ops读锁状态；未设密码不能锁定", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("刷新ops", "fload", "ops"),
          d("锁定操作台", "fdo", "ops-lock"),
          x("opsUnlockPw", "解锁密码", 150),
          d("解锁", "fdo", "ops-unlock")
        ] })),
        y("设锁密码", "改/解除先填当前密码", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("opsCurrentPw", "当前锁密码", 150),
          x("opsNewPw", "新锁密码（至少6位）", 150),
          x("opsNewPw2", "再输一次新密码", 150),
          d("设锁/改密码", "fdo", "ops-set-password"),
          d("解除锁密码", "fdo", "ops-clear-password")
        ] })),
        y("预算/控制", "成本真读；预算超限派活被挡", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("budgetEmp", "员工名/ID", 130),
          g("budgetCost", "费用上限", 110),
          d("设置预算", "fdo", "ops-budget"),
          g("opsControlAction", "pause/resume", 120),
          d("执行控制", "fdo", "ops-control")
        ] })),
        y("余额告警设置", "到上限比例时告警，只告警不自动充值", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("balanceProvider", "余额告警供应商", 130),
          g("balanceCap", "花费上限", 100),
          g("balanceRatio", "告警比例%（0-100）", 130),
          d("设置余额告警", "fdo", "ops-balance")
        ] })),
        y("治理认领/工具名单", "认领真读；工具授予/撤销确认后真触发", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("查认领", "fload", "claims"),
          g("govBot", "员工标识", 130),
          g("govTool", "工具名", 130),
          d("查工具名单", "fdo", "gov-tool-list"),
          d("授予工具", "fdo", "gov-tool-grant"),
          d("撤销工具", "fdo", "gov-tool-revoke")
        ] })),
        w("claims", () => null),
        y(
          "自改批准链",
          "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
          d("刷新提案", "fload", "selfmod")
        ),
        w("selfmod", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("详情", "fact", "selfmod-detail", S),
          d("确认副本测试", "fact", "selfmod-test", S),
          d("确认合入", "fact", "selfmod-promote", S),
          d("回滚", "fact", "selfmod-rollback", S)
        ] })),
        r.diffText ? /* @__PURE__ */ i.jsx(
          q1,
          {
            title: r.diffTitle || "自改提案 diff",
            text: r.diffText
          }
        ) : null,
        y("我的数据导出/下载", "ZIP/JSON/会话/账本CSV/记忆均为后端真数据下载", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("下载ZIP", "fdo", "mydata-export-zip"),
          d("下载JSON", "fdo", "mydata-export-json"),
          d("导出会话", "fdo", "chat-export"),
          d("账本CSV", "fdo", "ledger-export"),
          d("导出记忆", "fdo", "memory-export"),
          d("记忆分层", "fload", "memoryInfo"),
          d("记忆决定", "fload", "memoryDecisions")
        ] })),
        y("删除我的数据（两段）", "先预览（不删除），再打字+双确认才真删；建议先导出备份", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("删除预览", "fdo", "mydata-delete-preview"),
          g("mydataDeleteType", "打字：删除我的数据", 170),
          d("删除我的数据", "fdo", "mydata-delete")
        ] })),
        y("备份迁移包", "口令只发后端不留存，导出文件下载到本机", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("bundlePass", "迁移包口令"),
          d("导出迁移包", "fdo", "backup-bundle")
        ] })),
        y("后端保险库条目", "解锁确认；新增登录条目密码只发后端、归属空间右侧选择（不选=所有空间都能用）；生成密码一次显示可清除；强度只评分不保存", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Yd, { snap: r.vaultPick }),
          d("解锁保险库", "fdo", "vault-unlock"),
          d("刷新条目", "fload", "vaultEntries"),
          g("vaultLabel", "条目名称", 130),
          g("vaultUser", "用户名", 130),
          x("vaultEntryPw", "条目密码"),
          d("新增条目", "fdo", "vault-entry-add"),
          d("生成强密码", "fdo", "vault-generate"),
          x("vaultStrengthPw", "测强度的密码"),
          d("测强度", "fdo", "vault-strength"),
          d("掩码导出", "fdo", "vault-export-masked")
        ] })),
        r.secretShown ? y(
          "刚生成的密码（一次显示）",
          "用完立即清除；不存本机、不进日志",
          /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx("code", { children: r.secretShown }),
            d("清除显示", "secret-clear", "")
          ] })
        ) : null,
        w("vaultEntries", (k, S) => d("删除", "fact", "vaultEntries-delete", S)),
        y(
          "连接表单",
          "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
          g("connVisibleBots", "可见员工，逗号分隔", 180)
        ),
        w("connections", (k, S) => /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          d("详情", "fact", "connections-detail", S),
          d("设可见员工", "fact", "connections-visible", S),
          d("OAuth连接", "fact", "connections-oauth", S)
        ] })),
        y("连接 Notion", "凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx(Yd, { snap: r.connPick }),
          x("notionToken", "Notion 令牌（只写不回显）"),
          d("连Notion", "fdo", "conn-notion")
        ] })),
        y("连接 Slack", "令牌与签名密钥只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          x("slackToken", "Slack 机器人令牌"),
          x("slackSecret", "Slack 签名密钥"),
          d("连 Slack", "fdo", "conn-slack")
        ] })),
        y("连接 WordPress", "应用密码只写不回显", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("wpSite", "WordPress 站点地址"),
          g("wpUser", "WordPress 用户名"),
          x("wpAppPw", "WordPress 应用密码"),
          d("连 WordPress", "fdo", "conn-wordpress")
        ] })),
        y(
          "工单状态",
          "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
          g("ticketStatus", "in_progress", 130)
        ),
        w("tickets", (k, S) => d("设状态", "fact", "tickets-status", S)),
        y(
          "运行概况真读",
          "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
          d("读取概况", "fload", "overview")
        ),
        y("全局搜索（历史/收藏本机）", "员工/会话/文件/记忆四源真搜索；历史与收藏只存本浏览器", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          g("globalQ", "全局搜索词", 160),
          /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: f, onClick: () => {
            const k = (o.globalQ ?? "").trim();
            k && s({ ...o, globalQ: k }), m("fdo", "global-search");
          }, children: "执行搜索" })
        ] })),
        E.length ? /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ i.jsx("b", { children: "搜索历史/收藏（本机）" }),
            /* @__PURE__ */ i.jsx("small", { children: E.map((k) => k + (r.searchFavs.includes(k) ? " ★" : "")).join("、") })
          ] }),
          j(E.slice(0, 6).map((k) => /* @__PURE__ */ i.jsxs(Q.Fragment, { children: [
            /* @__PURE__ */ i.jsxs("button", { className: "chip", disabled: f, onClick: () => {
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
            d(r.searchFavs.includes(k) ? "取消收藏" : "收藏", "fav", k)
          ] }, k)))
        ] }) : null,
        /* @__PURE__ */ i.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ i.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ i.jsx("b", { children: "主机健康（常驻轮询）" }),
            /* @__PURE__ */ i.jsx("small", { className: "p35f-health", children: r.healthText })
          ] }),
          d("立即刷新", "health", "")
        ] }),
        /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "仍未在此做（明示不造假）：E6 本机偏好与桌面下载外链（无后端契约，仅本机/ 外链）；时区改选已自动同步后端（失败会明示）。保险库卡/ 联系人表单与条目编辑在保险库页、例行分享/导入在工作页 定时任务、订阅 OAuth 授权后自动回本页完成。" }),
        b
      ] })
    }
  );
}
function q1({ title: e, text: t }) {
  const [n, r] = h.useState(null), [o, s] = h.useState(!1);
  h.useEffect(() => {
    let a = !1;
    return r(null), s(!1), CS().then((c) => {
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
      /* @__PURE__ */ i.jsx("pre", { style: { overflowX: "auto", margin: 0 }, children: a.hunks.map((u, p) => /* @__PURE__ */ i.jsxs("span", { children: [
        /* @__PURE__ */ i.jsx("span", { style: { display: "block", opacity: 0.65 }, children: u.header }),
        u.lines.map((f, m) => /* @__PURE__ */ i.jsx("span", { style: l(f.kind), children: (f.kind === "add" ? "+" : f.kind === "del" ? "-" : " ") + f.text }, m))
      ] }, p)) })
    ] }, c)) : /* @__PURE__ */ i.jsx("small", { children: "后端未返回 diff 内容。" }) : /* @__PURE__ */ i.jsx("small", { role: "status", children: "diff 解析中…" })
  ] }) });
}
function Q1({ code: e }) {
  const [t, n] = h.useState(""), [r, o] = h.useState(!1);
  return h.useEffect(() => {
    let s = !1;
    return n(""), o(!1), CS().then((l) => {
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
function Z1({ snap: e, bridge: t }) {
  const n = e.pair;
  if (!n) return null;
  const r = !!n.busy;
  return /* @__PURE__ */ i.jsx(pn, { id: "pair", summary: "手机与设备配对", snap: e, bridge: t, children: /* @__PURE__ */ i.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    n.code ? /* @__PURE__ */ i.jsxs("div", { className: "set-row", style: { flexWrap: "wrap", gap: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsxs("div", { className: "tx", style: { minWidth: 180 }, children: [
        /* @__PURE__ */ i.jsx("b", { style: { fontSize: "var(--fs-26)", letterSpacing: "var(--spx-6)", fontVariantNumeric: "tabular-nums" }, children: n.code }),
        /* @__PURE__ */ i.jsxs("small", { children: [
          "一次性配对码，约 ",
          n.codeMins,
          " 分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。"
        ] })
      ] }),
      /* @__PURE__ */ i.jsx(Q1, { code: n.code }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          className: "chip",
          disabled: r,
          onClick: () => t.onPair("gen", "", ""),
          children: "重新生成"
        }
      )
    ] }) : /* @__PURE__ */ i.jsx(et, { label: "生成配对码", sub: "8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。", children: /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        disabled: r,
        onClick: () => t.onPair("gen", "", ""),
        children: n.busy === "gen" ? "生成中…" : "生成配对码"
      }
    ) }),
    /* @__PURE__ */ i.jsx(et, { label: "输入配对码", sub: "输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。", children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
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
    n.devices === null ? n.busy === "load" ? /* @__PURE__ */ i.jsx(An, { label: "正在读取已配对设备…", rows: 2 }) : /* @__PURE__ */ i.jsx(Oe, { text: "已配对设备尚未读取。" }) : n.devices.length ? n.devices.map((o) => /* @__PURE__ */ i.jsxs(Q.Fragment, { children: [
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
        et,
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
            te,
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
    ] }, o.id)) : /* @__PURE__ */ i.jsx(Oe, { text: "暂无已配对设备。手机配对后会出现在这里，可随时撤销。" }),
    n.error && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.error }),
    /* @__PURE__ */ i.jsx(et, { label: "跨设备同步核对", sub: n.syncText, children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onPair("sync", "", ""), children: "核对同步" }) }),
    /* @__PURE__ */ i.jsx(et, { label: "刷新设备列表", sub: "撤销后该设备令牌立即失效，手机会被挡回配对页。", children: /* @__PURE__ */ i.jsx(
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
    /* @__PURE__ */ i.jsx(et, { label: "输入配对码", sub: "原型模式未连接，输入与配对按钮已禁用；连接后端后在手机或桌面输入电脑上生成的配对码。", children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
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
          te,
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
function J1({ snap: e, bridge: t }) {
  const n = e.pwa;
  return n ? /* @__PURE__ */ i.jsx(pn, { id: "pwa", summary: "安装与离线", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ i.jsx(et, { label: "安装 JARVIS 到这台设备", sub: n.installText, children: n.installed ? /* @__PURE__ */ i.jsx(ee, { t: "已安装" }) : /* @__PURE__ */ i.jsx(
      "button",
      {
        className: "chip",
        disabled: !n.installable,
        onClick: () => t.onPwa("install"),
        children: "安装"
      }
    ) }),
    /* @__PURE__ */ i.jsx(et, { label: "网络与后端健康", sub: n.netText, children: /* @__PURE__ */ i.jsxs("span", { style: { display: "flex", gap: 8, alignItems: "center" }, children: [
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
function eP({ snap: e, bridge: t }) {
  const n = e.prefs, r = (o, s) => /* @__PURE__ */ i.jsx(
    hS,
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
      /* @__PURE__ */ i.jsx(U, { t: "主题", d: "浅色为默认形态，深色为可选外观", children: /* @__PURE__ */ i.jsxs(
        te,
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
      /* @__PURE__ */ i.jsx(U, { t: "语言", d: "界面语言", children: /* @__PURE__ */ i.jsxs(
        te,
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
      /* @__PURE__ */ i.jsx(U, { t: "日期格式", d: "通知、生日等日期按此显示", children: /* @__PURE__ */ i.jsxs(
        te,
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
      /* @__PURE__ */ i.jsx(U, { t: "时区", d: "排期与提醒使用的时区", children: /* @__PURE__ */ i.jsx(
        te,
        {
          className: "set-sel",
          "aria-label": "时区",
          value: n.tz,
          onValueChange: (o) => t.onPref("jarvis-tz", o),
          children: ["America/Tijuana", "Asia/Shanghai", "Asia/Hong_Kong", "UTC"].map((o) => /* @__PURE__ */ i.jsx("option", { children: o }, o))
        }
      ) }),
      /* @__PURE__ */ i.jsx(U, { t: "界面动画", d: "减少界面动画", children: r("jarvis-reduce-motion", n.motion) }),
      /* @__PURE__ */ i.jsx(U, { t: "吉祥物全动态", d: n.perfTier === "static" ? "减少动画已生效（系统或手动），全动态不覆盖" : n.perfFull ? "已强制全动态，低配也不降帧率/阴影" : n.perfTier === "low" ? "自动分级：当前低配，只降帧率/阴影，不改形象与状态" : "自动分级：当前全动态；开启可强制全动态", children: r("jarvis-perf-full", n.perfFull) })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx("div", { className: "k", children: "通知与输入" }),
      /* @__PURE__ */ i.jsxs(U, { t: "通知提醒", d: "做完了 / 卡住了 / 要你拍板 / 预算提醒", children: [
        /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("search"), children: "搜索" }),
        /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onSimple("notify"), children: "前往通知中心 →" })
      ] }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "push" }),
      /* @__PURE__ */ i.jsx(U, { t: "回车发送", d: "输入框按回车发送消息", children: r("jarvis-enter-send", n.enterSend) }),
      /* @__PURE__ */ i.jsx(U, { t: "快捷键", d: "Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗" })
    ] }),
    /* @__PURE__ */ i.jsx(pn, { id: "point", summary: "指点聊天", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(U, { t: "键盘快捷键唤起", d: "指向屏幕内容时，无需动手即可与 Bot 对话", children: r("jarvis-point-chat", n.pointChat) }),
      /* @__PURE__ */ i.jsx(U, { t: "快捷键组合", d: "唤起后点击任意内容带入聊天框", children: /* @__PURE__ */ i.jsxs(
        te,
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
      /* @__PURE__ */ i.jsx(U, { t: "打开指点聊天时发起语音聊天", d: "唤起并点选内容后自动开始语音输入", children: r("jarvis-point-voice", n.pointVoice) }),
      /* @__PURE__ */ i.jsx(U, { t: "试一试", d: "立即打开指点聊天", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("point-open"), children: "打开" }) })
    ] }) }),
    /* @__PURE__ */ i.jsx(pn, { id: "system", summary: "系统", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(G1, { snap: e, bridge: t }),
      /* @__PURE__ */ i.jsx(U, { t: "版本更新", d: "检查新版本，只检查不自动安装", children: e.live ? /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onOps("check", ""), children: "检查更新" }) : /* @__PURE__ */ i.jsx(ee, { t: "未连接" }) }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "plugin" }),
      /* @__PURE__ */ i.jsx("div", { "data-jc-card": "file" })
    ] }) }),
    /* @__PURE__ */ i.jsx(fl, { group: "a", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fl, { group: "b", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fl, { group: "c", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fl, { group: "d", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fg, { group: "e", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(fg, { group: "f", snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(K1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(X1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(Z1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(J1, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(pn, { id: "data", summary: "数据与隐私", snap: e, bridge: t, children: /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsx(U, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
      /* @__PURE__ */ i.jsx(U, { t: "清除本机演示数据", d: "清掉本机员工名单与偏好，后端数据不受影响", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("clear-local"), children: "清除" }) })
    ] }) })
  ] });
}
function tP({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "set-wrap", children: [
    /* @__PURE__ */ i.jsx("nav", { className: "set-nav", children: W1.map(([n, r]) => /* @__PURE__ */ i.jsx(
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
      e.cur === "general" && /* @__PURE__ */ i.jsx(eP, { snap: e, bridge: t }),
      e.cur === "bot" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(U, { t: "导入 Bot", d: e.live ? "从导出文件导入员工名单到当前空间（同名跳过，不含密钥）" : "从文件导入员工名单（演示模式只存本机）", children: /* @__PURE__ */ i.jsxs("label", { className: "set-btn", children: [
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
        /* @__PURE__ */ i.jsx(U, { t: "默认模型", d: "新 Bot 使用的模型", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("models"), children: "前往连接模型 →" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "记忆范围", d: "每位 Bot 私有记忆，空间内隔离", children: /* @__PURE__ */ i.jsx(ee, { t: "私有" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "定时任务", d: "定时与重复任务", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onSimple("routines"), children: "前往定时任务 →" }) }),
        /* @__PURE__ */ i.jsx("div", { "data-jc-card": "reminder" }),
        /* @__PURE__ */ i.jsx(U, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "员工电脑", d: "在对话右侧看员工电脑画面", children: /* @__PURE__ */ i.jsx("button", { className: "set-btn", onClick: () => t.onGo("chat"), children: "查看电脑" }) })
      ] }),
      e.cur === "perm" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(U, { t: "审批", d: e.apprDesc, children: /* @__PURE__ */ i.jsx("span", { id: "apprTierIsland" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "例外名单", d: "对外发送 / 发布、付款、购买、合同、支出、API Key 始终先批准", children: /* @__PURE__ */ i.jsx(ee, { t: "恒先问" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "应用权限", d: "已连接应用的授权范围", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("apps"), children: "前往连接应用 →" }) }),
        /* @__PURE__ */ i.jsx(U, { t: "设备", d: "手机与手表等设备配对、绑定与撤销", children: /* @__PURE__ */ i.jsx(
          "button",
          {
            className: "chip",
            onClick: () => t.onSimple("devices"),
            children: "前往设备管理 →"
          }
        ) })
      ] }),
      e.cur === "vault" && /* @__PURE__ */ i.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ i.jsx(U, { t: "保险库", d: "登录信息 · 支付 · 联系信息 · 环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。", children: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onGo("vault"), children: "前往保险库 →" }) }),
        /* @__PURE__ */ i.jsx("div", { "data-jc-card": "ownQuick" })
      ] }),
      e.cur === "usage" && /* @__PURE__ */ i.jsx("div", { className: "set-card", children: /* @__PURE__ */ i.jsx("div", { id: "setUsageIsland" }) })
    ] })
  ] });
}
function oT(e, t, n) {
  return ro(e.id, /* @__PURE__ */ i.jsx(tP, { snap: t, bridge: n }));
}
var pg = !1, Ir, tf, nf, Al, Ol, kS, Ll, rf, of, sf, ES, lf, af, RS, NS;
function at() {
  if (!pg) {
    pg = !0;
    var e = navigator.userAgent, t = /(?:MSIE.(\d+\.\d+))|(?:(?:Firefox|GranParadiso|Iceweasel).(\d+\.\d+))|(?:Opera(?:.+Version.|.)(\d+\.\d+))|(?:AppleWebKit.(\d+(?:\.\d+)?))|(?:Trident\/\d+\.\d+.*rv:(\d+\.\d+))/.exec(e), n = /(Mac OS X)|(Windows)|(Linux)/.exec(e);
    if (lf = /\b(iPhone|iP[ao]d)/.exec(e), af = /\b(iP[ao]d)/.exec(e), sf = /Android/i.exec(e), RS = /FBAN\/\w+;/i.exec(e), NS = /Mobile/i.exec(e), ES = !!/Win64/.exec(e), t) {
      Ir = t[1] ? parseFloat(t[1]) : t[5] ? parseFloat(t[5]) : NaN, Ir && document && document.documentMode && (Ir = document.documentMode);
      var r = /(?:Trident\/(\d+.\d+))/.exec(e);
      kS = r ? parseFloat(r[1]) + 4 : Ir, tf = t[2] ? parseFloat(t[2]) : NaN, nf = t[3] ? parseFloat(t[3]) : NaN, Al = t[4] ? parseFloat(t[4]) : NaN, Al ? (t = /(?:Chrome\/(\d+\.\d+))/.exec(e), Ol = t && t[1] ? parseFloat(t[1]) : NaN) : Ol = NaN;
    } else
      Ir = tf = nf = Ol = Al = NaN;
    if (n) {
      if (n[1]) {
        var o = /(?:Mac OS X (\d+(?:[._]\d+)?))/.exec(e);
        Ll = o ? parseFloat(o[1].replace("_", ".")) : !0;
      } else
        Ll = !1;
      rf = !!n[2], of = !!n[3];
    } else
      Ll = rf = of = !1;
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
    return at() || Ir;
  },
  /**
   * Check if we're in Internet Explorer compatibility mode.
   *
   * @return bool true if in compatibility mode, false if
   * not compatibility mode or not ie
   */
  ieCompatibilityMode: function() {
    return at() || kS > Ir;
  },
  /**
   * Whether the browser is 64-bit IE.  Really, this is kind of weak sauce;  we
   * only need this because Skype can't handle 64-bit IE yet.  We need to remove
   * this when we don't need it -- tracked by #601957.
   */
  ie64: function() {
    return cf.ie() && ES;
  },
  /**
   *  Check if the UA is Firefox.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  firefox: function() {
    return at() || tf;
  },
  /**
   *  Check if the UA is Opera.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  opera: function() {
    return at() || nf;
  },
  /**
   *  Check if the UA is WebKit.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  webkit: function() {
    return at() || Al;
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
    return at() || Ol;
  },
  /**
   *  Check if the user is running Windows.
   *
   *  @return bool `true' if the user's OS is Windows.
   */
  windows: function() {
    return at() || rf;
  },
  /**
   *  Check if the user is running Mac OS X.
   *
   *  @return float|bool   Returns a float if a version number is detected,
   *                       otherwise true/false.
   */
  osx: function() {
    return at() || Ll;
  },
  /**
   * Check if the user is running Linux.
   *
   * @return bool `true' if the user's OS is some flavor of Linux.
   */
  linux: function() {
    return at() || of;
  },
  /**
   * Check if the user is running on an iPhone or iPod platform.
   *
   * @return bool `true' if the user is running some flavor of the
   *    iPhone OS.
   */
  iphone: function() {
    return at() || lf;
  },
  mobile: function() {
    return at() || lf || af || sf || NS;
  },
  nativeApp: function() {
    return at() || RS;
  },
  android: function() {
    return at() || sf;
  },
  ipad: function() {
    return at() || af;
  }
}, nP = cf, rP = !!(typeof window < "u" && window.document && window.document.createElement), oP = {
  canUseDOM: rP
}, iP = oP, PS = iP, _S;
PS.canUseDOM && (_S = document.implementation && document.implementation.hasFeature && // always returns true in newer browsers as per the standard.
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
function sP(e, t) {
  if (!PS.canUseDOM || t && !("addEventListener" in document))
    return !1;
  var n = "on" + e, r = n in document;
  if (!r) {
    var o = document.createElement("div");
    o.setAttribute(n, "return;"), r = typeof o[n] == "function";
  }
  return !r && _S && e === "wheel" && (r = document.implementation.hasFeature("Events.wheel", "3.0")), r;
}
var lP = sP, aP = nP, cP = lP, hg = 10, mg = 40, gg = 800;
function IS(e) {
  var t = 0, n = 0, r = 0, o = 0;
  return "detail" in e && (n = e.detail), "wheelDelta" in e && (n = -e.wheelDelta / 120), "wheelDeltaY" in e && (n = -e.wheelDeltaY / 120), "wheelDeltaX" in e && (t = -e.wheelDeltaX / 120), "axis" in e && e.axis === e.HORIZONTAL_AXIS && (t = n, n = 0), r = t * hg, o = n * hg, "deltaY" in e && (o = e.deltaY), "deltaX" in e && (r = e.deltaX), (r || o) && e.deltaMode && (e.deltaMode == 1 ? (r *= mg, o *= mg) : (r *= gg, o *= gg)), r && !t && (t = r < 1 ? -1 : 1), o && !n && (n = o < 1 ? -1 : 1), {
    spinX: t,
    spinY: n,
    pixelX: r,
    pixelY: o
  };
}
IS.getEventType = function() {
  return aP.firefox() ? "DOMMouseScroll" : cP("wheel") ? "wheel" : "mousewheel";
};
var uP = IS, dP = uP;
const fP = /* @__PURE__ */ Xg(dP);
function gs(e) {
  "@babel/helpers - typeof";
  return gs = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, gs(e);
}
function pP(e, t) {
  if (gs(e) != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (gs(r) != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function hP(e) {
  var t = pP(e, "string");
  return gs(t) == "symbol" ? t : t + "";
}
function mP(e, t, n) {
  return (t = hP(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function vg(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function ze(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? vg(Object(n), !0).forEach(function(r) {
      mP(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : vg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function gP(e, t, n, r, o, s = 0) {
  const { width: l, height: a } = qo(e, t, s), c = Math.min(l, n), u = Math.min(a, r);
  return c > u * o ? {
    width: u * o,
    height: u
  } : {
    width: c,
    height: c / o
  };
}
function vP(e) {
  return e.width > e.height ? e.width / e.naturalWidth : e.height / e.naturalHeight;
}
function bi(e, t, n, r, o = 0) {
  const { width: s, height: l } = qo(t.width, t.height, o);
  return {
    x: yg(e.x, s, n.width, r),
    y: yg(e.y, l, n.height, r)
  };
}
function yg(e, t, n, r) {
  const o = Math.abs(t * r / 2 - n / 2);
  return ac(e, -o, o);
}
function xg(e, t) {
  return Math.sqrt(Math.pow(e.y - t.y, 2) + Math.pow(e.x - t.x, 2));
}
function wg(e, t) {
  return Math.atan2(t.y - e.y, t.x - e.x) * 180 / Math.PI;
}
function yP(e, t, n, r, o, s = 0, l = !0) {
  const a = l ? xP : wP, c = qo(t.width, t.height, s), u = qo(t.naturalWidth, t.naturalHeight, s), p = {
    x: a(100, ((c.width - n.width / o) / 2 - e.x / o) / c.width * 100),
    y: a(100, ((c.height - n.height / o) / 2 - e.y / o) / c.height * 100),
    width: a(100, n.width / c.width * 100 / o),
    height: a(100, n.height / c.height * 100 / o)
  }, f = Math.round(a(u.width, p.width * u.width / 100)), m = Math.round(a(u.height, p.height * u.height / 100)), d = u.width >= u.height * r ? {
    width: Math.round(m * r),
    height: m
  } : {
    width: f,
    height: Math.round(f / r)
  };
  return {
    croppedAreaPercentages: p,
    croppedAreaPixels: ze(ze({}, d), {}, {
      x: Math.round(a(u.width - d.width, p.x * u.width / 100)),
      y: Math.round(a(u.height - d.height, p.y * u.height / 100))
    })
  };
}
function xP(e, t) {
  return Math.min(e, Math.max(0, t));
}
function wP(e, t) {
  return t;
}
function SP(e, t, n, r, o, s) {
  const l = qo(t.width, t.height, n), a = ac(r.width / l.width * (100 / e.width), o, s);
  return {
    crop: {
      x: a * l.width / 2 - r.width / 2 - l.width * a * (e.x / 100),
      y: a * l.height / 2 - r.height / 2 - l.height * a * (e.y / 100)
    },
    zoom: a
  };
}
function jP(e, t, n) {
  const r = vP(t);
  return n.height > n.width ? n.height / (e.height * r) : n.width / (e.width * r);
}
function bP(e, t, n = 0, r, o, s) {
  const l = qo(t.naturalWidth, t.naturalHeight, n), a = ac(jP(e, t, r), o, s), c = r.height > r.width ? r.height / e.height : r.width / e.width;
  return {
    crop: {
      x: ((l.width - e.width) / 2 - e.x) * c,
      y: ((l.height - e.height) / 2 - e.y) * c
    },
    zoom: a
  };
}
function Sg(e, t) {
  return {
    x: (t.x + e.x) / 2,
    y: (t.y + e.y) / 2
  };
}
function CP(e) {
  return e * Math.PI / 180;
}
function qo(e, t, n) {
  const r = CP(n);
  return {
    width: Math.abs(Math.cos(r) * e) + Math.abs(Math.sin(r) * t),
    height: Math.abs(Math.sin(r) * e) + Math.abs(Math.cos(r) * t)
  };
}
function ac(e, t, n) {
  return Math.min(Math.max(e, t), n);
}
function pl(...e) {
  return e.filter((t) => typeof t == "string" && t.length > 0).join(" ").trim();
}
var kP = `.reactEasyCrop_Container {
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
const EP = 250, RP = 1, NP = 3, PP = 1;
var cc = class Bt extends h.Component {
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
        const { crop: r, zoom: o } = SP(this.props.initialCroppedAreaPercentages, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      } else if (this.props.initialCroppedAreaPixels) {
        const { crop: r, zoom: o } = bP(this.props.initialCroppedAreaPixels, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      }
    }, this.computeSizes = ({ isResizeTriggered: n = !1 } = {}) => {
      const r = this.imageRef.current || this.videoRef.current;
      if (r && this.containerRef) {
        var o, s, l, a, c, u;
        this.containerRect = this.containerRef.getBoundingClientRect(), this.saveContainerPosition();
        const f = this.containerRect.width / this.containerRect.height, m = ((o = this.imageRef.current) === null || o === void 0 ? void 0 : o.naturalWidth) || ((s = this.videoRef.current) === null || s === void 0 ? void 0 : s.videoWidth) || 0, d = ((l = this.imageRef.current) === null || l === void 0 ? void 0 : l.naturalHeight) || ((a = this.videoRef.current) === null || a === void 0 ? void 0 : a.videoHeight) || 0, g = r.offsetWidth < m || r.offsetHeight < d, x = m / d;
        let j;
        if (g) {
          var p;
          switch ((p = this.state.mediaObjectFit) !== null && p !== void 0 ? p : this.getObjectFit()) {
            default:
            case "contain":
              j = f > x ? {
                width: this.containerRect.height * x,
                height: this.containerRect.height
              } : {
                width: this.containerRect.width,
                height: this.containerRect.width / x
              };
              break;
            case "horizontal-cover":
              j = {
                width: this.containerRect.width,
                height: this.containerRect.width / x
              };
              break;
            case "vertical-cover":
              j = {
                width: this.containerRect.height * x,
                height: this.containerRect.height
              };
              break;
          }
        } else j = {
          width: r.offsetWidth,
          height: r.offsetHeight
        };
        this.mediaSize = ze(ze({}, j), {}, {
          naturalWidth: m,
          naturalHeight: d
        }), this.props.setMediaSize && this.props.setMediaSize(this.mediaSize);
        const v = this.props.cropSize ? this.props.cropSize : gP(this.mediaSize.width, this.mediaSize.height, this.containerRect.width, this.containerRect.height, this.props.aspect, this.props.rotation);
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
      this.currentDoc && (n.preventDefault(), this.currentDoc.addEventListener("mousemove", this.onMouseMove), this.currentDoc.addEventListener("mouseup", this.onDragStopped), this.saveContainerPosition(), this.onDragStart(Bt.getMousePoint(n), "mouse"));
    }, this.onMouseMove = (n) => this.onDrag(Bt.getMousePoint(n)), this.onScroll = (n) => {
      this.currentDoc && (n.preventDefault(), this.saveContainerPosition());
    }, this.onTouchStart = (n) => {
      this.currentDoc && (this.isTouching = !0, !(this.props.onTouchRequest && !this.props.onTouchRequest(n)) && (this.currentDoc.addEventListener("touchmove", this.onTouchMove, { passive: !1 }), this.currentDoc.addEventListener("touchend", this.onDragStopped), this.saveContainerPosition(), n.touches.length === 2 ? this.onPinchStart(n) : n.touches.length === 1 && this.onDragStart(Bt.getTouchPoint(n.touches[0]), "touch")));
    }, this.onTouchMove = (n) => {
      n.preventDefault(), n.touches.length === 2 ? this.onPinchMove(n) : n.touches.length === 1 && this.onDrag(Bt.getTouchPoint(n.touches[0]));
    }, this.onGestureStart = (n) => {
      this.currentDoc && (n.preventDefault(), this.currentDoc.addEventListener("gesturechange", this.onGestureChange), this.currentDoc.addEventListener("gestureend", this.onGestureEnd), this.gestureZoomStart = this.props.zoom, this.gestureRotationStart = this.props.rotation);
    }, this.onGestureChange = (n) => {
      if (n.preventDefault(), this.isTouching) return;
      const r = Bt.getMousePoint(n), o = this.gestureZoomStart - 1 + n.scale;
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
      }, this.dragStartCrop = ze({}, this.props.crop), this.dragInteractionSource = o, (s = (l = this.props).onInteractionStart) === null || s === void 0 || s.call(l, { source: o });
    }, this.onDrag = ({ x: n, y: r }) => {
      this.currentWindow && (this.rafDragTimeout && this.currentWindow.cancelAnimationFrame(this.rafDragTimeout), this.rafDragTimeout = this.currentWindow.requestAnimationFrame(() => {
        if (!this.state.cropSize || n === void 0 || r === void 0) return;
        const o = n - this.dragStartPosition.x, s = r - this.dragStartPosition.y, l = {
          x: this.dragStartCrop.x + o,
          y: this.dragStartCrop.y + s
        }, a = this.props.restrictPosition ? bi(l, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : l;
        this.props.onCropChange(a);
      }));
    }, this.onDragStopped = () => {
      var n, r, o;
      this.isTouching = !1, this.cleanEvents(), this.emitCropData(), (n = (r = this.props).onInteractionEnd) === null || n === void 0 || n.call(r, { source: (o = this.dragInteractionSource) !== null && o !== void 0 ? o : "mouse" }), this.dragInteractionSource = null;
    }, this.onWheel = (n) => {
      if (!this.currentWindow || this.props.onWheelRequest && !this.props.onWheelRequest(n)) return;
      n.preventDefault();
      const r = Bt.getMousePoint(n), { pixelY: o } = fP(n), s = this.props.zoom - o * this.props.zoomSpeed / 200;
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
      const s = ac(n, this.props.minZoom, this.props.maxZoom);
      if (o) {
        const l = this.getPointOnContainer(r, this.containerPosition), a = this.getPointOnMedia(l), c = {
          x: a.x * s - l.x,
          y: a.y * s - l.y
        }, u = this.props.restrictPosition ? bi(c, this.mediaSize, this.state.cropSize, s, this.props.rotation) : c;
        this.props.onCropChange(u);
      }
      this.props.onZoomChange(s);
    }, this.getCropData = () => this.state.cropSize ? yP(this.props.restrictPosition ? bi(this.props.crop, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : this.props.crop, this.mediaSize, this.state.cropSize, this.getAspect(), this.props.zoom, this.props.rotation, this.props.restrictPosition) : null, this.emitCropData = () => {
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
      const l = this.props.restrictPosition ? bi(s, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : s;
      this.previousCropSize = this.state.cropSize, this.props.onCropChange(l), n ? this.debouncedEmitCropData() : this.emitCropData();
    }, this.debouncedEmitCropData = () => {
      this.currentWindow && (this.resizeEmitTimer && clearTimeout(this.resizeEmitTimer), this.resizeEmitTimer = this.currentWindow.setTimeout(() => {
        this.emitCropData();
      }, EP));
    }, this.onKeyDown = (n) => {
      const { crop: r, onCropChange: o, keyboardStep: s, zoom: l, rotation: a } = this.props;
      let c = s;
      if (!this.state.cropSize) return;
      n.shiftKey && (c *= 0.2);
      let u = ze({}, r);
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
      if (this.props.restrictPosition && (u = bi(u, this.mediaSize, this.state.cropSize, l, a)), !n.repeat) {
        var p, f;
        (p = (f = this.props).onInteractionStart) === null || p === void 0 || p.call(f, { source: "keyboard" });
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
    !this.currentDoc || !this.currentWindow || (this.containerRef && (this.containerRef.ownerDocument && (this.currentDoc = this.containerRef.ownerDocument), this.currentDoc.defaultView && (this.currentWindow = this.currentDoc.defaultView), this.initResizeObserver(), typeof window.ResizeObserver > "u" && this.currentWindow.addEventListener("resize", this.onWindowResize), this.props.zoomWithScroll && this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }), this.containerRef.addEventListener("gesturestart", this.onGestureStart)), this.currentDoc.addEventListener("scroll", this.onScroll), this.props.disableAutomaticStylesInjection || (this.styleRef = this.currentDoc.createElement("style"), this.styleRef.setAttribute("type", "text/css"), this.props.nonce && this.styleRef.setAttribute("nonce", this.props.nonce), this.styleRef.innerHTML = kP, this.currentDoc.head.appendChild(this.styleRef)), this.imageRef.current && this.imageRef.current.complete && this.onMediaLoad(), this.props.setImageRef && this.props.setImageRef(this.imageRef), this.props.setVideoRef && this.props.setVideoRef(this.videoRef), this.props.setCropperRef && this.props.setCropperRef(this.cropperRef));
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
      var p;
      (p = this.videoRef.current) === null || p === void 0 || p.load();
    }
    const f = this.getObjectFit();
    f !== this.state.mediaObjectFit && this.setState({ mediaObjectFit: f }, this.computeSizes);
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
    const n = Bt.getTouchPoint(t.touches[0]), r = Bt.getTouchPoint(t.touches[1]);
    this.lastPinchDistance = xg(n, r), this.lastPinchRotation = wg(n, r), this.onDragStart(Sg(n, r), "touch");
  }
  onPinchMove(t) {
    if (!this.currentDoc || !this.currentWindow) return;
    const n = Bt.getTouchPoint(t.touches[0]), r = Bt.getTouchPoint(t.touches[1]), o = Sg(n, r);
    this.onDrag(o), this.rafPinchTimeout && this.currentWindow.cancelAnimationFrame(this.rafPinchTimeout), this.rafPinchTimeout = this.currentWindow.requestAnimationFrame(() => {
      const s = xg(n, r), l = this.props.zoom * (s / this.lastPinchDistance);
      this.setNewZoom(l, o, { shouldUpdatePosition: !1 }), this.lastPinchDistance = s;
      const a = wg(n, r), c = this.props.rotation + (a - this.lastPinchRotation);
      this.props.onRotationChange && this.props.onRotationChange(c), this.lastPinchRotation = a;
    });
  }
  render() {
    var t;
    const { image: n, video: r, mediaProps: o, cropperProps: s, transform: l, crop: { x: a, y: c }, rotation: u, zoom: p, cropShape: f, showGrid: m, roundCropAreaPixels: d, style: { containerStyle: g, cropAreaStyle: x, mediaStyle: j }, classes: { containerClassName: v, cropAreaClassName: y, mediaClassName: w } } = this.props, b = (t = this.state.mediaObjectFit) !== null && t !== void 0 ? t : this.getObjectFit();
    return /* @__PURE__ */ h.createElement("div", {
      onMouseDown: this.onMouseDown,
      onTouchStart: this.onTouchStart,
      ref: (C) => this.containerRef = C,
      "data-testid": "container",
      style: g,
      className: pl("reactEasyCrop_Container", v)
    }, n ? /* @__PURE__ */ h.createElement("img", ze(ze({
      alt: "",
      className: pl("reactEasyCrop_Image", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", w)
    }, o), {}, {
      src: n,
      ref: this.imageRef,
      style: ze(ze({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${p})` }),
      onLoad: this.onMediaLoad
    })) : r && /* @__PURE__ */ h.createElement("video", ze(ze({
      autoPlay: !0,
      playsInline: !0,
      loop: !0,
      muted: !0,
      className: pl("reactEasyCrop_Video", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", w)
    }, o), {}, {
      ref: this.videoRef,
      onLoadedMetadata: this.onMediaLoad,
      style: ze(ze({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${p})` }),
      controls: !1
    }), (Array.isArray(r) ? r : [{ src: r }]).map((C) => /* @__PURE__ */ h.createElement("source", ze({ key: C.src }, C)))), this.state.cropSize && /* @__PURE__ */ h.createElement("div", ze({
      ref: this.cropperRef,
      style: ze(ze({}, x), {}, {
        width: d ? Math.round(this.state.cropSize.width) : this.state.cropSize.width,
        height: d ? Math.round(this.state.cropSize.height) : this.state.cropSize.height
      }),
      tabIndex: 0,
      onKeyDown: this.onKeyDown,
      onKeyUp: this.onKeyUp,
      "data-testid": "cropper",
      className: pl("reactEasyCrop_CropArea", f === "round" && "reactEasyCrop_CropAreaRound", m && "reactEasyCrop_CropAreaGrid", y)
    }, s)));
  }
};
cc.defaultProps = {
  zoom: 1,
  rotation: 0,
  aspect: 4 / 3,
  maxZoom: NP,
  minZoom: RP,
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
  keyboardStep: PP
};
cc.getMousePoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
cc.getTouchPoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
var _P = cc;
function IP(e) {
  const t = Math.round(Math.min(e.width, e.height));
  return Math.max(64, Math.min(512, t || 512));
}
const DP = 20 * 1024 * 1024, TP = ["image/png", "image/jpeg", "image/webp"];
async function DS(e, t, n) {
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
async function MP(e, t) {
  const n = IP(t), r = await DS(e, t, n), o = await new Promise((l) => r.toBlob(l, "image/webp", 0.85));
  if (o && o.type === "image/webp")
    return new File([o], "avatar.webp", { type: "image/webp" });
  const s = await new Promise((l) => r.toBlob(l, "image/jpeg", 0.88));
  if (!s) throw new Error("图片压缩失败，换一张试试");
  return new File([s], "avatar.jpg", { type: "image/jpeg" });
}
function FP({ file: e, onCancel: t, onConfirm: n }) {
  const [r, o] = h.useState(""), [s, l] = h.useState({ x: 0, y: 0 }), [a, c] = h.useState(1), [u, p] = h.useState(null), [f, m] = h.useState(""), [d, g] = h.useState(""), [x, j] = h.useState(!1), v = h.useRef(!0);
  h.useEffect(() => {
    v.current = !0;
    const w = URL.createObjectURL(e);
    return o(w), () => {
      v.current = !1, URL.revokeObjectURL(w);
    };
  }, [e]), h.useEffect(() => {
    if (!r || !u) return;
    let w = !1;
    return DS(r, u, 128).then((b) => {
      !w && v.current && m(b.toDataURL("image/webp", 0.8));
    }).catch(() => {
    }), () => {
      w = !0;
    };
  }, [r, u]);
  async function y() {
    if (!(x || !r || !u)) {
      j(!0), g("");
      try {
        const w = await MP(r, u);
        await n(w);
      } catch (w) {
        v.current && (g(String((w == null ? void 0 : w.message) ?? w)), j(!1));
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor", role: "group", "aria-label": "编辑头像图片", children: [
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-editor-head", children: [
      /* @__PURE__ */ i.jsx("b", { children: "裁剪头像" }),
      /* @__PURE__ */ i.jsx("span", { children: "拖动平移，滚轮或滑杆缩放，圆形内就是最终头像" })
    ] }),
    /* @__PURE__ */ i.jsx("div", { className: "jc-avatar-stage", children: r ? /* @__PURE__ */ i.jsx(
      _P,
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
        onCropComplete: (w, b) => p(b),
        cropperProps: { "aria-label": "头像裁剪区，可拖动平移" }
      }
    ) : null }),
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-controls", children: [
      f ? /* @__PURE__ */ i.jsx(
        "img",
        {
          className: "jc-avatar-preview",
          src: f,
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
            onChange: (w) => c(Number(w.target.value))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: x,
          onClick: () => {
            l({ x: 0, y: 0 }), c(1);
          },
          children: "重置"
        }
      )
    ] }),
    d ? /* @__PURE__ */ i.jsx("div", { className: "mh-note", role: "alert", children: d }) : null,
    /* @__PURE__ */ i.jsxs("div", { className: "jc-avatar-actions", children: [
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-g",
          disabled: x,
          onClick: t,
          children: "取消"
        }
      ),
      /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          disabled: x || !u,
          onClick: y,
          children: x ? "上传中…" : "使用这张头像"
        }
      )
    ] })
  ] });
}
const AP = "付款 / 购买 / 合同 / 支出 / API Key 是保留边界，始终需 Hughes 确认，不在「全部开放」范围内，不得擅自放宽";
function OP(e, t) {
  const n = "保留边界：" + AP + "。敏感类：对外发送 / 发布始终先经你批准。" + (t ? "权限与审批保存到真实后端。" : "演示模式只保存选择，不真实放行。");
  return (e || "").indexOf("全部开放") === 0 ? "已选全部开放：保留边界与敏感类以外的动作不再逐项等你审批，直接执行。" + n : "审批规则决定动作执行前要不要等你批准；权限方案决定它能做什么，两者分开设置。" + n;
}
function LP(e) {
  return /全部开放/.test(e) ? "全部开放（当前环境实际支持的权限；保留边界仍需确认）" : /只读/.test(e) ? "安全默认（只读与拟稿优先）" : "可执行本地工具，重要动作先批准";
}
function zP(e) {
  return e = e || "", e.indexOf("全部开放") === 0 ? "全部开放" : e.indexOf("全部动作") === 0 ? "全部动作先批" : e.indexOf("重要动作") === 0 ? "重要动作先批" : "保留边界始终确认";
}
function $P(e) {
  const t = String(e || "").match(/已关闭：([^）)]+)/);
  return t ? t[1].split(/[、,，]/).map((n) => n.trim()).filter(Boolean) : [];
}
function VP(e) {
  return e.length ? "全部可用（已关闭：" + e.join("、") + "）" : "全部可用";
}
function zl(e) {
  return !!e && typeof e == "object" && !Array.isArray(e);
}
function Rr(e, t = "") {
  return typeof e == "string" && e ? e : t;
}
function Ci(e) {
  return Array.isArray(e) ? e.filter((t) => typeof t == "string") : [];
}
function TS(e) {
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
  }, n = zl(e.advancedConfig) ? e.advancedConfig : null;
  if (!n) return t;
  const r = (u, p) => ({ ...u, ...zl(p) ? p : {} }), o = r(t.identity, n.identity);
  o.position = Rr(o.position), o.collaboration_role = ["chief", "lead"].includes(o.collaboration_role) ? o.collaboration_role : o.is_chief ? "chief" : "member", o.is_chief = o.collaboration_role === "chief";
  const s = r(t.security, n.security);
  s.reserved_boundary = Ci(s.reserved_boundary).length ? Ci(s.reserved_boundary) : t.security.reserved_boundary, s.permission_profile = Rr(s.permission_profile, t.security.permission_profile), s.approval_policy = Rr(s.approval_policy, t.security.approval_policy);
  const l = r(t.collaboration, n.collaboration);
  l.mode = Rr(l.mode, t.collaboration.mode), l.scope = Rr(l.scope, t.collaboration.scope), l.peer_agent_ids = Ci(l.peer_agent_ids);
  const a = r(t.budget, n.budget);
  a.soft_limit_usd = Number.isFinite(a.soft_limit_usd) ? a.soft_limit_usd : null, a.warn_at_ratio = Number.isFinite(a.warn_at_ratio) ? a.warn_at_ratio : t.budget.warn_at_ratio, a.monthly_token_limit = Number.isFinite(a.monthly_token_limit) ? a.monthly_token_limit : null, a.model_resource_note = Rr(a.model_resource_note);
  const c = zl(n.skills_tools) ? n.skills_tools : {};
  return {
    version: 1,
    identity: o,
    model_memory: {
      provider_id: Rr((n.model_memory || {}).provider_id),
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
function de({ k: e, v: t }) {
  return /* @__PURE__ */ i.jsx("div", { className: "set-line", children: /* @__PURE__ */ i.jsxs("div", { children: [
    /* @__PURE__ */ i.jsx("b", { children: e }),
    /* @__PURE__ */ i.jsx("span", { children: t })
  ] }) });
}
function Nr({ n: e, title: t, children: n }) {
  return /* @__PURE__ */ i.jsxs("details", { className: "bc-dgroup", "data-adv-group": e, children: [
    /* @__PURE__ */ i.jsx("summary", { children: t }),
    n
  ] });
}
function BP({ bridge: e, data: t, onEdit: n }) {
  const [r, o] = h.useState(null), [s, l] = h.useState(""), [a, c] = h.useState(""), [u, p] = h.useState(!1);
  h.useEffect(() => {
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
  const f = TS(t), m = f.identity.collaboration_role === "chief", d = m ? "总负责人" : f.identity.collaboration_role === "lead" ? "空间主管" : "成员", g = f.model_memory.memory, x = (O) => O ? "开" : "关", j = "私有 " + x(g.private !== !1) + " · 部门共享 " + x(g.department_shared) + " · 空间知识 " + x(g.space_knowledge) + " · 空间共享知识 " + x(g.company_knowledge), v = f.skills_tools.disabled_skills || [], y = f.skills_tools.tool_categories || {}, w = [
    ["browser", "浏览器"],
    ["computer", "电脑"],
    ["terminal", "终端"],
    ["files", "文件"],
    ["mcp", "扩展"],
    ["plugins", "插件"]
  ].map(([O, D]) => D + (O === "terminal" ? "(后端开关控制)" : "") + " " + x(y[O])).join(" · "), b = {
    inherit_global: "继承全局默认",
    readonly: "只读与拟稿",
    all_open: "全部开放(保留边界审批不变)",
    custom: "自定义"
  }[f.security.permission_profile] || f.security.permission_profile, C = {
    ask_risky: "重要动作先经你批准",
    ask_all: "全部动作先经你批准",
    auto_all: "全部开放(保留边界仍需确认)"
  }[f.security.approval_policy] || f.security.approval_policy, E = {
    payment: "付款",
    purchase: "购买",
    contract: "合同",
    spending: "支出",
    credential: "API Key"
  }, k = (f.security.reserved_boundary || []).map((O) => E[O] || O).join(" / ") || "付款 / 购买 / 合同 / 支出 / API Key", S = f.collaboration, M = (S.peer_agent_ids || []).map((O) => {
    const D = e.peers.find((A) => A.id === O);
    return D ? D.name : "已不在当前名单:" + String(O).slice(0, 13) + "…";
  }).join("、"), N = S.mode === "none" ? "不协作" : S.mode === "selected" ? "只与指定员工协作" + (M ? ":" + M : "(未指定)") : "同空间员工可协作", T = S.notifications || {}, z = [
    ["completed", "任务完成"],
    ["blocked", "受阻"],
    ["approval", "待审批"],
    ["budget", "预算提醒"]
  ].map(([O, D]) => D + " " + x(T[O])).join(" · "), P = f.budget, R = P.soft_limit_usd != null ? "软上限 $" + P.soft_limit_usd + " · " + Math.round((P.warn_at_ratio || 0.8) * 100) + "% 提醒" : "未设软上限", _ = t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述";
  async function L(O) {
    if (!u) {
      p(!0);
      try {
        const D = await O();
        o((A) => A && { ...A, curated: D, curatedError: "" }), c("");
      } catch (D) {
        o((A) => A && { ...A, curatedError: String((D == null ? void 0 : D.message) ?? D) });
      } finally {
        p(!1);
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
      /* @__PURE__ */ i.jsx(de, { k: "生日", v: t.birthday || "—" }),
      /* @__PURE__ */ i.jsx(de, { k: "性格", v: _ }),
      /* @__PURE__ */ i.jsx(de, { k: "职责", v: t.desc || t.role || "—" }),
      /* @__PURE__ */ i.jsx(de, { k: "状态", v: t.statusLabel }),
      /* @__PURE__ */ i.jsx(de, { k: "空间", v: t.spaceLabel }),
      /* @__PURE__ */ i.jsx(de, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ i.jsx(de, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ i.jsx(de, { k: "模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(de, { k: "用量", v: "见设置 · 用量" })
    ] }),
    /* @__PURE__ */ i.jsxs("p", { className: "sub", style: { margin: "var(--spx-10) 0 var(--sp-1)" }, children: [
      "高级配置来源：",
      t.configSource
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 1, title: "1 身份组织", children: [
      /* @__PURE__ */ i.jsx(de, { k: "岗位", v: m ? "JARVIS" : t.role || "未设置" }),
      /* @__PURE__ */ i.jsx(de, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ i.jsx(de, { k: "归属空间", v: m ? "全部空间" : t.spaceLabel }),
      /* @__PURE__ */ i.jsx(de, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ i.jsx(de, { k: "协作角色", v: d })
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 2, title: "2 模型与记忆", children: [
      /* @__PURE__ */ i.jsx(de, { k: "供应商", v: t.providerId || (e.live ? "后端未提供 / 未设置" : "未设置（继承全局默认供应商）") }),
      /* @__PURE__ */ i.jsx(de, { k: "当前模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(de, { k: "备用模型", v: t.backupModel || "继承全局默认" }),
      /* @__PURE__ */ i.jsx(de, { k: "记忆范围", v: { private: "私有", department: "部门", global: "全局" }[t.memoryScope] || t.memoryScope || "私有" }),
      /* @__PURE__ */ i.jsx(de, { k: "记忆开关", v: j })
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 3, title: "3 技能与应用", children: [
      /* @__PURE__ */ i.jsx(de, { k: "Skills", v: v.length ? "已关闭:" + v.join("、") : "全部可用" }),
      /* @__PURE__ */ i.jsx(de, { k: "连接应用", v: (f.skills_tools.disabled_apps || []).length ? "已关闭:" + (f.skills_tools.disabled_apps || []).join("、") : "全部默认可用" }),
      /* @__PURE__ */ i.jsx(de, { k: "插件 / 扩展", v: "插件 " + x(f.skills_tools.plugins_enabled) + " · 扩展 " + x(f.skills_tools.mcp_enabled) }),
      /* @__PURE__ */ i.jsx(de, { k: "工具", v: w })
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 4, title: "4 安全与审批", children: [
      /* @__PURE__ */ i.jsx(de, { k: "权限", v: (r == null ? void 0 : r.permissionLabel) || b }),
      /* @__PURE__ */ i.jsx(de, { k: "审批", v: (r == null ? void 0 : r.approvalLabel) || C }),
      /* @__PURE__ */ i.jsx(de, { k: "保留边界", v: k + " 始终需 Hughes 确认" })
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 5, title: "5 协作与通知", children: [
      /* @__PURE__ */ i.jsx(de, { k: "协作范围", v: N }),
      /* @__PURE__ */ i.jsx(de, { k: "通知", v: z })
    ] }),
    /* @__PURE__ */ i.jsxs(Nr, { n: 6, title: "6 预算与限制", children: [
      /* @__PURE__ */ i.jsx(de, { k: "月预算", v: R + " · 软提醒不中断" }),
      /* @__PURE__ */ i.jsx(de, { k: "月额度软上限", v: P.monthly_token_limit != null ? String(P.monthly_token_limit) : "未设" }),
      /* @__PURE__ */ i.jsx(de, { k: "模型资源说明", v: P.model_resource_note || "未填写" }),
      e.live && /* @__PURE__ */ i.jsx(de, { k: "后端硬预算", v: r ? r.budgetLabel : "正在读取…" })
    ] }),
    /* @__PURE__ */ i.jsx(Nr, { n: 7, title: "7 记忆精选", children: e.live ? !r && !s ? /* @__PURE__ */ i.jsx(An, { label: "正在读取…", rows: 2 }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
      ] }, O)) : r && !r.curatedError && /* @__PURE__ */ i.jsx(Oe, { text: "暂无精选记忆。" }),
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
function HP(e) {
  const t = TS(e);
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
    disabledSkills: $P(e.skills),
    permProfile: r,
    approval: n,
    collaborators: [...e.collaborators],
    collabScope: t.collaboration.mode || "same_space",
    monthlyToken: t.budget.monthly_token_limit == null ? "" : String(t.budget.monthly_token_limit),
    notifyEvents: e.notifyEvents.length ? [...e.notifyEvents] : ["completed", "blocked", "awaiting_approval", "budget_alert"],
    budgetAlert: e.budgetAlertUSD == null ? "" : String(e.budgetAlertUSD)
  };
}
function WP(e, t) {
  const n = zl(e.advancedConfig) ? e.advancedConfig : {}, r = /全部开放/.test(t.permProfile) ? "all_open" : /只读/.test(t.permProfile) ? "readonly" : /开发|运营/.test(t.permProfile) ? "custom" : "inherit_global", o = /全部动作/.test(t.approval) ? "ask_all" : /全部开放/.test(t.approval) ? "auto_all" : "ask_risky", s = t.monthlyToken !== "" ? Number(t.monthlyToken) : null, l = (c) => t.notifyEvents.includes(c);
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
    skills: VP(t.disabledSkills),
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
    toolPerm: LP(t.permProfile),
    permProfile: t.permProfile,
    approval: t.approval,
    perm: t.approval,
    avatar_id: t.avatarId || null,
    custom_avatar: t.customAvatar || null
  };
}
function UP({ bridge: e, data: t, onSaved: n, onCancel: r }) {
  const [o, s] = h.useState(() => HP(t)), [l, a] = h.useState(""), [c, u] = h.useState(!1), [p, f] = h.useState(null), [m, d] = h.useState(-1), g = (S) => s((M) => ({ ...M, ...S })), x = (S, M) => S.includes(M) ? S.filter((N) => N !== M) : [...S, M];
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
        const S = await e.onSave(WP(t, o));
        n(S);
      } catch (S) {
        a(String((S == null ? void 0 : S.message) ?? S)), u(!1);
      }
    }
  }
  const v = "模型：" + (o.model === "inherit" ? "继承全局默认" : o.model) + " · 权限：" + o.permProfile + " · 审批：" + zP(o.approval), y = (S, M, N) => /* @__PURE__ */ i.jsxs(
    "details",
    {
      className: "adv-sub",
      open: m === S,
      onToggle: (T) => {
        T.target.open && d(S);
      },
      children: [
        /* @__PURE__ */ i.jsx("summary", { children: M }),
        N
      ]
    }
  ), [w, b] = h.useState(""), C = (S, M) => {
    const N = !!M && S === M && S !== "继承全局默认";
    return /* @__PURE__ */ i.jsx("option", { value: S, disabled: N, children: S }, S);
  }, E = (S, M, N, T) => /* @__PURE__ */ i.jsx(te, { id: S, value: M, onValueChange: (z) => N(z), searchable: !0, "aria-label": "模型", children: e.modelGroups.map((z) => z.label ? /* @__PURE__ */ i.jsx("optgroup", { label: z.label, children: z.options.map((P) => C(P, T)) }, z.label) : z.options.map((P) => C(P, T))) }), k = (S) => {
    S !== "继承全局默认" && o.backupModel === S ? (g({ model: S, backupModel: "继承全局默认" }), b("备用模型不能与主模型相同，已改回继承全局默认。")) : (g({ model: S }), b(""));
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
          onChange: (S) => g({ name: S.target.value })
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
          onChange: (S) => g({ desc: S.target.value })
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
        onClick: () => g({ avatarId: S.id, customAvatar: null }),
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
                if (!TP.includes(M.type)) {
                  a("头像只支持 PNG / JPG / WebP 图片");
                  return;
                }
                if (M.size > DP) {
                  a("原图超过 20MB，换一张小一点的");
                  return;
                }
                a(""), f(M);
              }
            }
          }
        )
      ] }) : null,
      o.customAvatar && e.onDeleteAvatar ? /* @__PURE__ */ i.jsx("button", { type: "button", className: "chip", onClick: () => {
        a(""), e.onDeleteAvatar().then(() => g({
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
            S && g({ avatarId: S.id, customAvatar: null });
          },
          children: "随机一款"
        }
      )
    ] }),
    p && e.onUploadAvatar ? /* @__PURE__ */ i.jsx(
      FP,
      {
        file: p,
        onCancel: () => f(null),
        onConfirm: async (S) => {
          const M = await e.onUploadAvatar(S);
          g({ customAvatar: M, avatarId: null }), f(null);
        }
      }
    ) : null,
    /* @__PURE__ */ i.jsxs("details", { className: "adv", children: [
      /* @__PURE__ */ i.jsxs("summary", { children: [
        "高级设置",
        /* @__PURE__ */ i.jsx("span", { className: "adv-summary", id: "advSummary", children: v })
      ] }),
      y(0, "身份组织", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "职位",
          /* @__PURE__ */ i.jsx("input", { id: "fRole", value: o.role, onChange: (S) => g({ role: S.target.value }) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "所属空间",
          /* @__PURE__ */ i.jsxs(
            te,
            {
              id: "fCompany",
              value: o.companyId,
              onValueChange: (S) => g({ companyId: S }),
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
            onChange: (S) => g({ companyNewName: S.target.value })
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
                onChange: (S) => g({ dept: S.target.value })
              }
            )
          ] }),
          /* @__PURE__ */ i.jsx("datalist", { id: "deptList", children: e.deptOptions.map((S) => /* @__PURE__ */ i.jsx("option", { value: S }, S)) })
        ] }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "汇报对象",
          /* @__PURE__ */ i.jsxs(
            te,
            {
              id: "fBoss",
              value: o.parentAgentId,
              onValueChange: (S) => g({ parentAgentId: S }),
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
            (S) => {
              g({ backupModel: S }), b("");
            },
            o.model
          )
        ] }),
        w && /* @__PURE__ */ i.jsx("div", { className: "mh-note", role: "status", children: w }),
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
            te,
            {
              id: "fMemoryScope",
              value: o.memoryScope,
              onValueChange: (S) => g({ memoryScope: S }),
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
          /* @__PURE__ */ i.jsx("div", { className: "skill-chips", children: e.allSkills.map((S) => /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              "aria-pressed": o.disabledSkills.includes(S) ? "false" : "true",
              onClick: () => g({ disabledSkills: x(o.disabledSkills, S) }),
              children: S
            },
            S
          )) })
        ] })
      ] })),
      y(3, "安全与审批", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("label", { children: [
          "权限（它能做什么）",
          /* @__PURE__ */ i.jsx(
            te,
            {
              id: "fPermProfile",
              value: o.permProfile,
              onValueChange: (S) => g({ permProfile: S }),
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
            te,
            {
              id: "fApproval",
              value: o.approval,
              onValueChange: (S) => g({ approval: S }),
              "aria-label": "审批档位",
              children: e.approvalOptions.map((S) => /* @__PURE__ */ i.jsx("option", { value: S, children: S }, S))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "mh-note", id: "approvalHint", children: OP(o.approval, e.live) })
      ] })),
      y(4, "协作与通知", /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("label", { children: "协作名单" }),
        /* @__PURE__ */ i.jsx("div", { className: "skill-chips", id: "fCollab", children: e.peers.filter((S) => S.id !== t.id).length ? e.peers.filter((S) => S.id !== t.id).map((S) => /* @__PURE__ */ i.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.collaborators.includes(S.id) ? "true" : "false",
            onClick: () => g({ collaborators: x(o.collaborators, S.id) }),
            children: S.name
          },
          S.id
        )) : /* @__PURE__ */ i.jsx("span", { className: "field-hint", children: "还没有其他员工，创建同事后可在这里勾选。" }) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "协作范围（只同空间，禁跨空间）",
          /* @__PURE__ */ i.jsxs(
            te,
            {
              id: "fCollabScope",
              value: o.collabScope,
              onValueChange: (S) => g({ collabScope: S }),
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
              onChange: (S) => g({ monthlyToken: S.target.value })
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
            onClick: () => g({ notifyEvents: x(o.notifyEvents, S) }),
            children: M
          },
          S
        )) }),
        /* @__PURE__ */ i.jsxs("label", { children: [
          "预算提醒（每月，只提醒不暂停）",
          /* @__PURE__ */ i.jsxs(
            te,
            {
              id: "fBudgetAlert",
              value: o.budgetAlert,
              onValueChange: (S) => g({ budgetAlert: S }),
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
function GP({ bridge: e, initialMode: t }) {
  const [n, r] = h.useState(e.data), [o, s] = h.useState(t);
  return o === "edit" ? /* @__PURE__ */ i.jsx(
    UP,
    {
      bridge: e,
      data: n,
      onSaved: (l) => {
        r(l), s("view");
      },
      onCancel: () => s("view")
    }
  ) : /* @__PURE__ */ i.jsx(BP, { bridge: e, data: n, onEdit: () => s("edit") });
}
function iT(e, t, n) {
  const r = br(e);
  return r.render(/* @__PURE__ */ i.jsx(GP, { bridge: t, initialMode: n })), () => r.unmount();
}
const uc = typeof window < "u" && typeof window.document < "u" && typeof window.document.createElement < "u";
function oi(e) {
  const t = Object.prototype.toString.call(e);
  return t === "[object Window]" || // In Electron context the Window object serializes to [object global]
  t === "[object global]";
}
function th(e) {
  return "nodeType" in e;
}
function lt(e) {
  var t, n;
  return e ? oi(e) ? e : th(e) && (t = (n = e.ownerDocument) == null ? void 0 : n.defaultView) != null ? t : window : window;
}
function nh(e) {
  const {
    Document: t
  } = lt(e);
  return e instanceof t;
}
function Is(e) {
  return oi(e) ? !1 : e instanceof lt(e).HTMLElement;
}
function MS(e) {
  return e instanceof lt(e).SVGElement;
}
function ii(e) {
  return e ? oi(e) ? e.document : th(e) ? nh(e) ? e : Is(e) || MS(e) ? e.ownerDocument : document : document : document;
}
const Tn = uc ? h.useLayoutEffect : h.useEffect;
function dc(e) {
  const t = h.useRef(e);
  return Tn(() => {
    t.current = e;
  }), h.useCallback(function() {
    for (var n = arguments.length, r = new Array(n), o = 0; o < n; o++)
      r[o] = arguments[o];
    return t.current == null ? void 0 : t.current(...r);
  }, []);
}
function KP() {
  const e = h.useRef(null), t = h.useCallback((r, o) => {
    e.current = setInterval(r, o);
  }, []), n = h.useCallback(() => {
    e.current !== null && (clearInterval(e.current), e.current = null);
  }, []);
  return [t, n];
}
function vs(e, t) {
  t === void 0 && (t = [e]);
  const n = h.useRef(e);
  return Tn(() => {
    n.current !== e && (n.current = e);
  }, t), n;
}
function Ds(e, t) {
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
function wa(e) {
  const t = dc(e), n = h.useRef(null), r = h.useCallback(
    (o) => {
      o !== n.current && (t == null || t(o, n.current)), n.current = o;
    },
    //eslint-disable-next-line
    []
  );
  return [n, r];
}
function Sa(e) {
  const t = h.useRef();
  return h.useEffect(() => {
    t.current = e;
  }, [e]), t.current;
}
let yu = {};
function fc(e, t) {
  return h.useMemo(() => {
    if (t)
      return t;
    const n = yu[e] == null ? 0 : yu[e] + 1;
    return yu[e] = n, e + "-" + n;
  }, [e, t]);
}
function FS(e) {
  return function(t) {
    for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
      r[o - 1] = arguments[o];
    return r.reduce((s, l) => {
      const a = Object.entries(l);
      for (const [c, u] of a) {
        const p = s[c];
        p != null && (s[c] = p + e * u);
      }
      return s;
    }, {
      ...t
    });
  };
}
const Oo = /* @__PURE__ */ FS(1), ja = /* @__PURE__ */ FS(-1);
function XP(e) {
  return "clientX" in e && "clientY" in e;
}
function rh(e) {
  if (!e)
    return !1;
  const {
    KeyboardEvent: t
  } = lt(e.target);
  return t && e instanceof t;
}
function YP(e) {
  if (!e)
    return !1;
  const {
    TouchEvent: t
  } = lt(e.target);
  return t && e instanceof t;
}
function ba(e) {
  if (YP(e)) {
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
  return XP(e) ? {
    x: e.clientX,
    y: e.clientY
  } : null;
}
const ys = /* @__PURE__ */ Object.freeze({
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
        return [ys.Translate.toString(e), ys.Scale.toString(e)].join(" ");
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
}), jg = "a,frame,iframe,input:not([type=hidden]):not(:disabled),select:not(:disabled),textarea:not(:disabled),button:not(:disabled),*[tabindex]";
function qP(e) {
  return e.matches(jg) ? e : e.querySelector(jg);
}
const QP = {
  display: "none"
};
function ZP(e) {
  let {
    id: t,
    value: n
  } = e;
  return Q.createElement("div", {
    id: t,
    style: QP
  }, n);
}
function JP(e) {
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
  return Q.createElement("div", {
    id: t,
    style: o,
    role: "status",
    "aria-live": r,
    "aria-atomic": !0
  }, n);
}
function e_() {
  const [e, t] = h.useState("");
  return {
    announce: h.useCallback((r) => {
      r != null && t(r);
    }, []),
    announcement: e
  };
}
const AS = /* @__PURE__ */ h.createContext(null);
function t_(e) {
  const t = h.useContext(AS);
  h.useEffect(() => {
    if (!t)
      throw new Error("useDndMonitor must be used within a children of <DndContext>");
    return t(e);
  }, [e, t]);
}
function n_() {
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
const r_ = {
  draggable: `
    To pick up a draggable item, press the space bar.
    While dragging, use the arrow keys to move the item.
    Press space again to drop the item in its new position, or press escape to cancel.
  `
}, o_ = {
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
function i_(e) {
  let {
    announcements: t = o_,
    container: n,
    hiddenTextDescribedById: r,
    screenReaderInstructions: o = r_
  } = e;
  const {
    announce: s,
    announcement: l
  } = e_(), a = fc("DndLiveRegion"), [c, u] = h.useState(!1);
  if (h.useEffect(() => {
    u(!0);
  }, []), t_(h.useMemo(() => ({
    onDragStart(f) {
      let {
        active: m
      } = f;
      s(t.onDragStart({
        active: m
      }));
    },
    onDragMove(f) {
      let {
        active: m,
        over: d
      } = f;
      t.onDragMove && s(t.onDragMove({
        active: m,
        over: d
      }));
    },
    onDragOver(f) {
      let {
        active: m,
        over: d
      } = f;
      s(t.onDragOver({
        active: m,
        over: d
      }));
    },
    onDragEnd(f) {
      let {
        active: m,
        over: d
      } = f;
      s(t.onDragEnd({
        active: m,
        over: d
      }));
    },
    onDragCancel(f) {
      let {
        active: m,
        over: d
      } = f;
      s(t.onDragCancel({
        active: m,
        over: d
      }));
    }
  }), [s, t])), !c)
    return null;
  const p = Q.createElement(Q.Fragment, null, Q.createElement(ZP, {
    id: r,
    value: o.draggable
  }), Q.createElement(JP, {
    id: a,
    announcement: l
  }));
  return n ? Mt.createPortal(p, n) : p;
}
var Me;
(function(e) {
  e.DragStart = "dragStart", e.DragMove = "dragMove", e.DragEnd = "dragEnd", e.DragCancel = "dragCancel", e.DragOver = "dragOver", e.RegisterDroppable = "registerDroppable", e.SetDroppableDisabled = "setDroppableDisabled", e.UnregisterDroppable = "unregisterDroppable";
})(Me || (Me = {}));
function Ca() {
}
function bg(e, t) {
  return h.useMemo(
    () => ({
      sensor: e,
      options: t ?? {}
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e, t]
  );
}
function s_() {
  for (var e = arguments.length, t = new Array(e), n = 0; n < e; n++)
    t[n] = arguments[n];
  return h.useMemo(
    () => [...t].filter((r) => r != null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
const en = /* @__PURE__ */ Object.freeze({
  x: 0,
  y: 0
});
function l_(e, t) {
  return Math.sqrt(Math.pow(e.x - t.x, 2) + Math.pow(e.y - t.y, 2));
}
function a_(e, t) {
  const n = ba(e);
  if (!n)
    return "0 0";
  const r = {
    x: (n.x - t.left) / t.width * 100,
    y: (n.y - t.top) / t.height * 100
  };
  return r.x + "% " + r.y + "%";
}
function c_(e, t) {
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
function u_(e, t) {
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
function d_(e) {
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
function f_(e, t) {
  if (!e || e.length === 0)
    return null;
  const [n] = e;
  return n[t];
}
function p_(e, t) {
  const n = Math.max(t.top, e.top), r = Math.max(t.left, e.left), o = Math.min(t.left + t.width, e.left + e.width), s = Math.min(t.top + t.height, e.top + e.height), l = o - r, a = s - n;
  if (r < o && n < s) {
    const c = t.width * t.height, u = e.width * e.height, p = l * a, f = p / (c + u - p);
    return Number(f.toFixed(4));
  }
  return 0;
}
const OS = (e) => {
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
      const c = p_(a, t);
      c > 0 && o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: c
        }
      });
    }
  }
  return o.sort(u_);
};
function h_(e, t) {
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t;
  return n <= e.y && e.y <= o && r <= e.x && e.x <= s;
}
const m_ = (e) => {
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
    if (a && h_(r, a)) {
      const u = d_(a).reduce((f, m) => f + l_(r, m), 0), p = Number((u / 4).toFixed(4));
      o.push({
        id: l,
        data: {
          droppableContainer: s,
          value: p
        }
      });
    }
  }
  return o.sort(c_);
};
function g_(e, t, n) {
  return {
    ...e,
    scaleX: t && n ? t.width / n.width : 1,
    scaleY: t && n ? t.height / n.height : 1
  };
}
function LS(e, t) {
  return e && t ? {
    x: e.left - t.left,
    y: e.top - t.top
  } : en;
}
function v_(e) {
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
const y_ = /* @__PURE__ */ v_(1);
function zS(e) {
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
function x_(e, t, n) {
  const r = zS(t);
  if (!r)
    return e;
  const {
    scaleX: o,
    scaleY: s,
    x: l,
    y: a
  } = r, c = e.left - l - (1 - o) * parseFloat(n), u = e.top - a - (1 - s) * parseFloat(n.slice(n.indexOf(" ") + 1)), p = o ? e.width / o : e.width, f = s ? e.height / s : e.height;
  return {
    width: p,
    height: f,
    top: u,
    right: c + p,
    bottom: u + f,
    left: c
  };
}
const w_ = {
  ignoreTransform: !1
};
function Ts(e, t) {
  t === void 0 && (t = w_);
  let n = e.getBoundingClientRect();
  if (t.ignoreTransform) {
    const {
      transform: u,
      transformOrigin: p
    } = lt(e).getComputedStyle(e);
    u && (n = x_(n, u, p));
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
function Cg(e) {
  return Ts(e, {
    ignoreTransform: !0
  });
}
function S_(e) {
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
function j_(e, t) {
  return t === void 0 && (t = lt(e).getComputedStyle(e)), t.position === "fixed";
}
function b_(e, t) {
  t === void 0 && (t = lt(e).getComputedStyle(e));
  const n = /(auto|scroll|overlay)/;
  return ["overflow", "overflowX", "overflowY"].some((o) => {
    const s = t[o];
    return typeof s == "string" ? n.test(s) : !1;
  });
}
function oh(e, t) {
  const n = [];
  function r(o) {
    if (t != null && n.length >= t || !o)
      return n;
    if (nh(o) && o.scrollingElement != null && !n.includes(o.scrollingElement))
      return n.push(o.scrollingElement), n;
    if (!Is(o) || MS(o) || n.includes(o))
      return n;
    const s = lt(e).getComputedStyle(o);
    return o !== e && b_(o, s) && n.push(o), j_(o, s) ? n : r(o.parentNode);
  }
  return e ? r(e) : n;
}
function $S(e) {
  const [t] = oh(e, 1);
  return t ?? null;
}
function xu(e) {
  return !uc || !e ? null : oi(e) ? e : th(e) ? nh(e) || e === ii(e).scrollingElement ? window : Is(e) ? e : null : null;
}
function VS(e) {
  return oi(e) ? e.scrollX : e.scrollLeft;
}
function BS(e) {
  return oi(e) ? e.scrollY : e.scrollTop;
}
function uf(e) {
  return {
    x: VS(e),
    y: BS(e)
  };
}
var Ve;
(function(e) {
  e[e.Forward = 1] = "Forward", e[e.Backward = -1] = "Backward";
})(Ve || (Ve = {}));
function HS(e) {
  return !uc || !e ? !1 : e === document.scrollingElement;
}
function WS(e) {
  const t = {
    x: 0,
    y: 0
  }, n = HS(e) ? {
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
const C_ = {
  x: 0.2,
  y: 0.2
};
function k_(e, t, n, r, o) {
  let {
    top: s,
    left: l,
    right: a,
    bottom: c
  } = n;
  r === void 0 && (r = 10), o === void 0 && (o = C_);
  const {
    isTop: u,
    isBottom: p,
    isLeft: f,
    isRight: m
  } = WS(e), d = {
    x: 0,
    y: 0
  }, g = {
    x: 0,
    y: 0
  }, x = {
    height: t.height * o.y,
    width: t.width * o.x
  };
  return !u && s <= t.top + x.height ? (d.y = Ve.Backward, g.y = r * Math.abs((t.top + x.height - s) / x.height)) : !p && c >= t.bottom - x.height && (d.y = Ve.Forward, g.y = r * Math.abs((t.bottom - x.height - c) / x.height)), !m && a >= t.right - x.width ? (d.x = Ve.Forward, g.x = r * Math.abs((t.right - x.width - a) / x.width)) : !f && l <= t.left + x.width && (d.x = Ve.Backward, g.x = r * Math.abs((t.left + x.width - l) / x.width)), {
    direction: d,
    speed: g
  };
}
function E_(e) {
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
function US(e) {
  return e.reduce((t, n) => Oo(t, uf(n)), en);
}
function R_(e) {
  return e.reduce((t, n) => t + VS(n), 0);
}
function N_(e) {
  return e.reduce((t, n) => t + BS(n), 0);
}
function GS(e, t) {
  if (t === void 0 && (t = Ts), !e)
    return;
  const {
    top: n,
    left: r,
    bottom: o,
    right: s
  } = t(e);
  $S(e) && (o <= 0 || s <= 0 || n >= window.innerHeight || r >= window.innerWidth) && e.scrollIntoView({
    block: "center",
    inline: "center"
  });
}
const P_ = [["x", ["left", "right"], R_], ["y", ["top", "bottom"], N_]];
class ih {
  constructor(t, n) {
    this.rect = void 0, this.width = void 0, this.height = void 0, this.top = void 0, this.bottom = void 0, this.right = void 0, this.left = void 0;
    const r = oh(n), o = US(r);
    this.rect = {
      ...t
    }, this.width = t.width, this.height = t.height;
    for (const [s, l, a] of P_)
      for (const c of l)
        Object.defineProperty(this, c, {
          get: () => {
            const u = a(r), p = o[s] - u;
            return this.rect[c] + p;
          },
          enumerable: !0
        });
    Object.defineProperty(this, "rect", {
      enumerable: !1
    });
  }
}
class Wi {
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
function __(e) {
  const {
    EventTarget: t
  } = lt(e);
  return e instanceof t ? e : ii(e);
}
function wu(e, t) {
  const n = Math.abs(e.x), r = Math.abs(e.y);
  return typeof t == "number" ? Math.sqrt(n ** 2 + r ** 2) > t : "x" in t && "y" in t ? n > t.x && r > t.y : "x" in t ? n > t.x : "y" in t ? r > t.y : !1;
}
var Pt;
(function(e) {
  e.Click = "click", e.DragStart = "dragstart", e.Keydown = "keydown", e.ContextMenu = "contextmenu", e.Resize = "resize", e.SelectionChange = "selectionchange", e.VisibilityChange = "visibilitychange";
})(Pt || (Pt = {}));
function kg(e) {
  e.preventDefault();
}
function I_(e) {
  e.stopPropagation();
}
var ge;
(function(e) {
  e.Space = "Space", e.Down = "ArrowDown", e.Right = "ArrowRight", e.Left = "ArrowLeft", e.Up = "ArrowUp", e.Esc = "Escape", e.Enter = "Enter", e.Tab = "Tab";
})(ge || (ge = {}));
const KS = {
  start: [ge.Space, ge.Enter],
  cancel: [ge.Esc],
  end: [ge.Space, ge.Enter, ge.Tab]
}, D_ = (e, t) => {
  let {
    currentCoordinates: n
  } = t;
  switch (e.code) {
    case ge.Right:
      return {
        ...n,
        x: n.x + 25
      };
    case ge.Left:
      return {
        ...n,
        x: n.x - 25
      };
    case ge.Down:
      return {
        ...n,
        y: n.y + 25
      };
    case ge.Up:
      return {
        ...n,
        y: n.y - 25
      };
  }
};
class sh {
  constructor(t) {
    this.props = void 0, this.autoScrollEnabled = !1, this.referenceCoordinates = void 0, this.listeners = void 0, this.windowListeners = void 0, this.props = t;
    const {
      event: {
        target: n
      }
    } = t;
    this.props = t, this.listeners = new Wi(ii(n)), this.windowListeners = new Wi(lt(n)), this.handleKeyDown = this.handleKeyDown.bind(this), this.handleCancel = this.handleCancel.bind(this), this.attach();
  }
  attach() {
    this.handleStart(), this.windowListeners.add(Pt.Resize, this.handleCancel), this.windowListeners.add(Pt.VisibilityChange, this.handleCancel), setTimeout(() => this.listeners.add(Pt.Keydown, this.handleKeyDown));
  }
  handleStart() {
    const {
      activeNode: t,
      onStart: n
    } = this.props, r = t.node.current;
    r && GS(r), n(en);
  }
  handleKeyDown(t) {
    if (rh(t)) {
      const {
        active: n,
        context: r,
        options: o
      } = this.props, {
        keyboardCodes: s = KS,
        coordinateGetter: l = D_,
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
      } = r.current, p = u ? {
        x: u.left,
        y: u.top
      } : en;
      this.referenceCoordinates || (this.referenceCoordinates = p);
      const f = l(t, {
        active: n,
        context: r.current,
        currentCoordinates: p
      });
      if (f) {
        const m = ja(f, p), d = {
          x: 0,
          y: 0
        }, {
          scrollableAncestors: g
        } = r.current;
        for (const x of g) {
          const j = t.code, {
            isTop: v,
            isRight: y,
            isLeft: w,
            isBottom: b,
            maxScroll: C,
            minScroll: E
          } = WS(x), k = E_(x), S = {
            x: Math.min(j === ge.Right ? k.right - k.width / 2 : k.right, Math.max(j === ge.Right ? k.left : k.left + k.width / 2, f.x)),
            y: Math.min(j === ge.Down ? k.bottom - k.height / 2 : k.bottom, Math.max(j === ge.Down ? k.top : k.top + k.height / 2, f.y))
          }, M = j === ge.Right && !y || j === ge.Left && !w, N = j === ge.Down && !b || j === ge.Up && !v;
          if (M && S.x !== f.x) {
            const T = x.scrollLeft + m.x, z = j === ge.Right && T <= C.x || j === ge.Left && T >= E.x;
            if (z && !m.y) {
              x.scrollTo({
                left: T,
                behavior: a
              });
              return;
            }
            z ? d.x = x.scrollLeft - T : d.x = j === ge.Right ? x.scrollLeft - C.x : x.scrollLeft - E.x, d.x && x.scrollBy({
              left: -d.x,
              behavior: a
            });
            break;
          } else if (N && S.y !== f.y) {
            const T = x.scrollTop + m.y, z = j === ge.Down && T <= C.y || j === ge.Up && T >= E.y;
            if (z && !m.x) {
              x.scrollTo({
                top: T,
                behavior: a
              });
              return;
            }
            z ? d.y = x.scrollTop - T : d.y = j === ge.Down ? x.scrollTop - C.y : x.scrollTop - E.y, d.y && x.scrollBy({
              top: -d.y,
              behavior: a
            });
            break;
          }
        }
        this.handleMove(t, Oo(ja(f, this.referenceCoordinates), d));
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
sh.activators = [{
  eventName: "onKeyDown",
  handler: (e, t, n) => {
    let {
      keyboardCodes: r = KS,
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
function Eg(e) {
  return !!(e && "distance" in e);
}
function Rg(e) {
  return !!(e && "delay" in e);
}
class lh {
  constructor(t, n, r) {
    var o;
    r === void 0 && (r = __(t.event.target)), this.props = void 0, this.events = void 0, this.autoScrollEnabled = !0, this.document = void 0, this.activated = !1, this.initialCoordinates = void 0, this.timeoutId = null, this.listeners = void 0, this.documentListeners = void 0, this.windowListeners = void 0, this.props = t, this.events = n;
    const {
      event: s
    } = t, {
      target: l
    } = s;
    this.props = t, this.events = n, this.document = ii(l), this.documentListeners = new Wi(this.document), this.listeners = new Wi(r), this.windowListeners = new Wi(lt(l)), this.initialCoordinates = (o = ba(s)) != null ? o : en, this.handleStart = this.handleStart.bind(this), this.handleMove = this.handleMove.bind(this), this.handleEnd = this.handleEnd.bind(this), this.handleCancel = this.handleCancel.bind(this), this.handleKeydown = this.handleKeydown.bind(this), this.removeTextSelection = this.removeTextSelection.bind(this), this.attach();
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
    }), this.listeners.add(t.end.name, this.handleEnd), t.cancel && this.listeners.add(t.cancel.name, this.handleCancel), this.windowListeners.add(Pt.Resize, this.handleCancel), this.windowListeners.add(Pt.DragStart, kg), this.windowListeners.add(Pt.VisibilityChange, this.handleCancel), this.windowListeners.add(Pt.ContextMenu, kg), this.documentListeners.add(Pt.Keydown, this.handleKeydown), n) {
      if (r != null && r({
        event: this.props.event,
        activeNode: this.props.activeNode,
        options: this.props.options
      }))
        return this.handleStart();
      if (Rg(n)) {
        this.timeoutId = setTimeout(this.handleStart, n.delay), this.handlePending(n);
        return;
      }
      if (Eg(n)) {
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
    t && (this.activated = !0, this.documentListeners.add(Pt.Click, I_, {
      capture: !0
    }), this.removeTextSelection(), this.documentListeners.add(Pt.SelectionChange, this.removeTextSelection), n(t));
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
    const c = (n = ba(t)) != null ? n : en, u = ja(o, c);
    if (!r && a) {
      if (Eg(a)) {
        if (a.tolerance != null && wu(u, a.tolerance))
          return this.handleCancel();
        if (wu(u, a.distance))
          return this.handleStart();
      }
      if (Rg(a) && wu(u, a.tolerance))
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
    t.code === ge.Esc && this.handleCancel();
  }
  removeTextSelection() {
    var t;
    (t = this.document.getSelection()) == null || t.removeAllRanges();
  }
}
const T_ = {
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
class ah extends lh {
  constructor(t) {
    const {
      event: n
    } = t, r = ii(n.target);
    super(t, T_, r);
  }
}
ah.activators = [{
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
const M_ = {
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
class F_ extends lh {
  constructor(t) {
    super(t, M_, ii(t.event.target));
  }
}
F_.activators = [{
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
const Su = {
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
class A_ extends lh {
  constructor(t) {
    super(t, Su);
  }
  static setup() {
    return window.addEventListener(Su.move.name, t, {
      capture: !1,
      passive: !1
    }), function() {
      window.removeEventListener(Su.move.name, t);
    };
    function t() {
    }
  }
}
A_.activators = [{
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
var Ui;
(function(e) {
  e[e.Pointer = 0] = "Pointer", e[e.DraggableRect = 1] = "DraggableRect";
})(Ui || (Ui = {}));
var ka;
(function(e) {
  e[e.TreeOrder = 0] = "TreeOrder", e[e.ReversedTreeOrder = 1] = "ReversedTreeOrder";
})(ka || (ka = {}));
function O_(e) {
  let {
    acceleration: t,
    activator: n = Ui.Pointer,
    canScroll: r,
    draggingRect: o,
    enabled: s,
    interval: l = 5,
    order: a = ka.TreeOrder,
    pointerCoordinates: c,
    scrollableAncestors: u,
    scrollableAncestorRects: p,
    delta: f,
    threshold: m
  } = e;
  const d = z_({
    delta: f,
    disabled: !s
  }), [g, x] = KP(), j = h.useRef({
    x: 0,
    y: 0
  }), v = h.useRef({
    x: 0,
    y: 0
  }), y = h.useMemo(() => {
    switch (n) {
      case Ui.Pointer:
        return c ? {
          top: c.y,
          bottom: c.y,
          left: c.x,
          right: c.x
        } : null;
      case Ui.DraggableRect:
        return o;
    }
  }, [n, o, c]), w = h.useRef(null), b = h.useCallback(() => {
    const E = w.current;
    if (!E)
      return;
    const k = j.current.x * v.current.x, S = j.current.y * v.current.y;
    E.scrollBy(k, S);
  }, []), C = h.useMemo(() => a === ka.TreeOrder ? [...u].reverse() : u, [a, u]);
  h.useEffect(
    () => {
      if (!s || !u.length || !y) {
        x();
        return;
      }
      for (const E of C) {
        if ((r == null ? void 0 : r(E)) === !1)
          continue;
        const k = u.indexOf(E), S = p[k];
        if (!S)
          continue;
        const {
          direction: M,
          speed: N
        } = k_(E, S, y, t, m);
        for (const T of ["x", "y"])
          d[T][M[T]] || (N[T] = 0, M[T] = 0);
        if (N.x > 0 || N.y > 0) {
          x(), w.current = E, g(b, l), j.current = N, v.current = M;
          return;
        }
      }
      j.current = {
        x: 0,
        y: 0
      }, v.current = {
        x: 0,
        y: 0
      }, x();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      t,
      b,
      r,
      x,
      s,
      l,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(y),
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(d),
      g,
      u,
      C,
      p,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(m)
    ]
  );
}
const L_ = {
  x: {
    [Ve.Backward]: !1,
    [Ve.Forward]: !1
  },
  y: {
    [Ve.Backward]: !1,
    [Ve.Forward]: !1
  }
};
function z_(e) {
  let {
    delta: t,
    disabled: n
  } = e;
  const r = Sa(t);
  return Ds((o) => {
    if (n || !r || !o)
      return L_;
    const s = {
      x: Math.sign(t.x - r.x),
      y: Math.sign(t.y - r.y)
    };
    return {
      x: {
        [Ve.Backward]: o.x[Ve.Backward] || s.x === -1,
        [Ve.Forward]: o.x[Ve.Forward] || s.x === 1
      },
      y: {
        [Ve.Backward]: o.y[Ve.Backward] || s.y === -1,
        [Ve.Forward]: o.y[Ve.Forward] || s.y === 1
      }
    };
  }, [n, t, r]);
}
function $_(e, t) {
  const n = t != null ? e.get(t) : void 0, r = n ? n.node.current : null;
  return Ds((o) => {
    var s;
    return t == null ? null : (s = r ?? o) != null ? s : null;
  }, [r, t]);
}
function V_(e, t) {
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
var xs;
(function(e) {
  e[e.Always = 0] = "Always", e[e.BeforeDragging = 1] = "BeforeDragging", e[e.WhileDragging = 2] = "WhileDragging";
})(xs || (xs = {}));
var ff;
(function(e) {
  e.Optimized = "optimized";
})(ff || (ff = {}));
const Ng = /* @__PURE__ */ new Map();
function B_(e, t) {
  let {
    dragging: n,
    dependencies: r,
    config: o
  } = t;
  const [s, l] = h.useState(null), {
    frequency: a,
    measure: c,
    strategy: u
  } = o, p = h.useRef(e), f = j(), m = vs(f), d = h.useCallback(function(v) {
    v === void 0 && (v = []), !m.current && l((y) => y === null ? v : y.concat(v.filter((w) => !y.includes(w))));
  }, [m]), g = h.useRef(null), x = Ds((v) => {
    if (f && !n)
      return Ng;
    if (!v || v === Ng || p.current !== e || s != null) {
      const y = /* @__PURE__ */ new Map();
      for (let w of e) {
        if (!w)
          continue;
        if (s && s.length > 0 && !s.includes(w.id) && w.rect.current) {
          y.set(w.id, w.rect.current);
          continue;
        }
        const b = w.node.current, C = b ? new ih(c(b), b) : null;
        w.rect.current = C, C && y.set(w.id, C);
      }
      return y;
    }
    return v;
  }, [e, s, n, f, c]);
  return h.useEffect(() => {
    p.current = e;
  }, [e]), h.useEffect(
    () => {
      f || d();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n, f]
  ), h.useEffect(
    () => {
      s && s.length > 0 && l(null);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(s)]
  ), h.useEffect(
    () => {
      f || typeof a != "number" || g.current !== null || (g.current = setTimeout(() => {
        d(), g.current = null;
      }, a));
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [a, f, d, ...r]
  ), {
    droppableRects: x,
    measureDroppableContainers: d,
    measuringScheduled: s != null
  };
  function j() {
    switch (u) {
      case xs.Always:
        return !1;
      case xs.BeforeDragging:
        return n;
      default:
        return !n;
    }
  }
}
function ch(e, t) {
  return Ds((n) => e ? n || (typeof t == "function" ? t(e) : e) : null, [t, e]);
}
function H_(e, t) {
  return ch(e, t);
}
function W_(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = dc(t), o = h.useMemo(() => {
    if (n || typeof window > "u" || typeof window.MutationObserver > "u")
      return;
    const {
      MutationObserver: s
    } = window;
    return new s(r);
  }, [r, n]);
  return h.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function pc(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = dc(t), o = h.useMemo(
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
function U_(e) {
  return new ih(Ts(e), e);
}
function Pg(e, t, n) {
  t === void 0 && (t = U_);
  const [r, o] = h.useState(null);
  function s() {
    o((c) => {
      if (!e)
        return null;
      if (e.isConnected === !1) {
        var u;
        return (u = c ?? n) != null ? u : null;
      }
      const p = t(e);
      return JSON.stringify(c) === JSON.stringify(p) ? c : p;
    });
  }
  const l = W_({
    callback(c) {
      if (e)
        for (const u of c) {
          const {
            type: p,
            target: f
          } = u;
          if (p === "childList" && f instanceof HTMLElement && f.contains(e)) {
            s();
            break;
          }
        }
    }
  }), a = pc({
    callback: s
  });
  return Tn(() => {
    s(), e ? (a == null || a.observe(e), l == null || l.observe(document.body, {
      childList: !0,
      subtree: !0
    })) : (a == null || a.disconnect(), l == null || l.disconnect());
  }, [e]), r;
}
function G_(e) {
  const t = ch(e);
  return LS(e, t);
}
const _g = [];
function K_(e) {
  const t = h.useRef(e), n = Ds((r) => e ? r && r !== _g && e && t.current && e.parentNode === t.current.parentNode ? r : oh(e) : _g, [e]);
  return h.useEffect(() => {
    t.current = e;
  }, [e]), n;
}
function X_(e) {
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
  }, [o, e]), h.useMemo(() => e.length ? t ? Array.from(t.values()).reduce((s, l) => Oo(s, l), en) : US(e) : en, [e, t]);
}
function Ig(e, t) {
  t === void 0 && (t = []);
  const n = h.useRef(null);
  return h.useEffect(
    () => {
      n.current = null;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    t
  ), h.useEffect(() => {
    const r = e !== en;
    r && !n.current && (n.current = e), !r && n.current && (n.current = null);
  }, [e]), n.current ? ja(e, n.current) : en;
}
function Y_(e) {
  h.useEffect(
    () => {
      if (!uc)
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
function q_(e, t) {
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
function XS(e) {
  return h.useMemo(() => e ? S_(e) : null, [e]);
}
const Dg = [];
function Q_(e, t) {
  t === void 0 && (t = Ts);
  const [n] = e, r = XS(n ? lt(n) : null), [o, s] = h.useState(Dg);
  function l() {
    s(() => e.length ? e.map((c) => HS(c) ? r : new ih(t(c), c)) : Dg);
  }
  const a = pc({
    callback: l
  });
  return Tn(() => {
    a == null || a.disconnect(), l(), e.forEach((c) => a == null ? void 0 : a.observe(c));
  }, [e]), o;
}
function YS(e) {
  if (!e)
    return null;
  if (e.children.length > 1)
    return e;
  const t = e.children[0];
  return Is(t) ? t : e;
}
function Z_(e) {
  let {
    measure: t
  } = e;
  const [n, r] = h.useState(null), o = h.useCallback((u) => {
    for (const {
      target: p
    } of u)
      if (Is(p)) {
        r((f) => {
          const m = t(p);
          return f ? {
            ...f,
            width: m.width,
            height: m.height
          } : m;
        });
        break;
      }
  }, [t]), s = pc({
    callback: o
  }), l = h.useCallback((u) => {
    const p = YS(u);
    s == null || s.disconnect(), p && (s == null || s.observe(p)), r(p ? t(p) : null);
  }, [t, s]), [a, c] = wa(l);
  return h.useMemo(() => ({
    nodeRef: a,
    rect: n,
    setRef: c
  }), [n, a, c]);
}
const J_ = [{
  sensor: ah,
  options: {}
}, {
  sensor: sh,
  options: {}
}], eI = {
  current: {}
}, $l = {
  draggable: {
    measure: Cg
  },
  droppable: {
    measure: Cg,
    strategy: xs.WhileDragging,
    frequency: ff.Optimized
  },
  dragOverlay: {
    measure: Ts
  }
};
class Gi extends Map {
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
const tI = {
  activatorEvent: null,
  active: null,
  activeNode: null,
  activeNodeRect: null,
  collisions: null,
  containerNodeRect: null,
  draggableNodes: /* @__PURE__ */ new Map(),
  droppableRects: /* @__PURE__ */ new Map(),
  droppableContainers: /* @__PURE__ */ new Gi(),
  over: null,
  dragOverlay: {
    nodeRef: {
      current: null
    },
    rect: null,
    setRef: Ca
  },
  scrollableAncestors: [],
  scrollableAncestorRects: [],
  measuringConfiguration: $l,
  measureDroppableContainers: Ca,
  windowRect: null,
  measuringScheduled: !1
}, qS = {
  activatorEvent: null,
  activators: [],
  active: null,
  activeNodeRect: null,
  ariaDescribedById: {
    draggable: ""
  },
  dispatch: Ca,
  draggableNodes: /* @__PURE__ */ new Map(),
  over: null,
  measureDroppableContainers: Ca
}, Ms = /* @__PURE__ */ h.createContext(qS), QS = /* @__PURE__ */ h.createContext(tI);
function nI() {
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
      containers: new Gi()
    }
  };
}
function rI(e, t) {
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
      } = n, o = new Gi(e.droppable.containers);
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
      const l = new Gi(e.droppable.containers);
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
      const s = new Gi(e.droppable.containers);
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
function oI(e) {
  let {
    disabled: t
  } = e;
  const {
    active: n,
    activatorEvent: r,
    draggableNodes: o
  } = h.useContext(Ms), s = Sa(r), l = Sa(n == null ? void 0 : n.id);
  return h.useEffect(() => {
    if (!t && !r && s && l != null) {
      if (!rh(s) || document.activeElement === s.target)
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
        for (const p of [c.current, u.current]) {
          if (!p)
            continue;
          const f = qP(p);
          if (f) {
            f.focus();
            break;
          }
        }
      });
    }
  }, [r, t, o, l, s]), null;
}
function ZS(e, t) {
  let {
    transform: n,
    ...r
  } = t;
  return e != null && e.length ? e.reduce((o, s) => s({
    transform: o,
    ...r
  }), n) : n;
}
function iI(e) {
  return h.useMemo(
    () => ({
      draggable: {
        ...$l.draggable,
        ...e == null ? void 0 : e.draggable
      },
      droppable: {
        ...$l.droppable,
        ...e == null ? void 0 : e.droppable
      },
      dragOverlay: {
        ...$l.dragOverlay,
        ...e == null ? void 0 : e.dragOverlay
      }
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e == null ? void 0 : e.draggable, e == null ? void 0 : e.droppable, e == null ? void 0 : e.dragOverlay]
  );
}
function sI(e) {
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
  Tn(() => {
    if (!l && !a || !t) {
      s.current = !1;
      return;
    }
    if (s.current || !r)
      return;
    const u = t == null ? void 0 : t.node.current;
    if (!u || u.isConnected === !1)
      return;
    const p = n(u), f = LS(p, r);
    if (l || (f.x = 0), a || (f.y = 0), s.current = !0, Math.abs(f.x) > 0 || Math.abs(f.y) > 0) {
      const m = $S(u);
      m && m.scrollBy({
        top: f.y,
        left: f.x
      });
    }
  }, [t, l, a, r, n]);
}
const hc = /* @__PURE__ */ h.createContext({
  ...en,
  scaleX: 1,
  scaleY: 1
});
var Xn;
(function(e) {
  e[e.Uninitialized = 0] = "Uninitialized", e[e.Initializing = 1] = "Initializing", e[e.Initialized = 2] = "Initialized";
})(Xn || (Xn = {}));
const JS = /* @__PURE__ */ h.memo(function(t) {
  var n, r, o, s;
  let {
    id: l,
    accessibility: a,
    autoScroll: c = !0,
    children: u,
    sensors: p = J_,
    collisionDetection: f = OS,
    measuring: m,
    modifiers: d,
    ...g
  } = t;
  const x = h.useReducer(rI, void 0, nI), [j, v] = x, [y, w] = n_(), [b, C] = h.useState(Xn.Uninitialized), E = b === Xn.Initialized, {
    draggable: {
      active: k,
      nodes: S,
      translate: M
    },
    droppable: {
      containers: N
    }
  } = j, T = k != null ? S.get(k) : null, z = h.useRef({
    initial: null,
    translated: null
  }), P = h.useMemo(() => {
    var Ye;
    return k != null ? {
      id: k,
      // It's possible for the active node to unmount while dragging
      data: (Ye = T == null ? void 0 : T.data) != null ? Ye : eI,
      rect: z
    } : null;
  }, [k, T]), R = h.useRef(null), [_, L] = h.useState(null), [O, D] = h.useState(null), A = vs(g, Object.values(g)), I = fc("DndDescribedBy", l), $ = h.useMemo(() => N.getEnabled(), [N]), F = iI(m), {
    droppableRects: V,
    measureDroppableContainers: K,
    measuringScheduled: W
  } = B_($, {
    dragging: E,
    dependencies: [M.x, M.y],
    config: F.droppable
  }), G = $_(S, k), q = h.useMemo(() => O ? ba(O) : null, [O]), le = Nj(), oe = H_(G, F.draggable.measure);
  sI({
    activeNode: k != null ? S.get(k) : null,
    config: le.layoutShiftCompensation,
    initialRect: oe,
    measure: F.draggable.measure
  });
  const me = Pg(G, F.draggable.measure, oe), On = Pg(G ? G.parentElement : null), Y = h.useRef({
    activatorEvent: null,
    active: null,
    activeNode: G,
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
  }), ae = N.getNodeFor((n = Y.current.over) == null ? void 0 : n.id), ce = Z_({
    measure: F.dragOverlay.measure
  }), re = (r = ce.nodeRef.current) != null ? r : G, ne = E ? (o = ce.rect) != null ? o : me : null, he = !!(ce.nodeRef.current && ce.rect), yn = G_(he ? null : me), oo = XS(re ? lt(re) : null), zt = K_(E ? ae ?? G : null), Ln = Q_(zt), kr = ZS(d, {
    transform: {
      x: M.x - yn.x,
      y: M.y - yn.y,
      scaleX: 1,
      scaleY: 1
    },
    activatorEvent: O,
    active: P,
    activeNodeRect: me,
    containerNodeRect: On,
    draggingNodeRect: ne,
    over: Y.current.over,
    overlayNodeRect: ce.rect,
    scrollableAncestors: zt,
    scrollableAncestorRects: Ln,
    windowRect: oo
  }), Fs = q ? Oo(q, M) : null, As = X_(zt), mc = Ig(As), gc = Ig(As, [me]), $t = Oo(kr, mc), io = ne ? y_(ne, kr) : null, si = P && io ? f({
    active: P,
    collisionRect: io,
    droppableRects: V,
    droppableContainers: $,
    pointerCoordinates: Fs
  }) : null, fh = f_(si, "id"), [zn, ph] = h.useState(null), bj = he ? kr : Oo(kr, gc), Cj = g_(bj, (s = zn == null ? void 0 : zn.rect) != null ? s : null, me), vc = h.useRef(null), hh = h.useCallback(
    (Ye, gt) => {
      let {
        sensor: vt,
        options: $n
      } = gt;
      if (R.current == null)
        return;
      const Rt = S.get(R.current);
      if (!Rt)
        return;
      const yt = Ye.nativeEvent, nn = new vt({
        active: R.current,
        activeNode: Rt,
        event: yt,
        options: $n,
        // Sensors need to be instantiated with refs for arguments that change over time
        // otherwise they are frozen in time with the stale arguments
        context: Y,
        onAbort(We) {
          if (!S.get(We))
            return;
          const {
            onDragAbort: rn
          } = A.current, xn = {
            id: We
          };
          rn == null || rn(xn), y({
            type: "onDragAbort",
            event: xn
          });
        },
        onPending(We, Vn, rn, xn) {
          if (!S.get(We))
            return;
          const {
            onDragPending: ai
          } = A.current, Bn = {
            id: We,
            constraint: Vn,
            initialCoordinates: rn,
            offset: xn
          };
          ai == null || ai(Bn), y({
            type: "onDragPending",
            event: Bn
          });
        },
        onStart(We) {
          const Vn = R.current;
          if (Vn == null)
            return;
          const rn = S.get(Vn);
          if (!rn)
            return;
          const {
            onDragStart: xn
          } = A.current, li = {
            activatorEvent: yt,
            active: {
              id: Vn,
              data: rn.data,
              rect: z
            }
          };
          Mt.unstable_batchedUpdates(() => {
            xn == null || xn(li), C(Xn.Initializing), v({
              type: Me.DragStart,
              initialCoordinates: We,
              active: Vn
            }), y({
              type: "onDragStart",
              event: li
            }), L(vc.current), D(yt);
          });
        },
        onMove(We) {
          v({
            type: Me.DragMove,
            coordinates: We
          });
        },
        onEnd: so(Me.DragEnd),
        onCancel: so(Me.DragCancel)
      });
      vc.current = nn;
      function so(We) {
        return async function() {
          const {
            active: rn,
            collisions: xn,
            over: li,
            scrollAdjustedTranslate: ai
          } = Y.current;
          let Bn = null;
          if (rn && ai) {
            const {
              cancelDrop: ci
            } = A.current;
            Bn = {
              activatorEvent: yt,
              active: rn,
              collisions: xn,
              delta: ai,
              over: li
            }, We === Me.DragEnd && typeof ci == "function" && await Promise.resolve(ci(Bn)) && (We = Me.DragCancel);
          }
          R.current = null, Mt.unstable_batchedUpdates(() => {
            v({
              type: We
            }), C(Xn.Uninitialized), ph(null), L(null), D(null), vc.current = null;
            const ci = We === Me.DragEnd ? "onDragEnd" : "onDragCancel";
            if (Bn) {
              const yc = A.current[ci];
              yc == null || yc(Bn), y({
                type: ci,
                event: Bn
              });
            }
          });
        };
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [S]
  ), kj = h.useCallback((Ye, gt) => (vt, $n) => {
    const Rt = vt.nativeEvent, yt = S.get($n);
    if (
      // Another sensor is already instantiating
      R.current !== null || // No active draggable
      !yt || // Event has already been captured
      Rt.dndKit || Rt.defaultPrevented
    )
      return;
    const nn = {
      active: yt
    };
    Ye(vt, gt.options, nn) === !0 && (Rt.dndKit = {
      capturedBy: gt.sensor
    }, R.current = $n, hh(vt, gt));
  }, [S, hh]), mh = V_(p, kj);
  Y_(p), Tn(() => {
    me && b === Xn.Initializing && C(Xn.Initialized);
  }, [me, b]), h.useEffect(
    () => {
      const {
        onDragMove: Ye
      } = A.current, {
        active: gt,
        activatorEvent: vt,
        collisions: $n,
        over: Rt
      } = Y.current;
      if (!gt || !vt)
        return;
      const yt = {
        active: gt,
        activatorEvent: vt,
        collisions: $n,
        delta: {
          x: $t.x,
          y: $t.y
        },
        over: Rt
      };
      Mt.unstable_batchedUpdates(() => {
        Ye == null || Ye(yt), y({
          type: "onDragMove",
          event: yt
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [$t.x, $t.y]
  ), h.useEffect(
    () => {
      const {
        active: Ye,
        activatorEvent: gt,
        collisions: vt,
        droppableContainers: $n,
        scrollAdjustedTranslate: Rt
      } = Y.current;
      if (!Ye || R.current == null || !gt || !Rt)
        return;
      const {
        onDragOver: yt
      } = A.current, nn = $n.get(fh), so = nn && nn.rect.current ? {
        id: nn.id,
        rect: nn.rect.current,
        data: nn.data,
        disabled: nn.disabled
      } : null, We = {
        active: Ye,
        activatorEvent: gt,
        collisions: vt,
        delta: {
          x: Rt.x,
          y: Rt.y
        },
        over: so
      };
      Mt.unstable_batchedUpdates(() => {
        ph(so), yt == null || yt(We), y({
          type: "onDragOver",
          event: We
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [fh]
  ), Tn(() => {
    Y.current = {
      activatorEvent: O,
      active: P,
      activeNode: G,
      collisionRect: io,
      collisions: si,
      droppableRects: V,
      draggableNodes: S,
      draggingNode: re,
      draggingNodeRect: ne,
      droppableContainers: N,
      over: zn,
      scrollableAncestors: zt,
      scrollAdjustedTranslate: $t
    }, z.current = {
      initial: ne,
      translated: io
    };
  }, [P, G, si, io, S, re, ne, V, N, zn, zt, $t]), O_({
    ...le,
    delta: M,
    draggingRect: io,
    pointerCoordinates: Fs,
    scrollableAncestors: zt,
    scrollableAncestorRects: Ln
  });
  const Ej = h.useMemo(() => ({
    active: P,
    activeNode: G,
    activeNodeRect: me,
    activatorEvent: O,
    collisions: si,
    containerNodeRect: On,
    dragOverlay: ce,
    draggableNodes: S,
    droppableContainers: N,
    droppableRects: V,
    over: zn,
    measureDroppableContainers: K,
    scrollableAncestors: zt,
    scrollableAncestorRects: Ln,
    measuringConfiguration: F,
    measuringScheduled: W,
    windowRect: oo
  }), [P, G, me, O, si, On, ce, S, N, V, zn, K, zt, Ln, F, W, oo]), Rj = h.useMemo(() => ({
    activatorEvent: O,
    activators: mh,
    active: P,
    activeNodeRect: me,
    ariaDescribedById: {
      draggable: I
    },
    dispatch: v,
    draggableNodes: S,
    over: zn,
    measureDroppableContainers: K
  }), [O, mh, P, me, v, I, S, zn, K]);
  return Q.createElement(AS.Provider, {
    value: w
  }, Q.createElement(Ms.Provider, {
    value: Rj
  }, Q.createElement(QS.Provider, {
    value: Ej
  }, Q.createElement(hc.Provider, {
    value: Cj
  }, u)), Q.createElement(oI, {
    disabled: (a == null ? void 0 : a.restoreFocus) === !1
  })), Q.createElement(i_, {
    ...a,
    hiddenTextDescribedById: I
  }));
  function Nj() {
    const Ye = (_ == null ? void 0 : _.autoScrollEnabled) === !1, gt = typeof c == "object" ? c.enabled === !1 : c === !1, vt = E && !Ye && !gt;
    return typeof c == "object" ? {
      ...c,
      enabled: vt
    } : {
      enabled: vt
    };
  }
}), lI = /* @__PURE__ */ h.createContext(null), Tg = "button", aI = "Draggable";
function ej(e) {
  let {
    id: t,
    data: n,
    disabled: r = !1,
    attributes: o
  } = e;
  const s = fc(aI), {
    activators: l,
    activatorEvent: a,
    active: c,
    activeNodeRect: u,
    ariaDescribedById: p,
    draggableNodes: f,
    over: m
  } = h.useContext(Ms), {
    role: d = Tg,
    roleDescription: g = "draggable",
    tabIndex: x = 0
  } = o ?? {}, j = (c == null ? void 0 : c.id) === t, v = h.useContext(j ? hc : lI), [y, w] = wa(), [b, C] = wa(), E = q_(l, t), k = vs(n);
  Tn(
    () => (f.set(t, {
      id: t,
      key: s,
      node: y,
      activatorNode: b,
      data: k
    }), () => {
      const M = f.get(t);
      M && M.key === s && f.delete(t);
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [f, t]
  );
  const S = h.useMemo(() => ({
    role: d,
    tabIndex: x,
    "aria-disabled": r,
    "aria-pressed": j && d === Tg ? !0 : void 0,
    "aria-roledescription": g,
    "aria-describedby": p.draggable
  }), [r, d, x, j, g, p.draggable]);
  return {
    active: c,
    activatorEvent: a,
    activeNodeRect: u,
    attributes: S,
    isDragging: j,
    listeners: r ? void 0 : E,
    node: y,
    over: m,
    setNodeRef: w,
    setActivatorNodeRef: C,
    transform: v
  };
}
function cI() {
  return h.useContext(QS);
}
const uI = "Droppable", dI = {
  timeout: 25
};
function uh(e) {
  let {
    data: t,
    disabled: n = !1,
    id: r,
    resizeObserverConfig: o
  } = e;
  const s = fc(uI), {
    active: l,
    dispatch: a,
    over: c,
    measureDroppableContainers: u
  } = h.useContext(Ms), p = h.useRef({
    disabled: n
  }), f = h.useRef(!1), m = h.useRef(null), d = h.useRef(null), {
    disabled: g,
    updateMeasurementsFor: x,
    timeout: j
  } = {
    ...dI,
    ...o
  }, v = vs(x ?? r), y = h.useCallback(
    () => {
      if (!f.current) {
        f.current = !0;
        return;
      }
      d.current != null && clearTimeout(d.current), d.current = setTimeout(() => {
        u(Array.isArray(v.current) ? v.current : [v.current]), d.current = null;
      }, j);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [j]
  ), w = pc({
    callback: y,
    disabled: g || !l
  }), b = h.useCallback((S, M) => {
    w && (M && (w.unobserve(M), f.current = !1), S && w.observe(S));
  }, [w]), [C, E] = wa(b), k = vs(t);
  return h.useEffect(() => {
    !w || !C.current || (w.disconnect(), f.current = !1, w.observe(C.current));
  }, [C, w]), h.useEffect(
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
    n !== p.current.disabled && (a({
      type: Me.SetDroppableDisabled,
      id: r,
      key: s,
      disabled: n
    }), p.current.disabled = n);
  }, [r, s, n, a]), {
    active: l,
    rect: m,
    isOver: (c == null ? void 0 : c.id) === r,
    node: C,
    over: c,
    setNodeRef: E
  };
}
function fI(e) {
  let {
    animation: t,
    children: n
  } = e;
  const [r, o] = h.useState(null), [s, l] = h.useState(null), a = Sa(n);
  return !n && !r && a && o(a), Tn(() => {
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
  }, [t, r, s]), Q.createElement(Q.Fragment, null, n, r ? h.cloneElement(r, {
    ref: l
  }) : null);
}
const pI = {
  x: 0,
  y: 0,
  scaleX: 1,
  scaleY: 1
};
function hI(e) {
  let {
    children: t
  } = e;
  return Q.createElement(Ms.Provider, {
    value: qS
  }, Q.createElement(hc.Provider, {
    value: pI
  }, t));
}
const mI = {
  position: "fixed",
  touchAction: "none"
}, gI = (e) => rh(e) ? "transform 250ms ease" : void 0, vI = /* @__PURE__ */ h.forwardRef((e, t) => {
  let {
    as: n,
    activatorEvent: r,
    adjustScale: o,
    children: s,
    className: l,
    rect: a,
    style: c,
    transform: u,
    transition: p = gI
  } = e;
  if (!a)
    return null;
  const f = o ? u : {
    ...u,
    scaleX: 1,
    scaleY: 1
  }, m = {
    ...mI,
    width: a.width,
    height: a.height,
    top: a.top,
    left: a.left,
    transform: ys.Transform.toString(f),
    transformOrigin: o && r ? a_(r, a) : void 0,
    transition: typeof p == "function" ? p(r) : p,
    ...c
  };
  return Q.createElement(n, {
    className: l,
    style: m,
    ref: t
  }, s);
}), yI = (e) => (t) => {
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
}, xI = (e) => {
  let {
    transform: {
      initial: t,
      final: n
    }
  } = e;
  return [{
    transform: ys.Transform.toString(t)
  }, {
    transform: ys.Transform.toString(n)
  }];
}, wI = {
  duration: 250,
  easing: "ease",
  keyframes: xI,
  sideEffects: /* @__PURE__ */ yI({
    styles: {
      active: {
        opacity: "0"
      }
    }
  })
};
function SI(e) {
  let {
    config: t,
    draggableNodes: n,
    droppableContainers: r,
    measuringConfiguration: o
  } = e;
  return dc((s, l) => {
    if (t === null)
      return;
    const a = n.get(s);
    if (!a)
      return;
    const c = a.node.current;
    if (!c)
      return;
    const u = YS(l);
    if (!u)
      return;
    const {
      transform: p
    } = lt(l).getComputedStyle(l), f = zS(p);
    if (!f)
      return;
    const m = typeof t == "function" ? t : jI(t);
    return GS(c, o.draggable.measure), m({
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
      transform: f
    });
  });
}
function jI(e) {
  const {
    duration: t,
    easing: n,
    sideEffects: r,
    keyframes: o
  } = {
    ...wI,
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
    const p = {
      x: a.rect.left - l.rect.left,
      y: a.rect.top - l.rect.top
    }, f = {
      scaleX: c.scaleX !== 1 ? l.rect.width * c.scaleX / a.rect.width : 1,
      scaleY: c.scaleY !== 1 ? l.rect.height * c.scaleY / a.rect.height : 1
    }, m = {
      x: c.x - p.x,
      y: c.y - p.y,
      ...f
    }, d = o({
      ...u,
      active: l,
      dragOverlay: a,
      transform: {
        initial: c,
        final: m
      }
    }), [g] = d, x = d[d.length - 1];
    if (JSON.stringify(g) === JSON.stringify(x))
      return;
    const j = r == null ? void 0 : r({
      active: l,
      dragOverlay: a,
      ...u
    }), v = a.node.animate(d, {
      duration: t,
      easing: n,
      fill: "forwards"
    });
    return new Promise((y) => {
      v.onfinish = () => {
        j == null || j(), y();
      };
    });
  };
}
let Mg = 0;
function bI(e) {
  return h.useMemo(() => {
    if (e != null)
      return Mg++, Mg;
  }, [e]);
}
const tj = /* @__PURE__ */ Q.memo((e) => {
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
    activatorEvent: p,
    active: f,
    activeNodeRect: m,
    containerNodeRect: d,
    draggableNodes: g,
    droppableContainers: x,
    dragOverlay: j,
    over: v,
    measuringConfiguration: y,
    scrollableAncestors: w,
    scrollableAncestorRects: b,
    windowRect: C
  } = cI(), E = h.useContext(hc), k = bI(f == null ? void 0 : f.id), S = ZS(l, {
    activatorEvent: p,
    active: f,
    activeNodeRect: m,
    containerNodeRect: d,
    draggingNodeRect: j.rect,
    over: v,
    overlayNodeRect: j.rect,
    scrollableAncestors: w,
    scrollableAncestorRects: b,
    transform: E,
    windowRect: C
  }), M = ch(m), N = SI({
    config: r,
    draggableNodes: g,
    droppableContainers: x,
    measuringConfiguration: y
  }), T = M ? j.setRef : void 0;
  return Q.createElement(hI, null, Q.createElement(fI, {
    animation: N
  }, f && k ? Q.createElement(vI, {
    key: k,
    id: f.id,
    ref: T,
    as: a,
    activatorEvent: p,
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
function nj() {
  return s_(
    bg(ah, {
      activationConstraint: { distance: 6 }
    }),
    bg(sh)
  );
}
function rj(e) {
  return {
    onDragStart: ({ active: t }) => `已拿起${e(String(t.id))}。`,
    onDragOver: ({ active: t, over: n }) => n ? `${e(String(t.id))}已移到${e(String(n.id))}上方。` : `${e(String(t.id))}不在可放下的位置上方。`,
    onDragEnd: ({ active: t, over: n }) => n ? `${e(String(t.id))}已放下到${e(String(n.id))}。` : `${e(String(t.id))}已放回原处。`,
    onDragCancel: ({ active: t }) => `已取消拖动，${e(String(t.id))}回到原处。`
  };
}
const oj = "按空格或回车拿起，用方向键移动，再按空格或回车放下，按 Esc 取消。", ij = (e) => {
  const t = m_(e);
  return t.length > 0 ? t : OS(e);
};
function sj({ nodes: e }) {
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
      children: e.map((t, n) => Q.createElement(t.tag, { key: n, ...t.attrs }))
    }
  );
}
const CI = {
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
function kI({ view: e }) {
  return /* @__PURE__ */ i.jsx("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.9", children: CI[e] });
}
function pf(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function lj(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => lj(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function ju(e, t, n) {
  const r = [];
  for (let a = 0; a < e.length; a += t) r.push(e.slice(a, a + t));
  const o = Math.max(0, ...r.map((a) => a.reduce((c, u) => c + u.width, 0) + (a.length - 1) * n));
  let s = 0;
  const l = [];
  for (const a of r) {
    let c = 0;
    for (const u of a)
      u.roots.forEach((p) => {
        pf(p, c, s), l.push(p);
      }), c += u.width + n;
    s += Math.max(...a.map((u) => u.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, s - n) };
}
function EI(e, t, n) {
  let r = 0;
  const o = (x) => {
    r++;
    const { reports: j, ...v } = x;
    return { ...v, reports: j.map(o) };
  }, s = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), a = n.sparsePadding + (n.padding - n.sparsePadding) * l, c = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!s.length) return { roots: [], width: 0, height: 0, maxFitZoom: c };
  const u = Math.max(1, t.width - n.padding), p = Math.max(1, t.height - n.padding), f = (x) => Math.min(u / x.width, p / x.height, c), m = (x) => {
    const j = (y, w) => {
      const b = y.reports, C = b.length > 0, E = C ? w === 0 ? 1 : 2 : 3, k = E === 1 ? n.leaderWidth : E === 2 ? n.managerWidth : n.memberWidth, S = E === 1 ? n.leaderHeight : E === 2 ? n.managerHeight : n.memberHeight, M = b.map((_) => j(_, w + 1)), N = M.filter((_) => _.roots[0].leader), T = M.filter((_) => !_.roots[0].leader), z = N.length && T.length ? [...N, ju(T, 1, n.gap)] : M, P = ju(z, x, n.gap), R = Math.max(k, P.width);
      return P.roots.forEach((_) => pf(_, (R - P.width) / 2, S + n.levelGap)), {
        roots: [{
          id: y.id,
          name: y.name,
          role: y.role,
          status: y.status,
          emp: y.emp,
          x: (R - k) / 2,
          y: 0,
          width: k,
          height: S,
          depth: w,
          tier: E,
          leader: C,
          children: P.roots
        }],
        width: R,
        height: S + (P.roots.length ? n.levelGap + P.height : 0)
      };
    }, v = ju(s.map((y) => j(y, 0)), x, n.levelGap);
    return { ...v, width: v.width + a * 2, height: v.height + a * 2 };
  };
  let d = m(1), g = -1 / 0;
  for (let x = 1; x <= 6; x++) {
    const j = x === 1 ? d : m(x), v = f(j), y = j.width * j.height * v * v / Math.max(1, t.width * t.height), w = v * (0.8 + y * 0.2);
    w > g && (d = j, g = w);
  }
  return d.roots.forEach((x) => {
    pf(x, a, a), lj(x);
  }), { ...d, maxFitZoom: c };
}
function RI(e, t) {
  const n = [], r = (o) => {
    if (!o.children.length) return;
    const s = /* @__PURE__ */ new Map();
    for (const m of o.children) {
      const d = s.get(m.x) ?? [];
      d.push(m), s.set(m.x, d);
    }
    const l = [];
    for (const m of s.values())
      m.sort((d, g) => d.y - g.y), m.forEach((d, g) => l.push({
        child: d,
        x: d.x - t * (g + 1) / (m.length + 1),
        port: 0
      }));
    l.sort((m, d) => m.x - d.x), l.forEach((m, d) => {
      m.port = o.x + t / 2 + (o.width - t) * (d + 1) / (l.length + 1);
    });
    const a = l.filter((m) => m.x < m.port), c = l.filter((m) => m.x >= m.port).reverse(), u = [...a, ...c], p = o.y + o.height, f = Math.min(...o.children.map((m) => m.y));
    u.forEach((m, d) => {
      const g = p + (f - p) * (d + 1) / (u.length + 1), x = m.child.y + m.child.height / 2, j = [
        { x: m.port, y: p },
        { x: m.port, y: g },
        { x: m.x, y: g },
        { x: m.x, y: x },
        { x: m.child.x, y: x }
      ];
      n.push({
        parent: o,
        child: m.child,
        points: j,
        path: j.map((v, y) => `${y ? "L" : "M"} ${v.x} ${v.y}`).join(" ")
      });
    }), o.children.forEach(r);
  };
  return e.forEach(r), n;
}
function aj(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function NI(e, t) {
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
    aj(c, n, t) ? o.push(u) : r.get(c.parentAgentId).reports.push(u);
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
function PI(e, t, n) {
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
function cj(e, t) {
  const n = new Map(e.map((r) => [r.id, r]));
  return !e.some((r) => aj(r, n, t) && /总负责人/.test(r.role || ""));
}
const Fg = {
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
}, _I = [
  { view: "work", label: "工作" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" }
];
function II({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsx(i.Fragment, { children: _I.map((n) => /* @__PURE__ */ i.jsxs(
    "button",
    {
      type: "button",
      "data-v": n.view,
      className: n.view === e.current ? "on" : "",
      onClick: () => t.onShow(n.view),
      children: [
        /* @__PURE__ */ i.jsx(kI, { view: n.view }),
        n.label
      ]
    },
    n.view
  )) });
}
function Ag({ id: e, name: t }) {
  const { isOver: n, setNodeRef: r } = uh({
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
function DI({
  node: e,
  snap: t,
  bridge: n
}) {
  const r = e.emp, o = PI(t.employees, r.id, t.jarvisId), s = o.length ? o.map((p) => p.name).join(" ← ") : "JARVIS 总负责人", { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = ej({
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
                /* @__PURE__ */ i.jsx(HN, { snap: {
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
function Og({ snap: e, bridge: t }) {
  const n = nj(), [r, o] = h.useState(""), s = cj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "var(--sp-2) 0 var(--sp-4)" }, children: [
    /* @__PURE__ */ i.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ i.jsx("div", { style: { color: "var(--ink3)", fontSize: "var(--fs-13)" }, children: "管理所有空间与员工" })
  ] }) : null, l = e.formationText ? /* @__PURE__ */ i.jsx("div", { className: "next-steps", role: "status", children: e.formationText }) : null;
  if (!e.employees.length)
    return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      s,
      l,
      /* @__PURE__ */ i.jsx(
        Oe,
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
  const a = NI(e.employees, e.jarvisId), c = EI(
    a,
    { width: e.availWidth, height: 720 },
    Fg
  ), u = RI(c.roots, Fg.gap), p = [];
  (function j(v) {
    for (const y of v)
      p.push(y), j(y.children);
  })(c.roots);
  const f = Math.max(0.45, Math.min(1, e.availWidth / c.width)), m = (j) => {
    var v, y;
    if (j.startsWith("emp:"))
      return "员工" + (((v = e.employees.find((w) => w.id === j.slice(4))) == null ? void 0 : v.name) ?? "");
    if (j.startsWith("space:")) {
      const w = j.slice(6);
      return w ? "空间" + (((y = e.spaces.find((b) => b.id === w)) == null ? void 0 : y.name) ?? "") : "暂不归属空间";
    }
    return j;
  };
  function d(j) {
    o(String(j.active.id));
  }
  function g(j) {
    var E;
    o("");
    const v = String(((E = j.active.data.current) == null ? void 0 : E.employeeId) ?? ""), y = j.over;
    if (!v || !y) return;
    const w = y.data.current || {};
    if (w.kind !== "space") return;
    const b = e.employees.find((k) => k.id === v), C = String(w.companyId ?? "");
    b && b.companyId !== C && t.onMoveEmployee(v, C);
  }
  const x = e.employees.find(
    (j) => "emp:" + j.id === r
  );
  return /* @__PURE__ */ i.jsxs(
    JS,
    {
      sensors: n,
      collisionDetection: ij,
      onDragStart: d,
      onDragEnd: g,
      onDragCancel: () => o(""),
      accessibility: {
        announcements: rj(m),
        screenReaderInstructions: { draggable: oj }
      },
      children: [
        s,
        l,
        e.spaces.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖员工到空间改归属", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "拖员工到空间改归属：" }),
          e.spaces.map((j) => /* @__PURE__ */ i.jsx(Ag, { id: j.id, name: j.name }, j.id)),
          /* @__PURE__ */ i.jsx(Ag, { id: "", name: "暂不归属空间" })
        ] }),
        /* @__PURE__ */ i.jsx("div", { className: "org-scroll", children: /* @__PURE__ */ i.jsx("div", { className: "org-sizer", style: {
          width: Math.round(c.width * f),
          height: Math.round(c.height * f)
        }, children: /* @__PURE__ */ i.jsxs("div", { className: "org-canvas", style: {
          width: c.width,
          height: c.height,
          transform: `scale(${f})`
        }, children: [
          /* @__PURE__ */ i.jsx("svg", { className: "org-edges", width: c.width, height: c.height, "aria-hidden": "true", children: u.map((j, v) => /* @__PURE__ */ i.jsx("path", { d: j.path }, v)) }),
          p.map((j) => /* @__PURE__ */ i.jsx(DI, { node: j, snap: e, bridge: t }, j.id))
        ] }) }) }),
        /* @__PURE__ */ i.jsx(tj, { children: x ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: x.name }) }) : null })
      ]
    }
  );
}
let ki = null;
function TI() {
  if (!ki) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), ki = import(e + "assets/org-flow.js"), ki.catch(() => {
      ki = null;
    });
  }
  return ki;
}
function MI({ snap: e, bridge: t }) {
  const n = h.useRef(null), r = h.useRef(null), o = h.useRef(e);
  o.current = e;
  const s = h.useRef(t);
  s.current = t;
  const [l, a] = h.useState("loading"), c = e.employees.length > 0;
  if (h.useEffect(() => {
    if (!c) return;
    let p = !1;
    return TI().then((f) => {
      p || !n.current || (r.current ? r.current.update(o.current) : r.current = f.mount(n.current, o.current, {
        onPick: (m) => s.current.onPick(m)
      }), a("ready"));
    }).catch(() => {
      p || a("failed");
    }), () => {
      p = !0;
    };
  }, [c, e]), h.useEffect(() => () => {
    var p;
    (p = r.current) == null || p.unmount(), r.current = null;
  }, []), !c) return /* @__PURE__ */ i.jsx(Og, { snap: e, bridge: t });
  const u = cj(e.employees, e.jarvisId) ? /* @__PURE__ */ i.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "8px 0 16px" }, children: [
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
      /* @__PURE__ */ i.jsx(Og, { snap: e, bridge: t })
    ] }) : null
  ] });
}
function FI({ items: e, bridge: t }) {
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
function AI({ cards: e, bridge: t }) {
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
      Oe,
      {
        variant: "page",
        title: "还没有空间",
        text: "点左上角空间菜单里的「＋ 建空间」创建第一个。"
      }
    )
  ] });
}
function OI(e, t) {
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
      let p;
      for (const v of u)
        if (a.get(v) && v !== c.dataset.emp) {
          p = a.get(v);
          break;
        }
      if (p || n.querySelectorAll(
        '.ls-actor[data-activity="collaborating"]'
      ).forEach((y) => {
        !p && y !== c && (p = y);
      }), !p) return;
      const f = c.getBoundingClientRect(), m = p.getBoundingClientRect();
      if (!f.width || !m.width) return;
      const d = (m.left + m.width / 2 - (f.left + f.width / 2)) * 0.32;
      let g = Math.max(-64, Math.min(64, d));
      Math.abs(g) < 22 && (g = (c.dataset.emp || "") < (p.dataset.emp || "") ? 26 : -26);
      const x = Math.max(-16, Math.min(
        16,
        (m.top + m.height / 2 - (f.top + f.height / 2)) * 0.18
      ));
      c.style.transform = `translate(${g.toFixed(1)}px,${x.toFixed(1)}px)`;
      const j = c.querySelector(".ls-face");
      j && (j.style.transform = g < -4 ? "scaleX(-1)" : "");
    }), l;
  }, [e, t]);
}
function LI({ snap: e, bridge: t }) {
  const n = h.useRef(null);
  return OI(n, JSON.stringify(e.zones)), /* @__PURE__ */ i.jsxs("div", { className: "ls-stage", "data-company": e.id, ref: n, children: [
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
      Oe,
      {
        className: "ls-empty",
        text: "这个空间还没有 Bot。创建员工时选这个空间，吉祥物会自动出现在舞台上。"
      }
    )
  ] });
}
const hl = { color: "var(--ink3)", fontSize: "var(--fs-13)" };
function zI({ snap: e, bridge: t }) {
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
    /* @__PURE__ */ i.jsx(LI, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsxs("div", { className: "sp-grid", children: [
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "部门与成员状态" }),
        e.groups.map((c) => /* @__PURE__ */ i.jsxs(Q.Fragment, { children: [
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
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: hl, children: "还没有任务，在下面派第一个活。" }),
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
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: hl, children: "协作动态会出现在这里。" })
      ] }),
      /* @__PURE__ */ i.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ i.jsx("h3", { children: "成果区" }),
        e.outputs.length ? e.outputs.map((c, u) => /* @__PURE__ */ i.jsxs("div", { className: "sp-act", children: [
          "📄 ",
          c
        ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: hl, children: "成果会沉淀在这里。" })
      ] })
    ] }),
    /* @__PURE__ */ i.jsxs("div", { className: "sp-card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ i.jsx("h3", { children: "空间聊天" }),
      e.msgs.length ? e.msgs.map((c, u) => /* @__PURE__ */ i.jsxs("div", { className: "sp-msg" + (c.me ? " me" : ""), children: [
        /* @__PURE__ */ i.jsx("b", { children: c.fromName }),
        " ",
        /* @__PURE__ */ i.jsx("small", { style: { color: "var(--ink3)" }, children: c.t }),
        /* @__PURE__ */ i.jsx("div", { className: "bub", children: c.text })
      ] }, u)) : /* @__PURE__ */ i.jsx("p", { style: hl, children: "在空间里说话，成员 Bot 都看得见。" }),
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
const bu = {
  display: "flex",
  gap: "var(--sp-2)",
  flexWrap: "wrap",
  alignItems: "center",
  marginBottom: "var(--sp-3)"
};
function $I({ snap: e, bridge: t }) {
  const [n, r] = h.useState(e.q);
  return h.useEffect(() => {
    r(e.q);
  }, [e.q]), /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs("div", { style: bu, children: [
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
    /* @__PURE__ */ i.jsxs("div", { style: bu, children: [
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
    /* @__PURE__ */ i.jsxs("div", { style: bu, children: [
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
    e.live && e.locked ? /* @__PURE__ */ i.jsx(Oe, { variant: "page", title: "保险库已锁定", text: "解锁后才能查看条目列表。" }) : e.entries.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.entries.map((o) => /* @__PURE__ */ i.jsxs("div", { className: "card", "data-vault-entry": o.id, children: [
      /* @__PURE__ */ i.jsxs("div", { style: {
        display: "flex",
        gap: "var(--sp-3)",
        alignItems: "center",
        flexWrap: "wrap"
      }, children: [
        /* @__PURE__ */ i.jsx("b", { style: { flex: "1 1 160px", minWidth: 0 }, children: o.label }),
        /* @__PURE__ */ i.jsx("span", { className: "chip", children: o.typeLabel }),
        /* @__PURE__ */ i.jsx(BN, { snap: {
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
      Oe,
      {
        variant: "page",
        title: "还没有条目",
        text: "添加第一条登录信息、支付卡、联系信息或环境密钥。"
      }
    )
  ] });
}
const Cu = /* @__PURE__ */ new Map();
function fo(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = Cu.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    Cu.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = br(n), r._jcEl = n, Cu.set(e, r)), r.render(t), !0;
}
function sT(e) {
  return {
    renderNav(t, n) {
      return fo(t, /* @__PURE__ */ i.jsx(II, { snap: n, bridge: e.nav }));
    },
    renderOrg(t, n) {
      return fo(t, /* @__PURE__ */ i.jsx(MI, { snap: n, bridge: e.org }));
    },
    renderSpaces(t, n) {
      return fo(t, /* @__PURE__ */ i.jsx(FI, { items: n, bridge: e.spaces }));
    },
    renderSpacePage(t, n) {
      return fo(t, n ? /* @__PURE__ */ i.jsx(AI, { cards: n, bridge: e.spaces }) : null);
    },
    renderCompany(t, n) {
      return fo(t, n ? /* @__PURE__ */ i.jsx(zI, { snap: n, bridge: e.company }) : null);
    },
    renderVault(t, n) {
      return fo(t, n ? /* @__PURE__ */ i.jsx($I, { snap: n, bridge: e.vault }) : null);
    }
  };
}
/*!
* tabbable 6.5.3
* @license MIT, https://github.com/focus-trap/tabbable/blob/master/LICENSE
*/
var uj = [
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
], Ea = /* @__PURE__ */ uj.join(","), dj = typeof Element > "u", vr = dj ? function() {
} : Element.prototype.matches || Element.prototype.msMatchesSelector || Element.prototype.webkitMatchesSelector, fj = !dj && Element.prototype.getRootNode ? function(e) {
  return e == null || e.getRootNode == null ? void 0 : e.getRootNode();
} : function(e) {
  return e == null ? void 0 : e.ownerDocument;
}, ws = function(t, n) {
  n === void 0 && (n = !0);
  var r = !!(t != null && t.hasAttribute != null && t.hasAttribute("inert")), o = r || n && t && // closest does not exist on shadow roots, so we fall back to a manual
  // lookup upward, in case it is not defined.
  (typeof t.closest == "function" ? t.closest("[inert]") : ws(t.parentNode));
  return o;
}, VI = function(t) {
  if (t.tagName !== "DIALOG" || !t.open)
    return !1;
  try {
    return vr.call(t, ":modal");
  } catch {
    return !1;
  }
}, pj = function(t) {
  for (var n = t; n; ) {
    if (ws(n, !1))
      return !0;
    if (VI(n))
      return !1;
    var r = n.assignedSlot || n.parentNode;
    n = (r == null ? void 0 : r.nodeType) === 11 && r.host ? r.host : r;
  }
  return !1;
}, BI = function(t) {
  var n, r = t == null || t.getAttribute == null || (n = t.getAttribute("contenteditable")) == null ? void 0 : n.toLowerCase();
  return r === "" || r === "true" || r === "plaintext-only";
}, hj = function(t, n, r) {
  if (ws(t))
    return [];
  var o = Array.prototype.slice.apply(t.querySelectorAll(Ea));
  return n && vr.call(t, Ea) && o.unshift(t), o = o.filter(r), o;
}, Ra = function(t, n, r) {
  for (var o = [], s = Array.from(t); s.length; ) {
    var l = s.shift();
    if (!ws(l, !1))
      if (l.tagName === "SLOT") {
        var a = l.assignedElements(), c = a.length ? a : l.children, u = Ra(c, !0, r);
        r.flatten ? o.push.apply(o, u) : o.push({
          scopeParent: l,
          candidates: u
        });
      } else {
        var p = vr.call(l, Ea);
        p && r.filter(l) && (n || !t.includes(l)) && o.push(l);
        var f = l.shadowRoot || // check for an undisclosed shadow
        typeof r.getShadowRoot == "function" && r.getShadowRoot(l), m = !ws(f, !1) && (!r.shadowRootFilter || r.shadowRootFilter(l));
        if (f && m) {
          var d = Ra(f === !0 ? l.children : f.children, !0, r);
          r.flatten ? o.push.apply(o, d) : o.push({
            scopeParent: l,
            candidates: d
          });
        } else
          s.unshift.apply(s, l.children);
      }
  }
  return o;
}, mj = function(t) {
  return !isNaN(parseInt(t.getAttribute("tabindex"), 10));
}, Dr = function(t) {
  if (!t)
    throw new Error("No node provided");
  return t.tabIndex < 0 && (/^(AUDIO|VIDEO|DETAILS)$/.test(t.tagName) || BI(t)) && !mj(t) ? 0 : t.tabIndex;
}, HI = function(t, n) {
  var r = Dr(t);
  return r < 0 && n && !mj(t) ? 0 : r;
}, WI = function(t, n) {
  return t.tabIndex === n.tabIndex ? t.documentOrder - n.documentOrder : t.tabIndex - n.tabIndex;
}, gj = function(t) {
  return t.tagName === "INPUT";
}, UI = function(t) {
  return gj(t) && t.type === "hidden";
}, GI = function(t) {
  var n = t.tagName === "DETAILS" && Array.prototype.slice.apply(t.children).some(function(r) {
    return r.tagName === "SUMMARY";
  });
  return n;
}, KI = function(t, n) {
  for (var r = 0; r < t.length; r++)
    if (t[r].checked && t[r].form === n)
      return t[r];
}, XI = function(t) {
  if (!t.name)
    return !0;
  var n = t.form || fj(t), r = function(a) {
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
  var s = KI(o, t.form);
  return !s || s === t;
}, YI = function(t) {
  return gj(t) && t.type === "radio";
}, qI = function(t) {
  return YI(t) && !XI(t);
}, Lg = function(t) {
  var n = t.getBoundingClientRect(), r = n.width, o = n.height;
  return r === 0 && o === 0;
}, QI = function(t, n) {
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
  var c = vr.call(t, "details>summary:first-of-type"), u = c ? t.parentElement : t;
  if (vr.call(u, "details:not([open]) *"))
    return !0;
  if (!r || r === "full" || // full-native can run this branch when it falls through in case
  // Element#checkVisibility is unsupported
  r === "full-native" || r === "legacy-full") {
    if (typeof o == "function") {
      for (var p = t; t; ) {
        var f = t.parentElement, m = fj(t);
        if (f && !f.shadowRoot && o(f) === !0)
          return Lg(t);
        t.assignedSlot ? t = t.assignedSlot : !f && m !== t.ownerDocument ? t = m.host : t = f;
      }
      t = p;
    }
    if (t.isConnected)
      return !t.getClientRects().length;
    if (r !== "legacy-full")
      return !0;
  } else if (r === "non-zero-area")
    return Lg(t);
  return !1;
}, ZI = function(t) {
  if (/^(INPUT|BUTTON|SELECT|TEXTAREA)$/.test(t.tagName))
    for (var n = t.parentElement; n; ) {
      if (n.tagName === "FIELDSET" && n.disabled) {
        for (var r = 0; r < n.children.length; r++) {
          var o = n.children.item(r);
          if (o.tagName === "LEGEND")
            return vr.call(n, "fieldset[disabled] *") ? !0 : !o.contains(t);
        }
        return !0;
      }
      n = n.parentElement;
    }
  return !1;
}, Na = function(t, n) {
  return !(n.disabled || UI(n) || QI(n, t) || // For a details element with a summary, the summary element gets the focus
  GI(n) || ZI(n));
}, hf = function(t, n) {
  return !(qI(n) || Dr(n) < 0 || !Na(t, n));
}, JI = function(t) {
  var n = parseInt(t.getAttribute("tabindex"), 10);
  return !!(isNaN(n) || n >= 0);
}, vj = function(t) {
  var n = [], r = [];
  return t.forEach(function(o, s) {
    var l = !!o.scopeParent, a = l ? o.scopeParent : o, c = HI(a, l), u = l ? vj(o.candidates) : a;
    c === 0 ? l ? n.push.apply(n, u) : n.push(a) : r.push({
      documentOrder: s,
      tabIndex: c,
      item: o,
      isScope: l,
      content: u
    });
  }), r.sort(WI).reduce(function(o, s) {
    return s.isScope ? o.push.apply(o, s.content) : o.push(s.content), o;
  }, []).concat(n);
}, eD = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ra([t], n.includeContainer, {
    filter: hf.bind(null, n),
    flatten: !1,
    getShadowRoot: n.getShadowRoot,
    shadowRootFilter: JI
  }) : r = hj(t, n.includeContainer, hf.bind(null, n)), vj(r);
}, tD = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ra([t], n.includeContainer, {
    filter: Na.bind(null, n),
    flatten: !0,
    getShadowRoot: n.getShadowRoot
  }) : r = hj(t, n.includeContainer, Na.bind(null, n)), r;
}, po = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return vr.call(t, Ea) === !1 || pj(t) ? !1 : hf(n, t);
}, nD = /* @__PURE__ */ uj.concat("iframe:not([inert]):not([inert] *)").join(","), ku = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return vr.call(t, nD) === !1 || pj(t) ? !1 : Na(n, t);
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
function rD(e) {
  if (Array.isArray(e)) return mf(e);
}
function zg(e, t) {
  var n = typeof Symbol < "u" && e[Symbol.iterator] || e["@@iterator"];
  if (!n) {
    if (Array.isArray(e) || (n = yj(e)) || t) {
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
function oD(e, t, n) {
  return (t = cD(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function iD(e) {
  if (typeof Symbol < "u" && e[Symbol.iterator] != null || e["@@iterator"] != null) return Array.from(e);
}
function sD() {
  throw new TypeError(`Invalid attempt to spread non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function $g(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function Vg(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? $g(Object(n), !0).forEach(function(r) {
      oD(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : $g(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function lD(e) {
  return rD(e) || iD(e) || yj(e) || sD();
}
function aD(e, t) {
  if (typeof e != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (typeof r != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function cD(e) {
  var t = aD(e, "string");
  return typeof t == "symbol" ? t : t + "";
}
function yj(e, t) {
  if (e) {
    if (typeof e == "string") return mf(e, t);
    var n = {}.toString.call(e).slice(8, -1);
    return n === "Object" && e.constructor && (n = e.constructor.name), n === "Map" || n === "Set" ? Array.from(e) : n === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(n) ? mf(e, t) : void 0;
  }
}
var Ei = /* @__PURE__ */ new WeakMap(), Qn = /* @__PURE__ */ new WeakMap(), Eu = function(t) {
  var n = t == null ? void 0 : t.preexistingTrap;
  if (n) {
    var r = Qn.get(n);
    r === 1 ? Qn.delete(n) : Qn.set(n, r - 1), t.preexistingTrap = void 0;
  }
}, un = {
  // Returns the trap from the top of the stack.
  getActiveTrap: function(t) {
    return (t == null ? void 0 : t.length) > 0 ? t[t.length - 1] : null;
  },
  // Pauses the currently active trap, then adds a new trap to the stack.
  activateTrap: function(t, n) {
    var r = un.getActiveTrap(t);
    n !== r && un.pauseTrap(t);
    var o = t.indexOf(n);
    o === -1 || t.splice(o, 1), t.push(n);
  },
  // Removes the trap from the top of the stack, then unpauses the next trap down.
  deactivateTrap: function(t, n) {
    var r = t.indexOf(n);
    r !== -1 && t.splice(r, 1), un.unpauseTrap(t);
  },
  // Pauses the trap at the top of the stack.
  pauseTrap: function(t) {
    var n = un.getActiveTrap(t);
    n == null || n._setPausedState(!0);
  },
  // Unpauses the trap at the top of the stack.
  unpauseTrap: function(t) {
    var n = un.getActiveTrap(t);
    n && !n._isManuallyPaused() && n._setPausedState(!1);
  }
}, uD = function(t) {
  return t.tagName && t.tagName.toLowerCase() === "input" && typeof t.select == "function";
}, dD = function(t) {
  return (t == null ? void 0 : t.key) === "Escape" || (t == null ? void 0 : t.key) === "Esc" || (t == null ? void 0 : t.keyCode) === 27;
}, Ki = function(t) {
  return (t == null ? void 0 : t.key) === "Tab" || (t == null ? void 0 : t.keyCode) === 9;
}, fD = function(t) {
  return Ki(t) && !t.shiftKey;
}, pD = function(t) {
  return Ki(t) && t.shiftKey;
}, Bg = function(t) {
  return setTimeout(t, 0);
}, Ri = function(t) {
  for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
    r[o - 1] = arguments[o];
  return typeof t == "function" ? t.apply(void 0, r) : t;
}, ml = function(t) {
  return t.target.shadowRoot && typeof t.composedPath == "function" ? t.composedPath()[0] : t.target;
}, hD = [], mD = function(t, n) {
  var r = (n == null ? void 0 : n.document) || document, o = (n == null ? void 0 : n.trapStack) || hD, s = Vg({
    returnFocusOnDeactivate: !0,
    escapeDeactivates: !0,
    delayInitialFocus: !0,
    delayReturnFocus: !0,
    isolateSubtrees: !1,
    isKeyForward: fD,
    isKeyBackward: pD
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
  }, p = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : {}, L = _.hasFallback, O = L === void 0 ? !1 : L, D = _.params, A = D === void 0 ? [] : D, I = s[R];
    if (typeof I == "function" && (I = I.apply(void 0, lD(A))), I === !0 && (I = void 0), !I) {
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
  }, f = function(R) {
    var _ = R.activeElement;
    return _ ? _.shadowRoot && _.shadowRoot.activeElement !== null ? f(_.shadowRoot) : _ : null;
  }, m = function() {
    var R = p("initialFocus", {
      hasFallback: !0
    });
    if (R === !1)
      return !1;
    if (R === void 0 || R && !ku(R, s.tabbableOptions)) {
      var _ = f(r);
      if (u(_) >= 0)
        R = _;
      else {
        var L = l.tabbableGroups[0], O = L && L.firstTabbableNode;
        R = O || p("fallbackFocus");
      }
    } else R === null && (R = p("fallbackFocus"));
    if (!R)
      throw new Error("Your focus-trap needs to have at least one focusable element");
    return R;
  }, d = function() {
    if (l.containerGroups = l.containers.map(function(R) {
      var _ = eD(R, s.tabbableOptions), L = tD(R, s.tabbableOptions), O = _.length > 0 ? _[0] : void 0, D = _.length > 0 ? _[_.length - 1] : void 0, A = L.find(function(F) {
        return po(F);
      }), I = L.slice().reverse().find(function(F) {
        return po(F);
      }), $ = !!_.find(function(F) {
        return Dr(F) > 0;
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
          var K = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !0, W = _.indexOf(V);
          return W < 0 ? K ? L.slice(L.indexOf(V) + 1).find(function(G) {
            return po(G);
          }) : L.slice(0, L.indexOf(V)).reverse().find(function(G) {
            return po(G);
          }) : _[W + (K ? 1 : -1)];
        }
      };
    }), l.tabbableGroups = l.containerGroups.filter(function(R) {
      return R.tabbableNodes.length > 0;
    }), l.tabbableGroups.length <= 0 && !p("fallbackFocus"))
      throw new Error("Your focus-trap must have at least one container with at least one tabbable node in it at all times");
    if (l.containerGroups.find(function(R) {
      return R.posTabIndexesFound;
    }) && l.containerGroups.length > 1)
      throw new Error("At least one node with a positive tabindex was found in one of your focus-trap's multiple containers. Positive tabindexes are only supported in single-container focus-traps.");
  }, g = function(R) {
    if (R !== !1) {
      if (R === f(r)) {
        l.mostRecentlyFocusedNode = R;
        return;
      }
      if (!R || !R.focus) {
        g(m());
        return;
      }
      R.focus({
        preventScroll: !!s.preventScroll
      }), l.mostRecentlyFocusedNode = R, uD(R) && R.select();
    }
  }, x = function(R) {
    var _ = p("setReturnFocus", {
      params: [R]
    });
    return _ || (_ === !1 ? !1 : R);
  }, j = function(R) {
    var _ = R.target, L = R.event, O = R.isBackward, D = O === void 0 ? !1 : O;
    _ = _ || ml(L), d();
    var A = null;
    if (l.tabbableGroups.length > 0) {
      var I = u(_, L), $ = I >= 0 ? l.containerGroups[I] : void 0;
      if (I < 0)
        D ? A = l.tabbableGroups[l.tabbableGroups.length - 1].lastTabbableNode : A = l.tabbableGroups[0].firstTabbableNode;
      else if (D) {
        var F = l.tabbableGroups.findIndex(function(oe) {
          var me = oe.firstTabbableNode;
          return _ === me;
        });
        if (F < 0 && ($.container === _ || ku(_, s.tabbableOptions) && !po(_, s.tabbableOptions) && !$.nextTabbableNode(_, !1)) && (F = Math.max(0, l.tabbableGroups.findIndex(function(oe) {
          return l.containerGroups.indexOf(oe) >= I;
        }))), F >= 0) {
          var V = F === 0 ? l.tabbableGroups.length - 1 : F - 1, K = l.tabbableGroups[V];
          A = Dr(_) >= 0 ? K.lastTabbableNode : K.lastDomTabbableNode;
        } else Ki(L) || (A = $.nextTabbableNode(_, !1));
      } else {
        var W = l.tabbableGroups.findIndex(function(oe) {
          var me = oe.lastTabbableNode;
          return _ === me;
        });
        if (W < 0 && ($.container === _ || ku(_, s.tabbableOptions) && !po(_, s.tabbableOptions) && !$.nextTabbableNode(_))) {
          var G = l.tabbableGroups.findIndex(function(oe) {
            return l.containerGroups.indexOf(oe) > I;
          });
          W = G > 0 ? G - 1 : l.tabbableGroups.length - 1;
        }
        if (W >= 0) {
          var q = W === l.tabbableGroups.length - 1 ? 0 : W + 1, le = l.tabbableGroups[q];
          A = Dr(_) >= 0 ? le.firstTabbableNode : le.firstDomTabbableNode;
        } else Ki(L) || (A = $.nextTabbableNode(_));
      }
    } else
      A = p("fallbackFocus");
    return A;
  }, v = function(R) {
    var _ = ml(R);
    if (!(u(_, R) >= 0)) {
      if (Ri(s.clickOutsideDeactivates, R)) {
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
      Ri(s.allowOutsideClick, R) || R.preventDefault();
    }
  }, y = function(R) {
    var _ = ml(R), L = u(_, R) >= 0;
    if (L || _ instanceof Document)
      L && (l.mostRecentlyFocusedNode = _);
    else {
      R.stopImmediatePropagation();
      var O, D = !0;
      if (l.mostRecentlyFocusedNode)
        if (Dr(l.mostRecentlyFocusedNode) > 0) {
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
              return Dr(V) > 0;
            });
          }) || (D = !1);
      else
        D = !1;
      D && (O = j({
        // move FROM the MRU node, not event-related node (which will be the node that is
        //  outside the trap causing the focus escape we're trying to fix)
        target: l.mostRecentlyFocusedNode,
        isBackward: s.isKeyBackward(l.recentNavEvent)
      })), g(O || l.mostRecentlyFocusedNode || m());
    }
    l.recentNavEvent = void 0;
  }, w = function(R) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !1;
    l.recentNavEvent = R;
    var L = j({
      event: R,
      isBackward: _
    });
    L && (Ki(R) && R.preventDefault(), g(L));
  }, b = function(R) {
    (s.isKeyForward(R) || s.isKeyBackward(R)) && w(R, s.isKeyBackward(R));
  }, C = function(R) {
    dD(R) && Ri(s.escapeDeactivates, R) !== !1 && (R.preventDefault(), a.deactivate());
  }, E = function(R) {
    var _ = ml(R);
    u(_, R) >= 0 || Ri(s.clickOutsideDeactivates, R) || Ri(s.allowOutsideClick, R) || (R.preventDefault(), R.stopImmediatePropagation());
  }, k = function() {
    if (l.active && (un.activateTrap(o, a), !l.paused)) {
      var R;
      if (s.delayInitialFocus)
        R = new Promise(function(_) {
          l.delayInitialFocusTimer = Bg(function() {
            g(m()), _();
          });
        });
      else if (g(m()), !l.active || l.paused)
        return;
      return r.addEventListener("focusin", y, !0), r.addEventListener("mousedown", v, {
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
    var _ = /* @__PURE__ */ new Set(), L = /* @__PURE__ */ new Set(), O = zg(R), D;
    try {
      for (O.s(); !(D = O.n()).done; ) {
        var A = D.value;
        _.add(A);
        for (var I = typeof ShadowRoot < "u" && A.getRootNode() instanceof ShadowRoot, $ = A; $; ) {
          _.add($);
          var F = $.parentElement, V = [];
          F ? V = F.children : !F && I && (V = $.getRootNode().children, F = $.getRootNode().host, I = typeof ShadowRoot < "u" && F.getRootNode() instanceof ShadowRoot);
          var K = zg(V), W;
          try {
            for (K.s(); !(W = K.n()).done; ) {
              var G = W.value;
              L.add(G);
            }
          } catch (q) {
            K.e(q);
          } finally {
            K.f();
          }
          $ = F;
        }
      }
    } catch (q) {
      O.e(q);
    } finally {
      O.f();
    }
    _.forEach(function(q) {
      L.delete(q);
    }), l.adjacentElements = L;
  }, M = function() {
    if (l.active)
      return r.removeEventListener("focusin", y, !0), r.removeEventListener("mousedown", v, !0), r.removeEventListener("touchstart", v, !0), r.removeEventListener("click", E, !0), r.removeEventListener("keydown", b, !0), r.removeEventListener("keydown", C), a;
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
        d();
        var O = m();
        g(O);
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
      l.activation = _, Ei.set(r, {});
      var L = c(R, "onActivate"), O = c(R, "onPostActivate"), D = c(R, "checkCanFocusTrap"), A = un.getActiveTrap(o), I = !1;
      if (A && !A.paused) {
        var $;
        ($ = A._setSubtreeIsolation) === null || $ === void 0 || $.call(A, !1), I = !0, _.preexistingTrap = A, Qn.set(A, (Qn.get(A) || 0) + 1);
      }
      try {
        D || d(), l.active = !0, l.paused = !1, l.nodeFocusedBeforeActivation = f(r), L == null || L({
          trap: a
        });
        var F = function() {
          if (!(!l.active || l.activation !== _)) {
            D && d();
            var W = function() {
              !l.active || l.activation !== _ || (l.paused || a._setSubtreeIsolation(!0), z(), O == null || O({
                trap: a
              }));
            };
            Eu(_);
            var G = k();
            G ? G.then(W) : W();
          }
        };
        if (D)
          return D(l.containers.concat()).then(F, F), this;
        F();
      } catch (K) {
        if (Eu(_), A === un.getActiveTrap(o) && I && !Qn.has(A)) {
          var V;
          (V = A._setSubtreeIsolation) === null || V === void 0 || V.call(A, !0);
        }
        throw K;
      }
      return this;
    },
    deactivate: function(R) {
      var _;
      if (!l.active)
        return this;
      var L = Vg({
        onDeactivate: s.onDeactivate,
        onPostDeactivate: s.onPostDeactivate,
        checkCanReturnFocus: s.checkCanReturnFocus
      }, R);
      clearTimeout(l.delayInitialFocusTimer), l.delayInitialFocusTimer = void 0, l.unpausing = void 0, l.paused || a._setSubtreeIsolation(!1), l.alreadySilent.clear(), M(), l.active = !1, l.paused = !1, z();
      var O = l.activation, D = {};
      Ei.set(r, D), un.deactivateTrap(o, a);
      var A = (_ = l.activation) === null || _ === void 0 ? void 0 : _.preexistingTrap;
      if (Eu(l.activation), !Qn.has(A) && A === un.getActiveTrap(o) && A !== null && A !== void 0 && A.active && !A.paused) {
        var I;
        (I = A._setSubtreeIsolation) === null || I === void 0 || I.call(A, !0);
      }
      var $ = c(L, "onDeactivate"), F = c(L, "onPostDeactivate"), V = c(L, "checkCanReturnFocus"), K = c(L, "delayReturnFocus"), W = c(L, "returnFocus", "returnFocusOnDeactivate");
      $ == null || $({
        trap: a
      });
      var G = function() {
        if (W && l.activation === O && Ei.get(r) === D) {
          var oe = x(l.nodeFocusedBeforeActivation);
          l.activation === O && Ei.get(r) === D && g(oe);
        }
        F == null || F({
          trap: a
        });
      }, q = function() {
        K && W ? Bg(G) : G();
      };
      return W && V ? (V(x(l.nodeFocusedBeforeActivation)).then(q, q), this) : (q(), this);
    },
    pause: function(R) {
      return l.active ? (l.manuallyPaused = !0, this._setPausedState(!0, R)) : this;
    },
    unpause: function(R) {
      return l.active ? (l.manuallyPaused = !1, o[o.length - 1] !== this ? this : (l.paused && Ei.set(r, {}), this._setPausedState(!1, R))) : this;
    },
    updateContainerElements: function(R) {
      var _ = [].concat(R).filter(Boolean);
      return l.containers = _.map(function(L) {
        return typeof L == "string" ? r.querySelector(L) : L;
      }), s.isolateSubtrees && S(l.containers), l.active && (d(), l.paused || a._setSubtreeIsolation(!0)), z(), this;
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
              d();
              var V = function() {
                l.unpausing === I && (Qn.has(a) || a._setSubtreeIsolation(!0), z(), A == null || A({
                  trap: a
                }));
              }, K = k();
              K ? K.then(V) : V();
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
function xj(e, t) {
  h.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = mD(n, {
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
function Hg({ title: e, items: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("h3", { children: e }),
    /* @__PURE__ */ i.jsx("div", { className: "cards", children: t.map((r) => /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ i.jsxs("div", { className: "jc-card-head", children: [
        /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: r.icon.length ? /* @__PURE__ */ i.jsx(sj, { nodes: r.icon }) : r.name.charAt(0) }),
        /* @__PURE__ */ i.jsx("b", { className: "jc-grow", children: r.name }),
        /* @__PURE__ */ i.jsx(
          hS,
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
function gD({ k: e, snap: t, bridge: n }) {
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
              te,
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
function vD({ d: e, bridge: t }) {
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
        Oe,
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
      ] }) : /* @__PURE__ */ i.jsx(An, { label: "正在从后端读取…", rows: 2, className: "jc-mt2" }) : /* @__PURE__ */ i.jsx("p", { className: "sub jc-mt2", children: "原型模式未连接后端，连接后在这里审核员工自写的技能草稿。" })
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
function yD({ snap: e, bridge: t }) {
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
    e.tab === "skills" && e.drafts ? /* @__PURE__ */ i.jsx(vD, { d: e.drafts, bridge: t }) : null,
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
      e.skills.length ? /* @__PURE__ */ i.jsx("div", { className: "cards", children: e.skills.map((l) => /* @__PURE__ */ i.jsx(gD, { k: l, snap: e, bridge: t }, l.id)) }) : n ? /* @__PURE__ */ i.jsx(Oe, { variant: "page", title: "没找到这个技能" }) : null,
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
        Hg,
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
        Hg,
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
        Oe,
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
function lT(e, t, n) {
  return ro(e, /* @__PURE__ */ i.jsx(yD, { snap: t, bridge: n }));
}
function Wn({ title: e, err: t, children: n, acts: r }) {
  const o = h.useRef(null);
  return xj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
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
function xD({ modal: e, live: t, bridge: n }) {
  const r = e.kind === "mcp-edit" ? e.server : null, [o, s] = h.useState(""), [l, a] = h.useState(r ? r.name : ""), [c, u] = h.useState(""), [p, f] = h.useState(
    r && r.transport || "stdio"
  ), [m, d] = h.useState(r ? r.command : ""), [g, x] = h.useState(r ? r.url : ""), [j, v] = h.useState(r ? r.spaceId : ""), y = async (S) => s(await S), w = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" }), b = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), [C, E] = h.useState("");
  if (e.kind === "skill-detail") {
    const S = e.skill, M = S.usedBy == null ? "绑定表读取失败" : S.usedBy.length ? "已绑：" + S.usedBy.join("、") : "未绑定员工";
    return /* @__PURE__ */ i.jsxs(Wn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      w,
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
`).map((N, T) => /* @__PURE__ */ i.jsx("p", { children: N }, T))
    ] });
  }
  if (e.kind === "library-detail") {
    const S = e.item;
    return /* @__PURE__ */ i.jsxs(Wn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      w,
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
      w,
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
    return /* @__PURE__ */ i.jsx(Wn, { title: "确认启用 C 档工具", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      b,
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
    return /* @__PURE__ */ i.jsx(Wn, { title: "删除 MCP 服务", err: o, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      b,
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
    Wn,
    {
      title: r ? "编辑 MCP 服务" : "添加 MCP 服务",
      err: o,
      acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        b,
        /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => void y(r ? n.onMcpEditSave(
          r.name,
          { transport: p, command: m, url: g, spaceId: j }
        ) : n.onMcpAddSave({ name: l, transport: p, command: m, url: g, spaceId: j })), children: r ? "保存" : "添加" })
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
        /* @__PURE__ */ i.jsxs(te, { value: p, onValueChange: (S) => f(S), "aria-label": "传输方式", children: [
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
            onChange: (S) => d(S.target.value)
          }
        ),
        /* @__PURE__ */ i.jsx("label", { children: "地址（网络方式）" }),
        /* @__PURE__ */ i.jsx(
          "input",
          {
            "aria-label": "地址（网络方式）",
            type: "text",
            value: g,
            onChange: (S) => x(S.target.value)
          }
        ),
        k.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsx("label", { children: "绑定空间（可选）" }),
          /* @__PURE__ */ i.jsxs(te, { value: j, onValueChange: (S) => v(S), searchable: !0, "aria-label": "绑定空间", children: [
            /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（机主专用）" }),
            k.map((S) => /* @__PURE__ */ i.jsx("option", { value: S.spaceId, children: S.name }, S.spaceId))
          ] })
        ] }) : null
      ]
    }
  );
}
function aT(e, t, n, r) {
  const o = br(e);
  return o.render(/* @__PURE__ */ i.jsx(xD, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function wD({ row: e, bridge: t }) {
  const [n, r] = h.useState(e.ownSpaceId || "");
  return /* @__PURE__ */ i.jsxs("div", { className: "app-card jc-apps-row", "data-app-id": e.id, children: [
    /* @__PURE__ */ i.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: e.icon.length ? /* @__PURE__ */ i.jsx(sj, { nodes: e.icon }) : e.name.charAt(0) }),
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
        te,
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
function SD({ snap: e, bridge: t }) {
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
    e.sections.map((o) => /* @__PURE__ */ i.jsxs(Q.Fragment, { children: [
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
      /* @__PURE__ */ i.jsx("div", { className: "jc-apps-grid", children: o.rows.map((s) => /* @__PURE__ */ i.jsx(wD, { row: s, bridge: t }, o.key + ":" + s.id)) })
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
function cT(e, t, n) {
  return ro(e, /* @__PURE__ */ i.jsx(SD, { snap: t, bridge: n }));
}
function uT(e, t) {
  return ro(e, /* @__PURE__ */ i.jsx(
    Cr,
    {
      variant: "page",
      title: "连接应用没打开",
      text: "请点下面重试。",
      onRetry: () => t.onRetry()
    }
  ));
}
function Ni({ title: e, err: t, children: n, acts: r }) {
  const o = h.useRef(null);
  return xj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ i.jsxs(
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
function jD({ modal: e, live: t, bridge: n }) {
  const [r, o] = h.useState(""), [s, l] = h.useState(
    e.kind === "add" && e.services[0] ? e.services[0].id : ""
  ), [a, c] = h.useState(""), [u, p] = h.useState(""), [f, m] = h.useState(""), [d, g] = h.useState(""), [x, j] = h.useState(
    e.kind === "detail" && e.spaces[0] ? e.spaces[0].spaceId : ""
  ), [v, y] = h.useState("read"), [w, b] = h.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [C, E] = h.useState("*"), [k, S] = h.useState("read"), [M, N] = h.useState("allow"), [T, z] = h.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [P, R] = h.useState("read"), [_, L] = h.useState(""), O = async (I) => o(await I), D = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), A = /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" });
  return e.kind === "add" ? /* @__PURE__ */ i.jsxs(Ni, { title: "添加连接账号", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    D,
    /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => void O(
      n.onAddSave({ serviceId: s, customId: a, label: u, spaceId: f })
    ), children: "添加" })
  ] }), children: [
    /* @__PURE__ */ i.jsxs("p", { children: [
      t ? "账号先建为未连接，连接真验通过才显示已连接。" : "演示模式只留内存账号，不保存凭据。",
      " ",
      "Google Drive 按裁定先不连，不在此添加。"
    ] }),
    /* @__PURE__ */ i.jsx("label", { children: "服务" }),
    /* @__PURE__ */ i.jsxs(
      te,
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
        onChange: (I) => p(I.target.value)
      }
    ),
    /* @__PURE__ */ i.jsx("label", { children: "绑定空间（可选）" }),
    /* @__PURE__ */ i.jsxs(te, { value: f, onValueChange: (I) => m(I), searchable: !0, "aria-label": "绑定空间", children: [
      /* @__PURE__ */ i.jsx("option", { value: "", children: "不绑（未隔离）" }),
      e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId))
    ] })
  ] }) : e.kind === "key" ? /* @__PURE__ */ i.jsxs(Ni, { title: "连接 Key · " + e.title, err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    D,
    /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => {
      const I = d;
      g(""), O(n.onKeySave(e.id, I));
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
        value: d,
        onChange: (I) => g(I.target.value)
      }
    )
  ] }) : e.kind === "revoke" ? /* @__PURE__ */ i.jsx(Ni, { title: "撤销连接", err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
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
  ] }) }) : e.kind === "app-detail" ? /* @__PURE__ */ i.jsx(Ni, { title: e.title, err: r, acts: /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    A,
    e.canAdd ? /* @__PURE__ */ i.jsx("button", { className: "btn-p", onClick: () => n.onAdd(), children: "添加账号" }) : null
  ] }), children: e.lines.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) }) : /* @__PURE__ */ i.jsxs(Ni, { title: e.title + " · 详情与授权", err: r, acts: A, children: [
    /* @__PURE__ */ i.jsxs("p", { children: [
      "状态：",
      e.statusLabel,
      "。三级权限默认拒绝：账号状态、空间上限、员工勾选任一不过都不能用；员工看不到 Token。"
    ] }),
    /* @__PURE__ */ i.jsx("h4", { children: "空间授权（第二级上限）" }),
    e.spaceGrants.length ? e.spaceGrants.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) : /* @__PURE__ */ i.jsx("p", { children: "暂无空间授权" }),
    e.spaces.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("label", { children: "空间" }),
      /* @__PURE__ */ i.jsx(te, { value: x, onValueChange: (I) => j(I), searchable: !0, "aria-label": "空间", children: e.spaces.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId)) }),
      /* @__PURE__ */ i.jsx("label", { children: "上限" }),
      /* @__PURE__ */ i.jsxs(te, { value: v, onValueChange: (I) => y(I), "aria-label": "最高权限", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "可写" }),
        /* @__PURE__ */ i.jsx("option", { value: "none", children: "禁止" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantSpace(e.id, x, v)
      ), children: "保存空间授权" })
    ] }) : /* @__PURE__ */ i.jsx("p", { children: "先建空间再授权。" }),
    /* @__PURE__ */ i.jsx("h4", { children: "员工授权（第三级勾选）" }),
    e.toolGrants.length ? e.toolGrants.map((I, $) => /* @__PURE__ */ i.jsx("p", { children: I }, $)) : /* @__PURE__ */ i.jsx("p", { children: "暂无员工授权（没勾选的员工不能用）" }),
    e.employees.length ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(te, { value: w, onValueChange: (I) => b(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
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
      /* @__PURE__ */ i.jsxs(te, { value: k, onValueChange: (I) => S(I), "aria-label": "访问级别", children: [
        /* @__PURE__ */ i.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "write", children: "可写" })
      ] }),
      /* @__PURE__ */ i.jsx("label", { children: "策略" }),
      /* @__PURE__ */ i.jsxs(te, { value: M, onValueChange: (I) => N(I), "aria-label": "审批策略", children: [
        /* @__PURE__ */ i.jsx("option", { value: "allow", children: "允许" }),
        /* @__PURE__ */ i.jsx("option", { value: "ask_each_time", children: "每次询问你" }),
        /* @__PURE__ */ i.jsx("option", { value: "read_only", children: "只读" }),
        /* @__PURE__ */ i.jsx("option", { value: "deny", children: "禁止" })
      ] }),
      /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantTool(e.id, w, C, k, M)
      ), children: "保存员工授权" }),
      /* @__PURE__ */ i.jsx("h4", { children: "试一下能不能用" }),
      /* @__PURE__ */ i.jsx("label", { children: "员工" }),
      /* @__PURE__ */ i.jsx(te, { value: T, onValueChange: (I) => z(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ i.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ i.jsx("label", { children: "操作" }),
      /* @__PURE__ */ i.jsxs(te, { value: P, onValueChange: (I) => R(I), "aria-label": "操作", children: [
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
function dT(e, t, n, r) {
  const o = br(e);
  return o.render(/* @__PURE__ */ i.jsx(jD, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function bD(e, t) {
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
function Vl({ id: e, label: t, value: n, spaces: r, onChange: o }) {
  return /* @__PURE__ */ i.jsxs(
    te,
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
function CD({ p: e, snap: t, bridge: n }) {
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
          /* @__PURE__ */ i.jsx(Vl, { label: "供应商归属空间", value: r, spaces: t.spaces, onChange: o })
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
function kD({ snap: e, bridge: t }) {
  var M;
  const [n, r] = h.useState("choose"), o = (N) => r((T) => bD(T, N)), s = n === "discovering" || n === "submitting" || n === "oauth-starting", [l, a] = h.useState(e.defaultSpaceId), [c, u] = h.useState(""), [p, f] = h.useState(""), [m, d] = h.useState(!1), [g, x] = h.useState({
    name: "",
    authorizationUrl: "",
    tokenUrl: "",
    clientId: "",
    scopes: "",
    issuer: "",
    baseUrl: "",
    protocol: "openai_chat",
    spaceId: e.defaultSpaceId
  }), j = (N) => (T) => x((z) => ({ ...z, [N]: T.target.value })), [v, y] = h.useState({
    type: ((M = e.providerTypes[0]) == null ? void 0 : M[0]) ?? "openai",
    name: "",
    baseUrl: "",
    protocol: "openai-compatible",
    apiKey: "",
    modelId: "",
    spaceId: e.defaultSpaceId
  }), [w, b] = h.useState(null), C = h.useRef(0);
  async function E() {
    if (s) return;
    o("discover");
    const N = ++C.current, T = { ...v };
    y((z) => ({ ...z, apiKey: "", keyPresent: z.keyPresent || !!T.apiKey.trim() }));
    try {
      const z = await t.onDiscoverKey(T);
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
    y((T) => ({ ...T, apiKey: "" }));
    try {
      await t.onAddProvider(N), b(null), o("succeed");
    } catch {
      o("fail");
    }
  }
  async function S() {
    try {
      const N = await t.onOidcFill(g.issuer.trim());
      x((T) => ({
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
              redirectUri: p.trim(),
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
            /* @__PURE__ */ i.jsx(Vl, { label: "订阅归属空间", value: l, spaces: e.spaces, onChange: a }),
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
                value: p,
                onChange: (N) => f(N.target.value)
              }
            )
          ] })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", onClick: () => d((N) => !N), children: "其他订阅" }) }),
      m && /* @__PURE__ */ i.jsxs("div", { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "订阅名称" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "订阅名称", placeholder: "例如：某供应商订阅", value: g.name, onChange: j("name") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "授权地址（Authorization URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "授权地址（Authorization URL）", placeholder: "https://…/oauth/authorize", value: g.authorizationUrl, onChange: j("authorizationUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Token 地址（Token URL）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Token 地址（Token URL）", placeholder: "https://…/oauth/token", value: g.tokenUrl, onChange: j("tokenUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "应用编号" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "应用编号", autoComplete: "off", placeholder: "供应商官方发放的 应用编号", value: g.clientId, onChange: j("clientId") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "Scopes（空格分隔）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "Scopes（空格分隔）", placeholder: "例如：openid profile model.read", value: g.scopes, onChange: j("scopes") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "自动识别地址（OIDC Issuer，可选）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "自动识别地址（OIDC Issuer，可选）", placeholder: "https://…（issuer 根地址）", value: g.issuer, onChange: j("issuer") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型接口地址（接口地址，授权后发现模型用）" }),
            /* @__PURE__ */ i.jsx("input", { "aria-label": "模型接口地址（接口地址，授权后发现模型用）", placeholder: "https://api.example.com/v1", value: g.baseUrl, onChange: j("baseUrl") })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "模型协议" }),
            /* @__PURE__ */ i.jsxs(te, { value: g.protocol, onValueChange: (N) => x((T) => ({ ...T, protocol: N })), "aria-label": "协议", children: [
              /* @__PURE__ */ i.jsx("option", { value: "openai_chat", children: "OpenAI 兼容" }),
              /* @__PURE__ */ i.jsx("option", { value: "anthropic_messages", children: "Anthropic" }),
              /* @__PURE__ */ i.jsx("option", { value: "gemini_generate", children: "Gemini" })
            ] })
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
            /* @__PURE__ */ i.jsx(
              Vl,
              {
                label: "供应商归属空间",
                value: g.spaceId,
                spaces: e.spaces,
                onChange: (N) => x((T) => ({ ...T, spaceId: N }))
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
                o("oauth"), t.onCustomSub({ ...g }), o("reset");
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
            te,
            {
              value: v.type,
              onValueChange: (N) => {
                C.current++, b(null), y((T) => ({ ...T, type: N, apiKey: "", keyPresent: !1 })), o("reset");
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
              value: v.name,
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
                value: v.baseUrl,
                onChange: (N) => y((T) => ({ ...T, baseUrl: N.target.value }))
              }
            )
          ] }),
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("label", { children: "协议" }),
            /* @__PURE__ */ i.jsxs(te, { value: v.protocol, onValueChange: (N) => y((T) => ({ ...T, protocol: N })), "aria-label": "协议", children: [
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
              onChange: (N) => y((T) => ({ ...T, apiKey: N.target.value }))
            }
          )
        ] }),
        /* @__PURE__ */ i.jsxs("div", { children: [
          /* @__PURE__ */ i.jsx("label", { children: "归属空间" }),
          /* @__PURE__ */ i.jsx(
            Vl,
            {
              label: "供应商归属空间",
              value: v.spaceId,
              spaces: e.spaces,
              onChange: (N) => y((T) => ({ ...T, spaceId: N }))
            }
          ),
          /* @__PURE__ */ i.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void E(), children: n === "discovering" ? "正在查询可用模型…" : "获取可用模型" }) }),
      w && /* @__PURE__ */ i.jsx("div", { children: w.error ? /* @__PURE__ */ i.jsx("div", { className: "mh-err", children: w.error }) : w.note ? /* @__PURE__ */ i.jsx("div", { className: "mh-note", children: w.note }) : w.models.map((N) => /* @__PURE__ */ i.jsx(
        "button",
        {
          type: "button",
          className: "disc-item",
          "aria-pressed": v.modelId === N,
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
            value: v.modelId,
            onChange: (N) => y((T) => ({ ...T, modelId: N.target.value }))
          }
        )
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ i.jsx("button", { className: "chip disc-btn", disabled: s, onClick: () => void k(), children: n === "submitting" ? "添加中…" : "添加供应商" }) })
    ] }),
    e.providers.map((N) => /* @__PURE__ */ i.jsx(CD, { p: N, snap: e, bridge: t }, N.id))
  ] });
}
function fT(e, t, n) {
  return ro(e.id, /* @__PURE__ */ i.jsx(kD, { snap: t, bridge: n }));
}
function Pa(e, t, n, r) {
  const o = (s) => s !== 0 && Math.abs(s) < 0.01 ? "$" + s.toFixed(4) : e.formatCents(Math.round(s * 100));
  return t == null ? "未知价" + (r ? "（已知 " + o(r) + "）" : "") : o(t) + (n === !1 ? "（已知部分）" : "");
}
const ED = {
  display: "flex",
  justifyContent: "space-between",
  gap: "var(--sp-3)",
  padding: "var(--spx-6) 0",
  borderBottom: "1px solid var(--line)",
  fontSize: "var(--fs-13)"
};
function nt({ a: e, b: t }) {
  return /* @__PURE__ */ i.jsxs("div", { style: ED, children: [
    /* @__PURE__ */ i.jsx("span", { children: e }),
    /* @__PURE__ */ i.jsx("b", { children: t })
  ] });
}
const RD = (e) => Number(e || 0).toLocaleString("zh-CN");
function ND({ title: e, rows: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: e }),
    /* @__PURE__ */ i.jsx(
      eh,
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
            cell: ({ getValue: r }) => RD(Number(r() || 0))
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
            cell: ({ row: r }) => Pa(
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
const ho = (e) => e.cost != null ? e.cost : e.costKnown ?? null, Ug = (e) => e.split(" · ")[0], PD = {
  position: "absolute",
  width: 1,
  height: 1,
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap"
};
function Ru({ title: e, rows: t, bridge: n, daily: r }) {
  const o = Q.useRef(null), [s, l] = Q.useState(""), [a, c] = Q.useState(!1), u = t.some((v) => ho(v) != null), p = r ? t : [...t].sort(
    (v, y) => u ? (ho(y) ?? -1) - (ho(v) ?? -1) : y.tokens - v.tokens
  ), f = r ? p : p.slice(0, 10), m = t.filter((v) => ho(v) == null).length, d = t.some((v) => v.cost == null && v.costKnown != null), g = (v) => u ? Pa(n, v.cost, v.costComplete, v.costKnown) : n.formatTokens(v.tokens) + " Token", x = u ? "柱为已知费用" + (m ? "；" + m + " 项未定价，图中留空不按 0" : "") + (d ? "；含未定价的只画已知部分" : "") : "费用未定价（未知，不按 0），改按 Token 显示", j = f.map((v) => v.label + "|" + (u ? ho(v) : v.tokens)).join(";");
  return Q.useEffect(() => {
    const v = o.current;
    if (!v || !f.length) return;
    let y = !1, w = null, b = null;
    return import("./uPlot.esm-B2xbhHIO.js").then((C) => {
      if (y || !o.current) return;
      const E = C.default, k = getComputedStyle(document.documentElement), S = (z, P) => k.getPropertyValue(z).trim() || P, M = f.map((z, P) => {
        if (!r) return P;
        const R = Date.parse(Ug(z.label));
        return Number.isNaN(R) ? P : R / 1e3;
      }), N = f.map((z) => u ? ho(z) : z.tokens), T = 180;
      w = new E({
        width: Math.max(240, v.clientWidth),
        height: T,
        legend: { show: !1 },
        cursor: { points: { show: !1 } },
        scales: { x: r ? { time: !0 } : { time: !1, range: [-0.6, Math.max(0.4, f.length - 0.4)] }, y: { range: (z, P, R) => [0, R > 0 ? R * 1.15 : 1] } },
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
                  const D = new Date(_ * 1e3), A = D.getMonth() + 1 + "-" + D.getDate();
                  return R.has(A) ? "" : (R.add(A), A);
                }
                const L = f[Math.round(_)];
                if (!L || Math.abs(_ - Math.round(_)) > 0.01) return "";
                const O = Ug(L.label);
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
            const P = z.cursor.idx, R = P == null ? null : f[P];
            l(R ? R.label + "：" + g(R) : "");
          }]
        }
      }, [M, N], v), b = new ResizeObserver(() => {
        w && v.clientWidth > 0 && w.setSize({ width: v.clientWidth, height: T });
      }), b.observe(v);
    }).catch(() => {
      y || c(!0);
    }), () => {
      y = !0, b == null || b.disconnect(), w == null || w.destroy();
    };
  }, [j]), t.length ? /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
    /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
      e,
      u ? "（费用）" : "（Token）"
    ] }),
    a ? f.map((v, y) => /* @__PURE__ */ i.jsx(nt, { a: v.label, b: g(v) }, y)) : /* @__PURE__ */ i.jsx(
      "div",
      {
        ref: o,
        className: "usage-chart",
        role: "img",
        "aria-label": e + "柱状图，" + x,
        style: { marginTop: 8 }
      }
    ),
    /* @__PURE__ */ i.jsxs("p", { style: { fontSize: 12, color: "var(--ink2)", marginTop: 6 }, children: [
      s || x,
      !r && p.length > f.length ? "；只画前 " + f.length + " 项，共 " + p.length + " 项" : ""
    ] }),
    /* @__PURE__ */ i.jsx("ul", { style: PD, children: p.map((v, y) => /* @__PURE__ */ i.jsxs("li", { children: [
      v.label,
      "：",
      g(v)
    ] }, y)) })
  ] }) : null;
}
function wj({ snap: e, bridge: t }) {
  const n = e.softUSD;
  return /* @__PURE__ */ i.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ i.jsx("div", { className: "k", children: "预算软提醒" }),
    /* @__PURE__ */ i.jsx("div", { className: "big", children: n > 0 ? t.formatCents(Math.round(n * 100)).replace(/\.00$/, "") : "不提醒" }),
    /* @__PURE__ */ i.jsx("p", { children: "超了只提醒，继续干活不中断" }),
    /* @__PURE__ */ i.jsxs("label", { style: { display: "block", marginTop: "var(--spx-10)", fontSize: "var(--fs-13)" }, children: [
      "提醒阈值（每月）",
      /* @__PURE__ */ i.jsx(
        te,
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
function Gg({ snap: e, bridge: t, withSoft: n }) {
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsxs(
      Oe,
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
      n && /* @__PURE__ */ i.jsx(wj, { snap: e, bridge: t })
    ] })
  ] });
}
function _D({ snap: e, bridge: t }) {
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
        te,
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
    e.live ? e.loading && !r ? /* @__PURE__ */ i.jsx(An, { label: "正在读取真实用量…" }) : r ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      !r.calls && /* @__PURE__ */ i.jsx(
        Oe,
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
          /* @__PURE__ */ i.jsx("div", { className: "big", style: { fontSize: "var(--fs-22)" }, children: Pa(t, r.cost, r.costComplete, r.costKnown) }),
          /* @__PURE__ */ i.jsx("p", { children: r.costComplete ? "已全部定价" : "未定价模型：" + (r.unknownModels.join("、") || "未知") + "，费用不完整" })
        ] }),
        /* @__PURE__ */ i.jsx(wj, { snap: e, bridge: t })
      ] }),
      r.costMessage && /* @__PURE__ */ i.jsx("p", { className: "sub", style: { marginTop: "var(--spx-10)" }, children: r.costMessage }),
      r.budgetNote && /* @__PURE__ */ i.jsx("p", { className: "sub", children: r.budgetNote }),
      /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "LLM 评估（本地指标）" }),
        (o = e.llmEval) != null && o.unavailable ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "评估面暂不可用" }) : !e.llmEval || !e.llmEval.total ? /* @__PURE__ */ i.jsx("p", { style: { fontSize: 13 }, children: "暂无评估记录" }) : e.llmEval.byMetric.map((a) => /* @__PURE__ */ i.jsx(
          nt,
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
            nt,
            {
              a: "单次 Token p95",
              b: e.analytics.p95TotalTokens == null ? "—" : t.formatNumber(
                Math.round(e.analytics.p95TotalTokens)
              )
            }
          ),
          e.analytics.dailyByModel.slice(0, 7).map((a) => /* @__PURE__ */ i.jsx(
            nt,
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
            nt,
            {
              a: "任务完成率（终态口径）",
              b: e.metrics.completionRate == null ? "暂无终态任务" : (e.metrics.completionRate * 100).toFixed(1) + "%（" + t.formatNumber(e.metrics.completed) + "/" + t.formatNumber(e.metrics.terminal) + "）"
            }
          ),
          /* @__PURE__ */ i.jsx(
            nt,
            {
              a: "完成周期 p50 / p90",
              b: e.metrics.cycleP50Hours == null ? "暂无周期样本" : e.metrics.cycleP50Hours.toFixed(1) + "h / " + Number(e.metrics.cycleP90Hours || 0).toFixed(1) + "h（样本 " + t.formatNumber(e.metrics.cycleSample) + "）"
            }
          ),
          /* @__PURE__ */ i.jsx(
            nt,
            {
              a: "成本占比最高模型",
              b: e.metrics.topModelShare == null ? (e.metrics.topModel || "暂无") + "（含未定价，占比未知）" : e.metrics.topModel + " · " + e.metrics.topModelShare.toFixed(1) + "%"
            }
          ),
          /* @__PURE__ */ i.jsx(
            nt,
            {
              a: "异常日花费",
              b: e.metrics.flaggedDates.length ? e.metrics.flaggedDates.join("、") : "无"
            }
          ),
          /* @__PURE__ */ i.jsx(
            nt,
            {
              a: "负载异常员工",
              b: e.metrics.overloaded.length ? e.metrics.overloaded.join("、") : "无"
            }
          ),
          /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.forecastNote }),
          /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.scenarioNote })
        ] })
      ] }),
      /* @__PURE__ */ i.jsx(Ru, { title: "按模型", rows: r.byModel, bridge: t }),
      /* @__PURE__ */ i.jsx(Ru, { title: "按员工", rows: r.byBot, bridge: t }),
      /* @__PURE__ */ i.jsx(ND, { title: "按任务/会话", rows: r.byTask, bridge: t }),
      e.rep && /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
          /* @__PURE__ */ i.jsxs("div", { className: "k", children: [
            "趋势与预测（近",
            t.formatNumber(e.rep.days),
            "天）"
          ] }),
          /* @__PURE__ */ i.jsx(nt, { a: "与上一周期调用差", b: t.formatNumber(e.rep.callsDelta) }),
          /* @__PURE__ */ i.jsx(nt, { a: "与上一周期 Token 差", b: t.formatNumber(e.rep.tokensDelta) }),
          /* @__PURE__ */ i.jsx(
            nt,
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
        /* @__PURE__ */ i.jsx(Ru, { title: "按日", rows: e.rep.daily, bridge: t, daily: !0 })
      ] }),
      ((l = e.policy) == null ? void 0 : l.ownerCap) && /* @__PURE__ */ i.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "后端每月总上限（硬上限）" }),
        /* @__PURE__ */ i.jsx(nt, { a: "上限", b: e.policy.ownerCap.capUsd == null ? "未设置" : "$" + e.policy.ownerCap.capUsd }),
        /* @__PURE__ */ i.jsx(nt, { a: "本月已花", b: Pa(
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
          nt,
          {
            a: `${a.name} · ${a.periodLabel} · 已用 ${t.formatNumber(a.calls)} 次${a.exceeded ? " · 已超限" : ""}`,
            b: /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onRemoveBudget(a.name), children: e.confirmRemove === a.name ? "确认移除硬预算" : "移除硬预算" })
          },
          a.name
        )),
        /* @__PURE__ */ i.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: "硬预算超限会拦派活；软提醒定版下建议移除，只保留提醒。" })
      ] })
    ] }) : /* @__PURE__ */ i.jsx(Gg, { snap: e, bridge: t, withSoft: !0 }) : /* @__PURE__ */ i.jsx(Gg, { snap: e, bridge: t, withSoft: !0 })
  ] });
}
function pT(e, t, n) {
  return ro(e.id, /* @__PURE__ */ i.jsx(_D, { snap: t, bridge: n }));
}
function ID({ snap: e, bridge: t }) {
  const n = e.live && (!e.loaded || e.busy);
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx(
      te,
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
function hT(e, t, n) {
  return ro(e.id, /* @__PURE__ */ i.jsx(ID, { snap: t, bridge: n }));
}
function DD(e) {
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
        const d = m.size != null ? m.size : m.bytes;
        c = d == null ? null : Number(d);
      } else
        continue;
      const u = s + "|" + l + "|" + a;
      if (!s || n.has(u)) continue;
      n.add(u);
      const p = (s.split(".").pop() || "").toLowerCase(), f = l ? "link" : /^(png|jpe?g|gif|webp|svg|bmp)$/.test(p) ? "image" : p === "pdf" ? "pdf" : p === "xlsx" ? "sheet" : p === "csv" ? "csv" : /^(txt|md|json|log|py|js|ts|tsx|html|css|ya?ml|toml|sh)$/.test(p) ? "text" : "other";
      t.push({ name: s, url: l, path: a, from: r.from, size: c, kind: f });
    }
  return t;
}
const Sj = {
  image: "图片",
  text: "文本",
  pdf: "PDF",
  sheet: "表格",
  csv: "CSV 表格",
  link: "链接",
  other: "文件"
};
let gl = null;
function TD() {
  return gl || (gl = import(new URL("assets/file-preview.js", document.baseURI).href).catch((t) => {
    throw gl = null, t;
  })), gl;
}
function MD({ preview: e }) {
  const t = Q.useRef(null), n = Q.useRef(null), [r, o] = Q.useState(""), s = Q.useRef(e);
  return s.current = e, Q.useEffect(() => {
    let l = !0;
    return TD().then((a) => {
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
  }, []), Q.useEffect(() => {
    var l;
    (l = n.current) == null || l.update({
      kind: e.kind,
      name: e.name,
      url: e.blobUrl
    });
  }, [e.kind, e.name, e.blobUrl]), r ? /* @__PURE__ */ i.jsx("div", { className: "bc-err", role: "alert", children: r }) : /* @__PURE__ */ i.jsx("div", { ref: t, "data-bc-zone": "file-preview" });
}
const Nu = 8e3;
function FD(e = window.location) {
  const t = "/ui2/", n = e.pathname.indexOf(t);
  return n >= 0 ? e.pathname.slice(0, n + t.length) + "assets/monaco.js" : e.pathname.endsWith("/ui2") ? e.pathname + "/assets/monaco.js" : new URL("assets/monaco.js", e.href).href;
}
function AD({
  preview: e,
  bridge: t
}) {
  const n = Q.useRef(null), r = Q.useRef(null), [o, s] = Q.useState(
    "loading"
  ), [l, a] = Q.useState(!1), [c, u] = Q.useState(!1), [p, f] = Q.useState(""), m = !!e.writable && !!e.sha256, d = e.content.length > Nu;
  Q.useEffect(() => {
    let x = !1, j = null;
    return s("loading"), a(!1), f(""), import(
      /* @vite-ignore */
      FD()
    ).then((v) => x || !n.current ? null : v.mount(
      n.current,
      {
        name: e.name,
        path: e.path,
        content: e.content
      },
      m ? {
        onSave: (y) => t.onSavePreview(y),
        onDirtyChange: (y) => {
          a(y), y && f("");
        },
        onError: (y) => f("保存失败：" + y)
      } : {}
    )).then((v) => {
      if (x) {
        v == null || v.dispose();
        return;
      }
      j = v, r.current = v, v && s("ready");
    }).catch(() => {
      x || s("failed");
    }), () => {
      x = !0, j == null || j.dispose(), r.current === j && (r.current = null);
    };
  }, [e.name, e.path, e.content, m]);
  const g = () => {
    const x = r.current;
    !x || c || (u(!0), f(""), x.save().then((j) => {
      j && f("已保存到服务端文件。");
    }).catch(
      (j) => f(
        "保存失败：" + (j instanceof Error ? j.message : String(j))
      )
    ).then(() => u(!1)));
  };
  return o === "failed" ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx("div", { className: "bc-term-out", children: d ? e.content.slice(0, Nu) : e.content }),
    /* @__PURE__ */ i.jsxs("div", { className: "bc-note", children: [
      "代码编辑器加载失败，已显示纯文本预览",
      d ? `（前 ${Nu} 字，完整内容请下载）` : "",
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
      p ? " " + p : ""
    ] }),
    m && o === "ready" && /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", disabled: !l || c, onClick: g, children: c ? "保存中…" : "保存" }) })
  ] });
}
function OD({
  preview: e,
  bridge: t
}) {
  return /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
    /* @__PURE__ */ i.jsx("b", { children: e.name }),
    /* @__PURE__ */ i.jsxs("small", { children: [
      Sj[e.kind],
      t.formatBytes(e.size) ? " · " + t.formatBytes(e.size) : "",
      e.path ? " · " + e.path : ""
    ] }),
    e.loading ? /* @__PURE__ */ i.jsx(An, { label: "正在读取预览…", rows: 2, className: "bc-note" }) : e.error ? /* @__PURE__ */ i.jsx(Cr, { className: "bc-err", text: e.error }) : e.kind === "image" && e.blobUrl ? /* @__PURE__ */ i.jsx("img", { className: "frame", alt: e.name, src: e.blobUrl }) : (e.kind === "pdf" || e.kind === "sheet" || e.kind === "csv") && e.blobUrl ? /* @__PURE__ */ i.jsx(MD, { preview: e }) : e.content || e.kind === "text" ? /* @__PURE__ */ i.jsx(AD, { preview: e, bridge: t }) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "后端未返回可预览内容，可下载查看。" }),
    /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onClosePreview(), children: "关闭预览" }) })
  ] });
}
function LD({
  live: e,
  trash: t,
  bridge: n
}) {
  const [r, o] = Q.useState(""), s = !!t.restoringId || !!t.purgingId || t.emptying, l = t.loaded && t.entries.length > 0 ? "（" + t.entries.length + "）" : "";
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
    t.open && (e ? t.loading && !t.loaded ? /* @__PURE__ */ i.jsx(An, { label: "正在读取回收站…", rows: 2, className: "bc-note" }) : t.error ? /* @__PURE__ */ i.jsx(
      Cr,
      {
        className: "bc-err",
        text: t.error,
        onRetry: () => n.onTrashRefresh()
      }
    ) : t.entries.length === 0 ? /* @__PURE__ */ i.jsx(
      Oe,
      {
        className: "bc-note",
        text: "回收站是空的。删除经审批执行后，文件会先移进回收站，可在这里恢复到原位置。"
      }
    ) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      t.entries.map((a) => {
        const c = a.path.split("/").filter(Boolean).pop() || a.path, u = n.formatDateTime(a.deletedAt), p = t.restoringId === a.backupId, f = t.purgingId === a.backupId, m = r === "restore:" + a.backupId, d = r === "purge:" + a.backupId;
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
                children: p ? "恢复中…" : "确认恢复到原位置"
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
          ] }) : d ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => {
                  o(""), n.onTrashPurge(a);
                },
                children: f ? "彻底删除中…" : "确认彻底删除（不可恢复）"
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
                children: p ? "恢复中…" : "恢复"
              }
            ),
            /* @__PURE__ */ i.jsx(
              "button",
              {
                type: "button",
                disabled: s,
                onClick: () => o("purge:" + a.backupId),
                children: f ? "彻底删除中…" : "彻底删除"
              }
            )
          ] }) })
        ] }, a.backupId);
      }),
      /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "恢复会把文件移回原位置；原位置已有同名文件时后端会拒绝，先改名或移走它再恢复。彻底删除不可恢复，删前会再确认一次；清空只删你有权删的条目，只读共享条目会跳过并如实报数。" })
    ] }) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "未连接后端，回收站连接后显示。删除经审批执行后，文件会先移进回收站，可在这里恢复。" }))
  ] });
}
function zD({
  snap: e,
  bridge: t
}) {
  const n = DD(e.sources);
  return /* @__PURE__ */ i.jsxs("section", { className: "bc-sec", "data-bc-zone": "results", children: [
    /* @__PURE__ */ i.jsx("h4", { children: "成果" }),
    e.live ? e.loading && n.length === 0 ? /* @__PURE__ */ i.jsx(An, { label: "正在读取成果…", rows: 2, className: "bc-note" }) : n.length === 0 ? /* @__PURE__ */ i.jsx(
      Oe,
      {
        className: "bc-note",
        text: "还没有成果。任务产出的文件会沉淀在这里。"
      }
    ) : n.map((r, o) => /* @__PURE__ */ i.jsxs("div", { className: "bc-item", children: [
      /* @__PURE__ */ i.jsx("b", { children: r.name }),
      /* @__PURE__ */ i.jsxs("small", { children: [
        Sj[r.kind],
        t.formatBytes(r.size) ? " · " + t.formatBytes(r.size) : "",
        " · 来自：" + r.from
      ] }),
      /* @__PURE__ */ i.jsx("div", { className: "bc-acts", children: r.url ? /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onOpen(r), children: "打开链接" }) : r.path ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onView(r), children: "查看" }),
        /* @__PURE__ */ i.jsx("button", { type: "button", onClick: () => t.onDownload(r), children: "下载" })
      ] }) : /* @__PURE__ */ i.jsx("span", { className: "bc-note", children: "后端未给可打开链接或文件路径" }) })
    ] }, r.name + "|" + r.path + "|" + r.url + "|" + o)) : /* @__PURE__ */ i.jsx("div", { className: "bc-note", children: "未连接后端，成果连接后显示。" }),
    e.error && /* @__PURE__ */ i.jsx("div", { className: "bc-err", role: "alert", children: e.error }),
    e.preview && /* @__PURE__ */ i.jsx(OD, { preview: e.preview, bridge: t }),
    /* @__PURE__ */ i.jsx(LD, { live: e.live, trash: e.trash, bridge: t })
  ] });
}
const Pu = /* @__PURE__ */ new Map();
function mT(e, t, n) {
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
    o = br(r), o._jcEl = r, Pu.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(zD, { snap: t, bridge: n })), !0;
}
const jj = ["pending", "pending_assignment", "running", "reviewing"], dh = [
  ["", "全部"],
  ["pending_assignment", "待指派"],
  ["pending", "待执行"],
  ["running", "执行中"],
  ["reviewing", "复核中"],
  ["completed", "已完成"],
  ["failed", "失败"],
  ["cancelled", "已取消"]
], $D = [
  ["priority", "重要先做"],
  ["newest", "最新创建"],
  ["oldest", "最早创建"],
  ["updated", "最近更新"],
  ["title", "按标题"]
];
function VD({ snap: e, bridge: t }) {
  return /* @__PURE__ */ i.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务状态筛选", children: [
    dh.map(([n, r]) => /* @__PURE__ */ i.jsx(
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
      te,
      {
        "aria-label": "任务排序",
        value: e.sort,
        onValueChange: (n) => t.onFilter(e.statusFilter, n),
        children: $D.map(([n, r]) => /* @__PURE__ */ i.jsx("option", { value: n, children: r }, n))
      }
    )
  ] });
}
function BD({ snap: e, bridge: t }) {
  const [n, r] = h.useState(""), [o, s] = h.useState(""), [l, a] = h.useState(!1);
  if (!e.employees.length)
    return /* @__PURE__ */ i.jsx("p", { className: "sub", children: "先创建一位 AI 员工，再派任务。" });
  const c = e.employees.some((p) => p.id === n) ? n : e.employees[0].id;
  async function u() {
    const p = o.trim();
    if (!(!p || l)) {
      a(!0);
      try {
        await t.onAssign(c, p) && s("");
      } finally {
        a(!1);
      }
    }
  }
  return /* @__PURE__ */ i.jsxs("div", { className: "work-form", children: [
    /* @__PURE__ */ i.jsx(
      te,
      {
        "aria-label": "选择员工",
        value: c,
        onValueChange: (p) => r(p),
        searchable: !0,
        children: e.employees.map((p) => /* @__PURE__ */ i.jsx("option", { value: p.id, children: p.name }, p.id))
      }
    ),
    /* @__PURE__ */ i.jsx(
      "input",
      {
        placeholder: "派一个任务，例如：整理本周客户询盘",
        "aria-label": "任务内容",
        value: o,
        onChange: (p) => s(p.target.value),
        onKeyDown: (p) => {
          p.key === "Enter" && !p.nativeEvent.isComposing && u();
        }
      }
    ),
    /* @__PURE__ */ i.jsx("button", { className: "chip", disabled: l, onClick: () => void u(), children: "派任务" })
  ] });
}
function HD({ snap: e, bridge: t }) {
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
            te,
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
const gf = {
  pending_assignment: ["pending", "cancelled"],
  pending: ["pending_assignment", "cancelled"],
  running: ["cancelled"],
  reviewing: ["cancelled"],
  failed: [],
  completed: [],
  cancelled: []
}, Bl = ["pending_assignment", "pending", "failed"], Lo = Object.fromEntries(
  dh.filter(([e]) => e)
);
function WD({
  employee: e
}) {
  const { isOver: t, setNodeRef: n } = uh({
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
function UD({
  task: e,
  snap: t,
  pending: n,
  onReassign: r,
  onSetStatus: o
}) {
  const s = (gf[e.status] || []).length > 0 || Bl.includes(e.status), { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = ej({
    id: "task:" + e.id,
    data: { kind: "task", taskId: e.id },
    disabled: !s || n
  }), p = gf[e.status] || [];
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
        (Bl.includes(e.status) || p.length > 0) && /* @__PURE__ */ i.jsxs("div", { className: "dnd-card-acts", children: [
          Bl.includes(e.status) && t.employees.length > 0 && /* @__PURE__ */ i.jsxs(
            te,
            {
              searchable: !0,
              "aria-label": "改派任务「" + e.title + "」",
              value: "",
              disabled: n,
              onValueChange: (f) => {
                f && r(e, f);
              },
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "改派给…" }),
                t.employees.filter((f) => f.id !== e.assigneeId).map((f) => /* @__PURE__ */ i.jsx("option", { value: f.id, children: f.name }, f.id))
              ]
            }
          ),
          p.length > 0 && /* @__PURE__ */ i.jsxs(
            te,
            {
              "aria-label": "改任务「" + e.title + "」状态",
              value: "",
              disabled: n,
              onValueChange: (f) => {
                f && o(e, f);
              },
              children: [
                /* @__PURE__ */ i.jsx("option", { value: "", children: "改状态…" }),
                p.map((f) => /* @__PURE__ */ i.jsx("option", { value: f, children: Lo[f] }, f))
              ]
            }
          )
        ] })
      ]
    }
  );
}
function GD({
  status: e,
  tasks: t,
  snap: n,
  pendingIds: r,
  onReassign: o,
  onSetStatus: s
}) {
  const l = ["pending_assignment", "pending", "cancelled"].includes(e), { isOver: a, setNodeRef: c } = uh({
    id: "col:" + e,
    data: { kind: "column", status: e }
  });
  return /* @__PURE__ */ i.jsxs(
    "section",
    {
      ref: c,
      className: "dnd-col" + (a ? " is-over" : "") + (l ? "" : " is-system"),
      "data-dnd-column": e,
      "aria-label": Lo[e] + "列",
      children: [
        /* @__PURE__ */ i.jsxs("div", { className: "dnd-col-head", children: [
          /* @__PURE__ */ i.jsx("b", { children: Lo[e] }),
          /* @__PURE__ */ i.jsx("span", { children: t.length })
        ] }),
        !l && /* @__PURE__ */ i.jsx("p", { className: "dnd-col-note", children: "系统状态，不能拖入" }),
        t.map((u) => /* @__PURE__ */ i.jsx(
          UD,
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
function KD({ snap: e, bridge: t }) {
  const n = nj(), [r, o] = h.useState({}), [s, l] = h.useState(/* @__PURE__ */ new Set()), [a, c] = h.useState(""), [u, p] = h.useState(""), f = e.tasks.map((w) => {
    const b = r[w.id];
    return b ? {
      ...w,
      status: b.status ?? w.status,
      statusLabel: Lo[b.status ?? w.status] ?? w.statusLabel,
      assigneeId: b.assigneeId ?? w.assigneeId,
      assigneeName: b.assigneeName ?? w.assigneeName
    } : w;
  }), m = (w) => {
    var b, C;
    return w.startsWith("task:") ? "任务「" + (((b = f.find((E) => E.id === w.slice(5))) == null ? void 0 : b.title) ?? "") + "」" : w.startsWith("emp:") ? "员工" + (((C = e.employees.find((E) => E.id === w.slice(4))) == null ? void 0 : C.name) ?? "") : w.startsWith("col:") ? (Lo[w.slice(4)] ?? "") + "列" : w;
  };
  async function d(w, b, C) {
    c(""), o((k) => ({ ...k, [w.id]: b })), l((k) => new Set(k).add(w.id));
    let E = !1;
    try {
      E = await C();
    } catch {
      E = !1;
    }
    l((k) => {
      const S = new Set(k);
      return S.delete(w.id), S;
    }), E || (o((k) => {
      const S = { ...k };
      return delete S[w.id], S;
    }), c("保存失败，任务「" + w.title + "」已回到原处。"));
  }
  function g(w, b) {
    const C = e.employees.find((E) => E.id === b);
    if (C) {
      if (!Bl.includes(w.status)) {
        c("任务「" + w.title + "」正在执行或已结束，不能改派。");
        return;
      }
      b !== w.assigneeId && d(
        w,
        { assigneeId: C.id, assigneeName: C.name },
        () => t.onReassign(w.id, C.id)
      );
    }
  }
  function x(w, b) {
    if (b !== w.status) {
      if (!(gf[w.status] || []).includes(b)) {
        c(
          "「" + (Lo[b] ?? b) + "」由执行和验证决定，不能拖动改成这个状态。"
        );
        return;
      }
      if (b === "pending" && !w.assigneeId && !w.assigneeName) {
        c("任务「" + w.title + "」还没有负责人，先拖到员工改派。");
        return;
      }
      d(w, { status: b }, () => t.onSetStatus(w.id, b));
    }
  }
  function j(w) {
    p(String(w.active.id)), c("");
  }
  function v(w) {
    var S;
    p("");
    const b = String(((S = w.active.data.current) == null ? void 0 : S.taskId) ?? ""), C = f.find((M) => M.id === b), E = w.over;
    if (!C || !E) return;
    const k = E.data.current || {};
    k.kind === "employee" ? g(C, String(k.employeeId)) : k.kind === "column" && x(C, String(k.status));
  }
  const y = f.find((w) => "task:" + w.id === u);
  return /* @__PURE__ */ i.jsxs(
    JS,
    {
      sensors: n,
      collisionDetection: ij,
      onDragStart: j,
      onDragEnd: v,
      onDragCancel: () => p(""),
      accessibility: {
        announcements: rj(m),
        screenReaderInstructions: { draggable: oj }
      },
      children: [
        /* @__PURE__ */ i.jsxs("p", { className: "sub dnd-hint", children: [
          "把任务卡拖到员工身上改派，拖到状态列改状态； 执行中、复核中、已完成、失败由系统和验证决定，不能拖入。",
          !e.live && "演示模式：拖动只改本机演示数据。"
        ] }),
        e.employees.length > 0 && /* @__PURE__ */ i.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖到员工改派", children: [
          /* @__PURE__ */ i.jsx("span", { className: "sub", children: "改派给：" }),
          e.employees.map((w) => /* @__PURE__ */ i.jsx(WD, { employee: w }, w.id))
        ] }),
        a && /* @__PURE__ */ i.jsx("p", { className: "dnd-error", role: "alert", children: a }),
        /* @__PURE__ */ i.jsx("div", { className: "dnd-cols", children: dh.filter(([w]) => w).map(([w]) => /* @__PURE__ */ i.jsx(
          GD,
          {
            status: w,
            tasks: f.filter((b) => b.status === w),
            snap: e,
            pendingIds: s,
            onReassign: g,
            onSetStatus: x
          },
          w
        )) }),
        /* @__PURE__ */ i.jsx(tj, { children: y ? /* @__PURE__ */ i.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ i.jsx("b", { children: y.title }) }) : null })
      ]
    }
  );
}
let Kg = !1, Pi = null;
function XD() {
  if (!Pi) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), Pi = import(
      /* @vite-ignore */
      e + "assets/org-flow.js"
    ), Pi.catch(() => {
      Pi = null;
    });
  }
  return Pi;
}
const B = {
  open: !1,
  loading: !1,
  saving: !1,
  data: null,
  selectedId: "",
  draft: null,
  dirty: !1,
  err: "",
  status: "",
  chunkErr: "",
  mountedKey: "",
  hostEl: null,
  handle: null
};
function YD({ snap: e, bridge: t }) {
  const [, n] = h.useState(0), r = () => n((d) => d + 1);
  function o(d) {
    !d || !d.clientWidth || (B.hostEl || (B.hostEl = document.createElement("div"), B.hostEl.setAttribute("data-workflow-editor-host", "1")), B.hostEl.parentElement !== d && d.appendChild(B.hostEl));
  }
  if (!e.live || !t.onLoadWorkflowGraph || !t.onSaveWorkflowGraph) return null;
  const s = B.data, l = (s == null ? void 0 : s.definitions.find(
    (d) => d.def_id === B.selectedId
  )) || null;
  h.useEffect(() => {
    B.open && B.data && l && c();
  });
  async function a() {
    if (B.open = !0, B.err = "", r(), B.data) {
      c();
      return;
    }
    B.loading = !0, r();
    try {
      const d = await t.onLoadWorkflowGraph();
      B.data = d;
      const g = d.definitions[0] || null;
      B.selectedId = g ? g.def_id : "", B.draft = g ? { nodes: g.nodes, edges: g.edges } : null, B.dirty = !1;
    } catch (d) {
      B.err = "流程定义读取失败：" + String(
        (d == null ? void 0 : d.message) || d
      );
    } finally {
      B.loading = !1, r(), c();
    }
  }
  function c() {
    var x;
    const d = (x = B.data) == null ? void 0 : x.definitions.find(
      (j) => j.def_id === B.selectedId
    );
    if (!d || !B.data) return;
    const g = d.def_id + "@" + d.version;
    B.mountedKey === g && B.handle || XD().then((j) => {
      var y;
      if (!B.hostEl || B.mountedKey === g && B.handle) return;
      (y = B.handle) == null || y.unmount();
      const v = B.hostEl.clientWidth || 720;
      B.handle = j.mountWorkflow(B.hostEl, {
        graphKey: g,
        graph: B.draft || { nodes: d.nodes, edges: d.edges },
        nodeTypes: B.data.nodeTypes,
        availWidth: v
      }, {
        onChange(w) {
          B.draft = w, B.dirty = !0, B.status = "", r();
        }
      }), B.mountedKey = g, B.chunkErr = "", r();
    }).catch(() => {
      B.chunkErr = "流程图编辑层未加载（离线或资源缺失），下面是后端定义的节点/连线清单，只读。", r();
    });
  }
  function u(d) {
    var x;
    B.selectedId = d;
    const g = (x = B.data) == null ? void 0 : x.definitions.find((j) => j.def_id === d);
    B.draft = g ? { nodes: g.nodes, edges: g.edges } : null, B.dirty = !1, B.err = "", B.status = "", r(), c();
  }
  async function p() {
    if (!(!l || !B.draft || B.saving)) {
      B.saving = !0, B.err = "", r();
      try {
        const d = await t.onSaveWorkflowGraph(l.def_id, {
          schema_version: l.schema_version,
          name: l.name,
          description: l.description,
          enabled: l.enabled,
          variables: l.variables,
          triggers: l.triggers,
          space_id: l.space_id,
          nodes: B.draft.nodes,
          edges: B.draft.edges
        }, l.version);
        B.data && (B.data = {
          ...B.data,
          definitions: B.data.definitions.map(
            (g) => g.def_id === d.def_id ? d : g
          )
        }), B.draft = { nodes: d.nodes, edges: d.edges }, B.dirty = !1, B.status = `已保存「${d.name}」版本 ${d.version}。`, r(), c();
      } catch (d) {
        B.err = "保存失败，未覆盖后端内容：" + String((d == null ? void 0 : d.message) || d);
      } finally {
        B.saving = !1, r();
      }
    }
  }
  async function f() {
    if (!B.saving) {
      B.saving = !0, B.err = "", r();
      try {
        const d = await t.onSaveWorkflowGraph("", {
          schema_version: 1,
          name: "新流程",
          description: "",
          enabled: !0,
          variables: {},
          triggers: [{ type: "manual" }],
          space_id: "",
          nodes: [
            {
              id: "start",
              type: "start",
              name: "开始",
              config: {},
              position: { x: 80, y: 160 }
            },
            {
              id: "execute",
              type: "agent",
              name: "Agent 执行",
              config: {},
              position: { x: 320, y: 160 }
            },
            {
              id: "end",
              type: "end",
              name: "结束",
              config: {},
              position: { x: 560, y: 160 }
            }
          ],
          edges: [
            { id: "e1", from: "start", to: "execute", condition: null },
            { id: "e2", from: "execute", to: "end", condition: null }
          ]
        }, 0);
        B.data && (B.data = {
          ...B.data,
          definitions: [d, ...B.data.definitions]
        }), B.selectedId = d.def_id, B.draft = { nodes: d.nodes, edges: d.edges }, B.dirty = !1, B.status = `已新建「${d.name}」，改完记得保存。`, r(), c();
      } catch (d) {
        B.err = "新建失败：" + String((d == null ? void 0 : d.message) || d);
      } finally {
        B.saving = !1, r();
      }
    }
  }
  async function m() {
    B.data = null, B.dirty = !1, B.status = "", await a();
  }
  return /* @__PURE__ */ i.jsxs(
    "div",
    {
      className: "card",
      style: { marginTop: "var(--sp-3)" },
      "data-workflow-graph-entry": "1",
      children: [
        /* @__PURE__ */ i.jsx("div", { className: "k", children: "流程图编辑" }),
        B.open ? /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
          /* @__PURE__ */ i.jsxs(
            "div",
            {
              className: "work-form",
              role: "group",
              "aria-label": "流程图编辑",
              style: { flexWrap: "wrap" },
              children: [
                /* @__PURE__ */ i.jsx(
                  te,
                  {
                    "aria-label": "选择流程定义",
                    value: B.selectedId,
                    onValueChange: u,
                    children: ((s == null ? void 0 : s.definitions) || []).map((d) => /* @__PURE__ */ i.jsxs("option", { value: d.def_id, children: [
                      d.name,
                      "（版本 ",
                      d.version,
                      "）"
                    ] }, d.def_id))
                  }
                ),
                /* @__PURE__ */ i.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: B.saving,
                    onClick: () => void f(),
                    children: "＋ 新建流程"
                  }
                ),
                /* @__PURE__ */ i.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: !l || !B.dirty || B.saving,
                    onClick: () => void p(),
                    children: B.saving ? "保存中…" : "保存流程图"
                  }
                ),
                /* @__PURE__ */ i.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: B.loading,
                    onClick: () => void m(),
                    children: "重新加载"
                  }
                ),
                B.dirty && /* @__PURE__ */ i.jsx("span", { className: "sub", children: "有未保存的修改" })
              ]
            }
          ),
          B.loading && /* @__PURE__ */ i.jsx("p", { className: "sub", children: "正在读取流程定义…" }),
          B.err && /* @__PURE__ */ i.jsx("p", { className: "dnd-error", role: "alert", children: B.err }),
          B.status && /* @__PURE__ */ i.jsx("p", { className: "sub", role: "status", children: B.status }),
          B.chunkErr && /* @__PURE__ */ i.jsx("p", { className: "sub", role: "status", children: B.chunkErr }),
          s && !s.definitions.length && !B.loading && /* @__PURE__ */ i.jsx("p", { className: "sub", children: "还没有流程定义，点「＋ 新建流程」创建第一条。" }),
          /* @__PURE__ */ i.jsx("div", { ref: o }),
          B.chunkErr && l && /* @__PURE__ */ i.jsxs("div", { children: [
            l.nodes.map((d) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
              d.name,
              /* @__PURE__ */ i.jsx("small", { children: d.type })
            ] }) }, d.id)),
            l.edges.map((d, g) => /* @__PURE__ */ i.jsx("div", { className: "work-row", children: /* @__PURE__ */ i.jsxs("div", { children: [
              d.from,
              " → ",
              d.to
            ] }) }, d.id || g))
          ] })
        ] }) : /* @__PURE__ */ i.jsxs("div", { className: "work-row", children: [
          /* @__PURE__ */ i.jsxs("div", { children: [
            /* @__PURE__ */ i.jsx("b", { children: "工作流定义" }),
            /* @__PURE__ */ i.jsx("small", { children: "节点与连线来自后端流程定义，编辑后保存回后端。" })
          ] }),
          /* @__PURE__ */ i.jsx(
            "button",
            {
              type: "button",
              className: "chip",
              onClick: () => void a(),
              children: "打开流程图编辑"
            }
          )
        ] })
      ]
    }
  );
}
function qD({ snap: e, bridge: t }) {
  const [n, r] = h.useState(Kg);
  function o(s) {
    Kg = s, r(s), s && e.statusFilter && t.onFilter("", e.sort);
  }
  return /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
    /* @__PURE__ */ i.jsx(BD, { snap: e, bridge: t }),
    /* @__PURE__ */ i.jsx(HD, { snap: e, bridge: t }),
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
    n ? /* @__PURE__ */ i.jsx(KD, { snap: e, bridge: t }) : /* @__PURE__ */ i.jsxs(i.Fragment, { children: [
      /* @__PURE__ */ i.jsx(VD, { snap: e, bridge: t }),
      e.tasks.length ? /* @__PURE__ */ i.jsx("div", { className: "card", children: /* @__PURE__ */ i.jsx(
        eh,
        {
          ariaLabel: "任务表",
          data: e.tasks,
          getRowId: (s) => s.id,
          filterPlaceholder: "筛选任务…",
          emptyText: e.statusFilter ? "暂无此状态的任务" : "暂无任务",
          selectable: (s) => e.live ? jj.includes(s.status) : s.status !== "completed",
          bulkActions: e.live ? [{ label: "批量取消", onRun: t.onBatchCancel }] : [{ label: "批量标记完成", onRun: t.onBatchDemoDone }],
          columns: QD(e, t)
        }
      ) }) : /* @__PURE__ */ i.jsx(
        Oe,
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
        /* @__PURE__ */ i.jsx("small", { children: /* @__PURE__ */ i.jsx(VN, { text: s.summary }) })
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
    ] }) : null,
    /* @__PURE__ */ i.jsx(YD, { snap: e, bridge: t })
  ] });
}
function QD(e, t) {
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
          jj.includes(r.status) && /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onCancel(r.id), children: e.confirmCancelId === r.id ? "确认取消" : "取消" })
        ] }) : /* @__PURE__ */ i.jsx("button", { className: "chip", onClick: () => t.onDemoDone(r.id), children: r.status === "completed" ? "已完成" : "标记完成" }) });
      }
    }
  ];
}
const _u = /* @__PURE__ */ new Map();
function gT(e, t, n) {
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
    o = br(r), o._jcEl = r, _u.set(e, o);
  }
  return o.render(/* @__PURE__ */ i.jsx(qD, { snap: t, bridge: n })), !0;
}
export {
  hT as mountApprovalTierIsland,
  uT as mountAppsError,
  cT as mountAppsIsland,
  dT as mountAppsModal,
  fT as mountConnectIsland,
  sT as mountOrgStageIsland,
  iT as mountProfileIsland,
  oT as mountSettingsIsland,
  lT as mountSkillsIsland,
  aT as mountSkillsModal,
  pT as mountUsageIsland,
  mT as renderFilesIsland,
  gT as renderTaskIsland
};
