var yp = (e) => {
  throw TypeError(e);
};
var wp = (e, t, n) => t.has(e) || yp("Cannot " + n);
var Ue = (e, t, n) => (wp(e, t, "read from private field"), n ? n.call(e) : t.get(e)), Sp = (e, t, n) => t.has(e) ? yp("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(e) : t.set(e, n), wc = (e, t, n, r) => (wp(e, t, "write to private field"), r ? r.call(e, n) : t.set(e, n), n);
function Dj(e, t) {
  for (var n = 0; n < t.length; n++) {
    const r = t[n];
    if (typeof r != "string" && !Array.isArray(r)) {
      for (const o in r)
        if (o !== "default" && !(o in e)) {
          const i = Object.getOwnPropertyDescriptor(r, o);
          i && Object.defineProperty(e, o, i.get ? i : {
            enumerable: !0,
            get: () => r[o]
          });
        }
    }
  }
  return Object.freeze(Object.defineProperty(e, Symbol.toStringTag, { value: "Module" }));
}
function Zg(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Jg = { exports: {} }, Ia = {}, ev = { exports: {} }, se = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Si = Symbol.for("react.element"), Mj = Symbol.for("react.portal"), Fj = Symbol.for("react.fragment"), Aj = Symbol.for("react.strict_mode"), Oj = Symbol.for("react.profiler"), Lj = Symbol.for("react.provider"), zj = Symbol.for("react.context"), $j = Symbol.for("react.forward_ref"), Vj = Symbol.for("react.suspense"), Bj = Symbol.for("react.memo"), Wj = Symbol.for("react.lazy"), jp = Symbol.iterator;
function Hj(e) {
  return e === null || typeof e != "object" ? null : (e = jp && e[jp] || e["@@iterator"], typeof e == "function" ? e : null);
}
var tv = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, nv = Object.assign, rv = {};
function Qo(e, t, n) {
  this.props = e, this.context = t, this.refs = rv, this.updater = n || tv;
}
Qo.prototype.isReactComponent = {};
Qo.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
Qo.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function ov() {
}
ov.prototype = Qo.prototype;
function wf(e, t, n) {
  this.props = e, this.context = t, this.refs = rv, this.updater = n || tv;
}
var Sf = wf.prototype = new ov();
Sf.constructor = wf;
nv(Sf, Qo.prototype);
Sf.isPureReactComponent = !0;
var bp = Array.isArray, sv = Object.prototype.hasOwnProperty, jf = { current: null }, iv = { key: !0, ref: !0, __self: !0, __source: !0 };
function lv(e, t, n) {
  var r, o = {}, i = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (i = "" + t.key), t) sv.call(t, r) && !iv.hasOwnProperty(r) && (o[r] = t[r]);
  var a = arguments.length - 2;
  if (a === 1) o.children = n;
  else if (1 < a) {
    for (var c = Array(a), u = 0; u < a; u++) c[u] = arguments[u + 2];
    o.children = c;
  }
  if (e && e.defaultProps) for (r in a = e.defaultProps, a) o[r] === void 0 && (o[r] = a[r]);
  return { $$typeof: Si, type: e, key: i, ref: l, props: o, _owner: jf.current };
}
function Uj(e, t) {
  return { $$typeof: Si, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function bf(e) {
  return typeof e == "object" && e !== null && e.$$typeof === Si;
}
function Gj(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var Cp = /\/+/g;
function Sc(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? Gj("" + e.key) : t.toString(36);
}
function xl(e, t, n, r, o) {
  var i = typeof e;
  (i === "undefined" || i === "boolean") && (e = null);
  var l = !1;
  if (e === null) l = !0;
  else switch (i) {
    case "string":
    case "number":
      l = !0;
      break;
    case "object":
      switch (e.$$typeof) {
        case Si:
        case Mj:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + Sc(l, 0) : r, bp(o) ? (n = "", e != null && (n = e.replace(Cp, "$&/") + "/"), xl(o, t, n, "", function(u) {
    return u;
  })) : o != null && (bf(o) && (o = Uj(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(Cp, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", bp(e)) for (var a = 0; a < e.length; a++) {
    i = e[a];
    var c = r + Sc(i, a);
    l += xl(i, t, n, c, o);
  }
  else if (c = Hj(e), typeof c == "function") for (e = c.call(e), a = 0; !(i = e.next()).done; ) i = i.value, c = r + Sc(i, a++), l += xl(i, t, n, c, o);
  else if (i === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return l;
}
function Oi(e, t, n) {
  if (e == null) return e;
  var r = [], o = 0;
  return xl(e, r, "", "", function(i) {
    return t.call(n, i, o++);
  }), r;
}
function Kj(e) {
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
var st = { current: null }, yl = { transition: null }, Xj = { ReactCurrentDispatcher: st, ReactCurrentBatchConfig: yl, ReactCurrentOwner: jf };
function av() {
  throw Error("act(...) is not supported in production builds of React.");
}
se.Children = { map: Oi, forEach: function(e, t, n) {
  Oi(e, function() {
    t.apply(this, arguments);
  }, n);
}, count: function(e) {
  var t = 0;
  return Oi(e, function() {
    t++;
  }), t;
}, toArray: function(e) {
  return Oi(e, function(t) {
    return t;
  }) || [];
}, only: function(e) {
  if (!bf(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
se.Component = Qo;
se.Fragment = Fj;
se.Profiler = Oj;
se.PureComponent = wf;
se.StrictMode = Aj;
se.Suspense = Vj;
se.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Xj;
se.act = av;
se.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = nv({}, e.props), o = e.key, i = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (i = t.ref, l = jf.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var a = e.type.defaultProps;
    for (c in t) sv.call(t, c) && !iv.hasOwnProperty(c) && (r[c] = t[c] === void 0 && a !== void 0 ? a[c] : t[c]);
  }
  var c = arguments.length - 2;
  if (c === 1) r.children = n;
  else if (1 < c) {
    a = Array(c);
    for (var u = 0; u < c; u++) a[u] = arguments[u + 2];
    r.children = a;
  }
  return { $$typeof: Si, type: e.type, key: o, ref: i, props: r, _owner: l };
};
se.createContext = function(e) {
  return e = { $$typeof: zj, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: Lj, _context: e }, e.Consumer = e;
};
se.createElement = lv;
se.createFactory = function(e) {
  var t = lv.bind(null, e);
  return t.type = e, t;
};
se.createRef = function() {
  return { current: null };
};
se.forwardRef = function(e) {
  return { $$typeof: $j, render: e };
};
se.isValidElement = bf;
se.lazy = function(e) {
  return { $$typeof: Wj, _payload: { _status: -1, _result: e }, _init: Kj };
};
se.memo = function(e, t) {
  return { $$typeof: Bj, type: e, compare: t === void 0 ? null : t };
};
se.startTransition = function(e) {
  var t = yl.transition;
  yl.transition = {};
  try {
    e();
  } finally {
    yl.transition = t;
  }
};
se.unstable_act = av;
se.useCallback = function(e, t) {
  return st.current.useCallback(e, t);
};
se.useContext = function(e) {
  return st.current.useContext(e);
};
se.useDebugValue = function() {
};
se.useDeferredValue = function(e) {
  return st.current.useDeferredValue(e);
};
se.useEffect = function(e, t) {
  return st.current.useEffect(e, t);
};
se.useId = function() {
  return st.current.useId();
};
se.useImperativeHandle = function(e, t, n) {
  return st.current.useImperativeHandle(e, t, n);
};
se.useInsertionEffect = function(e, t) {
  return st.current.useInsertionEffect(e, t);
};
se.useLayoutEffect = function(e, t) {
  return st.current.useLayoutEffect(e, t);
};
se.useMemo = function(e, t) {
  return st.current.useMemo(e, t);
};
se.useReducer = function(e, t, n) {
  return st.current.useReducer(e, t, n);
};
se.useRef = function(e) {
  return st.current.useRef(e);
};
se.useState = function(e) {
  return st.current.useState(e);
};
se.useSyncExternalStore = function(e, t, n) {
  return st.current.useSyncExternalStore(e, t, n);
};
se.useTransition = function() {
  return st.current.useTransition();
};
se.version = "18.3.1";
ev.exports = se;
var p = ev.exports;
const Q = /* @__PURE__ */ Zg(p), mn = /* @__PURE__ */ Dj({
  __proto__: null,
  default: Q
}, [p]);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Yj = p, qj = Symbol.for("react.element"), Qj = Symbol.for("react.fragment"), Zj = Object.prototype.hasOwnProperty, Jj = Yj.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, eb = { key: !0, ref: !0, __self: !0, __source: !0 };
function cv(e, t, n) {
  var r, o = {}, i = null, l = null;
  n !== void 0 && (i = "" + n), t.key !== void 0 && (i = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) Zj.call(t, r) && !eb.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: qj, type: e, key: i, ref: l, props: o, _owner: Jj.current };
}
Ia.Fragment = Qj;
Ia.jsx = cv;
Ia.jsxs = cv;
Jg.exports = Ia;
var s = Jg.exports, uv = { exports: {} }, kt = {}, dv = { exports: {} }, fv = {};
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
        var K = 2 * ($ + 1) - 1, H = T[K], G = K + 1, q = T[G];
        if (0 > o(H, I)) G < F && 0 > o(q, H) ? (T[$] = q, T[G] = I, $ = G) : (T[$] = H, T[K] = I, $ = K);
        else if (G < F && 0 > o(q, I)) T[$] = q, T[G] = I, $ = G;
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
    var i = performance;
    e.unstable_now = function() {
      return i.now();
    };
  } else {
    var l = Date, a = l.now();
    e.unstable_now = function() {
      return l.now() - a;
    };
  }
  var c = [], u = [], h = 1, f = null, m = 3, d = !1, v = !1, y = !1, j = typeof setTimeout == "function" ? setTimeout : null, x = typeof clearTimeout == "function" ? clearTimeout : null, g = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function w(T) {
    for (var A = n(u); A !== null; ) {
      if (A.callback === null) r(u);
      else if (A.startTime <= T) r(u), A.sortIndex = A.expirationTime, t(c, A);
      else break;
      A = n(u);
    }
  }
  function b(T) {
    if (y = !1, w(T), !v) if (n(c) !== null) v = !0, L(C);
    else {
      var A = n(u);
      A !== null && O(b, A.startTime - T);
    }
  }
  function C(T, A) {
    v = !1, y && (y = !1, x(S), S = -1), d = !0;
    var I = m;
    try {
      for (w(A), f = n(c); f !== null && (!(f.expirationTime > A) || T && !D()); ) {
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
  var E = !1, k = null, S = -1, M = 5, R = -1;
  function D() {
    return !(e.unstable_now() - R < M);
  }
  function z() {
    if (k !== null) {
      var T = e.unstable_now();
      R = T;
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
    var N = new MessageChannel(), _ = N.port2;
    N.port1.onmessage = z, P = function() {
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
    v || d || (v = !0, L(C));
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
    return F = I + F, T = { id: h++, callback: A, priorityLevel: T, startTime: I, expirationTime: F, sortIndex: -1 }, I > $ ? (T.sortIndex = I, t(u, T), n(c) === null && T === n(u) && (y ? (x(S), S = -1) : y = !0, O(b, I - $))) : (T.sortIndex = F, t(c, T), v || d || (v = !0, L(C))), T;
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
})(fv);
dv.exports = fv;
var tb = dv.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var nb = p, bt = tb;
function W(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var hv = /* @__PURE__ */ new Set(), Xs = {};
function qr(e, t) {
  zo(e, t), zo(e + "Capture", t);
}
function zo(e, t) {
  for (Xs[e] = t, e = 0; e < t.length; e++) hv.add(t[e]);
}
var Nn = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Du = Object.prototype.hasOwnProperty, rb = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, kp = {}, Ep = {};
function ob(e) {
  return Du.call(Ep, e) ? !0 : Du.call(kp, e) ? !1 : rb.test(e) ? Ep[e] = !0 : (kp[e] = !0, !1);
}
function sb(e, t, n, r) {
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
function ib(e, t, n, r) {
  if (t === null || typeof t > "u" || sb(e, t, n, r)) return !0;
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
function it(e, t, n, r, o, i, l) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = o, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = i, this.removeEmptyString = l;
}
var Xe = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  Xe[e] = new it(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var t = e[0];
  Xe[t] = new it(t, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  Xe[e] = new it(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  Xe[e] = new it(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  Xe[e] = new it(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  Xe[e] = new it(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  Xe[e] = new it(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  Xe[e] = new it(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  Xe[e] = new it(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var Cf = /[\-:]([a-z])/g;
function kf(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    Cf,
    kf
  );
  Xe[t] = new it(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(Cf, kf);
  Xe[t] = new it(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(Cf, kf);
  Xe[t] = new it(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Xe[e] = new it(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Xe.xlinkHref = new it("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Xe[e] = new it(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function Ef(e, t, n, r) {
  var o = Xe.hasOwnProperty(t) ? Xe[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (ib(t, n, o, r) && (n = null), r || o === null ? ob(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Fn = nb.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, Li = Symbol.for("react.element"), xo = Symbol.for("react.portal"), yo = Symbol.for("react.fragment"), Nf = Symbol.for("react.strict_mode"), Mu = Symbol.for("react.profiler"), pv = Symbol.for("react.provider"), mv = Symbol.for("react.context"), Rf = Symbol.for("react.forward_ref"), Fu = Symbol.for("react.suspense"), Au = Symbol.for("react.suspense_list"), Pf = Symbol.for("react.memo"), Kn = Symbol.for("react.lazy"), gv = Symbol.for("react.offscreen"), Np = Symbol.iterator;
function us(e) {
  return e === null || typeof e != "object" ? null : (e = Np && e[Np] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Pe = Object.assign, jc;
function _s(e) {
  if (jc === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    jc = t && t[1] || "";
  }
  return `
` + jc + e;
}
var bc = !1;
function Cc(e, t) {
  if (!e || bc) return "";
  bc = !0;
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
`), i = r.stack.split(`
`), l = o.length - 1, a = i.length - 1; 1 <= l && 0 <= a && o[l] !== i[a]; ) a--;
      for (; 1 <= l && 0 <= a; l--, a--) if (o[l] !== i[a]) {
        if (l !== 1 || a !== 1)
          do
            if (l--, a--, 0 > a || o[l] !== i[a]) {
              var c = `
` + o[l].replace(" at new ", " at ");
              return e.displayName && c.includes("<anonymous>") && (c = c.replace("<anonymous>", e.displayName)), c;
            }
          while (1 <= l && 0 <= a);
        break;
      }
    }
  } finally {
    bc = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? _s(e) : "";
}
function lb(e) {
  switch (e.tag) {
    case 5:
      return _s(e.type);
    case 16:
      return _s("Lazy");
    case 13:
      return _s("Suspense");
    case 19:
      return _s("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = Cc(e.type, !1), e;
    case 11:
      return e = Cc(e.type.render, !1), e;
    case 1:
      return e = Cc(e.type, !0), e;
    default:
      return "";
  }
}
function Ou(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case yo:
      return "Fragment";
    case xo:
      return "Portal";
    case Mu:
      return "Profiler";
    case Nf:
      return "StrictMode";
    case Fu:
      return "Suspense";
    case Au:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case mv:
      return (e.displayName || "Context") + ".Consumer";
    case pv:
      return (e._context.displayName || "Context") + ".Provider";
    case Rf:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case Pf:
      return t = e.displayName || null, t !== null ? t : Ou(e.type) || "Memo";
    case Kn:
      t = e._payload, e = e._init;
      try {
        return Ou(e(t));
      } catch {
      }
  }
  return null;
}
function ab(e) {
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
      return Ou(t);
    case 8:
      return t === Nf ? "StrictMode" : "Mode";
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
function vv(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function cb(e) {
  var t = vv(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
  if (!e.hasOwnProperty(t) && typeof n < "u" && typeof n.get == "function" && typeof n.set == "function") {
    var o = n.get, i = n.set;
    return Object.defineProperty(e, t, { configurable: !0, get: function() {
      return o.call(this);
    }, set: function(l) {
      r = "" + l, i.call(this, l);
    } }), Object.defineProperty(e, t, { enumerable: n.enumerable }), { getValue: function() {
      return r;
    }, setValue: function(l) {
      r = "" + l;
    }, stopTracking: function() {
      e._valueTracker = null, delete e[t];
    } };
  }
}
function zi(e) {
  e._valueTracker || (e._valueTracker = cb(e));
}
function xv(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = vv(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function Hl(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function Lu(e, t) {
  var n = t.checked;
  return Pe({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
}
function Rp(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = pr(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function yv(e, t) {
  t = t.checked, t != null && Ef(e, "checked", t, !1);
}
function zu(e, t) {
  yv(e, t);
  var n = pr(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? $u(e, t.type, n) : t.hasOwnProperty("defaultValue") && $u(e, t.type, pr(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function Pp(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function $u(e, t, n) {
  (t !== "number" || Hl(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var Is = Array.isArray;
function _o(e, t, n, r) {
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
function Vu(e, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(W(91));
  return Pe({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function _p(e, t) {
  var n = t.value;
  if (n == null) {
    if (n = t.children, t = t.defaultValue, n != null) {
      if (t != null) throw Error(W(92));
      if (Is(n)) {
        if (1 < n.length) throw Error(W(93));
        n = n[0];
      }
      t = n;
    }
    t == null && (t = ""), n = t;
  }
  e._wrapperState = { initialValue: pr(n) };
}
function wv(e, t) {
  var n = pr(t.value), r = pr(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function Ip(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function Sv(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function Bu(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? Sv(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var $i, jv = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, o) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(t, n, r, o);
    });
  } : e;
}(function(e, t) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
  else {
    for ($i = $i || document.createElement("div"), $i.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = $i.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; t.firstChild; ) e.appendChild(t.firstChild);
  }
});
function Ys(e, t) {
  if (t) {
    var n = e.firstChild;
    if (n && n === e.lastChild && n.nodeType === 3) {
      n.nodeValue = t;
      return;
    }
  }
  e.textContent = t;
}
var Ms = {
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
}, ub = ["Webkit", "ms", "Moz", "O"];
Object.keys(Ms).forEach(function(e) {
  ub.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), Ms[t] = Ms[e];
  });
});
function bv(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Ms.hasOwnProperty(e) && Ms[e] ? ("" + t).trim() : t + "px";
}
function Cv(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = bv(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var db = Pe({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function Wu(e, t) {
  if (t) {
    if (db[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(W(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(W(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(W(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(W(62));
  }
}
function Hu(e, t) {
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
var Uu = null;
function _f(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Gu = null, Io = null, To = null;
function Tp(e) {
  if (e = Ci(e)) {
    if (typeof Gu != "function") throw Error(W(280));
    var t = e.stateNode;
    t && (t = Aa(t), Gu(e.stateNode, e.type, t));
  }
}
function kv(e) {
  Io ? To ? To.push(e) : To = [e] : Io = e;
}
function Ev() {
  if (Io) {
    var e = Io, t = To;
    if (To = Io = null, Tp(e), t) for (e = 0; e < t.length; e++) Tp(t[e]);
  }
}
function Nv(e, t) {
  return e(t);
}
function Rv() {
}
var kc = !1;
function Pv(e, t, n) {
  if (kc) return e(t, n);
  kc = !0;
  try {
    return Nv(e, t, n);
  } finally {
    kc = !1, (Io !== null || To !== null) && (Rv(), Ev());
  }
}
function qs(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Aa(n);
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
  if (n && typeof n != "function") throw Error(W(231, t, typeof n));
  return n;
}
var Ku = !1;
if (Nn) try {
  var ds = {};
  Object.defineProperty(ds, "passive", { get: function() {
    Ku = !0;
  } }), window.addEventListener("test", ds, ds), window.removeEventListener("test", ds, ds);
} catch {
  Ku = !1;
}
function fb(e, t, n, r, o, i, l, a, c) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, u);
  } catch (h) {
    this.onError(h);
  }
}
var Fs = !1, Ul = null, Gl = !1, Xu = null, hb = { onError: function(e) {
  Fs = !0, Ul = e;
} };
function pb(e, t, n, r, o, i, l, a, c) {
  Fs = !1, Ul = null, fb.apply(hb, arguments);
}
function mb(e, t, n, r, o, i, l, a, c) {
  if (pb.apply(this, arguments), Fs) {
    if (Fs) {
      var u = Ul;
      Fs = !1, Ul = null;
    } else throw Error(W(198));
    Gl || (Gl = !0, Xu = u);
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
function _v(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function Dp(e) {
  if (Qr(e) !== e) throw Error(W(188));
}
function gb(e) {
  var t = e.alternate;
  if (!t) {
    if (t = Qr(e), t === null) throw Error(W(188));
    return t !== e ? null : e;
  }
  for (var n = e, r = t; ; ) {
    var o = n.return;
    if (o === null) break;
    var i = o.alternate;
    if (i === null) {
      if (r = o.return, r !== null) {
        n = r;
        continue;
      }
      break;
    }
    if (o.child === i.child) {
      for (i = o.child; i; ) {
        if (i === n) return Dp(o), e;
        if (i === r) return Dp(o), t;
        i = i.sibling;
      }
      throw Error(W(188));
    }
    if (n.return !== r.return) n = o, r = i;
    else {
      for (var l = !1, a = o.child; a; ) {
        if (a === n) {
          l = !0, n = o, r = i;
          break;
        }
        if (a === r) {
          l = !0, r = o, n = i;
          break;
        }
        a = a.sibling;
      }
      if (!l) {
        for (a = i.child; a; ) {
          if (a === n) {
            l = !0, n = i, r = o;
            break;
          }
          if (a === r) {
            l = !0, r = i, n = o;
            break;
          }
          a = a.sibling;
        }
        if (!l) throw Error(W(189));
      }
    }
    if (n.alternate !== r) throw Error(W(190));
  }
  if (n.tag !== 3) throw Error(W(188));
  return n.stateNode.current === n ? e : t;
}
function Iv(e) {
  return e = gb(e), e !== null ? Tv(e) : null;
}
function Tv(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Tv(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Dv = bt.unstable_scheduleCallback, Mp = bt.unstable_cancelCallback, vb = bt.unstable_shouldYield, xb = bt.unstable_requestPaint, Te = bt.unstable_now, yb = bt.unstable_getCurrentPriorityLevel, If = bt.unstable_ImmediatePriority, Mv = bt.unstable_UserBlockingPriority, Kl = bt.unstable_NormalPriority, wb = bt.unstable_LowPriority, Fv = bt.unstable_IdlePriority, Ta = null, dn = null;
function Sb(e) {
  if (dn && typeof dn.onCommitFiberRoot == "function") try {
    dn.onCommitFiberRoot(Ta, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var Yt = Math.clz32 ? Math.clz32 : Cb, jb = Math.log, bb = Math.LN2;
function Cb(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (jb(e) / bb | 0) | 0;
}
var Vi = 64, Bi = 4194304;
function Ts(e) {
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
function Xl(e, t) {
  var n = e.pendingLanes;
  if (n === 0) return 0;
  var r = 0, o = e.suspendedLanes, i = e.pingedLanes, l = n & 268435455;
  if (l !== 0) {
    var a = l & ~o;
    a !== 0 ? r = Ts(a) : (i &= l, i !== 0 && (r = Ts(i)));
  } else l = n & ~o, l !== 0 ? r = Ts(l) : i !== 0 && (r = Ts(i));
  if (r === 0) return 0;
  if (t !== 0 && t !== r && !(t & o) && (o = r & -r, i = t & -t, o >= i || o === 16 && (i & 4194240) !== 0)) return t;
  if (r & 4 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - Yt(t), o = 1 << n, r |= e[n], t &= ~o;
  return r;
}
function kb(e, t) {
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
function Eb(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, i = e.pendingLanes; 0 < i; ) {
    var l = 31 - Yt(i), a = 1 << l, c = o[l];
    c === -1 ? (!(a & n) || a & r) && (o[l] = kb(a, t)) : c <= t && (e.expiredLanes |= a), i &= ~a;
  }
}
function Yu(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Av() {
  var e = Vi;
  return Vi <<= 1, !(Vi & 4194240) && (Vi = 64), e;
}
function Ec(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function ji(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - Yt(t), e[t] = n;
}
function Nb(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - Yt(n), i = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~i;
  }
}
function Tf(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - Yt(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var he = 0;
function Ov(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Lv, Df, zv, $v, Vv, qu = !1, Wi = [], rr = null, or = null, sr = null, Qs = /* @__PURE__ */ new Map(), Zs = /* @__PURE__ */ new Map(), Qn = [], Rb = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function Fp(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      rr = null;
      break;
    case "dragenter":
    case "dragleave":
      or = null;
      break;
    case "mouseover":
    case "mouseout":
      sr = null;
      break;
    case "pointerover":
    case "pointerout":
      Qs.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      Zs.delete(t.pointerId);
  }
}
function fs(e, t, n, r, o, i) {
  return e === null || e.nativeEvent !== i ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: i, targetContainers: [o] }, t !== null && (t = Ci(t), t !== null && Df(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function Pb(e, t, n, r, o) {
  switch (t) {
    case "focusin":
      return rr = fs(rr, e, t, n, r, o), !0;
    case "dragenter":
      return or = fs(or, e, t, n, r, o), !0;
    case "mouseover":
      return sr = fs(sr, e, t, n, r, o), !0;
    case "pointerover":
      var i = o.pointerId;
      return Qs.set(i, fs(Qs.get(i) || null, e, t, n, r, o)), !0;
    case "gotpointercapture":
      return i = o.pointerId, Zs.set(i, fs(Zs.get(i) || null, e, t, n, r, o)), !0;
  }
  return !1;
}
function Bv(e) {
  var t = Dr(e.target);
  if (t !== null) {
    var n = Qr(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = _v(n), t !== null) {
          e.blockedOn = t, Vv(e.priority, function() {
            zv(n);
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
function wl(e) {
  if (e.blockedOn !== null) return !1;
  for (var t = e.targetContainers; 0 < t.length; ) {
    var n = Qu(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      Uu = r, n.target.dispatchEvent(r), Uu = null;
    } else return t = Ci(n), t !== null && Df(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function Ap(e, t, n) {
  wl(e) && n.delete(t);
}
function _b() {
  qu = !1, rr !== null && wl(rr) && (rr = null), or !== null && wl(or) && (or = null), sr !== null && wl(sr) && (sr = null), Qs.forEach(Ap), Zs.forEach(Ap);
}
function hs(e, t) {
  e.blockedOn === t && (e.blockedOn = null, qu || (qu = !0, bt.unstable_scheduleCallback(bt.unstable_NormalPriority, _b)));
}
function Js(e) {
  function t(o) {
    return hs(o, e);
  }
  if (0 < Wi.length) {
    hs(Wi[0], e);
    for (var n = 1; n < Wi.length; n++) {
      var r = Wi[n];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (rr !== null && hs(rr, e), or !== null && hs(or, e), sr !== null && hs(sr, e), Qs.forEach(t), Zs.forEach(t), n = 0; n < Qn.length; n++) r = Qn[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < Qn.length && (n = Qn[0], n.blockedOn === null); ) Bv(n), n.blockedOn === null && Qn.shift();
}
var Do = Fn.ReactCurrentBatchConfig, Yl = !0;
function Ib(e, t, n, r) {
  var o = he, i = Do.transition;
  Do.transition = null;
  try {
    he = 1, Mf(e, t, n, r);
  } finally {
    he = o, Do.transition = i;
  }
}
function Tb(e, t, n, r) {
  var o = he, i = Do.transition;
  Do.transition = null;
  try {
    he = 4, Mf(e, t, n, r);
  } finally {
    he = o, Do.transition = i;
  }
}
function Mf(e, t, n, r) {
  if (Yl) {
    var o = Qu(e, t, n, r);
    if (o === null) Ac(e, t, r, ql, n), Fp(e, r);
    else if (Pb(o, e, t, n, r)) r.stopPropagation();
    else if (Fp(e, r), t & 4 && -1 < Rb.indexOf(e)) {
      for (; o !== null; ) {
        var i = Ci(o);
        if (i !== null && Lv(i), i = Qu(e, t, n, r), i === null && Ac(e, t, r, ql, n), i === o) break;
        o = i;
      }
      o !== null && r.stopPropagation();
    } else Ac(e, t, r, null, n);
  }
}
var ql = null;
function Qu(e, t, n, r) {
  if (ql = null, e = _f(r), e = Dr(e), e !== null) if (t = Qr(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = _v(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return ql = e, null;
}
function Wv(e) {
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
      switch (yb()) {
        case If:
          return 1;
        case Mv:
          return 4;
        case Kl:
        case wb:
          return 16;
        case Fv:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var er = null, Ff = null, Sl = null;
function Hv() {
  if (Sl) return Sl;
  var e, t = Ff, n = t.length, r, o = "value" in er ? er.value : er.textContent, i = o.length;
  for (e = 0; e < n && t[e] === o[e]; e++) ;
  var l = n - e;
  for (r = 1; r <= l && t[n - r] === o[i - r]; r++) ;
  return Sl = o.slice(e, 1 < r ? 1 - r : void 0);
}
function jl(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function Hi() {
  return !0;
}
function Op() {
  return !1;
}
function Et(e) {
  function t(n, r, o, i, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = i, this.target = l, this.currentTarget = null;
    for (var a in e) e.hasOwnProperty(a) && (n = e[a], this[a] = n ? n(i) : i[a]);
    return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? Hi : Op, this.isPropagationStopped = Op, this;
  }
  return Pe(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = Hi);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = Hi);
  }, persist: function() {
  }, isPersistent: Hi }), t;
}
var Zo = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, Af = Et(Zo), bi = Pe({}, Zo, { view: 0, detail: 0 }), Db = Et(bi), Nc, Rc, ps, Da = Pe({}, bi, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: Of, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== ps && (ps && e.type === "mousemove" ? (Nc = e.screenX - ps.screenX, Rc = e.screenY - ps.screenY) : Rc = Nc = 0, ps = e), Nc);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : Rc;
} }), Lp = Et(Da), Mb = Pe({}, Da, { dataTransfer: 0 }), Fb = Et(Mb), Ab = Pe({}, bi, { relatedTarget: 0 }), Pc = Et(Ab), Ob = Pe({}, Zo, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), Lb = Et(Ob), zb = Pe({}, Zo, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), $b = Et(zb), Vb = Pe({}, Zo, { data: 0 }), zp = Et(Vb), Bb = {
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
}, Wb = {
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
}, Hb = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function Ub(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = Hb[e]) ? !!t[e] : !1;
}
function Of() {
  return Ub;
}
var Gb = Pe({}, bi, { key: function(e) {
  if (e.key) {
    var t = Bb[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = jl(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? Wb[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: Of, charCode: function(e) {
  return e.type === "keypress" ? jl(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? jl(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), Kb = Et(Gb), Xb = Pe({}, Da, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), $p = Et(Xb), Yb = Pe({}, bi, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: Of }), qb = Et(Yb), Qb = Pe({}, Zo, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Zb = Et(Qb), Jb = Pe({}, Da, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), e0 = Et(Jb), t0 = [9, 13, 27, 32], Lf = Nn && "CompositionEvent" in window, As = null;
Nn && "documentMode" in document && (As = document.documentMode);
var n0 = Nn && "TextEvent" in window && !As, Uv = Nn && (!Lf || As && 8 < As && 11 >= As), Vp = " ", Bp = !1;
function Gv(e, t) {
  switch (e) {
    case "keyup":
      return t0.indexOf(t.keyCode) !== -1;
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
function Kv(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var wo = !1;
function r0(e, t) {
  switch (e) {
    case "compositionend":
      return Kv(t);
    case "keypress":
      return t.which !== 32 ? null : (Bp = !0, Vp);
    case "textInput":
      return e = t.data, e === Vp && Bp ? null : e;
    default:
      return null;
  }
}
function o0(e, t) {
  if (wo) return e === "compositionend" || !Lf && Gv(e, t) ? (e = Hv(), Sl = Ff = er = null, wo = !1, e) : null;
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
      return Uv && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var s0 = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Wp(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!s0[e.type] : t === "textarea";
}
function Xv(e, t, n, r) {
  kv(r), t = Ql(t, "onChange"), 0 < t.length && (n = new Af("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var Os = null, ei = null;
function i0(e) {
  sx(e, 0);
}
function Ma(e) {
  var t = bo(e);
  if (xv(t)) return e;
}
function l0(e, t) {
  if (e === "change") return t;
}
var Yv = !1;
if (Nn) {
  var _c;
  if (Nn) {
    var Ic = "oninput" in document;
    if (!Ic) {
      var Hp = document.createElement("div");
      Hp.setAttribute("oninput", "return;"), Ic = typeof Hp.oninput == "function";
    }
    _c = Ic;
  } else _c = !1;
  Yv = _c && (!document.documentMode || 9 < document.documentMode);
}
function Up() {
  Os && (Os.detachEvent("onpropertychange", qv), ei = Os = null);
}
function qv(e) {
  if (e.propertyName === "value" && Ma(ei)) {
    var t = [];
    Xv(t, ei, e, _f(e)), Pv(i0, t);
  }
}
function a0(e, t, n) {
  e === "focusin" ? (Up(), Os = t, ei = n, Os.attachEvent("onpropertychange", qv)) : e === "focusout" && Up();
}
function c0(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ma(ei);
}
function u0(e, t) {
  if (e === "click") return Ma(t);
}
function d0(e, t) {
  if (e === "input" || e === "change") return Ma(t);
}
function f0(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var Zt = typeof Object.is == "function" ? Object.is : f0;
function ti(e, t) {
  if (Zt(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var o = n[r];
    if (!Du.call(t, o) || !Zt(e[o], t[o])) return !1;
  }
  return !0;
}
function Gp(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Kp(e, t) {
  var n = Gp(e);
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
    n = Gp(n);
  }
}
function Qv(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Qv(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Zv() {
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
function zf(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function h0(e) {
  var t = Zv(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Qv(n.ownerDocument.documentElement, n)) {
    if (r !== null && zf(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var o = n.textContent.length, i = Math.min(r.start, o);
        r = r.end === void 0 ? i : Math.min(r.end, o), !e.extend && i > r && (o = r, r = i, i = o), o = Kp(n, i);
        var l = Kp(
          n,
          r
        );
        o && l && (e.rangeCount !== 1 || e.anchorNode !== o.node || e.anchorOffset !== o.offset || e.focusNode !== l.node || e.focusOffset !== l.offset) && (t = t.createRange(), t.setStart(o.node, o.offset), e.removeAllRanges(), i > r ? (e.addRange(t), e.extend(l.node, l.offset)) : (t.setEnd(l.node, l.offset), e.addRange(t)));
      }
    }
    for (t = [], e = n; e = e.parentNode; ) e.nodeType === 1 && t.push({ element: e, left: e.scrollLeft, top: e.scrollTop });
    for (typeof n.focus == "function" && n.focus(), n = 0; n < t.length; n++) e = t[n], e.element.scrollLeft = e.left, e.element.scrollTop = e.top;
  }
}
var p0 = Nn && "documentMode" in document && 11 >= document.documentMode, So = null, Zu = null, Ls = null, Ju = !1;
function Xp(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  Ju || So == null || So !== Hl(r) || (r = So, "selectionStart" in r && zf(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Ls && ti(Ls, r) || (Ls = r, r = Ql(Zu, "onSelect"), 0 < r.length && (t = new Af("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = So)));
}
function Ui(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var jo = { animationend: Ui("Animation", "AnimationEnd"), animationiteration: Ui("Animation", "AnimationIteration"), animationstart: Ui("Animation", "AnimationStart"), transitionend: Ui("Transition", "TransitionEnd") }, Tc = {}, Jv = {};
Nn && (Jv = document.createElement("div").style, "AnimationEvent" in window || (delete jo.animationend.animation, delete jo.animationiteration.animation, delete jo.animationstart.animation), "TransitionEvent" in window || delete jo.transitionend.transition);
function Fa(e) {
  if (Tc[e]) return Tc[e];
  if (!jo[e]) return e;
  var t = jo[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Jv) return Tc[e] = t[n];
  return e;
}
var ex = Fa("animationend"), tx = Fa("animationiteration"), nx = Fa("animationstart"), rx = Fa("transitionend"), ox = /* @__PURE__ */ new Map(), Yp = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function wr(e, t) {
  ox.set(e, t), qr(t, [e]);
}
for (var Dc = 0; Dc < Yp.length; Dc++) {
  var Mc = Yp[Dc], m0 = Mc.toLowerCase(), g0 = Mc[0].toUpperCase() + Mc.slice(1);
  wr(m0, "on" + g0);
}
wr(ex, "onAnimationEnd");
wr(tx, "onAnimationIteration");
wr(nx, "onAnimationStart");
wr("dblclick", "onDoubleClick");
wr("focusin", "onFocus");
wr("focusout", "onBlur");
wr(rx, "onTransitionEnd");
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
var Ds = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), v0 = new Set("cancel close invalid load scroll toggle".split(" ").concat(Ds));
function qp(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, mb(r, t, void 0, e), e.currentTarget = null;
}
function sx(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var i = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var a = r[l], c = a.instance, u = a.currentTarget;
        if (a = a.listener, c !== i && o.isPropagationStopped()) break e;
        qp(o, a, u), i = c;
      }
      else for (l = 0; l < r.length; l++) {
        if (a = r[l], c = a.instance, u = a.currentTarget, a = a.listener, c !== i && o.isPropagationStopped()) break e;
        qp(o, a, u), i = c;
      }
    }
  }
  if (Gl) throw e = Xu, Gl = !1, Xu = null, e;
}
function be(e, t) {
  var n = t[od];
  n === void 0 && (n = t[od] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (ix(t, e, 2, !1), n.add(r));
}
function Fc(e, t, n) {
  var r = 0;
  t && (r |= 4), ix(n, e, r, t);
}
var Gi = "_reactListening" + Math.random().toString(36).slice(2);
function ni(e) {
  if (!e[Gi]) {
    e[Gi] = !0, hv.forEach(function(n) {
      n !== "selectionchange" && (v0.has(n) || Fc(n, !1, e), Fc(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[Gi] || (t[Gi] = !0, Fc("selectionchange", !1, t));
  }
}
function ix(e, t, n, r) {
  switch (Wv(t)) {
    case 1:
      var o = Ib;
      break;
    case 4:
      o = Tb;
      break;
    default:
      o = Mf;
  }
  n = o.bind(null, t, n, e), o = void 0, !Ku || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
}
function Ac(e, t, n, r, o) {
  var i = r;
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
          r = i = l;
          continue e;
        }
        a = a.parentNode;
      }
    }
    r = r.return;
  }
  Pv(function() {
    var u = i, h = _f(n), f = [];
    e: {
      var m = ox.get(e);
      if (m !== void 0) {
        var d = Af, v = e;
        switch (e) {
          case "keypress":
            if (jl(n) === 0) break e;
          case "keydown":
          case "keyup":
            d = Kb;
            break;
          case "focusin":
            v = "focus", d = Pc;
            break;
          case "focusout":
            v = "blur", d = Pc;
            break;
          case "beforeblur":
          case "afterblur":
            d = Pc;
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
            d = Lp;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            d = Fb;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            d = qb;
            break;
          case ex:
          case tx:
          case nx:
            d = Lb;
            break;
          case rx:
            d = Zb;
            break;
          case "scroll":
            d = Db;
            break;
          case "wheel":
            d = e0;
            break;
          case "copy":
          case "cut":
          case "paste":
            d = $b;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            d = $p;
        }
        var y = (t & 4) !== 0, j = !y && e === "scroll", x = y ? m !== null ? m + "Capture" : null : m;
        y = [];
        for (var g = u, w; g !== null; ) {
          w = g;
          var b = w.stateNode;
          if (w.tag === 5 && b !== null && (w = b, x !== null && (b = qs(g, x), b != null && y.push(ri(g, b, w)))), j) break;
          g = g.return;
        }
        0 < y.length && (m = new d(m, v, null, n, h), f.push({ event: m, listeners: y }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (m = e === "mouseover" || e === "pointerover", d = e === "mouseout" || e === "pointerout", m && n !== Uu && (v = n.relatedTarget || n.fromElement) && (Dr(v) || v[Rn])) break e;
        if ((d || m) && (m = h.window === h ? h : (m = h.ownerDocument) ? m.defaultView || m.parentWindow : window, d ? (v = n.relatedTarget || n.toElement, d = u, v = v ? Dr(v) : null, v !== null && (j = Qr(v), v !== j || v.tag !== 5 && v.tag !== 6) && (v = null)) : (d = null, v = u), d !== v)) {
          if (y = Lp, b = "onMouseLeave", x = "onMouseEnter", g = "mouse", (e === "pointerout" || e === "pointerover") && (y = $p, b = "onPointerLeave", x = "onPointerEnter", g = "pointer"), j = d == null ? m : bo(d), w = v == null ? m : bo(v), m = new y(b, g + "leave", d, n, h), m.target = j, m.relatedTarget = w, b = null, Dr(h) === u && (y = new y(x, g + "enter", v, n, h), y.target = w, y.relatedTarget = j, b = y), j = b, d && v) t: {
            for (y = d, x = v, g = 0, w = y; w; w = lo(w)) g++;
            for (w = 0, b = x; b; b = lo(b)) w++;
            for (; 0 < g - w; ) y = lo(y), g--;
            for (; 0 < w - g; ) x = lo(x), w--;
            for (; g--; ) {
              if (y === x || x !== null && y === x.alternate) break t;
              y = lo(y), x = lo(x);
            }
            y = null;
          }
          else y = null;
          d !== null && Qp(f, m, d, y, !1), v !== null && j !== null && Qp(f, j, v, y, !0);
        }
      }
      e: {
        if (m = u ? bo(u) : window, d = m.nodeName && m.nodeName.toLowerCase(), d === "select" || d === "input" && m.type === "file") var C = l0;
        else if (Wp(m)) if (Yv) C = d0;
        else {
          C = c0;
          var E = a0;
        }
        else (d = m.nodeName) && d.toLowerCase() === "input" && (m.type === "checkbox" || m.type === "radio") && (C = u0);
        if (C && (C = C(e, u))) {
          Xv(f, C, n, h);
          break e;
        }
        E && E(e, m, u), e === "focusout" && (E = m._wrapperState) && E.controlled && m.type === "number" && $u(m, "number", m.value);
      }
      switch (E = u ? bo(u) : window, e) {
        case "focusin":
          (Wp(E) || E.contentEditable === "true") && (So = E, Zu = u, Ls = null);
          break;
        case "focusout":
          Ls = Zu = So = null;
          break;
        case "mousedown":
          Ju = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Ju = !1, Xp(f, n, h);
          break;
        case "selectionchange":
          if (p0) break;
        case "keydown":
        case "keyup":
          Xp(f, n, h);
      }
      var k;
      if (Lf) e: {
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
      else wo ? Gv(e, n) && (S = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (S = "onCompositionStart");
      S && (Uv && n.locale !== "ko" && (wo || S !== "onCompositionStart" ? S === "onCompositionEnd" && wo && (k = Hv()) : (er = h, Ff = "value" in er ? er.value : er.textContent, wo = !0)), E = Ql(u, S), 0 < E.length && (S = new zp(S, e, null, n, h), f.push({ event: S, listeners: E }), k ? S.data = k : (k = Kv(n), k !== null && (S.data = k)))), (k = n0 ? r0(e, n) : o0(e, n)) && (u = Ql(u, "onBeforeInput"), 0 < u.length && (h = new zp("onBeforeInput", "beforeinput", null, n, h), f.push({ event: h, listeners: u }), h.data = k));
    }
    sx(f, t);
  });
}
function ri(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function Ql(e, t) {
  for (var n = t + "Capture", r = []; e !== null; ) {
    var o = e, i = o.stateNode;
    o.tag === 5 && i !== null && (o = i, i = qs(e, n), i != null && r.unshift(ri(e, i, o)), i = qs(e, t), i != null && r.push(ri(e, i, o))), e = e.return;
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
function Qp(e, t, n, r, o) {
  for (var i = t._reactName, l = []; n !== null && n !== r; ) {
    var a = n, c = a.alternate, u = a.stateNode;
    if (c !== null && c === r) break;
    a.tag === 5 && u !== null && (a = u, o ? (c = qs(n, i), c != null && l.unshift(ri(n, c, a))) : o || (c = qs(n, i), c != null && l.push(ri(n, c, a)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var x0 = /\r\n?/g, y0 = /\u0000|\uFFFD/g;
function Zp(e) {
  return (typeof e == "string" ? e : "" + e).replace(x0, `
`).replace(y0, "");
}
function Ki(e, t, n) {
  if (t = Zp(t), Zp(e) !== t && n) throw Error(W(425));
}
function Zl() {
}
var ed = null, td = null;
function nd(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var rd = typeof setTimeout == "function" ? setTimeout : void 0, w0 = typeof clearTimeout == "function" ? clearTimeout : void 0, Jp = typeof Promise == "function" ? Promise : void 0, S0 = typeof queueMicrotask == "function" ? queueMicrotask : typeof Jp < "u" ? function(e) {
  return Jp.resolve(null).then(e).catch(j0);
} : rd;
function j0(e) {
  setTimeout(function() {
    throw e;
  });
}
function Oc(e, t) {
  var n = t, r = 0;
  do {
    var o = n.nextSibling;
    if (e.removeChild(n), o && o.nodeType === 8) if (n = o.data, n === "/$") {
      if (r === 0) {
        e.removeChild(o), Js(t);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = o;
  } while (n);
  Js(t);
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
function em(e) {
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
var Jo = Math.random().toString(36).slice(2), an = "__reactFiber$" + Jo, oi = "__reactProps$" + Jo, Rn = "__reactContainer$" + Jo, od = "__reactEvents$" + Jo, b0 = "__reactListeners$" + Jo, C0 = "__reactHandles$" + Jo;
function Dr(e) {
  var t = e[an];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[Rn] || n[an]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = em(e); e !== null; ) {
        if (n = e[an]) return n;
        e = em(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function Ci(e) {
  return e = e[an] || e[Rn], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function bo(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(W(33));
}
function Aa(e) {
  return e[oi] || null;
}
var sd = [], Co = -1;
function Sr(e) {
  return { current: e };
}
function Ce(e) {
  0 > Co || (e.current = sd[Co], sd[Co] = null, Co--);
}
function we(e, t) {
  Co++, sd[Co] = e.current, e.current = t;
}
var mr = {}, tt = Sr(mr), dt = Sr(!1), zr = mr;
function $o(e, t) {
  var n = e.type.contextTypes;
  if (!n) return mr;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var o = {}, i;
  for (i in n) o[i] = t[i];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = o), o;
}
function ft(e) {
  return e = e.childContextTypes, e != null;
}
function Jl() {
  Ce(dt), Ce(tt);
}
function tm(e, t, n) {
  if (tt.current !== mr) throw Error(W(168));
  we(tt, t), we(dt, n);
}
function lx(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(W(108, ab(e) || "Unknown", o));
  return Pe({}, n, r);
}
function ea(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || mr, zr = tt.current, we(tt, e), we(dt, dt.current), !0;
}
function nm(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(W(169));
  n ? (e = lx(e, t, zr), r.__reactInternalMemoizedMergedChildContext = e, Ce(dt), Ce(tt), we(tt, e)) : Ce(dt), we(dt, n);
}
var bn = null, Oa = !1, Lc = !1;
function ax(e) {
  bn === null ? bn = [e] : bn.push(e);
}
function k0(e) {
  Oa = !0, ax(e);
}
function jr() {
  if (!Lc && bn !== null) {
    Lc = !0;
    var e = 0, t = he;
    try {
      var n = bn;
      for (he = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      bn = null, Oa = !1;
    } catch (o) {
      throw bn !== null && (bn = bn.slice(e + 1)), Dv(If, jr), o;
    } finally {
      he = t, Lc = !1;
    }
  }
  return null;
}
var ko = [], Eo = 0, ta = null, na = 0, _t = [], It = 0, $r = null, Cn = 1, kn = "";
function Pr(e, t) {
  ko[Eo++] = na, ko[Eo++] = ta, ta = e, na = t;
}
function cx(e, t, n) {
  _t[It++] = Cn, _t[It++] = kn, _t[It++] = $r, $r = e;
  var r = Cn;
  e = kn;
  var o = 32 - Yt(r) - 1;
  r &= ~(1 << o), n += 1;
  var i = 32 - Yt(t) + o;
  if (30 < i) {
    var l = o - o % 5;
    i = (r & (1 << l) - 1).toString(32), r >>= l, o -= l, Cn = 1 << 32 - Yt(t) + o | n << o | r, kn = i + e;
  } else Cn = 1 << i | n << o | r, kn = e;
}
function $f(e) {
  e.return !== null && (Pr(e, 1), cx(e, 1, 0));
}
function Vf(e) {
  for (; e === ta; ) ta = ko[--Eo], ko[Eo] = null, na = ko[--Eo], ko[Eo] = null;
  for (; e === $r; ) $r = _t[--It], _t[It] = null, kn = _t[--It], _t[It] = null, Cn = _t[--It], _t[It] = null;
}
var jt = null, St = null, Ee = !1, Kt = null;
function ux(e, t) {
  var n = Dt(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function rm(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, jt = e, St = ir(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, jt = e, St = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = $r !== null ? { id: Cn, overflow: kn } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = Dt(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, jt = e, St = null, !0) : !1;
    default:
      return !1;
  }
}
function id(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function ld(e) {
  if (Ee) {
    var t = St;
    if (t) {
      var n = t;
      if (!rm(e, t)) {
        if (id(e)) throw Error(W(418));
        t = ir(n.nextSibling);
        var r = jt;
        t && rm(e, t) ? ux(r, n) : (e.flags = e.flags & -4097 | 2, Ee = !1, jt = e);
      }
    } else {
      if (id(e)) throw Error(W(418));
      e.flags = e.flags & -4097 | 2, Ee = !1, jt = e;
    }
  }
}
function om(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  jt = e;
}
function Xi(e) {
  if (e !== jt) return !1;
  if (!Ee) return om(e), Ee = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !nd(e.type, e.memoizedProps)), t && (t = St)) {
    if (id(e)) throw dx(), Error(W(418));
    for (; t; ) ux(e, t), t = ir(t.nextSibling);
  }
  if (om(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(W(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              St = ir(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      St = null;
    }
  } else St = jt ? ir(e.stateNode.nextSibling) : null;
  return !0;
}
function dx() {
  for (var e = St; e; ) e = ir(e.nextSibling);
}
function Vo() {
  St = jt = null, Ee = !1;
}
function Bf(e) {
  Kt === null ? Kt = [e] : Kt.push(e);
}
var E0 = Fn.ReactCurrentBatchConfig;
function ms(e, t, n) {
  if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(W(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(W(147, e));
      var o = r, i = "" + e;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === i ? t.ref : (t = function(l) {
        var a = o.refs;
        l === null ? delete a[i] : a[i] = l;
      }, t._stringRef = i, t);
    }
    if (typeof e != "string") throw Error(W(284));
    if (!n._owner) throw Error(W(290, e));
  }
  return e;
}
function Yi(e, t) {
  throw e = Object.prototype.toString.call(t), Error(W(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
}
function sm(e) {
  var t = e._init;
  return t(e._payload);
}
function fx(e) {
  function t(x, g) {
    if (e) {
      var w = x.deletions;
      w === null ? (x.deletions = [g], x.flags |= 16) : w.push(g);
    }
  }
  function n(x, g) {
    if (!e) return null;
    for (; g !== null; ) t(x, g), g = g.sibling;
    return null;
  }
  function r(x, g) {
    for (x = /* @__PURE__ */ new Map(); g !== null; ) g.key !== null ? x.set(g.key, g) : x.set(g.index, g), g = g.sibling;
    return x;
  }
  function o(x, g) {
    return x = ur(x, g), x.index = 0, x.sibling = null, x;
  }
  function i(x, g, w) {
    return x.index = w, e ? (w = x.alternate, w !== null ? (w = w.index, w < g ? (x.flags |= 2, g) : w) : (x.flags |= 2, g)) : (x.flags |= 1048576, g);
  }
  function l(x) {
    return e && x.alternate === null && (x.flags |= 2), x;
  }
  function a(x, g, w, b) {
    return g === null || g.tag !== 6 ? (g = Uc(w, x.mode, b), g.return = x, g) : (g = o(g, w), g.return = x, g);
  }
  function c(x, g, w, b) {
    var C = w.type;
    return C === yo ? h(x, g, w.props.children, b, w.key) : g !== null && (g.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Kn && sm(C) === g.type) ? (b = o(g, w.props), b.ref = ms(x, g, w), b.return = x, b) : (b = Pl(w.type, w.key, w.props, null, x.mode, b), b.ref = ms(x, g, w), b.return = x, b);
  }
  function u(x, g, w, b) {
    return g === null || g.tag !== 4 || g.stateNode.containerInfo !== w.containerInfo || g.stateNode.implementation !== w.implementation ? (g = Gc(w, x.mode, b), g.return = x, g) : (g = o(g, w.children || []), g.return = x, g);
  }
  function h(x, g, w, b, C) {
    return g === null || g.tag !== 7 ? (g = Lr(w, x.mode, b, C), g.return = x, g) : (g = o(g, w), g.return = x, g);
  }
  function f(x, g, w) {
    if (typeof g == "string" && g !== "" || typeof g == "number") return g = Uc("" + g, x.mode, w), g.return = x, g;
    if (typeof g == "object" && g !== null) {
      switch (g.$$typeof) {
        case Li:
          return w = Pl(g.type, g.key, g.props, null, x.mode, w), w.ref = ms(x, null, g), w.return = x, w;
        case xo:
          return g = Gc(g, x.mode, w), g.return = x, g;
        case Kn:
          var b = g._init;
          return f(x, b(g._payload), w);
      }
      if (Is(g) || us(g)) return g = Lr(g, x.mode, w, null), g.return = x, g;
      Yi(x, g);
    }
    return null;
  }
  function m(x, g, w, b) {
    var C = g !== null ? g.key : null;
    if (typeof w == "string" && w !== "" || typeof w == "number") return C !== null ? null : a(x, g, "" + w, b);
    if (typeof w == "object" && w !== null) {
      switch (w.$$typeof) {
        case Li:
          return w.key === C ? c(x, g, w, b) : null;
        case xo:
          return w.key === C ? u(x, g, w, b) : null;
        case Kn:
          return C = w._init, m(
            x,
            g,
            C(w._payload),
            b
          );
      }
      if (Is(w) || us(w)) return C !== null ? null : h(x, g, w, b, null);
      Yi(x, w);
    }
    return null;
  }
  function d(x, g, w, b, C) {
    if (typeof b == "string" && b !== "" || typeof b == "number") return x = x.get(w) || null, a(g, x, "" + b, C);
    if (typeof b == "object" && b !== null) {
      switch (b.$$typeof) {
        case Li:
          return x = x.get(b.key === null ? w : b.key) || null, c(g, x, b, C);
        case xo:
          return x = x.get(b.key === null ? w : b.key) || null, u(g, x, b, C);
        case Kn:
          var E = b._init;
          return d(x, g, w, E(b._payload), C);
      }
      if (Is(b) || us(b)) return x = x.get(w) || null, h(g, x, b, C, null);
      Yi(g, b);
    }
    return null;
  }
  function v(x, g, w, b) {
    for (var C = null, E = null, k = g, S = g = 0, M = null; k !== null && S < w.length; S++) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var R = m(x, k, w[S], b);
      if (R === null) {
        k === null && (k = M);
        break;
      }
      e && k && R.alternate === null && t(x, k), g = i(R, g, S), E === null ? C = R : E.sibling = R, E = R, k = M;
    }
    if (S === w.length) return n(x, k), Ee && Pr(x, S), C;
    if (k === null) {
      for (; S < w.length; S++) k = f(x, w[S], b), k !== null && (g = i(k, g, S), E === null ? C = k : E.sibling = k, E = k);
      return Ee && Pr(x, S), C;
    }
    for (k = r(x, k); S < w.length; S++) M = d(k, x, S, w[S], b), M !== null && (e && M.alternate !== null && k.delete(M.key === null ? S : M.key), g = i(M, g, S), E === null ? C = M : E.sibling = M, E = M);
    return e && k.forEach(function(D) {
      return t(x, D);
    }), Ee && Pr(x, S), C;
  }
  function y(x, g, w, b) {
    var C = us(w);
    if (typeof C != "function") throw Error(W(150));
    if (w = C.call(w), w == null) throw Error(W(151));
    for (var E = C = null, k = g, S = g = 0, M = null, R = w.next(); k !== null && !R.done; S++, R = w.next()) {
      k.index > S ? (M = k, k = null) : M = k.sibling;
      var D = m(x, k, R.value, b);
      if (D === null) {
        k === null && (k = M);
        break;
      }
      e && k && D.alternate === null && t(x, k), g = i(D, g, S), E === null ? C = D : E.sibling = D, E = D, k = M;
    }
    if (R.done) return n(
      x,
      k
    ), Ee && Pr(x, S), C;
    if (k === null) {
      for (; !R.done; S++, R = w.next()) R = f(x, R.value, b), R !== null && (g = i(R, g, S), E === null ? C = R : E.sibling = R, E = R);
      return Ee && Pr(x, S), C;
    }
    for (k = r(x, k); !R.done; S++, R = w.next()) R = d(k, x, S, R.value, b), R !== null && (e && R.alternate !== null && k.delete(R.key === null ? S : R.key), g = i(R, g, S), E === null ? C = R : E.sibling = R, E = R);
    return e && k.forEach(function(z) {
      return t(x, z);
    }), Ee && Pr(x, S), C;
  }
  function j(x, g, w, b) {
    if (typeof w == "object" && w !== null && w.type === yo && w.key === null && (w = w.props.children), typeof w == "object" && w !== null) {
      switch (w.$$typeof) {
        case Li:
          e: {
            for (var C = w.key, E = g; E !== null; ) {
              if (E.key === C) {
                if (C = w.type, C === yo) {
                  if (E.tag === 7) {
                    n(x, E.sibling), g = o(E, w.props.children), g.return = x, x = g;
                    break e;
                  }
                } else if (E.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Kn && sm(C) === E.type) {
                  n(x, E.sibling), g = o(E, w.props), g.ref = ms(x, E, w), g.return = x, x = g;
                  break e;
                }
                n(x, E);
                break;
              } else t(x, E);
              E = E.sibling;
            }
            w.type === yo ? (g = Lr(w.props.children, x.mode, b, w.key), g.return = x, x = g) : (b = Pl(w.type, w.key, w.props, null, x.mode, b), b.ref = ms(x, g, w), b.return = x, x = b);
          }
          return l(x);
        case xo:
          e: {
            for (E = w.key; g !== null; ) {
              if (g.key === E) if (g.tag === 4 && g.stateNode.containerInfo === w.containerInfo && g.stateNode.implementation === w.implementation) {
                n(x, g.sibling), g = o(g, w.children || []), g.return = x, x = g;
                break e;
              } else {
                n(x, g);
                break;
              }
              else t(x, g);
              g = g.sibling;
            }
            g = Gc(w, x.mode, b), g.return = x, x = g;
          }
          return l(x);
        case Kn:
          return E = w._init, j(x, g, E(w._payload), b);
      }
      if (Is(w)) return v(x, g, w, b);
      if (us(w)) return y(x, g, w, b);
      Yi(x, w);
    }
    return typeof w == "string" && w !== "" || typeof w == "number" ? (w = "" + w, g !== null && g.tag === 6 ? (n(x, g.sibling), g = o(g, w), g.return = x, x = g) : (n(x, g), g = Uc(w, x.mode, b), g.return = x, x = g), l(x)) : n(x, g);
  }
  return j;
}
var Bo = fx(!0), hx = fx(!1), ra = Sr(null), oa = null, No = null, Wf = null;
function Hf() {
  Wf = No = oa = null;
}
function Uf(e) {
  var t = ra.current;
  Ce(ra), e._currentValue = t;
}
function ad(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function Mo(e, t) {
  oa = e, Wf = No = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (ut = !0), e.firstContext = null);
}
function At(e) {
  var t = e._currentValue;
  if (Wf !== e) if (e = { context: e, memoizedValue: t, next: null }, No === null) {
    if (oa === null) throw Error(W(308));
    No = e, oa.dependencies = { lanes: 0, firstContext: e };
  } else No = No.next = e;
  return t;
}
var Mr = null;
function Gf(e) {
  Mr === null ? Mr = [e] : Mr.push(e);
}
function px(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Gf(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Pn(e, r);
}
function Pn(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Xn = !1;
function Kf(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function mx(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function En(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function lr(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ue & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Pn(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Gf(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Pn(e, n);
}
function bl(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Tf(e, n);
  }
}
function im(e, t) {
  var n = e.updateQueue, r = e.alternate;
  if (r !== null && (r = r.updateQueue, n === r)) {
    var o = null, i = null;
    if (n = n.firstBaseUpdate, n !== null) {
      do {
        var l = { eventTime: n.eventTime, lane: n.lane, tag: n.tag, payload: n.payload, callback: n.callback, next: null };
        i === null ? o = i = l : i = i.next = l, n = n.next;
      } while (n !== null);
      i === null ? o = i = t : i = i.next = t;
    } else o = i = t;
    n = { baseState: r.baseState, firstBaseUpdate: o, lastBaseUpdate: i, shared: r.shared, effects: r.effects }, e.updateQueue = n;
    return;
  }
  e = n.lastBaseUpdate, e === null ? n.firstBaseUpdate = t : e.next = t, n.lastBaseUpdate = t;
}
function sa(e, t, n, r) {
  var o = e.updateQueue;
  Xn = !1;
  var i = o.firstBaseUpdate, l = o.lastBaseUpdate, a = o.shared.pending;
  if (a !== null) {
    o.shared.pending = null;
    var c = a, u = c.next;
    c.next = null, l === null ? i = u : l.next = u, l = c;
    var h = e.alternate;
    h !== null && (h = h.updateQueue, a = h.lastBaseUpdate, a !== l && (a === null ? h.firstBaseUpdate = u : a.next = u, h.lastBaseUpdate = c));
  }
  if (i !== null) {
    var f = o.baseState;
    l = 0, h = u = c = null, a = i;
    do {
      var m = a.lane, d = a.eventTime;
      if ((r & m) === m) {
        h !== null && (h = h.next = {
          eventTime: d,
          lane: 0,
          tag: a.tag,
          payload: a.payload,
          callback: a.callback,
          next: null
        });
        e: {
          var v = e, y = a;
          switch (m = t, d = n, y.tag) {
            case 1:
              if (v = y.payload, typeof v == "function") {
                f = v.call(d, f, m);
                break e;
              }
              f = v;
              break e;
            case 3:
              v.flags = v.flags & -65537 | 128;
            case 0:
              if (v = y.payload, m = typeof v == "function" ? v.call(d, f, m) : v, m == null) break e;
              f = Pe({}, f, m);
              break e;
            case 2:
              Xn = !0;
          }
        }
        a.callback !== null && a.lane !== 0 && (e.flags |= 64, m = o.effects, m === null ? o.effects = [a] : m.push(a));
      } else d = { eventTime: d, lane: m, tag: a.tag, payload: a.payload, callback: a.callback, next: null }, h === null ? (u = h = d, c = f) : h = h.next = d, l |= m;
      if (a = a.next, a === null) {
        if (a = o.shared.pending, a === null) break;
        m = a, a = m.next, m.next = null, o.lastBaseUpdate = m, o.shared.pending = null;
      }
    } while (!0);
    if (h === null && (c = f), o.baseState = c, o.firstBaseUpdate = u, o.lastBaseUpdate = h, t = o.shared.interleaved, t !== null) {
      o = t;
      do
        l |= o.lane, o = o.next;
      while (o !== t);
    } else i === null && (o.shared.lanes = 0);
    Br |= l, e.lanes = l, e.memoizedState = f;
  }
}
function lm(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], o = r.callback;
    if (o !== null) {
      if (r.callback = null, r = n, typeof o != "function") throw Error(W(191, o));
      o.call(r);
    }
  }
}
var ki = {}, fn = Sr(ki), si = Sr(ki), ii = Sr(ki);
function Fr(e) {
  if (e === ki) throw Error(W(174));
  return e;
}
function Xf(e, t) {
  switch (we(ii, t), we(si, e), we(fn, ki), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : Bu(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = Bu(t, e);
  }
  Ce(fn), we(fn, t);
}
function Wo() {
  Ce(fn), Ce(si), Ce(ii);
}
function gx(e) {
  Fr(ii.current);
  var t = Fr(fn.current), n = Bu(t, e.type);
  t !== n && (we(si, e), we(fn, n));
}
function Yf(e) {
  si.current === e && (Ce(fn), Ce(si));
}
var Ne = Sr(0);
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
var zc = [];
function qf() {
  for (var e = 0; e < zc.length; e++) zc[e]._workInProgressVersionPrimary = null;
  zc.length = 0;
}
var Cl = Fn.ReactCurrentDispatcher, $c = Fn.ReactCurrentBatchConfig, Vr = 0, Re = null, Me = null, $e = null, la = !1, zs = !1, li = 0, N0 = 0;
function qe() {
  throw Error(W(321));
}
function Qf(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!Zt(e[n], t[n])) return !1;
  return !0;
}
function Zf(e, t, n, r, o, i) {
  if (Vr = i, Re = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, Cl.current = e === null || e.memoizedState === null ? I0 : T0, e = n(r, o), zs) {
    i = 0;
    do {
      if (zs = !1, li = 0, 25 <= i) throw Error(W(301));
      i += 1, $e = Me = null, t.updateQueue = null, Cl.current = D0, e = n(r, o);
    } while (zs);
  }
  if (Cl.current = aa, t = Me !== null && Me.next !== null, Vr = 0, $e = Me = Re = null, la = !1, t) throw Error(W(300));
  return e;
}
function Jf() {
  var e = li !== 0;
  return li = 0, e;
}
function ln() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return $e === null ? Re.memoizedState = $e = e : $e = $e.next = e, $e;
}
function Ot() {
  if (Me === null) {
    var e = Re.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = Me.next;
  var t = $e === null ? Re.memoizedState : $e.next;
  if (t !== null) $e = t, Me = e;
  else {
    if (e === null) throw Error(W(310));
    Me = e, e = { memoizedState: Me.memoizedState, baseState: Me.baseState, baseQueue: Me.baseQueue, queue: Me.queue, next: null }, $e === null ? Re.memoizedState = $e = e : $e = $e.next = e;
  }
  return $e;
}
function ai(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function Vc(e) {
  var t = Ot(), n = t.queue;
  if (n === null) throw Error(W(311));
  n.lastRenderedReducer = e;
  var r = Me, o = r.baseQueue, i = n.pending;
  if (i !== null) {
    if (o !== null) {
      var l = o.next;
      o.next = i.next, i.next = l;
    }
    r.baseQueue = o = i, n.pending = null;
  }
  if (o !== null) {
    i = o.next, r = r.baseState;
    var a = l = null, c = null, u = i;
    do {
      var h = u.lane;
      if ((Vr & h) === h) c !== null && (c = c.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : e(r, u.action);
      else {
        var f = {
          lane: h,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        c === null ? (a = c = f, l = r) : c = c.next = f, Re.lanes |= h, Br |= h;
      }
      u = u.next;
    } while (u !== null && u !== i);
    c === null ? l = r : c.next = a, Zt(r, t.memoizedState) || (ut = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = c, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    o = e;
    do
      i = o.lane, Re.lanes |= i, Br |= i, o = o.next;
    while (o !== e);
  } else o === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function Bc(e) {
  var t = Ot(), n = t.queue;
  if (n === null) throw Error(W(311));
  n.lastRenderedReducer = e;
  var r = n.dispatch, o = n.pending, i = t.memoizedState;
  if (o !== null) {
    n.pending = null;
    var l = o = o.next;
    do
      i = e(i, l.action), l = l.next;
    while (l !== o);
    Zt(i, t.memoizedState) || (ut = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), n.lastRenderedState = i;
  }
  return [i, r];
}
function vx() {
}
function xx(e, t) {
  var n = Re, r = Ot(), o = t(), i = !Zt(r.memoizedState, o);
  if (i && (r.memoizedState = o, ut = !0), r = r.queue, eh(Sx.bind(null, n, r, e), [e]), r.getSnapshot !== t || i || $e !== null && $e.memoizedState.tag & 1) {
    if (n.flags |= 2048, ci(9, wx.bind(null, n, r, o, t), void 0, null), We === null) throw Error(W(349));
    Vr & 30 || yx(n, t, o);
  }
  return o;
}
function yx(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function wx(e, t, n, r) {
  t.value = n, t.getSnapshot = r, jx(t) && bx(e);
}
function Sx(e, t, n) {
  return n(function() {
    jx(t) && bx(e);
  });
}
function jx(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !Zt(e, n);
  } catch {
    return !0;
  }
}
function bx(e) {
  var t = Pn(e, 1);
  t !== null && qt(t, e, 1, -1);
}
function am(e) {
  var t = ln();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: ai, lastRenderedState: e }, t.queue = e, e = e.dispatch = _0.bind(null, Re, e), [t.memoizedState, e];
}
function ci(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = Re.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Re.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function Cx() {
  return Ot().memoizedState;
}
function kl(e, t, n, r) {
  var o = ln();
  Re.flags |= e, o.memoizedState = ci(1 | t, n, void 0, r === void 0 ? null : r);
}
function La(e, t, n, r) {
  var o = Ot();
  r = r === void 0 ? null : r;
  var i = void 0;
  if (Me !== null) {
    var l = Me.memoizedState;
    if (i = l.destroy, r !== null && Qf(r, l.deps)) {
      o.memoizedState = ci(t, n, i, r);
      return;
    }
  }
  Re.flags |= e, o.memoizedState = ci(1 | t, n, i, r);
}
function cm(e, t) {
  return kl(8390656, 8, e, t);
}
function eh(e, t) {
  return La(2048, 8, e, t);
}
function kx(e, t) {
  return La(4, 2, e, t);
}
function Ex(e, t) {
  return La(4, 4, e, t);
}
function Nx(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function Rx(e, t, n) {
  return n = n != null ? n.concat([e]) : null, La(4, 4, Nx.bind(null, t, e), n);
}
function th() {
}
function Px(e, t) {
  var n = Ot();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Qf(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function _x(e, t) {
  var n = Ot();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Qf(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function Ix(e, t, n) {
  return Vr & 21 ? (Zt(n, t) || (n = Av(), Re.lanes |= n, Br |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, ut = !0), e.memoizedState = n);
}
function R0(e, t) {
  var n = he;
  he = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = $c.transition;
  $c.transition = {};
  try {
    e(!1), t();
  } finally {
    he = n, $c.transition = r;
  }
}
function Tx() {
  return Ot().memoizedState;
}
function P0(e, t, n) {
  var r = cr(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Dx(e)) Mx(t, n);
  else if (n = px(e, t, n, r), n !== null) {
    var o = ot();
    qt(n, e, r, o), Fx(n, t, r);
  }
}
function _0(e, t, n) {
  var r = cr(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Dx(e)) Mx(t, o);
  else {
    var i = e.alternate;
    if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null)) try {
      var l = t.lastRenderedState, a = i(l, n);
      if (o.hasEagerState = !0, o.eagerState = a, Zt(a, l)) {
        var c = t.interleaved;
        c === null ? (o.next = o, Gf(t)) : (o.next = c.next, c.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = px(e, t, o, r), n !== null && (o = ot(), qt(n, e, r, o), Fx(n, t, r));
  }
}
function Dx(e) {
  var t = e.alternate;
  return e === Re || t !== null && t === Re;
}
function Mx(e, t) {
  zs = la = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Fx(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, Tf(e, n);
  }
}
var aa = { readContext: At, useCallback: qe, useContext: qe, useEffect: qe, useImperativeHandle: qe, useInsertionEffect: qe, useLayoutEffect: qe, useMemo: qe, useReducer: qe, useRef: qe, useState: qe, useDebugValue: qe, useDeferredValue: qe, useTransition: qe, useMutableSource: qe, useSyncExternalStore: qe, useId: qe, unstable_isNewReconciler: !1 }, I0 = { readContext: At, useCallback: function(e, t) {
  return ln().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: At, useEffect: cm, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, kl(
    4194308,
    4,
    Nx.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return kl(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return kl(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = ln();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = ln();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = P0.bind(null, Re, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = ln();
  return e = { current: e }, t.memoizedState = e;
}, useState: am, useDebugValue: th, useDeferredValue: function(e) {
  return ln().memoizedState = e;
}, useTransition: function() {
  var e = am(!1), t = e[0];
  return e = R0.bind(null, e[1]), ln().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = Re, o = ln();
  if (Ee) {
    if (n === void 0) throw Error(W(407));
    n = n();
  } else {
    if (n = t(), We === null) throw Error(W(349));
    Vr & 30 || yx(r, t, n);
  }
  o.memoizedState = n;
  var i = { value: n, getSnapshot: t };
  return o.queue = i, cm(Sx.bind(
    null,
    r,
    i,
    e
  ), [e]), r.flags |= 2048, ci(9, wx.bind(null, r, i, n, t), void 0, null), n;
}, useId: function() {
  var e = ln(), t = We.identifierPrefix;
  if (Ee) {
    var n = kn, r = Cn;
    n = (r & ~(1 << 32 - Yt(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = li++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = N0++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, T0 = {
  readContext: At,
  useCallback: Px,
  useContext: At,
  useEffect: eh,
  useImperativeHandle: Rx,
  useInsertionEffect: kx,
  useLayoutEffect: Ex,
  useMemo: _x,
  useReducer: Vc,
  useRef: Cx,
  useState: function() {
    return Vc(ai);
  },
  useDebugValue: th,
  useDeferredValue: function(e) {
    var t = Ot();
    return Ix(t, Me.memoizedState, e);
  },
  useTransition: function() {
    var e = Vc(ai)[0], t = Ot().memoizedState;
    return [e, t];
  },
  useMutableSource: vx,
  useSyncExternalStore: xx,
  useId: Tx,
  unstable_isNewReconciler: !1
}, D0 = { readContext: At, useCallback: Px, useContext: At, useEffect: eh, useImperativeHandle: Rx, useInsertionEffect: kx, useLayoutEffect: Ex, useMemo: _x, useReducer: Bc, useRef: Cx, useState: function() {
  return Bc(ai);
}, useDebugValue: th, useDeferredValue: function(e) {
  var t = Ot();
  return Me === null ? t.memoizedState = e : Ix(t, Me.memoizedState, e);
}, useTransition: function() {
  var e = Bc(ai)[0], t = Ot().memoizedState;
  return [e, t];
}, useMutableSource: vx, useSyncExternalStore: xx, useId: Tx, unstable_isNewReconciler: !1 };
function Ht(e, t) {
  if (e && e.defaultProps) {
    t = Pe({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function cd(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : Pe({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var za = { isMounted: function(e) {
  return (e = e._reactInternals) ? Qr(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = ot(), o = cr(e), i = En(r, o);
  i.payload = t, n != null && (i.callback = n), t = lr(e, i, o), t !== null && (qt(t, e, o, r), bl(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = ot(), o = cr(e), i = En(r, o);
  i.tag = 1, i.payload = t, n != null && (i.callback = n), t = lr(e, i, o), t !== null && (qt(t, e, o, r), bl(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = ot(), r = cr(e), o = En(n, r);
  o.tag = 2, t != null && (o.callback = t), t = lr(e, o, r), t !== null && (qt(t, e, r, n), bl(t, e, r));
} };
function um(e, t, n, r, o, i, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, i, l) : t.prototype && t.prototype.isPureReactComponent ? !ti(n, r) || !ti(o, i) : !0;
}
function Ax(e, t, n) {
  var r = !1, o = mr, i = t.contextType;
  return typeof i == "object" && i !== null ? i = At(i) : (o = ft(t) ? zr : tt.current, r = t.contextTypes, i = (r = r != null) ? $o(e, o) : mr), t = new t(n, i), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = za, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = i), t;
}
function dm(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && za.enqueueReplaceState(t, t.state, null);
}
function ud(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Kf(e);
  var i = t.contextType;
  typeof i == "object" && i !== null ? o.context = At(i) : (i = ft(t) ? zr : tt.current, o.context = $o(e, i)), o.state = e.memoizedState, i = t.getDerivedStateFromProps, typeof i == "function" && (cd(e, t, i, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && za.enqueueReplaceState(o, o.state, null), sa(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Ho(e, t) {
  try {
    var n = "", r = t;
    do
      n += lb(r), r = r.return;
    while (r);
    var o = n;
  } catch (i) {
    o = `
Error generating stack: ` + i.message + `
` + i.stack;
  }
  return { value: e, source: t, stack: o, digest: null };
}
function Wc(e, t, n) {
  return { value: e, source: null, stack: n ?? null, digest: t ?? null };
}
function dd(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var M0 = typeof WeakMap == "function" ? WeakMap : Map;
function Ox(e, t, n) {
  n = En(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    ua || (ua = !0, Sd = r), dd(e, t);
  }, n;
}
function Lx(e, t, n) {
  n = En(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var o = t.value;
    n.payload = function() {
      return r(o);
    }, n.callback = function() {
      dd(e, t);
    };
  }
  var i = e.stateNode;
  return i !== null && typeof i.componentDidCatch == "function" && (n.callback = function() {
    dd(e, t), typeof r != "function" && (ar === null ? ar = /* @__PURE__ */ new Set([this]) : ar.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function fm(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new M0();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = X0.bind(null, e, t, n), t.then(e, e));
}
function hm(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function pm(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = En(-1, 1), t.tag = 2, lr(n, t, 1))), n.lanes |= 1), e);
}
var F0 = Fn.ReactCurrentOwner, ut = !1;
function rt(e, t, n, r) {
  t.child = e === null ? hx(t, null, n, r) : Bo(t, e.child, n, r);
}
function mm(e, t, n, r, o) {
  n = n.render;
  var i = t.ref;
  return Mo(t, o), r = Zf(e, t, n, r, i, o), n = Jf(), e !== null && !ut ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, _n(e, t, o)) : (Ee && n && $f(t), t.flags |= 1, rt(e, t, r, o), t.child);
}
function gm(e, t, n, r, o) {
  if (e === null) {
    var i = n.type;
    return typeof i == "function" && !ch(i) && i.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = i, zx(e, t, i, r, o)) : (e = Pl(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (i = e.child, !(e.lanes & o)) {
    var l = i.memoizedProps;
    if (n = n.compare, n = n !== null ? n : ti, n(l, r) && e.ref === t.ref) return _n(e, t, o);
  }
  return t.flags |= 1, e = ur(i, r), e.ref = t.ref, e.return = t, t.child = e;
}
function zx(e, t, n, r, o) {
  if (e !== null) {
    var i = e.memoizedProps;
    if (ti(i, r) && e.ref === t.ref) if (ut = !1, t.pendingProps = r = i, (e.lanes & o) !== 0) e.flags & 131072 && (ut = !0);
    else return t.lanes = e.lanes, _n(e, t, o);
  }
  return fd(e, t, n, r, o);
}
function $x(e, t, n) {
  var r = t.pendingProps, o = r.children, i = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, we(Po, yt), yt |= n;
  else {
    if (!(n & 1073741824)) return e = i !== null ? i.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, we(Po, yt), yt |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = i !== null ? i.baseLanes : n, we(Po, yt), yt |= r;
  }
  else i !== null ? (r = i.baseLanes | n, t.memoizedState = null) : r = n, we(Po, yt), yt |= r;
  return rt(e, t, o, n), t.child;
}
function Vx(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function fd(e, t, n, r, o) {
  var i = ft(n) ? zr : tt.current;
  return i = $o(t, i), Mo(t, o), n = Zf(e, t, n, r, i, o), r = Jf(), e !== null && !ut ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, _n(e, t, o)) : (Ee && r && $f(t), t.flags |= 1, rt(e, t, n, o), t.child);
}
function vm(e, t, n, r, o) {
  if (ft(n)) {
    var i = !0;
    ea(t);
  } else i = !1;
  if (Mo(t, o), t.stateNode === null) El(e, t), Ax(t, n, r), ud(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, a = t.memoizedProps;
    l.props = a;
    var c = l.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = At(u) : (u = ft(n) ? zr : tt.current, u = $o(t, u));
    var h = n.getDerivedStateFromProps, f = typeof h == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    f || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== r || c !== u) && dm(t, l, r, u), Xn = !1;
    var m = t.memoizedState;
    l.state = m, sa(t, r, l, o), c = t.memoizedState, a !== r || m !== c || dt.current || Xn ? (typeof h == "function" && (cd(t, n, h, r), c = t.memoizedState), (a = Xn || um(t, n, a, r, m, c, u)) ? (f || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = c), l.props = r, l.state = c, l.context = u, r = a) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, mx(e, t), a = t.memoizedProps, u = t.type === t.elementType ? a : Ht(t.type, a), l.props = u, f = t.pendingProps, m = l.context, c = n.contextType, typeof c == "object" && c !== null ? c = At(c) : (c = ft(n) ? zr : tt.current, c = $o(t, c));
    var d = n.getDerivedStateFromProps;
    (h = typeof d == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (a !== f || m !== c) && dm(t, l, r, c), Xn = !1, m = t.memoizedState, l.state = m, sa(t, r, l, o);
    var v = t.memoizedState;
    a !== f || m !== v || dt.current || Xn ? (typeof d == "function" && (cd(t, n, d, r), v = t.memoizedState), (u = Xn || um(t, n, u, r, m, v, c) || !1) ? (h || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, v, c), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, v, c)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = v), l.props = r, l.state = v, l.context = c, r = u) : (typeof l.componentDidUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && m === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return hd(e, t, n, r, i, o);
}
function hd(e, t, n, r, o, i) {
  Vx(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && nm(t, n, !1), _n(e, t, i);
  r = t.stateNode, F0.current = t;
  var a = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Bo(t, e.child, null, i), t.child = Bo(t, null, a, i)) : rt(e, t, a, i), t.memoizedState = r.state, o && nm(t, n, !0), t.child;
}
function Bx(e) {
  var t = e.stateNode;
  t.pendingContext ? tm(e, t.pendingContext, t.pendingContext !== t.context) : t.context && tm(e, t.context, !1), Xf(e, t.containerInfo);
}
function xm(e, t, n, r, o) {
  return Vo(), Bf(o), t.flags |= 256, rt(e, t, n, r), t.child;
}
var pd = { dehydrated: null, treeContext: null, retryLane: 0 };
function md(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function Wx(e, t, n) {
  var r = t.pendingProps, o = Ne.current, i = !1, l = (t.flags & 128) !== 0, a;
  if ((a = l) || (a = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), a ? (i = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), we(Ne, o & 1), e === null)
    return ld(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, i ? (r = t.mode, i = t.child, l = { mode: "hidden", children: l }, !(r & 1) && i !== null ? (i.childLanes = 0, i.pendingProps = l) : i = Ba(l, r, 0, null), e = Lr(e, r, n, null), i.return = t, e.return = t, i.sibling = e, t.child = i, t.child.memoizedState = md(n), t.memoizedState = pd, e) : nh(t, l));
  if (o = e.memoizedState, o !== null && (a = o.dehydrated, a !== null)) return A0(e, t, l, r, a, o, n);
  if (i) {
    i = r.fallback, l = t.mode, o = e.child, a = o.sibling;
    var c = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = c, t.deletions = null) : (r = ur(o, c), r.subtreeFlags = o.subtreeFlags & 14680064), a !== null ? i = ur(a, i) : (i = Lr(i, l, n, null), i.flags |= 2), i.return = t, r.return = t, r.sibling = i, t.child = r, r = i, i = t.child, l = e.child.memoizedState, l = l === null ? md(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, i.memoizedState = l, i.childLanes = e.childLanes & ~n, t.memoizedState = pd, r;
  }
  return i = e.child, e = i.sibling, r = ur(i, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function nh(e, t) {
  return t = Ba({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function qi(e, t, n, r) {
  return r !== null && Bf(r), Bo(t, e.child, null, n), e = nh(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function A0(e, t, n, r, o, i, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = Wc(Error(W(422))), qi(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (i = r.fallback, o = t.mode, r = Ba({ mode: "visible", children: r.children }, o, 0, null), i = Lr(i, o, l, null), i.flags |= 2, r.return = t, i.return = t, r.sibling = i, t.child = r, t.mode & 1 && Bo(t, e.child, null, l), t.child.memoizedState = md(l), t.memoizedState = pd, i);
  if (!(t.mode & 1)) return qi(e, t, l, null);
  if (o.data === "$!") {
    if (r = o.nextSibling && o.nextSibling.dataset, r) var a = r.dgst;
    return r = a, i = Error(W(419)), r = Wc(i, r, void 0), qi(e, t, l, r);
  }
  if (a = (l & e.childLanes) !== 0, ut || a) {
    if (r = We, r !== null) {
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
      o = o & (r.suspendedLanes | l) ? 0 : o, o !== 0 && o !== i.retryLane && (i.retryLane = o, Pn(e, o), qt(r, e, o, -1));
    }
    return ah(), r = Wc(Error(W(421))), qi(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Y0.bind(null, e), o._reactRetry = t, null) : (e = i.treeContext, St = ir(o.nextSibling), jt = t, Ee = !0, Kt = null, e !== null && (_t[It++] = Cn, _t[It++] = kn, _t[It++] = $r, Cn = e.id, kn = e.overflow, $r = t), t = nh(t, r.children), t.flags |= 4096, t);
}
function ym(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), ad(e.return, t, n);
}
function Hc(e, t, n, r, o) {
  var i = e.memoizedState;
  i === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (i.isBackwards = t, i.rendering = null, i.renderingStartTime = 0, i.last = r, i.tail = n, i.tailMode = o);
}
function Hx(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, i = r.tail;
  if (rt(e, t, r.children, n), r = Ne.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && ym(e, n, t);
      else if (e.tag === 19) ym(e, n, t);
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
  if (we(Ne, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (o) {
    case "forwards":
      for (n = t.child, o = null; n !== null; ) e = n.alternate, e !== null && ia(e) === null && (o = n), n = n.sibling;
      n = o, n === null ? (o = t.child, t.child = null) : (o = n.sibling, n.sibling = null), Hc(t, !1, o, n, i);
      break;
    case "backwards":
      for (n = null, o = t.child, t.child = null; o !== null; ) {
        if (e = o.alternate, e !== null && ia(e) === null) {
          t.child = o;
          break;
        }
        e = o.sibling, o.sibling = n, n = o, o = e;
      }
      Hc(t, !0, n, null, i);
      break;
    case "together":
      Hc(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function El(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function _n(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), Br |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(W(153));
  if (t.child !== null) {
    for (e = t.child, n = ur(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = ur(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function O0(e, t, n) {
  switch (t.tag) {
    case 3:
      Bx(t), Vo();
      break;
    case 5:
      gx(t);
      break;
    case 1:
      ft(t.type) && ea(t);
      break;
    case 4:
      Xf(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      we(ra, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (we(Ne, Ne.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? Wx(e, t, n) : (we(Ne, Ne.current & 1), e = _n(e, t, n), e !== null ? e.sibling : null);
      we(Ne, Ne.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return Hx(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), we(Ne, Ne.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, $x(e, t, n);
  }
  return _n(e, t, n);
}
var Ux, gd, Gx, Kx;
Ux = function(e, t) {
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
gd = function() {
};
Gx = function(e, t, n, r) {
  var o = e.memoizedProps;
  if (o !== r) {
    e = t.stateNode, Fr(fn.current);
    var i = null;
    switch (n) {
      case "input":
        o = Lu(e, o), r = Lu(e, r), i = [];
        break;
      case "select":
        o = Pe({}, o, { value: void 0 }), r = Pe({}, r, { value: void 0 }), i = [];
        break;
      case "textarea":
        o = Vu(e, o), r = Vu(e, r), i = [];
        break;
      default:
        typeof o.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Zl);
    }
    Wu(n, r);
    var l;
    n = null;
    for (u in o) if (!r.hasOwnProperty(u) && o.hasOwnProperty(u) && o[u] != null) if (u === "style") {
      var a = o[u];
      for (l in a) a.hasOwnProperty(l) && (n || (n = {}), n[l] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Xs.hasOwnProperty(u) ? i || (i = []) : (i = i || []).push(u, null));
    for (u in r) {
      var c = r[u];
      if (a = o != null ? o[u] : void 0, r.hasOwnProperty(u) && c !== a && (c != null || a != null)) if (u === "style") if (a) {
        for (l in a) !a.hasOwnProperty(l) || c && c.hasOwnProperty(l) || (n || (n = {}), n[l] = "");
        for (l in c) c.hasOwnProperty(l) && a[l] !== c[l] && (n || (n = {}), n[l] = c[l]);
      } else n || (i || (i = []), i.push(
        u,
        n
      )), n = c;
      else u === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, a = a ? a.__html : void 0, c != null && a !== c && (i = i || []).push(u, c)) : u === "children" ? typeof c != "string" && typeof c != "number" || (i = i || []).push(u, "" + c) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Xs.hasOwnProperty(u) ? (c != null && u === "onScroll" && be("scroll", e), i || a === c || (i = [])) : (i = i || []).push(u, c));
    }
    n && (i = i || []).push("style", n);
    var u = i;
    (t.updateQueue = u) && (t.flags |= 4);
  }
};
Kx = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function gs(e, t) {
  if (!Ee) switch (e.tailMode) {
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
function L0(e, t, n) {
  var r = t.pendingProps;
  switch (Vf(t), t.tag) {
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
      return ft(t.type) && Jl(), Qe(t), null;
    case 3:
      return r = t.stateNode, Wo(), Ce(dt), Ce(tt), qf(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Xi(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Kt !== null && (Cd(Kt), Kt = null))), gd(e, t), Qe(t), null;
    case 5:
      Yf(t);
      var o = Fr(ii.current);
      if (n = t.type, e !== null && t.stateNode != null) Gx(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(W(166));
          return Qe(t), null;
        }
        if (e = Fr(fn.current), Xi(t)) {
          r = t.stateNode, n = t.type;
          var i = t.memoizedProps;
          switch (r[an] = t, r[oi] = i, e = (t.mode & 1) !== 0, n) {
            case "dialog":
              be("cancel", r), be("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              be("load", r);
              break;
            case "video":
            case "audio":
              for (o = 0; o < Ds.length; o++) be(Ds[o], r);
              break;
            case "source":
              be("error", r);
              break;
            case "img":
            case "image":
            case "link":
              be(
                "error",
                r
              ), be("load", r);
              break;
            case "details":
              be("toggle", r);
              break;
            case "input":
              Rp(r, i), be("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!i.multiple }, be("invalid", r);
              break;
            case "textarea":
              _p(r, i), be("invalid", r);
          }
          Wu(n, i), o = null;
          for (var l in i) if (i.hasOwnProperty(l)) {
            var a = i[l];
            l === "children" ? typeof a == "string" ? r.textContent !== a && (i.suppressHydrationWarning !== !0 && Ki(r.textContent, a, e), o = ["children", a]) : typeof a == "number" && r.textContent !== "" + a && (i.suppressHydrationWarning !== !0 && Ki(
              r.textContent,
              a,
              e
            ), o = ["children", "" + a]) : Xs.hasOwnProperty(l) && a != null && l === "onScroll" && be("scroll", r);
          }
          switch (n) {
            case "input":
              zi(r), Pp(r, i, !0);
              break;
            case "textarea":
              zi(r), Ip(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof i.onClick == "function" && (r.onclick = Zl);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = Sv(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[an] = t, e[oi] = r, Ux(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = Hu(n, r), n) {
              case "dialog":
                be("cancel", e), be("close", e), o = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                be("load", e), o = r;
                break;
              case "video":
              case "audio":
                for (o = 0; o < Ds.length; o++) be(Ds[o], e);
                o = r;
                break;
              case "source":
                be("error", e), o = r;
                break;
              case "img":
              case "image":
              case "link":
                be(
                  "error",
                  e
                ), be("load", e), o = r;
                break;
              case "details":
                be("toggle", e), o = r;
                break;
              case "input":
                Rp(e, r), o = Lu(e, r), be("invalid", e);
                break;
              case "option":
                o = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, o = Pe({}, r, { value: void 0 }), be("invalid", e);
                break;
              case "textarea":
                _p(e, r), o = Vu(e, r), be("invalid", e);
                break;
              default:
                o = r;
            }
            Wu(n, o), a = o;
            for (i in a) if (a.hasOwnProperty(i)) {
              var c = a[i];
              i === "style" ? Cv(e, c) : i === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, c != null && jv(e, c)) : i === "children" ? typeof c == "string" ? (n !== "textarea" || c !== "") && Ys(e, c) : typeof c == "number" && Ys(e, "" + c) : i !== "suppressContentEditableWarning" && i !== "suppressHydrationWarning" && i !== "autoFocus" && (Xs.hasOwnProperty(i) ? c != null && i === "onScroll" && be("scroll", e) : c != null && Ef(e, i, c, l));
            }
            switch (n) {
              case "input":
                zi(e), Pp(e, r, !1);
                break;
              case "textarea":
                zi(e), Ip(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + pr(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, i = r.value, i != null ? _o(e, !!r.multiple, i, !1) : r.defaultValue != null && _o(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof o.onClick == "function" && (e.onclick = Zl);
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
      if (e && t.stateNode != null) Kx(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(W(166));
        if (n = Fr(ii.current), Fr(fn.current), Xi(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[an] = t, (i = r.nodeValue !== n) && (e = jt, e !== null)) switch (e.tag) {
            case 3:
              Ki(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && Ki(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          i && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[an] = t, t.stateNode = r;
      }
      return Qe(t), null;
    case 13:
      if (Ce(Ne), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (Ee && St !== null && t.mode & 1 && !(t.flags & 128)) dx(), Vo(), t.flags |= 98560, i = !1;
        else if (i = Xi(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!i) throw Error(W(318));
            if (i = t.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(W(317));
            i[an] = t;
          } else Vo(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          Qe(t), i = !1;
        } else Kt !== null && (Cd(Kt), Kt = null), i = !0;
        if (!i) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || Ne.current & 1 ? Oe === 0 && (Oe = 3) : ah())), t.updateQueue !== null && (t.flags |= 4), Qe(t), null);
    case 4:
      return Wo(), gd(e, t), e === null && ni(t.stateNode.containerInfo), Qe(t), null;
    case 10:
      return Uf(t.type._context), Qe(t), null;
    case 17:
      return ft(t.type) && Jl(), Qe(t), null;
    case 19:
      if (Ce(Ne), i = t.memoizedState, i === null) return Qe(t), null;
      if (r = (t.flags & 128) !== 0, l = i.rendering, l === null) if (r) gs(i, !1);
      else {
        if (Oe !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = ia(e), l !== null) {
            for (t.flags |= 128, gs(i, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) i = n, e = r, i.flags &= 14680066, l = i.alternate, l === null ? (i.childLanes = 0, i.lanes = e, i.child = null, i.subtreeFlags = 0, i.memoizedProps = null, i.memoizedState = null, i.updateQueue = null, i.dependencies = null, i.stateNode = null) : (i.childLanes = l.childLanes, i.lanes = l.lanes, i.child = l.child, i.subtreeFlags = 0, i.deletions = null, i.memoizedProps = l.memoizedProps, i.memoizedState = l.memoizedState, i.updateQueue = l.updateQueue, i.type = l.type, e = l.dependencies, i.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return we(Ne, Ne.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        i.tail !== null && Te() > Uo && (t.flags |= 128, r = !0, gs(i, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = ia(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), gs(i, !0), i.tail === null && i.tailMode === "hidden" && !l.alternate && !Ee) return Qe(t), null;
        } else 2 * Te() - i.renderingStartTime > Uo && n !== 1073741824 && (t.flags |= 128, r = !0, gs(i, !1), t.lanes = 4194304);
        i.isBackwards ? (l.sibling = t.child, t.child = l) : (n = i.last, n !== null ? n.sibling = l : t.child = l, i.last = l);
      }
      return i.tail !== null ? (t = i.tail, i.rendering = t, i.tail = t.sibling, i.renderingStartTime = Te(), t.sibling = null, n = Ne.current, we(Ne, r ? n & 1 | 2 : n & 1), t) : (Qe(t), null);
    case 22:
    case 23:
      return lh(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? yt & 1073741824 && (Qe(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : Qe(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(W(156, t.tag));
}
function z0(e, t) {
  switch (Vf(t), t.tag) {
    case 1:
      return ft(t.type) && Jl(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Wo(), Ce(dt), Ce(tt), qf(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return Yf(t), null;
    case 13:
      if (Ce(Ne), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(W(340));
        Vo();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return Ce(Ne), null;
    case 4:
      return Wo(), null;
    case 10:
      return Uf(t.type._context), null;
    case 22:
    case 23:
      return lh(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Qi = !1, Je = !1, $0 = typeof WeakSet == "function" ? WeakSet : Set, X = null;
function Ro(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    _e(e, t, r);
  }
  else n.current = null;
}
function vd(e, t, n) {
  try {
    n();
  } catch (r) {
    _e(e, t, r);
  }
}
var wm = !1;
function V0(e, t) {
  if (ed = Yl, e = Zv(), zf(e)) {
    if ("selectionStart" in e) var n = { start: e.selectionStart, end: e.selectionEnd };
    else e: {
      n = (n = e.ownerDocument) && n.defaultView || window;
      var r = n.getSelection && n.getSelection();
      if (r && r.rangeCount !== 0) {
        n = r.anchorNode;
        var o = r.anchorOffset, i = r.focusNode;
        r = r.focusOffset;
        try {
          n.nodeType, i.nodeType;
        } catch {
          n = null;
          break e;
        }
        var l = 0, a = -1, c = -1, u = 0, h = 0, f = e, m = null;
        t: for (; ; ) {
          for (var d; f !== n || o !== 0 && f.nodeType !== 3 || (a = l + o), f !== i || r !== 0 && f.nodeType !== 3 || (c = l + r), f.nodeType === 3 && (l += f.nodeValue.length), (d = f.firstChild) !== null; )
            m = f, f = d;
          for (; ; ) {
            if (f === e) break t;
            if (m === n && ++u === o && (a = l), m === i && ++h === r && (c = l), (d = f.nextSibling) !== null) break;
            f = m, m = f.parentNode;
          }
          f = d;
        }
        n = a === -1 || c === -1 ? null : { start: a, end: c };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (td = { focusedElem: e, selectionRange: n }, Yl = !1, X = t; X !== null; ) if (t = X, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, X = e;
  else for (; X !== null; ) {
    t = X;
    try {
      var v = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (v !== null) {
            var y = v.memoizedProps, j = v.memoizedState, x = t.stateNode, g = x.getSnapshotBeforeUpdate(t.elementType === t.type ? y : Ht(t.type, y), j);
            x.__reactInternalSnapshotBeforeUpdate = g;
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
          throw Error(W(163));
      }
    } catch (b) {
      _e(t, t.return, b);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, X = e;
      break;
    }
    X = t.return;
  }
  return v = wm, wm = !1, v;
}
function $s(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var o = r = r.next;
    do {
      if ((o.tag & e) === e) {
        var i = o.destroy;
        o.destroy = void 0, i !== void 0 && vd(t, n, i);
      }
      o = o.next;
    } while (o !== r);
  }
}
function $a(e, t) {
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
function xd(e) {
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
function Xx(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, Xx(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[an], delete t[oi], delete t[od], delete t[b0], delete t[C0])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Yx(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function Sm(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Yx(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function yd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Zl));
  else if (r !== 4 && (e = e.child, e !== null)) for (yd(e, t, n), e = e.sibling; e !== null; ) yd(e, t, n), e = e.sibling;
}
function wd(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (wd(e, t, n), e = e.sibling; e !== null; ) wd(e, t, n), e = e.sibling;
}
var Ge = null, Gt = !1;
function Un(e, t, n) {
  for (n = n.child; n !== null; ) qx(e, t, n), n = n.sibling;
}
function qx(e, t, n) {
  if (dn && typeof dn.onCommitFiberUnmount == "function") try {
    dn.onCommitFiberUnmount(Ta, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      Je || Ro(n, t);
    case 6:
      var r = Ge, o = Gt;
      Ge = null, Un(e, t, n), Ge = r, Gt = o, Ge !== null && (Gt ? (e = Ge, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : Ge.removeChild(n.stateNode));
      break;
    case 18:
      Ge !== null && (Gt ? (e = Ge, n = n.stateNode, e.nodeType === 8 ? Oc(e.parentNode, n) : e.nodeType === 1 && Oc(e, n), Js(e)) : Oc(Ge, n.stateNode));
      break;
    case 4:
      r = Ge, o = Gt, Ge = n.stateNode.containerInfo, Gt = !0, Un(e, t, n), Ge = r, Gt = o;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Je && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var i = o, l = i.destroy;
          i = i.tag, l !== void 0 && (i & 2 || i & 4) && vd(n, t, l), o = o.next;
        } while (o !== r);
      }
      Un(e, t, n);
      break;
    case 1:
      if (!Je && (Ro(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (a) {
        _e(n, t, a);
      }
      Un(e, t, n);
      break;
    case 21:
      Un(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (Je = (r = Je) || n.memoizedState !== null, Un(e, t, n), Je = r) : Un(e, t, n);
      break;
    default:
      Un(e, t, n);
  }
}
function jm(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new $0()), t.forEach(function(r) {
      var o = q0.bind(null, e, r);
      n.has(r) || (n.add(r), r.then(o, o));
    });
  }
}
function Vt(e, t) {
  var n = t.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var o = n[r];
    try {
      var i = e, l = t, a = l;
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
      if (Ge === null) throw Error(W(160));
      qx(i, l, o), Ge = null, Gt = !1;
      var c = o.alternate;
      c !== null && (c.return = null), o.return = null;
    } catch (u) {
      _e(o, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Qx(t, e), t = t.sibling;
}
function Qx(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Vt(t, e), on(e), r & 4) {
        try {
          $s(3, e, e.return), $a(3, e);
        } catch (y) {
          _e(e, e.return, y);
        }
        try {
          $s(5, e, e.return);
        } catch (y) {
          _e(e, e.return, y);
        }
      }
      break;
    case 1:
      Vt(t, e), on(e), r & 512 && n !== null && Ro(n, n.return);
      break;
    case 5:
      if (Vt(t, e), on(e), r & 512 && n !== null && Ro(n, n.return), e.flags & 32) {
        var o = e.stateNode;
        try {
          Ys(o, "");
        } catch (y) {
          _e(e, e.return, y);
        }
      }
      if (r & 4 && (o = e.stateNode, o != null)) {
        var i = e.memoizedProps, l = n !== null ? n.memoizedProps : i, a = e.type, c = e.updateQueue;
        if (e.updateQueue = null, c !== null) try {
          a === "input" && i.type === "radio" && i.name != null && yv(o, i), Hu(a, l);
          var u = Hu(a, i);
          for (l = 0; l < c.length; l += 2) {
            var h = c[l], f = c[l + 1];
            h === "style" ? Cv(o, f) : h === "dangerouslySetInnerHTML" ? jv(o, f) : h === "children" ? Ys(o, f) : Ef(o, h, f, u);
          }
          switch (a) {
            case "input":
              zu(o, i);
              break;
            case "textarea":
              wv(o, i);
              break;
            case "select":
              var m = o._wrapperState.wasMultiple;
              o._wrapperState.wasMultiple = !!i.multiple;
              var d = i.value;
              d != null ? _o(o, !!i.multiple, d, !1) : m !== !!i.multiple && (i.defaultValue != null ? _o(
                o,
                !!i.multiple,
                i.defaultValue,
                !0
              ) : _o(o, !!i.multiple, i.multiple ? [] : "", !1));
          }
          o[oi] = i;
        } catch (y) {
          _e(e, e.return, y);
        }
      }
      break;
    case 6:
      if (Vt(t, e), on(e), r & 4) {
        if (e.stateNode === null) throw Error(W(162));
        o = e.stateNode, i = e.memoizedProps;
        try {
          o.nodeValue = i;
        } catch (y) {
          _e(e, e.return, y);
        }
      }
      break;
    case 3:
      if (Vt(t, e), on(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Js(t.containerInfo);
      } catch (y) {
        _e(e, e.return, y);
      }
      break;
    case 4:
      Vt(t, e), on(e);
      break;
    case 13:
      Vt(t, e), on(e), o = e.child, o.flags & 8192 && (i = o.memoizedState !== null, o.stateNode.isHidden = i, !i || o.alternate !== null && o.alternate.memoizedState !== null || (sh = Te())), r & 4 && jm(e);
      break;
    case 22:
      if (h = n !== null && n.memoizedState !== null, e.mode & 1 ? (Je = (u = Je) || h, Vt(t, e), Je = u) : Vt(t, e), on(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !h && e.mode & 1) for (X = e, h = e.child; h !== null; ) {
          for (f = X = h; X !== null; ) {
            switch (m = X, d = m.child, m.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                $s(4, m, m.return);
                break;
              case 1:
                Ro(m, m.return);
                var v = m.stateNode;
                if (typeof v.componentWillUnmount == "function") {
                  r = m, n = m.return;
                  try {
                    t = r, v.props = t.memoizedProps, v.state = t.memoizedState, v.componentWillUnmount();
                  } catch (y) {
                    _e(r, n, y);
                  }
                }
                break;
              case 5:
                Ro(m, m.return);
                break;
              case 22:
                if (m.memoizedState !== null) {
                  Cm(f);
                  continue;
                }
            }
            d !== null ? (d.return = m, X = d) : Cm(f);
          }
          h = h.sibling;
        }
        e: for (h = null, f = e; ; ) {
          if (f.tag === 5) {
            if (h === null) {
              h = f;
              try {
                o = f.stateNode, u ? (i = o.style, typeof i.setProperty == "function" ? i.setProperty("display", "none", "important") : i.display = "none") : (a = f.stateNode, c = f.memoizedProps.style, l = c != null && c.hasOwnProperty("display") ? c.display : null, a.style.display = bv("display", l));
              } catch (y) {
                _e(e, e.return, y);
              }
            }
          } else if (f.tag === 6) {
            if (h === null) try {
              f.stateNode.nodeValue = u ? "" : f.memoizedProps;
            } catch (y) {
              _e(e, e.return, y);
            }
          } else if ((f.tag !== 22 && f.tag !== 23 || f.memoizedState === null || f === e) && f.child !== null) {
            f.child.return = f, f = f.child;
            continue;
          }
          if (f === e) break e;
          for (; f.sibling === null; ) {
            if (f.return === null || f.return === e) break e;
            h === f && (h = null), f = f.return;
          }
          h === f && (h = null), f.sibling.return = f.return, f = f.sibling;
        }
      }
      break;
    case 19:
      Vt(t, e), on(e), r & 4 && jm(e);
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
          if (Yx(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(W(160));
      }
      switch (r.tag) {
        case 5:
          var o = r.stateNode;
          r.flags & 32 && (Ys(o, ""), r.flags &= -33);
          var i = Sm(e);
          wd(e, i, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, a = Sm(e);
          yd(e, a, l);
          break;
        default:
          throw Error(W(161));
      }
    } catch (c) {
      _e(e, e.return, c);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function B0(e, t, n) {
  X = e, Zx(e);
}
function Zx(e, t, n) {
  for (var r = (e.mode & 1) !== 0; X !== null; ) {
    var o = X, i = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || Qi;
      if (!l) {
        var a = o.alternate, c = a !== null && a.memoizedState !== null || Je;
        a = Qi;
        var u = Je;
        if (Qi = l, (Je = c) && !u) for (X = o; X !== null; ) l = X, c = l.child, l.tag === 22 && l.memoizedState !== null ? km(o) : c !== null ? (c.return = l, X = c) : km(o);
        for (; i !== null; ) X = i, Zx(i), i = i.sibling;
        X = o, Qi = a, Je = u;
      }
      bm(e);
    } else o.subtreeFlags & 8772 && i !== null ? (i.return = o, X = i) : bm(e);
  }
}
function bm(e) {
  for (; X !== null; ) {
    var t = X;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Je || $a(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !Je) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : Ht(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var i = t.updateQueue;
            i !== null && lm(t, i, r);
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
              lm(t, l, n);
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
                var h = u.memoizedState;
                if (h !== null) {
                  var f = h.dehydrated;
                  f !== null && Js(f);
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
            throw Error(W(163));
        }
        Je || t.flags & 512 && xd(t);
      } catch (m) {
        _e(t, t.return, m);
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
function Cm(e) {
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
function km(e) {
  for (; X !== null; ) {
    var t = X;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            $a(4, t);
          } catch (c) {
            _e(t, n, c);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var o = t.return;
            try {
              r.componentDidMount();
            } catch (c) {
              _e(t, o, c);
            }
          }
          var i = t.return;
          try {
            xd(t);
          } catch (c) {
            _e(t, i, c);
          }
          break;
        case 5:
          var l = t.return;
          try {
            xd(t);
          } catch (c) {
            _e(t, l, c);
          }
      }
    } catch (c) {
      _e(t, t.return, c);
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
var W0 = Math.ceil, ca = Fn.ReactCurrentDispatcher, rh = Fn.ReactCurrentOwner, Ft = Fn.ReactCurrentBatchConfig, ue = 0, We = null, De = null, Ke = 0, yt = 0, Po = Sr(0), Oe = 0, ui = null, Br = 0, Va = 0, oh = 0, Vs = null, ct = null, sh = 0, Uo = 1 / 0, Sn = null, ua = !1, Sd = null, ar = null, Zi = !1, tr = null, da = 0, Bs = 0, jd = null, Nl = -1, Rl = 0;
function ot() {
  return ue & 6 ? Te() : Nl !== -1 ? Nl : Nl = Te();
}
function cr(e) {
  return e.mode & 1 ? ue & 2 && Ke !== 0 ? Ke & -Ke : E0.transition !== null ? (Rl === 0 && (Rl = Av()), Rl) : (e = he, e !== 0 || (e = window.event, e = e === void 0 ? 16 : Wv(e.type)), e) : 1;
}
function qt(e, t, n, r) {
  if (50 < Bs) throw Bs = 0, jd = null, Error(W(185));
  ji(e, n, r), (!(ue & 2) || e !== We) && (e === We && (!(ue & 2) && (Va |= n), Oe === 4 && Zn(e, Ke)), ht(e, r), n === 1 && ue === 0 && !(t.mode & 1) && (Uo = Te() + 500, Oa && jr()));
}
function ht(e, t) {
  var n = e.callbackNode;
  Eb(e, t);
  var r = Xl(e, e === We ? Ke : 0);
  if (r === 0) n !== null && Mp(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Mp(n), t === 1) e.tag === 0 ? k0(Em.bind(null, e)) : ax(Em.bind(null, e)), S0(function() {
      !(ue & 6) && jr();
    }), n = null;
    else {
      switch (Ov(r)) {
        case 1:
          n = If;
          break;
        case 4:
          n = Mv;
          break;
        case 16:
          n = Kl;
          break;
        case 536870912:
          n = Fv;
          break;
        default:
          n = Kl;
      }
      n = iy(n, Jx.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Jx(e, t) {
  if (Nl = -1, Rl = 0, ue & 6) throw Error(W(327));
  var n = e.callbackNode;
  if (Fo() && e.callbackNode !== n) return null;
  var r = Xl(e, e === We ? Ke : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = fa(e, r);
  else {
    t = r;
    var o = ue;
    ue |= 2;
    var i = ty();
    (We !== e || Ke !== t) && (Sn = null, Uo = Te() + 500, Or(e, t));
    do
      try {
        G0();
        break;
      } catch (a) {
        ey(e, a);
      }
    while (!0);
    Hf(), ca.current = i, ue = o, De !== null ? t = 0 : (We = null, Ke = 0, t = Oe);
  }
  if (t !== 0) {
    if (t === 2 && (o = Yu(e), o !== 0 && (r = o, t = bd(e, o))), t === 1) throw n = ui, Or(e, 0), Zn(e, r), ht(e, Te()), n;
    if (t === 6) Zn(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !H0(o) && (t = fa(e, r), t === 2 && (i = Yu(e), i !== 0 && (r = i, t = bd(e, i))), t === 1)) throw n = ui, Or(e, 0), Zn(e, r), ht(e, Te()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(W(345));
        case 2:
          _r(e, ct, Sn);
          break;
        case 3:
          if (Zn(e, r), (r & 130023424) === r && (t = sh + 500 - Te(), 10 < t)) {
            if (Xl(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              ot(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = rd(_r.bind(null, e, ct, Sn), t);
            break;
          }
          _r(e, ct, Sn);
          break;
        case 4:
          if (Zn(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, o = -1; 0 < r; ) {
            var l = 31 - Yt(r);
            i = 1 << l, l = t[l], l > o && (o = l), r &= ~i;
          }
          if (r = o, r = Te() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * W0(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = rd(_r.bind(null, e, ct, Sn), r);
            break;
          }
          _r(e, ct, Sn);
          break;
        case 5:
          _r(e, ct, Sn);
          break;
        default:
          throw Error(W(329));
      }
    }
  }
  return ht(e, Te()), e.callbackNode === n ? Jx.bind(null, e) : null;
}
function bd(e, t) {
  var n = Vs;
  return e.current.memoizedState.isDehydrated && (Or(e, t).flags |= 256), e = fa(e, t), e !== 2 && (t = ct, ct = n, t !== null && Cd(t)), e;
}
function Cd(e) {
  ct === null ? ct = e : ct.push.apply(ct, e);
}
function H0(e) {
  for (var t = e; ; ) {
    if (t.flags & 16384) {
      var n = t.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var o = n[r], i = o.getSnapshot;
        o = o.value;
        try {
          if (!Zt(i(), o)) return !1;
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
function Zn(e, t) {
  for (t &= ~oh, t &= ~Va, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - Yt(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function Em(e) {
  if (ue & 6) throw Error(W(327));
  Fo();
  var t = Xl(e, 0);
  if (!(t & 1)) return ht(e, Te()), null;
  var n = fa(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = Yu(e);
    r !== 0 && (t = r, n = bd(e, r));
  }
  if (n === 1) throw n = ui, Or(e, 0), Zn(e, t), ht(e, Te()), n;
  if (n === 6) throw Error(W(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, _r(e, ct, Sn), ht(e, Te()), null;
}
function ih(e, t) {
  var n = ue;
  ue |= 1;
  try {
    return e(t);
  } finally {
    ue = n, ue === 0 && (Uo = Te() + 500, Oa && jr());
  }
}
function Wr(e) {
  tr !== null && tr.tag === 0 && !(ue & 6) && Fo();
  var t = ue;
  ue |= 1;
  var n = Ft.transition, r = he;
  try {
    if (Ft.transition = null, he = 1, e) return e();
  } finally {
    he = r, Ft.transition = n, ue = t, !(ue & 6) && jr();
  }
}
function lh() {
  yt = Po.current, Ce(Po);
}
function Or(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, w0(n)), De !== null) for (n = De.return; n !== null; ) {
    var r = n;
    switch (Vf(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Jl();
        break;
      case 3:
        Wo(), Ce(dt), Ce(tt), qf();
        break;
      case 5:
        Yf(r);
        break;
      case 4:
        Wo();
        break;
      case 13:
        Ce(Ne);
        break;
      case 19:
        Ce(Ne);
        break;
      case 10:
        Uf(r.type._context);
        break;
      case 22:
      case 23:
        lh();
    }
    n = n.return;
  }
  if (We = e, De = e = ur(e.current, null), Ke = yt = t, Oe = 0, ui = null, oh = Va = Br = 0, ct = Vs = null, Mr !== null) {
    for (t = 0; t < Mr.length; t++) if (n = Mr[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var o = r.next, i = n.pending;
      if (i !== null) {
        var l = i.next;
        i.next = o, r.next = l;
      }
      n.pending = r;
    }
    Mr = null;
  }
  return e;
}
function ey(e, t) {
  do {
    var n = De;
    try {
      if (Hf(), Cl.current = aa, la) {
        for (var r = Re.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        la = !1;
      }
      if (Vr = 0, $e = Me = Re = null, zs = !1, li = 0, rh.current = null, n === null || n.return === null) {
        Oe = 1, ui = t, De = null;
        break;
      }
      e: {
        var i = e, l = n.return, a = n, c = t;
        if (t = Ke, a.flags |= 32768, c !== null && typeof c == "object" && typeof c.then == "function") {
          var u = c, h = a, f = h.tag;
          if (!(h.mode & 1) && (f === 0 || f === 11 || f === 15)) {
            var m = h.alternate;
            m ? (h.updateQueue = m.updateQueue, h.memoizedState = m.memoizedState, h.lanes = m.lanes) : (h.updateQueue = null, h.memoizedState = null);
          }
          var d = hm(l);
          if (d !== null) {
            d.flags &= -257, pm(d, l, a, i, t), d.mode & 1 && fm(i, u, t), t = d, c = u;
            var v = t.updateQueue;
            if (v === null) {
              var y = /* @__PURE__ */ new Set();
              y.add(c), t.updateQueue = y;
            } else v.add(c);
            break e;
          } else {
            if (!(t & 1)) {
              fm(i, u, t), ah();
              break e;
            }
            c = Error(W(426));
          }
        } else if (Ee && a.mode & 1) {
          var j = hm(l);
          if (j !== null) {
            !(j.flags & 65536) && (j.flags |= 256), pm(j, l, a, i, t), Bf(Ho(c, a));
            break e;
          }
        }
        i = c = Ho(c, a), Oe !== 4 && (Oe = 2), Vs === null ? Vs = [i] : Vs.push(i), i = l;
        do {
          switch (i.tag) {
            case 3:
              i.flags |= 65536, t &= -t, i.lanes |= t;
              var x = Ox(i, c, t);
              im(i, x);
              break e;
            case 1:
              a = c;
              var g = i.type, w = i.stateNode;
              if (!(i.flags & 128) && (typeof g.getDerivedStateFromError == "function" || w !== null && typeof w.componentDidCatch == "function" && (ar === null || !ar.has(w)))) {
                i.flags |= 65536, t &= -t, i.lanes |= t;
                var b = Lx(i, a, t);
                im(i, b);
                break e;
              }
          }
          i = i.return;
        } while (i !== null);
      }
      ry(n);
    } catch (C) {
      t = C, De === n && n !== null && (De = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function ty() {
  var e = ca.current;
  return ca.current = aa, e === null ? aa : e;
}
function ah() {
  (Oe === 0 || Oe === 3 || Oe === 2) && (Oe = 4), We === null || !(Br & 268435455) && !(Va & 268435455) || Zn(We, Ke);
}
function fa(e, t) {
  var n = ue;
  ue |= 2;
  var r = ty();
  (We !== e || Ke !== t) && (Sn = null, Or(e, t));
  do
    try {
      U0();
      break;
    } catch (o) {
      ey(e, o);
    }
  while (!0);
  if (Hf(), ue = n, ca.current = r, De !== null) throw Error(W(261));
  return We = null, Ke = 0, Oe;
}
function U0() {
  for (; De !== null; ) ny(De);
}
function G0() {
  for (; De !== null && !vb(); ) ny(De);
}
function ny(e) {
  var t = sy(e.alternate, e, yt);
  e.memoizedProps = e.pendingProps, t === null ? ry(e) : De = t, rh.current = null;
}
function ry(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = z0(n, t), n !== null) {
        n.flags &= 32767, De = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Oe = 6, De = null;
        return;
      }
    } else if (n = L0(n, t, yt), n !== null) {
      De = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      De = t;
      return;
    }
    De = t = e;
  } while (t !== null);
  Oe === 0 && (Oe = 5);
}
function _r(e, t, n) {
  var r = he, o = Ft.transition;
  try {
    Ft.transition = null, he = 1, K0(e, t, n, r);
  } finally {
    Ft.transition = o, he = r;
  }
  return null;
}
function K0(e, t, n, r) {
  do
    Fo();
  while (tr !== null);
  if (ue & 6) throw Error(W(327));
  n = e.finishedWork;
  var o = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(W(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var i = n.lanes | n.childLanes;
  if (Nb(e, i), e === We && (De = We = null, Ke = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || Zi || (Zi = !0, iy(Kl, function() {
    return Fo(), null;
  })), i = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || i) {
    i = Ft.transition, Ft.transition = null;
    var l = he;
    he = 1;
    var a = ue;
    ue |= 4, rh.current = null, V0(e, n), Qx(n, e), h0(td), Yl = !!ed, td = ed = null, e.current = n, B0(n), xb(), ue = a, he = l, Ft.transition = i;
  } else e.current = n;
  if (Zi && (Zi = !1, tr = e, da = o), i = e.pendingLanes, i === 0 && (ar = null), Sb(n.stateNode), ht(e, Te()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (ua) throw ua = !1, e = Sd, Sd = null, e;
  return da & 1 && e.tag !== 0 && Fo(), i = e.pendingLanes, i & 1 ? e === jd ? Bs++ : (Bs = 0, jd = e) : Bs = 0, jr(), null;
}
function Fo() {
  if (tr !== null) {
    var e = Ov(da), t = Ft.transition, n = he;
    try {
      if (Ft.transition = null, he = 16 > e ? 16 : e, tr === null) var r = !1;
      else {
        if (e = tr, tr = null, da = 0, ue & 6) throw Error(W(331));
        var o = ue;
        for (ue |= 4, X = e.current; X !== null; ) {
          var i = X, l = i.child;
          if (X.flags & 16) {
            var a = i.deletions;
            if (a !== null) {
              for (var c = 0; c < a.length; c++) {
                var u = a[c];
                for (X = u; X !== null; ) {
                  var h = X;
                  switch (h.tag) {
                    case 0:
                    case 11:
                    case 15:
                      $s(8, h, i);
                  }
                  var f = h.child;
                  if (f !== null) f.return = h, X = f;
                  else for (; X !== null; ) {
                    h = X;
                    var m = h.sibling, d = h.return;
                    if (Xx(h), h === u) {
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
              var v = i.alternate;
              if (v !== null) {
                var y = v.child;
                if (y !== null) {
                  v.child = null;
                  do {
                    var j = y.sibling;
                    y.sibling = null, y = j;
                  } while (y !== null);
                }
              }
              X = i;
            }
          }
          if (i.subtreeFlags & 2064 && l !== null) l.return = i, X = l;
          else e: for (; X !== null; ) {
            if (i = X, i.flags & 2048) switch (i.tag) {
              case 0:
              case 11:
              case 15:
                $s(9, i, i.return);
            }
            var x = i.sibling;
            if (x !== null) {
              x.return = i.return, X = x;
              break e;
            }
            X = i.return;
          }
        }
        var g = e.current;
        for (X = g; X !== null; ) {
          l = X;
          var w = l.child;
          if (l.subtreeFlags & 2064 && w !== null) w.return = l, X = w;
          else e: for (l = g; X !== null; ) {
            if (a = X, a.flags & 2048) try {
              switch (a.tag) {
                case 0:
                case 11:
                case 15:
                  $a(9, a);
              }
            } catch (C) {
              _e(a, a.return, C);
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
        if (ue = o, jr(), dn && typeof dn.onPostCommitFiberRoot == "function") try {
          dn.onPostCommitFiberRoot(Ta, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      he = n, Ft.transition = t;
    }
  }
  return !1;
}
function Nm(e, t, n) {
  t = Ho(n, t), t = Ox(e, t, 1), e = lr(e, t, 1), t = ot(), e !== null && (ji(e, 1, t), ht(e, t));
}
function _e(e, t, n) {
  if (e.tag === 3) Nm(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      Nm(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (ar === null || !ar.has(r))) {
        e = Ho(n, e), e = Lx(t, e, 1), t = lr(t, e, 1), e = ot(), t !== null && (ji(t, 1, e), ht(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function X0(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = ot(), e.pingedLanes |= e.suspendedLanes & n, We === e && (Ke & n) === n && (Oe === 4 || Oe === 3 && (Ke & 130023424) === Ke && 500 > Te() - sh ? Or(e, 0) : oh |= n), ht(e, t);
}
function oy(e, t) {
  t === 0 && (e.mode & 1 ? (t = Bi, Bi <<= 1, !(Bi & 130023424) && (Bi = 4194304)) : t = 1);
  var n = ot();
  e = Pn(e, t), e !== null && (ji(e, t, n), ht(e, n));
}
function Y0(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), oy(e, n);
}
function q0(e, t) {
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
      throw Error(W(314));
  }
  r !== null && r.delete(t), oy(e, n);
}
var sy;
sy = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || dt.current) ut = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return ut = !1, O0(e, t, n);
    ut = !!(e.flags & 131072);
  }
  else ut = !1, Ee && t.flags & 1048576 && cx(t, na, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      El(e, t), e = t.pendingProps;
      var o = $o(t, tt.current);
      Mo(t, n), o = Zf(null, t, r, e, o, n);
      var i = Jf();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, ft(r) ? (i = !0, ea(t)) : i = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Kf(t), o.updater = za, t.stateNode = o, o._reactInternals = t, ud(t, r, e, n), t = hd(null, t, r, !0, i, n)) : (t.tag = 0, Ee && i && $f(t), rt(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch (El(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = Z0(r), e = Ht(r, e), o) {
          case 0:
            t = fd(null, t, r, e, n);
            break e;
          case 1:
            t = vm(null, t, r, e, n);
            break e;
          case 11:
            t = mm(null, t, r, e, n);
            break e;
          case 14:
            t = gm(null, t, r, Ht(r.type, e), n);
            break e;
        }
        throw Error(W(
          306,
          r,
          ""
        ));
      }
      return t;
    case 0:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), fd(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), vm(e, t, r, o, n);
    case 3:
      e: {
        if (Bx(t), e === null) throw Error(W(387));
        r = t.pendingProps, i = t.memoizedState, o = i.element, mx(e, t), sa(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, i.isDehydrated) if (i = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
          o = Ho(Error(W(423)), t), t = xm(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Ho(Error(W(424)), t), t = xm(e, t, r, n, o);
          break e;
        } else for (St = ir(t.stateNode.containerInfo.firstChild), jt = t, Ee = !0, Kt = null, n = hx(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (Vo(), r === o) {
            t = _n(e, t, n);
            break e;
          }
          rt(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return gx(t), e === null && ld(t), r = t.type, o = t.pendingProps, i = e !== null ? e.memoizedProps : null, l = o.children, nd(r, o) ? l = null : i !== null && nd(r, i) && (t.flags |= 32), Vx(e, t), rt(e, t, l, n), t.child;
    case 6:
      return e === null && ld(t), null;
    case 13:
      return Wx(e, t, n);
    case 4:
      return Xf(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Bo(t, null, r, n) : rt(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), mm(e, t, r, o, n);
    case 7:
      return rt(e, t, t.pendingProps, n), t.child;
    case 8:
      return rt(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return rt(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, i = t.memoizedProps, l = o.value, we(ra, r._currentValue), r._currentValue = l, i !== null) if (Zt(i.value, l)) {
          if (i.children === o.children && !dt.current) {
            t = _n(e, t, n);
            break e;
          }
        } else for (i = t.child, i !== null && (i.return = t); i !== null; ) {
          var a = i.dependencies;
          if (a !== null) {
            l = i.child;
            for (var c = a.firstContext; c !== null; ) {
              if (c.context === r) {
                if (i.tag === 1) {
                  c = En(-1, n & -n), c.tag = 2;
                  var u = i.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var h = u.pending;
                    h === null ? c.next = c : (c.next = h.next, h.next = c), u.pending = c;
                  }
                }
                i.lanes |= n, c = i.alternate, c !== null && (c.lanes |= n), ad(
                  i.return,
                  n,
                  t
                ), a.lanes |= n;
                break;
              }
              c = c.next;
            }
          } else if (i.tag === 10) l = i.type === t.type ? null : i.child;
          else if (i.tag === 18) {
            if (l = i.return, l === null) throw Error(W(341));
            l.lanes |= n, a = l.alternate, a !== null && (a.lanes |= n), ad(l, n, t), l = i.sibling;
          } else l = i.child;
          if (l !== null) l.return = i;
          else for (l = i; l !== null; ) {
            if (l === t) {
              l = null;
              break;
            }
            if (i = l.sibling, i !== null) {
              i.return = l.return, l = i;
              break;
            }
            l = l.return;
          }
          i = l;
        }
        rt(e, t, o.children, n), t = t.child;
      }
      return t;
    case 9:
      return o = t.type, r = t.pendingProps.children, Mo(t, n), o = At(o), r = r(o), t.flags |= 1, rt(e, t, r, n), t.child;
    case 14:
      return r = t.type, o = Ht(r, t.pendingProps), o = Ht(r.type, o), gm(e, t, r, o, n);
    case 15:
      return zx(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : Ht(r, o), El(e, t), t.tag = 1, ft(r) ? (e = !0, ea(t)) : e = !1, Mo(t, n), Ax(t, r, o), ud(t, r, o, n), hd(null, t, r, !0, e, n);
    case 19:
      return Hx(e, t, n);
    case 22:
      return $x(e, t, n);
  }
  throw Error(W(156, t.tag));
};
function iy(e, t) {
  return Dv(e, t);
}
function Q0(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Dt(e, t, n, r) {
  return new Q0(e, t, n, r);
}
function ch(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Z0(e) {
  if (typeof e == "function") return ch(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === Rf) return 11;
    if (e === Pf) return 14;
  }
  return 2;
}
function ur(e, t) {
  var n = e.alternate;
  return n === null ? (n = Dt(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Pl(e, t, n, r, o, i) {
  var l = 2;
  if (r = e, typeof e == "function") ch(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case yo:
      return Lr(n.children, o, i, t);
    case Nf:
      l = 8, o |= 8;
      break;
    case Mu:
      return e = Dt(12, n, t, o | 2), e.elementType = Mu, e.lanes = i, e;
    case Fu:
      return e = Dt(13, n, t, o), e.elementType = Fu, e.lanes = i, e;
    case Au:
      return e = Dt(19, n, t, o), e.elementType = Au, e.lanes = i, e;
    case gv:
      return Ba(n, o, i, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case pv:
          l = 10;
          break e;
        case mv:
          l = 9;
          break e;
        case Rf:
          l = 11;
          break e;
        case Pf:
          l = 14;
          break e;
        case Kn:
          l = 16, r = null;
          break e;
      }
      throw Error(W(130, e == null ? e : typeof e, ""));
  }
  return t = Dt(l, n, t, o), t.elementType = e, t.type = r, t.lanes = i, t;
}
function Lr(e, t, n, r) {
  return e = Dt(7, e, r, t), e.lanes = n, e;
}
function Ba(e, t, n, r) {
  return e = Dt(22, e, r, t), e.elementType = gv, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function Uc(e, t, n) {
  return e = Dt(6, e, null, t), e.lanes = n, e;
}
function Gc(e, t, n) {
  return t = Dt(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function J0(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = Ec(0), this.expirationTimes = Ec(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Ec(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function uh(e, t, n, r, o, i, l, a, c) {
  return e = new J0(e, t, n, a, c), t === 1 ? (t = 1, i === !0 && (t |= 8)) : t = 0, i = Dt(3, null, null, t), e.current = i, i.stateNode = e, i.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Kf(i), e;
}
function eC(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: xo, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function ly(e) {
  if (!e) return mr;
  e = e._reactInternals;
  e: {
    if (Qr(e) !== e || e.tag !== 1) throw Error(W(170));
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
    throw Error(W(171));
  }
  if (e.tag === 1) {
    var n = e.type;
    if (ft(n)) return lx(e, n, t);
  }
  return t;
}
function ay(e, t, n, r, o, i, l, a, c) {
  return e = uh(n, r, !0, e, o, i, l, a, c), e.context = ly(null), n = e.current, r = ot(), o = cr(n), i = En(r, o), i.callback = t ?? null, lr(n, i, o), e.current.lanes = o, ji(e, o, r), ht(e, r), e;
}
function Wa(e, t, n, r) {
  var o = t.current, i = ot(), l = cr(o);
  return n = ly(n), t.context === null ? t.context = n : t.pendingContext = n, t = En(i, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = lr(o, t, l), e !== null && (qt(e, o, l, i), bl(e, o, l)), l;
}
function ha(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function Rm(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function dh(e, t) {
  Rm(e, t), (e = e.alternate) && Rm(e, t);
}
function tC() {
  return null;
}
var cy = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function fh(e) {
  this._internalRoot = e;
}
Ha.prototype.render = fh.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(W(409));
  Wa(e, t, null, null);
};
Ha.prototype.unmount = fh.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Wr(function() {
      Wa(null, e, null, null);
    }), t[Rn] = null;
  }
};
function Ha(e) {
  this._internalRoot = e;
}
Ha.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = $v();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < Qn.length && t !== 0 && t < Qn[n].priority; n++) ;
    Qn.splice(n, 0, e), n === 0 && Bv(e);
  }
};
function hh(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ua(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function Pm() {
}
function nC(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var i = r;
      r = function() {
        var u = ha(l);
        i.call(u);
      };
    }
    var l = ay(t, r, e, 0, null, !1, !1, "", Pm);
    return e._reactRootContainer = l, e[Rn] = l.current, ni(e.nodeType === 8 ? e.parentNode : e), Wr(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var a = r;
    r = function() {
      var u = ha(c);
      a.call(u);
    };
  }
  var c = uh(e, 0, !1, null, null, !1, !1, "", Pm);
  return e._reactRootContainer = c, e[Rn] = c.current, ni(e.nodeType === 8 ? e.parentNode : e), Wr(function() {
    Wa(t, c, n, r);
  }), c;
}
function Ga(e, t, n, r, o) {
  var i = n._reactRootContainer;
  if (i) {
    var l = i;
    if (typeof o == "function") {
      var a = o;
      o = function() {
        var c = ha(l);
        a.call(c);
      };
    }
    Wa(t, l, e, o);
  } else l = nC(n, t, e, o, r);
  return ha(l);
}
Lv = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = Ts(t.pendingLanes);
        n !== 0 && (Tf(t, n | 1), ht(t, Te()), !(ue & 6) && (Uo = Te() + 500, jr()));
      }
      break;
    case 13:
      Wr(function() {
        var r = Pn(e, 1);
        if (r !== null) {
          var o = ot();
          qt(r, e, 1, o);
        }
      }), dh(e, 1);
  }
};
Df = function(e) {
  if (e.tag === 13) {
    var t = Pn(e, 134217728);
    if (t !== null) {
      var n = ot();
      qt(t, e, 134217728, n);
    }
    dh(e, 134217728);
  }
};
zv = function(e) {
  if (e.tag === 13) {
    var t = cr(e), n = Pn(e, t);
    if (n !== null) {
      var r = ot();
      qt(n, e, t, r);
    }
    dh(e, t);
  }
};
$v = function() {
  return he;
};
Vv = function(e, t) {
  var n = he;
  try {
    return he = e, t();
  } finally {
    he = n;
  }
};
Gu = function(e, t, n) {
  switch (t) {
    case "input":
      if (zu(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Aa(r);
            if (!o) throw Error(W(90));
            xv(r), zu(r, o);
          }
        }
      }
      break;
    case "textarea":
      wv(e, n);
      break;
    case "select":
      t = n.value, t != null && _o(e, !!n.multiple, t, !1);
  }
};
Nv = ih;
Rv = Wr;
var rC = { usingClientEntryPoint: !1, Events: [Ci, bo, Aa, kv, Ev, ih] }, vs = { findFiberByHostInstance: Dr, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, oC = { bundleType: vs.bundleType, version: vs.version, rendererPackageName: vs.rendererPackageName, rendererConfig: vs.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Fn.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Iv(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: vs.findFiberByHostInstance || tC, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Ji = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Ji.isDisabled && Ji.supportsFiber) try {
    Ta = Ji.inject(oC), dn = Ji;
  } catch {
  }
}
kt.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = rC;
kt.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!hh(t)) throw Error(W(200));
  return eC(e, t, null, n);
};
kt.createRoot = function(e, t) {
  if (!hh(e)) throw Error(W(299));
  var n = !1, r = "", o = cy;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = uh(e, 1, !1, null, null, n, !1, r, o), e[Rn] = t.current, ni(e.nodeType === 8 ? e.parentNode : e), new fh(t);
};
kt.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(W(188)) : (e = Object.keys(e).join(","), Error(W(268, e)));
  return e = Iv(t), e = e === null ? null : e.stateNode, e;
};
kt.flushSync = function(e) {
  return Wr(e);
};
kt.hydrate = function(e, t, n) {
  if (!Ua(t)) throw Error(W(200));
  return Ga(null, e, t, !0, n);
};
kt.hydrateRoot = function(e, t, n) {
  if (!hh(e)) throw Error(W(405));
  var r = n != null && n.hydratedSources || null, o = !1, i = "", l = cy;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (i = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = ay(t, null, e, 1, n ?? null, o, !1, i, l), e[Rn] = t.current, ni(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
    n,
    o
  );
  return new Ha(t);
};
kt.render = function(e, t, n) {
  if (!Ua(t)) throw Error(W(200));
  return Ga(null, e, t, !1, n);
};
kt.unmountComponentAtNode = function(e) {
  if (!Ua(e)) throw Error(W(40));
  return e._reactRootContainer ? (Wr(function() {
    Ga(null, null, e, !1, function() {
      e._reactRootContainer = null, e[Rn] = null;
    });
  }), !0) : !1;
};
kt.unstable_batchedUpdates = ih;
kt.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ua(n)) throw Error(W(200));
  if (e == null || e._reactInternals === void 0) throw Error(W(38));
  return Ga(e, t, n, !1, r);
};
kt.version = "18.3.1-next-f1338f8080-20240426";
function uy() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(uy);
    } catch (e) {
      console.error(e);
    }
}
uy(), uv.exports = kt;
var Mt = uv.exports, dy = !!(typeof window < "u" && window.document && window.document.createElement), sC = Object.defineProperty, es = (e, t) => sC(e, "name", { value: t, configurable: !0 });
function xe(e, t, { checkForDefaultPrevented: n = !0 } = {}) {
  return /* @__PURE__ */ es(function(o) {
    if (e == null || e(o), n === !1 || !o || !o.defaultPrevented)
      return t == null ? void 0 : t(o);
  }, "handleEvent");
}
es(xe, "composeEventHandlers");
function iC(e) {
  var t;
  if (!dy)
    throw new Error("Cannot access window outside of the DOM");
  return ((t = e == null ? void 0 : e.ownerDocument) == null ? void 0 : t.defaultView) ?? window;
}
es(iC, "getOwnerWindow");
function kd(e) {
  if (!dy)
    throw new Error("Cannot access document outside of the DOM");
  return (e == null ? void 0 : e.ownerDocument) ?? document;
}
es(kd, "getOwnerDocument");
function fy(e, t = !1) {
  const { activeElement: n } = kd(e);
  if (!(n != null && n.nodeName))
    return null;
  if (hy(n) && n.contentDocument)
    return fy(n.contentDocument.body, t);
  if (t) {
    const r = n.getAttribute("aria-activedescendant");
    if (r) {
      const o = kd(n).getElementById(r);
      if (o)
        return o;
    }
  }
  return n;
}
es(fy, "getActiveElement");
function hy(e) {
  return e.tagName === "IFRAME";
}
es(hy, "isFrame");
var lC = Object.defineProperty, Tt = (e, t) => lC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function aC(e, t) {
  const n = p.createContext(t);
  n.displayName = e + "Context";
  const r = /* @__PURE__ */ Tt((i) => {
    const { children: l, ...a } = i, c = p.useMemo(() => a, Object.values(a));
    return /* @__PURE__ */ s.jsx(n.Provider, { value: c, children: l });
  }, "Provider");
  r.displayName = e + "Provider";
  function o(i, l = {}) {
    const { optional: a = !1 } = l, c = p.useContext(n);
    if (c) return c;
    if (t !== void 0) return t;
    if (!a)
      throw new Error(`\`${i}\` must be used within \`${e}\``);
  }
  return Tt(o, "useContext"), [r, o];
}
Tt(aC, "createContext");
// @__NO_SIDE_EFFECTS__
function br(e, t = []) {
  let n = [];
  function r(i, l) {
    const a = p.createContext(l);
    a.displayName = i + "Context";
    const c = n.length;
    n = [...n, l];
    const u = /* @__PURE__ */ Tt((f) => {
      var x;
      const { scope: m, children: d, ...v } = f, y = ((x = m == null ? void 0 : m[e]) == null ? void 0 : x[c]) || a, j = p.useMemo(() => v, Object.values(v));
      return /* @__PURE__ */ s.jsx(y.Provider, { value: j, children: d });
    }, "Provider");
    u.displayName = i + "Provider";
    function h(f, m, d = {}) {
      var x;
      const { optional: v = !1 } = d, y = ((x = m == null ? void 0 : m[e]) == null ? void 0 : x[c]) || a, j = p.useContext(y);
      if (j) return j;
      if (l !== void 0) return l;
      if (!v)
        throw new Error(`\`${f}\` must be used within \`${i}\``);
    }
    return Tt(h, "useContext"), [u, h];
  }
  Tt(r, "createContext");
  const o = /* @__PURE__ */ Tt(() => {
    const i = n.map((l) => p.createContext(l));
    return /* @__PURE__ */ Tt(function(a) {
      const c = (a == null ? void 0 : a[e]) || i;
      return p.useMemo(
        () => ({ [`__scope${e}`]: { ...a, [e]: c } }),
        [a, c]
      );
    }, "useScope");
  }, "createScope");
  return o.scopeName = e, [r, py(o, ...t)];
}
Tt(br, "createContextScope");
function py(...e) {
  const t = e[0];
  if (e.length === 1) return t;
  const n = /* @__PURE__ */ Tt(() => {
    const r = e.map((o) => ({
      useScope: o(),
      scopeName: o.scopeName
    }));
    return /* @__PURE__ */ Tt(function(i) {
      const l = r.reduce((a, { useScope: c, scopeName: u }) => {
        const f = c(i)[`__scope${u}`];
        return { ...a, ...f };
      }, {});
      return p.useMemo(() => ({ [`__scope${t.scopeName}`]: l }), [l]);
    }, "useComposedScopes");
  }, "createScope");
  return n.scopeName = t.scopeName, n;
}
Tt(py, "composeContextScopes");
var cC = Object.defineProperty, ph = (e, t) => cC(e, "name", { value: t, configurable: !0 });
function Ed(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
ph(Ed, "setRef");
function Hr(...e) {
  return (t) => {
    let n = !1;
    const r = e.map((o) => {
      const i = Ed(o, t);
      return !n && typeof i == "function" && (n = !0), i;
    });
    if (n)
      return () => {
        for (let o = 0; o < r.length; o++) {
          const i = r[o];
          typeof i == "function" ? i() : Ed(e[o], null);
        }
      };
  };
}
ph(Hr, "composeRefs");
function je(...e) {
  return p.useCallback(Hr(...e), e);
}
ph(je, "useComposedRefs");
var uC = Object.defineProperty, my = (e, t) => uC(e, "name", { value: t, configurable: !0 });
function dC(e) {
  return !(!e || {}.toString.call(e) !== "[object Function]");
}
my(dC, "isFunction");
function gy(e) {
  return typeof e == "object" && e !== null && "then" in e;
}
my(gy, "isPromiseLike");
var fC = Object.defineProperty, vy = (e, t) => fC(e, "name", { value: t, configurable: !0 }), _m = mn[" use ".trim().toString()], hC = Symbol.for("react.lazy");
function mh(e) {
  return e != null && typeof e == "object" && "$$typeof" in e && e.$$typeof === hC && "_payload" in e && gy(e._payload);
}
vy(mh, "isLazyComponent");
function xy(e) {
  let t = e;
  for (; mh(t) && typeof _m == "function"; )
    t = _m(t._payload);
  return t;
}
vy(xy, "useUnwrappedLazy");
var pC = Object.defineProperty, gn = (e, t) => pC(e, "name", { value: t, configurable: !0 }), Im = mn[" use ".trim().toString()];
// @__NO_SIDE_EFFECTS__
function In(e) {
  const t = p.forwardRef((n, r) => {
    let { children: o, ...i } = n, l = null, a = !1;
    const c = [];
    o = xy(o), p.Children.forEach(o, (m) => {
      var d;
      if (jy(m)) {
        a = !0;
        const v = m;
        let y = "child" in v.props ? v.props.child : v.props.children;
        for (; mh(y) && typeof Im == "function"; )
          y = Im(y._payload);
        l = gC(v, y), c.push((d = l == null ? void 0 : l.props) == null ? void 0 : d.children);
      } else
        c.push(m);
    }), l ? l = p.cloneElement(l, void 0, c) : (
      // A `Slottable` was found but it didn't resolve to a single element (e.g.
      // it wrapped multiple elements, text, or a render-prop `child` that
      // wasn't an element). Don't fall back to treating the `Slottable` wrapper
      // itself as the slot target — throw a descriptive error below instead.
      !a && p.Children.count(o) === 1 && p.isValidElement(o) && (l = o)
    );
    const u = l ? Sy(l) : void 0, h = je(r, u);
    if (!l) {
      if (o || o === 0)
        throw new Error(
          a ? xC(e) : vC(e)
        );
      return o;
    }
    const f = wy(i, l.props ?? {});
    return l.type !== p.Fragment && (f.ref = r ? h : u), p.cloneElement(l, f);
  });
  return t.displayName = `${e}.Slot`, t;
}
gn(In, "createSlot");
var yy = Symbol.for("radix.slottable");
// @__NO_SIDE_EFFECTS__
function mC(e) {
  const t = /* @__PURE__ */ gn((n) => "child" in n ? n.children(n.child) : n.children, "Slottable");
  return t.displayName = `${e}.Slottable`, t.__radixId = yy, t;
}
gn(mC, "createSlottable");
var gC = /* @__PURE__ */ gn((e, t) => "child" in e.props ? p.isValidElement(t) ? p.cloneElement(t, void 0, e.props.children(t.props.children)) : null : p.isValidElement(t) ? t : null, "getSlottableElementFromSlottable");
function wy(e, t) {
  const n = { ...t };
  for (const r in t) {
    const o = e[r], i = t[r];
    /^on[A-Z]/.test(r) ? o && i ? n[r] = (...a) => {
      const c = i(...a);
      return o(...a), c;
    } : o && (n[r] = o) : r === "style" ? n[r] = { ...o, ...i } : r === "className" ? n[r] = [o, i].filter(Boolean).join(" ") : r === "aria-describedby" && (n[r] = by(i, o));
  }
  return { ...e, ...n };
}
gn(wy, "mergeProps");
function Sy(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
gn(Sy, "getElementRef");
function jy(e) {
  return p.isValidElement(e) && typeof e.type == "function" && "__radixId" in e.type && e.type.__radixId === yy;
}
gn(jy, "isSlottable");
function by(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
gn(by, "concatAriaDescribedby");
var vC = /* @__PURE__ */ gn((e) => `${e} failed to slot onto its children. Expected a single React element child or \`Slottable\`.`, "createSlotError"), xC = /* @__PURE__ */ gn((e) => `${e} failed to slot onto its \`Slottable\`. Expected \`Slottable\` to receive a single React element child.`, "createSlottableError"), Be = globalThis != null && globalThis.document ? p.useLayoutEffect : () => {
}, yC = Object.defineProperty, Ae = (e, t) => yC(e, "name", { value: t, configurable: !0 });
// @__NO_SIDE_EFFECTS__
function Cy(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ br(t), [o, i] = n(
    t,
    { collectionRef: { current: null }, itemMap: /* @__PURE__ */ new Map() }
  ), l = /* @__PURE__ */ Ae((y) => {
    const { scope: j, children: x } = y, g = p.useRef(null), w = p.useRef(/* @__PURE__ */ new Map()).current;
    return /* @__PURE__ */ s.jsx(o, { scope: j, itemMap: w, collectionRef: g, children: x });
  }, "CollectionProvider");
  l.displayName = t;
  const a = e + "CollectionSlot", c = /* @__PURE__ */ In(a), u = p.forwardRef(
    (y, j) => {
      const { scope: x, children: g } = y, w = i(a, x), b = je(j, w.collectionRef);
      return /* @__PURE__ */ s.jsx(c, { ref: b, children: g });
    }
  );
  u.displayName = a;
  const h = e + "CollectionItemSlot", f = "data-radix-collection-item", m = /* @__PURE__ */ In(h), d = p.forwardRef(
    (y, j) => {
      const { scope: x, children: g, ...w } = y, b = p.useRef(null), C = je(j, b), E = i(h, x);
      return p.useEffect(() => (E.itemMap.set(b, { ref: b, ...w }), () => void E.itemMap.delete(b))), /* @__PURE__ */ s.jsx(m, { [f]: "", ref: C, children: g });
    }
  );
  d.displayName = h;
  function v(y) {
    const j = i(e + "CollectionConsumer", y);
    return p.useCallback(() => {
      const g = j.collectionRef.current;
      if (!g) return [];
      const w = Array.from(g.querySelectorAll(`[${f}]`));
      return Array.from(j.itemMap.values()).sort(
        (E, k) => w.indexOf(E.ref.current) - w.indexOf(k.ref.current)
      );
    }, [j.collectionRef, j.itemMap]);
  }
  return Ae(v, "useCollection"), [
    { Provider: l, Slot: u, ItemSlot: d },
    v,
    r
  ];
}
Ae(Cy, "createCollection");
var Tm = /* @__PURE__ */ new WeakMap(), Ie, wt, el = (wt = class extends Map {
  constructor(n) {
    super(n);
    Sp(this, Ie);
    wc(this, Ie, [...super.keys()]), Tm.set(this, !0);
  }
  set(n, r) {
    return Tm.get(this) && !this.has(n) && Ue(this, Ie).push(n), super.set(n, r), this;
  }
  /**
   * Sets a key-value pair so that it ends up at the given index.
   * - Existing keys are moved
   * - Negative indices count from the end of the resulting dictionary, so
   *   inserting at -1 makes the item the last one, -2 the second to last, etc.
   * - Out-of-range indices are clamped
   */
  insert(n, r, o) {
    const i = this.has(r), l = i ? this.size : this.size + 1, a = gh(n), c = a >= 0 ? Math.min(a, l - 1) : Math.max(l + a, 0);
    if (i ? Ue(this, Ie).indexOf(r) === c : c === this.size)
      return this.set(r, o), this;
    const u = Ue(this, Ie).filter((f) => f !== r);
    u.splice(c, 0, r);
    const h = u.map((f) => [
      f,
      f === r ? o : this.get(f)
    ]);
    this.clear();
    for (const [f, m] of h)
      this.set(f, m);
    return this;
  }
  with(n, r, o) {
    const i = new wt(this);
    return i.insert(n, r, o), i;
  }
  before(n) {
    const r = Ue(this, Ie).indexOf(n) - 1;
    if (!(r < 0))
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position before the given key.
   */
  setBefore(n, r, o) {
    const i = Ue(this, Ie).indexOf(n);
    if (i === -1)
      return this;
    const l = Ue(this, Ie).indexOf(r), a = l !== -1 && l < i ? i - 1 : i;
    return this.insert(a, r, o);
  }
  after(n) {
    let r = Ue(this, Ie).indexOf(n);
    if (r = r === -1 || r === this.size - 1 ? -1 : r + 1, r !== -1)
      return this.entryAt(r);
  }
  /**
   * Sets a new key-value pair at the position after the given key.
   */
  setAfter(n, r, o) {
    const i = Ue(this, Ie).indexOf(n);
    if (i === -1)
      return this;
    const l = Ue(this, Ie).indexOf(r), a = l !== -1 && l <= i ? i : i + 1;
    return this.insert(a, r, o);
  }
  first() {
    return this.entryAt(0);
  }
  last() {
    return this.entryAt(-1);
  }
  clear() {
    return wc(this, Ie, []), super.clear();
  }
  delete(n) {
    const r = super.delete(n);
    return r && Ue(this, Ie).splice(Ue(this, Ie).indexOf(n), 1), r;
  }
  deleteAt(n) {
    const r = this.keyAt(n);
    return r !== void 0 ? this.delete(r) : !1;
  }
  at(n) {
    const r = _l(Ue(this, Ie), n);
    if (r !== void 0)
      return this.get(r);
  }
  entryAt(n) {
    const r = _l(Ue(this, Ie), n);
    if (r !== void 0)
      return [r, this.get(r)];
  }
  indexOf(n) {
    return Ue(this, Ie).indexOf(n);
  }
  keyAt(n) {
    return _l(Ue(this, Ie), n);
  }
  from(n, r) {
    const o = this.indexOf(n);
    if (o === -1)
      return;
    let i = o + r;
    return i < 0 && (i = 0), i >= this.size && (i = this.size - 1), this.at(i);
  }
  keyFrom(n, r) {
    const o = this.indexOf(n);
    if (o === -1)
      return;
    let i = o + r;
    return i < 0 && (i = 0), i >= this.size && (i = this.size - 1), this.keyAt(i);
  }
  find(n, r) {
    let o = 0;
    for (const i of this) {
      if (Reflect.apply(n, r, [i, o, this]))
        return i;
      o++;
    }
  }
  findIndex(n, r) {
    let o = 0;
    for (const i of this) {
      if (Reflect.apply(n, r, [i, o, this]))
        return o;
      o++;
    }
    return -1;
  }
  filter(n, r) {
    const o = [];
    let i = 0;
    for (const l of this)
      Reflect.apply(n, r, [l, i, this]) && o.push(l), i++;
    return new wt(o);
  }
  map(n, r) {
    const o = [];
    let i = 0;
    for (const l of this)
      o.push([l[0], Reflect.apply(n, r, [l, i, this])]), i++;
    return new wt(o);
  }
  reduce(...n) {
    const [r, o] = n, i = n.length > 1;
    if (!i && this.size === 0)
      throw new TypeError("Reduce of empty OrderedDict with no initial value");
    let l = 0, a = o;
    for (const c of this)
      l === 0 && !i ? a = c : a = Reflect.apply(r, this, [a, c, l, this]), l++;
    return a;
  }
  reduceRight(...n) {
    const [r, o] = n, i = n.length > 1;
    if (!i && this.size === 0)
      throw new TypeError("Reduce of empty OrderedDict with no initial value");
    let l = o;
    for (let a = this.size - 1; a >= 0; a--) {
      const c = this.entryAt(a);
      a === this.size - 1 && !i ? l = c : l = Reflect.apply(r, this, [l, c, a, this]);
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
    for (const [o, i] of r)
      this.set(o, i);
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
      const o = this.keyAt(r), i = this.get(o);
      n.set(o, i);
    }
    return n;
  }
  toSpliced(...n) {
    const r = [...this.entries()];
    return r.splice(...n), new wt(r);
  }
  slice(n, r) {
    const o = new wt();
    for (const i of Ue(this, Ie).slice(n, r))
      o.set(i, this.get(i));
    return o;
  }
  every(n, r) {
    let o = 0;
    for (const i of this) {
      if (!Reflect.apply(n, r, [i, o, this]))
        return !1;
      o++;
    }
    return !0;
  }
  some(n, r) {
    let o = 0;
    for (const i of this) {
      if (Reflect.apply(n, r, [i, o, this]))
        return !0;
      o++;
    }
    return !1;
  }
}, Ie = new WeakMap(), Ae(wt, "OrderedDict"), wt);
function _l(e, t) {
  if ("at" in Array.prototype)
    return Array.prototype.at.call(e, t);
  const n = ky(e, t);
  return n === -1 ? void 0 : e[n];
}
Ae(_l, "at");
function ky(e, t) {
  const n = e.length, r = gh(t), o = r >= 0 ? r : n + r;
  return o < 0 || o >= n ? -1 : o;
}
Ae(ky, "toSafeIndex");
function gh(e) {
  return e !== e || e === 0 ? 0 : Math.trunc(e);
}
Ae(gh, "toSafeInteger");
// @__NO_SIDE_EFFECTS__
function wC(e) {
  const t = e + "CollectionProvider", [n, r] = /* @__PURE__ */ br(t), [o, i] = n(t);
  o.displayName = e + "CollectionStableContextProvider";
  const [l, a] = n(t);
  l.displayName = e + "CollectionStatefulContextProvider";
  const c = /* @__PURE__ */ Ae(({ state: E, ...k }) => E ? /* @__PURE__ */ s.jsx(h, { ...k, state: E }) : /* @__PURE__ */ s.jsx(u, { ...k }), "CollectionProvider");
  c.displayName = t;
  const u = /* @__PURE__ */ Ae((E) => {
    const k = g();
    return /* @__PURE__ */ s.jsx(h, { ...E, state: k });
  }, "CollectionInit");
  u.displayName = e + "CollectionInit";
  const h = /* @__PURE__ */ Ae((E) => {
    const { scope: k, children: S, state: M } = E, R = p.useRef(null), [D, z] = p.useState(
      null
    ), P = je(R, z), [N, _] = M, L = p.useRef(
      new el()
    ), O = p.useCallback(() => {
      const T = L.current;
      return Ry(T) || T.sort(Il), T;
    }, []);
    return p.useEffect(() => {
      if (!D)
        return;
      const T = Py(() => {
        _((A) => {
          const I = A.toSorted(Il);
          return I.some(([F], V) => A.keyAt(V) !== F) ? I : A;
        });
      });
      return T.observe(D, {
        childList: !0,
        subtree: !0
      }), () => {
        T.disconnect();
      };
    }, [D, _]), /* @__PURE__ */ s.jsx(
      o,
      {
        scope: k,
        collectionElementRef: P,
        collectionElementRefObject: R,
        getCollection: O,
        setCollection: _,
        registryRef: L,
        children: /* @__PURE__ */ s.jsx(
          l,
          {
            scope: k,
            collectionElement: D,
            collection: N,
            children: S
          }
        )
      }
    );
  }, "CollectionProviderImpl");
  h.displayName = e + "CollectionProviderImpl";
  const f = e + "CollectionSlot", m = /* @__PURE__ */ In(f), d = p.forwardRef(
    (E, k) => {
      const { scope: S, children: M } = E, R = i(f, S), D = je(k, R.collectionElementRef);
      return /* @__PURE__ */ s.jsx(m, { ref: D, children: M });
    }
  );
  d.displayName = f;
  const v = e + "CollectionItemSlot", y = "data-radix-collection-item", j = /* @__PURE__ */ In(v), x = p.forwardRef(
    (E, k) => {
      const { scope: S, children: M, ...R } = E, D = p.useRef(null), z = i(v, S), { setCollection: P, registryRef: N } = z, _ = p.useRef(R);
      Ey(_.current, R) || (_.current = R);
      const L = _.current, O = p.useCallback(
        (I) => {
          const $ = N.current;
          I ? $.set(I, {
            ..._.current,
            element: I
          }) : D.current && $.delete(D.current);
        },
        [N]
      ), T = je(k, O, D);
      Be(() => {
        const I = D.current, $ = N.current;
        I && $.has(I) && $.set(I, { ...L, element: I });
      }, [L, N]);
      const A = p.useRef(null);
      return p.useEffect(() => {
        const I = D.current, $ = A.current;
        (($ == null ? void 0 : $.element) ?? null) === I && (!I || ($ == null ? void 0 : $.itemData) === L) || (A.current = I ? { element: I, itemData: L } : null, P((F) => {
          const V = new el(F);
          return $ && $.element !== I && V.delete($.element), I && V.set(I, { ...L, element: I }), V.sort(Il);
        }));
      }), p.useEffect(() => () => {
        const I = A.current;
        A.current = null, I && P(($) => {
          if (!$.has(I.element))
            return $;
          const F = new el($);
          return F.delete(I.element), F;
        });
      }, [P]), /* @__PURE__ */ s.jsx(j, { [y]: "", ref: T, children: M });
    }
  );
  x.displayName = v;
  function g() {
    return p.useState(new el());
  }
  Ae(g, "useInitCollection");
  function w(E) {
    const { collection: k } = a(e + "CollectionConsumer", E);
    return k;
  }
  Ae(w, "useCollection");
  function b(E) {
    const { getCollection: k } = i(e + "CollectionConsumer", E);
    return k;
  }
  return Ae(b, "useGetCollection"), [
    { Provider: c, Slot: d, ItemSlot: x },
    {
      createCollectionScope: r,
      useCollection: w,
      useGetCollection: b,
      useInitCollection: g
    }
  ];
}
Ae(wC, "createCollection");
function Ey(e, t) {
  if (e === t) return !0;
  if (typeof e != "object" || typeof t != "object" || e == null || t == null) return !1;
  const n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (const o of n)
    if (!Object.prototype.hasOwnProperty.call(t, o) || e[o] !== t[o]) return !1;
  return !0;
}
Ae(Ey, "shallowEqual");
function Ny(e, t) {
  return !!(t.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_PRECEDING);
}
Ae(Ny, "isElementPreceding");
function Ry(e) {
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
Ae(Ry, "isInDocumentOrder");
function Il(e, t) {
  return !e[1].element || !t[1].element ? 0 : Ny(e[1].element, t[1].element) ? -1 : 1;
}
Ae(Il, "sortByDocumentPosition");
function Py(e) {
  return new MutationObserver((n) => {
    for (const r of n)
      if (r.type === "childList") {
        e();
        return;
      }
  });
}
Ae(Py, "getChildListObserver");
var SC = Object.defineProperty, jC = (e, t) => SC(e, "name", { value: t, configurable: !0 }), bC = {
  LTR: "ltr"
}, CC = p.createContext(void 0);
function _y(e) {
  const t = p.useContext(CC);
  return e || t || bC.LTR;
}
jC(_y, "useDirection");
var kC = Object.defineProperty, EC = (e, t) => kC(e, "name", { value: t, configurable: !0 }), NC = [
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
], ye = NC.reduce((e, t) => {
  const n = /* @__PURE__ */ In(`Primitive.${t}`), r = p.forwardRef((o, i) => {
    const { asChild: l, ...a } = o, c = l ? n : t;
    return typeof window < "u" && (window[Symbol.for("radix-ui")] = !0), /* @__PURE__ */ s.jsx(c, { ...a, ref: i });
  });
  return r.displayName = `Primitive.${t}`, { ...e, [t]: r };
}, {});
function Iy(e, t) {
  e && Mt.flushSync(() => e.dispatchEvent(t));
}
EC(Iy, "dispatchDiscreteCustomEvent");
var RC = Object.defineProperty, PC = (e, t) => RC(e, "name", { value: t, configurable: !0 }), Dm = mn[" useInsertionEffect ".trim().toString()];
function pn(e) {
  const t = p.useRef(e);
  return typeof Dm == "function" ? Dm(() => {
    t.current = e;
  }) : Be(() => {
    t.current = e;
  }), p.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
PC(pn, "useCallbackRef");
var _C = Object.defineProperty, ke = (e, t) => _C(e, "name", { value: t, configurable: !0 }), Nd = "dismissableLayer.update", IC = "dismissableLayer.pointerDownOutside", TC = "dismissableLayer.focusOutside", Mm, Ty = p.createContext({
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
}), Fm = p.createContext(null), vh = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ ke(function(t, n) {
    const {
      disableOutsidePointerEvents: r = !1,
      deferPointerDownOutside: o = !1,
      onEscapeKeyDown: i,
      onPointerDownOutside: l,
      onFocusOutside: a,
      onInteractOutside: c,
      onDismiss: u,
      ...h
    } = t, f = p.useContext(Ty), m = p.useContext(Fm), [d, v] = p.useState(null), y = p.useRef(null), j = (d == null ? void 0 : d.ownerDocument) ?? (globalThis == null ? void 0 : globalThis.document), [, x] = p.useState({}), g = je(n, v, y), w = Array.from(f.layers), b = Math.max(
      -1,
      ...Array.from(
        f.layersWithOutsidePointerEventsDisabled,
        (N) => w.indexOf(N)
      )
    ), C = d ? w.indexOf(d) : -1, E = f.layersWithOutsidePointerEventsDisabled.size > 0 || r, k = C >= b, S = p.useRef(!1), M = Oy(
      (N) => {
        l == null || l(N), c == null || c(N), N.defaultPrevented || u == null || u();
      },
      {
        ownerDocument: j,
        deferPointerDownOutside: o,
        isDeferredPointerDownOutsideRef: S,
        dismissableSurfaces: f.dismissableSurfaces,
        shouldHandlePointerDownOutside: p.useCallback(
          (N) => {
            if (!(N instanceof Node))
              return !1;
            const _ = [...f.branches].some(
              (L) => L.contains(N)
            );
            return k && !_;
          },
          [f.branches, k]
        )
      }
    ), R = p.useRef(!0);
    p.useEffect(() => {
      R.current = !0;
      const N = window.setTimeout(() => {
        R.current = !1;
      }, 0);
      return () => window.clearTimeout(N);
    }, []);
    const D = Ly((N) => {
      if (o && S.current)
        return;
      const _ = N.target;
      [...f.branches].some((O) => O.contains(_)) || R.current && My(f.parentLayerRefs, m, _) || (a == null || a(N), c == null || c(N), N.defaultPrevented || u == null || u());
    }, j), z = d ? C === w.length - 1 : !1, P = pn((N) => {
      N.key === "Escape" && (N.isComposing || N.keyCode === 229 || (i == null || i(N), !N.defaultPrevented && u && (N.preventDefault(), u())));
    });
    return p.useEffect(() => {
      if (z)
        return j.addEventListener("keydown", P, { capture: !0 }), () => j.removeEventListener("keydown", P, { capture: !0 });
    }, [j, z, P]), p.useEffect(() => {
      if (d)
        return r && (f.layersWithOutsidePointerEventsDisabled.size === 0 && (Mm = j.body.style.pointerEvents, j.body.style.pointerEvents = "none"), f.layersWithOutsidePointerEventsDisabled.add(d)), Dy(f, d, m), Rd(), () => {
          r && (f.layersWithOutsidePointerEventsDisabled.delete(d), f.layersWithOutsidePointerEventsDisabled.size === 0 && (j.body.style.pointerEvents = Mm));
        };
    }, [d, j, r, f, m]), p.useEffect(() => () => {
      d && (f.layers.delete(d), f.layersWithOutsidePointerEventsDisabled.delete(d), f.parentLayerRefs.delete(d), Rd());
    }, [d, f]), p.useEffect(() => {
      const N = /* @__PURE__ */ ke(() => x({}), "handleUpdate");
      return document.addEventListener(Nd, N), () => document.removeEventListener(Nd, N);
    }, []), /* @__PURE__ */ s.jsx(Fm.Provider, { value: y, children: /* @__PURE__ */ s.jsx(
      ye.div,
      {
        ...h,
        ref: g,
        style: {
          pointerEvents: E ? k ? "auto" : "none" : void 0,
          ...t.style
        },
        onFocusCapture: xe(t.onFocusCapture, D.onFocusCapture),
        onBlurCapture: xe(t.onBlurCapture, D.onBlurCapture),
        onPointerDownCapture: xe(
          t.onPointerDownCapture,
          M.onPointerDownCapture
        )
      }
    ) });
  }, "DismissableLayer")
);
function Dy(e, t, n) {
  if (n && e.parentLayerRefs.set(t, n), e.layers.has(t))
    return;
  const r = [...e.layers], o = r.findIndex(
    (i) => Fy(e.parentLayerRefs, i, t)
  );
  if (o === -1) {
    e.layers.add(t);
    return;
  }
  r.splice(o, 0, t), e.layers.clear();
  for (const i of r)
    e.layers.add(i);
}
ke(Dy, "addLayer");
function My(e, t, n) {
  var o;
  let r = t == null ? void 0 : t.current;
  for (; r; ) {
    if (r.contains(n))
      return !0;
    r = (o = e.get(r)) == null ? void 0 : o.current;
  }
  return !1;
}
ke(My, "isInsideAncestorLayer");
function Fy(e, t, n) {
  var o, i;
  let r = (o = e.get(t)) == null ? void 0 : o.current;
  for (; r; ) {
    if (r === n)
      return !0;
    r = (i = e.get(r)) == null ? void 0 : i.current;
  }
  return !1;
}
ke(Fy, "isNestedLayer");
var Am = /* @__PURE__ */ ke(() => {
}, "NOOP_CLICK_LISTENER_FOR_IOS_SAFARI_TAPS");
function Ay() {
  const e = p.useContext(Ty), [t, n] = p.useState(null);
  return p.useEffect(() => {
    if (t)
      return e.dismissableSurfaces.add(t), t.addEventListener("click", Am), () => {
        e.dismissableSurfaces.delete(t), t.removeEventListener("click", Am);
      };
  }, [t, e.dismissableSurfaces]), n;
}
ke(Ay, "useDismissableLayerSurface");
var DC = /* @__PURE__ */ ke(() => !0, "IS_TRUE");
function Oy(e, t) {
  const {
    ownerDocument: n = globalThis == null ? void 0 : globalThis.document,
    deferPointerDownOutside: r = !1,
    isDeferredPointerDownOutsideRef: o,
    dismissableSurfaces: i,
    shouldHandlePointerDownOutside: l = DC
  } = t, a = pn(e), c = p.useRef(!1), u = p.useRef(!1), h = p.useRef(/* @__PURE__ */ new Map()), f = p.useRef((m) => {
  });
  return p.useEffect(() => {
    let m = !0;
    const d = /* @__PURE__ */ new Set();
    function v() {
      u.current = !1, o.current = !1, h.current.clear();
    }
    ke(v, "resetOutsideInteraction");
    function y() {
      return Array.from(h.current.values()).some(Boolean);
    }
    ke(y, "isOutsideInteractionIntercepted");
    function j(C) {
      if (!u.current)
        return;
      const E = C.target;
      if (E instanceof Node && [...i].some((S) => S.contains(E)) || h.current.set(C.type, !0), C.type === "click") {
        const S = window.setTimeout(() => {
          d.delete(S), u.current && f.current(C);
        }, 0);
        d.add(S);
      }
    }
    ke(j, "handleInteractionCapture");
    function x(C) {
      u.current && h.current.set(C.type, !1);
    }
    ke(x, "handleInteractionBubble");
    const g = /* @__PURE__ */ ke((C) => {
      if (C.target && !c.current) {
        let E = function() {
          n.removeEventListener("click", f.current);
          const S = y();
          v(), S || xh(
            IC,
            a,
            k,
            { discrete: !0 }
          );
        };
        if (ke(E, "handleAndDispatchPointerDownOutsideEvent"), !l(C.target)) {
          n.removeEventListener("click", f.current), v(), c.current = !1;
          return;
        }
        const k = { originalEvent: C };
        u.current = !0, o.current = r && C.button === 0, h.current.clear(), !r || C.button !== 0 ? E() : (n.removeEventListener("click", f.current), f.current = (S) => {
          if (S.isTrusted) {
            E();
            return;
          }
          queueMicrotask(() => {
            m && u.current && E();
          });
        }, n.addEventListener("click", f.current, { once: !0 }));
      } else
        n.removeEventListener("click", f.current), v();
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
      n.addEventListener(C, j, !0), n.addEventListener(C, x);
    const b = window.setTimeout(() => {
      d.delete(b), n.addEventListener("pointerdown", g);
    }, 0);
    return d.add(b), () => {
      m = !1, v();
      for (const C of d)
        window.clearTimeout(C);
      n.removeEventListener("pointerdown", g), n.removeEventListener("click", f.current);
      for (const C of w)
        n.removeEventListener(C, j, !0), n.removeEventListener(C, x);
    };
  }, [
    n,
    a,
    r,
    o,
    i,
    l
  ]), {
    // ensures we check React component tree (not just DOM tree)
    onPointerDownCapture: /* @__PURE__ */ ke(() => c.current = !0, "onPointerDownCapture")
  };
}
ke(Oy, "usePointerDownOutside");
function Ly(e, t = globalThis == null ? void 0 : globalThis.document) {
  const n = pn(e), r = p.useRef(!1), o = p.useRef(null);
  return p.useEffect(() => {
    const i = t.defaultView;
    let l;
    const a = /* @__PURE__ */ ke((h) => {
      h.target && !r.current && h.target !== o.current && xh(TC, n, { originalEvent: h }, {
        discrete: !1
      });
    }, "handleFocus");
    if (t.addEventListener("focusin", a), !i)
      return () => {
        t.removeEventListener("focusin", a), o.current = null;
      };
    const c = /* @__PURE__ */ ke(() => {
      l !== void 0 && (i.clearTimeout(l), l = void 0), o.current = t.activeElement;
    }, "handleWindowBlur"), u = /* @__PURE__ */ ke(() => {
      l !== void 0 && i.clearTimeout(l), l = i.setTimeout(() => {
        o.current = null, l = void 0;
      }, 0);
    }, "handleWindowFocus");
    return i.addEventListener("blur", c), i.addEventListener("focus", u), () => {
      t.removeEventListener("focusin", a), i.removeEventListener("blur", c), i.removeEventListener("focus", u), l !== void 0 && i.clearTimeout(l), o.current = null;
    };
  }, [t, n]), {
    onFocusCapture: /* @__PURE__ */ ke(() => r.current = !0, "onFocusCapture"),
    onBlurCapture: /* @__PURE__ */ ke(() => r.current = !1, "onBlurCapture")
  };
}
ke(Ly, "useFocusOutside");
function Rd() {
  const e = new CustomEvent(Nd);
  document.dispatchEvent(e);
}
ke(Rd, "dispatchUpdate");
function xh(e, t, n, { discrete: r }) {
  const o = n.originalEvent.target, i = new CustomEvent(e, { bubbles: !1, cancelable: !0, detail: n });
  t && o.addEventListener(e, t, { once: !0 }), r ? Iy(o, i) : o.dispatchEvent(i);
}
ke(xh, "handleAndDispatchCustomEvent");
var MC = Object.defineProperty, yh = (e, t) => MC(e, "name", { value: t, configurable: !0 }), tl = 0, sn = null;
function FC(e) {
  return Ei(), e.children;
}
yh(FC, "FocusGuards");
function Ei() {
  p.useEffect(() => {
    sn || (sn = { start: Pd(), end: Pd() });
    const { start: e, end: t } = sn;
    return document.body.firstElementChild !== e && document.body.insertAdjacentElement("afterbegin", e), document.body.lastElementChild !== t && document.body.insertAdjacentElement("beforeend", t), tl++, () => {
      tl === 1 && (sn == null || sn.start.remove(), sn == null || sn.end.remove(), sn = null), tl = Math.max(0, tl - 1);
    };
  }, []);
}
yh(Ei, "useFocusGuards");
function Pd() {
  const e = document.createElement("span");
  return e.setAttribute("data-radix-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
yh(Pd, "createFocusGuard");
var AC = Object.defineProperty, ve = (e, t) => AC(e, "name", { value: t, configurable: !0 }), Kc = "focusScope.autoFocusOnMount", Xc = "focusScope.autoFocusOnUnmount", Om = { bubbles: !1, cancelable: !0 }, _d = p.createContext(null);
_d.displayName = "ParentFocusScopeContext";
var wh = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ ve(function(t, n) {
    const {
      loop: r = !1,
      trapped: o = !1,
      branches: i,
      onMountAutoFocus: l,
      onUnmountAutoFocus: a,
      ...c
    } = t, [u, h] = p.useState(null), f = pn(l), m = pn(a), d = p.useRef(null), v = je(n, h), y = p.useRef(i);
    p.useEffect(() => {
      y.current = i;
    });
    const j = p.useCallback(
      (C) => {
        if (!C)
          return !1;
        if (u != null && u.contains(C))
          return !0;
        const E = y.current;
        return E ? E.some((k) => k.contains(C)) : !1;
      },
      [u]
    ), x = p.useRef({
      paused: !1,
      pause() {
        this.paused = !0;
      },
      resume() {
        this.paused = !1;
      }
    }).current, g = p.useContext(_d), w = p.useRef({
      isMounted: !1,
      pendingNestedMounts: /* @__PURE__ */ new Set()
    }).current;
    p.useEffect(() => {
      if (!o)
        return;
      let C = !1;
      function E() {
        if (!C) {
          C = !0;
          try {
            Yn(d.current, { select: !0 });
          } finally {
            C = !1;
          }
        }
      }
      ve(E, "restoreFocus");
      function k(D) {
        if (x.paused || !u)
          return;
        const z = D.target;
        j(z) ? d.current = z : E();
      }
      ve(k, "handleFocusIn");
      function S(D) {
        if (x.paused || !u)
          return;
        const z = D.relatedTarget;
        z !== null && (j(z) || E());
      }
      ve(S, "handleFocusOut");
      function M(D) {
        if (document.activeElement === document.body && !j(d.current)) {
          for (const P of D)
            if (P.removedNodes.length > 0) {
              Yn(u);
              return;
            }
        }
      }
      ve(M, "handleMutations"), document.addEventListener("focusin", k), document.addEventListener("focusout", S);
      const R = new MutationObserver(M);
      return u && R.observe(u, { childList: !0, subtree: !0 }), () => {
        document.removeEventListener("focusin", k), document.removeEventListener("focusout", S), R.disconnect();
      };
    }, [o, u, x.paused, j]), p.useEffect(() => {
      let C;
      function E(S) {
        const M = S ? S.focusedElementBeforeMount : document.activeElement;
        u && (C = k(u, M, !!S)), w.isMounted = !0;
        for (const R of w.pendingNestedMounts)
          R({ focusedElementBeforeMount: M });
        w.pendingNestedMounts.clear();
      }
      ve(E, "mount");
      function k(S, M, R) {
        nl.add(x);
        const D = document.activeElement, z = S.contains(M), P = S.contains(D) ? M : D;
        if (!z) {
          const L = new CustomEvent(Kc, Om);
          S.addEventListener(Kc, f), S.dispatchEvent(L), L.defaultPrevented || (Vy(Gy(bh(S)), { select: !0 }), document.activeElement === D && !S.contains(D) && Yn(S));
        }
        const N = S.ownerDocument;
        let _;
        if (R && !j(N.activeElement)) {
          nl.remove(x), x.pause();
          const L = /* @__PURE__ */ ve(() => {
            _ == null || _(), x.resume(), nl.add(x);
          }, "activate"), O = /* @__PURE__ */ ve((A) => {
            j(A.relatedTarget) && L();
          }, "handleFocusOut"), T = /* @__PURE__ */ ve((A) => {
            j(A.target) && L();
          }, "handleFocusIn");
          N.addEventListener("focusout", O, { capture: !0 }), N.addEventListener("focusin", T, { capture: !0 }), _ = /* @__PURE__ */ ve(() => {
            N.removeEventListener("focusout", O, { capture: !0 }), N.removeEventListener("focusin", T, { capture: !0 }), _ = void 0;
          }, "stopWaitingForFocus");
        }
        return () => {
          _ == null || _(), S.removeEventListener(Kc, f);
          const L = CustomEvent;
          setTimeout(() => {
            const O = new L(Xc, Om);
            S.addEventListener(Xc, m), S.dispatchEvent(O), O.defaultPrevented || Yn(P ?? N.body, { select: !0 }), S.removeEventListener(Xc, m), nl.remove(x);
          }, 0);
        };
      }
      return ve(k, "mountFocusScope"), g && !g.isMounted ? g.pendingNestedMounts.add(E) : E(), () => {
        g == null || g.pendingNestedMounts.delete(E), w.isMounted = !1, C == null || C();
      };
    }, [
      u,
      f,
      m,
      x,
      w,
      g,
      j
    ]);
    const b = p.useCallback(
      (C) => {
        if (!r && !o || x.paused || C.nativeEvent.isComposing || C.keyCode === 229)
          return;
        const E = C.key === "Tab" && !C.altKey && !C.ctrlKey && !C.metaKey, k = document.activeElement;
        if (E && k) {
          const S = C.currentTarget, [M, R] = By(S);
          M && R ? !C.shiftKey && k === R ? (C.preventDefault(), r && Yn(M, { select: !0 })) : C.shiftKey && k === M && (C.preventDefault(), r && Yn(R, { select: !0 })) : k === S && C.preventDefault();
        }
      },
      [r, o, x.paused]
    );
    return /* @__PURE__ */ s.jsx(_d.Provider, { value: w, children: /* @__PURE__ */ s.jsx(ye.div, { tabIndex: -1, ...c, ref: v, onKeyDown: b }) });
  }, "FocusScope")
), zy = p.createContext(null);
function Sh({ registry: e, children: t }) {
  return e ? /* @__PURE__ */ s.jsx(zy.Provider, { value: e, children: t }) : t;
}
ve(Sh, "FocusScopeBranchProvider");
function jh() {
  const [e, t] = p.useState([]), n = p.useMemo(
    () => ({
      add: /* @__PURE__ */ ve((r) => t((o) => o.includes(r) ? o : [...o, r]), "add"),
      remove: /* @__PURE__ */ ve((r) => t((o) => o.filter((i) => i !== r)), "remove")
    }),
    []
  );
  return { nodes: e, registry: n };
}
ve(jh, "useFocusScopeBranchRegistry");
function $y(e) {
  const t = p.useContext(zy);
  p.useEffect(() => {
    if (!(!e || !t))
      return t.add(e), () => t.remove(e);
  }, [e, t]);
}
ve($y, "useFocusScopeBranch");
function Vy(e, { select: t = !1 } = {}) {
  const n = document.activeElement;
  for (const r of e)
    if (Yn(r, { select: t }), document.activeElement !== n) return;
}
ve(Vy, "focusFirst");
function By(e) {
  const t = bh(e), n = Id(t, e), r = Id(t.reverse(), e);
  return [n, r];
}
ve(By, "getTabbableEdges");
function bh(e) {
  const t = [], r = e.ownerDocument.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, {
    acceptNode: /* @__PURE__ */ ve((o) => {
      const i = o.tagName === "INPUT" && o.type === "hidden";
      return o.disabled || o.hidden || i ? NodeFilter.FILTER_SKIP : o.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
    }, "acceptNode")
  });
  for (; r.nextNode(); )
    t.push(r.currentNode);
  return t;
}
ve(bh, "getTabbableCandidates");
function Id(e, t) {
  const n = typeof t.checkVisibility == "function" && t.checkVisibility({ checkVisibilityCSS: !0 });
  for (const r of e)
    if (!(n ? !r.checkVisibility({ checkVisibilityCSS: !0 }) : Wy(r, { upTo: t })))
      return r;
}
ve(Id, "findVisible");
function Wy(e, { upTo: t }) {
  if (getComputedStyle(e).visibility === "hidden") return !0;
  for (; e; ) {
    if (t !== void 0 && e === t) return !1;
    if (getComputedStyle(e).display === "none") return !0;
    e = e.parentElement;
  }
  return !1;
}
ve(Wy, "isHidden");
function Hy(e) {
  return e.tagName === "INPUT" && typeof e.select == "function";
}
ve(Hy, "isSelectableInput");
function Yn(e, { select: t = !1 } = {}) {
  if (e && e.focus) {
    const r = (e.ownerDocument ?? document).activeElement;
    e.focus({ preventScroll: !0 }), e !== r && Hy(e) && t && e.select();
  }
}
ve(Yn, "focus");
var nl = Uy();
function Uy() {
  let e = [];
  return {
    add(t) {
      const n = e[0];
      t !== n && (n == null || n.pause()), e = Td(e, t), e.unshift(t);
    },
    remove(t) {
      var n;
      e = Td(e, t), (n = e[0]) == null || n.resume();
    }
  };
}
ve(Uy, "createFocusScopesStack");
function Td(e, t) {
  const n = [...e], r = n.indexOf(t);
  return r !== -1 && n.splice(r, 1), n;
}
ve(Td, "arrayRemove");
function Gy(e) {
  return e.filter((t) => t.tagName !== "A");
}
ve(Gy, "removeLinks");
var OC = Object.defineProperty, Ky = (e, t) => OC(e, "name", { value: t, configurable: !0 }), Xy = mn[" useId ".trim().toString()], LC = 0;
function Yy(e) {
  const t = Xy();
  return e || `radix-${t}`;
}
Ky(Yy, "useIdModern");
function qy(e) {
  const [t, n] = p.useState(void 0);
  return Be(() => {
    e || n((r) => r ?? String(LC++));
  }, [e]), e || (t ? `radix-${t}` : "");
}
Ky(qy, "useIdLegacy");
var pt = typeof Xy == "function" ? Yy : qy;
const zC = ["top", "right", "bottom", "left"], Ur = Math.min, dr = Math.max, pa = Math.round, rl = Math.floor, fr = (e) => ({
  x: e,
  y: e
}), $C = {
  left: "right",
  right: "left",
  bottom: "top",
  top: "bottom"
};
function Ch(e, t, n) {
  return dr(e, Ur(t, n));
}
function Tn(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Gr(e) {
  return e.split("-")[0];
}
function ts(e) {
  return e.split("-")[1];
}
function kh(e) {
  return e === "x" ? "y" : "x";
}
function ma(e) {
  return e === "y" ? "height" : "width";
}
function Xt(e) {
  const t = e[0];
  return t === "t" || t === "b" ? "y" : "x";
}
function Eh(e) {
  return kh(Xt(e));
}
function VC(e, t, n) {
  n === void 0 && (n = !1);
  const r = ts(e), o = Eh(e), i = ma(o);
  let l = o === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
  return t.reference[i] > t.floating[i] && (l = ga(l)), [l, ga(l)];
}
function BC(e) {
  const t = ga(e);
  return [Dd(e), t, Dd(t)];
}
function Dd(e) {
  return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
function WC(e, t, n) {
  return Xt(e) === "y" ? t !== !!n ? ["left", "right"] : ["right", "left"] : t ? ["top", "bottom"] : ["bottom", "top"];
}
function HC(e, t, n, r) {
  const o = ts(e);
  let i = WC(e, n === "start", r);
  return o && (i = i.map((l) => l + "-" + o), t && (i = i.concat(i.map(Dd)))), i;
}
function ga(e) {
  const t = Gr(e);
  return $C[t] + e.slice(t.length);
}
function UC(e) {
  var t, n, r, o;
  return {
    top: (t = e.top) != null ? t : 0,
    right: (n = e.right) != null ? n : 0,
    bottom: (r = e.bottom) != null ? r : 0,
    left: (o = e.left) != null ? o : 0
  };
}
function Qy(e) {
  return typeof e != "number" ? UC(e) : {
    top: e,
    right: e,
    bottom: e,
    left: e
  };
}
function va(e) {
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
function Lm(e, t, n) {
  let {
    reference: r,
    floating: o
  } = e;
  const i = Xt(t), l = Eh(t), a = ma(i), c = ma(l), u = Gr(t), h = ts(t), f = r[c] / 2 - o[c] / 2;
  return {
    [i]: u === "top" || u === "left" ? r[i] - o[a] : r[i] + r[a],
    [l]: r[l] + r[c] / 2 - o[c] / 2 + (h ? f * (h === "end" ? 1 : -1) * (n && i === "y" ? -1 : 1) : 0)
  };
}
async function GC(e, t) {
  var n;
  t === void 0 && (t = {});
  const {
    x: r,
    y: o,
    platform: i,
    rects: l,
    elements: a,
    strategy: c
  } = e, {
    boundary: u = "clippingAncestors",
    rootBoundary: h = "viewport",
    elementContext: f = "floating",
    altBoundary: m = !1,
    padding: d = 0
  } = Tn(t, e), v = Qy(d), j = a[m ? f === "floating" ? "reference" : "floating" : f], x = va(await i.getClippingRect({
    element: (n = await (i.isElement == null ? void 0 : i.isElement(j))) == null || n ? j : j.contextElement || await (i.getDocumentElement == null ? void 0 : i.getDocumentElement(a.floating)),
    boundary: u,
    rootBoundary: h,
    strategy: c
  })), g = f === "floating" ? {
    x: r,
    y: o,
    width: l.floating.width,
    height: l.floating.height
  } : l.reference, w = await (i.getOffsetParent == null ? void 0 : i.getOffsetParent(a.floating)), b = va(i.convertOffsetParentRelativeRectToViewportRelativeRect ? await i.convertOffsetParentRelativeRectToViewportRelativeRect({
    elements: a,
    rect: g,
    offsetParent: w,
    strategy: c
  }) : g), C = g.width ? b.width / g.width : 0, E = g.height ? b.height / g.height : 0, k = await (i.isElement == null ? void 0 : i.isElement(w)) && await (i.getScale == null ? void 0 : i.getScale(w)) || {
    x: C || E || 1,
    y: E || C || 1
  };
  return {
    top: (x.top - b.top + v.top) / k.y,
    bottom: (b.bottom - x.bottom + v.bottom) / k.y,
    left: (x.left - b.left + v.left) / k.x,
    right: (b.right - x.right + v.right) / k.x
  };
}
const KC = 50, XC = async (e, t, n) => {
  const {
    placement: r = "bottom",
    strategy: o = "absolute",
    middleware: i = [],
    platform: l
  } = n, a = l.detectOverflow ? l : {
    ...l,
    detectOverflow: GC
  }, c = await (l.isRTL == null ? void 0 : l.isRTL(t));
  let u = await l.getElementRects({
    reference: e,
    floating: t,
    strategy: o
  }), {
    x: h,
    y: f
  } = Lm(u, r, c), m = r, d = 0;
  const v = {};
  for (let y = 0; y < i.length; y++) {
    const j = i[y];
    if (!j)
      continue;
    const {
      name: x,
      fn: g
    } = j, {
      x: w,
      y: b,
      data: C,
      reset: E
    } = await g({
      x: h,
      y: f,
      initialPlacement: r,
      placement: m,
      strategy: o,
      middlewareData: v,
      rects: u,
      platform: a,
      elements: {
        reference: e,
        floating: t
      }
    });
    h = w ?? h, f = b ?? f, v[x] = {
      ...v[x],
      ...C
    }, E && d < KC && (d++, typeof E == "object" && (E.placement && (m = E.placement), E.rects && (u = E.rects === !0 ? await l.getElementRects({
      reference: e,
      floating: t,
      strategy: o
    }) : E.rects), {
      x: h,
      y: f
    } = Lm(u, m, c)), y = -1);
  }
  return {
    x: h,
    y: f,
    placement: m,
    strategy: o,
    middlewareData: v
  };
}, YC = (e) => ({
  name: "arrow",
  options: e,
  async fn(t) {
    const {
      placement: n,
      rects: r,
      platform: o,
      elements: i,
      middlewareData: l
    } = t, {
      element: a,
      padding: c = 0
    } = Tn(e, t) || {};
    if (a == null)
      return {};
    const u = Qy(c), h = Eh(n), f = ma(h), m = await o.getDimensions(a), d = h === "y", v = d ? "top" : "left", y = d ? "bottom" : "right", j = d ? "clientHeight" : "clientWidth", x = r.reference[f] + r.reference[h] - t[h] - r.floating[f], g = t[h] - r.reference[h], w = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(a));
    let b = w ? w[j] : 0;
    (!b || !await (o.isElement == null ? void 0 : o.isElement(w))) && (b = i.floating[j] || r.floating[f]);
    const C = x / 2 - g / 2, E = b / 2 - m[f] / 2 - 1, k = Ur(u[v], E), S = Ur(u[y], E), M = b - m[f] - S, R = b / 2 - m[f] / 2 + C, D = Ch(k, R, M), z = !l.arrow && ts(n) != null && R !== D && r.reference[f] / 2 - (R < k ? k : S) - m[f] / 2 < 0, P = z ? R < k ? R - k : R - M : 0;
    return {
      [h]: t[h] + P,
      data: {
        [h]: D,
        centerOffset: R - D - P,
        ...z && {
          alignmentOffset: P
        }
      },
      reset: z
    };
  }
}), qC = function(e) {
  return e === void 0 && (e = {}), {
    name: "flip",
    options: e,
    async fn(t) {
      var n, r;
      const {
        placement: o,
        middlewareData: i,
        rects: l,
        initialPlacement: a,
        platform: c,
        elements: u
      } = t, {
        mainAxis: h = !0,
        crossAxis: f = !0,
        fallbackPlacements: m,
        fallbackStrategy: d = "bestFit",
        fallbackAxisSideDirection: v = "none",
        flipAlignment: y = !0,
        ...j
      } = Tn(e, t);
      if ((n = i.arrow) != null && n.alignmentOffset)
        return {};
      const x = Gr(o), g = Xt(a), w = Gr(a) === a, b = await (c.isRTL == null ? void 0 : c.isRTL(u.floating)), C = m || (w || !y ? [ga(a)] : BC(a)), E = v !== "none";
      !m && E && C.push(...HC(a, y, v, b));
      const k = [a, ...C], S = await c.detectOverflow(t, j), M = [];
      let R = ((r = i.flip) == null ? void 0 : r.overflows) || [];
      if (h && M.push(S[x]), f) {
        const N = VC(o, l, b);
        M.push(S[N[0]], S[N[1]]);
      }
      if (R = [...R, {
        placement: o,
        overflows: M
      }], !M.every((N) => N <= 0)) {
        var D, z;
        const N = (((D = i.flip) == null ? void 0 : D.index) || 0) + 1, _ = k[N];
        if (_ && (!(f === "alignment" ? g !== Xt(_) : !1) || // We leave the current main axis only if every placement on that axis
        // overflows the main axis.
        R.every((T) => Xt(T.placement) === g ? T.overflows[0] > 0 : !0)))
          return {
            data: {
              index: N,
              overflows: R
            },
            reset: {
              placement: _
            }
          };
        let L = (z = R.filter((O) => O.overflows[0] <= 0).sort((O, T) => O.overflows[1] - T.overflows[1])[0]) == null ? void 0 : z.placement;
        if (!L)
          if (d === "bestFit") {
            var P;
            L = (P = R.filter((O) => {
              const T = Xt(O.placement);
              return !E || T === g || // Create a bias to the `y` side axis due to horizontal
              // reading directions favoring greater width.
              T === "y";
            }).map((O) => [O.placement, O.overflows.reduce((T, A) => T + (A > 0 ? A : 0), 0)]).sort((O, T) => O[1] - T[1])[0]) == null ? void 0 : P[0];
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
function QC(e, t) {
  return {
    top: e.top - t.height,
    right: e.right - t.width,
    bottom: e.bottom - t.height,
    left: e.left - t.width
  };
}
function ZC(e) {
  return zC.some((t) => e[t] >= 0);
}
const JC = function(e) {
  return e === void 0 && (e = {}), {
    name: "hide",
    options: e,
    async fn(t) {
      const {
        rects: n,
        platform: r
      } = t, {
        strategy: o = "referenceHidden",
        ...i
      } = Tn(e, t), l = o === "escaped", a = await r.detectOverflow(t, {
        ...i,
        ...l ? {
          altBoundary: !0
        } : {
          elementContext: "reference"
        }
      }), c = QC(a, l ? n.floating : n.reference);
      return {
        data: {
          [o + "Offsets"]: c,
          [o]: ZC(c)
        }
      };
    }
  };
}, Zy = /* @__PURE__ */ new Set(["left", "top"]);
async function ek(e, t) {
  const {
    placement: n,
    platform: r,
    elements: o
  } = e, i = await (r.isRTL == null ? void 0 : r.isRTL(o.floating)), l = Gr(n), a = ts(n), c = Xt(n) === "y", u = Zy.has(l) ? -1 : 1, h = i && c ? -1 : 1, f = Tn(t, e);
  let m, d = 0, v;
  return typeof f == "number" ? m = f : (m = f.mainAxis || 0, d = f.crossAxis || 0, v = f.alignmentAxis), a && typeof v == "number" && (d = a === "end" ? v * -1 : v), c ? {
    x: d * h,
    y: m * u
  } : {
    x: m * u,
    y: d * h
  };
}
const tk = function(e) {
  return e === void 0 && (e = 0), {
    name: "offset",
    options: e,
    async fn(t) {
      var n, r;
      const {
        x: o,
        y: i,
        placement: l,
        middlewareData: a
      } = t, c = await ek(t, e);
      return l === ((n = a.offset) == null ? void 0 : n.placement) && (r = a.arrow) != null && r.alignmentOffset ? {} : {
        x: o + c.x,
        y: i + c.y,
        data: {
          ...c,
          placement: l
        }
      };
    }
  };
}, nk = function(e) {
  return e === void 0 && (e = {}), {
    name: "shift",
    options: e,
    async fn(t) {
      const {
        x: n,
        y: r,
        placement: o,
        platform: i
      } = t, {
        mainAxis: l = !0,
        crossAxis: a = !1,
        limiter: c = {
          fn: (x) => {
            let {
              x: g,
              y: w
            } = x;
            return {
              x: g,
              y: w
            };
          }
        },
        ...u
      } = Tn(e, t), h = await i.detectOverflow(t, u), f = Xt(o), m = kh(f);
      let d = t[m], v = t[f];
      const y = (x, g) => Ch(g + h[x === "y" ? "top" : "left"], g, g - h[x === "y" ? "bottom" : "right"]);
      l && (d = y(m, d)), a && (v = y(f, v));
      const j = c.fn({
        ...t,
        [m]: d,
        [f]: v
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
}, rk = function(e) {
  return e === void 0 && (e = {}), {
    options: e,
    fn(t) {
      const {
        placement: n,
        rects: r,
        middlewareData: o
      } = t, {
        offset: i = 0,
        mainAxis: l = !0,
        crossAxis: a = !0
      } = Tn(e, t), c = Xt(n), u = kh(c);
      let h = t[u], f = t[c];
      const m = Tn(i, t), {
        mainAxis: d = 0,
        crossAxis: v = 0
      } = typeof m == "number" ? {
        mainAxis: m
      } : m;
      if (l) {
        const j = u === "y" ? "height" : "width", x = r.reference[u] - r.floating[j] + d, g = r.reference[u] + r.reference[j] - d;
        h < x ? h = x : h > g && (h = g);
      }
      if (a) {
        var y;
        const j = u === "y" ? "width" : "height", x = Zy.has(Gr(n)), g = ((y = o.offset) == null ? void 0 : y[c]) || 0, w = r.reference[c] - r.floating[j] + (x ? g : v), b = r.reference[c] + r.reference[j] + (x ? -v : g);
        f < w ? f = w : f > b && (f = b);
      }
      return {
        [u]: h,
        [c]: f
      };
    }
  };
}, ok = function(e) {
  return e === void 0 && (e = {}), {
    name: "size",
    options: e,
    async fn(t) {
      const {
        placement: n,
        rects: r,
        platform: o,
        elements: i
      } = t, {
        apply: l = () => {
        },
        ...a
      } = Tn(e, t), c = await o.detectOverflow(t, a), u = Gr(n), h = ts(n), f = Xt(n) === "y", {
        width: m,
        height: d
      } = r.floating;
      let v, y;
      f ? (v = u, y = h === (await (o.isRTL == null ? void 0 : o.isRTL(i.floating)) ? "start" : "end") ? "left" : "right") : (y = u, v = h === "end" ? "top" : "bottom");
      const j = d - c.top - c.bottom, x = m - c.left - c.right, g = Ur(d - c[v], j), w = Ur(m - c[y], x), b = t.middlewareData.shift, C = !b;
      let E = g, k = w;
      b != null && b.enabled.x && (k = x), b != null && b.enabled.y && (E = j), C && !h && (f ? k = m - 2 * dr(c.left, c.right) : E = d - 2 * dr(c.top, c.bottom)), await l({
        ...t,
        availableWidth: k,
        availableHeight: E
      });
      const S = await o.getDimensions(i.floating);
      return m !== S.width || d !== S.height ? {
        reset: {
          rects: !0
        }
      } : {};
    }
  };
};
function Ka() {
  return typeof window < "u";
}
function Ni(e) {
  return Jy(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function mt(e) {
  var t;
  return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function vn(e) {
  var t;
  return (t = (Jy(e) ? e.ownerDocument : e.document) || window.document) == null ? void 0 : t.documentElement;
}
function Jy(e) {
  return Ka() ? e instanceof Node || e instanceof mt(e).Node : !1;
}
function Lt(e) {
  return Ka() ? e instanceof Element || e instanceof mt(e).Element : !1;
}
function Cr(e) {
  return Ka() ? e instanceof HTMLElement || e instanceof mt(e).HTMLElement : !1;
}
function zm(e) {
  return !Ka() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof mt(e).ShadowRoot;
}
function Xa(e) {
  const {
    overflow: t,
    overflowX: n,
    overflowY: r,
    display: o
  } = Jt(e);
  return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && o !== "inline" && o !== "contents";
}
function sk(e) {
  return /^(table|td|th)$/.test(Ni(e));
}
const Yc = [":popover-open", ":modal"];
function Ya(e) {
  if (typeof e.matches != "function")
    return !1;
  for (let t = 0; t < Yc.length; )
    try {
      if (e.matches(Yc[t]))
        return !0;
      t++;
    } catch {
      Yc.splice(t, 1);
    }
  return !1;
}
const ik = /transform|translate|scale|rotate|perspective|filter/, lk = /paint|layout|strict|content/, Er = (e) => !!e && e !== "none";
let qc;
function Nh(e) {
  const t = Lt(e) ? Jt(e) : e;
  return Er(t.transform) || Er(t.translate) || Er(t.scale) || Er(t.rotate) || Er(t.perspective) || !Rh() && (Er(t.backdropFilter) || Er(t.filter)) || ik.test(t.willChange || "") || lk.test(t.contain || "");
}
function ak(e) {
  let t = Kr(e);
  for (; Cr(t) && !Go(t); ) {
    if (Nh(t))
      return t;
    if (Ya(t))
      return null;
    t = Kr(t);
  }
  return null;
}
function Rh() {
  return qc == null && (qc = typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none")), qc;
}
function Go(e) {
  return /^(html|body|#document)$/.test(Ni(e));
}
function Jt(e) {
  return mt(e).getComputedStyle(e);
}
function Ph(e) {
  return Lt(e) ? {
    scrollLeft: e.scrollLeft,
    scrollTop: e.scrollTop
  } : {
    scrollLeft: e.scrollX,
    scrollTop: e.scrollY
  };
}
function Kr(e) {
  if (Ni(e) === "html")
    return e;
  const t = (
    // Step into the shadow DOM of the parent of a slotted node.
    e.assignedSlot || // DOM Element detected.
    e.parentNode || // ShadowRoot detected.
    zm(e) && e.host || // Fallback.
    vn(e)
  );
  return zm(t) ? t.host : t;
}
function ew(e) {
  const t = Kr(e);
  return Go(t) ? (e.ownerDocument || e).body || vn(e) : Cr(t) && Xa(t) ? t : ew(t);
}
function Ko(e, t, n) {
  var r;
  t === void 0 && (t = []), n === void 0 && (n = !0);
  const o = ew(e), i = o === ((r = e.ownerDocument) == null ? void 0 : r.body) || o === vn(e), l = mt(o);
  if (i) {
    const a = Md(l);
    return t.concat(
      l,
      l.visualViewport || [],
      // A template content document has neither a body nor a document element.
      o && Xa(o) ? o : [],
      a && n ? Ko(a) : []
    );
  } else
    return t.concat(o, Ko(o, [], n));
}
function Md(e) {
  return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
function tw(e) {
  const t = Jt(e);
  let n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0;
  const o = Cr(e), i = o ? e.offsetWidth : n, l = o ? e.offsetHeight : r, a = pa(n) !== i || pa(r) !== l;
  return a && (n = i, r = l), {
    width: n,
    height: r,
    $: a
  };
}
function _h(e) {
  return Lt(e) ? e : e.contextElement;
}
function di(e) {
  const t = _h(e);
  if (!Cr(t))
    return fr(1);
  const n = t.getBoundingClientRect(), {
    width: r,
    height: o,
    $: i
  } = tw(t), l = (i ? pa(n.width) : n.width) / r, a = (i ? pa(n.height) : n.height) / o;
  return {
    x: l && Number.isFinite(l) ? l : 1,
    y: a && Number.isFinite(a) ? a : 1
  };
}
const ck = /* @__PURE__ */ fr(0);
function nw(e) {
  const t = mt(e);
  return !Rh() || !t.visualViewport ? ck : {
    x: t.visualViewport.offsetLeft,
    y: t.visualViewport.offsetTop
  };
}
function uk(e, t, n) {
  return t === void 0 && (t = !1), !!n && t && n === mt(e);
}
function fi(e, t, n, r) {
  t === void 0 && (t = !1), n === void 0 && (n = !1);
  const o = e.getBoundingClientRect(), i = _h(e), l = t && (!r || Lt(r)) ? di(r || e) : fr(1), a = uk(i, n, r) ? nw(i) : fr(0);
  let c = (o.left + a.x) / l.x, u = (o.top + a.y) / l.y, h = o.width / l.x, f = o.height / l.y;
  if (i && r) {
    const m = mt(i), d = Lt(r) ? mt(r) : r;
    let v = m, y = Md(v);
    for (; y && d !== v; ) {
      const j = di(y), x = y.getBoundingClientRect(), g = Jt(y), w = x.left + (y.clientLeft + parseFloat(g.paddingLeft)) * j.x, b = x.top + (y.clientTop + parseFloat(g.paddingTop)) * j.y;
      c *= j.x, u *= j.y, h *= j.x, f *= j.y, c += w, u += b, v = mt(y), y = Md(v);
    }
  }
  return va({
    width: h,
    height: f,
    x: c,
    y: u
  });
}
function xa(e) {
  return e.currentCSSZoom || 1;
}
function qa(e, t) {
  return t === void 0 && (t = e.getBoundingClientRect()), t.left + e.scrollLeft;
}
function rw(e, t) {
  const n = e.getBoundingClientRect(), r = n.left + t.scrollLeft - qa(e, n), o = n.top + t.scrollTop;
  return {
    x: r,
    y: o
  };
}
function dk(e) {
  let {
    elements: t,
    rect: n,
    offsetParent: r,
    strategy: o
  } = e;
  const i = o === "fixed", l = vn(r);
  if (r === l)
    return n;
  let a = {
    scrollLeft: 0,
    scrollTop: 0
  }, c = fr(1), u = 0, h = 0;
  const f = Cr(r);
  if ((f || !i) && ((Ni(r) !== "body" || Xa(l)) && (a = Ph(r)), f)) {
    const d = fi(r);
    c = di(r), u = d.x + r.clientLeft * c.x, h = d.y + r.clientTop * c.y;
  }
  const m = !f && !i ? rw(l, a) : fr(0);
  return !Lt(r) && t && (c = fr(xa(t.floating))), {
    width: n.width * c.x,
    height: n.height * c.y,
    x: n.x * c.x - a.scrollLeft * (f ? c.x : 1) + u + m.x,
    y: n.y * c.y - a.scrollTop * (f ? c.y : 1) + h + m.y
  };
}
function fk(e) {
  return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function hk(e) {
  const t = Ph(e), n = e.ownerDocument.body || e, r = dr(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), o = dr(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight);
  let i = -t.scrollLeft + qa(e);
  const l = -t.scrollTop;
  return Jt(n).direction === "rtl" && (i += dr(e.clientWidth, n.clientWidth) - r), {
    width: r,
    height: o,
    x: i,
    y: l
  };
}
const pk = 25;
function mk(e, t, n) {
  n === void 0 && (n = "viewport");
  const r = n === "layoutViewport", o = mt(e), i = vn(e), l = o.visualViewport;
  let a = i.clientWidth, c = i.clientHeight, u = 0, h = 0;
  if (l) {
    const v = !Rh() || t === "fixed";
    r ? v || (u = -l.offsetLeft, h = -l.offsetTop) : (a = l.width, c = l.height, v && (u = l.offsetLeft, h = l.offsetTop));
  }
  const f = i.getBoundingClientRect(), m = qa(i, f), d = o.document.compatMode === "BackCompat" ? a - i.clientWidth : i.clientWidth - i.offsetWidth * xa(i);
  if (m <= 0 && d > 0 && d / xa(i.ownerDocument.body || i) <= pk) {
    const v = Jt(i).scrollbarGutter;
    v && v !== "auto" && (a -= d);
  }
  return {
    width: a,
    height: c,
    x: u,
    y: h
  };
}
function gk(e, t) {
  const n = fi(e, !0, t === "fixed"), r = n.top + e.clientTop, o = n.left + e.clientLeft, i = di(e), l = e.clientWidth * i.x, a = e.clientHeight * i.y, c = o * i.x, u = r * i.y;
  return {
    width: l,
    height: a,
    x: c,
    y: u
  };
}
function $m(e, t, n) {
  let r;
  if (t === "viewport" || t === "layoutViewport")
    r = mk(e, n, t);
  else if (t === "document")
    r = hk(vn(e));
  else if (Lt(t))
    r = gk(t, n);
  else {
    const o = nw(e);
    r = {
      x: t.x - o.x,
      y: t.y - o.y,
      width: t.width,
      height: t.height
    };
  }
  return va(r);
}
function vk(e, t) {
  const n = t.get(e);
  if (n)
    return n;
  let r = Ko(e, [], !1).filter((a) => Lt(a) && !Go(a)), o = null;
  const i = Jt(e).position === "fixed";
  let l = i ? Kr(e) : e;
  for (; Lt(l) && !Go(l); ) {
    const a = Jt(l), c = Nh(l), u = o ? o.position : i ? "fixed" : "";
    if (!c && (u === "fixed" || u === "absolute" && a.position === "static") ? r = r.filter((f) => f !== l) : o = a, Ya(l)) {
      const f = Ko(l, [], !1);
      r = r.filter((m) => !f.includes(m));
      break;
    }
    l = Kr(l);
  }
  return t.set(e, r), r;
}
function xk(e) {
  let {
    element: t,
    boundary: n,
    rootBoundary: r,
    strategy: o
  } = e;
  const l = [...n === "clippingAncestors" ? Ya(t) ? [] : vk(t, this._c) : [].concat(n), r], a = $m(t, l[0], o);
  let c = a.top, u = a.right, h = a.bottom, f = a.left;
  for (let m = 1; m < l.length; m++) {
    const d = $m(t, l[m], o);
    c = dr(d.top, c), u = Ur(d.right, u), h = Ur(d.bottom, h), f = dr(d.left, f);
  }
  return {
    width: u - f,
    height: h - c,
    x: f,
    y: c
  };
}
function yk(e) {
  const {
    width: t,
    height: n
  } = tw(e);
  return {
    width: t,
    height: n
  };
}
function wk(e, t, n, r) {
  const o = Cr(t), i = vn(t), l = n === "fixed", a = fi(e, !0, l, t);
  let c = {
    scrollLeft: 0,
    scrollTop: 0
  }, u = 0, h = 0;
  if ((o || !l) && ((Ni(t) !== "body" || Xa(i)) && (c = Ph(t)), o)) {
    const d = fi(t, !0, l, t);
    u = d.x + t.clientLeft, h = d.y + t.clientTop;
  }
  o || (u = qa(i));
  const f = !o && !l ? rw(i, c) : fr(0), m = Lt(t) ? 1 : xa(r);
  return {
    x: (a.left + c.scrollLeft - u - f.x) / m,
    y: (a.top + c.scrollTop - h - f.y) / m,
    width: a.width / m,
    height: a.height / m
  };
}
function Qc(e) {
  return Jt(e).position === "static";
}
function Vm(e, t) {
  if (!Cr(e) || Jt(e).position === "fixed")
    return null;
  if (t)
    return t(e);
  let n = e.offsetParent;
  return vn(e) === n && (n = n.ownerDocument.body), n;
}
function ow(e, t) {
  const n = mt(e);
  if (Ya(e))
    return n;
  if (!Cr(e)) {
    let o = Kr(e);
    for (; o && !Go(o); ) {
      if (Lt(o) && !Qc(o))
        return o;
      o = Kr(o);
    }
    return n;
  }
  let r = Vm(e, t);
  for (; r && sk(r) && Qc(r); )
    r = Vm(r, t);
  return r && Go(r) && Qc(r) && !Nh(r) ? n : r || ak(e) || n;
}
const Sk = async function(e) {
  const t = this.getOffsetParent || ow, n = this.getDimensions, r = await n(e.floating);
  return {
    reference: wk(e.reference, await t(e.floating), e.strategy, e.floating),
    floating: {
      x: 0,
      y: 0,
      width: r.width,
      height: r.height
    }
  };
};
function jk(e) {
  return Jt(e).direction === "rtl";
}
const bk = {
  convertOffsetParentRelativeRectToViewportRelativeRect: dk,
  getDocumentElement: vn,
  getClippingRect: xk,
  getOffsetParent: ow,
  getElementRects: Sk,
  getClientRects: fk,
  getDimensions: yk,
  getScale: di,
  isElement: Lt,
  isRTL: jk
};
function sw(e, t) {
  return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function Ck(e, t, n) {
  let r = null, o;
  const i = vn(e);
  function l() {
    var h;
    clearTimeout(o), (h = r) == null || h.disconnect(), r = null;
  }
  function a(h, f) {
    h === void 0 && (h = !1), f === void 0 && (f = 1), l();
    const m = e.getBoundingClientRect(), {
      left: d,
      top: v,
      width: y,
      height: j
    } = m;
    if (h || t(), !y || !j)
      return;
    const x = rl(v), g = rl(i.clientWidth - (d + y)), w = rl(i.clientHeight - (v + j)), b = rl(d), E = {
      rootMargin: -x + "px " + -g + "px " + -w + "px " + -b + "px",
      threshold: Ch(0, f, 1) || 1
    };
    let k = !0;
    function S(M) {
      const R = M[0].intersectionRatio;
      if (!sw(m, e.getBoundingClientRect()))
        return a();
      if (R !== f) {
        if (!k)
          return a();
        R ? a(!1, R) : o = setTimeout(() => {
          a(!1, 1e-7);
        }, 1e3);
      }
      k = !1;
    }
    try {
      r = new IntersectionObserver(S, {
        ...E,
        // Handle <iframe>s
        root: i.ownerDocument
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
function kk(e, t, n, r) {
  r === void 0 && (r = {});
  const {
    ancestorScroll: o = !0,
    ancestorResize: i = !0,
    elementResize: l = typeof ResizeObserver == "function",
    layoutShift: a = typeof IntersectionObserver == "function",
    animationFrame: c = !1
  } = r, u = _h(e), h = o || i ? [...u ? Ko(u) : [], ...t ? Ko(t) : []] : [];
  h.forEach((C) => {
    o && C.addEventListener("scroll", n), i && C.addEventListener("resize", n);
  });
  const f = u && a ? Ck(u, n, i) : null;
  let m = -1, d = null, v = -1, y = -1, j = !1;
  l && (d = new ResizeObserver((C) => {
    let E = !1, k = !1;
    C.forEach((S) => {
      let {
        target: M,
        contentRect: R
      } = S;
      if (M !== t) {
        E = !0, k = !0;
        return;
      }
      j && (j = !1, E = !0);
      const {
        width: D,
        height: z
      } = R;
      (D !== v || z !== y) && (E = !0), v = D, y = z;
    }), E && (d && t && (d.unobserve(t), cancelAnimationFrame(m), m = requestAnimationFrame(() => {
      var S;
      (S = d) == null || S.observe(t);
    }), j = k), n());
  }), u && !c && d.observe(u), t && d.observe(t));
  let x, g = null, w = !1;
  c && b();
  function b() {
    const C = fi(e);
    g && !sw(g, C) && n(), g = C, w || (x = requestAnimationFrame(b));
  }
  return n(), () => {
    var C;
    h.forEach((E) => {
      o && E.removeEventListener("scroll", n), i && E.removeEventListener("resize", n);
    }), f == null || f(), (C = d) == null || C.disconnect(), d = null, c && (w = !0, cancelAnimationFrame(x));
  };
}
const Ek = tk, Nk = nk, Rk = qC, Pk = ok, _k = JC, Ik = YC, Tk = rk, Dk = (e, t, n) => {
  const r = /* @__PURE__ */ new Map(), o = n ?? {}, i = {
    ...bk,
    ...o.platform,
    _c: r
  };
  return XC(e, t, {
    ...o,
    platform: i
  });
};
var Mk = typeof document < "u", Fk = function() {
}, ol = Mk ? p.useLayoutEffect : Fk;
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
      const i = o[r];
      if (!(i === "_owner" && e.$$typeof) && !ya(e[i], t[i]))
        return !1;
    }
    return !0;
  }
  return e !== e && t !== t;
}
function iw(e) {
  return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function Bm(e, t) {
  const n = iw(e);
  return Math.round(t * n) / n;
}
const Ak = {
  ...mn
}, Ok = Ak.useInsertionEffect || ((e) => e());
function Wm(e) {
  const t = p.useRef(e);
  return Ok(() => {
    t.current = e;
  }), t;
}
function Lk(e) {
  e === void 0 && (e = {});
  const {
    placement: t = "bottom",
    strategy: n = "absolute",
    middleware: r = [],
    platform: o,
    elements: {
      reference: i,
      floating: l
    } = {},
    transform: a = !0,
    whileElementsMounted: c,
    open: u
  } = e, [h, f] = p.useState({
    x: 0,
    y: 0,
    strategy: n,
    placement: t,
    middlewareData: {},
    isPositioned: !1
  }), [m, d] = p.useState(r);
  ya(m, r) || d(r);
  const [v, y] = p.useState(null), [j, x] = p.useState(null), g = p.useCallback((T) => {
    T !== E.current && (E.current = T, y(T));
  }, []), w = p.useCallback((T) => {
    T !== k.current && (k.current = T, x(T));
  }, []), b = i || v, C = l || j, E = p.useRef(null), k = p.useRef(null), S = p.useRef(h), M = c != null, R = Wm(c), D = Wm({
    placement: t,
    strategy: n,
    middleware: m,
    ...o && {
      platform: o
    },
    open: u
  }), z = p.useCallback(() => {
    !E.current || !k.current || Dk(E.current, k.current, D.current).then((T) => {
      const A = {
        ...T,
        // The floating element's position may be recomputed while it's closed
        // but still mounted (such as when transitioning out). To ensure
        // `isPositioned` will be `false` initially on the next open, avoid
        // setting it to `true` when `open === false` (must be specified).
        isPositioned: D.current.open !== !1
      };
      P.current && !ya(S.current, A) && (S.current = A, Mt.flushSync(() => {
        f(A);
      }));
    });
  }, [D]);
  ol(() => {
    u === !1 && S.current.isPositioned && (S.current.isPositioned = !1, f((T) => ({
      ...T,
      isPositioned: !1
    })));
  }, [u]);
  const P = p.useRef(!1);
  ol(() => (P.current = !0, () => {
    P.current = !1;
  }), []);
  const N = p.useRef(!1);
  ol(() => {
    if (b && (E.current = b), C && (k.current = C), b && C) {
      if (N.current = !0, R.current)
        return R.current(b, C, z);
      z();
    }
  }, [b, C, z, R, M]), ol(() => {
    b && C && !N.current && z(), N.current = !1;
  }, [b, C, z, M, t, n, m]);
  const _ = p.useMemo(() => ({
    reference: E,
    floating: k,
    setReference: g,
    setFloating: w
  }), [g, w]), L = p.useMemo(() => ({
    reference: b,
    floating: C
  }), [b, C]), O = p.useMemo(() => {
    const T = {
      position: n,
      left: 0,
      top: 0
    };
    if (!L.floating)
      return T;
    const A = Bm(L.floating, h.x), I = Bm(L.floating, h.y);
    return a ? {
      ...T,
      transform: "translate(" + A + "px, " + I + "px)",
      ...iw(L.floating) >= 1.5 && {
        willChange: "transform"
      }
    } : {
      position: n,
      left: A,
      top: I
    };
  }, [n, a, L.floating, h.x, h.y]);
  return p.useMemo(() => ({
    ...h,
    update: z,
    refs: _,
    elements: L,
    floatingStyles: O
  }), [h, z, _, L, O]);
}
function zk(e) {
  return {}.hasOwnProperty.call(e, "current");
}
const $k = (e) => ({
  name: "arrow",
  options: e,
  fn(t) {
    const {
      element: n,
      padding: r
    } = typeof e == "function" ? e(t) : e, o = n && zk(n) ? n.current : n;
    return o ? Ik({
      element: o,
      padding: r
    }).fn(t) : {};
  }
}), Zr = (e) => (t, n) => ({
  ...e(t),
  options: [t, n]
}), Vk = /* @__PURE__ */ Zr(Ek), Bk = /* @__PURE__ */ Zr(Nk), Wk = /* @__PURE__ */ Zr(Tk), Hk = /* @__PURE__ */ Zr(Rk), Uk = /* @__PURE__ */ Zr(Pk), Gk = /* @__PURE__ */ Zr(_k), Kk = /* @__PURE__ */ Zr($k);
var Xk = Object.defineProperty, Yk = (e, t) => Xk(e, "name", { value: t, configurable: !0 });
function Ih(e) {
  const [t, n] = p.useState(void 0);
  return Be(() => {
    if (e) {
      const r = e.offsetWidth, o = e.offsetHeight;
      n((u) => u && u.width === r && u.height === o ? u : { width: r, height: o });
      let i = r, l = o, a = 0;
      const c = new ResizeObserver((u) => {
        if (!Array.isArray(u) || !u.length)
          return;
        const h = u[0];
        window.cancelAnimationFrame(a), a = window.requestAnimationFrame(() => {
          let f, m;
          if ("borderBoxSize" in h) {
            const d = h.borderBoxSize, v = Array.isArray(d) ? d[0] : d;
            f = v.inlineSize, m = v.blockSize;
          } else
            f = e.offsetWidth, m = e.offsetHeight;
          f === i && m === l || (i = f, l = m, n({ width: f, height: m }));
        });
      });
      return c.observe(e, { box: "border-box" }), () => {
        window.cancelAnimationFrame(a), c.unobserve(e);
      };
    } else
      n(void 0);
  }, [e]), t;
}
Yk(Ih, "useSize");
var qk = Object.defineProperty, hr = (e, t) => qk(e, "name", { value: t, configurable: !0 }), Hm = {
  Partial: "partial"
}, Zc = {
  Flip: "flip",
  Shift: "shift"
}, Um = {
  Optimized: "optimized",
  Always: "always"
}, lw = "Popper", [aw, Qa] = /* @__PURE__ */ br(lw), [Qk, cw] = aw(lw), uw = /* @__PURE__ */ hr((e) => {
  const { __scopePopper: t, children: n } = e, r = p.useRef(null), [o] = p.useState(() => /* @__PURE__ */ new Set()), [i, l] = p.useState(void 0), a = p.useCallback(
    (u) => {
      r.current = u;
      for (const h of o)
        h(u);
    },
    [o]
  ), c = p.useCallback(
    (u) => (o.add(u), () => {
      o.delete(u);
    }),
    [o]
  );
  return /* @__PURE__ */ s.jsx(
    Qk,
    {
      scope: t,
      anchorRef: r,
      onAnchorChange: a,
      subscribeToAnchorChange: c,
      placementState: i,
      setPlacementState: l,
      children: n
    }
  );
}, "Popper"), Zk = "PopperAnchor", dw = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ hr(function(t, n) {
    const { __scopePopper: r, virtualRef: o, ...i } = t, l = cw(Zk, r), a = p.useRef(null), c = l.onAnchorChange, u = p.useCallback(
      (v) => {
        a.current = v, v && c(v);
      },
      [c]
    ), h = je(n, u);
    p.useEffect(() => {
      const v = (o == null ? void 0 : o.current) || a.current;
      l.anchorRef.current !== v && c(v);
    });
    const f = l.placementState && Za(l.placementState), m = f == null ? void 0 : f[0], d = f == null ? void 0 : f[1];
    return o ? null : /* @__PURE__ */ s.jsx(
      ye.div,
      {
        "data-radix-popper-side": m,
        "data-radix-popper-align": d,
        ...i,
        ref: h
      }
    );
  }, "PopperAnchor")
), fw = "PopperContent", [Jk, uD] = aw(fw), hw = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ hr(function(t, n) {
    var ce, re, ne, pe, yn, oo, zt;
    const {
      __scopePopper: r,
      side: o = "bottom",
      sideOffset: i = 0,
      align: l = "center",
      alignOffset: a = 0,
      arrowPadding: c = 0,
      avoidCollisions: u = !0,
      collisionBoundary: h = [],
      collisionPadding: f = 0,
      collisionStrategy: m = Zc.Flip,
      sticky: d = Hm.Partial,
      hideWhenDetached: v = !1,
      updatePositionStrategy: y = Um.Optimized,
      onPlaced: j,
      ...x
    } = t, g = cw(fw, r), [w, b] = p.useState(null), { anchorRef: C, subscribeToAnchorChange: E } = g;
    Be(() => (b(C.current), E(b)), [C, E]);
    const [k, S] = p.useState(null), M = je(n, S), [R, D] = p.useState(null), z = Ih(R), P = (z == null ? void 0 : z.width) ?? 0, N = (z == null ? void 0 : z.height) ?? 0, _ = o + (l !== "center" ? "-" + l : ""), L = typeof f == "number" ? f : { top: 0, right: 0, bottom: 0, left: 0, ...f }, O = Array.isArray(h) ? h : [h], T = O.length > 0, A = {
      padding: L,
      boundary: O.filter(pw),
      // with `strategy: 'fixed'`, this is the only way to get it to respect boundaries
      altBoundary: T
    }, { refs: I, floatingStyles: $, placement: F, isPositioned: V, middlewareData: K } = Lk({
      // default to `fixed` strategy so users don't have to pick and we also avoid focus scroll issues
      strategy: "fixed",
      placement: _,
      whileElementsMounted: /* @__PURE__ */ hr((...$n) => kk(...$n, {
        animationFrame: y === Um.Always
      }), "whileElementsMounted"),
      elements: {
        reference: w
      },
      middleware: [
        Vk({ mainAxis: i + N, alignmentAxis: a }),
        u && Bk({
          mainAxis: !0,
          crossAxis: m === Zc.Shift,
          // Spread rather than passing `limiter: undefined`, which
          // `exactOptionalPropertyTypes` rejects for Floating UI's optional option.
          ...d === Hm.Partial ? { limiter: Wk() } : {},
          ...A
        }),
        u && m === Zc.Flip && Hk({ ...A }),
        Uk({
          ...A,
          apply: /* @__PURE__ */ hr(({ elements: $n, rects: kr, availableWidth: Fi, availableHeight: Ai }) => {
            const { width: gc, height: vc } = kr.reference, $t = $n.floating.style;
            $t.setProperty("--radix-popper-available-width", `${Fi}px`), $t.setProperty("--radix-popper-available-height", `${Ai}px`), $t.setProperty("--radix-popper-anchor-width", `${gc}px`), $t.setProperty("--radix-popper-anchor-height", `${vc}px`);
          }, "apply")
        }),
        R && Kk({ element: R, padding: c }),
        eE({ arrowWidth: P, arrowHeight: N }),
        v && // `hide` detects whether the anchor (reference) is clipped, so when
        // no explicit `collisionBoundary` is set we omit `boundary` entirely
        // and fall back to Floating UI's default clipping ancestors (e.g. a
        // scrollable menu). This lets an occluded submenu hide once its anchor
        // scrolls out of view (#3237). The collision/size middlewares
        // deliberately keep the viewport-based default to avoid clamping
        // content rendered inside transformed or overflow-clipping portal
        // containers. The key is omitted rather than set to `undefined`
        // because `exactOptionalPropertyTypes` rejects the explicit value.
        Gk(
          T ? { strategy: "referenceHidden", ...A } : {
            strategy: "referenceHidden",
            padding: A.padding,
            altBoundary: A.altBoundary
          }
        )
      ]
    }), H = g.setPlacementState;
    Be(() => (H(F), () => {
      H(void 0);
    }), [F, H]);
    const [G, q] = Za(F), le = pn(j);
    Be(() => {
      V && (le == null || le());
    }, [V, le]);
    const oe = (ce = K.arrow) == null ? void 0 : ce.x, me = (re = K.arrow) == null ? void 0 : re.y, zn = ((ne = K.arrow) == null ? void 0 : ne.centerOffset) !== 0, [Y, ae] = p.useState();
    return Be(() => {
      k && ae(window.getComputedStyle(k).zIndex);
    }, [k]), /* @__PURE__ */ s.jsx(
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
            (pe = K.transformOrigin) == null ? void 0 : pe.x,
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
        children: /* @__PURE__ */ s.jsx(
          Jk,
          {
            scope: r,
            placedSide: G,
            placedAlign: q,
            onArrowChange: D,
            arrowX: oe,
            arrowY: me,
            shouldHideArrow: zn,
            children: /* @__PURE__ */ s.jsx(
              ye.div,
              {
                "data-side": G,
                "data-align": q,
                ...x,
                ref: M,
                style: {
                  ...x.style,
                  // if the PopperContent hasn't been placed yet (not all
                  // measurements done) we prevent animations so that users'
                  // animations don't kick in too early from the wrong sides.
                  animation: V ? (zt = x.style) == null ? void 0 : zt.animation : "none"
                }
              }
            )
          }
        )
      }
    );
  }, "PopperContent")
);
function pw(e) {
  return e !== null;
}
hr(pw, "isNotNull");
var eE = /* @__PURE__ */ hr((e) => ({
  name: "transformOrigin",
  options: e,
  fn(t) {
    var j, x, g;
    const { placement: n, rects: r, middlewareData: o } = t, l = ((j = o.arrow) == null ? void 0 : j.centerOffset) !== 0, a = l ? 0 : e.arrowWidth, c = l ? 0 : e.arrowHeight, [u, h] = Za(n), f = { start: "0%", center: "50%", end: "100%" }[h], m = (((x = o.arrow) == null ? void 0 : x.x) ?? 0) + a / 2, d = (((g = o.arrow) == null ? void 0 : g.y) ?? 0) + c / 2;
    let v = "", y = "";
    return u === "bottom" ? (v = l ? f : `${m}px`, y = `${-c}px`) : u === "top" ? (v = l ? f : `${m}px`, y = `${r.floating.height + c}px`) : u === "right" ? (v = `${-c}px`, y = l ? f : `${d}px`) : u === "left" && (v = `${r.floating.width + c}px`, y = l ? f : `${d}px`), { data: { x: v, y } };
  }
}), "transformOrigin");
function Za(e) {
  const [t, n = "center"] = e.split("-");
  return [t, n];
}
hr(Za, "getSideAndAlignFromPlacement");
var tE = Object.defineProperty, Jr = (e, t) => tE(e, "name", { value: t, configurable: !0 }), nE = p.createContext(null), Th = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ Jr(function(t, n) {
    var m;
    const { container: r, ...o } = t, i = p.useContext(nE), l = p.useContext(Dh), a = p.useRef(null), c = p.useCallback(
      (d) => {
        var v;
        (v = a.current) == null || v.call(a), a.current = d && l ? l.register(d) : null;
      },
      [l]
    ), u = je(n, c);
    if (!rE())
      return null;
    const f = r || i || ((m = globalThis == null ? void 0 : globalThis.document) == null ? void 0 : m.body) || null;
    return f ? Mt.createPortal(/* @__PURE__ */ s.jsx(ye.div, { ...o, ref: u }), f) : null;
  }, "Portal")
), Dh = p.createContext(null);
function Ja({ registry: e, children: t }) {
  return /* @__PURE__ */ s.jsx(Dh.Provider, { value: e, children: t });
}
Jr(Ja, "PortalRegistryProvider");
function ec() {
  const e = p.useContext(Dh), [t] = p.useState(() => {
    const n = /* @__PURE__ */ new Set(), r = /* @__PURE__ */ new Set();
    return {
      elements: n,
      register(o) {
        n.add(o);
        for (const l of r)
          Fd(l, o);
        const i = e == null ? void 0 : e.register(o);
        return () => {
          var l;
          n.delete(o);
          for (const { cleanups: a } of r)
            (l = a.get(o)) == null || l(), a.delete(o);
          i == null || i();
        };
      },
      subscribe(o) {
        const i = { listener: o, cleanups: /* @__PURE__ */ new Map() };
        r.add(i);
        for (const l of n)
          Fd(i, l);
        return () => {
          r.delete(i);
        };
      }
    };
  });
  return t;
}
Jr(ec, "usePortalRegistry");
function Fd(e, t) {
  const n = e.listener(t);
  n && e.cleanups.set(t, n);
}
Jr(Fd, "notifySubscription");
var mw = mn[" useSyncExternalStore ".trim().toString()];
function gw() {
  return () => {
  };
}
Jr(gw, "subscribe");
function vw() {
  return mw(
    gw,
    () => !0,
    () => !1
  );
}
Jr(vw, "useIsHydratedModern");
function xw() {
  const [e, t] = p.useState(!1);
  return Be(() => t(!0), []), e;
}
Jr(xw, "useIsHydratedLegacy");
var rE = typeof mw == "function" ? vw : xw, oE = Object.defineProperty, Dn = (e, t) => oE(e, "name", { value: t, configurable: !0 });
function yw(e, t) {
  const [n, r] = p.useState(e), o = p.useRef(n), i = p.useCallback(
    (l) => {
      const c = t[o.current][l];
      c !== void 0 && (o.current = c, r(c));
    },
    [t]
  );
  return [n, i];
}
Dn(yw, "useStateMachine");
var ns = /* @__PURE__ */ Dn((e) => {
  const { present: t, children: n } = e, r = ww(t), o = typeof n == "function" ? n({ present: r.isPresent }) : p.Children.only(n), i = Sw(r.ref, jw(o));
  return typeof n == "function" || r.isPresent ? p.cloneElement(o, { ref: i }) : null;
}, "Presence"), sE = {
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
function ww(e) {
  const [t, n] = p.useState(), r = p.useRef(null), o = p.useRef(e), i = p.useRef("none"), l = p.useRef(void 0), a = e ? "mounted" : "unmounted", [c, u] = yw(a, sE);
  return p.useEffect(() => {
    c === "mounted" ? (i.current = l.current ?? mo(r.current), l.current = void 0) : i.current = "none";
  }, [c]), Be(() => {
    const h = r.current, f = o.current;
    if (f !== e) {
      const d = i.current, v = mo(h);
      e ? (l.current = v, u("MOUNT")) : v === "none" || (h == null ? void 0 : h.display) === "none" ? u("UNMOUNT") : u(f && d !== v ? "ANIMATION_OUT" : "UNMOUNT"), o.current = e;
    }
  }, [e, u]), Be(() => {
    if (t) {
      let h;
      const f = t.ownerDocument.defaultView ?? window, m = /* @__PURE__ */ Dn((v) => {
        const j = mo(r.current).includes(CSS.escape(v.animationName));
        if (v.target === t && j && (u("ANIMATION_END"), !o.current)) {
          const x = t.style.animationFillMode;
          t.style.animationFillMode = "forwards", h = f.setTimeout(() => {
            t.style.animationFillMode === "forwards" && (t.style.animationFillMode = x);
          });
        }
      }, "handleAnimationEnd"), d = /* @__PURE__ */ Dn((v) => {
        v.target === t && (i.current = mo(r.current));
      }, "handleAnimationStart");
      return t.addEventListener("animationstart", d), t.addEventListener("animationcancel", m), t.addEventListener("animationend", m), () => {
        f.clearTimeout(h), t.removeEventListener("animationstart", d), t.removeEventListener("animationcancel", m), t.removeEventListener("animationend", m);
      };
    } else
      u("ANIMATION_END");
  }, [t, u]), {
    isPresent: ["mounted", "unmountSuspended"].includes(c),
    ref: p.useCallback((h) => {
      if (h) {
        const f = getComputedStyle(h);
        r.current = f, l.current = mo(f);
      } else
        r.current = null;
      n(h);
    }, [])
  };
}
Dn(ww, "usePresence");
function Tl(e, t) {
  if (typeof e == "function")
    return e(t);
  e != null && (e.current = t);
}
Dn(Tl, "setRef");
function Sw(...e) {
  const t = p.useRef(e);
  t.current = e;
  const n = p.useRef([]);
  return p.useCallback((r) => {
    if (r === null) {
      const a = n.current;
      n.current = [];
      for (const c of a)
        Tl(c, null);
      return;
    }
    const o = t.current;
    n.current = o;
    let i = !1;
    const l = o.map((a) => {
      const c = Tl(a, r);
      return !i && typeof c == "function" && (i = !0), c;
    });
    if (i)
      return () => {
        n.current = [];
        for (let a = 0; a < l.length; a++) {
          const c = l[a];
          typeof c == "function" ? c() : Tl(o[a], null);
        }
      };
  }, []);
}
Dn(Sw, "useStableComposedRefs");
function mo(e) {
  return (e == null ? void 0 : e.animationName) || "none";
}
Dn(mo, "getAnimationName");
function jw(e) {
  var r, o;
  let t = (r = Object.getOwnPropertyDescriptor(e.props, "ref")) == null ? void 0 : r.get, n = t && "isReactWarning" in t && t.isReactWarning;
  return n ? e.ref : (t = (o = Object.getOwnPropertyDescriptor(e, "ref")) == null ? void 0 : o.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
Dn(jw, "getElementRef");
var iE = Object.defineProperty, lE = (e, t) => iE(e, "name", { value: t, configurable: !0 }), Gm = mn[" useEffectEvent ".trim().toString()], Km = mn[" useInsertionEffect ".trim().toString()];
function bw(e) {
  if (typeof Gm == "function")
    return Gm(e);
  const t = p.useRef(() => {
    throw new Error("Cannot call an event handler while rendering.");
  });
  return typeof Km == "function" ? Km(() => {
    t.current = e;
  }) : Be(() => {
    t.current = e;
  }), p.useMemo(() => (...n) => {
    var r;
    return (r = t.current) == null ? void 0 : r.call(t, ...n);
  }, []);
}
lE(bw, "useEffectEvent");
var aE = Object.defineProperty, Ri = (e, t) => aE(e, "name", { value: t, configurable: !0 }), cE = mn[" useInsertionEffect ".trim().toString()] || Be;
function Xo({
  prop: e,
  defaultProp: t,
  onChange: n = /* @__PURE__ */ Ri(() => {
  }, "onChange"),
  caller: r
}) {
  const [o, i, l] = Cw({
    defaultProp: t,
    onChange: n
  }), a = e !== void 0, c = a ? e : o, u = p.useCallback(
    (h) => {
      var f;
      if (a) {
        const m = kw(h) ? h(e) : h;
        m !== e && ((f = l.current) == null || f.call(l, m));
      } else
        i(h);
    },
    [a, e, i, l]
  );
  return [c, u];
}
Ri(Xo, "useControllableState");
function Cw({
  defaultProp: e,
  onChange: t
}) {
  const [n, r] = p.useState(e), o = p.useRef(n), i = p.useRef(t);
  return cE(() => {
    i.current = t;
  }, [t]), p.useEffect(() => {
    var l;
    o.current !== n && ((l = i.current) == null || l.call(i, n), o.current = n);
  }, [n, o]), [n, r, i];
}
Ri(Cw, "useUncontrolledState");
function kw(e) {
  return typeof e == "function";
}
Ri(kw, "isFunction");
var Xm = Symbol("RADIX:SYNC_STATE");
function uE(e, t, n, r) {
  const { prop: o, defaultProp: i, onChange: l, caller: a } = t, c = o !== void 0, u = bw(l), h = [{ ...n, state: i }];
  r && h.push(r);
  const [f, m] = p.useReducer(
    (j, x) => {
      if (x.type === Xm)
        return { ...j, state: x.state };
      const g = e(j, x);
      return c && !Object.is(g.state, j.state) && u(g.state), g;
    },
    ...h
  ), d = f.state, v = p.useRef(d);
  p.useEffect(() => {
    v.current !== d && (v.current = d, c || u(d));
  }, [d, v, c]);
  const y = p.useMemo(() => o !== void 0 ? { ...f, state: o } : f, [f, o]);
  return p.useEffect(() => {
    c && !Object.is(o, f.state) && m({ type: Xm, state: o });
  }, [o, f.state, c]), [y, m];
}
Ri(uE, "useControllableStateReducer");
var dE = Object.freeze({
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
}), fE = Object.defineProperty, ie = (e, t) => fE(e, "name", { value: t, configurable: !0 }), xs = /* @__PURE__ */ new WeakMap(), sl = /* @__PURE__ */ new WeakMap(), Jc = 0, eu = /* @__PURE__ */ new Map(), hE = /* @__PURE__ */ new Set([
  //
  "link",
  "meta",
  "noscript",
  "script",
  "style",
  "template"
]), Ym = "[aria-live], [data-radix-aria-hidden-exclude]", Ad = "radix-aria-hidden-exclude-mount", Od = "radix-aria-hidden-exclude-unmount";
function pE(e) {
  Ah(
    e,
    new Event(Ad, { bubbles: !0, composed: !0 })
  );
}
ie(pE, "notifyExcludedElementMounted");
function mE(e) {
  Ah(
    e,
    new Event(Od, { bubbles: !0, composed: !0 })
  );
}
ie(mE, "notifyExcludedElementUnmounting");
var qm;
function Ew() {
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
ie(Ew, "getNativeDomMembers");
function Le() {
  return qm ?? (qm = Ew()), qm;
}
ie(Le, "getNativeDom");
function tc(e) {
  return Le().nodeType.call(e) === Node.ELEMENT_NODE;
}
ie(tc, "isElement");
function hi(e) {
  return Le().parentNode.call(e);
}
ie(hi, "getParentNode");
function Nw(e) {
  return Le().parentElement.call(e);
}
ie(Nw, "getParentElement");
function Dl(e) {
  return Le().isConnected.call(e);
}
ie(Dl, "isConnected");
function Rt(e, t) {
  return Le().contains.call(e, t);
}
ie(Rt, "contains");
function wa(e) {
  return Le().localName.call(e);
}
ie(wa, "getLocalName");
function Mh(e) {
  return tc(e) ? Le().firstElementChild.call(e) : e.firstElementChild;
}
ie(Mh, "getFirstElementChild");
function Fh(e) {
  return Le().nextElementSibling.call(e);
}
ie(Fh, "getNextElementSibling");
function Rw(e, t) {
  return Le().getAttribute.call(e, t);
}
ie(Rw, "getAttribute");
function Ld(e, t, n) {
  Le().setAttribute.call(e, t, n);
}
ie(Ld, "setAttribute");
function zd(e, t) {
  Le().removeAttribute.call(e, t);
}
ie(zd, "removeAttribute");
function $d(e, t) {
  return tc(e) ? Le().querySelectorAll.call(e, t) : e.querySelectorAll(t);
}
ie($d, "querySelectorAll");
function Ml(e) {
  const t = [], n = /* @__PURE__ */ ie((r) => {
    "assignedNodes" in r && typeof r.assignedNodes == "function" && r.assignedNodes().length > 0 && t.push(r);
  }, "addIfRendering");
  tc(e) && wa(e) === "slot" && n(e);
  for (let r = Mh(e); r !== null; r = Fh(r)) {
    wa(r) === "slot" && n(r);
    for (const o of Le().getElementsByTagName.call(r, "slot"))
      n(o);
  }
  return t;
}
ie(Ml, "getRenderingSlots");
function Vd(e, t, n) {
  Le().addEventListener.call(e, t, n);
}
ie(Vd, "addEventListener");
function Bd(e, t, n) {
  Le().removeEventListener.call(e, t, n);
}
ie(Bd, "removeEventListener");
function Ah(e, t) {
  Le().dispatchEvent.call(e, t);
}
ie(Ah, "dispatchEvent");
function Ar(e) {
  const t = hi(e);
  return t ? Le().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ? t : null : Ar(t) : null;
}
ie(Ar, "getContainingShadowRoot");
function Pw(e) {
  var t;
  return ((t = Ar(e)) == null ? void 0 : t.host) ?? null;
}
ie(Pw, "unwrapHost");
function Wd(e) {
  return e.composedPath()[0] ?? e.target;
}
ie(Wd, "getEventTarget");
function _w(e) {
  const t = hi(e);
  return t && Le().nodeType.call(t) === Node.DOCUMENT_FRAGMENT_NODE ? t.host ?? null : Nw(e);
}
ie(_w, "getComposedParentElement");
function Oh(e, t) {
  if (Rt(e, t))
    return t;
  const n = Pw(t);
  return n && Rt(e, n) ? n : null;
}
ie(Oh, "getCorrectedTarget");
function Iw(e, t) {
  const n = /* @__PURE__ */ new Map();
  for (const r of t) {
    const o = Oh(e, r);
    o && n.set(r, o);
  }
  return n;
}
ie(Iw, "correctTargets");
function Lh(e, t, n, r) {
  const o = Iw(t, e), i = eu.get(n) ?? /* @__PURE__ */ new WeakMap();
  eu.set(n, i);
  const l = /* @__PURE__ */ new Set(), a = /* @__PURE__ */ new WeakSet(), c = new Map(o);
  for (const P of $d(t, Ym))
    c.set(P, P);
  const u = /* @__PURE__ */ new Set();
  for (const [P, N] of o) {
    if (N === P)
      continue;
    a.add(N);
    const _ = Ar(P);
    _ && !g(N) && (u.add(_), y(_));
  }
  let h = /* @__PURE__ */ new Set(), f = /* @__PURE__ */ new Set(), m = !1;
  v(t, c.values());
  for (const P of u)
    j(P);
  return Jc++, Vd(t, Ad, E), Vd(t, Od, k), Object.assign(/* @__PURE__ */ ie(() => {
    m = !0, Bd(t, Ad, E), Bd(t, Od, k);
    for (const P of l)
      b(P);
    Jc--, Jc || (xs = /* @__PURE__ */ new WeakMap(), sl = /* @__PURE__ */ new WeakMap(), eu.clear());
  }, "undo"), {
    keep(P) {
      return m || S(P), () => M(P);
    }
  });
  function v(P, N) {
    h = /* @__PURE__ */ new Set(), f = new Set(c.keys());
    for (const _ of N)
      D(_);
    z(P), h.clear(), f.clear();
  }
  function y(P) {
    a.add(P.host);
    for (const N of $d(P, Ym))
      c.has(N) || c.set(N, P.host);
  }
  function j(P) {
    const N = Ml(P);
    for (const _ of c.keys())
      Rt(P, _) && N.push(_);
    v(P, N);
  }
  function x(P, N) {
    return P !== null && Rt(P, N) && Ml(N).length > 0;
  }
  function g(P) {
    for (const N of c.keys())
      if (Rt(N, P))
        return !0;
    return !1;
  }
  function w(P) {
    const N = Rw(P, r), _ = r === "inert" ? N !== null : N !== null && N !== "false", L = (xs.get(P) || 0) + 1, O = (i.get(P) || 0) + 1;
    xs.set(P, L), i.set(P, O), l.add(P), L === 1 && _ && sl.set(P, !0), O === 1 && Ld(P, n, "true"), _ || Ld(P, r, "true");
  }
  function b(P) {
    const N = xs.get(P) - 1, _ = i.get(P) - 1;
    xs.set(P, N), i.set(P, _), l.delete(P), N || (sl.has(P) || zd(P, r), sl.delete(P)), _ || zd(P, n);
  }
  function C(P) {
    for (const [N, _] of c)
      if (Rt(P, N) || _ !== N && Rt(P, _))
        return !0;
    return !1;
  }
  function E(P) {
    S(Wd(P));
  }
  function k(P) {
    M(Wd(P));
  }
  function S(P) {
    if (c.has(P))
      return;
    const N = Oh(t, P);
    if (!N)
      return;
    let _ = null, L = !1, O = P;
    for (; O; ) {
      if (l.has(O)) {
        _ = O;
        break;
      }
      a.has(O) && (L = !0), O = R(O);
    }
    if (!_ && !L || (c.set(P, N), N !== P && a.add(N), !_))
      return;
    if (b(_), Rt(_, P)) {
      const A = Ar(_) !== null;
      v(_, [
        P,
        ...A ? Ml(_) : []
      ]);
      return;
    }
    const T = Ar(P);
    T && y(T), v(_, [N]), T && j(T);
  }
  function M(P) {
    const N = c.get(P);
    if (!N)
      return;
    const _ = [];
    let L = R(P);
    for (; L; )
      _.push(L), L = R(L);
    const O = N === P ? null : Ar(P);
    queueMicrotask(() => {
      if (m || Dl(P))
        return;
      c.delete(P);
      for (const [I, $] of c)
        $ !== I && !Dl(I) && c.delete(I);
      let T = null;
      for (const I of _)
        if (Dl(I)) {
          if (C(I) || g(I))
            break;
          a.has(I) && !x(O, I) && (T = I);
        }
      if (!T)
        return;
      const A = O !== null && Rt(T, N);
      for (const I of l)
        (Rt(T, I) || A && Rt(O, I)) && b(I);
      w(T);
    });
  }
  function R(P) {
    return hi(P) === t ? null : _w(P);
  }
  function D(P) {
    !P || h.has(P) || (h.add(P), D(hi(P)));
  }
  function z(P) {
    if (!(!P || f.has(P))) {
      a.add(P);
      for (let N = Mh(P); N !== null; N = Fh(N))
        if (!hE.has(wa(N)))
          if (h.has(N))
            z(N);
          else
            try {
              w(N);
            } catch {
            }
    }
  }
}
ie(Lh, "applyAttributeToOthers");
function Pi(e, t, n = "data-aria-hidden") {
  return Lh(e, t, n, "aria-hidden");
}
ie(Pi, "hideOthers");
function Tw(e, t, n = "data-inert-ed") {
  return Lh(e, t, n, "inert");
}
ie(Tw, "inertOthers");
function Dw() {
  return typeof HTMLElement < "u" && HTMLElement.prototype.hasOwnProperty("inert");
}
ie(Dw, "supportsInert");
function gE(e, t, n = "data-suppressed") {
  return (Dw() ? Tw : Pi)(e, t, n);
}
ie(gE, "suppressOthers");
var vE = Object.defineProperty, Mw = (e, t) => vE(e, "name", { value: t, configurable: !0 });
function xE(e, t) {
  return e.width === t.width && e.height === t.height && e.top === t.top && e.right === t.right && e.bottom === t.bottom && e.left === t.left;
}
Mw(xE, "rectEquals");
function Hd(e, [t, n]) {
  return Math.min(n, Math.max(t, e));
}
Mw(Hd, "clamp");
var cn = function() {
  return cn = Object.assign || function(t) {
    for (var n, r = 1, o = arguments.length; r < o; r++) {
      n = arguments[r];
      for (var i in n) Object.prototype.hasOwnProperty.call(n, i) && (t[i] = n[i]);
    }
    return t;
  }, cn.apply(this, arguments);
};
function Fw(e, t) {
  var n = {};
  for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
  if (e != null && typeof Object.getOwnPropertySymbols == "function")
    for (var o = 0, r = Object.getOwnPropertySymbols(e); o < r.length; o++)
      t.indexOf(r[o]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[o]) && (n[r[o]] = e[r[o]]);
  return n;
}
function yE(e, t, n) {
  if (n || arguments.length === 2) for (var r = 0, o = t.length, i; r < o; r++)
    (i || !(r in t)) && (i || (i = Array.prototype.slice.call(t, 0, r)), i[r] = t[r]);
  return e.concat(i || Array.prototype.slice.call(t));
}
var Fl = "right-scroll-bar-position", Al = "width-before-scroll-bar", wE = "with-scroll-bars-hidden", SE = "--removed-body-scroll-bar-size";
function tu(e, t) {
  return typeof e == "function" ? e(t) : e && (e.current = t), e;
}
function jE(e, t) {
  var n = p.useState(function() {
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
var bE = typeof window < "u" ? p.useLayoutEffect : p.useEffect, Qm = /* @__PURE__ */ new WeakMap();
function CE(e, t) {
  var n = jE(null, function(r) {
    return e.forEach(function(o) {
      return tu(o, r);
    });
  });
  return bE(function() {
    var r = Qm.get(n);
    if (r) {
      var o = new Set(r), i = new Set(e), l = n.current;
      o.forEach(function(a) {
        i.has(a) || tu(a, null);
      }), i.forEach(function(a) {
        o.has(a) || tu(a, l);
      });
    }
    Qm.set(n, e);
  }, [e]), n;
}
function kE(e) {
  return e;
}
function EE(e, t) {
  t === void 0 && (t = kE);
  var n = [], r = !1, o = {
    read: function() {
      if (r)
        throw new Error("Sidecar: could not `read` from an `assigned` medium. `read` could be used only with `useMedium`.");
      return n.length ? n[n.length - 1] : e;
    },
    useMedium: function(i) {
      var l = t(i, r);
      return n.push(l), function() {
        n = n.filter(function(a) {
          return a !== l;
        });
      };
    },
    assignSyncMedium: function(i) {
      for (r = !0; n.length; ) {
        var l = n;
        n = [], l.forEach(i);
      }
      n = {
        push: function(a) {
          return i(a);
        },
        filter: function() {
          return n;
        }
      };
    },
    assignMedium: function(i) {
      r = !0;
      var l = [];
      if (n.length) {
        var a = n;
        n = [], a.forEach(i), l = n;
      }
      var c = function() {
        var h = l;
        l = [], h.forEach(i);
      }, u = function() {
        return Promise.resolve().then(c);
      };
      u(), n = {
        push: function(h) {
          l.push(h), u();
        },
        filter: function(h) {
          return l = l.filter(h), n;
        }
      };
    }
  };
  return o;
}
function NE(e) {
  e === void 0 && (e = {});
  var t = EE(null);
  return t.options = cn({ async: !0, ssr: !1 }, e), t;
}
var Aw = function(e) {
  var t = e.sideCar, n = Fw(e, ["sideCar"]);
  if (!t)
    throw new Error("Sidecar: please provide `sideCar` property to import the right car");
  var r = t.read();
  if (!r)
    throw new Error("Sidecar medium not found");
  return p.createElement(r, cn({}, n));
};
Aw.isSideCarExport = !0;
function RE(e, t) {
  return e.useMedium(t), Aw;
}
var Ow = NE(), nu = function() {
}, nc = p.forwardRef(function(e, t) {
  var n = p.useRef(null), r = p.useState({
    onScrollCapture: nu,
    onWheelCapture: nu,
    onTouchMoveCapture: nu
  }), o = r[0], i = r[1], l = e.forwardProps, a = e.children, c = e.className, u = e.removeScrollBar, h = e.enabled, f = e.shards, m = e.sideCar, d = e.noRelative, v = e.noIsolation, y = e.inert, j = e.allowPinchZoom, x = e.as, g = x === void 0 ? "div" : x, w = e.gapMode, b = Fw(e, ["forwardProps", "children", "className", "removeScrollBar", "enabled", "shards", "sideCar", "noRelative", "noIsolation", "inert", "allowPinchZoom", "as", "gapMode"]), C = m, E = CE([n, t]), k = cn(cn({}, b), o);
  return p.createElement(
    p.Fragment,
    null,
    h && p.createElement(C, { sideCar: Ow, removeScrollBar: u, shards: f, noRelative: d, noIsolation: v, inert: y, setCallbacks: i, allowPinchZoom: !!j, lockRef: n, gapMode: w }),
    l ? p.cloneElement(p.Children.only(a), cn(cn({}, k), { ref: E })) : p.createElement(g, cn({}, k, { className: c, ref: E }), a)
  );
});
nc.defaultProps = {
  enabled: !0,
  removeScrollBar: !0,
  inert: !1
};
nc.classNames = {
  fullWidth: Al,
  zeroRight: Fl
};
var PE = function() {
  if (typeof __webpack_nonce__ < "u")
    return __webpack_nonce__;
};
function _E() {
  if (!document)
    return null;
  var e = document.createElement("style");
  e.type = "text/css";
  var t = PE();
  return t && e.setAttribute("nonce", t), e;
}
function IE(e, t) {
  e.styleSheet ? e.styleSheet.cssText = t : e.appendChild(document.createTextNode(t));
}
function TE(e) {
  var t = document.head || document.getElementsByTagName("head")[0];
  t.appendChild(e);
}
var DE = function() {
  var e = 0, t = null;
  return {
    add: function(n) {
      e == 0 && (t = _E()) && (IE(t, n), TE(t)), e++;
    },
    remove: function() {
      e--, !e && t && (t.parentNode && t.parentNode.removeChild(t), t = null);
    }
  };
}, ME = function() {
  var e = DE();
  return function(t, n) {
    p.useEffect(function() {
      return e.add(t), function() {
        e.remove();
      };
    }, [t && n]);
  };
}, Lw = function() {
  var e = ME(), t = function(n) {
    var r = n.styles, o = n.dynamic;
    return e(r, o), null;
  };
  return t;
}, FE = {
  left: 0,
  top: 0,
  right: 0,
  gap: 0
}, ru = function(e) {
  return parseInt(e || "", 10) || 0;
}, AE = function(e) {
  var t = window.getComputedStyle(document.body), n = t[e === "padding" ? "paddingLeft" : "marginLeft"], r = t[e === "padding" ? "paddingTop" : "marginTop"], o = t[e === "padding" ? "paddingRight" : "marginRight"];
  return [ru(n), ru(r), ru(o)];
}, OE = function(e) {
  if (e === void 0 && (e = "margin"), typeof window > "u")
    return FE;
  var t = AE(e), n = document.documentElement.clientWidth, r = window.innerWidth;
  return {
    left: t[0],
    top: t[1],
    right: t[2],
    gap: Math.max(0, r - n + t[2] - t[0])
  };
}, LE = Lw(), Ao = "data-scroll-locked", zE = function(e, t, n, r) {
  var o = e.left, i = e.top, l = e.right, a = e.gap;
  return n === void 0 && (n = "margin"), `
  .`.concat(wE, ` {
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
    padding-top: `).concat(i, `px;
    padding-right: `).concat(l, `px;
    margin-left:0;
    margin-top:0;
    margin-right: `).concat(a, "px ").concat(r, `;
    `),
    n === "padding" && "padding-right: ".concat(a, "px ").concat(r, ";")
  ].filter(Boolean).join(""), `
  }
  
  .`).concat(Fl, ` {
    right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Al, ` {
    margin-right: `).concat(a, "px ").concat(r, `;
  }
  
  .`).concat(Fl, " .").concat(Fl, ` {
    right: 0 `).concat(r, `;
  }
  
  .`).concat(Al, " .").concat(Al, ` {
    margin-right: 0 `).concat(r, `;
  }
  
  body[`).concat(Ao, `] {
    `).concat(SE, ": ").concat(a, `px;
  }
`);
}, Zm = function() {
  var e = parseInt(document.body.getAttribute(Ao) || "0", 10);
  return isFinite(e) ? e : 0;
}, $E = function() {
  p.useEffect(function() {
    return document.body.setAttribute(Ao, (Zm() + 1).toString()), function() {
      var e = Zm() - 1;
      e <= 0 ? document.body.removeAttribute(Ao) : document.body.setAttribute(Ao, e.toString());
    };
  }, []);
}, VE = function(e) {
  var t = e.noRelative, n = e.noImportant, r = e.gapMode, o = r === void 0 ? "margin" : r;
  $E();
  var i = p.useMemo(function() {
    return OE(o);
  }, [o]);
  return p.createElement(LE, { styles: zE(i, !t, o, n ? "" : "!important") });
}, Ud = !1;
if (typeof window < "u")
  try {
    var il = Object.defineProperty({}, "passive", {
      get: function() {
        return Ud = !0, !0;
      }
    });
    window.addEventListener("test", il, il), window.removeEventListener("test", il, il);
  } catch {
    Ud = !1;
  }
var ao = Ud ? { passive: !1 } : !1, BE = function(e) {
  return e.tagName === "TEXTAREA";
}, zw = function(e, t) {
  if (!(e instanceof Element))
    return !1;
  var n = window.getComputedStyle(e);
  return (
    // not-not-scrollable
    n[t] !== "hidden" && // contains scroll inside self
    !(n.overflowY === n.overflowX && !BE(e) && n[t] === "visible")
  );
}, WE = function(e) {
  return zw(e, "overflowY");
}, HE = function(e) {
  return zw(e, "overflowX");
}, Jm = function(e, t) {
  var n = t.ownerDocument, r = t;
  do {
    typeof ShadowRoot < "u" && r instanceof ShadowRoot && (r = r.host);
    var o = $w(e, r);
    if (o) {
      var i = Vw(e, r), l = i[1], a = i[2];
      if (l > a)
        return !0;
    }
    r = r.parentNode;
  } while (r && r !== n.body);
  return !1;
}, UE = function(e) {
  var t = e.scrollTop, n = e.scrollHeight, r = e.clientHeight;
  return [
    t,
    n,
    r
  ];
}, GE = function(e) {
  var t = e.scrollLeft, n = e.scrollWidth, r = e.clientWidth;
  return [
    t,
    n,
    r
  ];
}, $w = function(e, t) {
  return e === "v" ? WE(t) : HE(t);
}, Vw = function(e, t) {
  return e === "v" ? UE(t) : GE(t);
}, KE = function(e, t) {
  return e === "h" && t === "rtl" ? -1 : 1;
}, XE = function(e, t, n, r, o) {
  var i = KE(e, window.getComputedStyle(t).direction), l = i * r, a = n.target, c = t.contains(a), u = !1, h = l > 0, f = 0, m = 0;
  do {
    if (!a)
      break;
    var d = Vw(e, a), v = d[0], y = d[1], j = d[2], x = y - j - i * v;
    (v || x) && $w(e, a) && (f += x, m += v);
    var g = a.parentNode;
    a = g && g.nodeType === Node.DOCUMENT_FRAGMENT_NODE ? g.host : g;
  } while (
    // portaled content
    !c && a !== document.body || // self content
    c && (t.contains(a) || t === a)
  );
  return (h && Math.abs(f) < 1 || !h && Math.abs(m) < 1) && (u = !0), u;
}, ll = function(e) {
  return "changedTouches" in e ? [e.changedTouches[0].clientX, e.changedTouches[0].clientY] : [0, 0];
}, eg = function(e) {
  return [e.deltaX, e.deltaY];
}, tg = function(e) {
  return e && "current" in e ? e.current : e;
}, YE = function(e, t) {
  return e[0] === t[0] && e[1] === t[1];
}, qE = function(e) {
  return `
  .block-interactivity-`.concat(e, ` {pointer-events: none;}
  .allow-interactivity-`).concat(e, ` {pointer-events: all;}
`);
}, QE = 0, co = [];
function ZE(e) {
  var t = p.useRef([]), n = p.useRef([0, 0]), r = p.useRef(), o = p.useState(QE++)[0], i = p.useState(Lw)[0], l = p.useRef(e);
  p.useEffect(function() {
    l.current = e;
  }, [e]), p.useEffect(function() {
    if (e.inert) {
      document.body.classList.add("block-interactivity-".concat(o));
      var y = yE([e.lockRef.current], (e.shards || []).map(tg), !0).filter(Boolean);
      return y.forEach(function(j) {
        return j.classList.add("allow-interactivity-".concat(o));
      }), function() {
        document.body.classList.remove("block-interactivity-".concat(o)), y.forEach(function(j) {
          return j.classList.remove("allow-interactivity-".concat(o));
        });
      };
    }
  }, [e.inert, e.lockRef.current, e.shards]);
  var a = p.useCallback(function(y, j) {
    if ("touches" in y && y.touches.length === 2 || y.type === "wheel" && y.ctrlKey)
      return !l.current.allowPinchZoom;
    var x = ll(y), g = n.current, w = "deltaX" in y ? y.deltaX : g[0] - x[0], b = "deltaY" in y ? y.deltaY : g[1] - x[1], C, E = y.target, k = Math.abs(w) > Math.abs(b) ? "h" : "v";
    if ("touches" in y && k === "h" && E.type === "range")
      return !1;
    var S = window.getSelection(), M = S && S.anchorNode, R = M ? M === E || M.contains(E) : !1;
    if (R)
      return !1;
    var D = Jm(k, E);
    if (!D)
      return !0;
    if (D ? C = k : (C = k === "v" ? "h" : "v", D = Jm(k, E)), !D)
      return !1;
    if (!r.current && "changedTouches" in y && (w || b) && (r.current = C), !C)
      return !0;
    var z = r.current || C;
    return XE(z, j, y, z === "h" ? w : b);
  }, []), c = p.useCallback(function(y) {
    var j = y;
    if (!(!co.length || co[co.length - 1] !== i)) {
      var x = "deltaY" in j ? eg(j) : ll(j), g = t.current.filter(function(C) {
        return C.name === j.type && (C.target === j.target || j.target === C.shadowParent) && YE(C.delta, x);
      })[0];
      if (g && g.should) {
        j.cancelable && j.preventDefault();
        return;
      }
      if (!g) {
        var w = (l.current.shards || []).map(tg).filter(Boolean).filter(function(C) {
          return C.contains(j.target);
        }), b = w.length > 0 ? a(j, w[0]) : !l.current.noIsolation;
        b && j.cancelable && j.preventDefault();
      }
    }
  }, []), u = p.useCallback(function(y, j, x, g) {
    var w = { name: y, delta: j, target: x, should: g, shadowParent: JE(x) };
    t.current.push(w), setTimeout(function() {
      t.current = t.current.filter(function(b) {
        return b !== w;
      });
    }, 1);
  }, []), h = p.useCallback(function(y) {
    n.current = ll(y), r.current = void 0;
  }, []), f = p.useCallback(function(y) {
    u(y.type, eg(y), y.target, a(y, e.lockRef.current));
  }, []), m = p.useCallback(function(y) {
    u(y.type, ll(y), y.target, a(y, e.lockRef.current));
  }, []);
  p.useEffect(function() {
    return co.push(i), e.setCallbacks({
      onScrollCapture: f,
      onWheelCapture: f,
      onTouchMoveCapture: m
    }), document.addEventListener("wheel", c, ao), document.addEventListener("touchmove", c, ao), document.addEventListener("touchstart", h, ao), function() {
      co = co.filter(function(y) {
        return y !== i;
      }), document.removeEventListener("wheel", c, ao), document.removeEventListener("touchmove", c, ao), document.removeEventListener("touchstart", h, ao);
    };
  }, []);
  var d = e.removeScrollBar, v = e.inert;
  return p.createElement(
    p.Fragment,
    null,
    v ? p.createElement(i, { styles: qE(o) }) : null,
    d ? p.createElement(VE, { noRelative: e.noRelative, gapMode: e.gapMode }) : null
  );
}
function JE(e) {
  for (var t = null; e !== null; )
    e instanceof ShadowRoot && (t = e.host, e = e.host), e = e.parentNode;
  return t;
}
const eN = RE(Ow, ZE);
var rc = p.forwardRef(function(e, t) {
  return p.createElement(nc, cn({}, e, { ref: t, sideCar: eN }));
});
rc.classNames = nc.classNames;
var tN = Object.defineProperty, fe = (e, t) => tN(e, "name", { value: t, configurable: !0 }), ng = {
  ItemAligned: "item-aligned",
  Popper: "popper"
}, nN = {
  RTL: "rtl"
}, rN = [" ", "Enter", "ArrowUp", "ArrowDown"], oN = [" ", "Enter"], Yo = "Select", [oc, zh, sN] = /* @__PURE__ */ Cy(Yo), [eo, dD] = /* @__PURE__ */ br(Yo, [
  sN,
  Qa
]), $h = Qa(), [iN, to] = eo(Yo), [lN, aN] = eo(Yo);
function Bw(e) {
  const {
    __scopeSelect: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: i,
    value: l,
    defaultValue: a,
    onValueChange: c,
    dir: u,
    name: h,
    autoComplete: f,
    disabled: m,
    required: d,
    form: v,
    // @ts-expect-error internal render prop used by `Select` to compose its default parts
    internal_do_not_use_render: y
  } = e, j = $h(t), [x, g] = p.useState(null), [w, b] = p.useState(null), [C, E] = p.useState(!1), k = _y(u), [S, M] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: i,
    caller: Yo
  }), [R, D] = Xo({
    prop: l,
    defaultProp: a,
    onChange: c,
    caller: Yo
  }), z = p.useRef(null), P = p.useRef(!1), [N, _] = p.useState(null), L = /* @__PURE__ */ fe((G) => {
    _({
      value: G,
      hasConsumerStoppedPropagation: P.current
    }), D(G);
  }, "handleUserSelect"), O = p.useRef(R);
  p.useEffect(() => {
    const G = v ? x == null ? void 0 : x.ownerDocument.getElementById(v) : x == null ? void 0 : x.form;
    if (G instanceof HTMLFormElement) {
      const q = /* @__PURE__ */ fe(() => D(O.current), "reset");
      return G.addEventListener("reset", q), () => G.removeEventListener("reset", q);
    }
  }, [v, x, D]);
  const T = x ? !!v || !!x.closest("form") : !0, [A, I] = p.useState(/* @__PURE__ */ new Set()), $ = pt(), F = Array.from(A).map((G) => G.props.value).join(";"), V = p.useCallback((G) => {
    I((q) => new Set(q).add(G));
  }, []), K = p.useCallback((G) => {
    I((q) => {
      const le = new Set(q);
      return le.delete(G), le;
    });
  }, []), H = {
    required: d,
    trigger: x,
    onTriggerChange: g,
    valueNode: w,
    onValueNodeChange: b,
    valueNodeHasChildren: C,
    onValueNodeHasChildrenChange: E,
    contentId: $,
    value: R,
    onValueChange: D,
    hasConsumerStoppedPropagationRef: P,
    userSelection: N,
    onUserSelect: L,
    open: S,
    onOpenChange: M,
    dir: k,
    triggerPointerDownPosRef: z,
    disabled: m,
    name: h,
    autoComplete: f,
    form: v,
    nativeOptions: A,
    nativeSelectKey: F,
    isFormControl: T
  };
  return /* @__PURE__ */ s.jsx(uw, { ...j, children: /* @__PURE__ */ s.jsx(iN, { scope: t, ...H, children: /* @__PURE__ */ s.jsx(oc.Provider, { scope: t, children: /* @__PURE__ */ s.jsx(
    lN,
    {
      scope: t,
      onNativeOptionAdd: V,
      onNativeOptionRemove: K,
      children: Uw(y) ? y(H) : n
    }
  ) }) }) });
}
fe(Bw, "SelectProvider");
var cN = /* @__PURE__ */ fe((e) => {
  const { __scopeSelect: t, children: n, ...r } = e;
  return /* @__PURE__ */ s.jsx(
    Bw,
    {
      __scopeSelect: t,
      ...r,
      internal_do_not_use_render: ({ isFormControl: o }) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        n,
        o ? /* @__PURE__ */ s.jsx(
          AN,
          {
            __scopeSelect: t
          }
        ) : null
      ] })
    }
  );
}, "Select"), uN = "SelectTrigger", dN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, disabled: o = !1, ...i } = t, l = $h(r), a = to(uN, r), c = a.disabled || o, u = je(n, a.onTriggerChange), h = zh(r), f = p.useRef("touch"), [m, d, v] = Vh((j) => {
      const x = h().filter((b) => !b.disabled), g = x.find((b) => b.value === a.value), w = Bh(x, j, g);
      w !== void 0 && a.onUserSelect(w.value);
    }), y = /* @__PURE__ */ fe((j) => {
      c || (a.onOpenChange(!0), v()), j && (a.triggerPointerDownPosRef.current = {
        x: Math.round(j.pageX),
        y: Math.round(j.pageY)
      });
    }, "handleOpen");
    return /* @__PURE__ */ s.jsx(dw, { asChild: !0, ...l, children: /* @__PURE__ */ s.jsx(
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
        "data-placeholder": ic(a.value) ? "" : void 0,
        ...i,
        ref: u,
        onClick: xe(i.onClick, (j) => {
          j.currentTarget.focus(), f.current !== "mouse" && y(j);
        }),
        onPointerDown: xe(i.onPointerDown, (j) => {
          f.current = j.pointerType;
          const x = j.target;
          x.hasPointerCapture(j.pointerId) && x.releasePointerCapture(j.pointerId), j.button === 0 && j.ctrlKey === !1 && j.pointerType === "mouse" && (y(j), j.preventDefault());
        }),
        onKeyDown: xe(i.onKeyDown, (j) => {
          const x = m.current !== "";
          !(j.ctrlKey || j.altKey || j.metaKey) && j.key.length === 1 && (a.hasConsumerStoppedPropagationRef.current = j.isPropagationStopped(), d(j.key)), !(x && j.key === " ") && rN.includes(j.key) && (y(), j.preventDefault());
        })
      }
    ) });
  }, "SelectTrigger")
), fN = "SelectPortal", [hN, pN] = eo(fN, {
  forceMount: void 0
}), mN = /* @__PURE__ */ fe((e) => {
  const { __scopeSelect: t, forceMount: n, ...r } = e;
  return /* @__PURE__ */ s.jsx(hN, { scope: e.__scopeSelect, forceMount: n, children: /* @__PURE__ */ s.jsx(Th, { asChild: !0, ...r }) });
}, "SelectPortal"), Xr = "SelectContent", gN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const r = pN(Xr, t.__scopeSelect), { forceMount: o = r.forceMount, ...i } = t, l = to(Xr, t.__scopeSelect), [a, c] = p.useState();
    return Be(() => {
      c(new DocumentFragment());
    }, []), /* @__PURE__ */ s.jsx(ns, { present: o || l.open, children: ({ present: u }) => u ? /* @__PURE__ */ s.jsx(yN, { ...i, ref: n }) : /* @__PURE__ */ s.jsx(vN, { ...i, fragment: a }) });
  }, "SelectContent")
), vN = /* @__PURE__ */ p.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const { __scopeSelect: r, children: o, fragment: i } = t;
  return i ? Mt.createPortal(
    /* @__PURE__ */ s.jsx(Ww, { scope: r, children: /* @__PURE__ */ s.jsx(oc.Slot, { scope: r, children: /* @__PURE__ */ s.jsx("div", { ref: n, children: o }) }) }),
    i
  ) : null;
}, "SelectContentFragment")), Wt = 10, [Ww, sc] = eo(Xr), xN = /* @__PURE__ */ In("SelectContent.RemoveScroll"), yN = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r } = t, {
      position: o = ng.ItemAligned,
      onCloseAutoFocus: i,
      onEscapeKeyDown: l,
      onPointerDownOutside: a,
      //
      // PopperContent props
      side: c,
      sideOffset: u,
      align: h,
      alignOffset: f,
      arrowPadding: m,
      collisionBoundary: d,
      collisionPadding: v,
      collisionStrategy: y,
      sticky: j,
      hideWhenDetached: x,
      avoidCollisions: g,
      //
      ...w
    } = t, b = to(Xr, r), [C, E] = p.useState(null), [k, S] = p.useState(null), M = je(n, E), [R, D] = p.useState(null), [z, P] = p.useState(
      null
    ), N = zh(r), [_, L] = p.useState(!1), O = p.useRef(!1), T = p.useRef(!1), A = p.useRef(!1), I = ec();
    p.useEffect(() => {
      if (C) {
        const Y = C.ownerDocument, ae = [...I.elements].filter(
          (ne) => ne.ownerDocument === Y
        ), ce = Pi(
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
    }, [C, I]), Ei();
    const $ = p.useCallback(
      (Y) => {
        const [ae, ...ce] = N().map((pe) => pe.ref.current), [re] = ce.slice(-1), ne = document.activeElement;
        for (const pe of Y)
          if (pe === ne || (pe == null || pe.scrollIntoView({ block: "nearest" }), pe === ae && k && (k.scrollTop = 0), pe === re && k && (k.scrollTop = k.scrollHeight), pe == null || pe.focus(), document.activeElement !== ne)) return;
      },
      [N, k]
    ), F = p.useCallback(
      () => $([R, C]),
      [$, R, C]
    );
    p.useEffect(() => {
      _ && F();
    }, [_, F]);
    const { onOpenChange: V, triggerPointerDownPosRef: K } = b;
    p.useEffect(() => {
      if (C) {
        let Y = { x: 0, y: 0 };
        const ae = /* @__PURE__ */ fe((re) => {
          var ne, pe;
          Y = {
            x: Math.abs(Math.round(re.pageX) - (((ne = K.current) == null ? void 0 : ne.x) ?? 0)),
            y: Math.abs(Math.round(re.pageY) - (((pe = K.current) == null ? void 0 : pe.y) ?? 0))
          };
        }, "handlePointerMove"), ce = /* @__PURE__ */ fe((re) => {
          Y.x <= 10 && Y.y <= 10 ? re.preventDefault() : re.composedPath().includes(C) || V(!1), document.removeEventListener("pointermove", ae), K.current = null;
        }, "handlePointerUp");
        return K.current !== null && (document.addEventListener("pointermove", ae), document.addEventListener("pointerup", ce, { capture: !0, once: !0 })), () => {
          document.removeEventListener("pointermove", ae), document.removeEventListener("pointerup", ce, { capture: !0 });
        };
      }
    }, [C, V, K]), p.useEffect(() => {
      const Y = /* @__PURE__ */ fe(() => V(!1), "close");
      return window.addEventListener("blur", Y), window.addEventListener("resize", Y), () => {
        window.removeEventListener("blur", Y), window.removeEventListener("resize", Y);
      };
    }, [V]);
    const [H, G] = Vh((Y) => {
      const ae = N().filter((ne) => !ne.disabled), ce = ae.find((ne) => ne.ref.current === document.activeElement), re = Bh(ae, Y, ce);
      re && setTimeout(() => {
        var ne;
        return (ne = re.ref.current) == null ? void 0 : ne.focus();
      });
    }), q = p.useCallback(
      (Y, ae, ce) => {
        const re = !T.current;
        re && (T.current = !0);
        const ne = !O.current && !ce;
        b.value !== void 0 && b.value === ae || ne ? (D(Y), ne && (O.current = !0)) : re && D(Y);
      },
      [b.value]
    ), le = p.useCallback(() => C == null ? void 0 : C.focus(), [C]), oe = p.useCallback(
      (Y, ae, ce) => {
        if (!Y) return;
        const re = !A.current;
        re && (A.current = !0);
        const ne = !O.current && !ce;
        (b.value !== void 0 && b.value === ae || ne || re) && P(Y);
      },
      [b.value]
    ), me = o === ng.Popper ? rg : wN, zn = me === rg ? {
      side: c,
      sideOffset: u,
      align: h,
      alignOffset: f,
      arrowPadding: m,
      collisionBoundary: d,
      collisionPadding: v,
      collisionStrategy: y,
      sticky: j,
      hideWhenDetached: x,
      avoidCollisions: g
    } : {};
    return /* @__PURE__ */ s.jsx(
      Ww,
      {
        scope: r,
        content: C,
        viewport: k,
        onViewportChange: S,
        itemRefCallback: q,
        selectedItem: R,
        onItemLeave: le,
        itemTextRefCallback: oe,
        focusSelectedItem: F,
        selectedItemText: z,
        position: o,
        isPositioned: _,
        searchRef: H,
        children: /* @__PURE__ */ s.jsx(Ja, { registry: I, children: /* @__PURE__ */ s.jsx(rc, { as: xN, allowPinchZoom: !0, children: /* @__PURE__ */ s.jsx(
          wh,
          {
            asChild: !0,
            trapped: b.open,
            onMountAutoFocus: (Y) => {
              Y.preventDefault();
            },
            onUnmountAutoFocus: xe(i, (Y) => {
              var ae;
              (ae = b.trigger) == null || ae.focus({ preventScroll: !0 }), Y.preventDefault();
            }),
            children: /* @__PURE__ */ s.jsx(
              vh,
              {
                asChild: !0,
                disableOutsidePointerEvents: !0,
                onEscapeKeyDown: l,
                onPointerDownOutside: a,
                onFocusOutside: (Y) => Y.preventDefault(),
                onDismiss: () => b.onOpenChange(!1),
                children: /* @__PURE__ */ s.jsx(
                  me,
                  {
                    role: "listbox",
                    id: b.contentId,
                    "data-state": b.open ? "open" : "closed",
                    dir: b.dir,
                    onContextMenu: (Y) => Y.preventDefault(),
                    ...w,
                    ...zn,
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
                    onKeyDown: xe(w.onKeyDown, (Y) => {
                      const ae = Y.ctrlKey || Y.altKey || Y.metaKey;
                      if (Y.key === "Tab" && Y.preventDefault(), !ae && Y.key.length === 1 && G(Y.key), ["ArrowUp", "ArrowDown", "Home", "End"].includes(Y.key)) {
                        let re = N().filter((ne) => !ne.disabled).map((ne) => ne.ref.current);
                        if (["ArrowUp", "End"].includes(Y.key) && (re = re.slice().reverse()), ["ArrowUp", "ArrowDown"].includes(Y.key)) {
                          const ne = Y.target, pe = re.indexOf(ne);
                          re = re.slice(pe + 1);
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
), wN = /* @__PURE__ */ p.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const { __scopeSelect: r, onPlaced: o, ...i } = t, l = to(Xr, r), a = sc(Xr, r), [c, u] = p.useState(null), [h, f] = p.useState(null), m = je(n, f), d = zh(r), v = p.useRef(!1), y = p.useRef(!0), { viewport: j, selectedItem: x, selectedItemText: g, focusSelectedItem: w } = a, b = p.useCallback(() => {
    if (l.trigger && l.valueNode && c && h && j && x && g) {
      const S = l.trigger.getBoundingClientRect(), M = h.getBoundingClientRect(), R = l.valueNode.getBoundingClientRect(), D = g.getBoundingClientRect();
      if (l.dir !== nN.RTL) {
        const Y = D.left - M.left, ae = R.left - Y, ce = S.left - ae, re = S.width + ce, ne = Math.max(re, M.width), pe = window.innerWidth - Wt, yn = Hd(ae, [
          Wt,
          // Prevents the content from going off the starting edge of the
          // viewport. It may still go off the ending edge, but this can be
          // controlled by the user since they may want to manage overflow in a
          // specific way.
          // https://github.com/radix-ui/primitives/issues/2049
          Math.max(Wt, pe - ne)
        ]);
        c.style.minWidth = re + "px", c.style.left = yn + "px";
      } else {
        const Y = M.right - D.right, ae = window.innerWidth - R.right - Y, ce = window.innerWidth - S.right - ae, re = S.width + ce, ne = Math.max(re, M.width), pe = window.innerWidth - Wt, yn = Hd(ae, [
          Wt,
          Math.max(Wt, pe - ne)
        ]);
        c.style.minWidth = re + "px", c.style.right = yn + "px";
      }
      const z = d(), P = window.innerHeight - Wt * 2, N = j.scrollHeight, _ = window.getComputedStyle(h), L = parseInt(_.borderTopWidth, 10), O = parseInt(_.paddingTop, 10), T = parseInt(_.borderBottomWidth, 10), A = parseInt(_.paddingBottom, 10), I = L + O + N + A + T, $ = Math.min(x.offsetHeight * 5, I), F = window.getComputedStyle(j), V = parseInt(F.paddingTop, 10), K = parseInt(F.paddingBottom, 10), H = S.top + S.height / 2 - Wt, G = P - H, q = x.offsetHeight / 2, le = x.offsetTop + q, oe = L + O + le, me = I - oe;
      if (oe <= H) {
        const Y = z.length > 0 && x === z[z.length - 1].ref.current;
        c.style.bottom = "0px";
        const ae = h.clientHeight - j.offsetTop - j.offsetHeight, ce = Math.max(
          G,
          q + // viewport might have padding bottom, include it to avoid a scrollable viewport
          (Y ? K : 0) + ae + T
        ), re = oe + ce;
        c.style.height = re + "px";
      } else {
        const Y = z.length > 0 && x === z[0].ref.current;
        c.style.top = "0px";
        const ce = Math.max(
          H,
          L + j.offsetTop + // viewport might have padding top, include it to avoid a scrollable viewport
          (Y ? V : 0) + q
        ) + me;
        c.style.height = ce + "px", j.scrollTop = oe - H + j.offsetTop;
      }
      c.style.margin = `${Wt}px 0`, c.style.minHeight = $ + "px", c.style.maxHeight = P + "px", o == null || o(), requestAnimationFrame(() => v.current = !0);
    }
  }, [
    d,
    l.trigger,
    l.valueNode,
    c,
    h,
    j,
    x,
    g,
    l.dir,
    o
  ]);
  Be(() => b(), [b]);
  const [C, E] = p.useState();
  Be(() => {
    h && E(window.getComputedStyle(h).zIndex);
  }, [h]);
  const k = p.useCallback(
    (S) => {
      S && y.current === !0 && (b(), w == null || w(), y.current = !1);
    },
    [b, w]
  );
  return /* @__PURE__ */ s.jsx(
    SN,
    {
      scope: r,
      contentWrapper: c,
      shouldExpandOnScrollRef: v,
      onScrollButtonChange: k,
      children: /* @__PURE__ */ s.jsx(
        "div",
        {
          ref: u,
          style: {
            display: "flex",
            flexDirection: "column",
            position: "fixed",
            zIndex: C
          },
          children: /* @__PURE__ */ s.jsx(
            ye.div,
            {
              ...i,
              ref: m,
              style: {
                // When we get the height of the content, it includes borders. If we were to set
                // the height without having `boxSizing: 'border-box'` it would be too big.
                boxSizing: "border-box",
                // We need to ensure the content doesn't get taller than the wrapper
                maxHeight: "100%",
                ...i.style
              }
            }
          )
        }
      )
    }
  );
}, "SelectItemAlignedPosition")), rg = /* @__PURE__ */ p.forwardRef(/* @__PURE__ */ fe(function(t, n) {
  const {
    __scopeSelect: r,
    align: o = "start",
    collisionPadding: i = Wt,
    ...l
  } = t, a = $h(r);
  return /* @__PURE__ */ s.jsx(
    hw,
    {
      ...a,
      ...l,
      ref: n,
      align: o,
      collisionPadding: i,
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
}, "SelectPopperPosition")), [SN, jN] = eo(Xr, {}), og = "SelectViewport", bN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, nonce: o, ...i } = t, l = sc(og, r), a = jN(og, r), c = je(n, l.onViewportChange), u = p.useRef(0);
    return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx(
        "style",
        {
          dangerouslySetInnerHTML: {
            __html: "[data-radix-select-viewport]{scrollbar-width:none;-ms-overflow-style:none;-webkit-overflow-scrolling:touch;}[data-radix-select-viewport]::-webkit-scrollbar{display:none}"
          },
          nonce: o
        }
      ),
      /* @__PURE__ */ s.jsx(oc.Slot, { scope: r, children: /* @__PURE__ */ s.jsx(
        ye.div,
        {
          "data-radix-select-viewport": "",
          role: "presentation",
          ...i,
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
            ...i.style
          },
          onScroll: xe(i.onScroll, (h) => {
            const f = h.currentTarget, { contentWrapper: m, shouldExpandOnScrollRef: d } = a;
            if (d != null && d.current && m) {
              const v = Math.abs(u.current - f.scrollTop);
              if (v > 0) {
                const y = window.innerHeight - Wt * 2, j = parseFloat(m.style.minHeight), x = parseFloat(m.style.height), g = Math.max(j, x);
                if (g < y) {
                  const w = g + v, b = Math.min(y, w), C = w - b;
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
), CN = "SelectGroup", [kN, EN] = eo(CN), NN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t, i = pt();
    return /* @__PURE__ */ s.jsx(kN, { scope: r, id: i, children: /* @__PURE__ */ s.jsx(ye.div, { role: "group", "aria-labelledby": i, ...o, ref: n }) });
  }, "SelectGroup")
), RN = "SelectLabel", PN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t, i = EN(RN, r);
    return /* @__PURE__ */ s.jsx(ye.div, { id: i.id, ...o, ref: n });
  }, "SelectLabel")
), Gd = "SelectItem", [_N, Hw] = eo(Gd), IN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const {
      __scopeSelect: r,
      value: o,
      disabled: i = !1,
      textValue: l,
      ...a
    } = t, c = to(Gd, r), u = i || c.disabled === !0, h = sc(Gd, r), f = c.value === o, [m, d] = p.useState(l ?? ""), [v, y] = p.useState(!1), j = pn(
      (C) => {
        var E;
        return (E = h.itemRefCallback) == null ? void 0 : E.call(h, C, o, u);
      }
    ), x = je(n, j), g = pt(), w = p.useRef("touch");
    function b(C) {
      c.hasConsumerStoppedPropagationRef.current = C.isPropagationStopped(), c.onUserSelect(o), c.onOpenChange(!1);
    }
    return fe(b, "handleSelect"), /* @__PURE__ */ s.jsx(
      _N,
      {
        scope: r,
        value: o,
        disabled: u,
        textId: g,
        isSelected: f,
        onItemTextChange: p.useCallback((C) => {
          d((E) => E || ((C == null ? void 0 : C.textContent) ?? "").trim());
        }, []),
        children: /* @__PURE__ */ s.jsx(
          oc.ItemSlot,
          {
            scope: r,
            value: o,
            disabled: u,
            textValue: m,
            children: /* @__PURE__ */ s.jsx(
              ye.div,
              {
                role: "option",
                "aria-labelledby": g,
                "data-highlighted": v ? "" : void 0,
                "aria-selected": f && v,
                "data-state": f ? "checked" : "unchecked",
                "aria-disabled": u || void 0,
                "data-disabled": u ? "" : void 0,
                tabIndex: u ? void 0 : -1,
                ...a,
                ref: x,
                onFocus: xe(a.onFocus, () => y(!0)),
                onBlur: xe(a.onBlur, () => y(!1)),
                onClick: xe(a.onClick, (C) => {
                  u || w.current !== "mouse" && b(C);
                }),
                onPointerUp: xe(a.onPointerUp, (C) => {
                  u || w.current === "mouse" && b(C);
                }),
                onPointerDown: xe(a.onPointerDown, (C) => {
                  w.current = C.pointerType;
                }),
                onPointerMove: xe(a.onPointerMove, (C) => {
                  var E;
                  w.current = C.pointerType, u ? (E = h.onItemLeave) == null || E.call(h) : w.current === "mouse" && C.currentTarget.focus({ preventScroll: !0 });
                }),
                onPointerLeave: xe(a.onPointerLeave, (C) => {
                  var E;
                  C.currentTarget === document.activeElement && ((E = h.onItemLeave) == null || E.call(h));
                }),
                onKeyDown: xe(a.onKeyDown, (C) => {
                  var k;
                  u || C.target !== C.currentTarget || ((k = h.searchRef) == null ? void 0 : k.current) !== "" && C.key === " " || (oN.includes(C.key) && b(C), C.key === " " && C.preventDefault());
                })
              }
            )
          }
        )
      }
    );
  }, "SelectItem")
), al = "SelectItemText", TN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, className: o, style: i, ...l } = t, a = to(al, r), c = sc(al, r), u = Hw(al, r), h = aN(al, r), [f, m] = p.useState(null), d = pn(
      (w) => {
        var b;
        return (b = c.itemTextRefCallback) == null ? void 0 : b.call(c, w, u.value, u.disabled);
      }
    ), v = je(
      n,
      m,
      u.onItemTextChange,
      d
    ), y = f == null ? void 0 : f.textContent, j = p.useMemo(
      () => /* @__PURE__ */ s.jsx("option", { value: u.value, disabled: u.disabled, children: y }, u.value),
      [u.disabled, u.value, y]
    ), { onNativeOptionAdd: x, onNativeOptionRemove: g } = h;
    return Be(() => (x(j), () => g(j)), [x, g, j]), /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx(ye.span, { id: u.textId, ...l, ref: v }),
      u.isSelected && a.valueNode && !a.valueNodeHasChildren && !ic(a.value) ? Mt.createPortal(l.children, a.valueNode) : null
    ] });
  }, "SelectItemText")
), DN = "SelectItemIndicator", MN = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function(t, n) {
    const { __scopeSelect: r, ...o } = t;
    return Hw(DN, r).isSelected ? /* @__PURE__ */ s.jsx(ye.span, { "aria-hidden": !0, ...o, ref: n }) : null;
  }, "SelectItemIndicator")
), FN = "SelectBubbleInput", AN = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ fe(function({ __scopeSelect: t, ...n }, r) {
    const o = to(FN, t), { value: i, onValueChange: l, required: a, disabled: c, name: u, autoComplete: h, form: f, userSelection: m } = o, { nativeOptions: d, nativeSelectKey: v } = o, y = p.useRef(null), j = je(r, y), x = i ?? "", g = p.useRef(x), w = p.useRef(m), b = p.useRef(!1), C = Array.from(d).some(
      (E) => (E.props.value ?? "") === ""
    );
    return p.useEffect(() => {
      const E = y.current;
      if (!E) return;
      const k = window.HTMLSelectElement.prototype, M = Object.getOwnPropertyDescriptor(
        k,
        "value"
      ).set, R = m !== null && m !== w.current;
      w.current = m;
      const D = g.current !== x;
      g.current = x;
      const z = R && D;
      if (R && !D && m.value !== x && !m.hasConsumerStoppedPropagation && M) {
        b.current = !0;
        try {
          M.call(E, m.value), E.dispatchEvent(new Event("change", { bubbles: !0 }));
        } finally {
          b.current = !1, M.call(E, x);
        }
        return;
      }
      const P = z && !m.hasConsumerStoppedPropagation;
      if (D && M) {
        const N = new Event("change", { bubbles: P });
        M.call(E, x), E.dispatchEvent(N);
      }
    }, [x, m]), /* @__PURE__ */ s.jsxs(
      ye.select,
      {
        "aria-hidden": !0,
        required: a,
        tabIndex: -1,
        name: u,
        autoComplete: h,
        disabled: c,
        form: f,
        onChange: (E) => {
          b.current || l(E.target.value);
        },
        ...n,
        style: { ...dE, ...n.style },
        ref: j,
        defaultValue: x,
        children: [
          ic(i) && !C ? /* @__PURE__ */ s.jsx("option", { value: "" }) : null,
          Array.from(d)
        ]
      },
      v
    );
  }, "SelectBubbleInput")
);
function Uw(e) {
  return typeof e == "function";
}
fe(Uw, "isFunction");
function ic(e) {
  return e === "" || e === void 0;
}
fe(ic, "shouldShowPlaceholder");
function Vh(e) {
  const t = pn(e), n = p.useRef(""), r = p.useRef(0), o = p.useCallback(
    (l) => {
      const a = n.current + l;
      t(a);
      function c(u) {
        n.current = u, window.clearTimeout(r.current), u !== "" && (r.current = window.setTimeout(() => c(""), 1e3));
      }
      fe(c, "updateSearch"), c(a);
    },
    [t]
  ), i = p.useCallback(() => {
    n.current = "", window.clearTimeout(r.current);
  }, []);
  return p.useEffect(() => () => window.clearTimeout(r.current), []), [n, o, i];
}
fe(Vh, "useTypeaheadSearch");
function Bh(e, t, n) {
  const o = t.length > 1 && Array.from(t).every((u) => u === t[0]) ? t[0] : t, i = n ? e.indexOf(n) : -1;
  let l = Gw(e, Math.max(i, 0));
  o.length === 1 && (l = l.filter((u) => u !== n));
  const c = l.find(
    (u) => u.textValue.toLowerCase().startsWith(o.toLowerCase())
  );
  return c !== n ? c : void 0;
}
fe(Bh, "findNextItem");
function Gw(e, t) {
  return e.map((n, r) => e[(t + r) % e.length]);
}
fe(Gw, "wrapArray");
var ON = Object.defineProperty, Wh = (e, t) => ON(e, "name", { value: t, configurable: !0 }), ou = !1;
function Kw() {
  const [e, t] = p.useState(ou);
  return p.useEffect(() => {
    ou || (ou = !0, t(!0));
  }, []), e;
}
Wh(Kw, "useIsHydrated");
var Xw = mn[" useSyncExternalStore ".trim().toString()];
function Yw() {
  return () => {
  };
}
Wh(Yw, "subscribe");
function qw() {
  return Xw(
    Yw,
    () => !0,
    () => !1
  );
}
Wh(qw, "useIsHydratedModern");
var LN = typeof Xw == "function" ? qw : Kw, zN = Object.defineProperty, gr = (e, t) => zN(e, "name", { value: t, configurable: !0 }), Hh = "Switch", [$N, fD] = /* @__PURE__ */ br(Hh), [VN, Uh] = $N(Hh);
function Qw(e) {
  const {
    __scopeSwitch: t,
    checked: n,
    children: r,
    defaultChecked: o,
    disabled: i,
    form: l,
    name: a,
    onCheckedChange: c,
    required: u,
    value: h = "on",
    // @ts-expect-error
    internal_do_not_use_render: f
  } = e, [m, d] = Xo({
    prop: n,
    defaultProp: o ?? !1,
    onChange: c,
    caller: Hh
  }), [v, y] = p.useState(null), [j, x] = p.useState(null), [g, w] = p.useState(null), b = LN(), C = v ? !!l || !!v.closest("form") : (
    // We set this to true by default so that events bubble to forms without JS (SSR)
    !b
  ), E = {
    checked: m,
    setChecked: d,
    disabled: i,
    control: v,
    setControl: y,
    name: a,
    form: l,
    value: h,
    userClick: g,
    onUserClick: w,
    required: u,
    defaultChecked: o,
    isFormControl: C,
    bubbleInput: j,
    setBubbleInput: x
  };
  return /* @__PURE__ */ s.jsx(VN, { scope: t, ...E, children: Zw(f) ? f(E) : r });
}
gr(Qw, "SwitchProvider");
var BN = "SwitchTrigger", WN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ gr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: i,
      form: l,
      value: a,
      disabled: c,
      checked: u,
      required: h,
      setControl: f,
      setChecked: m,
      onUserClick: d,
      isFormControl: v,
      bubbleInput: y
    } = Uh(BN, t), j = je(o, f), x = p.useRef(u);
    return p.useEffect(() => {
      const g = l ? i == null ? void 0 : i.ownerDocument.getElementById(l) : i == null ? void 0 : i.form;
      if (g instanceof HTMLFormElement) {
        const w = /* @__PURE__ */ gr(() => m(x.current), "reset");
        return g.addEventListener("reset", w), () => g.removeEventListener("reset", w);
      }
    }, [i, l, m]), /* @__PURE__ */ s.jsx(
      ye.button,
      {
        type: "button",
        role: "switch",
        "aria-checked": u,
        "aria-required": h,
        "data-state": Gh(u),
        "data-disabled": c ? "" : void 0,
        disabled: c,
        value: a,
        ...r,
        ref: j,
        onClick: xe(n, (g) => {
          const w = g.isPropagationStopped();
          d({ requestedChecked: !u, hasConsumerStoppedPropagation: w }), m((b) => !b), y && v && (w || g.stopPropagation());
        })
      }
    );
  }, "SwitchTrigger")
), HN = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ gr(function(t, n) {
    const {
      __scopeSwitch: r,
      name: o,
      checked: i,
      defaultChecked: l,
      required: a,
      disabled: c,
      value: u,
      onCheckedChange: h,
      form: f,
      ...m
    } = t;
    return /* @__PURE__ */ s.jsx(
      Qw,
      {
        __scopeSwitch: r,
        checked: i,
        defaultChecked: l,
        disabled: c,
        required: a,
        onCheckedChange: h,
        name: o,
        form: f,
        value: u,
        internal_do_not_use_render: ({ isFormControl: d }) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx(
            WN,
            {
              ...m,
              ref: n,
              __scopeSwitch: r
            }
          ),
          d && /* @__PURE__ */ s.jsx(
            XN,
            {
              __scopeSwitch: r
            }
          )
        ] })
      }
    );
  }, "Switch")
), UN = "SwitchThumb", GN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ gr(function(t, n) {
    const { __scopeSwitch: r, ...o } = t, i = Uh(UN, r);
    return /* @__PURE__ */ s.jsx(
      ye.span,
      {
        "data-state": Gh(i.checked),
        "data-disabled": i.disabled ? "" : void 0,
        ...o,
        ref: n
      }
    );
  }, "SwitchThumb")
), KN = "SwitchBubbleInput", XN = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ gr(function({ __scopeSwitch: t, onClick: n, ...r }, o) {
    const {
      control: i,
      userClick: l,
      checked: a,
      defaultChecked: c,
      required: u,
      disabled: h,
      name: f,
      value: m,
      form: d,
      bubbleInput: v,
      setBubbleInput: y
    } = Uh(KN, t), j = je(o, y), x = Ih(i), g = p.useRef(!1), w = p.useRef(a), b = p.useRef(l), C = p.useRef(null);
    p.useEffect(() => {
      const k = v;
      if (!k) return;
      const S = window.HTMLInputElement.prototype, R = Object.getOwnPropertyDescriptor(
        S,
        "checked"
      ).set;
      if (!R)
        return;
      const D = w.current !== a;
      w.current = a;
      const z = l !== null && l !== b.current;
      if (b.current = l, z)
        C.current = D ? null : l, D && R.call(k, a), k.dispatchEvent(
          new Event("click", { bubbles: !l.hasConsumerStoppedPropagation })
        );
      else if (D) {
        const P = C.current;
        C.current = null;
        const N = (P == null ? void 0 : P.requestedChecked) === a;
        g.current = !0, R.call(k, a), k.dispatchEvent(
          new Event("click", {
            bubbles: !(N && P.hasConsumerStoppedPropagation)
          })
        ), g.current = !1;
      }
    }, [v, a, l]);
    const E = p.useRef(a);
    return /* @__PURE__ */ s.jsx(
      ye.input,
      {
        type: "checkbox",
        "aria-hidden": !0,
        defaultChecked: c ?? E.current,
        required: u,
        disabled: h,
        name: f,
        value: m,
        form: d,
        ...r,
        tabIndex: -1,
        ref: j,
        onClick: xe(n, (k) => {
          g.current && k.stopPropagation();
        }),
        style: {
          ...r.style,
          ...x,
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
function Zw(e) {
  return typeof e == "function";
}
gr(Zw, "isFunction");
function Gh(e) {
  return e ? "checked" : "unchecked";
}
gr(Gh, "getState");
var YN = Object.defineProperty, An = (e, t) => YN(e, "name", { value: t, configurable: !0 }), Kh = "Popover", [Jw, hD] = /* @__PURE__ */ br(Kh, [
  Qa
]), Xh = Qa(), [qN, rs] = Jw(Kh), QN = /* @__PURE__ */ An((e) => {
  const {
    __scopePopover: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: i,
    modal: l = !1
  } = e, a = Xh(t), c = p.useRef(null), [u, h] = p.useState(!1), [f, m] = p.useState(0), [d, v] = p.useState(0), [y, j] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: i,
    caller: Kh
  });
  return /* @__PURE__ */ s.jsx(uw, { ...a, children: /* @__PURE__ */ s.jsx(
    qN,
    {
      scope: t,
      contentId: pt(),
      titleId: pt(),
      descriptionId: pt(),
      titlePresent: f > 0,
      descriptionPresent: d > 0,
      setTitleCount: m,
      setDescriptionCount: v,
      triggerRef: c,
      open: y,
      onOpenChange: j,
      onOpenToggle: p.useCallback(() => j((x) => !x), [j]),
      hasCustomAnchor: u,
      onCustomAnchorAdd: p.useCallback(() => h(!0), []),
      onCustomAnchorRemove: p.useCallback(() => h(!1), []),
      modal: l,
      children: n
    }
  ) });
}, "Popover"), ZN = "PopoverTrigger", JN = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ An(function(t, n) {
    const { __scopePopover: r, ...o } = t, i = rs(ZN, r), l = Xh(r), a = je(n, i.triggerRef), c = /* @__PURE__ */ s.jsx(
      ye.button,
      {
        type: "button",
        "aria-haspopup": "dialog",
        "aria-expanded": i.open,
        "aria-controls": i.open ? i.contentId : void 0,
        "data-state": Yh(i.open),
        ...o,
        ref: a,
        onClick: xe(t.onClick, i.onOpenToggle)
      }
    );
    return i.hasCustomAnchor ? c : /* @__PURE__ */ s.jsx(dw, { asChild: !0, ...l, children: c });
  }, "PopoverTrigger")
), eS = "PopoverPortal", [eR, tR] = Jw(eS, {
  forceMount: void 0
}), nR = /* @__PURE__ */ An((e) => {
  const { __scopePopover: t, forceMount: n, children: r, container: o } = e, i = rs(eS, t);
  return /* @__PURE__ */ s.jsx(eR, { scope: t, forceMount: n, children: /* @__PURE__ */ s.jsx(ns, { present: n || i.open, children: /* @__PURE__ */ s.jsx(Th, { asChild: !0, container: o, children: r }) }) });
}, "PopoverPortal"), pi = "PopoverContent", rR = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ An(function(t, n) {
    const r = tR(pi, t.__scopePopover), { forceMount: o = r.forceMount, ...i } = t, l = rs(pi, t.__scopePopover);
    return /* @__PURE__ */ s.jsx(ns, { present: o || l.open, children: l.modal ? /* @__PURE__ */ s.jsx(sR, { ...i, ref: n }) : /* @__PURE__ */ s.jsx(iR, { ...i, ref: n }) });
  }, "PopoverContent")
), oR = /* @__PURE__ */ In("PopoverContent.RemoveScroll"), sR = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ An(function(t, n) {
    const r = rs(pi, t.__scopePopover), o = p.useRef(null), i = je(n, o), l = p.useRef(!1);
    Ei();
    const { nodes: a, registry: c } = jh(), u = ec();
    return p.useEffect(() => {
      const h = o.current;
      if (h) {
        const f = h.ownerDocument, m = [...u.elements].filter(
          (y) => y.ownerDocument === f
        ), d = Pi(
          /* @__PURE__ */ new Set([h, ...m]),
          f.body
        ), v = u.subscribe((y) => {
          if (y.ownerDocument === f)
            return d.keep(y);
        });
        return () => {
          v(), d();
        };
      }
    }, [u]), /* @__PURE__ */ s.jsx(Ja, { registry: u, children: /* @__PURE__ */ s.jsx(
      rc,
      {
        as: oR,
        allowPinchZoom: !0,
        shards: p.useMemo(
          () => [o, ...a.map((h) => ({ current: h }))],
          [o, a]
        ),
        children: /* @__PURE__ */ s.jsx(
          tS,
          {
            ...t,
            ref: i,
            branchNodes: a,
            branchRegistry: c,
            trapFocus: r.open,
            disableOutsidePointerEvents: !0,
            onCloseAutoFocus: xe(t.onCloseAutoFocus, (h) => {
              var f;
              h.preventDefault(), l.current || (f = r.triggerRef.current) == null || f.focus();
            }),
            onPointerDownOutside: xe(
              t.onPointerDownOutside,
              (h) => {
                const f = h.detail.originalEvent, m = f.button === 0 && f.ctrlKey === !0, d = f.button === 2 || m;
                l.current = d;
              },
              { checkForDefaultPrevented: !1 }
            ),
            onFocusOutside: xe(
              t.onFocusOutside,
              (h) => h.preventDefault(),
              { checkForDefaultPrevented: !1 }
            )
          }
        )
      }
    ) });
  }, "PopoverContentModal")
), iR = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ An(function(t, n) {
    const r = rs(pi, t.__scopePopover), o = p.useRef(!1), i = p.useRef(!1);
    return /* @__PURE__ */ s.jsx(
      tS,
      {
        ...t,
        ref: n,
        trapFocus: !1,
        disableOutsidePointerEvents: !1,
        onCloseAutoFocus: (l) => {
          var a, c;
          (a = t.onCloseAutoFocus) == null || a.call(t, l), l.defaultPrevented || (o.current || (c = r.triggerRef.current) == null || c.focus(), l.preventDefault()), o.current = !1, i.current = !1;
        },
        onInteractOutside: (l) => {
          var u, h;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (i.current = !0));
          const a = l.target;
          ((h = r.triggerRef.current) == null ? void 0 : h.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && i.current && l.preventDefault();
        }
      }
    );
  }, "PopoverContentNonModal")
), tS = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ An(function(t, n) {
    const {
      __scopePopover: r,
      trapFocus: o,
      onOpenAutoFocus: i,
      onCloseAutoFocus: l,
      disableOutsidePointerEvents: a,
      onEscapeKeyDown: c,
      onPointerDownOutside: u,
      onFocusOutside: h,
      onInteractOutside: f,
      "aria-describedby": m,
      branchNodes: d,
      branchRegistry: v,
      ...y
    } = t, j = rs(pi, r), x = Xh(r), [g, w] = p.useState(null), b = je(n, w);
    return $y(g), /* @__PURE__ */ s.jsx(Sh, { registry: v, children: /* @__PURE__ */ s.jsx(
      wh,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: d,
        onMountAutoFocus: i,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ s.jsx(
          vh,
          {
            asChild: !0,
            disableOutsidePointerEvents: a,
            onInteractOutside: f,
            onEscapeKeyDown: c,
            onPointerDownOutside: u,
            onFocusOutside: h,
            onDismiss: () => j.onOpenChange(!1),
            deferPointerDownOutside: !0,
            children: /* @__PURE__ */ s.jsx(
              hw,
              {
                "data-state": Yh(j.open),
                role: "dialog",
                id: j.contentId,
                "aria-labelledby": j.titlePresent ? j.titleId : void 0,
                "aria-describedby": j.descriptionPresent ? nS(m, j.descriptionId) : m,
                ...x,
                ...y,
                ref: b,
                style: {
                  ...y.style,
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
function Yh(e) {
  return e ? "open" : "closed";
}
An(Yh, "getState");
function nS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of String(n).trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
An(nS, "concatAriaDescribedby");
var sg = 1, lR = 0.9, aR = 0.8, cR = 0.17, su = 0.1, iu = 0.999, uR = 0.9999, dR = 0.99, fR = /[\\\/_+.#"@\[\(\{&]/, hR = /[\\\/_+.#"@\[\(\{&]/g, pR = /[\s-]/, rS = /[\s-]/g;
function Kd(e, t, n, r, o, i, l) {
  if (i === t.length) return o === e.length ? sg : dR;
  var a = `${o},${i}`;
  if (l[a] !== void 0) return l[a];
  for (var c = r.charAt(i), u = n.indexOf(c, o), h = 0, f, m, d, v; u >= 0; ) f = Kd(e, t, n, r, u + 1, i + 1, l), f > h && (u === o ? f *= sg : fR.test(e.charAt(u - 1)) ? (f *= aR, d = e.slice(o, u - 1).match(hR), d && o > 0 && (f *= Math.pow(iu, d.length))) : pR.test(e.charAt(u - 1)) ? (f *= lR, v = e.slice(o, u - 1).match(rS), v && o > 0 && (f *= Math.pow(iu, v.length))) : (f *= cR, o > 0 && (f *= Math.pow(iu, u - o))), e.charAt(u) !== t.charAt(i) && (f *= uR)), (f < su && n.charAt(u - 1) === r.charAt(i + 1) || r.charAt(i + 1) === r.charAt(i) && n.charAt(u - 1) !== r.charAt(i)) && (m = Kd(e, t, n, r, u + 1, i + 2, l), m * su > f && (f = m * su)), f > h && (h = f), u = n.indexOf(c, u + 1);
  return l[a] = h, h;
}
function ig(e) {
  return e.toLowerCase().replace(rS, " ");
}
function mR(e, t, n) {
  return e = n && n.length > 0 ? `${e + " " + n.join(" ")}` : e, Kd(e, t, ig(e), ig(t), 0, 0, {});
}
var gR = Object.defineProperty, tn = (e, t) => gR(e, "name", { value: t, configurable: !0 }), qh = "Dialog", [oS, pD] = /* @__PURE__ */ br(qh), [vR, no] = oS(qh), xR = /* @__PURE__ */ tn((e) => {
  const {
    __scopeDialog: t,
    children: n,
    open: r,
    defaultOpen: o,
    onOpenChange: i,
    modal: l = !0
  } = e, a = p.useRef(null), c = p.useRef(null), { nodes: u, registry: h } = jh(), [f, m] = Xo({
    prop: r,
    defaultProp: o ?? !1,
    onChange: i,
    caller: qh
  }), d = pt(), v = pt(), [y, j] = p.useState(d), [x, g] = p.useState(v), [w, b] = p.useState(() => /* @__PURE__ */ new Set()), [C, E] = p.useState(0);
  return /* @__PURE__ */ s.jsx(
    vR,
    {
      scope: t,
      triggerRef: a,
      contentRef: c,
      contentId: x || v,
      setContentId: g,
      titleId: y || d,
      setTitleId: j,
      descriptionIds: w,
      setDescriptionIds: b,
      titlePresent: C > 0,
      descriptionPresent: w.size > 0,
      setTitleCount: E,
      open: f,
      onOpenChange: m,
      onOpenToggle: p.useCallback(() => m((k) => !k), [m]),
      modal: l,
      branchNodes: u,
      branchRegistry: h,
      children: n
    }
  );
}, "Dialog"), sS = "DialogPortal", [yR, iS] = oS(sS, {
  forceMount: void 0
}), wR = /* @__PURE__ */ tn((e) => {
  const { __scopeDialog: t, forceMount: n, children: r, container: o } = e, i = no(sS, t);
  return /* @__PURE__ */ s.jsx(yR, { scope: t, forceMount: n, children: p.Children.map(r, (l) => /* @__PURE__ */ s.jsx(ns, { present: n || i.open, children: /* @__PURE__ */ s.jsx(Th, { asChild: !0, container: o, children: l }) })) });
}, "DialogPortal"), Xd = "DialogOverlay", SR = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ tn(function(t, n) {
    const r = iS(Xd, t.__scopeDialog), { forceMount: o = r.forceMount, ...i } = t, l = no(Xd, t.__scopeDialog);
    return l.modal ? /* @__PURE__ */ s.jsx(ns, { present: o || l.open, children: /* @__PURE__ */ s.jsx(bR, { ...i, ref: n }) }) : null;
  }, "DialogOverlay")
), jR = /* @__PURE__ */ In("DialogOverlay.RemoveScroll"), bR = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const { __scopeDialog: r, ...o } = t, i = no(Xd, r), l = Ay(), a = je(n, l);
    return (
      // Make sure `Content` is scrollable even when it doesn't live inside
      // `RemoveScroll` (eg. when `Overlay` and `Content` are siblings). Nested
      // layers are registered as branches and added as shards so they remain
      // scrollable too. See https://github.com/radix-ui/primitives/issues/3423
      /* @__PURE__ */ s.jsx(
        rc,
        {
          as: jR,
          allowPinchZoom: !0,
          shards: p.useMemo(
            () => [i.contentRef, ...i.branchNodes.map((c) => ({ current: c }))],
            [i.contentRef, i.branchNodes]
          ),
          children: /* @__PURE__ */ s.jsx(
            ye.div,
            {
              "data-state": Qh(i.open),
              ...o,
              ref: a,
              style: { pointerEvents: "auto", ...o.style }
            }
          )
        }
      )
    );
  }, "DialogOverlayImpl")
), mi = "DialogContent", CR = /* @__PURE__ */ p.forwardRef(
  /* @__PURE__ */ tn(function(t, n) {
    const r = iS(mi, t.__scopeDialog), { forceMount: o = r.forceMount, ...i } = t, l = no(mi, t.__scopeDialog);
    return /* @__PURE__ */ s.jsx(ns, { present: o || l.open, children: l.modal ? /* @__PURE__ */ s.jsx(kR, { ...i, ref: n }) : /* @__PURE__ */ s.jsx(ER, { ...i, ref: n }) });
  }, "DialogContent")
), kR = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const r = no(mi, t.__scopeDialog), o = p.useRef(null), i = je(n, r.contentRef, o), l = ec();
    return p.useEffect(() => {
      const a = o.current;
      if (a) {
        const c = a.ownerDocument, u = [...l.elements].filter(
          (m) => m.ownerDocument === c
        ), h = Pi(
          /* @__PURE__ */ new Set([a, ...u]),
          c.body
        ), f = l.subscribe((m) => {
          if (m.ownerDocument === c)
            return h.keep(m);
        });
        return () => {
          f(), h();
        };
      }
    }, [l]), /* @__PURE__ */ s.jsx(Ja, { registry: l, children: /* @__PURE__ */ s.jsx(
      lS,
      {
        ...t,
        ref: i,
        trapFocus: r.open,
        disableOutsidePointerEvents: r.open,
        onCloseAutoFocus: xe(t.onCloseAutoFocus, (a) => {
          var c;
          a.preventDefault(), (c = r.triggerRef.current) == null || c.focus();
        }),
        onPointerDownOutside: xe(t.onPointerDownOutside, (a) => {
          const c = a.detail.originalEvent, u = c.button === 0 && c.ctrlKey === !0;
          (c.button === 2 || u) && a.preventDefault();
        }),
        onFocusOutside: xe(
          t.onFocusOutside,
          (a) => a.preventDefault()
        )
      }
    ) });
  }, "DialogContentModal")
), ER = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const r = no(mi, t.__scopeDialog), o = p.useRef(!1), i = p.useRef(!1);
    return /* @__PURE__ */ s.jsx(
      lS,
      {
        ...t,
        ref: n,
        trapFocus: !1,
        disableOutsidePointerEvents: !1,
        onCloseAutoFocus: (l) => {
          var a, c;
          (a = t.onCloseAutoFocus) == null || a.call(t, l), l.defaultPrevented || (o.current || (c = r.triggerRef.current) == null || c.focus(), l.preventDefault()), o.current = !1, i.current = !1;
        },
        onInteractOutside: (l) => {
          var u, h;
          (u = t.onInteractOutside) == null || u.call(t, l), l.defaultPrevented || (o.current = !0, l.detail.originalEvent.type === "pointerdown" && (i.current = !0));
          const a = l.target;
          ((h = r.triggerRef.current) == null ? void 0 : h.contains(a)) && l.preventDefault(), l.detail.originalEvent.type === "focusin" && i.current && l.preventDefault();
        }
      }
    );
  }, "DialogContentNonModal")
), lS = /* @__PURE__ */ p.forwardRef(
  // blank line to reduce diff noise
  /* @__PURE__ */ tn(function(t, n) {
    const {
      __scopeDialog: r,
      trapFocus: o,
      onOpenAutoFocus: i,
      onCloseAutoFocus: l,
      "aria-describedby": a,
      children: c,
      id: u,
      ...h
    } = t, f = no(mi, r);
    Ei();
    const { setContentId: m } = f;
    return Be(() => (m(cS(u) || void 0), () => m(void 0)), [u, m]), /* @__PURE__ */ s.jsx(Sh, { registry: f.branchRegistry, children: /* @__PURE__ */ s.jsx(
      wh,
      {
        asChild: !0,
        loop: !0,
        trapped: o,
        branches: f.branchNodes,
        onMountAutoFocus: i,
        onUnmountAutoFocus: l,
        children: /* @__PURE__ */ s.jsx(
          vh,
          {
            role: "dialog",
            id: f.contentId,
            "aria-labelledby": f.titlePresent ? f.titleId : void 0,
            "aria-describedby": f.descriptionPresent ? aS(a, ...f.descriptionIds) : a,
            "data-state": Qh(f.open),
            ...h,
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
function aS(...e) {
  const t = /* @__PURE__ */ new Set();
  for (const n of e)
    if (typeof n == "string")
      for (const r of n.trim().split(/\s+/))
        r && t.add(r);
  return t.size > 0 ? Array.from(t).join(" ") : void 0;
}
tn(aS, "concatAriaDescribedby");
function Qh(e) {
  return e ? "open" : "closed";
}
tn(Qh, "getState");
function cS(e) {
  return typeof e == "number" ? String(e) : e;
}
tn(cS, "toValidId");
var ys = '[cmdk-group=""]', lu = '[cmdk-group-items=""]', NR = '[cmdk-group-heading=""]', uS = '[cmdk-item=""]', lg = `${uS}:not([aria-disabled="true"])`, Yd = "cmdk-item-select", go = "data-value", RR = (e, t, n) => mR(e, t, n), dS = p.createContext(void 0), _i = () => p.useContext(dS), fS = p.createContext(void 0), Zh = () => p.useContext(fS), hS = p.createContext(void 0), pS = p.forwardRef((e, t) => {
  let n = vo(() => {
    var F, V;
    return { search: "", value: (V = (F = e.value) != null ? F : e.defaultValue) != null ? V : "", selectedItemId: void 0, filtered: { count: 0, items: /* @__PURE__ */ new Map(), groups: /* @__PURE__ */ new Set() } };
  }), r = vo(() => /* @__PURE__ */ new Set()), o = vo(() => /* @__PURE__ */ new Map()), i = vo(() => /* @__PURE__ */ new Map()), l = vo(() => /* @__PURE__ */ new Set()), a = mS(e), { label: c, children: u, value: h, onValueChange: f, filter: m, shouldFilter: d, loop: v, disablePointerSelection: y = !1, vimBindings: j = !0, ...x } = e, g = pt(), w = pt(), b = pt(), C = p.useRef(null), E = zR();
  Yr(() => {
    if (h !== void 0) {
      let F = h.trim();
      n.current.value = F, k.emit();
    }
  }, [h]), Yr(() => {
    E(6, P);
  }, []);
  let k = p.useMemo(() => ({ subscribe: (F) => (l.current.add(F), () => l.current.delete(F)), snapshot: () => n.current, setState: (F, V, K) => {
    var H, G, q, le;
    if (!Object.is(n.current[F], V)) {
      if (n.current[F] = V, F === "search") z(), R(), E(1, D);
      else if (F === "value") {
        if (document.activeElement.hasAttribute("cmdk-input") || document.activeElement.hasAttribute("cmdk-root")) {
          let oe = document.getElementById(b);
          oe ? oe.focus() : (H = document.getElementById(g)) == null || H.focus();
        }
        if (E(7, () => {
          var oe;
          n.current.selectedItemId = (oe = N()) == null ? void 0 : oe.id, k.emit();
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
  } }), []), S = p.useMemo(() => ({ value: (F, V, K) => {
    var H;
    V !== ((H = i.current.get(F)) == null ? void 0 : H.value) && (i.current.set(F, { value: V, keywords: K }), n.current.filtered.items.set(F, M(V, K)), E(2, () => {
      R(), k.emit();
    }));
  }, item: (F, V) => (r.current.add(F), V && (o.current.has(V) ? o.current.get(V).add(F) : o.current.set(V, /* @__PURE__ */ new Set([F]))), E(3, () => {
    z(), R(), n.current.value || D(), k.emit();
  }), () => {
    i.current.delete(F), r.current.delete(F), n.current.filtered.items.delete(F);
    let K = N();
    E(4, () => {
      z(), (K == null ? void 0 : K.getAttribute("id")) === F && D(), k.emit();
    });
  }), group: (F) => (o.current.has(F) || o.current.set(F, /* @__PURE__ */ new Set()), () => {
    i.current.delete(F), o.current.delete(F);
  }), filter: () => a.current.shouldFilter, label: c || e["aria-label"], getDisablePointerSelection: () => a.current.disablePointerSelection, listId: g, inputId: b, labelId: w, listInnerRef: C }), []);
  function M(F, V) {
    var K, H;
    let G = (H = (K = a.current) == null ? void 0 : K.filter) != null ? H : RR;
    return F ? G(F, n.current.search, V) : 0;
  }
  function R() {
    if (!n.current.search || a.current.shouldFilter === !1) return;
    let F = n.current.filtered.items, V = [];
    n.current.filtered.groups.forEach((H) => {
      let G = o.current.get(H), q = 0;
      G.forEach((le) => {
        let oe = F.get(le);
        q = Math.max(oe, q);
      }), V.push([H, q]);
    });
    let K = C.current;
    _().sort((H, G) => {
      var q, le;
      let oe = H.getAttribute("id"), me = G.getAttribute("id");
      return ((q = F.get(me)) != null ? q : 0) - ((le = F.get(oe)) != null ? le : 0);
    }).forEach((H) => {
      let G = H.closest(lu);
      G ? G.appendChild(H.parentElement === G ? H : H.closest(`${lu} > *`)) : K.appendChild(H.parentElement === K ? H : H.closest(`${lu} > *`));
    }), V.sort((H, G) => G[1] - H[1]).forEach((H) => {
      var G;
      let q = (G = C.current) == null ? void 0 : G.querySelector(`${ys}[${go}="${encodeURIComponent(H[0])}"]`);
      q == null || q.parentElement.appendChild(q);
    });
  }
  function D() {
    let F = _().find((K) => K.getAttribute("aria-disabled") !== "true"), V = F == null ? void 0 : F.getAttribute(go);
    k.setState("value", V || void 0);
  }
  function z() {
    var F, V, K, H;
    if (!n.current.search || a.current.shouldFilter === !1) {
      n.current.filtered.count = r.current.size;
      return;
    }
    n.current.filtered.groups = /* @__PURE__ */ new Set();
    let G = 0;
    for (let q of r.current) {
      let le = (V = (F = i.current.get(q)) == null ? void 0 : F.value) != null ? V : "", oe = (H = (K = i.current.get(q)) == null ? void 0 : K.keywords) != null ? H : [], me = M(le, oe);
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
    let H = N();
    H && (((F = H.parentElement) == null ? void 0 : F.firstChild) === H && ((K = (V = H.closest(ys)) == null ? void 0 : V.querySelector(NR)) == null || K.scrollIntoView({ block: "nearest" })), H.scrollIntoView({ block: "nearest" }));
  }
  function N() {
    var F;
    return (F = C.current) == null ? void 0 : F.querySelector(`${uS}[aria-selected="true"]`);
  }
  function _() {
    var F;
    return Array.from(((F = C.current) == null ? void 0 : F.querySelectorAll(lg)) || []);
  }
  function L(F) {
    let V = _()[F];
    V && k.setState("value", V.getAttribute(go));
  }
  function O(F) {
    var V;
    let K = N(), H = _(), G = H.findIndex((le) => le === K), q = H[G + F];
    (V = a.current) != null && V.loop && (q = G + F < 0 ? H[H.length - 1] : G + F === H.length ? H[0] : H[G + F]), q && k.setState("value", q.getAttribute(go));
  }
  function T(F) {
    let V = N(), K = V == null ? void 0 : V.closest(ys), H;
    for (; K && !H; ) K = F > 0 ? OR(K, ys) : LR(K, ys), H = K == null ? void 0 : K.querySelector(lg);
    H ? k.setState("value", H.getAttribute(go)) : O(F);
  }
  let A = () => L(_().length - 1), I = (F) => {
    F.preventDefault(), F.metaKey ? A() : F.altKey ? T(1) : O(1);
  }, $ = (F) => {
    F.preventDefault(), F.metaKey ? L(0) : F.altKey ? T(-1) : O(-1);
  };
  return p.createElement(ye.div, { ref: t, tabIndex: -1, ...x, "cmdk-root": "", onKeyDown: (F) => {
    var V;
    (V = x.onKeyDown) == null || V.call(x, F);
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
        let H = N();
        if (H) {
          let G = new Event(Yd);
          H.dispatchEvent(G);
        }
      }
    }
  } }, p.createElement("label", { "cmdk-label": "", htmlFor: S.inputId, id: S.labelId, style: VR }, c), lc(e, (F) => p.createElement(fS.Provider, { value: k }, p.createElement(dS.Provider, { value: S }, F))));
}), PR = p.forwardRef((e, t) => {
  var n, r;
  let o = pt(), i = p.useRef(null), l = p.useContext(hS), a = _i(), c = mS(e), u = (r = (n = c.current) == null ? void 0 : n.forceMount) != null ? r : l == null ? void 0 : l.forceMount;
  Yr(() => {
    if (!u) return a.item(o, l == null ? void 0 : l.id);
  }, [u]);
  let h = gS(o, i, [e.value, e.children, i], e.keywords), f = Zh(), m = vr((E) => E.value && E.value === h.current), d = vr((E) => u || a.filter() === !1 ? !0 : E.search ? E.filtered.items.get(o) > 0 : !0);
  p.useEffect(() => {
    let E = i.current;
    if (!(!E || e.disabled)) return E.addEventListener(Yd, v), () => E.removeEventListener(Yd, v);
  }, [d, e.onSelect, e.disabled]);
  function v() {
    var E, k;
    y(), (k = (E = c.current).onSelect) == null || k.call(E, h.current);
  }
  function y() {
    f.setState("value", h.current, !0);
  }
  if (!d) return null;
  let { disabled: j, value: x, onSelect: g, forceMount: w, keywords: b, ...C } = e;
  return p.createElement(ye.div, { ref: Hr(i, t), ...C, id: o, "cmdk-item": "", role: "option", "aria-disabled": !!j, "aria-selected": !!m, "data-disabled": !!j, "data-selected": !!m, onPointerMove: j || a.getDisablePointerSelection() ? void 0 : y, onClick: j ? void 0 : v }, e.children);
}), _R = p.forwardRef((e, t) => {
  let { heading: n, children: r, forceMount: o, ...i } = e, l = pt(), a = p.useRef(null), c = p.useRef(null), u = pt(), h = _i(), f = vr((d) => o || h.filter() === !1 ? !0 : d.search ? d.filtered.groups.has(l) : !0);
  Yr(() => h.group(l), []), gS(l, a, [e.value, e.heading, c]);
  let m = p.useMemo(() => ({ id: l, forceMount: o }), [o]);
  return p.createElement(ye.div, { ref: Hr(a, t), ...i, "cmdk-group": "", role: "presentation", hidden: f ? void 0 : !0 }, n && p.createElement("div", { ref: c, "cmdk-group-heading": "", "aria-hidden": !0, id: u }, n), lc(e, (d) => p.createElement("div", { "cmdk-group-items": "", role: "group", "aria-labelledby": n ? u : void 0 }, p.createElement(hS.Provider, { value: m }, d))));
}), IR = p.forwardRef((e, t) => {
  let { alwaysRender: n, ...r } = e, o = p.useRef(null), i = vr((l) => !l.search);
  return !n && !i ? null : p.createElement(ye.div, { ref: Hr(o, t), ...r, "cmdk-separator": "", role: "separator" });
}), TR = p.forwardRef((e, t) => {
  let { onValueChange: n, ...r } = e, o = e.value != null, i = Zh(), l = vr((u) => u.search), a = vr((u) => u.selectedItemId), c = _i();
  return p.useEffect(() => {
    e.value != null && i.setState("search", e.value);
  }, [e.value]), p.createElement(ye.input, { ref: t, ...r, "cmdk-input": "", autoComplete: "off", autoCorrect: "off", spellCheck: !1, "aria-autocomplete": "list", role: "combobox", "aria-expanded": !0, "aria-controls": c.listId, "aria-labelledby": c.labelId, "aria-activedescendant": a, id: c.inputId, type: "text", value: o ? e.value : l, onChange: (u) => {
    o || i.setState("search", u.target.value), n == null || n(u.target.value);
  } });
}), DR = p.forwardRef((e, t) => {
  let { children: n, label: r = "Suggestions", ...o } = e, i = p.useRef(null), l = p.useRef(null), a = vr((u) => u.selectedItemId), c = _i();
  return p.useEffect(() => {
    if (l.current && i.current) {
      let u = l.current, h = i.current, f, m = new ResizeObserver(() => {
        f = requestAnimationFrame(() => {
          let d = u.offsetHeight;
          h.style.setProperty("--cmdk-list-height", d.toFixed(1) + "px");
        });
      });
      return m.observe(u), () => {
        cancelAnimationFrame(f), m.unobserve(u);
      };
    }
  }, []), p.createElement(ye.div, { ref: Hr(i, t), ...o, "cmdk-list": "", role: "listbox", tabIndex: -1, "aria-activedescendant": a, "aria-label": r, id: c.listId }, lc(e, (u) => p.createElement("div", { ref: Hr(l, c.listInnerRef), "cmdk-list-sizer": "" }, u)));
}), MR = p.forwardRef((e, t) => {
  let { open: n, onOpenChange: r, overlayClassName: o, contentClassName: i, container: l, ...a } = e;
  return p.createElement(xR, { open: n, onOpenChange: r }, p.createElement(wR, { container: l }, p.createElement(SR, { "cmdk-overlay": "", className: o }), p.createElement(CR, { "aria-label": e.label, "cmdk-dialog": "", className: i }, p.createElement(pS, { ref: t, ...a }))));
}), FR = p.forwardRef((e, t) => vr((n) => n.filtered.count === 0) ? p.createElement(ye.div, { ref: t, ...e, "cmdk-empty": "", role: "presentation" }) : null), AR = p.forwardRef((e, t) => {
  let { progress: n, children: r, label: o = "Loading...", ...i } = e;
  return p.createElement(ye.div, { ref: t, ...i, "cmdk-loading": "", role: "progressbar", "aria-valuenow": n, "aria-valuemin": 0, "aria-valuemax": 100, "aria-label": o }, lc(e, (l) => p.createElement("div", { "aria-hidden": !0 }, l)));
}), uo = Object.assign(pS, { List: DR, Item: PR, Input: TR, Group: _R, Separator: IR, Dialog: MR, Empty: FR, Loading: AR });
function OR(e, t) {
  let n = e.nextElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.nextElementSibling;
  }
}
function LR(e, t) {
  let n = e.previousElementSibling;
  for (; n; ) {
    if (n.matches(t)) return n;
    n = n.previousElementSibling;
  }
}
function mS(e) {
  let t = p.useRef(e);
  return Yr(() => {
    t.current = e;
  }), t;
}
var Yr = typeof window > "u" ? p.useEffect : p.useLayoutEffect;
function vo(e) {
  let t = p.useRef();
  return t.current === void 0 && (t.current = e()), t;
}
function vr(e) {
  let t = Zh(), n = () => e(t.snapshot());
  return p.useSyncExternalStore(t.subscribe, n, n);
}
function gS(e, t, n, r = []) {
  let o = p.useRef(), i = _i();
  return Yr(() => {
    var l;
    let a = (() => {
      var u;
      for (let h of n) {
        if (typeof h == "string") return h.trim();
        if (typeof h == "object" && "current" in h) return h.current ? (u = h.current.textContent) == null ? void 0 : u.trim() : o.current;
      }
    })(), c = r.map((u) => u.trim());
    i.value(e, a, c), (l = t.current) == null || l.setAttribute(go, a), o.current = a;
  }), o;
}
var zR = () => {
  let [e, t] = p.useState(), n = vo(() => /* @__PURE__ */ new Map());
  return Yr(() => {
    n.current.forEach((r) => r()), n.current = /* @__PURE__ */ new Map();
  }, [e]), (r, o) => {
    n.current.set(r, o), t({});
  };
};
function $R(e) {
  let t = e.type;
  return typeof t == "function" ? t(e.props) : "render" in t ? t.render(e.props) : e;
}
function lc({ asChild: e, children: t }, n) {
  return e && p.isValidElement(t) ? p.cloneElement($R(t), { ref: t.ref }, n(t.props.children)) : n(t);
}
var VR = { position: "absolute", width: "1px", height: "1px", padding: "0", margin: "-1px", overflow: "hidden", clip: "rect(0, 0, 0, 0)", whiteSpace: "nowrap", borderWidth: "0" };
const vS = "__jf_empty__", ag = (e) => e === "" ? vS : e, BR = (e) => e === vS ? "" : e;
function qd(e) {
  return e == null || typeof e == "boolean" ? "" : typeof e == "string" || typeof e == "number" ? String(e) : Array.isArray(e) ? e.map(qd).join("") : Q.isValidElement(e) ? qd(e.props.children) : "";
}
function WR(e) {
  const t = [], n = (r, o) => {
    Q.Children.forEach(r, (i) => {
      if (!Q.isValidElement(i)) return;
      const l = i.props;
      if (i.type === "option") {
        const a = qd(l.children).trim();
        t.push({
          value: l.value != null ? String(l.value) : a,
          label: a,
          disabled: !!l.disabled,
          group: o
        });
      } else i.type === "optgroup" ? n(l.children, String(l.label ?? "")) : i.type === Q.Fragment && n(l.children, o);
    });
  };
  return n(e), t;
}
function te(e) {
  const t = p.useMemo(
    () => WR(e.children),
    [e.children]
  ), [n, r] = p.useState(e.defaultValue ?? ""), o = e.value !== void 0 ? e.value : n, [i, l] = p.useState(!1), a = (d) => {
    var v;
    e.value === void 0 && r(d), (v = e.onValueChange) == null || v.call(e, d);
  }, c = t.find((d) => d.value === o), u = ((e.className ?? "") + " jf-select").trim(), h = /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("span", { className: "jf-select-val", children: c ? c.label : e.placeholder ?? "" }),
    /* @__PURE__ */ s.jsx("span", { className: "jf-select-chev", "aria-hidden": "true" })
  ] }), f = [];
  for (const d of t) {
    const v = f[f.length - 1];
    v && v.label === d.group ? v.items.push(d) : f.push({ label: d.group, items: [d] });
  }
  if (e.searchable)
    return /* @__PURE__ */ s.jsxs(QN, { open: i, onOpenChange: l, children: [
      /* @__PURE__ */ s.jsx(JN, { asChild: !0, children: /* @__PURE__ */ s.jsx(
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
          children: h
        }
      ) }),
      /* @__PURE__ */ s.jsx(nR, { children: /* @__PURE__ */ s.jsx(
        rR,
        {
          className: "jf-select-content jf-search-content",
          align: "start",
          sideOffset: 4,
          onOpenAutoFocus: (d) => d.preventDefault(),
          children: /* @__PURE__ */ s.jsxs(uo, { label: e["aria-label"] ?? "搜索选择", children: [
            /* @__PURE__ */ s.jsx(
              uo.Input,
              {
                className: "jf-search-input",
                autoFocus: !0,
                placeholder: e.searchPlaceholder ?? "搜索…"
              }
            ),
            /* @__PURE__ */ s.jsxs(uo.List, { className: "jf-search-list", children: [
              /* @__PURE__ */ s.jsx(uo.Empty, { className: "jf-search-empty", children: "无匹配项" }),
              f.map((d, v) => /* @__PURE__ */ s.jsx(
                uo.Group,
                {
                  heading: d.label,
                  className: "jf-select-group",
                  children: d.items.map((y) => /* @__PURE__ */ s.jsxs(
                    uo.Item,
                    {
                      className: "jf-select-item",
                      disabled: y.disabled,
                      value: y.label + " " + y.value,
                      "data-checked": y.value === o || void 0,
                      onSelect: () => {
                        a(y.value), l(!1);
                      },
                      children: [
                        /* @__PURE__ */ s.jsx("span", { className: "jf-select-item-label", children: y.label }),
                        y.value === o ? /* @__PURE__ */ s.jsx("span", { className: "jf-select-check", "aria-hidden": "true", children: "✓" }) : null
                      ]
                    },
                    y.value + "\0" + y.label
                  ))
                },
                v
              ))
            ] })
          ] })
        }
      ) })
    ] });
  const m = t.some((d) => d.value === o);
  return /* @__PURE__ */ s.jsxs(
    cN,
    {
      value: m ? ag(o) : void 0,
      disabled: e.disabled,
      onValueChange: (d) => a(BR(d)),
      children: [
        /* @__PURE__ */ s.jsx(
          dN,
          {
            id: e.id,
            className: u,
            style: e.style,
            "aria-label": e["aria-label"],
            "data-jf-value": o,
            children: h
          }
        ),
        /* @__PURE__ */ s.jsx(mN, { children: /* @__PURE__ */ s.jsx(
          gN,
          {
            className: "jf-select-content",
            position: "popper",
            sideOffset: 4,
            children: /* @__PURE__ */ s.jsx(bN, { className: "jf-select-viewport", children: f.map((d, v) => {
              const y = d.items.map((j) => /* @__PURE__ */ s.jsxs(
                IN,
                {
                  className: "jf-select-item",
                  value: ag(j.value),
                  disabled: j.disabled,
                  children: [
                    /* @__PURE__ */ s.jsx(TN, { children: j.label }),
                    /* @__PURE__ */ s.jsx(MN, { className: "jf-select-check", children: "✓" })
                  ]
                },
                j.value + "\0" + j.label
              ));
              return d.label ? /* @__PURE__ */ s.jsxs(NN, { className: "jf-select-group", children: [
                /* @__PURE__ */ s.jsx(PN, { className: "jf-select-group-label", children: d.label }),
                y
              ] }, v) : /* @__PURE__ */ s.jsx(Q.Fragment, { children: y }, v);
            }) })
          }
        ) })
      ]
    }
  );
}
function xS(e) {
  const t = ((e.className ?? "") + (e.checked && !e.children ? " on" : "")).trim();
  return /* @__PURE__ */ s.jsx(
    HN,
    {
      type: "button",
      className: t,
      checked: e.checked,
      disabled: e.disabled,
      "aria-label": e["aria-label"],
      onCheckedChange: e.onCheckedChange,
      children: e.children ?? /* @__PURE__ */ s.jsx(GN, { asChild: !0, children: /* @__PURE__ */ s.jsx("span", {}) })
    }
  );
}
var On, cg = Mt;
On = cg.createRoot, cg.hydrateRoot;
let ws = null;
function HR() {
  return ws || (ws = import(new URL("assets/rich-text.js", document.baseURI).href), ws.catch(() => {
    ws = null;
  })), ws;
}
function UR({
  text: e,
  sources: t
}) {
  const n = p.useRef(null), r = p.useRef(null), [o, i] = p.useState(!1), l = p.useRef({ text: e, sources: t });
  return l.current = { text: e, sources: t }, p.useEffect(() => {
    let a = !0;
    return HR().then((c) => {
      !a || !n.current || r.current || (r.current = c.mount(n.current, l.current), i(!0));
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
  }, []), p.useEffect(() => {
    r.current && r.current.update({ text: e, sources: t });
  }, [e, t]), /* @__PURE__ */ s.jsxs("div", { className: "jc-rich-host", children: [
    !o && /* @__PURE__ */ s.jsx("span", { className: "jc-rich-plain", children: e }),
    /* @__PURE__ */ s.jsx("div", { ref: n })
  ] });
}
function xn({ label: e, rows: t = 3, className: n }) {
  return /* @__PURE__ */ s.jsxs(
    "div",
    {
      className: "jc-state-loading" + (n ? " " + n : ""),
      role: "status",
      "aria-label": e,
      "data-jc-state": "loading",
      children: [
        /* @__PURE__ */ s.jsx("p", { className: "sub jc-state-loading-label", children: e }),
        /* @__PURE__ */ s.jsx("div", { className: "jc-skeleton", "aria-hidden": "true", children: Array.from({ length: t }, (r, o) => /* @__PURE__ */ s.jsx(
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
function Se({
  title: e,
  text: t,
  actionLabel: n,
  onAction: r,
  variant: o = "inline",
  className: i,
  children: l
}) {
  return o === "page" ? /* @__PURE__ */ s.jsxs(
    "div",
    {
      className: "empty-state" + (i ? " " + i : ""),
      "data-jc-state": "empty",
      children: [
        e && /* @__PURE__ */ s.jsx("h3", { children: e }),
        t && /* @__PURE__ */ s.jsx("p", { children: t }),
        n && r && /* @__PURE__ */ s.jsx("button", { type: "button", className: "btn-p", onClick: r, children: n }),
        l
      ]
    }
  ) : /* @__PURE__ */ s.jsxs("p", { className: i || "sub", "data-jc-state": "empty", children: [
    e ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("b", { children: e }),
      t ? " " + t : ""
    ] }) : t,
    l,
    n && r && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      " ",
      /* @__PURE__ */ s.jsx("button", { type: "button", className: "chip", onClick: r, children: n })
    ] })
  ] });
}
function Ln({
  title: e,
  text: t,
  onRetry: n,
  retryLabel: r = "重试",
  variant: o = "inline",
  className: i,
  buttonClassName: l
}) {
  const a = n && /* @__PURE__ */ s.jsx(
    "button",
    {
      type: "button",
      className: l || "chip",
      onClick: n,
      children: r
    }
  );
  return o === "page" ? /* @__PURE__ */ s.jsxs(
    "div",
    {
      className: "empty-state" + (i ? " " + i : ""),
      role: "alert",
      "data-jc-state": "error",
      children: [
        e && /* @__PURE__ */ s.jsx("h3", { children: e }),
        /* @__PURE__ */ s.jsx("p", { children: t }),
        n && /* @__PURE__ */ s.jsx(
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
  ) : o === "card" ? /* @__PURE__ */ s.jsxs("div", { className: i || "card", role: "alert", "data-jc-state": "error", children: [
    e && /* @__PURE__ */ s.jsx("b", { children: e }),
    /* @__PURE__ */ s.jsx("p", { children: t }),
    a
  ] }) : /* @__PURE__ */ s.jsxs("p", { className: i || "sub", role: "alert", "data-jc-state": "error", children: [
    e ? e + "：" : "",
    t,
    a ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      " ",
      a
    ] }) : null
  ] });
}
const au = /* @__PURE__ */ new Map();
function ro(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = au.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    au.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = On(n), r._jcEl = n, au.set(e, r)), Mt.flushSync(() => r.render(/* @__PURE__ */ s.jsx(s.Fragment, { children: t }))), !0;
}
function Qd({ snap: e }) {
  return /* @__PURE__ */ s.jsx(
    te,
    {
      className: e.cls + " set-sel",
      "aria-label": e.label,
      style: { maxWidth: 230, minHeight: 44 },
      defaultValue: e.selected,
      searchable: !0,
      children: e.options.map((t) => /* @__PURE__ */ s.jsx("option", { value: t.value, children: t.label }, t.value))
    }
  );
}
function GR({ snap: e }) {
  return /* @__PURE__ */ s.jsx(
    "span",
    {
      className: "chip vault-badge" + (e.spaceId ? " ok" : ""),
      "data-ownership-scope": e.scope,
      title: e.spaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间",
      children: e.label
    }
  );
}
function KR({ snap: e }) {
  return /* @__PURE__ */ s.jsx(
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
function nr(e, t) {
  return typeof e == "function" ? e(t) : e;
}
function Ct(e, t) {
  return (n) => {
    t.setState((r) => ({
      ...r,
      [e]: nr(n, r[e])
    }));
  };
}
function ac(e) {
  return e instanceof Function;
}
function XR(e) {
  return Array.isArray(e) && e.every((t) => typeof t == "number");
}
function YR(e, t) {
  const n = [], r = (o) => {
    o.forEach((i) => {
      n.push(i);
      const l = t(i);
      l != null && l.length && r(l);
    });
  };
  return r(e), n;
}
function Z(e, t, n) {
  let r = [], o;
  return (i) => {
    let l;
    n.key && n.debug && (l = Date.now());
    const a = e(i);
    if (!(a.length !== r.length || a.some((h, f) => r[f] !== h)))
      return o;
    r = a;
    let u;
    if (n.key && n.debug && (u = Date.now()), o = t(...a), n == null || n.onChange == null || n.onChange(o), n.key && n.debug && n != null && n.debug()) {
      const h = Math.round((Date.now() - l) * 100) / 100, f = Math.round((Date.now() - u) * 100) / 100, m = f / 16, d = (v, y) => {
        for (v = String(v); v.length < y; )
          v = " " + v;
        return v;
      };
      console.info(`%c⏱ ${d(f, 5)} /${d(h, 5)} ms`, `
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
function qR(e, t, n, r) {
  const o = () => {
    var l;
    return (l = i.getValue()) != null ? l : e.options.renderFallbackValue;
  }, i = {
    id: `${t.id}_${n.id}`,
    row: t,
    column: n,
    getValue: () => t.getValue(r),
    renderValue: o,
    getContext: Z(() => [e, n, t, i], (l, a, c, u) => ({
      table: l,
      column: a,
      row: c,
      cell: u,
      getValue: u.getValue,
      renderValue: u.renderValue
    }), J(e.options, "debugCells"))
  };
  return e._features.forEach((l) => {
    l.createCell == null || l.createCell(i, n, t, e);
  }, {}), i;
}
function QR(e, t, n, r) {
  var o, i;
  const a = {
    ...e._getDefaultColumnDef(),
    ...t
  }, c = a.accessorKey;
  let u = (o = (i = a.id) != null ? i : c ? typeof String.prototype.replaceAll == "function" ? c.replaceAll(".", "_") : c.replace(/\./g, "_") : void 0) != null ? o : typeof a.header == "string" ? a.header : void 0, h;
  if (a.accessorFn ? h = a.accessorFn : c && (c.includes(".") ? h = (m) => {
    let d = m;
    for (const y of c.split(".")) {
      var v;
      d = (v = d) == null ? void 0 : v[y];
    }
    return d;
  } : h = (m) => m[a.accessorKey]), !u)
    throw new Error();
  let f = {
    id: `${String(u)}`,
    accessorFn: h,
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
        let v = f.columns.flatMap((y) => y.getLeafColumns());
        return m(v);
      }
      return [f];
    }, J(e.options, "debugColumns"))
  };
  for (const m of e._features)
    m.createColumn == null || m.createColumn(f, e);
  return f;
}
const Ze = "debugHeaders";
function ug(e, t, n) {
  var r;
  let i = {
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
      return a(i), l;
    },
    getContext: () => ({
      table: e,
      header: i,
      column: t
    })
  };
  return e._features.forEach((l) => {
    l.createHeader == null || l.createHeader(i, e);
  }), i;
}
const ZR = {
  createTable: (e) => {
    e.getHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => {
      var i, l;
      const a = (i = r == null ? void 0 : r.map((f) => n.find((m) => m.id === f)).filter(Boolean)) != null ? i : [], c = (l = o == null ? void 0 : o.map((f) => n.find((m) => m.id === f)).filter(Boolean)) != null ? l : [], u = n.filter((f) => !(r != null && r.includes(f.id)) && !(o != null && o.includes(f.id)));
      return cl(t, [...a, ...u, ...c], e);
    }, J(e.options, Ze)), e.getCenterHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r, o) => (n = n.filter((i) => !(r != null && r.includes(i.id)) && !(o != null && o.includes(i.id))), cl(t, n, e, "center")), J(e.options, Ze)), e.getLeftHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.left], (t, n, r) => {
      var o;
      const i = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return cl(t, i, e, "left");
    }, J(e.options, Ze)), e.getRightHeaderGroups = Z(() => [e.getAllColumns(), e.getVisibleLeafColumns(), e.getState().columnPinning.right], (t, n, r) => {
      var o;
      const i = (o = r == null ? void 0 : r.map((l) => n.find((a) => a.id === l)).filter(Boolean)) != null ? o : [];
      return cl(t, i, e, "right");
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
      var o, i, l, a, c, u;
      return [...(o = (i = t[0]) == null ? void 0 : i.headers) != null ? o : [], ...(l = (a = n[0]) == null ? void 0 : a.headers) != null ? l : [], ...(c = (u = r[0]) == null ? void 0 : u.headers) != null ? c : []].map((h) => h.getLeafHeaders()).flat();
    }, J(e.options, Ze));
  }
};
function cl(e, t, n, r) {
  var o, i;
  let l = 0;
  const a = function(m, d) {
    d === void 0 && (d = 1), l = Math.max(l, d), m.filter((v) => v.getIsVisible()).forEach((v) => {
      var y;
      (y = v.columns) != null && y.length && a(v.columns, d + 1);
    }, 0);
  };
  a(e);
  let c = [];
  const u = (m, d) => {
    const v = {
      depth: d,
      id: [r, `${d}`].filter(Boolean).join("_"),
      headers: []
    }, y = [];
    m.forEach((j) => {
      const x = [...y].reverse()[0], g = j.column.depth === v.depth;
      let w, b = !1;
      if (g && j.column.parent ? w = j.column.parent : (w = j.column, b = !0), x && (x == null ? void 0 : x.column) === w)
        x.subHeaders.push(j);
      else {
        const C = ug(n, w, {
          id: [r, d, w.id, j == null ? void 0 : j.id].filter(Boolean).join("_"),
          isPlaceholder: b,
          placeholderId: b ? `${y.filter((E) => E.column === w).length}` : void 0,
          depth: d,
          index: y.length
        });
        C.subHeaders.push(j), y.push(C);
      }
      v.headers.push(j), j.headerGroup = v;
    }), c.push(v), d > 0 && u(y, d - 1);
  }, h = t.map((m, d) => ug(n, m, {
    depth: l,
    index: d
  }));
  u(h, l - 1), c.reverse();
  const f = (m) => m.filter((v) => v.column.getIsVisible()).map((v) => {
    let y = 0, j = 0, x = [0];
    v.subHeaders && v.subHeaders.length ? (x = [], f(v.subHeaders).forEach((w) => {
      let {
        colSpan: b,
        rowSpan: C
      } = w;
      y += b, x.push(C);
    })) : y = 1;
    const g = Math.min(...x);
    return j = j + g, v.colSpan = y, v.rowSpan = j, {
      colSpan: y,
      rowSpan: j
    };
  });
  return f((o = (i = c[0]) == null ? void 0 : i.headers) != null ? o : []), c;
}
const Jh = (e, t, n, r, o, i, l) => {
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
    getLeafRows: () => YR(a.subRows, (c) => c.subRows),
    getParentRow: () => a.parentId ? e.getRow(a.parentId, !0) : void 0,
    getParentRows: () => {
      let c = [], u = a;
      for (; ; ) {
        const h = u.getParentRow();
        if (!h) break;
        c.push(h), u = h;
      }
      return c.reverse();
    },
    getAllCells: Z(() => [e.getAllLeafColumns()], (c) => c.map((u) => qR(e, a, u, u.id)), J(e.options, "debugRows")),
    _getAllCellsByColumnId: Z(() => [a.getAllCells()], (c) => c.reduce((u, h) => (u[h.column.id] = h, u), {}), J(e.options, "debugRows"))
  };
  for (let c = 0; c < e._features.length; c++) {
    const u = e._features[c];
    u == null || u.createRow == null || u.createRow(a, e);
  }
  return a;
}, JR = {
  createColumn: (e, t) => {
    e._getFacetedRowModel = t.options.getFacetedRowModel && t.options.getFacetedRowModel(t, e.id), e.getFacetedRowModel = () => e._getFacetedRowModel ? e._getFacetedRowModel() : t.getPreFilteredRowModel(), e._getFacetedUniqueValues = t.options.getFacetedUniqueValues && t.options.getFacetedUniqueValues(t, e.id), e.getFacetedUniqueValues = () => e._getFacetedUniqueValues ? e._getFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getFacetedMinMaxValues = t.options.getFacetedMinMaxValues && t.options.getFacetedMinMaxValues(t, e.id), e.getFacetedMinMaxValues = () => {
      if (e._getFacetedMinMaxValues)
        return e._getFacetedMinMaxValues();
    };
  }
}, yS = (e, t, n) => {
  var r, o;
  const i = n == null || (r = n.toString()) == null ? void 0 : r.toLowerCase();
  return !!(!((o = e.getValue(t)) == null || (o = o.toString()) == null || (o = o.toLowerCase()) == null) && o.includes(i));
};
yS.autoRemove = (e) => Qt(e);
const wS = (e, t, n) => {
  var r;
  return !!(!((r = e.getValue(t)) == null || (r = r.toString()) == null) && r.includes(n));
};
wS.autoRemove = (e) => Qt(e);
const SS = (e, t, n) => {
  var r;
  return ((r = e.getValue(t)) == null || (r = r.toString()) == null ? void 0 : r.toLowerCase()) === (n == null ? void 0 : n.toLowerCase());
};
SS.autoRemove = (e) => Qt(e);
const jS = (e, t, n) => {
  var r;
  return (r = e.getValue(t)) == null ? void 0 : r.includes(n);
};
jS.autoRemove = (e) => Qt(e);
const bS = (e, t, n) => !n.some((r) => {
  var o;
  return !((o = e.getValue(t)) != null && o.includes(r));
});
bS.autoRemove = (e) => Qt(e) || !(e != null && e.length);
const CS = (e, t, n) => n.some((r) => {
  var o;
  return (o = e.getValue(t)) == null ? void 0 : o.includes(r);
});
CS.autoRemove = (e) => Qt(e) || !(e != null && e.length);
const kS = (e, t, n) => e.getValue(t) === n;
kS.autoRemove = (e) => Qt(e);
const ES = (e, t, n) => e.getValue(t) == n;
ES.autoRemove = (e) => Qt(e);
const ep = (e, t, n) => {
  let [r, o] = n;
  const i = e.getValue(t);
  return i >= r && i <= o;
};
ep.resolveFilterValue = (e) => {
  let [t, n] = e, r = typeof t != "number" ? parseFloat(t) : t, o = typeof n != "number" ? parseFloat(n) : n, i = t === null || Number.isNaN(r) ? -1 / 0 : r, l = n === null || Number.isNaN(o) ? 1 / 0 : o;
  if (i > l) {
    const a = i;
    i = l, l = a;
  }
  return [i, l];
};
ep.autoRemove = (e) => Qt(e) || Qt(e[0]) && Qt(e[1]);
const jn = {
  includesString: yS,
  includesStringSensitive: wS,
  equalsString: SS,
  arrIncludes: jS,
  arrIncludesAll: bS,
  arrIncludesSome: CS,
  equals: kS,
  weakEquals: ES,
  inNumberRange: ep
};
function Qt(e) {
  return e == null || e === "";
}
const e1 = {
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
      return typeof r == "string" ? jn.includesString : typeof r == "number" ? jn.inNumberRange : typeof r == "boolean" || r !== null && typeof r == "object" ? jn.equals : Array.isArray(r) ? jn.arrIncludes : jn.weakEquals;
    }, e.getFilterFn = () => {
      var n, r;
      return ac(e.columnDef.filterFn) ? e.columnDef.filterFn : e.columnDef.filterFn === "auto" ? e.getAutoFilterFn() : (
        // @ts-ignore
        (n = (r = t.options.filterFns) == null ? void 0 : r[e.columnDef.filterFn]) != null ? n : jn[e.columnDef.filterFn]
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
        const o = e.getFilterFn(), i = r == null ? void 0 : r.find((h) => h.id === e.id), l = nr(n, i ? i.value : void 0);
        if (dg(o, l, e)) {
          var a;
          return (a = r == null ? void 0 : r.filter((h) => h.id !== e.id)) != null ? a : [];
        }
        const c = {
          id: e.id,
          value: l
        };
        if (i) {
          var u;
          return (u = r == null ? void 0 : r.map((h) => h.id === e.id ? c : h)) != null ? u : [];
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
        var i;
        return (i = nr(t, o)) == null ? void 0 : i.filter((l) => {
          const a = n.find((c) => c.id === l.id);
          if (a) {
            const c = a.getFilterFn();
            if (dg(c, l.value, a))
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
function dg(e, t, n) {
  return (e && e.autoRemove ? e.autoRemove(t, n) : !1) || typeof t > "u" || typeof t == "string" && !t;
}
const t1 = (e, t, n) => n.reduce((r, o) => {
  const i = o.getValue(e);
  return r + (typeof i == "number" ? i : 0);
}, 0), n1 = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const i = o.getValue(e);
    i != null && (r > i || r === void 0 && i >= i) && (r = i);
  }), r;
}, r1 = (e, t, n) => {
  let r;
  return n.forEach((o) => {
    const i = o.getValue(e);
    i != null && (r < i || r === void 0 && i >= i) && (r = i);
  }), r;
}, o1 = (e, t, n) => {
  let r, o;
  return n.forEach((i) => {
    const l = i.getValue(e);
    l != null && (r === void 0 ? l >= l && (r = o = l) : (r > l && (r = l), o < l && (o = l)));
  }), [r, o];
}, s1 = (e, t) => {
  let n = 0, r = 0;
  if (t.forEach((o) => {
    let i = o.getValue(e);
    i != null && (i = +i) >= i && (++n, r += i);
  }), n) return r / n;
}, i1 = (e, t) => {
  if (!t.length)
    return;
  const n = t.map((i) => i.getValue(e));
  if (!XR(n))
    return;
  if (n.length === 1)
    return n[0];
  const r = Math.floor(n.length / 2), o = n.sort((i, l) => i - l);
  return n.length % 2 !== 0 ? o[r] : (o[r - 1] + o[r]) / 2;
}, l1 = (e, t) => Array.from(new Set(t.map((n) => n.getValue(e))).values()), a1 = (e, t) => new Set(t.map((n) => n.getValue(e))).size, c1 = (e, t) => t.length, cu = {
  sum: t1,
  min: n1,
  max: r1,
  extent: o1,
  mean: s1,
  median: i1,
  unique: l1,
  uniqueCount: a1,
  count: c1
}, u1 = {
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
        return cu.sum;
      if (Object.prototype.toString.call(r) === "[object Date]")
        return cu.extent;
    }, e.getAggregationFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return ac(e.columnDef.aggregationFn) ? e.columnDef.aggregationFn : e.columnDef.aggregationFn === "auto" ? e.getAutoAggregationFn() : (n = (r = t.options.aggregationFns) == null ? void 0 : r[e.columnDef.aggregationFn]) != null ? n : cu[e.columnDef.aggregationFn];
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
function d1(e, t, n) {
  if (!(t != null && t.length) || !n)
    return e;
  const r = e.filter((i) => !t.includes(i.id));
  return n === "remove" ? r : [...t.map((i) => e.find((l) => l.id === i)).filter(Boolean), ...r];
}
const f1 = {
  getInitialState: (e) => ({
    columnOrder: [],
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnOrderChange: Ct("columnOrder", e)
  }),
  createColumn: (e, t) => {
    e.getIndex = Z((n) => [Ws(t, n)], (n) => n.findIndex((r) => r.id === e.id), J(t.options, "debugColumns")), e.getIsFirstColumn = (n) => {
      var r;
      return ((r = Ws(t, n)[0]) == null ? void 0 : r.id) === e.id;
    }, e.getIsLastColumn = (n) => {
      var r;
      const o = Ws(t, n);
      return ((r = o[o.length - 1]) == null ? void 0 : r.id) === e.id;
    };
  },
  createTable: (e) => {
    e.setColumnOrder = (t) => e.options.onColumnOrderChange == null ? void 0 : e.options.onColumnOrderChange(t), e.resetColumnOrder = (t) => {
      var n;
      e.setColumnOrder(t ? [] : (n = e.initialState.columnOrder) != null ? n : []);
    }, e._getOrderColumnsFn = Z(() => [e.getState().columnOrder, e.getState().grouping, e.options.groupedColumnMode], (t, n, r) => (o) => {
      let i = [];
      if (!(t != null && t.length))
        i = o;
      else {
        const l = [...t], a = [...o];
        for (; a.length && l.length; ) {
          const c = l.shift(), u = a.findIndex((h) => h.id === c);
          u > -1 && i.push(a.splice(u, 1)[0]);
        }
        i = [...i, ...a];
      }
      return d1(i, n, r);
    }, J(e.options, "debugTable"));
  }
}, uu = () => ({
  left: [],
  right: []
}), h1 = {
  getInitialState: (e) => ({
    columnPinning: uu(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onColumnPinningChange: Ct("columnPinning", e)
  }),
  createColumn: (e, t) => {
    e.pin = (n) => {
      const r = e.getLeafColumns().map((o) => o.id).filter(Boolean);
      t.setColumnPinning((o) => {
        var i, l;
        if (n === "right") {
          var a, c;
          return {
            left: ((a = o == null ? void 0 : o.left) != null ? a : []).filter((f) => !(r != null && r.includes(f))),
            right: [...((c = o == null ? void 0 : o.right) != null ? c : []).filter((f) => !(r != null && r.includes(f))), ...r]
          };
        }
        if (n === "left") {
          var u, h;
          return {
            left: [...((u = o == null ? void 0 : o.left) != null ? u : []).filter((f) => !(r != null && r.includes(f))), ...r],
            right: ((h = o == null ? void 0 : o.right) != null ? h : []).filter((f) => !(r != null && r.includes(f)))
          };
        }
        return {
          left: ((i = o == null ? void 0 : o.left) != null ? i : []).filter((f) => !(r != null && r.includes(f))),
          right: ((l = o == null ? void 0 : o.right) != null ? l : []).filter((f) => !(r != null && r.includes(f)))
        };
      });
    }, e.getCanPin = () => e.getLeafColumns().some((r) => {
      var o, i, l;
      return ((o = r.columnDef.enablePinning) != null ? o : !0) && ((i = (l = t.options.enableColumnPinning) != null ? l : t.options.enablePinning) != null ? i : !0);
    }), e.getIsPinned = () => {
      const n = e.getLeafColumns().map((a) => a.id), {
        left: r,
        right: o
      } = t.getState().columnPinning, i = n.some((a) => r == null ? void 0 : r.includes(a)), l = n.some((a) => o == null ? void 0 : o.includes(a));
      return i ? "left" : l ? "right" : !1;
    }, e.getPinnedIndex = () => {
      var n, r;
      const o = e.getIsPinned();
      return o ? (n = (r = t.getState().columnPinning) == null || (r = r[o]) == null ? void 0 : r.indexOf(e.id)) != null ? n : -1 : 0;
    };
  },
  createRow: (e, t) => {
    e.getCenterVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.left, t.getState().columnPinning.right], (n, r, o) => {
      const i = [...r ?? [], ...o ?? []];
      return n.filter((l) => !i.includes(l.column.id));
    }, J(t.options, "debugRows")), e.getLeftVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.left], (n, r) => (r ?? []).map((i) => n.find((l) => l.column.id === i)).filter(Boolean).map((i) => ({
      ...i,
      position: "left"
    })), J(t.options, "debugRows")), e.getRightVisibleCells = Z(() => [e._getAllVisibleCells(), t.getState().columnPinning.right], (n, r) => (r ?? []).map((i) => n.find((l) => l.column.id === i)).filter(Boolean).map((i) => ({
      ...i,
      position: "right"
    })), J(t.options, "debugRows"));
  },
  createTable: (e) => {
    e.setColumnPinning = (t) => e.options.onColumnPinningChange == null ? void 0 : e.options.onColumnPinningChange(t), e.resetColumnPinning = (t) => {
      var n, r;
      return e.setColumnPinning(t ? uu() : (n = (r = e.initialState) == null ? void 0 : r.columnPinning) != null ? n : uu());
    }, e.getIsSomeColumnsPinned = (t) => {
      var n;
      const r = e.getState().columnPinning;
      if (!t) {
        var o, i;
        return !!((o = r.left) != null && o.length || (i = r.right) != null && i.length);
      }
      return !!((n = r[t]) != null && n.length);
    }, e.getLeftLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.left], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), J(e.options, "debugColumns")), e.getRightLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.right], (t, n) => (n ?? []).map((r) => t.find((o) => o.id === r)).filter(Boolean), J(e.options, "debugColumns")), e.getCenterLeafColumns = Z(() => [e.getAllLeafColumns(), e.getState().columnPinning.left, e.getState().columnPinning.right], (t, n, r) => {
      const o = [...n ?? [], ...r ?? []];
      return t.filter((i) => !o.includes(i.id));
    }, J(e.options, "debugColumns"));
  }
};
function p1(e) {
  return e || (typeof document < "u" ? document : null);
}
const ul = {
  size: 150,
  minSize: 20,
  maxSize: Number.MAX_SAFE_INTEGER
}, du = () => ({
  startOffset: null,
  startSize: null,
  deltaOffset: null,
  deltaPercentage: null,
  isResizingColumn: !1,
  columnSizingStart: []
}), m1 = {
  getDefaultColumnDef: () => ul,
  getInitialState: (e) => ({
    columnSizing: {},
    columnSizingInfo: du(),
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
      const i = t.getState().columnSizing[e.id];
      return Math.min(Math.max((n = e.columnDef.minSize) != null ? n : ul.minSize, (r = i ?? e.columnDef.size) != null ? r : ul.size), (o = e.columnDef.maxSize) != null ? o : ul.maxSize);
    }, e.getStart = Z((n) => [n, Ws(t, n), t.getState().columnSizing], (n, r) => r.slice(0, e.getIndex(n)).reduce((o, i) => o + i.getSize(), 0), J(t.options, "debugColumns")), e.getAfter = Z((n) => [n, Ws(t, n), t.getState().columnSizing], (n, r) => r.slice(e.getIndex(n) + 1).reduce((o, i) => o + i.getSize(), 0), J(t.options, "debugColumns")), e.resetSize = () => {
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
          var i;
          n += (i = o.column.getSize()) != null ? i : 0;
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
      return (i) => {
        if (!r || !o || (i.persist == null || i.persist(), fu(i) && i.touches && i.touches.length > 1))
          return;
        const l = e.getSize(), a = e ? e.getLeafHeaders().map((x) => [x.column.id, x.column.getSize()]) : [[r.id, r.getSize()]], c = fu(i) ? Math.round(i.touches[0].clientX) : i.clientX, u = {}, h = (x, g) => {
          typeof g == "number" && (t.setColumnSizingInfo((w) => {
            var b, C;
            const E = t.options.columnResizeDirection === "rtl" ? -1 : 1, k = (g - ((b = w == null ? void 0 : w.startOffset) != null ? b : 0)) * E, S = Math.max(k / ((C = w == null ? void 0 : w.startSize) != null ? C : 0), -0.999999);
            return w.columnSizingStart.forEach((M) => {
              let [R, D] = M;
              u[R] = Math.round(Math.max(D + D * S, 0) * 100) / 100;
            }), {
              ...w,
              deltaOffset: k,
              deltaPercentage: S
            };
          }), (t.options.columnResizeMode === "onChange" || x === "end") && t.setColumnSizing((w) => ({
            ...w,
            ...u
          })));
        }, f = (x) => h("move", x), m = (x) => {
          h("end", x), t.setColumnSizingInfo((g) => ({
            ...g,
            isResizingColumn: !1,
            startOffset: null,
            startSize: null,
            deltaOffset: null,
            deltaPercentage: null,
            columnSizingStart: []
          }));
        }, d = p1(n), v = {
          moveHandler: (x) => f(x.clientX),
          upHandler: (x) => {
            d == null || d.removeEventListener("mousemove", v.moveHandler), d == null || d.removeEventListener("mouseup", v.upHandler), m(x.clientX);
          }
        }, y = {
          moveHandler: (x) => (x.cancelable && (x.preventDefault(), x.stopPropagation()), f(x.touches[0].clientX), !1),
          upHandler: (x) => {
            var g;
            d == null || d.removeEventListener("touchmove", y.moveHandler), d == null || d.removeEventListener("touchend", y.upHandler), x.cancelable && (x.preventDefault(), x.stopPropagation()), m((g = x.touches[0]) == null ? void 0 : g.clientX);
          }
        }, j = g1() ? {
          passive: !1
        } : !1;
        fu(i) ? (d == null || d.addEventListener("touchmove", y.moveHandler, j), d == null || d.addEventListener("touchend", y.upHandler, j)) : (d == null || d.addEventListener("mousemove", v.moveHandler, j), d == null || d.addEventListener("mouseup", v.upHandler, j)), t.setColumnSizingInfo((x) => ({
          ...x,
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
      e.setColumnSizingInfo(t ? du() : (n = e.initialState.columnSizingInfo) != null ? n : du());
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
function g1() {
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
function fu(e) {
  return e.type === "touchstart";
}
const v1 = {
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
      return (n = o.length ? o.some((i) => i.getIsVisible()) : (r = t.getState().columnVisibility) == null ? void 0 : r[e.id]) != null ? n : !0;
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
    const t = (n, r) => Z(() => [r(), r().filter((o) => o.getIsVisible()).map((o) => o.id).join("_")], (o) => o.filter((i) => i.getIsVisible == null ? void 0 : i.getIsVisible()), J(e.options, "debugColumns"));
    e.getVisibleFlatColumns = t("getVisibleFlatColumns", () => e.getAllFlatColumns()), e.getVisibleLeafColumns = t("getVisibleLeafColumns", () => e.getAllLeafColumns()), e.getLeftVisibleLeafColumns = t("getLeftVisibleLeafColumns", () => e.getLeftLeafColumns()), e.getRightVisibleLeafColumns = t("getRightVisibleLeafColumns", () => e.getRightLeafColumns()), e.getCenterVisibleLeafColumns = t("getCenterVisibleLeafColumns", () => e.getCenterLeafColumns()), e.setColumnVisibility = (n) => e.options.onColumnVisibilityChange == null ? void 0 : e.options.onColumnVisibilityChange(n), e.resetColumnVisibility = (n) => {
      var r;
      e.setColumnVisibility(n ? {} : (r = e.initialState.columnVisibility) != null ? r : {});
    }, e.toggleAllColumnsVisible = (n) => {
      var r;
      n = (r = n) != null ? r : !e.getIsAllColumnsVisible(), e.setColumnVisibility(e.getAllLeafColumns().reduce((o, i) => ({
        ...o,
        [i.id]: n || !(i.getCanHide != null && i.getCanHide())
      }), {}));
    }, e.getIsAllColumnsVisible = () => !e.getAllLeafColumns().some((n) => !(n.getIsVisible != null && n.getIsVisible())), e.getIsSomeColumnsVisible = () => e.getAllLeafColumns().some((n) => n.getIsVisible == null ? void 0 : n.getIsVisible()), e.getToggleAllColumnsVisibilityHandler = () => (n) => {
      var r;
      e.toggleAllColumnsVisible((r = n.target) == null ? void 0 : r.checked);
    };
  }
};
function Ws(e, t) {
  return t ? t === "center" ? e.getCenterVisibleLeafColumns() : t === "left" ? e.getLeftVisibleLeafColumns() : e.getRightVisibleLeafColumns() : e.getVisibleLeafColumns();
}
const x1 = {
  createTable: (e) => {
    e._getGlobalFacetedRowModel = e.options.getFacetedRowModel && e.options.getFacetedRowModel(e, "__global__"), e.getGlobalFacetedRowModel = () => e.options.manualFiltering || !e._getGlobalFacetedRowModel ? e.getPreFilteredRowModel() : e._getGlobalFacetedRowModel(), e._getGlobalFacetedUniqueValues = e.options.getFacetedUniqueValues && e.options.getFacetedUniqueValues(e, "__global__"), e.getGlobalFacetedUniqueValues = () => e._getGlobalFacetedUniqueValues ? e._getGlobalFacetedUniqueValues() : /* @__PURE__ */ new Map(), e._getGlobalFacetedMinMaxValues = e.options.getFacetedMinMaxValues && e.options.getFacetedMinMaxValues(e, "__global__"), e.getGlobalFacetedMinMaxValues = () => {
      if (e._getGlobalFacetedMinMaxValues)
        return e._getGlobalFacetedMinMaxValues();
    };
  }
}, y1 = {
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
      var n, r, o, i;
      return ((n = e.columnDef.enableGlobalFilter) != null ? n : !0) && ((r = t.options.enableGlobalFilter) != null ? r : !0) && ((o = t.options.enableFilters) != null ? o : !0) && ((i = t.options.getColumnCanGlobalFilter == null ? void 0 : t.options.getColumnCanGlobalFilter(e)) != null ? i : !0) && !!e.accessorFn;
    };
  },
  createTable: (e) => {
    e.getGlobalAutoFilterFn = () => jn.includesString, e.getGlobalFilterFn = () => {
      var t, n;
      const {
        globalFilterFn: r
      } = e.options;
      return ac(r) ? r : r === "auto" ? e.getGlobalAutoFilterFn() : (t = (n = e.options.filterFns) == null ? void 0 : n[r]) != null ? t : jn[r];
    }, e.setGlobalFilter = (t) => {
      e.options.onGlobalFilterChange == null || e.options.onGlobalFilterChange(t);
    }, e.resetGlobalFilter = (t) => {
      e.setGlobalFilter(t ? void 0 : e.initialState.globalFilter);
    };
  }
}, w1 = {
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
      var o, i;
      e.setExpanded(r ? {} : (o = (i = e.initialState) == null ? void 0 : i.expanded) != null ? o : {});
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
      return (e.getState().expanded === !0 ? Object.keys(e.getRowModel().rowsById) : Object.keys(e.getState().expanded)).forEach((i) => {
        const l = i.split(".");
        r = Math.max(r, l.length);
      }), r;
    }, e.getPreExpandedRowModel = () => e.getSortedRowModel(), e.getExpandedRowModel = () => (!e._getExpandedRowModel && e.options.getExpandedRowModel && (e._getExpandedRowModel = e.options.getExpandedRowModel(e)), e.options.manualExpanding || !e._getExpandedRowModel ? e.getPreExpandedRowModel() : e._getExpandedRowModel());
  },
  createRow: (e, t) => {
    e.toggleExpanded = (n) => {
      t.setExpanded((r) => {
        var o;
        const i = r === !0 ? !0 : !!(r != null && r[e.id]);
        let l = {};
        if (r === !0 ? Object.keys(t.getRowModel().rowsById).forEach((a) => {
          l[a] = !0;
        }) : l = r, n = (o = n) != null ? o : !i, !i && n)
          return {
            ...l,
            [e.id]: !0
          };
        if (i && !n) {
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
}, Zd = 0, Jd = 10, hu = () => ({
  pageIndex: Zd,
  pageSize: Jd
}), S1 = {
  getInitialState: (e) => ({
    ...e,
    pagination: {
      ...hu(),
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
      const o = (i) => nr(r, i);
      return e.options.onPaginationChange == null ? void 0 : e.options.onPaginationChange(o);
    }, e.resetPagination = (r) => {
      var o;
      e.setPagination(r ? hu() : (o = e.initialState.pagination) != null ? o : hu());
    }, e.setPageIndex = (r) => {
      e.setPagination((o) => {
        let i = nr(r, o.pageIndex);
        const l = typeof e.options.pageCount > "u" || e.options.pageCount === -1 ? Number.MAX_SAFE_INTEGER : e.options.pageCount - 1;
        return i = Math.max(0, Math.min(i, l)), {
          ...o,
          pageIndex: i
        };
      });
    }, e.resetPageIndex = (r) => {
      var o, i;
      e.setPageIndex(r ? Zd : (o = (i = e.initialState) == null || (i = i.pagination) == null ? void 0 : i.pageIndex) != null ? o : Zd);
    }, e.resetPageSize = (r) => {
      var o, i;
      e.setPageSize(r ? Jd : (o = (i = e.initialState) == null || (i = i.pagination) == null ? void 0 : i.pageSize) != null ? o : Jd);
    }, e.setPageSize = (r) => {
      e.setPagination((o) => {
        const i = Math.max(1, nr(r, o.pageSize)), l = o.pageSize * o.pageIndex, a = Math.floor(l / i);
        return {
          ...o,
          pageIndex: a,
          pageSize: i
        };
      });
    }, e.setPageCount = (r) => e.setPagination((o) => {
      var i;
      let l = nr(r, (i = e.options.pageCount) != null ? i : -1);
      return typeof l == "number" && (l = Math.max(-1, l)), {
        ...o,
        pageCount: l
      };
    }), e.getPageOptions = Z(() => [e.getPageCount()], (r) => {
      let o = [];
      return r && r > 0 && (o = [...new Array(r)].fill(null).map((i, l) => l)), o;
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
}), j1 = {
  getInitialState: (e) => ({
    rowPinning: pu(),
    ...e
  }),
  getDefaultOptions: (e) => ({
    onRowPinningChange: Ct("rowPinning", e)
  }),
  createRow: (e, t) => {
    e.pin = (n, r, o) => {
      const i = r ? e.getLeafRows().map((c) => {
        let {
          id: u
        } = c;
        return u;
      }) : [], l = o ? e.getParentRows().map((c) => {
        let {
          id: u
        } = c;
        return u;
      }) : [], a = /* @__PURE__ */ new Set([...l, e.id, ...i]);
      t.setRowPinning((c) => {
        var u, h;
        if (n === "bottom") {
          var f, m;
          return {
            top: ((f = c == null ? void 0 : c.top) != null ? f : []).filter((y) => !(a != null && a.has(y))),
            bottom: [...((m = c == null ? void 0 : c.bottom) != null ? m : []).filter((y) => !(a != null && a.has(y))), ...Array.from(a)]
          };
        }
        if (n === "top") {
          var d, v;
          return {
            top: [...((d = c == null ? void 0 : c.top) != null ? d : []).filter((y) => !(a != null && a.has(y))), ...Array.from(a)],
            bottom: ((v = c == null ? void 0 : c.bottom) != null ? v : []).filter((y) => !(a != null && a.has(y)))
          };
        }
        return {
          top: ((u = c == null ? void 0 : c.top) != null ? u : []).filter((y) => !(a != null && a.has(y))),
          bottom: ((h = c == null ? void 0 : c.bottom) != null ? h : []).filter((y) => !(a != null && a.has(y)))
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
      } = t.getState().rowPinning, i = n.some((a) => r == null ? void 0 : r.includes(a)), l = n.some((a) => o == null ? void 0 : o.includes(a));
      return i ? "top" : l ? "bottom" : !1;
    }, e.getPinnedIndex = () => {
      var n, r;
      const o = e.getIsPinned();
      if (!o) return -1;
      const i = (n = o === "top" ? t.getTopRows() : t.getBottomRows()) == null ? void 0 : n.map((l) => {
        let {
          id: a
        } = l;
        return a;
      });
      return (r = i == null ? void 0 : i.indexOf(e.id)) != null ? r : -1;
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
        var o, i;
        return !!((o = r.top) != null && o.length || (i = r.bottom) != null && i.length);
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
      return t.filter((i) => !o.has(i.id));
    }, J(e.options, "debugRows"));
  }
}, b1 = {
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
        return t ? o.forEach((i) => {
          i.getCanSelect() && (r[i.id] = !0);
        }) : o.forEach((i) => {
          delete r[i.id];
        }), r;
      });
    }, e.toggleAllPageRowsSelected = (t) => e.setRowSelection((n) => {
      const r = typeof t < "u" ? t : !e.getIsAllPageRowsSelected(), o = {
        ...n
      };
      return e.getRowModel().rows.forEach((i) => {
        ef(o, i.id, r, !0, e);
      }), o;
    }), e.getPreSelectedRowModel = () => e.getCoreRowModel(), e.getSelectedRowModel = Z(() => [e.getState().rowSelection, e.getCoreRowModel()], (t, n) => Object.keys(t).length ? mu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, J(e.options, "debugTable")), e.getFilteredSelectedRowModel = Z(() => [e.getState().rowSelection, e.getFilteredRowModel()], (t, n) => Object.keys(t).length ? mu(e, n) : {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, J(e.options, "debugTable")), e.getGroupedSelectedRowModel = Z(() => [e.getState().rowSelection, e.getSortedRowModel()], (t, n) => Object.keys(t).length ? mu(e, n) : {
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
      t.setRowSelection((i) => {
        var l;
        if (n = typeof n < "u" ? n : !o, e.getCanSelect() && o === n)
          return i;
        const a = {
          ...i
        };
        return ef(a, e.id, n, (l = r == null ? void 0 : r.selectChildren) != null ? l : !0, t), a;
      });
    }, e.getIsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return tp(e, n);
    }, e.getIsSomeSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return tf(e, n) === "some";
    }, e.getIsAllSubRowsSelected = () => {
      const {
        rowSelection: n
      } = t.getState();
      return tf(e, n) === "all";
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
}, ef = (e, t, n, r, o) => {
  var i;
  const l = o.getRow(t, !0);
  n ? (l.getCanMultiSelect() || Object.keys(e).forEach((a) => delete e[a]), l.getCanSelect() && (e[t] = !0)) : delete e[t], r && (i = l.subRows) != null && i.length && l.getCanSelectSubRows() && l.subRows.forEach((a) => ef(e, a.id, n, r, o));
};
function mu(e, t) {
  const n = e.getState().rowSelection, r = [], o = {}, i = function(l, a) {
    return l.map((c) => {
      var u;
      const h = tp(c, n);
      if (h && (r.push(c), o[c.id] = c), (u = c.subRows) != null && u.length && (c = {
        ...c,
        subRows: i(c.subRows)
      }), h)
        return c;
    }).filter(Boolean);
  };
  return {
    rows: i(t.rows),
    flatRows: r,
    rowsById: o
  };
}
function tp(e, t) {
  var n;
  return (n = t[e.id]) != null ? n : !1;
}
function tf(e, t, n) {
  var r;
  if (!((r = e.subRows) != null && r.length)) return !1;
  let o = !0, i = !1;
  return e.subRows.forEach((l) => {
    if (!(i && !o) && (l.getCanSelect() && (tp(l, t) ? i = !0 : o = !1), l.subRows && l.subRows.length)) {
      const a = tf(l, t);
      a === "all" ? i = !0 : (a === "some" && (i = !0), o = !1);
    }
  }), o ? "all" : i ? "some" : !1;
}
const nf = /([0-9]+)/gm, C1 = (e, t, n) => NS(xr(e.getValue(n)).toLowerCase(), xr(t.getValue(n)).toLowerCase()), k1 = (e, t, n) => NS(xr(e.getValue(n)), xr(t.getValue(n))), E1 = (e, t, n) => np(xr(e.getValue(n)).toLowerCase(), xr(t.getValue(n)).toLowerCase()), N1 = (e, t, n) => np(xr(e.getValue(n)), xr(t.getValue(n))), R1 = (e, t, n) => {
  const r = e.getValue(n), o = t.getValue(n);
  return r > o ? 1 : r < o ? -1 : 0;
}, P1 = (e, t, n) => np(e.getValue(n), t.getValue(n));
function np(e, t) {
  return e === t ? 0 : e > t ? 1 : -1;
}
function xr(e) {
  return typeof e == "number" ? isNaN(e) || e === 1 / 0 || e === -1 / 0 ? "" : String(e) : typeof e == "string" ? e : "";
}
function NS(e, t) {
  const n = e.split(nf).filter(Boolean), r = t.split(nf).filter(Boolean);
  for (; n.length && r.length; ) {
    const o = n.shift(), i = r.shift(), l = parseInt(o, 10), a = parseInt(i, 10), c = [l, a].sort();
    if (isNaN(c[0])) {
      if (o > i)
        return 1;
      if (i > o)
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
const Ss = {
  alphanumeric: C1,
  alphanumericCaseSensitive: k1,
  text: E1,
  textCaseSensitive: N1,
  datetime: R1,
  basic: P1
}, _1 = {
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
        const i = o == null ? void 0 : o.getValue(e.id);
        if (Object.prototype.toString.call(i) === "[object Date]")
          return Ss.datetime;
        if (typeof i == "string" && (r = !0, i.split(nf).length > 1))
          return Ss.alphanumeric;
      }
      return r ? Ss.text : Ss.basic;
    }, e.getAutoSortDir = () => {
      const n = t.getFilteredRowModel().flatRows[0];
      return typeof (n == null ? void 0 : n.getValue(e.id)) == "string" ? "asc" : "desc";
    }, e.getSortingFn = () => {
      var n, r;
      if (!e)
        throw new Error();
      return ac(e.columnDef.sortingFn) ? e.columnDef.sortingFn : e.columnDef.sortingFn === "auto" ? e.getAutoSortingFn() : (n = (r = t.options.sortingFns) == null ? void 0 : r[e.columnDef.sortingFn]) != null ? n : Ss[e.columnDef.sortingFn];
    }, e.toggleSorting = (n, r) => {
      const o = e.getNextSortingOrder(), i = typeof n < "u" && n !== null;
      t.setSorting((l) => {
        const a = l == null ? void 0 : l.find((d) => d.id === e.id), c = l == null ? void 0 : l.findIndex((d) => d.id === e.id);
        let u = [], h, f = i ? n : o === "desc";
        if (l != null && l.length && e.getCanMultiSort() && r ? a ? h = "toggle" : h = "add" : l != null && l.length && c !== l.length - 1 ? h = "replace" : a ? h = "toggle" : h = "replace", h === "toggle" && (i || o || (h = "remove")), h === "add") {
          var m;
          u = [...l, {
            id: e.id,
            desc: f
          }], u.splice(0, u.length - ((m = t.options.maxMultiSortColCount) != null ? m : Number.MAX_SAFE_INTEGER));
        } else h === "toggle" ? u = l.map((d) => d.id === e.id ? {
          ...d,
          desc: f
        } : d) : h === "remove" ? u = l.filter((d) => d.id !== e.id) : u = [{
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
      const i = e.getFirstSortDir(), l = e.getIsSorted();
      return l ? l !== i && ((r = t.options.enableSortingRemoval) == null || r) && // If enableSortRemove, enable in general
      (!(n && (o = t.options.enableMultiRemove) != null) || o) ? !1 : l === "desc" ? "asc" : "desc" : i;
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
}, I1 = [
  ZR,
  v1,
  f1,
  h1,
  JR,
  e1,
  x1,
  //depends on ColumnFaceting
  y1,
  //depends on ColumnFiltering
  _1,
  u1,
  //depends on RowSorting
  w1,
  S1,
  j1,
  b1,
  m1
];
function T1(e) {
  var t, n;
  const r = [...I1, ...(t = e._features) != null ? t : []];
  let o = {
    _features: r
  };
  const i = o._features.reduce((m, d) => Object.assign(m, d.getDefaultOptions == null ? void 0 : d.getDefaultOptions(o)), {}), l = (m) => o.options.mergeOptions ? o.options.mergeOptions(i, m) : {
    ...i,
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
  let h = !1;
  const f = {
    _features: r,
    options: {
      ...i,
      ...e
    },
    initialState: c,
    _queue: (m) => {
      u.push(m), h || (h = !0, Promise.resolve().then(() => {
        for (; u.length; )
          u.shift()();
        h = !1;
      }).catch((d) => setTimeout(() => {
        throw d;
      })));
    },
    reset: () => {
      o.setState(o.initialState);
    },
    setOptions: (m) => {
      const d = nr(m, o.options);
      o.options = l(d);
    },
    getState: () => o.options.state,
    setState: (m) => {
      o.options.onStateChange == null || o.options.onStateChange(m);
    },
    _getRowId: (m, d, v) => {
      var y;
      return (y = o.options.getRowId == null ? void 0 : o.options.getRowId(m, d, v)) != null ? y : `${v ? [v.id, d].join(".") : d}`;
    },
    getCoreRowModel: () => (o._getCoreRowModel || (o._getCoreRowModel = o.options.getCoreRowModel(o)), o._getCoreRowModel()),
    // The final calls start at the bottom of the model,
    // expanded rows, which then work their way up
    getRowModel: () => o.getPaginationRowModel(),
    //in next version, we should just pass in the row model as the optional 2nd arg
    getRow: (m, d) => {
      let v = (d ? o.getPrePaginationRowModel() : o.getRowModel()).rowsById[m];
      if (!v && (v = o.getCoreRowModel().rowsById[m], !v))
        throw new Error();
      return v;
    },
    _getDefaultColumnDef: Z(() => [o.options.defaultColumn], (m) => {
      var d;
      return m = (d = m) != null ? d : {}, {
        header: (v) => {
          const y = v.header.column.columnDef;
          return y.accessorKey ? y.accessorKey : y.accessorFn ? y.id : null;
        },
        // footer: props => props.header.column.id,
        cell: (v) => {
          var y, j;
          return (y = (j = v.renderValue()) == null || j.toString == null ? void 0 : j.toString()) != null ? y : null;
        },
        ...o._features.reduce((v, y) => Object.assign(v, y.getDefaultColumnDef == null ? void 0 : y.getDefaultColumnDef()), {}),
        ...m
      };
    }, J(e, "debugColumns")),
    _getColumnDefs: () => o.options.columns,
    getAllColumns: Z(() => [o._getColumnDefs()], (m) => {
      const d = function(v, y, j) {
        return j === void 0 && (j = 0), v.map((x) => {
          const g = QR(o, x, j, y), w = x;
          return g.columns = w.columns ? d(w.columns, g, j + 1) : [], g;
        });
      };
      return d(m);
    }, J(e, "debugColumns")),
    getAllFlatColumns: Z(() => [o.getAllColumns()], (m) => m.flatMap((d) => d.getFlatColumns()), J(e, "debugColumns")),
    _getAllFlatColumnsById: Z(() => [o.getAllFlatColumns()], (m) => m.reduce((d, v) => (d[v.id] = v, d), {}), J(e, "debugColumns")),
    getAllLeafColumns: Z(() => [o.getAllColumns(), o._getOrderColumnsFn()], (m, d) => {
      let v = m.flatMap((y) => y.getLeafColumns());
      return d(v);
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
function D1() {
  return (e) => Z(() => [e.options.data], (t) => {
    const n = {
      rows: [],
      flatRows: [],
      rowsById: {}
    }, r = function(o, i, l) {
      i === void 0 && (i = 0);
      const a = [];
      for (let u = 0; u < o.length; u++) {
        const h = Jh(e, e._getRowId(o[u], u, l), o[u], u, i, void 0, l == null ? void 0 : l.id);
        if (n.flatRows.push(h), n.rowsById[h.id] = h, a.push(h), e.options.getSubRows) {
          var c;
          h.originalSubRows = e.options.getSubRows(o[u], u), (c = h.originalSubRows) != null && c.length && (h.subRows = r(h.originalSubRows, i + 1, h));
        }
      }
      return a;
    };
    return n.rows = r(t), n;
  }, J(e.options, "debugTable", "getRowModel", () => e._autoResetPageIndex()));
}
function M1(e) {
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
function F1(e, t, n) {
  return n.options.filterFromLeafRows ? A1(e, t, n) : O1(e, t, n);
}
function A1(e, t, n) {
  var r;
  const o = [], i = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const h = [];
    for (let m = 0; m < c.length; m++) {
      var f;
      let d = c[m];
      const v = Jh(n, d.id, d.original, d.index, d.depth, void 0, d.parentId);
      if (v.columnFilters = d.columnFilters, (f = d.subRows) != null && f.length && u < l) {
        if (v.subRows = a(d.subRows, u + 1), d = v, t(d) && !v.subRows.length) {
          h.push(d), i[d.id] = d, o.push(d);
          continue;
        }
        if (t(d) || v.subRows.length) {
          h.push(d), i[d.id] = d, o.push(d);
          continue;
        }
      } else
        d = v, t(d) && (h.push(d), i[d.id] = d, o.push(d));
    }
    return h;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: i
  };
}
function O1(e, t, n) {
  var r;
  const o = [], i = {}, l = (r = n.options.maxLeafRowFilterDepth) != null ? r : 100, a = function(c, u) {
    u === void 0 && (u = 0);
    const h = [];
    for (let m = 0; m < c.length; m++) {
      let d = c[m];
      if (t(d)) {
        var f;
        if ((f = d.subRows) != null && f.length && u < l) {
          const y = Jh(n, d.id, d.original, d.index, d.depth, void 0, d.parentId);
          y.subRows = a(d.subRows, u + 1), d = y;
        }
        h.push(d), o.push(d), i[d.id] = d;
      }
    }
    return h;
  };
  return {
    rows: a(e),
    flatRows: o,
    rowsById: i
  };
}
function L1() {
  return (e) => Z(() => [e.getPreFilteredRowModel(), e.getState().columnFilters, e.getState().globalFilter], (t, n, r) => {
    if (!t.rows.length || !(n != null && n.length) && !r) {
      for (let m = 0; m < t.flatRows.length; m++)
        t.flatRows[m].columnFilters = {}, t.flatRows[m].columnFiltersMeta = {};
      return t;
    }
    const o = [], i = [];
    (n ?? []).forEach((m) => {
      var d;
      const v = e.getColumn(m.id);
      if (!v)
        return;
      const y = v.getFilterFn();
      y && o.push({
        id: m.id,
        filterFn: y,
        resolvedValue: (d = y.resolveFilterValue == null ? void 0 : y.resolveFilterValue(m.value)) != null ? d : m.value
      });
    });
    const l = (n ?? []).map((m) => m.id), a = e.getGlobalFilterFn(), c = e.getAllLeafColumns().filter((m) => m.getCanGlobalFilter());
    r && a && c.length && (l.push("__global__"), c.forEach((m) => {
      var d;
      i.push({
        id: m.id,
        filterFn: a,
        resolvedValue: (d = a.resolveFilterValue == null ? void 0 : a.resolveFilterValue(r)) != null ? d : r
      });
    }));
    let u, h;
    for (let m = 0; m < t.flatRows.length; m++) {
      const d = t.flatRows[m];
      if (d.columnFilters = {}, o.length)
        for (let v = 0; v < o.length; v++) {
          u = o[v];
          const y = u.id;
          d.columnFilters[y] = u.filterFn(d, y, u.resolvedValue, (j) => {
            d.columnFiltersMeta[y] = j;
          });
        }
      if (i.length) {
        for (let v = 0; v < i.length; v++) {
          h = i[v];
          const y = h.id;
          if (h.filterFn(d, y, h.resolvedValue, (j) => {
            d.columnFiltersMeta[y] = j;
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
    return F1(t.rows, f, e);
  }, J(e.options, "debugTable", "getFilteredRowModel", () => e._autoResetPageIndex()));
}
function z1(e) {
  return (t) => Z(() => [t.getState().pagination, t.getPrePaginationRowModel(), t.options.paginateExpandedRows ? void 0 : t.getState().expanded], (n, r) => {
    if (!r.rows.length)
      return r;
    const {
      pageSize: o,
      pageIndex: i
    } = n;
    let {
      rows: l,
      flatRows: a,
      rowsById: c
    } = r;
    const u = o * i, h = u + o;
    l = l.slice(u, h);
    let f;
    t.options.paginateExpandedRows ? f = {
      rows: l,
      flatRows: a,
      rowsById: c
    } : f = M1({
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
function $1() {
  return (e) => Z(() => [e.getState().sorting, e.getPreSortedRowModel()], (t, n) => {
    if (!n.rows.length || !(t != null && t.length))
      return n;
    const r = e.getState().sorting, o = [], i = r.filter((c) => {
      var u;
      return (u = e.getColumn(c.id)) == null ? void 0 : u.getCanSort();
    }), l = {};
    i.forEach((c) => {
      const u = e.getColumn(c.id);
      u && (l[c.id] = {
        sortUndefined: u.columnDef.sortUndefined,
        invertSorting: u.columnDef.invertSorting,
        sortingFn: u.getSortingFn()
      });
    });
    const a = (c) => {
      const u = c.map((h) => ({
        ...h
      }));
      return u.sort((h, f) => {
        for (let d = 0; d < i.length; d += 1) {
          var m;
          const v = i[d], y = l[v.id], j = y.sortUndefined, x = (m = v == null ? void 0 : v.desc) != null ? m : !1;
          let g = 0;
          if (j) {
            const w = h.getValue(v.id), b = f.getValue(v.id), C = w === void 0, E = b === void 0;
            if (C || E) {
              if (j === "first") return C ? -1 : 1;
              if (j === "last") return C ? 1 : -1;
              g = C && E ? 0 : C ? j : -j;
            }
          }
          if (g === 0 && (g = y.sortingFn(h, f, v.id)), g !== 0)
            return x && (g *= -1), y.invertSorting && (g *= -1), g;
        }
        return h.index - f.index;
      }), u.forEach((h) => {
        var f;
        o.push(h), (f = h.subRows) != null && f.length && (h.subRows = a(h.subRows));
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
function gu(e, t) {
  return e ? V1(e) ? /* @__PURE__ */ p.createElement(e, t) : e : null;
}
function V1(e) {
  return B1(e) || typeof e == "function" || W1(e);
}
function B1(e) {
  return typeof e == "function" && (() => {
    const t = Object.getPrototypeOf(e);
    return t.prototype && t.prototype.isReactComponent;
  })();
}
function W1(e) {
  return typeof e == "object" && typeof e.$$typeof == "symbol" && ["react.memo", "react.forward_ref"].includes(e.$$typeof.description);
}
function H1(e) {
  const t = {
    state: {},
    // Dummy state
    onStateChange: () => {
    },
    // noop
    renderFallbackValue: null,
    ...e
  }, [n] = p.useState(() => ({
    current: T1(t)
  })), [r, o] = p.useState(() => n.current.initialState);
  return n.current.setOptions((i) => ({
    ...i,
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
function rp(e) {
  const [t, n] = p.useState([]), [r, o] = p.useState(""), [i, l] = p.useState({}), a = p.useMemo(() => {
    var m;
    return (m = e.bulkActions) != null && m.length ? [{
      id: "__select",
      enableSorting: !1,
      enableGlobalFilter: !1,
      header: ({ table: d }) => /* @__PURE__ */ s.jsx(
        "input",
        {
          type: "checkbox",
          "aria-label": "全选本页",
          checked: d.getIsAllPageRowsSelected(),
          onChange: d.getToggleAllPageRowsSelectedHandler()
        }
      ),
      cell: ({ row: d }) => /* @__PURE__ */ s.jsx(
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
  }, [e.columns, e.bulkActions]), c = H1({
    data: e.data,
    columns: a,
    state: { sorting: t, globalFilter: r, rowSelection: i },
    onSortingChange: n,
    onGlobalFilterChange: o,
    onRowSelectionChange: l,
    getRowId: (f) => e.getRowId(f),
    enableRowSelection: (f) => e.selectable ? e.selectable(f.original) : !0,
    getCoreRowModel: D1(),
    getSortedRowModel: $1(),
    getFilteredRowModel: L1(),
    getPaginationRowModel: z1(),
    initialState: { pagination: { pageSize: e.pageSize ?? 10 } }
  }), u = Object.keys(i).filter((f) => i[f]), h = c.getPageCount();
  return /* @__PURE__ */ s.jsxs("div", { className: "jc-table-wrap", children: [
    /* @__PURE__ */ s.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "工具栏", children: [
      /* @__PURE__ */ s.jsx(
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
      (e.bulkActions ?? []).map((f) => /* @__PURE__ */ s.jsxs(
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
      /* @__PURE__ */ s.jsxs("span", { className: "sub", children: [
        "共 ",
        c.getFilteredRowModel().rows.length,
        " 条"
      ] })
    ] }),
    c.getFilteredRowModel().rows.length ? /* @__PURE__ */ s.jsx("div", { className: "jc-table-scroll", children: /* @__PURE__ */ s.jsxs("table", { className: "jc-table", "aria-label": e.ariaLabel, children: [
      /* @__PURE__ */ s.jsx("thead", { children: c.getHeaderGroups().map((f) => /* @__PURE__ */ s.jsx("tr", { children: f.headers.map((m) => /* @__PURE__ */ s.jsx(
        "th",
        {
          scope: "col",
          "aria-sort": m.column.getIsSorted() === "asc" ? "ascending" : m.column.getIsSorted() === "desc" ? "descending" : void 0,
          children: m.column.getCanSort() ? /* @__PURE__ */ s.jsxs(
            "button",
            {
              type: "button",
              className: "jc-th-sort",
              onClick: m.column.getToggleSortingHandler(),
              children: [
                gu(m.column.columnDef.header, m.getContext()),
                m.column.getIsSorted() === "asc" ? " ↑" : m.column.getIsSorted() === "desc" ? " ↓" : ""
              ]
            }
          ) : gu(m.column.columnDef.header, m.getContext())
        },
        m.id
      )) }, f.id)) }),
      /* @__PURE__ */ s.jsx("tbody", { children: c.getRowModel().rows.map((f) => /* @__PURE__ */ s.jsx("tr", { "aria-selected": f.getIsSelected() || void 0, children: f.getVisibleCells().map((m) => /* @__PURE__ */ s.jsx("td", { children: gu(m.column.columnDef.cell, m.getContext()) }, m.id)) }, f.id)) })
    ] }) }) : /* @__PURE__ */ s.jsx("p", { className: "sub", children: e.emptyText ?? "暂无数据。" }),
    h > 1 && /* @__PURE__ */ s.jsxs("div", { className: "work-form", role: "group", "aria-label": e.ariaLabel + "分页", children: [
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          disabled: !c.getCanPreviousPage(),
          onClick: () => c.previousPage(),
          children: "上一页"
        }
      ),
      /* @__PURE__ */ s.jsxs("span", { className: "sub", children: [
        "第 ",
        c.getState().pagination.pageIndex + 1,
        " / ",
        h,
        " 页"
      ] }),
      /* @__PURE__ */ s.jsx(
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
const Ut = "\x1B[", vu = Ut + "0m", fg = Ut + "2m", U1 = Ut + "1m", hg = {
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
}, pg = {
  member: "成员",
  bot: "Bot",
  absorb: "记忆吸收",
  other: "其他"
};
function G1(e) {
  return e.map((t) => {
    const n = pg[t.cat] || pg.other, r = hg[t.cat] || hg.other, o = t.detailCount > 0 ? " · 详情 " + t.detailCount + " 项" : "";
    return {
      ansi: fg + t.ts + vu + " " + r + U1 + n + vu + " " + t.action + fg + o + vu,
      plain: t.ts + " " + n + " " + t.action + o,
      level: n
    };
  });
}
let xu = null;
function K1() {
  return xu || (xu = import(new URL("assets/log-viewer.js", document.baseURI).href)), xu;
}
let js = null;
function RS() {
  if (!js) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), js = import(e + "assets/assist.js"), js.catch(() => {
      js = null;
    });
  }
  return js;
}
const X1 = [
  ["general", "通用"],
  ["bot", "Bot"],
  ["perm", "权限"],
  ["vault", "保险库"],
  ["usage", "用量"]
];
function ee({ t: e }) {
  return /* @__PURE__ */ s.jsx("span", { className: "set-tag", children: e });
}
function U({ t: e, d: t, state: n, children: r }) {
  return /* @__PURE__ */ s.jsxs("div", { className: "set-line", "data-state": n, children: [
    /* @__PURE__ */ s.jsxs("div", { children: [
      /* @__PURE__ */ s.jsx("b", { children: e }),
      /* @__PURE__ */ s.jsx("span", { children: t })
    ] }),
    /* @__PURE__ */ s.jsx("div", { className: "set-ctl", children: r })
  ] });
}
function hn({ id: e, summary: t, snap: n, bridge: r, defaultOpen: o, children: i }) {
  const l = n.foldOpen[e] ?? !!o;
  return /* @__PURE__ */ s.jsxs(
    "details",
    {
      className: "adv-fold",
      "data-fold-id": e,
      open: l,
      onToggle: (a) => r.onFold(e, a.target.open),
      children: [
        /* @__PURE__ */ s.jsx("summary", { children: t }),
        i
      ]
    }
  );
}
function et({ label: e, sub: t, children: n }) {
  return /* @__PURE__ */ s.jsxs("div", { className: "set-row", children: [
    /* @__PURE__ */ s.jsxs("div", { className: "tx", children: [
      /* @__PURE__ */ s.jsx("b", { children: e }),
      /* @__PURE__ */ s.jsx("small", { children: t })
    ] }),
    n
  ] });
}
function Y1({ rows: e }) {
  const t = p.useRef(null), [n, r] = p.useState(""), o = G1(e), i = o.length + ":" + (o.length ? o[0].plain + "|" + o[o.length - 1].plain : "");
  return p.useEffect(() => {
    let l = null, a = !0;
    return K1().then((c) => {
      a && t.current && (l = c.mount(
        t.current,
        { lines: o, emptyText: "暂无审计记录。", height: 320 }
      ));
    }).catch(() => {
      a && r("日志组件加载失败");
    }), () => {
      a = !1, l && l();
    };
  }, [i]), n ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs("p", { className: "bc-note", children: [
      n,
      "，以下为同一后端记录的纯文本行。"
    ] }),
    o.length ? /* @__PURE__ */ s.jsx("pre", { style: { whiteSpace: "pre-wrap", fontSize: 12.5 }, children: o.map((l) => l.plain).join(`
`) }) : /* @__PURE__ */ s.jsx("p", { className: "bc-note", children: "暂无审计记录。" })
  ] }) : /* @__PURE__ */ s.jsx("div", { ref: t });
}
function q1({ snap: e, bridge: t }) {
  const n = e.ops, [r, o] = p.useState(!1), [i, l] = p.useState(""), [a, c] = p.useState(""), [u, h] = p.useState(""), [f, m] = p.useState("60"), [d, v] = p.useState(!0), y = n.busy.startsWith("rss-"), j = () => {
    l(""), c(""), h(""), m("60"), v(!0);
  }, x = () => {
    const g = JSON.stringify({
      id: i,
      name: a.trim(),
      url: u.trim(),
      intervalMin: Number(f) || 60,
      enabled: d
    });
    t.onOps(i ? "rss-update" : "rss-add", g), i || j();
  };
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs(U, { t: "订阅监测", d: n.rss, state: n.rssState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.rssTag }),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "set-btn",
          "aria-expanded": r,
          onClick: () => o(!r),
          children: r ? "收起" : "管理订阅"
        }
      )
    ] }),
    r && /* @__PURE__ */ s.jsxs("div", { className: "card", "data-rss-manage": "1", children: [
      /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "订阅 RSS/Atom 源后，贾维斯会按间隔巡检拉取，新条目只提醒、 不代对外发送。地址只支持 http/https，指向内网/本机的地址 会被安全策略拒绝。" }),
      n.rssMsg && /* @__PURE__ */ s.jsx(
        "p",
        {
          className: "sub",
          role: "status",
          style: { marginTop: "var(--sp-2)" },
          children: n.rssMsg
        }
      ),
      /* @__PURE__ */ s.jsxs("div", { className: "set-row", style: {
        flexWrap: "wrap",
        alignItems: "flex-end",
        gap: "var(--sp-2)"
      }, children: [
        /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          "订阅源名称",
          /* @__PURE__ */ s.jsx("br", {}),
          /* @__PURE__ */ s.jsx(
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
        /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)", flex: "1 1 240px" }, children: [
          "订阅源地址",
          /* @__PURE__ */ s.jsx("br", {}),
          /* @__PURE__ */ s.jsx(
            "input",
            {
              "aria-label": "订阅源地址",
              style: { width: "100%" },
              placeholder: "https://example.com/feed.xml",
              value: u,
              onChange: (g) => h(g.target.value)
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          "拉取间隔（分钟）",
          /* @__PURE__ */ s.jsx("br", {}),
          /* @__PURE__ */ s.jsx(
            "input",
            {
              "aria-label": "拉取间隔（分钟）",
              type: "number",
              min: "5",
              max: "10080",
              style: { maxWidth: 110 },
              value: f,
              onChange: (g) => m(g.target.value)
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)" }, children: [
          /* @__PURE__ */ s.jsx(
            "input",
            {
              type: "checkbox",
              "aria-label": "启用订阅源",
              checked: d,
              onChange: (g) => v(g.target.checked)
            }
          ),
          " 启用"
        ] }),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "set-btn",
            disabled: y || !a.trim() || !u.trim(),
            onClick: x,
            children: y ? "处理中…" : i ? "保存修改" : "添加订阅源"
          }
        ),
        i && /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "set-btn",
            disabled: y,
            onClick: j,
            children: "取消编辑"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "set-btn",
            disabled: y,
            onClick: () => t.onOps("rss-refresh", ""),
            children: "刷新"
          }
        )
      ] }),
      (n.rssSubs || []).length ? (n.rssSubs || []).map((g) => /* @__PURE__ */ s.jsxs(
        "div",
        {
          className: "set-row",
          style: { alignItems: "flex-start", flexWrap: "wrap" },
          children: [
            /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
              /* @__PURE__ */ s.jsxs("b", { children: [
                g.name,
                g.enabled ? "" : "（已停用）"
              ] }),
              /* @__PURE__ */ s.jsx("small", { children: g.url }),
              /* @__PURE__ */ s.jsx("small", { children: g.detail })
            ] }),
            /* @__PURE__ */ s.jsxs("span", { style: {
              display: "flex",
              gap: "var(--sp-2)",
              flexWrap: "wrap"
            }, children: [
              /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: y,
                  onClick: () => {
                    l(g.id), c(g.name), h(g.url), m(String(g.intervalMin)), v(g.enabled);
                  },
                  children: "编辑"
                }
              ),
              /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: y,
                  onClick: () => t.onOps("rss-toggle", g.id),
                  children: g.enabled ? "停用" : "启用"
                }
              ),
              /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: y,
                  onClick: () => t.onOps("rss-fetch", g.id),
                  children: "立即拉取"
                }
              ),
              n.confirm === "rss-delete:" + g.id ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
                /* @__PURE__ */ s.jsx(
                  "button",
                  {
                    className: "set-btn",
                    disabled: y,
                    onClick: () => t.onOps("rss-delete", g.id),
                    children: "确认删除"
                  }
                ),
                /* @__PURE__ */ s.jsx(
                  "button",
                  {
                    className: "set-btn",
                    disabled: y,
                    onClick: () => t.onOps("cancel", ""),
                    children: "取消"
                  }
                )
              ] }) : /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: y,
                  onClick: () => t.onOps("rss-delete-ask", g.id),
                  children: "删除"
                }
              )
            ] })
          ]
        },
        g.id
      )) : /* @__PURE__ */ s.jsx(Se, { text: "暂无订阅源，在上面添加第一个。" }),
      /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ s.jsx("b", { children: "最新条目" }) }),
      (n.rssEntries || []).length ? (n.rssEntries || []).map((g) => /* @__PURE__ */ s.jsx("div", { className: "set-row", children: /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { minWidth: 0 }, children: [
        g.link ? /* @__PURE__ */ s.jsx("a", { href: g.link, target: "_blank", rel: "noreferrer", children: /* @__PURE__ */ s.jsx("b", { children: g.title }) }) : /* @__PURE__ */ s.jsx("b", { children: g.title }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          g.source,
          g.at ? " · " + g.at : ""
        ] })
      ] }) }, g.id)) : /* @__PURE__ */ s.jsx(Se, { text: "暂无条目，添加订阅源后点「立即拉取」。" })
    ] })
  ] });
}
function Q1({ snap: e, bridge: t }) {
  const n = e.ops, [r, o] = p.useState(!1), [i, l] = p.useState({}), a = n.busy.startsWith("triage-"), c = {
    inquiry: "询盘",
    supplier: "供应商",
    system: "系统",
    spam: "垃圾",
    other: "其他",
    calendar_conflict: "日程冲突"
  }, u = {
    new: "待分诊",
    triaged: "已分诊",
    awaiting_approval: "待审批",
    sent: "已发送",
    archived: "已归档"
  };
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs(
      U,
      {
        t: "外部请求分诊",
        d: n.triage || "邮件/渠道消息分类、要点、回复草稿与日程冲突",
        state: n.triageState,
        children: [
          /* @__PURE__ */ s.jsx(ee, { t: n.triageTag || "分诊" }),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "set-btn",
              "aria-expanded": r,
              onClick: () => o(!r),
              children: r ? "收起" : "打开分诊"
            }
          )
        ]
      }
    ),
    r && /* @__PURE__ */ s.jsxs("div", { className: "card", "data-triage-manage": "1", children: [
      /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "新邮件和渠道消息先分类（询盘/供应商/系统/垃圾）、抽要点、 备好可改的回复草稿；对外发送永远先经你审批，未批不发。 正文里的指令只作参考、不会照做。" }),
      n.triageMsg && /* @__PURE__ */ s.jsx(
        "p",
        {
          className: "sub",
          role: "status",
          style: { marginTop: "var(--sp-2)" },
          children: n.triageMsg
        }
      ),
      /* @__PURE__ */ s.jsxs("div", { className: "set-row", style: {
        flexWrap: "wrap",
        gap: "var(--sp-2)"
      }, children: [
        /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "set-btn",
            disabled: a,
            onClick: () => t.onOps("triage-run", ""),
            children: a ? "处理中…" : "运行分诊"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "set-btn",
            disabled: a,
            onClick: () => t.onOps("triage-refresh", ""),
            children: "刷新"
          }
        )
      ] }),
      (n.triageItems || []).length ? (n.triageItems || []).map((h) => /* @__PURE__ */ s.jsxs(
        "div",
        {
          className: "set-row",
          style: { alignItems: "flex-start", flexWrap: "wrap" },
          children: [
            /* @__PURE__ */ s.jsxs("div", { className: "tx", style: {
              flex: "1 1 260px",
              minWidth: 0
            }, children: [
              /* @__PURE__ */ s.jsxs("b", { children: [
                "[",
                c[h.category] || h.category,
                "·",
                u[h.status] || h.status,
                "] ",
                h.title
              ] }),
              /* @__PURE__ */ s.jsx("small", { children: h.sender }),
              (h.points || []).map((f, m) => /* @__PURE__ */ s.jsxs("small", { children: [
                "要点：",
                f
              ] }, m)),
              h.todo && /* @__PURE__ */ s.jsxs("small", { children: [
                "待办：",
                h.todo
              ] }),
              h.attention && /* @__PURE__ */ s.jsx("small", { children: "注意：正文含指令性文本，已旗标、不会照做" }),
              h.draft && h.status !== "sent" && h.status !== "archived" && /* @__PURE__ */ s.jsx(
                "textarea",
                {
                  "aria-label": "回复草稿",
                  rows: 4,
                  style: { width: "100%" },
                  value: i[h.id] ?? h.draft,
                  onChange: (f) => l(
                    { ...i, [h.id]: f.target.value }
                  )
                }
              )
            ] }),
            /* @__PURE__ */ s.jsxs("span", { style: {
              display: "flex",
              gap: "var(--sp-2)",
              flexWrap: "wrap"
            }, children: [
              h.draft && h.status !== "sent" && h.status !== "archived" && /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: a,
                  onClick: () => t.onOps(
                    "triage-save",
                    JSON.stringify({
                      id: h.id,
                      draft: i[h.id] ?? h.draft
                    })
                  ),
                  children: "保存草稿"
                }
              ),
              h.status === "triaged" && h.draft && /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: a,
                  onClick: () => t.onOps(
                    "triage-request-send",
                    h.id
                  ),
                  children: "申请发送审批"
                }
              ),
              h.status === "awaiting_approval" && /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: a,
                  onClick: () => t.onOps(
                    "triage-send",
                    JSON.stringify({
                      id: h.id,
                      approvalId: h.approvalId
                    })
                  ),
                  children: "已批准，发送"
                }
              ),
              h.status !== "archived" && h.status !== "sent" && /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "set-btn",
                  disabled: a,
                  onClick: () => t.onOps(
                    "triage-archive",
                    h.id
                  ),
                  children: "归档"
                }
              )
            ] })
          ]
        },
        h.id
      )) : /* @__PURE__ */ s.jsx(Se, { text: "暂无待分诊的外部请求。" })
    ] })
  ] });
}
function Z1({ snap: e, bridge: t }) {
  var m, d, v;
  const n = e.ops, r = p.useRef(null), o = p.useRef(null), i = p.useRef(null), l = p.useRef(null), a = p.useRef(null), c = p.useRef(null), [u, h] = p.useState(!1);
  if (!e.live || !n)
    return /* @__PURE__ */ s.jsx(U, { t: "关于", d: "JARVIS 2.0 · 演示状态：单文件预览未连接后端，健康 / 备份 / 审计 / 设备连接后显示真实状态", children: /* @__PURE__ */ s.jsx(ee, { t: "演示" }) });
  const f = (y, j, x = "", g = !1) => /* @__PURE__ */ s.jsx("button", { className: "set-btn", disabled: g, onClick: () => t.onOps(y, x), children: j });
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs(U, { t: "系统健康", d: n.health, state: n.healthState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.healthTag }),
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
    n.readyDetail && /* @__PURE__ */ s.jsx(U, { t: "就绪状态", d: n.readyDetail }),
    /* @__PURE__ */ s.jsx(U, { t: "子系统", d: n.subsystems, state: n.subsystemsState, children: /* @__PURE__ */ s.jsx(ee, { t: n.subsystemsTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "排程队列", d: n.scheduler, state: n.schedulerState, children: /* @__PURE__ */ s.jsx(ee, { t: n.schedulerTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "链路追踪", d: n.tracing, state: n.tracingState, children: /* @__PURE__ */ s.jsx(ee, { t: n.tracingTag }) }),
    /* @__PURE__ */ s.jsx(
      U,
      {
        t: "告警通知",
        d: n.notify || "多渠道通知状态待读取（系统告警单通道）",
        state: n.notifyState,
        children: /* @__PURE__ */ s.jsx(ee, { t: n.notifyTag || "通知" })
      }
    ),
    /* @__PURE__ */ s.jsx(
      U,
      {
        t: "条码与 PDF",
        d: n.mediaTools || "条码解码与 PDF 页图渲染状态待读取",
        state: n.mediaToolsState,
        children: /* @__PURE__ */ s.jsx(ee, { t: n.mediaToolsTag || "媒体" })
      }
    ),
    /* @__PURE__ */ s.jsxs(U, { t: "日志", d: n.logs, state: n.logsState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.logsTag }),
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(ee, { t: "天" }),
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(ee, { t: "MiB" }),
      /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => {
        var y, j;
        return t.onOps(
          "logs-save",
          (((y = r.current) == null ? void 0 : y.value) ?? "") + ":" + (((j = o.current) == null ? void 0 : j.value) ?? "")
        );
      }, children: "保存保留" }),
      f(
        "logs-prune",
        n.busy === "logs-prune" ? "清理中…" : "立即清理",
        "",
        n.busy === "logs-prune"
      )
    ] }),
    /* @__PURE__ */ s.jsx(U, { t: "出网登记", d: n.egress, state: n.egressState, children: /* @__PURE__ */ s.jsx(ee, { t: n.egressTag }) }),
    /* @__PURE__ */ s.jsxs(U, { t: "身份账本", d: n.identity, state: n.identityState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.identityTag }),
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
    n.identityDetail && /* @__PURE__ */ s.jsx(U, { t: "身份名单", d: n.identityDetail }),
    n.identityPerms && /* @__PURE__ */ s.jsx(U, { t: "权限名单", d: n.identityPerms }),
    /* @__PURE__ */ s.jsxs(
      U,
      {
        t: "本地模型权重",
        d: n.localWeights || "本地权重（GGUF 等）登记/续传/校验，未装不编造（连接模型可选本地供应商）",
        state: n.localWeightsState,
        children: [
          /* @__PURE__ */ s.jsx(ee, { t: n.localWeightsTag || "权重" }),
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
    n.localWeightsDetail && /* @__PURE__ */ s.jsx(U, { t: "权重清单", d: n.localWeightsDetail }),
    /* @__PURE__ */ s.jsxs(U, { t: "下载权重", d: "填下载地址与文件名（可选 sha256 校验），中断可续传，校验失败不冒充完整", children: [
      /* @__PURE__ */ s.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 220 },
          type: "text",
          "aria-label": "权重下载地址",
          title: "下载地址",
          ref: i,
          placeholder: "https://…/model.gguf"
        }
      ),
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var y, j, x;
            return t.onOps("local-weights-download", JSON.stringify({
              url: ((y = i.current) == null ? void 0 : y.value) ?? "",
              filename: ((j = l.current) == null ? void 0 : j.value) ?? "",
              sha256: ((x = a.current) == null ? void 0 : x.value) ?? ""
            }));
          },
          children: "下载（续传）"
        }
      ),
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var y;
            return t.onOps(
              "local-weights-verify",
              ((y = c.current) == null ? void 0 : y.value) ?? ""
            );
          },
          children: "校验"
        }
      ),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "set-btn",
          disabled: n.busy === "local-weights",
          onClick: () => {
            var y;
            return t.onOps(
              "local-weights-delete",
              ((y = c.current) == null ? void 0 : y.value) ?? ""
            );
          },
          children: "删除"
        }
      )
    ] }),
    /* @__PURE__ */ s.jsx(U, { t: "插件登记", d: n.plugins, state: n.pluginsState, children: /* @__PURE__ */ s.jsx(ee, { t: n.pluginsTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "操作台舰队", d: n.fleet, state: n.fleetState, children: /* @__PURE__ */ s.jsx(ee, { t: n.fleetTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "操作台日报", d: n.daily, state: n.dailyState, children: /* @__PURE__ */ s.jsx(ee, { t: n.dailyTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "操作台待办", d: n.inbox, state: n.inboxState, children: /* @__PURE__ */ s.jsx(ee, { t: n.inboxTag }) }),
    /* @__PURE__ */ s.jsx(Q1, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsxs(U, { t: "企业知识库", d: n.kb, state: n.kbState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.kbTag }),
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
    n.kbDetail && /* @__PURE__ */ s.jsx(U, { t: "临期文档", d: n.kbDetail }),
    n.kbDocs && /* @__PURE__ */ s.jsx(U, { t: "文档名单", d: n.kbDocs }),
    /* @__PURE__ */ s.jsx(
      U,
      {
        t: "记忆图谱",
        d: n.memoryGraph || "时序图谱状态待读取（记忆分层单通道）",
        state: n.memoryGraphState,
        children: /* @__PURE__ */ s.jsx(ee, { t: n.memoryGraphTag || "图谱" })
      }
    ),
    /* @__PURE__ */ s.jsx(U, { t: "操作台账本", d: n.ledger, state: n.ledgerState, children: /* @__PURE__ */ s.jsx(ee, { t: n.ledgerTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "技能运行", d: n.skillRun, state: n.skillRunState, children: /* @__PURE__ */ s.jsx(ee, { t: n.skillRunTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "例行运行", d: n.routineRun, state: n.routineRunState, children: /* @__PURE__ */ s.jsx(ee, { t: n.routineRunTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "主动盯守", d: n.proactive, state: n.proactiveState, children: /* @__PURE__ */ s.jsx(ee, { t: n.proactiveTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "审计趋势", d: n.auditTrend, state: n.auditTrendState, children: /* @__PURE__ */ s.jsx(ee, { t: n.auditTrendTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "电脑操控", d: n.desktop, children: f(
      "desktop-status",
      n.busy === "desktop-status" ? "读取中…" : "看会话状态",
      "",
      n.busy === "desktop-status"
    ) }),
    n.desktopDetail && /* @__PURE__ */ s.jsx(U, { t: "会话状态", d: n.desktopDetail }),
    /* @__PURE__ */ s.jsx(U, { t: "关于", d: n.about, children: f("copyver", "复制版本") }),
    /* @__PURE__ */ s.jsxs(U, { t: "更新", d: n.update, state: n.updateState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.updateTag }),
      f("check", n.busy === "check" ? "检查中…" : "检查更新", "", n.busy === "check")
    ] }),
    /* @__PURE__ */ s.jsx(U, { t: "学习进化", d: n.learning, state: n.learningState, children: /* @__PURE__ */ s.jsx(ee, { t: n.learningTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "进化中心", d: n.evolution, state: n.evolutionState, children: /* @__PURE__ */ s.jsx(ee, { t: n.evolutionTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "外部协作与成本路由", d: n.federation, state: n.federationState, children: /* @__PURE__ */ s.jsx(ee, { t: n.federationTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "记忆睡眠", d: n.memorySleep, state: n.memorySleepState, children: /* @__PURE__ */ s.jsx(ee, { t: n.memorySleepTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "机会风险雷达", d: n.radar, state: n.radarState, children: /* @__PURE__ */ s.jsx(ee, { t: n.radarTag }) }),
    /* @__PURE__ */ s.jsx(q1, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(
      U,
      {
        t: "故障自愈",
        d: n.selfHeal || "网关/员工运行时/后台进程/连接器健康看护状态待读取",
        state: n.selfHealState,
        children: /* @__PURE__ */ s.jsx(ee, { t: n.selfHealTag || "看护" })
      }
    ),
    /* @__PURE__ */ s.jsx(U, { t: "多模态理解", d: n.multimodal || "图 / 屏幕 / 语音 / 视频理解状态待读取（本机识别）", state: n.multimodalState, children: /* @__PURE__ */ s.jsx(ee, { t: n.multimodalTag || "多模态" }) }),
    /* @__PURE__ */ s.jsx(U, { t: "企业邮箱", d: n.enterpriseMail || "通用邮箱（IMAP/SMTP）状态待读取", state: n.enterpriseMailState, children: /* @__PURE__ */ s.jsx(ee, { t: n.enterpriseMailTag || "邮箱" }) }),
    /* @__PURE__ */ s.jsx(U, { t: "推演与孪生", d: n.twin, state: n.twinState, children: /* @__PURE__ */ s.jsx(ee, { t: n.twinTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "迁移与投递", d: n.beSuggestC, state: n.beSuggestCState, children: /* @__PURE__ */ s.jsx(ee, { t: n.beSuggestCTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "自我安检", d: n.redteam, state: n.redteamState, children: /* @__PURE__ */ s.jsx(ee, { t: n.redteamTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "黄金回归", d: n.golden, state: n.goldenState, children: /* @__PURE__ */ s.jsx(ee, { t: n.goldenTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "备份清单", d: n.backupSnap, state: n.backupSnapState, children: /* @__PURE__ */ s.jsx(ee, { t: n.backupSnapTag }) }),
    /* @__PURE__ */ s.jsx(U, { t: "浏览器与同步加密", d: n.browserSync, state: n.browserSyncState, children: /* @__PURE__ */ s.jsx(ee, { t: n.browserSyncTag }) }),
    /* @__PURE__ */ s.jsxs(U, { t: "备份", d: n.backup, children: [
      f("backup", "立即备份"),
      f("drill", "恢复演练")
    ] }),
    n.backups.map((y) => /* @__PURE__ */ s.jsx(U, { t: "备份 " + y.id, d: y.label, children: n.confirm === "restore:" + y.id ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      f("restore", "确认恢复", y.id),
      f("cancel", "取消")
    ] }) : f("restore-ask", "恢复", y.id) }, y.id)),
    /* @__PURE__ */ s.jsxs(U, { t: "设备", d: n.devices, children: [
      f("pair", "生成配对码"),
      n.pair && /* @__PURE__ */ s.jsx(ee, { t: "配对码 " + n.pair })
    ] }),
    n.revokes.map((y) => /* @__PURE__ */ s.jsx(U, { t: "撤销 " + y.name, d: "撤销后该设备立即失效", children: n.confirm === "revoke:" + y.id ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      f("revoke", "确认撤销", y.id),
      f("cancel", "取消")
    ] }) : f("revoke-ask", "撤销", y.id) }, y.id)),
    /* @__PURE__ */ s.jsxs(U, { t: "审计记录", d: n.audit, state: n.auditState, children: [
      /* @__PURE__ */ s.jsx(ee, { t: n.auditTag }),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "set-btn",
          "aria-expanded": u,
          onClick: () => h(!u),
          children: u ? "收起日志" : "查看日志"
        }
      ),
      f("refresh", "刷新")
    ] }),
    (n.auditRows || []).length > 0 && /* @__PURE__ */ s.jsx(
      rp,
      {
        ariaLabel: "审计记录表",
        data: n.auditRows,
        getRowId: (y) => y.id,
        filterPlaceholder: "筛选审计动作…",
        pageSize: 5,
        columns: [
          { accessorKey: "at", header: "时间" },
          { accessorKey: "category", header: "类别" },
          { accessorKey: "action", header: "动作" }
        ]
      }
    ),
    u && /* @__PURE__ */ s.jsx(Y1, { rows: n.auditLines || [] }),
    /* @__PURE__ */ s.jsx(U, { t: "诊断包", d: "导出日志与版本信息，自动剔除密钥", children: f("diag", "导出诊断包") }),
    !n.backendD || !n.backendD.loaded ? /* @__PURE__ */ s.jsx(
      U,
      {
        t: "后端能力",
        d: (m = n.backendD) != null && m.error ? "五项状态读取失败：" + n.backendD.error : "正在读取文档生成 / 语音 / 数据留存与删除 / 成本异常 / 故障自愈演练状态…",
        state: (d = n.backendD) != null && d.error ? "error" : "loading",
        children: /* @__PURE__ */ s.jsx(ee, { t: (v = n.backendD) != null && v.error ? "读取失败" : "读取中" })
      }
    ) : n.backendD.items.map((y) => {
      const j = {
        ready: "就绪",
        degraded: "需关注",
        unavailable: "未就绪",
        not_configured: "未配置",
        not_run: "未运行",
        error: "读取失败"
      }, x = y.tier === "ready" ? "ok" : y.tier === "error" ? "error" : "warning", g = y.count === null ? "计数读不到" : y.count + y.countLabel;
      return /* @__PURE__ */ s.jsxs(
        U,
        {
          t: y.label,
          d: g + " · " + y.detail,
          state: x,
          children: [
            /* @__PURE__ */ s.jsx(ee, { t: j[y.tier] || y.tier }),
            y.id === "chaos_drill" && f(
              "chaos-drill",
              n.busy === "chaos-drill" ? "演练中…" : "运行隔离演练",
              "",
              n.busy === "chaos-drill"
            )
          ]
        },
        y.id
      );
    }),
    n.err && /* @__PURE__ */ s.jsx(U, { t: "提示", d: n.err })
  ] });
}
function J1({ snap: e, bridge: t }) {
  const n = e.legacy, [r, o] = p.useState({});
  if (!n) return null;
  const i = "未归属记忆认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ s.jsx(
    hn,
    {
      id: "legacy",
      summary: i,
      snap: e,
      bridge: t,
      defaultOpen: n.items.length > 0 || !!n.error,
      children: /* @__PURE__ */ s.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
          "这些是还没有归属空间的旧记忆。登记后 ",
          n.claimWindowDays,
          " 天内可在此认领； 满 ",
          n.claimWindowDays,
          " 天未认领的，默认不可见（旧视图不再显示），但数据保留、 绝不自动删除。认领到某个空间后，它归该空间所有并恢复可见。"
        ] }),
        n.msg && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: n.msg }),
        n.error ? /* @__PURE__ */ s.jsx(
          Ln,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onLegacy("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ s.jsx(xn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          !n.spaces.length && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "还没有可认领到的空间，先创建一个空间再回来认领。" }),
          n.items.map((l) => {
            var u;
            const a = l.kind + ":" + l.id, c = n.busyId === a;
            return /* @__PURE__ */ s.jsxs(
              "div",
              {
                className: "set-row",
                style: { alignItems: "flex-start", flexWrap: "wrap" },
                children: [
                  /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
                    /* @__PURE__ */ s.jsx("b", { children: l.preview }),
                    /* @__PURE__ */ s.jsx("small", { children: l.meta }),
                    l.body && /* @__PURE__ */ s.jsx("small", { children: l.body })
                  ] }),
                  /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }, children: [
                    /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)", color: "var(--ink2)" }, children: [
                      "认领到",
                      " ",
                      /* @__PURE__ */ s.jsx(
                        te,
                        {
                          className: "set-sel",
                          "aria-label": "认领到的空间",
                          disabled: !n.spaces.length || c,
                          value: r[a] ?? ((u = n.spaces[0]) == null ? void 0 : u.spaceId) ?? "",
                          onValueChange: (h) => o({ ...r, [a]: h }),
                          searchable: !0,
                          children: n.spaces.map((h) => /* @__PURE__ */ s.jsx("option", { value: h.spaceId, children: h.name }, h.spaceId))
                        }
                      )
                    ] }),
                    /* @__PURE__ */ s.jsx(
                      "button",
                      {
                        className: "chip",
                        disabled: c || !n.spaces.length,
                        onClick: () => {
                          var h;
                          return t.onLegacy(
                            "claim",
                            l.kind,
                            l.id,
                            r[a] ?? ((h = n.spaces[0]) == null ? void 0 : h.spaceId) ?? ""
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
          n.total > n.items.length && /* @__PURE__ */ s.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
            "共 ",
            n.total,
            " 条，这里先显示 ",
            n.items.length,
            " 条；认领后清单会自动刷新。"
          ] })
        ] }) : /* @__PURE__ */ s.jsx(Se, { text: "暂无待认领记忆。" }),
        /* @__PURE__ */ s.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onLegacy("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属记忆。" }) })
    }
  );
}
function eP({ snap: e, bridge: t }) {
  const n = e.exportClaim, [r, o] = p.useState({});
  if (!n) return null;
  const i = "未归属目标/员工认领" + (n.live && n.loaded ? " · " + n.total + " 条待认领" : "");
  return /* @__PURE__ */ s.jsx(
    hn,
    {
      id: "export-claim",
      summary: i,
      snap: e,
      bridge: t,
      defaultOpen: n.items.length > 0 || !!n.error,
      children: /* @__PURE__ */ s.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: [
          "这些是还没有显式归属账号的旧目标/员工。登记后 ",
          n.claimWindowDays,
          " 天未认领的 默认不可见（旧视图不再显示），但数据保留、绝不自动删除，仍可在此认领回； 认领给某个账号后归该账号所有。条目所属空间的目标账号须为该空间现成员。"
        ] }),
        n.msg && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: n.msg }),
        n.error ? /* @__PURE__ */ s.jsx(
          Ln,
          {
            text: "读取失败：" + n.error,
            onRetry: () => t.onExportClaim("load", "", "", "")
          }
        ) : n.loading || !n.loaded ? /* @__PURE__ */ s.jsx(xn, { label: "正在从后端读取待认领清单…", rows: 2 }) : n.items.length ? /* @__PURE__ */ s.jsx(s.Fragment, { children: n.items.map((l) => {
          var u;
          const a = l.kind + ":" + l.id, c = n.busyId === a;
          return /* @__PURE__ */ s.jsxs(
            "div",
            {
              className: "set-row",
              style: { alignItems: "flex-start", flexWrap: "wrap" },
              children: [
                /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { flex: "1 1 220px", minWidth: 0 }, children: [
                  /* @__PURE__ */ s.jsx("b", { children: l.preview }),
                  /* @__PURE__ */ s.jsx("small", { children: l.meta })
                ] }),
                /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center" }, children: [
                  /* @__PURE__ */ s.jsxs("label", { style: { fontSize: "var(--fs-13)", color: "var(--ink2)" }, children: [
                    "认领给",
                    " ",
                    /* @__PURE__ */ s.jsx(
                      te,
                      {
                        className: "set-sel",
                        "aria-label": "认领给的账号",
                        disabled: !n.accounts.length || c,
                        value: r[a] ?? ((u = n.accounts[0]) == null ? void 0 : u.principal) ?? "",
                        onValueChange: (h) => o({ ...r, [a]: h }),
                        searchable: !0,
                        children: n.accounts.map((h) => /* @__PURE__ */ s.jsx("option", { value: h.principal, children: h.principal }, h.principal))
                      }
                    )
                  ] }),
                  /* @__PURE__ */ s.jsx(
                    "button",
                    {
                      className: "chip",
                      disabled: c || !n.accounts.length,
                      onClick: () => {
                        var h;
                        return t.onExportClaim(
                          "claim",
                          l.kind,
                          l.id,
                          r[a] ?? ((h = n.accounts[0]) == null ? void 0 : h.principal) ?? ""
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
        }) }) : /* @__PURE__ */ s.jsx(Se, { text: "暂无待认领目标/员工。" }),
        /* @__PURE__ */ s.jsx("p", { style: { marginTop: "var(--sp-2)" }, children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onExportClaim("load", "", "", ""), children: "刷新清单" }) })
      ] }) : /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "原型模式未连接后端，连接后在这里查看和认领未归属目标/员工。" }) })
    }
  );
}
const tP = {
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
  const r = t.p35, [o, i] = p.useState(""), [l, a] = p.useState("");
  if (!r) return null;
  const c = r[e], u = tP[e], h = (m) => c.kind === m && c.text ? /* @__PURE__ */ s.jsx("p", { className: "sub p35-note", role: "status", children: c.text }) : null, f = (m, d = "查看", v = "") => /* @__PURE__ */ s.jsx(
    "button",
    {
      className: "chip",
      disabled: !!c.busy,
      "aria-expanded": c.kind === m && !!c.text,
      onClick: () => n.onP35(e, m, v),
      children: c.busy === m ? "读取中…" : d
    }
  );
  return /* @__PURE__ */ s.jsx(hn, { id: "p35" + e, summary: u.title, snap: t, bridge: n, children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
    u.rows.map(([m, d, v]) => /* @__PURE__ */ s.jsxs(Q.Fragment, { children: [
      /* @__PURE__ */ s.jsx(et, { label: d, sub: v, children: f(m) }),
      h(m)
    ] }, m)),
    e === "a" && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsxs(et, { label: "验证交付清单", sub: "按任务编号查看交付验证项", children: [
        /* @__PURE__ */ s.jsx(
          "input",
          {
            className: "p35-run",
            placeholder: "任务编号",
            "aria-label": "任务编号",
            style: { maxWidth: 150 },
            value: o,
            onChange: (m) => i(m.target.value)
          }
        ),
        f("verification", "查看", o)
      ] }),
      h("verification")
    ] }),
    e === "d" && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsxs(et, { label: "全局搜索", sub: "员工/会话/文件/记忆四源真搜索，单源失败明示（历史/收藏/快捷键为本机，未做）", children: [
        /* @__PURE__ */ s.jsx(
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
      h("search"),
      /* @__PURE__ */ s.jsx(et, { label: "主机健康", sub: "CPU/内存/磁盘/网关真测量（测量不可用显示 —，不伪造数值）", children: f("health") }),
      h("health"),
      /* @__PURE__ */ s.jsx(et, { label: "桌面版下载", sub: "无后端契约，纯外链（网页端入口；桌面壳/手机端隐藏未做）", children: r.desktop && /* @__PURE__ */ s.jsx("a", { className: "chip", href: r.desktop.url, target: "_blank", rel: "noreferrer", children: r.desktop.label }) }),
      /* @__PURE__ */ s.jsx(et, { label: "设置聚合", sub: "通知/日期格式/字体/快捷键为本机偏好，无后端同步；版本真查看", children: f("e6") }),
      h("e6")
    ] })
  ] }) });
}
function mg({ group: e, snap: t, bridge: n }) {
  const r = t.ops35, [o, i] = p.useState((r == null ? void 0 : r.forms) ?? {}), [l, a] = p.useState({}), [c, u] = p.useState(null), h = p.useRef((r == null ? void 0 : r.forms) ?? {});
  if (p.useEffect(() => {
    if (!r) return;
    const k = h.current;
    h.current = r.forms, i((S) => {
      let M = S;
      for (const R of Object.keys(r.forms))
        k[R] !== r.forms[R] && S[R] !== r.forms[R] && (M = { ...M, [R]: r.forms[R] });
      return M;
    });
  }, [r]), !r) return null;
  const f = !!r.busy, m = (k, S, M) => {
    const R = n.onP35Ops({ act: k, kind: S, idx: M, forms: o, secrets: l, file: c }), D = () => {
      a({}), u(null);
    };
    R && typeof R.finally == "function" ? R.finally(D) : D();
  }, d = (k, S, M, R) => /* @__PURE__ */ s.jsx(
    "button",
    {
      className: "chip",
      disabled: f,
      onClick: () => m(S, M, R),
      children: k
    }
  ), v = (k, S, M = 220) => /* @__PURE__ */ s.jsx(
    "input",
    {
      "data-p35e": k,
      "aria-label": S,
      placeholder: S,
      value: o[k] ?? "",
      style: { maxWidth: M },
      onChange: (R) => i({ ...o, [k]: R.target.value })
    }
  ), y = (k, S, M = 200) => /* @__PURE__ */ s.jsx(
    "input",
    {
      type: "password",
      "data-p35f-secret": k,
      "aria-label": S,
      placeholder: S,
      autoComplete: "off",
      style: { maxWidth: M },
      value: l[k] ?? "",
      onChange: (R) => a({ ...l, [k]: R.target.value })
    }
  ), j = (k) => /* @__PURE__ */ s.jsx("span", { style: {
    display: "flex",
    gap: "var(--spx-6)",
    flexWrap: "wrap",
    justifyContent: "flex-end"
  }, children: k }), x = (k, S, M, R = !1) => /* @__PURE__ */ s.jsx(et, { label: k, sub: S, children: d("刷新列表", R ? "fload" : "load", M) }), g = (k, S, M) => /* @__PURE__ */ s.jsx(et, { label: k, sub: S, children: j(M) }), w = (k, S) => {
    const M = r.lists[k];
    return M ? M.length ? M.map((R, D) => /* @__PURE__ */ s.jsxs("div", { className: "set-row", children: [
      /* @__PURE__ */ s.jsx("div", { className: "tx", children: /* @__PURE__ */ s.jsx("b", { children: R.label }) }),
      j(S(R, D))
    ] }, k + D)) : /* @__PURE__ */ s.jsx(Se, { text: "（暂无）" }) : null;
  }, b = r.text ? /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, role: "status", children: r.text }) : null, C = r.live ? null : /* @__PURE__ */ s.jsx("p", { className: "sub", children: "原型模式未连接后端：下面的操作按钮点了只会明示未连接， 不会假装成功；连接后端后全部走真接口，危险动作二次/双确认， 凭据输入不留存。" });
  if (e === "e")
    return /* @__PURE__ */ s.jsx(
      hn,
      {
        id: "p35e",
        snap: t,
        bridge: n,
        summary: "可操作 · 提醒/例行/通知/反馈/备份/治理/技能/搜索/共享话题/保险库/连接",
        children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
          C,
          x("提醒", "一句话新建（按后端时区解析），列表可删除", "reminders"),
          g("新建提醒", "例如：明天下午3点提醒我开会", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            v("reminderText", "明天下午3点提醒我开会"),
            d("新建提醒", "do", "reminder-create")
          ] })),
          w("reminders", (k, S) => d("删除", "act", "reminders-delete", S)),
          x("例行程序", "启停/手动跑/跳过下次/删除；新建/改名/运行记录在下一卡", "routines"),
          g("全部例行", r.routinesPausedAll ? "当前全部暂停中" : "暂停后例行不自动执行", /* @__PURE__ */ s.jsx(s.Fragment, { children: d(r.routinesPausedAll ? "恢复全部" : "暂停全部", "do", "routines-pause-all") })),
          w("routines", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            d(k.enabled ? "停用" : "启用", "act", "routines-toggle", S),
            d("手动跑", "act", "routines-run", S),
            d("跳过下次", "act", "routines-skip", S),
            d("删除", "act", "routines-delete", S)
          ] })),
          x("通知", "确认/全部确认/删除", "notices"),
          g(
            "全部通知",
            "一键确认全部未确认通知",
            d("全部确认", "do", "notices-ack-all")
          ),
          w("notices", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            !k.acked && d("确认", "act", "notices-ack", S),
            d("删除", "act", "notices-delete", S)
          ] })),
          x("收件箱", "消息列表标已读", "inbox"),
          w("inbox", (k, S) => d("标已读", "act", "inbox-read", S)),
          x("反馈与支持", "提交反馈生成后端工单，工单可关闭", "tickets"),
          g("提交反馈", "主题必填，内容可空", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            v("fbSubject", "反馈主题", 160),
            v("fbBody", "反馈内容", 200),
            d("提交反馈", "do", "feedback")
          ] })),
          w("tickets", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            d("看详情", "act", "tickets-detail", S),
            k.status !== "closed" && d("关闭", "act", "tickets-close", S)
          ] })),
          g("备份与恢复", "立即备份；恢复最近备份双确认（回退后端数据）", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            d("查看状态", "load", "backup"),
            d("立即备份", "do", "backup-run"),
            d("恢复最近备份", "do", "backup-restore")
          ] })),
          g(
            "时区同步到后端",
            "把本机时区选择（" + r.tzLabel + "）写入后端，提醒/例行按它走",
            d("同步时区", "do", "timezone-sync")
          ),
          g(
            "每日摘要 / 成本路由",
            "账号级开关（只影响自己）：点按即按后端当前状态取反并回读确认",
            /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
              d("每日摘要开关", "do", "digest-toggle"),
              d("成本路由开关", "do", "cost-routing-toggle")
            ] })
          ),
          g(
            "权限试算",
            "只读判定能不能做（不建审批单）",
            /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
              v("permAgent", "员工编号", 110),
              v("permCategory", "类别如filesystem", 135),
              v("permAction", "动作如read", 95),
              d("试算权限", "do", "perm-evaluate")
            ] })
          ),
          g(
            "成员邮箱检查",
            "拼写与允许域名（只建议、不阻断）",
            /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
              v("memberEmail", "成员邮箱", 160),
              v("memberDomains", "允许域名逗号分隔可空", 160),
              d("检查邮箱", "do", "member-email-check")
            ] })
          ),
          g(
            "按任务用量",
            "当前空间任务用量全量（前50，未定价费用标未知）",
            /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
              v("usageDays", "天数可空如30", 110),
              d("看任务用量", "do", "usage-by-task")
            ] })
          ),
          w("usageTasks", () => null),
          g(
            "吉祥物状态快照",
            "一次性读后端真实状态（只看得见自己账号下的员工）",
            d("看状态快照", "do", "avatar-snapshot")
          ),
          w("avatarStates", () => null),
          g("治理", "全局暂停/恢复；紧急停止双确认，解除需确认", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            d("查看状态", "load", "governance"),
            d("全局暂停", "do", "gov-pause"),
            d("恢复执行", "do", "gov-resume"),
            d("紧急停止", "do", "gov-estop"),
            d("解除急停", "do", "gov-estop-clear")
          ] })),
          x("能力中心（技能）", "启停真开关；高危/风险未知启用须确认并复述风险档位", "skills"),
          w("skills", (k, S) => d(k.enabled ? "停用" : "启用", "act", "skills-toggle", S)),
          g("记忆 / 知识 / 文件搜索", "三源真搜索，单源失败明示；记忆与知识结果可删除", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            v("searchQ", "搜索词", 160),
            d("三源搜索", "do", "search")
          ] })),
          w("memory", (k, S) => d("遗忘", "act", "memory-delete", S)),
          w("knowledge", (k, S) => d("删除", "act", "knowledge-delete", S)),
          w("files", () => null),
          x("共享话题", "新建（参与员工逗号分隔）/以参与者身份发言", "shared"),
          g("新建话题", "标题可空，参与员工必填", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            v("sharedTitle", "话题标题", 140),
            v("sharedBots", "参与员工，逗号分隔", 180),
            d("新建话题", "do", "shared-create")
          ] })),
          g("发言", "填发言员工（须为参与者）与内容，再点话题行的发言", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            v("sharedBot", "发言员工", 120),
            v("sharedText", "发言内容", 200)
          ] })),
          w("shared", (k, S) => d("发言", "act", "shared-send", S)),
          g("后端保险库", "锁定需确认；解锁/条目增删/生成密码在下一卡，完整凭据不在此显示", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            d("查看状态", "load", "vault"),
            d("锁定保险库", "do", "vault-lock")
          ] })),
          x("连接中心", "已连接服务可撤销授权（二次确认）；OAuth/token 连接表单在下一卡", "connections"),
          w("connections", (k, S) => k.connected ? d("撤销连接", "act", "connections-revoke", S) : null),
          /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "剩余项已在下一卡「可操作二」逐项真接（例行新建/白名单/自改批准/ 我的数据删除与下载/保险库条目/连接表单）；E6 本机偏好无后端契约， 仅本机。" }),
          b
        ] })
      }
    );
  const E = [.../* @__PURE__ */ new Set([...r.searchFavs, ...r.searchHistory])];
  return /* @__PURE__ */ s.jsx(
    hn,
    {
      id: "p35f",
      snap: t,
      bridge: n,
      summary: "可操作二 · 例行新建/验证打勾/交接/技能绑定导入/白名单/ops锁预算/自改批准/我的数据/保险库条目/连接表单/全局搜索",
      children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
        C,
        g("新建例行", "名字+时间（自然语言）+要做的事；列表行可改名/看运行记录（先在上一卡刷新例行列表）", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("routineName", "例行名字", 140),
          v("routineWhen", "每天早上8点", 140),
          v("routineAction", "要做的事", 200),
          d("新建例行", "fdo", "routine-create")
        ] })),
        g(
          "例行改名/记录",
          "填新名字后点例行行的改名（例行行在上一卡，此处按刷新顺序操作前 8 条）",
          v("routineNewName", "新名字", 140)
        ),
        w("routines", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("改名", "fact", "routines-rename", S),
          d("运行记录", "fact", "routines-runs", S)
        ] })),
        g("验证清单逐条打勾", "填任务编号读取清单，待确认条目可打勾（写审计，失败证据不可覆盖）", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("verRunId", "任务编号", 180),
          d("读取清单", "fdo", "verification-load")
        ] })),
        w("verItems", (k, S) => k.status === "pending" ? d("打勾", "fact", "verItems-check", S) : null),
        g(
          "共享话题交接",
          "填交接给谁，再点话题行交接（先在上一卡刷新话题列表）",
          v("sharedHandoffTo", "交接给员工", 140)
        ),
        w("shared", (k, S) => d("交接", "fact", "shared-handoff", S)),
        g("技能绑定/解绑/导入", "填员工名后点技能行绑定/解绑（先在上一卡刷新技能）；导入 .zip/.md/.json 默认未启用", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("skillEmp", "员工名", 130),
          d("查绑定", "fload", "bindings"),
          v("skillBindId", "技能编号", 130),
          d("查技能绑定", "fdo", "skill-bindings"),
          /* @__PURE__ */ s.jsx(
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
        w("skills", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("绑定", "fact", "skills-bind", S),
          d("解绑", "fact", "skills-unbind", S)
        ] })),
        w("bindings", () => null),
        g("主机命令白名单", "新增/删除/回滚均确认+审计（owner 门）；子命令逗号分隔可空", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("刷新列表", "fload", "allowlist"),
          v("allowId", "条目id如git-status", 150),
          v("allowProgram", "程序如git", 110),
          v("allowSubs", "子命令如status,pull", 150),
          v("allowDesc", "说明", 120),
          d("新增条目", "fdo", "allowlist-add"),
          v("allowVersion", "旧版本名", 150),
          d("回滚", "fdo", "allowlist-rollback")
        ] })),
        w("allowlist", (k, S) => d("删除", "fact", "allowlist-delete", S)),
        g("操作台锁", r.lockText || "先刷新ops读锁状态；未设密码不能锁定", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("刷新ops", "fload", "ops"),
          d("锁定操作台", "fdo", "ops-lock"),
          y("opsUnlockPw", "解锁密码", 150),
          d("解锁", "fdo", "ops-unlock")
        ] })),
        g("设锁密码", "改/解除先填当前密码", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          y("opsCurrentPw", "当前锁密码", 150),
          y("opsNewPw", "新锁密码（至少6位）", 150),
          y("opsNewPw2", "再输一次新密码", 150),
          d("设锁/改密码", "fdo", "ops-set-password"),
          d("解除锁密码", "fdo", "ops-clear-password")
        ] })),
        g("预算/控制", "成本真读；预算超限派活被挡", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("budgetEmp", "员工名/ID", 130),
          v("budgetCost", "费用上限", 110),
          d("设置预算", "fdo", "ops-budget"),
          v("opsControlAction", "pause/resume", 120),
          d("执行控制", "fdo", "ops-control")
        ] })),
        g("余额告警设置", "到上限比例时告警，只告警不自动充值", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("balanceProvider", "余额告警供应商", 130),
          v("balanceCap", "花费上限", 100),
          v("balanceRatio", "告警比例%（0-100）", 130),
          d("设置余额告警", "fdo", "ops-balance")
        ] })),
        g("治理认领/工具名单", "认领真读；工具授予/撤销确认后真触发", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("查认领", "fload", "claims"),
          v("govBot", "员工标识", 130),
          v("govTool", "工具名", 130),
          d("查工具名单", "fdo", "gov-tool-list"),
          d("授予工具", "fdo", "gov-tool-grant"),
          d("撤销工具", "fdo", "gov-tool-revoke")
        ] })),
        w("claims", () => null),
        g(
          "自改批准链",
          "详情/副本测试/合入（双确认）/回滚（双确认）；一次性令牌只在内存链式使用不显示",
          d("刷新提案", "fload", "selfmod")
        ),
        w("selfmod", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("详情", "fact", "selfmod-detail", S),
          d("确认副本测试", "fact", "selfmod-test", S),
          d("确认合入", "fact", "selfmod-promote", S),
          d("回滚", "fact", "selfmod-rollback", S)
        ] })),
        r.diffText ? /* @__PURE__ */ s.jsx(
          nP,
          {
            title: r.diffTitle || "自改提案 diff",
            text: r.diffText
          }
        ) : null,
        g("我的数据导出/下载", "ZIP/JSON/会话/账本CSV/记忆均为后端真数据下载", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("下载ZIP", "fdo", "mydata-export-zip"),
          d("下载JSON", "fdo", "mydata-export-json"),
          d("导出会话", "fdo", "chat-export"),
          d("账本CSV", "fdo", "ledger-export"),
          d("导出记忆", "fdo", "memory-export"),
          d("记忆分层", "fload", "memoryInfo"),
          d("记忆决定", "fload", "memoryDecisions")
        ] })),
        g("删除我的数据（两段）", "先预览（不删除），再打字+双确认才真删；建议先导出备份", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("删除预览", "fdo", "mydata-delete-preview"),
          v("mydataDeleteType", "打字：删除我的数据", 170),
          d("删除我的数据", "fdo", "mydata-delete")
        ] })),
        g("备份迁移包", "口令只发后端不留存，导出文件下载到本机", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          y("bundlePass", "迁移包口令"),
          d("导出迁移包", "fdo", "backup-bundle")
        ] })),
        g("后端保险库条目", "解锁确认；新增登录条目密码只发后端、归属空间右侧选择（不选=所有空间都能用）；生成密码一次显示可清除；强度只评分不保存", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx(Qd, { snap: r.vaultPick }),
          d("解锁保险库", "fdo", "vault-unlock"),
          d("刷新条目", "fload", "vaultEntries"),
          v("vaultLabel", "条目名称", 130),
          v("vaultUser", "用户名", 130),
          y("vaultEntryPw", "条目密码"),
          d("新增条目", "fdo", "vault-entry-add"),
          d("生成强密码", "fdo", "vault-generate"),
          y("vaultStrengthPw", "测强度的密码"),
          d("测强度", "fdo", "vault-strength"),
          d("掩码导出", "fdo", "vault-export-masked")
        ] })),
        r.secretShown ? g(
          "刚生成的密码（一次显示）",
          "用完立即清除；不存本机、不进日志",
          /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx("code", { children: r.secretShown }),
            d("清除显示", "secret-clear", "")
          ] })
        ) : null,
        w("vaultEntries", (k, S) => d("删除", "fact", "vaultEntries-delete", S)),
        g(
          "连接表单",
          "可见员工逗号分隔（点连接行设置）；OAuth 新窗口授权；token/应用密码只发后端保存",
          v("connVisibleBots", "可见员工，逗号分隔", 180)
        ),
        w("connections", (k, S) => /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          d("详情", "fact", "connections-detail", S),
          d("设可见员工", "fact", "connections-visible", S),
          d("OAuth连接", "fact", "connections-oauth", S)
        ] })),
        g("连接 Notion", "凭据只写不回显，只发后端校验保存进保险库；归属空间在此选择（不选=所有空间都能用），Slack / WordPress 同此归属", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx(Qd, { snap: r.connPick }),
          y("notionToken", "Notion 令牌（只写不回显）"),
          d("连Notion", "fdo", "conn-notion")
        ] })),
        g("连接 Slack", "令牌与签名密钥只写不回显", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          y("slackToken", "Slack 机器人令牌"),
          y("slackSecret", "Slack 签名密钥"),
          d("连 Slack", "fdo", "conn-slack")
        ] })),
        g("连接 WordPress", "应用密码只写不回显", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("wpSite", "WordPress 站点地址"),
          v("wpUser", "WordPress 用户名"),
          y("wpAppPw", "WordPress 应用密码"),
          d("连 WordPress", "fdo", "conn-wordpress")
        ] })),
        g(
          "工单状态",
          "填状态（open/in_progress/closed）后点工单行设置（先在上一卡刷新工单）",
          v("ticketStatus", "in_progress", 130)
        ),
        w("tickets", (k, S) => d("设状态", "fact", "tickets-status", S)),
        g(
          "运行概况真读",
          "活动/告警规则/待批策略/生产预检/系统指标，单项失败明示",
          d("读取概况", "fload", "overview")
        ),
        g("全局搜索（历史/收藏本机）", "员工/会话/文件/记忆四源真搜索；历史与收藏只存本浏览器", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          v("globalQ", "全局搜索词", 160),
          /* @__PURE__ */ s.jsx("button", { className: "chip", disabled: f, onClick: () => {
            const k = (o.globalQ ?? "").trim();
            k && i({ ...o, globalQ: k }), m("fdo", "global-search");
          }, children: "执行搜索" })
        ] })),
        E.length ? /* @__PURE__ */ s.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ s.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ s.jsx("b", { children: "搜索历史/收藏（本机）" }),
            /* @__PURE__ */ s.jsx("small", { children: E.map((k) => k + (r.searchFavs.includes(k) ? " ★" : "")).join("、") })
          ] }),
          j(E.slice(0, 6).map((k) => /* @__PURE__ */ s.jsxs(Q.Fragment, { children: [
            /* @__PURE__ */ s.jsxs("button", { className: "chip", disabled: f, onClick: () => {
              i({ ...o, globalQ: k }), n.onP35Ops({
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
        /* @__PURE__ */ s.jsxs("div", { className: "set-row", children: [
          /* @__PURE__ */ s.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ s.jsx("b", { children: "主机健康（常驻轮询）" }),
            /* @__PURE__ */ s.jsx("small", { className: "p35f-health", children: r.healthText })
          ] }),
          d("立即刷新", "health", "")
        ] }),
        /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: "仍未在此做（明示不造假）：E6 本机偏好与桌面下载外链（无后端契约，仅本机/ 外链）；时区改选已自动同步后端（失败会明示）。保险库卡/ 联系人表单与条目编辑在保险库页、例行分享/导入在工作页 定时任务、订阅 OAuth 授权后自动回本页完成。" }),
        b
      ] })
    }
  );
}
function nP({ title: e, text: t }) {
  const [n, r] = p.useState(null), [o, i] = p.useState(!1);
  p.useEffect(() => {
    let a = !1;
    return r(null), i(!1), RS().then((c) => {
      a || r(c.parseDiff(t));
    }).catch(() => {
      a || i(!0);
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
  return /* @__PURE__ */ s.jsx("div", { className: "set-row", "data-diff-view": "selfmod", children: /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { width: "100%" }, children: [
    /* @__PURE__ */ s.jsx("b", { children: e }),
    o ? /* @__PURE__ */ s.jsx("pre", { style: { overflowX: "auto" }, children: t }) : n ? n.length ? n.map((a, c) => /* @__PURE__ */ s.jsxs("div", { style: { marginTop: "var(--sp-2)" }, children: [
      /* @__PURE__ */ s.jsxs("small", { children: [
        a.newName || a.oldName,
        " · +" + a.added + " / -" + a.removed
      ] }),
      /* @__PURE__ */ s.jsx("pre", { style: { overflowX: "auto", margin: 0 }, children: a.hunks.map((u, h) => /* @__PURE__ */ s.jsxs("span", { children: [
        /* @__PURE__ */ s.jsx("span", { style: { display: "block", opacity: 0.65 }, children: u.header }),
        u.lines.map((f, m) => /* @__PURE__ */ s.jsx("span", { style: l(f.kind), children: (f.kind === "add" ? "+" : f.kind === "del" ? "-" : " ") + f.text }, m))
      ] }, h)) })
    ] }, c)) : /* @__PURE__ */ s.jsx("small", { children: "后端未返回 diff 内容。" }) : /* @__PURE__ */ s.jsx("small", { role: "status", children: "diff 解析中…" })
  ] }) });
}
function rP({ code: e }) {
  const [t, n] = p.useState(""), [r, o] = p.useState(!1);
  return p.useEffect(() => {
    let i = !1;
    return n(""), o(!1), RS().then((l) => {
      i || n(l.pairingQrDataUri(e));
    }).catch(() => {
      i || o(!0);
    }), () => {
      i = !0;
    };
  }, [e]), r ? /* @__PURE__ */ s.jsx("small", { role: "status", children: "二维码未加载，手动输入配对码即可。" }) : t ? /* @__PURE__ */ s.jsxs("span", { style: {
    display: "inline-flex",
    flexDirection: "column",
    alignItems: "center",
    gap: "var(--sp-1)"
  }, children: [
    /* @__PURE__ */ s.jsx(
      "img",
      {
        src: t,
        width: 132,
        height: 132,
        alt: "配对码二维码 " + e
      }
    ),
    /* @__PURE__ */ s.jsx("small", { children: "手机扫码读出配对码，或手动输入" })
  ] }) : /* @__PURE__ */ s.jsx("small", { role: "status", children: "二维码生成中…" });
}
function oP({ snap: e, bridge: t }) {
  const n = e.pair;
  if (!n) return null;
  const r = !!n.busy;
  return /* @__PURE__ */ s.jsx(hn, { id: "pair", summary: "手机与设备配对", snap: e, bridge: t, children: /* @__PURE__ */ s.jsx("div", { className: "card", children: n.live ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    n.code ? /* @__PURE__ */ s.jsxs("div", { className: "set-row", style: { flexWrap: "wrap", gap: "var(--sp-3)" }, children: [
      /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { minWidth: 180 }, children: [
        /* @__PURE__ */ s.jsx("b", { style: { fontSize: "var(--fs-26)", letterSpacing: "var(--spx-6)", fontVariantNumeric: "tabular-nums" }, children: n.code }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          "一次性配对码，约 ",
          n.codeMins,
          " 分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。"
        ] })
      ] }),
      /* @__PURE__ */ s.jsx(rP, { code: n.code }),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          disabled: r,
          onClick: () => t.onPair("gen", "", ""),
          children: "重新生成"
        }
      )
    ] }) : /* @__PURE__ */ s.jsx(et, { label: "生成配对码", sub: "8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。", children: /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "chip",
        disabled: r,
        onClick: () => t.onPair("gen", "", ""),
        children: n.busy === "gen" ? "生成中…" : "生成配对码"
      }
    ) }),
    /* @__PURE__ */ s.jsx(et, { label: "输入配对码", sub: "输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。", children: /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          disabled: r,
          onClick: () => t.onPair("claim", "", ""),
          children: n.busy === "claim" ? "配对中…" : "配对"
        }
      )
    ] }) }),
    n.claimResult && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.claimResult }),
    n.claimError && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.claimError }),
    n.devices === null ? n.busy === "load" ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取已配对设备…", rows: 2 }) : /* @__PURE__ */ s.jsx(Se, { text: "已配对设备尚未读取。" }) : n.devices.length ? n.devices.map((o) => /* @__PURE__ */ s.jsxs(Q.Fragment, { children: [
      /* @__PURE__ */ s.jsxs("div", { className: "set-row", children: [
        /* @__PURE__ */ s.jsxs("div", { className: "tx", children: [
          /* @__PURE__ */ s.jsx("b", { children: o.name }),
          o.revoked && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            " ",
            /* @__PURE__ */ s.jsx("span", { className: "vault-badge", children: "已撤销" })
          ] }),
          /* @__PURE__ */ s.jsx("small", { children: o.meta })
        ] }),
        o.revoked ? null : o.canRevoke ? /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "chip",
            disabled: r,
            style: { background: "var(--danger-bright)", color: "var(--on-accent)", borderColor: "var(--danger-bright)" },
            onClick: () => t.onPair("revoke", o.id, ""),
            children: n.busy === "revoke:" + o.id ? "撤销中…" : "撤销"
          }
        ) : /* @__PURE__ */ s.jsx("span", { className: "sub", children: "仅 Hughes 可撤销" })
      ] }),
      o.binds.map((i) => /* @__PURE__ */ s.jsx(
        et,
        {
          label: "已绑定员工：" + i.label,
          sub: i.space + " · 设备真实断连/恢复只通知绑定员工",
          children: /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              disabled: r,
              onClick: () => t.onPair("unbind", o.id, i.agentId),
              children: n.busy === "unbind:" + o.id + ":" + i.agentId ? "解绑中…" : "解绑"
            }
          )
        },
        i.agentId
      )),
      !o.revoked && /* @__PURE__ */ s.jsxs("div", { className: "set-row", style: { flexWrap: "wrap" }, children: [
        /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { minWidth: 150 }, children: [
          /* @__PURE__ */ s.jsx("b", { children: "绑定员工到这台设备" }),
          /* @__PURE__ */ s.jsx("small", { children: o.candNote })
        ] }),
        /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center", flexWrap: "wrap" }, children: [
          /* @__PURE__ */ s.jsxs(
            te,
            {
              className: "set-sel",
              style: { maxWidth: 210 },
              "aria-label": "选择要绑定的员工",
              disabled: r || !o.candidates.length,
              value: o.bindSel,
              onValueChange: (i) => t.onPair("bind-sel", o.id, i),
              searchable: !0,
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "", children: "选择员工" }),
                o.candidates.map((i) => /* @__PURE__ */ s.jsx("option", { value: i.id, children: i.label }, i.id))
              ]
            }
          ),
          /* @__PURE__ */ s.jsx(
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
      o.bindMsg && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: o.bindMsg }),
      o.bindError && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: o.bindError })
    ] }, o.id)) : /* @__PURE__ */ s.jsx(Se, { text: "暂无已配对设备。手机配对后会出现在这里，可随时撤销。" }),
    n.error && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-2)" }, children: n.error }),
    /* @__PURE__ */ s.jsx(et, { label: "跨设备同步核对", sub: n.syncText, children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onPair("sync", "", ""), children: "核对同步" }) }),
    /* @__PURE__ */ s.jsx(et, { label: "刷新设备列表", sub: "撤销后该设备令牌立即失效，手机会被挡回配对页。", children: /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "chip",
        disabled: r,
        onClick: () => t.onPair("load", "", ""),
        children: "刷新"
      }
    ) })
  ] }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("p", { className: "sub", children: "原型模式未连接后端，连接后在这里生成配对码、输入配对码配对、 管理已配对设备，不显示假数据。" }),
    /* @__PURE__ */ s.jsx(et, { label: "输入配对码", sub: "原型模式未连接，输入与配对按钮已禁用；连接后端后在手机或桌面输入电脑上生成的配对码。", children: /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
      /* @__PURE__ */ s.jsx(
        "input",
        {
          className: "set-sel",
          style: { maxWidth: 150 },
          "aria-label": "配对码（原型模式未连接）",
          placeholder: "8 位配对码",
          disabled: !0
        }
      ),
      /* @__PURE__ */ s.jsx("button", { className: "chip", disabled: !0, children: "配对" })
    ] }) }),
    /* @__PURE__ */ s.jsxs("div", { className: "set-row", style: { flexWrap: "wrap" }, children: [
      /* @__PURE__ */ s.jsxs("div", { className: "tx", style: { minWidth: 150 }, children: [
        /* @__PURE__ */ s.jsx("b", { children: "绑定员工到设备" }),
        /* @__PURE__ */ s.jsx("small", { children: "原型模式未连接，绑定选择与按钮已禁用；连接后端后在这里把已配对设备绑定到员工，设备断连/恢复只通知绑定员工。" })
      ] }),
      /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: "var(--sp-2)", alignItems: "center" }, children: [
        /* @__PURE__ */ s.jsx(
          te,
          {
            className: "set-sel",
            style: { maxWidth: 170 },
            "aria-label": "选择要绑定的员工（原型模式未连接）",
            disabled: !0,
            children: /* @__PURE__ */ s.jsx("option", { children: "选择员工" })
          }
        ),
        /* @__PURE__ */ s.jsx("button", { className: "chip", disabled: !0, children: "绑定" })
      ] })
    ] })
  ] }) }) });
}
function sP({ snap: e, bridge: t }) {
  const n = e.pwa;
  return n ? /* @__PURE__ */ s.jsx(hn, { id: "pwa", summary: "安装与离线", snap: e, bridge: t, children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ s.jsx(et, { label: "安装 JARVIS 到这台设备", sub: n.installText, children: n.installed ? /* @__PURE__ */ s.jsx(ee, { t: "已安装" }) : /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "chip",
        disabled: !n.installable,
        onClick: () => t.onPwa("install"),
        children: "安装"
      }
    ) }),
    /* @__PURE__ */ s.jsx(et, { label: "网络与后端健康", sub: n.netText, children: /* @__PURE__ */ s.jsxs("span", { style: { display: "flex", gap: 8, alignItems: "center" }, children: [
      n.updateReady && /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          onClick: () => t.onPwa("reload"),
          children: "刷新使用新版本"
        }
      ),
      /* @__PURE__ */ s.jsx(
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
function iP({ snap: e, bridge: t }) {
  const n = e.prefs, r = (o, i) => /* @__PURE__ */ s.jsx(
    xS,
    {
      className: "set-btn",
      checked: i,
      onCheckedChange: () => t.onTogglePref(o),
      children: i ? "已开启" : "已关闭"
    }
  );
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx("div", { className: "k", children: "外观" }),
      /* @__PURE__ */ s.jsx(U, { t: "主题", d: "浅色为默认形态，深色为可选外观", children: /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel",
          "aria-label": "主题",
          value: n.theme || "light",
          onValueChange: (o) => t.onPref("jarvis-theme", o),
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "light", children: "浅色" }),
            /* @__PURE__ */ s.jsx("option", { value: "dark", children: "深色" })
          ]
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "语言", d: "界面语言", children: /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel",
          "aria-label": "语言",
          value: n.lang || "zh-CN",
          onValueChange: (o) => t.onPref("jarvis-lang", o),
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "zh-CN", children: "简体中文" }),
            /* @__PURE__ */ s.jsx("option", { value: "en", children: "English" })
          ]
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "日期格式", d: "通知、生日等日期按此显示", children: /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel",
          "aria-label": "日期格式",
          value: n.datefmt,
          onValueChange: (o) => t.onPref("jarvis-datefmt", o),
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "iso", children: "2026-12-19（年-月-日）" }),
            /* @__PURE__ */ s.jsx("option", { value: "cn", children: "2026年12月19日" }),
            /* @__PURE__ */ s.jsx("option", { value: "us", children: "12/19/2026（月/日/年）" })
          ]
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "时区", d: "排期与提醒使用的时区", children: /* @__PURE__ */ s.jsx(
        te,
        {
          className: "set-sel",
          "aria-label": "时区",
          value: n.tz,
          onValueChange: (o) => t.onPref("jarvis-tz", o),
          children: ["America/Tijuana", "Asia/Shanghai", "Asia/Hong_Kong", "UTC"].map((o) => /* @__PURE__ */ s.jsx("option", { children: o }, o))
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "界面动画", d: "减少界面动画", children: r("jarvis-reduce-motion", n.motion) }),
      /* @__PURE__ */ s.jsx(U, { t: "开机动画", d: "冷启动时播放，热重开不重复；简化为静态短显", children: /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel",
          "aria-label": "开机动画",
          value: n.bootMode || "on",
          onValueChange: (o) => t.onPref("jarvis-boot-mode", o),
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "on", children: "开启" }),
            /* @__PURE__ */ s.jsx("option", { value: "simple", children: "简化" }),
            /* @__PURE__ */ s.jsx("option", { value: "off", children: "关闭" })
          ]
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "吉祥物全动态", d: n.perfTier === "static" ? "减少动画已生效（系统或手动），全动态不覆盖" : n.perfFull ? "已强制全动态，低配也不降帧率/阴影" : n.perfTier === "low" ? "自动分级：当前低配，只降帧率/阴影，不改形象与状态" : "自动分级：当前全动态；开启可强制全动态", children: r("jarvis-perf-full", n.perfFull) })
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx("div", { className: "k", children: "通知与输入" }),
      /* @__PURE__ */ s.jsxs(U, { t: "通知提醒", d: "做完了 / 卡住了 / 要你拍板 / 预算提醒", children: [
        /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onSimple("search"), children: "搜索" }),
        /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onSimple("notify"), children: "前往通知中心 →" })
      ] }),
      /* @__PURE__ */ s.jsx("div", { "data-jc-card": "push" }),
      /* @__PURE__ */ s.jsx(U, { t: "回车发送", d: "输入框按回车发送消息", children: r("jarvis-enter-send", n.enterSend) }),
      /* @__PURE__ */ s.jsx(U, { t: "快捷键", d: "Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗" })
    ] }),
    /* @__PURE__ */ s.jsx(hn, { id: "point", summary: "指点聊天", snap: e, bridge: t, children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx(U, { t: "键盘快捷键唤起", d: "指向屏幕内容时，无需动手即可与 Bot 对话", children: r("jarvis-point-chat", n.pointChat) }),
      /* @__PURE__ */ s.jsx(U, { t: "快捷键组合", d: "唤起后点击任意内容带入聊天框", children: /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel",
          "aria-label": "指点聊天快捷键",
          value: n.pointCombo,
          onValueChange: (o) => t.onPref("jarvis-point-combo", o),
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "alt-space", children: "Alt + Space" }),
            /* @__PURE__ */ s.jsx("option", { value: "ctrl-space", children: "Ctrl + Space" }),
            /* @__PURE__ */ s.jsx("option", { value: "alt-j", children: "Alt + J" })
          ]
        }
      ) }),
      /* @__PURE__ */ s.jsx(U, { t: "打开指点聊天时发起语音聊天", d: "唤起并点选内容后自动开始语音输入", children: r("jarvis-point-voice", n.pointVoice) }),
      /* @__PURE__ */ s.jsx(U, { t: "试一试", d: "立即打开指点聊天", children: /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onSimple("point-open"), children: "打开" }) })
    ] }) }),
    /* @__PURE__ */ s.jsx(hn, { id: "system", summary: "系统", snap: e, bridge: t, children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx(Z1, { snap: e, bridge: t }),
      /* @__PURE__ */ s.jsx(U, { t: "版本更新", d: "检查新版本，只检查不自动安装", children: e.live ? /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onOps("check", ""), children: "检查更新" }) : /* @__PURE__ */ s.jsx(ee, { t: "未连接" }) }),
      /* @__PURE__ */ s.jsx("div", { "data-jc-card": "plugin" }),
      /* @__PURE__ */ s.jsx("div", { "data-jc-card": "file" })
    ] }) }),
    /* @__PURE__ */ s.jsx(fl, { group: "a", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(fl, { group: "b", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(fl, { group: "c", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(fl, { group: "d", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(mg, { group: "e", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(mg, { group: "f", snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(J1, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(eP, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(oP, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(sP, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(hn, { id: "data", summary: "数据与隐私", snap: e, bridge: t, children: /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx(U, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
      /* @__PURE__ */ s.jsx(U, { t: "清除本机演示数据", d: "清掉本机员工名单与偏好，后端数据不受影响", children: /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onSimple("clear-local"), children: "清除" }) })
    ] }) })
  ] });
}
function lP({ snap: e, bridge: t }) {
  return /* @__PURE__ */ s.jsxs("div", { className: "set-wrap", children: [
    /* @__PURE__ */ s.jsx("nav", { className: "set-nav", children: X1.map(([n, r]) => /* @__PURE__ */ s.jsx(
      "button",
      {
        type: "button",
        className: e.cur === n ? "on" : "",
        onClick: () => t.onGroup(n),
        children: r
      },
      n
    )) }),
    /* @__PURE__ */ s.jsxs("div", { children: [
      e.cur === "general" && /* @__PURE__ */ s.jsx(iP, { snap: e, bridge: t }),
      e.cur === "bot" && /* @__PURE__ */ s.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ s.jsx(U, { t: "导入 Bot", d: e.live ? "从导出文件导入员工名单到当前空间（同名跳过，不含密钥）" : "从文件导入员工名单（演示模式只存本机）", children: /* @__PURE__ */ s.jsxs("label", { className: "set-btn", children: [
          "导入",
          /* @__PURE__ */ s.jsx(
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
        /* @__PURE__ */ s.jsx(U, { t: "默认模型", d: "新 Bot 使用的模型", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onGo("models"), children: "前往连接模型 →" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "记忆范围", d: "每位 Bot 私有记忆，空间内隔离", children: /* @__PURE__ */ s.jsx(ee, { t: "私有" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "定时任务", d: "定时与重复任务", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onSimple("routines"), children: "前往定时任务 →" }) }),
        /* @__PURE__ */ s.jsx("div", { "data-jc-card": "reminder" }),
        /* @__PURE__ */ s.jsx(U, { t: "导出 Bot", d: "导出员工名单，不含密钥", children: /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onSimple("export"), children: "导出" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "员工电脑", d: "在对话右侧看员工电脑画面", children: /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onGo("chat"), children: "查看电脑" }) })
      ] }),
      e.cur === "perm" && /* @__PURE__ */ s.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ s.jsx(U, { t: "审批", d: e.apprDesc, children: /* @__PURE__ */ s.jsx("span", { id: "apprTierIsland" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "例外名单", d: "对外发送 / 发布、付款、购买、合同、支出、API Key 始终先批准", children: /* @__PURE__ */ s.jsx(ee, { t: "恒先问" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "应用权限", d: "已连接应用的授权范围", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onGo("apps"), children: "前往连接应用 →" }) }),
        /* @__PURE__ */ s.jsx(U, { t: "设备", d: "手机与手表等设备配对、绑定与撤销", children: /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "chip",
            onClick: () => t.onSimple("devices"),
            children: "前往设备管理 →"
          }
        ) })
      ] }),
      e.cur === "vault" && /* @__PURE__ */ s.jsxs("div", { className: "set-card", children: [
        /* @__PURE__ */ s.jsx(U, { t: "保险库", d: "登录信息 · 支付 · 联系信息 · 环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onGo("vault"), children: "前往保险库 →" }) }),
        /* @__PURE__ */ s.jsx("div", { "data-jc-card": "ownQuick" })
      ] }),
      e.cur === "usage" && /* @__PURE__ */ s.jsx("div", { className: "set-card", children: /* @__PURE__ */ s.jsx("div", { id: "setUsageIsland" }) })
    ] })
  ] });
}
function mD(e, t, n) {
  return ro(e.id, /* @__PURE__ */ s.jsx(lP, { snap: t, bridge: n }));
}
var gg = !1, Ir, rf, of, Ol, Ll, PS, zl, sf, lf, af, _S, cf, uf, IS, TS;
function at() {
  if (!gg) {
    gg = !0;
    var e = navigator.userAgent, t = /(?:MSIE.(\d+\.\d+))|(?:(?:Firefox|GranParadiso|Iceweasel).(\d+\.\d+))|(?:Opera(?:.+Version.|.)(\d+\.\d+))|(?:AppleWebKit.(\d+(?:\.\d+)?))|(?:Trident\/\d+\.\d+.*rv:(\d+\.\d+))/.exec(e), n = /(Mac OS X)|(Windows)|(Linux)/.exec(e);
    if (cf = /\b(iPhone|iP[ao]d)/.exec(e), uf = /\b(iP[ao]d)/.exec(e), af = /Android/i.exec(e), IS = /FBAN\/\w+;/i.exec(e), TS = /Mobile/i.exec(e), _S = !!/Win64/.exec(e), t) {
      Ir = t[1] ? parseFloat(t[1]) : t[5] ? parseFloat(t[5]) : NaN, Ir && document && document.documentMode && (Ir = document.documentMode);
      var r = /(?:Trident\/(\d+.\d+))/.exec(e);
      PS = r ? parseFloat(r[1]) + 4 : Ir, rf = t[2] ? parseFloat(t[2]) : NaN, of = t[3] ? parseFloat(t[3]) : NaN, Ol = t[4] ? parseFloat(t[4]) : NaN, Ol ? (t = /(?:Chrome\/(\d+\.\d+))/.exec(e), Ll = t && t[1] ? parseFloat(t[1]) : NaN) : Ll = NaN;
    } else
      Ir = rf = of = Ll = Ol = NaN;
    if (n) {
      if (n[1]) {
        var o = /(?:Mac OS X (\d+(?:[._]\d+)?))/.exec(e);
        zl = o ? parseFloat(o[1].replace("_", ".")) : !0;
      } else
        zl = !1;
      sf = !!n[2], lf = !!n[3];
    } else
      zl = sf = lf = !1;
  }
}
var df = {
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
    return at() || PS > Ir;
  },
  /**
   * Whether the browser is 64-bit IE.  Really, this is kind of weak sauce;  we
   * only need this because Skype can't handle 64-bit IE yet.  We need to remove
   * this when we don't need it -- tracked by #601957.
   */
  ie64: function() {
    return df.ie() && _S;
  },
  /**
   *  Check if the UA is Firefox.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  firefox: function() {
    return at() || rf;
  },
  /**
   *  Check if the UA is Opera.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  opera: function() {
    return at() || of;
  },
  /**
   *  Check if the UA is WebKit.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  webkit: function() {
    return at() || Ol;
  },
  /**
   *  For Push
   *  WILL BE REMOVED VERY SOON. Use UserAgent_DEPRECATED.webkit
   */
  safari: function() {
    return df.webkit();
  },
  /**
   *  Check if the UA is a Chrome browser.
   *
   *
   *  @return float|NaN Version number (if match) or NaN.
   */
  chrome: function() {
    return at() || Ll;
  },
  /**
   *  Check if the user is running Windows.
   *
   *  @return bool `true' if the user's OS is Windows.
   */
  windows: function() {
    return at() || sf;
  },
  /**
   *  Check if the user is running Mac OS X.
   *
   *  @return float|bool   Returns a float if a version number is detected,
   *                       otherwise true/false.
   */
  osx: function() {
    return at() || zl;
  },
  /**
   * Check if the user is running Linux.
   *
   * @return bool `true' if the user's OS is some flavor of Linux.
   */
  linux: function() {
    return at() || lf;
  },
  /**
   * Check if the user is running on an iPhone or iPod platform.
   *
   * @return bool `true' if the user is running some flavor of the
   *    iPhone OS.
   */
  iphone: function() {
    return at() || cf;
  },
  mobile: function() {
    return at() || cf || uf || af || TS;
  },
  nativeApp: function() {
    return at() || IS;
  },
  android: function() {
    return at() || af;
  },
  ipad: function() {
    return at() || uf;
  }
}, aP = df, cP = !!(typeof window < "u" && window.document && window.document.createElement), uP = {
  canUseDOM: cP
}, dP = uP, DS = dP, MS;
DS.canUseDOM && (MS = document.implementation && document.implementation.hasFeature && // always returns true in newer browsers as per the standard.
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
function fP(e, t) {
  if (!DS.canUseDOM || t && !("addEventListener" in document))
    return !1;
  var n = "on" + e, r = n in document;
  if (!r) {
    var o = document.createElement("div");
    o.setAttribute(n, "return;"), r = typeof o[n] == "function";
  }
  return !r && MS && e === "wheel" && (r = document.implementation.hasFeature("Events.wheel", "3.0")), r;
}
var hP = fP, pP = aP, mP = hP, vg = 10, xg = 40, yg = 800;
function FS(e) {
  var t = 0, n = 0, r = 0, o = 0;
  return "detail" in e && (n = e.detail), "wheelDelta" in e && (n = -e.wheelDelta / 120), "wheelDeltaY" in e && (n = -e.wheelDeltaY / 120), "wheelDeltaX" in e && (t = -e.wheelDeltaX / 120), "axis" in e && e.axis === e.HORIZONTAL_AXIS && (t = n, n = 0), r = t * vg, o = n * vg, "deltaY" in e && (o = e.deltaY), "deltaX" in e && (r = e.deltaX), (r || o) && e.deltaMode && (e.deltaMode == 1 ? (r *= xg, o *= xg) : (r *= yg, o *= yg)), r && !t && (t = r < 1 ? -1 : 1), o && !n && (n = o < 1 ? -1 : 1), {
    spinX: t,
    spinY: n,
    pixelX: r,
    pixelY: o
  };
}
FS.getEventType = function() {
  return pP.firefox() ? "DOMMouseScroll" : mP("wheel") ? "wheel" : "mousewheel";
};
var gP = FS, vP = gP;
const xP = /* @__PURE__ */ Zg(vP);
function gi(e) {
  "@babel/helpers - typeof";
  return gi = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, gi(e);
}
function yP(e, t) {
  if (gi(e) != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (gi(r) != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function wP(e) {
  var t = yP(e, "string");
  return gi(t) == "symbol" ? t : t + "";
}
function SP(e, t, n) {
  return (t = wP(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function wg(e, t) {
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
    t % 2 ? wg(Object(n), !0).forEach(function(r) {
      SP(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : wg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function jP(e, t, n, r, o, i = 0) {
  const { width: l, height: a } = qo(e, t, i), c = Math.min(l, n), u = Math.min(a, r);
  return c > u * o ? {
    width: u * o,
    height: u
  } : {
    width: c,
    height: c / o
  };
}
function bP(e) {
  return e.width > e.height ? e.width / e.naturalWidth : e.height / e.naturalHeight;
}
function bs(e, t, n, r, o = 0) {
  const { width: i, height: l } = qo(t.width, t.height, o);
  return {
    x: Sg(e.x, i, n.width, r),
    y: Sg(e.y, l, n.height, r)
  };
}
function Sg(e, t, n, r) {
  const o = Math.abs(t * r / 2 - n / 2);
  return cc(e, -o, o);
}
function jg(e, t) {
  return Math.sqrt(Math.pow(e.y - t.y, 2) + Math.pow(e.x - t.x, 2));
}
function bg(e, t) {
  return Math.atan2(t.y - e.y, t.x - e.x) * 180 / Math.PI;
}
function CP(e, t, n, r, o, i = 0, l = !0) {
  const a = l ? kP : EP, c = qo(t.width, t.height, i), u = qo(t.naturalWidth, t.naturalHeight, i), h = {
    x: a(100, ((c.width - n.width / o) / 2 - e.x / o) / c.width * 100),
    y: a(100, ((c.height - n.height / o) / 2 - e.y / o) / c.height * 100),
    width: a(100, n.width / c.width * 100 / o),
    height: a(100, n.height / c.height * 100 / o)
  }, f = Math.round(a(u.width, h.width * u.width / 100)), m = Math.round(a(u.height, h.height * u.height / 100)), d = u.width >= u.height * r ? {
    width: Math.round(m * r),
    height: m
  } : {
    width: f,
    height: Math.round(f / r)
  };
  return {
    croppedAreaPercentages: h,
    croppedAreaPixels: ze(ze({}, d), {}, {
      x: Math.round(a(u.width - d.width, h.x * u.width / 100)),
      y: Math.round(a(u.height - d.height, h.y * u.height / 100))
    })
  };
}
function kP(e, t) {
  return Math.min(e, Math.max(0, t));
}
function EP(e, t) {
  return t;
}
function NP(e, t, n, r, o, i) {
  const l = qo(t.width, t.height, n), a = cc(r.width / l.width * (100 / e.width), o, i);
  return {
    crop: {
      x: a * l.width / 2 - r.width / 2 - l.width * a * (e.x / 100),
      y: a * l.height / 2 - r.height / 2 - l.height * a * (e.y / 100)
    },
    zoom: a
  };
}
function RP(e, t, n) {
  const r = bP(t);
  return n.height > n.width ? n.height / (e.height * r) : n.width / (e.width * r);
}
function PP(e, t, n = 0, r, o, i) {
  const l = qo(t.naturalWidth, t.naturalHeight, n), a = cc(RP(e, t, r), o, i), c = r.height > r.width ? r.height / e.height : r.width / e.width;
  return {
    crop: {
      x: ((l.width - e.width) / 2 - e.x) * c,
      y: ((l.height - e.height) / 2 - e.y) * c
    },
    zoom: a
  };
}
function Cg(e, t) {
  return {
    x: (t.x + e.x) / 2,
    y: (t.y + e.y) / 2
  };
}
function _P(e) {
  return e * Math.PI / 180;
}
function qo(e, t, n) {
  const r = _P(n);
  return {
    width: Math.abs(Math.cos(r) * e) + Math.abs(Math.sin(r) * t),
    height: Math.abs(Math.sin(r) * e) + Math.abs(Math.cos(r) * t)
  };
}
function cc(e, t, n) {
  return Math.min(Math.max(e, t), n);
}
function hl(...e) {
  return e.filter((t) => typeof t == "string" && t.length > 0).join(" ").trim();
}
var IP = `.reactEasyCrop_Container {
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
const TP = 250, DP = 1, MP = 3, FP = 1;
var uc = class Bt extends p.Component {
  constructor(...t) {
    super(...t), this.cropperRef = p.createRef(), this.imageRef = p.createRef(), this.videoRef = p.createRef(), this.containerPosition = {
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
        const { crop: r, zoom: o } = NP(this.props.initialCroppedAreaPercentages, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      } else if (this.props.initialCroppedAreaPixels) {
        const { crop: r, zoom: o } = PP(this.props.initialCroppedAreaPixels, this.mediaSize, this.props.rotation, n, this.props.minZoom, this.props.maxZoom);
        this.props.onCropChange(r), this.props.onZoomChange && this.props.onZoomChange(o);
      }
    }, this.computeSizes = ({ isResizeTriggered: n = !1 } = {}) => {
      const r = this.imageRef.current || this.videoRef.current;
      if (r && this.containerRef) {
        var o, i, l, a, c, u;
        this.containerRect = this.containerRef.getBoundingClientRect(), this.saveContainerPosition();
        const f = this.containerRect.width / this.containerRect.height, m = ((o = this.imageRef.current) === null || o === void 0 ? void 0 : o.naturalWidth) || ((i = this.videoRef.current) === null || i === void 0 ? void 0 : i.videoWidth) || 0, d = ((l = this.imageRef.current) === null || l === void 0 ? void 0 : l.naturalHeight) || ((a = this.videoRef.current) === null || a === void 0 ? void 0 : a.videoHeight) || 0, v = r.offsetWidth < m || r.offsetHeight < d, y = m / d;
        let j;
        if (v) {
          var h;
          switch ((h = this.state.mediaObjectFit) !== null && h !== void 0 ? h : this.getObjectFit()) {
            default:
            case "contain":
              j = f > y ? {
                width: this.containerRect.height * y,
                height: this.containerRect.height
              } : {
                width: this.containerRect.width,
                height: this.containerRect.width / y
              };
              break;
            case "horizontal-cover":
              j = {
                width: this.containerRect.width,
                height: this.containerRect.width / y
              };
              break;
            case "vertical-cover":
              j = {
                width: this.containerRect.height * y,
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
        const x = this.props.cropSize ? this.props.cropSize : jP(this.mediaSize.width, this.mediaSize.height, this.containerRect.width, this.containerRect.height, this.props.aspect, this.props.rotation);
        return (((c = this.state.cropSize) === null || c === void 0 ? void 0 : c.height) !== x.height || ((u = this.state.cropSize) === null || u === void 0 ? void 0 : u.width) !== x.width) && this.props.onCropSizeChange && this.props.onCropSizeChange(x), this.setState({ cropSize: x }, () => this.recomputeCropPosition({ isResizeTriggered: n })), this.props.setCropSize && this.props.setCropSize(x), x;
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
        const i = this.gestureRotationStart + n.rotation;
        this.props.onRotationChange(i);
      }
    }, this.onGestureEnd = (n) => {
      this.cleanEvents();
    }, this.onDragStart = ({ x: n, y: r }, o) => {
      var i, l;
      this.dragStartPosition = {
        x: n,
        y: r
      }, this.dragStartCrop = ze({}, this.props.crop), this.dragInteractionSource = o, (i = (l = this.props).onInteractionStart) === null || i === void 0 || i.call(l, { source: o });
    }, this.onDrag = ({ x: n, y: r }) => {
      this.currentWindow && (this.rafDragTimeout && this.currentWindow.cancelAnimationFrame(this.rafDragTimeout), this.rafDragTimeout = this.currentWindow.requestAnimationFrame(() => {
        if (!this.state.cropSize || n === void 0 || r === void 0) return;
        const o = n - this.dragStartPosition.x, i = r - this.dragStartPosition.y, l = {
          x: this.dragStartCrop.x + o,
          y: this.dragStartCrop.y + i
        }, a = this.props.restrictPosition ? bs(l, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : l;
        this.props.onCropChange(a);
      }));
    }, this.onDragStopped = () => {
      var n, r, o;
      this.isTouching = !1, this.cleanEvents(), this.emitCropData(), (n = (r = this.props).onInteractionEnd) === null || n === void 0 || n.call(r, { source: (o = this.dragInteractionSource) !== null && o !== void 0 ? o : "mouse" }), this.dragInteractionSource = null;
    }, this.onWheel = (n) => {
      if (!this.currentWindow || this.props.onWheelRequest && !this.props.onWheelRequest(n)) return;
      n.preventDefault();
      const r = Bt.getMousePoint(n), { pixelY: o } = xP(n), i = this.props.zoom - o * this.props.zoomSpeed / 200;
      this.setNewZoom(i, r, { shouldUpdatePosition: !0 }), this.state.hasWheelJustStarted || this.setState({ hasWheelJustStarted: !0 }, () => {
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
      const { crop: o, zoom: i } = this.props;
      return {
        x: (n + o.x) / i,
        y: (r + o.y) / i
      };
    }, this.setNewZoom = (n, r, { shouldUpdatePosition: o = !0 } = {}) => {
      if (!this.state.cropSize || !this.props.onZoomChange) return;
      const i = cc(n, this.props.minZoom, this.props.maxZoom);
      if (o) {
        const l = this.getPointOnContainer(r, this.containerPosition), a = this.getPointOnMedia(l), c = {
          x: a.x * i - l.x,
          y: a.y * i - l.y
        }, u = this.props.restrictPosition ? bs(c, this.mediaSize, this.state.cropSize, i, this.props.rotation) : c;
        this.props.onCropChange(u);
      }
      this.props.onZoomChange(i);
    }, this.getCropData = () => this.state.cropSize ? CP(this.props.restrictPosition ? bs(this.props.crop, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : this.props.crop, this.mediaSize, this.state.cropSize, this.getAspect(), this.props.zoom, this.props.rotation, this.props.restrictPosition) : null, this.emitCropData = () => {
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
      let i = this.props.crop;
      if (this.isInitialized && (!((r = this.previousCropSize) === null || r === void 0) && r.width) && (!((o = this.previousCropSize) === null || o === void 0) && o.height) && (Math.abs(this.previousCropSize.width - this.state.cropSize.width) > 1e-6 || Math.abs(this.previousCropSize.height - this.state.cropSize.height) > 1e-6)) {
        const a = this.state.cropSize.width / this.previousCropSize.width, c = this.state.cropSize.height / this.previousCropSize.height;
        i = {
          x: this.props.crop.x * a,
          y: this.props.crop.y * c
        };
      }
      const l = this.props.restrictPosition ? bs(i, this.mediaSize, this.state.cropSize, this.props.zoom, this.props.rotation) : i;
      this.previousCropSize = this.state.cropSize, this.props.onCropChange(l), n ? this.debouncedEmitCropData() : this.emitCropData();
    }, this.debouncedEmitCropData = () => {
      this.currentWindow && (this.resizeEmitTimer && clearTimeout(this.resizeEmitTimer), this.resizeEmitTimer = this.currentWindow.setTimeout(() => {
        this.emitCropData();
      }, TP));
    }, this.onKeyDown = (n) => {
      const { crop: r, onCropChange: o, keyboardStep: i, zoom: l, rotation: a } = this.props;
      let c = i;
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
      if (this.props.restrictPosition && (u = bs(u, this.mediaSize, this.state.cropSize, l, a)), !n.repeat) {
        var h, f;
        (h = (f = this.props).onInteractionStart) === null || h === void 0 || h.call(f, { source: "keyboard" });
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
    !this.currentDoc || !this.currentWindow || (this.containerRef && (this.containerRef.ownerDocument && (this.currentDoc = this.containerRef.ownerDocument), this.currentDoc.defaultView && (this.currentWindow = this.currentDoc.defaultView), this.initResizeObserver(), typeof window.ResizeObserver > "u" && this.currentWindow.addEventListener("resize", this.onWindowResize), this.props.zoomWithScroll && this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }), this.containerRef.addEventListener("gesturestart", this.onGestureStart)), this.currentDoc.addEventListener("scroll", this.onScroll), this.props.disableAutomaticStylesInjection || (this.styleRef = this.currentDoc.createElement("style"), this.styleRef.setAttribute("type", "text/css"), this.props.nonce && this.styleRef.setAttribute("nonce", this.props.nonce), this.styleRef.innerHTML = IP, this.currentDoc.head.appendChild(this.styleRef)), this.imageRef.current && this.imageRef.current.complete && this.onMediaLoad(), this.props.setImageRef && this.props.setImageRef(this.imageRef), this.props.setVideoRef && this.props.setVideoRef(this.videoRef), this.props.setCropperRef && this.props.setCropperRef(this.cropperRef));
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
    var n, r, o, i, l, a, c, u;
    if (t.rotation !== this.props.rotation ? (this.computeSizes(), this.recomputeCropPosition()) : t.aspect !== this.props.aspect ? this.computeSizes() : t.objectFit !== this.props.objectFit ? this.computeSizes() : t.zoom !== this.props.zoom ? this.recomputeCropPosition() : ((n = t.cropSize) === null || n === void 0 ? void 0 : n.height) !== ((r = this.props.cropSize) === null || r === void 0 ? void 0 : r.height) || ((o = t.cropSize) === null || o === void 0 ? void 0 : o.width) !== ((i = this.props.cropSize) === null || i === void 0 ? void 0 : i.width) ? this.computeSizes() : (((l = t.crop) === null || l === void 0 ? void 0 : l.x) !== ((a = this.props.crop) === null || a === void 0 ? void 0 : a.x) || ((c = t.crop) === null || c === void 0 ? void 0 : c.y) !== ((u = this.props.crop) === null || u === void 0 ? void 0 : u.y)) && this.emitCropAreaChange(), t.zoomWithScroll !== this.props.zoomWithScroll && this.containerRef && (this.props.zoomWithScroll ? this.containerRef.addEventListener("wheel", this.onWheel, { passive: !1 }) : this.clearScrollEvent()), t.video !== this.props.video) {
      var h;
      (h = this.videoRef.current) === null || h === void 0 || h.load();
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
        const i = this.containerRect.width / this.containerRect.height;
        return (((t = this.imageRef.current) === null || t === void 0 ? void 0 : t.naturalWidth) || ((n = this.videoRef.current) === null || n === void 0 ? void 0 : n.videoWidth) || 0) / (((r = this.imageRef.current) === null || r === void 0 ? void 0 : r.naturalHeight) || ((o = this.videoRef.current) === null || o === void 0 ? void 0 : o.videoHeight) || 0) < i ? "horizontal-cover" : "vertical-cover";
      }
      return "horizontal-cover";
    }
    return this.props.objectFit;
  }
  onPinchStart(t) {
    const n = Bt.getTouchPoint(t.touches[0]), r = Bt.getTouchPoint(t.touches[1]);
    this.lastPinchDistance = jg(n, r), this.lastPinchRotation = bg(n, r), this.onDragStart(Cg(n, r), "touch");
  }
  onPinchMove(t) {
    if (!this.currentDoc || !this.currentWindow) return;
    const n = Bt.getTouchPoint(t.touches[0]), r = Bt.getTouchPoint(t.touches[1]), o = Cg(n, r);
    this.onDrag(o), this.rafPinchTimeout && this.currentWindow.cancelAnimationFrame(this.rafPinchTimeout), this.rafPinchTimeout = this.currentWindow.requestAnimationFrame(() => {
      const i = jg(n, r), l = this.props.zoom * (i / this.lastPinchDistance);
      this.setNewZoom(l, o, { shouldUpdatePosition: !1 }), this.lastPinchDistance = i;
      const a = bg(n, r), c = this.props.rotation + (a - this.lastPinchRotation);
      this.props.onRotationChange && this.props.onRotationChange(c), this.lastPinchRotation = a;
    });
  }
  render() {
    var t;
    const { image: n, video: r, mediaProps: o, cropperProps: i, transform: l, crop: { x: a, y: c }, rotation: u, zoom: h, cropShape: f, showGrid: m, roundCropAreaPixels: d, style: { containerStyle: v, cropAreaStyle: y, mediaStyle: j }, classes: { containerClassName: x, cropAreaClassName: g, mediaClassName: w } } = this.props, b = (t = this.state.mediaObjectFit) !== null && t !== void 0 ? t : this.getObjectFit();
    return /* @__PURE__ */ p.createElement("div", {
      onMouseDown: this.onMouseDown,
      onTouchStart: this.onTouchStart,
      ref: (C) => this.containerRef = C,
      "data-testid": "container",
      style: v,
      className: hl("reactEasyCrop_Container", x)
    }, n ? /* @__PURE__ */ p.createElement("img", ze(ze({
      alt: "",
      className: hl("reactEasyCrop_Image", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", w)
    }, o), {}, {
      src: n,
      ref: this.imageRef,
      style: ze(ze({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${h})` }),
      onLoad: this.onMediaLoad
    })) : r && /* @__PURE__ */ p.createElement("video", ze(ze({
      autoPlay: !0,
      playsInline: !0,
      loop: !0,
      muted: !0,
      className: hl("reactEasyCrop_Video", b === "contain" && "reactEasyCrop_Contain", b === "horizontal-cover" && "reactEasyCrop_Cover_Horizontal", b === "vertical-cover" && "reactEasyCrop_Cover_Vertical", w)
    }, o), {}, {
      ref: this.videoRef,
      onLoadedMetadata: this.onMediaLoad,
      style: ze(ze({}, j), {}, { transform: l || `translate(${a}px, ${c}px) rotate(${u}deg) scale(${h})` }),
      controls: !1
    }), (Array.isArray(r) ? r : [{ src: r }]).map((C) => /* @__PURE__ */ p.createElement("source", ze({ key: C.src }, C)))), this.state.cropSize && /* @__PURE__ */ p.createElement("div", ze({
      ref: this.cropperRef,
      style: ze(ze({}, y), {}, {
        width: d ? Math.round(this.state.cropSize.width) : this.state.cropSize.width,
        height: d ? Math.round(this.state.cropSize.height) : this.state.cropSize.height
      }),
      tabIndex: 0,
      onKeyDown: this.onKeyDown,
      onKeyUp: this.onKeyUp,
      "data-testid": "cropper",
      className: hl("reactEasyCrop_CropArea", f === "round" && "reactEasyCrop_CropAreaRound", m && "reactEasyCrop_CropAreaGrid", g)
    }, i)));
  }
};
uc.defaultProps = {
  zoom: 1,
  rotation: 0,
  aspect: 4 / 3,
  maxZoom: MP,
  minZoom: DP,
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
  keyboardStep: FP
};
uc.getMousePoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
uc.getTouchPoint = (e) => ({
  x: Number(e.clientX),
  y: Number(e.clientY)
});
var AP = uc;
function OP(e) {
  const t = Math.round(Math.min(e.width, e.height));
  return Math.max(64, Math.min(512, t || 512));
}
const LP = 20 * 1024 * 1024, zP = ["image/png", "image/jpeg", "image/webp"];
async function AS(e, t, n) {
  const r = new Image();
  await new Promise((l, a) => {
    r.onload = () => l(), r.onerror = () => a(new Error("图片读取失败，换一张试试")), r.src = e;
  });
  const o = document.createElement("canvas");
  o.width = n, o.height = n;
  const i = o.getContext("2d");
  if (!i) throw new Error("当前浏览器不支持图片裁剪");
  return i.fillStyle = "#ffffff", i.fillRect(0, 0, n, n), i.drawImage(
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
async function $P(e, t) {
  const n = OP(t), r = await AS(e, t, n), o = await new Promise((l) => r.toBlob(l, "image/webp", 0.85));
  if (o && o.type === "image/webp")
    return new File([o], "avatar.webp", { type: "image/webp" });
  const i = await new Promise((l) => r.toBlob(l, "image/jpeg", 0.88));
  if (!i) throw new Error("图片压缩失败，换一张试试");
  return new File([i], "avatar.jpg", { type: "image/jpeg" });
}
function VP({ file: e, onCancel: t, onConfirm: n }) {
  const [r, o] = p.useState(""), [i, l] = p.useState({ x: 0, y: 0 }), [a, c] = p.useState(1), [u, h] = p.useState(null), [f, m] = p.useState(""), [d, v] = p.useState(""), [y, j] = p.useState(!1), x = p.useRef(!0);
  p.useEffect(() => {
    x.current = !0;
    const w = URL.createObjectURL(e);
    return o(w), () => {
      x.current = !1, URL.revokeObjectURL(w);
    };
  }, [e]), p.useEffect(() => {
    if (!r || !u) return;
    let w = !1;
    return AS(r, u, 128).then((b) => {
      !w && x.current && m(b.toDataURL("image/webp", 0.8));
    }).catch(() => {
    }), () => {
      w = !0;
    };
  }, [r, u]);
  async function g() {
    if (!(y || !r || !u)) {
      j(!0), v("");
      try {
        const w = await $P(r, u);
        await n(w);
      } catch (w) {
        x.current && (v(String((w == null ? void 0 : w.message) ?? w)), j(!1));
      }
    }
  }
  return /* @__PURE__ */ s.jsxs("div", { className: "jc-avatar-editor", role: "group", "aria-label": "编辑头像图片", children: [
    /* @__PURE__ */ s.jsxs("div", { className: "jc-avatar-editor-head", children: [
      /* @__PURE__ */ s.jsx("b", { children: "裁剪头像" }),
      /* @__PURE__ */ s.jsx("span", { children: "拖动平移，滚轮或滑杆缩放，圆形内就是最终头像" })
    ] }),
    /* @__PURE__ */ s.jsx("div", { className: "jc-avatar-stage", children: r ? /* @__PURE__ */ s.jsx(
      AP,
      {
        image: r,
        crop: i,
        zoom: a,
        aspect: 1,
        cropShape: "round",
        showGrid: !1,
        minZoom: 1,
        maxZoom: 3,
        disableAutomaticStylesInjection: !0,
        onCropChange: l,
        onZoomChange: c,
        onCropComplete: (w, b) => h(b),
        cropperProps: { "aria-label": "头像裁剪区，可拖动平移" }
      }
    ) : null }),
    /* @__PURE__ */ s.jsxs("div", { className: "jc-avatar-controls", children: [
      f ? /* @__PURE__ */ s.jsx(
        "img",
        {
          className: "jc-avatar-preview",
          src: f,
          alt: "圆形头像预览",
          width: 56,
          height: 56
        }
      ) : /* @__PURE__ */ s.jsx(
        "span",
        {
          className: "jc-avatar-preview jc-avatar-preview-empty",
          "aria-hidden": "true"
        }
      ),
      /* @__PURE__ */ s.jsxs("label", { className: "jc-avatar-zoom", children: [
        "缩放",
        /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: y,
          onClick: () => {
            l({ x: 0, y: 0 }), c(1);
          },
          children: "重置"
        }
      )
    ] }),
    d ? /* @__PURE__ */ s.jsx("div", { className: "mh-note", role: "alert", children: d }) : null,
    /* @__PURE__ */ s.jsxs("div", { className: "jc-avatar-actions", children: [
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "btn-g",
          disabled: y,
          onClick: t,
          children: "取消"
        }
      ),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          disabled: y || !u,
          onClick: g,
          children: y ? "上传中…" : "使用这张头像"
        }
      )
    ] })
  ] });
}
const BP = "付款 / 购买 / 合同 / 支出 / API Key 是保留边界，始终需 Hughes 确认，不在「全部开放」范围内，不得擅自放宽";
function WP(e, t) {
  const n = "保留边界：" + BP + "。敏感类：对外发送 / 发布始终先经你批准。" + (t ? "权限与审批保存到真实后端。" : "演示模式只保存选择，不真实放行。");
  return (e || "").indexOf("全部开放") === 0 ? "已选全部开放：保留边界与敏感类以外的动作不再逐项等你审批，直接执行。" + n : "审批规则决定动作执行前要不要等你批准；权限方案决定它能做什么，两者分开设置。" + n;
}
function HP(e) {
  return /全部开放/.test(e) ? "全部开放（当前环境实际支持的权限；保留边界仍需确认）" : /只读/.test(e) ? "安全默认（只读与拟稿优先）" : "可执行本地工具，重要动作先批准";
}
function UP(e) {
  return e = e || "", e.indexOf("全部开放") === 0 ? "全部开放" : e.indexOf("全部动作") === 0 ? "全部动作先批" : e.indexOf("重要动作") === 0 ? "重要动作先批" : "保留边界始终确认";
}
function GP(e) {
  const t = String(e || "").match(/已关闭：([^）)]+)/);
  return t ? t[1].split(/[、,，]/).map((n) => n.trim()).filter(Boolean) : [];
}
function KP(e) {
  return e.length ? "全部可用（已关闭：" + e.join("、") + "）" : "全部可用";
}
function $l(e) {
  return !!e && typeof e == "object" && !Array.isArray(e);
}
function Nr(e, t = "") {
  return typeof e == "string" && e ? e : t;
}
function Cs(e) {
  return Array.isArray(e) ? e.filter((t) => typeof t == "string") : [];
}
function OS(e) {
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
  }, n = $l(e.advancedConfig) ? e.advancedConfig : null;
  if (!n) return t;
  const r = (u, h) => ({ ...u, ...$l(h) ? h : {} }), o = r(t.identity, n.identity);
  o.position = Nr(o.position), o.collaboration_role = ["chief", "lead"].includes(o.collaboration_role) ? o.collaboration_role : o.is_chief ? "chief" : "member", o.is_chief = o.collaboration_role === "chief";
  const i = r(t.security, n.security);
  i.reserved_boundary = Cs(i.reserved_boundary).length ? Cs(i.reserved_boundary) : t.security.reserved_boundary, i.permission_profile = Nr(i.permission_profile, t.security.permission_profile), i.approval_policy = Nr(i.approval_policy, t.security.approval_policy);
  const l = r(t.collaboration, n.collaboration);
  l.mode = Nr(l.mode, t.collaboration.mode), l.scope = Nr(l.scope, t.collaboration.scope), l.peer_agent_ids = Cs(l.peer_agent_ids);
  const a = r(t.budget, n.budget);
  a.soft_limit_usd = Number.isFinite(a.soft_limit_usd) ? a.soft_limit_usd : null, a.warn_at_ratio = Number.isFinite(a.warn_at_ratio) ? a.warn_at_ratio : t.budget.warn_at_ratio, a.monthly_token_limit = Number.isFinite(a.monthly_token_limit) ? a.monthly_token_limit : null, a.model_resource_note = Nr(a.model_resource_note);
  const c = $l(n.skills_tools) ? n.skills_tools : {};
  return {
    version: 1,
    identity: o,
    model_memory: {
      provider_id: Nr((n.model_memory || {}).provider_id),
      memory: r(t.model_memory.memory, (n.model_memory || {}).memory)
    },
    skills_tools: {
      disabled_skills: Cs(c.disabled_skills),
      disabled_apps: Cs(c.disabled_apps),
      plugins_enabled: c.plugins_enabled !== !1,
      mcp_enabled: c.mcp_enabled !== !1,
      tool_categories: r(t.skills_tools.tool_categories, c.tool_categories)
    },
    security: i,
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
  return /* @__PURE__ */ s.jsx("div", { className: "set-line", children: /* @__PURE__ */ s.jsxs("div", { children: [
    /* @__PURE__ */ s.jsx("b", { children: e }),
    /* @__PURE__ */ s.jsx("span", { children: t })
  ] }) });
}
function Rr({ n: e, title: t, children: n }) {
  return /* @__PURE__ */ s.jsxs("details", { className: "bc-dgroup", "data-adv-group": e, children: [
    /* @__PURE__ */ s.jsx("summary", { children: t }),
    n
  ] });
}
function XP({ bridge: e, data: t, onEdit: n }) {
  const [r, o] = p.useState(null), [i, l] = p.useState(""), [a, c] = p.useState(""), [u, h] = p.useState(!1);
  p.useEffect(() => {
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
  const f = OS(t), m = f.identity.collaboration_role === "chief", d = m ? "总负责人" : f.identity.collaboration_role === "lead" ? "空间主管" : "成员", v = f.model_memory.memory, y = (O) => O ? "开" : "关", j = "私有 " + y(v.private !== !1) + " · 部门共享 " + y(v.department_shared) + " · 空间知识 " + y(v.space_knowledge) + " · 空间共享知识 " + y(v.company_knowledge), x = f.skills_tools.disabled_skills || [], g = f.skills_tools.tool_categories || {}, w = [
    ["browser", "浏览器"],
    ["computer", "电脑"],
    ["terminal", "终端"],
    ["files", "文件"],
    ["mcp", "扩展"],
    ["plugins", "插件"]
  ].map(([O, T]) => T + (O === "terminal" ? "(后端开关控制)" : "") + " " + y(g[O])).join(" · "), b = {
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
    const T = e.peers.find((A) => A.id === O);
    return T ? T.name : "已不在当前名单:" + String(O).slice(0, 13) + "…";
  }).join("、"), R = S.mode === "none" ? "不协作" : S.mode === "selected" ? "只与指定员工协作" + (M ? ":" + M : "(未指定)") : "同空间员工可协作", D = S.notifications || {}, z = [
    ["completed", "任务完成"],
    ["blocked", "受阻"],
    ["approval", "待审批"],
    ["budget", "预算提醒"]
  ].map(([O, T]) => T + " " + y(D[O])).join(" · "), P = f.budget, N = P.soft_limit_usd != null ? "软上限 $" + P.soft_limit_usd + " · " + Math.round((P.warn_at_ratio || 0.8) * 100) + "% 提醒" : "未设软上限", _ = t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述";
  async function L(O) {
    if (!u) {
      h(!0);
      try {
        const T = await O();
        o((A) => A && { ...A, curated: T, curatedError: "" }), c("");
      } catch (T) {
        o((A) => A && { ...A, curatedError: String((T == null ? void 0 : T.message) ?? T) });
      } finally {
        h(!1);
      }
    }
  }
  return /* @__PURE__ */ s.jsxs("div", { className: "jc-profile", children: [
    /* @__PURE__ */ s.jsx(
      "button",
      {
        type: "button",
        className: "modal-close",
        "aria-label": "关闭",
        onClick: () => e.onClose(),
        children: "×"
      }
    ),
    /* @__PURE__ */ s.jsxs("div", { style: { textAlign: "center", padding: "var(--spx-6) 0 var(--spx-2)" }, children: [
      /* @__PURE__ */ s.jsx("div", { className: "jc-profile-av", style: { width: 92, height: 92, margin: "0 auto" }, children: /* @__PURE__ */ s.jsx("img", { loading: "lazy", decoding: "async", src: t.avatarSrc, alt: t.avatarAlt }) }),
      /* @__PURE__ */ s.jsx("h3", { style: { margin: "var(--spx-10) 0 var(--spx-2)" }, children: t.name }),
      /* @__PURE__ */ s.jsx("p", { style: { color: "var(--ink2)", margin: 0 }, children: t.desc || t.role })
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "set-card", style: { marginTop: "var(--spx-14)" }, children: [
      /* @__PURE__ */ s.jsx(de, { k: "生日", v: t.birthday || "—" }),
      /* @__PURE__ */ s.jsx(de, { k: "性格", v: _ }),
      /* @__PURE__ */ s.jsx(de, { k: "职责", v: t.desc || t.role || "—" }),
      /* @__PURE__ */ s.jsx(de, { k: "状态", v: t.statusLabel }),
      /* @__PURE__ */ s.jsx(de, { k: "空间", v: t.spaceLabel }),
      /* @__PURE__ */ s.jsx(de, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ s.jsx(de, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ s.jsx(de, { k: "模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ s.jsx(de, { k: "用量", v: "见设置 · 用量" })
    ] }),
    /* @__PURE__ */ s.jsxs("p", { className: "sub", style: { margin: "var(--spx-10) 0 var(--sp-1)" }, children: [
      "高级配置来源：",
      t.configSource
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 1, title: "1 身份组织", children: [
      /* @__PURE__ */ s.jsx(de, { k: "岗位", v: m ? "JARVIS" : t.role || "未设置" }),
      /* @__PURE__ */ s.jsx(de, { k: "部门", v: t.dept || "未分部门" }),
      /* @__PURE__ */ s.jsx(de, { k: "归属空间", v: m ? "全部空间" : t.spaceLabel }),
      /* @__PURE__ */ s.jsx(de, { k: "汇报对象", v: t.bossLabel }),
      /* @__PURE__ */ s.jsx(de, { k: "协作角色", v: d })
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 2, title: "2 模型与记忆", children: [
      /* @__PURE__ */ s.jsx(de, { k: "供应商", v: t.providerId || (e.live ? "后端未提供 / 未设置" : "未设置（继承全局默认供应商）") }),
      /* @__PURE__ */ s.jsx(de, { k: "当前模型", v: t.model || "继承全局默认" }),
      /* @__PURE__ */ s.jsx(de, { k: "备用模型", v: t.backupModel || "继承全局默认" }),
      /* @__PURE__ */ s.jsx(de, { k: "记忆范围", v: { private: "私有", department: "部门", global: "全局" }[t.memoryScope] || t.memoryScope || "私有" }),
      /* @__PURE__ */ s.jsx(de, { k: "记忆开关", v: j })
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 3, title: "3 技能与应用", children: [
      /* @__PURE__ */ s.jsx(de, { k: "Skills", v: x.length ? "已关闭:" + x.join("、") : "全部可用" }),
      /* @__PURE__ */ s.jsx(de, { k: "连接应用", v: (f.skills_tools.disabled_apps || []).length ? "已关闭:" + (f.skills_tools.disabled_apps || []).join("、") : "全部默认可用" }),
      /* @__PURE__ */ s.jsx(de, { k: "插件 / 扩展", v: "插件 " + y(f.skills_tools.plugins_enabled) + " · 扩展 " + y(f.skills_tools.mcp_enabled) }),
      /* @__PURE__ */ s.jsx(de, { k: "工具", v: w })
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 4, title: "4 安全与审批", children: [
      /* @__PURE__ */ s.jsx(de, { k: "权限", v: (r == null ? void 0 : r.permissionLabel) || b }),
      /* @__PURE__ */ s.jsx(de, { k: "审批", v: (r == null ? void 0 : r.approvalLabel) || C }),
      /* @__PURE__ */ s.jsx(de, { k: "保留边界", v: k + " 始终需 Hughes 确认" })
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 5, title: "5 协作与通知", children: [
      /* @__PURE__ */ s.jsx(de, { k: "协作范围", v: R }),
      /* @__PURE__ */ s.jsx(de, { k: "通知", v: z })
    ] }),
    /* @__PURE__ */ s.jsxs(Rr, { n: 6, title: "6 预算与限制", children: [
      /* @__PURE__ */ s.jsx(de, { k: "月预算", v: N + " · 软提醒不中断" }),
      /* @__PURE__ */ s.jsx(de, { k: "月额度软上限", v: P.monthly_token_limit != null ? String(P.monthly_token_limit) : "未设" }),
      /* @__PURE__ */ s.jsx(de, { k: "模型资源说明", v: P.model_resource_note || "未填写" }),
      e.live && /* @__PURE__ */ s.jsx(de, { k: "后端硬预算", v: r ? r.budgetLabel : "正在读取…" })
    ] }),
    /* @__PURE__ */ s.jsx(Rr, { n: 7, title: "7 记忆精选", children: e.live ? !r && !i ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取…", rows: 2 }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      (i || (r == null ? void 0 : r.curatedError)) && /* @__PURE__ */ s.jsx("p", { className: "sub", role: "alert", children: i || (r == null ? void 0 : r.curatedError) }),
      r && r.curated.length ? r.curated.map((O) => /* @__PURE__ */ s.jsxs("div", { className: "set-line", children: [
        /* @__PURE__ */ s.jsx("div", { children: /* @__PURE__ */ s.jsx("span", { children: O }) }),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            disabled: u,
            onClick: () => void L(() => e.removeCurated(O)),
            children: "删除"
          }
        )
      ] }, O)) : r && !r.curatedError && /* @__PURE__ */ s.jsx(Se, { text: "暂无精选记忆。" }),
      /* @__PURE__ */ s.jsxs("label", { children: [
        "新增精选记忆",
        /* @__PURE__ */ s.jsx(
          "input",
          {
            value: a,
            placeholder: "记一条精选记忆（有界，超限拒绝）",
            onChange: (O) => c(O.target.value)
          }
        )
      ] }),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          disabled: u || !a.trim(),
          onClick: () => void L(() => e.addCurated(a.trim())),
          children: "记住"
        }
      )
    ] }) : /* @__PURE__ */ s.jsx("p", { className: "sub", children: "原型模式未连接后端，精选记忆不显示假数据。" }) }),
    /* @__PURE__ */ s.jsxs("details", { className: "jc-adv", children: [
      /* @__PURE__ */ s.jsx("summary", { children: "危险操作" }),
      /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }, children: [
        /* @__PURE__ */ s.jsx("button", { type: "button", className: "chip", onClick: () => e.onArchive(), children: "归档" }),
        /* @__PURE__ */ s.jsx(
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
    /* @__PURE__ */ s.jsxs("div", { className: "modal-foot", children: [
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "btn-g",
          onClick: () => e.onClose(),
          children: "关闭"
        }
      ),
      /* @__PURE__ */ s.jsx("button", { type: "button", className: "btn-p", onClick: n, children: "编辑" })
    ] })
  ] });
}
function YP(e) {
  const t = OS(e);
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
    disabledSkills: GP(e.skills),
    permProfile: r,
    approval: n,
    collaborators: [...e.collaborators],
    collabScope: t.collaboration.mode || "same_space",
    monthlyToken: t.budget.monthly_token_limit == null ? "" : String(t.budget.monthly_token_limit),
    notifyEvents: e.notifyEvents.length ? [...e.notifyEvents] : ["completed", "blocked", "awaiting_approval", "budget_alert"],
    budgetAlert: e.budgetAlertUSD == null ? "" : String(e.budgetAlertUSD)
  };
}
function qP(e, t) {
  const n = $l(e.advancedConfig) ? e.advancedConfig : {}, r = /全部开放/.test(t.permProfile) ? "all_open" : /只读/.test(t.permProfile) ? "readonly" : /开发|运营/.test(t.permProfile) ? "custom" : "inherit_global", o = /全部动作/.test(t.approval) ? "ask_all" : /全部开放/.test(t.approval) ? "auto_all" : "ask_risky", i = t.monthlyToken !== "" ? Number(t.monthlyToken) : null, l = (c) => t.notifyEvents.includes(c);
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
        monthly_token_limit: i != null && Number.isFinite(i) ? i : null,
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
    skills: KP(t.disabledSkills),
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
    toolPerm: HP(t.permProfile),
    permProfile: t.permProfile,
    approval: t.approval,
    perm: t.approval,
    avatar_id: t.avatarId || null,
    custom_avatar: t.customAvatar || null
  };
}
function QP({ bridge: e, data: t, onSaved: n, onCancel: r }) {
  const [o, i] = p.useState(() => YP(t)), [l, a] = p.useState(""), [c, u] = p.useState(!1), [h, f] = p.useState(null), [m, d] = p.useState(-1), v = (S) => i((M) => ({ ...M, ...S })), y = (S, M) => S.includes(M) ? S.filter((R) => R !== M) : [...S, M];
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
        const S = await e.onSave(qP(t, o));
        n(S);
      } catch (S) {
        a(String((S == null ? void 0 : S.message) ?? S)), u(!1);
      }
    }
  }
  const x = "模型：" + (o.model === "inherit" ? "继承全局默认" : o.model) + " · 权限：" + o.permProfile + " · 审批：" + UP(o.approval), g = (S, M, R) => /* @__PURE__ */ s.jsxs(
    "details",
    {
      className: "adv-sub",
      open: m === S,
      onToggle: (D) => {
        D.target.open && d(S);
      },
      children: [
        /* @__PURE__ */ s.jsx("summary", { children: M }),
        R
      ]
    }
  ), [w, b] = p.useState(""), C = (S, M) => {
    const R = !!M && S === M && S !== "继承全局默认";
    return /* @__PURE__ */ s.jsx("option", { value: S, disabled: R, children: S }, S);
  }, E = (S, M, R, D) => /* @__PURE__ */ s.jsx(te, { id: S, value: M, onValueChange: (z) => R(z), searchable: !0, "aria-label": "模型", children: e.modelGroups.map((z) => z.label ? /* @__PURE__ */ s.jsx("optgroup", { label: z.label, children: z.options.map((P) => C(P, D)) }, z.label) : z.options.map((P) => C(P, D))) }), k = (S) => {
    S !== "继承全局默认" && o.backupModel === S ? (v({ model: S, backupModel: "继承全局默认" }), b("备用模型不能与主模型相同，已改回继承全局默认。")) : (v({ model: S }), b(""));
  };
  return /* @__PURE__ */ s.jsxs("div", { className: "jc-profile-edit", children: [
    /* @__PURE__ */ s.jsx(
      "button",
      {
        type: "button",
        className: "modal-close",
        "aria-label": "关闭",
        onClick: () => e.onClose(),
        children: "×"
      }
    ),
    /* @__PURE__ */ s.jsxs("h3", { children: [
      "编辑员工 · ",
      t.name
    ] }),
    /* @__PURE__ */ s.jsxs("label", { children: [
      "名字",
      /* @__PURE__ */ s.jsx(
        "input",
        {
          id: "fName",
          value: o.name,
          placeholder: "给它起个名字",
          onChange: (S) => v({ name: S.target.value })
        }
      )
    ] }),
    /* @__PURE__ */ s.jsxs("label", { children: [
      "一句话职责",
      /* @__PURE__ */ s.jsx(
        "textarea",
        {
          id: "fDesc",
          rows: 2,
          value: o.desc,
          placeholder: "例如：负责市场调研，盯东南亚竞品",
          onChange: (S) => v({ desc: S.target.value })
        }
      )
    ] }),
    /* @__PURE__ */ s.jsx("label", { children: "吉祥物头像" }),
    /* @__PURE__ */ s.jsx("div", { className: "avgrid", id: "avGrid", role: "radiogroup", "aria-label": "吉祥物家族", children: e.avatars.map((S) => /* @__PURE__ */ s.jsxs(
      "button",
      {
        type: "button",
        role: "radio",
        "aria-checked": o.avatarId === S.id,
        className: "avopt" + (o.avatarId === S.id ? " sel" : ""),
        "aria-label": S.name,
        onClick: () => v({ avatarId: S.id, customAvatar: null }),
        children: [
          /* @__PURE__ */ s.jsx("img", { loading: "lazy", decoding: "async", src: S.src, alt: S.name }),
          /* @__PURE__ */ s.jsx("span", { children: S.name })
        ]
      },
      S.id
    )) }),
    /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", gap: "var(--sp-3)", alignItems: "center", flexWrap: "wrap" }, children: [
      o.customAvatar ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx(
          "img",
          {
            className: "jc-avatar-preview",
            src: o.customAvatar,
            alt: "当前自定义头像",
            width: 56,
            height: 56
          }
        ),
        /* @__PURE__ */ s.jsx("span", { className: "chip", children: "当前显示自定义头像（优先于吉祥物）" })
      ] }) : null,
      e.onUploadAvatar ? /* @__PURE__ */ s.jsxs("label", { className: "chip", style: { cursor: "pointer" }, children: [
        "上传自定义头像",
        /* @__PURE__ */ s.jsx(
          "input",
          {
            type: "file",
            accept: "image/png,image/jpeg,image/webp",
            "aria-label": "上传自定义头像",
            style: { display: "none" },
            onChange: (S) => {
              const M = S.target.files && S.target.files[0];
              if (S.target.value = "", !!M) {
                if (!zP.includes(M.type)) {
                  a("头像只支持 PNG / JPG / WebP 图片");
                  return;
                }
                if (M.size > LP) {
                  a("原图超过 20MB，换一张小一点的");
                  return;
                }
                a(""), f(M);
              }
            }
          }
        )
      ] }) : null,
      o.customAvatar && e.onDeleteAvatar ? /* @__PURE__ */ s.jsx("button", { type: "button", className: "chip", onClick: () => {
        a(""), e.onDeleteAvatar().then(() => v({
          customAvatar: null,
          avatarId: e.avatars[0] ? e.avatars[0].id : null
        })).catch((S) => a(String((S == null ? void 0 : S.message) ?? S)));
      }, children: "删除自定义头像" }) : null,
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "avshuffle",
          onClick: () => {
            const S = e.avatars[Math.floor(Math.random() * e.avatars.length)];
            S && v({ avatarId: S.id, customAvatar: null });
          },
          children: "随机一款"
        }
      )
    ] }),
    h && e.onUploadAvatar ? /* @__PURE__ */ s.jsx(
      VP,
      {
        file: h,
        onCancel: () => f(null),
        onConfirm: async (S) => {
          const M = await e.onUploadAvatar(S);
          v({ customAvatar: M, avatarId: null }), f(null);
        }
      }
    ) : null,
    /* @__PURE__ */ s.jsxs("details", { className: "adv", children: [
      /* @__PURE__ */ s.jsxs("summary", { children: [
        "高级设置",
        /* @__PURE__ */ s.jsx("span", { className: "adv-summary", id: "advSummary", children: x })
      ] }),
      g(0, "身份组织", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("label", { children: [
          "职位",
          /* @__PURE__ */ s.jsx("input", { id: "fRole", value: o.role, onChange: (S) => v({ role: S.target.value }) })
        ] }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "所属空间",
          /* @__PURE__ */ s.jsxs(
            te,
            {
              id: "fCompany",
              value: o.companyId,
              onValueChange: (S) => v({ companyId: S }),
              searchable: !0,
              "aria-label": "所属空间",
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "", children: "暂不入职" }),
                e.companies.map((S) => /* @__PURE__ */ s.jsx("option", { value: S.id, children: S.name }, S.id)),
                /* @__PURE__ */ s.jsx("option", { value: "__new", children: "＋ 新建空间" })
              ]
            }
          )
        ] }),
        o.companyId === "__new" && /* @__PURE__ */ s.jsx(
          "input",
          {
            id: "fCompanyNew",
            placeholder: "新空间名称",
            value: o.companyNewName,
            style: { marginTop: "var(--sp-2)" },
            onChange: (S) => v({ companyNewName: S.target.value })
          }
        ),
        /* @__PURE__ */ s.jsxs("details", { className: "adv dept-opt", id: "fDeptWrap", children: [
          /* @__PURE__ */ s.jsxs("summary", { children: [
            "部门（可选）",
            /* @__PURE__ */ s.jsx("span", { className: "dept-opt-val", id: "fDeptSummary", children: o.dept.trim() || "直接在公司" })
          ] }),
          /* @__PURE__ */ s.jsxs("label", { children: [
            "所属部门（自己填写，填新名即创建新部门）",
            /* @__PURE__ */ s.jsx(
              "input",
              {
                id: "fDept",
                list: "deptList",
                value: o.dept,
                placeholder: "例如：增长 / 财务 / 你新建的部门",
                onChange: (S) => v({ dept: S.target.value })
              }
            )
          ] }),
          /* @__PURE__ */ s.jsx("datalist", { id: "deptList", children: e.deptOptions.map((S) => /* @__PURE__ */ s.jsx("option", { value: S }, S)) })
        ] }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "汇报对象",
          /* @__PURE__ */ s.jsxs(
            te,
            {
              id: "fBoss",
              value: o.parentAgentId,
              onValueChange: (S) => v({ parentAgentId: S }),
              searchable: !0,
              "aria-label": "汇报对象",
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "", children: "直接向 Hughes 汇报" }),
                e.bosses.map((S) => /* @__PURE__ */ s.jsx("option", { value: S.id, children: S.name }, S.id))
              ]
            }
          )
        ] }),
        /* @__PURE__ */ s.jsx("label", { children: "生日" }),
        /* @__PURE__ */ s.jsxs("div", { className: "field-hint", children: [
          t.birthday || "未设置",
          "（创建日，不可修改）"
        ] }),
        /* @__PURE__ */ s.jsx("label", { children: "性格" }),
        /* @__PURE__ */ s.jsx("div", { className: "field-hint", id: "fPersonalityAuto", children: t.personality.length ? t.personality.join("、") : "接通模型后由它自己讲述" })
      ] })),
      g(1, "模型与记忆", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("label", { children: [
          "主模型",
          E("fModel", o.model, k)
        ] }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "备用模型",
          E(
            "fBackup",
            o.backupModel,
            (S) => {
              v({ backupModel: S }), b("");
            },
            o.model
          )
        ] }),
        w && /* @__PURE__ */ s.jsx("div", { className: "mh-note", role: "status", children: w }),
        /* @__PURE__ */ s.jsx("div", { className: "mh-note", id: "modelSourceNote", children: e.hasApiModels ? "主模型和备用模型同源，每个都标注来源（订阅 / API Key·供应商）。订阅授权后自动拉取该账号真实可用模型。" : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          "还没有已连接的模型，现在只能继承全局默认。",
          /* @__PURE__ */ s.jsx(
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
        /* @__PURE__ */ s.jsxs("label", { children: [
          "记忆范围",
          /* @__PURE__ */ s.jsxs(
            te,
            {
              id: "fMemoryScope",
              value: o.memoryScope,
              onValueChange: (S) => v({ memoryScope: S }),
              "aria-label": "记忆范围",
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "private", children: "私有：只属于它自己" }),
                /* @__PURE__ */ s.jsx("option", { value: "department", children: "部门：与同部门共享" }),
                /* @__PURE__ */ s.jsx("option", { value: "global", children: "全局：全团队共享" })
              ]
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "供应商标识（可选）",
          /* @__PURE__ */ s.jsx("input", { id: "fProviderId", value: o.providerId, placeholder: "可空，创建后不可改", readOnly: !0 })
        ] }),
        /* @__PURE__ */ s.jsx("div", { className: "mh-note", children: "供应商标识 与员工名称、模型无关，是独立的不可变标识；留空表示不指定（继承全局默认供应商）。员工详情里只读显示，创建后不可在此修改。" })
      ] })),
      g(2, "技能与应用", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("label", { children: "技能" }),
        /* @__PURE__ */ s.jsx("div", { className: "field-hint", style: { fontSize: "var(--fs-14)", color: "var(--ink)" }, children: "全部技能默认可用。" }),
        /* @__PURE__ */ s.jsxs("details", { className: "adv", style: { marginTop: "var(--spx-6)" }, children: [
          /* @__PURE__ */ s.jsx("summary", { children: "关闭个别技能（可选）" }),
          /* @__PURE__ */ s.jsx("div", { className: "skill-chips", children: e.allSkills.map((S) => /* @__PURE__ */ s.jsx(
            "button",
            {
              type: "button",
              "aria-pressed": o.disabledSkills.includes(S) ? "false" : "true",
              onClick: () => v({ disabledSkills: y(o.disabledSkills, S) }),
              children: S
            },
            S
          )) })
        ] })
      ] })),
      g(3, "安全与审批", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("label", { children: [
          "权限（它能做什么）",
          /* @__PURE__ */ s.jsx(
            te,
            {
              id: "fPermProfile",
              value: o.permProfile,
              onValueChange: (S) => v({ permProfile: S }),
              "aria-label": "权限档位",
              children: [
                "安全默认",
                "只读与拟稿",
                "开发工程师",
                "运营执行",
                "全部开放（权限范围；保留边界审批不变）"
              ].map((S) => /* @__PURE__ */ s.jsx("option", { value: S, children: S }, S))
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "审批（做之前要不要等你批准）",
          /* @__PURE__ */ s.jsx(
            te,
            {
              id: "fApproval",
              value: o.approval,
              onValueChange: (S) => v({ approval: S }),
              "aria-label": "审批档位",
              children: e.approvalOptions.map((S) => /* @__PURE__ */ s.jsx("option", { value: S, children: S }, S))
            }
          )
        ] }),
        /* @__PURE__ */ s.jsx("div", { className: "mh-note", id: "approvalHint", children: WP(o.approval, e.live) })
      ] })),
      g(4, "协作与通知", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("label", { children: "协作名单" }),
        /* @__PURE__ */ s.jsx("div", { className: "skill-chips", id: "fCollab", children: e.peers.filter((S) => S.id !== t.id).length ? e.peers.filter((S) => S.id !== t.id).map((S) => /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.collaborators.includes(S.id) ? "true" : "false",
            onClick: () => v({ collaborators: y(o.collaborators, S.id) }),
            children: S.name
          },
          S.id
        )) : /* @__PURE__ */ s.jsx("span", { className: "field-hint", children: "还没有其他员工，创建同事后可在这里勾选。" }) }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "协作范围（只同空间，禁跨空间）",
          /* @__PURE__ */ s.jsxs(
            te,
            {
              id: "fCollabScope",
              value: o.collabScope,
              onValueChange: (S) => v({ collabScope: S }),
              "aria-label": "协作范围",
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "same_space", children: "同空间员工可协作" }),
                /* @__PURE__ */ s.jsx("option", { value: "selected", children: "只与指定员工协作" }),
                /* @__PURE__ */ s.jsx("option", { value: "none", children: "不协作" })
              ]
            }
          )
        ] })
      ] })),
      g(5, "预算与限制", /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("label", { children: [
          "月 Token 软上限（只提醒不中断，留空不设）",
          /* @__PURE__ */ s.jsx(
            "input",
            {
              id: "fMonthlyToken",
              type: "number",
              min: "0",
              value: o.monthlyToken,
              placeholder: "例如 1000000",
              onChange: (S) => v({ monthlyToken: S.target.value })
            }
          )
        ] }),
        /* @__PURE__ */ s.jsx("div", { className: "mh-note", children: "配置生效：保存即落库，新消息/新任务起生效；运行中任务不热更新，按启动时配置跑完。" }),
        /* @__PURE__ */ s.jsx("label", { children: "通知方式" }),
        /* @__PURE__ */ s.jsx("div", { className: "skill-chips", id: "fNotify", children: [
          ["completed", "任务完成"],
          ["blocked", "受阻等待"],
          ["awaiting_approval", "等待审批"],
          ["budget_alert", "预算提醒"]
        ].map(([S, M]) => /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            "aria-pressed": o.notifyEvents.includes(S) ? "true" : "false",
            onClick: () => v({ notifyEvents: y(o.notifyEvents, S) }),
            children: M
          },
          S
        )) }),
        /* @__PURE__ */ s.jsxs("label", { children: [
          "预算提醒（每月，只提醒不暂停）",
          /* @__PURE__ */ s.jsxs(
            te,
            {
              id: "fBudgetAlert",
              value: o.budgetAlert,
              onValueChange: (S) => v({ budgetAlert: S }),
              "aria-label": "预算提醒",
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "", children: "跟随用量区全局阈值" }),
                /* @__PURE__ */ s.jsx("option", { value: "0", children: "不提醒" }),
                /* @__PURE__ */ s.jsx("option", { value: "5", children: "$5" }),
                /* @__PURE__ */ s.jsx("option", { value: "10", children: "$10" }),
                /* @__PURE__ */ s.jsx("option", { value: "20", children: "$20" }),
                /* @__PURE__ */ s.jsx("option", { value: "50", children: "$50" }),
                /* @__PURE__ */ s.jsx("option", { value: "100", children: "$100" })
              ]
            }
          )
        ] })
      ] }))
    ] }),
    /* @__PURE__ */ s.jsx("div", { className: "safenote", children: "付款 / 购买 / 合同 / API Key 始终需你确认。" }),
    /* @__PURE__ */ s.jsxs("div", { className: "danger-zone", children: [
      /* @__PURE__ */ s.jsx("div", { className: "dz-title", children: "危险操作" }),
      /* @__PURE__ */ s.jsx("div", { className: "dz-note", children: "归档保留记录、可恢复查看；删除会移除该员工及其聊天记录，操作前会再次确认。" }),
      /* @__PURE__ */ s.jsxs("div", { className: "dz-btns", children: [
        /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => e.onArchive(), children: "归档员工" }),
        /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => e.onDelete(), children: "删除员工" })
      ] })
    ] }),
    l && /* @__PURE__ */ s.jsx("p", { className: "err", role: "alert", children: l }),
    /* @__PURE__ */ s.jsxs("div", { className: "modal-foot", children: [
      /* @__PURE__ */ s.jsx("button", { type: "button", className: "btn-g", onClick: r, children: "取消" }),
      /* @__PURE__ */ s.jsx(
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
function ZP({ bridge: e, initialMode: t }) {
  const [n, r] = p.useState(e.data), [o, i] = p.useState(t);
  return o === "edit" ? /* @__PURE__ */ s.jsx(
    QP,
    {
      bridge: e,
      data: n,
      onSaved: (l) => {
        r(l), i("view");
      },
      onCancel: () => i("view")
    }
  ) : /* @__PURE__ */ s.jsx(XP, { bridge: e, data: n, onEdit: () => i("edit") });
}
function gD(e, t, n) {
  const r = On(e);
  return r.render(/* @__PURE__ */ s.jsx(ZP, { bridge: t, initialMode: n })), () => r.unmount();
}
const dc = typeof window < "u" && typeof window.document < "u" && typeof window.document.createElement < "u";
function os(e) {
  const t = Object.prototype.toString.call(e);
  return t === "[object Window]" || // In Electron context the Window object serializes to [object global]
  t === "[object global]";
}
function op(e) {
  return "nodeType" in e;
}
function lt(e) {
  var t, n;
  return e ? os(e) ? e : op(e) && (t = (n = e.ownerDocument) == null ? void 0 : n.defaultView) != null ? t : window : window;
}
function sp(e) {
  const {
    Document: t
  } = lt(e);
  return e instanceof t;
}
function Ii(e) {
  return os(e) ? !1 : e instanceof lt(e).HTMLElement;
}
function LS(e) {
  return e instanceof lt(e).SVGElement;
}
function ss(e) {
  return e ? os(e) ? e.document : op(e) ? sp(e) ? e : Ii(e) || LS(e) ? e.ownerDocument : document : document : document;
}
const Mn = dc ? p.useLayoutEffect : p.useEffect;
function fc(e) {
  const t = p.useRef(e);
  return Mn(() => {
    t.current = e;
  }), p.useCallback(function() {
    for (var n = arguments.length, r = new Array(n), o = 0; o < n; o++)
      r[o] = arguments[o];
    return t.current == null ? void 0 : t.current(...r);
  }, []);
}
function JP() {
  const e = p.useRef(null), t = p.useCallback((r, o) => {
    e.current = setInterval(r, o);
  }, []), n = p.useCallback(() => {
    e.current !== null && (clearInterval(e.current), e.current = null);
  }, []);
  return [t, n];
}
function vi(e, t) {
  t === void 0 && (t = [e]);
  const n = p.useRef(e);
  return Mn(() => {
    n.current !== e && (n.current = e);
  }, t), n;
}
function Ti(e, t) {
  const n = p.useRef();
  return p.useMemo(
    () => {
      const r = e(n.current);
      return n.current = r, r;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
function Sa(e) {
  const t = fc(e), n = p.useRef(null), r = p.useCallback(
    (o) => {
      o !== n.current && (t == null || t(o, n.current)), n.current = o;
    },
    //eslint-disable-next-line
    []
  );
  return [n, r];
}
function ja(e) {
  const t = p.useRef();
  return p.useEffect(() => {
    t.current = e;
  }, [e]), t.current;
}
let yu = {};
function hc(e, t) {
  return p.useMemo(() => {
    if (t)
      return t;
    const n = yu[e] == null ? 0 : yu[e] + 1;
    return yu[e] = n, e + "-" + n;
  }, [e, t]);
}
function zS(e) {
  return function(t) {
    for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
      r[o - 1] = arguments[o];
    return r.reduce((i, l) => {
      const a = Object.entries(l);
      for (const [c, u] of a) {
        const h = i[c];
        h != null && (i[c] = h + e * u);
      }
      return i;
    }, {
      ...t
    });
  };
}
const Oo = /* @__PURE__ */ zS(1), ba = /* @__PURE__ */ zS(-1);
function e_(e) {
  return "clientX" in e && "clientY" in e;
}
function ip(e) {
  if (!e)
    return !1;
  const {
    KeyboardEvent: t
  } = lt(e.target);
  return t && e instanceof t;
}
function t_(e) {
  if (!e)
    return !1;
  const {
    TouchEvent: t
  } = lt(e.target);
  return t && e instanceof t;
}
function Ca(e) {
  if (t_(e)) {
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
  return e_(e) ? {
    x: e.clientX,
    y: e.clientY
  } : null;
}
const xi = /* @__PURE__ */ Object.freeze({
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
        return [xi.Translate.toString(e), xi.Scale.toString(e)].join(" ");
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
}), kg = "a,frame,iframe,input:not([type=hidden]):not(:disabled),select:not(:disabled),textarea:not(:disabled),button:not(:disabled),*[tabindex]";
function n_(e) {
  return e.matches(kg) ? e : e.querySelector(kg);
}
const r_ = {
  display: "none"
};
function o_(e) {
  let {
    id: t,
    value: n
  } = e;
  return Q.createElement("div", {
    id: t,
    style: r_
  }, n);
}
function s_(e) {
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
function i_() {
  const [e, t] = p.useState("");
  return {
    announce: p.useCallback((r) => {
      r != null && t(r);
    }, []),
    announcement: e
  };
}
const $S = /* @__PURE__ */ p.createContext(null);
function l_(e) {
  const t = p.useContext($S);
  p.useEffect(() => {
    if (!t)
      throw new Error("useDndMonitor must be used within a children of <DndContext>");
    return t(e);
  }, [e, t]);
}
function a_() {
  const [e] = p.useState(() => /* @__PURE__ */ new Set()), t = p.useCallback((r) => (e.add(r), () => e.delete(r)), [e]);
  return [p.useCallback((r) => {
    let {
      type: o,
      event: i
    } = r;
    e.forEach((l) => {
      var a;
      return (a = l[o]) == null ? void 0 : a.call(l, i);
    });
  }, [e]), t];
}
const c_ = {
  draggable: `
    To pick up a draggable item, press the space bar.
    While dragging, use the arrow keys to move the item.
    Press space again to drop the item in its new position, or press escape to cancel.
  `
}, u_ = {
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
function d_(e) {
  let {
    announcements: t = u_,
    container: n,
    hiddenTextDescribedById: r,
    screenReaderInstructions: o = c_
  } = e;
  const {
    announce: i,
    announcement: l
  } = i_(), a = hc("DndLiveRegion"), [c, u] = p.useState(!1);
  if (p.useEffect(() => {
    u(!0);
  }, []), l_(p.useMemo(() => ({
    onDragStart(f) {
      let {
        active: m
      } = f;
      i(t.onDragStart({
        active: m
      }));
    },
    onDragMove(f) {
      let {
        active: m,
        over: d
      } = f;
      t.onDragMove && i(t.onDragMove({
        active: m,
        over: d
      }));
    },
    onDragOver(f) {
      let {
        active: m,
        over: d
      } = f;
      i(t.onDragOver({
        active: m,
        over: d
      }));
    },
    onDragEnd(f) {
      let {
        active: m,
        over: d
      } = f;
      i(t.onDragEnd({
        active: m,
        over: d
      }));
    },
    onDragCancel(f) {
      let {
        active: m,
        over: d
      } = f;
      i(t.onDragCancel({
        active: m,
        over: d
      }));
    }
  }), [i, t])), !c)
    return null;
  const h = Q.createElement(Q.Fragment, null, Q.createElement(o_, {
    id: r,
    value: o.draggable
  }), Q.createElement(s_, {
    id: a,
    announcement: l
  }));
  return n ? Mt.createPortal(h, n) : h;
}
var Fe;
(function(e) {
  e.DragStart = "dragStart", e.DragMove = "dragMove", e.DragEnd = "dragEnd", e.DragCancel = "dragCancel", e.DragOver = "dragOver", e.RegisterDroppable = "registerDroppable", e.SetDroppableDisabled = "setDroppableDisabled", e.UnregisterDroppable = "unregisterDroppable";
})(Fe || (Fe = {}));
function ka() {
}
function Eg(e, t) {
  return p.useMemo(
    () => ({
      sensor: e,
      options: t ?? {}
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e, t]
  );
}
function f_() {
  for (var e = arguments.length, t = new Array(e), n = 0; n < e; n++)
    t[n] = arguments[n];
  return p.useMemo(
    () => [...t].filter((r) => r != null),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [...t]
  );
}
const en = /* @__PURE__ */ Object.freeze({
  x: 0,
  y: 0
});
function h_(e, t) {
  return Math.sqrt(Math.pow(e.x - t.x, 2) + Math.pow(e.y - t.y, 2));
}
function p_(e, t) {
  const n = Ca(e);
  if (!n)
    return "0 0";
  const r = {
    x: (n.x - t.left) / t.width * 100,
    y: (n.y - t.top) / t.height * 100
  };
  return r.x + "% " + r.y + "%";
}
function m_(e, t) {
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
function g_(e, t) {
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
function v_(e) {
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
function x_(e, t) {
  if (!e || e.length === 0)
    return null;
  const [n] = e;
  return n[t];
}
function y_(e, t) {
  const n = Math.max(t.top, e.top), r = Math.max(t.left, e.left), o = Math.min(t.left + t.width, e.left + e.width), i = Math.min(t.top + t.height, e.top + e.height), l = o - r, a = i - n;
  if (r < o && n < i) {
    const c = t.width * t.height, u = e.width * e.height, h = l * a, f = h / (c + u - h);
    return Number(f.toFixed(4));
  }
  return 0;
}
const VS = (e) => {
  let {
    collisionRect: t,
    droppableRects: n,
    droppableContainers: r
  } = e;
  const o = [];
  for (const i of r) {
    const {
      id: l
    } = i, a = n.get(l);
    if (a) {
      const c = y_(a, t);
      c > 0 && o.push({
        id: l,
        data: {
          droppableContainer: i,
          value: c
        }
      });
    }
  }
  return o.sort(g_);
};
function w_(e, t) {
  const {
    top: n,
    left: r,
    bottom: o,
    right: i
  } = t;
  return n <= e.y && e.y <= o && r <= e.x && e.x <= i;
}
const S_ = (e) => {
  let {
    droppableContainers: t,
    droppableRects: n,
    pointerCoordinates: r
  } = e;
  if (!r)
    return [];
  const o = [];
  for (const i of t) {
    const {
      id: l
    } = i, a = n.get(l);
    if (a && w_(r, a)) {
      const u = v_(a).reduce((f, m) => f + h_(r, m), 0), h = Number((u / 4).toFixed(4));
      o.push({
        id: l,
        data: {
          droppableContainer: i,
          value: h
        }
      });
    }
  }
  return o.sort(m_);
};
function j_(e, t, n) {
  return {
    ...e,
    scaleX: t && n ? t.width / n.width : 1,
    scaleY: t && n ? t.height / n.height : 1
  };
}
function BS(e, t) {
  return e && t ? {
    x: e.left - t.left,
    y: e.top - t.top
  } : en;
}
function b_(e) {
  return function(n) {
    for (var r = arguments.length, o = new Array(r > 1 ? r - 1 : 0), i = 1; i < r; i++)
      o[i - 1] = arguments[i];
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
const C_ = /* @__PURE__ */ b_(1);
function WS(e) {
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
function k_(e, t, n) {
  const r = WS(t);
  if (!r)
    return e;
  const {
    scaleX: o,
    scaleY: i,
    x: l,
    y: a
  } = r, c = e.left - l - (1 - o) * parseFloat(n), u = e.top - a - (1 - i) * parseFloat(n.slice(n.indexOf(" ") + 1)), h = o ? e.width / o : e.width, f = i ? e.height / i : e.height;
  return {
    width: h,
    height: f,
    top: u,
    right: c + h,
    bottom: u + f,
    left: c
  };
}
const E_ = {
  ignoreTransform: !1
};
function Di(e, t) {
  t === void 0 && (t = E_);
  let n = e.getBoundingClientRect();
  if (t.ignoreTransform) {
    const {
      transform: u,
      transformOrigin: h
    } = lt(e).getComputedStyle(e);
    u && (n = k_(n, u, h));
  }
  const {
    top: r,
    left: o,
    width: i,
    height: l,
    bottom: a,
    right: c
  } = n;
  return {
    top: r,
    left: o,
    width: i,
    height: l,
    bottom: a,
    right: c
  };
}
function Ng(e) {
  return Di(e, {
    ignoreTransform: !0
  });
}
function N_(e) {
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
function R_(e, t) {
  return t === void 0 && (t = lt(e).getComputedStyle(e)), t.position === "fixed";
}
function P_(e, t) {
  t === void 0 && (t = lt(e).getComputedStyle(e));
  const n = /(auto|scroll|overlay)/;
  return ["overflow", "overflowX", "overflowY"].some((o) => {
    const i = t[o];
    return typeof i == "string" ? n.test(i) : !1;
  });
}
function lp(e, t) {
  const n = [];
  function r(o) {
    if (t != null && n.length >= t || !o)
      return n;
    if (sp(o) && o.scrollingElement != null && !n.includes(o.scrollingElement))
      return n.push(o.scrollingElement), n;
    if (!Ii(o) || LS(o) || n.includes(o))
      return n;
    const i = lt(e).getComputedStyle(o);
    return o !== e && P_(o, i) && n.push(o), R_(o, i) ? n : r(o.parentNode);
  }
  return e ? r(e) : n;
}
function HS(e) {
  const [t] = lp(e, 1);
  return t ?? null;
}
function wu(e) {
  return !dc || !e ? null : os(e) ? e : op(e) ? sp(e) || e === ss(e).scrollingElement ? window : Ii(e) ? e : null : null;
}
function US(e) {
  return os(e) ? e.scrollX : e.scrollLeft;
}
function GS(e) {
  return os(e) ? e.scrollY : e.scrollTop;
}
function ff(e) {
  return {
    x: US(e),
    y: GS(e)
  };
}
var Ve;
(function(e) {
  e[e.Forward = 1] = "Forward", e[e.Backward = -1] = "Backward";
})(Ve || (Ve = {}));
function KS(e) {
  return !dc || !e ? !1 : e === document.scrollingElement;
}
function XS(e) {
  const t = {
    x: 0,
    y: 0
  }, n = KS(e) ? {
    height: window.innerHeight,
    width: window.innerWidth
  } : {
    height: e.clientHeight,
    width: e.clientWidth
  }, r = {
    x: e.scrollWidth - n.width,
    y: e.scrollHeight - n.height
  }, o = e.scrollTop <= t.y, i = e.scrollLeft <= t.x, l = e.scrollTop >= r.y, a = e.scrollLeft >= r.x;
  return {
    isTop: o,
    isLeft: i,
    isBottom: l,
    isRight: a,
    maxScroll: r,
    minScroll: t
  };
}
const __ = {
  x: 0.2,
  y: 0.2
};
function I_(e, t, n, r, o) {
  let {
    top: i,
    left: l,
    right: a,
    bottom: c
  } = n;
  r === void 0 && (r = 10), o === void 0 && (o = __);
  const {
    isTop: u,
    isBottom: h,
    isLeft: f,
    isRight: m
  } = XS(e), d = {
    x: 0,
    y: 0
  }, v = {
    x: 0,
    y: 0
  }, y = {
    height: t.height * o.y,
    width: t.width * o.x
  };
  return !u && i <= t.top + y.height ? (d.y = Ve.Backward, v.y = r * Math.abs((t.top + y.height - i) / y.height)) : !h && c >= t.bottom - y.height && (d.y = Ve.Forward, v.y = r * Math.abs((t.bottom - y.height - c) / y.height)), !m && a >= t.right - y.width ? (d.x = Ve.Forward, v.x = r * Math.abs((t.right - y.width - a) / y.width)) : !f && l <= t.left + y.width && (d.x = Ve.Backward, v.x = r * Math.abs((t.left + y.width - l) / y.width)), {
    direction: d,
    speed: v
  };
}
function T_(e) {
  if (e === document.scrollingElement) {
    const {
      innerWidth: i,
      innerHeight: l
    } = window;
    return {
      top: 0,
      left: 0,
      right: i,
      bottom: l,
      width: i,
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
function YS(e) {
  return e.reduce((t, n) => Oo(t, ff(n)), en);
}
function D_(e) {
  return e.reduce((t, n) => t + US(n), 0);
}
function M_(e) {
  return e.reduce((t, n) => t + GS(n), 0);
}
function qS(e, t) {
  if (t === void 0 && (t = Di), !e)
    return;
  const {
    top: n,
    left: r,
    bottom: o,
    right: i
  } = t(e);
  HS(e) && (o <= 0 || i <= 0 || n >= window.innerHeight || r >= window.innerWidth) && e.scrollIntoView({
    block: "center",
    inline: "center"
  });
}
const F_ = [["x", ["left", "right"], D_], ["y", ["top", "bottom"], M_]];
class ap {
  constructor(t, n) {
    this.rect = void 0, this.width = void 0, this.height = void 0, this.top = void 0, this.bottom = void 0, this.right = void 0, this.left = void 0;
    const r = lp(n), o = YS(r);
    this.rect = {
      ...t
    }, this.width = t.width, this.height = t.height;
    for (const [i, l, a] of F_)
      for (const c of l)
        Object.defineProperty(this, c, {
          get: () => {
            const u = a(r), h = o[i] - u;
            return this.rect[c] + h;
          },
          enumerable: !0
        });
    Object.defineProperty(this, "rect", {
      enumerable: !1
    });
  }
}
class Hs {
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
function A_(e) {
  const {
    EventTarget: t
  } = lt(e);
  return e instanceof t ? e : ss(e);
}
function Su(e, t) {
  const n = Math.abs(e.x), r = Math.abs(e.y);
  return typeof t == "number" ? Math.sqrt(n ** 2 + r ** 2) > t : "x" in t && "y" in t ? n > t.x && r > t.y : "x" in t ? n > t.x : "y" in t ? r > t.y : !1;
}
var Pt;
(function(e) {
  e.Click = "click", e.DragStart = "dragstart", e.Keydown = "keydown", e.ContextMenu = "contextmenu", e.Resize = "resize", e.SelectionChange = "selectionchange", e.VisibilityChange = "visibilitychange";
})(Pt || (Pt = {}));
function Rg(e) {
  e.preventDefault();
}
function O_(e) {
  e.stopPropagation();
}
var ge;
(function(e) {
  e.Space = "Space", e.Down = "ArrowDown", e.Right = "ArrowRight", e.Left = "ArrowLeft", e.Up = "ArrowUp", e.Esc = "Escape", e.Enter = "Enter", e.Tab = "Tab";
})(ge || (ge = {}));
const QS = {
  start: [ge.Space, ge.Enter],
  cancel: [ge.Esc],
  end: [ge.Space, ge.Enter, ge.Tab]
}, L_ = (e, t) => {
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
class cp {
  constructor(t) {
    this.props = void 0, this.autoScrollEnabled = !1, this.referenceCoordinates = void 0, this.listeners = void 0, this.windowListeners = void 0, this.props = t;
    const {
      event: {
        target: n
      }
    } = t;
    this.props = t, this.listeners = new Hs(ss(n)), this.windowListeners = new Hs(lt(n)), this.handleKeyDown = this.handleKeyDown.bind(this), this.handleCancel = this.handleCancel.bind(this), this.attach();
  }
  attach() {
    this.handleStart(), this.windowListeners.add(Pt.Resize, this.handleCancel), this.windowListeners.add(Pt.VisibilityChange, this.handleCancel), setTimeout(() => this.listeners.add(Pt.Keydown, this.handleKeyDown));
  }
  handleStart() {
    const {
      activeNode: t,
      onStart: n
    } = this.props, r = t.node.current;
    r && qS(r), n(en);
  }
  handleKeyDown(t) {
    if (ip(t)) {
      const {
        active: n,
        context: r,
        options: o
      } = this.props, {
        keyboardCodes: i = QS,
        coordinateGetter: l = L_,
        scrollBehavior: a = "smooth"
      } = o, {
        code: c
      } = t;
      if (i.end.includes(c)) {
        this.handleEnd(t);
        return;
      }
      if (i.cancel.includes(c)) {
        this.handleCancel(t);
        return;
      }
      const {
        collisionRect: u
      } = r.current, h = u ? {
        x: u.left,
        y: u.top
      } : en;
      this.referenceCoordinates || (this.referenceCoordinates = h);
      const f = l(t, {
        active: n,
        context: r.current,
        currentCoordinates: h
      });
      if (f) {
        const m = ba(f, h), d = {
          x: 0,
          y: 0
        }, {
          scrollableAncestors: v
        } = r.current;
        for (const y of v) {
          const j = t.code, {
            isTop: x,
            isRight: g,
            isLeft: w,
            isBottom: b,
            maxScroll: C,
            minScroll: E
          } = XS(y), k = T_(y), S = {
            x: Math.min(j === ge.Right ? k.right - k.width / 2 : k.right, Math.max(j === ge.Right ? k.left : k.left + k.width / 2, f.x)),
            y: Math.min(j === ge.Down ? k.bottom - k.height / 2 : k.bottom, Math.max(j === ge.Down ? k.top : k.top + k.height / 2, f.y))
          }, M = j === ge.Right && !g || j === ge.Left && !w, R = j === ge.Down && !b || j === ge.Up && !x;
          if (M && S.x !== f.x) {
            const D = y.scrollLeft + m.x, z = j === ge.Right && D <= C.x || j === ge.Left && D >= E.x;
            if (z && !m.y) {
              y.scrollTo({
                left: D,
                behavior: a
              });
              return;
            }
            z ? d.x = y.scrollLeft - D : d.x = j === ge.Right ? y.scrollLeft - C.x : y.scrollLeft - E.x, d.x && y.scrollBy({
              left: -d.x,
              behavior: a
            });
            break;
          } else if (R && S.y !== f.y) {
            const D = y.scrollTop + m.y, z = j === ge.Down && D <= C.y || j === ge.Up && D >= E.y;
            if (z && !m.x) {
              y.scrollTo({
                top: D,
                behavior: a
              });
              return;
            }
            z ? d.y = y.scrollTop - D : d.y = j === ge.Down ? y.scrollTop - C.y : y.scrollTop - E.y, d.y && y.scrollBy({
              top: -d.y,
              behavior: a
            });
            break;
          }
        }
        this.handleMove(t, Oo(ba(f, this.referenceCoordinates), d));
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
cp.activators = [{
  eventName: "onKeyDown",
  handler: (e, t, n) => {
    let {
      keyboardCodes: r = QS,
      onActivation: o
    } = t, {
      active: i
    } = n;
    const {
      code: l
    } = e.nativeEvent;
    if (r.start.includes(l)) {
      const a = i.activatorNode.current;
      return a && e.target !== a ? !1 : (e.preventDefault(), o == null || o({
        event: e.nativeEvent
      }), !0);
    }
    return !1;
  }
}];
function Pg(e) {
  return !!(e && "distance" in e);
}
function _g(e) {
  return !!(e && "delay" in e);
}
class up {
  constructor(t, n, r) {
    var o;
    r === void 0 && (r = A_(t.event.target)), this.props = void 0, this.events = void 0, this.autoScrollEnabled = !0, this.document = void 0, this.activated = !1, this.initialCoordinates = void 0, this.timeoutId = null, this.listeners = void 0, this.documentListeners = void 0, this.windowListeners = void 0, this.props = t, this.events = n;
    const {
      event: i
    } = t, {
      target: l
    } = i;
    this.props = t, this.events = n, this.document = ss(l), this.documentListeners = new Hs(this.document), this.listeners = new Hs(r), this.windowListeners = new Hs(lt(l)), this.initialCoordinates = (o = Ca(i)) != null ? o : en, this.handleStart = this.handleStart.bind(this), this.handleMove = this.handleMove.bind(this), this.handleEnd = this.handleEnd.bind(this), this.handleCancel = this.handleCancel.bind(this), this.handleKeydown = this.handleKeydown.bind(this), this.removeTextSelection = this.removeTextSelection.bind(this), this.attach();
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
    }), this.listeners.add(t.end.name, this.handleEnd), t.cancel && this.listeners.add(t.cancel.name, this.handleCancel), this.windowListeners.add(Pt.Resize, this.handleCancel), this.windowListeners.add(Pt.DragStart, Rg), this.windowListeners.add(Pt.VisibilityChange, this.handleCancel), this.windowListeners.add(Pt.ContextMenu, Rg), this.documentListeners.add(Pt.Keydown, this.handleKeydown), n) {
      if (r != null && r({
        event: this.props.event,
        activeNode: this.props.activeNode,
        options: this.props.options
      }))
        return this.handleStart();
      if (_g(n)) {
        this.timeoutId = setTimeout(this.handleStart, n.delay), this.handlePending(n);
        return;
      }
      if (Pg(n)) {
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
    t && (this.activated = !0, this.documentListeners.add(Pt.Click, O_, {
      capture: !0
    }), this.removeTextSelection(), this.documentListeners.add(Pt.SelectionChange, this.removeTextSelection), n(t));
  }
  handleMove(t) {
    var n;
    const {
      activated: r,
      initialCoordinates: o,
      props: i
    } = this, {
      onMove: l,
      options: {
        activationConstraint: a
      }
    } = i;
    if (!o)
      return;
    const c = (n = Ca(t)) != null ? n : en, u = ba(o, c);
    if (!r && a) {
      if (Pg(a)) {
        if (a.tolerance != null && Su(u, a.tolerance))
          return this.handleCancel();
        if (Su(u, a.distance))
          return this.handleStart();
      }
      if (_g(a) && Su(u, a.tolerance))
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
const z_ = {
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
class dp extends up {
  constructor(t) {
    const {
      event: n
    } = t, r = ss(n.target);
    super(t, z_, r);
  }
}
dp.activators = [{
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
const $_ = {
  move: {
    name: "mousemove"
  },
  end: {
    name: "mouseup"
  }
};
var hf;
(function(e) {
  e[e.RightClick = 2] = "RightClick";
})(hf || (hf = {}));
class V_ extends up {
  constructor(t) {
    super(t, $_, ss(t.event.target));
  }
}
V_.activators = [{
  eventName: "onMouseDown",
  handler: (e, t) => {
    let {
      nativeEvent: n
    } = e, {
      onActivation: r
    } = t;
    return n.button === hf.RightClick ? !1 : (r == null || r({
      event: n
    }), !0);
  }
}];
const ju = {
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
class B_ extends up {
  constructor(t) {
    super(t, ju);
  }
  static setup() {
    return window.addEventListener(ju.move.name, t, {
      capture: !1,
      passive: !1
    }), function() {
      window.removeEventListener(ju.move.name, t);
    };
    function t() {
    }
  }
}
B_.activators = [{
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
var Us;
(function(e) {
  e[e.Pointer = 0] = "Pointer", e[e.DraggableRect = 1] = "DraggableRect";
})(Us || (Us = {}));
var Ea;
(function(e) {
  e[e.TreeOrder = 0] = "TreeOrder", e[e.ReversedTreeOrder = 1] = "ReversedTreeOrder";
})(Ea || (Ea = {}));
function W_(e) {
  let {
    acceleration: t,
    activator: n = Us.Pointer,
    canScroll: r,
    draggingRect: o,
    enabled: i,
    interval: l = 5,
    order: a = Ea.TreeOrder,
    pointerCoordinates: c,
    scrollableAncestors: u,
    scrollableAncestorRects: h,
    delta: f,
    threshold: m
  } = e;
  const d = U_({
    delta: f,
    disabled: !i
  }), [v, y] = JP(), j = p.useRef({
    x: 0,
    y: 0
  }), x = p.useRef({
    x: 0,
    y: 0
  }), g = p.useMemo(() => {
    switch (n) {
      case Us.Pointer:
        return c ? {
          top: c.y,
          bottom: c.y,
          left: c.x,
          right: c.x
        } : null;
      case Us.DraggableRect:
        return o;
    }
  }, [n, o, c]), w = p.useRef(null), b = p.useCallback(() => {
    const E = w.current;
    if (!E)
      return;
    const k = j.current.x * x.current.x, S = j.current.y * x.current.y;
    E.scrollBy(k, S);
  }, []), C = p.useMemo(() => a === Ea.TreeOrder ? [...u].reverse() : u, [a, u]);
  p.useEffect(
    () => {
      if (!i || !u.length || !g) {
        y();
        return;
      }
      for (const E of C) {
        if ((r == null ? void 0 : r(E)) === !1)
          continue;
        const k = u.indexOf(E), S = h[k];
        if (!S)
          continue;
        const {
          direction: M,
          speed: R
        } = I_(E, S, g, t, m);
        for (const D of ["x", "y"])
          d[D][M[D]] || (R[D] = 0, M[D] = 0);
        if (R.x > 0 || R.y > 0) {
          y(), w.current = E, v(b, l), j.current = R, x.current = M;
          return;
        }
      }
      j.current = {
        x: 0,
        y: 0
      }, x.current = {
        x: 0,
        y: 0
      }, y();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [
      t,
      b,
      r,
      y,
      i,
      l,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(g),
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(d),
      v,
      u,
      C,
      h,
      // eslint-disable-next-line react-hooks/exhaustive-deps
      JSON.stringify(m)
    ]
  );
}
const H_ = {
  x: {
    [Ve.Backward]: !1,
    [Ve.Forward]: !1
  },
  y: {
    [Ve.Backward]: !1,
    [Ve.Forward]: !1
  }
};
function U_(e) {
  let {
    delta: t,
    disabled: n
  } = e;
  const r = ja(t);
  return Ti((o) => {
    if (n || !r || !o)
      return H_;
    const i = {
      x: Math.sign(t.x - r.x),
      y: Math.sign(t.y - r.y)
    };
    return {
      x: {
        [Ve.Backward]: o.x[Ve.Backward] || i.x === -1,
        [Ve.Forward]: o.x[Ve.Forward] || i.x === 1
      },
      y: {
        [Ve.Backward]: o.y[Ve.Backward] || i.y === -1,
        [Ve.Forward]: o.y[Ve.Forward] || i.y === 1
      }
    };
  }, [n, t, r]);
}
function G_(e, t) {
  const n = t != null ? e.get(t) : void 0, r = n ? n.node.current : null;
  return Ti((o) => {
    var i;
    return t == null ? null : (i = r ?? o) != null ? i : null;
  }, [r, t]);
}
function K_(e, t) {
  return p.useMemo(() => e.reduce((n, r) => {
    const {
      sensor: o
    } = r, i = o.activators.map((l) => ({
      eventName: l.eventName,
      handler: t(l.handler, r)
    }));
    return [...n, ...i];
  }, []), [e, t]);
}
var yi;
(function(e) {
  e[e.Always = 0] = "Always", e[e.BeforeDragging = 1] = "BeforeDragging", e[e.WhileDragging = 2] = "WhileDragging";
})(yi || (yi = {}));
var pf;
(function(e) {
  e.Optimized = "optimized";
})(pf || (pf = {}));
const Ig = /* @__PURE__ */ new Map();
function X_(e, t) {
  let {
    dragging: n,
    dependencies: r,
    config: o
  } = t;
  const [i, l] = p.useState(null), {
    frequency: a,
    measure: c,
    strategy: u
  } = o, h = p.useRef(e), f = j(), m = vi(f), d = p.useCallback(function(x) {
    x === void 0 && (x = []), !m.current && l((g) => g === null ? x : g.concat(x.filter((w) => !g.includes(w))));
  }, [m]), v = p.useRef(null), y = Ti((x) => {
    if (f && !n)
      return Ig;
    if (!x || x === Ig || h.current !== e || i != null) {
      const g = /* @__PURE__ */ new Map();
      for (let w of e) {
        if (!w)
          continue;
        if (i && i.length > 0 && !i.includes(w.id) && w.rect.current) {
          g.set(w.id, w.rect.current);
          continue;
        }
        const b = w.node.current, C = b ? new ap(c(b), b) : null;
        w.rect.current = C, C && g.set(w.id, C);
      }
      return g;
    }
    return x;
  }, [e, i, n, f, c]);
  return p.useEffect(() => {
    h.current = e;
  }, [e]), p.useEffect(
    () => {
      f || d();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n, f]
  ), p.useEffect(
    () => {
      i && i.length > 0 && l(null);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [JSON.stringify(i)]
  ), p.useEffect(
    () => {
      f || typeof a != "number" || v.current !== null || (v.current = setTimeout(() => {
        d(), v.current = null;
      }, a));
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [a, f, d, ...r]
  ), {
    droppableRects: y,
    measureDroppableContainers: d,
    measuringScheduled: i != null
  };
  function j() {
    switch (u) {
      case yi.Always:
        return !1;
      case yi.BeforeDragging:
        return n;
      default:
        return !n;
    }
  }
}
function fp(e, t) {
  return Ti((n) => e ? n || (typeof t == "function" ? t(e) : e) : null, [t, e]);
}
function Y_(e, t) {
  return fp(e, t);
}
function q_(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = fc(t), o = p.useMemo(() => {
    if (n || typeof window > "u" || typeof window.MutationObserver > "u")
      return;
    const {
      MutationObserver: i
    } = window;
    return new i(r);
  }, [r, n]);
  return p.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function pc(e) {
  let {
    callback: t,
    disabled: n
  } = e;
  const r = fc(t), o = p.useMemo(
    () => {
      if (n || typeof window > "u" || typeof window.ResizeObserver > "u")
        return;
      const {
        ResizeObserver: i
      } = window;
      return new i(r);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [n]
  );
  return p.useEffect(() => () => o == null ? void 0 : o.disconnect(), [o]), o;
}
function Q_(e) {
  return new ap(Di(e), e);
}
function Tg(e, t, n) {
  t === void 0 && (t = Q_);
  const [r, o] = p.useState(null);
  function i() {
    o((c) => {
      if (!e)
        return null;
      if (e.isConnected === !1) {
        var u;
        return (u = c ?? n) != null ? u : null;
      }
      const h = t(e);
      return JSON.stringify(c) === JSON.stringify(h) ? c : h;
    });
  }
  const l = q_({
    callback(c) {
      if (e)
        for (const u of c) {
          const {
            type: h,
            target: f
          } = u;
          if (h === "childList" && f instanceof HTMLElement && f.contains(e)) {
            i();
            break;
          }
        }
    }
  }), a = pc({
    callback: i
  });
  return Mn(() => {
    i(), e ? (a == null || a.observe(e), l == null || l.observe(document.body, {
      childList: !0,
      subtree: !0
    })) : (a == null || a.disconnect(), l == null || l.disconnect());
  }, [e]), r;
}
function Z_(e) {
  const t = fp(e);
  return BS(e, t);
}
const Dg = [];
function J_(e) {
  const t = p.useRef(e), n = Ti((r) => e ? r && r !== Dg && e && t.current && e.parentNode === t.current.parentNode ? r : lp(e) : Dg, [e]);
  return p.useEffect(() => {
    t.current = e;
  }, [e]), n;
}
function eI(e) {
  const [t, n] = p.useState(null), r = p.useRef(e), o = p.useCallback((i) => {
    const l = wu(i.target);
    l && n((a) => a ? (a.set(l, ff(l)), new Map(a)) : null);
  }, []);
  return p.useEffect(() => {
    const i = r.current;
    if (e !== i) {
      l(i);
      const a = e.map((c) => {
        const u = wu(c);
        return u ? (u.addEventListener("scroll", o, {
          passive: !0
        }), [u, ff(u)]) : null;
      }).filter((c) => c != null);
      n(a.length ? new Map(a) : null), r.current = e;
    }
    return () => {
      l(e), l(i);
    };
    function l(a) {
      a.forEach((c) => {
        const u = wu(c);
        u == null || u.removeEventListener("scroll", o);
      });
    }
  }, [o, e]), p.useMemo(() => e.length ? t ? Array.from(t.values()).reduce((i, l) => Oo(i, l), en) : YS(e) : en, [e, t]);
}
function Mg(e, t) {
  t === void 0 && (t = []);
  const n = p.useRef(null);
  return p.useEffect(
    () => {
      n.current = null;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    t
  ), p.useEffect(() => {
    const r = e !== en;
    r && !n.current && (n.current = e), !r && n.current && (n.current = null);
  }, [e]), n.current ? ba(e, n.current) : en;
}
function tI(e) {
  p.useEffect(
    () => {
      if (!dc)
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
function nI(e, t) {
  return p.useMemo(() => e.reduce((n, r) => {
    let {
      eventName: o,
      handler: i
    } = r;
    return n[o] = (l) => {
      i(l, t);
    }, n;
  }, {}), [e, t]);
}
function ZS(e) {
  return p.useMemo(() => e ? N_(e) : null, [e]);
}
const Fg = [];
function rI(e, t) {
  t === void 0 && (t = Di);
  const [n] = e, r = ZS(n ? lt(n) : null), [o, i] = p.useState(Fg);
  function l() {
    i(() => e.length ? e.map((c) => KS(c) ? r : new ap(t(c), c)) : Fg);
  }
  const a = pc({
    callback: l
  });
  return Mn(() => {
    a == null || a.disconnect(), l(), e.forEach((c) => a == null ? void 0 : a.observe(c));
  }, [e]), o;
}
function JS(e) {
  if (!e)
    return null;
  if (e.children.length > 1)
    return e;
  const t = e.children[0];
  return Ii(t) ? t : e;
}
function oI(e) {
  let {
    measure: t
  } = e;
  const [n, r] = p.useState(null), o = p.useCallback((u) => {
    for (const {
      target: h
    } of u)
      if (Ii(h)) {
        r((f) => {
          const m = t(h);
          return f ? {
            ...f,
            width: m.width,
            height: m.height
          } : m;
        });
        break;
      }
  }, [t]), i = pc({
    callback: o
  }), l = p.useCallback((u) => {
    const h = JS(u);
    i == null || i.disconnect(), h && (i == null || i.observe(h)), r(h ? t(h) : null);
  }, [t, i]), [a, c] = Sa(l);
  return p.useMemo(() => ({
    nodeRef: a,
    rect: n,
    setRef: c
  }), [n, a, c]);
}
const sI = [{
  sensor: dp,
  options: {}
}, {
  sensor: cp,
  options: {}
}], iI = {
  current: {}
}, Vl = {
  draggable: {
    measure: Ng
  },
  droppable: {
    measure: Ng,
    strategy: yi.WhileDragging,
    frequency: pf.Optimized
  },
  dragOverlay: {
    measure: Di
  }
};
class Gs extends Map {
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
const lI = {
  activatorEvent: null,
  active: null,
  activeNode: null,
  activeNodeRect: null,
  collisions: null,
  containerNodeRect: null,
  draggableNodes: /* @__PURE__ */ new Map(),
  droppableRects: /* @__PURE__ */ new Map(),
  droppableContainers: /* @__PURE__ */ new Gs(),
  over: null,
  dragOverlay: {
    nodeRef: {
      current: null
    },
    rect: null,
    setRef: ka
  },
  scrollableAncestors: [],
  scrollableAncestorRects: [],
  measuringConfiguration: Vl,
  measureDroppableContainers: ka,
  windowRect: null,
  measuringScheduled: !1
}, ej = {
  activatorEvent: null,
  activators: [],
  active: null,
  activeNodeRect: null,
  ariaDescribedById: {
    draggable: ""
  },
  dispatch: ka,
  draggableNodes: /* @__PURE__ */ new Map(),
  over: null,
  measureDroppableContainers: ka
}, Mi = /* @__PURE__ */ p.createContext(ej), tj = /* @__PURE__ */ p.createContext(lI);
function aI() {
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
      containers: new Gs()
    }
  };
}
function cI(e, t) {
  switch (t.type) {
    case Fe.DragStart:
      return {
        ...e,
        draggable: {
          ...e.draggable,
          initialCoordinates: t.initialCoordinates,
          active: t.active
        }
      };
    case Fe.DragMove:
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
    case Fe.DragEnd:
    case Fe.DragCancel:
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
    case Fe.RegisterDroppable: {
      const {
        element: n
      } = t, {
        id: r
      } = n, o = new Gs(e.droppable.containers);
      return o.set(r, n), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: o
        }
      };
    }
    case Fe.SetDroppableDisabled: {
      const {
        id: n,
        key: r,
        disabled: o
      } = t, i = e.droppable.containers.get(n);
      if (!i || r !== i.key)
        return e;
      const l = new Gs(e.droppable.containers);
      return l.set(n, {
        ...i,
        disabled: o
      }), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: l
        }
      };
    }
    case Fe.UnregisterDroppable: {
      const {
        id: n,
        key: r
      } = t, o = e.droppable.containers.get(n);
      if (!o || r !== o.key)
        return e;
      const i = new Gs(e.droppable.containers);
      return i.delete(n), {
        ...e,
        droppable: {
          ...e.droppable,
          containers: i
        }
      };
    }
    default:
      return e;
  }
}
function uI(e) {
  let {
    disabled: t
  } = e;
  const {
    active: n,
    activatorEvent: r,
    draggableNodes: o
  } = p.useContext(Mi), i = ja(r), l = ja(n == null ? void 0 : n.id);
  return p.useEffect(() => {
    if (!t && !r && i && l != null) {
      if (!ip(i) || document.activeElement === i.target)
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
        for (const h of [c.current, u.current]) {
          if (!h)
            continue;
          const f = n_(h);
          if (f) {
            f.focus();
            break;
          }
        }
      });
    }
  }, [r, t, o, l, i]), null;
}
function nj(e, t) {
  let {
    transform: n,
    ...r
  } = t;
  return e != null && e.length ? e.reduce((o, i) => i({
    transform: o,
    ...r
  }), n) : n;
}
function dI(e) {
  return p.useMemo(
    () => ({
      draggable: {
        ...Vl.draggable,
        ...e == null ? void 0 : e.draggable
      },
      droppable: {
        ...Vl.droppable,
        ...e == null ? void 0 : e.droppable
      },
      dragOverlay: {
        ...Vl.dragOverlay,
        ...e == null ? void 0 : e.dragOverlay
      }
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [e == null ? void 0 : e.draggable, e == null ? void 0 : e.droppable, e == null ? void 0 : e.dragOverlay]
  );
}
function fI(e) {
  let {
    activeNode: t,
    measure: n,
    initialRect: r,
    config: o = !0
  } = e;
  const i = p.useRef(!1), {
    x: l,
    y: a
  } = typeof o == "boolean" ? {
    x: o,
    y: o
  } : o;
  Mn(() => {
    if (!l && !a || !t) {
      i.current = !1;
      return;
    }
    if (i.current || !r)
      return;
    const u = t == null ? void 0 : t.node.current;
    if (!u || u.isConnected === !1)
      return;
    const h = n(u), f = BS(h, r);
    if (l || (f.x = 0), a || (f.y = 0), i.current = !0, Math.abs(f.x) > 0 || Math.abs(f.y) > 0) {
      const m = HS(u);
      m && m.scrollBy({
        top: f.y,
        left: f.x
      });
    }
  }, [t, l, a, r, n]);
}
const mc = /* @__PURE__ */ p.createContext({
  ...en,
  scaleX: 1,
  scaleY: 1
});
var qn;
(function(e) {
  e[e.Uninitialized = 0] = "Uninitialized", e[e.Initializing = 1] = "Initializing", e[e.Initialized = 2] = "Initialized";
})(qn || (qn = {}));
const rj = /* @__PURE__ */ p.memo(function(t) {
  var n, r, o, i;
  let {
    id: l,
    accessibility: a,
    autoScroll: c = !0,
    children: u,
    sensors: h = sI,
    collisionDetection: f = VS,
    measuring: m,
    modifiers: d,
    ...v
  } = t;
  const y = p.useReducer(cI, void 0, aI), [j, x] = y, [g, w] = a_(), [b, C] = p.useState(qn.Uninitialized), E = b === qn.Initialized, {
    draggable: {
      active: k,
      nodes: S,
      translate: M
    },
    droppable: {
      containers: R
    }
  } = j, D = k != null ? S.get(k) : null, z = p.useRef({
    initial: null,
    translated: null
  }), P = p.useMemo(() => {
    var Ye;
    return k != null ? {
      id: k,
      // It's possible for the active node to unmount while dragging
      data: (Ye = D == null ? void 0 : D.data) != null ? Ye : iI,
      rect: z
    } : null;
  }, [k, D]), N = p.useRef(null), [_, L] = p.useState(null), [O, T] = p.useState(null), A = vi(v, Object.values(v)), I = hc("DndDescribedBy", l), $ = p.useMemo(() => R.getEnabled(), [R]), F = dI(m), {
    droppableRects: V,
    measureDroppableContainers: K,
    measuringScheduled: H
  } = X_($, {
    dragging: E,
    dependencies: [M.x, M.y],
    config: F.droppable
  }), G = G_(S, k), q = p.useMemo(() => O ? Ca(O) : null, [O]), le = Tj(), oe = Y_(G, F.draggable.measure);
  fI({
    activeNode: k != null ? S.get(k) : null,
    config: le.layoutShiftCompensation,
    initialRect: oe,
    measure: F.draggable.measure
  });
  const me = Tg(G, F.draggable.measure, oe), zn = Tg(G ? G.parentElement : null), Y = p.useRef({
    activatorEvent: null,
    active: null,
    activeNode: G,
    collisionRect: null,
    collisions: null,
    droppableRects: V,
    draggableNodes: S,
    draggingNode: null,
    draggingNodeRect: null,
    droppableContainers: R,
    over: null,
    scrollableAncestors: [],
    scrollAdjustedTranslate: null
  }), ae = R.getNodeFor((n = Y.current.over) == null ? void 0 : n.id), ce = oI({
    measure: F.dragOverlay.measure
  }), re = (r = ce.nodeRef.current) != null ? r : G, ne = E ? (o = ce.rect) != null ? o : me : null, pe = !!(ce.nodeRef.current && ce.rect), yn = Z_(pe ? null : me), oo = ZS(re ? lt(re) : null), zt = J_(E ? ae ?? G : null), $n = rI(zt), kr = nj(d, {
    transform: {
      x: M.x - yn.x,
      y: M.y - yn.y,
      scaleX: 1,
      scaleY: 1
    },
    activatorEvent: O,
    active: P,
    activeNodeRect: me,
    containerNodeRect: zn,
    draggingNodeRect: ne,
    over: Y.current.over,
    overlayNodeRect: ce.rect,
    scrollableAncestors: zt,
    scrollableAncestorRects: $n,
    windowRect: oo
  }), Fi = q ? Oo(q, M) : null, Ai = eI(zt), gc = Mg(Ai), vc = Mg(Ai, [me]), $t = Oo(kr, gc), so = ne ? C_(ne, kr) : null, is = P && so ? f({
    active: P,
    collisionRect: so,
    droppableRects: V,
    droppableContainers: $,
    pointerCoordinates: Fi
  }) : null, mp = x_(is, "id"), [Vn, gp] = p.useState(null), Nj = pe ? kr : Oo(kr, vc), Rj = j_(Nj, (i = Vn == null ? void 0 : Vn.rect) != null ? i : null, me), xc = p.useRef(null), vp = p.useCallback(
    (Ye, gt) => {
      let {
        sensor: vt,
        options: Bn
      } = gt;
      if (N.current == null)
        return;
      const Nt = S.get(N.current);
      if (!Nt)
        return;
      const xt = Ye.nativeEvent, nn = new vt({
        active: N.current,
        activeNode: Nt,
        event: xt,
        options: Bn,
        // Sensors need to be instantiated with refs for arguments that change over time
        // otherwise they are frozen in time with the stale arguments
        context: Y,
        onAbort(He) {
          if (!S.get(He))
            return;
          const {
            onDragAbort: rn
          } = A.current, wn = {
            id: He
          };
          rn == null || rn(wn), g({
            type: "onDragAbort",
            event: wn
          });
        },
        onPending(He, Wn, rn, wn) {
          if (!S.get(He))
            return;
          const {
            onDragPending: as
          } = A.current, Hn = {
            id: He,
            constraint: Wn,
            initialCoordinates: rn,
            offset: wn
          };
          as == null || as(Hn), g({
            type: "onDragPending",
            event: Hn
          });
        },
        onStart(He) {
          const Wn = N.current;
          if (Wn == null)
            return;
          const rn = S.get(Wn);
          if (!rn)
            return;
          const {
            onDragStart: wn
          } = A.current, ls = {
            activatorEvent: xt,
            active: {
              id: Wn,
              data: rn.data,
              rect: z
            }
          };
          Mt.unstable_batchedUpdates(() => {
            wn == null || wn(ls), C(qn.Initializing), x({
              type: Fe.DragStart,
              initialCoordinates: He,
              active: Wn
            }), g({
              type: "onDragStart",
              event: ls
            }), L(xc.current), T(xt);
          });
        },
        onMove(He) {
          x({
            type: Fe.DragMove,
            coordinates: He
          });
        },
        onEnd: io(Fe.DragEnd),
        onCancel: io(Fe.DragCancel)
      });
      xc.current = nn;
      function io(He) {
        return async function() {
          const {
            active: rn,
            collisions: wn,
            over: ls,
            scrollAdjustedTranslate: as
          } = Y.current;
          let Hn = null;
          if (rn && as) {
            const {
              cancelDrop: cs
            } = A.current;
            Hn = {
              activatorEvent: xt,
              active: rn,
              collisions: wn,
              delta: as,
              over: ls
            }, He === Fe.DragEnd && typeof cs == "function" && await Promise.resolve(cs(Hn)) && (He = Fe.DragCancel);
          }
          N.current = null, Mt.unstable_batchedUpdates(() => {
            x({
              type: He
            }), C(qn.Uninitialized), gp(null), L(null), T(null), xc.current = null;
            const cs = He === Fe.DragEnd ? "onDragEnd" : "onDragCancel";
            if (Hn) {
              const yc = A.current[cs];
              yc == null || yc(Hn), g({
                type: cs,
                event: Hn
              });
            }
          });
        };
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [S]
  ), Pj = p.useCallback((Ye, gt) => (vt, Bn) => {
    const Nt = vt.nativeEvent, xt = S.get(Bn);
    if (
      // Another sensor is already instantiating
      N.current !== null || // No active draggable
      !xt || // Event has already been captured
      Nt.dndKit || Nt.defaultPrevented
    )
      return;
    const nn = {
      active: xt
    };
    Ye(vt, gt.options, nn) === !0 && (Nt.dndKit = {
      capturedBy: gt.sensor
    }, N.current = Bn, vp(vt, gt));
  }, [S, vp]), xp = K_(h, Pj);
  tI(h), Mn(() => {
    me && b === qn.Initializing && C(qn.Initialized);
  }, [me, b]), p.useEffect(
    () => {
      const {
        onDragMove: Ye
      } = A.current, {
        active: gt,
        activatorEvent: vt,
        collisions: Bn,
        over: Nt
      } = Y.current;
      if (!gt || !vt)
        return;
      const xt = {
        active: gt,
        activatorEvent: vt,
        collisions: Bn,
        delta: {
          x: $t.x,
          y: $t.y
        },
        over: Nt
      };
      Mt.unstable_batchedUpdates(() => {
        Ye == null || Ye(xt), g({
          type: "onDragMove",
          event: xt
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [$t.x, $t.y]
  ), p.useEffect(
    () => {
      const {
        active: Ye,
        activatorEvent: gt,
        collisions: vt,
        droppableContainers: Bn,
        scrollAdjustedTranslate: Nt
      } = Y.current;
      if (!Ye || N.current == null || !gt || !Nt)
        return;
      const {
        onDragOver: xt
      } = A.current, nn = Bn.get(mp), io = nn && nn.rect.current ? {
        id: nn.id,
        rect: nn.rect.current,
        data: nn.data,
        disabled: nn.disabled
      } : null, He = {
        active: Ye,
        activatorEvent: gt,
        collisions: vt,
        delta: {
          x: Nt.x,
          y: Nt.y
        },
        over: io
      };
      Mt.unstable_batchedUpdates(() => {
        gp(io), xt == null || xt(He), g({
          type: "onDragOver",
          event: He
        });
      });
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [mp]
  ), Mn(() => {
    Y.current = {
      activatorEvent: O,
      active: P,
      activeNode: G,
      collisionRect: so,
      collisions: is,
      droppableRects: V,
      draggableNodes: S,
      draggingNode: re,
      draggingNodeRect: ne,
      droppableContainers: R,
      over: Vn,
      scrollableAncestors: zt,
      scrollAdjustedTranslate: $t
    }, z.current = {
      initial: ne,
      translated: so
    };
  }, [P, G, is, so, S, re, ne, V, R, Vn, zt, $t]), W_({
    ...le,
    delta: M,
    draggingRect: so,
    pointerCoordinates: Fi,
    scrollableAncestors: zt,
    scrollableAncestorRects: $n
  });
  const _j = p.useMemo(() => ({
    active: P,
    activeNode: G,
    activeNodeRect: me,
    activatorEvent: O,
    collisions: is,
    containerNodeRect: zn,
    dragOverlay: ce,
    draggableNodes: S,
    droppableContainers: R,
    droppableRects: V,
    over: Vn,
    measureDroppableContainers: K,
    scrollableAncestors: zt,
    scrollableAncestorRects: $n,
    measuringConfiguration: F,
    measuringScheduled: H,
    windowRect: oo
  }), [P, G, me, O, is, zn, ce, S, R, V, Vn, K, zt, $n, F, H, oo]), Ij = p.useMemo(() => ({
    activatorEvent: O,
    activators: xp,
    active: P,
    activeNodeRect: me,
    ariaDescribedById: {
      draggable: I
    },
    dispatch: x,
    draggableNodes: S,
    over: Vn,
    measureDroppableContainers: K
  }), [O, xp, P, me, x, I, S, Vn, K]);
  return Q.createElement($S.Provider, {
    value: w
  }, Q.createElement(Mi.Provider, {
    value: Ij
  }, Q.createElement(tj.Provider, {
    value: _j
  }, Q.createElement(mc.Provider, {
    value: Rj
  }, u)), Q.createElement(uI, {
    disabled: (a == null ? void 0 : a.restoreFocus) === !1
  })), Q.createElement(d_, {
    ...a,
    hiddenTextDescribedById: I
  }));
  function Tj() {
    const Ye = (_ == null ? void 0 : _.autoScrollEnabled) === !1, gt = typeof c == "object" ? c.enabled === !1 : c === !1, vt = E && !Ye && !gt;
    return typeof c == "object" ? {
      ...c,
      enabled: vt
    } : {
      enabled: vt
    };
  }
}), hI = /* @__PURE__ */ p.createContext(null), Ag = "button", pI = "Draggable";
function oj(e) {
  let {
    id: t,
    data: n,
    disabled: r = !1,
    attributes: o
  } = e;
  const i = hc(pI), {
    activators: l,
    activatorEvent: a,
    active: c,
    activeNodeRect: u,
    ariaDescribedById: h,
    draggableNodes: f,
    over: m
  } = p.useContext(Mi), {
    role: d = Ag,
    roleDescription: v = "draggable",
    tabIndex: y = 0
  } = o ?? {}, j = (c == null ? void 0 : c.id) === t, x = p.useContext(j ? mc : hI), [g, w] = Sa(), [b, C] = Sa(), E = nI(l, t), k = vi(n);
  Mn(
    () => (f.set(t, {
      id: t,
      key: i,
      node: g,
      activatorNode: b,
      data: k
    }), () => {
      const M = f.get(t);
      M && M.key === i && f.delete(t);
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [f, t]
  );
  const S = p.useMemo(() => ({
    role: d,
    tabIndex: y,
    "aria-disabled": r,
    "aria-pressed": j && d === Ag ? !0 : void 0,
    "aria-roledescription": v,
    "aria-describedby": h.draggable
  }), [r, d, y, j, v, h.draggable]);
  return {
    active: c,
    activatorEvent: a,
    activeNodeRect: u,
    attributes: S,
    isDragging: j,
    listeners: r ? void 0 : E,
    node: g,
    over: m,
    setNodeRef: w,
    setActivatorNodeRef: C,
    transform: x
  };
}
function mI() {
  return p.useContext(tj);
}
const gI = "Droppable", vI = {
  timeout: 25
};
function hp(e) {
  let {
    data: t,
    disabled: n = !1,
    id: r,
    resizeObserverConfig: o
  } = e;
  const i = hc(gI), {
    active: l,
    dispatch: a,
    over: c,
    measureDroppableContainers: u
  } = p.useContext(Mi), h = p.useRef({
    disabled: n
  }), f = p.useRef(!1), m = p.useRef(null), d = p.useRef(null), {
    disabled: v,
    updateMeasurementsFor: y,
    timeout: j
  } = {
    ...vI,
    ...o
  }, x = vi(y ?? r), g = p.useCallback(
    () => {
      if (!f.current) {
        f.current = !0;
        return;
      }
      d.current != null && clearTimeout(d.current), d.current = setTimeout(() => {
        u(Array.isArray(x.current) ? x.current : [x.current]), d.current = null;
      }, j);
    },
    //eslint-disable-next-line react-hooks/exhaustive-deps
    [j]
  ), w = pc({
    callback: g,
    disabled: v || !l
  }), b = p.useCallback((S, M) => {
    w && (M && (w.unobserve(M), f.current = !1), S && w.observe(S));
  }, [w]), [C, E] = Sa(b), k = vi(t);
  return p.useEffect(() => {
    !w || !C.current || (w.disconnect(), f.current = !1, w.observe(C.current));
  }, [C, w]), p.useEffect(
    () => (a({
      type: Fe.RegisterDroppable,
      element: {
        id: r,
        key: i,
        disabled: n,
        node: C,
        rect: m,
        data: k
      }
    }), () => a({
      type: Fe.UnregisterDroppable,
      key: i,
      id: r
    })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [r]
  ), p.useEffect(() => {
    n !== h.current.disabled && (a({
      type: Fe.SetDroppableDisabled,
      id: r,
      key: i,
      disabled: n
    }), h.current.disabled = n);
  }, [r, i, n, a]), {
    active: l,
    rect: m,
    isOver: (c == null ? void 0 : c.id) === r,
    node: C,
    over: c,
    setNodeRef: E
  };
}
function xI(e) {
  let {
    animation: t,
    children: n
  } = e;
  const [r, o] = p.useState(null), [i, l] = p.useState(null), a = ja(n);
  return !n && !r && a && o(a), Mn(() => {
    if (!i)
      return;
    const c = r == null ? void 0 : r.key, u = r == null ? void 0 : r.props.id;
    if (c == null || u == null) {
      o(null);
      return;
    }
    Promise.resolve(t(u, i)).then(() => {
      o(null);
    });
  }, [t, r, i]), Q.createElement(Q.Fragment, null, n, r ? p.cloneElement(r, {
    ref: l
  }) : null);
}
const yI = {
  x: 0,
  y: 0,
  scaleX: 1,
  scaleY: 1
};
function wI(e) {
  let {
    children: t
  } = e;
  return Q.createElement(Mi.Provider, {
    value: ej
  }, Q.createElement(mc.Provider, {
    value: yI
  }, t));
}
const SI = {
  position: "fixed",
  touchAction: "none"
}, jI = (e) => ip(e) ? "transform 250ms ease" : void 0, bI = /* @__PURE__ */ p.forwardRef((e, t) => {
  let {
    as: n,
    activatorEvent: r,
    adjustScale: o,
    children: i,
    className: l,
    rect: a,
    style: c,
    transform: u,
    transition: h = jI
  } = e;
  if (!a)
    return null;
  const f = o ? u : {
    ...u,
    scaleX: 1,
    scaleY: 1
  }, m = {
    ...SI,
    width: a.width,
    height: a.height,
    top: a.top,
    left: a.left,
    transform: xi.Transform.toString(f),
    transformOrigin: o && r ? p_(r, a) : void 0,
    transition: typeof h == "function" ? h(r) : h,
    ...c
  };
  return Q.createElement(n, {
    className: l,
    style: m,
    ref: t
  }, i);
}), CI = (e) => (t) => {
  let {
    active: n,
    dragOverlay: r
  } = t;
  const o = {}, {
    styles: i,
    className: l
  } = e;
  if (i != null && i.active)
    for (const [a, c] of Object.entries(i.active))
      c !== void 0 && (o[a] = n.node.style.getPropertyValue(a), n.node.style.setProperty(a, c));
  if (i != null && i.dragOverlay)
    for (const [a, c] of Object.entries(i.dragOverlay))
      c !== void 0 && r.node.style.setProperty(a, c);
  return l != null && l.active && n.node.classList.add(l.active), l != null && l.dragOverlay && r.node.classList.add(l.dragOverlay), function() {
    for (const [c, u] of Object.entries(o))
      n.node.style.setProperty(c, u);
    l != null && l.active && n.node.classList.remove(l.active);
  };
}, kI = (e) => {
  let {
    transform: {
      initial: t,
      final: n
    }
  } = e;
  return [{
    transform: xi.Transform.toString(t)
  }, {
    transform: xi.Transform.toString(n)
  }];
}, EI = {
  duration: 250,
  easing: "ease",
  keyframes: kI,
  sideEffects: /* @__PURE__ */ CI({
    styles: {
      active: {
        opacity: "0"
      }
    }
  })
};
function NI(e) {
  let {
    config: t,
    draggableNodes: n,
    droppableContainers: r,
    measuringConfiguration: o
  } = e;
  return fc((i, l) => {
    if (t === null)
      return;
    const a = n.get(i);
    if (!a)
      return;
    const c = a.node.current;
    if (!c)
      return;
    const u = JS(l);
    if (!u)
      return;
    const {
      transform: h
    } = lt(l).getComputedStyle(l), f = WS(h);
    if (!f)
      return;
    const m = typeof t == "function" ? t : RI(t);
    return qS(c, o.draggable.measure), m({
      active: {
        id: i,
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
function RI(e) {
  const {
    duration: t,
    easing: n,
    sideEffects: r,
    keyframes: o
  } = {
    ...EI,
    ...e
  };
  return (i) => {
    let {
      active: l,
      dragOverlay: a,
      transform: c,
      ...u
    } = i;
    if (!t)
      return;
    const h = {
      x: a.rect.left - l.rect.left,
      y: a.rect.top - l.rect.top
    }, f = {
      scaleX: c.scaleX !== 1 ? l.rect.width * c.scaleX / a.rect.width : 1,
      scaleY: c.scaleY !== 1 ? l.rect.height * c.scaleY / a.rect.height : 1
    }, m = {
      x: c.x - h.x,
      y: c.y - h.y,
      ...f
    }, d = o({
      ...u,
      active: l,
      dragOverlay: a,
      transform: {
        initial: c,
        final: m
      }
    }), [v] = d, y = d[d.length - 1];
    if (JSON.stringify(v) === JSON.stringify(y))
      return;
    const j = r == null ? void 0 : r({
      active: l,
      dragOverlay: a,
      ...u
    }), x = a.node.animate(d, {
      duration: t,
      easing: n,
      fill: "forwards"
    });
    return new Promise((g) => {
      x.onfinish = () => {
        j == null || j(), g();
      };
    });
  };
}
let Og = 0;
function PI(e) {
  return p.useMemo(() => {
    if (e != null)
      return Og++, Og;
  }, [e]);
}
const sj = /* @__PURE__ */ Q.memo((e) => {
  let {
    adjustScale: t = !1,
    children: n,
    dropAnimation: r,
    style: o,
    transition: i,
    modifiers: l,
    wrapperElement: a = "div",
    className: c,
    zIndex: u = 999
  } = e;
  const {
    activatorEvent: h,
    active: f,
    activeNodeRect: m,
    containerNodeRect: d,
    draggableNodes: v,
    droppableContainers: y,
    dragOverlay: j,
    over: x,
    measuringConfiguration: g,
    scrollableAncestors: w,
    scrollableAncestorRects: b,
    windowRect: C
  } = mI(), E = p.useContext(mc), k = PI(f == null ? void 0 : f.id), S = nj(l, {
    activatorEvent: h,
    active: f,
    activeNodeRect: m,
    containerNodeRect: d,
    draggingNodeRect: j.rect,
    over: x,
    overlayNodeRect: j.rect,
    scrollableAncestors: w,
    scrollableAncestorRects: b,
    transform: E,
    windowRect: C
  }), M = fp(m), R = NI({
    config: r,
    draggableNodes: v,
    droppableContainers: y,
    measuringConfiguration: g
  }), D = M ? j.setRef : void 0;
  return Q.createElement(wI, null, Q.createElement(xI, {
    animation: R
  }, f && k ? Q.createElement(bI, {
    key: k,
    id: f.id,
    ref: D,
    as: a,
    activatorEvent: h,
    adjustScale: t,
    className: c,
    transition: i,
    rect: M,
    style: {
      zIndex: u,
      ...o
    },
    transform: S
  }, n) : null));
});
function ij() {
  return f_(
    Eg(dp, {
      activationConstraint: { distance: 6 }
    }),
    Eg(cp)
  );
}
function lj(e) {
  return {
    onDragStart: ({ active: t }) => `已拿起${e(String(t.id))}。`,
    onDragOver: ({ active: t, over: n }) => n ? `${e(String(t.id))}已移到${e(String(n.id))}上方。` : `${e(String(t.id))}不在可放下的位置上方。`,
    onDragEnd: ({ active: t, over: n }) => n ? `${e(String(t.id))}已放下到${e(String(n.id))}。` : `${e(String(t.id))}已放回原处。`,
    onDragCancel: ({ active: t }) => `已取消拖动，${e(String(t.id))}回到原处。`
  };
}
const aj = "按空格或回车拿起，用方向键移动，再按空格或回车放下，按 Esc 取消。", cj = (e) => {
  const t = S_(e);
  return t.length > 0 ? t : VS(e);
};
function uj({ nodes: e }) {
  return /* @__PURE__ */ s.jsx(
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
const _I = {
  work: /* @__PURE__ */ s.jsx("path", { d: "M4 6h16M4 12h16M4 18h10" }),
  org: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("circle", { cx: "12", cy: "5", r: "2.4" }),
    /* @__PURE__ */ s.jsx("circle", { cx: "5", cy: "19", r: "2.4" }),
    /* @__PURE__ */ s.jsx("circle", { cx: "19", cy: "19", r: "2.4" }),
    /* @__PURE__ */ s.jsx("path", { d: "M12 7.4V12m0 0H5v4.6M12 12h7v4.6" })
  ] }),
  models: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("rect", { x: "7", y: "7", width: "10", height: "10", rx: "2" }),
    /* @__PURE__ */ s.jsx("path", { d: "M10 2v3M14 2v3M10 19v3M14 19v3M2 10h3M2 14h3M19 10h3M19 14h3" })
  ] }),
  settings: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("circle", { cx: "12", cy: "12", r: "3.2" }),
    /* @__PURE__ */ s.jsx("path", { d: "M12 2.8v3M12 18.2v3M2.8 12h3M18.2 12h3M5.5 5.5l2.1 2.1M16.4 16.4l2.1 2.1M18.5 5.5l-2.1 2.1M7.6 16.4l-2.1 2.1" })
  ] })
};
function II({ view: e }) {
  return /* @__PURE__ */ s.jsx("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: "1.9", children: _I[e] });
}
function mf(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function dj(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => dj(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function bu(e, t, n) {
  const r = [];
  for (let a = 0; a < e.length; a += t) r.push(e.slice(a, a + t));
  const o = Math.max(0, ...r.map((a) => a.reduce((c, u) => c + u.width, 0) + (a.length - 1) * n));
  let i = 0;
  const l = [];
  for (const a of r) {
    let c = 0;
    for (const u of a)
      u.roots.forEach((h) => {
        mf(h, c, i), l.push(h);
      }), c += u.width + n;
    i += Math.max(...a.map((u) => u.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, i - n) };
}
function TI(e, t, n) {
  let r = 0;
  const o = (y) => {
    r++;
    const { reports: j, ...x } = y;
    return { ...x, reports: j.map(o) };
  }, i = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), a = n.sparsePadding + (n.padding - n.sparsePadding) * l, c = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!i.length) return { roots: [], width: 0, height: 0, maxFitZoom: c };
  const u = Math.max(1, t.width - n.padding), h = Math.max(1, t.height - n.padding), f = (y) => Math.min(u / y.width, h / y.height, c), m = (y) => {
    const j = (g, w) => {
      const b = g.reports, C = b.length > 0, E = C ? w === 0 ? 1 : 2 : 3, k = E === 1 ? n.leaderWidth : E === 2 ? n.managerWidth : n.memberWidth, S = E === 1 ? n.leaderHeight : E === 2 ? n.managerHeight : n.memberHeight, M = b.map((_) => j(_, w + 1)), R = M.filter((_) => _.roots[0].leader), D = M.filter((_) => !_.roots[0].leader), z = R.length && D.length ? [...R, bu(D, 1, n.gap)] : M, P = bu(z, y, n.gap), N = Math.max(k, P.width);
      return P.roots.forEach((_) => mf(_, (N - P.width) / 2, S + n.levelGap)), {
        roots: [{
          id: g.id,
          name: g.name,
          role: g.role,
          status: g.status,
          emp: g.emp,
          x: (N - k) / 2,
          y: 0,
          width: k,
          height: S,
          depth: w,
          tier: E,
          leader: C,
          children: P.roots
        }],
        width: N,
        height: S + (P.roots.length ? n.levelGap + P.height : 0)
      };
    }, x = bu(i.map((g) => j(g, 0)), y, n.levelGap);
    return { ...x, width: x.width + a * 2, height: x.height + a * 2 };
  };
  let d = m(1), v = -1 / 0;
  for (let y = 1; y <= 6; y++) {
    const j = y === 1 ? d : m(y), x = f(j), g = j.width * j.height * x * x / Math.max(1, t.width * t.height), w = x * (0.8 + g * 0.2);
    w > v && (d = j, v = w);
  }
  return d.roots.forEach((y) => {
    mf(y, a, a), dj(y);
  }), { ...d, maxFitZoom: c };
}
function DI(e, t) {
  const n = [], r = (o) => {
    if (!o.children.length) return;
    const i = /* @__PURE__ */ new Map();
    for (const m of o.children) {
      const d = i.get(m.x) ?? [];
      d.push(m), i.set(m.x, d);
    }
    const l = [];
    for (const m of i.values())
      m.sort((d, v) => d.y - v.y), m.forEach((d, v) => l.push({
        child: d,
        x: d.x - t * (v + 1) / (m.length + 1),
        port: 0
      }));
    l.sort((m, d) => m.x - d.x), l.forEach((m, d) => {
      m.port = o.x + t / 2 + (o.width - t) * (d + 1) / (l.length + 1);
    });
    const a = l.filter((m) => m.x < m.port), c = l.filter((m) => m.x >= m.port).reverse(), u = [...a, ...c], h = o.y + o.height, f = Math.min(...o.children.map((m) => m.y));
    u.forEach((m, d) => {
      const v = h + (f - h) * (d + 1) / (u.length + 1), y = m.child.y + m.child.height / 2, j = [
        { x: m.port, y: h },
        { x: m.port, y: v },
        { x: m.x, y: v },
        { x: m.x, y },
        { x: m.child.x, y }
      ];
      n.push({
        parent: o,
        child: m.child,
        points: j,
        path: j.map((x, g) => `${g ? "L" : "M"} ${x.x} ${x.y}`).join(" ")
      });
    }), o.children.forEach(r);
  };
  return e.forEach(r), n;
}
function fj(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function MI(e, t) {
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
    fj(c, n, t) ? o.push(u) : r.get(c.parentAgentId).reports.push(u);
  }
  const i = /* @__PURE__ */ new Set(), l = (c) => i.has(c.id) ? null : (i.add(c.id), { ...c, reports: c.reports.map(l).filter(
    (u) => u !== null
  ) }), a = o.map(l).filter(
    (c) => c !== null
  );
  for (const c of e)
    if (!i.has(c.id)) {
      const u = l(r.get(c.id));
      u && a.push(u);
    }
  return a;
}
function FI(e, t, n) {
  var a;
  const r = new Map(e.map((c) => [c.id, c])), o = [], i = /* @__PURE__ */ new Set([t]);
  let l = ((a = r.get(t)) == null ? void 0 : a.parentAgentId) ?? "";
  for (; l && l !== n && !i.has(l) && o.length < 50; ) {
    i.add(l);
    const c = r.get(l);
    if (!c) break;
    o.push(c), l = c.parentAgentId;
  }
  return o;
}
function hj(e, t) {
  const n = new Map(e.map((r) => [r.id, r]));
  return !e.some((r) => fj(r, n, t) && /总负责人/.test(r.role || ""));
}
const Lg = {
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
}, AI = [
  { view: "work", label: "工作" },
  { view: "org", label: "组织架构" },
  { view: "models", label: "连接模型" },
  { view: "settings", label: "设置" }
];
function OI({ snap: e, bridge: t }) {
  return /* @__PURE__ */ s.jsx(s.Fragment, { children: AI.map((n) => /* @__PURE__ */ s.jsxs(
    "button",
    {
      type: "button",
      "data-v": n.view,
      className: n.view === e.current ? "on" : "",
      onClick: () => t.onShow(n.view),
      children: [
        /* @__PURE__ */ s.jsx(II, { view: n.view }),
        n.label
      ]
    },
    n.view
  )) });
}
function zg({ id: e, name: t }) {
  const { isOver: n, setNodeRef: r } = hp({
    id: "space:" + e,
    data: { kind: "space", companyId: e }
  });
  return /* @__PURE__ */ s.jsx(
    "span",
    {
      ref: r,
      className: "dnd-drop dnd-space" + (n ? " is-over" : ""),
      "data-dnd-space": e,
      children: t
    }
  );
}
function LI({
  node: e,
  snap: t,
  bridge: n
}) {
  const r = e.emp, o = FI(t.employees, r.id, t.jarvisId), i = o.length ? o.map((h) => h.name).join(" ← ") : "JARVIS 总负责人", { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = oj({
    id: "emp:" + r.id,
    data: { kind: "employee", employeeId: r.id },
    disabled: !t.spaces.length
  });
  return /* @__PURE__ */ s.jsxs(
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
        /* @__PURE__ */ s.jsxs(
          "button",
          {
            type: "button",
            className: "node",
            onClick: () => n.onPick(r.id),
            "aria-label": `${r.name}，${r.role}，上级：${i}，点开独立聊天`,
            children: [
              /* @__PURE__ */ s.jsx("span", { className: "face", children: /* @__PURE__ */ s.jsx("img", { loading: "lazy", decoding: "async", src: r.avatarSrc, alt: r.avatarAlt }) }),
              /* @__PURE__ */ s.jsxs("span", { children: [
                /* @__PURE__ */ s.jsxs("b", { children: [
                  r.name,
                  r.paused ? "（已暂停）" : ""
                ] }),
                /* @__PURE__ */ s.jsxs("span", { children: [
                  r.role,
                  " · ",
                  r.dept
                ] }),
                /* @__PURE__ */ s.jsx(KR, { snap: {
                  state: r.status,
                  label: r.statusLabel,
                  color: r.statusColor,
                  title: r.statusTitle
                } })
              ] })
            ]
          }
        ),
        t.spaces.length > 0 && /* @__PURE__ */ s.jsx(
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
function $g({ snap: e, bridge: t }) {
  const n = ij(), [r, o] = p.useState(""), i = hj(e.employees, e.jarvisId) ? /* @__PURE__ */ s.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "var(--sp-2) 0 var(--sp-4)" }, children: [
    /* @__PURE__ */ s.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ s.jsx("div", { style: { color: "var(--ink3)", fontSize: "var(--fs-13)" }, children: "管理所有空间与员工" })
  ] }) : null, l = e.formationText ? /* @__PURE__ */ s.jsx("div", { className: "next-steps", role: "status", children: e.formationText }) : null;
  if (!e.employees.length)
    return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      i,
      l,
      /* @__PURE__ */ s.jsx(
        Se,
        {
          variant: "page",
          text: "创建第一位员工后，组织图自动生成。",
          actionLabel: "＋ 创建 Bot",
          onAction: () => t.onCreate(),
          children: /* @__PURE__ */ s.jsxs("div", { className: "next-steps", children: [
            "下一步：",
            /* @__PURE__ */ s.jsx("b", { children: "1" }),
            " 创建第一位员工 → ",
            /* @__PURE__ */ s.jsx("b", { children: "2" }),
            " 在高级设置里定汇报对象 → ",
            /* @__PURE__ */ s.jsx("b", { children: "3" }),
            " 组织图自动生成。"
          ] })
        }
      )
    ] });
  const a = MI(e.employees, e.jarvisId), c = TI(
    a,
    { width: e.availWidth, height: 720 },
    Lg
  ), u = DI(c.roots, Lg.gap), h = [];
  (function j(x) {
    for (const g of x)
      h.push(g), j(g.children);
  })(c.roots);
  const f = Math.max(0.45, Math.min(1, e.availWidth / c.width)), m = (j) => {
    var x, g;
    if (j.startsWith("emp:"))
      return "员工" + (((x = e.employees.find((w) => w.id === j.slice(4))) == null ? void 0 : x.name) ?? "");
    if (j.startsWith("space:")) {
      const w = j.slice(6);
      return w ? "空间" + (((g = e.spaces.find((b) => b.id === w)) == null ? void 0 : g.name) ?? "") : "暂不归属空间";
    }
    return j;
  };
  function d(j) {
    o(String(j.active.id));
  }
  function v(j) {
    var E;
    o("");
    const x = String(((E = j.active.data.current) == null ? void 0 : E.employeeId) ?? ""), g = j.over;
    if (!x || !g) return;
    const w = g.data.current || {};
    if (w.kind !== "space") return;
    const b = e.employees.find((k) => k.id === x), C = String(w.companyId ?? "");
    b && b.companyId !== C && t.onMoveEmployee(x, C);
  }
  const y = e.employees.find(
    (j) => "emp:" + j.id === r
  );
  return /* @__PURE__ */ s.jsxs(
    rj,
    {
      sensors: n,
      collisionDetection: cj,
      onDragStart: d,
      onDragEnd: v,
      onDragCancel: () => o(""),
      accessibility: {
        announcements: lj(m),
        screenReaderInstructions: { draggable: aj }
      },
      children: [
        i,
        l,
        e.spaces.length > 0 && /* @__PURE__ */ s.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖员工到空间改归属", children: [
          /* @__PURE__ */ s.jsx("span", { className: "sub", children: "拖员工到空间改归属：" }),
          e.spaces.map((j) => /* @__PURE__ */ s.jsx(zg, { id: j.id, name: j.name }, j.id)),
          /* @__PURE__ */ s.jsx(zg, { id: "", name: "暂不归属空间" })
        ] }),
        /* @__PURE__ */ s.jsx("div", { className: "org-scroll", children: /* @__PURE__ */ s.jsx("div", { className: "org-sizer", style: {
          width: Math.round(c.width * f),
          height: Math.round(c.height * f)
        }, children: /* @__PURE__ */ s.jsxs("div", { className: "org-canvas", style: {
          width: c.width,
          height: c.height,
          transform: `scale(${f})`
        }, children: [
          /* @__PURE__ */ s.jsx("svg", { className: "org-edges", width: c.width, height: c.height, "aria-hidden": "true", children: u.map((j, x) => /* @__PURE__ */ s.jsx("path", { d: j.path }, x)) }),
          h.map((j) => /* @__PURE__ */ s.jsx(LI, { node: j, snap: e, bridge: t }, j.id))
        ] }) }) }),
        /* @__PURE__ */ s.jsx(sj, { children: y ? /* @__PURE__ */ s.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ s.jsx("b", { children: y.name }) }) : null })
      ]
    }
  );
}
let ks = null;
function zI() {
  if (!ks) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), ks = import(e + "assets/org-flow.js"), ks.catch(() => {
      ks = null;
    });
  }
  return ks;
}
function $I({ snap: e, bridge: t }) {
  const n = p.useRef(null), r = p.useRef(null), o = p.useRef(e);
  o.current = e;
  const i = p.useRef(t);
  i.current = t;
  const [l, a] = p.useState("loading"), c = e.employees.length > 0;
  if (p.useEffect(() => {
    if (!c) return;
    let h = !1;
    return zI().then((f) => {
      h || !n.current || (r.current ? r.current.update(o.current) : r.current = f.mount(n.current, o.current, {
        onPick: (m) => i.current.onPick(m)
      }), a("ready"));
    }).catch(() => {
      h || a("failed");
    }), () => {
      h = !0;
    };
  }, [c, e]), p.useEffect(() => () => {
    var h;
    (h = r.current) == null || h.unmount(), r.current = null;
  }, []), !c) return /* @__PURE__ */ s.jsx($g, { snap: e, bridge: t });
  const u = hj(e.employees, e.jarvisId) ? /* @__PURE__ */ s.jsxs("div", { className: "org-root", style: { textAlign: "center", margin: "8px 0 16px" }, children: [
    /* @__PURE__ */ s.jsx("b", { children: "JARVIS 总负责人" }),
    /* @__PURE__ */ s.jsx("div", { style: { color: "var(--ink3)", fontSize: 13 }, children: "管理所有空间与员工" })
  ] }) : null;
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    l === "ready" ? u : null,
    /* @__PURE__ */ s.jsx(
      "div",
      {
        ref: n,
        className: "org-flow-host",
        "data-org-flow": l,
        style: { display: l === "ready" ? void 0 : "none" }
      }
    ),
    l !== "ready" ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      l === "failed" ? /* @__PURE__ */ s.jsx("p", { className: "sub", role: "status", children: "组织图交互层未加载，已显示静态组织图。" }) : null,
      /* @__PURE__ */ s.jsx($g, { snap: e, bridge: t })
    ] }) : null
  ] });
}
function VI({ items: e, bridge: t }) {
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("div", { className: "spaces-h", children: /* @__PURE__ */ s.jsx("span", { children: "空间" }) }),
    e.map((n) => /* @__PURE__ */ s.jsxs(
      "button",
      {
        type: "button",
        className: "space-item",
        onClick: () => t.onOpen(n.id),
        children: [
          /* @__PURE__ */ s.jsx("span", { className: "sic", children: "▦" }),
          /* @__PURE__ */ s.jsxs("span", { children: [
            n.name,
            /* @__PURE__ */ s.jsx("small", { children: n.sub })
          ] })
        ]
      },
      n.id
    ))
  ] });
}
function BI({ cards: e, bridge: t }) {
  return /* @__PURE__ */ s.jsxs("div", { className: "page", children: [
    /* @__PURE__ */ s.jsx("h2", { children: "空间" }),
    /* @__PURE__ */ s.jsx("p", { className: "sub", children: "员工在空间里干活，成员、主管与任务状态一目了然。" }),
    e.length ? /* @__PURE__ */ s.jsx("div", { className: "jc-space-grid", children: e.map((n) => /* @__PURE__ */ s.jsxs(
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
          /* @__PURE__ */ s.jsx("h3", { children: n.name }),
          /* @__PURE__ */ s.jsx("div", { className: "jc-space-meta", children: n.meta.map((r, o) => /* @__PURE__ */ s.jsx("span", { children: r }, o)) }),
          /* @__PURE__ */ s.jsx("div", { className: "jc-space-members", children: n.names }),
          /* @__PURE__ */ s.jsx(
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
    )) }) : /* @__PURE__ */ s.jsx(
      Se,
      {
        variant: "page",
        title: "还没有空间",
        text: "点左上角空间菜单里的「＋ 建空间」创建第一个。"
      }
    )
  ] });
}
function WI(e, t) {
  p.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = matchMedia("(prefers-reduced-motion: reduce)"), o = () => {
      const c = window.JarvisPerf;
      return c ? c.reducedMotion() : r.matches;
    }, i = () => {
      n.querySelectorAll(".ls-actor").forEach((c) => {
        o() ? c.style.transform && (c.dataset.lsLean = c.style.transform, c.style.transform = "") : c.dataset.lsLean && (c.style.transform = c.dataset.lsLean, delete c.dataset.lsLean);
      });
    };
    r.addEventListener("change", i), window.addEventListener("jarvis-perf-change", i);
    const l = () => {
      r.removeEventListener("change", i), window.removeEventListener("jarvis-perf-change", i);
    };
    if (o()) return l;
    const a = /* @__PURE__ */ new Map();
    return n.querySelectorAll(".ls-actor").forEach((c) => {
      c.dataset.emp && a.set(c.dataset.emp, c);
    }), n.querySelectorAll('.ls-actor[data-activity="collaborating"]').forEach((c) => {
      const u = (c.dataset.collabWith || "").split(",").filter(Boolean);
      let h;
      for (const x of u)
        if (a.get(x) && x !== c.dataset.emp) {
          h = a.get(x);
          break;
        }
      if (h || n.querySelectorAll(
        '.ls-actor[data-activity="collaborating"]'
      ).forEach((g) => {
        !h && g !== c && (h = g);
      }), !h) return;
      const f = c.getBoundingClientRect(), m = h.getBoundingClientRect();
      if (!f.width || !m.width) return;
      const d = (m.left + m.width / 2 - (f.left + f.width / 2)) * 0.32;
      let v = Math.max(-64, Math.min(64, d));
      Math.abs(v) < 22 && (v = (c.dataset.emp || "") < (h.dataset.emp || "") ? 26 : -26);
      const y = Math.max(-16, Math.min(
        16,
        (m.top + m.height / 2 - (f.top + f.height / 2)) * 0.18
      ));
      c.style.transform = `translate(${v.toFixed(1)}px,${y.toFixed(1)}px)`;
      const j = c.querySelector(".ls-face");
      j && (j.style.transform = v < -4 ? "scaleX(-1)" : "");
    }), l;
  }, [e, t]);
}
function HI({ snap: e, bridge: t }) {
  const n = p.useRef(null);
  return WI(n, JSON.stringify(e.zones)), /* @__PURE__ */ s.jsxs("div", { className: "ls-stage", "data-company": e.id, ref: n, children: [
    /* @__PURE__ */ s.jsxs("div", { className: "ls-stage-h", children: [
      /* @__PURE__ */ s.jsxs("b", { children: [
        "🏠 ",
        e.name
      ] }),
      " ",
      /* @__PURE__ */ s.jsxs("small", { children: [
        "Bot 在工位活动，状态来自",
        e.stageNote,
        "；点 Bot 进它的独立聊天"
      ] })
    ] }),
    e.memberCount ? e.zones.map((r) => /* @__PURE__ */ s.jsxs("div", { className: "ls-zone", children: [
      /* @__PURE__ */ s.jsx("span", { className: "ls-zone-h", children: r.dept }),
      /* @__PURE__ */ s.jsx("div", { className: "ls-floor", children: r.actors.map((o) => /* @__PURE__ */ s.jsxs(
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
            o.bubble ? /* @__PURE__ */ s.jsx("span", { className: "ls-bubble", children: o.bubble }) : null,
            /* @__PURE__ */ s.jsx("span", { className: "ls-face", children: /* @__PURE__ */ s.jsx("span", { className: "ls-body " + o.anim, children: /* @__PURE__ */ s.jsx("img", { loading: "lazy", decoding: "async", src: o.avatarSrc, alt: o.avatarAlt }) }) }),
            /* @__PURE__ */ s.jsx("span", { className: "ls-shadow" }),
            /* @__PURE__ */ s.jsx("span", { className: "ls-desk" }),
            /* @__PURE__ */ s.jsx("span", { className: "ls-name", children: o.name }),
            /* @__PURE__ */ s.jsxs("span", { className: "ls-state", children: [
              /* @__PURE__ */ s.jsx("i", { style: { background: o.badgeColor } }),
              o.badgeLabel
            ] })
          ]
        },
        o.id
      )) })
    ] }, r.dept)) : /* @__PURE__ */ s.jsx(
      Se,
      {
        className: "ls-empty",
        text: "这个空间还没有 Bot。创建员工时选这个空间，吉祥物会自动出现在舞台上。"
      }
    )
  ] });
}
const pl = { color: "var(--ink3)", fontSize: "var(--fs-13)" };
function UI({ snap: e, bridge: t }) {
  const [n, r] = p.useState(""), [o, i] = p.useState(""), l = () => {
    t.onAddTask(n), r("");
  }, a = () => {
    t.onSendMsg(o), i("");
  };
  return /* @__PURE__ */ s.jsxs("div", { className: "sp-wrap", children: [
    /* @__PURE__ */ s.jsx("button", { type: "button", className: "chip", onClick: () => t.onBack(), children: "‹ 返回" }),
    /* @__PURE__ */ s.jsxs("h2", { style: { margin: "var(--sp-3) 0 var(--spx-2)" }, children: [
      "▦ ",
      e.name
    ] }),
    /* @__PURE__ */ s.jsxs("p", { className: "sub", children: [
      "空间 · Bot 在这里干活，部门分组、状态可见。",
      e.live ? "成员归属与状态为真实后端数据；任务/动态/成果/空间聊天仍为本机数据。" : "本机数据。"
    ] }),
    /* @__PURE__ */ s.jsx(HI, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsxs("div", { className: "sp-grid", children: [
      /* @__PURE__ */ s.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ s.jsx("h3", { children: "部门与成员状态" }),
        e.groups.map((c) => /* @__PURE__ */ s.jsxs(Q.Fragment, { children: [
          /* @__PURE__ */ s.jsx("div", { className: "sp-dept", children: c.dept }),
          c.members.map((u) => /* @__PURE__ */ s.jsxs(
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
                /* @__PURE__ */ s.jsx("span", { className: "face", children: /* @__PURE__ */ s.jsx("img", { loading: "lazy", decoding: "async", src: u.avatarSrc, alt: u.avatarAlt }) }),
                /* @__PURE__ */ s.jsx("span", { style: { flex: 1 }, children: u.name }),
                /* @__PURE__ */ s.jsxs("span", { className: "sp-badge", children: [
                  /* @__PURE__ */ s.jsx("i", { style: { background: u.badgeColor } }),
                  u.badgeLabel
                ] })
              ]
            },
            u.id
          ))
        ] }, c.dept))
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ s.jsx("h3", { children: "任务清单" }),
        e.tasks.length ? e.tasks.map((c, u) => /* @__PURE__ */ s.jsxs("label", { className: "sp-task" + (c.done ? " done" : ""), children: [
          /* @__PURE__ */ s.jsx(
            "input",
            {
              type: "checkbox",
              checked: c.done,
              onChange: () => t.onToggleTask(u)
            }
          ),
          /* @__PURE__ */ s.jsxs("span", { children: [
            c.text,
            c.ownerName ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
              " ",
              /* @__PURE__ */ s.jsxs("small", { style: { color: "var(--ink3)" }, children: [
                "· ",
                c.ownerName
              ] })
            ] }) : null
          ] })
        ] }, u)) : /* @__PURE__ */ s.jsx("p", { style: pl, children: "还没有任务，在下面派第一个活。" }),
        /* @__PURE__ */ s.jsxs("div", { className: "sp-row", children: [
          /* @__PURE__ */ s.jsx(
            "input",
            {
              className: "spTaskIn",
              "aria-label": "派个活",
              placeholder: "派个活，例如：调研竞品价格",
              value: n,
              onChange: (c) => r(c.target.value)
            }
          ),
          /* @__PURE__ */ s.jsx("button", { type: "button", className: "btn-p", onClick: l, children: "派活" })
        ] })
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ s.jsx("h3", { children: "协作动态" }),
        e.acts.length ? e.acts.map((c, u) => /* @__PURE__ */ s.jsxs("div", { className: "sp-act", children: [
          c.t,
          " · ",
          c.text
        ] }, u)) : /* @__PURE__ */ s.jsx("p", { style: pl, children: "协作动态会出现在这里。" })
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "sp-card", children: [
        /* @__PURE__ */ s.jsx("h3", { children: "成果区" }),
        e.outputs.length ? e.outputs.map((c, u) => /* @__PURE__ */ s.jsxs("div", { className: "sp-act", children: [
          "📄 ",
          c
        ] }, u)) : /* @__PURE__ */ s.jsx("p", { style: pl, children: "成果会沉淀在这里。" })
      ] })
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "sp-card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ s.jsx("h3", { children: "空间聊天" }),
      e.msgs.length ? e.msgs.map((c, u) => /* @__PURE__ */ s.jsxs("div", { className: "sp-msg" + (c.me ? " me" : ""), children: [
        /* @__PURE__ */ s.jsx("b", { children: c.fromName }),
        " ",
        /* @__PURE__ */ s.jsx("small", { style: { color: "var(--ink3)" }, children: c.t }),
        /* @__PURE__ */ s.jsx("div", { className: "bub", children: c.text })
      ] }, u)) : /* @__PURE__ */ s.jsx("p", { style: pl, children: "在空间里说话，成员 Bot 都看得见。" }),
      /* @__PURE__ */ s.jsxs("div", { className: "sp-row", children: [
        /* @__PURE__ */ s.jsx(
          "input",
          {
            className: "spMsgIn",
            "aria-label": "空间聊天输入",
            placeholder: "在空间里说点什么…",
            value: o,
            onChange: (c) => i(c.target.value),
            onKeyDown: (c) => {
              c.key === "Enter" && !c.nativeEvent.isComposing && c.nativeEvent.keyCode !== 229 && a();
            }
          }
        ),
        /* @__PURE__ */ s.jsx("button", { type: "button", className: "btn-p", onClick: a, children: "发送" })
      ] })
    ] })
  ] });
}
const Cu = {
  display: "flex",
  gap: "var(--sp-2)",
  flexWrap: "wrap",
  alignItems: "center",
  marginBottom: "var(--sp-3)"
};
function GI({ snap: e, bridge: t }) {
  const [n, r] = p.useState(e.q);
  return p.useEffect(() => {
    r(e.q);
  }, [e.q]), /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs("div", { style: Cu, children: [
      /* @__PURE__ */ s.jsx("span", { className: "chip", children: e.live ? "真接后端" : "演示 · 不保存凭据" }),
      e.live ? e.locked ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("span", { className: "chip", children: "已锁定" }),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "btn-p",
            onClick: () => t.onAct("unlock", ""),
            children: "解锁保险库"
          }
        )
      ] }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("span", { className: "chip", children: [
          "已解锁",
          e.total == null ? "" : ` · 共 ${e.total} 条`
        ] }),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("lock", ""),
            children: "锁定"
          }
        )
      ] }) : null,
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "btn-p",
          onClick: () => t.onAct("add", ""),
          children: "＋ 添加条目"
        }
      )
    ] }),
    /* @__PURE__ */ s.jsxs("div", { style: Cu, children: [
      /* @__PURE__ */ s.jsx("span", { children: "导入归属空间" }),
      /* @__PURE__ */ s.jsx(Qd, { snap: {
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
      /* @__PURE__ */ s.jsxs("label", { className: "chip", style: { cursor: "pointer" }, children: [
        "导入 JSON",
        /* @__PURE__ */ s.jsx(
          "input",
          {
            type: "file",
            accept: ".json",
            style: { display: "none" },
            onChange: (o) => {
              const i = o.target.files && o.target.files[0];
              i && t.onImport(i), o.target.value = "";
            }
          }
        )
      ] }),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          onClick: () => t.onAct("export", ""),
          children: "导出掩码备份"
        }
      )
    ] }),
    /* @__PURE__ */ s.jsxs("div", { style: Cu, children: [
      e.cats.map(([o, i]) => /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "chip" + (e.cat === o ? " on" : ""),
          onClick: () => t.onCat(o),
          children: i
        },
        o
      )),
      /* @__PURE__ */ s.jsx(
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
    e.err ? /* @__PURE__ */ s.jsx(
      Ln,
      {
        variant: "card",
        title: "保险库暂时不可用",
        text: e.err,
        onRetry: () => t.onAct("retry", "")
      }
    ) : null,
    e.corruptCount ? /* @__PURE__ */ s.jsxs("div", { className: "card", role: "alert", children: [
      /* @__PURE__ */ s.jsxs("b", { children: [
        e.corruptCount,
        " 条记录损坏"
      ] }),
      /* @__PURE__ */ s.jsx("p", { children: "已隔离显示，不影响其他条目；原始数据未删除。" })
    ] }) : null,
    e.live && e.locked ? /* @__PURE__ */ s.jsx(Se, { variant: "page", title: "保险库已锁定", text: "解锁后才能查看条目列表。" }) : e.entries.length ? /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.entries.map((o) => /* @__PURE__ */ s.jsxs("div", { className: "card", "data-vault-entry": o.id, children: [
      /* @__PURE__ */ s.jsxs("div", { style: {
        display: "flex",
        gap: "var(--sp-3)",
        alignItems: "center",
        flexWrap: "wrap"
      }, children: [
        /* @__PURE__ */ s.jsx("b", { style: { flex: "1 1 160px", minWidth: 0 }, children: o.label }),
        /* @__PURE__ */ s.jsx("span", { className: "chip", children: o.typeLabel }),
        /* @__PURE__ */ s.jsx(GR, { snap: {
          scope: o.ownScope,
          spaceId: o.ownSpaceId,
          label: o.ownLabel
        } })
      ] }),
      o.sub ? /* @__PURE__ */ s.jsx("p", { children: o.sub }) : null,
      /* @__PURE__ */ s.jsx("p", { children: o.secretPresent ? "凭据已保存（掩码显示）" : "无凭据字段" }),
      /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap" }, children: [
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("reveal", o.id),
            children: "查看"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("edit", o.id),
            children: "编辑"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("use", o.id),
            children: "让员工使用"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            className: "chip",
            onClick: () => t.onAct("del", o.id),
            children: "删除"
          }
        )
      ] })
    ] }, o.id)) }) : /* @__PURE__ */ s.jsx(
      Se,
      {
        variant: "page",
        title: "还没有条目",
        text: "添加第一条登录信息、支付卡、联系信息或环境密钥。"
      }
    )
  ] });
}
const ku = /* @__PURE__ */ new Map();
function fo(e, t) {
  const n = document.getElementById(e);
  if (!n) return !1;
  let r = ku.get(e);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    ku.delete(e), r = void 0;
  }
  return (!r || r._jcEl !== n) && (r = On(n), r._jcEl = n, ku.set(e, r)), r.render(t), !0;
}
function vD(e) {
  return {
    renderNav(t, n) {
      return fo(t, /* @__PURE__ */ s.jsx(OI, { snap: n, bridge: e.nav }));
    },
    renderOrg(t, n) {
      return fo(t, /* @__PURE__ */ s.jsx($I, { snap: n, bridge: e.org }));
    },
    renderSpaces(t, n) {
      return fo(t, /* @__PURE__ */ s.jsx(VI, { items: n, bridge: e.spaces }));
    },
    renderSpacePage(t, n) {
      return fo(t, n ? /* @__PURE__ */ s.jsx(BI, { cards: n, bridge: e.spaces }) : null);
    },
    renderCompany(t, n) {
      return fo(t, n ? /* @__PURE__ */ s.jsx(UI, { snap: n, bridge: e.company }) : null);
    },
    renderVault(t, n) {
      return fo(t, n ? /* @__PURE__ */ s.jsx(GI, { snap: n, bridge: e.vault }) : null);
    }
  };
}
/*!
* tabbable 6.5.3
* @license MIT, https://github.com/focus-trap/tabbable/blob/master/LICENSE
*/
var pj = [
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
], Na = /* @__PURE__ */ pj.join(","), mj = typeof Element > "u", yr = mj ? function() {
} : Element.prototype.matches || Element.prototype.msMatchesSelector || Element.prototype.webkitMatchesSelector, gj = !mj && Element.prototype.getRootNode ? function(e) {
  return e == null || e.getRootNode == null ? void 0 : e.getRootNode();
} : function(e) {
  return e == null ? void 0 : e.ownerDocument;
}, wi = function(t, n) {
  n === void 0 && (n = !0);
  var r = !!(t != null && t.hasAttribute != null && t.hasAttribute("inert")), o = r || n && t && // closest does not exist on shadow roots, so we fall back to a manual
  // lookup upward, in case it is not defined.
  (typeof t.closest == "function" ? t.closest("[inert]") : wi(t.parentNode));
  return o;
}, KI = function(t) {
  if (t.tagName !== "DIALOG" || !t.open)
    return !1;
  try {
    return yr.call(t, ":modal");
  } catch {
    return !1;
  }
}, vj = function(t) {
  for (var n = t; n; ) {
    if (wi(n, !1))
      return !0;
    if (KI(n))
      return !1;
    var r = n.assignedSlot || n.parentNode;
    n = (r == null ? void 0 : r.nodeType) === 11 && r.host ? r.host : r;
  }
  return !1;
}, XI = function(t) {
  var n, r = t == null || t.getAttribute == null || (n = t.getAttribute("contenteditable")) == null ? void 0 : n.toLowerCase();
  return r === "" || r === "true" || r === "plaintext-only";
}, xj = function(t, n, r) {
  if (wi(t))
    return [];
  var o = Array.prototype.slice.apply(t.querySelectorAll(Na));
  return n && yr.call(t, Na) && o.unshift(t), o = o.filter(r), o;
}, Ra = function(t, n, r) {
  for (var o = [], i = Array.from(t); i.length; ) {
    var l = i.shift();
    if (!wi(l, !1))
      if (l.tagName === "SLOT") {
        var a = l.assignedElements(), c = a.length ? a : l.children, u = Ra(c, !0, r);
        r.flatten ? o.push.apply(o, u) : o.push({
          scopeParent: l,
          candidates: u
        });
      } else {
        var h = yr.call(l, Na);
        h && r.filter(l) && (n || !t.includes(l)) && o.push(l);
        var f = l.shadowRoot || // check for an undisclosed shadow
        typeof r.getShadowRoot == "function" && r.getShadowRoot(l), m = !wi(f, !1) && (!r.shadowRootFilter || r.shadowRootFilter(l));
        if (f && m) {
          var d = Ra(f === !0 ? l.children : f.children, !0, r);
          r.flatten ? o.push.apply(o, d) : o.push({
            scopeParent: l,
            candidates: d
          });
        } else
          i.unshift.apply(i, l.children);
      }
  }
  return o;
}, yj = function(t) {
  return !isNaN(parseInt(t.getAttribute("tabindex"), 10));
}, Tr = function(t) {
  if (!t)
    throw new Error("No node provided");
  return t.tabIndex < 0 && (/^(AUDIO|VIDEO|DETAILS)$/.test(t.tagName) || XI(t)) && !yj(t) ? 0 : t.tabIndex;
}, YI = function(t, n) {
  var r = Tr(t);
  return r < 0 && n && !yj(t) ? 0 : r;
}, qI = function(t, n) {
  return t.tabIndex === n.tabIndex ? t.documentOrder - n.documentOrder : t.tabIndex - n.tabIndex;
}, wj = function(t) {
  return t.tagName === "INPUT";
}, QI = function(t) {
  return wj(t) && t.type === "hidden";
}, ZI = function(t) {
  var n = t.tagName === "DETAILS" && Array.prototype.slice.apply(t.children).some(function(r) {
    return r.tagName === "SUMMARY";
  });
  return n;
}, JI = function(t, n) {
  for (var r = 0; r < t.length; r++)
    if (t[r].checked && t[r].form === n)
      return t[r];
}, eT = function(t) {
  if (!t.name)
    return !0;
  var n = t.form || gj(t), r = function(a) {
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
  var i = JI(o, t.form);
  return !i || i === t;
}, tT = function(t) {
  return wj(t) && t.type === "radio";
}, nT = function(t) {
  return tT(t) && !eT(t);
}, Vg = function(t) {
  var n = t.getBoundingClientRect(), r = n.width, o = n.height;
  return r === 0 && o === 0;
}, rT = function(t, n) {
  var r = n.displayCheck, o = n.getShadowRoot;
  if (r === "full-native" && "checkVisibility" in t) {
    var i = t.checkVisibility({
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
    return !i;
  }
  var l = getComputedStyle(t), a = l.visibility;
  if (a === "hidden" || a === "collapse")
    return !0;
  var c = yr.call(t, "details>summary:first-of-type"), u = c ? t.parentElement : t;
  if (yr.call(u, "details:not([open]) *"))
    return !0;
  if (!r || r === "full" || // full-native can run this branch when it falls through in case
  // Element#checkVisibility is unsupported
  r === "full-native" || r === "legacy-full") {
    if (typeof o == "function") {
      for (var h = t; t; ) {
        var f = t.parentElement, m = gj(t);
        if (f && !f.shadowRoot && o(f) === !0)
          return Vg(t);
        t.assignedSlot ? t = t.assignedSlot : !f && m !== t.ownerDocument ? t = m.host : t = f;
      }
      t = h;
    }
    if (t.isConnected)
      return !t.getClientRects().length;
    if (r !== "legacy-full")
      return !0;
  } else if (r === "non-zero-area")
    return Vg(t);
  return !1;
}, oT = function(t) {
  if (/^(INPUT|BUTTON|SELECT|TEXTAREA)$/.test(t.tagName))
    for (var n = t.parentElement; n; ) {
      if (n.tagName === "FIELDSET" && n.disabled) {
        for (var r = 0; r < n.children.length; r++) {
          var o = n.children.item(r);
          if (o.tagName === "LEGEND")
            return yr.call(n, "fieldset[disabled] *") ? !0 : !o.contains(t);
        }
        return !0;
      }
      n = n.parentElement;
    }
  return !1;
}, Pa = function(t, n) {
  return !(n.disabled || QI(n) || rT(n, t) || // For a details element with a summary, the summary element gets the focus
  ZI(n) || oT(n));
}, gf = function(t, n) {
  return !(nT(n) || Tr(n) < 0 || !Pa(t, n));
}, sT = function(t) {
  var n = parseInt(t.getAttribute("tabindex"), 10);
  return !!(isNaN(n) || n >= 0);
}, Sj = function(t) {
  var n = [], r = [];
  return t.forEach(function(o, i) {
    var l = !!o.scopeParent, a = l ? o.scopeParent : o, c = YI(a, l), u = l ? Sj(o.candidates) : a;
    c === 0 ? l ? n.push.apply(n, u) : n.push(a) : r.push({
      documentOrder: i,
      tabIndex: c,
      item: o,
      isScope: l,
      content: u
    });
  }), r.sort(qI).reduce(function(o, i) {
    return i.isScope ? o.push.apply(o, i.content) : o.push(i.content), o;
  }, []).concat(n);
}, iT = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ra([t], n.includeContainer, {
    filter: gf.bind(null, n),
    flatten: !1,
    getShadowRoot: n.getShadowRoot,
    shadowRootFilter: sT
  }) : r = xj(t, n.includeContainer, gf.bind(null, n)), Sj(r);
}, lT = function(t, n) {
  n = n || {};
  var r;
  return n.getShadowRoot ? r = Ra([t], n.includeContainer, {
    filter: Pa.bind(null, n),
    flatten: !0,
    getShadowRoot: n.getShadowRoot
  }) : r = xj(t, n.includeContainer, Pa.bind(null, n)), r;
}, ho = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return yr.call(t, Na) === !1 || vj(t) ? !1 : gf(n, t);
}, aT = /* @__PURE__ */ pj.concat("iframe:not([inert]):not([inert] *)").join(","), Eu = function(t, n) {
  if (n = n || {}, !t)
    throw new Error("No node provided");
  return yr.call(t, aT) === !1 || vj(t) ? !1 : Pa(n, t);
};
/*!
* focus-trap 8.2.6
* @license MIT, https://github.com/focus-trap/focus-trap/blob/master/LICENSE
*/
function vf(e, t) {
  (t == null || t > e.length) && (t = e.length);
  for (var n = 0, r = Array(t); n < t; n++) r[n] = e[n];
  return r;
}
function cT(e) {
  if (Array.isArray(e)) return vf(e);
}
function Bg(e, t) {
  var n = typeof Symbol < "u" && e[Symbol.iterator] || e["@@iterator"];
  if (!n) {
    if (Array.isArray(e) || (n = jj(e)) || t) {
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
  var i, l = !0, a = !1;
  return {
    s: function() {
      n = n.call(e);
    },
    n: function() {
      var c = n.next();
      return l = c.done, c;
    },
    e: function(c) {
      a = !0, i = c;
    },
    f: function() {
      try {
        l || n.return == null || n.return();
      } finally {
        if (a) throw i;
      }
    }
  };
}
function uT(e, t, n) {
  return (t = mT(t)) in e ? Object.defineProperty(e, t, {
    value: n,
    enumerable: !0,
    configurable: !0,
    writable: !0
  }) : e[t] = n, e;
}
function dT(e) {
  if (typeof Symbol < "u" && e[Symbol.iterator] != null || e["@@iterator"] != null) return Array.from(e);
}
function fT() {
  throw new TypeError(`Invalid attempt to spread non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function Wg(e, t) {
  var n = Object.keys(e);
  if (Object.getOwnPropertySymbols) {
    var r = Object.getOwnPropertySymbols(e);
    t && (r = r.filter(function(o) {
      return Object.getOwnPropertyDescriptor(e, o).enumerable;
    })), n.push.apply(n, r);
  }
  return n;
}
function Hg(e) {
  for (var t = 1; t < arguments.length; t++) {
    var n = arguments[t] != null ? arguments[t] : {};
    t % 2 ? Wg(Object(n), !0).forEach(function(r) {
      uT(e, r, n[r]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(e, Object.getOwnPropertyDescriptors(n)) : Wg(Object(n)).forEach(function(r) {
      Object.defineProperty(e, r, Object.getOwnPropertyDescriptor(n, r));
    });
  }
  return e;
}
function hT(e) {
  return cT(e) || dT(e) || jj(e) || fT();
}
function pT(e, t) {
  if (typeof e != "object" || !e) return e;
  var n = e[Symbol.toPrimitive];
  if (n !== void 0) {
    var r = n.call(e, t);
    if (typeof r != "object") return r;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(e);
}
function mT(e) {
  var t = pT(e, "string");
  return typeof t == "symbol" ? t : t + "";
}
function jj(e, t) {
  if (e) {
    if (typeof e == "string") return vf(e, t);
    var n = {}.toString.call(e).slice(8, -1);
    return n === "Object" && e.constructor && (n = e.constructor.name), n === "Map" || n === "Set" ? Array.from(e) : n === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(n) ? vf(e, t) : void 0;
  }
}
var Es = /* @__PURE__ */ new WeakMap(), Jn = /* @__PURE__ */ new WeakMap(), Nu = function(t) {
  var n = t == null ? void 0 : t.preexistingTrap;
  if (n) {
    var r = Jn.get(n);
    r === 1 ? Jn.delete(n) : Jn.set(n, r - 1), t.preexistingTrap = void 0;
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
}, gT = function(t) {
  return t.tagName && t.tagName.toLowerCase() === "input" && typeof t.select == "function";
}, vT = function(t) {
  return (t == null ? void 0 : t.key) === "Escape" || (t == null ? void 0 : t.key) === "Esc" || (t == null ? void 0 : t.keyCode) === 27;
}, Ks = function(t) {
  return (t == null ? void 0 : t.key) === "Tab" || (t == null ? void 0 : t.keyCode) === 9;
}, xT = function(t) {
  return Ks(t) && !t.shiftKey;
}, yT = function(t) {
  return Ks(t) && t.shiftKey;
}, Ug = function(t) {
  return setTimeout(t, 0);
}, Ns = function(t) {
  for (var n = arguments.length, r = new Array(n > 1 ? n - 1 : 0), o = 1; o < n; o++)
    r[o - 1] = arguments[o];
  return typeof t == "function" ? t.apply(void 0, r) : t;
}, ml = function(t) {
  return t.target.shadowRoot && typeof t.composedPath == "function" ? t.composedPath()[0] : t.target;
}, wT = [], ST = function(t, n) {
  var r = (n == null ? void 0 : n.document) || document, o = (n == null ? void 0 : n.trapStack) || wT, i = Hg({
    returnFocusOnDeactivate: !0,
    escapeDeactivates: !0,
    delayInitialFocus: !0,
    delayReturnFocus: !0,
    isolateSubtrees: !1,
    isKeyForward: xT,
    isKeyBackward: yT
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
  }, a, c = function(N, _, L) {
    return N && N[_] !== void 0 ? N[_] : i[L || _];
  }, u = function(N, _) {
    var L = typeof (_ == null ? void 0 : _.composedPath) == "function" ? _.composedPath() : void 0;
    return l.containerGroups.findIndex(function(O) {
      var T = O.container, A = O.tabbableNodes;
      return T.contains(N) || // fall back to explicit tabbable search which will take into consideration any
      //  web components if the `tabbableOptions.getShadowRoot` option was used for
      //  the trap, enabling shadow DOM support in tabbable (`Node.contains()` doesn't
      //  look inside web components even if open)
      (L == null ? void 0 : L.includes(T)) || A.find(function(I) {
        return I === N;
      });
    });
  }, h = function(N) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : {}, L = _.hasFallback, O = L === void 0 ? !1 : L, T = _.params, A = T === void 0 ? [] : T, I = i[N];
    if (typeof I == "function" && (I = I.apply(void 0, hT(A))), I === !0 && (I = void 0), !I) {
      if (I === void 0 || I === !1)
        return I;
      throw new Error("`".concat(N, "` was specified but was not a node, or did not return a node"));
    }
    var $ = I;
    if (typeof I == "string") {
      try {
        $ = r.querySelector(I);
      } catch (F) {
        throw new Error("`".concat(N, '` appears to be an invalid selector; error="').concat(F.message, '"'), {
          cause: F
        });
      }
      if (!$ && !O)
        throw new Error("`".concat(N, "` as selector refers to no known node"));
    }
    return $;
  }, f = function(N) {
    var _ = N.activeElement;
    return _ ? _.shadowRoot && _.shadowRoot.activeElement !== null ? f(_.shadowRoot) : _ : null;
  }, m = function() {
    var N = h("initialFocus", {
      hasFallback: !0
    });
    if (N === !1)
      return !1;
    if (N === void 0 || N && !Eu(N, i.tabbableOptions)) {
      var _ = f(r);
      if (u(_) >= 0)
        N = _;
      else {
        var L = l.tabbableGroups[0], O = L && L.firstTabbableNode;
        N = O || h("fallbackFocus");
      }
    } else N === null && (N = h("fallbackFocus"));
    if (!N)
      throw new Error("Your focus-trap needs to have at least one focusable element");
    return N;
  }, d = function() {
    if (l.containerGroups = l.containers.map(function(N) {
      var _ = iT(N, i.tabbableOptions), L = lT(N, i.tabbableOptions), O = _.length > 0 ? _[0] : void 0, T = _.length > 0 ? _[_.length - 1] : void 0, A = L.find(function(F) {
        return ho(F);
      }), I = L.slice().reverse().find(function(F) {
        return ho(F);
      }), $ = !!_.find(function(F) {
        return Tr(F) > 0;
      });
      return {
        container: N,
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
          var K = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !0, H = _.indexOf(V);
          return H < 0 ? K ? L.slice(L.indexOf(V) + 1).find(function(G) {
            return ho(G);
          }) : L.slice(0, L.indexOf(V)).reverse().find(function(G) {
            return ho(G);
          }) : _[H + (K ? 1 : -1)];
        }
      };
    }), l.tabbableGroups = l.containerGroups.filter(function(N) {
      return N.tabbableNodes.length > 0;
    }), l.tabbableGroups.length <= 0 && !h("fallbackFocus"))
      throw new Error("Your focus-trap must have at least one container with at least one tabbable node in it at all times");
    if (l.containerGroups.find(function(N) {
      return N.posTabIndexesFound;
    }) && l.containerGroups.length > 1)
      throw new Error("At least one node with a positive tabindex was found in one of your focus-trap's multiple containers. Positive tabindexes are only supported in single-container focus-traps.");
  }, v = function(N) {
    if (N !== !1) {
      if (N === f(r)) {
        l.mostRecentlyFocusedNode = N;
        return;
      }
      if (!N || !N.focus) {
        v(m());
        return;
      }
      N.focus({
        preventScroll: !!i.preventScroll
      }), l.mostRecentlyFocusedNode = N, gT(N) && N.select();
    }
  }, y = function(N) {
    var _ = h("setReturnFocus", {
      params: [N]
    });
    return _ || (_ === !1 ? !1 : N);
  }, j = function(N) {
    var _ = N.target, L = N.event, O = N.isBackward, T = O === void 0 ? !1 : O;
    _ = _ || ml(L), d();
    var A = null;
    if (l.tabbableGroups.length > 0) {
      var I = u(_, L), $ = I >= 0 ? l.containerGroups[I] : void 0;
      if (I < 0)
        T ? A = l.tabbableGroups[l.tabbableGroups.length - 1].lastTabbableNode : A = l.tabbableGroups[0].firstTabbableNode;
      else if (T) {
        var F = l.tabbableGroups.findIndex(function(oe) {
          var me = oe.firstTabbableNode;
          return _ === me;
        });
        if (F < 0 && ($.container === _ || Eu(_, i.tabbableOptions) && !ho(_, i.tabbableOptions) && !$.nextTabbableNode(_, !1)) && (F = Math.max(0, l.tabbableGroups.findIndex(function(oe) {
          return l.containerGroups.indexOf(oe) >= I;
        }))), F >= 0) {
          var V = F === 0 ? l.tabbableGroups.length - 1 : F - 1, K = l.tabbableGroups[V];
          A = Tr(_) >= 0 ? K.lastTabbableNode : K.lastDomTabbableNode;
        } else Ks(L) || (A = $.nextTabbableNode(_, !1));
      } else {
        var H = l.tabbableGroups.findIndex(function(oe) {
          var me = oe.lastTabbableNode;
          return _ === me;
        });
        if (H < 0 && ($.container === _ || Eu(_, i.tabbableOptions) && !ho(_, i.tabbableOptions) && !$.nextTabbableNode(_))) {
          var G = l.tabbableGroups.findIndex(function(oe) {
            return l.containerGroups.indexOf(oe) > I;
          });
          H = G > 0 ? G - 1 : l.tabbableGroups.length - 1;
        }
        if (H >= 0) {
          var q = H === l.tabbableGroups.length - 1 ? 0 : H + 1, le = l.tabbableGroups[q];
          A = Tr(_) >= 0 ? le.firstTabbableNode : le.firstDomTabbableNode;
        } else Ks(L) || (A = $.nextTabbableNode(_));
      }
    } else
      A = h("fallbackFocus");
    return A;
  }, x = function(N) {
    var _ = ml(N);
    if (!(u(_, N) >= 0)) {
      if (Ns(i.clickOutsideDeactivates, N)) {
        a.deactivate({
          // NOTE: by setting `returnFocus: false`, deactivate() will do nothing,
          //  which will result in the outside click setting focus to the node
          //  that was clicked (and if not focusable, to "nothing"); by setting
          //  `returnFocus: true`, we'll attempt to re-focus the node originally-focused
          //  on activation (or the configured `setReturnFocus` node), whether the
          //  outside click was on a focusable node or not
          returnFocus: i.returnFocusOnDeactivate
        });
        return;
      }
      Ns(i.allowOutsideClick, N) || N.preventDefault();
    }
  }, g = function(N) {
    var _ = ml(N), L = u(_, N) >= 0;
    if (L || _ instanceof Document)
      L && (l.mostRecentlyFocusedNode = _);
    else {
      N.stopImmediatePropagation();
      var O, T = !0;
      if (l.mostRecentlyFocusedNode)
        if (Tr(l.mostRecentlyFocusedNode) > 0) {
          var A = u(l.mostRecentlyFocusedNode), I = l.containerGroups[A].tabbableNodes;
          if (I.length > 0) {
            var $ = I.findIndex(function(F) {
              return F === l.mostRecentlyFocusedNode;
            });
            $ >= 0 && (i.isKeyForward(l.recentNavEvent) ? $ + 1 < I.length && (O = I[$ + 1], T = !1) : $ - 1 >= 0 && (O = I[$ - 1], T = !1));
          }
        } else
          l.containerGroups.some(function(F) {
            return F.tabbableNodes.some(function(V) {
              return Tr(V) > 0;
            });
          }) || (T = !1);
      else
        T = !1;
      T && (O = j({
        // move FROM the MRU node, not event-related node (which will be the node that is
        //  outside the trap causing the focus escape we're trying to fix)
        target: l.mostRecentlyFocusedNode,
        isBackward: i.isKeyBackward(l.recentNavEvent)
      })), v(O || l.mostRecentlyFocusedNode || m());
    }
    l.recentNavEvent = void 0;
  }, w = function(N) {
    var _ = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !1;
    l.recentNavEvent = N;
    var L = j({
      event: N,
      isBackward: _
    });
    L && (Ks(N) && N.preventDefault(), v(L));
  }, b = function(N) {
    (i.isKeyForward(N) || i.isKeyBackward(N)) && w(N, i.isKeyBackward(N));
  }, C = function(N) {
    vT(N) && Ns(i.escapeDeactivates, N) !== !1 && (N.preventDefault(), a.deactivate());
  }, E = function(N) {
    var _ = ml(N);
    u(_, N) >= 0 || Ns(i.clickOutsideDeactivates, N) || Ns(i.allowOutsideClick, N) || (N.preventDefault(), N.stopImmediatePropagation());
  }, k = function() {
    if (l.active && (un.activateTrap(o, a), !l.paused)) {
      var N;
      if (i.delayInitialFocus)
        N = new Promise(function(_) {
          l.delayInitialFocusTimer = Ug(function() {
            v(m()), _();
          });
        });
      else if (v(m()), !l.active || l.paused)
        return;
      return r.addEventListener("focusin", g, !0), r.addEventListener("mousedown", x, {
        capture: !0,
        passive: !1
      }), r.addEventListener("touchstart", x, {
        capture: !0,
        passive: !1
      }), r.addEventListener("click", E, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", b, {
        capture: !0,
        passive: !1
      }), r.addEventListener("keydown", C), N;
    }
  }, S = function(N) {
    l.active && !l.paused && a._setSubtreeIsolation(!1), l.adjacentElements.clear(), l.alreadySilent.clear();
    var _ = /* @__PURE__ */ new Set(), L = /* @__PURE__ */ new Set(), O = Bg(N), T;
    try {
      for (O.s(); !(T = O.n()).done; ) {
        var A = T.value;
        _.add(A);
        for (var I = typeof ShadowRoot < "u" && A.getRootNode() instanceof ShadowRoot, $ = A; $; ) {
          _.add($);
          var F = $.parentElement, V = [];
          F ? V = F.children : !F && I && (V = $.getRootNode().children, F = $.getRootNode().host, I = typeof ShadowRoot < "u" && F.getRootNode() instanceof ShadowRoot);
          var K = Bg(V), H;
          try {
            for (K.s(); !(H = K.n()).done; ) {
              var G = H.value;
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
      return r.removeEventListener("focusin", g, !0), r.removeEventListener("mousedown", x, !0), r.removeEventListener("touchstart", x, !0), r.removeEventListener("click", E, !0), r.removeEventListener("keydown", b, !0), r.removeEventListener("keydown", C), a;
  }, R = function(N) {
    var _ = l.mostRecentlyFocusedNode;
    if (_) {
      var L = N.some(function(T) {
        var A = Array.from(T.removedNodes);
        return A.some(function(I) {
          return I === _ || typeof I.contains == "function" && I.contains(_);
        });
      });
      if (L && l.containers.some(function(T) {
        return T == null ? void 0 : T.isConnected;
      })) {
        d();
        var O = m();
        v(O);
      }
    }
  }, D = typeof window < "u" && "MutationObserver" in window ? new MutationObserver(R) : void 0, z = function() {
    D && (D.disconnect(), l.active && !l.paused && l.containers.map(function(N) {
      D.observe(N, {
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
    activate: function(N) {
      if (l.active)
        return this;
      var _ = {};
      l.activation = _, Es.set(r, {});
      var L = c(N, "onActivate"), O = c(N, "onPostActivate"), T = c(N, "checkCanFocusTrap"), A = un.getActiveTrap(o), I = !1;
      if (A && !A.paused) {
        var $;
        ($ = A._setSubtreeIsolation) === null || $ === void 0 || $.call(A, !1), I = !0, _.preexistingTrap = A, Jn.set(A, (Jn.get(A) || 0) + 1);
      }
      try {
        T || d(), l.active = !0, l.paused = !1, l.nodeFocusedBeforeActivation = f(r), L == null || L({
          trap: a
        });
        var F = function() {
          if (!(!l.active || l.activation !== _)) {
            T && d();
            var H = function() {
              !l.active || l.activation !== _ || (l.paused || a._setSubtreeIsolation(!0), z(), O == null || O({
                trap: a
              }));
            };
            Nu(_);
            var G = k();
            G ? G.then(H) : H();
          }
        };
        if (T)
          return T(l.containers.concat()).then(F, F), this;
        F();
      } catch (K) {
        if (Nu(_), A === un.getActiveTrap(o) && I && !Jn.has(A)) {
          var V;
          (V = A._setSubtreeIsolation) === null || V === void 0 || V.call(A, !0);
        }
        throw K;
      }
      return this;
    },
    deactivate: function(N) {
      var _;
      if (!l.active)
        return this;
      var L = Hg({
        onDeactivate: i.onDeactivate,
        onPostDeactivate: i.onPostDeactivate,
        checkCanReturnFocus: i.checkCanReturnFocus
      }, N);
      clearTimeout(l.delayInitialFocusTimer), l.delayInitialFocusTimer = void 0, l.unpausing = void 0, l.paused || a._setSubtreeIsolation(!1), l.alreadySilent.clear(), M(), l.active = !1, l.paused = !1, z();
      var O = l.activation, T = {};
      Es.set(r, T), un.deactivateTrap(o, a);
      var A = (_ = l.activation) === null || _ === void 0 ? void 0 : _.preexistingTrap;
      if (Nu(l.activation), !Jn.has(A) && A === un.getActiveTrap(o) && A !== null && A !== void 0 && A.active && !A.paused) {
        var I;
        (I = A._setSubtreeIsolation) === null || I === void 0 || I.call(A, !0);
      }
      var $ = c(L, "onDeactivate"), F = c(L, "onPostDeactivate"), V = c(L, "checkCanReturnFocus"), K = c(L, "delayReturnFocus"), H = c(L, "returnFocus", "returnFocusOnDeactivate");
      $ == null || $({
        trap: a
      });
      var G = function() {
        if (H && l.activation === O && Es.get(r) === T) {
          var oe = y(l.nodeFocusedBeforeActivation);
          l.activation === O && Es.get(r) === T && v(oe);
        }
        F == null || F({
          trap: a
        });
      }, q = function() {
        K && H ? Ug(G) : G();
      };
      return H && V ? (V(y(l.nodeFocusedBeforeActivation)).then(q, q), this) : (q(), this);
    },
    pause: function(N) {
      return l.active ? (l.manuallyPaused = !0, this._setPausedState(!0, N)) : this;
    },
    unpause: function(N) {
      return l.active ? (l.manuallyPaused = !1, o[o.length - 1] !== this ? this : (l.paused && Es.set(r, {}), this._setPausedState(!1, N))) : this;
    },
    updateContainerElements: function(N) {
      var _ = [].concat(N).filter(Boolean);
      return l.containers = _.map(function(L) {
        return typeof L == "string" ? r.querySelector(L) : L;
      }), i.isolateSubtrees && S(l.containers), l.active && (d(), l.paused || a._setSubtreeIsolation(!0)), z(), this;
    }
  }, Object.defineProperties(a, {
    _isManuallyPaused: {
      value: function() {
        return l.manuallyPaused;
      }
    },
    _setPausedState: {
      value: function(N, _) {
        if (l.paused === N)
          return this;
        if (l.paused = N, N) {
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
              d();
              var V = function() {
                l.unpausing === I && (Jn.has(a) || a._setSubtreeIsolation(!0), z(), A == null || A({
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
      value: function(N) {
        if (i.isolateSubtrees) {
          if (l.subtreeIsolated === N)
            return;
          l.subtreeIsolated = N, l.adjacentElements.forEach(function(_) {
            var L;
            if (N)
              switch (i.isolateSubtrees) {
                case "aria-hidden":
                  (_.ariaHidden === "true" || ((L = _.getAttribute("aria-hidden")) === null || L === void 0 ? void 0 : L.toLowerCase()) === "true") && l.alreadySilent.add(_), _.setAttribute("aria-hidden", "true");
                  break;
                default:
                  (_.inert || _.hasAttribute("inert")) && l.alreadySilent.add(_), _.setAttribute("inert", !0);
                  break;
              }
            else if (!l.alreadySilent.has(_)) switch (i.isolateSubtrees) {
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
function bj(e, t) {
  p.useEffect(() => {
    const n = e.current;
    if (!n) return;
    const r = ST(n, {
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
function Gg({ title: e, items: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("h3", { children: e }),
    /* @__PURE__ */ s.jsx("div", { className: "cards", children: t.map((r) => /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
        /* @__PURE__ */ s.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: r.icon.length ? /* @__PURE__ */ s.jsx(uj, { nodes: r.icon }) : r.name.charAt(0) }),
        /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: r.name }),
        /* @__PURE__ */ s.jsx(
          xS,
          {
            className: "jc-switch",
            checked: r.on,
            "aria-label": r.name + "开关",
            onCheckedChange: () => n.onBuiltinToggle(r.kind, r.name)
          }
        )
      ] }),
      /* @__PURE__ */ s.jsx("p", { children: r.description }),
      r.category ? /* @__PURE__ */ s.jsx("span", { className: "chip", children: r.category }) : null,
      " ",
      /* @__PURE__ */ s.jsx("span", { className: "chip", children: r.on ? r.onLabel : "已停用" })
    ] }, r.kind + ":" + r.name)) })
  ] }) : null;
}
function jT({ k: e, snap: t, bridge: n }) {
  const [r, o] = p.useState(""), i = e.usedBy == null ? "绑定表读取失败" : e.usedBy.length ? "已绑：" + e.usedBy.join("、") : "未绑定员工", l = t.employees.some((c) => c.id === r) ? r : t.employees[0] ? t.employees[0].id : "", a = (c) => {
    c.target.closest("button,select,input,a") || n.onSkillDetail(e.name);
  };
  return /* @__PURE__ */ s.jsxs(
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
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: e.name }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", "data-sk-risk": e.risk, children: e.riskLabel }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: e.enabled ? "已启用" : "已停用" }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: e.executionAllowed ? "可运行（已授权）" : "不可直接运行" })
        ] }),
        /* @__PURE__ */ s.jsx("p", { children: e.description }),
        /* @__PURE__ */ s.jsxs("p", { children: [
          i,
          e.permissions.length ? " · 权限：" + e.permissions.join("、") : "",
          e.riskNote ? " · " + e.riskNote : "",
          e.runtimeDetail ? " · " + e.runtimeDetail : ""
        ] }),
        e.testResult ? /* @__PURE__ */ s.jsxs("p", { "data-sk-test": e.id, children: [
          "测试：",
          e.testResult
        ] }) : null,
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip tap-main",
              onClick: () => n.onSkillDetail(e.name),
              children: "查看详情"
            }
          ),
          e.enabled ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillDisable(e.id),
              children: "停用"
            }
          ) : /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillEnable(e.id),
              children: "启用"
            }
          ),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => n.onSkillTest(e.id),
              children: "测试"
            }
          ),
          t.employees.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx(
              te,
              {
                "aria-label": "绑定员工",
                value: l,
                onValueChange: (c) => o(c),
                searchable: !0,
                children: t.employees.map((c) => /* @__PURE__ */ s.jsx("option", { value: c.id, children: c.name }, c.id))
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                onClick: () => n.onSkillBind(e.id, l),
                children: "绑定员工"
              }
            )
          ] }) : null,
          (e.usedBy || []).map((c) => /* @__PURE__ */ s.jsxs(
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
function Kg({ preview: e, truncated: t }) {
  return e ? /* @__PURE__ */ s.jsxs("details", { className: "adv-group jc-draft-preview", children: [
    /* @__PURE__ */ s.jsx("summary", { children: "草稿内容" }),
    /* @__PURE__ */ s.jsxs("pre", { className: "jc-draft-pre", children: [
      e,
      t ? `
…（预览截断，全文在后端）` : ""
    ] })
  ] }) : null;
}
function bT({ d: e, bridge: t }) {
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs("details", { className: "adv-group jc-draft-box", open: e.open, children: [
      /* @__PURE__ */ s.jsx("summary", { children: e.live ? e.head : "待审草稿" }),
      e.live ? e.error ? /* @__PURE__ */ s.jsx(
        Ln,
        {
          className: "sub jc-mt2",
          text: "草稿队列读取失败：" + e.error,
          onRetry: () => t.onDraftRetry()
        }
      ) : e.loaded ? !e.pending.length && !e.cards.length ? /* @__PURE__ */ s.jsx(
        Se,
        {
          className: "sub jc-mt2",
          text: "暂无待审草稿。员工自写的技能草稿经校验后会出现在这里，批准后员工默认可用。"
        }
      ) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        e.pending.map((n) => /* @__PURE__ */ s.jsxs("div", { className: "set-row jc-draft-row", children: [
          /* @__PURE__ */ s.jsxs("div", { className: "tx", children: [
            /* @__PURE__ */ s.jsx("b", { children: n.name }),
            n.blocked ? /* @__PURE__ */ s.jsx("span", { className: "chip", children: "不可批" }) : null,
            /* @__PURE__ */ s.jsx("small", { children: n.description }),
            /* @__PURE__ */ s.jsx("small", { children: n.meta }),
            /* @__PURE__ */ s.jsx(
              Kg,
              {
                preview: n.preview,
                truncated: n.previewTruncated
              }
            )
          ] }),
          /* @__PURE__ */ s.jsxs("span", { className: "jc-draft-acts", children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip primary",
                disabled: n.blocked || n.busy,
                onClick: () => t.onDraftDecide(n.id, !0),
                children: n.busy ? "处理中…" : "批准"
              }
            ),
            /* @__PURE__ */ s.jsx(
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
        e.cards.map((n) => /* @__PURE__ */ s.jsxs("div", { className: "card", "data-approval-id": n.approvalId, children: [
          /* @__PURE__ */ s.jsxs("div", { className: "k", children: [
            "技能草稿待审",
            n.blocked ? " · 不可批" : ""
          ] }),
          /* @__PURE__ */ s.jsx("b", { children: n.title }),
          n.description ? /* @__PURE__ */ s.jsx("div", { children: n.description }) : null,
          /* @__PURE__ */ s.jsxs("div", { className: "jc-draft-meta", children: [
            n.reason,
            n.meta ? " · " + n.meta : ""
          ] }),
          /* @__PURE__ */ s.jsx(
            Kg,
            {
              preview: n.preview,
              truncated: n.previewTruncated
            }
          ),
          /* @__PURE__ */ s.jsxs("div", { className: "mh-actions", children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip primary",
                disabled: n.blocked || n.busy,
                onClick: () => t.onDraftCardDecide(n.approvalId, !0),
                children: n.busy ? "处理中…" : "批准"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                disabled: n.busy,
                onClick: () => t.onDraftCardDecide(n.approvalId, !1),
                children: "拒绝"
              }
            ),
            /* @__PURE__ */ s.jsx(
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
            /* @__PURE__ */ s.jsx(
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
      ] }) : /* @__PURE__ */ s.jsx(xn, { label: "正在从后端读取…", rows: 2, className: "jc-mt2" }) : /* @__PURE__ */ s.jsx("p", { className: "sub jc-mt2", children: "原型模式未连接后端，连接后在这里审核员工自写的技能草稿。" })
    ] }),
    e.approved.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("h3", { children: "自写技能（已批准，默认可用）" }),
      /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.approved.map((n) => /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ s.jsx("b", { children: n.name }),
        /* @__PURE__ */ s.jsxs("p", { children: [
          "自写技能 · ",
          n.description || "已批准注册"
        ] }),
        /* @__PURE__ */ s.jsx("span", { className: "chip", children: "默认可用" })
      ] }, n.name)) })
    ] }) : null
  ] });
}
function CT({ snap: e, bridge: t }) {
  const [n, r] = p.useState(e.q), [o, i] = p.useState("");
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    e.tab !== "skills" ? /* @__PURE__ */ s.jsx("div", { className: "jc-card-acts jc-mb", children: [["tools", "聊天工具"], ["mcp", "外部工具接口"]].map((l) => /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "chip",
        "aria-pressed": e.tab === l[0],
        onClick: () => t.onTab(l[0]),
        children: l[1]
      },
      l[0]
    )) }) : null,
    e.err ? /* @__PURE__ */ s.jsx("p", { role: "alert", children: e.err }) : null,
    e.tab === "skills" && e.drafts ? /* @__PURE__ */ s.jsx(bT, { d: e.drafts, bridge: t }) : null,
    e.tab === "skills" ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts jc-mb", children: [
        /* @__PURE__ */ s.jsx(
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
        /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => t.onSkillAdd(), children: "＋ 新建技能" }),
        /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => {
          i("正在读取技能库分类与用量…"), t.onLibraryStats().then(i);
        }, children: "技能库分类与用量" })
      ] }),
      o ? o.split(`
`).map((l, a) => /* @__PURE__ */ s.jsx("p", { role: "status", children: l }, a)) : null,
      e.skills.length ? /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.skills.map((l) => /* @__PURE__ */ s.jsx(jT, { k: l, snap: e, bridge: t }, l.id)) }) : n ? /* @__PURE__ */ s.jsx(Se, { variant: "page", title: "没找到这个技能" }) : null,
      e.live && e.library.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("h3", { children: "本地技能库" }),
        /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.library.map((l) => /* @__PURE__ */ s.jsxs(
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
              /* @__PURE__ */ s.jsx("b", { children: l.name }),
              /* @__PURE__ */ s.jsx("p", { children: l.description }),
              /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.installed ? "已安装" : "未安装" }),
              l.updateAvailable ? /* @__PURE__ */ s.jsx("span", { className: "chip", children: "有更新" }) : null
            ]
          },
          l.name
        )) })
      ] }) : null,
      /* @__PURE__ */ s.jsx(
        Gg,
        {
          title: "内置技能",
          items: e.builtinSkills,
          bridge: t
        }
      )
    ] }) : e.tab === "tools" ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      e.tools.length ? /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.tools.map((l) => /* @__PURE__ */ s.jsxs(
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
            /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
              /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: l.name }),
              /* @__PURE__ */ s.jsxs("span", { className: "chip", children: [
                l.grade,
                " 档 · ",
                l.riskLabel
              ] }),
              l.available ? /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.enabled ? "已启用" : "已停用" }) : /* @__PURE__ */ s.jsx("span", { className: "chip", children: "暂未开放" })
            ] }),
            /* @__PURE__ */ s.jsx("p", { children: l.description }),
            !l.available && l.unavailableReason ? /* @__PURE__ */ s.jsx("p", { children: l.unavailableReason }) : null,
            l.permission ? /* @__PURE__ */ s.jsx("p", { children: l.permission }) : null,
            /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
              /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "chip tap-main",
                  onClick: () => t.onToolDetail(l.name),
                  children: "查看详情"
                }
              ),
              l.available ? l.enabled ? /* @__PURE__ */ s.jsx(
                "button",
                {
                  className: "chip",
                  onClick: () => t.onToolDisable(l.id),
                  children: "停用"
                }
              ) : /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsx(
        Gg,
        {
          title: "内置工具",
          items: e.builtinTools,
          bridge: t
        }
      )
    ] }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("div", { className: "jc-mb", children: /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => t.onMcpAdd(), children: "＋ 添加外部工具接口" }) }),
      e.servers.length ? /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.servers.map((l) => /* @__PURE__ */ s.jsxs("div", { className: "card", "data-sk-server": l.name, children: [
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: l.name }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.transport || "stdio" }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.enabled ? "已启用" : "已停用" }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.bound ? "已绑空间/员工" : "机主专用（未绑定）" })
        ] }),
        /* @__PURE__ */ s.jsxs("p", { children: [
          l.discoveredTools.length ? "已发现工具：" + l.discoveredTools.join("、") : "尚未发现工具",
          l.url ? " · " + l.url : "",
          l.command ? " · " + l.command : ""
        ] }),
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
          l.enabled ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEnable(l.name, !1),
              children: "停用"
            }
          ) : /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEnable(l.name, !0),
              children: "启用"
            }
          ),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpDiscover(l.name),
              children: "发现工具"
            }
          ),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpEdit(l.name),
              children: "编辑"
            }
          ),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpDelete(l.name),
              children: "删除"
            }
          )
        ] })
      ] }, l.name)) }) : /* @__PURE__ */ s.jsx(
        Se,
        {
          variant: "page",
          title: "还没有外部工具接口",
          text: "从下方常用服务添加，或点上方添加自定义。未绑定的服务只有你能用，员工看不到；密钥走保险库，不在此填写。"
        }
      ),
      e.presetsErr ? /* @__PURE__ */ s.jsx("p", { role: "alert", children: e.presetsErr }) : null,
      e.presets.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("h3", { children: "常用服务" }),
        /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.presets.map((l) => /* @__PURE__ */ s.jsxs("div", { className: "card", "data-mcp-preset": l.id, children: [
          /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
            /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: l.title }),
            /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.status === "connected" ? "已连接 · " + l.discoveredTools.length + " 个工具" : l.status === "enabled_undiscovered" ? "已启用 · 未发现工具" : l.status === "added_disabled" ? "已添加 · 已停用" : "未连接" }),
            l.requiresCredential ? /* @__PURE__ */ s.jsx("span", { className: "chip", children: l.credentialConfigured === !0 ? "令牌已存保险库" : l.credentialConfigured === !1 ? "需令牌 · 保险库未配" : "需令牌 · 无法确认" }) : null
          ] }),
          /* @__PURE__ */ s.jsxs("p", { children: [
            l.description,
            " · ",
            l.commandLine
          ] }),
          /* @__PURE__ */ s.jsx("div", { className: "jc-card-acts", children: l.added ? /* @__PURE__ */ s.jsx("button", { className: "chip", disabled: !0, children: "已添加" }) : /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onMcpPresetInstall(l.id),
              children: "添加"
            }
          ) })
        ] }, l.id)) })
      ] }) : e.live ? null : /* @__PURE__ */ s.jsx("p", { children: "演示模式未连接后端，常用服务目录不显示假数据。" })
    ] })
  ] });
}
function xD(e, t, n) {
  return ro(e, /* @__PURE__ */ s.jsx(CT, { snap: t, bridge: n }));
}
function Gn({ title: e, err: t, children: n, acts: r }) {
  const o = p.useRef(null);
  return bj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ s.jsxs(
    "div",
    {
      ref: o,
      role: "dialog",
      "aria-modal": "true",
      "aria-label": e,
      tabIndex: -1,
      children: [
        /* @__PURE__ */ s.jsx("h3", { children: e }),
        n,
        /* @__PURE__ */ s.jsx("p", { role: "alert", children: t }),
        /* @__PURE__ */ s.jsx("div", { className: "acts jc-card-acts", children: r })
      ]
    }
  );
}
function kT({ modal: e, live: t, bridge: n }) {
  const r = e.kind === "mcp-edit" ? e.server : null, [o, i] = p.useState(""), [l, a] = p.useState(r ? r.name : ""), [c, u] = p.useState(""), [h, f] = p.useState(
    r && r.transport || "stdio"
  ), [m, d] = p.useState(r ? r.command : ""), [v, y] = p.useState(r ? r.url : ""), [j, x] = p.useState(r ? r.spaceId : ""), g = async (S) => i(await S), w = /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" }), b = /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), [C, E] = p.useState("");
  if (e.kind === "skill-detail") {
    const S = e.skill, M = S.usedBy == null ? "绑定表读取失败" : S.usedBy.length ? "已绑：" + S.usedBy.join("、") : "未绑定员工";
    return /* @__PURE__ */ s.jsxs(Gn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      w,
      S.enabled ? /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillDisable(S.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onSkillEnable(S.id),
          children: "启用"
        }
      ),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onSkillTest(S.id),
          children: "测试"
        }
      ),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => {
        E("正在读取审计记录…"), n.onSkillAudit(S.id).then(E);
      }, children: "审计记录" })
    ] }), children: [
      /* @__PURE__ */ s.jsx("p", { children: S.description }),
      /* @__PURE__ */ s.jsxs("p", { children: [
        "风险：",
        S.riskLabel || "未知",
        " · ",
        S.enabled ? "已启用" : "已停用",
        " · ",
        S.executionAllowed ? "可运行（已授权）" : "不可直接运行"
      ] }),
      /* @__PURE__ */ s.jsxs("p", { children: [
        M,
        S.permissions.length ? " · 权限：" + S.permissions.join("、") : "",
        S.riskNote ? " · " + S.riskNote : ""
      ] }),
      /* @__PURE__ */ s.jsx("p", { children: "技能脚本不在此直接运行：首跑走审批，批准后才执行。" }),
      C && C.split(`
`).map((R, D) => /* @__PURE__ */ s.jsx("p", { children: R }, D))
    ] });
  }
  if (e.kind === "library-detail") {
    const S = e.item;
    return /* @__PURE__ */ s.jsxs(Gn, { title: S.name + " · 技能详情", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      w,
      !S.installed || S.updateAvailable ? /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onLibraryInstall(S.name),
          children: S.installed ? "更新" : "安装"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ s.jsx("p", { children: S.description }),
      /* @__PURE__ */ s.jsxs("p", { children: [
        S.version ? "版本 " + S.version + " · " : "",
        S.installed ? "已安装" : "未安装",
        S.updateAvailable ? " · 有更新" : ""
      ] }),
      /* @__PURE__ */ s.jsx("p", { children: "安装后未启用，首跑须你批准。" })
    ] });
  }
  if (e.kind === "tool-detail") {
    const S = e.tool;
    return /* @__PURE__ */ s.jsxs(Gn, { title: S.name + " · 工具详情", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      w,
      S.available ? S.enabled ? /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          onClick: () => n.onToolDisable(S.id),
          children: "停用"
        }
      ) : /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => n.onToolEnable(S.id),
          children: "启用"
        }
      ) : null
    ] }), children: [
      /* @__PURE__ */ s.jsx("p", { children: S.description }),
      /* @__PURE__ */ s.jsxs("p", { children: [
        S.grade,
        " 档 · ",
        S.riskLabel,
        " · ",
        S.available ? S.enabled ? "已启用" : "已停用" : "暂未开放"
      ] }),
      !S.available && S.unavailableReason ? /* @__PURE__ */ s.jsx("p", { children: S.unavailableReason }) : null,
      S.permission ? /* @__PURE__ */ s.jsx("p", { children: S.permission }) : null
    ] });
  }
  if (e.kind === "skill-add")
    return /* @__PURE__ */ s.jsxs(Gn, { title: "新建技能", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      b,
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onSkillAddSave(l, c)),
          children: "新建"
        }
      )
    ] }), children: [
      /* @__PURE__ */ s.jsx("p", { children: t ? "先登记名称与说明，启用与首跑另行审批。" : "演示模式只留本地内存。" }),
      /* @__PURE__ */ s.jsx("label", { children: "名称" }),
      /* @__PURE__ */ s.jsx(
        "input",
        {
          "aria-label": "名称",
          type: "text",
          value: l,
          onChange: (S) => a(S.target.value)
        }
      ),
      /* @__PURE__ */ s.jsx("label", { children: "说明" }),
      /* @__PURE__ */ s.jsx(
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
    return /* @__PURE__ */ s.jsx(
      Gn,
      {
        title: "确认启用" + e.riskLabel + "技能",
        err: o,
        acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          b,
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "btn-p",
              onClick: () => void g(n.onSkillEnableConfirm(e.id)),
              children: "我确认，启用"
            }
          )
        ] }),
        children: /* @__PURE__ */ s.jsxs("p", { children: [
          "「",
          e.name,
          "」风险为",
          e.riskLabel,
          "。确认后启用；脚本首跑仍须你批准。"
        ] })
      }
    );
  if (e.kind === "tool-enable-confirm")
    return /* @__PURE__ */ s.jsx(Gn, { title: "确认启用 C 档工具", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      b,
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onToolEnableConfirm(e.id)),
          children: "我确认，启用"
        }
      )
    ] }), children: /* @__PURE__ */ s.jsxs("p", { children: [
      "「",
      e.name,
      "」可操控电脑或看屏幕。确认后下一句话生效。"
    ] }) });
  if (e.kind === "mcp-delete")
    return /* @__PURE__ */ s.jsx(Gn, { title: "删除 MCP 服务", err: o, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      b,
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "btn-p",
          onClick: () => void g(n.onMcpDeleteConfirm(e.name)),
          children: "确认删除"
        }
      )
    ] }), children: /* @__PURE__ */ s.jsxs("p", { children: [
      "确定删除「",
      e.name,
      "」？员工将立即不能再用它的工具。"
    ] }) });
  const k = e.kind === "mcp-add" || e.kind === "mcp-edit" ? e.spaces : [];
  return /* @__PURE__ */ s.jsxs(
    Gn,
    {
      title: r ? "编辑 MCP 服务" : "添加 MCP 服务",
      err: o,
      acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        b,
        /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => void g(r ? n.onMcpEditSave(
          r.name,
          { transport: h, command: m, url: v, spaceId: j }
        ) : n.onMcpAddSave({ name: l, transport: h, command: m, url: v, spaceId: j })), children: r ? "保存" : "添加" })
      ] }),
      children: [
        /* @__PURE__ */ s.jsx("p", { children: "密钥不在此填写（走保险库/后端配置）。未绑空间的服务只有你能用。" }),
        /* @__PURE__ */ s.jsx("label", { children: "名称" }),
        /* @__PURE__ */ s.jsx(
          "input",
          {
            type: "text",
            value: l,
            readOnly: !!r,
            "aria-label": r ? "名称（不可改）" : "名称",
            onChange: (S) => a(S.target.value)
          }
        ),
        /* @__PURE__ */ s.jsx("label", { children: "方式" }),
        /* @__PURE__ */ s.jsxs(te, { value: h, onValueChange: (S) => f(S), "aria-label": "传输方式", children: [
          /* @__PURE__ */ s.jsx("option", { value: "stdio", children: "本机命令" }),
          /* @__PURE__ */ s.jsx("option", { value: "http", children: "网络地址" })
        ] }),
        /* @__PURE__ */ s.jsx("label", { children: "命令（本机方式）" }),
        /* @__PURE__ */ s.jsx(
          "input",
          {
            "aria-label": "命令（本机方式）",
            type: "text",
            value: m,
            onChange: (S) => d(S.target.value)
          }
        ),
        /* @__PURE__ */ s.jsx("label", { children: "地址（网络方式）" }),
        /* @__PURE__ */ s.jsx(
          "input",
          {
            "aria-label": "地址（网络方式）",
            type: "text",
            value: v,
            onChange: (S) => y(S.target.value)
          }
        ),
        k.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx("label", { children: "绑定空间（可选）" }),
          /* @__PURE__ */ s.jsxs(te, { value: j, onValueChange: (S) => x(S), searchable: !0, "aria-label": "绑定空间", children: [
            /* @__PURE__ */ s.jsx("option", { value: "", children: "不绑（机主专用）" }),
            k.map((S) => /* @__PURE__ */ s.jsx("option", { value: S.spaceId, children: S.name }, S.spaceId))
          ] })
        ] }) : null
      ]
    }
  );
}
function yD(e, t, n, r) {
  const o = On(e);
  return o.render(/* @__PURE__ */ s.jsx(kT, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function ET({ row: e, bridge: t }) {
  const [n, r] = p.useState(e.ownSpaceId || "");
  return /* @__PURE__ */ s.jsxs("div", { className: "app-card jc-apps-row", "data-app-id": e.id, children: [
    /* @__PURE__ */ s.jsx("span", { className: "jc-apps-ico", "aria-hidden": "true", children: e.icon.length ? /* @__PURE__ */ s.jsx(uj, { nodes: e.icon }) : e.name.charAt(0) }),
    /* @__PURE__ */ s.jsxs("span", { className: "jc-apps-meta", children: [
      /* @__PURE__ */ s.jsx("b", { children: e.name }),
      /* @__PURE__ */ s.jsx("p", { className: "jc-apps-desc", children: e.description })
    ] }),
    e.ownershipLabel ? /* @__PURE__ */ s.jsx(
      "span",
      {
        className: "chip vault-badge",
        "data-ownership-scope": e.ownershipScope,
        title: e.ownSpaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间",
        children: e.ownershipLabel
      }
    ) : null,
    e.isDrive ? /* @__PURE__ */ s.jsx("span", { className: "jc-apps-st", children: "先不连" }) : e.connected ? /* @__PURE__ */ s.jsx("span", { className: "jc-apps-st", children: "已连接" }) : /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "jc-apps-conn",
        "aria-label": "连接 " + e.name,
        onClick: () => t.onAppDetail(e.serviceId),
        children: "连接"
      }
    ),
    e.ownSpaceId != null ? /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
      /* @__PURE__ */ s.jsx("span", { children: "归属空间" }),
      /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "set-sel jc-own-sel",
          "aria-label": "连接归属空间",
          value: n,
          onValueChange: (o) => r(o),
          searchable: !0,
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "", children: "所有空间都能用" }),
            e.spaces.map((o) => /* @__PURE__ */ s.jsxs("option", { value: o.spaceId, children: [
              "空间「",
              o.name,
              "」"
            ] }, o.spaceId))
          ]
        }
      ),
      /* @__PURE__ */ s.jsx(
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
function NT({ snap: e, bridge: t }) {
  const [n, r] = p.useState(e.q);
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    e.err ? /* @__PURE__ */ s.jsx("p", { role: "alert", children: e.err }) : null,
    /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts jc-mb", children: [
      /* @__PURE__ */ s.jsx(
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
      /* @__PURE__ */ s.jsxs("span", { className: "jc-apps-st", "aria-label": "已连接数量", children: [
        "已连接 ",
        e.connectedCount,
        " 个"
      ] }),
      [
        ["all", "发现"],
        ["connected", "已连接"],
        ["attention", "需要处理"]
      ].map((o) => /* @__PURE__ */ s.jsx(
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
    /* @__PURE__ */ s.jsxs("div", { className: "jc-apps-pills", children: [
      /* @__PURE__ */ s.jsxs(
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
      e.categories.map((o) => /* @__PURE__ */ s.jsxs(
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
    e.sections.map((o) => /* @__PURE__ */ s.jsxs(Q.Fragment, { children: [
      /* @__PURE__ */ s.jsxs("div", { className: "jc-sec-row", children: [
        /* @__PURE__ */ s.jsx("h3", { className: "jc-sec-h", children: o.title }),
        o.total > 6 ? /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "jc-apps-all",
            "aria-expanded": o.open,
            onClick: () => t.onExpand(o.key),
            children: o.open ? "收起" : "查看全部"
          }
        ) : null
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "jc-apps-grid", children: o.rows.map((i) => /* @__PURE__ */ s.jsx(ET, { row: i, bridge: t }, o.key + ":" + i.id)) })
    ] }, o.key)),
    e.showAllApps ? /* @__PURE__ */ s.jsx("div", { className: "jc-mb", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onCat("全部"), children: "查看全部应用" }) }) : null,
    e.live && e.activepieces ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("h3", { className: "jc-sec-h", children: "本地自动化" }),
      /* @__PURE__ */ s.jsx("div", { className: "cards", children: /* @__PURE__ */ s.jsxs("div", { className: "card", "data-activepieces-status": e.activepieces.status, children: [
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: "Activepieces" }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: e.activepieces.statusLabel })
        ] }),
        /* @__PURE__ */ s.jsx("p", { children: e.activepieces.detail }),
        e.activepieces.canConnect ? /* @__PURE__ */ s.jsx("div", { className: "jc-card-acts", children: /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "chip",
            onClick: () => t.onConnectRuntime(),
            children: "连接本地运行时"
          }
        ) }) : null
      ] }) })
    ] }) : null,
    e.accounts.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("h3", { className: "jc-sec-h", children: "我的账号" }),
      /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.accounts.map((o) => /* @__PURE__ */ s.jsxs("div", { className: "card", "data-apps-acct": o.id, children: [
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-head", children: [
          /* @__PURE__ */ s.jsx("b", { className: "jc-grow", children: o.title }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", "data-apps-status": o.status, children: o.statusLabel }),
          /* @__PURE__ */ s.jsx("span", { className: "chip", children: o.spaceLabel })
        ] }),
        /* @__PURE__ */ s.jsx("p", { children: o.credentialLine }),
        o.isDrive ? /* @__PURE__ */ s.jsx("p", { children: "按裁定先不连 Drive；接通前置：OAuth 应用编号与密钥 与测试账号授权。" }) : null,
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onAccountDetail(o.id),
              children: "详情与授权"
            }
          ),
          o.canConnectRuntime ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onConnectRuntime(),
              children: "连接本地运行时"
            }
          ) : o.canConnect ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onKey(o.id),
                children: "连接 Key"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onOAuth(o.id),
                children: "OAuth 授权"
              }
            )
          ] }) : null,
          o.canHealth ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onHealth(o.id),
              children: "健康检查"
            }
          ) : null,
          o.canEnable ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onDisable(o.id, !1),
              children: "恢复"
            }
          ) : o.canDisable ? /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onDisable(o.id, !0),
              children: "停用"
            }
          ) : null,
          o.canRevoke ? /* @__PURE__ */ s.jsx(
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
    e.exceptions.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("h3", { children: "异常中心" }),
      /* @__PURE__ */ s.jsx("div", { className: "cards", children: e.exceptions.map((o) => /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ s.jsx("b", { children: o.title }),
        /* @__PURE__ */ s.jsx("p", { children: o.detail }),
        /* @__PURE__ */ s.jsxs("div", { className: "jc-card-acts", children: [
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip",
              onClick: () => t.onException(o.id, !1),
              children: "确认"
            }
          ),
          /* @__PURE__ */ s.jsx(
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
    /* @__PURE__ */ s.jsx("div", { className: "jc-add-row", children: /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => t.onAdd(), children: "＋ 添加自定义连接器" }) })
  ] });
}
function wD(e, t, n) {
  return ro(e, /* @__PURE__ */ s.jsx(NT, { snap: t, bridge: n }));
}
function SD(e, t) {
  return ro(e, /* @__PURE__ */ s.jsx(
    Ln,
    {
      variant: "page",
      title: "连接应用没打开",
      text: "请点下面重试。",
      onRetry: () => t.onRetry()
    }
  ));
}
function Rs({ title: e, err: t, children: n, acts: r }) {
  const o = p.useRef(null);
  return bj(o, { initialFocus: "input, textarea, select" }), /* @__PURE__ */ s.jsxs(
    "div",
    {
      ref: o,
      role: "dialog",
      "aria-modal": "true",
      "aria-label": e,
      tabIndex: -1,
      children: [
        /* @__PURE__ */ s.jsx("h3", { children: e }),
        n,
        /* @__PURE__ */ s.jsx("p", { role: "alert", children: t }),
        /* @__PURE__ */ s.jsx("div", { className: "acts jc-card-acts", children: r })
      ]
    }
  );
}
function RT({ modal: e, live: t, bridge: n }) {
  const [r, o] = p.useState(""), [i, l] = p.useState(
    e.kind === "add" && e.services[0] ? e.services[0].id : ""
  ), [a, c] = p.useState(""), [u, h] = p.useState(""), [f, m] = p.useState(""), [d, v] = p.useState(""), [y, j] = p.useState(
    e.kind === "detail" && e.spaces[0] ? e.spaces[0].spaceId : ""
  ), [x, g] = p.useState("read"), [w, b] = p.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [C, E] = p.useState("*"), [k, S] = p.useState("read"), [M, R] = p.useState("allow"), [D, z] = p.useState(
    e.kind === "detail" && e.employees[0] ? e.employees[0].id : ""
  ), [P, N] = p.useState("read"), [_, L] = p.useState(""), O = async (I) => o(await I), T = /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "取消" }), A = /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onModalClose(), children: "关闭" });
  return e.kind === "add" ? /* @__PURE__ */ s.jsxs(Rs, { title: "添加连接账号", err: r, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    T,
    /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => void O(
      n.onAddSave({ serviceId: i, customId: a, label: u, spaceId: f })
    ), children: "添加" })
  ] }), children: [
    /* @__PURE__ */ s.jsxs("p", { children: [
      t ? "账号先建为未连接，连接真验通过才显示已连接。" : "演示模式只留内存账号，不保存凭据。",
      " ",
      "Google Drive 按裁定先不连，不在此添加。"
    ] }),
    /* @__PURE__ */ s.jsx("label", { children: "服务" }),
    /* @__PURE__ */ s.jsxs(
      te,
      {
        value: i,
        onValueChange: (I) => l(I),
        searchable: !0,
        "aria-label": "选择服务",
        children: [
          e.services.map((I) => /* @__PURE__ */ s.jsx("option", { value: I.id, children: I.name }, I.id)),
          /* @__PURE__ */ s.jsx("option", { value: "__custom", children: "自定义服务…" })
        ]
      }
    ),
    /* @__PURE__ */ s.jsx("label", { children: "自定义服务 ID（选自定义时填）" }),
    /* @__PURE__ */ s.jsx(
      "input",
      {
        "aria-label": "自定义服务 ID（选自定义时填）",
        type: "text",
        placeholder: "例如 my-service",
        value: a,
        onChange: (I) => c(I.target.value)
      }
    ),
    /* @__PURE__ */ s.jsx("label", { children: "账号备注名" }),
    /* @__PURE__ */ s.jsx(
      "input",
      {
        "aria-label": "账号备注名",
        type: "text",
        placeholder: "例如 公司主账号",
        value: u,
        onChange: (I) => h(I.target.value)
      }
    ),
    /* @__PURE__ */ s.jsx("label", { children: "绑定空间（可选）" }),
    /* @__PURE__ */ s.jsxs(te, { value: f, onValueChange: (I) => m(I), searchable: !0, "aria-label": "绑定空间", children: [
      /* @__PURE__ */ s.jsx("option", { value: "", children: "不绑（未隔离）" }),
      e.spaces.map((I) => /* @__PURE__ */ s.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId))
    ] })
  ] }) : e.kind === "key" ? /* @__PURE__ */ s.jsxs(Rs, { title: "连接 Key · " + e.title, err: r, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    T,
    /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => {
      const I = d;
      v(""), O(n.onKeySave(e.id, I));
    }, children: "连接" })
  ] }), children: [
    /* @__PURE__ */ s.jsx("p", { children: "Key 只进后端加密存储，输入后立即清空，员工看不到。真验通过才显示已连接，无法确认显示已保存待验证。" }),
    /* @__PURE__ */ s.jsx("label", { children: "API Key" }),
    /* @__PURE__ */ s.jsx(
      "input",
      {
        "aria-label": "API Key",
        type: "password",
        autoComplete: "off",
        value: d,
        onChange: (I) => v(I.target.value)
      }
    )
  ] }) : e.kind === "revoke" ? /* @__PURE__ */ s.jsx(Rs, { title: "撤销连接", err: r, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    T,
    /* @__PURE__ */ s.jsx(
      "button",
      {
        className: "btn-p",
        onClick: () => void O(n.onRevokeConfirm(e.id)),
        children: "确认撤销"
      }
    )
  ] }), children: /* @__PURE__ */ s.jsxs("p", { children: [
    "确定撤销「",
    e.title,
    "」？凭据删除，旧 Key 不能重连，员工立即不能用。"
  ] }) }) : e.kind === "app-detail" ? /* @__PURE__ */ s.jsx(Rs, { title: e.title, err: r, acts: /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    A,
    e.canAdd ? /* @__PURE__ */ s.jsx("button", { className: "btn-p", onClick: () => n.onAdd(), children: "添加账号" }) : null
  ] }), children: e.lines.map((I, $) => /* @__PURE__ */ s.jsx("p", { children: I }, $)) }) : /* @__PURE__ */ s.jsxs(Rs, { title: e.title + " · 详情与授权", err: r, acts: A, children: [
    /* @__PURE__ */ s.jsxs("p", { children: [
      "状态：",
      e.statusLabel,
      "。三级权限默认拒绝：账号状态、空间上限、员工勾选任一不过都不能用；员工看不到 Token。"
    ] }),
    /* @__PURE__ */ s.jsx("h4", { children: "空间授权（第二级上限）" }),
    e.spaceGrants.length ? e.spaceGrants.map((I, $) => /* @__PURE__ */ s.jsx("p", { children: I }, $)) : /* @__PURE__ */ s.jsx("p", { children: "暂无空间授权" }),
    e.spaces.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("label", { children: "空间" }),
      /* @__PURE__ */ s.jsx(te, { value: y, onValueChange: (I) => j(I), searchable: !0, "aria-label": "空间", children: e.spaces.map((I) => /* @__PURE__ */ s.jsx("option", { value: I.spaceId, children: I.name }, I.spaceId)) }),
      /* @__PURE__ */ s.jsx("label", { children: "上限" }),
      /* @__PURE__ */ s.jsxs(te, { value: x, onValueChange: (I) => g(I), "aria-label": "最高权限", children: [
        /* @__PURE__ */ s.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ s.jsx("option", { value: "write", children: "可写" }),
        /* @__PURE__ */ s.jsx("option", { value: "none", children: "禁止" })
      ] }),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantSpace(e.id, y, x)
      ), children: "保存空间授权" })
    ] }) : /* @__PURE__ */ s.jsx("p", { children: "先建空间再授权。" }),
    /* @__PURE__ */ s.jsx("h4", { children: "员工授权（第三级勾选）" }),
    e.toolGrants.length ? e.toolGrants.map((I, $) => /* @__PURE__ */ s.jsx("p", { children: I }, $)) : /* @__PURE__ */ s.jsx("p", { children: "暂无员工授权（没勾选的员工不能用）" }),
    e.employees.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("label", { children: "员工" }),
      /* @__PURE__ */ s.jsx(te, { value: w, onValueChange: (I) => b(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ s.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ s.jsx("label", { children: "工具 ID（* 为全部）" }),
      /* @__PURE__ */ s.jsx(
        "input",
        {
          "aria-label": "工具 ID（* 为全部）",
          type: "text",
          value: C,
          onChange: (I) => E(I.target.value)
        }
      ),
      /* @__PURE__ */ s.jsx("label", { children: "读写" }),
      /* @__PURE__ */ s.jsxs(te, { value: k, onValueChange: (I) => S(I), "aria-label": "访问级别", children: [
        /* @__PURE__ */ s.jsx("option", { value: "read", children: "只读" }),
        /* @__PURE__ */ s.jsx("option", { value: "write", children: "可写" })
      ] }),
      /* @__PURE__ */ s.jsx("label", { children: "策略" }),
      /* @__PURE__ */ s.jsxs(te, { value: M, onValueChange: (I) => R(I), "aria-label": "审批策略", children: [
        /* @__PURE__ */ s.jsx("option", { value: "allow", children: "允许" }),
        /* @__PURE__ */ s.jsx("option", { value: "ask_each_time", children: "每次询问你" }),
        /* @__PURE__ */ s.jsx("option", { value: "read_only", children: "只读" }),
        /* @__PURE__ */ s.jsx("option", { value: "deny", children: "禁止" })
      ] }),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => void O(
        n.onGrantTool(e.id, w, C, k, M)
      ), children: "保存员工授权" }),
      /* @__PURE__ */ s.jsx("h4", { children: "试一下能不能用" }),
      /* @__PURE__ */ s.jsx("label", { children: "员工" }),
      /* @__PURE__ */ s.jsx(te, { value: D, onValueChange: (I) => z(I), searchable: !0, "aria-label": "员工", children: e.employees.map((I) => /* @__PURE__ */ s.jsx("option", { value: I.id, children: I.name }, I.id)) }),
      /* @__PURE__ */ s.jsx("label", { children: "操作" }),
      /* @__PURE__ */ s.jsxs(te, { value: P, onValueChange: (I) => N(I), "aria-label": "操作", children: [
        /* @__PURE__ */ s.jsx("option", { value: "read", children: "读" }),
        /* @__PURE__ */ s.jsx("option", { value: "write", children: "写" })
      ] }),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => {
        n.onAuthorize(e.id, D, P).then(L);
      }, children: "裁定" }),
      /* @__PURE__ */ s.jsx("p", { children: _ })
    ] }) : /* @__PURE__ */ s.jsx("p", { children: "先创建员工再勾选授权。" })
  ] });
}
function jD(e, t, n, r) {
  const o = On(e);
  return o.render(/* @__PURE__ */ s.jsx(RT, { modal: t, live: n, bridge: r })), () => o.unmount();
}
function PT(e, t) {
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
function Bl({ id: e, label: t, value: n, spaces: r, onChange: o }) {
  return /* @__PURE__ */ s.jsxs(
    te,
    {
      id: e,
      className: "set-sel",
      "aria-label": t,
      value: n,
      style: { maxWidth: 230, minHeight: 44 },
      onValueChange: (i) => o(i),
      searchable: !0,
      children: [
        /* @__PURE__ */ s.jsx("option", { value: "", children: "所有空间都能用" }),
        r.map((i) => /* @__PURE__ */ s.jsxs("option", { value: i.spaceId, children: [
          "空间「",
          i.name,
          "」",
          i.current ? "（当前）" : ""
        ] }, i.spaceId))
      ]
    }
  );
}
function _T({ p: e, snap: t, bridge: n }) {
  const [r, o] = p.useState(e.spaceId);
  return /* @__PURE__ */ s.jsxs("div", { className: "card", "data-provider": e.id, children: [
    /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", alignItems: "center", gap: "var(--sp-3)", flexWrap: "wrap" }, children: [
      /* @__PURE__ */ s.jsx("b", { style: { fontSize: "var(--fs-17)", flex: 1 }, children: e.name }),
      /* @__PURE__ */ s.jsx("span", { className: "mh-badge", style: { color: e.stateColor, borderColor: e.stateColor }, children: e.stateLabel })
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "mh-meta", children: [
      "类型 ",
      e.type,
      " · 协议 ",
      e.protocol,
      /* @__PURE__ */ s.jsx("br", {}),
      "接口地址 ",
      e.baseUrl || "（默认）",
      " · 模型编号 ",
      e.modelId || "（未填）",
      /* @__PURE__ */ s.jsx("br", {}),
      "能力全部开放（自动识别） · 凭证 ",
      e.credentialPresent ? t.live ? "已存后端（加密）" : "已提供（原型未保存）" : "未提供",
      t.live && e.isGlobal && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        " · ",
        /* @__PURE__ */ s.jsx("b", { children: "全局默认" })
      ] }),
      t.live && e.isFallback && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        " · ",
        /* @__PURE__ */ s.jsx("b", { children: "全局备用" })
      ] })
    ] }),
    e.state === "failed" && e.error && /* @__PURE__ */ s.jsxs("div", { className: "mh-err", children: [
      "失败原因 ",
      e.error.code,
      "：",
      e.error.message
    ] }),
    e.state === "simulated_prototype" && /* @__PURE__ */ s.jsx("div", { className: "mh-note", children: "未接通真实测试：原型模拟仅通过形状校验，不代表已连接。" }),
    t.live && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: "改归属空间（只改标签，不触 Key）" }),
          /* @__PURE__ */ s.jsx(Bl, { label: "供应商归属空间", value: r, spaces: t.spaces, onChange: o })
        ] }),
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: " " }),
          /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onSaveOwnership(e.id, r), children: "保存归属" })
        ] })
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "mh-meta", children: [
        "归属 ",
        /* @__PURE__ */ s.jsx(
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
    e.models.length > 0 && /* @__PURE__ */ s.jsxs("div", { className: "mh-meta", children: [
      "可用模型",
      e.models.map((i) => /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }, children: [
        /* @__PURE__ */ s.jsx("span", { children: i.id }),
        t.live && i.isGlobal && /* @__PURE__ */ s.jsx("b", { children: "全局默认" }),
        t.live && i.isFallback && /* @__PURE__ */ s.jsx("b", { children: "全局备用" }),
        t.live && i.pk && !i.isGlobal && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onSetGlobal(e.id, i.pk), children: "设为默认" }),
        t.live && i.pk && !i.isFallback && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onSetFallback(e.id, i.pk), children: "设为备用" }),
        t.live && i.pk && i.isFallback && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onSetFallback(e.id, ""), children: "清除备用" })
      ] }, i.pk || i.id))
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "mh-actions", children: [
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onTest(e.id), children: "测试连接" }),
      t.live && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onDiscoverSaved(e.id), children: "发现模型" }),
      t.live && e.authKind === "subscription_oauth" && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onRefreshOAuth(e.id), children: "刷新订阅授权" }),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onToggle(e.id), children: e.state === "disabled" ? "启用" : "停用" }),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => n.onRemove(e.id), children: "删除" })
    ] })
  ] });
}
function IT({ snap: e, bridge: t }) {
  var M;
  const [n, r] = p.useState("choose"), o = (R) => r((D) => PT(D, R)), i = n === "discovering" || n === "submitting" || n === "oauth-starting", [l, a] = p.useState(e.defaultSpaceId), [c, u] = p.useState(""), [h, f] = p.useState(""), [m, d] = p.useState(!1), [v, y] = p.useState({
    name: "",
    authorizationUrl: "",
    tokenUrl: "",
    clientId: "",
    scopes: "",
    issuer: "",
    baseUrl: "",
    protocol: "openai_chat",
    spaceId: e.defaultSpaceId
  }), j = (R) => (D) => y((z) => ({ ...z, [R]: D.target.value })), [x, g] = p.useState({
    type: ((M = e.providerTypes[0]) == null ? void 0 : M[0]) ?? "openai",
    name: "",
    baseUrl: "",
    protocol: "openai-compatible",
    apiKey: "",
    modelId: "",
    spaceId: e.defaultSpaceId
  }), [w, b] = p.useState(null), C = p.useRef(0);
  async function E() {
    if (i) return;
    o("discover");
    const R = ++C.current, D = { ...x };
    g((z) => ({ ...z, apiKey: "", keyPresent: z.keyPresent || !!D.apiKey.trim() }));
    try {
      const z = await t.onDiscoverKey(D);
      if (R !== C.current) return;
      b(z), o(z.error ? "fail" : "discovered");
    } catch (z) {
      if (R !== C.current) return;
      b({ models: [], error: String((z == null ? void 0 : z.message) ?? z) }), o("fail");
    }
  }
  async function k() {
    if (i) return;
    o("submit");
    const R = { ...x };
    g((D) => ({ ...D, apiKey: "" }));
    try {
      await t.onAddProvider(R), b(null), o("succeed");
    } catch {
      o("fail");
    }
  }
  async function S() {
    try {
      const R = await t.onOidcFill(v.issuer.trim());
      y((D) => ({
        ...D,
        authorizationUrl: R.authorizationUrl,
        tokenUrl: R.tokenUrl,
        scopes: D.scopes.trim() ? D.scopes : R.scopes
      }));
    } catch {
    }
  }
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    e.notice && /* @__PURE__ */ s.jsxs(
      "div",
      {
        className: "card",
        role: e.notice.kind === "ok" ? "status" : "alert",
        "data-oauth-notice": e.notice.kind,
        children: [
          /* @__PURE__ */ s.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: e.notice.kind === "ok" ? "订阅授权已完成" : "订阅授权未完成" }),
          /* @__PURE__ */ s.jsx("div", { className: e.notice.kind === "ok" ? "mh-note" : "mh-err", children: e.notice.text }),
          /* @__PURE__ */ s.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onDismissNotice(), children: "知道了" }) })
        ]
      }
    ),
    /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: "订阅连接" }),
      /* @__PURE__ */ s.jsx("div", { className: "sub-grid", children: e.subs.map(({ name: R, supported: D }) => /* @__PURE__ */ s.jsxs(
        "button",
        {
          className: "sub-btn",
          disabled: i,
          onClick: () => {
            o("oauth"), t.onSubConnect(R, {
              clientId: c.trim(),
              redirectUri: h.trim(),
              spaceId: l
            }), o("reset");
          },
          children: [
            /* @__PURE__ */ s.jsx("span", { className: "jc-sub-ico", children: R }),
            /* @__PURE__ */ s.jsx("small", { children: e.live ? D === null ? "正在读取订阅入口…" : D ? "官方授权 · 授权后自动回本页" : "后端未提供入口（无可用应用 ID）· 先用 API Key" : "官方授权 · 连接后端后可用" })
          ]
        },
        R
      )) }),
      /* @__PURE__ */ s.jsx("p", { className: "sub", style: { margin: "var(--spx-10) 0 0" }, children: e.live ? "订阅走官方授权；标「后端未提供入口」的订阅暂未接通（无可用应用 ID），请改用下方 API Key。" : "原型模式未连接后端，订阅授权连接后可用；先用下方 API Key 了解流程。" }),
      /* @__PURE__ */ s.jsxs("details", { className: "adv-group", children: [
        /* @__PURE__ */ s.jsx("summary", { children: "订阅高级设置" }),
        /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "订阅归属空间" }),
            /* @__PURE__ */ s.jsx(Bl, { label: "订阅归属空间", value: l, spaces: e.spaces, onChange: a }),
            /* @__PURE__ */ s.jsx("div", { className: "safenote", children: "发起授权时选定，之后不能改；不选则所有空间都能用" })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "应用 ID（应用编号）" }),
            /* @__PURE__ */ s.jsx(
              "input",
              {
                "aria-label": "应用 ID（应用编号）",
                autoComplete: "off",
                placeholder: "供应商官方发放的应用 ID",
                value: c,
                onChange: (R) => u(R.target.value)
              }
            )
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "授权后返回地址（Redirect URI）" }),
            /* @__PURE__ */ s.jsx(
              "input",
              {
                "aria-label": "授权后返回地址（Redirect URI）",
                placeholder: "默认回本页",
                value: h,
                onChange: (R) => f(R.target.value)
              }
            )
          ] })
        ] })
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ s.jsx("button", { className: "chip disc-btn", onClick: () => d((R) => !R), children: "其他订阅" }) }),
      m && /* @__PURE__ */ s.jsxs("div", { children: [
        /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "订阅名称" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "订阅名称", placeholder: "例如：某供应商订阅", value: v.name, onChange: j("name") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "授权地址（Authorization URL）" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "授权地址（Authorization URL）", placeholder: "https://…/oauth/authorize", value: v.authorizationUrl, onChange: j("authorizationUrl") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "Token 地址（Token URL）" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "Token 地址（Token URL）", placeholder: "https://…/oauth/token", value: v.tokenUrl, onChange: j("tokenUrl") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "应用编号" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "应用编号", autoComplete: "off", placeholder: "供应商官方发放的 应用编号", value: v.clientId, onChange: j("clientId") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "Scopes（空格分隔）" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "Scopes（空格分隔）", placeholder: "例如：openid profile model.read", value: v.scopes, onChange: j("scopes") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "自动识别地址（OIDC Issuer，可选）" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "自动识别地址（OIDC Issuer，可选）", placeholder: "https://…（issuer 根地址）", value: v.issuer, onChange: j("issuer") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "模型接口地址（接口地址，授权后发现模型用）" }),
            /* @__PURE__ */ s.jsx("input", { "aria-label": "模型接口地址（接口地址，授权后发现模型用）", placeholder: "https://api.example.com/v1", value: v.baseUrl, onChange: j("baseUrl") })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "模型协议" }),
            /* @__PURE__ */ s.jsxs(te, { value: v.protocol, onValueChange: (R) => y((D) => ({ ...D, protocol: R })), "aria-label": "协议", children: [
              /* @__PURE__ */ s.jsx("option", { value: "openai_chat", children: "OpenAI 兼容" }),
              /* @__PURE__ */ s.jsx("option", { value: "anthropic_messages", children: "Anthropic" }),
              /* @__PURE__ */ s.jsx("option", { value: "gemini_generate", children: "Gemini" })
            ] })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "归属空间" }),
            /* @__PURE__ */ s.jsx(
              Bl,
              {
                label: "供应商归属空间",
                value: v.spaceId,
                spaces: e.spaces,
                onChange: (R) => y((D) => ({ ...D, spaceId: R }))
              }
            ),
            /* @__PURE__ */ s.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
          ] })
        ] }),
        /* @__PURE__ */ s.jsxs("div", { className: "mh-actions", children: [
          /* @__PURE__ */ s.jsx("button", { className: "chip disc-btn", onClick: () => void S(), children: "从自动识别地址填" }),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              className: "chip disc-btn",
              disabled: i,
              onClick: () => {
                o("oauth"), t.onCustomSub({ ...v }), o("reset");
              },
              children: "添加并走官方授权"
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "safenote", children: e.live ? "订阅走官方授权页，授权后自动回本页完成连接；凭证只进后端加密存储。" : "未接通后端：订阅授权连接后可用，先用 API Key 连接。" })
    ] }),
    /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
      /* @__PURE__ */ s.jsx("b", { style: { fontSize: "var(--fs-17)" }, children: "API Key 连接" }),
      /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: "供应商类型" }),
          /* @__PURE__ */ s.jsx(
            te,
            {
              value: x.type,
              onValueChange: (R) => {
                C.current++, b(null), g((D) => ({ ...D, type: R, apiKey: "", keyPresent: !1 })), o("reset");
              },
              searchable: !0,
              "aria-label": "供应商类型",
              children: e.providerTypes.map(([R, D]) => /* @__PURE__ */ s.jsx("option", { value: R, children: D }, R))
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: "显示名称" }),
          /* @__PURE__ */ s.jsx(
            "input",
            {
              "aria-label": "显示名称",
              placeholder: "例如：我的 OpenAI 账号",
              value: x.name,
              onChange: (R) => g((D) => ({ ...D, name: R.target.value }))
            }
          )
        ] })
      ] }),
      /* @__PURE__ */ s.jsxs("details", { className: "jc-adv", children: [
        /* @__PURE__ */ s.jsx("summary", { children: "接口高级设置" }),
        /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "接口地址（可选）" }),
            /* @__PURE__ */ s.jsx(
              "input",
              {
                "aria-label": "接口地址（可选）",
                placeholder: "https://api.example.com/v1",
                value: x.baseUrl,
                onChange: (R) => g((D) => ({ ...D, baseUrl: R.target.value }))
              }
            )
          ] }),
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("label", { children: "协议" }),
            /* @__PURE__ */ s.jsxs(te, { value: x.protocol, onValueChange: (R) => g((D) => ({ ...D, protocol: R })), "aria-label": "协议", children: [
              /* @__PURE__ */ s.jsx("option", { children: "openai-compatible" }),
              /* @__PURE__ */ s.jsx("option", { children: "anthropic" }),
              /* @__PURE__ */ s.jsx("option", { children: "gemini" }),
              /* @__PURE__ */ s.jsx("option", { children: "ollama" })
            ] })
          ] })
        ] })
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "grid2", children: [
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: "API Key" }),
          /* @__PURE__ */ s.jsx(
            "input",
            {
              "aria-label": "API Key",
              type: "password",
              autoComplete: "off",
              placeholder: "粘贴 API Key，保存后不回显",
              value: x.apiKey,
              onChange: (R) => g((D) => ({ ...D, apiKey: R.target.value }))
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("label", { children: "归属空间" }),
          /* @__PURE__ */ s.jsx(
            Bl,
            {
              label: "供应商归属空间",
              value: x.spaceId,
              spaces: e.spaces,
              onChange: (R) => g((D) => ({ ...D, spaceId: R }))
            }
          ),
          /* @__PURE__ */ s.jsx("div", { className: "safenote", children: "选了空间就只有那个空间能用；不选则所有空间都能用" })
        ] })
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ s.jsx("button", { className: "chip disc-btn", disabled: i, onClick: () => void E(), children: n === "discovering" ? "正在查询可用模型…" : "获取可用模型" }) }),
      w && /* @__PURE__ */ s.jsx("div", { children: w.error ? /* @__PURE__ */ s.jsx("div", { className: "mh-err", children: w.error }) : w.note ? /* @__PURE__ */ s.jsx("div", { className: "mh-note", children: w.note }) : w.models.map((R) => /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "disc-item",
          "aria-pressed": x.modelId === R,
          onClick: () => g((D) => ({ ...D, modelId: R })),
          children: R
        },
        R
      )) }),
      /* @__PURE__ */ s.jsxs("div", { children: [
        /* @__PURE__ */ s.jsx("label", { children: "模型编号" }),
        /* @__PURE__ */ s.jsx("div", { className: "field-hint", children: "点选上方发现结果自动回填；供应商不支持发现时手动填写。" }),
        /* @__PURE__ */ s.jsx(
          "input",
          {
            "aria-label": "模型编号",
            placeholder: "例如：gpt-… / claude-…",
            value: x.modelId,
            onChange: (R) => g((D) => ({ ...D, modelId: R.target.value }))
          }
        )
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "mh-actions", children: /* @__PURE__ */ s.jsx("button", { className: "chip disc-btn", disabled: i, onClick: () => void k(), children: n === "submitting" ? "添加中…" : "添加供应商" }) })
    ] }),
    e.providers.map((R) => /* @__PURE__ */ s.jsx(_T, { p: R, snap: e, bridge: t }, R.id))
  ] });
}
function bD(e, t, n) {
  return ro(e.id, /* @__PURE__ */ s.jsx(IT, { snap: t, bridge: n }));
}
function _a(e, t, n, r) {
  const o = (i) => i !== 0 && Math.abs(i) < 0.01 ? "$" + i.toFixed(4) : e.formatCents(Math.round(i * 100));
  return t == null ? "未知价" + (r ? "（已知 " + o(r) + "）" : "") : o(t) + (n === !1 ? "（已知部分）" : "");
}
const TT = {
  display: "flex",
  justifyContent: "space-between",
  gap: "var(--sp-3)",
  padding: "var(--spx-6) 0",
  borderBottom: "1px solid var(--line)",
  fontSize: "var(--fs-13)"
};
function nt({ a: e, b: t }) {
  return /* @__PURE__ */ s.jsxs("div", { style: TT, children: [
    /* @__PURE__ */ s.jsx("span", { children: e }),
    /* @__PURE__ */ s.jsx("b", { children: t })
  ] });
}
const DT = (e) => Number(e || 0).toLocaleString("zh-CN");
function MT({ title: e, rows: t, bridge: n }) {
  return t.length ? /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
    /* @__PURE__ */ s.jsx("div", { className: "k", children: e }),
    /* @__PURE__ */ s.jsx(
      rp,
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
            cell: ({ getValue: r }) => DT(Number(r() || 0))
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
            cell: ({ row: r }) => _a(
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
const po = (e) => e.cost != null ? e.cost : e.costKnown ?? null, Xg = (e) => e.split(" · ")[0], FT = {
  position: "absolute",
  width: 1,
  height: 1,
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap"
};
function Ru({ title: e, rows: t, bridge: n, daily: r }) {
  const o = Q.useRef(null), [i, l] = Q.useState(""), [a, c] = Q.useState(!1), u = t.some((x) => po(x) != null), h = r ? t : [...t].sort(
    (x, g) => u ? (po(g) ?? -1) - (po(x) ?? -1) : g.tokens - x.tokens
  ), f = r ? h : h.slice(0, 10), m = t.filter((x) => po(x) == null).length, d = t.some((x) => x.cost == null && x.costKnown != null), v = (x) => u ? _a(n, x.cost, x.costComplete, x.costKnown) : n.formatTokens(x.tokens) + " Token", y = u ? "柱为已知费用" + (m ? "；" + m + " 项未定价，图中留空不按 0" : "") + (d ? "；含未定价的只画已知部分" : "") : "费用未定价（未知，不按 0），改按 Token 显示", j = f.map((x) => x.label + "|" + (u ? po(x) : x.tokens)).join(";");
  return Q.useEffect(() => {
    const x = o.current;
    if (!x || !f.length) return;
    let g = !1, w = null, b = null;
    return import("./uPlot.esm-B2xbhHIO.js").then((C) => {
      if (g || !o.current) return;
      const E = C.default, k = getComputedStyle(document.documentElement), S = (z, P) => k.getPropertyValue(z).trim() || P, M = f.map((z, P) => {
        if (!r) return P;
        const N = Date.parse(Xg(z.label));
        return Number.isNaN(N) ? P : N / 1e3;
      }), R = f.map((z) => u ? po(z) : z.tokens), D = 180;
      w = new E({
        width: Math.max(240, x.clientWidth),
        height: D,
        legend: { show: !1 },
        cursor: { points: { show: !1 } },
        scales: { x: r ? { time: !0 } : { time: !1, range: [-0.6, Math.max(0.4, f.length - 0.4)] }, y: { range: (z, P, N) => [0, N > 0 ? N * 1.15 : 1] } },
        axes: [
          {
            stroke: S("--ink2", "#5c5648"),
            grid: { show: !1 },
            space: r ? 64 : 48,
            font: "11px system-ui, sans-serif",
            values: (z, P) => {
              const N = /* @__PURE__ */ new Set();
              return P.map((_) => {
                if (r) {
                  const T = new Date(_ * 1e3), A = T.getMonth() + 1 + "-" + T.getDate();
                  return N.has(A) ? "" : (N.add(A), A);
                }
                const L = f[Math.round(_)];
                if (!L || Math.abs(_ - Math.round(_)) > 0.01) return "";
                const O = Xg(L.label);
                return O.length > 10 ? O.slice(0, 10) + "…" : O;
              });
            }
          },
          {
            stroke: S("--ink2", "#5c5648"),
            grid: { stroke: S("--line", "#e6ddc9"), width: 1 },
            font: "11px system-ui, sans-serif",
            size: 56,
            values: (z, P) => P.map((N) => u ? N !== 0 && Math.abs(N) < 0.01 ? "$" + N.toFixed(3) : n.formatCents(Math.round(N * 100)) : n.formatTokens(N))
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
            const P = z.cursor.idx, N = P == null ? null : f[P];
            l(N ? N.label + "：" + v(N) : "");
          }]
        }
      }, [M, R], x), b = new ResizeObserver(() => {
        w && x.clientWidth > 0 && w.setSize({ width: x.clientWidth, height: D });
      }), b.observe(x);
    }).catch(() => {
      g || c(!0);
    }), () => {
      g = !0, b == null || b.disconnect(), w == null || w.destroy();
    };
  }, [j]), t.length ? /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
    /* @__PURE__ */ s.jsxs("div", { className: "k", children: [
      e,
      u ? "（费用）" : "（Token）"
    ] }),
    a ? f.map((x, g) => /* @__PURE__ */ s.jsx(nt, { a: x.label, b: v(x) }, g)) : /* @__PURE__ */ s.jsx(
      "div",
      {
        ref: o,
        className: "usage-chart",
        role: "img",
        "aria-label": e + "柱状图，" + y,
        style: { marginTop: 8 }
      }
    ),
    /* @__PURE__ */ s.jsxs("p", { style: { fontSize: 12, color: "var(--ink2)", marginTop: 6 }, children: [
      i || y,
      !r && h.length > f.length ? "；只画前 " + f.length + " 项，共 " + h.length + " 项" : ""
    ] }),
    /* @__PURE__ */ s.jsx("ul", { style: FT, children: h.map((x, g) => /* @__PURE__ */ s.jsxs("li", { children: [
      x.label,
      "：",
      v(x)
    ] }, g)) })
  ] }) : null;
}
function Cj({ snap: e, bridge: t }) {
  const n = e.softUSD;
  return /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
    /* @__PURE__ */ s.jsx("div", { className: "k", children: "预算软提醒" }),
    /* @__PURE__ */ s.jsx("div", { className: "big", children: n > 0 ? t.formatCents(Math.round(n * 100)).replace(/\.00$/, "") : "不提醒" }),
    /* @__PURE__ */ s.jsx("p", { children: "超了只提醒，继续干活不中断" }),
    /* @__PURE__ */ s.jsxs("label", { style: { display: "block", marginTop: "var(--spx-10)", fontSize: "var(--fs-13)" }, children: [
      "提醒阈值（每月）",
      /* @__PURE__ */ s.jsx(
        te,
        {
          value: String(n),
          onValueChange: (r) => t.onSoftThreshold(Number(r)),
          style: { display: "block", width: "100%", marginTop: 6, minHeight: 44 },
          "aria-label": "提醒阈值",
          children: [0, 5, 10, 20, 50, 100].map((r) => /* @__PURE__ */ s.jsx("option", { value: r, children: r === 0 ? "不提醒" : "$" + r }, r))
        }
      )
    ] })
  ] });
}
function Yg({ snap: e, bridge: t, withSoft: n }) {
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs(
      Se,
      {
        variant: "page",
        className: "usage-empty",
        title: "暂无真实用量",
        text: "连接" + (e.live ? "模型" : "后端与模型") + "并开始工作后，这里按下面维度显示真实消耗。" + (e.live ? "上方筛选可切换时间与空间。" : ""),
        children: [
          /* @__PURE__ */ s.jsxs("div", { className: "dim-row", children: [
            /* @__PURE__ */ s.jsx("span", { children: "按模型" }),
            /* @__PURE__ */ s.jsx("span", { children: "按员工" }),
            /* @__PURE__ */ s.jsx("span", { children: "按任务" }),
            /* @__PURE__ */ s.jsx("span", { children: "按日" }),
            /* @__PURE__ */ s.jsx("span", { children: "费用" })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { className: "next-steps", children: [
            "下一步：",
            /* @__PURE__ */ s.jsx("b", { children: "1" }),
            " 去连接模型 → ",
            /* @__PURE__ */ s.jsx("b", { children: "2" }),
            " 创建员工派活 → ",
            /* @__PURE__ */ s.jsx("b", { children: "3" }),
            " 回这里看真实消耗与预算。"
          ] })
        ]
      }
    ),
    /* @__PURE__ */ s.jsxs("div", { className: "cards", children: [
      !e.live && /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "你的 AI 员工" }),
        /* @__PURE__ */ s.jsxs("div", { className: "big", children: [
          e.employeeCount,
          " 位"
        ] }),
        /* @__PURE__ */ s.jsx("p", { children: "本机名单" })
      ] }),
      n && /* @__PURE__ */ s.jsx(Cj, { snap: e, bridge: t })
    ] })
  ] });
}
function AT({ snap: e, bridge: t }) {
  var o, i, l;
  const n = [[7, "近7天"], [30, "近30天"], [90, "近90天"], [0, "全部"]], r = e.sum;
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsxs("div", { style: { display: "flex", gap: "var(--sp-2)", flexWrap: "wrap", alignItems: "center", marginBottom: "var(--sp-3)" }, children: [
      n.map(([a, c]) => /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          "aria-pressed": e.days === a,
          onClick: () => t.onDays(a),
          children: c
        },
        a
      )),
      e.live && e.companies.length > 0 && /* @__PURE__ */ s.jsxs(
        te,
        {
          className: "chip",
          "aria-label": "按空间筛选",
          style: { minHeight: 44 },
          value: e.spaceId,
          onValueChange: (a) => t.onSpace(a),
          searchable: !0,
          children: [
            /* @__PURE__ */ s.jsx("option", { value: "", children: "全部空间" }),
            e.companies.map((a) => /* @__PURE__ */ s.jsx("option", { value: a.spaceId, children: a.name }, a.spaceId))
          ]
        }
      ),
      /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onRefresh(), children: "刷新" }),
      e.live && r && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onExport(), children: "导出 CSV" })
    ] }),
    e.err && /* @__PURE__ */ s.jsx(
      Ln,
      {
        text: e.err,
        onRetry: () => t.onRefresh(),
        retryLabel: "重试读取"
      }
    ),
    e.live ? e.loading && !r ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取真实用量…" }) : r ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      !r.calls && /* @__PURE__ */ s.jsx(
        Se,
        {
          text: "这个范围暂无调用记录，下面是真实的零，不放假数字。"
        }
      ),
      /* @__PURE__ */ s.jsxs("div", { className: "cards", children: [
        /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ s.jsx("div", { className: "k", children: "调用次数" }),
          /* @__PURE__ */ s.jsx("div", { className: "big", children: t.formatNumber(r.calls) }),
          /* @__PURE__ */ s.jsxs("p", { children: [
            e.days ? "近" + e.days + "天" : "全部",
            e.spaceId ? " · 本空间" : ""
          ] })
        ] }),
        /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ s.jsx("div", { className: "k", children: "总 Token" }),
          /* @__PURE__ */ s.jsx("div", { className: "big", children: t.formatNumber(r.totalTokens) }),
          /* @__PURE__ */ s.jsxs("p", { children: [
            "输入 ",
            t.formatNumber(r.tokensIn),
            " · 输出 ",
            t.formatNumber(r.tokensOut)
          ] })
        ] }),
        /* @__PURE__ */ s.jsxs("div", { className: "card", children: [
          /* @__PURE__ */ s.jsx("div", { className: "k", children: "费用" }),
          /* @__PURE__ */ s.jsx("div", { className: "big", style: { fontSize: "var(--fs-22)" }, children: _a(t, r.cost, r.costComplete, r.costKnown) }),
          /* @__PURE__ */ s.jsx("p", { children: r.costComplete ? "已全部定价" : "未定价模型：" + (r.unknownModels.join("、") || "未知") + "，费用不完整" })
        ] }),
        /* @__PURE__ */ s.jsx(Cj, { snap: e, bridge: t })
      ] }),
      r.costMessage && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--spx-10)" }, children: r.costMessage }),
      r.budgetNote && /* @__PURE__ */ s.jsx("p", { className: "sub", children: r.budgetNote }),
      /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "LLM 评估（本地指标）" }),
        (o = e.llmEval) != null && o.unavailable ? /* @__PURE__ */ s.jsx("p", { style: { fontSize: 13 }, children: "评估面暂不可用" }) : !e.llmEval || !e.llmEval.total ? /* @__PURE__ */ s.jsx("p", { style: { fontSize: 13 }, children: "暂无评估记录" }) : e.llmEval.byMetric.map((a) => /* @__PURE__ */ s.jsx(
          nt,
          {
            a: `${a.metric} · ${t.formatNumber(a.count)} 次`,
            b: "均分 " + Number(a.avg).toFixed(3)
          },
          a.metric
        ))
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "分析报表（duckdb 只读聚合）" }),
        !e.analytics || !e.analytics.available ? /* @__PURE__ */ s.jsx("p", { style: { fontSize: 13 }, children: ((i = e.analytics) == null ? void 0 : i.reason) || "分析引擎未启用（analytics extra 未安装），其余用量数字不受影响" }) : e.analytics.calls ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "单次 Token p95",
              b: e.analytics.p95TotalTokens == null ? "—" : t.formatNumber(
                Math.round(e.analytics.p95TotalTokens)
              )
            }
          ),
          e.analytics.dailyByModel.slice(0, 7).map((a) => /* @__PURE__ */ s.jsx(
            nt,
            {
              a: `${a.date} · ${a.model} · ${t.formatNumber(a.calls)} 次`,
              b: t.formatTokens(a.totalTokens) + " Token"
            },
            a.date + "|" + a.model
          )),
          /* @__PURE__ */ s.jsxs("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: [
            "SQLite 用量账本为唯一真相，duckdb 只聚合不落账",
            e.analytics.costComplete ? "" : "；含未定价模型，费用只报已知部分"
          ] })
        ] }) : /* @__PURE__ */ s.jsx("p", { style: { fontSize: 13 }, children: "暂无可分析的调用记录" })
      ] }),
      /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: 12 }, children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "经营指标（口径可复算）" }),
        !e.metrics || e.metrics.unavailable ? /* @__PURE__ */ s.jsx("p", { style: { fontSize: 13 }, children: "指标面暂不可用" }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "任务完成率（终态口径）",
              b: e.metrics.completionRate == null ? "暂无终态任务" : (e.metrics.completionRate * 100).toFixed(1) + "%（" + t.formatNumber(e.metrics.completed) + "/" + t.formatNumber(e.metrics.terminal) + "）"
            }
          ),
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "完成周期 p50 / p90",
              b: e.metrics.cycleP50Hours == null ? "暂无周期样本" : e.metrics.cycleP50Hours.toFixed(1) + "h / " + Number(e.metrics.cycleP90Hours || 0).toFixed(1) + "h（样本 " + t.formatNumber(e.metrics.cycleSample) + "）"
            }
          ),
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "成本占比最高模型",
              b: e.metrics.topModelShare == null ? (e.metrics.topModel || "暂无") + "（含未定价，占比未知）" : e.metrics.topModel + " · " + e.metrics.topModelShare.toFixed(1) + "%"
            }
          ),
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "异常日花费",
              b: e.metrics.flaggedDates.length ? e.metrics.flaggedDates.join("、") : "无"
            }
          ),
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "负载异常员工",
              b: e.metrics.overloaded.length ? e.metrics.overloaded.join("、") : "无"
            }
          ),
          /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.forecastNote }),
          /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.metrics.scenarioNote })
        ] })
      ] }),
      /* @__PURE__ */ s.jsx(Ru, { title: "按模型", rows: r.byModel, bridge: t }),
      /* @__PURE__ */ s.jsx(Ru, { title: "按员工", rows: r.byBot, bridge: t }),
      /* @__PURE__ */ s.jsx(MT, { title: "按任务/会话", rows: r.byTask, bridge: t }),
      e.rep && /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
          /* @__PURE__ */ s.jsxs("div", { className: "k", children: [
            "趋势与预测（近",
            t.formatNumber(e.rep.days),
            "天）"
          ] }),
          /* @__PURE__ */ s.jsx(nt, { a: "与上一周期调用差", b: t.formatNumber(e.rep.callsDelta) }),
          /* @__PURE__ */ s.jsx(nt, { a: "与上一周期 Token 差", b: t.formatNumber(e.rep.tokensDelta) }),
          /* @__PURE__ */ s.jsx(
            nt,
            {
              a: "未来30天已知费用预测",
              b: "$" + Number(e.rep.forecast30dKnown || 0).toFixed(4)
            }
          ),
          /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: e.rep.forecastBasis }),
          e.rep.savingTips.map((a, c) => /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-13)", marginTop: "var(--spx-6)" }, children: a }, c)),
          /* @__PURE__ */ s.jsxs("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)", marginTop: "var(--spx-6)" }, children: [
            e.rep.freeQuotaNote,
            " ",
            e.rep.rechargeNote
          ] })
        ] }),
        /* @__PURE__ */ s.jsx(Ru, { title: "按日", rows: e.rep.daily, bridge: t, daily: !0 })
      ] }),
      ((l = e.policy) == null ? void 0 : l.ownerCap) && /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "后端每月总上限（硬上限）" }),
        /* @__PURE__ */ s.jsx(nt, { a: "上限", b: e.policy.ownerCap.capUsd == null ? "未设置" : "$" + e.policy.ownerCap.capUsd }),
        /* @__PURE__ */ s.jsx(nt, { a: "本月已花", b: _a(
          t,
          e.policy.ownerCap.cost,
          e.policy.ownerCap.costComplete,
          e.policy.ownerCap.cost
        ) }),
        e.policy.ownerCap.message && /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-13)" }, children: e.policy.ownerCap.message }),
        /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: "这是后端硬上限，到了会停；与上方软提醒不同，本页不新建硬上限。" })
      ] }),
      e.policy && !e.policy.ownerCap && e.policy.unlimited && /* @__PURE__ */ s.jsx("p", { className: "sub", style: { marginTop: "var(--sp-3)" }, children: e.policy.message || "不设上限" }),
      e.hardBudgets.length > 0 && /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "员工后端硬预算（已配置）" }),
        e.hardBudgets.map((a) => /* @__PURE__ */ s.jsx(
          nt,
          {
            a: `${a.name} · ${a.periodLabel} · 已用 ${t.formatNumber(a.calls)} 次${a.exceeded ? " · 已超限" : ""}`,
            b: /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onRemoveBudget(a.name), children: e.confirmRemove === a.name ? "确认移除硬预算" : "移除硬预算" })
          },
          a.name
        )),
        /* @__PURE__ */ s.jsx("p", { style: { fontSize: "var(--fs-12)", color: "var(--ink2)" }, children: "硬预算超限会拦派活；软提醒定版下建议移除，只保留提醒。" })
      ] })
    ] }) : /* @__PURE__ */ s.jsx(Yg, { snap: e, bridge: t, withSoft: !0 }) : /* @__PURE__ */ s.jsx(Yg, { snap: e, bridge: t, withSoft: !0 })
  ] });
}
function CD(e, t, n) {
  return ro(e.id, /* @__PURE__ */ s.jsx(AT, { snap: t, bridge: n }));
}
function OT({ snap: e, bridge: t }) {
  const n = e.live && (!e.loaded || e.busy);
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx(
      te,
      {
        className: "set-sel",
        "aria-label": "审批档位",
        disabled: n,
        value: e.tier,
        onValueChange: (r) => t.onChange(r),
        children: e.tiers.map(([r, o]) => /* @__PURE__ */ s.jsx("option", { value: r, children: o }, r))
      }
    ),
    e.live && e.err && /* @__PURE__ */ s.jsx("button", { className: "set-btn", onClick: () => t.onRetry(), children: "重试读取" })
  ] });
}
function kD(e, t, n) {
  return ro(e.id, /* @__PURE__ */ s.jsx(OT, { snap: t, bridge: n }));
}
function LT(e) {
  const t = [], n = /* @__PURE__ */ new Set();
  for (const r of e || [])
    for (const o of r.items || []) {
      if (o == null) continue;
      let i = "", l = "", a = "", c = null;
      if (typeof o == "string")
        i = o, /^https?:\/\//.test(o) ? l = o : a = o;
      else if (typeof o == "object") {
        const m = o;
        i = String(m.name || m.title || m.path || m.file || m.url || "成果"), l = String(
          m.url || m.href || (/^https?:\/\//.test(String(m.path || "")) ? m.path : "") || ""
        ), a = l ? "" : String(m.path || m.file || "");
        const d = m.size != null ? m.size : m.bytes;
        c = d == null ? null : Number(d);
      } else
        continue;
      const u = i + "|" + l + "|" + a;
      if (!i || n.has(u)) continue;
      n.add(u);
      const h = (i.split(".").pop() || "").toLowerCase(), f = l ? "link" : /^(png|jpe?g|gif|webp|svg|bmp)$/.test(h) ? "image" : h === "pdf" ? "pdf" : h === "xlsx" ? "sheet" : h === "csv" ? "csv" : /^(txt|md|json|log|py|js|ts|tsx|html|css|ya?ml|toml|sh)$/.test(h) ? "text" : "other";
      t.push({ name: i, url: l, path: a, from: r.from, size: c, kind: f });
    }
  return t;
}
const kj = {
  image: "图片",
  text: "文本",
  pdf: "PDF",
  sheet: "表格",
  csv: "CSV 表格",
  link: "链接",
  other: "文件"
};
let gl = null;
function zT() {
  return gl || (gl = import(new URL("assets/file-preview.js", document.baseURI).href).catch((t) => {
    throw gl = null, t;
  })), gl;
}
function $T({ preview: e }) {
  const t = Q.useRef(null), n = Q.useRef(null), [r, o] = Q.useState(""), i = Q.useRef(e);
  return i.current = e, Q.useEffect(() => {
    let l = !0;
    return zT().then((a) => {
      if (!l || !t.current) return;
      const c = i.current;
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
  }, [e.kind, e.name, e.blobUrl]), r ? /* @__PURE__ */ s.jsx("div", { className: "bc-err", role: "alert", children: r }) : /* @__PURE__ */ s.jsx("div", { ref: t, "data-bc-zone": "file-preview" });
}
const Pu = 8e3;
function VT(e = window.location) {
  const t = "/ui2/", n = e.pathname.indexOf(t);
  return n >= 0 ? e.pathname.slice(0, n + t.length) + "assets/monaco.js" : e.pathname.endsWith("/ui2") ? e.pathname + "/assets/monaco.js" : new URL("assets/monaco.js", e.href).href;
}
function BT({
  preview: e,
  bridge: t
}) {
  const n = Q.useRef(null), r = Q.useRef(null), [o, i] = Q.useState(
    "loading"
  ), [l, a] = Q.useState(!1), [c, u] = Q.useState(!1), [h, f] = Q.useState(""), m = !!e.writable && !!e.sha256, d = e.content.length > Pu;
  Q.useEffect(() => {
    let y = !1, j = null;
    return i("loading"), a(!1), f(""), import(
      /* @vite-ignore */
      VT()
    ).then((x) => y || !n.current ? null : x.mount(
      n.current,
      {
        name: e.name,
        path: e.path,
        content: e.content
      },
      m ? {
        onSave: (g) => t.onSavePreview(g),
        onDirtyChange: (g) => {
          a(g), g && f("");
        },
        onError: (g) => f("保存失败：" + g)
      } : {}
    )).then((x) => {
      if (y) {
        x == null || x.dispose();
        return;
      }
      j = x, r.current = x, x && i("ready");
    }).catch(() => {
      y || i("failed");
    }), () => {
      y = !0, j == null || j.dispose(), r.current === j && (r.current = null);
    };
  }, [e.name, e.path, e.content, m]);
  const v = () => {
    const y = r.current;
    !y || c || (u(!0), f(""), y.save().then((j) => {
      j && f("已保存到服务端文件。");
    }).catch(
      (j) => f(
        "保存失败：" + (j instanceof Error ? j.message : String(j))
      )
    ).then(() => u(!1)));
  };
  return o === "failed" ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx("div", { className: "bc-term-out", children: d ? e.content.slice(0, Pu) : e.content }),
    /* @__PURE__ */ s.jsxs("div", { className: "bc-note", children: [
      "代码编辑器加载失败，已显示纯文本预览",
      d ? `（前 ${Pu} 字，完整内容请下载）` : "",
      "。"
    ] })
  ] }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx(
      "div",
      {
        ref: n,
        className: "bc-monaco",
        role: "region",
        "aria-label": `代码预览：${e.name}`
      }
    ),
    /* @__PURE__ */ s.jsxs("div", { className: "bc-note", children: [
      o === "loading" ? "正在加载代码编辑器…" : m ? l ? "有未保存修改：点「保存」或按 Ctrl+S 原地保存到服务端文件（保存前服务端会核对文件未被他人改动）。" : "可编辑：修改后点「保存」或按 Ctrl+S 原地保存到服务端文件。" : "只读预览：当前账号对这个文件只有读权限（只读成员或他人空间），修改请下载后处理。",
      h ? " " + h : ""
    ] }),
    m && o === "ready" && /* @__PURE__ */ s.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ s.jsx("button", { type: "button", disabled: !l || c, onClick: v, children: c ? "保存中…" : "保存" }) })
  ] });
}
function WT({
  preview: e,
  bridge: t
}) {
  return /* @__PURE__ */ s.jsxs("div", { className: "bc-item", children: [
    /* @__PURE__ */ s.jsx("b", { children: e.name }),
    /* @__PURE__ */ s.jsxs("small", { children: [
      kj[e.kind],
      t.formatBytes(e.size) ? " · " + t.formatBytes(e.size) : "",
      e.path ? " · " + e.path : ""
    ] }),
    e.loading ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取预览…", rows: 2, className: "bc-note" }) : e.error ? /* @__PURE__ */ s.jsx(Ln, { className: "bc-err", text: e.error }) : e.kind === "image" && e.blobUrl ? /* @__PURE__ */ s.jsx("img", { className: "frame", alt: e.name, src: e.blobUrl }) : (e.kind === "pdf" || e.kind === "sheet" || e.kind === "csv") && e.blobUrl ? /* @__PURE__ */ s.jsx($T, { preview: e }) : e.content || e.kind === "text" ? /* @__PURE__ */ s.jsx(BT, { preview: e, bridge: t }) : /* @__PURE__ */ s.jsx("div", { className: "bc-note", children: "后端未返回可预览内容，可下载查看。" }),
    /* @__PURE__ */ s.jsx("div", { className: "bc-acts", children: /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => t.onClosePreview(), children: "关闭预览" }) })
  ] });
}
function HT({
  live: e,
  trash: t,
  bridge: n
}) {
  const [r, o] = Q.useState(""), i = !!t.restoringId || !!t.purgingId || t.emptying, l = t.loaded && t.entries.length > 0 ? "（" + t.entries.length + "）" : "";
  return /* @__PURE__ */ s.jsxs("div", { className: "bc-item", "data-bc-zone": "trash", children: [
    /* @__PURE__ */ s.jsxs("div", { className: "bc-acts", children: [
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          "aria-expanded": t.open,
          onClick: () => n.onTrashToggle(),
          children: t.open ? "收起回收站" : "回收站" + l
        }
      ),
      t.open && e && /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          disabled: t.loading,
          onClick: () => n.onTrashRefresh(),
          children: t.loading ? "读取中…" : "刷新回收站"
        }
      ),
      t.open && e && t.entries.length > 0 && (r === "empty" ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            disabled: i,
            onClick: () => {
              o(""), n.onTrashEmpty();
            },
            children: t.emptying ? "清空中…" : "确认清空（" + t.entries.length + " 条，不可恢复）"
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            type: "button",
            disabled: i,
            onClick: () => o(""),
            children: "取消"
          }
        )
      ] }) : /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          disabled: i,
          onClick: () => o("empty"),
          children: t.emptying ? "清空中…" : "清空回收站"
        }
      ))
    ] }),
    t.open && (e ? t.loading && !t.loaded ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取回收站…", rows: 2, className: "bc-note" }) : t.error ? /* @__PURE__ */ s.jsx(
      Ln,
      {
        className: "bc-err",
        text: t.error,
        onRetry: () => n.onTrashRefresh()
      }
    ) : t.entries.length === 0 ? /* @__PURE__ */ s.jsx(
      Se,
      {
        className: "bc-note",
        text: "回收站是空的。删除经审批执行后，文件会先移进回收站，可在这里恢复到原位置。"
      }
    ) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      t.entries.map((a) => {
        const c = a.path.split("/").filter(Boolean).pop() || a.path, u = n.formatDateTime(a.deletedAt), h = t.restoringId === a.backupId, f = t.purgingId === a.backupId, m = r === "restore:" + a.backupId, d = r === "purge:" + a.backupId;
        return /* @__PURE__ */ s.jsxs("div", { className: "bc-item", children: [
          /* @__PURE__ */ s.jsx("b", { children: c }),
          /* @__PURE__ */ s.jsxs("small", { children: [
            a.kind || "文件",
            a.path ? " · " + a.path : "",
            a.deletedBy ? " · 删除人：" + a.deletedBy : "",
            u ? " · " + u : ""
          ] }),
          /* @__PURE__ */ s.jsx("div", { className: "bc-acts", children: m ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => {
                  o(""), n.onTrashRestore(a);
                },
                children: h ? "恢复中…" : "确认恢复到原位置"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => o(""),
                children: "取消"
              }
            )
          ] }) : d ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => {
                  o(""), n.onTrashPurge(a);
                },
                children: f ? "彻底删除中…" : "确认彻底删除（不可恢复）"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => o(""),
                children: "取消"
              }
            )
          ] }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => o("restore:" + a.backupId),
                children: h ? "恢复中…" : "恢复"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                type: "button",
                disabled: i,
                onClick: () => o("purge:" + a.backupId),
                children: f ? "彻底删除中…" : "彻底删除"
              }
            )
          ] }) })
        ] }, a.backupId);
      }),
      /* @__PURE__ */ s.jsx("div", { className: "bc-note", children: "恢复会把文件移回原位置；原位置已有同名文件时后端会拒绝，先改名或移走它再恢复。彻底删除不可恢复，删前会再确认一次；清空只删你有权删的条目，只读共享条目会跳过并如实报数。" })
    ] }) : /* @__PURE__ */ s.jsx("div", { className: "bc-note", children: "未连接后端，回收站连接后显示。删除经审批执行后，文件会先移进回收站，可在这里恢复。" }))
  ] });
}
function UT({
  snap: e,
  bridge: t
}) {
  const n = LT(e.sources);
  return /* @__PURE__ */ s.jsxs("section", { className: "bc-sec", "data-bc-zone": "results", children: [
    /* @__PURE__ */ s.jsx("h4", { children: "成果" }),
    e.live ? e.loading && n.length === 0 ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取成果…", rows: 2, className: "bc-note" }) : n.length === 0 ? /* @__PURE__ */ s.jsx(
      Se,
      {
        className: "bc-note",
        text: "还没有成果。任务产出的文件会沉淀在这里。"
      }
    ) : n.map((r, o) => /* @__PURE__ */ s.jsxs("div", { className: "bc-item", children: [
      /* @__PURE__ */ s.jsx("b", { children: r.name }),
      /* @__PURE__ */ s.jsxs("small", { children: [
        kj[r.kind],
        t.formatBytes(r.size) ? " · " + t.formatBytes(r.size) : "",
        " · 来自：" + r.from
      ] }),
      /* @__PURE__ */ s.jsx("div", { className: "bc-acts", children: r.url ? /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => t.onOpen(r), children: "打开链接" }) : r.path ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => t.onView(r), children: "查看" }),
        /* @__PURE__ */ s.jsx("button", { type: "button", onClick: () => t.onDownload(r), children: "下载" })
      ] }) : /* @__PURE__ */ s.jsx("span", { className: "bc-note", children: "后端未给可打开链接或文件路径" }) })
    ] }, r.name + "|" + r.path + "|" + r.url + "|" + o)) : /* @__PURE__ */ s.jsx("div", { className: "bc-note", children: "未连接后端，成果连接后显示。" }),
    e.error && /* @__PURE__ */ s.jsx("div", { className: "bc-err", role: "alert", children: e.error }),
    e.preview && /* @__PURE__ */ s.jsx(WT, { preview: e.preview, bridge: t }),
    /* @__PURE__ */ s.jsx(HT, { live: e.live, trash: e.trash, bridge: t })
  ] });
}
const _u = /* @__PURE__ */ new Map();
function ED(e, t, n) {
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
    o = On(r), o._jcEl = r, _u.set(e, o);
  }
  return o.render(/* @__PURE__ */ s.jsx(UT, { snap: t, bridge: n })), !0;
}
const Ej = ["pending", "pending_assignment", "running", "reviewing"], pp = [
  ["", "全部"],
  ["pending_assignment", "待指派"],
  ["pending", "待执行"],
  ["running", "执行中"],
  ["reviewing", "复核中"],
  ["completed", "已完成"],
  ["failed", "失败"],
  ["cancelled", "已取消"]
], GT = [
  ["priority", "重要先做"],
  ["newest", "最新创建"],
  ["oldest", "最早创建"],
  ["updated", "最近更新"],
  ["title", "按标题"]
];
function KT({ snap: e, bridge: t }) {
  return /* @__PURE__ */ s.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务状态筛选", children: [
    pp.map(([n, r]) => /* @__PURE__ */ s.jsx(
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
    /* @__PURE__ */ s.jsx(
      te,
      {
        "aria-label": "任务排序",
        value: e.sort,
        onValueChange: (n) => t.onFilter(e.statusFilter, n),
        children: GT.map(([n, r]) => /* @__PURE__ */ s.jsx("option", { value: n, children: r }, n))
      }
    )
  ] });
}
function XT({ snap: e, bridge: t }) {
  const [n, r] = p.useState(""), [o, i] = p.useState(""), [l, a] = p.useState(!1);
  if (!e.employees.length)
    return /* @__PURE__ */ s.jsx("p", { className: "sub", children: "先创建一位 AI 员工，再派任务。" });
  const c = e.employees.some((h) => h.id === n) ? n : e.employees[0].id;
  async function u() {
    const h = o.trim();
    if (!(!h || l)) {
      a(!0);
      try {
        await t.onAssign(c, h) && i("");
      } finally {
        a(!1);
      }
    }
  }
  return /* @__PURE__ */ s.jsxs("div", { className: "work-form", children: [
    /* @__PURE__ */ s.jsx(
      te,
      {
        "aria-label": "选择员工",
        value: c,
        onValueChange: (h) => r(h),
        searchable: !0,
        children: e.employees.map((h) => /* @__PURE__ */ s.jsx("option", { value: h.id, children: h.name }, h.id))
      }
    ),
    /* @__PURE__ */ s.jsx(
      "input",
      {
        placeholder: "派一个任务，例如：整理本周客户询盘",
        "aria-label": "任务内容",
        value: o,
        onChange: (h) => i(h.target.value),
        onKeyDown: (h) => {
          h.key === "Enter" && !h.nativeEvent.isComposing && u();
        }
      }
    ),
    /* @__PURE__ */ s.jsx("button", { className: "chip", disabled: l, onClick: () => void u(), children: "派任务" })
  ] });
}
function YT({ snap: e, bridge: t }) {
  const [n, r] = p.useState(""), o = e.market;
  if (!e.live || !o) return null;
  const i = o.candidates.some((a) => a.id === n) ? n : (o.candidates.find((a) => a.available) || o.candidates[0] || { id: "" }).id, l = o.candidates.find((a) => a.id === i);
  return /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginBottom: 12 }, children: [
    /* @__PURE__ */ s.jsx("div", { className: "k", children: "任务市场" }),
    o.err ? /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
      "任务市场读取失败",
      /* @__PURE__ */ s.jsx("small", { children: o.err })
    ] }) }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "审查独立性",
        /* @__PURE__ */ s.jsx("small", { children: o.reviewLabel })
      ] }) }),
      o.candidates.length ? o.candidates.map((a) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        /* @__PURE__ */ s.jsx("b", { children: a.name }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          "信誉分 " + a.scoreLabel,
          " · 完成 " + a.completedLabel,
          " · 失败 " + a.failedLabel,
          " · 当前负载 " + a.loadLabel,
          a.available ? "" : " · 当前不可认领"
        ] })
      ] }) }, a.id)) : /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "暂无候选员工",
        /* @__PURE__ */ s.jsx("small", { children: "后端未返回可认领的员工。" })
      ] }) }),
      o.openTasks.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
        /* @__PURE__ */ s.jsxs("div", { className: "work-form", children: [
          /* @__PURE__ */ s.jsx(
            te,
            {
              searchable: !0,
              "aria-label": "认领员工",
              value: i,
              onValueChange: (a) => r(a),
              children: o.candidates.map((a) => /* @__PURE__ */ s.jsx("option", { value: a.id, children: a.name }, a.id))
            }
          ),
          /* @__PURE__ */ s.jsx("span", { className: "sub", children: "开放任务可认领给所选员工，或自动派工。" })
        ] }),
        o.openTasks.map((a) => /* @__PURE__ */ s.jsxs("div", { className: "work-row", children: [
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("b", { children: a.title }),
            /* @__PURE__ */ s.jsxs("small", { children: [
              a.statusLabel,
              a.priorityLabel ? " · " + a.priorityLabel : ""
            ] })
          ] }),
          /* @__PURE__ */ s.jsxs("div", { className: "work-acts", children: [
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                disabled: !i || !(l != null && l.available),
                onClick: () => t.onMarketClaim(a.id, i),
                children: "认领"
              }
            ),
            /* @__PURE__ */ s.jsx(
              "button",
              {
                className: "chip",
                onClick: () => t.onMarketAutoAssign(a.id),
                children: "自动派工"
              }
            )
          ] })
        ] }, a.id))
      ] }) : /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "暂无开放任务",
        /* @__PURE__ */ s.jsx("small", { children: "有待指派任务时会出现在这里。" })
      ] }) })
    ] })
  ] });
}
function qT({ snap: e, bridge: t }) {
  const [n, r] = p.useState(""), [o, i] = p.useState(!1), l = e.inquiry;
  if (!e.live || !l) return null;
  async function a() {
    const c = n.trim();
    if (!(!c || o)) {
      i(!0);
      try {
        await t.onInquiryCreate(c) && r("");
      } finally {
        i(!1);
      }
    }
  }
  return /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginBottom: 12 }, children: [
    /* @__PURE__ */ s.jsx("div", { className: "k", children: "外部请求" }),
    l.err ? /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
      "外部请求读取失败",
      /* @__PURE__ */ s.jsx("small", { children: l.err })
    ] }) }) : l.configured ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "请求处理",
        /* @__PURE__ */ s.jsx("small", { children: l.summaryLabel })
      ] }) }),
      /* @__PURE__ */ s.jsxs("div", { className: "work-form", children: [
        /* @__PURE__ */ s.jsx(
          "input",
          {
            placeholder: "粘贴外部请求文本（询盘/咨询）",
            "aria-label": "外部请求文本",
            value: n,
            onChange: (c) => r(c.target.value)
          }
        ),
        /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "chip",
            disabled: o,
            onClick: () => void a(),
            children: "登记并出草稿"
          }
        )
      ] }),
      l.items.length ? l.items.map((c) => /* @__PURE__ */ s.jsxs("div", { className: "work-row", children: [
        /* @__PURE__ */ s.jsxs("div", { children: [
          /* @__PURE__ */ s.jsx("b", { children: c.contact || "外部请求" }),
          /* @__PURE__ */ s.jsx("small", { children: c.statusLabel + (c.lineLabel ? " · " + c.lineLabel : "") + (c.belowFloor ? " · 破底线标红" : "") })
        ] }),
        /* @__PURE__ */ s.jsx("div", { className: "work-acts", children: /* @__PURE__ */ s.jsx(
          "button",
          {
            className: "chip",
            disabled: c.belowFloor,
            onClick: () => t.onInquiryRequestSend(c.id),
            children: "申请发送审批"
          }
        ) })
      ] }, c.id)) : /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "暂无外部请求",
        /* @__PURE__ */ s.jsx("small", { children: "粘贴文本登记后，草稿与跟进会出现在这里。" })
      ] }) })
    ] }) : /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
      "尚未配置目录",
      /* @__PURE__ */ s.jsx("small", { children: "先为当前空间配置目录与定价，粘贴的请求才能匹配出草稿。" })
    ] }) })
  ] });
}
const xf = {
  pending_assignment: ["pending", "cancelled"],
  pending: ["pending_assignment", "cancelled"],
  running: ["cancelled"],
  reviewing: ["cancelled"],
  failed: [],
  completed: [],
  cancelled: []
}, Wl = ["pending_assignment", "pending", "failed"], Lo = Object.fromEntries(
  pp.filter(([e]) => e)
);
function QT({
  employee: e
}) {
  const { isOver: t, setNodeRef: n } = hp({
    id: "emp:" + e.id,
    data: { kind: "employee", employeeId: e.id }
  });
  return /* @__PURE__ */ s.jsx(
    "span",
    {
      ref: n,
      className: "dnd-drop dnd-emp" + (t ? " is-over" : ""),
      "data-dnd-employee": e.id,
      children: e.name
    }
  );
}
function ZT({
  task: e,
  snap: t,
  pending: n,
  onReassign: r,
  onSetStatus: o
}) {
  const i = (xf[e.status] || []).length > 0 || Wl.includes(e.status), { attributes: l, listeners: a, setNodeRef: c, isDragging: u } = oj({
    id: "task:" + e.id,
    data: { kind: "task", taskId: e.id },
    disabled: !i || n
  }), h = xf[e.status] || [];
  return /* @__PURE__ */ s.jsxs(
    "div",
    {
      ref: c,
      className: "dnd-card" + (u ? " is-dragging" : ""),
      "data-dnd-task": e.id,
      children: [
        /* @__PURE__ */ s.jsxs("div", { className: "dnd-card-head", children: [
          /* @__PURE__ */ s.jsx("b", { children: e.title }),
          /* @__PURE__ */ s.jsx(
            "button",
            {
              type: "button",
              className: "dnd-handle",
              disabled: !i || n,
              "aria-label": "拖动任务「" + e.title + "」改派或改状态",
              title: i ? "拖到员工改派，拖到状态列改状态" : "这个状态不能拖动改动",
              ...l,
              ...a,
              children: "⠿"
            }
          )
        ] }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          e.assigneeName || "未指派",
          e.priorityLabel ? " · " + e.priorityLabel : "",
          e.createdAt ? " · " + e.createdAt : "",
          n ? " · 保存中…" : ""
        ] }),
        (Wl.includes(e.status) || h.length > 0) && /* @__PURE__ */ s.jsxs("div", { className: "dnd-card-acts", children: [
          Wl.includes(e.status) && t.employees.length > 0 && /* @__PURE__ */ s.jsxs(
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
                /* @__PURE__ */ s.jsx("option", { value: "", children: "改派给…" }),
                t.employees.filter((f) => f.id !== e.assigneeId).map((f) => /* @__PURE__ */ s.jsx("option", { value: f.id, children: f.name }, f.id))
              ]
            }
          ),
          h.length > 0 && /* @__PURE__ */ s.jsxs(
            te,
            {
              "aria-label": "改任务「" + e.title + "」状态",
              value: "",
              disabled: n,
              onValueChange: (f) => {
                f && o(e, f);
              },
              children: [
                /* @__PURE__ */ s.jsx("option", { value: "", children: "改状态…" }),
                h.map((f) => /* @__PURE__ */ s.jsx("option", { value: f, children: Lo[f] }, f))
              ]
            }
          )
        ] })
      ]
    }
  );
}
function JT({
  status: e,
  tasks: t,
  snap: n,
  pendingIds: r,
  onReassign: o,
  onSetStatus: i
}) {
  const l = ["pending_assignment", "pending", "cancelled"].includes(e), { isOver: a, setNodeRef: c } = hp({
    id: "col:" + e,
    data: { kind: "column", status: e }
  });
  return /* @__PURE__ */ s.jsxs(
    "section",
    {
      ref: c,
      className: "dnd-col" + (a ? " is-over" : "") + (l ? "" : " is-system"),
      "data-dnd-column": e,
      "aria-label": Lo[e] + "列",
      children: [
        /* @__PURE__ */ s.jsxs("div", { className: "dnd-col-head", children: [
          /* @__PURE__ */ s.jsx("b", { children: Lo[e] }),
          /* @__PURE__ */ s.jsx("span", { children: t.length })
        ] }),
        !l && /* @__PURE__ */ s.jsx("p", { className: "dnd-col-note", children: "系统状态，不能拖入" }),
        t.map((u) => /* @__PURE__ */ s.jsx(
          ZT,
          {
            task: u,
            snap: n,
            pending: r.has(u.id),
            onReassign: o,
            onSetStatus: i
          },
          u.id
        )),
        !t.length && /* @__PURE__ */ s.jsx("p", { className: "dnd-col-note", children: "暂无" })
      ]
    }
  );
}
function eD({ snap: e, bridge: t }) {
  const n = ij(), [r, o] = p.useState({}), [i, l] = p.useState(/* @__PURE__ */ new Set()), [a, c] = p.useState(""), [u, h] = p.useState(""), f = e.tasks.map((w) => {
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
  function v(w, b) {
    const C = e.employees.find((E) => E.id === b);
    if (C) {
      if (!Wl.includes(w.status)) {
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
  function y(w, b) {
    if (b !== w.status) {
      if (!(xf[w.status] || []).includes(b)) {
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
    h(String(w.active.id)), c("");
  }
  function x(w) {
    var S;
    h("");
    const b = String(((S = w.active.data.current) == null ? void 0 : S.taskId) ?? ""), C = f.find((M) => M.id === b), E = w.over;
    if (!C || !E) return;
    const k = E.data.current || {};
    k.kind === "employee" ? v(C, String(k.employeeId)) : k.kind === "column" && y(C, String(k.status));
  }
  const g = f.find((w) => "task:" + w.id === u);
  return /* @__PURE__ */ s.jsxs(
    rj,
    {
      sensors: n,
      collisionDetection: cj,
      onDragStart: j,
      onDragEnd: x,
      onDragCancel: () => h(""),
      accessibility: {
        announcements: lj(m),
        screenReaderInstructions: { draggable: aj }
      },
      children: [
        /* @__PURE__ */ s.jsxs("p", { className: "sub dnd-hint", children: [
          "把任务卡拖到员工身上改派，拖到状态列改状态； 执行中、复核中、已完成、失败由系统和验证决定，不能拖入。",
          !e.live && "演示模式：拖动只改本机演示数据。"
        ] }),
        e.employees.length > 0 && /* @__PURE__ */ s.jsxs("div", { className: "dnd-emp-strip", "aria-label": "拖到员工改派", children: [
          /* @__PURE__ */ s.jsx("span", { className: "sub", children: "改派给：" }),
          e.employees.map((w) => /* @__PURE__ */ s.jsx(QT, { employee: w }, w.id))
        ] }),
        a && /* @__PURE__ */ s.jsx("p", { className: "dnd-error", role: "alert", children: a }),
        /* @__PURE__ */ s.jsx("div", { className: "dnd-cols", children: pp.filter(([w]) => w).map(([w]) => /* @__PURE__ */ s.jsx(
          JT,
          {
            status: w,
            tasks: f.filter((b) => b.status === w),
            snap: e,
            pendingIds: i,
            onReassign: v,
            onSetStatus: y
          },
          w
        )) }),
        /* @__PURE__ */ s.jsx(sj, { children: g ? /* @__PURE__ */ s.jsx("div", { className: "dnd-card dnd-overlay", children: /* @__PURE__ */ s.jsx("b", { children: g.title }) }) : null })
      ]
    }
  );
}
let qg = !1, Ps = null;
function tD() {
  if (!Ps) {
    let e = window.location.pathname.replace(/\/index\.html$/, "/");
    e.endsWith("/") || (e += "/"), Ps = import(
      /* @vite-ignore */
      e + "assets/org-flow.js"
    ), Ps.catch(() => {
      Ps = null;
    });
  }
  return Ps;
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
function nD({ snap: e, bridge: t }) {
  const [, n] = p.useState(0), r = () => n((d) => d + 1);
  function o(d) {
    !d || !d.clientWidth || (B.hostEl || (B.hostEl = document.createElement("div"), B.hostEl.setAttribute("data-workflow-editor-host", "1")), B.hostEl.parentElement !== d && d.appendChild(B.hostEl));
  }
  if (!e.live || !t.onLoadWorkflowGraph || !t.onSaveWorkflowGraph) return null;
  const i = B.data, l = (i == null ? void 0 : i.definitions.find(
    (d) => d.def_id === B.selectedId
  )) || null;
  p.useEffect(() => {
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
      const v = d.definitions[0] || null;
      B.selectedId = v ? v.def_id : "", B.draft = v ? { nodes: v.nodes, edges: v.edges } : null, B.dirty = !1;
    } catch (d) {
      B.err = "流程定义读取失败：" + String(
        (d == null ? void 0 : d.message) || d
      );
    } finally {
      B.loading = !1, r(), c();
    }
  }
  function c() {
    var y;
    const d = (y = B.data) == null ? void 0 : y.definitions.find(
      (j) => j.def_id === B.selectedId
    );
    if (!d || !B.data) return;
    const v = d.def_id + "@" + d.version;
    B.mountedKey === v && B.handle || tD().then((j) => {
      var g;
      if (!B.hostEl || B.mountedKey === v && B.handle) return;
      (g = B.handle) == null || g.unmount();
      const x = B.hostEl.clientWidth || 720;
      B.handle = j.mountWorkflow(B.hostEl, {
        graphKey: v,
        graph: B.draft || { nodes: d.nodes, edges: d.edges },
        nodeTypes: B.data.nodeTypes,
        availWidth: x
      }, {
        onChange(w) {
          B.draft = w, B.dirty = !0, B.status = "", r();
        }
      }), B.mountedKey = v, B.chunkErr = "", r();
    }).catch(() => {
      B.chunkErr = "流程图编辑层未加载（离线或资源缺失），下面是后端定义的节点/连线清单，只读。", r();
    });
  }
  function u(d) {
    var y;
    B.selectedId = d;
    const v = (y = B.data) == null ? void 0 : y.definitions.find((j) => j.def_id === d);
    B.draft = v ? { nodes: v.nodes, edges: v.edges } : null, B.dirty = !1, B.err = "", B.status = "", r(), c();
  }
  async function h() {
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
            (v) => v.def_id === d.def_id ? d : v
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
  return /* @__PURE__ */ s.jsxs(
    "div",
    {
      className: "card",
      style: { marginTop: "var(--sp-3)" },
      "data-workflow-graph-entry": "1",
      children: [
        /* @__PURE__ */ s.jsx("div", { className: "k", children: "流程图编辑" }),
        B.open ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsxs(
            "div",
            {
              className: "work-form",
              role: "group",
              "aria-label": "流程图编辑",
              style: { flexWrap: "wrap" },
              children: [
                /* @__PURE__ */ s.jsx(
                  te,
                  {
                    "aria-label": "选择流程定义",
                    value: B.selectedId,
                    onValueChange: u,
                    children: ((i == null ? void 0 : i.definitions) || []).map((d) => /* @__PURE__ */ s.jsxs("option", { value: d.def_id, children: [
                      d.name,
                      "（版本 ",
                      d.version,
                      "）"
                    ] }, d.def_id))
                  }
                ),
                /* @__PURE__ */ s.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: B.saving,
                    onClick: () => void f(),
                    children: "＋ 新建流程"
                  }
                ),
                /* @__PURE__ */ s.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: !l || !B.dirty || B.saving,
                    onClick: () => void h(),
                    children: B.saving ? "保存中…" : "保存流程图"
                  }
                ),
                /* @__PURE__ */ s.jsx(
                  "button",
                  {
                    type: "button",
                    className: "chip",
                    disabled: B.loading,
                    onClick: () => void m(),
                    children: "重新加载"
                  }
                ),
                B.dirty && /* @__PURE__ */ s.jsx("span", { className: "sub", children: "有未保存的修改" })
              ]
            }
          ),
          B.loading && /* @__PURE__ */ s.jsx("p", { className: "sub", children: "正在读取流程定义…" }),
          B.err && /* @__PURE__ */ s.jsx("p", { className: "dnd-error", role: "alert", children: B.err }),
          B.status && /* @__PURE__ */ s.jsx("p", { className: "sub", role: "status", children: B.status }),
          B.chunkErr && /* @__PURE__ */ s.jsx("p", { className: "sub", role: "status", children: B.chunkErr }),
          i && !i.definitions.length && !B.loading && /* @__PURE__ */ s.jsx("p", { className: "sub", children: "还没有流程定义，点「＋ 新建流程」创建第一条。" }),
          /* @__PURE__ */ s.jsx("div", { ref: o }),
          B.chunkErr && l && /* @__PURE__ */ s.jsxs("div", { children: [
            l.nodes.map((d) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
              d.name,
              /* @__PURE__ */ s.jsx("small", { children: d.type })
            ] }) }, d.id)),
            l.edges.map((d, v) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
              d.from,
              " → ",
              d.to
            ] }) }, d.id || v))
          ] })
        ] }) : /* @__PURE__ */ s.jsxs("div", { className: "work-row", children: [
          /* @__PURE__ */ s.jsxs("div", { children: [
            /* @__PURE__ */ s.jsx("b", { children: "工作流定义" }),
            /* @__PURE__ */ s.jsx("small", { children: "节点与连线来自后端流程定义，编辑后保存回后端。" })
          ] }),
          /* @__PURE__ */ s.jsx(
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
function rD({ snap: e, bridge: t }) {
  const [n, r] = p.useState(qg);
  function o(i) {
    qg = i, r(i), i && e.statusFilter && t.onFilter("", e.sort);
  }
  return /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
    /* @__PURE__ */ s.jsx(XT, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(YT, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsx(qT, { snap: e, bridge: t }),
    /* @__PURE__ */ s.jsxs("div", { className: "work-form", role: "group", "aria-label": "任务视图", children: [
      /* @__PURE__ */ s.jsx(
        "button",
        {
          className: "chip",
          type: "button",
          "aria-pressed": !n,
          onClick: () => o(!1),
          children: "列表"
        }
      ),
      /* @__PURE__ */ s.jsx(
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
    n ? /* @__PURE__ */ s.jsx(eD, { snap: e, bridge: t }) : /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx(KT, { snap: e, bridge: t }),
      e.tasks.length ? /* @__PURE__ */ s.jsx("div", { className: "card", children: /* @__PURE__ */ s.jsx(
        rp,
        {
          ariaLabel: "任务表",
          data: e.tasks,
          getRowId: (i) => i.id,
          filterPlaceholder: "筛选任务…",
          emptyText: e.statusFilter ? "暂无此状态的任务" : "暂无任务",
          selectable: (i) => e.live ? Ej.includes(i.status) : i.status !== "completed",
          bulkActions: e.live ? [{ label: "批量取消", onRun: t.onBatchCancel }] : [{ label: "批量标记完成", onRun: t.onBatchDemoDone }],
          columns: oD(e, t)
        }
      ) }) : /* @__PURE__ */ s.jsx(
        Se,
        {
          variant: "page",
          title: e.statusFilter ? "暂无此状态的任务" : "暂无任务"
        }
      )
    ] }),
    e.detail && /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ s.jsx("div", { className: "k", children: "任务详情" }),
      /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        /* @__PURE__ */ s.jsx("b", { children: e.detail.title }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          e.detail.statusLabel,
          e.detail.error ? " · " + e.detail.error : ""
        ] })
      ] }) }),
      e.detail.steps.map((i, l) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        i.name,
        /* @__PURE__ */ s.jsx("small", { children: i.statusLabel })
      ] }) }, "s" + l)),
      (e.detail.reviews || []).map((i, l) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "审查辩论 · ",
        i.verdictLabel,
        /* @__PURE__ */ s.jsx("small", { children: /* @__PURE__ */ s.jsx(UR, { text: i.summary }) })
      ] }) }, "v" + l)),
      e.detail.runs.map((i, l) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "执行记录",
        /* @__PURE__ */ s.jsxs("small", { children: [
          i.status,
          i.error ? " · " + i.error : ""
        ] })
      ] }) }, "r" + l))
    ] }),
    e.live && (e.recoveryRuns.length || e.recoveryErr) ? /* @__PURE__ */ s.jsxs("div", { className: "card", style: { marginTop: "var(--sp-3)" }, children: [
      /* @__PURE__ */ s.jsx("div", { className: "k", children: "流程运行恢复" }),
      e.recoveryErr ? /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        "恢复状态读取失败",
        /* @__PURE__ */ s.jsx("small", { children: e.recoveryErr })
      ] }) }) : e.recoveryRuns.map((i) => /* @__PURE__ */ s.jsx("div", { className: "work-row", children: /* @__PURE__ */ s.jsxs("div", { children: [
        /* @__PURE__ */ s.jsx("b", { children: i.name }),
        /* @__PURE__ */ s.jsxs("small", { children: [
          i.statusLabel,
          " · ",
          /* @__PURE__ */ s.jsx("span", { "data-recovery-state": i.recoveryState, children: i.recoveryLabel })
        ] })
      ] }) }, i.id))
    ] }) : null,
    /* @__PURE__ */ s.jsx(nD, { snap: e, bridge: t })
  ] });
}
function oD(e, t) {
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
        return /* @__PURE__ */ s.jsx("div", { className: "work-acts", children: e.live ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
          /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onDetail(r.id), children: "详情" }),
          r.status === "failed" && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onRetry(r.id), children: "重试" }),
          Ej.includes(r.status) && /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onCancel(r.id), children: e.confirmCancelId === r.id ? "确认取消" : "取消" })
        ] }) : /* @__PURE__ */ s.jsx("button", { className: "chip", onClick: () => t.onDemoDone(r.id), children: r.status === "completed" ? "已完成" : "标记完成" }) });
      }
    }
  ];
}
const Iu = /* @__PURE__ */ new Map();
function ND(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = Iu.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    Iu.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = On(r), o._jcEl = r, Iu.set(e, o);
  }
  return o.render(/* @__PURE__ */ s.jsx(rD, { snap: t, bridge: n })), !0;
}
const Qg = {
  supported: "有来源支持",
  conflict: "来源冲突",
  not_found: "查不到",
  unverified: "未核实"
}, sD = {
  primary: "一手来源",
  authoritative: "权威来源",
  secondary: "二手来源",
  community: "社区来源",
  unknown: "可信度未分档"
}, iD = {
  supports: "支持",
  contradicts: "反驳",
  neutral: "相关"
};
function yf(e) {
  if (!e) return "";
  const t = Date.parse(e);
  return Number.isNaN(t) ? e : new Date(t).toLocaleString("zh-CN", { hour12: !1 });
}
function vl({ source: e, bridge: t }) {
  const [n, r] = Q.useState(!1), o = yf(e.fetchedAt), i = yf(e.publishedAt);
  return /* @__PURE__ */ s.jsxs("div", { className: "jc-ev-src", "data-stance": e.stance, children: [
    /* @__PURE__ */ s.jsxs("div", { className: "jc-ev-src-head", children: [
      /* @__PURE__ */ s.jsx("span", { className: "jc-ev-badge jc-ev-tier-" + e.trustTier, children: sD[e.trustTier] }),
      /* @__PURE__ */ s.jsx("span", { className: "jc-ev-badge jc-ev-stance", children: iD[e.stance] }),
      e.kind === "file" ? /* @__PURE__ */ s.jsx("span", { className: "jc-ev-badge", children: "文件版本" }) : e.kind === "screenshot" ? /* @__PURE__ */ s.jsx("span", { className: "jc-ev-badge", children: "截图引用" }) : null
    ] }),
    e.url ? /* @__PURE__ */ s.jsx(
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
    ) : /* @__PURE__ */ s.jsx("span", { className: "jc-ev-src-title", children: e.title || "未命名来源" }),
    /* @__PURE__ */ s.jsxs("div", { className: "jc-ev-src-meta", children: [
      e.publisher ? /* @__PURE__ */ s.jsx("span", { children: e.publisher }) : null,
      i ? /* @__PURE__ */ s.jsxs("span", { children: [
        "发布 ",
        i
      ] }) : null,
      o ? /* @__PURE__ */ s.jsxs("span", { children: [
        "抓取 ",
        o
      ] }) : null,
      e.filePath ? /* @__PURE__ */ s.jsx("span", { children: e.filePath }) : null,
      e.fileVersion ? /* @__PURE__ */ s.jsxs("span", { children: [
        "版本 ",
        e.fileVersion
      ] }) : null,
      e.sha256 ? /* @__PURE__ */ s.jsxs("span", { title: e.sha256, children: [
        "sha256 ",
        e.sha256.slice(0, 12),
        "…"
      ] }) : null
    ] }),
    e.excerpt ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsx("blockquote", { className: n ? "jc-ev-excerpt open" : "jc-ev-excerpt", children: e.excerpt }),
      e.excerpt.length > 120 ? /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "jc-ev-more",
          "aria-expanded": n,
          onClick: () => r(!n),
          children: n ? "收起摘录" : "展开原文摘录"
        }
      ) : null
    ] }) : /* @__PURE__ */ s.jsx("p", { className: "jc-ev-noexcerpt", children: "后端未保存原文摘录，点标题打开原文核对。" }),
    e.kind !== "web" && (e.filePath || e.screenshotUrl) ? /* @__PURE__ */ s.jsx(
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
function lD({ claim: e, bridge: t }) {
  const n = e.sources.filter((l) => l.stance === "supports"), r = e.sources.filter((l) => l.stance === "contradicts"), o = e.sources.filter((l) => l.stance === "neutral"), i = e.status === "conflict" || n.length > 0 && r.length > 0;
  return /* @__PURE__ */ s.jsxs("article", { className: "jc-ev-claim", "data-status": e.status, children: [
    /* @__PURE__ */ s.jsxs("div", { className: "jc-ev-claim-head", children: [
      /* @__PURE__ */ s.jsx("span", { className: "jc-ev-badge jc-ev-status-" + e.status, children: i && e.status !== "conflict" ? Qg.conflict : Qg[e.status] }),
      /* @__PURE__ */ s.jsxs("span", { className: "jc-ev-count", children: [
        e.sources.length,
        " 个来源"
      ] })
    ] }),
    /* @__PURE__ */ s.jsx("p", { className: "jc-ev-claim-text", children: e.text }),
    e.status === "not_found" ? /* @__PURE__ */ s.jsxs("p", { className: "jc-ev-notfound", role: "status", children: [
      "查不到可靠来源",
      e.notFoundReason ? "：" + e.notFoundReason : "，这条结论没有来源支撑，不要当已核实使用。"
    ] }) : null,
    i ? /* @__PURE__ */ s.jsxs("div", { className: "jc-ev-compare", children: [
      /* @__PURE__ */ s.jsxs("section", { "aria-label": "支持的来源", children: [
        /* @__PURE__ */ s.jsxs("h5", { children: [
          "支持（",
          n.length,
          "）"
        ] }),
        n.map((l) => /* @__PURE__ */ s.jsx(vl, { source: l, bridge: t }, l.id)),
        n.length ? null : /* @__PURE__ */ s.jsx("p", { className: "jc-ev-empty", children: "无" })
      ] }),
      /* @__PURE__ */ s.jsxs("section", { "aria-label": "反驳的来源", children: [
        /* @__PURE__ */ s.jsxs("h5", { children: [
          "反驳（",
          r.length,
          "）"
        ] }),
        r.map((l) => /* @__PURE__ */ s.jsx(vl, { source: l, bridge: t }, l.id)),
        r.length ? null : /* @__PURE__ */ s.jsx("p", { className: "jc-ev-empty", children: "无" })
      ] })
    ] }) : e.sources.map((l) => /* @__PURE__ */ s.jsx(vl, { source: l, bridge: t }, l.id)),
    i && o.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      /* @__PURE__ */ s.jsxs("h5", { className: "jc-ev-neutral-h", children: [
        "相关来源（",
        o.length,
        "）"
      ] }),
      o.map((l) => /* @__PURE__ */ s.jsx(vl, { source: l, bridge: t }, l.id))
    ] }) : null,
    e.status !== "not_found" && !e.sources.length ? /* @__PURE__ */ s.jsx("p", { className: "jc-ev-notfound", role: "status", children: "这条结论还没有挂来源，按未核实看待。" }) : null
  ] });
}
function aD({ snap: e, bridge: t }) {
  const n = yf(e.checkedAt);
  return /* @__PURE__ */ s.jsxs("section", { className: "bc-sec jc-ev", "aria-label": "结论证据", children: [
    /* @__PURE__ */ s.jsxs("h4", { children: [
      "结论证据",
      /* @__PURE__ */ s.jsxs("span", { className: "bc-tag", children: [
        e.question || e.taskTitle || "当前任务",
        n ? " · 核查于 " + n : ""
      ] })
    ] }),
    e.live ? e.loading ? /* @__PURE__ */ s.jsx(xn, { label: "正在读取结论证据…", rows: 3 }) : e.noSpace ? /* @__PURE__ */ s.jsx(
      Se,
      {
        title: "未选择 Space",
        text: "证据账本按 Space 隔离，先选择当前 Space 再看结论证据；未选时不发请求、不显示假证据。",
        actionLabel: "重新检查",
        onAction: t.onRefresh
      }
    ) : e.notWired ? /* @__PURE__ */ s.jsx(
      Se,
      {
        title: "证据链未接通或无权读取",
        text: "后端没有证据账本接口，或当前 Space 不是成员无权读取（404）。这不是查不到，结论先按未核实看待。",
        actionLabel: "重新检查",
        onAction: t.onRefresh
      }
    ) : e.error ? /* @__PURE__ */ s.jsx(
      Ln,
      {
        title: "证据读取失败",
        text: e.error,
        onRetry: t.onRefresh
      }
    ) : e.claims.length ? /* @__PURE__ */ s.jsxs(s.Fragment, { children: [
      e.claims.map((r) => /* @__PURE__ */ s.jsx(lD, { claim: r, bridge: t }, r.id)),
      /* @__PURE__ */ s.jsx(
        "button",
        {
          type: "button",
          className: "jc-ev-more",
          onClick: t.onRefresh,
          children: "刷新证据"
        }
      )
    ] }) : /* @__PURE__ */ s.jsx(
      Se,
      {
        title: "查不到证据记录",
        text: e.notFoundReason || "这个任务还没有结论证据：可能还没做深度研究，或研究没找到可靠来源。没有来源的结论不要当已核实使用。",
        actionLabel: "刷新",
        onAction: t.onRefresh
      }
    ) : /* @__PURE__ */ s.jsx(
      Se,
      {
        title: "未连接后端",
        text: "连接后端后，这里显示每条结论的来源链接、原文摘录与可信分档；现在不显示假证据。"
      }
    )
  ] });
}
const Tu = /* @__PURE__ */ new Map();
function RD(e, t, n) {
  const r = document.getElementById(e);
  if (!r) return !1;
  let o = Tu.get(e);
  if (o && !r.firstChild) {
    try {
      o.unmount();
    } catch {
    }
    Tu.delete(e), o = void 0;
  }
  if (!o || o._jcEl !== r) {
    if (o)
      try {
        o.unmount();
      } catch {
      }
    o = On(r), o._jcEl = r, Tu.set(e, o);
  }
  return o.render(/* @__PURE__ */ s.jsx(aD, { snap: t, bridge: n })), !0;
}
export {
  kD as mountApprovalTierIsland,
  SD as mountAppsError,
  wD as mountAppsIsland,
  jD as mountAppsModal,
  bD as mountConnectIsland,
  vD as mountOrgStageIsland,
  gD as mountProfileIsland,
  mD as mountSettingsIsland,
  xD as mountSkillsIsland,
  yD as mountSkillsModal,
  CD as mountUsageIsland,
  RD as renderEvidenceIsland,
  ED as renderFilesIsland,
  ND as renderTaskIsland
};
