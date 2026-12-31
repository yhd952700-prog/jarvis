function Ss(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var cp = { exports: {} }, Zl = {}, fp = { exports: {} }, X = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ei = Symbol.for("react.element"), im = Symbol.for("react.portal"), lm = Symbol.for("react.fragment"), om = Symbol.for("react.strict_mode"), am = Symbol.for("react.profiler"), sm = Symbol.for("react.provider"), um = Symbol.for("react.context"), cm = Symbol.for("react.forward_ref"), fm = Symbol.for("react.suspense"), pm = Symbol.for("react.memo"), dm = Symbol.for("react.lazy"), Vu = Symbol.iterator;
function hm(e) {
  return e === null || typeof e != "object" ? null : (e = Vu && e[Vu] || e["@@iterator"], typeof e == "function" ? e : null);
}
var pp = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, dp = Object.assign, hp = {};
function yr(e, n, t) {
  this.props = e, this.context = n, this.refs = hp, this.updater = t || pp;
}
yr.prototype.isReactComponent = {};
yr.prototype.setState = function(e, n) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, n, "setState");
};
yr.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function gp() {
}
gp.prototype = yr.prototype;
function _s(e, n, t) {
  this.props = e, this.context = n, this.refs = hp, this.updater = t || pp;
}
var bs = _s.prototype = new gp();
bs.constructor = _s;
dp(bs, yr.prototype);
bs.isPureReactComponent = !0;
var Wu = Array.isArray, mp = Object.prototype.hasOwnProperty, Cs = { current: null }, yp = { key: !0, ref: !0, __self: !0, __source: !0 };
function kp(e, n, t) {
  var r, i = {}, l = null, o = null;
  if (n != null) for (r in n.ref !== void 0 && (o = n.ref), n.key !== void 0 && (l = "" + n.key), n) mp.call(n, r) && !yp.hasOwnProperty(r) && (i[r] = n[r]);
  var a = arguments.length - 2;
  if (a === 1) i.children = t;
  else if (1 < a) {
    for (var s = Array(a), u = 0; u < a; u++) s[u] = arguments[u + 2];
    i.children = s;
  }
  if (e && e.defaultProps) for (r in a = e.defaultProps, a) i[r] === void 0 && (i[r] = a[r]);
  return { $$typeof: Ei, type: e, key: l, ref: o, props: i, _owner: Cs.current };
}
function gm(e, n) {
  return { $$typeof: Ei, type: e.type, key: n, ref: e.ref, props: e.props, _owner: e._owner };
}
function Ts(e) {
  return typeof e == "object" && e !== null && e.$$typeof === Ei;
}
function mm(e) {
  var n = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(t) {
    return n[t];
  });
}
var Ku = /\/+/g;
function Co(e, n) {
  return typeof e == "object" && e !== null && e.key != null ? mm("" + e.key) : n.toString(36);
}
function ol(e, n, t, r, i) {
  var l = typeof e;
  (l === "undefined" || l === "boolean") && (e = null);
  var o = !1;
  if (e === null) o = !0;
  else switch (l) {
    case "string":
    case "number":
      o = !0;
      break;
    case "object":
      switch (e.$$typeof) {
        case Ei:
        case im:
          o = !0;
      }
  }
  if (o) return o = e, i = i(o), e = r === "" ? "." + Co(o, 0) : r, Wu(i) ? (t = "", e != null && (t = e.replace(Ku, "$&/") + "/"), ol(i, n, t, "", function(u) {
    return u;
  })) : i != null && (Ts(i) && (i = gm(i, t + (!i.key || o && o.key === i.key ? "" : ("" + i.key).replace(Ku, "$&/") + "/") + e)), n.push(i)), 1;
  if (o = 0, r = r === "" ? "." : r + ":", Wu(e)) for (var a = 0; a < e.length; a++) {
    l = e[a];
    var s = r + Co(l, a);
    o += ol(l, n, t, s, i);
  }
  else if (s = hm(e), typeof s == "function") for (e = s.call(e), a = 0; !(l = e.next()).done; ) l = l.value, s = r + Co(l, a++), o += ol(l, n, t, s, i);
  else if (l === "object") throw n = String(e), Error("Objects are not valid as a React child (found: " + (n === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : n) + "). If you meant to render a collection of children, use an array instead.");
  return o;
}
function Pi(e, n, t) {
  if (e == null) return e;
  var r = [], i = 0;
  return ol(e, r, "", "", function(l) {
    return n.call(t, l, i++);
  }), r;
}
function ym(e) {
  if (e._status === -1) {
    var n = e._result;
    n = n(), n.then(function(t) {
      (e._status === 0 || e._status === -1) && (e._status = 1, e._result = t);
    }, function(t) {
      (e._status === 0 || e._status === -1) && (e._status = 2, e._result = t);
    }), e._status === -1 && (e._status = 0, e._result = n);
  }
  if (e._status === 1) return e._result.default;
  throw e._result;
}
var Be = { current: null }, al = { transition: null }, km = { ReactCurrentDispatcher: Be, ReactCurrentBatchConfig: al, ReactCurrentOwner: Cs };
function vp() {
  throw Error("act(...) is not supported in production builds of React.");
}
X.Children = { map: Pi, forEach: function(e, n, t) {
  Pi(e, function() {
    n.apply(this, arguments);
  }, t);
}, count: function(e) {
  var n = 0;
  return Pi(e, function() {
    n++;
  }), n;
}, toArray: function(e) {
  return Pi(e, function(n) {
    return n;
  }) || [];
}, only: function(e) {
  if (!Ts(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
X.Component = yr;
X.Fragment = lm;
X.Profiler = am;
X.PureComponent = _s;
X.StrictMode = om;
X.Suspense = fm;
X.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = km;
X.act = vp;
X.cloneElement = function(e, n, t) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = dp({}, e.props), i = e.key, l = e.ref, o = e._owner;
  if (n != null) {
    if (n.ref !== void 0 && (l = n.ref, o = Cs.current), n.key !== void 0 && (i = "" + n.key), e.type && e.type.defaultProps) var a = e.type.defaultProps;
    for (s in n) mp.call(n, s) && !yp.hasOwnProperty(s) && (r[s] = n[s] === void 0 && a !== void 0 ? a[s] : n[s]);
  }
  var s = arguments.length - 2;
  if (s === 1) r.children = t;
  else if (1 < s) {
    a = Array(s);
    for (var u = 0; u < s; u++) a[u] = arguments[u + 2];
    r.children = a;
  }
  return { $$typeof: Ei, type: e.type, key: i, ref: l, props: r, _owner: o };
};
X.createContext = function(e) {
  return e = { $$typeof: um, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: sm, _context: e }, e.Consumer = e;
};
X.createElement = kp;
X.createFactory = function(e) {
  var n = kp.bind(null, e);
  return n.type = e, n;
};
X.createRef = function() {
  return { current: null };
};
X.forwardRef = function(e) {
  return { $$typeof: cm, render: e };
};
X.isValidElement = Ts;
X.lazy = function(e) {
  return { $$typeof: dm, _payload: { _status: -1, _result: e }, _init: ym };
};
X.memo = function(e, n) {
  return { $$typeof: pm, type: e, compare: n === void 0 ? null : n };
};
X.startTransition = function(e) {
  var n = al.transition;
  al.transition = {};
  try {
    e();
  } finally {
    al.transition = n;
  }
};
X.unstable_act = vp;
X.useCallback = function(e, n) {
  return Be.current.useCallback(e, n);
};
X.useContext = function(e) {
  return Be.current.useContext(e);
};
X.useDebugValue = function() {
};
X.useDeferredValue = function(e) {
  return Be.current.useDeferredValue(e);
};
X.useEffect = function(e, n) {
  return Be.current.useEffect(e, n);
};
X.useId = function() {
  return Be.current.useId();
};
X.useImperativeHandle = function(e, n, t) {
  return Be.current.useImperativeHandle(e, n, t);
};
X.useInsertionEffect = function(e, n) {
  return Be.current.useInsertionEffect(e, n);
};
X.useLayoutEffect = function(e, n) {
  return Be.current.useLayoutEffect(e, n);
};
X.useMemo = function(e, n) {
  return Be.current.useMemo(e, n);
};
X.useReducer = function(e, n, t) {
  return Be.current.useReducer(e, n, t);
};
X.useRef = function(e) {
  return Be.current.useRef(e);
};
X.useState = function(e) {
  return Be.current.useState(e);
};
X.useSyncExternalStore = function(e, n, t) {
  return Be.current.useSyncExternalStore(e, n, t);
};
X.useTransition = function() {
  return Be.current.useTransition();
};
X.version = "18.3.1";
fp.exports = X;
var Ns = fp.exports;
const wp = /* @__PURE__ */ Ss(Ns);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var vm = Ns, wm = Symbol.for("react.element"), xm = Symbol.for("react.fragment"), Em = Object.prototype.hasOwnProperty, Sm = vm.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, _m = { key: !0, ref: !0, __self: !0, __source: !0 };
function xp(e, n, t) {
  var r, i = {}, l = null, o = null;
  t !== void 0 && (l = "" + t), n.key !== void 0 && (l = "" + n.key), n.ref !== void 0 && (o = n.ref);
  for (r in n) Em.call(n, r) && !_m.hasOwnProperty(r) && (i[r] = n[r]);
  if (e && e.defaultProps) for (r in n = e.defaultProps, n) i[r] === void 0 && (i[r] = n[r]);
  return { $$typeof: wm, type: e, key: l, ref: o, props: i, _owner: Sm.current };
}
Zl.Fragment = xm;
Zl.jsx = xp;
Zl.jsxs = xp;
cp.exports = Zl;
var ee = cp.exports, Ep = { exports: {} }, nn = {}, Sp = { exports: {} }, _p = {};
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
  function n(C, L) {
    var k = C.length;
    C.push(L);
    e: for (; 0 < k; ) {
      var H = k - 1 >>> 1, K = C[H];
      if (0 < i(K, L)) C[H] = L, C[k] = K, k = H;
      else break e;
    }
  }
  function t(C) {
    return C.length === 0 ? null : C[0];
  }
  function r(C) {
    if (C.length === 0) return null;
    var L = C[0], k = C.pop();
    if (k !== L) {
      C[0] = k;
      e: for (var H = 0, K = C.length, w = K >>> 1; H < w; ) {
        var J = 2 * (H + 1) - 1, ke = C[J], re = J + 1, Qe = C[re];
        if (0 > i(ke, k)) re < K && 0 > i(Qe, ke) ? (C[H] = Qe, C[re] = k, H = re) : (C[H] = ke, C[J] = k, H = J);
        else if (re < K && 0 > i(Qe, k)) C[H] = Qe, C[re] = k, H = re;
        else break e;
      }
    }
    return L;
  }
  function i(C, L) {
    var k = C.sortIndex - L.sortIndex;
    return k !== 0 ? k : C.id - L.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var l = performance;
    e.unstable_now = function() {
      return l.now();
    };
  } else {
    var o = Date, a = o.now();
    e.unstable_now = function() {
      return o.now() - a;
    };
  }
  var s = [], u = [], c = 1, f = null, d = 3, p = !1, g = !1, v = !1, b = typeof setTimeout == "function" ? setTimeout : null, h = typeof clearTimeout == "function" ? clearTimeout : null, m = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function y(C) {
    for (var L = t(u); L !== null; ) {
      if (L.callback === null) r(u);
      else if (L.startTime <= C) r(u), L.sortIndex = L.expirationTime, n(s, L);
      else break;
      L = t(u);
    }
  }
  function S(C) {
    if (v = !1, y(C), !g) if (t(s) !== null) g = !0, A(T);
    else {
      var L = t(u);
      L !== null && D(S, L.startTime - C);
    }
  }
  function T(C, L) {
    g = !1, v && (v = !1, h(R), R = -1), p = !0;
    var k = d;
    try {
      for (y(L), f = t(s); f !== null && (!(f.expirationTime > L) || C && !P()); ) {
        var H = f.callback;
        if (typeof H == "function") {
          f.callback = null, d = f.priorityLevel;
          var K = H(f.expirationTime <= L);
          L = e.unstable_now(), typeof K == "function" ? f.callback = K : f === t(s) && r(s), y(L);
        } else r(s);
        f = t(s);
      }
      if (f !== null) var w = !0;
      else {
        var J = t(u);
        J !== null && D(S, J.startTime - L), w = !1;
      }
      return w;
    } finally {
      f = null, d = k, p = !1;
    }
  }
  var x = !1, I = null, R = -1, j = 5, _ = -1;
  function P() {
    return !(e.unstable_now() - _ < j);
  }
  function U() {
    if (I !== null) {
      var C = e.unstable_now();
      _ = C;
      var L = !0;
      try {
        L = I(!0, C);
      } finally {
        L ? q() : (x = !1, I = null);
      }
    } else x = !1;
  }
  var q;
  if (typeof m == "function") q = function() {
    m(U);
  };
  else if (typeof MessageChannel < "u") {
    var Z = new MessageChannel(), Q = Z.port2;
    Z.port1.onmessage = U, q = function() {
      Q.postMessage(null);
    };
  } else q = function() {
    b(U, 0);
  };
  function A(C) {
    I = C, x || (x = !0, q());
  }
  function D(C, L) {
    R = b(function() {
      C(e.unstable_now());
    }, L);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(C) {
    C.callback = null;
  }, e.unstable_continueExecution = function() {
    g || p || (g = !0, A(T));
  }, e.unstable_forceFrameRate = function(C) {
    0 > C || 125 < C ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : j = 0 < C ? Math.floor(1e3 / C) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return d;
  }, e.unstable_getFirstCallbackNode = function() {
    return t(s);
  }, e.unstable_next = function(C) {
    switch (d) {
      case 1:
      case 2:
      case 3:
        var L = 3;
        break;
      default:
        L = d;
    }
    var k = d;
    d = L;
    try {
      return C();
    } finally {
      d = k;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(C, L) {
    switch (C) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        C = 3;
    }
    var k = d;
    d = C;
    try {
      return L();
    } finally {
      d = k;
    }
  }, e.unstable_scheduleCallback = function(C, L, k) {
    var H = e.unstable_now();
    switch (typeof k == "object" && k !== null ? (k = k.delay, k = typeof k == "number" && 0 < k ? H + k : H) : k = H, C) {
      case 1:
        var K = -1;
        break;
      case 2:
        K = 250;
        break;
      case 5:
        K = 1073741823;
        break;
      case 4:
        K = 1e4;
        break;
      default:
        K = 5e3;
    }
    return K = k + K, C = { id: c++, callback: L, priorityLevel: C, startTime: k, expirationTime: K, sortIndex: -1 }, k > H ? (C.sortIndex = k, n(u, C), t(s) === null && C === t(u) && (v ? (h(R), R = -1) : v = !0, D(S, k - H))) : (C.sortIndex = K, n(s, C), g || p || (g = !0, A(T))), C;
  }, e.unstable_shouldYield = P, e.unstable_wrapCallback = function(C) {
    var L = d;
    return function() {
      var k = d;
      d = L;
      try {
        return C.apply(this, arguments);
      } finally {
        d = k;
      }
    };
  };
})(_p);
Sp.exports = _p;
var bm = Sp.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Cm = Ns, en = bm;
function O(e) {
  for (var n = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, t = 1; t < arguments.length; t++) n += "&args[]=" + encodeURIComponent(arguments[t]);
  return "Minified React error #" + e + "; visit " + n + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var bp = /* @__PURE__ */ new Set(), ti = {};
function Ot(e, n) {
  ur(e, n), ur(e + "Capture", n);
}
function ur(e, n) {
  for (ti[e] = n, e = 0; e < n.length; e++) bp.add(n[e]);
}
var zn = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), ha = Object.prototype.hasOwnProperty, Tm = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, Gu = {}, Qu = {};
function Nm(e) {
  return ha.call(Qu, e) ? !0 : ha.call(Gu, e) ? !1 : Tm.test(e) ? Qu[e] = !0 : (Gu[e] = !0, !1);
}
function Am(e, n, t, r) {
  if (t !== null && t.type === 0) return !1;
  switch (typeof n) {
    case "function":
    case "symbol":
      return !0;
    case "boolean":
      return r ? !1 : t !== null ? !t.acceptsBooleans : (e = e.toLowerCase().slice(0, 5), e !== "data-" && e !== "aria-");
    default:
      return !1;
  }
}
function Im(e, n, t, r) {
  if (n === null || typeof n > "u" || Am(e, n, t, r)) return !0;
  if (r) return !1;
  if (t !== null) switch (t.type) {
    case 3:
      return !n;
    case 4:
      return n === !1;
    case 5:
      return isNaN(n);
    case 6:
      return isNaN(n) || 1 > n;
  }
  return !1;
}
function Ue(e, n, t, r, i, l, o) {
  this.acceptsBooleans = n === 2 || n === 3 || n === 4, this.attributeName = r, this.attributeNamespace = i, this.mustUseProperty = t, this.propertyName = e, this.type = n, this.sanitizeURL = l, this.removeEmptyString = o;
}
var Re = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  Re[e] = new Ue(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var n = e[0];
  Re[n] = new Ue(n, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  Re[e] = new Ue(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  Re[e] = new Ue(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  Re[e] = new Ue(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  Re[e] = new Ue(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  Re[e] = new Ue(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  Re[e] = new Ue(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  Re[e] = new Ue(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var As = /[\-:]([a-z])/g;
function Is(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var n = e.replace(
    As,
    Is
  );
  Re[n] = new Ue(n, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var n = e.replace(As, Is);
  Re[n] = new Ue(n, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var n = e.replace(As, Is);
  Re[n] = new Ue(n, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Re[e] = new Ue(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Re.xlinkHref = new Ue("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Re[e] = new Ue(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function Rs(e, n, t, r) {
  var i = Re.hasOwnProperty(n) ? Re[n] : null;
  (i !== null ? i.type !== 0 : r || !(2 < n.length) || n[0] !== "o" && n[0] !== "O" || n[1] !== "n" && n[1] !== "N") && (Im(n, t, i, r) && (t = null), r || i === null ? Nm(n) && (t === null ? e.removeAttribute(n) : e.setAttribute(n, "" + t)) : i.mustUseProperty ? e[i.propertyName] = t === null ? i.type === 3 ? !1 : "" : t : (n = i.attributeName, r = i.attributeNamespace, t === null ? e.removeAttribute(n) : (i = i.type, t = i === 3 || i === 4 && t === !0 ? "" : "" + t, r ? e.setAttributeNS(r, n, t) : e.setAttribute(n, t))));
}
var $n = Cm.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, Di = Symbol.for("react.element"), Vt = Symbol.for("react.portal"), Wt = Symbol.for("react.fragment"), Os = Symbol.for("react.strict_mode"), ga = Symbol.for("react.profiler"), Cp = Symbol.for("react.provider"), Tp = Symbol.for("react.context"), Ls = Symbol.for("react.forward_ref"), ma = Symbol.for("react.suspense"), ya = Symbol.for("react.suspense_list"), Ms = Symbol.for("react.memo"), Gn = Symbol.for("react.lazy"), Np = Symbol.for("react.offscreen"), qu = Symbol.iterator;
function Nr(e) {
  return e === null || typeof e != "object" ? null : (e = qu && e[qu] || e["@@iterator"], typeof e == "function" ? e : null);
}
var me = Object.assign, To;
function Br(e) {
  if (To === void 0) try {
    throw Error();
  } catch (t) {
    var n = t.stack.trim().match(/\n( *(at )?)/);
    To = n && n[1] || "";
  }
  return `
` + To + e;
}
var No = !1;
function Ao(e, n) {
  if (!e || No) return "";
  No = !0;
  var t = Error.prepareStackTrace;
  Error.prepareStackTrace = void 0;
  try {
    if (n) if (n = function() {
      throw Error();
    }, Object.defineProperty(n.prototype, "props", { set: function() {
      throw Error();
    } }), typeof Reflect == "object" && Reflect.construct) {
      try {
        Reflect.construct(n, []);
      } catch (u) {
        var r = u;
      }
      Reflect.construct(e, [], n);
    } else {
      try {
        n.call();
      } catch (u) {
        r = u;
      }
      e.call(n.prototype);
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
      for (var i = u.stack.split(`
`), l = r.stack.split(`
`), o = i.length - 1, a = l.length - 1; 1 <= o && 0 <= a && i[o] !== l[a]; ) a--;
      for (; 1 <= o && 0 <= a; o--, a--) if (i[o] !== l[a]) {
        if (o !== 1 || a !== 1)
          do
            if (o--, a--, 0 > a || i[o] !== l[a]) {
              var s = `
` + i[o].replace(" at new ", " at ");
              return e.displayName && s.includes("<anonymous>") && (s = s.replace("<anonymous>", e.displayName)), s;
            }
          while (1 <= o && 0 <= a);
        break;
      }
    }
  } finally {
    No = !1, Error.prepareStackTrace = t;
  }
  return (e = e ? e.displayName || e.name : "") ? Br(e) : "";
}
function Rm(e) {
  switch (e.tag) {
    case 5:
      return Br(e.type);
    case 16:
      return Br("Lazy");
    case 13:
      return Br("Suspense");
    case 19:
      return Br("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = Ao(e.type, !1), e;
    case 11:
      return e = Ao(e.type.render, !1), e;
    case 1:
      return e = Ao(e.type, !0), e;
    default:
      return "";
  }
}
function ka(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case Wt:
      return "Fragment";
    case Vt:
      return "Portal";
    case ga:
      return "Profiler";
    case Os:
      return "StrictMode";
    case ma:
      return "Suspense";
    case ya:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case Tp:
      return (e.displayName || "Context") + ".Consumer";
    case Cp:
      return (e._context.displayName || "Context") + ".Provider";
    case Ls:
      var n = e.render;
      return e = e.displayName, e || (e = n.displayName || n.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case Ms:
      return n = e.displayName || null, n !== null ? n : ka(e.type) || "Memo";
    case Gn:
      n = e._payload, e = e._init;
      try {
        return ka(e(n));
      } catch {
      }
  }
  return null;
}
function Om(e) {
  var n = e.type;
  switch (e.tag) {
    case 24:
      return "Cache";
    case 9:
      return (n.displayName || "Context") + ".Consumer";
    case 10:
      return (n._context.displayName || "Context") + ".Provider";
    case 18:
      return "DehydratedFragment";
    case 11:
      return e = n.render, e = e.displayName || e.name || "", n.displayName || (e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef");
    case 7:
      return "Fragment";
    case 5:
      return n;
    case 4:
      return "Portal";
    case 3:
      return "Root";
    case 6:
      return "Text";
    case 16:
      return ka(n);
    case 8:
      return n === Os ? "StrictMode" : "Mode";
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
      if (typeof n == "function") return n.displayName || n.name || null;
      if (typeof n == "string") return n;
  }
  return null;
}
function st(e) {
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
function Ap(e) {
  var n = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (n === "checkbox" || n === "radio");
}
function Lm(e) {
  var n = Ap(e) ? "checked" : "value", t = Object.getOwnPropertyDescriptor(e.constructor.prototype, n), r = "" + e[n];
  if (!e.hasOwnProperty(n) && typeof t < "u" && typeof t.get == "function" && typeof t.set == "function") {
    var i = t.get, l = t.set;
    return Object.defineProperty(e, n, { configurable: !0, get: function() {
      return i.call(this);
    }, set: function(o) {
      r = "" + o, l.call(this, o);
    } }), Object.defineProperty(e, n, { enumerable: t.enumerable }), { getValue: function() {
      return r;
    }, setValue: function(o) {
      r = "" + o;
    }, stopTracking: function() {
      e._valueTracker = null, delete e[n];
    } };
  }
}
function zi(e) {
  e._valueTracker || (e._valueTracker = Lm(e));
}
function Ip(e) {
  if (!e) return !1;
  var n = e._valueTracker;
  if (!n) return !0;
  var t = n.getValue(), r = "";
  return e && (r = Ap(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== t ? (n.setValue(e), !0) : !1;
}
function wl(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function va(e, n) {
  var t = n.checked;
  return me({}, n, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: t ?? e._wrapperState.initialChecked });
}
function Yu(e, n) {
  var t = n.defaultValue == null ? "" : n.defaultValue, r = n.checked != null ? n.checked : n.defaultChecked;
  t = st(n.value != null ? n.value : t), e._wrapperState = { initialChecked: r, initialValue: t, controlled: n.type === "checkbox" || n.type === "radio" ? n.checked != null : n.value != null };
}
function Rp(e, n) {
  n = n.checked, n != null && Rs(e, "checked", n, !1);
}
function wa(e, n) {
  Rp(e, n);
  var t = st(n.value), r = n.type;
  if (t != null) r === "number" ? (t === 0 && e.value === "" || e.value != t) && (e.value = "" + t) : e.value !== "" + t && (e.value = "" + t);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  n.hasOwnProperty("value") ? xa(e, n.type, t) : n.hasOwnProperty("defaultValue") && xa(e, n.type, st(n.defaultValue)), n.checked == null && n.defaultChecked != null && (e.defaultChecked = !!n.defaultChecked);
}
function Xu(e, n, t) {
  if (n.hasOwnProperty("value") || n.hasOwnProperty("defaultValue")) {
    var r = n.type;
    if (!(r !== "submit" && r !== "reset" || n.value !== void 0 && n.value !== null)) return;
    n = "" + e._wrapperState.initialValue, t || n === e.value || (e.value = n), e.defaultValue = n;
  }
  t = e.name, t !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, t !== "" && (e.name = t);
}
function xa(e, n, t) {
  (n !== "number" || wl(e.ownerDocument) !== e) && (t == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + t && (e.defaultValue = "" + t));
}
var Ur = Array.isArray;
function tr(e, n, t, r) {
  if (e = e.options, n) {
    n = {};
    for (var i = 0; i < t.length; i++) n["$" + t[i]] = !0;
    for (t = 0; t < e.length; t++) i = n.hasOwnProperty("$" + e[t].value), e[t].selected !== i && (e[t].selected = i), i && r && (e[t].defaultSelected = !0);
  } else {
    for (t = "" + st(t), n = null, i = 0; i < e.length; i++) {
      if (e[i].value === t) {
        e[i].selected = !0, r && (e[i].defaultSelected = !0);
        return;
      }
      n !== null || e[i].disabled || (n = e[i]);
    }
    n !== null && (n.selected = !0);
  }
}
function Ea(e, n) {
  if (n.dangerouslySetInnerHTML != null) throw Error(O(91));
  return me({}, n, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function Zu(e, n) {
  var t = n.value;
  if (t == null) {
    if (t = n.children, n = n.defaultValue, t != null) {
      if (n != null) throw Error(O(92));
      if (Ur(t)) {
        if (1 < t.length) throw Error(O(93));
        t = t[0];
      }
      n = t;
    }
    n == null && (n = ""), t = n;
  }
  e._wrapperState = { initialValue: st(t) };
}
function Op(e, n) {
  var t = st(n.value), r = st(n.defaultValue);
  t != null && (t = "" + t, t !== e.value && (e.value = t), n.defaultValue == null && e.defaultValue !== t && (e.defaultValue = t)), r != null && (e.defaultValue = "" + r);
}
function Ju(e) {
  var n = e.textContent;
  n === e._wrapperState.initialValue && n !== "" && n !== null && (e.value = n);
}
function Lp(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function Sa(e, n) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? Lp(n) : e === "http://www.w3.org/2000/svg" && n === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var Fi, Mp = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(n, t, r, i) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(n, t, r, i);
    });
  } : e;
}(function(e, n) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = n;
  else {
    for (Fi = Fi || document.createElement("div"), Fi.innerHTML = "<svg>" + n.valueOf().toString() + "</svg>", n = Fi.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; n.firstChild; ) e.appendChild(n.firstChild);
  }
});
function ri(e, n) {
  if (n) {
    var t = e.firstChild;
    if (t && t === e.lastChild && t.nodeType === 3) {
      t.nodeValue = n;
      return;
    }
  }
  e.textContent = n;
}
var Hr = {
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
}, Mm = ["Webkit", "ms", "Moz", "O"];
Object.keys(Hr).forEach(function(e) {
  Mm.forEach(function(n) {
    n = n + e.charAt(0).toUpperCase() + e.substring(1), Hr[n] = Hr[e];
  });
});
function Pp(e, n, t) {
  return n == null || typeof n == "boolean" || n === "" ? "" : t || typeof n != "number" || n === 0 || Hr.hasOwnProperty(e) && Hr[e] ? ("" + n).trim() : n + "px";
}
function Dp(e, n) {
  e = e.style;
  for (var t in n) if (n.hasOwnProperty(t)) {
    var r = t.indexOf("--") === 0, i = Pp(t, n[t], r);
    t === "float" && (t = "cssFloat"), r ? e.setProperty(t, i) : e[t] = i;
  }
}
var Pm = me({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function _a(e, n) {
  if (n) {
    if (Pm[e] && (n.children != null || n.dangerouslySetInnerHTML != null)) throw Error(O(137, e));
    if (n.dangerouslySetInnerHTML != null) {
      if (n.children != null) throw Error(O(60));
      if (typeof n.dangerouslySetInnerHTML != "object" || !("__html" in n.dangerouslySetInnerHTML)) throw Error(O(61));
    }
    if (n.style != null && typeof n.style != "object") throw Error(O(62));
  }
}
function ba(e, n) {
  if (e.indexOf("-") === -1) return typeof n.is == "string";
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
var Ca = null;
function Ps(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Ta = null, rr = null, ir = null;
function ec(e) {
  if (e = bi(e)) {
    if (typeof Ta != "function") throw Error(O(280));
    var n = e.stateNode;
    n && (n = ro(n), Ta(e.stateNode, e.type, n));
  }
}
function zp(e) {
  rr ? ir ? ir.push(e) : ir = [e] : rr = e;
}
function Fp() {
  if (rr) {
    var e = rr, n = ir;
    if (ir = rr = null, ec(e), n) for (e = 0; e < n.length; e++) ec(n[e]);
  }
}
function Bp(e, n) {
  return e(n);
}
function Up() {
}
var Io = !1;
function $p(e, n, t) {
  if (Io) return e(n, t);
  Io = !0;
  try {
    return Bp(e, n, t);
  } finally {
    Io = !1, (rr !== null || ir !== null) && (Up(), Fp());
  }
}
function ii(e, n) {
  var t = e.stateNode;
  if (t === null) return null;
  var r = ro(t);
  if (r === null) return null;
  t = r[n];
  e: switch (n) {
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
  if (t && typeof t != "function") throw Error(O(231, n, typeof t));
  return t;
}
var Na = !1;
if (zn) try {
  var Ar = {};
  Object.defineProperty(Ar, "passive", { get: function() {
    Na = !0;
  } }), window.addEventListener("test", Ar, Ar), window.removeEventListener("test", Ar, Ar);
} catch {
  Na = !1;
}
function Dm(e, n, t, r, i, l, o, a, s) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    n.apply(t, u);
  } catch (c) {
    this.onError(c);
  }
}
var Vr = !1, xl = null, El = !1, Aa = null, zm = { onError: function(e) {
  Vr = !0, xl = e;
} };
function Fm(e, n, t, r, i, l, o, a, s) {
  Vr = !1, xl = null, Dm.apply(zm, arguments);
}
function Bm(e, n, t, r, i, l, o, a, s) {
  if (Fm.apply(this, arguments), Vr) {
    if (Vr) {
      var u = xl;
      Vr = !1, xl = null;
    } else throw Error(O(198));
    El || (El = !0, Aa = u);
  }
}
function Lt(e) {
  var n = e, t = e;
  if (e.alternate) for (; n.return; ) n = n.return;
  else {
    e = n;
    do
      n = e, n.flags & 4098 && (t = n.return), e = n.return;
    while (e);
  }
  return n.tag === 3 ? t : null;
}
function jp(e) {
  if (e.tag === 13) {
    var n = e.memoizedState;
    if (n === null && (e = e.alternate, e !== null && (n = e.memoizedState)), n !== null) return n.dehydrated;
  }
  return null;
}
function nc(e) {
  if (Lt(e) !== e) throw Error(O(188));
}
function Um(e) {
  var n = e.alternate;
  if (!n) {
    if (n = Lt(e), n === null) throw Error(O(188));
    return n !== e ? null : e;
  }
  for (var t = e, r = n; ; ) {
    var i = t.return;
    if (i === null) break;
    var l = i.alternate;
    if (l === null) {
      if (r = i.return, r !== null) {
        t = r;
        continue;
      }
      break;
    }
    if (i.child === l.child) {
      for (l = i.child; l; ) {
        if (l === t) return nc(i), e;
        if (l === r) return nc(i), n;
        l = l.sibling;
      }
      throw Error(O(188));
    }
    if (t.return !== r.return) t = i, r = l;
    else {
      for (var o = !1, a = i.child; a; ) {
        if (a === t) {
          o = !0, t = i, r = l;
          break;
        }
        if (a === r) {
          o = !0, r = i, t = l;
          break;
        }
        a = a.sibling;
      }
      if (!o) {
        for (a = l.child; a; ) {
          if (a === t) {
            o = !0, t = l, r = i;
            break;
          }
          if (a === r) {
            o = !0, r = l, t = i;
            break;
          }
          a = a.sibling;
        }
        if (!o) throw Error(O(189));
      }
    }
    if (t.alternate !== r) throw Error(O(190));
  }
  if (t.tag !== 3) throw Error(O(188));
  return t.stateNode.current === t ? e : n;
}
function Hp(e) {
  return e = Um(e), e !== null ? Vp(e) : null;
}
function Vp(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var n = Vp(e);
    if (n !== null) return n;
    e = e.sibling;
  }
  return null;
}
var Wp = en.unstable_scheduleCallback, tc = en.unstable_cancelCallback, $m = en.unstable_shouldYield, jm = en.unstable_requestPaint, ve = en.unstable_now, Hm = en.unstable_getCurrentPriorityLevel, Ds = en.unstable_ImmediatePriority, Kp = en.unstable_UserBlockingPriority, Sl = en.unstable_NormalPriority, Vm = en.unstable_LowPriority, Gp = en.unstable_IdlePriority, Jl = null, Tn = null;
function Wm(e) {
  if (Tn && typeof Tn.onCommitFiberRoot == "function") try {
    Tn.onCommitFiberRoot(Jl, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var yn = Math.clz32 ? Math.clz32 : Qm, Km = Math.log, Gm = Math.LN2;
function Qm(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (Km(e) / Gm | 0) | 0;
}
var Bi = 64, Ui = 4194304;
function $r(e) {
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
function _l(e, n) {
  var t = e.pendingLanes;
  if (t === 0) return 0;
  var r = 0, i = e.suspendedLanes, l = e.pingedLanes, o = t & 268435455;
  if (o !== 0) {
    var a = o & ~i;
    a !== 0 ? r = $r(a) : (l &= o, l !== 0 && (r = $r(l)));
  } else o = t & ~i, o !== 0 ? r = $r(o) : l !== 0 && (r = $r(l));
  if (r === 0) return 0;
  if (n !== 0 && n !== r && !(n & i) && (i = r & -r, l = n & -n, i >= l || i === 16 && (l & 4194240) !== 0)) return n;
  if (r & 4 && (r |= t & 16), n = e.entangledLanes, n !== 0) for (e = e.entanglements, n &= r; 0 < n; ) t = 31 - yn(n), i = 1 << t, r |= e[t], n &= ~i;
  return r;
}
function qm(e, n) {
  switch (e) {
    case 1:
    case 2:
    case 4:
      return n + 250;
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
      return n + 5e3;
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
function Ym(e, n) {
  for (var t = e.suspendedLanes, r = e.pingedLanes, i = e.expirationTimes, l = e.pendingLanes; 0 < l; ) {
    var o = 31 - yn(l), a = 1 << o, s = i[o];
    s === -1 ? (!(a & t) || a & r) && (i[o] = qm(a, n)) : s <= n && (e.expiredLanes |= a), l &= ~a;
  }
}
function Ia(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Qp() {
  var e = Bi;
  return Bi <<= 1, !(Bi & 4194240) && (Bi = 64), e;
}
function Ro(e) {
  for (var n = [], t = 0; 31 > t; t++) n.push(e);
  return n;
}
function Si(e, n, t) {
  e.pendingLanes |= n, n !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, n = 31 - yn(n), e[n] = t;
}
function Xm(e, n) {
  var t = e.pendingLanes & ~n;
  e.pendingLanes = n, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= n, e.mutableReadLanes &= n, e.entangledLanes &= n, n = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < t; ) {
    var i = 31 - yn(t), l = 1 << i;
    n[i] = 0, r[i] = -1, e[i] = -1, t &= ~l;
  }
}
function zs(e, n) {
  var t = e.entangledLanes |= n;
  for (e = e.entanglements; t; ) {
    var r = 31 - yn(t), i = 1 << r;
    i & n | e[r] & n && (e[r] |= n), t &= ~i;
  }
}
var le = 0;
function qp(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Yp, Fs, Xp, Zp, Jp, Ra = !1, $i = [], et = null, nt = null, tt = null, li = /* @__PURE__ */ new Map(), oi = /* @__PURE__ */ new Map(), qn = [], Zm = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function rc(e, n) {
  switch (e) {
    case "focusin":
    case "focusout":
      et = null;
      break;
    case "dragenter":
    case "dragleave":
      nt = null;
      break;
    case "mouseover":
    case "mouseout":
      tt = null;
      break;
    case "pointerover":
    case "pointerout":
      li.delete(n.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      oi.delete(n.pointerId);
  }
}
function Ir(e, n, t, r, i, l) {
  return e === null || e.nativeEvent !== l ? (e = { blockedOn: n, domEventName: t, eventSystemFlags: r, nativeEvent: l, targetContainers: [i] }, n !== null && (n = bi(n), n !== null && Fs(n)), e) : (e.eventSystemFlags |= r, n = e.targetContainers, i !== null && n.indexOf(i) === -1 && n.push(i), e);
}
function Jm(e, n, t, r, i) {
  switch (n) {
    case "focusin":
      return et = Ir(et, e, n, t, r, i), !0;
    case "dragenter":
      return nt = Ir(nt, e, n, t, r, i), !0;
    case "mouseover":
      return tt = Ir(tt, e, n, t, r, i), !0;
    case "pointerover":
      var l = i.pointerId;
      return li.set(l, Ir(li.get(l) || null, e, n, t, r, i)), !0;
    case "gotpointercapture":
      return l = i.pointerId, oi.set(l, Ir(oi.get(l) || null, e, n, t, r, i)), !0;
  }
  return !1;
}
function ed(e) {
  var n = vt(e.target);
  if (n !== null) {
    var t = Lt(n);
    if (t !== null) {
      if (n = t.tag, n === 13) {
        if (n = jp(t), n !== null) {
          e.blockedOn = n, Jp(e.priority, function() {
            Xp(t);
          });
          return;
        }
      } else if (n === 3 && t.stateNode.current.memoizedState.isDehydrated) {
        e.blockedOn = t.tag === 3 ? t.stateNode.containerInfo : null;
        return;
      }
    }
  }
  e.blockedOn = null;
}
function sl(e) {
  if (e.blockedOn !== null) return !1;
  for (var n = e.targetContainers; 0 < n.length; ) {
    var t = Oa(e.domEventName, e.eventSystemFlags, n[0], e.nativeEvent);
    if (t === null) {
      t = e.nativeEvent;
      var r = new t.constructor(t.type, t);
      Ca = r, t.target.dispatchEvent(r), Ca = null;
    } else return n = bi(t), n !== null && Fs(n), e.blockedOn = t, !1;
    n.shift();
  }
  return !0;
}
function ic(e, n, t) {
  sl(e) && t.delete(n);
}
function ey() {
  Ra = !1, et !== null && sl(et) && (et = null), nt !== null && sl(nt) && (nt = null), tt !== null && sl(tt) && (tt = null), li.forEach(ic), oi.forEach(ic);
}
function Rr(e, n) {
  e.blockedOn === n && (e.blockedOn = null, Ra || (Ra = !0, en.unstable_scheduleCallback(en.unstable_NormalPriority, ey)));
}
function ai(e) {
  function n(i) {
    return Rr(i, e);
  }
  if (0 < $i.length) {
    Rr($i[0], e);
    for (var t = 1; t < $i.length; t++) {
      var r = $i[t];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (et !== null && Rr(et, e), nt !== null && Rr(nt, e), tt !== null && Rr(tt, e), li.forEach(n), oi.forEach(n), t = 0; t < qn.length; t++) r = qn[t], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < qn.length && (t = qn[0], t.blockedOn === null); ) ed(t), t.blockedOn === null && qn.shift();
}
var lr = $n.ReactCurrentBatchConfig, bl = !0;
function ny(e, n, t, r) {
  var i = le, l = lr.transition;
  lr.transition = null;
  try {
    le = 1, Bs(e, n, t, r);
  } finally {
    le = i, lr.transition = l;
  }
}
function ty(e, n, t, r) {
  var i = le, l = lr.transition;
  lr.transition = null;
  try {
    le = 4, Bs(e, n, t, r);
  } finally {
    le = i, lr.transition = l;
  }
}
function Bs(e, n, t, r) {
  if (bl) {
    var i = Oa(e, n, t, r);
    if (i === null) $o(e, n, r, Cl, t), rc(e, r);
    else if (Jm(i, e, n, t, r)) r.stopPropagation();
    else if (rc(e, r), n & 4 && -1 < Zm.indexOf(e)) {
      for (; i !== null; ) {
        var l = bi(i);
        if (l !== null && Yp(l), l = Oa(e, n, t, r), l === null && $o(e, n, r, Cl, t), l === i) break;
        i = l;
      }
      i !== null && r.stopPropagation();
    } else $o(e, n, r, null, t);
  }
}
var Cl = null;
function Oa(e, n, t, r) {
  if (Cl = null, e = Ps(r), e = vt(e), e !== null) if (n = Lt(e), n === null) e = null;
  else if (t = n.tag, t === 13) {
    if (e = jp(n), e !== null) return e;
    e = null;
  } else if (t === 3) {
    if (n.stateNode.current.memoizedState.isDehydrated) return n.tag === 3 ? n.stateNode.containerInfo : null;
    e = null;
  } else n !== e && (e = null);
  return Cl = e, null;
}
function nd(e) {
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
      switch (Hm()) {
        case Ds:
          return 1;
        case Kp:
          return 4;
        case Sl:
        case Vm:
          return 16;
        case Gp:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var Xn = null, Us = null, ul = null;
function td() {
  if (ul) return ul;
  var e, n = Us, t = n.length, r, i = "value" in Xn ? Xn.value : Xn.textContent, l = i.length;
  for (e = 0; e < t && n[e] === i[e]; e++) ;
  var o = t - e;
  for (r = 1; r <= o && n[t - r] === i[l - r]; r++) ;
  return ul = i.slice(e, 1 < r ? 1 - r : void 0);
}
function cl(e) {
  var n = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && n === 13 && (e = 13)) : e = n, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function ji() {
  return !0;
}
function lc() {
  return !1;
}
function tn(e) {
  function n(t, r, i, l, o) {
    this._reactName = t, this._targetInst = i, this.type = r, this.nativeEvent = l, this.target = o, this.currentTarget = null;
    for (var a in e) e.hasOwnProperty(a) && (t = e[a], this[a] = t ? t(l) : l[a]);
    return this.isDefaultPrevented = (l.defaultPrevented != null ? l.defaultPrevented : l.returnValue === !1) ? ji : lc, this.isPropagationStopped = lc, this;
  }
  return me(n.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var t = this.nativeEvent;
    t && (t.preventDefault ? t.preventDefault() : typeof t.returnValue != "unknown" && (t.returnValue = !1), this.isDefaultPrevented = ji);
  }, stopPropagation: function() {
    var t = this.nativeEvent;
    t && (t.stopPropagation ? t.stopPropagation() : typeof t.cancelBubble != "unknown" && (t.cancelBubble = !0), this.isPropagationStopped = ji);
  }, persist: function() {
  }, isPersistent: ji }), n;
}
var kr = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, $s = tn(kr), _i = me({}, kr, { view: 0, detail: 0 }), ry = tn(_i), Oo, Lo, Or, eo = me({}, _i, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: js, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== Or && (Or && e.type === "mousemove" ? (Oo = e.screenX - Or.screenX, Lo = e.screenY - Or.screenY) : Lo = Oo = 0, Or = e), Oo);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : Lo;
} }), oc = tn(eo), iy = me({}, eo, { dataTransfer: 0 }), ly = tn(iy), oy = me({}, _i, { relatedTarget: 0 }), Mo = tn(oy), ay = me({}, kr, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), sy = tn(ay), uy = me({}, kr, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), cy = tn(uy), fy = me({}, kr, { data: 0 }), ac = tn(fy), py = {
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
}, dy = {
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
}, hy = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function gy(e) {
  var n = this.nativeEvent;
  return n.getModifierState ? n.getModifierState(e) : (e = hy[e]) ? !!n[e] : !1;
}
function js() {
  return gy;
}
var my = me({}, _i, { key: function(e) {
  if (e.key) {
    var n = py[e.key] || e.key;
    if (n !== "Unidentified") return n;
  }
  return e.type === "keypress" ? (e = cl(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? dy[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: js, charCode: function(e) {
  return e.type === "keypress" ? cl(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? cl(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), yy = tn(my), ky = me({}, eo, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), sc = tn(ky), vy = me({}, _i, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: js }), wy = tn(vy), xy = me({}, kr, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Ey = tn(xy), Sy = me({}, eo, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), _y = tn(Sy), by = [9, 13, 27, 32], Hs = zn && "CompositionEvent" in window, Wr = null;
zn && "documentMode" in document && (Wr = document.documentMode);
var Cy = zn && "TextEvent" in window && !Wr, rd = zn && (!Hs || Wr && 8 < Wr && 11 >= Wr), uc = " ", cc = !1;
function id(e, n) {
  switch (e) {
    case "keyup":
      return by.indexOf(n.keyCode) !== -1;
    case "keydown":
      return n.keyCode !== 229;
    case "keypress":
    case "mousedown":
    case "focusout":
      return !0;
    default:
      return !1;
  }
}
function ld(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var Kt = !1;
function Ty(e, n) {
  switch (e) {
    case "compositionend":
      return ld(n);
    case "keypress":
      return n.which !== 32 ? null : (cc = !0, uc);
    case "textInput":
      return e = n.data, e === uc && cc ? null : e;
    default:
      return null;
  }
}
function Ny(e, n) {
  if (Kt) return e === "compositionend" || !Hs && id(e, n) ? (e = td(), ul = Us = Xn = null, Kt = !1, e) : null;
  switch (e) {
    case "paste":
      return null;
    case "keypress":
      if (!(n.ctrlKey || n.altKey || n.metaKey) || n.ctrlKey && n.altKey) {
        if (n.char && 1 < n.char.length) return n.char;
        if (n.which) return String.fromCharCode(n.which);
      }
      return null;
    case "compositionend":
      return rd && n.locale !== "ko" ? null : n.data;
    default:
      return null;
  }
}
var Ay = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function fc(e) {
  var n = e && e.nodeName && e.nodeName.toLowerCase();
  return n === "input" ? !!Ay[e.type] : n === "textarea";
}
function od(e, n, t, r) {
  zp(r), n = Tl(n, "onChange"), 0 < n.length && (t = new $s("onChange", "change", null, t, r), e.push({ event: t, listeners: n }));
}
var Kr = null, si = null;
function Iy(e) {
  yd(e, 0);
}
function no(e) {
  var n = qt(e);
  if (Ip(n)) return e;
}
function Ry(e, n) {
  if (e === "change") return n;
}
var ad = !1;
if (zn) {
  var Po;
  if (zn) {
    var Do = "oninput" in document;
    if (!Do) {
      var pc = document.createElement("div");
      pc.setAttribute("oninput", "return;"), Do = typeof pc.oninput == "function";
    }
    Po = Do;
  } else Po = !1;
  ad = Po && (!document.documentMode || 9 < document.documentMode);
}
function dc() {
  Kr && (Kr.detachEvent("onpropertychange", sd), si = Kr = null);
}
function sd(e) {
  if (e.propertyName === "value" && no(si)) {
    var n = [];
    od(n, si, e, Ps(e)), $p(Iy, n);
  }
}
function Oy(e, n, t) {
  e === "focusin" ? (dc(), Kr = n, si = t, Kr.attachEvent("onpropertychange", sd)) : e === "focusout" && dc();
}
function Ly(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return no(si);
}
function My(e, n) {
  if (e === "click") return no(n);
}
function Py(e, n) {
  if (e === "input" || e === "change") return no(n);
}
function Dy(e, n) {
  return e === n && (e !== 0 || 1 / e === 1 / n) || e !== e && n !== n;
}
var xn = typeof Object.is == "function" ? Object.is : Dy;
function ui(e, n) {
  if (xn(e, n)) return !0;
  if (typeof e != "object" || e === null || typeof n != "object" || n === null) return !1;
  var t = Object.keys(e), r = Object.keys(n);
  if (t.length !== r.length) return !1;
  for (r = 0; r < t.length; r++) {
    var i = t[r];
    if (!ha.call(n, i) || !xn(e[i], n[i])) return !1;
  }
  return !0;
}
function hc(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function gc(e, n) {
  var t = hc(e);
  e = 0;
  for (var r; t; ) {
    if (t.nodeType === 3) {
      if (r = e + t.textContent.length, e <= n && r >= n) return { node: t, offset: n - e };
      e = r;
    }
    e: {
      for (; t; ) {
        if (t.nextSibling) {
          t = t.nextSibling;
          break e;
        }
        t = t.parentNode;
      }
      t = void 0;
    }
    t = hc(t);
  }
}
function ud(e, n) {
  return e && n ? e === n ? !0 : e && e.nodeType === 3 ? !1 : n && n.nodeType === 3 ? ud(e, n.parentNode) : "contains" in e ? e.contains(n) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(n) & 16) : !1 : !1;
}
function cd() {
  for (var e = window, n = wl(); n instanceof e.HTMLIFrameElement; ) {
    try {
      var t = typeof n.contentWindow.location.href == "string";
    } catch {
      t = !1;
    }
    if (t) e = n.contentWindow;
    else break;
    n = wl(e.document);
  }
  return n;
}
function Vs(e) {
  var n = e && e.nodeName && e.nodeName.toLowerCase();
  return n && (n === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || n === "textarea" || e.contentEditable === "true");
}
function zy(e) {
  var n = cd(), t = e.focusedElem, r = e.selectionRange;
  if (n !== t && t && t.ownerDocument && ud(t.ownerDocument.documentElement, t)) {
    if (r !== null && Vs(t)) {
      if (n = r.start, e = r.end, e === void 0 && (e = n), "selectionStart" in t) t.selectionStart = n, t.selectionEnd = Math.min(e, t.value.length);
      else if (e = (n = t.ownerDocument || document) && n.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var i = t.textContent.length, l = Math.min(r.start, i);
        r = r.end === void 0 ? l : Math.min(r.end, i), !e.extend && l > r && (i = r, r = l, l = i), i = gc(t, l);
        var o = gc(
          t,
          r
        );
        i && o && (e.rangeCount !== 1 || e.anchorNode !== i.node || e.anchorOffset !== i.offset || e.focusNode !== o.node || e.focusOffset !== o.offset) && (n = n.createRange(), n.setStart(i.node, i.offset), e.removeAllRanges(), l > r ? (e.addRange(n), e.extend(o.node, o.offset)) : (n.setEnd(o.node, o.offset), e.addRange(n)));
      }
    }
    for (n = [], e = t; e = e.parentNode; ) e.nodeType === 1 && n.push({ element: e, left: e.scrollLeft, top: e.scrollTop });
    for (typeof t.focus == "function" && t.focus(), t = 0; t < n.length; t++) e = n[t], e.element.scrollLeft = e.left, e.element.scrollTop = e.top;
  }
}
var Fy = zn && "documentMode" in document && 11 >= document.documentMode, Gt = null, La = null, Gr = null, Ma = !1;
function mc(e, n, t) {
  var r = t.window === t ? t.document : t.nodeType === 9 ? t : t.ownerDocument;
  Ma || Gt == null || Gt !== wl(r) || (r = Gt, "selectionStart" in r && Vs(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Gr && ui(Gr, r) || (Gr = r, r = Tl(La, "onSelect"), 0 < r.length && (n = new $s("onSelect", "select", null, n, t), e.push({ event: n, listeners: r }), n.target = Gt)));
}
function Hi(e, n) {
  var t = {};
  return t[e.toLowerCase()] = n.toLowerCase(), t["Webkit" + e] = "webkit" + n, t["Moz" + e] = "moz" + n, t;
}
var Qt = { animationend: Hi("Animation", "AnimationEnd"), animationiteration: Hi("Animation", "AnimationIteration"), animationstart: Hi("Animation", "AnimationStart"), transitionend: Hi("Transition", "TransitionEnd") }, zo = {}, fd = {};
zn && (fd = document.createElement("div").style, "AnimationEvent" in window || (delete Qt.animationend.animation, delete Qt.animationiteration.animation, delete Qt.animationstart.animation), "TransitionEvent" in window || delete Qt.transitionend.transition);
function to(e) {
  if (zo[e]) return zo[e];
  if (!Qt[e]) return e;
  var n = Qt[e], t;
  for (t in n) if (n.hasOwnProperty(t) && t in fd) return zo[e] = n[t];
  return e;
}
var pd = to("animationend"), dd = to("animationiteration"), hd = to("animationstart"), gd = to("transitionend"), md = /* @__PURE__ */ new Map(), yc = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function ft(e, n) {
  md.set(e, n), Ot(n, [e]);
}
for (var Fo = 0; Fo < yc.length; Fo++) {
  var Bo = yc[Fo], By = Bo.toLowerCase(), Uy = Bo[0].toUpperCase() + Bo.slice(1);
  ft(By, "on" + Uy);
}
ft(pd, "onAnimationEnd");
ft(dd, "onAnimationIteration");
ft(hd, "onAnimationStart");
ft("dblclick", "onDoubleClick");
ft("focusin", "onFocus");
ft("focusout", "onBlur");
ft(gd, "onTransitionEnd");
ur("onMouseEnter", ["mouseout", "mouseover"]);
ur("onMouseLeave", ["mouseout", "mouseover"]);
ur("onPointerEnter", ["pointerout", "pointerover"]);
ur("onPointerLeave", ["pointerout", "pointerover"]);
Ot("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
Ot("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
Ot("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
Ot("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
Ot("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
Ot("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var jr = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), $y = new Set("cancel close invalid load scroll toggle".split(" ").concat(jr));
function kc(e, n, t) {
  var r = e.type || "unknown-event";
  e.currentTarget = t, Bm(r, n, void 0, e), e.currentTarget = null;
}
function yd(e, n) {
  n = (n & 4) !== 0;
  for (var t = 0; t < e.length; t++) {
    var r = e[t], i = r.event;
    r = r.listeners;
    e: {
      var l = void 0;
      if (n) for (var o = r.length - 1; 0 <= o; o--) {
        var a = r[o], s = a.instance, u = a.currentTarget;
        if (a = a.listener, s !== l && i.isPropagationStopped()) break e;
        kc(i, a, u), l = s;
      }
      else for (o = 0; o < r.length; o++) {
        if (a = r[o], s = a.instance, u = a.currentTarget, a = a.listener, s !== l && i.isPropagationStopped()) break e;
        kc(i, a, u), l = s;
      }
    }
  }
  if (El) throw e = Aa, El = !1, Aa = null, e;
}
function ce(e, n) {
  var t = n[Ba];
  t === void 0 && (t = n[Ba] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  t.has(r) || (kd(n, e, 2, !1), t.add(r));
}
function Uo(e, n, t) {
  var r = 0;
  n && (r |= 4), kd(t, e, r, n);
}
var Vi = "_reactListening" + Math.random().toString(36).slice(2);
function ci(e) {
  if (!e[Vi]) {
    e[Vi] = !0, bp.forEach(function(t) {
      t !== "selectionchange" && ($y.has(t) || Uo(t, !1, e), Uo(t, !0, e));
    });
    var n = e.nodeType === 9 ? e : e.ownerDocument;
    n === null || n[Vi] || (n[Vi] = !0, Uo("selectionchange", !1, n));
  }
}
function kd(e, n, t, r) {
  switch (nd(n)) {
    case 1:
      var i = ny;
      break;
    case 4:
      i = ty;
      break;
    default:
      i = Bs;
  }
  t = i.bind(null, n, t, e), i = void 0, !Na || n !== "touchstart" && n !== "touchmove" && n !== "wheel" || (i = !0), r ? i !== void 0 ? e.addEventListener(n, t, { capture: !0, passive: i }) : e.addEventListener(n, t, !0) : i !== void 0 ? e.addEventListener(n, t, { passive: i }) : e.addEventListener(n, t, !1);
}
function $o(e, n, t, r, i) {
  var l = r;
  if (!(n & 1) && !(n & 2) && r !== null) e: for (; ; ) {
    if (r === null) return;
    var o = r.tag;
    if (o === 3 || o === 4) {
      var a = r.stateNode.containerInfo;
      if (a === i || a.nodeType === 8 && a.parentNode === i) break;
      if (o === 4) for (o = r.return; o !== null; ) {
        var s = o.tag;
        if ((s === 3 || s === 4) && (s = o.stateNode.containerInfo, s === i || s.nodeType === 8 && s.parentNode === i)) return;
        o = o.return;
      }
      for (; a !== null; ) {
        if (o = vt(a), o === null) return;
        if (s = o.tag, s === 5 || s === 6) {
          r = l = o;
          continue e;
        }
        a = a.parentNode;
      }
    }
    r = r.return;
  }
  $p(function() {
    var u = l, c = Ps(t), f = [];
    e: {
      var d = md.get(e);
      if (d !== void 0) {
        var p = $s, g = e;
        switch (e) {
          case "keypress":
            if (cl(t) === 0) break e;
          case "keydown":
          case "keyup":
            p = yy;
            break;
          case "focusin":
            g = "focus", p = Mo;
            break;
          case "focusout":
            g = "blur", p = Mo;
            break;
          case "beforeblur":
          case "afterblur":
            p = Mo;
            break;
          case "click":
            if (t.button === 2) break e;
          case "auxclick":
          case "dblclick":
          case "mousedown":
          case "mousemove":
          case "mouseup":
          case "mouseout":
          case "mouseover":
          case "contextmenu":
            p = oc;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            p = ly;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            p = wy;
            break;
          case pd:
          case dd:
          case hd:
            p = sy;
            break;
          case gd:
            p = Ey;
            break;
          case "scroll":
            p = ry;
            break;
          case "wheel":
            p = _y;
            break;
          case "copy":
          case "cut":
          case "paste":
            p = cy;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            p = sc;
        }
        var v = (n & 4) !== 0, b = !v && e === "scroll", h = v ? d !== null ? d + "Capture" : null : d;
        v = [];
        for (var m = u, y; m !== null; ) {
          y = m;
          var S = y.stateNode;
          if (y.tag === 5 && S !== null && (y = S, h !== null && (S = ii(m, h), S != null && v.push(fi(m, S, y)))), b) break;
          m = m.return;
        }
        0 < v.length && (d = new p(d, g, null, t, c), f.push({ event: d, listeners: v }));
      }
    }
    if (!(n & 7)) {
      e: {
        if (d = e === "mouseover" || e === "pointerover", p = e === "mouseout" || e === "pointerout", d && t !== Ca && (g = t.relatedTarget || t.fromElement) && (vt(g) || g[Fn])) break e;
        if ((p || d) && (d = c.window === c ? c : (d = c.ownerDocument) ? d.defaultView || d.parentWindow : window, p ? (g = t.relatedTarget || t.toElement, p = u, g = g ? vt(g) : null, g !== null && (b = Lt(g), g !== b || g.tag !== 5 && g.tag !== 6) && (g = null)) : (p = null, g = u), p !== g)) {
          if (v = oc, S = "onMouseLeave", h = "onMouseEnter", m = "mouse", (e === "pointerout" || e === "pointerover") && (v = sc, S = "onPointerLeave", h = "onPointerEnter", m = "pointer"), b = p == null ? d : qt(p), y = g == null ? d : qt(g), d = new v(S, m + "leave", p, t, c), d.target = b, d.relatedTarget = y, S = null, vt(c) === u && (v = new v(h, m + "enter", g, t, c), v.target = y, v.relatedTarget = b, S = v), b = S, p && g) n: {
            for (v = p, h = g, m = 0, y = v; y; y = Ut(y)) m++;
            for (y = 0, S = h; S; S = Ut(S)) y++;
            for (; 0 < m - y; ) v = Ut(v), m--;
            for (; 0 < y - m; ) h = Ut(h), y--;
            for (; m--; ) {
              if (v === h || h !== null && v === h.alternate) break n;
              v = Ut(v), h = Ut(h);
            }
            v = null;
          }
          else v = null;
          p !== null && vc(f, d, p, v, !1), g !== null && b !== null && vc(f, b, g, v, !0);
        }
      }
      e: {
        if (d = u ? qt(u) : window, p = d.nodeName && d.nodeName.toLowerCase(), p === "select" || p === "input" && d.type === "file") var T = Ry;
        else if (fc(d)) if (ad) T = Py;
        else {
          T = Ly;
          var x = Oy;
        }
        else (p = d.nodeName) && p.toLowerCase() === "input" && (d.type === "checkbox" || d.type === "radio") && (T = My);
        if (T && (T = T(e, u))) {
          od(f, T, t, c);
          break e;
        }
        x && x(e, d, u), e === "focusout" && (x = d._wrapperState) && x.controlled && d.type === "number" && xa(d, "number", d.value);
      }
      switch (x = u ? qt(u) : window, e) {
        case "focusin":
          (fc(x) || x.contentEditable === "true") && (Gt = x, La = u, Gr = null);
          break;
        case "focusout":
          Gr = La = Gt = null;
          break;
        case "mousedown":
          Ma = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Ma = !1, mc(f, t, c);
          break;
        case "selectionchange":
          if (Fy) break;
        case "keydown":
        case "keyup":
          mc(f, t, c);
      }
      var I;
      if (Hs) e: {
        switch (e) {
          case "compositionstart":
            var R = "onCompositionStart";
            break e;
          case "compositionend":
            R = "onCompositionEnd";
            break e;
          case "compositionupdate":
            R = "onCompositionUpdate";
            break e;
        }
        R = void 0;
      }
      else Kt ? id(e, t) && (R = "onCompositionEnd") : e === "keydown" && t.keyCode === 229 && (R = "onCompositionStart");
      R && (rd && t.locale !== "ko" && (Kt || R !== "onCompositionStart" ? R === "onCompositionEnd" && Kt && (I = td()) : (Xn = c, Us = "value" in Xn ? Xn.value : Xn.textContent, Kt = !0)), x = Tl(u, R), 0 < x.length && (R = new ac(R, e, null, t, c), f.push({ event: R, listeners: x }), I ? R.data = I : (I = ld(t), I !== null && (R.data = I)))), (I = Cy ? Ty(e, t) : Ny(e, t)) && (u = Tl(u, "onBeforeInput"), 0 < u.length && (c = new ac("onBeforeInput", "beforeinput", null, t, c), f.push({ event: c, listeners: u }), c.data = I));
    }
    yd(f, n);
  });
}
function fi(e, n, t) {
  return { instance: e, listener: n, currentTarget: t };
}
function Tl(e, n) {
  for (var t = n + "Capture", r = []; e !== null; ) {
    var i = e, l = i.stateNode;
    i.tag === 5 && l !== null && (i = l, l = ii(e, t), l != null && r.unshift(fi(e, l, i)), l = ii(e, n), l != null && r.push(fi(e, l, i))), e = e.return;
  }
  return r;
}
function Ut(e) {
  if (e === null) return null;
  do
    e = e.return;
  while (e && e.tag !== 5);
  return e || null;
}
function vc(e, n, t, r, i) {
  for (var l = n._reactName, o = []; t !== null && t !== r; ) {
    var a = t, s = a.alternate, u = a.stateNode;
    if (s !== null && s === r) break;
    a.tag === 5 && u !== null && (a = u, i ? (s = ii(t, l), s != null && o.unshift(fi(t, s, a))) : i || (s = ii(t, l), s != null && o.push(fi(t, s, a)))), t = t.return;
  }
  o.length !== 0 && e.push({ event: n, listeners: o });
}
var jy = /\r\n?/g, Hy = /\u0000|\uFFFD/g;
function wc(e) {
  return (typeof e == "string" ? e : "" + e).replace(jy, `
`).replace(Hy, "");
}
function Wi(e, n, t) {
  if (n = wc(n), wc(e) !== n && t) throw Error(O(425));
}
function Nl() {
}
var Pa = null, Da = null;
function za(e, n) {
  return e === "textarea" || e === "noscript" || typeof n.children == "string" || typeof n.children == "number" || typeof n.dangerouslySetInnerHTML == "object" && n.dangerouslySetInnerHTML !== null && n.dangerouslySetInnerHTML.__html != null;
}
var Fa = typeof setTimeout == "function" ? setTimeout : void 0, Vy = typeof clearTimeout == "function" ? clearTimeout : void 0, xc = typeof Promise == "function" ? Promise : void 0, Wy = typeof queueMicrotask == "function" ? queueMicrotask : typeof xc < "u" ? function(e) {
  return xc.resolve(null).then(e).catch(Ky);
} : Fa;
function Ky(e) {
  setTimeout(function() {
    throw e;
  });
}
function jo(e, n) {
  var t = n, r = 0;
  do {
    var i = t.nextSibling;
    if (e.removeChild(t), i && i.nodeType === 8) if (t = i.data, t === "/$") {
      if (r === 0) {
        e.removeChild(i), ai(n);
        return;
      }
      r--;
    } else t !== "$" && t !== "$?" && t !== "$!" || r++;
    t = i;
  } while (t);
  ai(n);
}
function rt(e) {
  for (; e != null; e = e.nextSibling) {
    var n = e.nodeType;
    if (n === 1 || n === 3) break;
    if (n === 8) {
      if (n = e.data, n === "$" || n === "$!" || n === "$?") break;
      if (n === "/$") return null;
    }
  }
  return e;
}
function Ec(e) {
  e = e.previousSibling;
  for (var n = 0; e; ) {
    if (e.nodeType === 8) {
      var t = e.data;
      if (t === "$" || t === "$!" || t === "$?") {
        if (n === 0) return e;
        n--;
      } else t === "/$" && n++;
    }
    e = e.previousSibling;
  }
  return null;
}
var vr = Math.random().toString(36).slice(2), Cn = "__reactFiber$" + vr, pi = "__reactProps$" + vr, Fn = "__reactContainer$" + vr, Ba = "__reactEvents$" + vr, Gy = "__reactListeners$" + vr, Qy = "__reactHandles$" + vr;
function vt(e) {
  var n = e[Cn];
  if (n) return n;
  for (var t = e.parentNode; t; ) {
    if (n = t[Fn] || t[Cn]) {
      if (t = n.alternate, n.child !== null || t !== null && t.child !== null) for (e = Ec(e); e !== null; ) {
        if (t = e[Cn]) return t;
        e = Ec(e);
      }
      return n;
    }
    e = t, t = e.parentNode;
  }
  return null;
}
function bi(e) {
  return e = e[Cn] || e[Fn], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function qt(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(O(33));
}
function ro(e) {
  return e[pi] || null;
}
var Ua = [], Yt = -1;
function pt(e) {
  return { current: e };
}
function fe(e) {
  0 > Yt || (e.current = Ua[Yt], Ua[Yt] = null, Yt--);
}
function ue(e, n) {
  Yt++, Ua[Yt] = e.current, e.current = n;
}
var ut = {}, De = pt(ut), Ve = pt(!1), Ct = ut;
function cr(e, n) {
  var t = e.type.contextTypes;
  if (!t) return ut;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === n) return r.__reactInternalMemoizedMaskedChildContext;
  var i = {}, l;
  for (l in t) i[l] = n[l];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = n, e.__reactInternalMemoizedMaskedChildContext = i), i;
}
function We(e) {
  return e = e.childContextTypes, e != null;
}
function Al() {
  fe(Ve), fe(De);
}
function Sc(e, n, t) {
  if (De.current !== ut) throw Error(O(168));
  ue(De, n), ue(Ve, t);
}
function vd(e, n, t) {
  var r = e.stateNode;
  if (n = n.childContextTypes, typeof r.getChildContext != "function") return t;
  r = r.getChildContext();
  for (var i in r) if (!(i in n)) throw Error(O(108, Om(e) || "Unknown", i));
  return me({}, t, r);
}
function Il(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || ut, Ct = De.current, ue(De, e), ue(Ve, Ve.current), !0;
}
function _c(e, n, t) {
  var r = e.stateNode;
  if (!r) throw Error(O(169));
  t ? (e = vd(e, n, Ct), r.__reactInternalMemoizedMergedChildContext = e, fe(Ve), fe(De), ue(De, e)) : fe(Ve), ue(Ve, t);
}
var Ln = null, io = !1, Ho = !1;
function wd(e) {
  Ln === null ? Ln = [e] : Ln.push(e);
}
function qy(e) {
  io = !0, wd(e);
}
function dt() {
  if (!Ho && Ln !== null) {
    Ho = !0;
    var e = 0, n = le;
    try {
      var t = Ln;
      for (le = 1; e < t.length; e++) {
        var r = t[e];
        do
          r = r(!0);
        while (r !== null);
      }
      Ln = null, io = !1;
    } catch (i) {
      throw Ln !== null && (Ln = Ln.slice(e + 1)), Wp(Ds, dt), i;
    } finally {
      le = n, Ho = !1;
    }
  }
  return null;
}
var Xt = [], Zt = 0, Rl = null, Ol = 0, ln = [], on = 0, Tt = null, Mn = 1, Pn = "";
function mt(e, n) {
  Xt[Zt++] = Ol, Xt[Zt++] = Rl, Rl = e, Ol = n;
}
function xd(e, n, t) {
  ln[on++] = Mn, ln[on++] = Pn, ln[on++] = Tt, Tt = e;
  var r = Mn;
  e = Pn;
  var i = 32 - yn(r) - 1;
  r &= ~(1 << i), t += 1;
  var l = 32 - yn(n) + i;
  if (30 < l) {
    var o = i - i % 5;
    l = (r & (1 << o) - 1).toString(32), r >>= o, i -= o, Mn = 1 << 32 - yn(n) + i | t << i | r, Pn = l + e;
  } else Mn = 1 << l | t << i | r, Pn = e;
}
function Ws(e) {
  e.return !== null && (mt(e, 1), xd(e, 1, 0));
}
function Ks(e) {
  for (; e === Rl; ) Rl = Xt[--Zt], Xt[Zt] = null, Ol = Xt[--Zt], Xt[Zt] = null;
  for (; e === Tt; ) Tt = ln[--on], ln[on] = null, Pn = ln[--on], ln[on] = null, Mn = ln[--on], ln[on] = null;
}
var Je = null, Ze = null, de = !1, mn = null;
function Ed(e, n) {
  var t = sn(5, null, null, 0);
  t.elementType = "DELETED", t.stateNode = n, t.return = e, n = e.deletions, n === null ? (e.deletions = [t], e.flags |= 16) : n.push(t);
}
function bc(e, n) {
  switch (e.tag) {
    case 5:
      var t = e.type;
      return n = n.nodeType !== 1 || t.toLowerCase() !== n.nodeName.toLowerCase() ? null : n, n !== null ? (e.stateNode = n, Je = e, Ze = rt(n.firstChild), !0) : !1;
    case 6:
      return n = e.pendingProps === "" || n.nodeType !== 3 ? null : n, n !== null ? (e.stateNode = n, Je = e, Ze = null, !0) : !1;
    case 13:
      return n = n.nodeType !== 8 ? null : n, n !== null ? (t = Tt !== null ? { id: Mn, overflow: Pn } : null, e.memoizedState = { dehydrated: n, treeContext: t, retryLane: 1073741824 }, t = sn(18, null, null, 0), t.stateNode = n, t.return = e, e.child = t, Je = e, Ze = null, !0) : !1;
    default:
      return !1;
  }
}
function $a(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function ja(e) {
  if (de) {
    var n = Ze;
    if (n) {
      var t = n;
      if (!bc(e, n)) {
        if ($a(e)) throw Error(O(418));
        n = rt(t.nextSibling);
        var r = Je;
        n && bc(e, n) ? Ed(r, t) : (e.flags = e.flags & -4097 | 2, de = !1, Je = e);
      }
    } else {
      if ($a(e)) throw Error(O(418));
      e.flags = e.flags & -4097 | 2, de = !1, Je = e;
    }
  }
}
function Cc(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  Je = e;
}
function Ki(e) {
  if (e !== Je) return !1;
  if (!de) return Cc(e), de = !0, !1;
  var n;
  if ((n = e.tag !== 3) && !(n = e.tag !== 5) && (n = e.type, n = n !== "head" && n !== "body" && !za(e.type, e.memoizedProps)), n && (n = Ze)) {
    if ($a(e)) throw Sd(), Error(O(418));
    for (; n; ) Ed(e, n), n = rt(n.nextSibling);
  }
  if (Cc(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(O(317));
    e: {
      for (e = e.nextSibling, n = 0; e; ) {
        if (e.nodeType === 8) {
          var t = e.data;
          if (t === "/$") {
            if (n === 0) {
              Ze = rt(e.nextSibling);
              break e;
            }
            n--;
          } else t !== "$" && t !== "$!" && t !== "$?" || n++;
        }
        e = e.nextSibling;
      }
      Ze = null;
    }
  } else Ze = Je ? rt(e.stateNode.nextSibling) : null;
  return !0;
}
function Sd() {
  for (var e = Ze; e; ) e = rt(e.nextSibling);
}
function fr() {
  Ze = Je = null, de = !1;
}
function Gs(e) {
  mn === null ? mn = [e] : mn.push(e);
}
var Yy = $n.ReactCurrentBatchConfig;
function Lr(e, n, t) {
  if (e = t.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (t._owner) {
      if (t = t._owner, t) {
        if (t.tag !== 1) throw Error(O(309));
        var r = t.stateNode;
      }
      if (!r) throw Error(O(147, e));
      var i = r, l = "" + e;
      return n !== null && n.ref !== null && typeof n.ref == "function" && n.ref._stringRef === l ? n.ref : (n = function(o) {
        var a = i.refs;
        o === null ? delete a[l] : a[l] = o;
      }, n._stringRef = l, n);
    }
    if (typeof e != "string") throw Error(O(284));
    if (!t._owner) throw Error(O(290, e));
  }
  return e;
}
function Gi(e, n) {
  throw e = Object.prototype.toString.call(n), Error(O(31, e === "[object Object]" ? "object with keys {" + Object.keys(n).join(", ") + "}" : e));
}
function Tc(e) {
  var n = e._init;
  return n(e._payload);
}
function _d(e) {
  function n(h, m) {
    if (e) {
      var y = h.deletions;
      y === null ? (h.deletions = [m], h.flags |= 16) : y.push(m);
    }
  }
  function t(h, m) {
    if (!e) return null;
    for (; m !== null; ) n(h, m), m = m.sibling;
    return null;
  }
  function r(h, m) {
    for (h = /* @__PURE__ */ new Map(); m !== null; ) m.key !== null ? h.set(m.key, m) : h.set(m.index, m), m = m.sibling;
    return h;
  }
  function i(h, m) {
    return h = at(h, m), h.index = 0, h.sibling = null, h;
  }
  function l(h, m, y) {
    return h.index = y, e ? (y = h.alternate, y !== null ? (y = y.index, y < m ? (h.flags |= 2, m) : y) : (h.flags |= 2, m)) : (h.flags |= 1048576, m);
  }
  function o(h) {
    return e && h.alternate === null && (h.flags |= 2), h;
  }
  function a(h, m, y, S) {
    return m === null || m.tag !== 6 ? (m = Yo(y, h.mode, S), m.return = h, m) : (m = i(m, y), m.return = h, m);
  }
  function s(h, m, y, S) {
    var T = y.type;
    return T === Wt ? c(h, m, y.props.children, S, y.key) : m !== null && (m.elementType === T || typeof T == "object" && T !== null && T.$$typeof === Gn && Tc(T) === m.type) ? (S = i(m, y.props), S.ref = Lr(h, m, y), S.return = h, S) : (S = yl(y.type, y.key, y.props, null, h.mode, S), S.ref = Lr(h, m, y), S.return = h, S);
  }
  function u(h, m, y, S) {
    return m === null || m.tag !== 4 || m.stateNode.containerInfo !== y.containerInfo || m.stateNode.implementation !== y.implementation ? (m = Xo(y, h.mode, S), m.return = h, m) : (m = i(m, y.children || []), m.return = h, m);
  }
  function c(h, m, y, S, T) {
    return m === null || m.tag !== 7 ? (m = St(y, h.mode, S, T), m.return = h, m) : (m = i(m, y), m.return = h, m);
  }
  function f(h, m, y) {
    if (typeof m == "string" && m !== "" || typeof m == "number") return m = Yo("" + m, h.mode, y), m.return = h, m;
    if (typeof m == "object" && m !== null) {
      switch (m.$$typeof) {
        case Di:
          return y = yl(m.type, m.key, m.props, null, h.mode, y), y.ref = Lr(h, null, m), y.return = h, y;
        case Vt:
          return m = Xo(m, h.mode, y), m.return = h, m;
        case Gn:
          var S = m._init;
          return f(h, S(m._payload), y);
      }
      if (Ur(m) || Nr(m)) return m = St(m, h.mode, y, null), m.return = h, m;
      Gi(h, m);
    }
    return null;
  }
  function d(h, m, y, S) {
    var T = m !== null ? m.key : null;
    if (typeof y == "string" && y !== "" || typeof y == "number") return T !== null ? null : a(h, m, "" + y, S);
    if (typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case Di:
          return y.key === T ? s(h, m, y, S) : null;
        case Vt:
          return y.key === T ? u(h, m, y, S) : null;
        case Gn:
          return T = y._init, d(
            h,
            m,
            T(y._payload),
            S
          );
      }
      if (Ur(y) || Nr(y)) return T !== null ? null : c(h, m, y, S, null);
      Gi(h, y);
    }
    return null;
  }
  function p(h, m, y, S, T) {
    if (typeof S == "string" && S !== "" || typeof S == "number") return h = h.get(y) || null, a(m, h, "" + S, T);
    if (typeof S == "object" && S !== null) {
      switch (S.$$typeof) {
        case Di:
          return h = h.get(S.key === null ? y : S.key) || null, s(m, h, S, T);
        case Vt:
          return h = h.get(S.key === null ? y : S.key) || null, u(m, h, S, T);
        case Gn:
          var x = S._init;
          return p(h, m, y, x(S._payload), T);
      }
      if (Ur(S) || Nr(S)) return h = h.get(y) || null, c(m, h, S, T, null);
      Gi(m, S);
    }
    return null;
  }
  function g(h, m, y, S) {
    for (var T = null, x = null, I = m, R = m = 0, j = null; I !== null && R < y.length; R++) {
      I.index > R ? (j = I, I = null) : j = I.sibling;
      var _ = d(h, I, y[R], S);
      if (_ === null) {
        I === null && (I = j);
        break;
      }
      e && I && _.alternate === null && n(h, I), m = l(_, m, R), x === null ? T = _ : x.sibling = _, x = _, I = j;
    }
    if (R === y.length) return t(h, I), de && mt(h, R), T;
    if (I === null) {
      for (; R < y.length; R++) I = f(h, y[R], S), I !== null && (m = l(I, m, R), x === null ? T = I : x.sibling = I, x = I);
      return de && mt(h, R), T;
    }
    for (I = r(h, I); R < y.length; R++) j = p(I, h, R, y[R], S), j !== null && (e && j.alternate !== null && I.delete(j.key === null ? R : j.key), m = l(j, m, R), x === null ? T = j : x.sibling = j, x = j);
    return e && I.forEach(function(P) {
      return n(h, P);
    }), de && mt(h, R), T;
  }
  function v(h, m, y, S) {
    var T = Nr(y);
    if (typeof T != "function") throw Error(O(150));
    if (y = T.call(y), y == null) throw Error(O(151));
    for (var x = T = null, I = m, R = m = 0, j = null, _ = y.next(); I !== null && !_.done; R++, _ = y.next()) {
      I.index > R ? (j = I, I = null) : j = I.sibling;
      var P = d(h, I, _.value, S);
      if (P === null) {
        I === null && (I = j);
        break;
      }
      e && I && P.alternate === null && n(h, I), m = l(P, m, R), x === null ? T = P : x.sibling = P, x = P, I = j;
    }
    if (_.done) return t(
      h,
      I
    ), de && mt(h, R), T;
    if (I === null) {
      for (; !_.done; R++, _ = y.next()) _ = f(h, _.value, S), _ !== null && (m = l(_, m, R), x === null ? T = _ : x.sibling = _, x = _);
      return de && mt(h, R), T;
    }
    for (I = r(h, I); !_.done; R++, _ = y.next()) _ = p(I, h, R, _.value, S), _ !== null && (e && _.alternate !== null && I.delete(_.key === null ? R : _.key), m = l(_, m, R), x === null ? T = _ : x.sibling = _, x = _);
    return e && I.forEach(function(U) {
      return n(h, U);
    }), de && mt(h, R), T;
  }
  function b(h, m, y, S) {
    if (typeof y == "object" && y !== null && y.type === Wt && y.key === null && (y = y.props.children), typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case Di:
          e: {
            for (var T = y.key, x = m; x !== null; ) {
              if (x.key === T) {
                if (T = y.type, T === Wt) {
                  if (x.tag === 7) {
                    t(h, x.sibling), m = i(x, y.props.children), m.return = h, h = m;
                    break e;
                  }
                } else if (x.elementType === T || typeof T == "object" && T !== null && T.$$typeof === Gn && Tc(T) === x.type) {
                  t(h, x.sibling), m = i(x, y.props), m.ref = Lr(h, x, y), m.return = h, h = m;
                  break e;
                }
                t(h, x);
                break;
              } else n(h, x);
              x = x.sibling;
            }
            y.type === Wt ? (m = St(y.props.children, h.mode, S, y.key), m.return = h, h = m) : (S = yl(y.type, y.key, y.props, null, h.mode, S), S.ref = Lr(h, m, y), S.return = h, h = S);
          }
          return o(h);
        case Vt:
          e: {
            for (x = y.key; m !== null; ) {
              if (m.key === x) if (m.tag === 4 && m.stateNode.containerInfo === y.containerInfo && m.stateNode.implementation === y.implementation) {
                t(h, m.sibling), m = i(m, y.children || []), m.return = h, h = m;
                break e;
              } else {
                t(h, m);
                break;
              }
              else n(h, m);
              m = m.sibling;
            }
            m = Xo(y, h.mode, S), m.return = h, h = m;
          }
          return o(h);
        case Gn:
          return x = y._init, b(h, m, x(y._payload), S);
      }
      if (Ur(y)) return g(h, m, y, S);
      if (Nr(y)) return v(h, m, y, S);
      Gi(h, y);
    }
    return typeof y == "string" && y !== "" || typeof y == "number" ? (y = "" + y, m !== null && m.tag === 6 ? (t(h, m.sibling), m = i(m, y), m.return = h, h = m) : (t(h, m), m = Yo(y, h.mode, S), m.return = h, h = m), o(h)) : t(h, m);
  }
  return b;
}
var pr = _d(!0), bd = _d(!1), Ll = pt(null), Ml = null, Jt = null, Qs = null;
function qs() {
  Qs = Jt = Ml = null;
}
function Ys(e) {
  var n = Ll.current;
  fe(Ll), e._currentValue = n;
}
function Ha(e, n, t) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & n) !== n ? (e.childLanes |= n, r !== null && (r.childLanes |= n)) : r !== null && (r.childLanes & n) !== n && (r.childLanes |= n), e === t) break;
    e = e.return;
  }
}
function or(e, n) {
  Ml = e, Qs = Jt = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & n && (He = !0), e.firstContext = null);
}
function cn(e) {
  var n = e._currentValue;
  if (Qs !== e) if (e = { context: e, memoizedValue: n, next: null }, Jt === null) {
    if (Ml === null) throw Error(O(308));
    Jt = e, Ml.dependencies = { lanes: 0, firstContext: e };
  } else Jt = Jt.next = e;
  return n;
}
var wt = null;
function Xs(e) {
  wt === null ? wt = [e] : wt.push(e);
}
function Cd(e, n, t, r) {
  var i = n.interleaved;
  return i === null ? (t.next = t, Xs(n)) : (t.next = i.next, i.next = t), n.interleaved = t, Bn(e, r);
}
function Bn(e, n) {
  e.lanes |= n;
  var t = e.alternate;
  for (t !== null && (t.lanes |= n), t = e, e = e.return; e !== null; ) e.childLanes |= n, t = e.alternate, t !== null && (t.childLanes |= n), t = e, e = e.return;
  return t.tag === 3 ? t.stateNode : null;
}
var Qn = !1;
function Zs(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function Td(e, n) {
  e = e.updateQueue, n.updateQueue === e && (n.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function Dn(e, n) {
  return { eventTime: e, lane: n, tag: 0, payload: null, callback: null, next: null };
}
function it(e, n, t) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ne & 2) {
    var i = r.pending;
    return i === null ? n.next = n : (n.next = i.next, i.next = n), r.pending = n, Bn(e, t);
  }
  return i = r.interleaved, i === null ? (n.next = n, Xs(r)) : (n.next = i.next, i.next = n), r.interleaved = n, Bn(e, t);
}
function fl(e, n, t) {
  if (n = n.updateQueue, n !== null && (n = n.shared, (t & 4194240) !== 0)) {
    var r = n.lanes;
    r &= e.pendingLanes, t |= r, n.lanes = t, zs(e, t);
  }
}
function Nc(e, n) {
  var t = e.updateQueue, r = e.alternate;
  if (r !== null && (r = r.updateQueue, t === r)) {
    var i = null, l = null;
    if (t = t.firstBaseUpdate, t !== null) {
      do {
        var o = { eventTime: t.eventTime, lane: t.lane, tag: t.tag, payload: t.payload, callback: t.callback, next: null };
        l === null ? i = l = o : l = l.next = o, t = t.next;
      } while (t !== null);
      l === null ? i = l = n : l = l.next = n;
    } else i = l = n;
    t = { baseState: r.baseState, firstBaseUpdate: i, lastBaseUpdate: l, shared: r.shared, effects: r.effects }, e.updateQueue = t;
    return;
  }
  e = t.lastBaseUpdate, e === null ? t.firstBaseUpdate = n : e.next = n, t.lastBaseUpdate = n;
}
function Pl(e, n, t, r) {
  var i = e.updateQueue;
  Qn = !1;
  var l = i.firstBaseUpdate, o = i.lastBaseUpdate, a = i.shared.pending;
  if (a !== null) {
    i.shared.pending = null;
    var s = a, u = s.next;
    s.next = null, o === null ? l = u : o.next = u, o = s;
    var c = e.alternate;
    c !== null && (c = c.updateQueue, a = c.lastBaseUpdate, a !== o && (a === null ? c.firstBaseUpdate = u : a.next = u, c.lastBaseUpdate = s));
  }
  if (l !== null) {
    var f = i.baseState;
    o = 0, c = u = s = null, a = l;
    do {
      var d = a.lane, p = a.eventTime;
      if ((r & d) === d) {
        c !== null && (c = c.next = {
          eventTime: p,
          lane: 0,
          tag: a.tag,
          payload: a.payload,
          callback: a.callback,
          next: null
        });
        e: {
          var g = e, v = a;
          switch (d = n, p = t, v.tag) {
            case 1:
              if (g = v.payload, typeof g == "function") {
                f = g.call(p, f, d);
                break e;
              }
              f = g;
              break e;
            case 3:
              g.flags = g.flags & -65537 | 128;
            case 0:
              if (g = v.payload, d = typeof g == "function" ? g.call(p, f, d) : g, d == null) break e;
              f = me({}, f, d);
              break e;
            case 2:
              Qn = !0;
          }
        }
        a.callback !== null && a.lane !== 0 && (e.flags |= 64, d = i.effects, d === null ? i.effects = [a] : d.push(a));
      } else p = { eventTime: p, lane: d, tag: a.tag, payload: a.payload, callback: a.callback, next: null }, c === null ? (u = c = p, s = f) : c = c.next = p, o |= d;
      if (a = a.next, a === null) {
        if (a = i.shared.pending, a === null) break;
        d = a, a = d.next, d.next = null, i.lastBaseUpdate = d, i.shared.pending = null;
      }
    } while (!0);
    if (c === null && (s = f), i.baseState = s, i.firstBaseUpdate = u, i.lastBaseUpdate = c, n = i.shared.interleaved, n !== null) {
      i = n;
      do
        o |= i.lane, i = i.next;
      while (i !== n);
    } else l === null && (i.shared.lanes = 0);
    At |= o, e.lanes = o, e.memoizedState = f;
  }
}
function Ac(e, n, t) {
  if (e = n.effects, n.effects = null, e !== null) for (n = 0; n < e.length; n++) {
    var r = e[n], i = r.callback;
    if (i !== null) {
      if (r.callback = null, r = t, typeof i != "function") throw Error(O(191, i));
      i.call(r);
    }
  }
}
var Ci = {}, Nn = pt(Ci), di = pt(Ci), hi = pt(Ci);
function xt(e) {
  if (e === Ci) throw Error(O(174));
  return e;
}
function Js(e, n) {
  switch (ue(hi, n), ue(di, e), ue(Nn, Ci), e = n.nodeType, e) {
    case 9:
    case 11:
      n = (n = n.documentElement) ? n.namespaceURI : Sa(null, "");
      break;
    default:
      e = e === 8 ? n.parentNode : n, n = e.namespaceURI || null, e = e.tagName, n = Sa(n, e);
  }
  fe(Nn), ue(Nn, n);
}
function dr() {
  fe(Nn), fe(di), fe(hi);
}
function Nd(e) {
  xt(hi.current);
  var n = xt(Nn.current), t = Sa(n, e.type);
  n !== t && (ue(di, e), ue(Nn, t));
}
function eu(e) {
  di.current === e && (fe(Nn), fe(di));
}
var he = pt(0);
function Dl(e) {
  for (var n = e; n !== null; ) {
    if (n.tag === 13) {
      var t = n.memoizedState;
      if (t !== null && (t = t.dehydrated, t === null || t.data === "$?" || t.data === "$!")) return n;
    } else if (n.tag === 19 && n.memoizedProps.revealOrder !== void 0) {
      if (n.flags & 128) return n;
    } else if (n.child !== null) {
      n.child.return = n, n = n.child;
      continue;
    }
    if (n === e) break;
    for (; n.sibling === null; ) {
      if (n.return === null || n.return === e) return null;
      n = n.return;
    }
    n.sibling.return = n.return, n = n.sibling;
  }
  return null;
}
var Vo = [];
function nu() {
  for (var e = 0; e < Vo.length; e++) Vo[e]._workInProgressVersionPrimary = null;
  Vo.length = 0;
}
var pl = $n.ReactCurrentDispatcher, Wo = $n.ReactCurrentBatchConfig, Nt = 0, ge = null, Se = null, be = null, zl = !1, Qr = !1, gi = 0, Xy = 0;
function Le() {
  throw Error(O(321));
}
function tu(e, n) {
  if (n === null) return !1;
  for (var t = 0; t < n.length && t < e.length; t++) if (!xn(e[t], n[t])) return !1;
  return !0;
}
function ru(e, n, t, r, i, l) {
  if (Nt = l, ge = n, n.memoizedState = null, n.updateQueue = null, n.lanes = 0, pl.current = e === null || e.memoizedState === null ? nk : tk, e = t(r, i), Qr) {
    l = 0;
    do {
      if (Qr = !1, gi = 0, 25 <= l) throw Error(O(301));
      l += 1, be = Se = null, n.updateQueue = null, pl.current = rk, e = t(r, i);
    } while (Qr);
  }
  if (pl.current = Fl, n = Se !== null && Se.next !== null, Nt = 0, be = Se = ge = null, zl = !1, n) throw Error(O(300));
  return e;
}
function iu() {
  var e = gi !== 0;
  return gi = 0, e;
}
function _n() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return be === null ? ge.memoizedState = be = e : be = be.next = e, be;
}
function fn() {
  if (Se === null) {
    var e = ge.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = Se.next;
  var n = be === null ? ge.memoizedState : be.next;
  if (n !== null) be = n, Se = e;
  else {
    if (e === null) throw Error(O(310));
    Se = e, e = { memoizedState: Se.memoizedState, baseState: Se.baseState, baseQueue: Se.baseQueue, queue: Se.queue, next: null }, be === null ? ge.memoizedState = be = e : be = be.next = e;
  }
  return be;
}
function mi(e, n) {
  return typeof n == "function" ? n(e) : n;
}
function Ko(e) {
  var n = fn(), t = n.queue;
  if (t === null) throw Error(O(311));
  t.lastRenderedReducer = e;
  var r = Se, i = r.baseQueue, l = t.pending;
  if (l !== null) {
    if (i !== null) {
      var o = i.next;
      i.next = l.next, l.next = o;
    }
    r.baseQueue = i = l, t.pending = null;
  }
  if (i !== null) {
    l = i.next, r = r.baseState;
    var a = o = null, s = null, u = l;
    do {
      var c = u.lane;
      if ((Nt & c) === c) s !== null && (s = s.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : e(r, u.action);
      else {
        var f = {
          lane: c,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        s === null ? (a = s = f, o = r) : s = s.next = f, ge.lanes |= c, At |= c;
      }
      u = u.next;
    } while (u !== null && u !== l);
    s === null ? o = r : s.next = a, xn(r, n.memoizedState) || (He = !0), n.memoizedState = r, n.baseState = o, n.baseQueue = s, t.lastRenderedState = r;
  }
  if (e = t.interleaved, e !== null) {
    i = e;
    do
      l = i.lane, ge.lanes |= l, At |= l, i = i.next;
    while (i !== e);
  } else i === null && (t.lanes = 0);
  return [n.memoizedState, t.dispatch];
}
function Go(e) {
  var n = fn(), t = n.queue;
  if (t === null) throw Error(O(311));
  t.lastRenderedReducer = e;
  var r = t.dispatch, i = t.pending, l = n.memoizedState;
  if (i !== null) {
    t.pending = null;
    var o = i = i.next;
    do
      l = e(l, o.action), o = o.next;
    while (o !== i);
    xn(l, n.memoizedState) || (He = !0), n.memoizedState = l, n.baseQueue === null && (n.baseState = l), t.lastRenderedState = l;
  }
  return [l, r];
}
function Ad() {
}
function Id(e, n) {
  var t = ge, r = fn(), i = n(), l = !xn(r.memoizedState, i);
  if (l && (r.memoizedState = i, He = !0), r = r.queue, lu(Ld.bind(null, t, r, e), [e]), r.getSnapshot !== n || l || be !== null && be.memoizedState.tag & 1) {
    if (t.flags |= 2048, yi(9, Od.bind(null, t, r, i, n), void 0, null), Ce === null) throw Error(O(349));
    Nt & 30 || Rd(t, n, i);
  }
  return i;
}
function Rd(e, n, t) {
  e.flags |= 16384, e = { getSnapshot: n, value: t }, n = ge.updateQueue, n === null ? (n = { lastEffect: null, stores: null }, ge.updateQueue = n, n.stores = [e]) : (t = n.stores, t === null ? n.stores = [e] : t.push(e));
}
function Od(e, n, t, r) {
  n.value = t, n.getSnapshot = r, Md(n) && Pd(e);
}
function Ld(e, n, t) {
  return t(function() {
    Md(n) && Pd(e);
  });
}
function Md(e) {
  var n = e.getSnapshot;
  e = e.value;
  try {
    var t = n();
    return !xn(e, t);
  } catch {
    return !0;
  }
}
function Pd(e) {
  var n = Bn(e, 1);
  n !== null && kn(n, e, 1, -1);
}
function Ic(e) {
  var n = _n();
  return typeof e == "function" && (e = e()), n.memoizedState = n.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: mi, lastRenderedState: e }, n.queue = e, e = e.dispatch = ek.bind(null, ge, e), [n.memoizedState, e];
}
function yi(e, n, t, r) {
  return e = { tag: e, create: n, destroy: t, deps: r, next: null }, n = ge.updateQueue, n === null ? (n = { lastEffect: null, stores: null }, ge.updateQueue = n, n.lastEffect = e.next = e) : (t = n.lastEffect, t === null ? n.lastEffect = e.next = e : (r = t.next, t.next = e, e.next = r, n.lastEffect = e)), e;
}
function Dd() {
  return fn().memoizedState;
}
function dl(e, n, t, r) {
  var i = _n();
  ge.flags |= e, i.memoizedState = yi(1 | n, t, void 0, r === void 0 ? null : r);
}
function lo(e, n, t, r) {
  var i = fn();
  r = r === void 0 ? null : r;
  var l = void 0;
  if (Se !== null) {
    var o = Se.memoizedState;
    if (l = o.destroy, r !== null && tu(r, o.deps)) {
      i.memoizedState = yi(n, t, l, r);
      return;
    }
  }
  ge.flags |= e, i.memoizedState = yi(1 | n, t, l, r);
}
function Rc(e, n) {
  return dl(8390656, 8, e, n);
}
function lu(e, n) {
  return lo(2048, 8, e, n);
}
function zd(e, n) {
  return lo(4, 2, e, n);
}
function Fd(e, n) {
  return lo(4, 4, e, n);
}
function Bd(e, n) {
  if (typeof n == "function") return e = e(), n(e), function() {
    n(null);
  };
  if (n != null) return e = e(), n.current = e, function() {
    n.current = null;
  };
}
function Ud(e, n, t) {
  return t = t != null ? t.concat([e]) : null, lo(4, 4, Bd.bind(null, n, e), t);
}
function ou() {
}
function $d(e, n) {
  var t = fn();
  n = n === void 0 ? null : n;
  var r = t.memoizedState;
  return r !== null && n !== null && tu(n, r[1]) ? r[0] : (t.memoizedState = [e, n], e);
}
function jd(e, n) {
  var t = fn();
  n = n === void 0 ? null : n;
  var r = t.memoizedState;
  return r !== null && n !== null && tu(n, r[1]) ? r[0] : (e = e(), t.memoizedState = [e, n], e);
}
function Hd(e, n, t) {
  return Nt & 21 ? (xn(t, n) || (t = Qp(), ge.lanes |= t, At |= t, e.baseState = !0), n) : (e.baseState && (e.baseState = !1, He = !0), e.memoizedState = t);
}
function Zy(e, n) {
  var t = le;
  le = t !== 0 && 4 > t ? t : 4, e(!0);
  var r = Wo.transition;
  Wo.transition = {};
  try {
    e(!1), n();
  } finally {
    le = t, Wo.transition = r;
  }
}
function Vd() {
  return fn().memoizedState;
}
function Jy(e, n, t) {
  var r = ot(e);
  if (t = { lane: r, action: t, hasEagerState: !1, eagerState: null, next: null }, Wd(e)) Kd(n, t);
  else if (t = Cd(e, n, t, r), t !== null) {
    var i = Fe();
    kn(t, e, r, i), Gd(t, n, r);
  }
}
function ek(e, n, t) {
  var r = ot(e), i = { lane: r, action: t, hasEagerState: !1, eagerState: null, next: null };
  if (Wd(e)) Kd(n, i);
  else {
    var l = e.alternate;
    if (e.lanes === 0 && (l === null || l.lanes === 0) && (l = n.lastRenderedReducer, l !== null)) try {
      var o = n.lastRenderedState, a = l(o, t);
      if (i.hasEagerState = !0, i.eagerState = a, xn(a, o)) {
        var s = n.interleaved;
        s === null ? (i.next = i, Xs(n)) : (i.next = s.next, s.next = i), n.interleaved = i;
        return;
      }
    } catch {
    } finally {
    }
    t = Cd(e, n, i, r), t !== null && (i = Fe(), kn(t, e, r, i), Gd(t, n, r));
  }
}
function Wd(e) {
  var n = e.alternate;
  return e === ge || n !== null && n === ge;
}
function Kd(e, n) {
  Qr = zl = !0;
  var t = e.pending;
  t === null ? n.next = n : (n.next = t.next, t.next = n), e.pending = n;
}
function Gd(e, n, t) {
  if (t & 4194240) {
    var r = n.lanes;
    r &= e.pendingLanes, t |= r, n.lanes = t, zs(e, t);
  }
}
var Fl = { readContext: cn, useCallback: Le, useContext: Le, useEffect: Le, useImperativeHandle: Le, useInsertionEffect: Le, useLayoutEffect: Le, useMemo: Le, useReducer: Le, useRef: Le, useState: Le, useDebugValue: Le, useDeferredValue: Le, useTransition: Le, useMutableSource: Le, useSyncExternalStore: Le, useId: Le, unstable_isNewReconciler: !1 }, nk = { readContext: cn, useCallback: function(e, n) {
  return _n().memoizedState = [e, n === void 0 ? null : n], e;
}, useContext: cn, useEffect: Rc, useImperativeHandle: function(e, n, t) {
  return t = t != null ? t.concat([e]) : null, dl(
    4194308,
    4,
    Bd.bind(null, n, e),
    t
  );
}, useLayoutEffect: function(e, n) {
  return dl(4194308, 4, e, n);
}, useInsertionEffect: function(e, n) {
  return dl(4, 2, e, n);
}, useMemo: function(e, n) {
  var t = _n();
  return n = n === void 0 ? null : n, e = e(), t.memoizedState = [e, n], e;
}, useReducer: function(e, n, t) {
  var r = _n();
  return n = t !== void 0 ? t(n) : n, r.memoizedState = r.baseState = n, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: n }, r.queue = e, e = e.dispatch = Jy.bind(null, ge, e), [r.memoizedState, e];
}, useRef: function(e) {
  var n = _n();
  return e = { current: e }, n.memoizedState = e;
}, useState: Ic, useDebugValue: ou, useDeferredValue: function(e) {
  return _n().memoizedState = e;
}, useTransition: function() {
  var e = Ic(!1), n = e[0];
  return e = Zy.bind(null, e[1]), _n().memoizedState = e, [n, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, n, t) {
  var r = ge, i = _n();
  if (de) {
    if (t === void 0) throw Error(O(407));
    t = t();
  } else {
    if (t = n(), Ce === null) throw Error(O(349));
    Nt & 30 || Rd(r, n, t);
  }
  i.memoizedState = t;
  var l = { value: t, getSnapshot: n };
  return i.queue = l, Rc(Ld.bind(
    null,
    r,
    l,
    e
  ), [e]), r.flags |= 2048, yi(9, Od.bind(null, r, l, t, n), void 0, null), t;
}, useId: function() {
  var e = _n(), n = Ce.identifierPrefix;
  if (de) {
    var t = Pn, r = Mn;
    t = (r & ~(1 << 32 - yn(r) - 1)).toString(32) + t, n = ":" + n + "R" + t, t = gi++, 0 < t && (n += "H" + t.toString(32)), n += ":";
  } else t = Xy++, n = ":" + n + "r" + t.toString(32) + ":";
  return e.memoizedState = n;
}, unstable_isNewReconciler: !1 }, tk = {
  readContext: cn,
  useCallback: $d,
  useContext: cn,
  useEffect: lu,
  useImperativeHandle: Ud,
  useInsertionEffect: zd,
  useLayoutEffect: Fd,
  useMemo: jd,
  useReducer: Ko,
  useRef: Dd,
  useState: function() {
    return Ko(mi);
  },
  useDebugValue: ou,
  useDeferredValue: function(e) {
    var n = fn();
    return Hd(n, Se.memoizedState, e);
  },
  useTransition: function() {
    var e = Ko(mi)[0], n = fn().memoizedState;
    return [e, n];
  },
  useMutableSource: Ad,
  useSyncExternalStore: Id,
  useId: Vd,
  unstable_isNewReconciler: !1
}, rk = { readContext: cn, useCallback: $d, useContext: cn, useEffect: lu, useImperativeHandle: Ud, useInsertionEffect: zd, useLayoutEffect: Fd, useMemo: jd, useReducer: Go, useRef: Dd, useState: function() {
  return Go(mi);
}, useDebugValue: ou, useDeferredValue: function(e) {
  var n = fn();
  return Se === null ? n.memoizedState = e : Hd(n, Se.memoizedState, e);
}, useTransition: function() {
  var e = Go(mi)[0], n = fn().memoizedState;
  return [e, n];
}, useMutableSource: Ad, useSyncExternalStore: Id, useId: Vd, unstable_isNewReconciler: !1 };
function hn(e, n) {
  if (e && e.defaultProps) {
    n = me({}, n), e = e.defaultProps;
    for (var t in e) n[t] === void 0 && (n[t] = e[t]);
    return n;
  }
  return n;
}
function Va(e, n, t, r) {
  n = e.memoizedState, t = t(r, n), t = t == null ? n : me({}, n, t), e.memoizedState = t, e.lanes === 0 && (e.updateQueue.baseState = t);
}
var oo = { isMounted: function(e) {
  return (e = e._reactInternals) ? Lt(e) === e : !1;
}, enqueueSetState: function(e, n, t) {
  e = e._reactInternals;
  var r = Fe(), i = ot(e), l = Dn(r, i);
  l.payload = n, t != null && (l.callback = t), n = it(e, l, i), n !== null && (kn(n, e, i, r), fl(n, e, i));
}, enqueueReplaceState: function(e, n, t) {
  e = e._reactInternals;
  var r = Fe(), i = ot(e), l = Dn(r, i);
  l.tag = 1, l.payload = n, t != null && (l.callback = t), n = it(e, l, i), n !== null && (kn(n, e, i, r), fl(n, e, i));
}, enqueueForceUpdate: function(e, n) {
  e = e._reactInternals;
  var t = Fe(), r = ot(e), i = Dn(t, r);
  i.tag = 2, n != null && (i.callback = n), n = it(e, i, r), n !== null && (kn(n, e, r, t), fl(n, e, r));
} };
function Oc(e, n, t, r, i, l, o) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, l, o) : n.prototype && n.prototype.isPureReactComponent ? !ui(t, r) || !ui(i, l) : !0;
}
function Qd(e, n, t) {
  var r = !1, i = ut, l = n.contextType;
  return typeof l == "object" && l !== null ? l = cn(l) : (i = We(n) ? Ct : De.current, r = n.contextTypes, l = (r = r != null) ? cr(e, i) : ut), n = new n(t, l), e.memoizedState = n.state !== null && n.state !== void 0 ? n.state : null, n.updater = oo, e.stateNode = n, n._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = i, e.__reactInternalMemoizedMaskedChildContext = l), n;
}
function Lc(e, n, t, r) {
  e = n.state, typeof n.componentWillReceiveProps == "function" && n.componentWillReceiveProps(t, r), typeof n.UNSAFE_componentWillReceiveProps == "function" && n.UNSAFE_componentWillReceiveProps(t, r), n.state !== e && oo.enqueueReplaceState(n, n.state, null);
}
function Wa(e, n, t, r) {
  var i = e.stateNode;
  i.props = t, i.state = e.memoizedState, i.refs = {}, Zs(e);
  var l = n.contextType;
  typeof l == "object" && l !== null ? i.context = cn(l) : (l = We(n) ? Ct : De.current, i.context = cr(e, l)), i.state = e.memoizedState, l = n.getDerivedStateFromProps, typeof l == "function" && (Va(e, n, l, t), i.state = e.memoizedState), typeof n.getDerivedStateFromProps == "function" || typeof i.getSnapshotBeforeUpdate == "function" || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (n = i.state, typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount(), n !== i.state && oo.enqueueReplaceState(i, i.state, null), Pl(e, t, i, r), i.state = e.memoizedState), typeof i.componentDidMount == "function" && (e.flags |= 4194308);
}
function hr(e, n) {
  try {
    var t = "", r = n;
    do
      t += Rm(r), r = r.return;
    while (r);
    var i = t;
  } catch (l) {
    i = `
Error generating stack: ` + l.message + `
` + l.stack;
  }
  return { value: e, source: n, stack: i, digest: null };
}
function Qo(e, n, t) {
  return { value: e, source: null, stack: t ?? null, digest: n ?? null };
}
function Ka(e, n) {
  try {
    console.error(n.value);
  } catch (t) {
    setTimeout(function() {
      throw t;
    });
  }
}
var ik = typeof WeakMap == "function" ? WeakMap : Map;
function qd(e, n, t) {
  t = Dn(-1, t), t.tag = 3, t.payload = { element: null };
  var r = n.value;
  return t.callback = function() {
    Ul || (Ul = !0, ts = r), Ka(e, n);
  }, t;
}
function Yd(e, n, t) {
  t = Dn(-1, t), t.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var i = n.value;
    t.payload = function() {
      return r(i);
    }, t.callback = function() {
      Ka(e, n);
    };
  }
  var l = e.stateNode;
  return l !== null && typeof l.componentDidCatch == "function" && (t.callback = function() {
    Ka(e, n), typeof r != "function" && (lt === null ? lt = /* @__PURE__ */ new Set([this]) : lt.add(this));
    var o = n.stack;
    this.componentDidCatch(n.value, { componentStack: o !== null ? o : "" });
  }), t;
}
function Mc(e, n, t) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new ik();
    var i = /* @__PURE__ */ new Set();
    r.set(n, i);
  } else i = r.get(n), i === void 0 && (i = /* @__PURE__ */ new Set(), r.set(n, i));
  i.has(t) || (i.add(t), e = kk.bind(null, e, n, t), n.then(e, e));
}
function Pc(e) {
  do {
    var n;
    if ((n = e.tag === 13) && (n = e.memoizedState, n = n !== null ? n.dehydrated !== null : !0), n) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function Dc(e, n, t, r, i) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = i, e) : (e === n ? e.flags |= 65536 : (e.flags |= 128, t.flags |= 131072, t.flags &= -52805, t.tag === 1 && (t.alternate === null ? t.tag = 17 : (n = Dn(-1, 1), n.tag = 2, it(t, n, 1))), t.lanes |= 1), e);
}
var lk = $n.ReactCurrentOwner, He = !1;
function ze(e, n, t, r) {
  n.child = e === null ? bd(n, null, t, r) : pr(n, e.child, t, r);
}
function zc(e, n, t, r, i) {
  t = t.render;
  var l = n.ref;
  return or(n, i), r = ru(e, n, t, r, l, i), t = iu(), e !== null && !He ? (n.updateQueue = e.updateQueue, n.flags &= -2053, e.lanes &= ~i, Un(e, n, i)) : (de && t && Ws(n), n.flags |= 1, ze(e, n, r, i), n.child);
}
function Fc(e, n, t, r, i) {
  if (e === null) {
    var l = t.type;
    return typeof l == "function" && !hu(l) && l.defaultProps === void 0 && t.compare === null && t.defaultProps === void 0 ? (n.tag = 15, n.type = l, Xd(e, n, l, r, i)) : (e = yl(t.type, null, r, n, n.mode, i), e.ref = n.ref, e.return = n, n.child = e);
  }
  if (l = e.child, !(e.lanes & i)) {
    var o = l.memoizedProps;
    if (t = t.compare, t = t !== null ? t : ui, t(o, r) && e.ref === n.ref) return Un(e, n, i);
  }
  return n.flags |= 1, e = at(l, r), e.ref = n.ref, e.return = n, n.child = e;
}
function Xd(e, n, t, r, i) {
  if (e !== null) {
    var l = e.memoizedProps;
    if (ui(l, r) && e.ref === n.ref) if (He = !1, n.pendingProps = r = l, (e.lanes & i) !== 0) e.flags & 131072 && (He = !0);
    else return n.lanes = e.lanes, Un(e, n, i);
  }
  return Ga(e, n, t, r, i);
}
function Zd(e, n, t) {
  var r = n.pendingProps, i = r.children, l = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(n.mode & 1)) n.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, ue(nr, Xe), Xe |= t;
  else {
    if (!(t & 1073741824)) return e = l !== null ? l.baseLanes | t : t, n.lanes = n.childLanes = 1073741824, n.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, n.updateQueue = null, ue(nr, Xe), Xe |= e, null;
    n.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = l !== null ? l.baseLanes : t, ue(nr, Xe), Xe |= r;
  }
  else l !== null ? (r = l.baseLanes | t, n.memoizedState = null) : r = t, ue(nr, Xe), Xe |= r;
  return ze(e, n, i, t), n.child;
}
function Jd(e, n) {
  var t = n.ref;
  (e === null && t !== null || e !== null && e.ref !== t) && (n.flags |= 512, n.flags |= 2097152);
}
function Ga(e, n, t, r, i) {
  var l = We(t) ? Ct : De.current;
  return l = cr(n, l), or(n, i), t = ru(e, n, t, r, l, i), r = iu(), e !== null && !He ? (n.updateQueue = e.updateQueue, n.flags &= -2053, e.lanes &= ~i, Un(e, n, i)) : (de && r && Ws(n), n.flags |= 1, ze(e, n, t, i), n.child);
}
function Bc(e, n, t, r, i) {
  if (We(t)) {
    var l = !0;
    Il(n);
  } else l = !1;
  if (or(n, i), n.stateNode === null) hl(e, n), Qd(n, t, r), Wa(n, t, r, i), r = !0;
  else if (e === null) {
    var o = n.stateNode, a = n.memoizedProps;
    o.props = a;
    var s = o.context, u = t.contextType;
    typeof u == "object" && u !== null ? u = cn(u) : (u = We(t) ? Ct : De.current, u = cr(n, u));
    var c = t.getDerivedStateFromProps, f = typeof c == "function" || typeof o.getSnapshotBeforeUpdate == "function";
    f || typeof o.UNSAFE_componentWillReceiveProps != "function" && typeof o.componentWillReceiveProps != "function" || (a !== r || s !== u) && Lc(n, o, r, u), Qn = !1;
    var d = n.memoizedState;
    o.state = d, Pl(n, r, o, i), s = n.memoizedState, a !== r || d !== s || Ve.current || Qn ? (typeof c == "function" && (Va(n, t, c, r), s = n.memoizedState), (a = Qn || Oc(n, t, a, r, d, s, u)) ? (f || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount()), typeof o.componentDidMount == "function" && (n.flags |= 4194308)) : (typeof o.componentDidMount == "function" && (n.flags |= 4194308), n.memoizedProps = r, n.memoizedState = s), o.props = r, o.state = s, o.context = u, r = a) : (typeof o.componentDidMount == "function" && (n.flags |= 4194308), r = !1);
  } else {
    o = n.stateNode, Td(e, n), a = n.memoizedProps, u = n.type === n.elementType ? a : hn(n.type, a), o.props = u, f = n.pendingProps, d = o.context, s = t.contextType, typeof s == "object" && s !== null ? s = cn(s) : (s = We(t) ? Ct : De.current, s = cr(n, s));
    var p = t.getDerivedStateFromProps;
    (c = typeof p == "function" || typeof o.getSnapshotBeforeUpdate == "function") || typeof o.UNSAFE_componentWillReceiveProps != "function" && typeof o.componentWillReceiveProps != "function" || (a !== f || d !== s) && Lc(n, o, r, s), Qn = !1, d = n.memoizedState, o.state = d, Pl(n, r, o, i);
    var g = n.memoizedState;
    a !== f || d !== g || Ve.current || Qn ? (typeof p == "function" && (Va(n, t, p, r), g = n.memoizedState), (u = Qn || Oc(n, t, u, r, d, g, s) || !1) ? (c || typeof o.UNSAFE_componentWillUpdate != "function" && typeof o.componentWillUpdate != "function" || (typeof o.componentWillUpdate == "function" && o.componentWillUpdate(r, g, s), typeof o.UNSAFE_componentWillUpdate == "function" && o.UNSAFE_componentWillUpdate(r, g, s)), typeof o.componentDidUpdate == "function" && (n.flags |= 4), typeof o.getSnapshotBeforeUpdate == "function" && (n.flags |= 1024)) : (typeof o.componentDidUpdate != "function" || a === e.memoizedProps && d === e.memoizedState || (n.flags |= 4), typeof o.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && d === e.memoizedState || (n.flags |= 1024), n.memoizedProps = r, n.memoizedState = g), o.props = r, o.state = g, o.context = s, r = u) : (typeof o.componentDidUpdate != "function" || a === e.memoizedProps && d === e.memoizedState || (n.flags |= 4), typeof o.getSnapshotBeforeUpdate != "function" || a === e.memoizedProps && d === e.memoizedState || (n.flags |= 1024), r = !1);
  }
  return Qa(e, n, t, r, l, i);
}
function Qa(e, n, t, r, i, l) {
  Jd(e, n);
  var o = (n.flags & 128) !== 0;
  if (!r && !o) return i && _c(n, t, !1), Un(e, n, l);
  r = n.stateNode, lk.current = n;
  var a = o && typeof t.getDerivedStateFromError != "function" ? null : r.render();
  return n.flags |= 1, e !== null && o ? (n.child = pr(n, e.child, null, l), n.child = pr(n, null, a, l)) : ze(e, n, a, l), n.memoizedState = r.state, i && _c(n, t, !0), n.child;
}
function eh(e) {
  var n = e.stateNode;
  n.pendingContext ? Sc(e, n.pendingContext, n.pendingContext !== n.context) : n.context && Sc(e, n.context, !1), Js(e, n.containerInfo);
}
function Uc(e, n, t, r, i) {
  return fr(), Gs(i), n.flags |= 256, ze(e, n, t, r), n.child;
}
var qa = { dehydrated: null, treeContext: null, retryLane: 0 };
function Ya(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function nh(e, n, t) {
  var r = n.pendingProps, i = he.current, l = !1, o = (n.flags & 128) !== 0, a;
  if ((a = o) || (a = e !== null && e.memoizedState === null ? !1 : (i & 2) !== 0), a ? (l = !0, n.flags &= -129) : (e === null || e.memoizedState !== null) && (i |= 1), ue(he, i & 1), e === null)
    return ja(n), e = n.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (n.mode & 1 ? e.data === "$!" ? n.lanes = 8 : n.lanes = 1073741824 : n.lanes = 1, null) : (o = r.children, e = r.fallback, l ? (r = n.mode, l = n.child, o = { mode: "hidden", children: o }, !(r & 1) && l !== null ? (l.childLanes = 0, l.pendingProps = o) : l = uo(o, r, 0, null), e = St(e, r, t, null), l.return = n, e.return = n, l.sibling = e, n.child = l, n.child.memoizedState = Ya(t), n.memoizedState = qa, e) : au(n, o));
  if (i = e.memoizedState, i !== null && (a = i.dehydrated, a !== null)) return ok(e, n, o, r, a, i, t);
  if (l) {
    l = r.fallback, o = n.mode, i = e.child, a = i.sibling;
    var s = { mode: "hidden", children: r.children };
    return !(o & 1) && n.child !== i ? (r = n.child, r.childLanes = 0, r.pendingProps = s, n.deletions = null) : (r = at(i, s), r.subtreeFlags = i.subtreeFlags & 14680064), a !== null ? l = at(a, l) : (l = St(l, o, t, null), l.flags |= 2), l.return = n, r.return = n, r.sibling = l, n.child = r, r = l, l = n.child, o = e.child.memoizedState, o = o === null ? Ya(t) : { baseLanes: o.baseLanes | t, cachePool: null, transitions: o.transitions }, l.memoizedState = o, l.childLanes = e.childLanes & ~t, n.memoizedState = qa, r;
  }
  return l = e.child, e = l.sibling, r = at(l, { mode: "visible", children: r.children }), !(n.mode & 1) && (r.lanes = t), r.return = n, r.sibling = null, e !== null && (t = n.deletions, t === null ? (n.deletions = [e], n.flags |= 16) : t.push(e)), n.child = r, n.memoizedState = null, r;
}
function au(e, n) {
  return n = uo({ mode: "visible", children: n }, e.mode, 0, null), n.return = e, e.child = n;
}
function Qi(e, n, t, r) {
  return r !== null && Gs(r), pr(n, e.child, null, t), e = au(n, n.pendingProps.children), e.flags |= 2, n.memoizedState = null, e;
}
function ok(e, n, t, r, i, l, o) {
  if (t)
    return n.flags & 256 ? (n.flags &= -257, r = Qo(Error(O(422))), Qi(e, n, o, r)) : n.memoizedState !== null ? (n.child = e.child, n.flags |= 128, null) : (l = r.fallback, i = n.mode, r = uo({ mode: "visible", children: r.children }, i, 0, null), l = St(l, i, o, null), l.flags |= 2, r.return = n, l.return = n, r.sibling = l, n.child = r, n.mode & 1 && pr(n, e.child, null, o), n.child.memoizedState = Ya(o), n.memoizedState = qa, l);
  if (!(n.mode & 1)) return Qi(e, n, o, null);
  if (i.data === "$!") {
    if (r = i.nextSibling && i.nextSibling.dataset, r) var a = r.dgst;
    return r = a, l = Error(O(419)), r = Qo(l, r, void 0), Qi(e, n, o, r);
  }
  if (a = (o & e.childLanes) !== 0, He || a) {
    if (r = Ce, r !== null) {
      switch (o & -o) {
        case 4:
          i = 2;
          break;
        case 16:
          i = 8;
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
          i = 32;
          break;
        case 536870912:
          i = 268435456;
          break;
        default:
          i = 0;
      }
      i = i & (r.suspendedLanes | o) ? 0 : i, i !== 0 && i !== l.retryLane && (l.retryLane = i, Bn(e, i), kn(r, e, i, -1));
    }
    return du(), r = Qo(Error(O(421))), Qi(e, n, o, r);
  }
  return i.data === "$?" ? (n.flags |= 128, n.child = e.child, n = vk.bind(null, e), i._reactRetry = n, null) : (e = l.treeContext, Ze = rt(i.nextSibling), Je = n, de = !0, mn = null, e !== null && (ln[on++] = Mn, ln[on++] = Pn, ln[on++] = Tt, Mn = e.id, Pn = e.overflow, Tt = n), n = au(n, r.children), n.flags |= 4096, n);
}
function $c(e, n, t) {
  e.lanes |= n;
  var r = e.alternate;
  r !== null && (r.lanes |= n), Ha(e.return, n, t);
}
function qo(e, n, t, r, i) {
  var l = e.memoizedState;
  l === null ? e.memoizedState = { isBackwards: n, rendering: null, renderingStartTime: 0, last: r, tail: t, tailMode: i } : (l.isBackwards = n, l.rendering = null, l.renderingStartTime = 0, l.last = r, l.tail = t, l.tailMode = i);
}
function th(e, n, t) {
  var r = n.pendingProps, i = r.revealOrder, l = r.tail;
  if (ze(e, n, r.children, t), r = he.current, r & 2) r = r & 1 | 2, n.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = n.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && $c(e, t, n);
      else if (e.tag === 19) $c(e, t, n);
      else if (e.child !== null) {
        e.child.return = e, e = e.child;
        continue;
      }
      if (e === n) break e;
      for (; e.sibling === null; ) {
        if (e.return === null || e.return === n) break e;
        e = e.return;
      }
      e.sibling.return = e.return, e = e.sibling;
    }
    r &= 1;
  }
  if (ue(he, r), !(n.mode & 1)) n.memoizedState = null;
  else switch (i) {
    case "forwards":
      for (t = n.child, i = null; t !== null; ) e = t.alternate, e !== null && Dl(e) === null && (i = t), t = t.sibling;
      t = i, t === null ? (i = n.child, n.child = null) : (i = t.sibling, t.sibling = null), qo(n, !1, i, t, l);
      break;
    case "backwards":
      for (t = null, i = n.child, n.child = null; i !== null; ) {
        if (e = i.alternate, e !== null && Dl(e) === null) {
          n.child = i;
          break;
        }
        e = i.sibling, i.sibling = t, t = i, i = e;
      }
      qo(n, !0, t, null, l);
      break;
    case "together":
      qo(n, !1, null, null, void 0);
      break;
    default:
      n.memoizedState = null;
  }
  return n.child;
}
function hl(e, n) {
  !(n.mode & 1) && e !== null && (e.alternate = null, n.alternate = null, n.flags |= 2);
}
function Un(e, n, t) {
  if (e !== null && (n.dependencies = e.dependencies), At |= n.lanes, !(t & n.childLanes)) return null;
  if (e !== null && n.child !== e.child) throw Error(O(153));
  if (n.child !== null) {
    for (e = n.child, t = at(e, e.pendingProps), n.child = t, t.return = n; e.sibling !== null; ) e = e.sibling, t = t.sibling = at(e, e.pendingProps), t.return = n;
    t.sibling = null;
  }
  return n.child;
}
function ak(e, n, t) {
  switch (n.tag) {
    case 3:
      eh(n), fr();
      break;
    case 5:
      Nd(n);
      break;
    case 1:
      We(n.type) && Il(n);
      break;
    case 4:
      Js(n, n.stateNode.containerInfo);
      break;
    case 10:
      var r = n.type._context, i = n.memoizedProps.value;
      ue(Ll, r._currentValue), r._currentValue = i;
      break;
    case 13:
      if (r = n.memoizedState, r !== null)
        return r.dehydrated !== null ? (ue(he, he.current & 1), n.flags |= 128, null) : t & n.child.childLanes ? nh(e, n, t) : (ue(he, he.current & 1), e = Un(e, n, t), e !== null ? e.sibling : null);
      ue(he, he.current & 1);
      break;
    case 19:
      if (r = (t & n.childLanes) !== 0, e.flags & 128) {
        if (r) return th(e, n, t);
        n.flags |= 128;
      }
      if (i = n.memoizedState, i !== null && (i.rendering = null, i.tail = null, i.lastEffect = null), ue(he, he.current), r) break;
      return null;
    case 22:
    case 23:
      return n.lanes = 0, Zd(e, n, t);
  }
  return Un(e, n, t);
}
var rh, Xa, ih, lh;
rh = function(e, n) {
  for (var t = n.child; t !== null; ) {
    if (t.tag === 5 || t.tag === 6) e.appendChild(t.stateNode);
    else if (t.tag !== 4 && t.child !== null) {
      t.child.return = t, t = t.child;
      continue;
    }
    if (t === n) break;
    for (; t.sibling === null; ) {
      if (t.return === null || t.return === n) return;
      t = t.return;
    }
    t.sibling.return = t.return, t = t.sibling;
  }
};
Xa = function() {
};
ih = function(e, n, t, r) {
  var i = e.memoizedProps;
  if (i !== r) {
    e = n.stateNode, xt(Nn.current);
    var l = null;
    switch (t) {
      case "input":
        i = va(e, i), r = va(e, r), l = [];
        break;
      case "select":
        i = me({}, i, { value: void 0 }), r = me({}, r, { value: void 0 }), l = [];
        break;
      case "textarea":
        i = Ea(e, i), r = Ea(e, r), l = [];
        break;
      default:
        typeof i.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Nl);
    }
    _a(t, r);
    var o;
    t = null;
    for (u in i) if (!r.hasOwnProperty(u) && i.hasOwnProperty(u) && i[u] != null) if (u === "style") {
      var a = i[u];
      for (o in a) a.hasOwnProperty(o) && (t || (t = {}), t[o] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (ti.hasOwnProperty(u) ? l || (l = []) : (l = l || []).push(u, null));
    for (u in r) {
      var s = r[u];
      if (a = i != null ? i[u] : void 0, r.hasOwnProperty(u) && s !== a && (s != null || a != null)) if (u === "style") if (a) {
        for (o in a) !a.hasOwnProperty(o) || s && s.hasOwnProperty(o) || (t || (t = {}), t[o] = "");
        for (o in s) s.hasOwnProperty(o) && a[o] !== s[o] && (t || (t = {}), t[o] = s[o]);
      } else t || (l || (l = []), l.push(
        u,
        t
      )), t = s;
      else u === "dangerouslySetInnerHTML" ? (s = s ? s.__html : void 0, a = a ? a.__html : void 0, s != null && a !== s && (l = l || []).push(u, s)) : u === "children" ? typeof s != "string" && typeof s != "number" || (l = l || []).push(u, "" + s) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (ti.hasOwnProperty(u) ? (s != null && u === "onScroll" && ce("scroll", e), l || a === s || (l = [])) : (l = l || []).push(u, s));
    }
    t && (l = l || []).push("style", t);
    var u = l;
    (n.updateQueue = u) && (n.flags |= 4);
  }
};
lh = function(e, n, t, r) {
  t !== r && (n.flags |= 4);
};
function Mr(e, n) {
  if (!de) switch (e.tailMode) {
    case "hidden":
      n = e.tail;
      for (var t = null; n !== null; ) n.alternate !== null && (t = n), n = n.sibling;
      t === null ? e.tail = null : t.sibling = null;
      break;
    case "collapsed":
      t = e.tail;
      for (var r = null; t !== null; ) t.alternate !== null && (r = t), t = t.sibling;
      r === null ? n || e.tail === null ? e.tail = null : e.tail.sibling = null : r.sibling = null;
  }
}
function Me(e) {
  var n = e.alternate !== null && e.alternate.child === e.child, t = 0, r = 0;
  if (n) for (var i = e.child; i !== null; ) t |= i.lanes | i.childLanes, r |= i.subtreeFlags & 14680064, r |= i.flags & 14680064, i.return = e, i = i.sibling;
  else for (i = e.child; i !== null; ) t |= i.lanes | i.childLanes, r |= i.subtreeFlags, r |= i.flags, i.return = e, i = i.sibling;
  return e.subtreeFlags |= r, e.childLanes = t, n;
}
function sk(e, n, t) {
  var r = n.pendingProps;
  switch (Ks(n), n.tag) {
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
      return Me(n), null;
    case 1:
      return We(n.type) && Al(), Me(n), null;
    case 3:
      return r = n.stateNode, dr(), fe(Ve), fe(De), nu(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Ki(n) ? n.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(n.flags & 256) || (n.flags |= 1024, mn !== null && (ls(mn), mn = null))), Xa(e, n), Me(n), null;
    case 5:
      eu(n);
      var i = xt(hi.current);
      if (t = n.type, e !== null && n.stateNode != null) ih(e, n, t, r, i), e.ref !== n.ref && (n.flags |= 512, n.flags |= 2097152);
      else {
        if (!r) {
          if (n.stateNode === null) throw Error(O(166));
          return Me(n), null;
        }
        if (e = xt(Nn.current), Ki(n)) {
          r = n.stateNode, t = n.type;
          var l = n.memoizedProps;
          switch (r[Cn] = n, r[pi] = l, e = (n.mode & 1) !== 0, t) {
            case "dialog":
              ce("cancel", r), ce("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              ce("load", r);
              break;
            case "video":
            case "audio":
              for (i = 0; i < jr.length; i++) ce(jr[i], r);
              break;
            case "source":
              ce("error", r);
              break;
            case "img":
            case "image":
            case "link":
              ce(
                "error",
                r
              ), ce("load", r);
              break;
            case "details":
              ce("toggle", r);
              break;
            case "input":
              Yu(r, l), ce("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!l.multiple }, ce("invalid", r);
              break;
            case "textarea":
              Zu(r, l), ce("invalid", r);
          }
          _a(t, l), i = null;
          for (var o in l) if (l.hasOwnProperty(o)) {
            var a = l[o];
            o === "children" ? typeof a == "string" ? r.textContent !== a && (l.suppressHydrationWarning !== !0 && Wi(r.textContent, a, e), i = ["children", a]) : typeof a == "number" && r.textContent !== "" + a && (l.suppressHydrationWarning !== !0 && Wi(
              r.textContent,
              a,
              e
            ), i = ["children", "" + a]) : ti.hasOwnProperty(o) && a != null && o === "onScroll" && ce("scroll", r);
          }
          switch (t) {
            case "input":
              zi(r), Xu(r, l, !0);
              break;
            case "textarea":
              zi(r), Ju(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof l.onClick == "function" && (r.onclick = Nl);
          }
          r = i, n.updateQueue = r, r !== null && (n.flags |= 4);
        } else {
          o = i.nodeType === 9 ? i : i.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = Lp(t)), e === "http://www.w3.org/1999/xhtml" ? t === "script" ? (e = o.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = o.createElement(t, { is: r.is }) : (e = o.createElement(t), t === "select" && (o = e, r.multiple ? o.multiple = !0 : r.size && (o.size = r.size))) : e = o.createElementNS(e, t), e[Cn] = n, e[pi] = r, rh(e, n, !1, !1), n.stateNode = e;
          e: {
            switch (o = ba(t, r), t) {
              case "dialog":
                ce("cancel", e), ce("close", e), i = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                ce("load", e), i = r;
                break;
              case "video":
              case "audio":
                for (i = 0; i < jr.length; i++) ce(jr[i], e);
                i = r;
                break;
              case "source":
                ce("error", e), i = r;
                break;
              case "img":
              case "image":
              case "link":
                ce(
                  "error",
                  e
                ), ce("load", e), i = r;
                break;
              case "details":
                ce("toggle", e), i = r;
                break;
              case "input":
                Yu(e, r), i = va(e, r), ce("invalid", e);
                break;
              case "option":
                i = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, i = me({}, r, { value: void 0 }), ce("invalid", e);
                break;
              case "textarea":
                Zu(e, r), i = Ea(e, r), ce("invalid", e);
                break;
              default:
                i = r;
            }
            _a(t, i), a = i;
            for (l in a) if (a.hasOwnProperty(l)) {
              var s = a[l];
              l === "style" ? Dp(e, s) : l === "dangerouslySetInnerHTML" ? (s = s ? s.__html : void 0, s != null && Mp(e, s)) : l === "children" ? typeof s == "string" ? (t !== "textarea" || s !== "") && ri(e, s) : typeof s == "number" && ri(e, "" + s) : l !== "suppressContentEditableWarning" && l !== "suppressHydrationWarning" && l !== "autoFocus" && (ti.hasOwnProperty(l) ? s != null && l === "onScroll" && ce("scroll", e) : s != null && Rs(e, l, s, o));
            }
            switch (t) {
              case "input":
                zi(e), Xu(e, r, !1);
                break;
              case "textarea":
                zi(e), Ju(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + st(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, l = r.value, l != null ? tr(e, !!r.multiple, l, !1) : r.defaultValue != null && tr(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof i.onClick == "function" && (e.onclick = Nl);
            }
            switch (t) {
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
          r && (n.flags |= 4);
        }
        n.ref !== null && (n.flags |= 512, n.flags |= 2097152);
      }
      return Me(n), null;
    case 6:
      if (e && n.stateNode != null) lh(e, n, e.memoizedProps, r);
      else {
        if (typeof r != "string" && n.stateNode === null) throw Error(O(166));
        if (t = xt(hi.current), xt(Nn.current), Ki(n)) {
          if (r = n.stateNode, t = n.memoizedProps, r[Cn] = n, (l = r.nodeValue !== t) && (e = Je, e !== null)) switch (e.tag) {
            case 3:
              Wi(r.nodeValue, t, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && Wi(r.nodeValue, t, (e.mode & 1) !== 0);
          }
          l && (n.flags |= 4);
        } else r = (t.nodeType === 9 ? t : t.ownerDocument).createTextNode(r), r[Cn] = n, n.stateNode = r;
      }
      return Me(n), null;
    case 13:
      if (fe(he), r = n.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (de && Ze !== null && n.mode & 1 && !(n.flags & 128)) Sd(), fr(), n.flags |= 98560, l = !1;
        else if (l = Ki(n), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!l) throw Error(O(318));
            if (l = n.memoizedState, l = l !== null ? l.dehydrated : null, !l) throw Error(O(317));
            l[Cn] = n;
          } else fr(), !(n.flags & 128) && (n.memoizedState = null), n.flags |= 4;
          Me(n), l = !1;
        } else mn !== null && (ls(mn), mn = null), l = !0;
        if (!l) return n.flags & 65536 ? n : null;
      }
      return n.flags & 128 ? (n.lanes = t, n) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (n.child.flags |= 8192, n.mode & 1 && (e === null || he.current & 1 ? _e === 0 && (_e = 3) : du())), n.updateQueue !== null && (n.flags |= 4), Me(n), null);
    case 4:
      return dr(), Xa(e, n), e === null && ci(n.stateNode.containerInfo), Me(n), null;
    case 10:
      return Ys(n.type._context), Me(n), null;
    case 17:
      return We(n.type) && Al(), Me(n), null;
    case 19:
      if (fe(he), l = n.memoizedState, l === null) return Me(n), null;
      if (r = (n.flags & 128) !== 0, o = l.rendering, o === null) if (r) Mr(l, !1);
      else {
        if (_e !== 0 || e !== null && e.flags & 128) for (e = n.child; e !== null; ) {
          if (o = Dl(e), o !== null) {
            for (n.flags |= 128, Mr(l, !1), r = o.updateQueue, r !== null && (n.updateQueue = r, n.flags |= 4), n.subtreeFlags = 0, r = t, t = n.child; t !== null; ) l = t, e = r, l.flags &= 14680066, o = l.alternate, o === null ? (l.childLanes = 0, l.lanes = e, l.child = null, l.subtreeFlags = 0, l.memoizedProps = null, l.memoizedState = null, l.updateQueue = null, l.dependencies = null, l.stateNode = null) : (l.childLanes = o.childLanes, l.lanes = o.lanes, l.child = o.child, l.subtreeFlags = 0, l.deletions = null, l.memoizedProps = o.memoizedProps, l.memoizedState = o.memoizedState, l.updateQueue = o.updateQueue, l.type = o.type, e = o.dependencies, l.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), t = t.sibling;
            return ue(he, he.current & 1 | 2), n.child;
          }
          e = e.sibling;
        }
        l.tail !== null && ve() > gr && (n.flags |= 128, r = !0, Mr(l, !1), n.lanes = 4194304);
      }
      else {
        if (!r) if (e = Dl(o), e !== null) {
          if (n.flags |= 128, r = !0, t = e.updateQueue, t !== null && (n.updateQueue = t, n.flags |= 4), Mr(l, !0), l.tail === null && l.tailMode === "hidden" && !o.alternate && !de) return Me(n), null;
        } else 2 * ve() - l.renderingStartTime > gr && t !== 1073741824 && (n.flags |= 128, r = !0, Mr(l, !1), n.lanes = 4194304);
        l.isBackwards ? (o.sibling = n.child, n.child = o) : (t = l.last, t !== null ? t.sibling = o : n.child = o, l.last = o);
      }
      return l.tail !== null ? (n = l.tail, l.rendering = n, l.tail = n.sibling, l.renderingStartTime = ve(), n.sibling = null, t = he.current, ue(he, r ? t & 1 | 2 : t & 1), n) : (Me(n), null);
    case 22:
    case 23:
      return pu(), r = n.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (n.flags |= 8192), r && n.mode & 1 ? Xe & 1073741824 && (Me(n), n.subtreeFlags & 6 && (n.flags |= 8192)) : Me(n), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(O(156, n.tag));
}
function uk(e, n) {
  switch (Ks(n), n.tag) {
    case 1:
      return We(n.type) && Al(), e = n.flags, e & 65536 ? (n.flags = e & -65537 | 128, n) : null;
    case 3:
      return dr(), fe(Ve), fe(De), nu(), e = n.flags, e & 65536 && !(e & 128) ? (n.flags = e & -65537 | 128, n) : null;
    case 5:
      return eu(n), null;
    case 13:
      if (fe(he), e = n.memoizedState, e !== null && e.dehydrated !== null) {
        if (n.alternate === null) throw Error(O(340));
        fr();
      }
      return e = n.flags, e & 65536 ? (n.flags = e & -65537 | 128, n) : null;
    case 19:
      return fe(he), null;
    case 4:
      return dr(), null;
    case 10:
      return Ys(n.type._context), null;
    case 22:
    case 23:
      return pu(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var qi = !1, Pe = !1, ck = typeof WeakSet == "function" ? WeakSet : Set, B = null;
function er(e, n) {
  var t = e.ref;
  if (t !== null) if (typeof t == "function") try {
    t(null);
  } catch (r) {
    ye(e, n, r);
  }
  else t.current = null;
}
function Za(e, n, t) {
  try {
    t();
  } catch (r) {
    ye(e, n, r);
  }
}
var jc = !1;
function fk(e, n) {
  if (Pa = bl, e = cd(), Vs(e)) {
    if ("selectionStart" in e) var t = { start: e.selectionStart, end: e.selectionEnd };
    else e: {
      t = (t = e.ownerDocument) && t.defaultView || window;
      var r = t.getSelection && t.getSelection();
      if (r && r.rangeCount !== 0) {
        t = r.anchorNode;
        var i = r.anchorOffset, l = r.focusNode;
        r = r.focusOffset;
        try {
          t.nodeType, l.nodeType;
        } catch {
          t = null;
          break e;
        }
        var o = 0, a = -1, s = -1, u = 0, c = 0, f = e, d = null;
        n: for (; ; ) {
          for (var p; f !== t || i !== 0 && f.nodeType !== 3 || (a = o + i), f !== l || r !== 0 && f.nodeType !== 3 || (s = o + r), f.nodeType === 3 && (o += f.nodeValue.length), (p = f.firstChild) !== null; )
            d = f, f = p;
          for (; ; ) {
            if (f === e) break n;
            if (d === t && ++u === i && (a = o), d === l && ++c === r && (s = o), (p = f.nextSibling) !== null) break;
            f = d, d = f.parentNode;
          }
          f = p;
        }
        t = a === -1 || s === -1 ? null : { start: a, end: s };
      } else t = null;
    }
    t = t || { start: 0, end: 0 };
  } else t = null;
  for (Da = { focusedElem: e, selectionRange: t }, bl = !1, B = n; B !== null; ) if (n = B, e = n.child, (n.subtreeFlags & 1028) !== 0 && e !== null) e.return = n, B = e;
  else for (; B !== null; ) {
    n = B;
    try {
      var g = n.alternate;
      if (n.flags & 1024) switch (n.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (g !== null) {
            var v = g.memoizedProps, b = g.memoizedState, h = n.stateNode, m = h.getSnapshotBeforeUpdate(n.elementType === n.type ? v : hn(n.type, v), b);
            h.__reactInternalSnapshotBeforeUpdate = m;
          }
          break;
        case 3:
          var y = n.stateNode.containerInfo;
          y.nodeType === 1 ? y.textContent = "" : y.nodeType === 9 && y.documentElement && y.removeChild(y.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(O(163));
      }
    } catch (S) {
      ye(n, n.return, S);
    }
    if (e = n.sibling, e !== null) {
      e.return = n.return, B = e;
      break;
    }
    B = n.return;
  }
  return g = jc, jc = !1, g;
}
function qr(e, n, t) {
  var r = n.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var i = r = r.next;
    do {
      if ((i.tag & e) === e) {
        var l = i.destroy;
        i.destroy = void 0, l !== void 0 && Za(n, t, l);
      }
      i = i.next;
    } while (i !== r);
  }
}
function ao(e, n) {
  if (n = n.updateQueue, n = n !== null ? n.lastEffect : null, n !== null) {
    var t = n = n.next;
    do {
      if ((t.tag & e) === e) {
        var r = t.create;
        t.destroy = r();
      }
      t = t.next;
    } while (t !== n);
  }
}
function Ja(e) {
  var n = e.ref;
  if (n !== null) {
    var t = e.stateNode;
    switch (e.tag) {
      case 5:
        e = t;
        break;
      default:
        e = t;
    }
    typeof n == "function" ? n(e) : n.current = e;
  }
}
function oh(e) {
  var n = e.alternate;
  n !== null && (e.alternate = null, oh(n)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (n = e.stateNode, n !== null && (delete n[Cn], delete n[pi], delete n[Ba], delete n[Gy], delete n[Qy])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function ah(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function Hc(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || ah(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function es(e, n, t) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, n ? t.nodeType === 8 ? t.parentNode.insertBefore(e, n) : t.insertBefore(e, n) : (t.nodeType === 8 ? (n = t.parentNode, n.insertBefore(e, t)) : (n = t, n.appendChild(e)), t = t._reactRootContainer, t != null || n.onclick !== null || (n.onclick = Nl));
  else if (r !== 4 && (e = e.child, e !== null)) for (es(e, n, t), e = e.sibling; e !== null; ) es(e, n, t), e = e.sibling;
}
function ns(e, n, t) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, n ? t.insertBefore(e, n) : t.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (ns(e, n, t), e = e.sibling; e !== null; ) ns(e, n, t), e = e.sibling;
}
var Te = null, gn = !1;
function Wn(e, n, t) {
  for (t = t.child; t !== null; ) sh(e, n, t), t = t.sibling;
}
function sh(e, n, t) {
  if (Tn && typeof Tn.onCommitFiberUnmount == "function") try {
    Tn.onCommitFiberUnmount(Jl, t);
  } catch {
  }
  switch (t.tag) {
    case 5:
      Pe || er(t, n);
    case 6:
      var r = Te, i = gn;
      Te = null, Wn(e, n, t), Te = r, gn = i, Te !== null && (gn ? (e = Te, t = t.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(t) : e.removeChild(t)) : Te.removeChild(t.stateNode));
      break;
    case 18:
      Te !== null && (gn ? (e = Te, t = t.stateNode, e.nodeType === 8 ? jo(e.parentNode, t) : e.nodeType === 1 && jo(e, t), ai(e)) : jo(Te, t.stateNode));
      break;
    case 4:
      r = Te, i = gn, Te = t.stateNode.containerInfo, gn = !0, Wn(e, n, t), Te = r, gn = i;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Pe && (r = t.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        i = r = r.next;
        do {
          var l = i, o = l.destroy;
          l = l.tag, o !== void 0 && (l & 2 || l & 4) && Za(t, n, o), i = i.next;
        } while (i !== r);
      }
      Wn(e, n, t);
      break;
    case 1:
      if (!Pe && (er(t, n), r = t.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = t.memoizedProps, r.state = t.memoizedState, r.componentWillUnmount();
      } catch (a) {
        ye(t, n, a);
      }
      Wn(e, n, t);
      break;
    case 21:
      Wn(e, n, t);
      break;
    case 22:
      t.mode & 1 ? (Pe = (r = Pe) || t.memoizedState !== null, Wn(e, n, t), Pe = r) : Wn(e, n, t);
      break;
    default:
      Wn(e, n, t);
  }
}
function Vc(e) {
  var n = e.updateQueue;
  if (n !== null) {
    e.updateQueue = null;
    var t = e.stateNode;
    t === null && (t = e.stateNode = new ck()), n.forEach(function(r) {
      var i = wk.bind(null, e, r);
      t.has(r) || (t.add(r), r.then(i, i));
    });
  }
}
function dn(e, n) {
  var t = n.deletions;
  if (t !== null) for (var r = 0; r < t.length; r++) {
    var i = t[r];
    try {
      var l = e, o = n, a = o;
      e: for (; a !== null; ) {
        switch (a.tag) {
          case 5:
            Te = a.stateNode, gn = !1;
            break e;
          case 3:
            Te = a.stateNode.containerInfo, gn = !0;
            break e;
          case 4:
            Te = a.stateNode.containerInfo, gn = !0;
            break e;
        }
        a = a.return;
      }
      if (Te === null) throw Error(O(160));
      sh(l, o, i), Te = null, gn = !1;
      var s = i.alternate;
      s !== null && (s.return = null), i.return = null;
    } catch (u) {
      ye(i, n, u);
    }
  }
  if (n.subtreeFlags & 12854) for (n = n.child; n !== null; ) uh(n, e), n = n.sibling;
}
function uh(e, n) {
  var t = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (dn(n, e), Sn(e), r & 4) {
        try {
          qr(3, e, e.return), ao(3, e);
        } catch (v) {
          ye(e, e.return, v);
        }
        try {
          qr(5, e, e.return);
        } catch (v) {
          ye(e, e.return, v);
        }
      }
      break;
    case 1:
      dn(n, e), Sn(e), r & 512 && t !== null && er(t, t.return);
      break;
    case 5:
      if (dn(n, e), Sn(e), r & 512 && t !== null && er(t, t.return), e.flags & 32) {
        var i = e.stateNode;
        try {
          ri(i, "");
        } catch (v) {
          ye(e, e.return, v);
        }
      }
      if (r & 4 && (i = e.stateNode, i != null)) {
        var l = e.memoizedProps, o = t !== null ? t.memoizedProps : l, a = e.type, s = e.updateQueue;
        if (e.updateQueue = null, s !== null) try {
          a === "input" && l.type === "radio" && l.name != null && Rp(i, l), ba(a, o);
          var u = ba(a, l);
          for (o = 0; o < s.length; o += 2) {
            var c = s[o], f = s[o + 1];
            c === "style" ? Dp(i, f) : c === "dangerouslySetInnerHTML" ? Mp(i, f) : c === "children" ? ri(i, f) : Rs(i, c, f, u);
          }
          switch (a) {
            case "input":
              wa(i, l);
              break;
            case "textarea":
              Op(i, l);
              break;
            case "select":
              var d = i._wrapperState.wasMultiple;
              i._wrapperState.wasMultiple = !!l.multiple;
              var p = l.value;
              p != null ? tr(i, !!l.multiple, p, !1) : d !== !!l.multiple && (l.defaultValue != null ? tr(
                i,
                !!l.multiple,
                l.defaultValue,
                !0
              ) : tr(i, !!l.multiple, l.multiple ? [] : "", !1));
          }
          i[pi] = l;
        } catch (v) {
          ye(e, e.return, v);
        }
      }
      break;
    case 6:
      if (dn(n, e), Sn(e), r & 4) {
        if (e.stateNode === null) throw Error(O(162));
        i = e.stateNode, l = e.memoizedProps;
        try {
          i.nodeValue = l;
        } catch (v) {
          ye(e, e.return, v);
        }
      }
      break;
    case 3:
      if (dn(n, e), Sn(e), r & 4 && t !== null && t.memoizedState.isDehydrated) try {
        ai(n.containerInfo);
      } catch (v) {
        ye(e, e.return, v);
      }
      break;
    case 4:
      dn(n, e), Sn(e);
      break;
    case 13:
      dn(n, e), Sn(e), i = e.child, i.flags & 8192 && (l = i.memoizedState !== null, i.stateNode.isHidden = l, !l || i.alternate !== null && i.alternate.memoizedState !== null || (cu = ve())), r & 4 && Vc(e);
      break;
    case 22:
      if (c = t !== null && t.memoizedState !== null, e.mode & 1 ? (Pe = (u = Pe) || c, dn(n, e), Pe = u) : dn(n, e), Sn(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !c && e.mode & 1) for (B = e, c = e.child; c !== null; ) {
          for (f = B = c; B !== null; ) {
            switch (d = B, p = d.child, d.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                qr(4, d, d.return);
                break;
              case 1:
                er(d, d.return);
                var g = d.stateNode;
                if (typeof g.componentWillUnmount == "function") {
                  r = d, t = d.return;
                  try {
                    n = r, g.props = n.memoizedProps, g.state = n.memoizedState, g.componentWillUnmount();
                  } catch (v) {
                    ye(r, t, v);
                  }
                }
                break;
              case 5:
                er(d, d.return);
                break;
              case 22:
                if (d.memoizedState !== null) {
                  Kc(f);
                  continue;
                }
            }
            p !== null ? (p.return = d, B = p) : Kc(f);
          }
          c = c.sibling;
        }
        e: for (c = null, f = e; ; ) {
          if (f.tag === 5) {
            if (c === null) {
              c = f;
              try {
                i = f.stateNode, u ? (l = i.style, typeof l.setProperty == "function" ? l.setProperty("display", "none", "important") : l.display = "none") : (a = f.stateNode, s = f.memoizedProps.style, o = s != null && s.hasOwnProperty("display") ? s.display : null, a.style.display = Pp("display", o));
              } catch (v) {
                ye(e, e.return, v);
              }
            }
          } else if (f.tag === 6) {
            if (c === null) try {
              f.stateNode.nodeValue = u ? "" : f.memoizedProps;
            } catch (v) {
              ye(e, e.return, v);
            }
          } else if ((f.tag !== 22 && f.tag !== 23 || f.memoizedState === null || f === e) && f.child !== null) {
            f.child.return = f, f = f.child;
            continue;
          }
          if (f === e) break e;
          for (; f.sibling === null; ) {
            if (f.return === null || f.return === e) break e;
            c === f && (c = null), f = f.return;
          }
          c === f && (c = null), f.sibling.return = f.return, f = f.sibling;
        }
      }
      break;
    case 19:
      dn(n, e), Sn(e), r & 4 && Vc(e);
      break;
    case 21:
      break;
    default:
      dn(
        n,
        e
      ), Sn(e);
  }
}
function Sn(e) {
  var n = e.flags;
  if (n & 2) {
    try {
      e: {
        for (var t = e.return; t !== null; ) {
          if (ah(t)) {
            var r = t;
            break e;
          }
          t = t.return;
        }
        throw Error(O(160));
      }
      switch (r.tag) {
        case 5:
          var i = r.stateNode;
          r.flags & 32 && (ri(i, ""), r.flags &= -33);
          var l = Hc(e);
          ns(e, l, i);
          break;
        case 3:
        case 4:
          var o = r.stateNode.containerInfo, a = Hc(e);
          es(e, a, o);
          break;
        default:
          throw Error(O(161));
      }
    } catch (s) {
      ye(e, e.return, s);
    }
    e.flags &= -3;
  }
  n & 4096 && (e.flags &= -4097);
}
function pk(e, n, t) {
  B = e, ch(e);
}
function ch(e, n, t) {
  for (var r = (e.mode & 1) !== 0; B !== null; ) {
    var i = B, l = i.child;
    if (i.tag === 22 && r) {
      var o = i.memoizedState !== null || qi;
      if (!o) {
        var a = i.alternate, s = a !== null && a.memoizedState !== null || Pe;
        a = qi;
        var u = Pe;
        if (qi = o, (Pe = s) && !u) for (B = i; B !== null; ) o = B, s = o.child, o.tag === 22 && o.memoizedState !== null ? Gc(i) : s !== null ? (s.return = o, B = s) : Gc(i);
        for (; l !== null; ) B = l, ch(l), l = l.sibling;
        B = i, qi = a, Pe = u;
      }
      Wc(e);
    } else i.subtreeFlags & 8772 && l !== null ? (l.return = i, B = l) : Wc(e);
  }
}
function Wc(e) {
  for (; B !== null; ) {
    var n = B;
    if (n.flags & 8772) {
      var t = n.alternate;
      try {
        if (n.flags & 8772) switch (n.tag) {
          case 0:
          case 11:
          case 15:
            Pe || ao(5, n);
            break;
          case 1:
            var r = n.stateNode;
            if (n.flags & 4 && !Pe) if (t === null) r.componentDidMount();
            else {
              var i = n.elementType === n.type ? t.memoizedProps : hn(n.type, t.memoizedProps);
              r.componentDidUpdate(i, t.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var l = n.updateQueue;
            l !== null && Ac(n, l, r);
            break;
          case 3:
            var o = n.updateQueue;
            if (o !== null) {
              if (t = null, n.child !== null) switch (n.child.tag) {
                case 5:
                  t = n.child.stateNode;
                  break;
                case 1:
                  t = n.child.stateNode;
              }
              Ac(n, o, t);
            }
            break;
          case 5:
            var a = n.stateNode;
            if (t === null && n.flags & 4) {
              t = a;
              var s = n.memoizedProps;
              switch (n.type) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  s.autoFocus && t.focus();
                  break;
                case "img":
                  s.src && (t.src = s.src);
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
            if (n.memoizedState === null) {
              var u = n.alternate;
              if (u !== null) {
                var c = u.memoizedState;
                if (c !== null) {
                  var f = c.dehydrated;
                  f !== null && ai(f);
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
            throw Error(O(163));
        }
        Pe || n.flags & 512 && Ja(n);
      } catch (d) {
        ye(n, n.return, d);
      }
    }
    if (n === e) {
      B = null;
      break;
    }
    if (t = n.sibling, t !== null) {
      t.return = n.return, B = t;
      break;
    }
    B = n.return;
  }
}
function Kc(e) {
  for (; B !== null; ) {
    var n = B;
    if (n === e) {
      B = null;
      break;
    }
    var t = n.sibling;
    if (t !== null) {
      t.return = n.return, B = t;
      break;
    }
    B = n.return;
  }
}
function Gc(e) {
  for (; B !== null; ) {
    var n = B;
    try {
      switch (n.tag) {
        case 0:
        case 11:
        case 15:
          var t = n.return;
          try {
            ao(4, n);
          } catch (s) {
            ye(n, t, s);
          }
          break;
        case 1:
          var r = n.stateNode;
          if (typeof r.componentDidMount == "function") {
            var i = n.return;
            try {
              r.componentDidMount();
            } catch (s) {
              ye(n, i, s);
            }
          }
          var l = n.return;
          try {
            Ja(n);
          } catch (s) {
            ye(n, l, s);
          }
          break;
        case 5:
          var o = n.return;
          try {
            Ja(n);
          } catch (s) {
            ye(n, o, s);
          }
      }
    } catch (s) {
      ye(n, n.return, s);
    }
    if (n === e) {
      B = null;
      break;
    }
    var a = n.sibling;
    if (a !== null) {
      a.return = n.return, B = a;
      break;
    }
    B = n.return;
  }
}
var dk = Math.ceil, Bl = $n.ReactCurrentDispatcher, su = $n.ReactCurrentOwner, un = $n.ReactCurrentBatchConfig, ne = 0, Ce = null, Ee = null, Ie = 0, Xe = 0, nr = pt(0), _e = 0, ki = null, At = 0, so = 0, uu = 0, Yr = null, je = null, cu = 0, gr = 1 / 0, On = null, Ul = !1, ts = null, lt = null, Yi = !1, Zn = null, $l = 0, Xr = 0, rs = null, gl = -1, ml = 0;
function Fe() {
  return ne & 6 ? ve() : gl !== -1 ? gl : gl = ve();
}
function ot(e) {
  return e.mode & 1 ? ne & 2 && Ie !== 0 ? Ie & -Ie : Yy.transition !== null ? (ml === 0 && (ml = Qp()), ml) : (e = le, e !== 0 || (e = window.event, e = e === void 0 ? 16 : nd(e.type)), e) : 1;
}
function kn(e, n, t, r) {
  if (50 < Xr) throw Xr = 0, rs = null, Error(O(185));
  Si(e, t, r), (!(ne & 2) || e !== Ce) && (e === Ce && (!(ne & 2) && (so |= t), _e === 4 && Yn(e, Ie)), Ke(e, r), t === 1 && ne === 0 && !(n.mode & 1) && (gr = ve() + 500, io && dt()));
}
function Ke(e, n) {
  var t = e.callbackNode;
  Ym(e, n);
  var r = _l(e, e === Ce ? Ie : 0);
  if (r === 0) t !== null && tc(t), e.callbackNode = null, e.callbackPriority = 0;
  else if (n = r & -r, e.callbackPriority !== n) {
    if (t != null && tc(t), n === 1) e.tag === 0 ? qy(Qc.bind(null, e)) : wd(Qc.bind(null, e)), Wy(function() {
      !(ne & 6) && dt();
    }), t = null;
    else {
      switch (qp(r)) {
        case 1:
          t = Ds;
          break;
        case 4:
          t = Kp;
          break;
        case 16:
          t = Sl;
          break;
        case 536870912:
          t = Gp;
          break;
        default:
          t = Sl;
      }
      t = kh(t, fh.bind(null, e));
    }
    e.callbackPriority = n, e.callbackNode = t;
  }
}
function fh(e, n) {
  if (gl = -1, ml = 0, ne & 6) throw Error(O(327));
  var t = e.callbackNode;
  if (ar() && e.callbackNode !== t) return null;
  var r = _l(e, e === Ce ? Ie : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || n) n = jl(e, r);
  else {
    n = r;
    var i = ne;
    ne |= 2;
    var l = dh();
    (Ce !== e || Ie !== n) && (On = null, gr = ve() + 500, Et(e, n));
    do
      try {
        mk();
        break;
      } catch (a) {
        ph(e, a);
      }
    while (!0);
    qs(), Bl.current = l, ne = i, Ee !== null ? n = 0 : (Ce = null, Ie = 0, n = _e);
  }
  if (n !== 0) {
    if (n === 2 && (i = Ia(e), i !== 0 && (r = i, n = is(e, i))), n === 1) throw t = ki, Et(e, 0), Yn(e, r), Ke(e, ve()), t;
    if (n === 6) Yn(e, r);
    else {
      if (i = e.current.alternate, !(r & 30) && !hk(i) && (n = jl(e, r), n === 2 && (l = Ia(e), l !== 0 && (r = l, n = is(e, l))), n === 1)) throw t = ki, Et(e, 0), Yn(e, r), Ke(e, ve()), t;
      switch (e.finishedWork = i, e.finishedLanes = r, n) {
        case 0:
        case 1:
          throw Error(O(345));
        case 2:
          yt(e, je, On);
          break;
        case 3:
          if (Yn(e, r), (r & 130023424) === r && (n = cu + 500 - ve(), 10 < n)) {
            if (_l(e, 0) !== 0) break;
            if (i = e.suspendedLanes, (i & r) !== r) {
              Fe(), e.pingedLanes |= e.suspendedLanes & i;
              break;
            }
            e.timeoutHandle = Fa(yt.bind(null, e, je, On), n);
            break;
          }
          yt(e, je, On);
          break;
        case 4:
          if (Yn(e, r), (r & 4194240) === r) break;
          for (n = e.eventTimes, i = -1; 0 < r; ) {
            var o = 31 - yn(r);
            l = 1 << o, o = n[o], o > i && (i = o), r &= ~l;
          }
          if (r = i, r = ve() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * dk(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = Fa(yt.bind(null, e, je, On), r);
            break;
          }
          yt(e, je, On);
          break;
        case 5:
          yt(e, je, On);
          break;
        default:
          throw Error(O(329));
      }
    }
  }
  return Ke(e, ve()), e.callbackNode === t ? fh.bind(null, e) : null;
}
function is(e, n) {
  var t = Yr;
  return e.current.memoizedState.isDehydrated && (Et(e, n).flags |= 256), e = jl(e, n), e !== 2 && (n = je, je = t, n !== null && ls(n)), e;
}
function ls(e) {
  je === null ? je = e : je.push.apply(je, e);
}
function hk(e) {
  for (var n = e; ; ) {
    if (n.flags & 16384) {
      var t = n.updateQueue;
      if (t !== null && (t = t.stores, t !== null)) for (var r = 0; r < t.length; r++) {
        var i = t[r], l = i.getSnapshot;
        i = i.value;
        try {
          if (!xn(l(), i)) return !1;
        } catch {
          return !1;
        }
      }
    }
    if (t = n.child, n.subtreeFlags & 16384 && t !== null) t.return = n, n = t;
    else {
      if (n === e) break;
      for (; n.sibling === null; ) {
        if (n.return === null || n.return === e) return !0;
        n = n.return;
      }
      n.sibling.return = n.return, n = n.sibling;
    }
  }
  return !0;
}
function Yn(e, n) {
  for (n &= ~uu, n &= ~so, e.suspendedLanes |= n, e.pingedLanes &= ~n, e = e.expirationTimes; 0 < n; ) {
    var t = 31 - yn(n), r = 1 << t;
    e[t] = -1, n &= ~r;
  }
}
function Qc(e) {
  if (ne & 6) throw Error(O(327));
  ar();
  var n = _l(e, 0);
  if (!(n & 1)) return Ke(e, ve()), null;
  var t = jl(e, n);
  if (e.tag !== 0 && t === 2) {
    var r = Ia(e);
    r !== 0 && (n = r, t = is(e, r));
  }
  if (t === 1) throw t = ki, Et(e, 0), Yn(e, n), Ke(e, ve()), t;
  if (t === 6) throw Error(O(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = n, yt(e, je, On), Ke(e, ve()), null;
}
function fu(e, n) {
  var t = ne;
  ne |= 1;
  try {
    return e(n);
  } finally {
    ne = t, ne === 0 && (gr = ve() + 500, io && dt());
  }
}
function It(e) {
  Zn !== null && Zn.tag === 0 && !(ne & 6) && ar();
  var n = ne;
  ne |= 1;
  var t = un.transition, r = le;
  try {
    if (un.transition = null, le = 1, e) return e();
  } finally {
    le = r, un.transition = t, ne = n, !(ne & 6) && dt();
  }
}
function pu() {
  Xe = nr.current, fe(nr);
}
function Et(e, n) {
  e.finishedWork = null, e.finishedLanes = 0;
  var t = e.timeoutHandle;
  if (t !== -1 && (e.timeoutHandle = -1, Vy(t)), Ee !== null) for (t = Ee.return; t !== null; ) {
    var r = t;
    switch (Ks(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Al();
        break;
      case 3:
        dr(), fe(Ve), fe(De), nu();
        break;
      case 5:
        eu(r);
        break;
      case 4:
        dr();
        break;
      case 13:
        fe(he);
        break;
      case 19:
        fe(he);
        break;
      case 10:
        Ys(r.type._context);
        break;
      case 22:
      case 23:
        pu();
    }
    t = t.return;
  }
  if (Ce = e, Ee = e = at(e.current, null), Ie = Xe = n, _e = 0, ki = null, uu = so = At = 0, je = Yr = null, wt !== null) {
    for (n = 0; n < wt.length; n++) if (t = wt[n], r = t.interleaved, r !== null) {
      t.interleaved = null;
      var i = r.next, l = t.pending;
      if (l !== null) {
        var o = l.next;
        l.next = i, r.next = o;
      }
      t.pending = r;
    }
    wt = null;
  }
  return e;
}
function ph(e, n) {
  do {
    var t = Ee;
    try {
      if (qs(), pl.current = Fl, zl) {
        for (var r = ge.memoizedState; r !== null; ) {
          var i = r.queue;
          i !== null && (i.pending = null), r = r.next;
        }
        zl = !1;
      }
      if (Nt = 0, be = Se = ge = null, Qr = !1, gi = 0, su.current = null, t === null || t.return === null) {
        _e = 1, ki = n, Ee = null;
        break;
      }
      e: {
        var l = e, o = t.return, a = t, s = n;
        if (n = Ie, a.flags |= 32768, s !== null && typeof s == "object" && typeof s.then == "function") {
          var u = s, c = a, f = c.tag;
          if (!(c.mode & 1) && (f === 0 || f === 11 || f === 15)) {
            var d = c.alternate;
            d ? (c.updateQueue = d.updateQueue, c.memoizedState = d.memoizedState, c.lanes = d.lanes) : (c.updateQueue = null, c.memoizedState = null);
          }
          var p = Pc(o);
          if (p !== null) {
            p.flags &= -257, Dc(p, o, a, l, n), p.mode & 1 && Mc(l, u, n), n = p, s = u;
            var g = n.updateQueue;
            if (g === null) {
              var v = /* @__PURE__ */ new Set();
              v.add(s), n.updateQueue = v;
            } else g.add(s);
            break e;
          } else {
            if (!(n & 1)) {
              Mc(l, u, n), du();
              break e;
            }
            s = Error(O(426));
          }
        } else if (de && a.mode & 1) {
          var b = Pc(o);
          if (b !== null) {
            !(b.flags & 65536) && (b.flags |= 256), Dc(b, o, a, l, n), Gs(hr(s, a));
            break e;
          }
        }
        l = s = hr(s, a), _e !== 4 && (_e = 2), Yr === null ? Yr = [l] : Yr.push(l), l = o;
        do {
          switch (l.tag) {
            case 3:
              l.flags |= 65536, n &= -n, l.lanes |= n;
              var h = qd(l, s, n);
              Nc(l, h);
              break e;
            case 1:
              a = s;
              var m = l.type, y = l.stateNode;
              if (!(l.flags & 128) && (typeof m.getDerivedStateFromError == "function" || y !== null && typeof y.componentDidCatch == "function" && (lt === null || !lt.has(y)))) {
                l.flags |= 65536, n &= -n, l.lanes |= n;
                var S = Yd(l, a, n);
                Nc(l, S);
                break e;
              }
          }
          l = l.return;
        } while (l !== null);
      }
      gh(t);
    } catch (T) {
      n = T, Ee === t && t !== null && (Ee = t = t.return);
      continue;
    }
    break;
  } while (!0);
}
function dh() {
  var e = Bl.current;
  return Bl.current = Fl, e === null ? Fl : e;
}
function du() {
  (_e === 0 || _e === 3 || _e === 2) && (_e = 4), Ce === null || !(At & 268435455) && !(so & 268435455) || Yn(Ce, Ie);
}
function jl(e, n) {
  var t = ne;
  ne |= 2;
  var r = dh();
  (Ce !== e || Ie !== n) && (On = null, Et(e, n));
  do
    try {
      gk();
      break;
    } catch (i) {
      ph(e, i);
    }
  while (!0);
  if (qs(), ne = t, Bl.current = r, Ee !== null) throw Error(O(261));
  return Ce = null, Ie = 0, _e;
}
function gk() {
  for (; Ee !== null; ) hh(Ee);
}
function mk() {
  for (; Ee !== null && !$m(); ) hh(Ee);
}
function hh(e) {
  var n = yh(e.alternate, e, Xe);
  e.memoizedProps = e.pendingProps, n === null ? gh(e) : Ee = n, su.current = null;
}
function gh(e) {
  var n = e;
  do {
    var t = n.alternate;
    if (e = n.return, n.flags & 32768) {
      if (t = uk(t, n), t !== null) {
        t.flags &= 32767, Ee = t;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        _e = 6, Ee = null;
        return;
      }
    } else if (t = sk(t, n, Xe), t !== null) {
      Ee = t;
      return;
    }
    if (n = n.sibling, n !== null) {
      Ee = n;
      return;
    }
    Ee = n = e;
  } while (n !== null);
  _e === 0 && (_e = 5);
}
function yt(e, n, t) {
  var r = le, i = un.transition;
  try {
    un.transition = null, le = 1, yk(e, n, t, r);
  } finally {
    un.transition = i, le = r;
  }
  return null;
}
function yk(e, n, t, r) {
  do
    ar();
  while (Zn !== null);
  if (ne & 6) throw Error(O(327));
  t = e.finishedWork;
  var i = e.finishedLanes;
  if (t === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, t === e.current) throw Error(O(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var l = t.lanes | t.childLanes;
  if (Xm(e, l), e === Ce && (Ee = Ce = null, Ie = 0), !(t.subtreeFlags & 2064) && !(t.flags & 2064) || Yi || (Yi = !0, kh(Sl, function() {
    return ar(), null;
  })), l = (t.flags & 15990) !== 0, t.subtreeFlags & 15990 || l) {
    l = un.transition, un.transition = null;
    var o = le;
    le = 1;
    var a = ne;
    ne |= 4, su.current = null, fk(e, t), uh(t, e), zy(Da), bl = !!Pa, Da = Pa = null, e.current = t, pk(t), jm(), ne = a, le = o, un.transition = l;
  } else e.current = t;
  if (Yi && (Yi = !1, Zn = e, $l = i), l = e.pendingLanes, l === 0 && (lt = null), Wm(t.stateNode), Ke(e, ve()), n !== null) for (r = e.onRecoverableError, t = 0; t < n.length; t++) i = n[t], r(i.value, { componentStack: i.stack, digest: i.digest });
  if (Ul) throw Ul = !1, e = ts, ts = null, e;
  return $l & 1 && e.tag !== 0 && ar(), l = e.pendingLanes, l & 1 ? e === rs ? Xr++ : (Xr = 0, rs = e) : Xr = 0, dt(), null;
}
function ar() {
  if (Zn !== null) {
    var e = qp($l), n = un.transition, t = le;
    try {
      if (un.transition = null, le = 16 > e ? 16 : e, Zn === null) var r = !1;
      else {
        if (e = Zn, Zn = null, $l = 0, ne & 6) throw Error(O(331));
        var i = ne;
        for (ne |= 4, B = e.current; B !== null; ) {
          var l = B, o = l.child;
          if (B.flags & 16) {
            var a = l.deletions;
            if (a !== null) {
              for (var s = 0; s < a.length; s++) {
                var u = a[s];
                for (B = u; B !== null; ) {
                  var c = B;
                  switch (c.tag) {
                    case 0:
                    case 11:
                    case 15:
                      qr(8, c, l);
                  }
                  var f = c.child;
                  if (f !== null) f.return = c, B = f;
                  else for (; B !== null; ) {
                    c = B;
                    var d = c.sibling, p = c.return;
                    if (oh(c), c === u) {
                      B = null;
                      break;
                    }
                    if (d !== null) {
                      d.return = p, B = d;
                      break;
                    }
                    B = p;
                  }
                }
              }
              var g = l.alternate;
              if (g !== null) {
                var v = g.child;
                if (v !== null) {
                  g.child = null;
                  do {
                    var b = v.sibling;
                    v.sibling = null, v = b;
                  } while (v !== null);
                }
              }
              B = l;
            }
          }
          if (l.subtreeFlags & 2064 && o !== null) o.return = l, B = o;
          else e: for (; B !== null; ) {
            if (l = B, l.flags & 2048) switch (l.tag) {
              case 0:
              case 11:
              case 15:
                qr(9, l, l.return);
            }
            var h = l.sibling;
            if (h !== null) {
              h.return = l.return, B = h;
              break e;
            }
            B = l.return;
          }
        }
        var m = e.current;
        for (B = m; B !== null; ) {
          o = B;
          var y = o.child;
          if (o.subtreeFlags & 2064 && y !== null) y.return = o, B = y;
          else e: for (o = m; B !== null; ) {
            if (a = B, a.flags & 2048) try {
              switch (a.tag) {
                case 0:
                case 11:
                case 15:
                  ao(9, a);
              }
            } catch (T) {
              ye(a, a.return, T);
            }
            if (a === o) {
              B = null;
              break e;
            }
            var S = a.sibling;
            if (S !== null) {
              S.return = a.return, B = S;
              break e;
            }
            B = a.return;
          }
        }
        if (ne = i, dt(), Tn && typeof Tn.onPostCommitFiberRoot == "function") try {
          Tn.onPostCommitFiberRoot(Jl, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      le = t, un.transition = n;
    }
  }
  return !1;
}
function qc(e, n, t) {
  n = hr(t, n), n = qd(e, n, 1), e = it(e, n, 1), n = Fe(), e !== null && (Si(e, 1, n), Ke(e, n));
}
function ye(e, n, t) {
  if (e.tag === 3) qc(e, e, t);
  else for (; n !== null; ) {
    if (n.tag === 3) {
      qc(n, e, t);
      break;
    } else if (n.tag === 1) {
      var r = n.stateNode;
      if (typeof n.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (lt === null || !lt.has(r))) {
        e = hr(t, e), e = Yd(n, e, 1), n = it(n, e, 1), e = Fe(), n !== null && (Si(n, 1, e), Ke(n, e));
        break;
      }
    }
    n = n.return;
  }
}
function kk(e, n, t) {
  var r = e.pingCache;
  r !== null && r.delete(n), n = Fe(), e.pingedLanes |= e.suspendedLanes & t, Ce === e && (Ie & t) === t && (_e === 4 || _e === 3 && (Ie & 130023424) === Ie && 500 > ve() - cu ? Et(e, 0) : uu |= t), Ke(e, n);
}
function mh(e, n) {
  n === 0 && (e.mode & 1 ? (n = Ui, Ui <<= 1, !(Ui & 130023424) && (Ui = 4194304)) : n = 1);
  var t = Fe();
  e = Bn(e, n), e !== null && (Si(e, n, t), Ke(e, t));
}
function vk(e) {
  var n = e.memoizedState, t = 0;
  n !== null && (t = n.retryLane), mh(e, t);
}
function wk(e, n) {
  var t = 0;
  switch (e.tag) {
    case 13:
      var r = e.stateNode, i = e.memoizedState;
      i !== null && (t = i.retryLane);
      break;
    case 19:
      r = e.stateNode;
      break;
    default:
      throw Error(O(314));
  }
  r !== null && r.delete(n), mh(e, t);
}
var yh;
yh = function(e, n, t) {
  if (e !== null) if (e.memoizedProps !== n.pendingProps || Ve.current) He = !0;
  else {
    if (!(e.lanes & t) && !(n.flags & 128)) return He = !1, ak(e, n, t);
    He = !!(e.flags & 131072);
  }
  else He = !1, de && n.flags & 1048576 && xd(n, Ol, n.index);
  switch (n.lanes = 0, n.tag) {
    case 2:
      var r = n.type;
      hl(e, n), e = n.pendingProps;
      var i = cr(n, De.current);
      or(n, t), i = ru(null, n, r, e, i, t);
      var l = iu();
      return n.flags |= 1, typeof i == "object" && i !== null && typeof i.render == "function" && i.$$typeof === void 0 ? (n.tag = 1, n.memoizedState = null, n.updateQueue = null, We(r) ? (l = !0, Il(n)) : l = !1, n.memoizedState = i.state !== null && i.state !== void 0 ? i.state : null, Zs(n), i.updater = oo, n.stateNode = i, i._reactInternals = n, Wa(n, r, e, t), n = Qa(null, n, r, !0, l, t)) : (n.tag = 0, de && l && Ws(n), ze(null, n, i, t), n = n.child), n;
    case 16:
      r = n.elementType;
      e: {
        switch (hl(e, n), e = n.pendingProps, i = r._init, r = i(r._payload), n.type = r, i = n.tag = Ek(r), e = hn(r, e), i) {
          case 0:
            n = Ga(null, n, r, e, t);
            break e;
          case 1:
            n = Bc(null, n, r, e, t);
            break e;
          case 11:
            n = zc(null, n, r, e, t);
            break e;
          case 14:
            n = Fc(null, n, r, hn(r.type, e), t);
            break e;
        }
        throw Error(O(
          306,
          r,
          ""
        ));
      }
      return n;
    case 0:
      return r = n.type, i = n.pendingProps, i = n.elementType === r ? i : hn(r, i), Ga(e, n, r, i, t);
    case 1:
      return r = n.type, i = n.pendingProps, i = n.elementType === r ? i : hn(r, i), Bc(e, n, r, i, t);
    case 3:
      e: {
        if (eh(n), e === null) throw Error(O(387));
        r = n.pendingProps, l = n.memoizedState, i = l.element, Td(e, n), Pl(n, r, null, t);
        var o = n.memoizedState;
        if (r = o.element, l.isDehydrated) if (l = { element: r, isDehydrated: !1, cache: o.cache, pendingSuspenseBoundaries: o.pendingSuspenseBoundaries, transitions: o.transitions }, n.updateQueue.baseState = l, n.memoizedState = l, n.flags & 256) {
          i = hr(Error(O(423)), n), n = Uc(e, n, r, t, i);
          break e;
        } else if (r !== i) {
          i = hr(Error(O(424)), n), n = Uc(e, n, r, t, i);
          break e;
        } else for (Ze = rt(n.stateNode.containerInfo.firstChild), Je = n, de = !0, mn = null, t = bd(n, null, r, t), n.child = t; t; ) t.flags = t.flags & -3 | 4096, t = t.sibling;
        else {
          if (fr(), r === i) {
            n = Un(e, n, t);
            break e;
          }
          ze(e, n, r, t);
        }
        n = n.child;
      }
      return n;
    case 5:
      return Nd(n), e === null && ja(n), r = n.type, i = n.pendingProps, l = e !== null ? e.memoizedProps : null, o = i.children, za(r, i) ? o = null : l !== null && za(r, l) && (n.flags |= 32), Jd(e, n), ze(e, n, o, t), n.child;
    case 6:
      return e === null && ja(n), null;
    case 13:
      return nh(e, n, t);
    case 4:
      return Js(n, n.stateNode.containerInfo), r = n.pendingProps, e === null ? n.child = pr(n, null, r, t) : ze(e, n, r, t), n.child;
    case 11:
      return r = n.type, i = n.pendingProps, i = n.elementType === r ? i : hn(r, i), zc(e, n, r, i, t);
    case 7:
      return ze(e, n, n.pendingProps, t), n.child;
    case 8:
      return ze(e, n, n.pendingProps.children, t), n.child;
    case 12:
      return ze(e, n, n.pendingProps.children, t), n.child;
    case 10:
      e: {
        if (r = n.type._context, i = n.pendingProps, l = n.memoizedProps, o = i.value, ue(Ll, r._currentValue), r._currentValue = o, l !== null) if (xn(l.value, o)) {
          if (l.children === i.children && !Ve.current) {
            n = Un(e, n, t);
            break e;
          }
        } else for (l = n.child, l !== null && (l.return = n); l !== null; ) {
          var a = l.dependencies;
          if (a !== null) {
            o = l.child;
            for (var s = a.firstContext; s !== null; ) {
              if (s.context === r) {
                if (l.tag === 1) {
                  s = Dn(-1, t & -t), s.tag = 2;
                  var u = l.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var c = u.pending;
                    c === null ? s.next = s : (s.next = c.next, c.next = s), u.pending = s;
                  }
                }
                l.lanes |= t, s = l.alternate, s !== null && (s.lanes |= t), Ha(
                  l.return,
                  t,
                  n
                ), a.lanes |= t;
                break;
              }
              s = s.next;
            }
          } else if (l.tag === 10) o = l.type === n.type ? null : l.child;
          else if (l.tag === 18) {
            if (o = l.return, o === null) throw Error(O(341));
            o.lanes |= t, a = o.alternate, a !== null && (a.lanes |= t), Ha(o, t, n), o = l.sibling;
          } else o = l.child;
          if (o !== null) o.return = l;
          else for (o = l; o !== null; ) {
            if (o === n) {
              o = null;
              break;
            }
            if (l = o.sibling, l !== null) {
              l.return = o.return, o = l;
              break;
            }
            o = o.return;
          }
          l = o;
        }
        ze(e, n, i.children, t), n = n.child;
      }
      return n;
    case 9:
      return i = n.type, r = n.pendingProps.children, or(n, t), i = cn(i), r = r(i), n.flags |= 1, ze(e, n, r, t), n.child;
    case 14:
      return r = n.type, i = hn(r, n.pendingProps), i = hn(r.type, i), Fc(e, n, r, i, t);
    case 15:
      return Xd(e, n, n.type, n.pendingProps, t);
    case 17:
      return r = n.type, i = n.pendingProps, i = n.elementType === r ? i : hn(r, i), hl(e, n), n.tag = 1, We(r) ? (e = !0, Il(n)) : e = !1, or(n, t), Qd(n, r, i), Wa(n, r, i, t), Qa(null, n, r, !0, e, t);
    case 19:
      return th(e, n, t);
    case 22:
      return Zd(e, n, t);
  }
  throw Error(O(156, n.tag));
};
function kh(e, n) {
  return Wp(e, n);
}
function xk(e, n, t, r) {
  this.tag = e, this.key = t, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = n, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function sn(e, n, t, r) {
  return new xk(e, n, t, r);
}
function hu(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Ek(e) {
  if (typeof e == "function") return hu(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === Ls) return 11;
    if (e === Ms) return 14;
  }
  return 2;
}
function at(e, n) {
  var t = e.alternate;
  return t === null ? (t = sn(e.tag, n, e.key, e.mode), t.elementType = e.elementType, t.type = e.type, t.stateNode = e.stateNode, t.alternate = e, e.alternate = t) : (t.pendingProps = n, t.type = e.type, t.flags = 0, t.subtreeFlags = 0, t.deletions = null), t.flags = e.flags & 14680064, t.childLanes = e.childLanes, t.lanes = e.lanes, t.child = e.child, t.memoizedProps = e.memoizedProps, t.memoizedState = e.memoizedState, t.updateQueue = e.updateQueue, n = e.dependencies, t.dependencies = n === null ? null : { lanes: n.lanes, firstContext: n.firstContext }, t.sibling = e.sibling, t.index = e.index, t.ref = e.ref, t;
}
function yl(e, n, t, r, i, l) {
  var o = 2;
  if (r = e, typeof e == "function") hu(e) && (o = 1);
  else if (typeof e == "string") o = 5;
  else e: switch (e) {
    case Wt:
      return St(t.children, i, l, n);
    case Os:
      o = 8, i |= 8;
      break;
    case ga:
      return e = sn(12, t, n, i | 2), e.elementType = ga, e.lanes = l, e;
    case ma:
      return e = sn(13, t, n, i), e.elementType = ma, e.lanes = l, e;
    case ya:
      return e = sn(19, t, n, i), e.elementType = ya, e.lanes = l, e;
    case Np:
      return uo(t, i, l, n);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case Cp:
          o = 10;
          break e;
        case Tp:
          o = 9;
          break e;
        case Ls:
          o = 11;
          break e;
        case Ms:
          o = 14;
          break e;
        case Gn:
          o = 16, r = null;
          break e;
      }
      throw Error(O(130, e == null ? e : typeof e, ""));
  }
  return n = sn(o, t, n, i), n.elementType = e, n.type = r, n.lanes = l, n;
}
function St(e, n, t, r) {
  return e = sn(7, e, r, n), e.lanes = t, e;
}
function uo(e, n, t, r) {
  return e = sn(22, e, r, n), e.elementType = Np, e.lanes = t, e.stateNode = { isHidden: !1 }, e;
}
function Yo(e, n, t) {
  return e = sn(6, e, null, n), e.lanes = t, e;
}
function Xo(e, n, t) {
  return n = sn(4, e.children !== null ? e.children : [], e.key, n), n.lanes = t, n.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, n;
}
function Sk(e, n, t, r, i) {
  this.tag = n, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = Ro(0), this.expirationTimes = Ro(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Ro(0), this.identifierPrefix = r, this.onRecoverableError = i, this.mutableSourceEagerHydrationData = null;
}
function gu(e, n, t, r, i, l, o, a, s) {
  return e = new Sk(e, n, t, a, s), n === 1 ? (n = 1, l === !0 && (n |= 8)) : n = 0, l = sn(3, null, null, n), e.current = l, l.stateNode = e, l.memoizedState = { element: r, isDehydrated: t, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Zs(l), e;
}
function _k(e, n, t) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: Vt, key: r == null ? null : "" + r, children: e, containerInfo: n, implementation: t };
}
function vh(e) {
  if (!e) return ut;
  e = e._reactInternals;
  e: {
    if (Lt(e) !== e || e.tag !== 1) throw Error(O(170));
    var n = e;
    do {
      switch (n.tag) {
        case 3:
          n = n.stateNode.context;
          break e;
        case 1:
          if (We(n.type)) {
            n = n.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      n = n.return;
    } while (n !== null);
    throw Error(O(171));
  }
  if (e.tag === 1) {
    var t = e.type;
    if (We(t)) return vd(e, t, n);
  }
  return n;
}
function wh(e, n, t, r, i, l, o, a, s) {
  return e = gu(t, r, !0, e, i, l, o, a, s), e.context = vh(null), t = e.current, r = Fe(), i = ot(t), l = Dn(r, i), l.callback = n ?? null, it(t, l, i), e.current.lanes = i, Si(e, i, r), Ke(e, r), e;
}
function co(e, n, t, r) {
  var i = n.current, l = Fe(), o = ot(i);
  return t = vh(t), n.context === null ? n.context = t : n.pendingContext = t, n = Dn(l, o), n.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (n.callback = r), e = it(i, n, o), e !== null && (kn(e, i, o, l), fl(e, i, o)), o;
}
function Hl(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function Yc(e, n) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var t = e.retryLane;
    e.retryLane = t !== 0 && t < n ? t : n;
  }
}
function mu(e, n) {
  Yc(e, n), (e = e.alternate) && Yc(e, n);
}
function bk() {
  return null;
}
var xh = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function yu(e) {
  this._internalRoot = e;
}
fo.prototype.render = yu.prototype.render = function(e) {
  var n = this._internalRoot;
  if (n === null) throw Error(O(409));
  co(e, n, null, null);
};
fo.prototype.unmount = yu.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var n = e.containerInfo;
    It(function() {
      co(null, e, null, null);
    }), n[Fn] = null;
  }
};
function fo(e) {
  this._internalRoot = e;
}
fo.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var n = Zp();
    e = { blockedOn: null, target: e, priority: n };
    for (var t = 0; t < qn.length && n !== 0 && n < qn[t].priority; t++) ;
    qn.splice(t, 0, e), t === 0 && ed(e);
  }
};
function ku(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function po(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function Xc() {
}
function Ck(e, n, t, r, i) {
  if (i) {
    if (typeof r == "function") {
      var l = r;
      r = function() {
        var u = Hl(o);
        l.call(u);
      };
    }
    var o = wh(n, r, e, 0, null, !1, !1, "", Xc);
    return e._reactRootContainer = o, e[Fn] = o.current, ci(e.nodeType === 8 ? e.parentNode : e), It(), o;
  }
  for (; i = e.lastChild; ) e.removeChild(i);
  if (typeof r == "function") {
    var a = r;
    r = function() {
      var u = Hl(s);
      a.call(u);
    };
  }
  var s = gu(e, 0, !1, null, null, !1, !1, "", Xc);
  return e._reactRootContainer = s, e[Fn] = s.current, ci(e.nodeType === 8 ? e.parentNode : e), It(function() {
    co(n, s, t, r);
  }), s;
}
function ho(e, n, t, r, i) {
  var l = t._reactRootContainer;
  if (l) {
    var o = l;
    if (typeof i == "function") {
      var a = i;
      i = function() {
        var s = Hl(o);
        a.call(s);
      };
    }
    co(n, o, e, i);
  } else o = Ck(t, n, e, i, r);
  return Hl(o);
}
Yp = function(e) {
  switch (e.tag) {
    case 3:
      var n = e.stateNode;
      if (n.current.memoizedState.isDehydrated) {
        var t = $r(n.pendingLanes);
        t !== 0 && (zs(n, t | 1), Ke(n, ve()), !(ne & 6) && (gr = ve() + 500, dt()));
      }
      break;
    case 13:
      It(function() {
        var r = Bn(e, 1);
        if (r !== null) {
          var i = Fe();
          kn(r, e, 1, i);
        }
      }), mu(e, 1);
  }
};
Fs = function(e) {
  if (e.tag === 13) {
    var n = Bn(e, 134217728);
    if (n !== null) {
      var t = Fe();
      kn(n, e, 134217728, t);
    }
    mu(e, 134217728);
  }
};
Xp = function(e) {
  if (e.tag === 13) {
    var n = ot(e), t = Bn(e, n);
    if (t !== null) {
      var r = Fe();
      kn(t, e, n, r);
    }
    mu(e, n);
  }
};
Zp = function() {
  return le;
};
Jp = function(e, n) {
  var t = le;
  try {
    return le = e, n();
  } finally {
    le = t;
  }
};
Ta = function(e, n, t) {
  switch (n) {
    case "input":
      if (wa(e, t), n = t.name, t.type === "radio" && n != null) {
        for (t = e; t.parentNode; ) t = t.parentNode;
        for (t = t.querySelectorAll("input[name=" + JSON.stringify("" + n) + '][type="radio"]'), n = 0; n < t.length; n++) {
          var r = t[n];
          if (r !== e && r.form === e.form) {
            var i = ro(r);
            if (!i) throw Error(O(90));
            Ip(r), wa(r, i);
          }
        }
      }
      break;
    case "textarea":
      Op(e, t);
      break;
    case "select":
      n = t.value, n != null && tr(e, !!t.multiple, n, !1);
  }
};
Bp = fu;
Up = It;
var Tk = { usingClientEntryPoint: !1, Events: [bi, qt, ro, zp, Fp, fu] }, Pr = { findFiberByHostInstance: vt, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, Nk = { bundleType: Pr.bundleType, version: Pr.version, rendererPackageName: Pr.rendererPackageName, rendererConfig: Pr.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: $n.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Hp(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: Pr.findFiberByHostInstance || bk, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Xi = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Xi.isDisabled && Xi.supportsFiber) try {
    Jl = Xi.inject(Nk), Tn = Xi;
  } catch {
  }
}
nn.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Tk;
nn.createPortal = function(e, n) {
  var t = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!ku(n)) throw Error(O(200));
  return _k(e, n, null, t);
};
nn.createRoot = function(e, n) {
  if (!ku(e)) throw Error(O(299));
  var t = !1, r = "", i = xh;
  return n != null && (n.unstable_strictMode === !0 && (t = !0), n.identifierPrefix !== void 0 && (r = n.identifierPrefix), n.onRecoverableError !== void 0 && (i = n.onRecoverableError)), n = gu(e, 1, !1, null, null, t, !1, r, i), e[Fn] = n.current, ci(e.nodeType === 8 ? e.parentNode : e), new yu(n);
};
nn.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var n = e._reactInternals;
  if (n === void 0)
    throw typeof e.render == "function" ? Error(O(188)) : (e = Object.keys(e).join(","), Error(O(268, e)));
  return e = Hp(n), e = e === null ? null : e.stateNode, e;
};
nn.flushSync = function(e) {
  return It(e);
};
nn.hydrate = function(e, n, t) {
  if (!po(n)) throw Error(O(200));
  return ho(null, e, n, !0, t);
};
nn.hydrateRoot = function(e, n, t) {
  if (!ku(e)) throw Error(O(405));
  var r = t != null && t.hydratedSources || null, i = !1, l = "", o = xh;
  if (t != null && (t.unstable_strictMode === !0 && (i = !0), t.identifierPrefix !== void 0 && (l = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), n = wh(n, null, e, 1, t ?? null, i, !1, l, o), e[Fn] = n.current, ci(e), r) for (e = 0; e < r.length; e++) t = r[e], i = t._getVersion, i = i(t._source), n.mutableSourceEagerHydrationData == null ? n.mutableSourceEagerHydrationData = [t, i] : n.mutableSourceEagerHydrationData.push(
    t,
    i
  );
  return new fo(n);
};
nn.render = function(e, n, t) {
  if (!po(n)) throw Error(O(200));
  return ho(null, e, n, !1, t);
};
nn.unmountComponentAtNode = function(e) {
  if (!po(e)) throw Error(O(40));
  return e._reactRootContainer ? (It(function() {
    ho(null, null, e, !1, function() {
      e._reactRootContainer = null, e[Fn] = null;
    });
  }), !0) : !1;
};
nn.unstable_batchedUpdates = fu;
nn.unstable_renderSubtreeIntoContainer = function(e, n, t, r) {
  if (!po(t)) throw Error(O(200));
  if (e == null || e._reactInternals === void 0) throw Error(O(38));
  return ho(e, n, t, !1, r);
};
nn.version = "18.3.1-next-f1338f8080-20240426";
function Eh() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(Eh);
    } catch (e) {
      console.error(e);
    }
}
Eh(), Ep.exports = nn;
var Ak = Ep.exports, Sh, Zc = Ak;
Sh = Zc.createRoot, Zc.hydrateRoot;
function Ik(e, n) {
  const t = {};
  return (e[e.length - 1] === "" ? [...e, ""] : e).join(
    (t.padRight ? " " : "") + "," + (t.padLeft === !1 ? "" : " ")
  ).trim();
}
const Rk = /^[$_\p{ID_Start}][$_\u{200C}\u{200D}\p{ID_Continue}]*$/u, Ok = /^[$_\p{ID_Start}][-$_\u{200C}\u{200D}\p{ID_Continue}]*$/u, Lk = {};
function Jc(e, n) {
  return (Lk.jsx ? Ok : Rk).test(e);
}
const Mk = /[ \t\n\f\r]/g;
function Pk(e) {
  return typeof e == "object" ? e.type === "text" ? ef(e.value) : !1 : ef(e);
}
function ef(e) {
  return e.replace(Mk, "") === "";
}
class Ti {
  /**
   * @param {SchemaType['property']} property
   *   Property.
   * @param {SchemaType['normal']} normal
   *   Normal.
   * @param {Space | undefined} [space]
   *   Space.
   * @returns
   *   Schema.
   */
  constructor(n, t, r) {
    this.normal = t, this.property = n, r && (this.space = r);
  }
}
Ti.prototype.normal = {};
Ti.prototype.property = {};
Ti.prototype.space = void 0;
function _h(e, n) {
  const t = {}, r = {};
  for (const i of e)
    Object.assign(t, i.property), Object.assign(r, i.normal);
  return new Ti(t, r, n);
}
function os(e) {
  return e.toLowerCase();
}
class Ge {
  /**
   * @param {string} property
   *   Property.
   * @param {string} attribute
   *   Attribute.
   * @returns
   *   Info.
   */
  constructor(n, t) {
    this.attribute = t, this.property = n;
  }
}
Ge.prototype.attribute = "";
Ge.prototype.booleanish = !1;
Ge.prototype.boolean = !1;
Ge.prototype.commaOrSpaceSeparated = !1;
Ge.prototype.commaSeparated = !1;
Ge.prototype.defined = !1;
Ge.prototype.mustUseProperty = !1;
Ge.prototype.number = !1;
Ge.prototype.overloadedBoolean = !1;
Ge.prototype.property = "";
Ge.prototype.spaceSeparated = !1;
Ge.prototype.space = void 0;
let Dk = 0;
const G = Mt(), xe = Mt(), as = Mt(), M = Mt(), ae = Mt(), _t = Mt(), Ye = Mt();
function Mt() {
  return 2 ** ++Dk;
}
const ss = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  boolean: G,
  booleanish: xe,
  commaOrSpaceSeparated: Ye,
  commaSeparated: _t,
  number: M,
  overloadedBoolean: as,
  spaceSeparated: ae
}, Symbol.toStringTag, { value: "Module" })), Zo = (
  /** @type {ReadonlyArray<keyof typeof types>} */
  Object.keys(ss)
);
class vu extends Ge {
  /**
   * @constructor
   * @param {string} property
   *   Property.
   * @param {string} attribute
   *   Attribute.
   * @param {number | null | undefined} [mask]
   *   Mask.
   * @param {Space | undefined} [space]
   *   Space.
   * @returns
   *   Info.
   */
  constructor(n, t, r, i) {
    let l = -1;
    if (super(n, t), nf(this, "space", i), typeof r == "number")
      for (; ++l < Zo.length; ) {
        const o = Zo[l];
        nf(this, Zo[l], (r & ss[o]) === ss[o]);
      }
  }
}
vu.prototype.defined = !0;
function nf(e, n, t) {
  t && (e[n] = t);
}
function wr(e) {
  const n = {}, t = {};
  for (const [r, i] of Object.entries(e.properties)) {
    const l = new vu(
      r,
      e.transform(e.attributes || {}, r),
      i,
      e.space
    );
    e.mustUseProperty && e.mustUseProperty.includes(r) && (l.mustUseProperty = !0), n[r] = l, t[os(r)] = r, t[os(l.attribute)] = r;
  }
  return new Ti(n, t, e.space);
}
const bh = wr({
  properties: {
    ariaActiveDescendant: null,
    ariaAtomic: xe,
    ariaAutoComplete: null,
    ariaBusy: xe,
    ariaChecked: xe,
    ariaColCount: M,
    ariaColIndex: M,
    ariaColSpan: M,
    ariaControls: ae,
    ariaCurrent: null,
    ariaDescribedBy: ae,
    ariaDetails: null,
    ariaDisabled: xe,
    ariaDropEffect: ae,
    ariaErrorMessage: null,
    ariaExpanded: xe,
    ariaFlowTo: ae,
    ariaGrabbed: xe,
    ariaHasPopup: null,
    ariaHidden: xe,
    ariaInvalid: null,
    ariaKeyShortcuts: null,
    ariaLabel: null,
    ariaLabelledBy: ae,
    ariaLevel: M,
    ariaLive: null,
    ariaModal: xe,
    ariaMultiLine: xe,
    ariaMultiSelectable: xe,
    ariaOrientation: null,
    ariaOwns: ae,
    ariaPlaceholder: null,
    ariaPosInSet: M,
    ariaPressed: xe,
    ariaReadOnly: xe,
    ariaRelevant: null,
    ariaRequired: xe,
    ariaRoleDescription: ae,
    ariaRowCount: M,
    ariaRowIndex: M,
    ariaRowSpan: M,
    ariaSelected: xe,
    ariaSetSize: M,
    ariaSort: null,
    ariaValueMax: M,
    ariaValueMin: M,
    ariaValueNow: M,
    ariaValueText: null,
    role: null
  },
  transform(e, n) {
    return n === "role" ? n : "aria-" + n.slice(4).toLowerCase();
  }
});
function Ch(e, n) {
  return n in e ? e[n] : n;
}
function Th(e, n) {
  return Ch(e, n.toLowerCase());
}
const zk = wr({
  attributes: {
    acceptcharset: "accept-charset",
    classname: "class",
    htmlfor: "for",
    httpequiv: "http-equiv"
  },
  mustUseProperty: ["checked", "multiple", "muted", "selected"],
  properties: {
    // Standard Properties.
    abbr: null,
    accept: _t,
    acceptCharset: ae,
    accessKey: ae,
    action: null,
    allow: null,
    allowFullScreen: G,
    allowPaymentRequest: G,
    allowUserMedia: G,
    alpha: G,
    alt: null,
    as: null,
    async: G,
    autoCapitalize: null,
    autoComplete: ae,
    autoFocus: G,
    autoPlay: G,
    blocking: ae,
    capture: null,
    charSet: null,
    checked: G,
    cite: null,
    className: ae,
    closedBy: null,
    colorSpace: null,
    cols: M,
    colSpan: M,
    command: null,
    commandFor: null,
    content: null,
    contentEditable: xe,
    controls: G,
    controlsList: ae,
    coords: M | _t,
    crossOrigin: null,
    data: null,
    dateTime: null,
    decoding: null,
    default: G,
    defer: G,
    dir: null,
    dirName: null,
    disabled: G,
    download: as,
    draggable: xe,
    encType: null,
    enterKeyHint: null,
    fetchPriority: null,
    form: null,
    formAction: null,
    formEncType: null,
    formMethod: null,
    formNoValidate: G,
    formTarget: null,
    headers: ae,
    height: M,
    hidden: as,
    high: M,
    href: null,
    hrefLang: null,
    htmlFor: ae,
    httpEquiv: ae,
    id: null,
    imageSizes: null,
    imageSrcSet: null,
    inert: G,
    inputMode: null,
    integrity: null,
    is: null,
    isMap: G,
    itemId: null,
    itemProp: ae,
    itemRef: ae,
    itemScope: G,
    itemType: ae,
    kind: null,
    label: null,
    lang: null,
    language: null,
    list: null,
    loading: null,
    loop: G,
    low: M,
    manifest: null,
    max: null,
    maxLength: M,
    media: null,
    method: null,
    min: null,
    minLength: M,
    multiple: G,
    muted: G,
    name: null,
    nonce: null,
    noModule: G,
    noValidate: G,
    onAbort: null,
    onAfterPrint: null,
    onAuxClick: null,
    onBeforeMatch: null,
    onBeforePrint: null,
    onBeforeToggle: null,
    onBeforeUnload: null,
    onBlur: null,
    onCancel: null,
    onCanPlay: null,
    onCanPlayThrough: null,
    onChange: null,
    onClick: null,
    onClose: null,
    onContextLost: null,
    onContextMenu: null,
    onContextRestored: null,
    onCopy: null,
    onCueChange: null,
    onCut: null,
    onDblClick: null,
    onDrag: null,
    onDragEnd: null,
    onDragEnter: null,
    onDragExit: null,
    onDragLeave: null,
    onDragOver: null,
    onDragStart: null,
    onDrop: null,
    onDurationChange: null,
    onEmptied: null,
    onEnded: null,
    onError: null,
    onFocus: null,
    onFormData: null,
    onHashChange: null,
    onInput: null,
    onInvalid: null,
    onKeyDown: null,
    onKeyPress: null,
    onKeyUp: null,
    onLanguageChange: null,
    onLoad: null,
    onLoadedData: null,
    onLoadedMetadata: null,
    onLoadEnd: null,
    onLoadStart: null,
    onMessage: null,
    onMessageError: null,
    onMouseDown: null,
    onMouseEnter: null,
    onMouseLeave: null,
    onMouseMove: null,
    onMouseOut: null,
    onMouseOver: null,
    onMouseUp: null,
    onOffline: null,
    onOnline: null,
    onPageHide: null,
    onPageShow: null,
    onPaste: null,
    onPause: null,
    onPlay: null,
    onPlaying: null,
    onPopState: null,
    onProgress: null,
    onRateChange: null,
    onRejectionHandled: null,
    onReset: null,
    onResize: null,
    onScroll: null,
    onScrollEnd: null,
    onSecurityPolicyViolation: null,
    onSeeked: null,
    onSeeking: null,
    onSelect: null,
    onSlotChange: null,
    onStalled: null,
    onStorage: null,
    onSubmit: null,
    onSuspend: null,
    onTimeUpdate: null,
    onToggle: null,
    onUnhandledRejection: null,
    onUnload: null,
    onVolumeChange: null,
    onWaiting: null,
    onWheel: null,
    open: G,
    optimum: M,
    pattern: null,
    ping: ae,
    placeholder: null,
    playsInline: G,
    popover: null,
    popoverTarget: null,
    popoverTargetAction: null,
    poster: null,
    preload: null,
    readOnly: G,
    referrerPolicy: null,
    rel: ae,
    required: G,
    reversed: G,
    rows: M,
    rowSpan: M,
    sandbox: ae,
    scope: null,
    scoped: G,
    seamless: G,
    selected: G,
    shadowRootClonable: G,
    shadowRootCustomElementRegistry: G,
    shadowRootDelegatesFocus: G,
    shadowRootMode: null,
    shadowRootSerializable: G,
    shape: null,
    size: M,
    sizes: null,
    slot: null,
    span: M,
    spellCheck: xe,
    src: null,
    srcDoc: null,
    srcLang: null,
    srcSet: null,
    start: M,
    step: null,
    style: null,
    tabIndex: M,
    target: null,
    title: null,
    translate: null,
    type: null,
    typeMustMatch: G,
    useMap: null,
    value: xe,
    width: M,
    wrap: null,
    writingSuggestions: null,
    // Legacy.
    // See: https://html.spec.whatwg.org/#other-elements,-attributes-and-apis
    align: null,
    // Several. Use CSS `text-align` instead,
    aLink: null,
    // `<body>`. Use CSS `a:active {color}` instead
    archive: ae,
    // `<object>`. List of URIs to archives
    axis: null,
    // `<td>` and `<th>`. Use `scope` on `<th>`
    background: null,
    // `<body>`. Use CSS `background-image` instead
    bgColor: null,
    // `<body>` and table elements. Use CSS `background-color` instead
    border: M,
    // `<table>`. Use CSS `border-width` instead,
    borderColor: null,
    // `<table>`. Use CSS `border-color` instead,
    bottomMargin: M,
    // `<body>`
    cellPadding: null,
    // `<table>`
    cellSpacing: null,
    // `<table>`
    char: null,
    // Several table elements. When `align=char`, sets the character to align on
    charOff: null,
    // Several table elements. When `char`, offsets the alignment
    classId: null,
    // `<object>`
    clear: null,
    // `<br>`. Use CSS `clear` instead
    code: null,
    // `<object>`
    codeBase: null,
    // `<object>`
    codeType: null,
    // `<object>`
    color: null,
    // `<font>` and `<hr>`. Use CSS instead
    compact: G,
    // Lists. Use CSS to reduce space between items instead
    declare: G,
    // `<object>`
    event: null,
    // `<script>`
    face: null,
    // `<font>`. Use CSS instead
    frame: null,
    // `<table>`
    frameBorder: null,
    // `<iframe>`. Use CSS `border` instead
    hSpace: M,
    // `<img>` and `<object>`
    leftMargin: M,
    // `<body>`
    link: null,
    // `<body>`. Use CSS `a:link {color: *}` instead
    longDesc: null,
    // `<frame>`, `<iframe>`, and `<img>`. Use an `<a>`
    lowSrc: null,
    // `<img>`. Use a `<picture>`
    marginHeight: M,
    // `<body>`
    marginWidth: M,
    // `<body>`
    noResize: G,
    // `<frame>`
    noHref: G,
    // `<area>`. Use no href instead of an explicit `nohref`
    noShade: G,
    // `<hr>`. Use background-color and height instead of borders
    noWrap: G,
    // `<td>` and `<th>`
    object: null,
    // `<applet>`
    profile: null,
    // `<head>`
    prompt: null,
    // `<isindex>`
    rev: null,
    // `<link>`
    rightMargin: M,
    // `<body>`
    rules: null,
    // `<table>`
    scheme: null,
    // `<meta>`
    scrolling: xe,
    // `<frame>`. Use overflow in the child context
    standby: null,
    // `<object>`
    summary: null,
    // `<table>`
    text: null,
    // `<body>`. Use CSS `color` instead
    topMargin: M,
    // `<body>`
    valueType: null,
    // `<param>`
    version: null,
    // `<html>`. Use a doctype.
    vAlign: null,
    // Several. Use CSS `vertical-align` instead
    vLink: null,
    // `<body>`. Use CSS `a:visited {color}` instead
    vSpace: M,
    // `<img>` and `<object>`
    // Non-standard Properties.
    allowTransparency: null,
    autoCorrect: null,
    autoSave: null,
    credentialless: G,
    disablePictureInPicture: G,
    disableRemotePlayback: G,
    exportParts: _t,
    part: ae,
    prefix: null,
    property: null,
    results: M,
    security: null,
    unselectable: null
  },
  space: "html",
  transform: Th
}), Fk = wr({
  attributes: {
    accentHeight: "accent-height",
    alignmentBaseline: "alignment-baseline",
    arabicForm: "arabic-form",
    baselineShift: "baseline-shift",
    capHeight: "cap-height",
    className: "class",
    clipPath: "clip-path",
    clipRule: "clip-rule",
    colorInterpolation: "color-interpolation",
    colorInterpolationFilters: "color-interpolation-filters",
    colorProfile: "color-profile",
    colorRendering: "color-rendering",
    crossOrigin: "crossorigin",
    dataType: "datatype",
    dominantBaseline: "dominant-baseline",
    enableBackground: "enable-background",
    fillOpacity: "fill-opacity",
    fillRule: "fill-rule",
    floodColor: "flood-color",
    floodOpacity: "flood-opacity",
    fontFamily: "font-family",
    fontSize: "font-size",
    fontSizeAdjust: "font-size-adjust",
    fontStretch: "font-stretch",
    fontStyle: "font-style",
    fontVariant: "font-variant",
    fontWeight: "font-weight",
    glyphName: "glyph-name",
    glyphOrientationHorizontal: "glyph-orientation-horizontal",
    glyphOrientationVertical: "glyph-orientation-vertical",
    hrefLang: "hreflang",
    horizAdvX: "horiz-adv-x",
    horizOriginX: "horiz-origin-x",
    horizOriginY: "horiz-origin-y",
    imageRendering: "image-rendering",
    letterSpacing: "letter-spacing",
    lightingColor: "lighting-color",
    markerEnd: "marker-end",
    markerMid: "marker-mid",
    markerStart: "marker-start",
    maskType: "mask-type",
    navDown: "nav-down",
    navDownLeft: "nav-down-left",
    navDownRight: "nav-down-right",
    navLeft: "nav-left",
    navNext: "nav-next",
    navPrev: "nav-prev",
    navRight: "nav-right",
    navUp: "nav-up",
    navUpLeft: "nav-up-left",
    navUpRight: "nav-up-right",
    onAbort: "onabort",
    onActivate: "onactivate",
    onAfterPrint: "onafterprint",
    onBeforePrint: "onbeforeprint",
    onBegin: "onbegin",
    onCancel: "oncancel",
    onCanPlay: "oncanplay",
    onCanPlayThrough: "oncanplaythrough",
    onChange: "onchange",
    onClick: "onclick",
    onClose: "onclose",
    onCopy: "oncopy",
    onCueChange: "oncuechange",
    onCut: "oncut",
    onDblClick: "ondblclick",
    onDrag: "ondrag",
    onDragEnd: "ondragend",
    onDragEnter: "ondragenter",
    onDragExit: "ondragexit",
    onDragLeave: "ondragleave",
    onDragOver: "ondragover",
    onDragStart: "ondragstart",
    onDrop: "ondrop",
    onDurationChange: "ondurationchange",
    onEmptied: "onemptied",
    onEnd: "onend",
    onEnded: "onended",
    onError: "onerror",
    onFocus: "onfocus",
    onFocusIn: "onfocusin",
    onFocusOut: "onfocusout",
    onHashChange: "onhashchange",
    onInput: "oninput",
    onInvalid: "oninvalid",
    onKeyDown: "onkeydown",
    onKeyPress: "onkeypress",
    onKeyUp: "onkeyup",
    onLoad: "onload",
    onLoadedData: "onloadeddata",
    onLoadedMetadata: "onloadedmetadata",
    onLoadStart: "onloadstart",
    onMessage: "onmessage",
    onMouseDown: "onmousedown",
    onMouseEnter: "onmouseenter",
    onMouseLeave: "onmouseleave",
    onMouseMove: "onmousemove",
    onMouseOut: "onmouseout",
    onMouseOver: "onmouseover",
    onMouseUp: "onmouseup",
    onMouseWheel: "onmousewheel",
    onOffline: "onoffline",
    onOnline: "ononline",
    onPageHide: "onpagehide",
    onPageShow: "onpageshow",
    onPaste: "onpaste",
    onPause: "onpause",
    onPlay: "onplay",
    onPlaying: "onplaying",
    onPopState: "onpopstate",
    onProgress: "onprogress",
    onRateChange: "onratechange",
    onRepeat: "onrepeat",
    onReset: "onreset",
    onResize: "onresize",
    onScroll: "onscroll",
    onSeeked: "onseeked",
    onSeeking: "onseeking",
    onSelect: "onselect",
    onShow: "onshow",
    onStalled: "onstalled",
    onStorage: "onstorage",
    onSubmit: "onsubmit",
    onSuspend: "onsuspend",
    onTimeUpdate: "ontimeupdate",
    onToggle: "ontoggle",
    onUnload: "onunload",
    onVolumeChange: "onvolumechange",
    onWaiting: "onwaiting",
    onZoom: "onzoom",
    overlinePosition: "overline-position",
    overlineThickness: "overline-thickness",
    paintOrder: "paint-order",
    panose1: "panose-1",
    pointerEvents: "pointer-events",
    referrerPolicy: "referrerpolicy",
    renderingIntent: "rendering-intent",
    shapeRendering: "shape-rendering",
    stopColor: "stop-color",
    stopOpacity: "stop-opacity",
    strikethroughPosition: "strikethrough-position",
    strikethroughThickness: "strikethrough-thickness",
    strokeDashArray: "stroke-dasharray",
    strokeDashOffset: "stroke-dashoffset",
    strokeLineCap: "stroke-linecap",
    strokeLineJoin: "stroke-linejoin",
    strokeMiterLimit: "stroke-miterlimit",
    strokeOpacity: "stroke-opacity",
    strokeWidth: "stroke-width",
    tabIndex: "tabindex",
    textAnchor: "text-anchor",
    textDecoration: "text-decoration",
    textRendering: "text-rendering",
    transformOrigin: "transform-origin",
    typeOf: "typeof",
    underlinePosition: "underline-position",
    underlineThickness: "underline-thickness",
    unicodeBidi: "unicode-bidi",
    unicodeRange: "unicode-range",
    unitsPerEm: "units-per-em",
    vAlphabetic: "v-alphabetic",
    vHanging: "v-hanging",
    vIdeographic: "v-ideographic",
    vMathematical: "v-mathematical",
    vectorEffect: "vector-effect",
    vertAdvY: "vert-adv-y",
    vertOriginX: "vert-origin-x",
    vertOriginY: "vert-origin-y",
    wordSpacing: "word-spacing",
    writingMode: "writing-mode",
    xHeight: "x-height",
    // These were camelcased in Tiny. Now lowercased in SVG 2
    playbackOrder: "playbackorder",
    timelineBegin: "timelinebegin"
  },
  properties: {
    about: Ye,
    accentHeight: M,
    accumulate: null,
    additive: null,
    alignmentBaseline: null,
    alphabetic: M,
    amplitude: M,
    arabicForm: null,
    ascent: M,
    attributeName: null,
    attributeType: null,
    azimuth: M,
    bandwidth: null,
    baselineShift: null,
    baseFrequency: null,
    baseProfile: null,
    bbox: null,
    begin: null,
    bias: M,
    by: null,
    calcMode: null,
    capHeight: M,
    className: ae,
    clip: null,
    clipPath: null,
    clipPathUnits: null,
    clipRule: null,
    color: null,
    colorInterpolation: null,
    colorInterpolationFilters: null,
    colorProfile: null,
    colorRendering: null,
    content: null,
    contentScriptType: null,
    contentStyleType: null,
    crossOrigin: null,
    cursor: null,
    cx: null,
    cy: null,
    d: null,
    dataType: null,
    defaultAction: null,
    descent: M,
    diffuseConstant: M,
    direction: null,
    display: null,
    dur: null,
    divisor: M,
    dominantBaseline: null,
    download: G,
    dx: null,
    dy: null,
    edgeMode: null,
    editable: null,
    elevation: M,
    enableBackground: null,
    end: null,
    event: null,
    exponent: M,
    externalResourcesRequired: null,
    fill: null,
    fillOpacity: M,
    fillRule: null,
    filter: null,
    filterRes: null,
    filterUnits: null,
    floodColor: null,
    floodOpacity: null,
    focusable: null,
    focusHighlight: null,
    fontFamily: null,
    fontSize: null,
    fontSizeAdjust: null,
    fontStretch: null,
    fontStyle: null,
    fontVariant: null,
    fontWeight: null,
    format: null,
    fr: null,
    from: null,
    fx: null,
    fy: null,
    g1: _t,
    g2: _t,
    glyphName: _t,
    glyphOrientationHorizontal: null,
    glyphOrientationVertical: null,
    glyphRef: null,
    gradientTransform: null,
    gradientUnits: null,
    handler: null,
    hanging: M,
    hatchContentUnits: null,
    hatchUnits: null,
    height: null,
    href: null,
    hrefLang: null,
    horizAdvX: M,
    horizOriginX: M,
    horizOriginY: M,
    id: null,
    ideographic: M,
    imageRendering: null,
    initialVisibility: null,
    in: null,
    in2: null,
    intercept: M,
    k: M,
    k1: M,
    k2: M,
    k3: M,
    k4: M,
    kernelMatrix: Ye,
    kernelUnitLength: null,
    keyPoints: null,
    // SEMI_COLON_SEPARATED
    keySplines: null,
    // SEMI_COLON_SEPARATED
    keyTimes: null,
    // SEMI_COLON_SEPARATED
    kerning: null,
    lang: null,
    lengthAdjust: null,
    letterSpacing: null,
    lightingColor: null,
    limitingConeAngle: M,
    local: null,
    markerEnd: null,
    markerMid: null,
    markerStart: null,
    markerHeight: null,
    markerUnits: null,
    markerWidth: null,
    mask: null,
    maskContentUnits: null,
    maskType: null,
    maskUnits: null,
    mathematical: null,
    max: null,
    media: null,
    mediaCharacterEncoding: null,
    mediaContentEncodings: null,
    mediaSize: M,
    mediaTime: null,
    method: null,
    min: null,
    mode: null,
    name: null,
    navDown: null,
    navDownLeft: null,
    navDownRight: null,
    navLeft: null,
    navNext: null,
    navPrev: null,
    navRight: null,
    navUp: null,
    navUpLeft: null,
    navUpRight: null,
    numOctaves: null,
    observer: null,
    offset: null,
    onAbort: null,
    onActivate: null,
    onAfterPrint: null,
    onBeforePrint: null,
    onBegin: null,
    onCancel: null,
    onCanPlay: null,
    onCanPlayThrough: null,
    onChange: null,
    onClick: null,
    onClose: null,
    onCopy: null,
    onCueChange: null,
    onCut: null,
    onDblClick: null,
    onDrag: null,
    onDragEnd: null,
    onDragEnter: null,
    onDragExit: null,
    onDragLeave: null,
    onDragOver: null,
    onDragStart: null,
    onDrop: null,
    onDurationChange: null,
    onEmptied: null,
    onEnd: null,
    onEnded: null,
    onError: null,
    onFocus: null,
    onFocusIn: null,
    onFocusOut: null,
    onHashChange: null,
    onInput: null,
    onInvalid: null,
    onKeyDown: null,
    onKeyPress: null,
    onKeyUp: null,
    onLoad: null,
    onLoadedData: null,
    onLoadedMetadata: null,
    onLoadStart: null,
    onMessage: null,
    onMouseDown: null,
    onMouseEnter: null,
    onMouseLeave: null,
    onMouseMove: null,
    onMouseOut: null,
    onMouseOver: null,
    onMouseUp: null,
    onMouseWheel: null,
    onOffline: null,
    onOnline: null,
    onPageHide: null,
    onPageShow: null,
    onPaste: null,
    onPause: null,
    onPlay: null,
    onPlaying: null,
    onPopState: null,
    onProgress: null,
    onRateChange: null,
    onRepeat: null,
    onReset: null,
    onResize: null,
    onScroll: null,
    onSeeked: null,
    onSeeking: null,
    onSelect: null,
    onShow: null,
    onStalled: null,
    onStorage: null,
    onSubmit: null,
    onSuspend: null,
    onTimeUpdate: null,
    onToggle: null,
    onUnload: null,
    onVolumeChange: null,
    onWaiting: null,
    onZoom: null,
    opacity: null,
    operator: null,
    order: null,
    orient: null,
    orientation: null,
    origin: null,
    overflow: null,
    overlay: null,
    overlinePosition: M,
    overlineThickness: M,
    paintOrder: null,
    panose1: null,
    path: null,
    pathLength: M,
    patternContentUnits: null,
    patternTransform: null,
    patternUnits: null,
    phase: null,
    ping: ae,
    pitch: null,
    playbackOrder: null,
    pointerEvents: null,
    points: null,
    pointsAtX: M,
    pointsAtY: M,
    pointsAtZ: M,
    preserveAlpha: null,
    preserveAspectRatio: null,
    primitiveUnits: null,
    propagate: null,
    property: Ye,
    r: null,
    radius: null,
    referrerPolicy: null,
    refX: null,
    refY: null,
    rel: Ye,
    rev: Ye,
    renderingIntent: null,
    repeatCount: null,
    repeatDur: null,
    requiredExtensions: Ye,
    requiredFeatures: Ye,
    requiredFonts: Ye,
    requiredFormats: Ye,
    resource: null,
    restart: null,
    result: null,
    rotate: null,
    rx: null,
    ry: null,
    scale: null,
    seed: null,
    shapeRendering: null,
    side: null,
    slope: null,
    snapshotTime: null,
    specularConstant: M,
    specularExponent: M,
    spreadMethod: null,
    spacing: null,
    startOffset: null,
    stdDeviation: null,
    stemh: null,
    stemv: null,
    stitchTiles: null,
    stopColor: null,
    stopOpacity: null,
    strikethroughPosition: M,
    strikethroughThickness: M,
    string: null,
    stroke: null,
    strokeDashArray: Ye,
    strokeDashOffset: null,
    strokeLineCap: null,
    strokeLineJoin: null,
    strokeMiterLimit: M,
    strokeOpacity: M,
    strokeWidth: null,
    style: null,
    surfaceScale: M,
    syncBehavior: null,
    syncBehaviorDefault: null,
    syncMaster: null,
    syncTolerance: null,
    syncToleranceDefault: null,
    systemLanguage: Ye,
    tabIndex: M,
    tableValues: null,
    target: null,
    targetX: M,
    targetY: M,
    textAnchor: null,
    textDecoration: null,
    textRendering: null,
    textLength: null,
    timelineBegin: null,
    title: null,
    transformBehavior: null,
    type: null,
    typeOf: Ye,
    to: null,
    transform: null,
    transformOrigin: null,
    u1: null,
    u2: null,
    underlinePosition: M,
    underlineThickness: M,
    unicode: null,
    unicodeBidi: null,
    unicodeRange: null,
    unitsPerEm: M,
    values: null,
    vAlphabetic: M,
    vMathematical: M,
    vectorEffect: null,
    vHanging: M,
    vIdeographic: M,
    version: null,
    vertAdvY: M,
    vertOriginX: M,
    vertOriginY: M,
    viewBox: null,
    viewTarget: null,
    visibility: null,
    width: null,
    widths: null,
    wordSpacing: null,
    writingMode: null,
    x: null,
    x1: null,
    x2: null,
    xChannelSelector: null,
    xHeight: M,
    y: null,
    y1: null,
    y2: null,
    yChannelSelector: null,
    z: null,
    zoomAndPan: null
  },
  space: "svg",
  transform: Ch
}), Nh = wr({
  properties: {
    xLinkActuate: null,
    xLinkArcRole: null,
    xLinkHref: null,
    xLinkRole: null,
    xLinkShow: null,
    xLinkTitle: null,
    xLinkType: null
  },
  space: "xlink",
  transform(e, n) {
    return "xlink:" + n.slice(5).toLowerCase();
  }
}), Ah = wr({
  attributes: { xmlnsxlink: "xmlns:xlink" },
  properties: { xmlnsXLink: null, xmlns: null },
  space: "xmlns",
  transform: Th
}), Ih = wr({
  properties: { xmlBase: null, xmlLang: null, xmlSpace: null },
  space: "xml",
  transform(e, n) {
    return "xml:" + n.slice(3).toLowerCase();
  }
}), Bk = {
  classId: "classID",
  dataType: "datatype",
  itemId: "itemID",
  strokeDashArray: "strokeDasharray",
  strokeDashOffset: "strokeDashoffset",
  strokeLineCap: "strokeLinecap",
  strokeLineJoin: "strokeLinejoin",
  strokeMiterLimit: "strokeMiterlimit",
  typeOf: "typeof",
  xLinkActuate: "xlinkActuate",
  xLinkArcRole: "xlinkArcrole",
  xLinkHref: "xlinkHref",
  xLinkRole: "xlinkRole",
  xLinkShow: "xlinkShow",
  xLinkTitle: "xlinkTitle",
  xLinkType: "xlinkType",
  xmlnsXLink: "xmlnsXlink"
}, Uk = /[A-Z]/g, tf = /-[a-z]/g, $k = /^data[-\w.:]+$/i;
function jk(e, n) {
  const t = os(n);
  let r = n, i = Ge;
  if (t in e.normal)
    return e.property[e.normal[t]];
  if (t.length > 4 && t.slice(0, 4) === "data" && $k.test(n)) {
    if (n.charAt(4) === "-") {
      const l = n.slice(5).replace(tf, Vk);
      r = "data" + l.charAt(0).toUpperCase() + l.slice(1);
    } else {
      const l = n.slice(4);
      if (!tf.test(l)) {
        let o = l.replace(Uk, Hk);
        o.charAt(0) !== "-" && (o = "-" + o), n = "data" + o;
      }
    }
    i = vu;
  }
  return new i(r, n);
}
function Hk(e) {
  return "-" + e.toLowerCase();
}
function Vk(e) {
  return e.charAt(1).toUpperCase();
}
const Wk = _h([bh, zk, Nh, Ah, Ih], "html"), wu = _h([bh, Fk, Nh, Ah, Ih], "svg");
function Kk(e) {
  return e.join(" ").trim();
}
var rf = /\/\*(?:[^*]|\*(?!\/))*\*\//g, Gk = /\n/g, Qk = /^\s*/, qk = /^(\*?[-#/*\\\w]+(\[[0-9a-z_-]+\])?)\s*/, Yk = /^:\s*/, Xk = /^((?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|url\((?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|[^)]*)\)|[^};])+)/, Zk = /^[;\s]*/, Jk = `
`, lf = "/", of = "*", Dr = "", ev = "comment", nv = "declaration";
function tv(e, n) {
  if (typeof e != "string")
    throw new TypeError("First argument must be a string");
  if (!e) return [];
  n = n || {};
  var t = 1, r = 1;
  function i(g) {
    var v = g.match(Gk);
    v && (t += v.length);
    var b = g.lastIndexOf(Jk);
    r = ~b ? g.length - b : r + g.length;
  }
  function l() {
    var g = { line: t, column: r };
    return function(v) {
      return v.position = new o(g), u(), v;
    };
  }
  function o(g) {
    this.start = g, this.end = { line: t, column: r }, this.source = n.source;
  }
  o.prototype.content = e;
  function a(g) {
    var v = new Error(
      n.source + ":" + t + ":" + r + ": " + g
    );
    if (v.reason = g, v.filename = n.source, v.line = t, v.column = r, v.source = e, !n.silent) throw v;
  }
  function s(g) {
    var v = g.exec(e);
    if (v) {
      var b = v[0];
      return i(b), e = e.slice(b.length), v;
    }
  }
  function u() {
    s(Qk);
  }
  function c(g) {
    for (var v; v = f(); )
      g.push(v);
    return g;
  }
  function f() {
    var g = l();
    if (!(lf != e.charAt(0) || of != e.charAt(1))) {
      for (var v = 2; Dr != e.charAt(v) && (of != e.charAt(v) || lf != e.charAt(v + 1)); )
        ++v;
      if (v += 2, Dr === e.charAt(v - 1))
        return a("End of comment missing");
      var b = e.slice(2, v - 2);
      return r += 2, i(b), e = e.slice(v), r += 2, g({
        type: ev,
        comment: b
      });
    }
  }
  function d() {
    var g = l(), v = s(qk);
    if (v) {
      if (f(), !s(Yk)) return a("property missing ':'");
      var b = s(Xk), h = g({
        type: nv,
        property: v[0].replace(rf, Dr).trim(),
        value: b ? b[0].replace(rf, Dr).trim() : Dr
      });
      return s(Zk), h;
    }
  }
  function p() {
    var g = [];
    c(g);
    for (var v; v = d(); )
      g.push(v), c(g);
    return g;
  }
  return u(), p();
}
function rv(e, n) {
  let t = null;
  if (!e || typeof e != "string") return t;
  const r = tv(e), i = typeof n == "function";
  return r.forEach((l) => {
    if (l.type !== "declaration") return;
    const { property: o, value: a } = l;
    i ? n(o, a, l) : a && (t = t ?? {}, t[o] = a);
  }), t;
}
const Rh = Oh("end"), xu = Oh("start");
function Oh(e) {
  return n;
  function n(t) {
    const r = t && t.position && t.position[e] || {};
    if (typeof r.line == "number" && r.line > 0 && typeof r.column == "number" && r.column > 0)
      return {
        line: r.line,
        column: r.column,
        offset: typeof r.offset == "number" && r.offset > -1 ? r.offset : void 0
      };
  }
}
function iv(e) {
  const n = xu(e), t = Rh(e);
  if (n && t)
    return { start: n, end: t };
}
function Zr(e) {
  return !e || typeof e != "object" ? "" : "position" in e || "type" in e ? af(e.position) : "start" in e || "end" in e ? af(e) : "line" in e || "column" in e ? us(e) : "";
}
function us(e) {
  return sf(e && e.line) + ":" + sf(e && e.column);
}
function af(e) {
  return us(e && e.start) + "-" + us(e && e.end);
}
function sf(e) {
  return e && typeof e == "number" ? e : 1;
}
class go extends Error {
  /**
   * Create a message for `reason`.
   *
   * > 🪦 **Note**: also has obsolete signatures.
   *
   * @overload
   * @param {string} reason
   *   Reason for message, should use markdown.
   * @param {Options | null | undefined} [options]
   *   Configuration (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {string} reason
   *   Reason for message, should use markdown.
   * @param {Node | NodeLike | null | undefined} parent
   *   Node or node-like, used for `ancestors` and `place`.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {string} reason
   *   Reason for message, should use markdown.
   * @param {Point | Position | null | undefined} place
   *   Place of message.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {string} reason
   *   Reason for message, should use markdown.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {Error | VFileMessage} cause
   *   Original error cause of the message.
   * @param {Node | NodeLike | null | undefined} parent
   *   Node or node-like, used for `ancestors` and `place`.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {Error | VFileMessage} cause
   *   Original error cause of the message.
   * @param {Point | Position | null | undefined} place
   *   Place of message.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @overload
   * @param {Error | VFileMessage} cause
   *   Original error cause of the message.
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (optional).
   * @returns
   *   Instance of `VFileMessage`.
   *
   * @param {Error | VFileMessage | string} causeOrReason
   *   Reason for message, should use markdown.
   * @param {Node | NodeLike | Options | Point | Position | string | null | undefined} [optionsOrParentOrPlace]
   *   Configuration (optional).
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (example:
   *   `'my-package:my-rule'` or `'my-rule'`).
   * @returns
   *   Instance of `VFileMessage`.
   */
  // eslint-disable-next-line complexity
  constructor(n, t, r) {
    super(), typeof t == "string" && (r = t, t = void 0);
    let i = "", l = {}, o = !1;
    if (t && ("line" in t && "column" in t ? l = { place: t } : "start" in t && "end" in t ? l = { place: t } : "type" in t ? l = {
      ancestors: [t],
      place: t.position
    } : l = { ...t }), typeof n == "string" ? i = n : !l.cause && n && (o = !0, i = n.message, l.cause = n), !l.ruleId && !l.source && typeof r == "string") {
      const s = r.indexOf(":");
      s === -1 ? l.ruleId = r : (l.source = r.slice(0, s), l.ruleId = r.slice(s + 1));
    }
    if (!l.place && l.ancestors) {
      const s = l.ancestors[l.ancestors.length - 1];
      s && (l.place = s.position);
    }
    const a = l.place && "start" in l.place ? l.place.start : l.place;
    this.ancestors = l.ancestors || void 0, this.cause = l.cause || void 0, this.column = a ? a.column : void 0, this.fatal = void 0, this.file = "", this.message = i, this.line = a ? a.line : void 0, this.name = Zr(l.place) || "1:1", this.place = l.place || void 0, this.reason = this.message, this.ruleId = l.ruleId || void 0, this.source = l.source || void 0, this.stack = o && l.cause && typeof l.cause.stack == "string" ? l.cause.stack : "", this.actual = void 0, this.expected = void 0, this.note = void 0, this.url = void 0;
  }
}
Object.defineProperties(go.prototype, {
  file: { configurable: !0, enumerable: !0, value: "", writable: !0 },
  name: { configurable: !0, enumerable: !0, value: "", writable: !0 },
  reason: { configurable: !0, enumerable: !0, value: "", writable: !0 },
  message: { configurable: !0, enumerable: !0, value: "", writable: !0 },
  stack: { configurable: !0, enumerable: !0, value: "", writable: !0 },
  column: { configurable: !0, enumerable: !0, writable: !0 },
  line: { configurable: !0, enumerable: !0, writable: !0 },
  ancestors: { configurable: !0, enumerable: !0, writable: !0 },
  cause: { configurable: !0, enumerable: !0, writable: !0 },
  fatal: { configurable: !0, enumerable: !0, writable: !0 },
  place: { configurable: !0, enumerable: !0, writable: !0 },
  ruleId: { configurable: !0, enumerable: !0, writable: !0 },
  source: { configurable: !0, enumerable: !0, writable: !0 }
});
const Eu = {}.hasOwnProperty, lv = /* @__PURE__ */ new Map(), ov = /[A-Z]/g, av = /-([a-z])/g, sv = /* @__PURE__ */ new Set(["table", "tbody", "thead", "tfoot", "tr"]), uv = /* @__PURE__ */ new Set(["td", "th"]), Lh = "https://github.com/syntax-tree/hast-util-to-jsx-runtime";
function Mh(e, n) {
  if (!n || n.Fragment === void 0)
    throw new TypeError("Expected `Fragment` in options");
  const t = n.filePath || void 0;
  let r;
  if (n.development) {
    if (typeof n.jsxDEV != "function")
      throw new TypeError(
        "Expected `jsxDEV` in options when `development: true`"
      );
    r = yv(t, n.jsxDEV);
  } else {
    if (typeof n.jsx != "function")
      throw new TypeError("Expected `jsx` in production options");
    if (typeof n.jsxs != "function")
      throw new TypeError("Expected `jsxs` in production options");
    r = mv(t, n.jsx, n.jsxs);
  }
  const i = {
    Fragment: n.Fragment,
    ancestors: [],
    components: n.components || {},
    create: r,
    elementAttributeNameCase: n.elementAttributeNameCase || "react",
    evaluater: n.createEvaluater ? n.createEvaluater() : void 0,
    filePath: t,
    ignoreInvalidStyle: n.ignoreInvalidStyle || !1,
    passKeys: n.passKeys !== !1,
    passNode: n.passNode || !1,
    schema: n.space === "svg" ? wu : Wk,
    stylePropertyNameCase: n.stylePropertyNameCase || "dom",
    tableCellAlignToStyle: n.tableCellAlignToStyle !== !1
  }, l = Ph(i, e, void 0);
  return l && typeof l != "string" ? l : i.create(
    e,
    i.Fragment,
    { children: l || void 0 },
    void 0
  );
}
function Ph(e, n, t) {
  if (n.type === "element")
    return cv(e, n, t);
  if (n.type === "mdxFlowExpression" || n.type === "mdxTextExpression")
    return fv(e, n);
  if (n.type === "mdxJsxFlowElement" || n.type === "mdxJsxTextElement")
    return dv(e, n, t);
  if (n.type === "mdxjsEsm")
    return pv(e, n);
  if (n.type === "root")
    return hv(e, n, t);
  if (n.type === "text")
    return gv(e, n);
}
function cv(e, n, t) {
  const r = e.schema;
  let i = r;
  n.tagName.toLowerCase() === "svg" && r.space === "html" && (i = wu, e.schema = i), e.ancestors.push(n);
  const l = zh(e, n.tagName, !1), o = kv(e, n);
  let a = _u(e, n);
  return sv.has(n.tagName) && (a = a.filter(function(s) {
    return typeof s == "string" ? !Pk(s) : !0;
  })), Dh(e, o, l, n), Su(o, a), e.ancestors.pop(), e.schema = r, e.create(n, l, o, t);
}
function fv(e, n) {
  if (n.data && n.data.estree && e.evaluater) {
    const r = n.data.estree.body[0];
    return r.type, /** @type {Child | undefined} */
    e.evaluater.evaluateExpression(r.expression);
  }
  vi(e, n.position);
}
function pv(e, n) {
  if (n.data && n.data.estree && e.evaluater)
    return (
      /** @type {Child | undefined} */
      e.evaluater.evaluateProgram(n.data.estree)
    );
  vi(e, n.position);
}
function dv(e, n, t) {
  const r = e.schema;
  let i = r;
  n.name === "svg" && r.space === "html" && (i = wu, e.schema = i), e.ancestors.push(n);
  const l = n.name === null ? e.Fragment : zh(e, n.name, !0), o = vv(e, n), a = _u(e, n);
  return Dh(e, o, l, n), Su(o, a), e.ancestors.pop(), e.schema = r, e.create(n, l, o, t);
}
function hv(e, n, t) {
  const r = {};
  return Su(r, _u(e, n)), e.create(n, e.Fragment, r, t);
}
function gv(e, n) {
  return n.value;
}
function Dh(e, n, t, r) {
  typeof t != "string" && t !== e.Fragment && e.passNode && (n.node = r);
}
function Su(e, n) {
  if (n.length > 0) {
    const t = n.length > 1 ? n : n[0];
    t && (e.children = t);
  }
}
function mv(e, n, t) {
  return r;
  function r(i, l, o, a) {
    const u = Array.isArray(o.children) ? t : n;
    return a ? u(l, o, a) : u(l, o);
  }
}
function yv(e, n) {
  return t;
  function t(r, i, l, o) {
    const a = Array.isArray(l.children), s = xu(r);
    return n(
      i,
      l,
      o,
      a,
      {
        columnNumber: s ? s.column - 1 : void 0,
        fileName: e,
        lineNumber: s ? s.line : void 0
      },
      void 0
    );
  }
}
function kv(e, n) {
  const t = {};
  let r, i;
  for (i in n.properties)
    if (i !== "children" && Eu.call(n.properties, i)) {
      const l = wv(e, i, n.properties[i]);
      if (l) {
        const [o, a] = l;
        e.tableCellAlignToStyle && o === "align" && typeof a == "string" && uv.has(n.tagName) ? r = a : t[o] = a;
      }
    }
  if (r) {
    const l = (
      /** @type {Style} */
      t.style || (t.style = {})
    );
    l[e.stylePropertyNameCase === "css" ? "text-align" : "textAlign"] = r;
  }
  return t;
}
function vv(e, n) {
  const t = {};
  for (const r of n.attributes)
    if (r.type === "mdxJsxExpressionAttribute")
      if (r.data && r.data.estree && e.evaluater) {
        const l = r.data.estree.body[0];
        l.type;
        const o = l.expression;
        o.type;
        const a = o.properties[0];
        a.type, Object.assign(
          t,
          e.evaluater.evaluateExpression(a.argument)
        );
      } else
        vi(e, n.position);
    else {
      const { name: i } = r;
      let l;
      if (r.value && typeof r.value == "object")
        if (r.value.data && r.value.data.estree && e.evaluater) {
          const a = r.value.data.estree.body[0];
          a.type, l = e.evaluater.evaluateExpression(a.expression);
        } else
          vi(e, n.position);
      else
        l = r.value === null ? !0 : r.value;
      t[i] = /** @type {Props[keyof Props]} */
      l;
    }
  return t;
}
function _u(e, n) {
  const t = [];
  let r = -1;
  const i = e.passKeys ? /* @__PURE__ */ new Map() : lv;
  for (; ++r < n.children.length; ) {
    const l = n.children[r];
    let o;
    if (e.passKeys) {
      const s = l.type === "element" ? l.tagName : l.type === "mdxJsxFlowElement" || l.type === "mdxJsxTextElement" ? l.name : void 0;
      if (s) {
        const u = i.get(s) || 0;
        o = s + "-" + u, i.set(s, u + 1);
      }
    }
    const a = Ph(e, l, o);
    a !== void 0 && t.push(a);
  }
  return t;
}
function wv(e, n, t) {
  if (t == null || typeof t == "number" && Number.isNaN(t))
    return;
  const r = jk(e.schema, n);
  return Array.isArray(t) && (t = r.commaSeparated ? Ik(t) : Kk(t)), r.property === "style" ? ["style", typeof t == "object" ? e.stylePropertyNameCase === "dom" ? t : Ev(t) : xv(e, String(t))] : [
    e.elementAttributeNameCase === "react" && r.space ? Bk[r.property] || r.property : r.attribute,
    t
  ];
}
function xv(e, n) {
  const t = {};
  try {
    rv(n, function(r, i) {
      if (r && i) {
        let l = r;
        l.slice(0, 2) !== "--" && (l = l.toLowerCase(), e.stylePropertyNameCase === "dom" && (l.slice(0, 4) === "-ms-" && (l = l.slice(1)), l = l.replace(av, bv))), t[l] = i;
      }
    });
  } catch (r) {
    if (e.ignoreInvalidStyle)
      return {};
    const i = (
      /** @type {Error} */
      r
    ), l = new go("Cannot parse `style` attribute", {
      ancestors: e.ancestors,
      cause: i,
      ruleId: "style",
      source: "hast-util-to-jsx-runtime"
    });
    throw l.file = e.filePath || void 0, l.url = Lh + "#cannot-parse-style-attribute", l;
  }
  return t;
}
function zh(e, n, t) {
  let r;
  if (!t)
    r = { type: "Literal", value: n };
  else if (n.includes(".")) {
    const i = n.split(".");
    let l = -1, o;
    for (; ++l < i.length; ) {
      const a = Jc(i[l]) ? { type: "Identifier", name: i[l] } : { type: "Literal", value: i[l] };
      o = o ? {
        type: "MemberExpression",
        object: o,
        property: a,
        computed: !!(l && a.type === "Literal"),
        optional: !1
      } : a;
    }
    r = o;
  } else
    r = Jc(n) && !/^[a-z]/.test(n) ? { type: "Identifier", name: n } : { type: "Literal", value: n };
  if (r.type === "Literal") {
    const i = (
      /** @type {string | number} */
      r.value
    );
    return Eu.call(e.components, i) ? e.components[i] : i;
  }
  if (e.evaluater)
    return e.evaluater.evaluateExpression(r);
  vi(e);
}
function vi(e, n) {
  const t = new go(
    "Cannot handle MDX estrees without `createEvaluater`",
    {
      ancestors: e.ancestors,
      place: n,
      ruleId: "mdx-estree",
      source: "hast-util-to-jsx-runtime"
    }
  );
  throw t.file = e.filePath || void 0, t.url = Lh + "#cannot-handle-mdx-estrees-without-createevaluater", t;
}
function Ev(e) {
  const n = {};
  let t;
  for (t in e)
    Eu.call(e, t) && (n[Sv(t)] = e[t]);
  return n;
}
function Sv(e) {
  if (e.slice(0, 2) === "--") return e;
  let n = e.replace(ov, _v);
  return n.slice(0, 3) === "ms-" && (n = "-" + n), n;
}
function _v(e) {
  return "-" + e.toLowerCase();
}
function bv(e, n) {
  return n.toUpperCase();
}
const Jo = {
  action: ["form"],
  cite: ["blockquote", "del", "ins", "q"],
  data: ["object"],
  formAction: ["button", "input"],
  href: ["a", "area", "base", "link"],
  icon: ["menuitem"],
  itemId: null,
  manifest: ["html"],
  ping: ["a", "area"],
  poster: ["video"],
  src: [
    "audio",
    "embed",
    "iframe",
    "img",
    "input",
    "script",
    "source",
    "track",
    "video"
  ]
}, Cv = {};
function mo(e, n) {
  const t = Cv, r = typeof t.includeImageAlt == "boolean" ? t.includeImageAlt : !0, i = typeof t.includeHtml == "boolean" ? t.includeHtml : !0;
  return Fh(e, r, i);
}
function Fh(e, n, t) {
  if (Tv(e)) {
    if ("value" in e)
      return e.type === "html" && !t ? "" : e.value;
    if (n && "alt" in e && e.alt)
      return e.alt;
    if ("children" in e)
      return uf(e.children, n, t);
  }
  return Array.isArray(e) ? uf(e, n, t) : "";
}
function uf(e, n, t) {
  const r = [];
  let i = -1;
  for (; ++i < e.length; )
    r[i] = Fh(e[i], n, t);
  return r.join("");
}
function Tv(e) {
  return !!(e && typeof e == "object");
}
const cf = document.createElement("i");
function bu(e) {
  const n = "&" + e + ";";
  cf.innerHTML = n;
  const t = cf.textContent;
  return t.charCodeAt(t.length - 1) === 59 && e !== "semi" || t === n ? !1 : t;
}
function vn(e, n, t, r) {
  const i = e.length;
  let l = 0, o;
  if (n < 0 ? n = -n > i ? 0 : i + n : n = n > i ? i : n, t = t > 0 ? t : 0, r.length < 1e4)
    o = Array.from(r), o.unshift(n, t), e.splice(...o);
  else
    for (t && e.splice(n, t); l < r.length; )
      o = r.slice(l, l + 1e4), o.unshift(n, 0), e.splice(...o), l += 1e4, n += 1e4;
}
function an(e, n) {
  return e.length > 0 ? (vn(e, e.length, 0, n), e) : n;
}
const ff = {}.hasOwnProperty;
function Bh(e) {
  const n = {};
  let t = -1;
  for (; ++t < e.length; )
    Nv(n, e[t]);
  return n;
}
function Nv(e, n) {
  let t;
  for (t in n) {
    const i = (ff.call(e, t) ? e[t] : void 0) || (e[t] = {}), l = n[t];
    let o;
    if (l)
      for (o in l) {
        ff.call(i, o) || (i[o] = []);
        const a = l[o];
        Av(
          // @ts-expect-error Looks like a list.
          i[o],
          Array.isArray(a) ? a : a ? [a] : []
        );
      }
  }
}
function Av(e, n) {
  let t = -1;
  const r = [];
  for (; ++t < n.length; )
    (n[t].add === "after" ? e : r).push(n[t]);
  vn(e, 0, 0, r);
}
function Uh(e, n) {
  const t = Number.parseInt(e, n);
  return (
    // C0 except for HT, LF, FF, CR, space.
    t < 9 || t === 11 || t > 13 && t < 32 || // Control character (DEL) of C0, and C1 controls.
    t > 126 && t < 160 || // Lone high surrogates and low surrogates.
    t > 55295 && t < 57344 || // Noncharacters.
    t > 64975 && t < 65008 || /* eslint-disable no-bitwise */
    (t & 65535) === 65535 || (t & 65535) === 65534 || /* eslint-enable no-bitwise */
    // Out of range
    t > 1114111 ? "�" : String.fromCodePoint(t)
  );
}
function wn(e) {
  return e.replace(/[\t\n\r ]+/g, " ").replace(/^ | $/g, "").toLowerCase().toUpperCase();
}
const Ne = ht(/[A-Za-z]/), Ae = ht(/[\dA-Za-z]/), Iv = ht(/[#-'*+\--9=?A-Z^-~]/);
function Vl(e) {
  return (
    // Special whitespace codes (which have negative values), C0 and Control
    // character DEL
    e !== null && (e < 32 || e === 127)
  );
}
const cs = ht(/\d/), Rv = ht(/[\dA-Fa-f]/), $h = ht(/[!-/:-@[-`{-~]/);
function V(e) {
  return e !== null && e < -2;
}
function se(e) {
  return e !== null && (e < 0 || e === 32);
}
function Y(e) {
  return e === -2 || e === -1 || e === 32;
}
const Ni = ht(new RegExp("\\p{P}|\\p{S}", "u")), Rt = ht(/\s/);
function ht(e) {
  return n;
  function n(t) {
    return t !== null && t > -1 && e.test(String.fromCharCode(t));
  }
}
function xr(e) {
  const n = [];
  let t = -1, r = 0, i = 0;
  for (; ++t < e.length; ) {
    const l = e.charCodeAt(t);
    let o = "";
    if (l === 37 && Ae(e.charCodeAt(t + 1)) && Ae(e.charCodeAt(t + 2)))
      i = 2;
    else if (l < 128)
      /[!#$&-;=?-Z_a-z~]/.test(String.fromCharCode(l)) || (o = String.fromCharCode(l));
    else if (l > 55295 && l < 57344) {
      const a = e.charCodeAt(t + 1);
      l < 56320 && a > 56319 && a < 57344 ? (o = String.fromCharCode(l, a), i = 1) : o = "�";
    } else
      o = String.fromCharCode(l);
    o && (n.push(e.slice(r, t), encodeURIComponent(o)), r = t + i + 1, o = ""), i && (t += i, i = 0);
  }
  return n.join("") + e.slice(r);
}
function te(e, n, t, r) {
  const i = r ? r - 1 : 1 / 0;
  let l = 0;
  return o;
  function o(s) {
    return Y(s) ? (e.enter(t), a(s)) : n(s);
  }
  function a(s) {
    return Y(s) && l++ < i ? (e.consume(s), a) : (e.exit(t), n(s));
  }
}
function jh(e, n, t, r, i, l) {
  let o = 0;
  return a;
  function a(c) {
    return Y(c) ? (e.enter(r), s(c)) : u(c);
  }
  function s(c) {
    return Y(c) && o < l ? (e.consume(c), o++, s) : (e.exit(r), u(c));
  }
  function u(c) {
    return o >= i ? n(c) : t(c);
  }
}
const Ov = {
  tokenize: Lv
};
function Lv(e) {
  const n = e.attempt(this.parser.constructs.contentInitial, r, i);
  let t;
  return n;
  function r(a) {
    if (a === null) {
      e.consume(a);
      return;
    }
    return e.enter("lineEnding"), e.consume(a), e.exit("lineEnding"), te(e, n, "linePrefix");
  }
  function i(a) {
    return e.enter("paragraph"), l(a);
  }
  function l(a) {
    const s = e.enter("chunkText", {
      contentType: "text",
      previous: t
    });
    return t && (t.next = s), t = s, o(a);
  }
  function o(a) {
    if (a === null) {
      e.exit("chunkText"), e.exit("paragraph"), e.consume(a);
      return;
    }
    return V(a) ? (e.consume(a), e.exit("chunkText"), l) : (e.consume(a), o);
  }
}
let Wl = class {
  /**
   * Create a new edit map.
   *
   * @returns
   *   New instance.
   */
  constructor() {
    this.index = /* @__PURE__ */ new Map(), this.map = [];
  }
  /**
   * Create an edit: a remove and/or add at a certain place.
   *
   * @param {number} index
   *   Index at which to apply the edit.
   * @param {number} remove
   *   Count of items to remove at the index.
   * @param {Array<Event>} add
   *   Items to add at the index.
   * @returns {undefined}
   *   Nothing.
   */
  add(n, t, r) {
    pf(this, n, t, r, !1);
  }
  /**
   * Create an edit: but insert `add` before existing additions, instead of
   * after them.
   *
   * @param {number} index
   *   Index at which to apply the edit.
   * @param {number} remove
   *   Count of items to remove at the index.
   * @param {Array<Event>} add
   *   Items to add at the index.
   * @returns {undefined}
   *   Nothing.
   */
  addBefore(n, t, r) {
    pf(this, n, t, r, !0);
  }
  /**
   * Done, change the events.
   *
   * @param {Array<Event>} events
   *   List of events to apply the edits to.
   * @returns {undefined}
   *   Nothing.
   */
  consume(n) {
    if (this.map.sort(function(l, o) {
      return l[0] - o[0];
    }), this.map.length === 0)
      return;
    let t = this.map.length;
    const r = [];
    for (; t > 0; )
      t -= 1, r.push(n.slice(this.map[t][0] + this.map[t][1]), this.map[t][2]), n.length = this.map[t][0];
    r.push(n.slice()), n.length = 0;
    let i = r.pop();
    for (; i; ) {
      for (const l of i)
        n.push(l);
      i = r.pop();
    }
    this.map.length = 0, this.index.clear();
  }
};
function pf(e, n, t, r, i) {
  if (t === 0 && r.length === 0)
    return;
  const l = e.index.get(n);
  if (l) {
    l[1] += t, i ? (r.push(...l[2]), l[2] = r) : l[2].push(...r);
    return;
  }
  const o = [n, t, r];
  e.map.push(o), e.index.set(n, o);
}
const Mv = {
  tokenize: Pv
}, df = {
  tokenize: Dv
};
function Pv(e) {
  const n = this, t = [];
  let r = 0, i, l, o;
  return a;
  function a(y) {
    if (r < t.length) {
      const S = t[r];
      return n.containerState = S[1], e.attempt(S[0].continuation, s, u)(y);
    }
    return u(y);
  }
  function s(y) {
    if (r++, n.containerState._closeFlow) {
      n.containerState._closeFlow = void 0, i && m();
      const S = n.events.length;
      let T = S, x;
      for (; T--; )
        if (n.events[T][0] === "exit" && n.events[T][1].type === "chunkFlow") {
          x = n.events[T][1].end;
          break;
        }
      h(r);
      let I = S;
      for (; I < n.events.length; )
        n.events[I][1].end = {
          ...x
        }, I++;
      const R = new Wl();
      return R.add(T + 1, 0, n.events.slice(S)), R.add(S, I - S, []), R.consume(n.events), u(y);
    }
    return a(y);
  }
  function u(y) {
    if (r === t.length) {
      if (!i)
        return d(y);
      if (i.currentConstruct && i.currentConstruct.concrete)
        return g(y);
      n.interrupt = !!(i.currentConstruct && !i._gfmTableDynamicInterruptHack);
    }
    return n.containerState = {}, e.check(df, c, f)(y);
  }
  function c(y) {
    return i && m(), h(r), d(y);
  }
  function f(y) {
    return n.parser.lazy[n.now().line] = r !== t.length, o = n.now().offset, g(y);
  }
  function d(y) {
    return n.containerState = {}, e.attempt(df, p, g)(y);
  }
  function p(y) {
    return r++, t.push([n.currentConstruct, n.containerState]), d(y);
  }
  function g(y) {
    if (y === null) {
      i && m(), h(0), e.consume(y);
      return;
    }
    return i = i || n.parser.flow(n.now()), e.enter("chunkFlow", {
      _tokenizer: i,
      contentType: "flow",
      previous: l
    }), v(y);
  }
  function v(y) {
    if (y === null) {
      b(e.exit("chunkFlow"), !0), h(0), e.consume(y);
      return;
    }
    return V(y) ? (e.consume(y), b(e.exit("chunkFlow")), r = 0, n.interrupt = void 0, a) : (e.consume(y), v);
  }
  function b(y, S) {
    const T = n.sliceStream(y);
    if (S && T.push(null), y.previous = l, l && (l.next = y), l = y, i.defineSkip(y.start), i.write(T), n.parser.lazy[y.start.line]) {
      let x = i.events.length;
      for (; x--; )
        if (
          // The token starts before the line ending…
          i.events[x][1].start.offset < o && // …and either is not ended yet…
          (!i.events[x][1].end || // …or ends after it.
          i.events[x][1].end.offset > o)
        )
          return;
      const I = n.events.length;
      let R = I, j, _;
      for (; R--; )
        if (n.events[R][0] === "exit" && n.events[R][1].type === "chunkFlow") {
          if (j) {
            _ = n.events[R][1].end;
            break;
          }
          j = !0;
        }
      for (h(r), x = I; x < n.events.length; )
        n.events[x][1].end = {
          ..._
        }, x++;
      const P = new Wl();
      P.add(R + 1, 0, n.events.slice(I)), P.add(I, x - I, []), P.consume(n.events);
    }
  }
  function h(y) {
    let S = t.length;
    for (; S-- > y; ) {
      const T = t[S];
      n.containerState = T[1], T[0].exit.call(n, e);
    }
    t.length = y;
  }
  function m() {
    i.write([null]), l = void 0, i = void 0, n.containerState._closeFlow = void 0;
  }
}
function Dv(e, n, t) {
  return te(e, e.attempt(this.parser.constructs.document, n, t), "linePrefix", this.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4);
}
function ct(e) {
  if (e === null || se(e) || Rt(e))
    return 1;
  if (Ni(e))
    return 2;
}
function yo(e, n, t) {
  const r = [];
  let i = -1;
  for (; ++i < e.length; ) {
    const l = e[i].resolveAll;
    l && !r.includes(l) && (n = l(n, t), r.push(l));
  }
  return n;
}
const fs = {
  name: "attention",
  resolveAll: zv,
  tokenize: Fv
};
function zv(e, n) {
  let t = -1, r;
  for (; ++t < e.length; )
    if (e[t][0] === "enter" && e[t][1].type === "attentionSequence" && e[t][1]._close) {
      let i = t;
      for (; i--; )
        if (e[i][0] === "exit" && e[i][1].type === "attentionSequence" && e[i][1]._open && // If the markers are the same:
        n.sliceSerialize(e[i][1]).charCodeAt(0) === n.sliceSerialize(e[t][1]).charCodeAt(0)) {
          if ((e[i][1]._close || e[t][1]._open) && (e[t][1].end.offset - e[t][1].start.offset) % 3 && !((e[i][1].end.offset - e[i][1].start.offset + e[t][1].end.offset - e[t][1].start.offset) % 3))
            continue;
          const l = e[i][1].end.offset - e[i][1].start.offset > 1 && e[t][1].end.offset - e[t][1].start.offset > 1 ? 2 : 1, o = {
            ...e[i][1].end
          }, a = {
            ...e[t][1].start
          };
          hf(o, -l), hf(a, l);
          const s = {
            type: l > 1 ? "strongSequence" : "emphasisSequence",
            start: o,
            end: {
              ...e[i][1].end
            }
          }, u = {
            type: l > 1 ? "strongSequence" : "emphasisSequence",
            start: {
              ...e[t][1].start
            },
            end: a
          }, c = {
            type: l > 1 ? "strongText" : "emphasisText",
            start: {
              ...e[i][1].end
            },
            end: {
              ...e[t][1].start
            }
          }, f = {
            type: l > 1 ? "strong" : "emphasis",
            start: {
              ...s.start
            },
            end: {
              ...u.end
            }
          };
          e[i][1].end = {
            ...s.start
          }, e[t][1].start = {
            ...u.end
          }, r = [], e[i][1].end.offset - e[i][1].start.offset && (r = an(r, [["enter", e[i][1], n], ["exit", e[i][1], n]])), r = an(r, [["enter", f, n], ["enter", s, n], ["exit", s, n], ["enter", c, n]]), r = an(r, yo(n.parser.constructs.insideSpan.null, e.slice(i + 1, t), n)), r = an(r, [["exit", c, n], ["enter", u, n], ["exit", u, n], ["exit", f, n]]);
          let d = 0;
          e[t][1].end.offset - e[t][1].start.offset && (d = 2, r = an(r, [["enter", e[t][1], n], ["exit", e[t][1], n]])), vn(e, i - 1, t - i + 3, r), t = i + r.length - d - 2;
          break;
        }
    }
  for (t = -1; ++t < e.length; )
    e[t][1].type === "attentionSequence" && (e[t][1].type = "data");
  return e;
}
function Fv(e, n) {
  const t = this.parser.constructs.attentionMarkers.null, r = this.previous, i = ct(r);
  let l;
  return o;
  function o(s) {
    return l = s, e.enter("attentionSequence"), a(s);
  }
  function a(s) {
    if (s === l)
      return e.consume(s), a;
    const u = e.exit("attentionSequence"), c = ct(s), f = !c || c === 2 && i || t.includes(s) && s !== 42 && s !== 95, d = !i || i === 2 && c || t.includes(r) && r !== 42 && r !== 95;
    return u._open = !!(l === 42 ? f : f && (i || !d)), u._close = !!(l === 42 ? d : d && (c || !f)), n(s);
  }
}
function hf(e, n) {
  e.column += n, e.offset += n, e._bufferIndex += n;
}
const Bv = {
  name: "autolink",
  tokenize: Uv
};
function Uv(e, n, t) {
  let r = 0;
  return i;
  function i(p) {
    return e.enter("autolink"), e.enter("autolinkMarker"), e.consume(p), e.exit("autolinkMarker"), e.enter("autolinkProtocol"), l;
  }
  function l(p) {
    return Ne(p) ? (e.consume(p), o) : p === 64 ? t(p) : u(p);
  }
  function o(p) {
    return p === 43 || p === 45 || p === 46 || Ae(p) ? (r = 1, a(p)) : u(p);
  }
  function a(p) {
    return p === 58 ? (e.consume(p), r = 0, s) : (p === 43 || p === 45 || p === 46 || Ae(p)) && r++ < 32 ? (e.consume(p), a) : (r = 0, u(p));
  }
  function s(p) {
    return p === 62 ? (e.exit("autolinkProtocol"), e.enter("autolinkMarker"), e.consume(p), e.exit("autolinkMarker"), e.exit("autolink"), n) : p === null || p === 32 || p === 60 || Vl(p) ? t(p) : (e.consume(p), s);
  }
  function u(p) {
    return p === 64 ? (e.consume(p), c) : Iv(p) ? (e.consume(p), u) : t(p);
  }
  function c(p) {
    return Ae(p) ? f(p) : t(p);
  }
  function f(p) {
    return p === 46 ? (e.consume(p), r = 0, c) : p === 62 ? (e.exit("autolinkProtocol").type = "autolinkEmail", e.enter("autolinkMarker"), e.consume(p), e.exit("autolinkMarker"), e.exit("autolink"), n) : d(p);
  }
  function d(p) {
    if ((p === 45 || Ae(p)) && r++ < 63) {
      const g = p === 45 ? d : f;
      return e.consume(p), g;
    }
    return t(p);
  }
}
const Ai = {
  partial: !0,
  tokenize: $v
};
function $v(e, n, t) {
  return r;
  function r(l) {
    return Y(l) ? te(e, i, "linePrefix")(l) : i(l);
  }
  function i(l) {
    return l === null || V(l) ? n(l) : t(l);
  }
}
const Hh = {
  continuation: {
    tokenize: Hv
  },
  exit: Vv,
  name: "blockQuote",
  tokenize: jv
};
function jv(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    if (o === 62) {
      const a = r.containerState;
      return a.open || (e.enter("blockQuote", {
        _container: !0
      }), a.open = !0), e.enter("blockQuotePrefix"), e.enter("blockQuoteMarker"), e.consume(o), e.exit("blockQuoteMarker"), l;
    }
    return t(o);
  }
  function l(o) {
    return Y(o) ? (e.enter("blockQuotePrefixWhitespace"), e.consume(o), e.exit("blockQuotePrefixWhitespace"), e.exit("blockQuotePrefix"), n) : (e.exit("blockQuotePrefix"), n(o));
  }
}
function Hv(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    return Y(o) ? te(e, l, "linePrefix", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4)(o) : l(o);
  }
  function l(o) {
    return e.attempt(Hh, n, t)(o);
  }
}
function Vv(e) {
  e.exit("blockQuote");
}
const Vh = {
  name: "characterEscape",
  tokenize: Wv
};
function Wv(e, n, t) {
  return r;
  function r(l) {
    return e.enter("characterEscape"), e.enter("escapeMarker"), e.consume(l), e.exit("escapeMarker"), i;
  }
  function i(l) {
    return $h(l) ? (e.enter("characterEscapeValue"), e.consume(l), e.exit("characterEscapeValue"), e.exit("characterEscape"), n) : t(l);
  }
}
const Wh = {
  name: "characterReference",
  tokenize: Kv
};
function Kv(e, n, t) {
  const r = this;
  let i = 0, l, o;
  return a;
  function a(f) {
    return e.enter("characterReference"), e.enter("characterReferenceMarker"), e.consume(f), e.exit("characterReferenceMarker"), s;
  }
  function s(f) {
    return f === 35 ? (e.enter("characterReferenceMarkerNumeric"), e.consume(f), e.exit("characterReferenceMarkerNumeric"), u) : (e.enter("characterReferenceValue"), l = 31, o = Ae, c(f));
  }
  function u(f) {
    return f === 88 || f === 120 ? (e.enter("characterReferenceMarkerHexadecimal"), e.consume(f), e.exit("characterReferenceMarkerHexadecimal"), e.enter("characterReferenceValue"), l = 6, o = Rv, c) : (e.enter("characterReferenceValue"), l = 7, o = cs, c(f));
  }
  function c(f) {
    if (f === 59 && i) {
      const d = e.exit("characterReferenceValue");
      return o === Ae && !bu(r.sliceSerialize(d)) ? t(f) : (e.enter("characterReferenceMarker"), e.consume(f), e.exit("characterReferenceMarker"), e.exit("characterReference"), n);
    }
    return o(f) && i++ < l ? (e.consume(f), c) : t(f);
  }
}
const ps = {
  partial: !0,
  tokenize: Gv
};
function Gv(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    return o === null ? t(o) : (e.enter("lineEnding"), e.consume(o), e.exit("lineEnding"), l);
  }
  function l(o) {
    return r.parser.lazy[r.now().line] ? t(o) : n(o);
  }
}
const gf = {
  concrete: !0,
  name: "codeFenced",
  tokenize: Qv
};
function Qv(e, n, t) {
  const r = this, i = {
    partial: !0,
    tokenize: T
  };
  let l = 0, o = 0, a;
  return s;
  function s(x) {
    return u(x);
  }
  function u(x) {
    const I = r.events[r.events.length - 1];
    return l = I && I[1].type === "linePrefix" ? I[2].sliceSerialize(I[1], !0).length : 0, a = x, e.enter("codeFenced"), e.enter("codeFencedFence"), e.enter("codeFencedFenceSequence"), c(x);
  }
  function c(x) {
    return x === a ? (o++, e.consume(x), c) : o < 3 ? t(x) : (e.exit("codeFencedFenceSequence"), Y(x) ? te(e, f, "whitespace")(x) : f(x));
  }
  function f(x) {
    return x === null || V(x) ? (e.exit("codeFencedFence"), r.interrupt ? n(x) : e.check(ps, v, S)(x)) : (e.enter("codeFencedFenceInfo"), e.enter("chunkString", {
      contentType: "string"
    }), d(x));
  }
  function d(x) {
    return x === null || V(x) ? (e.exit("chunkString"), e.exit("codeFencedFenceInfo"), f(x)) : Y(x) ? (e.exit("chunkString"), e.exit("codeFencedFenceInfo"), te(e, p, "whitespace")(x)) : x === 96 && x === a ? t(x) : (e.consume(x), d);
  }
  function p(x) {
    return x === null || V(x) ? f(x) : (e.enter("codeFencedFenceMeta"), e.enter("chunkString", {
      contentType: "string"
    }), g(x));
  }
  function g(x) {
    return x === null || V(x) ? (e.exit("chunkString"), e.exit("codeFencedFenceMeta"), f(x)) : x === 96 && x === a ? t(x) : (e.consume(x), g);
  }
  function v(x) {
    return e.attempt(i, S, b)(x);
  }
  function b(x) {
    return e.enter("lineEnding"), e.consume(x), e.exit("lineEnding"), h;
  }
  function h(x) {
    return l > 0 && Y(x) ? te(e, m, "linePrefix", l + 1)(x) : m(x);
  }
  function m(x) {
    return x === null || V(x) ? e.check(ps, v, S)(x) : (e.enter("codeFlowValue"), y(x));
  }
  function y(x) {
    return x === null || V(x) ? (e.exit("codeFlowValue"), m(x)) : (e.consume(x), y);
  }
  function S(x) {
    return e.exit("codeFenced"), n(x);
  }
  function T(x, I, R) {
    let j = 0;
    return _;
    function _(Q) {
      return x.enter("lineEnding"), x.consume(Q), x.exit("lineEnding"), P;
    }
    function P(Q) {
      return x.enter("codeFencedFence"), Y(Q) ? te(x, U, "linePrefix", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4)(Q) : U(Q);
    }
    function U(Q) {
      return Q === a ? (x.enter("codeFencedFenceSequence"), q(Q)) : R(Q);
    }
    function q(Q) {
      return Q === a ? (j++, x.consume(Q), q) : j >= o ? (x.exit("codeFencedFenceSequence"), Y(Q) ? te(x, Z, "whitespace")(Q) : Z(Q)) : R(Q);
    }
    function Z(Q) {
      return Q === null || V(Q) ? (x.exit("codeFencedFence"), I(Q)) : R(Q);
    }
  }
}
const ea = {
  name: "codeIndented",
  tokenize: Yv
}, qv = {
  partial: !0,
  tokenize: Xv
};
function Yv(e, n, t) {
  return r;
  function r(a) {
    return e.enter("codeIndented"), jh(e, i, t, "linePrefix", 4, 4)(a);
  }
  function i(a) {
    return a === null ? o(a) : V(a) ? e.attempt(qv, i, o)(a) : (e.enter("codeFlowValue"), l(a));
  }
  function l(a) {
    return a === null || V(a) ? (e.exit("codeFlowValue"), i(a)) : (e.consume(a), l);
  }
  function o(a) {
    return e.exit("codeIndented"), n(a);
  }
}
function Xv(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    return r.parser.lazy[r.now().line] ? t(o) : V(o) ? (e.enter("lineEnding"), e.consume(o), e.exit("lineEnding"), i) : jh(e, n, l, "linePrefix", 4, 4)(o);
  }
  function l(o) {
    return V(o) ? i(o) : t(o);
  }
}
const Zv = {
  name: "codeText",
  previous: e1,
  resolve: Jv,
  tokenize: n1
};
function Jv(e) {
  let n = e.length - 4, t = 3, r, i;
  if ((e[t][1].type === "lineEnding" || e[t][1].type === "space") && (e[n][1].type === "lineEnding" || e[n][1].type === "space")) {
    for (r = t; ++r < n; )
      if (e[r][1].type === "codeTextData") {
        e[t][1].type = "codeTextPadding", e[n][1].type = "codeTextPadding", t += 2, n -= 2;
        break;
      }
  }
  for (r = t - 1, n++; ++r <= n; )
    i === void 0 ? r !== n && e[r][1].type !== "lineEnding" && (i = r) : (r === n || e[r][1].type === "lineEnding") && (e[i][1].type = "codeTextData", r !== i + 2 && (e[i][1].end = e[r - 1][1].end, e.splice(i + 2, r - i - 2), n -= r - i - 2, r = i + 2), i = void 0);
  return e;
}
function e1(e) {
  return e !== 96 || this.events[this.events.length - 1][1].type === "characterEscape";
}
function n1(e, n, t) {
  let r = 0, i, l;
  return o;
  function o(f) {
    return e.enter("codeText"), e.enter("codeTextSequence"), a(f);
  }
  function a(f) {
    return f === 96 ? (e.consume(f), r++, a) : (e.exit("codeTextSequence"), s(f));
  }
  function s(f) {
    return f === null ? t(f) : f === 32 ? (e.enter("space"), e.consume(f), e.exit("space"), s) : f === 96 ? (l = e.enter("codeTextSequence"), i = 0, c(f)) : V(f) ? (e.enter("lineEnding"), e.consume(f), e.exit("lineEnding"), s) : (e.enter("codeTextData"), u(f));
  }
  function u(f) {
    return f === null || f === 32 || f === 96 || V(f) ? (e.exit("codeTextData"), s(f)) : (e.consume(f), u);
  }
  function c(f) {
    return f === 96 ? (e.consume(f), i++, c) : i === r ? (e.exit("codeTextSequence"), e.exit("codeText"), n(f)) : (l.type = "codeTextData", u(f));
  }
}
class t1 {
  /**
   * @param {ReadonlyArray<T> | null | undefined} [initial]
   *   Initial items (optional).
   * @returns
   *   Splice buffer.
   */
  constructor(n) {
    this.left = n ? [...n] : [], this.right = [];
  }
  /**
   * Array access;
   * does not move the cursor.
   *
   * @param {number} index
   *   Index.
   * @return {T}
   *   Item.
   */
  get(n) {
    if (n < 0 || n >= this.left.length + this.right.length)
      throw new RangeError("Cannot access index `" + n + "` in a splice buffer of size `" + (this.left.length + this.right.length) + "`");
    return n < this.left.length ? this.left[n] : this.right[this.right.length - n + this.left.length - 1];
  }
  /**
   * The length of the splice buffer, one greater than the largest index in the
   * array.
   */
  get length() {
    return this.left.length + this.right.length;
  }
  /**
   * Remove and return `list[0]`;
   * moves the cursor to `0`.
   *
   * @returns {T | undefined}
   *   Item, optional.
   */
  shift() {
    return this.setCursor(0), this.right.pop();
  }
  /**
   * Slice the buffer to get an array;
   * does not move the cursor.
   *
   * @param {number} start
   *   Start.
   * @param {number | null | undefined} [end]
   *   End (optional).
   * @returns {Array<T>}
   *   Array of items.
   */
  slice(n, t) {
    const r = t ?? Number.POSITIVE_INFINITY;
    return r < this.left.length ? this.left.slice(n, r) : n > this.left.length ? this.right.slice(this.right.length - r + this.left.length, this.right.length - n + this.left.length).reverse() : this.left.slice(n).concat(this.right.slice(this.right.length - r + this.left.length).reverse());
  }
  /**
   * Mimics the behavior of Array.prototype.splice() except for the change of
   * interface necessary to avoid segfaults when patching in very large arrays.
   *
   * This operation moves cursor is moved to `start` and results in the cursor
   * placed after any inserted items.
   *
   * @param {number} start
   *   Start;
   *   zero-based index at which to start changing the array;
   *   negative numbers count backwards from the end of the array and values
   *   that are out-of bounds are clamped to the appropriate end of the array.
   * @param {number | null | undefined} [deleteCount=0]
   *   Delete count (default: `0`);
   *   maximum number of elements to delete, starting from start.
   * @param {Array<T> | null | undefined} [items=[]]
   *   Items to include in place of the deleted items (default: `[]`).
   * @return {Array<T>}
   *   Any removed items.
   */
  splice(n, t, r) {
    const i = t || 0;
    this.setCursor(Math.trunc(n));
    const l = this.right.splice(this.right.length - i, Number.POSITIVE_INFINITY);
    return r && zr(this.left, r), l.reverse();
  }
  /**
   * Remove and return the highest-numbered item in the array, so
   * `list[list.length - 1]`;
   * Moves the cursor to `length`.
   *
   * @returns {T | undefined}
   *   Item, optional.
   */
  pop() {
    return this.setCursor(Number.POSITIVE_INFINITY), this.left.pop();
  }
  /**
   * Inserts a single item to the high-numbered side of the array;
   * moves the cursor to `length`.
   *
   * @param {T} item
   *   Item.
   * @returns {undefined}
   *   Nothing.
   */
  push(n) {
    this.setCursor(Number.POSITIVE_INFINITY), this.left.push(n);
  }
  /**
   * Inserts many items to the high-numbered side of the array.
   * Moves the cursor to `length`.
   *
   * @param {Array<T>} items
   *   Items.
   * @returns {undefined}
   *   Nothing.
   */
  pushMany(n) {
    this.setCursor(Number.POSITIVE_INFINITY), zr(this.left, n);
  }
  /**
   * Inserts a single item to the low-numbered side of the array;
   * Moves the cursor to `0`.
   *
   * @param {T} item
   *   Item.
   * @returns {undefined}
   *   Nothing.
   */
  unshift(n) {
    this.setCursor(0), this.right.push(n);
  }
  /**
   * Inserts many items to the low-numbered side of the array;
   * moves the cursor to `0`.
   *
   * @param {Array<T>} items
   *   Items.
   * @returns {undefined}
   *   Nothing.
   */
  unshiftMany(n) {
    this.setCursor(0), zr(this.right, n.reverse());
  }
  /**
   * Move the cursor to a specific position in the array. Requires
   * time proportional to the distance moved.
   *
   * If `n < 0`, the cursor will end up at the beginning.
   * If `n > length`, the cursor will end up at the end.
   *
   * @param {number} n
   *   Position.
   * @return {undefined}
   *   Nothing.
   */
  setCursor(n) {
    if (!(n === this.left.length || n > this.left.length && this.right.length === 0 || n < 0 && this.left.length === 0))
      if (n < this.left.length) {
        const t = this.left.splice(n, Number.POSITIVE_INFINITY);
        zr(this.right, t.reverse());
      } else {
        const t = this.right.splice(this.left.length + this.right.length - n, Number.POSITIVE_INFINITY);
        zr(this.left, t.reverse());
      }
  }
}
function zr(e, n) {
  let t = 0;
  if (n.length < 1e4)
    e.push(...n);
  else
    for (; t < n.length; )
      e.push(...n.slice(t, t + 1e4)), t += 1e4;
}
function Kh(e) {
  const n = {};
  let t = -1, r, i, l, o, a, s, u;
  const c = new t1(e);
  for (; ++t < c.length; ) {
    for (; t in n; )
      t = n[t];
    if (r = c.get(t), t && r[1].type === "chunkFlow" && c.get(t - 1)[1].type === "listItemPrefix" && (s = r[1]._tokenizer.events, l = 0, l < s.length && s[l][1].type === "lineEndingBlank" && (l += 2), l < s.length && s[l][1].type === "content"))
      for (; ++l < s.length && s[l][1].type !== "content"; )
        s[l][1].type === "chunkText" && (s[l][1]._isInFirstContentOfListItem = !0, l++);
    if (r[0] === "enter")
      r[1].contentType && (Object.assign(n, r1(c, t)), t = n[t], u = !0);
    else if (r[1]._container) {
      for (l = t, i = void 0; l--; )
        if (o = c.get(l), o[1].type === "lineEnding" || o[1].type === "lineEndingBlank")
          o[0] === "enter" && (i && (c.get(i)[1].type = "lineEndingBlank"), o[1].type = "lineEnding", i = l);
        else if (!(o[1].type === "linePrefix" || o[1].type === "listItemIndent")) break;
      i && (r[1].end = {
        ...c.get(i)[1].start
      }, a = c.slice(i, t), a.unshift(r), c.splice(i, t - i + 1, a));
    }
  }
  return vn(e, 0, Number.POSITIVE_INFINITY, c.slice(0)), !u;
}
function r1(e, n) {
  const t = e.get(n)[1], r = e.get(n)[2];
  let i = n - 1;
  const l = [];
  let o = t._tokenizer;
  o || (o = r.parser[t.contentType](t.start), t._contentTypeTextTrailing && (o._contentTypeTextTrailing = !0));
  const a = o.events, s = [], u = {};
  let c, f, d = -1, p = t, g = 0, v = 0;
  const b = [v];
  for (; p; ) {
    for (; e.get(++i)[1] !== p; )
      ;
    l.push(i), p._tokenizer || (c = r.sliceStream(p), p.next || c.push(null), f && o.defineSkip(p.start), p._isInFirstContentOfListItem && (o._gfmTasklistFirstContentOfListItem = !0), o.write(c), p._isInFirstContentOfListItem && (o._gfmTasklistFirstContentOfListItem = void 0)), f = p, p = p.next;
  }
  for (p = t; ++d < a.length; )
    // Find a void token that includes a break.
    a[d][0] === "exit" && a[d - 1][0] === "enter" && a[d][1].type === a[d - 1][1].type && a[d][1].start.line !== a[d][1].end.line && (v = d + 1, b.push(v), p._tokenizer = void 0, p.previous = void 0, p = p.next);
  for (o.events = [], p ? (p._tokenizer = void 0, p.previous = void 0) : b.pop(), d = b.length; d--; ) {
    const h = a.slice(b[d], b[d + 1]), m = l.pop();
    s.push([m, m + h.length - 1]), e.splice(m, 2, h);
  }
  for (s.reverse(), d = -1; ++d < s.length; )
    u[g + s[d][0]] = g + s[d][1], g += s[d][1] - s[d][0] - 1;
  return u;
}
const i1 = {
  resolve: o1,
  tokenize: a1
}, l1 = {
  partial: !0,
  tokenize: s1
};
function o1(e) {
  return Kh(e), e;
}
function a1(e, n) {
  let t;
  return r;
  function r(a) {
    return e.enter("content"), t = e.enter("chunkContent", {
      contentType: "content"
    }), i(a);
  }
  function i(a) {
    return a === null ? l(a) : V(a) ? e.check(l1, o, l)(a) : (e.consume(a), i);
  }
  function l(a) {
    return e.exit("chunkContent"), e.exit("content"), n(a);
  }
  function o(a) {
    return e.consume(a), e.exit("chunkContent"), t.next = e.enter("chunkContent", {
      contentType: "content",
      previous: t
    }), t = t.next, i;
  }
}
function s1(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    return e.exit("chunkContent"), e.enter("lineEnding"), e.consume(o), e.exit("lineEnding"), te(e, l, "linePrefix");
  }
  function l(o) {
    if (o === null || V(o))
      return t(o);
    const a = r.events[r.events.length - 1];
    return !r.parser.constructs.disable.null.includes("codeIndented") && a && a[1].type === "linePrefix" && a[2].sliceSerialize(a[1], !0).length >= 4 ? n(o) : e.interrupt(r.parser.constructs.flow, t, n)(o);
  }
}
function Gh(e, n, t, r, i, l, o, a, s) {
  const u = s || Number.POSITIVE_INFINITY;
  let c = 0;
  return f;
  function f(h) {
    return h === 60 ? (e.enter(r), e.enter(i), e.enter(l), e.consume(h), e.exit(l), d) : h === null || h === 32 || h === 41 || Vl(h) ? t(h) : (e.enter(r), e.enter(o), e.enter(a), e.enter("chunkString", {
      contentType: "string"
    }), v(h));
  }
  function d(h) {
    return h === 62 ? (e.enter(l), e.consume(h), e.exit(l), e.exit(i), e.exit(r), n) : (e.enter(a), e.enter("chunkString", {
      contentType: "string"
    }), p(h));
  }
  function p(h) {
    return h === 62 ? (e.exit("chunkString"), e.exit(a), d(h)) : h === null || h === 60 || V(h) ? t(h) : (e.consume(h), h === 92 ? g : p);
  }
  function g(h) {
    return h === 60 || h === 62 || h === 92 ? (e.consume(h), p) : p(h);
  }
  function v(h) {
    return !c && (h === null || h === 41 || se(h)) ? (e.exit("chunkString"), e.exit(a), e.exit(o), e.exit(r), n(h)) : c < u && h === 40 ? (e.consume(h), c++, v) : h === 41 ? (e.consume(h), c--, v) : h === null || h === 32 || h === 40 || Vl(h) ? t(h) : (e.consume(h), h === 92 ? b : v);
  }
  function b(h) {
    return h === 40 || h === 41 || h === 92 ? (e.consume(h), v) : v(h);
  }
}
function Qh(e, n, t, r, i, l) {
  const o = this;
  let a = 0, s;
  return u;
  function u(p) {
    return e.enter(r), e.enter(i), e.consume(p), e.exit(i), e.enter(l), c;
  }
  function c(p) {
    return a > 999 || p === null || p === 91 || p === 93 && !s || // To do: remove in the future once we’ve switched from
    // `micromark-extension-footnote` to `micromark-extension-gfm-footnote`,
    // which doesn’t need this.
    // Hidden footnotes hook.
    /* c8 ignore next 3 */
    p === 94 && !a && "_hiddenFootnoteSupport" in o.parser.constructs ? t(p) : p === 93 ? (e.exit(l), e.enter(i), e.consume(p), e.exit(i), e.exit(r), n) : V(p) ? (e.enter("lineEnding"), e.consume(p), e.exit("lineEnding"), c) : (e.enter("chunkString", {
      contentType: "string"
    }), f(p));
  }
  function f(p) {
    return p === null || p === 91 || p === 93 || V(p) || a++ > 999 ? (e.exit("chunkString"), c(p)) : (e.consume(p), s || (s = !Y(p)), p === 92 ? d : f);
  }
  function d(p) {
    return p === 91 || p === 92 || p === 93 ? (e.consume(p), a++, f) : f(p);
  }
}
function qh(e, n, t, r, i, l) {
  let o;
  return a;
  function a(d) {
    return d === 34 || d === 39 || d === 40 ? (e.enter(r), e.enter(i), e.consume(d), e.exit(i), o = d === 40 ? 41 : d, s) : t(d);
  }
  function s(d) {
    return d === o ? (e.enter(i), e.consume(d), e.exit(i), e.exit(r), n) : (e.enter(l), u(d));
  }
  function u(d) {
    return d === o ? (e.exit(l), s(o)) : d === null ? t(d) : V(d) ? (e.enter("lineEnding"), e.consume(d), e.exit("lineEnding"), te(e, u, "linePrefix")) : (e.enter("chunkString", {
      contentType: "string"
    }), c(d));
  }
  function c(d) {
    return d === o || d === null || V(d) ? (e.exit("chunkString"), u(d)) : (e.consume(d), d === 92 ? f : c);
  }
  function f(d) {
    return d === o || d === 92 ? (e.consume(d), c) : c(d);
  }
}
function Jr(e, n) {
  let t;
  return r;
  function r(i) {
    return V(i) ? (e.enter("lineEnding"), e.consume(i), e.exit("lineEnding"), t = !0, r) : Y(i) ? te(e, r, t ? "linePrefix" : "lineSuffix")(i) : n(i);
  }
}
const u1 = {
  name: "definition",
  tokenize: f1
}, c1 = {
  partial: !0,
  tokenize: p1
};
function f1(e, n, t) {
  const r = this;
  let i;
  return l;
  function l(p) {
    return e.enter("definition"), o(p);
  }
  function o(p) {
    return Qh.call(
      r,
      e,
      a,
      // Note: we don’t need to reset the way `markdown-rs` does.
      t,
      "definitionLabel",
      "definitionLabelMarker",
      "definitionLabelString"
    )(p);
  }
  function a(p) {
    return i = wn(r.sliceSerialize(r.events[r.events.length - 1][1]).slice(1, -1)), p === 58 ? (e.enter("definitionMarker"), e.consume(p), e.exit("definitionMarker"), s) : t(p);
  }
  function s(p) {
    return se(p) ? Jr(e, u)(p) : u(p);
  }
  function u(p) {
    return Gh(
      e,
      c,
      // Note: we don’t need to reset the way `markdown-rs` does.
      t,
      "definitionDestination",
      "definitionDestinationLiteral",
      "definitionDestinationLiteralMarker",
      "definitionDestinationRaw",
      "definitionDestinationString"
    )(p);
  }
  function c(p) {
    return e.attempt(c1, f, f)(p);
  }
  function f(p) {
    return Y(p) ? te(e, d, "whitespace")(p) : d(p);
  }
  function d(p) {
    return p === null || V(p) ? (e.exit("definition"), r.parser.defined.push(i), n(p)) : t(p);
  }
}
function p1(e, n, t) {
  return r;
  function r(a) {
    return se(a) ? Jr(e, i)(a) : t(a);
  }
  function i(a) {
    return qh(e, l, t, "definitionTitle", "definitionTitleMarker", "definitionTitleString")(a);
  }
  function l(a) {
    return Y(a) ? te(e, o, "whitespace")(a) : o(a);
  }
  function o(a) {
    return a === null || V(a) ? n(a) : t(a);
  }
}
const d1 = {
  name: "hardBreakEscape",
  tokenize: h1
};
function h1(e, n, t) {
  return r;
  function r(l) {
    return e.enter("hardBreakEscape"), e.consume(l), i;
  }
  function i(l) {
    return V(l) ? (e.exit("hardBreakEscape"), n(l)) : t(l);
  }
}
const g1 = {
  name: "headingAtx",
  resolve: m1,
  tokenize: y1
};
function m1(e, n) {
  let t = e.length - 2, r = 3;
  if (e[r][1].type === "whitespace" && (r += 2), t - 2 > r && e[t][1].type === "whitespace" && (t -= 2), e[t][1].type === "atxHeadingSequence" && (r === t - 1 || t - 4 > r && e[t - 2][1].type === "whitespace") && (t -= r + 1 === t ? 2 : 4), t > r) {
    const i = {
      type: "atxHeadingText",
      start: e[r][1].start,
      end: e[t][1].end
    }, l = {
      type: "chunkText",
      start: e[r][1].start,
      end: e[t][1].end,
      contentType: "text"
    };
    vn(e, r, t - r + 1, [["enter", i, n], ["enter", l, n], ["exit", l, n], ["exit", i, n]]);
  }
  return e;
}
function y1(e, n, t) {
  let r = 0;
  return i;
  function i(c) {
    return e.enter("atxHeading"), l(c);
  }
  function l(c) {
    return e.enter("atxHeadingSequence"), o(c);
  }
  function o(c) {
    return c === 35 && r++ < 6 ? (e.consume(c), o) : c === null || se(c) ? (e.exit("atxHeadingSequence"), a(c)) : t(c);
  }
  function a(c) {
    return c === 35 ? (e.enter("atxHeadingSequence"), s(c)) : c === null || V(c) ? (e.exit("atxHeading"), n(c)) : Y(c) ? te(e, a, "whitespace")(c) : (e.enter("atxHeadingText"), u(c));
  }
  function s(c) {
    return c === 35 ? (e.consume(c), s) : (e.exit("atxHeadingSequence"), a(c));
  }
  function u(c) {
    return c === null || c === 35 || se(c) ? (e.exit("atxHeadingText"), a(c)) : (e.consume(c), u);
  }
}
const Yh = [
  "address",
  "article",
  "aside",
  "base",
  "basefont",
  "blockquote",
  "body",
  "caption",
  "center",
  "col",
  "colgroup",
  "dd",
  "details",
  "dialog",
  "dir",
  "div",
  "dl",
  "dt",
  "fieldset",
  "figcaption",
  "figure",
  "footer",
  "form",
  "frame",
  "frameset",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "head",
  "header",
  "hr",
  "html",
  "iframe",
  "legend",
  "li",
  "link",
  "main",
  "menu",
  "menuitem",
  "nav",
  "noframes",
  "ol",
  "optgroup",
  "option",
  "p",
  "param",
  "search",
  "section",
  "summary",
  "table",
  "tbody",
  "td",
  "tfoot",
  "th",
  "thead",
  "title",
  "tr",
  "track",
  "ul"
], ds = ["pre", "script", "style", "textarea"], k1 = {
  concrete: !0,
  name: "htmlFlow",
  resolveTo: w1,
  tokenize: x1
}, v1 = {
  partial: !0,
  tokenize: E1
};
function w1(e) {
  let n = e.length;
  for (; n-- && !(e[n][0] === "enter" && e[n][1].type === "htmlFlow"); )
    ;
  return n > 1 && e[n - 2][1].type === "linePrefix" && (e[n][1].start = e[n - 2][1].start, e[n + 1][1].start = e[n - 2][1].start, e.splice(n - 2, 2)), e;
}
function x1(e, n, t) {
  const r = this;
  let i, l, o, a, s;
  return u;
  function u(w) {
    return c(w);
  }
  function c(w) {
    return e.enter("htmlFlow"), e.enter("htmlFlowData"), e.consume(w), f;
  }
  function f(w) {
    return w === 33 ? (e.consume(w), d) : w === 47 ? (e.consume(w), l = !0, v) : w === 63 ? (e.consume(w), i = 3, r.interrupt ? n : k) : Ne(w) ? (e.consume(w), o = String.fromCharCode(w), b) : t(w);
  }
  function d(w) {
    return w === 45 ? (e.consume(w), i = 2, p) : w === 91 ? (e.consume(w), i = 5, a = 0, g) : Ne(w) ? (e.consume(w), i = 4, r.interrupt ? n : k) : t(w);
  }
  function p(w) {
    return w === 45 ? (e.consume(w), r.interrupt ? n : k) : t(w);
  }
  function g(w) {
    const J = "CDATA[";
    return w === J.charCodeAt(a++) ? (e.consume(w), a === J.length ? r.interrupt ? n : U : g) : t(w);
  }
  function v(w) {
    return Ne(w) ? (e.consume(w), o = String.fromCharCode(w), b) : t(w);
  }
  function b(w) {
    if (w === null || w === 47 || w === 62 || se(w)) {
      const J = w === 47, ke = o.toLowerCase();
      return !J && !l && ds.includes(ke) ? (i = 1, r.interrupt ? n(w) : U(w)) : Yh.includes(o.toLowerCase()) ? (i = 6, J ? (e.consume(w), h) : r.interrupt ? n(w) : U(w)) : (i = 7, r.interrupt && !r.parser.lazy[r.now().line] ? t(w) : l ? m(w) : y(w));
    }
    return w === 45 || Ae(w) ? (e.consume(w), o += String.fromCharCode(w), b) : t(w);
  }
  function h(w) {
    return w === 62 ? (e.consume(w), r.interrupt ? n : U) : t(w);
  }
  function m(w) {
    return Y(w) ? (e.consume(w), m) : _(w);
  }
  function y(w) {
    return w === 47 ? (e.consume(w), _) : w === 58 || w === 95 || Ne(w) ? (e.consume(w), S) : Y(w) ? (e.consume(w), y) : _(w);
  }
  function S(w) {
    return w === 45 || w === 46 || w === 58 || w === 95 || Ae(w) ? (e.consume(w), S) : T(w);
  }
  function T(w) {
    return w === 61 ? (e.consume(w), x) : Y(w) ? (e.consume(w), T) : y(w);
  }
  function x(w) {
    return w === null || w === 60 || w === 61 || w === 62 || w === 96 ? t(w) : w === 34 || w === 39 ? (e.consume(w), s = w, I) : Y(w) ? (e.consume(w), x) : R(w);
  }
  function I(w) {
    return w === s ? (e.consume(w), s = null, j) : w === null || V(w) ? t(w) : (e.consume(w), I);
  }
  function R(w) {
    return w === null || w === 34 || w === 39 || w === 47 || w === 60 || w === 61 || w === 62 || w === 96 || se(w) ? T(w) : (e.consume(w), R);
  }
  function j(w) {
    return w === 47 || w === 62 || Y(w) ? y(w) : t(w);
  }
  function _(w) {
    return w === 62 ? (e.consume(w), P) : t(w);
  }
  function P(w) {
    return w === null || V(w) ? U(w) : Y(w) ? (e.consume(w), P) : t(w);
  }
  function U(w) {
    return w === 45 && i === 2 ? (e.consume(w), A) : w === 60 && i === 1 ? (e.consume(w), D) : w === 62 && i === 4 ? (e.consume(w), H) : w === 63 && i === 3 ? (e.consume(w), k) : w === 93 && i === 5 ? (e.consume(w), L) : V(w) && (i === 6 || i === 7) ? (e.exit("htmlFlowData"), e.check(v1, K, q)(w)) : w === null || V(w) ? (e.exit("htmlFlowData"), q(w)) : (e.consume(w), U);
  }
  function q(w) {
    return e.check(ps, Z, K)(w);
  }
  function Z(w) {
    return e.enter("lineEnding"), e.consume(w), e.exit("lineEnding"), Q;
  }
  function Q(w) {
    return w === null || V(w) ? q(w) : (e.enter("htmlFlowData"), U(w));
  }
  function A(w) {
    return w === 45 ? (e.consume(w), k) : U(w);
  }
  function D(w) {
    return w === 47 ? (e.consume(w), o = "", C) : U(w);
  }
  function C(w) {
    if (w === 62) {
      const J = o.toLowerCase();
      return ds.includes(J) ? (e.consume(w), H) : U(w);
    }
    return Ne(w) && o.length < 8 ? (e.consume(w), o += String.fromCharCode(w), C) : U(w);
  }
  function L(w) {
    return w === 93 ? (e.consume(w), k) : U(w);
  }
  function k(w) {
    return w === 62 ? (e.consume(w), H) : w === 45 && i === 2 ? (e.consume(w), k) : U(w);
  }
  function H(w) {
    return w === null || V(w) ? (e.exit("htmlFlowData"), K(w)) : (e.consume(w), H);
  }
  function K(w) {
    return e.exit("htmlFlow"), n(w);
  }
}
function E1(e, n, t) {
  return r;
  function r(i) {
    return e.enter("lineEnding"), e.consume(i), e.exit("lineEnding"), e.attempt(Ai, n, t);
  }
}
const S1 = {
  name: "htmlText",
  tokenize: _1
};
function _1(e, n, t) {
  const r = this;
  let i, l, o;
  return a;
  function a(k) {
    return e.enter("htmlText"), e.enter("htmlTextData"), e.consume(k), s;
  }
  function s(k) {
    return k === 33 ? (e.consume(k), u) : k === 47 ? (e.consume(k), T) : k === 63 ? (e.consume(k), y) : Ne(k) ? (e.consume(k), R) : t(k);
  }
  function u(k) {
    return k === 45 ? (e.consume(k), c) : k === 91 ? (e.consume(k), l = 0, g) : Ne(k) ? (e.consume(k), m) : t(k);
  }
  function c(k) {
    return k === 45 ? (e.consume(k), p) : t(k);
  }
  function f(k) {
    return k === null ? t(k) : k === 45 ? (e.consume(k), d) : V(k) ? (o = f, D(k)) : (e.consume(k), f);
  }
  function d(k) {
    return k === 45 ? (e.consume(k), p) : f(k);
  }
  function p(k) {
    return k === 62 ? A(k) : k === 45 ? d(k) : f(k);
  }
  function g(k) {
    const H = "CDATA[";
    return k === H.charCodeAt(l++) ? (e.consume(k), l === H.length ? v : g) : t(k);
  }
  function v(k) {
    return k === null ? t(k) : k === 93 ? (e.consume(k), b) : V(k) ? (o = v, D(k)) : (e.consume(k), v);
  }
  function b(k) {
    return k === 93 ? (e.consume(k), h) : v(k);
  }
  function h(k) {
    return k === 62 ? A(k) : k === 93 ? (e.consume(k), h) : v(k);
  }
  function m(k) {
    return k === null || k === 62 ? A(k) : V(k) ? (o = m, D(k)) : (e.consume(k), m);
  }
  function y(k) {
    return k === null ? t(k) : k === 63 ? (e.consume(k), S) : V(k) ? (o = y, D(k)) : (e.consume(k), y);
  }
  function S(k) {
    return k === 62 ? A(k) : y(k);
  }
  function T(k) {
    return Ne(k) ? (e.consume(k), x) : t(k);
  }
  function x(k) {
    return k === 45 || Ae(k) ? (e.consume(k), x) : I(k);
  }
  function I(k) {
    return V(k) ? (o = I, D(k)) : Y(k) ? (e.consume(k), I) : A(k);
  }
  function R(k) {
    return k === 45 || Ae(k) ? (e.consume(k), R) : k === 47 || k === 62 || se(k) ? j(k) : t(k);
  }
  function j(k) {
    return k === 47 ? (e.consume(k), A) : k === 58 || k === 95 || Ne(k) ? (e.consume(k), _) : V(k) ? (o = j, D(k)) : Y(k) ? (e.consume(k), j) : A(k);
  }
  function _(k) {
    return k === 45 || k === 46 || k === 58 || k === 95 || Ae(k) ? (e.consume(k), _) : P(k);
  }
  function P(k) {
    return k === 61 ? (e.consume(k), U) : V(k) ? (o = P, D(k)) : Y(k) ? (e.consume(k), P) : j(k);
  }
  function U(k) {
    return k === null || k === 60 || k === 61 || k === 62 || k === 96 ? t(k) : k === 34 || k === 39 ? (e.consume(k), i = k, q) : V(k) ? (o = U, D(k)) : Y(k) ? (e.consume(k), U) : (e.consume(k), Z);
  }
  function q(k) {
    return k === i ? (e.consume(k), i = void 0, Q) : k === null ? t(k) : V(k) ? (o = q, D(k)) : (e.consume(k), q);
  }
  function Z(k) {
    return k === null || k === 34 || k === 39 || k === 60 || k === 61 || k === 96 ? t(k) : k === 47 || k === 62 || se(k) ? j(k) : (e.consume(k), Z);
  }
  function Q(k) {
    return k === 47 || k === 62 || se(k) ? j(k) : t(k);
  }
  function A(k) {
    return k === 62 ? (e.consume(k), e.exit("htmlTextData"), e.exit("htmlText"), n) : t(k);
  }
  function D(k) {
    return e.exit("htmlTextData"), e.enter("lineEnding"), e.consume(k), e.exit("lineEnding"), C;
  }
  function C(k) {
    return Y(k) ? te(e, L, "linePrefix", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4)(k) : L(k);
  }
  function L(k) {
    return e.enter("htmlTextData"), o(k);
  }
}
const Cu = {
  name: "labelEnd",
  resolveAll: N1,
  resolveTo: A1,
  tokenize: I1
}, b1 = {
  tokenize: R1
}, C1 = {
  tokenize: O1
}, T1 = {
  tokenize: L1
};
function N1(e) {
  let n = -1;
  const t = [];
  for (; ++n < e.length; ) {
    const r = e[n][1];
    if (t.push(e[n]), r.type === "labelImage" || r.type === "labelLink" || r.type === "labelEnd") {
      const i = r.type === "labelImage" ? 4 : 2;
      r.type = "data", n += i;
    }
  }
  return e.length !== t.length && vn(e, 0, e.length, t), e;
}
function A1(e, n) {
  let t = e.length, r = 0, i, l, o;
  for (; t--; ) {
    const c = e[t][1];
    if (i) {
      if (c.type === "link" || c.type === "labelLink" && c._inactive)
        break;
      e[t][0] === "enter" && c.type === "labelLink" && (c._inactive = !0);
    } else if (l) {
      if (e[t][0] === "enter" && (c.type === "labelImage" || c.type === "labelLink") && !c._balanced && (i = t, c.type !== "labelLink")) {
        r = 2;
        break;
      }
    } else c.type === "labelEnd" && (l = t);
  }
  const a = {
    type: e[i][1].type === "labelLink" ? "link" : "image",
    start: {
      ...e[i][1].start
    },
    end: {
      ...e[e.length - 1][1].end
    }
  }, s = {
    type: "label",
    start: {
      ...e[i][1].start
    },
    end: {
      ...e[l][1].end
    }
  }, u = {
    type: "labelText",
    start: {
      ...e[i + r + 2][1].end
    },
    end: {
      ...e[l - 2][1].start
    }
  };
  return o = [["enter", a, n], ["enter", s, n]], o = an(o, e.slice(i + 1, i + r + 3)), o = an(o, [["enter", u, n]]), o = an(o, yo(n.parser.constructs.insideSpan.null, e.slice(i + r + 4, l - 3), n)), o = an(o, [["exit", u, n], e[l - 2], e[l - 1], ["exit", s, n]]), o = an(o, e.slice(l + 1)), o = an(o, [["exit", a, n]]), vn(e, i, e.length, o), e;
}
function I1(e, n, t) {
  const r = this, i = r._labelStarts;
  let l, o;
  if (i) {
    for (; i.length > 0 && i[i.length - 1]._balanced; )
      i.pop();
    l = i[i.length - 1];
  }
  return a;
  function a(d) {
    return l ? l._inactive ? f(d) : (o = r.parser.defined.includes(wn(r.sliceSerialize({
      start: l.end,
      end: r.now()
    }))), e.enter("labelEnd"), e.enter("labelMarker"), e.consume(d), e.exit("labelMarker"), e.exit("labelEnd"), s) : t(d);
  }
  function s(d) {
    return d === 40 ? e.attempt(b1, c, o ? c : f)(d) : d === 91 ? e.attempt(C1, c, o ? u : f)(d) : o ? c(d) : f(d);
  }
  function u(d) {
    return e.attempt(T1, c, f)(d);
  }
  function c(d) {
    return i.pop(), n(d);
  }
  function f(d) {
    return l._balanced = !0, t(d);
  }
}
function R1(e, n, t) {
  return r;
  function r(f) {
    return e.enter("resource"), e.enter("resourceMarker"), e.consume(f), e.exit("resourceMarker"), i;
  }
  function i(f) {
    return se(f) ? Jr(e, l)(f) : l(f);
  }
  function l(f) {
    return f === 41 ? c(f) : Gh(e, o, a, "resourceDestination", "resourceDestinationLiteral", "resourceDestinationLiteralMarker", "resourceDestinationRaw", "resourceDestinationString", 32)(f);
  }
  function o(f) {
    return se(f) ? Jr(e, s)(f) : c(f);
  }
  function a(f) {
    return t(f);
  }
  function s(f) {
    return f === 34 || f === 39 || f === 40 ? qh(e, u, t, "resourceTitle", "resourceTitleMarker", "resourceTitleString")(f) : c(f);
  }
  function u(f) {
    return se(f) ? Jr(e, c)(f) : c(f);
  }
  function c(f) {
    return f === 41 ? (e.enter("resourceMarker"), e.consume(f), e.exit("resourceMarker"), e.exit("resource"), n) : t(f);
  }
}
function O1(e, n, t) {
  const r = this;
  return i;
  function i(a) {
    return Qh.call(r, e, l, o, "reference", "referenceMarker", "referenceString")(a);
  }
  function l(a) {
    return r.parser.defined.includes(wn(r.sliceSerialize(r.events[r.events.length - 1][1]).slice(1, -1))) ? n(a) : t(a);
  }
  function o(a) {
    return t(a);
  }
}
function L1(e, n, t) {
  return r;
  function r(l) {
    return e.enter("reference"), e.enter("referenceMarker"), e.consume(l), e.exit("referenceMarker"), i;
  }
  function i(l) {
    return l === 93 ? (e.enter("referenceMarker"), e.consume(l), e.exit("referenceMarker"), e.exit("reference"), n) : t(l);
  }
}
const M1 = {
  name: "labelStartImage",
  resolveAll: Cu.resolveAll,
  tokenize: P1
};
function P1(e, n, t) {
  const r = this;
  let i;
  return l;
  function l(s) {
    return e.enter("labelImage"), e.enter("labelImageMarker"), e.consume(s), e.exit("labelImageMarker"), o;
  }
  function o(s) {
    return s === 91 ? (e.enter("labelMarker"), e.consume(s), e.exit("labelMarker"), i = e.exit("labelImage"), a) : t(s);
  }
  function a(s) {
    return s === 94 && "_hiddenFootnoteSupport" in r.parser.constructs ? t(s) : (r._labelStarts = r._labelStarts || [], r._labelStarts.push(i), n(s));
  }
}
const D1 = {
  name: "labelStartLink",
  resolveAll: Cu.resolveAll,
  tokenize: z1
};
function z1(e, n, t) {
  const r = this;
  let i;
  return l;
  function l(a) {
    return e.enter("labelLink"), e.enter("labelMarker"), e.consume(a), e.exit("labelMarker"), i = e.exit("labelLink"), o;
  }
  function o(a) {
    return a === 94 && "_hiddenFootnoteSupport" in r.parser.constructs ? t(a) : (r._labelStarts = r._labelStarts || [], r._labelStarts.push(i), n(a));
  }
}
const na = {
  name: "lineEnding",
  tokenize: F1
};
function F1(e, n) {
  return t;
  function t(r) {
    return e.enter("lineEnding"), e.consume(r), e.exit("lineEnding"), te(e, n, "linePrefix");
  }
}
const kl = {
  name: "thematicBreak",
  tokenize: B1
};
function B1(e, n, t) {
  let r = 0, i;
  return l;
  function l(u) {
    return e.enter("thematicBreak"), o(u);
  }
  function o(u) {
    return i = u, a(u);
  }
  function a(u) {
    return u === i ? (e.enter("thematicBreakSequence"), s(u)) : r >= 3 && (u === null || V(u)) ? (e.exit("thematicBreak"), n(u)) : t(u);
  }
  function s(u) {
    return u === i ? (e.consume(u), r++, s) : (e.exit("thematicBreakSequence"), Y(u) ? te(e, a, "whitespace")(u) : a(u));
  }
}
const $e = {
  continuation: {
    tokenize: H1
  },
  exit: W1,
  name: "list",
  tokenize: j1
}, U1 = {
  partial: !0,
  tokenize: K1
}, $1 = {
  partial: !0,
  tokenize: V1
};
function j1(e, n, t) {
  const r = this, i = r.events[r.events.length - 1];
  let l = i && i[1].type === "linePrefix" ? i[2].sliceSerialize(i[1], !0).length : 0, o = 0;
  return a;
  function a(p) {
    const g = r.containerState.type || (p === 42 || p === 43 || p === 45 ? "listUnordered" : "listOrdered");
    if (g === "listUnordered" ? !r.containerState.marker || p === r.containerState.marker : cs(p)) {
      if (r.containerState.type || (r.containerState.type = g, e.enter(g, {
        _container: !0
      })), g === "listUnordered")
        return e.enter("listItemPrefix"), p === 42 || p === 45 ? e.check(kl, t, u)(p) : u(p);
      if (!r.interrupt || p === 49)
        return e.enter("listItemPrefix"), e.enter("listItemValue"), s(p);
    }
    return t(p);
  }
  function s(p) {
    return cs(p) && ++o < 10 ? (e.consume(p), s) : (!r.interrupt || o < 2) && (r.containerState.marker ? p === r.containerState.marker : p === 41 || p === 46) ? (e.exit("listItemValue"), u(p)) : t(p);
  }
  function u(p) {
    return e.enter("listItemMarker"), e.consume(p), e.exit("listItemMarker"), r.containerState.marker = r.containerState.marker || p, e.check(
      Ai,
      // Can’t be empty when interrupting.
      r.interrupt ? t : c,
      e.attempt(U1, d, f)
    );
  }
  function c(p) {
    return r.containerState.initialBlankLine = !0, l++, d(p);
  }
  function f(p) {
    return Y(p) ? (e.enter("listItemPrefixWhitespace"), e.consume(p), e.exit("listItemPrefixWhitespace"), d) : t(p);
  }
  function d(p) {
    return r.containerState.size = l + r.sliceSerialize(e.exit("listItemPrefix"), !0).length, n(p);
  }
}
function H1(e, n, t) {
  const r = this;
  return r.containerState._closeFlow = void 0, e.check(Ai, i, l);
  function i(a) {
    return r.containerState.furtherBlankLines = r.containerState.furtherBlankLines || r.containerState.initialBlankLine, te(e, n, "listItemIndent", r.containerState.size + 1)(a);
  }
  function l(a) {
    return r.containerState.furtherBlankLines || !Y(a) ? (r.containerState.furtherBlankLines = void 0, r.containerState.initialBlankLine = void 0, o(a)) : (r.containerState.furtherBlankLines = void 0, r.containerState.initialBlankLine = void 0, e.attempt($1, n, o)(a));
  }
  function o(a) {
    return r.containerState._closeFlow = !0, r.interrupt = void 0, te(e, e.attempt($e, n, t), "linePrefix", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4)(a);
  }
}
function V1(e, n, t) {
  const r = this;
  return te(e, i, "listItemIndent", r.containerState.size + 1);
  function i(l) {
    const o = r.events[r.events.length - 1];
    return o && o[1].type === "listItemIndent" && o[2].sliceSerialize(o[1], !0).length === r.containerState.size ? n(l) : t(l);
  }
}
function W1(e) {
  e.exit(this.containerState.type);
}
function K1(e, n, t) {
  const r = this;
  return te(e, i, "listItemPrefixWhitespace", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 5);
  function i(l) {
    const o = r.events[r.events.length - 1];
    return !Y(l) && o && o[1].type === "listItemPrefixWhitespace" ? n(l) : t(l);
  }
}
const mf = {
  name: "setextUnderline",
  resolveTo: G1,
  tokenize: Q1
};
function G1(e, n) {
  const t = new Wl();
  let r = e.length, i, l, o;
  for (; r--; )
    if (e[r][0] === "enter") {
      if (e[r][1].type === "content") {
        i = r;
        break;
      }
      e[r][1].type === "paragraph" && (l = r);
    } else
      e[r][1].type === "content" && t.add(r, 1, []), !o && e[r][1].type === "definition" && (o = r);
  const a = {
    type: "setextHeading",
    start: {
      ...e[i][1].start
    },
    end: {
      ...e[e.length - 1][1].end
    }
  };
  return e[l][1].type = "setextHeadingText", o ? (t.add(l, 0, [["enter", a, n]]), t.add(o + 1, 0, [["exit", e[i][1], n]]), e[i][1].end = {
    ...e[o][1].end
  }) : e[i][1] = a, t.add(e.length, 0, [["exit", a, n]]), t.consume(e), e;
}
function Q1(e, n, t) {
  const r = this;
  let i;
  return l;
  function l(u) {
    let c = r.events.length, f;
    for (; c--; )
      if (r.events[c][1].type !== "lineEnding" && r.events[c][1].type !== "linePrefix" && r.events[c][1].type !== "content") {
        f = r.events[c][1].type === "paragraph";
        break;
      }
    return !r.parser.lazy[r.now().line] && (r.interrupt || f) ? (e.enter("setextHeadingLine"), i = u, o(u)) : t(u);
  }
  function o(u) {
    return e.enter("setextHeadingLineSequence"), a(u);
  }
  function a(u) {
    return u === i ? (e.consume(u), a) : (e.exit("setextHeadingLineSequence"), Y(u) ? te(e, s, "lineSuffix")(u) : s(u));
  }
  function s(u) {
    return u === null || V(u) ? (e.exit("setextHeadingLine"), n(u)) : t(u);
  }
}
const q1 = {
  tokenize: Y1
};
function Y1(e) {
  const n = this, t = e.attempt(
    // Try to parse a blank line.
    Ai,
    r,
    // Try to parse initial flow (essentially, only code).
    e.attempt(this.parser.constructs.flowInitial, i, te(e, e.attempt(this.parser.constructs.flow, i, e.attempt(i1, i)), "linePrefix"))
  );
  return t;
  function r(l) {
    if (l === null) {
      e.consume(l);
      return;
    }
    return e.enter("lineEndingBlank"), e.consume(l), e.exit("lineEndingBlank"), n.currentConstruct = void 0, t;
  }
  function i(l) {
    if (l === null) {
      e.consume(l);
      return;
    }
    return e.enter("lineEnding"), e.consume(l), e.exit("lineEnding"), n.currentConstruct = void 0, t;
  }
}
const X1 = {
  resolveAll: Zh()
}, Z1 = Xh("string"), J1 = Xh("text");
function Xh(e) {
  return {
    resolveAll: Zh(e === "text" ? ew : void 0),
    tokenize: n
  };
  function n(t) {
    const r = this, i = this.parser.constructs[e], l = t.attempt(i, o, a);
    return o;
    function o(c) {
      return u(c) ? l(c) : a(c);
    }
    function a(c) {
      if (c === null) {
        t.consume(c);
        return;
      }
      return t.enter("data"), t.consume(c), s;
    }
    function s(c) {
      return u(c) ? (t.exit("data"), l(c)) : (t.consume(c), s);
    }
    function u(c) {
      if (c === null)
        return !0;
      const f = i[c];
      let d = -1;
      if (f)
        for (; ++d < f.length; ) {
          const p = f[d];
          if (!p.previous || p.previous.call(r, r.previous))
            return !0;
        }
      return !1;
    }
  }
}
function Zh(e) {
  return n;
  function n(t, r) {
    let i = -1, l;
    for (; ++i <= t.length; )
      l === void 0 ? t[i] && t[i][1].type === "data" && (l = i, i++) : (!t[i] || t[i][1].type !== "data") && (i !== l + 2 && (t[l][1].end = t[i - 1][1].end, t.splice(l + 2, i - l - 2), i = l + 2), l = void 0);
    return e ? e(t, r) : t;
  }
}
function ew(e, n) {
  const t = new Wl();
  let r = 0;
  for (; ++r <= e.length; )
    if ((r === e.length || e[r][1].type === "lineEnding") && e[r - 1][1].type === "data") {
      const i = e[r - 1][1], l = n.sliceStream(i);
      let o = l.length, a = -1, s = 0, u;
      for (; o--; ) {
        const c = l[o];
        if (typeof c == "string") {
          for (a = c.length; c.charCodeAt(a - 1) === 32; )
            s++, a--;
          if (a)
            break;
          a = -1;
        } else if (c === -2)
          u = !0, s++;
        else if (c !== -1) {
          o++;
          break;
        }
      }
      if (n._contentTypeTextTrailing && r === e.length && (s = 0), s) {
        const c = {
          type: r === e.length || u || s < 2 ? "lineSuffix" : "hardBreakTrailing",
          start: {
            _bufferIndex: o ? a : i.start._bufferIndex + a,
            _index: i.start._index + o,
            line: i.end.line,
            column: i.end.column - s,
            offset: i.end.offset - s
          },
          end: {
            ...i.end
          }
        };
        i.end = {
          ...c.start
        }, i.start.offset === i.end.offset ? Object.assign(i, c) : t.add(r, 0, [["enter", c, n], ["exit", c, n]]);
      }
      r++;
    }
  return t.consume(e), e;
}
const nw = {
  42: $e,
  43: $e,
  45: $e,
  48: $e,
  49: $e,
  50: $e,
  51: $e,
  52: $e,
  53: $e,
  54: $e,
  55: $e,
  56: $e,
  57: $e,
  62: Hh
}, tw = {
  91: u1
}, rw = {
  [-2]: ea,
  [-1]: ea,
  32: ea
}, iw = {
  35: g1,
  42: kl,
  45: [mf, kl],
  60: k1,
  61: mf,
  95: kl,
  96: gf,
  126: gf
}, lw = {
  38: Wh,
  92: Vh
}, ow = {
  [-5]: na,
  [-4]: na,
  [-3]: na,
  33: M1,
  38: Wh,
  42: fs,
  60: [Bv, S1],
  91: D1,
  92: [d1, Vh],
  93: Cu,
  95: fs,
  96: Zv
}, aw = {
  null: [fs, X1]
}, sw = {
  null: [42, 95]
}, uw = {
  null: []
}, cw = /* @__PURE__ */ Object.freeze(/* @__PURE__ */ Object.defineProperty({
  __proto__: null,
  attentionMarkers: sw,
  contentInitial: tw,
  disable: uw,
  document: nw,
  flow: iw,
  flowInitial: rw,
  insideSpan: aw,
  string: lw,
  text: ow
}, Symbol.toStringTag, { value: "Module" }));
function fw(e, n, t) {
  let r = {
    _bufferIndex: -1,
    _index: 0,
    line: t && t.line || 1,
    column: t && t.column || 1,
    offset: t && t.offset || 0
  };
  const i = {}, l = [];
  let o = [], a = [];
  const s = {
    attempt: I(T),
    check: I(x),
    consume: m,
    enter: y,
    exit: S,
    interrupt: I(x, {
      interrupt: !0
    })
  }, u = {
    code: null,
    containerState: {},
    defineSkip: v,
    events: [],
    now: g,
    parser: e,
    previous: null,
    sliceSerialize: d,
    sliceStream: p,
    write: f
  };
  let c = n.tokenize.call(u, s);
  return n.resolveAll && l.push(n), u;
  function f(P) {
    return o = an(o, P), b(), o[o.length - 1] !== null ? [] : (R(n, 0), u.events = yo(l, u.events, u), u.events);
  }
  function d(P, U) {
    return dw(p(P), U);
  }
  function p(P) {
    return pw(o, P);
  }
  function g() {
    const {
      _bufferIndex: P,
      _index: U,
      line: q,
      column: Z,
      offset: Q
    } = r;
    return {
      _bufferIndex: P,
      _index: U,
      line: q,
      column: Z,
      offset: Q
    };
  }
  function v(P) {
    i[P.line] = P.column, _();
  }
  function b() {
    for (; r._index < o.length; ) {
      const P = o[r._index];
      if (typeof P == "string") {
        const U = r._index;
        for (r._bufferIndex < 0 && (r._bufferIndex = 0); r._index === U && r._bufferIndex < P.length; )
          h(P.charCodeAt(r._bufferIndex));
      } else
        h(P);
    }
  }
  function h(P) {
    c = c(P);
  }
  function m(P) {
    V(P) ? (r.line++, r.column = 1, r.offset += P === -3 ? 2 : 1, _()) : P !== -1 && (r.column++, r.offset++), r._bufferIndex < 0 ? r._index++ : (r._bufferIndex++, r._bufferIndex === // Points w/ non-negative `_bufferIndex` reference
    // strings.
    /** @type {string} */
    o[r._index].length && (r._bufferIndex = -1, r._index++)), u.previous = P;
  }
  function y(P, U) {
    const q = U || {};
    return q.type = P, q.start = g(), u.events.push(["enter", q, u]), a.push(q), q;
  }
  function S(P) {
    const U = a.pop();
    return U.end = g(), u.events.push(["exit", U, u]), U;
  }
  function T(P, U) {
    R(P, U.from);
  }
  function x(P, U) {
    U.restore();
  }
  function I(P, U) {
    return q;
    function q(Z, Q, A) {
      let D, C, L, k;
      return Array.isArray(Z) ? (
        /* c8 ignore next 1 */
        K(Z)
      ) : "tokenize" in Z ? (
        // Looks like a construct.
        K([
          /** @type {Construct} */
          Z
        ])
      ) : H(Z);
      function H(re) {
        return Qe;
        function Qe(pn) {
          const Hn = pn !== null && re[pn], Vn = pn !== null && re.null, Er = [
            // To do: add more extension tests.
            /* c8 ignore next 2 */
            ...Array.isArray(Hn) ? Hn : Hn ? [Hn] : [],
            ...Array.isArray(Vn) ? Vn : Vn ? [Vn] : []
          ];
          return K(Er)(pn);
        }
      }
      function K(re) {
        return D = re, C = 0, re.length === 0 ? A : w(re[C]);
      }
      function w(re) {
        return Qe;
        function Qe(pn) {
          return k = j(), L = re, re.partial || (u.currentConstruct = re), re.name && u.parser.constructs.disable.null.includes(re.name) ? ke() : re.tokenize.call(
            // If we do have fields, create an object w/ `context` as its
            // prototype.
            // This allows a “live binding”, which is needed for `interrupt`.
            U ? Object.assign(Object.create(u), U) : u,
            s,
            J,
            ke
          )(pn);
        }
      }
      function J(re) {
        return P(L, k), Q;
      }
      function ke(re) {
        return k.restore(), ++C < D.length ? w(D[C]) : A;
      }
    }
  }
  function R(P, U) {
    P.resolveAll && !l.includes(P) && l.push(P), P.resolve && vn(u.events, U, u.events.length - U, P.resolve(u.events.slice(U), u)), P.resolveTo && (u.events = P.resolveTo(u.events, u));
  }
  function j() {
    const P = g(), U = u.previous, q = u.currentConstruct, Z = u.events.length, Q = Array.from(a);
    return {
      from: Z,
      restore: A
    };
    function A() {
      r = P, u.previous = U, u.currentConstruct = q, u.events.length = Z, a = Q, _();
    }
  }
  function _() {
    r.line in i && r.column < 2 && (r.column = i[r.line], r.offset += i[r.line] - 1);
  }
}
function pw(e, n) {
  const t = n.start._index, r = n.start._bufferIndex, i = n.end._index, l = n.end._bufferIndex;
  let o;
  if (t === i)
    o = [e[t].slice(r, l)];
  else {
    if (o = e.slice(t, i), r > -1) {
      const a = o[0];
      typeof a == "string" ? o[0] = a.slice(r) : o.shift();
    }
    l > 0 && o.push(e[i].slice(0, l));
  }
  return o;
}
function dw(e, n) {
  let t = -1;
  const r = [];
  let i;
  for (; ++t < e.length; ) {
    const l = e[t];
    let o;
    if (typeof l == "string")
      o = l;
    else
      switch (l) {
        case -5: {
          o = "\r";
          break;
        }
        case -4: {
          o = `
`;
          break;
        }
        case -3: {
          o = `\r
`;
          break;
        }
        case -2: {
          o = n ? " " : "	";
          break;
        }
        case -1: {
          if (!n && i)
            continue;
          o = " ";
          break;
        }
        default:
          o = String.fromCharCode(l);
      }
    i = l === -2, r.push(o);
  }
  return r.join("");
}
function hw(e) {
  const r = {
    constructs: (
      /** @type {FullNormalizedExtension} */
      Bh([cw, ...(e || {}).extensions || []])
    ),
    content: i(Ov),
    defined: [],
    document: i(Mv),
    flow: i(q1),
    lazy: {},
    string: i(Z1),
    text: i(J1)
  };
  return r;
  function i(l) {
    return o;
    function o(a) {
      return fw(r, l, a);
    }
  }
}
function gw(e) {
  for (; !Kh(e); )
    ;
  return e;
}
const yf = /[\0\t\n\r]/g;
function mw() {
  let e = 1, n = "", t = !0, r;
  return i;
  function i(l, o, a) {
    l = n + (typeof l == "string" ? l.toString() : new TextDecoder(o || void 0).decode(l));
    const s = [];
    let u = 0;
    for (n = "", t && (l.charCodeAt(0) === 65279 && u++, t = void 0); u < l.length; ) {
      yf.lastIndex = u;
      const c = yf.exec(l), f = c && c.index !== void 0 ? c.index : l.length, d = l.charCodeAt(f);
      if (!c) {
        n = l.slice(u);
        break;
      }
      if (d === 10 && u === f && r)
        s.push(-3), r = void 0;
      else
        switch (r && (s.push(-5), r = void 0), u < f && (s.push(l.slice(u, f)), e += f - u), d) {
          case 0: {
            s.push(65533), e++;
            break;
          }
          case 9: {
            const p = Math.ceil(e / 4) * 4;
            for (s.push(-2); e++ < p; )
              s.push(-1);
            break;
          }
          case 10: {
            s.push(-4), e = 1;
            break;
          }
          default:
            r = !0, e = 1;
        }
      u = f + 1;
    }
    return a && (r && s.push(-5), n && s.push(n), s.push(null)), s;
  }
}
const yw = /\\([!-/:-@[-`{-~])|&(#(?:\d{1,7}|x[\da-f]{1,6})|[\da-z]{1,31});/gi;
function kw(e) {
  return e.replace(yw, vw);
}
function vw(e, n, t) {
  if (n)
    return n;
  if (t.charCodeAt(0) === 35) {
    const i = t.charCodeAt(1), l = i === 120 || i === 88;
    return Uh(t.slice(l ? 2 : 1), l ? 16 : 10);
  }
  return bu(t) || e;
}
const Jh = {}.hasOwnProperty;
function ww(e, n, t) {
  return n && typeof n == "object" && (t = n, n = void 0), xw(t)(gw(hw(t).document().write(mw()(e, n, !0))));
}
function xw(e) {
  const n = {
    afterExit: [],
    beforeEnter: [],
    transforms: [],
    canContainEols: ["emphasis", "fragment", "heading", "paragraph", "strong"],
    enter: {
      autolink: o(we),
      autolinkProtocol: _,
      autolinkEmail: _,
      atxHeading: o(Li),
      blockQuote: o(Er),
      characterEscape: _,
      characterReference: _,
      codeFenced: o(Ri),
      codeFencedFenceInfo: a,
      codeFencedFenceMeta: a,
      codeIndented: o(Ri, a),
      codeText: o(Dt, a),
      codeTextData: _,
      data: _,
      codeFlowValue: _,
      definition: o(Oi),
      definitionDestinationString: a,
      definitionLabelString: a,
      definitionTitleString: a,
      emphasis: o(rn),
      hardBreakEscape: o(zt),
      hardBreakTrailing: o(zt),
      htmlFlow: o(W, a),
      htmlFlowData: _,
      htmlText: o(W, a),
      htmlTextData: _,
      image: o(Mi),
      label: a,
      link: o(we),
      listItem: o(Ft),
      listItemValue: p,
      listOrdered: o(ie, d),
      listUnordered: o(ie),
      paragraph: o(In),
      reference: J,
      referenceString: a,
      resourceDestinationString: a,
      resourceTitleString: a,
      setextHeading: o(Li),
      strong: o(Sr),
      thematicBreak: o(z)
    },
    exit: {
      atxHeading: u(),
      atxHeadingSequence: x,
      autolink: u(),
      autolinkEmail: Vn,
      autolinkProtocol: Hn,
      blockQuote: u(),
      characterEscapeValue: P,
      characterReferenceMarkerHexadecimal: re,
      characterReferenceMarkerNumeric: re,
      characterReferenceValue: Qe,
      characterReference: pn,
      codeFenced: u(h),
      codeFencedFence: b,
      codeFencedFenceInfo: g,
      codeFencedFenceMeta: v,
      codeFlowValue: P,
      codeIndented: u(m),
      codeText: u(A),
      codeTextData: P,
      data: P,
      definition: u(),
      definitionDestinationString: T,
      definitionLabelString: y,
      definitionTitleString: S,
      emphasis: u(),
      hardBreakEscape: u(q),
      hardBreakTrailing: u(q),
      htmlFlow: u(Z),
      htmlFlowData: P,
      htmlText: u(Q),
      htmlTextData: P,
      image: u(C),
      label: k,
      labelText: L,
      lineEnding: U,
      link: u(D),
      listItem: u(),
      listOrdered: u(),
      listUnordered: u(),
      paragraph: u(),
      referenceString: ke,
      resourceDestinationString: H,
      resourceTitleString: K,
      resource: w,
      setextHeading: u(j),
      setextHeadingLineSequence: R,
      setextHeadingText: I,
      strong: u(),
      thematicBreak: u()
    }
  };
  eg(n, (e || {}).mdastExtensions || []);
  const t = {};
  return r;
  function r(E) {
    let N = {
      type: "root",
      children: [],
      position: void 0
    };
    const F = {
      stack: [N],
      tokenStack: [],
      config: n,
      enter: s,
      exit: c,
      buffer: a,
      resume: f,
      data: t
    }, $ = [], pe = [];
    let oe = -1;
    for (; ++oe < E.length; )
      if (pe.push(E[oe]), E[oe][1].type === "listOrdered" || E[oe][1].type === "listUnordered")
        if (E[oe][0] === "enter")
          $.push(pe.length - 1);
        else {
          const Oe = $.pop();
          l(pe, Oe);
        }
    for (E = pe, oe = -1; ++oe < E.length; ) {
      const Oe = n[E[oe][0]];
      E[oe][0] === "enter" && n.beforeEnter.length > 0 && i(n.beforeEnter, {
        ...F,
        sliceSerialize: E[oe][2].sliceSerialize
      }, E[oe][1]), Jh.call(Oe, E[oe][1].type) && Oe[E[oe][1].type].call({
        ...F,
        sliceSerialize: E[oe][2].sliceSerialize
      }, E[oe][1]), E[oe][0] === "exit" && n.afterExit.length > 0 && i(n.afterExit, {
        ...F,
        sliceSerialize: E[oe][2].sliceSerialize
      }, E[oe][1]);
    }
    if (F.tokenStack.length > 0) {
      const Oe = F.tokenStack[F.tokenStack.length - 1];
      (Oe[1] || kf).call(F, void 0, Oe[0]);
    }
    for (N.position = {
      start: Kn(E.length > 0 ? E[0][1].start : {
        line: 1,
        column: 1,
        offset: 0
      }),
      end: Kn(E.length > 0 ? E[E.length - 2][1].end : {
        line: 1,
        column: 1,
        offset: 0
      })
    }, oe = -1; ++oe < n.transforms.length; )
      N = n.transforms[oe](N) || N;
    return N;
  }
  function i(E, N, F) {
    let $ = -1;
    for (; ++$ < E.length; )
      E[$].call(N, F);
  }
  function l(E, N) {
    const F = E.length - 1;
    let $ = N - 1, pe = -1, oe = !1, Oe, En, br, Cr;
    const Tr = [];
    for (; ++$ <= F; ) {
      const qe = E[$];
      switch (qe[1].type) {
        case "listUnordered":
        case "listOrdered":
        case "blockQuote": {
          qe[0] === "enter" ? pe++ : pe--, Cr = void 0;
          break;
        }
        case "lineEndingBlank": {
          qe[0] === "enter" && (Oe && !Cr && !pe && !br && (br = $), Cr = void 0);
          break;
        }
        case "linePrefix":
        case "listItemValue":
        case "listItemMarker":
        case "listItemPrefix":
        case "listItemPrefixWhitespace":
          break;
        default:
          Cr = void 0;
      }
      if (!pe && qe[0] === "enter" && qe[1].type === "listItemPrefix" || pe === -1 && qe[0] === "exit" && (qe[1].type === "listUnordered" || qe[1].type === "listOrdered")) {
        if (Oe) {
          let Bt = $;
          for (En = void 0; Bt--; ) {
            const Rn = E[Bt];
            if (Rn[1].type === "lineEnding" || Rn[1].type === "lineEndingBlank") {
              if (Rn[0] === "exit") continue;
              En && (E[En][1].type = "lineEndingBlank", oe = !0), Rn[1].type = "lineEnding", En = Bt;
            } else if (!(Rn[1].type === "linePrefix" || Rn[1].type === "blockQuotePrefix" || Rn[1].type === "blockQuotePrefixWhitespace" || Rn[1].type === "blockQuoteMarker" || Rn[1].type === "listItemIndent")) break;
          }
          br && (!En || br < En) && (Oe._spread = !0), Oe.end = Object.assign({}, En ? E[En][1].start : qe[1].end), Tr.push({
            at: En || $,
            event: ["exit", Oe, qe[2]]
          });
        }
        if (qe[1].type === "listItemPrefix") {
          const Bt = {
            type: "listItem",
            _spread: !1,
            start: Object.assign({}, qe[1].start),
            // @ts-expect-error: we’ll add `end` in a second.
            end: void 0
          };
          Oe = Bt, Tr.push({
            at: $,
            event: ["enter", Bt, qe[2]]
          }), br = void 0, Cr = !0;
        }
      }
    }
    const Hu = E.splice(N);
    let bo = 0;
    for ($ = -1; ++$ < Hu.length; ) {
      for (; bo < Tr.length && Tr[bo].at === N + $; )
        E.push(Tr[bo++].event);
      E.push(Hu[$]);
    }
    E[N][1]._spread = oe;
  }
  function o(E, N) {
    return F;
    function F($) {
      s.call(this, E($), $), N && N.call(this, $);
    }
  }
  function a() {
    this.stack.push({
      type: "fragment",
      children: []
    });
  }
  function s(E, N, F) {
    this.stack[this.stack.length - 1].children.push(E), this.stack.push(E), this.tokenStack.push([N, F || void 0]), E.position = {
      start: Kn(N.start),
      // @ts-expect-error: `end` will be patched later.
      end: void 0
    };
  }
  function u(E) {
    return N;
    function N(F) {
      E && E.call(this, F), c.call(this, F);
    }
  }
  function c(E, N) {
    const F = this.stack.pop(), $ = this.tokenStack.pop();
    if (!$)
      throw new Error("Cannot close `" + E.type + "` (" + Zr({
        start: E.start,
        end: E.end
      }) + "): it’s not open");
    $[0].type !== E.type && (N ? N.call(this, E, $[0]) : ($[1] || kf).call(this, E, $[0])), F.position.end = Kn(E.end);
  }
  function f() {
    return mo(this.stack.pop());
  }
  function d() {
    this.data.expectingFirstListItemValue = !0;
  }
  function p(E) {
    if (this.data.expectingFirstListItemValue) {
      const N = this.stack[this.stack.length - 2];
      N.start = Number.parseInt(this.sliceSerialize(E), 10), this.data.expectingFirstListItemValue = void 0;
    }
  }
  function g() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.lang = E;
  }
  function v() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.meta = E;
  }
  function b() {
    this.data.flowCodeInside || (this.buffer(), this.data.flowCodeInside = !0);
  }
  function h() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.value = E.replace(/^(\r?\n|\r)|(\r?\n|\r)$/g, ""), this.data.flowCodeInside = void 0;
  }
  function m() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.value = E.replace(/(\r?\n|\r)$/g, "");
  }
  function y(E) {
    const N = this.resume(), F = this.stack[this.stack.length - 1];
    F.label = N, F.identifier = wn(this.sliceSerialize(E)).toLowerCase();
  }
  function S() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.title = E;
  }
  function T() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.url = E;
  }
  function x(E) {
    const N = this.stack[this.stack.length - 1];
    if (!N.depth) {
      const F = this.sliceSerialize(E).length;
      N.depth = F;
    }
  }
  function I() {
    this.data.setextHeadingSlurpLineEnding = !0;
  }
  function R(E) {
    const N = this.stack[this.stack.length - 1];
    N.depth = this.sliceSerialize(E).codePointAt(0) === 61 ? 1 : 2;
  }
  function j() {
    this.data.setextHeadingSlurpLineEnding = void 0;
  }
  function _(E) {
    const F = this.stack[this.stack.length - 1].children;
    let $ = F[F.length - 1];
    (!$ || $.type !== "text") && ($ = _r(), $.position = {
      start: Kn(E.start),
      // @ts-expect-error: we’ll add `end` later.
      end: void 0
    }, F.push($)), this.stack.push($);
  }
  function P(E) {
    const N = this.stack.pop();
    N.value += this.sliceSerialize(E), N.position.end = Kn(E.end);
  }
  function U(E) {
    const N = this.stack[this.stack.length - 1];
    if (this.data.atHardBreak) {
      const F = N.children[N.children.length - 1];
      F.position.end = Kn(E.end), this.data.atHardBreak = void 0;
      return;
    }
    !this.data.setextHeadingSlurpLineEnding && n.canContainEols.includes(N.type) && (_.call(this, E), P.call(this, E));
  }
  function q() {
    this.data.atHardBreak = !0;
  }
  function Z() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.value = E;
  }
  function Q() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.value = E;
  }
  function A() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.value = E;
  }
  function D() {
    const E = this.stack[this.stack.length - 1];
    if (this.data.inReference) {
      const N = this.data.referenceType || "shortcut";
      E.type += "Reference", E.referenceType = N, delete E.url, delete E.title;
    } else
      delete E.identifier, delete E.label;
    this.data.referenceType = void 0;
  }
  function C() {
    const E = this.stack[this.stack.length - 1];
    if (this.data.inReference) {
      const N = this.data.referenceType || "shortcut";
      E.type += "Reference", E.referenceType = N, delete E.url, delete E.title;
    } else
      delete E.identifier, delete E.label;
    this.data.referenceType = void 0;
  }
  function L(E) {
    const N = this.sliceSerialize(E), F = this.stack[this.stack.length - 2];
    F.label = kw(N), F.identifier = wn(N).toLowerCase();
  }
  function k() {
    const E = this.stack[this.stack.length - 1], N = this.resume(), F = this.stack[this.stack.length - 1];
    if (this.data.inReference = !0, F.type === "link") {
      const $ = E.children;
      F.children = $;
    } else
      F.alt = N;
  }
  function H() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.url = E;
  }
  function K() {
    const E = this.resume(), N = this.stack[this.stack.length - 1];
    N.title = E;
  }
  function w() {
    this.data.inReference = void 0;
  }
  function J() {
    this.data.referenceType = "collapsed";
  }
  function ke(E) {
    const N = this.resume(), F = this.stack[this.stack.length - 1];
    F.label = N, F.identifier = wn(this.sliceSerialize(E)).toLowerCase(), this.data.referenceType = "full";
  }
  function re(E) {
    this.data.characterReferenceType = E.type;
  }
  function Qe(E) {
    const N = this.sliceSerialize(E), F = this.data.characterReferenceType;
    let $;
    F ? ($ = Uh(N, F === "characterReferenceMarkerNumeric" ? 10 : 16), this.data.characterReferenceType = void 0) : $ = bu(N);
    const pe = this.stack[this.stack.length - 1];
    pe.value += $;
  }
  function pn(E) {
    const N = this.stack.pop();
    N.position.end = Kn(E.end);
  }
  function Hn(E) {
    P.call(this, E);
    const N = this.stack[this.stack.length - 1];
    N.url = this.sliceSerialize(E);
  }
  function Vn(E) {
    P.call(this, E);
    const N = this.stack[this.stack.length - 1];
    N.url = "mailto:" + this.sliceSerialize(E);
  }
  function Er() {
    return {
      type: "blockquote",
      children: [],
      position: void 0
    };
  }
  function Ri() {
    return {
      type: "code",
      lang: null,
      meta: null,
      value: "",
      position: void 0
    };
  }
  function Dt() {
    return {
      type: "inlineCode",
      value: "",
      position: void 0
    };
  }
  function Oi() {
    return {
      type: "definition",
      identifier: "",
      label: null,
      title: null,
      url: "",
      position: void 0
    };
  }
  function rn() {
    return {
      type: "emphasis",
      children: [],
      position: void 0
    };
  }
  function Li() {
    return {
      type: "heading",
      // @ts-expect-error `depth` will be set later.
      depth: 0,
      children: [],
      position: void 0
    };
  }
  function zt() {
    return {
      type: "break",
      position: void 0
    };
  }
  function W() {
    return {
      type: "html",
      value: "",
      position: void 0
    };
  }
  function Mi() {
    return {
      type: "image",
      title: null,
      url: "",
      alt: null,
      position: void 0
    };
  }
  function we() {
    return {
      type: "link",
      title: null,
      url: "",
      children: [],
      position: void 0
    };
  }
  function ie(E) {
    return {
      type: "list",
      ordered: E.type === "listOrdered",
      start: null,
      spread: E._spread,
      children: [],
      position: void 0
    };
  }
  function Ft(E) {
    return {
      type: "listItem",
      spread: E._spread,
      checked: null,
      children: [],
      position: void 0
    };
  }
  function In() {
    return {
      type: "paragraph",
      children: [],
      position: void 0
    };
  }
  function Sr() {
    return {
      type: "strong",
      children: [],
      position: void 0
    };
  }
  function _r() {
    return {
      type: "text",
      value: "",
      position: void 0
    };
  }
  function z() {
    return {
      type: "thematicBreak",
      position: void 0
    };
  }
}
function Kn(e) {
  return {
    line: e.line,
    column: e.column,
    offset: e.offset
  };
}
function eg(e, n) {
  let t = -1;
  for (; ++t < n.length; ) {
    const r = n[t];
    Array.isArray(r) ? eg(e, r) : Ew(e, r);
  }
}
function Ew(e, n) {
  let t;
  for (t in n)
    if (Jh.call(n, t))
      switch (t) {
        case "canContainEols": {
          const r = n[t];
          r && e[t].push(...r);
          break;
        }
        case "transforms": {
          const r = n[t];
          r && e[t].push(...r);
          break;
        }
        case "afterExit":
        case "beforeEnter": {
          const r = n[t];
          r && e[t].push(r);
          break;
        }
        case "enter":
        case "exit": {
          const r = n[t];
          r && Object.assign(e[t], r);
          break;
        }
      }
}
function kf(e, n) {
  throw e ? new Error("Cannot close `" + e.type + "` (" + Zr({
    start: e.start,
    end: e.end
  }) + "): a different token (`" + n.type + "`, " + Zr({
    start: n.start,
    end: n.end
  }) + ") is open") : new Error("Cannot close document, a token (`" + n.type + "`, " + Zr({
    start: n.start,
    end: n.end
  }) + ") is still open");
}
function Sw(e) {
  const n = this;
  n.parser = t;
  function t(r) {
    return ww(r, {
      ...n.data("settings"),
      ...e,
      // Note: these options are not in the readme.
      // The goal is for them to be set by plugins on `data` instead of being
      // passed by users.
      extensions: n.data("micromarkExtensions") || [],
      mdastExtensions: n.data("fromMarkdownExtensions") || []
    });
  }
}
function _w(e, n) {
  const t = {
    type: "element",
    tagName: "blockquote",
    properties: {},
    children: e.wrap(e.all(n), !0)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function bw(e, n) {
  const t = { type: "element", tagName: "br", properties: {}, children: [] };
  return e.patch(n, t), [e.applyData(n, t), { type: "text", value: `
` }];
}
function Cw(e, n) {
  const t = n.value ? n.value + `
` : "", r = {}, i = n.lang ? n.lang.split(/\s+/) : [];
  i.length > 0 && (r.className = ["language-" + i[0]]);
  let l = {
    type: "element",
    tagName: "code",
    properties: r,
    children: [{ type: "text", value: t }]
  };
  return n.meta && (l.data = { meta: n.meta }), e.patch(n, l), l = e.applyData(n, l), l = { type: "element", tagName: "pre", properties: {}, children: [l] }, e.patch(n, l), l;
}
function Tw(e, n) {
  const t = {
    type: "element",
    tagName: "del",
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function Nw(e, n) {
  const t = {
    type: "element",
    tagName: "em",
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function Aw(e, n) {
  const t = typeof e.options.clobberPrefix == "string" ? e.options.clobberPrefix : "user-content-", r = String(n.identifier).toUpperCase(), i = xr(r.toLowerCase()), l = e.footnoteOrder.indexOf(r);
  let o, a = e.footnoteCounts.get(r);
  a === void 0 ? (a = 0, e.footnoteOrder.push(r), o = e.footnoteOrder.length) : o = l + 1, a += 1, e.footnoteCounts.set(r, a);
  const s = {
    type: "element",
    tagName: "a",
    properties: {
      href: "#" + t + "fn-" + i,
      id: t + "fnref-" + i + (a > 1 ? "-" + a : ""),
      dataFootnoteRef: !0,
      ariaDescribedBy: ["footnote-label"]
    },
    children: [{ type: "text", value: String(o) }]
  };
  e.patch(n, s);
  const u = {
    type: "element",
    tagName: "sup",
    properties: {},
    children: [s]
  };
  return e.patch(n, u), e.applyData(n, u);
}
function Iw(e, n) {
  const t = {
    type: "element",
    tagName: "h" + n.depth,
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function Rw(e, n) {
  if (e.options.allowDangerousHtml) {
    const t = { type: "raw", value: n.value };
    return e.patch(n, t), e.applyData(n, t);
  }
}
function ng(e, n) {
  const t = n.referenceType;
  let r = "]";
  if (t === "collapsed" ? r += "[]" : t === "full" && (r += "[" + (n.label || n.identifier) + "]"), n.type === "imageReference")
    return [{ type: "text", value: "![" + n.alt + r }];
  const i = e.all(n), l = i[0];
  l && l.type === "text" ? l.value = "[" + l.value : i.unshift({ type: "text", value: "[" });
  const o = i[i.length - 1];
  return o && o.type === "text" ? o.value += r : i.push({ type: "text", value: r }), i;
}
function Ow(e, n) {
  const t = String(n.identifier).toUpperCase(), r = e.definitionById.get(t);
  if (!r)
    return ng(e, n);
  const i = { src: xr(r.url || "") };
  n.alt !== null && n.alt !== void 0 && (i.alt = n.alt), r.title !== null && r.title !== void 0 && (i.title = r.title);
  const l = { type: "element", tagName: "img", properties: i, children: [] };
  return e.patch(n, l), e.applyData(n, l);
}
function Lw(e, n) {
  const t = { src: xr(n.url) };
  n.alt !== null && n.alt !== void 0 && (t.alt = n.alt), n.title !== null && n.title !== void 0 && (t.title = n.title);
  const r = { type: "element", tagName: "img", properties: t, children: [] };
  return e.patch(n, r), e.applyData(n, r);
}
function Mw(e, n) {
  const t = { type: "text", value: n.value.replace(/\r?\n|\r/g, " ") };
  e.patch(n, t);
  const r = {
    type: "element",
    tagName: "code",
    properties: {},
    children: [t]
  };
  return e.patch(n, r), e.applyData(n, r);
}
function Pw(e, n) {
  const t = String(n.identifier).toUpperCase(), r = e.definitionById.get(t);
  if (!r)
    return ng(e, n);
  const i = { href: xr(r.url || "") };
  r.title !== null && r.title !== void 0 && (i.title = r.title);
  const l = {
    type: "element",
    tagName: "a",
    properties: i,
    children: e.all(n)
  };
  return e.patch(n, l), e.applyData(n, l);
}
function Dw(e, n) {
  const t = { href: xr(n.url) };
  n.title !== null && n.title !== void 0 && (t.title = n.title);
  const r = {
    type: "element",
    tagName: "a",
    properties: t,
    children: e.all(n)
  };
  return e.patch(n, r), e.applyData(n, r);
}
function zw(e, n, t) {
  const r = e.all(n), i = t ? Fw(t) : tg(n), l = {}, o = [];
  if (typeof n.checked == "boolean") {
    const c = r[0];
    let f;
    c && c.type === "element" && c.tagName === "p" ? f = c : (f = { type: "element", tagName: "p", properties: {}, children: [] }, r.unshift(f)), f.children.length > 0 && f.children.unshift({ type: "text", value: " " }), f.children.unshift({
      type: "element",
      tagName: "input",
      properties: { type: "checkbox", checked: n.checked, disabled: !0 },
      children: []
    }), l.className = ["task-list-item"];
  }
  let a = -1;
  for (; ++a < r.length; ) {
    const c = r[a];
    (i || a !== 0 || c.type !== "element" || c.tagName !== "p") && o.push({ type: "text", value: `
` }), c.type === "element" && c.tagName === "p" && !i ? o.push(...c.children) : o.push(c);
  }
  const s = r[r.length - 1];
  s && (i || s.type !== "element" || s.tagName !== "p") && o.push({ type: "text", value: `
` });
  const u = { type: "element", tagName: "li", properties: l, children: o };
  return e.patch(n, u), e.applyData(n, u);
}
function Fw(e) {
  let n = !1;
  if (e.type === "list") {
    n = e.spread || !1;
    const { children: t } = e;
    let r = -1;
    for (; !n && ++r < t.length; )
      n = tg(t[r]);
  }
  return n;
}
function tg(e) {
  const { spread: n } = e;
  return n ?? e.children.length > 1;
}
function Bw(e, n) {
  const t = {}, r = e.all(n);
  let i = -1;
  for (typeof n.start == "number" && n.start !== 1 && (t.start = n.start); ++i < r.length; ) {
    const o = r[i];
    if (o.type === "element" && o.tagName === "li" && o.properties && Array.isArray(o.properties.className) && o.properties.className.includes("task-list-item")) {
      t.className = ["contains-task-list"];
      break;
    }
  }
  const l = {
    type: "element",
    tagName: n.ordered ? "ol" : "ul",
    properties: t,
    children: e.wrap(r, !0)
  };
  return e.patch(n, l), e.applyData(n, l);
}
function Uw(e, n) {
  const t = {
    type: "element",
    tagName: "p",
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function $w(e, n) {
  const t = { type: "root", children: e.wrap(e.all(n)) };
  return e.patch(n, t), e.applyData(n, t);
}
function jw(e, n) {
  const t = {
    type: "element",
    tagName: "strong",
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
function Hw(e, n) {
  const t = e.all(n), r = t.shift(), i = [];
  if (r) {
    const o = {
      type: "element",
      tagName: "thead",
      properties: {},
      children: e.wrap([r], !0)
    };
    e.patch(n.children[0], o), i.push(o);
  }
  if (t.length > 0) {
    const o = {
      type: "element",
      tagName: "tbody",
      properties: {},
      children: e.wrap(t, !0)
    }, a = xu(n.children[1]), s = Rh(n.children[n.children.length - 1]);
    a && s && (o.position = { start: a, end: s }), i.push(o);
  }
  const l = {
    type: "element",
    tagName: "table",
    properties: {},
    children: e.wrap(i, !0)
  };
  return e.patch(n, l), e.applyData(n, l);
}
function Vw(e, n, t) {
  const r = t ? t.children : void 0, l = (r ? r.indexOf(n) : 1) === 0 ? "th" : "td", o = t && t.type === "table" ? t.align : void 0, a = o ? o.length : n.children.length;
  let s = -1;
  const u = [];
  for (; ++s < a; ) {
    const f = n.children[s], d = {}, p = o ? o[s] : void 0;
    p && (d.align = p);
    let g = { type: "element", tagName: l, properties: d, children: [] };
    f && (g.children = e.all(f), e.patch(f, g), g = e.applyData(f, g)), u.push(g);
  }
  const c = {
    type: "element",
    tagName: "tr",
    properties: {},
    children: e.wrap(u, !0)
  };
  return e.patch(n, c), e.applyData(n, c);
}
function Ww(e, n) {
  const t = {
    type: "element",
    tagName: "td",
    // Assume body cell.
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, t), e.applyData(n, t);
}
const vf = 9, wf = 32;
function Kw(e) {
  const n = String(e), t = /\r?\n|\r/g;
  let r = t.exec(n), i = 0;
  const l = [];
  for (; r; )
    l.push(
      xf(n.slice(i, r.index), i > 0, !0),
      r[0]
    ), i = r.index + r[0].length, r = t.exec(n);
  return l.push(xf(n.slice(i), i > 0, !1)), l.join("");
}
function xf(e, n, t) {
  let r = 0, i = e.length;
  if (n) {
    let l = e.codePointAt(r);
    for (; l === vf || l === wf; )
      r++, l = e.codePointAt(r);
  }
  if (t) {
    let l = e.codePointAt(i - 1);
    for (; l === vf || l === wf; )
      i--, l = e.codePointAt(i - 1);
  }
  return i > r ? e.slice(r, i) : "";
}
function Gw(e, n) {
  const t = { type: "text", value: Kw(String(n.value)) };
  return e.patch(n, t), e.applyData(n, t);
}
function Qw(e, n) {
  const t = {
    type: "element",
    tagName: "hr",
    properties: {},
    children: []
  };
  return e.patch(n, t), e.applyData(n, t);
}
const qw = {
  blockquote: _w,
  break: bw,
  code: Cw,
  delete: Tw,
  emphasis: Nw,
  footnoteReference: Aw,
  heading: Iw,
  html: Rw,
  imageReference: Ow,
  image: Lw,
  inlineCode: Mw,
  linkReference: Pw,
  link: Dw,
  listItem: zw,
  list: Bw,
  paragraph: Uw,
  // @ts-expect-error: root is different, but hard to type.
  root: $w,
  strong: jw,
  table: Hw,
  tableCell: Ww,
  tableRow: Vw,
  text: Gw,
  thematicBreak: Qw,
  toml: Zi,
  yaml: Zi,
  definition: Zi,
  footnoteDefinition: Zi
};
function Zi() {
}
const rg = -1, ko = 0, ei = 1, Kl = 2, Tu = 3, Nu = 4, Au = 5, Iu = 6, ig = 7, lg = 8, { defineProperty: Yw } = Object, og = typeof self == "object" ? self : globalThis, Ef = (e, n) => {
  switch (e) {
    case "Function":
    case "SharedWorker":
    case "Worker":
    case "eval":
    case "setInterval":
    case "setTimeout":
      throw new TypeError("unable to deserialize " + e);
  }
  return new og[e](n);
}, Xw = (e, n) => {
  const t = (i, l) => (e.set(l, i), i), r = (i) => {
    if (e.has(i))
      return e.get(i);
    const [l, o] = n[i];
    switch (l) {
      case ko:
      case rg:
        return t(o, i);
      case ei: {
        const a = t([], i);
        for (const s of o)
          a.push(r(s));
        return a;
      }
      case Kl: {
        const a = t({}, i);
        for (const [s, u] of o) {
          const c = r(s), f = r(u);
          c === "__proto__" ? Yw(a, c, {
            value: f,
            configurable: !0,
            enumerable: !0,
            writable: !0
          }) : a[c] = f;
        }
        return a;
      }
      case Tu:
        return t(new Date(o), i);
      case Nu: {
        const { source: a, flags: s } = o;
        return t(new RegExp(a, s), i);
      }
      case Au: {
        const a = t(/* @__PURE__ */ new Map(), i);
        for (const [s, u] of o)
          a.set(r(s), r(u));
        return a;
      }
      case Iu: {
        const a = t(/* @__PURE__ */ new Set(), i);
        for (const s of o)
          a.add(r(s));
        return a;
      }
      case ig: {
        const { name: a, message: s } = o;
        return t(
          typeof og[a] == "function" ? Ef(a, s) : new Error(s),
          i
        );
      }
      case lg:
        return t(BigInt(o), i);
      case "BigInt":
        return t(Object(BigInt(o)), i);
      case "ArrayBuffer":
        return t(new Uint8Array(o).buffer, o);
      case "DataView": {
        const { buffer: a } = new Uint8Array(o);
        return t(new DataView(a), o);
      }
      case "-0":
        return -0;
    }
    return t(Ef(l, o), i);
  };
  return r;
}, Sf = (e) => Xw(/* @__PURE__ */ new Map(), e)(0), kt = "", { toString: Zw } = {}, { keys: Jw, is: ex } = Object, Fr = (e) => {
  const n = typeof e;
  if (n !== "object" || !e)
    return [ko, n];
  const t = Zw.call(e).slice(8, -1);
  switch (t) {
    case "Array":
      return [ei, kt];
    case "Object":
      return [Kl, kt];
    case "Date":
      return [Tu, kt];
    case "RegExp":
      return [Nu, kt];
    case "Map":
      return [Au, kt];
    case "Set":
      return [Iu, kt];
    case "DataView":
      return [ei, t];
  }
  return t.includes("Array") ? [ei, t] : e instanceof Error ? [ig, e.name || "Error"] : [Kl, t];
}, Ji = ([e, n]) => e === ko && (n === "function" || n === "symbol"), nx = (e, n, t, r) => {
  const i = (o, a) => {
    const s = r.push(o) - 1;
    return t.set(a, s), s;
  }, l = (o) => {
    if (t.has(o))
      return t.get(o);
    let [a, s] = Fr(o);
    switch (a) {
      case ko: {
        let c = o;
        switch (s) {
          case "bigint":
            a = lg, c = o.toString();
            break;
          case "number":
            if (!o && ex(o, -0))
              return r.push(["-0"]) - 1;
            break;
          case "function":
          case "symbol":
            if (e)
              throw new TypeError("unable to serialize " + s);
            c = null;
            break;
          case "undefined":
            return i([rg], o);
        }
        return i([a, c], o);
      }
      case ei: {
        if (s) {
          let d = o;
          return s === "DataView" ? d = new Uint8Array(o.buffer) : s === "ArrayBuffer" && (d = new Uint8Array(o)), i([s, [...d]], o);
        }
        const c = [], f = i([a, c], o);
        for (const d of o)
          c.push(l(d));
        return f;
      }
      case Kl: {
        if (s)
          switch (s) {
            case "BigInt":
              return i([s, o.toString()], o);
            case "Boolean":
            case "Number":
            case "String":
              return i([s, o.valueOf()], o);
          }
        if (n && "toJSON" in o)
          return l(o.toJSON());
        const c = [], f = i([a, c], o);
        for (const d of Jw(o))
          (e || !Ji(Fr(o[d]))) && c.push([l(d), l(o[d])]);
        return f;
      }
      case Tu:
        return i([a, isNaN(o.getTime()) ? kt : o.toISOString()], o);
      case Nu: {
        const { source: c, flags: f } = o;
        return i([a, { source: c, flags: f }], o);
      }
      case Au: {
        const c = [], f = i([a, c], o);
        for (const [d, p] of o)
          (e || !(Ji(Fr(d)) || Ji(Fr(p)))) && c.push([l(d), l(p)]);
        return f;
      }
      case Iu: {
        const c = [], f = i([a, c], o);
        for (const d of o)
          (e || !Ji(Fr(d))) && c.push(l(d));
        return f;
      }
    }
    const { message: u } = o;
    return i([a, { name: s, message: u }], o);
  };
  return l;
}, _f = (e, { json: n, lossy: t } = {}) => {
  const r = [];
  return nx(!(n || t), !!n, /* @__PURE__ */ new Map(), r)(e), r;
}, Gl = typeof structuredClone == "function" ? (
  /* c8 ignore start */
  (e, n) => n && ("json" in n || "lossy" in n) ? Sf(_f(e, n)) : structuredClone(e)
) : (e, n) => Sf(_f(e, n));
function tx(e, n) {
  const t = [{ type: "text", value: "↩" }];
  return n > 1 && t.push({
    type: "element",
    tagName: "sup",
    properties: {},
    children: [{ type: "text", value: String(n) }]
  }), t;
}
function rx(e, n) {
  return "Back to reference " + (e + 1) + (n > 1 ? "-" + n : "");
}
function ix(e) {
  const n = typeof e.options.clobberPrefix == "string" ? e.options.clobberPrefix : "user-content-", t = e.options.footnoteBackContent || tx, r = e.options.footnoteBackLabel || rx, i = e.options.footnoteLabel || "Footnotes", l = e.options.footnoteLabelTagName || "h2", o = e.options.footnoteLabelProperties || {
    className: ["sr-only"]
  }, a = [], s = [];
  let u = -1;
  for (; ++u < e.footnoteOrder.length; ) {
    const c = e.footnoteById.get(
      e.footnoteOrder[u]
    );
    c && (a[u] = e.all(c));
  }
  for (u = -1; ++u < e.footnoteOrder.length; ) {
    const c = e.footnoteById.get(
      e.footnoteOrder[u]
    );
    if (!c)
      continue;
    const f = a[u], d = String(c.identifier).toUpperCase(), p = xr(d.toLowerCase());
    let g = 0;
    const v = [], b = e.footnoteCounts.get(d);
    for (; b !== void 0 && ++g <= b; ) {
      v.length > 0 && v.push({ type: "text", value: " " });
      let y = typeof t == "string" ? t : t(u, g);
      typeof y == "string" && (y = { type: "text", value: y }), v.push({
        type: "element",
        tagName: "a",
        properties: {
          href: "#" + n + "fnref-" + p + (g > 1 ? "-" + g : ""),
          dataFootnoteBackref: "",
          ariaLabel: typeof r == "string" ? r : r(u, g),
          className: ["data-footnote-backref"]
        },
        children: Array.isArray(y) ? y : [y]
      });
    }
    const h = f[f.length - 1];
    if (h && h.type === "element" && h.tagName === "p") {
      const y = h.children[h.children.length - 1];
      y && y.type === "text" ? y.value += " " : h.children.push({ type: "text", value: " " }), h.children.push(...v);
    } else
      f.push(...v);
    const m = {
      type: "element",
      tagName: "li",
      properties: { id: n + "fn-" + p },
      children: e.wrap(f, !0)
    };
    e.patch(c, m), s.push(m);
  }
  if (s.length !== 0)
    return {
      type: "element",
      tagName: "section",
      properties: { dataFootnotes: !0, className: ["footnotes"] },
      children: [
        {
          type: "element",
          tagName: l,
          properties: {
            ...Gl(o),
            id: "footnote-label"
          },
          children: [{ type: "text", value: i }]
        },
        { type: "text", value: `
` },
        {
          type: "element",
          tagName: "ol",
          properties: {},
          children: e.wrap(s, !0)
        },
        { type: "text", value: `
` }
      ]
    };
}
const vo = (
  // Note: overloads in JSDoc can’t yet use different `@template`s.
  /**
   * @type {(
   *   (<Condition extends string>(test: Condition) => (node: unknown, index?: number | null | undefined, parent?: Parent | null | undefined, context?: unknown) => node is Node & {type: Condition}) &
   *   (<Condition extends Props>(test: Condition) => (node: unknown, index?: number | null | undefined, parent?: Parent | null | undefined, context?: unknown) => node is Node & Condition) &
   *   (<Condition extends TestFunction>(test: Condition) => (node: unknown, index?: number | null | undefined, parent?: Parent | null | undefined, context?: unknown) => node is Node & Predicate<Condition, Node>) &
   *   ((test?: null | undefined) => (node?: unknown, index?: number | null | undefined, parent?: Parent | null | undefined, context?: unknown) => node is Node) &
   *   ((test?: Test) => Check)
   * )}
   */
  /**
   * @param {Test} [test]
   * @returns {Check}
   */
  function(e) {
    if (e == null)
      return sx;
    if (typeof e == "function")
      return wo(e);
    if (typeof e == "object")
      return Array.isArray(e) ? lx(e) : (
        // Cast because `ReadonlyArray` goes into the above but `isArray`
        // narrows to `Array`.
        ox(
          /** @type {Props} */
          e
        )
      );
    if (typeof e == "string")
      return ax(e);
    throw new Error("Expected function, string, or object as test");
  }
);
function lx(e) {
  const n = [];
  let t = -1;
  for (; ++t < e.length; )
    n[t] = vo(e[t]);
  return wo(r);
  function r(...i) {
    let l = -1;
    for (; ++l < n.length; )
      if (n[l].apply(this, i)) return !0;
    return !1;
  }
}
function ox(e) {
  const n = (
    /** @type {Record<string, unknown>} */
    e
  );
  return wo(t);
  function t(r) {
    const i = (
      /** @type {Record<string, unknown>} */
      /** @type {unknown} */
      r
    );
    let l;
    for (l in e)
      if (i[l] !== n[l]) return !1;
    return !0;
  }
}
function ax(e) {
  return wo(n);
  function n(t) {
    return t && t.type === e;
  }
}
function wo(e) {
  return n;
  function n(t, r, i) {
    return !!(ux(t) && e.call(
      this,
      t,
      typeof r == "number" ? r : void 0,
      i || void 0
    ));
  }
}
function sx() {
  return !0;
}
function ux(e) {
  return e !== null && typeof e == "object" && "type" in e;
}
const ag = [], cx = !0, ni = !1, hs = "skip";
function gs(e, n, t, r) {
  if (!e || typeof e != "object")
    throw new Error("Unexpected value `" + e + "` for `tree`, expected node");
  let i = !0, l, o, a, s;
  if (typeof t == "function" || t && typeof t == "object" ? (l = /** @type {Test} */
  n, o = t, r && (i = !1)) : (o = /** @type {Visitors | Visitor} */
  n, t && (i = !1)), typeof o == "function")
    a = o;
  else if (o && typeof o == "object") {
    if (!(o.enter === null || o.enter === void 0)) if (typeof o.enter == "function")
      a = o.enter;
    else
      throw new Error(
        "Unexpected value `" + o.enter + "` for `visitors.enter`, expected optional visitor"
      );
    if (typeof o.exit == "function")
      s = o.exit;
    else
      throw new Error(
        "Unexpected value `" + o.exit + "` for `visitors.exit`, expected visitor (pass a visitor directly if you only want an enter visitor)"
      );
  } else
    throw new Error(
      "Unexpected value `" + o + "` for `enter` or `visitors`, expected visitor or object with visitors"
    );
  const u = vo(l), c = i ? 1 : -1;
  f(e, void 0, [])();
  function f(d, p, g) {
    const v = (
      /** @type {Record<string, unknown>} */
      d && typeof d == "object" ? d : {}
    );
    if (typeof v.type == "string") {
      const h = (
        // `hast`
        typeof v.tagName == "string" ? v.tagName : (
          // `xast`
          typeof v.name == "string" ? v.name : void 0
        )
      );
      Object.defineProperty(b, "name", {
        value: "node (" + (d.type + (h ? "<" + h + ">" : "")) + ")"
      });
    }
    return b;
    function b() {
      const h = !l || u(d, p, g[g.length - 1] || void 0);
      let m = ag;
      if (a && h && (m = bf(a(d, g, p)), m[0] === ni))
        return m;
      if ("children" in d && d.children) {
        const y = (
          /** @type {UnistParent} */
          d
        );
        if (y.children && m[0] !== hs) {
          let S = (i ? -1 : y.children.length) + c;
          const T = [...g, y];
          for (; S > -1 && S < y.children.length; ) {
            const x = y.children[S], I = f(x, S, T)();
            if (I[0] === ni)
              return I;
            S = typeof I[1] == "number" ? I[1] : S + c;
          }
        }
      }
      if (s && h) {
        const y = bf(s(d, g, p));
        if (y[0] === hs)
          throw new Error(
            "Unexpected value `" + y[0] + "` from `exit`, expected `CONTINUE`, `EXIT`, index, or nothing"
          );
        if (y[0] === ni || typeof y[1] == "number")
          return y;
      }
      return m;
    }
  }
}
function bf(e) {
  return Array.isArray(e) ? e : typeof e == "number" ? [cx, e] : e == null ? ag : [e];
}
function xo(e, n, t, r) {
  let i, l, o;
  l = /** @type {Visitor | Visitors} */
  n, o = t, typeof l == "function" ? gs(e, i, ms(l), o) : gs(e, i, fx(l), o);
}
function fx(e) {
  return !e || typeof e != "object" ? e : {
    enter: typeof e.enter == "function" ? ms(e.enter) : e.enter,
    exit: typeof e.exit == "function" ? ms(e.exit) : e.exit
  };
}
function ms(e) {
  return n;
  function n(t, r, i) {
    return e(t, i, r[r.length - 1]);
  }
}
const ys = {}.hasOwnProperty, px = {};
function dx(e, n) {
  const t = n || px, r = /* @__PURE__ */ new Map(), i = /* @__PURE__ */ new Map(), l = /* @__PURE__ */ new Map(), o = { ...qw, ...t.handlers }, a = {
    all: u,
    applyData: gx,
    definitionById: r,
    footnoteById: i,
    footnoteCounts: l,
    footnoteOrder: [],
    handlers: o,
    one: s,
    options: t,
    patch: hx,
    wrap: yx
  };
  return xo(e, function(c) {
    if (c.type === "definition" || c.type === "footnoteDefinition") {
      const f = String(c.identifier).toUpperCase();
      c.type === "definition" ? r.has(f) || r.set(f, c) : i.has(f) || i.set(f, c);
    }
  }), a;
  function s(c, f) {
    const { type: d } = c, p = a.handlers[d];
    if (ys.call(a.handlers, d) && p)
      return p(a, c, f);
    if (a.options.passThrough && a.options.passThrough.includes(d)) {
      if ("children" in c) {
        const { children: v, ...b } = c;
        return { ...Gl(b), children: a.all(c) };
      }
      return Gl(c);
    }
    return (a.options.unknownHandler || mx)(a, c, f);
  }
  function u(c) {
    const f = [];
    if ("children" in c) {
      const d = c.children;
      let p = -1;
      for (; ++p < d.length; ) {
        const g = a.one(d[p], c);
        if (g) {
          if (p && d[p - 1].type === "break" && (!Array.isArray(g) && g.type === "text" && (g.value = Cf(g.value)), !Array.isArray(g) && g.type === "element")) {
            const v = g.children[0];
            v && v.type === "text" && (v.value = Cf(v.value));
          }
          Array.isArray(g) ? f.push(...g) : f.push(g);
        }
      }
    }
    return f;
  }
}
function hx(e, n) {
  e.position && (n.position = iv(e));
}
function gx(e, n) {
  let t = n;
  if (e && e.data) {
    const { hChildren: r, hName: i, hProperties: l } = e.data;
    if (typeof i == "string")
      if (t.type === "element")
        t.tagName = i;
      else {
        const o = "children" in t ? t.children : [t];
        t = { type: "element", tagName: i, properties: {}, children: o };
      }
    t.type === "element" && l && Object.assign(t.properties, Gl(l)), "children" in t && t.children && r !== null && r !== void 0 && (t.children = r);
  }
  return t;
}
function mx(e, n) {
  const t = n.data || {}, r = "value" in n && !(ys.call(t, "hProperties") || ys.call(t, "hChildren")) ? { type: "text", value: n.value } : {
    type: "element",
    tagName: "div",
    properties: {},
    children: e.all(n)
  };
  return e.patch(n, r), e.applyData(n, r);
}
function yx(e, n) {
  const t = [];
  let r = -1;
  for (n && t.push({ type: "text", value: `
` }); ++r < e.length; )
    r && t.push({ type: "text", value: `
` }), t.push(e[r]);
  return n && e.length > 0 && t.push({ type: "text", value: `
` }), t;
}
function Cf(e) {
  let n = 0, t = e.charCodeAt(n);
  for (; t === 9 || t === 32; )
    n++, t = e.charCodeAt(n);
  return e.slice(n);
}
function Tf(e, n) {
  const t = dx(e, n), r = t.one(e, void 0), i = ix(t), l = Array.isArray(r) ? { type: "root", children: r } : r || { type: "root", children: [] };
  return i && l.children.push({ type: "text", value: `
` }, i), l;
}
function kx(e, n) {
  return e && "run" in e ? async function(t, r) {
    const i = (
      /** @type {HastRoot} */
      Tf(t, { file: r, ...n })
    );
    await e.run(i, r);
  } : function(t, r) {
    return (
      /** @type {HastRoot} */
      Tf(t, { file: r, ...e || n })
    );
  };
}
function Nf(e) {
  if (e)
    throw e;
}
var vl = Object.prototype.hasOwnProperty, sg = Object.prototype.toString, Af = Object.defineProperty, If = Object.getOwnPropertyDescriptor, Rf = function(n) {
  return typeof Array.isArray == "function" ? Array.isArray(n) : sg.call(n) === "[object Array]";
}, Of = function(n) {
  if (!n || sg.call(n) !== "[object Object]")
    return !1;
  var t = vl.call(n, "constructor"), r = n.constructor && n.constructor.prototype && vl.call(n.constructor.prototype, "isPrototypeOf");
  if (n.constructor && !t && !r)
    return !1;
  var i;
  for (i in n)
    ;
  return typeof i > "u" || vl.call(n, i);
}, Lf = function(n, t) {
  Af && t.name === "__proto__" ? Af(n, t.name, {
    enumerable: !0,
    configurable: !0,
    value: t.newValue,
    writable: !0
  }) : n[t.name] = t.newValue;
}, Mf = function(n, t) {
  if (t === "__proto__")
    if (vl.call(n, t)) {
      if (If)
        return If(n, t).value;
    } else return;
  return n[t];
}, vx = function e() {
  var n, t, r, i, l, o, a = arguments[0], s = 1, u = arguments.length, c = !1;
  for (typeof a == "boolean" && (c = a, a = arguments[1] || {}, s = 2), (a == null || typeof a != "object" && typeof a != "function") && (a = {}); s < u; ++s)
    if (n = arguments[s], n != null)
      for (t in n)
        r = Mf(a, t), i = Mf(n, t), a !== i && (c && i && (Of(i) || (l = Rf(i))) ? (l ? (l = !1, o = r && Rf(r) ? r : []) : o = r && Of(r) ? r : {}, Lf(a, { name: t, newValue: e(c, o, i) })) : typeof i < "u" && Lf(a, { name: t, newValue: i }));
  return a;
};
const ta = /* @__PURE__ */ Ss(vx);
function ks(e) {
  if (typeof e != "object" || e === null)
    return !1;
  const n = Object.getPrototypeOf(e);
  return (n === null || n === Object.prototype || Object.getPrototypeOf(n) === null) && !(Symbol.toStringTag in e) && !(Symbol.iterator in e);
}
function wx() {
  const e = [], n = { run: t, use: r };
  return n;
  function t(...i) {
    let l = -1;
    const o = i.pop();
    if (typeof o != "function")
      throw new TypeError("Expected function as last argument, not " + o);
    a(null, ...i);
    function a(s, ...u) {
      const c = e[++l];
      let f = -1;
      if (s) {
        o(s);
        return;
      }
      for (; ++f < i.length; )
        (u[f] === null || u[f] === void 0) && (u[f] = i[f]);
      i = u, c ? xx(c, a)(...u) : o(null, ...u);
    }
  }
  function r(i) {
    if (typeof i != "function")
      throw new TypeError(
        "Expected `middelware` to be a function, not " + i
      );
    return e.push(i), n;
  }
}
function xx(e, n) {
  let t;
  return r;
  function r(...o) {
    const a = e.length > o.length;
    let s;
    a && o.push(i);
    try {
      s = e.apply(this, o);
    } catch (u) {
      const c = (
        /** @type {Error} */
        u
      );
      if (a && t)
        throw c;
      return i(c);
    }
    a || (s && s.then && typeof s.then == "function" ? s.then(l, i) : s instanceof Error ? i(s) : l(s));
  }
  function i(o, ...a) {
    t || (t = !0, n(o, ...a));
  }
  function l(o) {
    i(null, o);
  }
}
const bn = { basename: Ex, dirname: Sx, extname: _x, join: bx, sep: "/" };
function Ex(e, n) {
  if (n !== void 0 && typeof n != "string")
    throw new TypeError('"ext" argument must be a string');
  Ii(e);
  let t = 0, r = -1, i = e.length, l;
  if (n === void 0 || n.length === 0 || n.length > e.length) {
    for (; i--; )
      if (e.codePointAt(i) === 47) {
        if (l) {
          t = i + 1;
          break;
        }
      } else r < 0 && (l = !0, r = i + 1);
    return r < 0 ? "" : e.slice(t, r);
  }
  if (n === e)
    return "";
  let o = -1, a = n.length - 1;
  for (; i--; )
    if (e.codePointAt(i) === 47) {
      if (l) {
        t = i + 1;
        break;
      }
    } else
      o < 0 && (l = !0, o = i + 1), a > -1 && (e.codePointAt(i) === n.codePointAt(a--) ? a < 0 && (r = i) : (a = -1, r = o));
  return t === r ? r = o : r < 0 && (r = e.length), e.slice(t, r);
}
function Sx(e) {
  if (Ii(e), e.length === 0)
    return ".";
  let n = -1, t = e.length, r;
  for (; --t; )
    if (e.codePointAt(t) === 47) {
      if (r) {
        n = t;
        break;
      }
    } else r || (r = !0);
  return n < 0 ? e.codePointAt(0) === 47 ? "/" : "." : n === 1 && e.codePointAt(0) === 47 ? "//" : e.slice(0, n);
}
function _x(e) {
  Ii(e);
  let n = e.length, t = -1, r = 0, i = -1, l = 0, o;
  for (; n--; ) {
    const a = e.codePointAt(n);
    if (a === 47) {
      if (o) {
        r = n + 1;
        break;
      }
      continue;
    }
    t < 0 && (o = !0, t = n + 1), a === 46 ? i < 0 ? i = n : l !== 1 && (l = 1) : i > -1 && (l = -1);
  }
  return i < 0 || t < 0 || // We saw a non-dot character immediately before the dot.
  l === 0 || // The (right-most) trimmed path component is exactly `..`.
  l === 1 && i === t - 1 && i === r + 1 ? "" : e.slice(i, t);
}
function bx(...e) {
  let n = -1, t;
  for (; ++n < e.length; )
    Ii(e[n]), e[n] && (t = t === void 0 ? e[n] : t + "/" + e[n]);
  return t === void 0 ? "." : Cx(t);
}
function Cx(e) {
  Ii(e);
  const n = e.codePointAt(0) === 47;
  let t = Tx(e, !n);
  return t.length === 0 && !n && (t = "."), t.length > 0 && e.codePointAt(e.length - 1) === 47 && (t += "/"), n ? "/" + t : t;
}
function Tx(e, n) {
  let t = "", r = 0, i = -1, l = 0, o = -1, a, s;
  for (; ++o <= e.length; ) {
    if (o < e.length)
      a = e.codePointAt(o);
    else {
      if (a === 47)
        break;
      a = 47;
    }
    if (a === 47) {
      if (!(i === o - 1 || l === 1)) if (i !== o - 1 && l === 2) {
        if (t.length < 2 || r !== 2 || t.codePointAt(t.length - 1) !== 46 || t.codePointAt(t.length - 2) !== 46) {
          if (t.length > 2) {
            if (s = t.lastIndexOf("/"), s !== t.length - 1) {
              s < 0 ? (t = "", r = 0) : (t = t.slice(0, s), r = t.length - 1 - t.lastIndexOf("/")), i = o, l = 0;
              continue;
            }
          } else if (t.length > 0) {
            t = "", r = 0, i = o, l = 0;
            continue;
          }
        }
        n && (t = t.length > 0 ? t + "/.." : "..", r = 2);
      } else
        t.length > 0 ? t += "/" + e.slice(i + 1, o) : t = e.slice(i + 1, o), r = o - i - 1;
      i = o, l = 0;
    } else a === 46 && l > -1 ? l++ : l = -1;
  }
  return t;
}
function Ii(e) {
  if (typeof e != "string")
    throw new TypeError(
      "Path must be a string. Received " + JSON.stringify(e)
    );
}
const Nx = { cwd: Ax };
function Ax() {
  return "/";
}
function vs(e) {
  return !!(e !== null && typeof e == "object" && "href" in e && e.href && "protocol" in e && e.protocol && // @ts-expect-error: indexing is fine.
  e.auth === void 0);
}
function Ix(e) {
  if (typeof e == "string")
    e = new URL(e);
  else if (!vs(e)) {
    const n = new TypeError(
      'The "path" argument must be of type string or an instance of URL. Received `' + e + "`"
    );
    throw n.code = "ERR_INVALID_ARG_TYPE", n;
  }
  if (e.protocol !== "file:") {
    const n = new TypeError("The URL must be of scheme file");
    throw n.code = "ERR_INVALID_URL_SCHEME", n;
  }
  return Rx(e);
}
function Rx(e) {
  if (e.hostname !== "") {
    const r = new TypeError(
      'File URL host must be "localhost" or empty on darwin'
    );
    throw r.code = "ERR_INVALID_FILE_URL_HOST", r;
  }
  const n = e.pathname;
  let t = -1;
  for (; ++t < n.length; )
    if (n.codePointAt(t) === 37 && n.codePointAt(t + 1) === 50) {
      const r = n.codePointAt(t + 2);
      if (r === 70 || r === 102) {
        const i = new TypeError(
          "File URL path must not include encoded / characters"
        );
        throw i.code = "ERR_INVALID_FILE_URL_PATH", i;
      }
    }
  return decodeURIComponent(n);
}
const ra = (
  /** @type {const} */
  [
    "history",
    "path",
    "basename",
    "stem",
    "extname",
    "dirname"
  ]
);
class ug {
  /**
   * Create a new virtual file.
   *
   * `options` is treated as:
   *
   * *   `string` or `Uint8Array` — `{value: options}`
   * *   `URL` — `{path: options}`
   * *   `VFile` — shallow copies its data over to the new file
   * *   `object` — all fields are shallow copied over to the new file
   *
   * Path related fields are set in the following order (least specific to
   * most specific): `history`, `path`, `basename`, `stem`, `extname`,
   * `dirname`.
   *
   * You cannot set `dirname` or `extname` without setting either `history`,
   * `path`, `basename`, or `stem` too.
   *
   * @param {Compatible | null | undefined} [value]
   *   File value.
   * @returns
   *   New instance.
   */
  constructor(n) {
    let t;
    n ? vs(n) ? t = { path: n } : typeof n == "string" || Ox(n) ? t = { value: n } : t = n : t = {}, this.cwd = "cwd" in t ? "" : Nx.cwd(), this.data = {}, this.history = [], this.messages = [], this.value, this.map, this.result, this.stored;
    let r = -1;
    for (; ++r < ra.length; ) {
      const l = ra[r];
      l in t && t[l] !== void 0 && t[l] !== null && (this[l] = l === "history" ? [...t[l]] : t[l]);
    }
    let i;
    for (i in t)
      ra.includes(i) || (this[i] = t[i]);
  }
  /**
   * Get the basename (including extname) (example: `'index.min.js'`).
   *
   * @returns {string | undefined}
   *   Basename.
   */
  get basename() {
    return typeof this.path == "string" ? bn.basename(this.path) : void 0;
  }
  /**
   * Set basename (including extname) (`'index.min.js'`).
   *
   * Cannot contain path separators (`'/'` on unix, macOS, and browsers, `'\'`
   * on windows).
   * Cannot be nullified (use `file.path = file.dirname` instead).
   *
   * @param {string} basename
   *   Basename.
   * @returns {undefined}
   *   Nothing.
   */
  set basename(n) {
    la(n, "basename"), ia(n, "basename"), this.path = bn.join(this.dirname || "", n);
  }
  /**
   * Get the parent path (example: `'~'`).
   *
   * @returns {string | undefined}
   *   Dirname.
   */
  get dirname() {
    return typeof this.path == "string" ? bn.dirname(this.path) : void 0;
  }
  /**
   * Set the parent path (example: `'~'`).
   *
   * Cannot be set if there’s no `path` yet.
   *
   * @param {string | undefined} dirname
   *   Dirname.
   * @returns {undefined}
   *   Nothing.
   */
  set dirname(n) {
    Pf(this.basename, "dirname"), this.path = bn.join(n || "", this.basename);
  }
  /**
   * Get the extname (including dot) (example: `'.js'`).
   *
   * @returns {string | undefined}
   *   Extname.
   */
  get extname() {
    return typeof this.path == "string" ? bn.extname(this.path) : void 0;
  }
  /**
   * Set the extname (including dot) (example: `'.js'`).
   *
   * Cannot contain path separators (`'/'` on unix, macOS, and browsers, `'\'`
   * on windows).
   * Cannot be set if there’s no `path` yet.
   *
   * @param {string | undefined} extname
   *   Extname.
   * @returns {undefined}
   *   Nothing.
   */
  set extname(n) {
    if (ia(n, "extname"), Pf(this.dirname, "extname"), n) {
      if (n.codePointAt(0) !== 46)
        throw new Error("`extname` must start with `.`");
      if (n.includes(".", 1))
        throw new Error("`extname` cannot contain multiple dots");
    }
    this.path = bn.join(this.dirname, this.stem + (n || ""));
  }
  /**
   * Get the full path (example: `'~/index.min.js'`).
   *
   * @returns {string}
   *   Path.
   */
  get path() {
    return this.history[this.history.length - 1];
  }
  /**
   * Set the full path (example: `'~/index.min.js'`).
   *
   * Cannot be nullified.
   * You can set a file URL (a `URL` object with a `file:` protocol) which will
   * be turned into a path with `url.fileURLToPath`.
   *
   * @param {URL | string} path
   *   Path.
   * @returns {undefined}
   *   Nothing.
   */
  set path(n) {
    vs(n) && (n = Ix(n)), la(n, "path"), this.path !== n && this.history.push(n);
  }
  /**
   * Get the stem (basename w/o extname) (example: `'index.min'`).
   *
   * @returns {string | undefined}
   *   Stem.
   */
  get stem() {
    return typeof this.path == "string" ? bn.basename(this.path, this.extname) : void 0;
  }
  /**
   * Set the stem (basename w/o extname) (example: `'index.min'`).
   *
   * Cannot contain path separators (`'/'` on unix, macOS, and browsers, `'\'`
   * on windows).
   * Cannot be nullified (use `file.path = file.dirname` instead).
   *
   * @param {string} stem
   *   Stem.
   * @returns {undefined}
   *   Nothing.
   */
  set stem(n) {
    la(n, "stem"), ia(n, "stem"), this.path = bn.join(this.dirname || "", n + (this.extname || ""));
  }
  // Normal prototypal methods.
  /**
   * Create a fatal message for `reason` associated with the file.
   *
   * The `fatal` field of the message is set to `true` (error; file not usable)
   * and the `file` field is set to the current file path.
   * The message is added to the `messages` field on `file`.
   *
   * > 🪦 **Note**: also has obsolete signatures.
   *
   * @overload
   * @param {string} reason
   * @param {MessageOptions | null | undefined} [options]
   * @returns {never}
   *
   * @overload
   * @param {string} reason
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @overload
   * @param {string} reason
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @overload
   * @param {string} reason
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {string | null | undefined} [origin]
   * @returns {never}
   *
   * @param {Error | VFileMessage | string} causeOrReason
   *   Reason for message, should use markdown.
   * @param {Node | NodeLike | MessageOptions | Point | Position | string | null | undefined} [optionsOrParentOrPlace]
   *   Configuration (optional).
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (example:
   *   `'my-package:my-rule'` or `'my-rule'`).
   * @returns {never}
   *   Never.
   * @throws {VFileMessage}
   *   Message.
   */
  fail(n, t, r) {
    const i = this.message(n, t, r);
    throw i.fatal = !0, i;
  }
  /**
   * Create an info message for `reason` associated with the file.
   *
   * The `fatal` field of the message is set to `undefined` (info; change
   * likely not needed) and the `file` field is set to the current file path.
   * The message is added to the `messages` field on `file`.
   *
   * > 🪦 **Note**: also has obsolete signatures.
   *
   * @overload
   * @param {string} reason
   * @param {MessageOptions | null | undefined} [options]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @param {Error | VFileMessage | string} causeOrReason
   *   Reason for message, should use markdown.
   * @param {Node | NodeLike | MessageOptions | Point | Position | string | null | undefined} [optionsOrParentOrPlace]
   *   Configuration (optional).
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (example:
   *   `'my-package:my-rule'` or `'my-rule'`).
   * @returns {VFileMessage}
   *   Message.
   */
  info(n, t, r) {
    const i = this.message(n, t, r);
    return i.fatal = void 0, i;
  }
  /**
   * Create a message for `reason` associated with the file.
   *
   * The `fatal` field of the message is set to `false` (warning; change may be
   * needed) and the `file` field is set to the current file path.
   * The message is added to the `messages` field on `file`.
   *
   * > 🪦 **Note**: also has obsolete signatures.
   *
   * @overload
   * @param {string} reason
   * @param {MessageOptions | null | undefined} [options]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {string} reason
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Node | NodeLike | null | undefined} parent
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {Point | Position | null | undefined} place
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @overload
   * @param {Error | VFileMessage} cause
   * @param {string | null | undefined} [origin]
   * @returns {VFileMessage}
   *
   * @param {Error | VFileMessage | string} causeOrReason
   *   Reason for message, should use markdown.
   * @param {Node | NodeLike | MessageOptions | Point | Position | string | null | undefined} [optionsOrParentOrPlace]
   *   Configuration (optional).
   * @param {string | null | undefined} [origin]
   *   Place in code where the message originates (example:
   *   `'my-package:my-rule'` or `'my-rule'`).
   * @returns {VFileMessage}
   *   Message.
   */
  message(n, t, r) {
    const i = new go(
      // @ts-expect-error: the overloads are fine.
      n,
      t,
      r
    );
    return this.path && (i.name = this.path + ":" + i.name, i.file = this.path), i.fatal = !1, this.messages.push(i), i;
  }
  /**
   * Serialize the file.
   *
   * > **Note**: which encodings are supported depends on the engine.
   * > For info on Node.js, see:
   * > <https://nodejs.org/api/util.html#whatwg-supported-encodings>.
   *
   * @param {string | null | undefined} [encoding='utf8']
   *   Character encoding to understand `value` as when it’s a `Uint8Array`
   *   (default: `'utf-8'`).
   * @returns {string}
   *   Serialized file.
   */
  toString(n) {
    return this.value === void 0 ? "" : typeof this.value == "string" ? this.value : new TextDecoder(n || void 0).decode(this.value);
  }
}
function ia(e, n) {
  if (e && e.includes(bn.sep))
    throw new Error(
      "`" + n + "` cannot be a path: did not expect `" + bn.sep + "`"
    );
}
function la(e, n) {
  if (!e)
    throw new Error("`" + n + "` cannot be empty");
}
function Pf(e, n) {
  if (!e)
    throw new Error("Setting `" + n + "` requires `path` to be set too");
}
function Ox(e) {
  return !!(e && typeof e == "object" && "byteLength" in e && "byteOffset" in e);
}
const Lx = (
  /**
   * @type {new <Parameters extends Array<unknown>, Result>(property: string | symbol) => (...parameters: Parameters) => Result}
   */
  /** @type {unknown} */
  /**
   * @this {Function}
   * @param {string | symbol} property
   * @returns {(...parameters: Array<unknown>) => unknown}
   */
  function(e) {
    const r = (
      /** @type {Record<string | symbol, Function>} */
      // Prototypes do exist.
      // type-coverage:ignore-next-line
      this.constructor.prototype
    ), i = r[e], l = function() {
      return i.apply(l, arguments);
    };
    return Object.setPrototypeOf(l, r), l;
  }
), Mx = {}.hasOwnProperty;
class Ru extends Lx {
  /**
   * Create a processor.
   */
  constructor() {
    super("copy"), this.Compiler = void 0, this.Parser = void 0, this.attachers = [], this.compiler = void 0, this.freezeIndex = -1, this.frozen = void 0, this.namespace = {}, this.parser = void 0, this.transformers = wx();
  }
  /**
   * Copy a processor.
   *
   * @deprecated
   *   This is a private internal method and should not be used.
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *   New *unfrozen* processor ({@linkcode Processor}) that is
   *   configured to work the same as its ancestor.
   *   When the descendant processor is configured in the future it does not
   *   affect the ancestral processor.
   */
  copy() {
    const n = (
      /** @type {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>} */
      new Ru()
    );
    let t = -1;
    for (; ++t < this.attachers.length; ) {
      const r = this.attachers[t];
      n.use(...r);
    }
    return n.data(ta(!0, {}, this.namespace)), n;
  }
  /**
   * Configure the processor with info available to all plugins.
   * Information is stored in an object.
   *
   * Typically, options can be given to a specific plugin, but sometimes it
   * makes sense to have information shared with several plugins.
   * For example, a list of HTML elements that are self-closing, which is
   * needed during all phases.
   *
   * > **Note**: setting information cannot occur on *frozen* processors.
   * > Call the processor first to create a new unfrozen processor.
   *
   * > **Note**: to register custom data in TypeScript, augment the
   * > {@linkcode Data} interface.
   *
   * @example
   *   This example show how to get and set info:
   *
   *   ```js
   *   import {unified} from 'unified'
   *
   *   const processor = unified().data('alpha', 'bravo')
   *
   *   processor.data('alpha') // => 'bravo'
   *
   *   processor.data() // => {alpha: 'bravo'}
   *
   *   processor.data({charlie: 'delta'})
   *
   *   processor.data() // => {charlie: 'delta'}
   *   ```
   *
   * @template {keyof Data} Key
   *
   * @overload
   * @returns {Data}
   *
   * @overload
   * @param {Data} dataset
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *
   * @overload
   * @param {Key} key
   * @returns {Data[Key]}
   *
   * @overload
   * @param {Key} key
   * @param {Data[Key]} value
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *
   * @param {Data | Key} [key]
   *   Key to get or set, or entire dataset to set, or nothing to get the
   *   entire dataset (optional).
   * @param {Data[Key]} [value]
   *   Value to set (optional).
   * @returns {unknown}
   *   The current processor when setting, the value at `key` when getting, or
   *   the entire dataset when getting without key.
   */
  data(n, t) {
    return typeof n == "string" ? arguments.length === 2 ? (sa("data", this.frozen), this.namespace[n] = t, this) : Mx.call(this.namespace, n) && this.namespace[n] || void 0 : n ? (sa("data", this.frozen), this.namespace = n, this) : this.namespace;
  }
  /**
   * Freeze a processor.
   *
   * Frozen processors are meant to be extended and not to be configured
   * directly.
   *
   * When a processor is frozen it cannot be unfrozen.
   * New processors working the same way can be created by calling the
   * processor.
   *
   * It’s possible to freeze processors explicitly by calling `.freeze()`.
   * Processors freeze automatically when `.parse()`, `.run()`, `.runSync()`,
   * `.stringify()`, `.process()`, or `.processSync()` are called.
   *
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *   The current processor.
   */
  freeze() {
    if (this.frozen)
      return this;
    const n = (
      /** @type {Processor} */
      /** @type {unknown} */
      this
    );
    for (; ++this.freezeIndex < this.attachers.length; ) {
      const [t, ...r] = this.attachers[this.freezeIndex];
      if (r[0] === !1)
        continue;
      r[0] === !0 && (r[0] = void 0);
      const i = t.call(n, ...r);
      typeof i == "function" && this.transformers.use(i);
    }
    return this.frozen = !0, this.freezeIndex = Number.POSITIVE_INFINITY, this;
  }
  /**
   * Parse text to a syntax tree.
   *
   * > **Note**: `parse` freezes the processor if not already *frozen*.
   *
   * > **Note**: `parse` performs the parse phase, not the run phase or other
   * > phases.
   *
   * @param {Compatible | undefined} [file]
   *   file to parse (optional); typically `string` or `VFile`; any value
   *   accepted as `x` in `new VFile(x)`.
   * @returns {ParseTree extends undefined ? Node : ParseTree}
   *   Syntax tree representing `file`.
   */
  parse(n) {
    this.freeze();
    const t = el(n), r = this.parser || this.Parser;
    return oa("parse", r), r(String(t), t);
  }
  /**
   * Process the given file as configured on the processor.
   *
   * > **Note**: `process` freezes the processor if not already *frozen*.
   *
   * > **Note**: `process` performs the parse, run, and stringify phases.
   *
   * @overload
   * @param {Compatible | undefined} file
   * @param {ProcessCallback<VFileWithOutput<CompileResult>>} done
   * @returns {undefined}
   *
   * @overload
   * @param {Compatible | undefined} [file]
   * @returns {Promise<VFileWithOutput<CompileResult>>}
   *
   * @param {Compatible | undefined} [file]
   *   File (optional); typically `string` or `VFile`]; any value accepted as
   *   `x` in `new VFile(x)`.
   * @param {ProcessCallback<VFileWithOutput<CompileResult>> | undefined} [done]
   *   Callback (optional).
   * @returns {Promise<VFile> | undefined}
   *   Nothing if `done` is given.
   *   Otherwise a promise, rejected with a fatal error or resolved with the
   *   processed file.
   *
   *   The parsed, transformed, and compiled value is available at
   *   `file.value` (see note).
   *
   *   > **Note**: unified typically compiles by serializing: most
   *   > compilers return `string` (or `Uint8Array`).
   *   > Some compilers, such as the one configured with
   *   > [`rehype-react`][rehype-react], return other values (in this case, a
   *   > React tree).
   *   > If you’re using a compiler that doesn’t serialize, expect different
   *   > result values.
   *   >
   *   > To register custom results in TypeScript, add them to
   *   > {@linkcode CompileResultMap}.
   *
   *   [rehype-react]: https://github.com/rehypejs/rehype-react
   */
  process(n, t) {
    const r = this;
    return this.freeze(), oa("process", this.parser || this.Parser), aa("process", this.compiler || this.Compiler), t ? i(void 0, t) : new Promise(i);
    function i(l, o) {
      const a = el(n), s = (
        /** @type {HeadTree extends undefined ? Node : HeadTree} */
        /** @type {unknown} */
        r.parse(a)
      );
      r.run(s, a, function(c, f, d) {
        if (c || !f || !d)
          return u(c);
        const p = (
          /** @type {CompileTree extends undefined ? Node : CompileTree} */
          /** @type {unknown} */
          f
        ), g = r.stringify(p, d);
        zx(g) ? d.value = g : d.result = g, u(
          c,
          /** @type {VFileWithOutput<CompileResult>} */
          d
        );
      });
      function u(c, f) {
        c || !f ? o(c) : l ? l(f) : t(void 0, f);
      }
    }
  }
  /**
   * Process the given file as configured on the processor.
   *
   * An error is thrown if asynchronous transforms are configured.
   *
   * > **Note**: `processSync` freezes the processor if not already *frozen*.
   *
   * > **Note**: `processSync` performs the parse, run, and stringify phases.
   *
   * @param {Compatible | undefined} [file]
   *   File (optional); typically `string` or `VFile`; any value accepted as
   *   `x` in `new VFile(x)`.
   * @returns {VFileWithOutput<CompileResult>}
   *   The processed file.
   *
   *   The parsed, transformed, and compiled value is available at
   *   `file.value` (see note).
   *
   *   > **Note**: unified typically compiles by serializing: most
   *   > compilers return `string` (or `Uint8Array`).
   *   > Some compilers, such as the one configured with
   *   > [`rehype-react`][rehype-react], return other values (in this case, a
   *   > React tree).
   *   > If you’re using a compiler that doesn’t serialize, expect different
   *   > result values.
   *   >
   *   > To register custom results in TypeScript, add them to
   *   > {@linkcode CompileResultMap}.
   *
   *   [rehype-react]: https://github.com/rehypejs/rehype-react
   */
  processSync(n) {
    let t = !1, r;
    return this.freeze(), oa("processSync", this.parser || this.Parser), aa("processSync", this.compiler || this.Compiler), this.process(n, i), zf("processSync", "process", t), r;
    function i(l, o) {
      t = !0, Nf(l), r = o;
    }
  }
  /**
   * Run *transformers* on a syntax tree.
   *
   * > **Note**: `run` freezes the processor if not already *frozen*.
   *
   * > **Note**: `run` performs the run phase, not other phases.
   *
   * @overload
   * @param {HeadTree extends undefined ? Node : HeadTree} tree
   * @param {RunCallback<TailTree extends undefined ? Node : TailTree>} done
   * @returns {undefined}
   *
   * @overload
   * @param {HeadTree extends undefined ? Node : HeadTree} tree
   * @param {Compatible | undefined} file
   * @param {RunCallback<TailTree extends undefined ? Node : TailTree>} done
   * @returns {undefined}
   *
   * @overload
   * @param {HeadTree extends undefined ? Node : HeadTree} tree
   * @param {Compatible | undefined} [file]
   * @returns {Promise<TailTree extends undefined ? Node : TailTree>}
   *
   * @param {HeadTree extends undefined ? Node : HeadTree} tree
   *   Tree to transform and inspect.
   * @param {(
   *   RunCallback<TailTree extends undefined ? Node : TailTree> |
   *   Compatible
   * )} [file]
   *   File associated with `node` (optional); any value accepted as `x` in
   *   `new VFile(x)`.
   * @param {RunCallback<TailTree extends undefined ? Node : TailTree>} [done]
   *   Callback (optional).
   * @returns {Promise<TailTree extends undefined ? Node : TailTree> | undefined}
   *   Nothing if `done` is given.
   *   Otherwise, a promise rejected with a fatal error or resolved with the
   *   transformed tree.
   */
  run(n, t, r) {
    Df(n), this.freeze();
    const i = this.transformers;
    return !r && typeof t == "function" && (r = t, t = void 0), r ? l(void 0, r) : new Promise(l);
    function l(o, a) {
      const s = el(t);
      i.run(n, s, u);
      function u(c, f, d) {
        const p = (
          /** @type {TailTree extends undefined ? Node : TailTree} */
          f || n
        );
        c ? a(c) : o ? o(p) : r(void 0, p, d);
      }
    }
  }
  /**
   * Run *transformers* on a syntax tree.
   *
   * An error is thrown if asynchronous transforms are configured.
   *
   * > **Note**: `runSync` freezes the processor if not already *frozen*.
   *
   * > **Note**: `runSync` performs the run phase, not other phases.
   *
   * @param {HeadTree extends undefined ? Node : HeadTree} tree
   *   Tree to transform and inspect.
   * @param {Compatible | undefined} [file]
   *   File associated with `node` (optional); any value accepted as `x` in
   *   `new VFile(x)`.
   * @returns {TailTree extends undefined ? Node : TailTree}
   *   Transformed tree.
   */
  runSync(n, t) {
    let r = !1, i;
    return this.run(n, t, l), zf("runSync", "run", r), i;
    function l(o, a) {
      Nf(o), i = a, r = !0;
    }
  }
  /**
   * Compile a syntax tree.
   *
   * > **Note**: `stringify` freezes the processor if not already *frozen*.
   *
   * > **Note**: `stringify` performs the stringify phase, not the run phase
   * > or other phases.
   *
   * @param {CompileTree extends undefined ? Node : CompileTree} tree
   *   Tree to compile.
   * @param {Compatible | undefined} [file]
   *   File associated with `node` (optional); any value accepted as `x` in
   *   `new VFile(x)`.
   * @returns {CompileResult extends undefined ? Value : CompileResult}
   *   Textual representation of the tree (see note).
   *
   *   > **Note**: unified typically compiles by serializing: most compilers
   *   > return `string` (or `Uint8Array`).
   *   > Some compilers, such as the one configured with
   *   > [`rehype-react`][rehype-react], return other values (in this case, a
   *   > React tree).
   *   > If you’re using a compiler that doesn’t serialize, expect different
   *   > result values.
   *   >
   *   > To register custom results in TypeScript, add them to
   *   > {@linkcode CompileResultMap}.
   *
   *   [rehype-react]: https://github.com/rehypejs/rehype-react
   */
  stringify(n, t) {
    this.freeze();
    const r = el(t), i = this.compiler || this.Compiler;
    return aa("stringify", i), Df(n), i(n, r);
  }
  /**
   * Configure the processor to use a plugin, a list of usable values, or a
   * preset.
   *
   * If the processor is already using a plugin, the previous plugin
   * configuration is changed based on the options that are passed in.
   * In other words, the plugin is not added a second time.
   *
   * > **Note**: `use` cannot be called on *frozen* processors.
   * > Call the processor first to create a new unfrozen processor.
   *
   * @example
   *   There are many ways to pass plugins to `.use()`.
   *   This example gives an overview:
   *
   *   ```js
   *   import {unified} from 'unified'
   *
   *   unified()
   *     // Plugin with options:
   *     .use(pluginA, {x: true, y: true})
   *     // Passing the same plugin again merges configuration (to `{x: true, y: false, z: true}`):
   *     .use(pluginA, {y: false, z: true})
   *     // Plugins:
   *     .use([pluginB, pluginC])
   *     // Two plugins, the second with options:
   *     .use([pluginD, [pluginE, {}]])
   *     // Preset with plugins and settings:
   *     .use({plugins: [pluginF, [pluginG, {}]], settings: {position: false}})
   *     // Settings only:
   *     .use({settings: {position: false}})
   *   ```
   *
   * @template {Array<unknown>} [Parameters=[]]
   * @template {Node | string | undefined} [Input=undefined]
   * @template [Output=Input]
   *
   * @overload
   * @param {Preset | null | undefined} [preset]
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *
   * @overload
   * @param {PluggableList} list
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *
   * @overload
   * @param {Plugin<Parameters, Input, Output>} plugin
   * @param {...(Parameters | [boolean])} parameters
   * @returns {UsePlugin<ParseTree, HeadTree, TailTree, CompileTree, CompileResult, Input, Output>}
   *
   * @param {PluggableList | Plugin | Preset | null | undefined} value
   *   Usable value.
   * @param {...unknown} parameters
   *   Parameters, when a plugin is given as a usable value.
   * @returns {Processor<ParseTree, HeadTree, TailTree, CompileTree, CompileResult>}
   *   Current processor.
   */
  use(n, ...t) {
    const r = this.attachers, i = this.namespace;
    if (sa("use", this.frozen), n != null) if (typeof n == "function")
      s(n, t);
    else if (typeof n == "object")
      Array.isArray(n) ? a(n) : o(n);
    else
      throw new TypeError("Expected usable value, not `" + n + "`");
    return this;
    function l(u) {
      if (typeof u == "function")
        s(u, []);
      else if (typeof u == "object")
        if (Array.isArray(u)) {
          const [c, ...f] = (
            /** @type {PluginTuple<Array<unknown>>} */
            u
          );
          s(c, f);
        } else
          o(u);
      else
        throw new TypeError("Expected usable value, not `" + u + "`");
    }
    function o(u) {
      if (!("plugins" in u) && !("settings" in u))
        throw new Error(
          "Expected usable value but received an empty preset, which is probably a mistake: presets typically come with `plugins` and sometimes with `settings`, but this has neither"
        );
      a(u.plugins), u.settings && (i.settings = ta(!0, i.settings, u.settings));
    }
    function a(u) {
      let c = -1;
      if (u != null) if (Array.isArray(u))
        for (; ++c < u.length; ) {
          const f = u[c];
          l(f);
        }
      else
        throw new TypeError("Expected a list of plugins, not `" + u + "`");
    }
    function s(u, c) {
      let f = -1, d = -1;
      for (; ++f < r.length; )
        if (r[f][0] === u) {
          d = f;
          break;
        }
      if (d === -1)
        r.push([u, ...c]);
      else if (c.length > 0) {
        let [p, ...g] = c;
        const v = r[d][1];
        ks(v) && ks(p) && (p = ta(!0, v, p)), r[d] = [u, p, ...g];
      }
    }
  }
}
const Px = new Ru().freeze();
function oa(e, n) {
  if (typeof n != "function")
    throw new TypeError("Cannot `" + e + "` without `parser`");
}
function aa(e, n) {
  if (typeof n != "function")
    throw new TypeError("Cannot `" + e + "` without `compiler`");
}
function sa(e, n) {
  if (n)
    throw new Error(
      "Cannot call `" + e + "` on a frozen processor.\nCreate a new processor first, by calling it: use `processor()` instead of `processor`."
    );
}
function Df(e) {
  if (!ks(e) || typeof e.type != "string")
    throw new TypeError("Expected node, got `" + e + "`");
}
function zf(e, n, t) {
  if (!t)
    throw new Error(
      "`" + e + "` finished async. Use `" + n + "` instead"
    );
}
function el(e) {
  return Dx(e) ? e : new ug(e);
}
function Dx(e) {
  return !!(e && typeof e == "object" && "message" in e && "messages" in e);
}
function zx(e) {
  return typeof e == "string" || Fx(e);
}
function Fx(e) {
  return !!(e && typeof e == "object" && "byteLength" in e && "byteOffset" in e);
}
const Bx = "https://github.com/remarkjs/react-markdown/blob/main/changelog.md", Ff = [], Bf = { allowDangerousHtml: !0 }, Ux = /^(https?|ircs?|mailto|xmpp)$/i, $x = [
  { from: "astPlugins", id: "remove-buggy-html-in-markdown-parser" },
  { from: "allowDangerousHtml", id: "remove-buggy-html-in-markdown-parser" },
  {
    from: "allowNode",
    id: "replace-allownode-allowedtypes-and-disallowedtypes",
    to: "allowElement"
  },
  {
    from: "allowedTypes",
    id: "replace-allownode-allowedtypes-and-disallowedtypes",
    to: "allowedElements"
  },
  { from: "className", id: "remove-classname" },
  {
    from: "disallowedTypes",
    id: "replace-allownode-allowedtypes-and-disallowedtypes",
    to: "disallowedElements"
  },
  { from: "escapeHtml", id: "remove-buggy-html-in-markdown-parser" },
  { from: "includeElementIndex", id: "#remove-includeelementindex" },
  {
    from: "includeNodeIndex",
    id: "change-includenodeindex-to-includeelementindex"
  },
  { from: "linkTarget", id: "remove-linktarget" },
  { from: "plugins", id: "change-plugins-to-remarkplugins", to: "remarkPlugins" },
  { from: "rawSourcePos", id: "#remove-rawsourcepos" },
  { from: "renderers", id: "change-renderers-to-components", to: "components" },
  { from: "source", id: "change-source-to-children", to: "children" },
  { from: "sourcePos", id: "#remove-sourcepos" },
  { from: "transformImageUri", id: "#add-urltransform", to: "urlTransform" },
  { from: "transformLinkUri", id: "#add-urltransform", to: "urlTransform" }
];
function jx(e) {
  const n = Hx(e), t = Vx(e);
  return Wx(n.runSync(n.parse(t), t), e);
}
function Hx(e) {
  const n = e.rehypePlugins || Ff, t = e.remarkPlugins || Ff, r = e.remarkRehypeOptions ? { ...e.remarkRehypeOptions, ...Bf } : Bf;
  return Px().use(Sw).use(t).use(kx, r).use(n);
}
function Vx(e) {
  const n = e.children || "", t = new ug();
  return typeof n == "string" && (t.value = n), t;
}
function Wx(e, n) {
  const t = n.allowedElements, r = n.allowElement, i = n.components, l = n.disallowedElements, o = n.skipHtml, a = n.unwrapDisallowed, s = n.urlTransform || Kx;
  for (const c of $x)
    Object.hasOwn(n, c.from) && ("" + c.from + (c.to ? "use `" + c.to + "` instead" : "remove it") + Bx + c.id, void 0);
  return xo(e, u), Mh(e, {
    Fragment: ee.Fragment,
    components: i,
    ignoreInvalidStyle: !0,
    jsx: ee.jsx,
    jsxs: ee.jsxs,
    passKeys: !0,
    passNode: !0
  });
  function u(c, f, d) {
    if (c.type === "raw" && d && typeof f == "number")
      return o ? d.children.splice(f, 1) : d.children[f] = { type: "text", value: c.value }, f;
    if (c.type === "element") {
      let p;
      for (p in Jo)
        if (Object.hasOwn(Jo, p) && Object.hasOwn(c.properties, p)) {
          const g = c.properties[p], v = Jo[p];
          (v === null || v.includes(c.tagName)) && (c.properties[p] = s(String(g || ""), p, c));
        }
    }
    if (c.type === "element") {
      let p = t ? !t.includes(c.tagName) : l ? l.includes(c.tagName) : !1;
      if (!p && r && typeof f == "number" && (p = !r(c, f, d)), p && d && typeof f == "number")
        return a && c.children ? d.children.splice(f, 1, ...c.children) : d.children.splice(f, 1), f;
    }
  }
}
function Kx(e) {
  const n = e.indexOf(":"), t = e.indexOf("?"), r = e.indexOf("#"), i = e.indexOf("/");
  return (
    // If there is no protocol, it’s relative.
    n === -1 || // If the first colon is after a `?`, `#`, or `/`, it’s not a protocol.
    i !== -1 && n > i || t !== -1 && n > t || r !== -1 && n > r || // It is a protocol, it should be allowed.
    Ux.test(e.slice(0, n)) ? e : ""
  );
}
function Uf(e, n) {
  const t = String(e);
  if (typeof n != "string")
    throw new TypeError("Expected character");
  let r = 0, i = t.indexOf(n);
  for (; i !== -1; )
    r++, i = t.indexOf(n, i + n.length);
  return r;
}
function Gx(e) {
  if (typeof e != "string")
    throw new TypeError("Expected a string");
  return e.replace(/[|\\{}()[\]^$+*?.]/g, "\\$&").replace(/-/g, "\\x2d");
}
function Qx(e, n, t) {
  const i = vo((t || {}).ignore || []), l = qx(n);
  let o = -1;
  for (; ++o < l.length; )
    gs(e, a);
  function a(u, c, f) {
    if (u.type === "text" && typeof f == "number")
      return s(u, c, f);
    if (i(u, f, c[c.length - 1])) return hs;
  }
  function s(u, c, f) {
    const d = c[c.length - 1], p = l[o][0], g = l[o][1];
    let v = 0, b = !1, h = [];
    p.lastIndex = 0;
    let m = p.exec(u.value);
    for (; m; ) {
      const S = m.index, T = {
        index: m.index,
        input: m.input,
        stack: [...c, u]
      };
      let x = g(...m, T);
      if (typeof x == "string" && (x = x.length > 0 ? { type: "text", value: x } : void 0), x !== !1) {
        if (v !== S && y({ type: "text", value: u.value.slice(v, S) }), Array.isArray(x))
          for (const I of x) y(I);
        else x && y(x);
        v = S + m[0].length, b = !0;
      }
      if (x === !1 || m[0].length === 0) {
        const I = u.value.codePointAt(S) || 0;
        p.lastIndex = S + (/[uv]/.test(p.flags) && I > 65535 ? 2 : 1);
      }
      if (!p.global)
        break;
      m = p.exec(u.value);
    }
    return b ? (v < u.value.length && y({ type: "text", value: u.value.slice(v) }), d.children.splice(f, 1, ...h)) : h = [u], f + h.length;
    function y(S) {
      const T = h[h.length - 1];
      T && T.type === "text" && S.type === "text" ? T.value += S.value : h.push(S);
    }
  }
}
function qx(e) {
  if (!Array.isArray(e))
    throw new TypeError("Expected find and replace tuple or list of tuples");
  const n = [], t = !e[0] || Array.isArray(e[0]) ? (
    /** @type {FindAndReplaceList} */
    e
  ) : [
    /** @type {FindAndReplaceTuple} */
    e
  ];
  let r = -1;
  for (; ++r < t.length; ) {
    const i = t[r];
    n.push([Yx(i[0]), Xx(i[1])]);
  }
  return n;
}
function Yx(e) {
  return typeof e == "string" ? new RegExp(Gx(e), "g") : e;
}
function Xx(e) {
  return typeof e == "function" ? e : function() {
    return e;
  };
}
const ua = "phrasing", ca = ["autolink", "link", "image", "label"];
function Zx() {
  return {
    transforms: [l0],
    enter: {
      literalAutolink: e0,
      literalAutolinkEmail: fa,
      literalAutolinkHttp: fa,
      literalAutolinkWww: fa
    },
    exit: {
      literalAutolink: i0,
      literalAutolinkEmail: r0,
      literalAutolinkHttp: n0,
      literalAutolinkWww: t0
    }
  };
}
function Jx() {
  return {
    unsafe: [
      {
        character: "@",
        before: "[+\\-.\\w]",
        after: "[\\-.\\w]",
        inConstruct: ua,
        notInConstruct: ca
      },
      {
        character: ".",
        before: "[Ww]{3}",
        inConstruct: ua,
        notInConstruct: ca
      },
      {
        character: ":",
        before: "[PSps]",
        after: "\\/",
        inConstruct: ua,
        notInConstruct: ca
      }
    ]
  };
}
function e0(e) {
  this.enter(
    { type: "link", title: null, url: "", children: [], position: void 0 },
    e
  );
}
function fa(e) {
  this.config.enter.autolinkProtocol.call(this, e);
}
function n0(e) {
  this.config.exit.autolinkProtocol.call(this, e);
}
function t0(e) {
  this.config.exit.data.call(this, e);
  const n = this.stack[this.stack.length - 1];
  n.type, n.url = "http://" + this.sliceSerialize(e);
}
function r0(e) {
  this.config.exit.autolinkEmail.call(this, e);
}
function i0(e) {
  this.exit(e);
}
function l0(e) {
  Qx(
    e,
    [
      [
        new RegExp("(?<![\\da-z])(https?:\\/\\/|www(?=\\.))([\\w-]*\\.[\\w\\-.]*)([^\\t\\n\\r ]*)", "gi"),
        o0
      ],
      [
        new RegExp("(?<![\\w+\\-.@])xmpp:([\\w+\\-.]+)@([\\w-]+(?:\\.[\\w-]+)+)(\\/(?:[\\w\\-/]|\\.(?=[\\dA-Za-z]))*)?", "g"),
        u0
      ],
      [new RegExp("(?<![\\w+\\-.@])mailto:([\\w+\\-.]+)@([\\w-]+(?:\\.[\\w-]+)+)", "g"), s0],
      [
        new RegExp("(?<![\\w+\\-.]|(?:^|[^\\d@A-Za-z])(?:mailto|xmpp):)([\\w+\\-.]+)@([\\w-]+(?:\\.[\\w-]+)+)", "g"),
        a0
      ]
    ],
    { ignore: ["link", "linkReference"] }
  );
}
function o0(e, n, t, r, i) {
  if (!p0(i))
    return !1;
  let l = "";
  if (/^w/i.test(n) && (t = n + t, n = "", l = "http://"), Ni(t.charCodeAt(0)) || !c0(t))
    return !1;
  const o = f0(t + r), a = {
    type: "link",
    title: null,
    url: l + n + o[0],
    children: [{ type: "text", value: n + o[0], position: void 0 }],
    position: void 0
  };
  return o[1] ? [a, { type: "text", value: o[1], position: void 0 }] : a;
}
function a0(e, n, t) {
  return /[\d\-_]$/.test(t) ? !1 : {
    type: "link",
    title: null,
    url: "mailto:" + n + "@" + t,
    children: [{ type: "text", value: n + "@" + t, position: void 0 }],
    position: void 0
  };
}
function s0(e, n, t) {
  if (/[\d\-_]$/.test(t))
    return !1;
  const r = "mailto:" + n + "@" + t;
  return {
    type: "link",
    title: null,
    url: r,
    children: [{ type: "text", value: r, position: void 0 }],
    position: void 0
  };
}
function u0(e, n, t, r, i) {
  if (/[\d\-_]$/.test(t) || r && (!/[A-Za-z]$/.test(r) || i.input.charAt(i.index + e.length) === "@"))
    return !1;
  const l = "xmpp:" + n + "@" + t + (r || "");
  return {
    type: "link",
    title: null,
    url: l,
    children: [{ type: "text", value: l, position: void 0 }],
    position: void 0
  };
}
function c0(e) {
  const n = e.split(".");
  return !(n.length < 2 || n[n.length - 1] && (/_/.test(n[n.length - 1]) || !/[\dA-Za-z]/.test(n[n.length - 1])) || n[n.length - 2] && (/_/.test(n[n.length - 2]) || !/[\dA-Za-z]/.test(n[n.length - 2])));
}
function f0(e) {
  let n = e.length;
  for (; n > 0; ) {
    const o = e.charCodeAt(n - 1);
    if (o === 33 || o === 34 || o === 38 || o === 39 || o === 41 || o === 44 || o === 46 || o === 58 || o === 59 || o === 60 || o === 62 || o === 63 || o === 93 || o === 125)
      n--;
    else
      break;
  }
  if (n === e.length)
    return [e, void 0];
  let t = e.slice(n);
  e = e.slice(0, n);
  let r = t.indexOf(")");
  const i = Uf(e, "(");
  let l = Uf(e, ")");
  for (; r !== -1 && i > l; )
    e += t.slice(0, r + 1), t = t.slice(r + 1), r = t.indexOf(")"), l++;
  return [e, t];
}
function p0(e) {
  const n = e.input.charCodeAt(e.index - 1);
  return e.index === 0 || Rt(n) || Ni(n);
}
cg.peek = x0;
function d0() {
  this.buffer();
}
function h0(e) {
  this.enter({ type: "footnoteReference", identifier: "", label: "" }, e);
}
function g0() {
  this.buffer();
}
function m0(e) {
  this.enter(
    { type: "footnoteDefinition", identifier: "", label: "", children: [] },
    e
  );
}
function y0(e) {
  const n = this.resume(), t = this.stack[this.stack.length - 1];
  t.type, t.identifier = wn(
    this.sliceSerialize(e)
  ).toLowerCase(), t.label = n;
}
function k0(e) {
  this.exit(e);
}
function v0(e) {
  const n = this.resume(), t = this.stack[this.stack.length - 1];
  t.type, t.identifier = wn(
    this.sliceSerialize(e)
  ).toLowerCase(), t.label = n;
}
function w0(e) {
  this.exit(e);
}
function x0() {
  return "[";
}
function cg(e, n, t, r) {
  const i = t.createTracker(r);
  let l = i.move("[^");
  const o = t.enter("footnoteReference"), a = t.enter("reference");
  return l += i.move(
    t.safe(t.associationId(e), { after: "]", before: l })
  ), a(), o(), l += i.move("]"), l;
}
function E0() {
  return {
    enter: {
      gfmFootnoteCallString: d0,
      gfmFootnoteCall: h0,
      gfmFootnoteDefinitionLabelString: g0,
      gfmFootnoteDefinition: m0
    },
    exit: {
      gfmFootnoteCallString: y0,
      gfmFootnoteCall: k0,
      gfmFootnoteDefinitionLabelString: v0,
      gfmFootnoteDefinition: w0
    }
  };
}
function S0(e) {
  let n = !1;
  return e && e.firstLineBlank && (n = !0), {
    handlers: { footnoteDefinition: t, footnoteReference: cg },
    // This is on by default already.
    unsafe: [{ character: "[", inConstruct: ["label", "phrasing", "reference"] }]
  };
  function t(r, i, l, o) {
    const a = l.createTracker(o);
    let s = a.move("[^");
    const u = l.enter("footnoteDefinition"), c = l.enter("label");
    return s += a.move(
      l.safe(l.associationId(r), { before: s, after: "]" })
    ), c(), s += a.move("]:"), r.children && r.children.length > 0 && (a.shift(4), s += a.move(
      (n ? `
` : " ") + l.indentLines(
        l.containerFlow(r, a.current()),
        n ? fg : _0
      )
    )), u(), s;
  }
}
function _0(e, n, t) {
  return n === 0 ? e : fg(e, n, t);
}
function fg(e, n, t) {
  return (t ? "" : "    ") + e;
}
const b0 = [
  "autolink",
  "destinationLiteral",
  "destinationRaw",
  "reference",
  "titleQuote",
  "titleApostrophe"
];
Ou.attention = I0;
Ou.peek = R0;
function C0() {
  return {
    canContainEols: ["delete"],
    enter: { strikethrough: N0 },
    exit: { strikethrough: A0 }
  };
}
function T0() {
  return {
    handlers: { delete: Ou },
    unsafe: [
      {
        character: "~",
        inConstruct: "phrasing",
        notInConstruct: b0
      }
    ]
  };
}
function N0(e) {
  this.enter({ type: "delete", children: [], position: void 0 }, e);
}
function A0(e) {
  this.exit(e);
}
function Ou(e, n, t, r) {
  const i = t.createTracker(r), l = t.stack.includes("strikethrough") ? "~" : "~~", o = t.enter("strikethrough");
  let a = i.move(l);
  return a += t.containerPhrasing(e, {
    ...i.current(),
    before: a,
    after: "~"
  }), a += i.move(l), o(), a;
}
function I0() {
  return { construct: "strikethrough", markers: ["~"], sizes: [2, 1] };
}
function R0() {
  return "~";
}
function O0(e) {
  return e.length;
}
function L0(e, n) {
  const t = n || {}, r = (t.align || []).concat(), i = t.stringLength || O0, l = [], o = [], a = [], s = [];
  let u = 0, c = -1;
  for (; ++c < e.length; ) {
    const v = [], b = [];
    let h = -1;
    for (e[c].length > u && (u = e[c].length); ++h < e[c].length; ) {
      const m = M0(e[c][h]);
      if (t.alignDelimiters !== !1) {
        const y = i(m);
        b[h] = y, (s[h] === void 0 || y > s[h]) && (s[h] = y);
      }
      v.push(m);
    }
    o[c] = v, a[c] = b;
  }
  let f = -1;
  if (typeof r == "object" && "length" in r)
    for (; ++f < u; )
      l[f] = $f(r[f]);
  else {
    const v = $f(r);
    for (; ++f < u; )
      l[f] = v;
  }
  f = -1;
  const d = [], p = [];
  for (; ++f < u; ) {
    const v = l[f];
    let b = "", h = "";
    v === 99 ? (b = ":", h = ":") : v === 108 ? b = ":" : v === 114 && (h = ":");
    let m = t.alignDelimiters === !1 ? 1 : Math.max(
      1,
      s[f] - b.length - h.length
    );
    const y = b + "-".repeat(m) + h;
    t.alignDelimiters !== !1 && (m = b.length + m + h.length, m > s[f] && (s[f] = m), p[f] = m), d[f] = y;
  }
  o.splice(1, 0, d), a.splice(1, 0, p), c = -1;
  const g = [];
  for (; ++c < o.length; ) {
    const v = o[c], b = a[c], h = t.fillRows === !1 ? Math.max(1, o[c === 1 ? 0 : c].length) : u;
    f = -1;
    const m = [];
    for (; ++f < h; ) {
      const y = v[f] || "";
      let S = "", T = "";
      if (t.alignDelimiters !== !1) {
        const x = s[f] - (b[f] || 0), I = l[f];
        if (I === 114)
          S = " ".repeat(x);
        else if (I === 99) {
          const R = x / 2;
          x % 2 ? (S = " ".repeat(R + 0.5), T = " ".repeat(R - 0.5)) : (S = " ".repeat(R), T = S);
        } else
          T = " ".repeat(x);
      }
      t.delimiterStart !== !1 && !f && m.push("|"), t.padding !== !1 && // Don’t add the opening space if we’re not aligning and the cell is
      // empty: there will be a closing space.
      !(t.alignDelimiters === !1 && y === "") && (t.delimiterStart !== !1 || f) && m.push(" "), t.alignDelimiters !== !1 && m.push(S), m.push(y), t.alignDelimiters !== !1 && m.push(T), t.padding !== !1 && m.push(" "), (t.delimiterEnd !== !1 || f !== h - 1) && m.push("|");
    }
    g.push(
      t.delimiterEnd === !1 ? m.join("").replace(/ +$/, "") : m.join("")
    );
  }
  return g.join(`
`);
}
function M0(e) {
  return e == null ? "" : String(e);
}
function $f(e) {
  const n = typeof e == "string" ? e.codePointAt(0) : 0;
  return n === 67 || n === 99 ? 99 : n === 76 || n === 108 ? 108 : n === 82 || n === 114 ? 114 : 0;
}
const P0 = (
  /** @type {(node?: unknown) => node is Exclude<PhrasingContent, Html>} */
  vo([
    "break",
    "delete",
    "emphasis",
    // To do: next major: removed since footnotes were added to GFM.
    "footnote",
    "footnoteReference",
    "image",
    "imageReference",
    "inlineCode",
    // Enabled by `mdast-util-math`:
    "inlineMath",
    "link",
    "linkReference",
    // Enabled by `mdast-util-mdx`:
    "mdxJsxTextElement",
    // Enabled by `mdast-util-mdx`:
    "mdxTextExpression",
    "strong",
    "text",
    // Enabled by `mdast-util-directive`:
    "textDirective"
  ])
);
function D0(e, n, t, r) {
  const i = t.enter("blockquote"), l = t.createTracker(r);
  l.move("> "), l.shift(2);
  const o = t.indentLines(
    t.containerFlow(e, l.current()),
    z0
  );
  return i(), o;
}
function z0(e, n, t) {
  return ">" + (t ? "" : " ") + e;
}
function F0(e, n) {
  return jf(e, n.inConstruct, !0) && !jf(e, n.notInConstruct, !1);
}
function jf(e, n, t) {
  if (typeof n == "string" && (n = [n]), !n || n.length === 0)
    return t;
  let r = -1;
  for (; ++r < n.length; )
    if (e.includes(n[r]))
      return !0;
  return !1;
}
function Hf(e, n, t, r) {
  let i = -1;
  for (; ++i < t.unsafe.length; ) {
    const l = t.unsafe[i];
    if (l.character === `
` && !l.before && !l.after && F0(t.stack, l))
      return /[\t ]/.test(r.before) ? "" : " ";
  }
  return `\\
`;
}
function B0(e, n) {
  const t = String(e);
  let r = t.indexOf(n), i = r, l = 0, o = 0;
  if (typeof n != "string")
    throw new TypeError("Expected substring");
  for (; r !== -1; )
    r === i ? ++l > o && (o = l) : l = 1, i = r + n.length, r = t.indexOf(n, i);
  return o;
}
function U0(e, n) {
  return !!(n.options.fences === !1 && e.value && // If there’s no info…
  !e.lang && // And there’s a non-whitespace character…
  /[^\n\r ]/.test(e.value) && // And the value doesn’t start or end in a blank…
  !/^[\t ]*(?:[\n\r]|$)|(?:^|[\n\r])[\t ]*$/.test(e.value));
}
function $0(e) {
  const n = e.options.fence || "`";
  if (n !== "`" && n !== "~")
    throw new Error(
      "Cannot serialize code with `" + n + "` for `options.fence`, expected `` ` `` or `~`"
    );
  return n;
}
function j0(e, n, t, r) {
  const i = $0(t), l = e.value || "";
  if (U0(e, t)) {
    const f = t.enter("codeIndented"), d = t.indentLines(l, H0);
    return f(), d;
  }
  const o = t.createTracker(r), a = i.repeat(Math.max(B0(l, i) + 1, 3)), s = t.enter("codeFenced"), u = i === "`" ? "GraveAccent" : "Tilde";
  let c = o.move(a);
  if (e.lang) {
    const f = t.enter(`codeFencedLang${u}`);
    c += o.move(
      t.safe(e.lang, {
        before: c,
        after: " ",
        encode: ["`"],
        ...o.current()
      })
    ), f();
  }
  if (e.lang && e.meta) {
    const f = t.enter(`codeFencedMeta${u}`);
    c += o.move(" "), c += o.move(
      t.safe(e.meta, {
        before: c,
        after: `
`,
        encode: ["`"],
        ...o.current()
      })
    ), f();
  }
  return c += o.move(`
`), l && (c += o.move(l + `
`)), c += o.move(a), s(), c;
}
function H0(e, n, t) {
  return (t ? "" : "    ") + e;
}
function Lu(e) {
  const n = e.options.quote || '"';
  if (n !== '"' && n !== "'")
    throw new Error(
      "Cannot serialize title with `" + n + "` for `options.quote`, expected `\"`, or `'`"
    );
  return n;
}
function V0(e, n, t, r) {
  const i = Lu(t), l = i === '"' ? "Quote" : "Apostrophe", o = t.enter("definition");
  let a = t.enter("label");
  const s = t.createTracker(r);
  let u = s.move("[");
  return u += s.move(
    t.safe(t.associationId(e), {
      before: u,
      after: "]",
      ...s.current()
    })
  ), u += s.move("]: "), a(), // If there’s no url, or…
  !e.url || // If there are control characters, whitespace, or a leading `<`.
  /^<|[\0- \u007F]/.test(e.url) ? (a = t.enter("destinationLiteral"), u += s.move("<"), u += s.move(
    t.safe(e.url, { before: u, after: ">", ...s.current() })
  ), u += s.move(">")) : (a = t.enter("destinationRaw"), u += s.move(
    t.safe(e.url, {
      before: u,
      after: e.title ? " " : `
`,
      ...s.current()
    })
  )), a(), e.title && (a = t.enter(`title${l}`), u += s.move(" " + i), u += s.move(
    t.safe(e.title, {
      before: u,
      after: i,
      ...s.current()
    })
  ), u += s.move(i), a()), o(), u;
}
function W0(e) {
  const n = e.options.emphasis || "*";
  if (n !== "*" && n !== "_")
    throw new Error(
      "Cannot serialize emphasis with `" + n + "` for `options.emphasis`, expected `*`, or `_`"
    );
  return n;
}
function Ql(e) {
  const n = e.codePointAt(0);
  return n === void 0 ? "" : String.fromCodePoint(n);
}
function sr(e) {
  const n = e.codePointAt(e.length - 2);
  return n !== void 0 && n > 65535 ? e.slice(-2) : e.slice(-1);
}
function pg(e) {
  return "&#x" + e.toString(16).toUpperCase() + ";";
}
function Vf(e, n, t) {
  const r = ct(e), i = ct(n);
  return r === void 0 ? i === void 0 ? (
    // Letter inside:
    // we have to encode *both* letters for `_` as it is looser.
    // it already forms for `*` (and GFMs `~`).
    t === "_" ? { inside: !0, outside: !0 } : { inside: !1, outside: !1 }
  ) : i === 1 ? (
    // Whitespace inside: encode both (letter, whitespace).
    { inside: !0, outside: !0 }
  ) : (
    // Punctuation inside: encode outer (letter)
    { inside: !1, outside: !0 }
  ) : r === 1 ? i === void 0 ? (
    // Letter inside: already forms.
    { inside: !1, outside: !1 }
  ) : i === 1 ? (
    // Whitespace inside: encode both (whitespace).
    { inside: !0, outside: !0 }
  ) : (
    // Punctuation inside: already forms.
    { inside: !1, outside: !1 }
  ) : i === void 0 ? (
    // Letter inside: already forms.
    { inside: !1, outside: !1 }
  ) : i === 1 ? (
    // Whitespace inside: encode inner (whitespace).
    { inside: !0, outside: !1 }
  ) : (
    // Punctuation inside: already forms.
    { inside: !1, outside: !1 }
  );
}
function K0(e) {
  let n = 0, t = e.charCodeAt(n);
  for (; t === 9 || t === 32; )
    t = e.charCodeAt(++n);
  if (t !== 60) return;
  if (t = e.charCodeAt(++n), t === 33)
    return t = e.charCodeAt(++n), t === 45 ? 2 : t === 91 ? 5 : Ne(t) ? 4 : void 0;
  if (t === 63) return 3;
  const r = t === 47;
  if (r && (t = e.charCodeAt(++n)), !Ne(t)) return;
  const i = n;
  for (; t === 45 || Ae(t); )
    t = e.charCodeAt(++n);
  const l = e.slice(i, n).toLowerCase();
  return !r && t !== 47 && ds.includes(l) ? 1 : Yh.includes(l) ? 6 : 7;
}
const dg = /* @__PURE__ */ new Map([
  ["*", !1],
  ["_", !0]
]);
function G0(e, n, t) {
  const r = /* @__PURE__ */ new Set();
  for (const l of e) {
    const o = t.get(l);
    if (o && l.attention && n.some((a) => a.attention === l.attention))
      for (const a of o.tokens)
        r.add(a.attention);
  }
  const i = [];
  for (const l of e)
    l.attention && r.delete(l.attention) && i.push(l.attention);
  return i.reverse(), i;
}
function hg(e, n, t) {
  const r = [], i = /* @__PURE__ */ new Map(), l = /* @__PURE__ */ new Map();
  let o = 0;
  for (; o < e.length; ) {
    if (!e[o].attention) {
      o++;
      continue;
    }
    const a = e[o].value.charAt(0), s = dg.get(a);
    let u = o + 1;
    for (; u < e.length && e[u].attention && e[u].value.charAt(0) === a; )
      u++;
    const c = o ? e[o - 1].value : n, f = ct(c.charCodeAt(c.length - 1)), d = ct(
      (u < e.length ? e[u].value : t).charCodeAt(0)
    ), p = !d || d === 2 && !!f, g = !f || f === 2 && !!d, v = {
      tokens: e.slice(o, u),
      markers: [],
      start: 0,
      end: 0,
      // Underscores are strict, they cannot open or close inside words.
      open: s ? p && (!!f || !g) : p,
      close: s ? g && (!!d || !p) : g,
      // All builtins can split runs.
      split: s !== void 0
    };
    for (const b of v.tokens) {
      i.set(b, [...v.tokens]), l.set(b, v);
      let h = b.value.length;
      for (; h--; ) v.markers.push(b);
    }
    v.end = v.markers.length, r.push(v), o = u;
  }
  for (q0(r, i), o = -1; ++o < e.length; ) {
    const a = i.get(e[o]);
    if (a) return { attention: G0(e, a, l), index: o };
  }
}
function nl(e, n) {
  const t = e[n ? 0 : e.length - 1];
  if (!t || t.attention) return;
  const r = n ? Ql(t.value) : sr(t.value), i = pg(
    /** @type {number} */
    r.codePointAt(0)
  );
  if (n)
    t.value = i + t.value.slice(r.length);
  else {
    let l = t.value.slice(0, t.value.length - r.length), o = 0;
    for (; l.charCodeAt(l.length - 1 - o) === 92; )
      o++;
    o % 2 && (l += "\\"), t.value = l + i;
  }
}
function Q0(e, n, t, r, i) {
  for (const l of t.attention) {
    const o = n.get(l) || l.sequences[0];
    for (const a of l.sequences) {
      if (a === o) continue;
      const s = new Map(n);
      s.set(l, a);
      const u = Eo(e, s, r, i), c = hg(u, r, i);
      if (!c || c.index > t.index)
        return { chosen: s, mistake: c, tokens: u };
    }
  }
}
function q0(e, n) {
  const t = /* @__PURE__ */ new Map();
  for (const r of e) {
    const i = r.tokens[0].value.charAt(0);
    let l = t.get(i);
    l || (l = [], t.set(i, l));
    let o = r.close ? l.length : 0;
    for (; o-- && r.start < r.end; ) {
      const a = l[o], s = a.end - a.start, u = r.end - r.start;
      if (r.split ? (
        // The rule of 3, on the sizes that are left.
        (a.close || r.open) && u % 3 && !((s + u) % 3)
      ) : (
        // Others pair whole runs of the same size.
        s !== a.markers.length || s !== u
      ))
        continue;
      const c = r.split ? s > 1 && u > 1 ? 2 : 1 : u, f = a.markers.slice(a.end - c, a.end), d = r.markers.slice(r.start, r.start + c), p = f[0], g = d[0];
      if (
        // Whole sequences:
        // the markers of a sequence are next to each other,
        // so if the first and last marker are of one sequence of that size,
        // all markers are exactly that sequence.
        p === f[c - 1] && p.value.length === c && g === d[c - 1] && g.value.length === c && // Of the same attention, so its opening and closing sequence.
        p.attention === g.attention
      )
        n.delete(p), n.delete(g);
      else {
        const v = [.../* @__PURE__ */ new Set([...f, ...d])];
        for (const b of v) {
          const h = n.get(b);
          h && h.push(...v);
        }
      }
      a.end -= c, r.start += c, a.start === a.end && l.splice(o, 1), o = l.length;
    }
    r.open && r.start < r.end && l.push(r);
  }
}
function Y0(e, n, t) {
  if (n.length === 0)
    throw new Error(
      "Cannot serialize `" + e + "` as attention without markers, expected one or more markers"
    );
  if (t.length === 0)
    throw new Error(
      "Cannot serialize `" + e + "` as attention without sizes, expected one or more sizes"
    );
  for (const i of t)
    if (!Number.isSafeInteger(i) || i < 1)
      throw new Error(
        "Cannot serialize `" + e + "` as attention with `" + i + "` as size, expected positive integer"
      );
  const r = [];
  for (const i of n) {
    if (i.length !== 1)
      throw new Error(
        "Cannot serialize `" + e + "` as attention with `" + i + "` as marker, expected a single ascii character"
      );
    if (!$h(i.charCodeAt(0)))
      throw new Error(
        "Cannot serialize `" + e + "` as attention with `" + i + "` as marker, expected ascii punctuation"
      );
    for (const l of t)
      r.push(i.repeat(l));
  }
  return r;
}
function X0(e, n, t) {
  const r = n.indexStack, i = e.children || [], l = [];
  let o = -1, a = t.before;
  r.push(-1);
  let s = n.createTracker(t);
  for (; ++o < i.length; ) {
    const u = i[o];
    let c;
    if (r[r.length - 1] = o, o + 1 < i.length) {
      let p = n.handle.handlers[i[o + 1].type];
      p && p.peek && (p = p.peek), c = p ? Ql(
        p(i[o + 1], e, n, {
          before: "",
          after: "",
          ...s.current()
        })
      ) : "";
    } else
      c = t.after;
    const f = l[l.length - 1];
    typeof f == "string" && (a === "\r" || a === `
`) && u.type === "html" && K0(u.value) !== 7 && (l[l.length - 1] = f.replace(/(\r?\n|\r)$/, " "), a = " ", s = n.createTracker(t), s.move(So(l, t.before, t.after)));
    const d = n.handle.handlers[u.type];
    if (d && d.attention) {
      const p = Mu(
        /** @type {PhrasingParents} */
        u,
        d.attention,
        n,
        s
      );
      if (!p) continue;
      l.push(p), a = sr(p.sequences[0]);
    } else {
      const p = n.handle(u, e, n, {
        ...s.current(),
        after: c,
        before: a
      });
      if (!p) continue;
      s.move(p), l.push(p), a = sr(p);
    }
  }
  return r.pop(), l;
}
function Mu(e, n, t, r) {
  const { construct: i, markers: l, sizes: o } = n(e, t), a = Y0(e.type, l, o), s = a[0], u = t.enter(i), c = t.createTracker(r.current());
  c.move(s);
  const f = X0(e, t, {
    ...c.current(),
    before: s,
    after: s
  });
  if (u(), f.length !== 0)
    return r.move(s), r.move(So(f, s, s)), r.move(s), { children: f, sequences: a };
}
function Wf(e, n, t, r) {
  let i = Eo(e, n, t, r), l = hg(i, t, r);
  for (; l; ) {
    const o = Q0(e, n, l, t, r);
    if (!o) return;
    n = o.chosen, i = o.tokens, l = o.mistake;
  }
  return i;
}
function gg(e, n, t, r) {
  let i = t, l = -1;
  for (; ++l < e.length; ) {
    const o = e[l];
    if (typeof o == "string") {
      i = "";
      continue;
    }
    const a = l === e.length - 1 ? r : "", s = o.sequences.find(function(u) {
      const c = u.charAt(0);
      return c !== i.charAt(0) && c !== a.charAt(0) || e.length === 1 && dg.has(c) && u.length > t.length;
    }) || o.sequences[0];
    s !== o.sequences[0] && n.set(o, s), gg(o.children, n, s, s), i = s;
  }
}
function Eo(e, n, t, r) {
  const i = [];
  let l, o = sr(t), a = -1;
  for (; ++a < e.length; ) {
    const s = e[a];
    if (typeof s == "string") {
      const T = { value: s, attention: void 0 };
      l && l === Ql(s) && nl([T], !0), l = void 0, i.push(T), T.value && (o = sr(T.value));
      continue;
    }
    const u = n.get(s) || s.sequences[0], c = u.charAt(0), f = e[a + 1], d = o;
    let p = Ql(
      f === void 0 ? r : typeof f == "string" ? f : n.get(f) || f.sequences[0]
    );
    const g = Eo(s.children, n, u, u);
    let v = g.length;
    for (; v && g[v - 1].value === `\\
`; ) v--;
    const b = g.splice(v);
    if (b.length > 0 && (p = "\\"), g.length === 0) {
      i.push(...b), o = `
`;
      continue;
    }
    const h = g[0].value, m = Vf(
      d.charCodeAt(d.length - 1),
      h.charCodeAt(0),
      c
    );
    m.inside && nl(g, !0);
    const y = sr(g[g.length - 1].value), S = Vf(
      p.charCodeAt(0),
      y.charCodeAt(y.length - 1),
      c
    );
    S.inside && nl(g, !1), m.outside && d !== `
` && d !== "\r" && nl(i, !1), S.outside && (l = p), i.push(
      { value: u, attention: s },
      ...g,
      { value: u, attention: s },
      ...b
    ), o = b.length > 0 ? `
` : u.charAt(u.length - 1);
  }
  return i;
}
function So(e, n, t) {
  const r = /* @__PURE__ */ new Map();
  gg(e, r, n, t);
  const i = (
    // Start from guesses (based on the preferred sequences).
    (r.size > 0 ? Wf(e, r, n, t) : void 0) || // If stuck, start from the preferred sequences instead.
    Wf(e, /* @__PURE__ */ new Map(), n, t) || // If stuck again, use the preferred sequences as they are.
    Eo(e, /* @__PURE__ */ new Map(), n, t)
  );
  let l = "";
  for (const o of i) l += o.value;
  return l;
}
Pu.attention = mg;
Pu.peek = Z0;
function Pu(e, n, t, r) {
  const i = t.enter("phrasing"), l = Mu(e, mg, t, t.createTracker(r)), o = l ? So([l], r.before, r.after) : "";
  return i(), o;
}
function mg(e, n) {
  return {
    construct: "emphasis",
    markers: W0(n) === "*" ? ["*", "_"] : ["_", "*"],
    sizes: [1]
  };
}
function Z0(e, n, t) {
  return t.options.emphasis || "*";
}
function J0(e, n) {
  let t = !1;
  return xo(e, function(r) {
    if ("value" in r && /\r?\n|\r/.test(r.value) || r.type === "break")
      return t = !0, ni;
  }), !!((!e.depth || e.depth < 3) && mo(e) && (n.options.setext || t));
}
function eE(e, n, t, r) {
  const i = Math.max(Math.min(6, e.depth || 1), 1), l = t.createTracker(r);
  if (J0(e, t)) {
    const f = t.enter("headingSetext"), d = t.enter("phrasing"), p = t.containerPhrasing(e, {
      ...l.current(),
      before: `
`,
      after: `
`
    });
    return d(), f(), p + `
` + (i === 1 ? "=" : "-").repeat(
      // The whole size…
      p.length - // Minus the position of the character after the last EOL (or
      // 0 if there is none)…
      (Math.max(p.lastIndexOf("\r"), p.lastIndexOf(`
`)) + 1)
    );
  }
  const o = "#".repeat(i), a = t.enter("headingAtx"), s = t.enter("phrasing");
  l.move(o + " ");
  let u = t.containerPhrasing(e, {
    before: "# ",
    after: `
`,
    ...l.current()
  });
  const c = u.charCodeAt(0);
  return (c === 9 || c === 32) && (u = pg(c) + u.slice(1)), u = u ? o + " " + u : o, t.options.closeAtx && (u += " " + o), s(), a(), u;
}
yg.peek = nE;
function yg(e) {
  return e.value || "";
}
function nE() {
  return "<";
}
kg.peek = tE;
function kg(e, n, t, r) {
  const i = Lu(t), l = i === '"' ? "Quote" : "Apostrophe", o = t.enter("image");
  let a = t.enter("label");
  const s = t.createTracker(r);
  let u = s.move("![");
  return u += s.move(
    t.safe(e.alt, { before: u, after: "]", ...s.current() })
  ), u += s.move("]("), a(), // If there’s no url but there is a title…
  !e.url && e.title || // If there are control characters, whitespace, or a leading `<`.
  /^<|[\0- \u007F]/.test(e.url) ? (a = t.enter("destinationLiteral"), u += s.move("<"), u += s.move(
    t.safe(e.url, { before: u, after: ">", ...s.current() })
  ), u += s.move(">")) : (a = t.enter("destinationRaw"), u += s.move(
    t.safe(e.url, {
      before: u,
      after: e.title ? " " : ")",
      ...s.current()
    })
  )), a(), e.title && (a = t.enter(`title${l}`), u += s.move(" " + i), u += s.move(
    t.safe(e.title, {
      before: u,
      after: i,
      ...s.current()
    })
  ), u += s.move(i), a()), u += s.move(")"), o(), u;
}
function tE() {
  return "!";
}
vg.peek = rE;
function vg(e, n, t, r) {
  const i = e.referenceType, l = t.enter("imageReference");
  let o = t.enter("label");
  const a = t.createTracker(r);
  let s = a.move("![");
  const u = t.safe(e.alt, {
    before: s,
    after: "]",
    ...a.current()
  });
  s += a.move(u + "]["), o();
  const c = t.stack;
  t.stack = c.filter(function(d) {
    return d !== "phrasing";
  }), o = t.enter("reference");
  const f = t.safe(t.associationId(e), {
    before: s,
    after: "]",
    ...a.current()
  });
  return o(), t.stack = c, l(), i === "full" || !u || u !== f ? s += a.move(f + "]") : i === "shortcut" ? s = s.slice(0, -1) : s += a.move("]"), s;
}
function rE() {
  return "!";
}
wg.peek = iE;
function wg(e, n, t) {
  let r = e.value || "", i = "`", l = -1;
  for (; new RegExp("(^|[^`])" + i + "([^`]|$)").test(r); )
    i += "`";
  for (/[^\n\r ]/.test(r) && (/^[\n\r ]/.test(r) && /[\n\r ]$/.test(r) || /^`|`$/.test(r)) && (r = " " + r + " "); ++l < t.unsafe.length; ) {
    const o = t.unsafe[l], a = t.compilePattern(o);
    if (!o.atBreak) continue;
    let s;
    for (; s = a.exec(r); ) {
      let u = s.index;
      r.charCodeAt(u) === 10 && r.charCodeAt(u - 1) === 13 && u--, r = r.slice(0, u) + " " + r.slice(s.index + 1);
    }
  }
  return i + r + i;
}
function iE() {
  return "`";
}
function xg(e, n) {
  const t = mo(e);
  return !!(!n.options.resourceLink && // If there’s a url…
  e.url && // And there’s no title…
  !e.title && // And the content of `node` is a single text node…
  e.children && e.children.length === 1 && e.children[0].type === "text" && // And if the url is the same as the content…
  (t === e.url || "mailto:" + t === e.url) && // And that starts w/ a protocol…
  /^[a-z][+\-.a-z]+:/i.test(e.url) && // And that doesn’t contain ASCII control codes (character escapes and
  // references don’t work), space, or angle brackets…
  !/[\0- <>\u007F]/.test(e.url));
}
Eg.peek = lE;
function Eg(e, n, t, r) {
  const i = Lu(t), l = i === '"' ? "Quote" : "Apostrophe", o = t.createTracker(r);
  if (xg(e, t)) {
    const g = t.stack;
    t.stack = g.filter(function(h) {
      return h !== "phrasing";
    });
    const v = t.enter("autolink");
    let b = o.move("<");
    return b += o.move(
      t.containerPhrasing(e, {
        before: b,
        after: ">",
        ...o.current()
      })
    ), b += o.move(">"), v(), t.stack = g, b;
  }
  const a = t.enter("link");
  let s = t.enter("label"), u = o.move("[");
  const c = t.containerPhrasing(e, {
    before: u,
    after: "](",
    ...o.current()
  });
  u += o.move(c), s(), u += o.move("](");
  const f = /^<|[\0- \u007F]/.test(e.url), d = r.before.charAt(r.before.length - 1);
  let p = e.title || void 0;
  if (!p && !f && (d === `
` || d === "\r")) {
    let g = 0;
    for (; g < c.length && c.charCodeAt(g) !== 93; )
      g += c.charCodeAt(g) === 92 ? 2 : 1;
    c.charCodeAt(g + 1) === 58 && (p = "");
  }
  return /* If there’s no url but there is a title… */ !e.url && typeof p == "string" || // If there are control characters or whitespace.
  f ? (s = t.enter("destinationLiteral"), u += o.move("<"), u += o.move(
    t.safe(e.url, { before: u, after: ">", ...o.current() })
  ), u += o.move(">")) : (s = t.enter("destinationRaw"), u += o.move(
    t.safe(e.url, {
      before: u,
      after: typeof p == "string" ? " " : ")",
      ...o.current()
    })
  )), s(), typeof p == "string" && (s = t.enter(`title${l}`), u += o.move(" " + i), u += o.move(
    t.safe(p, {
      before: u,
      after: i,
      ...o.current()
    })
  ), u += o.move(i), s()), u += o.move(")"), a(), u;
}
function lE(e, n, t) {
  return xg(e, t) ? "<" : "[";
}
Sg.peek = oE;
function Sg(e, n, t, r) {
  const i = e.referenceType, l = t.enter("linkReference");
  let o = t.enter("label");
  const a = t.createTracker(r);
  let s = a.move("[");
  const u = t.containerPhrasing(e, {
    before: s,
    after: "]",
    ...a.current()
  });
  s += a.move(u + "]["), o();
  const c = t.stack;
  t.stack = c.filter(function(d) {
    return d !== "phrasing";
  }), o = t.enter("reference");
  const f = t.safe(t.associationId(e), {
    before: s,
    after: "]",
    ...a.current()
  });
  return o(), t.stack = c, l(), i === "full" || !u || u !== f ? s += a.move(f + "]") : i === "shortcut" ? s = s.slice(0, -1) : s += a.move("]"), s;
}
function oE() {
  return "[";
}
function Du(e) {
  const n = e.options.bullet || "*";
  if (n !== "*" && n !== "+" && n !== "-")
    throw new Error(
      "Cannot serialize items with `" + n + "` for `options.bullet`, expected `*`, `+`, or `-`"
    );
  return n;
}
function aE(e) {
  const n = Du(e), t = e.options.bulletOther;
  if (!t)
    return n === "*" ? "-" : "*";
  if (t !== "*" && t !== "+" && t !== "-")
    throw new Error(
      "Cannot serialize items with `" + t + "` for `options.bulletOther`, expected `*`, `+`, or `-`"
    );
  if (t === n)
    throw new Error(
      "Expected `bullet` (`" + n + "`) and `bulletOther` (`" + t + "`) to be different"
    );
  return t;
}
function sE(e) {
  const n = e.options.bulletOrdered || ".";
  if (n !== "." && n !== ")")
    throw new Error(
      "Cannot serialize items with `" + n + "` for `options.bulletOrdered`, expected `.` or `)`"
    );
  return n;
}
function _g(e) {
  const n = e.options.rule || "*";
  if (n !== "*" && n !== "-" && n !== "_")
    throw new Error(
      "Cannot serialize rules with `" + n + "` for `options.rule`, expected `*`, `-`, or `_`"
    );
  return n;
}
function uE(e, n, t, r) {
  const i = t.enter("list"), l = t.bulletCurrent;
  let o = e.ordered ? sE(t) : Du(t);
  const a = e.ordered ? o === "." ? ")" : "." : aE(t);
  let s = n && t.bulletLastUsed ? o === t.bulletLastUsed : !1;
  if (!e.ordered) {
    const c = e.children ? e.children[0] : void 0;
    if (
      // Bullet could be used as a thematic break marker:
      (o === "*" || o === "-") && // Empty first list item:
      c && (!c.children || !c.children[0]) && // Directly in two other list items:
      t.stack[t.stack.length - 1] === "list" && t.stack[t.stack.length - 2] === "listItem" && t.stack[t.stack.length - 3] === "list" && t.stack[t.stack.length - 4] === "listItem" && // That are each the first child.
      t.indexStack[t.indexStack.length - 1] === 0 && t.indexStack[t.indexStack.length - 2] === 0 && t.indexStack[t.indexStack.length - 3] === 0 && (s = !0), _g(t) === o && c
    ) {
      let f = -1;
      for (; ++f < e.children.length; ) {
        const d = e.children[f];
        if (d && d.type === "listItem" && d.children && d.children[0] && d.children[0].type === "thematicBreak") {
          s = !0;
          break;
        }
      }
    }
  }
  s && (o = a), t.bulletCurrent = o;
  const u = t.containerFlow(e, r);
  return t.bulletLastUsed = o, t.bulletCurrent = l, i(), u;
}
function cE(e) {
  const n = e.options.listItemIndent || "one";
  if (n !== "tab" && n !== "one" && n !== "mixed")
    throw new Error(
      "Cannot serialize items with `" + n + "` for `options.listItemIndent`, expected `tab`, `one`, or `mixed`"
    );
  return n;
}
function fE(e, n, t, r) {
  const i = cE(t);
  let l = t.bulletCurrent || Du(t);
  n && n.type === "list" && n.ordered && (l = (typeof n.start == "number" && n.start > -1 ? n.start : 1) + (t.options.incrementListMarker === !1 ? 0 : n.children.indexOf(e)) + l);
  let o = l.length + 1;
  (i === "tab" || i === "mixed" && (n && n.type === "list" && n.spread || e.spread)) && (o = Math.ceil(o / 4) * 4);
  const a = t.createTracker(r);
  a.move(l + " ".repeat(o - l.length)), a.shift(o);
  const s = t.enter("listItem"), u = t.indentLines(
    t.containerFlow(e, a.current()),
    c
  );
  return s(), u;
  function c(f, d, p) {
    return d ? (p ? "" : " ".repeat(o)) + f : (p ? l : l + " ".repeat(o - l.length)) + f;
  }
}
function pE(e, n, t, r) {
  const i = t.enter("paragraph"), l = t.enter("phrasing"), o = t.containerPhrasing(e, r);
  return l(), i(), o;
}
function dE(e, n, t, r) {
  if (!e.children.some(function(a) {
    return P0(a);
  })) return t.containerFlow(e, r);
  const l = t.enter("phrasing"), o = t.containerPhrasing(e, r);
  return l(), o;
}
function hE(e) {
  const n = e.options.strong || "*";
  if (n !== "*" && n !== "_")
    throw new Error(
      "Cannot serialize strong with `" + n + "` for `options.strong`, expected `*`, or `_`"
    );
  return n;
}
zu.attention = bg;
zu.peek = gE;
function zu(e, n, t, r) {
  const i = t.enter("phrasing"), l = Mu(e, bg, t, t.createTracker(r)), o = l ? So([l], r.before, r.after) : "";
  return i(), o;
}
function bg(e, n) {
  return {
    construct: "strong",
    markers: hE(n) === "*" ? ["*", "_"] : ["_", "*"],
    sizes: [2]
  };
}
function gE(e, n, t) {
  return t.options.strong || "*";
}
function mE(e, n, t, r) {
  const i = n ? n.children : [], l = t.indexStack[t.indexStack.length - 1];
  return t.safe(e.value, {
    ...r,
    afterNode: i[l + 1],
    beforeNode: i[l - 1]
  });
}
function yE(e) {
  const n = e.options.ruleRepetition || 3;
  if (n < 3)
    throw new Error(
      "Cannot serialize rules with repetition `" + n + "` for `options.ruleRepetition`, expected `3` or more"
    );
  return n;
}
function kE(e, n, t) {
  const r = (_g(t) + (t.options.ruleSpaces ? " " : "")).repeat(yE(t));
  return t.options.ruleSpaces ? r.slice(0, -1) : r;
}
const ws = {
  blockquote: D0,
  break: Hf,
  code: j0,
  definition: V0,
  emphasis: Pu,
  hardBreak: Hf,
  heading: eE,
  html: yg,
  image: kg,
  imageReference: vg,
  inlineCode: wg,
  link: Eg,
  linkReference: Sg,
  list: uE,
  listItem: fE,
  paragraph: pE,
  root: dE,
  strong: zu,
  text: mE,
  thematicBreak: kE
};
function vE() {
  return {
    enter: {
      table: wE,
      tableData: Kf,
      tableHeader: Kf,
      tableRow: EE
    },
    exit: {
      codeText: SE,
      table: xE,
      tableData: pa,
      tableHeader: pa,
      tableRow: pa
    }
  };
}
function wE(e) {
  const n = e._align;
  this.enter(
    {
      type: "table",
      align: n.map(function(t) {
        return t === "none" ? null : t;
      }),
      children: [],
      position: void 0
    },
    e
  ), this.data.inTable = !0;
}
function xE(e) {
  this.exit(e), this.data.inTable = void 0;
}
function EE(e) {
  this.enter({ type: "tableRow", children: [], position: void 0 }, e);
}
function pa(e) {
  this.exit(e);
}
function Kf(e) {
  this.enter({ type: "tableCell", children: [], position: void 0 }, e);
}
function SE(e) {
  let n = this.resume();
  this.data.inTable && (n = n.replace(/\\([\\|])/g, _E));
  const t = this.stack[this.stack.length - 1];
  t.type, t.value = n, this.exit(e);
}
function _E(e, n) {
  return n === "|" ? n : e;
}
function bE(e) {
  const n = e || {}, {
    tableCellPadding: t,
    tablePipeAlign: r,
    stringLength: i
  } = n, l = t ? " " : "|";
  return {
    handlers: {
      inlineCode: d,
      table: o,
      tableCell: s,
      tableRow: a
    },
    join: [CE],
    unsafe: [
      { character: "\r", inConstruct: "tableCell" },
      { character: `
`, inConstruct: "tableCell" },
      // A pipe, when followed by a tab or space (padding), or a dash or colon
      // (unpadded delimiter row), could result in a table.
      { atBreak: !0, character: "|", after: "[	 :-]" },
      // A pipe in a cell must be encoded.
      { character: "|", inConstruct: "tableCell" },
      // A colon must be followed by a dash, in which case it could start a
      // delimiter row.
      { atBreak: !0, character: ":", after: "-" },
      // A delimiter row can also start with a dash, when followed by more
      // dashes, a colon, or a pipe.
      // This is a stricter version than the built in check for lists, thematic
      // breaks, and setex heading underlines though:
      // <https://github.com/syntax-tree/mdast-util-to-markdown/blob/51a2038/lib/unsafe.js#L57>
      { atBreak: !0, character: "-", after: "[:|-]" }
    ]
  };
  function o(p, g, v, b) {
    const h = c(p, v, b), m = h[0];
    if (m) {
      let y = p.align ? p.align.length : 0, S = -1;
      if (!y)
        for (; ++S < h.length; )
          h[S].length > y && (y = h[S].length);
      for (; m.length < y; ) m.push("");
    }
    return u(h, p.align);
  }
  function a(p, g, v, b) {
    const h = f(p, v, b), m = u([h]);
    return m.slice(0, m.indexOf(`
`));
  }
  function s(p, g, v, b) {
    const h = v.enter("tableCell"), m = v.enter("phrasing"), y = v.containerPhrasing(p, {
      ...b,
      before: l,
      after: l
    });
    return m(), h(), y;
  }
  function u(p, g) {
    return L0(p, {
      align: g,
      alignDelimiters: r,
      fillRows: !1,
      padding: t,
      stringLength: i
    });
  }
  function c(p, g, v) {
    const { children: b } = p;
    let h = -1;
    const m = [], y = g.enter("table");
    for (; ++h < b.length; )
      m[h] = f(b[h], g, v);
    return y(), m;
  }
  function f(p, g, v) {
    const { children: b } = p;
    let h = -1;
    const m = [], y = g.enter("tableRow");
    for (; ++h < b.length; )
      m[h] = s(b[h], p, g, v);
    return y(), m;
  }
  function d(p, g, v) {
    const b = ws.inlineCode(p, g, v);
    if (!v.stack.includes("tableCell")) return b;
    const h = [];
    let m = 0, y = b.indexOf("|");
    for (; y !== -1; ) {
      let S = y;
      for (; S > m && b.charCodeAt(S - 1) === 92; )
        S--;
      h.push(b.slice(m, y)), (y - S) % 2 === 0 && h.push("\\"), m = y, y = b.indexOf("|", y + 1);
    }
    return h.push(b.slice(m)), h.join("");
  }
}
function CE(e, n, t, r) {
  if (e.type === "table" && t.type === "listItem" && t.spread === !1 && (n.type === "definition" || n.type === "heading" && TE(n, r) || n.type === "paragraph" || n.type === "table"))
    return 1;
}
function TE(e, n) {
  let t = !1;
  return xo(e, function(r) {
    if (r.type === "break" || "value" in r && /\r?\n|\r/.test(r.value))
      return t = !0, ni;
  }), !!((!e.depth || e.depth < 3) && mo(e) && (n.options.setext || t));
}
function NE() {
  return {
    exit: {
      taskListCheckValueChecked: Gf,
      taskListCheckValueUnchecked: Gf,
      paragraph: IE
    }
  };
}
function AE() {
  return {
    handlers: { paragraph: RE },
    join: [OE]
  };
}
function Gf(e) {
  const n = this.stack[this.stack.length - 2];
  n.type, n.checked = e.type === "taskListCheckValueChecked";
}
function IE(e) {
  const n = this.stack[this.stack.length - 2];
  if (n && n.type === "listItem" && typeof n.checked == "boolean") {
    const t = this.stack[this.stack.length - 1];
    t.type;
    const r = t.children[0];
    if (r && r.type === "text") {
      const i = n.children;
      let l = -1, o;
      for (; ++l < i.length; ) {
        const a = i[l];
        if (a.type === "paragraph") {
          o = a;
          break;
        }
      }
      o === t && (r.value = r.value.slice(1), r.value.length === 0 ? t.children.shift() : t.position && r.position && typeof r.position.start.offset == "number" && (r.position.start.column++, r.position.start.offset++, t.position.start = { ...r.position.start }));
    }
  }
  this.exit(e);
}
function RE(e, n, t, r) {
  if (!n || n.type !== "listItem" || Cg(n) !== e)
    return ws.paragraph(e, n, t, r);
  const i = "[" + (n.checked ? "x" : " ") + "] ", l = t.createTracker(r);
  l.move(i);
  const o = ws.paragraph(
    e.children.length > 0 ? e : { type: "paragraph", children: [{ type: "text", value: " " }] },
    n,
    t,
    { ...r, ...l.current() }
  );
  return i + o;
}
function OE(e, n, t) {
  if (!(e.type === "definition" && t.type === "listItem"))
    return;
  const r = Cg(t);
  if (r && t.children.indexOf(e) < t.children.indexOf(r))
    return 0;
}
function Cg(e) {
  if (typeof e.checked == "boolean")
    for (const n of e.children) {
      if (n.type === "paragraph")
        return n;
      if (n.type !== "definition")
        return;
    }
}
function LE() {
  return [
    Zx(),
    E0(),
    C0(),
    vE(),
    NE()
  ];
}
function ME(e) {
  return {
    extensions: [
      Jx(),
      S0(e),
      T0(),
      bE(e),
      AE()
    ]
  };
}
const PE = {
  tokenize: $E,
  partial: !0
}, Tg = {
  tokenize: jE,
  partial: !0
}, Ng = {
  tokenize: HE,
  partial: !0
}, Ag = {
  tokenize: VE,
  partial: !0
}, DE = {
  tokenize: WE,
  partial: !0
}, Ig = {
  name: "wwwAutolink",
  tokenize: BE,
  previous: Og
}, Rg = {
  name: "protocolAutolink",
  tokenize: UE,
  previous: Lg
}, jn = {
  name: "emailAutolink",
  tokenize: FE,
  previous: Mg
}, An = {};
function zE() {
  return {
    text: An
  };
}
let gt = 48;
for (; gt < 123; )
  An[gt] = jn, gt++, gt === 58 ? gt = 65 : gt === 91 && (gt = 97);
An[43] = jn;
An[45] = jn;
An[46] = jn;
An[95] = jn;
An[72] = [jn, Rg];
An[104] = [jn, Rg];
An[87] = [jn, Ig];
An[119] = [jn, Ig];
function FE(e, n, t) {
  const r = this;
  let i, l;
  return o;
  function o(f) {
    return !xs(f) || !Mg.call(r, r.previous) || Fu(r.events) ? t(f) : (e.enter("literalAutolink"), e.enter("literalAutolinkEmail"), a(f));
  }
  function a(f) {
    return xs(f) ? (e.consume(f), a) : f === 64 ? (e.consume(f), s) : t(f);
  }
  function s(f) {
    return f === 46 ? e.check(DE, c, u)(f) : f === 45 || f === 95 || Ae(f) ? (l = !0, e.consume(f), s) : c(f);
  }
  function u(f) {
    return e.consume(f), i = !0, s;
  }
  function c(f) {
    return l && i && Ne(r.previous) ? (e.exit("literalAutolinkEmail"), e.exit("literalAutolink"), n(f)) : t(f);
  }
}
function BE(e, n, t) {
  const r = this;
  return i;
  function i(o) {
    return o !== 87 && o !== 119 || !Og.call(r, r.previous) || Fu(r.events) ? t(o) : (e.enter("literalAutolink"), e.enter("literalAutolinkWww"), e.check(PE, e.attempt(Tg, e.attempt(Ng, l), t), t)(o));
  }
  function l(o) {
    return e.exit("literalAutolinkWww"), e.exit("literalAutolink"), n(o);
  }
}
function UE(e, n, t) {
  const r = this;
  let i = "", l = !1;
  return o;
  function o(f) {
    return (f === 72 || f === 104) && Lg.call(r, r.previous) && !Fu(r.events) ? (e.enter("literalAutolink"), e.enter("literalAutolinkHttp"), i += String.fromCodePoint(f), e.consume(f), a) : t(f);
  }
  function a(f) {
    if (Ne(f) && i.length < 5)
      return i += String.fromCodePoint(f), e.consume(f), a;
    if (f === 58) {
      const d = i.toLowerCase();
      if (d === "http" || d === "https")
        return e.consume(f), s;
    }
    return t(f);
  }
  function s(f) {
    return f === 47 ? (e.consume(f), l ? u : (l = !0, s)) : t(f);
  }
  function u(f) {
    return f === null || Vl(f) || se(f) || Rt(f) || Ni(f) ? t(f) : e.attempt(Tg, e.attempt(Ng, c), t)(f);
  }
  function c(f) {
    return e.exit("literalAutolinkHttp"), e.exit("literalAutolink"), n(f);
  }
}
function $E(e, n, t) {
  let r = 0;
  return i;
  function i(o) {
    return (o === 87 || o === 119) && r < 3 ? (r++, e.consume(o), i) : o === 46 && r === 3 ? (e.consume(o), l) : t(o);
  }
  function l(o) {
    return o === null ? t(o) : n(o);
  }
}
function jE(e, n, t) {
  let r, i, l;
  return o;
  function o(u) {
    return u === 46 || u === 95 ? e.check(Ag, s, a)(u) : u === null || se(u) || Rt(u) || u !== 45 && Ni(u) ? s(u) : (l = !0, e.consume(u), o);
  }
  function a(u) {
    return u === 95 ? r = !0 : (i = r, r = void 0), e.consume(u), o;
  }
  function s(u) {
    return i || r || !l ? t(u) : n(u);
  }
}
function HE(e, n) {
  let t = 0, r = 0;
  return i;
  function i(o) {
    return o === 40 ? (t++, e.consume(o), i) : o === 41 && r < t ? l(o) : o === 33 || o === 34 || o === 38 || o === 39 || o === 41 || o === 42 || o === 44 || o === 46 || o === 58 || o === 59 || o === 60 || o === 63 || o === 93 || o === 95 || o === 126 ? e.check(Ag, n, l)(o) : o === null || se(o) || Rt(o) ? n(o) : (e.consume(o), i);
  }
  function l(o) {
    return o === 41 && r++, e.consume(o), i;
  }
}
function VE(e, n, t) {
  return r;
  function r(a) {
    return a === 33 || a === 34 || a === 39 || a === 41 || a === 42 || a === 44 || a === 46 || a === 58 || a === 59 || a === 63 || a === 95 || a === 126 ? (e.consume(a), r) : a === 38 ? (e.consume(a), l) : a === 93 ? (e.consume(a), i) : (
      // `<` is an end.
      a === 60 || // So is whitespace.
      a === null || se(a) || Rt(a) ? n(a) : t(a)
    );
  }
  function i(a) {
    return a === null || a === 40 || a === 91 || se(a) || Rt(a) ? n(a) : r(a);
  }
  function l(a) {
    return Ne(a) ? o(a) : t(a);
  }
  function o(a) {
    return a === 59 ? (e.consume(a), r) : Ne(a) ? (e.consume(a), o) : t(a);
  }
}
function WE(e, n, t) {
  return r;
  function r(l) {
    return e.consume(l), i;
  }
  function i(l) {
    return Ae(l) ? t(l) : n(l);
  }
}
function Og(e) {
  return e === null || e === 40 || e === 42 || e === 95 || e === 91 || e === 93 || e === 126 || se(e);
}
function Lg(e) {
  return !Ne(e);
}
function Mg(e) {
  return !(e === 47 || xs(e));
}
function xs(e) {
  return e === 43 || e === 45 || e === 46 || e === 95 || Ae(e);
}
function Fu(e) {
  let n = e.length, t = !1;
  for (; n--; ) {
    const r = e[n][1];
    if ((r.type === "labelLink" || r.type === "labelImage") && !r._balanced) {
      t = !0;
      break;
    }
    if (r._gfmAutolinkLiteralWalkedInto) {
      t = !1;
      break;
    }
  }
  return e.length > 0 && !t && (e[e.length - 1][1]._gfmAutolinkLiteralWalkedInto = !0), t;
}
const KE = {
  tokenize: eS,
  partial: !0
};
function GE() {
  return {
    document: {
      91: {
        name: "gfmFootnoteDefinition",
        tokenize: XE,
        continuation: {
          tokenize: ZE
        },
        exit: JE
      }
    },
    text: {
      91: {
        name: "gfmFootnoteCall",
        tokenize: YE
      },
      93: {
        name: "gfmPotentialFootnoteCall",
        add: "after",
        tokenize: QE,
        resolveTo: qE
      }
    }
  };
}
function QE(e, n, t) {
  const r = this;
  let i = r.events.length;
  const l = r.parser.gfmFootnotes || (r.parser.gfmFootnotes = []);
  let o;
  for (; i--; ) {
    const s = r.events[i][1];
    if (s.type === "labelImage") {
      o = s;
      break;
    }
    if (s.type === "gfmFootnoteCall" || s.type === "labelLink" || s.type === "label" || s.type === "image" || s.type === "link")
      break;
  }
  return a;
  function a(s) {
    if (!o || !o._balanced)
      return t(s);
    const u = wn(r.sliceSerialize({
      start: o.end,
      end: r.now()
    }));
    return u.codePointAt(0) !== 94 || !l.includes(u.slice(1)) ? t(s) : (e.enter("gfmFootnoteCallLabelMarker"), e.consume(s), e.exit("gfmFootnoteCallLabelMarker"), n(s));
  }
}
function qE(e, n) {
  let t = e.length;
  for (; t--; )
    if (e[t][1].type === "labelImage" && e[t][0] === "enter") {
      e[t][1];
      break;
    }
  e[t + 1][1].type = "data", e[t + 3][1].type = "gfmFootnoteCallLabelMarker";
  const r = {
    type: "gfmFootnoteCall",
    start: Object.assign({}, e[t + 3][1].start),
    end: Object.assign({}, e[e.length - 1][1].end)
  }, i = {
    type: "gfmFootnoteCallMarker",
    start: Object.assign({}, e[t + 3][1].end),
    end: Object.assign({}, e[t + 3][1].end)
  };
  i.end.column++, i.end.offset++, i.end._bufferIndex++;
  const l = {
    type: "gfmFootnoteCallString",
    start: Object.assign({}, i.end),
    end: Object.assign({}, e[e.length - 1][1].start)
  }, o = {
    type: "chunkString",
    contentType: "string",
    start: Object.assign({}, l.start),
    end: Object.assign({}, l.end)
  }, a = [
    // Take the `labelImageMarker` (now `data`, the `!`)
    e[t + 1],
    e[t + 2],
    ["enter", r, n],
    // The `[`
    e[t + 3],
    e[t + 4],
    // The `^`.
    ["enter", i, n],
    ["exit", i, n],
    // Everything in between.
    ["enter", l, n],
    ["enter", o, n],
    ["exit", o, n],
    ["exit", l, n],
    // The ending (`]`, properly parsed and labelled).
    e[e.length - 2],
    e[e.length - 1],
    ["exit", r, n]
  ];
  return e.splice(t, e.length - t + 1, ...a), e;
}
function YE(e, n, t) {
  const r = this, i = r.parser.gfmFootnotes || (r.parser.gfmFootnotes = []);
  let l = 0, o;
  return a;
  function a(f) {
    return e.enter("gfmFootnoteCall"), e.enter("gfmFootnoteCallLabelMarker"), e.consume(f), e.exit("gfmFootnoteCallLabelMarker"), s;
  }
  function s(f) {
    return f !== 94 ? t(f) : (e.enter("gfmFootnoteCallMarker"), e.consume(f), e.exit("gfmFootnoteCallMarker"), e.enter("gfmFootnoteCallString"), e.enter("chunkString").contentType = "string", u);
  }
  function u(f) {
    if (
      // Too long.
      l > 999 || // Closing brace with nothing.
      f === 93 && !o || // Space or tab is not supported by GFM for some reason.
      // `\n` and `[` not being supported makes sense.
      f === null || f === 91 || se(f)
    )
      return t(f);
    if (f === 93) {
      e.exit("chunkString");
      const d = e.exit("gfmFootnoteCallString");
      return i.includes(wn(r.sliceSerialize(d))) ? (e.enter("gfmFootnoteCallLabelMarker"), e.consume(f), e.exit("gfmFootnoteCallLabelMarker"), e.exit("gfmFootnoteCall"), n) : t(f);
    }
    return se(f) || (o = !0), l++, e.consume(f), f === 92 ? c : u;
  }
  function c(f) {
    return f === 91 || f === 92 || f === 93 ? (e.consume(f), l++, u) : u(f);
  }
}
function XE(e, n, t) {
  const r = this, i = r.parser.gfmFootnotes || (r.parser.gfmFootnotes = []);
  let l, o = 0, a;
  return s;
  function s(g) {
    return e.enter("gfmFootnoteDefinition")._container = !0, e.enter("gfmFootnoteDefinitionLabel"), e.enter("gfmFootnoteDefinitionLabelMarker"), e.consume(g), e.exit("gfmFootnoteDefinitionLabelMarker"), u;
  }
  function u(g) {
    return g === 94 ? (e.enter("gfmFootnoteDefinitionMarker"), e.consume(g), e.exit("gfmFootnoteDefinitionMarker"), e.enter("gfmFootnoteDefinitionLabelString"), e.enter("chunkString").contentType = "string", c) : t(g);
  }
  function c(g) {
    if (
      // Too long.
      o > 999 || // Closing brace with nothing.
      g === 93 && !a || // Space or tab is not supported by GFM for some reason.
      // `\n` and `[` not being supported makes sense.
      g === null || g === 91 || se(g)
    )
      return t(g);
    if (g === 93) {
      e.exit("chunkString");
      const v = e.exit("gfmFootnoteDefinitionLabelString");
      return l = wn(r.sliceSerialize(v)), e.enter("gfmFootnoteDefinitionLabelMarker"), e.consume(g), e.exit("gfmFootnoteDefinitionLabelMarker"), e.exit("gfmFootnoteDefinitionLabel"), d;
    }
    return se(g) || (a = !0), o++, e.consume(g), g === 92 ? f : c;
  }
  function f(g) {
    return g === 91 || g === 92 || g === 93 ? (e.consume(g), o++, c) : c(g);
  }
  function d(g) {
    return g === 58 ? (e.enter("definitionMarker"), e.consume(g), e.exit("definitionMarker"), i.includes(l) || i.push(l), te(e, p, "gfmFootnoteDefinitionWhitespace")) : t(g);
  }
  function p(g) {
    return n(g);
  }
}
function ZE(e, n, t) {
  return e.check(Ai, n, e.attempt(KE, n, t));
}
function JE(e) {
  e.exit("gfmFootnoteDefinition");
}
function eS(e, n, t) {
  const r = this;
  return te(e, i, "gfmFootnoteDefinitionIndent", 5);
  function i(l) {
    const o = r.events[r.events.length - 1];
    return o && o[1].type === "gfmFootnoteDefinitionIndent" && o[2].sliceSerialize(o[1], !0).length === 4 ? n(l) : t(l);
  }
}
function nS(e) {
  let t = (e || {}).singleTilde;
  const r = {
    name: "strikethrough",
    tokenize: l,
    resolveAll: i
  };
  return t == null && (t = !0), {
    text: {
      126: r
    },
    insideSpan: {
      null: [r]
    },
    attentionMarkers: {
      null: [126]
    }
  };
  function i(o, a) {
    let s = -1;
    for (; ++s < o.length; )
      if (o[s][0] === "enter" && o[s][1].type === "strikethroughSequenceTemporary" && o[s][1]._close) {
        let u = s;
        for (; u--; )
          if (o[u][0] === "exit" && o[u][1].type === "strikethroughSequenceTemporary" && o[u][1]._open && // If the sizes are the same:
          o[s][1].end.offset - o[s][1].start.offset === o[u][1].end.offset - o[u][1].start.offset) {
            o[s][1].type = "strikethroughSequence", o[u][1].type = "strikethroughSequence";
            const c = {
              type: "strikethrough",
              start: Object.assign({}, o[u][1].start),
              end: Object.assign({}, o[s][1].end)
            }, f = {
              type: "strikethroughText",
              start: Object.assign({}, o[u][1].end),
              end: Object.assign({}, o[s][1].start)
            }, d = [["enter", c, a], ["enter", o[u][1], a], ["exit", o[u][1], a], ["enter", f, a]], p = a.parser.constructs.insideSpan.null;
            p && vn(d, d.length, 0, yo(p, o.slice(u + 1, s), a)), vn(d, d.length, 0, [["exit", f, a], ["enter", o[s][1], a], ["exit", o[s][1], a], ["exit", c, a]]), vn(o, u - 1, s - u + 3, d), s = u + d.length - 2;
            break;
          }
      }
    for (s = -1; ++s < o.length; )
      o[s][1].type === "strikethroughSequenceTemporary" && (o[s][1].type = "data");
    return o;
  }
  function l(o, a, s) {
    const u = this.previous, c = this.events;
    let f = 0;
    return d;
    function d(g) {
      return u === 126 && c[c.length - 1][1].type !== "characterEscape" ? s(g) : (o.enter("strikethroughSequenceTemporary"), p(g));
    }
    function p(g) {
      const v = ct(u);
      if (g === 126)
        return f > 1 ? s(g) : (o.consume(g), f++, p);
      if (f < 2 && !t) return s(g);
      const b = o.exit("strikethroughSequenceTemporary"), h = ct(g);
      return b._open = !h || h === 2 && !!v, b._close = !v || v === 2 && !!h, a(g);
    }
  }
}
class tS {
  /**
   * Create a new edit map.
   */
  constructor() {
    this.map = [], this.index = /* @__PURE__ */ new Map();
  }
  /**
   * Create an edit: a remove and/or add at a certain place.
   *
   * @param {number} index
   *   Index at which to apply the edit.
   * @param {number} remove
   *   Count of items to remove at the index.
   * @param {Array<Event>} add
   *   Items to add at the index.
   * @returns {undefined}
   *   Nothing.
   */
  add(n, t, r) {
    rS(this, n, t, r);
  }
  // To do: add this when moving to `micromark`.
  // /**
  //  * Create an edit: but insert `add` before existing additions.
  //  *
  //  * @param {number} index
  //  * @param {number} remove
  //  * @param {Array<Event>} add
  //  * @returns {undefined}
  //  */
  // addBefore(index, remove, add) {
  //   addImplementation(this, index, remove, add, true)
  // }
  /**
   * Done, change the events.
   *
   * @param {Array<Event>} events
   *   List of events to apply the edits to.
   * @returns {undefined}
   *   Nothing.
   */
  consume(n) {
    if (this.map.sort(function(l, o) {
      return l[0] - o[0];
    }), this.map.length === 0)
      return;
    let t = this.map.length;
    const r = [];
    for (; t > 0; )
      t -= 1, r.push(n.slice(this.map[t][0] + this.map[t][1]), this.map[t][2]), n.length = this.map[t][0];
    r.push(n.slice()), n.length = 0;
    let i = r.pop();
    for (; i; ) {
      for (const l of i)
        n.push(l);
      i = r.pop();
    }
    this.map.length = 0, this.index.clear();
  }
}
function rS(e, n, t, r) {
  if (t === 0 && r.length === 0)
    return;
  const i = e.index.get(n);
  if (i) {
    i[1] += t, i[2].push(...r);
    return;
  }
  const l = [n, t, r];
  e.map.push(l), e.index.set(n, l);
}
function iS(e, n) {
  let t = !1;
  const r = [];
  for (; n < e.length; ) {
    const i = e[n];
    if (t) {
      if (i[0] === "enter")
        i[1].type === "tableContent" && r.push(e[n + 1][1].type === "tableDelimiterMarker" ? "left" : "none");
      else if (i[1].type === "tableContent") {
        if (e[n - 1][1].type === "tableDelimiterMarker") {
          const l = r.length - 1;
          r[l] = r[l] === "left" ? "center" : "right";
        }
      } else if (i[1].type === "tableDelimiterRow")
        break;
    } else i[0] === "enter" && i[1].type === "tableDelimiterRow" && (t = !0);
    n += 1;
  }
  return r;
}
function lS() {
  return {
    flow: {
      null: {
        name: "table",
        tokenize: oS,
        resolveAll: aS
      }
    }
  };
}
function oS(e, n, t) {
  const r = this;
  let i = 0, l = 0, o;
  return a;
  function a(_) {
    let P = r.events.length - 1;
    for (; P > -1; ) {
      const {
        type: Z
      } = r.events[P][1];
      if (Z === "lineEnding" || // Note: markdown-rs uses `whitespace` instead of `linePrefix`
      Z === "linePrefix")
        P--;
      else
        break;
    }
    const U = P > -1 ? r.events[P][1].type : null, q = U === "tableHead" || U === "tableRow" ? x : s;
    return q === x && r.parser.lazy[r.now().line] ? t(_) : q(_);
  }
  function s(_) {
    return e.enter("tableHead"), e.enter("tableRow"), u(_);
  }
  function u(_) {
    return _ === 124 || (o = !0, l += 1), c(_);
  }
  function c(_) {
    return _ === null ? t(_) : V(_) ? l > 1 ? (l = 0, r.interrupt = !0, e.exit("tableRow"), e.enter("lineEnding"), e.consume(_), e.exit("lineEnding"), p) : t(_) : Y(_) ? te(e, c, "whitespace")(_) : (l += 1, o && (o = !1, i += 1), _ === 124 ? (e.enter("tableCellDivider"), e.consume(_), e.exit("tableCellDivider"), o = !0, c) : (e.enter("data"), f(_)));
  }
  function f(_) {
    return _ === null || _ === 124 || se(_) ? (e.exit("data"), c(_)) : (e.consume(_), _ === 92 ? d : f);
  }
  function d(_) {
    return _ === 92 || _ === 124 ? (e.consume(_), f) : f(_);
  }
  function p(_) {
    return r.interrupt = !1, r.parser.lazy[r.now().line] ? t(_) : (e.enter("tableDelimiterRow"), o = !1, Y(_) ? te(e, g, "linePrefix", r.parser.constructs.disable.null.includes("codeIndented") ? void 0 : 4)(_) : g(_));
  }
  function g(_) {
    return _ === 45 || _ === 58 ? b(_) : _ === 124 ? (o = !0, e.enter("tableCellDivider"), e.consume(_), e.exit("tableCellDivider"), v) : T(_);
  }
  function v(_) {
    return Y(_) ? te(e, b, "whitespace")(_) : b(_);
  }
  function b(_) {
    return _ === 58 ? (l += 1, o = !0, e.enter("tableDelimiterMarker"), e.consume(_), e.exit("tableDelimiterMarker"), h) : _ === 45 ? (l += 1, h(_)) : _ === null || V(_) ? S(_) : T(_);
  }
  function h(_) {
    return _ === 45 ? (e.enter("tableDelimiterFiller"), m(_)) : T(_);
  }
  function m(_) {
    return _ === 45 ? (e.consume(_), m) : _ === 58 ? (o = !0, e.exit("tableDelimiterFiller"), e.enter("tableDelimiterMarker"), e.consume(_), e.exit("tableDelimiterMarker"), y) : (e.exit("tableDelimiterFiller"), y(_));
  }
  function y(_) {
    return Y(_) ? te(e, S, "whitespace")(_) : S(_);
  }
  function S(_) {
    return _ === 124 ? g(_) : _ === null || V(_) ? !o || i !== l ? T(_) : (e.exit("tableDelimiterRow"), e.exit("tableHead"), n(_)) : T(_);
  }
  function T(_) {
    return t(_);
  }
  function x(_) {
    return e.enter("tableRow"), I(_);
  }
  function I(_) {
    return _ === 124 ? (e.enter("tableCellDivider"), e.consume(_), e.exit("tableCellDivider"), I) : _ === null || V(_) ? (e.exit("tableRow"), n(_)) : Y(_) ? te(e, I, "whitespace")(_) : (e.enter("data"), R(_));
  }
  function R(_) {
    return _ === null || _ === 124 || se(_) ? (e.exit("data"), I(_)) : (e.consume(_), _ === 92 ? j : R);
  }
  function j(_) {
    return _ === 92 || _ === 124 ? (e.consume(_), R) : R(_);
  }
}
function aS(e, n) {
  let t = -1, r = !0, i = 0, l = [0, 0, 0, 0], o = [0, 0, 0, 0], a = !1, s = 0, u, c, f;
  const d = new tS();
  for (; ++t < e.length; ) {
    const p = e[t], g = p[1];
    p[0] === "enter" ? g.type === "tableHead" ? (a = !1, s !== 0 && (Qf(d, n, s, u, c), c = void 0, s = 0), u = {
      type: "table",
      start: Object.assign({}, g.start),
      // Note: correct end is set later.
      end: Object.assign({}, g.end)
    }, d.add(t, 0, [["enter", u, n]])) : g.type === "tableRow" || g.type === "tableDelimiterRow" ? (r = !0, f = void 0, l = [0, 0, 0, 0], o = [0, t + 1, 0, 0], a && (a = !1, c = {
      type: "tableBody",
      start: Object.assign({}, g.start),
      // Note: correct end is set later.
      end: Object.assign({}, g.end)
    }, d.add(t, 0, [["enter", c, n]])), i = g.type === "tableDelimiterRow" ? 2 : c ? 3 : 1) : i && (g.type === "data" || g.type === "tableDelimiterMarker" || g.type === "tableDelimiterFiller") ? (r = !1, o[2] === 0 && (l[1] !== 0 && (o[0] = o[1], f = tl(d, n, l, i, void 0, f), l = [0, 0, 0, 0]), o[2] = t)) : g.type === "tableCellDivider" && (r ? r = !1 : (l[1] !== 0 && (o[0] = o[1], f = tl(d, n, l, i, void 0, f)), l = o, o = [l[1], t, 0, 0])) : g.type === "tableHead" ? (a = !0, s = t) : g.type === "tableRow" || g.type === "tableDelimiterRow" ? (s = t, l[1] !== 0 ? (o[0] = o[1], f = tl(d, n, l, i, t, f)) : o[1] !== 0 && (f = tl(d, n, o, i, t, f)), i = 0) : i && (g.type === "data" || g.type === "tableDelimiterMarker" || g.type === "tableDelimiterFiller") && (o[3] = t);
  }
  for (s !== 0 && Qf(d, n, s, u, c), d.consume(n.events), t = -1; ++t < n.events.length; ) {
    const p = n.events[t];
    p[0] === "enter" && p[1].type === "table" && (p[1]._align = iS(n.events, t));
  }
  return e;
}
function tl(e, n, t, r, i, l) {
  const o = r === 1 ? "tableHeader" : r === 2 ? "tableDelimiter" : "tableData", a = "tableContent";
  t[0] !== 0 && (l.end = Object.assign({}, jt(n.events, t[0])), e.add(t[0], 0, [["exit", l, n]]));
  const s = jt(n.events, t[1]);
  if (l = {
    type: o,
    start: Object.assign({}, s),
    // Note: correct end is set later.
    end: Object.assign({}, s)
  }, e.add(t[1], 0, [["enter", l, n]]), t[2] !== 0) {
    const u = jt(n.events, t[2]), c = jt(n.events, t[3]), f = {
      type: a,
      start: Object.assign({}, u),
      end: Object.assign({}, c)
    };
    if (e.add(t[2], 0, [["enter", f, n]]), r !== 2) {
      const d = n.events[t[2]], p = n.events[t[3]];
      if (d[1].end = Object.assign({}, p[1].end), d[1].type = "chunkText", d[1].contentType = "text", t[3] > t[2] + 1) {
        const g = t[2] + 1, v = t[3] - t[2] - 1;
        e.add(g, v, []);
      }
    }
    e.add(t[3] + 1, 0, [["exit", f, n]]);
  }
  return i !== void 0 && (l.end = Object.assign({}, jt(n.events, i)), e.add(i, 0, [["exit", l, n]]), l = void 0), l;
}
function Qf(e, n, t, r, i) {
  const l = [], o = jt(n.events, t);
  i && (i.end = Object.assign({}, o), l.push(["exit", i, n])), r.end = Object.assign({}, o), l.push(["exit", r, n]), e.add(t + 1, 0, l);
}
function jt(e, n) {
  const t = e[n], r = t[0] === "enter" ? "start" : "end";
  return t[1][r];
}
const sS = {
  name: "tasklistCheck",
  tokenize: cS
};
function uS() {
  return {
    text: {
      91: sS
    }
  };
}
function cS(e, n, t) {
  const r = this;
  return i;
  function i(s) {
    return (
      // Exit if there’s stuff before.
      r.previous !== null || // Exit if not in the first content that is the first child of a list
      // item.
      !r._gfmTasklistFirstContentOfListItem ? t(s) : (e.enter("taskListCheck"), e.enter("taskListCheckMarker"), e.consume(s), e.exit("taskListCheckMarker"), l)
    );
  }
  function l(s) {
    return se(s) ? (e.enter("taskListCheckValueUnchecked"), e.consume(s), e.exit("taskListCheckValueUnchecked"), o) : s === 88 || s === 120 ? (e.enter("taskListCheckValueChecked"), e.consume(s), e.exit("taskListCheckValueChecked"), o) : t(s);
  }
  function o(s) {
    return s === 93 ? (e.enter("taskListCheckMarker"), e.consume(s), e.exit("taskListCheckMarker"), e.exit("taskListCheck"), a) : t(s);
  }
  function a(s) {
    return V(s) ? n(s) : Y(s) ? e.check({
      tokenize: fS
    }, n, t)(s) : t(s);
  }
}
function fS(e, n, t) {
  return te(e, r, "whitespace");
  function r(i) {
    return i === null ? t(i) : n(i);
  }
}
function pS(e) {
  return Bh([
    zE(),
    GE(),
    nS(e),
    lS(),
    uS()
  ]);
}
const dS = {};
function hS(e) {
  const n = (
    /** @type {Processor<Root>} */
    this
  ), t = e || dS, r = n.data(), i = r.micromarkExtensions || (r.micromarkExtensions = []), l = r.fromMarkdownExtensions || (r.fromMarkdownExtensions = []), o = r.toMarkdownExtensions || (r.toMarkdownExtensions = []);
  i.push(pS(t)), l.push(LE()), o.push(ME(t));
}
function gS(e) {
  const n = e.regex, t = {}, r = {
    begin: /\$\{/,
    end: /\}/,
    contains: [
      "self",
      {
        begin: /:-/,
        contains: [t]
      }
      // default values
    ]
  };
  Object.assign(t, {
    className: "variable",
    variants: [
      { begin: n.concat(
        /\$[\w\d#@][\w\d_]*/,
        // negative look-ahead tries to avoid matching patterns that are not
        // Perl at all like $ident$, @ident@, etc.
        "(?![\\w\\d])(?![$])"
      ) },
      r
    ]
  });
  const i = {
    className: "subst",
    begin: /\$\(/,
    end: /\)/,
    contains: [e.BACKSLASH_ESCAPE]
  }, l = e.inherit(
    e.COMMENT(),
    {
      match: [
        /(^|\s)/,
        /#.*$/
      ],
      scope: {
        2: "comment"
      }
    }
  ), o = {
    begin: /<<-?\s*(?=\w+)/,
    starts: { contains: [
      e.END_SAME_AS_BEGIN({
        begin: /(\w+)/,
        end: /(\w+)/,
        className: "string"
      })
    ] }
  }, a = {
    className: "string",
    begin: /"/,
    end: /"/,
    contains: [
      e.BACKSLASH_ESCAPE,
      t,
      i
    ]
  };
  i.contains.push(a);
  const s = {
    match: /\\"/
  }, u = {
    className: "string",
    begin: /'/,
    end: /'/
  }, c = {
    match: /\\'/
  }, f = {
    begin: /\$?\(\(/,
    end: /\)\)/,
    contains: [
      {
        begin: /\d+#[0-9a-f]+/,
        className: "number"
      },
      e.NUMBER_MODE,
      t
    ]
  }, d = [
    "fish",
    "bash",
    "zsh",
    "sh",
    "csh",
    "ksh",
    "tcsh",
    "dash",
    "scsh"
  ], p = e.SHEBANG({
    binary: `(${d.join("|")})`,
    relevance: 10
  }), g = {
    className: "function",
    begin: /\w[\w\d_]*\s*\(\s*\)\s*\{/,
    returnBegin: !0,
    contains: [e.inherit(e.TITLE_MODE, { begin: /\w[\w\d_]*/ })],
    relevance: 0
  }, v = [
    "if",
    "then",
    "else",
    "elif",
    "fi",
    "time",
    "for",
    "while",
    "until",
    "in",
    "do",
    "done",
    "case",
    "esac",
    "coproc",
    "function",
    "select"
  ], b = [
    "true",
    "false"
  ], h = { match: /(\/[a-z._-]+)+/ }, m = [
    "break",
    "cd",
    "continue",
    "eval",
    "exec",
    "exit",
    "export",
    "getopts",
    "hash",
    "pwd",
    "readonly",
    "return",
    "shift",
    "test",
    "times",
    "trap",
    "umask",
    "unset"
  ], y = [
    "alias",
    "bind",
    "builtin",
    "caller",
    "command",
    "declare",
    "echo",
    "enable",
    "help",
    "let",
    "local",
    "logout",
    "mapfile",
    "printf",
    "read",
    "readarray",
    "source",
    "sudo",
    "type",
    "typeset",
    "ulimit",
    "unalias"
  ], S = [
    "autoload",
    "bg",
    "bindkey",
    "bye",
    "cap",
    "chdir",
    "clone",
    "comparguments",
    "compcall",
    "compctl",
    "compdescribe",
    "compfiles",
    "compgroups",
    "compquote",
    "comptags",
    "comptry",
    "compvalues",
    "dirs",
    "disable",
    "disown",
    "echotc",
    "echoti",
    "emulate",
    "fc",
    "fg",
    "float",
    "functions",
    "getcap",
    "getln",
    "history",
    "integer",
    "jobs",
    "kill",
    "limit",
    "log",
    "noglob",
    "popd",
    "print",
    "pushd",
    "pushln",
    "rehash",
    "sched",
    "setcap",
    "setopt",
    "stat",
    "suspend",
    "ttyctl",
    "unfunction",
    "unhash",
    "unlimit",
    "unsetopt",
    "vared",
    "wait",
    "whence",
    "where",
    "which",
    "zcompile",
    "zformat",
    "zftp",
    "zle",
    "zmodload",
    "zparseopts",
    "zprof",
    "zpty",
    "zregexparse",
    "zsocket",
    "zstyle",
    "ztcp"
  ], T = [
    "chcon",
    "chgrp",
    "chown",
    "chmod",
    "cp",
    "dd",
    "df",
    "dir",
    "dircolors",
    "ln",
    "ls",
    "mkdir",
    "mkfifo",
    "mknod",
    "mktemp",
    "mv",
    "realpath",
    "rm",
    "rmdir",
    "shred",
    "sync",
    "touch",
    "truncate",
    "vdir",
    "b2sum",
    "base32",
    "base64",
    "cat",
    "cksum",
    "comm",
    "csplit",
    "cut",
    "expand",
    "fmt",
    "fold",
    "head",
    "join",
    "md5sum",
    "nl",
    "numfmt",
    "od",
    "paste",
    "ptx",
    "pr",
    "sha1sum",
    "sha224sum",
    "sha256sum",
    "sha384sum",
    "sha512sum",
    "shuf",
    "sort",
    "split",
    "sum",
    "tac",
    "tail",
    "tr",
    "tsort",
    "unexpand",
    "uniq",
    "wc",
    "arch",
    "basename",
    "chroot",
    "date",
    "dirname",
    "du",
    "echo",
    "env",
    "expr",
    "factor",
    // "false", // keyword literal already
    "groups",
    "hostid",
    "id",
    "link",
    "logname",
    "nice",
    "nohup",
    "nproc",
    "pathchk",
    "pinky",
    "printenv",
    "printf",
    "pwd",
    "readlink",
    "runcon",
    "seq",
    "sleep",
    "stat",
    "stdbuf",
    "stty",
    "tee",
    "test",
    "timeout",
    // "true", // keyword literal already
    "tty",
    "uname",
    "unlink",
    "uptime",
    "users",
    "who",
    "whoami",
    "yes"
  ];
  return {
    name: "Bash",
    aliases: [
      "sh",
      "zsh"
    ],
    keywords: {
      $pattern: /\b[a-z][a-z0-9._-]+\b/,
      keyword: v,
      literal: b,
      built_in: [
        ...m,
        ...y,
        // Shell modifiers
        "set",
        "shopt",
        ...S,
        ...T
      ]
    },
    contains: [
      p,
      // to catch known shells and boost relevancy
      e.SHEBANG(),
      // to catch unknown shells but still highlight the shebang
      g,
      f,
      l,
      o,
      h,
      a,
      s,
      u,
      c,
      t
    ]
  };
}
const mS = (e) => ({
  IMPORTANT: {
    scope: "meta",
    begin: "!important"
  },
  BLOCK_COMMENT: e.C_BLOCK_COMMENT_MODE,
  HEXCOLOR: {
    scope: "number",
    begin: /#(([0-9a-fA-F]{3,4})|(([0-9a-fA-F]{2}){3,4}))\b/
  },
  UNICODE_RANGE: {
    scope: "number",
    begin: /\b[Uu]\+[0-9A-Fa-f][0-9A-Fa-f?]{0,4}(-[0-9A-Fa-f][0-9A-Fa-f]{0,4})?/
  },
  FUNCTION_DISPATCH: {
    className: "built_in",
    begin: /[\w-]+(?=\()/
  },
  ATTRIBUTE_SELECTOR_MODE: {
    scope: "selector-attr",
    begin: /\[/,
    end: /\]/,
    illegal: "$",
    contains: [
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE
    ]
  },
  CSS_NUMBER_MODE: {
    scope: "number",
    begin: e.NUMBER_RE + "(%|em|ex|ch|rem|vw|vh|vmin|vmax|cm|mm|in|pt|pc|px|deg|grad|rad|turn|s|ms|Hz|kHz|dpi|dpcm|dppx)?",
    relevance: 0
  },
  CSS_VARIABLE: {
    className: "attr",
    begin: /--[A-Za-z_][A-Za-z0-9_-]*/
  }
}), yS = [
  "a",
  "abbr",
  "address",
  "article",
  "aside",
  "audio",
  "b",
  "blockquote",
  "body",
  "button",
  "canvas",
  "caption",
  "cite",
  "code",
  "dd",
  "del",
  "details",
  "dfn",
  "div",
  "dl",
  "dt",
  "em",
  "fieldset",
  "figcaption",
  "figure",
  "footer",
  "form",
  "h1",
  "h2",
  "h3",
  "h4",
  "h5",
  "h6",
  "header",
  "hgroup",
  "html",
  "i",
  "iframe",
  "img",
  "input",
  "ins",
  "kbd",
  "label",
  "legend",
  "li",
  "main",
  "mark",
  "menu",
  "nav",
  "object",
  "ol",
  "optgroup",
  "option",
  "p",
  "picture",
  "q",
  "quote",
  "samp",
  "section",
  "select",
  "source",
  "span",
  "strong",
  "summary",
  "sup",
  "table",
  "tbody",
  "td",
  "textarea",
  "tfoot",
  "th",
  "thead",
  "time",
  "tr",
  "ul",
  "var",
  "video"
], kS = [
  "defs",
  "g",
  "marker",
  "mask",
  "pattern",
  "svg",
  "switch",
  "symbol",
  "feBlend",
  "feColorMatrix",
  "feComponentTransfer",
  "feComposite",
  "feConvolveMatrix",
  "feDiffuseLighting",
  "feDisplacementMap",
  "feFlood",
  "feGaussianBlur",
  "feImage",
  "feMerge",
  "feMorphology",
  "feOffset",
  "feSpecularLighting",
  "feTile",
  "feTurbulence",
  "linearGradient",
  "radialGradient",
  "stop",
  "circle",
  "ellipse",
  "image",
  "line",
  "path",
  "polygon",
  "polyline",
  "rect",
  "text",
  "use",
  "textPath",
  "tspan",
  "foreignObject",
  "clipPath"
], vS = [
  ...yS,
  ...kS
], wS = [
  "any-hover",
  "any-pointer",
  "aspect-ratio",
  "color",
  "color-gamut",
  "color-index",
  "device-aspect-ratio",
  "device-height",
  "device-width",
  "display-mode",
  "forced-colors",
  "grid",
  "height",
  "hover",
  "inverted-colors",
  "monochrome",
  "orientation",
  "overflow-block",
  "overflow-inline",
  "pointer",
  "prefers-color-scheme",
  "prefers-contrast",
  "prefers-reduced-motion",
  "prefers-reduced-transparency",
  "resolution",
  "scan",
  "scripting",
  "update",
  "width",
  // TODO: find a better solution?
  "min-width",
  "max-width",
  "min-height",
  "max-height"
].sort().reverse(), xS = [
  "active",
  "any-link",
  "blank",
  "checked",
  "current",
  "default",
  "defined",
  "dir",
  // dir()
  "disabled",
  "drop",
  "empty",
  "enabled",
  "first",
  "first-child",
  "first-of-type",
  "fullscreen",
  "future",
  "focus",
  "focus-visible",
  "focus-within",
  "has",
  // has()
  "host",
  // host or host()
  "host-context",
  // host-context()
  "hover",
  "indeterminate",
  "in-range",
  "invalid",
  "is",
  // is()
  "lang",
  // lang()
  "last-child",
  "last-of-type",
  "left",
  "link",
  "local-link",
  "not",
  // not()
  "nth-child",
  // nth-child()
  "nth-col",
  // nth-col()
  "nth-last-child",
  // nth-last-child()
  "nth-last-col",
  // nth-last-col()
  "nth-last-of-type",
  //nth-last-of-type()
  "nth-of-type",
  //nth-of-type()
  "only-child",
  "only-of-type",
  "optional",
  "out-of-range",
  "past",
  "placeholder-shown",
  "read-only",
  "read-write",
  "required",
  "right",
  "root",
  "scope",
  "target",
  "target-within",
  "user-invalid",
  "valid",
  "visited",
  "where"
  // where()
].sort().reverse(), ES = [
  "after",
  "backdrop",
  "before",
  "cue",
  "cue-region",
  "first-letter",
  "first-line",
  "grammar-error",
  "marker",
  "part",
  "placeholder",
  "selection",
  "slotted",
  "spelling-error"
].sort().reverse(), SS = [
  "accent-color",
  "align-content",
  "align-items",
  "align-self",
  "alignment-baseline",
  "all",
  "anchor-name",
  "animation",
  "animation-composition",
  "animation-delay",
  "animation-direction",
  "animation-duration",
  "animation-fill-mode",
  "animation-iteration-count",
  "animation-name",
  "animation-play-state",
  "animation-range",
  "animation-range-end",
  "animation-range-start",
  "animation-timeline",
  "animation-timing-function",
  "appearance",
  "aspect-ratio",
  "backdrop-filter",
  "backface-visibility",
  "background",
  "background-attachment",
  "background-blend-mode",
  "background-clip",
  "background-color",
  "background-image",
  "background-origin",
  "background-position",
  "background-position-x",
  "background-position-y",
  "background-repeat",
  "background-size",
  "baseline-shift",
  "block-size",
  "border",
  "border-block",
  "border-block-color",
  "border-block-end",
  "border-block-end-color",
  "border-block-end-style",
  "border-block-end-width",
  "border-block-start",
  "border-block-start-color",
  "border-block-start-style",
  "border-block-start-width",
  "border-block-style",
  "border-block-width",
  "border-bottom",
  "border-bottom-color",
  "border-bottom-left-radius",
  "border-bottom-right-radius",
  "border-bottom-style",
  "border-bottom-width",
  "border-collapse",
  "border-color",
  "border-end-end-radius",
  "border-end-start-radius",
  "border-image",
  "border-image-outset",
  "border-image-repeat",
  "border-image-slice",
  "border-image-source",
  "border-image-width",
  "border-inline",
  "border-inline-color",
  "border-inline-end",
  "border-inline-end-color",
  "border-inline-end-style",
  "border-inline-end-width",
  "border-inline-start",
  "border-inline-start-color",
  "border-inline-start-style",
  "border-inline-start-width",
  "border-inline-style",
  "border-inline-width",
  "border-left",
  "border-left-color",
  "border-left-style",
  "border-left-width",
  "border-radius",
  "border-right",
  "border-right-color",
  "border-right-style",
  "border-right-width",
  "border-spacing",
  "border-start-end-radius",
  "border-start-start-radius",
  "border-style",
  "border-top",
  "border-top-color",
  "border-top-left-radius",
  "border-top-right-radius",
  "border-top-style",
  "border-top-width",
  "border-width",
  "bottom",
  "box-align",
  "box-decoration-break",
  "box-direction",
  "box-flex",
  "box-flex-group",
  "box-lines",
  "box-ordinal-group",
  "box-orient",
  "box-pack",
  "box-shadow",
  "box-sizing",
  "break-after",
  "break-before",
  "break-inside",
  "caption-side",
  "caret-color",
  "clear",
  "clip",
  "clip-path",
  "clip-rule",
  "color",
  "color-interpolation",
  "color-interpolation-filters",
  "color-profile",
  "color-rendering",
  "color-scheme",
  "column-count",
  "column-fill",
  "column-gap",
  "column-rule",
  "column-rule-color",
  "column-rule-style",
  "column-rule-width",
  "column-span",
  "column-width",
  "columns",
  "contain",
  "contain-intrinsic-block-size",
  "contain-intrinsic-height",
  "contain-intrinsic-inline-size",
  "contain-intrinsic-size",
  "contain-intrinsic-width",
  "container",
  "container-name",
  "container-type",
  "content",
  "content-visibility",
  "counter-increment",
  "counter-reset",
  "counter-set",
  "cue",
  "cue-after",
  "cue-before",
  "cursor",
  "cx",
  "cy",
  "direction",
  "display",
  "dominant-baseline",
  "empty-cells",
  "enable-background",
  "field-sizing",
  "fill",
  "fill-opacity",
  "fill-rule",
  "filter",
  "flex",
  "flex-basis",
  "flex-direction",
  "flex-flow",
  "flex-grow",
  "flex-shrink",
  "flex-wrap",
  "float",
  "flood-color",
  "flood-opacity",
  "flow",
  "font",
  "font-display",
  "font-family",
  "font-feature-settings",
  "font-kerning",
  "font-language-override",
  "font-optical-sizing",
  "font-palette",
  "font-size",
  "font-size-adjust",
  "font-smooth",
  "font-smoothing",
  "font-stretch",
  "font-style",
  "font-synthesis",
  "font-synthesis-position",
  "font-synthesis-small-caps",
  "font-synthesis-style",
  "font-synthesis-weight",
  "font-variant",
  "font-variant-alternates",
  "font-variant-caps",
  "font-variant-east-asian",
  "font-variant-emoji",
  "font-variant-ligatures",
  "font-variant-numeric",
  "font-variant-position",
  "font-variation-settings",
  "font-weight",
  "forced-color-adjust",
  "gap",
  "glyph-orientation-horizontal",
  "glyph-orientation-vertical",
  "grid",
  "grid-area",
  "grid-auto-columns",
  "grid-auto-flow",
  "grid-auto-rows",
  "grid-column",
  "grid-column-end",
  "grid-column-start",
  "grid-gap",
  "grid-row",
  "grid-row-end",
  "grid-row-start",
  "grid-template",
  "grid-template-areas",
  "grid-template-columns",
  "grid-template-rows",
  "hanging-punctuation",
  "height",
  "hyphenate-character",
  "hyphenate-limit-chars",
  "hyphens",
  "icon",
  "image-orientation",
  "image-rendering",
  "image-resolution",
  "ime-mode",
  "initial-letter",
  "initial-letter-align",
  "inline-size",
  "inset",
  "inset-area",
  "inset-block",
  "inset-block-end",
  "inset-block-start",
  "inset-inline",
  "inset-inline-end",
  "inset-inline-start",
  "isolation",
  "justify-content",
  "justify-items",
  "justify-self",
  "kerning",
  "left",
  "letter-spacing",
  "lighting-color",
  "line-break",
  "line-height",
  "line-height-step",
  "list-style",
  "list-style-image",
  "list-style-position",
  "list-style-type",
  "margin",
  "margin-block",
  "margin-block-end",
  "margin-block-start",
  "margin-bottom",
  "margin-inline",
  "margin-inline-end",
  "margin-inline-start",
  "margin-left",
  "margin-right",
  "margin-top",
  "margin-trim",
  "marker",
  "marker-end",
  "marker-mid",
  "marker-start",
  "marks",
  "mask",
  "mask-border",
  "mask-border-mode",
  "mask-border-outset",
  "mask-border-repeat",
  "mask-border-slice",
  "mask-border-source",
  "mask-border-width",
  "mask-clip",
  "mask-composite",
  "mask-image",
  "mask-mode",
  "mask-origin",
  "mask-position",
  "mask-repeat",
  "mask-size",
  "mask-type",
  "masonry-auto-flow",
  "math-depth",
  "math-shift",
  "math-style",
  "max-block-size",
  "max-height",
  "max-inline-size",
  "max-width",
  "min-block-size",
  "min-height",
  "min-inline-size",
  "min-width",
  "mix-blend-mode",
  "nav-down",
  "nav-index",
  "nav-left",
  "nav-right",
  "nav-up",
  "none",
  "normal",
  "object-fit",
  "object-position",
  "offset",
  "offset-anchor",
  "offset-distance",
  "offset-path",
  "offset-position",
  "offset-rotate",
  "opacity",
  "order",
  "orphans",
  "outline",
  "outline-color",
  "outline-offset",
  "outline-style",
  "outline-width",
  "overflow",
  "overflow-anchor",
  "overflow-block",
  "overflow-clip-margin",
  "overflow-inline",
  "overflow-wrap",
  "overflow-x",
  "overflow-y",
  "overlay",
  "overscroll-behavior",
  "overscroll-behavior-block",
  "overscroll-behavior-inline",
  "overscroll-behavior-x",
  "overscroll-behavior-y",
  "padding",
  "padding-block",
  "padding-block-end",
  "padding-block-start",
  "padding-bottom",
  "padding-inline",
  "padding-inline-end",
  "padding-inline-start",
  "padding-left",
  "padding-right",
  "padding-top",
  "page",
  "page-break-after",
  "page-break-before",
  "page-break-inside",
  "paint-order",
  "pause",
  "pause-after",
  "pause-before",
  "perspective",
  "perspective-origin",
  "place-content",
  "place-items",
  "place-self",
  "pointer-events",
  "position",
  "position-anchor",
  "position-visibility",
  "print-color-adjust",
  "quotes",
  "r",
  "resize",
  "rest",
  "rest-after",
  "rest-before",
  "right",
  "rotate",
  "row-gap",
  "ruby-align",
  "ruby-position",
  "scale",
  "scroll-behavior",
  "scroll-margin",
  "scroll-margin-block",
  "scroll-margin-block-end",
  "scroll-margin-block-start",
  "scroll-margin-bottom",
  "scroll-margin-inline",
  "scroll-margin-inline-end",
  "scroll-margin-inline-start",
  "scroll-margin-left",
  "scroll-margin-right",
  "scroll-margin-top",
  "scroll-padding",
  "scroll-padding-block",
  "scroll-padding-block-end",
  "scroll-padding-block-start",
  "scroll-padding-bottom",
  "scroll-padding-inline",
  "scroll-padding-inline-end",
  "scroll-padding-inline-start",
  "scroll-padding-left",
  "scroll-padding-right",
  "scroll-padding-top",
  "scroll-snap-align",
  "scroll-snap-stop",
  "scroll-snap-type",
  "scroll-timeline",
  "scroll-timeline-axis",
  "scroll-timeline-name",
  "scrollbar-color",
  "scrollbar-gutter",
  "scrollbar-width",
  "shape-image-threshold",
  "shape-margin",
  "shape-outside",
  "shape-rendering",
  "speak",
  "speak-as",
  "src",
  // @font-face
  "stop-color",
  "stop-opacity",
  "stroke",
  "stroke-dasharray",
  "stroke-dashoffset",
  "stroke-linecap",
  "stroke-linejoin",
  "stroke-miterlimit",
  "stroke-opacity",
  "stroke-width",
  "tab-size",
  "table-layout",
  "text-align",
  "text-align-all",
  "text-align-last",
  "text-anchor",
  "text-combine-upright",
  "text-decoration",
  "text-decoration-color",
  "text-decoration-line",
  "text-decoration-skip",
  "text-decoration-skip-ink",
  "text-decoration-style",
  "text-decoration-thickness",
  "text-emphasis",
  "text-emphasis-color",
  "text-emphasis-position",
  "text-emphasis-style",
  "text-indent",
  "text-justify",
  "text-orientation",
  "text-overflow",
  "text-rendering",
  "text-shadow",
  "text-size-adjust",
  "text-transform",
  "text-underline-offset",
  "text-underline-position",
  "text-wrap",
  "text-wrap-mode",
  "text-wrap-style",
  "timeline-scope",
  "top",
  "touch-action",
  "transform",
  "transform-box",
  "transform-origin",
  "transform-style",
  "transition",
  "transition-behavior",
  "transition-delay",
  "transition-duration",
  "transition-property",
  "transition-timing-function",
  "translate",
  "unicode-bidi",
  "unicode-range",
  "user-modify",
  "user-select",
  "vector-effect",
  "vertical-align",
  "view-timeline",
  "view-timeline-axis",
  "view-timeline-inset",
  "view-timeline-name",
  "view-transition-name",
  "visibility",
  "voice-balance",
  "voice-duration",
  "voice-family",
  "voice-pitch",
  "voice-range",
  "voice-rate",
  "voice-stress",
  "voice-volume",
  "white-space",
  "white-space-collapse",
  "widows",
  "width",
  "will-change",
  "word-break",
  "word-spacing",
  "word-wrap",
  "writing-mode",
  "x",
  "y",
  "z-index",
  "zoom"
].sort().reverse();
function _S(e) {
  const n = e.regex, t = mS(e), r = { begin: /-(webkit|moz|ms|o)-(?=[a-z])/ }, i = "and or not only", l = /@-?\w[\w]*(-\w+)*/, o = "[a-zA-Z-][a-zA-Z0-9_-]*", a = [
    e.APOS_STRING_MODE,
    e.QUOTE_STRING_MODE
  ];
  return {
    name: "CSS",
    case_insensitive: !0,
    illegal: /[=|'\$]/,
    keywords: { keyframePosition: "from to" },
    classNameAliases: {
      // for visual continuity with `tag {}` and because we
      // don't have a great class for this?
      keyframePosition: "selector-tag"
    },
    contains: [
      t.BLOCK_COMMENT,
      r,
      // to recognize keyframe 40% etc which are outside the scope of our
      // attribute value mode
      t.CSS_NUMBER_MODE,
      {
        className: "selector-id",
        begin: /#[A-Za-z0-9_-]+/,
        relevance: 0
      },
      {
        className: "selector-class",
        begin: "\\." + o,
        relevance: 0
      },
      t.ATTRIBUTE_SELECTOR_MODE,
      {
        className: "selector-pseudo",
        variants: [
          { begin: ":(" + xS.join("|") + ")" },
          { begin: ":(:)?(" + ES.join("|") + ")" }
        ]
      },
      // we may actually need this (12/2020)
      // { // pseudo-selector params
      //   begin: /\(/,
      //   end: /\)/,
      //   contains: [ hljs.CSS_NUMBER_MODE ]
      // },
      t.CSS_VARIABLE,
      {
        className: "attribute",
        begin: "\\b(" + SS.join("|") + ")\\b"
      },
      // attribute values
      {
        begin: /:/,
        end: /[;}{]/,
        contains: [
          t.BLOCK_COMMENT,
          t.HEXCOLOR,
          t.IMPORTANT,
          t.CSS_NUMBER_MODE,
          t.UNICODE_RANGE,
          ...a,
          // needed to highlight these as strings and to avoid issues with
          // illegal characters that might be inside urls that would trigger the
          // languages illegal stack
          {
            begin: /(url|data-uri)\(/,
            end: /\)/,
            relevance: 0,
            // from keywords
            keywords: { built_in: "url data-uri" },
            contains: [
              ...a,
              {
                className: "string",
                // any character other than `)` as in `url()` will be the start
                // of a string, which ends with `)` (from the parent mode)
                begin: /[^)]/,
                endsWithParent: !0,
                excludeEnd: !0
              }
            ]
          },
          t.FUNCTION_DISPATCH
        ]
      },
      {
        begin: n.lookahead(/@/),
        end: "[{;]",
        relevance: 0,
        illegal: /:/,
        // break on Less variables @var: ...
        contains: [
          {
            className: "keyword",
            begin: l
          },
          {
            begin: /\s/,
            endsWithParent: !0,
            excludeEnd: !0,
            relevance: 0,
            keywords: {
              $pattern: /[a-z-]+/,
              keyword: i,
              attribute: wS.join(" ")
            },
            contains: [
              {
                begin: /[a-z-]+(?=:)/,
                className: "attribute"
              },
              ...a,
              t.CSS_NUMBER_MODE
            ]
          }
        ]
      },
      {
        className: "selector-tag",
        begin: "\\b(" + vS.join("|") + ")\\b"
      }
    ]
  };
}
function bS(e) {
  const n = e.regex;
  return {
    name: "Diff",
    aliases: ["patch"],
    contains: [
      {
        className: "meta",
        relevance: 10,
        match: n.either(
          /^@@ +-\d+,\d+ +\+\d+,\d+ +@@/,
          // @@ -1,2 +1,2 @@
          /^@@ +-\d+ +\+\d+,\d+ +@@/,
          // @@ -1 +1,2 @@
          /^@@ +-\d+,\d+ +\+\d+ +@@/,
          // @@ -1,2 +1 @@
          /^@@ +-\d+ +\+\d+ +@@/,
          // @@ -1 +1 @@
          /^\*\*\* +\d+,\d+ +\*\*\*\*$/,
          /^--- +\d+,\d+ +----$/
        )
      },
      {
        className: "comment",
        variants: [
          {
            begin: n.either(
              /Index: /,
              /^index/,
              /={3,}/,
              /^-{3}/,
              /^\*{3} /,
              /^\+{3}/,
              /^diff --git/
            ),
            end: /$/
          },
          { match: /^\*{15}$/ }
        ]
      },
      {
        className: "addition",
        begin: /^\+/,
        end: /$/
      },
      {
        className: "deletion",
        begin: /^-/,
        end: /$/
      },
      {
        className: "addition",
        begin: /^!/,
        end: /$/
      }
    ]
  };
}
function CS(e) {
  const l = {
    keyword: [
      "break",
      "case",
      "chan",
      "const",
      "continue",
      "default",
      "defer",
      "else",
      "fallthrough",
      "for",
      "func",
      "go",
      "goto",
      "if",
      "import",
      "interface",
      "map",
      "package",
      "range",
      "return",
      "select",
      "struct",
      "switch",
      "type",
      "var"
    ],
    type: [
      "bool",
      "byte",
      "complex64",
      "complex128",
      "error",
      "float32",
      "float64",
      "int8",
      "int16",
      "int32",
      "int64",
      "string",
      "uint8",
      "uint16",
      "uint32",
      "uint64",
      "int",
      "uint",
      "uintptr",
      "rune"
    ],
    literal: [
      "true",
      "false",
      "iota",
      "nil"
    ],
    built_in: [
      "append",
      "cap",
      "close",
      "complex",
      "copy",
      "imag",
      "len",
      "make",
      "new",
      "panic",
      "print",
      "println",
      "real",
      "recover",
      "delete"
    ]
  };
  return {
    name: "Go",
    aliases: ["golang"],
    keywords: l,
    illegal: "</",
    contains: [
      e.C_LINE_COMMENT_MODE,
      e.C_BLOCK_COMMENT_MODE,
      {
        className: "string",
        variants: [
          e.QUOTE_STRING_MODE,
          e.APOS_STRING_MODE,
          {
            begin: "`",
            end: "`"
          }
        ]
      },
      {
        className: "number",
        variants: [
          {
            match: /-?\b0[xX]\.[a-fA-F0-9](_?[a-fA-F0-9])*[pP][+-]?\d(_?\d)*i?/,
            // hex without a present digit before . (making a digit afterwards required)
            relevance: 0
          },
          {
            match: /-?\b0[xX](_?[a-fA-F0-9])+((\.([a-fA-F0-9](_?[a-fA-F0-9])*)?)?[pP][+-]?\d(_?\d)*)?i?/,
            // hex with a present digit before . (making a digit afterwards optional)
            relevance: 0
          },
          {
            match: /-?\b0[oO](_?[0-7])*i?/,
            // leading 0o octal
            relevance: 0
          },
          {
            match: /-?\.\d(_?\d)*([eE][+-]?\d(_?\d)*)?i?/,
            // decimal without a present digit before . (making a digit afterwards required)
            relevance: 0
          },
          {
            match: /-?\b\d(_?\d)*(\.(\d(_?\d)*)?)?([eE][+-]?\d(_?\d)*)?i?/,
            // decimal with a present digit before . (making a digit afterwards optional)
            relevance: 0
          }
        ]
      },
      {
        begin: /:=/
        // relevance booster
      },
      {
        className: "function",
        beginKeywords: "func",
        end: "\\s*(\\{|$)",
        excludeEnd: !0,
        contains: [
          e.TITLE_MODE,
          {
            className: "params",
            begin: /\(/,
            end: /\)/,
            endsParent: !0,
            keywords: l,
            illegal: /["']/
          }
        ]
      }
    ]
  };
}
var Ht = "[0-9](_*[0-9])*", rl = `\\.(${Ht})`, il = "[0-9a-fA-F](_*[0-9a-fA-F])*", qf = {
  className: "number",
  variants: [
    // DecimalFloatingPointLiteral
    // including ExponentPart
    { begin: `(\\b(${Ht})((${rl})|\\.)?|(${rl}))[eE][+-]?(${Ht})[fFdD]?\\b` },
    // excluding ExponentPart
    { begin: `\\b(${Ht})((${rl})[fFdD]?\\b|\\.([fFdD]\\b)?)` },
    { begin: `(${rl})[fFdD]?\\b` },
    { begin: `\\b(${Ht})[fFdD]\\b` },
    // HexadecimalFloatingPointLiteral
    { begin: `\\b0[xX]((${il})\\.?|(${il})?\\.(${il}))[pP][+-]?(${Ht})[fFdD]?\\b` },
    // DecimalIntegerLiteral
    { begin: "\\b(0|[1-9](_*[0-9])*)[lL]?\\b" },
    // HexIntegerLiteral
    { begin: `\\b0[xX](${il})[lL]?\\b` },
    // OctalIntegerLiteral
    { begin: "\\b0(_*[0-7])*[lL]?\\b" },
    // BinaryIntegerLiteral
    { begin: "\\b0[bB][01](_*[01])*[lL]?\\b" }
  ],
  relevance: 0
};
function Pg(e, n, t) {
  return t === -1 ? "" : e.replace(n, (r) => Pg(e, n, t - 1));
}
function TS(e) {
  const n = e.regex, t = "[À-ʸa-zA-Z_$][À-ʸa-zA-Z_$0-9]*", r = t + Pg("(?:<" + t + "~~~(?:\\s*,\\s*" + t + "~~~)*>)?", /~~~/g, 2), s = {
    keyword: [
      "synchronized",
      "abstract",
      "private",
      "var",
      "static",
      "if",
      "const ",
      "for",
      "while",
      "strictfp",
      "finally",
      "protected",
      "import",
      "native",
      "final",
      "void",
      "enum",
      "else",
      "break",
      "transient",
      "catch",
      "instanceof",
      "volatile",
      "case",
      "assert",
      "package",
      "default",
      "public",
      "try",
      "switch",
      "continue",
      "throws",
      "protected",
      "public",
      "private",
      "module",
      "requires",
      "exports",
      "do",
      "sealed",
      "yield",
      "permits",
      "goto",
      "when"
    ],
    literal: [
      "false",
      "true",
      "null"
    ],
    type: [
      "char",
      "boolean",
      "long",
      "float",
      "int",
      "byte",
      "short",
      "double"
    ],
    built_in: [
      "super",
      "this"
    ]
  }, u = {
    className: "meta",
    begin: "@" + t,
    contains: [
      {
        begin: /\(/,
        end: /\)/,
        contains: ["self"]
        // allow nested () inside our annotation
      }
    ]
  }, c = {
    className: "params",
    begin: /\(/,
    end: /\)/,
    keywords: s,
    relevance: 0,
    contains: [e.C_BLOCK_COMMENT_MODE],
    endsParent: !0
  };
  return {
    name: "Java",
    aliases: ["jsp"],
    keywords: s,
    illegal: /<\/|#/,
    contains: [
      e.COMMENT(
        "/\\*\\*",
        "\\*/",
        {
          relevance: 0,
          contains: [
            {
              // eat up @'s in emails to prevent them to be recognized as doctags
              begin: /\w+@/,
              relevance: 0
            },
            {
              className: "doctag",
              begin: "@[A-Za-z]+"
            }
          ]
        }
      ),
      // relevance boost
      {
        begin: /import java\.[a-z]+\./,
        keywords: "import",
        relevance: 2
      },
      e.C_LINE_COMMENT_MODE,
      e.C_BLOCK_COMMENT_MODE,
      {
        begin: /"""/,
        end: /"""/,
        className: "string",
        contains: [e.BACKSLASH_ESCAPE]
      },
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE,
      {
        match: [
          /\b(?:class|interface|enum|extends|implements|new)/,
          /\s+/,
          t
        ],
        className: {
          1: "keyword",
          3: "title.class"
        }
      },
      {
        // Exceptions for hyphenated keywords
        match: /non-sealed/,
        scope: "keyword"
      },
      {
        begin: [
          n.concat(/(?!else)/, t),
          /\s+/,
          t,
          /\s+/,
          /=(?!=)/
        ],
        className: {
          1: "type",
          3: "variable",
          5: "operator"
        }
      },
      {
        begin: [
          /record/,
          /\s+/,
          t
        ],
        className: {
          1: "keyword",
          3: "title.class"
        },
        contains: [
          c,
          e.C_LINE_COMMENT_MODE,
          e.C_BLOCK_COMMENT_MODE
        ]
      },
      {
        // Expression keywords prevent 'keyword Name(...)' from being
        // recognized as a function definition
        beginKeywords: "new throw return else",
        relevance: 0
      },
      {
        begin: [
          "(?:" + r + "\\s+)",
          e.UNDERSCORE_IDENT_RE,
          /\s*(?=\()/
        ],
        className: { 2: "title.function" },
        keywords: s,
        contains: [
          {
            className: "params",
            begin: /\(/,
            end: /\)/,
            keywords: s,
            relevance: 0,
            contains: [
              u,
              e.APOS_STRING_MODE,
              e.QUOTE_STRING_MODE,
              qf,
              e.C_BLOCK_COMMENT_MODE
            ]
          },
          e.C_LINE_COMMENT_MODE,
          e.C_BLOCK_COMMENT_MODE
        ]
      },
      qf,
      u
    ]
  };
}
const Yf = "[A-Za-z$_][0-9A-Za-z$_]*", NS = [
  "as",
  // for exports
  "in",
  "of",
  "if",
  "for",
  "while",
  "finally",
  "var",
  "new",
  "function",
  "do",
  "return",
  "void",
  "else",
  "break",
  "catch",
  "instanceof",
  "with",
  "throw",
  "case",
  "default",
  "try",
  "switch",
  "continue",
  "typeof",
  "delete",
  "let",
  "yield",
  "const",
  "class",
  // JS handles these with a special rule
  // "get",
  // "set",
  "debugger",
  "async",
  "await",
  "static",
  "import",
  "from",
  "export",
  "extends",
  // It's reached stage 3, which is "recommended for implementation":
  "using"
], AS = [
  "true",
  "false",
  "null",
  "undefined",
  "NaN",
  "Infinity"
], Dg = [
  // Fundamental objects
  "Object",
  "Function",
  "Boolean",
  "Symbol",
  // numbers and dates
  "Math",
  "Date",
  "Number",
  "BigInt",
  // text
  "String",
  "RegExp",
  // Indexed collections
  "Array",
  "Float32Array",
  "Float64Array",
  "Int8Array",
  "Uint8Array",
  "Uint8ClampedArray",
  "Int16Array",
  "Int32Array",
  "Uint16Array",
  "Uint32Array",
  "BigInt64Array",
  "BigUint64Array",
  // Keyed collections
  "Set",
  "Map",
  "WeakSet",
  "WeakMap",
  // Structured data
  "ArrayBuffer",
  "SharedArrayBuffer",
  "Atomics",
  "DataView",
  "JSON",
  // Control abstraction objects
  "Promise",
  "Generator",
  "GeneratorFunction",
  "AsyncFunction",
  // Reflection
  "Reflect",
  "Proxy",
  // Internationalization
  "Intl",
  // WebAssembly
  "WebAssembly"
], zg = [
  "Error",
  "EvalError",
  "InternalError",
  "RangeError",
  "ReferenceError",
  "SyntaxError",
  "TypeError",
  "URIError"
], Fg = [
  "setInterval",
  "setTimeout",
  "clearInterval",
  "clearTimeout",
  "require",
  "exports",
  "eval",
  "isFinite",
  "isNaN",
  "parseFloat",
  "parseInt",
  "decodeURI",
  "decodeURIComponent",
  "encodeURI",
  "encodeURIComponent",
  "escape",
  "unescape"
], IS = [
  "arguments",
  "this",
  "super",
  "console",
  "window",
  "document",
  "localStorage",
  "sessionStorage",
  "module",
  "global"
  // Node.js
], RS = [].concat(
  Fg,
  Dg,
  zg
);
function OS(e) {
  const n = e.regex, t = (C, { after: L }) => {
    const k = "</" + C[0].slice(1);
    return C.input.indexOf(k, L) !== -1;
  }, r = Yf, i = {
    begin: "<>",
    end: "</>"
  }, l = /<[A-Za-z0-9\\._:-]+\s*\/>/, o = {
    begin: /<[A-Za-z0-9\\._:-]+/,
    end: /\/[A-Za-z0-9\\._:-]+>|\/>/,
    /**
     * @param {RegExpMatchArray} match
     * @param {CallbackResponse} response
     */
    isTrulyOpeningTag: (C, L) => {
      const k = C[0].length + C.index, H = C.input[k];
      if (
        // HTML should not include another raw `<` inside a tag
        // nested type?
        // `<Array<Array<number>>`, etc.
        H === "<" || // the , gives away that this is not HTML
        // `<T, A extends keyof T, V>`
        H === ","
      ) {
        L.ignoreMatch();
        return;
      }
      H === ">" && (t(C, { after: k }) || L.ignoreMatch());
      let K;
      const w = C.input.substring(k);
      if (K = w.match(/^\s*=/)) {
        L.ignoreMatch();
        return;
      }
      if ((K = w.match(/^\s+extends\s+/)) && K.index === 0) {
        L.ignoreMatch();
        return;
      }
    }
  }, a = {
    $pattern: Yf,
    keyword: NS,
    literal: AS,
    built_in: RS,
    "variable.language": IS
  }, s = "[0-9](_?[0-9])*", u = `\\.(${s})`, c = "0|[1-9](_?[0-9])*|0[0-7]*[89][0-9]*", f = {
    className: "number",
    variants: [
      // DecimalLiteral
      { begin: `(\\b(${c})((${u})|\\.)?|(${u}))[eE][+-]?(${s})\\b` },
      { begin: `\\b(${c})\\b((${u})\\b|\\.)?|(${u})\\b` },
      // DecimalBigIntegerLiteral
      { begin: "\\b(0|[1-9](_?[0-9])*)n\\b" },
      // NonDecimalIntegerLiteral
      { begin: "\\b0[xX][0-9a-fA-F](_?[0-9a-fA-F])*n?\\b" },
      { begin: "\\b0[bB][0-1](_?[0-1])*n?\\b" },
      { begin: "\\b0[oO][0-7](_?[0-7])*n?\\b" },
      // LegacyOctalIntegerLiteral (does not include underscore separators)
      // https://tc39.es/ecma262/#sec-additional-syntax-numeric-literals
      { begin: "\\b0[0-7]+n?\\b" }
    ],
    relevance: 0
  }, d = {
    className: "subst",
    begin: "\\$\\{",
    end: "\\}",
    keywords: a,
    contains: []
    // defined later
  }, p = {
    begin: ".?html`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "xml"
    }
  }, g = {
    begin: ".?css`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "css"
    }
  }, v = {
    begin: ".?gql`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "graphql"
    }
  }, b = {
    className: "string",
    begin: "`",
    end: "`",
    contains: [
      e.BACKSLASH_ESCAPE,
      d
    ]
  }, m = {
    className: "comment",
    variants: [
      e.COMMENT(
        /\/\*\*(?!\/)/,
        "\\*/",
        {
          relevance: 0,
          contains: [
            {
              begin: "(?=@[A-Za-z]+)",
              relevance: 0,
              contains: [
                {
                  className: "doctag",
                  begin: "@[A-Za-z]+"
                },
                {
                  className: "type",
                  begin: "\\{",
                  end: "\\}",
                  excludeEnd: !0,
                  excludeBegin: !0,
                  relevance: 0
                },
                {
                  className: "variable",
                  begin: r + "(?=\\s*(-)|$)",
                  endsParent: !0,
                  relevance: 0
                },
                // eat spaces (not newlines) so we can find
                // types or variables
                {
                  begin: /(?=[^\n])\s/,
                  relevance: 0
                }
              ]
            }
          ]
        }
      ),
      e.C_BLOCK_COMMENT_MODE,
      e.C_LINE_COMMENT_MODE
    ]
  }, y = [
    e.APOS_STRING_MODE,
    e.QUOTE_STRING_MODE,
    p,
    g,
    v,
    b,
    // Skip numbers when they are part of a variable name
    { match: /\$\d+/ },
    f
    // This is intentional:
    // See https://github.com/highlightjs/highlight.js/issues/3288
    // hljs.REGEXP_MODE
  ];
  d.contains = y.concat({
    // we need to pair up {} inside our subst to prevent
    // it from ending too early by matching another }
    begin: /\{/,
    end: /\}/,
    keywords: a,
    contains: [
      "self"
    ].concat(y)
  });
  const S = [].concat(m, d.contains), T = S.concat([
    // eat recursive parens in sub expressions
    {
      begin: /(\s*)\(/,
      end: /\)/,
      keywords: a,
      contains: ["self"].concat(S)
    }
  ]), x = {
    className: "params",
    // convert this to negative lookbehind in v12
    begin: /(\s*)\(/,
    // to match the parms with
    end: /\)/,
    excludeBegin: !0,
    excludeEnd: !0,
    keywords: a,
    contains: T
  }, I = {
    variants: [
      // class Car extends vehicle
      {
        match: [
          /class/,
          /\s+/,
          r,
          /\s+/,
          /extends/,
          /\s+/,
          n.concat(r, "(", n.concat(/\./, r), ")*")
        ],
        scope: {
          1: "keyword",
          3: "title.class",
          5: "keyword",
          7: "title.class.inherited"
        }
      },
      // class Car
      {
        match: [
          /class/,
          /\s+/,
          r
        ],
        scope: {
          1: "keyword",
          3: "title.class"
        }
      }
    ]
  }, R = {
    relevance: 0,
    match: n.either(
      // Hard coded exceptions
      /\bJSON/,
      // Float32Array, OutT
      /\b[A-Z][a-z]+([A-Z][a-z]*|\d)*/,
      // CSSFactory, CSSFactoryT
      /\b[A-Z]{2,}([A-Z][a-z]+|\d)+([A-Z][a-z]*)*/,
      // FPs, FPsT
      /\b[A-Z]{2,}[a-z]+([A-Z][a-z]+|\d)*([A-Z][a-z]*)*/
      // P
      // single letters are not highlighted
      // BLAH
      // this will be flagged as a UPPER_CASE_CONSTANT instead
    ),
    className: "title.class",
    keywords: {
      _: [
        // se we still get relevance credit for JS library classes
        ...Dg,
        ...zg
      ]
    }
  }, j = {
    label: "use_strict",
    className: "meta",
    relevance: 10,
    begin: /^\s*['"]use (strict|asm)['"]/
  }, _ = {
    variants: [
      {
        match: [
          /function/,
          /\s+/,
          r,
          /(?=\s*\()/
        ]
      },
      // anonymous function
      {
        match: [
          /function/,
          /\s*(?=\()/
        ]
      }
    ],
    className: {
      1: "keyword",
      3: "title.function"
    },
    label: "func.def",
    contains: [x],
    illegal: /%/
  }, P = {
    relevance: 0,
    match: /\b[A-Z][A-Z_0-9]+\b/,
    className: "variable.constant"
  };
  function U(C) {
    return n.concat("(?!", C.join("|"), ")");
  }
  const q = {
    match: n.concat(
      /\b/,
      U([
        ...Fg,
        "super",
        "import",
        "await"
      ].map((C) => `${C}\\s*\\(`)),
      r,
      n.lookahead(/\s*\(/)
    ),
    className: "title.function",
    relevance: 0
  }, Z = {
    begin: n.concat(/\./, n.lookahead(
      n.concat(r, /(?![0-9A-Za-z$_(])/)
    )),
    end: r,
    excludeBegin: !0,
    keywords: "prototype",
    className: "property",
    relevance: 0
  }, Q = {
    match: [
      /get|set/,
      /\s+/,
      r,
      /(?=\()/
    ],
    className: {
      1: "keyword",
      3: "title.function"
    },
    contains: [
      {
        // eat to avoid empty params
        begin: /\(\)/
      },
      x
    ]
  }, A = "(\\([^()]*(\\([^()]*(\\([^()]*\\)[^()]*)*\\)[^()]*)*\\)|" + e.UNDERSCORE_IDENT_RE + ")\\s*=>", D = {
    match: [
      /const|var|let/,
      /\s+/,
      r,
      /\s*/,
      /=\s*/,
      /(async\s*)?/,
      // async is optional
      n.lookahead(A)
    ],
    keywords: "async",
    className: {
      1: "keyword",
      3: "title.function"
    },
    contains: [
      x
    ]
  };
  return {
    name: "JavaScript",
    aliases: ["js", "jsx", "mjs", "cjs"],
    keywords: a,
    // this will be extended by TypeScript
    exports: { PARAMS_CONTAINS: T, CLASS_REFERENCE: R },
    illegal: /#(?![$_A-Za-z])/,
    contains: [
      e.SHEBANG({
        label: "shebang",
        binary: "node",
        relevance: 5
      }),
      j,
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE,
      p,
      g,
      v,
      b,
      m,
      // Skip numbers when they are part of a variable name
      { match: /\$\d+/ },
      f,
      R,
      {
        scope: "attr",
        match: r + n.lookahead(":"),
        relevance: 0
      },
      D,
      {
        // "value" container
        begin: "(" + e.RE_STARTERS_RE + "|\\b(case|return|throw)\\b)\\s*",
        keywords: "return throw case",
        relevance: 0,
        contains: [
          m,
          e.REGEXP_MODE,
          {
            className: "function",
            // we have to count the parens to make sure we actually have the
            // correct bounding ( ) before the =>.  There could be any number of
            // sub-expressions inside also surrounded by parens.
            begin: A,
            returnBegin: !0,
            end: "\\s*=>",
            contains: [
              {
                className: "params",
                variants: [
                  {
                    begin: e.UNDERSCORE_IDENT_RE,
                    relevance: 0
                  },
                  {
                    className: null,
                    begin: /\(\s*\)/,
                    skip: !0
                  },
                  {
                    begin: /(\s*)\(/,
                    end: /\)/,
                    excludeBegin: !0,
                    excludeEnd: !0,
                    keywords: a,
                    contains: T
                  }
                ]
              }
            ]
          },
          {
            // could be a comma delimited list of params to a function call
            begin: /,/,
            relevance: 0
          },
          {
            match: /\s+/,
            relevance: 0
          },
          {
            // JSX
            variants: [
              { begin: i.begin, end: i.end },
              { match: l },
              {
                begin: o.begin,
                // we carefully check the opening tag to see if it truly
                // is a tag and not a false positive
                "on:begin": o.isTrulyOpeningTag,
                end: o.end
              }
            ],
            subLanguage: "xml",
            contains: [
              {
                begin: o.begin,
                end: o.end,
                skip: !0,
                contains: ["self"]
              }
            ]
          }
        ]
      },
      _,
      {
        // prevent this from getting swallowed up by function
        // since they appear "function like"
        beginKeywords: "while if switch catch for"
      },
      {
        // we have to count the parens to make sure we actually have the correct
        // bounding ( ).  There could be any number of sub-expressions inside
        // also surrounded by parens.
        begin: "\\b(?!function)" + e.UNDERSCORE_IDENT_RE + "\\([^()]*(\\([^()]*(\\([^()]*\\)[^()]*)*\\)[^()]*)*\\)\\s*\\{",
        // end parens
        returnBegin: !0,
        label: "func.def",
        contains: [
          x,
          e.inherit(e.TITLE_MODE, { begin: r, className: "title.function" })
        ]
      },
      // catch ... so it won't trigger the property rule below
      {
        match: /\.\.\./,
        relevance: 0
      },
      Z,
      // hack: prevents detection of keywords in some circumstances
      // .keyword()
      // $keyword = x
      {
        match: "\\$" + r,
        relevance: 0
      },
      {
        match: [/\bconstructor(?=\s*\()/],
        className: { 1: "title.function" },
        contains: [x]
      },
      q,
      P,
      I,
      Q,
      {
        match: /\$[(.]/
        // relevance booster for a pattern common to JS libs: `$(something)` and `$.something`
      }
    ]
  };
}
const LS = "([-+]?)(\\b0[xX][a-fA-F0-9]+|(\\b\\d+(\\.\\d*)?|\\.\\d+)([eE][-+]?\\d+)?)|NaN|[-+]?Infinity", MS = {
  scope: "number",
  match: LS,
  relevance: 0
};
function PS(e) {
  const n = {
    className: "attr",
    begin: /(("(\\.|[^\\"\r\n])*")|('(\\.|[^\\'\r\n])*'))(?=\s*:)/,
    relevance: 1.01
  }, t = {
    match: /[{}[\],:]/,
    className: "punctuation",
    relevance: 0
  }, r = [
    "true",
    "false",
    "null"
  ], i = {
    scope: "literal",
    beginKeywords: r.join(" ")
  };
  return {
    name: "JSON",
    aliases: ["jsonc", "json5"],
    keywords: {
      literal: r
    },
    contains: [
      n,
      t,
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE,
      i,
      MS,
      e.C_LINE_COMMENT_MODE,
      e.C_BLOCK_COMMENT_MODE
    ],
    illegal: "\\S"
  };
}
function DS(e) {
  const n = e.regex, t = {
    begin: /<\/?[A-Za-z_]/,
    end: ">",
    subLanguage: "xml",
    relevance: 0
  }, r = {
    begin: "^[-\\*]{3,}",
    end: "$"
  }, i = {
    className: "code",
    variants: [
      // TODO: fix to allow these to work with sublanguage also
      { begin: "(`{3,})[^`](.|\\n)*?\\1`*[ ]*" },
      { begin: "(~{3,})[^~](.|\\n)*?\\1~*[ ]*" },
      // needed to allow markdown as a sublanguage to work
      {
        begin: "```",
        end: "```+[ ]*$"
      },
      {
        begin: "~~~",
        end: "~~~+[ ]*$"
      },
      { begin: "`.+?`" },
      {
        begin: "(?=^( {4}|\\t))",
        // use contains to gobble up multiple lines to allow the block to be whatever size
        // but only have a single open/close tag vs one per line
        contains: [
          {
            begin: "^( {4}|\\t)",
            end: "(\\n)$"
          }
        ],
        relevance: 0
      }
    ]
  }, l = {
    className: "bullet",
    begin: "^[ 	]*([*+-]|(\\d+\\.))(?=\\s+)",
    end: "\\s+",
    excludeEnd: !0
  }, o = {
    begin: /^\[[^\n]+\]:/,
    returnBegin: !0,
    contains: [
      {
        className: "symbol",
        begin: /\[/,
        end: /\]/,
        excludeBegin: !0,
        excludeEnd: !0
      },
      {
        className: "link",
        begin: /:\s*/,
        end: /$/,
        excludeBegin: !0
      }
    ]
  }, a = /[A-Za-z][A-Za-z0-9+.-]*/, s = {
    variants: [
      // too much like nested array access in so many languages
      // to have any real relevance
      {
        begin: /\[.+?\]\[.*?\]/,
        relevance: 0
      },
      // popular internet URLs
      {
        begin: /\[.+?\]\(((data|javascript|mailto):|(?:http|ftp)s?:\/\/).*?\)/,
        relevance: 2
      },
      {
        begin: n.concat(/\[.+?\]\(/, a, /:\/\/.*?\)/),
        relevance: 2
      },
      // relative urls
      {
        begin: /\[.+?\]\([./?&#].*?\)/,
        relevance: 1
      },
      // whatever else, lower relevance (might not be a link at all)
      {
        begin: /\[.*?\]\(.*?\)/,
        relevance: 0
      }
    ],
    returnBegin: !0,
    contains: [
      {
        // empty strings for alt or link text
        match: /\[(?=\])/
      },
      {
        className: "string",
        relevance: 0,
        begin: "\\[",
        end: "\\]",
        excludeBegin: !0,
        returnEnd: !0
      },
      {
        className: "link",
        relevance: 0,
        begin: "\\]\\(",
        end: "\\)",
        excludeBegin: !0,
        excludeEnd: !0
      },
      {
        className: "symbol",
        relevance: 0,
        begin: "\\]\\[",
        end: "\\]",
        excludeBegin: !0,
        excludeEnd: !0
      }
    ]
  }, u = {
    className: "strong",
    contains: [],
    // defined later
    variants: [
      {
        begin: /_{2}(?!\s)/,
        end: /_{2}/
      },
      {
        begin: /\*{2}(?!\s)/,
        end: /\*{2}/
      }
    ]
  }, c = {
    className: "emphasis",
    contains: [],
    // defined later
    variants: [
      {
        begin: /\*(?![*\s])/,
        end: /\*/
      },
      {
        begin: /_(?![_\s])/,
        end: /_/,
        relevance: 0
      }
    ]
  }, f = e.inherit(u, { contains: [] }), d = e.inherit(c, { contains: [] });
  u.contains.push(d), c.contains.push(f);
  let p = [
    t,
    s
  ];
  return [
    u,
    c,
    f,
    d
  ].forEach((h) => {
    h.contains = h.contains.concat(p);
  }), p = p.concat(u, c), {
    name: "Markdown",
    aliases: [
      "md",
      "mkdown",
      "mkd"
    ],
    contains: [
      {
        className: "section",
        variants: [
          {
            begin: "^#{1,6}",
            end: "$",
            contains: p
          },
          {
            begin: "(?=^.+?\\n[=-]{2,}$)",
            contains: [
              { begin: "^[=-]*$" },
              {
                begin: "^",
                end: "\\n",
                contains: p
              }
            ]
          }
        ]
      },
      t,
      l,
      u,
      c,
      {
        className: "quote",
        begin: "^>\\s+",
        contains: p,
        end: "$"
      },
      i,
      r,
      s,
      o,
      {
        //https://spec.commonmark.org/0.31.2/#entity-references
        scope: "literal",
        match: /&([a-zA-Z0-9]+|#[0-9]{1,7}|#[Xx][0-9a-fA-F]{1,6});/
      }
    ]
  };
}
function zS(e) {
  const n = e.regex, t = new RegExp("[\\p{XID_Start}_]\\p{XID_Continue}*", "u"), r = [
    "and",
    "as",
    "assert",
    "async",
    "await",
    "break",
    "case",
    "class",
    "continue",
    "def",
    "del",
    "elif",
    "else",
    "except",
    "finally",
    "for",
    "from",
    "global",
    "if",
    "import",
    "in",
    "is",
    "lambda",
    "match",
    "nonlocal|10",
    "not",
    "or",
    "pass",
    "raise",
    "return",
    "try",
    "while",
    "with",
    "yield"
  ], a = {
    $pattern: /[A-Za-z]\w+|__\w+__/,
    keyword: r,
    built_in: [
      "__import__",
      "abs",
      "all",
      "any",
      "ascii",
      "bin",
      "bool",
      "breakpoint",
      "bytearray",
      "bytes",
      "callable",
      "chr",
      "classmethod",
      "compile",
      "complex",
      "delattr",
      "dict",
      "dir",
      "divmod",
      "enumerate",
      "eval",
      "exec",
      "filter",
      "float",
      "format",
      "frozenset",
      "getattr",
      "globals",
      "hasattr",
      "hash",
      "help",
      "hex",
      "id",
      "input",
      "int",
      "isinstance",
      "issubclass",
      "iter",
      "len",
      "list",
      "locals",
      "map",
      "max",
      "memoryview",
      "min",
      "next",
      "object",
      "oct",
      "open",
      "ord",
      "pow",
      "print",
      "property",
      "range",
      "repr",
      "reversed",
      "round",
      "set",
      "setattr",
      "slice",
      "sorted",
      "staticmethod",
      "str",
      "sum",
      "super",
      "tuple",
      "type",
      "vars",
      "zip"
    ],
    literal: [
      "__debug__",
      "Ellipsis",
      "False",
      "None",
      "NotImplemented",
      "True"
    ],
    type: [
      "Any",
      "Callable",
      "Coroutine",
      "Dict",
      "List",
      "Literal",
      "Generic",
      "Optional",
      "Sequence",
      "Set",
      "Tuple",
      "Type",
      "Union"
    ]
  }, s = {
    className: "meta",
    begin: /^(>>>|\.\.\.) /
  }, u = {
    className: "subst",
    begin: /\{/,
    end: /\}/,
    keywords: a,
    illegal: /#/
  }, c = {
    begin: /\{\{/,
    relevance: 0
  }, f = {
    className: "string",
    contains: [e.BACKSLASH_ESCAPE],
    variants: [
      {
        begin: /([uU]|[bB]|[rR]|[bB][rR]|[rR][bB])?'''/,
        end: /'''/,
        contains: [
          e.BACKSLASH_ESCAPE,
          s
        ],
        relevance: 10
      },
      {
        begin: /([uU]|[bB]|[rR]|[bB][rR]|[rR][bB])?"""/,
        end: /"""/,
        contains: [
          e.BACKSLASH_ESCAPE,
          s
        ],
        relevance: 10
      },
      {
        begin: /([fF][rR]|[rR][fF]|[fF])'''/,
        end: /'''/,
        contains: [
          e.BACKSLASH_ESCAPE,
          s,
          c,
          u
        ]
      },
      {
        begin: /([fF][rR]|[rR][fF]|[fF])"""/,
        end: /"""/,
        contains: [
          e.BACKSLASH_ESCAPE,
          s,
          c,
          u
        ]
      },
      {
        begin: /([uU]|[rR])'/,
        end: /'/,
        relevance: 10
      },
      {
        begin: /([uU]|[rR])"/,
        end: /"/,
        relevance: 10
      },
      {
        begin: /([bB]|[bB][rR]|[rR][bB])'/,
        end: /'/
      },
      {
        begin: /([bB]|[bB][rR]|[rR][bB])"/,
        end: /"/
      },
      {
        begin: /([fF][rR]|[rR][fF]|[fF])'/,
        end: /'/,
        contains: [
          e.BACKSLASH_ESCAPE,
          c,
          u
        ]
      },
      {
        begin: /([fF][rR]|[rR][fF]|[fF])"/,
        end: /"/,
        contains: [
          e.BACKSLASH_ESCAPE,
          c,
          u
        ]
      },
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE
    ]
  }, d = "[0-9](_?[0-9])*", p = `(\\b(${d}))?\\.(${d})|\\b(${d})\\.`, g = `\\b|${r.join("|")}`, v = {
    className: "number",
    relevance: 0,
    variants: [
      // exponentfloat, pointfloat
      // https://docs.python.org/3.9/reference/lexical_analysis.html#floating-point-literals
      // optionally imaginary
      // https://docs.python.org/3.9/reference/lexical_analysis.html#imaginary-literals
      // Note: no leading \b because floats can start with a decimal point
      // and we don't want to mishandle e.g. `fn(.5)`,
      // no trailing \b for pointfloat because it can end with a decimal point
      // and we don't want to mishandle e.g. `0..hex()`; this should be safe
      // because both MUST contain a decimal point and so cannot be confused with
      // the interior part of an identifier
      {
        begin: `(\\b(${d})|(${p}))[eE][+-]?(${d})[jJ]?(?=${g})`
      },
      {
        begin: `(${p})[jJ]?`
      },
      // decinteger, bininteger, octinteger, hexinteger
      // https://docs.python.org/3.9/reference/lexical_analysis.html#integer-literals
      // optionally "long" in Python 2
      // https://docs.python.org/2.7/reference/lexical_analysis.html#integer-and-long-integer-literals
      // decinteger is optionally imaginary
      // https://docs.python.org/3.9/reference/lexical_analysis.html#imaginary-literals
      {
        begin: `\\b([1-9](_?[0-9])*|0+(_?0)*)[lLjJ]?(?=${g})`
      },
      {
        begin: `\\b0[bB](_?[01])+[lL]?(?=${g})`
      },
      {
        begin: `\\b0[oO](_?[0-7])+[lL]?(?=${g})`
      },
      {
        begin: `\\b0[xX](_?[0-9a-fA-F])+[lL]?(?=${g})`
      },
      // imagnumber (digitpart-based)
      // https://docs.python.org/3.9/reference/lexical_analysis.html#imaginary-literals
      {
        begin: `\\b(${d})[jJ](?=${g})`
      }
    ]
  }, b = {
    className: "comment",
    begin: n.lookahead(/# type:/),
    end: /$/,
    keywords: a,
    contains: [
      {
        // prevent keywords from coloring `type`
        begin: /# type:/
      },
      // comment within a datatype comment includes no keywords
      {
        begin: /#/,
        end: /\b\B/,
        endsWithParent: !0
      }
    ]
  }, h = {
    className: "params",
    variants: [
      // Exclude params in functions without params
      {
        className: "",
        begin: /\(\s*\)/,
        skip: !0
      },
      {
        begin: /\(/,
        end: /\)/,
        excludeBegin: !0,
        excludeEnd: !0,
        keywords: a,
        contains: [
          "self",
          s,
          v,
          f,
          e.HASH_COMMENT_MODE
        ]
      }
    ]
  };
  return u.contains = [
    f,
    v,
    s
  ], {
    name: "Python",
    aliases: [
      "py",
      "gyp",
      "ipython"
    ],
    unicodeRegex: !0,
    keywords: a,
    illegal: /(<\/|\?)|=>/,
    contains: [
      s,
      v,
      {
        // very common convention
        scope: "variable.language",
        match: /\bself\b/
      },
      {
        // eat "if" prior to string so that it won't accidentally be
        // labeled as an f-string
        beginKeywords: "if",
        relevance: 0
      },
      { match: /\bor\b/, scope: "keyword" },
      f,
      b,
      e.HASH_COMMENT_MODE,
      {
        match: [
          /\bdef/,
          /\s+/,
          t
        ],
        scope: {
          1: "keyword",
          3: "title.function"
        },
        contains: [h]
      },
      {
        variants: [
          {
            match: [
              /\bclass/,
              /\s+/,
              t,
              /\s*/,
              /\(\s*/,
              t,
              /\s*\)/
            ]
          },
          {
            match: [
              /\bclass/,
              /\s+/,
              t
            ]
          }
        ],
        scope: {
          1: "keyword",
          3: "title.class",
          6: "title.class.inherited"
        }
      },
      {
        className: "meta",
        begin: /^[\t ]*@/,
        end: /(?=#)|$/,
        contains: [
          v,
          h,
          f
        ]
      }
    ]
  };
}
function FS(e) {
  const n = e.regex, t = /(r#)?/, r = n.concat(t, e.UNDERSCORE_IDENT_RE), i = n.concat(t, e.IDENT_RE), l = {
    className: "title.function.invoke",
    relevance: 0,
    begin: n.concat(
      /\b/,
      /(?!let|for|while|if|else|match\b)/,
      i,
      n.lookahead(/\s*\(/)
    )
  }, o = "([ui](8|16|32|64|128|size)|f(32|64))?", a = [
    "abstract",
    "as",
    "async",
    "await",
    "become",
    "box",
    "break",
    "const",
    "continue",
    "crate",
    "do",
    "dyn",
    "else",
    "enum",
    "extern",
    "false",
    "final",
    "fn",
    "for",
    "if",
    "impl",
    "in",
    "let",
    "loop",
    "macro",
    "match",
    "mod",
    "move",
    "mut",
    "override",
    "priv",
    "pub",
    "ref",
    "return",
    "self",
    "Self",
    "static",
    "struct",
    "super",
    "trait",
    "true",
    "try",
    "type",
    "typeof",
    "union",
    "unsafe",
    "unsized",
    "use",
    "virtual",
    "where",
    "while",
    "yield"
  ], s = [
    "true",
    "false",
    "Some",
    "None",
    "Ok",
    "Err"
  ], u = [
    // functions
    "drop ",
    // traits
    "Copy",
    "Send",
    "Sized",
    "Sync",
    "Drop",
    "Fn",
    "FnMut",
    "FnOnce",
    "ToOwned",
    "Clone",
    "Debug",
    "PartialEq",
    "PartialOrd",
    "Eq",
    "Ord",
    "AsRef",
    "AsMut",
    "Into",
    "From",
    "Default",
    "Iterator",
    "Extend",
    "IntoIterator",
    "DoubleEndedIterator",
    "ExactSizeIterator",
    "SliceConcatExt",
    "ToString",
    // macros
    "assert!",
    "assert_eq!",
    "bitflags!",
    "bytes!",
    "cfg!",
    "col!",
    "concat!",
    "concat_idents!",
    "debug_assert!",
    "debug_assert_eq!",
    "env!",
    "eprintln!",
    "panic!",
    "file!",
    "format!",
    "format_args!",
    "include_bytes!",
    "include_str!",
    "line!",
    "local_data_key!",
    "module_path!",
    "option_env!",
    "print!",
    "println!",
    "select!",
    "stringify!",
    "try!",
    "unimplemented!",
    "unreachable!",
    "vec!",
    "write!",
    "writeln!",
    "macro_rules!",
    "assert_ne!",
    "debug_assert_ne!"
  ], c = [
    "i8",
    "i16",
    "i32",
    "i64",
    "i128",
    "isize",
    "u8",
    "u16",
    "u32",
    "u64",
    "u128",
    "usize",
    "f32",
    "f64",
    "str",
    "char",
    "bool",
    "Box",
    "Option",
    "Result",
    "String",
    "Vec"
  ];
  return {
    name: "Rust",
    aliases: ["rs"],
    keywords: {
      $pattern: e.IDENT_RE + "!?",
      type: c,
      keyword: a,
      literal: s,
      built_in: u
    },
    illegal: "</",
    contains: [
      e.C_LINE_COMMENT_MODE,
      e.COMMENT("/\\*", "\\*/", { contains: ["self"] }),
      e.inherit(e.QUOTE_STRING_MODE, {
        begin: /b?"/,
        illegal: null
      }),
      {
        className: "symbol",
        // negative lookahead to avoid matching `'`
        begin: /'[a-zA-Z_][a-zA-Z0-9_]*(?!')/
      },
      {
        scope: "string",
        variants: [
          { begin: /b?r(#*)"(.|\n)*?"\1(?!#)/ },
          {
            begin: /b?'/,
            end: /'/,
            contains: [
              {
                scope: "char.escape",
                match: /\\('|\w|x\w{2}|u\w{4}|U\w{8})/
              }
            ]
          }
        ]
      },
      {
        className: "number",
        variants: [
          { begin: "\\b0b([01_]+)" + o },
          { begin: "\\b0o([0-7_]+)" + o },
          { begin: "\\b0x([A-Fa-f0-9_]+)" + o },
          { begin: "\\b(\\d[\\d_]*(\\.[0-9_]+)?([eE][+-]?[0-9_]+)?)" + o }
        ],
        relevance: 0
      },
      {
        begin: [
          /fn/,
          /\s+/,
          r
        ],
        className: {
          1: "keyword",
          3: "title.function"
        }
      },
      {
        className: "meta",
        begin: "#!?\\[",
        end: "\\]",
        contains: [
          {
            className: "string",
            begin: /"/,
            end: /"/,
            contains: [
              e.BACKSLASH_ESCAPE
            ]
          }
        ]
      },
      {
        begin: [
          /let/,
          /\s+/,
          /(?:mut\s+)?/,
          r
        ],
        className: {
          1: "keyword",
          3: "keyword",
          4: "variable"
        }
      },
      // must come before impl/for rule later
      {
        begin: [
          /for/,
          /\s+/,
          r,
          /\s+/,
          /in/
        ],
        className: {
          1: "keyword",
          3: "variable",
          5: "keyword"
        }
      },
      {
        begin: [
          /type/,
          /\s+/,
          r
        ],
        className: {
          1: "keyword",
          3: "title.class"
        }
      },
      {
        begin: [
          /(?:trait|enum|struct|union|impl|for)/,
          /\s+/,
          r
        ],
        className: {
          1: "keyword",
          3: "title.class"
        }
      },
      {
        begin: e.IDENT_RE + "::",
        keywords: {
          keyword: "Self",
          built_in: u,
          type: c
        }
      },
      {
        className: "punctuation",
        begin: "->"
      },
      l
    ]
  };
}
function BS(e) {
  const n = e.regex, t = e.COMMENT("--", "$"), r = {
    scope: "string",
    variants: [
      {
        begin: /'/,
        end: /'/,
        contains: [{ match: /''/ }]
      }
    ]
  }, i = {
    begin: /"/,
    end: /"/,
    contains: [{ match: /""/ }]
  }, l = [
    "true",
    "false",
    // Not sure it's correct to call NULL literal, and clauses like IS [NOT] NULL look strange that way.
    // "null",
    "unknown"
  ], o = [
    "double precision",
    "large object",
    "with timezone",
    "without timezone"
  ], a = [
    "bigint",
    "binary",
    "blob",
    "boolean",
    "char",
    "character",
    "clob",
    "date",
    "dec",
    "decfloat",
    "decimal",
    "float",
    "int",
    "integer",
    "interval",
    "nchar",
    "nclob",
    "national",
    "numeric",
    "real",
    "row",
    "smallint",
    "time",
    "timestamp",
    "varchar",
    "varying",
    // modifier (character varying)
    "varbinary"
  ], s = [
    "add",
    "asc",
    "collation",
    "desc",
    "final",
    "first",
    "last",
    "view"
  ], u = [
    "abs",
    "acos",
    "all",
    "allocate",
    "alter",
    "and",
    "any",
    "are",
    "array",
    "array_agg",
    "array_max_cardinality",
    "as",
    "asensitive",
    "asin",
    "asymmetric",
    "at",
    "atan",
    "atomic",
    "authorization",
    "avg",
    "begin",
    "begin_frame",
    "begin_partition",
    "between",
    "bigint",
    "binary",
    "blob",
    "boolean",
    "both",
    "by",
    "call",
    "called",
    "cardinality",
    "cascaded",
    "case",
    "cast",
    "ceil",
    "ceiling",
    "char",
    "char_length",
    "character",
    "character_length",
    "check",
    "classifier",
    "clob",
    "close",
    "coalesce",
    "collate",
    "collect",
    "column",
    "commit",
    "condition",
    "connect",
    "constraint",
    "contains",
    "convert",
    "copy",
    "corr",
    "corresponding",
    "cos",
    "cosh",
    "count",
    "covar_pop",
    "covar_samp",
    "create",
    "cross",
    "cube",
    "cume_dist",
    "current",
    "current_catalog",
    "current_date",
    "current_default_transform_group",
    "current_path",
    "current_role",
    "current_row",
    "current_schema",
    "current_time",
    "current_timestamp",
    "current_path",
    "current_role",
    "current_transform_group_for_type",
    "current_user",
    "cursor",
    "cycle",
    "date",
    "day",
    "deallocate",
    "dec",
    "decimal",
    "decfloat",
    "declare",
    "default",
    "define",
    "delete",
    "dense_rank",
    "deref",
    "describe",
    "deterministic",
    "disconnect",
    "distinct",
    "double",
    "drop",
    "dynamic",
    "each",
    "element",
    "else",
    "empty",
    "end",
    "end_frame",
    "end_partition",
    "end-exec",
    "equals",
    "escape",
    "every",
    "except",
    "exec",
    "execute",
    "exists",
    "exp",
    "external",
    "extract",
    "false",
    "fetch",
    "filter",
    "first_value",
    "float",
    "floor",
    "for",
    "foreign",
    "frame_row",
    "free",
    "from",
    "full",
    "function",
    "fusion",
    "get",
    "global",
    "grant",
    "group",
    "grouping",
    "groups",
    "having",
    "hold",
    "hour",
    "identity",
    "in",
    "indicator",
    "initial",
    "inner",
    "inout",
    "insensitive",
    "insert",
    "int",
    "integer",
    "intersect",
    "intersection",
    "interval",
    "into",
    "is",
    "join",
    "json_array",
    "json_arrayagg",
    "json_exists",
    "json_object",
    "json_objectagg",
    "json_query",
    "json_table",
    "json_table_primitive",
    "json_value",
    "lag",
    "language",
    "large",
    "last_value",
    "lateral",
    "lead",
    "leading",
    "left",
    "like",
    "like_regex",
    "listagg",
    "ln",
    "local",
    "localtime",
    "localtimestamp",
    "log",
    "log10",
    "lower",
    "match",
    "match_number",
    "match_recognize",
    "matches",
    "max",
    "member",
    "merge",
    "method",
    "min",
    "minute",
    "mod",
    "modifies",
    "module",
    "month",
    "multiset",
    "national",
    "natural",
    "nchar",
    "nclob",
    "new",
    "no",
    "none",
    "normalize",
    "not",
    "nth_value",
    "ntile",
    "null",
    "nullif",
    "numeric",
    "octet_length",
    "occurrences_regex",
    "of",
    "offset",
    "old",
    "omit",
    "on",
    "one",
    "only",
    "open",
    "or",
    "order",
    "out",
    "outer",
    "over",
    "overlaps",
    "overlay",
    "parameter",
    "partition",
    "pattern",
    "per",
    "percent",
    "percent_rank",
    "percentile_cont",
    "percentile_disc",
    "period",
    "portion",
    "position",
    "position_regex",
    "power",
    "precedes",
    "precision",
    "prepare",
    "primary",
    "procedure",
    "ptf",
    "range",
    "rank",
    "reads",
    "real",
    "recursive",
    "ref",
    "references",
    "referencing",
    "regr_avgx",
    "regr_avgy",
    "regr_count",
    "regr_intercept",
    "regr_r2",
    "regr_slope",
    "regr_sxx",
    "regr_sxy",
    "regr_syy",
    "release",
    "result",
    "return",
    "returns",
    "revoke",
    "right",
    "rollback",
    "rollup",
    "row",
    "row_number",
    "rows",
    "running",
    "savepoint",
    "scope",
    "scroll",
    "search",
    "second",
    "seek",
    "select",
    "sensitive",
    "session_user",
    "set",
    "show",
    "similar",
    "sin",
    "sinh",
    "skip",
    "smallint",
    "some",
    "specific",
    "specifictype",
    "sql",
    "sqlexception",
    "sqlstate",
    "sqlwarning",
    "sqrt",
    "start",
    "static",
    "stddev_pop",
    "stddev_samp",
    "submultiset",
    "subset",
    "substring",
    "substring_regex",
    "succeeds",
    "sum",
    "symmetric",
    "system",
    "system_time",
    "system_user",
    "table",
    "tablesample",
    "tan",
    "tanh",
    "then",
    "time",
    "timestamp",
    "timezone_hour",
    "timezone_minute",
    "to",
    "trailing",
    "translate",
    "translate_regex",
    "translation",
    "treat",
    "trigger",
    "trim",
    "trim_array",
    "true",
    "truncate",
    "uescape",
    "union",
    "unique",
    "unknown",
    "unnest",
    "update",
    "upper",
    "user",
    "using",
    "value",
    "values",
    "value_of",
    "var_pop",
    "var_samp",
    "varbinary",
    "varchar",
    "varying",
    "versioning",
    "when",
    "whenever",
    "where",
    "width_bucket",
    "window",
    "with",
    "within",
    "without",
    "year"
  ], c = [
    "abs",
    "acos",
    "array_agg",
    "asin",
    "atan",
    "avg",
    "cast",
    "ceil",
    "ceiling",
    "coalesce",
    "corr",
    "cos",
    "cosh",
    "count",
    "covar_pop",
    "covar_samp",
    "cume_dist",
    "dense_rank",
    "deref",
    "element",
    "exp",
    "extract",
    "first_value",
    "floor",
    "json_array",
    "json_arrayagg",
    "json_exists",
    "json_object",
    "json_objectagg",
    "json_query",
    "json_table",
    "json_table_primitive",
    "json_value",
    "lag",
    "last_value",
    "lead",
    "listagg",
    "ln",
    "log",
    "log10",
    "lower",
    "max",
    "min",
    "mod",
    "nth_value",
    "ntile",
    "nullif",
    "percent_rank",
    "percentile_cont",
    "percentile_disc",
    "position",
    "position_regex",
    "power",
    "rank",
    "regr_avgx",
    "regr_avgy",
    "regr_count",
    "regr_intercept",
    "regr_r2",
    "regr_slope",
    "regr_sxx",
    "regr_sxy",
    "regr_syy",
    "row_number",
    "sin",
    "sinh",
    "sqrt",
    "stddev_pop",
    "stddev_samp",
    "substring",
    "substring_regex",
    "sum",
    "tan",
    "tanh",
    "translate",
    "translate_regex",
    "treat",
    "trim",
    "trim_array",
    "unnest",
    "upper",
    "value_of",
    "var_pop",
    "var_samp",
    "width_bucket"
  ], f = [
    "current_catalog",
    "current_date",
    "current_default_transform_group",
    "current_path",
    "current_role",
    "current_schema",
    "current_transform_group_for_type",
    "current_user",
    "session_user",
    "system_time",
    "system_user",
    "current_time",
    "localtime",
    "current_timestamp",
    "localtimestamp"
  ], d = [
    "create table",
    "insert into",
    "primary key",
    "foreign key",
    "not null",
    "alter table",
    "add constraint",
    "grouping sets",
    "on overflow",
    "character set",
    "respect nulls",
    "ignore nulls",
    "nulls first",
    "nulls last",
    "depth first",
    "breadth first"
  ], p = c, g = [
    ...u,
    ...s
  ].filter((T) => !c.includes(T)), v = {
    scope: "variable",
    match: /@[a-z0-9][a-z0-9_]*/
  }, b = {
    scope: "operator",
    match: /[-+*/=%^~]|&&?|\|\|?|!=?|<(?:=>?|<|>)?|>[>=]?/,
    relevance: 0
  }, h = {
    match: n.concat(/\b/, n.either(...p), /\s*\(/),
    relevance: 0,
    keywords: { built_in: p }
  };
  function m(T) {
    return n.concat(
      /\b/,
      n.either(...T.map((x) => x.replace(/\s+/, "\\s+"))),
      /\b/
    );
  }
  const y = {
    scope: "keyword",
    match: m(d),
    relevance: 0
  };
  function S(T, {
    exceptions: x,
    when: I
  } = {}) {
    const R = I;
    return x = x || [], T.map((j) => j.match(/\|\d+$/) || x.includes(j) ? j : R(j) ? `${j}|0` : j);
  }
  return {
    name: "SQL",
    case_insensitive: !0,
    // does not include {} or HTML tags `</`
    illegal: /[{}]|<\//,
    keywords: {
      $pattern: /\b[\w\.]+/,
      keyword: S(g, { when: (T) => T.length < 3 }),
      literal: l,
      type: a,
      built_in: f
    },
    contains: [
      {
        scope: "type",
        match: m(o)
      },
      y,
      h,
      v,
      r,
      i,
      e.C_NUMBER_MODE,
      e.C_BLOCK_COMMENT_MODE,
      t,
      b
    ]
  };
}
const ql = "[A-Za-z$_][0-9A-Za-z$_]*", Bg = [
  "as",
  // for exports
  "in",
  "of",
  "if",
  "for",
  "while",
  "finally",
  "var",
  "new",
  "function",
  "do",
  "return",
  "void",
  "else",
  "break",
  "catch",
  "instanceof",
  "with",
  "throw",
  "case",
  "default",
  "try",
  "switch",
  "continue",
  "typeof",
  "delete",
  "let",
  "yield",
  "const",
  "class",
  // JS handles these with a special rule
  // "get",
  // "set",
  "debugger",
  "async",
  "await",
  "static",
  "import",
  "from",
  "export",
  "extends",
  // It's reached stage 3, which is "recommended for implementation":
  "using"
], Ug = [
  "true",
  "false",
  "null",
  "undefined",
  "NaN",
  "Infinity"
], $g = [
  // Fundamental objects
  "Object",
  "Function",
  "Boolean",
  "Symbol",
  // numbers and dates
  "Math",
  "Date",
  "Number",
  "BigInt",
  // text
  "String",
  "RegExp",
  // Indexed collections
  "Array",
  "Float32Array",
  "Float64Array",
  "Int8Array",
  "Uint8Array",
  "Uint8ClampedArray",
  "Int16Array",
  "Int32Array",
  "Uint16Array",
  "Uint32Array",
  "BigInt64Array",
  "BigUint64Array",
  // Keyed collections
  "Set",
  "Map",
  "WeakSet",
  "WeakMap",
  // Structured data
  "ArrayBuffer",
  "SharedArrayBuffer",
  "Atomics",
  "DataView",
  "JSON",
  // Control abstraction objects
  "Promise",
  "Generator",
  "GeneratorFunction",
  "AsyncFunction",
  // Reflection
  "Reflect",
  "Proxy",
  // Internationalization
  "Intl",
  // WebAssembly
  "WebAssembly"
], jg = [
  "Error",
  "EvalError",
  "InternalError",
  "RangeError",
  "ReferenceError",
  "SyntaxError",
  "TypeError",
  "URIError"
], Hg = [
  "setInterval",
  "setTimeout",
  "clearInterval",
  "clearTimeout",
  "require",
  "exports",
  "eval",
  "isFinite",
  "isNaN",
  "parseFloat",
  "parseInt",
  "decodeURI",
  "decodeURIComponent",
  "encodeURI",
  "encodeURIComponent",
  "escape",
  "unescape"
], Vg = [
  "arguments",
  "this",
  "super",
  "console",
  "window",
  "document",
  "localStorage",
  "sessionStorage",
  "module",
  "global"
  // Node.js
], Wg = [].concat(
  Hg,
  $g,
  jg
);
function US(e) {
  const n = e.regex, t = (C, { after: L }) => {
    const k = "</" + C[0].slice(1);
    return C.input.indexOf(k, L) !== -1;
  }, r = ql, i = {
    begin: "<>",
    end: "</>"
  }, l = /<[A-Za-z0-9\\._:-]+\s*\/>/, o = {
    begin: /<[A-Za-z0-9\\._:-]+/,
    end: /\/[A-Za-z0-9\\._:-]+>|\/>/,
    /**
     * @param {RegExpMatchArray} match
     * @param {CallbackResponse} response
     */
    isTrulyOpeningTag: (C, L) => {
      const k = C[0].length + C.index, H = C.input[k];
      if (
        // HTML should not include another raw `<` inside a tag
        // nested type?
        // `<Array<Array<number>>`, etc.
        H === "<" || // the , gives away that this is not HTML
        // `<T, A extends keyof T, V>`
        H === ","
      ) {
        L.ignoreMatch();
        return;
      }
      H === ">" && (t(C, { after: k }) || L.ignoreMatch());
      let K;
      const w = C.input.substring(k);
      if (K = w.match(/^\s*=/)) {
        L.ignoreMatch();
        return;
      }
      if ((K = w.match(/^\s+extends\s+/)) && K.index === 0) {
        L.ignoreMatch();
        return;
      }
    }
  }, a = {
    $pattern: ql,
    keyword: Bg,
    literal: Ug,
    built_in: Wg,
    "variable.language": Vg
  }, s = "[0-9](_?[0-9])*", u = `\\.(${s})`, c = "0|[1-9](_?[0-9])*|0[0-7]*[89][0-9]*", f = {
    className: "number",
    variants: [
      // DecimalLiteral
      { begin: `(\\b(${c})((${u})|\\.)?|(${u}))[eE][+-]?(${s})\\b` },
      { begin: `\\b(${c})\\b((${u})\\b|\\.)?|(${u})\\b` },
      // DecimalBigIntegerLiteral
      { begin: "\\b(0|[1-9](_?[0-9])*)n\\b" },
      // NonDecimalIntegerLiteral
      { begin: "\\b0[xX][0-9a-fA-F](_?[0-9a-fA-F])*n?\\b" },
      { begin: "\\b0[bB][0-1](_?[0-1])*n?\\b" },
      { begin: "\\b0[oO][0-7](_?[0-7])*n?\\b" },
      // LegacyOctalIntegerLiteral (does not include underscore separators)
      // https://tc39.es/ecma262/#sec-additional-syntax-numeric-literals
      { begin: "\\b0[0-7]+n?\\b" }
    ],
    relevance: 0
  }, d = {
    className: "subst",
    begin: "\\$\\{",
    end: "\\}",
    keywords: a,
    contains: []
    // defined later
  }, p = {
    begin: ".?html`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "xml"
    }
  }, g = {
    begin: ".?css`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "css"
    }
  }, v = {
    begin: ".?gql`",
    end: "",
    starts: {
      end: "`",
      returnEnd: !1,
      contains: [
        e.BACKSLASH_ESCAPE,
        d
      ],
      subLanguage: "graphql"
    }
  }, b = {
    className: "string",
    begin: "`",
    end: "`",
    contains: [
      e.BACKSLASH_ESCAPE,
      d
    ]
  }, m = {
    className: "comment",
    variants: [
      e.COMMENT(
        /\/\*\*(?!\/)/,
        "\\*/",
        {
          relevance: 0,
          contains: [
            {
              begin: "(?=@[A-Za-z]+)",
              relevance: 0,
              contains: [
                {
                  className: "doctag",
                  begin: "@[A-Za-z]+"
                },
                {
                  className: "type",
                  begin: "\\{",
                  end: "\\}",
                  excludeEnd: !0,
                  excludeBegin: !0,
                  relevance: 0
                },
                {
                  className: "variable",
                  begin: r + "(?=\\s*(-)|$)",
                  endsParent: !0,
                  relevance: 0
                },
                // eat spaces (not newlines) so we can find
                // types or variables
                {
                  begin: /(?=[^\n])\s/,
                  relevance: 0
                }
              ]
            }
          ]
        }
      ),
      e.C_BLOCK_COMMENT_MODE,
      e.C_LINE_COMMENT_MODE
    ]
  }, y = [
    e.APOS_STRING_MODE,
    e.QUOTE_STRING_MODE,
    p,
    g,
    v,
    b,
    // Skip numbers when they are part of a variable name
    { match: /\$\d+/ },
    f
    // This is intentional:
    // See https://github.com/highlightjs/highlight.js/issues/3288
    // hljs.REGEXP_MODE
  ];
  d.contains = y.concat({
    // we need to pair up {} inside our subst to prevent
    // it from ending too early by matching another }
    begin: /\{/,
    end: /\}/,
    keywords: a,
    contains: [
      "self"
    ].concat(y)
  });
  const S = [].concat(m, d.contains), T = S.concat([
    // eat recursive parens in sub expressions
    {
      begin: /(\s*)\(/,
      end: /\)/,
      keywords: a,
      contains: ["self"].concat(S)
    }
  ]), x = {
    className: "params",
    // convert this to negative lookbehind in v12
    begin: /(\s*)\(/,
    // to match the parms with
    end: /\)/,
    excludeBegin: !0,
    excludeEnd: !0,
    keywords: a,
    contains: T
  }, I = {
    variants: [
      // class Car extends vehicle
      {
        match: [
          /class/,
          /\s+/,
          r,
          /\s+/,
          /extends/,
          /\s+/,
          n.concat(r, "(", n.concat(/\./, r), ")*")
        ],
        scope: {
          1: "keyword",
          3: "title.class",
          5: "keyword",
          7: "title.class.inherited"
        }
      },
      // class Car
      {
        match: [
          /class/,
          /\s+/,
          r
        ],
        scope: {
          1: "keyword",
          3: "title.class"
        }
      }
    ]
  }, R = {
    relevance: 0,
    match: n.either(
      // Hard coded exceptions
      /\bJSON/,
      // Float32Array, OutT
      /\b[A-Z][a-z]+([A-Z][a-z]*|\d)*/,
      // CSSFactory, CSSFactoryT
      /\b[A-Z]{2,}([A-Z][a-z]+|\d)+([A-Z][a-z]*)*/,
      // FPs, FPsT
      /\b[A-Z]{2,}[a-z]+([A-Z][a-z]+|\d)*([A-Z][a-z]*)*/
      // P
      // single letters are not highlighted
      // BLAH
      // this will be flagged as a UPPER_CASE_CONSTANT instead
    ),
    className: "title.class",
    keywords: {
      _: [
        // se we still get relevance credit for JS library classes
        ...$g,
        ...jg
      ]
    }
  }, j = {
    label: "use_strict",
    className: "meta",
    relevance: 10,
    begin: /^\s*['"]use (strict|asm)['"]/
  }, _ = {
    variants: [
      {
        match: [
          /function/,
          /\s+/,
          r,
          /(?=\s*\()/
        ]
      },
      // anonymous function
      {
        match: [
          /function/,
          /\s*(?=\()/
        ]
      }
    ],
    className: {
      1: "keyword",
      3: "title.function"
    },
    label: "func.def",
    contains: [x],
    illegal: /%/
  }, P = {
    relevance: 0,
    match: /\b[A-Z][A-Z_0-9]+\b/,
    className: "variable.constant"
  };
  function U(C) {
    return n.concat("(?!", C.join("|"), ")");
  }
  const q = {
    match: n.concat(
      /\b/,
      U([
        ...Hg,
        "super",
        "import",
        "await"
      ].map((C) => `${C}\\s*\\(`)),
      r,
      n.lookahead(/\s*\(/)
    ),
    className: "title.function",
    relevance: 0
  }, Z = {
    begin: n.concat(/\./, n.lookahead(
      n.concat(r, /(?![0-9A-Za-z$_(])/)
    )),
    end: r,
    excludeBegin: !0,
    keywords: "prototype",
    className: "property",
    relevance: 0
  }, Q = {
    match: [
      /get|set/,
      /\s+/,
      r,
      /(?=\()/
    ],
    className: {
      1: "keyword",
      3: "title.function"
    },
    contains: [
      {
        // eat to avoid empty params
        begin: /\(\)/
      },
      x
    ]
  }, A = "(\\([^()]*(\\([^()]*(\\([^()]*\\)[^()]*)*\\)[^()]*)*\\)|" + e.UNDERSCORE_IDENT_RE + ")\\s*=>", D = {
    match: [
      /const|var|let/,
      /\s+/,
      r,
      /\s*/,
      /=\s*/,
      /(async\s*)?/,
      // async is optional
      n.lookahead(A)
    ],
    keywords: "async",
    className: {
      1: "keyword",
      3: "title.function"
    },
    contains: [
      x
    ]
  };
  return {
    name: "JavaScript",
    aliases: ["js", "jsx", "mjs", "cjs"],
    keywords: a,
    // this will be extended by TypeScript
    exports: { PARAMS_CONTAINS: T, CLASS_REFERENCE: R },
    illegal: /#(?![$_A-Za-z])/,
    contains: [
      e.SHEBANG({
        label: "shebang",
        binary: "node",
        relevance: 5
      }),
      j,
      e.APOS_STRING_MODE,
      e.QUOTE_STRING_MODE,
      p,
      g,
      v,
      b,
      m,
      // Skip numbers when they are part of a variable name
      { match: /\$\d+/ },
      f,
      R,
      {
        scope: "attr",
        match: r + n.lookahead(":"),
        relevance: 0
      },
      D,
      {
        // "value" container
        begin: "(" + e.RE_STARTERS_RE + "|\\b(case|return|throw)\\b)\\s*",
        keywords: "return throw case",
        relevance: 0,
        contains: [
          m,
          e.REGEXP_MODE,
          {
            className: "function",
            // we have to count the parens to make sure we actually have the
            // correct bounding ( ) before the =>.  There could be any number of
            // sub-expressions inside also surrounded by parens.
            begin: A,
            returnBegin: !0,
            end: "\\s*=>",
            contains: [
              {
                className: "params",
                variants: [
                  {
                    begin: e.UNDERSCORE_IDENT_RE,
                    relevance: 0
                  },
                  {
                    className: null,
                    begin: /\(\s*\)/,
                    skip: !0
                  },
                  {
                    begin: /(\s*)\(/,
                    end: /\)/,
                    excludeBegin: !0,
                    excludeEnd: !0,
                    keywords: a,
                    contains: T
                  }
                ]
              }
            ]
          },
          {
            // could be a comma delimited list of params to a function call
            begin: /,/,
            relevance: 0
          },
          {
            match: /\s+/,
            relevance: 0
          },
          {
            // JSX
            variants: [
              { begin: i.begin, end: i.end },
              { match: l },
              {
                begin: o.begin,
                // we carefully check the opening tag to see if it truly
                // is a tag and not a false positive
                "on:begin": o.isTrulyOpeningTag,
                end: o.end
              }
            ],
            subLanguage: "xml",
            contains: [
              {
                begin: o.begin,
                end: o.end,
                skip: !0,
                contains: ["self"]
              }
            ]
          }
        ]
      },
      _,
      {
        // prevent this from getting swallowed up by function
        // since they appear "function like"
        beginKeywords: "while if switch catch for"
      },
      {
        // we have to count the parens to make sure we actually have the correct
        // bounding ( ).  There could be any number of sub-expressions inside
        // also surrounded by parens.
        begin: "\\b(?!function)" + e.UNDERSCORE_IDENT_RE + "\\([^()]*(\\([^()]*(\\([^()]*\\)[^()]*)*\\)[^()]*)*\\)\\s*\\{",
        // end parens
        returnBegin: !0,
        label: "func.def",
        contains: [
          x,
          e.inherit(e.TITLE_MODE, { begin: r, className: "title.function" })
        ]
      },
      // catch ... so it won't trigger the property rule below
      {
        match: /\.\.\./,
        relevance: 0
      },
      Z,
      // hack: prevents detection of keywords in some circumstances
      // .keyword()
      // $keyword = x
      {
        match: "\\$" + r,
        relevance: 0
      },
      {
        match: [/\bconstructor(?=\s*\()/],
        className: { 1: "title.function" },
        contains: [x]
      },
      q,
      P,
      I,
      Q,
      {
        match: /\$[(.]/
        // relevance booster for a pattern common to JS libs: `$(something)` and `$.something`
      }
    ]
  };
}
function $S(e) {
  const n = e.regex, t = US(e), r = ql, i = [
    "any",
    "void",
    "number",
    "boolean",
    "string",
    "object",
    "never",
    "symbol",
    "bigint",
    "unknown"
  ], l = {
    begin: [
      /namespace/,
      /\s+/,
      e.IDENT_RE
    ],
    beginScope: {
      1: "keyword",
      3: "title.class"
    }
  }, o = {
    beginKeywords: "interface",
    end: /\{/,
    excludeEnd: !0,
    keywords: {
      keyword: "interface extends",
      built_in: i
    },
    contains: [t.exports.CLASS_REFERENCE]
  }, a = {
    className: "meta",
    relevance: 10,
    begin: /^\s*['"]use strict['"]/
  }, s = [
    "type",
    // "namespace",
    "interface",
    "public",
    "private",
    "protected",
    "implements",
    "declare",
    "abstract",
    "readonly",
    "enum",
    "override",
    "satisfies"
  ], u = {
    $pattern: ql,
    keyword: Bg.concat(s),
    literal: Ug,
    built_in: Wg.concat(i),
    "variable.language": Vg
  }, c = {
    className: "meta",
    begin: "@" + r
  }, f = (v, b, h) => {
    const m = v.contains.findIndex((y) => y.label === b);
    if (m === -1)
      throw new Error("can not find mode to replace");
    v.contains.splice(m, 1, h);
  };
  Object.assign(t.keywords, u), t.exports.PARAMS_CONTAINS.push(c);
  const d = t.contains.find((v) => v.scope === "attr"), p = Object.assign(
    {},
    d,
    { match: n.concat(r, n.lookahead(/\s*\?:/)) }
  );
  t.exports.PARAMS_CONTAINS.push([
    t.exports.CLASS_REFERENCE,
    // class reference for highlighting the params types
    d,
    // highlight the params key
    p
    // Added for optional property assignment highlighting
  ]), t.contains = t.contains.concat([
    c,
    l,
    o,
    p
    // Added for optional property assignment highlighting
  ]), f(t, "shebang", e.SHEBANG()), f(t, "use_strict", a);
  const g = t.contains.find((v) => v.label === "func.def");
  return g.relevance = 0, Object.assign(t, {
    name: "TypeScript",
    aliases: [
      "ts",
      "tsx",
      "mts",
      "cts"
    ]
  }), t;
}
function jS(e) {
  const n = e.regex, t = n.concat(/[\p{L}_]/u, n.optional(/[\p{L}0-9_.-]*:/u), /[\p{L}0-9_.-]*/u), r = /[\p{L}0-9._:-]+/u, i = {
    className: "symbol",
    begin: /&[a-z]+;|&#[0-9]+;|&#x[a-f0-9]+;/
  }, l = {
    begin: /\s/,
    contains: [
      {
        className: "keyword",
        begin: /#?[a-z_][a-z1-9_-]+/,
        illegal: /\n/
      }
    ]
  }, o = e.inherit(l, {
    begin: /\(/,
    end: /\)/
  }), a = e.inherit(e.APOS_STRING_MODE, { className: "string" }), s = e.inherit(e.QUOTE_STRING_MODE, { className: "string" }), u = {
    endsWithParent: !0,
    illegal: /</,
    relevance: 0,
    contains: [
      {
        className: "attr",
        begin: r,
        relevance: 0
      },
      {
        begin: /=\s*/,
        relevance: 0,
        contains: [
          {
            className: "string",
            endsParent: !0,
            variants: [
              {
                begin: /"/,
                end: /"/,
                contains: [i]
              },
              {
                begin: /'/,
                end: /'/,
                contains: [i]
              },
              { begin: /[^\s"'=<>`]+/ }
            ]
          }
        ]
      }
    ]
  };
  return {
    name: "HTML, XML",
    aliases: [
      "html",
      "xhtml",
      "rss",
      "atom",
      "xjb",
      "xsd",
      "xsl",
      "plist",
      "wsf",
      "svg"
    ],
    case_insensitive: !0,
    unicodeRegex: !0,
    contains: [
      {
        className: "meta",
        begin: /<![a-z]/,
        end: />/,
        relevance: 10,
        contains: [
          l,
          s,
          a,
          o,
          {
            begin: /\[/,
            end: /\]/,
            contains: [
              {
                className: "meta",
                begin: /<![a-z]/,
                end: />/,
                contains: [
                  l,
                  o,
                  s,
                  a
                ]
              }
            ]
          }
        ]
      },
      e.COMMENT(
        /<!--/,
        /-->/,
        { relevance: 10 }
      ),
      {
        begin: /<!\[CDATA\[/,
        end: /\]\]>/,
        relevance: 10
      },
      i,
      // xml processing instructions
      {
        className: "meta",
        end: /\?>/,
        variants: [
          {
            begin: /<\?xml/,
            relevance: 10,
            contains: [
              s
            ]
          },
          {
            begin: /<\?[a-z][a-z0-9]+/
          }
        ]
      },
      {
        className: "tag",
        /*
        The lookahead pattern (?=...) ensures that 'begin' only matches
        '<style' as a single word, followed by a whitespace or an
        ending bracket.
        */
        begin: /<style(?=\s|>)/,
        end: />/,
        keywords: { name: "style" },
        contains: [u],
        starts: {
          end: /<\/style>/,
          returnEnd: !0,
          subLanguage: [
            "css",
            "xml"
          ]
        }
      },
      {
        className: "tag",
        // See the comment in the <style tag about the lookahead pattern
        begin: /<script(?=\s|>)/,
        end: />/,
        keywords: { name: "script" },
        contains: [u],
        starts: {
          end: /<\/script>/,
          returnEnd: !0,
          subLanguage: [
            "javascript",
            "handlebars",
            "xml"
          ]
        }
      },
      // we need this for now for jSX
      {
        className: "tag",
        begin: /<>|<\/>/
      },
      // open tag
      {
        className: "tag",
        begin: n.concat(
          /</,
          n.lookahead(n.concat(
            t,
            // <tag/>
            // <tag>
            // <tag ...
            n.either(/\/>/, />/, /\s/)
          ))
        ),
        end: /\/?>/,
        contains: [
          {
            className: "name",
            begin: t,
            relevance: 0,
            starts: u
          }
        ]
      },
      // close tag
      {
        className: "tag",
        begin: n.concat(
          /<\//,
          n.lookahead(n.concat(
            t,
            />/
          ))
        ),
        contains: [
          {
            className: "name",
            begin: t,
            relevance: 0
          },
          {
            begin: />/,
            relevance: 0,
            endsParent: !0
          }
        ]
      }
    ]
  };
}
function HS(e) {
  const n = "true false yes no null", t = "[\\w#;/?:@&=+$,.~*'()[\\]]+", r = {
    className: "attr",
    variants: [
      // added brackets support and special char support
      { begin: /[\w*@][\w*@ :()\./-]*:(?=[ \t]|$)/ },
      {
        // double quoted keys - with brackets and special char support
        begin: /"[\w*@][\w*@ :()\./-]*":(?=[ \t]|$)/
      },
      {
        // single quoted keys - with brackets and special char support
        begin: /'[\w*@][\w*@ :()\./-]*':(?=[ \t]|$)/
      }
    ]
  }, i = {
    className: "template-variable",
    variants: [
      {
        // jinja templates Ansible
        begin: /\{\{/,
        end: /\}\}/
      },
      {
        // Ruby i18n
        begin: /%\{/,
        end: /\}/
      }
    ]
  }, l = {
    className: "string",
    relevance: 0,
    begin: /'/,
    end: /'/,
    contains: [
      {
        match: /''/,
        scope: "char.escape",
        relevance: 0
      }
    ]
  }, o = {
    className: "string",
    relevance: 0,
    variants: [
      {
        begin: /"/,
        end: /"/
      },
      { begin: /\S+/ }
    ],
    contains: [
      e.BACKSLASH_ESCAPE,
      i
    ]
  }, a = e.inherit(o, { variants: [
    {
      begin: /'/,
      end: /'/,
      contains: [
        {
          begin: /''/,
          relevance: 0
        }
      ]
    },
    {
      begin: /"/,
      end: /"/
    },
    { begin: /[^\s,{}[\]]+/ }
  ] }), d = {
    className: "number",
    begin: "\\b" + "[0-9]{4}(-[0-9][0-9]){0,2}" + "([Tt \\t][0-9][0-9]?(:[0-9][0-9]){2})?" + "(\\.[0-9]*)?" + "([ \\t])*(Z|[-+][0-9][0-9]?(:[0-9][0-9])?)?" + "\\b"
  }, p = {
    end: ",",
    endsWithParent: !0,
    excludeEnd: !0,
    keywords: n,
    relevance: 0
  }, g = {
    begin: /\{/,
    end: /\}/,
    contains: [p],
    illegal: "\\n",
    relevance: 0
  }, v = {
    begin: "\\[",
    end: "\\]",
    contains: [p],
    illegal: "\\n",
    relevance: 0
  }, b = [
    r,
    {
      className: "meta",
      begin: "^---\\s*$",
      relevance: 10
    },
    {
      // multi line string
      // Blocks start with a | or > followed by a newline
      //
      // Indentation of subsequent lines must be the same to
      // be considered part of the block
      className: "string",
      begin: "[\\|>]([1-9]?[+-])?[ ]*\\n( +)[^ ][^\\n]*\\n(\\2[^\\n]+\\n?)*"
    },
    {
      // Ruby/Rails erb
      begin: "<%[%=-]?",
      end: "[%-]?%>",
      subLanguage: "ruby",
      excludeBegin: !0,
      excludeEnd: !0,
      relevance: 0
    },
    {
      // named tags
      className: "type",
      begin: "!\\w+!" + t
    },
    // https://yaml.org/spec/1.2/spec.html#id2784064
    {
      // verbatim tags
      className: "type",
      begin: "!<" + t + ">"
    },
    {
      // primary tags
      className: "type",
      begin: "!" + t
    },
    {
      // secondary tags
      className: "type",
      begin: "!!" + t
    },
    {
      // fragment id &ref
      className: "meta",
      begin: "&" + e.UNDERSCORE_IDENT_RE + "$"
    },
    {
      // fragment reference *ref
      className: "meta",
      begin: "\\*" + e.UNDERSCORE_IDENT_RE + "$"
    },
    {
      // array listing
      className: "bullet",
      // TODO: remove |$ hack when we have proper look-ahead support
      begin: "-(?=[ ]|$)",
      relevance: 0
    },
    e.HASH_COMMENT_MODE,
    {
      beginKeywords: n,
      keywords: { literal: n }
    },
    d,
    // numbers are any valid C-style number that
    // sit isolated from other words
    {
      className: "number",
      begin: e.C_NUMBER_RE + "\\b",
      relevance: 0
    },
    g,
    v,
    l,
    o
  ], h = [...b];
  return h.pop(), h.push(a), p.contains = h, {
    name: "YAML",
    case_insensitive: !0,
    aliases: ["yml"],
    contains: b
  };
}
function Kg(e) {
  return e instanceof Map ? e.clear = e.delete = e.set = function() {
    throw new Error("map is read-only");
  } : e instanceof Set && (e.add = e.clear = e.delete = function() {
    throw new Error("set is read-only");
  }), Object.freeze(e), Object.getOwnPropertyNames(e).forEach((n) => {
    const t = e[n], r = typeof t;
    (r === "object" || r === "function") && !Object.isFrozen(t) && Kg(t);
  }), e;
}
class Xf {
  /**
   * @param {CompiledMode} mode
   */
  constructor(n) {
    n.data === void 0 && (n.data = {}), this.data = n.data, this.isMatchIgnored = !1;
  }
  ignoreMatch() {
    this.isMatchIgnored = !0;
  }
}
function Gg(e) {
  return e.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#x27;");
}
function Jn(e, ...n) {
  const t = /* @__PURE__ */ Object.create(null);
  for (const r in e)
    t[r] = e[r];
  return n.forEach(function(r) {
    for (const i in r)
      t[i] = r[i];
  }), /** @type {T} */
  t;
}
const VS = "</span>", Zf = (e) => !!e.scope, WS = (e, { prefix: n }) => {
  if (e.startsWith("language:"))
    return e.replace("language:", "language-");
  if (e.includes(".")) {
    const t = e.split(".");
    return [
      `${n}${t.shift()}`,
      ...t.map((r, i) => `${r}${"_".repeat(i + 1)}`)
    ].join(" ");
  }
  return `${n}${e}`;
};
class KS {
  /**
   * Creates a new HTMLRenderer
   *
   * @param {Tree} parseTree - the parse tree (must support `walk` API)
   * @param {{classPrefix: string}} options
   */
  constructor(n, t) {
    this.buffer = "", this.classPrefix = t.classPrefix, n.walk(this);
  }
  /**
   * Adds texts to the output stream
   *
   * @param {string} text */
  addText(n) {
    this.buffer += Gg(n);
  }
  /**
   * Adds a node open to the output stream (if needed)
   *
   * @param {Node} node */
  openNode(n) {
    if (!Zf(n)) return;
    const t = WS(
      n.scope,
      { prefix: this.classPrefix }
    );
    this.span(t);
  }
  /**
   * Adds a node close to the output stream (if needed)
   *
   * @param {Node} node */
  closeNode(n) {
    Zf(n) && (this.buffer += VS);
  }
  /**
   * returns the accumulated buffer
  */
  value() {
    return this.buffer;
  }
  // helpers
  /**
   * Builds a span element
   *
   * @param {string} className */
  span(n) {
    this.buffer += `<span class="${n}">`;
  }
}
const Jf = (e = {}) => {
  const n = { children: [] };
  return Object.assign(n, e), n;
};
class Bu {
  constructor() {
    this.rootNode = Jf(), this.stack = [this.rootNode];
  }
  get top() {
    return this.stack[this.stack.length - 1];
  }
  get root() {
    return this.rootNode;
  }
  /** @param {Node} node */
  add(n) {
    this.top.children.push(n);
  }
  /** @param {string} scope */
  openNode(n) {
    const t = Jf({ scope: n });
    this.add(t), this.stack.push(t);
  }
  closeNode() {
    if (this.stack.length > 1)
      return this.stack.pop();
  }
  closeAllNodes() {
    for (; this.closeNode(); ) ;
  }
  toJSON() {
    return JSON.stringify(this.rootNode, null, 4);
  }
  /**
   * @typedef { import("./html_renderer").Renderer } Renderer
   * @param {Renderer} builder
   */
  walk(n) {
    return this.constructor._walk(n, this.rootNode);
  }
  /**
   * @param {Renderer} builder
   * @param {Node} node
   */
  static _walk(n, t) {
    return typeof t == "string" ? n.addText(t) : t.children && (n.openNode(t), t.children.forEach((r) => this._walk(n, r)), n.closeNode(t)), n;
  }
  /**
   * @param {Node} node
   */
  static _collapse(n) {
    typeof n != "string" && n.children && (n.children.every((t) => typeof t == "string") ? n.children = [n.children.join("")] : n.children.forEach((t) => {
      Bu._collapse(t);
    }));
  }
}
class GS extends Bu {
  /**
   * @param {*} options
   */
  constructor(n) {
    super(), this.options = n;
  }
  /**
   * @param {string} text
   */
  addText(n) {
    n !== "" && this.add(n);
  }
  /** @param {string} scope */
  startScope(n) {
    this.openNode(n);
  }
  endScope() {
    this.closeNode();
  }
  /**
   * @param {Emitter & {root: DataNode}} emitter
   * @param {string} name
   */
  __addSublanguage(n, t) {
    const r = n.root;
    t && (r.scope = `language:${t}`), this.add(r);
  }
  toHTML() {
    return new KS(this, this.options).value();
  }
  finalize() {
    return this.closeAllNodes(), !0;
  }
}
function wi(e) {
  return e ? typeof e == "string" ? e : e.source : null;
}
function Qg(e) {
  return Pt("(?=", e, ")");
}
function QS(e) {
  return Pt("(?:", e, ")*");
}
function qS(e) {
  return Pt("(?:", e, ")?");
}
function Pt(...e) {
  return e.map((t) => wi(t)).join("");
}
function YS(e) {
  const n = e[e.length - 1];
  return typeof n == "object" && n.constructor === Object ? (e.splice(e.length - 1, 1), n) : {};
}
function Uu(...e) {
  return "(" + (YS(e).capture ? "" : "?:") + e.map((r) => wi(r)).join("|") + ")";
}
function qg(e) {
  return new RegExp(e.toString() + "|").exec("").length - 1;
}
function XS(e, n) {
  const t = e && e.exec(n);
  return t && t.index === 0;
}
const ZS = /\[(?:[^\\\]]|\\.)*\]|\(\??|\\([1-9][0-9]*)|\\./;
function $u(e, { joinWith: n }) {
  let t = 0;
  return e.map((r) => {
    t += 1;
    const i = t;
    let l = wi(r), o = "";
    for (; l.length > 0; ) {
      const a = ZS.exec(l);
      if (!a) {
        o += l;
        break;
      }
      o += l.substring(0, a.index), l = l.substring(a.index + a[0].length), a[0][0] === "\\" && a[1] ? o += "\\" + String(Number(a[1]) + i) : (o += a[0], a[0] === "(" && t++);
    }
    return o;
  }).map((r) => `(${r})`).join(n);
}
const JS = /\b\B/, Yg = "[a-zA-Z]\\w*", ju = "[a-zA-Z_]\\w*", Xg = "\\b\\d+(\\.\\d+)?", Zg = "(-?)(\\b0[xX][a-fA-F0-9]+|(\\b\\d+(\\.\\d*)?|\\.\\d+)([eE][-+]?\\d+)?)", Jg = "\\b(0b[01]+)", e_ = "!|!=|!==|%|%=|&|&&|&=|\\*|\\*=|\\+|\\+=|,|-|-=|/=|/|:|;|<<|<<=|<=|<|===|==|=|>>>=|>>=|>=|>>>|>>|>|\\?|\\[|\\{|\\(|\\^|\\^=|\\||\\|=|\\|\\||~", n_ = (e = {}) => {
  const n = /^#![ ]*\//;
  return e.binary && (e.begin = Pt(
    n,
    /.*\b/,
    e.binary,
    /\b.*/
  )), Jn({
    scope: "meta",
    begin: n,
    end: /$/,
    relevance: 0,
    /** @type {ModeCallback} */
    "on:begin": (t, r) => {
      t.index !== 0 && r.ignoreMatch();
    }
  }, e);
}, xi = {
  begin: "\\\\[\\s\\S]",
  relevance: 0
}, t_ = {
  scope: "string",
  begin: "'",
  end: "'",
  illegal: "\\n",
  contains: [xi]
}, r_ = {
  scope: "string",
  begin: '"',
  end: '"',
  illegal: "\\n",
  contains: [xi]
}, i_ = {
  begin: /\b(a|an|the|are|I'm|isn't|don't|doesn't|won't|but|just|should|pretty|simply|enough|gonna|going|wtf|so|such|will|you|your|they|like|more)\b/
}, _o = function(e, n, t = {}) {
  const r = Jn(
    {
      scope: "comment",
      begin: e,
      end: n,
      contains: []
    },
    t
  );
  r.contains.push({
    scope: "doctag",
    // hack to avoid the space from being included. the space is necessary to
    // match here to prevent the plain text rule below from gobbling up doctags
    begin: "[ ]*(?=(TODO|FIXME|NOTE|BUG|OPTIMIZE|HACK|XXX):)",
    end: /(TODO|FIXME|NOTE|BUG|OPTIMIZE|HACK|XXX):/,
    excludeBegin: !0,
    relevance: 0
  });
  const i = Uu(
    // list of common 1 and 2 letter words in English
    "I",
    "a",
    "is",
    "so",
    "us",
    "to",
    "at",
    "if",
    "in",
    "it",
    "on",
    // note: this is not an exhaustive list of contractions, just popular ones
    /[A-Za-z]+['](d|ve|re|ll|t|s|n)/,
    // contractions - can't we'd they're let's, etc
    /[A-Za-z]+[-][a-z]+/,
    // `no-way`, etc.
    /[A-Za-z][a-z]{2,}/
    // allow capitalized words at beginning of sentences
  );
  return r.contains.push(
    {
      // TODO: how to include ", (, ) without breaking grammars that use these for
      // comment delimiters?
      // begin: /[ ]+([()"]?([A-Za-z'-]{3,}|is|a|I|so|us|[tT][oO]|at|if|in|it|on)[.]?[()":]?([.][ ]|[ ]|\))){3}/
      // ---
      // this tries to find sequences of 3 english words in a row (without any
      // "programming" type syntax) this gives us a strong signal that we've
      // TRULY found a comment - vs perhaps scanning with the wrong language.
      // It's possible to find something that LOOKS like the start of the
      // comment - but then if there is no readable text - good chance it is a
      // false match and not a comment.
      //
      // for a visual example please see:
      // https://github.com/highlightjs/highlight.js/issues/2827
      begin: Pt(
        /[ ]+/,
        // necessary to prevent us gobbling up doctags like /* @author Bob Mcgill */
        "(",
        i,
        /[.]?[:]?([.][ ]|[ ])/,
        "){3}"
      )
      // look for 3 words in a row
    }
  ), r;
}, l_ = _o("//", "$"), o_ = _o("/\\*", "\\*/"), a_ = _o("#", "$"), s_ = {
  scope: "number",
  begin: Xg,
  relevance: 0
}, u_ = {
  scope: "number",
  begin: Zg,
  relevance: 0
}, c_ = {
  scope: "number",
  begin: Jg,
  relevance: 0
}, f_ = {
  scope: "regexp",
  begin: /\/(?=[^/\n]*\/)/,
  end: /\/[gimuy]*/,
  contains: [
    xi,
    {
      begin: /\[/,
      end: /\]/,
      relevance: 0,
      contains: [xi]
    }
  ]
}, p_ = {
  scope: "title",
  begin: Yg,
  relevance: 0
}, d_ = {
  scope: "title",
  begin: ju,
  relevance: 0
}, h_ = {
  // excludes method names from keyword processing
  begin: "\\.\\s*" + ju,
  relevance: 0
}, g_ = function(e) {
  return Object.assign(
    e,
    {
      /** @type {ModeCallback} */
      "on:begin": (n, t) => {
        t.data._beginMatch = n[1];
      },
      /** @type {ModeCallback} */
      "on:end": (n, t) => {
        t.data._beginMatch !== n[1] && t.ignoreMatch();
      }
    }
  );
};
var ll = /* @__PURE__ */ Object.freeze({
  __proto__: null,
  APOS_STRING_MODE: t_,
  BACKSLASH_ESCAPE: xi,
  BINARY_NUMBER_MODE: c_,
  BINARY_NUMBER_RE: Jg,
  COMMENT: _o,
  C_BLOCK_COMMENT_MODE: o_,
  C_LINE_COMMENT_MODE: l_,
  C_NUMBER_MODE: u_,
  C_NUMBER_RE: Zg,
  END_SAME_AS_BEGIN: g_,
  HASH_COMMENT_MODE: a_,
  IDENT_RE: Yg,
  MATCH_NOTHING_RE: JS,
  METHOD_GUARD: h_,
  NUMBER_MODE: s_,
  NUMBER_RE: Xg,
  PHRASAL_WORDS_MODE: i_,
  QUOTE_STRING_MODE: r_,
  REGEXP_MODE: f_,
  RE_STARTERS_RE: e_,
  SHEBANG: n_,
  TITLE_MODE: p_,
  UNDERSCORE_IDENT_RE: ju,
  UNDERSCORE_TITLE_MODE: d_
});
function m_(e, n) {
  e.input[e.index - 1] === "." && n.ignoreMatch();
}
function y_(e, n) {
  e.className !== void 0 && (e.scope = e.className, delete e.className);
}
function k_(e, n) {
  n && e.beginKeywords && (e.begin = "\\b(" + e.beginKeywords.split(" ").join("|") + ")(?!\\.)(?=\\b|\\s)", e.__beforeBegin = m_, e.keywords = e.keywords || e.beginKeywords, delete e.beginKeywords, e.relevance === void 0 && (e.relevance = 0));
}
function v_(e, n) {
  Array.isArray(e.illegal) && (e.illegal = Uu(...e.illegal));
}
function w_(e, n) {
  if (e.match) {
    if (e.begin || e.end) throw new Error("begin & end are not supported with match");
    e.begin = e.match, delete e.match;
  }
}
function x_(e, n) {
  e.relevance === void 0 && (e.relevance = 1);
}
const E_ = (e, n) => {
  if (!e.beforeMatch) return;
  if (e.starts) throw new Error("beforeMatch cannot be used with starts");
  const t = Object.assign({}, e);
  Object.keys(e).forEach((r) => {
    delete e[r];
  }), e.keywords = t.keywords, e.begin = Pt(t.beforeMatch, Qg(t.begin)), e.starts = {
    relevance: 0,
    contains: [
      Object.assign(t, { endsParent: !0 })
    ]
  }, e.relevance = 0, delete t.beforeMatch;
}, S_ = [
  "of",
  "and",
  "for",
  "in",
  "not",
  "or",
  "if",
  "then",
  "parent",
  // common variable name
  "list",
  // common variable name
  "value"
  // common variable name
], __ = "keyword";
function em(e, n, t = __) {
  const r = /* @__PURE__ */ Object.create(null);
  return typeof e == "string" ? i(t, e.split(" ")) : Array.isArray(e) ? i(t, e) : Object.keys(e).forEach(function(l) {
    Object.assign(
      r,
      em(e[l], n, l)
    );
  }), r;
  function i(l, o) {
    n && (o = o.map((a) => a.toLowerCase())), o.forEach(function(a) {
      const s = a.split("|");
      r[s[0]] = [l, b_(s[0], s[1])];
    });
  }
}
function b_(e, n) {
  return n ? Number(n) : C_(e) ? 0 : 1;
}
function C_(e) {
  return S_.includes(e.toLowerCase());
}
const ep = {}, bt = (e) => {
  console.error(e);
}, np = (e, ...n) => {
  console.log(`WARN: ${e}`, ...n);
}, $t = (e, n) => {
  ep[`${e}/${n}`] || (console.log(`Deprecated as of ${e}. ${n}`), ep[`${e}/${n}`] = !0);
}, Yl = new Error();
function nm(e, n, { key: t }) {
  let r = 0;
  const i = e[t], l = {}, o = {};
  for (let a = 1; a <= n.length; a++)
    o[a + r] = i[a], l[a + r] = !0, r += qg(n[a - 1]);
  e[t] = o, e[t]._emit = l, e[t]._multi = !0;
}
function T_(e) {
  if (Array.isArray(e.begin)) {
    if (e.skip || e.excludeBegin || e.returnBegin)
      throw bt("skip, excludeBegin, returnBegin not compatible with beginScope: {}"), Yl;
    if (typeof e.beginScope != "object" || e.beginScope === null)
      throw bt("beginScope must be object"), Yl;
    nm(e, e.begin, { key: "beginScope" }), e.begin = $u(e.begin, { joinWith: "" });
  }
}
function N_(e) {
  if (Array.isArray(e.end)) {
    if (e.skip || e.excludeEnd || e.returnEnd)
      throw bt("skip, excludeEnd, returnEnd not compatible with endScope: {}"), Yl;
    if (typeof e.endScope != "object" || e.endScope === null)
      throw bt("endScope must be object"), Yl;
    nm(e, e.end, { key: "endScope" }), e.end = $u(e.end, { joinWith: "" });
  }
}
function A_(e) {
  e.scope && typeof e.scope == "object" && e.scope !== null && (e.beginScope = e.scope, delete e.scope);
}
function I_(e) {
  A_(e), typeof e.beginScope == "string" && (e.beginScope = { _wrap: e.beginScope }), typeof e.endScope == "string" && (e.endScope = { _wrap: e.endScope }), T_(e), N_(e);
}
function R_(e) {
  function n(o, a) {
    return new RegExp(
      wi(o),
      "m" + (e.case_insensitive ? "i" : "") + (e.unicodeRegex ? "u" : "") + (a ? "g" : "")
    );
  }
  class t {
    constructor() {
      this.matchIndexes = {}, this.regexes = [], this.matchAt = 1, this.position = 0;
    }
    // @ts-ignore
    addRule(a, s) {
      s.position = this.position++, this.matchIndexes[this.matchAt] = s, this.regexes.push([s, a]), this.matchAt += qg(a) + 1;
    }
    compile() {
      this.regexes.length === 0 && (this.exec = () => null);
      const a = this.regexes.map((s) => s[1]);
      this.matcherRe = n($u(a, { joinWith: "|" }), !0), this.lastIndex = 0;
    }
    /** @param {string} s */
    exec(a) {
      this.matcherRe.lastIndex = this.lastIndex;
      const s = this.matcherRe.exec(a);
      if (!s)
        return null;
      const u = s.findIndex((f, d) => d > 0 && f !== void 0), c = this.matchIndexes[u];
      return s.splice(0, u), Object.assign(s, c);
    }
  }
  class r {
    constructor() {
      this.rules = [], this.multiRegexes = [], this.count = 0, this.lastIndex = 0, this.regexIndex = 0;
    }
    // @ts-ignore
    getMatcher(a) {
      if (this.multiRegexes[a]) return this.multiRegexes[a];
      const s = new t();
      return this.rules.slice(a).forEach(([u, c]) => s.addRule(u, c)), s.compile(), this.multiRegexes[a] = s, s;
    }
    resumingScanAtSamePosition() {
      return this.regexIndex !== 0;
    }
    considerAll() {
      this.regexIndex = 0;
    }
    // @ts-ignore
    addRule(a, s) {
      this.rules.push([a, s]), s.type === "begin" && this.count++;
    }
    /** @param {string} s */
    exec(a) {
      const s = this.getMatcher(this.regexIndex);
      s.lastIndex = this.lastIndex;
      let u = s.exec(a);
      if (this.resumingScanAtSamePosition() && !(u && u.index === this.lastIndex)) {
        const c = this.getMatcher(0);
        c.lastIndex = this.lastIndex + 1, u = c.exec(a);
      }
      return u && (this.regexIndex += u.position + 1, this.regexIndex === this.count && this.considerAll()), u;
    }
  }
  function i(o) {
    const a = new r();
    return o.contains.forEach((s) => a.addRule(s.begin, { rule: s, type: "begin" })), o.terminatorEnd && a.addRule(o.terminatorEnd, { type: "end" }), o.illegal && a.addRule(o.illegal, { type: "illegal" }), a;
  }
  function l(o, a) {
    const s = (
      /** @type CompiledMode */
      o
    );
    if (o.isCompiled) return s;
    [
      y_,
      // do this early so compiler extensions generally don't have to worry about
      // the distinction between match/begin
      w_,
      I_,
      E_
    ].forEach((c) => c(o, a)), e.compilerExtensions.forEach((c) => c(o, a)), o.__beforeBegin = null, [
      k_,
      // do this later so compiler extensions that come earlier have access to the
      // raw array if they wanted to perhaps manipulate it, etc.
      v_,
      // default to 1 relevance if not specified
      x_
    ].forEach((c) => c(o, a)), o.isCompiled = !0;
    let u = null;
    return typeof o.keywords == "object" && o.keywords.$pattern && (o.keywords = Object.assign({}, o.keywords), u = o.keywords.$pattern, delete o.keywords.$pattern), u = u || /\w+/, o.keywords && (o.keywords = em(o.keywords, e.case_insensitive)), s.keywordPatternRe = n(u, !0), a && (o.begin || (o.begin = /\B|\b/), s.beginRe = n(s.begin), !o.end && !o.endsWithParent && (o.end = /\B|\b/), o.end && (s.endRe = n(s.end)), s.terminatorEnd = wi(s.end) || "", o.endsWithParent && a.terminatorEnd && (s.terminatorEnd += (o.end ? "|" : "") + a.terminatorEnd)), o.illegal && (s.illegalRe = n(
      /** @type {RegExp | string} */
      o.illegal
    )), o.contains || (o.contains = []), o.contains = [].concat(...o.contains.map(function(c) {
      return O_(c === "self" ? o : c);
    })), o.contains.forEach(function(c) {
      l(
        /** @type Mode */
        c,
        s
      );
    }), o.starts && l(o.starts, a), s.matcher = i(s), s;
  }
  if (e.compilerExtensions || (e.compilerExtensions = []), e.contains && e.contains.includes("self"))
    throw new Error("ERR: contains `self` is not supported at the top-level of a language.  See documentation.");
  return e.classNameAliases = Jn(e.classNameAliases || {}), l(
    /** @type Mode */
    e
  );
}
function tm(e) {
  return e ? e.endsWithParent || tm(e.starts) : !1;
}
function O_(e) {
  return e.variants && !e.cachedVariants && (e.cachedVariants = e.variants.map(function(n) {
    return Jn(e, { variants: null }, n);
  })), e.cachedVariants ? e.cachedVariants : tm(e) ? Jn(e, { starts: e.starts ? Jn(e.starts) : null }) : Object.isFrozen(e) ? Jn(e) : e;
}
var L_ = "11.11.2";
class M_ extends Error {
  constructor(n, t) {
    super(n), this.name = "HTMLInjectionError", this.html = t;
  }
}
const da = Gg, tp = Jn, rp = Symbol("nomatch"), P_ = 7, rm = function(e) {
  const n = /* @__PURE__ */ Object.create(null), t = /* @__PURE__ */ Object.create(null), r = [];
  let i = !0;
  const l = "Could not find the language '{}', did you forget to load/include a language module?", o = { disableAutodetect: !0, name: "Plain text", contains: [] };
  let a = {
    ignoreUnescapedHTML: !1,
    throwUnescapedHTML: !1,
    noHighlightRe: /^(no-?highlight)$/i,
    languageDetectRe: /\blang(?:uage)?-([\w-]+)\b/i,
    classPrefix: "hljs-",
    cssSelector: "pre code",
    languages: null,
    // beta configuration options, subject to change, welcome to discuss
    // https://github.com/highlightjs/highlight.js/issues/1086
    __emitter: GS
  };
  function s(A) {
    return a.noHighlightRe.test(A);
  }
  function u(A) {
    let D = A.className + " ";
    D += A.parentNode ? A.parentNode.className : "";
    const C = a.languageDetectRe.exec(D);
    if (C) {
      const L = R(C[1]);
      return L || (np(l.replace("{}", C[1])), np("Falling back to no-highlight mode for this block.", A)), L ? C[1] : "no-highlight";
    }
    return D.split(/\s+/).find((L) => s(L) || R(L));
  }
  function c(A, D, C) {
    let L = "", k = "";
    typeof D == "object" ? (L = A, C = D.ignoreIllegals, k = D.language) : ($t("10.7.0", "highlight(lang, code, ...args) has been deprecated."), $t("10.7.0", `Please use highlight(code, options) instead.
https://github.com/highlightjs/highlight.js/issues/2277`), k = A, L = D), C === void 0 && (C = !0);
    const H = {
      code: L,
      language: k
    };
    Z("before:highlight", H);
    const K = H.result ? H.result : f(H.language, H.code, C);
    return K.code = H.code, Z("after:highlight", K), K;
  }
  function f(A, D, C, L) {
    const k = /* @__PURE__ */ Object.create(null);
    function H(z, E) {
      return z.keywords[E];
    }
    function K() {
      if (!W.keywords) {
        we.addText(ie);
        return;
      }
      let z = 0;
      W.keywordPatternRe.lastIndex = 0;
      let E = W.keywordPatternRe.exec(ie), N = "";
      for (; E; ) {
        N += ie.substring(z, E.index);
        const F = rn.case_insensitive ? E[0].toLowerCase() : E[0], $ = H(W, F);
        if ($) {
          const [pe, oe] = $;
          if (we.addText(N), N = "", k[F] = (k[F] || 0) + 1, k[F] <= P_ && (Ft += oe), pe.startsWith("_"))
            N += E[0];
          else {
            const Oe = rn.classNameAliases[pe] || pe;
            ke(E[0], Oe);
          }
        } else
          N += E[0];
        z = W.keywordPatternRe.lastIndex, E = W.keywordPatternRe.exec(ie);
      }
      N += ie.substring(z), we.addText(N);
    }
    function w() {
      if (ie === "") return;
      let z = null;
      if (typeof W.subLanguage == "string") {
        if (!n[W.subLanguage]) {
          we.addText(ie);
          return;
        }
        z = f(W.subLanguage, ie, !0, Mi[W.subLanguage]), Mi[W.subLanguage] = /** @type {CompiledMode} */
        z._top;
      } else
        z = p(ie, W.subLanguage.length ? W.subLanguage : null);
      W.relevance > 0 && (Ft += z.relevance), we.__addSublanguage(z._emitter, z.language);
    }
    function J() {
      W.subLanguage != null ? w() : K(), ie = "";
    }
    function ke(z, E) {
      z !== "" && (we.startScope(E), we.addText(z), we.endScope());
    }
    function re(z, E) {
      let N = 1;
      const F = E.length - 1;
      for (; N <= F; ) {
        if (!z._emit[N]) {
          N++;
          continue;
        }
        const $ = rn.classNameAliases[z[N]] || z[N], pe = E[N];
        $ ? ke(pe, $) : (ie = pe, K(), ie = ""), N++;
      }
    }
    function Qe(z, E) {
      return z.scope && typeof z.scope == "string" && we.openNode(rn.classNameAliases[z.scope] || z.scope), z.beginScope && (z.beginScope._wrap ? (ke(ie, rn.classNameAliases[z.beginScope._wrap] || z.beginScope._wrap), ie = "") : z.beginScope._multi && (re(z.beginScope, E), ie = "")), W = Object.create(z, { parent: { value: W } }), W;
    }
    function pn(z, E, N) {
      let F = XS(z.endRe, N);
      if (F) {
        if (z["on:end"]) {
          const $ = new Xf(z);
          z["on:end"](E, $), $.isMatchIgnored && (F = !1);
        }
        if (F) {
          for (; z.endsParent && z.parent; )
            z = z.parent;
          return z;
        }
      }
      if (z.endsWithParent)
        return pn(z.parent, E, N);
    }
    function Hn(z) {
      return W.matcher.regexIndex === 0 ? (ie += z[0], 1) : (_r = !0, 0);
    }
    function Vn(z) {
      const E = z[0], N = z.rule, F = new Xf(N), $ = [N.__beforeBegin, N["on:begin"]];
      for (const pe of $)
        if (pe && (pe(z, F), F.isMatchIgnored))
          return Hn(E);
      return N.skip ? ie += E : (N.excludeBegin && (ie += E), J(), !N.returnBegin && !N.excludeBegin && (ie = E)), Qe(N, z), N.returnBegin ? 0 : E.length;
    }
    function Er(z) {
      const E = z[0], N = D.substring(z.index), F = pn(W, z, N);
      if (!F)
        return rp;
      const $ = W;
      W.endScope && W.endScope._wrap ? (J(), ke(E, W.endScope._wrap)) : W.endScope && W.endScope._multi ? (J(), re(W.endScope, z)) : $.skip ? ie += E : ($.returnEnd || $.excludeEnd || (ie += E), J(), $.excludeEnd && (ie = E));
      do
        W.scope && we.closeNode(), !W.skip && !W.subLanguage && (Ft += W.relevance), W = W.parent;
      while (W !== F.parent);
      return F.starts && Qe(F.starts, z), $.returnEnd ? 0 : E.length;
    }
    function Ri() {
      const z = [];
      for (let E = W; E !== rn; E = E.parent)
        E.scope && z.unshift(E.scope);
      z.forEach((E) => we.openNode(E));
    }
    let Dt = {};
    function Oi(z, E) {
      const N = E && E[0];
      if (ie += z, N == null)
        return J(), 0;
      if (Dt.type === "begin" && E.type === "end" && Dt.index === E.index && N === "") {
        if (ie += D.slice(E.index, E.index + 1), !i) {
          const F = new Error(`0 width match regex (${A})`);
          throw F.languageName = A, F.badRule = Dt.rule, F;
        }
        return 1;
      }
      if (Dt = E, E.type === "begin")
        return Vn(E);
      if (E.type === "illegal" && !C) {
        const F = new Error('Illegal lexeme "' + N + '" for mode "' + (W.scope || "<unnamed>") + '"');
        throw F.mode = W, F;
      } else if (E.type === "end") {
        const F = Er(E);
        if (F !== rp)
          return F;
      }
      if (E.type === "illegal" && N === "")
        return E.index === D.length || (ie += `
`), 1;
      if (Sr > 1e5 && Sr > E.index * 3)
        throw new Error("potential infinite loop, way more iterations than matches");
      return ie += N, N.length;
    }
    const rn = R(A);
    if (!rn)
      throw bt(l.replace("{}", A)), new Error('Unknown language: "' + A + '"');
    const Li = R_(rn);
    let zt = "", W = L || Li;
    const Mi = {}, we = new a.__emitter(a);
    Ri();
    let ie = "", Ft = 0, In = 0, Sr = 0, _r = !1;
    try {
      if (rn.__emitTokens)
        rn.__emitTokens(D, we);
      else {
        for (W.matcher.considerAll(); ; ) {
          Sr++, _r ? _r = !1 : W.matcher.considerAll(), W.matcher.lastIndex = In;
          const z = W.matcher.exec(D);
          if (!z) break;
          const E = D.substring(In, z.index), N = Oi(E, z);
          In = z.index + N;
        }
        Oi(D.substring(In));
      }
      return we.finalize(), zt = we.toHTML(), {
        language: A,
        value: zt,
        relevance: Ft,
        illegal: !1,
        _emitter: we,
        _top: W
      };
    } catch (z) {
      if (z.message && z.message.includes("Illegal"))
        return {
          language: A,
          value: da(D),
          illegal: !0,
          relevance: 0,
          _illegalBy: {
            message: z.message,
            index: In,
            context: D.slice(In - 100, In + 100),
            mode: z.mode,
            resultSoFar: zt
          },
          _emitter: we
        };
      if (i)
        return {
          language: A,
          value: da(D),
          illegal: !1,
          relevance: 0,
          errorRaised: z,
          _emitter: we,
          _top: W
        };
      throw z;
    }
  }
  function d(A) {
    const D = {
      value: da(A),
      illegal: !1,
      relevance: 0,
      _top: o,
      _emitter: new a.__emitter(a)
    };
    return D._emitter.addText(A), D;
  }
  function p(A, D) {
    D = D || a.languages || Object.keys(n);
    const C = d(A), L = D.filter(R).filter(_).map(
      (J) => f(J, A, !1)
    );
    L.unshift(C);
    const k = L.sort((J, ke) => {
      if (J.relevance !== ke.relevance) return ke.relevance - J.relevance;
      if (J.language && ke.language) {
        if (R(J.language).supersetOf === ke.language)
          return 1;
        if (R(ke.language).supersetOf === J.language)
          return -1;
      }
      return 0;
    }), [H, K] = k, w = H;
    return w.secondBest = K, w;
  }
  function g(A, D, C) {
    const L = D && t[D] || C;
    A.classList.add("hljs"), A.classList.add(`language-${L}`);
  }
  function v(A) {
    let D = null;
    const C = u(A);
    if (s(C)) return;
    if (Z(
      "before:highlightElement",
      { el: A, language: C }
    ), A.dataset.highlighted) {
      console.log("Element previously highlighted. To highlight again, first unset `dataset.highlighted`.", A);
      return;
    }
    if (A.children.length > 0 && (a.ignoreUnescapedHTML || (console.warn("One of your code blocks includes unescaped HTML. This is a potentially serious security risk."), console.warn("https://github.com/highlightjs/highlight.js/wiki/security"), console.warn("The element with unescaped HTML:"), console.warn(A)), a.throwUnescapedHTML))
      throw new M_(
        "One of your code blocks includes unescaped HTML.",
        A.innerHTML
      );
    D = A;
    const L = D.textContent, k = C ? c(L, { language: C, ignoreIllegals: !0 }) : p(L);
    A.innerHTML = k.value, A.dataset.highlighted = "yes", g(A, C, k.language), A.result = {
      language: k.language,
      // TODO: remove with version 11.0
      re: k.relevance,
      relevance: k.relevance
    }, k.secondBest && (A.secondBest = {
      language: k.secondBest.language,
      relevance: k.secondBest.relevance
    }), Z("after:highlightElement", { el: A, result: k, text: L });
  }
  function b(A) {
    a = tp(a, A);
  }
  const h = () => {
    S(), $t("10.6.0", "initHighlighting() deprecated.  Use highlightAll() now.");
  };
  function m() {
    S(), $t("10.6.0", "initHighlightingOnLoad() deprecated.  Use highlightAll() now.");
  }
  let y = !1;
  function S() {
    function A() {
      S();
    }
    if (document.readyState === "loading") {
      y || window.addEventListener("DOMContentLoaded", A, !1), y = !0;
      return;
    }
    document.querySelectorAll(a.cssSelector).forEach(v);
  }
  function T(A, D) {
    let C = null;
    try {
      C = D(e);
    } catch (L) {
      if (bt("Language definition for '{}' could not be registered.".replace("{}", A)), i)
        bt(L);
      else
        throw L;
      C = o;
    }
    C.name || (C.name = A), n[A] = C, C.rawDefinition = D.bind(null, e), C.aliases && j(C.aliases, { languageName: A });
  }
  function x(A) {
    delete n[A];
    for (const D of Object.keys(t))
      t[D] === A && delete t[D];
  }
  function I() {
    return Object.keys(n);
  }
  function R(A) {
    return A = (A || "").toLowerCase(), n[A] || n[t[A]];
  }
  function j(A, { languageName: D }) {
    typeof A == "string" && (A = [A]), A.forEach((C) => {
      t[C.toLowerCase()] = D;
    });
  }
  function _(A) {
    const D = R(A);
    return D && !D.disableAutodetect;
  }
  function P(A) {
    A["before:highlightBlock"] && !A["before:highlightElement"] && (A["before:highlightElement"] = (D) => {
      A["before:highlightBlock"](
        Object.assign({ block: D.el }, D)
      );
    }), A["after:highlightBlock"] && !A["after:highlightElement"] && (A["after:highlightElement"] = (D) => {
      A["after:highlightBlock"](
        Object.assign({ block: D.el }, D)
      );
    });
  }
  function U(A) {
    P(A), r.push(A);
  }
  function q(A) {
    const D = r.indexOf(A);
    D !== -1 && r.splice(D, 1);
  }
  function Z(A, D) {
    const C = A;
    r.forEach(function(L) {
      L[C] && L[C](D);
    });
  }
  function Q(A) {
    return $t("10.7.0", "highlightBlock will be removed entirely in v12.0"), $t("10.7.0", "Please use highlightElement now."), v(A);
  }
  Object.assign(e, {
    highlight: c,
    highlightAuto: p,
    highlightAll: S,
    highlightElement: v,
    // TODO: Remove with v12 API
    highlightBlock: Q,
    configure: b,
    initHighlighting: h,
    initHighlightingOnLoad: m,
    registerLanguage: T,
    unregisterLanguage: x,
    listLanguages: I,
    getLanguage: R,
    registerAliases: j,
    autoDetection: _,
    inherit: tp,
    addPlugin: U,
    removePlugin: q
  }), e.debugMode = function() {
    i = !1;
  }, e.safeMode = function() {
    i = !0;
  }, e.versionString = L_, e.regex = {
    concat: Pt,
    lookahead: Qg,
    either: Uu,
    optional: qS,
    anyNumberOfTimes: QS
  };
  for (const A in ll)
    typeof ll[A] == "object" && Kg(ll[A]);
  return Object.assign(e, ll), e;
}, mr = rm({});
mr.newInstance = () => rm({});
var D_ = mr;
mr.HighlightJS = mr;
mr.default = mr;
const z_ = /* @__PURE__ */ Ss(D_), ip = {}, F_ = "hljs-";
function B_(e) {
  const n = z_.newInstance();
  return e && l(e), {
    highlight: t,
    highlightAuto: r,
    listLanguages: i,
    register: l,
    registerAlias: o,
    registered: a
  };
  function t(s, u, c) {
    const f = c || ip, d = typeof f.prefix == "string" ? f.prefix : F_;
    if (!n.getLanguage(s))
      throw new Error("Unknown language: `" + s + "` is not registered");
    n.configure({ __emitter: U_, classPrefix: d });
    const p = (
      /** @type {HighlightResult & {_emitter: HastEmitter}} */
      n.highlight(u, { ignoreIllegals: !0, language: s })
    );
    if (p.errorRaised)
      throw new Error("Could not highlight with `Highlight.js`", {
        cause: p.errorRaised
      });
    const g = p._emitter.root, v = (
      /** @type {RootData} */
      g.data
    );
    return v.language = p.language, v.relevance = p.relevance, g;
  }
  function r(s, u) {
    const f = (u || ip).subset || i();
    let d = -1, p = 0, g;
    for (; ++d < f.length; ) {
      const v = f[d];
      if (!n.getLanguage(v)) continue;
      const b = t(v, s, u);
      b.data && b.data.relevance !== void 0 && b.data.relevance > p && (p = b.data.relevance, g = b);
    }
    return g || {
      type: "root",
      children: [],
      data: { language: void 0, relevance: p }
    };
  }
  function i() {
    return n.listLanguages();
  }
  function l(s, u) {
    if (typeof s == "string")
      n.registerLanguage(s, u);
    else {
      let c;
      for (c in s)
        Object.hasOwn(s, c) && n.registerLanguage(c, s[c]);
    }
  }
  function o(s, u) {
    if (typeof s == "string")
      n.registerAliases(
        // Note: copy needed because hljs doesn’t accept readonly arrays yet.
        typeof u == "string" ? u : [...u],
        { languageName: s }
      );
    else {
      let c;
      for (c in s)
        if (Object.hasOwn(s, c)) {
          const f = s[c];
          n.registerAliases(
            // Note: copy needed because hljs doesn’t accept readonly arrays yet.
            typeof f == "string" ? f : [...f],
            { languageName: c }
          );
        }
    }
  }
  function a(s) {
    return !!n.getLanguage(s);
  }
}
class U_ {
  /**
   * @param {Readonly<HljsOptions>} options
   *   Configuration.
   * @returns
   *   Instance.
   */
  constructor(n) {
    this.options = n, this.root = {
      type: "root",
      children: [],
      data: { language: void 0, relevance: 0 }
    }, this.stack = [this.root];
  }
  /**
   * @param {string} value
   *   Text to add.
   * @returns {undefined}
   *   Nothing.
   *
   */
  addText(n) {
    if (n === "") return;
    const t = this.stack[this.stack.length - 1], r = t.children[t.children.length - 1];
    r && r.type === "text" ? r.value += n : t.children.push({ type: "text", value: n });
  }
  /**
   *
   * @param {unknown} rawName
   *   Name to add.
   * @returns {undefined}
   *   Nothing.
   */
  startScope(n) {
    this.openNode(String(n));
  }
  /**
   * @returns {undefined}
   *   Nothing.
   */
  endScope() {
    this.closeNode();
  }
  /**
   * @param {HastEmitter} other
   *   Other emitter.
   * @param {string} name
   *   Name of the sublanguage.
   * @returns {undefined}
   *   Nothing.
   */
  __addSublanguage(n, t) {
    const r = this.stack[this.stack.length - 1], i = (
      /** @type {Array<ElementContent>} */
      n.root.children
    );
    t ? r.children.push({
      type: "element",
      tagName: "span",
      properties: { className: [t] },
      children: i
    }) : r.children.push(...i);
  }
  /**
   * @param {string} name
   *   Name to add.
   * @returns {undefined}
   *   Nothing.
   */
  openNode(n) {
    const t = this, r = n.split(".").map(function(o, a) {
      return a ? o + "_".repeat(a) : t.options.classPrefix + o;
    }), i = this.stack[this.stack.length - 1], l = {
      type: "element",
      tagName: "span",
      properties: { className: r },
      children: []
    };
    i.children.push(l), this.stack.push(l);
  }
  /**
   * @returns {undefined}
   *   Nothing.
   */
  closeNode() {
    this.stack.pop();
  }
  /**
   * @returns {undefined}
   *   Nothing.
   */
  finalize() {
  }
  /**
   * @returns {string}
   *   Nothing.
   */
  toHTML() {
    return "";
  }
}
const $_ = /^ {0,3}\[[^\]\n]+\]:|\[\^/m, j_ = /^ {0,3}(`{3,}|~{3,})/, H_ = /^(?:[-*+]|\d{1,9}[.)])(?:[ \t]|$)/, V_ = /^[ \t]*$/, lp = /^ {0,3}<(?:(script|pre|style|textarea)(?=[\s>]|$)|(!--)|(\?)|(!\[CDATA\[)|(![A-Za-z]))/i, W_ = [/<\/(?:script|pre|style|textarea)>/i, /-->/, /\?>/, /\]\]>/, />/], K_ = /^ {0,3}<[A-Za-z/]/, op = /\$\$|\\[[\]()]/, ap = /\$\$|\\[[\]()]|`|~~~|\]\(/, sp = new RegExp("^(?:\\$\\$(?!\\$)(.+)(?<!\\$)\\$\\$|\\\\\\[(.+)\\\\\\])$");
function G_(e) {
  return !/\$\$|\\[[\]]|`|\]\(/.test(e) && !/\\[()]/.test(e.replace(/\\\(.*?\\\)/g, ""));
}
function Q_(e) {
  var d;
  if (e.includes("\r") || $_.test(e)) return null;
  const n = [];
  let t = 0, r = 0, i = null, l = 0, o = null, a = null, s = !0, u = !1, c = !1, f = !1;
  for (const p of e.split(`
`)) {
    const g = (d = j_.exec(p)) == null ? void 0 : d[1];
    if (i !== null) {
      if (/\S/.test(p.slice(0, l))) break;
      g && g[0] === i[0] && g.length >= i.length && p.trim() === g && (i = null);
    } else if (a !== null) {
      if (p === a) a = null;
      else if (ap.test(p)) break;
    } else if (o !== null) {
      if (op.test(p)) break;
      o.test(p) && (o = null);
    } else if (V_.test(p))
      s = !0, c = !1;
    else {
      if (c && lp.test(p) || (c || (c = K_.test(p)), c && g)) break;
      const v = H_.test(p), b = v ? u : /^[ \t]/.test(p) || f && /^>|[<|]/.test(p);
      if (s && r > t && !b && (n.push(e.slice(t, r)), t = r, u = !1), op.test(p)) {
        const m = s && r === t;
        if (m && (p === "$$" || p === "\\[")) a = p === "$$" ? "$$" : "\\]";
        else if (m && sp.test(p)) {
          const y = sp.exec(p);
          if (ap.test(y[1] ?? y[2])) break;
        } else if (!G_(p)) break;
      }
      u || (u = v || /^[ \t]/.test(p)), f = /^(?: {4}|\t)/.test(p), s = !1, i = g ?? null, g && (l = p.indexOf(g));
      const h = i === null && a === null ? lp.exec(p) : null;
      if (h) {
        const m = W_[h.slice(1).findIndex((y) => y !== void 0)];
        m.test(p.slice(h[0].length)) || (o = m);
      }
    }
    r += p.length + 1;
  }
  return n.push(e.slice(t)), n;
}
const Es = B_({
  bash: gS,
  css: _S,
  diff: bS,
  go: CS,
  java: TS,
  javascript: OS,
  json: PS,
  markdown: DS,
  python: zS,
  rust: FS,
  sql: BS,
  typescript: $S,
  xml: jS,
  yaml: HS
});
Es.registerAlias({
  javascript: ["js"],
  typescript: ["ts"],
  python: ["py"],
  bash: ["sh", "shell"],
  xml: ["html"],
  yaml: ["yml"]
});
const q_ = /^(https?:|mailto:)/i;
function Xl(e) {
  const n = String(e || "").trim();
  return n && (n.startsWith("#") || q_.test(n)) ? n : null;
}
function Y_(e) {
  return Xl(e) ?? "";
}
const X_ = {
  a({ href: e, children: n }) {
    const t = Xl(e);
    return t ? t.startsWith("#") ? /* @__PURE__ */ ee.jsx("a", { href: t, children: n }) : /* @__PURE__ */ ee.jsx("a", { href: t, target: "_blank", rel: "noopener noreferrer", children: n }) : /* @__PURE__ */ ee.jsx("span", { children: n });
  },
  // External images are not auto-loaded (tracking / mixed content);
  // they render as a labelled link the user chooses to open.
  img({ src: e, alt: n }) {
    const t = Xl(e), r = n ? "图片：" + n : "图片";
    return !t || t.startsWith("#") ? /* @__PURE__ */ ee.jsxs("span", { children: [
      "[",
      r,
      "]"
    ] }) : /* @__PURE__ */ ee.jsxs("a", { href: t, target: "_blank", rel: "noopener noreferrer", children: [
      "[",
      r,
      "]"
    ] });
  },
  table({ children: e }) {
    return /* @__PURE__ */ ee.jsx("div", { className: "md-tablewrap", children: /* @__PURE__ */ ee.jsx("table", { className: "md-table", children: e }) });
  },
  pre({ children: e }) {
    var i;
    const n = wp.Children.only(e), t = (i = /language-([\w-]+)/.exec(n.props.className || "")) == null ? void 0 : i[1], r = String(n.props.children ?? "").replace(/\n$/, "");
    if (t && Es.registered(t)) {
      const l = Es.highlight(t, r);
      return /* @__PURE__ */ ee.jsx("pre", { className: "md-code", "data-lang": t, children: /* @__PURE__ */ ee.jsx("code", { className: "hljs language-" + t, children: Mh(l, { Fragment: ee.Fragment, jsx: ee.jsx, jsxs: ee.jsxs }) }) });
    }
    return /* @__PURE__ */ ee.jsx("pre", { className: "md-code", "data-lang": t || void 0, children: /* @__PURE__ */ ee.jsx("code", { children: r }) });
  },
  h1: ({ children: e }) => /* @__PURE__ */ ee.jsx("h3", { className: "md-h", children: e }),
  h2: ({ children: e }) => /* @__PURE__ */ ee.jsx("h4", { className: "md-h", children: e }),
  h3: ({ children: e }) => /* @__PURE__ */ ee.jsx("h5", { className: "md-h", children: e }),
  h4: ({ children: e }) => /* @__PURE__ */ ee.jsx("h6", { className: "md-h", children: e }),
  h5: ({ children: e }) => /* @__PURE__ */ ee.jsx("h6", { className: "md-h", children: e }),
  h6: ({ children: e }) => /* @__PURE__ */ ee.jsx("h6", { className: "md-h", children: e }),
  input({ checked: e }) {
    return /* @__PURE__ */ ee.jsx("input", { type: "checkbox", checked: !!e, disabled: !0, readOnly: !0 });
  }
}, Z_ = wp.memo(function({ text: n }) {
  return /* @__PURE__ */ ee.jsx(
    jx,
    {
      remarkPlugins: [hS],
      remarkRehypeOptions: { footnoteLabel: "引用来源" },
      urlTransform: Y_,
      components: X_,
      children: n
    }
  );
});
function up({ text: e, sources: n }) {
  const t = Q_(String(e ?? "")), r = t && t.length ? t : [String(e ?? "")], i = (n || []).filter(
    (l) => l && typeof l.label == "string" && l.label.trim()
  );
  return /* @__PURE__ */ ee.jsxs("div", { className: "jc-rich md", children: [
    r.map((l, o) => /* @__PURE__ */ ee.jsx(Z_, { text: l }, o)),
    i.length > 0 && /* @__PURE__ */ ee.jsxs("div", { className: "jc-rich-sources", children: [
      /* @__PURE__ */ ee.jsx("span", { className: "jc-rich-sources-k", children: "来源" }),
      i.map((l, o) => {
        const a = Xl(l.url);
        return a && !a.startsWith("#") ? /* @__PURE__ */ ee.jsx(
          "a",
          {
            href: a,
            target: "_blank",
            rel: "noopener noreferrer",
            children: l.label
          },
          o
        ) : /* @__PURE__ */ ee.jsx("span", { children: l.label }, o);
      })
    ] })
  ] });
}
function eb(e, n) {
  const t = Sh(e);
  return t.render(/* @__PURE__ */ ee.jsx(up, { ...n })), {
    update(r) {
      t.render(/* @__PURE__ */ ee.jsx(up, { ...r }));
    },
    unmount() {
      t.unmount();
    }
  };
}
export {
  up as RichText,
  eb as mount,
  Xl as safeUrl
};
