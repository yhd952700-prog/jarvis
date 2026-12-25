function xc(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var au = { exports: {} }, pl = {}, cu = { exports: {} }, P = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var sr = Symbol.for("react.element"), Cc = Symbol.for("react.portal"), Oc = Symbol.for("react.fragment"), zc = Symbol.for("react.strict_mode"), Mc = Symbol.for("react.profiler"), Tc = Symbol.for("react.provider"), Lc = Symbol.for("react.context"), Pc = Symbol.for("react.forward_ref"), Ic = Symbol.for("react.suspense"), Rc = Symbol.for("react.memo"), Nc = Symbol.for("react.lazy"), Xs = Symbol.iterator;
function Fc(e) {
  return e === null || typeof e != "object" ? null : (e = Xs && e[Xs] || e["@@iterator"], typeof e == "function" ? e : null);
}
var fu = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, du = Object.assign, hu = {};
function vn(e, t, n) {
  this.props = e, this.context = t, this.refs = hu, this.updater = n || fu;
}
vn.prototype.isReactComponent = {};
vn.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
vn.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function pu() {
}
pu.prototype = vn.prototype;
function ts(e, t, n) {
  this.props = e, this.context = t, this.refs = hu, this.updater = n || fu;
}
var ns = ts.prototype = new pu();
ns.constructor = ts;
du(ns, vn.prototype);
ns.isPureReactComponent = !0;
var Zs = Array.isArray, mu = Object.prototype.hasOwnProperty, rs = { current: null }, gu = { key: !0, ref: !0, __self: !0, __source: !0 };
function vu(e, t, n) {
  var r, l = {}, i = null, s = null;
  if (t != null) for (r in t.ref !== void 0 && (s = t.ref), t.key !== void 0 && (i = "" + t.key), t) mu.call(t, r) && !gu.hasOwnProperty(r) && (l[r] = t[r]);
  var o = arguments.length - 2;
  if (o === 1) l.children = n;
  else if (1 < o) {
    for (var u = Array(o), a = 0; a < o; a++) u[a] = arguments[a + 2];
    l.children = u;
  }
  if (e && e.defaultProps) for (r in o = e.defaultProps, o) l[r] === void 0 && (l[r] = o[r]);
  return { $$typeof: sr, type: e, key: i, ref: s, props: l, _owner: rs.current };
}
function Ac(e, t) {
  return { $$typeof: sr, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function ls(e) {
  return typeof e == "object" && e !== null && e.$$typeof === sr;
}
function Dc(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var Js = /\/+/g;
function Pl(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? Dc("" + e.key) : t.toString(36);
}
function Pr(e, t, n, r, l) {
  var i = typeof e;
  (i === "undefined" || i === "boolean") && (e = null);
  var s = !1;
  if (e === null) s = !0;
  else switch (i) {
    case "string":
    case "number":
      s = !0;
      break;
    case "object":
      switch (e.$$typeof) {
        case sr:
        case Cc:
          s = !0;
      }
  }
  if (s) return s = e, l = l(s), e = r === "" ? "." + Pl(s, 0) : r, Zs(l) ? (n = "", e != null && (n = e.replace(Js, "$&/") + "/"), Pr(l, t, n, "", function(a) {
    return a;
  })) : l != null && (ls(l) && (l = Ac(l, n + (!l.key || s && s.key === l.key ? "" : ("" + l.key).replace(Js, "$&/") + "/") + e)), t.push(l)), 1;
  if (s = 0, r = r === "" ? "." : r + ":", Zs(e)) for (var o = 0; o < e.length; o++) {
    i = e[o];
    var u = r + Pl(i, o);
    s += Pr(i, t, n, u, l);
  }
  else if (u = Fc(e), typeof u == "function") for (e = u.call(e), o = 0; !(i = e.next()).done; ) i = i.value, u = r + Pl(i, o++), s += Pr(i, t, n, u, l);
  else if (i === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return s;
}
function hr(e, t, n) {
  if (e == null) return e;
  var r = [], l = 0;
  return Pr(e, r, "", "", function(i) {
    return t.call(n, i, l++);
  }), r;
}
function jc(e) {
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
var de = { current: null }, Ir = { transition: null }, Wc = { ReactCurrentDispatcher: de, ReactCurrentBatchConfig: Ir, ReactCurrentOwner: rs };
function yu() {
  throw Error("act(...) is not supported in production builds of React.");
}
P.Children = { map: hr, forEach: function(e, t, n) {
  hr(e, function() {
    t.apply(this, arguments);
  }, n);
}, count: function(e) {
  var t = 0;
  return hr(e, function() {
    t++;
  }), t;
}, toArray: function(e) {
  return hr(e, function(t) {
    return t;
  }) || [];
}, only: function(e) {
  if (!ls(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
P.Component = vn;
P.Fragment = Oc;
P.Profiler = Mc;
P.PureComponent = ts;
P.StrictMode = zc;
P.Suspense = Ic;
P.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Wc;
P.act = yu;
P.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = du({}, e.props), l = e.key, i = e.ref, s = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (i = t.ref, s = rs.current), t.key !== void 0 && (l = "" + t.key), e.type && e.type.defaultProps) var o = e.type.defaultProps;
    for (u in t) mu.call(t, u) && !gu.hasOwnProperty(u) && (r[u] = t[u] === void 0 && o !== void 0 ? o[u] : t[u]);
  }
  var u = arguments.length - 2;
  if (u === 1) r.children = n;
  else if (1 < u) {
    o = Array(u);
    for (var a = 0; a < u; a++) o[a] = arguments[a + 2];
    r.children = o;
  }
  return { $$typeof: sr, type: e.type, key: l, ref: i, props: r, _owner: s };
};
P.createContext = function(e) {
  return e = { $$typeof: Lc, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: Tc, _context: e }, e.Consumer = e;
};
P.createElement = vu;
P.createFactory = function(e) {
  var t = vu.bind(null, e);
  return t.type = e, t;
};
P.createRef = function() {
  return { current: null };
};
P.forwardRef = function(e) {
  return { $$typeof: Pc, render: e };
};
P.isValidElement = ls;
P.lazy = function(e) {
  return { $$typeof: Nc, _payload: { _status: -1, _result: e }, _init: jc };
};
P.memo = function(e, t) {
  return { $$typeof: Rc, type: e, compare: t === void 0 ? null : t };
};
P.startTransition = function(e) {
  var t = Ir.transition;
  Ir.transition = {};
  try {
    e();
  } finally {
    Ir.transition = t;
  }
};
P.unstable_act = yu;
P.useCallback = function(e, t) {
  return de.current.useCallback(e, t);
};
P.useContext = function(e) {
  return de.current.useContext(e);
};
P.useDebugValue = function() {
};
P.useDeferredValue = function(e) {
  return de.current.useDeferredValue(e);
};
P.useEffect = function(e, t) {
  return de.current.useEffect(e, t);
};
P.useId = function() {
  return de.current.useId();
};
P.useImperativeHandle = function(e, t, n) {
  return de.current.useImperativeHandle(e, t, n);
};
P.useInsertionEffect = function(e, t) {
  return de.current.useInsertionEffect(e, t);
};
P.useLayoutEffect = function(e, t) {
  return de.current.useLayoutEffect(e, t);
};
P.useMemo = function(e, t) {
  return de.current.useMemo(e, t);
};
P.useReducer = function(e, t, n) {
  return de.current.useReducer(e, t, n);
};
P.useRef = function(e) {
  return de.current.useRef(e);
};
P.useState = function(e) {
  return de.current.useState(e);
};
P.useSyncExternalStore = function(e, t, n) {
  return de.current.useSyncExternalStore(e, t, n);
};
P.useTransition = function() {
  return de.current.useTransition();
};
P.version = "18.3.1";
cu.exports = P;
var ne = cu.exports;
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Bc = ne, Uc = Symbol.for("react.element"), Vc = Symbol.for("react.fragment"), $c = Object.prototype.hasOwnProperty, Hc = Bc.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Qc = { key: !0, ref: !0, __self: !0, __source: !0 };
function Su(e, t, n) {
  var r, l = {}, i = null, s = null;
  n !== void 0 && (i = "" + n), t.key !== void 0 && (i = "" + t.key), t.ref !== void 0 && (s = t.ref);
  for (r in t) $c.call(t, r) && !Qc.hasOwnProperty(r) && (l[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) l[r] === void 0 && (l[r] = t[r]);
  return { $$typeof: Uc, type: e, key: i, ref: s, props: l, _owner: Hc.current };
}
pl.Fragment = Vc;
pl.jsx = Su;
pl.jsxs = Su;
au.exports = pl;
var ee = au.exports, wu = { exports: {} }, Ee = {}, _u = { exports: {} }, ku = {};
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
  function t(O, T) {
    var L = O.length;
    O.push(T);
    e: for (; 0 < L; ) {
      var H = L - 1 >>> 1, J = O[H];
      if (0 < l(J, T)) O[H] = T, O[L] = J, L = H;
      else break e;
    }
  }
  function n(O) {
    return O.length === 0 ? null : O[0];
  }
  function r(O) {
    if (O.length === 0) return null;
    var T = O[0], L = O.pop();
    if (L !== T) {
      O[0] = L;
      e: for (var H = 0, J = O.length, fr = J >>> 1; H < fr; ) {
        var Et = 2 * (H + 1) - 1, Ll = O[Et], xt = Et + 1, dr = O[xt];
        if (0 > l(Ll, L)) xt < J && 0 > l(dr, Ll) ? (O[H] = dr, O[xt] = L, H = xt) : (O[H] = Ll, O[Et] = L, H = Et);
        else if (xt < J && 0 > l(dr, L)) O[H] = dr, O[xt] = L, H = xt;
        else break e;
      }
    }
    return T;
  }
  function l(O, T) {
    var L = O.sortIndex - T.sortIndex;
    return L !== 0 ? L : O.id - T.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var i = performance;
    e.unstable_now = function() {
      return i.now();
    };
  } else {
    var s = Date, o = s.now();
    e.unstable_now = function() {
      return s.now() - o;
    };
  }
  var u = [], a = [], d = 1, m = null, f = 3, S = !1, v = !1, g = !1, C = typeof setTimeout == "function" ? setTimeout : null, h = typeof clearTimeout == "function" ? clearTimeout : null, c = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function p(O) {
    for (var T = n(a); T !== null; ) {
      if (T.callback === null) r(a);
      else if (T.startTime <= O) r(a), T.sortIndex = T.expirationTime, t(u, T);
      else break;
      T = n(a);
    }
  }
  function y(O) {
    if (g = !1, p(O), !v) if (n(u) !== null) v = !0, Bt(w);
    else {
      var T = n(a);
      T !== null && We(y, T.startTime - O);
    }
  }
  function w(O, T) {
    v = !1, g && (g = !1, h(x), x = -1), S = !0;
    var L = f;
    try {
      for (p(T), m = n(u); m !== null && (!(m.expirationTime > T) || O && !K()); ) {
        var H = m.callback;
        if (typeof H == "function") {
          m.callback = null, f = m.priorityLevel;
          var J = H(m.expirationTime <= T);
          T = e.unstable_now(), typeof J == "function" ? m.callback = J : m === n(u) && r(u), p(T);
        } else r(u);
        m = n(u);
      }
      if (m !== null) var fr = !0;
      else {
        var Et = n(a);
        Et !== null && We(y, Et.startTime - T), fr = !1;
      }
      return fr;
    } finally {
      m = null, f = L, S = !1;
    }
  }
  var E = !1, k = null, x = -1, I = 5, M = -1;
  function K() {
    return !(e.unstable_now() - M < I);
  }
  function N() {
    if (k !== null) {
      var O = e.unstable_now();
      M = O;
      var T = !0;
      try {
        T = k(!0, O);
      } finally {
        T ? Z() : (E = !1, k = null);
      }
    } else E = !1;
  }
  var Z;
  if (typeof c == "function") Z = function() {
    c(N);
  };
  else if (typeof MessageChannel < "u") {
    var ae = new MessageChannel(), Pe = ae.port2;
    ae.port1.onmessage = N, Z = function() {
      Pe.postMessage(null);
    };
  } else Z = function() {
    C(N, 0);
  };
  function Bt(O) {
    k = O, E || (E = !0, Z());
  }
  function We(O, T) {
    x = C(function() {
      O(e.unstable_now());
    }, T);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(O) {
    O.callback = null;
  }, e.unstable_continueExecution = function() {
    v || S || (v = !0, Bt(w));
  }, e.unstable_forceFrameRate = function(O) {
    0 > O || 125 < O ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : I = 0 < O ? Math.floor(1e3 / O) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return f;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(u);
  }, e.unstable_next = function(O) {
    switch (f) {
      case 1:
      case 2:
      case 3:
        var T = 3;
        break;
      default:
        T = f;
    }
    var L = f;
    f = T;
    try {
      return O();
    } finally {
      f = L;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(O, T) {
    switch (O) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        O = 3;
    }
    var L = f;
    f = O;
    try {
      return T();
    } finally {
      f = L;
    }
  }, e.unstable_scheduleCallback = function(O, T, L) {
    var H = e.unstable_now();
    switch (typeof L == "object" && L !== null ? (L = L.delay, L = typeof L == "number" && 0 < L ? H + L : H) : L = H, O) {
      case 1:
        var J = -1;
        break;
      case 2:
        J = 250;
        break;
      case 5:
        J = 1073741823;
        break;
      case 4:
        J = 1e4;
        break;
      default:
        J = 5e3;
    }
    return J = L + J, O = { id: d++, callback: T, priorityLevel: O, startTime: L, expirationTime: J, sortIndex: -1 }, L > H ? (O.sortIndex = L, t(a, O), n(u) === null && O === n(a) && (g ? (h(x), x = -1) : g = !0, We(y, L - H))) : (O.sortIndex = J, t(u, O), v || S || (v = !0, Bt(w))), O;
  }, e.unstable_shouldYield = K, e.unstable_wrapCallback = function(O) {
    var T = f;
    return function() {
      var L = f;
      f = T;
      try {
        return O.apply(this, arguments);
      } finally {
        f = L;
      }
    };
  };
})(ku);
_u.exports = ku;
var Kc = _u.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Yc = ne, ke = Kc;
function _(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var Eu = /* @__PURE__ */ new Set(), $n = {};
function jt(e, t) {
  cn(e, t), cn(e + "Capture", t);
}
function cn(e, t) {
  for ($n[e] = t, e = 0; e < t.length; e++) Eu.add(t[e]);
}
var Je = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), si = Object.prototype.hasOwnProperty, Gc = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, qs = {}, bs = {};
function Xc(e) {
  return si.call(bs, e) ? !0 : si.call(qs, e) ? !1 : Gc.test(e) ? bs[e] = !0 : (qs[e] = !0, !1);
}
function Zc(e, t, n, r) {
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
function Jc(e, t, n, r) {
  if (t === null || typeof t > "u" || Zc(e, t, n, r)) return !0;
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
function he(e, t, n, r, l, i, s) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = l, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = i, this.removeEmptyString = s;
}
var le = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  le[e] = new he(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var t = e[0];
  le[t] = new he(t, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  le[e] = new he(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  le[e] = new he(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  le[e] = new he(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  le[e] = new he(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  le[e] = new he(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  le[e] = new he(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  le[e] = new he(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var is = /[\-:]([a-z])/g;
function ss(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    is,
    ss
  );
  le[t] = new he(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(is, ss);
  le[t] = new he(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(is, ss);
  le[t] = new he(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  le[e] = new he(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
le.xlinkHref = new he("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  le[e] = new he(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function os(e, t, n, r) {
  var l = le.hasOwnProperty(t) ? le[t] : null;
  (l !== null ? l.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (Jc(t, n, l, r) && (n = null), r || l === null ? Xc(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : l.mustUseProperty ? e[l.propertyName] = n === null ? l.type === 3 ? !1 : "" : n : (t = l.attributeName, r = l.attributeNamespace, n === null ? e.removeAttribute(t) : (l = l.type, n = l === 3 || l === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var tt = Yc.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, pr = Symbol.for("react.element"), Qt = Symbol.for("react.portal"), Kt = Symbol.for("react.fragment"), us = Symbol.for("react.strict_mode"), oi = Symbol.for("react.profiler"), xu = Symbol.for("react.provider"), Cu = Symbol.for("react.context"), as = Symbol.for("react.forward_ref"), ui = Symbol.for("react.suspense"), ai = Symbol.for("react.suspense_list"), cs = Symbol.for("react.memo"), lt = Symbol.for("react.lazy"), Ou = Symbol.for("react.offscreen"), eo = Symbol.iterator;
function wn(e) {
  return e === null || typeof e != "object" ? null : (e = eo && e[eo] || e["@@iterator"], typeof e == "function" ? e : null);
}
var V = Object.assign, Il;
function Ln(e) {
  if (Il === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    Il = t && t[1] || "";
  }
  return `
` + Il + e;
}
var Rl = !1;
function Nl(e, t) {
  if (!e || Rl) return "";
  Rl = !0;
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
      } catch (a) {
        var r = a;
      }
      Reflect.construct(e, [], t);
    } else {
      try {
        t.call();
      } catch (a) {
        r = a;
      }
      e.call(t.prototype);
    }
    else {
      try {
        throw Error();
      } catch (a) {
        r = a;
      }
      e();
    }
  } catch (a) {
    if (a && r && typeof a.stack == "string") {
      for (var l = a.stack.split(`
`), i = r.stack.split(`
`), s = l.length - 1, o = i.length - 1; 1 <= s && 0 <= o && l[s] !== i[o]; ) o--;
      for (; 1 <= s && 0 <= o; s--, o--) if (l[s] !== i[o]) {
        if (s !== 1 || o !== 1)
          do
            if (s--, o--, 0 > o || l[s] !== i[o]) {
              var u = `
` + l[s].replace(" at new ", " at ");
              return e.displayName && u.includes("<anonymous>") && (u = u.replace("<anonymous>", e.displayName)), u;
            }
          while (1 <= s && 0 <= o);
        break;
      }
    }
  } finally {
    Rl = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? Ln(e) : "";
}
function qc(e) {
  switch (e.tag) {
    case 5:
      return Ln(e.type);
    case 16:
      return Ln("Lazy");
    case 13:
      return Ln("Suspense");
    case 19:
      return Ln("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = Nl(e.type, !1), e;
    case 11:
      return e = Nl(e.type.render, !1), e;
    case 1:
      return e = Nl(e.type, !0), e;
    default:
      return "";
  }
}
function ci(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case Kt:
      return "Fragment";
    case Qt:
      return "Portal";
    case oi:
      return "Profiler";
    case us:
      return "StrictMode";
    case ui:
      return "Suspense";
    case ai:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case Cu:
      return (e.displayName || "Context") + ".Consumer";
    case xu:
      return (e._context.displayName || "Context") + ".Provider";
    case as:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case cs:
      return t = e.displayName || null, t !== null ? t : ci(e.type) || "Memo";
    case lt:
      t = e._payload, e = e._init;
      try {
        return ci(e(t));
      } catch {
      }
  }
  return null;
}
function bc(e) {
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
      return ci(t);
    case 8:
      return t === us ? "StrictMode" : "Mode";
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
function yt(e) {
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
function zu(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function ef(e) {
  var t = zu(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
  if (!e.hasOwnProperty(t) && typeof n < "u" && typeof n.get == "function" && typeof n.set == "function") {
    var l = n.get, i = n.set;
    return Object.defineProperty(e, t, { configurable: !0, get: function() {
      return l.call(this);
    }, set: function(s) {
      r = "" + s, i.call(this, s);
    } }), Object.defineProperty(e, t, { enumerable: n.enumerable }), { getValue: function() {
      return r;
    }, setValue: function(s) {
      r = "" + s;
    }, stopTracking: function() {
      e._valueTracker = null, delete e[t];
    } };
  }
}
function mr(e) {
  e._valueTracker || (e._valueTracker = ef(e));
}
function Mu(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = zu(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function $r(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function fi(e, t) {
  var n = t.checked;
  return V({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
}
function to(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = yt(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function Tu(e, t) {
  t = t.checked, t != null && os(e, "checked", t, !1);
}
function di(e, t) {
  Tu(e, t);
  var n = yt(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? hi(e, t.type, n) : t.hasOwnProperty("defaultValue") && hi(e, t.type, yt(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function no(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function hi(e, t, n) {
  (t !== "number" || $r(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var Pn = Array.isArray;
function rn(e, t, n, r) {
  if (e = e.options, t) {
    t = {};
    for (var l = 0; l < n.length; l++) t["$" + n[l]] = !0;
    for (n = 0; n < e.length; n++) l = t.hasOwnProperty("$" + e[n].value), e[n].selected !== l && (e[n].selected = l), l && r && (e[n].defaultSelected = !0);
  } else {
    for (n = "" + yt(n), t = null, l = 0; l < e.length; l++) {
      if (e[l].value === n) {
        e[l].selected = !0, r && (e[l].defaultSelected = !0);
        return;
      }
      t !== null || e[l].disabled || (t = e[l]);
    }
    t !== null && (t.selected = !0);
  }
}
function pi(e, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(_(91));
  return V({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function ro(e, t) {
  var n = t.value;
  if (n == null) {
    if (n = t.children, t = t.defaultValue, n != null) {
      if (t != null) throw Error(_(92));
      if (Pn(n)) {
        if (1 < n.length) throw Error(_(93));
        n = n[0];
      }
      t = n;
    }
    t == null && (t = ""), n = t;
  }
  e._wrapperState = { initialValue: yt(n) };
}
function Lu(e, t) {
  var n = yt(t.value), r = yt(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function lo(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function Pu(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function mi(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? Pu(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var gr, Iu = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, l) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(t, n, r, l);
    });
  } : e;
}(function(e, t) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
  else {
    for (gr = gr || document.createElement("div"), gr.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = gr.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; t.firstChild; ) e.appendChild(t.firstChild);
  }
});
function Hn(e, t) {
  if (t) {
    var n = e.firstChild;
    if (n && n === e.lastChild && n.nodeType === 3) {
      n.nodeValue = t;
      return;
    }
  }
  e.textContent = t;
}
var Nn = {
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
}, tf = ["Webkit", "ms", "Moz", "O"];
Object.keys(Nn).forEach(function(e) {
  tf.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), Nn[t] = Nn[e];
  });
});
function Ru(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Nn.hasOwnProperty(e) && Nn[e] ? ("" + t).trim() : t + "px";
}
function Nu(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, l = Ru(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, l) : e[n] = l;
  }
}
var nf = V({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function gi(e, t) {
  if (t) {
    if (nf[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(_(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(_(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(_(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(_(62));
  }
}
function vi(e, t) {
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
var yi = null;
function fs(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var Si = null, ln = null, sn = null;
function io(e) {
  if (e = ar(e)) {
    if (typeof Si != "function") throw Error(_(280));
    var t = e.stateNode;
    t && (t = Sl(t), Si(e.stateNode, e.type, t));
  }
}
function Fu(e) {
  ln ? sn ? sn.push(e) : sn = [e] : ln = e;
}
function Au() {
  if (ln) {
    var e = ln, t = sn;
    if (sn = ln = null, io(e), t) for (e = 0; e < t.length; e++) io(t[e]);
  }
}
function Du(e, t) {
  return e(t);
}
function ju() {
}
var Fl = !1;
function Wu(e, t, n) {
  if (Fl) return e(t, n);
  Fl = !0;
  try {
    return Du(e, t, n);
  } finally {
    Fl = !1, (ln !== null || sn !== null) && (ju(), Au());
  }
}
function Qn(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Sl(n);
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
  if (n && typeof n != "function") throw Error(_(231, t, typeof n));
  return n;
}
var wi = !1;
if (Je) try {
  var _n = {};
  Object.defineProperty(_n, "passive", { get: function() {
    wi = !0;
  } }), window.addEventListener("test", _n, _n), window.removeEventListener("test", _n, _n);
} catch {
  wi = !1;
}
function rf(e, t, n, r, l, i, s, o, u) {
  var a = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, a);
  } catch (d) {
    this.onError(d);
  }
}
var Fn = !1, Hr = null, Qr = !1, _i = null, lf = { onError: function(e) {
  Fn = !0, Hr = e;
} };
function sf(e, t, n, r, l, i, s, o, u) {
  Fn = !1, Hr = null, rf.apply(lf, arguments);
}
function of(e, t, n, r, l, i, s, o, u) {
  if (sf.apply(this, arguments), Fn) {
    if (Fn) {
      var a = Hr;
      Fn = !1, Hr = null;
    } else throw Error(_(198));
    Qr || (Qr = !0, _i = a);
  }
}
function Wt(e) {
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
function Bu(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function so(e) {
  if (Wt(e) !== e) throw Error(_(188));
}
function uf(e) {
  var t = e.alternate;
  if (!t) {
    if (t = Wt(e), t === null) throw Error(_(188));
    return t !== e ? null : e;
  }
  for (var n = e, r = t; ; ) {
    var l = n.return;
    if (l === null) break;
    var i = l.alternate;
    if (i === null) {
      if (r = l.return, r !== null) {
        n = r;
        continue;
      }
      break;
    }
    if (l.child === i.child) {
      for (i = l.child; i; ) {
        if (i === n) return so(l), e;
        if (i === r) return so(l), t;
        i = i.sibling;
      }
      throw Error(_(188));
    }
    if (n.return !== r.return) n = l, r = i;
    else {
      for (var s = !1, o = l.child; o; ) {
        if (o === n) {
          s = !0, n = l, r = i;
          break;
        }
        if (o === r) {
          s = !0, r = l, n = i;
          break;
        }
        o = o.sibling;
      }
      if (!s) {
        for (o = i.child; o; ) {
          if (o === n) {
            s = !0, n = i, r = l;
            break;
          }
          if (o === r) {
            s = !0, r = i, n = l;
            break;
          }
          o = o.sibling;
        }
        if (!s) throw Error(_(189));
      }
    }
    if (n.alternate !== r) throw Error(_(190));
  }
  if (n.tag !== 3) throw Error(_(188));
  return n.stateNode.current === n ? e : t;
}
function Uu(e) {
  return e = uf(e), e !== null ? Vu(e) : null;
}
function Vu(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Vu(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var $u = ke.unstable_scheduleCallback, oo = ke.unstable_cancelCallback, af = ke.unstable_shouldYield, cf = ke.unstable_requestPaint, Q = ke.unstable_now, ff = ke.unstable_getCurrentPriorityLevel, ds = ke.unstable_ImmediatePriority, Hu = ke.unstable_UserBlockingPriority, Kr = ke.unstable_NormalPriority, df = ke.unstable_LowPriority, Qu = ke.unstable_IdlePriority, ml = null, He = null;
function hf(e) {
  if (He && typeof He.onCommitFiberRoot == "function") try {
    He.onCommitFiberRoot(ml, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var Ae = Math.clz32 ? Math.clz32 : gf, pf = Math.log, mf = Math.LN2;
function gf(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (pf(e) / mf | 0) | 0;
}
var vr = 64, yr = 4194304;
function In(e) {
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
function Yr(e, t) {
  var n = e.pendingLanes;
  if (n === 0) return 0;
  var r = 0, l = e.suspendedLanes, i = e.pingedLanes, s = n & 268435455;
  if (s !== 0) {
    var o = s & ~l;
    o !== 0 ? r = In(o) : (i &= s, i !== 0 && (r = In(i)));
  } else s = n & ~l, s !== 0 ? r = In(s) : i !== 0 && (r = In(i));
  if (r === 0) return 0;
  if (t !== 0 && t !== r && !(t & l) && (l = r & -r, i = t & -t, l >= i || l === 16 && (i & 4194240) !== 0)) return t;
  if (r & 4 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - Ae(t), l = 1 << n, r |= e[n], t &= ~l;
  return r;
}
function vf(e, t) {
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
function yf(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, l = e.expirationTimes, i = e.pendingLanes; 0 < i; ) {
    var s = 31 - Ae(i), o = 1 << s, u = l[s];
    u === -1 ? (!(o & n) || o & r) && (l[s] = vf(o, t)) : u <= t && (e.expiredLanes |= o), i &= ~o;
  }
}
function ki(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Ku() {
  var e = vr;
  return vr <<= 1, !(vr & 4194240) && (vr = 64), e;
}
function Al(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function or(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - Ae(t), e[t] = n;
}
function Sf(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var l = 31 - Ae(n), i = 1 << l;
    t[l] = 0, r[l] = -1, e[l] = -1, n &= ~i;
  }
}
function hs(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - Ae(n), l = 1 << r;
    l & t | e[r] & t && (e[r] |= t), n &= ~l;
  }
}
var F = 0;
function Yu(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Gu, ps, Xu, Zu, Ju, Ei = !1, Sr = [], ct = null, ft = null, dt = null, Kn = /* @__PURE__ */ new Map(), Yn = /* @__PURE__ */ new Map(), st = [], wf = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function uo(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      ct = null;
      break;
    case "dragenter":
    case "dragleave":
      ft = null;
      break;
    case "mouseover":
    case "mouseout":
      dt = null;
      break;
    case "pointerover":
    case "pointerout":
      Kn.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      Yn.delete(t.pointerId);
  }
}
function kn(e, t, n, r, l, i) {
  return e === null || e.nativeEvent !== i ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: i, targetContainers: [l] }, t !== null && (t = ar(t), t !== null && ps(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, l !== null && t.indexOf(l) === -1 && t.push(l), e);
}
function _f(e, t, n, r, l) {
  switch (t) {
    case "focusin":
      return ct = kn(ct, e, t, n, r, l), !0;
    case "dragenter":
      return ft = kn(ft, e, t, n, r, l), !0;
    case "mouseover":
      return dt = kn(dt, e, t, n, r, l), !0;
    case "pointerover":
      var i = l.pointerId;
      return Kn.set(i, kn(Kn.get(i) || null, e, t, n, r, l)), !0;
    case "gotpointercapture":
      return i = l.pointerId, Yn.set(i, kn(Yn.get(i) || null, e, t, n, r, l)), !0;
  }
  return !1;
}
function qu(e) {
  var t = Mt(e.target);
  if (t !== null) {
    var n = Wt(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = Bu(n), t !== null) {
          e.blockedOn = t, Ju(e.priority, function() {
            Xu(n);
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
function Rr(e) {
  if (e.blockedOn !== null) return !1;
  for (var t = e.targetContainers; 0 < t.length; ) {
    var n = xi(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      yi = r, n.target.dispatchEvent(r), yi = null;
    } else return t = ar(n), t !== null && ps(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function ao(e, t, n) {
  Rr(e) && n.delete(t);
}
function kf() {
  Ei = !1, ct !== null && Rr(ct) && (ct = null), ft !== null && Rr(ft) && (ft = null), dt !== null && Rr(dt) && (dt = null), Kn.forEach(ao), Yn.forEach(ao);
}
function En(e, t) {
  e.blockedOn === t && (e.blockedOn = null, Ei || (Ei = !0, ke.unstable_scheduleCallback(ke.unstable_NormalPriority, kf)));
}
function Gn(e) {
  function t(l) {
    return En(l, e);
  }
  if (0 < Sr.length) {
    En(Sr[0], e);
    for (var n = 1; n < Sr.length; n++) {
      var r = Sr[n];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (ct !== null && En(ct, e), ft !== null && En(ft, e), dt !== null && En(dt, e), Kn.forEach(t), Yn.forEach(t), n = 0; n < st.length; n++) r = st[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < st.length && (n = st[0], n.blockedOn === null); ) qu(n), n.blockedOn === null && st.shift();
}
var on = tt.ReactCurrentBatchConfig, Gr = !0;
function Ef(e, t, n, r) {
  var l = F, i = on.transition;
  on.transition = null;
  try {
    F = 1, ms(e, t, n, r);
  } finally {
    F = l, on.transition = i;
  }
}
function xf(e, t, n, r) {
  var l = F, i = on.transition;
  on.transition = null;
  try {
    F = 4, ms(e, t, n, r);
  } finally {
    F = l, on.transition = i;
  }
}
function ms(e, t, n, r) {
  if (Gr) {
    var l = xi(e, t, n, r);
    if (l === null) Kl(e, t, r, Xr, n), uo(e, r);
    else if (_f(l, e, t, n, r)) r.stopPropagation();
    else if (uo(e, r), t & 4 && -1 < wf.indexOf(e)) {
      for (; l !== null; ) {
        var i = ar(l);
        if (i !== null && Gu(i), i = xi(e, t, n, r), i === null && Kl(e, t, r, Xr, n), i === l) break;
        l = i;
      }
      l !== null && r.stopPropagation();
    } else Kl(e, t, r, null, n);
  }
}
var Xr = null;
function xi(e, t, n, r) {
  if (Xr = null, e = fs(r), e = Mt(e), e !== null) if (t = Wt(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = Bu(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Xr = e, null;
}
function bu(e) {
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
      switch (ff()) {
        case ds:
          return 1;
        case Hu:
          return 4;
        case Kr:
        case df:
          return 16;
        case Qu:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var ut = null, gs = null, Nr = null;
function ea() {
  if (Nr) return Nr;
  var e, t = gs, n = t.length, r, l = "value" in ut ? ut.value : ut.textContent, i = l.length;
  for (e = 0; e < n && t[e] === l[e]; e++) ;
  var s = n - e;
  for (r = 1; r <= s && t[n - r] === l[i - r]; r++) ;
  return Nr = l.slice(e, 1 < r ? 1 - r : void 0);
}
function Fr(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function wr() {
  return !0;
}
function co() {
  return !1;
}
function xe(e) {
  function t(n, r, l, i, s) {
    this._reactName = n, this._targetInst = l, this.type = r, this.nativeEvent = i, this.target = s, this.currentTarget = null;
    for (var o in e) e.hasOwnProperty(o) && (n = e[o], this[o] = n ? n(i) : i[o]);
    return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? wr : co, this.isPropagationStopped = co, this;
  }
  return V(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = wr);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = wr);
  }, persist: function() {
  }, isPersistent: wr }), t;
}
var yn = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, vs = xe(yn), ur = V({}, yn, { view: 0, detail: 0 }), Cf = xe(ur), Dl, jl, xn, gl = V({}, ur, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: ys, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== xn && (xn && e.type === "mousemove" ? (Dl = e.screenX - xn.screenX, jl = e.screenY - xn.screenY) : jl = Dl = 0, xn = e), Dl);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : jl;
} }), fo = xe(gl), Of = V({}, gl, { dataTransfer: 0 }), zf = xe(Of), Mf = V({}, ur, { relatedTarget: 0 }), Wl = xe(Mf), Tf = V({}, yn, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), Lf = xe(Tf), Pf = V({}, yn, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), If = xe(Pf), Rf = V({}, yn, { data: 0 }), ho = xe(Rf), Nf = {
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
}, Ff = {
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
}, Af = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function Df(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = Af[e]) ? !!t[e] : !1;
}
function ys() {
  return Df;
}
var jf = V({}, ur, { key: function(e) {
  if (e.key) {
    var t = Nf[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = Fr(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? Ff[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: ys, charCode: function(e) {
  return e.type === "keypress" ? Fr(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? Fr(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), Wf = xe(jf), Bf = V({}, gl, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), po = xe(Bf), Uf = V({}, ur, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: ys }), Vf = xe(Uf), $f = V({}, yn, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Hf = xe($f), Qf = V({}, gl, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), Kf = xe(Qf), Yf = [9, 13, 27, 32], Ss = Je && "CompositionEvent" in window, An = null;
Je && "documentMode" in document && (An = document.documentMode);
var Gf = Je && "TextEvent" in window && !An, ta = Je && (!Ss || An && 8 < An && 11 >= An), mo = " ", go = !1;
function na(e, t) {
  switch (e) {
    case "keyup":
      return Yf.indexOf(t.keyCode) !== -1;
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
function ra(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var Yt = !1;
function Xf(e, t) {
  switch (e) {
    case "compositionend":
      return ra(t);
    case "keypress":
      return t.which !== 32 ? null : (go = !0, mo);
    case "textInput":
      return e = t.data, e === mo && go ? null : e;
    default:
      return null;
  }
}
function Zf(e, t) {
  if (Yt) return e === "compositionend" || !Ss && na(e, t) ? (e = ea(), Nr = gs = ut = null, Yt = !1, e) : null;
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
      return ta && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var Jf = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function vo(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!Jf[e.type] : t === "textarea";
}
function la(e, t, n, r) {
  Fu(r), t = Zr(t, "onChange"), 0 < t.length && (n = new vs("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var Dn = null, Xn = null;
function qf(e) {
  ma(e, 0);
}
function vl(e) {
  var t = Zt(e);
  if (Mu(t)) return e;
}
function bf(e, t) {
  if (e === "change") return t;
}
var ia = !1;
if (Je) {
  var Bl;
  if (Je) {
    var Ul = "oninput" in document;
    if (!Ul) {
      var yo = document.createElement("div");
      yo.setAttribute("oninput", "return;"), Ul = typeof yo.oninput == "function";
    }
    Bl = Ul;
  } else Bl = !1;
  ia = Bl && (!document.documentMode || 9 < document.documentMode);
}
function So() {
  Dn && (Dn.detachEvent("onpropertychange", sa), Xn = Dn = null);
}
function sa(e) {
  if (e.propertyName === "value" && vl(Xn)) {
    var t = [];
    la(t, Xn, e, fs(e)), Wu(qf, t);
  }
}
function ed(e, t, n) {
  e === "focusin" ? (So(), Dn = t, Xn = n, Dn.attachEvent("onpropertychange", sa)) : e === "focusout" && So();
}
function td(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return vl(Xn);
}
function nd(e, t) {
  if (e === "click") return vl(t);
}
function rd(e, t) {
  if (e === "input" || e === "change") return vl(t);
}
function ld(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var je = typeof Object.is == "function" ? Object.is : ld;
function Zn(e, t) {
  if (je(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var l = n[r];
    if (!si.call(t, l) || !je(e[l], t[l])) return !1;
  }
  return !0;
}
function wo(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function _o(e, t) {
  var n = wo(e);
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
    n = wo(n);
  }
}
function oa(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? oa(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function ua() {
  for (var e = window, t = $r(); t instanceof e.HTMLIFrameElement; ) {
    try {
      var n = typeof t.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) e = t.contentWindow;
    else break;
    t = $r(e.document);
  }
  return t;
}
function ws(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function id(e) {
  var t = ua(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && oa(n.ownerDocument.documentElement, n)) {
    if (r !== null && ws(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var l = n.textContent.length, i = Math.min(r.start, l);
        r = r.end === void 0 ? i : Math.min(r.end, l), !e.extend && i > r && (l = r, r = i, i = l), l = _o(n, i);
        var s = _o(
          n,
          r
        );
        l && s && (e.rangeCount !== 1 || e.anchorNode !== l.node || e.anchorOffset !== l.offset || e.focusNode !== s.node || e.focusOffset !== s.offset) && (t = t.createRange(), t.setStart(l.node, l.offset), e.removeAllRanges(), i > r ? (e.addRange(t), e.extend(s.node, s.offset)) : (t.setEnd(s.node, s.offset), e.addRange(t)));
      }
    }
    for (t = [], e = n; e = e.parentNode; ) e.nodeType === 1 && t.push({ element: e, left: e.scrollLeft, top: e.scrollTop });
    for (typeof n.focus == "function" && n.focus(), n = 0; n < t.length; n++) e = t[n], e.element.scrollLeft = e.left, e.element.scrollTop = e.top;
  }
}
var sd = Je && "documentMode" in document && 11 >= document.documentMode, Gt = null, Ci = null, jn = null, Oi = !1;
function ko(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  Oi || Gt == null || Gt !== $r(r) || (r = Gt, "selectionStart" in r && ws(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), jn && Zn(jn, r) || (jn = r, r = Zr(Ci, "onSelect"), 0 < r.length && (t = new vs("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = Gt)));
}
function _r(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var Xt = { animationend: _r("Animation", "AnimationEnd"), animationiteration: _r("Animation", "AnimationIteration"), animationstart: _r("Animation", "AnimationStart"), transitionend: _r("Transition", "TransitionEnd") }, Vl = {}, aa = {};
Je && (aa = document.createElement("div").style, "AnimationEvent" in window || (delete Xt.animationend.animation, delete Xt.animationiteration.animation, delete Xt.animationstart.animation), "TransitionEvent" in window || delete Xt.transitionend.transition);
function yl(e) {
  if (Vl[e]) return Vl[e];
  if (!Xt[e]) return e;
  var t = Xt[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in aa) return Vl[e] = t[n];
  return e;
}
var ca = yl("animationend"), fa = yl("animationiteration"), da = yl("animationstart"), ha = yl("transitionend"), pa = /* @__PURE__ */ new Map(), Eo = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function wt(e, t) {
  pa.set(e, t), jt(t, [e]);
}
for (var $l = 0; $l < Eo.length; $l++) {
  var Hl = Eo[$l], od = Hl.toLowerCase(), ud = Hl[0].toUpperCase() + Hl.slice(1);
  wt(od, "on" + ud);
}
wt(ca, "onAnimationEnd");
wt(fa, "onAnimationIteration");
wt(da, "onAnimationStart");
wt("dblclick", "onDoubleClick");
wt("focusin", "onFocus");
wt("focusout", "onBlur");
wt(ha, "onTransitionEnd");
cn("onMouseEnter", ["mouseout", "mouseover"]);
cn("onMouseLeave", ["mouseout", "mouseover"]);
cn("onPointerEnter", ["pointerout", "pointerover"]);
cn("onPointerLeave", ["pointerout", "pointerover"]);
jt("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
jt("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
jt("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
jt("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
jt("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
jt("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var Rn = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), ad = new Set("cancel close invalid load scroll toggle".split(" ").concat(Rn));
function xo(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, of(r, t, void 0, e), e.currentTarget = null;
}
function ma(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], l = r.event;
    r = r.listeners;
    e: {
      var i = void 0;
      if (t) for (var s = r.length - 1; 0 <= s; s--) {
        var o = r[s], u = o.instance, a = o.currentTarget;
        if (o = o.listener, u !== i && l.isPropagationStopped()) break e;
        xo(l, o, a), i = u;
      }
      else for (s = 0; s < r.length; s++) {
        if (o = r[s], u = o.instance, a = o.currentTarget, o = o.listener, u !== i && l.isPropagationStopped()) break e;
        xo(l, o, a), i = u;
      }
    }
  }
  if (Qr) throw e = _i, Qr = !1, _i = null, e;
}
function D(e, t) {
  var n = t[Pi];
  n === void 0 && (n = t[Pi] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (ga(t, e, 2, !1), n.add(r));
}
function Ql(e, t, n) {
  var r = 0;
  t && (r |= 4), ga(n, e, r, t);
}
var kr = "_reactListening" + Math.random().toString(36).slice(2);
function Jn(e) {
  if (!e[kr]) {
    e[kr] = !0, Eu.forEach(function(n) {
      n !== "selectionchange" && (ad.has(n) || Ql(n, !1, e), Ql(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[kr] || (t[kr] = !0, Ql("selectionchange", !1, t));
  }
}
function ga(e, t, n, r) {
  switch (bu(t)) {
    case 1:
      var l = Ef;
      break;
    case 4:
      l = xf;
      break;
    default:
      l = ms;
  }
  n = l.bind(null, t, n, e), l = void 0, !wi || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (l = !0), r ? l !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: l }) : e.addEventListener(t, n, !0) : l !== void 0 ? e.addEventListener(t, n, { passive: l }) : e.addEventListener(t, n, !1);
}
function Kl(e, t, n, r, l) {
  var i = r;
  if (!(t & 1) && !(t & 2) && r !== null) e: for (; ; ) {
    if (r === null) return;
    var s = r.tag;
    if (s === 3 || s === 4) {
      var o = r.stateNode.containerInfo;
      if (o === l || o.nodeType === 8 && o.parentNode === l) break;
      if (s === 4) for (s = r.return; s !== null; ) {
        var u = s.tag;
        if ((u === 3 || u === 4) && (u = s.stateNode.containerInfo, u === l || u.nodeType === 8 && u.parentNode === l)) return;
        s = s.return;
      }
      for (; o !== null; ) {
        if (s = Mt(o), s === null) return;
        if (u = s.tag, u === 5 || u === 6) {
          r = i = s;
          continue e;
        }
        o = o.parentNode;
      }
    }
    r = r.return;
  }
  Wu(function() {
    var a = i, d = fs(n), m = [];
    e: {
      var f = pa.get(e);
      if (f !== void 0) {
        var S = vs, v = e;
        switch (e) {
          case "keypress":
            if (Fr(n) === 0) break e;
          case "keydown":
          case "keyup":
            S = Wf;
            break;
          case "focusin":
            v = "focus", S = Wl;
            break;
          case "focusout":
            v = "blur", S = Wl;
            break;
          case "beforeblur":
          case "afterblur":
            S = Wl;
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
            S = fo;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            S = zf;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            S = Vf;
            break;
          case ca:
          case fa:
          case da:
            S = Lf;
            break;
          case ha:
            S = Hf;
            break;
          case "scroll":
            S = Cf;
            break;
          case "wheel":
            S = Kf;
            break;
          case "copy":
          case "cut":
          case "paste":
            S = If;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            S = po;
        }
        var g = (t & 4) !== 0, C = !g && e === "scroll", h = g ? f !== null ? f + "Capture" : null : f;
        g = [];
        for (var c = a, p; c !== null; ) {
          p = c;
          var y = p.stateNode;
          if (p.tag === 5 && y !== null && (p = y, h !== null && (y = Qn(c, h), y != null && g.push(qn(c, y, p)))), C) break;
          c = c.return;
        }
        0 < g.length && (f = new S(f, v, null, n, d), m.push({ event: f, listeners: g }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (f = e === "mouseover" || e === "pointerover", S = e === "mouseout" || e === "pointerout", f && n !== yi && (v = n.relatedTarget || n.fromElement) && (Mt(v) || v[qe])) break e;
        if ((S || f) && (f = d.window === d ? d : (f = d.ownerDocument) ? f.defaultView || f.parentWindow : window, S ? (v = n.relatedTarget || n.toElement, S = a, v = v ? Mt(v) : null, v !== null && (C = Wt(v), v !== C || v.tag !== 5 && v.tag !== 6) && (v = null)) : (S = null, v = a), S !== v)) {
          if (g = fo, y = "onMouseLeave", h = "onMouseEnter", c = "mouse", (e === "pointerout" || e === "pointerover") && (g = po, y = "onPointerLeave", h = "onPointerEnter", c = "pointer"), C = S == null ? f : Zt(S), p = v == null ? f : Zt(v), f = new g(y, c + "leave", S, n, d), f.target = C, f.relatedTarget = p, y = null, Mt(d) === a && (g = new g(h, c + "enter", v, n, d), g.target = p, g.relatedTarget = C, y = g), C = y, S && v) t: {
            for (g = S, h = v, c = 0, p = g; p; p = Ut(p)) c++;
            for (p = 0, y = h; y; y = Ut(y)) p++;
            for (; 0 < c - p; ) g = Ut(g), c--;
            for (; 0 < p - c; ) h = Ut(h), p--;
            for (; c--; ) {
              if (g === h || h !== null && g === h.alternate) break t;
              g = Ut(g), h = Ut(h);
            }
            g = null;
          }
          else g = null;
          S !== null && Co(m, f, S, g, !1), v !== null && C !== null && Co(m, C, v, g, !0);
        }
      }
      e: {
        if (f = a ? Zt(a) : window, S = f.nodeName && f.nodeName.toLowerCase(), S === "select" || S === "input" && f.type === "file") var w = bf;
        else if (vo(f)) if (ia) w = rd;
        else {
          w = td;
          var E = ed;
        }
        else (S = f.nodeName) && S.toLowerCase() === "input" && (f.type === "checkbox" || f.type === "radio") && (w = nd);
        if (w && (w = w(e, a))) {
          la(m, w, n, d);
          break e;
        }
        E && E(e, f, a), e === "focusout" && (E = f._wrapperState) && E.controlled && f.type === "number" && hi(f, "number", f.value);
      }
      switch (E = a ? Zt(a) : window, e) {
        case "focusin":
          (vo(E) || E.contentEditable === "true") && (Gt = E, Ci = a, jn = null);
          break;
        case "focusout":
          jn = Ci = Gt = null;
          break;
        case "mousedown":
          Oi = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          Oi = !1, ko(m, n, d);
          break;
        case "selectionchange":
          if (sd) break;
        case "keydown":
        case "keyup":
          ko(m, n, d);
      }
      var k;
      if (Ss) e: {
        switch (e) {
          case "compositionstart":
            var x = "onCompositionStart";
            break e;
          case "compositionend":
            x = "onCompositionEnd";
            break e;
          case "compositionupdate":
            x = "onCompositionUpdate";
            break e;
        }
        x = void 0;
      }
      else Yt ? na(e, n) && (x = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (x = "onCompositionStart");
      x && (ta && n.locale !== "ko" && (Yt || x !== "onCompositionStart" ? x === "onCompositionEnd" && Yt && (k = ea()) : (ut = d, gs = "value" in ut ? ut.value : ut.textContent, Yt = !0)), E = Zr(a, x), 0 < E.length && (x = new ho(x, e, null, n, d), m.push({ event: x, listeners: E }), k ? x.data = k : (k = ra(n), k !== null && (x.data = k)))), (k = Gf ? Xf(e, n) : Zf(e, n)) && (a = Zr(a, "onBeforeInput"), 0 < a.length && (d = new ho("onBeforeInput", "beforeinput", null, n, d), m.push({ event: d, listeners: a }), d.data = k));
    }
    ma(m, t);
  });
}
function qn(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function Zr(e, t) {
  for (var n = t + "Capture", r = []; e !== null; ) {
    var l = e, i = l.stateNode;
    l.tag === 5 && i !== null && (l = i, i = Qn(e, n), i != null && r.unshift(qn(e, i, l)), i = Qn(e, t), i != null && r.push(qn(e, i, l))), e = e.return;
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
function Co(e, t, n, r, l) {
  for (var i = t._reactName, s = []; n !== null && n !== r; ) {
    var o = n, u = o.alternate, a = o.stateNode;
    if (u !== null && u === r) break;
    o.tag === 5 && a !== null && (o = a, l ? (u = Qn(n, i), u != null && s.unshift(qn(n, u, o))) : l || (u = Qn(n, i), u != null && s.push(qn(n, u, o)))), n = n.return;
  }
  s.length !== 0 && e.push({ event: t, listeners: s });
}
var cd = /\r\n?/g, fd = /\u0000|\uFFFD/g;
function Oo(e) {
  return (typeof e == "string" ? e : "" + e).replace(cd, `
`).replace(fd, "");
}
function Er(e, t, n) {
  if (t = Oo(t), Oo(e) !== t && n) throw Error(_(425));
}
function Jr() {
}
var zi = null, Mi = null;
function Ti(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var Li = typeof setTimeout == "function" ? setTimeout : void 0, dd = typeof clearTimeout == "function" ? clearTimeout : void 0, zo = typeof Promise == "function" ? Promise : void 0, hd = typeof queueMicrotask == "function" ? queueMicrotask : typeof zo < "u" ? function(e) {
  return zo.resolve(null).then(e).catch(pd);
} : Li;
function pd(e) {
  setTimeout(function() {
    throw e;
  });
}
function Yl(e, t) {
  var n = t, r = 0;
  do {
    var l = n.nextSibling;
    if (e.removeChild(n), l && l.nodeType === 8) if (n = l.data, n === "/$") {
      if (r === 0) {
        e.removeChild(l), Gn(t);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = l;
  } while (n);
  Gn(t);
}
function ht(e) {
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
function Mo(e) {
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
var Sn = Math.random().toString(36).slice(2), $e = "__reactFiber$" + Sn, bn = "__reactProps$" + Sn, qe = "__reactContainer$" + Sn, Pi = "__reactEvents$" + Sn, md = "__reactListeners$" + Sn, gd = "__reactHandles$" + Sn;
function Mt(e) {
  var t = e[$e];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[qe] || n[$e]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = Mo(e); e !== null; ) {
        if (n = e[$e]) return n;
        e = Mo(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function ar(e) {
  return e = e[$e] || e[qe], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function Zt(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(_(33));
}
function Sl(e) {
  return e[bn] || null;
}
var Ii = [], Jt = -1;
function _t(e) {
  return { current: e };
}
function j(e) {
  0 > Jt || (e.current = Ii[Jt], Ii[Jt] = null, Jt--);
}
function A(e, t) {
  Jt++, Ii[Jt] = e.current, e.current = t;
}
var St = {}, ue = _t(St), ge = _t(!1), Rt = St;
function fn(e, t) {
  var n = e.type.contextTypes;
  if (!n) return St;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var l = {}, i;
  for (i in n) l[i] = t[i];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = l), l;
}
function ve(e) {
  return e = e.childContextTypes, e != null;
}
function qr() {
  j(ge), j(ue);
}
function To(e, t, n) {
  if (ue.current !== St) throw Error(_(168));
  A(ue, t), A(ge, n);
}
function va(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var l in r) if (!(l in t)) throw Error(_(108, bc(e) || "Unknown", l));
  return V({}, n, r);
}
function br(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || St, Rt = ue.current, A(ue, e), A(ge, ge.current), !0;
}
function Lo(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(_(169));
  n ? (e = va(e, t, Rt), r.__reactInternalMemoizedMergedChildContext = e, j(ge), j(ue), A(ue, e)) : j(ge), A(ge, n);
}
var Ye = null, wl = !1, Gl = !1;
function ya(e) {
  Ye === null ? Ye = [e] : Ye.push(e);
}
function vd(e) {
  wl = !0, ya(e);
}
function kt() {
  if (!Gl && Ye !== null) {
    Gl = !0;
    var e = 0, t = F;
    try {
      var n = Ye;
      for (F = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      Ye = null, wl = !1;
    } catch (l) {
      throw Ye !== null && (Ye = Ye.slice(e + 1)), $u(ds, kt), l;
    } finally {
      F = t, Gl = !1;
    }
  }
  return null;
}
var qt = [], bt = 0, el = null, tl = 0, Ce = [], Oe = 0, Nt = null, Ge = 1, Xe = "";
function Ct(e, t) {
  qt[bt++] = tl, qt[bt++] = el, el = e, tl = t;
}
function Sa(e, t, n) {
  Ce[Oe++] = Ge, Ce[Oe++] = Xe, Ce[Oe++] = Nt, Nt = e;
  var r = Ge;
  e = Xe;
  var l = 32 - Ae(r) - 1;
  r &= ~(1 << l), n += 1;
  var i = 32 - Ae(t) + l;
  if (30 < i) {
    var s = l - l % 5;
    i = (r & (1 << s) - 1).toString(32), r >>= s, l -= s, Ge = 1 << 32 - Ae(t) + l | n << l | r, Xe = i + e;
  } else Ge = 1 << i | n << l | r, Xe = e;
}
function _s(e) {
  e.return !== null && (Ct(e, 1), Sa(e, 1, 0));
}
function ks(e) {
  for (; e === el; ) el = qt[--bt], qt[bt] = null, tl = qt[--bt], qt[bt] = null;
  for (; e === Nt; ) Nt = Ce[--Oe], Ce[Oe] = null, Xe = Ce[--Oe], Ce[Oe] = null, Ge = Ce[--Oe], Ce[Oe] = null;
}
var _e = null, we = null, W = !1, Fe = null;
function wa(e, t) {
  var n = ze(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function Po(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, _e = e, we = ht(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, _e = e, we = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = Nt !== null ? { id: Ge, overflow: Xe } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = ze(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, _e = e, we = null, !0) : !1;
    default:
      return !1;
  }
}
function Ri(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function Ni(e) {
  if (W) {
    var t = we;
    if (t) {
      var n = t;
      if (!Po(e, t)) {
        if (Ri(e)) throw Error(_(418));
        t = ht(n.nextSibling);
        var r = _e;
        t && Po(e, t) ? wa(r, n) : (e.flags = e.flags & -4097 | 2, W = !1, _e = e);
      }
    } else {
      if (Ri(e)) throw Error(_(418));
      e.flags = e.flags & -4097 | 2, W = !1, _e = e;
    }
  }
}
function Io(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  _e = e;
}
function xr(e) {
  if (e !== _e) return !1;
  if (!W) return Io(e), W = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !Ti(e.type, e.memoizedProps)), t && (t = we)) {
    if (Ri(e)) throw _a(), Error(_(418));
    for (; t; ) wa(e, t), t = ht(t.nextSibling);
  }
  if (Io(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(_(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              we = ht(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      we = null;
    }
  } else we = _e ? ht(e.stateNode.nextSibling) : null;
  return !0;
}
function _a() {
  for (var e = we; e; ) e = ht(e.nextSibling);
}
function dn() {
  we = _e = null, W = !1;
}
function Es(e) {
  Fe === null ? Fe = [e] : Fe.push(e);
}
var yd = tt.ReactCurrentBatchConfig;
function Cn(e, t, n) {
  if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(_(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(_(147, e));
      var l = r, i = "" + e;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === i ? t.ref : (t = function(s) {
        var o = l.refs;
        s === null ? delete o[i] : o[i] = s;
      }, t._stringRef = i, t);
    }
    if (typeof e != "string") throw Error(_(284));
    if (!n._owner) throw Error(_(290, e));
  }
  return e;
}
function Cr(e, t) {
  throw e = Object.prototype.toString.call(t), Error(_(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
}
function Ro(e) {
  var t = e._init;
  return t(e._payload);
}
function ka(e) {
  function t(h, c) {
    if (e) {
      var p = h.deletions;
      p === null ? (h.deletions = [c], h.flags |= 16) : p.push(c);
    }
  }
  function n(h, c) {
    if (!e) return null;
    for (; c !== null; ) t(h, c), c = c.sibling;
    return null;
  }
  function r(h, c) {
    for (h = /* @__PURE__ */ new Map(); c !== null; ) c.key !== null ? h.set(c.key, c) : h.set(c.index, c), c = c.sibling;
    return h;
  }
  function l(h, c) {
    return h = vt(h, c), h.index = 0, h.sibling = null, h;
  }
  function i(h, c, p) {
    return h.index = p, e ? (p = h.alternate, p !== null ? (p = p.index, p < c ? (h.flags |= 2, c) : p) : (h.flags |= 2, c)) : (h.flags |= 1048576, c);
  }
  function s(h) {
    return e && h.alternate === null && (h.flags |= 2), h;
  }
  function o(h, c, p, y) {
    return c === null || c.tag !== 6 ? (c = ti(p, h.mode, y), c.return = h, c) : (c = l(c, p), c.return = h, c);
  }
  function u(h, c, p, y) {
    var w = p.type;
    return w === Kt ? d(h, c, p.props.children, y, p.key) : c !== null && (c.elementType === w || typeof w == "object" && w !== null && w.$$typeof === lt && Ro(w) === c.type) ? (y = l(c, p.props), y.ref = Cn(h, c, p), y.return = h, y) : (y = Vr(p.type, p.key, p.props, null, h.mode, y), y.ref = Cn(h, c, p), y.return = h, y);
  }
  function a(h, c, p, y) {
    return c === null || c.tag !== 4 || c.stateNode.containerInfo !== p.containerInfo || c.stateNode.implementation !== p.implementation ? (c = ni(p, h.mode, y), c.return = h, c) : (c = l(c, p.children || []), c.return = h, c);
  }
  function d(h, c, p, y, w) {
    return c === null || c.tag !== 7 ? (c = It(p, h.mode, y, w), c.return = h, c) : (c = l(c, p), c.return = h, c);
  }
  function m(h, c, p) {
    if (typeof c == "string" && c !== "" || typeof c == "number") return c = ti("" + c, h.mode, p), c.return = h, c;
    if (typeof c == "object" && c !== null) {
      switch (c.$$typeof) {
        case pr:
          return p = Vr(c.type, c.key, c.props, null, h.mode, p), p.ref = Cn(h, null, c), p.return = h, p;
        case Qt:
          return c = ni(c, h.mode, p), c.return = h, c;
        case lt:
          var y = c._init;
          return m(h, y(c._payload), p);
      }
      if (Pn(c) || wn(c)) return c = It(c, h.mode, p, null), c.return = h, c;
      Cr(h, c);
    }
    return null;
  }
  function f(h, c, p, y) {
    var w = c !== null ? c.key : null;
    if (typeof p == "string" && p !== "" || typeof p == "number") return w !== null ? null : o(h, c, "" + p, y);
    if (typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case pr:
          return p.key === w ? u(h, c, p, y) : null;
        case Qt:
          return p.key === w ? a(h, c, p, y) : null;
        case lt:
          return w = p._init, f(
            h,
            c,
            w(p._payload),
            y
          );
      }
      if (Pn(p) || wn(p)) return w !== null ? null : d(h, c, p, y, null);
      Cr(h, p);
    }
    return null;
  }
  function S(h, c, p, y, w) {
    if (typeof y == "string" && y !== "" || typeof y == "number") return h = h.get(p) || null, o(c, h, "" + y, w);
    if (typeof y == "object" && y !== null) {
      switch (y.$$typeof) {
        case pr:
          return h = h.get(y.key === null ? p : y.key) || null, u(c, h, y, w);
        case Qt:
          return h = h.get(y.key === null ? p : y.key) || null, a(c, h, y, w);
        case lt:
          var E = y._init;
          return S(h, c, p, E(y._payload), w);
      }
      if (Pn(y) || wn(y)) return h = h.get(p) || null, d(c, h, y, w, null);
      Cr(c, y);
    }
    return null;
  }
  function v(h, c, p, y) {
    for (var w = null, E = null, k = c, x = c = 0, I = null; k !== null && x < p.length; x++) {
      k.index > x ? (I = k, k = null) : I = k.sibling;
      var M = f(h, k, p[x], y);
      if (M === null) {
        k === null && (k = I);
        break;
      }
      e && k && M.alternate === null && t(h, k), c = i(M, c, x), E === null ? w = M : E.sibling = M, E = M, k = I;
    }
    if (x === p.length) return n(h, k), W && Ct(h, x), w;
    if (k === null) {
      for (; x < p.length; x++) k = m(h, p[x], y), k !== null && (c = i(k, c, x), E === null ? w = k : E.sibling = k, E = k);
      return W && Ct(h, x), w;
    }
    for (k = r(h, k); x < p.length; x++) I = S(k, h, x, p[x], y), I !== null && (e && I.alternate !== null && k.delete(I.key === null ? x : I.key), c = i(I, c, x), E === null ? w = I : E.sibling = I, E = I);
    return e && k.forEach(function(K) {
      return t(h, K);
    }), W && Ct(h, x), w;
  }
  function g(h, c, p, y) {
    var w = wn(p);
    if (typeof w != "function") throw Error(_(150));
    if (p = w.call(p), p == null) throw Error(_(151));
    for (var E = w = null, k = c, x = c = 0, I = null, M = p.next(); k !== null && !M.done; x++, M = p.next()) {
      k.index > x ? (I = k, k = null) : I = k.sibling;
      var K = f(h, k, M.value, y);
      if (K === null) {
        k === null && (k = I);
        break;
      }
      e && k && K.alternate === null && t(h, k), c = i(K, c, x), E === null ? w = K : E.sibling = K, E = K, k = I;
    }
    if (M.done) return n(
      h,
      k
    ), W && Ct(h, x), w;
    if (k === null) {
      for (; !M.done; x++, M = p.next()) M = m(h, M.value, y), M !== null && (c = i(M, c, x), E === null ? w = M : E.sibling = M, E = M);
      return W && Ct(h, x), w;
    }
    for (k = r(h, k); !M.done; x++, M = p.next()) M = S(k, h, x, M.value, y), M !== null && (e && M.alternate !== null && k.delete(M.key === null ? x : M.key), c = i(M, c, x), E === null ? w = M : E.sibling = M, E = M);
    return e && k.forEach(function(N) {
      return t(h, N);
    }), W && Ct(h, x), w;
  }
  function C(h, c, p, y) {
    if (typeof p == "object" && p !== null && p.type === Kt && p.key === null && (p = p.props.children), typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case pr:
          e: {
            for (var w = p.key, E = c; E !== null; ) {
              if (E.key === w) {
                if (w = p.type, w === Kt) {
                  if (E.tag === 7) {
                    n(h, E.sibling), c = l(E, p.props.children), c.return = h, h = c;
                    break e;
                  }
                } else if (E.elementType === w || typeof w == "object" && w !== null && w.$$typeof === lt && Ro(w) === E.type) {
                  n(h, E.sibling), c = l(E, p.props), c.ref = Cn(h, E, p), c.return = h, h = c;
                  break e;
                }
                n(h, E);
                break;
              } else t(h, E);
              E = E.sibling;
            }
            p.type === Kt ? (c = It(p.props.children, h.mode, y, p.key), c.return = h, h = c) : (y = Vr(p.type, p.key, p.props, null, h.mode, y), y.ref = Cn(h, c, p), y.return = h, h = y);
          }
          return s(h);
        case Qt:
          e: {
            for (E = p.key; c !== null; ) {
              if (c.key === E) if (c.tag === 4 && c.stateNode.containerInfo === p.containerInfo && c.stateNode.implementation === p.implementation) {
                n(h, c.sibling), c = l(c, p.children || []), c.return = h, h = c;
                break e;
              } else {
                n(h, c);
                break;
              }
              else t(h, c);
              c = c.sibling;
            }
            c = ni(p, h.mode, y), c.return = h, h = c;
          }
          return s(h);
        case lt:
          return E = p._init, C(h, c, E(p._payload), y);
      }
      if (Pn(p)) return v(h, c, p, y);
      if (wn(p)) return g(h, c, p, y);
      Cr(h, p);
    }
    return typeof p == "string" && p !== "" || typeof p == "number" ? (p = "" + p, c !== null && c.tag === 6 ? (n(h, c.sibling), c = l(c, p), c.return = h, h = c) : (n(h, c), c = ti(p, h.mode, y), c.return = h, h = c), s(h)) : n(h, c);
  }
  return C;
}
var hn = ka(!0), Ea = ka(!1), nl = _t(null), rl = null, en = null, xs = null;
function Cs() {
  xs = en = rl = null;
}
function Os(e) {
  var t = nl.current;
  j(nl), e._currentValue = t;
}
function Fi(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function un(e, t) {
  rl = e, xs = en = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (me = !0), e.firstContext = null);
}
function Te(e) {
  var t = e._currentValue;
  if (xs !== e) if (e = { context: e, memoizedValue: t, next: null }, en === null) {
    if (rl === null) throw Error(_(308));
    en = e, rl.dependencies = { lanes: 0, firstContext: e };
  } else en = en.next = e;
  return t;
}
var Tt = null;
function zs(e) {
  Tt === null ? Tt = [e] : Tt.push(e);
}
function xa(e, t, n, r) {
  var l = t.interleaved;
  return l === null ? (n.next = n, zs(t)) : (n.next = l.next, l.next = n), t.interleaved = n, be(e, r);
}
function be(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var it = !1;
function Ms(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function Ca(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function Ze(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function pt(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, R & 2) {
    var l = r.pending;
    return l === null ? t.next = t : (t.next = l.next, l.next = t), r.pending = t, be(e, n);
  }
  return l = r.interleaved, l === null ? (t.next = t, zs(r)) : (t.next = l.next, l.next = t), r.interleaved = t, be(e, n);
}
function Ar(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, hs(e, n);
  }
}
function No(e, t) {
  var n = e.updateQueue, r = e.alternate;
  if (r !== null && (r = r.updateQueue, n === r)) {
    var l = null, i = null;
    if (n = n.firstBaseUpdate, n !== null) {
      do {
        var s = { eventTime: n.eventTime, lane: n.lane, tag: n.tag, payload: n.payload, callback: n.callback, next: null };
        i === null ? l = i = s : i = i.next = s, n = n.next;
      } while (n !== null);
      i === null ? l = i = t : i = i.next = t;
    } else l = i = t;
    n = { baseState: r.baseState, firstBaseUpdate: l, lastBaseUpdate: i, shared: r.shared, effects: r.effects }, e.updateQueue = n;
    return;
  }
  e = n.lastBaseUpdate, e === null ? n.firstBaseUpdate = t : e.next = t, n.lastBaseUpdate = t;
}
function ll(e, t, n, r) {
  var l = e.updateQueue;
  it = !1;
  var i = l.firstBaseUpdate, s = l.lastBaseUpdate, o = l.shared.pending;
  if (o !== null) {
    l.shared.pending = null;
    var u = o, a = u.next;
    u.next = null, s === null ? i = a : s.next = a, s = u;
    var d = e.alternate;
    d !== null && (d = d.updateQueue, o = d.lastBaseUpdate, o !== s && (o === null ? d.firstBaseUpdate = a : o.next = a, d.lastBaseUpdate = u));
  }
  if (i !== null) {
    var m = l.baseState;
    s = 0, d = a = u = null, o = i;
    do {
      var f = o.lane, S = o.eventTime;
      if ((r & f) === f) {
        d !== null && (d = d.next = {
          eventTime: S,
          lane: 0,
          tag: o.tag,
          payload: o.payload,
          callback: o.callback,
          next: null
        });
        e: {
          var v = e, g = o;
          switch (f = t, S = n, g.tag) {
            case 1:
              if (v = g.payload, typeof v == "function") {
                m = v.call(S, m, f);
                break e;
              }
              m = v;
              break e;
            case 3:
              v.flags = v.flags & -65537 | 128;
            case 0:
              if (v = g.payload, f = typeof v == "function" ? v.call(S, m, f) : v, f == null) break e;
              m = V({}, m, f);
              break e;
            case 2:
              it = !0;
          }
        }
        o.callback !== null && o.lane !== 0 && (e.flags |= 64, f = l.effects, f === null ? l.effects = [o] : f.push(o));
      } else S = { eventTime: S, lane: f, tag: o.tag, payload: o.payload, callback: o.callback, next: null }, d === null ? (a = d = S, u = m) : d = d.next = S, s |= f;
      if (o = o.next, o === null) {
        if (o = l.shared.pending, o === null) break;
        f = o, o = f.next, f.next = null, l.lastBaseUpdate = f, l.shared.pending = null;
      }
    } while (!0);
    if (d === null && (u = m), l.baseState = u, l.firstBaseUpdate = a, l.lastBaseUpdate = d, t = l.shared.interleaved, t !== null) {
      l = t;
      do
        s |= l.lane, l = l.next;
      while (l !== t);
    } else i === null && (l.shared.lanes = 0);
    At |= s, e.lanes = s, e.memoizedState = m;
  }
}
function Fo(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], l = r.callback;
    if (l !== null) {
      if (r.callback = null, r = n, typeof l != "function") throw Error(_(191, l));
      l.call(r);
    }
  }
}
var cr = {}, Qe = _t(cr), er = _t(cr), tr = _t(cr);
function Lt(e) {
  if (e === cr) throw Error(_(174));
  return e;
}
function Ts(e, t) {
  switch (A(tr, t), A(er, e), A(Qe, cr), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : mi(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = mi(t, e);
  }
  j(Qe), A(Qe, t);
}
function pn() {
  j(Qe), j(er), j(tr);
}
function Oa(e) {
  Lt(tr.current);
  var t = Lt(Qe.current), n = mi(t, e.type);
  t !== n && (A(er, e), A(Qe, n));
}
function Ls(e) {
  er.current === e && (j(Qe), j(er));
}
var B = _t(0);
function il(e) {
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
var Xl = [];
function Ps() {
  for (var e = 0; e < Xl.length; e++) Xl[e]._workInProgressVersionPrimary = null;
  Xl.length = 0;
}
var Dr = tt.ReactCurrentDispatcher, Zl = tt.ReactCurrentBatchConfig, Ft = 0, U = null, G = null, q = null, sl = !1, Wn = !1, nr = 0, Sd = 0;
function ie() {
  throw Error(_(321));
}
function Is(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!je(e[n], t[n])) return !1;
  return !0;
}
function Rs(e, t, n, r, l, i) {
  if (Ft = i, U = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, Dr.current = e === null || e.memoizedState === null ? Ed : xd, e = n(r, l), Wn) {
    i = 0;
    do {
      if (Wn = !1, nr = 0, 25 <= i) throw Error(_(301));
      i += 1, q = G = null, t.updateQueue = null, Dr.current = Cd, e = n(r, l);
    } while (Wn);
  }
  if (Dr.current = ol, t = G !== null && G.next !== null, Ft = 0, q = G = U = null, sl = !1, t) throw Error(_(300));
  return e;
}
function Ns() {
  var e = nr !== 0;
  return nr = 0, e;
}
function Ue() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return q === null ? U.memoizedState = q = e : q = q.next = e, q;
}
function Le() {
  if (G === null) {
    var e = U.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = G.next;
  var t = q === null ? U.memoizedState : q.next;
  if (t !== null) q = t, G = e;
  else {
    if (e === null) throw Error(_(310));
    G = e, e = { memoizedState: G.memoizedState, baseState: G.baseState, baseQueue: G.baseQueue, queue: G.queue, next: null }, q === null ? U.memoizedState = q = e : q = q.next = e;
  }
  return q;
}
function rr(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function Jl(e) {
  var t = Le(), n = t.queue;
  if (n === null) throw Error(_(311));
  n.lastRenderedReducer = e;
  var r = G, l = r.baseQueue, i = n.pending;
  if (i !== null) {
    if (l !== null) {
      var s = l.next;
      l.next = i.next, i.next = s;
    }
    r.baseQueue = l = i, n.pending = null;
  }
  if (l !== null) {
    i = l.next, r = r.baseState;
    var o = s = null, u = null, a = i;
    do {
      var d = a.lane;
      if ((Ft & d) === d) u !== null && (u = u.next = { lane: 0, action: a.action, hasEagerState: a.hasEagerState, eagerState: a.eagerState, next: null }), r = a.hasEagerState ? a.eagerState : e(r, a.action);
      else {
        var m = {
          lane: d,
          action: a.action,
          hasEagerState: a.hasEagerState,
          eagerState: a.eagerState,
          next: null
        };
        u === null ? (o = u = m, s = r) : u = u.next = m, U.lanes |= d, At |= d;
      }
      a = a.next;
    } while (a !== null && a !== i);
    u === null ? s = r : u.next = o, je(r, t.memoizedState) || (me = !0), t.memoizedState = r, t.baseState = s, t.baseQueue = u, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    l = e;
    do
      i = l.lane, U.lanes |= i, At |= i, l = l.next;
    while (l !== e);
  } else l === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function ql(e) {
  var t = Le(), n = t.queue;
  if (n === null) throw Error(_(311));
  n.lastRenderedReducer = e;
  var r = n.dispatch, l = n.pending, i = t.memoizedState;
  if (l !== null) {
    n.pending = null;
    var s = l = l.next;
    do
      i = e(i, s.action), s = s.next;
    while (s !== l);
    je(i, t.memoizedState) || (me = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), n.lastRenderedState = i;
  }
  return [i, r];
}
function za() {
}
function Ma(e, t) {
  var n = U, r = Le(), l = t(), i = !je(r.memoizedState, l);
  if (i && (r.memoizedState = l, me = !0), r = r.queue, Fs(Pa.bind(null, n, r, e), [e]), r.getSnapshot !== t || i || q !== null && q.memoizedState.tag & 1) {
    if (n.flags |= 2048, lr(9, La.bind(null, n, r, l, t), void 0, null), b === null) throw Error(_(349));
    Ft & 30 || Ta(n, t, l);
  }
  return l;
}
function Ta(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = U.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, U.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function La(e, t, n, r) {
  t.value = n, t.getSnapshot = r, Ia(t) && Ra(e);
}
function Pa(e, t, n) {
  return n(function() {
    Ia(t) && Ra(e);
  });
}
function Ia(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !je(e, n);
  } catch {
    return !0;
  }
}
function Ra(e) {
  var t = be(e, 1);
  t !== null && De(t, e, 1, -1);
}
function Ao(e) {
  var t = Ue();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: rr, lastRenderedState: e }, t.queue = e, e = e.dispatch = kd.bind(null, U, e), [t.memoizedState, e];
}
function lr(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = U.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, U.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function Na() {
  return Le().memoizedState;
}
function jr(e, t, n, r) {
  var l = Ue();
  U.flags |= e, l.memoizedState = lr(1 | t, n, void 0, r === void 0 ? null : r);
}
function _l(e, t, n, r) {
  var l = Le();
  r = r === void 0 ? null : r;
  var i = void 0;
  if (G !== null) {
    var s = G.memoizedState;
    if (i = s.destroy, r !== null && Is(r, s.deps)) {
      l.memoizedState = lr(t, n, i, r);
      return;
    }
  }
  U.flags |= e, l.memoizedState = lr(1 | t, n, i, r);
}
function Do(e, t) {
  return jr(8390656, 8, e, t);
}
function Fs(e, t) {
  return _l(2048, 8, e, t);
}
function Fa(e, t) {
  return _l(4, 2, e, t);
}
function Aa(e, t) {
  return _l(4, 4, e, t);
}
function Da(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function ja(e, t, n) {
  return n = n != null ? n.concat([e]) : null, _l(4, 4, Da.bind(null, t, e), n);
}
function As() {
}
function Wa(e, t) {
  var n = Le();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Is(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function Ba(e, t) {
  var n = Le();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Is(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function Ua(e, t, n) {
  return Ft & 21 ? (je(n, t) || (n = Ku(), U.lanes |= n, At |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, me = !0), e.memoizedState = n);
}
function wd(e, t) {
  var n = F;
  F = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = Zl.transition;
  Zl.transition = {};
  try {
    e(!1), t();
  } finally {
    F = n, Zl.transition = r;
  }
}
function Va() {
  return Le().memoizedState;
}
function _d(e, t, n) {
  var r = gt(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, $a(e)) Ha(t, n);
  else if (n = xa(e, t, n, r), n !== null) {
    var l = fe();
    De(n, e, r, l), Qa(n, t, r);
  }
}
function kd(e, t, n) {
  var r = gt(e), l = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if ($a(e)) Ha(t, l);
  else {
    var i = e.alternate;
    if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null)) try {
      var s = t.lastRenderedState, o = i(s, n);
      if (l.hasEagerState = !0, l.eagerState = o, je(o, s)) {
        var u = t.interleaved;
        u === null ? (l.next = l, zs(t)) : (l.next = u.next, u.next = l), t.interleaved = l;
        return;
      }
    } catch {
    } finally {
    }
    n = xa(e, t, l, r), n !== null && (l = fe(), De(n, e, r, l), Qa(n, t, r));
  }
}
function $a(e) {
  var t = e.alternate;
  return e === U || t !== null && t === U;
}
function Ha(e, t) {
  Wn = sl = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Qa(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, hs(e, n);
  }
}
var ol = { readContext: Te, useCallback: ie, useContext: ie, useEffect: ie, useImperativeHandle: ie, useInsertionEffect: ie, useLayoutEffect: ie, useMemo: ie, useReducer: ie, useRef: ie, useState: ie, useDebugValue: ie, useDeferredValue: ie, useTransition: ie, useMutableSource: ie, useSyncExternalStore: ie, useId: ie, unstable_isNewReconciler: !1 }, Ed = { readContext: Te, useCallback: function(e, t) {
  return Ue().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: Te, useEffect: Do, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, jr(
    4194308,
    4,
    Da.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return jr(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return jr(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = Ue();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = Ue();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = _d.bind(null, U, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = Ue();
  return e = { current: e }, t.memoizedState = e;
}, useState: Ao, useDebugValue: As, useDeferredValue: function(e) {
  return Ue().memoizedState = e;
}, useTransition: function() {
  var e = Ao(!1), t = e[0];
  return e = wd.bind(null, e[1]), Ue().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = U, l = Ue();
  if (W) {
    if (n === void 0) throw Error(_(407));
    n = n();
  } else {
    if (n = t(), b === null) throw Error(_(349));
    Ft & 30 || Ta(r, t, n);
  }
  l.memoizedState = n;
  var i = { value: n, getSnapshot: t };
  return l.queue = i, Do(Pa.bind(
    null,
    r,
    i,
    e
  ), [e]), r.flags |= 2048, lr(9, La.bind(null, r, i, n, t), void 0, null), n;
}, useId: function() {
  var e = Ue(), t = b.identifierPrefix;
  if (W) {
    var n = Xe, r = Ge;
    n = (r & ~(1 << 32 - Ae(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = nr++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = Sd++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, xd = {
  readContext: Te,
  useCallback: Wa,
  useContext: Te,
  useEffect: Fs,
  useImperativeHandle: ja,
  useInsertionEffect: Fa,
  useLayoutEffect: Aa,
  useMemo: Ba,
  useReducer: Jl,
  useRef: Na,
  useState: function() {
    return Jl(rr);
  },
  useDebugValue: As,
  useDeferredValue: function(e) {
    var t = Le();
    return Ua(t, G.memoizedState, e);
  },
  useTransition: function() {
    var e = Jl(rr)[0], t = Le().memoizedState;
    return [e, t];
  },
  useMutableSource: za,
  useSyncExternalStore: Ma,
  useId: Va,
  unstable_isNewReconciler: !1
}, Cd = { readContext: Te, useCallback: Wa, useContext: Te, useEffect: Fs, useImperativeHandle: ja, useInsertionEffect: Fa, useLayoutEffect: Aa, useMemo: Ba, useReducer: ql, useRef: Na, useState: function() {
  return ql(rr);
}, useDebugValue: As, useDeferredValue: function(e) {
  var t = Le();
  return G === null ? t.memoizedState = e : Ua(t, G.memoizedState, e);
}, useTransition: function() {
  var e = ql(rr)[0], t = Le().memoizedState;
  return [e, t];
}, useMutableSource: za, useSyncExternalStore: Ma, useId: Va, unstable_isNewReconciler: !1 };
function Re(e, t) {
  if (e && e.defaultProps) {
    t = V({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function Ai(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : V({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var kl = { isMounted: function(e) {
  return (e = e._reactInternals) ? Wt(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = fe(), l = gt(e), i = Ze(r, l);
  i.payload = t, n != null && (i.callback = n), t = pt(e, i, l), t !== null && (De(t, e, l, r), Ar(t, e, l));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = fe(), l = gt(e), i = Ze(r, l);
  i.tag = 1, i.payload = t, n != null && (i.callback = n), t = pt(e, i, l), t !== null && (De(t, e, l, r), Ar(t, e, l));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = fe(), r = gt(e), l = Ze(n, r);
  l.tag = 2, t != null && (l.callback = t), t = pt(e, l, r), t !== null && (De(t, e, r, n), Ar(t, e, r));
} };
function jo(e, t, n, r, l, i, s) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, i, s) : t.prototype && t.prototype.isPureReactComponent ? !Zn(n, r) || !Zn(l, i) : !0;
}
function Ka(e, t, n) {
  var r = !1, l = St, i = t.contextType;
  return typeof i == "object" && i !== null ? i = Te(i) : (l = ve(t) ? Rt : ue.current, r = t.contextTypes, i = (r = r != null) ? fn(e, l) : St), t = new t(n, i), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = kl, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = l, e.__reactInternalMemoizedMaskedChildContext = i), t;
}
function Wo(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && kl.enqueueReplaceState(t, t.state, null);
}
function Di(e, t, n, r) {
  var l = e.stateNode;
  l.props = n, l.state = e.memoizedState, l.refs = {}, Ms(e);
  var i = t.contextType;
  typeof i == "object" && i !== null ? l.context = Te(i) : (i = ve(t) ? Rt : ue.current, l.context = fn(e, i)), l.state = e.memoizedState, i = t.getDerivedStateFromProps, typeof i == "function" && (Ai(e, t, i, n), l.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof l.getSnapshotBeforeUpdate == "function" || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (t = l.state, typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount(), t !== l.state && kl.enqueueReplaceState(l, l.state, null), ll(e, n, l, r), l.state = e.memoizedState), typeof l.componentDidMount == "function" && (e.flags |= 4194308);
}
function mn(e, t) {
  try {
    var n = "", r = t;
    do
      n += qc(r), r = r.return;
    while (r);
    var l = n;
  } catch (i) {
    l = `
Error generating stack: ` + i.message + `
` + i.stack;
  }
  return { value: e, source: t, stack: l, digest: null };
}
function bl(e, t, n) {
  return { value: e, source: null, stack: n ?? null, digest: t ?? null };
}
function ji(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var Od = typeof WeakMap == "function" ? WeakMap : Map;
function Ya(e, t, n) {
  n = Ze(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    al || (al = !0, Gi = r), ji(e, t);
  }, n;
}
function Ga(e, t, n) {
  n = Ze(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var l = t.value;
    n.payload = function() {
      return r(l);
    }, n.callback = function() {
      ji(e, t);
    };
  }
  var i = e.stateNode;
  return i !== null && typeof i.componentDidCatch == "function" && (n.callback = function() {
    ji(e, t), typeof r != "function" && (mt === null ? mt = /* @__PURE__ */ new Set([this]) : mt.add(this));
    var s = t.stack;
    this.componentDidCatch(t.value, { componentStack: s !== null ? s : "" });
  }), n;
}
function Bo(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new Od();
    var l = /* @__PURE__ */ new Set();
    r.set(t, l);
  } else l = r.get(t), l === void 0 && (l = /* @__PURE__ */ new Set(), r.set(t, l));
  l.has(n) || (l.add(n), e = Bd.bind(null, e, t, n), t.then(e, e));
}
function Uo(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function Vo(e, t, n, r, l) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = l, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = Ze(-1, 1), t.tag = 2, pt(n, t, 1))), n.lanes |= 1), e);
}
var zd = tt.ReactCurrentOwner, me = !1;
function ce(e, t, n, r) {
  t.child = e === null ? Ea(t, null, n, r) : hn(t, e.child, n, r);
}
function $o(e, t, n, r, l) {
  n = n.render;
  var i = t.ref;
  return un(t, l), r = Rs(e, t, n, r, i, l), n = Ns(), e !== null && !me ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l, et(e, t, l)) : (W && n && _s(t), t.flags |= 1, ce(e, t, r, l), t.child);
}
function Ho(e, t, n, r, l) {
  if (e === null) {
    var i = n.type;
    return typeof i == "function" && !Hs(i) && i.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = i, Xa(e, t, i, r, l)) : (e = Vr(n.type, null, r, t, t.mode, l), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (i = e.child, !(e.lanes & l)) {
    var s = i.memoizedProps;
    if (n = n.compare, n = n !== null ? n : Zn, n(s, r) && e.ref === t.ref) return et(e, t, l);
  }
  return t.flags |= 1, e = vt(i, r), e.ref = t.ref, e.return = t, t.child = e;
}
function Xa(e, t, n, r, l) {
  if (e !== null) {
    var i = e.memoizedProps;
    if (Zn(i, r) && e.ref === t.ref) if (me = !1, t.pendingProps = r = i, (e.lanes & l) !== 0) e.flags & 131072 && (me = !0);
    else return t.lanes = e.lanes, et(e, t, l);
  }
  return Wi(e, t, n, r, l);
}
function Za(e, t, n) {
  var r = t.pendingProps, l = r.children, i = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, A(nn, Se), Se |= n;
  else {
    if (!(n & 1073741824)) return e = i !== null ? i.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, A(nn, Se), Se |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = i !== null ? i.baseLanes : n, A(nn, Se), Se |= r;
  }
  else i !== null ? (r = i.baseLanes | n, t.memoizedState = null) : r = n, A(nn, Se), Se |= r;
  return ce(e, t, l, n), t.child;
}
function Ja(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function Wi(e, t, n, r, l) {
  var i = ve(n) ? Rt : ue.current;
  return i = fn(t, i), un(t, l), n = Rs(e, t, n, r, i, l), r = Ns(), e !== null && !me ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l, et(e, t, l)) : (W && r && _s(t), t.flags |= 1, ce(e, t, n, l), t.child);
}
function Qo(e, t, n, r, l) {
  if (ve(n)) {
    var i = !0;
    br(t);
  } else i = !1;
  if (un(t, l), t.stateNode === null) Wr(e, t), Ka(t, n, r), Di(t, n, r, l), r = !0;
  else if (e === null) {
    var s = t.stateNode, o = t.memoizedProps;
    s.props = o;
    var u = s.context, a = n.contextType;
    typeof a == "object" && a !== null ? a = Te(a) : (a = ve(n) ? Rt : ue.current, a = fn(t, a));
    var d = n.getDerivedStateFromProps, m = typeof d == "function" || typeof s.getSnapshotBeforeUpdate == "function";
    m || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== r || u !== a) && Wo(t, s, r, a), it = !1;
    var f = t.memoizedState;
    s.state = f, ll(t, r, s, l), u = t.memoizedState, o !== r || f !== u || ge.current || it ? (typeof d == "function" && (Ai(t, n, d, r), u = t.memoizedState), (o = it || jo(t, n, o, r, f, u, a)) ? (m || typeof s.UNSAFE_componentWillMount != "function" && typeof s.componentWillMount != "function" || (typeof s.componentWillMount == "function" && s.componentWillMount(), typeof s.UNSAFE_componentWillMount == "function" && s.UNSAFE_componentWillMount()), typeof s.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof s.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = u), s.props = r, s.state = u, s.context = a, r = o) : (typeof s.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    s = t.stateNode, Ca(e, t), o = t.memoizedProps, a = t.type === t.elementType ? o : Re(t.type, o), s.props = a, m = t.pendingProps, f = s.context, u = n.contextType, typeof u == "object" && u !== null ? u = Te(u) : (u = ve(n) ? Rt : ue.current, u = fn(t, u));
    var S = n.getDerivedStateFromProps;
    (d = typeof S == "function" || typeof s.getSnapshotBeforeUpdate == "function") || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== m || f !== u) && Wo(t, s, r, u), it = !1, f = t.memoizedState, s.state = f, ll(t, r, s, l);
    var v = t.memoizedState;
    o !== m || f !== v || ge.current || it ? (typeof S == "function" && (Ai(t, n, S, r), v = t.memoizedState), (a = it || jo(t, n, a, r, f, v, u) || !1) ? (d || typeof s.UNSAFE_componentWillUpdate != "function" && typeof s.componentWillUpdate != "function" || (typeof s.componentWillUpdate == "function" && s.componentWillUpdate(r, v, u), typeof s.UNSAFE_componentWillUpdate == "function" && s.UNSAFE_componentWillUpdate(r, v, u)), typeof s.componentDidUpdate == "function" && (t.flags |= 4), typeof s.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof s.componentDidUpdate != "function" || o === e.memoizedProps && f === e.memoizedState || (t.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === e.memoizedProps && f === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = v), s.props = r, s.state = v, s.context = u, r = a) : (typeof s.componentDidUpdate != "function" || o === e.memoizedProps && f === e.memoizedState || (t.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === e.memoizedProps && f === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return Bi(e, t, n, r, i, l);
}
function Bi(e, t, n, r, l, i) {
  Ja(e, t);
  var s = (t.flags & 128) !== 0;
  if (!r && !s) return l && Lo(t, n, !1), et(e, t, i);
  r = t.stateNode, zd.current = t;
  var o = s && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && s ? (t.child = hn(t, e.child, null, i), t.child = hn(t, null, o, i)) : ce(e, t, o, i), t.memoizedState = r.state, l && Lo(t, n, !0), t.child;
}
function qa(e) {
  var t = e.stateNode;
  t.pendingContext ? To(e, t.pendingContext, t.pendingContext !== t.context) : t.context && To(e, t.context, !1), Ts(e, t.containerInfo);
}
function Ko(e, t, n, r, l) {
  return dn(), Es(l), t.flags |= 256, ce(e, t, n, r), t.child;
}
var Ui = { dehydrated: null, treeContext: null, retryLane: 0 };
function Vi(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function ba(e, t, n) {
  var r = t.pendingProps, l = B.current, i = !1, s = (t.flags & 128) !== 0, o;
  if ((o = s) || (o = e !== null && e.memoizedState === null ? !1 : (l & 2) !== 0), o ? (i = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (l |= 1), A(B, l & 1), e === null)
    return Ni(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (s = r.children, e = r.fallback, i ? (r = t.mode, i = t.child, s = { mode: "hidden", children: s }, !(r & 1) && i !== null ? (i.childLanes = 0, i.pendingProps = s) : i = Cl(s, r, 0, null), e = It(e, r, n, null), i.return = t, e.return = t, i.sibling = e, t.child = i, t.child.memoizedState = Vi(n), t.memoizedState = Ui, e) : Ds(t, s));
  if (l = e.memoizedState, l !== null && (o = l.dehydrated, o !== null)) return Md(e, t, s, r, o, l, n);
  if (i) {
    i = r.fallback, s = t.mode, l = e.child, o = l.sibling;
    var u = { mode: "hidden", children: r.children };
    return !(s & 1) && t.child !== l ? (r = t.child, r.childLanes = 0, r.pendingProps = u, t.deletions = null) : (r = vt(l, u), r.subtreeFlags = l.subtreeFlags & 14680064), o !== null ? i = vt(o, i) : (i = It(i, s, n, null), i.flags |= 2), i.return = t, r.return = t, r.sibling = i, t.child = r, r = i, i = t.child, s = e.child.memoizedState, s = s === null ? Vi(n) : { baseLanes: s.baseLanes | n, cachePool: null, transitions: s.transitions }, i.memoizedState = s, i.childLanes = e.childLanes & ~n, t.memoizedState = Ui, r;
  }
  return i = e.child, e = i.sibling, r = vt(i, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function Ds(e, t) {
  return t = Cl({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function Or(e, t, n, r) {
  return r !== null && Es(r), hn(t, e.child, null, n), e = Ds(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function Md(e, t, n, r, l, i, s) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = bl(Error(_(422))), Or(e, t, s, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (i = r.fallback, l = t.mode, r = Cl({ mode: "visible", children: r.children }, l, 0, null), i = It(i, l, s, null), i.flags |= 2, r.return = t, i.return = t, r.sibling = i, t.child = r, t.mode & 1 && hn(t, e.child, null, s), t.child.memoizedState = Vi(s), t.memoizedState = Ui, i);
  if (!(t.mode & 1)) return Or(e, t, s, null);
  if (l.data === "$!") {
    if (r = l.nextSibling && l.nextSibling.dataset, r) var o = r.dgst;
    return r = o, i = Error(_(419)), r = bl(i, r, void 0), Or(e, t, s, r);
  }
  if (o = (s & e.childLanes) !== 0, me || o) {
    if (r = b, r !== null) {
      switch (s & -s) {
        case 4:
          l = 2;
          break;
        case 16:
          l = 8;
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
          l = 32;
          break;
        case 536870912:
          l = 268435456;
          break;
        default:
          l = 0;
      }
      l = l & (r.suspendedLanes | s) ? 0 : l, l !== 0 && l !== i.retryLane && (i.retryLane = l, be(e, l), De(r, e, l, -1));
    }
    return $s(), r = bl(Error(_(421))), Or(e, t, s, r);
  }
  return l.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Ud.bind(null, e), l._reactRetry = t, null) : (e = i.treeContext, we = ht(l.nextSibling), _e = t, W = !0, Fe = null, e !== null && (Ce[Oe++] = Ge, Ce[Oe++] = Xe, Ce[Oe++] = Nt, Ge = e.id, Xe = e.overflow, Nt = t), t = Ds(t, r.children), t.flags |= 4096, t);
}
function Yo(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), Fi(e.return, t, n);
}
function ei(e, t, n, r, l) {
  var i = e.memoizedState;
  i === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: l } : (i.isBackwards = t, i.rendering = null, i.renderingStartTime = 0, i.last = r, i.tail = n, i.tailMode = l);
}
function ec(e, t, n) {
  var r = t.pendingProps, l = r.revealOrder, i = r.tail;
  if (ce(e, t, r.children, n), r = B.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && Yo(e, n, t);
      else if (e.tag === 19) Yo(e, n, t);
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
  if (A(B, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (l) {
    case "forwards":
      for (n = t.child, l = null; n !== null; ) e = n.alternate, e !== null && il(e) === null && (l = n), n = n.sibling;
      n = l, n === null ? (l = t.child, t.child = null) : (l = n.sibling, n.sibling = null), ei(t, !1, l, n, i);
      break;
    case "backwards":
      for (n = null, l = t.child, t.child = null; l !== null; ) {
        if (e = l.alternate, e !== null && il(e) === null) {
          t.child = l;
          break;
        }
        e = l.sibling, l.sibling = n, n = l, l = e;
      }
      ei(t, !0, n, null, i);
      break;
    case "together":
      ei(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function Wr(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function et(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), At |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(_(153));
  if (t.child !== null) {
    for (e = t.child, n = vt(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = vt(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function Td(e, t, n) {
  switch (t.tag) {
    case 3:
      qa(t), dn();
      break;
    case 5:
      Oa(t);
      break;
    case 1:
      ve(t.type) && br(t);
      break;
    case 4:
      Ts(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, l = t.memoizedProps.value;
      A(nl, r._currentValue), r._currentValue = l;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (A(B, B.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? ba(e, t, n) : (A(B, B.current & 1), e = et(e, t, n), e !== null ? e.sibling : null);
      A(B, B.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return ec(e, t, n);
        t.flags |= 128;
      }
      if (l = t.memoizedState, l !== null && (l.rendering = null, l.tail = null, l.lastEffect = null), A(B, B.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, Za(e, t, n);
  }
  return et(e, t, n);
}
var tc, $i, nc, rc;
tc = function(e, t) {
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
$i = function() {
};
nc = function(e, t, n, r) {
  var l = e.memoizedProps;
  if (l !== r) {
    e = t.stateNode, Lt(Qe.current);
    var i = null;
    switch (n) {
      case "input":
        l = fi(e, l), r = fi(e, r), i = [];
        break;
      case "select":
        l = V({}, l, { value: void 0 }), r = V({}, r, { value: void 0 }), i = [];
        break;
      case "textarea":
        l = pi(e, l), r = pi(e, r), i = [];
        break;
      default:
        typeof l.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Jr);
    }
    gi(n, r);
    var s;
    n = null;
    for (a in l) if (!r.hasOwnProperty(a) && l.hasOwnProperty(a) && l[a] != null) if (a === "style") {
      var o = l[a];
      for (s in o) o.hasOwnProperty(s) && (n || (n = {}), n[s] = "");
    } else a !== "dangerouslySetInnerHTML" && a !== "children" && a !== "suppressContentEditableWarning" && a !== "suppressHydrationWarning" && a !== "autoFocus" && ($n.hasOwnProperty(a) ? i || (i = []) : (i = i || []).push(a, null));
    for (a in r) {
      var u = r[a];
      if (o = l != null ? l[a] : void 0, r.hasOwnProperty(a) && u !== o && (u != null || o != null)) if (a === "style") if (o) {
        for (s in o) !o.hasOwnProperty(s) || u && u.hasOwnProperty(s) || (n || (n = {}), n[s] = "");
        for (s in u) u.hasOwnProperty(s) && o[s] !== u[s] && (n || (n = {}), n[s] = u[s]);
      } else n || (i || (i = []), i.push(
        a,
        n
      )), n = u;
      else a === "dangerouslySetInnerHTML" ? (u = u ? u.__html : void 0, o = o ? o.__html : void 0, u != null && o !== u && (i = i || []).push(a, u)) : a === "children" ? typeof u != "string" && typeof u != "number" || (i = i || []).push(a, "" + u) : a !== "suppressContentEditableWarning" && a !== "suppressHydrationWarning" && ($n.hasOwnProperty(a) ? (u != null && a === "onScroll" && D("scroll", e), i || o === u || (i = [])) : (i = i || []).push(a, u));
    }
    n && (i = i || []).push("style", n);
    var a = i;
    (t.updateQueue = a) && (t.flags |= 4);
  }
};
rc = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function On(e, t) {
  if (!W) switch (e.tailMode) {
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
function se(e) {
  var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
  if (t) for (var l = e.child; l !== null; ) n |= l.lanes | l.childLanes, r |= l.subtreeFlags & 14680064, r |= l.flags & 14680064, l.return = e, l = l.sibling;
  else for (l = e.child; l !== null; ) n |= l.lanes | l.childLanes, r |= l.subtreeFlags, r |= l.flags, l.return = e, l = l.sibling;
  return e.subtreeFlags |= r, e.childLanes = n, t;
}
function Ld(e, t, n) {
  var r = t.pendingProps;
  switch (ks(t), t.tag) {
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
      return se(t), null;
    case 1:
      return ve(t.type) && qr(), se(t), null;
    case 3:
      return r = t.stateNode, pn(), j(ge), j(ue), Ps(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (xr(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Fe !== null && (Ji(Fe), Fe = null))), $i(e, t), se(t), null;
    case 5:
      Ls(t);
      var l = Lt(tr.current);
      if (n = t.type, e !== null && t.stateNode != null) nc(e, t, n, r, l), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(_(166));
          return se(t), null;
        }
        if (e = Lt(Qe.current), xr(t)) {
          r = t.stateNode, n = t.type;
          var i = t.memoizedProps;
          switch (r[$e] = t, r[bn] = i, e = (t.mode & 1) !== 0, n) {
            case "dialog":
              D("cancel", r), D("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              D("load", r);
              break;
            case "video":
            case "audio":
              for (l = 0; l < Rn.length; l++) D(Rn[l], r);
              break;
            case "source":
              D("error", r);
              break;
            case "img":
            case "image":
            case "link":
              D(
                "error",
                r
              ), D("load", r);
              break;
            case "details":
              D("toggle", r);
              break;
            case "input":
              to(r, i), D("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!i.multiple }, D("invalid", r);
              break;
            case "textarea":
              ro(r, i), D("invalid", r);
          }
          gi(n, i), l = null;
          for (var s in i) if (i.hasOwnProperty(s)) {
            var o = i[s];
            s === "children" ? typeof o == "string" ? r.textContent !== o && (i.suppressHydrationWarning !== !0 && Er(r.textContent, o, e), l = ["children", o]) : typeof o == "number" && r.textContent !== "" + o && (i.suppressHydrationWarning !== !0 && Er(
              r.textContent,
              o,
              e
            ), l = ["children", "" + o]) : $n.hasOwnProperty(s) && o != null && s === "onScroll" && D("scroll", r);
          }
          switch (n) {
            case "input":
              mr(r), no(r, i, !0);
              break;
            case "textarea":
              mr(r), lo(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof i.onClick == "function" && (r.onclick = Jr);
          }
          r = l, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          s = l.nodeType === 9 ? l : l.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = Pu(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = s.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = s.createElement(n, { is: r.is }) : (e = s.createElement(n), n === "select" && (s = e, r.multiple ? s.multiple = !0 : r.size && (s.size = r.size))) : e = s.createElementNS(e, n), e[$e] = t, e[bn] = r, tc(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (s = vi(n, r), n) {
              case "dialog":
                D("cancel", e), D("close", e), l = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                D("load", e), l = r;
                break;
              case "video":
              case "audio":
                for (l = 0; l < Rn.length; l++) D(Rn[l], e);
                l = r;
                break;
              case "source":
                D("error", e), l = r;
                break;
              case "img":
              case "image":
              case "link":
                D(
                  "error",
                  e
                ), D("load", e), l = r;
                break;
              case "details":
                D("toggle", e), l = r;
                break;
              case "input":
                to(e, r), l = fi(e, r), D("invalid", e);
                break;
              case "option":
                l = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, l = V({}, r, { value: void 0 }), D("invalid", e);
                break;
              case "textarea":
                ro(e, r), l = pi(e, r), D("invalid", e);
                break;
              default:
                l = r;
            }
            gi(n, l), o = l;
            for (i in o) if (o.hasOwnProperty(i)) {
              var u = o[i];
              i === "style" ? Nu(e, u) : i === "dangerouslySetInnerHTML" ? (u = u ? u.__html : void 0, u != null && Iu(e, u)) : i === "children" ? typeof u == "string" ? (n !== "textarea" || u !== "") && Hn(e, u) : typeof u == "number" && Hn(e, "" + u) : i !== "suppressContentEditableWarning" && i !== "suppressHydrationWarning" && i !== "autoFocus" && ($n.hasOwnProperty(i) ? u != null && i === "onScroll" && D("scroll", e) : u != null && os(e, i, u, s));
            }
            switch (n) {
              case "input":
                mr(e), no(e, r, !1);
                break;
              case "textarea":
                mr(e), lo(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + yt(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, i = r.value, i != null ? rn(e, !!r.multiple, i, !1) : r.defaultValue != null && rn(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof l.onClick == "function" && (e.onclick = Jr);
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
      return se(t), null;
    case 6:
      if (e && t.stateNode != null) rc(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(_(166));
        if (n = Lt(tr.current), Lt(Qe.current), xr(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[$e] = t, (i = r.nodeValue !== n) && (e = _e, e !== null)) switch (e.tag) {
            case 3:
              Er(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && Er(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          i && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[$e] = t, t.stateNode = r;
      }
      return se(t), null;
    case 13:
      if (j(B), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (W && we !== null && t.mode & 1 && !(t.flags & 128)) _a(), dn(), t.flags |= 98560, i = !1;
        else if (i = xr(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!i) throw Error(_(318));
            if (i = t.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(_(317));
            i[$e] = t;
          } else dn(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          se(t), i = !1;
        } else Fe !== null && (Ji(Fe), Fe = null), i = !0;
        if (!i) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || B.current & 1 ? X === 0 && (X = 3) : $s())), t.updateQueue !== null && (t.flags |= 4), se(t), null);
    case 4:
      return pn(), $i(e, t), e === null && Jn(t.stateNode.containerInfo), se(t), null;
    case 10:
      return Os(t.type._context), se(t), null;
    case 17:
      return ve(t.type) && qr(), se(t), null;
    case 19:
      if (j(B), i = t.memoizedState, i === null) return se(t), null;
      if (r = (t.flags & 128) !== 0, s = i.rendering, s === null) if (r) On(i, !1);
      else {
        if (X !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (s = il(e), s !== null) {
            for (t.flags |= 128, On(i, !1), r = s.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) i = n, e = r, i.flags &= 14680066, s = i.alternate, s === null ? (i.childLanes = 0, i.lanes = e, i.child = null, i.subtreeFlags = 0, i.memoizedProps = null, i.memoizedState = null, i.updateQueue = null, i.dependencies = null, i.stateNode = null) : (i.childLanes = s.childLanes, i.lanes = s.lanes, i.child = s.child, i.subtreeFlags = 0, i.deletions = null, i.memoizedProps = s.memoizedProps, i.memoizedState = s.memoizedState, i.updateQueue = s.updateQueue, i.type = s.type, e = s.dependencies, i.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return A(B, B.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        i.tail !== null && Q() > gn && (t.flags |= 128, r = !0, On(i, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = il(s), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), On(i, !0), i.tail === null && i.tailMode === "hidden" && !s.alternate && !W) return se(t), null;
        } else 2 * Q() - i.renderingStartTime > gn && n !== 1073741824 && (t.flags |= 128, r = !0, On(i, !1), t.lanes = 4194304);
        i.isBackwards ? (s.sibling = t.child, t.child = s) : (n = i.last, n !== null ? n.sibling = s : t.child = s, i.last = s);
      }
      return i.tail !== null ? (t = i.tail, i.rendering = t, i.tail = t.sibling, i.renderingStartTime = Q(), t.sibling = null, n = B.current, A(B, r ? n & 1 | 2 : n & 1), t) : (se(t), null);
    case 22:
    case 23:
      return Vs(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? Se & 1073741824 && (se(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : se(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(_(156, t.tag));
}
function Pd(e, t) {
  switch (ks(t), t.tag) {
    case 1:
      return ve(t.type) && qr(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return pn(), j(ge), j(ue), Ps(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return Ls(t), null;
    case 13:
      if (j(B), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(_(340));
        dn();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return j(B), null;
    case 4:
      return pn(), null;
    case 10:
      return Os(t.type._context), null;
    case 22:
    case 23:
      return Vs(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var zr = !1, oe = !1, Id = typeof WeakSet == "function" ? WeakSet : Set, z = null;
function tn(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    $(e, t, r);
  }
  else n.current = null;
}
function Hi(e, t, n) {
  try {
    n();
  } catch (r) {
    $(e, t, r);
  }
}
var Go = !1;
function Rd(e, t) {
  if (zi = Gr, e = ua(), ws(e)) {
    if ("selectionStart" in e) var n = { start: e.selectionStart, end: e.selectionEnd };
    else e: {
      n = (n = e.ownerDocument) && n.defaultView || window;
      var r = n.getSelection && n.getSelection();
      if (r && r.rangeCount !== 0) {
        n = r.anchorNode;
        var l = r.anchorOffset, i = r.focusNode;
        r = r.focusOffset;
        try {
          n.nodeType, i.nodeType;
        } catch {
          n = null;
          break e;
        }
        var s = 0, o = -1, u = -1, a = 0, d = 0, m = e, f = null;
        t: for (; ; ) {
          for (var S; m !== n || l !== 0 && m.nodeType !== 3 || (o = s + l), m !== i || r !== 0 && m.nodeType !== 3 || (u = s + r), m.nodeType === 3 && (s += m.nodeValue.length), (S = m.firstChild) !== null; )
            f = m, m = S;
          for (; ; ) {
            if (m === e) break t;
            if (f === n && ++a === l && (o = s), f === i && ++d === r && (u = s), (S = m.nextSibling) !== null) break;
            m = f, f = m.parentNode;
          }
          m = S;
        }
        n = o === -1 || u === -1 ? null : { start: o, end: u };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (Mi = { focusedElem: e, selectionRange: n }, Gr = !1, z = t; z !== null; ) if (t = z, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, z = e;
  else for (; z !== null; ) {
    t = z;
    try {
      var v = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (v !== null) {
            var g = v.memoizedProps, C = v.memoizedState, h = t.stateNode, c = h.getSnapshotBeforeUpdate(t.elementType === t.type ? g : Re(t.type, g), C);
            h.__reactInternalSnapshotBeforeUpdate = c;
          }
          break;
        case 3:
          var p = t.stateNode.containerInfo;
          p.nodeType === 1 ? p.textContent = "" : p.nodeType === 9 && p.documentElement && p.removeChild(p.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(_(163));
      }
    } catch (y) {
      $(t, t.return, y);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, z = e;
      break;
    }
    z = t.return;
  }
  return v = Go, Go = !1, v;
}
function Bn(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var l = r = r.next;
    do {
      if ((l.tag & e) === e) {
        var i = l.destroy;
        l.destroy = void 0, i !== void 0 && Hi(t, n, i);
      }
      l = l.next;
    } while (l !== r);
  }
}
function El(e, t) {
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
function Qi(e) {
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
function lc(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, lc(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[$e], delete t[bn], delete t[Pi], delete t[md], delete t[gd])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function ic(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function Xo(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || ic(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function Ki(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Jr));
  else if (r !== 4 && (e = e.child, e !== null)) for (Ki(e, t, n), e = e.sibling; e !== null; ) Ki(e, t, n), e = e.sibling;
}
function Yi(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (Yi(e, t, n), e = e.sibling; e !== null; ) Yi(e, t, n), e = e.sibling;
}
var te = null, Ne = !1;
function nt(e, t, n) {
  for (n = n.child; n !== null; ) sc(e, t, n), n = n.sibling;
}
function sc(e, t, n) {
  if (He && typeof He.onCommitFiberUnmount == "function") try {
    He.onCommitFiberUnmount(ml, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      oe || tn(n, t);
    case 6:
      var r = te, l = Ne;
      te = null, nt(e, t, n), te = r, Ne = l, te !== null && (Ne ? (e = te, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : te.removeChild(n.stateNode));
      break;
    case 18:
      te !== null && (Ne ? (e = te, n = n.stateNode, e.nodeType === 8 ? Yl(e.parentNode, n) : e.nodeType === 1 && Yl(e, n), Gn(e)) : Yl(te, n.stateNode));
      break;
    case 4:
      r = te, l = Ne, te = n.stateNode.containerInfo, Ne = !0, nt(e, t, n), te = r, Ne = l;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!oe && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        l = r = r.next;
        do {
          var i = l, s = i.destroy;
          i = i.tag, s !== void 0 && (i & 2 || i & 4) && Hi(n, t, s), l = l.next;
        } while (l !== r);
      }
      nt(e, t, n);
      break;
    case 1:
      if (!oe && (tn(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (o) {
        $(n, t, o);
      }
      nt(e, t, n);
      break;
    case 21:
      nt(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (oe = (r = oe) || n.memoizedState !== null, nt(e, t, n), oe = r) : nt(e, t, n);
      break;
    default:
      nt(e, t, n);
  }
}
function Zo(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new Id()), t.forEach(function(r) {
      var l = Vd.bind(null, e, r);
      n.has(r) || (n.add(r), r.then(l, l));
    });
  }
}
function Ie(e, t) {
  var n = t.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var l = n[r];
    try {
      var i = e, s = t, o = s;
      e: for (; o !== null; ) {
        switch (o.tag) {
          case 5:
            te = o.stateNode, Ne = !1;
            break e;
          case 3:
            te = o.stateNode.containerInfo, Ne = !0;
            break e;
          case 4:
            te = o.stateNode.containerInfo, Ne = !0;
            break e;
        }
        o = o.return;
      }
      if (te === null) throw Error(_(160));
      sc(i, s, l), te = null, Ne = !1;
      var u = l.alternate;
      u !== null && (u.return = null), l.return = null;
    } catch (a) {
      $(l, t, a);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) oc(t, e), t = t.sibling;
}
function oc(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Ie(t, e), Be(e), r & 4) {
        try {
          Bn(3, e, e.return), El(3, e);
        } catch (g) {
          $(e, e.return, g);
        }
        try {
          Bn(5, e, e.return);
        } catch (g) {
          $(e, e.return, g);
        }
      }
      break;
    case 1:
      Ie(t, e), Be(e), r & 512 && n !== null && tn(n, n.return);
      break;
    case 5:
      if (Ie(t, e), Be(e), r & 512 && n !== null && tn(n, n.return), e.flags & 32) {
        var l = e.stateNode;
        try {
          Hn(l, "");
        } catch (g) {
          $(e, e.return, g);
        }
      }
      if (r & 4 && (l = e.stateNode, l != null)) {
        var i = e.memoizedProps, s = n !== null ? n.memoizedProps : i, o = e.type, u = e.updateQueue;
        if (e.updateQueue = null, u !== null) try {
          o === "input" && i.type === "radio" && i.name != null && Tu(l, i), vi(o, s);
          var a = vi(o, i);
          for (s = 0; s < u.length; s += 2) {
            var d = u[s], m = u[s + 1];
            d === "style" ? Nu(l, m) : d === "dangerouslySetInnerHTML" ? Iu(l, m) : d === "children" ? Hn(l, m) : os(l, d, m, a);
          }
          switch (o) {
            case "input":
              di(l, i);
              break;
            case "textarea":
              Lu(l, i);
              break;
            case "select":
              var f = l._wrapperState.wasMultiple;
              l._wrapperState.wasMultiple = !!i.multiple;
              var S = i.value;
              S != null ? rn(l, !!i.multiple, S, !1) : f !== !!i.multiple && (i.defaultValue != null ? rn(
                l,
                !!i.multiple,
                i.defaultValue,
                !0
              ) : rn(l, !!i.multiple, i.multiple ? [] : "", !1));
          }
          l[bn] = i;
        } catch (g) {
          $(e, e.return, g);
        }
      }
      break;
    case 6:
      if (Ie(t, e), Be(e), r & 4) {
        if (e.stateNode === null) throw Error(_(162));
        l = e.stateNode, i = e.memoizedProps;
        try {
          l.nodeValue = i;
        } catch (g) {
          $(e, e.return, g);
        }
      }
      break;
    case 3:
      if (Ie(t, e), Be(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Gn(t.containerInfo);
      } catch (g) {
        $(e, e.return, g);
      }
      break;
    case 4:
      Ie(t, e), Be(e);
      break;
    case 13:
      Ie(t, e), Be(e), l = e.child, l.flags & 8192 && (i = l.memoizedState !== null, l.stateNode.isHidden = i, !i || l.alternate !== null && l.alternate.memoizedState !== null || (Bs = Q())), r & 4 && Zo(e);
      break;
    case 22:
      if (d = n !== null && n.memoizedState !== null, e.mode & 1 ? (oe = (a = oe) || d, Ie(t, e), oe = a) : Ie(t, e), Be(e), r & 8192) {
        if (a = e.memoizedState !== null, (e.stateNode.isHidden = a) && !d && e.mode & 1) for (z = e, d = e.child; d !== null; ) {
          for (m = z = d; z !== null; ) {
            switch (f = z, S = f.child, f.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                Bn(4, f, f.return);
                break;
              case 1:
                tn(f, f.return);
                var v = f.stateNode;
                if (typeof v.componentWillUnmount == "function") {
                  r = f, n = f.return;
                  try {
                    t = r, v.props = t.memoizedProps, v.state = t.memoizedState, v.componentWillUnmount();
                  } catch (g) {
                    $(r, n, g);
                  }
                }
                break;
              case 5:
                tn(f, f.return);
                break;
              case 22:
                if (f.memoizedState !== null) {
                  qo(m);
                  continue;
                }
            }
            S !== null ? (S.return = f, z = S) : qo(m);
          }
          d = d.sibling;
        }
        e: for (d = null, m = e; ; ) {
          if (m.tag === 5) {
            if (d === null) {
              d = m;
              try {
                l = m.stateNode, a ? (i = l.style, typeof i.setProperty == "function" ? i.setProperty("display", "none", "important") : i.display = "none") : (o = m.stateNode, u = m.memoizedProps.style, s = u != null && u.hasOwnProperty("display") ? u.display : null, o.style.display = Ru("display", s));
              } catch (g) {
                $(e, e.return, g);
              }
            }
          } else if (m.tag === 6) {
            if (d === null) try {
              m.stateNode.nodeValue = a ? "" : m.memoizedProps;
            } catch (g) {
              $(e, e.return, g);
            }
          } else if ((m.tag !== 22 && m.tag !== 23 || m.memoizedState === null || m === e) && m.child !== null) {
            m.child.return = m, m = m.child;
            continue;
          }
          if (m === e) break e;
          for (; m.sibling === null; ) {
            if (m.return === null || m.return === e) break e;
            d === m && (d = null), m = m.return;
          }
          d === m && (d = null), m.sibling.return = m.return, m = m.sibling;
        }
      }
      break;
    case 19:
      Ie(t, e), Be(e), r & 4 && Zo(e);
      break;
    case 21:
      break;
    default:
      Ie(
        t,
        e
      ), Be(e);
  }
}
function Be(e) {
  var t = e.flags;
  if (t & 2) {
    try {
      e: {
        for (var n = e.return; n !== null; ) {
          if (ic(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(_(160));
      }
      switch (r.tag) {
        case 5:
          var l = r.stateNode;
          r.flags & 32 && (Hn(l, ""), r.flags &= -33);
          var i = Xo(e);
          Yi(e, i, l);
          break;
        case 3:
        case 4:
          var s = r.stateNode.containerInfo, o = Xo(e);
          Ki(e, o, s);
          break;
        default:
          throw Error(_(161));
      }
    } catch (u) {
      $(e, e.return, u);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function Nd(e, t, n) {
  z = e, uc(e);
}
function uc(e, t, n) {
  for (var r = (e.mode & 1) !== 0; z !== null; ) {
    var l = z, i = l.child;
    if (l.tag === 22 && r) {
      var s = l.memoizedState !== null || zr;
      if (!s) {
        var o = l.alternate, u = o !== null && o.memoizedState !== null || oe;
        o = zr;
        var a = oe;
        if (zr = s, (oe = u) && !a) for (z = l; z !== null; ) s = z, u = s.child, s.tag === 22 && s.memoizedState !== null ? bo(l) : u !== null ? (u.return = s, z = u) : bo(l);
        for (; i !== null; ) z = i, uc(i), i = i.sibling;
        z = l, zr = o, oe = a;
      }
      Jo(e);
    } else l.subtreeFlags & 8772 && i !== null ? (i.return = l, z = i) : Jo(e);
  }
}
function Jo(e) {
  for (; z !== null; ) {
    var t = z;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            oe || El(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !oe) if (n === null) r.componentDidMount();
            else {
              var l = t.elementType === t.type ? n.memoizedProps : Re(t.type, n.memoizedProps);
              r.componentDidUpdate(l, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var i = t.updateQueue;
            i !== null && Fo(t, i, r);
            break;
          case 3:
            var s = t.updateQueue;
            if (s !== null) {
              if (n = null, t.child !== null) switch (t.child.tag) {
                case 5:
                  n = t.child.stateNode;
                  break;
                case 1:
                  n = t.child.stateNode;
              }
              Fo(t, s, n);
            }
            break;
          case 5:
            var o = t.stateNode;
            if (n === null && t.flags & 4) {
              n = o;
              var u = t.memoizedProps;
              switch (t.type) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  u.autoFocus && n.focus();
                  break;
                case "img":
                  u.src && (n.src = u.src);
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
              var a = t.alternate;
              if (a !== null) {
                var d = a.memoizedState;
                if (d !== null) {
                  var m = d.dehydrated;
                  m !== null && Gn(m);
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
            throw Error(_(163));
        }
        oe || t.flags & 512 && Qi(t);
      } catch (f) {
        $(t, t.return, f);
      }
    }
    if (t === e) {
      z = null;
      break;
    }
    if (n = t.sibling, n !== null) {
      n.return = t.return, z = n;
      break;
    }
    z = t.return;
  }
}
function qo(e) {
  for (; z !== null; ) {
    var t = z;
    if (t === e) {
      z = null;
      break;
    }
    var n = t.sibling;
    if (n !== null) {
      n.return = t.return, z = n;
      break;
    }
    z = t.return;
  }
}
function bo(e) {
  for (; z !== null; ) {
    var t = z;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            El(4, t);
          } catch (u) {
            $(t, n, u);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var l = t.return;
            try {
              r.componentDidMount();
            } catch (u) {
              $(t, l, u);
            }
          }
          var i = t.return;
          try {
            Qi(t);
          } catch (u) {
            $(t, i, u);
          }
          break;
        case 5:
          var s = t.return;
          try {
            Qi(t);
          } catch (u) {
            $(t, s, u);
          }
      }
    } catch (u) {
      $(t, t.return, u);
    }
    if (t === e) {
      z = null;
      break;
    }
    var o = t.sibling;
    if (o !== null) {
      o.return = t.return, z = o;
      break;
    }
    z = t.return;
  }
}
var Fd = Math.ceil, ul = tt.ReactCurrentDispatcher, js = tt.ReactCurrentOwner, Me = tt.ReactCurrentBatchConfig, R = 0, b = null, Y = null, re = 0, Se = 0, nn = _t(0), X = 0, ir = null, At = 0, xl = 0, Ws = 0, Un = null, pe = null, Bs = 0, gn = 1 / 0, Ke = null, al = !1, Gi = null, mt = null, Mr = !1, at = null, cl = 0, Vn = 0, Xi = null, Br = -1, Ur = 0;
function fe() {
  return R & 6 ? Q() : Br !== -1 ? Br : Br = Q();
}
function gt(e) {
  return e.mode & 1 ? R & 2 && re !== 0 ? re & -re : yd.transition !== null ? (Ur === 0 && (Ur = Ku()), Ur) : (e = F, e !== 0 || (e = window.event, e = e === void 0 ? 16 : bu(e.type)), e) : 1;
}
function De(e, t, n, r) {
  if (50 < Vn) throw Vn = 0, Xi = null, Error(_(185));
  or(e, n, r), (!(R & 2) || e !== b) && (e === b && (!(R & 2) && (xl |= n), X === 4 && ot(e, re)), ye(e, r), n === 1 && R === 0 && !(t.mode & 1) && (gn = Q() + 500, wl && kt()));
}
function ye(e, t) {
  var n = e.callbackNode;
  yf(e, t);
  var r = Yr(e, e === b ? re : 0);
  if (r === 0) n !== null && oo(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && oo(n), t === 1) e.tag === 0 ? vd(eu.bind(null, e)) : ya(eu.bind(null, e)), hd(function() {
      !(R & 6) && kt();
    }), n = null;
    else {
      switch (Yu(r)) {
        case 1:
          n = ds;
          break;
        case 4:
          n = Hu;
          break;
        case 16:
          n = Kr;
          break;
        case 536870912:
          n = Qu;
          break;
        default:
          n = Kr;
      }
      n = gc(n, ac.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function ac(e, t) {
  if (Br = -1, Ur = 0, R & 6) throw Error(_(327));
  var n = e.callbackNode;
  if (an() && e.callbackNode !== n) return null;
  var r = Yr(e, e === b ? re : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = fl(e, r);
  else {
    t = r;
    var l = R;
    R |= 2;
    var i = fc();
    (b !== e || re !== t) && (Ke = null, gn = Q() + 500, Pt(e, t));
    do
      try {
        jd();
        break;
      } catch (o) {
        cc(e, o);
      }
    while (!0);
    Cs(), ul.current = i, R = l, Y !== null ? t = 0 : (b = null, re = 0, t = X);
  }
  if (t !== 0) {
    if (t === 2 && (l = ki(e), l !== 0 && (r = l, t = Zi(e, l))), t === 1) throw n = ir, Pt(e, 0), ot(e, r), ye(e, Q()), n;
    if (t === 6) ot(e, r);
    else {
      if (l = e.current.alternate, !(r & 30) && !Ad(l) && (t = fl(e, r), t === 2 && (i = ki(e), i !== 0 && (r = i, t = Zi(e, i))), t === 1)) throw n = ir, Pt(e, 0), ot(e, r), ye(e, Q()), n;
      switch (e.finishedWork = l, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(_(345));
        case 2:
          Ot(e, pe, Ke);
          break;
        case 3:
          if (ot(e, r), (r & 130023424) === r && (t = Bs + 500 - Q(), 10 < t)) {
            if (Yr(e, 0) !== 0) break;
            if (l = e.suspendedLanes, (l & r) !== r) {
              fe(), e.pingedLanes |= e.suspendedLanes & l;
              break;
            }
            e.timeoutHandle = Li(Ot.bind(null, e, pe, Ke), t);
            break;
          }
          Ot(e, pe, Ke);
          break;
        case 4:
          if (ot(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, l = -1; 0 < r; ) {
            var s = 31 - Ae(r);
            i = 1 << s, s = t[s], s > l && (l = s), r &= ~i;
          }
          if (r = l, r = Q() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * Fd(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = Li(Ot.bind(null, e, pe, Ke), r);
            break;
          }
          Ot(e, pe, Ke);
          break;
        case 5:
          Ot(e, pe, Ke);
          break;
        default:
          throw Error(_(329));
      }
    }
  }
  return ye(e, Q()), e.callbackNode === n ? ac.bind(null, e) : null;
}
function Zi(e, t) {
  var n = Un;
  return e.current.memoizedState.isDehydrated && (Pt(e, t).flags |= 256), e = fl(e, t), e !== 2 && (t = pe, pe = n, t !== null && Ji(t)), e;
}
function Ji(e) {
  pe === null ? pe = e : pe.push.apply(pe, e);
}
function Ad(e) {
  for (var t = e; ; ) {
    if (t.flags & 16384) {
      var n = t.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var l = n[r], i = l.getSnapshot;
        l = l.value;
        try {
          if (!je(i(), l)) return !1;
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
function ot(e, t) {
  for (t &= ~Ws, t &= ~xl, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - Ae(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function eu(e) {
  if (R & 6) throw Error(_(327));
  an();
  var t = Yr(e, 0);
  if (!(t & 1)) return ye(e, Q()), null;
  var n = fl(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = ki(e);
    r !== 0 && (t = r, n = Zi(e, r));
  }
  if (n === 1) throw n = ir, Pt(e, 0), ot(e, t), ye(e, Q()), n;
  if (n === 6) throw Error(_(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, Ot(e, pe, Ke), ye(e, Q()), null;
}
function Us(e, t) {
  var n = R;
  R |= 1;
  try {
    return e(t);
  } finally {
    R = n, R === 0 && (gn = Q() + 500, wl && kt());
  }
}
function Dt(e) {
  at !== null && at.tag === 0 && !(R & 6) && an();
  var t = R;
  R |= 1;
  var n = Me.transition, r = F;
  try {
    if (Me.transition = null, F = 1, e) return e();
  } finally {
    F = r, Me.transition = n, R = t, !(R & 6) && kt();
  }
}
function Vs() {
  Se = nn.current, j(nn);
}
function Pt(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, dd(n)), Y !== null) for (n = Y.return; n !== null; ) {
    var r = n;
    switch (ks(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && qr();
        break;
      case 3:
        pn(), j(ge), j(ue), Ps();
        break;
      case 5:
        Ls(r);
        break;
      case 4:
        pn();
        break;
      case 13:
        j(B);
        break;
      case 19:
        j(B);
        break;
      case 10:
        Os(r.type._context);
        break;
      case 22:
      case 23:
        Vs();
    }
    n = n.return;
  }
  if (b = e, Y = e = vt(e.current, null), re = Se = t, X = 0, ir = null, Ws = xl = At = 0, pe = Un = null, Tt !== null) {
    for (t = 0; t < Tt.length; t++) if (n = Tt[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var l = r.next, i = n.pending;
      if (i !== null) {
        var s = i.next;
        i.next = l, r.next = s;
      }
      n.pending = r;
    }
    Tt = null;
  }
  return e;
}
function cc(e, t) {
  do {
    var n = Y;
    try {
      if (Cs(), Dr.current = ol, sl) {
        for (var r = U.memoizedState; r !== null; ) {
          var l = r.queue;
          l !== null && (l.pending = null), r = r.next;
        }
        sl = !1;
      }
      if (Ft = 0, q = G = U = null, Wn = !1, nr = 0, js.current = null, n === null || n.return === null) {
        X = 1, ir = t, Y = null;
        break;
      }
      e: {
        var i = e, s = n.return, o = n, u = t;
        if (t = re, o.flags |= 32768, u !== null && typeof u == "object" && typeof u.then == "function") {
          var a = u, d = o, m = d.tag;
          if (!(d.mode & 1) && (m === 0 || m === 11 || m === 15)) {
            var f = d.alternate;
            f ? (d.updateQueue = f.updateQueue, d.memoizedState = f.memoizedState, d.lanes = f.lanes) : (d.updateQueue = null, d.memoizedState = null);
          }
          var S = Uo(s);
          if (S !== null) {
            S.flags &= -257, Vo(S, s, o, i, t), S.mode & 1 && Bo(i, a, t), t = S, u = a;
            var v = t.updateQueue;
            if (v === null) {
              var g = /* @__PURE__ */ new Set();
              g.add(u), t.updateQueue = g;
            } else v.add(u);
            break e;
          } else {
            if (!(t & 1)) {
              Bo(i, a, t), $s();
              break e;
            }
            u = Error(_(426));
          }
        } else if (W && o.mode & 1) {
          var C = Uo(s);
          if (C !== null) {
            !(C.flags & 65536) && (C.flags |= 256), Vo(C, s, o, i, t), Es(mn(u, o));
            break e;
          }
        }
        i = u = mn(u, o), X !== 4 && (X = 2), Un === null ? Un = [i] : Un.push(i), i = s;
        do {
          switch (i.tag) {
            case 3:
              i.flags |= 65536, t &= -t, i.lanes |= t;
              var h = Ya(i, u, t);
              No(i, h);
              break e;
            case 1:
              o = u;
              var c = i.type, p = i.stateNode;
              if (!(i.flags & 128) && (typeof c.getDerivedStateFromError == "function" || p !== null && typeof p.componentDidCatch == "function" && (mt === null || !mt.has(p)))) {
                i.flags |= 65536, t &= -t, i.lanes |= t;
                var y = Ga(i, o, t);
                No(i, y);
                break e;
              }
          }
          i = i.return;
        } while (i !== null);
      }
      hc(n);
    } catch (w) {
      t = w, Y === n && n !== null && (Y = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function fc() {
  var e = ul.current;
  return ul.current = ol, e === null ? ol : e;
}
function $s() {
  (X === 0 || X === 3 || X === 2) && (X = 4), b === null || !(At & 268435455) && !(xl & 268435455) || ot(b, re);
}
function fl(e, t) {
  var n = R;
  R |= 2;
  var r = fc();
  (b !== e || re !== t) && (Ke = null, Pt(e, t));
  do
    try {
      Dd();
      break;
    } catch (l) {
      cc(e, l);
    }
  while (!0);
  if (Cs(), R = n, ul.current = r, Y !== null) throw Error(_(261));
  return b = null, re = 0, X;
}
function Dd() {
  for (; Y !== null; ) dc(Y);
}
function jd() {
  for (; Y !== null && !af(); ) dc(Y);
}
function dc(e) {
  var t = mc(e.alternate, e, Se);
  e.memoizedProps = e.pendingProps, t === null ? hc(e) : Y = t, js.current = null;
}
function hc(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = Pd(n, t), n !== null) {
        n.flags &= 32767, Y = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        X = 6, Y = null;
        return;
      }
    } else if (n = Ld(n, t, Se), n !== null) {
      Y = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      Y = t;
      return;
    }
    Y = t = e;
  } while (t !== null);
  X === 0 && (X = 5);
}
function Ot(e, t, n) {
  var r = F, l = Me.transition;
  try {
    Me.transition = null, F = 1, Wd(e, t, n, r);
  } finally {
    Me.transition = l, F = r;
  }
  return null;
}
function Wd(e, t, n, r) {
  do
    an();
  while (at !== null);
  if (R & 6) throw Error(_(327));
  n = e.finishedWork;
  var l = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(_(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var i = n.lanes | n.childLanes;
  if (Sf(e, i), e === b && (Y = b = null, re = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || Mr || (Mr = !0, gc(Kr, function() {
    return an(), null;
  })), i = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || i) {
    i = Me.transition, Me.transition = null;
    var s = F;
    F = 1;
    var o = R;
    R |= 4, js.current = null, Rd(e, n), oc(n, e), id(Mi), Gr = !!zi, Mi = zi = null, e.current = n, Nd(n), cf(), R = o, F = s, Me.transition = i;
  } else e.current = n;
  if (Mr && (Mr = !1, at = e, cl = l), i = e.pendingLanes, i === 0 && (mt = null), hf(n.stateNode), ye(e, Q()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) l = t[n], r(l.value, { componentStack: l.stack, digest: l.digest });
  if (al) throw al = !1, e = Gi, Gi = null, e;
  return cl & 1 && e.tag !== 0 && an(), i = e.pendingLanes, i & 1 ? e === Xi ? Vn++ : (Vn = 0, Xi = e) : Vn = 0, kt(), null;
}
function an() {
  if (at !== null) {
    var e = Yu(cl), t = Me.transition, n = F;
    try {
      if (Me.transition = null, F = 16 > e ? 16 : e, at === null) var r = !1;
      else {
        if (e = at, at = null, cl = 0, R & 6) throw Error(_(331));
        var l = R;
        for (R |= 4, z = e.current; z !== null; ) {
          var i = z, s = i.child;
          if (z.flags & 16) {
            var o = i.deletions;
            if (o !== null) {
              for (var u = 0; u < o.length; u++) {
                var a = o[u];
                for (z = a; z !== null; ) {
                  var d = z;
                  switch (d.tag) {
                    case 0:
                    case 11:
                    case 15:
                      Bn(8, d, i);
                  }
                  var m = d.child;
                  if (m !== null) m.return = d, z = m;
                  else for (; z !== null; ) {
                    d = z;
                    var f = d.sibling, S = d.return;
                    if (lc(d), d === a) {
                      z = null;
                      break;
                    }
                    if (f !== null) {
                      f.return = S, z = f;
                      break;
                    }
                    z = S;
                  }
                }
              }
              var v = i.alternate;
              if (v !== null) {
                var g = v.child;
                if (g !== null) {
                  v.child = null;
                  do {
                    var C = g.sibling;
                    g.sibling = null, g = C;
                  } while (g !== null);
                }
              }
              z = i;
            }
          }
          if (i.subtreeFlags & 2064 && s !== null) s.return = i, z = s;
          else e: for (; z !== null; ) {
            if (i = z, i.flags & 2048) switch (i.tag) {
              case 0:
              case 11:
              case 15:
                Bn(9, i, i.return);
            }
            var h = i.sibling;
            if (h !== null) {
              h.return = i.return, z = h;
              break e;
            }
            z = i.return;
          }
        }
        var c = e.current;
        for (z = c; z !== null; ) {
          s = z;
          var p = s.child;
          if (s.subtreeFlags & 2064 && p !== null) p.return = s, z = p;
          else e: for (s = c; z !== null; ) {
            if (o = z, o.flags & 2048) try {
              switch (o.tag) {
                case 0:
                case 11:
                case 15:
                  El(9, o);
              }
            } catch (w) {
              $(o, o.return, w);
            }
            if (o === s) {
              z = null;
              break e;
            }
            var y = o.sibling;
            if (y !== null) {
              y.return = o.return, z = y;
              break e;
            }
            z = o.return;
          }
        }
        if (R = l, kt(), He && typeof He.onPostCommitFiberRoot == "function") try {
          He.onPostCommitFiberRoot(ml, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      F = n, Me.transition = t;
    }
  }
  return !1;
}
function tu(e, t, n) {
  t = mn(n, t), t = Ya(e, t, 1), e = pt(e, t, 1), t = fe(), e !== null && (or(e, 1, t), ye(e, t));
}
function $(e, t, n) {
  if (e.tag === 3) tu(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      tu(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (mt === null || !mt.has(r))) {
        e = mn(n, e), e = Ga(t, e, 1), t = pt(t, e, 1), e = fe(), t !== null && (or(t, 1, e), ye(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function Bd(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = fe(), e.pingedLanes |= e.suspendedLanes & n, b === e && (re & n) === n && (X === 4 || X === 3 && (re & 130023424) === re && 500 > Q() - Bs ? Pt(e, 0) : Ws |= n), ye(e, t);
}
function pc(e, t) {
  t === 0 && (e.mode & 1 ? (t = yr, yr <<= 1, !(yr & 130023424) && (yr = 4194304)) : t = 1);
  var n = fe();
  e = be(e, t), e !== null && (or(e, t, n), ye(e, n));
}
function Ud(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), pc(e, n);
}
function Vd(e, t) {
  var n = 0;
  switch (e.tag) {
    case 13:
      var r = e.stateNode, l = e.memoizedState;
      l !== null && (n = l.retryLane);
      break;
    case 19:
      r = e.stateNode;
      break;
    default:
      throw Error(_(314));
  }
  r !== null && r.delete(t), pc(e, n);
}
var mc;
mc = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || ge.current) me = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return me = !1, Td(e, t, n);
    me = !!(e.flags & 131072);
  }
  else me = !1, W && t.flags & 1048576 && Sa(t, tl, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      Wr(e, t), e = t.pendingProps;
      var l = fn(t, ue.current);
      un(t, n), l = Rs(null, t, r, e, l, n);
      var i = Ns();
      return t.flags |= 1, typeof l == "object" && l !== null && typeof l.render == "function" && l.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, ve(r) ? (i = !0, br(t)) : i = !1, t.memoizedState = l.state !== null && l.state !== void 0 ? l.state : null, Ms(t), l.updater = kl, t.stateNode = l, l._reactInternals = t, Di(t, r, e, n), t = Bi(null, t, r, !0, i, n)) : (t.tag = 0, W && i && _s(t), ce(null, t, l, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch (Wr(e, t), e = t.pendingProps, l = r._init, r = l(r._payload), t.type = r, l = t.tag = Hd(r), e = Re(r, e), l) {
          case 0:
            t = Wi(null, t, r, e, n);
            break e;
          case 1:
            t = Qo(null, t, r, e, n);
            break e;
          case 11:
            t = $o(null, t, r, e, n);
            break e;
          case 14:
            t = Ho(null, t, r, Re(r.type, e), n);
            break e;
        }
        throw Error(_(
          306,
          r,
          ""
        ));
      }
      return t;
    case 0:
      return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Re(r, l), Wi(e, t, r, l, n);
    case 1:
      return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Re(r, l), Qo(e, t, r, l, n);
    case 3:
      e: {
        if (qa(t), e === null) throw Error(_(387));
        r = t.pendingProps, i = t.memoizedState, l = i.element, Ca(e, t), ll(t, r, null, n);
        var s = t.memoizedState;
        if (r = s.element, i.isDehydrated) if (i = { element: r, isDehydrated: !1, cache: s.cache, pendingSuspenseBoundaries: s.pendingSuspenseBoundaries, transitions: s.transitions }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
          l = mn(Error(_(423)), t), t = Ko(e, t, r, n, l);
          break e;
        } else if (r !== l) {
          l = mn(Error(_(424)), t), t = Ko(e, t, r, n, l);
          break e;
        } else for (we = ht(t.stateNode.containerInfo.firstChild), _e = t, W = !0, Fe = null, n = Ea(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (dn(), r === l) {
            t = et(e, t, n);
            break e;
          }
          ce(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return Oa(t), e === null && Ni(t), r = t.type, l = t.pendingProps, i = e !== null ? e.memoizedProps : null, s = l.children, Ti(r, l) ? s = null : i !== null && Ti(r, i) && (t.flags |= 32), Ja(e, t), ce(e, t, s, n), t.child;
    case 6:
      return e === null && Ni(t), null;
    case 13:
      return ba(e, t, n);
    case 4:
      return Ts(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = hn(t, null, r, n) : ce(e, t, r, n), t.child;
    case 11:
      return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Re(r, l), $o(e, t, r, l, n);
    case 7:
      return ce(e, t, t.pendingProps, n), t.child;
    case 8:
      return ce(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return ce(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, l = t.pendingProps, i = t.memoizedProps, s = l.value, A(nl, r._currentValue), r._currentValue = s, i !== null) if (je(i.value, s)) {
          if (i.children === l.children && !ge.current) {
            t = et(e, t, n);
            break e;
          }
        } else for (i = t.child, i !== null && (i.return = t); i !== null; ) {
          var o = i.dependencies;
          if (o !== null) {
            s = i.child;
            for (var u = o.firstContext; u !== null; ) {
              if (u.context === r) {
                if (i.tag === 1) {
                  u = Ze(-1, n & -n), u.tag = 2;
                  var a = i.updateQueue;
                  if (a !== null) {
                    a = a.shared;
                    var d = a.pending;
                    d === null ? u.next = u : (u.next = d.next, d.next = u), a.pending = u;
                  }
                }
                i.lanes |= n, u = i.alternate, u !== null && (u.lanes |= n), Fi(
                  i.return,
                  n,
                  t
                ), o.lanes |= n;
                break;
              }
              u = u.next;
            }
          } else if (i.tag === 10) s = i.type === t.type ? null : i.child;
          else if (i.tag === 18) {
            if (s = i.return, s === null) throw Error(_(341));
            s.lanes |= n, o = s.alternate, o !== null && (o.lanes |= n), Fi(s, n, t), s = i.sibling;
          } else s = i.child;
          if (s !== null) s.return = i;
          else for (s = i; s !== null; ) {
            if (s === t) {
              s = null;
              break;
            }
            if (i = s.sibling, i !== null) {
              i.return = s.return, s = i;
              break;
            }
            s = s.return;
          }
          i = s;
        }
        ce(e, t, l.children, n), t = t.child;
      }
      return t;
    case 9:
      return l = t.type, r = t.pendingProps.children, un(t, n), l = Te(l), r = r(l), t.flags |= 1, ce(e, t, r, n), t.child;
    case 14:
      return r = t.type, l = Re(r, t.pendingProps), l = Re(r.type, l), Ho(e, t, r, l, n);
    case 15:
      return Xa(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Re(r, l), Wr(e, t), t.tag = 1, ve(r) ? (e = !0, br(t)) : e = !1, un(t, n), Ka(t, r, l), Di(t, r, l, n), Bi(null, t, r, !0, e, n);
    case 19:
      return ec(e, t, n);
    case 22:
      return Za(e, t, n);
  }
  throw Error(_(156, t.tag));
};
function gc(e, t) {
  return $u(e, t);
}
function $d(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function ze(e, t, n, r) {
  return new $d(e, t, n, r);
}
function Hs(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Hd(e) {
  if (typeof e == "function") return Hs(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === as) return 11;
    if (e === cs) return 14;
  }
  return 2;
}
function vt(e, t) {
  var n = e.alternate;
  return n === null ? (n = ze(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Vr(e, t, n, r, l, i) {
  var s = 2;
  if (r = e, typeof e == "function") Hs(e) && (s = 1);
  else if (typeof e == "string") s = 5;
  else e: switch (e) {
    case Kt:
      return It(n.children, l, i, t);
    case us:
      s = 8, l |= 8;
      break;
    case oi:
      return e = ze(12, n, t, l | 2), e.elementType = oi, e.lanes = i, e;
    case ui:
      return e = ze(13, n, t, l), e.elementType = ui, e.lanes = i, e;
    case ai:
      return e = ze(19, n, t, l), e.elementType = ai, e.lanes = i, e;
    case Ou:
      return Cl(n, l, i, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case xu:
          s = 10;
          break e;
        case Cu:
          s = 9;
          break e;
        case as:
          s = 11;
          break e;
        case cs:
          s = 14;
          break e;
        case lt:
          s = 16, r = null;
          break e;
      }
      throw Error(_(130, e == null ? e : typeof e, ""));
  }
  return t = ze(s, n, t, l), t.elementType = e, t.type = r, t.lanes = i, t;
}
function It(e, t, n, r) {
  return e = ze(7, e, r, t), e.lanes = n, e;
}
function Cl(e, t, n, r) {
  return e = ze(22, e, r, t), e.elementType = Ou, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function ti(e, t, n) {
  return e = ze(6, e, null, t), e.lanes = n, e;
}
function ni(e, t, n) {
  return t = ze(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function Qd(e, t, n, r, l) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = Al(0), this.expirationTimes = Al(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = Al(0), this.identifierPrefix = r, this.onRecoverableError = l, this.mutableSourceEagerHydrationData = null;
}
function Qs(e, t, n, r, l, i, s, o, u) {
  return e = new Qd(e, t, n, o, u), t === 1 ? (t = 1, i === !0 && (t |= 8)) : t = 0, i = ze(3, null, null, t), e.current = i, i.stateNode = e, i.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Ms(i), e;
}
function Kd(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: Qt, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function vc(e) {
  if (!e) return St;
  e = e._reactInternals;
  e: {
    if (Wt(e) !== e || e.tag !== 1) throw Error(_(170));
    var t = e;
    do {
      switch (t.tag) {
        case 3:
          t = t.stateNode.context;
          break e;
        case 1:
          if (ve(t.type)) {
            t = t.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      t = t.return;
    } while (t !== null);
    throw Error(_(171));
  }
  if (e.tag === 1) {
    var n = e.type;
    if (ve(n)) return va(e, n, t);
  }
  return t;
}
function yc(e, t, n, r, l, i, s, o, u) {
  return e = Qs(n, r, !0, e, l, i, s, o, u), e.context = vc(null), n = e.current, r = fe(), l = gt(n), i = Ze(r, l), i.callback = t ?? null, pt(n, i, l), e.current.lanes = l, or(e, l, r), ye(e, r), e;
}
function Ol(e, t, n, r) {
  var l = t.current, i = fe(), s = gt(l);
  return n = vc(n), t.context === null ? t.context = n : t.pendingContext = n, t = Ze(i, s), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = pt(l, t, s), e !== null && (De(e, l, s, i), Ar(e, l, s)), s;
}
function dl(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function nu(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function Ks(e, t) {
  nu(e, t), (e = e.alternate) && nu(e, t);
}
function Yd() {
  return null;
}
var Sc = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function Ys(e) {
  this._internalRoot = e;
}
zl.prototype.render = Ys.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(_(409));
  Ol(e, t, null, null);
};
zl.prototype.unmount = Ys.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Dt(function() {
      Ol(null, e, null, null);
    }), t[qe] = null;
  }
};
function zl(e) {
  this._internalRoot = e;
}
zl.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = Zu();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < st.length && t !== 0 && t < st[n].priority; n++) ;
    st.splice(n, 0, e), n === 0 && qu(e);
  }
};
function Gs(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ml(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function ru() {
}
function Gd(e, t, n, r, l) {
  if (l) {
    if (typeof r == "function") {
      var i = r;
      r = function() {
        var a = dl(s);
        i.call(a);
      };
    }
    var s = yc(t, r, e, 0, null, !1, !1, "", ru);
    return e._reactRootContainer = s, e[qe] = s.current, Jn(e.nodeType === 8 ? e.parentNode : e), Dt(), s;
  }
  for (; l = e.lastChild; ) e.removeChild(l);
  if (typeof r == "function") {
    var o = r;
    r = function() {
      var a = dl(u);
      o.call(a);
    };
  }
  var u = Qs(e, 0, !1, null, null, !1, !1, "", ru);
  return e._reactRootContainer = u, e[qe] = u.current, Jn(e.nodeType === 8 ? e.parentNode : e), Dt(function() {
    Ol(t, u, n, r);
  }), u;
}
function Tl(e, t, n, r, l) {
  var i = n._reactRootContainer;
  if (i) {
    var s = i;
    if (typeof l == "function") {
      var o = l;
      l = function() {
        var u = dl(s);
        o.call(u);
      };
    }
    Ol(t, s, e, l);
  } else s = Gd(n, t, e, l, r);
  return dl(s);
}
Gu = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = In(t.pendingLanes);
        n !== 0 && (hs(t, n | 1), ye(t, Q()), !(R & 6) && (gn = Q() + 500, kt()));
      }
      break;
    case 13:
      Dt(function() {
        var r = be(e, 1);
        if (r !== null) {
          var l = fe();
          De(r, e, 1, l);
        }
      }), Ks(e, 1);
  }
};
ps = function(e) {
  if (e.tag === 13) {
    var t = be(e, 134217728);
    if (t !== null) {
      var n = fe();
      De(t, e, 134217728, n);
    }
    Ks(e, 134217728);
  }
};
Xu = function(e) {
  if (e.tag === 13) {
    var t = gt(e), n = be(e, t);
    if (n !== null) {
      var r = fe();
      De(n, e, t, r);
    }
    Ks(e, t);
  }
};
Zu = function() {
  return F;
};
Ju = function(e, t) {
  var n = F;
  try {
    return F = e, t();
  } finally {
    F = n;
  }
};
Si = function(e, t, n) {
  switch (t) {
    case "input":
      if (di(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var l = Sl(r);
            if (!l) throw Error(_(90));
            Mu(r), di(r, l);
          }
        }
      }
      break;
    case "textarea":
      Lu(e, n);
      break;
    case "select":
      t = n.value, t != null && rn(e, !!n.multiple, t, !1);
  }
};
Du = Us;
ju = Dt;
var Xd = { usingClientEntryPoint: !1, Events: [ar, Zt, Sl, Fu, Au, Us] }, zn = { findFiberByHostInstance: Mt, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, Zd = { bundleType: zn.bundleType, version: zn.version, rendererPackageName: zn.rendererPackageName, rendererConfig: zn.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: tt.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Uu(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: zn.findFiberByHostInstance || Yd, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Tr = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Tr.isDisabled && Tr.supportsFiber) try {
    ml = Tr.inject(Zd), He = Tr;
  } catch {
  }
}
Ee.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Xd;
Ee.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!Gs(t)) throw Error(_(200));
  return Kd(e, t, null, n);
};
Ee.createRoot = function(e, t) {
  if (!Gs(e)) throw Error(_(299));
  var n = !1, r = "", l = Sc;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (l = t.onRecoverableError)), t = Qs(e, 1, !1, null, null, n, !1, r, l), e[qe] = t.current, Jn(e.nodeType === 8 ? e.parentNode : e), new Ys(t);
};
Ee.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(_(188)) : (e = Object.keys(e).join(","), Error(_(268, e)));
  return e = Uu(t), e = e === null ? null : e.stateNode, e;
};
Ee.flushSync = function(e) {
  return Dt(e);
};
Ee.hydrate = function(e, t, n) {
  if (!Ml(t)) throw Error(_(200));
  return Tl(null, e, t, !0, n);
};
Ee.hydrateRoot = function(e, t, n) {
  if (!Gs(e)) throw Error(_(405));
  var r = n != null && n.hydratedSources || null, l = !1, i = "", s = Sc;
  if (n != null && (n.unstable_strictMode === !0 && (l = !0), n.identifierPrefix !== void 0 && (i = n.identifierPrefix), n.onRecoverableError !== void 0 && (s = n.onRecoverableError)), t = yc(t, null, e, 1, n ?? null, l, !1, i, s), e[qe] = t.current, Jn(e), r) for (e = 0; e < r.length; e++) n = r[e], l = n._getVersion, l = l(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, l] : t.mutableSourceEagerHydrationData.push(
    n,
    l
  );
  return new zl(t);
};
Ee.render = function(e, t, n) {
  if (!Ml(t)) throw Error(_(200));
  return Tl(null, e, t, !1, n);
};
Ee.unmountComponentAtNode = function(e) {
  if (!Ml(e)) throw Error(_(40));
  return e._reactRootContainer ? (Dt(function() {
    Tl(null, null, e, !1, function() {
      e._reactRootContainer = null, e[qe] = null;
    });
  }), !0) : !1;
};
Ee.unstable_batchedUpdates = Us;
Ee.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ml(n)) throw Error(_(200));
  if (e == null || e._reactInternals === void 0) throw Error(_(38));
  return Tl(e, t, n, !1, r);
};
Ee.version = "18.3.1-next-f1338f8080-20240426";
function wc() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(wc);
    } catch (e) {
      console.error(e);
    }
}
wc(), wu.exports = Ee;
var _c = wu.exports, kc, lu = _c;
kc = lu.createRoot, lu.hydrateRoot;
function Vt(e) {
  return typeof e == "object" ? e.key : e;
}
function iu(e, t, n) {
  const r = e.length;
  return new Proxy(e, {
    get(l, i, s) {
      if (typeof i == "string") {
        const o = i.charCodeAt(0);
        if (o >= 48 && o <= 57) {
          const u = +i;
          if (Number.isInteger(u) && u >= 0 && u < r) {
            let a = l[u];
            if (typeof a != "object") {
              const d = t[u * 2];
              a = l[u] = {
                index: u,
                key: a,
                start: d,
                size: t[u * 2 + 1],
                end: d + t[u * 2 + 1],
                lane: 0
              }, n.push(u);
            }
            return a;
          }
        }
        if (i === "length") return r;
      }
      return Reflect.get(l, i, s);
    }
  });
}
function $t(e, t, n) {
  let r = n.initialDeps ?? [], l, i = !0;
  function s() {
    const o = e();
    return (o.length !== r.length || o.some((a, d) => r[d] !== a)) && (r = o, l = t(...o), n != null && n.onChange && !(i && n.skipInitialOnChange) && n.onChange(l), i = !1), l;
  }
  return s.updateDeps = (o) => {
    r = o;
  }, s;
}
function su(e, t) {
  if (e === void 0)
    throw new Error("Unexpected undefined");
  return e;
}
const Ve = (e, t) => Math.abs(e - t) < 1.01, Jd = (e, t, n) => {
  let r;
  return Object.assign(
    function(...l) {
      e.clearTimeout(r), r = e.setTimeout(() => t.apply(this, l), n);
    },
    {
      // The handle is closure-local, so a caller that has already
      // unsubscribed has no way to stop a queued call. Teardown paths use
      // this to drop the pending invocation instead of letting it land.
      cancel: () => {
        e.clearTimeout(r);
      }
    }
  );
};
function qd({
  offset: e,
  isScrolling: t,
  elementMax: n,
  holdOffset: r,
  scrollOffset: l,
  pendingWrite: i,
  clampedMaxAtWrite: s,
  ownWriteAt: o
}) {
  var u;
  return t && i === null && e === l ? "spurious" : i !== null && Math.abs(e - i.target) < 1.5 ? "readBack" : i !== null && !i.smooth && n !== null && i.target > n + r + 0.5 && Math.abs(e - (n + r)) < 1.5 || i !== null && !i.smooth && ((u = i.lowMaxes) != null && u.some((a) => Math.abs(e - a) < 1.5)) ? "clampedReadBack" : s !== null && Math.abs(e - s) < 1.5 ? "clampedEcho" : !t && o !== null && Math.abs(e - o) < 1.5 ? "restEcho" : "external";
}
const bd = (e) => e === "smooth" || e === "smoothFinishing";
function eh({
  kind: e,
  offset: t,
  command: n,
  target: r,
  prevOffset: l,
  maxOffset: i
}) {
  let s;
  const o = () => s ?? (s = r());
  return e !== "spurious" && e !== "readBack" && // Our own write, clamped (`clampedReadBack`, #1310): the command is not
  // retired by it, and reconcile retargets below the new max.
  e !== "clampedReadBack" && (n == null ? void 0 : n.index) != null && // Nothing has been written for a command waiting for the tail; these
  // are the fling's events.
  n.phase !== "queued" && // A non-smooth write lands at once, so any other scroll event is the
  // user's, even before reconcile saw the target reached (the target may
  // keep moving, or iOS ignored the write under a finger). A write the
  // browser clamped because the sizer hasn't grown yet reads back at the
  // max, which is also where the fresh target clamps, so the check below
  // keeps it reconciling (#1294). While a smooth scroll's animation may
  // still report, its events look like a user's, so it yields only once it
  // has landed.
  !bd(n.phase) && !Ve(t, n.lastTargetOffset) && !Ve(t, o()) && // The max dropped below where the element was (our last write, or a
  // compensation write since) and the browser clamped it there. The fresh
  // target moved too (an `auto` target that now fits switches edges), so
  // reconcile writes it.
  !(l > t && !Ve(l, t) && Ve(t, i())) && // Our own write reported again at rest (`restEcho`): nothing else has
  // moved the element. Once the target has moved since the command wrote
  // it, reconcile lands the command there (with `scrollend`, a correction's
  // echo arrives before reconcile has run on the measurements behind it).
  // While it has not, reconcile brings the element back only on a frame
  // before this echo; with `scrollend` there is none, and the command ends
  // here.
  (e !== "restEcho" || o() === n.lastTargetOffset) && // A compensation write's clamped echo (#1258) keeps the command. The
  // order is deliberate, not tidiness: this clause stays after `target()`
  // (and `clampedReadBack` before it) because `target()` can rebuild the
  // measurements, so it must run for exactly the events it always did.
  e !== "clampedEcho";
}
const qi = 40;
function th(e) {
  const t = e[e.length - 1];
  if (t === void 0) return !1;
  let n = e.length - 2;
  for (; n >= 0 && t.t - e[n].t < qi; ) n--;
  if (n < 0) return !1;
  const r = e[n];
  let l = n - 1;
  for (; l >= 0 && r.t - e[l].t < qi; ) l--;
  if (l < 0) return !1;
  const i = e[l], s = (t.offset - r.offset) / (t.t - r.t), o = (r.offset - i.offset) / (r.t - i.t);
  return s * o >= 0 && Math.abs(s) >= 2 * Math.abs(o) && Math.abs(s) - Math.abs(o) >= 0.8;
}
function nh(e) {
  const t = e[e.length - 1];
  if (t === void 0) return !1;
  let n = e.length - 2;
  for (; n >= 0 && t.t - e[n].t < qi; ) n--;
  if (n < 0) return !1;
  const r = e[n];
  return Math.abs(t.offset - r.offset) / (t.t - r.t) >= 0.05;
}
let Mn;
const hl = () => {
  if (Mn !== void 0) return Mn;
  if (typeof navigator > "u") return Mn = !1;
  if (/iP(hone|od|ad)/.test(navigator.userAgent)) return Mn = !0;
  const e = navigator.maxTouchPoints;
  return Mn = navigator.platform === "MacIntel" && e !== void 0 && e > 0;
};
let ri;
const rh = () => ri !== void 0 ? ri : ri = hl() && typeof CSS < "u" && typeof CSS.supports == "function" && CSS.supports("overflow-anchor: auto"), lh = () => !hl() || rh();
let Lr;
const ih = () => {
  if (Lr !== void 0) return Lr;
  if (typeof navigator > "u") return Lr = !1;
  const e = navigator.userAgent;
  return Lr = /AppleWebKit/.test(e) && !/Chrome|Chromium|Android|jsdom|HappyDOM/.test(e);
}, Ht = {
  capture: !0,
  passive: !0
};
class sh {
  constructor(t) {
    this.host = t, this._touch = null, this.inMotion = () => this._touch !== null && this._touch.phase !== "lateFling", this.dragging = () => {
      var n;
      return ((n = this._touch) == null ? void 0 : n.phase) === "down" && this._touch.moved;
    }, this.tail = () => {
      var n;
      return ((n = this._touch) == null ? void 0 : n.phase) === "tail" ? this._touch.moved ? "fling" : "tap" : null;
    }, this.onScroll = ({
      isScrolling: n,
      ownReadBack: r,
      moved: l,
      external: i
    }) => {
      var s, o, u;
      return n && ((s = this._touch) == null ? void 0 : s.phase) === "tail" ? this._openTail(this._touch.moved || !r, !1) : ((o = this._touch) == null ? void 0 : o.phase) === "lateFling" && (this.host.now() > this._touch.until ? this._touch = null : i && n && l && this._openTail(!0, !1)), !r && n && l && ((u = this._touch) == null ? void 0 : u.phase) === "down" ? (this._touch.moved = !0, !0) : !1;
    }, this.touchStart = () => {
      this.end(), this._touch = { phase: "down", moved: !1 };
    }, this.touchEnd = () => {
      var n;
      const r = ((n = this._touch) == null ? void 0 : n.phase) === "down" && this._touch.moved;
      this.end(), this._openTail(r, r);
    }, this.end = () => {
      var n;
      const r = this.host.getWindow();
      ((n = this._touch) == null ? void 0 : n.phase) === "tail" && r != null && r.clearTimeout(this._touch.timerId), this._touch = null;
    }, this.listen = (n) => {
      const r = () => this.touchStart(), l = () => this.touchEnd();
      return n.addEventListener("touchstart", r, Ht), n.addEventListener("touchend", l, Ht), n.addEventListener("touchcancel", l, Ht), () => {
        n.removeEventListener(
          "touchstart",
          r,
          Ht
        ), n.removeEventListener("touchend", l, Ht), n.removeEventListener(
          "touchcancel",
          l,
          Ht
        ), this.end();
      };
    }, this._openTail = (n, r) => {
      const l = this.host.getWindow();
      if (l == null) return;
      this.end();
      const i = {
        phase: "tail",
        moved: n,
        awaitingFling: r,
        // Only fires while this tail is current: `end` clears it otherwise.
        timerId: l.setTimeout(() => {
          if (this.host.tailStillMoving()) {
            this._openTail(i.moved, i.awaitingFling);
            return;
          }
          this._touch = i.awaitingFling ? { phase: "lateFling", until: this.host.now() + 1e3 } : null, this.host.onTailClosed();
        }, 150)
      };
      this._touch = i;
    };
  }
  get touch() {
    return this._touch;
  }
}
const ou = (e) => {
  const { clientWidth: t, clientHeight: n } = e;
  return { width: t, height: n };
}, Ec = (e) => {
  const t = /* @__PURE__ */ new Set();
  return {
    schedule: (n) => {
      const r = e.requestAnimationFrame(() => {
        t.delete(r), n();
      });
      t.add(r);
    },
    cancel: () => {
      t.forEach((n) => e.cancelAnimationFrame(n)), t.clear();
    }
  };
}, oh = (e) => e, uh = (e) => {
  const t = e.overscan * Math.max(e.lanes ?? 1, 1), n = Math.max(e.startIndex - t, 0), l = Math.min(e.endIndex + t, e.count - 1) - n + 1, i = new Array(l);
  for (let s = 0; s < l; s++)
    i[s] = n + s;
  return i;
}, ah = (e, t) => {
  const n = e.scrollElement;
  if (!n)
    return;
  const r = e.targetWindow;
  if (!r)
    return;
  const l = (o) => {
    const { width: u, height: a } = o;
    t({ width: Math.round(u), height: Math.round(a) });
  };
  if (l(ou(n)), !r.ResizeObserver)
    return () => {
    };
  const i = Ec(r), s = new r.ResizeObserver(() => {
    const o = () => {
      l(ou(n));
    };
    e.options.useAnimationFrameWithResizeObserver ? i.schedule(o) : o();
  });
  return s.observe(n, { box: "content-box" }), () => {
    s.unobserve(n), i.cancel();
  };
}, bi = {
  passive: !0
}, ch = typeof window > "u" ? !0 : "onscrollend" in window, fh = (e, t, n) => {
  const r = e.scrollElement;
  if (!r)
    return;
  const l = e.targetWindow;
  if (!l)
    return;
  const i = e.options.useScrollendEvent && ch;
  let s = 0;
  const o = i ? null : Jd(
    l,
    () => t(n(r), !1),
    e.options.isScrollingResetDelay
  ), u = (m) => () => {
    s = n(r), o == null || o(), t(s, m);
  }, a = u(!0), d = u(!1);
  return r.addEventListener("scroll", a, bi), i && r.addEventListener("scrollend", d, bi), () => {
    r.removeEventListener("scroll", a), i && r.removeEventListener("scrollend", d), o == null || o.cancel();
  };
}, dh = (e, t) => fh(e, t, (n) => {
  const { horizontal: r, isRtl: l } = e.options;
  return r ? n.scrollLeft * (l && -1 || 1) : n.scrollTop;
}), hh = (e, t, n) => {
  if (n.options.useCachedMeasurements) {
    const r = n.indexFromElement(e), l = n.options.getItemKey(r);
    return n.itemSizeCache.get(l) ?? n.options.estimateSize(r);
  }
  if (t != null && t.borderBoxSize) {
    const r = t.borderBoxSize[0];
    if (r)
      return Math.round(
        r[n.options.horizontal ? "inlineSize" : "blockSize"]
      );
  }
  if (!t) {
    const r = n.indexFromElement(e), l = n.options.getItemKey(r), i = n.itemSizeCache.get(l);
    if (i !== void 0)
      return i;
  }
  return e[n.options.horizontal ? "offsetWidth" : "offsetHeight"];
}, ph = (e, {
  adjustments: t = 0,
  behavior: n
}, r) => {
  var l;
  const { scrollElement: i, options: s } = r, o = e + t, u = s.horizontal && s.isRtl;
  (l = i == null ? void 0 : i.scrollTo) == null || l.call(i, {
    [s.horizontal ? "left" : "top"]: u ? -o : o,
    behavior: n
  });
}, mh = ph, uu = (e, t) => e === "smooth" ? t ? "smoothLanded" : "smooth" : "instant", Tn = (e) => (e == null ? void 0 : e.phase) === "smooth" || (e == null ? void 0 : e.phase) === "smoothLanded";
function gh(e, t, n, r) {
  if (t === 0) return !1;
  const l = r(0), i = /* @__PURE__ */ new Set();
  let s = 0;
  for (; s < e; ) {
    const u = n(s);
    if (u === l) break;
    i.add(u), s++;
  }
  const o = e - s;
  if (o === 0 || o >= t) return !1;
  for (let u = 0; u < o; u++)
    if (r(u) !== n(s + u)) return !1;
  for (let u = o; u < t; u++)
    if (i.has(r(u))) return !1;
  return !0;
}
class vh {
  constructor(t) {
    this.unsubs = [], this._ownInitialOffset = !1, this._detachedFrom = null, this._lastSeenOffset = null, this.scrollElement = null, this.targetWindow = null, this.isScrolling = !1, this._scrollState = null, this.measurementsCache = [], this._singleLaneMeasurements = null, this.itemSizeCache = /* @__PURE__ */ new Map(), this.elementKeys = /* @__PURE__ */ new WeakMap(), this.itemSizeCacheVersion = 0, this.builtMeasurementOptions = null, this.builtItemSizeCacheVersion = -1, this.pendingResizes = [], this.laneAssignments = /* @__PURE__ */ new Map(), this.laneLastIndex = [], this.pendingMin = null, this.prevLanes = void 0, this.lanesChangedFlag = !1, this.lanesSettling = !1, this.initialMeasurementsCacheApplied = !1, this.pendingScrollAnchor = null, this.scrollRect = null, this.scrollOffset = null, this.scrollDirection = null, this._holdOffset = 0, this._wheelTimer = null, this._edgeFlushFrame = null, this._reportedOverscroll = !1, this._trailing = 0, this._drawnListEnd = 1 / 0, this._iosGesture = new sh({
      getWindow: () => this.targetWindow,
      now: () => this.now(),
      // The end of a fling can move less than a pixel per scroll event, so
      // events can stop for 150ms while the fling is still running (seen on
      // an iPhone, 27.0.1). A command waiting for it would then be written
      // into the fling and overridden. The element having moved since the
      // last event means it has not ended: wait again. Not while our own
      // write has yet to report: that moved it.
      tailStillMoving: () => {
        const n = this.scrollState;
        if ((n == null ? void 0 : n.phase) !== "queued" || this.pendingWrite !== null)
          return !1;
        const r = this._readElementOffset();
        return r === null || this._lastElementOffset === null || Math.abs(r - this._lastElementOffset) < 1 ? !1 : (this._lastElementOffset = r, n.samples = [...n.samples ?? [], { t: this.now(), offset: r }], !0);
      },
      onTailClosed: () => {
        const n = this.scrollState;
        (n == null ? void 0 : n.phase) === "queued" && nh(n.samples ?? []) && (this.scrollState = null), this._flushHoldIfReady(!0), this._writeAwaitingCommand(), this._retryClampedAdjustment();
      }
    }), this._lastElementOffset = null, this.pendingWrite = null, this._ownWriteAt = null, this._clampedAdjustment = null, this.elementsCache = /* @__PURE__ */ new Map(), this._resizeBatch = null, this._dropQueued = !1, this._remountedNodes = /* @__PURE__ */ new WeakSet(), this._measuringRemount = !1, this.now = () => {
      var n, r, l;
      return ((l = (r = (n = this.targetWindow) == null ? void 0 : n.performance) == null ? void 0 : r.now) == null ? void 0 : l.call(r)) ?? Date.now();
    }, this.observer = /* @__PURE__ */ (() => {
      let n = null, r = null, l = !1, i = !1;
      const s = /* @__PURE__ */ new Set(), o = () => {
        if (n)
          return n;
        const a = this.targetWindow;
        if (!a || !a.ResizeObserver)
          return null;
        const d = r = Ec(a);
        return n = new a.ResizeObserver((m) => {
          const f = () => {
            const S = { sync: !1 };
            this._resizeBatch = S;
            try {
              m.forEach(u);
            } finally {
              this._resizeBatch = null, S.notify && (this.notify(S.sync), this._noteClampMax(), this._flushHoldIfReady(!0), this._retryClampedAdjustment(), this.measureElement(null));
            }
          };
          if (this.options.useAnimationFrameWithResizeObserver)
            d.schedule(f);
          else {
            l = !0;
            try {
              f();
            } finally {
              l = !1;
            }
          }
        });
      }, u = (a) => {
        const d = a.target, m = this.indexFromElement(d);
        if (!d.isConnected) {
          this.observer.unobserve(d);
          const f = this.elementKeys.get(d);
          f !== void 0 && this.elementsCache.get(f) === d && this.elementsCache.delete(f);
          return;
        }
        if (this.isIndexInRange(m) && this.shouldMeasureDuringScroll(m)) {
          this._measuringRemount = this._remountedNodes.delete(d);
          try {
            this.resizeItem(m, this.options.measureElement(d, a, this));
          } finally {
            this._measuringRemount = !1;
          }
        }
      };
      return {
        disconnect: () => {
          var a;
          (a = o()) == null || a.disconnect(), r == null || r.cancel(), s.clear(), i = !1, n = null, r = null;
        },
        observe: (a) => {
          const d = o();
          if (d) {
            if (!l) {
              d.observe(a, { box: "border-box" });
              return;
            }
            s.add(a), i || (i = !0, r == null || r.schedule(() => {
              i = !1, s.forEach((m) => {
                m.isConnected && (n == null || n.observe(m, { box: "border-box" }));
              }), s.clear();
            }));
          }
        },
        unobserve: (a) => {
          var d;
          s.delete(a), (d = o()) == null || d.unobserve(a);
        },
        isDelivering: () => l,
        asDelivery: (a) => {
          const d = l;
          l = !0;
          try {
            a();
          } finally {
            l = d;
          }
        }
      };
    })(), this.range = null, this.setOptions = (n) => {
      var r, l;
      const i = {
        debug: !1,
        initialOffset: 0,
        overscan: 1,
        paddingStart: 0,
        paddingEnd: 0,
        scrollPaddingStart: 0,
        scrollPaddingEnd: 0,
        horizontal: !1,
        getItemKey: oh,
        rangeExtractor: uh,
        onChange: () => {
        },
        measureElement: hh,
        initialRect: { width: 0, height: 0 },
        scrollMargin: 0,
        gap: 0,
        indexAttribute: "data-index",
        initialMeasurementsCache: [],
        lanes: 1,
        anchorTo: "start",
        followOnAppend: !1,
        scrollEndThreshold: 1,
        isScrollingResetDelay: 150,
        enabled: !0,
        isRtl: !1,
        useScrollendEvent: !1,
        useAnimationFrameWithResizeObserver: !1,
        laneAssignmentMode: "estimate",
        useCachedMeasurements: !1
      };
      for (const m in n) {
        const f = n[m];
        f !== void 0 && (i[m] = f);
      }
      this._ownInitialOffset = n.initialOffset !== void 0;
      const s = this.options;
      let o = null, u = null, a = !1;
      if (s !== void 0 && s.enabled && i.enabled && i.anchorTo === "end" && this.scrollElement !== null) {
        const m = s.count, f = i.count, S = s.lanes === 1 && this.canShiftFromPendingResizes(), v = S ? this.measurementsCache : this.getMeasurements(), g = ((r = this._singleLaneMeasurements) == null ? void 0 : r.items) ?? v, C = (k) => Vt(g[k]), h = m > 0 ? C(0) : null, c = m > 0 ? C(m - 1) : null, y = f !== m || m > 0 && f > 0 && (i.getItemKey(0) !== h || i.getItemKey(f - 1) !== c), w = i.paddingStart !== s.paddingStart, E = i.getItemKey !== s.getItemKey && i.scrollMargin === s.scrollMargin && this.scrollState === null && this.pendingScrollAnchor === null && this._clampedAdjustment === null;
        if (y || w || E) {
          a = y;
          let k = m > 0 ? S ? this.pendingItemForOffset(this.getScrollOffset()) : this.getVirtualItemForOffset(this.getScrollOffset()) ?? v[0] : null;
          for (; k && !S && v[k.index].size === 0 && ((l = v[k.index + 1]) == null ? void 0 : l.start) === k.start; )
            k = v[k.index + 1];
          k && (o = [
            k.key,
            this.getScrollOffset() - k.start,
            k.start,
            k.index
          ]);
          const x = i.followOnAppend === !0 ? "auto" : i.followOnAppend || null;
          x && f > 0 && // The key check first: `isAtEnd` reads the element's layout, and
          // a new `getItemKey` brings every render here.
          (m === 0 || i.getItemKey(f - 1) !== c) && this.isAtEnd(s.scrollEndThreshold) && (f > m || gh(
            m,
            f,
            C,
            i.getItemKey
          )) && (u = x);
        }
      }
      this.options = i, a && (this.pendingMin = 0, this.itemSizeCacheVersion++);
      let d = null;
      if (o && this.scrollOffset !== null && !this._awaitingCommandReadBack()) {
        const [m, f, S, v] = o, g = this.getMeasurements(), { count: C, getItemKey: h } = this.options;
        let c = v < C && h(v) === m ? v : 0;
        for (; c < C && h(c) !== m; )
          c++;
        if (c < C) {
          const p = g[c];
          if (p && (a || Math.abs(p.start - S) > 0.01)) {
            const y = Math.max(0, p.start + f);
            !u && y !== this.scrollOffset && (d = y - this.scrollOffset, this.scrollOffset = y);
          }
        }
      }
      u ? this.pendingScrollAnchor = { kind: "follow", behavior: u } : d !== null && (this._canWriteScroll() ? this.pendingScrollAnchor = { kind: "anchor", delta: d } : (this._holdOffset += d, this._followAnchor(d)));
    }, this.notify = (n) => {
      var r, l;
      (l = (r = this.options).onChange) == null || l.call(r, this, n);
    }, this.maybeNotify = $t(
      () => (this.calculateRange(), [
        this.isScrolling,
        this.range ? this.range.startIndex : null,
        this.range ? this.range.endIndex : null
      ]),
      (n) => {
        this.notify(n);
      },
      {
        key: !1,
        debug: () => this.options.debug,
        initialDeps: [
          this.isScrolling,
          this.range ? this.range.startIndex : null,
          this.range ? this.range.endIndex : null
        ]
      }
    ), this.cleanup = () => {
      var n;
      this.unsubs.filter(Boolean).forEach((r) => r()), this.unsubs = [], this.scrollState = null, this.observer.disconnect(), this.rafId != null && this.targetWindow && (this.targetWindow.cancelAnimationFrame(this.rafId), this.rafId = null), (n = this._momentumStop) == null || n.restore(), this._momentumStop = null, this.isScrolling = !1, this.scrollDirection = null, this._holdOffset = 0, this.targetWindow && (this._wheelTimer !== null && this.targetWindow.clearTimeout(this._wheelTimer), this._edgeFlushFrame !== null && this.targetWindow.cancelAnimationFrame(this._edgeFlushFrame)), this._wheelTimer = null, this._edgeFlushFrame = null, this._reportedOverscroll = !1, this._trailing = 0, this._clampedAdjustment = null, this.pendingWrite = null, this._ownWriteAt = null, this.scrollElement !== null && (this._detachedFrom = this.scrollElement), this.scrollElement = null, this.targetWindow = null;
    }, this._didMount = () => () => {
      this.cleanup();
    }, this._willUpdate = () => {
      var n;
      const r = this.options.enabled ? this.options.getScrollElement() : null;
      if (this.scrollElement !== r) {
        if (this.cleanup(), !r) {
          this.maybeNotify();
          return;
        }
        if (this.scrollElement = r, this.scrollElement && "ownerDocument" in this.scrollElement ? this.targetWindow = this.scrollElement.ownerDocument.defaultView : this.targetWindow = ((n = this.scrollElement) == null ? void 0 : n.window) ?? null, this._ownInitialOffset) {
          if (r === this._detachedFrom && this.scrollOffset !== null) {
            const s = this._readElementOffset();
            s !== null && this._lastSeenOffset !== null && Math.abs(s - this._lastSeenOffset) > 1 && (this.scrollOffset = s);
          }
        } else {
          const s = this._readElementOffset();
          s !== null && (this.scrollOffset = s);
        }
        this._detachedFrom = null, this.elementsCache.forEach((s) => {
          this.observer.observe(s);
        });
        let i = !1;
        if (this.unsubs.push(
          this.options.observeElementRect(this, (s) => {
            this.options.useCachedMeasurements || (this.scrollRect = s, this.maybeNotify(), i && this.measureElement(null));
          })
        ), i = !0, this.unsubs.push(
          this.options.observeElementOffset(this, (s, o) => {
            var u, a, d, m;
            const f = o ? this._elementMaxScrollOffset() : null;
            this._readTrailing(f);
            const S = this._reportedOverscroll;
            this._reportedOverscroll = s < 0 || f !== null && s > f + 1;
            const v = s;
            this._lastElementOffset = v, this._lastSeenOffset = v, s = this._toLayoutOffset(s);
            const g = this._classifyScrollEvent(
              s,
              o,
              f
            );
            if (g === "spurious") return;
            g === "readBack" ? s = this.pendingWrite.target : g === "clampedReadBack" && ((u = this.scrollState) == null ? void 0 : u.index) != null && // Not `elementMax`: an adapter can report the read-back at rest.
            s < this.getMaxScrollOffset() - 1.5 ? this.scrollState.lastTargetOffset = s : eh({
              kind: g,
              offset: s,
              command: this.scrollState,
              target: () => this.getScrollStateTarget(this.scrollState),
              prevOffset: this.getScrollOffset(),
              maxOffset: () => this.getMaxScrollOffset()
            }) && (this.scrollState = null), this.pendingWrite = null, g === "readBack" || g === "clampedReadBack" || g === "clampedEcho" ? this._ownWriteAt = s : g !== "restEcho" && (this._ownWriteAt = null), this._clampedAdjustment !== null && Math.abs(s - this._clampedAdjustment.maxAtWrite) >= 1.5 && (this._clampedAdjustment = null);
            const C = this.getScrollOffset(), h = this.scrollDirection;
            this.scrollDirection = o ? C === s ? this.scrollDirection : C < s ? "forward" : "backward" : null, this.scrollOffset = s, this.isScrolling = o;
            const c = this.scrollState;
            if ((c == null ? void 0 : c.phase) === "queued" && g === "external" && o)
              if (S || this._reportedOverscroll)
                c.samples = [];
              else {
                const p = this.now();
                c.samples = [
                  ...(c.samples ?? []).filter(
                    (y) => p - y.t <= 200
                  ),
                  { t: p, offset: v }
                ], (h !== null && this.scrollDirection !== h || th(c.samples)) && (this.scrollState = null);
              }
            this._iosGesture.onScroll({
              isScrolling: o,
              ownReadBack: g === "readBack",
              moved: s !== C,
              // Neither our write's read-back nor a frame of our smooth
              // animation: the user or a fling moved it.
              external: g === "external" && ((a = this.scrollState) == null ? void 0 : a.phase) !== "smooth" && ((d = this.scrollState) == null ? void 0 : d.phase) !== "smoothFinishing"
            }) && // The user scrolls: a command still waiting for the tail is
            // theirs to override, like a written one would be.
            ((m = this.scrollState) == null ? void 0 : m.phase) === "queued" && (this.scrollState = null), this._flushHoldIfReady(!0), this._flushHoldAtTop(), this.scrollState && this.scheduleScrollReconcile(), this.maybeNotify();
          })
        ), "addEventListener" in this.scrollElement) {
          const s = this.scrollElement;
          if (this.unsubs.push(this._iosGesture.listen(s)), ih()) {
            const o = () => {
              const u = this.targetWindow;
              u !== null && (this._wheelTimer !== null && u.clearTimeout(this._wheelTimer), this._wheelTimer = u.setTimeout(() => {
                this._wheelTimer = null, this._flushHoldIfReady(!0), this._retryClampedAdjustment();
              }, 150), this._flushHoldAtTop());
            };
            s.addEventListener("wheel", o, bi), this.unsubs.push(() => s.removeEventListener("wheel", o));
          }
        }
        this._scrollToOffset(this.getScrollOffset()), this._readTrailing(this._elementMaxScrollOffset()), this.maybeNotify();
      }
      this._noteClampMax();
      const l = this.pendingScrollAnchor;
      if (this.pendingScrollAnchor = null, l && this.scrollElement && this.options.enabled)
        if (l.kind === "anchor")
          this._clampedAdjustment = this._clampedBy(this.getScrollOffset()), this._canWriteScroll() ? Tn(this.scrollState) && !this._landedBeforeAnchor(this.scrollState, l.delta) ? this._clampedAdjustment = null : (this._followAnchor(l.delta), this._scrollToOffset(this.getScrollOffset())) : (this._holdOffset += l.delta, this._followAnchor(l.delta), this.notify(!1));
        else {
          const i = this.scrollState, s = i != null && i.toEnd ? i.onSettled : void 0;
          i && s && (i.onSettled = void 0), this.scrollToEnd({ behavior: l.behavior, onSettled: s });
        }
      this._flushHoldIfReady(!1), this._retryClampedAdjustment(!0);
    }, this._classifyScrollEvent = (n, r, l) => {
      var i;
      return qd({
        offset: n,
        isScrolling: r,
        elementMax: l,
        holdOffset: this._holdOffset,
        scrollOffset: this.scrollOffset,
        pendingWrite: this.pendingWrite,
        clampedMaxAtWrite: ((i = this._clampedAdjustment) == null ? void 0 : i.maxAtWrite) ?? null,
        ownWriteAt: this._ownWriteAt
      });
    }, this._retryClampedAdjustment = (n = !1) => {
      if (!this.scrollElement || !this.options.enabled || !this._canWriteScroll())
        return;
      const r = this._clampedAdjustment;
      if (r !== null) {
        const { target: i, maxAtWrite: s } = r, o = this.getMaxScrollOffset();
        if (o > s + 0.5) {
          this._clampedAdjustment = i > o + 0.5 ? { target: i, maxAtWrite: o } : null, this._scrollToOffset(i);
          return;
        }
      }
      const l = (r == null ? void 0 : r.target) ?? this.scrollOffset;
      if (n && l !== null && (r !== null || l > 0 && this._holdOffset === 0) && this._isUnscrollable()) {
        this._clampedAdjustment = null;
        const i = this.scrollOffset !== null && this.scrollOffset > 0;
        i && (this.scrollOffset = 0), this.pendingWrite !== null && Ve(this.pendingWrite.target, l) && (this.pendingWrite.target = 0), this.scrollState !== null && this.scrollState.index == null && (this.scrollState.lastTargetOffset = 0), i && this.notify(!1);
      }
    }, this._writeAwaitingCommand = () => {
      const n = this.scrollState;
      if (n === null || n.phase !== "queued") return;
      const { behavior: r } = n;
      this.getMeasurements(), n.index != null && n.align === "auto" && (n.autoEdge = this.getAutoEdge(n.index));
      const l = this.getScrollStateTarget(n);
      n.lastTargetOffset = l, this._clampedAdjustment = null, n.phase = uu(
        r,
        n.index != null && Ve(l, this.getScrollOffset())
      ), this._scrollToOffset(l, { behavior: r }), this.scheduleScrollReconcile();
    }, this._readElementOffset = () => {
      const n = this.scrollElement;
      if (n == null) return null;
      const { horizontal: r, isRtl: l } = this.options;
      return typeof n.scrollTop == "number" ? r ? n.scrollLeft * (l && -1 || 1) : n.scrollTop : typeof n.scrollY == "number" ? r ? n.scrollX * (l && -1 || 1) : n.scrollY : null;
    }, this._canWriteScroll = () => !(hl() && this._iosGesture.inMotion()) && !this._reportedOverscroll && this._wheelTimer === null, this._holdAtTop = () => {
      if (this._holdOffset === 0) return !1;
      const n = this._readElementOffset();
      return n !== null && Math.min(n, n + this._holdOffset) < this.options.scrollMargin + 1;
    }, this._flushHoldAtTop = () => {
      const n = this.targetWindow;
      n === null || this._wheelTimer === null || this._edgeFlushFrame !== null || !this._holdAtTop() || (this._edgeFlushFrame = n.requestAnimationFrame(() => {
        this._edgeFlushFrame = n.requestAnimationFrame(() => {
          this._edgeFlushFrame = null, !(this._wheelTimer === null || !this._holdAtTop()) && (n.clearTimeout(this._wheelTimer), this._wheelTimer = null, this._flushHoldIfReady(!0), this._retryClampedAdjustment());
        });
      }));
    }, this._flushHoldIfReady = (n) => {
      var r;
      if (this._holdOffset === 0 || !this.scrollElement || !this.options.enabled || !this._canWriteScroll() || ((r = this.scrollState) == null ? void 0 : r.phase) === "smooth") return;
      this._holdOffset = 0, this.scrollOffset !== null && this.scrollOffset < 0 && (this.scrollOffset = 0), this.notify(n);
      const l = this.getCommandWrittenOffset() ?? this.getScrollOffset();
      this._clampedAdjustment = this._clampedBy(l), this._scrollToOffset(l);
    }, this.rafId = null, this.getSize = () => this.options.enabled ? (this.scrollRect = this.scrollRect ?? this.options.initialRect, this.scrollRect[this.options.horizontal ? "width" : "height"]) : (this.scrollRect = null, 0), this.getScrollOffset = () => this.options.enabled ? (this.scrollOffset = this.scrollOffset ?? (typeof this.options.initialOffset == "function" ? this.options.initialOffset(this) : this.options.initialOffset), this.scrollOffset) : (this.scrollOffset = null, 0), this.getMeasurementOptions = $t(
      () => [
        this.options.count,
        this.options.paddingStart,
        this.options.scrollMargin,
        this.options.getItemKey,
        this.options.enabled,
        this.options.lanes,
        this.options.laneAssignmentMode,
        this.options.gap
      ],
      (n, r, l, i, s, o, u, a) => (this.prevLanes !== void 0 && this.prevLanes !== o && (this.lanesChangedFlag = !0), this.prevLanes = o, this.pendingMin = null, {
        count: n,
        paddingStart: r,
        scrollMargin: l,
        getItemKey: i,
        enabled: s,
        lanes: o,
        laneAssignmentMode: u,
        gap: a
      }),
      {
        key: !1
      }
    ), this.laneKey = (n, r) => this.options.laneAssignmentMode === "measured" ? r : n, this.isIndexInRange = (n) => n >= 0 && n < this.options.count, this.getMeasurements = $t(
      () => [this.getMeasurementOptions(), this.itemSizeCacheVersion],
      (n, r) => {
        var l;
        const {
          count: i,
          paddingStart: s,
          scrollMargin: o,
          getItemKey: u,
          enabled: a,
          lanes: d,
          laneAssignmentMode: m,
          gap: f
        } = n, S = d === 1 && this.pendingResizes.length > 0 && this.canShiftFromPendingResizes() && this.pendingResizes.every(
          ({ index: y }) => Vt(this._singleLaneMeasurements.items[y]) === u(y)
        ) ? this.pendingResizes : null;
        this.builtMeasurementOptions = n, this.builtItemSizeCacheVersion = r, this.pendingResizes = [];
        const v = this.itemSizeCache;
        if (!a)
          return this.measurementsCache = [], this._singleLaneMeasurements = null, this.itemSizeCache.clear(), this.laneAssignments.clear(), this.initialMeasurementsCacheApplied = !1, [];
        if (m === "estimate" && this.laneAssignments.size > i)
          for (const y of this.laneAssignments.keys())
            typeof y == "number" && y >= i && this.laneAssignments.delete(y);
        this.lanesChangedFlag && (this.lanesChangedFlag = !1, this.lanesSettling = !0, this.measurementsCache = [], this._singleLaneMeasurements = null, this.itemSizeCache.clear(), this.laneAssignments.clear(), this.pendingMin = null), !this.initialMeasurementsCacheApplied && this.measurementsCache.length === 0 && !this.lanesSettling && (this.initialMeasurementsCacheApplied = !0, this.measurementsCache = this.options.initialMeasurementsCache, this.measurementsCache.forEach((y) => {
          this.itemSizeCache.set(y.key, y.size), d > 1 && (m === "measured" || y.index >= d) && y.index < i && Number.isInteger(y.lane) && y.lane >= 0 && y.lane < d && u(y.index) === y.key && this.laneAssignments.set(
            this.laneKey(y.index, y.key),
            y.lane
          );
        }));
        const g = this.lanesSettling ? 0 : this.pendingMin ?? 0;
        if (this.pendingMin = null, this.lanesSettling && this.measurementsCache.length === i && (this.lanesSettling = !1), d === 1 && S) {
          const { flat: y, items: w, built: E } = this._singleLaneMeasurements, k = Array.from(
            new Set(S.map((N) => N.index))
          ).sort((N, Z) => N - Z), x = k.map((N) => {
            const Z = v.get(Vt(w[N])), ae = typeof Z == "number" ? Z : this.options.estimateSize(N), Pe = ae - y[N * 2 + 1];
            return y[N * 2 + 1] = ae, Pe;
          });
          let I = 0;
          for (let N = 0; N < k.length; N++) {
            if (I += x[N], I === 0) continue;
            const Z = N + 1 < k.length ? k[N + 1] + 1 : i;
            for (let ae = k[N] + 1; ae < Z; ae++) y[ae * 2] += I;
          }
          let M = 0;
          for (const N of E)
            N < k[0] ? E[M++] = N : w[N] = Vt(w[N]);
          E.length = M, this._singleLaneMeasurements = { flat: y, items: w, built: E };
          const K = iu(w, y, E);
          return this.measurementsCache = K, K;
        }
        if (d === 1) {
          const y = i * 2;
          let w = (l = this._singleLaneMeasurements) == null ? void 0 : l.flat;
          if (!w || w.length < y) {
            const M = new Float64Array(y);
            w && g > 0 && M.set(w.subarray(0, g * 2)), w = M;
          }
          const E = g === 0 ? new Array(i) : this._singleLaneMeasurements.items.slice();
          let k;
          if (g === 0)
            k = s + o;
          else {
            const M = g - 1;
            k = w[M * 2] + w[M * 2 + 1] + f;
          }
          for (let M = g; M < i; M++) {
            const K = u(M);
            E[M] = K;
            const N = v.get(K), Z = typeof N == "number" ? N : this.options.estimateSize(M);
            w[M * 2] = k, w[M * 2 + 1] = Z, k += Z + f;
          }
          const x = g === 0 ? [] : this._singleLaneMeasurements.built.filter((M) => M < g);
          this._singleLaneMeasurements = { flat: w, items: E, built: x };
          const I = iu(E, w, x);
          return this.measurementsCache = I, I;
        }
        const C = this.measurementsCache.slice(0, g), h = new Array(d).fill(
          void 0
        ), c = new Float64Array(d);
        let p = 0;
        for (let y = 0; y < g; y++) {
          const w = C[y];
          w && (h[w.lane] === void 0 && p++, h[w.lane] = y, c[w.lane] = w.end);
        }
        for (let y = g; y < i; y++) {
          const w = u(y), E = this.laneKey(y, w), k = this.laneAssignments.get(E);
          let x, I;
          const M = m === "estimate" || v.has(w);
          if (k !== void 0 && this.options.lanes > 1) {
            x = k;
            const ae = h[x], Pe = ae !== void 0 ? C[ae] : void 0;
            I = Pe ? Pe.end + f : s + o;
          } else if (p === d) {
            let ae = 0, Pe = c[0], Bt = h[0];
            for (let We = 1; We < d; We++) {
              const O = c[We];
              (O < Pe || O === Pe && h[We] < Bt) && (ae = We, Pe = O, Bt = h[We]);
            }
            x = ae, I = Pe + f, M && this.laneAssignments.set(E, x);
          } else
            x = h.indexOf(void 0), I = s + o, M && this.laneAssignments.set(E, x);
          const K = v.get(w), N = typeof K == "number" ? K : this.options.estimateSize(y), Z = I + N;
          C[y] = {
            index: y,
            start: I,
            size: N,
            end: Z,
            key: w,
            lane: x
          }, h[x] === void 0 && p++, h[x] = y, c[x] = Z;
        }
        return this.measurementsCache = C, this.laneLastIndex = h, C;
      },
      {
        key: !1,
        debug: () => this.options.debug
      }
    ), this.calculateRange = $t(
      () => [
        this.getMeasurements(),
        this.getSize(),
        this.getScrollOffset(),
        this.options.lanes,
        // scrollOffset is measured in the scroll element and the layout total
        // from the list start, so the list ends scrollMargin further down.
        this._getLayoutTotalSize() + this.options.scrollMargin,
        this._trailing
      ],
      (n, r, l, i, s, o) => {
        if (n.length === 0 || r === 0)
          return this.range = null, null;
        const u = Math.max(s + o - r, 0);
        return this.range = Sh(
          n,
          r,
          Math.min(l, u),
          i,
          // Pass the typed array so binary search + forward-walk can read
          // start/end directly from Float64Array, skipping the Proxy traps.
          i === 1 && this._singleLaneMeasurements !== null ? this._singleLaneMeasurements.flat : null,
          this.laneLastIndex
        ), this.range;
      },
      {
        key: !1,
        debug: () => this.options.debug
      }
    ), this.getVirtualIndexes = $t(
      () => {
        let n = null, r = null;
        const l = this.calculateRange();
        return l && (n = l.startIndex, r = l.endIndex), this.maybeNotify.updateDeps([this.isScrolling, n, r]), [
          this.options.rangeExtractor,
          this.options.overscan,
          this.options.count,
          n,
          r,
          this.options.lanes
        ];
      },
      (n, r, l, i, s, o) => i === null || s === null ? [] : n({
        startIndex: i,
        endIndex: s,
        overscan: r,
        count: l,
        lanes: o
      }),
      {
        key: !1,
        debug: () => this.options.debug
      }
    ), this.indexFromElement = (n) => {
      const r = this.options.indexAttribute, l = n.getAttribute(r);
      return l ? parseInt(l, 10) : (console.warn(
        `Missing attribute name '${r}={index}' on measured element.`
      ), -1);
    }, this.shouldMeasureDuringScroll = (n) => {
      var r, l;
      if (((r = this.scrollState) == null ? void 0 : r.phase) !== "smooth")
        return !0;
      const i = this.scrollState.index ?? ((l = this.getVirtualItemForOffset(this.scrollState.lastTargetOffset)) == null ? void 0 : l.index);
      if (i !== void 0 && this.range) {
        const s = Math.max(
          this.options.overscan,
          Math.ceil((this.range.endIndex - this.range.startIndex) / 2)
        ), o = Math.max(0, i - s), u = Math.min(
          this.options.count - 1,
          i + s
        );
        return n >= o && n <= u;
      }
      return !0;
    }, this.remeasureMountedRows = () => {
      this.elementsCache.forEach((n) => {
        this.observer.unobserve(n), this.observer.observe(n);
      });
    }, this.dropDisconnected = () => {
      this.elementsCache.forEach((n, r) => {
        n.isConnected || (this.observer.unobserve(n), this.elementsCache.delete(r));
      });
    }, this.measureElement = (n) => {
      if (!n) {
        this.dropDisconnected(), this._dropQueued || (this._dropQueued = !0, queueMicrotask(() => {
          this._dropQueued = !1, this.dropDisconnected();
        }));
        return;
      }
      if (!n.isConnected && !n.getAttribute(this.options.indexAttribute)) {
        const s = this.observer.isDelivering();
        queueMicrotask(() => {
          n.getAttribute(this.options.indexAttribute) ? s ? this.observer.asDelivery(() => this.measureElement(n)) : this.measureElement(n) : this.indexFromElement(n);
        });
        return;
      }
      const r = this.indexFromElement(n);
      if (!this.isIndexInRange(r)) return;
      const l = this.options.getItemKey(r), i = this.elementsCache.get(l);
      if (i !== n) {
        i && this.observer.unobserve(i);
        const s = this.elementKeys.get(n);
        s !== void 0 && this.elementsCache.get(s) === n && (this.elementsCache.delete(s), this.observer.unobserve(n)), this.observer.observe(n), this.elementsCache.set(l, n), this.elementKeys.set(n, l), s !== void 0 ? this._remountedNodes.delete(n) : i === void 0 && this.itemSizeCache.has(l) && this._remountedNodes.add(n);
      }
      n.isConnected && (!this.isScrolling || this.scrollState) && this.shouldMeasureDuringScroll(r) && this.resizeItem(r, this.options.measureElement(n, void 0, this));
    }, this.onlyPendingResizesSinceBuild = () => this.itemSizeCacheVersion === this.builtItemSizeCacheVersion + this.pendingResizes.length, this.canShiftFromPendingResizes = () => (this.options.lanes === 1 ? this._singleLaneMeasurements !== null : this.options.laneAssignmentMode === "estimate") && !this.lanesChangedFlag && !this.lanesSettling && this.getMeasurementOptions() === this.builtMeasurementOptions && this.onlyPendingResizesSinceBuild(), this.callbackItem = (n, r, l, i) => {
      const s = this.measurementsCache[n];
      return s && s.start === l && s.size === i ? s : {
        index: n,
        key: r,
        start: l,
        size: i,
        end: l + i,
        lane: (s == null ? void 0 : s.lane) ?? 0
      };
    }, this.resizeItem = (n, r) => {
      var l, i, s, o;
      if (!this.isIndexInRange(n)) return;
      (this.getMeasurementOptions() !== this.builtMeasurementOptions || !this.onlyPendingResizesSinceBuild()) && this.getMeasurements();
      let u = 0;
      const a = this.options.lanes === 1 ? 0 : ((l = this.measurementsCache[n]) == null ? void 0 : l.lane) ?? 0, d = this.options.anchorTo === "end" && this.options.lanes === 1 && !Tn(this.scrollState) && this.canShiftFromPendingResizes();
      let m = 0;
      if ((i = this._resizeBatch) != null && i.sync || d)
        if (this.canShiftFromPendingResizes())
          for (const c of this.pendingResizes)
            c.index < n && c.lane === a && (u += c.delta), m += c.delta;
        else
          this.getMeasurements();
      let f, S, v;
      const g = (s = this._singleLaneMeasurements) == null ? void 0 : s.flat;
      if (this.options.lanes === 1 && g != null)
        v = this.options.getItemKey(n), S = g[n * 2] + u, f = g[n * 2 + 1];
      else {
        const c = this.measurementsCache[n];
        if (!c) return;
        v = c.key, S = c.start + u, f = c.size;
      }
      const C = this.itemSizeCache.get(v) ?? f, h = r - C;
      if (h !== 0) {
        const c = d ? this.singleLaneTotalSize(m) : void 0, p = this.options.anchorTo === "end" && !Tn(this.scrollState) && this.getVirtualDistanceFromEnd(c) <= this.options.scrollEndThreshold, y = p ? c ?? this._getLayoutTotalSize() : 0, w = p && d ? this.singleLaneTotalSize(m + h) : void 0, E = this.getScrollOffset(), x = this._measuringRemount || !this.itemSizeCache.has(v) ? (
          // First measurement: compensate any item whose top sits above the
          // fold — the estimate→actual delta must be corrected regardless of
          // scroll direction, since the whole estimated block was above it.
          // The same holds for a remounted row: the cached size is all the
          // layout had for it while it was out of the range.
          S < E
        ) : (
          // Re-measurement: only compensate an item that is ENTIRELY above the
          // fold. An item that merely *spans* the fold (top above, bottom
          // below — e.g. a streaming chat message growing at its bottom)
          // changes size *below* the anchor point, so shifting scrollTop by the
          // delta would drag the viewport downward on every growth (#1218).
          // Also skip during backward scroll to avoid the "items jump while
          // scrolling up" cascade.
          S + C <= E && this.scrollDirection !== "backward"
        ), I = !Tn(this.scrollState) && (this.shouldAdjustScrollPositionOnItemSizeChange !== void 0 ? this.shouldAdjustScrollPositionOnItemSizeChange(
          // The callback expects a VirtualItem; build one lazily only
          // when the consumer actually supplied a custom predicate. The
          // cached one is stale once an earlier entry of this batch
          // shifted it, or this row was resized since the last build.
          this.callbackItem(n, v, S, C),
          h,
          this
        ) : x);
        (this.pendingMin === null || n < this.pendingMin) && (this.pendingMin = n), this.itemSizeCache.set(v, r), this.itemSizeCacheVersion++, this.pendingResizes.push({ index: n, delta: h, lane: a });
        let M = !1;
        if (this._awaitingCommandReadBack() || (p ? M = this.applyScrollAdjustment(
          (w ?? this._getLayoutTotalSize()) - y
        ) : I && (M = this.applyScrollAdjustment(h))), this._resizeBatch) {
          this._resizeBatch.notify = !0, (o = this._resizeBatch).sync || (o.sync = M);
          return;
        }
        this.notify(M), this._noteClampMax(), this._flushHoldIfReady(!0), this._retryClampedAdjustment();
      } else if (!this.options.useCachedMeasurements) {
        this.itemSizeCache.has(v) || this.itemSizeCache.set(v, r);
        const c = this.laneKey(n, v);
        if (this.options.lanes > 1 && !this.laneAssignments.has(c)) {
          const p = this.getMeasurements()[n];
          p && this.laneAssignments.set(c, p.lane);
        }
      }
    }, this.getVirtualItems = $t(
      () => [this.getVirtualIndexes(), this.getMeasurements(), this._holdOffset],
      (n, r, l) => {
        const i = [];
        for (let s = 0, o = n.length; s < o; s++) {
          const u = n[s], a = r[u];
          i.push(
            l === 0 ? a : {
              ...a,
              start: a.start - l,
              end: a.end - l
            }
          );
        }
        return i;
      },
      {
        key: !1,
        debug: () => this.options.debug
      }
    ), this.getVirtualItemForOffset = (n) => {
      var r;
      const l = this.getMeasurements();
      if (l.length === 0)
        return;
      const i = (r = this._singleLaneMeasurements) == null ? void 0 : r.flat, s = this.options.lanes === 1 && i != null, o = es(
        0,
        l.length - 1,
        s ? (u) => i[u * 2] : (u) => su(l[u]).start,
        n
      );
      return su(l[o]);
    }, this._noteClampMax = () => {
      if (!this._awaitingCommandReadBack()) return;
      const n = this._elementMaxScrollOffset();
      if (n === null) return;
      const r = this.pendingWrite, l = Math.max(n, 0) + this._holdOffset;
      if (l >= r.target) return;
      const i = r.lowMaxes ?? (r.lowMaxes = []);
      i[i.length - 1] !== l && i.push(l);
    }, this.getMaxScrollOffset = () => (this._elementMaxScrollOffset() ?? 0) + this._holdOffset, this._toLayoutOffset = (n) => {
      var r;
      let l = n + this._holdOffset;
      return ((r = this.pendingScrollAnchor) == null ? void 0 : r.kind) === "anchor" && (l += this.pendingScrollAnchor.delta), l;
    }, this._readTrailing = (n) => {
      if (n === null) return;
      const r = n + this.getSize() - this._drawnListEnd;
      this._trailing = r > 0 ? r : 0;
    }, this._elementMaxScrollOffset = () => {
      const n = this.scrollElement;
      if (n === null) return null;
      if ("scrollHeight" in n)
        return this.options.horizontal ? n.scrollWidth - n.clientWidth : n.scrollHeight - n.clientHeight;
      if ("document" in n) {
        const r = n.document.documentElement;
        return this.options.horizontal ? r.scrollWidth - n.innerWidth : r.scrollHeight - n.innerHeight;
      }
      return null;
    }, this._momentumStop = null, this._stopMomentum = (n) => {
      const r = this.scrollElement, l = this.targetWindow;
      if (r === null || l === null) return;
      const i = "document" in r ? r.document.scrollingElement : r;
      if (!(i != null && i.style)) return;
      if (this._momentumStop) {
        this._momentumStop.done = n;
        return;
      }
      const { style: s } = i, o = this.options.horizontal ? "overflow-x" : "overflow-y", u = s.getPropertyValue(o), a = s.getPropertyPriority(o), d = () => this.options.horizontal ? i.clientHeight : i.clientWidth, m = d();
      if (s.setProperty(o, "hidden", "important"), d() !== m) {
        s.setProperty(o, u, a);
        return;
      }
      const f = {
        // False when the app replaced the hidden value: the fling may not
        // have stopped.
        restore: () => s.getPropertyValue(o) !== "hidden" || s.getPropertyPriority(o) !== "important" ? !1 : (s.setProperty(o, u, a), !0),
        done: n
      };
      this._momentumStop = f, l.requestAnimationFrame(
        () => l.requestAnimationFrame(() => {
          this._momentumStop === f && (this._momentumStop = null, f.restore() && f.done());
        })
      );
    }, this._isUnscrollable = () => {
      if (this._getLayoutTotalSize() + this.options.scrollMargin - this.getSize() > 0 || this._drawnListEnd !== Math.max(this._getLayoutTotalSize() - this._holdOffset, 0) + this.options.scrollMargin)
        return !1;
      const r = this._elementMaxScrollOffset();
      return r !== null && r <= 0.5;
    }, this._clampedBy = (n) => {
      const r = this._elementMaxScrollOffset();
      if (r === null) return null;
      const l = r + this._holdOffset;
      return n > l + 0.5 ? { target: n, maxAtWrite: l } : null;
    }, this.getVirtualDistanceFromEnd = (n = this._getLayoutTotalSize()) => Math.max(
      n + this.options.scrollMargin - this.getSize() - this.getScrollOffset(),
      0
    ), this.getDistanceFromEnd = () => Math.max(this.getMaxScrollOffset() - this.getScrollOffset(), 0), this.isAtEnd = (n = this.options.scrollEndThreshold) => this.getDistanceFromEnd() <= n, this.getOffsetForAlignment = (n, r, l = 0) => {
      if (!this.scrollElement) return 0;
      const i = this.getSize(), s = this.getScrollOffset();
      r === "auto" && (r = n >= s + i ? "end" : "start"), r === "center" ? n += (l - i) / 2 : r === "end" && (n -= i);
      const o = this.getMaxScrollOffset();
      return Math.max(Math.min(o, n), 0);
    }, this.getOffsetForIndex = (n, r = "auto") => this._getOffsetForIndex(n, r), this.scrollToOffset = (n, {
      align: r = "start",
      behavior: l = "auto",
      onSettled: i
    } = {}) => {
      this._startScroll(
        { index: null, align: r },
        this.getOffsetForAlignment(n, r),
        l,
        "absolute",
        i
      );
    }, this.scrollToIndex = (n, {
      align: r = "auto",
      behavior: l = "auto",
      onSettled: i
    } = {}) => {
      n = Math.max(0, Math.min(n, this.options.count - 1));
      const s = this.getOffsetForIndex(n, r);
      if (!s) {
        i && queueMicrotask(() => i(!1));
        return;
      }
      const [o] = s, u = r === "auto" ? this.getAutoEdge(n) : void 0;
      this._startScroll(
        { index: n, align: r, autoEdge: u },
        o,
        l,
        "absolute",
        i
      );
    }, this.scrollBy = (n, { behavior: r = "auto", onSettled: l } = {}) => {
      const i = this.getOffsetForAlignment(
        (this.getCommandWrittenOffset() ?? this.getScrollOffset()) + n,
        "start"
      );
      this._startScroll(
        { index: null, align: "start" },
        i,
        r,
        "relative",
        l
      );
    }, this.scrollToEnd = ({ behavior: n = "auto", onSettled: r } = {}) => {
      if (this.options.count > 0) {
        this._startScroll(
          { index: this.options.count - 1, align: "end", toEnd: !0 },
          Math.max(this.getMaxScrollOffset(), 0),
          n,
          "absolute",
          r
        );
        return;
      }
      this._startScroll(
        { index: null, align: "start", toEnd: !0 },
        this.getOffsetForAlignment(
          Math.max(this.getTotalSize() - this.getSize(), 0),
          "start"
        ),
        n,
        "absolute",
        r
      );
    }, this.cancelScroll = () => {
      this.rafId != null && this.targetWindow && (this.targetWindow.cancelAnimationFrame(this.rafId), this.rafId = null), this.scrollState = null;
    }, this.getTotalSize = () => {
      const n = Math.max(this._getLayoutTotalSize() - this._holdOffset, 0);
      return this._drawnListEnd = n + this.options.scrollMargin, n;
    }, this.pendingItemForOffset = (n) => {
      const { flat: r, items: l } = this._singleLaneMeasurements, i = (o) => {
        let u = r[o * 2];
        for (const a of this.pendingResizes)
          a.index < o && (u += a.delta);
        return u;
      };
      let s = es(
        0,
        this.options.count - 1,
        i,
        n
      );
      for (; s + 1 < this.options.count && i(s + 1) === i(s); )
        s++;
      return {
        key: Vt(l[s]),
        start: i(s),
        index: s
      };
    }, this.singleLaneTotalSize = (n) => {
      const r = this._singleLaneMeasurements.flat, l = this.options.count - 1;
      return Math.max(
        r[l * 2] + r[l * 2 + 1] + n - this.options.scrollMargin + this.options.paddingEnd,
        0
      );
    }, this._getLayoutTotalSize = () => {
      var n, r;
      const l = this.getMeasurements();
      let i;
      if (l.length === 0)
        i = this.options.scrollMargin + this.options.paddingStart;
      else if (this.options.lanes === 1) {
        const s = l.length - 1, o = (n = this._singleLaneMeasurements) == null ? void 0 : n.flat;
        o != null ? i = o[s * 2] + o[s * 2 + 1] : i = ((r = l[s]) == null ? void 0 : r.end) ?? 0;
      } else {
        i = -1 / 0;
        for (const s of this.laneLastIndex)
          s !== void 0 && (i = Math.max(i, l[s].end));
      }
      return Math.max(
        i - this.options.scrollMargin + this.options.paddingEnd,
        0
      );
    }, this.takeSnapshot = () => {
      var n;
      const r = [];
      if (this.itemSizeCache.size === 0) return r;
      const l = this.getMeasurements(), i = this.options.lanes === 1 ? (n = this._singleLaneMeasurements) == null ? void 0 : n.items : null;
      for (let s = 0; s < l.length; s++) {
        const o = i ? Vt(i[s]) : l[s].key;
        if (this.itemSizeCache.has(o)) {
          const u = l[s];
          r.push({
            index: u.index,
            key: u.key,
            start: u.start,
            size: u.size,
            end: u.end,
            lane: u.lane
          });
        }
      }
      return r;
    }, this._scrollToOffset = (n, {
      adjustments: r,
      behavior: l
    } = {}) => {
      const i = {
        target: n + (r ?? 0),
        smooth: l === "smooth"
      };
      this.pendingWrite = i, this.options.scrollToFn(
        n - this._holdOffset,
        { behavior: l, adjustments: r },
        this
      );
      const s = this._readElementOffset();
      return s !== null && (this._lastSeenOffset = s), i;
    }, this.getCommandWrittenOffset = () => this.scrollState !== null && this.pendingWrite !== null && !this.pendingWrite.smooth ? this.pendingWrite.target : null, this._awaitingCommandReadBack = () => {
      const n = this.getCommandWrittenOffset();
      return !(hl() && this._iosGesture.dragging()) && n !== null && !Ve(n, this.getScrollOffset());
    }, this._followOffsetTarget = (n) => {
      this.scrollState !== null && this.scrollState.index == null && (this.scrollState.lastTargetOffset += n);
    }, this._landedBeforeAnchor = (n, r) => n.phase !== "queued" && (n.stableFrames > 0 || Ve(this.getScrollOffset() - r, n.lastTargetOffset)), this._followAnchor = (n) => {
      this._followOffsetTarget(n);
      const r = this.scrollState;
      (r == null ? void 0 : r.index) != null && !r.toEnd && this._landedBeforeAnchor(r, n) && (r.reached = !0, this.scrollState = null);
    }, this.measure = ({ keepMeasured: n = !1 } = {}) => {
      this.pendingMin = null, n || (this.itemSizeCache.clear(), this.laneAssignments.clear()), this.itemSizeCacheVersion++, this.notify(!1);
    }, this.setOptions(t);
  }
  // The in-flight command. Assigning here is the one way a command ends,
  // whichever code path ends it, so its `onSettled` is called from the setter. A
  // microtask keeps it out of the operation that ended the command, which
  // may still be updating the position or about to notify.
  get scrollState() {
    return this._scrollState;
  }
  set scrollState(t) {
    const n = this._scrollState;
    if (this._scrollState = t, (n == null ? void 0 : n.phase) === "smooth" && (t == null ? void 0 : t.phase) !== "smooth" && this.remeasureMountedRows(), n !== null && n !== t && n.onSettled) {
      const { onSettled: r, reached: l = !1 } = n;
      queueMicrotask(() => r(l));
    }
  }
  /**
   * @deprecated Always 0: a scroll correction is folded into `scrollOffset`
   * at once, so there is never an outstanding adjustment to add to it. Read
   * `scrollOffset` alone.
   */
  get scrollAdjustments() {
    return 0;
  }
  // Returns `true` when it performed a synchronous `scrollTop` write this
  // tick, `false` when the delta was zero or the write was deferred (iOS).
  // `resizeItem` uses that to decide whether the follow-up `notify` must be
  // synchronous so the grown transforms commit in the same paint (#1227).
  applyScrollAdjustment(t, n) {
    if (t === 0) return !1;
    if (this._followOffsetTarget(t), this._canWriteScroll()) {
      const r = this.getScrollOffset();
      this._clampedAdjustment = this._clampedBy(r + t);
      const l = this._scrollToOffset(r, {
        adjustments: t,
        behavior: n
      });
      l.target < 0 && (l.target = 0);
      const i = this.scrollState;
      return i !== null && i.index == null && i.lastTargetOffset < 0 && (i.lastTargetOffset = 0), this.scrollOffset !== null && (this.pendingWrite === l && (this.scrollOffset += t), this.scrollOffset < 0 && (this.scrollOffset = 0)), !0;
    } else
      return this._holdOffset += t, this.scrollOffset !== null && (this.scrollOffset += t), !0;
  }
  scheduleScrollReconcile() {
    if (!this.targetWindow) {
      this.scrollState = null;
      return;
    }
    this.rafId == null && (this.rafId = this.targetWindow.requestAnimationFrame(() => {
      this.rafId = null, this.reconcileScroll();
    }));
  }
  getScrollStateTarget(t) {
    const n = t.index == null ? void 0 : t.toEnd ? [Math.max(this.getMaxScrollOffset(), 0)] : this._getOffsetForIndex(t.index, t.align, t.autoEdge);
    return n ? n[0] : t.lastTargetOffset;
  }
  reconcileScroll() {
    if (!this.scrollState || !this.scrollElement) return;
    if (this.options.count === 0 && this.scrollState.index != null && !this.scrollState.toEnd) {
      this.scrollState = null;
      return;
    }
    if (this.now() - this.scrollState.startedAt > 5e3) {
      this.scrollState = null;
      return;
    }
    if (this.scrollState.phase === "queued") {
      this.scheduleScrollReconcile();
      return;
    }
    this.scrollState.toEnd && this.scrollState.index == null && this.options.count > 0 && (this.scrollState.index = this.options.count - 1, this.scrollState.align = "end"), this.getMeasurements();
    const r = this.getScrollStateTarget(this.scrollState), l = this.scrollState.index == null ? 1 : this.options.useAnimationFrameWithResizeObserver ? 3 : 2, i = r !== this.scrollState.lastTargetOffset;
    if (!i && Ve(r, this.getScrollOffset())) {
      if (this.scrollState.phase === "smooth" ? (this.scrollState.phase = "smoothLanded", this.remeasureMountedRows()) : this.scrollState.phase === "smoothFinishing" && (this.scrollState.phase = "instant"), this.scrollState.stableFrames++, this.scrollState.stableFrames >= l) {
        const s = this.scrollState;
        s.reached = !0, this.getScrollOffset() !== r && this._scrollToOffset(r, { behavior: "auto" }), this.scrollState === s && (this.scrollState = null);
        return;
      }
    } else if (this.scrollState.stableFrames = 0, i) {
      const s = this.getSize() || 600, o = Math.abs(r - this.getScrollOffset()), u = Tn(this.scrollState) && o > s;
      this.scrollState.lastTargetOffset = r, u ? this.scrollState.phase = "smooth" : this.scrollState.phase === "smooth" ? (this.scrollState.phase = "smoothFinishing", this.remeasureMountedRows()) : this.scrollState.phase === "smoothLanded" && (this.scrollState.phase = "instant"), this._clampedAdjustment = null, this._scrollToOffset(r, {
        behavior: u ? "smooth" : "auto"
      });
    } else // A correction moved the element and not the target: a row in
    // another lane, or deltas that cancel out at the target. Nothing
    // else would bring the element back.
    this.scrollState.index != null && this.scrollState.phase === "instant" && this.pendingWrite === null && this._canWriteScroll() && (this._clampedAdjustment = null, this._scrollToOffset(r, { behavior: "auto" }));
    this.scheduleScrollReconcile();
  }
  // The edge of the viewport an item is past, which is the edge `auto`
  // brings it to. None for an item in view, or one that fills the viewport.
  getAutoEdge(t) {
    const n = this.getMeasurements()[Math.max(0, Math.min(t, this.options.count - 1))];
    if (!n) return;
    const r = this.getSize(), l = this.getScrollOffset(), i = l + this.options.scrollPaddingStart, s = l + r - this.options.scrollPaddingEnd;
    if (!(r > 0 && n.size > s - i && n.start <= i && n.end >= s)) {
      if (n.end >= s) return "end";
      if (n.start <= i) return "start";
    }
  }
  // `autoEdge`: the edge an in-flight `auto` command brings the item to (see
  // `ScrollState`), in place of the one the current position gives.
  _getOffsetForIndex(t, n, r = n === "auto" ? this.getAutoEdge(t) : void 0) {
    t = Math.max(0, Math.min(t, this.options.count - 1));
    const l = this.getSize(), i = this.getScrollOffset(), s = this.getMeasurements()[t];
    if (!s) return;
    if (n === "auto") {
      if (r === void 0) return [i, n];
      const u = l <= 0 || s.size <= l - this.options.scrollPaddingStart - this.options.scrollPaddingEnd;
      n = r === "end" && u ? "end" : "start";
    }
    if (n === "end" && t === this.options.count - 1) {
      const u = this.getMaxScrollOffset(), {
        lanes: a,
        paddingEnd: d,
        scrollMargin: m,
        scrollPaddingStart: f,
        scrollPaddingEnd: S
      } = this.options, v = s.end + S - l;
      let g = u - d + S;
      if (a > 1 && Math.min(g, u) + f > s.start) {
        const C = this._getLayoutTotalSize() + m - d;
        g = Math.max(g - (C - s.end), v);
      }
      return g = Math.min(g, u), g + f >= s.end && (g = v), [Math.max(Math.min(g, u), 0), n];
    }
    const o = n === "end" ? s.end + this.options.scrollPaddingEnd : s.start - this.options.scrollPaddingStart;
    return [
      this.getOffsetForAlignment(o, n, s.size),
      n
    ];
  }
  // Every scroll command starts here: it becomes the in-flight command,
  // writes its first target and leaves reconcile to retarget and retire it.
  //
  // Targets are layout offsets. A correction held for the wheel is written
  // before the command (below). One held for a touch or a bounce is not
  // dropped by a command: the write lands the element `_holdOffset` short
  // of the target, under the rows exposed shifted by the same amount, and
  // the flush moves both together once a write is possible. Unless the
  // target is less than the hold (below).
  //
  // An index or end target that is already at its offset starts a smooth
  // scroll as landed; an offset target never does, so its first scroll
  // event is read as the user's (see the scroll handler in `_willUpdate`).
  _startScroll(t, n, r, l, i) {
    this._wheelTimer !== null && this.targetWindow && (this.targetWindow.clearTimeout(this._wheelTimer), this._wheelTimer = null, this.scrollState = null, this._flushHoldIfReady(!0)), this.pendingScrollAnchor = null, this._clampedAdjustment = null;
    const s = this._iosGesture.tail();
    if (l === "absolute" && s !== null) {
      if (s === "fling" && lh()) {
        this._stopMomentum(() => {
          const o = this.scrollState;
          (o == null ? void 0 : o.phase) !== "queued" || // A finger came down: it owns the scroll until it lifts.
          this._iosGesture.tail() !== "fling" || // In a bounce WebKit can drop the write (#1287): the tail
          // decides, as without the stop. (Not `flingCaught`: our stop
          // also ends the fling at speed, so a slow frame would read as
          // a catch and the tail would drop the command.)
          this._reportedOverscroll || (this._iosGesture.end(), this._flushHoldIfReady(!0), this._writeAwaitingCommand());
        }), this.scrollState = {
          ...t,
          startedAt: this.now(),
          lastTargetOffset: n,
          stableFrames: 0,
          phase: "queued",
          behavior: r,
          samples: [],
          onSettled: i
        }, this.scheduleScrollReconcile();
        return;
      }
      this._iosGesture.end();
    }
    n < this._holdOffset && this._canWriteScroll() && (this.scrollState = null, this._flushHoldIfReady(!0), this._clampedAdjustment = null, n = Math.min(n, Math.max(this.getMaxScrollOffset(), 0))), this.scrollState = {
      ...t,
      startedAt: this.now(),
      lastTargetOffset: n,
      stableFrames: 0,
      behavior: r,
      phase: uu(
        r,
        t.index != null && Ve(n, this.getScrollOffset())
      ),
      onSettled: i
    }, this._scrollToOffset(n, { behavior: r }), this.scheduleScrollReconcile();
  }
}
const es = (e, t, n, r) => {
  for (; e <= t; ) {
    const l = (e + t) / 2 | 0, i = n(l);
    if (i < r)
      e = l + 1;
    else if (i > r)
      t = l - 1;
    else
      return l;
  }
  return e > 0 ? e - 1 : 0;
};
function yh(e, t, n) {
  let r = 0;
  for (; r <= t; ) {
    const l = (r + t) / 2 | 0, i = e[l * 2];
    if (i < n)
      r = l + 1;
    else if (i > n)
      t = l - 1;
    else
      return l;
  }
  return r > 0 ? r - 1 : 0;
}
function Sh(e, t, n, r, l, i) {
  const s = e.length - 1;
  if (e.length <= r)
    return { startIndex: 0, endIndex: s };
  if (r === 1 && l !== null) {
    const d = yh(
      l,
      s,
      n
    );
    let m = d;
    const f = n + t;
    for (; m < s && l[m * 2] + l[m * 2 + 1] < f; )
      m++;
    return { startIndex: d, endIndex: m };
  }
  let u = es(0, s, (d) => e[d].start, n), a = u;
  if (r === 1)
    for (; a < s && e[a].end < n + t; )
      a++;
  else if (r > 1) {
    const d = Array(r).fill(0);
    for (; a < s && d.some(
      (f, S) => f < n + t && (i[S] ?? -1) >= a
    ); ) {
      const f = e[a];
      d[f.lane] = f.end, a++;
    }
    const m = Array(r).fill(n + t);
    for (; u >= 0 && m.some((f) => f >= n); ) {
      const f = e[u];
      m[f.lane] = f.start, u--;
    }
    u = Math.max(0, u - u % r), a = Math.min(s, a + (r - 1 - a % r));
  }
  return { startIndex: u, endIndex: a };
}
const li = typeof document < "u" ? ne.useLayoutEffect : ne.useEffect;
function wh({
  useFlushSync: e = !0,
  directDomUpdates: t = !1,
  directDomUpdatesMode: n = "transform",
  ...r
}) {
  const [, l] = ne.useReducer((S) => S + 1, 0), i = ne.useRef(l).current, s = ne.useRef({
    enabled: t,
    mode: n,
    container: null,
    lastSize: null,
    // Keyed by the element itself so a remounted node (same key, new DOM
    // node — e.g. when `enabled` is toggled off then on) is treated as fresh
    // and gets its style written.
    lastPositions: /* @__PURE__ */ new WeakMap(),
    // The range and `isScrolling` of the last render.
    renderedRange: null
  });
  s.current.enabled = t, s.current.mode = n;
  const o = ne.useRef(!1), u = (S) => {
    const v = s.current;
    if (!v.enabled || !v.container) return;
    const g = S.getTotalSize();
    if (g !== v.lastSize) {
      v.lastSize = g;
      const C = S.options.horizontal ? "width" : "height";
      v.container.style[C] = `${g}px`;
    }
  }, a = (S, v, g) => {
    const C = s.current, h = !!S.options.horizontal, c = v.start - S.options.scrollMargin;
    C.lastPositions.get(g) !== c && (C.lastPositions.set(g, c), C.mode === "transform" ? g.style.transform = h ? `translate3d(${c}px, 0, 0)` : `translate3d(0, ${c}px, 0)` : g.style[h ? "left" : "top"] = `${c}px`);
  }, d = (S) => {
    const v = s.current;
    if (!(!v.enabled || !v.container)) {
      u(S);
      for (const g of S.getVirtualItems()) {
        const C = S.elementsCache.get(g.key);
        C && a(S, g, C);
      }
    }
  }, m = {
    ...r,
    onChange: (S, v) => {
      var g;
      const C = s.current;
      let h = !0;
      if (C.enabled) {
        d(S);
        const c = S.range, p = C.renderedRange;
        h = !p || p.isScrolling !== S.isScrolling || p.startIndex !== (c == null ? void 0 : c.startIndex) || p.endIndex !== (c == null ? void 0 : c.endIndex);
      }
      h && (e && v && !o.current ? _c.flushSync(i) : i()), (g = r.onChange) == null || g.call(r, S, v);
    }
  }, [f] = ne.useState(() => {
    const S = new vh(
      m
    ), v = S.measureElement;
    return S.measureElement = (g) => {
      o.current = !0;
      try {
        v(g);
      } finally {
        o.current = !1;
      }
      const C = s.current;
      if (g !== null && C.enabled && C.container) {
        const h = S.measurementsCache[S.indexFromElement(g)];
        h && a(S, h, g);
      }
    }, Object.assign(S, {
      containerRef: (g) => {
        const C = s.current;
        C.container = g, C.lastSize = null, g !== null && d(S);
      }
    });
  });
  if (f.setOptions(m), t) {
    const S = f.calculateRange();
    s.current.renderedRange = S && {
      startIndex: S.startIndex,
      endIndex: S.endIndex,
      isScrolling: f.isScrolling
    };
  }
  return li(() => f._didMount(), []), li(() => (u(f), f._willUpdate())), li(() => {
    d(f);
  }), f;
}
function _h(e) {
  return wh({
    observeElementRect: ah,
    observeElementOffset: dh,
    scrollToFn: mh,
    ...e
  });
}
const rt = [
  [
    { color: "0, 0, 0", class: "ansi-black" },
    { color: "187, 0, 0", class: "ansi-red" },
    { color: "0, 187, 0", class: "ansi-green" },
    { color: "187, 187, 0", class: "ansi-yellow" },
    { color: "0, 0, 187", class: "ansi-blue" },
    { color: "187, 0, 187", class: "ansi-magenta" },
    { color: "0, 187, 187", class: "ansi-cyan" },
    { color: "255,255,255", class: "ansi-white" }
  ],
  [
    { color: "85, 85, 85", class: "ansi-bright-black" },
    { color: "255, 85, 85", class: "ansi-bright-red" },
    { color: "0, 255, 0", class: "ansi-bright-green" },
    { color: "255, 255, 85", class: "ansi-bright-yellow" },
    { color: "85, 85, 255", class: "ansi-bright-blue" },
    { color: "255, 85, 255", class: "ansi-bright-magenta" },
    { color: "85, 255, 255", class: "ansi-bright-cyan" },
    { color: "255, 255, 255", class: "ansi-bright-white" }
  ]
], kh = /(https?:\/\/(?:[A-Za-z0-9#;/?:@=+$',_.!~*()[\]-]|&amp;|%[A-Fa-f0-9]{2})+)/gm;
class zt {
  /**
   * Anser.escapeForHtml
   * Escape the input HTML.
   *
   * This does the minimum escaping of text to make it compliant with HTML.
   * In particular, the '&','<', and '>' characters are escaped. This should
   * be run prior to `ansiToHtml`.
   *
   * @name Anser.escapeForHtml
   * @function
   * @param {String} txt The input text (containing the ANSI snippets).
   * @returns {String} The escaped html.
   */
  static escapeForHtml(t) {
    return new zt().escapeForHtml(t);
  }
  /**
   * Anser.linkify
   * Adds the links in the HTML.
   *
   * This replaces any links in the text with anchor tags that display the
   * link. You should apply this after you have run `ansiToHtml` on the text.
   *
   * @name Anser.linkify
   * @function
   * @param {String} txt The input text.
   * @returns {String} The HTML containing the <a> tags (unescaped).
   */
  static linkify(t) {
    return new zt().linkify(t);
  }
  /**
   * Anser.ansiToHtml
   * This replaces ANSI terminal escape codes with SPAN tags that wrap the
   * content.
   *
   * This function only interprets ANSI SGR (Select Graphic Rendition) codes
   * that can be represented in HTML.
   * For example, cursor movement codes are ignored and hidden from output.
   * The default style uses colors that are very close to the prescribed
   * standard. The standard assumes that the text will have a black
   * background. These colors are set as inline styles on the SPAN tags.
   *
   * Another option is to set `use_classes: true` in the options argument.
   * This will instead set classes on the spans so the colors can be set via
   * CSS. The class names used are of the format `ansi-*-fg/bg` and
   * `ansi-bright-*-fg/bg` where `*` is the color name,
   * i.e black/red/green/yellow/blue/magenta/cyan/white.
   *
   * @name Anser.ansiToHtml
   * @function
   * @param {String} txt The input text.
   * @param {Object} options The options passed to the ansiToHTML method.
   * @returns {String} The HTML output.
   */
  static ansiToHtml(t, n) {
    return new zt().ansiToHtml(t, n);
  }
  /**
   * Anser.ansiToJson
   * Converts ANSI input into JSON output.
   *
   * @name Anser.ansiToJson
   * @function
   * @param {String} txt The input text.
   * @param {Object} options The options passed to the ansiToHTML method.
   * @returns {String} The HTML output.
   */
  static ansiToJson(t, n) {
    return new zt().ansiToJson(t, n);
  }
  /**
   * Anser.ansiToText
   * Converts ANSI input into text output.
   *
   * @name Anser.ansiToText
   * @function
   * @param {String} txt The input text.
   * @param {Object} options The options passed to the ansiToText method.
   * @returns {String} The text output.
   */
  static ansiToText(t, n) {
    return new zt().ansiToText(t, n);
  }
  /**
   * Anser
   * The `Anser` class.
   *
   * @name Anser
   * @function
   * @returns {Anser}
   */
  constructor() {
    this.fg = this.bg = this.fg_truecolor = this.bg_truecolor = this.link = null, this.bright = 0, this.decorations = [];
  }
  /**
   * setupPalette
   * Sets up the palette.
   *
   * @name setupPalette
   * @function
   */
  setupPalette() {
    this.PALETTE_COLORS = [];
    for (let l = 0; l < 2; ++l)
      for (let i = 0; i < 8; ++i)
        this.PALETTE_COLORS.push(rt[l][i].color);
    let t = [0, 95, 135, 175, 215, 255], n = (l, i, s) => t[l] + ", " + t[i] + ", " + t[s];
    for (let l = 0; l < 6; ++l)
      for (let i = 0; i < 6; ++i)
        for (let s = 0; s < 6; ++s)
          this.PALETTE_COLORS.push(n(l, i, s));
    let r = 8;
    for (let l = 0; l < 24; ++l, r += 10)
      this.PALETTE_COLORS.push(r + ", " + r + ", " + r);
  }
  /**
   * escapeForHtml
   * Escapes the input text.
   *
   * @name escapeForHtml
   * @function
   * @param {String} txt The input text.
   * @returns {String} The escpaed HTML output.
   */
  escapeForHtml(t) {
    return t.replace(
      /[&<>\"]/gm,
      (n) => n == "&" ? "&amp;" : n == '"' ? "&quot;" : n == "<" ? "&lt;" : n == ">" ? "&gt;" : ""
    );
  }
  /**
   * linkify
   * Adds HTML link elements.
   *
   * @name linkify
   * @function
   * @param {String} txt The input text.
   * @returns {String} The HTML output containing link elements.
   */
  linkify(t) {
    return t.replace(kh, (n) => `<a href="${n}">${n}</a>`);
  }
  /**
   * ansiToHtml
   * Converts ANSI input into HTML output.
   *
   * @name ansiToHtml
   * @function
   * @param {String} txt The input text.
   * @param {Object} options The options passed ot the `process` method.
   * @returns {String} The HTML output.
   */
  ansiToHtml(t, n) {
    return this.process(t, n, !0);
  }
  /**
   * ansiToJson
   * Converts ANSI input into HTML output.
   *
   * @name ansiToJson
   * @function
   * @param {String} txt The input text.
   * @param {Object} options The options passed ot the `process` method.
   * @returns {String} The JSON output.
   */
  ansiToJson(t, n) {
    return n = n || {}, n.json = !0, n.clearLine = !1, this.process(t, n, !0);
  }
  /**
   * ansiToText
   * Converts ANSI input into HTML output.
   *
   * @name ansiToText
   * @function
   * @param {String} txt The input text.
   * @param {Object} options An object containing the following fields:
   *
   *  - `hyperlinks` (Boolean): If `true`, OSC 8 hyperlinks are removed from the output (their text is kept).
   *
   * @returns {String} The text output.
   */
  ansiToText(t, n) {
    return this.process(t, { hyperlinks: !!(n && n.hyperlinks) }, !1);
  }
  /**
   * process
   * Processes the input.
   *
   * @name process
   * @function
   * @param {String} txt The input text.
   * @param {Object} options An object passed to `processChunk` method, extended with:
   *
   *  - `json` (Boolean): If `true`, the result will be an object.
   *  - `use_classes` (Boolean): If `true`, HTML classes will be appended to the HTML output.
   *  - `hyperlinks` (Boolean): If `true`, OSC 8 hyperlinks are parsed (HTML `<a>` elements, `link` field in JSON).
   *
   * @param {Boolean} markup
   */
  process(t, n, r) {
    let l = this;
    n == null && (n = {});
    let i = t.split(n.hyperlinks ? /\033\[|(?=\033\]8;)/ : /\033\[/), s = i.shift();
    n.hyperlinks && /^\033\]8;/.test(s) && (i.unshift(s), s = ""), n.clearLine = /\r/.test(t);
    let o = i.map((u) => this.processChunk(u, n, r));
    if (n && n.json) {
      let u = l.processChunkJson("", n);
      return u.content = s, u.clearLine = n.clearLine, o.unshift(u), n.remove_empty && (o = o.filter((a) => !a.isEmpty())), o;
    } else
      o.unshift(s);
    return o.join("");
  }
  /**
   * processChunkJson
   * Processes the current chunk into json output.
   *
   * @name processChunkJson
   * @function
   * @param {String} text The input text.
   * @param {Object} options An object containing the following fields:
   *
   *  - `json` (Boolean): If `true`, the result will be an object.
   *  - `use_classes` (Boolean): If `true`, HTML classes will be appended to the HTML output.
   *
   * @param {Boolean} markup If false, the colors will not be parsed.
   * @return {Object} The result object:
   *
   *  - `content` (String): The text.
   *  - `fg` (String|null): The foreground color.
   *  - `bg` (String|null): The background color.
   *  - `fg_truecolor` (String|null): The foreground true color (if 16m color is enabled).
   *  - `bg_truecolor` (String|null): The background true color (if 16m color is enabled).
   *  - `clearLine` (Boolean): `true` if a carriageReturn \r was fount at end of line.
   *  - `was_processed` (Bolean): `true` if the colors were processed, `false` otherwise.
   *  - `isEmpty` (Function): A function returning `true` if the content is empty, or `false` otherwise.
   *
   */
  processChunkJson(t, n, r) {
    n = typeof n > "u" ? {} : n;
    let l = n.use_classes = typeof n.use_classes < "u" && n.use_classes, i = n.key = l ? "class" : "color", s = {
      content: t,
      fg: null,
      bg: null,
      fg_truecolor: null,
      bg_truecolor: null,
      isInverted: !1,
      clearLine: n.clearLine,
      decoration: null,
      decorations: [],
      was_processed: !1,
      isEmpty: () => !s.content
    };
    n.hyperlinks && (s.link = null);
    let o = t.match(/^([!\x3c-\x3f]*)([\d;]*)([\x20-\x2c]*[\x40-\x7e])([\s\S]*)/m), u = n.hyperlinks && t.match(/^\x1B\]8;[^;\x07\x1B]*;([^\x07\x1B]*)(?:\x07|\x1B\\)([\s\S]*)/);
    if (u && (o = [t, "", "", "m", u[2]]), !o) return s;
    s.content = o[4];
    let a = u ? [] : o[2].split(";");
    if (o[1] !== "" || o[3] !== "m" || !r)
      return s;
    let d = this;
    for (u && (d.link = u[1] || null); a.length > 0; ) {
      let m = a.shift(), f = parseInt(m);
      if (isNaN(f) || f === 0)
        d.fg = d.bg = null, d.decorations = [];
      else if (f === 1)
        d.addDecoration("bold");
      else if (f === 2)
        d.addDecoration("dim");
      else if (f === 3)
        d.addDecoration("italic");
      else if (f === 4)
        d.addDecoration("underline");
      else if (f === 5)
        d.addDecoration("blink");
      else if (f === 7)
        d.addDecoration("reverse");
      else if (f === 8)
        d.addDecoration("hidden");
      else if (f === 9)
        d.addDecoration("strikethrough");
      else if (f === 21)
        d.removeDecoration("bold");
      else if (f === 22)
        d.removeDecoration("bold"), d.removeDecoration("dim");
      else if (f === 23)
        d.removeDecoration("italic");
      else if (f === 24)
        d.removeDecoration("underline");
      else if (f === 25)
        d.removeDecoration("blink");
      else if (f === 27)
        d.removeDecoration("reverse");
      else if (f === 28)
        d.removeDecoration("hidden");
      else if (f === 29)
        d.removeDecoration("strikethrough");
      else if (f === 39)
        d.fg = null;
      else if (f === 49)
        d.bg = null;
      else if (f >= 30 && f < 38)
        d.fg = rt[0][f % 10][i];
      else if (f >= 90 && f < 98)
        d.fg = rt[1][f % 10][i];
      else if (f >= 40 && f < 48)
        d.bg = rt[0][f % 10][i];
      else if (f >= 100 && f < 108)
        d.bg = rt[1][f % 10][i];
      else if (f === 38 || f === 48) {
        let S = f === 38;
        if (a.length >= 1) {
          let v = a.shift();
          if (v === "5" && a.length >= 1) {
            let g = parseInt(a.shift());
            if (g >= 0 && g <= 255)
              if (!l)
                this.PALETTE_COLORS || d.setupPalette(), S ? d.fg = this.PALETTE_COLORS[g] : d.bg = this.PALETTE_COLORS[g];
              else {
                let C = g >= 16 ? "ansi-palette-" + g : rt[g > 7 ? 1 : 0][g % 8].class;
                S ? d.fg = C : d.bg = C;
              }
          } else if (v === "2" && a.length >= 3) {
            let g = parseInt(a.shift()), C = parseInt(a.shift()), h = parseInt(a.shift());
            if (g >= 0 && g <= 255 && C >= 0 && C <= 255 && h >= 0 && h <= 255) {
              let c = g + ", " + C + ", " + h;
              l ? S ? (d.fg = "ansi-truecolor", d.fg_truecolor = c) : (d.bg = "ansi-truecolor", d.bg_truecolor = c) : S ? d.fg = c : d.bg = c;
            }
          }
        }
      }
    }
    return d.fg !== "ansi-truecolor" && (d.fg_truecolor = null), d.bg !== "ansi-truecolor" && (d.bg_truecolor = null), d.fg === null && d.bg === null && d.decorations.length === 0 && d.link === null || (s.fg = d.fg, s.bg = d.bg, s.fg_truecolor = d.fg_truecolor, s.bg_truecolor = d.bg_truecolor, s.decorations = d.decorations, s.decoration = d.decorations.slice(-1).pop() || null, n.hyperlinks && (s.link = d.link), s.was_processed = !0), s;
  }
  /**
   * processChunk
   * Processes the current chunk of text.
   *
   * @name processChunk
   * @function
   * @param {String} text The input text.
   * @param {Object} options An object containing the following fields:
   *
   *  - `json` (Boolean): If `true`, the result will be an object.
   *  - `use_classes` (Boolean): If `true`, HTML classes will be appended to the HTML output.
   *
   * @param {Boolean} markup If false, the colors will not be parsed.
   * @return {Object|String} The result (object if `json` is wanted back or string otherwise).
   */
  processChunk(t, n, r) {
    n = n || {};
    let l = this.processChunkJson(t, n, r), i = n.use_classes;
    if (l.decorations = l.decorations.filter((f) => {
      if (f === "reverse") {
        l.fg || (l.fg = rt[0][7][i ? "class" : "color"]), l.bg || (l.bg = rt[0][0][i ? "class" : "color"]);
        let S = l.fg;
        l.fg = l.bg, l.bg = S;
        let v = l.fg_truecolor;
        return l.fg_truecolor = l.bg_truecolor, l.bg_truecolor = v, l.isInverted = !0, !1;
      }
      return !0;
    }), n.json)
      return l;
    if (l.isEmpty())
      return "";
    if (!l.was_processed)
      return l.content;
    let s = [], o = [], u = [], a = {}, d = (f) => {
      let S = [], v;
      for (v in f)
        f.hasOwnProperty(v) && S.push("data-" + v + '="' + this.escapeForHtml(f[v]) + '"');
      return S.length > 0 ? " " + S.join(" ") : "";
    };
    l.isInverted && (a["ansi-is-inverted"] = "true"), l.fg && (i ? (s.push(l.fg + "-fg"), l.fg_truecolor !== null && (a["ansi-truecolor-fg"] = l.fg_truecolor, l.fg_truecolor = null)) : s.push("color:rgb(" + l.fg + ")")), l.bg && (i ? (s.push(l.bg + "-bg"), l.bg_truecolor !== null && (a["ansi-truecolor-bg"] = l.bg_truecolor, l.bg_truecolor = null)) : s.push("background-color:rgb(" + l.bg + ")")), l.decorations.forEach((f) => {
      if (i) {
        o.push("ansi-" + f);
        return;
      }
      f === "bold" ? o.push("font-weight:bold") : f === "dim" ? o.push("opacity:0.5") : f === "italic" ? o.push("font-style:italic") : f === "hidden" ? o.push("visibility:hidden") : f === "strikethrough" ? u.push("line-through") : u.push(f);
    }), u.length && o.push("text-decoration:" + u.join(" "));
    let m = l.content;
    return (!l.link || s.length || o.length || Object.keys(a).length) && (i ? m = '<span class="' + s.concat(o).join(" ") + '"' + d(a) + ">" + m + "</span>" : m = '<span style="' + s.concat(o).join(";") + '"' + d(a) + ">" + m + "</span>"), l.link && /^(https?|ftp|mailto|file):/i.test(l.link) && (m = '<a href="' + l.link.replace(/"/g, "&quot;") + '">' + m + "</a>"), m;
  }
  addDecoration(t) {
    this.decorations.indexOf(t) < 0 && this.decorations.push(t);
  }
  removeDecoration(t) {
    let n = this.decorations.indexOf(t);
    for (; n >= 0; )
      this.decorations.splice(n, 1), n = this.decorations.indexOf(t);
  }
}
var Eh = zt;
const xh = /* @__PURE__ */ xc(Eh), Ch = {
  // 审计日志空态（log-viewer 已迁；settings 同句待其所有者迁入）
  auditLogEmpty: "连接后端并产生记录后，审计日志会按行显示在这里。"
}, ii = 22;
function Oh(e) {
  const t = {}, n = e.fg_truecolor || e.fg, r = e.bg_truecolor || e.bg;
  n && (t.color = "rgb(" + n + ")"), r && (t.backgroundColor = "rgb(" + r + ")");
  for (const l of e.decorations || [])
    l === "bold" ? t.fontWeight = 700 : l === "dim" ? t.opacity = 0.62 : l === "italic" ? t.fontStyle = "italic" : l === "underline" ? t.textDecoration = "underline" : l === "strikethrough" ? t.textDecoration = "line-through" : l === "hidden" && (t.visibility = "hidden");
  return t;
}
function zh({ ansi: e }) {
  const t = ne.useMemo(
    () => xh.ansiToJson(e, { json: !0, remove_empty: !0 }),
    [e]
  );
  return /* @__PURE__ */ ee.jsx(ee.Fragment, { children: t.map((n, r) => /* @__PURE__ */ ee.jsx("span", { style: Oh(n), children: n.content }, r)) });
}
function Mh({ lines: e, emptyText: t, height: n }) {
  const [r, l] = ne.useState(""), [i, s] = ne.useState(""), [o, u] = ne.useState(!1), a = ne.useRef(null), d = ne.useMemo(() => {
    const v = [];
    for (const g of e) g.level && !v.includes(g.level) && v.push(g.level);
    return v;
  }, [e]), m = ne.useMemo(() => {
    const v = r.trim().toLowerCase();
    return e.filter((g) => (!i || g.level === i) && (!v || g.plain.toLowerCase().includes(v)));
  }, [e, r, i]), f = _h({
    count: m.length,
    getScrollElement: () => a.current,
    estimateSize: () => ii,
    overscan: 12
  });
  ne.useEffect(() => {
    o && m.length && f.scrollToIndex(m.length - 1, { align: "end" });
  }, [o, m.length, f]);
  const S = (v, g) => /* @__PURE__ */ ee.jsx(
    "button",
    {
      type: "button",
      className: "set-btn",
      "aria-pressed": i === v,
      style: i === v ? {
        borderColor: "var(--amber)",
        color: "var(--amber)",
        fontWeight: 700
      } : void 0,
      onClick: () => s(v),
      children: g
    },
    v || "all"
  );
  return /* @__PURE__ */ ee.jsxs("div", { "data-log-viewer": "", children: [
    /* @__PURE__ */ ee.jsxs("div", { style: {
      display: "flex",
      flexWrap: "wrap",
      gap: 6,
      alignItems: "center",
      margin: "6px 0"
    }, children: [
      /* @__PURE__ */ ee.jsx(
        "input",
        {
          className: "set-sel",
          type: "search",
          value: r,
          "aria-label": "搜索日志",
          placeholder: "搜索日志…",
          style: { flex: "1 1 160px", minWidth: 120 },
          onChange: (v) => l(v.target.value)
        }
      ),
      d.length > 1 && S("", "全部"),
      d.length > 1 && d.map((v) => S(v, v)),
      /* @__PURE__ */ ee.jsx(
        "button",
        {
          type: "button",
          className: "set-btn",
          "aria-pressed": o,
          style: o ? {
            borderColor: "var(--amber)",
            color: "var(--amber)",
            fontWeight: 700
          } : void 0,
          onClick: () => u(!o),
          children: "跟随尾部"
        }
      ),
      /* @__PURE__ */ ee.jsxs("span", { className: "bc-note", style: { margin: 0 }, children: [
        "显示 ",
        m.length,
        " / 共 ",
        e.length,
        " 条"
      ] })
    ] }),
    m.length ? /* @__PURE__ */ ee.jsx(
      "div",
      {
        ref: a,
        role: "log",
        "aria-label": "日志列表",
        style: {
          height: n || 320,
          overflow: "auto",
          border: "1px solid var(--line)",
          borderRadius: "var(--rd-12)",
          background: "#101418",
          color: "#d6deeb",
          fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
          fontSize: 12.5,
          lineHeight: ii + "px"
        },
        children: /* @__PURE__ */ ee.jsx("div", { style: {
          height: f.getTotalSize(),
          position: "relative",
          minWidth: "max-content"
        }, children: f.getVirtualItems().map((v) => /* @__PURE__ */ ee.jsx(
          "div",
          {
            style: {
              position: "absolute",
              top: 0,
              left: 0,
              transform: "translateY(" + v.start + "px)",
              height: ii,
              padding: "0 10px",
              whiteSpace: "pre"
            },
            children: /* @__PURE__ */ ee.jsx(zh, { ansi: m[v.index].ansi })
          },
          v.key
        )) })
      }
    ) : /* @__PURE__ */ ee.jsxs("div", { className: "jc-log-empty", "data-jc-state": "empty", children: [
      /* @__PURE__ */ ee.jsx("b", { children: e.length ? "没有匹配的审计日志" : "暂无审计日志" }),
      /* @__PURE__ */ ee.jsx("p", { children: e.length ? "换个关键词或分类看看。" : t || Ch.auditLogEmpty })
    ] })
  ] });
}
function Th(e, t, n = {}) {
  const r = kc(e);
  return r.render(/* @__PURE__ */ ee.jsx(Mh, { ...t })), () => r.unmount();
}
export {
  Mh as LogViewer,
  Th as mount
};
