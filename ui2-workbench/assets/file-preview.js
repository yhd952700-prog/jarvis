var VI = Object.defineProperty;
var M_ = (i) => {
  throw TypeError(i);
};
var WI = (i, t, e) => t in i ? VI(i, t, { enumerable: !0, configurable: !0, writable: !0, value: e }) : i[t] = e;
var D = (i, t, e) => WI(i, typeof t != "symbol" ? t + "" : t, e), uA = (i, t, e) => t.has(i) || M_("Cannot " + e);
var o = (i, t, e) => (uA(i, t, "read from private field"), e ? e.call(i) : t.get(i)), m = (i, t, e) => t.has(i) ? M_("Cannot add the same private member more than once") : t instanceof WeakSet ? t.add(i) : t.set(i, e), p = (i, t, e, n) => (uA(i, t, "write to private field"), n ? n.call(i, e) : t.set(i, e), e), y = (i, t, e) => (uA(i, t, "access private method"), e);
var Nt = (i, t, e, n) => ({
  set _(r) {
    p(i, t, r, e);
  },
  get _() {
    return o(i, t, n);
  }
});
var GI = typeof globalThis < "u" ? globalThis : typeof window < "u" ? window : typeof global < "u" ? global : typeof self < "u" ? self : {};
function XI(i) {
  return i && i.__esModule && Object.prototype.hasOwnProperty.call(i, "default") ? i.default : i;
}
var MC = { exports: {} }, Ow = {}, IC = { exports: {} }, Ct = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ey = Symbol.for("react.element"), YI = Symbol.for("react.portal"), KI = Symbol.for("react.fragment"), qI = Symbol.for("react.strict_mode"), QI = Symbol.for("react.profiler"), ZI = Symbol.for("react.provider"), JI = Symbol.for("react.context"), tD = Symbol.for("react.forward_ref"), eD = Symbol.for("react.suspense"), nD = Symbol.for("react.memo"), iD = Symbol.for("react.lazy"), I_ = Symbol.iterator;
function rD(i) {
  return i === null || typeof i != "object" ? null : (i = I_ && i[I_] || i["@@iterator"], typeof i == "function" ? i : null);
}
var DC = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, OC = Object.assign, RC = {};
function Rf(i, t, e) {
  this.props = i, this.context = t, this.refs = RC, this.updater = e || DC;
}
Rf.prototype.isReactComponent = {};
Rf.prototype.setState = function(i, t) {
  if (typeof i != "object" && typeof i != "function" && i != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, i, t, "setState");
};
Rf.prototype.forceUpdate = function(i) {
  this.updater.enqueueForceUpdate(this, i, "forceUpdate");
};
function LC() {
}
LC.prototype = Rf.prototype;
function dE(i, t, e) {
  this.props = i, this.context = t, this.refs = RC, this.updater = e || DC;
}
var fE = dE.prototype = new LC();
fE.constructor = dE;
OC(fE, Rf.prototype);
fE.isPureReactComponent = !0;
var D_ = Array.isArray, FC = Object.prototype.hasOwnProperty, pE = { current: null }, NC = { key: !0, ref: !0, __self: !0, __source: !0 };
function BC(i, t, e) {
  var n, r = {}, s = null, a = null;
  if (t != null) for (n in t.ref !== void 0 && (a = t.ref), t.key !== void 0 && (s = "" + t.key), t) FC.call(t, n) && !NC.hasOwnProperty(n) && (r[n] = t[n]);
  var l = arguments.length - 2;
  if (l === 1) r.children = e;
  else if (1 < l) {
    for (var c = Array(l), u = 0; u < l; u++) c[u] = arguments[u + 2];
    r.children = c;
  }
  if (i && i.defaultProps) for (n in l = i.defaultProps, l) r[n] === void 0 && (r[n] = l[n]);
  return { $$typeof: Ey, type: i, key: s, ref: a, props: r, _owner: pE.current };
}
function sD(i, t) {
  return { $$typeof: Ey, type: i.type, key: t, ref: i.ref, props: i.props, _owner: i._owner };
}
function gE(i) {
  return typeof i == "object" && i !== null && i.$$typeof === Ey;
}
function oD(i) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + i.replace(/[=:]/g, function(e) {
    return t[e];
  });
}
var O_ = /\/+/g;
function hA(i, t) {
  return typeof i == "object" && i !== null && i.key != null ? oD("" + i.key) : t.toString(36);
}
function sv(i, t, e, n, r) {
  var s = typeof i;
  (s === "undefined" || s === "boolean") && (i = null);
  var a = !1;
  if (i === null) a = !0;
  else switch (s) {
    case "string":
    case "number":
      a = !0;
      break;
    case "object":
      switch (i.$$typeof) {
        case Ey:
        case YI:
          a = !0;
      }
  }
  if (a) return a = i, r = r(a), i = n === "" ? "." + hA(a, 0) : n, D_(r) ? (e = "", i != null && (e = i.replace(O_, "$&/") + "/"), sv(r, t, e, "", function(u) {
    return u;
  })) : r != null && (gE(r) && (r = sD(r, e + (!r.key || a && a.key === r.key ? "" : ("" + r.key).replace(O_, "$&/") + "/") + i)), t.push(r)), 1;
  if (a = 0, n = n === "" ? "." : n + ":", D_(i)) for (var l = 0; l < i.length; l++) {
    s = i[l];
    var c = n + hA(s, l);
    a += sv(s, t, e, c, r);
  }
  else if (c = rD(i), typeof c == "function") for (i = c.call(i), l = 0; !(s = i.next()).done; ) s = s.value, c = n + hA(s, l++), a += sv(s, t, e, c, r);
  else if (s === "object") throw t = String(i), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(i).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return a;
}
function Dy(i, t, e) {
  if (i == null) return i;
  var n = [], r = 0;
  return sv(i, n, "", "", function(s) {
    return t.call(e, s, r++);
  }), n;
}
function aD(i) {
  if (i._status === -1) {
    var t = i._result;
    t = t(), t.then(function(e) {
      (i._status === 0 || i._status === -1) && (i._status = 1, i._result = e);
    }, function(e) {
      (i._status === 0 || i._status === -1) && (i._status = 2, i._result = e);
    }), i._status === -1 && (i._status = 0, i._result = t);
  }
  if (i._status === 1) return i._result.default;
  throw i._result;
}
var Yn = { current: null }, ov = { transition: null }, lD = { ReactCurrentDispatcher: Yn, ReactCurrentBatchConfig: ov, ReactCurrentOwner: pE };
function zC() {
  throw Error("act(...) is not supported in production builds of React.");
}
Ct.Children = { map: Dy, forEach: function(i, t, e) {
  Dy(i, function() {
    t.apply(this, arguments);
  }, e);
}, count: function(i) {
  var t = 0;
  return Dy(i, function() {
    t++;
  }), t;
}, toArray: function(i) {
  return Dy(i, function(t) {
    return t;
  }) || [];
}, only: function(i) {
  if (!gE(i)) throw Error("React.Children.only expected to receive a single React element child.");
  return i;
} };
Ct.Component = Rf;
Ct.Fragment = KI;
Ct.Profiler = QI;
Ct.PureComponent = dE;
Ct.StrictMode = qI;
Ct.Suspense = eD;
Ct.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = lD;
Ct.act = zC;
Ct.cloneElement = function(i, t, e) {
  if (i == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + i + ".");
  var n = OC({}, i.props), r = i.key, s = i.ref, a = i._owner;
  if (t != null) {
    if (t.ref !== void 0 && (s = t.ref, a = pE.current), t.key !== void 0 && (r = "" + t.key), i.type && i.type.defaultProps) var l = i.type.defaultProps;
    for (c in t) FC.call(t, c) && !NC.hasOwnProperty(c) && (n[c] = t[c] === void 0 && l !== void 0 ? l[c] : t[c]);
  }
  var c = arguments.length - 2;
  if (c === 1) n.children = e;
  else if (1 < c) {
    l = Array(c);
    for (var u = 0; u < c; u++) l[u] = arguments[u + 2];
    n.children = l;
  }
  return { $$typeof: Ey, type: i.type, key: r, ref: s, props: n, _owner: a };
};
Ct.createContext = function(i) {
  return i = { $$typeof: JI, _currentValue: i, _currentValue2: i, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, i.Provider = { $$typeof: ZI, _context: i }, i.Consumer = i;
};
Ct.createElement = BC;
Ct.createFactory = function(i) {
  var t = BC.bind(null, i);
  return t.type = i, t;
};
Ct.createRef = function() {
  return { current: null };
};
Ct.forwardRef = function(i) {
  return { $$typeof: tD, render: i };
};
Ct.isValidElement = gE;
Ct.lazy = function(i) {
  return { $$typeof: iD, _payload: { _status: -1, _result: i }, _init: aD };
};
Ct.memo = function(i, t) {
  return { $$typeof: nD, type: i, compare: t === void 0 ? null : t };
};
Ct.startTransition = function(i) {
  var t = ov.transition;
  ov.transition = {};
  try {
    i();
  } finally {
    ov.transition = t;
  }
};
Ct.unstable_act = zC;
Ct.useCallback = function(i, t) {
  return Yn.current.useCallback(i, t);
};
Ct.useContext = function(i) {
  return Yn.current.useContext(i);
};
Ct.useDebugValue = function() {
};
Ct.useDeferredValue = function(i) {
  return Yn.current.useDeferredValue(i);
};
Ct.useEffect = function(i, t) {
  return Yn.current.useEffect(i, t);
};
Ct.useId = function() {
  return Yn.current.useId();
};
Ct.useImperativeHandle = function(i, t, e) {
  return Yn.current.useImperativeHandle(i, t, e);
};
Ct.useInsertionEffect = function(i, t) {
  return Yn.current.useInsertionEffect(i, t);
};
Ct.useLayoutEffect = function(i, t) {
  return Yn.current.useLayoutEffect(i, t);
};
Ct.useMemo = function(i, t) {
  return Yn.current.useMemo(i, t);
};
Ct.useReducer = function(i, t, e) {
  return Yn.current.useReducer(i, t, e);
};
Ct.useRef = function(i) {
  return Yn.current.useRef(i);
};
Ct.useState = function(i) {
  return Yn.current.useState(i);
};
Ct.useSyncExternalStore = function(i, t, e) {
  return Yn.current.useSyncExternalStore(i, t, e);
};
Ct.useTransition = function() {
  return Yn.current.useTransition();
};
Ct.version = "18.3.1";
IC.exports = Ct;
var zs = IC.exports;
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var cD = zs, uD = Symbol.for("react.element"), hD = Symbol.for("react.fragment"), dD = Object.prototype.hasOwnProperty, fD = cD.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, pD = { key: !0, ref: !0, __self: !0, __source: !0 };
function jC(i, t, e) {
  var n, r = {}, s = null, a = null;
  e !== void 0 && (s = "" + e), t.key !== void 0 && (s = "" + t.key), t.ref !== void 0 && (a = t.ref);
  for (n in t) dD.call(t, n) && !pD.hasOwnProperty(n) && (r[n] = t[n]);
  if (i && i.defaultProps) for (n in t = i.defaultProps, t) r[n] === void 0 && (r[n] = t[n]);
  return { $$typeof: uD, type: i, key: s, ref: a, props: r, _owner: fD.current };
}
Ow.Fragment = hD;
Ow.jsx = jC;
Ow.jsxs = jC;
MC.exports = Ow;
var te = MC.exports, UC = { exports: {} }, Gi = {}, HC = { exports: {} }, $C = {};
/**
 * @license React
 * scheduler.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
(function(i) {
  function t(B, F) {
    var X = B.length;
    B.push(F);
    t: for (; 0 < X; ) {
      var O = X - 1 >>> 1, I = B[O];
      if (0 < r(I, F)) B[O] = F, B[X] = I, X = O;
      else break t;
    }
  }
  function e(B) {
    return B.length === 0 ? null : B[0];
  }
  function n(B) {
    if (B.length === 0) return null;
    var F = B[0], X = B.pop();
    if (X !== F) {
      B[0] = X;
      t: for (var O = 0, I = B.length, L = I >>> 1; O < L; ) {
        var tt = 2 * (O + 1) - 1, st = B[tt], K = tt + 1, rt = B[K];
        if (0 > r(st, X)) K < I && 0 > r(rt, st) ? (B[O] = rt, B[K] = X, O = K) : (B[O] = st, B[tt] = X, O = tt);
        else if (K < I && 0 > r(rt, X)) B[O] = rt, B[K] = X, O = K;
        else break t;
      }
    }
    return F;
  }
  function r(B, F) {
    var X = B.sortIndex - F.sortIndex;
    return X !== 0 ? X : B.id - F.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var s = performance;
    i.unstable_now = function() {
      return s.now();
    };
  } else {
    var a = Date, l = a.now();
    i.unstable_now = function() {
      return a.now() - l;
    };
  }
  var c = [], u = [], h = 1, d = null, f = 3, g = !1, v = !1, b = !1, E = typeof setTimeout == "function" ? setTimeout : null, w = typeof clearTimeout == "function" ? clearTimeout : null, A = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function S(B) {
    for (var F = e(u); F !== null; ) {
      if (F.callback === null) n(u);
      else if (F.startTime <= B) n(u), F.sortIndex = F.expirationTime, t(c, F);
      else break;
      F = e(u);
    }
  }
  function x(B) {
    if (b = !1, S(B), !v) if (e(c) !== null) v = !0, j(T);
    else {
      var F = e(u);
      F !== null && z(x, F.startTime - B);
    }
  }
  function T(B, F) {
    v = !1, b && (b = !1, w(_), _ = -1), g = !0;
    var X = f;
    try {
      for (S(F), d = e(c); d !== null && (!(d.expirationTime > F) || B && !R()); ) {
        var O = d.callback;
        if (typeof O == "function") {
          d.callback = null, f = d.priorityLevel;
          var I = O(d.expirationTime <= F);
          F = i.unstable_now(), typeof I == "function" ? d.callback = I : d === e(c) && n(c), S(F);
        } else n(c);
        d = e(c);
      }
      if (d !== null) var L = !0;
      else {
        var tt = e(u);
        tt !== null && z(x, tt.startTime - F), L = !1;
      }
      return L;
    } finally {
      d = null, f = X, g = !1;
    }
  }
  var k = !1, P = null, _ = -1, C = 5, M = -1;
  function R() {
    return !(i.unstable_now() - M < C);
  }
  function N() {
    if (P !== null) {
      var B = i.unstable_now();
      M = B;
      var F = !0;
      try {
        F = P(!0, B);
      } finally {
        F ? H() : (k = !1, P = null);
      }
    } else k = !1;
  }
  var H;
  if (typeof A == "function") H = function() {
    A(N);
  };
  else if (typeof MessageChannel < "u") {
    var Q = new MessageChannel(), lt = Q.port2;
    Q.port1.onmessage = N, H = function() {
      lt.postMessage(null);
    };
  } else H = function() {
    E(N, 0);
  };
  function j(B) {
    P = B, k || (k = !0, H());
  }
  function z(B, F) {
    _ = E(function() {
      B(i.unstable_now());
    }, F);
  }
  i.unstable_IdlePriority = 5, i.unstable_ImmediatePriority = 1, i.unstable_LowPriority = 4, i.unstable_NormalPriority = 3, i.unstable_Profiling = null, i.unstable_UserBlockingPriority = 2, i.unstable_cancelCallback = function(B) {
    B.callback = null;
  }, i.unstable_continueExecution = function() {
    v || g || (v = !0, j(T));
  }, i.unstable_forceFrameRate = function(B) {
    0 > B || 125 < B ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : C = 0 < B ? Math.floor(1e3 / B) : 5;
  }, i.unstable_getCurrentPriorityLevel = function() {
    return f;
  }, i.unstable_getFirstCallbackNode = function() {
    return e(c);
  }, i.unstable_next = function(B) {
    switch (f) {
      case 1:
      case 2:
      case 3:
        var F = 3;
        break;
      default:
        F = f;
    }
    var X = f;
    f = F;
    try {
      return B();
    } finally {
      f = X;
    }
  }, i.unstable_pauseExecution = function() {
  }, i.unstable_requestPaint = function() {
  }, i.unstable_runWithPriority = function(B, F) {
    switch (B) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        B = 3;
    }
    var X = f;
    f = B;
    try {
      return F();
    } finally {
      f = X;
    }
  }, i.unstable_scheduleCallback = function(B, F, X) {
    var O = i.unstable_now();
    switch (typeof X == "object" && X !== null ? (X = X.delay, X = typeof X == "number" && 0 < X ? O + X : O) : X = O, B) {
      case 1:
        var I = -1;
        break;
      case 2:
        I = 250;
        break;
      case 5:
        I = 1073741823;
        break;
      case 4:
        I = 1e4;
        break;
      default:
        I = 5e3;
    }
    return I = X + I, B = { id: h++, callback: F, priorityLevel: B, startTime: X, expirationTime: I, sortIndex: -1 }, X > O ? (B.sortIndex = X, t(u, B), e(c) === null && B === e(u) && (b ? (w(_), _ = -1) : b = !0, z(x, X - O))) : (B.sortIndex = I, t(c, B), v || g || (v = !0, j(T))), B;
  }, i.unstable_shouldYield = R, i.unstable_wrapCallback = function(B) {
    var F = f;
    return function() {
      var X = f;
      f = F;
      try {
        return B.apply(this, arguments);
      } finally {
        f = X;
      }
    };
  };
})($C);
HC.exports = $C;
var gD = HC.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var mD = zs, Wi = gD;
function U(i) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + i, e = 1; e < arguments.length; e++) t += "&args[]=" + encodeURIComponent(arguments[e]);
  return "Minified React error #" + i + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var VC = /* @__PURE__ */ new Set(), Up = {};
function Ku(i, t) {
  Ef(i, t), Ef(i + "Capture", t);
}
function Ef(i, t) {
  for (Up[i] = t, i = 0; i < t.length; i++) VC.add(t[i]);
}
var qo = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), ZA = Object.prototype.hasOwnProperty, yD = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, R_ = {}, L_ = {};
function vD(i) {
  return ZA.call(L_, i) ? !0 : ZA.call(R_, i) ? !1 : yD.test(i) ? L_[i] = !0 : (R_[i] = !0, !1);
}
function wD(i, t, e, n) {
  if (e !== null && e.type === 0) return !1;
  switch (typeof t) {
    case "function":
    case "symbol":
      return !0;
    case "boolean":
      return n ? !1 : e !== null ? !e.acceptsBooleans : (i = i.toLowerCase().slice(0, 5), i !== "data-" && i !== "aria-");
    default:
      return !1;
  }
}
function AD(i, t, e, n) {
  if (t === null || typeof t > "u" || wD(i, t, e, n)) return !0;
  if (n) return !1;
  if (e !== null) switch (e.type) {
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
function Kn(i, t, e, n, r, s, a) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = n, this.attributeNamespace = r, this.mustUseProperty = e, this.propertyName = i, this.type = t, this.sanitizeURL = s, this.removeEmptyString = a;
}
var vn = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(i) {
  vn[i] = new Kn(i, 0, !1, i, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(i) {
  var t = i[0];
  vn[t] = new Kn(t, 1, !1, i[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(i) {
  vn[i] = new Kn(i, 2, !1, i.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(i) {
  vn[i] = new Kn(i, 2, !1, i, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(i) {
  vn[i] = new Kn(i, 3, !1, i.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(i) {
  vn[i] = new Kn(i, 3, !0, i, null, !1, !1);
});
["capture", "download"].forEach(function(i) {
  vn[i] = new Kn(i, 4, !1, i, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(i) {
  vn[i] = new Kn(i, 6, !1, i, null, !1, !1);
});
["rowSpan", "start"].forEach(function(i) {
  vn[i] = new Kn(i, 5, !1, i.toLowerCase(), null, !1, !1);
});
var mE = /[\-:]([a-z])/g;
function yE(i) {
  return i[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(i) {
  var t = i.replace(
    mE,
    yE
  );
  vn[t] = new Kn(t, 1, !1, i, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(i) {
  var t = i.replace(mE, yE);
  vn[t] = new Kn(t, 1, !1, i, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(i) {
  var t = i.replace(mE, yE);
  vn[t] = new Kn(t, 1, !1, i, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(i) {
  vn[i] = new Kn(i, 1, !1, i.toLowerCase(), null, !1, !1);
});
vn.xlinkHref = new Kn("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(i) {
  vn[i] = new Kn(i, 1, !1, i.toLowerCase(), null, !0, !0);
});
function vE(i, t, e, n) {
  var r = vn.hasOwnProperty(t) ? vn[t] : null;
  (r !== null ? r.type !== 0 : n || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (AD(t, e, r, n) && (e = null), n || r === null ? vD(t) && (e === null ? i.removeAttribute(t) : i.setAttribute(t, "" + e)) : r.mustUseProperty ? i[r.propertyName] = e === null ? r.type === 3 ? !1 : "" : e : (t = r.attributeName, n = r.attributeNamespace, e === null ? i.removeAttribute(t) : (r = r.type, e = r === 3 || r === 4 && e === !0 ? "" : "" + e, n ? i.setAttributeNS(n, t, e) : i.setAttribute(t, e))));
}
var na = mD.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, Oy = Symbol.for("react.element"), sh = Symbol.for("react.portal"), oh = Symbol.for("react.fragment"), wE = Symbol.for("react.strict_mode"), JA = Symbol.for("react.profiler"), WC = Symbol.for("react.provider"), GC = Symbol.for("react.context"), AE = Symbol.for("react.forward_ref"), tb = Symbol.for("react.suspense"), eb = Symbol.for("react.suspense_list"), bE = Symbol.for("react.memo"), aa = Symbol.for("react.lazy"), XC = Symbol.for("react.offscreen"), F_ = Symbol.iterator;
function jf(i) {
  return i === null || typeof i != "object" ? null : (i = F_ && i[F_] || i["@@iterator"], typeof i == "function" ? i : null);
}
var _e = Object.assign, dA;
function Qf(i) {
  if (dA === void 0) try {
    throw Error();
  } catch (e) {
    var t = e.stack.trim().match(/\n( *(at )?)/);
    dA = t && t[1] || "";
  }
  return `
` + dA + i;
}
var fA = !1;
function pA(i, t) {
  if (!i || fA) return "";
  fA = !0;
  var e = Error.prepareStackTrace;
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
        var n = u;
      }
      Reflect.construct(i, [], t);
    } else {
      try {
        t.call();
      } catch (u) {
        n = u;
      }
      i.call(t.prototype);
    }
    else {
      try {
        throw Error();
      } catch (u) {
        n = u;
      }
      i();
    }
  } catch (u) {
    if (u && n && typeof u.stack == "string") {
      for (var r = u.stack.split(`
`), s = n.stack.split(`
`), a = r.length - 1, l = s.length - 1; 1 <= a && 0 <= l && r[a] !== s[l]; ) l--;
      for (; 1 <= a && 0 <= l; a--, l--) if (r[a] !== s[l]) {
        if (a !== 1 || l !== 1)
          do
            if (a--, l--, 0 > l || r[a] !== s[l]) {
              var c = `
` + r[a].replace(" at new ", " at ");
              return i.displayName && c.includes("<anonymous>") && (c = c.replace("<anonymous>", i.displayName)), c;
            }
          while (1 <= a && 0 <= l);
        break;
      }
    }
  } finally {
    fA = !1, Error.prepareStackTrace = e;
  }
  return (i = i ? i.displayName || i.name : "") ? Qf(i) : "";
}
function bD(i) {
  switch (i.tag) {
    case 5:
      return Qf(i.type);
    case 16:
      return Qf("Lazy");
    case 13:
      return Qf("Suspense");
    case 19:
      return Qf("SuspenseList");
    case 0:
    case 2:
    case 15:
      return i = pA(i.type, !1), i;
    case 11:
      return i = pA(i.type.render, !1), i;
    case 1:
      return i = pA(i.type, !0), i;
    default:
      return "";
  }
}
function nb(i) {
  if (i == null) return null;
  if (typeof i == "function") return i.displayName || i.name || null;
  if (typeof i == "string") return i;
  switch (i) {
    case oh:
      return "Fragment";
    case sh:
      return "Portal";
    case JA:
      return "Profiler";
    case wE:
      return "StrictMode";
    case tb:
      return "Suspense";
    case eb:
      return "SuspenseList";
  }
  if (typeof i == "object") switch (i.$$typeof) {
    case GC:
      return (i.displayName || "Context") + ".Consumer";
    case WC:
      return (i._context.displayName || "Context") + ".Provider";
    case AE:
      var t = i.render;
      return i = i.displayName, i || (i = t.displayName || t.name || "", i = i !== "" ? "ForwardRef(" + i + ")" : "ForwardRef"), i;
    case bE:
      return t = i.displayName || null, t !== null ? t : nb(i.type) || "Memo";
    case aa:
      t = i._payload, i = i._init;
      try {
        return nb(i(t));
      } catch {
      }
  }
  return null;
}
function SD(i) {
  var t = i.type;
  switch (i.tag) {
    case 24:
      return "Cache";
    case 9:
      return (t.displayName || "Context") + ".Consumer";
    case 10:
      return (t._context.displayName || "Context") + ".Provider";
    case 18:
      return "DehydratedFragment";
    case 11:
      return i = t.render, i = i.displayName || i.name || "", t.displayName || (i !== "" ? "ForwardRef(" + i + ")" : "ForwardRef");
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
      return nb(t);
    case 8:
      return t === wE ? "StrictMode" : "Mode";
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
function Ml(i) {
  switch (typeof i) {
    case "boolean":
    case "number":
    case "string":
    case "undefined":
      return i;
    case "object":
      return i;
    default:
      return "";
  }
}
function YC(i) {
  var t = i.type;
  return (i = i.nodeName) && i.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function ED(i) {
  var t = YC(i) ? "checked" : "value", e = Object.getOwnPropertyDescriptor(i.constructor.prototype, t), n = "" + i[t];
  if (!i.hasOwnProperty(t) && typeof e < "u" && typeof e.get == "function" && typeof e.set == "function") {
    var r = e.get, s = e.set;
    return Object.defineProperty(i, t, { configurable: !0, get: function() {
      return r.call(this);
    }, set: function(a) {
      n = "" + a, s.call(this, a);
    } }), Object.defineProperty(i, t, { enumerable: e.enumerable }), { getValue: function() {
      return n;
    }, setValue: function(a) {
      n = "" + a;
    }, stopTracking: function() {
      i._valueTracker = null, delete i[t];
    } };
  }
}
function Ry(i) {
  i._valueTracker || (i._valueTracker = ED(i));
}
function KC(i) {
  if (!i) return !1;
  var t = i._valueTracker;
  if (!t) return !0;
  var e = t.getValue(), n = "";
  return i && (n = YC(i) ? i.checked ? "true" : "false" : i.value), i = n, i !== e ? (t.setValue(i), !0) : !1;
}
function d0(i) {
  if (i = i || (typeof document < "u" ? document : void 0), typeof i > "u") return null;
  try {
    return i.activeElement || i.body;
  } catch {
    return i.body;
  }
}
function ib(i, t) {
  var e = t.checked;
  return _e({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: e ?? i._wrapperState.initialChecked });
}
function N_(i, t) {
  var e = t.defaultValue == null ? "" : t.defaultValue, n = t.checked != null ? t.checked : t.defaultChecked;
  e = Ml(t.value != null ? t.value : e), i._wrapperState = { initialChecked: n, initialValue: e, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function qC(i, t) {
  t = t.checked, t != null && vE(i, "checked", t, !1);
}
function rb(i, t) {
  qC(i, t);
  var e = Ml(t.value), n = t.type;
  if (e != null) n === "number" ? (e === 0 && i.value === "" || i.value != e) && (i.value = "" + e) : i.value !== "" + e && (i.value = "" + e);
  else if (n === "submit" || n === "reset") {
    i.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? sb(i, t.type, e) : t.hasOwnProperty("defaultValue") && sb(i, t.type, Ml(t.defaultValue)), t.checked == null && t.defaultChecked != null && (i.defaultChecked = !!t.defaultChecked);
}
function B_(i, t, e) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var n = t.type;
    if (!(n !== "submit" && n !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + i._wrapperState.initialValue, e || t === i.value || (i.value = t), i.defaultValue = t;
  }
  e = i.name, e !== "" && (i.name = ""), i.defaultChecked = !!i._wrapperState.initialChecked, e !== "" && (i.name = e);
}
function sb(i, t, e) {
  (t !== "number" || d0(i.ownerDocument) !== i) && (e == null ? i.defaultValue = "" + i._wrapperState.initialValue : i.defaultValue !== "" + e && (i.defaultValue = "" + e));
}
var Zf = Array.isArray;
function Sh(i, t, e, n) {
  if (i = i.options, t) {
    t = {};
    for (var r = 0; r < e.length; r++) t["$" + e[r]] = !0;
    for (e = 0; e < i.length; e++) r = t.hasOwnProperty("$" + i[e].value), i[e].selected !== r && (i[e].selected = r), r && n && (i[e].defaultSelected = !0);
  } else {
    for (e = "" + Ml(e), t = null, r = 0; r < i.length; r++) {
      if (i[r].value === e) {
        i[r].selected = !0, n && (i[r].defaultSelected = !0);
        return;
      }
      t !== null || i[r].disabled || (t = i[r]);
    }
    t !== null && (t.selected = !0);
  }
}
function ob(i, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(U(91));
  return _e({}, t, { value: void 0, defaultValue: void 0, children: "" + i._wrapperState.initialValue });
}
function z_(i, t) {
  var e = t.value;
  if (e == null) {
    if (e = t.children, t = t.defaultValue, e != null) {
      if (t != null) throw Error(U(92));
      if (Zf(e)) {
        if (1 < e.length) throw Error(U(93));
        e = e[0];
      }
      t = e;
    }
    t == null && (t = ""), e = t;
  }
  i._wrapperState = { initialValue: Ml(e) };
}
function QC(i, t) {
  var e = Ml(t.value), n = Ml(t.defaultValue);
  e != null && (e = "" + e, e !== i.value && (i.value = e), t.defaultValue == null && i.defaultValue !== e && (i.defaultValue = e)), n != null && (i.defaultValue = "" + n);
}
function j_(i) {
  var t = i.textContent;
  t === i._wrapperState.initialValue && t !== "" && t !== null && (i.value = t);
}
function ZC(i) {
  switch (i) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function ab(i, t) {
  return i == null || i === "http://www.w3.org/1999/xhtml" ? ZC(t) : i === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : i;
}
var Ly, JC = function(i) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, e, n, r) {
    MSApp.execUnsafeLocalFunction(function() {
      return i(t, e, n, r);
    });
  } : i;
}(function(i, t) {
  if (i.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in i) i.innerHTML = t;
  else {
    for (Ly = Ly || document.createElement("div"), Ly.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = Ly.firstChild; i.firstChild; ) i.removeChild(i.firstChild);
    for (; t.firstChild; ) i.appendChild(t.firstChild);
  }
});
function Hp(i, t) {
  if (t) {
    var e = i.firstChild;
    if (e && e === i.lastChild && e.nodeType === 3) {
      e.nodeValue = t;
      return;
    }
  }
  i.textContent = t;
}
var _p = {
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
}, _D = ["Webkit", "ms", "Moz", "O"];
Object.keys(_p).forEach(function(i) {
  _D.forEach(function(t) {
    t = t + i.charAt(0).toUpperCase() + i.substring(1), _p[t] = _p[i];
  });
});
function tk(i, t, e) {
  return t == null || typeof t == "boolean" || t === "" ? "" : e || typeof t != "number" || t === 0 || _p.hasOwnProperty(i) && _p[i] ? ("" + t).trim() : t + "px";
}
function ek(i, t) {
  i = i.style;
  for (var e in t) if (t.hasOwnProperty(e)) {
    var n = e.indexOf("--") === 0, r = tk(e, t[e], n);
    e === "float" && (e = "cssFloat"), n ? i.setProperty(e, r) : i[e] = r;
  }
}
var xD = _e({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function lb(i, t) {
  if (t) {
    if (xD[i] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(U(137, i));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(U(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(U(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(U(62));
  }
}
function cb(i, t) {
  if (i.indexOf("-") === -1) return typeof t.is == "string";
  switch (i) {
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
var ub = null;
function SE(i) {
  return i = i.target || i.srcElement || window, i.correspondingUseElement && (i = i.correspondingUseElement), i.nodeType === 3 ? i.parentNode : i;
}
var hb = null, Eh = null, _h = null;
function U_(i) {
  if (i = Cy(i)) {
    if (typeof hb != "function") throw Error(U(280));
    var t = i.stateNode;
    t && (t = Bw(t), hb(i.stateNode, i.type, t));
  }
}
function nk(i) {
  Eh ? _h ? _h.push(i) : _h = [i] : Eh = i;
}
function ik() {
  if (Eh) {
    var i = Eh, t = _h;
    if (_h = Eh = null, U_(i), t) for (i = 0; i < t.length; i++) U_(t[i]);
  }
}
function rk(i, t) {
  return i(t);
}
function sk() {
}
var gA = !1;
function ok(i, t, e) {
  if (gA) return i(t, e);
  gA = !0;
  try {
    return rk(i, t, e);
  } finally {
    gA = !1, (Eh !== null || _h !== null) && (sk(), ik());
  }
}
function $p(i, t) {
  var e = i.stateNode;
  if (e === null) return null;
  var n = Bw(e);
  if (n === null) return null;
  e = n[t];
  t: switch (t) {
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
      (n = !n.disabled) || (i = i.type, n = !(i === "button" || i === "input" || i === "select" || i === "textarea")), i = !n;
      break t;
    default:
      i = !1;
  }
  if (i) return null;
  if (e && typeof e != "function") throw Error(U(231, t, typeof e));
  return e;
}
var db = !1;
if (qo) try {
  var Uf = {};
  Object.defineProperty(Uf, "passive", { get: function() {
    db = !0;
  } }), window.addEventListener("test", Uf, Uf), window.removeEventListener("test", Uf, Uf);
} catch {
  db = !1;
}
function CD(i, t, e, n, r, s, a, l, c) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(e, u);
  } catch (h) {
    this.onError(h);
  }
}
var xp = !1, f0 = null, p0 = !1, fb = null, kD = { onError: function(i) {
  xp = !0, f0 = i;
} };
function TD(i, t, e, n, r, s, a, l, c) {
  xp = !1, f0 = null, CD.apply(kD, arguments);
}
function PD(i, t, e, n, r, s, a, l, c) {
  if (TD.apply(this, arguments), xp) {
    if (xp) {
      var u = f0;
      xp = !1, f0 = null;
    } else throw Error(U(198));
    p0 || (p0 = !0, fb = u);
  }
}
function qu(i) {
  var t = i, e = i;
  if (i.alternate) for (; t.return; ) t = t.return;
  else {
    i = t;
    do
      t = i, t.flags & 4098 && (e = t.return), i = t.return;
    while (i);
  }
  return t.tag === 3 ? e : null;
}
function ak(i) {
  if (i.tag === 13) {
    var t = i.memoizedState;
    if (t === null && (i = i.alternate, i !== null && (t = i.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function H_(i) {
  if (qu(i) !== i) throw Error(U(188));
}
function MD(i) {
  var t = i.alternate;
  if (!t) {
    if (t = qu(i), t === null) throw Error(U(188));
    return t !== i ? null : i;
  }
  for (var e = i, n = t; ; ) {
    var r = e.return;
    if (r === null) break;
    var s = r.alternate;
    if (s === null) {
      if (n = r.return, n !== null) {
        e = n;
        continue;
      }
      break;
    }
    if (r.child === s.child) {
      for (s = r.child; s; ) {
        if (s === e) return H_(r), i;
        if (s === n) return H_(r), t;
        s = s.sibling;
      }
      throw Error(U(188));
    }
    if (e.return !== n.return) e = r, n = s;
    else {
      for (var a = !1, l = r.child; l; ) {
        if (l === e) {
          a = !0, e = r, n = s;
          break;
        }
        if (l === n) {
          a = !0, n = r, e = s;
          break;
        }
        l = l.sibling;
      }
      if (!a) {
        for (l = s.child; l; ) {
          if (l === e) {
            a = !0, e = s, n = r;
            break;
          }
          if (l === n) {
            a = !0, n = s, e = r;
            break;
          }
          l = l.sibling;
        }
        if (!a) throw Error(U(189));
      }
    }
    if (e.alternate !== n) throw Error(U(190));
  }
  if (e.tag !== 3) throw Error(U(188));
  return e.stateNode.current === e ? i : t;
}
function lk(i) {
  return i = MD(i), i !== null ? ck(i) : null;
}
function ck(i) {
  if (i.tag === 5 || i.tag === 6) return i;
  for (i = i.child; i !== null; ) {
    var t = ck(i);
    if (t !== null) return t;
    i = i.sibling;
  }
  return null;
}
var uk = Wi.unstable_scheduleCallback, $_ = Wi.unstable_cancelCallback, ID = Wi.unstable_shouldYield, DD = Wi.unstable_requestPaint, De = Wi.unstable_now, OD = Wi.unstable_getCurrentPriorityLevel, EE = Wi.unstable_ImmediatePriority, hk = Wi.unstable_UserBlockingPriority, g0 = Wi.unstable_NormalPriority, RD = Wi.unstable_LowPriority, dk = Wi.unstable_IdlePriority, Rw = null, Us = null;
function LD(i) {
  if (Us && typeof Us.onCommitFiberRoot == "function") try {
    Us.onCommitFiberRoot(Rw, i, void 0, (i.current.flags & 128) === 128);
  } catch {
  }
}
var Kr = Math.clz32 ? Math.clz32 : BD, FD = Math.log, ND = Math.LN2;
function BD(i) {
  return i >>>= 0, i === 0 ? 32 : 31 - (FD(i) / ND | 0) | 0;
}
var Fy = 64, Ny = 4194304;
function Jf(i) {
  switch (i & -i) {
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
      return i & 4194240;
    case 4194304:
    case 8388608:
    case 16777216:
    case 33554432:
    case 67108864:
      return i & 130023424;
    case 134217728:
      return 134217728;
    case 268435456:
      return 268435456;
    case 536870912:
      return 536870912;
    case 1073741824:
      return 1073741824;
    default:
      return i;
  }
}
function m0(i, t) {
  var e = i.pendingLanes;
  if (e === 0) return 0;
  var n = 0, r = i.suspendedLanes, s = i.pingedLanes, a = e & 268435455;
  if (a !== 0) {
    var l = a & ~r;
    l !== 0 ? n = Jf(l) : (s &= a, s !== 0 && (n = Jf(s)));
  } else a = e & ~r, a !== 0 ? n = Jf(a) : s !== 0 && (n = Jf(s));
  if (n === 0) return 0;
  if (t !== 0 && t !== n && !(t & r) && (r = n & -n, s = t & -t, r >= s || r === 16 && (s & 4194240) !== 0)) return t;
  if (n & 4 && (n |= e & 16), t = i.entangledLanes, t !== 0) for (i = i.entanglements, t &= n; 0 < t; ) e = 31 - Kr(t), r = 1 << e, n |= i[e], t &= ~r;
  return n;
}
function zD(i, t) {
  switch (i) {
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
function jD(i, t) {
  for (var e = i.suspendedLanes, n = i.pingedLanes, r = i.expirationTimes, s = i.pendingLanes; 0 < s; ) {
    var a = 31 - Kr(s), l = 1 << a, c = r[a];
    c === -1 ? (!(l & e) || l & n) && (r[a] = zD(l, t)) : c <= t && (i.expiredLanes |= l), s &= ~l;
  }
}
function pb(i) {
  return i = i.pendingLanes & -1073741825, i !== 0 ? i : i & 1073741824 ? 1073741824 : 0;
}
function fk() {
  var i = Fy;
  return Fy <<= 1, !(Fy & 4194240) && (Fy = 64), i;
}
function mA(i) {
  for (var t = [], e = 0; 31 > e; e++) t.push(i);
  return t;
}
function _y(i, t, e) {
  i.pendingLanes |= t, t !== 536870912 && (i.suspendedLanes = 0, i.pingedLanes = 0), i = i.eventTimes, t = 31 - Kr(t), i[t] = e;
}
function UD(i, t) {
  var e = i.pendingLanes & ~t;
  i.pendingLanes = t, i.suspendedLanes = 0, i.pingedLanes = 0, i.expiredLanes &= t, i.mutableReadLanes &= t, i.entangledLanes &= t, t = i.entanglements;
  var n = i.eventTimes;
  for (i = i.expirationTimes; 0 < e; ) {
    var r = 31 - Kr(e), s = 1 << r;
    t[r] = 0, n[r] = -1, i[r] = -1, e &= ~s;
  }
}
function _E(i, t) {
  var e = i.entangledLanes |= t;
  for (i = i.entanglements; e; ) {
    var n = 31 - Kr(e), r = 1 << n;
    r & t | i[n] & t && (i[n] |= t), e &= ~r;
  }
}
var $t = 0;
function pk(i) {
  return i &= -i, 1 < i ? 4 < i ? i & 268435455 ? 16 : 536870912 : 4 : 1;
}
var gk, xE, mk, yk, vk, gb = !1, By = [], Sl = null, El = null, _l = null, Vp = /* @__PURE__ */ new Map(), Wp = /* @__PURE__ */ new Map(), ha = [], HD = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function V_(i, t) {
  switch (i) {
    case "focusin":
    case "focusout":
      Sl = null;
      break;
    case "dragenter":
    case "dragleave":
      El = null;
      break;
    case "mouseover":
    case "mouseout":
      _l = null;
      break;
    case "pointerover":
    case "pointerout":
      Vp.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      Wp.delete(t.pointerId);
  }
}
function Hf(i, t, e, n, r, s) {
  return i === null || i.nativeEvent !== s ? (i = { blockedOn: t, domEventName: e, eventSystemFlags: n, nativeEvent: s, targetContainers: [r] }, t !== null && (t = Cy(t), t !== null && xE(t)), i) : (i.eventSystemFlags |= n, t = i.targetContainers, r !== null && t.indexOf(r) === -1 && t.push(r), i);
}
function $D(i, t, e, n, r) {
  switch (t) {
    case "focusin":
      return Sl = Hf(Sl, i, t, e, n, r), !0;
    case "dragenter":
      return El = Hf(El, i, t, e, n, r), !0;
    case "mouseover":
      return _l = Hf(_l, i, t, e, n, r), !0;
    case "pointerover":
      var s = r.pointerId;
      return Vp.set(s, Hf(Vp.get(s) || null, i, t, e, n, r)), !0;
    case "gotpointercapture":
      return s = r.pointerId, Wp.set(s, Hf(Wp.get(s) || null, i, t, e, n, r)), !0;
  }
  return !1;
}
function wk(i) {
  var t = Zl(i.target);
  if (t !== null) {
    var e = qu(t);
    if (e !== null) {
      if (t = e.tag, t === 13) {
        if (t = ak(e), t !== null) {
          i.blockedOn = t, vk(i.priority, function() {
            mk(e);
          });
          return;
        }
      } else if (t === 3 && e.stateNode.current.memoizedState.isDehydrated) {
        i.blockedOn = e.tag === 3 ? e.stateNode.containerInfo : null;
        return;
      }
    }
  }
  i.blockedOn = null;
}
function av(i) {
  if (i.blockedOn !== null) return !1;
  for (var t = i.targetContainers; 0 < t.length; ) {
    var e = mb(i.domEventName, i.eventSystemFlags, t[0], i.nativeEvent);
    if (e === null) {
      e = i.nativeEvent;
      var n = new e.constructor(e.type, e);
      ub = n, e.target.dispatchEvent(n), ub = null;
    } else return t = Cy(e), t !== null && xE(t), i.blockedOn = e, !1;
    t.shift();
  }
  return !0;
}
function W_(i, t, e) {
  av(i) && e.delete(t);
}
function VD() {
  gb = !1, Sl !== null && av(Sl) && (Sl = null), El !== null && av(El) && (El = null), _l !== null && av(_l) && (_l = null), Vp.forEach(W_), Wp.forEach(W_);
}
function $f(i, t) {
  i.blockedOn === t && (i.blockedOn = null, gb || (gb = !0, Wi.unstable_scheduleCallback(Wi.unstable_NormalPriority, VD)));
}
function Gp(i) {
  function t(r) {
    return $f(r, i);
  }
  if (0 < By.length) {
    $f(By[0], i);
    for (var e = 1; e < By.length; e++) {
      var n = By[e];
      n.blockedOn === i && (n.blockedOn = null);
    }
  }
  for (Sl !== null && $f(Sl, i), El !== null && $f(El, i), _l !== null && $f(_l, i), Vp.forEach(t), Wp.forEach(t), e = 0; e < ha.length; e++) n = ha[e], n.blockedOn === i && (n.blockedOn = null);
  for (; 0 < ha.length && (e = ha[0], e.blockedOn === null); ) wk(e), e.blockedOn === null && ha.shift();
}
var xh = na.ReactCurrentBatchConfig, y0 = !0;
function WD(i, t, e, n) {
  var r = $t, s = xh.transition;
  xh.transition = null;
  try {
    $t = 1, CE(i, t, e, n);
  } finally {
    $t = r, xh.transition = s;
  }
}
function GD(i, t, e, n) {
  var r = $t, s = xh.transition;
  xh.transition = null;
  try {
    $t = 4, CE(i, t, e, n);
  } finally {
    $t = r, xh.transition = s;
  }
}
function CE(i, t, e, n) {
  if (y0) {
    var r = mb(i, t, e, n);
    if (r === null) CA(i, t, n, v0, e), V_(i, n);
    else if ($D(r, i, t, e, n)) n.stopPropagation();
    else if (V_(i, n), t & 4 && -1 < HD.indexOf(i)) {
      for (; r !== null; ) {
        var s = Cy(r);
        if (s !== null && gk(s), s = mb(i, t, e, n), s === null && CA(i, t, n, v0, e), s === r) break;
        r = s;
      }
      r !== null && n.stopPropagation();
    } else CA(i, t, n, null, e);
  }
}
var v0 = null;
function mb(i, t, e, n) {
  if (v0 = null, i = SE(n), i = Zl(i), i !== null) if (t = qu(i), t === null) i = null;
  else if (e = t.tag, e === 13) {
    if (i = ak(t), i !== null) return i;
    i = null;
  } else if (e === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    i = null;
  } else t !== i && (i = null);
  return v0 = i, null;
}
function Ak(i) {
  switch (i) {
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
      switch (OD()) {
        case EE:
          return 1;
        case hk:
          return 4;
        case g0:
        case RD:
          return 16;
        case dk:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var wl = null, kE = null, lv = null;
function bk() {
  if (lv) return lv;
  var i, t = kE, e = t.length, n, r = "value" in wl ? wl.value : wl.textContent, s = r.length;
  for (i = 0; i < e && t[i] === r[i]; i++) ;
  var a = e - i;
  for (n = 1; n <= a && t[e - n] === r[s - n]; n++) ;
  return lv = r.slice(i, 1 < n ? 1 - n : void 0);
}
function cv(i) {
  var t = i.keyCode;
  return "charCode" in i ? (i = i.charCode, i === 0 && t === 13 && (i = 13)) : i = t, i === 10 && (i = 13), 32 <= i || i === 13 ? i : 0;
}
function zy() {
  return !0;
}
function G_() {
  return !1;
}
function Xi(i) {
  function t(e, n, r, s, a) {
    this._reactName = e, this._targetInst = r, this.type = n, this.nativeEvent = s, this.target = a, this.currentTarget = null;
    for (var l in i) i.hasOwnProperty(l) && (e = i[l], this[l] = e ? e(s) : s[l]);
    return this.isDefaultPrevented = (s.defaultPrevented != null ? s.defaultPrevented : s.returnValue === !1) ? zy : G_, this.isPropagationStopped = G_, this;
  }
  return _e(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var e = this.nativeEvent;
    e && (e.preventDefault ? e.preventDefault() : typeof e.returnValue != "unknown" && (e.returnValue = !1), this.isDefaultPrevented = zy);
  }, stopPropagation: function() {
    var e = this.nativeEvent;
    e && (e.stopPropagation ? e.stopPropagation() : typeof e.cancelBubble != "unknown" && (e.cancelBubble = !0), this.isPropagationStopped = zy);
  }, persist: function() {
  }, isPersistent: zy }), t;
}
var Lf = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(i) {
  return i.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, TE = Xi(Lf), xy = _e({}, Lf, { view: 0, detail: 0 }), XD = Xi(xy), yA, vA, Vf, Lw = _e({}, xy, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: PE, button: 0, buttons: 0, relatedTarget: function(i) {
  return i.relatedTarget === void 0 ? i.fromElement === i.srcElement ? i.toElement : i.fromElement : i.relatedTarget;
}, movementX: function(i) {
  return "movementX" in i ? i.movementX : (i !== Vf && (Vf && i.type === "mousemove" ? (yA = i.screenX - Vf.screenX, vA = i.screenY - Vf.screenY) : vA = yA = 0, Vf = i), yA);
}, movementY: function(i) {
  return "movementY" in i ? i.movementY : vA;
} }), X_ = Xi(Lw), YD = _e({}, Lw, { dataTransfer: 0 }), KD = Xi(YD), qD = _e({}, xy, { relatedTarget: 0 }), wA = Xi(qD), QD = _e({}, Lf, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), ZD = Xi(QD), JD = _e({}, Lf, { clipboardData: function(i) {
  return "clipboardData" in i ? i.clipboardData : window.clipboardData;
} }), tO = Xi(JD), eO = _e({}, Lf, { data: 0 }), Y_ = Xi(eO), nO = {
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
}, iO = {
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
}, rO = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function sO(i) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(i) : (i = rO[i]) ? !!t[i] : !1;
}
function PE() {
  return sO;
}
var oO = _e({}, xy, { key: function(i) {
  if (i.key) {
    var t = nO[i.key] || i.key;
    if (t !== "Unidentified") return t;
  }
  return i.type === "keypress" ? (i = cv(i), i === 13 ? "Enter" : String.fromCharCode(i)) : i.type === "keydown" || i.type === "keyup" ? iO[i.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: PE, charCode: function(i) {
  return i.type === "keypress" ? cv(i) : 0;
}, keyCode: function(i) {
  return i.type === "keydown" || i.type === "keyup" ? i.keyCode : 0;
}, which: function(i) {
  return i.type === "keypress" ? cv(i) : i.type === "keydown" || i.type === "keyup" ? i.keyCode : 0;
} }), aO = Xi(oO), lO = _e({}, Lw, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), K_ = Xi(lO), cO = _e({}, xy, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: PE }), uO = Xi(cO), hO = _e({}, Lf, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), dO = Xi(hO), fO = _e({}, Lw, {
  deltaX: function(i) {
    return "deltaX" in i ? i.deltaX : "wheelDeltaX" in i ? -i.wheelDeltaX : 0;
  },
  deltaY: function(i) {
    return "deltaY" in i ? i.deltaY : "wheelDeltaY" in i ? -i.wheelDeltaY : "wheelDelta" in i ? -i.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), pO = Xi(fO), gO = [9, 13, 27, 32], ME = qo && "CompositionEvent" in window, Cp = null;
qo && "documentMode" in document && (Cp = document.documentMode);
var mO = qo && "TextEvent" in window && !Cp, Sk = qo && (!ME || Cp && 8 < Cp && 11 >= Cp), q_ = " ", Q_ = !1;
function Ek(i, t) {
  switch (i) {
    case "keyup":
      return gO.indexOf(t.keyCode) !== -1;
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
function _k(i) {
  return i = i.detail, typeof i == "object" && "data" in i ? i.data : null;
}
var ah = !1;
function yO(i, t) {
  switch (i) {
    case "compositionend":
      return _k(t);
    case "keypress":
      return t.which !== 32 ? null : (Q_ = !0, q_);
    case "textInput":
      return i = t.data, i === q_ && Q_ ? null : i;
    default:
      return null;
  }
}
function vO(i, t) {
  if (ah) return i === "compositionend" || !ME && Ek(i, t) ? (i = bk(), lv = kE = wl = null, ah = !1, i) : null;
  switch (i) {
    case "paste":
      return null;
    case "keypress":
      if (!(t.ctrlKey || t.altKey || t.metaKey) || t.ctrlKey && t.altKey) {
        if (t.char && 1 < t.char.length) return t.char;
        if (t.which) return String.fromCharCode(t.which);
      }
      return null;
    case "compositionend":
      return Sk && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var wO = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Z_(i) {
  var t = i && i.nodeName && i.nodeName.toLowerCase();
  return t === "input" ? !!wO[i.type] : t === "textarea";
}
function xk(i, t, e, n) {
  nk(n), t = w0(t, "onChange"), 0 < t.length && (e = new TE("onChange", "change", null, e, n), i.push({ event: e, listeners: t }));
}
var kp = null, Xp = null;
function AO(i) {
  Fk(i, 0);
}
function Fw(i) {
  var t = uh(i);
  if (KC(t)) return i;
}
function bO(i, t) {
  if (i === "change") return t;
}
var Ck = !1;
if (qo) {
  var AA;
  if (qo) {
    var bA = "oninput" in document;
    if (!bA) {
      var J_ = document.createElement("div");
      J_.setAttribute("oninput", "return;"), bA = typeof J_.oninput == "function";
    }
    AA = bA;
  } else AA = !1;
  Ck = AA && (!document.documentMode || 9 < document.documentMode);
}
function tx() {
  kp && (kp.detachEvent("onpropertychange", kk), Xp = kp = null);
}
function kk(i) {
  if (i.propertyName === "value" && Fw(Xp)) {
    var t = [];
    xk(t, Xp, i, SE(i)), ok(AO, t);
  }
}
function SO(i, t, e) {
  i === "focusin" ? (tx(), kp = t, Xp = e, kp.attachEvent("onpropertychange", kk)) : i === "focusout" && tx();
}
function EO(i) {
  if (i === "selectionchange" || i === "keyup" || i === "keydown") return Fw(Xp);
}
function _O(i, t) {
  if (i === "click") return Fw(t);
}
function xO(i, t) {
  if (i === "input" || i === "change") return Fw(t);
}
function CO(i, t) {
  return i === t && (i !== 0 || 1 / i === 1 / t) || i !== i && t !== t;
}
var Qr = typeof Object.is == "function" ? Object.is : CO;
function Yp(i, t) {
  if (Qr(i, t)) return !0;
  if (typeof i != "object" || i === null || typeof t != "object" || t === null) return !1;
  var e = Object.keys(i), n = Object.keys(t);
  if (e.length !== n.length) return !1;
  for (n = 0; n < e.length; n++) {
    var r = e[n];
    if (!ZA.call(t, r) || !Qr(i[r], t[r])) return !1;
  }
  return !0;
}
function ex(i) {
  for (; i && i.firstChild; ) i = i.firstChild;
  return i;
}
function nx(i, t) {
  var e = ex(i);
  i = 0;
  for (var n; e; ) {
    if (e.nodeType === 3) {
      if (n = i + e.textContent.length, i <= t && n >= t) return { node: e, offset: t - i };
      i = n;
    }
    t: {
      for (; e; ) {
        if (e.nextSibling) {
          e = e.nextSibling;
          break t;
        }
        e = e.parentNode;
      }
      e = void 0;
    }
    e = ex(e);
  }
}
function Tk(i, t) {
  return i && t ? i === t ? !0 : i && i.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Tk(i, t.parentNode) : "contains" in i ? i.contains(t) : i.compareDocumentPosition ? !!(i.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Pk() {
  for (var i = window, t = d0(); t instanceof i.HTMLIFrameElement; ) {
    try {
      var e = typeof t.contentWindow.location.href == "string";
    } catch {
      e = !1;
    }
    if (e) i = t.contentWindow;
    else break;
    t = d0(i.document);
  }
  return t;
}
function IE(i) {
  var t = i && i.nodeName && i.nodeName.toLowerCase();
  return t && (t === "input" && (i.type === "text" || i.type === "search" || i.type === "tel" || i.type === "url" || i.type === "password") || t === "textarea" || i.contentEditable === "true");
}
function kO(i) {
  var t = Pk(), e = i.focusedElem, n = i.selectionRange;
  if (t !== e && e && e.ownerDocument && Tk(e.ownerDocument.documentElement, e)) {
    if (n !== null && IE(e)) {
      if (t = n.start, i = n.end, i === void 0 && (i = t), "selectionStart" in e) e.selectionStart = t, e.selectionEnd = Math.min(i, e.value.length);
      else if (i = (t = e.ownerDocument || document) && t.defaultView || window, i.getSelection) {
        i = i.getSelection();
        var r = e.textContent.length, s = Math.min(n.start, r);
        n = n.end === void 0 ? s : Math.min(n.end, r), !i.extend && s > n && (r = n, n = s, s = r), r = nx(e, s);
        var a = nx(
          e,
          n
        );
        r && a && (i.rangeCount !== 1 || i.anchorNode !== r.node || i.anchorOffset !== r.offset || i.focusNode !== a.node || i.focusOffset !== a.offset) && (t = t.createRange(), t.setStart(r.node, r.offset), i.removeAllRanges(), s > n ? (i.addRange(t), i.extend(a.node, a.offset)) : (t.setEnd(a.node, a.offset), i.addRange(t)));
      }
    }
    for (t = [], i = e; i = i.parentNode; ) i.nodeType === 1 && t.push({ element: i, left: i.scrollLeft, top: i.scrollTop });
    for (typeof e.focus == "function" && e.focus(), e = 0; e < t.length; e++) i = t[e], i.element.scrollLeft = i.left, i.element.scrollTop = i.top;
  }
}
var TO = qo && "documentMode" in document && 11 >= document.documentMode, lh = null, yb = null, Tp = null, vb = !1;
function ix(i, t, e) {
  var n = e.window === e ? e.document : e.nodeType === 9 ? e : e.ownerDocument;
  vb || lh == null || lh !== d0(n) || (n = lh, "selectionStart" in n && IE(n) ? n = { start: n.selectionStart, end: n.selectionEnd } : (n = (n.ownerDocument && n.ownerDocument.defaultView || window).getSelection(), n = { anchorNode: n.anchorNode, anchorOffset: n.anchorOffset, focusNode: n.focusNode, focusOffset: n.focusOffset }), Tp && Yp(Tp, n) || (Tp = n, n = w0(yb, "onSelect"), 0 < n.length && (t = new TE("onSelect", "select", null, t, e), i.push({ event: t, listeners: n }), t.target = lh)));
}
function jy(i, t) {
  var e = {};
  return e[i.toLowerCase()] = t.toLowerCase(), e["Webkit" + i] = "webkit" + t, e["Moz" + i] = "moz" + t, e;
}
var ch = { animationend: jy("Animation", "AnimationEnd"), animationiteration: jy("Animation", "AnimationIteration"), animationstart: jy("Animation", "AnimationStart"), transitionend: jy("Transition", "TransitionEnd") }, SA = {}, Mk = {};
qo && (Mk = document.createElement("div").style, "AnimationEvent" in window || (delete ch.animationend.animation, delete ch.animationiteration.animation, delete ch.animationstart.animation), "TransitionEvent" in window || delete ch.transitionend.transition);
function Nw(i) {
  if (SA[i]) return SA[i];
  if (!ch[i]) return i;
  var t = ch[i], e;
  for (e in t) if (t.hasOwnProperty(e) && e in Mk) return SA[i] = t[e];
  return i;
}
var Ik = Nw("animationend"), Dk = Nw("animationiteration"), Ok = Nw("animationstart"), Rk = Nw("transitionend"), Lk = /* @__PURE__ */ new Map(), rx = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function Ll(i, t) {
  Lk.set(i, t), Ku(t, [i]);
}
for (var EA = 0; EA < rx.length; EA++) {
  var _A = rx[EA], PO = _A.toLowerCase(), MO = _A[0].toUpperCase() + _A.slice(1);
  Ll(PO, "on" + MO);
}
Ll(Ik, "onAnimationEnd");
Ll(Dk, "onAnimationIteration");
Ll(Ok, "onAnimationStart");
Ll("dblclick", "onDoubleClick");
Ll("focusin", "onFocus");
Ll("focusout", "onBlur");
Ll(Rk, "onTransitionEnd");
Ef("onMouseEnter", ["mouseout", "mouseover"]);
Ef("onMouseLeave", ["mouseout", "mouseover"]);
Ef("onPointerEnter", ["pointerout", "pointerover"]);
Ef("onPointerLeave", ["pointerout", "pointerover"]);
Ku("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
Ku("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
Ku("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
Ku("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
Ku("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
Ku("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var tp = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), IO = new Set("cancel close invalid load scroll toggle".split(" ").concat(tp));
function sx(i, t, e) {
  var n = i.type || "unknown-event";
  i.currentTarget = e, PD(n, t, void 0, i), i.currentTarget = null;
}
function Fk(i, t) {
  t = (t & 4) !== 0;
  for (var e = 0; e < i.length; e++) {
    var n = i[e], r = n.event;
    n = n.listeners;
    t: {
      var s = void 0;
      if (t) for (var a = n.length - 1; 0 <= a; a--) {
        var l = n[a], c = l.instance, u = l.currentTarget;
        if (l = l.listener, c !== s && r.isPropagationStopped()) break t;
        sx(r, l, u), s = c;
      }
      else for (a = 0; a < n.length; a++) {
        if (l = n[a], c = l.instance, u = l.currentTarget, l = l.listener, c !== s && r.isPropagationStopped()) break t;
        sx(r, l, u), s = c;
      }
    }
  }
  if (p0) throw i = fb, p0 = !1, fb = null, i;
}
function ie(i, t) {
  var e = t[Eb];
  e === void 0 && (e = t[Eb] = /* @__PURE__ */ new Set());
  var n = i + "__bubble";
  e.has(n) || (Nk(t, i, 2, !1), e.add(n));
}
function xA(i, t, e) {
  var n = 0;
  t && (n |= 4), Nk(e, i, n, t);
}
var Uy = "_reactListening" + Math.random().toString(36).slice(2);
function Kp(i) {
  if (!i[Uy]) {
    i[Uy] = !0, VC.forEach(function(e) {
      e !== "selectionchange" && (IO.has(e) || xA(e, !1, i), xA(e, !0, i));
    });
    var t = i.nodeType === 9 ? i : i.ownerDocument;
    t === null || t[Uy] || (t[Uy] = !0, xA("selectionchange", !1, t));
  }
}
function Nk(i, t, e, n) {
  switch (Ak(t)) {
    case 1:
      var r = WD;
      break;
    case 4:
      r = GD;
      break;
    default:
      r = CE;
  }
  e = r.bind(null, t, e, i), r = void 0, !db || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (r = !0), n ? r !== void 0 ? i.addEventListener(t, e, { capture: !0, passive: r }) : i.addEventListener(t, e, !0) : r !== void 0 ? i.addEventListener(t, e, { passive: r }) : i.addEventListener(t, e, !1);
}
function CA(i, t, e, n, r) {
  var s = n;
  if (!(t & 1) && !(t & 2) && n !== null) t: for (; ; ) {
    if (n === null) return;
    var a = n.tag;
    if (a === 3 || a === 4) {
      var l = n.stateNode.containerInfo;
      if (l === r || l.nodeType === 8 && l.parentNode === r) break;
      if (a === 4) for (a = n.return; a !== null; ) {
        var c = a.tag;
        if ((c === 3 || c === 4) && (c = a.stateNode.containerInfo, c === r || c.nodeType === 8 && c.parentNode === r)) return;
        a = a.return;
      }
      for (; l !== null; ) {
        if (a = Zl(l), a === null) return;
        if (c = a.tag, c === 5 || c === 6) {
          n = s = a;
          continue t;
        }
        l = l.parentNode;
      }
    }
    n = n.return;
  }
  ok(function() {
    var u = s, h = SE(e), d = [];
    t: {
      var f = Lk.get(i);
      if (f !== void 0) {
        var g = TE, v = i;
        switch (i) {
          case "keypress":
            if (cv(e) === 0) break t;
          case "keydown":
          case "keyup":
            g = aO;
            break;
          case "focusin":
            v = "focus", g = wA;
            break;
          case "focusout":
            v = "blur", g = wA;
            break;
          case "beforeblur":
          case "afterblur":
            g = wA;
            break;
          case "click":
            if (e.button === 2) break t;
          case "auxclick":
          case "dblclick":
          case "mousedown":
          case "mousemove":
          case "mouseup":
          case "mouseout":
          case "mouseover":
          case "contextmenu":
            g = X_;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            g = KD;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            g = uO;
            break;
          case Ik:
          case Dk:
          case Ok:
            g = ZD;
            break;
          case Rk:
            g = dO;
            break;
          case "scroll":
            g = XD;
            break;
          case "wheel":
            g = pO;
            break;
          case "copy":
          case "cut":
          case "paste":
            g = tO;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            g = K_;
        }
        var b = (t & 4) !== 0, E = !b && i === "scroll", w = b ? f !== null ? f + "Capture" : null : f;
        b = [];
        for (var A = u, S; A !== null; ) {
          S = A;
          var x = S.stateNode;
          if (S.tag === 5 && x !== null && (S = x, w !== null && (x = $p(A, w), x != null && b.push(qp(A, x, S)))), E) break;
          A = A.return;
        }
        0 < b.length && (f = new g(f, v, null, e, h), d.push({ event: f, listeners: b }));
      }
    }
    if (!(t & 7)) {
      t: {
        if (f = i === "mouseover" || i === "pointerover", g = i === "mouseout" || i === "pointerout", f && e !== ub && (v = e.relatedTarget || e.fromElement) && (Zl(v) || v[Qo])) break t;
        if ((g || f) && (f = h.window === h ? h : (f = h.ownerDocument) ? f.defaultView || f.parentWindow : window, g ? (v = e.relatedTarget || e.toElement, g = u, v = v ? Zl(v) : null, v !== null && (E = qu(v), v !== E || v.tag !== 5 && v.tag !== 6) && (v = null)) : (g = null, v = u), g !== v)) {
          if (b = X_, x = "onMouseLeave", w = "onMouseEnter", A = "mouse", (i === "pointerout" || i === "pointerover") && (b = K_, x = "onPointerLeave", w = "onPointerEnter", A = "pointer"), E = g == null ? f : uh(g), S = v == null ? f : uh(v), f = new b(x, A + "leave", g, e, h), f.target = E, f.relatedTarget = S, x = null, Zl(h) === u && (b = new b(w, A + "enter", v, e, h), b.target = S, b.relatedTarget = E, x = b), E = x, g && v) e: {
            for (b = g, w = v, A = 0, S = b; S; S = th(S)) A++;
            for (S = 0, x = w; x; x = th(x)) S++;
            for (; 0 < A - S; ) b = th(b), A--;
            for (; 0 < S - A; ) w = th(w), S--;
            for (; A--; ) {
              if (b === w || w !== null && b === w.alternate) break e;
              b = th(b), w = th(w);
            }
            b = null;
          }
          else b = null;
          g !== null && ox(d, f, g, b, !1), v !== null && E !== null && ox(d, E, v, b, !0);
        }
      }
      t: {
        if (f = u ? uh(u) : window, g = f.nodeName && f.nodeName.toLowerCase(), g === "select" || g === "input" && f.type === "file") var T = bO;
        else if (Z_(f)) if (Ck) T = xO;
        else {
          T = EO;
          var k = SO;
        }
        else (g = f.nodeName) && g.toLowerCase() === "input" && (f.type === "checkbox" || f.type === "radio") && (T = _O);
        if (T && (T = T(i, u))) {
          xk(d, T, e, h);
          break t;
        }
        k && k(i, f, u), i === "focusout" && (k = f._wrapperState) && k.controlled && f.type === "number" && sb(f, "number", f.value);
      }
      switch (k = u ? uh(u) : window, i) {
        case "focusin":
          (Z_(k) || k.contentEditable === "true") && (lh = k, yb = u, Tp = null);
          break;
        case "focusout":
          Tp = yb = lh = null;
          break;
        case "mousedown":
          vb = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          vb = !1, ix(d, e, h);
          break;
        case "selectionchange":
          if (TO) break;
        case "keydown":
        case "keyup":
          ix(d, e, h);
      }
      var P;
      if (ME) t: {
        switch (i) {
          case "compositionstart":
            var _ = "onCompositionStart";
            break t;
          case "compositionend":
            _ = "onCompositionEnd";
            break t;
          case "compositionupdate":
            _ = "onCompositionUpdate";
            break t;
        }
        _ = void 0;
      }
      else ah ? Ek(i, e) && (_ = "onCompositionEnd") : i === "keydown" && e.keyCode === 229 && (_ = "onCompositionStart");
      _ && (Sk && e.locale !== "ko" && (ah || _ !== "onCompositionStart" ? _ === "onCompositionEnd" && ah && (P = bk()) : (wl = h, kE = "value" in wl ? wl.value : wl.textContent, ah = !0)), k = w0(u, _), 0 < k.length && (_ = new Y_(_, i, null, e, h), d.push({ event: _, listeners: k }), P ? _.data = P : (P = _k(e), P !== null && (_.data = P)))), (P = mO ? yO(i, e) : vO(i, e)) && (u = w0(u, "onBeforeInput"), 0 < u.length && (h = new Y_("onBeforeInput", "beforeinput", null, e, h), d.push({ event: h, listeners: u }), h.data = P));
    }
    Fk(d, t);
  });
}
function qp(i, t, e) {
  return { instance: i, listener: t, currentTarget: e };
}
function w0(i, t) {
  for (var e = t + "Capture", n = []; i !== null; ) {
    var r = i, s = r.stateNode;
    r.tag === 5 && s !== null && (r = s, s = $p(i, e), s != null && n.unshift(qp(i, s, r)), s = $p(i, t), s != null && n.push(qp(i, s, r))), i = i.return;
  }
  return n;
}
function th(i) {
  if (i === null) return null;
  do
    i = i.return;
  while (i && i.tag !== 5);
  return i || null;
}
function ox(i, t, e, n, r) {
  for (var s = t._reactName, a = []; e !== null && e !== n; ) {
    var l = e, c = l.alternate, u = l.stateNode;
    if (c !== null && c === n) break;
    l.tag === 5 && u !== null && (l = u, r ? (c = $p(e, s), c != null && a.unshift(qp(e, c, l))) : r || (c = $p(e, s), c != null && a.push(qp(e, c, l)))), e = e.return;
  }
  a.length !== 0 && i.push({ event: t, listeners: a });
}
var DO = /\r\n?/g, OO = /\u0000|\uFFFD/g;
function ax(i) {
  return (typeof i == "string" ? i : "" + i).replace(DO, `
`).replace(OO, "");
}
function Hy(i, t, e) {
  if (t = ax(t), ax(i) !== t && e) throw Error(U(425));
}
function A0() {
}
var wb = null, Ab = null;
function bb(i, t) {
  return i === "textarea" || i === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var Sb = typeof setTimeout == "function" ? setTimeout : void 0, RO = typeof clearTimeout == "function" ? clearTimeout : void 0, lx = typeof Promise == "function" ? Promise : void 0, LO = typeof queueMicrotask == "function" ? queueMicrotask : typeof lx < "u" ? function(i) {
  return lx.resolve(null).then(i).catch(FO);
} : Sb;
function FO(i) {
  setTimeout(function() {
    throw i;
  });
}
function kA(i, t) {
  var e = t, n = 0;
  do {
    var r = e.nextSibling;
    if (i.removeChild(e), r && r.nodeType === 8) if (e = r.data, e === "/$") {
      if (n === 0) {
        i.removeChild(r), Gp(t);
        return;
      }
      n--;
    } else e !== "$" && e !== "$?" && e !== "$!" || n++;
    e = r;
  } while (e);
  Gp(t);
}
function xl(i) {
  for (; i != null; i = i.nextSibling) {
    var t = i.nodeType;
    if (t === 1 || t === 3) break;
    if (t === 8) {
      if (t = i.data, t === "$" || t === "$!" || t === "$?") break;
      if (t === "/$") return null;
    }
  }
  return i;
}
function cx(i) {
  i = i.previousSibling;
  for (var t = 0; i; ) {
    if (i.nodeType === 8) {
      var e = i.data;
      if (e === "$" || e === "$!" || e === "$?") {
        if (t === 0) return i;
        t--;
      } else e === "/$" && t++;
    }
    i = i.previousSibling;
  }
  return null;
}
var Ff = Math.random().toString(36).slice(2), Ns = "__reactFiber$" + Ff, Qp = "__reactProps$" + Ff, Qo = "__reactContainer$" + Ff, Eb = "__reactEvents$" + Ff, NO = "__reactListeners$" + Ff, BO = "__reactHandles$" + Ff;
function Zl(i) {
  var t = i[Ns];
  if (t) return t;
  for (var e = i.parentNode; e; ) {
    if (t = e[Qo] || e[Ns]) {
      if (e = t.alternate, t.child !== null || e !== null && e.child !== null) for (i = cx(i); i !== null; ) {
        if (e = i[Ns]) return e;
        i = cx(i);
      }
      return t;
    }
    i = e, e = i.parentNode;
  }
  return null;
}
function Cy(i) {
  return i = i[Ns] || i[Qo], !i || i.tag !== 5 && i.tag !== 6 && i.tag !== 13 && i.tag !== 3 ? null : i;
}
function uh(i) {
  if (i.tag === 5 || i.tag === 6) return i.stateNode;
  throw Error(U(33));
}
function Bw(i) {
  return i[Qp] || null;
}
var _b = [], hh = -1;
function Fl(i) {
  return { current: i };
}
function ae(i) {
  0 > hh || (i.current = _b[hh], _b[hh] = null, hh--);
}
function ne(i, t) {
  hh++, _b[hh] = i.current, i.current = t;
}
var Il = {}, On = Fl(Il), ui = Fl(!1), zu = Il;
function _f(i, t) {
  var e = i.type.contextTypes;
  if (!e) return Il;
  var n = i.stateNode;
  if (n && n.__reactInternalMemoizedUnmaskedChildContext === t) return n.__reactInternalMemoizedMaskedChildContext;
  var r = {}, s;
  for (s in e) r[s] = t[s];
  return n && (i = i.stateNode, i.__reactInternalMemoizedUnmaskedChildContext = t, i.__reactInternalMemoizedMaskedChildContext = r), r;
}
function hi(i) {
  return i = i.childContextTypes, i != null;
}
function b0() {
  ae(ui), ae(On);
}
function ux(i, t, e) {
  if (On.current !== Il) throw Error(U(168));
  ne(On, t), ne(ui, e);
}
function Bk(i, t, e) {
  var n = i.stateNode;
  if (t = t.childContextTypes, typeof n.getChildContext != "function") return e;
  n = n.getChildContext();
  for (var r in n) if (!(r in t)) throw Error(U(108, SD(i) || "Unknown", r));
  return _e({}, e, n);
}
function S0(i) {
  return i = (i = i.stateNode) && i.__reactInternalMemoizedMergedChildContext || Il, zu = On.current, ne(On, i), ne(ui, ui.current), !0;
}
function hx(i, t, e) {
  var n = i.stateNode;
  if (!n) throw Error(U(169));
  e ? (i = Bk(i, t, zu), n.__reactInternalMemoizedMergedChildContext = i, ae(ui), ae(On), ne(On, i)) : ae(ui), ne(ui, e);
}
var no = null, zw = !1, TA = !1;
function zk(i) {
  no === null ? no = [i] : no.push(i);
}
function zO(i) {
  zw = !0, zk(i);
}
function Nl() {
  if (!TA && no !== null) {
    TA = !0;
    var i = 0, t = $t;
    try {
      var e = no;
      for ($t = 1; i < e.length; i++) {
        var n = e[i];
        do
          n = n(!0);
        while (n !== null);
      }
      no = null, zw = !1;
    } catch (r) {
      throw no !== null && (no = no.slice(i + 1)), uk(EE, Nl), r;
    } finally {
      $t = t, TA = !1;
    }
  }
  return null;
}
var dh = [], fh = 0, E0 = null, _0 = 0, dr = [], fr = 0, ju = null, Vo = 1, Wo = "";
function Ul(i, t) {
  dh[fh++] = _0, dh[fh++] = E0, E0 = i, _0 = t;
}
function jk(i, t, e) {
  dr[fr++] = Vo, dr[fr++] = Wo, dr[fr++] = ju, ju = i;
  var n = Vo;
  i = Wo;
  var r = 32 - Kr(n) - 1;
  n &= ~(1 << r), e += 1;
  var s = 32 - Kr(t) + r;
  if (30 < s) {
    var a = r - r % 5;
    s = (n & (1 << a) - 1).toString(32), n >>= a, r -= a, Vo = 1 << 32 - Kr(t) + r | e << r | n, Wo = s + i;
  } else Vo = 1 << s | e << r | n, Wo = i;
}
function DE(i) {
  i.return !== null && (Ul(i, 1), jk(i, 1, 0));
}
function OE(i) {
  for (; i === E0; ) E0 = dh[--fh], dh[fh] = null, _0 = dh[--fh], dh[fh] = null;
  for (; i === ju; ) ju = dr[--fr], dr[fr] = null, Wo = dr[--fr], dr[fr] = null, Vo = dr[--fr], dr[fr] = null;
}
var Hi = null, Ui = null, pe = !1, Gr = null;
function Uk(i, t) {
  var e = gr(5, null, null, 0);
  e.elementType = "DELETED", e.stateNode = t, e.return = i, t = i.deletions, t === null ? (i.deletions = [e], i.flags |= 16) : t.push(e);
}
function dx(i, t) {
  switch (i.tag) {
    case 5:
      var e = i.type;
      return t = t.nodeType !== 1 || e.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (i.stateNode = t, Hi = i, Ui = xl(t.firstChild), !0) : !1;
    case 6:
      return t = i.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (i.stateNode = t, Hi = i, Ui = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (e = ju !== null ? { id: Vo, overflow: Wo } : null, i.memoizedState = { dehydrated: t, treeContext: e, retryLane: 1073741824 }, e = gr(18, null, null, 0), e.stateNode = t, e.return = i, i.child = e, Hi = i, Ui = null, !0) : !1;
    default:
      return !1;
  }
}
function xb(i) {
  return (i.mode & 1) !== 0 && (i.flags & 128) === 0;
}
function Cb(i) {
  if (pe) {
    var t = Ui;
    if (t) {
      var e = t;
      if (!dx(i, t)) {
        if (xb(i)) throw Error(U(418));
        t = xl(e.nextSibling);
        var n = Hi;
        t && dx(i, t) ? Uk(n, e) : (i.flags = i.flags & -4097 | 2, pe = !1, Hi = i);
      }
    } else {
      if (xb(i)) throw Error(U(418));
      i.flags = i.flags & -4097 | 2, pe = !1, Hi = i;
    }
  }
}
function fx(i) {
  for (i = i.return; i !== null && i.tag !== 5 && i.tag !== 3 && i.tag !== 13; ) i = i.return;
  Hi = i;
}
function $y(i) {
  if (i !== Hi) return !1;
  if (!pe) return fx(i), pe = !0, !1;
  var t;
  if ((t = i.tag !== 3) && !(t = i.tag !== 5) && (t = i.type, t = t !== "head" && t !== "body" && !bb(i.type, i.memoizedProps)), t && (t = Ui)) {
    if (xb(i)) throw Hk(), Error(U(418));
    for (; t; ) Uk(i, t), t = xl(t.nextSibling);
  }
  if (fx(i), i.tag === 13) {
    if (i = i.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(U(317));
    t: {
      for (i = i.nextSibling, t = 0; i; ) {
        if (i.nodeType === 8) {
          var e = i.data;
          if (e === "/$") {
            if (t === 0) {
              Ui = xl(i.nextSibling);
              break t;
            }
            t--;
          } else e !== "$" && e !== "$!" && e !== "$?" || t++;
        }
        i = i.nextSibling;
      }
      Ui = null;
    }
  } else Ui = Hi ? xl(i.stateNode.nextSibling) : null;
  return !0;
}
function Hk() {
  for (var i = Ui; i; ) i = xl(i.nextSibling);
}
function xf() {
  Ui = Hi = null, pe = !1;
}
function RE(i) {
  Gr === null ? Gr = [i] : Gr.push(i);
}
var jO = na.ReactCurrentBatchConfig;
function Wf(i, t, e) {
  if (i = e.ref, i !== null && typeof i != "function" && typeof i != "object") {
    if (e._owner) {
      if (e = e._owner, e) {
        if (e.tag !== 1) throw Error(U(309));
        var n = e.stateNode;
      }
      if (!n) throw Error(U(147, i));
      var r = n, s = "" + i;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === s ? t.ref : (t = function(a) {
        var l = r.refs;
        a === null ? delete l[s] : l[s] = a;
      }, t._stringRef = s, t);
    }
    if (typeof i != "string") throw Error(U(284));
    if (!e._owner) throw Error(U(290, i));
  }
  return i;
}
function Vy(i, t) {
  throw i = Object.prototype.toString.call(t), Error(U(31, i === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : i));
}
function px(i) {
  var t = i._init;
  return t(i._payload);
}
function $k(i) {
  function t(w, A) {
    if (i) {
      var S = w.deletions;
      S === null ? (w.deletions = [A], w.flags |= 16) : S.push(A);
    }
  }
  function e(w, A) {
    if (!i) return null;
    for (; A !== null; ) t(w, A), A = A.sibling;
    return null;
  }
  function n(w, A) {
    for (w = /* @__PURE__ */ new Map(); A !== null; ) A.key !== null ? w.set(A.key, A) : w.set(A.index, A), A = A.sibling;
    return w;
  }
  function r(w, A) {
    return w = Pl(w, A), w.index = 0, w.sibling = null, w;
  }
  function s(w, A, S) {
    return w.index = S, i ? (S = w.alternate, S !== null ? (S = S.index, S < A ? (w.flags |= 2, A) : S) : (w.flags |= 2, A)) : (w.flags |= 1048576, A);
  }
  function a(w) {
    return i && w.alternate === null && (w.flags |= 2), w;
  }
  function l(w, A, S, x) {
    return A === null || A.tag !== 6 ? (A = LA(S, w.mode, x), A.return = w, A) : (A = r(A, S), A.return = w, A);
  }
  function c(w, A, S, x) {
    var T = S.type;
    return T === oh ? h(w, A, S.props.children, x, S.key) : A !== null && (A.elementType === T || typeof T == "object" && T !== null && T.$$typeof === aa && px(T) === A.type) ? (x = r(A, S.props), x.ref = Wf(w, A, S), x.return = w, x) : (x = mv(S.type, S.key, S.props, null, w.mode, x), x.ref = Wf(w, A, S), x.return = w, x);
  }
  function u(w, A, S, x) {
    return A === null || A.tag !== 4 || A.stateNode.containerInfo !== S.containerInfo || A.stateNode.implementation !== S.implementation ? (A = FA(S, w.mode, x), A.return = w, A) : (A = r(A, S.children || []), A.return = w, A);
  }
  function h(w, A, S, x, T) {
    return A === null || A.tag !== 7 ? (A = Bu(S, w.mode, x, T), A.return = w, A) : (A = r(A, S), A.return = w, A);
  }
  function d(w, A, S) {
    if (typeof A == "string" && A !== "" || typeof A == "number") return A = LA("" + A, w.mode, S), A.return = w, A;
    if (typeof A == "object" && A !== null) {
      switch (A.$$typeof) {
        case Oy:
          return S = mv(A.type, A.key, A.props, null, w.mode, S), S.ref = Wf(w, null, A), S.return = w, S;
        case sh:
          return A = FA(A, w.mode, S), A.return = w, A;
        case aa:
          var x = A._init;
          return d(w, x(A._payload), S);
      }
      if (Zf(A) || jf(A)) return A = Bu(A, w.mode, S, null), A.return = w, A;
      Vy(w, A);
    }
    return null;
  }
  function f(w, A, S, x) {
    var T = A !== null ? A.key : null;
    if (typeof S == "string" && S !== "" || typeof S == "number") return T !== null ? null : l(w, A, "" + S, x);
    if (typeof S == "object" && S !== null) {
      switch (S.$$typeof) {
        case Oy:
          return S.key === T ? c(w, A, S, x) : null;
        case sh:
          return S.key === T ? u(w, A, S, x) : null;
        case aa:
          return T = S._init, f(
            w,
            A,
            T(S._payload),
            x
          );
      }
      if (Zf(S) || jf(S)) return T !== null ? null : h(w, A, S, x, null);
      Vy(w, S);
    }
    return null;
  }
  function g(w, A, S, x, T) {
    if (typeof x == "string" && x !== "" || typeof x == "number") return w = w.get(S) || null, l(A, w, "" + x, T);
    if (typeof x == "object" && x !== null) {
      switch (x.$$typeof) {
        case Oy:
          return w = w.get(x.key === null ? S : x.key) || null, c(A, w, x, T);
        case sh:
          return w = w.get(x.key === null ? S : x.key) || null, u(A, w, x, T);
        case aa:
          var k = x._init;
          return g(w, A, S, k(x._payload), T);
      }
      if (Zf(x) || jf(x)) return w = w.get(S) || null, h(A, w, x, T, null);
      Vy(A, x);
    }
    return null;
  }
  function v(w, A, S, x) {
    for (var T = null, k = null, P = A, _ = A = 0, C = null; P !== null && _ < S.length; _++) {
      P.index > _ ? (C = P, P = null) : C = P.sibling;
      var M = f(w, P, S[_], x);
      if (M === null) {
        P === null && (P = C);
        break;
      }
      i && P && M.alternate === null && t(w, P), A = s(M, A, _), k === null ? T = M : k.sibling = M, k = M, P = C;
    }
    if (_ === S.length) return e(w, P), pe && Ul(w, _), T;
    if (P === null) {
      for (; _ < S.length; _++) P = d(w, S[_], x), P !== null && (A = s(P, A, _), k === null ? T = P : k.sibling = P, k = P);
      return pe && Ul(w, _), T;
    }
    for (P = n(w, P); _ < S.length; _++) C = g(P, w, _, S[_], x), C !== null && (i && C.alternate !== null && P.delete(C.key === null ? _ : C.key), A = s(C, A, _), k === null ? T = C : k.sibling = C, k = C);
    return i && P.forEach(function(R) {
      return t(w, R);
    }), pe && Ul(w, _), T;
  }
  function b(w, A, S, x) {
    var T = jf(S);
    if (typeof T != "function") throw Error(U(150));
    if (S = T.call(S), S == null) throw Error(U(151));
    for (var k = T = null, P = A, _ = A = 0, C = null, M = S.next(); P !== null && !M.done; _++, M = S.next()) {
      P.index > _ ? (C = P, P = null) : C = P.sibling;
      var R = f(w, P, M.value, x);
      if (R === null) {
        P === null && (P = C);
        break;
      }
      i && P && R.alternate === null && t(w, P), A = s(R, A, _), k === null ? T = R : k.sibling = R, k = R, P = C;
    }
    if (M.done) return e(
      w,
      P
    ), pe && Ul(w, _), T;
    if (P === null) {
      for (; !M.done; _++, M = S.next()) M = d(w, M.value, x), M !== null && (A = s(M, A, _), k === null ? T = M : k.sibling = M, k = M);
      return pe && Ul(w, _), T;
    }
    for (P = n(w, P); !M.done; _++, M = S.next()) M = g(P, w, _, M.value, x), M !== null && (i && M.alternate !== null && P.delete(M.key === null ? _ : M.key), A = s(M, A, _), k === null ? T = M : k.sibling = M, k = M);
    return i && P.forEach(function(N) {
      return t(w, N);
    }), pe && Ul(w, _), T;
  }
  function E(w, A, S, x) {
    if (typeof S == "object" && S !== null && S.type === oh && S.key === null && (S = S.props.children), typeof S == "object" && S !== null) {
      switch (S.$$typeof) {
        case Oy:
          t: {
            for (var T = S.key, k = A; k !== null; ) {
              if (k.key === T) {
                if (T = S.type, T === oh) {
                  if (k.tag === 7) {
                    e(w, k.sibling), A = r(k, S.props.children), A.return = w, w = A;
                    break t;
                  }
                } else if (k.elementType === T || typeof T == "object" && T !== null && T.$$typeof === aa && px(T) === k.type) {
                  e(w, k.sibling), A = r(k, S.props), A.ref = Wf(w, k, S), A.return = w, w = A;
                  break t;
                }
                e(w, k);
                break;
              } else t(w, k);
              k = k.sibling;
            }
            S.type === oh ? (A = Bu(S.props.children, w.mode, x, S.key), A.return = w, w = A) : (x = mv(S.type, S.key, S.props, null, w.mode, x), x.ref = Wf(w, A, S), x.return = w, w = x);
          }
          return a(w);
        case sh:
          t: {
            for (k = S.key; A !== null; ) {
              if (A.key === k) if (A.tag === 4 && A.stateNode.containerInfo === S.containerInfo && A.stateNode.implementation === S.implementation) {
                e(w, A.sibling), A = r(A, S.children || []), A.return = w, w = A;
                break t;
              } else {
                e(w, A);
                break;
              }
              else t(w, A);
              A = A.sibling;
            }
            A = FA(S, w.mode, x), A.return = w, w = A;
          }
          return a(w);
        case aa:
          return k = S._init, E(w, A, k(S._payload), x);
      }
      if (Zf(S)) return v(w, A, S, x);
      if (jf(S)) return b(w, A, S, x);
      Vy(w, S);
    }
    return typeof S == "string" && S !== "" || typeof S == "number" ? (S = "" + S, A !== null && A.tag === 6 ? (e(w, A.sibling), A = r(A, S), A.return = w, w = A) : (e(w, A), A = LA(S, w.mode, x), A.return = w, w = A), a(w)) : e(w, A);
  }
  return E;
}
var Cf = $k(!0), Vk = $k(!1), x0 = Fl(null), C0 = null, ph = null, LE = null;
function FE() {
  LE = ph = C0 = null;
}
function NE(i) {
  var t = x0.current;
  ae(x0), i._currentValue = t;
}
function kb(i, t, e) {
  for (; i !== null; ) {
    var n = i.alternate;
    if ((i.childLanes & t) !== t ? (i.childLanes |= t, n !== null && (n.childLanes |= t)) : n !== null && (n.childLanes & t) !== t && (n.childLanes |= t), i === e) break;
    i = i.return;
  }
}
function Ch(i, t) {
  C0 = i, LE = ph = null, i = i.dependencies, i !== null && i.firstContext !== null && (i.lanes & t && (ci = !0), i.firstContext = null);
}
function wr(i) {
  var t = i._currentValue;
  if (LE !== i) if (i = { context: i, memoizedValue: t, next: null }, ph === null) {
    if (C0 === null) throw Error(U(308));
    ph = i, C0.dependencies = { lanes: 0, firstContext: i };
  } else ph = ph.next = i;
  return t;
}
var Jl = null;
function BE(i) {
  Jl === null ? Jl = [i] : Jl.push(i);
}
function Wk(i, t, e, n) {
  var r = t.interleaved;
  return r === null ? (e.next = e, BE(t)) : (e.next = r.next, r.next = e), t.interleaved = e, Zo(i, n);
}
function Zo(i, t) {
  i.lanes |= t;
  var e = i.alternate;
  for (e !== null && (e.lanes |= t), e = i, i = i.return; i !== null; ) i.childLanes |= t, e = i.alternate, e !== null && (e.childLanes |= t), e = i, i = i.return;
  return e.tag === 3 ? e.stateNode : null;
}
var la = !1;
function zE(i) {
  i.updateQueue = { baseState: i.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function Gk(i, t) {
  i = i.updateQueue, t.updateQueue === i && (t.updateQueue = { baseState: i.baseState, firstBaseUpdate: i.firstBaseUpdate, lastBaseUpdate: i.lastBaseUpdate, shared: i.shared, effects: i.effects });
}
function Xo(i, t) {
  return { eventTime: i, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function Cl(i, t, e) {
  var n = i.updateQueue;
  if (n === null) return null;
  if (n = n.shared, Mt & 2) {
    var r = n.pending;
    return r === null ? t.next = t : (t.next = r.next, r.next = t), n.pending = t, Zo(i, e);
  }
  return r = n.interleaved, r === null ? (t.next = t, BE(n)) : (t.next = r.next, r.next = t), n.interleaved = t, Zo(i, e);
}
function uv(i, t, e) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (e & 4194240) !== 0)) {
    var n = t.lanes;
    n &= i.pendingLanes, e |= n, t.lanes = e, _E(i, e);
  }
}
function gx(i, t) {
  var e = i.updateQueue, n = i.alternate;
  if (n !== null && (n = n.updateQueue, e === n)) {
    var r = null, s = null;
    if (e = e.firstBaseUpdate, e !== null) {
      do {
        var a = { eventTime: e.eventTime, lane: e.lane, tag: e.tag, payload: e.payload, callback: e.callback, next: null };
        s === null ? r = s = a : s = s.next = a, e = e.next;
      } while (e !== null);
      s === null ? r = s = t : s = s.next = t;
    } else r = s = t;
    e = { baseState: n.baseState, firstBaseUpdate: r, lastBaseUpdate: s, shared: n.shared, effects: n.effects }, i.updateQueue = e;
    return;
  }
  i = e.lastBaseUpdate, i === null ? e.firstBaseUpdate = t : i.next = t, e.lastBaseUpdate = t;
}
function k0(i, t, e, n) {
  var r = i.updateQueue;
  la = !1;
  var s = r.firstBaseUpdate, a = r.lastBaseUpdate, l = r.shared.pending;
  if (l !== null) {
    r.shared.pending = null;
    var c = l, u = c.next;
    c.next = null, a === null ? s = u : a.next = u, a = c;
    var h = i.alternate;
    h !== null && (h = h.updateQueue, l = h.lastBaseUpdate, l !== a && (l === null ? h.firstBaseUpdate = u : l.next = u, h.lastBaseUpdate = c));
  }
  if (s !== null) {
    var d = r.baseState;
    a = 0, h = u = c = null, l = s;
    do {
      var f = l.lane, g = l.eventTime;
      if ((n & f) === f) {
        h !== null && (h = h.next = {
          eventTime: g,
          lane: 0,
          tag: l.tag,
          payload: l.payload,
          callback: l.callback,
          next: null
        });
        t: {
          var v = i, b = l;
          switch (f = t, g = e, b.tag) {
            case 1:
              if (v = b.payload, typeof v == "function") {
                d = v.call(g, d, f);
                break t;
              }
              d = v;
              break t;
            case 3:
              v.flags = v.flags & -65537 | 128;
            case 0:
              if (v = b.payload, f = typeof v == "function" ? v.call(g, d, f) : v, f == null) break t;
              d = _e({}, d, f);
              break t;
            case 2:
              la = !0;
          }
        }
        l.callback !== null && l.lane !== 0 && (i.flags |= 64, f = r.effects, f === null ? r.effects = [l] : f.push(l));
      } else g = { eventTime: g, lane: f, tag: l.tag, payload: l.payload, callback: l.callback, next: null }, h === null ? (u = h = g, c = d) : h = h.next = g, a |= f;
      if (l = l.next, l === null) {
        if (l = r.shared.pending, l === null) break;
        f = l, l = f.next, f.next = null, r.lastBaseUpdate = f, r.shared.pending = null;
      }
    } while (!0);
    if (h === null && (c = d), r.baseState = c, r.firstBaseUpdate = u, r.lastBaseUpdate = h, t = r.shared.interleaved, t !== null) {
      r = t;
      do
        a |= r.lane, r = r.next;
      while (r !== t);
    } else s === null && (r.shared.lanes = 0);
    Hu |= a, i.lanes = a, i.memoizedState = d;
  }
}
function mx(i, t, e) {
  if (i = t.effects, t.effects = null, i !== null) for (t = 0; t < i.length; t++) {
    var n = i[t], r = n.callback;
    if (r !== null) {
      if (n.callback = null, n = e, typeof r != "function") throw Error(U(191, r));
      r.call(n);
    }
  }
}
var ky = {}, Hs = Fl(ky), Zp = Fl(ky), Jp = Fl(ky);
function tc(i) {
  if (i === ky) throw Error(U(174));
  return i;
}
function jE(i, t) {
  switch (ne(Jp, t), ne(Zp, i), ne(Hs, ky), i = t.nodeType, i) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : ab(null, "");
      break;
    default:
      i = i === 8 ? t.parentNode : t, t = i.namespaceURI || null, i = i.tagName, t = ab(t, i);
  }
  ae(Hs), ne(Hs, t);
}
function kf() {
  ae(Hs), ae(Zp), ae(Jp);
}
function Xk(i) {
  tc(Jp.current);
  var t = tc(Hs.current), e = ab(t, i.type);
  t !== e && (ne(Zp, i), ne(Hs, e));
}
function UE(i) {
  Zp.current === i && (ae(Hs), ae(Zp));
}
var Se = Fl(0);
function T0(i) {
  for (var t = i; t !== null; ) {
    if (t.tag === 13) {
      var e = t.memoizedState;
      if (e !== null && (e = e.dehydrated, e === null || e.data === "$?" || e.data === "$!")) return t;
    } else if (t.tag === 19 && t.memoizedProps.revealOrder !== void 0) {
      if (t.flags & 128) return t;
    } else if (t.child !== null) {
      t.child.return = t, t = t.child;
      continue;
    }
    if (t === i) break;
    for (; t.sibling === null; ) {
      if (t.return === null || t.return === i) return null;
      t = t.return;
    }
    t.sibling.return = t.return, t = t.sibling;
  }
  return null;
}
var PA = [];
function HE() {
  for (var i = 0; i < PA.length; i++) PA[i]._workInProgressVersionPrimary = null;
  PA.length = 0;
}
var hv = na.ReactCurrentDispatcher, MA = na.ReactCurrentBatchConfig, Uu = 0, Ee = null, We = null, nn = null, P0 = !1, Pp = !1, tg = 0, UO = 0;
function An() {
  throw Error(U(321));
}
function $E(i, t) {
  if (t === null) return !1;
  for (var e = 0; e < t.length && e < i.length; e++) if (!Qr(i[e], t[e])) return !1;
  return !0;
}
function VE(i, t, e, n, r, s) {
  if (Uu = s, Ee = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, hv.current = i === null || i.memoizedState === null ? WO : GO, i = e(n, r), Pp) {
    s = 0;
    do {
      if (Pp = !1, tg = 0, 25 <= s) throw Error(U(301));
      s += 1, nn = We = null, t.updateQueue = null, hv.current = XO, i = e(n, r);
    } while (Pp);
  }
  if (hv.current = M0, t = We !== null && We.next !== null, Uu = 0, nn = We = Ee = null, P0 = !1, t) throw Error(U(300));
  return i;
}
function WE() {
  var i = tg !== 0;
  return tg = 0, i;
}
function ss() {
  var i = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return nn === null ? Ee.memoizedState = nn = i : nn = nn.next = i, nn;
}
function Ar() {
  if (We === null) {
    var i = Ee.alternate;
    i = i !== null ? i.memoizedState : null;
  } else i = We.next;
  var t = nn === null ? Ee.memoizedState : nn.next;
  if (t !== null) nn = t, We = i;
  else {
    if (i === null) throw Error(U(310));
    We = i, i = { memoizedState: We.memoizedState, baseState: We.baseState, baseQueue: We.baseQueue, queue: We.queue, next: null }, nn === null ? Ee.memoizedState = nn = i : nn = nn.next = i;
  }
  return nn;
}
function eg(i, t) {
  return typeof t == "function" ? t(i) : t;
}
function IA(i) {
  var t = Ar(), e = t.queue;
  if (e === null) throw Error(U(311));
  e.lastRenderedReducer = i;
  var n = We, r = n.baseQueue, s = e.pending;
  if (s !== null) {
    if (r !== null) {
      var a = r.next;
      r.next = s.next, s.next = a;
    }
    n.baseQueue = r = s, e.pending = null;
  }
  if (r !== null) {
    s = r.next, n = n.baseState;
    var l = a = null, c = null, u = s;
    do {
      var h = u.lane;
      if ((Uu & h) === h) c !== null && (c = c.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), n = u.hasEagerState ? u.eagerState : i(n, u.action);
      else {
        var d = {
          lane: h,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        c === null ? (l = c = d, a = n) : c = c.next = d, Ee.lanes |= h, Hu |= h;
      }
      u = u.next;
    } while (u !== null && u !== s);
    c === null ? a = n : c.next = l, Qr(n, t.memoizedState) || (ci = !0), t.memoizedState = n, t.baseState = a, t.baseQueue = c, e.lastRenderedState = n;
  }
  if (i = e.interleaved, i !== null) {
    r = i;
    do
      s = r.lane, Ee.lanes |= s, Hu |= s, r = r.next;
    while (r !== i);
  } else r === null && (e.lanes = 0);
  return [t.memoizedState, e.dispatch];
}
function DA(i) {
  var t = Ar(), e = t.queue;
  if (e === null) throw Error(U(311));
  e.lastRenderedReducer = i;
  var n = e.dispatch, r = e.pending, s = t.memoizedState;
  if (r !== null) {
    e.pending = null;
    var a = r = r.next;
    do
      s = i(s, a.action), a = a.next;
    while (a !== r);
    Qr(s, t.memoizedState) || (ci = !0), t.memoizedState = s, t.baseQueue === null && (t.baseState = s), e.lastRenderedState = s;
  }
  return [s, n];
}
function Yk() {
}
function Kk(i, t) {
  var e = Ee, n = Ar(), r = t(), s = !Qr(n.memoizedState, r);
  if (s && (n.memoizedState = r, ci = !0), n = n.queue, GE(Zk.bind(null, e, n, i), [i]), n.getSnapshot !== t || s || nn !== null && nn.memoizedState.tag & 1) {
    if (e.flags |= 2048, ng(9, Qk.bind(null, e, n, r, t), void 0, null), rn === null) throw Error(U(349));
    Uu & 30 || qk(e, t, r);
  }
  return r;
}
function qk(i, t, e) {
  i.flags |= 16384, i = { getSnapshot: t, value: e }, t = Ee.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Ee.updateQueue = t, t.stores = [i]) : (e = t.stores, e === null ? t.stores = [i] : e.push(i));
}
function Qk(i, t, e, n) {
  t.value = e, t.getSnapshot = n, Jk(t) && tT(i);
}
function Zk(i, t, e) {
  return e(function() {
    Jk(t) && tT(i);
  });
}
function Jk(i) {
  var t = i.getSnapshot;
  i = i.value;
  try {
    var e = t();
    return !Qr(i, e);
  } catch {
    return !0;
  }
}
function tT(i) {
  var t = Zo(i, 1);
  t !== null && qr(t, i, 1, -1);
}
function yx(i) {
  var t = ss();
  return typeof i == "function" && (i = i()), t.memoizedState = t.baseState = i, i = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: eg, lastRenderedState: i }, t.queue = i, i = i.dispatch = VO.bind(null, Ee, i), [t.memoizedState, i];
}
function ng(i, t, e, n) {
  return i = { tag: i, create: t, destroy: e, deps: n, next: null }, t = Ee.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, Ee.updateQueue = t, t.lastEffect = i.next = i) : (e = t.lastEffect, e === null ? t.lastEffect = i.next = i : (n = e.next, e.next = i, i.next = n, t.lastEffect = i)), i;
}
function eT() {
  return Ar().memoizedState;
}
function dv(i, t, e, n) {
  var r = ss();
  Ee.flags |= i, r.memoizedState = ng(1 | t, e, void 0, n === void 0 ? null : n);
}
function jw(i, t, e, n) {
  var r = Ar();
  n = n === void 0 ? null : n;
  var s = void 0;
  if (We !== null) {
    var a = We.memoizedState;
    if (s = a.destroy, n !== null && $E(n, a.deps)) {
      r.memoizedState = ng(t, e, s, n);
      return;
    }
  }
  Ee.flags |= i, r.memoizedState = ng(1 | t, e, s, n);
}
function vx(i, t) {
  return dv(8390656, 8, i, t);
}
function GE(i, t) {
  return jw(2048, 8, i, t);
}
function nT(i, t) {
  return jw(4, 2, i, t);
}
function iT(i, t) {
  return jw(4, 4, i, t);
}
function rT(i, t) {
  if (typeof t == "function") return i = i(), t(i), function() {
    t(null);
  };
  if (t != null) return i = i(), t.current = i, function() {
    t.current = null;
  };
}
function sT(i, t, e) {
  return e = e != null ? e.concat([i]) : null, jw(4, 4, rT.bind(null, t, i), e);
}
function XE() {
}
function oT(i, t) {
  var e = Ar();
  t = t === void 0 ? null : t;
  var n = e.memoizedState;
  return n !== null && t !== null && $E(t, n[1]) ? n[0] : (e.memoizedState = [i, t], i);
}
function aT(i, t) {
  var e = Ar();
  t = t === void 0 ? null : t;
  var n = e.memoizedState;
  return n !== null && t !== null && $E(t, n[1]) ? n[0] : (i = i(), e.memoizedState = [i, t], i);
}
function lT(i, t, e) {
  return Uu & 21 ? (Qr(e, t) || (e = fk(), Ee.lanes |= e, Hu |= e, i.baseState = !0), t) : (i.baseState && (i.baseState = !1, ci = !0), i.memoizedState = e);
}
function HO(i, t) {
  var e = $t;
  $t = e !== 0 && 4 > e ? e : 4, i(!0);
  var n = MA.transition;
  MA.transition = {};
  try {
    i(!1), t();
  } finally {
    $t = e, MA.transition = n;
  }
}
function cT() {
  return Ar().memoizedState;
}
function $O(i, t, e) {
  var n = Tl(i);
  if (e = { lane: n, action: e, hasEagerState: !1, eagerState: null, next: null }, uT(i)) hT(t, e);
  else if (e = Wk(i, t, e, n), e !== null) {
    var r = Gn();
    qr(e, i, n, r), dT(e, t, n);
  }
}
function VO(i, t, e) {
  var n = Tl(i), r = { lane: n, action: e, hasEagerState: !1, eagerState: null, next: null };
  if (uT(i)) hT(t, r);
  else {
    var s = i.alternate;
    if (i.lanes === 0 && (s === null || s.lanes === 0) && (s = t.lastRenderedReducer, s !== null)) try {
      var a = t.lastRenderedState, l = s(a, e);
      if (r.hasEagerState = !0, r.eagerState = l, Qr(l, a)) {
        var c = t.interleaved;
        c === null ? (r.next = r, BE(t)) : (r.next = c.next, c.next = r), t.interleaved = r;
        return;
      }
    } catch {
    } finally {
    }
    e = Wk(i, t, r, n), e !== null && (r = Gn(), qr(e, i, n, r), dT(e, t, n));
  }
}
function uT(i) {
  var t = i.alternate;
  return i === Ee || t !== null && t === Ee;
}
function hT(i, t) {
  Pp = P0 = !0;
  var e = i.pending;
  e === null ? t.next = t : (t.next = e.next, e.next = t), i.pending = t;
}
function dT(i, t, e) {
  if (e & 4194240) {
    var n = t.lanes;
    n &= i.pendingLanes, e |= n, t.lanes = e, _E(i, e);
  }
}
var M0 = { readContext: wr, useCallback: An, useContext: An, useEffect: An, useImperativeHandle: An, useInsertionEffect: An, useLayoutEffect: An, useMemo: An, useReducer: An, useRef: An, useState: An, useDebugValue: An, useDeferredValue: An, useTransition: An, useMutableSource: An, useSyncExternalStore: An, useId: An, unstable_isNewReconciler: !1 }, WO = { readContext: wr, useCallback: function(i, t) {
  return ss().memoizedState = [i, t === void 0 ? null : t], i;
}, useContext: wr, useEffect: vx, useImperativeHandle: function(i, t, e) {
  return e = e != null ? e.concat([i]) : null, dv(
    4194308,
    4,
    rT.bind(null, t, i),
    e
  );
}, useLayoutEffect: function(i, t) {
  return dv(4194308, 4, i, t);
}, useInsertionEffect: function(i, t) {
  return dv(4, 2, i, t);
}, useMemo: function(i, t) {
  var e = ss();
  return t = t === void 0 ? null : t, i = i(), e.memoizedState = [i, t], i;
}, useReducer: function(i, t, e) {
  var n = ss();
  return t = e !== void 0 ? e(t) : t, n.memoizedState = n.baseState = t, i = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: i, lastRenderedState: t }, n.queue = i, i = i.dispatch = $O.bind(null, Ee, i), [n.memoizedState, i];
}, useRef: function(i) {
  var t = ss();
  return i = { current: i }, t.memoizedState = i;
}, useState: yx, useDebugValue: XE, useDeferredValue: function(i) {
  return ss().memoizedState = i;
}, useTransition: function() {
  var i = yx(!1), t = i[0];
  return i = HO.bind(null, i[1]), ss().memoizedState = i, [t, i];
}, useMutableSource: function() {
}, useSyncExternalStore: function(i, t, e) {
  var n = Ee, r = ss();
  if (pe) {
    if (e === void 0) throw Error(U(407));
    e = e();
  } else {
    if (e = t(), rn === null) throw Error(U(349));
    Uu & 30 || qk(n, t, e);
  }
  r.memoizedState = e;
  var s = { value: e, getSnapshot: t };
  return r.queue = s, vx(Zk.bind(
    null,
    n,
    s,
    i
  ), [i]), n.flags |= 2048, ng(9, Qk.bind(null, n, s, e, t), void 0, null), e;
}, useId: function() {
  var i = ss(), t = rn.identifierPrefix;
  if (pe) {
    var e = Wo, n = Vo;
    e = (n & ~(1 << 32 - Kr(n) - 1)).toString(32) + e, t = ":" + t + "R" + e, e = tg++, 0 < e && (t += "H" + e.toString(32)), t += ":";
  } else e = UO++, t = ":" + t + "r" + e.toString(32) + ":";
  return i.memoizedState = t;
}, unstable_isNewReconciler: !1 }, GO = {
  readContext: wr,
  useCallback: oT,
  useContext: wr,
  useEffect: GE,
  useImperativeHandle: sT,
  useInsertionEffect: nT,
  useLayoutEffect: iT,
  useMemo: aT,
  useReducer: IA,
  useRef: eT,
  useState: function() {
    return IA(eg);
  },
  useDebugValue: XE,
  useDeferredValue: function(i) {
    var t = Ar();
    return lT(t, We.memoizedState, i);
  },
  useTransition: function() {
    var i = IA(eg)[0], t = Ar().memoizedState;
    return [i, t];
  },
  useMutableSource: Yk,
  useSyncExternalStore: Kk,
  useId: cT,
  unstable_isNewReconciler: !1
}, XO = { readContext: wr, useCallback: oT, useContext: wr, useEffect: GE, useImperativeHandle: sT, useInsertionEffect: nT, useLayoutEffect: iT, useMemo: aT, useReducer: DA, useRef: eT, useState: function() {
  return DA(eg);
}, useDebugValue: XE, useDeferredValue: function(i) {
  var t = Ar();
  return We === null ? t.memoizedState = i : lT(t, We.memoizedState, i);
}, useTransition: function() {
  var i = DA(eg)[0], t = Ar().memoizedState;
  return [i, t];
}, useMutableSource: Yk, useSyncExternalStore: Kk, useId: cT, unstable_isNewReconciler: !1 };
function Cr(i, t) {
  if (i && i.defaultProps) {
    t = _e({}, t), i = i.defaultProps;
    for (var e in i) t[e] === void 0 && (t[e] = i[e]);
    return t;
  }
  return t;
}
function Tb(i, t, e, n) {
  t = i.memoizedState, e = e(n, t), e = e == null ? t : _e({}, t, e), i.memoizedState = e, i.lanes === 0 && (i.updateQueue.baseState = e);
}
var Uw = { isMounted: function(i) {
  return (i = i._reactInternals) ? qu(i) === i : !1;
}, enqueueSetState: function(i, t, e) {
  i = i._reactInternals;
  var n = Gn(), r = Tl(i), s = Xo(n, r);
  s.payload = t, e != null && (s.callback = e), t = Cl(i, s, r), t !== null && (qr(t, i, r, n), uv(t, i, r));
}, enqueueReplaceState: function(i, t, e) {
  i = i._reactInternals;
  var n = Gn(), r = Tl(i), s = Xo(n, r);
  s.tag = 1, s.payload = t, e != null && (s.callback = e), t = Cl(i, s, r), t !== null && (qr(t, i, r, n), uv(t, i, r));
}, enqueueForceUpdate: function(i, t) {
  i = i._reactInternals;
  var e = Gn(), n = Tl(i), r = Xo(e, n);
  r.tag = 2, t != null && (r.callback = t), t = Cl(i, r, n), t !== null && (qr(t, i, n, e), uv(t, i, n));
} };
function wx(i, t, e, n, r, s, a) {
  return i = i.stateNode, typeof i.shouldComponentUpdate == "function" ? i.shouldComponentUpdate(n, s, a) : t.prototype && t.prototype.isPureReactComponent ? !Yp(e, n) || !Yp(r, s) : !0;
}
function fT(i, t, e) {
  var n = !1, r = Il, s = t.contextType;
  return typeof s == "object" && s !== null ? s = wr(s) : (r = hi(t) ? zu : On.current, n = t.contextTypes, s = (n = n != null) ? _f(i, r) : Il), t = new t(e, s), i.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = Uw, i.stateNode = t, t._reactInternals = i, n && (i = i.stateNode, i.__reactInternalMemoizedUnmaskedChildContext = r, i.__reactInternalMemoizedMaskedChildContext = s), t;
}
function Ax(i, t, e, n) {
  i = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(e, n), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(e, n), t.state !== i && Uw.enqueueReplaceState(t, t.state, null);
}
function Pb(i, t, e, n) {
  var r = i.stateNode;
  r.props = e, r.state = i.memoizedState, r.refs = {}, zE(i);
  var s = t.contextType;
  typeof s == "object" && s !== null ? r.context = wr(s) : (s = hi(t) ? zu : On.current, r.context = _f(i, s)), r.state = i.memoizedState, s = t.getDerivedStateFromProps, typeof s == "function" && (Tb(i, t, s, e), r.state = i.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof r.getSnapshotBeforeUpdate == "function" || typeof r.UNSAFE_componentWillMount != "function" && typeof r.componentWillMount != "function" || (t = r.state, typeof r.componentWillMount == "function" && r.componentWillMount(), typeof r.UNSAFE_componentWillMount == "function" && r.UNSAFE_componentWillMount(), t !== r.state && Uw.enqueueReplaceState(r, r.state, null), k0(i, e, r, n), r.state = i.memoizedState), typeof r.componentDidMount == "function" && (i.flags |= 4194308);
}
function Tf(i, t) {
  try {
    var e = "", n = t;
    do
      e += bD(n), n = n.return;
    while (n);
    var r = e;
  } catch (s) {
    r = `
Error generating stack: ` + s.message + `
` + s.stack;
  }
  return { value: i, source: t, stack: r, digest: null };
}
function OA(i, t, e) {
  return { value: i, source: null, stack: e ?? null, digest: t ?? null };
}
function Mb(i, t) {
  try {
    console.error(t.value);
  } catch (e) {
    setTimeout(function() {
      throw e;
    });
  }
}
var YO = typeof WeakMap == "function" ? WeakMap : Map;
function pT(i, t, e) {
  e = Xo(-1, e), e.tag = 3, e.payload = { element: null };
  var n = t.value;
  return e.callback = function() {
    D0 || (D0 = !0, jb = n), Mb(i, t);
  }, e;
}
function gT(i, t, e) {
  e = Xo(-1, e), e.tag = 3;
  var n = i.type.getDerivedStateFromError;
  if (typeof n == "function") {
    var r = t.value;
    e.payload = function() {
      return n(r);
    }, e.callback = function() {
      Mb(i, t);
    };
  }
  var s = i.stateNode;
  return s !== null && typeof s.componentDidCatch == "function" && (e.callback = function() {
    Mb(i, t), typeof n != "function" && (kl === null ? kl = /* @__PURE__ */ new Set([this]) : kl.add(this));
    var a = t.stack;
    this.componentDidCatch(t.value, { componentStack: a !== null ? a : "" });
  }), e;
}
function bx(i, t, e) {
  var n = i.pingCache;
  if (n === null) {
    n = i.pingCache = new YO();
    var r = /* @__PURE__ */ new Set();
    n.set(t, r);
  } else r = n.get(t), r === void 0 && (r = /* @__PURE__ */ new Set(), n.set(t, r));
  r.has(e) || (r.add(e), i = l2.bind(null, i, t, e), t.then(i, i));
}
function Sx(i) {
  do {
    var t;
    if ((t = i.tag === 13) && (t = i.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return i;
    i = i.return;
  } while (i !== null);
  return null;
}
function Ex(i, t, e, n, r) {
  return i.mode & 1 ? (i.flags |= 65536, i.lanes = r, i) : (i === t ? i.flags |= 65536 : (i.flags |= 128, e.flags |= 131072, e.flags &= -52805, e.tag === 1 && (e.alternate === null ? e.tag = 17 : (t = Xo(-1, 1), t.tag = 2, Cl(e, t, 1))), e.lanes |= 1), i);
}
var KO = na.ReactCurrentOwner, ci = !1;
function Vn(i, t, e, n) {
  t.child = i === null ? Vk(t, null, e, n) : Cf(t, i.child, e, n);
}
function _x(i, t, e, n, r) {
  e = e.render;
  var s = t.ref;
  return Ch(t, r), n = VE(i, t, e, n, s, r), e = WE(), i !== null && !ci ? (t.updateQueue = i.updateQueue, t.flags &= -2053, i.lanes &= ~r, Jo(i, t, r)) : (pe && e && DE(t), t.flags |= 1, Vn(i, t, n, r), t.child);
}
function xx(i, t, e, n, r) {
  if (i === null) {
    var s = e.type;
    return typeof s == "function" && !e_(s) && s.defaultProps === void 0 && e.compare === null && e.defaultProps === void 0 ? (t.tag = 15, t.type = s, mT(i, t, s, n, r)) : (i = mv(e.type, null, n, t, t.mode, r), i.ref = t.ref, i.return = t, t.child = i);
  }
  if (s = i.child, !(i.lanes & r)) {
    var a = s.memoizedProps;
    if (e = e.compare, e = e !== null ? e : Yp, e(a, n) && i.ref === t.ref) return Jo(i, t, r);
  }
  return t.flags |= 1, i = Pl(s, n), i.ref = t.ref, i.return = t, t.child = i;
}
function mT(i, t, e, n, r) {
  if (i !== null) {
    var s = i.memoizedProps;
    if (Yp(s, n) && i.ref === t.ref) if (ci = !1, t.pendingProps = n = s, (i.lanes & r) !== 0) i.flags & 131072 && (ci = !0);
    else return t.lanes = i.lanes, Jo(i, t, r);
  }
  return Ib(i, t, e, n, r);
}
function yT(i, t, e) {
  var n = t.pendingProps, r = n.children, s = i !== null ? i.memoizedState : null;
  if (n.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, ne(mh, Li), Li |= e;
  else {
    if (!(e & 1073741824)) return i = s !== null ? s.baseLanes | e : e, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: i, cachePool: null, transitions: null }, t.updateQueue = null, ne(mh, Li), Li |= i, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, n = s !== null ? s.baseLanes : e, ne(mh, Li), Li |= n;
  }
  else s !== null ? (n = s.baseLanes | e, t.memoizedState = null) : n = e, ne(mh, Li), Li |= n;
  return Vn(i, t, r, e), t.child;
}
function vT(i, t) {
  var e = t.ref;
  (i === null && e !== null || i !== null && i.ref !== e) && (t.flags |= 512, t.flags |= 2097152);
}
function Ib(i, t, e, n, r) {
  var s = hi(e) ? zu : On.current;
  return s = _f(t, s), Ch(t, r), e = VE(i, t, e, n, s, r), n = WE(), i !== null && !ci ? (t.updateQueue = i.updateQueue, t.flags &= -2053, i.lanes &= ~r, Jo(i, t, r)) : (pe && n && DE(t), t.flags |= 1, Vn(i, t, e, r), t.child);
}
function Cx(i, t, e, n, r) {
  if (hi(e)) {
    var s = !0;
    S0(t);
  } else s = !1;
  if (Ch(t, r), t.stateNode === null) fv(i, t), fT(t, e, n), Pb(t, e, n, r), n = !0;
  else if (i === null) {
    var a = t.stateNode, l = t.memoizedProps;
    a.props = l;
    var c = a.context, u = e.contextType;
    typeof u == "object" && u !== null ? u = wr(u) : (u = hi(e) ? zu : On.current, u = _f(t, u));
    var h = e.getDerivedStateFromProps, d = typeof h == "function" || typeof a.getSnapshotBeforeUpdate == "function";
    d || typeof a.UNSAFE_componentWillReceiveProps != "function" && typeof a.componentWillReceiveProps != "function" || (l !== n || c !== u) && Ax(t, a, n, u), la = !1;
    var f = t.memoizedState;
    a.state = f, k0(t, n, a, r), c = t.memoizedState, l !== n || f !== c || ui.current || la ? (typeof h == "function" && (Tb(t, e, h, n), c = t.memoizedState), (l = la || wx(t, e, l, n, f, c, u)) ? (d || typeof a.UNSAFE_componentWillMount != "function" && typeof a.componentWillMount != "function" || (typeof a.componentWillMount == "function" && a.componentWillMount(), typeof a.UNSAFE_componentWillMount == "function" && a.UNSAFE_componentWillMount()), typeof a.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof a.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = n, t.memoizedState = c), a.props = n, a.state = c, a.context = u, n = l) : (typeof a.componentDidMount == "function" && (t.flags |= 4194308), n = !1);
  } else {
    a = t.stateNode, Gk(i, t), l = t.memoizedProps, u = t.type === t.elementType ? l : Cr(t.type, l), a.props = u, d = t.pendingProps, f = a.context, c = e.contextType, typeof c == "object" && c !== null ? c = wr(c) : (c = hi(e) ? zu : On.current, c = _f(t, c));
    var g = e.getDerivedStateFromProps;
    (h = typeof g == "function" || typeof a.getSnapshotBeforeUpdate == "function") || typeof a.UNSAFE_componentWillReceiveProps != "function" && typeof a.componentWillReceiveProps != "function" || (l !== d || f !== c) && Ax(t, a, n, c), la = !1, f = t.memoizedState, a.state = f, k0(t, n, a, r);
    var v = t.memoizedState;
    l !== d || f !== v || ui.current || la ? (typeof g == "function" && (Tb(t, e, g, n), v = t.memoizedState), (u = la || wx(t, e, u, n, f, v, c) || !1) ? (h || typeof a.UNSAFE_componentWillUpdate != "function" && typeof a.componentWillUpdate != "function" || (typeof a.componentWillUpdate == "function" && a.componentWillUpdate(n, v, c), typeof a.UNSAFE_componentWillUpdate == "function" && a.UNSAFE_componentWillUpdate(n, v, c)), typeof a.componentDidUpdate == "function" && (t.flags |= 4), typeof a.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof a.componentDidUpdate != "function" || l === i.memoizedProps && f === i.memoizedState || (t.flags |= 4), typeof a.getSnapshotBeforeUpdate != "function" || l === i.memoizedProps && f === i.memoizedState || (t.flags |= 1024), t.memoizedProps = n, t.memoizedState = v), a.props = n, a.state = v, a.context = c, n = u) : (typeof a.componentDidUpdate != "function" || l === i.memoizedProps && f === i.memoizedState || (t.flags |= 4), typeof a.getSnapshotBeforeUpdate != "function" || l === i.memoizedProps && f === i.memoizedState || (t.flags |= 1024), n = !1);
  }
  return Db(i, t, e, n, s, r);
}
function Db(i, t, e, n, r, s) {
  vT(i, t);
  var a = (t.flags & 128) !== 0;
  if (!n && !a) return r && hx(t, e, !1), Jo(i, t, s);
  n = t.stateNode, KO.current = t;
  var l = a && typeof e.getDerivedStateFromError != "function" ? null : n.render();
  return t.flags |= 1, i !== null && a ? (t.child = Cf(t, i.child, null, s), t.child = Cf(t, null, l, s)) : Vn(i, t, l, s), t.memoizedState = n.state, r && hx(t, e, !0), t.child;
}
function wT(i) {
  var t = i.stateNode;
  t.pendingContext ? ux(i, t.pendingContext, t.pendingContext !== t.context) : t.context && ux(i, t.context, !1), jE(i, t.containerInfo);
}
function kx(i, t, e, n, r) {
  return xf(), RE(r), t.flags |= 256, Vn(i, t, e, n), t.child;
}
var Ob = { dehydrated: null, treeContext: null, retryLane: 0 };
function Rb(i) {
  return { baseLanes: i, cachePool: null, transitions: null };
}
function AT(i, t, e) {
  var n = t.pendingProps, r = Se.current, s = !1, a = (t.flags & 128) !== 0, l;
  if ((l = a) || (l = i !== null && i.memoizedState === null ? !1 : (r & 2) !== 0), l ? (s = !0, t.flags &= -129) : (i === null || i.memoizedState !== null) && (r |= 1), ne(Se, r & 1), i === null)
    return Cb(t), i = t.memoizedState, i !== null && (i = i.dehydrated, i !== null) ? (t.mode & 1 ? i.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (a = n.children, i = n.fallback, s ? (n = t.mode, s = t.child, a = { mode: "hidden", children: a }, !(n & 1) && s !== null ? (s.childLanes = 0, s.pendingProps = a) : s = Vw(a, n, 0, null), i = Bu(i, n, e, null), s.return = t, i.return = t, s.sibling = i, t.child = s, t.child.memoizedState = Rb(e), t.memoizedState = Ob, i) : YE(t, a));
  if (r = i.memoizedState, r !== null && (l = r.dehydrated, l !== null)) return qO(i, t, a, n, l, r, e);
  if (s) {
    s = n.fallback, a = t.mode, r = i.child, l = r.sibling;
    var c = { mode: "hidden", children: n.children };
    return !(a & 1) && t.child !== r ? (n = t.child, n.childLanes = 0, n.pendingProps = c, t.deletions = null) : (n = Pl(r, c), n.subtreeFlags = r.subtreeFlags & 14680064), l !== null ? s = Pl(l, s) : (s = Bu(s, a, e, null), s.flags |= 2), s.return = t, n.return = t, n.sibling = s, t.child = n, n = s, s = t.child, a = i.child.memoizedState, a = a === null ? Rb(e) : { baseLanes: a.baseLanes | e, cachePool: null, transitions: a.transitions }, s.memoizedState = a, s.childLanes = i.childLanes & ~e, t.memoizedState = Ob, n;
  }
  return s = i.child, i = s.sibling, n = Pl(s, { mode: "visible", children: n.children }), !(t.mode & 1) && (n.lanes = e), n.return = t, n.sibling = null, i !== null && (e = t.deletions, e === null ? (t.deletions = [i], t.flags |= 16) : e.push(i)), t.child = n, t.memoizedState = null, n;
}
function YE(i, t) {
  return t = Vw({ mode: "visible", children: t }, i.mode, 0, null), t.return = i, i.child = t;
}
function Wy(i, t, e, n) {
  return n !== null && RE(n), Cf(t, i.child, null, e), i = YE(t, t.pendingProps.children), i.flags |= 2, t.memoizedState = null, i;
}
function qO(i, t, e, n, r, s, a) {
  if (e)
    return t.flags & 256 ? (t.flags &= -257, n = OA(Error(U(422))), Wy(i, t, a, n)) : t.memoizedState !== null ? (t.child = i.child, t.flags |= 128, null) : (s = n.fallback, r = t.mode, n = Vw({ mode: "visible", children: n.children }, r, 0, null), s = Bu(s, r, a, null), s.flags |= 2, n.return = t, s.return = t, n.sibling = s, t.child = n, t.mode & 1 && Cf(t, i.child, null, a), t.child.memoizedState = Rb(a), t.memoizedState = Ob, s);
  if (!(t.mode & 1)) return Wy(i, t, a, null);
  if (r.data === "$!") {
    if (n = r.nextSibling && r.nextSibling.dataset, n) var l = n.dgst;
    return n = l, s = Error(U(419)), n = OA(s, n, void 0), Wy(i, t, a, n);
  }
  if (l = (a & i.childLanes) !== 0, ci || l) {
    if (n = rn, n !== null) {
      switch (a & -a) {
        case 4:
          r = 2;
          break;
        case 16:
          r = 8;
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
          r = 32;
          break;
        case 536870912:
          r = 268435456;
          break;
        default:
          r = 0;
      }
      r = r & (n.suspendedLanes | a) ? 0 : r, r !== 0 && r !== s.retryLane && (s.retryLane = r, Zo(i, r), qr(n, i, r, -1));
    }
    return t_(), n = OA(Error(U(421))), Wy(i, t, a, n);
  }
  return r.data === "$?" ? (t.flags |= 128, t.child = i.child, t = c2.bind(null, i), r._reactRetry = t, null) : (i = s.treeContext, Ui = xl(r.nextSibling), Hi = t, pe = !0, Gr = null, i !== null && (dr[fr++] = Vo, dr[fr++] = Wo, dr[fr++] = ju, Vo = i.id, Wo = i.overflow, ju = t), t = YE(t, n.children), t.flags |= 4096, t);
}
function Tx(i, t, e) {
  i.lanes |= t;
  var n = i.alternate;
  n !== null && (n.lanes |= t), kb(i.return, t, e);
}
function RA(i, t, e, n, r) {
  var s = i.memoizedState;
  s === null ? i.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: n, tail: e, tailMode: r } : (s.isBackwards = t, s.rendering = null, s.renderingStartTime = 0, s.last = n, s.tail = e, s.tailMode = r);
}
function bT(i, t, e) {
  var n = t.pendingProps, r = n.revealOrder, s = n.tail;
  if (Vn(i, t, n.children, e), n = Se.current, n & 2) n = n & 1 | 2, t.flags |= 128;
  else {
    if (i !== null && i.flags & 128) t: for (i = t.child; i !== null; ) {
      if (i.tag === 13) i.memoizedState !== null && Tx(i, e, t);
      else if (i.tag === 19) Tx(i, e, t);
      else if (i.child !== null) {
        i.child.return = i, i = i.child;
        continue;
      }
      if (i === t) break t;
      for (; i.sibling === null; ) {
        if (i.return === null || i.return === t) break t;
        i = i.return;
      }
      i.sibling.return = i.return, i = i.sibling;
    }
    n &= 1;
  }
  if (ne(Se, n), !(t.mode & 1)) t.memoizedState = null;
  else switch (r) {
    case "forwards":
      for (e = t.child, r = null; e !== null; ) i = e.alternate, i !== null && T0(i) === null && (r = e), e = e.sibling;
      e = r, e === null ? (r = t.child, t.child = null) : (r = e.sibling, e.sibling = null), RA(t, !1, r, e, s);
      break;
    case "backwards":
      for (e = null, r = t.child, t.child = null; r !== null; ) {
        if (i = r.alternate, i !== null && T0(i) === null) {
          t.child = r;
          break;
        }
        i = r.sibling, r.sibling = e, e = r, r = i;
      }
      RA(t, !0, e, null, s);
      break;
    case "together":
      RA(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function fv(i, t) {
  !(t.mode & 1) && i !== null && (i.alternate = null, t.alternate = null, t.flags |= 2);
}
function Jo(i, t, e) {
  if (i !== null && (t.dependencies = i.dependencies), Hu |= t.lanes, !(e & t.childLanes)) return null;
  if (i !== null && t.child !== i.child) throw Error(U(153));
  if (t.child !== null) {
    for (i = t.child, e = Pl(i, i.pendingProps), t.child = e, e.return = t; i.sibling !== null; ) i = i.sibling, e = e.sibling = Pl(i, i.pendingProps), e.return = t;
    e.sibling = null;
  }
  return t.child;
}
function QO(i, t, e) {
  switch (t.tag) {
    case 3:
      wT(t), xf();
      break;
    case 5:
      Xk(t);
      break;
    case 1:
      hi(t.type) && S0(t);
      break;
    case 4:
      jE(t, t.stateNode.containerInfo);
      break;
    case 10:
      var n = t.type._context, r = t.memoizedProps.value;
      ne(x0, n._currentValue), n._currentValue = r;
      break;
    case 13:
      if (n = t.memoizedState, n !== null)
        return n.dehydrated !== null ? (ne(Se, Se.current & 1), t.flags |= 128, null) : e & t.child.childLanes ? AT(i, t, e) : (ne(Se, Se.current & 1), i = Jo(i, t, e), i !== null ? i.sibling : null);
      ne(Se, Se.current & 1);
      break;
    case 19:
      if (n = (e & t.childLanes) !== 0, i.flags & 128) {
        if (n) return bT(i, t, e);
        t.flags |= 128;
      }
      if (r = t.memoizedState, r !== null && (r.rendering = null, r.tail = null, r.lastEffect = null), ne(Se, Se.current), n) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, yT(i, t, e);
  }
  return Jo(i, t, e);
}
var ST, Lb, ET, _T;
ST = function(i, t) {
  for (var e = t.child; e !== null; ) {
    if (e.tag === 5 || e.tag === 6) i.appendChild(e.stateNode);
    else if (e.tag !== 4 && e.child !== null) {
      e.child.return = e, e = e.child;
      continue;
    }
    if (e === t) break;
    for (; e.sibling === null; ) {
      if (e.return === null || e.return === t) return;
      e = e.return;
    }
    e.sibling.return = e.return, e = e.sibling;
  }
};
Lb = function() {
};
ET = function(i, t, e, n) {
  var r = i.memoizedProps;
  if (r !== n) {
    i = t.stateNode, tc(Hs.current);
    var s = null;
    switch (e) {
      case "input":
        r = ib(i, r), n = ib(i, n), s = [];
        break;
      case "select":
        r = _e({}, r, { value: void 0 }), n = _e({}, n, { value: void 0 }), s = [];
        break;
      case "textarea":
        r = ob(i, r), n = ob(i, n), s = [];
        break;
      default:
        typeof r.onClick != "function" && typeof n.onClick == "function" && (i.onclick = A0);
    }
    lb(e, n);
    var a;
    e = null;
    for (u in r) if (!n.hasOwnProperty(u) && r.hasOwnProperty(u) && r[u] != null) if (u === "style") {
      var l = r[u];
      for (a in l) l.hasOwnProperty(a) && (e || (e = {}), e[a] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Up.hasOwnProperty(u) ? s || (s = []) : (s = s || []).push(u, null));
    for (u in n) {
      var c = n[u];
      if (l = r != null ? r[u] : void 0, n.hasOwnProperty(u) && c !== l && (c != null || l != null)) if (u === "style") if (l) {
        for (a in l) !l.hasOwnProperty(a) || c && c.hasOwnProperty(a) || (e || (e = {}), e[a] = "");
        for (a in c) c.hasOwnProperty(a) && l[a] !== c[a] && (e || (e = {}), e[a] = c[a]);
      } else e || (s || (s = []), s.push(
        u,
        e
      )), e = c;
      else u === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, l = l ? l.__html : void 0, c != null && l !== c && (s = s || []).push(u, c)) : u === "children" ? typeof c != "string" && typeof c != "number" || (s = s || []).push(u, "" + c) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Up.hasOwnProperty(u) ? (c != null && u === "onScroll" && ie("scroll", i), s || l === c || (s = [])) : (s = s || []).push(u, c));
    }
    e && (s = s || []).push("style", e);
    var u = s;
    (t.updateQueue = u) && (t.flags |= 4);
  }
};
_T = function(i, t, e, n) {
  e !== n && (t.flags |= 4);
};
function Gf(i, t) {
  if (!pe) switch (i.tailMode) {
    case "hidden":
      t = i.tail;
      for (var e = null; t !== null; ) t.alternate !== null && (e = t), t = t.sibling;
      e === null ? i.tail = null : e.sibling = null;
      break;
    case "collapsed":
      e = i.tail;
      for (var n = null; e !== null; ) e.alternate !== null && (n = e), e = e.sibling;
      n === null ? t || i.tail === null ? i.tail = null : i.tail.sibling = null : n.sibling = null;
  }
}
function bn(i) {
  var t = i.alternate !== null && i.alternate.child === i.child, e = 0, n = 0;
  if (t) for (var r = i.child; r !== null; ) e |= r.lanes | r.childLanes, n |= r.subtreeFlags & 14680064, n |= r.flags & 14680064, r.return = i, r = r.sibling;
  else for (r = i.child; r !== null; ) e |= r.lanes | r.childLanes, n |= r.subtreeFlags, n |= r.flags, r.return = i, r = r.sibling;
  return i.subtreeFlags |= n, i.childLanes = e, t;
}
function ZO(i, t, e) {
  var n = t.pendingProps;
  switch (OE(t), t.tag) {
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
      return bn(t), null;
    case 1:
      return hi(t.type) && b0(), bn(t), null;
    case 3:
      return n = t.stateNode, kf(), ae(ui), ae(On), HE(), n.pendingContext && (n.context = n.pendingContext, n.pendingContext = null), (i === null || i.child === null) && ($y(t) ? t.flags |= 4 : i === null || i.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, Gr !== null && ($b(Gr), Gr = null))), Lb(i, t), bn(t), null;
    case 5:
      UE(t);
      var r = tc(Jp.current);
      if (e = t.type, i !== null && t.stateNode != null) ET(i, t, e, n, r), i.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!n) {
          if (t.stateNode === null) throw Error(U(166));
          return bn(t), null;
        }
        if (i = tc(Hs.current), $y(t)) {
          n = t.stateNode, e = t.type;
          var s = t.memoizedProps;
          switch (n[Ns] = t, n[Qp] = s, i = (t.mode & 1) !== 0, e) {
            case "dialog":
              ie("cancel", n), ie("close", n);
              break;
            case "iframe":
            case "object":
            case "embed":
              ie("load", n);
              break;
            case "video":
            case "audio":
              for (r = 0; r < tp.length; r++) ie(tp[r], n);
              break;
            case "source":
              ie("error", n);
              break;
            case "img":
            case "image":
            case "link":
              ie(
                "error",
                n
              ), ie("load", n);
              break;
            case "details":
              ie("toggle", n);
              break;
            case "input":
              N_(n, s), ie("invalid", n);
              break;
            case "select":
              n._wrapperState = { wasMultiple: !!s.multiple }, ie("invalid", n);
              break;
            case "textarea":
              z_(n, s), ie("invalid", n);
          }
          lb(e, s), r = null;
          for (var a in s) if (s.hasOwnProperty(a)) {
            var l = s[a];
            a === "children" ? typeof l == "string" ? n.textContent !== l && (s.suppressHydrationWarning !== !0 && Hy(n.textContent, l, i), r = ["children", l]) : typeof l == "number" && n.textContent !== "" + l && (s.suppressHydrationWarning !== !0 && Hy(
              n.textContent,
              l,
              i
            ), r = ["children", "" + l]) : Up.hasOwnProperty(a) && l != null && a === "onScroll" && ie("scroll", n);
          }
          switch (e) {
            case "input":
              Ry(n), B_(n, s, !0);
              break;
            case "textarea":
              Ry(n), j_(n);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof s.onClick == "function" && (n.onclick = A0);
          }
          n = r, t.updateQueue = n, n !== null && (t.flags |= 4);
        } else {
          a = r.nodeType === 9 ? r : r.ownerDocument, i === "http://www.w3.org/1999/xhtml" && (i = ZC(e)), i === "http://www.w3.org/1999/xhtml" ? e === "script" ? (i = a.createElement("div"), i.innerHTML = "<script><\/script>", i = i.removeChild(i.firstChild)) : typeof n.is == "string" ? i = a.createElement(e, { is: n.is }) : (i = a.createElement(e), e === "select" && (a = i, n.multiple ? a.multiple = !0 : n.size && (a.size = n.size))) : i = a.createElementNS(i, e), i[Ns] = t, i[Qp] = n, ST(i, t, !1, !1), t.stateNode = i;
          t: {
            switch (a = cb(e, n), e) {
              case "dialog":
                ie("cancel", i), ie("close", i), r = n;
                break;
              case "iframe":
              case "object":
              case "embed":
                ie("load", i), r = n;
                break;
              case "video":
              case "audio":
                for (r = 0; r < tp.length; r++) ie(tp[r], i);
                r = n;
                break;
              case "source":
                ie("error", i), r = n;
                break;
              case "img":
              case "image":
              case "link":
                ie(
                  "error",
                  i
                ), ie("load", i), r = n;
                break;
              case "details":
                ie("toggle", i), r = n;
                break;
              case "input":
                N_(i, n), r = ib(i, n), ie("invalid", i);
                break;
              case "option":
                r = n;
                break;
              case "select":
                i._wrapperState = { wasMultiple: !!n.multiple }, r = _e({}, n, { value: void 0 }), ie("invalid", i);
                break;
              case "textarea":
                z_(i, n), r = ob(i, n), ie("invalid", i);
                break;
              default:
                r = n;
            }
            lb(e, r), l = r;
            for (s in l) if (l.hasOwnProperty(s)) {
              var c = l[s];
              s === "style" ? ek(i, c) : s === "dangerouslySetInnerHTML" ? (c = c ? c.__html : void 0, c != null && JC(i, c)) : s === "children" ? typeof c == "string" ? (e !== "textarea" || c !== "") && Hp(i, c) : typeof c == "number" && Hp(i, "" + c) : s !== "suppressContentEditableWarning" && s !== "suppressHydrationWarning" && s !== "autoFocus" && (Up.hasOwnProperty(s) ? c != null && s === "onScroll" && ie("scroll", i) : c != null && vE(i, s, c, a));
            }
            switch (e) {
              case "input":
                Ry(i), B_(i, n, !1);
                break;
              case "textarea":
                Ry(i), j_(i);
                break;
              case "option":
                n.value != null && i.setAttribute("value", "" + Ml(n.value));
                break;
              case "select":
                i.multiple = !!n.multiple, s = n.value, s != null ? Sh(i, !!n.multiple, s, !1) : n.defaultValue != null && Sh(
                  i,
                  !!n.multiple,
                  n.defaultValue,
                  !0
                );
                break;
              default:
                typeof r.onClick == "function" && (i.onclick = A0);
            }
            switch (e) {
              case "button":
              case "input":
              case "select":
              case "textarea":
                n = !!n.autoFocus;
                break t;
              case "img":
                n = !0;
                break t;
              default:
                n = !1;
            }
          }
          n && (t.flags |= 4);
        }
        t.ref !== null && (t.flags |= 512, t.flags |= 2097152);
      }
      return bn(t), null;
    case 6:
      if (i && t.stateNode != null) _T(i, t, i.memoizedProps, n);
      else {
        if (typeof n != "string" && t.stateNode === null) throw Error(U(166));
        if (e = tc(Jp.current), tc(Hs.current), $y(t)) {
          if (n = t.stateNode, e = t.memoizedProps, n[Ns] = t, (s = n.nodeValue !== e) && (i = Hi, i !== null)) switch (i.tag) {
            case 3:
              Hy(n.nodeValue, e, (i.mode & 1) !== 0);
              break;
            case 5:
              i.memoizedProps.suppressHydrationWarning !== !0 && Hy(n.nodeValue, e, (i.mode & 1) !== 0);
          }
          s && (t.flags |= 4);
        } else n = (e.nodeType === 9 ? e : e.ownerDocument).createTextNode(n), n[Ns] = t, t.stateNode = n;
      }
      return bn(t), null;
    case 13:
      if (ae(Se), n = t.memoizedState, i === null || i.memoizedState !== null && i.memoizedState.dehydrated !== null) {
        if (pe && Ui !== null && t.mode & 1 && !(t.flags & 128)) Hk(), xf(), t.flags |= 98560, s = !1;
        else if (s = $y(t), n !== null && n.dehydrated !== null) {
          if (i === null) {
            if (!s) throw Error(U(318));
            if (s = t.memoizedState, s = s !== null ? s.dehydrated : null, !s) throw Error(U(317));
            s[Ns] = t;
          } else xf(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          bn(t), s = !1;
        } else Gr !== null && ($b(Gr), Gr = null), s = !0;
        if (!s) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = e, t) : (n = n !== null, n !== (i !== null && i.memoizedState !== null) && n && (t.child.flags |= 8192, t.mode & 1 && (i === null || Se.current & 1 ? Xe === 0 && (Xe = 3) : t_())), t.updateQueue !== null && (t.flags |= 4), bn(t), null);
    case 4:
      return kf(), Lb(i, t), i === null && Kp(t.stateNode.containerInfo), bn(t), null;
    case 10:
      return NE(t.type._context), bn(t), null;
    case 17:
      return hi(t.type) && b0(), bn(t), null;
    case 19:
      if (ae(Se), s = t.memoizedState, s === null) return bn(t), null;
      if (n = (t.flags & 128) !== 0, a = s.rendering, a === null) if (n) Gf(s, !1);
      else {
        if (Xe !== 0 || i !== null && i.flags & 128) for (i = t.child; i !== null; ) {
          if (a = T0(i), a !== null) {
            for (t.flags |= 128, Gf(s, !1), n = a.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), t.subtreeFlags = 0, n = e, e = t.child; e !== null; ) s = e, i = n, s.flags &= 14680066, a = s.alternate, a === null ? (s.childLanes = 0, s.lanes = i, s.child = null, s.subtreeFlags = 0, s.memoizedProps = null, s.memoizedState = null, s.updateQueue = null, s.dependencies = null, s.stateNode = null) : (s.childLanes = a.childLanes, s.lanes = a.lanes, s.child = a.child, s.subtreeFlags = 0, s.deletions = null, s.memoizedProps = a.memoizedProps, s.memoizedState = a.memoizedState, s.updateQueue = a.updateQueue, s.type = a.type, i = a.dependencies, s.dependencies = i === null ? null : { lanes: i.lanes, firstContext: i.firstContext }), e = e.sibling;
            return ne(Se, Se.current & 1 | 2), t.child;
          }
          i = i.sibling;
        }
        s.tail !== null && De() > Pf && (t.flags |= 128, n = !0, Gf(s, !1), t.lanes = 4194304);
      }
      else {
        if (!n) if (i = T0(a), i !== null) {
          if (t.flags |= 128, n = !0, e = i.updateQueue, e !== null && (t.updateQueue = e, t.flags |= 4), Gf(s, !0), s.tail === null && s.tailMode === "hidden" && !a.alternate && !pe) return bn(t), null;
        } else 2 * De() - s.renderingStartTime > Pf && e !== 1073741824 && (t.flags |= 128, n = !0, Gf(s, !1), t.lanes = 4194304);
        s.isBackwards ? (a.sibling = t.child, t.child = a) : (e = s.last, e !== null ? e.sibling = a : t.child = a, s.last = a);
      }
      return s.tail !== null ? (t = s.tail, s.rendering = t, s.tail = t.sibling, s.renderingStartTime = De(), t.sibling = null, e = Se.current, ne(Se, n ? e & 1 | 2 : e & 1), t) : (bn(t), null);
    case 22:
    case 23:
      return JE(), n = t.memoizedState !== null, i !== null && i.memoizedState !== null !== n && (t.flags |= 8192), n && t.mode & 1 ? Li & 1073741824 && (bn(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : bn(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(U(156, t.tag));
}
function JO(i, t) {
  switch (OE(t), t.tag) {
    case 1:
      return hi(t.type) && b0(), i = t.flags, i & 65536 ? (t.flags = i & -65537 | 128, t) : null;
    case 3:
      return kf(), ae(ui), ae(On), HE(), i = t.flags, i & 65536 && !(i & 128) ? (t.flags = i & -65537 | 128, t) : null;
    case 5:
      return UE(t), null;
    case 13:
      if (ae(Se), i = t.memoizedState, i !== null && i.dehydrated !== null) {
        if (t.alternate === null) throw Error(U(340));
        xf();
      }
      return i = t.flags, i & 65536 ? (t.flags = i & -65537 | 128, t) : null;
    case 19:
      return ae(Se), null;
    case 4:
      return kf(), null;
    case 10:
      return NE(t.type._context), null;
    case 22:
    case 23:
      return JE(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Gy = !1, Mn = !1, t2 = typeof WeakSet == "function" ? WeakSet : Set, Z = null;
function gh(i, t) {
  var e = i.ref;
  if (e !== null) if (typeof e == "function") try {
    e(null);
  } catch (n) {
    Me(i, t, n);
  }
  else e.current = null;
}
function Fb(i, t, e) {
  try {
    e();
  } catch (n) {
    Me(i, t, n);
  }
}
var Px = !1;
function e2(i, t) {
  if (wb = y0, i = Pk(), IE(i)) {
    if ("selectionStart" in i) var e = { start: i.selectionStart, end: i.selectionEnd };
    else t: {
      e = (e = i.ownerDocument) && e.defaultView || window;
      var n = e.getSelection && e.getSelection();
      if (n && n.rangeCount !== 0) {
        e = n.anchorNode;
        var r = n.anchorOffset, s = n.focusNode;
        n = n.focusOffset;
        try {
          e.nodeType, s.nodeType;
        } catch {
          e = null;
          break t;
        }
        var a = 0, l = -1, c = -1, u = 0, h = 0, d = i, f = null;
        e: for (; ; ) {
          for (var g; d !== e || r !== 0 && d.nodeType !== 3 || (l = a + r), d !== s || n !== 0 && d.nodeType !== 3 || (c = a + n), d.nodeType === 3 && (a += d.nodeValue.length), (g = d.firstChild) !== null; )
            f = d, d = g;
          for (; ; ) {
            if (d === i) break e;
            if (f === e && ++u === r && (l = a), f === s && ++h === n && (c = a), (g = d.nextSibling) !== null) break;
            d = f, f = d.parentNode;
          }
          d = g;
        }
        e = l === -1 || c === -1 ? null : { start: l, end: c };
      } else e = null;
    }
    e = e || { start: 0, end: 0 };
  } else e = null;
  for (Ab = { focusedElem: i, selectionRange: e }, y0 = !1, Z = t; Z !== null; ) if (t = Z, i = t.child, (t.subtreeFlags & 1028) !== 0 && i !== null) i.return = t, Z = i;
  else for (; Z !== null; ) {
    t = Z;
    try {
      var v = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (v !== null) {
            var b = v.memoizedProps, E = v.memoizedState, w = t.stateNode, A = w.getSnapshotBeforeUpdate(t.elementType === t.type ? b : Cr(t.type, b), E);
            w.__reactInternalSnapshotBeforeUpdate = A;
          }
          break;
        case 3:
          var S = t.stateNode.containerInfo;
          S.nodeType === 1 ? S.textContent = "" : S.nodeType === 9 && S.documentElement && S.removeChild(S.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(U(163));
      }
    } catch (x) {
      Me(t, t.return, x);
    }
    if (i = t.sibling, i !== null) {
      i.return = t.return, Z = i;
      break;
    }
    Z = t.return;
  }
  return v = Px, Px = !1, v;
}
function Mp(i, t, e) {
  var n = t.updateQueue;
  if (n = n !== null ? n.lastEffect : null, n !== null) {
    var r = n = n.next;
    do {
      if ((r.tag & i) === i) {
        var s = r.destroy;
        r.destroy = void 0, s !== void 0 && Fb(t, e, s);
      }
      r = r.next;
    } while (r !== n);
  }
}
function Hw(i, t) {
  if (t = t.updateQueue, t = t !== null ? t.lastEffect : null, t !== null) {
    var e = t = t.next;
    do {
      if ((e.tag & i) === i) {
        var n = e.create;
        e.destroy = n();
      }
      e = e.next;
    } while (e !== t);
  }
}
function Nb(i) {
  var t = i.ref;
  if (t !== null) {
    var e = i.stateNode;
    switch (i.tag) {
      case 5:
        i = e;
        break;
      default:
        i = e;
    }
    typeof t == "function" ? t(i) : t.current = i;
  }
}
function xT(i) {
  var t = i.alternate;
  t !== null && (i.alternate = null, xT(t)), i.child = null, i.deletions = null, i.sibling = null, i.tag === 5 && (t = i.stateNode, t !== null && (delete t[Ns], delete t[Qp], delete t[Eb], delete t[NO], delete t[BO])), i.stateNode = null, i.return = null, i.dependencies = null, i.memoizedProps = null, i.memoizedState = null, i.pendingProps = null, i.stateNode = null, i.updateQueue = null;
}
function CT(i) {
  return i.tag === 5 || i.tag === 3 || i.tag === 4;
}
function Mx(i) {
  t: for (; ; ) {
    for (; i.sibling === null; ) {
      if (i.return === null || CT(i.return)) return null;
      i = i.return;
    }
    for (i.sibling.return = i.return, i = i.sibling; i.tag !== 5 && i.tag !== 6 && i.tag !== 18; ) {
      if (i.flags & 2 || i.child === null || i.tag === 4) continue t;
      i.child.return = i, i = i.child;
    }
    if (!(i.flags & 2)) return i.stateNode;
  }
}
function Bb(i, t, e) {
  var n = i.tag;
  if (n === 5 || n === 6) i = i.stateNode, t ? e.nodeType === 8 ? e.parentNode.insertBefore(i, t) : e.insertBefore(i, t) : (e.nodeType === 8 ? (t = e.parentNode, t.insertBefore(i, e)) : (t = e, t.appendChild(i)), e = e._reactRootContainer, e != null || t.onclick !== null || (t.onclick = A0));
  else if (n !== 4 && (i = i.child, i !== null)) for (Bb(i, t, e), i = i.sibling; i !== null; ) Bb(i, t, e), i = i.sibling;
}
function zb(i, t, e) {
  var n = i.tag;
  if (n === 5 || n === 6) i = i.stateNode, t ? e.insertBefore(i, t) : e.appendChild(i);
  else if (n !== 4 && (i = i.child, i !== null)) for (zb(i, t, e), i = i.sibling; i !== null; ) zb(i, t, e), i = i.sibling;
}
var fn = null, Wr = !1;
function ra(i, t, e) {
  for (e = e.child; e !== null; ) kT(i, t, e), e = e.sibling;
}
function kT(i, t, e) {
  if (Us && typeof Us.onCommitFiberUnmount == "function") try {
    Us.onCommitFiberUnmount(Rw, e);
  } catch {
  }
  switch (e.tag) {
    case 5:
      Mn || gh(e, t);
    case 6:
      var n = fn, r = Wr;
      fn = null, ra(i, t, e), fn = n, Wr = r, fn !== null && (Wr ? (i = fn, e = e.stateNode, i.nodeType === 8 ? i.parentNode.removeChild(e) : i.removeChild(e)) : fn.removeChild(e.stateNode));
      break;
    case 18:
      fn !== null && (Wr ? (i = fn, e = e.stateNode, i.nodeType === 8 ? kA(i.parentNode, e) : i.nodeType === 1 && kA(i, e), Gp(i)) : kA(fn, e.stateNode));
      break;
    case 4:
      n = fn, r = Wr, fn = e.stateNode.containerInfo, Wr = !0, ra(i, t, e), fn = n, Wr = r;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!Mn && (n = e.updateQueue, n !== null && (n = n.lastEffect, n !== null))) {
        r = n = n.next;
        do {
          var s = r, a = s.destroy;
          s = s.tag, a !== void 0 && (s & 2 || s & 4) && Fb(e, t, a), r = r.next;
        } while (r !== n);
      }
      ra(i, t, e);
      break;
    case 1:
      if (!Mn && (gh(e, t), n = e.stateNode, typeof n.componentWillUnmount == "function")) try {
        n.props = e.memoizedProps, n.state = e.memoizedState, n.componentWillUnmount();
      } catch (l) {
        Me(e, t, l);
      }
      ra(i, t, e);
      break;
    case 21:
      ra(i, t, e);
      break;
    case 22:
      e.mode & 1 ? (Mn = (n = Mn) || e.memoizedState !== null, ra(i, t, e), Mn = n) : ra(i, t, e);
      break;
    default:
      ra(i, t, e);
  }
}
function Ix(i) {
  var t = i.updateQueue;
  if (t !== null) {
    i.updateQueue = null;
    var e = i.stateNode;
    e === null && (e = i.stateNode = new t2()), t.forEach(function(n) {
      var r = u2.bind(null, i, n);
      e.has(n) || (e.add(n), n.then(r, r));
    });
  }
}
function Sr(i, t) {
  var e = t.deletions;
  if (e !== null) for (var n = 0; n < e.length; n++) {
    var r = e[n];
    try {
      var s = i, a = t, l = a;
      t: for (; l !== null; ) {
        switch (l.tag) {
          case 5:
            fn = l.stateNode, Wr = !1;
            break t;
          case 3:
            fn = l.stateNode.containerInfo, Wr = !0;
            break t;
          case 4:
            fn = l.stateNode.containerInfo, Wr = !0;
            break t;
        }
        l = l.return;
      }
      if (fn === null) throw Error(U(160));
      kT(s, a, r), fn = null, Wr = !1;
      var c = r.alternate;
      c !== null && (c.return = null), r.return = null;
    } catch (u) {
      Me(r, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) TT(t, i), t = t.sibling;
}
function TT(i, t) {
  var e = i.alternate, n = i.flags;
  switch (i.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Sr(t, i), es(i), n & 4) {
        try {
          Mp(3, i, i.return), Hw(3, i);
        } catch (b) {
          Me(i, i.return, b);
        }
        try {
          Mp(5, i, i.return);
        } catch (b) {
          Me(i, i.return, b);
        }
      }
      break;
    case 1:
      Sr(t, i), es(i), n & 512 && e !== null && gh(e, e.return);
      break;
    case 5:
      if (Sr(t, i), es(i), n & 512 && e !== null && gh(e, e.return), i.flags & 32) {
        var r = i.stateNode;
        try {
          Hp(r, "");
        } catch (b) {
          Me(i, i.return, b);
        }
      }
      if (n & 4 && (r = i.stateNode, r != null)) {
        var s = i.memoizedProps, a = e !== null ? e.memoizedProps : s, l = i.type, c = i.updateQueue;
        if (i.updateQueue = null, c !== null) try {
          l === "input" && s.type === "radio" && s.name != null && qC(r, s), cb(l, a);
          var u = cb(l, s);
          for (a = 0; a < c.length; a += 2) {
            var h = c[a], d = c[a + 1];
            h === "style" ? ek(r, d) : h === "dangerouslySetInnerHTML" ? JC(r, d) : h === "children" ? Hp(r, d) : vE(r, h, d, u);
          }
          switch (l) {
            case "input":
              rb(r, s);
              break;
            case "textarea":
              QC(r, s);
              break;
            case "select":
              var f = r._wrapperState.wasMultiple;
              r._wrapperState.wasMultiple = !!s.multiple;
              var g = s.value;
              g != null ? Sh(r, !!s.multiple, g, !1) : f !== !!s.multiple && (s.defaultValue != null ? Sh(
                r,
                !!s.multiple,
                s.defaultValue,
                !0
              ) : Sh(r, !!s.multiple, s.multiple ? [] : "", !1));
          }
          r[Qp] = s;
        } catch (b) {
          Me(i, i.return, b);
        }
      }
      break;
    case 6:
      if (Sr(t, i), es(i), n & 4) {
        if (i.stateNode === null) throw Error(U(162));
        r = i.stateNode, s = i.memoizedProps;
        try {
          r.nodeValue = s;
        } catch (b) {
          Me(i, i.return, b);
        }
      }
      break;
    case 3:
      if (Sr(t, i), es(i), n & 4 && e !== null && e.memoizedState.isDehydrated) try {
        Gp(t.containerInfo);
      } catch (b) {
        Me(i, i.return, b);
      }
      break;
    case 4:
      Sr(t, i), es(i);
      break;
    case 13:
      Sr(t, i), es(i), r = i.child, r.flags & 8192 && (s = r.memoizedState !== null, r.stateNode.isHidden = s, !s || r.alternate !== null && r.alternate.memoizedState !== null || (QE = De())), n & 4 && Ix(i);
      break;
    case 22:
      if (h = e !== null && e.memoizedState !== null, i.mode & 1 ? (Mn = (u = Mn) || h, Sr(t, i), Mn = u) : Sr(t, i), es(i), n & 8192) {
        if (u = i.memoizedState !== null, (i.stateNode.isHidden = u) && !h && i.mode & 1) for (Z = i, h = i.child; h !== null; ) {
          for (d = Z = h; Z !== null; ) {
            switch (f = Z, g = f.child, f.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                Mp(4, f, f.return);
                break;
              case 1:
                gh(f, f.return);
                var v = f.stateNode;
                if (typeof v.componentWillUnmount == "function") {
                  n = f, e = f.return;
                  try {
                    t = n, v.props = t.memoizedProps, v.state = t.memoizedState, v.componentWillUnmount();
                  } catch (b) {
                    Me(n, e, b);
                  }
                }
                break;
              case 5:
                gh(f, f.return);
                break;
              case 22:
                if (f.memoizedState !== null) {
                  Ox(d);
                  continue;
                }
            }
            g !== null ? (g.return = f, Z = g) : Ox(d);
          }
          h = h.sibling;
        }
        t: for (h = null, d = i; ; ) {
          if (d.tag === 5) {
            if (h === null) {
              h = d;
              try {
                r = d.stateNode, u ? (s = r.style, typeof s.setProperty == "function" ? s.setProperty("display", "none", "important") : s.display = "none") : (l = d.stateNode, c = d.memoizedProps.style, a = c != null && c.hasOwnProperty("display") ? c.display : null, l.style.display = tk("display", a));
              } catch (b) {
                Me(i, i.return, b);
              }
            }
          } else if (d.tag === 6) {
            if (h === null) try {
              d.stateNode.nodeValue = u ? "" : d.memoizedProps;
            } catch (b) {
              Me(i, i.return, b);
            }
          } else if ((d.tag !== 22 && d.tag !== 23 || d.memoizedState === null || d === i) && d.child !== null) {
            d.child.return = d, d = d.child;
            continue;
          }
          if (d === i) break t;
          for (; d.sibling === null; ) {
            if (d.return === null || d.return === i) break t;
            h === d && (h = null), d = d.return;
          }
          h === d && (h = null), d.sibling.return = d.return, d = d.sibling;
        }
      }
      break;
    case 19:
      Sr(t, i), es(i), n & 4 && Ix(i);
      break;
    case 21:
      break;
    default:
      Sr(
        t,
        i
      ), es(i);
  }
}
function es(i) {
  var t = i.flags;
  if (t & 2) {
    try {
      t: {
        for (var e = i.return; e !== null; ) {
          if (CT(e)) {
            var n = e;
            break t;
          }
          e = e.return;
        }
        throw Error(U(160));
      }
      switch (n.tag) {
        case 5:
          var r = n.stateNode;
          n.flags & 32 && (Hp(r, ""), n.flags &= -33);
          var s = Mx(i);
          zb(i, s, r);
          break;
        case 3:
        case 4:
          var a = n.stateNode.containerInfo, l = Mx(i);
          Bb(i, l, a);
          break;
        default:
          throw Error(U(161));
      }
    } catch (c) {
      Me(i, i.return, c);
    }
    i.flags &= -3;
  }
  t & 4096 && (i.flags &= -4097);
}
function n2(i, t, e) {
  Z = i, PT(i);
}
function PT(i, t, e) {
  for (var n = (i.mode & 1) !== 0; Z !== null; ) {
    var r = Z, s = r.child;
    if (r.tag === 22 && n) {
      var a = r.memoizedState !== null || Gy;
      if (!a) {
        var l = r.alternate, c = l !== null && l.memoizedState !== null || Mn;
        l = Gy;
        var u = Mn;
        if (Gy = a, (Mn = c) && !u) for (Z = r; Z !== null; ) a = Z, c = a.child, a.tag === 22 && a.memoizedState !== null ? Rx(r) : c !== null ? (c.return = a, Z = c) : Rx(r);
        for (; s !== null; ) Z = s, PT(s), s = s.sibling;
        Z = r, Gy = l, Mn = u;
      }
      Dx(i);
    } else r.subtreeFlags & 8772 && s !== null ? (s.return = r, Z = s) : Dx(i);
  }
}
function Dx(i) {
  for (; Z !== null; ) {
    var t = Z;
    if (t.flags & 8772) {
      var e = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Mn || Hw(5, t);
            break;
          case 1:
            var n = t.stateNode;
            if (t.flags & 4 && !Mn) if (e === null) n.componentDidMount();
            else {
              var r = t.elementType === t.type ? e.memoizedProps : Cr(t.type, e.memoizedProps);
              n.componentDidUpdate(r, e.memoizedState, n.__reactInternalSnapshotBeforeUpdate);
            }
            var s = t.updateQueue;
            s !== null && mx(t, s, n);
            break;
          case 3:
            var a = t.updateQueue;
            if (a !== null) {
              if (e = null, t.child !== null) switch (t.child.tag) {
                case 5:
                  e = t.child.stateNode;
                  break;
                case 1:
                  e = t.child.stateNode;
              }
              mx(t, a, e);
            }
            break;
          case 5:
            var l = t.stateNode;
            if (e === null && t.flags & 4) {
              e = l;
              var c = t.memoizedProps;
              switch (t.type) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  c.autoFocus && e.focus();
                  break;
                case "img":
                  c.src && (e.src = c.src);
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
                  var d = h.dehydrated;
                  d !== null && Gp(d);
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
            throw Error(U(163));
        }
        Mn || t.flags & 512 && Nb(t);
      } catch (f) {
        Me(t, t.return, f);
      }
    }
    if (t === i) {
      Z = null;
      break;
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, Z = e;
      break;
    }
    Z = t.return;
  }
}
function Ox(i) {
  for (; Z !== null; ) {
    var t = Z;
    if (t === i) {
      Z = null;
      break;
    }
    var e = t.sibling;
    if (e !== null) {
      e.return = t.return, Z = e;
      break;
    }
    Z = t.return;
  }
}
function Rx(i) {
  for (; Z !== null; ) {
    var t = Z;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var e = t.return;
          try {
            Hw(4, t);
          } catch (c) {
            Me(t, e, c);
          }
          break;
        case 1:
          var n = t.stateNode;
          if (typeof n.componentDidMount == "function") {
            var r = t.return;
            try {
              n.componentDidMount();
            } catch (c) {
              Me(t, r, c);
            }
          }
          var s = t.return;
          try {
            Nb(t);
          } catch (c) {
            Me(t, s, c);
          }
          break;
        case 5:
          var a = t.return;
          try {
            Nb(t);
          } catch (c) {
            Me(t, a, c);
          }
      }
    } catch (c) {
      Me(t, t.return, c);
    }
    if (t === i) {
      Z = null;
      break;
    }
    var l = t.sibling;
    if (l !== null) {
      l.return = t.return, Z = l;
      break;
    }
    Z = t.return;
  }
}
var i2 = Math.ceil, I0 = na.ReactCurrentDispatcher, KE = na.ReactCurrentOwner, mr = na.ReactCurrentBatchConfig, Mt = 0, rn = null, ze = null, yn = 0, Li = 0, mh = Fl(0), Xe = 0, ig = null, Hu = 0, $w = 0, qE = 0, Ip = null, li = null, QE = 0, Pf = 1 / 0, Zs = null, D0 = !1, jb = null, kl = null, Xy = !1, Al = null, O0 = 0, Dp = 0, Ub = null, pv = -1, gv = 0;
function Gn() {
  return Mt & 6 ? De() : pv !== -1 ? pv : pv = De();
}
function Tl(i) {
  return i.mode & 1 ? Mt & 2 && yn !== 0 ? yn & -yn : jO.transition !== null ? (gv === 0 && (gv = fk()), gv) : (i = $t, i !== 0 || (i = window.event, i = i === void 0 ? 16 : Ak(i.type)), i) : 1;
}
function qr(i, t, e, n) {
  if (50 < Dp) throw Dp = 0, Ub = null, Error(U(185));
  _y(i, e, n), (!(Mt & 2) || i !== rn) && (i === rn && (!(Mt & 2) && ($w |= e), Xe === 4 && da(i, yn)), di(i, n), e === 1 && Mt === 0 && !(t.mode & 1) && (Pf = De() + 500, zw && Nl()));
}
function di(i, t) {
  var e = i.callbackNode;
  jD(i, t);
  var n = m0(i, i === rn ? yn : 0);
  if (n === 0) e !== null && $_(e), i.callbackNode = null, i.callbackPriority = 0;
  else if (t = n & -n, i.callbackPriority !== t) {
    if (e != null && $_(e), t === 1) i.tag === 0 ? zO(Lx.bind(null, i)) : zk(Lx.bind(null, i)), LO(function() {
      !(Mt & 6) && Nl();
    }), e = null;
    else {
      switch (pk(n)) {
        case 1:
          e = EE;
          break;
        case 4:
          e = hk;
          break;
        case 16:
          e = g0;
          break;
        case 536870912:
          e = dk;
          break;
        default:
          e = g0;
      }
      e = NT(e, MT.bind(null, i));
    }
    i.callbackPriority = t, i.callbackNode = e;
  }
}
function MT(i, t) {
  if (pv = -1, gv = 0, Mt & 6) throw Error(U(327));
  var e = i.callbackNode;
  if (kh() && i.callbackNode !== e) return null;
  var n = m0(i, i === rn ? yn : 0);
  if (n === 0) return null;
  if (n & 30 || n & i.expiredLanes || t) t = R0(i, n);
  else {
    t = n;
    var r = Mt;
    Mt |= 2;
    var s = DT();
    (rn !== i || yn !== t) && (Zs = null, Pf = De() + 500, Nu(i, t));
    do
      try {
        o2();
        break;
      } catch (l) {
        IT(i, l);
      }
    while (!0);
    FE(), I0.current = s, Mt = r, ze !== null ? t = 0 : (rn = null, yn = 0, t = Xe);
  }
  if (t !== 0) {
    if (t === 2 && (r = pb(i), r !== 0 && (n = r, t = Hb(i, r))), t === 1) throw e = ig, Nu(i, 0), da(i, n), di(i, De()), e;
    if (t === 6) da(i, n);
    else {
      if (r = i.current.alternate, !(n & 30) && !r2(r) && (t = R0(i, n), t === 2 && (s = pb(i), s !== 0 && (n = s, t = Hb(i, s))), t === 1)) throw e = ig, Nu(i, 0), da(i, n), di(i, De()), e;
      switch (i.finishedWork = r, i.finishedLanes = n, t) {
        case 0:
        case 1:
          throw Error(U(345));
        case 2:
          Hl(i, li, Zs);
          break;
        case 3:
          if (da(i, n), (n & 130023424) === n && (t = QE + 500 - De(), 10 < t)) {
            if (m0(i, 0) !== 0) break;
            if (r = i.suspendedLanes, (r & n) !== n) {
              Gn(), i.pingedLanes |= i.suspendedLanes & r;
              break;
            }
            i.timeoutHandle = Sb(Hl.bind(null, i, li, Zs), t);
            break;
          }
          Hl(i, li, Zs);
          break;
        case 4:
          if (da(i, n), (n & 4194240) === n) break;
          for (t = i.eventTimes, r = -1; 0 < n; ) {
            var a = 31 - Kr(n);
            s = 1 << a, a = t[a], a > r && (r = a), n &= ~s;
          }
          if (n = r, n = De() - n, n = (120 > n ? 120 : 480 > n ? 480 : 1080 > n ? 1080 : 1920 > n ? 1920 : 3e3 > n ? 3e3 : 4320 > n ? 4320 : 1960 * i2(n / 1960)) - n, 10 < n) {
            i.timeoutHandle = Sb(Hl.bind(null, i, li, Zs), n);
            break;
          }
          Hl(i, li, Zs);
          break;
        case 5:
          Hl(i, li, Zs);
          break;
        default:
          throw Error(U(329));
      }
    }
  }
  return di(i, De()), i.callbackNode === e ? MT.bind(null, i) : null;
}
function Hb(i, t) {
  var e = Ip;
  return i.current.memoizedState.isDehydrated && (Nu(i, t).flags |= 256), i = R0(i, t), i !== 2 && (t = li, li = e, t !== null && $b(t)), i;
}
function $b(i) {
  li === null ? li = i : li.push.apply(li, i);
}
function r2(i) {
  for (var t = i; ; ) {
    if (t.flags & 16384) {
      var e = t.updateQueue;
      if (e !== null && (e = e.stores, e !== null)) for (var n = 0; n < e.length; n++) {
        var r = e[n], s = r.getSnapshot;
        r = r.value;
        try {
          if (!Qr(s(), r)) return !1;
        } catch {
          return !1;
        }
      }
    }
    if (e = t.child, t.subtreeFlags & 16384 && e !== null) e.return = t, t = e;
    else {
      if (t === i) break;
      for (; t.sibling === null; ) {
        if (t.return === null || t.return === i) return !0;
        t = t.return;
      }
      t.sibling.return = t.return, t = t.sibling;
    }
  }
  return !0;
}
function da(i, t) {
  for (t &= ~qE, t &= ~$w, i.suspendedLanes |= t, i.pingedLanes &= ~t, i = i.expirationTimes; 0 < t; ) {
    var e = 31 - Kr(t), n = 1 << e;
    i[e] = -1, t &= ~n;
  }
}
function Lx(i) {
  if (Mt & 6) throw Error(U(327));
  kh();
  var t = m0(i, 0);
  if (!(t & 1)) return di(i, De()), null;
  var e = R0(i, t);
  if (i.tag !== 0 && e === 2) {
    var n = pb(i);
    n !== 0 && (t = n, e = Hb(i, n));
  }
  if (e === 1) throw e = ig, Nu(i, 0), da(i, t), di(i, De()), e;
  if (e === 6) throw Error(U(345));
  return i.finishedWork = i.current.alternate, i.finishedLanes = t, Hl(i, li, Zs), di(i, De()), null;
}
function ZE(i, t) {
  var e = Mt;
  Mt |= 1;
  try {
    return i(t);
  } finally {
    Mt = e, Mt === 0 && (Pf = De() + 500, zw && Nl());
  }
}
function $u(i) {
  Al !== null && Al.tag === 0 && !(Mt & 6) && kh();
  var t = Mt;
  Mt |= 1;
  var e = mr.transition, n = $t;
  try {
    if (mr.transition = null, $t = 1, i) return i();
  } finally {
    $t = n, mr.transition = e, Mt = t, !(Mt & 6) && Nl();
  }
}
function JE() {
  Li = mh.current, ae(mh);
}
function Nu(i, t) {
  i.finishedWork = null, i.finishedLanes = 0;
  var e = i.timeoutHandle;
  if (e !== -1 && (i.timeoutHandle = -1, RO(e)), ze !== null) for (e = ze.return; e !== null; ) {
    var n = e;
    switch (OE(n), n.tag) {
      case 1:
        n = n.type.childContextTypes, n != null && b0();
        break;
      case 3:
        kf(), ae(ui), ae(On), HE();
        break;
      case 5:
        UE(n);
        break;
      case 4:
        kf();
        break;
      case 13:
        ae(Se);
        break;
      case 19:
        ae(Se);
        break;
      case 10:
        NE(n.type._context);
        break;
      case 22:
      case 23:
        JE();
    }
    e = e.return;
  }
  if (rn = i, ze = i = Pl(i.current, null), yn = Li = t, Xe = 0, ig = null, qE = $w = Hu = 0, li = Ip = null, Jl !== null) {
    for (t = 0; t < Jl.length; t++) if (e = Jl[t], n = e.interleaved, n !== null) {
      e.interleaved = null;
      var r = n.next, s = e.pending;
      if (s !== null) {
        var a = s.next;
        s.next = r, n.next = a;
      }
      e.pending = n;
    }
    Jl = null;
  }
  return i;
}
function IT(i, t) {
  do {
    var e = ze;
    try {
      if (FE(), hv.current = M0, P0) {
        for (var n = Ee.memoizedState; n !== null; ) {
          var r = n.queue;
          r !== null && (r.pending = null), n = n.next;
        }
        P0 = !1;
      }
      if (Uu = 0, nn = We = Ee = null, Pp = !1, tg = 0, KE.current = null, e === null || e.return === null) {
        Xe = 1, ig = t, ze = null;
        break;
      }
      t: {
        var s = i, a = e.return, l = e, c = t;
        if (t = yn, l.flags |= 32768, c !== null && typeof c == "object" && typeof c.then == "function") {
          var u = c, h = l, d = h.tag;
          if (!(h.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var f = h.alternate;
            f ? (h.updateQueue = f.updateQueue, h.memoizedState = f.memoizedState, h.lanes = f.lanes) : (h.updateQueue = null, h.memoizedState = null);
          }
          var g = Sx(a);
          if (g !== null) {
            g.flags &= -257, Ex(g, a, l, s, t), g.mode & 1 && bx(s, u, t), t = g, c = u;
            var v = t.updateQueue;
            if (v === null) {
              var b = /* @__PURE__ */ new Set();
              b.add(c), t.updateQueue = b;
            } else v.add(c);
            break t;
          } else {
            if (!(t & 1)) {
              bx(s, u, t), t_();
              break t;
            }
            c = Error(U(426));
          }
        } else if (pe && l.mode & 1) {
          var E = Sx(a);
          if (E !== null) {
            !(E.flags & 65536) && (E.flags |= 256), Ex(E, a, l, s, t), RE(Tf(c, l));
            break t;
          }
        }
        s = c = Tf(c, l), Xe !== 4 && (Xe = 2), Ip === null ? Ip = [s] : Ip.push(s), s = a;
        do {
          switch (s.tag) {
            case 3:
              s.flags |= 65536, t &= -t, s.lanes |= t;
              var w = pT(s, c, t);
              gx(s, w);
              break t;
            case 1:
              l = c;
              var A = s.type, S = s.stateNode;
              if (!(s.flags & 128) && (typeof A.getDerivedStateFromError == "function" || S !== null && typeof S.componentDidCatch == "function" && (kl === null || !kl.has(S)))) {
                s.flags |= 65536, t &= -t, s.lanes |= t;
                var x = gT(s, l, t);
                gx(s, x);
                break t;
              }
          }
          s = s.return;
        } while (s !== null);
      }
      RT(e);
    } catch (T) {
      t = T, ze === e && e !== null && (ze = e = e.return);
      continue;
    }
    break;
  } while (!0);
}
function DT() {
  var i = I0.current;
  return I0.current = M0, i === null ? M0 : i;
}
function t_() {
  (Xe === 0 || Xe === 3 || Xe === 2) && (Xe = 4), rn === null || !(Hu & 268435455) && !($w & 268435455) || da(rn, yn);
}
function R0(i, t) {
  var e = Mt;
  Mt |= 2;
  var n = DT();
  (rn !== i || yn !== t) && (Zs = null, Nu(i, t));
  do
    try {
      s2();
      break;
    } catch (r) {
      IT(i, r);
    }
  while (!0);
  if (FE(), Mt = e, I0.current = n, ze !== null) throw Error(U(261));
  return rn = null, yn = 0, Xe;
}
function s2() {
  for (; ze !== null; ) OT(ze);
}
function o2() {
  for (; ze !== null && !ID(); ) OT(ze);
}
function OT(i) {
  var t = FT(i.alternate, i, Li);
  i.memoizedProps = i.pendingProps, t === null ? RT(i) : ze = t, KE.current = null;
}
function RT(i) {
  var t = i;
  do {
    var e = t.alternate;
    if (i = t.return, t.flags & 32768) {
      if (e = JO(e, t), e !== null) {
        e.flags &= 32767, ze = e;
        return;
      }
      if (i !== null) i.flags |= 32768, i.subtreeFlags = 0, i.deletions = null;
      else {
        Xe = 6, ze = null;
        return;
      }
    } else if (e = ZO(e, t, Li), e !== null) {
      ze = e;
      return;
    }
    if (t = t.sibling, t !== null) {
      ze = t;
      return;
    }
    ze = t = i;
  } while (t !== null);
  Xe === 0 && (Xe = 5);
}
function Hl(i, t, e) {
  var n = $t, r = mr.transition;
  try {
    mr.transition = null, $t = 1, a2(i, t, e, n);
  } finally {
    mr.transition = r, $t = n;
  }
  return null;
}
function a2(i, t, e, n) {
  do
    kh();
  while (Al !== null);
  if (Mt & 6) throw Error(U(327));
  e = i.finishedWork;
  var r = i.finishedLanes;
  if (e === null) return null;
  if (i.finishedWork = null, i.finishedLanes = 0, e === i.current) throw Error(U(177));
  i.callbackNode = null, i.callbackPriority = 0;
  var s = e.lanes | e.childLanes;
  if (UD(i, s), i === rn && (ze = rn = null, yn = 0), !(e.subtreeFlags & 2064) && !(e.flags & 2064) || Xy || (Xy = !0, NT(g0, function() {
    return kh(), null;
  })), s = (e.flags & 15990) !== 0, e.subtreeFlags & 15990 || s) {
    s = mr.transition, mr.transition = null;
    var a = $t;
    $t = 1;
    var l = Mt;
    Mt |= 4, KE.current = null, e2(i, e), TT(e, i), kO(Ab), y0 = !!wb, Ab = wb = null, i.current = e, n2(e), DD(), Mt = l, $t = a, mr.transition = s;
  } else i.current = e;
  if (Xy && (Xy = !1, Al = i, O0 = r), s = i.pendingLanes, s === 0 && (kl = null), LD(e.stateNode), di(i, De()), t !== null) for (n = i.onRecoverableError, e = 0; e < t.length; e++) r = t[e], n(r.value, { componentStack: r.stack, digest: r.digest });
  if (D0) throw D0 = !1, i = jb, jb = null, i;
  return O0 & 1 && i.tag !== 0 && kh(), s = i.pendingLanes, s & 1 ? i === Ub ? Dp++ : (Dp = 0, Ub = i) : Dp = 0, Nl(), null;
}
function kh() {
  if (Al !== null) {
    var i = pk(O0), t = mr.transition, e = $t;
    try {
      if (mr.transition = null, $t = 16 > i ? 16 : i, Al === null) var n = !1;
      else {
        if (i = Al, Al = null, O0 = 0, Mt & 6) throw Error(U(331));
        var r = Mt;
        for (Mt |= 4, Z = i.current; Z !== null; ) {
          var s = Z, a = s.child;
          if (Z.flags & 16) {
            var l = s.deletions;
            if (l !== null) {
              for (var c = 0; c < l.length; c++) {
                var u = l[c];
                for (Z = u; Z !== null; ) {
                  var h = Z;
                  switch (h.tag) {
                    case 0:
                    case 11:
                    case 15:
                      Mp(8, h, s);
                  }
                  var d = h.child;
                  if (d !== null) d.return = h, Z = d;
                  else for (; Z !== null; ) {
                    h = Z;
                    var f = h.sibling, g = h.return;
                    if (xT(h), h === u) {
                      Z = null;
                      break;
                    }
                    if (f !== null) {
                      f.return = g, Z = f;
                      break;
                    }
                    Z = g;
                  }
                }
              }
              var v = s.alternate;
              if (v !== null) {
                var b = v.child;
                if (b !== null) {
                  v.child = null;
                  do {
                    var E = b.sibling;
                    b.sibling = null, b = E;
                  } while (b !== null);
                }
              }
              Z = s;
            }
          }
          if (s.subtreeFlags & 2064 && a !== null) a.return = s, Z = a;
          else t: for (; Z !== null; ) {
            if (s = Z, s.flags & 2048) switch (s.tag) {
              case 0:
              case 11:
              case 15:
                Mp(9, s, s.return);
            }
            var w = s.sibling;
            if (w !== null) {
              w.return = s.return, Z = w;
              break t;
            }
            Z = s.return;
          }
        }
        var A = i.current;
        for (Z = A; Z !== null; ) {
          a = Z;
          var S = a.child;
          if (a.subtreeFlags & 2064 && S !== null) S.return = a, Z = S;
          else t: for (a = A; Z !== null; ) {
            if (l = Z, l.flags & 2048) try {
              switch (l.tag) {
                case 0:
                case 11:
                case 15:
                  Hw(9, l);
              }
            } catch (T) {
              Me(l, l.return, T);
            }
            if (l === a) {
              Z = null;
              break t;
            }
            var x = l.sibling;
            if (x !== null) {
              x.return = l.return, Z = x;
              break t;
            }
            Z = l.return;
          }
        }
        if (Mt = r, Nl(), Us && typeof Us.onPostCommitFiberRoot == "function") try {
          Us.onPostCommitFiberRoot(Rw, i);
        } catch {
        }
        n = !0;
      }
      return n;
    } finally {
      $t = e, mr.transition = t;
    }
  }
  return !1;
}
function Fx(i, t, e) {
  t = Tf(e, t), t = pT(i, t, 1), i = Cl(i, t, 1), t = Gn(), i !== null && (_y(i, 1, t), di(i, t));
}
function Me(i, t, e) {
  if (i.tag === 3) Fx(i, i, e);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      Fx(t, i, e);
      break;
    } else if (t.tag === 1) {
      var n = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof n.componentDidCatch == "function" && (kl === null || !kl.has(n))) {
        i = Tf(e, i), i = gT(t, i, 1), t = Cl(t, i, 1), i = Gn(), t !== null && (_y(t, 1, i), di(t, i));
        break;
      }
    }
    t = t.return;
  }
}
function l2(i, t, e) {
  var n = i.pingCache;
  n !== null && n.delete(t), t = Gn(), i.pingedLanes |= i.suspendedLanes & e, rn === i && (yn & e) === e && (Xe === 4 || Xe === 3 && (yn & 130023424) === yn && 500 > De() - QE ? Nu(i, 0) : qE |= e), di(i, t);
}
function LT(i, t) {
  t === 0 && (i.mode & 1 ? (t = Ny, Ny <<= 1, !(Ny & 130023424) && (Ny = 4194304)) : t = 1);
  var e = Gn();
  i = Zo(i, t), i !== null && (_y(i, t, e), di(i, e));
}
function c2(i) {
  var t = i.memoizedState, e = 0;
  t !== null && (e = t.retryLane), LT(i, e);
}
function u2(i, t) {
  var e = 0;
  switch (i.tag) {
    case 13:
      var n = i.stateNode, r = i.memoizedState;
      r !== null && (e = r.retryLane);
      break;
    case 19:
      n = i.stateNode;
      break;
    default:
      throw Error(U(314));
  }
  n !== null && n.delete(t), LT(i, e);
}
var FT;
FT = function(i, t, e) {
  if (i !== null) if (i.memoizedProps !== t.pendingProps || ui.current) ci = !0;
  else {
    if (!(i.lanes & e) && !(t.flags & 128)) return ci = !1, QO(i, t, e);
    ci = !!(i.flags & 131072);
  }
  else ci = !1, pe && t.flags & 1048576 && jk(t, _0, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var n = t.type;
      fv(i, t), i = t.pendingProps;
      var r = _f(t, On.current);
      Ch(t, e), r = VE(null, t, n, i, r, e);
      var s = WE();
      return t.flags |= 1, typeof r == "object" && r !== null && typeof r.render == "function" && r.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, hi(n) ? (s = !0, S0(t)) : s = !1, t.memoizedState = r.state !== null && r.state !== void 0 ? r.state : null, zE(t), r.updater = Uw, t.stateNode = r, r._reactInternals = t, Pb(t, n, i, e), t = Db(null, t, n, !0, s, e)) : (t.tag = 0, pe && s && DE(t), Vn(null, t, r, e), t = t.child), t;
    case 16:
      n = t.elementType;
      t: {
        switch (fv(i, t), i = t.pendingProps, r = n._init, n = r(n._payload), t.type = n, r = t.tag = d2(n), i = Cr(n, i), r) {
          case 0:
            t = Ib(null, t, n, i, e);
            break t;
          case 1:
            t = Cx(null, t, n, i, e);
            break t;
          case 11:
            t = _x(null, t, n, i, e);
            break t;
          case 14:
            t = xx(null, t, n, Cr(n.type, i), e);
            break t;
        }
        throw Error(U(
          306,
          n,
          ""
        ));
      }
      return t;
    case 0:
      return n = t.type, r = t.pendingProps, r = t.elementType === n ? r : Cr(n, r), Ib(i, t, n, r, e);
    case 1:
      return n = t.type, r = t.pendingProps, r = t.elementType === n ? r : Cr(n, r), Cx(i, t, n, r, e);
    case 3:
      t: {
        if (wT(t), i === null) throw Error(U(387));
        n = t.pendingProps, s = t.memoizedState, r = s.element, Gk(i, t), k0(t, n, null, e);
        var a = t.memoizedState;
        if (n = a.element, s.isDehydrated) if (s = { element: n, isDehydrated: !1, cache: a.cache, pendingSuspenseBoundaries: a.pendingSuspenseBoundaries, transitions: a.transitions }, t.updateQueue.baseState = s, t.memoizedState = s, t.flags & 256) {
          r = Tf(Error(U(423)), t), t = kx(i, t, n, e, r);
          break t;
        } else if (n !== r) {
          r = Tf(Error(U(424)), t), t = kx(i, t, n, e, r);
          break t;
        } else for (Ui = xl(t.stateNode.containerInfo.firstChild), Hi = t, pe = !0, Gr = null, e = Vk(t, null, n, e), t.child = e; e; ) e.flags = e.flags & -3 | 4096, e = e.sibling;
        else {
          if (xf(), n === r) {
            t = Jo(i, t, e);
            break t;
          }
          Vn(i, t, n, e);
        }
        t = t.child;
      }
      return t;
    case 5:
      return Xk(t), i === null && Cb(t), n = t.type, r = t.pendingProps, s = i !== null ? i.memoizedProps : null, a = r.children, bb(n, r) ? a = null : s !== null && bb(n, s) && (t.flags |= 32), vT(i, t), Vn(i, t, a, e), t.child;
    case 6:
      return i === null && Cb(t), null;
    case 13:
      return AT(i, t, e);
    case 4:
      return jE(t, t.stateNode.containerInfo), n = t.pendingProps, i === null ? t.child = Cf(t, null, n, e) : Vn(i, t, n, e), t.child;
    case 11:
      return n = t.type, r = t.pendingProps, r = t.elementType === n ? r : Cr(n, r), _x(i, t, n, r, e);
    case 7:
      return Vn(i, t, t.pendingProps, e), t.child;
    case 8:
      return Vn(i, t, t.pendingProps.children, e), t.child;
    case 12:
      return Vn(i, t, t.pendingProps.children, e), t.child;
    case 10:
      t: {
        if (n = t.type._context, r = t.pendingProps, s = t.memoizedProps, a = r.value, ne(x0, n._currentValue), n._currentValue = a, s !== null) if (Qr(s.value, a)) {
          if (s.children === r.children && !ui.current) {
            t = Jo(i, t, e);
            break t;
          }
        } else for (s = t.child, s !== null && (s.return = t); s !== null; ) {
          var l = s.dependencies;
          if (l !== null) {
            a = s.child;
            for (var c = l.firstContext; c !== null; ) {
              if (c.context === n) {
                if (s.tag === 1) {
                  c = Xo(-1, e & -e), c.tag = 2;
                  var u = s.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var h = u.pending;
                    h === null ? c.next = c : (c.next = h.next, h.next = c), u.pending = c;
                  }
                }
                s.lanes |= e, c = s.alternate, c !== null && (c.lanes |= e), kb(
                  s.return,
                  e,
                  t
                ), l.lanes |= e;
                break;
              }
              c = c.next;
            }
          } else if (s.tag === 10) a = s.type === t.type ? null : s.child;
          else if (s.tag === 18) {
            if (a = s.return, a === null) throw Error(U(341));
            a.lanes |= e, l = a.alternate, l !== null && (l.lanes |= e), kb(a, e, t), a = s.sibling;
          } else a = s.child;
          if (a !== null) a.return = s;
          else for (a = s; a !== null; ) {
            if (a === t) {
              a = null;
              break;
            }
            if (s = a.sibling, s !== null) {
              s.return = a.return, a = s;
              break;
            }
            a = a.return;
          }
          s = a;
        }
        Vn(i, t, r.children, e), t = t.child;
      }
      return t;
    case 9:
      return r = t.type, n = t.pendingProps.children, Ch(t, e), r = wr(r), n = n(r), t.flags |= 1, Vn(i, t, n, e), t.child;
    case 14:
      return n = t.type, r = Cr(n, t.pendingProps), r = Cr(n.type, r), xx(i, t, n, r, e);
    case 15:
      return mT(i, t, t.type, t.pendingProps, e);
    case 17:
      return n = t.type, r = t.pendingProps, r = t.elementType === n ? r : Cr(n, r), fv(i, t), t.tag = 1, hi(n) ? (i = !0, S0(t)) : i = !1, Ch(t, e), fT(t, n, r), Pb(t, n, r, e), Db(null, t, n, !0, i, e);
    case 19:
      return bT(i, t, e);
    case 22:
      return yT(i, t, e);
  }
  throw Error(U(156, t.tag));
};
function NT(i, t) {
  return uk(i, t);
}
function h2(i, t, e, n) {
  this.tag = i, this.key = e, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = n, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function gr(i, t, e, n) {
  return new h2(i, t, e, n);
}
function e_(i) {
  return i = i.prototype, !(!i || !i.isReactComponent);
}
function d2(i) {
  if (typeof i == "function") return e_(i) ? 1 : 0;
  if (i != null) {
    if (i = i.$$typeof, i === AE) return 11;
    if (i === bE) return 14;
  }
  return 2;
}
function Pl(i, t) {
  var e = i.alternate;
  return e === null ? (e = gr(i.tag, t, i.key, i.mode), e.elementType = i.elementType, e.type = i.type, e.stateNode = i.stateNode, e.alternate = i, i.alternate = e) : (e.pendingProps = t, e.type = i.type, e.flags = 0, e.subtreeFlags = 0, e.deletions = null), e.flags = i.flags & 14680064, e.childLanes = i.childLanes, e.lanes = i.lanes, e.child = i.child, e.memoizedProps = i.memoizedProps, e.memoizedState = i.memoizedState, e.updateQueue = i.updateQueue, t = i.dependencies, e.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, e.sibling = i.sibling, e.index = i.index, e.ref = i.ref, e;
}
function mv(i, t, e, n, r, s) {
  var a = 2;
  if (n = i, typeof i == "function") e_(i) && (a = 1);
  else if (typeof i == "string") a = 5;
  else t: switch (i) {
    case oh:
      return Bu(e.children, r, s, t);
    case wE:
      a = 8, r |= 8;
      break;
    case JA:
      return i = gr(12, e, t, r | 2), i.elementType = JA, i.lanes = s, i;
    case tb:
      return i = gr(13, e, t, r), i.elementType = tb, i.lanes = s, i;
    case eb:
      return i = gr(19, e, t, r), i.elementType = eb, i.lanes = s, i;
    case XC:
      return Vw(e, r, s, t);
    default:
      if (typeof i == "object" && i !== null) switch (i.$$typeof) {
        case WC:
          a = 10;
          break t;
        case GC:
          a = 9;
          break t;
        case AE:
          a = 11;
          break t;
        case bE:
          a = 14;
          break t;
        case aa:
          a = 16, n = null;
          break t;
      }
      throw Error(U(130, i == null ? i : typeof i, ""));
  }
  return t = gr(a, e, t, r), t.elementType = i, t.type = n, t.lanes = s, t;
}
function Bu(i, t, e, n) {
  return i = gr(7, i, n, t), i.lanes = e, i;
}
function Vw(i, t, e, n) {
  return i = gr(22, i, n, t), i.elementType = XC, i.lanes = e, i.stateNode = { isHidden: !1 }, i;
}
function LA(i, t, e) {
  return i = gr(6, i, null, t), i.lanes = e, i;
}
function FA(i, t, e) {
  return t = gr(4, i.children !== null ? i.children : [], i.key, t), t.lanes = e, t.stateNode = { containerInfo: i.containerInfo, pendingChildren: null, implementation: i.implementation }, t;
}
function f2(i, t, e, n, r) {
  this.tag = t, this.containerInfo = i, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = mA(0), this.expirationTimes = mA(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = mA(0), this.identifierPrefix = n, this.onRecoverableError = r, this.mutableSourceEagerHydrationData = null;
}
function n_(i, t, e, n, r, s, a, l, c) {
  return i = new f2(i, t, e, l, c), t === 1 ? (t = 1, s === !0 && (t |= 8)) : t = 0, s = gr(3, null, null, t), i.current = s, s.stateNode = i, s.memoizedState = { element: n, isDehydrated: e, cache: null, transitions: null, pendingSuspenseBoundaries: null }, zE(s), i;
}
function p2(i, t, e) {
  var n = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: sh, key: n == null ? null : "" + n, children: i, containerInfo: t, implementation: e };
}
function BT(i) {
  if (!i) return Il;
  i = i._reactInternals;
  t: {
    if (qu(i) !== i || i.tag !== 1) throw Error(U(170));
    var t = i;
    do {
      switch (t.tag) {
        case 3:
          t = t.stateNode.context;
          break t;
        case 1:
          if (hi(t.type)) {
            t = t.stateNode.__reactInternalMemoizedMergedChildContext;
            break t;
          }
      }
      t = t.return;
    } while (t !== null);
    throw Error(U(171));
  }
  if (i.tag === 1) {
    var e = i.type;
    if (hi(e)) return Bk(i, e, t);
  }
  return t;
}
function zT(i, t, e, n, r, s, a, l, c) {
  return i = n_(e, n, !0, i, r, s, a, l, c), i.context = BT(null), e = i.current, n = Gn(), r = Tl(e), s = Xo(n, r), s.callback = t ?? null, Cl(e, s, r), i.current.lanes = r, _y(i, r, n), di(i, n), i;
}
function Ww(i, t, e, n) {
  var r = t.current, s = Gn(), a = Tl(r);
  return e = BT(e), t.context === null ? t.context = e : t.pendingContext = e, t = Xo(s, a), t.payload = { element: i }, n = n === void 0 ? null : n, n !== null && (t.callback = n), i = Cl(r, t, a), i !== null && (qr(i, r, a, s), uv(i, r, a)), a;
}
function L0(i) {
  if (i = i.current, !i.child) return null;
  switch (i.child.tag) {
    case 5:
      return i.child.stateNode;
    default:
      return i.child.stateNode;
  }
}
function Nx(i, t) {
  if (i = i.memoizedState, i !== null && i.dehydrated !== null) {
    var e = i.retryLane;
    i.retryLane = e !== 0 && e < t ? e : t;
  }
}
function i_(i, t) {
  Nx(i, t), (i = i.alternate) && Nx(i, t);
}
function g2() {
  return null;
}
var jT = typeof reportError == "function" ? reportError : function(i) {
  console.error(i);
};
function r_(i) {
  this._internalRoot = i;
}
Gw.prototype.render = r_.prototype.render = function(i) {
  var t = this._internalRoot;
  if (t === null) throw Error(U(409));
  Ww(i, t, null, null);
};
Gw.prototype.unmount = r_.prototype.unmount = function() {
  var i = this._internalRoot;
  if (i !== null) {
    this._internalRoot = null;
    var t = i.containerInfo;
    $u(function() {
      Ww(null, i, null, null);
    }), t[Qo] = null;
  }
};
function Gw(i) {
  this._internalRoot = i;
}
Gw.prototype.unstable_scheduleHydration = function(i) {
  if (i) {
    var t = yk();
    i = { blockedOn: null, target: i, priority: t };
    for (var e = 0; e < ha.length && t !== 0 && t < ha[e].priority; e++) ;
    ha.splice(e, 0, i), e === 0 && wk(i);
  }
};
function s_(i) {
  return !(!i || i.nodeType !== 1 && i.nodeType !== 9 && i.nodeType !== 11);
}
function Xw(i) {
  return !(!i || i.nodeType !== 1 && i.nodeType !== 9 && i.nodeType !== 11 && (i.nodeType !== 8 || i.nodeValue !== " react-mount-point-unstable "));
}
function Bx() {
}
function m2(i, t, e, n, r) {
  if (r) {
    if (typeof n == "function") {
      var s = n;
      n = function() {
        var u = L0(a);
        s.call(u);
      };
    }
    var a = zT(t, n, i, 0, null, !1, !1, "", Bx);
    return i._reactRootContainer = a, i[Qo] = a.current, Kp(i.nodeType === 8 ? i.parentNode : i), $u(), a;
  }
  for (; r = i.lastChild; ) i.removeChild(r);
  if (typeof n == "function") {
    var l = n;
    n = function() {
      var u = L0(c);
      l.call(u);
    };
  }
  var c = n_(i, 0, !1, null, null, !1, !1, "", Bx);
  return i._reactRootContainer = c, i[Qo] = c.current, Kp(i.nodeType === 8 ? i.parentNode : i), $u(function() {
    Ww(t, c, e, n);
  }), c;
}
function Yw(i, t, e, n, r) {
  var s = e._reactRootContainer;
  if (s) {
    var a = s;
    if (typeof r == "function") {
      var l = r;
      r = function() {
        var c = L0(a);
        l.call(c);
      };
    }
    Ww(t, a, i, r);
  } else a = m2(e, t, i, r, n);
  return L0(a);
}
gk = function(i) {
  switch (i.tag) {
    case 3:
      var t = i.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var e = Jf(t.pendingLanes);
        e !== 0 && (_E(t, e | 1), di(t, De()), !(Mt & 6) && (Pf = De() + 500, Nl()));
      }
      break;
    case 13:
      $u(function() {
        var n = Zo(i, 1);
        if (n !== null) {
          var r = Gn();
          qr(n, i, 1, r);
        }
      }), i_(i, 1);
  }
};
xE = function(i) {
  if (i.tag === 13) {
    var t = Zo(i, 134217728);
    if (t !== null) {
      var e = Gn();
      qr(t, i, 134217728, e);
    }
    i_(i, 134217728);
  }
};
mk = function(i) {
  if (i.tag === 13) {
    var t = Tl(i), e = Zo(i, t);
    if (e !== null) {
      var n = Gn();
      qr(e, i, t, n);
    }
    i_(i, t);
  }
};
yk = function() {
  return $t;
};
vk = function(i, t) {
  var e = $t;
  try {
    return $t = i, t();
  } finally {
    $t = e;
  }
};
hb = function(i, t, e) {
  switch (t) {
    case "input":
      if (rb(i, e), t = e.name, e.type === "radio" && t != null) {
        for (e = i; e.parentNode; ) e = e.parentNode;
        for (e = e.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < e.length; t++) {
          var n = e[t];
          if (n !== i && n.form === i.form) {
            var r = Bw(n);
            if (!r) throw Error(U(90));
            KC(n), rb(n, r);
          }
        }
      }
      break;
    case "textarea":
      QC(i, e);
      break;
    case "select":
      t = e.value, t != null && Sh(i, !!e.multiple, t, !1);
  }
};
rk = ZE;
sk = $u;
var y2 = { usingClientEntryPoint: !1, Events: [Cy, uh, Bw, nk, ik, ZE] }, Xf = { findFiberByHostInstance: Zl, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, v2 = { bundleType: Xf.bundleType, version: Xf.version, rendererPackageName: Xf.rendererPackageName, rendererConfig: Xf.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: na.ReactCurrentDispatcher, findHostInstanceByFiber: function(i) {
  return i = lk(i), i === null ? null : i.stateNode;
}, findFiberByHostInstance: Xf.findFiberByHostInstance || g2, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Yy = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Yy.isDisabled && Yy.supportsFiber) try {
    Rw = Yy.inject(v2), Us = Yy;
  } catch {
  }
}
Gi.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = y2;
Gi.createPortal = function(i, t) {
  var e = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!s_(t)) throw Error(U(200));
  return p2(i, t, null, e);
};
Gi.createRoot = function(i, t) {
  if (!s_(i)) throw Error(U(299));
  var e = !1, n = "", r = jT;
  return t != null && (t.unstable_strictMode === !0 && (e = !0), t.identifierPrefix !== void 0 && (n = t.identifierPrefix), t.onRecoverableError !== void 0 && (r = t.onRecoverableError)), t = n_(i, 1, !1, null, null, e, !1, n, r), i[Qo] = t.current, Kp(i.nodeType === 8 ? i.parentNode : i), new r_(t);
};
Gi.findDOMNode = function(i) {
  if (i == null) return null;
  if (i.nodeType === 1) return i;
  var t = i._reactInternals;
  if (t === void 0)
    throw typeof i.render == "function" ? Error(U(188)) : (i = Object.keys(i).join(","), Error(U(268, i)));
  return i = lk(t), i = i === null ? null : i.stateNode, i;
};
Gi.flushSync = function(i) {
  return $u(i);
};
Gi.hydrate = function(i, t, e) {
  if (!Xw(t)) throw Error(U(200));
  return Yw(null, i, t, !0, e);
};
Gi.hydrateRoot = function(i, t, e) {
  if (!s_(i)) throw Error(U(405));
  var n = e != null && e.hydratedSources || null, r = !1, s = "", a = jT;
  if (e != null && (e.unstable_strictMode === !0 && (r = !0), e.identifierPrefix !== void 0 && (s = e.identifierPrefix), e.onRecoverableError !== void 0 && (a = e.onRecoverableError)), t = zT(t, null, i, 1, e ?? null, r, !1, s, a), i[Qo] = t.current, Kp(i), n) for (i = 0; i < n.length; i++) e = n[i], r = e._getVersion, r = r(e._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [e, r] : t.mutableSourceEagerHydrationData.push(
    e,
    r
  );
  return new Gw(t);
};
Gi.render = function(i, t, e) {
  if (!Xw(t)) throw Error(U(200));
  return Yw(null, i, t, !1, e);
};
Gi.unmountComponentAtNode = function(i) {
  if (!Xw(i)) throw Error(U(40));
  return i._reactRootContainer ? ($u(function() {
    Yw(null, null, i, !1, function() {
      i._reactRootContainer = null, i[Qo] = null;
    });
  }), !0) : !1;
};
Gi.unstable_batchedUpdates = ZE;
Gi.unstable_renderSubtreeIntoContainer = function(i, t, e, n) {
  if (!Xw(e)) throw Error(U(200));
  if (i == null || i._reactInternals === void 0) throw Error(U(38));
  return Yw(i, t, e, !1, n);
};
Gi.version = "18.3.1-next-f1338f8080-20240426";
function UT() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(UT);
    } catch (i) {
      console.error(i);
    }
}
UT(), UC.exports = Gi;
var w2 = UC.exports, HT, zx = w2;
HT = zx.createRoot, zx.hydrateRoot;
const Ni = typeof process == "object" && process + "" == "[object process]" && !process.versions.nw && !(process.versions.electron && process.type && process.type !== "browser"), js = [1 / 0, 1 / 0, -1 / 0, -1 / 0], ec = new Float32Array(js), Vb = [1e-3, 0, 0, 1e-3, 0, 0], $n = "http://www.w3.org/2000/svg", Ri = {
  ANY: 1,
  DISPLAY: 2,
  PRINT: 4,
  ANNOTATIONS_FORMS: 16,
  ANNOTATIONS_STORAGE: 32,
  ANNOTATIONS_DISABLE: 64,
  IS_EDITING: 128,
  OPLIST: 256
}, fa = {
  DISABLE: 0,
  ENABLE: 1,
  ENABLE_FORMS: 2,
  ENABLE_STORAGE: 3
}, yh = "pdfjs_internal_id_", Mf = "pdfjs_internal_editor_", vt = {
  DISABLE: -1,
  NONE: 0,
  FREETEXT: 3,
  HIGHLIGHT: 9,
  STAMP: 13,
  INK: 15,
  POPUP: 16,
  SIGNATURE: 101,
  COMMENT: 102
}, Tt = {
  RESIZE: 1,
  CREATE: 2,
  FREETEXT_SIZE: 11,
  FREETEXT_COLOR: 12,
  FREETEXT_OPACITY: 13,
  INK_COLOR: 21,
  INK_THICKNESS: 22,
  INK_OPACITY: 23,
  INK_COLOR_AND_OPACITY: 24,
  HIGHLIGHT_COLOR: 31,
  HIGHLIGHT_THICKNESS: 32,
  HIGHLIGHT_FREE: 33,
  HIGHLIGHT_SHOW_ALL: 34,
  DRAW_STEP: 41
}, A2 = {
  PRINT: 4,
  MODIFY_CONTENTS: 8,
  COPY: 16,
  MODIFY_ANNOTATIONS: 32,
  FILL_INTERACTIVE_FORMS: 256,
  COPY_FOR_ACCESSIBILITY: 512,
  ASSEMBLE: 1024,
  PRINT_HIGH_QUALITY: 2048
}, Ue = {
  FILL: 0,
  STROKE: 1,
  FILL_STROKE: 2,
  INVISIBLE: 3,
  FILL_STROKE_MASK: 3,
  ADD_TO_PATH_FLAG: 4
}, yv = {
  GRAYSCALE_1BPP: 1,
  RGB_24BPP: 2,
  RGBA_32BPP: 3
}, ye = {
  TEXT: 1,
  LINK: 2,
  FREETEXT: 3,
  LINE: 4,
  SQUARE: 5,
  CIRCLE: 6,
  POLYGON: 7,
  POLYLINE: 8,
  HIGHLIGHT: 9,
  UNDERLINE: 10,
  SQUIGGLY: 11,
  STRIKEOUT: 12,
  STAMP: 13,
  CARET: 14,
  INK: 15,
  POPUP: 16,
  FILEATTACHMENT: 17,
  SOUND: 18,
  MOVIE: 19,
  WIDGET: 20,
  SCREEN: 21,
  PRINTERMARK: 22,
  TRAPNET: 23,
  WATERMARK: 24,
  THREED: 25,
  REDACT: 26,
  RICHMEDIA: 27
}, nh = {
  SOLID: 1,
  DASHED: 2,
  BEVELED: 3,
  INSET: 4,
  UNDERLINE: 5
}, Kw = {
  ERRORS: 0,
  WARNINGS: 1,
  INFOS: 5
}, io = {
  dependency: 1,
  setLineWidth: 2,
  setLineCap: 3,
  setLineJoin: 4,
  setMiterLimit: 5,
  setDash: 6,
  setRenderingIntent: 7,
  setFlatness: 8,
  setGState: 9,
  save: 10,
  restore: 11,
  transform: 12,
  moveTo: 13,
  lineTo: 14,
  curveTo: 15,
  curveTo2: 16,
  curveTo3: 17,
  closePath: 18,
  rectangle: 19,
  stroke: 20,
  closeStroke: 21,
  fill: 22,
  eoFill: 23,
  fillStroke: 24,
  eoFillStroke: 25,
  closeFillStroke: 26,
  closeEOFillStroke: 27,
  endPath: 28,
  clip: 29,
  eoClip: 30,
  beginText: 31,
  endText: 32,
  setCharSpacing: 33,
  setWordSpacing: 34,
  setHScale: 35,
  setLeading: 36,
  setFont: 37,
  setTextRenderingMode: 38,
  setTextRise: 39,
  moveText: 40,
  setLeadingMoveText: 41,
  setTextMatrix: 42,
  nextLine: 43,
  showText: 44,
  showSpacedText: 45,
  nextLineShowText: 46,
  nextLineSetSpacingShowText: 47,
  setCharWidth: 48,
  setCharWidthAndBounds: 49,
  setStrokeColorSpace: 50,
  setFillColorSpace: 51,
  setStrokeColor: 52,
  setStrokeColorN: 53,
  setFillColor: 54,
  setFillColorN: 55,
  setStrokeGray: 56,
  setFillGray: 57,
  setStrokeRGBColor: 58,
  setFillRGBColor: 59,
  setStrokeCMYKColor: 60,
  setFillCMYKColor: 61,
  shadingFill: 62,
  beginInlineImage: 63,
  beginImageData: 64,
  endInlineImage: 65,
  paintXObject: 66,
  markPoint: 67,
  markPointProps: 68,
  beginMarkedContent: 69,
  beginMarkedContentProps: 70,
  endMarkedContent: 71,
  beginCompat: 72,
  endCompat: 73,
  paintFormXObjectBegin: 74,
  paintFormXObjectEnd: 75,
  beginGroup: 76,
  endGroup: 77,
  beginAnnotation: 80,
  endAnnotation: 81,
  paintImageMaskXObject: 83,
  paintImageMaskXObjectGroup: 84,
  paintImageXObject: 85,
  paintInlineImageXObject: 86,
  paintInlineImageXObjectGroup: 87,
  paintImageXObjectRepeat: 88,
  paintImageMaskXObjectRepeat: 89,
  paintSolidColorImageMask: 90,
  constructPath: 91,
  setStrokeTransparent: 92,
  setFillTransparent: 93,
  rawFillPath: 94
}, Yf = {
  moveTo: 0,
  lineTo: 1,
  curveTo: 2,
  quadraticCurveTo: 3,
  closePath: 4
}, b2 = {
  NEED_PASSWORD: 1,
  INCORRECT_PASSWORD: 2
};
let qw = Kw.WARNINGS;
function S2(i) {
  Number.isInteger(i) && (qw = i);
}
function $T() {
  return qw;
}
function Qw(i) {
  qw >= Kw.INFOS && console.info(`Info: ${i}`);
}
function dt(i) {
  qw >= Kw.WARNINGS && console.warn(`Warning: ${i}`);
}
function Dt(i) {
  throw new Error(i);
}
function Oe(i, t) {
  i || Dt(t);
}
function E2(i) {
  switch (i == null ? void 0 : i.protocol) {
    case "http:":
    case "https:":
    case "ftp:":
    case "mailto:":
    case "tel:":
      return !0;
    default:
      return !1;
  }
}
function VT(i, t = null, e = null) {
  if (!i)
    return null;
  if (e && typeof i == "string") {
    if (e.addDefaultProtocol && i.startsWith("www.")) {
      const r = i.match(/\./g);
      (r == null ? void 0 : r.length) >= 2 && (i = `http://${i}`);
    }
    if (e.tryConvertEncoding)
      try {
        i = C2(i);
      } catch {
      }
  }
  const n = t ? URL.parse(i, t) : URL.parse(i);
  return E2(n) ? n : null;
}
function WT(i, t, e = !1) {
  const n = URL.parse(i);
  return n ? (n.hash = t, n.href) : e && VT(i, "http://example.com") ? i.split("#", 1)[0] + `${t ? `#${t}` : ""}` : "";
}
function Wb(i) {
  return i.substring(i.lastIndexOf("/") + 1);
}
function G(i, t, e, n = !1) {
  return Object.defineProperty(i, t, {
    value: e,
    enumerable: !n,
    configurable: !0,
    writable: !1
  }), e;
}
const Qu = function() {
  function t(e, n) {
    this.message = e, this.name = n;
  }
  return t.prototype = new Error(), t.constructor = t, t;
}();
class Gb extends Qu {
  constructor(t, e) {
    super(t, "PasswordException"), this.code = e;
  }
}
class Ky extends Qu {
  constructor(t, e) {
    super(t, "UnknownErrorException"), this.details = e;
  }
}
class Xb extends Qu {
  constructor(t) {
    super(t, "InvalidPDFException");
  }
}
class F0 extends Qu {
  constructor(t, e, n) {
    super(t, "ResponseException"), this.status = e, this.missing = n;
  }
}
class _2 extends Qu {
  constructor(t) {
    super(t, "FormatError");
  }
}
class Dl extends Qu {
  constructor(t) {
    super(t, "AbortException");
  }
}
function x2(i) {
  (typeof i != "object" || (i == null ? void 0 : i.length) === void 0) && Dt("Invalid argument for bytesToString");
  const t = i.length, e = 8192;
  if (t < e)
    return String.fromCharCode.apply(null, i);
  const n = [];
  for (let r = 0; r < t; r += e) {
    const s = Math.min(r + e, t), a = i.subarray(r, s);
    n.push(String.fromCharCode.apply(null, a));
  }
  return n.join("");
}
function Zw(i) {
  typeof i != "string" && Dt("Invalid argument for stringToBytes");
  const t = i.length, e = new Uint8Array(t);
  for (let n = 0; n < t; ++n)
    e[n] = i.charCodeAt(n) & 255;
  return e;
}
class zt {
  static get isLittleEndian() {
    const t = new Uint8Array(4);
    t[0] = 1;
    const e = new Uint32Array(t.buffer, 0, 1);
    return G(this, "isLittleEndian", e[0] === 1);
  }
  static get isOffscreenCanvasSupported() {
    return G(this, "isOffscreenCanvasSupported", typeof OffscreenCanvas < "u");
  }
  static get isImageDecoderSupported() {
    return G(this, "isImageDecoderSupported", typeof ImageDecoder < "u");
  }
  static get isVideoFrameSupported() {
    return G(this, "isVideoFrameSupported", typeof VideoFrame < "u");
  }
  static get isFloat16ArraySupported() {
    return G(this, "isFloat16ArraySupported", typeof Float16Array < "u");
  }
  static get isSanitizerSupported() {
    return G(this, "isSanitizerSupported", typeof Sanitizer < "u");
  }
  static get platform() {
    const {
      platform: t,
      userAgent: e
    } = navigator;
    return G(this, "platform", {
      isAndroid: e.includes("Android"),
      isLinux: t.includes("Linux"),
      isMac: t.includes("Mac"),
      isWindows: t.includes("Win"),
      isFirefox: e.includes("Firefox")
    });
  }
  static get isCanvasFilterSupported() {
    let t;
    return this.isOffscreenCanvasSupported ? t = new OffscreenCanvas(1, 1).getContext("2d") : typeof document < "u" && (t = document.createElement("canvas").getContext("2d")), G(this, "isCanvasFilterSupported", (t == null ? void 0 : t.filter) !== void 0);
  }
  static get isAlphaColorInputSupported() {
    if (typeof document > "u")
      return G(this, "isAlphaColorInputSupported", !1);
    const t = document.createElement("input");
    return t.type = "color", t.setAttribute("alpha", ""), t.value = "#ff000080", G(this, "isAlphaColorInputSupported", t.value !== "#ff0000");
  }
  static get isBackdropFilterSupported() {
    return G(this, "isBackdropFilterSupported", typeof CSS < "u" && CSS.supports("backdrop-filter", "blur(1px)"));
  }
}
var Yo, vv, Yb;
class V {
  static get hexNums() {
    return G(this, "hexNums", Array.from({
      length: 256
    }, (t, e) => e.toString(16).padStart(2, "0")));
  }
  static makeHexColor(t, e, n) {
    return `#${this.hexNums[t]}${this.hexNums[e]}${this.hexNums[n]}`;
  }
  static get identity0to256Map() {
    return G(this, "identity0to256Map", Uint8Array.from({
      length: 256
    }, (t, e) => e));
  }
  static transform(t, e) {
    return [t[0] * e[0] + t[2] * e[1], t[1] * e[0] + t[3] * e[1], t[0] * e[2] + t[2] * e[3], t[1] * e[2] + t[3] * e[3], t[0] * e[4] + t[2] * e[5] + t[4], t[1] * e[4] + t[3] * e[5] + t[5]];
  }
  static multiplyByDOMMatrix(t, e) {
    return [t[0] * e.a + t[2] * e.b, t[1] * e.a + t[3] * e.b, t[0] * e.c + t[2] * e.d, t[1] * e.c + t[3] * e.d, t[0] * e.e + t[2] * e.f + t[4], t[1] * e.e + t[3] * e.f + t[5]];
  }
  static applyTransform(t, e, n = 0) {
    const r = t[n], s = t[n + 1];
    t[n] = r * e[0] + s * e[2] + e[4], t[n + 1] = r * e[1] + s * e[3] + e[5];
  }
  static applyTransformToBezier(t, e, n = 0) {
    const r = e[0], s = e[1], a = e[2], l = e[3], c = e[4], u = e[5];
    for (let h = 0; h < 6; h += 2) {
      const d = t[n + h], f = t[n + h + 1];
      t[n + h] = d * r + f * a + c, t[n + h + 1] = d * s + f * l + u;
    }
  }
  static applyInverseTransform(t, e) {
    const n = t[0], r = t[1], s = e[0] * e[3] - e[1] * e[2];
    t[0] = (n * e[3] - r * e[2] + e[2] * e[5] - e[4] * e[3]) / s, t[1] = (-n * e[1] + r * e[0] + e[4] * e[1] - e[5] * e[0]) / s;
  }
  static axialAlignedBoundingBox(t, e, n) {
    const r = e[0], s = e[1], a = e[2], l = e[3], c = e[4], u = e[5], h = t[0], d = t[1], f = t[2], g = t[3];
    let v = r * h + c, b = v, E = r * f + c, w = E, A = l * d + u, S = A, x = l * g + u, T = x;
    if (s !== 0 || a !== 0) {
      const k = s * h, P = s * f, _ = a * d, C = a * g;
      v += _, w += _, E += C, b += C, A += k, T += k, x += P, S += P;
    }
    n[0] = Math.min(n[0], v, E, Math.min(b, w)), n[1] = Math.min(n[1], A, x, Math.min(S, T)), n[2] = Math.max(n[2], v, E, Math.max(b, w)), n[3] = Math.max(n[3], A, x, Math.max(S, T));
  }
  static inverseTransform(t) {
    const e = t[0] * t[3] - t[1] * t[2];
    return [t[3] / e, -t[1] / e, -t[2] / e, t[0] / e, (t[2] * t[5] - t[4] * t[3]) / e, (t[4] * t[1] - t[5] * t[0]) / e];
  }
  static singularValueDecompose2dScale(t, e) {
    const n = t[0], r = t[1], s = t[2], a = t[3], l = n ** 2 + r ** 2, c = n * s + r * a, u = s ** 2 + a ** 2, h = (l + u) / 2, d = Math.sqrt(h ** 2 - (l * u - c ** 2));
    e[0] = Math.sqrt(h + d || 1), e[1] = Math.sqrt(h - d || 1);
  }
  static normalizeRect(t) {
    const e = t.slice(0);
    return t[0] > t[2] && (e[0] = t[2], e[2] = t[0]), t[1] > t[3] && (e[1] = t[3], e[3] = t[1]), e;
  }
  static intersect(t, e) {
    const n = Math.max(Math.min(t[0], t[2]), Math.min(e[0], e[2])), r = Math.min(Math.max(t[0], t[2]), Math.max(e[0], e[2]));
    if (n > r)
      return null;
    const s = Math.max(Math.min(t[1], t[3]), Math.min(e[1], e[3])), a = Math.min(Math.max(t[1], t[3]), Math.max(e[1], e[3]));
    return s > a ? null : [n, s, r, a];
  }
  static pointBoundingBox(t, e, n) {
    n[0] = Math.min(n[0], t), n[1] = Math.min(n[1], e), n[2] = Math.max(n[2], t), n[3] = Math.max(n[3], e);
  }
  static rectBoundingBox(t, e, n, r, s) {
    s[0] = Math.min(s[0], t, n), s[1] = Math.min(s[1], e, r), s[2] = Math.max(s[2], t, n), s[3] = Math.max(s[3], e, r);
  }
  static bezierBoundingBox(t, e, n, r, s, a, l, c, u) {
    u[0] = Math.min(u[0], t, l), u[1] = Math.min(u[1], e, c), u[2] = Math.max(u[2], t, l), u[3] = Math.max(u[3], e, c), y(this, Yo, Yb).call(this, t, n, s, l, e, r, a, c, 3 * (-t + 3 * (n - s) + l), 6 * (t - 2 * n + s), 3 * (n - t), u), y(this, Yo, Yb).call(this, t, n, s, l, e, r, a, c, 3 * (-e + 3 * (r - a) + c), 6 * (e - 2 * r + a), 3 * (r - e), u);
  }
}
Yo = new WeakSet(), vv = function(t, e, n, r, s, a, l, c, u, h) {
  if (u <= 0 || u >= 1)
    return;
  const d = 1 - u, f = u * u, g = f * u, v = d * (d * (d * t + 3 * u * e) + 3 * f * n) + g * r, b = d * (d * (d * s + 3 * u * a) + 3 * f * l) + g * c;
  h[0] = Math.min(h[0], v), h[1] = Math.min(h[1], b), h[2] = Math.max(h[2], v), h[3] = Math.max(h[3], b);
}, Yb = function(t, e, n, r, s, a, l, c, u, h, d, f) {
  if (Math.abs(u) < 1e-12) {
    Math.abs(h) >= 1e-12 && y(this, Yo, vv).call(this, t, e, n, r, s, a, l, c, -d / h, f);
    return;
  }
  const g = h ** 2 - 4 * d * u;
  if (g < 0)
    return;
  const v = Math.sqrt(g), b = 2 * u;
  y(this, Yo, vv).call(this, t, e, n, r, s, a, l, c, (-h + v) / b, f), y(this, Yo, vv).call(this, t, e, n, r, s, a, l, c, (-h - v) / b, f);
}, m(V, Yo);
function C2(i) {
  return decodeURIComponent(escape(i));
}
let NA = null, jx = null;
function k2(i) {
  return NA || (NA = /([\u00a0\u00b5\u037e\u0eb3\u2000-\u200a\u202f\u2126\ufb00-\ufb04\ufb06\ufb20-\ufb36\ufb38-\ufb3c\ufb3e\ufb40\ufb41\ufb43\ufb44\ufb46-\ufba1\ufba4-\ufba9\ufbae-\ufbb1\ufbd3-\ufbdc\ufbde-\ufbe7\ufbea-\ufbf8\ufbfc\ufbfd\ufc00-\ufc5d\ufc64-\ufcf1\ufcf5-\ufd3d\ufd88\ufdf4\ufdfa\ufdfb\ufe71\ufe77\ufe79\ufe7b\ufe7d]+)|(\ufb05+)/gu, jx = /* @__PURE__ */ new Map([["ﬅ", "ſt"]])), i.replaceAll(NA, (t, e, n) => e ? e.normalize("NFKC") : jx.get(n));
}
function GT() {
  if (typeof crypto.randomUUID == "function")
    return crypto.randomUUID();
  const i = new Uint8Array(32);
  return crypto.getRandomValues(i), x2(i);
}
function T2(i, t, e) {
  if (!Array.isArray(e) || e.length < 2)
    return !1;
  const [n, r, ...s] = e;
  if (!i(n) && !Number.isInteger(n) || !t(r))
    return !1;
  const a = s.length;
  let l = !0;
  switch (r.name) {
    case "XYZ":
      if (a < 2 || a > 3)
        return !1;
      break;
    case "Fit":
    case "FitB":
      return a === 0;
    case "FitH":
    case "FitBH":
    case "FitV":
    case "FitBV":
      if (a > 1)
        return !1;
      break;
    case "FitR":
      if (a !== 4)
        return !1;
      l = !1;
      break;
    default:
      return !1;
  }
  for (const c of s)
    if (!(typeof c == "number" || l && c === null))
      return !1;
  return !0;
}
const Nf = () => [], N0 = () => /* @__PURE__ */ new Map(), Kb = () => /* @__PURE__ */ Object.create(null), P2 = () => /* @__PURE__ */ new Set();
typeof Iterator.prototype.join != "function" && (Iterator.prototype.join = function(i) {
  return [...this].join(i);
});
function ee(i, t, e) {
  return Math.min(Math.max(i, t), e);
}
const Kl = class Kl {
};
D(Kl, "CSS", 96), D(Kl, "PDF", 72), D(Kl, "PDF_TO_CSS_UNITS", Kl.CSS / Kl.PDF);
let Ol = Kl;
class o_ extends Qu {
  constructor(t, e = 0) {
    super(t, "RenderingCancelledException"), this.extraDelay = e;
  }
}
function Bf(i) {
  if (i.startsWith("#")) {
    const e = i.slice(1);
    return [parseInt(e.slice(0, 2), 16), parseInt(e.slice(2, 4), 16), parseInt(e.slice(4, 6), 16), e.length >= 8 ? parseInt(e.slice(6, 8), 16) / 255 : 1];
  }
  if (i.startsWith("rgb(")) {
    const [e, n, r] = i.slice(4, -1).split(",").map((s) => parseInt(s, 10));
    return [e, n, r, 1];
  }
  if (i.startsWith("rgba(")) {
    const e = i.slice(5, -1).split(",");
    return [parseInt(e[0], 10), parseInt(e[1], 10), parseInt(e[2], 10), parseFloat(e[3])];
  }
  const t = i.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+|none))?\)$/);
  return t ? [Math.round(parseFloat(t[1]) * 255), Math.round(parseFloat(t[2]) * 255), Math.round(parseFloat(t[3]) * 255), t[4] !== void 0 && t[4] !== "none" ? parseFloat(t[4]) : 1] : null;
}
function Ty(i) {
  const t = Bf(i);
  return t ? t.slice(0, 3) : (dt(`Not a valid color format: "${i}"`), [0, 0, 0]);
}
function Jt(i) {
  const {
    a: t,
    b: e,
    c: n,
    d: r,
    e: s,
    f: a
  } = i.getTransform();
  return [t, e, n, r, s, a];
}
function Ks(i) {
  const {
    a: t,
    b: e,
    c: n,
    d: r,
    e: s,
    f: a
  } = i.getTransform().invertSelf();
  return [t, e, n, r, s, a];
}
class $i {
  constructor() {
    const {
      pixelRatio: t
    } = $i;
    this.sx = t, this.sy = t;
  }
  get scaled() {
    return this.sx !== 1 || this.sy !== 1;
  }
  get symmetric() {
    return this.sx === this.sy;
  }
  limitCanvas(t, e, n, r, s = -1) {
    let a = 1 / 0, l = 1 / 0, c = 1 / 0;
    n = $i.capPixels(n, s), n > 0 && (a = Math.sqrt(n / (t * e))), r !== -1 && (l = r / t, c = r / e);
    const u = Math.min(a, l, c);
    return this.sx > u || this.sy > u ? (this.sx = u, this.sy = u, !0) : !1;
  }
  static get pixelRatio() {
    return globalThis.devicePixelRatio || 1;
  }
  static capPixels(t, e) {
    if (e >= 0) {
      const n = Math.ceil(window.screen.availWidth * window.screen.availHeight * this.pixelRatio ** 2 * (1 + e / 100));
      return t > 0 ? Math.min(t, n) : n;
    }
    return t;
  }
}
function M2(i, t) {
  t = ee(t ?? 1, 0, 1);
  const e = 255 * (1 - t);
  return i.map((n) => Math.round(n * t + e));
}
function Ux(i, t) {
  const e = i[0] / 255, n = i[1] / 255, r = i[2] / 255, s = Math.max(e, n, r), a = Math.min(e, n, r), l = (s + a) / 2;
  if (s === a)
    t[0] = t[1] = 0;
  else {
    const c = s - a;
    switch (t[1] = l < 0.5 ? c / (s + a) : c / (2 - s - a), s) {
      case e:
        t[0] = ((n - r) / c + (n < r ? 6 : 0)) * 60;
        break;
      case n:
        t[0] = ((r - e) / c + 2) * 60;
        break;
      case r:
        t[0] = ((e - n) / c + 4) * 60;
        break;
    }
  }
  t[2] = l;
}
function qb(i, t) {
  const e = i[0], n = i[1], r = i[2], s = (1 - Math.abs(2 * r - 1)) * n, a = s * (1 - Math.abs(e / 60 % 2 - 1)), l = r - s / 2;
  switch (Math.floor(e / 60)) {
    case 0:
      t[0] = s + l, t[1] = a + l, t[2] = l;
      break;
    case 1:
      t[0] = a + l, t[1] = s + l, t[2] = l;
      break;
    case 2:
      t[0] = l, t[1] = s + l, t[2] = a + l;
      break;
    case 3:
      t[0] = l, t[1] = a + l, t[2] = s + l;
      break;
    case 4:
      t[0] = a + l, t[1] = l, t[2] = s + l;
      break;
    case 5:
    case 6:
      t[0] = s + l, t[1] = l, t[2] = a + l;
      break;
  }
}
function Qb(i) {
  return i <= 0.03928 ? i / 12.92 : ((i + 0.055) / 1.055) ** 2.4;
}
function Hx(i, t, e) {
  qb(i, e), e.map(Qb);
  const n = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2];
  qb(t, e), e.map(Qb);
  const r = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2];
  return n > r ? (n + 0.05) / (r + 0.05) : (r + 0.05) / (n + 0.05);
}
const $x = /* @__PURE__ */ new Map();
function I2(i, t) {
  const e = i[0] + i[1] * 256 + i[2] * 65536 + t[0] * 16777216 + t[1] * 4294967296 + t[2] * 1099511627776;
  let n = $x.get(e);
  if (n)
    return n;
  const r = new Float32Array(9), s = r.subarray(0, 3), a = r.subarray(3, 6);
  Ux(i, a);
  const l = r.subarray(6, 9);
  Ux(t, l);
  const c = l[2] < 0.5, u = c ? 12 : 4.5;
  if (a[2] = c ? Math.sqrt(a[2]) : 1 - Math.sqrt(1 - a[2]), Hx(a, l, s) < u) {
    let h, d;
    c ? (h = a[2], d = 1) : (h = 0, d = a[2]);
    const f = 5e-3;
    for (; d - h > f; ) {
      const g = a[2] = (h + d) / 2;
      c === Hx(a, l, s) < u ? h = g : d = g;
    }
    a[2] = c ? d : h;
  }
  return qb(a, s), n = V.makeHexColor(Math.round(s[0] * 255), Math.round(s[1] * 255), Math.round(s[2] * 255)), $x.set(e, n), n;
}
function XT(i) {
  const t = new Path2D();
  if (!i)
    return t;
  for (let e = 0, n = i.length; e < n; )
    switch (i[e++]) {
      case Yf.moveTo:
        t.moveTo(i[e++], i[e++]);
        break;
      case Yf.lineTo:
        t.lineTo(i[e++], i[e++]);
        break;
      case Yf.curveTo:
        t.bezierCurveTo(i[e++], i[e++], i[e++], i[e++], i[e++], i[e++]);
        break;
      case Yf.quadraticCurveTo:
        t.quadraticCurveTo(i[e++], i[e++], i[e++], i[e++]);
        break;
      case Yf.closePath:
        t.closePath();
        break;
      default:
        dt(`Unrecognized drawing path operator: ${i[e - 1]}`);
        break;
    }
  return t;
}
class Py {
  constructor({
    viewBox: t,
    userUnit: e,
    scale: n,
    rotation: r,
    offsetX: s = 0,
    offsetY: a = 0,
    dontFlip: l = !1
  }) {
    this.viewBox = t, this.userUnit = e, this.scale = n, this.rotation = r, this.offsetX = s, this.offsetY = a, n *= e;
    const c = (t[2] + t[0]) / 2, u = (t[3] + t[1]) / 2;
    let h, d, f, g;
    switch (r %= 360, r < 0 && (r += 360), r) {
      case 180:
        h = -1, d = 0, f = 0, g = 1;
        break;
      case 90:
        h = 0, d = 1, f = 1, g = 0;
        break;
      case 270:
        h = 0, d = -1, f = -1, g = 0;
        break;
      case 0:
        h = 1, d = 0, f = 0, g = -1;
        break;
      default:
        throw new Error("PageViewport: Invalid rotation, must be a multiple of 90 degrees.");
    }
    l && (f = -f, g = -g);
    let v, b, E, w;
    h === 0 ? (v = Math.abs(u - t[1]) * n + s, b = Math.abs(c - t[0]) * n + a, E = (t[3] - t[1]) * n, w = (t[2] - t[0]) * n) : (v = Math.abs(c - t[0]) * n + s, b = Math.abs(u - t[1]) * n + a, E = (t[2] - t[0]) * n, w = (t[3] - t[1]) * n), this.transform = [h * n, d * n, f * n, g * n, v - h * n * c - f * n * u, b - d * n * c - g * n * u], this.width = E, this.height = w;
  }
  get rawDims() {
    const t = this.viewBox;
    return G(this, "rawDims", {
      pageWidth: t[2] - t[0],
      pageHeight: t[3] - t[1],
      pageX: t[0],
      pageY: t[1]
    });
  }
  clone({
    scale: t = this.scale,
    rotation: e = this.rotation,
    offsetX: n = this.offsetX,
    offsetY: r = this.offsetY,
    dontFlip: s = !1
  } = {}) {
    return new Py({
      viewBox: this.viewBox.slice(),
      userUnit: this.userUnit,
      scale: t,
      rotation: e,
      offsetX: n,
      offsetY: r,
      dontFlip: s
    });
  }
  convertToViewportPoint(t, e) {
    const n = [t, e];
    return V.applyTransform(n, this.transform), n;
  }
  convertToPdfPoint(t, e) {
    const n = [t, e];
    return V.applyInverseTransform(n, this.transform), n;
  }
}
class rg {
  static textContent(t) {
    const e = [], n = {
      items: e,
      styles: /* @__PURE__ */ Object.create(null)
    };
    function r(s) {
      var c;
      if (!s)
        return;
      let a = null;
      const l = s.name;
      if (l === "#text")
        a = s.value;
      else if (rg.shouldBuildText(l))
        (c = s == null ? void 0 : s.attributes) != null && c.textContent ? a = s.attributes.textContent : s.value && (a = s.value);
      else return;
      if (a !== null && e.push({
        str: a
      }), !!s.children)
        for (const u of s.children)
          r(u);
    }
    return r(t), n;
  }
  static shouldBuildText(t) {
    return !(t === "textarea" || t === "input" || t === "option" || t === "select");
  }
}
const D2 = /url\(|image-set\(/i, O2 = /^on/i;
var Sg, Zb;
class a_ {
  static get _allowedHtmlElements() {
    return G(this, "_allowedHtmlElements", /* @__PURE__ */ new Set(["a", "b", "br", "button", "div", "i", "img", "input", "label", "li", "ol", "option", "p", "select", "span", "sub", "sup", "textarea", "ul"]));
  }
  static get _allowedSvgElements() {
    return G(this, "_allowedSvgElements", /* @__PURE__ */ new Set(["ellipse", "line", "path", "rect", "svg"]));
  }
  static get _allowedRichTextElements() {
    return G(this, "_allowedRichTextElements", /* @__PURE__ */ new Set(["a", "b", "br", "div", "i", "li", "ol", "p", "span", "sub", "sup", "ul"]));
  }
  static get _allowedRichTextAttributes() {
    return G(this, "_allowedRichTextAttributes", /* @__PURE__ */ new Set(["class", "dir", "style"]));
  }
  static get _allowedRichTextStyles() {
    return G(this, "_allowedRichTextStyles", /* @__PURE__ */ new Set(["color", "font", "fontFamily", "fontSize", "fontStretch", "fontStyle", "fontWeight", "kerningMode", "letterSpacing", "lineHeight", "margin", "marginBottom", "marginLeft", "marginRight", "marginTop", "orphans", "paddingLeft", "paddingRight", "breakAfter", "breakBefore", "breakInside", "tabInterval", "tabStop", "textAlign", "textDecoration", "textIndent", "transform", "verticalAlign", "widows"]));
  }
  static setupStorage(t, e, n, r, s) {
    const a = r.getValue(e, {
      value: null
    });
    switch (n.name) {
      case "textarea":
        if (a.value !== null && (t.textContent = a.value), s === "print")
          break;
        t.addEventListener("input", (l) => {
          r.setValue(e, {
            value: l.target.value
          });
        });
        break;
      case "input":
        if (n.attributes.type === "radio" || n.attributes.type === "checkbox") {
          if (a.value === n.attributes.xfaOn ? t.setAttribute("checked", !0) : a.value === n.attributes.xfaOff && t.removeAttribute("checked"), s === "print")
            break;
          t.addEventListener("change", (l) => {
            r.setValue(e, {
              value: l.target.checked ? l.target.getAttribute("xfaOn") : l.target.getAttribute("xfaOff")
            });
          });
        } else {
          if (a.value !== null && t.setAttribute("value", a.value), s === "print")
            break;
          t.addEventListener("input", (l) => {
            r.setValue(e, {
              value: l.target.value
            });
          });
        }
        break;
      case "select":
        if (a.value !== null) {
          t.setAttribute("value", a.value);
          for (const l of n.children)
            l.attributes.value === a.value ? l.attributes.selected = !0 : Object.hasOwn(l.attributes, "selected") && delete l.attributes.selected;
        }
        t.addEventListener("input", (l) => {
          const c = l.target.options, u = c.selectedIndex === -1 ? "" : c[c.selectedIndex].value;
          r.setValue(e, {
            value: u
          });
        });
        break;
    }
  }
  static setAttributes({
    html: t,
    element: e,
    storage: n = null,
    intent: r,
    linkService: s
  }) {
    const {
      attributes: a
    } = e, l = t instanceof HTMLAnchorElement;
    a.type === "radio" && (a.name = `${a.name}-${r}`);
    for (const [c, u] of Object.entries(a))
      if (!(u == null || O2.test(c)) && !(r === "richText" && !this._allowedRichTextAttributes.has(c)))
        switch (c) {
          case "class":
            u.length && t.setAttribute(c, u.join(" "));
            break;
          case "dataId":
            break;
          case "id":
            t.setAttribute("data-element-id", u);
            break;
          case "style":
            if (r === "richText") {
              const h = this._allowedRichTextStyles;
              for (const [d, f] of Object.entries(u))
                h.has(d) && !D2.test(f) && (t.style[d] = f);
            } else
              Object.assign(t.style, u);
            break;
          case "textContent":
            t.textContent = u;
            break;
          default:
            (!l || c !== "href" && c !== "newWindow") && t.setAttribute(c, u);
        }
    l && (s == null || s.addLinkAttributes(t, a.href, a.newWindow)), n && a.dataId && this.setupStorage(t, a.dataId, e, n);
  }
  static render(t) {
    var d, f, g;
    const e = t.annotationStorage, n = t.linkService, r = t.xfaHtml, s = t.intent || "display", a = y(this, Sg, Zb).call(this, r.name, (d = r.attributes) == null ? void 0 : d.xmlns, s) ?? document.createElement("div");
    r.attributes && this.setAttributes({
      html: a,
      element: r,
      intent: s,
      linkService: n
    });
    const l = s !== "richText", c = t.div;
    if (c.append(a), t.viewport) {
      const v = `matrix(${t.viewport.transform.join(",")})`;
      c.style.transform = v;
    }
    l && c.setAttribute("class", "xfaLayer xfaFont");
    const u = [];
    if (r.children.length === 0) {
      if (r.value) {
        const v = document.createTextNode(r.value);
        a.append(v), l && rg.shouldBuildText(r.name) && u.push(v);
      }
      return {
        textDivs: u
      };
    }
    const h = [[r, -1, a]];
    for (; h.length > 0; ) {
      const [v, b, E] = h.at(-1);
      if (b + 1 === v.children.length) {
        h.pop();
        continue;
      }
      const w = v.children[++h.at(-1)[1]];
      if (w === null)
        continue;
      const {
        name: A
      } = w;
      if (A === "#text") {
        const x = document.createTextNode(w.value);
        u.push(x), E.append(x);
        continue;
      }
      const S = y(this, Sg, Zb).call(this, A, (f = w.attributes) == null ? void 0 : f.xmlns, s);
      if (S) {
        if (E.append(S), w.attributes && this.setAttributes({
          html: S,
          element: w,
          storage: e,
          intent: s,
          linkService: n
        }), ((g = w.children) == null ? void 0 : g.length) > 0)
          h.push([w, -1, S]);
        else if (w.value) {
          const x = document.createTextNode(w.value);
          l && rg.shouldBuildText(A) && u.push(x), S.append(x);
        }
      }
    }
    for (const v of c.querySelectorAll(".xfaNonInteractive input, .xfaNonInteractive textarea"))
      v.setAttribute("readOnly", !0);
    return {
      textDivs: u
    };
  }
  static update(t) {
    const e = `matrix(${t.viewport.transform.join(",")})`;
    t.div.style.transform = e, t.div.hidden = !1;
  }
  static getPageViewport(t, {
    scale: e = 1,
    rotation: n = 0
  }) {
    const {
      width: r,
      height: s
    } = t.attributes.style;
    return new Py({
      viewBox: [0, 0, parseInt(r, 10), parseInt(s, 10)],
      userUnit: 1,
      scale: e,
      rotation: n
    });
  }
}
Sg = new WeakSet(), Zb = function(t, e, n) {
  return n === "richText" ? !e && this._allowedRichTextElements.has(t) ? document.createElement(t) : null : e ? e === $n && this._allowedSvgElements.has(t) ? document.createElementNS($n, t) : null : this._allowedHtmlElements.has(t) ? document.createElement(t) : null;
}, m(a_, Sg);
async function l_(i, t = "text") {
  if (Op(i, document.baseURI)) {
    const e = await fetch(i);
    if (!e.ok)
      throw new Error(e.statusText);
    switch (t) {
      case "blob":
        return e.blob();
      case "bytes":
        return e.bytes();
      case "json":
        return e.json();
    }
    return e.text();
  }
  return new Promise((e, n) => {
    const r = new XMLHttpRequest();
    r.open("GET", i, !0), r.responseType = t === "bytes" ? "arraybuffer" : t, r.onreadystatechange = () => {
      if (r.readyState === XMLHttpRequest.DONE) {
        if (r.status === 200 || r.status === 0) {
          switch (t) {
            case "bytes":
              e(new Uint8Array(r.response));
              return;
            case "blob":
            case "json":
              e(r.response);
              return;
          }
          e(r.responseText);
          return;
        }
        n(new Error(r.statusText));
      }
    }, r.send(null);
  });
}
function Jw(i) {
  const t = i.length;
  let e = 0;
  for (; e < t && i[e].trim() === ""; )
    e++;
  return i.substring(e, e + 5).toLowerCase() === "data:";
}
function c_(i) {
  return typeof i == "string" && /\.pdf$/i.test(i);
}
function R2(i) {
  return [i] = i.split(/[#?]/, 1), Wb(i);
}
function L2(i, t = "document.pdf") {
  if (typeof i != "string")
    return t;
  if (Jw(i))
    return dt('getPdfFilenameFromUrl: ignore "data:"-URL for performance reasons.'), t;
  const n = ((l) => {
    try {
      return new URL(l);
    } catch {
    }
    try {
      return new URL(decodeURIComponent(l));
    } catch {
    }
    try {
      return new URL(l, "https://foo.bar");
    } catch {
    }
    try {
      return new URL(decodeURIComponent(l), "https://foo.bar");
    } catch {
    }
    return null;
  })(i);
  if (!n)
    return t;
  const r = (l) => {
    try {
      let c = decodeURIComponent(l);
      return c.includes("/") && (c = Wb(c), c.length === 4 && s.test(c)) ? l : c;
    } catch {
      return l;
    }
  }, s = /\.pdf$/i, a = Wb(n.pathname);
  if (s.test(a))
    return r(a);
  if (n.searchParams.size > 0) {
    const l = (u) => [...u].findLast((h) => s.test(h)), c = l(n.searchParams.values()) ?? l(n.searchParams.keys());
    if (c)
      return r(c);
  }
  if (n.hash) {
    const {
      hash: l
    } = n;
    let c = -1;
    for (const {
      index: u
    } of l.matchAll(/\.pdf\b/gi))
      c = u;
    if (c > 0) {
      let u = c;
      for (; u > 0 && !"/?#=".includes(l[u - 1]); )
        u--;
      if (u < c)
        return r(l.slice(u, c + 4));
    }
  }
  return t;
}
function Op(i, t) {
  const e = t ? URL.parse(i, t) : URL.parse(i);
  return /https?:/.test((e == null ? void 0 : e.protocol) ?? "");
}
function Zr(i) {
  i.preventDefault();
}
function Ge(i) {
  i.preventDefault(), i.stopPropagation();
}
var Eg;
class B0 {
  static toDateObject(t) {
    if (t instanceof Date)
      return t;
    if (!t || typeof t != "string")
      return null;
    o(this, Eg) || p(this, Eg, new RegExp("^D:(\\d{4})(\\d{2})?(\\d{2})?(\\d{2})?(\\d{2})?(\\d{2})?([Z|+\\-])?(\\d{2})?'?(\\d{2})?'?"));
    const e = o(this, Eg).exec(t);
    if (!e)
      return null;
    const n = parseInt(e[1], 10);
    let r = parseInt(e[2], 10);
    r = r >= 1 && r <= 12 ? r - 1 : 0;
    let s = parseInt(e[3], 10);
    s = s >= 1 && s <= 31 ? s : 1;
    let a = parseInt(e[4], 10);
    a = a >= 0 && a <= 23 ? a : 0;
    let l = parseInt(e[5], 10);
    l = l >= 0 && l <= 59 ? l : 0;
    let c = parseInt(e[6], 10);
    c = c >= 0 && c <= 59 ? c : 0;
    const u = e[7] || "Z";
    let h = parseInt(e[8], 10);
    h = h >= 0 && h <= 23 ? h : 0;
    let d = parseInt(e[9], 10) || 0;
    return d = d >= 0 && d <= 59 ? d : 0, u === "-" ? (a += h, l += d) : u === "+" && (a -= h, l -= d), new Date(Date.UTC(n, r, s, a, l, c));
  }
}
Eg = new WeakMap(), m(B0, Eg);
function F2(i) {
  const t = document.createElement("span");
  t.style.visibility = "hidden", t.style.colorScheme = "only light", document.body.append(t);
  for (const e of i.keys()) {
    t.style.color = e;
    const n = window.getComputedStyle(t).color;
    i.set(e, Ty(n));
  }
  t.remove();
}
function Vu(i, t, e = !1, n = !0) {
  if (t instanceof Py) {
    const {
      pageWidth: r,
      pageHeight: s
    } = t.rawDims, {
      style: a
    } = i, l = `round(down, var(--total-scale-factor) * ${r}px, var(--scale-round-x))`, c = `round(down, var(--total-scale-factor) * ${s}px, var(--scale-round-y))`;
    !e || t.rotation % 180 === 0 ? (a.width = l, a.height = c) : (a.width = c, a.height = l);
  }
  n && i.setAttribute("data-main-rotation", t.rotation);
}
const Jb = /* @__PURE__ */ new Set(["image/apng", "image/avif", "image/bmp", "image/gif", "image/jpeg", "image/png", "image/svg+xml", "image/webp", "image/x-icon"]);
class N2 {
  static get isDarkMode() {
    var t;
    return G(this, "isDarkMode", !!((t = window == null ? void 0 : window.matchMedia) != null && t.call(window, "(prefers-color-scheme: dark)").matches));
  }
}
class B2 {
  static get commentForegroundColor() {
    const t = document.createElement("span");
    t.classList.add("comment", "sidebar");
    const {
      style: e
    } = t;
    e.width = e.height = "0", e.display = "none", e.color = "var(--comment-fg-color)", document.body.append(t);
    const {
      color: n
    } = window.getComputedStyle(t);
    return t.remove(), G(this, "commentForegroundColor", Ty(n));
  }
}
function YT({
  html: i,
  dir: t,
  className: e
}, n) {
  const r = document.createDocumentFragment();
  if (typeof i == "string") {
    const s = document.createElement("p");
    s.dir = t || "auto";
    const a = i.split(/\r\n?|\n/);
    for (let l = 0, c = a.length; l < c; ++l) {
      const u = a[l];
      s.append(document.createTextNode(u)), l < c - 1 && s.append(document.createElement("br"));
    }
    r.append(s);
  } else
    a_.render({
      xfaHtml: i,
      div: r,
      intent: "richText"
    });
  r.firstElementChild.classList.add("richText", e), n.append(r);
}
var pa, ga, Ji, tr, _g, ma, Ih, Dh, xg, Y0, KT, gn, qT, QT, ih, ep;
const Js = class Js {
  constructor(t) {
    m(this, gn);
    m(this, pa, null);
    m(this, ga, null);
    m(this, Ji);
    m(this, tr, null);
    m(this, _g, null);
    m(this, ma, null);
    m(this, Ih, null);
    m(this, Dh, null);
    p(this, Ji, t), o(Js, xg) || p(Js, xg, Object.freeze({
      freetext: "pdfjs-editor-remove-freetext-button",
      highlight: "pdfjs-editor-remove-highlight-button",
      ink: "pdfjs-editor-remove-ink-button",
      stamp: "pdfjs-editor-remove-stamp-button",
      signature: "pdfjs-editor-remove-signature-button"
    }));
  }
  render() {
    const t = p(this, pa, document.createElement("div"));
    t.classList.add("editToolbar", "hidden"), t.setAttribute("role", "toolbar");
    const e = o(this, Ji)._uiManager._signal;
    e instanceof AbortSignal && !e.aborted && (t.addEventListener("contextmenu", Zr, {
      signal: e
    }), t.addEventListener("pointerdown", y(Js, Y0, KT), {
      signal: e
    }));
    const n = p(this, tr, document.createElement("div"));
    n.className = "buttons", t.append(n);
    const r = o(this, Ji).toolbarPosition;
    if (r) {
      const {
        style: s
      } = t, a = o(this, Ji)._uiManager.direction === "ltr" ? 1 - r[0] : r[0];
      s.insetInlineEnd = `${100 * a}%`, s.top = `calc(${100 * r[1]}% + var(--editor-toolbar-vert-offset))`;
    }
    return t;
  }
  get div() {
    return o(this, pa);
  }
  hide() {
    var t;
    o(this, pa).classList.add("hidden"), (t = o(this, ga)) == null || t.hideDropdown();
  }
  show() {
    var t, e;
    o(this, pa).classList.remove("hidden"), (t = o(this, _g)) == null || t.shown(), (e = o(this, ma)) == null || e.shown();
  }
  addDeleteButton() {
    const {
      editorType: t,
      _uiManager: e
    } = o(this, Ji), n = document.createElement("button");
    n.classList.add("basic", "deleteButton"), n.tabIndex = 0, n.setAttribute("data-l10n-id", o(Js, xg)[t]), y(this, gn, ih).call(this, n) && n.addEventListener("click", (r) => {
      e.delete();
    }, {
      signal: e._signal
    }), o(this, tr).append(n);
  }
  async addAltText(t) {
    const e = await t.render();
    y(this, gn, ih).call(this, e), o(this, tr).append(e, o(this, gn, ep)), p(this, _g, t);
  }
  addComment(t, e = null) {
    if (o(this, ma))
      return;
    const n = t.renderForToolbar();
    if (!n)
      return;
    y(this, gn, ih).call(this, n);
    const r = p(this, Ih, o(this, gn, ep));
    e ? (o(this, tr).insertBefore(n, e), o(this, tr).insertBefore(r, e)) : o(this, tr).append(n, r), p(this, ma, t), t.toolbar = this;
  }
  addColorPicker(t) {
    if (o(this, ga))
      return;
    p(this, ga, t);
    const e = t.renderButton();
    y(this, gn, ih).call(this, e), o(this, tr).append(e, o(this, gn, ep));
  }
  async addEditSignatureButton(t) {
    const e = p(this, Dh, await t.renderEditButton(o(this, Ji)));
    e && (y(this, gn, ih).call(this, e), o(this, tr).append(e, o(this, gn, ep)));
  }
  removeButton(t) {
    var e, n;
    switch (t) {
      case "comment":
        (e = o(this, ma)) == null || e.removeToolbarCommentButton(), p(this, ma, null), (n = o(this, Ih)) == null || n.remove(), p(this, Ih, null);
        break;
    }
  }
  async addButton(t, e) {
    switch (t) {
      case "colorPicker":
        e && this.addColorPicker(e);
        break;
      case "altText":
        e && await this.addAltText(e);
        break;
      case "editSignature":
        e && await this.addEditSignatureButton(e);
        break;
      case "delete":
        this.addDeleteButton();
        break;
      case "comment":
        e && this.addComment(e);
        break;
    }
  }
  async addButtonBefore(t, e, n) {
    if (!e && t === "comment")
      return;
    const r = o(this, tr).querySelector(n);
    r && t === "comment" && this.addComment(e, r);
  }
  updateEditSignatureButton(t) {
    o(this, Dh) && (o(this, Dh).title = t);
  }
  remove() {
    var t;
    o(this, pa).remove(), (t = o(this, ga)) == null || t.destroy(), p(this, ga, null);
  }
};
pa = new WeakMap(), ga = new WeakMap(), Ji = new WeakMap(), tr = new WeakMap(), _g = new WeakMap(), ma = new WeakMap(), Ih = new WeakMap(), Dh = new WeakMap(), xg = new WeakMap(), Y0 = new WeakSet(), KT = function(t) {
  t.stopPropagation();
}, gn = new WeakSet(), qT = function(t) {
  o(this, Ji)._focusEventsAllowed = !1, Ge(t);
}, QT = function(t) {
  o(this, Ji)._focusEventsAllowed = !0, Ge(t);
}, ih = function(t) {
  const e = o(this, Ji)._uiManager._signal;
  return !(e instanceof AbortSignal) || e.aborted ? !1 : (t.addEventListener("focusin", y(this, gn, qT).bind(this), {
    capture: !0,
    signal: e
  }), t.addEventListener("focusout", y(this, gn, QT).bind(this), {
    capture: !0,
    signal: e
  }), t.addEventListener("contextmenu", Zr, {
    signal: e
  }), !0);
}, ep = function() {
  const t = document.createElement("div");
  return t.className = "divider", t;
}, m(Js, Y0), m(Js, xg, null);
let tS = Js;
var Cg, nc, as, ta, ZT, JT, eS;
class z2 {
  constructor(t) {
    m(this, ta);
    m(this, Cg, null);
    m(this, nc, null);
    m(this, as);
    p(this, as, t);
  }
  show(t, e, n) {
    const [r, s] = y(this, ta, JT).call(this, e, n), {
      style: a
    } = o(this, nc) || p(this, nc, y(this, ta, ZT).call(this));
    t.append(o(this, nc)), a.insetInlineEnd = `${100 * r}%`, a.top = `calc(${100 * s}% + var(--editor-toolbar-vert-offset))`;
  }
  hide() {
    o(this, nc).remove();
  }
}
Cg = new WeakMap(), nc = new WeakMap(), as = new WeakMap(), ta = new WeakSet(), ZT = function() {
  const t = p(this, nc, document.createElement("div"));
  t.className = "editToolbar", t.setAttribute("role", "toolbar"), t.dir = o(this, as).direction;
  const e = o(this, as)._signal;
  e instanceof AbortSignal && !e.aborted && t.addEventListener("contextmenu", Zr, {
    signal: e
  });
  const n = p(this, Cg, document.createElement("div"));
  return n.className = "buttons", t.append(n), o(this, as).hasCommentManager() && y(this, ta, eS).call(this, "commentButton", "pdfjs-comment-floating-button", "pdfjs-comment-floating-button-label", () => {
    o(this, as).commentSelection("floating_button");
  }), y(this, ta, eS).call(this, "highlightButton", "pdfjs-highlight-floating-button1", "pdfjs-highlight-floating-button-label", () => {
    o(this, as).highlightSelection("floating_button");
  }), t;
}, JT = function(t, e) {
  let n = 0, r = 0;
  for (const s of t) {
    const a = s.y + s.height;
    if (a < n)
      continue;
    const l = s.x + (e ? s.width : 0);
    if (a > n) {
      r = l, n = a;
      continue;
    }
    e ? l > r && (r = l) : l < r && (r = l);
  }
  return [e ? 1 - r : r, n];
}, eS = function(t, e, n, r) {
  const s = document.createElement("button");
  s.classList.add("basic", t), s.tabIndex = 0, s.setAttribute("data-l10n-id", e);
  const a = document.createElement("span");
  s.append(a), a.className = "visuallyHidden", a.setAttribute("data-l10n-id", n);
  const l = o(this, as)._signal;
  l instanceof AbortSignal && !l.aborted && (s.addEventListener("contextmenu", Zr, {
    signal: l
  }), s.addEventListener("click", r, {
    signal: l
  })), o(this, Cg).append(s);
};
const j2 = "0a475cb6-573c-46ed-869d-fa7c5839d995", BA = Object.freeze({
  internal: j2
});
function tP(i, t, e) {
  for (const n of e)
    t.addEventListener(n, i[n].bind(i));
}
var ic, rc, Oh, sc;
const Wt = class Wt {
  static initializeAndAddPointerId(t) {
    (o(Wt, rc) || p(Wt, rc, /* @__PURE__ */ new Set())).add(t);
  }
  static setPointer(t, e) {
    o(Wt, ic) || p(Wt, ic, e), o(Wt, sc) ?? p(Wt, sc, t);
  }
  static setTimeStamp(t) {
    p(Wt, Oh, t);
  }
  static isSamePointerId(t) {
    return o(Wt, ic) === t;
  }
  static isSamePointerIdOrRemove(t) {
    var e;
    return o(Wt, ic) === t ? !0 : ((e = o(Wt, rc)) == null || e.delete(t), !1);
  }
  static isSamePointerType(t) {
    return o(Wt, sc) === t;
  }
  static isInitializedAndDifferentPointerType(t) {
    return o(Wt, sc) !== null && !Wt.isSamePointerType(t);
  }
  static isSameTimeStamp(t) {
    return o(Wt, Oh) === t;
  }
  static isUsingMultiplePointers() {
    var t;
    return ((t = o(Wt, rc)) == null ? void 0 : t.size) >= 1;
  }
  static clearPointerType() {
    p(Wt, sc, null);
  }
  static clearPointerIds() {
    p(Wt, ic, NaN), p(Wt, rc, null);
  }
  static clearTimeStamp() {
    p(Wt, Oh, NaN);
  }
};
ic = new WeakMap(), rc = new WeakMap(), Oh = new WeakMap(), sc = new WeakMap(), m(Wt, ic, NaN), m(Wt, rc, null), m(Wt, Oh, NaN), m(Wt, sc, null);
let En = Wt;
var K0;
class U2 {
  constructor() {
    m(this, K0, 0);
  }
  get id() {
    return `${Mf}${Nt(this, K0)._++}`;
  }
}
K0 = new WeakMap();
var Rh, kg, _n, Lh, wv;
const S_ = class S_ {
  constructor() {
    m(this, Lh);
    m(this, Rh, GT());
    m(this, kg, 0);
    m(this, _n, null);
  }
  static get _isSVGFittingCanvas() {
    const t = `data:image/svg+xml;charset=UTF-8,<svg viewBox="0 0 1 1" width="1" height="1" xmlns="${$n}"><rect width="1" height="1" style="fill:red;"/></svg>`, n = new OffscreenCanvas(1, 3).getContext("2d", {
      willReadFrequently: !0
    }), r = new Image();
    r.src = t;
    const s = r.decode().then(() => (n.drawImage(r, 0, 0, 1, 1, 0, 0, 1, 3), new Uint32Array(n.getImageData(0, 0, 1, 1).data.buffer)[0] === 0));
    return G(this, "_isSVGFittingCanvas", s);
  }
  async getFromFile(t) {
    const {
      lastModified: e,
      name: n,
      size: r,
      type: s
    } = t;
    return y(this, Lh, wv).call(this, `${e}_${n}_${r}_${s}`, t);
  }
  async getFromUrl(t) {
    return y(this, Lh, wv).call(this, t, t);
  }
  async getFromBlob(t, e) {
    const n = await e;
    return y(this, Lh, wv).call(this, t, n);
  }
  async getFromId(t) {
    o(this, _n) || p(this, _n, /* @__PURE__ */ new Map());
    const e = o(this, _n).get(t);
    if (!e)
      return null;
    if (e.bitmap)
      return e.refCounter += 1, e;
    if (e.file)
      return this.getFromFile(e.file);
    if (e.blobPromise) {
      const {
        blobPromise: n
      } = e;
      return delete e.blobPromise, this.getFromBlob(e.id, n);
    }
    return this.getFromUrl(e.url);
  }
  getFromCanvas(t, e) {
    o(this, _n) || p(this, _n, /* @__PURE__ */ new Map());
    let n = o(this, _n).get(t);
    if (n != null && n.bitmap)
      return n.refCounter += 1, n;
    const r = new OffscreenCanvas(e.width, e.height);
    return r.getContext("2d").drawImage(e, 0, 0), n = {
      bitmap: r.transferToImageBitmap(),
      id: `image_${o(this, Rh)}_${Nt(this, kg)._++}`,
      refCounter: 1,
      isSvg: !1
    }, o(this, _n).set(t, n), o(this, _n).set(n.id, n), n;
  }
  getSvgUrl(t) {
    const e = o(this, _n).get(t);
    return e != null && e.isSvg ? e.svgUrl : null;
  }
  deleteId(t) {
    var r;
    o(this, _n) || p(this, _n, /* @__PURE__ */ new Map());
    const e = o(this, _n).get(t);
    if (!e || (e.refCounter -= 1, e.refCounter !== 0))
      return;
    const {
      bitmap: n
    } = e;
    if (!e.url && !e.file) {
      const s = new OffscreenCanvas(n.width, n.height);
      s.getContext("bitmaprenderer").transferFromImageBitmap(n), e.blobPromise = s.convertToBlob();
    }
    (r = n.close) == null || r.call(n), e.bitmap = null;
  }
  isValidId(t) {
    return t.startsWith(`image_${o(this, Rh)}_`);
  }
};
Rh = new WeakMap(), kg = new WeakMap(), _n = new WeakMap(), Lh = new WeakSet(), wv = async function(t, e) {
  o(this, _n) || p(this, _n, /* @__PURE__ */ new Map());
  let n = o(this, _n).get(t);
  if (n === null)
    return null;
  if (n != null && n.bitmap)
    return n.refCounter += 1, n;
  try {
    n || (n = {
      bitmap: null,
      id: `image_${o(this, Rh)}_${Nt(this, kg)._++}`,
      refCounter: 0,
      isSvg: !1
    });
    let r;
    if (typeof e == "string" ? (n.url = e, r = await l_(e, "blob")) : e instanceof File ? r = n.file = e : e instanceof Blob && (r = e), r.type === "image/svg+xml") {
      const s = S_._isSVGFittingCanvas, a = new FileReader(), l = new Image(), c = new Promise((u, h) => {
        l.onload = () => {
          n.bitmap = l, n.isSvg = !0, u();
        }, a.onload = async () => {
          const d = n.svgUrl = a.result;
          l.src = await s ? `${d}#svgView(preserveAspectRatio(none))` : d;
        }, l.onerror = a.onerror = h;
      });
      a.readAsDataURL(r), await c;
    } else
      n.bitmap = await createImageBitmap(r);
    n.refCounter = 1;
  } catch (r) {
    dt(r), n = null;
  }
  return o(this, _n).set(t, n), n && o(this, _n).set(n.id, n), n;
};
let nS = S_;
var Ie, ya, Tg, ve;
class H2 {
  constructor(t = 128) {
    m(this, Ie, []);
    m(this, ya, !1);
    m(this, Tg);
    m(this, ve, -1);
    p(this, Tg, t);
  }
  add({
    cmd: t,
    undo: e,
    post: n,
    mustExec: r,
    type: s = NaN,
    overwriteIfSameType: a = !1,
    keepUndo: l = !1
  }) {
    if (r && t(), o(this, ya))
      return;
    const c = {
      cmd: t,
      undo: e,
      post: n,
      type: s
    };
    if (o(this, ve) === -1) {
      o(this, Ie).length > 0 && (o(this, Ie).length = 0), p(this, ve, 0), o(this, Ie).push(c);
      return;
    }
    if (a && o(this, Ie)[o(this, ve)].type === s) {
      l && (c.undo = o(this, Ie)[o(this, ve)].undo), o(this, Ie)[o(this, ve)] = c;
      return;
    }
    const u = o(this, ve) + 1;
    u === o(this, Tg) ? o(this, Ie).splice(0, 1) : (p(this, ve, u), u < o(this, Ie).length && o(this, Ie).splice(u)), o(this, Ie).push(c);
  }
  undo() {
    if (o(this, ve) === -1)
      return;
    p(this, ya, !0);
    const {
      undo: t,
      post: e
    } = o(this, Ie)[o(this, ve)];
    t(), e == null || e(), p(this, ya, !1), p(this, ve, o(this, ve) - 1);
  }
  redo() {
    if (o(this, ve) < o(this, Ie).length - 1) {
      p(this, ve, o(this, ve) + 1), p(this, ya, !0);
      const {
        cmd: t,
        post: e
      } = o(this, Ie)[o(this, ve)];
      t(), e == null || e(), p(this, ya, !1);
    }
  }
  hasSomethingToUndo() {
    return o(this, ve) !== -1;
  }
  hasSomethingToRedo() {
    return o(this, ve) < o(this, Ie).length - 1;
  }
  cleanType(t) {
    if (o(this, ve) !== -1) {
      for (let e = o(this, ve); e >= 0; e--)
        if (o(this, Ie)[e].type !== t) {
          o(this, Ie).splice(e + 1, o(this, ve) - e), p(this, ve, e);
          return;
        }
      o(this, Ie).length = 0, p(this, ve, -1);
    }
  }
  destroy() {
    p(this, Ie, null);
  }
}
Ie = new WeakMap(), ya = new WeakMap(), Tg = new WeakMap(), ve = new WeakMap();
var If, eP, nP;
const Jn = class Jn {
  constructor(t) {
    var n;
    this.callbacks = /* @__PURE__ */ new Map();
    const {
      isMac: e
    } = zt.platform;
    for (const [r, s, a = {}] of t) {
      const l = r.some((c) => c.startsWith("mac+"));
      for (const c of r) {
        let u = c;
        if (l) {
          const f = c.startsWith("mac+");
          if (e !== f)
            continue;
          f && (u = c.slice(4));
        }
        const [h, d] = y(n = Jn, If, eP).call(n, u);
        h !== null && this.callbacks.getOrInsertComputed(h, Nf).push({
          callback: s,
          options: a,
          modifiers: d
        });
      }
    }
  }
  exec(t, e) {
    var h;
    let n = this.callbacks.get(e.key);
    if (!n) {
      if (/^[a-z]$/i.test(e.key))
        return;
      const d = y(h = Jn, If, nP).call(h, e.code);
      if (d === null || d === e.key || (n = this.callbacks.get(d), !n))
        return;
    }
    const r = (e.altKey ? Jn.ALT : 0) | (e.ctrlKey ? Jn.CTRL : 0) | (e.metaKey ? Jn.META : 0) | (e.shiftKey ? Jn.SHIFT : 0), s = n.find((d) => d.modifiers === r);
    if (!s)
      return;
    const {
      callback: a,
      options: {
        bubbles: l = !1,
        args: c = [],
        checker: u = null
      }
    } = s;
    u && !u(t, e) || (a.bind(t, ...c, e)(), l || Ge(e));
  }
};
If = new WeakSet(), eP = function(t) {
  let e = null, n = 0;
  for (let r of t.split("+")) {
    if (r = r.trim(), !r)
      continue;
    const s = r.toUpperCase(), a = Jn[s];
    if (a) {
      n |= a;
      continue;
    }
    if (e !== null) {
      dt(`KeyboardManager: multiple keys in shortcut "${t}"`);
      break;
    }
    e = s === "SPACE" ? " " : r;
  }
  return e === null && dt(`KeyboardManager: no key found in shortcut "${t}"`), [e, n];
}, nP = function(t) {
  var n;
  const e = /^(?:Key([A-Z])|(?:Digit|Numpad)(\d))$/.exec(t);
  return e ? ((n = e[1]) == null ? void 0 : n.toLowerCase()) ?? e[2] : null;
}, m(Jn, If), D(Jn, "ALT", 1), D(Jn, "CTRL", 2), D(Jn, "META", 4), D(Jn, "SHIFT", 8);
let Wu = Jn;
const q0 = class q0 {
  get _colors() {
    const t = /* @__PURE__ */ new Map([["CanvasText", null], ["Canvas", null]]);
    return F2(t), G(this, "_colors", t);
  }
  convert(t) {
    const e = Ty(t);
    if (!window.matchMedia("(forced-colors: active)").matches)
      return e;
    for (const [n, r] of this._colors)
      if (r.every((s, a) => s === e[a]))
        return q0._colorsMapping.get(n);
    return e;
  }
  getHexCode(t) {
    const e = this._colors.get(t);
    return e ? V.makeHexColor(...e) : t;
  }
};
D(q0, "_colorsMapping", /* @__PURE__ */ new Map([["CanvasText", [0, 0, 0]], ["Canvas", [255, 255, 255]]]));
let iS = q0;
var Fh, yi, Nh, ue, we, Bh, zh, jh, xn, Uh, ei, Qe, va, wa, Aa, ba, ls, er, oc, Pg, Mg, Hh, Ig, cs, Sa, $h, Ea, us, Q0, ro, Vh, Dg, _a, ac, Wh, xa, Og, Ne, Gt, so, Ca, ka, Rg, Gh, Lg, Ta, hs, oo, Fg, Ng, nr, Y, Av, rS, iP, rP, np, sP, oP, aP, sS, lP, cP, uP, hP, Fn, qs, dP, fP, oS, pP, ip, aS;
const Ah = class Ah {
  constructor(t, e, n, r, s, a, l, c, u, h, d, f, g, v, b, E, w) {
    m(this, Y);
    m(this, Fh, new AbortController());
    m(this, yi, null);
    m(this, Nh, null);
    m(this, ue, /* @__PURE__ */ new Map());
    m(this, we, /* @__PURE__ */ new Map());
    m(this, Bh, null);
    m(this, zh, null);
    m(this, jh, null);
    m(this, xn, null);
    m(this, Uh, null);
    m(this, ei, new H2());
    m(this, Qe, null);
    m(this, va, null);
    m(this, wa, null);
    m(this, Aa, 0);
    m(this, ba, /* @__PURE__ */ new Set());
    m(this, ls, null);
    m(this, er, null);
    m(this, oc, /* @__PURE__ */ new Set());
    D(this, "_editorUndoBar", null);
    m(this, Pg, !1);
    m(this, Mg, !1);
    m(this, Hh, !1);
    m(this, Ig, null);
    m(this, cs, null);
    m(this, Sa, null);
    m(this, $h, null);
    m(this, Ea, !1);
    m(this, us, null);
    m(this, Q0, new U2());
    m(this, ro, !1);
    m(this, Vh, !1);
    m(this, Dg, !1);
    m(this, _a, null);
    m(this, ac, null);
    m(this, Wh, null);
    m(this, xa, null);
    m(this, Og, null);
    m(this, Ne, vt.NONE);
    m(this, Gt, /* @__PURE__ */ new Set());
    m(this, so, null);
    m(this, Ca, null);
    m(this, ka, null);
    m(this, Rg, null);
    m(this, Gh, null);
    m(this, Lg, {
      isEditing: !1,
      isEmpty: !0,
      hasSomethingToUndo: !1,
      hasSomethingToRedo: !1,
      hasSelectedEditor: !1,
      hasSelectedText: !1
    });
    m(this, Ta, [0, 0]);
    m(this, hs, null);
    m(this, oo, null);
    m(this, Fg, null);
    m(this, Ng, null);
    m(this, nr, null);
    const A = this._signal = o(this, Fh).signal;
    p(this, oo, t), p(this, Fg, e), p(this, Ng, n), p(this, jh, r), p(this, Qe, s), p(this, Ca, a), p(this, Gh, c), this._eventBus = l;
    const S = {
      signal: A,
      ...BA
    };
    l.on("editingaction", this.onEditingAction.bind(this), S), l.on("pagechanging", this.onPageChanging.bind(this), S), l.on("scalechanging", this.onScaleChanging.bind(this), S), l.on("rotationchanging", this.onRotationChanging.bind(this), S), l.on("setpreference", this.onSetPreference.bind(this), S), l.on("switchannotationeditorparams", (x) => this.updateParams(x.type, x.value), S), window.addEventListener("pointerdown", () => {
      p(this, Vh, !0);
    }, {
      capture: !0,
      signal: A
    }), window.addEventListener("pointerup", () => {
      p(this, Vh, !1);
    }, {
      capture: !0,
      signal: A
    }), window.addEventListener("beforeunload", this.endCurrentEditing.bind(this), {
      capture: !0,
      signal: A
    }), y(this, Y, sP).call(this), y(this, Y, hP).call(this), y(this, Y, sS).call(this), p(this, xn, c.annotationStorage), p(this, Ig, c.filterFactory), p(this, ka, u), p(this, $h, h || null), p(this, Pg, d), p(this, Mg, f), p(this, Hh, g), p(this, Og, v || null), this.viewParameters = {
      realScale: Ol.PDF_TO_CSS_UNITS,
      rotation: 0
    }, this.isShiftKeyDown = !1, this._editorUndoBar = b || null, this._supportsPinchToZoom = E !== !1, this._keepToolbarInPage = w === !0, s == null || s.setSidebarUiManager(this);
  }
  static get _keyboardManager() {
    const t = Ah.prototype, e = (a) => o(a, oo).contains(document.activeElement) && document.activeElement.tagName !== "BUTTON" && a.hasSomethingToControl(), n = (a, {
      target: l
    }) => {
      if (l instanceof HTMLInputElement) {
        const {
          type: c
        } = l;
        return c !== "text" && c !== "number";
      }
      return !0;
    }, r = this.TRANSLATE_SMALL, s = this.TRANSLATE_BIG;
    return G(this, "_keyboardManager", new Wu([[["ctrl+a", "mac+meta+a"], t.selectAll, {
      checker: n
    }], [["ctrl+z", "mac+meta+z"], t.undo, {
      checker: n
    }], [["ctrl+y", "ctrl+shift+z", "mac+meta+shift+z", "ctrl+shift+Z", "mac+meta+shift+Z"], t.redo, {
      checker: n
    }], [["Backspace", "alt+Backspace", "ctrl+Backspace", "shift+Backspace", "mac+Backspace", "mac+alt+Backspace", "mac+ctrl+Backspace", "Delete", "ctrl+Delete", "shift+Delete", "mac+Delete"], t.delete, {
      checker: n
    }], [["Enter"], t.addNewEditorFromKeyboard, {
      checker: (a, {
        target: l
      }) => !(l instanceof HTMLButtonElement) && o(a, oo).contains(l) && !a.isEnterHandled
    }], [["Space"], t.addNewEditorFromKeyboard, {
      checker: (a, {
        target: l
      }) => !(l instanceof HTMLButtonElement) && o(a, oo).contains(document.activeElement)
    }], [["Escape"], t.unselectAll], [["ArrowLeft"], t.translateSelectedEditors, {
      args: [-r, 0],
      checker: e
    }], [["ctrl+ArrowLeft", "mac+shift+ArrowLeft"], t.translateSelectedEditors, {
      args: [-s, 0],
      checker: e
    }], [["ArrowRight"], t.translateSelectedEditors, {
      args: [r, 0],
      checker: e
    }], [["ctrl+ArrowRight", "mac+shift+ArrowRight"], t.translateSelectedEditors, {
      args: [s, 0],
      checker: e
    }], [["ArrowUp"], t.translateSelectedEditors, {
      args: [0, -r],
      checker: e
    }], [["ctrl+ArrowUp", "mac+shift+ArrowUp"], t.translateSelectedEditors, {
      args: [0, -s],
      checker: e
    }], [["ArrowDown"], t.translateSelectedEditors, {
      args: [0, r],
      checker: e
    }], [["ctrl+ArrowDown", "mac+shift+ArrowDown"], t.translateSelectedEditors, {
      args: [0, s],
      checker: e
    }]]));
  }
  destroy() {
    var t, e, n, r, s, a, l, c, u;
    (t = o(this, nr)) == null || t.resolve(), p(this, nr, null), (e = o(this, Fh)) == null || e.abort(), p(this, Fh, null), this._signal = null;
    for (const h of o(this, we).values())
      h.destroy();
    o(this, we).clear(), o(this, ue).clear(), o(this, oc).clear(), (n = o(this, xa)) == null || n.clear(), p(this, yi, null), o(this, Gt).clear(), o(this, ei).destroy(), (r = o(this, jh)) == null || r.destroy(), (s = o(this, Qe)) == null || s.destroy(), (a = o(this, Ca)) == null || a.destroy(), (l = o(this, us)) == null || l.hide(), p(this, us, null), (c = o(this, Wh)) == null || c.destroy(), p(this, Wh, null), p(this, Nh, null), o(this, cs) && (clearTimeout(o(this, cs)), p(this, cs, null)), o(this, hs) && (clearTimeout(o(this, hs)), p(this, hs, null)), (u = this._editorUndoBar) == null || u.destroy(), p(this, Gh, null);
  }
  combinedSignal(t) {
    return AbortSignal.any([this._signal, t.signal]);
  }
  get mlManager() {
    return o(this, Og);
  }
  get useNewAltTextFlow() {
    return o(this, Mg);
  }
  get useNewAltTextWhenAddingImage() {
    return o(this, Hh);
  }
  get hcmFilter() {
    return G(this, "hcmFilter", o(this, ka) ? o(this, Ig).addHCMFilter(o(this, ka).foreground, o(this, ka).background) : "none");
  }
  get direction() {
    return G(this, "direction", getComputedStyle(o(this, oo)).direction);
  }
  get _highlightColors() {
    return G(this, "_highlightColors", o(this, $h) ? new Map(o(this, $h).split(",").map((t) => (t = t.split("=").map((e) => e.trim()), t[1] = t[1].toUpperCase(), t))) : null);
  }
  get highlightColors() {
    const {
      _highlightColors: t
    } = this;
    if (!t)
      return G(this, "highlightColors", null);
    const e = /* @__PURE__ */ new Map(), n = !!o(this, ka);
    for (const [r, s] of t) {
      const a = r.endsWith("_HCM");
      if (n && a) {
        e.set(r.replace("_HCM", ""), s);
        continue;
      }
      !n && !a && e.set(r, s);
    }
    return G(this, "highlightColors", e);
  }
  get highlightColorNames() {
    return G(this, "highlightColorNames", this.highlightColors ? new Map(Array.from(this.highlightColors, (t) => t.reverse())) : null);
  }
  getNonHCMColor(t) {
    if (!this._highlightColors)
      return t;
    const e = this.highlightColorNames.get(t);
    return this._highlightColors.get(e) || t;
  }
  getNonHCMColorName(t) {
    return this.highlightColorNames.get(t) || t;
  }
  setCurrentDrawingSession(t) {
    t ? (this.unselectAll(), this.disableUserSelect(!0)) : this.disableUserSelect(!1), p(this, wa, t);
  }
  setMainHighlightColorPicker(t) {
    p(this, Wh, t);
  }
  editAltText(t, e = !1) {
    var n;
    (n = o(this, jh)) == null || n.editAltText(this, t, e);
  }
  hasCommentManager() {
    return !!o(this, Qe);
  }
  editComment(t, e, n, r) {
    var s;
    (s = o(this, Qe)) == null || s.showDialog(this, t, e, n, r);
  }
  selectComment(t, e) {
    const n = o(this, we).get(t), r = n == null ? void 0 : n.getEditorByUID(e);
    r == null || r.toggleComment(!0, !0);
  }
  updateComment(t) {
    var e;
    (e = o(this, Qe)) == null || e.updateComment(t.getData());
  }
  updatePopupColor(t) {
    var e;
    (e = o(this, Qe)) == null || e.updatePopupColor(t);
  }
  removeComment(t) {
    var e;
    (e = o(this, Qe)) == null || e.removeComments([t.uid]);
  }
  deleteComment(t, e) {
    const n = () => {
      t.comment = e;
    }, r = () => {
      var s;
      (s = this._editorUndoBar) == null || s.show(n, "comment"), this.toggleComment(null), t.comment = null;
    };
    this.addCommands({
      cmd: r,
      undo: n,
      mustExec: !0
    });
  }
  toggleComment(t, e, n = void 0) {
    var r;
    (r = o(this, Qe)) == null || r.toggleCommentPopup(t, e, n);
  }
  makeCommentColor(t, e) {
    var n;
    return t && ((n = o(this, Qe)) == null ? void 0 : n.makeCommentColor(t, e)) || null;
  }
  getCommentDialogElement() {
    var t;
    return ((t = o(this, Qe)) == null ? void 0 : t.dialogElement) || null;
  }
  async waitForEditorsRendered(t) {
    if (o(this, we).has(t - 1))
      return;
    const {
      resolve: e,
      promise: n
    } = Promise.withResolvers(), r = (s) => {
      s.pageNumber === t && (this._eventBus.off("editorsrendered", r), e());
    };
    this._eventBus.on("editorsrendered", r, BA), await n;
  }
  getSignature(t) {
    var e;
    (e = o(this, Ca)) == null || e.getSignature({
      uiManager: this,
      editor: t
    });
  }
  get signatureManager() {
    return o(this, Ca);
  }
  switchToMode(t, e) {
    this._eventBus.on("annotationeditormodechanged", e, {
      once: !0,
      signal: this._signal,
      ...BA
    }), this._eventBus.dispatch("showannotationeditorui", {
      source: this,
      mode: t
    });
  }
  setPreference(t, e) {
    this._eventBus.dispatch("setpreference", {
      source: this,
      name: t,
      value: e
    });
  }
  onSetPreference({
    name: t,
    value: e
  }) {
    switch (t) {
      case "enableNewAltTextWhenAddingImage":
        p(this, Hh, e);
        break;
    }
  }
  onPageChanging({
    pageNumber: t
  }) {
    p(this, Aa, t - 1);
  }
  deletePage(t) {
    for (const e of this.getEditors(t))
      e.remove();
    o(this, we).delete(t), o(this, Aa) === t && p(this, Aa, 0);
  }
  focusMainContainer() {
    o(this, oo).focus();
  }
  findParent(t, e) {
    for (const n of o(this, we).values()) {
      const {
        x: r,
        y: s,
        width: a,
        height: l
      } = n.div.getBoundingClientRect();
      if (t >= r && t <= r + a && e >= s && e <= s + l)
        return n;
    }
    return null;
  }
  disableUserSelect(t = !1) {
    o(this, Fg).classList.toggle("noUserSelect", t);
  }
  addShouldRescale(t) {
    o(this, oc).add(t);
  }
  removeShouldRescale(t) {
    o(this, oc).delete(t);
  }
  onScaleChanging({
    scale: t
  }) {
    var e;
    this.commitOrRemove(), this.viewParameters.realScale = t * Ol.PDF_TO_CSS_UNITS;
    for (const n of o(this, oc))
      n.onScaleChanging();
    (e = o(this, wa)) == null || e.onScaleChanging();
  }
  onRotationChanging({
    pagesRotation: t
  }) {
    this.commitOrRemove(), this.viewParameters.rotation = t;
  }
  highlightSelection(t = "", e = !1) {
    const n = document.getSelection();
    if (!n || n.isCollapsed)
      return;
    const {
      anchorNode: r,
      anchorOffset: s,
      focusNode: a,
      focusOffset: l
    } = n, c = n.toString(), h = y(this, Y, Av).call(this, n).closest(".textLayer"), d = this.getSelectionBoxes(h);
    if (!d)
      return;
    n.empty();
    const f = y(this, Y, rS).call(this, h), g = o(this, Ne) === vt.NONE, v = () => {
      const b = f == null ? void 0 : f.createAndAddNewEditor({
        x: 0,
        y: 0
      }, !1, {
        methodOfCreation: t,
        boxes: d,
        anchorNode: r,
        anchorOffset: s,
        focusNode: a,
        focusOffset: l,
        text: c
      });
      g && this.showAllEditors("highlight", !0, !0), e && (b == null || b.editComment());
    };
    if (g) {
      this.switchToMode(vt.HIGHLIGHT, v);
      return;
    }
    v();
  }
  commentSelection(t = "") {
    this.highlightSelection(t, !0);
  }
  endCurrentEditing() {
    var t;
    this.commitOrRemove(), (t = this.currentLayer) == null || t.endDrawingSession(!1);
  }
  getAndRemoveDataFromAnnotationStorage(t) {
    if (!o(this, xn))
      return null;
    const e = `${Mf}${t}`, n = o(this, xn).getRawValue(e);
    return n && o(this, xn).remove(e), n;
  }
  addToAnnotationStorage(t) {
    !t.isEmpty() && o(this, xn) && !o(this, xn).has(t.id) && o(this, xn).setValue(t.id, t);
  }
  a11yAlert(t, e = null) {
    const n = o(this, Ng);
    n && (n.setAttribute("data-l10n-id", t), e ? n.setAttribute("data-l10n-args", JSON.stringify(e)) : n.removeAttribute("data-l10n-args"));
  }
  blur() {
    if (this.isShiftKeyDown = !1, o(this, Ea) && (p(this, Ea, !1), y(this, Y, np).call(this, "main_toolbar")), !this.hasSelection)
      return;
    const {
      activeElement: t
    } = document;
    for (const e of o(this, Gt))
      if (e.div.contains(t)) {
        p(this, ac, [e, t]), e._focusEventsAllowed = !1;
        break;
      }
  }
  focus() {
    if (!o(this, ac))
      return;
    const [t, e] = o(this, ac);
    p(this, ac, null), e.addEventListener("focusin", () => {
      t._focusEventsAllowed = !0;
    }, {
      once: !0,
      signal: this._signal
    }), e.focus();
  }
  addEditListeners() {
    y(this, Y, sS).call(this), this.setEditingState(!0);
  }
  removeEditListeners() {
    y(this, Y, lP).call(this), this.setEditingState(!1);
  }
  dragOver(t) {
    for (const {
      type: e
    } of t.dataTransfer.items)
      for (const n of o(this, er))
        if (n.isHandlingMimeForPasting(e)) {
          t.dataTransfer.dropEffect = "copy", t.preventDefault();
          return;
        }
  }
  drop(t) {
    for (const e of t.dataTransfer.items)
      for (const n of o(this, er))
        if (n.isHandlingMimeForPasting(e.type)) {
          n.paste(e, this.currentLayer), t.preventDefault();
          return;
        }
  }
  copy(t) {
    var n;
    if (t.preventDefault(), (n = o(this, yi)) == null || n.commitOrRemove(), !this.hasSelection)
      return;
    const e = [];
    for (const r of o(this, Gt)) {
      const s = r.serialize(!0);
      s && e.push(s);
    }
    e.length !== 0 && t.clipboardData.setData("application/pdfjs", JSON.stringify(e));
  }
  cut(t) {
    this.copy(t), this.delete();
  }
  async paste(t) {
    t.preventDefault();
    const {
      clipboardData: e
    } = t;
    for (const s of e.items)
      for (const a of o(this, er))
        if (a.isHandlingMimeForPasting(s.type)) {
          a.paste(s, this.currentLayer);
          return;
        }
    let n = e.getData("application/pdfjs");
    if (!n)
      return;
    try {
      n = JSON.parse(n);
    } catch (s) {
      dt(`paste: "${s.message}".`);
      return;
    }
    if (!Array.isArray(n))
      return;
    this.unselectAll();
    const r = this.currentLayer;
    try {
      const s = [];
      for (const c of n) {
        const u = await r.deserialize(c);
        if (!u)
          return;
        s.push(u);
      }
      const a = () => {
        for (const c of s)
          y(this, Y, oS).call(this, c);
        y(this, Y, aS).call(this, s);
      }, l = () => {
        for (const c of s)
          c.remove();
      };
      this.addCommands({
        cmd: a,
        undo: l,
        mustExec: !0
      });
    } catch (s) {
      dt(`paste: "${s.message}".`);
    }
  }
  keydown(t) {
    !this.isShiftKeyDown && t.key === "Shift" && (this.isShiftKeyDown = !0), o(this, Ne) !== vt.NONE && !this.isEditorHandlingKeyboard && Ah._keyboardManager.exec(this, t);
  }
  keyup(t) {
    this.isShiftKeyDown && t.key === "Shift" && (this.isShiftKeyDown = !1, o(this, Ea) && (p(this, Ea, !1), y(this, Y, np).call(this, "main_toolbar")));
  }
  onEditingAction({
    name: t
  }) {
    switch (t) {
      case "undo":
      case "redo":
      case "delete":
      case "selectAll":
        this[t]();
        break;
      case "highlightSelection":
        this.highlightSelection("context_menu");
        break;
      case "commentSelection":
        this.commentSelection("context_menu");
        break;
    }
  }
  updatePageIndex(t, e) {
    for (const r of o(this, zh).get(t) || [])
      r.pageIndex = e;
    const n = o(this, Bh).get(t);
    n && (n.pageIndex = e, o(this, we).set(e, n), o(this, ro) ? n.enable() : n.disable());
  }
  startUpdatePages() {
    p(this, Bh, new Map(o(this, we))), o(this, we).clear();
    const t = p(this, zh, /* @__PURE__ */ new Map()), e = (n) => {
      t.getOrInsertComputed(n.pageIndex, Nf).push(n);
    };
    for (const n of o(this, ue).values())
      e(n);
    for (const [n, r] of o(this, xn))
      n.startsWith(Mf) && !o(this, ue).has(n) && Number.isInteger(r == null ? void 0 : r.pageIndex) && e(r);
  }
  endUpdatePages() {
    p(this, Bh, null), p(this, zh, null);
  }
  clonePage(t, e) {
    for (const n of this.getEditors(t)) {
      const r = n.serialize(n.mode !== vt.HIGHLIGHT);
      r && (r.pageIndex = e, r.id = this.getId(), r.isClone = !0, delete r.popupRef, o(this, xn).setValue(r.id, r));
    }
  }
  findClonesForPage(t) {
    const e = [], {
      pageIndex: n
    } = t;
    for (const [r, s] of o(this, xn))
      s.pageIndex === n && s.isClone && (o(this, xn).remove(r), e.push(t.deserialize(s).then((a) => {
        a && (a.isClone = !0, t.addOrRebuild(a));
      })));
    return Promise.all(e);
  }
  setEditingState(t) {
    t ? (y(this, Y, oP).call(this), y(this, Y, cP).call(this), y(this, Y, Fn).call(this, {
      isEditing: o(this, Ne) !== vt.NONE,
      isEmpty: y(this, Y, ip).call(this),
      hasSomethingToUndo: o(this, ei).hasSomethingToUndo(),
      hasSomethingToRedo: o(this, ei).hasSomethingToRedo(),
      hasSelectedEditor: !1
    })) : (y(this, Y, aP).call(this), y(this, Y, uP).call(this), y(this, Y, Fn).call(this, {
      isEditing: !1
    }), this.disableUserSelect(!1));
  }
  registerEditorTypes(t) {
    if (!o(this, er)) {
      p(this, er, t);
      for (const e of o(this, er))
        y(this, Y, qs).call(this, e.defaultPropertiesToUpdate);
    }
  }
  getId() {
    return o(this, Q0).id;
  }
  get currentLayer() {
    return o(this, we).get(o(this, Aa));
  }
  getLayer(t) {
    return o(this, we).get(t);
  }
  get currentPageIndex() {
    return o(this, Aa);
  }
  addLayer(t) {
    o(this, we).set(t.pageIndex, t), o(this, ro) ? t.enable() : t.disable();
  }
  removeLayer(t) {
    o(this, we).delete(t.pageIndex);
  }
  async updateMode(t, e = null, n = !1, r = !1, s = !1, a = !1) {
    var l, c, u, h, d, f;
    if (o(this, Ne) !== t && !(o(this, nr) && (await o(this, nr).promise, !o(this, nr)))) {
      if (p(this, nr, Promise.withResolvers()), (l = o(this, wa)) == null || l.commitOrRemove(), o(this, Ne) === vt.POPUP && ((c = o(this, Qe)) == null || c.hideSidebar()), (u = o(this, Qe)) == null || u.destroyPopup(), p(this, Ne, t), t === vt.NONE) {
        this.setEditingState(!1), y(this, Y, fP).call(this);
        for (const g of o(this, ue).values())
          g.hideStandaloneCommentButton();
        (h = this._editorUndoBar) == null || h.hide(), this.toggleComment(null), o(this, nr).resolve();
        return;
      }
      for (const g of o(this, ue).values())
        g.addStandaloneCommentButton();
      t === vt.SIGNATURE && await ((d = o(this, Ca)) == null ? void 0 : d.loadSignatures()), n && En.clearPointerType(), this.setEditingState(!0), await y(this, Y, dP).call(this), this.unselectAll();
      for (const g of o(this, we).values())
        g.updateMode(t);
      if (t === vt.POPUP) {
        o(this, Nh) || p(this, Nh, await o(this, Gh).getAnnotationsByType(new Set(o(this, er).map((b) => b._editorType))));
        const g = /* @__PURE__ */ new Set(), v = [];
        for (const b of o(this, ue).values()) {
          const {
            annotationElementId: E,
            hasComment: w,
            deleted: A
          } = b;
          E && g.add(E), w && !A && v.push(b.getData());
        }
        for (const b of o(this, Nh)) {
          const {
            id: E,
            popupRef: w,
            contentsObj: A
          } = b;
          w && (A != null && A.str) && !g.has(E) && !o(this, ba).has(E) && v.push(b);
        }
        (f = o(this, Qe)) == null || f.showSidebar(v);
      }
      if (!e) {
        r && this.addNewEditorFromKeyboard(), o(this, nr).resolve();
        return;
      }
      for (const g of o(this, ue).values())
        g.uid === e ? (this.setSelected(g), a ? g.editComment() : s ? g.enterInEditMode() : g.focus()) : g.unselect();
      o(this, nr).resolve();
    }
  }
  addNewEditorFromKeyboard() {
    this.currentLayer.canCreateNewEmptyEditor() && this.currentLayer.addNewEditor();
  }
  updateToolbar(t) {
    t.mode !== o(this, Ne) && this._eventBus.dispatch("switchannotationeditormode", {
      source: this,
      ...t
    });
  }
  updateParams(t, e) {
    if (o(this, er)) {
      switch (t) {
        case Tt.CREATE:
          this.currentLayer.addNewEditor(e);
          return;
        case Tt.HIGHLIGHT_SHOW_ALL:
          this._eventBus.dispatch("reporttelemetry", {
            source: this,
            details: {
              type: "editing",
              data: {
                type: "highlight",
                action: "toggle_visibility"
              }
            }
          }), (o(this, Rg) || p(this, Rg, /* @__PURE__ */ new Map())).set(t, e), this.showAllEditors("highlight", e);
          break;
      }
      if (this.hasSelection)
        for (const n of o(this, Gt))
          n.updateParams(t, e);
      else
        for (const n of o(this, er))
          n.updateDefaultParams(t, e);
    }
  }
  showAllEditors(t, e, n = !1) {
    var s;
    for (const a of o(this, ue).values())
      a.editorType === t && a.show(e);
    (((s = o(this, Rg)) == null ? void 0 : s.get(Tt.HIGHLIGHT_SHOW_ALL)) ?? !0) !== e && y(this, Y, qs).call(this, [[Tt.HIGHLIGHT_SHOW_ALL, e]]);
  }
  enableWaiting(t = !1) {
    if (o(this, Dg) !== t) {
      p(this, Dg, t);
      for (const e of o(this, we).values())
        t ? e.disableClick() : e.enableClick(), e.div.classList.toggle("waiting", t);
    }
  }
  *getEditors(t) {
    for (const e of o(this, ue).values())
      e.pageIndex === t && (yield e);
  }
  getEditor(t) {
    return o(this, ue).get(t);
  }
  addEditor(t) {
    o(this, ue).set(t.id, t);
  }
  removeEditor(t) {
    var e, n;
    t.div.contains(document.activeElement) && (o(this, cs) && clearTimeout(o(this, cs)), p(this, cs, setTimeout(() => {
      this.focusMainContainer(), p(this, cs, null);
    }, 0))), o(this, ue).delete(t.id), t.annotationElementId && ((e = o(this, xa)) == null || e.delete(t.annotationElementId)), this.unselect(t), (!t.annotationElementId || !o(this, ba).has(t.annotationElementId)) && ((n = o(this, xn)) == null || n.remove(t.id));
  }
  addDeletedAnnotationElement(t) {
    o(this, ba).add(t.annotationElementId), this.addChangedExistingAnnotation(t), t.deleted = !0;
  }
  isDeletedAnnotationElement(t) {
    return o(this, ba).has(t);
  }
  removeDeletedAnnotationElement(t) {
    o(this, ba).delete(t.annotationElementId), this.removeChangedExistingAnnotation(t), t.deleted = !1;
  }
  setActiveEditor(t) {
    o(this, yi) !== t && (p(this, yi, t), t && y(this, Y, qs).call(this, t.propertiesToUpdate));
  }
  updateUI(t) {
    o(this, Y, pP) === t && y(this, Y, qs).call(this, t.propertiesToUpdate);
  }
  updateUIForDefaultProperties(t) {
    y(this, Y, qs).call(this, t.defaultPropertiesToUpdate);
  }
  toggleSelected(t) {
    if (o(this, Gt).has(t)) {
      o(this, Gt).delete(t), t.unselect(), y(this, Y, Fn).call(this, {
        hasSelectedEditor: this.hasSelection
      });
      return;
    }
    o(this, Gt).add(t), t.select(), y(this, Y, qs).call(this, t.propertiesToUpdate), y(this, Y, Fn).call(this, {
      hasSelectedEditor: !0
    });
  }
  setSelected(t) {
    var e, n;
    this.updateToolbar({
      mode: t.mode,
      editId: t.uid
    }), (e = o(this, wa)) == null || e.commitOrRemove();
    for (const r of o(this, Gt))
      r !== t && r.unselect();
    (n = o(this, Qe)) == null || n.destroyPopup(), o(this, Gt).clear(), o(this, Gt).add(t), t.select(), y(this, Y, qs).call(this, t.propertiesToUpdate), y(this, Y, Fn).call(this, {
      hasSelectedEditor: !0
    });
  }
  get firstSelectedEditor() {
    return o(this, Gt).values().next().value;
  }
  unselect(t) {
    t.unselect(), o(this, Gt).delete(t), y(this, Y, Fn).call(this, {
      hasSelectedEditor: this.hasSelection
    });
  }
  get hasSelection() {
    return o(this, Gt).size !== 0;
  }
  get isEnterHandled() {
    return o(this, Gt).size === 1 && this.firstSelectedEditor.isEnterHandled;
  }
  undo() {
    var t;
    o(this, ei).undo(), y(this, Y, Fn).call(this, {
      hasSomethingToUndo: o(this, ei).hasSomethingToUndo(),
      hasSomethingToRedo: o(this, ei).hasSomethingToRedo(),
      isEmpty: y(this, Y, ip).call(this)
    }), (t = this._editorUndoBar) == null || t.hide();
  }
  redo() {
    o(this, ei).redo(), y(this, Y, Fn).call(this, {
      hasSomethingToUndo: o(this, ei).hasSomethingToUndo(),
      hasSomethingToRedo: o(this, ei).hasSomethingToRedo(),
      isEmpty: y(this, Y, ip).call(this)
    });
  }
  addCommands(t) {
    o(this, ei).add(t), y(this, Y, Fn).call(this, {
      hasSomethingToUndo: !0,
      hasSomethingToRedo: !1,
      isEmpty: y(this, Y, ip).call(this)
    });
  }
  cleanUndoStack(t) {
    o(this, ei).cleanType(t);
  }
  delete() {
    var s;
    this.commitOrRemove();
    const t = (s = this.currentLayer) == null ? void 0 : s.endDrawingSession(!0);
    if (!this.hasSelection && !t)
      return;
    const e = t ? [t] : [...o(this, Gt)], n = () => {
      var a;
      (a = this._editorUndoBar) == null || a.show(r, e.length === 1 ? e[0].editorType : e.length);
      for (const l of e)
        l.remove();
    }, r = () => {
      for (const a of e)
        y(this, Y, oS).call(this, a);
    };
    this.addCommands({
      cmd: n,
      undo: r,
      mustExec: !0
    });
  }
  commitOrRemove() {
    var t;
    (t = o(this, yi)) == null || t.commitOrRemove();
  }
  hasSomethingToControl() {
    return o(this, yi) || this.hasSelection;
  }
  selectAll() {
    for (const t of o(this, Gt))
      t.commit();
    y(this, Y, aS).call(this, o(this, ue).values());
  }
  unselectAll() {
    var t, e;
    if (!(o(this, yi) && (o(this, yi).commitOrRemove(), o(this, Ne) !== vt.NONE)) && !((t = o(this, wa)) != null && t.commitOrRemove()) && ((e = o(this, Qe)) == null || e.destroyPopup(), !!this.hasSelection)) {
      for (const n of o(this, Gt))
        n.unselect();
      o(this, Gt).clear(), y(this, Y, Fn).call(this, {
        hasSelectedEditor: !1
      });
    }
  }
  translateSelectedEditors(t, e, n = !1) {
    if (n || this.commitOrRemove(), !this.hasSelection)
      return;
    o(this, Ta)[0] += t, o(this, Ta)[1] += e;
    const [r, s] = o(this, Ta), a = [...o(this, Gt)], l = 1e3;
    o(this, hs) && clearTimeout(o(this, hs)), p(this, hs, setTimeout(() => {
      p(this, hs, null), o(this, Ta)[0] = o(this, Ta)[1] = 0, this.addCommands({
        cmd: () => {
          for (const c of a)
            o(this, ue).has(c.id) && (c.translateInPage(r, s), c.translationDone());
        },
        undo: () => {
          for (const c of a)
            o(this, ue).has(c.id) && (c.translateInPage(-r, -s), c.translationDone());
        },
        mustExec: !1
      });
    }, l));
    for (const c of a)
      c.translateInPage(t, e), c.translationDone();
  }
  setUpDragSession() {
    if (this.hasSelection) {
      this.disableUserSelect(!0), p(this, ls, /* @__PURE__ */ new Map());
      for (const t of o(this, Gt))
        o(this, ls).set(t, {
          savedX: t.x,
          savedY: t.y,
          savedPageIndex: t.pageIndex,
          newX: 0,
          newY: 0,
          newPageIndex: -1
        });
    }
  }
  endDragSession() {
    if (!o(this, ls))
      return !1;
    this.disableUserSelect(!1);
    const t = o(this, ls);
    p(this, ls, null);
    let e = !1;
    for (const [{
      x: r,
      y: s,
      pageIndex: a
    }, l] of t)
      l.newX = r, l.newY = s, l.newPageIndex = a, e || (e = r !== l.savedX || s !== l.savedY || a !== l.savedPageIndex);
    if (!e)
      return !1;
    const n = (r, s, a, l) => {
      if (o(this, ue).has(r.id)) {
        const c = o(this, we).get(l);
        c ? r._setParentAndPosition(c, s, a) : (r.pageIndex = l, r.x = s, r.y = a);
      }
    };
    return this.addCommands({
      cmd: () => {
        for (const [r, {
          newX: s,
          newY: a,
          newPageIndex: l
        }] of t)
          n(r, s, a, l);
      },
      undo: () => {
        for (const [r, {
          savedX: s,
          savedY: a,
          savedPageIndex: l
        }] of t)
          n(r, s, a, l);
      },
      mustExec: !0
    }), !0;
  }
  dragSelectedEditors(t, e) {
    if (o(this, ls))
      for (const n of o(this, ls).keys())
        n.drag(t, e);
  }
  rebuild(t) {
    if (t.parent === null) {
      const e = this.getLayer(t.pageIndex);
      e ? (e.changeParent(t), e.addOrRebuild(t)) : (this.addEditor(t), this.addToAnnotationStorage(t), t.rebuild());
    } else
      t.parent.addOrRebuild(t);
  }
  get isEditorHandlingKeyboard() {
    var t;
    return ((t = this.getActive()) == null ? void 0 : t.shouldGetKeyboardEvents()) || o(this, Gt).size === 1 && this.firstSelectedEditor.shouldGetKeyboardEvents();
  }
  isActive(t) {
    return o(this, yi) === t;
  }
  getActive() {
    return o(this, yi);
  }
  getMode() {
    return o(this, Ne);
  }
  isEditingMode() {
    return o(this, Ne) !== vt.NONE;
  }
  get imageManager() {
    return G(this, "imageManager", new nS());
  }
  getSelectionBoxes(t) {
    if (!t)
      return null;
    const e = document.getSelection();
    for (let u = 0, h = e.rangeCount; u < h; u++)
      if (!t.contains(e.getRangeAt(u).commonAncestorContainer))
        return null;
    const {
      x: n,
      y: r,
      width: s,
      height: a
    } = t.getBoundingClientRect();
    let l;
    switch (t.getAttribute("data-main-rotation")) {
      case "90":
        l = (u, h, d, f) => ({
          x: (h - r) / a,
          y: 1 - (u + d - n) / s,
          width: f / a,
          height: d / s
        });
        break;
      case "180":
        l = (u, h, d, f) => ({
          x: 1 - (u + d - n) / s,
          y: 1 - (h + f - r) / a,
          width: d / s,
          height: f / a
        });
        break;
      case "270":
        l = (u, h, d, f) => ({
          x: 1 - (h + f - r) / a,
          y: (u - n) / s,
          width: f / a,
          height: d / s
        });
        break;
      default:
        l = (u, h, d, f) => ({
          x: (u - n) / s,
          y: (h - r) / a,
          width: d / s,
          height: f / a
        });
        break;
    }
    const c = [];
    for (let u = 0, h = e.rangeCount; u < h; u++) {
      const d = e.getRangeAt(u);
      if (!d.collapsed)
        for (const {
          x: f,
          y: g,
          width: v,
          height: b
        } of d.getClientRects())
          v === 0 || b === 0 || c.push(l(f, g, v, b));
    }
    return c.length === 0 ? null : c;
  }
  addChangedExistingAnnotation({
    annotationElementId: t,
    id: e
  }) {
    (o(this, Uh) || p(this, Uh, /* @__PURE__ */ new Map())).set(t, e);
  }
  removeChangedExistingAnnotation({
    annotationElementId: t
  }) {
    var e;
    (e = o(this, Uh)) == null || e.delete(t);
  }
  renderAnnotationElement(t) {
    var r;
    const e = (r = o(this, Uh)) == null ? void 0 : r.get(t.data.id);
    if (!e)
      return;
    const n = o(this, xn).getRawValue(e);
    n && (o(this, Ne) === vt.NONE && !n.hasBeenModified || n.renderAnnotationElement(t));
  }
  setMissingCanvas(t, e, n) {
    var s;
    const r = (s = o(this, xa)) == null ? void 0 : s.get(t);
    r && (r.setCanvas(e, n), o(this, xa).delete(t));
  }
  addMissingCanvas(t, e) {
    (o(this, xa) || p(this, xa, /* @__PURE__ */ new Map())).set(t, e);
  }
};
Fh = new WeakMap(), yi = new WeakMap(), Nh = new WeakMap(), ue = new WeakMap(), we = new WeakMap(), Bh = new WeakMap(), zh = new WeakMap(), jh = new WeakMap(), xn = new WeakMap(), Uh = new WeakMap(), ei = new WeakMap(), Qe = new WeakMap(), va = new WeakMap(), wa = new WeakMap(), Aa = new WeakMap(), ba = new WeakMap(), ls = new WeakMap(), er = new WeakMap(), oc = new WeakMap(), Pg = new WeakMap(), Mg = new WeakMap(), Hh = new WeakMap(), Ig = new WeakMap(), cs = new WeakMap(), Sa = new WeakMap(), $h = new WeakMap(), Ea = new WeakMap(), us = new WeakMap(), Q0 = new WeakMap(), ro = new WeakMap(), Vh = new WeakMap(), Dg = new WeakMap(), _a = new WeakMap(), ac = new WeakMap(), Wh = new WeakMap(), xa = new WeakMap(), Og = new WeakMap(), Ne = new WeakMap(), Gt = new WeakMap(), so = new WeakMap(), Ca = new WeakMap(), ka = new WeakMap(), Rg = new WeakMap(), Gh = new WeakMap(), Lg = new WeakMap(), Ta = new WeakMap(), hs = new WeakMap(), oo = new WeakMap(), Fg = new WeakMap(), Ng = new WeakMap(), nr = new WeakMap(), Y = new WeakSet(), Av = function({
  anchorNode: t
}) {
  return t.nodeType === Node.TEXT_NODE ? t.parentElement : t;
}, rS = function(t) {
  const {
    currentLayer: e
  } = this;
  if (e.hasTextLayer(t))
    return e;
  for (const n of o(this, we).values())
    if (n.hasTextLayer(t))
      return n;
  return null;
}, iP = function() {
  const t = document.getSelection();
  if (!t || t.isCollapsed)
    return;
  const n = y(this, Y, Av).call(this, t).closest(".textLayer"), r = this.getSelectionBoxes(n);
  r && (o(this, us) || p(this, us, new z2(this)), o(this, us).show(n, r, this.direction === "ltr"));
}, rP = function() {
  var s, a, l;
  const t = document.getSelection();
  if (!t || t.isCollapsed) {
    o(this, so) && ((s = o(this, us)) == null || s.hide(), p(this, so, null), y(this, Y, Fn).call(this, {
      hasSelectedText: !1
    }));
    return;
  }
  const {
    anchorNode: e
  } = t;
  if (e === o(this, so))
    return;
  const r = y(this, Y, Av).call(this, t).closest(".textLayer");
  if (!r) {
    o(this, so) && ((a = o(this, us)) == null || a.hide(), p(this, so, null), y(this, Y, Fn).call(this, {
      hasSelectedText: !1
    }));
    return;
  }
  if ((l = o(this, us)) == null || l.hide(), p(this, so, e), y(this, Y, Fn).call(this, {
    hasSelectedText: !0
  }), !(o(this, Ne) !== vt.HIGHLIGHT && o(this, Ne) !== vt.NONE) && (o(this, Ne) === vt.HIGHLIGHT && this.showAllEditors("highlight", !0, !0), p(this, Ea, this.isShiftKeyDown), !this.isShiftKeyDown)) {
    const c = o(this, Ne) === vt.HIGHLIGHT ? y(this, Y, rS).call(this, r) : null;
    if (c == null || c.toggleDrawing(), o(this, Vh)) {
      const u = new AbortController(), h = this.combinedSignal(u), d = (f) => {
        f.type === "pointerup" && f.button !== 0 || (u.abort(), c == null || c.toggleDrawing(!0), f.type === "pointerup" && y(this, Y, np).call(this, "main_toolbar"));
      };
      window.addEventListener("pointerup", d, {
        signal: h
      }), window.addEventListener("blur", d, {
        signal: h
      });
    } else
      c == null || c.toggleDrawing(!0), y(this, Y, np).call(this, "main_toolbar");
  }
}, np = function(t = "") {
  o(this, Ne) === vt.HIGHLIGHT ? this.highlightSelection(t) : o(this, Pg) && y(this, Y, iP).call(this);
}, sP = function() {
  document.addEventListener("selectionchange", y(this, Y, rP).bind(this), {
    signal: this._signal
  });
}, oP = function() {
  if (o(this, Sa))
    return;
  p(this, Sa, new AbortController());
  const t = this.combinedSignal(o(this, Sa));
  window.addEventListener("focus", this.focus.bind(this), {
    signal: t
  }), window.addEventListener("blur", this.blur.bind(this), {
    signal: t
  });
}, aP = function() {
  var t;
  (t = o(this, Sa)) == null || t.abort(), p(this, Sa, null);
}, sS = function() {
  if (o(this, _a))
    return;
  p(this, _a, new AbortController());
  const t = this.combinedSignal(o(this, _a));
  window.addEventListener("keydown", this.keydown.bind(this), {
    signal: t
  }), window.addEventListener("keyup", this.keyup.bind(this), {
    signal: t
  });
}, lP = function() {
  var t;
  (t = o(this, _a)) == null || t.abort(), p(this, _a, null);
}, cP = function() {
  if (o(this, va))
    return;
  p(this, va, new AbortController());
  const t = this.combinedSignal(o(this, va));
  document.addEventListener("copy", this.copy.bind(this), {
    signal: t
  }), document.addEventListener("cut", this.cut.bind(this), {
    signal: t
  }), document.addEventListener("paste", this.paste.bind(this), {
    signal: t
  });
}, uP = function() {
  var t;
  (t = o(this, va)) == null || t.abort(), p(this, va, null);
}, hP = function() {
  const t = this._signal;
  document.addEventListener("dragover", this.dragOver.bind(this), {
    signal: t
  }), document.addEventListener("drop", this.drop.bind(this), {
    signal: t
  });
}, Fn = function(t) {
  Object.entries(t).some(([n, r]) => o(this, Lg)[n] !== r) && (this._eventBus.dispatch("editingstateschanged", {
    source: this,
    details: Object.assign(o(this, Lg), t)
  }), o(this, Ne) === vt.HIGHLIGHT && t.hasSelectedEditor === !1 && y(this, Y, qs).call(this, [[Tt.HIGHLIGHT_FREE, !0]]));
}, qs = function(t) {
  this._eventBus.dispatch("annotationeditorparamschanged", {
    source: this,
    details: t
  });
}, dP = async function() {
  if (!o(this, ro)) {
    p(this, ro, !0);
    const t = [];
    for (const e of o(this, we).values())
      t.push(e.enable());
    await Promise.all(t);
    for (const e of o(this, ue).values())
      e.enable();
  }
}, fP = function() {
  if (this.unselectAll(), o(this, ro)) {
    p(this, ro, !1);
    for (const t of o(this, we).values())
      t.disable();
    for (const t of o(this, ue).values())
      t.disable();
  }
}, oS = function(t) {
  const e = o(this, we).get(t.pageIndex);
  e ? e.addOrRebuild(t) : (this.addEditor(t), this.addToAnnotationStorage(t));
}, pP = function() {
  let t = null;
  for (t of o(this, Gt))
    ;
  return t;
}, ip = function() {
  if (o(this, ue).size === 0)
    return !0;
  if (o(this, ue).size === 1)
    for (const t of o(this, ue).values())
      return t.isEmpty();
  return !1;
}, aS = function(t) {
  for (const e of o(this, Gt))
    e.unselect();
  o(this, Gt).clear();
  for (const e of t)
    e.isEmpty() || (o(this, Gt).add(e), e.select());
  y(this, Y, Fn).call(this, {
    hasSelectedEditor: this.hasSelection
  });
}, D(Ah, "TRANSLATE_SMALL", 1), D(Ah, "TRANSLATE_BIG", 10);
let Gu = Ah;
var Ze, ds, kr, Xh, fs, vi, Yh, ps, ni, ao, lc, gs, Pa, Xr, rp, bv;
const Nn = class Nn {
  constructor(t) {
    m(this, Xr);
    m(this, Ze, null);
    m(this, ds, !1);
    m(this, kr, null);
    m(this, Xh, null);
    m(this, fs, null);
    m(this, vi, null);
    m(this, Yh, !1);
    m(this, ps, null);
    m(this, ni, null);
    m(this, ao, null);
    m(this, lc, null);
    m(this, gs, !1);
    p(this, ni, t), p(this, gs, t._uiManager.useNewAltTextFlow), o(Nn, Pa) || p(Nn, Pa, Object.freeze({
      added: "pdfjs-editor-new-alt-text-added-button",
      "added-label": "pdfjs-editor-new-alt-text-added-button-label",
      missing: "pdfjs-editor-new-alt-text-missing-button",
      "missing-label": "pdfjs-editor-new-alt-text-missing-button-label",
      review: "pdfjs-editor-new-alt-text-to-review-button",
      "review-label": "pdfjs-editor-new-alt-text-to-review-button-label"
    }));
  }
  static initialize(t) {
    Nn._l10n ?? (Nn._l10n = t);
  }
  async render() {
    const t = p(this, kr, document.createElement("button"));
    t.className = "altText", t.tabIndex = "0";
    const e = p(this, Xh, document.createElement("span"));
    t.append(e), o(this, gs) ? (t.classList.add("new"), t.setAttribute("data-l10n-id", o(Nn, Pa).missing), e.setAttribute("data-l10n-id", o(Nn, Pa)["missing-label"])) : (t.setAttribute("data-l10n-id", "pdfjs-editor-alt-text-button"), e.setAttribute("data-l10n-id", "pdfjs-editor-alt-text-button-label"));
    const n = o(this, ni)._uiManager._signal;
    t.addEventListener("contextmenu", Zr, {
      signal: n
    }), t.addEventListener("pointerdown", (s) => s.stopPropagation(), {
      signal: n
    });
    const r = (s) => {
      s.preventDefault(), o(this, ni)._uiManager.editAltText(o(this, ni)), o(this, gs) && o(this, ni)._reportTelemetry({
        action: "pdfjs.image.alt_text.image_status_label_clicked",
        data: {
          label: o(this, Xr, rp)
        }
      });
    };
    return t.addEventListener("click", r, {
      capture: !0,
      signal: n
    }), t.addEventListener("keydown", (s) => {
      s.target === t && s.key === "Enter" && (p(this, Yh, !0), r(s));
    }, {
      signal: n
    }), await y(this, Xr, bv).call(this), t;
  }
  finish() {
    o(this, kr) && (o(this, kr).focus({
      focusVisible: o(this, Yh)
    }), p(this, Yh, !1));
  }
  isEmpty() {
    return o(this, gs) ? o(this, Ze) === null : !o(this, Ze) && !o(this, ds);
  }
  hasData() {
    return o(this, gs) ? o(this, Ze) !== null || !!o(this, ao) : this.isEmpty();
  }
  get guessedText() {
    return o(this, ao);
  }
  async setGuessedText(t) {
    o(this, Ze) === null && (p(this, ao, t), p(this, lc, await Nn._l10n.get("pdfjs-editor-new-alt-text-generated-alt-text-with-disclaimer", {
      generatedAltText: t
    })), y(this, Xr, bv).call(this));
  }
  toggleAltTextBadge(t = !1) {
    var e;
    if (!o(this, gs) || o(this, Ze)) {
      (e = o(this, ps)) == null || e.remove(), p(this, ps, null);
      return;
    }
    if (!o(this, ps)) {
      const n = p(this, ps, document.createElement("div"));
      n.className = "noAltTextBadge", o(this, ni).div.append(n);
    }
    o(this, ps).classList.toggle("hidden", !t);
  }
  serialize(t) {
    let e = o(this, Ze);
    return !t && o(this, ao) === e && (e = o(this, lc)), {
      altText: e,
      decorative: o(this, ds),
      guessedText: o(this, ao),
      textWithDisclaimer: o(this, lc)
    };
  }
  get data() {
    return {
      altText: o(this, Ze),
      decorative: o(this, ds)
    };
  }
  set data({
    altText: t,
    decorative: e,
    guessedText: n,
    textWithDisclaimer: r,
    cancel: s = !1
  }) {
    n && (p(this, ao, n), p(this, lc, r)), !(o(this, Ze) === t && o(this, ds) === e) && (s || (p(this, Ze, t), p(this, ds, e)), y(this, Xr, bv).call(this));
  }
  toggle(t = !1) {
    o(this, kr) && (!t && o(this, vi) && (clearTimeout(o(this, vi)), p(this, vi, null)), o(this, kr).disabled = !t);
  }
  shown() {
    o(this, ni)._reportTelemetry({
      action: "pdfjs.image.alt_text.image_status_label_displayed",
      data: {
        label: o(this, Xr, rp)
      }
    });
  }
  destroy() {
    var t, e;
    (t = o(this, kr)) == null || t.remove(), p(this, kr, null), p(this, Xh, null), p(this, fs, null), (e = o(this, ps)) == null || e.remove(), p(this, ps, null);
  }
};
Ze = new WeakMap(), ds = new WeakMap(), kr = new WeakMap(), Xh = new WeakMap(), fs = new WeakMap(), vi = new WeakMap(), Yh = new WeakMap(), ps = new WeakMap(), ni = new WeakMap(), ao = new WeakMap(), lc = new WeakMap(), gs = new WeakMap(), Pa = new WeakMap(), Xr = new WeakSet(), rp = function() {
  return o(this, Ze) && "added" || o(this, Ze) === null && this.guessedText && "review" || "missing";
}, bv = async function() {
  var r, s, a;
  const t = o(this, kr);
  if (!t)
    return;
  if (o(this, gs)) {
    if (t.classList.toggle("done", !!o(this, Ze)), t.setAttribute("data-l10n-id", o(Nn, Pa)[o(this, Xr, rp)]), (r = o(this, Xh)) == null || r.setAttribute("data-l10n-id", o(Nn, Pa)[`${o(this, Xr, rp)}-label`]), !o(this, Ze)) {
      (s = o(this, fs)) == null || s.remove();
      return;
    }
  } else {
    if (!o(this, Ze) && !o(this, ds)) {
      t.classList.remove("done"), (a = o(this, fs)) == null || a.remove();
      return;
    }
    t.classList.add("done"), t.setAttribute("data-l10n-id", "pdfjs-editor-alt-text-edit-button");
  }
  let e = o(this, fs);
  if (!e) {
    p(this, fs, e = document.createElement("span")), e.className = "tooltip", e.setAttribute("role", "tooltip"), e.id = `alt-text-tooltip-${o(this, ni).id}`;
    const l = 100, c = o(this, ni)._uiManager._signal;
    c.addEventListener("abort", () => {
      clearTimeout(o(this, vi)), p(this, vi, null);
    }, {
      once: !0
    }), t.addEventListener("mouseenter", () => {
      p(this, vi, setTimeout(() => {
        p(this, vi, null), o(this, fs).classList.add("show"), o(this, ni)._reportTelemetry({
          action: "alt_text_tooltip"
        });
      }, l));
    }, {
      signal: c
    }), t.addEventListener("mouseleave", () => {
      var u;
      o(this, vi) && (clearTimeout(o(this, vi)), p(this, vi, null)), (u = o(this, fs)) == null || u.classList.remove("show");
    }, {
      signal: c
    });
  }
  o(this, ds) ? e.setAttribute("data-l10n-id", "pdfjs-editor-alt-text-decorative-tooltip") : (e.removeAttribute("data-l10n-id"), e.textContent = o(this, Ze)), e.parentNode || t.append(e);
  const n = o(this, ni).getElementForAltText();
  n == null || n.setAttribute("aria-describedby", e.id);
}, m(Nn, Pa, null), D(Nn, "_l10n", null);
let z0 = Nn;
var ln, ir, cc, Zt, Bg, Ma, rr, Ia, Da, uc, zg, lS;
class qy {
  constructor(t) {
    m(this, zg);
    m(this, ln, null);
    m(this, ir, null);
    m(this, cc, !1);
    m(this, Zt, null);
    m(this, Bg, null);
    m(this, Ma, null);
    m(this, rr, null);
    m(this, Ia, null);
    m(this, Da, !1);
    m(this, uc, null);
    p(this, Zt, t);
  }
  renderForToolbar() {
    const t = p(this, ir, document.createElement("button"));
    return t.className = "comment", y(this, zg, lS).call(this, t, !1);
  }
  renderForStandalone() {
    const t = p(this, ln, document.createElement("button"));
    t.className = "annotationCommentButton";
    const e = o(this, Zt).commentButtonPosition;
    if (e) {
      const {
        style: n
      } = t;
      n.insetInlineEnd = `calc(${100 * (o(this, Zt)._uiManager.direction === "ltr" ? 1 - e[0] : e[0])}% - var(--comment-button-dim))`, n.top = `calc(${100 * e[1]}% - var(--comment-button-dim))`;
      const r = o(this, Zt).commentButtonColor;
      r && (n.backgroundColor = r);
    }
    return y(this, zg, lS).call(this, t, !0);
  }
  focusButton() {
    setTimeout(() => {
      var t;
      (t = o(this, ln) ?? o(this, ir)) == null || t.focus();
    }, 0);
  }
  onUpdatedColor() {
    if (!o(this, ln))
      return;
    const t = o(this, Zt).commentButtonColor;
    t && (o(this, ln).style.backgroundColor = t), o(this, Zt)._uiManager.updatePopupColor(o(this, Zt));
  }
  get commentButtonWidth() {
    var t;
    return (((t = o(this, ln)) == null ? void 0 : t.getBoundingClientRect().width) ?? 0) / o(this, Zt).parent.boundingClientRect.width;
  }
  get commentPopupPositionInLayer() {
    if (o(this, uc))
      return o(this, uc);
    if (!o(this, ln))
      return null;
    const {
      x: t,
      y: e,
      height: n
    } = o(this, ln).getBoundingClientRect(), {
      x: r,
      y: s,
      width: a,
      height: l
    } = o(this, Zt).parent.boundingClientRect;
    return [(t - r) / a, (e + n - s) / l];
  }
  set commentPopupPositionInLayer(t) {
    p(this, uc, t);
  }
  hasDefaultPopupPosition() {
    return o(this, uc) === null;
  }
  removeStandaloneCommentButton() {
    var t;
    (t = o(this, ln)) == null || t.remove(), p(this, ln, null);
  }
  removeToolbarCommentButton() {
    var t;
    (t = o(this, ir)) == null || t.remove(), p(this, ir, null);
  }
  setCommentButtonStates({
    selected: t,
    hasPopup: e
  }) {
    o(this, ln) && (o(this, ln).classList.toggle("selected", t), o(this, ln).ariaExpanded = e);
  }
  edit(t) {
    const e = this.commentPopupPositionInLayer;
    let n, r;
    if (e)
      [n, r] = e;
    else {
      [n, r] = o(this, Zt).commentButtonPosition;
      const {
        width: h,
        height: d,
        x: f,
        y: g
      } = o(this, Zt);
      n = f + n * h, r = g + r * d;
    }
    const s = o(this, Zt).parent.boundingClientRect, {
      x: a,
      y: l,
      width: c,
      height: u
    } = s;
    o(this, Zt)._uiManager.editComment(o(this, Zt), a + n * c, l + r * u, {
      ...t,
      parentDimensions: s
    });
  }
  finish() {
    o(this, ir) && (o(this, ir).focus({
      focusVisible: o(this, cc)
    }), p(this, cc, !1));
  }
  isDeleted() {
    return o(this, Da) || o(this, rr) === "";
  }
  isEmpty() {
    return o(this, rr) === null;
  }
  hasBeenEdited() {
    return this.isDeleted() || o(this, rr) !== o(this, Bg);
  }
  serialize() {
    return this.data;
  }
  get data() {
    return {
      text: o(this, rr),
      richText: o(this, Ma),
      date: o(this, Ia),
      deleted: this.isDeleted()
    };
  }
  set data(t) {
    if (t !== o(this, rr) && p(this, Ma, null), t === null) {
      p(this, rr, ""), p(this, Da, !0);
      return;
    }
    p(this, rr, t), p(this, Ia, /* @__PURE__ */ new Date()), p(this, Da, !1);
  }
  restoreData({
    text: t,
    richText: e,
    date: n
  }) {
    p(this, rr, t), p(this, Ma, e), p(this, Ia, n), p(this, Da, !1);
  }
  setInitialText(t, e = null) {
    p(this, Bg, t), this.data = t, p(this, Ia, null), p(this, Ma, e);
  }
  shown() {
  }
  destroy() {
    var t, e;
    (t = o(this, ir)) == null || t.remove(), p(this, ir, null), (e = o(this, ln)) == null || e.remove(), p(this, ln, null), p(this, rr, ""), p(this, Ma, null), p(this, Ia, null), p(this, Zt, null), p(this, cc, !1), p(this, Da, !1);
  }
}
ln = new WeakMap(), ir = new WeakMap(), cc = new WeakMap(), Zt = new WeakMap(), Bg = new WeakMap(), Ma = new WeakMap(), rr = new WeakMap(), Ia = new WeakMap(), Da = new WeakMap(), uc = new WeakMap(), zg = new WeakSet(), lS = function(t, e) {
  if (!o(this, Zt)._uiManager.hasCommentManager())
    return null;
  t.tabIndex = "0", t.ariaHasPopup = "dialog", e ? (t.ariaControls = "commentPopup", t.setAttribute("data-l10n-id", "pdfjs-show-comment-button")) : (t.ariaControlsElements = [o(this, Zt)._uiManager.getCommentDialogElement()], t.setAttribute("data-l10n-id", "pdfjs-editor-add-comment-button"));
  const n = o(this, Zt)._uiManager._signal;
  if (!(n instanceof AbortSignal) || n.aborted)
    return t;
  t.addEventListener("contextmenu", Zr, {
    signal: n
  }), e && (t.addEventListener("focusin", (s) => {
    o(this, Zt)._focusEventsAllowed = !1, Ge(s);
  }, {
    capture: !0,
    signal: n
  }), t.addEventListener("focusout", (s) => {
    o(this, Zt)._focusEventsAllowed = !0, Ge(s);
  }, {
    capture: !0,
    signal: n
  })), t.addEventListener("pointerdown", (s) => s.stopPropagation(), {
    signal: n
  });
  const r = (s) => {
    s.preventDefault(), t === o(this, ir) ? this.edit() : o(this, Zt).toggleComment(!0);
  };
  return t.addEventListener("click", r, {
    capture: !0,
    signal: n
  }), t.addEventListener("keydown", (s) => {
    s.target === t && s.key === "Enter" && (p(this, cc, !0), r(s));
  }, {
    signal: n
  }), t.addEventListener("pointerenter", () => {
    o(this, Zt).toggleComment(!1, !0);
  }, {
    signal: n
  }), t.addEventListener("pointerleave", () => {
    o(this, Zt).toggleComment(!1, !1);
  }, {
    signal: n
  }), t;
};
function Vx(i) {
  i.preventDefault();
}
const Wx = 1e-4;
function zA(i) {
  return i.cancelable ? (Ge(i), !0) : (i.stopPropagation(), !1);
}
var Kh, Oa, jg, Ug, Hg, $g, Vg, hc, Ra, lo, dc, ms, co, fc, uo, La, ge, mP, cS, uS, hS, Sv, yP, vP, dS;
class gP {
  constructor({
    container: t,
    isPinchingDisabled: e = null,
    isPinchingStopped: n = null,
    onPinchStart: r = null,
    onPinching: s = null,
    onPinchEnd: a = null,
    onPanning: l = null,
    signal: c
  }) {
    m(this, ge);
    m(this, Kh);
    m(this, Oa, !1);
    m(this, jg, null);
    m(this, Ug);
    m(this, Hg);
    m(this, $g);
    m(this, Vg);
    m(this, hc);
    m(this, Ra, !1);
    m(this, lo, null);
    m(this, dc);
    m(this, ms, /* @__PURE__ */ new Set());
    m(this, co, null);
    m(this, fc);
    m(this, uo, null);
    m(this, La, 0);
    p(this, Kh, t), p(this, jg, n), p(this, Ug, e), p(this, Hg, r), p(this, $g, s), p(this, Vg, a), p(this, hc, l), p(this, fc, new AbortController()), p(this, dc, AbortSignal.any([c, o(this, fc).signal])), t.addEventListener("touchstart", y(this, ge, mP).bind(this), {
      passive: !1,
      signal: o(this, dc)
    });
  }
  get MIN_TOUCH_DISTANCE_TO_PINCH() {
    return 35 / $i.pixelRatio;
  }
  get MIN_TOUCH_DISTANCE_TO_SCALE() {
    return 4 / $i.pixelRatio;
  }
  destroy() {
    var t, e;
    y(this, ge, dS).call(this), o(this, ms).clear(), (t = o(this, fc)) == null || t.abort(), p(this, fc, null), (e = o(this, lo)) == null || e.abort(), p(this, lo, null);
  }
}
Kh = new WeakMap(), Oa = new WeakMap(), jg = new WeakMap(), Ug = new WeakMap(), Hg = new WeakMap(), $g = new WeakMap(), Vg = new WeakMap(), hc = new WeakMap(), Ra = new WeakMap(), lo = new WeakMap(), dc = new WeakMap(), ms = new WeakMap(), co = new WeakMap(), fc = new WeakMap(), uo = new WeakMap(), La = new WeakMap(), ge = new WeakSet(), mP = function(t) {
  var n, r;
  if ((n = o(this, Ug)) != null && n.call(this))
    return;
  y(this, ge, uS).call(this, t);
  const e = o(this, ms);
  for (const {
    identifier: s
  } of t.changedTouches)
    e.add(s);
  if (e.size === 1) {
    y(this, ge, cS).call(this);
    return;
  }
  if (!o(this, uo)) {
    p(this, uo, new AbortController());
    const s = AbortSignal.any([o(this, dc), o(this, uo).signal]), a = o(this, Kh), l = {
      signal: s,
      capture: !1,
      passive: !1
    };
    a.addEventListener("touchmove", y(this, ge, yP).bind(this), l);
    const c = y(this, ge, vP).bind(this);
    a.addEventListener("touchend", c, l), a.addEventListener("touchcancel", c, l), l.capture = !0, a.addEventListener("pointerdown", Ge, l), a.addEventListener("pointermove", Ge, l), a.addEventListener("pointercancel", Vx, l), a.addEventListener("pointerup", Vx, l), (r = o(this, Hg)) == null || r.call(this);
  }
  p(this, Ra, zA(t)), y(this, ge, Sv).call(this, t);
}, cS = function() {
  if (o(this, lo))
    return;
  const t = p(this, lo, new AbortController()), e = AbortSignal.any([o(this, dc), t.signal]), n = o(this, Kh), r = {
    capture: !0,
    signal: e,
    passive: !1
  }, s = (a) => {
    var l;
    a.pointerType === "touch" && ((l = o(this, lo)) == null || l.abort(), p(this, lo, null));
  };
  n.addEventListener("pointerdown", (a) => {
    a.pointerType === "touch" && (Ge(a), s(a));
  }, r), n.addEventListener("pointerup", s, r), n.addEventListener("pointercancel", s, r);
}, uS = function(t) {
  const e = o(this, ms);
  if (e.size === 0)
    return;
  const n = p(this, ms, /* @__PURE__ */ new Set());
  for (const {
    identifier: r
  } of t.touches)
    e.has(r) && n.add(r);
}, hS = function(t) {
  const e = o(this, ms), n = [];
  for (const r of t.touches)
    e.has(r.identifier) && n.push(r);
  return n;
}, Sv = function(t) {
  var s;
  const e = y(this, ge, hS).call(this, t);
  if (e.length !== 2 || (s = o(this, jg)) != null && s.call(this)) {
    p(this, co, null);
    return;
  }
  const [n, r] = e;
  p(this, co, {
    touch0X: n.screenX,
    touch0Y: n.screenY,
    touch1X: r.screenX,
    touch1Y: r.screenY,
    panX: (n.clientX + r.clientX) / 2,
    panY: (n.clientY + r.clientY) / 2,
    screenPanX: (n.screenX + r.screenX) / 2,
    screenPanY: (n.screenY + r.screenY) / 2
  });
}, yP = function(t) {
  var j, z, B, F;
  if (!o(this, co))
    return;
  const e = y(this, ge, hS).call(this, t);
  if (e.length !== 2)
    return;
  const n = o(this, Ra);
  if (p(this, Ra, zA(t)), !o(this, Ra))
    return;
  if (!n) {
    y(this, ge, Sv).call(this, t);
    return;
  }
  const [r, s] = e, {
    screenX: a,
    screenY: l
  } = r, {
    screenX: c,
    screenY: u
  } = s, h = o(this, co), {
    touch0X: d,
    touch0Y: f,
    touch1X: g,
    touch1Y: v,
    panX: b,
    panY: E
  } = h, w = g - d, A = v - f, S = c - a, x = u - l, T = (r.clientX + s.clientX) / 2, k = (r.clientY + s.clientY) / 2;
  h.panX = T, h.panY = k;
  const P = T - b, _ = k - E, C = (a + c) / 2, M = (l + u) / 2, R = Math.hypot(C - h.screenPanX, M - h.screenPanY);
  h.screenPanX = C, h.screenPanY = M;
  const N = Math.hypot(S, x), H = Math.hypot(w, A), Q = o(this, Oa) ? this.MIN_TOUCH_DISTANCE_TO_SCALE : this.MIN_TOUCH_DISTANCE_TO_PINCH + 2 * R;
  if (N < Wx || H < Wx || Math.abs(H - N) <= Q) {
    (P || _) && ((j = o(this, hc)) == null || j.call(this, P, _));
    return;
  }
  h.touch0X = a, h.touch0Y = l, h.touch1X = c, h.touch1Y = u;
  const lt = Math.sign(N - H);
  if (!o(this, Oa)) {
    p(this, Oa, !0), p(this, La, lt), (P || _) && ((z = o(this, hc)) == null || z.call(this, P, _));
    return;
  }
  if (o(this, La)) {
    const X = o(this, La);
    if (p(this, La, 0), lt !== X && Math.abs(N - H) <= 2 * R) {
      p(this, Oa, !1), (P || _) && ((B = o(this, hc)) == null || B.call(this, P, _));
      return;
    }
  }
  (F = o(this, $g)) == null || F.call(this, [b, E], H, N, P, _);
}, vP = function(t) {
  if (y(this, ge, uS).call(this, t), o(this, ms).size >= 2) {
    y(this, ge, Sv).call(this, t);
    return;
  }
  const e = !!o(this, co);
  y(this, ge, dS).call(this), o(this, ms).size === 1 && y(this, ge, cS).call(this), e && zA(t);
}, dS = function() {
  var t;
  p(this, co, null), p(this, Oa, !1), p(this, La, 0), p(this, Ra, !1), o(this, uo) && (o(this, uo).abort(), p(this, uo, null), (t = o(this, Vg)) == null || t.call(this));
};
var pc, Tr, he, Ht, ho, qh, Fa, Wg, cn, gc, fo, sr, Na, Gg, mc, wi, Xg, yc, po, ys, Qh, Zh, or, Ba, Yg, Z0, at, fS, Jh, Ev, _v, wP, AP, pS, xv, gS, bP, SP, EP, mS, _P, yS, vS, xP, CP, kP, wS, sp, AS;
const yt = class yt {
  constructor(t) {
    m(this, at);
    m(this, pc, null);
    m(this, Tr, null);
    m(this, he, null);
    m(this, Ht, null);
    m(this, ho, null);
    m(this, qh, !1);
    m(this, Fa, null);
    m(this, Wg, "");
    m(this, cn, null);
    m(this, gc, null);
    m(this, fo, null);
    m(this, sr, null);
    m(this, Na, null);
    m(this, Gg, "");
    m(this, mc, !1);
    m(this, wi, null);
    m(this, Xg, !1);
    m(this, yc, !1);
    m(this, po, !1);
    m(this, ys, null);
    m(this, Qh, 0);
    m(this, Zh, 0);
    m(this, or, null);
    m(this, Ba, null);
    D(this, "isSelected", !1);
    D(this, "_isCopy", !1);
    D(this, "_editToolbar", null);
    D(this, "_initialOptions", /* @__PURE__ */ Object.create(null));
    D(this, "_initialData", null);
    D(this, "_isVisible", !0);
    D(this, "_uiManager", null);
    D(this, "_focusEventsAllowed", !0);
    m(this, Yg, !1);
    m(this, Z0, yt._zIndex++);
    this.parent = t.parent, this.id = t.id, this.width = this.height = null, this.pageIndex = t.parent.pageIndex, this.name = t.name, this.div = null, this._uiManager = t.uiManager, this.annotationElementId = null, this._willKeepAspectRatio = !1, this._initialOptions.isCentered = t.isCentered, this._structTreeParentId = null, this.annotationElementId = t.annotationElementId || null, this.creationDate = t.creationDate || /* @__PURE__ */ new Date(), this.modificationDate = t.modificationDate || null, this.canAddComment = !0;
    const {
      rotation: e,
      rawDims: {
        pageWidth: n,
        pageHeight: r,
        pageX: s,
        pageY: a
      }
    } = this.parent.viewport;
    this.rotation = e, this.pageRotation = (360 + e - this._uiManager.viewParameters.rotation) % 360, this.pageDimensions = [n, r], this.pageTranslation = [s, a];
    const [l, c] = this.parentDimensions;
    this.x = t.x / l, this.y = t.y / c, this.isAttachedToDOM = !1, this.deleted = !1;
  }
  static get _resizerKeyboardManager() {
    const t = yt.prototype._resizeWithKeyboard, e = Gu.TRANSLATE_SMALL, n = Gu.TRANSLATE_BIG;
    return G(this, "_resizerKeyboardManager", new Wu([[["ArrowLeft"], t, {
      args: [-e, 0]
    }], [["ctrl+ArrowLeft", "mac+shift+ArrowLeft"], t, {
      args: [-n, 0]
    }], [["ArrowRight"], t, {
      args: [e, 0]
    }], [["ctrl+ArrowRight", "mac+shift+ArrowRight"], t, {
      args: [n, 0]
    }], [["ArrowUp"], t, {
      args: [0, -e]
    }], [["ctrl+ArrowUp", "mac+shift+ArrowUp"], t, {
      args: [0, -n]
    }], [["ArrowDown"], t, {
      args: [0, e]
    }], [["ctrl+ArrowDown", "mac+shift+ArrowDown"], t, {
      args: [0, n]
    }], [["Escape"], yt.prototype._stopResizingWithKeyboard]]));
  }
  updatePageIndex(t) {
    this.pageIndex = t;
  }
  get editorType() {
    return Object.getPrototypeOf(this).constructor._type;
  }
  get mode() {
    return Object.getPrototypeOf(this).constructor._editorType;
  }
  static get isDrawer() {
    return !1;
  }
  static get _defaultLineColor() {
    return G(this, "_defaultLineColor", this._colorManager.getHexCode("CanvasText"));
  }
  static deleteAnnotationElement(t) {
    const e = new $2({
      id: t._uiManager.getId(),
      parent: t.parent,
      uiManager: t._uiManager
    });
    e.annotationElementId = t.annotationElementId, e.deleted = !0, e._uiManager.addToAnnotationStorage(e);
  }
  static initialize(t, e) {
    if (yt._l10n ?? (yt._l10n = t), yt._l10nAlert ?? (yt._l10nAlert = Object.freeze({
      highlight: "pdfjs-editor-highlight-added-alert",
      freetext: "pdfjs-editor-freetext-added-alert",
      ink: "pdfjs-editor-ink-added-alert",
      stamp: "pdfjs-editor-stamp-added-alert",
      signature: "pdfjs-editor-signature-added-alert"
    })), yt._l10nResizer ?? (yt._l10nResizer = Object.freeze({
      topLeft: "pdfjs-editor-resizer-top-left",
      topMiddle: "pdfjs-editor-resizer-top-middle",
      topRight: "pdfjs-editor-resizer-top-right",
      middleRight: "pdfjs-editor-resizer-middle-right",
      bottomRight: "pdfjs-editor-resizer-bottom-right",
      bottomMiddle: "pdfjs-editor-resizer-bottom-middle",
      bottomLeft: "pdfjs-editor-resizer-bottom-left",
      middleLeft: "pdfjs-editor-resizer-middle-left"
    })), yt._borderLineWidth !== -1)
      return;
    const n = getComputedStyle(document.documentElement);
    yt._borderLineWidth = parseFloat(n.getPropertyValue("--outline-width")) || 0;
  }
  static updateDefaultParams(t, e) {
  }
  static get defaultPropertiesToUpdate() {
    return [];
  }
  static isHandlingMimeForPasting(t) {
    return !1;
  }
  static paste(t, e) {
    Dt("Not implemented");
  }
  get propertiesToUpdate() {
    return [];
  }
  get _isDraggable() {
    return o(this, Yg);
  }
  set _isDraggable(t) {
    var e;
    p(this, Yg, t), (e = this.div) == null || e.classList.toggle("draggable", t);
  }
  get uid() {
    return this.annotationElementId || this.id;
  }
  get isEnterHandled() {
    return !0;
  }
  center() {
    const [t, e] = this.pageDimensions;
    switch (this.parentRotation) {
      case 90:
        this.x -= this.height * e / (t * 2), this.y += this.width * t / (e * 2);
        break;
      case 180:
        this.x += this.width / 2, this.y += this.height / 2;
        break;
      case 270:
        this.x += this.height * e / (t * 2), this.y -= this.width * t / (e * 2);
        break;
      default:
        this.x -= this.width / 2, this.y -= this.height / 2;
        break;
    }
    this.fixAndSetPosition();
  }
  addCommands(t) {
    this._uiManager.addCommands(t);
  }
  get currentLayer() {
    return this._uiManager.currentLayer;
  }
  setInBackground() {
    this.div.style.zIndex = 0;
  }
  setInForeground() {
    this.div.style.zIndex = o(this, Z0);
  }
  setParent(t) {
    var e;
    t !== null ? (this.pageIndex = t.pageIndex, this.pageDimensions = t.pageDimensions) : (y(this, at, sp).call(this), (e = o(this, sr)) == null || e.remove(), p(this, sr, null)), this.parent = t;
  }
  focusin(t) {
    this._focusEventsAllowed && (o(this, mc) ? p(this, mc, !1) : this.parent.setSelected(this));
  }
  focusout(t) {
    var n;
    if (!this._focusEventsAllowed || !this.isAttachedToDOM)
      return;
    const e = t.relatedTarget;
    e != null && e.closest(`#${this.id}`) || (t.preventDefault(), (n = this.parent) != null && n.isMultipleSelection || this.commitOrRemove());
  }
  commitOrRemove() {
    this.isEmpty() ? this.remove() : this.commit();
  }
  commit() {
    this.isInEditMode() && this.addToAnnotationStorage();
  }
  addToAnnotationStorage() {
    this._uiManager.addToAnnotationStorage(this);
  }
  setAt(t, e, n, r) {
    const [s, a] = this.parentDimensions;
    [n, r] = this.screenToPageTranslation(n, r), this.x = (t + n) / s, this.y = (e + r) / a, this.fixAndSetPosition();
  }
  _moveAfterPaste(t, e) {
    if (this.isClone) {
      delete this.isClone;
      return;
    }
    const [n, r] = this.parentDimensions;
    this.setAt(t * n, e * r, this.width * n, this.height * r), this._onTranslated();
  }
  translate(t, e) {
    y(this, at, fS).call(this, this.parentDimensions, t, e);
  }
  translateInPage(t, e) {
    o(this, wi) || p(this, wi, [this.x, this.y, this.width, this.height]), y(this, at, fS).call(this, this.pageDimensions, t, e), this.div.scrollIntoView({
      block: "nearest"
    });
  }
  translationDone() {
    this._onTranslated(this.x, this.y);
  }
  drag(t, e) {
    o(this, wi) || p(this, wi, [this.x, this.y, this.width, this.height]);
    const {
      div: n,
      parentDimensions: [r, s]
    } = this;
    if (this.x += t / r, this.y += e / s, this.parent && (this.x < 0 || this.x > 1 || this.y < 0 || this.y > 1)) {
      const {
        x: d,
        y: f
      } = this.div.getBoundingClientRect();
      this.parent.findNewParent(this, d, f) && (this.x -= Math.floor(this.x), this.y -= Math.floor(this.y));
    }
    let {
      x: a,
      y: l
    } = this;
    const [c, u] = this.getBaseTranslation();
    a += c, l += u;
    const {
      style: h
    } = n;
    h.left = `${(100 * a).toFixed(2)}%`, h.top = `${(100 * l).toFixed(2)}%`, this._onTranslating(a, l);
  }
  _onTranslating(t, e) {
  }
  _onTranslated(t, e) {
  }
  get _hasBeenMoved() {
    return !!o(this, wi) && (o(this, wi)[0] !== this.x || o(this, wi)[1] !== this.y);
  }
  get _hasBeenResized() {
    return !!o(this, wi) && (o(this, wi)[2] !== this.width || o(this, wi)[3] !== this.height);
  }
  getBaseTranslation() {
    const [t, e] = this.parentDimensions, {
      _borderLineWidth: n
    } = yt, r = n / t, s = n / e;
    switch (this.rotation) {
      case 90:
        return [-r, s];
      case 180:
        return [r, s];
      case 270:
        return [r, -s];
      default:
        return [-r, -s];
    }
  }
  get _mustFixPosition() {
    return !0;
  }
  fixAndSetPosition(t = this.rotation) {
    var v, b;
    const {
      div: {
        style: e
      },
      pageDimensions: [n, r]
    } = this;
    let {
      x: s,
      y: a,
      width: l,
      height: c
    } = this;
    l *= n, c *= r, s *= n, a *= r;
    let u = 0, h = 0;
    const d = this._uiManager._keepToolbarInPage && ((v = this._editToolbar) == null ? void 0 : v.div);
    if (d != null && d.offsetParent) {
      const E = this.parentScale, w = d.offsetLeft + this.div.clientLeft, A = d.offsetTop + this.div.clientTop, S = Math.min(0, w) / E, x = Math.min(0, A) / E, T = l - S + Math.max(0, w + d.offsetWidth - this.div.offsetWidth) / E, k = c - x + Math.max(0, A + d.offsetHeight - this.div.offsetHeight) / E;
      T <= (t % 180 ? r : n) && (l = T, u = S), k <= (t % 180 ? n : r) && (c = k, h = x), [u, h] = y(b = yt, Jh, Ev).call(b, u, h, t), s += u, a += h;
    }
    if (this._mustFixPosition)
      switch (t) {
        case 0:
          s = ee(s, 0, n - l), a = ee(a, 0, r - c);
          break;
        case 90:
          s = ee(s, 0, n - c), a = ee(a, l, r);
          break;
        case 180:
          s = ee(s, l, n), a = ee(a, c, r);
          break;
        case 270:
          s = ee(s, c, n), a = ee(a, 0, r - l);
          break;
      }
    this.x = s = (s - u) / n, this.y = a = (a - h) / r;
    const [f, g] = this.getBaseTranslation();
    s += f, a += g, e.left = `${(100 * s).toFixed(2)}%`, e.top = `${(100 * a).toFixed(2)}%`, this.moveInDOM();
  }
  screenToPageTranslation(t, e) {
    var n;
    return y(n = yt, Jh, Ev).call(n, t, e, this.parentRotation);
  }
  pageTranslationToScreen(t, e) {
    var n;
    return y(n = yt, Jh, Ev).call(n, t, e, 360 - this.parentRotation);
  }
  get parentScale() {
    return this._uiManager.viewParameters.realScale;
  }
  get parentRotation() {
    return (this._uiManager.viewParameters.rotation + this.pageRotation) % 360;
  }
  get parentDimensions() {
    const {
      parentScale: t,
      pageDimensions: [e, n]
    } = this;
    return [e * t, n * t];
  }
  setDims() {
    const {
      div: {
        style: t
      },
      width: e,
      height: n
    } = this;
    t.width = `${(100 * e).toFixed(2)}%`, t.height = `${(100 * n).toFixed(2)}%`;
  }
  getInitialTranslation() {
    return [0, 0];
  }
  _onResized() {
  }
  static _round(t) {
    return Math.round(t * 1e4) / 1e4;
  }
  _onResizing() {
  }
  altTextFinish() {
    var t;
    (t = o(this, he)) == null || t.finish();
  }
  get toolbarButtons() {
    return null;
  }
  async addEditToolbar() {
    if (this._editToolbar || o(this, yc))
      return this._editToolbar;
    this._editToolbar = new tS(this), this.div.append(this._editToolbar.render());
    const {
      toolbarButtons: t
    } = this;
    if (t)
      for (const [e, n] of t)
        await this._editToolbar.addButton(e, n);
    return this.hasComment || this._editToolbar.addButton("comment", this.addCommentButton()), this._editToolbar.addButton("delete"), this._editToolbar;
  }
  addCommentButtonInToolbar() {
    var t;
    (t = this._editToolbar) == null || t.addButtonBefore("comment", this.addCommentButton(), ".deleteButton");
  }
  removeCommentButtonFromToolbar() {
    var t;
    (t = this._editToolbar) == null || t.removeButton("comment");
  }
  removeEditToolbar() {
    var t, e;
    (t = this._editToolbar) == null || t.remove(), this._editToolbar = null, (e = o(this, he)) == null || e.destroy();
  }
  addContainer(t) {
    var n;
    const e = (n = this._editToolbar) == null ? void 0 : n.div;
    e ? e.before(t) : this.div.append(t);
  }
  getClientDimensions() {
    return this.div.getBoundingClientRect();
  }
  createAltText() {
    return o(this, he) || (z0.initialize(yt._l10n), p(this, he, new z0(this)), o(this, pc) && (o(this, he).data = o(this, pc), p(this, pc, null))), o(this, he);
  }
  get altTextData() {
    var t;
    return (t = o(this, he)) == null ? void 0 : t.data;
  }
  set altTextData(t) {
    o(this, he) && (o(this, he).data = t);
  }
  get guessedAltText() {
    var t;
    return (t = o(this, he)) == null ? void 0 : t.guessedText;
  }
  async setGuessedAltText(t) {
    var e;
    await ((e = o(this, he)) == null ? void 0 : e.setGuessedText(t));
  }
  serializeAltText(t) {
    var e;
    return (e = o(this, he)) == null ? void 0 : e.serialize(t);
  }
  hasAltText() {
    return !!o(this, he) && !o(this, he).isEmpty();
  }
  hasAltTextData() {
    var t;
    return ((t = o(this, he)) == null ? void 0 : t.hasData()) ?? !1;
  }
  focusCommentButton() {
    var t;
    (t = o(this, Ht)) == null || t.focusButton();
  }
  addCommentButton() {
    return this.canAddComment ? o(this, Ht) || p(this, Ht, new qy(this)) : null;
  }
  addStandaloneCommentButton() {
    if (this._uiManager.hasCommentManager()) {
      if (o(this, ho)) {
        this._uiManager.isEditingMode() && o(this, ho).classList.remove("hidden");
        return;
      }
      this.hasComment && (p(this, ho, o(this, Ht).renderForStandalone()), this.div.append(o(this, ho)));
    }
  }
  removeStandaloneCommentButton() {
    o(this, Ht).removeStandaloneCommentButton(), p(this, ho, null);
  }
  hideStandaloneCommentButton() {
    var t;
    (t = o(this, ho)) == null || t.classList.add("hidden");
  }
  get comment() {
    if (!o(this, Ht))
      return null;
    const {
      data: {
        richText: t,
        text: e,
        date: n,
        deleted: r
      }
    } = o(this, Ht);
    return {
      text: e,
      richText: t,
      date: n,
      deleted: r,
      color: this.getNonHCMColor(),
      opacity: this.opacity ?? 1
    };
  }
  set comment(t) {
    o(this, Ht) || p(this, Ht, new qy(this)), typeof t == "object" && t !== null ? o(this, Ht).restoreData(t) : o(this, Ht).data = t, this.hasComment ? (this.removeCommentButtonFromToolbar(), this.addStandaloneCommentButton(), this._uiManager.updateComment(this)) : (this.addCommentButtonInToolbar(), this.removeStandaloneCommentButton(), this._uiManager.removeComment(this));
  }
  setCommentData({
    comment: t,
    popupRef: e,
    richText: n
  }) {
    if (!e || (o(this, Ht) || p(this, Ht, new qy(this)), o(this, Ht).setInitialText(t, n), !this.annotationElementId))
      return;
    const r = this._uiManager.getAndRemoveDataFromAnnotationStorage(this.annotationElementId);
    r && this.updateFromAnnotationLayer(r);
  }
  get hasEditedComment() {
    var t;
    return (t = o(this, Ht)) == null ? void 0 : t.hasBeenEdited();
  }
  get hasDeletedComment() {
    var t;
    return (t = o(this, Ht)) == null ? void 0 : t.isDeleted();
  }
  get hasComment() {
    return !!o(this, Ht) && !o(this, Ht).isEmpty() && !o(this, Ht).isDeleted();
  }
  async editComment(t) {
    o(this, Ht) || p(this, Ht, new qy(this)), o(this, Ht).edit(t);
  }
  toggleComment(t, e = void 0) {
    this.hasComment && this._uiManager.toggleComment(this, t, e);
  }
  setSelectedCommentButton(t) {
    o(this, Ht).setSelectedButton(t);
  }
  addComment(t) {
    if (this.hasEditedComment) {
      const [, , , r] = t.rect, [s] = this.pageDimensions, [a] = this.pageTranslation, l = a + s + 1, c = r - 100, u = l + 180;
      t.popup = {
        contents: this.comment.text,
        deleted: this.comment.deleted,
        rect: [l, c, u, r]
      };
    }
  }
  updateFromAnnotationLayer({
    popup: {
      contents: t,
      deleted: e
    }
  }) {
    o(this, Ht).data = e ? null : t;
  }
  get parentBoundingClientRect() {
    return this.parent.boundingClientRect;
  }
  render() {
    var a;
    const t = this.div = document.createElement("div");
    t.setAttribute("data-editor-rotation", (360 - this.rotation) % 360), t.className = this.name, t.setAttribute("id", this.id), t.tabIndex = o(this, qh) ? -1 : 0, t.setAttribute("role", "application"), this.defaultL10nId && t.setAttribute("data-l10n-id", this.defaultL10nId), this._isVisible || t.classList.add("hidden"), this.setInForeground(), y(this, at, yS).call(this);
    const [e, n] = this.parentDimensions;
    this.parentRotation % 180 !== 0 && (t.style.maxWidth = `${(100 * n / e).toFixed(2)}%`, t.style.maxHeight = `${(100 * e / n).toFixed(2)}%`);
    const [r, s] = this.getInitialTranslation();
    return this.translate(r, s), tP(this, t, ["keydown", "pointerdown", "dblclick"]), y(this, at, vS).call(this), this.addStandaloneCommentButton(), (a = this._uiManager._editorUndoBar) == null || a.hide(), t;
  }
  pointerdown(t) {
    const {
      isMac: e
    } = zt.platform;
    if (t.button !== 0 || t.ctrlKey && e) {
      t.preventDefault();
      return;
    }
    if (p(this, mc, !0), this._isDraggable) {
      y(this, at, _P).call(this, t);
      return;
    }
    y(this, at, mS).call(this, t);
  }
  _onStartDragging() {
  }
  _onStopDragging() {
  }
  moveInDOM() {
    o(this, ys) && clearTimeout(o(this, ys)), p(this, ys, setTimeout(() => {
      var t;
      p(this, ys, null), (t = this.parent) == null || t.moveEditorInDOM(this);
    }, 0));
  }
  _setParentAndPosition(t, e, n) {
    t.changeParent(this), this.x = e, this.y = n, this.fixAndSetPosition(), this._onTranslated();
  }
  getRect(t, e, n = this.rotation) {
    const r = this.parentScale, [s, a] = this.pageDimensions, [l, c] = this.pageTranslation, u = t / r, h = e / r, d = this.x * s, f = this.y * a, g = this.width * s, v = this.height * a;
    switch (n) {
      case 0:
        return [d + u + l, a - f - h - v + c, d + u + g + l, a - f - h + c];
      case 90:
        return [d + h + l, a - f + u + c, d + h + v + l, a - f + u + g + c];
      case 180:
        return [d - u - g + l, a - f + h + c, d - u + l, a - f + h + v + c];
      case 270:
        return [d - h - v + l, a - f - u - g + c, d - h + l, a - f - u + c];
      default:
        throw new Error("Invalid rotation");
    }
  }
  getRectInCurrentCoords(t, e) {
    const [n, r, s, a] = t, l = s - n, c = a - r;
    switch (this.rotation) {
      case 0:
        return [n, e - a, l, c];
      case 90:
        return [n, e - r, c, l];
      case 180:
        return [s, e - r, l, c];
      case 270:
        return [s, e - a, c, l];
      default:
        throw new Error("Invalid rotation");
    }
  }
  getPDFRect() {
    return this.getRect(0, 0);
  }
  getNonHCMColor() {
    return this.color && yt._colorManager.convert(this._uiManager.getNonHCMColor(this.color));
  }
  onUpdatedColor() {
    var t;
    (t = o(this, Ht)) == null || t.onUpdatedColor();
  }
  getData() {
    const {
      comment: {
        text: t,
        color: e,
        date: n,
        opacity: r,
        deleted: s,
        richText: a
      },
      uid: l,
      pageIndex: c,
      creationDate: u,
      modificationDate: h
    } = this;
    return {
      id: l,
      pageIndex: c,
      rect: this.getPDFRect(),
      richText: a,
      contentsObj: {
        str: t
      },
      creationDate: u,
      modificationDate: n || h,
      popupRef: !s,
      color: e,
      opacity: r
    };
  }
  onceAdded(t) {
  }
  isEmpty() {
    return !1;
  }
  enableEditMode() {
    return this.isInEditMode() ? !1 : (this.parent.setEditingState(!1), p(this, yc, !0), !0);
  }
  disableEditMode() {
    return this.isInEditMode() ? (this.parent.setEditingState(!0), p(this, yc, !1), !0) : !1;
  }
  isInEditMode() {
    return o(this, yc);
  }
  shouldGetKeyboardEvents() {
    return o(this, po);
  }
  needsToBeRebuilt() {
    return this.div && !this.isAttachedToDOM;
  }
  get isOnScreen() {
    const {
      top: t,
      left: e,
      bottom: n,
      right: r
    } = this.getClientDimensions(), {
      innerHeight: s,
      innerWidth: a
    } = window;
    return e < a && r > 0 && t < s && n > 0;
  }
  rebuild() {
    y(this, at, yS).call(this), y(this, at, vS).call(this);
  }
  rotate(t) {
  }
  resize() {
  }
  serializeDeleted() {
    var t;
    return {
      id: this.annotationElementId,
      deleted: !0,
      pageIndex: this.pageIndex,
      popupRef: ((t = this._initialData) == null ? void 0 : t.popupRef) || ""
    };
  }
  serialize(t = !1, e = null) {
    var n;
    return {
      annotationType: this.mode,
      pageIndex: this.pageIndex,
      rect: this.getPDFRect(),
      rotation: this.rotation,
      structTreeParentId: this._structTreeParentId,
      popupRef: ((n = this._initialData) == null ? void 0 : n.popupRef) || ""
    };
  }
  static async deserialize(t, e, n) {
    const r = new this.prototype.constructor({
      parent: e,
      id: n.getId(),
      uiManager: n,
      annotationElementId: t.annotationElementId,
      creationDate: t.creationDate,
      modificationDate: t.modificationDate
    });
    r.rotation = t.rotation, p(r, pc, t.accessibilityData), r._isCopy = t.isCopy || !1;
    const [s, a] = r.pageDimensions, [l, c, u, h] = r.getRectInCurrentCoords(t.rect, a);
    return r.x = l / s, r.y = c / a, r.width = u / s, r.height = h / a, r;
  }
  get hasBeenModified() {
    return !!this.annotationElementId && (this.deleted || this.serialize() !== null);
  }
  remove() {
    var t, e, n;
    if ((t = o(this, Na)) == null || t.abort(), p(this, Na, null), this.isEmpty() || this.commit(), (e = o(this, Ba)) == null || e.destroy(), p(this, Ba, null), this.parent ? this.parent.remove(this) : this._uiManager.removeEditor(this), this.hideCommentPopup(), o(this, ys) && (clearTimeout(o(this, ys)), p(this, ys, null)), y(this, at, sp).call(this), this.removeEditToolbar(), o(this, or)) {
      for (const r of o(this, or).values())
        clearTimeout(r);
      p(this, or, null);
    }
    this.parent = null, (n = o(this, sr)) == null || n.remove(), p(this, sr, null);
  }
  get isResizable() {
    return !1;
  }
  makeResizable() {
    this.isResizable && (y(this, at, wP).call(this), o(this, cn).classList.remove("hidden"));
  }
  get toolbarPosition() {
    return null;
  }
  get commentButtonPosition() {
    return this._uiManager.direction === "ltr" ? [1, 0] : [0, 0];
  }
  get commentButtonPositionInPage() {
    const {
      commentButtonPosition: [t, e]
    } = this, [n, r, s, a] = this.getPDFRect();
    return [yt._round(n + (s - n) * t), yt._round(r + (a - r) * (1 - e))];
  }
  get commentButtonColor() {
    return this._uiManager.makeCommentColor(this.getNonHCMColor(), this.opacity);
  }
  get commentPopupPosition() {
    return o(this, Ht).commentPopupPositionInLayer;
  }
  set commentPopupPosition(t) {
    o(this, Ht).commentPopupPositionInLayer = t;
  }
  hasDefaultPopupPosition() {
    return o(this, Ht).hasDefaultPopupPosition();
  }
  get commentButtonWidth() {
    return o(this, Ht).commentButtonWidth;
  }
  get elementBeforePopup() {
    return this.div;
  }
  setCommentButtonStates(t) {
    var e;
    (e = o(this, Ht)) == null || e.setCommentButtonStates(t);
  }
  keydown(t) {
    if (!this.isResizable || t.target !== this.div || t.key !== "Enter")
      return;
    this._uiManager.setSelected(this), p(this, fo, {
      savedX: this.x,
      savedY: this.y,
      savedWidth: this.width,
      savedHeight: this.height
    });
    const e = o(this, cn).children;
    if (!o(this, Tr)) {
      p(this, Tr, Array.from(e));
      const a = y(this, at, xP).bind(this), l = y(this, at, CP).bind(this), c = this._uiManager._signal;
      for (const u of o(this, Tr)) {
        const h = u.getAttribute("data-resizer-name");
        u.setAttribute("role", "spinbutton"), u.addEventListener("keydown", a, {
          signal: c
        }), u.addEventListener("blur", l, {
          signal: c
        }), u.addEventListener("focus", y(this, at, kP).bind(this, h), {
          signal: c
        }), u.setAttribute("data-l10n-id", yt._l10nResizer[h]);
      }
    }
    const n = o(this, Tr)[0];
    let r = 0;
    for (const a of e) {
      if (a === n)
        break;
      r++;
    }
    const s = (360 - this.rotation + this.parentRotation) % 360 / 90 * (o(this, Tr).length / 4);
    if (s !== r) {
      if (s < r)
        for (let l = 0; l < r - s; l++)
          o(this, cn).append(o(this, cn).firstElementChild);
      else if (s > r)
        for (let l = 0; l < s - r; l++)
          o(this, cn).firstElementChild.before(o(this, cn).lastElementChild);
      let a = 0;
      for (const l of e) {
        const u = o(this, Tr)[a++].getAttribute("data-resizer-name");
        l.setAttribute("data-l10n-id", yt._l10nResizer[u]);
      }
    }
    y(this, at, wS).call(this, 0), p(this, po, !0), o(this, cn).firstElementChild.focus({
      focusVisible: !0
    }), t.preventDefault(), t.stopImmediatePropagation();
  }
  _resizeWithKeyboard(t, e) {
    o(this, po) && y(this, at, gS).call(this, o(this, Gg), {
      deltaX: t,
      deltaY: e,
      fromKeyboard: !0
    });
  }
  _stopResizingWithKeyboard() {
    y(this, at, sp).call(this), this.div.focus();
  }
  select() {
    var t, e;
    if (this.isSelected && this._editToolbar) {
      this._editToolbar.show();
      return;
    }
    if (this.isSelected = !0, this.makeResizable(), (t = this.div) == null || t.classList.add("selectedEditor"), !this._editToolbar) {
      this.addEditToolbar().then(() => {
        var n;
        (n = this.div) != null && n.classList.contains("selectedEditor") && y(this, at, AS).call(this);
      });
      return;
    }
    y(this, at, AS).call(this), (e = o(this, he)) == null || e.toggleAltTextBadge(!1);
  }
  focus() {
    this.div && !this.div.contains(document.activeElement) && setTimeout(() => {
      var t;
      return (t = this.div) == null ? void 0 : t.focus({
        preventScroll: !0
      });
    }, 0);
  }
  unselect() {
    var t, e, n, r, s;
    this.isSelected && (this.isSelected = !1, (t = o(this, cn)) == null || t.classList.add("hidden"), (e = this.div) == null || e.classList.remove("selectedEditor"), (n = this.div) != null && n.contains(document.activeElement) && this._uiManager.currentLayer.div.focus({
      preventScroll: !0
    }), (r = this._editToolbar) == null || r.hide(), (s = o(this, he)) == null || s.toggleAltTextBadge(!0), this.hideCommentPopup());
  }
  hideCommentPopup() {
    this.hasComment && this._uiManager.toggleComment(null);
  }
  updateParams(t, e) {
  }
  disableEditing() {
  }
  enableEditing() {
  }
  get canChangeContent() {
    return !1;
  }
  enterInEditMode() {
    this.canChangeContent && (this.enableEditMode(), this.div.focus());
  }
  dblclick(t) {
    t.target.nodeName !== "BUTTON" && (this.enterInEditMode(), this.parent.updateToolbar({
      mode: this.constructor._editorType,
      editId: this.uid
    }));
  }
  getElementForAltText() {
    return this.div;
  }
  get contentDiv() {
    return this.div;
  }
  get isEditing() {
    return o(this, Xg);
  }
  set isEditing(t) {
    p(this, Xg, t), this.parent && (t ? (this.parent.setSelected(this), this.parent.setActiveEditor(this)) : this.parent.setActiveEditor(null));
  }
  static get MIN_SIZE() {
    return 16;
  }
  static canCreateNewEmptyEditor() {
    return !0;
  }
  get telemetryInitialData() {
    return {
      action: "added"
    };
  }
  get telemetryFinalData() {
    return null;
  }
  _reportTelemetry(t, e = !1) {
    if (e) {
      o(this, or) || p(this, or, /* @__PURE__ */ new Map());
      const {
        action: n
      } = t;
      let r = o(this, or).get(n);
      r && clearTimeout(r), r = setTimeout(() => {
        this._reportTelemetry(t), o(this, or).delete(n), o(this, or).size === 0 && p(this, or, null);
      }, yt._telemetryTimeout), o(this, or).set(n, r);
      return;
    }
    t.type || (t.type = this.editorType), this._uiManager._eventBus.dispatch("reporttelemetry", {
      source: this,
      details: {
        type: "editing",
        data: t
      }
    });
  }
  show(t = this._isVisible) {
    this.div.classList.toggle("hidden", !t), this._isVisible = t;
  }
  enable() {
    this.div && (this.div.tabIndex = 0), p(this, qh, !1);
  }
  disable() {
    this.div && (this.div.tabIndex = -1), p(this, qh, !0);
  }
  updateFakeAnnotationElement(t) {
    if (!o(this, sr) && !this.deleted) {
      p(this, sr, t.addFakeAnnotation(this));
      return;
    }
    if (this.deleted) {
      o(this, sr).remove(), p(this, sr, null);
      return;
    }
    (this.hasEditedComment || this._hasBeenMoved || this._hasBeenResized) && o(this, sr).updateEdited({
      rect: this.getPDFRect(),
      popup: this.comment
    });
  }
  renderAnnotationElement(t) {
    if (this.deleted)
      return t.hide(), null;
    let e = t.container.querySelector(".annotationContent");
    if (!e)
      e = document.createElement("div"), e.classList.add("annotationContent", this.editorType), t.container.prepend(e);
    else if (e.nodeName === "CANVAS") {
      const n = e;
      e = document.createElement("div"), e.classList.add("annotationContent", this.editorType), n.before(e);
    }
    return e;
  }
  resetAnnotationElement(t) {
    const {
      firstElementChild: e
    } = t.container;
    (e == null ? void 0 : e.nodeName) === "DIV" && e.classList.contains("annotationContent") && e.remove();
  }
};
pc = new WeakMap(), Tr = new WeakMap(), he = new WeakMap(), Ht = new WeakMap(), ho = new WeakMap(), qh = new WeakMap(), Fa = new WeakMap(), Wg = new WeakMap(), cn = new WeakMap(), gc = new WeakMap(), fo = new WeakMap(), sr = new WeakMap(), Na = new WeakMap(), Gg = new WeakMap(), mc = new WeakMap(), wi = new WeakMap(), Xg = new WeakMap(), yc = new WeakMap(), po = new WeakMap(), ys = new WeakMap(), Qh = new WeakMap(), Zh = new WeakMap(), or = new WeakMap(), Ba = new WeakMap(), Yg = new WeakMap(), Z0 = new WeakMap(), at = new WeakSet(), fS = function([t, e], n, r) {
  [n, r] = this.screenToPageTranslation(n, r), this.x += n / t, this.y += r / e, this._onTranslating(this.x, this.y), this.fixAndSetPosition();
}, Jh = new WeakSet(), Ev = function(t, e, n) {
  switch (n) {
    case 90:
      return [e, -t];
    case 180:
      return [-t, -e];
    case 270:
      return [-e, t];
    default:
      return [t, e];
  }
}, _v = function(t) {
  switch (t) {
    case 90: {
      const [e, n] = this.pageDimensions;
      return [0, -e / n, n / e, 0];
    }
    case 180:
      return [-1, 0, 0, -1];
    case 270: {
      const [e, n] = this.pageDimensions;
      return [0, e / n, -n / e, 0];
    }
    default:
      return [1, 0, 0, 1];
  }
}, wP = function() {
  if (o(this, cn))
    return;
  p(this, cn, document.createElement("div")), o(this, cn).classList.add("resizers");
  const t = this._willKeepAspectRatio ? ["topLeft", "topRight", "bottomRight", "bottomLeft"] : ["topLeft", "topMiddle", "topRight", "middleRight", "bottomRight", "bottomMiddle", "bottomLeft", "middleLeft"], e = this._uiManager._signal;
  for (const n of t) {
    const r = document.createElement("div");
    o(this, cn).append(r), r.classList.add("resizer", n), r.setAttribute("data-resizer-name", n), r.addEventListener("pointerdown", y(this, at, AP).bind(this, n), {
      signal: e
    }), r.addEventListener("contextmenu", Zr, {
      signal: e
    }), r.tabIndex = -1;
  }
  this.div.prepend(o(this, cn));
}, AP = function(t, e) {
  var h;
  e.preventDefault();
  const {
    isMac: n
  } = zt.platform;
  if (e.button !== 0 || e.ctrlKey && n)
    return;
  (h = o(this, he)) == null || h.toggle(!1);
  const r = this._isDraggable;
  this._isDraggable = !1, p(this, gc, [e.screenX, e.screenY]);
  const s = new AbortController(), a = this._uiManager.combinedSignal(s);
  this.parent.togglePointerEvents(!1), window.addEventListener("pointermove", y(this, at, gS).bind(this, t), {
    passive: !0,
    capture: !0,
    signal: a
  }), window.addEventListener("touchmove", Ge, {
    passive: !1,
    signal: a
  }), window.addEventListener("contextmenu", Zr, {
    signal: a
  }), p(this, fo, {
    savedX: this.x,
    savedY: this.y,
    savedWidth: this.width,
    savedHeight: this.height
  });
  const l = this.parent.div.style.cursor, c = this.div.style.cursor;
  this.div.style.cursor = this.parent.div.style.cursor = window.getComputedStyle(e.target).cursor;
  const u = () => {
    var d;
    s.abort(), this.parent.togglePointerEvents(!0), (d = o(this, he)) == null || d.toggle(!0), this._isDraggable = r, this.parent.div.style.cursor = l, this.div.style.cursor = c, y(this, at, xv).call(this);
  };
  window.addEventListener("pointerup", u, {
    signal: a
  }), window.addEventListener("blur", u, {
    signal: a
  });
}, pS = function(t, e, n, r) {
  this.width = n, this.height = r, this.x = t, this.y = e, this.setDims(), this.fixAndSetPosition(), this._onResized();
}, xv = function() {
  if (!o(this, fo))
    return;
  const {
    savedX: t,
    savedY: e,
    savedWidth: n,
    savedHeight: r
  } = o(this, fo);
  p(this, fo, null);
  const s = this.x, a = this.y, l = this.width, c = this.height;
  s === t && a === e && l === n && c === r || this.addCommands({
    cmd: y(this, at, pS).bind(this, s, a, l, c),
    undo: y(this, at, pS).bind(this, t, e, n, r),
    mustExec: !0
  });
}, gS = function(t, e) {
  const [n, r] = this.parentDimensions, s = this.x, a = this.y, l = this.width, c = this.height, u = yt.MIN_SIZE / n, h = yt.MIN_SIZE / r, d = y(this, at, _v).call(this, this.rotation), f = (j, z) => [d[0] * j + d[2] * z, d[1] * j + d[3] * z], g = y(this, at, _v).call(this, 360 - this.rotation), v = (j, z) => [g[0] * j + g[2] * z, g[1] * j + g[3] * z];
  let b, E, w = !1, A = !1;
  switch (t) {
    case "topLeft":
      w = !0, b = (j, z) => [0, 0], E = (j, z) => [j, z];
      break;
    case "topMiddle":
      b = (j, z) => [j / 2, 0], E = (j, z) => [j / 2, z];
      break;
    case "topRight":
      w = !0, b = (j, z) => [j, 0], E = (j, z) => [0, z];
      break;
    case "middleRight":
      A = !0, b = (j, z) => [j, z / 2], E = (j, z) => [0, z / 2];
      break;
    case "bottomRight":
      w = !0, b = (j, z) => [j, z], E = (j, z) => [0, 0];
      break;
    case "bottomMiddle":
      b = (j, z) => [j / 2, z], E = (j, z) => [j / 2, 0];
      break;
    case "bottomLeft":
      w = !0, b = (j, z) => [0, z], E = (j, z) => [j, 0];
      break;
    case "middleLeft":
      A = !0, b = (j, z) => [0, z / 2], E = (j, z) => [j, z / 2];
      break;
  }
  const S = b(l, c), x = E(l, c);
  let T = f(...x);
  const k = yt._round(s + T[0]), P = yt._round(a + T[1]);
  let _ = 1, C = 1, M, R;
  if (e.fromKeyboard)
    ({
      deltaX: M,
      deltaY: R
    } = e);
  else {
    const {
      screenX: j,
      screenY: z
    } = e, [B, F] = o(this, gc);
    [M, R] = this.screenToPageTranslation(j - B, z - F), o(this, gc)[0] = j, o(this, gc)[1] = z;
  }
  if ([M, R] = v(M / n, R / r), w) {
    const j = Math.hypot(l, c);
    _ = C = Math.max(Math.min(Math.hypot(x[0] - S[0] - M, x[1] - S[1] - R) / j, 1 / l, 1 / c), u / l, h / c);
  } else A ? _ = ee(Math.abs(x[0] - S[0] - M), u, 1) / l : C = ee(Math.abs(x[1] - S[1] - R), h, 1) / c;
  const N = yt._round(l * _), H = yt._round(c * C);
  T = f(...E(N, H));
  const Q = k - T[0], lt = P - T[1];
  o(this, wi) || p(this, wi, [this.x, this.y, this.width, this.height]), this.width = N, this.height = H, this.x = Q, this.y = lt, this.setDims(), this.fixAndSetPosition(), this._onResizing();
}, bP = function() {
  var t;
  p(this, fo, {
    savedX: this.x,
    savedY: this.y,
    savedWidth: this.width,
    savedHeight: this.height
  }), (t = o(this, he)) == null || t.toggle(!1), this.parent.togglePointerEvents(!1);
}, SP = function(t, e, n) {
  let s = 0.7 * (n / e) + 1 - 0.7;
  if (s === 1)
    return;
  const a = y(this, at, _v).call(this, this.rotation), l = (k, P) => [a[0] * k + a[2] * P, a[1] * k + a[3] * P], [c, u] = this.parentDimensions, h = this.x, d = this.y, f = this.width, g = this.height, v = yt.MIN_SIZE / c, b = yt.MIN_SIZE / u;
  s = Math.max(Math.min(s, 1 / f, 1 / g), v / f, b / g);
  const E = yt._round(f * s), w = yt._round(g * s);
  if (E === f && w === g)
    return;
  o(this, wi) || p(this, wi, [h, d, f, g]);
  const A = l(f / 2, g / 2), S = yt._round(h + A[0]), x = yt._round(d + A[1]), T = l(E / 2, w / 2);
  this.x = S - T[0], this.y = x - T[1], this.width = E, this.height = w, this.setDims(), this.fixAndSetPosition(), this._onResizing();
}, EP = function() {
  var t;
  (t = o(this, he)) == null || t.toggle(!0), this.parent.togglePointerEvents(!0), y(this, at, xv).call(this);
}, mS = function(t) {
  const {
    isMac: e
  } = zt.platform;
  t.ctrlKey && !e || t.shiftKey || t.metaKey && e ? this.parent.toggleSelected(this) : this.parent.setSelected(this);
}, _P = function(t) {
  const {
    isSelected: e
  } = this;
  this._uiManager.setUpDragSession();
  let n = !1;
  const r = new AbortController(), s = this._uiManager.combinedSignal(r), a = {
    capture: !0,
    passive: !1,
    signal: s
  }, l = (u) => {
    r.abort(), p(this, Fa, null), p(this, mc, !1), this._uiManager.endDragSession() || y(this, at, mS).call(this, u), n && this._onStopDragging();
  };
  e && (p(this, Qh, t.clientX), p(this, Zh, t.clientY), p(this, Fa, t.pointerId), p(this, Wg, t.pointerType), window.addEventListener("pointermove", (u) => {
    n || (n = !0, this._uiManager.toggleComment(this, !0, !1), this._onStartDragging());
    const {
      clientX: h,
      clientY: d,
      pointerId: f
    } = u;
    if (f !== o(this, Fa)) {
      Ge(u);
      return;
    }
    const [g, v] = this.screenToPageTranslation(h - o(this, Qh), d - o(this, Zh));
    p(this, Qh, h), p(this, Zh, d), this._uiManager.dragSelectedEditors(g, v), this.div.scrollIntoView({
      block: "nearest"
    });
  }, a), window.addEventListener("touchmove", Ge, a), window.addEventListener("pointerdown", (u) => {
    u.pointerType === o(this, Wg) && (o(this, Ba) || u.isPrimary) && l(u), Ge(u);
  }, a));
  const c = (u) => {
    if (!o(this, Fa) || o(this, Fa) === u.pointerId) {
      l(u);
      return;
    }
    Ge(u);
  };
  window.addEventListener("pointerup", c, {
    signal: s
  }), window.addEventListener("blur", c, {
    signal: s
  });
}, yS = function() {
  if (o(this, Na) || !this.div)
    return;
  p(this, Na, new AbortController());
  const t = this._uiManager.combinedSignal(o(this, Na));
  this.div.addEventListener("focusin", this.focusin.bind(this), {
    signal: t
  }), this.div.addEventListener("focusout", this.focusout.bind(this), {
    signal: t
  });
}, vS = function() {
  o(this, Ba) || !this.div || !this.isResizable || !this._uiManager._supportsPinchToZoom || p(this, Ba, new gP({
    container: this.div,
    isPinchingDisabled: () => !this.isSelected,
    onPinchStart: y(this, at, bP).bind(this),
    onPinching: y(this, at, SP).bind(this),
    onPinchEnd: y(this, at, EP).bind(this),
    signal: this._uiManager._signal
  }));
}, xP = function(t) {
  yt._resizerKeyboardManager.exec(this, t);
}, CP = function(t) {
  var e;
  o(this, po) && ((e = t.relatedTarget) == null ? void 0 : e.parentNode) !== o(this, cn) && y(this, at, sp).call(this);
}, kP = function(t) {
  p(this, Gg, o(this, po) ? t : "");
}, wS = function(t) {
  if (o(this, Tr))
    for (const e of o(this, Tr))
      e.tabIndex = t;
}, sp = function() {
  p(this, po, !1), y(this, at, wS).call(this, -1), y(this, at, xv).call(this);
}, AS = function() {
  var t;
  (t = this._editToolbar) == null || t.show(), this._uiManager._keepToolbarInPage && (this.fixAndSetPosition(), this._onTranslated());
}, m(yt, Jh), D(yt, "_l10n", null), D(yt, "_l10nAlert", null), D(yt, "_l10nResizer", null), D(yt, "_borderLineWidth", -1), D(yt, "_colorManager", new iS()), D(yt, "_zIndex", 1), D(yt, "_telemetryTimeout", 1e3);
let qt = yt;
class $2 extends qt {
  constructor(t) {
    super(t), this.annotationElementId = t.annotationElementId, this.deleted = !0;
  }
  serialize() {
    return this.serializeDeleted();
  }
}
const Gx = 3285377520, qi = 4294901760, ns = 65535;
class bS {
  constructor(t) {
    this.h1 = t ? t & 4294967295 : Gx, this.h2 = t ? t & 4294967295 : Gx;
  }
  update(t) {
    let e, n;
    if (typeof t == "string") {
      e = new Uint8Array(t.length * 2), n = 0;
      for (let b = 0, E = t.length; b < E; b++) {
        const w = t.charCodeAt(b);
        w <= 255 ? e[n++] = w : (e[n++] = w >>> 8, e[n++] = w & 255);
      }
    } else if (ArrayBuffer.isView(t))
      e = t.slice(), n = e.byteLength;
    else
      throw new Error("Invalid data format, must be a string or TypedArray.");
    const r = n >> 2, s = n - r * 4, a = new Uint32Array(e.buffer, 0, r);
    let l = 0, c = 0, u = this.h1, h = this.h2;
    const d = 3432918353, f = 461845907, g = d & ns, v = f & ns;
    for (let b = 0; b < r; b++)
      b & 1 ? (l = a[b], l = l * d & qi | l * g & ns, l = l << 15 | l >>> 17, l = l * f & qi | l * v & ns, u ^= l, u = u << 13 | u >>> 19, u = u * 5 + 3864292196) : (c = a[b], c = c * d & qi | c * g & ns, c = c << 15 | c >>> 17, c = c * f & qi | c * v & ns, h ^= c, h = h << 13 | h >>> 19, h = h * 5 + 3864292196);
    switch (l = 0, s) {
      case 3:
        l ^= e[r * 4 + 2] << 16;
      case 2:
        l ^= e[r * 4 + 1] << 8;
      case 1:
        l ^= e[r * 4], l = l * d & qi | l * g & ns, l = l << 15 | l >>> 17, l = l * f & qi | l * v & ns, r & 1 ? u ^= l : h ^= l;
    }
    this.h1 = u, this.h2 = h;
  }
  hexdigest() {
    let t = this.h1, e = this.h2;
    return t ^= e >>> 1, t = t * 3981806797 & qi | t * 36045 & ns, e = e * 4283543511 & qi | ((e << 16 | t >>> 16) * 2950163797 & qi) >>> 16, t ^= e >>> 1, t = t * 444984403 & qi | t * 60499 & ns, e = e * 3301882366 & qi | ((e << 16 | t >>> 16) * 3120437893 & qi) >>> 16, t ^= e >>> 1, (t >>> 0).toString(16).padStart(8, "0") + (e >>> 0).toString(16).padStart(8, "0");
  }
}
const sg = Object.freeze({
  map: null,
  hash: "",
  transfer: void 0
});
var vc, wc, go, un, J0, TP;
class u_ {
  constructor() {
    m(this, J0);
    m(this, vc, !1);
    m(this, wc, null);
    m(this, go, null);
    m(this, un, /* @__PURE__ */ new Map());
    D(this, "onSetModified", null);
    D(this, "onResetModified", null);
    D(this, "onAnnotationEditor", null);
  }
  getValue(t, e) {
    const n = o(this, un).get(t);
    return n === void 0 ? e : Object.assign(e, n);
  }
  getRawValue(t) {
    return o(this, un).get(t);
  }
  remove(t) {
    var n;
    const e = o(this, un).get(t);
    e !== void 0 && (e instanceof qt && o(this, go).delete(e.annotationElementId), o(this, un).delete(t), o(this, un).size === 0 && this.resetModified(), !o(this, un).values().some((r) => r instanceof qt) && ((n = this.onAnnotationEditor) == null || n.call(this, null)));
  }
  setValue(t, e) {
    var s;
    const n = o(this, un).get(t);
    let r = !1;
    if (n !== void 0)
      for (const [a, l] of Object.entries(e))
        n[a] !== l && (r = !0, n[a] = l);
    else
      r = !0, o(this, un).set(t, e);
    r && y(this, J0, TP).call(this), e instanceof qt && ((o(this, go) || p(this, go, /* @__PURE__ */ new Map())).set(e.annotationElementId, e), (s = this.onAnnotationEditor) == null || s.call(this, e.constructor._type));
  }
  has(t) {
    return o(this, un).has(t);
  }
  get size() {
    return o(this, un).size;
  }
  resetModified() {
    var t;
    o(this, vc) && (p(this, vc, !1), (t = this.onResetModified) == null || t.call(this));
  }
  get print() {
    return new PP(this);
  }
  get serializable() {
    if (o(this, un).size === 0)
      return sg;
    const t = /* @__PURE__ */ new Map(), e = new bS(), n = [], r = /* @__PURE__ */ Object.create(null);
    let s = !1;
    for (const [a, l] of o(this, un)) {
      const c = l instanceof qt ? l.serialize(!1, r) : l;
      l.page && (l.pageIndex = l.page._pageIndex, delete l.page), c && (t.set(a, c), e.update(`${a}:${JSON.stringify(c)}`), s || (s = !!c.bitmap));
    }
    if (s)
      for (const a of t.values())
        a.bitmap && n.push(a.bitmap);
    return t.size > 0 ? {
      map: t,
      hash: e.hexdigest(),
      transfer: n
    } : sg;
  }
  get editorStats() {
    let t = null;
    const e = /* @__PURE__ */ new Map();
    let n = 0, r = 0;
    for (const s of o(this, un).values()) {
      if (!(s instanceof qt)) {
        s.popup && (s.popup.deleted ? r += 1 : n += 1);
        continue;
      }
      s.isCommentDeleted ? r += 1 : s.hasEditedComment && (n += 1);
      const a = s.telemetryFinalData;
      if (!a)
        continue;
      const {
        type: l
      } = a;
      e.getOrInsertComputed(l, () => Object.getPrototypeOf(s).constructor), t || (t = /* @__PURE__ */ Object.create(null));
      const c = t[l] || (t[l] = /* @__PURE__ */ new Map());
      for (const [u, h] of Object.entries(a)) {
        if (u === "type")
          continue;
        const d = c.getOrInsertComputed(u, N0);
        d.set(h, (d.get(h) ?? 0) + 1);
      }
    }
    if ((r > 0 || n > 0) && (t || (t = /* @__PURE__ */ Object.create(null)), t.comments = {
      deleted: r,
      edited: n
    }), !t)
      return null;
    for (const [s, a] of e)
      t[s] = a.computeTelemetryFinalData(t[s]);
    return t;
  }
  resetModifiedIds() {
    p(this, wc, null);
  }
  updateEditor(t, e) {
    var r;
    const n = (r = o(this, go)) == null ? void 0 : r.get(t);
    return n ? (n.updateFromAnnotationLayer(e), !0) : !1;
  }
  getEditor(t) {
    var e;
    return ((e = o(this, go)) == null ? void 0 : e.get(t)) || null;
  }
  get modifiedIds() {
    if (o(this, wc))
      return o(this, wc);
    const t = [];
    if (o(this, go))
      for (const n of o(this, go).values())
        n.serialize() && t.push(n.annotationElementId);
    let e = "";
    if (t.length) {
      const n = new bS();
      n.update(t.join(",")), e = n.hexdigest();
    }
    return p(this, wc, {
      ids: new Set(t),
      hash: e
    });
  }
  [Symbol.iterator]() {
    return o(this, un).entries();
  }
}
vc = new WeakMap(), wc = new WeakMap(), go = new WeakMap(), un = new WeakMap(), J0 = new WeakSet(), TP = function() {
  var t;
  o(this, vc) || (p(this, vc, !0), (t = this.onSetModified) == null || t.call(this));
};
var Kg;
class PP extends u_ {
  constructor(e) {
    super();
    m(this, Kg, sg);
    const {
      serializable: n
    } = e;
    if (n === sg)
      return;
    const {
      map: r,
      hash: s,
      transfer: a
    } = n, l = structuredClone(r, a ? {
      transfer: a
    } : null);
    p(this, Kg, {
      map: l,
      hash: s,
      transfer: []
    });
  }
  get print() {
    Dt("Should not call PrintAnnotationStorage.print");
  }
  get serializable() {
    return o(this, Kg);
  }
  get modifiedIds() {
    return G(this, "modifiedIds", {
      ids: /* @__PURE__ */ new Set(),
      hash: ""
    });
  }
}
Kg = new WeakMap();
function V2(i) {
  if (i instanceof URL)
    return i;
  if (typeof i == "string") {
    if (Ni) {
      if (/^[a-z][a-z0-9\-+.]+:/i.test(i))
        return new URL(i);
      const e = process.getBuiltinModule("url");
      return new URL(e.pathToFileURL(i));
    }
    const t = URL.parse(i, window.location);
    if (t)
      return t;
  }
  throw new Error("Invalid PDF url data: either string or URL-object is expected in the url property.");
}
function W2(i) {
  if (Ni && typeof Buffer < "u" && i instanceof Buffer)
    throw new Error("Please provide binary data as `Uint8Array`, rather than `Buffer`.");
  if (i instanceof Uint8Array && i.byteLength === i.buffer.byteLength)
    return i;
  if (typeof i == "string")
    return Zw(i);
  if (i instanceof ArrayBuffer || ArrayBuffer.isView(i) || typeof i == "object" && !isNaN(i == null ? void 0 : i.length))
    return new Uint8Array(i);
  throw new Error("Invalid PDF binary data: either TypedArray, string, or array-like object is expected in the data property.");
}
function Qy(i) {
  if (typeof i != "string")
    return null;
  if (i.endsWith("/"))
    return i;
  throw new Error(`Invalid factory url: "${i}" must include trailing slash.`);
}
const SS = (i) => typeof i == "object" && Number.isInteger(i == null ? void 0 : i.num) && i.num >= 0 && Number.isInteger(i == null ? void 0 : i.gen) && i.gen >= 0, G2 = (i) => typeof i == "object" && typeof (i == null ? void 0 : i.name) == "string", X2 = T2.bind(null, SS, G2);
function Y2(i, t) {
  const e = URL.parse(i);
  if (!(e != null && e.origin) || e.origin === "null")
    return !1;
  const n = new URL(t, e);
  return e.origin === n.origin;
}
function MP(i) {
  if (!Y2(window.location, i)) {
    const t = `await import("${new URL(i, window.location).href}");`;
    return URL.createObjectURL(new Blob([t], {
      type: "text/javascript"
    }));
  }
  return i;
}
var mo, tw;
class K2 {
  constructor() {
    m(this, mo, /* @__PURE__ */ new Map());
    m(this, tw, Promise.resolve());
  }
  postMessage(t, e) {
    const n = {
      data: structuredClone(t, e ? {
        transfer: e
      } : null)
    };
    o(this, tw).then(() => {
      for (const [r] of o(this, mo))
        r.call(this, n);
    });
  }
  addEventListener(t, e, n = null) {
    let r = null;
    if ((n == null ? void 0 : n.signal) instanceof AbortSignal) {
      const {
        signal: s
      } = n;
      if (s.aborted) {
        dt("LoopbackPort - cannot use an `aborted` signal.");
        return;
      }
      const a = () => this.removeEventListener(t, e);
      r = () => s.removeEventListener("abort", a), s.addEventListener("abort", a);
    }
    o(this, mo).set(e, r);
  }
  removeEventListener(t, e) {
    const n = o(this, mo).get(e);
    n == null || n(), o(this, mo).delete(e);
  }
  terminate() {
    for (const [, t] of o(this, mo))
      t == null || t();
    o(this, mo).clear();
  }
}
mo = new WeakMap(), tw = new WeakMap();
var za;
class Xx {
  constructor() {
    m(this, za, /* @__PURE__ */ new Map());
    D(this, "times", []);
  }
  time(t) {
    o(this, za).has(t) && dt(`Timer is already running for ${t}`), o(this, za).set(t, Date.now());
  }
  timeEnd(t) {
    o(this, za).has(t) || dt(`Timer has not been started for ${t}`), this.times.push({
      name: t,
      start: o(this, za).get(t),
      end: Date.now()
    }), o(this, za).delete(t);
  }
  toString() {
    const t = Math.max(...this.times.map((e) => e.name.length));
    return this.times.map((e) => `${e.name.padEnd(t)} ${e.end - e.start}ms
`).join("");
  }
}
za = new WeakMap();
const q2 = `
struct Uniforms {
  offsetX      : f32,
  offsetY      : f32,
  scaleX       : f32,
  scaleY       : f32,
  paddedWidth  : f32,
  paddedHeight : f32,
  borderSize   : f32,
  _pad         : f32,
};

@group(0) @binding(0) var<uniform> u : Uniforms;

struct VertexInput {
  @location(0) position : vec2<f32>,
  @location(1) color    : vec4<f32>,
};

struct VertexOutput {
  @builtin(position) position : vec4<f32>,
  @location(0)       color    : vec3<f32>,
};

@vertex
fn vs_main(in : VertexInput) -> VertexOutput {
  var out : VertexOutput;
  let cx = (in.position.x + u.offsetX) * u.scaleX;
  let cy = (in.position.y + u.offsetY) * u.scaleY;
  out.position = vec4<f32>(
    ((cx + u.borderSize) / u.paddedWidth) * 2.0 - 1.0,
    1.0 - ((cy + u.borderSize) / u.paddedHeight) * 2.0,
    0.0,
    1.0
  );
  out.color = in.color.rgb;
  return out;
}

@fragment
fn fs_main(in : VertexOutput) -> @location(0) vec4<f32> {
  return vec4<f32>(in.color, 1.0);
}
`;
var ew, yo, Ac, td, nw, IP;
class Q2 {
  constructor() {
    m(this, nw);
    m(this, ew, null);
    m(this, yo, null);
    m(this, Ac, null);
    m(this, td, null);
  }
  init() {
    return o(this, ew) || p(this, ew, y(this, nw, IP).call(this));
  }
  get isReady() {
    return o(this, yo) !== null;
  }
  loadMeshShader() {
    if (!o(this, yo) || o(this, Ac))
      return;
    const t = o(this, yo).createShaderModule({
      code: q2
    });
    p(this, Ac, o(this, yo).createRenderPipeline({
      layout: "auto",
      vertex: {
        module: t,
        entryPoint: "vs_main",
        buffers: [{
          arrayStride: 2 * 4,
          attributes: [{
            shaderLocation: 0,
            offset: 0,
            format: "float32x2"
          }]
        }, {
          arrayStride: 4,
          attributes: [{
            shaderLocation: 1,
            offset: 0,
            format: "unorm8x4"
          }]
        }]
      },
      fragment: {
        module: t,
        entryPoint: "fs_main",
        targets: [{
          format: o(this, td)
        }]
      },
      primitive: {
        topology: "triangle-list"
      }
    }));
  }
  draw(t, e, n, r, s, a, l, c) {
    this.loadMeshShader();
    const u = o(this, yo), {
      offsetX: h,
      offsetY: d,
      scaleX: f,
      scaleY: g
    } = r, v = u.createBuffer({
      size: Math.max(t.byteLength, 4),
      usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST
    });
    t.byteLength > 0 && u.queue.writeBuffer(v, 0, t);
    const b = u.createBuffer({
      size: Math.max(e.byteLength, 4),
      usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST
    });
    e.byteLength > 0 && u.queue.writeBuffer(b, 0, e);
    const E = u.createBuffer({
      size: 8 * 4,
      usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST
    });
    u.queue.writeBuffer(E, 0, new Float32Array([h, d, f, g, a, l, c, 0]));
    const w = u.createBindGroup({
      layout: o(this, Ac).getBindGroupLayout(0),
      entries: [{
        binding: 0,
        resource: {
          buffer: E
        }
      }]
    }), A = new OffscreenCanvas(a, l), S = A.getContext("webgpu");
    S.configure({
      device: u,
      format: o(this, td),
      alphaMode: s ? "opaque" : "premultiplied"
    });
    const x = s ? {
      r: s[0] / 255,
      g: s[1] / 255,
      b: s[2] / 255,
      a: 1
    } : {
      r: 0,
      g: 0,
      b: 0,
      a: 0
    }, T = u.createCommandEncoder(), k = T.beginRenderPass({
      colorAttachments: [{
        view: S.getCurrentTexture().createView(),
        clearValue: x,
        loadOp: "clear",
        storeOp: "store"
      }]
    });
    return n > 0 && (k.setPipeline(o(this, Ac)), k.setBindGroup(0, w), k.setVertexBuffer(0, v), k.setVertexBuffer(1, b), k.draw(n)), k.end(), u.queue.submit([T.finish()]), v.destroy(), b.destroy(), E.destroy(), A.transferToImageBitmap();
  }
}
ew = new WeakMap(), yo = new WeakMap(), Ac = new WeakMap(), td = new WeakMap(), nw = new WeakSet(), IP = async function() {
  var t;
  if (!((t = globalThis.navigator) != null && t.gpu))
    return !1;
  try {
    const e = await navigator.gpu.requestAdapter();
    return e ? (p(this, td, navigator.gpu.getPreferredCanvasFormat()), p(this, yo, await e.requestDevice()), !0) : !1;
  } catch {
    return !1;
  }
};
const tA = new Q2();
function DP() {
  return tA.init();
}
function OP() {
  return tA.isReady;
}
function Z2() {
  tA.loadMeshShader();
}
function J2(i, t, e, n, r, s, a, l) {
  return tA.draw(i, t, e, n, r, s, a, l);
}
const Zy = {
  DATA: 1,
  ERROR: 2
}, Fe = {
  CANCEL: 1,
  CANCEL_COMPLETE: 2,
  CLOSE: 3,
  ENQUEUE: 4,
  ERROR: 5,
  PULL: 6,
  PULL_COMPLETE: 7,
  START_COMPLETE: 8
};
function Yx() {
}
function Zn(i) {
  if (i instanceof Dl || i instanceof Xb || i instanceof Gb || i instanceof F0 || i instanceof Ky)
    return i;
  if (typeof i != "object" || i === null)
    return new Ky(String(i), String(i));
  switch (i.name) {
    case "AbortException":
      return new Dl(i.message);
    case "InvalidPDFException":
      return new Xb(i.message);
    case "PasswordException":
      return new Gb(i.message, i.code);
    case "ResponseException":
      return new F0(i.message, i.status, i.missing);
    case "UnknownErrorException":
      return new Ky(i.message, i.details);
  }
  return new Ky(i.message, i.toString());
}
var ed, nd, iw, vs, bc, Pr, vo, rw, id, Sc, yr, RP, LP, FP, Cv;
class bl {
  constructor(t, e, n) {
    m(this, yr);
    m(this, ed, /* @__PURE__ */ new Map());
    m(this, nd, /* @__PURE__ */ new Map());
    m(this, iw, 1);
    m(this, vs);
    m(this, bc, new AbortController());
    m(this, Pr);
    m(this, vo, /* @__PURE__ */ new Map());
    m(this, rw, 1);
    m(this, id, /* @__PURE__ */ new Map());
    m(this, Sc);
    p(this, Pr, t), p(this, Sc, e), p(this, vs, n), n.addEventListener("message", y(this, yr, RP).bind(this), {
      signal: o(this, bc).signal
    });
  }
  on(t, e) {
    const n = o(this, ed);
    if (n.has(t))
      throw new Error(`There is already a "${t}" handler.`);
    n.set(t, e);
  }
  send(t, e, n) {
    o(this, vs).postMessage({
      sourceName: o(this, Pr),
      targetName: o(this, Sc),
      action: t,
      data: e
    }, n);
  }
  sendWithPromise(t, e, n) {
    const r = Nt(this, iw)._++, s = Promise.withResolvers();
    o(this, nd).set(r, s);
    try {
      o(this, vs).postMessage({
        sourceName: o(this, Pr),
        targetName: o(this, Sc),
        action: t,
        callbackId: r,
        data: e
      }, n);
    } catch (a) {
      s.reject(a);
    }
    return s.promise;
  }
  sendWithStream(t, e, n, r) {
    const s = Nt(this, rw)._++, a = o(this, Pr), l = o(this, Sc), c = o(this, vs);
    return new ReadableStream({
      start: (u) => {
        const h = Promise.withResolvers();
        return o(this, vo).set(s, {
          controller: u,
          startCall: h,
          pullCall: null,
          cancelCall: null,
          isClosed: !1
        }), c.postMessage({
          sourceName: a,
          targetName: l,
          action: t,
          streamId: s,
          data: e,
          desiredSize: u.desiredSize
        }, r), h.promise;
      },
      pull: (u) => {
        const h = Promise.withResolvers();
        return o(this, vo).get(s).pullCall = h, c.postMessage({
          sourceName: a,
          targetName: l,
          stream: Fe.PULL,
          streamId: s,
          desiredSize: u.desiredSize
        }), h.promise;
      },
      cancel: (u) => {
        Oe(u instanceof Error, "cancel must have a valid reason");
        const h = Promise.withResolvers();
        return o(this, vo).get(s).cancelCall = h, o(this, vo).get(s).isClosed = !0, c.postMessage({
          sourceName: a,
          targetName: l,
          stream: Fe.CANCEL,
          streamId: s,
          reason: Zn(u)
        }), h.promise;
      }
    }, n);
  }
  destroy() {
    var t;
    (t = o(this, bc)) == null || t.abort(), p(this, bc, null);
  }
  get destroyed() {
    return !o(this, bc);
  }
}
ed = new WeakMap(), nd = new WeakMap(), iw = new WeakMap(), vs = new WeakMap(), bc = new WeakMap(), Pr = new WeakMap(), vo = new WeakMap(), rw = new WeakMap(), id = new WeakMap(), Sc = new WeakMap(), yr = new WeakSet(), RP = function({
  data: t
}) {
  if (t.targetName !== o(this, Pr))
    return;
  if (t.stream) {
    y(this, yr, FP).call(this, t);
    return;
  }
  if (t.callback) {
    const {
      callbackId: n,
      callback: r
    } = t, s = o(this, nd).get(n);
    if (!s)
      throw new Error(`Cannot resolve callback ${n}`);
    if (o(this, nd).delete(n), r === Zy.DATA)
      s.resolve(t.data);
    else if (r === Zy.ERROR)
      s.reject(Zn(t.reason));
    else
      throw new Error("Unexpected callback case");
    return;
  }
  const e = o(this, ed).get(t.action);
  if (!e)
    throw new Error(`Unknown action from worker: ${t.action}`);
  if (t.callbackId) {
    const n = o(this, Pr), r = t.sourceName, s = o(this, vs);
    Promise.try(e, t.data).then((a) => {
      s.postMessage({
        sourceName: n,
        targetName: r,
        callback: Zy.DATA,
        callbackId: t.callbackId,
        data: a
      });
    }).catch((a) => {
      s.postMessage({
        sourceName: n,
        targetName: r,
        callback: Zy.ERROR,
        callbackId: t.callbackId,
        reason: Zn(a)
      });
    });
    return;
  }
  if (t.streamId) {
    y(this, yr, LP).call(this, t);
    return;
  }
  e(t.data);
}, LP = function(t) {
  const e = t.streamId, n = o(this, Pr), r = t.sourceName, s = o(this, vs), a = o(this, id), l = o(this, ed).get(t.action), c = {
    enqueue(u, h = 1, d) {
      if (this.isCancelled)
        return;
      const f = this.desiredSize;
      this.desiredSize -= h, f > 0 && this.desiredSize <= 0 && (this.sinkCapability = Promise.withResolvers(), this.ready = this.sinkCapability.promise), s.postMessage({
        sourceName: n,
        targetName: r,
        stream: Fe.ENQUEUE,
        streamId: e,
        chunk: u
      }, d);
    },
    close() {
      this.isCancelled || (this.isCancelled = !0, s.postMessage({
        sourceName: n,
        targetName: r,
        stream: Fe.CLOSE,
        streamId: e
      }), a.delete(e));
    },
    error(u) {
      this.isCancelled || (this.isCancelled = !0, s.postMessage({
        sourceName: n,
        targetName: r,
        stream: Fe.ERROR,
        streamId: e,
        reason: Zn(u)
      }));
    },
    sinkCapability: Promise.withResolvers(),
    onPull: null,
    onCancel: null,
    isCancelled: !1,
    desiredSize: t.desiredSize,
    ready: null
  };
  c.sinkCapability.resolve(), c.ready = c.sinkCapability.promise, a.set(e, c), Promise.try(l, t.data, c).then(() => {
    s.postMessage({
      sourceName: n,
      targetName: r,
      stream: Fe.START_COMPLETE,
      streamId: e,
      success: !0
    });
  }, (u) => {
    s.postMessage({
      sourceName: n,
      targetName: r,
      stream: Fe.START_COMPLETE,
      streamId: e,
      reason: Zn(u)
    });
  });
}, FP = function(t) {
  const e = t.streamId, n = o(this, Pr), r = t.sourceName, s = o(this, vs), a = o(this, vo).get(e), l = o(this, id).get(e);
  switch (t.stream) {
    case Fe.START_COMPLETE:
      t.success ? a.startCall.resolve() : a.startCall.reject(Zn(t.reason));
      break;
    case Fe.PULL_COMPLETE:
      t.success ? a.pullCall.resolve() : a.pullCall.reject(Zn(t.reason));
      break;
    case Fe.PULL:
      if (!l) {
        s.postMessage({
          sourceName: n,
          targetName: r,
          stream: Fe.PULL_COMPLETE,
          streamId: e,
          success: !0
        });
        break;
      }
      l.desiredSize <= 0 && t.desiredSize > 0 && l.sinkCapability.resolve(), l.desiredSize = t.desiredSize, Promise.try(l.onPull || Yx).then(() => {
        s.postMessage({
          sourceName: n,
          targetName: r,
          stream: Fe.PULL_COMPLETE,
          streamId: e,
          success: !0
        });
      }, (u) => {
        s.postMessage({
          sourceName: n,
          targetName: r,
          stream: Fe.PULL_COMPLETE,
          streamId: e,
          reason: Zn(u)
        });
      });
      break;
    case Fe.ENQUEUE:
      if (Oe(a, "enqueue should have stream controller"), a.isClosed)
        break;
      a.controller.enqueue(t.chunk);
      break;
    case Fe.CLOSE:
      if (Oe(a, "close should have stream controller"), a.isClosed)
        break;
      a.isClosed = !0, a.controller.close(), y(this, yr, Cv).call(this, a, e);
      break;
    case Fe.ERROR:
      Oe(a, "error should have stream controller"), a.controller.error(Zn(t.reason)), y(this, yr, Cv).call(this, a, e);
      break;
    case Fe.CANCEL_COMPLETE:
      t.success ? a.cancelCall.resolve() : a.cancelCall.reject(Zn(t.reason)), y(this, yr, Cv).call(this, a, e);
      break;
    case Fe.CANCEL:
      if (!l)
        break;
      const c = Zn(t.reason);
      Promise.try(l.onCancel || Yx, c).then(() => {
        s.postMessage({
          sourceName: n,
          targetName: r,
          stream: Fe.CANCEL_COMPLETE,
          streamId: e,
          success: !0
        });
      }, (u) => {
        s.postMessage({
          sourceName: n,
          targetName: r,
          stream: Fe.CANCEL_COMPLETE,
          streamId: e,
          reason: Zn(u)
        });
      }), l.sinkCapability.reject(c), l.isCancelled = !0, o(this, id).delete(e);
      break;
    default:
      throw new Error("Unexpected stream case");
  }
}, Cv = async function(t, e) {
  var n, r, s;
  await Promise.allSettled([(n = t.startCall) == null ? void 0 : n.promise, (r = t.pullCall) == null ? void 0 : r.promise, (s = t.cancelCall) == null ? void 0 : s.promise]), o(this, vo).delete(e);
};
var sw;
class NP {
  constructor({
    cMapUrl: t = null,
    standardFontDataUrl: e = null,
    wasmUrl: n = null
  }) {
    m(this, sw, Object.freeze({
      cMapUrl: "CMap",
      standardFontDataUrl: "font",
      wasmUrl: "wasm"
    }));
    this.cMapUrl = t, this.standardFontDataUrl = e, this.wasmUrl = n;
  }
  async fetch({
    kind: t,
    filename: e
  }) {
    switch (t) {
      case "cMapUrl":
      case "standardFontDataUrl":
      case "wasmUrl":
        break;
      default:
        Dt(`Not implemented: ${t}`);
    }
    const n = this[t];
    if (!n)
      throw new Error(`Ensure that the \`${t}\` API parameter is provided.`);
    const r = `${n}${e}`;
    return this._fetch(r, t).catch((s) => {
      throw new Error(`Unable to load ${o(this, sw)[t]} data at: ${r}`);
    });
  }
  async _fetch(t, e) {
    Dt("Abstract method `_fetch` called.");
  }
}
sw = new WeakMap();
class Kx extends NP {
  async _fetch(t, e) {
    const n = e === "cMapUrl" && !t.endsWith(".bcmap") ? "text" : "bytes", r = await l_(t, n);
    return r instanceof Uint8Array ? r : Zw(r);
  }
}
var rd;
class BP {
  constructor({
    enableHWA: t = !1
  }) {
    m(this, rd, !1);
    p(this, rd, t);
  }
  create(t, e) {
    if (t <= 0 || e <= 0)
      throw new Error("Invalid canvas size");
    const n = this._createCanvas(t, e);
    return {
      canvas: n,
      context: n.getContext("2d", {
        willReadFrequently: !o(this, rd)
      })
    };
  }
  reset({
    canvas: t
  }, e, n) {
    if (!t)
      throw new Error("Canvas is not specified");
    if (e <= 0 || n <= 0)
      throw new Error("Invalid canvas size");
    t.width = e, t.height = n;
  }
  destroy(t) {
    const {
      canvas: e
    } = t;
    if (!e)
      throw new Error("Canvas is not specified");
    e.width = e.height = 0, t.canvas = null, t.context = null;
  }
  getNoAlphaContext(t) {
    return t.getContext("2d", {
      alpha: !1,
      willReadFrequently: !o(this, rd)
    });
  }
  _createCanvas(t, e) {
    Dt("Abstract method `_createCanvas` called.");
  }
}
rd = new WeakMap();
class zP {
  addFilter(t) {
    return "none";
  }
  addHCMFilter(t, e) {
    return "none";
  }
  addAlphaFilter(t) {
    return "none";
  }
  addLuminosityFilter(t) {
    return "none";
  }
  addKnockoutFilter(t = 0) {
    return "none";
  }
  addHighlightHCMFilter(t, e, n, r, s) {
    return "none";
  }
  addSelectionHCMFilter(t, e) {
    return "none";
  }
  addSelectionFilter() {
    return "none";
  }
  createSelectionStyle(t = null) {
    return null;
  }
  destroy(t = !1) {
  }
}
Ni && dt("Please use the `legacy` build in Node.js environments.");
async function tR(i) {
  const e = await process.getBuiltinModule("fs/promises").readFile(i);
  return new Uint8Array(e);
}
class eR extends zP {
}
class nR extends BP {
  _createCanvas(t, e) {
    return process.getBuiltinModule("module").createRequire(import.meta.url)("@napi-rs/canvas").createCanvas(t, e);
  }
}
class iR extends NP {
  async _fetch(t, e) {
    return tR(t);
  }
}
const eh = "__forcedDependency", {
  floor: qx,
  ceil: Qx
} = Math;
function Zx(i, t, e, n, r, s) {
  i[t * 4 + 0] = Math.min(i[t * 4 + 0], e), i[t * 4 + 1] = Math.min(i[t * 4 + 1], n), i[t * 4 + 2] = Math.max(i[t * 4 + 2], r), i[t * 4 + 3] = Math.max(i[t * 4 + 3], s);
}
function rR(i, t, e, n, r) {
  let s;
  i ? (i < 0 && (s = r[0], r[0] = r[2], r[2] = s), r[0] *= i, r[2] *= i, t < 0 && (s = r[1], r[1] = r[3], r[3] = s), r[1] *= t, r[3] *= t) : r.fill(0), r[0] += e, r[1] += n, r[2] += e, r[3] += n;
}
const ES = new Uint32Array(new Uint8Array([255, 255, 0, 0]).buffer)[0];
var Ec, ja;
const E_ = class E_ {
  constructor(t, e) {
    m(this, Ec);
    m(this, ja);
    p(this, Ec, t), p(this, ja, e);
  }
  static fromBuffer(t) {
    return new E_(new Uint32Array(t), new Uint8ClampedArray(t));
  }
  get buffer() {
    return o(this, Ec).buffer;
  }
  get length() {
    return o(this, Ec).length;
  }
  isEmpty(t) {
    return o(this, Ec)[t] === ES;
  }
  minX(t) {
    return o(this, ja)[t * 4 + 0] / 256;
  }
  minY(t) {
    return o(this, ja)[t * 4 + 1] / 256;
  }
  maxX(t) {
    return (o(this, ja)[t * 4 + 2] + 1) / 256;
  }
  maxY(t) {
    return (o(this, ja)[t * 4 + 3] + 1) / 256;
  }
};
Ec = new WeakMap(), ja = new WeakMap();
let j0 = E_;
const Jx = (i, t) => i == null ? void 0 : i.getOrInsertComputed(t, () => ({
  dependencies: /* @__PURE__ */ new Set(),
  isRenderingOperation: !1
}));
var wo, Bt, se, _c, xc, Cc, Cn, qg, _S;
class sR {
  constructor(t, e) {
    m(this, qg);
    m(this, wo, [[1, 0, 0, 1, 0, 0]]);
    m(this, Bt, [-1 / 0, -1 / 0, 1 / 0, 1 / 0]);
    m(this, se, new Float64Array(js));
    D(this, "_pendingBBoxIdx", -1);
    m(this, _c);
    m(this, xc);
    m(this, Cc);
    m(this, Cn);
    D(this, "_savesStack", []);
    D(this, "_markedContentStack", []);
    p(this, _c, t.width), p(this, xc, t.height), y(this, qg, _S).call(this, e);
  }
  growOperationsCount(t) {
    t >= o(this, Cn).length && y(this, qg, _S).call(this, t, o(this, Cn));
  }
  get clipBox() {
    return o(this, Bt);
  }
  save(t) {
    return p(this, Bt, {
      __proto__: o(this, Bt)
    }), this._savesStack.push(t), this;
  }
  restore(t, e) {
    const n = Object.getPrototypeOf(o(this, Bt));
    if (n === null)
      return this;
    p(this, Bt, n);
    const r = this._savesStack.pop();
    return r !== void 0 && (e == null || e(r, t), o(this, Cn)[t] = o(this, Cn)[r]), this;
  }
  recordOpenMarker(t) {
    return this._savesStack.push(t), this;
  }
  getOpenMarker() {
    return this._savesStack.length === 0 ? null : this._savesStack.at(-1);
  }
  recordCloseMarker(t, e) {
    const n = this._savesStack.pop();
    return n !== void 0 && (e == null || e(n, t), o(this, Cn)[t] = o(this, Cn)[n]), this;
  }
  beginMarkedContent(t) {
    return this._markedContentStack.push(t), this;
  }
  endMarkedContent(t, e) {
    const n = this._markedContentStack.pop();
    return n !== void 0 && (e == null || e(n, t), o(this, Cn)[t] = o(this, Cn)[n]), this;
  }
  pushBaseTransform(t) {
    return o(this, wo).push(V.multiplyByDOMMatrix(o(this, wo).at(-1), t.getTransform())), this;
  }
  popBaseTransform() {
    return o(this, wo).length > 1 && o(this, wo).pop(), this;
  }
  resetBBox(t) {
    return this._pendingBBoxIdx !== t && (this._pendingBBoxIdx = t, o(this, se).set(js, 0)), this;
  }
  recordClipBox(t, e, n, r, s, a) {
    const l = V.multiplyByDOMMatrix(o(this, wo).at(-1), e.getTransform()), c = js.slice();
    V.axialAlignedBoundingBox([n, s, r, a], l, c);
    const u = V.intersect(o(this, Bt), c);
    return u ? (o(this, Bt)[0] = u[0], o(this, Bt)[1] = u[1], o(this, Bt)[2] = u[2], o(this, Bt)[3] = u[3]) : (o(this, Bt)[0] = o(this, Bt)[1] = 1 / 0, o(this, Bt)[2] = o(this, Bt)[3] = -1 / 0), this;
  }
  recordBBox(t, e, n, r, s, a) {
    const l = o(this, Bt);
    if (l[0] === 1 / 0)
      return this;
    const c = V.multiplyByDOMMatrix(o(this, wo).at(-1), e.getTransform());
    if (l[0] === -1 / 0)
      return V.axialAlignedBoundingBox([n, s, r, a], c, o(this, se)), this;
    const u = js.slice();
    return V.axialAlignedBoundingBox([n, s, r, a], c, u), o(this, se)[0] = ee(u[0], l[0], o(this, se)[0]), o(this, se)[1] = ee(u[1], l[1], o(this, se)[1]), o(this, se)[2] = ee(u[2], o(this, se)[2], l[2]), o(this, se)[3] = ee(u[3], o(this, se)[3], l[3]), this;
  }
  recordFullPageBBox(t) {
    return o(this, se)[0] = Math.max(0, o(this, Bt)[0]), o(this, se)[1] = Math.max(0, o(this, Bt)[1]), o(this, se)[2] = Math.min(o(this, _c), o(this, Bt)[2]), o(this, se)[3] = Math.min(o(this, xc), o(this, Bt)[3]), this;
  }
  recordOperation(t, e = !1, n) {
    if (this._pendingBBoxIdx !== t)
      return this;
    const r = qx(o(this, se)[0] * 256 / o(this, _c)), s = qx(o(this, se)[1] * 256 / o(this, xc)), a = Qx(o(this, se)[2] * 256 / o(this, _c)), l = Qx(o(this, se)[3] * 256 / o(this, xc));
    if (Zx(o(this, Cc), t, r, s, a, l), n)
      for (const c of n)
        for (const u of c)
          u !== t && Zx(o(this, Cc), u, r, s, a, l);
    return e || (this._pendingBBoxIdx = -1), this;
  }
  bboxToClipBoxDropOperation(t) {
    return this._pendingBBoxIdx === t && (this._pendingBBoxIdx = -1, o(this, Bt)[0] = Math.max(o(this, Bt)[0], o(this, se)[0]), o(this, Bt)[1] = Math.max(o(this, Bt)[1], o(this, se)[1]), o(this, Bt)[2] = Math.min(o(this, Bt)[2], o(this, se)[2]), o(this, Bt)[3] = Math.min(o(this, Bt)[3], o(this, se)[3])), this;
  }
  take() {
    return new j0(o(this, Cn), o(this, Cc));
  }
  takeDebugMetadata() {
    throw new Error("Unreachable");
  }
  recordSimpleData(t, e) {
    return this;
  }
  recordIncrementalData(t, e) {
    return this;
  }
  resetIncrementalData(t, e) {
    return this;
  }
  recordNamedData(t, e) {
    return this;
  }
  recordSimpleDataFromNamed(t, e, n) {
    return this;
  }
  recordFutureForcedDependency(t, e) {
    return this;
  }
  inheritSimpleDataAsFutureForcedDependencies(t) {
    return this;
  }
  inheritPendingDependenciesAsFutureForcedDependencies() {
    return this;
  }
  recordCharacterBBox(t, e, n, r = 1, s = 0, a = 0, l) {
    return this;
  }
  getSimpleIndex(t) {
  }
  recordDependencies(t, e) {
    return this;
  }
  recordNamedDependency(t, e) {
    return this;
  }
  recordShowTextOperation(t, e = !1) {
    return this;
  }
}
wo = new WeakMap(), Bt = new WeakMap(), se = new WeakMap(), _c = new WeakMap(), xc = new WeakMap(), Cc = new WeakMap(), Cn = new WeakMap(), qg = new WeakSet(), _S = function(t, e) {
  const n = new ArrayBuffer(t * 4);
  p(this, Cc, new Uint8ClampedArray(n)), p(this, Cn, new Uint32Array(n)), e && e.length > 0 ? (o(this, Cn).set(e), o(this, Cn).fill(ES, e.length)) : o(this, Cn).fill(ES);
};
var ii, ri, kc, Mr, sd, Ua, Ha, Xt;
class oR {
  constructor(t, e = !1) {
    m(this, ii, {
      __proto__: null
    });
    m(this, ri, {
      __proto__: null,
      transform: [],
      moveText: [],
      sameLineText: [],
      [eh]: []
    });
    m(this, kc, /* @__PURE__ */ new Map());
    m(this, Mr, /* @__PURE__ */ new Set());
    m(this, sd, /* @__PURE__ */ new Map());
    m(this, Ua);
    m(this, Ha);
    m(this, Xt);
    p(this, Xt, t), e && (p(this, Ua, /* @__PURE__ */ new Map()), p(this, Ha, (n, r) => {
      Jx(o(this, Ua), r).dependencies.add(n);
    }));
  }
  get clipBox() {
    return o(this, Xt).clipBox;
  }
  growOperationsCount(t) {
    o(this, Xt).growOperationsCount(t);
  }
  save(t) {
    return p(this, ii, {
      __proto__: o(this, ii)
    }), p(this, ri, {
      __proto__: o(this, ri),
      transform: {
        __proto__: o(this, ri).transform
      },
      moveText: {
        __proto__: o(this, ri).moveText
      },
      sameLineText: {
        __proto__: o(this, ri).sameLineText
      },
      [eh]: {
        __proto__: o(this, ri)[eh]
      }
    }), o(this, Xt).save(t), this;
  }
  restore(t) {
    o(this, Xt).restore(t, o(this, Ha));
    const e = Object.getPrototypeOf(o(this, ii));
    return e === null ? this : (p(this, ii, e), p(this, ri, Object.getPrototypeOf(o(this, ri))), this);
  }
  recordOpenMarker(t) {
    return o(this, Xt).recordOpenMarker(t, o(this, Ha)), this;
  }
  getOpenMarker() {
    return o(this, Xt).getOpenMarker();
  }
  recordCloseMarker(t) {
    return o(this, Xt).recordCloseMarker(t, o(this, Ha)), this;
  }
  beginMarkedContent(t) {
    return o(this, Xt).beginMarkedContent(t), this;
  }
  endMarkedContent(t) {
    return o(this, Xt).endMarkedContent(t, o(this, Ha)), this;
  }
  pushBaseTransform(t) {
    return o(this, Xt).pushBaseTransform(t), this;
  }
  popBaseTransform() {
    return o(this, Xt).popBaseTransform(), this;
  }
  recordSimpleData(t, e) {
    return o(this, ii)[t] = e, this;
  }
  recordIncrementalData(t, e) {
    return o(this, ri)[t].push(e), this;
  }
  resetIncrementalData(t, e) {
    return o(this, ri)[t].length = 0, this;
  }
  recordNamedData(t, e) {
    return o(this, kc).set(t, e), this;
  }
  recordSimpleDataFromNamed(t, e, n) {
    o(this, ii)[t] = o(this, kc).get(e) ?? n;
  }
  recordFutureForcedDependency(t, e) {
    return this.recordIncrementalData(eh, e), this;
  }
  inheritSimpleDataAsFutureForcedDependencies(t) {
    for (const e of t)
      e in o(this, ii) && this.recordFutureForcedDependency(e, o(this, ii)[e]);
    return this;
  }
  inheritPendingDependenciesAsFutureForcedDependencies() {
    for (const t of o(this, Mr))
      this.recordFutureForcedDependency(eh, t);
    return this;
  }
  resetBBox(t) {
    return o(this, Xt).resetBBox(t), this;
  }
  recordClipBox(t, e, n, r, s, a) {
    return o(this, Xt).recordClipBox(t, e, n, r, s, a), this;
  }
  recordBBox(t, e, n, r, s, a) {
    return o(this, Xt).recordBBox(t, e, n, r, s, a), this;
  }
  recordCharacterBBox(t, e, n, r = 1, s = 0, a = 0, l) {
    const c = n.bbox;
    let u, h;
    if (c && (u = c[2] !== c[0] && c[3] !== c[1] && o(this, sd).get(n), u !== !1 && (h = [0, 0, 0, 0], V.axialAlignedBoundingBox(c, n.fontMatrix, h), (r !== 1 || s !== 0 || a !== 0) && rR(r, -r, s, a, h), u)))
      return this.recordBBox(t, e, h[0], h[2], h[1], h[3]);
    if (!l)
      return this.recordFullPageBBox(t);
    const d = l();
    return c && h && u === void 0 && (u = h[0] <= s - d.actualBoundingBoxLeft && h[2] >= s + d.actualBoundingBoxRight && h[1] <= a - d.actualBoundingBoxAscent && h[3] >= a + d.actualBoundingBoxDescent, o(this, sd).set(n, u), u) ? this.recordBBox(t, e, h[0], h[2], h[1], h[3]) : this.recordBBox(t, e, s - d.actualBoundingBoxLeft, s + d.actualBoundingBoxRight, a - d.actualBoundingBoxAscent, a + d.actualBoundingBoxDescent);
  }
  recordFullPageBBox(t) {
    return o(this, Xt).recordFullPageBBox(t), this;
  }
  getSimpleIndex(t) {
    return o(this, ii)[t];
  }
  recordDependencies(t, e) {
    const n = o(this, Mr), r = o(this, ii), s = o(this, ri);
    for (const a of e)
      a in o(this, ii) ? n.add(r[a]) : a in s && s[a].forEach(n.add, n);
    return this;
  }
  recordNamedDependency(t, e) {
    return o(this, kc).has(e) && o(this, Mr).add(o(this, kc).get(e)), this;
  }
  recordOperation(t, e = !1) {
    if (this.recordDependencies(t, [eh]), o(this, Ua)) {
      const r = Jx(o(this, Ua), t), {
        dependencies: s
      } = r;
      o(this, Mr).forEach(s.add, s), o(this, Xt)._savesStack.forEach(s.add, s), o(this, Xt)._markedContentStack.forEach(s.add, s), s.delete(t), r.isRenderingOperation = !0;
    }
    const n = !e && t === o(this, Xt)._pendingBBoxIdx;
    return o(this, Xt).recordOperation(t, e, [o(this, Mr), o(this, Xt)._savesStack, o(this, Xt)._markedContentStack]), n && o(this, Mr).clear(), this;
  }
  recordShowTextOperation(t, e = !1) {
    const n = Array.from(o(this, Mr));
    this.recordOperation(t, e), this.recordIncrementalData("sameLineText", t);
    for (const r of n)
      this.recordIncrementalData("sameLineText", r);
    return this;
  }
  bboxToClipBoxDropOperation(t, e = !1) {
    const n = !e && t === o(this, Xt)._pendingBBoxIdx;
    return o(this, Xt).bboxToClipBoxDropOperation(t), n && o(this, Mr).clear(), this;
  }
  take() {
    return o(this, sd).clear(), o(this, Xt).take();
  }
  takeDebugMetadata() {
    return o(this, Ua);
  }
}
ii = new WeakMap(), ri = new WeakMap(), kc = new WeakMap(), Mr = new WeakMap(), sd = new WeakMap(), Ua = new WeakMap(), Ha = new WeakMap(), Xt = new WeakMap();
var Yt, Ce, Ir, od, ad;
const __ = class __ {
  constructor(t, e, n) {
    m(this, Yt);
    m(this, Ce);
    m(this, Ir);
    m(this, od, 0);
    m(this, ad, 0);
    if (t instanceof __ && o(t, Ir) === !!n)
      return t;
    p(this, Yt, t), p(this, Ce, e), p(this, Ir, !!n);
  }
  get clipBox() {
    return o(this, Yt).clipBox;
  }
  growOperationsCount() {
    throw new Error("Unreachable");
  }
  save(t) {
    return Nt(this, ad)._++, o(this, Yt).save(o(this, Ce)), this;
  }
  restore(t) {
    return o(this, ad) > 0 && (o(this, Yt).restore(o(this, Ce)), Nt(this, ad)._--), this;
  }
  recordOpenMarker(t) {
    return Nt(this, od)._++, this;
  }
  getOpenMarker() {
    return o(this, od) > 0 ? o(this, Ce) : o(this, Yt).getOpenMarker();
  }
  recordCloseMarker(t) {
    return Nt(this, od)._--, this;
  }
  beginMarkedContent(t) {
    return this;
  }
  endMarkedContent(t) {
    return this;
  }
  pushBaseTransform(t) {
    return o(this, Yt).pushBaseTransform(t), this;
  }
  popBaseTransform() {
    return o(this, Yt).popBaseTransform(), this;
  }
  recordSimpleData(t, e) {
    return o(this, Yt).recordSimpleData(t, o(this, Ce)), this;
  }
  recordIncrementalData(t, e) {
    return o(this, Yt).recordIncrementalData(t, o(this, Ce)), this;
  }
  resetIncrementalData(t, e) {
    return o(this, Yt).resetIncrementalData(t, o(this, Ce)), this;
  }
  recordNamedData(t, e) {
    return this;
  }
  recordSimpleDataFromNamed(t, e, n) {
    return o(this, Yt).recordSimpleDataFromNamed(t, e, o(this, Ce)), this;
  }
  recordFutureForcedDependency(t, e) {
    return o(this, Yt).recordFutureForcedDependency(t, o(this, Ce)), this;
  }
  inheritSimpleDataAsFutureForcedDependencies(t) {
    return o(this, Yt).inheritSimpleDataAsFutureForcedDependencies(t), this;
  }
  inheritPendingDependenciesAsFutureForcedDependencies() {
    return o(this, Yt).inheritPendingDependenciesAsFutureForcedDependencies(), this;
  }
  resetBBox(t) {
    return o(this, Ir) || o(this, Yt).resetBBox(o(this, Ce)), this;
  }
  recordClipBox(t, e, n, r, s, a) {
    return o(this, Ir) || o(this, Yt).recordClipBox(o(this, Ce), e, n, r, s, a), this;
  }
  recordBBox(t, e, n, r, s, a) {
    return o(this, Ir) || o(this, Yt).recordBBox(o(this, Ce), e, n, r, s, a), this;
  }
  recordCharacterBBox(t, e, n, r, s, a, l) {
    return o(this, Ir) || o(this, Yt).recordCharacterBBox(o(this, Ce), e, n, r, s, a, l), this;
  }
  recordFullPageBBox(t) {
    return o(this, Ir) || o(this, Yt).recordFullPageBBox(o(this, Ce)), this;
  }
  getSimpleIndex(t) {
    return o(this, Yt).getSimpleIndex(t);
  }
  recordDependencies(t, e) {
    return o(this, Yt).recordDependencies(o(this, Ce), e), this;
  }
  recordNamedDependency(t, e) {
    return o(this, Yt).recordNamedDependency(o(this, Ce), e), this;
  }
  recordOperation(t) {
    return o(this, Yt).recordOperation(o(this, Ce), !0), this;
  }
  recordShowTextOperation(t) {
    return o(this, Yt).recordShowTextOperation(o(this, Ce), !0), this;
  }
  bboxToClipBoxDropOperation(t) {
    return o(this, Ir) || o(this, Yt).bboxToClipBoxDropOperation(o(this, Ce), !0), this;
  }
  take() {
    throw new Error("Unreachable");
  }
  takeDebugMetadata() {
    throw new Error("Unreachable");
  }
};
Yt = new WeakMap(), Ce = new WeakMap(), Ir = new WeakMap(), od = new WeakMap(), ad = new WeakMap();
let og = __;
const Qi = {
  stroke: ["path", "transform", "filter", "strokeColor", "strokeAlpha", "lineWidth", "lineCap", "lineJoin", "miterLimit", "dash"],
  fill: ["path", "transform", "filter", "fillColor", "fillAlpha", "globalCompositeOperation", "SMask"],
  imageXObject: ["transform", "SMask", "filter", "fillAlpha", "strokeAlpha", "globalCompositeOperation"],
  rawFillPath: ["filter", "fillColor", "fillAlpha"],
  showText: ["transform", "leading", "charSpacing", "wordSpacing", "hScale", "textRise", "moveText", "textMatrix", "font", "fontObj", "filter", "fillColor", "textRenderingMode", "SMask", "fillAlpha", "strokeAlpha", "globalCompositeOperation", "sameLineText"],
  transform: ["transform"],
  transformAndFill: ["transform", "filter", "fillColor"]
};
var Tc, Pc, Mc, Ic, Dc, Qg;
const Bp = class Bp {
  constructor(t) {
    m(this, Tc);
    m(this, Pc);
    m(this, Mc, 4);
    m(this, Ic, 0);
    m(this, Dc, new (o(Bp, Qg))(o(this, Mc) * 6));
    p(this, Tc, t.width), p(this, Pc, t.height);
  }
  record(t, e, n, r) {
    if (o(this, Ic) === o(this, Mc)) {
      p(this, Mc, o(this, Mc) * 2);
      const l = new (o(Bp, Qg))(o(this, Mc) * 6);
      l.set(o(this, Dc)), p(this, Dc, l);
    }
    const s = Jt(t);
    let a;
    if (r[0] !== 1 / 0) {
      const l = js.slice();
      V.axialAlignedBoundingBox([0, -n, e, 0], s, l);
      const c = V.intersect(r, l);
      if (!c)
        return;
      const [u, h, d, f] = c;
      if (u !== l[0] || h !== l[1] || d !== l[2] || f !== l[3]) {
        const g = Math.atan2(s[1], s[0]), v = Math.abs(Math.sin(g)), b = Math.abs(Math.cos(g));
        if (v < 1e-6 || b < 1e-6 || Math.abs(v - b) < 1e-6)
          a = [u, h, u, f, d, h];
        else {
          const E = d - u, w = f - h, A = v * v, S = b * b, x = b * v, T = S - A, k = (w * S - E * x) / T, P = (w * x - E * A) / T;
          a = [u + P, h, u, h + k, d, f - k];
        }
      }
    }
    a || (a = [0, -n, 0, 0, e, -n], V.applyTransform(a, s, 0), V.applyTransform(a, s, 2), V.applyTransform(a, s, 4)), a[0] /= o(this, Tc), a[1] /= o(this, Pc), a[2] /= o(this, Tc), a[3] /= o(this, Pc), a[4] /= o(this, Tc), a[5] /= o(this, Pc), o(this, Dc).set(a, o(this, Ic) * 6), Nt(this, Ic)._++;
  }
  take() {
    return o(this, Dc).subarray(0, o(this, Ic) * 6);
  }
};
Tc = new WeakMap(), Pc = new WeakMap(), Mc = new WeakMap(), Ic = new WeakMap(), Dc = new WeakMap(), Qg = new WeakMap(), m(Bp, Qg, zt.isFloat16ArraySupported ? Float16Array : Float32Array);
let xS = Bp;
function aR(i, t, {
  recordOperations: e = !1,
  recordImages: n = !1,
  recordDebugMetadata: r = !1
}) {
  const s = e || n ? new sR(i, t) : null;
  return {
    dependencyTracker: e ? new oR(s, r) : s,
    imagesTracker: n ? new xS(i) : null
  };
}
function jP({
  src: i,
  srcPos: t = 0,
  dest: e,
  width: n,
  height: r,
  nonBlackColor: s = 4294967295,
  inverseDecode: a = !1
}) {
  const l = zt.isLittleEndian ? 4278190080 : 255, [c, u] = a ? [s, l] : [l, s], h = n >> 3, d = n & 7, f = c ^ u, g = i.length;
  e = new Uint32Array(e.buffer);
  let v = 0;
  for (let b = 0; b < r; ++b) {
    for (const w = t + h; t < w; ++t, v += 8) {
      const A = i[t];
      e[v] = c ^ -(A >> 7 & 1) & f, e[v + 1] = c ^ -(A >> 6 & 1) & f, e[v + 2] = c ^ -(A >> 5 & 1) & f, e[v + 3] = c ^ -(A >> 4 & 1) & f, e[v + 4] = c ^ -(A >> 3 & 1) & f, e[v + 5] = c ^ -(A >> 2 & 1) & f, e[v + 6] = c ^ -(A >> 1 & 1) & f, e[v + 7] = c ^ -(A & 1) & f;
    }
    if (d === 0)
      continue;
    const E = t < g ? i[t++] : 255;
    for (let w = 0; w < d; ++w, ++v)
      e[v] = c ^ -(E >> 7 - w & 1) & f;
  }
  return {
    srcPos: t,
    destPos: v
  };
}
function lR({
  src: i,
  srcPos: t = 0,
  dest: e,
  destPos: n = 0,
  width: r,
  height: s
}) {
  let a = 0;
  const l = r * s * 3, c = i.byteOffset + t, u = c % 4 === 0 ? Math.floor(ee(i.length - t, 0, l) / 4) : 0, h = u > 0 ? new Uint32Array(i.buffer, c, u) : null, d = zt.isLittleEndian ? 4278190080 : 255;
  if (zt.isLittleEndian) {
    for (; a < u - 2; a += 3, n += 4) {
      const f = h[a], g = h[a + 1], v = h[a + 2];
      e[n] = f | d, e[n + 1] = f >>> 24 | g << 8 | d, e[n + 2] = g >>> 16 | v << 16 | d, e[n + 3] = v >>> 8 | d;
    }
    for (let f = t + a * 4, g = t + l; f < g; f += 3)
      e[n++] = i[f] | i[f + 1] << 8 | i[f + 2] << 16 | d;
  } else {
    for (; a < u - 2; a += 3, n += 4) {
      const f = h[a], g = h[a + 1], v = h[a + 2];
      e[n] = f | d, e[n + 1] = f << 24 | g >>> 8 | d, e[n + 2] = g << 16 | v >>> 16 | d, e[n + 3] = v << 8 | d;
    }
    for (let f = t + a * 4, g = t + l; f < g; f += 3)
      e[n++] = i[f] << 24 | i[f + 1] << 16 | i[f + 2] << 8 | d;
  }
  return {
    srcPos: t + l,
    destPos: n
  };
}
const Ve = {
  FILL: "Fill",
  STROKE: "Stroke",
  SHADING: "Shading"
};
function kv(i, t) {
  if (!t)
    return;
  const e = t[2] - t[0], n = t[3] - t[1], r = new Path2D();
  r.rect(t[0], t[1], e, n), i.clip(r);
}
class h_ {
  constructor() {
    D(this, "matrix", null);
  }
  isModifyingCurrentTransform() {
    return !1;
  }
  getPattern() {
    Dt("Abstract method `getPattern` called.");
  }
}
class cR extends h_ {
  constructor(t) {
    super(), this._type = t[1], this._bbox = t[2], this._colorStops = t[3], this._p0 = t[4], this._p1 = t[5], this._r0 = t[6], this._r1 = t[7];
  }
  isOriginBased() {
    return this._p0[0] === 0 && this._p0[1] === 0 && (!this.isRadial() || this._p1[0] === 0 && this._p1[1] === 0);
  }
  isRadial() {
    return this._type === "radial";
  }
  areConic() {
    if (!this.isRadial())
      return !1;
    const t = Math.hypot(this._p0[0] - this._p1[0], this._p0[1] - this._p1[1]);
    return t + this._r1 > this._r0 && t + this._r0 > this._r1;
  }
  _createGradient(t, e = null) {
    let n, r = this._p0, s = this._p1;
    if (e && (r = r.slice(), s = s.slice(), V.applyTransform(r, e), V.applyTransform(s, e)), this._type === "axial")
      n = t.createLinearGradient(r[0], r[1], s[0], s[1]);
    else if (this._type === "radial") {
      let a = this._r0, l = this._r1;
      if (e) {
        const c = new Float32Array(2);
        V.singularValueDecompose2dScale(e, c), a *= c[0], l *= c[0];
      }
      n = t.createRadialGradient(r[0], r[1], a, s[0], s[1], l);
    }
    for (const a of this._colorStops)
      n.addColorStop(a[0], a[1]);
    return n;
  }
  _createReversedGradient(t, e = null) {
    let n = this._p1, r = this._p0;
    e && (n = n.slice(), r = r.slice(), V.applyTransform(n, e), V.applyTransform(r, e));
    let s = this._r1, a = this._r0;
    if (e) {
      const u = new Float32Array(2);
      V.singularValueDecompose2dScale(e, u), s *= u[0], a *= u[0];
    }
    const l = t.createRadialGradient(n[0], n[1], s, r[0], r[1], a), c = this._colorStops.map(([u, h]) => [1 - u, h]).reverse();
    for (const [u, h] of c)
      l.addColorStop(u, h);
    return l;
  }
  _createRasterPattern(t, e, n, r, s, a) {
    const l = Math.ceil(r[2] - r[0]) || 1, c = Math.ceil(r[3] - r[1]) || 1, u = e.canvasFactory.create(l, c), h = u.context;
    h.clearRect(0, 0, l, c), h.beginPath(), h.rect(0, 0, l, c), h.translate(-r[0], -r[1]), n = V.transform(n, [1, 0, 0, 1, r[0], r[1]]), h.transform(...s), kv(h, this._bbox), this.areConic() && (h.fillStyle = this._createReversedGradient(h), h.fill()), h.fillStyle = this._createGradient(h), h.fill(), a == null || a.applyToCanvas(h);
    const d = t.createPattern(u.canvas, "no-repeat");
    return e.canvasFactory.destroy(u), d.setTransform(new DOMMatrix(n)), d;
  }
  getPattern(t, e, n, r) {
    const s = e.current.transferMapsFallback;
    if (r === Ve.STROKE || r === Ve.FILL) {
      if (this.isOriginBased() && !s) {
        let c = V.transform(n, e.baseTransform);
        this.matrix && (c = V.transform(c, this.matrix));
        const u = 1e-3, h = Math.hypot(c[0], c[1]), d = Math.hypot(c[2], c[3]), f = (c[0] * c[2] + c[1] * c[3]) / (h * d);
        if (Math.abs(f) < u)
          if (this.isRadial()) {
            if (Math.abs(h - d) < u)
              return this._createGradient(t, c);
          } else
            return this._createGradient(t, c);
      }
      const a = e.current.getClippedPathBoundingBox(r, Jt(t)) || [0, 0, 0, 0], l = this.matrix ? V.transform(e.baseTransform, this.matrix) : e.baseTransform;
      return this._createRasterPattern(t, e, n, a, l, s);
    }
    return s && n ? this._createRasterPattern(t, e, n, e.current.clipBox, Jt(t), s) : (this.areConic() && (t.save(), kv(t, this._bbox), t.fillStyle = this._createReversedGradient(t), t.fillRect(-1e10, -1e10, 2e10, 2e10), t.restore()), kv(t, this._bbox), this._createGradient(t));
  }
}
function uR(i, t, e, n, r, s, a, l) {
  const c = t.coords, u = t.colors, h = i.data, d = i.width * 4;
  let f;
  c[e * 2 + 1] > c[n * 2 + 1] && (f = e, e = n, n = f, f = s, s = a, a = f), c[n * 2 + 1] > c[r * 2 + 1] && (f = n, n = r, r = f, f = a, a = l, l = f), c[e * 2 + 1] > c[n * 2 + 1] && (f = e, e = n, n = f, f = s, s = a, a = f);
  const g = (c[e * 2] + t.offsetX) * t.scaleX, v = (c[e * 2 + 1] + t.offsetY) * t.scaleY, b = (c[n * 2] + t.offsetX) * t.scaleX, E = (c[n * 2 + 1] + t.offsetY) * t.scaleY, w = (c[r * 2] + t.offsetX) * t.scaleX, A = (c[r * 2 + 1] + t.offsetY) * t.scaleY;
  if (v >= A)
    return;
  const S = u[s * 4], x = u[s * 4 + 1], T = u[s * 4 + 2], k = u[a * 4], P = u[a * 4 + 1], _ = u[a * 4 + 2], C = u[l * 4], M = u[l * 4 + 1], R = u[l * 4 + 2], N = Math.round(v), H = Math.round(A);
  let Q, lt, j, z, B, F, X, O;
  for (let I = N; I <= H; I++) {
    if (I < E) {
      const rt = I < v ? 0 : (v - I) / (v - E);
      Q = g - (g - b) * rt, lt = S - (S - k) * rt, j = x - (x - P) * rt, z = T - (T - _) * rt;
    } else {
      let rt;
      I > A ? rt = 1 : E === A ? rt = 0 : rt = (E - I) / (E - A), Q = b - (b - w) * rt, lt = k - (k - C) * rt, j = P - (P - M) * rt, z = _ - (_ - R) * rt;
    }
    let L;
    I < v ? L = 0 : I > A ? L = 1 : L = (v - I) / (v - A), B = g - (g - w) * L, F = S - (S - C) * L, X = x - (x - M) * L, O = T - (T - R) * L;
    const tt = Math.round(Math.min(Q, B)), st = Math.round(Math.max(Q, B));
    let K = d * I + tt * 4;
    for (let rt = tt; rt <= st; rt++)
      L = (Q - rt) / (Q - B), L < 0 ? L = 0 : L > 1 && (L = 1), h[K++] = lt - (lt - F) * L | 0, h[K++] = j - (j - X) * L | 0, h[K++] = z - (z - O) * L | 0, h[K++] = 255;
  }
}
class hR extends h_ {
  constructor(t) {
    super(), this._posData = t[2], this._colData = t[3], this._vertexCount = t[4], this._bounds = t[5], this._bbox = t[6], this._background = t[7], Z2();
  }
  _createMeshCanvas(t, e, n, r = null) {
    const c = Math.floor(this._bounds[0]), u = Math.floor(this._bounds[1]), h = Math.ceil(this._bounds[2]) - c, d = Math.ceil(this._bounds[3]) - u, f = Math.min(Math.ceil(Math.abs(h * t[0] * 1.1)), 3e3) || 1, g = Math.min(Math.ceil(Math.abs(d * t[1] * 1.1)), 3e3) || 1, v = h ? h / f : 1, b = d ? d / g : 1, E = {
      coords: this._posData,
      colors: this._colData,
      offsetX: -c,
      offsetY: -u,
      scaleX: 1 / v,
      scaleY: 1 / b
    }, w = f + 2 * 2, A = g + 2 * 2, S = n.create(w, A);
    if (OP() && this._vertexCount > 48)
      S.context.drawImage(J2(this._posData, this._colData, this._vertexCount, E, e, w, A, 2), 0, 0);
    else {
      const x = S.context.createImageData(f, g);
      if (e) {
        const T = x.data;
        for (let k = 0, P = T.length; k < P; k += 4)
          T[k] = e[0], T[k + 1] = e[1], T[k + 2] = e[2], T[k + 3] = 255;
      }
      for (let T = 0, k = this._vertexCount; T < k; T += 3)
        uR(x, E, T, T + 1, T + 2, T, T + 1, T + 2);
      S.context.putImageData(x, 2, 2);
    }
    return r == null || r.applyToCanvas(S.context), {
      canvas: S.canvas,
      offsetX: c - 2 * v,
      offsetY: u - 2 * b,
      scaleX: v,
      scaleY: b
    };
  }
  isModifyingCurrentTransform() {
    return !0;
  }
  getPattern(t, e, n, r) {
    kv(t, this._bbox);
    const s = new Float32Array(2);
    if (r === Ve.SHADING)
      V.singularValueDecompose2dScale(Jt(t), s);
    else if (this.matrix) {
      V.singularValueDecompose2dScale(this.matrix, s);
      const [c, u] = s;
      V.singularValueDecompose2dScale(e.baseTransform, s), s[0] *= c, s[1] *= u;
    } else
      V.singularValueDecompose2dScale(e.baseTransform, s);
    const a = this._createMeshCanvas(s, r === Ve.SHADING ? null : this._background, e.canvasFactory, e.current.transferMapsFallback);
    r !== Ve.SHADING && (t.setTransform(...e.baseTransform), this.matrix && t.transform(...this.matrix)), t.translate(a.offsetX, a.offsetY), t.scale(a.scaleX, a.scaleY);
    const l = t.createPattern(a.canvas, "no-repeat");
    return e.canvasFactory.destroy(a), l;
  }
}
class dR extends h_ {
  getPattern() {
    return "hotpink";
  }
}
function fR(i) {
  switch (i[0]) {
    case "RadialAxial":
      return new cR(i);
    case "Mesh":
      return new hR(i);
    case "Dummy":
      return new dR();
  }
  throw new Error(`Unknown IR type: ${i[0]}`);
}
const tC = {
  COLORED: 1,
  UNCOLORED: 2
}, ow = class ow {
  constructor(t, e, n, r) {
    this.color = t[1], this.operatorList = t[2], this.matrix = t[3], this.bbox = t[4], this.xstep = t[5], this.ystep = t[6], this.paintType = t[7], this.tilingType = t[8], this.needsIsolation = t[9] ?? !0, this.ctx = e, this.canvasGraphicsFactory = n, this.baseTransform = r, this.patternBaseMatrix = this.matrix ? V.transform(r, this.matrix) : r;
  }
  canSkipPatternCanvas([t, e, n, r]) {
    const [s, a, l, c] = this.bbox, u = Math.abs(this.xstep), h = Math.abs(this.ystep);
    if (t > u + 1e-6 || e > h + 1e-6)
      return null;
    const d = Math.floor((n - l) / u) + 1, f = Math.ceil((n + t - s) / u) - 1, g = Math.floor((r - c) / h) + 1, v = Math.ceil((r + e - a) / h) - 1;
    return f <= d && v <= g ? [d, g] : null;
  }
  updatePatternDims(t, e) {
    const n = js.slice();
    V.axialAlignedBoundingBox(t, V.inverseTransform(this.patternBaseMatrix), n), e[0] = n[2] - n[0], e[1] = n[3] - n[1], e[2] = n[0], e[3] = n[1];
  }
  _renderTileCanvas(t, e, n, r) {
    var f, g;
    const [s, a, l, c] = this.bbox, u = t.canvasFactory.create(n.size, r.size), h = u.context, d = this.canvasGraphicsFactory.createCanvasGraphics(h, e);
    return d.groupLevel = t.groupLevel, d.current.transferMapsFallback = t.current.transferMapsFallback, this.setFillAndStrokeStyleToContext(d, this.paintType, this.color), h.translate(-n.scale * s, -r.scale * a), d.transform(0, n.scale, 0, 0, r.scale, 0, 0), h.save(), (f = d.dependencyTracker) == null || f.save(), this.clipBbox(d, s, a, l, c), d.baseTransform = Jt(d.ctx), d.executeOperatorList(this.operatorList), d.endDrawing(), (g = d.dependencyTracker) == null || g.restore(), h.restore(), u;
  }
  _getCombinedScales() {
    const t = new Float32Array(2);
    V.singularValueDecompose2dScale(this.matrix, t);
    const [e, n] = t;
    return V.singularValueDecompose2dScale(this.baseTransform, t), [e * t[0], n * t[1]];
  }
  drawPattern(t, e, n = !1, [r, s], a) {
    const [l, c, u, h] = this.bbox, d = t.dependencyTracker;
    d && (t.dependencyTracker = new og(d, a));
    try {
      if (t.save(), n ? t.ctx.clip(e, "evenodd") : t.ctx.clip(e), t.ctx.setTransform(...this.patternBaseMatrix), t.ctx.translate(r * this.xstep, s * this.ystep), this.needsIsolation || t.ctx.globalAlpha !== 1 || t.ctx.globalCompositeOperation !== "source-over" || t.inSMaskMode) {
        const f = u - l, g = h - c, [v, b] = this._getCombinedScales(), E = this.getSizeAndScale(f, this.ctx.canvas.width, v), w = this.getSizeAndScale(g, this.ctx.canvas.height, b), A = this._renderTileCanvas(t, a, E, w);
        t.ctx.drawImage(A.canvas, l, c, f, g), t.canvasFactory.destroy(A);
      } else
        t.resetGraphicsState(), this.setFillAndStrokeStyleToContext(t, this.paintType, this.color), this.clipBbox(t, l, c, u, h), t.baseTransformStack.push(t.baseTransform), t.baseTransform = Jt(t.ctx), t.executeOperatorList(this.operatorList), t.baseTransform = t.baseTransformStack.pop();
      t.restore();
    } finally {
      d && (t.dependencyTracker = d);
    }
  }
  createPatternCanvas(t, e) {
    const [n, r, s, a] = this.bbox, l = s - n, c = a - r;
    let {
      xstep: u,
      ystep: h
    } = this;
    u = Math.abs(u), h = Math.abs(h), Qw("TilingType: " + this.tilingType);
    const [d, f] = this._getCombinedScales();
    let g = l, v = c, b = !1, E = !1;
    Math.ceil(u * d) >= Math.ceil(l * d) ? g = u : b = !0, Math.ceil(h * f) >= Math.ceil(c * f) ? v = h : E = !0;
    const w = this.getSizeAndScale(g, this.ctx.canvas.width, d), A = this.getSizeAndScale(v, this.ctx.canvas.height, f), S = this._renderTileCanvas(t, e, w, A);
    if (b || E) {
      const x = S.canvas;
      b && (g = u), E && (v = h);
      const T = this.getSizeAndScale(g, this.ctx.canvas.width, d), k = this.getSizeAndScale(v, this.ctx.canvas.height, f), P = T.size, _ = k.size, C = t.canvasFactory.create(P, _), M = C.context, R = b ? Math.min(Math.floor(l / u), Math.ceil(x.width / P)) : 0, N = E ? Math.min(Math.floor(c / h), Math.ceil(x.height / _)) : 0;
      let H = x, Q = null;
      if (E) {
        Q = t.canvasFactory.create(x.width, _);
        const lt = Q.context;
        for (let j = N; j >= 0; j--)
          lt.drawImage(x, 0, _ * j, x.width, _, 0, 0, x.width, _);
        H = Q.canvas;
      }
      for (let lt = R; lt >= 0; lt--)
        M.drawImage(H, P * lt, 0, P, _, 0, 0, P, _);
      return Q && t.canvasFactory.destroy(Q), t.canvasFactory.destroy(S), {
        canvas: C.canvas,
        canvasEntry: C,
        scaleX: T.scale,
        scaleY: k.scale,
        offsetX: n,
        offsetY: r
      };
    }
    return {
      canvas: S.canvas,
      canvasEntry: S,
      scaleX: w.scale,
      scaleY: A.scale,
      offsetX: n,
      offsetY: r
    };
  }
  getSizeAndScale(t, e, n) {
    const r = Math.max(ow.MAX_PATTERN_SIZE, e);
    let s = Math.ceil(t * n);
    return s >= r ? s = r : n = s / t, {
      scale: n,
      size: s
    };
  }
  clipBbox(t, e, n, r, s) {
    const a = r - e, l = s - n, c = new Path2D();
    c.rect(e, n, a, l), V.axialAlignedBoundingBox([e, n, r, s], Jt(t.ctx), t.current.minMax), t.ctx.clip(c), t.current.updateClipFromPath();
  }
  setFillAndStrokeStyleToContext(t, e, n) {
    var a;
    switch (e) {
      case tC.COLORED:
        n = "#000000";
        break;
      case tC.UNCOLORED:
        break;
      default:
        throw new _2(`Unsupported paint type: ${e}`);
    }
    const {
      ctx: r,
      current: s
    } = t;
    s.patternFill = s.patternStroke = !1, r.fillStyle = r.strokeStyle = ((a = s.transferMapsFallback) == null ? void 0 : a.applyToColor(n)) ?? n, s.fillColor = s.strokeColor = n;
  }
  isModifyingCurrentTransform() {
    return !1;
  }
  getPattern(t, e, n, r, s) {
    const a = r !== Ve.SHADING ? V.transform(n, this.patternBaseMatrix) : n, l = this.createPatternCanvas(e, s);
    let c = new DOMMatrix(a);
    c = c.translate(l.offsetX, l.offsetY), c = c.scale(1 / l.scaleX, 1 / l.scaleY);
    const u = t.createPattern(l.canvas, "repeat");
    return e.canvasFactory.destroy(l.canvasEntry), u.setTransform(c), u;
  }
};
D(ow, "MAX_PATTERN_SIZE", 3e3);
let Rp = ow;
const pR = 16, gR = 100, mR = 15, eC = 10, ai = 16, Bi = new Float32Array(2);
function nC(i, t) {
  if (i._removeMirroring)
    throw new Error("Context is already forwarding operations.");
  const e = /* @__PURE__ */ new Map();
  for (const n of ["save", "restore", "rotate", "scale", "translate", "transform", "setTransform", "resetTransform", "clip", "moveTo", "lineTo", "bezierCurveTo", "quadraticCurveTo", "arc", "arcTo", "ellipse", "rect", "roundRect", "closePath", "beginPath"]) {
    const r = i[n];
    typeof r != "function" || typeof t[n] != "function" || (e.set(n, r), i[n] = function(...s) {
      return t[n](...s), r.apply(this, s);
    });
  }
  i._removeMirroring = () => {
    for (const [n, r] of e)
      i[n] = r;
    delete i._removeMirroring;
  };
}
function Jy(i, t, e, n, r, s, a, l, c, u) {
  const [h, d, f, g, v, b] = Jt(i);
  if (d === 0 && f === 0) {
    const A = a * h + v, S = Math.round(A), x = l * g + b, T = Math.round(x), k = (a + c) * h + v, P = Math.abs(Math.round(k) - S) || 1, _ = (l + u) * g + b, C = Math.abs(Math.round(_) - T) || 1;
    return i.setTransform(Math.sign(h), 0, 0, Math.sign(g), S, T), i.drawImage(t, e, n, r, s, 0, 0, P, C), i.setTransform(h, d, f, g, v, b), [P, C];
  }
  if (h === 0 && g === 0) {
    const A = l * f + v, S = Math.round(A), x = a * d + b, T = Math.round(x), k = (l + u) * f + v, P = Math.abs(Math.round(k) - S) || 1, _ = (a + c) * d + b, C = Math.abs(Math.round(_) - T) || 1;
    return i.setTransform(0, Math.sign(d), Math.sign(f), 0, S, T), i.drawImage(t, e, n, r, s, 0, 0, C, P), i.setTransform(h, d, f, g, v, b), [C, P];
  }
  i.drawImage(t, e, n, r, s, a, l, c, u);
  const E = Math.hypot(h, d), w = Math.hypot(f, g);
  return [E * c, w * u];
}
class jA {
  constructor(t, e) {
    D(this, "alphaIsShape", !1);
    D(this, "fontSize", 0);
    D(this, "fontSizeScale", 1);
    D(this, "textMatrix", null);
    D(this, "textMatrixScale", 1);
    D(this, "fontMatrix", Vb);
    D(this, "leading", 0);
    D(this, "x", 0);
    D(this, "y", 0);
    D(this, "lineX", 0);
    D(this, "lineY", 0);
    D(this, "charSpacing", 0);
    D(this, "wordSpacing", 0);
    D(this, "textHScale", 1);
    D(this, "textRenderingMode", Ue.FILL);
    D(this, "textRise", 0);
    D(this, "fillColor", "#000000");
    D(this, "strokeColor", "#000000");
    D(this, "tilingPatternDims", null);
    D(this, "patternFill", !1);
    D(this, "patternStroke", !1);
    D(this, "fillAlpha", 1);
    D(this, "strokeAlpha", 1);
    D(this, "lineWidth", 1);
    D(this, "activeSMask", null);
    D(this, "transferMaps", "none");
    D(this, "transferMapsFallback", null);
    D(this, "minMax", ec.slice());
    this.clipBox = new Float32Array([0, 0, t, e]);
  }
  clone() {
    var e;
    const t = Object.create(this);
    return t.clipBox = this.clipBox.slice(), t.minMax = this.minMax.slice(), t.tilingPatternDims = (e = this.tilingPatternDims) == null ? void 0 : e.slice(), t;
  }
  getPathBoundingBox(t = Ve.FILL, e = null) {
    const n = this.minMax.slice();
    if (t === Ve.STROKE) {
      e || Dt("Stroke bounding box must include transform."), V.singularValueDecompose2dScale(e, Bi);
      const r = Bi[0] * this.lineWidth / 2, s = Bi[1] * this.lineWidth / 2;
      n[0] -= r, n[1] -= s, n[2] += r, n[3] += s;
    }
    return n;
  }
  updateClipFromPath() {
    const t = V.intersect(this.clipBox, this.getPathBoundingBox());
    this.startNewPathAndClipBox(t || [0, 0, 0, 0]);
  }
  isEmptyClip() {
    return this.minMax[0] === 1 / 0;
  }
  startNewPathAndClipBox(t) {
    this.clipBox.set(t, 0), this.minMax.set(ec, 0);
  }
  getClippedPathBoundingBox(t = Ve.FILL, e = null) {
    return V.intersect(this.clipBox, this.getPathBoundingBox(t, e));
  }
}
function iC(i, t) {
  const {
    width: e,
    height: n,
    kind: r
  } = t, s = n % ai, a = (n - s) / ai, l = s === 0 ? a : a + 1, c = i.createImageData(e, ai);
  let u = 0;
  const h = t.data, d = c.data;
  let f;
  if (r === yv.GRAYSCALE_1BPP)
    for (f = 0; f < l; f++)
      ({
        srcPos: u
      } = jP({
        src: h,
        srcPos: u,
        dest: d,
        width: e,
        height: f < a ? ai : s
      })), i.putImageData(c, 0, f * ai);
  else if (r === yv.RGBA_32BPP) {
    let g = 0, v = e * ai * 4;
    for (f = 0; f < a; f++)
      d.set(h.subarray(u, u + v)), u += v, i.putImageData(c, 0, g), g += ai;
    f < l && (v = e * s * 4, d.set(h.subarray(u, u + v)), i.putImageData(c, 0, g));
  } else if (r === yv.RGB_24BPP)
    for (f = 0; f < l; f++)
      ({
        srcPos: u
      } = lR({
        src: h,
        srcPos: u,
        dest: new Uint32Array(d.buffer),
        width: e,
        height: f < a ? ai : s
      })), i.putImageData(c, 0, f * ai);
  else
    throw new Error(`bad image kind: ${r}`);
}
function rC(i, t) {
  if (t.bitmap) {
    i.drawImage(t.bitmap, 0, 0);
    return;
  }
  const {
    width: e,
    height: n
  } = t, r = n % ai, s = (n - r) / ai, a = r === 0 ? s : s + 1, l = i.createImageData(e, ai);
  let c = 0;
  const u = t.data, h = l.data;
  for (let d = 0; d < a; d++)
    ({
      srcPos: c
    } = jP({
      src: u,
      srcPos: c,
      dest: h,
      width: e,
      height: d < s ? ai : r,
      nonBlackColor: 0
    })), i.putImageData(l, 0, d * ai);
}
function jl(i, t) {
  const e = ["strokeStyle", "fillStyle", "fillRule", "globalAlpha", "lineWidth", "lineCap", "lineJoin", "miterLimit", "globalCompositeOperation", "font", "filter"];
  for (const n of e)
    i[n] !== void 0 && (t[n] = i[n]);
  i.setLineDash !== void 0 && (t.setLineDash(i.getLineDash()), t.lineDashOffset = i.lineDashOffset);
}
function UP(i, t) {
  var e;
  (e = i.setAttribute) == null || e.call(i, "data-canvas-name", t), i._pdfjsCanvasName = t;
}
function yR(i) {
  return i._pdfjsCanvasName ?? null;
}
function tv(i) {
  i.strokeStyle = i.fillStyle = "#000000", i.fillRule = "nonzero", i.globalAlpha = 1, i.lineWidth = 1, i.lineCap = "butt", i.lineJoin = "miter", i.miterLimit = 10, i.globalCompositeOperation = "source-over", i.font = "10px sans-serif", i.setLineDash !== void 0 && (i.setLineDash([]), i.lineDashOffset = 0);
  const {
    filter: t
  } = i;
  t !== "none" && t !== "" && (i.filter = "none");
}
var ld;
class vR {
  constructor(t) {
    m(this, ld);
    const [e, n = e, r = e] = t, s = V.identity0to256Map.slice();
    p(this, ld, [e || s, n || s, r || s]);
  }
  applyToColor(t) {
    if (typeof t != "string" || !t.startsWith("#"))
      return t;
    const [e, n, r] = Bf(t), [s, a, l] = o(this, ld);
    return V.makeHexColor(s[e], a[n], l[r]);
  }
  applyToImageData({
    data: t
  }) {
    const [e, n, r] = o(this, ld);
    for (let s = 0, a = t.length; s < a; s += 4)
      t[s] = e[t[s]], t[s + 1] = n[t[s + 1]], t[s + 2] = r[t[s + 2]];
  }
  applyToCanvas(t) {
    const {
      width: e,
      height: n
    } = t.canvas, r = t.getImageData(0, 0, e, n);
    this.applyToImageData(r), t.putImageData(r, 0, 0);
  }
}
ld = new WeakMap();
function sC(i, t, e) {
  if (t)
    return !0;
  V.singularValueDecompose2dScale(i, Bi);
  const n = Math.fround(e * Ol.PDF_TO_CSS_UNITS);
  return Bi[0] <= n && Bi[1] <= n;
}
const wR = ["butt", "round", "square"], AR = ["miter", "round", "bevel"], bR = {}, oC = {};
var aw, lw, Ai, $a, Oc, Rc, Lc, Fc, Nc, Bc, zc, ws, J, CS, kS, TS, PS, MS, Qn, Sn, IS, op, ap, HP, Tv;
const to = class to {
  constructor(t, e, n, r, s, {
    optionalContentConfig: a,
    markedContentStack: l = null,
    pixelRatio: c = $i.pixelRatio
  }, u, h, d, f) {
    m(this, J);
    m(this, Ai, 0);
    m(this, $a, 0);
    m(this, Oc, null);
    m(this, Rc, null);
    m(this, Lc, null);
    m(this, Fc, null);
    m(this, Nc, 1);
    m(this, Bc);
    m(this, zc, null);
    m(this, ws, []);
    this.ctx = t, this.current = new jA(this.ctx.canvas.width, this.ctx.canvas.height), this.stateStack = [], this.pendingClip = null, this.pendingEOFill = !1, this.commonObjs = e, this.objs = n, this.canvasFactory = r, this.filterFactory = s, this.groupStack = [], this.baseTransform = null, this.baseTransformStack = [], this.groupLevel = 0, this.smaskStack = [], this.tempSMask = null, this.smaskGroupCanvases = [], this.smaskPreparedEntry = null, this.smaskPreparedFor = null, this.smaskPreparedOffsetX = 0, this.smaskPreparedOffsetY = 0, this.smaskPreparedOOBAlpha = null, this.suspendedCtx = null, this.contentVisible = !0, this.markedContentStack = l || [], this.optionalContentConfig = a, this.pixelRatio = c, this.cachedPatterns = /* @__PURE__ */ new Map(), this.annotationCanvasMap = u, this.viewportScale = 1, this.outputScaleX = 1, this.outputScaleY = 1, this.pageColors = h, this._cachedScaleForStroking = [-1, 0], this._cachedBitmapsMap = /* @__PURE__ */ new Map(), this.dependencyTracker = d ?? null, this.imagesTracker = f ?? null;
  }
  getObject(t, e, n = null) {
    var r;
    return typeof e == "string" ? ((r = this.dependencyTracker) == null || r.recordNamedDependency(t, e), e.startsWith("g_") ? this.commonObjs.get(e) : this.objs.get(e)) : n;
  }
  beginDrawing({
    transform: t,
    viewport: e,
    transparency: n = !1,
    background: r = null
  }) {
    const s = this.ctx.canvas.width, a = this.ctx.canvas.height, l = this.ctx.fillStyle;
    if (this.ctx.fillStyle = r || "#ffffff", this.ctx.fillRect(0, 0, s, a), this.ctx.fillStyle = l, n) {
      const c = this.transparentCanvasEntry = this.canvasFactory.create(s, a);
      this.compositeCtx = this.ctx, {
        canvas: this.transparentCanvas,
        context: this.ctx
      } = c, this.ctx.save(), this.ctx.transform(...Jt(this.compositeCtx));
    }
    this.ctx.save(), tv(this.ctx), t && (this.ctx.transform(...t), this.outputScaleX = t[0], this.outputScaleY = t[3]), this.ctx.transform(...e.transform), this.viewportScale = e.scale, this.baseTransform = Jt(this.ctx);
  }
  executeOperatorList(t, e, n, r, s, a) {
    var h;
    const l = t.argsArray, c = t.fnArray, u = this._pathCache;
    this._pathCache = t.pathCache ?? o(to, lw).getOrInsertComputed(t, N0);
    try {
      let d = e || 0;
      const f = l.length;
      if (f === d)
        return d;
      const g = f - d > eC && typeof n == "function", v = g ? Date.now() + mR : 0;
      let b = 0;
      const E = this.commonObjs, w = this.objs;
      let A, S;
      for (; ; ) {
        if (s !== void 0) {
          if (d === s.nextBreakPoint)
            return s.breakIt(d, n), d;
          if (s.shouldSkip(d)) {
            if (++d === f)
              return d;
            continue;
          }
        }
        if (!a || a(d, t))
          if (A = c[d], S = l[d] ?? null, A !== io.dependency)
            S === null ? this[A](d) : this[A](d, ...S);
          else
            for (const x of S) {
              (h = this.dependencyTracker) == null || h.recordNamedData(x, d);
              const T = x.startsWith("g_") ? E : w;
              if (!T.has(x))
                return T.get(x, n, r), d;
            }
        if (d++, d === f)
          return d;
        if (g && ++b > eC) {
          if (Date.now() > v)
            return n(), d;
          b = 0;
        }
      }
    } finally {
      this._pathCache = u;
    }
  }
  endDrawing() {
    y(this, J, CS).call(this);
    for (const t of this.smaskGroupCanvases)
      this.canvasFactory.destroy(t);
    this.smaskGroupCanvases.length = 0, this._clearPreparedSMask(), this.tempSMask = null, this.smaskStack.length = 0;
    for (const t of o(this, ws))
      y(this, J, Tv).call(this, t);
    o(this, ws).length = 0, p(this, Oc, null), p(this, Rc, null), p(this, Lc, null), p(this, Fc, null), p(this, Nc, 1), p(this, zc, null), p(this, $a, 0), p(this, Ai, 0), this.cachedPatterns.clear();
    for (const t of this._cachedBitmapsMap.values()) {
      for (const e of t.values())
        typeof HTMLCanvasElement < "u" && e instanceof HTMLCanvasElement && (e.width = e.height = 0);
      t.clear();
    }
    this._cachedBitmapsMap.clear(), y(this, J, kS).call(this);
  }
  _scaleImage(t, e) {
    const n = t.width ?? t.displayWidth, r = t.height ?? t.displayHeight, s = Math.max(Math.hypot(e[0], e[1]), 1), a = Math.max(Math.hypot(e[2], e[3]), 1), l = [];
    let c = s, u = a, h = n, d = r;
    for (; c > 2 && h > 1 || u > 2 && d > 1; ) {
      let w = h, A = d;
      c > 2 && h > 1 && (w = Math.ceil(h / 2), c /= h / w), u > 2 && d > 1 && (A = Math.ceil(d / 2), u /= d / A), l.push({
        newWidth: w,
        newHeight: A
      }), h = w, d = A;
    }
    if (l.length === 0)
      return {
        img: t,
        paintWidth: n,
        paintHeight: r,
        tmpCanvas: null
      };
    if (l.length === 1) {
      const {
        newWidth: w,
        newHeight: A
      } = l[0], S = this.canvasFactory.create(w, A);
      return S.context.drawImage(t, 0, 0, n, r, 0, 0, w, A), {
        img: S.canvas,
        paintWidth: w,
        paintHeight: A,
        tmpCanvas: S
      };
    }
    let f = this.canvasFactory.create(1, 1), g = this.canvasFactory.create(1, 1), v = n, b = r, E = t;
    for (const {
      newWidth: w,
      newHeight: A
    } of l)
      this.canvasFactory.reset(g, w, A), g.context.drawImage(E, 0, 0, v, b, 0, 0, w, A), [f, g] = [g, f], E = f.canvas, v = w, b = A;
    return this.canvasFactory.destroy(g), {
      img: f.canvas,
      paintWidth: v,
      paintHeight: b,
      tmpCanvas: f
    };
  }
  _createMaskCanvas(t, e) {
    var R, N;
    const n = this.ctx, {
      width: r,
      height: s
    } = e, a = this.current.patternFill, l = a ? this.current.fillColor : n.fillStyle, c = Jt(n);
    let u, h, d, f;
    if ((e.bitmap || e.data) && e.count > 1) {
      const H = e.bitmap || e.data.buffer;
      h = JSON.stringify(a ? c : [c.slice(0, 4), l]), u = this._cachedBitmapsMap.getOrInsertComputed(H, N0);
      const Q = u.get(h);
      if (Q && !a) {
        const lt = Math.round(Math.min(c[0], c[2]) + c[4]), j = Math.round(Math.min(c[1], c[3]) + c[5]);
        return (R = this.dependencyTracker) == null || R.recordDependencies(t, Qi.transformAndFill), {
          canvas: Q,
          offsetX: lt,
          offsetY: j
        };
      }
      d = Q;
    }
    d || (f = this.canvasFactory.create(r, s), rC(f.context, e));
    let g = V.transform(c, [1 / r, 0, 0, -1 / s, 0, 0]);
    g = V.transform(g, [1, 0, 0, 1, 0, -s]);
    const v = ec.slice();
    V.axialAlignedBoundingBox([0, 0, r, s], g, v);
    const [b, E, w, A] = v, S = Math.round(w - b) || 1, x = Math.round(A - E) || 1, T = this.canvasFactory.create(S, x), k = T.context, P = b, _ = E;
    k.translate(-P, -_), k.transform(...g);
    let C = null;
    if (!d) {
      const H = this._scaleImage(f.canvas, Ks(k));
      d = H.img, C = H.tmpCanvas, d !== f.canvas && (this.canvasFactory.destroy(f), f = null), u && a && (u.set(h, d), C = null, f = null);
    }
    k.imageSmoothingEnabled = sC(Jt(k), e.interpolate, this.pixelRatio), Jy(k, d, 0, 0, d.width, d.height, 0, 0, r, s), C && this.canvasFactory.destroy(C), f && this.canvasFactory.destroy(f), k.globalCompositeOperation = "source-in";
    const M = V.transform(Ks(k), [1, 0, 0, 1, -P, -_]);
    return k.fillStyle = a ? l.getPattern(n, this, M, Ve.FILL, t) : l, k.fillRect(0, 0, r, s), u && !a && u.set(h, T.canvas), (N = this.dependencyTracker) == null || N.recordDependencies(t, Qi.transformAndFill), {
      canvas: T.canvas,
      canvasEntry: u && !a ? null : T,
      offsetX: Math.round(P),
      offsetY: Math.round(_)
    };
  }
  setLineWidth(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("lineWidth", t), e !== this.current.lineWidth && (this._cachedScaleForStroking[0] = -1), this.current.lineWidth = e, this.ctx.lineWidth = e;
  }
  setLineCap(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("lineCap", t), this.ctx.lineCap = wR[e];
  }
  setLineJoin(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("lineJoin", t), this.ctx.lineJoin = AR[e];
  }
  setMiterLimit(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("miterLimit", t), this.ctx.miterLimit = e;
  }
  setDash(t, e, n) {
    var s;
    (s = this.dependencyTracker) == null || s.recordSimpleData("dash", t);
    const r = this.ctx;
    r.setLineDash !== void 0 && (r.setLineDash(e), r.lineDashOffset = n);
  }
  setRenderingIntent(t, e) {
  }
  setFlatness(t, e) {
  }
  setGState(t, e) {
    var n, r, s, a, l;
    for (const [c, u] of e)
      switch (c) {
        case "LW":
          this.setLineWidth(t, u);
          break;
        case "LC":
          this.setLineCap(t, u);
          break;
        case "LJ":
          this.setLineJoin(t, u);
          break;
        case "ML":
          this.setMiterLimit(t, u);
          break;
        case "D":
          this.setDash(t, u[0], u[1]);
          break;
        case "RI":
          this.setRenderingIntent(t, u);
          break;
        case "FL":
          this.setFlatness(t, u);
          break;
        case "Font":
          this.setFont(t, u[0], u[1]);
          break;
        case "CA":
          (n = this.dependencyTracker) == null || n.recordSimpleData("strokeAlpha", t), this.current.strokeAlpha = u;
          break;
        case "ca":
          (r = this.dependencyTracker) == null || r.recordSimpleData("fillAlpha", t), this.ctx.globalAlpha = this.current.fillAlpha = u;
          break;
        case "BM":
          (s = this.dependencyTracker) == null || s.recordSimpleData("globalCompositeOperation", t), this.ctx.globalCompositeOperation = u;
          break;
        case "SMask":
          (a = this.dependencyTracker) == null || a.recordSimpleData("SMask", t), this.current.activeSMask = u ? this.tempSMask : null, this.current.activeSMask && (this.current.activeSMask.blendMode = this.ctx.globalCompositeOperation), this.tempSMask = null, this.checkSMaskState(t);
          break;
        case "TR": {
          (l = this.dependencyTracker) == null || l.recordSimpleData("filter", t);
          let h = this.filterFactory.addFilter(u);
          this.ctx.filter = h;
          let d = null;
          u && (h === "none" || !zt.isCanvasFilterSupported || this.ctx.filter === "none" || this.ctx.filter === "") && (this.ctx.filter = h = "none", d = new vR(u)), this.current.transferMaps = h, (d || this.current.transferMapsFallback) && (this.current.transferMapsFallback = d, this.current.patternFill || (this.ctx.fillStyle = y(this, J, ap).call(this, this.current.fillColor)), this.current.patternStroke || (this.ctx.strokeStyle = y(this, J, ap).call(this, this.current.strokeColor)));
          break;
        }
      }
  }
  get inSMaskMode() {
    return !!this.suspendedCtx;
  }
  _clearPreparedSMask() {
    this.smaskPreparedEntry && (this.canvasFactory.destroy(this.smaskPreparedEntry), this.smaskPreparedEntry = null), this.smaskPreparedFor = null, this.smaskPreparedOffsetX = 0, this.smaskPreparedOffsetY = 0, this.smaskPreparedOOBAlpha = null;
  }
  _ensurePreparedSMask(t) {
    t !== this.smaskPreparedFor && (this._clearPreparedSMask(), this._prepareSMaskCanvas(t));
  }
  checkSMaskState(t) {
    const e = this.inSMaskMode;
    this.current.activeSMask && !e ? this.beginSMaskMode(t) : !this.current.activeSMask && e ? this.endSMaskMode() : this.current.activeSMask && e && this._ensurePreparedSMask(this.current.activeSMask);
  }
  _prepareSMaskCanvas(t) {
    const {
      canvas: e,
      subtype: n,
      backdrop: r,
      transferMap: s
    } = t, a = n === "Luminosity" || n === "Alpha" && s;
    if (!a && !(n === "Luminosity" && r)) {
      this.smaskPreparedFor = t;
      return;
    }
    let l;
    if (n === "Luminosity" && r) {
      const [A, S, x] = Bf(r), T = Math.round(0.3 * A + 0.59 * S + 0.11 * x);
      l = (s == null ? void 0 : s[T]) ?? T;
    } else
      l = (s == null ? void 0 : s[0]) ?? 0;
    const c = 4, {
      width: u,
      height: h
    } = this.ctx.canvas, d = e.width * e.height, f = u * h < c * d, g = a ? {
      url: n === "Alpha" ? this.filterFactory.addAlphaFilter(s) : this.filterFactory.addLuminosityFilter(s),
      subtype: n,
      transferMap: s
    } : null, v = n === "Luminosity" ? r : null;
    let b, E, w;
    f ? (b = this._bakeSMaskCanvas(e, t.offsetX, t.offsetY, u, h, v, g), E = 0, w = 0) : (b = this._bakeSMaskCanvas(e, 0, 0, e.width, e.height, v, g), E = t.offsetX, w = t.offsetY), this.smaskPreparedEntry = b, this.smaskPreparedFor = t, this.smaskPreparedOffsetX = E, this.smaskPreparedOffsetY = w, this.smaskPreparedOOBAlpha = !f && l !== 0 ? l : null;
  }
  _bakeSMaskCanvas(t, e, n, r, s, a, l) {
    !a && !l && Dt("_bakeSMaskCanvas with neither backdrop nor filter");
    const c = this.canvasFactory.create(r, s), u = c.context;
    if (u.drawImage(t, e, n), a && (u.globalCompositeOperation = "destination-atop", u.fillStyle = a, u.fillRect(0, 0, r, s)), !l)
      return c;
    const h = this.canvasFactory.create(r, s), d = h.context;
    d.filter = l.url;
    const f = zt.isCanvasFilterSupported && d.filter !== "none" && d.filter !== "";
    if (d.drawImage(c.canvas, 0, 0), zt.isCanvasFilterSupported && (d.filter = "none"), !f) {
      const g = d.getImageData(0, 0, r, s), {
        data: v
      } = g, {
        transferMap: b
      } = l;
      if (l.subtype === "Luminosity")
        for (let E = 0, w = v.length; E < w; E += 4) {
          const A = 0.3 * v[E] + 0.59 * v[E + 1] + 0.11 * v[E + 2] + 0.5 | 0;
          v[E] = v[E + 1] = v[E + 2] = 0, v[E + 3] = (b == null ? void 0 : b[A]) ?? A;
        }
      else
        for (let E = 3, w = v.length; E < w; E += 4)
          v[E] = b[v[E]];
      d.putImageData(g, 0, 0);
    }
    return this.canvasFactory.destroy(c), h;
  }
  beginSMaskMode(t) {
    if (this.inSMaskMode)
      throw new Error("beginSMaskMode called while already in smask mode");
    const {
      width: e,
      height: n
    } = this.ctx.canvas, r = this.canvasFactory.create(e, n);
    this.smaskScratchCanvas = r, this.suspendedCtx = this.ctx;
    const s = this.ctx = r.context;
    s.setTransform(this.suspendedCtx.getTransform()), jl(this.suspendedCtx, s), nC(s, this.suspendedCtx), this._ensurePreparedSMask(this.current.activeSMask), this.setGState(t, [["BM", "source-over"]]);
  }
  endSMaskMode() {
    if (!this.inSMaskMode)
      throw new Error("endSMaskMode called while not in smask mode");
    this.ctx._removeMirroring(), jl(this.ctx, this.suspendedCtx), this.ctx = this.suspendedCtx, this.suspendedCtx = null, this.canvasFactory.destroy(this.smaskScratchCanvas), this.smaskScratchCanvas = null, this._clearPreparedSMask();
  }
  compose(t) {
    if (!this.current.activeSMask)
      return;
    t = t ? [Math.floor(t[0]), Math.floor(t[1]), Math.ceil(t[2]), Math.ceil(t[3])] : [0, 0, this.ctx.canvas.width, this.ctx.canvas.height];
    const e = this.current.activeSMask, n = this.suspendedCtx, r = o(this, $a) > 0 && n === this.ctx;
    this.composeSMask(r ? null : n, e, this.ctx, t), !r && (this.ctx.save(), this.ctx.setTransform(1, 0, 0, 1, 0, 0), this.ctx.clearRect(0, 0, this.ctx.canvas.width, this.ctx.canvas.height), this.ctx.restore());
  }
  composeSMask(t, e, n, r) {
    const s = r[0], a = r[1], l = r[2] - s, c = r[3] - a;
    if (l === 0 || c === 0)
      return;
    const u = this.smaskPreparedEntry;
    if (u) {
      let h = s, d = a, f = l, g = c;
      const v = this.smaskPreparedOOBAlpha, b = v !== null;
      if (b) {
        h = Math.max(s, e.offsetX), d = Math.max(a, e.offsetY);
        const E = Math.min(s + l, e.offsetX + e.canvas.width), w = Math.min(a + c, e.offsetY + e.canvas.height);
        f = E - h, g = w - d;
      }
      if (f > 0 && g > 0) {
        const E = h - this.smaskPreparedOffsetX, w = d - this.smaskPreparedOffsetY;
        n.save(), n.globalAlpha = 1, n.setTransform(1, 0, 0, 1, 0, 0);
        const A = new Path2D();
        A.rect(h, d, f, g), n.clip(A), n.globalCompositeOperation = "destination-in", n.drawImage(u.canvas, E, w, f, g, h, d, f, g), n.restore();
      }
      b && v < 255 && this._applySMaskOOBAlpha(n, s, a, l, c, h, d, h + f, d + g, v);
    } else
      this.genericComposeSMask(e, n, l, c, s, a);
    t && (t.save(), t.globalAlpha = 1, t.globalCompositeOperation = e.blendMode || "source-over", t.setTransform(1, 0, 0, 1, 0, 0), t.drawImage(n.canvas, s, a, l, c, s, a, l, c), t.restore());
  }
  _applySMaskOOBAlpha(t, e, n, r, s, a, l, c, u, h) {
    const d = a < c && l < u;
    if (d && a === e && l === n && c === e + r && u === n + s)
      return;
    const f = new Path2D();
    f.rect(e, n, r, s), d && f.rect(a, l, c - a, u - l), t.save(), t.globalAlpha = h / 255, t.setTransform(1, 0, 0, 1, 0, 0), t.clip(f, "evenodd"), t.globalCompositeOperation = "destination-in", t.fillStyle = "#000000", t.fillRect(e, n, r, s), t.restore();
  }
  genericComposeSMask(t, e, n, r, s, a) {
    const {
      context: l,
      offsetX: c,
      offsetY: u
    } = t;
    e.save(), e.globalAlpha = 1, e.setTransform(1, 0, 0, 1, 0, 0);
    const h = new Path2D();
    h.rect(s, a, n, r), e.clip(h), e.globalCompositeOperation = "destination-in", e.drawImage(l.canvas, s - c, a - u, n, r, s, a, n, r), e.restore();
  }
  save(t) {
    var n;
    this.inSMaskMode && jl(this.ctx, this.suspendedCtx), this.ctx.save();
    const e = this.current;
    this.stateStack.push(e), this.current = e.clone(), (n = this.dependencyTracker) == null || n.save(t);
  }
  restore(t) {
    var e;
    if ((e = this.dependencyTracker) == null || e.restore(t), this.stateStack.length === 0) {
      this.inSMaskMode && this.endSMaskMode();
      return;
    }
    this.current = this.stateStack.pop(), this.ctx.restore(), this.inSMaskMode && (jl(this.suspendedCtx, this.ctx), this.ctx.setTransform(this.suspendedCtx.getTransform())), this.checkSMaskState(t), this.pendingClip = null, this._cachedScaleForStroking[0] = -1;
  }
  resetGraphicsState() {
    const {
      clipBox: t,
      transferMaps: e,
      transferMapsFallback: n
    } = this.current, r = this.current = new jA(0, 0);
    r.clipBox = t, r.transferMaps = e, r.transferMapsFallback = n;
    const s = this.ctx;
    s.lineWidth = 1, s.lineCap = "butt", s.lineJoin = "miter", s.miterLimit = 10, s.setLineDash !== void 0 && (s.setLineDash([]), s.lineDashOffset = 0), this._cachedScaleForStroking[0] = -1;
  }
  transform(t, e, n, r, s, a, l) {
    var c;
    (c = this.dependencyTracker) == null || c.recordIncrementalData("transform", t), this.ctx.transform(e, n, r, s, a, l), this._cachedScaleForStroking[0] = -1;
  }
  constructPath(t, e, n, r) {
    let s = this._pathCache.get(t);
    if (!r) {
      s || (s = new Path2D(), this._pathCache.set(t, s)), e !== io.stroke && e !== io.closeStroke && (this.current.tilingPatternDims = null), this[e](t, s);
      return;
    }
    if (this.dependencyTracker !== null) {
      const l = e === io.stroke ? this.current.lineWidth / 2 : 0;
      this.dependencyTracker.resetBBox(t).recordBBox(t, this.ctx, r[0] - l, r[2] + l, r[1] - l, r[3] + l).recordDependencies(t, ["transform"]);
    }
    s || (s = XT(n[0]), this._pathCache.set(t, s)), V.axialAlignedBoundingBox(r, Jt(this.ctx), this.current.minMax);
    const a = this.current.tilingPatternDims;
    if (a && e !== io.stroke && e !== io.closeStroke && this.current.fillColor instanceof Rp) {
      const l = V.intersect(this.current.clipBox, this.current.minMax);
      l ? this.current.fillColor.updatePatternDims(l, a) : this.current.tilingPatternDims = null;
    }
    this[e](t, s), this._pathStartIdx = t;
  }
  closePath(t) {
    this.ctx.closePath();
  }
  stroke(t, e, n = !0) {
    var l;
    const r = n && y(this, J, Qn).call(this, this.current.strokeAlpha), s = this.ctx, a = this.current.strokeColor;
    if (s.globalAlpha = this.current.strokeAlpha, this.contentVisible)
      if (typeof a == "object" && (a != null && a.getPattern)) {
        const c = a.isModifyingCurrentTransform() ? s.getTransform() : null;
        if (s.save(), s.strokeStyle = a.getPattern(s, this, Ks(s), Ve.STROKE, t), c) {
          const u = new Path2D();
          u.addPath(e, s.getTransform().invertSelf().multiplySelf(c)), e = u;
        }
        this.rescaleAndStroke(e, !1), s.restore();
      } else
        this.rescaleAndStroke(e, !0);
    (l = this.dependencyTracker) == null || l.recordDependencies(t, Qi.stroke), n && this.consumePath(t, e, this.current.getClippedPathBoundingBox(Ve.STROKE, Jt(this.ctx))), s.globalAlpha = this.current.fillAlpha, y(this, J, Sn).call(this, r);
  }
  closeStroke(t, e) {
    this.stroke(t, e);
  }
  fill(t, e, n = !0) {
    var h, d, f;
    const r = n && y(this, J, Qn).call(this, this.current.fillAlpha), s = this.ctx, a = this.current.fillColor, l = this.current.patternFill;
    let c = !1;
    const u = this.current.getClippedPathBoundingBox();
    if ((h = this.dependencyTracker) == null || h.recordDependencies(t, Qi.fill), l) {
      const g = this.current.tilingPatternDims, v = g && a.canSkipPatternCanvas(g);
      if (v) {
        const {
          pendingClip: E,
          pendingEOFill: w
        } = this;
        this.pendingClip = null, this.pendingEOFill = !1, a.drawPattern(this, e, w, v, t), this.pendingClip = E, n && this.consumePath(t, e, u), this.current.tilingPatternDims = null, y(this, J, Sn).call(this, r);
        return;
      }
      const b = a.isModifyingCurrentTransform() ? s.getTransform() : null;
      if ((d = this.dependencyTracker) == null || d.save(t), s.save(), s.fillStyle = a.getPattern(s, this, Ks(s), Ve.FILL, t), b) {
        const E = new Path2D();
        E.addPath(e, s.getTransform().invertSelf().multiplySelf(b)), e = E;
      }
      c = !0;
    }
    this.contentVisible && u !== null && (this.pendingEOFill ? (s.fill(e, "evenodd"), this.pendingEOFill = !1) : s.fill(e)), c && (s.restore(), (f = this.dependencyTracker) == null || f.restore(t)), n && this.consumePath(t, e, u), y(this, J, Sn).call(this, r);
  }
  eoFill(t, e) {
    this.pendingEOFill = !0, this.fill(t, e);
  }
  fillStroke(t, e) {
    const n = y(this, J, Qn).call(this, Math.min(this.current.fillAlpha, this.current.strokeAlpha));
    this.fill(t, e, !1), this.stroke(t, e, !1), this.consumePath(t, e), y(this, J, Sn).call(this, n);
  }
  eoFillStroke(t, e) {
    this.pendingEOFill = !0, this.fillStroke(t, e);
  }
  closeFillStroke(t, e) {
    this.fillStroke(t, e);
  }
  closeEOFillStroke(t, e) {
    this.pendingEOFill = !0, this.fillStroke(t, e);
  }
  endPath(t, e) {
    this.consumePath(t, e);
  }
  rawFillPath(t, e) {
    var r;
    const n = y(this, J, Qn).call(this, this.current.fillAlpha);
    this.ctx.fill(e), (r = this.dependencyTracker) == null || r.recordDependencies(t, Qi.rawFillPath).recordOperation(t), y(this, J, Sn).call(this, n);
  }
  clip(t) {
    var e;
    (e = this.dependencyTracker) == null || e.recordFutureForcedDependency("clipMode", t), this.pendingClip = bR;
  }
  eoClip(t) {
    var e;
    (e = this.dependencyTracker) == null || e.recordFutureForcedDependency("clipMode", t), this.pendingClip = oC;
  }
  beginText(t) {
    var e;
    this.current.textMatrix = null, this.current.textMatrixScale = 1, this.current.x = this.current.lineX = 0, this.current.y = this.current.lineY = 0, (e = this.dependencyTracker) == null || e.recordOpenMarker(t).resetIncrementalData("sameLineText").resetIncrementalData("moveText", t);
  }
  endText(t) {
    const e = this.pendingTextPaths, n = this.ctx;
    if (this.dependencyTracker) {
      const {
        dependencyTracker: r
      } = this;
      e !== void 0 && r.recordFutureForcedDependency("textClip", r.getOpenMarker()).recordFutureForcedDependency("textClip", t), r.recordCloseMarker(t);
    }
    if (e !== void 0) {
      const r = new Path2D(), s = n.getTransform().invertSelf();
      for (const {
        transform: a,
        x: l,
        y: c,
        fontSize: u,
        path: h
      } of e)
        h && r.addPath(h, new DOMMatrix(a).preMultiplySelf(s).translate(l, c).scale(u, -u));
      n.clip(r);
    }
    delete this.pendingTextPaths;
  }
  setCharSpacing(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("charSpacing", t), this.current.charSpacing = e;
  }
  setWordSpacing(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("wordSpacing", t), this.current.wordSpacing = e;
  }
  setHScale(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("hScale", t), this.current.textHScale = e / 100;
  }
  setLeading(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("leading", t), this.current.leading = -e;
  }
  setFont(t, e, n) {
    var d, f;
    (d = this.dependencyTracker) == null || d.recordSimpleData("font", t).recordSimpleDataFromNamed("fontObj", e, t);
    const r = this.commonObjs.get(e), s = this.current;
    if (!r)
      throw new Error(`Can't find font for ${e}`);
    if (s.fontMatrix = r.fontMatrix || Vb, (s.fontMatrix[0] === 0 || s.fontMatrix[3] === 0) && dt("Invalid font matrix for font " + e), n < 0 ? (n = -n, s.fontDirection = -1) : s.fontDirection = 1, this.current.font = r, this.current.fontSize = n, r.isType3Font)
      return;
    const a = r.loadedName || "sans-serif", l = ((f = r.systemFontInfo) == null ? void 0 : f.css) || `"${a}", ${r.fallbackName}`;
    let c = "normal";
    r.black ? c = "900" : r.bold && (c = "bold");
    const u = r.italic ? "italic" : "normal", h = ee(n, pR, gR);
    this.current.fontSizeScale = n / h, this.ctx.font = `${u} ${c} ${h}px ${l}`;
  }
  setTextRenderingMode(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("textRenderingMode", t), this.current.textRenderingMode = e;
  }
  setTextRise(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("textRise", t), this.current.textRise = e;
  }
  moveText(t, e, n) {
    var r;
    (r = this.dependencyTracker) == null || r.resetIncrementalData("sameLineText").recordIncrementalData("moveText", t), this.current.x = this.current.lineX += e, this.current.y = this.current.lineY += n;
  }
  setLeadingMoveText(t, e, n) {
    this.setLeading(t, -n), this.moveText(t, e, n);
  }
  setTextMatrix(t, e) {
    var r;
    (r = this.dependencyTracker) == null || r.resetIncrementalData("sameLineText").recordSimpleData("textMatrix", t);
    const {
      current: n
    } = this;
    n.textMatrix = e, n.textMatrixScale = Math.hypot(e[0], e[1]), n.x = n.lineX = 0, n.y = n.lineY = 0;
  }
  nextLine(t) {
    var e;
    this.moveText(t, 0, this.current.leading), (e = this.dependencyTracker) == null || e.recordIncrementalData("moveText", this.dependencyTracker.getSimpleIndex("leading") ?? t);
  }
  paintChar(t, e, n, r, s, a) {
    var w, A, S, x;
    const l = this.ctx, c = this.current, u = c.font, h = c.textRenderingMode, d = c.fontSize / c.fontSizeScale, f = h & Ue.FILL_STROKE_MASK, g = !!(h & Ue.ADD_TO_PATH_FLAG), v = c.patternFill && !u.missingFile, b = c.patternStroke && !u.missingFile;
    let E;
    if ((u.disableFontFace || g || v || b) && !u.missingFile && (E = u.getPathGenerator(this.commonObjs, e)), E && (u.disableFontFace || v || b)) {
      l.save(), l.translate(n, r), l.scale(d, -d), (w = this.dependencyTracker) == null || w.recordCharacterBBox(t, l, u);
      let T;
      if (f === Ue.FILL || f === Ue.FILL_STROKE)
        if (s) {
          T = l.getTransform(), l.setTransform(...s);
          const k = y(this, J, IS).call(this, E, T, s);
          l.fill(k);
        } else
          l.fill(E);
      if (f === Ue.STROKE || f === Ue.FILL_STROKE)
        if (a) {
          T || (T = l.getTransform()), l.setTransform(...a);
          const {
            a: k,
            b: P,
            c: _,
            d: C
          } = T, M = V.inverseTransform(a), R = V.transform([k, P, _, C, 0, 0], M);
          V.singularValueDecompose2dScale(R, Bi), l.lineWidth *= Math.max(Bi[0], Bi[1]) / d, l.stroke(y(this, J, IS).call(this, E, T, a));
        } else
          l.lineWidth /= d, l.stroke(E);
      l.restore();
    } else
      (f === Ue.FILL || f === Ue.FILL_STROKE) && (l.fillText(e, n, r), (A = this.dependencyTracker) == null || A.recordCharacterBBox(t, l, u, d, n, r, () => l.measureText(e))), (f === Ue.STROKE || f === Ue.FILL_STROKE) && (this.dependencyTracker && ((S = this.dependencyTracker) == null || S.recordCharacterBBox(t, l, u, d, n, r, () => l.measureText(e)).recordDependencies(t, Qi.stroke)), l.strokeText(e, n, r));
    g && ((this.pendingTextPaths || (this.pendingTextPaths = [])).push({
      transform: Jt(l),
      x: n,
      y: r,
      fontSize: d,
      path: E
    }), (x = this.dependencyTracker) == null || x.recordCharacterBBox(t, l, u, d, n, r));
  }
  get isFontSubpixelAAEnabled() {
    const t = this.canvasFactory.create(10, 10), e = t.context;
    e.scale(1.5, 1), e.fillText("I", 0, 10);
    const n = e.getImageData(0, 0, 10, 10).data;
    this.canvasFactory.destroy(t);
    let r = !1;
    for (let s = 3; s < n.length; s += 4)
      if (n[s] > 0 && n[s] < 255) {
        r = !0;
        break;
      }
    return G(this, "isFontSubpixelAAEnabled", r);
  }
  showText(t, e) {
    var N, H, Q, lt;
    this.dependencyTracker && (this.dependencyTracker.recordDependencies(t, Qi.showText).resetBBox(t), this.current.textRenderingMode & Ue.ADD_TO_PATH_FLAG && this.dependencyTracker.recordFutureForcedDependency("textClip", t).inheritPendingDependenciesAsFutureForcedDependencies());
    const n = this.current, r = n.font;
    if (r.isType3Font) {
      const j = y(this, J, Qn).call(this, n.fillAlpha);
      this.showType3Text(t, e), (N = this.dependencyTracker) == null || N.recordShowTextOperation(t), y(this, J, Sn).call(this, j);
      return;
    }
    const s = n.fontSize;
    if (s === 0) {
      (H = this.dependencyTracker) == null || H.recordOperation(t);
      return;
    }
    const a = y(this, J, Qn).call(this, n.fillAlpha), l = this.ctx, c = n.fontSizeScale, u = n.charSpacing, h = n.wordSpacing, d = n.fontDirection, f = n.textHScale * d, g = e.length, v = r.vertical, b = v ? 1 : -1, E = s * n.fontMatrix[0], w = n.textRenderingMode === Ue.FILL && !r.disableFontFace && !n.patternFill;
    l.save(), n.textMatrix && l.transform(...n.textMatrix), l.translate(n.x, n.y + n.textRise), d > 0 ? l.scale(f, -1) : l.scale(f, 1);
    let A, S;
    const x = n.textRenderingMode & Ue.FILL_STROKE_MASK, T = x === Ue.FILL || x === Ue.FILL_STROKE, k = x === Ue.STROKE || x === Ue.FILL_STROKE;
    let P = n.lineWidth;
    const _ = n.textMatrixScale;
    if (_ === 0 || P === 0 ? k && (P = this.getSinglePixelWidth()) : P /= _, c !== 1 && (l.scale(c, c), P /= c), l.lineWidth = P, T && n.patternFill && ([l.fillStyle, A] = y(this, J, op).call(this, n.fillColor, Ve.FILL, t)), k && n.patternStroke && ([l.strokeStyle, S] = y(this, J, op).call(this, n.strokeColor, Ve.STROKE, t)), r.isInvalidPDFjsFont) {
      const j = [];
      let z = 0;
      for (const F of e)
        j.push(F.unicode), z += F.width;
      const B = j.join("");
      if (l.fillText(B, 0, 0), this.dependencyTracker !== null) {
        const F = l.measureText(B);
        this.dependencyTracker.recordBBox(t, this.ctx, -F.actualBoundingBoxLeft, F.actualBoundingBoxRight, -F.actualBoundingBoxAscent, F.actualBoundingBoxDescent).recordShowTextOperation(t);
      }
      n.x += z * E * f, l.restore(), this.compose(), y(this, J, Sn).call(this, a);
      return;
    }
    let C = 0, M, R = null;
    for (M = 0; M < g; ++M) {
      const j = e[M];
      if (typeof j == "number") {
        C += b * j * s / 1e3;
        continue;
      }
      let z = !1;
      const B = (j.isSpace ? h : 0) + u, F = j.fontChar, X = j.accent;
      let O, I, L, tt = j.width;
      if (v) {
        const nt = j.vmetric, q = -nt[1] * E, ht = nt[2] * E;
        if (tt = -nt[0], O = q / c, I = (C + ht) / c, j.isRotated) {
          L = l.measureText(F);
          const ot = E / c, Pt = j.width / 2 * ot, $ = O + Pt;
          O = I - /* inlined export .DEFAULT_VERTICAL_ORIGIN_Y */
          (880 - /* inlined export .DEFAULT_VERTICAL_ADVANCE */
          1e3 / 2) * ot - Pt, I = (L.actualBoundingBoxAscent - L.actualBoundingBoxDescent) / 2 - $, z = !0, l.save(), l.rotate(Math.PI / 2);
        }
      } else
        O = C / c, I = 0;
      const st = j.isRotated ? j.width : tt;
      let K = 1;
      if ((r.remeasure || j.isRotated) && st > 0) {
        L ?? (L = l.measureText(F));
        const nt = L.width * 1e3 / s * c;
        st < nt && this.isFontSubpixelAAEnabled ? (K = st / nt, z || (z = !0, l.save()), l.scale(K, 1), O /= K) : st !== nt && (O += (st - nt) / 2e3 * s / c);
      }
      if (z && r.missingFile && (A || S) && (R || (R = /* @__PURE__ */ new Map()), [l.fillStyle, l.strokeStyle] = R.getOrInsertComputed(j.isRotated ? -K : K, () => [A ? y(this, J, op).call(this, n.fillColor, Ve.FILL, t)[0] : l.fillStyle, S ? y(this, J, op).call(this, n.strokeColor, Ve.STROKE, t)[0] : l.strokeStyle])), this.contentVisible && (j.isInFont || r.missingFile)) {
        if (w && !X)
          l.fillText(F, O, I), (Q = this.dependencyTracker) == null || Q.recordCharacterBBox(t, l, L ? {
            bbox: null
          } : r, s / c, O, I, () => L ?? l.measureText(F));
        else if (this.paintChar(t, F, O, I, A, S), X) {
          const nt = O + s * X.offset.x / c, q = I - s * X.offset.y / c;
          this.paintChar(t, X.fontChar, nt, q, A, S);
        }
      }
      const rt = v ? tt * E - B * d : tt * E + B * d;
      C += rt, z && l.restore();
    }
    v ? n.y -= C : n.x += C * f, l.restore(), this.compose(), (lt = this.dependencyTracker) == null || lt.recordShowTextOperation(t), y(this, J, Sn).call(this, a);
  }
  showType3Text(t, e) {
    const n = this.ctx, r = this.current, s = r.font, a = r.fontSize, l = r.fontDirection, c = s.vertical ? 1 : -1, u = r.charSpacing, h = r.wordSpacing, d = r.textHScale * l, f = r.fontMatrix || Vb, g = e.length, v = r.textRenderingMode !== Ue.INVISIBLE;
    let b, E, w, A;
    if (a === 0)
      return;
    this._cachedScaleForStroking[0] = -1, n.save(), r.textMatrix && n.transform(...r.textMatrix), n.translate(r.x, r.y + r.textRise), n.scale(d, l);
    const S = this.dependencyTracker;
    this.dependencyTracker = S ? new og(S, t) : null;
    try {
      for (b = 0; b < g; ++b) {
        if (E = e[b], typeof E == "number") {
          A = c * E * a / 1e3, this.ctx.translate(A, 0), r.x += A * d;
          continue;
        }
        const x = (E.isSpace ? h : 0) + u, T = s.charProcOperatorList.get(E.operatorListId);
        T ? this.contentVisible && v && (this.save(), n.scale(a, a), n.transform(...f), this.executeOperatorList(T), this.restore()) : dt(`Type3 character "${E.operatorListId}" is not available.`), w = E.width * f[0] * a + x * l, n.translate(w, 0), r.x += w * d;
      }
    } finally {
      S && (this.dependencyTracker = S);
    }
    n.restore();
  }
  setCharWidth(t, e, n) {
  }
  setCharWidthAndBounds(t, e, n, r, s, a, l) {
    var u;
    const c = new Path2D();
    c.rect(r, s, a - r, l - s), this.ctx.clip(c), (u = this.dependencyTracker) == null || u.recordBBox(t, this.ctx, r, a, s, l).recordClipBox(t, this.ctx, r, a, s, l), this.endPath(t);
  }
  getColorN_Pattern(t, e) {
    let n;
    if (e[0] === "TilingPattern") {
      const r = this.baseTransform || Jt(this.ctx), s = {
        createCanvasGraphics: (a, l) => new to(a, this.commonObjs, this.objs, this.canvasFactory, this.filterFactory, {
          optionalContentConfig: this.optionalContentConfig,
          markedContentStack: this.markedContentStack,
          pixelRatio: this.pixelRatio
        }, void 0, void 0, this.dependencyTracker ? new og(this.dependencyTracker, l, !0) : null)
      };
      n = new Rp(e, this.ctx, s, r);
    } else
      n = this._getPattern(t, e[1], e[2]);
    return n;
  }
  setStrokeColorN(t, ...e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("strokeColor", t), this.current.strokeColor = this.getColorN_Pattern(t, e), this.current.patternStroke = !0;
  }
  setFillColorN(t, ...e) {
    var r;
    (r = this.dependencyTracker) == null || r.recordSimpleData("fillColor", t);
    const n = this.current.fillColor = this.getColorN_Pattern(t, e);
    this.current.patternFill = !0, this.current.tilingPatternDims = n instanceof Rp ? [0, 0, 0, 0] : null;
  }
  setStrokeRGBColor(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("strokeColor", t), this.current.strokeColor = e, this.ctx.strokeStyle = y(this, J, ap).call(this, e), this.current.patternStroke = !1;
  }
  setStrokeTransparent(t) {
    var e;
    (e = this.dependencyTracker) == null || e.recordSimpleData("strokeColor", t), this.ctx.strokeStyle = this.current.strokeColor = "transparent", this.current.patternStroke = !1;
  }
  setFillRGBColor(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.recordSimpleData("fillColor", t), this.current.fillColor = e, this.ctx.fillStyle = y(this, J, ap).call(this, e), this.current.patternFill = !1, this.current.tilingPatternDims = null;
  }
  setFillTransparent(t) {
    var e;
    (e = this.dependencyTracker) == null || e.recordSimpleData("fillColor", t), this.ctx.fillStyle = this.current.fillColor = "transparent", this.current.patternFill = !1, this.current.tilingPatternDims = null;
  }
  _getPattern(t, e, n = null) {
    const r = this.cachedPatterns.getOrInsertComputed(e, () => fR(this.getObject(t, e)));
    return n && (r.matrix = n), r;
  }
  shadingFill(t, e) {
    var l;
    if (!this.contentVisible)
      return;
    const n = y(this, J, Qn).call(this, this.current.fillAlpha), r = this.ctx;
    this.save(t);
    const s = this._getPattern(t, e);
    r.fillStyle = s.getPattern(r, this, Ks(r), Ve.SHADING, t);
    const a = Ks(r);
    if (a) {
      const {
        width: c,
        height: u
      } = r.canvas, h = ec.slice();
      V.axialAlignedBoundingBox([0, 0, c, u], a, h);
      const [d, f, g, v] = h;
      this.ctx.fillRect(d, f, g - d, v - f);
    } else
      this.ctx.fillRect(-1e10, -1e10, 2e10, 2e10);
    (l = this.dependencyTracker) == null || l.resetBBox(t).recordFullPageBBox(t).recordDependencies(t, Qi.transform).recordDependencies(t, Qi.fill).recordOperation(t), this.compose(this.current.getClippedPathBoundingBox()), this.restore(t), y(this, J, Sn).call(this, n);
  }
  beginInlineImage() {
    Dt("Should not call beginInlineImage");
  }
  beginImageData() {
    Dt("Should not call beginImageData");
  }
  paintFormXObjectBegin(t, e, n) {
    var r;
    if (this.contentVisible && (this.save(t), this.baseTransformStack.push(this.baseTransform), e && this.transform(t, ...e), this.baseTransform = Jt(this.ctx), n)) {
      V.axialAlignedBoundingBox(n, this.baseTransform, this.current.minMax);
      const [s, a, l, c] = n, u = new Path2D();
      u.rect(s, a, l - s, c - a), this.ctx.clip(u), (r = this.dependencyTracker) == null || r.recordClipBox(t, this.ctx, s, l, a, c), this.endPath(t);
    }
  }
  paintFormXObjectEnd(t) {
    this.contentVisible && (this.restore(t), this.baseTransform = this.baseTransformStack.pop());
  }
  beginGroup(t, e) {
    var x;
    if (!this.contentVisible)
      return;
    this.save(t);
    const {
      inSMaskMode: n
    } = this;
    n && (this.endSMaskMode(), this.current.activeSMask = null);
    const r = this.ctx;
    if ((!e.needsIsolation || !e.isolated && !e.hasSoftMask) && !e.knockout && !e.isGray && o(this, Ai) === 0 && r.globalAlpha === 1 && r.globalCompositeOperation === "source-over" && !n) {
      if (e.bbox) {
        let T = new Path2D();
        const [k, P, _, C] = e.bbox;
        if (T.rect(k, P, _ - k, C - P), e.matrix) {
          const M = new Path2D();
          M.addPath(T, new DOMMatrix(e.matrix)), T = M;
        }
        r.clip(T);
      }
      this.groupStack.push(null), o(this, ws).push(null), this.groupLevel++;
      return;
    }
    !e.isolated && !e.knockout && o(this, Ai) === 0 && Qw("TODO: Fully support non-isolated non-knockout groups.");
    const s = Jt(r);
    e.matrix && r.transform(...e.matrix);
    const a = [0, 0, r.canvas.width, r.canvas.height];
    let l;
    e.bbox ? (l = ec.slice(), V.axialAlignedBoundingBox(e.bbox, Jt(r), l), l = V.intersect(l, a) || [0, 0, 0, 0]) : l = a;
    const c = Math.floor(l[0]), u = Math.floor(l[1]), h = Math.max(Math.ceil(l[2]) - c, 1), d = Math.max(Math.ceil(l[3]) - u, 1);
    this.current.startNewPathAndClipBox([0, 0, h, d]);
    const f = this.canvasFactory.create(h, d);
    e.smask && this.smaskGroupCanvases.push(f);
    const g = f.context, v = e.knockout && !e.isolated ? r : null, b = !e.isolated && !e.knockout && !e.smask && e.needsIsolation && o(this, Ai) > 0, E = e.knockout ? this.canvasFactory.create(h, d) : null, w = o(this, Ai);
    e.knockout ? Nt(this, Ai)._++ : p(this, Ai, 0), g.translate(-c, -u), g.transform(...s);
    const A = !e.isolated && !e.smask && e.needsIsolation, S = A && !n && w === 0 && !e.knockout && !e.isGray && e.hasSoftMask && r.globalAlpha === 1 && r.globalCompositeOperation === "source-over" && this.current.transferMaps === "none" && !this.current.transferMapsFallback;
    if (A && (n || S) && (g.save(), g.setTransform(1, 0, 0, 1, 0, 0), g.drawImage(r.canvas, -c, -u), g.restore()), e.bbox) {
      let T = new Path2D();
      const [k, P, _, C] = e.bbox;
      if (T.rect(k, P, _ - k, C - P), e.matrix) {
        const M = new Path2D();
        M.addPath(T, new DOMMatrix(e.matrix)), T = M;
      }
      g.clip(T);
    }
    e.smask && this.smaskStack.push({
      canvas: f.canvas,
      context: g,
      offsetX: c,
      offsetY: u,
      subtype: e.smask.subtype,
      backdrop: e.smask.backdrop,
      transferMap: e.smask.transferMap || null
    }), (!e.smask || this.dependencyTracker) && (r.setTransform(1, 0, 0, 1, 0, 0), r.translate(c, u), r.save()), jl(r, g), this.ctx = g, (x = this.dependencyTracker) == null || x.inheritSimpleDataAsFutureForcedDependencies(["fillAlpha", "strokeAlpha", "globalCompositeOperation"]).pushBaseTransform(r), this.setGState(t, [["BM", "source-over"], ["ca", 1], ["CA", 1], ["TR", null]]), this.groupStack.push(r), o(this, ws).push({
      backdropCtx: v,
      savedKnockoutLevel: w,
      offsetX: c,
      offsetY: u,
      hasInnerBackdrop: b,
      replaceBackdrop: S,
      knockoutMaskEntry: E,
      knockoutTempEntry: null,
      knockoutBackdropEntry: null
    }), this.groupLevel++;
  }
  endGroup(t, e) {
    var a, l;
    if (!this.contentVisible)
      return;
    this.groupLevel--;
    const n = this.ctx, r = this.groupStack.pop(), s = o(this, ws).pop();
    if (s && p(this, Ai, s.savedKnockoutLevel), r === null) {
      this.restore(t);
      return;
    }
    if (e.isGray && y(this, J, HP).call(this, n), this.ctx = r, this.ctx.imageSmoothingEnabled = !1, (a = this.dependencyTracker) == null || a.popBaseTransform(), e.smask)
      this.tempSMask = this.smaskStack.pop(), this.restore(t), this.dependencyTracker && (this.ctx.restore(), this.inSMaskMode && this.ctx.setTransform(this.suspendedCtx.getTransform())), y(this, J, Tv).call(this, s);
    else {
      this.ctx.restore();
      const c = Jt(this.ctx);
      this.restore(t), (l = this.current.transferMapsFallback) == null || l.applyToCanvas(n), this.ctx.save(), this.ctx.setTransform(...c);
      const u = ec.slice();
      V.axialAlignedBoundingBox([0, 0, n.canvas.width, n.canvas.height], c, u);
      const h = o(this, ws).at(-1);
      if (o(this, Ai) > 0)
        if (s.hasInnerBackdrop) {
          const {
            width: d,
            height: f
          } = n.canvas, g = this.canvasFactory.create(d, f), v = g.context;
          v.drawImage(r.canvas, s.offsetX, s.offsetY, d, f, 0, 0, d, f), v.globalCompositeOperation = "source-over", v.drawImage(n.canvas, 0, 0);
          const b = y(this, J, TS).call(this, n.canvas);
          v.globalCompositeOperation = "destination-in", v.drawImage(b.canvas, 0, 0);
          const E = this.ctx.globalCompositeOperation, w = this.ctx.globalAlpha, A = this.ctx.filter;
          this.ctx.save(), this.ctx.setTransform(...c), this.ctx.globalAlpha = 1, zt.isCanvasFilterSupported && (this.ctx.filter = "none"), this.ctx.globalCompositeOperation = "destination-out", this.ctx.drawImage(b.canvas, 0, 0), this.ctx.globalCompositeOperation = E, this.ctx.globalAlpha = w, zt.isCanvasFilterSupported && (this.ctx.filter = A ?? "none"), this.ctx.drawImage(g.canvas, 0, 0), this.ctx.restore(), this.canvasFactory.destroy(b), this.canvasFactory.destroy(g);
        } else {
          const d = (h == null ? void 0 : h.backdropCtx) ?? null;
          y(this, J, MS).call(this, this.ctx, n.canvas, {
            backdropCanvas: (d == null ? void 0 : d.canvas) ?? null,
            destTransform: c,
            backdropOffset: d ? [h.offsetX + s.offsetX, h.offsetY + s.offsetY] : [0, 0],
            sourceAlpha: this.ctx.globalAlpha,
            sourceFilter: this.ctx.filter
          });
        }
      else {
        if (s.replaceBackdrop) {
          const d = new Path2D();
          d.rect(0, 0, n.canvas.width, n.canvas.height), this.ctx.clip(d), this.ctx.globalCompositeOperation = "copy";
        }
        this.ctx.drawImage(n.canvas, 0, 0);
      }
      this.ctx.restore(), this.canvasFactory.destroy({
        canvas: n.canvas,
        context: n
      }), y(this, J, Tv).call(this, s), this.compose(u);
    }
  }
  beginAnnotation(t, e, n, r, s, a, l) {
    if (y(this, J, CS).call(this), tv(this.ctx), this.ctx.save(), this.save(t), this.baseTransform && this.ctx.setTransform(...this.baseTransform), n) {
      const c = n[2] - n[0], u = n[3] - n[1];
      if (a && this.annotationCanvasMap) {
        r = r.slice(), r[4] -= n[0], r[5] -= n[1], V.singularValueDecompose2dScale(Jt(this.ctx), Bi);
        const {
          viewportScale: h
        } = this, d = Math.ceil(c * this.outputScaleX * h), f = Math.ceil(u * this.outputScaleY * h);
        this.annotationCanvas = this.canvasFactory.create(d, f);
        const {
          canvas: g,
          context: v
        } = this.annotationCanvas;
        if (l) {
          const b = this.annotationCanvasMap.getOrInsertComputed(e, Nf);
          UP(g, l);
          const E = b.findIndex((w) => yR(w) === l);
          E === -1 ? b.push(g) : b[E] = g;
        } else
          this.annotationCanvasMap.set(e, g);
        this.annotationCanvas.savedCtx = this.ctx, this.ctx = v, this.ctx.save(), this.ctx.setTransform(Bi[0], 0, 0, -Bi[1], 0, u * Bi[1]), tv(this.ctx);
      } else {
        tv(this.ctx), this.endPath(t);
        const h = new Path2D();
        h.rect(n[0], n[1], c, u), this.ctx.clip(h);
      }
    }
    this.current = new jA(this.ctx.canvas.width, this.ctx.canvas.height), this.baseTransformStack.push(this.baseTransform), this.transform(t, ...r), this.transform(t, ...s), this.baseTransform = Jt(this.ctx);
  }
  endAnnotation(t) {
    this.annotationCanvas && (this.ctx.restore(), y(this, J, kS).call(this), this.ctx = this.annotationCanvas.savedCtx, delete this.annotationCanvas.savedCtx, delete this.annotationCanvas), this.baseTransform = this.baseTransformStack.pop();
  }
  paintImageMaskXObject(t, e) {
    var c;
    if (!this.contentVisible)
      return;
    const n = e.count;
    e = this.getObject(t, e.data, e), e.count = n;
    const r = y(this, J, Qn).call(this, this.current.fillAlpha), s = this.ctx, a = this._createMaskCanvas(t, e), l = a.canvas;
    s.save(), s.setTransform(1, 0, 0, 1, 0, 0), s.drawImage(l, a.offsetX, a.offsetY), (c = this.dependencyTracker) == null || c.resetBBox(t).recordBBox(t, this.ctx, a.offsetX, a.offsetX + l.width, a.offsetY, a.offsetY + l.height).recordOperation(t), s.restore(), a.canvasEntry && this.canvasFactory.destroy(a.canvasEntry), this.compose(), y(this, J, Sn).call(this, r);
  }
  paintImageMaskXObjectRepeat(t, e, n, r = 0, s = 0, a, l) {
    var f, g, v;
    if (!this.contentVisible)
      return;
    e = this.getObject(t, e.data, e);
    const c = y(this, J, Qn).call(this, this.current.fillAlpha), u = this.ctx;
    u.save();
    const h = Jt(u);
    u.transform(n, r, s, a, 0, 0);
    const d = this._createMaskCanvas(t, e);
    u.setTransform(1, 0, 0, 1, d.offsetX - h[4], d.offsetY - h[5]), (f = this.dependencyTracker) == null || f.resetBBox(t);
    for (let b = 0, E = l.length; b < E; b += 2) {
      const w = V.transform(h, [n, r, s, a, l[b], l[b + 1]]);
      u.drawImage(d.canvas, w[4], w[5]), (g = this.dependencyTracker) == null || g.recordBBox(t, this.ctx, w[4], w[4] + d.canvas.width, w[5], w[5] + d.canvas.height);
    }
    u.restore(), d.canvasEntry && this.canvasFactory.destroy(d.canvasEntry), this.compose(), (v = this.dependencyTracker) == null || v.recordOperation(t), y(this, J, Sn).call(this, c);
  }
  paintImageMaskXObjectGroup(t, e) {
    var l, c, u;
    if (!this.contentVisible)
      return;
    const n = y(this, J, Qn).call(this, this.current.fillAlpha), r = this.ctx, s = this.current.patternFill, a = s ? this.current.fillColor : r.fillStyle;
    (l = this.dependencyTracker) == null || l.resetBBox(t).recordDependencies(t, Qi.transformAndFill);
    for (const h of e) {
      const {
        data: d,
        width: f,
        height: g,
        transform: v
      } = h, b = this.canvasFactory.create(f, g), E = b.context;
      E.save();
      const w = this.getObject(t, d, h);
      rC(E, w), E.globalCompositeOperation = "source-in", E.fillStyle = s ? a.getPattern(E, this, Ks(r), Ve.FILL, t) : a, E.fillRect(0, 0, f, g), E.restore(), r.save(), r.transform(...v), r.scale(1, -1), Jy(r, b.canvas, 0, 0, f, g, 0, -1, 1, 1), this.canvasFactory.destroy(b), (c = this.dependencyTracker) == null || c.recordBBox(t, r, 0, f, 0, g), r.restore();
    }
    this.compose(), (u = this.dependencyTracker) == null || u.recordOperation(t), y(this, J, Sn).call(this, n);
  }
  paintImageXObject(t, e) {
    if (!this.contentVisible)
      return;
    const n = this.getObject(t, e);
    if (!n) {
      dt("Dependent image isn't ready yet");
      return;
    }
    this.paintInlineImageXObject(t, n);
  }
  paintImageXObjectRepeat(t, e, n, r, s) {
    if (!this.contentVisible)
      return;
    const a = this.getObject(t, e);
    if (!a) {
      dt("Dependent image isn't ready yet");
      return;
    }
    const l = a.width, c = a.height, u = [];
    for (let h = 0, d = s.length; h < d; h += 2)
      u.push({
        transform: [n, 0, 0, r, s[h], s[h + 1]],
        x: 0,
        y: 0,
        w: l,
        h: c
      });
    this.paintInlineImageXObjectGroup(t, a, u);
  }
  applyTransferMapsToCanvas(t) {
    var e;
    return this.current.transferMaps !== "none" ? (t.filter = this.current.transferMaps, t.drawImage(t.canvas, 0, 0), t.filter = "none") : (e = this.current.transferMapsFallback) == null || e.applyToCanvas(t), t.canvas;
  }
  applyTransferMapsToBitmap(t) {
    const {
      transferMaps: e,
      transferMapsFallback: n
    } = this.current;
    if (e === "none" && !n)
      return {
        img: t.bitmap,
        canvasEntry: null
      };
    const {
      bitmap: r,
      width: s,
      height: a
    } = t, l = this.canvasFactory.create(s, a), c = l.context;
    return c.filter = e, c.drawImage(r, 0, 0), c.filter = "none", n == null || n.applyToCanvas(c), {
      img: l.canvas,
      canvasEntry: l
    };
  }
  paintInlineImageXObject(t, e) {
    var d;
    if (!this.contentVisible)
      return;
    const n = e.width, r = e.height, s = y(this, J, Qn).call(this, this.current.fillAlpha), a = this.ctx;
    this.save(t);
    const {
      filter: l
    } = a;
    l !== "none" && l !== "" && (a.filter = "none"), a.scale(1 / n, -1 / r);
    let c, u = null;
    if (e.bitmap) {
      const f = this.applyTransferMapsToBitmap(e);
      c = f.img, u = f.canvasEntry;
    } else {
      const f = this.canvasFactory.create(n, r);
      iC(f.context, e), c = this.applyTransferMapsToCanvas(f.context), u = f;
    }
    const h = this._scaleImage(c, Ks(a));
    a.imageSmoothingEnabled = sC(Jt(a), e.interpolate, this.pixelRatio), this.dependencyTracker && (this.dependencyTracker.resetBBox(t).recordBBox(t, a, 0, n, -r, 0).recordDependencies(t, Qi.imageXObject).recordOperation(t), (d = this.imagesTracker) == null || d.record(a, n, r, this.dependencyTracker.clipBox)), Jy(a, h.img, 0, 0, h.paintWidth, h.paintHeight, 0, -r, n, r), h.tmpCanvas && this.canvasFactory.destroy(h.tmpCanvas), u && this.canvasFactory.destroy(u), this.compose(), this.restore(t), y(this, J, Sn).call(this, s);
  }
  paintInlineImageXObjectGroup(t, e, n) {
    var c, u, h;
    if (!this.contentVisible)
      return;
    const r = y(this, J, Qn).call(this, this.current.fillAlpha), s = this.ctx;
    let a, l = null;
    if (e.bitmap && !this.current.transferMapsFallback)
      a = e.bitmap;
    else if (e.bitmap)
      ({
        img: a,
        canvasEntry: l
      } = this.applyTransferMapsToBitmap(e));
    else {
      const d = e.width, f = e.height, g = this.canvasFactory.create(d, f);
      iC(g.context, e), a = this.applyTransferMapsToCanvas(g.context), l = g;
    }
    (c = this.dependencyTracker) == null || c.resetBBox(t);
    for (const d of n)
      s.save(), s.transform(...d.transform), s.scale(1, -1), Jy(s, a, d.x, d.y, d.w, d.h, 0, -1, 1, 1), (u = this.dependencyTracker) == null || u.recordBBox(t, s, 0, 1, -1, 0), s.restore();
    l && this.canvasFactory.destroy(l), (h = this.dependencyTracker) == null || h.recordOperation(t), this.compose(), y(this, J, Sn).call(this, r);
  }
  paintSolidColorImageMask(t) {
    var n;
    if (!this.contentVisible)
      return;
    const e = y(this, J, Qn).call(this, this.current.fillAlpha);
    (n = this.dependencyTracker) == null || n.resetBBox(t).recordBBox(t, this.ctx, 0, 1, 0, 1).recordDependencies(t, Qi.fill).recordOperation(t), this.ctx.fillRect(0, 0, 1, 1), this.compose(), y(this, J, Sn).call(this, e);
  }
  markPoint(t, e) {
  }
  markPointProps(t, e, n) {
  }
  beginMarkedContent(t, e) {
    var n;
    (n = this.dependencyTracker) == null || n.beginMarkedContent(t), this.markedContentStack.push({
      visible: !0
    });
  }
  beginMarkedContentProps(t, e, n) {
    var r;
    (r = this.dependencyTracker) == null || r.beginMarkedContent(t), e === "OC" ? this.markedContentStack.push({
      visible: this.optionalContentConfig.isVisible(n)
    }) : this.markedContentStack.push({
      visible: !0
    }), this.contentVisible = this.isContentVisible();
  }
  endMarkedContent(t) {
    var e;
    (e = this.dependencyTracker) == null || e.endMarkedContent(t), this.markedContentStack.pop(), this.contentVisible = this.isContentVisible();
  }
  beginCompat(t) {
  }
  endCompat(t) {
  }
  consumePath(t, e, n) {
    var a, l;
    const r = this.current.isEmptyClip();
    this.pendingClip && this.current.updateClipFromPath(), this.pendingClip || this.compose(n);
    const s = this.ctx;
    this.pendingClip ? (r || (this.pendingClip === oC ? s.clip(e, "evenodd") : s.clip(e)), this.pendingClip = null, (a = this.dependencyTracker) == null || a.bboxToClipBoxDropOperation(t).recordFutureForcedDependency("clipPath", t)) : (l = this.dependencyTracker) == null || l.recordOperation(t), this.current.startNewPathAndClipBox(this.current.clipBox);
  }
  getSinglePixelWidth() {
    const t = Jt(this.ctx);
    if (t[1] === 0 && t[2] === 0)
      return 1 / Math.min(Math.abs(t[0]), Math.abs(t[3]));
    const e = Math.abs(t[0] * t[3] - t[2] * t[1]), n = Math.hypot(t[0], t[2]), r = Math.hypot(t[1], t[3]);
    return Math.max(n, r) / e;
  }
  getScaleForStroking() {
    if (this._cachedScaleForStroking[0] === -1) {
      const {
        lineWidth: t
      } = this.current, {
        a: e,
        b: n,
        c: r,
        d: s
      } = this.ctx.getTransform();
      let a, l;
      if (n === 0 && r === 0) {
        const c = Math.abs(e), u = Math.abs(s);
        if (c === u)
          if (t === 0)
            a = l = 1 / c;
          else {
            const h = c * t;
            a = l = h < 1 ? 1 / h : 1;
          }
        else if (t === 0)
          a = 1 / c, l = 1 / u;
        else {
          const h = c * t, d = u * t;
          a = h < 1 ? 1 / h : 1, l = d < 1 ? 1 / d : 1;
        }
      } else {
        const c = Math.abs(e * s - n * r), u = Math.hypot(e, n), h = Math.hypot(r, s);
        if (t === 0)
          a = h / c, l = u / c;
        else {
          const d = t * c;
          a = h > d ? h / d : 1, l = u > d ? u / d : 1;
        }
      }
      this._cachedScaleForStroking[0] = a, this._cachedScaleForStroking[1] = l;
    }
    return this._cachedScaleForStroking;
  }
  rescaleAndStroke(t, e) {
    const {
      ctx: n,
      current: {
        lineWidth: r
      }
    } = this, [s, a] = this.getScaleForStroking();
    if (s === a) {
      n.lineWidth = (r || 1) * s, n.stroke(t);
      return;
    }
    const l = o(to, aw) ?? p(to, aw, new DOMMatrix()), c = n.getLineDash();
    e && n.save(), n.scale(s, a), l.a = 1 / s, l.d = 1 / a;
    const u = new Path2D();
    if (u.addPath(t, l), c.length > 0) {
      const h = Math.max(s, a);
      n.setLineDash(c.map((d) => d / h)), n.lineDashOffset /= h;
    }
    n.lineWidth = r || 1, n.stroke(u), e && n.restore();
  }
  isContentVisible() {
    for (let t = this.markedContentStack.length - 1; t >= 0; t--)
      if (!this.markedContentStack[t].visible)
        return !1;
    return !0;
  }
};
aw = new WeakMap(), lw = new WeakMap(), Ai = new WeakMap(), $a = new WeakMap(), Oc = new WeakMap(), Rc = new WeakMap(), Lc = new WeakMap(), Fc = new WeakMap(), Nc = new WeakMap(), Bc = new WeakMap(), zc = new WeakMap(), ws = new WeakMap(), J = new WeakSet(), CS = function() {
  for (; this.stateStack.length || this.inSMaskMode; )
    this.restore();
  this.current.activeSMask = null, this.ctx.restore(), this.transparentCanvas && (this.ctx = this.compositeCtx, this.ctx.save(), this.ctx.setTransform(1, 0, 0, 1, 0, 0), this.ctx.drawImage(this.transparentCanvas, 0, 0), this.ctx.restore(), this.canvasFactory.destroy(this.transparentCanvasEntry), this.transparentCanvas = null, this.transparentCanvasEntry = null);
}, kS = function() {
  if (this.pageColors) {
    const t = this.filterFactory.addHCMFilter(this.pageColors.foreground, this.pageColors.background);
    if (t !== "none") {
      const e = this.ctx.filter;
      this.ctx.filter = t, this.ctx.drawImage(this.ctx.canvas, 0, 0), this.ctx.filter = e;
    }
  }
}, TS = function(t, e = null, n = 1) {
  const {
    width: r,
    height: s
  } = t, a = e ?? this.canvasFactory.create(r, s), l = a.context;
  n = Math.round(n * 255) / 255;
  const c = n < 1;
  c && o(this, Bc) === void 0 && p(this, Bc, zt.isCanvasFilterSupported ? /* @__PURE__ */ new Map() : "none");
  let u = "none";
  if (c && o(this, Bc) instanceof Map && (u = o(this, Bc).getOrInsertComputed(n, () => this.filterFactory.addKnockoutFilter(n))), !c || u !== "none")
    return e && (l.save(), l.setTransform(1, 0, 0, 1, 0, 0), l.clearRect(0, 0, r, s), l.restore()), l.filter = u, l.drawImage(t, 0, 0), l.filter = "none", a;
  const h = t.getContext("2d", {
    willReadFrequently: !0
  }).getImageData(0, 0, r, s), d = l.createImageData(r, s), f = h.data, g = d.data, v = n > 0 ? 1 / n : 1e6;
  for (let b = 3, E = f.length; b < E; b += 4)
    g[b] = Math.min(Math.round(f[b] * v), 255);
  return l.putImageData(d, 0, 0), a;
}, PS = function(t, e, n, r) {
  let s = (t == null ? void 0 : t[e]) ?? null;
  if (s && (s.canvas.width !== n || s.canvas.height !== r) && (this.canvasFactory.destroy(s), s = null), !s)
    return s = this.canvasFactory.create(n, r), t && (t[e] = s), s;
  const a = s.context;
  return a.save(), a.setTransform(1, 0, 0, 1, 0, 0), a.clearRect(0, 0, n, r), a.restore(), s;
}, MS = function(t, e, n = {}) {
  const {
    backdropCanvas: r = null,
    destTransform: s = [1, 0, 0, 1, 0, 0],
    backdropOffset: a = [0, 0],
    reuseMaskEntry: l = null,
    poolMeta: c = null,
    sourceAlpha: u = 1,
    sourceFilter: h = "none",
    knockoutAlpha: d = 1
  } = n, {
    width: f,
    height: g
  } = e, v = y(this, J, TS).call(this, e, l, d), b = t.globalCompositeOperation;
  if (t.save(), t.setTransform(...s), t.globalAlpha = 1, zt.isCanvasFilterSupported && (t.filter = "none"), t.globalCompositeOperation = "destination-out", t.drawImage(v.canvas, 0, 0), r) {
    const [E, w] = a, A = y(this, J, PS).call(this, c, "knockoutBackdropEntry", f, g), S = A.context;
    S.drawImage(r, E, w, f, g, 0, 0, f, g), S.globalCompositeOperation = "destination-in", S.drawImage(v.canvas, 0, 0), S.globalCompositeOperation = "source-over", t.globalCompositeOperation = "destination-over", t.drawImage(A.canvas, 0, 0), c || this.canvasFactory.destroy(A);
  }
  t.globalCompositeOperation = b, t.globalAlpha = u, zt.isCanvasFilterSupported && (t.filter = h ?? "none"), t.drawImage(e, 0, 0), t.restore(), l || this.canvasFactory.destroy(v);
}, Qn = function(t = 1) {
  if (o(this, Ai) === 0 || o(this, $a) > 0 || !this.contentVisible)
    return !1;
  Nt(this, $a)._++, p(this, Nc, t);
  const e = o(this, ws).at(-1), {
    canvas: n
  } = this.ctx, r = y(this, J, PS).call(this, e, "knockoutTempEntry", n.width, n.height);
  p(this, Oc, r);
  const s = r.context;
  return s.save(), s.setTransform(this.ctx.getTransform()), jl(this.ctx, s), p(this, Fc, s.globalCompositeOperation), s.globalCompositeOperation = "source-over", nC(s, this.ctx), p(this, zc, e), p(this, Rc, this.ctx), p(this, Lc, this.suspendedCtx), this.ctx = s, this.inSMaskMode && (this.suspendedCtx = s), !0;
}, Sn = function(t) {
  var c;
  if (!t)
    return;
  const e = o(this, Oc), n = o(this, Rc), r = o(this, Lc), s = e.context;
  p(this, Oc, null), p(this, Rc, null), p(this, Lc, null), this.inSMaskMode && this.suspendedCtx === s && this.ctx !== s && this.endSMaskMode(), this.inSMaskMode && (this.suspendedCtx = r), this.ctx._removeMirroring(), this.ctx.globalCompositeOperation = o(this, Fc), p(this, Fc, null), jl(this.ctx, n), this.ctx = n;
  const a = o(this, zc);
  p(this, zc, null);
  const l = o(this, Nc);
  p(this, Nc, 1);
  try {
    y(this, J, MS).call(this, r ?? n, e.canvas, {
      backdropCanvas: ((c = a == null ? void 0 : a.backdropCtx) == null ? void 0 : c.canvas) ?? null,
      backdropOffset: a != null && a.backdropCtx ? [a.offsetX, a.offsetY] : [0, 0],
      reuseMaskEntry: (a == null ? void 0 : a.knockoutMaskEntry) ?? null,
      poolMeta: a,
      knockoutAlpha: l
    });
  } finally {
    s.restore(), Nt(this, $a)._--, a || this.canvasFactory.destroy(e);
  }
}, IS = function(t, e, n) {
  const r = new Path2D();
  return r.addPath(t, new DOMMatrix(n).invertSelf().multiplySelf(e)), r;
}, op = function(t, e, n) {
  const r = this.ctx;
  r.save();
  const s = t.getPattern(r, this, Ks(r), e, n), a = Jt(r);
  return r.restore(), [s, a];
}, ap = function(t) {
  var e;
  return ((e = this.current.transferMapsFallback) == null ? void 0 : e.applyToColor(t)) ?? t;
}, HP = function(t) {
  const {
    canvas: e
  } = t, {
    width: n,
    height: r
  } = e;
  if (zt.isCanvasFilterSupported) {
    t.save(), t.setTransform(1, 0, 0, 1, 0, 0), t.filter = "grayscale(1)", t.globalAlpha = 1, t.globalCompositeOperation = "copy", t.drawImage(e, 0, 0), t.restore();
    return;
  }
  const s = t.getImageData(0, 0, n, r), {
    data: a
  } = s;
  for (let l = 0, c = a.length; l < c; l += 4) {
    const u = a[l] * 0.2126 + a[l + 1] * 0.7152 + a[l + 2] * 0.0722 + 0.5 | 0;
    a[l] = a[l + 1] = a[l + 2] = u;
  }
  t.putImageData(s, 0, 0);
}, Tv = function(t) {
  t && (t.knockoutMaskEntry && (this.canvasFactory.destroy(t.knockoutMaskEntry), t.knockoutMaskEntry = null), t.knockoutTempEntry && (this.canvasFactory.destroy(t.knockoutTempEntry), t.knockoutTempEntry = null), t.knockoutBackdropEntry && (this.canvasFactory.destroy(t.knockoutBackdropEntry), t.knockoutBackdropEntry = null));
}, m(to, aw, null), m(to, lw, /* @__PURE__ */ new WeakMap());
let Th = to;
for (const i in io)
  Th.prototype[i] !== void 0 && (Th.prototype[io[i]] = Th.prototype[i]);
class SR extends BP {
  constructor({
    ownerDocument: t = globalThis.document,
    enableHWA: e = !1
  }) {
    super({
      enableHWA: e
    }), this._document = t;
  }
  _createCanvas(t, e) {
    const n = this._document.createElement("canvas");
    return n.width = t, n.height = e, n;
  }
}
var jc, cd, Ao, As, Je, Uc, Va, W, Ke, lp, is, Pv, $l, $P, DS, Vl, cp, up, OS, hp, VP, RS, WP;
class ER extends zP {
  constructor({
    docId: e,
    ownerDocument: n = globalThis.document
  }) {
    super();
    m(this, W);
    m(this, jc);
    m(this, cd);
    m(this, Ao);
    m(this, As);
    m(this, Je);
    m(this, Uc);
    m(this, Va, 0);
    p(this, As, e), p(this, Je, n);
  }
  addFilter(e) {
    if (!e)
      return "none";
    let n = o(this, W, Ke).get(e);
    if (n)
      return n;
    const [r, s, a] = y(this, W, Pv).call(this, e), l = e.length === 1 ? r : `${r}${s}${a}`;
    if (n = o(this, W, Ke).get(l), n)
      return o(this, W, Ke).set(e, n), n;
    const c = `g_${o(this, As)}_transfer_map_${Nt(this, Va)._++}`, u = y(this, W, $l).call(this, c);
    o(this, W, Ke).set(e, u), o(this, W, Ke).set(l, u);
    const h = y(this, W, Vl).call(this, c);
    return y(this, W, up).call(this, r, s, a, h), u;
  }
  addHCMFilter(e, n) {
    var v;
    const r = `${e}-${n}`, s = "base";
    let a = o(this, W, lp).get(s);
    if ((a == null ? void 0 : a.key) === r || (a ? ((v = a.filter) == null || v.remove(), a.key = r, a.url = "none", a.filter = null) : (a = {
      key: r,
      url: "none",
      filter: null
    }, o(this, W, lp).set(s, a)), !e || !n))
      return a.url;
    const l = y(this, W, hp).call(this, e);
    e = V.makeHexColor(...l);
    const c = y(this, W, hp).call(this, n);
    if (n = V.makeHexColor(...c), y(this, W, RS).call(this), e === "#000000" && n === "#ffffff" || e === n)
      return a.url;
    const h = Array.from({
      length: 256
    }, (b, E) => Qb(E / 255)).join(","), d = `g_${o(this, As)}_hcm_filter`, f = a.filter = y(this, W, Vl).call(this, d);
    y(this, W, up).call(this, h, h, h, f), y(this, W, DS).call(this, f);
    const g = (b, E) => {
      const w = l[b] / 255, A = c[b] / 255, S = new Array(E + 1);
      for (let x = 0; x <= E; x++)
        S[x] = w + x / E * (A - w);
      return S.join(",");
    };
    return y(this, W, up).call(this, g(0, 5), g(1, 5), g(2, 5), f), a.url = y(this, W, $l).call(this, d), a.url;
  }
  addSelectionHCMFilter(e, n) {
    return this.addHighlightHCMFilter("selection", e, n, "HighlightText", "Highlight");
  }
  addSelectionFilter() {
    return this.addHighlightHCMFilter("selection_default", "black", "white", "HighlightText", "Highlight");
  }
  createSelectionStyle(e = null) {
    const n = e ? this.addSelectionHCMFilter(e.foreground, e.background) : this.addSelectionFilter();
    return n === "none" || !zt.platform.isFirefox ? null : {
      "backdrop-filter": n,
      "background-color": "transparent"
    };
  }
  addAlphaFilter(e) {
    let n = o(this, W, Ke).get(e);
    if (n)
      return n;
    const [r] = y(this, W, Pv).call(this, [e]), s = `alpha_${r}`;
    if (n = o(this, W, Ke).get(s), n)
      return o(this, W, Ke).set(e, n), n;
    const a = `g_${o(this, As)}_alpha_map_${Nt(this, Va)._++}`, l = y(this, W, $l).call(this, a);
    o(this, W, Ke).set(e, l), o(this, W, Ke).set(s, l);
    const c = y(this, W, Vl).call(this, a);
    return y(this, W, OS).call(this, r, c), l;
  }
  addLuminosityFilter(e) {
    let n = o(this, W, Ke).get(e || "luminosity");
    if (n)
      return n;
    let r, s;
    if (e ? ([r] = y(this, W, Pv).call(this, [e]), s = `luminosity_${r}`) : s = "luminosity", n = o(this, W, Ke).get(s), n)
      return o(this, W, Ke).set(e, n), n;
    const a = `g_${o(this, As)}_luminosity_map_${Nt(this, Va)._++}`, l = y(this, W, $l).call(this, a);
    o(this, W, Ke).set(e, l), o(this, W, Ke).set(s, l);
    const c = y(this, W, Vl).call(this, a);
    return y(this, W, $P).call(this, c), e && y(this, W, OS).call(this, r, c), l;
  }
  addKnockoutFilter(e = 0) {
    const n = e > 0 ? Math.min(1 / e, 1e6) : 1e6, r = `knockout_${n}`, s = o(this, W, Ke).get(r);
    if (s)
      return s;
    const a = `g_${o(this, As)}_knockout_filter_${Nt(this, Va)._++}`, l = y(this, W, $l).call(this, a);
    o(this, W, Ke).set(r, l);
    const c = y(this, W, Vl).call(this, a), u = o(this, Je).createElementNS($n, "feComponentTransfer");
    c.append(u);
    const h = o(this, Je).createElementNS($n, "feFuncA");
    return h.setAttribute("type", "linear"), h.setAttribute("slope", `${n}`), h.setAttribute("intercept", "0"), u.append(h), l;
  }
  addHighlightHCMFilter(e, n, r, s, a) {
    var A;
    const l = `${n}-${r}-${s}-${a}`;
    let c = o(this, W, lp).get(e);
    if ((c == null ? void 0 : c.key) === l || (c ? ((A = c.filter) == null || A.remove(), c.key = l, c.url = "none", c.filter = null) : (c = {
      key: l,
      url: "none",
      filter: null
    }, o(this, W, lp).set(e, c)), !n || !r))
      return c.url;
    const [u, h] = [n, r].map(y(this, W, hp).bind(this));
    let d = Math.round(0.2126 * u[0] + 0.7152 * u[1] + 0.0722 * u[2]), f = Math.round(0.2126 * h[0] + 0.7152 * h[1] + 0.0722 * h[2]), [g, v] = [s, a].map(y(this, W, WP).bind(this));
    f < d && ([d, f, g, v] = [f, d, v, g]), y(this, W, RS).call(this);
    const b = (S, x, T) => {
      const k = new Array(256), P = (f - d) / T, _ = S / 255, C = (x - S) / (255 * T);
      let M = 0;
      for (let R = 0; R <= T; R++) {
        const N = Math.round(d + R * P), H = _ + R * C;
        for (let Q = M; Q <= N; Q++)
          k[Q] = H;
        M = N + 1;
      }
      for (let R = M; R < 256; R++)
        k[R] = k[M - 1];
      return k.join(",");
    }, E = `g_${o(this, As)}_hcm_${e}_filter`, w = c.filter = y(this, W, Vl).call(this, E);
    return y(this, W, DS).call(this, w), y(this, W, up).call(this, b(g[0], v[0], 5), b(g[1], v[1], 5), b(g[2], v[2], 5), w), c.url = y(this, W, $l).call(this, E), c.url;
  }
  destroy(e = !1) {
    var n, r, s, a;
    e && ((n = o(this, Uc)) != null && n.size) || ((r = o(this, Ao)) == null || r.parentNode.parentNode.remove(), p(this, Ao, null), (s = o(this, cd)) == null || s.clear(), p(this, cd, null), (a = o(this, Uc)) == null || a.clear(), p(this, Uc, null), p(this, Va, 0));
  }
}
jc = new WeakMap(), cd = new WeakMap(), Ao = new WeakMap(), As = new WeakMap(), Je = new WeakMap(), Uc = new WeakMap(), Va = new WeakMap(), W = new WeakSet(), Ke = function() {
  return o(this, cd) || p(this, cd, /* @__PURE__ */ new Map());
}, lp = function() {
  return o(this, Uc) || p(this, Uc, /* @__PURE__ */ new Map());
}, is = function() {
  if (!o(this, Ao)) {
    const e = o(this, Je).createElement("div"), {
      style: n
    } = e;
    n.colorScheme = "only light", n.visibility = "hidden", n.contain = "strict", n.width = n.height = 0, n.position = "absolute", n.top = n.left = 0, n.zIndex = -1;
    const r = o(this, Je).createElementNS($n, "svg");
    r.setAttribute("width", 0), r.setAttribute("height", 0), p(this, Ao, o(this, Je).createElementNS($n, "defs")), e.append(r), r.append(o(this, Ao)), o(this, Je).body.append(e);
  }
  return o(this, Ao);
}, Pv = function(e) {
  const n = (l) => l && Array.from(l, (c) => c / 255).join(",");
  if (e.length === 1) {
    const l = n(e[0]);
    return [l, l, l];
  }
  const [r, s, a] = e;
  return [n(r), n(s), n(a)];
}, $l = function(e) {
  if (o(this, jc) === void 0) {
    p(this, jc, "");
    const n = o(this, Je).URL;
    n !== o(this, Je).baseURI && (Jw(n) ? dt('#createUrl: ignore "data:"-URL for performance reasons.') : p(this, jc, WT(n, "")));
  }
  return `url(${o(this, jc)}#${e})`;
}, $P = function(e) {
  const n = o(this, Je).createElementNS($n, "feColorMatrix");
  n.setAttribute("type", "matrix"), n.setAttribute("values", "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0.3 0.59 0.11 0 0"), e.append(n);
}, DS = function(e) {
  const n = o(this, Je).createElementNS($n, "feColorMatrix");
  n.setAttribute("type", "matrix"), n.setAttribute("values", "0.2126 0.7152 0.0722 0 0 0.2126 0.7152 0.0722 0 0 0.2126 0.7152 0.0722 0 0 0 0 0 1 0"), e.append(n);
}, Vl = function(e) {
  const n = o(this, Je).createElementNS($n, "filter");
  return n.setAttribute("color-interpolation-filters", "sRGB"), n.setAttribute("id", e), o(this, W, is).append(n), n;
}, cp = function(e, n, r) {
  if (!r)
    return;
  const s = o(this, Je).createElementNS($n, n);
  s.setAttribute("type", "discrete"), s.setAttribute("tableValues", r), e.append(s);
}, up = function(e, n, r, s) {
  const a = o(this, Je).createElementNS($n, "feComponentTransfer");
  s.append(a), y(this, W, cp).call(this, a, "feFuncR", e), y(this, W, cp).call(this, a, "feFuncG", n), y(this, W, cp).call(this, a, "feFuncB", r);
}, OS = function(e, n) {
  const r = o(this, Je).createElementNS($n, "feComponentTransfer");
  n.append(r), y(this, W, cp).call(this, r, "feFuncA", e);
}, hp = function(e) {
  return o(this, W, is).style.color = "CanvasText", o(this, W, is).style.backgroundColor = e, Ty(getComputedStyle(o(this, W, is)).getPropertyValue("background-color"));
}, VP = function(e) {
  return o(this, W, is).style.color = "CanvasText", o(this, W, is).style.backgroundColor = e, Bf(getComputedStyle(o(this, W, is)).getPropertyValue("background-color"));
}, RS = function() {
  o(this, W, is).style.color = "", o(this, W, is).style.backgroundColor = "";
}, WP = function(e) {
  const [n, r, s, a] = y(this, W, VP).call(this, e);
  if (a === 1)
    return [n, r, s];
  const [l, c, u] = y(this, W, hp).call(this, "Canvas");
  return [UA(n, l, a), UA(r, c, a), UA(s, u, a)];
};
function UA(i, t, e) {
  return Math.round(e * i + (1 - e) * t);
}
const aC = new RegExp("\\p{Cc}", "u");
function _R(i) {
  const t = i[0];
  if (i.length < 2 || t !== '"' && t !== "'" || i.at(-1) !== t)
    return !1;
  const e = i.length - 1;
  for (let n = 1; n < e; n++) {
    const r = i[n];
    if (r === t || aC.test(r) || r === "\\" && (++n >= e || aC.test(i[n])))
      return !1;
  }
  return !0;
}
function lC(i) {
  return _R(i) ? i : `"${i.replaceAll(/["\\\p{Cc}]/gu, (e) => e === '"' || e === "\\" ? `\\${e}` : `\\${e.codePointAt(0).toString(16)} `)}"`;
}
var Hc, ud, Dr, Df, GP, XP;
class xR {
  constructor({
    ownerDocument: t = globalThis.document,
    styleElement: e = null
  }) {
    m(this, Df);
    m(this, Hc, /* @__PURE__ */ new Set());
    m(this, ud, /* @__PURE__ */ new Set());
    m(this, Dr, null);
    this._document = t, this.styleElement = null, this.loadingRequests = [], this.loadTestFontId = 0;
  }
  addNativeFontFace(t) {
    o(this, Hc).add(t), this._document.fonts.add(t);
  }
  removeNativeFontFace(t) {
    o(this, Hc).delete(t), this._document.fonts.delete(t);
  }
  insertRule(t) {
    const e = y(this, Df, GP).call(this);
    e.insertRule(t, e.cssRules.length);
  }
  clear() {
    var t;
    for (const e of o(this, Hc))
      this._document.fonts.delete(e);
    if (o(this, Hc).clear(), o(this, ud).clear(), o(this, Dr)) {
      const {
        adoptedStyleSheets: e
      } = this._document;
      e != null && e.includes(o(this, Dr)) && (this._document.adoptedStyleSheets = e.filter((n) => n !== o(this, Dr))), p(this, Dr, null);
    }
    (t = this.styleElement) == null || t.remove(), this.styleElement = null;
  }
  async loadSystemFont({
    systemFontInfo: t,
    disableFontFace: e,
    _inspectFont: n
  }) {
    if (!(!t || o(this, ud).has(t.loadedName))) {
      if (Oe(!e, "loadSystemFont shouldn't be called when `disableFontFace` is set."), this.isFontLoadingAPISupported) {
        const {
          loadedName: r,
          src: s,
          style: a
        } = t, l = new FontFace(r, s, a);
        this.addNativeFontFace(l);
        try {
          await l.load(), o(this, ud).add(r), n == null || n(t);
        } catch {
          dt(`Cannot load system font: ${t.baseFontName}, installing it could help to improve PDF rendering.`), this.removeNativeFontFace(l);
        }
        return;
      }
      Dt("Not implemented: loadSystemFont without the Font Loading API.");
    }
  }
  async bind(t) {
    if (t.attached || t.missingFile && !t.systemFontInfo)
      return;
    if (t.attached = !0, t.systemFontInfo) {
      await this.loadSystemFont(t);
      return;
    }
    if (this.isFontLoadingAPISupported) {
      const n = t.createNativeFontFace();
      if (n) {
        this.addNativeFontFace(n);
        try {
          await n.loaded;
        } catch (r) {
          throw dt(`Failed to load font '${n.family}': '${r}'.`), t.disableFontFace = !0, r;
        }
      }
      return;
    }
    const e = t.createFontFaceRule();
    if (e) {
      if (this.insertRule(e), this.isSyncFontLoadingSupported)
        return;
      await y(this, Df, XP).call(this, t);
    }
  }
  get isFontLoadingAPISupported() {
    var t;
    return G(this, "isFontLoadingAPISupported", !!((t = this._document) != null && t.fonts));
  }
  get isSyncFontLoadingSupported() {
    return G(this, "isSyncFontLoadingSupported", Ni || zt.platform.isFirefox);
  }
}
Hc = new WeakMap(), ud = new WeakMap(), Dr = new WeakMap(), Df = new WeakSet(), GP = function() {
  var e;
  if (o(this, Dr))
    return o(this, Dr);
  const t = ((e = this._document.defaultView) == null ? void 0 : e.CSSStyleSheet) || globalThis.CSSStyleSheet;
  if (!this.styleElement && t) {
    const {
      adoptedStyleSheets: n
    } = this._document;
    if (n) {
      const r = new t();
      return n.push(r), p(this, Dr, r);
    }
  }
  return this.styleElement || (this.styleElement = this._document.createElement("style"), this._document.documentElement.getElementsByTagName("head")[0].append(this.styleElement)), p(this, Dr, this.styleElement.sheet);
}, XP = function(t) {
  function e() {
    for (Oe(!a.done, "completeRequest() cannot be called twice."), a.done = !0; n.length > 0 && n[0].done; ) {
      const C = n.shift();
      setTimeout(C.resolve, 0);
    }
  }
  const {
    loadingRequests: n
  } = this, {
    promise: r,
    resolve: s
  } = Promise.withResolvers(), a = {
    done: !1,
    resolve: s
  };
  n.push(a), this._loadTestFont ?? (this._loadTestFont = atob("T1RUTwALAIAAAwAwQ0ZGIDHtZg4AAAOYAAAAgUZGVE1lkzZwAAAEHAAAABxHREVGABQAFQAABDgAAAAeT1MvMlYNYwkAAAEgAAAAYGNtYXABDQLUAAACNAAAAUJoZWFk/xVFDQAAALwAAAA2aGhlYQdkA+oAAAD0AAAAJGhtdHgD6AAAAAAEWAAAAAZtYXhwAAJQAAAAARgAAAAGbmFtZVjmdH4AAAGAAAAAsXBvc3T/hgAzAAADeAAAACAAAQAAAAEAALZRFsRfDzz1AAsD6AAAAADOBOTLAAAAAM4KHDwAAAAAA+gDIQAAAAgAAgAAAAAAAAABAAADIQAAAFoD6AAAAAAD6AABAAAAAAAAAAAAAAAAAAAAAQAAUAAAAgAAAAQD6AH0AAUAAAKKArwAAACMAooCvAAAAeAAMQECAAACAAYJAAAAAAAAAAAAAQAAAAAAAAAAAAAAAFBmRWQAwAAuAC4DIP84AFoDIQAAAAAAAQAAAAAAAAAAACAAIAABAAAADgCuAAEAAAAAAAAAAQAAAAEAAAAAAAEAAQAAAAEAAAAAAAIAAQAAAAEAAAAAAAMAAQAAAAEAAAAAAAQAAQAAAAEAAAAAAAUAAQAAAAEAAAAAAAYAAQAAAAMAAQQJAAAAAgABAAMAAQQJAAEAAgABAAMAAQQJAAIAAgABAAMAAQQJAAMAAgABAAMAAQQJAAQAAgABAAMAAQQJAAUAAgABAAMAAQQJAAYAAgABWABYAAAAAAAAAwAAAAMAAAAcAAEAAAAAADwAAwABAAAAHAAEACAAAAAEAAQAAQAAAC7//wAAAC7////TAAEAAAAAAAABBgAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAAAAAD/gwAyAAAAAQAAAAAAAAAAAAAAAAAAAAABAAQEAAEBAQJYAAEBASH4DwD4GwHEAvgcA/gXBIwMAYuL+nz5tQXkD5j3CBLnEQACAQEBIVhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYAAABAQAADwACAQEEE/t3Dov6fAH6fAT+fPp8+nwHDosMCvm1Cvm1DAz6fBQAAAAAAAABAAAAAMmJbzEAAAAAzgTjFQAAAADOBOQpAAEAAAAAAAAADAAUAAQAAAABAAAAAgABAAAAAAAAAAAD6AAAAAAAAA=="));
  function l(C, M) {
    return C.charCodeAt(M) << 24 | C.charCodeAt(M + 1) << 16 | C.charCodeAt(M + 2) << 8 | C.charCodeAt(M + 3) & 255;
  }
  function c(C) {
    return String.fromCharCode(C >> 24 & 255, C >> 16 & 255, C >> 8 & 255, C & 255);
  }
  function u(C, M, R, N) {
    const H = C.substring(0, M), Q = C.substring(M + R);
    return H + N + Q;
  }
  let h, d;
  const f = this._document.createElement("canvas");
  f.width = 1, f.height = 1;
  const g = f.getContext("2d");
  let v = 0;
  function b(C, M) {
    if (++v > 30) {
      dt("Load test font never loaded."), M();
      return;
    }
    if (g.font = "30px " + C, g.fillText(".", 0, 20), g.getImageData(0, 0, 1, 1).data[3] > 0) {
      M();
      return;
    }
    setTimeout(b.bind(null, C, M));
  }
  const E = `lt${Date.now()}${this.loadTestFontId++}`;
  let w = this._loadTestFont;
  w = u(w, 976, E.length, E);
  const S = 16, x = 1482184792;
  let T = l(w, S);
  for (h = 0, d = E.length - 3; h < d; h += 4)
    T = T - x + l(E, h) | 0;
  h < E.length && (T = T - x + l(E + "XXX", h) | 0), w = u(w, S, 4, c(T));
  const k = `url(data:font/opentype;base64,${btoa(w)});`, P = `@font-face {font-family:"${E}";src:${k}}`;
  this.insertRule(P);
  const _ = this._document.createElement("div");
  _.style.visibility = "hidden", _.style.width = _.style.height = "10px", _.style.position = "absolute", _.style.top = _.style.left = "0px";
  for (const C of [t.loadedName, E]) {
    const M = this._document.createElement("span");
    M.textContent = "Hi", M.style.fontFamily = C, _.append(M);
  }
  return this._document.body.append(_), b(E, () => {
    _.remove(), e();
  }), r;
};
var Zg, ke;
class CR {
  constructor(t, e = null, n, r) {
    m(this, Zg, /* @__PURE__ */ new Map());
    m(this, ke);
    p(this, ke, t), this._inspectFont = e, n && (this.charProcOperatorList = n), r && Object.assign(this, r);
  }
  createNativeFontFace() {
    var n;
    const {
      data: t
    } = this;
    if (!t || this.disableFontFace)
      return null;
    let e;
    if (!this.cssFontInfo)
      e = new FontFace(this.loadedName, t, {});
    else {
      const r = {
        weight: this.cssFontInfo.fontWeight
      };
      this.cssFontInfo.italicAngle && (r.style = `oblique ${this.cssFontInfo.italicAngle}deg`), e = new FontFace(lC(this.cssFontInfo.fontFamily), t, r);
    }
    return (n = this._inspectFont) == null || n.call(this, this), e;
  }
  createFontFaceRule() {
    var r;
    const {
      data: t
    } = this;
    if (!t || this.disableFontFace)
      return null;
    const e = `url(data:${this.mimetype};base64,${t.toBase64()});`;
    let n;
    if (!this.cssFontInfo)
      n = `@font-face {font-family:"${this.loadedName}";src:${e}}`;
    else {
      let s = `font-weight: ${this.cssFontInfo.fontWeight};`;
      this.cssFontInfo.italicAngle && (s += `font-style: oblique ${this.cssFontInfo.italicAngle}deg;`), n = `@font-face {font-family:${lC(this.cssFontInfo.fontFamily)};${s}src:${e}}`;
    }
    return (r = this._inspectFont) == null || r.call(this, this, e), n;
  }
  getPathGenerator(t, e) {
    let n = o(this, Zg).get(e);
    if (n)
      return n;
    const r = `${this.loadedName}_path_${e}`;
    let s;
    try {
      s = t.get(r);
    } catch (a) {
      dt(`getPathGenerator - ignoring character: "${a}".`);
    }
    return n = XT(s == null ? void 0 : s.path), this.fontExtraProperties || t.delete(r), o(this, Zg).set(e, n), n;
  }
  get black() {
    return o(this, ke).black;
  }
  get bold() {
    return o(this, ke).bold;
  }
  get disableFontFace() {
    return o(this, ke).disableFontFace;
  }
  set disableFontFace(t) {
    G(this, "disableFontFace", !!t);
  }
  get fontExtraProperties() {
    return o(this, ke).fontExtraProperties;
  }
  get isInvalidPDFjsFont() {
    return o(this, ke).isInvalidPDFjsFont;
  }
  get isType3Font() {
    return o(this, ke).isType3Font;
  }
  get italic() {
    return o(this, ke).italic;
  }
  get missingFile() {
    return o(this, ke).missingFile;
  }
  get remeasure() {
    return o(this, ke).remeasure;
  }
  get vertical() {
    return o(this, ke).vertical;
  }
  get bbox() {
    return o(this, ke).bbox;
  }
  get fontMatrix() {
    return o(this, ke).fontMatrix;
  }
  get fallbackName() {
    return o(this, ke).fallbackName;
  }
  get loadedName() {
    return o(this, ke).loadedName;
  }
  get mimetype() {
    return this.missingFile ? null : "font/opentype";
  }
  get data() {
    return o(this, ke).data;
  }
  clearData() {
    o(this, ke).clearData();
  }
  get cssFontInfo() {
    return o(this, ke).cssFontInfo;
  }
  get systemFontInfo() {
    return o(this, ke).systemFontInfo;
  }
}
Zg = new WeakMap(), ke = new WeakMap();
var Jg, tm;
class eA {
  constructor(t, e, n) {
    m(this, Jg, null);
    m(this, tm, null);
    D(this, "_fullReader", null);
    D(this, "_rangeReaders", /* @__PURE__ */ new Set());
    D(this, "_source", null);
    this._source = t, p(this, Jg, e), p(this, tm, n);
  }
  get _progressiveDataLength() {
    var t;
    return ((t = this._fullReader) == null ? void 0 : t._loaded) ?? 0;
  }
  getFullReader() {
    return Oe(!this._fullReader, "BasePDFStream.getFullReader can only be called once."), this._fullReader = new (o(this, Jg))(this);
  }
  getRangeReader(t, e) {
    if (e <= this._progressiveDataLength)
      return null;
    const n = new (o(this, tm))(this, t, e);
    return this._rangeReaders.add(n), n;
  }
  cancelAllRequests(t) {
    var e;
    (e = this._fullReader) == null || e.cancel(t);
    for (const n of new Set(this._rangeReaders))
      n.cancel(t);
  }
}
Jg = new WeakMap(), tm = new WeakMap();
class nA {
  constructor(t) {
    D(this, "onProgress", null);
    D(this, "_contentLength", 0);
    D(this, "_filename", null);
    D(this, "_headersCapability", Promise.withResolvers());
    D(this, "_isRangeSupported", !1);
    D(this, "_isStreamingSupported", !1);
    D(this, "_loaded", 0);
    D(this, "_stream", null);
    this._stream = t;
  }
  _callOnProgress() {
    var t;
    (t = this.onProgress) == null || t.call(this, {
      loaded: this._loaded,
      total: this._contentLength
    });
  }
  get headersReady() {
    return this._headersCapability.promise;
  }
  get filename() {
    return this._filename;
  }
  get contentLength() {
    return this._contentLength;
  }
  get isRangeSupported() {
    return this._isRangeSupported;
  }
  get isStreamingSupported() {
    return this._isStreamingSupported;
  }
  async read() {
    Dt("Abstract method `read` called");
  }
  cancel(t) {
    Dt("Abstract method `cancel` called");
  }
}
class iA {
  constructor(t, e, n) {
    D(this, "_stream", null);
    this._stream = t;
  }
  async read() {
    Dt("Abstract method `read` called");
  }
  cancel(t) {
    Dt("Abstract method `cancel` called");
  }
}
function kR(i) {
  let t = !0, e = n("filename\\*", "i").exec(i);
  if (e) {
    e = e[1];
    let h = l(e);
    return h = unescape(h), h = c(h), h = u(h), s(h);
  }
  if (e = a(i), e) {
    const h = u(e);
    return s(h);
  }
  if (e = n("filename", "i").exec(i), e) {
    e = e[1];
    let h = l(e);
    return h = u(h), s(h);
  }
  function n(h, d) {
    return new RegExp("(?:^|;)\\s*" + h + '\\s*=\\s*([^";\\s][^;\\s]*|"(?:[^"\\\\]|\\\\"?)+"?)', d);
  }
  function r(h, d) {
    if (h) {
      if (!/^[\x00-\xFF]+$/.test(d))
        return d;
      try {
        const f = new TextDecoder(h, {
          fatal: !0
        }), g = Zw(d);
        d = f.decode(g), t = !1;
      } catch {
      }
    }
    return d;
  }
  function s(h) {
    return t && /[\x80-\xff]/.test(h) && (h = r("utf-8", h), t && (h = r("iso-8859-1", h))), h;
  }
  function a(h) {
    const d = [];
    let f;
    const g = n("filename\\*((?!0\\d)\\d+)(\\*?)", "ig");
    for (; (f = g.exec(h)) !== null; ) {
      let [, b, E, w] = f;
      if (b = parseInt(b, 10), b in d) {
        if (b === 0)
          break;
        continue;
      }
      d[b] = [E, w];
    }
    const v = [];
    for (let b = 0; b < d.length && b in d; ++b) {
      let [E, w] = d[b];
      w = l(w), E && (w = unescape(w), b === 0 && (w = c(w))), v.push(w);
    }
    return v.join("");
  }
  function l(h) {
    if (h.startsWith('"')) {
      const d = h.slice(1).split('\\"');
      for (let f = 0; f < d.length; ++f) {
        const g = d[f].indexOf('"');
        g !== -1 && (d[f] = d[f].slice(0, g), d.length = f + 1), d[f] = d[f].replaceAll(/\\(.)/g, "$1");
      }
      h = d.join('"');
    }
    return h;
  }
  function c(h) {
    const d = h.indexOf("'");
    if (d === -1)
      return h;
    const f = h.slice(0, d), v = h.slice(d + 1).replace(/^[^']*'/, "");
    return r(f, v);
  }
  function u(h) {
    return !h.startsWith("=?") || /[\x00-\x19\x80-\xff]/.test(h) ? h : h.replaceAll(/=\?([\w-]*)\?([QB])\?((?:[^?]|\?(?!=))*)\?=/gi, function(d, f, g, v) {
      if (g === "q" || g === "Q")
        return v = v.replaceAll("_", " ").replaceAll(/=([0-9a-f]{2})/gi, (b, E) => String.fromCharCode(parseInt(E, 16))), r(f, v);
      try {
        v = atob(v);
      } catch {
      }
      return r(f, v);
    });
  }
  return "";
}
function YP(i, t) {
  const e = new Headers();
  if (!i || !t || typeof t != "object")
    return e;
  for (const n in t) {
    const r = t[n];
    r !== void 0 && e.append(n, r);
  }
  return e;
}
function TR(i) {
  let t = i.length;
  for (; t > 0 && i[t - 1] !== " " && /\s/.test(i[t - 1]); )
    t--;
  return i.slice(0, t);
}
function rA(i) {
  var t;
  return ((t = URL.parse(i)) == null ? void 0 : t.origin) ?? null;
}
function KP({
  responseHeaders: i,
  isHttp: t,
  rangeChunkSize: e,
  disableRange: n
}) {
  const r = {
    contentLength: 0,
    isRangeSupported: !1
  }, s = parseInt(i.get("Content-Length"), 10);
  return !Number.isInteger(s) || (r.contentLength = s, s <= 2 * e) || n || !t || i.get("Accept-Ranges") !== "bytes" || (i.get("Content-Encoding") || "identity") === "identity" && (r.isRangeSupported = !0), r;
}
function qP(i) {
  const t = i.get("Content-Disposition");
  if (t) {
    let e = kR(t);
    if (e.includes("%"))
      try {
        e = decodeURIComponent(e);
      } catch {
      }
    if (c_(e))
      return e;
  }
  return null;
}
function sA(i, t) {
  return new F0(`Unexpected server response (${i}) while retrieving PDF "${t.href}".`, i, i === 404 || i === 0 && t.protocol === "file:");
}
function QP(i, t) {
  if (i !== t)
    throw new Error(`Expected range response-origin "${i}" to match "${t}".`);
}
function ZP(i, t, e, n) {
  return fetch(i, {
    method: "GET",
    headers: t,
    signal: n.signal,
    mode: "cors",
    credentials: e ? "include" : "same-origin",
    redirect: "follow"
  });
}
function JP(i, t) {
  if (i !== 200 && i !== 206)
    throw sA(i, t);
}
function oA(i) {
  if (i instanceof Uint8Array)
    return i.buffer;
  if (i instanceof ArrayBuffer)
    return i;
  throw new Error(`getArrayBuffer - unexpected data: ${i}`);
}
class PR extends eA {
  constructor(e) {
    super(e, MR, IR);
    D(this, "_responseOrigin", null);
    const {
      httpHeaders: n,
      url: r
    } = e;
    Oe(/https?:/.test(r.protocol), "PDFFetchStream only supports http(s):// URLs."), this.headers = YP(!0, n);
  }
}
class MR extends nA {
  constructor(e) {
    super(e);
    D(this, "_abortController", new AbortController());
    D(this, "_reader", null);
    const {
      disableRange: n,
      disableStream: r,
      rangeChunkSize: s,
      url: a,
      withCredentials: l
    } = e._source;
    this._isStreamingSupported = !r;
    const c = new Headers(e.headers);
    ZP(a, c, l, this._abortController).then((u) => {
      e._responseOrigin = rA(u.url), JP(u.status, a), this._reader = u.body.getReader();
      const h = u.headers, {
        contentLength: d,
        isRangeSupported: f
      } = KP({
        responseHeaders: h,
        isHttp: !0,
        rangeChunkSize: s,
        disableRange: n
      });
      this._contentLength = d, this._isRangeSupported = f, this._filename = qP(h), !this._isStreamingSupported && this._isRangeSupported && this.cancel(new Dl("Streaming is disabled.")), this._headersCapability.resolve();
    }).catch(this._headersCapability.reject);
  }
  async read() {
    await this._headersCapability.promise;
    const {
      value: e,
      done: n
    } = await this._reader.read();
    return n ? {
      value: e,
      done: n
    } : (this._loaded += e.byteLength, this._callOnProgress(), {
      value: oA(e),
      done: !1
    });
  }
  cancel(e) {
    var n;
    (n = this._reader) == null || n.cancel(e).catch(() => {
    }), this._abortController.abort();
  }
}
class IR extends iA {
  constructor(e, n, r) {
    super(e, n, r);
    D(this, "_abortController", new AbortController());
    D(this, "_readCapability", Promise.withResolvers());
    D(this, "_reader", null);
    const {
      url: s,
      withCredentials: a
    } = e._source, l = new Headers(e.headers);
    l.append("Range", `bytes=${n}-${r - 1}`), ZP(s, l, a, this._abortController).then((c) => {
      const u = rA(c.url);
      QP(u, e._responseOrigin), JP(c.status, s), this._reader = c.body.getReader(), this._readCapability.resolve();
    }).catch(this._readCapability.reject), this._readCapability.promise.catch(() => {
    });
  }
  async read() {
    await this._readCapability.promise;
    const {
      value: e,
      done: n
    } = await this._reader.read();
    return n ? {
      value: e,
      done: n
    } : {
      value: oA(e),
      done: !1
    };
  }
  cancel(e) {
    var n;
    (n = this._reader) == null || n.cancel(e).catch(() => {
    }), this._abortController.abort();
  }
}
function cC(i) {
  return i instanceof Uint8Array && i.byteLength === i.buffer.byteLength ? i.buffer : new Uint8Array(i).buffer;
}
function aA() {
  for (const i of this._requests)
    i.resolve({
      value: void 0,
      done: !0
    });
  this._requests.length = 0;
}
var cw, tM;
class DR extends eA {
  constructor(e) {
    super(e, OR, RR);
    m(this, cw);
    D(this, "_progressiveDone", !1);
    D(this, "_queuedChunks", []);
    const {
      pdfDataRangeTransport: n
    } = e, {
      initialData: r,
      progressiveDone: s
    } = n;
    if ((r == null ? void 0 : r.length) > 0) {
      const l = cC(r);
      this._queuedChunks.push(l);
    }
    this._progressiveDone = s;
    const a = (l) => {
      var c;
      switch (l.type) {
        case "range":
        case "progressiveRead":
          y(this, cw, tM).call(this, l.begin, l.chunk);
          break;
        case "progressiveDone":
          (c = this._fullReader) == null || c.progressiveDone(), this._progressiveDone = !0;
          break;
      }
    };
    n.transportReady(a);
  }
  getFullReader() {
    const e = super.getFullReader();
    return this._queuedChunks = null, e;
  }
  getRangeReader(e, n) {
    const r = super.getRangeReader(e, n);
    return r && (r.onDone = () => this._rangeReaders.delete(r), this._source.pdfDataRangeTransport.requestDataRange(e, n)), r;
  }
  cancelAllRequests(e) {
    super.cancelAllRequests(e), this._source.pdfDataRangeTransport.abort();
  }
}
cw = new WeakSet(), tM = function(e, n) {
  const r = cC(n);
  if (e === void 0)
    this._fullReader ? this._fullReader._enqueue(r) : this._queuedChunks.push(r);
  else {
    const s = this._rangeReaders.keys().find((a) => a._begin === e);
    Oe(s, "#onReceiveData - no `PDFDataTransportStreamRangeReader` instance found."), s._enqueue(r);
  }
};
var em;
class OR extends nA {
  constructor(e) {
    super(e);
    m(this, em, aA.bind(this));
    D(this, "_done", !1);
    D(this, "_queuedChunks", null);
    D(this, "_requests", []);
    const {
      pdfDataRangeTransport: n,
      disableRange: r,
      disableStream: s
    } = e._source, {
      length: a,
      contentDispositionFilename: l
    } = n;
    this._queuedChunks = e._queuedChunks || [];
    for (const u of this._queuedChunks)
      this._loaded += u.byteLength;
    this._done = e._progressiveDone, this._contentLength = a, this._isStreamingSupported = !s, this._isRangeSupported = !r, c_(l) && (this._filename = l), this._headersCapability.resolve();
    const c = this._loaded;
    Promise.resolve().then(() => {
      c > 0 && this._loaded === c && this._callOnProgress();
    });
  }
  _enqueue(e) {
    this._done || (this._requests.length > 0 ? this._requests.shift().resolve({
      value: e,
      done: !1
    }) : this._queuedChunks.push(e), this._loaded += e.byteLength, this._callOnProgress());
  }
  async read() {
    if (this._queuedChunks.length > 0)
      return {
        value: this._queuedChunks.shift(),
        done: !1
      };
    if (this._done)
      return {
        value: void 0,
        done: !0
      };
    const e = Promise.withResolvers();
    return this._requests.push(e), e.promise;
  }
  cancel(e) {
    this._done = !0, o(this, em).call(this);
  }
  progressiveDone() {
    this._done || (this._done = !0), this._queuedChunks.length === 0 && o(this, em).call(this);
  }
}
em = new WeakMap();
var nm;
class RR extends iA {
  constructor(e, n, r) {
    super(e, n, r);
    m(this, nm, aA.bind(this));
    D(this, "onDone", null);
    D(this, "_begin", -1);
    D(this, "_done", !1);
    D(this, "_queuedChunk", null);
    D(this, "_requests", []);
    this._begin = n;
  }
  _enqueue(e) {
    var n;
    this._done || (this._requests.length === 0 ? this._queuedChunk = e : (this._requests.shift().resolve({
      value: e,
      done: !1
    }), o(this, nm).call(this)), this._done = !0, (n = this.onDone) == null || n.call(this));
  }
  async read() {
    if (this._queuedChunk) {
      const n = this._queuedChunk;
      return this._queuedChunk = null, {
        value: n,
        done: !1
      };
    }
    if (this._done)
      return {
        value: void 0,
        done: !0
      };
    const e = Promise.withResolvers();
    return this._requests.push(e), e.promise;
  }
  cancel(e) {
    var n;
    this._done = !0, o(this, nm).call(this), (n = this.onDone) == null || n.call(this);
  }
}
nm = new WeakMap();
const HA = 200, uC = 206;
function LR(i) {
  return typeof i != "string" ? i : Zw(i).buffer;
}
var bs, Of, eM, nM;
class FR extends eA {
  constructor(e) {
    super(e, NR, BR);
    m(this, Of);
    m(this, bs, /* @__PURE__ */ new WeakMap());
    D(this, "_responseOrigin", null);
    const {
      httpHeaders: n,
      url: r
    } = e;
    this.url = r, this.isHttp = /https?:/.test(r.protocol), this.headers = YP(this.isHttp, n);
  }
  _request(e) {
    const n = new XMLHttpRequest(), r = {
      validateStatus: null,
      onHeadersReceived: e.onHeadersReceived,
      onDone: e.onDone,
      onError: e.onError,
      onProgress: e.onProgress
    };
    o(this, bs).set(n, r), n.open("GET", this.url), n.withCredentials = this._source.withCredentials;
    for (const [s, a] of this.headers)
      n.setRequestHeader(s, a);
    return this.isHttp && "begin" in e && "end" in e ? (n.setRequestHeader("Range", `bytes=${e.begin}-${e.end - 1}`), r.validateStatus = (s) => s === uC || s === HA) : r.validateStatus = (s) => s === HA, n.responseType = "arraybuffer", Oe(e.onError, "Expected `onError` callback to be provided."), n.onerror = () => e.onError(n.status), n.onreadystatechange = y(this, Of, nM).bind(this, n), n.onprogress = y(this, Of, eM).bind(this, n), n.send(null), n;
  }
  _abortRequest(e) {
    o(this, bs).has(e) && (o(this, bs).delete(e), e.abort());
  }
  getRangeReader(e, n) {
    const r = super.getRangeReader(e, n);
    return r && (r.onClosed = () => this._rangeReaders.delete(r)), r;
  }
}
bs = new WeakMap(), Of = new WeakSet(), eM = function(e, n) {
  var s;
  const r = o(this, bs).get(e);
  (s = r == null ? void 0 : r.onProgress) == null || s.call(r, n);
}, nM = function(e, n) {
  const r = o(this, bs).get(e);
  if (!r || (e.readyState >= 2 && r.onHeadersReceived && (r.onHeadersReceived(), delete r.onHeadersReceived), e.readyState !== 4) || !o(this, bs).has(e))
    return;
  if (o(this, bs).delete(e), e.status === 0 && this.isHttp) {
    r.onError(e.status);
    return;
  }
  const s = e.status || HA;
  if (!r.validateStatus(s)) {
    r.onError(e.status);
    return;
  }
  const a = LR(e.response);
  if (s === uC) {
    const l = e.getResponseHeader("Content-Range");
    /bytes \d+-\d+\/\d+/.test(l) ? r.onDone(a) : (dt('Missing or invalid "Content-Range" header.'), r.onError(0));
  } else a ? r.onDone(a) : r.onError(e.status);
};
var im, Vs, iM, rM, sM, oM;
class NR extends nA {
  constructor(e) {
    super(e);
    m(this, Vs);
    m(this, im, aA.bind(this));
    D(this, "_cachedChunks", []);
    D(this, "_done", !1);
    D(this, "_requests", []);
    D(this, "_storedError", null);
    this._fullRequestXhr = e._request({
      onHeadersReceived: y(this, Vs, iM).bind(this),
      onDone: y(this, Vs, rM).bind(this),
      onError: y(this, Vs, sM).bind(this),
      onProgress: y(this, Vs, oM).bind(this)
    });
  }
  async read() {
    if (await this._headersCapability.promise, this._storedError)
      throw this._storedError;
    if (this._cachedChunks.length > 0)
      return {
        value: this._cachedChunks.shift(),
        done: !1
      };
    if (this._done)
      return {
        value: void 0,
        done: !0
      };
    const e = Promise.withResolvers();
    return this._requests.push(e), e.promise;
  }
  cancel(e) {
    this._done = !0, this._headersCapability.reject(e), o(this, im).call(this), this._stream._abortRequest(this._fullRequestXhr), this._fullRequestXhr = null;
  }
}
im = new WeakMap(), Vs = new WeakSet(), iM = function() {
  const e = this._stream, {
    disableRange: n,
    rangeChunkSize: r
  } = e._source, s = this._fullRequestXhr;
  e._responseOrigin = rA(s.responseURL);
  const a = s.getAllResponseHeaders(), l = new Headers(a ? TR(a.trimStart()).split(/[\r\n]+/).map((h) => {
    const [d, ...f] = h.split(": ");
    return [d, f.join(": ")];
  }) : []), {
    contentLength: c,
    isRangeSupported: u
  } = KP({
    responseHeaders: l,
    isHttp: e.isHttp,
    rangeChunkSize: r,
    disableRange: n
  });
  this._contentLength = c, this._isRangeSupported = u, this._filename = qP(l), this._isRangeSupported && e._abortRequest(s), this._headersCapability.resolve();
}, rM = function(e) {
  this._requests.length > 0 ? this._requests.shift().resolve({
    value: e,
    done: !1
  }) : this._cachedChunks.push(e), this._done = !0, this._cachedChunks.length === 0 && o(this, im).call(this);
}, sM = function(e) {
  this._storedError = sA(e, this._stream.url), this._headersCapability.reject(this._storedError);
  for (const n of this._requests)
    n.reject(this._storedError);
  this._requests.length = 0, this._cachedChunks.length = 0;
}, oM = function(e) {
  var n;
  (n = this.onProgress) == null || n.call(this, {
    loaded: e.loaded,
    total: e.lengthComputable ? e.total : this._contentLength
  });
};
var rm, ea, aM, lM, LS;
class BR extends iA {
  constructor(e, n, r) {
    super(e, n, r);
    m(this, ea);
    m(this, rm, aA.bind(this));
    D(this, "onClosed", null);
    D(this, "_done", !1);
    D(this, "_queuedChunk", null);
    D(this, "_requests", []);
    D(this, "_storedError", null);
    this._requestXhr = e._request({
      begin: n,
      end: r,
      onHeadersReceived: y(this, ea, aM).bind(this),
      onDone: y(this, ea, lM).bind(this),
      onError: y(this, ea, LS).bind(this),
      onProgress: null
    });
  }
  async read() {
    if (this._storedError)
      throw this._storedError;
    if (this._queuedChunk !== null) {
      const n = this._queuedChunk;
      return this._queuedChunk = null, {
        value: n,
        done: !1
      };
    }
    if (this._done)
      return {
        value: void 0,
        done: !0
      };
    const e = Promise.withResolvers();
    return this._requests.push(e), e.promise;
  }
  cancel(e) {
    var n;
    this._done = !0, o(this, rm).call(this), this._stream._abortRequest(this._requestXhr), (n = this.onClosed) == null || n.call(this);
  }
}
rm = new WeakMap(), ea = new WeakSet(), aM = function() {
  var n;
  const e = rA((n = this._requestXhr) == null ? void 0 : n.responseURL);
  try {
    QP(e, this._stream._responseOrigin);
  } catch (r) {
    this._storedError = r, y(this, ea, LS).call(this, 0);
  }
}, lM = function(e) {
  var n;
  this._requests.length > 0 ? this._requests.shift().resolve({
    value: e,
    done: !1
  }) : this._queuedChunk = e, this._done = !0, o(this, rm).call(this), (n = this.onClosed) == null || n.call(this);
}, LS = function(e) {
  this._storedError ?? (this._storedError = sA(e, this._stream.url));
  for (const n of this._requests)
    n.reject(this._storedError);
  this._requests.length = 0, this._queuedChunk = null;
};
function cM(i, t = null) {
  const e = process.getBuiltinModule("fs"), {
    Readable: n
  } = process.getBuiltinModule("stream"), r = e.createReadStream(i, t);
  return n.toWeb(r);
}
class zR extends eA {
  constructor(t) {
    super(t, jR, UR);
    const {
      url: e
    } = t;
    Oe(e.protocol === "file:", "PDFNodeStream only supports file:// URLs.");
  }
}
class jR extends nA {
  constructor(e) {
    super(e);
    D(this, "_reader", null);
    const {
      disableRange: n,
      disableStream: r,
      rangeChunkSize: s,
      url: a
    } = e._source;
    this._isStreamingSupported = !r, process.getBuiltinModule("fs/promises").lstat(a).then((c) => {
      const u = cM(a);
      this._reader = u.getReader();
      const {
        size: h
      } = c;
      this._contentLength = h, this._isRangeSupported = !n && h > 2 * s, !this._isStreamingSupported && this._isRangeSupported && this.cancel(new Dl("Streaming is disabled.")), this._headersCapability.resolve();
    }).catch((c) => {
      c.code === "ENOENT" && (c = sA(0, a)), this._headersCapability.reject(c);
    });
  }
  async read() {
    await this._headersCapability.promise;
    const {
      value: e,
      done: n
    } = await this._reader.read();
    return n ? {
      value: e,
      done: n
    } : (this._loaded += e.byteLength, this._callOnProgress(), {
      value: oA(e),
      done: !1
    });
  }
  cancel(e) {
    var n;
    (n = this._reader) == null || n.cancel(e).catch(() => {
    });
  }
}
class UR extends iA {
  constructor(e, n, r) {
    super(e, n, r);
    D(this, "_readCapability", Promise.withResolvers());
    D(this, "_reader", null);
    const {
      url: s
    } = e._source;
    try {
      const a = cM(s, {
        start: n,
        end: r - 1
      });
      this._reader = a.getReader(), this._readCapability.resolve();
    } catch (a) {
      this._readCapability.reject(a);
    }
    this._readCapability.promise.catch(() => {
    });
  }
  async read() {
    await this._readCapability.promise;
    const {
      value: e,
      done: n
    } = await this._reader.read();
    return n ? {
      value: e,
      done: n
    } : {
      value: oA(e),
      done: !1
    };
  }
  cancel(e) {
    var n;
    (n = this._reader) == null || n.cancel(e).catch(() => {
    });
  }
}
function HR(i) {
  return Op(i) ? PR : Ni ? zR : FR;
}
var sm, om, am, lm;
class In {
  static get rendererPorts() {
    return o(this, om);
  }
  static set rendererPorts(t) {
    if (!Array.isArray(t) || !t.every((e) => typeof Worker < "u" && e instanceof Worker))
      throw new Error("Invalid `rendererPorts` type.");
    p(this, om, t);
  }
  static get rendererSrc() {
    return o(this, am);
  }
  static set rendererSrc(t) {
    if (typeof t != "string")
      throw new Error("Invalid `rendererSrc` type.");
    p(this, am, t);
  }
  static get workerPort() {
    return o(this, sm);
  }
  static set workerPort(t) {
    if (!(typeof Worker < "u" && t instanceof Worker) && t !== null)
      throw new Error("Invalid `workerPort` type.");
    p(this, sm, t);
  }
  static get workerSrc() {
    return o(this, lm);
  }
  static set workerSrc(t) {
    if (typeof t != "string")
      throw new Error("Invalid `workerSrc` type.");
    p(this, lm, t);
  }
}
sm = new WeakMap(), om = new WeakMap(), am = new WeakMap(), lm = new WeakMap(), m(In, sm, null), m(In, om, []), m(In, am, ""), m(In, lm, "");
var hd, cm;
class $R {
  constructor({
    parsedData: t,
    rawData: e
  }) {
    m(this, hd);
    m(this, cm);
    p(this, hd, t), p(this, cm, e);
  }
  getRaw() {
    return o(this, cm);
  }
  get(t) {
    return o(this, hd).get(t) ?? null;
  }
  [Symbol.iterator]() {
    return o(this, hd).entries();
  }
}
hd = new WeakMap(), cm = new WeakMap();
class uM {
}
D(uM, "strings", ["fontFamily", "fontWeight", "italicAngle"]);
class hM {
}
D(hM, "strings", ["css", "loadedName", "baseFontName", "src"]);
const os = class os {
};
D(os, "bools", ["black", "bold", "disableFontFace", "fontExtraProperties", "isInvalidPDFjsFont", "isType3Font", "italic", "missingFile", "remeasure", "vertical"]), D(os, "strings", ["fallbackName", "loadedName"]), D(os, "OFFSET_BBOX", Math.ceil(os.bools.length * 2 / 8)), D(os, "OFFSET_FONT_MATRIX", os.OFFSET_BBOX + 1 + 2 * 4), D(os, "OFFSET_STRINGS", os.OFFSET_FONT_MATRIX + 1 + 8 * 6);
let ca = os;
class Wn {
}
D(Wn, "KIND", 0), D(Wn, "HAS_BBOX", 1), D(Wn, "HAS_BACKGROUND", 2), D(Wn, "SHADING_TYPE", 3), D(Wn, "N_COORD", 4), D(Wn, "N_COLOR", 8), D(Wn, "N_STOP", 12), D(Wn, "N_FIGURES", 16);
class VR {
  static get decoder() {
    return G(this, "decoder", new TextDecoder());
  }
  static get encoder() {
    return G(this, "encoder", new TextEncoder());
  }
}
function Lp(i, t, e, n = 0) {
  const {
    decoder: r
  } = VR;
  for (let a = 0; a < e; a++)
    n += t.getUint32(n) + 4;
  const s = t.getUint32(n);
  return r.decode(new Uint8Array(i, n + 4, s));
}
var um, hm, dd, Mv;
class WR {
  constructor(t) {
    m(this, dd);
    m(this, um);
    m(this, hm);
    p(this, um, t), p(this, hm, new DataView(t));
  }
  get fontFamily() {
    return G(this, "fontFamily", y(this, dd, Mv).call(this, 0));
  }
  get fontWeight() {
    return G(this, "fontWeight", y(this, dd, Mv).call(this, 1));
  }
  get italicAngle() {
    return G(this, "italicAngle", y(this, dd, Mv).call(this, 2));
  }
}
um = new WeakMap(), hm = new WeakMap(), dd = new WeakSet(), Mv = function(t) {
  return Oe(t < uM.strings.length, "Invalid string index"), Lp(o(this, um), o(this, hm), t);
};
var $c, Wa, Vc, dp;
class GR {
  constructor(t) {
    m(this, Vc);
    m(this, $c);
    m(this, Wa);
    p(this, $c, t), p(this, Wa, new DataView(t));
  }
  get css() {
    return G(this, "css", y(this, Vc, dp).call(this, 0));
  }
  get loadedName() {
    return G(this, "loadedName", y(this, Vc, dp).call(this, 1));
  }
  get baseFontName() {
    return G(this, "baseFontName", y(this, Vc, dp).call(this, 2));
  }
  get src() {
    return G(this, "src", y(this, Vc, dp).call(this, 3));
  }
  get style() {
    let t = 0;
    t += 4 + o(this, Wa).getUint32(t);
    const e = Lp(o(this, $c), o(this, Wa), 0, t), n = Lp(o(this, $c), o(this, Wa), 1, t);
    return G(this, "style", {
      style: e,
      weight: n
    });
  }
}
$c = new WeakMap(), Wa = new WeakMap(), Vc = new WeakSet(), dp = function(t) {
  return Oe(t < hM.strings.length, "Invalid string index"), Lp(o(this, $c), o(this, Wa), t, 4);
};
var Or, ar, fe, _r, FS, NS, fp;
class XR {
  constructor(t) {
    m(this, fe);
    m(this, Or);
    m(this, ar);
    p(this, Or, t), p(this, ar, new DataView(t));
  }
  get black() {
    return G(this, "black", y(this, fe, _r).call(this, 0));
  }
  get bold() {
    return G(this, "bold", y(this, fe, _r).call(this, 1));
  }
  get disableFontFace() {
    return G(this, "disableFontFace", y(this, fe, _r).call(this, 2));
  }
  get fontExtraProperties() {
    return G(this, "fontExtraProperties", y(this, fe, _r).call(this, 3));
  }
  get isInvalidPDFjsFont() {
    return G(this, "isInvalidPDFjsFont", y(this, fe, _r).call(this, 4));
  }
  get isType3Font() {
    return G(this, "isType3Font", y(this, fe, _r).call(this, 5));
  }
  get italic() {
    return G(this, "italic", y(this, fe, _r).call(this, 6));
  }
  get missingFile() {
    return G(this, "missingFile", y(this, fe, _r).call(this, 7));
  }
  get remeasure() {
    return G(this, "remeasure", y(this, fe, _r).call(this, 8));
  }
  get vertical() {
    return G(this, "vertical", y(this, fe, _r).call(this, 9));
  }
  get bbox() {
    return G(this, "bbox", y(this, fe, FS).call(this, ca.OFFSET_BBOX, 4, "getInt16", 2));
  }
  get fontMatrix() {
    return G(this, "fontMatrix", y(this, fe, FS).call(this, ca.OFFSET_FONT_MATRIX, 6, "getFloat64", 8));
  }
  get fallbackName() {
    return G(this, "fallbackName", y(this, fe, NS).call(this, 0));
  }
  get loadedName() {
    return G(this, "loadedName", y(this, fe, NS).call(this, 1));
  }
  get data() {
    const {
      offset: t,
      length: e
    } = y(this, fe, fp).call(this, 2);
    return e ? new Uint8Array(o(this, Or), t + 4, e) : void 0;
  }
  clearData() {
    const {
      offset: t,
      length: e
    } = y(this, fe, fp).call(this, 2);
    e && (o(this, ar).setUint32(t, 0), p(this, Or, new Uint8Array(o(this, Or), 0, t + 4).slice().buffer), p(this, ar, new DataView(o(this, Or))));
  }
  get cssFontInfo() {
    const {
      offset: t,
      length: e
    } = y(this, fe, fp).call(this, 1);
    let n = null;
    if (e) {
      const r = new Uint8Array(o(this, Or), t + 4, e).slice();
      n = new WR(r.buffer);
    }
    return G(this, "cssFontInfo", n);
  }
  get systemFontInfo() {
    const {
      offset: t,
      length: e
    } = y(this, fe, fp).call(this, 0);
    let n = null;
    if (e) {
      const r = new Uint8Array(o(this, Or), t + 4, e).slice();
      n = new GR(r.buffer);
    }
    return G(this, "systemFontInfo", n);
  }
}
Or = new WeakMap(), ar = new WeakMap(), fe = new WeakSet(), _r = function(t) {
  Oe(t < ca.bools.length, "Invalid boolean index");
  const e = Math.floor(t / 4), n = t * 2 % 8, r = o(this, ar).getUint8(e) >> n & 3;
  return r === 0 ? void 0 : r === 2;
}, FS = function(t, e, n, r) {
  const s = o(this, ar).getUint8(t++);
  if (s === 0)
    return;
  Oe(s === e, "Invalid array length.");
  const a = new Array(s);
  for (let l = 0; l < s; l++)
    a[l] = o(this, ar)[n](t, !0), t += r;
  return a;
}, NS = function(t) {
  return Oe(t < ca.strings.length, "Invalid string index"), Lp(o(this, Or), o(this, ar), t, ca.OFFSET_STRINGS + 4);
}, fp = function(t) {
  let e = ca.OFFSET_STRINGS;
  for (let r = 0; r <= t; r++)
    e += 4 + o(this, ar).getUint32(e);
  const n = o(this, ar).getUint32(e);
  return {
    offset: e,
    length: n
  };
};
class YR {
  constructor(t) {
    this.buffer = t, this.view = new DataView(t), this.data = new Uint8Array(t);
  }
  getIR() {
    const t = this.view, e = this.data[Wn.KIND], n = !!this.data[Wn.HAS_BBOX], r = !!this.data[Wn.HAS_BACKGROUND], s = t.getUint32(Wn.N_COORD, !0), a = t.getUint32(Wn.N_COLOR, !0), l = t.getUint32(Wn.N_STOP, !0);
    let c = 20;
    const u = new Float32Array(this.buffer, c, s * 2);
    c += s * 8;
    const h = new Uint8Array(this.buffer, c, a * 4);
    c += a * 4;
    const d = [];
    for (let v = 0; v < l; ++v) {
      const b = t.getFloat32(c, !0);
      c += 4;
      const E = t.getUint32(c, !0);
      c += 4, d.push([b, `#${E.toString(16).padStart(6, "0")}`]);
    }
    let f = null;
    if (n) {
      f = [];
      for (let v = 0; v < 4; ++v)
        f.push(t.getFloat32(c, !0)), c += 4;
    }
    let g = null;
    if (r && (g = new Uint8Array(this.buffer, c, 3), c += 3), e === 1)
      return ["RadialAxial", "axial", f, d, [u[0], u[1]], [u[2], u[3]], null, null];
    if (e === 2)
      return ["RadialAxial", "radial", f, d, [u[0], u[1]], [u[3], u[4]], u[2], u[5]];
    if (e === 3) {
      const v = this.data[Wn.SHADING_TYPE];
      let b = null;
      if (u.length > 0) {
        b = js.slice();
        for (let E = 0, w = u.length; E < w; E += 2)
          V.pointBoundingBox(u[E], u[E + 1], b);
      }
      return ["Mesh", v, u, h, s, b, f, g];
    }
    throw new Error(`Unsupported pattern kind: ${e}`);
  }
}
var fd;
class KR {
  constructor(t) {
    m(this, fd);
    p(this, fd, t);
  }
  get path() {
    return zt.isFloat16ArraySupported ? new Float16Array(o(this, fd)) : new Float32Array(o(this, fd));
  }
}
fd = new WeakMap();
const Wl = Symbol("INITIAL_DATA"), $A = () => ({
  ...Promise.withResolvers(),
  data: Wl
});
var bi;
class d_ {
  constructor() {
    m(this, bi, /* @__PURE__ */ new Map());
  }
  get(t, e = null, n = null) {
    if (e) {
      const s = o(this, bi).getOrInsertComputed(t, $A);
      return s.promise.then(() => e(s.data), n), null;
    }
    const r = o(this, bi).get(t);
    if (!r || r.data === Wl)
      throw new Error(`Requesting object that isn't resolved yet ${t}.`);
    return r.data;
  }
  has(t) {
    const e = o(this, bi).get(t);
    return !!e && e.data !== Wl;
  }
  delete(t) {
    const e = o(this, bi).get(t);
    return !e || e.data === Wl ? !1 : (o(this, bi).delete(t), !0);
  }
  resolve(t, e = null) {
    const n = o(this, bi).getOrInsertComputed(t, $A);
    if (n.data !== Wl)
      throw new Error(`Object already resolved ${t}.`);
    n.data = e, n.resolve();
  }
  reject(t, e) {
    const n = o(this, bi).getOrInsertComputed(t, $A);
    n.data === Wl && (n.promise.catch(() => {
    }), n.reject(e));
  }
  clear() {
    var t;
    for (const {
      data: e
    } of o(this, bi).values())
      (t = e == null ? void 0 : e.bitmap) == null || t.close();
    o(this, bi).clear();
  }
  *[Symbol.iterator]() {
    for (const [t, {
      data: e
    }] of o(this, bi))
      e !== Wl && (yield [t, e]);
  }
}
bi = new WeakMap();
class qR {
  constructor({
    messageHandler: t,
    commonObjs: e,
    fontLoader: n,
    pageCache: r,
    pdfBug: s = !1,
    shouldCreatePageObjs: a = !1
  }) {
    this.messageHandler = t, this.commonObjs = e, this.fontLoader = n, this.pageCache = r, this.pdfBug = s, this.shouldCreatePageObjs = a;
  }
  resolveCommonObject(t, e, n) {
    var r;
    if (e === "CopyLocalImage") {
      const {
        imageRef: s
      } = n;
      Oe(s, "The imageRef must be defined.");
      for (const a of this.pageCache.values()) {
        const l = a.objs || a;
        for (const [, c] of l) {
          if ((c == null ? void 0 : c.ref) !== s)
            continue;
          if (!c.dataLen)
            return null;
          const u = structuredClone(c);
          return this.commonObjs.resolve(t, u), c.dataLen;
        }
      }
      return null;
    }
    switch (e) {
      case "Font":
        if ("error" in n) {
          const u = n.error;
          dt(`Error during font loading: ${u}`), this.commonObjs.resolve(t, u);
          break;
        }
        const s = new XR(n.buffer), a = this.pdfBug && ((r = globalThis.FontInspector) != null && r.enabled) ? (u, h) => globalThis.FontInspector.fontAdded(u, h) : null, l = new CR(s, a, n.charProcOperatorList, n.extra);
        this.fontLoader.bind(l).catch(() => this.messageHandler.sendWithPromise("FontFallback", {
          id: t
        }).catch((u) => {
          dt(`FontFallback failed for "${t}": ${u}`);
        })).finally(() => {
          l.fontExtraProperties || l.clearData(), this.commonObjs.resolve(t, l);
        });
        break;
      case "FontPath":
        this.commonObjs.resolve(t, new KR(n));
        break;
      case "Image":
        this.commonObjs.resolve(t, n);
        break;
      case "Pattern":
        const c = new YR(n);
        this.commonObjs.resolve(t, c.getIR());
        break;
      default:
        throw new Error(`Got unknown common object type ${e}`);
    }
    return null;
  }
  resolveObject(t, e, n, r) {
    var l, c;
    let s = this.pageCache.get(e);
    if (!s) {
      if (!this.shouldCreatePageObjs)
        return !1;
      s = new d_(), this.pageCache.set(e, s);
    }
    const a = s.objs || s;
    if (a.has(t))
      return !1;
    if (((l = s._intentStates) == null ? void 0 : l.size) === 0)
      return (c = r == null ? void 0 : r.bitmap) == null || c.close(), !1;
    switch (n) {
      case "Image":
      case "Pattern":
        return a.resolve(t, r), !0;
      default:
        throw new Error(`Got unknown object type ${n}`);
    }
  }
}
const Gl = Symbol("INTERNAL");
var dm, fm, pd, Wc;
class QR {
  constructor(t, {
    name: e,
    intent: n,
    usage: r,
    rbGroups: s
  }) {
    m(this, dm, !1);
    m(this, fm, !1);
    m(this, pd, !1);
    m(this, Wc, !0);
    p(this, dm, !!(t & Ri.DISPLAY)), p(this, fm, !!(t & Ri.PRINT)), this.name = e, this.intent = n, this.usage = r, this.rbGroups = s;
  }
  get visible() {
    if (o(this, pd))
      return o(this, Wc);
    if (!o(this, Wc))
      return !1;
    const {
      print: t,
      view: e
    } = this.usage;
    return o(this, dm) ? (e == null ? void 0 : e.viewState) !== "OFF" : o(this, fm) ? (t == null ? void 0 : t.printState) !== "OFF" : !0;
  }
  _setVisible(t, e, n = !1) {
    t !== Gl && Dt("Internal method `_setVisible` called."), p(this, pd, n), p(this, Wc, e);
  }
  get serializable() {
    return {
      userSet: o(this, pd),
      visible: o(this, Wc)
    };
  }
}
dm = new WeakMap(), fm = new WeakMap(), pd = new WeakMap(), Wc = new WeakMap();
var Ga, Ft, gd, md, pm, gm, zS;
const x_ = class x_ {
  constructor(t, e = Ri.DISPLAY, n = null) {
    m(this, gm);
    m(this, Ga, null);
    m(this, Ft, /* @__PURE__ */ new Map());
    m(this, gd, null);
    m(this, md, null);
    m(this, pm);
    D(this, "creator", null);
    D(this, "name", null);
    if (p(this, pm, t), this.renderingIntent = e, t !== null) {
      this.name = t.name, this.creator = t.creator, p(this, md, t.order);
      for (const r of t.groups)
        o(this, Ft).set(r.id, new QR(e, r));
      if (n) {
        n.size !== o(this, Ft).size && Dt("Incorrect serialized groupState.");
        for (const [r, s] of n)
          o(this, Ft).get(r)._setVisible(Gl, s.visible, s.userSet);
      } else {
        if (t.baseState === "OFF")
          for (const r of o(this, Ft).values())
            r._setVisible(Gl, !1);
        for (const r of t.on)
          o(this, Ft).get(r)._setVisible(Gl, !0);
        for (const r of t.off)
          o(this, Ft).get(r)._setVisible(Gl, !1);
      }
      p(this, gd, this.getHash());
    }
  }
  isVisible(t) {
    if (o(this, Ft).size === 0)
      return !0;
    if (!t)
      return Qw("Optional content group not defined."), !0;
    if (t.type === "OCG")
      return o(this, Ft).has(t.id) ? o(this, Ft).get(t.id).visible : (dt(`Optional content group not found: ${t.id}`), !0);
    if (t.type === "OCMD") {
      if (t.expression)
        return y(this, gm, zS).call(this, t.expression);
      if (!t.policy || t.policy === "AnyOn") {
        for (const e of t.ids) {
          if (!o(this, Ft).has(e))
            return dt(`Optional content group not found: ${e}`), !0;
          if (o(this, Ft).get(e).visible)
            return !0;
        }
        return !1;
      } else if (t.policy === "AllOn") {
        for (const e of t.ids) {
          if (!o(this, Ft).has(e))
            return dt(`Optional content group not found: ${e}`), !0;
          if (!o(this, Ft).get(e).visible)
            return !1;
        }
        return !0;
      } else if (t.policy === "AnyOff") {
        for (const e of t.ids) {
          if (!o(this, Ft).has(e))
            return dt(`Optional content group not found: ${e}`), !0;
          if (!o(this, Ft).get(e).visible)
            return !0;
        }
        return !1;
      } else if (t.policy === "AllOff") {
        for (const e of t.ids) {
          if (!o(this, Ft).has(e))
            return dt(`Optional content group not found: ${e}`), !0;
          if (o(this, Ft).get(e).visible)
            return !1;
        }
        return !0;
      }
      return dt(`Unknown optional content policy ${t.policy}.`), !0;
    }
    return dt(`Unknown group type ${t.type}.`), !0;
  }
  setVisibility(t, e = !0, n = !0) {
    var s;
    const r = o(this, Ft).get(t);
    if (!r) {
      dt(`Optional content group not found: ${t}`);
      return;
    }
    if (n && e && r.rbGroups.length)
      for (const a of r.rbGroups)
        for (const l of a)
          l !== t && ((s = o(this, Ft).get(l)) == null || s._setVisible(Gl, !1, !0));
    r._setVisible(Gl, !!e, !0), p(this, Ga, null);
  }
  setOCGState({
    state: t,
    preserveRB: e
  }) {
    let n;
    for (const r of t) {
      switch (r) {
        case "ON":
        case "OFF":
        case "Toggle":
          n = r;
          continue;
      }
      const s = o(this, Ft).get(r);
      if (s)
        switch (n) {
          case "ON":
            this.setVisibility(r, !0, e);
            break;
          case "OFF":
            this.setVisibility(r, !1, e);
            break;
          case "Toggle":
            this.setVisibility(r, !s.visible, e);
            break;
        }
    }
    p(this, Ga, null);
  }
  get hasInitialVisibility() {
    return o(this, gd) === null || this.getHash() === o(this, gd);
  }
  getOrder() {
    return o(this, Ft).size ? o(this, md) ? o(this, md).slice() : [...o(this, Ft).keys()] : null;
  }
  getGroup(t) {
    return o(this, Ft).get(t) || null;
  }
  getHash() {
    if (o(this, Ga) !== null)
      return o(this, Ga);
    const t = new bS();
    for (const [e, n] of o(this, Ft))
      t.update(`${e}:${n.visible}`);
    return p(this, Ga, t.hexdigest());
  }
  [Symbol.iterator]() {
    return o(this, Ft).entries();
  }
  get serializable() {
    const t = /* @__PURE__ */ new Map();
    for (const [e, n] of o(this, Ft))
      t.set(e, n.serializable);
    return {
      data: o(this, pm),
      renderingIntent: this.renderingIntent,
      groupState: t
    };
  }
  static fromSerializable({
    data: t,
    renderingIntent: e,
    groupState: n
  }) {
    return new x_(t, e, n);
  }
};
Ga = new WeakMap(), Ft = new WeakMap(), gd = new WeakMap(), md = new WeakMap(), pm = new WeakMap(), gm = new WeakSet(), zS = function(t) {
  const e = t.length;
  if (e < 2)
    return !0;
  const n = t[0];
  for (let r = 1; r < e; r++) {
    const s = t[r];
    let a;
    if (Array.isArray(s))
      a = y(this, gm, zS).call(this, s);
    else if (o(this, Ft).has(s))
      a = o(this, Ft).get(s).visible;
    else
      return dt(`Optional content group not found: ${s}`), !0;
    switch (n) {
      case "And":
        if (!a)
          return !1;
        break;
      case "Or":
        if (a)
          return !0;
        break;
      case "Not":
        return !a;
      default:
        return !0;
    }
  }
  return n === "And";
};
let BS = x_;
var Ae, lr, He, mm, Gc, Ss, mn, pp, Iv, jS, US;
class ZR {
  constructor() {
    m(this, mn);
    m(this, Ae, null);
    m(this, lr, null);
    m(this, He, 0);
    m(this, mm, 0);
    m(this, Gc, null);
    m(this, Ss, null);
  }
  get pagesNumber() {
    return o(this, He);
  }
  set pagesNumber(t) {
    o(this, He) !== t && (p(this, He, p(this, mm, t)), p(this, Ae, null), p(this, lr, null));
  }
  movePages(t, e, n) {
    y(this, mn, pp).call(this);
    const r = o(this, Ae), s = e.length, a = new Uint32Array(s);
    let l = 0;
    for (let f = 0; f < s; f++) {
      const g = e[f] - 1;
      a[f] = r[g], g < n && l++;
    }
    const c = o(this, He), u = c - s, h = new Int32Array(c), d = ee(n - l, 0, u);
    for (let f = 0, g = 0; f < c; f++)
      t.has(f + 1) || (r[g] = r[f], h[g++] = f + 1);
    r.copyWithin(d + s, d, u), r.set(a, d), h.copyWithin(d + s, d, u), h.set(e, d), p(this, lr, h), c === o(this, mm) && r.every((f, g) => f === g + 1) && p(this, Ae, null);
  }
  deletePages(t) {
    y(this, mn, pp).call(this);
    const e = o(this, Ae), n = y(this, mn, Iv).call(this);
    p(this, Ss, {
      pageNumberToId: e.slice(),
      pagesNumber: o(this, He),
      prevPageNumbers: o(this, lr).slice()
    });
    const r = o(this, He) - t.length;
    p(this, He, r);
    const s = p(this, Ae, new Uint32Array(r));
    p(this, lr, new Int32Array(r));
    let a = 0, l = 0;
    for (const c of t) {
      const u = c - 1;
      u !== a && (s.set(e.subarray(a, u), l), l += u - a), a = u + 1;
    }
    a < e.length && s.set(e.subarray(a), l), y(this, mn, jS).call(this, n, new Set(t));
  }
  cancelDelete() {
    o(this, Ss) && (p(this, Ae, o(this, Ss).pageNumberToId), p(this, He, o(this, Ss).pagesNumber), p(this, lr, o(this, Ss).prevPageNumbers), p(this, Ss, null));
  }
  cleanSavedData() {
    p(this, Ss, null);
  }
  copyPages(t) {
    y(this, mn, pp).call(this), p(this, Gc, {
      pageNumbers: t,
      pageIds: t.map((e) => o(this, Ae)[e - 1])
    });
  }
  cancelCopy() {
    p(this, Gc, null);
  }
  pastePages(t) {
    y(this, mn, pp).call(this);
    const e = o(this, Ae), n = y(this, mn, Iv).call(this), {
      pageNumbers: r,
      pageIds: s
    } = o(this, Gc), a = o(this, He) + r.length;
    p(this, He, a);
    const l = p(this, Ae, new Uint32Array(a));
    p(this, lr, new Int32Array(a)), l.set(e.subarray(0, t), 0), l.set(s, t), l.set(e.subarray(t), t + r.length), y(this, mn, jS).call(this, n, null, t, r), p(this, Gc, null);
  }
  hasBeenAltered() {
    return o(this, Ae) !== null;
  }
  getPageMappingForSaving(t = null, e = y(this, mn, US).call(this)) {
    t ?? (t = y(this, mn, Iv).call(this));
    let n = 0;
    for (const s of t.values())
      n = Math.max(n, s.length);
    const r = new Array(n);
    for (let s = 0; s < n; s++)
      r[s] = {
        document: null,
        pageIndices: [],
        includePages: []
      };
    for (const [s, a] of t)
      for (let l = 0, c = a.length; l < c; l++)
        r[l].includePages.push([s - 1, a[l] - 1]);
    for (const {
      includePages: s,
      pageIndices: a
    } of r) {
      s.sort((l, c) => l[0] - c[0]);
      for (let l = 0, c = s.length; l < c; l++)
        a.push(s[l][1]), s[l] = s[l][0];
    }
    return {
      pageInfos: r,
      copyLevels: e
    };
  }
  extractPages(t) {
    t = Array.from(t).sort((n, r) => n - r);
    const e = /* @__PURE__ */ new Map();
    for (let n = 0, r = t.length; n < r; n++) {
      const s = this.getPageId(t[n]);
      e.getOrInsertComputed(s, Nf).push(n + 1);
    }
    return this.getPageMappingForSaving(e, y(this, mn, US).call(this, t));
  }
  getPrevPageNumber(t) {
    var e;
    return ((e = o(this, lr)) == null ? void 0 : e[t - 1]) ?? 0;
  }
  getPageNumber(t) {
    if (!o(this, Ae))
      return t;
    const e = o(this, Ae);
    for (let n = 0, r = o(this, He); n < r; n++)
      if (e[n] === t)
        return n + 1;
    return 0;
  }
  getPageId(t) {
    var e;
    return ((e = o(this, Ae)) == null ? void 0 : e[t - 1]) ?? t;
  }
  getMapping() {
    var t;
    return (t = o(this, Ae)) == null ? void 0 : t.subarray(0, this.pagesNumber);
  }
}
Ae = new WeakMap(), lr = new WeakMap(), He = new WeakMap(), mm = new WeakMap(), Gc = new WeakMap(), Ss = new WeakMap(), mn = new WeakSet(), pp = function() {
  if (o(this, Ae))
    return;
  const t = o(this, He), e = p(this, Ae, new Uint32Array(t));
  for (let n = 0; n < t; n++)
    e[n] = n + 1;
  p(this, lr, new Int32Array(e));
}, Iv = function() {
  const t = /* @__PURE__ */ new Map(), e = o(this, Ae);
  for (let n = 0, r = o(this, He); n < r; n++) {
    const s = e[n], a = t.get(s);
    a ? a.push(n + 1) : t.set(s, [n + 1]);
  }
  return t;
}, jS = function(t, e = null, n = -1, r = null) {
  const s = o(this, lr), a = o(this, Ae), l = n + ((r == null ? void 0 : r.length) ?? 0), c = /* @__PURE__ */ new Map();
  for (let u = 0, h = o(this, He); u < h; u++) {
    if (u >= n && u < l) {
      s[u] = -r[u - n];
      continue;
    }
    const d = a[u], f = t.get(d);
    let g = c.get(d) || 0;
    if (e && f)
      for (; g < f.length && e.has(f[g]); )
        g++;
    s[u] = f == null ? void 0 : f[g], c.set(d, g + 1);
  }
}, US = function(t = null) {
  if (!o(this, Ae))
    return null;
  const e = new Int32Array(o(this, He)).fill(-1), n = /* @__PURE__ */ new Map();
  if (t)
    for (const r of t) {
      const s = this.getPageId(r), a = n.get(s) ?? 0;
      n.set(s, a + 1), e[r - 1] = a;
    }
  else
    for (let r = 0, s = o(this, He); r < s; r++) {
      const a = o(this, Ae)[r], l = n.get(a) ?? 0;
      n.set(a, l + 1), e[r] = l;
    }
  return e;
};
const hC = 5e3;
function HS({
  bitmap: i,
  annotationBitmaps: t
}) {
  if (i == null || i.close(), t)
    for (const [, , e] of t)
      e.close();
}
var ym, bo, Xc, yd, vd, So, wd, vm, wm, Am, Es, Yc, uw, dM;
class JR {
  constructor({
    rendererWorker: t,
    renderTasks: e,
    canvas: n,
    canvasFactory: r,
    annotationCanvasMap: s,
    operatorListState: a,
    initParams: l,
    onFrame: c,
    onError: u
  }) {
    m(this, uw);
    m(this, ym);
    m(this, bo, !1);
    m(this, Xc);
    m(this, yd);
    m(this, vd, 0);
    m(this, So);
    m(this, wd);
    m(this, vm);
    m(this, wm);
    m(this, Am);
    m(this, Es);
    m(this, Yc);
    D(this, "imageCoordinates", null);
    D(this, "recordedBBoxes", null);
    p(this, Es, t), p(this, Yc, e), p(this, Xc, n), p(this, yd, r), p(this, ym, s), p(this, Am, a), p(this, wd, l), p(this, So, l.renderTaskId), p(this, wm, c), p(this, vm, u);
  }
  async initialize(t, e) {
    try {
      await o(this, Es).promise;
    } catch {
      return !1;
    }
    if (!o(this, Es).messageHandler || o(this, bo))
      return !1;
    try {
      await o(this, Es).sendWithPromise("InitializeGraphics", {
        ...o(this, wd),
        width: o(this, Xc).width,
        height: o(this, Xc).height,
        transparency: t,
        optionalContentConfig: e.serializable
      });
    } catch (n) {
      return o(this, bo) || dt(`Failed to initialize graphics in renderer worker: ${n.message}. Falling back to main-thread rendering.`), !1;
    }
    return o(this, bo) || o(this, Yc).set(o(this, So), this), !0;
  }
  async executeOperatorList(t, e, n) {
    const r = o(this, Es).messageHandler;
    if (!r)
      throw new Error("Renderer worker was destroyed during rendering.");
    const {
      lastChunk: s
    } = t, a = t.argsArray.length, l = o(this, Am);
    if (l.sentLength < a) {
      const h = l.sentLength;
      r.send("AppendOperatorList", {
        pageProxyId: o(this, wd).pageProxyId,
        operatorListId: l.id,
        fnArray: t.fnArray.slice(h, a),
        argsArray: t.argsArray.slice(h, a)
      }), l.sentLength = a;
    }
    let c = null;
    if (n && o(this, vd) < a) {
      const h = o(this, vd);
      c = new Uint8Array(a - h);
      for (let d = h; d < a; d++)
        c[d - h] = n(d, t) ? 1 : 0;
      p(this, vd, a);
    }
    const u = await o(this, Es).sendWithPromise("ExecuteOperatorList", {
      renderTaskId: o(this, So),
      operatorListIdx: e,
      operatorListLength: a,
      operationsFilterMask: c,
      lastChunk: s
    }).catch((h) => {
      if (!o(this, bo))
        throw h;
      return {
        operatorListIdx: e,
        aborted: !0
      };
    });
    if (u.aborted && !o(this, bo))
      throw new Error("Render task was aborted in the renderer worker.");
    if (s && u.operatorListIdx === a) {
      o(this, Yc).delete(o(this, So));
      const {
        recordedBBoxesBuffer: h,
        imageCoordinates: d
      } = u;
      h && (this.recordedBBoxes = j0.fromBuffer(h)), this.imageCoordinates = d ?? null;
    }
    return u.operatorListIdx;
  }
  cancel() {
    var t;
    p(this, bo, !0), o(this, Yc).delete(o(this, So)), (t = o(this, Es).messageHandler) == null || t.send("CleanupRenderTask", {
      renderTaskId: o(this, So)
    });
  }
  drawFrame(t) {
    try {
      t.bitmap && o(this, yd).getNoAlphaContext(o(this, Xc)).drawImage(t.bitmap, 0, 0), t.annotationBitmaps && y(this, uw, dM).call(this, t.annotationBitmaps);
    } catch (e) {
      o(this, vm).call(this, e);
      return;
    } finally {
      HS(t);
    }
    o(this, wm).call(this);
  }
}
ym = new WeakMap(), bo = new WeakMap(), Xc = new WeakMap(), yd = new WeakMap(), vd = new WeakMap(), So = new WeakMap(), wd = new WeakMap(), vm = new WeakMap(), wm = new WeakMap(), Am = new WeakMap(), Es = new WeakMap(), Yc = new WeakMap(), uw = new WeakSet(), dM = function(t) {
  const e = o(this, ym), n = /* @__PURE__ */ new Set();
  for (const [r, s, a] of t) {
    const {
      canvas: l,
      context: c
    } = o(this, yd).create(a.width, a.height);
    if (c.drawImage(a, 0, 0), !s) {
      e.set(r, l);
      continue;
    }
    UP(l, s), n.has(r) ? e.get(r).push(l) : (n.add(r), e.set(r, [l]));
  }
};
var Ad, bm, Sm, kn, hw, dw, Rr, Kc, _s, Em, fw, _m, qc, bd, Sd, pw, Ed, le, fM, $S, pM, gM, VS, mM, gp, Dv;
const ua = class ua {
  constructor({
    port: t = null,
    verbosity: e = $T(),
    enableHWA: n = !1,
    enableWebGPU: r = !1
  } = {}) {
    m(this, le);
    m(this, Ad, Promise.withResolvers());
    m(this, bm);
    m(this, Sm);
    m(this, kn, null);
    m(this, hw, 0);
    m(this, dw, /* @__PURE__ */ new WeakMap());
    m(this, Rr, []);
    m(this, Kc, /* @__PURE__ */ new Set());
    m(this, _s, null);
    m(this, Em, null);
    m(this, fw, 0);
    m(this, _m, /* @__PURE__ */ new Map());
    m(this, qc, null);
    m(this, bd, null);
    m(this, Sd, null);
    D(this, "destroyed", !1);
    this.verbosity = e, p(this, bm, n), p(this, Sm, r), t ? y(this, le, pM).call(this, t) : y(this, le, gM).call(this);
  }
  static get isAvailable() {
    var t;
    return (!!In.rendererSrc || In.rendererPorts.length > 0) && typeof Worker < "u" && zt.isOffscreenCanvasSupported && !!((t = globalThis.document) != null && t.fonts);
  }
  get promise() {
    return o(this, Ad).promise;
  }
  get messageHandler() {
    return o(this, kn);
  }
  get port() {
    return o(this, _s);
  }
  destroy() {
    var t, e, n, r;
    this.destroyed = !0, o(this, _s) && (o(this, kn) && (y(this, le, mM).call(this, o(this, _s)), o(this, kn).send("Disconnect", null)), o(ua, Ed).delete(o(this, _s)), p(this, _s, null)), (t = o(this, qc)) == null || t.call(this, "Worker was destroyed."), (e = o(this, Sd)) == null || e.abort(), p(this, Sd, null), (n = o(this, bd)) == null || n.terminate(), p(this, bd, null), (r = o(this, kn)) == null || r.destroy(), p(this, kn, null);
    for (const s of o(this, Kc))
      s(new Error("Renderer worker was destroyed."));
    o(this, Kc).clear();
  }
  static create({
    ports: t = [],
    ...e
  } = {}) {
    const n = t.find((r) => !o(this, Ed).has(r)) ?? null;
    return !n && t.length > 0 && dt("RendererWorker.create - no unused `rendererPorts` available, falling back to `rendererSrc`."), new ua({
      ...e,
      port: n
    });
  }
  sendWithPromise(t, e) {
    const n = o(this, kn);
    if (!n)
      return Promise.reject(new Error("Renderer worker was destroyed."));
    const {
      promise: r,
      resolve: s,
      reject: a
    } = Promise.withResolvers();
    return o(this, Kc).add(a), n.sendWithPromise(t, e).then(s, a), r.finally(() => {
      o(this, Kc).delete(a);
    });
  }
  sendCommonObj(t, e, n) {
    y(this, le, Dv).call(this, "commonobj", [t, e, n], t, null, e === "Font");
  }
  sendObj(t, e, n, r) {
    y(this, le, Dv).call(this, "obj", [t, e, n, r], t, e);
  }
  cleanup(t) {
    y(this, le, gp).call(this, "Cleanup", {
      keepLoadedFonts: t
    });
  }
  cleanupPage(t) {
    y(this, le, gp).call(this, "cleanupPage", {
      pageProxyId: t
    });
  }
  createRenderTask({
    pageProxyId: t,
    operatorList: e,
    params: n,
    pageColors: r,
    canvasFactory: s,
    annotationCanvasMap: a,
    onFrame: l,
    onError: c
  }) {
    const {
      canvas: u,
      canvasContext: h,
      background: d
    } = n;
    if (!o(this, kn) && !o(this, Rr) || h || d && typeof d != "string" || r || n.recordForDebugger)
      return null;
    const f = o(this, dw).getOrInsertComputed(e, () => ({
      id: Nt(this, hw)._++,
      sentLength: 0
    }));
    return new JR({
      rendererWorker: this,
      renderTasks: o(this, _m),
      canvas: u,
      canvasFactory: s,
      annotationCanvasMap: a,
      operatorListState: f,
      initParams: {
        pageProxyId: t,
        operatorListId: f.id,
        renderTaskId: Nt(this, fw)._++,
        hasAnnotationCanvasMap: !!a,
        recordOperations: n.recordOperations,
        recordImages: n.recordImages,
        partialFrames: n.partialFrames,
        transform: n.transform,
        viewport: n.viewport,
        background: d,
        pixelRatio: $i.pixelRatio
      },
      onFrame: l,
      onError: c
    });
  }
};
Ad = new WeakMap(), bm = new WeakMap(), Sm = new WeakMap(), kn = new WeakMap(), hw = new WeakMap(), dw = new WeakMap(), Rr = new WeakMap(), Kc = new WeakMap(), _s = new WeakMap(), Em = new WeakMap(), fw = new WeakMap(), _m = new WeakMap(), qc = new WeakMap(), bd = new WeakMap(), Sd = new WeakMap(), pw = new WeakMap(), Ed = new WeakMap(), le = new WeakSet(), fM = function() {
  o(this, kn).on("RenderFrame", (e) => {
    const n = o(this, _m).get(e.renderTaskId);
    n ? n.drawFrame(e) : HS(e);
  }), o(this, Ad).resolve(), o(this, kn).send("configure", {
    verbosity: this.verbosity,
    enableHWA: o(this, bm),
    enableWebGPU: o(this, Sm)
  });
  const t = o(this, Rr);
  p(this, Rr, null);
  for (const e of t)
    e();
}, $S = function(t) {
  p(this, Rr, null), o(this, Ad).reject(t);
}, pM = function(t) {
  o(ua, Ed).add(t), p(this, _s, t);
  const e = Nt(ua, pw)._++, n = `main${e}`, r = `renderer${e}`;
  p(this, Em, {
    sourceName: n,
    targetName: r
  });
  const s = new bl("main", "renderer", t);
  s.send("Connect", {
    sourceName: r,
    targetName: n
  }), s.destroy(), y(this, le, VS).call(this, t, new bl(n, r, t), !0);
}, gM = function() {
  try {
    const {
      rendererSrc: t
    } = In;
    if (!t)
      throw new Error('No "GlobalWorkerOptions.rendererSrc" specified.');
    const e = new Worker(MP(t), {
      type: "module"
    });
    y(this, le, VS).call(this, e, new bl("main", "renderer", e), !1);
  } catch (t) {
    y(this, le, $S).call(this, t);
  }
}, VS = function(t, e, n) {
  let r = null;
  const s = (c) => {
    p(this, qc, null), clearTimeout(r), a.abort(), e.destroy(), n ? p(this, _s, null) : t.terminate(), y(this, le, $S).call(this, new Error(`Renderer worker failed to initialize: "${(c == null ? void 0 : c.message) ?? c}".`));
  };
  p(this, qc, s);
  const a = new AbortController(), l = (c, u) => {
    if (!o(this, kn)) {
      s(u);
      return;
    }
    c.preventDefault(), dt(`Renderer worker failed: "${u}". Falling back to main-thread rendering.`), this.destroy();
  };
  t.addEventListener("error", (c) => {
    var u;
    return l(c, ((u = c.error) == null ? void 0 : u.message) ?? c.message);
  }, {
    signal: a.signal
  }), t.addEventListener("messageerror", (c) => l(c, "Cannot deserialize a message."), {
    signal: a.signal
  }), n && (r = setTimeout(() => s("Connection timed out."), hC)), e.on("ready", (c) => {
    if (!((c == null ? void 0 : c.testObj) instanceof Uint8Array)) {
      s("TypedArray transfer test failed.");
      return;
    }
    const u = "6.5.438";
    if (u !== c.workerVersion) {
      s(`The API version "${u}" does not match the Worker version "${c.workerVersion}".`);
      return;
    }
    p(this, qc, null), clearTimeout(r), p(this, kn, e), n || p(this, bd, t), p(this, Sd, a), y(this, le, fM).call(this);
  });
}, mM = function(t) {
  const {
    sourceName: e,
    targetName: n
  } = o(this, Em), r = new AbortController(), s = setTimeout(() => r.abort(), hC);
  t.addEventListener("message", ({
    data: a
  }) => {
    (a == null ? void 0 : a.targetName) !== e || a.sourceName !== n || (a.action === "RenderFrame" ? HS(a.data) : a.action === "Disconnected" && (clearTimeout(s), r.abort()));
  }, {
    signal: r.signal
  });
}, gp = function(t, e) {
  var n;
  if (o(this, Rr)) {
    o(this, Rr).push(() => y(this, le, gp).call(this, t, e));
    return;
  }
  (n = o(this, kn)) == null || n.send(t, e);
}, Dv = function(t, e, n, r, s = !1) {
  var a;
  try {
    if (o(this, Rr)) {
      const l = s ? structuredClone(e) : e;
      o(this, Rr).push(() => y(this, le, Dv).call(this, t, l, n, r));
      return;
    }
    (a = o(this, kn)) == null || a.send(t, e);
  } catch (l) {
    dt(`RendererWorker - failed to send "${t}": ${l}`), y(this, le, gp).call(this, "objFailed", {
      id: n,
      pageProxyId: r,
      reason: l.message
    });
  }
}, m(ua, pw, 0), m(ua, Ed, /* @__PURE__ */ new WeakSet());
let U0 = ua;
const tL = 1e5, eL = 30;
var PC, Xa, zn, xm, Cm, _d, xd, Eo, km, Tm, Cd, Qc, Pm, kd, Zc, Td, Mm, Pd, Md, Im, Id, Jc, Dm, Dd, Od, Rl, yM, vM, wM, pi, WS, AM, GS, bM, SM;
const an = class an {
  constructor({
    textContentSource: t,
    images: e,
    container: n,
    viewport: r
  }) {
    m(this, Rl);
    m(this, Xa, Promise.withResolvers());
    m(this, zn, null);
    m(this, xm, !1);
    m(this, Cm, !!((PC = globalThis.FontInspector) != null && PC.enabled));
    m(this, _d, null);
    m(this, xd, null);
    m(this, Eo, null);
    m(this, km, 0);
    m(this, Tm, 0);
    m(this, Cd, $i.pixelRatio);
    m(this, Qc, null);
    m(this, Pm, null);
    m(this, kd, 0);
    m(this, Zc, 0);
    m(this, Td, /* @__PURE__ */ Object.create(null));
    m(this, Mm, []);
    m(this, Pd, null);
    m(this, Md, []);
    m(this, Im, null);
    var u;
    if (t instanceof ReadableStream)
      p(this, Pd, t);
    else if (typeof t == "object")
      p(this, Pd, new ReadableStream({
        start(h) {
          h.enqueue(t), h.close();
        }
      }));
    else
      throw new Error('No "textContentSource" parameter specified.');
    p(this, zn, p(this, Pm, n)), p(this, _d, e), p(this, Zc, r.scale * o(this, Cd)), p(this, kd, r.rotation), p(this, Eo, {
      div: null,
      properties: null,
      ctx: null
    });
    const {
      pageWidth: s,
      pageHeight: a,
      pageX: l,
      pageY: c
    } = r.rawDims;
    p(this, Im, [1, 0, 0, -1, -l, c + a]), p(this, Tm, s), p(this, km, a), y(u = an, pi, bM).call(u), n.style.setProperty("--min-font-size", o(an, Dd)), Vu(n, r), o(this, Xa).promise.finally(() => {
      o(an, Od).delete(this), p(this, Eo, null), p(this, Td, null);
    }).catch(() => {
    });
  }
  static get fontFamilyMap() {
    const {
      isWindows: t,
      isFirefox: e
    } = zt.platform;
    return G(this, "fontFamilyMap", /* @__PURE__ */ new Map([["sans-serif", `${t && e ? "Calibri, " : ""}sans-serif`], ["monospace", `${t && e ? "Lucida Console, " : ""}monospace`]]));
  }
  render() {
    o(this, _d) && o(this, zn).append(o(this, _d).render());
    const t = () => {
      o(this, Qc).read().then(({
        value: e,
        done: n
      }) => {
        if (n) {
          o(this, Xa).resolve();
          return;
        }
        o(this, xd) ?? p(this, xd, e.lang), Object.assign(o(this, Td), e.styles), y(this, Rl, yM).call(this, e.items), t();
      }, o(this, Xa).reject);
    };
    return p(this, Qc, o(this, Pd).getReader()), o(an, Od).add(this), t(), o(this, Xa).promise;
  }
  update({
    viewport: t
  }) {
    const e = t.scale * $i.pixelRatio, n = t.rotation;
    n !== o(this, kd) && (p(this, kd, n), Vu(o(this, Pm), {
      rotation: n
    })), e !== o(this, Zc) && (p(this, Zc, e), p(this, Cd, $i.pixelRatio));
  }
  cancel() {
    var e;
    const t = new Dl("TextLayer task cancelled.");
    (e = o(this, Qc)) == null || e.cancel(t).catch(() => {
    }), p(this, Qc, null), o(this, Xa).reject(t);
  }
  get textDivs() {
    return o(this, Md);
  }
  get textContentItemsStr() {
    return o(this, Mm);
  }
  static cleanup() {
    if (!(o(this, Od).size > 0)) {
      o(this, Id).clear();
      for (const {
        canvas: t
      } of o(this, Jc).values())
        t.remove();
      o(this, Jc).clear();
    }
  }
};
Xa = new WeakMap(), zn = new WeakMap(), xm = new WeakMap(), Cm = new WeakMap(), _d = new WeakMap(), xd = new WeakMap(), Eo = new WeakMap(), km = new WeakMap(), Tm = new WeakMap(), Cd = new WeakMap(), Qc = new WeakMap(), Pm = new WeakMap(), kd = new WeakMap(), Zc = new WeakMap(), Td = new WeakMap(), Mm = new WeakMap(), Pd = new WeakMap(), Md = new WeakMap(), Im = new WeakMap(), Id = new WeakMap(), Jc = new WeakMap(), Dm = new WeakMap(), Dd = new WeakMap(), Od = new WeakMap(), Rl = new WeakSet(), yM = function(t) {
  var r, s;
  if (o(this, xm))
    return;
  (s = o(this, Eo)).ctx ?? (s.ctx = y(r = an, pi, WS).call(r, o(this, xd)));
  const e = o(this, Md), n = o(this, Mm);
  for (const a of t) {
    if (e.length > tL) {
      dt("Ignoring additional textDivs for performance reasons."), p(this, xm, !0);
      return;
    }
    if (a.str === void 0) {
      if (a.type === "beginMarkedContentProps" || a.type === "beginMarkedContent") {
        const l = o(this, zn);
        p(this, zn, document.createElement("span")), o(this, zn).classList.add("markedContent"), a.id && o(this, zn).setAttribute("id", a.id), a.tag === "Artifact" && (o(this, zn).ariaHidden = !0), l.append(o(this, zn));
      } else a.type === "endMarkedContent" && p(this, zn, o(this, zn).parentNode);
      continue;
    }
    n.push(a.str), y(this, Rl, vM).call(this, a);
  }
}, vM = function(t) {
  var b;
  const e = document.createElement("span"), n = {
    angle: 0,
    canvasWidth: 0,
    hasText: t.str !== "",
    hasEOL: t.hasEOL,
    fontSize: 0
  };
  o(this, Md).push(e);
  const r = V.transform(o(this, Im), t.transform);
  let s = Math.atan2(r[1], r[0]);
  const a = o(this, Td)[t.fontName];
  a.vertical && (s += Math.PI / 2);
  let l = o(this, Cm) && a.fontSubstitution || a.fontFamily;
  l = an.fontFamilyMap.get(l) || l;
  const c = Math.hypot(r[2], r[3]), u = c * y(b = an, pi, SM).call(b, l, a, o(this, xd));
  let h, d;
  s === 0 ? (h = r[4], d = r[5] - u) : (h = r[4] + u * Math.sin(s), d = r[5] - u * Math.cos(s));
  const f = e.style;
  f.left = `${(100 * h / o(this, Tm)).toFixed(2)}%`, f.top = `${(100 * d / o(this, km)).toFixed(2)}%`;
  const g = Math.round(c * 100) / 100;
  f.setProperty("--font-height", `${g}px`), f.fontFamily = l, n.fontSize = g, e.setAttribute("role", "presentation"), e.textContent = t.str, e.dir = t.dir, o(this, Cm) && (e.dataset.fontName = a.fontSubstitutionLoadedName || t.fontName), s !== 0 && (n.angle = s * (180 / Math.PI));
  let v = !1;
  if (t.str.length > 1)
    v = !0;
  else if (t.str !== " " && t.transform[0] !== t.transform[3]) {
    const E = Math.abs(t.transform[0]), w = Math.abs(t.transform[3]);
    E !== w && Math.max(E, w) / Math.min(E, w) > 1.5 && (v = !0);
  }
  if (v && (n.canvasWidth = a.vertical ? t.height : t.width), o(this, Eo).div = e, o(this, Eo).properties = n, y(this, Rl, wM).call(this, o(this, Eo)), n.hasText && o(this, zn).append(e), n.hasEOL) {
    const E = document.createElement("br");
    E.setAttribute("role", "presentation"), o(this, zn).append(E);
  }
}, wM = function(t) {
  var c, u;
  const {
    div: e,
    properties: n,
    ctx: r
  } = t, {
    style: s
  } = e, {
    canvasWidth: a,
    fontSize: l
  } = n;
  if (a !== 0 && l !== 0 && n.hasText) {
    const {
      fontFamily: h
    } = s, d = o(this, Cd), f = y(c = an, pi, AM).call(c, l * o(this, Zc) / d) * d;
    y(u = an, pi, GS).call(u, r, f, h);
    const {
      width: g
    } = r.measureText(e.textContent);
    g > 0 && s.setProperty("--scale-x", a * f / (g * l));
  }
  n.angle !== 0 && s.setProperty("--rotate", `${n.angle}deg`);
}, pi = new WeakSet(), WS = function(t = null) {
  let e = o(this, Jc).get(t || (t = ""));
  if (!e) {
    const n = document.createElement("canvas");
    n.style.cssText = "position:absolute;top:0;left:0;width:0;height:0;display:none;letter-spacing:normal;word-spacing:normal", n.lang = t, document.body.append(n), e = n.getContext("2d", {
      alpha: !1,
      willReadFrequently: !0
    }), o(this, Jc).set(t, e), o(this, Dm).set(e, {
      size: 0,
      family: ""
    });
  }
  return e;
}, AM = function(t) {
  t = Math.fround(t);
  const e = Math.fround(t * ((1 << 17) + 1));
  return Math.fround(e - Math.fround(e - t));
}, GS = function(t, e, n) {
  const r = o(this, Dm).get(t);
  e === r.size && n === r.family || (t.font = `${e}px ${n}`, r.size = e, r.family = n);
}, bM = function() {
  if (o(this, Dd) !== null)
    return;
  const t = document.createElement("div");
  t.style.opacity = 0, t.style.lineHeight = 1, t.style.fontSize = "1px", t.style.position = "absolute", t.textContent = "X", document.body.append(t), p(this, Dd, t.getBoundingClientRect().height), t.remove();
}, SM = function(t, e, n) {
  const r = o(this, Id).get(t);
  if (r)
    return r;
  const s = y(this, pi, WS).call(this, n);
  y(this, pi, GS).call(this, s, eL, t);
  const a = s.measureText(""), l = a.fontBoundingBoxAscent, c = Math.abs(a.fontBoundingBoxDescent);
  let u = 0.8;
  return l ? u = l / (l + c) : (zt.platform.isFirefox && dt("Enable the `dom.textMetrics.fontBoundingBox.enabled` preference in `about:config` to improve TextLayer rendering."), e.ascent ? u = e.ascent : e.descent && (u = 1 + e.descent)), o(this, Id).set(t, u), u;
}, m(an, pi), m(an, Id, /* @__PURE__ */ new Map()), m(an, Jc, /* @__PURE__ */ new Map()), m(an, Dm, /* @__PURE__ */ new WeakMap()), m(an, Dd, null), m(an, Od, /* @__PURE__ */ new Set());
let ag = an;
const nL = 100;
function EM(i = {}) {
  const t = new XS(), {
    docId: e
  } = t, n = i.url ? V2(i.url) : null, r = i.data ? W2(i.data) : null, s = i.httpHeaders || null, a = i.withCredentials === !0, l = i.password ?? null, c = i.range instanceof _M ? i.range : null, u = Number.isInteger(i.rangeChunkSize) && i.rangeChunkSize > 0 ? i.rangeChunkSize : 2 ** 16;
  let h = i.worker instanceof lg ? i.worker : null;
  const d = i.verbosity, f = typeof i.docBaseUrl == "string" && !Jw(i.docBaseUrl) ? i.docBaseUrl : null, g = Qy(i.cMapUrl), v = i.cMapPacked !== !1, b = Qy(i.iccUrl), E = Qy(i.standardFontDataUrl), w = Qy(i.wasmUrl), A = i.stopAtErrors !== !0, S = Number.isInteger(i.maxImageSize) && i.maxImageSize > -1 ? i.maxImageSize : -1, x = typeof i.isOffscreenCanvasSupported == "boolean" ? i.isOffscreenCanvasSupported : !Ni, T = typeof i.isImageDecoderSupported == "boolean" ? i.isImageDecoderSupported : !Ni, k = Number.isInteger(i.canvasMaxAreaInBytes) ? i.canvasMaxAreaInBytes : -1, P = typeof i.disableFontFace == "boolean" ? i.disableFontFace : Ni, _ = i.fontExtraProperties === !0, C = i.enableXfa === !0, M = i.ownerDocument || globalThis.document, R = i.disableRange === !0, N = i.disableStream === !0, H = i.disableAutoFetch === !0, Q = i.pdfBug === !0, lt = i.CanvasFactory || (Ni ? nR : SR), j = i.FilterFactory || (Ni ? eR : ER), z = i.BinaryDataFactory || (Ni ? iR : Kx), B = i.enableHWA === !0, F = i.enableWebGPU === !0;
  F && DP();
  const X = i.useWasm !== !1, O = i.pagesMapper || new ZR(), I = null, L = typeof i.useSystemFonts == "boolean" ? i.useSystemFonts : !Ni && !P, tt = typeof i.useWorkerFetch == "boolean" ? i.useWorkerFetch : !!(z === Kx && g && v && E && w && Op(g, document.baseURI) && Op(E, document.baseURI) && Op(w, document.baseURI)), st = i.disableWorkerRendering === !0 || !x || M !== globalThis.document || !1 || !U0.isAvailable;
  S2(d);
  const K = {
    canvasFactory: new lt({
      ownerDocument: M,
      enableHWA: B
    }),
    filterFactory: new j({
      docId: e,
      ownerDocument: M
    }),
    binaryDataFactory: tt ? null : new z({
      cMapUrl: g,
      standardFontDataUrl: E,
      wasmUrl: w
    })
  };
  if (h || (h = lg.create({
    verbosity: d,
    port: In.workerPort
  }), t._worker = h), !st) {
    const q = U0.create({
      verbosity: d,
      enableHWA: B,
      enableWebGPU: F,
      ports: In.rendererPorts
    });
    q.promise.catch((ht) => {
      q.destroyed || (dt(`Renderer worker disabled: ${ht.message}`), q.destroy());
    }), t._rendererWorker = q;
  }
  const rt = {
    docId: e,
    apiVersion: "6.5.438",
    data: r,
    password: l,
    disableAutoFetch: H,
    rangeChunkSize: u,
    docBaseUrl: f,
    enableXfa: C,
    evaluatorOptions: {
      maxImageSize: S,
      disableFontFace: P,
      ignoreErrors: A,
      isOffscreenCanvasSupported: x,
      isImageDecoderSupported: T,
      canvasMaxAreaInBytes: k,
      fontExtraProperties: _,
      useSystemFonts: L,
      useWasm: X,
      useWorkerFetch: tt,
      cMapUrl: g,
      cMapPacked: v,
      iccUrl: b,
      standardFontDataUrl: E,
      wasmUrl: w
    }
  }, nt = {
    ownerDocument: M,
    pdfBug: Q,
    styleElement: I,
    rendererWorker: t._rendererWorker,
    enableWebGPU: F,
    loadingParams: {
      disableAutoFetch: H,
      enableXfa: C
    }
  };
  return h.promise.then(function() {
    if (h.destroyed)
      throw new Error("Worker was destroyed");
    const q = h.messageHandler.sendWithPromise("GetDocRequest", rt, r ? [r.buffer] : null);
    let ht;
    if (!r) if (c)
      ht = new DR({
        pdfDataRangeTransport: c,
        disableRange: R,
        disableStream: N
      });
    else if (n) {
      const ot = HR(n);
      ht = new ot({
        url: n,
        httpHeaders: s,
        withCredentials: a,
        rangeChunkSize: u,
        disableRange: R,
        disableStream: N
      });
    } else
      throw new Error("getDocument - expected either `data`, `range`, or `url` parameter.");
    return q.then((ot) => {
      if (h.destroyed)
        throw new Error("Worker was destroyed");
      const Pt = new bl(e, ot, h.port), $ = new rL(Pt, t, ht, nt, K, O);
      if (t._transport = $, t.destroyed)
        throw new Error("Loading aborted");
      Pt.send("Ready", null);
    });
  }).catch(t._capability.reject).finally(t._setupCapability.resolve), t;
}
var gw;
const mw = class mw {
  constructor() {
    D(this, "_capability", Promise.withResolvers());
    D(this, "_setupCapability", Promise.withResolvers());
    D(this, "_transport", null);
    D(this, "_worker", null);
    D(this, "_rendererWorker", null);
    D(this, "docId", `d${Nt(mw, gw)._++}`);
    D(this, "destroyed", !1);
    D(this, "onPassword", null);
    D(this, "onProgress", null);
  }
  get promise() {
    return this._capability.promise;
  }
  async destroy() {
    var t, e, n, r, s;
    this.destroyed = !0, this._capability.promise.catch(() => {
    });
    try {
      (t = this._worker) != null && t.port && (this._worker._pendingDestroy = !0), await this._setupCapability.promise, await ((e = this._transport) == null ? void 0 : e.destroy());
    } catch (a) {
      throw (n = this._worker) != null && n.port && delete this._worker._pendingDestroy, a;
    } finally {
      (r = this._rendererWorker) == null || r.destroy(), this._rendererWorker = null;
    }
    this._transport = null, (s = this._worker) == null || s.destroy(), this._worker = null;
  }
  async getData() {
    return this._transport.getData();
  }
};
gw = new WeakMap(), m(mw, gw, 0);
let XS = mw;
var Rd, tu;
class _M {
  constructor(t, e, n = !1, r = null) {
    m(this, Rd, Promise.withResolvers());
    m(this, tu, null);
    this.length = t, this.initialData = e, this.progressiveDone = n, this.contentDispositionFilename = r;
  }
  onDataRange(t, e) {
    o(this, tu).call(this, {
      type: "range",
      begin: t,
      chunk: e
    });
  }
  onDataProgressiveRead(t) {
    o(this, Rd).promise.then(() => {
      o(this, tu).call(this, {
        type: "progressiveRead",
        chunk: t
      });
    });
  }
  onDataProgressiveDone() {
    o(this, Rd).promise.then(() => {
      o(this, tu).call(this, {
        type: "progressiveDone"
      });
    });
  }
  transportReady(t) {
    p(this, tu, t), o(this, Rd).resolve();
  }
  requestDataRange(t, e) {
    Dt("Abstract method PDFDataRangeTransport.requestDataRange");
  }
  abort() {
  }
}
Rd = new WeakMap(), tu = new WeakMap();
class iL {
  constructor(t, e) {
    this._pdfInfo = t, this._transport = e;
  }
  get pagesMapper() {
    return this._transport.pagesMapper;
  }
  get annotationStorage() {
    return this._transport.annotationStorage;
  }
  get canvasFactory() {
    return this._transport.canvasFactory;
  }
  get filterFactory() {
    return this._transport.filterFactory;
  }
  get numPages() {
    return this._pdfInfo.numPages;
  }
  get fingerprints() {
    return this._pdfInfo.fingerprints;
  }
  get isPureXfa() {
    return G(this, "isPureXfa", !!this._transport._htmlForXfa);
  }
  get allXfaHtml() {
    return this._transport._htmlForXfa;
  }
  getPage(t) {
    return this._transport.getPage(t);
  }
  getPageIndex(t) {
    return this._transport.getPageIndex(t);
  }
  getDestinations() {
    return this._transport.getDestinations();
  }
  getDestination(t) {
    return this._transport.getDestination(t);
  }
  getPageLabels() {
    return this._transport.getPageLabels();
  }
  getPageLayout() {
    return this._transport.getPageLayout();
  }
  getPageMode() {
    return this._transport.getPageMode();
  }
  getViewerPreferences() {
    return this._transport.getViewerPreferences();
  }
  getOpenAction() {
    return this._transport.getOpenAction();
  }
  getAttachments() {
    return this._transport.getAttachments();
  }
  getAttachmentContent(t) {
    return this._transport.getAttachmentContent(t);
  }
  getAnnotationsByType(t, e) {
    return this._transport.getAnnotationsByType(t, e);
  }
  getJSActions() {
    return this._transport.getDocJSActions();
  }
  getOutline() {
    return this._transport.getOutline();
  }
  getOptionalContentConfig({
    intent: t = "display"
  } = {}) {
    const {
      renderingIntent: e
    } = this._transport.getRenderingIntent(t);
    return this._transport.getOptionalContentConfig(e);
  }
  getPermissions() {
    return this._transport.getPermissions();
  }
  getMetadata() {
    return this._transport.getMetadata();
  }
  getMarkInfo() {
    return this._transport.getMarkInfo();
  }
  getData() {
    return this._transport.getData();
  }
  saveDocument(t) {
    return this._transport.saveDocument(t);
  }
  extractPages(t, e = null) {
    return this._transport.extractPages(t, e);
  }
  getDownloadInfo() {
    return this._transport.downloadInfoCapability.promise;
  }
  cleanup(t = !1) {
    return this._transport.startCleanup(t || this.isPureXfa);
  }
  cachedPageNumber(t) {
    return this._transport.cachedPageNumber(t);
  }
  get loadingParams() {
    return this._transport.loadingParams;
  }
  get loadingTask() {
    return this._transport.loadingTask;
  }
  getFieldObjects() {
    return this._transport.getFieldObjects();
  }
  getSignatures() {
    return this._transport.getSignatures();
  }
  getSignatureData(t) {
    return this._transport.getSignatureData(t);
  }
  hasJSActions() {
    return this._transport.hasJSActions();
  }
  getCalculationOrderIds() {
    return this._transport.getCalculationOrderIds();
  }
}
var _o, eu, yw, nu, mp;
const zp = class zp {
  constructor(t, e, n, r, s = !1) {
    m(this, nu);
    m(this, _o, !1);
    m(this, eu, null);
    this._pageIndex = t, this._id = Nt(zp, yw)._++, this._pageInfo = e, this._transport = n, this._stats = s ? new Xx() : null, this._pdfBug = s, this.commonObjs = n.commonObjs, this.objs = new d_(), this._intentStates = /* @__PURE__ */ new Map(), this.destroyed = !1, this.recordedBBoxes = null, p(this, eu, r), this.imageCoordinates = null;
  }
  clone(t) {
    const e = new zp(t, this._pageInfo, this._transport, o(this, eu), this._pdfBug);
    return e.clonedFromIndex = this.clonedFromIndex ?? this._pageIndex, this._transport.updatePage(e), e;
  }
  get pageNumber() {
    return this._pageIndex + 1;
  }
  set pageNumber(t) {
    this._pageIndex = t - 1, this._transport.updatePage(this);
  }
  get rotate() {
    return this._pageInfo.rotate;
  }
  get ref() {
    return this._pageInfo.ref;
  }
  get userUnit() {
    return this._pageInfo.userUnit;
  }
  get view() {
    return this._pageInfo.view;
  }
  getViewport({
    scale: t,
    rotation: e = this.rotate,
    offsetX: n = 0,
    offsetY: r = 0,
    dontFlip: s = !1
  } = {}) {
    return new Py({
      viewBox: this.view,
      userUnit: this.userUnit,
      scale: t,
      rotation: e,
      offsetX: n,
      offsetY: r,
      dontFlip: s
    });
  }
  getAnnotations({
    intent: t = "display"
  } = {}) {
    const {
      renderingIntent: e
    } = this._transport.getRenderingIntent(t);
    return this._transport.getAnnotations(this._pageIndex, e);
  }
  getJSActions() {
    return this._transport.getPageJSActions(this._pageIndex);
  }
  get filterFactory() {
    return this._transport.filterFactory;
  }
  get isPureXfa() {
    return G(this, "isPureXfa", !!this._transport._htmlForXfa);
  }
  async getXfa() {
    var t;
    return ((t = this._transport._htmlForXfa) == null ? void 0 : t.children[this._pageIndex]) || null;
  }
  render({
    canvasContext: t,
    canvas: e = t.canvas,
    viewport: n,
    intent: r = "display",
    annotationMode: s = fa.ENABLE,
    transform: a = null,
    background: l = null,
    optionalContentConfigPromise: c = null,
    annotationCanvasMap: u = null,
    pageColors: h = null,
    printAnnotationStorage: d = null,
    isEditing: f = !1,
    recordImages: g = !1,
    recordOperations: v = !1,
    partialFrames: b = !1,
    operationsFilter: E = null
  }) {
    var N, H, Q;
    (N = this._stats) == null || N.time("Overall");
    const w = this._transport.getRenderingIntent(r, s, d, f), {
      renderingIntent: A,
      cacheKey: S
    } = w;
    p(this, _o, !1), c || (c = this._transport.getOptionalContentConfig(A));
    const x = this._intentStates.getOrInsertComputed(S, Kb);
    x.streamReaderCancelTimeout && (clearTimeout(x.streamReaderCancelTimeout), x.streamReaderCancelTimeout = null);
    const T = !!(A & Ri.PRINT);
    x.displayReadyCapability || (x.displayReadyCapability = Promise.withResolvers(), x.operatorList = {
      fnArray: [],
      argsArray: [],
      lastChunk: !1,
      separateAnnots: null
    }, (H = this._stats) == null || H.time("Page Request"), this._pumpOperatorList(w));
    const k = !!(this._pdfBug && ((Q = globalThis.StepperManager) != null && Q.enabled)), P = !!e && !this.recordedBBoxes && (v || k), _ = !!e && !this.imageCoordinates && g, C = (lt) => {
      var j, z;
      if (x.renderTasks.delete(M), P) {
        const {
          recordedBBoxes: B
        } = M;
        B && ((j = M.stepper) == null || j.setOperatorBBoxes(B, M.debugMetadata), v && (this.recordedBBoxes = B));
      }
      _ && !lt && (this.imageCoordinates = M.imageCoordinates), T && p(this, _o, !0), y(this, nu, mp).call(this), lt ? (M.capability.reject(lt), this._abortOperatorList({
        intentState: x,
        reason: lt instanceof Error ? lt : new Error(lt)
      })) : M.capability.resolve(), this._stats && (this._stats.timeEnd("Rendering"), this._stats.timeEnd("Overall"), (z = globalThis.Stats) != null && z.enabled && globalThis.Stats.add(this.pageNumber, this._stats));
    }, M = new KS({
      callback: C,
      params: {
        canvas: e,
        canvasContext: t,
        viewport: n,
        transform: a,
        background: l,
        recordOperations: P,
        recordImages: _,
        partialFrames: b,
        recordForDebugger: k
      },
      objs: this.objs,
      commonObjs: this.commonObjs,
      annotationCanvasMap: u,
      operatorList: x.operatorList,
      pageIndex: this._pageIndex,
      pageProxyId: this._id,
      canvasFactory: this._transport.canvasFactory,
      filterFactory: this._transport.filterFactory,
      useRequestAnimationFrame: !T,
      pdfBug: this._pdfBug,
      pageColors: h,
      operationsFilter: E,
      rendererWorker: this._transport.rendererWorker,
      waitForGPU: () => this._transport.waitForGPU()
    });
    (x.renderTasks || (x.renderTasks = /* @__PURE__ */ new Set())).add(M);
    const R = M.task;
    return Promise.all([x.displayReadyCapability.promise, c]).then(async ([lt, j]) => {
      var z;
      if (this.destroyed) {
        C();
        return;
      }
      if ((z = this._stats) == null || z.time("Rendering"), !(j.renderingIntent & A))
        throw new Error("Must use the same `intent`-argument when calling the `PDFPageProxy.render` and `PDFDocumentProxy.getOptionalContentConfig` methods.");
      await M.initializeGraphics({
        transparency: lt,
        optionalContentConfig: j
      }), M.operatorListChanged();
    }).catch(C), R;
  }
  getOperatorList({
    intent: t = "display",
    annotationMode: e = fa.ENABLE,
    printAnnotationStorage: n = null,
    isEditing: r = !1
  } = {}) {
    var u;
    function s() {
      l.operatorList.lastChunk && (l.opListReadCapability.resolve(l.operatorList), l.renderTasks.delete(c));
    }
    const a = this._transport.getRenderingIntent(t, e, n, r, !0), l = this._intentStates.getOrInsertComputed(a.cacheKey, Kb);
    let c;
    return l.opListReadCapability || (c = /* @__PURE__ */ Object.create(null), c.operatorListChanged = s, l.opListReadCapability = Promise.withResolvers(), (l.renderTasks || (l.renderTasks = /* @__PURE__ */ new Set())).add(c), l.operatorList = {
      fnArray: [],
      argsArray: [],
      lastChunk: !1,
      separateAnnots: null
    }, (u = this._stats) == null || u.time("Page Request"), this._pumpOperatorList(a)), l.opListReadCapability.promise;
  }
  streamTextContent({
    includeMarkedContent: t = !1,
    disableNormalization: e = !1
  } = {}) {
    return this._transport.messageHandler.sendWithStream("GetTextContent", {
      pageId: o(this, eu).getPageId(this._pageIndex + 1) - 1,
      pageIndex: this._pageIndex,
      includeMarkedContent: t === !0,
      disableNormalization: e === !0
    }, {
      highWaterMark: 100,
      size: (r) => r.items.length
    });
  }
  async getTextContent(t = {}) {
    if (this._transport._htmlForXfa)
      return this.getXfa().then((s) => rg.textContent(s));
    const n = this.streamTextContent(t).getReader(), r = {
      items: [],
      styles: /* @__PURE__ */ Object.create(null),
      lang: null
    };
    for (; ; ) {
      const {
        value: s,
        done: a
      } = await n.read();
      if (a)
        break;
      r.lang ?? (r.lang = s.lang), Object.assign(r.styles, s.styles), r.items.push(...s.items);
    }
    return r;
  }
  getStructTree() {
    return this._transport.getStructTree(this._pageIndex);
  }
  _destroy() {
    this.destroyed = !0;
    const t = [];
    for (const e of this._intentStates.values())
      if (this._abortOperatorList({
        intentState: e,
        reason: new Error("Page was destroyed."),
        force: !0
      }), !e.opListReadCapability)
        for (const n of e.renderTasks)
          t.push(n.completed), n.cancel();
    return this.objs.clear(), this._transport.cleanupPage(this._id), p(this, _o, !1), Promise.all(t);
  }
  cleanup(t = !1) {
    p(this, _o, !0);
    const e = y(this, nu, mp).call(this);
    return t && e && this._stats && (this._stats = new Xx()), e;
  }
  _startRenderPage(t, e) {
    var r, s;
    const n = this._intentStates.get(e);
    n && ((r = this._stats) == null || r.timeEnd("Page Request"), (s = n.displayReadyCapability) == null || s.resolve(t));
  }
  _renderPageChunk(t, e) {
    for (let n = 0, r = t.length; n < r; n++)
      e.operatorList.fnArray.push(t.fnArray[n]), e.operatorList.argsArray.push(t.argsArray[n]);
    e.operatorList.lastChunk = t.lastChunk, e.operatorList.separateAnnots = t.separateAnnots;
    for (const n of e.renderTasks)
      n.operatorListChanged();
    t.lastChunk && y(this, nu, mp).call(this);
  }
  _pumpOperatorList({
    renderingIntent: t,
    cacheKey: e,
    annotationStorageSerializable: n,
    modifiedIds: r
  }) {
    const {
      map: s,
      transfer: a
    } = n, c = this._transport.messageHandler.sendWithStream("GetOperatorList", {
      pageId: o(this, eu).getPageId(this._pageIndex + 1) - 1,
      pageIndex: this._pageIndex,
      pageProxyId: this._id,
      intent: t,
      cacheKey: e,
      annotationStorage: s,
      modifiedIds: r
    }, void 0, a).getReader(), u = this._intentStates.get(e);
    u.streamReader = c;
    const h = () => {
      c.read().then(({
        value: d,
        done: f
      }) => {
        if (f) {
          u.streamReader = null;
          return;
        }
        this._transport.destroyed || (this._renderPageChunk(d, u), h());
      }, (d) => {
        if (u.streamReader = null, !this._transport.destroyed) {
          if (u.operatorList) {
            u.operatorList.lastChunk = !0;
            for (const f of u.renderTasks)
              f.operatorListChanged();
            y(this, nu, mp).call(this);
          }
          if (u.displayReadyCapability)
            u.displayReadyCapability.reject(d);
          else if (u.opListReadCapability)
            u.opListReadCapability.reject(d);
          else
            throw d;
        }
      });
    };
    h();
  }
  _abortOperatorList({
    intentState: t,
    reason: e,
    force: n = !1
  }) {
    if (t.streamReader) {
      if (t.streamReaderCancelTimeout && (clearTimeout(t.streamReaderCancelTimeout), t.streamReaderCancelTimeout = null), !n) {
        if (t.renderTasks.size > 0)
          return;
        if (e instanceof o_) {
          let r = nL;
          e.extraDelay > 0 && e.extraDelay < 1e3 && (r += e.extraDelay), t.streamReaderCancelTimeout = setTimeout(() => {
            t.streamReaderCancelTimeout = null, this._abortOperatorList({
              intentState: t,
              reason: e,
              force: !0
            });
          }, r);
          return;
        }
      }
      if (t.streamReader.cancel(new Dl(e.message)).catch(() => {
      }), t.streamReader = null, !this._transport.destroyed) {
        for (const [r, s] of this._intentStates)
          if (s === t) {
            this._intentStates.delete(r);
            break;
          }
        this.cleanup();
      }
    }
  }
  get stats() {
    return this._stats;
  }
};
_o = new WeakMap(), eu = new WeakMap(), yw = new WeakMap(), nu = new WeakSet(), mp = function() {
  if (!o(this, _o) || this.destroyed)
    return !1;
  for (const {
    renderTasks: t,
    operatorList: e
  } of this._intentStates.values())
    if (t.size > 0 || !e.lastChunk)
      return !1;
  return this._intentStates.clear(), this.objs.clear(), this._transport.cleanupPage(this._id), p(this, _o, !1), !0;
}, m(zp, yw, 0);
let YS = zp;
var Ya, Lr, xo, iu, vw, ru, su, fi, Ov, xM, CM, Rv, Ld, Lv;
const qe = class qe {
  constructor({
    name: t = null,
    port: e = null,
    verbosity: n = $T()
  } = {}) {
    m(this, fi);
    m(this, Ya, Promise.withResolvers());
    m(this, Lr, null);
    m(this, xo, null);
    m(this, iu, null);
    if (this.name = t, this.destroyed = !1, this.verbosity = n, e) {
      if (o(qe, su).has(e))
        throw new Error("Cannot use more than one PDFWorker per port.");
      o(qe, su).set(e, this), y(this, fi, xM).call(this, e);
    } else
      y(this, fi, CM).call(this);
  }
  get promise() {
    return o(this, Ya).promise;
  }
  get port() {
    return o(this, xo);
  }
  get messageHandler() {
    return o(this, Lr);
  }
  destroy() {
    var t, e;
    this.destroyed = !0, (t = o(this, iu)) == null || t.terminate(), p(this, iu, null), o(qe, su).delete(o(this, xo)), p(this, xo, null), (e = o(this, Lr)) == null || e.destroy(), p(this, Lr, null);
  }
  static create(t) {
    const e = o(this, su).get(t == null ? void 0 : t.port);
    if (e) {
      if (e._pendingDestroy)
        throw new Error("PDFWorker.create - the worker is being destroyed.\nPlease remember to await `PDFDocumentLoadingTask.destroy()`-calls.");
      return e;
    }
    return new qe(t);
  }
  static get workerSrc() {
    if (In.workerSrc)
      return In.workerSrc;
    throw new Error('No "GlobalWorkerOptions.workerSrc" specified.');
  }
  static get _setupFakeWorkerGlobal() {
    return G(this, "_setupFakeWorkerGlobal", (async () => o(this, Ld, Lv) ? o(this, Ld, Lv) : (await import(
      /*webpackIgnore: true*/
      /*@vite-ignore*/
      this.workerSrc
    )).WorkerMessageHandler)());
  }
};
Ya = new WeakMap(), Lr = new WeakMap(), xo = new WeakMap(), iu = new WeakMap(), vw = new WeakMap(), ru = new WeakMap(), su = new WeakMap(), fi = new WeakSet(), Ov = function() {
  o(this, Ya).resolve(), o(this, Lr).send("configure", {
    verbosity: this.verbosity
  });
}, xM = function(t) {
  p(this, xo, t), p(this, Lr, new bl("main", "worker", t)), o(this, Lr).on("ready", () => {
  }), y(this, fi, Ov).call(this);
}, CM = function() {
  if (o(qe, ru) || o(qe, Ld, Lv)) {
    y(this, fi, Rv).call(this);
    return;
  }
  const {
    workerSrc: t
  } = qe;
  try {
    const e = new Worker(MP(t), {
      type: "module"
    }), n = new bl("main", "worker", e), r = () => {
      s.abort(), n.destroy(), e.terminate(), this.destroyed ? o(this, Ya).reject(new Error("Worker was destroyed")) : y(this, fi, Rv).call(this);
    }, s = new AbortController();
    e.addEventListener("error", () => {
      o(this, iu) || r();
    }, {
      signal: s.signal
    }), n.on("ready", (a) => {
      if (s.abort(), this.destroyed || !(a instanceof Uint8Array)) {
        r();
        return;
      }
      p(this, Lr, n), p(this, xo, e), p(this, iu, e), y(this, fi, Ov).call(this);
    });
  } catch {
    Qw("The worker has been disabled."), y(this, fi, Rv).call(this);
  }
}, Rv = function() {
  o(qe, ru) || (dt("Setting up fake worker."), p(qe, ru, !0)), qe._setupFakeWorkerGlobal.then((t) => {
    if (this.destroyed) {
      o(this, Ya).reject(new Error("Worker was destroyed"));
      return;
    }
    const e = new K2();
    p(this, xo, e);
    const n = `fake${Nt(qe, vw)._++}`, r = new bl(n + "_worker", n, e);
    t.setup(r, e), p(this, Lr, new bl(n, n + "_worker", e)), y(this, fi, Ov).call(this);
  }).catch((t) => {
    o(this, Ya).reject(new Error(`Setting up fake worker failed: "${t.message}".`));
  });
}, Ld = new WeakSet(), Lv = function() {
  var t;
  try {
    return ((t = globalThis.pdfjsWorker) == null ? void 0 : t.WorkerMessageHandler) || null;
  } catch {
    return null;
  }
}, m(qe, Ld), m(qe, vw, 0), m(qe, ru, !1), m(qe, su, /* @__PURE__ */ new WeakMap()), Ni && (p(qe, ru, !0), In.workerSrc || (In.workerSrc = "./pdf.worker.mjs"));
let lg = qe;
var Si, Fd, Ka, Co, xs, ou, Nd, ko, Om, Yr, yp, Fv;
class rL {
  constructor(t, e, n, r, s, a) {
    m(this, Yr);
    D(this, "downloadInfoCapability", Promise.withResolvers());
    m(this, Si, null);
    m(this, Fd, !1);
    m(this, Ka, /* @__PURE__ */ new Map());
    m(this, Co, null);
    m(this, xs, /* @__PURE__ */ new Map());
    m(this, ou, /* @__PURE__ */ new Map());
    m(this, Nd, /* @__PURE__ */ new Map());
    m(this, ko, null);
    m(this, Om, null);
    this.messageHandler = t, this.loadingTask = e, p(this, Co, n), this.commonObjs = new d_(), this.fontLoader = new xR({
      ownerDocument: r.ownerDocument,
      styleElement: r.styleElement
    }), this.rendererWorker = r.rendererWorker, this.loadingParams = r.loadingParams, this._params = r, this.canvasFactory = s.canvasFactory, this.filterFactory = s.filterFactory, this.binaryDataFactory = s.binaryDataFactory, this.pagesMapper = a, this.destroyed = !1, this.destroyCapability = null, this.setupMessageHandler();
  }
  updatePage(t) {
    o(this, xs).set(t._id, t), o(this, ou).set(t._pageIndex, Promise.resolve(t));
  }
  get annotationStorage() {
    return G(this, "annotationStorage", new u_());
  }
  getRenderingIntent(t, e = fa.ENABLE, n = null, r = !1, s = !1) {
    let a = Ri.DISPLAY, l = sg;
    switch (t) {
      case "any":
        a = Ri.ANY;
        break;
      case "display":
        break;
      case "print":
        a = Ri.PRINT;
        break;
      default:
        dt(`getRenderingIntent - invalid intent: ${t}`);
    }
    const c = a & Ri.PRINT && n instanceof PP ? n : this.annotationStorage;
    switch (e) {
      case fa.DISABLE:
        a += Ri.ANNOTATIONS_DISABLE;
        break;
      case fa.ENABLE:
        break;
      case fa.ENABLE_FORMS:
        a += Ri.ANNOTATIONS_FORMS;
        break;
      case fa.ENABLE_STORAGE:
        a += Ri.ANNOTATIONS_STORAGE, l = c.serializable;
        break;
      default:
        dt(`getRenderingIntent - invalid annotationMode: ${e}`);
    }
    r && (a += Ri.IS_EDITING), s && (a += Ri.OPLIST);
    const {
      ids: u,
      hash: h
    } = c.modifiedIds, d = [a, l.hash, h];
    return {
      renderingIntent: a,
      cacheKey: d.join("_"),
      annotationStorageSerializable: l,
      modifiedIds: u
    };
  }
  destroy() {
    var n;
    if (this.destroyCapability)
      return this.destroyCapability.promise;
    this.destroyed = !0, this.destroyCapability = Promise.withResolvers(), (n = o(this, ko)) == null || n.reject(new Error("Worker was destroyed during onPassword callback"));
    const t = [];
    for (const r of o(this, xs).values())
      t.push(r._destroy());
    o(this, xs).clear(), o(this, ou).clear(), o(this, Nd).clear(), Object.hasOwn(this, "annotationStorage") && this.annotationStorage.resetModified();
    const e = this.messageHandler.sendWithPromise("Terminate", null);
    return t.push(e), Promise.all(t).then(() => {
      var r, s;
      this.commonObjs.clear(), this.fontLoader.clear(), o(this, Ka).clear(), this.filterFactory.destroy(), ag.cleanup(), (r = o(this, Co)) == null || r.cancelAllRequests(new Dl("Worker was terminated.")), (s = this.messageHandler) == null || s.destroy(), this.messageHandler = null, this.rendererWorker = null, this.destroyCapability.resolve();
    }, this.destroyCapability.reject), this.destroyCapability.promise;
  }
  setupMessageHandler() {
    var r;
    const {
      messageHandler: t,
      loadingTask: e
    } = this;
    t.on("GetReader", (s, a) => {
      Oe(o(this, Co), "GetReader - no `BasePDFStream` instance available."), p(this, Si, o(this, Co).getFullReader()), o(this, Si).onProgress = (l) => y(this, Yr, Fv).call(this, l), a.onPull = () => {
        o(this, Si).read().then(function({
          value: l,
          done: c
        }) {
          if (c) {
            a.close();
            return;
          }
          Oe(l instanceof ArrayBuffer, "GetReader - expected an ArrayBuffer."), a.enqueue(new Uint8Array(l), 1, [l]);
        }).catch((l) => {
          a.error(l);
        });
      }, a.onCancel = (l) => {
        o(this, Si).cancel(l), a.ready.catch((c) => {
          if (!this.destroyed)
            throw c;
        });
      };
    }), t.on("ReaderHeadersReady", async (s) => {
      await o(this, Si).headersReady;
      const {
        isStreamingSupported: a,
        isRangeSupported: l,
        contentLength: c
      } = o(this, Si);
      return a && l && (o(this, Si).onProgress = null), {
        isStreamingSupported: a,
        isRangeSupported: l,
        contentLength: c
      };
    }), t.on("GetRangeReader", (s, a) => {
      Oe(o(this, Co), "GetRangeReader - no `BasePDFStream` instance available.");
      const l = o(this, Co).getRangeReader(s.begin, s.end);
      if (!l) {
        a.close();
        return;
      }
      a.onPull = () => {
        l.read().then(function({
          value: c,
          done: u
        }) {
          if (u) {
            a.close();
            return;
          }
          Oe(c instanceof ArrayBuffer, "GetRangeReader - expected an ArrayBuffer."), a.enqueue(new Uint8Array(c), 1, [c]);
        }).catch((c) => {
          a.error(c);
        });
      }, a.onCancel = (c) => {
        l.cancel(c), a.ready.catch((u) => {
          if (!this.destroyed)
            throw u;
        });
      };
    }), t.on("GetDoc", ({
      pdfInfo: s
    }) => {
      this.pagesMapper.pagesNumber = s.numPages, this._numPages = s.numPages, this._htmlForXfa = s.htmlForXfa, delete s.htmlForXfa, e._capability.resolve(new iL(s, this));
    }), t.on("DocException", (s) => {
      e._capability.reject(Zn(s));
    }), t.on("PasswordRequest", (s) => {
      p(this, ko, Promise.withResolvers());
      try {
        if (!e.onPassword)
          throw Zn(s);
        const a = (l) => {
          l instanceof Error ? o(this, ko).reject(l) : o(this, ko).resolve({
            password: l
          });
        };
        e.onPassword(a, s.code);
      } catch (a) {
        o(this, ko).reject(a);
      }
      return o(this, ko).promise;
    }), t.on("DataLoaded", (s) => {
      y(this, Yr, Fv).call(this, {
        loaded: s.length,
        total: s.length
      }), this.downloadInfoCapability.resolve(s);
    }), t.on("StartRenderPage", (s) => {
      if (this.destroyed)
        return;
      o(this, xs).get(s.pageProxyId)._startRenderPage(s.transparency, s.cacheKey);
    });
    const n = new qR({
      messageHandler: t,
      commonObjs: this.commonObjs,
      fontLoader: this.fontLoader,
      pageCache: o(this, xs),
      pdfBug: this._params.pdfBug
    });
    (r = this.rendererWorker) == null || r.promise.then(() => {
      var s, a;
      (a = (s = this.rendererWorker) == null ? void 0 : s.messageHandler) == null || a.on("FontFallback", (l) => this.destroyed ? null : t.sendWithPromise("FontFallback", l));
    }, () => {
    }), t.on("commonobj", ([s, a, l]) => {
      if (this.destroyed)
        return null;
      const {
        rendererWorker: c
      } = this;
      if (a === "CopyLocalImage") {
        if (this.commonObjs.has(s))
          return null;
        const u = n.resolveCommonObject(s, a, l);
        return u && (c == null || c.sendCommonObj(s, "Image", this.commonObjs.get(s))), u;
      }
      return c == null || c.sendCommonObj(s, a, l), this.commonObjs.has(s) || (n.resolveCommonObject(s, a, l), a === "Pattern" && this.commonObjs.get(s)[0] === "Mesh" && p(this, Fd, !0)), null;
    }), t.on("obj", ([s, a, l, c]) => {
      var u;
      this.destroyed || (l === "Pattern" && c[0] === "Mesh" && p(this, Fd, !0), n.resolveObject(s, a, l, c) && ((u = this.rendererWorker) == null || u.sendObj(s, a, l, c)));
    }), t.on("DocProgress", (s) => {
      this.destroyed || y(this, Yr, Fv).call(this, s);
    }), t.on("FetchBinaryData", async (s) => {
      if (this.destroyed)
        throw new Error("Worker was destroyed.");
      if (!this.binaryDataFactory)
        throw new Error("`BinaryDataFactory` not initialized, see the `useWorkerFetch` parameter.");
      return this.binaryDataFactory.fetch(s);
    });
  }
  getData() {
    return this.messageHandler.sendWithPromise("GetData", null);
  }
  saveDocument(t = null) {
    var r;
    this.annotationStorage.size <= 0 && dt("saveDocument called while `annotationStorage` is empty, please use the getData-method instead.");
    const {
      map: e,
      transfer: n
    } = this.annotationStorage.serializable;
    return this.messageHandler.sendWithPromise("SaveDocument", {
      isPureXfa: !!this._htmlForXfa,
      numPages: this._numPages,
      annotationStorage: e,
      supportsPrintToPDF: o(this, Om) !== null,
      filename: ((r = o(this, Si)) == null ? void 0 : r.filename) ?? null
    }, n).finally(() => {
      p(this, Om, null), this.annotationStorage.resetModified();
    });
  }
  extractPages(t, e = null) {
    var a;
    const n = {
      pageInfos: t
    };
    let r;
    const s = globalThis.ImageBitmap;
    if (typeof s == "function") {
      const l = Array.isArray(t) ? t : [t];
      for (const c of l)
        (c == null ? void 0 : c.image) instanceof s && (r || (r = [])).push(c.image);
    }
    if (this.annotationStorage.size > 0) {
      const l = this.annotationStorage.serializable;
      let {
        map: c
      } = l;
      (a = l.transfer) != null && a.length && (r ? r.push(...l.transfer) : r = l.transfer);
      const u = this.pagesMapper.getMapping();
      if (u) {
        const h = /* @__PURE__ */ new Map();
        for (const [d, f] of c) {
          if ((f == null ? void 0 : f.pageIndex) !== void 0 && f.pageIndex >= 0 && f.pageIndex < u.length) {
            const g = (e == null ? void 0 : e[f.pageIndex]) ?? 0, v = u[f.pageIndex] - 1;
            if (v !== f.pageIndex || g !== 0) {
              h.set(d, {
                ...f,
                pageIndex: v,
                copyLevel: g
              });
              continue;
            }
          }
          h.set(d, f);
        }
        c = h;
      }
      n.annotationStorage = c;
    }
    return this.messageHandler.sendWithPromise("ExtractPages", n, r).finally(() => {
      this.annotationStorage.resetModified();
    });
  }
  waitForGPU() {
    return this._params.enableWebGPU && o(this, Fd) && !OP() ? DP() : null;
  }
  getPage(t) {
    if (!Number.isInteger(t) || t <= 0 || t > this.pagesMapper.pagesNumber)
      return Promise.reject(new Error("Invalid page request."));
    const e = t - 1, n = this.pagesMapper.getPageId(t) - 1, r = o(this, ou).get(e);
    if (r)
      return r;
    const s = this.messageHandler.sendWithPromise("GetPage", {
      pageIndex: n
    }).then((a) => {
      if (this.destroyed)
        throw new Error("Transport destroyed");
      a.refStr && o(this, Nd).set(a.refStr, n);
      const l = new YS(e, a, this, this.pagesMapper, this._params.pdfBug);
      return o(this, xs).set(l._id, l), l;
    });
    return o(this, ou).set(e, s), s;
  }
  async getPageIndex(t) {
    if (!SS(t))
      throw new Error("Invalid pageIndex request.");
    const e = await this.messageHandler.sendWithPromise("GetPageIndex", {
      num: t.num,
      gen: t.gen
    }), n = this.pagesMapper.getPageNumber(e + 1);
    if (n === 0)
      throw new Error("GetPageIndex: page has been removed.");
    return n - 1;
  }
  getAnnotations(t, e) {
    return this.messageHandler.sendWithPromise("GetAnnotations", {
      pageIndex: this.pagesMapper.getPageId(t + 1) - 1,
      intent: e
    });
  }
  getFieldObjects() {
    return y(this, Yr, yp).call(this, "GetFieldObjects");
  }
  getSignatures() {
    return y(this, Yr, yp).call(this, "GetSignatures");
  }
  getSignatureData(t) {
    return this.messageHandler.sendWithPromise("GetSignatureData", t);
  }
  hasJSActions() {
    return y(this, Yr, yp).call(this, "HasJSActions");
  }
  getCalculationOrderIds() {
    return this.messageHandler.sendWithPromise("GetCalculationOrderIds", null);
  }
  getDestinations() {
    return this.messageHandler.sendWithPromise("GetDestinations", null);
  }
  getDestination(t) {
    return typeof t != "string" ? Promise.reject(new Error("Invalid destination request.")) : this.messageHandler.sendWithPromise("GetDestination", {
      id: t
    });
  }
  getPageLabels() {
    return this.messageHandler.sendWithPromise("GetPageLabels", null);
  }
  getPageLayout() {
    return this.messageHandler.sendWithPromise("GetPageLayout", null);
  }
  getPageMode() {
    return this.messageHandler.sendWithPromise("GetPageMode", null);
  }
  getViewerPreferences() {
    return this.messageHandler.sendWithPromise("GetViewerPreferences", null);
  }
  getOpenAction() {
    return this.messageHandler.sendWithPromise("GetOpenAction", null);
  }
  getAttachments() {
    return this.messageHandler.sendWithPromise("GetAttachments", null);
  }
  getAttachmentContent(t) {
    return this.messageHandler.sendWithPromise("GetAttachmentContent", t);
  }
  getAnnotationsByType(t, e) {
    return this.messageHandler.sendWithPromise("GetAnnotationsByType", {
      types: t,
      pageIndexesToSkip: e
    });
  }
  getDocJSActions() {
    return y(this, Yr, yp).call(this, "GetDocJSActions");
  }
  getPageJSActions(t) {
    return this.messageHandler.sendWithPromise("GetPageJSActions", {
      pageIndex: this.pagesMapper.getPageId(t + 1) - 1
    });
  }
  getStructTree(t) {
    return this.messageHandler.sendWithPromise("GetStructTree", {
      pageIndex: this.pagesMapper.getPageId(t + 1) - 1
    });
  }
  getOutline() {
    return this.messageHandler.sendWithPromise("GetOutline", null);
  }
  getOptionalContentConfig(t) {
    const e = "GetOptionalContentConfig";
    return o(this, Ka).getOrInsertComputed(e, () => this.messageHandler.sendWithPromise(e, null).catch((n) => (dt(`${e}: "${n}".`), null))).then((n) => new BS(n, t));
  }
  getPermissions() {
    return this.messageHandler.sendWithPromise("GetPermissions", null);
  }
  getMetadata() {
    const t = "GetMetadata";
    return o(this, Ka).getOrInsertComputed(t, () => this.messageHandler.sendWithPromise(t, null).then((e) => {
      var n, r;
      return {
        info: e[0],
        metadata: e[1] ? new $R(e[1]) : null,
        contentDispositionFilename: ((n = o(this, Si)) == null ? void 0 : n.filename) ?? null,
        contentLength: ((r = o(this, Si)) == null ? void 0 : r.contentLength) ?? null,
        hasStructTree: e[2]
      };
    }));
  }
  getMarkInfo() {
    return this.messageHandler.sendWithPromise("GetMarkInfo", null);
  }
  async startCleanup(t = !1) {
    var e;
    if (!this.destroyed) {
      await this.messageHandler.sendWithPromise("Cleanup", null);
      for (const n of o(this, xs).values())
        if (!n.cleanup())
          throw new Error(`startCleanup: Page ${n.pageNumber} is currently rendering.`);
      this.commonObjs.clear(), t || this.fontLoader.clear(), (e = this.rendererWorker) == null || e.cleanup(t), o(this, Ka).clear(), this.filterFactory.destroy(!0), ag.cleanup();
    }
  }
  cleanupPage(t) {
    var e;
    this.destroyed || this.messageHandler.send("CleanupPage", {
      pageProxyId: t
    }), (e = this.rendererWorker) == null || e.cleanupPage(t);
  }
  cachedPageNumber(t) {
    if (!SS(t))
      return null;
    const e = t.gen === 0 ? `${t.num}R` : `${t.num}R${t.gen}`, n = o(this, Nd).get(e);
    if (n >= 0) {
      const r = this.pagesMapper.getPageNumber(n + 1);
      if (r !== 0)
        return r;
    }
    return null;
  }
}
Si = new WeakMap(), Fd = new WeakMap(), Ka = new WeakMap(), Co = new WeakMap(), xs = new WeakMap(), ou = new WeakMap(), Nd = new WeakMap(), ko = new WeakMap(), Om = new WeakMap(), Yr = new WeakSet(), yp = function(t, e = null) {
  return o(this, Ka).getOrInsertComputed(t, () => this.messageHandler.sendWithPromise(t, e));
}, Fv = function({
  loaded: t,
  total: e
}) {
  var n, r;
  (r = (n = this.loadingTask).onProgress) == null || r.call(n, {
    loaded: t,
    total: e,
    percent: e ? ee(Math.round(t / e * 100), 0, 100) : NaN
  });
};
class sL {
  constructor(t) {
    D(this, "_internalRenderTask", null);
    D(this, "onContinue", null);
    D(this, "onError", null);
    D(this, "onFrame", null);
    this._internalRenderTask = t;
  }
  get promise() {
    return this._internalRenderTask.capability.promise;
  }
  cancel(t = 0) {
    this._internalRenderTask.cancel(null, t);
  }
  get separateAnnots() {
    const {
      separateAnnots: t
    } = this._internalRenderTask.operatorList;
    if (!t)
      return !1;
    const {
      annotationCanvasMap: e
    } = this._internalRenderTask;
    return t.form || t.canvas && (e == null ? void 0 : e.size) > 0;
  }
  get imageCoordinates() {
    return this._internalRenderTask.imageCoordinates || null;
  }
  get isWorkerRendering() {
    return this._internalRenderTask.isWorkerRendering;
  }
}
var au, Rm, qa, hn, Lm, lu;
const ql = class ql {
  constructor({
    callback: t,
    params: e,
    objs: n,
    commonObjs: r,
    annotationCanvasMap: s,
    operatorList: a,
    pageIndex: l,
    pageProxyId: c,
    canvasFactory: u,
    filterFactory: h,
    useRequestAnimationFrame: d = !1,
    pdfBug: f = !1,
    pageColors: g = null,
    operationsFilter: v = null,
    rendererWorker: b = null,
    waitForGPU: E = null
  }) {
    m(this, au, null);
    m(this, Rm, null);
    m(this, qa, null);
    m(this, hn, null);
    m(this, Lm, null);
    this.callback = t, this.params = e, this.objs = n, this.commonObjs = r, this.annotationCanvasMap = s, this.operatorListIdx = null, this.operatorList = a, this._pageIndex = l, this.canvasFactory = u, this.filterFactory = h, this._pdfBug = f, this.pageColors = g, this.running = !1, this.graphicsReadyCallback = null, this.graphicsReady = !1, this._useRequestAnimationFrame = d === !0 && typeof window < "u", this.cancelled = !1, this.capability = Promise.withResolvers(), this.task = new sL(this), this._cancelBound = this.cancel.bind(this), this._continueBound = this._continue.bind(this), this._scheduleNextBound = this._scheduleNext.bind(this), this._nextBound = this._next.bind(this), this._canvas = e.canvas, this._canvasContext = e.canvas ? null : e.canvasContext, this._operationsFilter = v, p(this, Lm, E), p(this, hn, (b == null ? void 0 : b.createRenderTask({
      pageProxyId: c,
      operatorList: a,
      params: e,
      pageColors: g,
      canvasFactory: u,
      annotationCanvasMap: s,
      onFrame: () => {
        var w, A;
        return (A = (w = this.task).onFrame) == null ? void 0 : A.call(w);
      },
      onError: (w) => this.cancel(w)
    })) ?? null);
  }
  get completed() {
    return this.capability.promise.catch(() => {
    });
  }
  get isWorkerRendering() {
    return !!o(this, hn);
  }
  get imageCoordinates() {
    var t;
    return o(this, hn) ? o(this, hn).imageCoordinates : (t = o(this, Rm)) == null ? void 0 : t.take();
  }
  get recordedBBoxes() {
    var t;
    return o(this, hn) ? o(this, hn).recordedBBoxes : (t = o(this, au)) == null ? void 0 : t.take();
  }
  get debugMetadata() {
    var t;
    return ((t = o(this, au)) == null ? void 0 : t.takeDebugMetadata()) ?? null;
  }
  async initializeGraphics({
    transparency: t = !1,
    optionalContentConfig: e
  }) {
    var n, r;
    if (!this.cancelled) {
      if (this._canvas) {
        if (o(ql, lu).has(this._canvas))
          throw new Error("Cannot use the same canvas during multiple render() operations. Use different canvas or ensure previous operations were cancelled or completed.");
        o(ql, lu).add(this._canvas);
      }
      if (this._pdfBug && ((n = globalThis.StepperManager) != null && n.enabled) && (this.stepper = globalThis.StepperManager.create(this._pageIndex), this.stepper.init(this.operatorList), this.stepper.nextBreakPoint = this.stepper.getNextBreakPoint()), o(this, hn)) {
        const s = await o(this, hn).initialize(t, e);
        if (this.cancelled)
          return;
        s || p(this, hn, null);
      }
      if (!o(this, hn)) {
        const {
          viewport: s,
          transform: a,
          background: l,
          recordOperations: c,
          recordImages: u,
          recordForDebugger: h
        } = this.params, d = this._canvasContext || this.canvasFactory.getNoAlphaContext(this._canvas), {
          dependencyTracker: f,
          imagesTracker: g
        } = aR(this._canvas, this.operatorList.fnArray.length, {
          recordOperations: c,
          recordImages: u,
          recordDebugMetadata: h
        });
        p(this, au, f), p(this, Rm, g), this.gfx = new Th(d, this.commonObjs, this.objs, this.canvasFactory, this.filterFactory, {
          optionalContentConfig: e
        }, this.annotationCanvasMap, this.pageColors, f, g), this.gfx.beginDrawing({
          transform: a,
          viewport: s,
          transparency: t,
          background: l
        });
      }
      this.operatorListIdx = 0, this.graphicsReady = !0, (r = this.graphicsReadyCallback) == null || r.call(this);
    }
  }
  cancel(t = null, e = 0) {
    var n, r, s, a;
    this.running = !1, this.cancelled = !0, (n = o(this, hn)) == null || n.cancel(), (r = this.gfx) == null || r.endDrawing(), o(this, qa) && (window.cancelAnimationFrame(o(this, qa)), p(this, qa, null)), o(ql, lu).delete(this._canvas), t || (t = new o_(`Rendering cancelled, page ${this._pageIndex + 1}`, e)), this.callback(t), (a = (s = this.task).onError) == null || a.call(s, t);
  }
  operatorListChanged() {
    var t, e;
    if (!this.graphicsReady) {
      this.graphicsReadyCallback || (this.graphicsReadyCallback = this._continueBound);
      return;
    }
    (t = o(this, au)) == null || t.growOperationsCount(this.operatorList.fnArray.length), (e = this.stepper) == null || e.updateOperatorList(this.operatorList), !this.running && this._continue();
  }
  _continue() {
    this.running = !0, !this.cancelled && (this.task.onContinue ? this.task.onContinue(this._scheduleNextBound) : this._scheduleNext());
  }
  _scheduleNext() {
    this._useRequestAnimationFrame ? p(this, qa, window.requestAnimationFrame(() => {
      p(this, qa, null), this._nextBound().catch(this._cancelBound);
    })) : Promise.resolve().then(this._nextBound).catch(this._cancelBound);
  }
  async _next() {
    var n, r;
    if (this.cancelled)
      return;
    if (!o(this, hn)) {
      const s = (n = o(this, Lm)) == null ? void 0 : n.call(this);
      if (s && (await s, this.cancelled))
        return;
    }
    const {
      operatorList: t
    } = this, {
      lastChunk: e
    } = t;
    if (o(this, hn)) {
      if (this.operatorListIdx = await o(this, hn).executeOperatorList(t, this.operatorListIdx, this._operationsFilter), this.cancelled)
        return;
      if (this.operatorListIdx !== t.argsArray.length || e !== t.lastChunk) {
        this._continue();
        return;
      }
    } else
      this.operatorListIdx = this.gfx.executeOperatorList(t, this.operatorListIdx, this._continueBound, null, this.stepper, this._operationsFilter);
    this.operatorListIdx === t.argsArray.length && (this.running = !1, e && ((r = this.gfx) == null || r.endDrawing(), o(ql, lu).delete(this._canvas), this.callback()));
  }
};
au = new WeakMap(), Rm = new WeakMap(), qa = new WeakMap(), hn = new WeakMap(), Lm = new WeakMap(), lu = new WeakMap(), m(ql, lu, /* @__PURE__ */ new WeakSet());
let KS = ql;
const oL = "6.5.438", aL = "0a4153349";
var Ei, cu, Bd, $e, Fm, zd, To, Nm, Qa, Fr, Bm, Kt, qS, QS, ZS, Xl, kM, oa;
const ti = class ti {
  constructor({
    editor: t = null,
    uiManager: e = null
  }) {
    m(this, Kt);
    m(this, Ei, null);
    m(this, cu, null);
    m(this, Bd);
    m(this, $e, null);
    m(this, Fm, !1);
    m(this, zd, !1);
    m(this, To, null);
    m(this, Nm);
    m(this, Qa, null);
    m(this, Fr, null);
    var n, r;
    t ? (p(this, zd, !1), p(this, To, t)) : p(this, zd, !0), p(this, Fr, (t == null ? void 0 : t._uiManager) || e), p(this, Nm, o(this, Fr)._eventBus), p(this, Bd, ((n = t == null ? void 0 : t.color) == null ? void 0 : n.toUpperCase()) || ((r = o(this, Fr)) == null ? void 0 : r.highlightColors.values().next().value) || "#FFFF98"), o(ti, Bm) || p(ti, Bm, Object.freeze({
      blue: "pdfjs-editor-colorpicker-blue",
      green: "pdfjs-editor-colorpicker-green",
      pink: "pdfjs-editor-colorpicker-pink",
      red: "pdfjs-editor-colorpicker-red",
      yellow: "pdfjs-editor-colorpicker-yellow"
    }));
  }
  static get _keyboardManager() {
    return G(this, "_keyboardManager", new Wu([[["Escape"], ti.prototype._hideDropdownFromKeyboard], [["Space"], ti.prototype._colorSelectFromKeyboard], [["ArrowDown", "ArrowRight"], ti.prototype._moveToNext], [["ArrowUp", "ArrowLeft"], ti.prototype._moveToPrevious], [["Home"], ti.prototype._moveToBeginning], [["End"], ti.prototype._moveToEnd]]));
  }
  renderButton() {
    const t = p(this, Ei, document.createElement("button"));
    t.className = "colorPicker", t.tabIndex = "0", t.setAttribute("data-l10n-id", "pdfjs-editor-colorpicker-button"), t.ariaHasPopup = "true", o(this, To) && (t.ariaControls = `${o(this, To).id}_colorpicker_dropdown`);
    const e = o(this, Fr)._signal;
    t.addEventListener("click", y(this, Kt, Xl).bind(this), {
      signal: e
    }), t.addEventListener("keydown", y(this, Kt, ZS).bind(this), {
      signal: e
    });
    const n = p(this, cu, document.createElement("span"));
    return n.className = "swatch", n.ariaHidden = "true", n.style.backgroundColor = o(this, Bd), t.append(n), t;
  }
  renderMainDropdown() {
    const t = p(this, $e, y(this, Kt, qS).call(this));
    return t.ariaOrientation = "horizontal", t.ariaLabelledBy = "highlightColorPickerLabel", t;
  }
  _colorSelectFromKeyboard(t) {
    if (t.target === o(this, Ei)) {
      y(this, Kt, Xl).call(this, t);
      return;
    }
    const e = t.target.getAttribute("data-color");
    e && y(this, Kt, QS).call(this, e, t);
  }
  _moveToNext(t) {
    var e, n;
    if (!o(this, Kt, oa)) {
      y(this, Kt, Xl).call(this, t);
      return;
    }
    if (t.target === o(this, Ei)) {
      (e = o(this, $e).firstElementChild) == null || e.focus();
      return;
    }
    (n = t.target.nextSibling) == null || n.focus();
  }
  _moveToPrevious(t) {
    var e, n;
    if (t.target === ((e = o(this, $e)) == null ? void 0 : e.firstElementChild) || t.target === o(this, Ei)) {
      o(this, Kt, oa) && this._hideDropdownFromKeyboard();
      return;
    }
    o(this, Kt, oa) || y(this, Kt, Xl).call(this, t), (n = t.target.previousSibling) == null || n.focus();
  }
  _moveToBeginning(t) {
    var e;
    if (!o(this, Kt, oa)) {
      y(this, Kt, Xl).call(this, t);
      return;
    }
    (e = o(this, $e).firstElementChild) == null || e.focus();
  }
  _moveToEnd(t) {
    var e;
    if (!o(this, Kt, oa)) {
      y(this, Kt, Xl).call(this, t);
      return;
    }
    (e = o(this, $e).lastElementChild) == null || e.focus();
  }
  hideDropdown() {
    var t, e;
    (t = o(this, $e)) == null || t.classList.add("hidden"), o(this, Ei).ariaExpanded = "false", (e = o(this, Qa)) == null || e.abort(), p(this, Qa, null);
  }
  _hideDropdownFromKeyboard() {
    var t;
    if (!o(this, zd)) {
      if (!o(this, Kt, oa)) {
        (t = o(this, To)) == null || t.unselect();
        return;
      }
      this.hideDropdown(), o(this, Ei).focus({
        preventScroll: !0,
        focusVisible: o(this, Fm)
      });
    }
  }
  update(t) {
    if (o(this, cu) && (o(this, cu).style.backgroundColor = t), !o(this, $e))
      return;
    const e = o(this, Fr).highlightColors.values();
    for (const n of o(this, $e).children)
      n.ariaSelected = e.next().value === t.toUpperCase();
  }
  destroy() {
    var t, e;
    (t = o(this, Ei)) == null || t.remove(), p(this, Ei, null), p(this, cu, null), (e = o(this, $e)) == null || e.remove(), p(this, $e, null);
  }
};
Ei = new WeakMap(), cu = new WeakMap(), Bd = new WeakMap(), $e = new WeakMap(), Fm = new WeakMap(), zd = new WeakMap(), To = new WeakMap(), Nm = new WeakMap(), Qa = new WeakMap(), Fr = new WeakMap(), Bm = new WeakMap(), Kt = new WeakSet(), qS = function() {
  const t = document.createElement("div"), e = o(this, Fr)._signal;
  t.addEventListener("contextmenu", Zr, {
    signal: e
  }), t.className = "dropdown", t.role = "listbox", t.ariaMultiSelectable = "false", t.ariaOrientation = "vertical", t.setAttribute("data-l10n-id", "pdfjs-editor-colorpicker-dropdown"), o(this, To) && (t.id = `${o(this, To).id}_colorpicker_dropdown`);
  for (const [n, r] of o(this, Fr).highlightColors) {
    const s = document.createElement("button");
    s.tabIndex = "0", s.role = "option", s.setAttribute("data-color", r), s.title = n, s.setAttribute("data-l10n-id", o(ti, Bm)[n]);
    const a = document.createElement("span");
    s.append(a), a.className = "swatch", a.style.backgroundColor = r, s.ariaSelected = r === o(this, Bd), s.addEventListener("click", y(this, Kt, QS).bind(this, r), {
      signal: e
    }), t.append(s);
  }
  return t.addEventListener("keydown", y(this, Kt, ZS).bind(this), {
    signal: e
  }), t;
}, QS = function(t, e) {
  e.stopPropagation(), o(this, Nm).dispatch("switchannotationeditorparams", {
    source: this,
    type: Tt.HIGHLIGHT_COLOR,
    value: t
  }), this.update(t);
}, ZS = function(t) {
  ti._keyboardManager.exec(this, t);
}, Xl = function(t) {
  if (o(this, Kt, oa)) {
    this.hideDropdown();
    return;
  }
  if (p(this, Fm, t.detail === 0), o(this, Qa) || (p(this, Qa, new AbortController()), window.addEventListener("pointerdown", y(this, Kt, kM).bind(this), {
    signal: o(this, Fr).combinedSignal(o(this, Qa))
  })), o(this, Ei).ariaExpanded = "true", o(this, $e)) {
    o(this, $e).classList.remove("hidden");
    return;
  }
  const e = p(this, $e, y(this, Kt, qS).call(this));
  o(this, Ei).append(e);
}, kM = function(t) {
  var e;
  (e = o(this, $e)) != null && e.contains(t.target) || this.hideDropdown();
}, oa = function() {
  return o(this, $e) && !o(this, $e).classList.contains("hidden");
}, m(ti, Bm, null);
let H0 = ti;
var _i, jd, uu, Po, zm;
const Ql = class Ql {
  constructor(t) {
    m(this, _i, null);
    m(this, jd, !1);
    m(this, uu, null);
    m(this, Po, null);
    p(this, uu, t), p(this, Po, t._uiManager), o(Ql, zm) || p(Ql, zm, Object.freeze({
      freetext: "pdfjs-editor-color-picker-free-text-input",
      ink: "pdfjs-editor-color-picker-ink-input"
    }));
  }
  renderButton() {
    if (o(this, _i))
      return o(this, _i);
    const {
      editorType: t,
      colorType: e,
      colorAndOpacityType: n,
      opacityType: r,
      color: s,
      opacity: a
    } = o(this, uu), l = p(this, jd, zt.isAlphaColorInputSupported && r !== void 0), c = p(this, _i, document.createElement("input"));
    if (c.type = "color", l) {
      c.setAttribute("alpha", "");
      const u = V.hexNums[Math.round((a ?? 1) * 255)];
      c.value = (s || "#000000") + u;
    } else
      c.value = s || "#000000";
    return c.className = "basicColorPicker", c.tabIndex = 0, c.setAttribute("data-l10n-id", o(Ql, zm)[t]), c.addEventListener("input", () => {
      if (l) {
        const u = Bf(c.value);
        if (!u)
          return;
        const [h, d, f, g] = u, v = V.makeHexColor(h, d, f);
        n !== void 0 ? o(this, Po).updateParams(n, {
          color: v,
          opacity: g
        }) : (o(this, Po).updateParams(e, v), o(this, Po).updateParams(r, g));
      } else
        o(this, Po).updateParams(e, c.value);
    }, {
      signal: o(this, Po)._signal
    }), c;
  }
  update(t) {
    if (o(this, _i))
      if (o(this, jd)) {
        const e = V.hexNums[Math.round(o(this, uu).opacity * 255)];
        o(this, _i).value = t + e;
      } else
        o(this, _i).value = t;
  }
  updateOpacity(t) {
    if (!o(this, _i) || !o(this, jd))
      return;
    const e = V.hexNums[Math.round(t * 255)];
    o(this, _i).value = o(this, uu).color + e;
  }
  destroy() {
    var t;
    (t = o(this, _i)) == null || t.remove(), p(this, _i, null);
  }
  hideDropdown() {
  }
};
_i = new WeakMap(), jd = new WeakMap(), uu = new WeakMap(), Po = new WeakMap(), zm = new WeakMap(), m(Ql, zm, null);
let $0 = Ql;
function dC(i) {
  return Math.floor(ee(i, 0, 1) * 255).toString(16).padStart(2, "0");
}
function Kf(i) {
  return ee(i, 0, 1) * 255;
}
class fC {
  static CMYK_G([t, e, n, r]) {
    return ["G", 1 - Math.min(1, 0.3 * t + 0.59 * n + 0.11 * e + r)];
  }
  static G_CMYK([t]) {
    return ["CMYK", 0, 0, 0, 1 - t];
  }
  static G_RGB([t]) {
    return ["RGB", t, t, t];
  }
  static G_rgb([t]) {
    return t = Kf(t), [t, t, t];
  }
  static G_HTML([t]) {
    const e = dC(t);
    return `#${e}${e}${e}`;
  }
  static RGB_G([t, e, n]) {
    return ["G", 0.3 * t + 0.59 * e + 0.11 * n];
  }
  static RGB_rgb(t) {
    return t.map(Kf);
  }
  static RGB_HTML(t) {
    return `#${t.map(dC).join("")}`;
  }
  static T_HTML() {
    return "#00000000";
  }
  static T_rgb() {
    return [null];
  }
  static CMYK_RGB([t, e, n, r]) {
    return ["RGB", 1 - Math.min(1, t + r), 1 - Math.min(1, n + r), 1 - Math.min(1, e + r)];
  }
  static CMYK_rgb([t, e, n, r]) {
    return [Kf(1 - Math.min(1, t + r)), Kf(1 - Math.min(1, n + r)), Kf(1 - Math.min(1, e + r))];
  }
  static CMYK_HTML(t) {
    const e = this.CMYK_RGB(t).slice(1);
    return this.RGB_HTML(e);
  }
  static RGB_CMYK([t, e, n]) {
    const r = 1 - t, s = 1 - e, a = 1 - n, l = Math.min(r, s, a);
    return ["CMYK", r, s, a, l];
  }
}
class lL {
  create(t, e, n = !1) {
    if (t <= 0 || e <= 0)
      throw new Error("Invalid SVG dimensions");
    const r = this._createSVG("svg:svg");
    return r.setAttribute("version", "1.1"), n || (r.setAttribute("width", `${t}px`), r.setAttribute("height", `${e}px`)), r.setAttribute("preserveAspectRatio", "none"), r.setAttribute("viewBox", `0 0 ${t} ${e}`), r;
  }
  createElement(t) {
    if (typeof t != "string")
      throw new Error("Invalid SVG element type");
    return this._createSVG(t);
  }
  _createSVG(t) {
    Dt("Abstract method `_createSVG` called.");
  }
}
class f_ extends lL {
  _createSVG(t) {
    return document.createElementNS($n, t);
  }
}
const cL = 9, Xu = /* @__PURE__ */ new WeakSet(), uL = (/* @__PURE__ */ new Date()).getTimezoneOffset() * 60 * 1e3;
class VA {
  static create(t) {
    switch (t.data.annotationType) {
      case ye.LINK:
        return new p_(t);
      case ye.TEXT:
        return new dL(t);
      case ye.WIDGET:
        switch (t.data.fieldType) {
          case "Tx":
            return new fL(t);
          case "Btn":
            return t.data.radioButton ? new mL(t) : t.data.checkBox ? new gL(t) : new yL(t);
          case "Ch":
            return new vL(t);
          case "Sig":
            return new pL(t);
        }
        return new Zu(t);
      case ye.POPUP:
        return new t1(t);
      case ye.FREETEXT:
        return new RM(t);
      case ye.LINE:
        return new AL(t);
      case ye.SQUARE:
        return new bL(t);
      case ye.CIRCLE:
        return new SL(t);
      case ye.POLYLINE:
        return new LM(t);
      case ye.CARET:
        return new _L(t);
      case ye.INK:
        return new g_(t);
      case ye.POLYGON:
        return new EL(t);
      case ye.HIGHLIGHT:
        return new FM(t);
      case ye.UNDERLINE:
        return new xL(t);
      case ye.SQUIGGLY:
        return new CL(t);
      case ye.STRIKEOUT:
        return new kL(t);
      case ye.STAMP:
        return new NM(t);
      case ye.FILEATTACHMENT:
        return new TL(t);
      case ye.RICHMEDIA:
      case ye.SCREEN:
      case ye.SOUND:
        return new BM(t);
      default:
        return new Vt(t);
    }
  }
}
var hu, Ud, cr, jm, JS;
const ww = class ww {
  constructor(t, {
    isRenderable: e = !1,
    ignoreBorder: n = !1,
    createQuadrilaterals: r = !1
  } = {}) {
    m(this, jm);
    m(this, hu, null);
    m(this, Ud, !1);
    m(this, cr, null);
    this.isRenderable = e, this.data = t.data, this.layer = t.layer, this.linkService = t.linkService, this.downloadManager = t.downloadManager, this.imageResourcesPath = t.imageResourcesPath, this.renderForms = t.renderForms, this.annotationStorage = t.annotationStorage, this.enableComment = t.enableComment, this.enableAnnotationEditing = t.enableAnnotationEditing !== !1, this.enableScripting = t.enableScripting, this.hasJSActions = t.hasJSActions, this._fieldObjects = t.fieldObjects, this.parent = t.parent, this.hasOwnCommentButton = !1, e && (this.contentElement = this.container = this._createContainer(n)), r && this._createQuadrilaterals();
  }
  static _hasPopupData({
    contentsObj: t,
    richText: e
  }) {
    return !!(t != null && t.str || e != null && e.str);
  }
  static get _svgFactory() {
    return G(this, "_svgFactory", new f_());
  }
  get _isEditable() {
    return this.enableAnnotationEditing && this.data.isEditable;
  }
  get hasPopupData() {
    return ww._hasPopupData(this.data) || this.enableComment && !!this.commentText;
  }
  get commentData() {
    var n;
    const {
      data: t
    } = this, e = (n = this.annotationStorage) == null ? void 0 : n.getEditor(t.id);
    return e ? e.getData() : t;
  }
  get hasCommentButton() {
    return this.enableComment && this.hasPopupElement;
  }
  get commentButtonPosition() {
    var l;
    const t = (l = this.annotationStorage) == null ? void 0 : l.getEditor(this.data.id);
    if (t)
      return t.commentButtonPositionInPage;
    const {
      quadPoints: e,
      inkLists: n,
      rect: r
    } = this.data;
    let s = -1 / 0, a = -1 / 0;
    if ((e == null ? void 0 : e.length) >= 8) {
      for (let c = 0; c < e.length; c += 8)
        e[c + 1] > a ? (a = e[c + 1], s = e[c + 2]) : e[c + 1] === a && (s = Math.max(s, e[c + 2]));
      return [s, a];
    }
    if ((n == null ? void 0 : n.length) >= 1) {
      for (const c of n)
        for (let u = 0, h = c.length; u < h; u += 2)
          c[u + 1] > a ? (a = c[u + 1], s = c[u]) : c[u + 1] === a && (s = Math.max(s, c[u]));
      if (s !== 1 / 0)
        return [s, a];
    }
    return r ? [r[2], r[3]] : null;
  }
  _normalizePoint(t) {
    const {
      page: {
        view: e
      },
      viewport: {
        rawDims: {
          pageWidth: n,
          pageHeight: r,
          pageX: s,
          pageY: a
        }
      }
    } = this.parent;
    return t[1] = e[3] - t[1] + e[1], t[0] = 100 * (t[0] - s) / n, t[1] = 100 * (t[1] - a) / r, t;
  }
  get commentText() {
    var e, n, r;
    const {
      data: t
    } = this;
    return ((n = (e = this.annotationStorage.getRawValue(`${Mf}${t.id}`)) == null ? void 0 : e.popup) == null ? void 0 : n.contents) || ((r = t.contentsObj) == null ? void 0 : r.str) || "";
  }
  set commentText(t) {
    const {
      data: e
    } = this, n = {
      deleted: !t,
      contents: t || ""
    };
    this.annotationStorage.updateEditor(e.id, {
      popup: n
    }) || this.annotationStorage.setValue(`${Mf}${e.id}`, {
      id: e.id,
      annotationType: e.annotationType,
      page: this.parent.page,
      popup: n,
      popupRef: e.popupRef,
      modificationDate: /* @__PURE__ */ new Date()
    }), t || this.removePopup();
  }
  removePopup() {
    var t, e;
    (e = ((t = o(this, cr)) == null ? void 0 : t.popup) || this.popup) == null || e.remove(), p(this, cr, this.popup = null);
  }
  updateEdited(t) {
    var s;
    if (!this.container)
      return;
    t.rect && (o(this, hu) || p(this, hu, {
      rect: this.data.rect.slice(0)
    }));
    const {
      rect: e,
      popup: n
    } = t;
    e && y(this, jm, JS).call(this, e);
    let r = ((s = o(this, cr)) == null ? void 0 : s.popup) || this.popup;
    !r && (n != null && n.text) && (this._createPopup(n), r = o(this, cr).popup), r && (r.updateEdited(t), n != null && n.deleted && (r.remove(), p(this, cr, null), this.popup = null));
  }
  resetEdited() {
    var t;
    o(this, hu) && (y(this, jm, JS).call(this, o(this, hu).rect), (t = o(this, cr)) == null || t.popup.resetEdited(), p(this, hu, null));
  }
  _createContainer(t) {
    const {
      data: e,
      parent: {
        page: n,
        viewport: r
      }
    } = this, s = document.createElement("section");
    s.setAttribute("data-annotation-id", e.id), !(this instanceof Zu) && !(this instanceof p_) && !(this instanceof BM) && (s.tabIndex = 0);
    const {
      style: a
    } = s;
    if (a.zIndex = this.parent.zIndex, this.parent.zIndex += 2, e.alternativeText && (s.title = e.alternativeText), e.noRotate && s.classList.add("norotate"), !e.rect || this instanceof t1) {
      const {
        rotation: b
      } = e;
      return !e.hasOwnCanvas && b !== 0 && this.setRotation(b, s), s;
    }
    const {
      width: l,
      height: c
    } = this;
    if (!t && e.borderStyle.width > 0) {
      a.borderWidth = `${e.borderStyle.width}px`;
      const b = e.borderStyle.horizontalCornerRadius, E = e.borderStyle.verticalCornerRadius;
      if (b > 0 || E > 0) {
        const A = `calc(${b}px * var(--total-scale-factor)) / calc(${E}px * var(--total-scale-factor))`;
        a.borderRadius = A;
      }
      switch (e.borderStyle.style) {
        case nh.SOLID:
          a.borderStyle = "solid";
          break;
        case nh.DASHED:
          a.borderStyle = "dashed";
          break;
        case nh.BEVELED:
          dt("Unimplemented border style: beveled");
          break;
        case nh.INSET:
          dt("Unimplemented border style: inset");
          break;
        case nh.UNDERLINE:
          a.borderBottomStyle = "solid";
          break;
      }
      const w = e.borderColor || null;
      w ? (p(this, Ud, !0), a.borderColor = V.makeHexColor(...w)) : a.borderWidth = 0;
    }
    const u = V.normalizeRect([e.rect[0], n.view[3] - e.rect[1] + n.view[1], e.rect[2], n.view[3] - e.rect[3] + n.view[1]]), {
      pageWidth: h,
      pageHeight: d,
      pageX: f,
      pageY: g
    } = r.rawDims;
    a.left = `${100 * (u[0] - f) / h}%`, a.top = `${100 * (u[1] - g) / d}%`;
    const {
      rotation: v
    } = e;
    return e.hasOwnCanvas || v === 0 ? (a.width = `${100 * l / h}%`, a.height = `${100 * c / d}%`) : this.setRotation(v, s), s;
  }
  setRotation(t, e = this.container) {
    if (!this.data.rect)
      return;
    const {
      pageWidth: n,
      pageHeight: r
    } = this.parent.viewport.rawDims;
    let {
      width: s,
      height: a
    } = this;
    t % 180 !== 0 && ([s, a] = [a, s]), e.style.width = `${100 * s / n}%`, e.style.height = `${100 * a / r}%`, e.setAttribute("data-main-rotation", (360 - t) % 360);
  }
  get _commonActions() {
    const t = (e, n, r) => {
      const s = r.detail[e], a = s[0], l = s.slice(1);
      r.target.style[n] = fC[`${a}_HTML`](l), this.annotationStorage.setValue(this.data.id, {
        [n]: fC[`${a}_rgb`](l)
      });
    };
    return G(this, "_commonActions", {
      display: (e) => {
        const {
          display: n
        } = e.detail, r = n % 2 === 1;
        this.container.style.visibility = r ? "hidden" : "visible", this.annotationStorage.setValue(this.data.id, {
          noView: r,
          noPrint: n === 1 || n === 2
        });
      },
      print: (e) => {
        this.annotationStorage.setValue(this.data.id, {
          noPrint: !e.detail.print
        });
      },
      hidden: (e) => {
        const {
          hidden: n
        } = e.detail;
        this.container.style.visibility = n ? "hidden" : "visible", this.annotationStorage.setValue(this.data.id, {
          noPrint: n,
          noView: n
        });
      },
      focus: (e) => {
        setTimeout(() => e.target.focus({
          preventScroll: !1
        }), 0);
      },
      userName: (e) => {
        e.target.title = e.detail.userName;
      },
      readonly: (e) => {
        e.target.disabled = e.detail.readonly;
      },
      required: (e) => {
        this._setRequired(e.target, e.detail.required);
      },
      bgColor: (e) => {
        t("bgColor", "backgroundColor", e);
      },
      fillColor: (e) => {
        t("fillColor", "backgroundColor", e);
      },
      fgColor: (e) => {
        t("fgColor", "color", e);
      },
      textColor: (e) => {
        t("textColor", "color", e);
      },
      borderColor: (e) => {
        t("borderColor", "borderColor", e);
      },
      strokeColor: (e) => {
        t("strokeColor", "borderColor", e);
      },
      rotation: (e) => {
        const n = e.detail.rotation;
        this.setRotation(n), this.annotationStorage.setValue(this.data.id, {
          rotation: n
        });
      }
    });
  }
  _dispatchEventFromSandbox(t, e) {
    const n = this._commonActions;
    for (const r of Object.keys(e.detail)) {
      const s = t[r] || n[r];
      s == null || s(e);
    }
  }
  _setDefaultPropertiesFromJS(t) {
    if (!this.enableScripting)
      return;
    const e = this.annotationStorage.getRawValue(this.data.id);
    if (!e)
      return;
    const n = this._commonActions;
    for (const [r, s] of Object.entries(e)) {
      const a = n[r];
      if (a) {
        const l = {
          detail: {
            [r]: s
          },
          target: t
        };
        a(l), delete e[r];
      }
    }
  }
  _createQuadrilaterals() {
    if (!this.container)
      return;
    const {
      quadPoints: t
    } = this.data;
    if (!t)
      return;
    const [e, n, r, s] = this.data.rect.map(Math.fround);
    if (t.length === 8) {
      const [b, E, w, A] = t.subarray(2, 6);
      if (r === b && s === E && e === w && n === A)
        return;
    }
    const {
      style: a
    } = this.container;
    let l;
    if (o(this, Ud)) {
      const {
        borderColor: b,
        borderWidth: E
      } = a;
      a.borderWidth = 0, l = ["url('data:image/svg+xml;utf8,", `<svg xmlns="${$n}" preserveAspectRatio="none" viewBox="0 0 1 1">`, `<g fill="transparent" stroke="${b}" stroke-width="${E}">`], this.container.classList.add("hasBorder");
    }
    const c = r - e, u = s - n, h = ww._svgFactory, d = h.createElement("svg");
    d.classList.add("quadrilateralsContainer"), d.setAttribute("width", 0), d.setAttribute("height", 0), d.role = "none";
    const f = h.createElement("defs");
    d.append(f);
    const g = h.createElement("clipPath"), v = `clippath_${this.data.id}`;
    g.setAttribute("id", v), g.setAttribute("clipPathUnits", "objectBoundingBox"), f.append(g);
    for (let b = 2, E = t.length; b < E; b += 8) {
      const w = t[b], A = t[b + 1], S = t[b + 2], x = t[b + 3], T = h.createElement("rect"), k = (S - e) / c, P = (s - A) / u, _ = (w - S) / c, C = (A - x) / u;
      T.setAttribute("x", k), T.setAttribute("y", P), T.setAttribute("width", _), T.setAttribute("height", C), g.append(T), l == null || l.push(`<rect vector-effect="non-scaling-stroke" x="${k}" y="${P}" width="${_}" height="${C}"/>`);
    }
    o(this, Ud) && (l.push("</g></svg>')"), a.backgroundImage = l.join("")), this.container.append(d), this.container.style.clipPath = `url(#${v})`;
  }
  _createPopup(t = null) {
    const {
      data: e
    } = this;
    let n, r;
    t ? (n = {
      str: t.text
    }, r = t.date) : (n = e.contentsObj, r = e.modificationDate), p(this, cr, new t1({
      data: {
        color: e.color,
        titleObj: e.titleObj,
        modificationDate: r,
        contentsObj: n,
        richText: e.richText,
        parentRect: e.rect,
        borderStyle: 0,
        id: `popup_${e.id}`,
        rotation: e.rotation,
        noRotate: !0
      },
      linkService: this.linkService,
      parent: this.parent,
      elements: [this]
    }));
  }
  get hasPopupElement() {
    return !!(o(this, cr) || this.popup || this.data.popupRef);
  }
  get extraPopupElement() {
    return o(this, cr);
  }
  render() {
    Dt("Abstract method `AnnotationElement.render` called");
  }
  _getElementsByName(t, e = null) {
    const n = [];
    if (this._fieldObjects) {
      const r = this._fieldObjects.get(t) || [];
      for (const {
        page: s,
        id: a,
        exportValues: l
      } of r) {
        if (s === -1 || a === e)
          continue;
        const c = typeof l == "string" ? l : null, u = document.querySelector(`[data-element-id="${a}"]`);
        if (u && !Xu.has(u)) {
          dt(`_getElementsByName - element not allowed: ${a}`);
          continue;
        }
        n.push({
          id: a,
          exportValue: c,
          domElement: u
        });
      }
      return n;
    }
    for (const r of document.getElementsByName(t)) {
      const {
        exportValue: s
      } = r, a = r.getAttribute("data-element-id");
      a === e || !Xu.has(r) || n.push({
        id: a,
        exportValue: s,
        domElement: r
      });
    }
    return n;
  }
  show() {
    var t;
    this.container && (this.container.hidden = !1), (t = this.popup) == null || t.maybeShow();
  }
  hide() {
    var t;
    this.container && (this.container.hidden = !0), (t = this.popup) == null || t.forceHide();
  }
  getElementsToTriggerPopup() {
    return this.container;
  }
  addHighlightArea() {
    const t = this.getElementsToTriggerPopup();
    if (Array.isArray(t))
      for (const e of t)
        e.classList.add("highlightArea");
    else
      t.classList.add("highlightArea");
  }
  _editOnDoubleClick() {
    if (!this._isEditable)
      return;
    const {
      annotationEditorType: t,
      data: {
        id: e
      }
    } = this;
    this.container.addEventListener("dblclick", () => {
      var n;
      (n = this.linkService.eventBus) == null || n.dispatch("switchannotationeditormode", {
        source: this,
        mode: t,
        editId: e,
        mustEnterInEditMode: !0
      });
    });
  }
  updateOC(t) {
    if (!this.data.oc || !t)
      return;
    t.isVisible(this.data.oc) ? this.show() : this.hide();
  }
  get width() {
    return this.data.rect[2] - this.data.rect[0];
  }
  get height() {
    return this.data.rect[3] - this.data.rect[1];
  }
  _setBackgroundColor(t) {
    const e = this.data.backgroundColor || null;
    t.style.backgroundColor = e === null ? "transparent" : V.makeHexColor(...e);
  }
};
hu = new WeakMap(), Ud = new WeakMap(), cr = new WeakMap(), jm = new WeakSet(), JS = function(t) {
  const {
    container: {
      style: e
    },
    data: {
      rect: n,
      rotation: r
    },
    parent: {
      viewport: {
        rawDims: {
          pageWidth: s,
          pageHeight: a,
          pageX: l,
          pageY: c
        }
      }
    }
  } = this;
  n == null || n.splice(0, 4, ...t), e.left = `${100 * (t[0] - l) / s}%`, e.top = `${100 * (a - t[3] + c) / a}%`, r === 0 ? (e.width = `${100 * (t[2] - t[0]) / s}%`, e.height = `${100 * (t[3] - t[1]) / a}%`) : this.setRotation(r);
};
let Vt = ww;
class hL extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0
    }), this.editor = t.editor;
  }
  render() {
    return this.container.className = "editorAnnotation", this.container;
  }
  createOrUpdatePopup() {
    const {
      editor: t
    } = this;
    t.hasComment && this._createPopup(t.comment);
  }
  get hasCommentButton() {
    return this.enableComment && this.editor.hasComment;
  }
  get commentButtonPosition() {
    return this.editor.commentButtonPositionInPage;
  }
  get commentText() {
    return this.editor.comment.text;
  }
  set commentText(t) {
    this.editor.comment = t, t || this.removePopup();
  }
  get commentData() {
    return this.editor.getData();
  }
  remove() {
    this.parent.removeAnnotation(this.data.id), this.container.remove(), this.container = null, this.removePopup();
  }
}
var zi, Yl, TM, PM;
class p_ extends Vt {
  constructor(e, n = null) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !!(n != null && n.ignoreBorder),
      createQuadrilaterals: !0
    });
    m(this, zi);
    this.isTooltipOnly = e.data.isTooltipOnly;
  }
  render() {
    const {
      data: e,
      linkService: n
    } = this, r = document.createElement("a");
    r.setAttribute("data-element-id", e.id);
    let s = !1;
    return e.url ? (n.addLinkAttributes(r, e.url, e.newWindow), s = !0) : e.action ? (this._bindNamedAction(r, e.action, e.overlaidText), s = !0) : e.attachment ? (y(this, zi, TM).call(this, r, e.attachmentId, e.attachment, e.overlaidText, e.attachmentDest), s = !0) : e.setOCGState ? (y(this, zi, PM).call(this, r, e.setOCGState, e.overlaidText), s = !0) : e.dest ? (this._bindLink(r, e.dest, e.overlaidText), s = !0) : (e.actions && (e.actions.has("Action") || e.actions.has("Mouse Up") || e.actions.has("Mouse Down")) && this.enableScripting && this.hasJSActions && (this._bindJSAction(r, e), s = !0), e.resetForm ? (this._bindResetFormAction(r, e.resetForm), s = !0) : this.isTooltipOnly && !s && (this._bindLink(r, ""), s = !0)), this.container.classList.add("linkAnnotation"), s && (this.contentElement = r, this.container.append(r)), this.container;
  }
  _bindLink(e, n, r = "") {
    e.href = this.linkService.getDestinationHash(n), e.onclick = () => (n && this.linkService.goToDestination(n), !1), (n || n === "") && y(this, zi, Yl).call(this), r && (e.title = r);
  }
  _bindNamedAction(e, n, r = "") {
    e.href = this.linkService.getAnchorUrl(""), e.onclick = () => (this.linkService.executeNamedAction(n), !1), r && (e.title = r), y(this, zi, Yl).call(this);
  }
  _bindJSAction(e, {
    actions: n,
    id: r,
    overlaidText: s
  }) {
    e.href = this.linkService.getAnchorUrl("");
    const a = /* @__PURE__ */ new Map([["Action", "onclick"], ["Mouse Up", "onmouseup"], ["Mouse Down", "onmousedown"]]);
    for (const l of n.keys()) {
      const c = a.get(l);
      c && (e[c] = () => {
        var u;
        return (u = this.linkService.eventBus) == null || u.dispatch("dispatcheventinsandbox", {
          source: this,
          detail: {
            id: r,
            name: l
          }
        }), !1;
      });
    }
    s && (e.title = s), e.onclick || (e.onclick = () => !1), y(this, zi, Yl).call(this);
  }
  _bindResetFormAction(e, n) {
    const r = e.onclick;
    if (r || (e.href = this.linkService.getAnchorUrl("")), y(this, zi, Yl).call(this), !this._fieldObjects) {
      dt('_bindResetFormAction - "resetForm" action not supported, ensure that the `fieldObjects` parameter is provided.'), r || (e.onclick = () => !1);
      return;
    }
    e.onclick = () => {
      var d;
      r == null || r();
      const {
        fields: s,
        refs: a,
        include: l
      } = n, c = [];
      if (s.length !== 0 || a.length !== 0) {
        const f = new Set(a);
        for (const v of s) {
          const b = this._fieldObjects.get(v) || [];
          for (const {
            id: E
          } of b)
            f.add(E);
        }
        const g = /* @__PURE__ */ new Map();
        for (const v of this._fieldObjects.values())
          for (const {
            id: b,
            kidIds: E
          } of v)
            E && g.set(b, E);
        for (const v of f)
          for (const b of g.get(v) || [])
            f.add(b);
        for (const v of this._fieldObjects.values())
          for (const b of v)
            f.has(b.id) === l && c.push(b);
      } else
        for (const f of this._fieldObjects.values())
          c.push(...f);
      const u = this.annotationStorage, h = [];
      for (const f of c) {
        const {
          id: g
        } = f;
        switch (h.push(g), f.type) {
          case "text": {
            const b = f.defaultValue || "";
            u.setValue(g, {
              value: b
            });
            break;
          }
          case "checkbox":
          case "radiobutton": {
            const b = f.defaultValue === f.exportValues;
            u.setValue(g, {
              value: b
            });
            break;
          }
          case "combobox":
          case "listbox": {
            const b = f.defaultValue || "";
            u.setValue(g, {
              value: b
            });
            break;
          }
          default:
            continue;
        }
        const v = document.querySelector(`[data-element-id="${g}"]`);
        if (v) {
          if (!Xu.has(v)) {
            dt(`_bindResetFormAction - element not allowed: ${g}`);
            continue;
          }
        } else continue;
        v.dispatchEvent(new Event("resetform"));
      }
      return this.enableScripting && ((d = this.linkService.eventBus) == null || d.dispatch("dispatcheventinsandbox", {
        source: this,
        detail: {
          id: "app",
          ids: h,
          name: "ResetForm"
        }
      })), !1;
    };
  }
}
zi = new WeakSet(), Yl = function() {
  this.container.setAttribute("data-internal-link", "");
}, TM = function(e, n, r, s = "", a = null) {
  e.href = this.linkService.getAnchorUrl(""), r.description ? e.title = r.description : s && (e.title = s);
  const l = async () => {
    var u;
    const c = await this.linkService.getAttachmentContent(n);
    c && ((u = this.downloadManager) == null || u.openOrDownloadData(c, r.filename, a));
  };
  e.onclick = () => (l(), !1), y(this, zi, Yl).call(this);
}, PM = function(e, n, r = "") {
  e.href = this.linkService.getAnchorUrl(""), e.onclick = () => (this.linkService.executeSetOCGState(n), !1), r && (e.title = r), y(this, zi, Yl).call(this);
};
class dL extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0
    });
  }
  render() {
    this.container.classList.add("textAnnotation");
    const t = document.createElement("img");
    return t.src = this.imageResourcesPath + "annotation-" + this.data.name.toLowerCase() + ".svg", t.setAttribute("data-l10n-id", "pdfjs-text-annotation-type"), t.setAttribute("data-l10n-args", JSON.stringify({
      type: this.data.name
    })), !this.data.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.append(t), this.container;
  }
}
class Zu extends Vt {
  render() {
    return this.container;
  }
  _getKeyModifier(t) {
    return zt.platform.isMac ? t.metaKey : t.ctrlKey;
  }
  _setEventListener(t, e, n, r, s) {
    n.includes("mouse") ? t.addEventListener(n, (a) => {
      var l;
      (l = this.linkService.eventBus) == null || l.dispatch("dispatcheventinsandbox", {
        source: this,
        detail: {
          id: this.data.id,
          name: r,
          value: s(a),
          shift: a.shiftKey,
          modifier: this._getKeyModifier(a)
        }
      });
    }) : t.addEventListener(n, (a) => {
      var l;
      if (n === "blur") {
        if (!e.focused || !a.relatedTarget)
          return;
        e.focused = !1;
      } else if (n === "focus") {
        if (e.focused)
          return;
        e.focused = !0;
      }
      s && ((l = this.linkService.eventBus) == null || l.dispatch("dispatcheventinsandbox", {
        source: this,
        detail: {
          id: this.data.id,
          name: r,
          value: s(a)
        }
      }));
    });
  }
  _setEventListeners(t, e, n, r) {
    const {
      actions: s
    } = this.data;
    for (const [a, l] of n)
      (l === "Action" || s != null && s.has(l)) && ((l === "Focus" || l === "Blur") && (e || (e = {
        focused: !1
      })), this._setEventListener(t, e, a, l, r), l === "Focus" && !(s != null && s.has("Blur")) ? this._setEventListener(t, e, "blur", "Blur", null) : l === "Blur" && !(s != null && s.has("Focus")) && this._setEventListener(t, e, "focus", "Focus", null));
  }
  _setTextStyle(t) {
    const e = ["left", "center", "right"], {
      fontColor: n
    } = this.data.defaultAppearanceData, r = this.data.defaultAppearanceData.fontSize || cL, s = t.style;
    let a;
    const l = 2, c = (u) => Math.round(10 * u) / 10;
    if (this.data.multiLine) {
      const u = Math.abs(this.data.rect[3] - this.data.rect[1] - l), h = Math.round(u / /* inlined export .LINE_FACTOR */
      (1.35 * r)) || 1, d = u / h;
      a = Math.min(r, c(d / /* inlined export .LINE_FACTOR */
      1.35));
    } else {
      const u = Math.abs(this.data.rect[3] - this.data.rect[1] - l);
      a = Math.min(r, c(u / /* inlined export .LINE_FACTOR */
      1.35));
    }
    s.fontSize = `calc(${a}px * var(--total-scale-factor))`, s.color = V.makeHexColor(...n), this.data.textAlignment !== null && !this.data.comb && (s.textAlign = e[this.data.textAlignment]);
  }
  _setRequired(t, e) {
    e ? t.setAttribute("required", !0) : t.removeAttribute("required"), t.setAttribute("aria-required", e);
  }
}
class fL extends Zu {
  constructor(t) {
    const e = t.renderForms || t.data.hasOwnCanvas || !t.data.hasAppearance && !!t.data.fieldValue;
    super(t, {
      isRenderable: e
    });
  }
  setPropertyOnSiblings(t, e, n, r) {
    const s = this.annotationStorage;
    for (const a of this._getElementsByName(t.name, t.id))
      a.domElement && (a.domElement[e] = n), s.setValue(a.id, {
        [r]: n
      });
  }
  render() {
    var r, s;
    const t = this.annotationStorage, e = this.data.id;
    this.container.classList.add("textWidgetAnnotation");
    let n = null;
    if (this.renderForms) {
      const a = t.getValue(e, {
        value: this.data.fieldValue
      });
      let l = a.value || "";
      const c = t.getValue(e, {
        charLimit: this.data.maxLen
      }).charLimit;
      c && l.length > c && (l = l.slice(0, c));
      let u = a.formattedValue || ((r = this.data.textContent) == null ? void 0 : r.join(`
`)) || null;
      u && this.data.comb && (u = u.replaceAll(/\s+/g, ""));
      const h = {
        userValue: l,
        formattedValue: u,
        lastCommittedValue: null,
        commitKey: 1,
        focused: !1
      };
      this.data.multiLine ? (n = document.createElement("textarea"), n.textContent = u ?? l, this.data.doNotScroll && (n.style.overflowY = "hidden")) : (n = document.createElement("input"), n.type = this.data.password ? "password" : "text", n.setAttribute("value", u ?? l), this.data.doNotScroll && (n.style.overflowX = "hidden")), this.data.hasOwnCanvas && (this.container.classList.add("hasOwnCanvas"), t.has(e) && this.container.classList.add("sandboxModified")), Xu.add(n), this.contentElement = n, n.setAttribute("data-element-id", e), n.disabled = this.data.readOnly, n.name = this.data.fieldName, n.tabIndex = 0;
      const {
        datetimeFormat: d,
        datetimeType: f,
        timeStep: g
      } = this.data, v = !!f && this.enableScripting;
      d && (n.title = d), this._setRequired(n, this.data.required), c && (n.maxLength = c), n.addEventListener("input", (E) => {
        t.setValue(e, {
          value: E.target.value
        }), this.setPropertyOnSiblings(n, "value", E.target.value, "value"), h.formattedValue = null;
      }), n.addEventListener("resetform", (E) => {
        const w = this.data.defaultFieldValue ?? "";
        n.value = h.userValue = w, h.formattedValue = null;
      });
      let b = (E) => {
        const {
          formattedValue: w
        } = h;
        w != null && (E.target.value = w), E.target.scrollLeft = 0;
      };
      if (this.enableScripting && this.hasJSActions) {
        n.addEventListener("focus", (w) => {
          var S;
          if (h.focused)
            return;
          const {
            target: A
          } = w;
          if (v && (A.type = f, g && (A.step = g)), h.userValue) {
            const x = h.userValue;
            if (v)
              if (f === "time") {
                const T = new Date(x), k = [T.getHours(), T.getMinutes(), T.getSeconds()];
                A.value = k.map((P) => P.toString().padStart(2, "0")).join(":");
              } else
                A.value = new Date(x - uL).toISOString().split(f === "date" ? "T" : ".", 1)[0];
            else
              A.value = x;
          }
          h.lastCommittedValue = A.value, h.commitKey = 1, (S = this.data.actions) != null && S.has("Focus") || (h.focused = !0);
        }), n.addEventListener("updatefromsandbox", (w) => {
          this.container.classList.add("sandboxModified");
          const A = {
            value(S) {
              h.userValue = S.detail.value ?? "", v || t.setValue(e, {
                value: h.userValue.toString()
              }), S.target.value = h.userValue;
            },
            formattedValue(S) {
              const {
                formattedValue: x
              } = S.detail;
              h.formattedValue = x, x != null && S.target !== document.activeElement && (S.target.value = x);
              const T = {
                formattedValue: x
              };
              v && (T.value = x), t.setValue(e, T);
            },
            selRange(S) {
              S.target.setSelectionRange(...S.detail.selRange);
            },
            charLimit: (S) => {
              var P;
              const {
                charLimit: x
              } = S.detail, {
                target: T
              } = S;
              if (x === 0) {
                T.removeAttribute("maxLength");
                return;
              }
              T.setAttribute("maxLength", x);
              let k = h.userValue;
              !k || k.length <= x || (k = k.slice(0, x), T.value = h.userValue = k, t.setValue(e, {
                value: k
              }), (P = this.linkService.eventBus) == null || P.dispatch("dispatcheventinsandbox", {
                source: this,
                detail: {
                  id: e,
                  name: "Keystroke",
                  value: k,
                  willCommit: !0,
                  commitKey: 1,
                  selStart: T.selectionStart,
                  selEnd: T.selectionEnd
                }
              }));
            }
          };
          this._dispatchEventFromSandbox(A, w);
        }), n.addEventListener("keydown", (w) => {
          var x;
          h.commitKey = 1;
          let A = -1;
          if (w.key === "Escape" ? A = 0 : w.key === "Enter" && !this.data.multiLine ? A = 2 : w.key === "Tab" && (h.commitKey = 3), A === -1)
            return;
          const {
            value: S
          } = w.target;
          h.lastCommittedValue !== S && (h.lastCommittedValue = S, h.userValue = S, (x = this.linkService.eventBus) == null || x.dispatch("dispatcheventinsandbox", {
            source: this,
            detail: {
              id: e,
              name: "Keystroke",
              value: S,
              willCommit: !0,
              commitKey: A,
              selStart: w.target.selectionStart,
              selEnd: w.target.selectionEnd
            }
          }));
        });
        const E = b;
        b = null, n.addEventListener("blur", (w) => {
          var x, T;
          if (!h.focused || !w.relatedTarget)
            return;
          (x = this.data.actions) != null && x.has("Blur") || (h.focused = !1);
          const {
            target: A
          } = w;
          let {
            value: S
          } = A;
          if (v) {
            if (S && f === "time") {
              const k = S.split(":").map((P) => parseInt(P, 10));
              S = new Date(2e3, 0, 1, k[0], k[1], k[2] || 0).valueOf(), A.step = "";
            } else
              S.includes("T") || (S = `${S}T00:00`), S = new Date(S).valueOf();
            A.type = "text";
          }
          h.userValue = S, h.lastCommittedValue !== S && ((T = this.linkService.eventBus) == null || T.dispatch("dispatcheventinsandbox", {
            source: this,
            detail: {
              id: e,
              name: "Keystroke",
              value: S,
              willCommit: !0,
              commitKey: h.commitKey,
              selStart: w.target.selectionStart,
              selEnd: w.target.selectionEnd
            }
          })), E(w);
        }), (s = this.data.actions) != null && s.has("Keystroke") && n.addEventListener("beforeinput", (w) => {
          var C;
          h.lastCommittedValue = null;
          const {
            data: A,
            target: S
          } = w, {
            value: x,
            selectionStart: T,
            selectionEnd: k
          } = S;
          let P = T, _ = k;
          switch (w.inputType) {
            case "deleteWordBackward": {
              const M = /\w/;
              for (; P > 0 && !M.test(x[P - 1]); )
                P--;
              for (; P > 0 && M.test(x[P - 1]); )
                P--;
              break;
            }
            case "deleteWordForward": {
              const M = x.substring(T).match(/^\W*\w*/);
              M && (_ += M[0].length);
              break;
            }
            case "deleteContentBackward":
              T === k && (P -= 1);
              break;
            case "deleteContentForward":
              T === k && (_ += 1);
              break;
          }
          w.preventDefault(), (C = this.linkService.eventBus) == null || C.dispatch("dispatcheventinsandbox", {
            source: this,
            detail: {
              id: e,
              name: "Keystroke",
              value: x,
              change: A || "",
              willCommit: !1,
              selStart: P,
              selEnd: _
            }
          });
        }), this._setEventListeners(n, h, [["focus", "Focus"], ["blur", "Blur"], ["mousedown", "Mouse Down"], ["mouseenter", "Mouse Enter"], ["mouseleave", "Mouse Exit"], ["mouseup", "Mouse Up"]], (w) => w.target.value);
      }
      if (b && n.addEventListener("blur", b), this.data.comb) {
        const w = (this.data.rect[2] - this.data.rect[0]) / c;
        n.classList.add("comb"), n.style.setProperty("--comb-width", `calc(${w}px * var(--total-scale-factor))`);
        const A = this.data.textAlignment;
        if (A === 1 || A === 2) {
          const S = () => {
            const x = c - n.value.length;
            n.style.setProperty("--comb-offset", `${A === 1 ? x >> 1 : x}`);
          };
          S();
          for (const x of ["input", "blur", "resetform", "updatefromsandbox"])
            n.addEventListener(x, S);
        }
      }
    } else
      n = document.createElement("div"), n.textContent = this.data.fieldValue, n.style.verticalAlign = "middle", n.style.display = "table-cell", this.data.hasOwnCanvas && (n.hidden = !0);
    return this._setTextStyle(n), this._setBackgroundColor(n), this._setDefaultPropertiesFromJS(n), this.container.append(n), this.container;
  }
}
class pL extends Zu {
  constructor(t) {
    super(t, {
      isRenderable: !!t.data.hasOwnCanvas
    });
  }
}
class gL extends Zu {
  constructor(t) {
    super(t, {
      isRenderable: t.renderForms
    });
  }
  render() {
    const t = this.annotationStorage, e = this.data, n = e.id;
    let r = t.getValue(n, {
      value: e.exportValue === e.fieldValue
    }).value;
    typeof r == "string" && (r = r !== "Off", t.setValue(n, {
      value: r
    })), this.container.classList.add("buttonWidgetAnnotation", "checkBox");
    const s = document.createElement("input");
    return Xu.add(s), s.setAttribute("data-element-id", n), s.disabled = e.readOnly, this._setRequired(s, this.data.required), s.type = "checkbox", s.name = e.fieldName, r && s.setAttribute("checked", !0), s.setAttribute("exportValue", e.exportValue), s.tabIndex = 0, s.addEventListener("change", (a) => {
      const {
        name: l,
        checked: c
      } = a.target;
      for (const u of this._getElementsByName(l, n)) {
        const h = c && u.exportValue === e.exportValue;
        u.domElement && (u.domElement.checked = h), t.setValue(u.id, {
          value: h
        });
      }
      t.setValue(n, {
        value: c
      });
    }), s.addEventListener("resetform", (a) => {
      const l = e.defaultFieldValue || "Off";
      a.target.checked = l === e.exportValue;
    }), this.enableScripting && this.hasJSActions && (s.addEventListener("updatefromsandbox", (a) => {
      const l = {
        value(c) {
          c.target.checked = c.detail.value !== "Off", t.setValue(n, {
            value: c.target.checked
          });
        }
      };
      this._dispatchEventFromSandbox(l, a);
    }), this._setEventListeners(s, null, [["change", "Validate"], ["change", "Action"], ["focus", "Focus"], ["blur", "Blur"], ["mousedown", "Mouse Down"], ["mouseenter", "Mouse Enter"], ["mouseleave", "Mouse Exit"], ["mouseup", "Mouse Up"]], (a) => a.target.checked)), this._setDefaultPropertiesFromJS(s), this.container.append(s), this.container;
  }
}
class mL extends Zu {
  constructor(t) {
    super(t, {
      isRenderable: t.renderForms
    });
  }
  render() {
    this.container.classList.add("buttonWidgetAnnotation", "radioButton");
    const t = this.annotationStorage, e = this.data, n = e.id;
    let r = t.getValue(n, {
      value: e.buttonValue !== null && e.fieldValue === e.buttonValue
    }).value;
    if (typeof r == "string" && (r = r !== e.buttonValue, t.setValue(n, {
      value: r
    })), r)
      for (const a of this._getElementsByName(e.fieldName, n))
        t.setValue(a.id, {
          value: !1
        });
    const s = document.createElement("input");
    if (Xu.add(s), s.setAttribute("data-element-id", n), s.disabled = e.readOnly, this._setRequired(s, this.data.required), s.type = "radio", s.name = e.fieldName, r && s.setAttribute("checked", !0), s.tabIndex = 0, s.addEventListener("change", (a) => {
      const {
        name: l,
        checked: c
      } = a.target;
      for (const u of this._getElementsByName(l, n))
        t.setValue(u.id, {
          value: !1
        });
      t.setValue(n, {
        value: c
      });
    }), s.addEventListener("resetform", (a) => {
      const l = e.defaultFieldValue;
      a.target.checked = l != null && l === e.buttonValue;
    }), this.enableScripting && this.hasJSActions) {
      const a = e.buttonValue;
      s.addEventListener("updatefromsandbox", (l) => {
        const c = {
          value: (u) => {
            const h = a === u.detail.value;
            for (const d of this._getElementsByName(u.target.name)) {
              const f = h && d.id === n;
              d.domElement && (d.domElement.checked = f), t.setValue(d.id, {
                value: f
              });
            }
          }
        };
        this._dispatchEventFromSandbox(c, l);
      }), this._setEventListeners(s, null, [["change", "Validate"], ["change", "Action"], ["focus", "Focus"], ["blur", "Blur"], ["mousedown", "Mouse Down"], ["mouseenter", "Mouse Enter"], ["mouseleave", "Mouse Exit"], ["mouseup", "Mouse Up"]], (l) => l.target.checked);
    }
    return this._setDefaultPropertiesFromJS(s), this.container.append(s), this.container;
  }
}
class yL extends p_ {
  constructor(t) {
    super(t, {
      ignoreBorder: t.data.hasAppearance
    });
  }
  render() {
    const t = super.render();
    t.classList.add("buttonWidgetAnnotation", "pushButton");
    const e = t.lastChild;
    return this.enableScripting && this.hasJSActions && e && (this._setDefaultPropertiesFromJS(e), e.addEventListener("updatefromsandbox", (n) => {
      this._dispatchEventFromSandbox({}, n);
    })), t;
  }
}
class vL extends Zu {
  constructor(t) {
    super(t, {
      isRenderable: t.renderForms
    });
  }
  render() {
    this.container.classList.add("choiceWidgetAnnotation");
    const t = this.annotationStorage, e = this.data.id, n = t.getValue(e, {
      value: this.data.fieldValue
    }), r = document.createElement("select");
    Xu.add(r), r.setAttribute("data-element-id", e), r.disabled = this.data.readOnly, this._setRequired(r, this.data.required), r.name = this.data.fieldName, r.tabIndex = 0;
    let s = this.data.combo && this.data.options.length > 0;
    this.data.combo || (r.size = this.data.options.length, this.data.multiSelect && (r.multiple = !0)), r.addEventListener("resetform", (d) => {
      const f = this.data.defaultFieldValue;
      for (const g of r.options)
        g.selected = g.value === f;
    });
    const a = (d, f) => {
      const g = f.replaceAll(" ", " ");
      d.textContent = g, g !== f && d.setAttribute("display-value", f);
    };
    for (const d of this.data.options) {
      const f = document.createElement("option");
      a(f, d.displayValue), f.value = d.exportValue, n.value.includes(d.exportValue) && (f.setAttribute("selected", !0), s = !1), r.append(f);
    }
    let l = null;
    if (s) {
      const d = document.createElement("option");
      d.value = " ", d.setAttribute("hidden", !0), d.setAttribute("selected", !0), r.prepend(d), l = () => {
        d.remove(), r.removeEventListener("input", l), l = null;
      }, r.addEventListener("input", l);
    }
    const c = (d) => {
      const f = d ? "value" : "textContent", {
        options: g,
        multiple: v
      } = r;
      return v ? Array.prototype.filter.call(g, (b) => b.selected).map((b) => b[f]) : g.selectedIndex === -1 ? null : g[g.selectedIndex][f];
    };
    let u = c(!1);
    const h = (d) => {
      const f = d.target.options;
      return Array.prototype.map.call(f, (g) => ({
        displayValue: g.getAttribute("display-value") || g.textContent,
        exportValue: g.value
      }));
    };
    return this.enableScripting && this.hasJSActions ? (r.addEventListener("updatefromsandbox", (d) => {
      const f = {
        value(g) {
          l == null || l();
          const v = g.detail.value, b = new Set(Array.isArray(v) ? v : [v]);
          for (const E of r.options)
            E.selected = b.has(E.value);
          t.setValue(e, {
            value: c(!0)
          }), u = c(!1);
        },
        multipleSelection(g) {
          r.multiple = !0;
        },
        remove(g) {
          const v = r.options, b = g.detail.remove;
          v[b].selected = !1, r.remove(b), v.length > 0 && Array.prototype.findIndex.call(v, (w) => w.selected) === -1 && (v[0].selected = !0), t.setValue(e, {
            value: c(!0),
            items: h(g)
          }), u = c(!1);
        },
        clear(g) {
          for (; r.length !== 0; )
            r.remove(0);
          t.setValue(e, {
            value: null,
            items: []
          }), u = c(!1);
        },
        insert(g) {
          const {
            index: v,
            displayValue: b,
            exportValue: E
          } = g.detail.insert, w = r.children[v], A = document.createElement("option");
          a(A, b), A.value = E, w ? w.before(A) : r.append(A), t.setValue(e, {
            value: c(!0),
            items: h(g)
          }), u = c(!1);
        },
        items(g) {
          const {
            items: v
          } = g.detail;
          for (; r.length !== 0; )
            r.remove(0);
          for (const b of v) {
            const {
              displayValue: E,
              exportValue: w
            } = b, A = document.createElement("option");
            a(A, E), A.value = w, r.append(A);
          }
          r.options.length > 0 && (r.options[0].selected = !0), t.setValue(e, {
            value: c(!0),
            items: h(g)
          }), u = c(!1);
        },
        indices(g) {
          const v = new Set(g.detail.indices);
          for (const b of g.target.options)
            b.selected = v.has(b.index);
          t.setValue(e, {
            value: c(!0)
          }), u = c(!1);
        },
        editable(g) {
          g.target.disabled = !g.detail.editable;
        }
      };
      this._dispatchEventFromSandbox(f, d);
    }), r.addEventListener("input", (d) => {
      var v;
      const f = c(!0), g = c(!1);
      t.setValue(e, {
        value: f
      }), d.preventDefault(), (v = this.linkService.eventBus) == null || v.dispatch("dispatcheventinsandbox", {
        source: this,
        detail: {
          id: e,
          name: "Keystroke",
          value: u,
          change: g,
          changeEx: f,
          willCommit: !1,
          commitKey: 1,
          keyDown: !1
        }
      });
    }), this._setEventListeners(r, null, [["focus", "Focus"], ["blur", "Blur"], ["mousedown", "Mouse Down"], ["mouseenter", "Mouse Enter"], ["mouseleave", "Mouse Exit"], ["mouseup", "Mouse Up"], ["input", "Action"], ["input", "Validate"]], (d) => d.target.value)) : r.addEventListener("input", function(d) {
      t.setValue(e, {
        value: c(!0)
      });
    }), this.data.combo && this._setTextStyle(r), this._setBackgroundColor(r), this._setDefaultPropertiesFromJS(r), this.container.append(r), this.container;
  }
}
var Um, e1;
class t1 extends Vt {
  constructor(e) {
    const {
      data: n,
      elements: r,
      parent: s
    } = e, a = !!s._commentManager;
    super(e, {
      isRenderable: !a && Vt._hasPopupData(n)
    });
    m(this, Um);
    if (this.elements = r, a && Vt._hasPopupData(n)) {
      const l = this.popup = y(this, Um, e1).call(this);
      for (const c of r)
        c.popup = l;
    } else
      this.popup = null;
  }
  render() {
    const {
      container: e
    } = this;
    e.classList.add("popupAnnotation"), e.role = "comment";
    const n = this.popup = y(this, Um, e1).call(this), r = [];
    for (const s of this.elements)
      s.popup = n, s.container.ariaHasPopup = "dialog", r.push(s.data.id), s.addHighlightArea();
    return this.container.setAttribute("aria-controls", r.map((s) => `${yh}${s}`).join(",")), this.container;
  }
}
Um = new WeakSet(), e1 = function() {
  return new wL({
    container: this.container,
    color: this.data.color,
    titleObj: this.data.titleObj,
    modificationDate: this.data.modificationDate || this.data.creationDate,
    contentsObj: this.data.contentsObj,
    richText: this.data.richText,
    rect: this.data.rect,
    parentRect: this.data.parentRect || null,
    parent: this.parent,
    elements: this.elements,
    open: this.data.open,
    commentManager: this.parent._commentManager
  });
};
var xi, Za, Aw, bw, Hd, $d, Te, Cs, Ja, du, Vd, Wd, ks, Ci, Mo, Io, Pe, Do, tl, Hm, Oo, Gd, fu, el, tn, nl, Et, Nv, n1, i1, r1, Bv, s1, MM, IM, DM, OM, zv, jv, o1;
class wL {
  constructor({
    container: t,
    color: e,
    elements: n,
    titleObj: r,
    modificationDate: s,
    contentsObj: a,
    richText: l,
    parent: c,
    rect: u,
    parentRect: h,
    open: d,
    commentManager: f = null
  }) {
    m(this, Et);
    m(this, xi, null);
    m(this, Za, y(this, Et, DM).bind(this));
    m(this, Aw, y(this, Et, o1).bind(this));
    m(this, bw, y(this, Et, jv).bind(this));
    m(this, Hd, y(this, Et, zv).bind(this));
    m(this, $d, null);
    m(this, Te, null);
    m(this, Cs, null);
    m(this, Ja, null);
    m(this, du, null);
    m(this, Vd, null);
    m(this, Wd, null);
    m(this, ks, !1);
    m(this, Ci, null);
    m(this, Mo, null);
    m(this, Io, null);
    m(this, Pe, null);
    m(this, Do, null);
    m(this, tl, null);
    m(this, Hm, null);
    m(this, Oo, null);
    m(this, Gd, null);
    m(this, fu, null);
    m(this, el, !1);
    m(this, tn, null);
    m(this, nl, null);
    p(this, Te, t), p(this, Gd, r), p(this, Cs, a), p(this, Oo, l), p(this, Vd, c), p(this, $d, e), p(this, Hm, u), p(this, Wd, h), p(this, du, n), p(this, xi, f), p(this, tn, n[0]), p(this, Ja, B0.toDateObject(s)), this.trigger = n.flatMap((g) => g.getElementsToTriggerPopup()), f || (y(this, Et, Nv).call(this), o(this, Te).hidden = !0, d && y(this, Et, zv).call(this));
  }
  renderCommentButton() {
    if (o(this, Pe)) {
      o(this, Pe).parentNode || o(this, tn).container.after(o(this, Pe));
      return;
    }
    if (o(this, Do) || y(this, Et, n1).call(this), !o(this, Do))
      return;
    const {
      signal: t
    } = p(this, Mo, new AbortController()), e = o(this, tn).hasOwnCommentButton, n = () => {
      o(this, xi).toggleCommentPopup(this, !0, void 0, !e);
    }, r = () => {
      o(this, xi).toggleCommentPopup(this, !1, !0, !e);
    }, s = () => {
      o(this, xi).toggleCommentPopup(this, !1, !1);
    };
    if (e) {
      p(this, Pe, o(this, tn).container);
      for (const a of this.trigger)
        a.ariaHasPopup = "dialog", a.ariaControls = "commentPopup", a.addEventListener("keydown", o(this, Za), {
          signal: t
        }), a.addEventListener("click", n, {
          signal: t
        }), a.addEventListener("pointerenter", r, {
          signal: t
        }), a.addEventListener("pointerleave", s, {
          signal: t
        }), a.classList.add("popupTriggerArea");
    } else {
      const a = p(this, Pe, document.createElement("button"));
      a.className = "annotationCommentButton";
      const l = o(this, tn).container;
      a.style.zIndex = parseInt(l.style.zIndex, 10) + 1, a.tabIndex = 0, a.ariaHasPopup = "dialog", a.ariaControls = "commentPopup", a.setAttribute("data-l10n-id", "pdfjs-show-comment-button"), y(this, Et, r1).call(this), y(this, Et, i1).call(this), a.addEventListener("keydown", o(this, Za), {
        signal: t
      }), a.addEventListener("click", n, {
        signal: t
      }), a.addEventListener("pointerenter", r, {
        signal: t
      }), a.addEventListener("pointerleave", s, {
        signal: t
      }), l.after(a);
    }
  }
  get commentButtonColor() {
    const {
      color: t,
      opacity: e
    } = o(this, tn).commentData;
    return t ? o(this, Vd)._commentManager.makeCommentColor(t, e) : null;
  }
  focusCommentButton() {
    setTimeout(() => {
      var t;
      (t = o(this, Pe)) == null || t.focus();
    }, 0);
  }
  getData() {
    const {
      richText: t,
      color: e,
      opacity: n,
      creationDate: r,
      modificationDate: s
    } = o(this, tn).commentData;
    return {
      contentsObj: {
        str: this.comment
      },
      richText: t,
      color: e,
      opacity: n,
      creationDate: r,
      modificationDate: s
    };
  }
  get elementBeforePopup() {
    return o(this, Pe);
  }
  get comment() {
    return o(this, nl) || p(this, nl, o(this, tn).commentText), o(this, nl);
  }
  set comment(t) {
    t !== this.comment && (o(this, tn).commentText = p(this, nl, t));
  }
  focus() {
    var t;
    (t = o(this, tn).container) == null || t.focus();
  }
  get parentBoundingClientRect() {
    return o(this, tn).layer.getBoundingClientRect();
  }
  setCommentButtonStates({
    selected: t,
    hasPopup: e
  }) {
    o(this, Pe) && (o(this, Pe).classList.toggle("selected", t), o(this, Pe).ariaExpanded = e);
  }
  setSelectedCommentButton(t) {
    o(this, Pe).classList.toggle("selected", t);
  }
  get commentPopupPosition() {
    if (o(this, tl))
      return o(this, tl);
    const {
      x: t,
      y: e,
      height: n
    } = o(this, Pe).getBoundingClientRect(), {
      x: r,
      y: s,
      width: a,
      height: l
    } = o(this, tn).layer.getBoundingClientRect();
    return [(t - r) / a, (e + n - s) / l];
  }
  set commentPopupPosition(t) {
    p(this, tl, t);
  }
  hasDefaultPopupPosition() {
    return o(this, tl) === null;
  }
  get commentButtonPosition() {
    return o(this, Do);
  }
  get commentButtonWidth() {
    return o(this, Pe).getBoundingClientRect().width / this.parentBoundingClientRect.width;
  }
  editComment(t) {
    const [e, n] = o(this, tl) || this.commentButtonPosition.map((u) => u / 100), r = this.parentBoundingClientRect, {
      x: s,
      y: a,
      width: l,
      height: c
    } = r;
    o(this, xi).showDialog(null, this, s + e * l, a + n * c, {
      ...t,
      parentDimensions: r
    });
  }
  render() {
    var n, r;
    if (o(this, Ci))
      return;
    const t = p(this, Ci, document.createElement("div"));
    if (t.className = "popup", o(this, $d)) {
      const s = t.style.outlineColor = V.makeHexColor(...o(this, $d));
      t.style.backgroundColor = `color-mix(in srgb, ${s} 30%, white)`;
    }
    const e = document.createElement("span");
    if (e.className = "header", (n = o(this, Gd)) != null && n.str) {
      const s = document.createElement("span");
      s.className = "title", e.append(s), {
        dir: s.dir,
        str: s.textContent
      } = o(this, Gd);
    }
    if (t.append(e), o(this, Ja)) {
      const s = document.createElement("time");
      s.className = "popupDate", s.setAttribute("data-l10n-id", "pdfjs-annotation-date-time-string"), s.setAttribute("data-l10n-args", JSON.stringify({
        dateObj: o(this, Ja).valueOf()
      })), s.dateTime = o(this, Ja).toISOString(), e.append(s);
    }
    YT({
      html: o(this, Et, Bv) || o(this, Cs).str,
      dir: (r = o(this, Cs)) == null ? void 0 : r.dir,
      className: "popupContent"
    }, t), o(this, Te).append(t);
  }
  updateEdited({
    rect: t,
    popup: e,
    deleted: n
  }) {
    var r;
    if (o(this, xi)) {
      n ? (this.remove(), p(this, nl, null)) : e && (e.deleted ? this.remove() : (y(this, Et, r1).call(this), p(this, nl, e.text))), t && (p(this, Do, null), y(this, Et, n1).call(this), y(this, Et, i1).call(this));
      return;
    }
    if (n || e != null && e.deleted) {
      this.remove();
      return;
    }
    y(this, Et, Nv).call(this), o(this, fu) || p(this, fu, {
      contentsObj: o(this, Cs),
      richText: o(this, Oo)
    }), t && p(this, Io, null), e && e.text && (p(this, Oo, y(this, Et, IM).call(this, e.text)), p(this, Ja, B0.toDateObject(e.date)), p(this, Cs, null)), (r = o(this, Ci)) == null || r.remove(), p(this, Ci, null);
  }
  resetEdited() {
    var t;
    o(this, fu) && ({
      contentsObj: Nt(this, Cs)._,
      richText: Nt(this, Oo)._
    } = o(this, fu), p(this, fu, null), (t = o(this, Ci)) == null || t.remove(), p(this, Ci, null), p(this, Io, null));
  }
  remove() {
    var t, e, n;
    if ((t = o(this, Mo)) == null || t.abort(), p(this, Mo, null), (e = o(this, Ci)) == null || e.remove(), p(this, Ci, null), p(this, el, !1), p(this, ks, !1), (n = o(this, Pe)) == null || n.remove(), p(this, Pe, null), this.trigger)
      for (const r of this.trigger)
        r.classList.remove("popupTriggerArea");
  }
  forceHide() {
    p(this, el, this.isVisible), o(this, el) && (o(this, Te).hidden = !0);
  }
  maybeShow() {
    o(this, xi) || (y(this, Et, Nv).call(this), o(this, el) && (o(this, Ci) || y(this, Et, jv).call(this), p(this, el, !1), o(this, Te).hidden = !1));
  }
  get isVisible() {
    return !o(this, xi) && o(this, Te).hidden === !1;
  }
}
xi = new WeakMap(), Za = new WeakMap(), Aw = new WeakMap(), bw = new WeakMap(), Hd = new WeakMap(), $d = new WeakMap(), Te = new WeakMap(), Cs = new WeakMap(), Ja = new WeakMap(), du = new WeakMap(), Vd = new WeakMap(), Wd = new WeakMap(), ks = new WeakMap(), Ci = new WeakMap(), Mo = new WeakMap(), Io = new WeakMap(), Pe = new WeakMap(), Do = new WeakMap(), tl = new WeakMap(), Hm = new WeakMap(), Oo = new WeakMap(), Gd = new WeakMap(), fu = new WeakMap(), el = new WeakMap(), tn = new WeakMap(), nl = new WeakMap(), Et = new WeakSet(), Nv = function() {
  var e;
  if (o(this, Mo))
    return;
  p(this, Mo, new AbortController());
  const {
    signal: t
  } = o(this, Mo);
  for (const n of this.trigger)
    n.addEventListener("click", o(this, Hd), {
      signal: t
    }), n.addEventListener("pointerenter", o(this, bw), {
      signal: t
    }), n.addEventListener("pointerleave", o(this, Aw), {
      signal: t
    }), n.classList.add("popupTriggerArea");
  for (const n of o(this, du))
    (e = n.container) == null || e.addEventListener("keydown", o(this, Za), {
      signal: t
    });
}, n1 = function() {
  const t = o(this, du).find((e) => e.hasCommentButton);
  t && p(this, Do, t._normalizePoint(t.commentButtonPosition));
}, i1 = function() {
  if (o(this, tn).extraPopupElement && !o(this, tn).editor)
    return;
  o(this, Pe) || this.renderCommentButton();
  const [t, e] = o(this, Do), {
    style: n
  } = o(this, Pe);
  n.left = `calc(${t}%)`, n.top = `calc(${e}% - var(--comment-button-dim))`;
}, r1 = function() {
  o(this, tn).extraPopupElement || (o(this, Pe) || this.renderCommentButton(), o(this, Pe).style.backgroundColor = this.commentButtonColor || "");
}, Bv = function() {
  const t = o(this, Oo), e = o(this, Cs);
  return t != null && t.str && (!(e != null && e.str) || e.str === t.str) && o(this, Oo).html || null;
}, s1 = function() {
  var t, e, n;
  return ((n = (e = (t = o(this, Et, Bv)) == null ? void 0 : t.attributes) == null ? void 0 : e.style) == null ? void 0 : n.fontSize) || 0;
}, MM = function() {
  var t, e, n;
  return ((n = (e = (t = o(this, Et, Bv)) == null ? void 0 : t.attributes) == null ? void 0 : e.style) == null ? void 0 : n.color) || null;
}, IM = function(t) {
  const e = [], n = {
    str: t,
    html: {
      name: "div",
      attributes: {
        dir: "auto"
      },
      children: [{
        name: "p",
        children: e
      }]
    }
  }, r = {
    style: {
      color: o(this, Et, MM),
      fontSize: o(this, Et, s1) ? `calc(${o(this, Et, s1)}px * var(--total-scale-factor))` : ""
    }
  };
  for (const s of t.split(`
`))
    e.push({
      name: "span",
      value: s,
      attributes: r
    });
  return n;
}, DM = function(t) {
  t.altKey || t.shiftKey || t.ctrlKey || t.metaKey || (t.key === "Enter" || t.key === "Escape" && o(this, ks)) && y(this, Et, zv).call(this);
}, OM = function() {
  if (o(this, Io) !== null)
    return;
  const {
    page: {
      view: t
    },
    viewport: {
      rawDims: {
        pageWidth: e,
        pageHeight: n,
        pageX: r,
        pageY: s
      }
    }
  } = o(this, Vd);
  let a = !!o(this, Wd), l = a ? o(this, Wd) : o(this, Hm);
  for (const v of o(this, du))
    if (!l || V.intersect(v.data.rect, l) !== null) {
      l = v.data.rect, a = !0;
      break;
    }
  const c = V.normalizeRect([l[0], t[3] - l[1] + t[1], l[2], t[3] - l[3] + t[1]]), h = a ? l[2] - l[0] + 5 : 0, d = c[0] + h, f = c[1];
  p(this, Io, [100 * (d - r) / e, 100 * (f - s) / n]);
  const {
    style: g
  } = o(this, Te);
  g.left = `${o(this, Io)[0]}%`, g.top = `${o(this, Io)[1]}%`;
}, zv = function() {
  if (o(this, xi)) {
    o(this, xi).toggleCommentPopup(this, !1);
    return;
  }
  p(this, ks, !o(this, ks)), o(this, ks) ? (y(this, Et, jv).call(this), o(this, Te).addEventListener("click", o(this, Hd)), o(this, Te).addEventListener("keydown", o(this, Za))) : (y(this, Et, o1).call(this), o(this, Te).removeEventListener("click", o(this, Hd)), o(this, Te).removeEventListener("keydown", o(this, Za)));
}, jv = function() {
  o(this, Ci) || this.render(), this.isVisible ? o(this, ks) && o(this, Te).classList.add("focused") : (y(this, Et, OM).call(this), o(this, Te).hidden = !1, o(this, Te).style.zIndex = parseInt(o(this, Te).style.zIndex, 10) + 1e3);
}, o1 = function() {
  o(this, Te).classList.remove("focused"), !(o(this, ks) || !this.isVisible) && (o(this, Te).hidden = !0, o(this, Te).style.zIndex = parseInt(o(this, Te).style.zIndex, 10) - 1e3);
};
class RM extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0
    }), this.textContent = t.data.textContent, this.textPosition = t.data.textPosition, this.annotationEditorType = vt.FREETEXT;
  }
  render() {
    if (this.container.classList.add("freeTextAnnotation"), this.textContent) {
      const t = this.contentElement = document.createElement("div");
      t.classList.add("annotationTextContent"), t.setAttribute("role", "comment");
      for (const e of this.textContent) {
        const n = document.createElement("span");
        n.textContent = e, t.append(n);
      }
      this.container.append(t);
    }
    return !this.data.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this._editOnDoubleClick(), this.container;
  }
}
var $m;
class AL extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !0
    });
    m(this, $m, null);
  }
  render() {
    this.container.classList.add("lineAnnotation");
    const {
      data: e,
      width: n,
      height: r
    } = this, s = Vt._svgFactory, a = s.create(n, r, !0), l = p(this, $m, s.createElement("svg:line"));
    return l.setAttribute("x1", e.rect[2] - e.lineCoordinates[0]), l.setAttribute("y1", e.rect[3] - e.lineCoordinates[1]), l.setAttribute("x2", e.rect[2] - e.lineCoordinates[2]), l.setAttribute("y2", e.rect[3] - e.lineCoordinates[3]), l.setAttribute("stroke-width", e.borderStyle.width || 1), l.setAttribute("stroke", "transparent"), l.setAttribute("fill", "transparent"), a.append(l), this.container.append(a), !e.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container;
  }
  getElementsToTriggerPopup() {
    return o(this, $m);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
$m = new WeakMap();
var Vm;
class bL extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !0
    });
    m(this, Vm, null);
  }
  render() {
    this.container.classList.add("squareAnnotation");
    const {
      data: e,
      width: n,
      height: r
    } = this, s = Vt._svgFactory, a = s.create(n, r, !0), l = e.borderStyle.width, c = p(this, Vm, s.createElement("svg:rect"));
    return c.setAttribute("x", l / 2), c.setAttribute("y", l / 2), c.setAttribute("width", n - l), c.setAttribute("height", r - l), c.setAttribute("stroke-width", l || 1), c.setAttribute("stroke", "transparent"), c.setAttribute("fill", "transparent"), a.append(c), this.container.append(a), !e.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container;
  }
  getElementsToTriggerPopup() {
    return o(this, Vm);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
Vm = new WeakMap();
var Wm;
class SL extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !0
    });
    m(this, Wm, null);
  }
  render() {
    this.container.classList.add("circleAnnotation");
    const {
      data: e,
      width: n,
      height: r
    } = this, s = Vt._svgFactory, a = s.create(n, r, !0), l = e.borderStyle.width, c = p(this, Wm, s.createElement("svg:ellipse"));
    return c.setAttribute("cx", n / 2), c.setAttribute("cy", r / 2), c.setAttribute("rx", n / 2 - l / 2), c.setAttribute("ry", r / 2 - l / 2), c.setAttribute("stroke-width", l || 1), c.setAttribute("stroke", "transparent"), c.setAttribute("fill", "transparent"), a.append(c), this.container.append(a), !e.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container;
  }
  getElementsToTriggerPopup() {
    return o(this, Wm);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
Wm = new WeakMap();
var Gm;
class LM extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !0
    });
    m(this, Gm, null);
    this.containerClassName = "polylineAnnotation", this.svgElementName = "svg:polyline";
  }
  render() {
    this.container.classList.add(this.containerClassName);
    const {
      data: {
        rect: e,
        vertices: n,
        borderStyle: r,
        popupRef: s
      },
      width: a,
      height: l
    } = this;
    if (!n)
      return this.container;
    const c = Vt._svgFactory, u = c.create(a, l, !0);
    let h = [];
    for (let f = 0, g = n.length; f < g; f += 2) {
      const v = n[f] - e[0], b = e[3] - n[f + 1];
      h.push(`${v},${b}`);
    }
    h = h.join(" ");
    const d = p(this, Gm, c.createElement(this.svgElementName));
    return d.setAttribute("points", h), d.setAttribute("stroke-width", r.width || 1), d.setAttribute("stroke", "transparent"), d.setAttribute("fill", "transparent"), u.append(d), this.container.append(u), !s && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container;
  }
  getElementsToTriggerPopup() {
    return o(this, Gm);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
Gm = new WeakMap();
class EL extends LM {
  constructor(t) {
    super(t), this.containerClassName = "polygonAnnotation", this.svgElementName = "svg:polygon";
  }
}
class _L extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0
    });
  }
  render() {
    return this.container.classList.add("caretAnnotation"), !this.data.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container;
  }
}
var Xm, pu, Ym, a1;
class g_ extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !0,
      ignoreBorder: !0
    });
    m(this, Ym);
    m(this, Xm, null);
    m(this, pu, []);
    this.containerClassName = "inkAnnotation", this.svgElementName = "svg:polyline", this.annotationEditorType = this.data.it === "InkHighlight" ? vt.HIGHLIGHT : vt.INK;
  }
  render() {
    this.container.classList.add(this.containerClassName);
    const {
      data: {
        rect: e,
        rotation: n,
        inkLists: r,
        borderStyle: s,
        popupRef: a
      }
    } = this, {
      transform: l,
      width: c,
      height: u
    } = y(this, Ym, a1).call(this, n, e), h = Vt._svgFactory, d = h.create(c, u, !0), f = p(this, Xm, h.createElement("svg:g"));
    d.append(f), f.setAttribute("stroke-width", s.width || 1), f.setAttribute("stroke-linecap", "round"), f.setAttribute("stroke-linejoin", "round"), f.setAttribute("stroke-miterlimit", 10), f.setAttribute("stroke", "transparent"), f.setAttribute("fill", "transparent"), f.setAttribute("transform", l);
    for (const g of r) {
      const v = h.createElement(this.svgElementName);
      o(this, pu).push(v), v.setAttribute("points", g.join(",")), f.append(v);
    }
    return !a && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.append(d), this._editOnDoubleClick(), this.container;
  }
  updateEdited(e) {
    super.updateEdited(e);
    const {
      thickness: n,
      points: r,
      rect: s
    } = e, a = o(this, Xm);
    if (n >= 0 && a.setAttribute("stroke-width", n || 1), r)
      for (let l = 0, c = o(this, pu).length; l < c; l++)
        o(this, pu)[l].setAttribute("points", r[l].join(","));
    if (s) {
      const {
        transform: l,
        width: c,
        height: u
      } = y(this, Ym, a1).call(this, this.data.rotation, s);
      a.parentElement.setAttribute("viewBox", `0 0 ${c} ${u}`), a.setAttribute("transform", l);
    }
  }
  getElementsToTriggerPopup() {
    return o(this, pu);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
Xm = new WeakMap(), pu = new WeakMap(), Ym = new WeakSet(), a1 = function(e, n) {
  switch (e) {
    case 90:
      return {
        transform: `rotate(90) translate(${-n[0]},${n[1]}) scale(1,-1)`,
        width: n[3] - n[1],
        height: n[2] - n[0]
      };
    case 180:
      return {
        transform: `rotate(180) translate(${-n[2]},${n[1]}) scale(1,-1)`,
        width: n[2] - n[0],
        height: n[3] - n[1]
      };
    case 270:
      return {
        transform: `rotate(270) translate(${-n[2]},${n[3]}) scale(1,-1)`,
        width: n[3] - n[1],
        height: n[2] - n[0]
      };
    default:
      return {
        transform: `translate(${-n[0]},${n[3]}) scale(1,-1)`,
        width: n[2] - n[0],
        height: n[3] - n[1]
      };
  }
};
class FM extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0,
      createQuadrilaterals: !0
    }), this.annotationEditorType = vt.HIGHLIGHT;
  }
  render() {
    const {
      data: {
        overlaidText: t,
        popupRef: e
      }
    } = this;
    if (!e && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.classList.add("highlightAnnotation"), this._editOnDoubleClick(), t) {
      const n = document.createElement("mark");
      n.classList.add("overlaidText"), n.textContent = t, this.container.append(n);
    }
    return this.container;
  }
}
class xL extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0,
      createQuadrilaterals: !0
    });
  }
  render() {
    const {
      data: {
        overlaidText: t,
        popupRef: e
      }
    } = this;
    if (!e && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.classList.add("underlineAnnotation"), t) {
      const n = document.createElement("u");
      n.classList.add("overlaidText"), n.textContent = t, this.container.append(n);
    }
    return this.container;
  }
}
class CL extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0,
      createQuadrilaterals: !0
    });
  }
  render() {
    const {
      data: {
        overlaidText: t,
        popupRef: e
      }
    } = this;
    if (!e && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.classList.add("squigglyAnnotation"), t) {
      const n = document.createElement("u");
      n.classList.add("overlaidText"), n.textContent = t, this.container.append(n);
    }
    return this.container;
  }
}
class kL extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0,
      createQuadrilaterals: !0
    });
  }
  render() {
    const {
      data: {
        overlaidText: t,
        popupRef: e
      }
    } = this;
    if (!e && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this.container.classList.add("strikeoutAnnotation"), t) {
      const n = document.createElement("s");
      n.classList.add("overlaidText"), n.textContent = t, this.container.append(n);
    }
    return this.container;
  }
}
class NM extends Vt {
  constructor(t) {
    super(t, {
      isRenderable: !0,
      ignoreBorder: !0
    }), this.annotationEditorType = vt.STAMP;
  }
  render() {
    return this.container.classList.add("stampAnnotation"), this.container.setAttribute("role", "img"), !this.data.popupRef && this.hasPopupData && (this.hasOwnCommentButton = !0, this._createPopup()), this._editOnDoubleClick(), this.container;
  }
}
var Km, qm, l1;
class TL extends Vt {
  constructor(e) {
    var s;
    super(e, {
      isRenderable: !0
    });
    m(this, qm);
    m(this, Km, null);
    const {
      fileId: n,
      file: r
    } = this.data;
    this.filename = r.filename, this.content = r.content, this.fileId = n, (s = this.linkService.eventBus) == null || s.dispatch("fileattachmentannotation", {
      source: this,
      attachmentId: this.fileId,
      ...r
    });
  }
  render() {
    this.container.classList.add("fileAttachmentAnnotation");
    const {
      container: e,
      data: n
    } = this;
    let r;
    n.hasAppearance || n.fillAlpha === 0 ? r = document.createElement("div") : (r = document.createElement("img"), r.src = `${this.imageResourcesPath}annotation-${/paperclip/i.test(n.name) ? "paperclip" : "pushpin"}.svg`, n.fillAlpha && n.fillAlpha < 1 && (r.style = `filter: opacity(${Math.round(n.fillAlpha * 100)}%);`)), r.addEventListener("dblclick", y(this, qm, l1).bind(this)), p(this, Km, r);
    const {
      isMac: s
    } = zt.platform;
    return e.addEventListener("keydown", (a) => {
      a.key === "Enter" && (s ? a.metaKey : a.ctrlKey) && y(this, qm, l1).call(this);
    }), !n.popupRef && this.hasPopupData ? (this.hasOwnCommentButton = !0, this._createPopup()) : r.classList.add("popupTriggerArea"), e.append(r), e;
  }
  getElementsToTriggerPopup() {
    return o(this, Km);
  }
  addHighlightArea() {
    this.container.classList.add("highlightArea");
  }
}
Km = new WeakMap(), qm = new WeakSet(), l1 = async function() {
  var a;
  const {
    fileId: e,
    filename: n,
    content: r
  } = this, s = await this.linkService.getAttachmentContent(e) || r;
  s && ((a = this.downloadManager) == null || a.openOrDownloadData(s, n));
};
var Xd, gu, Ro, Yu, zM, c1;
class BM extends Vt {
  constructor(e) {
    super(e, {
      isRenderable: !!e.data.richMedia
    });
    m(this, Yu);
    m(this, Xd, new AbortController());
    m(this, gu, null);
    m(this, Ro, null);
  }
  render() {
    this.container.classList.add("mediaAnnotation");
    const {
      filename: e
    } = this.data.richMedia, n = document.createElement("button");
    return n.className = "mediaPlayButton", n.type = "button", n.title = n.ariaLabel = e, n.addEventListener("click", () => y(this, Yu, zM).call(this, n), {
      signal: o(this, Xd).signal
    }), this.container.append(n), this.container;
  }
  destroy() {
    o(this, Xd).abort(), o(this, Ro) && (o(this, Ro).pause(), o(this, Ro).removeAttribute("src"), o(this, Ro).load(), p(this, Ro, null)), y(this, Yu, c1).call(this);
  }
}
Xd = new WeakMap(), gu = new WeakMap(), Ro = new WeakMap(), Yu = new WeakSet(), zM = async function(e) {
  const {
    fileId: n,
    filename: r,
    contentType: s
  } = this.data.richMedia;
  e.disabled = !0;
  let a;
  try {
    a = await this.linkService.getAttachmentContent(n);
  } catch {
    return;
  } finally {
    e.disabled = !1;
  }
  if (!a || !e.isConnected)
    return;
  const {
    signal: l
  } = o(this, Xd), c = new Blob([a], {
    type: s
  });
  if (!/^(?:video|audio)\//.test(c.type))
    return;
  const u = URL.createObjectURL(c);
  p(this, gu, u);
  const h = c.type.startsWith("audio/"), d = document.createElement(h ? "audio" : "video");
  if (p(this, Ro, d), d.className = "mediaContent", this._setBackgroundColor(d), d.src = u, d.title = r, d.controls = !0, d.autoplay = !0, d.tabIndex = 0, h) {
    let f = !1, g = !1;
    const v = () => {
      d.controls = f || g;
    };
    this.container.addEventListener("pointerenter", () => {
      f = !0, v();
    }, {
      signal: l
    }), this.container.addEventListener("pointerleave", () => {
      f = !1, v();
    }, {
      signal: l
    }), this.container.addEventListener("focusin", () => {
      g = !0, v();
    }, {
      signal: l
    }), this.container.addEventListener("focusout", () => {
      g = !1, v();
    }, {
      signal: l
    });
  }
  d.addEventListener("emptied", () => y(this, Yu, c1).call(this, u), {
    once: !0,
    signal: l
  }), e.replaceWith(d), d.play().catch(() => {
  });
}, c1 = function(e = o(this, gu)) {
  e && e === o(this, gu) && (URL.revokeObjectURL(e), p(this, gu, null));
};
var il, mu, Yd, Lo, Kd, yu, Tn, Qm, $s, Uv, Hv;
const C_ = class C_ {
  constructor({
    div: t,
    accessibilityManager: e,
    annotationCanvasMap: n,
    annotationEditorUIManager: r,
    page: s,
    viewport: a,
    structTreeLayer: l,
    commentManager: c,
    linkService: u,
    annotationStorage: h
  }) {
    m(this, $s);
    m(this, il, null);
    m(this, mu, null);
    m(this, Yd, null);
    m(this, Lo, /* @__PURE__ */ new Map());
    m(this, Kd, null);
    m(this, yu, null);
    m(this, Tn, []);
    m(this, Qm, !1);
    D(this, "zIndex", 0);
    this.div = t, p(this, il, e), p(this, mu, n), p(this, Kd, l || null), p(this, yu, u || null), p(this, Yd, h || new u_()), this.page = s, this.viewport = a, this._annotationEditorUIManager = r, this._commentManager = c || null;
  }
  hasEditableAnnotations() {
    return o(this, Lo).size > 0;
  }
  async render(t) {
    var c;
    const {
      annotations: e,
      optionalContentConfig: n
    } = t, r = this.div;
    Vu(r, this.viewport);
    const s = /* @__PURE__ */ new Map(), a = [], l = {
      data: null,
      layer: r,
      linkService: o(this, yu),
      downloadManager: t.downloadManager,
      imageResourcesPath: t.imageResourcesPath || "",
      renderForms: t.renderForms !== !1,
      annotationStorage: o(this, Yd),
      enableComment: t.enableComment === !0,
      enableAnnotationEditing: t.enableAnnotationEditing !== !1,
      enableScripting: t.enableScripting === !0,
      hasJSActions: t.hasJSActions,
      fieldObjects: t.fieldObjects,
      parent: this,
      elements: null
    };
    for (const u of e) {
      if (u.noHTML)
        continue;
      const h = u.annotationType === ye.POPUP;
      if (h) {
        const g = s.get(u.id);
        if (!g)
          continue;
        if (!this._commentManager) {
          a.push(u);
          continue;
        }
        l.elements = g;
      } else if (u.rect[2] === u.rect[0] || u.rect[3] === u.rect[1])
        continue;
      l.data = u;
      const d = VA.create(l);
      if (!d.isRenderable)
        continue;
      h || (o(this, Tn).push(d), u.popupRef && s.getOrInsertComputed(u.popupRef, Nf).push(d));
      const f = d.render();
      u.hidden && (f.style.visibility = "hidden"), d.updateOC(n), d._isEditable && (o(this, Lo).set(d.data.id, d), (c = this._annotationEditorUIManager) == null || c.renderAnnotationElement(d));
    }
    await y(this, $s, Uv).call(this);
    for (const u of a) {
      const h = l.elements = s.get(u.id);
      l.data = u;
      const d = VA.create(l);
      if (!d.isRenderable)
        continue;
      const f = d.render();
      d.contentElement.id = `${yh}${u.id}`, u.hidden && (f.style.visibility = "hidden"), h.at(-1).container.after(f);
    }
    y(this, $s, Hv).call(this);
  }
  async addLinkAnnotations(t) {
    const e = {
      data: null,
      layer: this.div,
      linkService: o(this, yu),
      parent: this
    };
    for (const n of t) {
      n.borderStyle || (n.borderStyle = C_._defaultBorderStyle), e.data = n;
      const r = VA.create(e);
      r.isRenderable && (r.render(), r.contentElement.id = `${yh}${n.id}`, o(this, Tn).push(r));
    }
    await y(this, $s, Uv).call(this);
  }
  update({
    viewport: t,
    optionalContentConfig: e
  }) {
    const n = this.div;
    this.viewport = t, Vu(n, {
      rotation: t.rotation
    });
    for (const r of o(this, Tn))
      r.updateOC(e);
    y(this, $s, Hv).call(this), n.hidden = !1;
  }
  destroy() {
    var t, e;
    for (const n of o(this, Tn))
      (t = n.destroy) == null || t.call(n), (e = o(this, il)) == null || e.removePointerInTextLayer(n.contentElement);
    o(this, Tn).length = 0, o(this, Lo).clear(), this.div.replaceChildren();
  }
  refreshCanvases() {
    y(this, $s, Hv).call(this);
  }
  getEditableAnnotations() {
    return o(this, Lo).values();
  }
  getEditableAnnotation(t) {
    return o(this, Lo).get(t);
  }
  addFakeAnnotation(t) {
    const {
      div: e
    } = this, {
      id: n,
      rotation: r
    } = t, s = new hL({
      data: {
        id: n,
        rect: t.getPDFRect(),
        rotation: r
      },
      editor: t,
      layer: e,
      parent: this,
      enableComment: !!this._commentManager,
      linkService: o(this, yu),
      annotationStorage: o(this, Yd)
    });
    return s.render(), s.contentElement.id = `${yh}${n}`, s.createOrUpdatePopup(), o(this, Tn).push(s), s;
  }
  removeAnnotation(t) {
    var r;
    const e = o(this, Tn).findIndex((s) => s.data.id === t);
    if (e < 0)
      return;
    const [n] = o(this, Tn).splice(e, 1);
    (r = o(this, il)) == null || r.removePointerInTextLayer(n.contentElement);
  }
  updateFakeAnnotations(t) {
    if (t.length !== 0) {
      for (const e of t)
        e.updateFakeAnnotationElement(this);
      y(this, $s, Uv).call(this);
    }
  }
  togglePointerEvents(t = !1) {
    this.div.classList.toggle("disabled", !t);
  }
  static get _defaultBorderStyle() {
    return G(this, "_defaultBorderStyle", Object.freeze({
      width: 1,
      rawWidth: 1,
      style: nh.SOLID,
      dashArray: [3],
      horizontalCornerRadius: 0,
      verticalCornerRadius: 0
    }));
  }
};
il = new WeakMap(), mu = new WeakMap(), Yd = new WeakMap(), Lo = new WeakMap(), Kd = new WeakMap(), yu = new WeakMap(), Tn = new WeakMap(), Qm = new WeakMap(), $s = new WeakSet(), Uv = async function() {
  var n, r, s, a;
  if (o(this, Tn).length === 0)
    return;
  this.div.replaceChildren();
  const t = [];
  if (!o(this, Qm)) {
    p(this, Qm, !0);
    for (const {
      contentElement: l,
      data: {
        hidden: c,
        id: u,
        oc: h
      }
    } of o(this, Tn)) {
      const d = l.id = `${yh}${u}`, f = l.localName === "a" && !c && !h;
      t.push((n = o(this, Kd)) == null ? void 0 : n.getAriaAttributes(d, {
        enableLinkOwnership: f
      }).then((g) => {
        if (g)
          for (const [v, b] of g)
            l.setAttribute(v, b);
      }));
    }
  }
  o(this, Tn).sort(({
    data: {
      rect: [l, c, u, h]
    }
  }, {
    data: {
      rect: [d, f, g, v]
    }
  }) => {
    if (l === u && c === h)
      return 1;
    if (d === g && f === v)
      return -1;
    const b = h, E = c, w = (c + h) / 2, A = v, S = f, x = (f + v) / 2;
    if (w >= A && x <= E)
      return -1;
    if (x >= b && w <= S)
      return 1;
    const T = (l + u) / 2, k = (d + g) / 2;
    return T - k;
  });
  const e = document.createDocumentFragment();
  for (const l of o(this, Tn))
    e.append(l.container), this._commentManager ? (s = ((r = l.extraPopupElement) == null ? void 0 : r.popup) || l.popup) == null || s.renderCommentButton() : l.extraPopupElement && e.append(l.extraPopupElement.render());
  if (this.div.append(e), await Promise.all(t), o(this, il)) {
    const l = await ((a = o(this, Kd)) == null ? void 0 : a.getAnnotationIds());
    for (const {
      contentElement: c
    } of o(this, Tn))
      l != null && l.has(c.id) || o(this, il).addPointerInTextLayer(c, !1);
  }
}, Hv = function() {
  var e;
  if (!o(this, mu))
    return;
  const t = this.div;
  for (const [n, r] of o(this, mu)) {
    const s = t.querySelector(`[data-annotation-id="${n}"]`);
    if (!s)
      continue;
    if (Array.isArray(r))
      for (const h of r)
        h.className = "annotationContent", h.ariaHidden = !0;
    else
      r.className = "annotationContent", r.ariaHidden = !0;
    const a = [];
    for (const h of s.children)
      h.nodeName === "CANVAS" && a.push(h);
    for (const h of a)
      h.remove();
    const l = Array.isArray(r) ? r[0] : r, {
      firstChild: c
    } = s;
    if (c ? c.classList.contains("annotationContent") ? c.after(l) : c.before(l) : s.append(l), Array.isArray(r)) {
      let h = l;
      for (let d = 1, f = r.length; d < f; d++)
        h.after(r[d]), h = r[d];
    }
    o(this, mu).delete(n);
    const u = o(this, Lo).get(n);
    u && (u._hasNoCanvas ? ((e = this._annotationEditorUIManager) == null || e.setMissingCanvas(n, s.id, r), u._hasNoCanvas = !1) : u.canvas = r);
  }
};
let u1 = C_;
const ev = /\r\n?|\n/g;
var ki, Zm, vu, Ti, je, jM, UM, HM, $v, Ko, Vv, Wv, $M, d1, VM;
const re = class re extends qt {
  constructor(e) {
    super({
      ...e,
      name: "freeTextEditor"
    });
    m(this, je);
    m(this, ki, "");
    m(this, Zm, `${this.id}-editor`);
    m(this, vu, null);
    m(this, Ti);
    D(this, "_colorPicker", null);
    this.color = e.color || re._defaultColor || qt._defaultLineColor, p(this, Ti, e.fontSize || re._defaultFontSize), this.annotationElementId || this._uiManager.a11yAlert(qt._l10nAlert.freetext), this.canAddComment = !1;
  }
  static get _keyboardManager() {
    const e = re.prototype, n = (a) => a.isEmpty(), r = Gu.TRANSLATE_SMALL, s = Gu.TRANSLATE_BIG;
    return G(this, "_keyboardManager", new Wu([[["ctrl+s", "mac+meta+s", "ctrl+p", "mac+meta+p"], e.commitOrRemove, {
      bubbles: !0
    }], [["ctrl+Enter", "mac+meta+Enter"], e.commitOrRemove], [["Escape"], e.commitOrRemove], [["ArrowLeft"], e._translateEmpty, {
      args: [-r, 0],
      checker: n
    }], [["ctrl+ArrowLeft", "mac+shift+ArrowLeft"], e._translateEmpty, {
      args: [-s, 0],
      checker: n
    }], [["ArrowRight"], e._translateEmpty, {
      args: [r, 0],
      checker: n
    }], [["ctrl+ArrowRight", "mac+shift+ArrowRight"], e._translateEmpty, {
      args: [s, 0],
      checker: n
    }], [["ArrowUp"], e._translateEmpty, {
      args: [0, -r],
      checker: n
    }], [["ctrl+ArrowUp", "mac+shift+ArrowUp"], e._translateEmpty, {
      args: [0, -s],
      checker: n
    }], [["ArrowDown"], e._translateEmpty, {
      args: [0, r],
      checker: n
    }], [["ctrl+ArrowDown", "mac+shift+ArrowDown"], e._translateEmpty, {
      args: [0, s],
      checker: n
    }]]));
  }
  static initialize(e, n) {
    qt.initialize(e, n);
    const r = getComputedStyle(document.documentElement);
    this._internalPadding = parseFloat(r.getPropertyValue("--freetext-padding"));
  }
  static updateDefaultParams(e, n) {
    switch (e) {
      case Tt.FREETEXT_SIZE:
        re._defaultFontSize = n;
        break;
      case Tt.FREETEXT_COLOR:
        re._defaultColor = n;
        break;
    }
  }
  updateParams(e, n) {
    switch (e) {
      case Tt.FREETEXT_SIZE:
        y(this, je, jM).call(this, n);
        break;
      case Tt.FREETEXT_COLOR:
        y(this, je, UM).call(this, n);
        break;
    }
  }
  static get defaultPropertiesToUpdate() {
    return [[Tt.FREETEXT_SIZE, re._defaultFontSize], [Tt.FREETEXT_COLOR, re._defaultColor || qt._defaultLineColor]];
  }
  get propertiesToUpdate() {
    return [[Tt.FREETEXT_SIZE, o(this, Ti)], [Tt.FREETEXT_COLOR, this.color]];
  }
  get toolbarButtons() {
    return this._colorPicker || (this._colorPicker = new $0(this)), [["colorPicker", this._colorPicker]];
  }
  get colorType() {
    return Tt.FREETEXT_COLOR;
  }
  onUpdatedColor() {
    var e;
    this.editorDiv.style.color = this.color, (e = this._colorPicker) == null || e.update(this.color), super.onUpdatedColor();
  }
  _translateEmpty(e, n) {
    this._uiManager.translateSelectedEditors(e, n, !0);
  }
  getInitialTranslation() {
    const e = this.parentScale;
    return [-re._internalPadding * e, -(re._internalPadding + o(this, Ti)) * e];
  }
  rebuild() {
    this.parent && (super.rebuild(), this.div !== null && (this.isAttachedToDOM || this.parent.add(this)));
  }
  enableEditMode() {
    if (!super.enableEditMode())
      return !1;
    this.overlayDiv.classList.remove("enabled"), this.editorDiv.contentEditable = !0, this._isDraggable = !1, this.div.removeAttribute("aria-activedescendant"), p(this, vu, new AbortController());
    const e = this._uiManager.combinedSignal(o(this, vu));
    return this.editorDiv.addEventListener("keydown", this.editorDivKeydown.bind(this), {
      signal: e
    }), this.editorDiv.addEventListener("focus", this.editorDivFocus.bind(this), {
      signal: e
    }), this.editorDiv.addEventListener("blur", this.editorDivBlur.bind(this), {
      signal: e
    }), this.editorDiv.addEventListener("input", this.editorDivInput.bind(this), {
      signal: e
    }), this.editorDiv.addEventListener("paste", this.editorDivPaste.bind(this), {
      signal: e
    }), !0;
  }
  disableEditMode() {
    var e;
    return super.disableEditMode() ? (this.overlayDiv.classList.add("enabled"), this.editorDiv.contentEditable = !1, this.div.setAttribute("aria-activedescendant", o(this, Zm)), this._isDraggable = !0, (e = o(this, vu)) == null || e.abort(), p(this, vu, null), this.div.focus({
      preventScroll: !0
    }), this.isEditing = !1, this.parent.div.classList.add("freetextEditing"), !0) : !1;
  }
  focusin(e) {
    this._focusEventsAllowed && (super.focusin(e), e.target !== this.editorDiv && this.editorDiv.focus());
  }
  onceAdded(e) {
    var n;
    this.width || (this.enableEditMode(), e && this.editorDiv.focus(), (n = this._initialOptions) != null && n.isCentered && this.center(), this._initialOptions = null);
  }
  isEmpty() {
    return !this.editorDiv || this.editorDiv.innerText.trim() === "";
  }
  remove() {
    this.isEditing = !1, this.parent && (this.parent.setEditingState(!0), this.parent.div.classList.add("freetextEditing")), super.remove();
  }
  commit() {
    if (!this.isInEditMode())
      return;
    super.commit(), this.disableEditMode();
    const e = o(this, ki), n = p(this, ki, y(this, je, HM).call(this).trimEnd());
    if (e === n)
      return;
    const r = (s) => {
      if (p(this, ki, s), !s) {
        this.remove();
        return;
      }
      y(this, je, Wv).call(this), this._uiManager.rebuild(this), y(this, je, $v).call(this);
    };
    this.addCommands({
      cmd: () => {
        r(n);
      },
      undo: () => {
        r(e);
      },
      mustExec: !1
    }), y(this, je, $v).call(this);
  }
  shouldGetKeyboardEvents() {
    return this.isInEditMode();
  }
  enterInEditMode() {
    this.enableEditMode(), this.editorDiv.focus();
  }
  keydown(e) {
    e.target === this.div && e.key === "Enter" && (this.enterInEditMode(), e.preventDefault());
  }
  editorDivKeydown(e) {
    re._keyboardManager.exec(this, e);
  }
  editorDivFocus(e) {
    this.isEditing = !0;
  }
  editorDivBlur(e) {
    this.isEditing = !1;
  }
  editorDivInput(e) {
    this.parent.div.classList.toggle("freetextEditing", this.isEmpty());
  }
  disableEditing() {
    this.editorDiv.setAttribute("role", "comment"), this.editorDiv.removeAttribute("aria-multiline");
  }
  enableEditing() {
    this.editorDiv.setAttribute("role", "textbox"), this.editorDiv.setAttribute("aria-multiline", !0);
  }
  get canChangeContent() {
    return !0;
  }
  render() {
    if (this.div)
      return this.div;
    let e, n;
    (this._isCopy || this.annotationElementId) && (e = this.x, n = this.y), super.render(), this.editorDiv = document.createElement("div"), this.editorDiv.className = "internal", this.editorDiv.setAttribute("id", o(this, Zm)), this.editorDiv.setAttribute("data-l10n-id", "pdfjs-free-text2"), this.editorDiv.setAttribute("data-l10n-attrs", "default-content"), this.enableEditing(), this.editorDiv.contentEditable = !0;
    const {
      style: r
    } = this.editorDiv;
    if (r.fontSize = `calc(${o(this, Ti)}px * var(--total-scale-factor))`, r.color = this.color, this.div.append(this.editorDiv), this.overlayDiv = document.createElement("div"), this.overlayDiv.classList.add("overlay", "enabled"), this.div.append(this.overlayDiv), this._isCopy || this.annotationElementId) {
      const [s, a] = this.parentDimensions;
      if (this.annotationElementId) {
        const {
          position: l
        } = this._initialData;
        let [c, u] = this.getInitialTranslation();
        [c, u] = this.pageTranslationToScreen(c, u);
        const [h, d] = this.pageDimensions, [f, g] = this.pageTranslation;
        let v, b;
        switch (this.rotation) {
          case 0:
            v = e + (l[0] - f) / h, b = n + this.height - (l[1] - g) / d;
            break;
          case 90:
            v = e + (l[0] - f) / h, b = n - (l[1] - g) / d, [c, u] = [u, -c];
            break;
          case 180:
            v = e - this.width + (l[0] - f) / h, b = n - (l[1] - g) / d, [c, u] = [-c, -u];
            break;
          case 270:
            v = e + (l[0] - f - this.height * d) / h, b = n + (l[1] - g - this.width * h) / d, [c, u] = [-u, c];
            break;
        }
        this.setAt(v * s, b * a, c, u);
      } else
        this._moveAfterPaste(e, n);
      y(this, je, Wv).call(this), this._isDraggable = !0, this.editorDiv.contentEditable = !1;
    } else
      this._isDraggable = !1, this.editorDiv.contentEditable = !0;
    return this.div;
  }
  editorDivPaste(e) {
    var v, b, E;
    const n = e.clipboardData || window.clipboardData, {
      types: r
    } = n;
    if (r.length === 1 && r[0] === "text/plain")
      return;
    e.preventDefault();
    const s = y(v = re, Ko, d1).call(v, n.getData("text") || "").replaceAll(ev, `
`);
    if (!s)
      return;
    const a = window.getSelection();
    if (!a.rangeCount)
      return;
    this.editorDiv.normalize(), a.deleteFromDocument();
    const l = a.getRangeAt(0);
    if (!s.includes(`
`)) {
      l.insertNode(document.createTextNode(s)), this.editorDiv.normalize(), a.collapseToStart();
      return;
    }
    const {
      startContainer: c,
      startOffset: u
    } = l, h = [], d = [];
    if (c.nodeType === Node.TEXT_NODE) {
      const w = c.parentElement;
      if (d.push(c.nodeValue.slice(u).replaceAll(ev, "")), w !== this.editorDiv) {
        let A = h;
        for (const S of this.editorDiv.childNodes) {
          if (S === w) {
            A = d;
            continue;
          }
          A.push(y(b = re, Ko, Vv).call(b, S));
        }
      }
      h.push(c.nodeValue.slice(0, u).replaceAll(ev, ""));
    } else if (c === this.editorDiv) {
      let w = h, A = 0;
      for (const S of this.editorDiv.childNodes)
        A++ === u && (w = d), w.push(y(E = re, Ko, Vv).call(E, S));
    }
    p(this, ki, `${h.join(`
`)}${s}${d.join(`
`)}`), y(this, je, Wv).call(this);
    const f = new Range();
    let g = Math.sumPrecise(h.map((w) => w.length));
    for (const {
      firstChild: w
    } of this.editorDiv.childNodes)
      if (w.nodeType === Node.TEXT_NODE) {
        const A = w.nodeValue.length;
        if (g <= A) {
          f.setStart(w, g), f.setEnd(w, g);
          break;
        }
        g -= A;
      }
    a.removeAllRanges(), a.addRange(f);
  }
  get contentDiv() {
    return this.editorDiv;
  }
  getPDFRect() {
    const e = re._internalPadding * this.parentScale;
    return this.getRect(e, e);
  }
  static async deserialize(e, n, r) {
    var l;
    let s = null;
    if (e instanceof RM) {
      const {
        data: {
          defaultAppearanceData: {
            fontSize: c,
            fontColor: u
          },
          rect: h,
          rotation: d,
          id: f,
          popupRef: g,
          richText: v,
          contentsObj: b,
          creationDate: E,
          modificationDate: w
        },
        textContent: A,
        textPosition: S,
        parent: {
          page: {
            pageNumber: x
          }
        }
      } = e;
      if (!(A != null && A.length))
        return null;
      s = e = {
        annotationType: vt.FREETEXT,
        color: Array.from(u),
        fontSize: c,
        value: A.join(`
`),
        position: S,
        pageIndex: x - 1,
        rect: h.slice(0),
        rotation: d,
        annotationElementId: f,
        id: f,
        deleted: !1,
        popupRef: g,
        comment: (b == null ? void 0 : b.str) || null,
        richText: v,
        creationDate: E,
        modificationDate: w
      };
    }
    const a = await super.deserialize(e, n, r);
    return p(a, Ti, e.fontSize), a.color = V.makeHexColor(...e.color), p(a, ki, y(l = re, Ko, d1).call(l, e.value)), a._initialData = s, e.comment && a.setCommentData(e), a;
  }
  serialize(e = !1) {
    if (this.isEmpty())
      return null;
    if (this.deleted)
      return this.serializeDeleted();
    const n = qt._colorManager.convert(this.isAttachedToDOM ? getComputedStyle(this.editorDiv).color : this.color), r = Object.assign(super.serialize(e), {
      color: n,
      fontSize: o(this, Ti),
      value: y(this, je, $M).call(this)
    });
    return this.addComment(r), e ? (r.isCopy = !0, r) : this.annotationElementId && !y(this, je, VM).call(this, r) ? null : (r.id = this.annotationElementId, r);
  }
  renderAnnotationElement(e) {
    const n = super.renderAnnotationElement(e);
    if (!n)
      return null;
    const {
      style: r
    } = n;
    r.fontSize = `calc(${o(this, Ti)}px * var(--total-scale-factor))`, r.color = this.color, n.replaceChildren();
    for (const s of o(this, ki).split(`
`)) {
      const a = document.createElement("div");
      a.append(s ? document.createTextNode(s) : document.createElement("br")), n.append(a);
    }
    return e.updateEdited({
      rect: this.getPDFRect(),
      popup: this._uiManager.hasCommentManager() || this.hasEditedComment ? this.comment : {
        text: o(this, ki)
      }
    }), n;
  }
  resetAnnotationElement(e) {
    super.resetAnnotationElement(e), e.resetEdited();
  }
};
ki = new WeakMap(), Zm = new WeakMap(), vu = new WeakMap(), Ti = new WeakMap(), je = new WeakSet(), jM = function(e) {
  const n = (s) => {
    this.editorDiv.style.fontSize = `calc(${s}px * var(--total-scale-factor))`, this.translate(0, -(s - o(this, Ti)) * this.parentScale), p(this, Ti, s), y(this, je, $v).call(this);
  }, r = o(this, Ti);
  this.addCommands({
    cmd: n.bind(this, e),
    undo: n.bind(this, r),
    post: this._uiManager.updateUI.bind(this._uiManager, this),
    mustExec: !0,
    type: Tt.FREETEXT_SIZE,
    overwriteIfSameType: !0,
    keepUndo: !0
  });
}, UM = function(e) {
  const n = (s) => {
    this.color = s, this.onUpdatedColor();
  }, r = this.color;
  this.addCommands({
    cmd: n.bind(this, e),
    undo: n.bind(this, r),
    post: this._uiManager.updateUI.bind(this._uiManager, this),
    mustExec: !0,
    type: Tt.FREETEXT_COLOR,
    overwriteIfSameType: !0,
    keepUndo: !0
  });
}, HM = function() {
  var r;
  const e = [];
  this.editorDiv.normalize();
  let n = null;
  for (const s of this.editorDiv.childNodes)
    (n == null ? void 0 : n.nodeType) === Node.TEXT_NODE && s.nodeName === "BR" || (e.push(y(r = re, Ko, Vv).call(r, s)), n = s);
  return e.join(`
`);
}, $v = function() {
  const [e, n] = this.parentDimensions;
  let r;
  if (this.isAttachedToDOM)
    r = this.div.getBoundingClientRect();
  else {
    const {
      currentLayer: s,
      div: a
    } = this, l = a.style.display, c = a.classList.contains("hidden");
    a.classList.remove("hidden"), a.style.display = "hidden", s.div.append(this.div), r = a.getBoundingClientRect(), a.remove(), a.style.display = l, a.classList.toggle("hidden", c);
  }
  this.rotation % 180 === this.parentRotation % 180 ? (this.width = r.width / e, this.height = r.height / n) : (this.width = r.height / e, this.height = r.width / n), this.fixAndSetPosition();
}, Ko = new WeakSet(), Vv = function(e) {
  return (e.nodeType === Node.TEXT_NODE ? e.nodeValue : e.innerText).replaceAll(ev, "");
}, Wv = function() {
  if (this.editorDiv.replaceChildren(), !!o(this, ki))
    for (const e of o(this, ki).split(`
`)) {
      const n = document.createElement("div");
      n.append(e ? document.createTextNode(e) : document.createElement("br")), this.editorDiv.append(n);
    }
}, $M = function() {
  return o(this, ki).replaceAll(" ", " ");
}, d1 = function(e) {
  return e.replaceAll(" ", " ");
}, VM = function(e) {
  const {
    value: n,
    fontSize: r,
    color: s,
    pageIndex: a
  } = this._initialData;
  return this.hasEditedComment || this._hasBeenMoved || e.value !== n || e.fontSize !== r || e.color.some((l, c) => l !== s[c]) || e.pageIndex !== a;
}, m(re, Ko), D(re, "_freeTextDefaultContent", ""), D(re, "_internalPadding", 0), D(re, "_defaultColor", null), D(re, "_defaultFontSize", 10), D(re, "_type", "freetext"), D(re, "_editorType", vt.FREETEXT);
let h1 = re;
var wu;
class m_ {
  constructor() {
    m(this, wu, /* @__PURE__ */ Object.create(null));
  }
  updateProperty(t, e) {
    this[t] = e, this.updateSVGProperty(t, e);
  }
  updateProperties(t) {
    if (t)
      for (const [e, n] of Object.entries(t))
        e.startsWith("_") || this.updateProperty(e, n);
  }
  updateSVGProperty(t, e) {
    o(this, wu)[t] = e;
  }
  toSVGProperties() {
    const t = o(this, wu);
    return p(this, wu, /* @__PURE__ */ Object.create(null)), {
      root: t
    };
  }
  reset() {
    p(this, wu, /* @__PURE__ */ Object.create(null));
  }
  updateAll(t = this) {
    this.updateProperties(t);
  }
  clone() {
    Dt("Not implemented");
  }
}
wu = new WeakMap();
var qd, Qd, Be, Au, bu, Zd, ft, f1, p1, g1, m1, vp, y1, v1, w1, wp, WM, Gv, Ap, rh;
const St = class St extends qt {
  constructor(e) {
    super(e);
    m(this, ft);
    m(this, qd, null);
    m(this, Qd);
    D(this, "_clipPathId", null);
    D(this, "_colorPicker", null);
    D(this, "_drawId", null);
    D(this, "_drawOutlines", null);
    D(this, "_focusDrawId", null);
    p(this, Qd, e.mustBeCommitted || !1), this._addOutlines(e);
  }
  onUpdatedColor() {
    var e;
    (e = this._colorPicker) == null || e.update(this.color), super.onUpdatedColor();
  }
  onUpdatedOpacity() {
    var e, n;
    (n = (e = this._colorPicker) == null ? void 0 : e.updateOpacity) == null || n.call(e, this.opacity);
  }
  _addOutlines(e) {
    e.drawOutlines && (y(this, ft, f1).call(this, e), y(this, ft, wp).call(this));
  }
  static _mergeSVGProperties(e, n) {
    const r = new Set(Object.keys(e));
    for (const [s, a] of Object.entries(n))
      r.has(s) ? Object.assign(e[s], a) : e[s] = a;
    return e;
  }
  static getDefaultDrawingOptions(e) {
    Dt("Not implemented");
  }
  static get typesMap() {
    Dt("Not implemented");
  }
  static get isDrawer() {
    return !0;
  }
  static get _hasClipPath() {
    return !1;
  }
  static get _hasDrawClass() {
    return !0;
  }
  static get supportMultipleDrawings() {
    return !1;
  }
  get _drawRotation() {
    return this.rotation;
  }
  get _opacityName() {
    return this.constructor.typesMap.get(this.opacityType);
  }
  static updateDefaultParams(e, n) {
    const r = this.typesMap.get(e);
    r && this._defaultDrawingOptions.updateProperty(r, n), this._currentParent && (o(St, Be).updateProperty(r, n), this._currentParent.drawLayer.updateProperties(this._currentDrawId, this._defaultDrawingOptions.toSVGProperties()));
  }
  updateParams(e, n) {
    const r = this.constructor.typesMap.get(e);
    r && this._updateProperty(e, r, n);
  }
  static get defaultPropertiesToUpdate() {
    const e = [], n = this._defaultDrawingOptions;
    for (const [r, s] of this.typesMap)
      e.push([r, n[s]]);
    return e;
  }
  get propertiesToUpdate() {
    const e = [], {
      _drawingOptions: n
    } = this;
    for (const [r, s] of this.constructor.typesMap)
      e.push([r, n[s]]);
    return e;
  }
  _updateProperty(e, n, r) {
    const s = this._drawingOptions, a = s[n], l = (c) => {
      var h;
      s.updateProperty(n, c);
      const u = this._drawOutlines.updateProperty(n, c);
      u && y(this, ft, Ap).call(this, u), (h = this.parent) == null || h.drawLayer.updateProperties(this._drawId, s.toSVGProperties()), e === this.colorType ? this.onUpdatedColor() : e === this.opacityType && this.onUpdatedOpacity();
    };
    this.addCommands({
      cmd: l.bind(this, r),
      undo: l.bind(this, a),
      post: this._uiManager.updateUI.bind(this._uiManager, this),
      mustExec: !0,
      type: e,
      overwriteIfSameType: !0,
      keepUndo: !0
    });
  }
  _updateColorAndOpacity(e, n, r = this.colorAndOpacityType) {
    const s = this.constructor.typesMap.get(this.colorType), a = this._opacityName, l = this._drawingOptions, c = l[s], u = l[a], h = (d, f) => {
      var g;
      l.updateProperty(s, d), l.updateProperty(a, f), this._drawOutlines.updateProperty(s, d), this._drawOutlines.updateProperty(a, f), (g = this.parent) == null || g.drawLayer.updateProperties(this._drawId, l.toSVGProperties()), this.onUpdatedColor(), this.onUpdatedOpacity();
    };
    this.addCommands({
      cmd: h.bind(this, e, n),
      undo: h.bind(this, c, u),
      post: this._uiManager.updateUI.bind(this._uiManager, this),
      mustExec: !0,
      type: r,
      overwriteIfSameType: !0,
      keepUndo: !0
    });
  }
  _onResizing() {
    var e;
    (e = this.parent) == null || e.drawLayer.updateProperties(this._drawId, St._mergeSVGProperties(this._drawOutlines.getPathResizingSVGProperties(y(this, ft, Gv).call(this)), {
      bbox: y(this, ft, rh).call(this)
    }));
  }
  _onResized() {
    var e;
    (e = this.parent) == null || e.drawLayer.updateProperties(this._drawId, St._mergeSVGProperties(this._drawOutlines.getPathResizedSVGProperties(y(this, ft, Gv).call(this)), {
      bbox: y(this, ft, rh).call(this)
    })), y(this, ft, m1).call(this);
  }
  _onTranslating(e, n) {
    var r;
    (r = this.parent) == null || r.drawLayer.updateProperties(this._drawId, {
      bbox: y(this, ft, rh).call(this)
    });
  }
  _onTranslated() {
    var e;
    (e = this.parent) == null || e.drawLayer.updateProperties(this._drawId, St._mergeSVGProperties(this._drawOutlines.getPathTranslatedSVGProperties(y(this, ft, Gv).call(this), this.parentDimensions), {
      bbox: y(this, ft, rh).call(this)
    }));
  }
  _onStartDragging() {
    var e;
    (e = this.parent) == null || e.drawLayer.updateProperties(this._drawId, {
      rootClass: {
        moving: !0
      }
    });
  }
  _onStopDragging() {
    var e;
    (e = this.parent) == null || e.drawLayer.updateProperties(this._drawId, {
      rootClass: {
        moving: !1
      }
    });
  }
  get _mustBeDisabledOnCommit() {
    return !0;
  }
  commit() {
    super.commit(), this._mustBeDisabledOnCommit && (this.disableEditMode(), this.disableEditing());
  }
  disableEditing() {
    super.disableEditing(), this.div.classList.toggle("disabled", !0);
  }
  enableEditing() {
    super.enableEditing(), this.div.classList.toggle("disabled", !1);
  }
  getBaseTranslation() {
    return [0, 0];
  }
  get isResizable() {
    return !0;
  }
  onceAdded(e) {
    !this.annotationElementId && this._drawId !== null && this.parent.addUndoableEditor(this), this._isDraggable = !0, o(this, Qd) && (p(this, Qd, !1), this.commit(), this.parent.setSelected(this), e && this.isOnScreen && this.div.focus());
  }
  remove() {
    this._uiManager.removeShouldRescale(this), y(this, ft, w1).call(this), super.remove();
  }
  rebuild() {
    this.parent && (super.rebuild(), this.div !== null && (y(this, ft, wp).call(this), y(this, ft, Ap).call(this, this._drawOutlines.box), this.isAttachedToDOM || this.parent.add(this)));
  }
  setParent(e) {
    var r;
    let n = !1;
    this.parent && !e ? (this._uiManager.removeShouldRescale(this), y(this, ft, w1).call(this)) : e && (this._uiManager.addShouldRescale(this), y(this, ft, wp).call(this, e), n = !this.parent && ((r = this.div) == null ? void 0 : r.classList.contains("selectedEditor"))), super.setParent(e), y(this, ft, y1).call(this), n && this.select();
  }
  rotate(e = this.parentRotation) {
    if (!this.parent || this._drawId === null)
      return;
    const n = (e - this._drawRotation + 360) % 360;
    this.parent.drawLayer.updateProperties(this._drawId, St._mergeSVGProperties({
      bbox: y(this, ft, rh).call(this, e)
    }, this._drawOutlines.updateRotation(n))), y(this, ft, m1).call(this, n);
  }
  show(e = this._isVisible) {
    super.show(e), y(this, ft, y1).call(this);
  }
  select() {
    super.select(), y(this, ft, vp).call(this, {
      hovered: !1,
      selected: !0
    });
  }
  unselect() {
    super.unselect(), y(this, ft, vp).call(this, {
      selected: !1
    });
  }
  pointerover() {
    this.isSelected || y(this, ft, vp).call(this, {
      hovered: !0
    });
  }
  pointerleave() {
    this.isSelected || y(this, ft, vp).call(this, {
      hovered: !1
    });
  }
  onScaleChanging() {
    if (!this.parent)
      return;
    const e = this._drawOutlines.updateParentDimensions(this.parentDimensions, this.parent.scale);
    e && y(this, ft, Ap).call(this, e);
  }
  static onScaleChangingWhenDrawing() {
  }
  render() {
    if (this.div)
      return this.div;
    let e, n;
    this._isCopy && (e = this.x, n = this.y);
    const r = super.render();
    this.constructor._hasDrawClass && r.classList.add("draw");
    const s = p(this, qd, document.createElement("div"));
    return r.append(s), s.setAttribute("aria-hidden", "true"), s.className = "internal", this._clipPathId && (s.style.clipPath = this._clipPathId), tP(this, s, ["pointerover", "pointerleave"]), this.setDims(), this._uiManager.addShouldRescale(this), this.disableEditing(), this._isCopy && this._moveAfterPaste(e, n), r;
  }
  static createDrawerInstance(e) {
    Dt("Not implemented");
  }
  static _getDrawingTarget(e, {
    target: n
  }) {
    return n;
  }
  static _getPointerCoords({
    offsetX: e,
    offsetY: n,
    clientX: r,
    clientY: s
  }, a = null) {
    if (!a)
      return [e, n];
    let l = r - a.clientX, c = s - a.clientY;
    switch (this._currentParent.viewport.rotation) {
      case 90:
        [l, c] = [c, -l];
        break;
      case 180:
        [l, c] = [-l, -c];
        break;
      case 270:
        [l, c] = [-c, l];
        break;
    }
    return [a.offsetX + l, a.offsetY + c];
  }
  static _addDrawingListeners(e, n) {
  }
  static _endDrawingSession(e = !1) {
    return this._currentParent.endDrawingSession(e);
  }
  static startDrawing(e, n, r, s) {
    var x;
    const {
      pointerId: a,
      pointerType: l
    } = s;
    if (En.isInitializedAndDifferentPointerType(l))
      return;
    const c = this._getDrawingTarget(e, s), [u, h] = this._getPointerCoords(s), {
      viewport: {
        rotation: d
      }
    } = e, {
      x: f,
      y: g,
      width: v,
      height: b
    } = c.getBoundingClientRect(), E = p(St, Au, new AbortController()), w = e.combinedSignal(E);
    if (En.setPointer(l, a), window.addEventListener("pointerup", (T) => {
      En.isSamePointerIdOrRemove(T.pointerId) && this._endDraw(T);
    }, {
      signal: w
    }), window.addEventListener("pointercancel", (T) => {
      En.isSamePointerIdOrRemove(T.pointerId) && this._endDrawingSession();
    }, {
      signal: w
    }), window.addEventListener("pointerdown", (T) => {
      En.isSamePointerType(T.pointerType) && (En.initializeAndAddPointerId(T.pointerId), o(St, Be).isCancellable() && (o(St, Be).removeLastElement(), o(St, Be).isEmpty() ? this._endDrawingSession(!0) : this._endDraw(null)));
    }, {
      capture: !0,
      passive: !1,
      signal: w
    }), window.addEventListener("contextmenu", Zr, {
      signal: w
    }), c.addEventListener("pointermove", this._drawMove.bind(this), {
      signal: w
    }), c.addEventListener("touchmove", (T) => {
      En.isSameTimeStamp(T.timeStamp) && Ge(T);
    }, {
      signal: w
    }), this._addDrawingListeners(c, w), e.toggleDrawing(), (x = n._editorUndoBar) == null || x.hide(), o(St, Be)) {
      e.drawLayer.updateProperties(this._currentDrawId, o(St, Be).startNew(u, h, v, b, d, s.timeStamp));
      return;
    }
    n.updateUIForDefaultProperties(this), p(St, Be, this.createDrawerInstance({
      x: u,
      y: h,
      box: [f, g, v, b],
      rotation: d,
      parent: e,
      isLTR: r,
      timeStamp: s.timeStamp
    })), p(St, bu, this.getDefaultDrawingOptions()), this._currentParent = e;
    const {
      id: A,
      clipPathId: S
    } = e.drawLayer.draw(this._mergeSVGProperties(o(St, bu).toSVGProperties(), o(St, Be).defaultSVGProperties), !0, this._hasClipPath);
    this._currentDrawId = A, p(St, Zd, this._hasClipPath ? S : null);
  }
  static _drawMove(e) {
    var s;
    if (En.isSameTimeStamp(e.timeStamp), !o(St, Be) || !En.isSamePointerId(e.pointerId))
      return;
    if (En.isUsingMultiplePointers()) {
      this._endDraw(e);
      return;
    }
    let n;
    const r = (s = e.getCoalescedEvents) == null ? void 0 : s.call(e);
    if (r != null && r.length) {
      const a = [], l = [];
      for (const c of r)
        a.push(...this._getPointerCoords(c, e)), l.push(c.timeStamp);
      n = o(St, Be).addPoints(a, l);
    } else
      n = o(St, Be).add(...this._getPointerCoords(e), e.timeStamp);
    this._currentParent.drawLayer.updateProperties(this._currentDrawId, n), En.setTimeStamp(e.timeStamp), Ge(e);
  }
  static _cleanup(e) {
    e && (this._currentDrawId = -1, this._currentParent = null, p(St, Be, null), p(St, bu, null), p(St, Zd, null), En.clearTimeStamp()), o(St, Au) && (o(St, Au).abort(), p(St, Au, null), En.clearPointerIds());
  }
  static _endDraw(e) {
    const n = this._currentParent;
    if (n) {
      if (n.toggleDrawing(!0), this._cleanup(!1), n.drawLayer.updateProperties(this._currentDrawId, (e == null ? void 0 : e.target) === n.div ? o(St, Be).end(...this._getPointerCoords(e), e.timeStamp) : o(St, Be).end()), this.supportMultipleDrawings) {
        const r = o(St, Be), s = this._currentDrawId, a = r.getLastElement();
        n.addCommands({
          cmd: () => {
            n.drawLayer.updateProperties(s, r.setLastElement(a));
          },
          undo: () => {
            n.drawLayer.updateProperties(s, r.removeLastElement());
          },
          mustExec: !1,
          type: Tt.DRAW_STEP
        });
        return;
      }
      this.endDrawing(!1);
    }
  }
  static endDrawing(e) {
    const n = this._currentParent;
    if (!n)
      return null;
    if (n.toggleDrawing(!0), n.cleanUndoStack(Tt.DRAW_STEP), !o(St, Be).isEmpty()) {
      const {
        pageDimensions: [r, s],
        scale: a
      } = n, l = n.createAndAddNewEditor({
        offsetX: 0,
        offsetY: 0
      }, !1, {
        drawId: this._currentDrawId,
        clipPathId: o(St, Zd),
        drawOutlines: o(St, Be).getOutlines(r * a, s * a, a, this._INNER_MARGIN),
        drawingOptions: o(St, bu),
        mustBeCommitted: !e
      });
      return this._cleanup(!0), l;
    }
    return n.drawLayer.remove(this._currentDrawId), this._cleanup(!0), null;
  }
  createDrawingOptions(e) {
  }
  static deserializeDraw(e, n, r, s, a, l, c) {
    Dt("Not implemented");
  }
  static async deserialize(e, n, r) {
    var d, f;
    const {
      rawDims: {
        pageWidth: s,
        pageHeight: a,
        pageX: l,
        pageY: c
      }
    } = n.viewport, u = this.deserializeDraw(l, c, s, a, this._INNER_MARGIN, e, r), h = await super.deserialize(e, n, r);
    return h.createDrawingOptions(e), y(d = h, ft, f1).call(d, {
      drawOutlines: u
    }), y(f = h, ft, wp).call(f), h.onScaleChanging(), h.rotate(), h;
  }
  serializeDraw(e) {
    const [n, r] = this.pageTranslation, [s, a] = this.pageDimensions;
    return this._drawOutlines.serialize([n, r, s, a], e);
  }
  renderAnnotationElement(e) {
    return e.updateEdited({
      rect: this.getPDFRect()
    }), null;
  }
  static canCreateNewEmptyEditor() {
    return !1;
  }
};
qd = new WeakMap(), Qd = new WeakMap(), Be = new WeakMap(), Au = new WeakMap(), bu = new WeakMap(), Zd = new WeakMap(), ft = new WeakSet(), f1 = function({
  drawOutlines: e,
  drawId: n,
  drawingOptions: r,
  clipPathId: s
}) {
  this._drawOutlines = e, this._drawingOptions || (this._drawingOptions = r), this.annotationElementId || this._uiManager.a11yAlert(qt._l10nAlert[this.editorType]), n >= 0 ? (this._drawId = n, this._clipPathId = s ?? null, this.parent.drawLayer.finalizeDraw(n, e.defaultProperties), y(this, ft, g1).call(this, this.parent)) : this._drawId = y(this, ft, p1).call(this, e, this.parent), y(this, ft, Ap).call(this, e.box);
}, p1 = function(e, n) {
  const {
    id: r,
    clipPathId: s
  } = n.drawLayer.draw(St._mergeSVGProperties(this._drawingOptions.toSVGProperties(), e.defaultSVGProperties), !1, this.constructor._hasClipPath);
  return this.constructor._hasClipPath && (this._clipPathId = s), y(this, ft, g1).call(this, n), r;
}, g1 = function(e) {
  const n = this._drawOutlines.getFocusSVGProperties(o(this, ft, v1));
  n && (this._focusDrawId = e.drawLayer.drawOutline(n, this._drawOutlines.focusMustRemoveSelfIntersections));
}, m1 = function(e = o(this, ft, v1)) {
  var n;
  this._focusDrawId !== null && ((n = this.parent) == null || n.drawLayer.updateProperties(this._focusDrawId, this._drawOutlines.getFocusSVGProperties(e)));
}, vp = function(e) {
  var n;
  this._focusDrawId !== null && ((n = this.parent) == null || n.drawLayer.updateProperties(this._focusDrawId, {
    rootClass: e
  }));
}, y1 = function() {
  const {
    parent: e,
    _drawId: n,
    _focusDrawId: r,
    _isVisible: s
  } = this;
  if (!e || n === null)
    return;
  const a = {
    hidden: !s
  };
  e.drawLayer.updateProperties(n, {
    rootClass: a
  }), r !== null && e.drawLayer.updateProperties(r, {
    rootClass: a
  });
}, v1 = function() {
  return (this.parentRotation - this._drawRotation + 360) % 360;
}, w1 = function() {
  if (this._drawId === null || !this.parent)
    return;
  const {
    drawLayer: e
  } = this.parent;
  e.remove(this._drawId), this._drawId = null, this._focusDrawId !== null && (e.remove(this._focusDrawId), this._focusDrawId = null), this._drawingOptions.reset();
}, wp = function(e = this.parent) {
  if (!(this._drawId !== null && this.parent === e)) {
    if (this._drawId !== null) {
      const {
        drawLayer: n
      } = this.parent;
      n.updateParent(this._drawId, e.drawLayer), this._focusDrawId !== null && n.updateParent(this._focusDrawId, e.drawLayer);
      return;
    }
    this._drawingOptions.updateAll(), this._drawId = y(this, ft, p1).call(this, this._drawOutlines, e), this._clipPathId && o(this, qd) && (o(this, qd).style.clipPath = this._clipPathId);
  }
}, WM = function([e, n, r, s]) {
  const {
    parentDimensions: [a, l],
    _drawRotation: c
  } = this;
  switch (c) {
    case 90:
      return [n, 1 - e, r * (l / a), s * (a / l)];
    case 180:
      return [1 - e, 1 - n, r, s];
    case 270:
      return [1 - n, e, r * (l / a), s * (a / l)];
    default:
      return [e, n, r, s];
  }
}, Gv = function() {
  const {
    x: e,
    y: n,
    width: r,
    height: s,
    parentDimensions: [a, l],
    _drawRotation: c
  } = this;
  switch (c) {
    case 90:
      return [1 - n, e, r * (a / l), s * (l / a)];
    case 180:
      return [1 - e, 1 - n, r, s];
    case 270:
      return [n, 1 - e, r * (a / l), s * (l / a)];
    default:
      return [e, n, r, s];
  }
}, Ap = function(e) {
  [this.x, this.y, this.width, this.height] = y(this, ft, WM).call(this, e), this.div && (this.fixAndSetPosition(), this.setDims()), this._onResized();
}, rh = function(e = this.parentRotation) {
  const {
    x: n,
    y: r,
    width: s,
    height: a,
    _drawRotation: l,
    parentDimensions: [c, u]
  } = this;
  switch ((l * 4 + e) / 90) {
    case 1:
      return [1 - r - a, n, a, s];
    case 2:
      return [1 - n - s, 1 - r - a, s, a];
    case 3:
      return [r, 1 - n - s, a, s];
    case 4:
      return [n, r - s * (c / u), a * (u / c), s * (c / u)];
    case 5:
      return [1 - r, n, s * (c / u), a * (u / c)];
    case 6:
      return [1 - n - a * (u / c), 1 - r, a * (u / c), s * (c / u)];
    case 7:
      return [r - s * (c / u), 1 - n - a * (u / c), s * (c / u), a * (u / c)];
    case 8:
      return [n - s, r - a, s, a];
    case 9:
      return [1 - r, n - s, a, s];
    case 10:
      return [1 - n, 1 - r, s, a];
    case 11:
      return [r - a, 1 - n, a, s];
    case 12:
      return [n - a * (u / c), r, a * (u / c), s * (c / u)];
    case 13:
      return [1 - r - s * (c / u), n - a * (u / c), s * (c / u), a * (u / c)];
    case 14:
      return [1 - n, 1 - r - s * (c / u), a * (u / c), s * (c / u)];
    case 15:
      return [r, 1 - n, s * (c / u), a * (u / c)];
    default:
      return [n, r, s, a];
  }
}, D(St, "_currentDrawId", -1), D(St, "_currentParent", null), m(St, Be, null), m(St, Au, null), m(St, bu, null), m(St, Zd, null), D(St, "_INNER_MARGIN", 3);
let cg = St;
class it {
  constructor() {
    D(this, "focusOutline", null);
  }
  toSVGPath() {
    Dt("Abstract method `toSVGPath` must be implemented.");
  }
  get box() {
    Dt("Abstract getter `box` must be implemented.");
  }
  serialize(t, e) {
    Dt("Abstract method `serialize` must be implemented.");
  }
  get defaultSVGProperties() {
    Dt("Abstract getter `defaultSVGProperties` must be implemented.");
  }
  get defaultProperties() {
    return this.defaultSVGProperties;
  }
  getFocusSVGProperties(t) {
    return null;
  }
  get focusMustRemoveSelfIntersections() {
    return !1;
  }
  updateProperty(t, e) {
    return null;
  }
  updateParentDimensions(t, e) {
    return null;
  }
  serializeQuadPoints(t, e) {
    return null;
  }
  updateRotation(t) {
    return {};
  }
  getPathResizingSVGProperties(t) {
    return {};
  }
  getPathResizedSVGProperties(t) {
    return {};
  }
  getPathTranslatedSVGProperties(t, e) {
    return {};
  }
  static _rotateBox([t, e, n, r], s) {
    switch (s) {
      case 90:
        return [1 - e - r, t, r, n];
      case 180:
        return [1 - t - n, 1 - e - r, n, r];
      case 270:
        return [e, 1 - t - n, r, n];
    }
    return [t, e, n, r];
  }
  static _rescale(t, e, n, r, s, a) {
    a || (a = new Float32Array(t.length));
    for (let l = 0, c = t.length; l < c; l += 2)
      a[l] = e + t[l] * r, a[l + 1] = n + t[l + 1] * s;
    return a;
  }
  static _rescaleAndSwap(t, e, n, r, s, a) {
    a || (a = new Float32Array(t.length));
    for (let l = 0, c = t.length; l < c; l += 2)
      a[l] = e + t[l + 1] * r, a[l + 1] = n + t[l] * s;
    return a;
  }
  static _translate(t, e, n, r) {
    r || (r = new Float32Array(t.length));
    for (let s = 0, a = t.length; s < a; s += 2)
      r[s] = e + t[s], r[s + 1] = n + t[s + 1];
    return r;
  }
  static svgRound(t) {
    return Math.round(t * 1e4);
  }
  static _normalizePoint(t, e, n, r, s, a = []) {
    switch (s) {
      case 90:
        a[0] = 1 - e / n, a[1] = t / r;
        break;
      case 180:
        a[0] = 1 - t / n, a[1] = 1 - e / r;
        break;
      case 270:
        a[0] = e / n, a[1] = 1 - t / r;
        break;
      default:
        a[0] = t / n, a[1] = e / r;
        break;
    }
    return a;
  }
  static createBezierPoints(t, e, n, r, s, a, l = []) {
    return l.push((t + 5 * n) / 6, (e + 5 * r) / 6, (5 * n + s) / 6, (5 * r + a) / 6, (n + s) / 2, (r + a) / 2), l;
  }
}
D(it, "PRECISION", 1e-4);
var Pi, ur, Jd, tf, Nr, xt, Su, Eu, Jm, ty, ef, nf, Ts, ey, Sw, Ew, Ye, bp, GM, XM, YM, KM, qM, QM;
const eo = class eo {
  constructor(t, e, n, r, s, a, l = 0) {
    m(this, Ye);
    m(this, Pi);
    m(this, ur, []);
    m(this, Jd);
    m(this, tf);
    m(this, Nr, []);
    m(this, xt, new Float32Array(18));
    m(this, Su);
    m(this, Eu);
    m(this, Jm);
    m(this, ty);
    m(this, ef);
    m(this, nf);
    m(this, Ts, []);
    p(this, Pi, n), p(this, nf, s * r), p(this, tf, a), o(this, xt).set([NaN, NaN, NaN, NaN, t, e], 6), p(this, Jd, l), p(this, ty, o(eo, ey) * r), p(this, Jm, o(eo, Ew) * r), p(this, ef, r), o(this, Ts).push(t, e);
  }
  isEmpty() {
    return isNaN(o(this, xt)[8]);
  }
  isCancellable() {
    return o(this, Ts).length <= 10;
  }
  removeLastElement() {
    return o(this, xt).fill(NaN), o(this, Nr).length = o(this, ur).length = o(this, Ts).length = 0, {
      path: {
        d: ""
      }
    };
  }
  add(t, e) {
    var C;
    p(this, Su, t), p(this, Eu, e);
    const [n, r, s, a] = o(this, Pi);
    let [l, c, u, h] = o(this, xt).subarray(8, 12);
    const d = t - u, f = e - h, g = Math.hypot(d, f);
    if (g < o(this, Jm))
      return !1;
    const v = g - o(this, ty), b = v / g, E = b * d, w = b * f;
    let A = l, S = c;
    l = u, c = h, u += E, h += w, (C = o(this, Ts)) == null || C.push(t, e);
    const x = -w / v, T = E / v, k = x * o(this, nf), P = T * o(this, nf);
    return o(this, xt).set(o(this, xt).subarray(2, 8), 0), o(this, xt).set([u + k, h + P], 4), o(this, xt).set(o(this, xt).subarray(14, 18), 12), o(this, xt).set([u - k, h - P], 16), isNaN(o(this, xt)[6]) ? (o(this, Nr).length === 0 && (o(this, xt).set([l + k, c + P], 2), o(this, Nr).push(NaN, NaN, NaN, NaN, (l + k - n) / s, (c + P - r) / a), o(this, xt).set([l - k, c - P], 14), o(this, ur).push(NaN, NaN, NaN, NaN, (l - k - n) / s, (c - P - r) / a)), o(this, xt).set([A, S, l, c, u, h], 6), !this.isEmpty()) : (o(this, xt).set([A, S, l, c, u, h], 6), Math.abs(Math.atan2(S - c, A - l) - Math.atan2(w, E)) < Math.PI / 2 ? ([l, c, u, h] = o(this, xt).subarray(2, 6), o(this, Nr).push(NaN, NaN, NaN, NaN, ((l + u) / 2 - n) / s, ((c + h) / 2 - r) / a), [l, c, A, S] = o(this, xt).subarray(14, 18), o(this, ur).push(NaN, NaN, NaN, NaN, ((A + l) / 2 - n) / s, ((S + c) / 2 - r) / a), !0) : ([A, S, l, c, u, h] = o(this, xt).subarray(0, 6), o(this, Nr).push(((A + 5 * l) / 6 - n) / s, ((S + 5 * c) / 6 - r) / a, ((5 * l + u) / 6 - n) / s, ((5 * c + h) / 6 - r) / a, ((l + u) / 2 - n) / s, ((c + h) / 2 - r) / a), [u, h, l, c, A, S] = o(this, xt).subarray(12, 18), o(this, ur).push(((A + 5 * l) / 6 - n) / s, ((S + 5 * c) / 6 - r) / a, ((5 * l + u) / 6 - n) / s, ((5 * c + h) / 6 - r) / a, ((l + u) / 2 - n) / s, ((c + h) / 2 - r) / a), !0));
  }
  toSVGPath() {
    if (this.isEmpty())
      return "";
    const t = o(this, Nr), e = o(this, ur);
    if (isNaN(o(this, xt)[6]) && !this.isEmpty())
      return y(this, Ye, GM).call(this);
    const n = [];
    n.push(`M${t[4]} ${t[5]}`);
    for (let r = 6; r < t.length; r += 6)
      isNaN(t[r]) ? n.push(`L${t[r + 4]} ${t[r + 5]}`) : n.push(`C${t[r]} ${t[r + 1]} ${t[r + 2]} ${t[r + 3]} ${t[r + 4]} ${t[r + 5]}`);
    y(this, Ye, YM).call(this, n);
    for (let r = e.length - 6; r >= 6; r -= 6)
      isNaN(e[r]) ? n.push(`L${e[r + 4]} ${e[r + 5]}`) : n.push(`C${e[r]} ${e[r + 1]} ${e[r + 2]} ${e[r + 3]} ${e[r + 4]} ${e[r + 5]}`);
    return y(this, Ye, XM).call(this, n), n.join(" ");
  }
  newFreeDrawOutline(t, e, n, r, s, a) {
    return new ZM(t, e, n, r, s, a);
  }
  getOutlines() {
    var d;
    const t = o(this, Nr), e = o(this, ur), n = o(this, xt), [r, s, a, l] = o(this, Pi), c = new Float32Array((((d = o(this, Ts)) == null ? void 0 : d.length) ?? 0) + 2);
    for (let f = 0, g = c.length - 2; f < g; f += 2)
      c[f] = (o(this, Ts)[f] - r) / a, c[f + 1] = (o(this, Ts)[f + 1] - s) / l;
    if (c[c.length - 2] = (o(this, Su) - r) / a, c[c.length - 1] = (o(this, Eu) - s) / l, isNaN(n[6]) && !this.isEmpty())
      return y(this, Ye, KM).call(this, c);
    const u = new Float32Array(o(this, Nr).length + 24 + o(this, ur).length);
    let h = t.length;
    for (let f = 0; f < h; f += 2) {
      if (isNaN(t[f])) {
        u[f] = u[f + 1] = NaN;
        continue;
      }
      u[f] = t[f], u[f + 1] = t[f + 1];
    }
    h = y(this, Ye, QM).call(this, u, h);
    for (let f = e.length - 6; f >= 6; f -= 6)
      for (let g = 0; g < 6; g += 2) {
        if (isNaN(e[f + g])) {
          u[h] = u[h + 1] = NaN, h += 2;
          continue;
        }
        u[h] = e[f + g], u[h + 1] = e[f + g + 1], h += 2;
      }
    return y(this, Ye, qM).call(this, u, h), this.newFreeDrawOutline(u, c, o(this, Pi), o(this, ef), o(this, Jd), o(this, tf));
  }
};
Pi = new WeakMap(), ur = new WeakMap(), Jd = new WeakMap(), tf = new WeakMap(), Nr = new WeakMap(), xt = new WeakMap(), Su = new WeakMap(), Eu = new WeakMap(), Jm = new WeakMap(), ty = new WeakMap(), ef = new WeakMap(), nf = new WeakMap(), Ts = new WeakMap(), ey = new WeakMap(), Sw = new WeakMap(), Ew = new WeakMap(), Ye = new WeakSet(), bp = function() {
  const t = o(this, xt).subarray(4, 6), e = o(this, xt).subarray(16, 18), [n, r, s, a] = o(this, Pi);
  return [(o(this, Su) + (t[0] - e[0]) / 2 - n) / s, (o(this, Eu) + (t[1] - e[1]) / 2 - r) / a, (o(this, Su) + (e[0] - t[0]) / 2 - n) / s, (o(this, Eu) + (e[1] - t[1]) / 2 - r) / a];
}, GM = function() {
  const [t, e, n, r] = o(this, Pi), [s, a, l, c] = y(this, Ye, bp).call(this);
  return `M${(o(this, xt)[2] - t) / n} ${(o(this, xt)[3] - e) / r} L${(o(this, xt)[4] - t) / n} ${(o(this, xt)[5] - e) / r} L${s} ${a} L${l} ${c} L${(o(this, xt)[16] - t) / n} ${(o(this, xt)[17] - e) / r} L${(o(this, xt)[14] - t) / n} ${(o(this, xt)[15] - e) / r} Z`;
}, XM = function(t) {
  const e = o(this, ur);
  t.push(`L${e[4]} ${e[5]} Z`);
}, YM = function(t) {
  const [e, n, r, s] = o(this, Pi), a = o(this, xt).subarray(4, 6), l = o(this, xt).subarray(16, 18), [c, u, h, d] = y(this, Ye, bp).call(this);
  t.push(`L${(a[0] - e) / r} ${(a[1] - n) / s} L${c} ${u} L${h} ${d} L${(l[0] - e) / r} ${(l[1] - n) / s}`);
}, KM = function(t) {
  const e = o(this, xt), [n, r, s, a] = o(this, Pi), [l, c, u, h] = y(this, Ye, bp).call(this), d = new Float32Array(36);
  return d.set([NaN, NaN, NaN, NaN, (e[2] - n) / s, (e[3] - r) / a, NaN, NaN, NaN, NaN, (e[4] - n) / s, (e[5] - r) / a, NaN, NaN, NaN, NaN, l, c, NaN, NaN, NaN, NaN, u, h, NaN, NaN, NaN, NaN, (e[16] - n) / s, (e[17] - r) / a, NaN, NaN, NaN, NaN, (e[14] - n) / s, (e[15] - r) / a], 0), this.newFreeDrawOutline(d, t, o(this, Pi), o(this, ef), o(this, Jd), o(this, tf));
}, qM = function(t, e) {
  const n = o(this, ur);
  return t.set([NaN, NaN, NaN, NaN, n[4], n[5]], e), e += 6;
}, QM = function(t, e) {
  const n = o(this, xt).subarray(4, 6), r = o(this, xt).subarray(16, 18), [s, a, l, c] = o(this, Pi), [u, h, d, f] = y(this, Ye, bp).call(this);
  return t.set([NaN, NaN, NaN, NaN, (n[0] - s) / l, (n[1] - a) / c, NaN, NaN, NaN, NaN, u, h, NaN, NaN, NaN, NaN, d, f, NaN, NaN, NaN, NaN, (r[0] - s) / l, (r[1] - a) / c], e), e += 24;
}, m(eo, ey, 8), m(eo, Sw, 2), m(eo, Ew, o(eo, ey) + o(eo, Sw));
let V0 = eo;
var rf, Ps, Fo, ny, Br, iy, be, _w, JM;
class ZM extends it {
  constructor(e, n, r, s, a, l) {
    super();
    m(this, _w);
    m(this, rf);
    m(this, Ps, new Float32Array(4));
    m(this, Fo);
    m(this, ny);
    m(this, Br);
    m(this, iy);
    m(this, be);
    p(this, be, e), p(this, Br, n), p(this, rf, r), p(this, iy, s), p(this, Fo, a), p(this, ny, l), this.firstPoint = [NaN, NaN], this.lastPoint = [NaN, NaN], y(this, _w, JM).call(this, l);
    const [c, u, h, d] = o(this, Ps);
    for (let f = 0, g = e.length; f < g; f += 2)
      e[f] = (e[f] - c) / h, e[f + 1] = (e[f + 1] - u) / d;
    for (let f = 0, g = n.length; f < g; f += 2)
      n[f] = (n[f] - c) / h, n[f + 1] = (n[f + 1] - u) / d;
  }
  toSVGPath() {
    const e = [`M${o(this, be)[4]} ${o(this, be)[5]}`];
    for (let n = 6, r = o(this, be).length; n < r; n += 6) {
      if (isNaN(o(this, be)[n])) {
        e.push(`L${o(this, be)[n + 4]} ${o(this, be)[n + 5]}`);
        continue;
      }
      e.push(`C${o(this, be)[n]} ${o(this, be)[n + 1]} ${o(this, be)[n + 2]} ${o(this, be)[n + 3]} ${o(this, be)[n + 4]} ${o(this, be)[n + 5]}`);
    }
    return e.push("Z"), e.join(" ");
  }
  serialize([e, n, r, s], a) {
    const l = r - e, c = s - n;
    let u, h;
    switch (a) {
      case 0:
        u = it._rescale(o(this, be), e, s, l, -c), h = it._rescale(o(this, Br), e, s, l, -c);
        break;
      case 90:
        u = it._rescaleAndSwap(o(this, be), e, n, l, c), h = it._rescaleAndSwap(o(this, Br), e, n, l, c);
        break;
      case 180:
        u = it._rescale(o(this, be), r, n, -l, c), h = it._rescale(o(this, Br), r, n, -l, c);
        break;
      case 270:
        u = it._rescaleAndSwap(o(this, be), r, s, -l, -c), h = it._rescaleAndSwap(o(this, Br), r, s, -l, -c);
        break;
    }
    return {
      outline: Array.from(u),
      points: [Array.from(h)]
    };
  }
  get box() {
    return o(this, Ps);
  }
  newOutliner(e, n, r, s, a, l, c = 0) {
    return new V0(e, n, r, s, a, l, c);
  }
  updateThickness(e) {
    const n = this.getNewOutline(e);
    return p(this, be, o(n, be)), p(this, Br, o(n, Br)), o(this, Ps).set(o(n, Ps)), this.firstPoint = n.firstPoint, this.lastPoint = n.lastPoint, o(this, Ps);
  }
  getNewOutline(e, n) {
    const [r, s, a, l] = o(this, Ps), [c, u, h, d] = o(this, rf), f = a * h, g = l * d, v = r * h + c, b = s * d + u, E = o(this, Br), w = this.newOutliner(E[0] * f + v, E[1] * g + b, o(this, rf), o(this, iy), e, o(this, ny), n ?? o(this, Fo));
    for (let A = 2, S = E.length; A < S; A += 2)
      w.add(E[A] * f + v, E[A + 1] * g + b);
    return w.getOutlines();
  }
}
rf = new WeakMap(), Ps = new WeakMap(), Fo = new WeakMap(), ny = new WeakMap(), Br = new WeakMap(), iy = new WeakMap(), be = new WeakMap(), _w = new WeakSet(), JM = function(e) {
  const n = o(this, be);
  let r = n[4], s = n[5];
  const a = [r, s, r, s];
  let l = r, c = s, u = r, h = s;
  const d = e ? Math.max : Math.min, f = new Float32Array(4);
  for (let v = 6, b = n.length; v < b; v += 6) {
    const E = n[v + 4], w = n[v + 5];
    isNaN(n[v]) ? (V.pointBoundingBox(E, w, a), c > w ? (l = E, c = w) : c === w && (l = d(l, E)), h < w ? (u = E, h = w) : h === w && (u = d(u, E))) : (f.set(js, 0), V.bezierBoundingBox(r, s, ...n.slice(v, v + 6), f), V.rectBoundingBox(...f, a), c > f[1] ? (l = f[0], c = f[1]) : c === f[1] && (l = d(l, f[0])), h < f[3] ? (u = f[2], h = f[3]) : h === f[3] && (u = d(u, f[2]))), r = E, s = w;
  }
  const g = o(this, Ps);
  g[0] = a[0] - o(this, Fo), g[1] = a[1] - o(this, Fo), g[2] = a[2] - a[0] + 2 * o(this, Fo), g[3] = a[3] - a[1] + 2 * o(this, Fo), this.firstPoint = [l, c], this.lastPoint = [u, h];
};
function tI(i) {
  return {
    bbox: i.box,
    root: {
      viewBox: "0 0 1 1"
    },
    rootClass: {
      highlight: !0,
      free: i.isFree
    },
    path: {
      d: i.toSVGPath()
    }
  };
}
function eI(i, t) {
  const {
    focusOutline: e
  } = i;
  return {
    bbox: it._rotateBox(e.box, t),
    root: {
      "data-main-rotation": t
    },
    rootClass: {
      highlightOutline: !0,
      free: i.isFree
    },
    path: {
      d: e.toSVGPath()
    }
  };
}
var ry, sy, oy, rl, zr, Xn, nI, Xv, iI, rI, b1;
class A1 {
  constructor(t, e = 0, n = 0, r = !0) {
    m(this, Xn);
    m(this, ry);
    m(this, sy);
    m(this, oy);
    m(this, rl, []);
    m(this, zr, []);
    const s = js.slice(), a = 10 ** -4;
    for (const {
      x: b,
      y: E,
      width: w,
      height: A
    } of t) {
      const S = Math.floor((b - e) / a) * a, x = Math.ceil((b + w + e) / a) * a, T = Math.floor((E - e) / a) * a, k = Math.ceil((E + A + e) / a) * a, P = [S, T, k, !0], _ = [x, T, k, !1];
      o(this, rl).push(P, _), V.rectBoundingBox(S, T, x, k, s);
    }
    const l = s[2] - s[0] + 2 * n, c = s[3] - s[1] + 2 * n, u = s[0] - n, h = s[1] - n;
    let d = r ? -1 / 0 : 1 / 0, f = 1 / 0;
    const g = o(this, rl).at(r ? -1 : -2), v = [g[0], g[2]];
    for (const b of o(this, rl)) {
      const [E, w, A, S] = b;
      !S && r ? w < f ? (f = w, d = E) : w === f && (d = Math.max(d, E)) : S && !r && (w < f ? (f = w, d = E) : w === f && (d = Math.min(d, E))), b[0] = (E - u) / l, b[1] = (w - h) / c, b[2] = (A - h) / c;
    }
    p(this, ry, new Float32Array([u, h, l, c])), p(this, sy, [d, f]), p(this, oy, v);
  }
  getOutlines() {
    o(this, rl).sort((e, n) => e[0] - n[0] || e[1] - n[1] || e[2] - n[2]);
    const t = [];
    for (const e of o(this, rl))
      e[3] ? (t.push(...y(this, Xn, b1).call(this, e)), y(this, Xn, iI).call(this, e)) : (y(this, Xn, rI).call(this, e), t.push(...y(this, Xn, b1).call(this, e)));
    return y(this, Xn, nI).call(this, t);
  }
}
ry = new WeakMap(), sy = new WeakMap(), oy = new WeakMap(), rl = new WeakMap(), zr = new WeakMap(), Xn = new WeakSet(), nI = function(t) {
  const e = [], n = /* @__PURE__ */ new Set();
  for (const s of t) {
    const [a, l, c] = s;
    e.push([a, l, s], [a, c, s]);
  }
  e.sort((s, a) => s[1] - a[1] || s[0] - a[0]);
  for (let s = 0, a = e.length; s < a; s += 2) {
    const l = e[s][2], c = e[s + 1][2];
    l.push(c), c.push(l), n.add(l), n.add(c);
  }
  const r = [];
  for (; n.size > 0; ) {
    const s = n.values().next().value;
    let [a, l, c, u, h] = s;
    n.delete(s);
    let d = a, f = l;
    const g = [a, c];
    for (r.push(g); ; ) {
      let v;
      if (n.has(u))
        v = u;
      else if (n.has(h))
        v = h;
      else
        break;
      n.delete(v), [a, l, c, u, h] = v, d !== a && (g.push(d, f, a, f === l ? l : c), d = a), f = f === l ? c : l;
    }
    g.push(d, f);
  }
  return new S1(r, o(this, ry), o(this, sy), o(this, oy));
}, Xv = function(t) {
  const e = o(this, zr);
  let n = 0, r = e.length - 1;
  for (; n <= r; ) {
    const s = n + r >> 1, a = e[s][0];
    if (a === t)
      return s;
    a < t ? n = s + 1 : r = s - 1;
  }
  return r + 1;
}, iI = function([, t, e]) {
  const n = y(this, Xn, Xv).call(this, t);
  o(this, zr).splice(n, 0, [t, e]);
}, rI = function([, t, e]) {
  const n = y(this, Xn, Xv).call(this, t);
  for (let r = n; r < o(this, zr).length; r++) {
    const [s, a] = o(this, zr)[r];
    if (s !== t)
      break;
    if (s === t && a === e) {
      o(this, zr).splice(r, 1);
      return;
    }
  }
  for (let r = n - 1; r >= 0; r--) {
    const [s, a] = o(this, zr)[r];
    if (s !== t)
      break;
    if (s === t && a === e) {
      o(this, zr).splice(r, 1);
      return;
    }
  }
}, b1 = function(t) {
  const [e, n, r] = t, s = [[e, n, r]], a = y(this, Xn, Xv).call(this, r);
  for (let l = 0; l < a; l++) {
    const [c, u] = o(this, zr)[l];
    for (let h = 0, d = s.length; h < d; h++) {
      const [, f, g] = s[h];
      if (!(u <= f || g <= c)) {
        if (f >= c) {
          if (g > u)
            s[h][1] = u;
          else {
            if (d === 1)
              return [];
            s.splice(h, 1), h--, d--;
          }
          continue;
        }
        s[h][2] = c, g > u && s.push([e, u, g]);
      }
    }
  }
  return s;
};
var ay, ly, sf;
class S1 extends it {
  constructor(e, n, r, s) {
    super();
    m(this, ay);
    m(this, ly, null);
    m(this, sf);
    p(this, sf, e), p(this, ay, n), this.firstPoint = r, this.lastPoint = s;
  }
  static build(e, n) {
    const r = new A1(e, 1e-3).getOutlines();
    return p(r, ly, e), r.focusOutline = new A1(e, 25e-4, 1e-3, n).getOutlines(), r;
  }
  get isFree() {
    return !1;
  }
  get defaultSVGProperties() {
    return tI(this);
  }
  getFocusSVGProperties(e) {
    return eI(this, e);
  }
  updateRotation(e) {
    return {
      root: {
        "data-main-rotation": e
      }
    };
  }
  serializeQuadPoints([e, n], [r, s]) {
    const a = o(this, ly), l = new Float32Array(a.length * 8);
    let c = 0;
    for (const {
      x: u,
      y: h,
      width: d,
      height: f
    } of a) {
      const g = u * r + e, v = (1 - h) * s + n;
      l[c] = l[c + 4] = g, l[c + 1] = l[c + 3] = v, l[c + 2] = l[c + 6] = g + d * r, l[c + 5] = l[c + 7] = v - f * s, c += 8;
    }
    return l;
  }
  toSVGPath() {
    const e = [];
    for (const n of o(this, sf)) {
      let [r, s] = n;
      e.push(`M${r} ${s}`);
      for (let a = 2; a < n.length; a += 2) {
        const l = n[a], c = n[a + 1];
        l === r ? (e.push(`V${c}`), s = c) : c === s && (e.push(`H${l}`), r = l);
      }
      e.push("Z");
    }
    return e.join(" ");
  }
  serialize([e, n, r, s], a) {
    const l = [], c = r - e, u = s - n;
    for (const h of o(this, sf)) {
      const d = new Array(h.length);
      for (let f = 0; f < h.length; f += 2)
        d[f] = e + h[f] * c, d[f + 1] = s - h[f + 1] * u;
      l.push(d);
    }
    return l;
  }
  get box() {
    return o(this, ay);
  }
}
ay = new WeakMap(), ly = new WeakMap(), sf = new WeakMap();
class y_ extends V0 {
  newFreeDrawOutline(t, e, n, r, s, a) {
    return new E1(t, e, n, r, s, a);
  }
}
var Mi, cy;
class PL {
  constructor(t, e, n, r, s, a, l) {
    m(this, Mi);
    m(this, cy);
    p(this, Mi, new y_(t, e, n, r, s, a, l)), p(this, cy, s);
  }
  add(t, e) {
    return o(this, Mi).add(t, e) ? {
      path: {
        d: o(this, Mi).toSVGPath()
      }
    } : null;
  }
  addPoints(t) {
    let e = !1;
    for (let n = 0, r = t.length; n < r; n += 2)
      e = o(this, Mi).add(t[n], t[n + 1]) || e;
    return e ? {
      path: {
        d: o(this, Mi).toSVGPath()
      }
    } : null;
  }
  end(t, e) {
    return t === void 0 ? null : this.add(t, e);
  }
  isEmpty() {
    return o(this, Mi).isEmpty();
  }
  isCancellable() {
    return o(this, Mi).isCancellable();
  }
  removeLastElement() {
    return o(this, Mi).removeLastElement();
  }
  updateProperty(t, e) {
    return null;
  }
  getOutlines() {
    const t = o(this, Mi).getOutlines();
    return t.buildFocusOutline(2 * o(this, cy)), t;
  }
  get defaultSVGProperties() {
    return {
      bbox: [0, 0, 1, 1],
      root: {
        viewBox: "0 0 1 1"
      },
      rootClass: {
        highlight: !0,
        free: !0
      },
      path: {
        d: o(this, Mi).toSVGPath()
      }
    };
  }
}
Mi = new WeakMap(), cy = new WeakMap();
var xw;
const Cw = class Cw extends ZM {
  newOutliner(t, e, n, r, s, a, l = 0) {
    return new y_(t, e, n, r, s, a, l);
  }
  get isFree() {
    return !0;
  }
  buildFocusOutline(t) {
    this.focusOutline = this.getNewOutline(t / 2 + o(Cw, xw), 25e-4);
  }
  get defaultSVGProperties() {
    return tI(this);
  }
  getFocusSVGProperties(t) {
    return eI(this, t);
  }
  get focusMustRemoveSelfIntersections() {
    return !0;
  }
  updateRotation(t) {
    return {
      root: {
        "data-main-rotation": t
      }
    };
  }
  updateProperty(t, e) {
    if (t !== "thickness")
      return null;
    const n = this.updateThickness(e / 2);
    return this.buildFocusOutline(e), n;
  }
  getPathResizedSVGProperties() {
    return {
      path: {
        d: this.toSVGPath()
      }
    };
  }
};
xw = new WeakMap(), m(Cw, xw, 1.5);
let E1 = Cw;
class v_ extends m_ {
  constructor(t = null) {
    super(), super.updateProperties(t);
  }
  updateSVGProperty(t, e) {
    t !== "thickness" && super.updateSVGProperty(t, e);
  }
  clone() {
    const t = new v_();
    return t.updateAll(this), t;
  }
}
var of, uy, hy, dy, fy, af, Vi, _1, sI, Yv, oI;
const Bn = class Bn extends cg {
  constructor(e) {
    var n;
    super({
      ...e,
      name: "highlightEditor"
    });
    m(this, Vi);
    m(this, of, null);
    m(this, uy, 0);
    m(this, hy, null);
    m(this, dy, 0);
    m(this, fy, "");
    m(this, af, "");
    p(this, of, e.anchorNode || null), p(this, uy, e.anchorOffset || 0), p(this, hy, e.focusNode || null), p(this, dy, e.focusOffset || 0), p(this, fy, e.methodOfCreation || ((n = this._drawOutlines) != null && n.isFree ? "main_toolbar" : "")), p(this, af, e.text || ""), this._isDraggable = !1, this.defaultL10nId = "pdfjs-editor-highlight-editor", this.rotate();
  }
  static get _keyboardManager() {
    const e = Bn.prototype;
    return G(this, "_keyboardManager", new Wu([[["ArrowLeft"], e._moveCaret, {
      args: [0]
    }], [["ArrowRight"], e._moveCaret, {
      args: [1]
    }], [["ArrowUp"], e._moveCaret, {
      args: [2]
    }], [["ArrowDown"], e._moveCaret, {
      args: [3]
    }]]));
  }
  static initialize(e, n) {
    var r;
    qt.initialize(e, n), this._defaultDrawingOptions || (this._defaultDrawingOptions = new v_({
      fill: ((r = n.highlightColors) == null ? void 0 : r.values().next().value) || "#fff066",
      "fill-opacity": Bn._DEFAULT_OPACITY,
      thickness: Bn._DEFAULT_THICKNESS
    }));
  }
  static getDefaultDrawingOptions(e) {
    const n = this._defaultDrawingOptions.clone();
    return n.updateProperties(e), n;
  }
  static get typesMap() {
    return G(this, "typesMap", /* @__PURE__ */ new Map([[Tt.HIGHLIGHT_COLOR, "fill"], [Tt.HIGHLIGHT_THICKNESS, "thickness"]]));
  }
  static get isDrawer() {
    return !1;
  }
  static get _hasClipPath() {
    return !0;
  }
  static get _hasDrawClass() {
    return !1;
  }
  _addOutlines(e) {
    const {
      boxes: n,
      drawOutlines: r
    } = e;
    !n && !r || (this._drawingOptions || (this._drawingOptions = e.drawingOptions || Bn.getDefaultDrawingOptions()), n && (e = {
      ...e,
      drawOutlines: S1.build(n, this._uiManager.direction === "ltr")
    }), super._addOutlines(e));
  }
  get colorType() {
    return Tt.HIGHLIGHT_COLOR;
  }
  get color() {
    return this._drawingOptions.fill;
  }
  get opacity() {
    return this._drawingOptions["fill-opacity"];
  }
  get _opacityName() {
    return "fill-opacity";
  }
  get _drawRotation() {
    var e;
    return (e = this._drawOutlines) != null && e.isFree ? this.rotation : 0;
  }
  get isResizable() {
    return !1;
  }
  get _mustBeDisabledOnCommit() {
    return !1;
  }
  get _mustFixPosition() {
    var e;
    return !((e = this._drawOutlines) != null && e.isFree);
  }
  get telemetryInitialData() {
    return {
      action: "added",
      type: this._drawOutlines.isFree ? "free_highlight" : "highlight",
      color: this._uiManager.getNonHCMColorName(this.color),
      thickness: this._drawingOptions.thickness,
      methodOfCreation: o(this, fy)
    };
  }
  get telemetryFinalData() {
    return {
      type: "highlight",
      color: this._uiManager.getNonHCMColorName(this.color)
    };
  }
  static computeTelemetryFinalData(e) {
    return {
      numberOfColors: e.get("color").size
    };
  }
  translateInPage(e, n) {
  }
  get toolbarPosition() {
    return y(this, Vi, _1).call(this, this._drawOutlines.focusOutline.lastPoint);
  }
  get commentButtonPosition() {
    return y(this, Vi, _1).call(this, this._drawOutlines.firstPoint);
  }
  updateParams(e, n) {
    switch (e) {
      case Tt.HIGHLIGHT_COLOR:
        this._updateColorAndOpacity(n, Bn._DEFAULT_OPACITY, e), this._reportTelemetry({
          action: "color_changed",
          color: this._uiManager.getNonHCMColorName(n)
        }, !0);
        break;
      case Tt.HIGHLIGHT_THICKNESS:
        super.updateParams(e, n), this._reportTelemetry({
          action: "thickness_changed",
          thickness: n
        }, !0);
        break;
    }
  }
  get propertiesToUpdate() {
    const e = super.propertiesToUpdate;
    return e.push([Tt.HIGHLIGHT_FREE, this._drawOutlines.isFree]), e;
  }
  get toolbarButtons() {
    return this._uiManager.highlightColors ? (this._colorPicker = new H0({
      editor: this
    }), [["colorPicker", this._colorPicker]]) : super.toolbarButtons;
  }
  fixAndSetPosition() {
    return super.fixAndSetPosition(this._drawRotation);
  }
  getRect(e, n) {
    return super.getRect(e, n, this._drawRotation);
  }
  onceAdded(e) {
    this.annotationElementId || this.parent.addUndoableEditor(this), e && this.div.focus();
  }
  remove() {
    this._reportTelemetry({
      action: "deleted"
    }), super.remove();
  }
  render() {
    if (this.div)
      return this.div;
    const e = super.render();
    return o(this, af) && (e.setAttribute("aria-label", o(this, af)), e.setAttribute("role", "mark")), this._drawOutlines.isFree ? e.classList.add("free") : e.addEventListener("keydown", y(this, Vi, sI).bind(this), {
      signal: this._uiManager._signal
    }), this.enableEditing(), e;
  }
  _moveCaret(e) {
    switch (this.parent.unselect(this), e) {
      case 0:
      case 2:
        y(this, Vi, Yv).call(this, !0);
        break;
      case 1:
      case 3:
        y(this, Vi, Yv).call(this, !1);
        break;
    }
  }
  unselect() {
    super.unselect(), this._drawOutlines.isFree || y(this, Vi, Yv).call(this, !1);
  }
  static createDrawerInstance({
    x: e,
    y: n,
    box: r,
    parent: s,
    isLTR: a
  }) {
    return new PL(e, n, r, s.scale, this._defaultDrawingOptions.thickness / 2, a, 1e-3);
  }
  static _getDrawingTarget(e, {
    target: n
  }) {
    return n.closest(".textLayer");
  }
  static _getPointerCoords({
    x: e,
    y: n
  }) {
    return [e, n];
  }
  static _addDrawingListeners(e, n) {
    e.classList.add("free"), n.addEventListener("abort", () => e.classList.remove("free"), {
      once: !0
    }), window.addEventListener("blur", () => this._endDraw(null), {
      signal: n
    }), window.addEventListener("pointerdown", Ge, {
      capture: !0,
      passive: !1,
      signal: n
    });
  }
  static _endDrawingSession(e = !1) {
    return this.endDrawing(e);
  }
  createDrawingOptions({
    color: e,
    opacity: n,
    thickness: r
  }) {
    const {
      _defaultDrawingOptions: s,
      _DEFAULT_OPACITY: a
    } = Bn;
    this._drawingOptions = Bn.getDefaultDrawingOptions({
      fill: V.makeHexColor(...e),
      "fill-opacity": n || a,
      thickness: r || s.thickness
    });
  }
  static deserializeDraw(e, n, r, s, a, l, c) {
    const {
      quadPoints: u
    } = l;
    if (u) {
      const v = [];
      for (let b = 0, E = u.length; b < E; b += 8)
        v.push({
          x: (u[b] - e) / r,
          y: 1 - (u[b + 1] - n) / s,
          width: (u[b + 2] - u[b]) / r,
          height: (u[b + 1] - u[b + 5]) / s
        });
      return S1.build(v, c.direction === "ltr");
    }
    const h = l.thickness || this._defaultDrawingOptions.thickness, d = (l.inkLists || l.outlines.points)[0], f = new y_(d[0] - e, s - (d[1] - n), [0, 0, r, s], 1, h / 2, !0, 1e-3);
    for (let v = 0, b = d.length; v < b; v += 2)
      f.add(d[v] - e, s - (d[v + 1] - n));
    const g = f.getOutlines();
    return g.buildFocusOutline(h), g;
  }
  static async deserialize(e, n, r) {
    let s = null;
    if (e instanceof FM) {
      const {
        data: {
          quadPoints: l,
          rect: c,
          rotation: u,
          id: h,
          color: d,
          opacity: f,
          popupRef: g,
          richText: v,
          contentsObj: b,
          creationDate: E,
          modificationDate: w
        },
        parent: {
          page: {
            pageNumber: A
          }
        }
      } = e;
      s = e = {
        annotationType: vt.HIGHLIGHT,
        color: Array.from(d),
        opacity: f,
        quadPoints: l,
        pageIndex: A - 1,
        rect: c.slice(0),
        rotation: u,
        annotationElementId: h,
        id: h,
        deleted: !1,
        popupRef: g,
        richText: v,
        comment: (b == null ? void 0 : b.str) || null,
        creationDate: E,
        modificationDate: w
      };
    } else if (e instanceof g_) {
      const {
        data: {
          inkLists: l,
          rect: c,
          rotation: u,
          id: h,
          color: d,
          borderStyle: {
            rawWidth: f
          },
          popupRef: g,
          richText: v,
          contentsObj: b,
          creationDate: E,
          modificationDate: w
        },
        parent: {
          page: {
            pageNumber: A
          }
        }
      } = e;
      s = e = {
        annotationType: vt.HIGHLIGHT,
        color: Array.from(d),
        thickness: f,
        inkLists: l,
        pageIndex: A - 1,
        rect: c.slice(0),
        rotation: u,
        annotationElementId: h,
        id: h,
        deleted: !1,
        popupRef: g,
        richText: v,
        comment: (b == null ? void 0 : b.str) || null,
        creationDate: E,
        modificationDate: w
      };
    }
    const a = await super.deserialize(e, n, r);
    return a._initialData = s, e.comment && a.setCommentData(e), a;
  }
  serialize(e = !1) {
    if (this.isEmpty() || e)
      return null;
    if (this.deleted)
      return this.serializeDeleted();
    const n = super.serialize(e);
    return Object.assign(n, {
      color: qt._colorManager.convert(this._uiManager.getNonHCMColor(this.color)),
      opacity: this.opacity,
      thickness: this._drawingOptions.thickness,
      quadPoints: this._drawOutlines.serializeQuadPoints(this.pageTranslation, this.pageDimensions),
      outlines: this._drawOutlines.serialize(n.rect, this._drawRotation)
    }), this.addComment(n), this.annotationElementId && !y(this, Vi, oI).call(this, n) ? null : (n.id = this.annotationElementId, n);
  }
  renderAnnotationElement(e) {
    return this.deleted ? (e.hide(), null) : (e.updateEdited({
      rect: this.getPDFRect(),
      popup: this.comment
    }), null);
  }
};
of = new WeakMap(), uy = new WeakMap(), hy = new WeakMap(), dy = new WeakMap(), fy = new WeakMap(), af = new WeakMap(), Vi = new WeakSet(), _1 = function([e, n]) {
  const [r, s, a, l] = this._drawOutlines.box;
  return [(e - r) / a, (n - s) / l];
}, sI = function(e) {
  Bn._keyboardManager.exec(this, e);
}, Yv = function(e) {
  if (!o(this, of))
    return;
  const n = window.getSelection();
  e ? n.setPosition(o(this, of), o(this, uy)) : n.setPosition(o(this, hy), o(this, dy));
}, oI = function(e) {
  const {
    color: n
  } = this._initialData;
  return this.hasEditedComment || e.color.some((r, s) => r !== n[s]);
}, D(Bn, "_DEFAULT_OPACITY", 1), D(Bn, "_DEFAULT_THICKNESS", 12), D(Bn, "_defaultDrawingOptions", null), D(Bn, "_type", "highlight"), D(Bn, "_editorType", vt.HIGHLIGHT);
let W0 = Bn;
var lf, kw, Tw, Pw, sl, py, _u, vr, Kv, qv, aI;
const Zi = class Zi {
  constructor(t, e, n) {
    m(this, vr);
    m(this, sl);
    m(this, py);
    m(this, _u);
    p(this, sl, [t, e, n]), p(this, py, p(this, _u, n));
  }
  add(t, e, n) {
    const r = o(this, sl), s = r.at(-1);
    n = n > s ? n : s + o(Zi, Pw), r.push(t, e, n);
    const a = y(this, vr, Kv).call(this, n - o(Zi, lf), !0), l = y(this, vr, qv).call(this, o(this, _u) - o(Zi, lf));
    return l >= r.length / 2 && (r.copyWithin(0, l), r.length -= l), a;
  }
  get pendingPoints() {
    return y(this, vr, Kv).call(this, 1 / 0, !1);
  }
  end() {
    return y(this, vr, Kv).call(this, 1 / 0, !0);
  }
};
lf = new WeakMap(), kw = new WeakMap(), Tw = new WeakMap(), Pw = new WeakMap(), sl = new WeakMap(), py = new WeakMap(), _u = new WeakMap(), vr = new WeakSet(), Kv = function(t, e) {
  const n = o(this, sl), r = o(this, py), s = n.at(-1), a = [], l = o(this, _u);
  for (let c = y(this, vr, qv).call(this, l) + 3; c < n.length; c += 3) {
    const u = n[c - 1], h = n[c + 2] - u, d = Math.min(Math.ceil(h / o(Zi, kw)), o(Zi, Tw));
    for (let f = 1; f <= d; f++) {
      const g = f === d ? n[c + 2] : u + h * f / d;
      if (g <= l)
        continue;
      if (g > t)
        return a;
      const v = Math.min(o(Zi, lf), g - r, s - g);
      y(this, vr, aI).call(this, g - v, g + v, a), e && p(this, _u, g);
    }
  }
  return a;
}, qv = function(t) {
  const e = o(this, sl);
  let n = 0, r = e.length / 3 - 1;
  for (; n < r; ) {
    const s = n + r + 1 >> 1;
    e[3 * s + 2] <= t ? n = s : r = s - 1;
  }
  return 3 * n;
}, aI = function(t, e, n) {
  const r = o(this, sl), s = y(this, vr, qv).call(this, t);
  let a = 0, l = 0, c = 0;
  for (let u = s; u < r.length - 3 && r[u + 2] < e; u += 3) {
    const h = r[u], d = r[u + 1], f = r[u + 2], g = r[u + 5], v = Math.max(f, t), b = Math.min(g, e);
    if (b <= v)
      continue;
    const E = b - v, w = (v + b - 2 * f) / (g - f);
    a += E * (h + w * (r[u + 3] - h) / 2), l += E * (d + w * (r[u + 4] - d) / 2), c += E;
  }
  c === 0 ? n.push(r[s], r[s + 1]) : n.push(a / c, l / c);
}, m(Zi, lf, 10), m(Zi, kw, 1e3 / 180), m(Zi, Tw, 100), m(Zi, Pw, 1e-3);
let x1 = Zi;
function Go(i, t) {
  return `${it.svgRound(i[t])} ${it.svgRound(i[t + 1])}`;
}
function lI(i, t, e) {
  for (let n = e, r = t.length; n < r; n += 6)
    i.push(`C${Go(t, n)} ${Go(t, n + 2)} ${Go(t, n + 4)}`);
}
function Qv(i) {
  const t = `M${Go(i, 4)}`;
  if (i.length === 6)
    return `${t}Z`;
  if (i.length === 12 && isNaN(i[6]))
    return `${t}L${Go(i, 10)}`;
  const e = [t];
  return lI(e, i, 6), e.join("");
}
var jr, xu, dn, Pn, Cu, Ur, cf, Hr, uf, hf, Ii, Ms, ku, Tu, Pu, jt, C1, k1, Zv, T1, P1, M1, I1, D1, O1;
class ML {
  constructor(t, e, n, r, s, a, l) {
    m(this, jt);
    m(this, jr, new Float64Array(6));
    m(this, xu, new Float64Array(2));
    m(this, dn);
    m(this, Pn);
    m(this, Cu);
    m(this, Ur, null);
    m(this, cf);
    m(this, Hr);
    m(this, uf, 1);
    m(this, hf, new Float64Array(2));
    m(this, Ii, "");
    m(this, Ms, 0);
    m(this, ku, new My());
    m(this, Tu);
    m(this, Pu);
    p(this, Tu, n), p(this, Pu, r), p(this, Cu, s), p(this, cf, a), p(this, Pn, []), y(this, jt, C1).call(this, t, e, l);
  }
  updateProperty(t, e) {
    t === "stroke-width" && p(this, cf, e);
  }
  isEmpty() {
    var t;
    return !((t = o(this, Pn)) != null && t.length);
  }
  isCancellable() {
    return o(this, uf) <= 5;
  }
  add(t, e, n) {
    return y(this, jt, Zv).call(this, t, e, n), {
      path: {
        d: y(this, jt, O1).call(this)
      }
    };
  }
  addPoints(t, e) {
    for (let n = 0, r = t.length; n < r; n += 2)
      y(this, jt, Zv).call(this, t[n], t[n + 1], e == null ? void 0 : e[n / 2]);
    return {
      path: {
        d: y(this, jt, O1).call(this)
      }
    };
  }
  end(t, e, n) {
    return o(this, dn) && t !== void 0 && y(this, jt, Zv).call(this, t, e, n), y(this, jt, D1).call(this), {
      path: {
        d: o(this, Ii)
      }
    };
  }
  startNew(t, e, n, r, s, a) {
    p(this, Tu, n), p(this, Pu, r), p(this, Cu, s);
    const l = o(this, Pn).at(-1);
    return l && (l.line = new Float32Array(l.line), l.points = new Float32Array(l.points)), y(this, jt, C1).call(this, t, e, a), null;
  }
  getLastElement() {
    return o(this, Pn).at(-1);
  }
  setLastElement(t) {
    return o(this, Pn) ? (o(this, Pn).push(t), p(this, Ii, o(this, Ii) + Qv(t.line)), {
      path: {
        d: o(this, Ii)
      }
    }) : o(this, ku).setLastElement(t);
  }
  removeLastElement() {
    return o(this, Pn) ? (p(this, dn, p(this, Hr, p(this, Ur, null))), o(this, Pn).pop(), p(this, Ii, o(this, Pn).map(({
      line: t
    }) => Qv(t)).join("")), {
      path: {
        d: o(this, Ii)
      }
    }) : o(this, ku).removeLastElement();
  }
  getOutlines(t, e, n, r) {
    y(this, jt, D1).call(this);
    const s = o(this, Pn).at(-1);
    return s.line = new Float32Array(s.line), s.points = new Float32Array(s.points), o(this, ku).build(o(this, Pn), t, e, n, o(this, Cu), o(this, cf), r), p(this, jr, null), p(this, dn, null), p(this, Pn, null), p(this, Ii, null), o(this, ku);
  }
  get defaultSVGProperties() {
    return {
      root: {
        viewBox: "0 0 10000 10000"
      },
      rootClass: {
        draw: !0
      },
      bbox: [0, 0, 1, 1]
    };
  }
}
jr = new WeakMap(), xu = new WeakMap(), dn = new WeakMap(), Pn = new WeakMap(), Cu = new WeakMap(), Ur = new WeakMap(), cf = new WeakMap(), Hr = new WeakMap(), uf = new WeakMap(), hf = new WeakMap(), Ii = new WeakMap(), Ms = new WeakMap(), ku = new WeakMap(), Tu = new WeakMap(), Pu = new WeakMap(), jt = new WeakSet(), C1 = function(t, e, n) {
  [t, e] = y(this, jt, k1).call(this, t, e);
  const r = p(this, dn, [NaN, NaN, NaN, NaN, t, e]);
  p(this, Hr, [t, e]), o(this, Pn).push({
    line: r,
    points: o(this, Hr)
  }), o(this, jr).set(r, 0), p(this, Ms, 0), p(this, uf, 1), o(this, hf).set(o(this, xu)), p(this, Ur, n === void 0 ? null : new x1(t, e, n));
}, k1 = function(t, e) {
  return it._normalizePoint(t, e, o(this, Tu), o(this, Pu), o(this, Cu), o(this, xu));
}, Zv = function(t, e, n) {
  [t, e] = y(this, jt, k1).call(this, t, e);
  const [r, s] = o(this, hf);
  y(this, jt, T1).call(this, t, e, r, s) || (Nt(this, uf)._++, o(this, hf).set(o(this, xu))), o(this, Ur) ? y(this, jt, P1).call(this, o(this, Ur).add(t, e, n)) : y(this, jt, M1).call(this, t, e);
}, T1 = function(t, e, n, r) {
  return Math.hypot(o(this, Tu) * (t - n), o(this, Pu) * (e - r)) <= 2;
}, P1 = function(t) {
  for (let e = 0, n = t.length; e < n; e += 2)
    y(this, jt, M1).call(this, t[e], t[e + 1]);
}, M1 = function(t, e) {
  const [, , n, r, s, a] = o(this, jr);
  y(this, jt, T1).call(this, t, e, s, a) || (o(this, Hr).push(t, e), isNaN(n) ? o(this, dn).push(NaN, NaN, NaN, NaN, t, e) : (isNaN(o(this, jr)[0]) && o(this, dn).splice(6, 6), it.createBezierPoints(n, r, s, a, t, e, o(this, dn))), o(this, jr).copyWithin(0, 2), o(this, jr)[4] = t, o(this, jr)[5] = e);
}, I1 = function() {
  const t = o(this, dn);
  if (o(this, Hr).length < 6 || o(this, Ms) === t.length)
    return;
  const e = [o(this, Ii)];
  o(this, Ms) === 0 && (e.push(`M${Go(t, 4)}`), p(this, Ms, 6)), lI(e, t, o(this, Ms)), p(this, Ii, e.join("")), p(this, Ms, t.length);
}, D1 = function() {
  if (o(this, dn)) {
    if (o(this, Ur) && (y(this, jt, P1).call(this, o(this, Ur).end()), p(this, Ur, null)), o(this, Hr).length < 6)
      p(this, Ii, o(this, Ii) + Qv(o(this, dn)));
    else {
      const [, , t, e, n, r] = o(this, jr);
      it.createBezierPoints(t, e, n, r, n, r, o(this, dn)), y(this, jt, I1).call(this);
    }
    p(this, dn, p(this, Hr, null));
  }
}, O1 = function() {
  var n;
  y(this, jt, I1).call(this);
  const t = [o(this, Ii)];
  o(this, Ms) === 0 && (t.push(`M${Go(o(this, dn), 4)}`), o(this, Hr).length === 4 && t.push(`L${Go(o(this, dn), 10)}`));
  let e = (n = o(this, Ur)) == null ? void 0 : n.pendingPoints;
  e != null && e.length || (e = o(this, xu));
  for (let r = 0, s = e.length; r < s; r += 2)
    t.push(`L${Go(e, r)}`);
  return t.join("");
};
var jn, gy, my, Di, Is, Ds, df, ff, Mu, pn, Qs, cI, uI, hI;
class My extends it {
  constructor() {
    super(...arguments);
    m(this, pn);
    m(this, jn);
    m(this, gy, 0);
    m(this, my);
    m(this, Di);
    m(this, Is);
    m(this, Ds);
    m(this, df);
    m(this, ff);
    m(this, Mu);
  }
  build(e, n, r, s, a, l, c) {
    p(this, Is, n), p(this, Ds, r), p(this, df, s), p(this, ff, a), p(this, Mu, l), p(this, my, c ?? 0), p(this, Di, e), y(this, pn, uI).call(this);
  }
  get thickness() {
    return o(this, Mu);
  }
  setLastElement(e) {
    return o(this, Di).push(e), {
      path: {
        d: this.toSVGPath()
      }
    };
  }
  removeLastElement() {
    return o(this, Di).pop(), {
      path: {
        d: this.toSVGPath()
      }
    };
  }
  toSVGPath() {
    return o(this, Di).map(({
      line: e
    }) => Qv(e)).join("");
  }
  serialize([e, n, r, s], a) {
    const l = [], c = [], [u, h, d, f] = y(this, pn, cI).call(this);
    let g, v, b, E, w, A, S, x, T;
    switch (o(this, ff)) {
      case 0:
        T = it._rescale, g = e, v = n + s, b = r, E = -s, w = e + u * r, A = n + (1 - h - f) * s, S = e + (u + d) * r, x = n + (1 - h) * s;
        break;
      case 90:
        T = it._rescaleAndSwap, g = e, v = n, b = r, E = s, w = e + h * r, A = n + u * s, S = e + (h + f) * r, x = n + (u + d) * s;
        break;
      case 180:
        T = it._rescale, g = e + r, v = n, b = -r, E = s, w = e + (1 - u - d) * r, A = n + h * s, S = e + (1 - u) * r, x = n + (h + f) * s;
        break;
      case 270:
        T = it._rescaleAndSwap, g = e + r, v = n + s, b = -r, E = -s, w = e + (1 - h - f) * r, A = n + (1 - u - d) * s, S = e + (1 - h) * r, x = n + (1 - u) * s;
        break;
    }
    for (const {
      line: k,
      points: P
    } of o(this, Di))
      l.push(T(k, g, v, b, E, a ? new Array(k.length) : null)), c.push(T(P, g, v, b, E, a ? new Array(P.length) : null));
    return {
      lines: l,
      points: c,
      rect: [w, A, S, x]
    };
  }
  static deserialize(e, n, r, s, a, {
    paths: {
      lines: l,
      points: c
    },
    rotation: u,
    thickness: h
  }) {
    const d = [];
    let f, g, v, b, E;
    switch (u) {
      case 0:
        E = it._rescale, f = -e / r, g = n / s + 1, v = 1 / r, b = -1 / s;
        break;
      case 90:
        E = it._rescaleAndSwap, f = -n / s, g = -e / r, v = 1 / s, b = 1 / r;
        break;
      case 180:
        E = it._rescale, f = e / r + 1, g = -n / s, v = -1 / r, b = 1 / s;
        break;
      case 270:
        E = it._rescaleAndSwap, f = n / s + 1, g = e / r + 1, v = -1 / s, b = -1 / r;
        break;
    }
    if (!l) {
      l = [];
      for (const A of c) {
        const S = A.length;
        if (S === 2) {
          l.push(new Float32Array([NaN, NaN, NaN, NaN, A[0], A[1]]));
          continue;
        }
        if (S === 4) {
          l.push(new Float32Array([NaN, NaN, NaN, NaN, A[0], A[1], NaN, NaN, NaN, NaN, A[2], A[3]]));
          continue;
        }
        const x = new Float32Array(3 * S);
        l.push(x);
        let [T, k, P, _] = A.subarray(0, 4);
        x.set([NaN, NaN, NaN, NaN, T, k], 0);
        for (let C = 4; C <= S; C += 2) {
          const M = Math.min(C, S - 2), R = A[M], N = A[M + 1];
          x.set(it.createBezierPoints(T, k, P, _, R, N), (C - 2) * 3), [T, k, P, _] = [P, _, R, N];
        }
      }
    }
    for (let A = 0, S = l.length; A < S; A++)
      d.push({
        line: E(l[A].map((x) => x ?? NaN), f, g, v, b),
        points: E(c[A].map((x) => x ?? NaN), f, g, v, b)
      });
    const w = new this.prototype.constructor();
    return w.build(d, r, s, 1, u, h, a), w;
  }
  get box() {
    return o(this, jn);
  }
  updateProperty(e, n) {
    return e === "stroke-width" ? y(this, pn, hI).call(this, n) : null;
  }
  updateParentDimensions([e, n], r) {
    const [s, a] = y(this, pn, Qs).call(this);
    p(this, Is, e), p(this, Ds, n), p(this, df, r);
    const [l, c] = y(this, pn, Qs).call(this), u = l - s, h = c - a, d = o(this, jn);
    return d[0] -= u, d[1] -= h, d[2] += 2 * u, d[3] += 2 * h, d;
  }
  updateRotation(e) {
    return p(this, gy, e), {
      path: {
        transform: this.rotationTransform
      }
    };
  }
  get viewBox() {
    return o(this, jn).map(it.svgRound).join(" ");
  }
  get defaultProperties() {
    const [e, n] = o(this, jn);
    return {
      root: {
        viewBox: this.viewBox
      },
      path: {
        "transform-origin": `${it.svgRound(e)} ${it.svgRound(n)}`
      }
    };
  }
  get rotationTransform() {
    const [, , e, n] = o(this, jn);
    let r = 0, s = 0, a = 0, l = 0, c = 0, u = 0;
    switch (o(this, gy)) {
      case 90:
        s = n / e, a = -e / n, c = e;
        break;
      case 180:
        r = -1, l = -1, c = e, u = n;
        break;
      case 270:
        s = -n / e, a = e / n, u = n;
        break;
      default:
        return "";
    }
    return `matrix(${r} ${s} ${a} ${l} ${it.svgRound(c)} ${it.svgRound(u)})`;
  }
  getPathResizingSVGProperties([e, n, r, s]) {
    const [a, l] = y(this, pn, Qs).call(this), [c, u, h, d] = o(this, jn);
    if (Math.abs(h - a) <= it.PRECISION || Math.abs(d - l) <= it.PRECISION) {
      const E = e + r / 2 - (c + h / 2), w = n + s / 2 - (u + d / 2);
      return {
        path: {
          "transform-origin": `${it.svgRound(e)} ${it.svgRound(n)}`,
          transform: `${this.rotationTransform} translate(${E} ${w})`
        }
      };
    }
    const f = (r - 2 * a) / (h - 2 * a), g = (s - 2 * l) / (d - 2 * l), v = h / r, b = d / s;
    return {
      path: {
        "transform-origin": `${it.svgRound(c)} ${it.svgRound(u)}`,
        transform: `${this.rotationTransform} scale(${v} ${b}) translate(${it.svgRound(a)} ${it.svgRound(l)}) scale(${f} ${g}) translate(${it.svgRound(-a)} ${it.svgRound(-l)})`
      }
    };
  }
  getPathResizedSVGProperties([e, n, r, s]) {
    const [a, l] = y(this, pn, Qs).call(this), c = o(this, jn), [u, h, d, f] = c;
    if (c[0] = e, c[1] = n, c[2] = r, c[3] = s, Math.abs(d - a) <= it.PRECISION || Math.abs(f - l) <= it.PRECISION) {
      const w = e + r / 2 - (u + d / 2), A = n + s / 2 - (h + f / 2);
      for (const {
        line: S,
        points: x
      } of o(this, Di))
        it._translate(S, w, A, S), it._translate(x, w, A, x);
      return {
        root: {
          viewBox: this.viewBox
        },
        path: {
          "transform-origin": `${it.svgRound(e)} ${it.svgRound(n)}`,
          transform: this.rotationTransform || null,
          d: this.toSVGPath()
        }
      };
    }
    const g = (r - 2 * a) / (d - 2 * a), v = (s - 2 * l) / (f - 2 * l), b = -g * (u + a) + e + a, E = -v * (h + l) + n + l;
    if (g !== 1 || v !== 1 || b !== 0 || E !== 0)
      for (const {
        line: w,
        points: A
      } of o(this, Di))
        it._rescale(w, b, E, g, v, w), it._rescale(A, b, E, g, v, A);
    return {
      root: {
        viewBox: this.viewBox
      },
      path: {
        "transform-origin": `${it.svgRound(e)} ${it.svgRound(n)}`,
        transform: this.rotationTransform || null,
        d: this.toSVGPath()
      }
    };
  }
  getPathTranslatedSVGProperties([e, n], r) {
    const [s, a] = r, l = o(this, jn), c = e - l[0], u = n - l[1];
    if (o(this, Is) === s && o(this, Ds) === a)
      for (const {
        line: h,
        points: d
      } of o(this, Di))
        it._translate(h, c, u, h), it._translate(d, c, u, d);
    else {
      const h = o(this, Is) / s, d = o(this, Ds) / a;
      p(this, Is, s), p(this, Ds, a);
      for (const {
        line: f,
        points: g
      } of o(this, Di))
        it._rescale(f, c, u, h, d, f), it._rescale(g, c, u, h, d, g);
      l[2] *= h, l[3] *= d;
    }
    return l[0] = e, l[1] = n, {
      root: {
        viewBox: this.viewBox
      },
      path: {
        d: this.toSVGPath(),
        "transform-origin": `${it.svgRound(e)} ${it.svgRound(n)}`
      }
    };
  }
  get defaultSVGProperties() {
    const e = o(this, jn);
    return {
      root: {
        viewBox: this.viewBox
      },
      rootClass: {
        draw: !0
      },
      path: {
        d: this.toSVGPath(),
        "transform-origin": `${it.svgRound(e[0])} ${it.svgRound(e[1])}`,
        transform: this.rotationTransform || null
      },
      bbox: e
    };
  }
}
jn = new WeakMap(), gy = new WeakMap(), my = new WeakMap(), Di = new WeakMap(), Is = new WeakMap(), Ds = new WeakMap(), df = new WeakMap(), ff = new WeakMap(), Mu = new WeakMap(), pn = new WeakSet(), Qs = function(e = o(this, Mu)) {
  const n = o(this, my) + e / 2 * o(this, df);
  return o(this, ff) % 180 === 0 ? [n / o(this, Is), n / o(this, Ds)] : [n / o(this, Ds), n / o(this, Is)];
}, cI = function() {
  const [e, n, r, s] = o(this, jn), [a, l] = y(this, pn, Qs).call(this, 0);
  return [e + a, n + l, r - 2 * a, s - 2 * l];
}, uI = function() {
  const e = p(this, jn, ec.slice());
  for (const {
    line: s
  } of o(this, Di)) {
    if (s.length <= 12) {
      for (let c = 4, u = s.length; c < u; c += 6)
        V.pointBoundingBox(s[c], s[c + 1], e);
      continue;
    }
    let a = s[4], l = s[5];
    for (let c = 6, u = s.length; c < u; c += 6) {
      const [h, d, f, g, v, b] = s.subarray(c, c + 6);
      V.bezierBoundingBox(a, l, h, d, f, g, v, b, e), a = v, l = b;
    }
  }
  const [n, r] = y(this, pn, Qs).call(this);
  e[0] = ee(e[0] - n, 0, 1), e[1] = ee(e[1] - r, 0, 1), e[2] = ee(e[2] + n, 0, 1), e[3] = ee(e[3] + r, 0, 1), e[2] -= e[0], e[3] -= e[1];
}, hI = function(e) {
  const [n, r] = y(this, pn, Qs).call(this);
  p(this, Mu, e);
  const [s, a] = y(this, pn, Qs).call(this), [l, c] = [s - n, a - r], u = o(this, jn);
  return u[0] -= l, u[1] -= c, u[2] += 2 * l, u[3] += 2 * c, u;
};
class lA extends m_ {
  constructor(t) {
    super(), this._viewParameters = t, super.updateProperties({
      fill: "none",
      stroke: qt._defaultLineColor,
      "stroke-opacity": 1,
      "stroke-width": 1,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      "stroke-miterlimit": 10
    });
  }
  updateSVGProperty(t, e) {
    t === "stroke-width" && (e ?? (e = this["stroke-width"]), e *= this._viewParameters.realScale), super.updateSVGProperty(t, e);
  }
  clone() {
    const t = new lA(this._viewParameters);
    return t.updateAll(this), t;
  }
}
var Mw, dI;
const bh = class bh extends cg {
  constructor(e) {
    super({
      ...e,
      name: "inkEditor"
    });
    m(this, Mw);
    this._willKeepAspectRatio = !0, this.defaultL10nId = "pdfjs-editor-ink-editor";
  }
  static initialize(e, n) {
    qt.initialize(e, n), this._defaultDrawingOptions = new lA(n.viewParameters);
  }
  static getDefaultDrawingOptions(e) {
    const n = this._defaultDrawingOptions.clone();
    return n.updateProperties(e), n;
  }
  static get supportMultipleDrawings() {
    return !0;
  }
  static get typesMap() {
    return G(this, "typesMap", /* @__PURE__ */ new Map([[Tt.INK_THICKNESS, "stroke-width"], [Tt.INK_COLOR, "stroke"], [Tt.INK_OPACITY, "stroke-opacity"]]));
  }
  static createDrawerInstance({
    x: e,
    y: n,
    box: [, , r, s],
    rotation: a,
    timeStamp: l
  }) {
    return new ML(e, n, r, s, a, this._defaultDrawingOptions["stroke-width"], l);
  }
  static deserializeDraw(e, n, r, s, a, l) {
    return My.deserialize(e, n, r, s, a, l);
  }
  static async deserialize(e, n, r) {
    let s = null;
    if (e instanceof g_) {
      const {
        data: {
          inkLists: l,
          rect: c,
          rotation: u,
          id: h,
          color: d,
          opacity: f,
          borderStyle: {
            rawWidth: g
          },
          popupRef: v,
          richText: b,
          contentsObj: E,
          creationDate: w,
          modificationDate: A
        },
        parent: {
          page: {
            pageNumber: S
          }
        }
      } = e;
      s = e = {
        annotationType: vt.INK,
        color: Array.from(d),
        thickness: g,
        opacity: f,
        paths: {
          points: l
        },
        boxes: null,
        pageIndex: S - 1,
        rect: c.slice(0),
        rotation: u,
        annotationElementId: h,
        id: h,
        deleted: !1,
        popupRef: v,
        richText: b,
        comment: (E == null ? void 0 : E.str) || null,
        creationDate: w,
        modificationDate: A
      };
    }
    const a = await super.deserialize(e, n, r);
    return a._initialData = s, e.comment && a.setCommentData(e), a;
  }
  get toolbarButtons() {
    return this._colorPicker || (this._colorPicker = new $0(this)), [["colorPicker", this._colorPicker]];
  }
  get colorType() {
    return Tt.INK_COLOR;
  }
  get colorAndOpacityType() {
    return Tt.INK_COLOR_AND_OPACITY;
  }
  get opacityType() {
    return Tt.INK_OPACITY;
  }
  updateParams(e, n) {
    if (e === Tt.INK_COLOR_AND_OPACITY) {
      this._updateColorAndOpacity(n.color, n.opacity);
      return;
    }
    super.updateParams(e, n);
  }
  static updateDefaultParams(e, n) {
    if (e === Tt.INK_COLOR_AND_OPACITY) {
      super.updateDefaultParams(Tt.INK_COLOR, n.color), super.updateDefaultParams(Tt.INK_OPACITY, n.opacity);
      return;
    }
    super.updateDefaultParams(e, n);
  }
  get color() {
    return this._drawingOptions.stroke;
  }
  get opacity() {
    return this._drawingOptions["stroke-opacity"];
  }
  onScaleChanging() {
    if (!this.parent)
      return;
    super.onScaleChanging();
    const {
      _drawId: e,
      _drawingOptions: n,
      parent: r
    } = this;
    n.updateSVGProperty("stroke-width"), r.drawLayer.updateProperties(e, n.toSVGProperties());
  }
  static onScaleChangingWhenDrawing() {
    const e = this._currentParent;
    e && (super.onScaleChangingWhenDrawing(), this._defaultDrawingOptions.updateSVGProperty("stroke-width"), e.drawLayer.updateProperties(this._currentDrawId, this._defaultDrawingOptions.toSVGProperties()));
  }
  createDrawingOptions({
    color: e,
    thickness: n,
    opacity: r
  }) {
    this._drawingOptions = bh.getDefaultDrawingOptions({
      stroke: V.makeHexColor(...e),
      "stroke-width": n,
      "stroke-opacity": r
    });
  }
  serialize(e = !1) {
    if (this.isEmpty())
      return null;
    if (this.deleted)
      return this.serializeDeleted();
    const {
      lines: n,
      points: r
    } = this.serializeDraw(e), {
      _drawingOptions: {
        stroke: s,
        "stroke-opacity": a,
        "stroke-width": l
      }
    } = this, c = Object.assign(super.serialize(e), {
      color: qt._colorManager.convert(s),
      opacity: a,
      thickness: l,
      paths: {
        lines: n,
        points: r
      }
    });
    return this.addComment(c), e ? (c.isCopy = !0, c) : this.annotationElementId && !y(this, Mw, dI).call(this, c) ? null : (c.id = this.annotationElementId, c);
  }
  renderAnnotationElement(e) {
    if (this.deleted)
      return e.hide(), null;
    const {
      points: n,
      rect: r
    } = this.serializeDraw(!1);
    return e.updateEdited({
      rect: r,
      thickness: this._drawingOptions["stroke-width"],
      points: n,
      popup: this.comment
    }), null;
  }
};
Mw = new WeakSet(), dI = function(e) {
  const {
    color: n,
    thickness: r,
    opacity: s,
    pageIndex: a
  } = this._initialData;
  return this.hasEditedComment || this._hasBeenMoved || this._hasBeenResized || e.color.some((l, c) => l !== n[c]) || e.thickness !== r || e.opacity !== s || e.pageIndex !== a;
}, D(bh, "_type", "ink"), D(bh, "_editorType", vt.INK), D(bh, "_defaultDrawingOptions", null);
let R1 = bh;
class L1 extends My {
  toSVGPath() {
    let t = super.toSVGPath();
    return t.endsWith("Z") || (t += "Z"), t;
  }
}
const nv = 8, qf = 3;
var Iu, Ut, F1, $r, fI, pI, N1, Jv, gI, mI, yI, B1, z1, vI;
class $o {
  static extractContoursFromText(t, {
    fontFamily: e,
    fontStyle: n,
    fontWeight: r
  }, s, a, l, c) {
    let u = new OffscreenCanvas(1, 1), h = u.getContext("2d", {
      alpha: !1
    });
    const d = 200, f = h.font = `${n} ${r} ${d}px ${e}`, {
      actualBoundingBoxLeft: g,
      actualBoundingBoxRight: v,
      actualBoundingBoxAscent: b,
      actualBoundingBoxDescent: E,
      fontBoundingBoxAscent: w,
      fontBoundingBoxDescent: A,
      width: S
    } = h.measureText(t), x = 1.5, T = Math.ceil(Math.max(Math.abs(g) + Math.abs(v) || 0, S) * x), k = Math.ceil(Math.max(Math.abs(b) + Math.abs(E) || d, Math.abs(w) + Math.abs(A) || d) * x);
    u = new OffscreenCanvas(T, k), h = u.getContext("2d", {
      alpha: !0,
      willReadFrequently: !0
    }), h.font = f, h.filter = "grayscale(1)", h.fillStyle = "white", h.fillRect(0, 0, T, k), h.fillStyle = "black", h.fillText(t, T * (x - 1) / 2, k * (3 - x) / 2);
    const P = y(this, Ut, B1).call(this, h.getImageData(0, 0, T, k).data), _ = y(this, Ut, yI).call(this, P), C = y(this, Ut, z1).call(this, _), M = y(this, Ut, N1).call(this, P, T, k, C);
    return this.processDrawnLines({
      lines: {
        curves: M,
        width: T,
        height: k
      },
      pageWidth: s,
      pageHeight: a,
      rotation: l,
      innerMargin: c,
      mustSmooth: !0,
      areContours: !0
    });
  }
  static process(t, e, n, r, s) {
    const [a, l, c] = y(this, Ut, vI).call(this, t), [u, h] = y(this, Ut, mI).call(this, a, l, c, Math.hypot(l, c) * o(this, Iu).sigmaSFactor, o(this, Iu).sigmaR, o(this, Iu).kernelSize), d = y(this, Ut, z1).call(this, h), f = y(this, Ut, N1).call(this, u, l, c, d);
    return this.processDrawnLines({
      lines: {
        curves: f,
        width: l,
        height: c
      },
      pageWidth: e,
      pageHeight: n,
      rotation: r,
      innerMargin: s,
      mustSmooth: !0,
      areContours: !0
    });
  }
  static processDrawnLines({
    lines: t,
    pageWidth: e,
    pageHeight: n,
    rotation: r,
    innerMargin: s,
    mustSmooth: a,
    areContours: l
  }) {
    r % 180 !== 0 && ([e, n] = [n, e]);
    const {
      curves: c,
      width: u,
      height: h
    } = t, d = t.thickness ?? 0, f = [], g = Math.min(e / u, n / h), v = g / e, b = g / n, E = [];
    for (const {
      points: A
    } of c) {
      const S = a ? y(this, Ut, gI).call(this, A) : A;
      if (!S)
        continue;
      E.push(S);
      const x = S.length, T = new Float32Array(x), k = new Float32Array(3 * (x === 2 ? 2 : x - 2));
      if (f.push({
        line: k,
        points: T
      }), x === 2) {
        T[0] = S[0] * v, T[1] = S[1] * b, k.set([NaN, NaN, NaN, NaN, T[0], T[1]], 0);
        continue;
      }
      let [P, _, C, M] = S;
      P *= v, _ *= b, C *= v, M *= b, T.set([P, _, C, M], 0), k.set([NaN, NaN, NaN, NaN, P, _], 0);
      for (let R = 4; R < x; R += 2) {
        const N = T[R] = S[R] * v, H = T[R + 1] = S[R + 1] * b;
        k.set(it.createBezierPoints(P, _, C, M, N, H), (R - 2) * 3), [P, _, C, M] = [C, M, N, H];
      }
    }
    if (f.length === 0)
      return null;
    const w = l ? new L1() : new My();
    return w.build(f, e, n, 1, r, l ? 0 : d, s), {
      outline: w,
      newCurves: E,
      areContours: l,
      thickness: d,
      width: u,
      height: h
    };
  }
  static async compressSignature({
    outlines: t,
    areContours: e,
    thickness: n,
    width: r,
    height: s
  }) {
    let a = 1 / 0, l = -1 / 0, c = 0;
    for (const A of t) {
      c += A.length;
      for (let S = 2, x = A.length; S < x; S++) {
        const T = A[S] - A[S - 2];
        a = Math.min(a, T), l = Math.max(l, T);
      }
    }
    let u;
    a >= -128 && l <= 127 ? u = Int8Array : a >= -32768 && l <= 32767 ? u = Int16Array : u = Int32Array;
    const h = t.length, d = nv + qf * h, f = new Uint32Array(d);
    let g = 0;
    f[g++] = d * Uint32Array.BYTES_PER_ELEMENT + (c - 2 * h) * u.BYTES_PER_ELEMENT, f[g++] = 0, f[g++] = r, f[g++] = s, f[g++] = e ? 0 : 1, f[g++] = Math.max(0, Math.floor(n ?? 0)), f[g++] = h, f[g++] = u.BYTES_PER_ELEMENT;
    for (const A of t)
      f[g++] = A.length - 2, f[g++] = A[0], f[g++] = A[1];
    const v = new CompressionStream("deflate-raw"), b = v.writable.getWriter();
    await b.ready, b.write(f);
    const E = u.prototype.constructor;
    for (const A of t) {
      const S = new E(A.length - 2);
      for (let x = 2, T = A.length; x < T; x++)
        S[x - 2] = A[x] - A[x - 2];
      b.write(S);
    }
    return b.close(), (await new Response(v.readable).bytes()).toBase64();
  }
  static async decompressSignature(t) {
    try {
      const e = Uint8Array.fromBase64(t), {
        readable: n,
        writable: r
      } = new DecompressionStream("deflate-raw"), s = r.getWriter();
      await s.ready, s.write(e).then(async () => {
        await s.ready, await s.close();
      }).catch(() => {
      });
      let a = null, l = 0;
      for await (const S of n)
        a || (a = new Uint8Array(new Uint32Array(S.buffer, 0, 4)[0])), a.set(S, l), l += S.length;
      const c = new Uint32Array(a.buffer, 0, a.length >> 2), u = c[1];
      if (u !== 0)
        throw new Error(`Invalid version: ${u}`);
      const h = c[2], d = c[3], f = c[4] === 0, g = c[5], v = c[6], b = c[7], E = [], w = (nv + qf * v) * Uint32Array.BYTES_PER_ELEMENT;
      let A;
      switch (b) {
        case Int8Array.BYTES_PER_ELEMENT:
          A = new Int8Array(a.buffer, w);
          break;
        case Int16Array.BYTES_PER_ELEMENT:
          A = new Int16Array(a.buffer, w);
          break;
        case Int32Array.BYTES_PER_ELEMENT:
          A = new Int32Array(a.buffer, w);
          break;
      }
      l = 0;
      for (let S = 0; S < v; S++) {
        const x = c[qf * S + nv], T = new Float32Array(x + 2);
        E.push(T);
        for (let k = 0; k < qf - 1; k++)
          T[k] = c[qf * S + nv + k + 1];
        for (let k = 0; k < x; k++)
          T[k + 2] = T[k] + A[l++];
      }
      return {
        areContours: f,
        thickness: g,
        outlines: E,
        width: h,
        height: d
      };
    } catch (e) {
      return dt(`decompressSignature: ${e}`), null;
    }
  }
}
Iu = new WeakMap(), Ut = new WeakSet(), F1 = function(t, e, n, r) {
  return n -= t, r -= e, n === 0 ? r > 0 ? 0 : 4 : n === 1 ? r + 6 : 2 - r;
}, $r = new WeakMap(), fI = function(t, e, n, r, s, a, l) {
  const c = y(this, Ut, F1).call(this, n, r, s, a);
  for (let u = 0; u < 8; u++) {
    const h = (-u + c - l + 16) % 8, d = o(this, $r)[2 * h], f = o(this, $r)[2 * h + 1];
    if (t[(n + d) * e + (r + f)] !== 0)
      return h;
  }
  return -1;
}, pI = function(t, e, n, r, s, a, l) {
  const c = y(this, Ut, F1).call(this, n, r, s, a);
  for (let u = 0; u < 8; u++) {
    const h = (u + c + l + 16) % 8, d = o(this, $r)[2 * h], f = o(this, $r)[2 * h + 1];
    if (t[(n + d) * e + (r + f)] !== 0)
      return h;
  }
  return -1;
}, N1 = function(t, e, n, r) {
  const s = t.length, a = new Int32Array(s);
  for (let h = 0; h < s; h++)
    a[h] = t[h] <= r ? 1 : 0;
  for (let h = 1; h < n - 1; h++)
    a[h * e] = a[h * e + e - 1] = 0;
  for (let h = 0; h < e; h++)
    a[h] = a[e * n - 1 - h] = 0;
  let l = 1, c;
  const u = [];
  for (let h = 1; h < n - 1; h++) {
    c = 1;
    for (let d = 1; d < e - 1; d++) {
      const f = h * e + d, g = a[f];
      if (g === 0)
        continue;
      let v = h, b = d;
      if (g === 1 && a[f - 1] === 0)
        l += 1, b -= 1;
      else if (g >= 1 && a[f + 1] === 0)
        l += 1, b += 1, g > 1 && (c = g);
      else {
        g !== 1 && (c = Math.abs(g));
        continue;
      }
      const E = [d, h], w = b === d + 1, A = {
        isHole: w,
        points: E,
        id: l,
        parent: 0
      };
      u.push(A);
      let S;
      for (const R of u)
        if (R.id === c) {
          S = R;
          break;
        }
      S ? S.isHole ? A.parent = w ? S.parent : c : A.parent = w ? c : S.parent : A.parent = w ? c : 0;
      const x = y(this, Ut, fI).call(this, a, e, h, d, v, b, 0);
      if (x === -1) {
        a[f] = -l, a[f] !== 1 && (c = Math.abs(a[f]));
        continue;
      }
      let T = o(this, $r)[2 * x], k = o(this, $r)[2 * x + 1];
      const P = h + T, _ = d + k;
      v = P, b = _;
      let C = h, M = d;
      for (; ; ) {
        const R = y(this, Ut, pI).call(this, a, e, C, M, v, b, 1);
        T = o(this, $r)[2 * R], k = o(this, $r)[2 * R + 1];
        const N = C + T, H = M + k;
        E.push(H, N);
        const Q = C * e + M;
        if (a[Q + 1] === 0 ? a[Q] = -l : a[Q] === 1 && (a[Q] = l), N === h && H === d && C === P && M === _) {
          a[f] !== 1 && (c = Math.abs(a[f]));
          break;
        } else
          v = C, b = M, C = N, M = H;
      }
    }
  }
  return u;
}, Jv = function(t, e, n, r) {
  if (n - e <= 4) {
    for (let P = e; P < n - 2; P += 2)
      r.push(t[P], t[P + 1]);
    return;
  }
  const s = t[e], a = t[e + 1], l = t[n - 4] - s, c = t[n - 3] - a, u = Math.hypot(l, c), h = l / u, d = c / u, f = h * a - d * s, g = c / l, v = 1 / u, b = Math.atan(g), E = Math.cos(b), w = Math.sin(b), A = v * (Math.abs(E) + Math.abs(w)), S = v * (1 - A + A ** 2), x = Math.max(Math.atan(Math.abs(w + E) * S), Math.atan(Math.abs(w - E) * S));
  let T = 0, k = e;
  for (let P = e + 2; P < n - 2; P += 2) {
    const _ = Math.abs(f - h * t[P + 1] + d * t[P]);
    _ > T && (k = P, T = _);
  }
  T > (u * x) ** 2 ? (y(this, Ut, Jv).call(this, t, e, k + 2, r), y(this, Ut, Jv).call(this, t, k, n, r)) : r.push(s, a);
}, gI = function(t) {
  const e = [], n = t.length;
  return y(this, Ut, Jv).call(this, t, 0, n, e), e.push(t[n - 2], t[n - 1]), e.length <= 4 ? null : e;
}, mI = function(t, e, n, r, s, a) {
  const l = new Float32Array(a ** 2), c = -2 * r ** 2, u = a >> 1;
  for (let b = 0; b < a; b++) {
    const E = (b - u) ** 2;
    for (let w = 0; w < a; w++)
      l[b * a + w] = Math.exp((E + (w - u) ** 2) / c);
  }
  const h = new Float32Array(256), d = -2 * s ** 2;
  for (let b = 0; b < 256; b++)
    h[b] = Math.exp(b ** 2 / d);
  const f = t.length, g = new Uint8Array(f), v = new Uint32Array(256);
  for (let b = 0; b < n; b++)
    for (let E = 0; E < e; E++) {
      const w = b * e + E, A = t[w];
      let S = 0, x = 0;
      for (let k = 0; k < a; k++) {
        const P = b + k - u;
        if (!(P < 0 || P >= n))
          for (let _ = 0; _ < a; _++) {
            const C = E + _ - u;
            if (C < 0 || C >= e)
              continue;
            const M = t[P * e + C], R = l[k * a + _] * h[Math.abs(M - A)];
            S += M * R, x += R;
          }
      }
      const T = g[w] = Math.round(S / x);
      v[T]++;
    }
  return [g, v];
}, yI = function(t) {
  const e = new Uint32Array(256);
  for (const n of t)
    e[n]++;
  return e;
}, B1 = function(t) {
  const e = t.length, n = new Uint8ClampedArray(e >> 2);
  let r = -1 / 0, s = 1 / 0;
  for (let l = 0, c = n.length; l < c; l++) {
    const u = n[l] = t[l << 2];
    r = Math.max(r, u), s = Math.min(s, u);
  }
  const a = 255 / (r - s);
  for (let l = 0, c = n.length; l < c; l++)
    n[l] = (n[l] - s) * a;
  return n;
}, z1 = function(t) {
  let e, n = -1 / 0, r = -1 / 0;
  const s = t.findIndex((c) => c !== 0);
  let a = s, l = s;
  for (e = s; e < 256; e++) {
    const c = t[e];
    c > n && (e - a > r && (r = e - a, l = e - 1), n = c, a = e);
  }
  for (e = l - 1; e >= 0 && !(t[e] > t[e + 1]); e--)
    ;
  return e;
}, vI = function(t) {
  const e = t, {
    width: n,
    height: r
  } = t, {
    maxDim: s
  } = o(this, Iu);
  let a = n, l = r;
  if (n > s || r > s) {
    let f = n, g = r, v = Math.log2(Math.max(n, r) / s);
    const b = Math.floor(v);
    v = v === b ? b - 1 : b;
    for (let w = 0; w < v; w++) {
      a = Math.ceil(f / 2), l = Math.ceil(g / 2);
      const A = new OffscreenCanvas(a, l);
      A.getContext("2d").drawImage(t, 0, 0, f, g, 0, 0, a, l), f = a, g = l, t !== e && t.close(), t = A.transferToImageBitmap();
    }
    const E = Math.min(s / a, s / l);
    a = Math.round(a * E), l = Math.round(l * E);
  }
  const u = new OffscreenCanvas(a, l).getContext("2d", {
    willReadFrequently: !0
  });
  u.fillStyle = "white", u.fillRect(0, 0, a, l), u.filter = "grayscale(1)", u.drawImage(t, 0, 0, t.width, t.height, 0, 0, a, l);
  const h = u.getImageData(0, 0, a, l).data;
  return [y(this, Ut, B1).call(this, h), a, l];
}, m($o, Ut), m($o, Iu, {
  maxDim: 512,
  sigmaSFactor: 0.02,
  sigmaR: 25,
  kernelSize: 16
}), m($o, $r, new Int32Array([0, 1, -1, 1, -1, 0, -1, -1, 0, -1, 1, -1, 1, 0, 1, 1]));
class w_ extends m_ {
  constructor() {
    super(), super.updateProperties({
      fill: qt._defaultLineColor,
      "stroke-width": 0
    });
  }
  clone() {
    const t = new w_();
    return t.updateAll(this), t;
  }
}
class A_ extends lA {
  constructor(t) {
    super(t), super.updateProperties({
      stroke: qt._defaultLineColor,
      "stroke-width": 1
    });
  }
  clone() {
    const t = new A_(this._viewParameters);
    return t.updateAll(this), t;
  }
}
var ol, Os, al, Du, pf;
const mi = class mi extends cg {
  constructor(e) {
    super({
      ...e,
      mustBeCommitted: !0,
      name: "signatureEditor"
    });
    m(this, ol, !1);
    m(this, Os, null);
    m(this, al, null);
    m(this, Du, null);
    m(this, pf, !1);
    this._willKeepAspectRatio = !0, p(this, al, e.signatureData || null), p(this, Os, null), this.defaultL10nId = "pdfjs-editor-signature-editor1";
  }
  static initialize(e, n) {
    qt.initialize(e, n), this._defaultDrawingOptions = new w_(), this._defaultDrawnSignatureOptions = new A_(n.viewParameters);
  }
  static getDefaultDrawingOptions(e) {
    const n = this._defaultDrawingOptions.clone();
    return n.updateProperties(e), n;
  }
  static get supportMultipleDrawings() {
    return !1;
  }
  static get typesMap() {
    return G(this, "typesMap", /* @__PURE__ */ new Map());
  }
  static get isDrawer() {
    return !1;
  }
  get telemetryFinalData() {
    return {
      type: "signature",
      hasDescription: !!o(this, Os)
    };
  }
  static computeTelemetryFinalData(e) {
    const n = e.get("hasDescription");
    return {
      hasAltText: n.get(!0) ?? 0,
      hasNoAltText: n.get(!1) ?? 0
    };
  }
  get isResizable() {
    return !0;
  }
  onceAdded(e) {
    p(this, pf, this._drawId === null), super.onceAdded(e);
  }
  onScaleChanging() {
    this._drawId !== null && super.onScaleChanging();
  }
  render() {
    if (this.div)
      return this.div;
    let e, n;
    const {
      _isCopy: r
    } = this;
    if (r && (this._isCopy = !1, e = this.x, n = this.y), super.render(), this._drawId === null)
      if (o(this, al)) {
        const {
          lines: s,
          mustSmooth: a,
          areContours: l,
          description: c,
          uuid: u,
          heightInPage: h
        } = o(this, al), {
          rawDims: {
            pageWidth: d,
            pageHeight: f
          },
          rotation: g
        } = this.parent.viewport, v = $o.processDrawnLines({
          lines: s,
          pageWidth: d,
          pageHeight: f,
          rotation: g,
          innerMargin: mi._INNER_MARGIN,
          mustSmooth: a,
          areContours: l
        });
        this.addSignature(v, h, c, u);
      } else
        this.div.setAttribute("data-l10n-args", JSON.stringify({
          description: ""
        })), this.div.hidden = !0, this._uiManager.getSignature(this);
    else
      this.div.setAttribute("data-l10n-args", JSON.stringify({
        description: o(this, Os) || ""
      }));
    return r && (this._isCopy = !0, this._moveAfterPaste(e, n)), this.div;
  }
  setUuid(e) {
    p(this, Du, e), this.addEditToolbar();
  }
  getUuid() {
    return o(this, Du);
  }
  get description() {
    return o(this, Os);
  }
  set description(e) {
    p(this, Os, e), this.div && (this.div.setAttribute("data-l10n-args", JSON.stringify({
      description: e
    })), super.addEditToolbar().then((n) => {
      n == null || n.updateEditSignatureButton(e);
    }));
  }
  getSignaturePreview() {
    const {
      newCurves: e,
      areContours: n,
      thickness: r,
      width: s,
      height: a
    } = o(this, al), l = Math.max(s, a), c = $o.processDrawnLines({
      lines: {
        curves: e.map((u) => ({
          points: u
        })),
        thickness: r,
        width: s,
        height: a
      },
      pageWidth: l,
      pageHeight: l,
      rotation: 0,
      innerMargin: 0,
      mustSmooth: !1,
      areContours: n
    });
    return {
      areContours: n,
      outline: c.outline
    };
  }
  get toolbarButtons() {
    return this._uiManager.signatureManager ? [["editSignature", this._uiManager.signatureManager]] : super.toolbarButtons;
  }
  addSignature(e, n, r, s) {
    const {
      x: a,
      y: l
    } = this, {
      outline: c
    } = p(this, al, e);
    p(this, ol, c instanceof L1), this.description = r;
    let u;
    o(this, ol) ? u = mi.getDefaultDrawingOptions() : (u = mi._defaultDrawnSignatureOptions.clone(), u.updateProperties({
      "stroke-width": c.thickness
    })), this._addOutlines({
      drawOutlines: c,
      drawingOptions: u
    });
    const [, h] = this.pageDimensions;
    let d = n / h;
    d = d >= 1 ? 0.5 : d, this.width *= d / this.height, this.width >= 1 && (d *= 0.9 / this.width, this.width = 0.9), this.height = d, this.setDims(), this.x = a, this.y = l, this.center(), this._onResized(), this.onScaleChanging(), this.rotate(), this._uiManager.addToAnnotationStorage(this), this.setUuid(s), this._reportTelemetry({
      action: "pdfjs.signature.inserted",
      data: {
        hasBeenSaved: !!s,
        hasDescription: !!r
      }
    }), this.div.hidden = !1, o(this, pf) && (p(this, pf, !1), this.parent.addUndoableEditor(this));
  }
  getFromImage(e) {
    const {
      rawDims: {
        pageWidth: n,
        pageHeight: r
      },
      rotation: s
    } = this.parent.viewport;
    return $o.process(e, n, r, s, mi._INNER_MARGIN);
  }
  getFromText(e, n) {
    const {
      rawDims: {
        pageWidth: r,
        pageHeight: s
      },
      rotation: a
    } = this.parent.viewport;
    return $o.extractContoursFromText(e, n, r, s, a, mi._INNER_MARGIN);
  }
  getDrawnSignature(e) {
    const {
      rawDims: {
        pageWidth: n,
        pageHeight: r
      },
      rotation: s
    } = this.parent.viewport;
    return $o.processDrawnLines({
      lines: e,
      pageWidth: n,
      pageHeight: r,
      rotation: s,
      innerMargin: mi._INNER_MARGIN,
      mustSmooth: !1,
      areContours: !1
    });
  }
  createDrawingOptions({
    areContours: e,
    thickness: n
  }) {
    e ? this._drawingOptions = mi.getDefaultDrawingOptions() : (this._drawingOptions = mi._defaultDrawnSignatureOptions.clone(), this._drawingOptions.updateProperties({
      "stroke-width": n
    }));
  }
  serialize(e = !1) {
    if (this.isEmpty())
      return null;
    const {
      lines: n,
      points: r
    } = this.serializeDraw(e), {
      _drawingOptions: {
        "stroke-width": s
      }
    } = this, a = Object.assign(super.serialize(e), {
      isSignature: !0,
      areContours: o(this, ol),
      color: [0, 0, 0],
      thickness: o(this, ol) ? 0 : s
    });
    return this.addComment(a), e ? (a.paths = {
      lines: n,
      points: r
    }, a.uuid = o(this, Du), a.isCopy = !0) : a.lines = n, o(this, Os) && (a.accessibilityData = {
      type: "Figure",
      alt: o(this, Os)
    }), a;
  }
  static deserializeDraw(e, n, r, s, a, l) {
    return l.areContours ? L1.deserialize(e, n, r, s, a, l) : My.deserialize(e, n, r, s, a, l);
  }
  static async deserialize(e, n, r) {
    var a;
    const s = await super.deserialize(e, n, r);
    return p(s, ol, e.areContours), s.description = ((a = e.accessibilityData) == null ? void 0 : a.alt) || "", p(s, Du, e.uuid), s;
  }
};
ol = new WeakMap(), Os = new WeakMap(), al = new WeakMap(), Du = new WeakMap(), pf = new WeakMap(), D(mi, "_type", "signature"), D(mi, "_editorType", vt.SIGNATURE), D(mi, "_defaultDrawingOptions", null);
let j1 = mi;
var de, en, ll, No, cl, gf, Bo, Ou, Rs, Oi, mf, It, Sp, Ep, t0, e0, n0, H1, i0, wI;
class U1 extends qt {
  constructor(e) {
    super({
      ...e,
      name: "stampEditor"
    });
    m(this, It);
    m(this, de, null);
    m(this, en, null);
    m(this, ll, null);
    m(this, No, null);
    m(this, cl, null);
    m(this, gf, "");
    m(this, Bo, null);
    m(this, Ou, !1);
    m(this, Rs, null);
    m(this, Oi, !1);
    m(this, mf, !1);
    p(this, No, e.bitmapUrl), p(this, cl, e.bitmapFile), this.defaultL10nId = "pdfjs-editor-stamp-editor";
  }
  static initialize(e, n) {
    qt.initialize(e, n);
  }
  static isHandlingMimeForPasting(e) {
    return Jb.has(e);
  }
  static paste(e, n) {
    n.pasteEditor({
      mode: vt.STAMP
    }, {
      bitmapFile: e.getAsFile()
    });
  }
  altTextFinish() {
    this._uiManager.useNewAltTextFlow && (this.div.hidden = !1), super.altTextFinish();
  }
  get telemetryFinalData() {
    var e;
    return {
      type: "stamp",
      hasAltText: !!((e = this.altTextData) != null && e.altText)
    };
  }
  static computeTelemetryFinalData(e) {
    const n = e.get("hasAltText");
    return {
      hasAltText: n.get(!0) ?? 0,
      hasNoAltText: n.get(!1) ?? 0
    };
  }
  async mlGuessAltText(e = null, n = !0) {
    if (this.hasAltTextData())
      return null;
    const {
      mlManager: r
    } = this._uiManager;
    if (!r)
      throw new Error("No ML.");
    if (!await r.isEnabledFor("altText"))
      throw new Error("ML isn't enabled for alt text.");
    const {
      data: s,
      width: a,
      height: l
    } = e || this.copyCanvas(null, null, !0).imageData, c = await r.guess({
      name: "altText",
      request: {
        data: s,
        width: a,
        height: l,
        channels: s.length / (a * l)
      }
    });
    if (!c)
      throw new Error("No response from the AI service.");
    if (c.error)
      throw new Error("Error from the AI service.");
    if (c.cancel)
      return null;
    if (!c.output)
      throw new Error("No valid response from the AI service.");
    const u = c.output;
    return await this.setGuessedAltText(u), n && !this.hasAltTextData() && (this.altTextData = {
      alt: u,
      decorative: !1
    }), u;
  }
  remove() {
    var e;
    o(this, en) && (p(this, de, null), this._uiManager.imageManager.deleteId(o(this, en)), (e = o(this, Bo)) == null || e.remove(), p(this, Bo, null), o(this, Rs) && (clearTimeout(o(this, Rs)), p(this, Rs, null))), super.remove();
  }
  rebuild() {
    if (!this.parent) {
      o(this, en) && y(this, It, t0).call(this);
      return;
    }
    super.rebuild(), this.div !== null && (o(this, en) && o(this, Bo) === null && y(this, It, t0).call(this), this.isAttachedToDOM || this.parent.add(this));
  }
  onceAdded(e) {
    this._isDraggable = !0, e && this.div.focus();
  }
  isEmpty() {
    return !(o(this, ll) || o(this, de) || o(this, No) || o(this, cl) || o(this, en) || o(this, Ou));
  }
  get toolbarButtons() {
    return [["altText", this.createAltText()]];
  }
  get isResizable() {
    return !0;
  }
  render() {
    if (this.div)
      return this.div;
    let e, n;
    return this._isCopy && (e = this.x, n = this.y), super.render(), this.div.hidden = !0, this.createAltText(), o(this, Ou) || (o(this, de) ? y(this, It, e0).call(this) : y(this, It, t0).call(this)), this._isCopy && this._moveAfterPaste(e, n), this._uiManager.addShouldRescale(this), this.div;
  }
  setCanvas(e, n) {
    const {
      id: r,
      bitmap: s
    } = this._uiManager.imageManager.getFromCanvas(e, n);
    n.remove(), r && this._uiManager.imageManager.isValidId(r) && (p(this, en, r), s && p(this, de, s), p(this, Ou, !1), y(this, It, e0).call(this));
  }
  _onResized() {
    this.onScaleChanging();
  }
  onScaleChanging() {
    if (!this.parent)
      return;
    o(this, Rs) !== null && clearTimeout(o(this, Rs)), p(this, Rs, setTimeout(() => {
      p(this, Rs, null), y(this, It, H1).call(this);
    }, 200));
  }
  copyCanvas(e, n, r = !1) {
    e || (e = 224);
    const {
      width: s,
      height: a
    } = o(this, de), l = new $i();
    let c = o(this, de), u = s, h = a, d = null;
    if (n) {
      if (s > n || a > n) {
        const P = Math.min(n / s, n / a);
        u = Math.floor(s * P), h = Math.floor(a * P);
      }
      d = document.createElement("canvas");
      const g = d.width = Math.ceil(u * l.sx), v = d.height = Math.ceil(h * l.sy);
      o(this, Oi) || (c = y(this, It, n0).call(this, g, v));
      const b = d.getContext("2d");
      b.filter = this._uiManager.hcmFilter;
      let E = "white", w = "#cfcfd8";
      this._uiManager.hcmFilter !== "none" ? w = "black" : N2.isDarkMode && (E = "#8f8f9d", w = "#42414d");
      const A = 15, S = A * l.sx, x = A * l.sy, T = new OffscreenCanvas(S * 2, x * 2), k = T.getContext("2d");
      k.fillStyle = E, k.fillRect(0, 0, S * 2, x * 2), k.fillStyle = w, k.fillRect(0, 0, S, x), k.fillRect(S, x, S, x), b.fillStyle = b.createPattern(T, "repeat"), b.fillRect(0, 0, g, v), b.drawImage(c, 0, 0, c.width, c.height, 0, 0, g, v);
    }
    let f = null;
    if (r) {
      let g, v;
      if (l.symmetric && c.width < e && c.height < e)
        g = c.width, v = c.height;
      else if (c = o(this, de), s > e || a > e) {
        const w = Math.min(e / s, e / a);
        g = Math.floor(s * w), v = Math.floor(a * w), o(this, Oi) || (c = y(this, It, n0).call(this, g, v));
      }
      const E = new OffscreenCanvas(g, v).getContext("2d", {
        willReadFrequently: !0
      });
      E.drawImage(c, 0, 0, c.width, c.height, 0, 0, g, v), f = {
        width: g,
        height: v,
        data: E.getImageData(0, 0, g, v).data
      };
    }
    return {
      canvas: d,
      width: u,
      height: h,
      imageData: f
    };
  }
  static async deserialize(e, n, r) {
    var E;
    let s = null, a = !1;
    if (e instanceof NM) {
      const {
        data: {
          rect: w,
          rotation: A,
          id: S,
          structParent: x,
          popupRef: T,
          richText: k,
          contentsObj: P,
          creationDate: _,
          modificationDate: C
        },
        container: M,
        parent: {
          page: {
            pageNumber: R
          }
        },
        canvas: N
      } = e;
      let H, Q;
      N ? (delete e.canvas, {
        id: H,
        bitmap: Q
      } = r.imageManager.getFromCanvas(M.id, N), N.remove()) : (a = !0, e._hasNoCanvas = !0);
      const lt = ((E = await n._structTree.getAriaAttributes(`${yh}${S}`)) == null ? void 0 : E.get("aria-label")) || "";
      s = e = {
        annotationType: vt.STAMP,
        bitmapId: H,
        bitmap: Q,
        pageIndex: R - 1,
        rect: w.slice(0),
        rotation: A,
        annotationElementId: S,
        id: S,
        deleted: !1,
        accessibilityData: {
          decorative: !1,
          altText: lt
        },
        isSvg: !1,
        structParent: x,
        popupRef: T,
        richText: k,
        comment: (P == null ? void 0 : P.str) || null,
        creationDate: _,
        modificationDate: C
      };
    }
    const l = await super.deserialize(e, n, r), {
      rect: c,
      bitmap: u,
      bitmapUrl: h,
      bitmapId: d,
      isSvg: f,
      accessibilityData: g
    } = e;
    a ? (r.addMissingCanvas(e.id, l), p(l, Ou, !0)) : d && r.imageManager.isValidId(d) ? (p(l, en, d), u && p(l, de, u)) : p(l, No, h), p(l, Oi, f);
    const [v, b] = l.pageDimensions;
    return l.width = (c[2] - c[0]) / v, l.height = (c[3] - c[1]) / b, g && (l.altTextData = g), l._initialData = s, e.comment && l.setCommentData(e), p(l, mf, !!s), l;
  }
  serialize(e = !1, n = null) {
    if (this.isEmpty())
      return null;
    if (this.deleted)
      return this.serializeDeleted();
    const r = Object.assign(super.serialize(e), {
      bitmapId: o(this, en),
      isSvg: o(this, Oi)
    });
    if (this.addComment(r), e)
      return r.bitmapUrl = y(this, It, i0).call(this, !0), r.accessibilityData = this.serializeAltText(!0), r.isCopy = !0, r;
    const {
      decorative: s,
      altText: a
    } = this.serializeAltText(!1);
    if (!s && a && (r.accessibilityData = {
      type: "Figure",
      alt: a
    }), this.annotationElementId) {
      const c = y(this, It, wI).call(this, r);
      if (c.isSame)
        return null;
      if (c.isSameAltText)
        delete r.accessibilityData;
      else {
        const u = this._initialData.structParent ?? -1;
        r.accessibilityData ? r.accessibilityData.structParent = u : u >= 0 && (r.accessibilityData = {
          type: "Figure",
          alt: "",
          structParent: u
        });
      }
      return r.id = this.annotationElementId, delete r.bitmapId, r;
    }
    if (n === null)
      return r;
    n.stamps || (n.stamps = /* @__PURE__ */ new Map());
    const l = o(this, Oi) ? (r.rect[2] - r.rect[0]) * (r.rect[3] - r.rect[1]) : null;
    if (!n.stamps.has(o(this, en)))
      n.stamps.set(o(this, en), {
        area: l,
        serialized: r
      }), r.bitmap = y(this, It, i0).call(this, !1);
    else if (o(this, Oi)) {
      const c = n.stamps.get(o(this, en));
      l > c.area && (c.area = l, c.serialized.bitmap.close(), c.serialized.bitmap = y(this, It, i0).call(this, !1));
    }
    return r;
  }
  renderAnnotationElement(e) {
    return this.deleted ? (e.hide(), null) : (e.updateEdited({
      rect: this.getPDFRect(),
      popup: this.comment
    }), null);
  }
}
de = new WeakMap(), en = new WeakMap(), ll = new WeakMap(), No = new WeakMap(), cl = new WeakMap(), gf = new WeakMap(), Bo = new WeakMap(), Ou = new WeakMap(), Rs = new WeakMap(), Oi = new WeakMap(), mf = new WeakMap(), It = new WeakSet(), Sp = function(e, n = !1) {
  if (!e) {
    this.remove();
    return;
  }
  p(this, de, e.bitmap), n || (p(this, en, e.id), p(this, Oi, e.isSvg)), e.file && p(this, gf, e.file.name), y(this, It, e0).call(this);
}, Ep = function() {
  if (p(this, ll, null), this._uiManager.enableWaiting(!1), !!o(this, Bo)) {
    if (this._uiManager.useNewAltTextWhenAddingImage && this._uiManager.useNewAltTextFlow && o(this, de)) {
      this.addEditToolbar().then(() => {
        this._editToolbar.hide(), this._uiManager.editAltText(this, !0);
      });
      return;
    }
    if (!this._uiManager.useNewAltTextWhenAddingImage && this._uiManager.useNewAltTextFlow && o(this, de)) {
      this._reportTelemetry({
        action: "pdfjs.image.image_added",
        data: {
          alt_text_modal: !1,
          alt_text_type: "empty"
        }
      });
      try {
        this.mlGuessAltText();
      } catch {
      }
    }
    this.div.focus();
  }
}, t0 = function() {
  if (o(this, en)) {
    this._uiManager.enableWaiting(!0), this._uiManager.imageManager.getFromId(o(this, en)).then((r) => y(this, It, Sp).call(this, r, !0)).finally(() => y(this, It, Ep).call(this));
    return;
  }
  if (o(this, No)) {
    const r = o(this, No);
    p(this, No, null), this._uiManager.enableWaiting(!0), p(this, ll, this._uiManager.imageManager.getFromUrl(r).then((s) => y(this, It, Sp).call(this, s)).finally(() => y(this, It, Ep).call(this)));
    return;
  }
  if (o(this, cl)) {
    const r = o(this, cl);
    p(this, cl, null), this._uiManager.enableWaiting(!0), p(this, ll, this._uiManager.imageManager.getFromFile(r).then((s) => y(this, It, Sp).call(this, s)).finally(() => y(this, It, Ep).call(this)));
    return;
  }
  const e = document.createElement("input");
  e.type = "file", e.accept = Jb.keys().join(",");
  const n = this._uiManager._signal;
  p(this, ll, new Promise((r) => {
    e.addEventListener("change", async () => {
      if (!e.files || e.files.length === 0)
        this.remove();
      else {
        this._uiManager.enableWaiting(!0);
        const s = await this._uiManager.imageManager.getFromFile(e.files[0]);
        this._reportTelemetry({
          action: "pdfjs.image.image_selected",
          data: {
            alt_text_modal: this._uiManager.useNewAltTextFlow
          }
        }), y(this, It, Sp).call(this, s);
      }
      r();
    }, {
      signal: n
    }), e.addEventListener("cancel", () => {
      this.remove(), r();
    }, {
      signal: n
    });
  }).finally(() => y(this, It, Ep).call(this))), e.click();
}, e0 = function() {
  var u;
  const {
    div: e
  } = this;
  let {
    width: n,
    height: r
  } = o(this, de);
  const [s, a] = this.pageDimensions, l = 0.75;
  if (this.width)
    n = this.width * s, r = this.height * a;
  else if (n > l * s || r > l * a) {
    const h = Math.min(l * s / n, l * a / r);
    n *= h, r *= h;
  }
  this._uiManager.enableWaiting(!1);
  const c = p(this, Bo, document.createElement("canvas"));
  c.setAttribute("role", "img"), this.addContainer(c), this.width = n / s, this.height = r / a, this.setDims(), (u = this._initialOptions) != null && u.isCentered ? this.center() : this.fixAndSetPosition(), this._initialOptions = null, (!this._uiManager.useNewAltTextWhenAddingImage || !this._uiManager.useNewAltTextFlow || this.annotationElementId) && (e.hidden = !1), y(this, It, H1).call(this), o(this, mf) || (this.parent.addUndoableEditor(this), p(this, mf, !0)), this._reportTelemetry({
    action: "inserted_image"
  }), o(this, gf) && this.div.setAttribute("aria-description", o(this, gf)), this.annotationElementId || this._uiManager.a11yAlert(qt._l10nAlert.stamp);
}, n0 = function(e, n) {
  const {
    width: r,
    height: s
  } = o(this, de);
  let a = r, l = s, c = o(this, de);
  for (; a > 2 * e || l > 2 * n; ) {
    const u = a, h = l;
    a > 2 * e && (a = Math.ceil(a / 2)), l > 2 * n && (l = Math.ceil(l / 2));
    const d = new OffscreenCanvas(a, l);
    d.getContext("2d").drawImage(c, 0, 0, u, h, 0, 0, a, l), c = d.transferToImageBitmap();
  }
  return c;
}, H1 = function() {
  const [e, n] = this.parentDimensions, {
    width: r,
    height: s
  } = this, a = new $i(), l = Math.ceil(r * e * a.sx), c = Math.ceil(s * n * a.sy), u = o(this, Bo);
  if (!u || u.width === l && u.height === c)
    return;
  u.width = l, u.height = c;
  const h = o(this, Oi) ? o(this, de) : y(this, It, n0).call(this, l, c), d = u.getContext("2d");
  d.filter = this._uiManager.hcmFilter, d.drawImage(h, 0, 0, h.width, h.height, 0, 0, l, c);
}, i0 = function(e) {
  if (e) {
    if (o(this, Oi)) {
      const s = this._uiManager.imageManager.getSvgUrl(o(this, en));
      if (s)
        return s;
    }
    const n = document.createElement("canvas");
    return {
      width: n.width,
      height: n.height
    } = o(this, de), n.getContext("2d").drawImage(o(this, de), 0, 0), n.toDataURL();
  }
  if (o(this, Oi)) {
    const [n, r] = this.pageDimensions, s = Math.round(this.width * n * Ol.PDF_TO_CSS_UNITS), a = Math.round(this.height * r * Ol.PDF_TO_CSS_UNITS), l = new OffscreenCanvas(s, a);
    return l.getContext("2d").drawImage(o(this, de), 0, 0, o(this, de).width, o(this, de).height, 0, 0, s, a), l.transferToImageBitmap();
  }
  return structuredClone(o(this, de));
}, wI = function(e) {
  var l;
  const {
    pageIndex: n,
    accessibilityData: {
      altText: r
    }
  } = this._initialData, s = e.pageIndex === n, a = (((l = e.accessibilityData) == null ? void 0 : l.alt) || "") === r;
  return {
    isSame: !this.hasEditedComment && !this._hasBeenMoved && !this._hasBeenResized && s && a,
    isSameAltText: a
  };
}, D(U1, "_type", "stamp"), D(U1, "_editorType", vt.STAMP);
var Ru, yf, ul, hl, zo, si, dl, vf, wf, Vr, jo, oi, Uo, fl, Af, et, pl, Qt, V1, AI, rs, W1, G1, r0;
const xr = class xr {
  constructor({
    uiManager: t,
    pageIndex: e,
    div: n,
    structTreeLayer: r,
    accessibilityManager: s,
    annotationLayer: a,
    drawLayer: l,
    textLayer: c,
    viewport: u,
    l10n: h
  }) {
    m(this, Qt);
    m(this, Ru);
    m(this, yf, !1);
    m(this, ul, null);
    m(this, hl, null);
    m(this, zo, null);
    m(this, si, /* @__PURE__ */ new Map());
    m(this, dl, !1);
    m(this, vf, !1);
    m(this, wf, !1);
    m(this, Vr, null);
    m(this, jo, null);
    m(this, oi, null);
    m(this, Uo, null);
    m(this, fl, null);
    m(this, Af, -1);
    m(this, et);
    const d = [...o(xr, pl).values()];
    if (!xr._initialized) {
      xr._initialized = !0;
      for (const f of d)
        f.initialize(h, t);
    }
    t.registerEditorTypes(d), p(this, et, t), this.pageIndex = e, this.div = n, p(this, Ru, s), p(this, ul, a), this.viewport = u, p(this, oi, c), this.drawLayer = l, this._structTree = r, o(this, et).addLayer(this);
  }
  get isEmpty() {
    return o(this, si).size === 0;
  }
  get isInvisible() {
    return this.isEmpty && o(this, et).getMode() === vt.NONE;
  }
  updateToolbar(t) {
    o(this, et).updateToolbar(t);
  }
  updateMode(t = o(this, et).getMode()) {
    switch (y(this, Qt, r0).call(this), t) {
      case vt.NONE:
        this.div.classList.toggle("nonEditing", !0), this.disableTextSelection(), this.togglePointerEvents(!1), this.toggleAnnotationLayerPointerEvents(!0), this.disableClick();
        return;
      case vt.INK:
        this.disableTextSelection(), this.togglePointerEvents(!0), this.enableClick();
        break;
      case vt.HIGHLIGHT:
        this.enableTextSelection(), this.togglePointerEvents(!1), this.disableClick();
        break;
      default:
        this.disableTextSelection(), this.togglePointerEvents(!0), this.enableClick();
    }
    this.toggleAnnotationLayerPointerEvents(!1);
    const {
      classList: e
    } = this.div;
    if (e.toggle("nonEditing", !1), t === vt.POPUP)
      e.toggle("commentEditing", !0);
    else {
      e.toggle("commentEditing", !1);
      for (const n of o(xr, pl).values())
        e.toggle(`${n._type}Editing`, t === n._editorType);
    }
    this.div.hidden = !1;
  }
  hasTextLayer(t) {
    var e;
    return t === ((e = o(this, oi)) == null ? void 0 : e.div);
  }
  setEditingState(t) {
    o(this, et).setEditingState(t);
  }
  addCommands(t) {
    o(this, et).addCommands(t);
  }
  cleanUndoStack(t) {
    o(this, et).cleanUndoStack(t);
  }
  toggleDrawing(t = !1) {
    this.div.classList.toggle("drawing", !t);
  }
  togglePointerEvents(t = !1) {
    this.div.classList.toggle("disabled", !t);
  }
  toggleAnnotationLayerPointerEvents(t = !1) {
    var e;
    (e = o(this, ul)) == null || e.togglePointerEvents(t);
  }
  async enable() {
    var n;
    p(this, wf, !0), this.div.tabIndex = 0, this.togglePointerEvents(!0), this.div.classList.toggle("nonEditing", !1), (n = o(this, fl)) == null || n.abort(), p(this, fl, null);
    const t = /* @__PURE__ */ new Set();
    for (const r of o(this, Qt, V1))
      r.enableEditing(), r.show(!0), r.annotationElementId && (o(this, et).removeChangedExistingAnnotation(r), t.add(r.annotationElementId));
    const e = o(this, ul);
    if (e)
      for (const r of e.getEditableAnnotations()) {
        if (r.hide(), o(this, et).isDeletedAnnotationElement(r.data.id) || t.has(r.data.id))
          continue;
        const s = await this.deserialize(r);
        s && (this.addOrRebuild(s), s.enableEditing());
      }
    p(this, wf, !1), o(this, et)._eventBus.dispatch("editorsrendered", {
      source: this,
      pageNumber: this.pageIndex + 1
    });
  }
  disable() {
    var r;
    if (p(this, vf, !0), this.div.tabIndex = -1, this.togglePointerEvents(!1), this.div.classList.toggle("nonEditing", !0), o(this, oi) && !o(this, fl)) {
      p(this, fl, new AbortController());
      const s = o(this, et).combinedSignal(o(this, fl));
      o(this, oi).div.addEventListener("pointerdown", (a) => {
        const {
          clientX: c,
          clientY: u,
          timeStamp: h
        } = a, d = o(this, Af);
        if (h - d > 500) {
          p(this, Af, h);
          return;
        }
        p(this, Af, -1);
        const {
          classList: f
        } = this.div;
        f.toggle("getElements", !0);
        const g = document.elementsFromPoint(c, u);
        if (f.toggle("getElements", !1), !this.div.contains(g[0]))
          return;
        let v;
        const b = new RegExp(`^${Mf}[0-9]+$`);
        for (const w of g)
          if (b.test(w.id)) {
            v = w.id;
            break;
          }
        if (!v)
          return;
        const E = o(this, si).get(v);
        (E == null ? void 0 : E.annotationElementId) === null && (Ge(a), E.dblclick(a));
      }, {
        signal: s,
        capture: !0
      });
    }
    const t = o(this, ul), e = [];
    if (t) {
      const s = /* @__PURE__ */ new Map(), a = /* @__PURE__ */ new Map();
      for (const l of o(this, Qt, V1)) {
        if (l.disableEditing(), !l.annotationElementId) {
          e.push(l);
          continue;
        }
        if (l.serialize() !== null) {
          s.set(l.annotationElementId, l);
          continue;
        } else
          a.set(l.annotationElementId, l);
        (r = this.getEditableAnnotation(l.annotationElementId)) == null || r.show(), l.remove();
      }
      for (const l of t.getEditableAnnotations()) {
        const {
          id: c
        } = l.data;
        if (o(this, et).isDeletedAnnotationElement(c)) {
          l.updateEdited({
            deleted: !0
          });
          continue;
        }
        let u = a.get(c);
        if (u) {
          u.resetAnnotationElement(l), u.show(!1), l.show();
          continue;
        }
        u = s.get(c), u && (o(this, et).addChangedExistingAnnotation(u), u.renderAnnotationElement(l) && u.show(!1)), l.show();
      }
    }
    y(this, Qt, r0).call(this), this.isEmpty && (this.div.hidden = !0);
    const {
      classList: n
    } = this.div;
    for (const s of o(xr, pl).values())
      n.remove(`${s._type}Editing`);
    this.disableTextSelection(), this.toggleAnnotationLayerPointerEvents(!0), t == null || t.updateFakeAnnotations(e), p(this, vf, !1);
  }
  getEditableAnnotation(t) {
    var e;
    return ((e = o(this, ul)) == null ? void 0 : e.getEditableAnnotation(t)) || null;
  }
  setActiveEditor(t) {
    o(this, et).getActive() !== t && o(this, et).setActiveEditor(t);
  }
  enableTextSelection() {
    var t;
    if (this.div.tabIndex = -1, (t = o(this, oi)) != null && t.div && !o(this, Uo)) {
      p(this, Uo, new AbortController());
      const e = o(this, et).combinedSignal(o(this, Uo));
      o(this, oi).div.addEventListener("pointerdown", y(this, Qt, AI).bind(this), {
        signal: e
      }), o(this, oi).div.classList.add("highlighting");
    }
  }
  disableTextSelection() {
    var t;
    this.div.tabIndex = 0, (t = o(this, oi)) != null && t.div && o(this, Uo) && (o(this, Uo).abort(), p(this, Uo, null), o(this, oi).div.classList.remove("highlighting"));
  }
  enableClick() {
    if (o(this, hl))
      return;
    p(this, hl, new AbortController());
    const t = o(this, et).combinedSignal(o(this, hl));
    this.div.addEventListener("pointerdown", this.pointerdown.bind(this), {
      signal: t
    });
    const e = this.pointerup.bind(this);
    this.div.addEventListener("pointerup", e, {
      signal: t
    }), this.div.addEventListener("pointercancel", e, {
      signal: t
    });
  }
  disableClick() {
    var t;
    (t = o(this, hl)) == null || t.abort(), p(this, hl, null);
  }
  attach(t) {
    o(this, si).set(t.id, t);
    const {
      annotationElementId: e
    } = t;
    e && o(this, et).isDeletedAnnotationElement(e) && o(this, et).removeDeletedAnnotationElement(t);
  }
  detach(t) {
    var e;
    o(this, si).delete(t.id), (e = o(this, Ru)) == null || e.removePointerInTextLayer(t.contentDiv), !o(this, vf) && t.annotationElementId && o(this, et).addDeletedAnnotationElement(t);
  }
  remove(t) {
    this.detach(t), o(this, et).removeEditor(t), t.div.remove(), t.isAttachedToDOM = !1;
  }
  changeParent(t) {
    var e;
    t.parent !== this && (t.parent && t.annotationElementId && (o(this, et).addDeletedAnnotationElement(t), qt.deleteAnnotationElement(t), t.annotationElementId = null), this.attach(t), (e = t.parent) == null || e.detach(t), t.setParent(this), t.div && t.isAttachedToDOM && (t.div.remove(), this.div.append(t.div)));
  }
  add(t) {
    if (!(t.parent === this && t.isAttachedToDOM)) {
      if (this.changeParent(t), o(this, et).addEditor(t), this.attach(t), !t.isAttachedToDOM) {
        const e = t.render();
        this.div.append(e), t.isAttachedToDOM = !0;
      }
      t.fixAndSetPosition(), t.onceAdded(!o(this, wf)), o(this, et).addToAnnotationStorage(t), t._reportTelemetry(t.telemetryInitialData);
    }
  }
  moveEditorInDOM(t) {
    var n;
    if (!t.isAttachedToDOM)
      return;
    const {
      activeElement: e
    } = document;
    t.div.contains(e) && !o(this, zo) && (t._focusEventsAllowed = !1, p(this, zo, setTimeout(() => {
      p(this, zo, null), t.div.contains(document.activeElement) ? t._focusEventsAllowed = !0 : (t.div.addEventListener("focusin", () => {
        t._focusEventsAllowed = !0;
      }, {
        once: !0,
        signal: o(this, et)._signal
      }), e.focus());
    }, 0))), t._structTreeParentId = (n = o(this, Ru)) == null ? void 0 : n.moveElementInDOM(this.div, t.div, t.contentDiv, !0);
  }
  addOrRebuild(t) {
    t.needsToBeRebuilt() ? (t.parent || (t.parent = this), t.rebuild(), t.show()) : this.add(t);
  }
  addUndoableEditor(t) {
    const e = () => t._uiManager.rebuild(t), n = () => {
      t.remove();
    };
    this.addCommands({
      cmd: e,
      undo: n,
      mustExec: !1
    });
  }
  getEditorByUID(t) {
    for (const e of o(this, si).values())
      if (e.uid === t)
        return e;
    return null;
  }
  combinedSignal(t) {
    return o(this, et).combinedSignal(t);
  }
  canCreateNewEmptyEditor() {
    var t;
    return (t = o(this, Qt, rs)) == null ? void 0 : t.canCreateNewEmptyEditor();
  }
  async pasteEditor(t, e) {
    this.updateToolbar(t), await o(this, et).updateMode(t.mode);
    const {
      offsetX: n,
      offsetY: r
    } = y(this, Qt, G1).call(this), s = o(this, et).getId(), a = y(this, Qt, W1).call(this, {
      parent: this,
      id: s,
      x: n,
      y: r,
      uiManager: o(this, et),
      isCentered: !0,
      ...e
    });
    a && this.add(a);
  }
  async deserialize(t) {
    var e;
    return await ((e = o(xr, pl).get(t.annotationType ?? t.annotationEditorType)) == null ? void 0 : e.deserialize(t, this, o(this, et))) || null;
  }
  createAndAddNewEditor(t, e, n = {}) {
    const r = o(this, et).getId(), s = y(this, Qt, W1).call(this, {
      parent: this,
      id: r,
      x: t.offsetX,
      y: t.offsetY,
      uiManager: o(this, et),
      isCentered: e,
      ...n
    });
    return s && this.add(s), s;
  }
  get boundingClientRect() {
    return this.div.getBoundingClientRect();
  }
  addNewEditor(t = {}) {
    this.createAndAddNewEditor(y(this, Qt, G1).call(this), !0, t);
  }
  setSelected(t) {
    o(this, et).setSelected(t);
  }
  toggleSelected(t) {
    o(this, et).toggleSelected(t);
  }
  unselect(t) {
    o(this, et).unselect(t);
  }
  pointerup(t) {
    var r;
    const {
      isMac: e
    } = zt.platform;
    if (t.button !== 0 || t.ctrlKey && e || t.target !== this.div || !o(this, dl) || (p(this, dl, !1), (r = o(this, Qt, rs)) != null && r.isDrawer && o(this, Qt, rs).supportMultipleDrawings))
      return;
    if (!o(this, yf)) {
      p(this, yf, !0);
      return;
    }
    const n = o(this, et).getMode();
    if (n === vt.STAMP || n === vt.POPUP || n === vt.SIGNATURE) {
      o(this, et).unselectAll();
      return;
    }
    this.createAndAddNewEditor(t, !1);
  }
  pointerdown(t) {
    var r;
    if (o(this, et).getMode() === vt.HIGHLIGHT && this.enableTextSelection(), o(this, dl)) {
      p(this, dl, !1);
      return;
    }
    const {
      isMac: e
    } = zt.platform;
    if (t.button !== 0 || t.ctrlKey && e || t.target !== this.div)
      return;
    if (p(this, dl, !0), (r = o(this, Qt, rs)) != null && r.isDrawer) {
      this.startDrawingSession(t);
      return;
    }
    const n = o(this, et).getActive();
    p(this, yf, !n || n.isEmpty());
  }
  startDrawingSession(t) {
    if (this.div.focus({
      preventScroll: !0
    }), o(this, Vr)) {
      o(this, Qt, rs).startDrawing(this, o(this, et), !1, t);
      return;
    }
    o(this, et).setCurrentDrawingSession(this), p(this, Vr, new AbortController());
    const e = o(this, et).combinedSignal(o(this, Vr));
    this.div.addEventListener("blur", ({
      relatedTarget: n
    }) => {
      n && !this.div.contains(n) && (p(this, jo, null), this.commitOrRemove());
    }, {
      signal: e
    }), o(this, Qt, rs).startDrawing(this, o(this, et), !1, t);
  }
  pause(t) {
    if (t) {
      const {
        activeElement: e
      } = document;
      this.div.contains(e) && p(this, jo, e);
      return;
    }
    o(this, jo) && setTimeout(() => {
      var e;
      (e = o(this, jo)) == null || e.focus(), p(this, jo, null);
    }, 0);
  }
  endDrawingSession(t = !1) {
    return o(this, Vr) ? (o(this, et).setCurrentDrawingSession(null), o(this, Vr).abort(), p(this, Vr, null), p(this, jo, null), o(this, Qt, rs).endDrawing(t)) : null;
  }
  findNewParent(t, e, n) {
    const r = o(this, et).findParent(e, n);
    return r === null || r === this ? !1 : (r.changeParent(t), !0);
  }
  commitOrRemove() {
    return o(this, Vr) ? (this.endDrawingSession(), !0) : !1;
  }
  onScaleChanging() {
    o(this, Vr) && o(this, Qt, rs).onScaleChangingWhenDrawing(this);
  }
  destroy() {
    var t, e;
    this.commitOrRemove(), ((t = o(this, et).getActive()) == null ? void 0 : t.parent) === this && (o(this, et).commitOrRemove(), o(this, et).setActiveEditor(null)), o(this, zo) && (clearTimeout(o(this, zo)), p(this, zo, null));
    for (const n of o(this, si).values())
      (e = o(this, Ru)) == null || e.removePointerInTextLayer(n.contentDiv), n.setParent(null), n.isAttachedToDOM = !1, n.div.remove();
    this.div = null, o(this, si).clear(), o(this, et).removeLayer(this);
  }
  async render({
    viewport: t
  }) {
    this.viewport = t, Vu(this.div, t);
    for (const e of o(this, et).getEditors(this.pageIndex))
      this.add(e), e.rebuild();
    await o(this, et).findClonesForPage(this), this.div.hidden = this.isEmpty, this.updateMode();
  }
  update({
    viewport: t
  }) {
    o(this, et).commitOrRemove(), y(this, Qt, r0).call(this);
    const e = this.viewport.rotation, n = t.rotation;
    if (this.viewport = t, Vu(this.div, {
      rotation: n
    }), e !== n)
      for (const r of o(this, si).values())
        r.rotate(n);
  }
  get pageDimensions() {
    const {
      pageWidth: t,
      pageHeight: e
    } = this.viewport.rawDims;
    return [t, e];
  }
  get scale() {
    return o(this, et).viewParameters.realScale;
  }
};
Ru = new WeakMap(), yf = new WeakMap(), ul = new WeakMap(), hl = new WeakMap(), zo = new WeakMap(), si = new WeakMap(), dl = new WeakMap(), vf = new WeakMap(), wf = new WeakMap(), Vr = new WeakMap(), jo = new WeakMap(), oi = new WeakMap(), Uo = new WeakMap(), fl = new WeakMap(), Af = new WeakMap(), et = new WeakMap(), pl = new WeakMap(), Qt = new WeakSet(), V1 = function() {
  return o(this, si).size !== 0 ? o(this, si).values() : o(this, et).getEditors(this.pageIndex);
}, AI = function(t) {
  o(this, et).unselectAll();
  const {
    target: e
  } = t;
  if (e === o(this, oi).div || (e.getAttribute("role") === "img" || e.classList.contains("endOfContent") || e.classList.contains("textLayerImages") || e.classList.contains("textLayerImagePlaceholder")) && o(this, oi).div.contains(e)) {
    const {
      isMac: n
    } = zt.platform;
    if (t.button !== 0 || t.ctrlKey && n)
      return;
    o(this, et).showAllEditors("highlight", !0, !0), W0.startDrawing(this, o(this, et), o(this, et).direction === "ltr", t), t.preventDefault();
  }
}, rs = function() {
  return o(xr, pl).get(o(this, et).getMode());
}, W1 = function(t) {
  const e = o(this, Qt, rs);
  return e ? new e.prototype.constructor(t) : null;
}, G1 = function() {
  const {
    x: t,
    y: e,
    width: n,
    height: r
  } = this.boundingClientRect, s = Math.max(0, t), a = Math.max(0, e), l = Math.min(window.innerWidth, t + n), c = Math.min(window.innerHeight, e + r), u = (s + l) / 2 - t, h = (a + c) / 2 - e, [d, f] = this.viewport.rotation % 180 === 0 ? [u, h] : [h, u];
  return {
    offsetX: d,
    offsetY: f
  };
}, r0 = function() {
  for (const t of o(this, si).values())
    t.isEmpty() && t.remove();
}, D(xr, "_initialized", !1), m(xr, pl, new Map([h1, R1, U1, W0, j1].map((t) => [t._editorType, t])));
let $1 = xr;
function IL(i, t) {
  return i === t ? 0 : i.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1;
}
function iv(i) {
  var t;
  return i ? i.nodeType === Node.ELEMENT_NODE ? i.closest(".textLayer") : ((t = i.parentElement) == null ? void 0 : t.closest(".textLayer")) || null : null;
}
function DL(i, t, e, n) {
  if (i === e)
    return t <= n;
  const r = i.compareDocumentPosition(e);
  return r & Node.DOCUMENT_POSITION_FOLLOWING ? !0 : r & Node.DOCUMENT_POSITION_PRECEDING ? !1 : null;
}
function pC(i, t, e) {
  if (i.nodeType !== Node.ELEMENT_NODE || !i.classList.contains("textLayer") || t !== i.childNodes.length)
    return {
      container: i,
      offset: t
    };
  let n = i.lastChild;
  return (n == null ? void 0 : n.nodeType) === Node.ELEMENT_NODE && n.classList.contains("endOfContent") && (n = n.previousSibling), !n || !e.contains(n) ? null : n.nodeType === Node.TEXT_NODE ? {
    container: n,
    offset: n.textContent.length
  } : {
    container: n,
    offset: n.childNodes.length
  };
}
var Un, Hn, hr, yy, vy, Lu, Fu, wy, Iw, gl, ml, yl, vl, Ho, Dn, Y1, K1, bI, s0, SI, Ws, q1, EI, Q1;
const ut = class ut {
  constructor({
    filterFactory: t = null,
    pageColors: e = null,
    pageIndex: n,
    textLayer: r = null
  }) {
    m(this, Ws);
    m(this, Un, null);
    m(this, Hn, /* @__PURE__ */ new Map());
    m(this, hr, null);
    m(this, yy, null);
    m(this, vy, null);
    m(this, Lu, null);
    m(this, Fu, /* @__PURE__ */ new Map());
    if (this.pageIndex = n, p(this, yy, t), p(this, vy, e), r) {
      const s = o(ut, Ho).get(r);
      if (s != null && s.selectionDiv && (s.selectionDiv.remove(), o(ut, ml).delete(s.selectionDiv)), o(ut, Ho).set(r, {
        drawLayer: this
      }), o(ut, vl).add(r), p(this, hr, r), p(this, Lu, new MutationObserver((a) => {
        var l, c, u;
        if (!(!o(this, Un) || !((l = o(this, hr)) != null && l.isConnected) || !y(c = ut, Dn, K1).call(c))) {
          for (const {
            addedNodes: h
          } of a)
            for (const d of h)
              if (d.nodeType === Node.ELEMENT_NODE && d.classList.contains("endOfContent")) {
                y(u = ut, Dn, s0).call(u);
                return;
              }
        }
      })), o(this, Lu).observe(r, {
        childList: !0
      }), o(ut, gl) === null) {
        p(ut, gl, new AbortController());
        const {
          signal: a
        } = o(ut, gl);
        document.addEventListener("selectionchange", y(ut, Dn, s0).bind(ut), {
          signal: a
        }), document.addEventListener("pointerdown", () => {
          p(ut, yl, !0);
        }, {
          signal: a
        }), document.addEventListener("pointerup", () => {
          p(ut, yl, !1);
        }, {
          signal: a
        }), window.addEventListener("blur", () => {
          p(ut, yl, !1);
        }, {
          signal: a
        });
      }
    }
  }
  setParent(t) {
    var e, n, r;
    if (!o(this, Un)) {
      p(this, Un, t), (e = o(this, hr)) != null && e.isConnected && y(n = ut, Dn, K1).call(n) && y(r = ut, Dn, s0).call(r);
      return;
    }
    if (o(this, Un) !== t) {
      if (o(this, Hn).size > 0)
        for (const s of o(this, Hn).values())
          s.remove(), t.append(s);
      p(this, Un, t);
    }
  }
  static get _svgFactory() {
    return G(this, "_svgFactory", new f_());
  }
  draw(t, e = !1, n = !1) {
    const r = Nt(ut, wy)._++, s = y(this, Ws, q1).call(this), a = ut._svgFactory.createElement("defs");
    s.append(a);
    const l = ut._svgFactory.createElement("path");
    a.append(l);
    const c = `path_${r}`;
    l.setAttribute("id", c), l.setAttribute("vector-effect", "non-scaling-stroke"), e && o(this, Fu).set(r, l);
    const u = n ? y(this, Ws, EI).call(this, a, c) : null, h = ut._svgFactory.createElement("use");
    return s.append(h), h.setAttribute("href", `#${c}`), this.updateProperties(s, t), o(this, Hn).set(r, s), {
      id: r,
      clipPathId: `url(#${u})`
    };
  }
  drawOutline(t, e) {
    const n = Nt(ut, wy)._++, r = y(this, Ws, q1).call(this), s = ut._svgFactory.createElement("defs");
    r.append(s);
    const a = ut._svgFactory.createElement("path");
    s.append(a);
    const l = `path_${n}`;
    a.setAttribute("id", l), a.setAttribute("vector-effect", "non-scaling-stroke");
    let c;
    if (e) {
      const d = ut._svgFactory.createElement("mask");
      s.append(d), c = `mask_${n}`, d.setAttribute("id", c), d.setAttribute("maskUnits", "objectBoundingBox");
      const f = ut._svgFactory.createElement("rect");
      d.append(f), f.setAttribute("width", "1"), f.setAttribute("height", "1"), f.setAttribute("fill", "white");
      const g = ut._svgFactory.createElement("use");
      d.append(g), g.setAttribute("href", `#${l}`), g.setAttribute("stroke", "none"), g.setAttribute("fill", "black"), g.setAttribute("fill-rule", "nonzero"), g.classList.add("mask");
    }
    const u = ut._svgFactory.createElement("use");
    r.append(u), u.setAttribute("href", `#${l}`), c && u.setAttribute("mask", `url(#${c})`);
    const h = u.cloneNode();
    return r.append(h), u.classList.add("mainOutline"), h.classList.add("secondaryOutline"), this.updateProperties(r, t), o(this, Hn).set(n, r), n;
  }
  finalizeDraw(t, e) {
    o(this, Fu).delete(t), this.updateProperties(t, e);
  }
  updateProperties(t, e) {
    var c;
    if (!e)
      return;
    const {
      root: n,
      bbox: r,
      rootClass: s,
      path: a
    } = e, l = typeof t == "number" ? o(this, Hn).get(t) : t;
    if (l) {
      if (n && y(this, Ws, Q1).call(this, l, n), r && y(c = ut, Dn, SI).call(c, l, r), s) {
        const {
          classList: u
        } = l;
        for (const [h, d] of Object.entries(s))
          u.toggle(h, d);
      }
      if (a) {
        const h = l.firstElementChild.firstElementChild;
        y(this, Ws, Q1).call(this, h, a);
      }
    }
  }
  updateParent(t, e) {
    if (e === this)
      return;
    const n = o(this, Hn).get(t);
    n && (o(e, Un).append(n), o(this, Hn).delete(t), o(e, Hn).set(t, n));
  }
  remove(t) {
    o(this, Fu).delete(t), o(this, Un) !== null && (o(this, Hn).get(t).remove(), o(this, Hn).delete(t));
  }
  destroy() {
    var t, e, n;
    p(this, Un, null);
    for (const r of o(this, Hn).values())
      r.remove();
    if (o(this, Hn).clear(), o(this, Fu).clear(), (t = o(this, Lu)) == null || t.disconnect(), p(this, Lu, null), o(this, hr)) {
      const r = o(ut, Ho).get(o(this, hr));
      (r == null ? void 0 : r.drawLayer) === this && (y(e = ut, Dn, Y1).call(e, o(this, hr)), o(ut, Ho).delete(o(this, hr)), o(ut, vl).delete(o(this, hr)), o(ut, vl).size === 0 && ((n = o(ut, gl)) == null || n.abort(), p(ut, gl, null), p(ut, yl, !1))), p(this, hr, null);
    }
  }
};
Un = new WeakMap(), Hn = new WeakMap(), hr = new WeakMap(), yy = new WeakMap(), vy = new WeakMap(), Lu = new WeakMap(), Fu = new WeakMap(), wy = new WeakMap(), Iw = new WeakMap(), gl = new WeakMap(), ml = new WeakMap(), yl = new WeakMap(), vl = new WeakMap(), Ho = new WeakMap(), Dn = new WeakSet(), Y1 = function(t) {
  const e = o(this, Ho).get(t);
  e != null && e.selectionDiv && (e.selectionDiv.remove(), o(this, ml).delete(e.selectionDiv), e.selectionDiv = null, e.path = null);
}, K1 = function() {
  const t = document.getSelection();
  return !!t && !t.isCollapsed;
}, bI = function() {
  return o(this, vl).keys().filter((t) => t.isConnected).toArray().sort(IL);
}, s0 = function() {
  var a;
  const t = document.getSelection();
  if (!t || t.isCollapsed) {
    for (const l of o(this, ml))
      l.remove();
    o(this, ml).clear();
    return;
  }
  const e = /* @__PURE__ */ new WeakMap(), n = y(this, Dn, bI).call(this), r = [];
  for (let l = 0, c = t.rangeCount; l < c; l++) {
    const u = t.getRangeAt(l);
    if (u.collapsed)
      continue;
    let {
      startContainer: h,
      startOffset: d,
      endContainer: f,
      endOffset: g
    } = u, v = iv(h), b = iv(f);
    const E = v === null, w = b === null;
    if (o(this, yl) && E !== w)
      return;
    if (t.rangeCount === 1) {
      const {
        anchorNode: x,
        anchorOffset: T,
        focusNode: k,
        focusOffset: P
      } = t, _ = iv(x), C = iv(k), M = DL(x, T, k, P);
      _ && C && M !== null && (M ? (h = x, d = T, v = _, f = k, g = P, b = C) : (h = k, d = P, v = C, f = x, g = T, b = _));
    }
    const A = n.filter((x) => u.intersectsNode(x));
    if (A.length === 0)
      continue;
    let S = !1;
    if (v || (v = A[0], h = v, d = 0, S = !0), b || (b = A.at(-1), f = b, g = b.childNodes.length, S = !0), f.nodeType === Node.ELEMENT_NODE) {
      if (f.classList.contains("endOfContent")) {
        const x = f.previousSibling;
        if (!x)
          continue;
        f = x, g = x.nodeType === Node.TEXT_NODE ? x.textContent.length : x.childNodes.length;
      } else if (f.classList.contains("textLayer") && f.childNodes.length === g) {
        const x = pC(f, g, b);
        if (!x)
          continue;
        f = x.container, g = x.offset;
      }
    }
    if (h.nodeType === Node.ELEMENT_NODE) {
      const x = pC(h, d, v);
      if (!x)
        continue;
      h = x.container, d = x.offset;
    }
    if (v === b && !S && A.includes(v)) {
      r.push([u, v]);
      continue;
    }
    for (const x of A) {
      const T = x.firstChild;
      if (!T)
        continue;
      const k = document.createRange();
      if (x === v ? k.setStart(h, d) : k.setStartBefore(T), x === b)
        k.setEnd(f, g);
      else {
        const P = x.lastChild;
        if (!P)
          continue;
        if (P.nodeType === Node.ELEMENT_NODE && P.classList.contains("endOfContent")) {
          const _ = P.previousSibling;
          if (!_)
            continue;
          k.setEndAfter(_);
        } else
          k.setEndAfter(P);
      }
      k.collapsed || r.push([k, x]);
    }
  }
  const s = new Set(r.map((l) => l[1]));
  for (const l of o(this, vl))
    s.has(l) || y(this, Dn, Y1).call(this, l);
  for (const [l, c] of r) {
    const u = o(ut, Ho).get(c);
    if (!u)
      continue;
    let h = e.get(c);
    if (!h) {
      const b = c.getBoundingClientRect();
      h = (E, w, A, S) => ({
        x: (E - b.x) / b.width,
        y: (w - b.y) / b.height,
        width: A / b.width,
        height: S / b.height
      }), e.set(c, h);
    }
    const d = [];
    for (let {
      x: b,
      y: E,
      width: w,
      height: A
    } of l.getClientRects())
      w === 0 || A === 0 || ({
        x: b,
        y: E,
        width: w,
        height: A
      } = h(b, E, w, A), !(w === 1 && A === 1) && d.push(`M${b} ${E} h${w} v${A} h-${w} Z`));
    if (d.length === 0)
      continue;
    const f = u.drawLayer;
    let g = u.selectionDiv, v = u.path;
    if (!g) {
      const b = `clip_selection_${Nt(ut, Iw)._++}`;
      g = document.createElement("div"), g.className = "selection", g.style.clipPath = `url(#${b})`;
      const E = (a = o(f, yy)) == null ? void 0 : a.createSelectionStyle(o(f, vy));
      if (E)
        for (const [S, x] of Object.entries(E))
          g.style.setProperty(S, x);
      const w = ut._svgFactory.create(1, 1, !0);
      w.setAttribute("aria-hidden", "true"), w.setAttribute("width", "100%"), w.setAttribute("height", "100%");
      const A = ut._svgFactory.createElement("clipPath");
      A.setAttribute("id", b), A.setAttribute("clipPathUnits", "objectBoundingBox"), v = ut._svgFactory.createElement("path"), A.append(v), w.append(A), g.append(w), u.path = v, u.selectionDiv = g;
    }
    o(f, Un) && g.parentNode !== o(f, Un) && (o(f, Un).append(g), o(this, ml).add(g)), v.setAttribute("d", d.join(" "));
  }
}, SI = function(t, [e, n, r, s]) {
  const {
    style: a
  } = t;
  a.top = `${100 * n}%`, a.left = `${100 * e}%`, a.width = `${100 * r}%`, a.height = `${100 * s}%`;
}, Ws = new WeakSet(), q1 = function() {
  const t = ut._svgFactory.create(1, 1, !0);
  return o(this, Un).append(t), t.setAttribute("aria-hidden", "true"), t;
}, EI = function(t, e) {
  const n = ut._svgFactory.createElement("clipPath");
  t.append(n);
  const r = `clip_${e}`;
  n.setAttribute("id", r), n.setAttribute("clipPathUnits", "objectBoundingBox");
  const s = ut._svgFactory.createElement("use");
  return n.append(s), s.setAttribute("href", `#${e}`), s.classList.add("clip"), r;
}, Q1 = function(t, e) {
  for (const [n, r] of Object.entries(e))
    r === null ? t.removeAttribute(n) : t.setAttribute(n, r);
}, m(ut, Dn), m(ut, wy, 0), m(ut, Iw, 0), m(ut, gl, null), m(ut, ml, /* @__PURE__ */ new Set()), m(ut, yl, !1), m(ut, vl, /* @__PURE__ */ new Set()), m(ut, Ho, /* @__PURE__ */ new WeakMap());
let X1 = ut;
function rv(i) {
  return `${(i * 100).toFixed(2)}%`;
}
var bf, Ay, by, Sf, Ls, Fs, Sy, Dw, _I;
const jp = class jp {
  constructor(t, e, n, r) {
    m(this, Dw);
    m(this, bf, []);
    m(this, Ay, /* @__PURE__ */ new Map());
    m(this, by, null);
    m(this, Sf, 0);
    m(this, Ls, 0);
    m(this, Fs, 0);
    p(this, Sf, t), p(this, bf, e), p(this, Ls, n.rawDims.pageWidth), p(this, Fs, n.rawDims.pageHeight), p(this, by, r);
  }
  render() {
    const t = document.createElement("div");
    t.className = "textLayerImages";
    for (let e = 0; e < o(this, bf).length; e += 6) {
      const n = y(this, Dw, _I).call(this, o(this, bf).subarray(e, e + 6));
      n && t.append(n);
    }
    return t.addEventListener("contextmenu", (e) => {
      var w;
      if (!(e.target instanceof HTMLCanvasElement))
        return;
      const n = e.target, r = o(this, Ay).get(n);
      if (!r)
        return;
      const s = (w = o(jp, Sy)) == null ? void 0 : w.deref();
      if (s === n)
        return;
      s && (s.width = 0, s.height = 0), p(jp, Sy, new WeakRef(n));
      const {
        inverseTransform: a,
        x1: l,
        y1: c,
        width: u,
        height: h
      } = r, d = o(this, by).call(this), f = Math.ceil(l * d.width), g = Math.ceil(c * d.height), v = Math.floor((l + u / o(this, Ls)) * d.width), b = Math.floor((c + h / o(this, Fs)) * d.height);
      n.width = v - f, n.height = b - g;
      const E = n.getContext("2d");
      E.setTransform(...a), E.translate(-f, -g), E.drawImage(d, 0, 0);
    }), t;
  }
};
bf = new WeakMap(), Ay = new WeakMap(), by = new WeakMap(), Sf = new WeakMap(), Ls = new WeakMap(), Fs = new WeakMap(), Sy = new WeakMap(), Dw = new WeakSet(), _I = function([t, e, n, r, s, a]) {
  const l = Math.hypot((s - t) * o(this, Ls), (a - e) * o(this, Fs)), c = Math.hypot((n - t) * o(this, Ls), (r - e) * o(this, Fs));
  if (l < o(this, Sf) || c < o(this, Sf))
    return null;
  const u = [(s - t) * o(this, Ls) / l, (a - e) * o(this, Fs) / l, (n - t) * o(this, Ls) / c, (r - e) * o(this, Fs) / c, 0, 0], h = V.inverseTransform(u), d = document.createElement("canvas");
  return d.className = "textLayerImagePlaceholder", d.width = 0, d.height = 0, Object.assign(d.style, {
    opacity: 0,
    position: "absolute",
    left: rv(t),
    top: rv(e),
    width: rv(l / o(this, Ls)),
    height: rv(c / o(this, Fs)),
    transformOrigin: "0% 0%",
    transform: `matrix(${u.join(",")})`
  }), o(this, Ay).set(d, {
    inverseTransform: h,
    width: l,
    height: c,
    x1: t,
    y1: e
  }), d;
}, m(jp, Sy, null);
let Z1 = jp;
globalThis._pdfjsTestingUtils = {
  HighlightOutliner: A1
};
globalThis.pdfjsLib = {
  AbortException: Dl,
  AnnotationEditorLayer: $1,
  AnnotationEditorParamsType: Tt,
  AnnotationEditorType: vt,
  AnnotationEditorUIManager: Gu,
  AnnotationLayer: u1,
  AnnotationMode: fa,
  AnnotationType: ye,
  applyOpacity: M2,
  build: aL,
  ColorPicker: H0,
  createValidAbsoluteUrl: VT,
  CSSConstants: B2,
  DOMSVGFactory: f_,
  DrawLayer: X1,
  FeatureTest: zt,
  fetchData: l_,
  findContrastColor: I2,
  getDocument: EM,
  getFilenameFromUrl: R2,
  getPdfFilenameFromUrl: L2,
  getRGB: Ty,
  getRGBA: Bf,
  getUuid: GT,
  GlobalWorkerOptions: In,
  ImageKind: yv,
  InvalidPDFException: Xb,
  isDataScheme: Jw,
  isPdfFile: c_,
  isValidExplicitDest: X2,
  makeArr: Nf,
  makeMap: N0,
  makeObj: Kb,
  makeSet: P2,
  MathClamp: ee,
  noContextMenu: Zr,
  normalizeUnicode: k2,
  OPS: io,
  OutputScale: $i,
  PasswordException: Gb,
  PasswordResponses: b2,
  PDFDataRangeTransport: _M,
  PDFDateString: B0,
  PDFWorker: lg,
  PermissionFlag: A2,
  PixelsPerInch: Ol,
  RenderingCancelledException: o_,
  renderRichText: YT,
  ResponseException: F0,
  setLayerDimensions: Vu,
  shadow: G,
  SignatureExtractor: $o,
  stopEvent: Ge,
  SupportedImageMimeTypes: Jb,
  TextLayer: ag,
  TextLayerImages: Z1,
  TouchManager: gP,
  updateUrlHash: WT,
  Util: V,
  VerbosityLevel: Kw,
  version: oL,
  XfaLayer: a_
};
function J1(i) {
  "@babel/helpers - typeof";
  return J1 = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, J1(i);
}
function OL(i) {
  var t = String.fromCodePoint, e = Object.prototype.hasOwnProperty, n = /&#(\d+);|&#x([0-9a-fA-F]+);|&(\w+);/g, r = {
    amp: "&",
    apos: "'",
    gt: ">",
    lt: "<",
    quot: '"'
  };
  Object.keys(r).forEach(function(k) {
    r[k.toUpperCase()] = r[k];
  });
  function s(k, P, _, C) {
    return C ? e.call(r, C) ? r[C] : "&" + C + ";" : t(P || parseInt(_, 16));
  }
  function a(k) {
    return k.length > 3 && k.indexOf("&") !== -1 ? k.replace(n, s) : k;
  }
  var l = "non-whitespace outside of root node";
  function c(k) {
    return new Error(k);
  }
  function u(k) {
    return "missing namespace for prefix <" + k + ">";
  }
  function h(k) {
    return {
      get: k,
      enumerable: !0
    };
  }
  function d(k, P, _, C) {
    _ in P || (P[_] = _ in k ? k[_] : null), k[_] = C;
  }
  function f(k, P) {
    var _, C;
    for (_ in P)
      C = P[_], C === null ? delete k[_] : k[_] = C;
  }
  function g(k) {
    return k + "$uri";
  }
  function v(k) {
    var P = /* @__PURE__ */ Object.create(null), _, C;
    for (_ in k)
      C = k[_], P[C] = C, P[g(C)] = _;
    return P;
  }
  function b(k, P) {
    for (var _ = k.charCodeAt(P + 2) === 120, C = P + (_ ? 3 : 2), M = C, R = 0, N; C < k.length; C++) {
      if (N = k.charCodeAt(C), N === 59)
        return C !== M && (R === 9 || R === 10 || R === 13 || R >= 32 && R <= 55295 || R >= 57344 && R <= 65533 || R >= 65536 && R <= 1114111);
      if (N >= 48 && N <= 57)
        N -= 48;
      else if (_ && N >= 65 && N <= 70)
        N -= 55;
      else if (_ && N >= 97 && N <= 102)
        N -= 87;
      else
        return !1;
      R = R * (_ ? 16 : 10) + N;
    }
    return !1;
  }
  function E(k, P) {
    for (var _ = k.indexOf("&#", P); _ !== -1; ) {
      if (!b(k, _))
        return _;
      _ = k.indexOf("&#", _ + 2);
    }
    return -1;
  }
  function w(k) {
    return k > 191 && k < 215 || k > 215 && k < 247 || k > 247 && k < 768 || k > 879 && k < 894 || k > 894 && k < 8192 || k > 8203 && k < 8206 || k > 8303 && k < 8592 || k > 11263 && k < 12272 || k > 12288 && k < 55296 || k > 55295 && k < 56192 || // high surrogate of [#x10000-#xEFFFF]
    k > 63743 && k < 64976 || k > 65007 && k < 65534;
  }
  function A(k) {
    return w(k) || k === 183 || k > 767 && k < 880 || k > 8254 && k < 8257 || k > 56319 && k < 57344;
  }
  function S() {
    return {
      line: 0,
      column: 0
    };
  }
  function x(k) {
    throw k;
  }
  function T(k) {
    if (!this)
      return new T(k);
    var P = k && k.proxy, _, C, M, R, N = x, H, Q, lt, j, z = S, B = !1, F = !1, X = "", O = !1, I = !1, L = null, tt = !1, st, K, rt, nt;
    function q($) {
      $ instanceof Error || ($ = c($)), L = $, N($, z);
    }
    function ht($) {
      H && ($ instanceof Error || ($ = c($)), H($, z));
    }
    this.on = function($, pt) {
      if (typeof pt != "function")
        throw c("required args <name, cb>");
      switch ($) {
        case "openTag":
          C = pt;
          break;
        case "text":
          _ = pt;
          break;
        case "closeTag":
          M = pt;
          break;
        case "error":
          N = pt;
          break;
        case "warn":
          H = pt;
          break;
        case "cdata":
          R = pt;
          break;
        case "attention":
          j = pt;
          break;
        case "question":
          lt = pt;
          break;
        case "comment":
          Q = pt;
          break;
        default:
          throw c("unsupported event: " + $);
      }
      return this;
    }, this.ns = function($) {
      if (typeof $ > "u" && ($ = {}), J1($) !== "object")
        throw c("required args <nsMap={}>");
      var pt = /* @__PURE__ */ Object.create(null), At;
      for (At in $)
        pt[At] = $[At];
      return I = !0, nt = pt, this;
    };
    function ot() {
      st = I ? [] : null, K = I ? v(nt) : null, rt = [], z = S, tt = !1, L = null, F = !1, X = "";
    }
    this.parse = function($) {
      if (typeof $ != "string")
        throw c("required args <xml=string>");
      if (B)
        throw c("parse during stream; call end() first");
      return ot(), Pt($), z = S, tt = !1, L;
    }, this.write = function($) {
      if (typeof $ != "string")
        throw c("required args <xml=string>");
      return B || (ot(), B = !0), L || (X = Pt(X + $, !0) || ""), this;
    }, this.end = function() {
      return B || ot(), B = !1, L || Pt(X), X = "", z = S, tt = !1, L;
    }, this.stop = function() {
      tt = !0;
    };
    function Pt($) {
      var pt = arguments.length > 1 && arguments[1] !== void 0 ? arguments[1] : !1, At = null, gt, sn, bt = 0, Ot = !1, wn = !1, wt = 0, mt = 0, Rt, me, kt, ct, Re, Rn, xe, Bl, Jr, qn, Gs = "", zl = 0, Ju;
      function k_(Ln, Xs) {
        var gi = Ln.indexOf(":");
        if (gi === -1)
          return Ln;
        var Yi = K[Ln.substring(0, gi)];
        return Yi ? Xs === Yi ? Ln.substr(gi + 1) : Yi + Ln.substr(gi) : (ht(u(Ln.substring(0, gi))), null);
      }
      function cA() {
        if (Ju !== null)
          return Ju;
        var Ln, Xs, gi = I && K.xmlns, Yi = I && O ? [] : null, ce = zl, on = Gs, Ki = on.length, ia, Ys, ts, Le, zf = {}, P_ = /* @__PURE__ */ new Set(), br, _t, Lt;
        t: for (; ce < Ki; ce++)
          if (br = !1, _t = on.charCodeAt(ce), !(_t === 32 || _t < 14 && _t > 8)) {
            for ((_t < 65 || _t > 122 || _t > 90 && _t < 97) && _t !== 95 && _t !== 58 && !(_t > 127 && w(_t)) && (ht("illegal first char attribute name"), br = !0), Lt = ce + 1; Lt < Ki; Lt++)
              if (_t = on.charCodeAt(Lt), !(_t > 96 && _t < 123 || _t > 64 && _t < 91 || _t > 47 && _t < 59 || _t === 46 || // '.'
              _t === 45 || // '-'
              _t === 95 || // '_'
              _t > 127 && A(_t))) {
                if (_t === 32 || _t < 14 && _t > 8) {
                  ht("missing attribute value"), ce = Lt;
                  continue t;
                }
                if (_t === 61)
                  break;
                ht("illegal attribute name char"), br = !0;
              }
            if (Le = on.substring(ce, Lt), Le === "xmlns:xmlns" && (ht("illegal declaration of xmlns"), br = !0), _t = on.charCodeAt(Lt + 1), _t === 34)
              Lt = on.indexOf('"', ce = Lt + 2), Lt === -1 && (Lt = on.indexOf("'", ce), Lt !== -1 && (ht("attribute value quote missmatch"), br = !0));
            else if (_t === 39)
              Lt = on.indexOf("'", ce = Lt + 2), Lt === -1 && (Lt = on.indexOf('"', ce), Lt !== -1 && (ht("attribute value quote missmatch"), br = !0));
            else
              for (ht("missing attribute value quotes"), br = !0, Lt = Lt + 1; Lt < Ki && (_t = on.charCodeAt(Lt + 1), !(_t === 32 || _t < 14 && _t > 8)); Lt++)
                ;
            for (Lt === -1 && (ht("missing closing quotes"), Lt = Ki, br = !0), br || (Ys = on.substring(ce, Lt)), Le === "xmlns:xml" && Ys !== "http://www.w3.org/XML/1998/namespace" && q("illegal value of xmlns:xml"), ce = Lt; Lt + 1 < Ki && (_t = on.charCodeAt(Lt + 1), !(_t === 32 || _t < 14 && _t > 8)); Lt++)
              ce === Lt && (ht("illegal character after attribute end"), br = !0);
            if (ce = Lt + 1, br)
              continue t;
            if (P_.has(Le)) {
              ht("attribute <" + Le + "> already defined");
              continue;
            }
            if (P_.add(Le), !I) {
              zf[Le] = Ys;
              continue;
            }
            if (O) {
              if (ia = Le === "xmlns" ? "xmlns" : Le.charCodeAt(0) === 120 && Le.substr(0, 6) === "xmlns:" ? Le.substr(6) : null, ia !== null) {
                if (Ln = a(Ys), Xs = g(ia), ts = nt[Ln], !ts) {
                  if (ia === "xmlns" || Xs in K && K[Xs] !== Ln)
                    do
                      ts = "ns" + bt++;
                    while (typeof K[ts] < "u");
                  else
                    ts = ia;
                  nt[Ln] = ts;
                }
                K[ia] !== ts && (gt || (gt = /* @__PURE__ */ Object.create(null)), At = null, sn = null, d(K, gt, ia, ts), ia === "xmlns" && (d(K, gt, g(ts), Ln), gi = ts), d(K, gt, Xs, Ln)), zf[Le] = Ys;
                continue;
              }
              Yi.push(Le, Ys);
              continue;
            }
            Le = k_(Le, gi), Le !== null && (zf[Le] = Ys);
          }
        if (O)
          for (ce = 0, Ki = Yi.length; ce < Ki; ce++)
            Le = k_(Yi[ce++], gi), Ys = Yi[ce], Le !== null && (zf[Le] = Ys);
        return Ju = zf;
      }
      function $I() {
        for (var Ln = /(\r\n|\r|\n)/g, Xs = 0, gi = 0, Yi = 0, ce = mt, on, Ki; wt >= Yi && (on = Ln.exec($), !(!on || (ce = on[0].length + on.index, ce > wt))); )
          Xs += 1, Yi = ce;
        return wt == -1 ? (gi = ce, Ki = $.substring(mt)) : mt === 0 ? Ki = $.substring(mt, wt) : (gi = wt - Yi, Ki = mt == -1 ? $.substring(wt) : $.substring(wt, mt + 1)), {
          data: Ki,
          line: Xs,
          column: gi
        };
      }
      for (z = $I, P && (Jr = Object.create({}, {
        name: h(function() {
          return xe;
        }),
        originalName: h(function() {
          return Bl;
        }),
        attrs: h(cA),
        ns: h(function() {
          return sn || (sn = Object.assign(/* @__PURE__ */ Object.create(null), K)), sn;
        })
      })); mt !== -1; ) {
        if ($.charCodeAt(mt) === 60 ? wt = mt : wt = $.indexOf("<", mt), wt === -1) {
          if (pt)
            return $.substring(mt);
          if (rt.length)
            return q("unexpected end of file");
          if (!F)
            return q("missing start tag");
          mt < $.length && $.substring(mt).trim() && ht(l);
          return;
        }
        if (F || (F = !0), mt !== wt) {
          if (rt.length) {
            if (qn = $.substring(mt, wt), Rt = E(qn, 0), Rt !== -1)
              return wt = mt + Rt, q("invalid character reference");
            if (_ && (_(qn, a, z), tt))
              return;
          } else if ($.substring(mt, wt).trim() && (ht(l), tt))
            return;
        }
        if (ct = $.charCodeAt(wt + 1), ct === 33) {
          if (kt = $.charCodeAt(wt + 2), kt === 91 && $.substr(wt + 3, 6) === "CDATA[") {
            if (mt = $.indexOf("]]>", wt), mt === -1)
              return pt ? $.substring(wt) : q("unclosed cdata");
            if (R && (R($.substring(wt + 9, mt), z), tt))
              return;
            mt += 3;
            continue;
          }
          if (kt === 45 && $.charCodeAt(wt + 3) === 45) {
            if (mt = $.indexOf("-->", wt), mt === -1)
              return pt ? $.substring(wt) : q("unclosed comment");
            if (Q && (Q($.substring(wt + 4, mt), a, z), tt))
              return;
            mt += 3;
            continue;
          }
        }
        if (ct === 63) {
          if (mt = $.indexOf("?>", wt), mt === -1)
            return pt ? $.substring(wt) : q("unclosed question");
          if (lt && (lt($.substring(wt, mt + 2), z), tt))
            return;
          mt += 2;
          continue;
        }
        for (Rt = wt + 1; ; Rt++) {
          if (Re = $.charCodeAt(Rt), isNaN(Re))
            return pt ? $.substring(wt) : (mt = -1, q("unclosed tag"));
          if (Re === 34) {
            if (kt = $.indexOf('"', Rt + 1), kt === -1 && pt)
              return $.substring(wt);
            Rt = kt !== -1 ? kt : Rt;
          } else if (Re === 39) {
            if (kt = $.indexOf("'", Rt + 1), kt === -1 && pt)
              return $.substring(wt);
            Rt = kt !== -1 ? kt : Rt;
          } else if (Re === 62) {
            mt = Rt;
            break;
          }
        }
        if (ct === 33) {
          if (j && (j($.substring(wt, mt + 1), a, z), tt))
            return;
          mt += 1;
          continue;
        }
        if (Ju = {}, ct === 47) {
          if (Ot = !1, wn = !0, !rt.length)
            return q("missing open tag");
          if (Rt = xe = rt.pop(), kt = wt + 2 + Rt.length, $.substring(wt + 2, kt) !== Rt)
            return q("closing tag mismatch");
          for (; kt < mt; kt++)
            if (ct = $.charCodeAt(kt), !(ct === 32 || ct > 8 && ct < 14))
              return q("close tag");
        } else {
          if ($.charCodeAt(mt - 1) === 47 ? (Rt = xe = $.substring(wt + 1, mt - 1), Ot = !0, wn = !0) : (Rt = xe = $.substring(wt + 1, mt), Ot = !0, wn = !1), !(ct > 96 && ct < 123 || ct > 64 && ct < 91 || ct === 95 || ct === 58 || ct > 127 && w(ct)))
            return q("illegal first char nodeName");
          for (kt = 1, me = Rt.length; kt < me; kt++)
            if (ct = Rt.charCodeAt(kt), !(ct > 96 && ct < 123 || ct > 64 && ct < 91 || ct > 47 && ct < 59 || ct === 45 || ct === 95 || ct == 46 || ct > 127 && A(ct))) {
              if (ct === 32 || ct < 14 && ct > 8) {
                xe = Rt.substring(0, kt), Ju = null;
                break;
              }
              return q("invalid nodeName");
            }
          if (me = E(Rt, kt), me !== -1)
            return wt += me + 1, q("invalid character reference");
          wn || rt.push(xe);
        }
        if (I) {
          Ot && (gt = null, Ju === null && (O = Rt.indexOf("xmlns", kt) !== -1) && (zl = kt, Gs = Rt, cA(), O = !1), wn || st.push(gt)), Bl = xe, At === null && (At = /* @__PURE__ */ Object.create(null));
          var T_ = At[xe];
          if (T_ !== void 0)
            xe = T_;
          else {
            if (ct = xe.indexOf(":"), ct !== -1) {
              if (Rn = K[xe.substring(0, ct)], !Rn)
                return q("missing namespace on <" + Bl + ">");
              xe = xe.substr(ct + 1);
            } else
              Rn = K.xmlns;
            Rn && (xe = Rn + ":" + xe), At[Bl] = xe;
          }
        }
        if (Ot && (zl = kt, Gs = Rt, C && (P ? C(Jr, a, wn, z) : C(xe, cA, a, wn, z), tt)))
          return;
        if (wn) {
          if (M && (M(P ? Jr : xe, a, Ot, z), tt))
            return;
          I && (Ot || (gt = st.pop()), gt && (f(K, gt), gt = null, At = null, sn = null));
        }
        mt += 1;
      }
    }
  }
  return new T(i);
}
function RL(i, t, e, n) {
  var r = !1, s = function() {
    if (r)
      throw new Error("Errored");
  }, a, l = new OL(), c = function(f) {
    s(), l.write(f);
  }, u = function() {
    s(), l.end(), a();
  }, h = new Promise(function(d, f) {
    a = d;
    var g = function(S) {
      throw r = !0, S;
    }, v = function(S, x) {
      n && n(x(S), i);
    }, b = function(S) {
      n && n(S, i);
    }, E = function(S, x, T, k, P) {
      if (t) {
        var _ = x();
        for (var C in _)
          _[WA(C, !0)] = T(_[C]);
        t(WA(S), _, i);
      }
    }, w = function(S) {
      e && e(WA(S), i);
    };
    l.on("error", g), l.on("text", v), l.on("cdata", b), l.on("openTag", E), l.on("closeTag", w);
  });
  return {
    promise: h,
    write: c,
    end: u
  };
}
function WA(i, t) {
  for (var e = 0; e < i.length; ) {
    if (i[e] === ":" && !(t && e === 5 && i.slice(0, 5) === "xmlns"))
      return i.slice(e + 1);
    e++;
  }
  return i;
}
function tE(i) {
  "@babel/helpers - typeof";
  return tE = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, tE(i);
}
function LL(i, t, e) {
  return Object.defineProperty(i, "prototype", { writable: !1 }), i;
}
function FL(i, t) {
  if (!(i instanceof t))
    throw new TypeError("Cannot call a class as a function");
}
function NL(i, t) {
  if (typeof t != "function" && t !== null)
    throw new TypeError("Super expression must either be null or a function");
  i.prototype = Object.create(t && t.prototype, { constructor: { value: i, writable: !0, configurable: !0 } }), Object.defineProperty(i, "prototype", { writable: !1 }), t && ug(i, t);
}
function BL(i) {
  var t = xI();
  return function() {
    var n = hg(i), r;
    if (t) {
      var s = hg(this).constructor;
      r = Reflect.construct(n, arguments, s);
    } else
      r = n.apply(this, arguments);
    return zL(this, r);
  };
}
function zL(i, t) {
  if (t && (tE(t) === "object" || typeof t == "function"))
    return t;
  if (t !== void 0)
    throw new TypeError("Derived constructors may only return object or undefined");
  return jL(i);
}
function jL(i) {
  if (i === void 0)
    throw new ReferenceError("this hasn't been initialised - super() hasn't been called");
  return i;
}
function eE(i) {
  var t = typeof Map == "function" ? /* @__PURE__ */ new Map() : void 0;
  return eE = function(n) {
    if (n === null || !UL(n)) return n;
    if (typeof n != "function")
      throw new TypeError("Super expression must either be null or a function");
    if (typeof t < "u") {
      if (t.has(n)) return t.get(n);
      t.set(n, r);
    }
    function r() {
      return o0(n, arguments, hg(this).constructor);
    }
    return r.prototype = Object.create(n.prototype, { constructor: { value: r, enumerable: !1, writable: !0, configurable: !0 } }), ug(r, n);
  }, eE(i);
}
function o0(i, t, e) {
  return xI() ? o0 = Reflect.construct.bind() : o0 = function(r, s, a) {
    var l = [null];
    l.push.apply(l, s);
    var c = Function.bind.apply(r, l), u = new c();
    return a && ug(u, a.prototype), u;
  }, o0.apply(null, arguments);
}
function xI() {
  if (typeof Reflect > "u" || !Reflect.construct || Reflect.construct.sham) return !1;
  if (typeof Proxy == "function") return !0;
  try {
    return Boolean.prototype.valueOf.call(Reflect.construct(Boolean, [], function() {
    })), !0;
  } catch {
    return !1;
  }
}
function UL(i) {
  return Function.toString.call(i).indexOf("[native code]") !== -1;
}
function ug(i, t) {
  return ug = Object.setPrototypeOf ? Object.setPrototypeOf.bind() : function(n, r) {
    return n.__proto__ = r, n;
  }, ug(i, t);
}
function hg(i) {
  return hg = Object.setPrototypeOf ? Object.getPrototypeOf.bind() : function(e) {
    return e.__proto__ || Object.getPrototypeOf(e);
  }, hg(i);
}
var Ph = /* @__PURE__ */ function(i) {
  NL(e, i);
  var t = BL(e);
  function e(n) {
    var r;
    return FL(this, e), r = t.call(this, n), r.name = "InvalidSpreadsheetError", r;
  }
  return LL(e);
}(/* @__PURE__ */ eE(Error));
function HL(i, t, e, n, r, s) {
  var a = RL(t, e, n, r);
  return s ? l(a, i, s) : (a.write(i), a.end()), a.promise.then(function(c) {
    return c;
  }, function(c) {
    var u = new Ph(c.message);
    throw u.stack = c.stack, u.cause = c, u;
  });
  function l(c, u, h) {
    for (var d = 7, f = 64 * 1024, g = f, v = function() {
      var E = Date.now();
      if (u.length > g) {
        c.write(u.slice(0, g)), h && h(!1), u = u.slice(g);
        var w = Date.now() - E;
        return w < d * 0.5 ? g *= 2 : w > d && g >= 2 * f && (g /= 2), !0;
      } else
        return c.write(u), c.end(), h && h(!0), !1;
    }; v(); )
      ;
  }
}
var ji = Uint8Array, vh = Uint16Array, $L = Int32Array, CI = new ji([
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  1,
  1,
  1,
  1,
  2,
  2,
  2,
  2,
  3,
  3,
  3,
  3,
  4,
  4,
  4,
  4,
  5,
  5,
  5,
  5,
  0,
  /* unused */
  0,
  0,
  /* impossible */
  0
]), kI = new ji([
  0,
  0,
  0,
  0,
  1,
  1,
  2,
  2,
  3,
  3,
  4,
  4,
  5,
  5,
  6,
  6,
  7,
  7,
  8,
  8,
  9,
  9,
  10,
  10,
  11,
  11,
  12,
  12,
  13,
  13,
  /* unused */
  0,
  0
]), VL = new ji([16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]), TI = function(i, t) {
  for (var e = new vh(31), n = 0; n < 31; ++n)
    e[n] = t += 1 << i[n - 1];
  for (var r = new $L(e[30]), n = 1; n < 30; ++n)
    for (var s = e[n]; s < e[n + 1]; ++s)
      r[s] = s - e[n] << 5 | n;
  return { b: e, r };
}, PI = TI(CI, 2), MI = PI.b, WL = PI.r;
MI[28] = 258, WL[258] = 28;
var GL = TI(kI, 0), XL = GL.b, nE = new vh(32768);
for (var oe = 0; oe < 32768; ++oe) {
  var sa = (oe & 43690) >> 1 | (oe & 21845) << 1;
  sa = (sa & 52428) >> 2 | (sa & 13107) << 2, sa = (sa & 61680) >> 4 | (sa & 3855) << 4, nE[oe] = ((sa & 65280) >> 8 | (sa & 255) << 8) >> 1;
}
var Fp = function(i, t, e) {
  for (var n = i.length, r = 0, s = new vh(t); r < n; ++r)
    i[r] && ++s[i[r] - 1];
  var a = new vh(t);
  for (r = 1; r < t; ++r)
    a[r] = a[r - 1] + s[r - 1] << 1;
  var l;
  if (e) {
    l = new vh(1 << t);
    var c = 15 - t;
    for (r = 0; r < n; ++r)
      if (i[r])
        for (var u = r << 4 | i[r], h = t - i[r], d = a[i[r] - 1]++ << h, f = d | (1 << h) - 1; d <= f; ++d)
          l[nE[d] >> c] = u;
  } else
    for (l = new vh(n), r = 0; r < n; ++r)
      i[r] && (l[r] = nE[a[i[r] - 1]++] >> 15 - i[r]);
  return l;
}, Iy = new ji(288);
for (var oe = 0; oe < 144; ++oe)
  Iy[oe] = 8;
for (var oe = 144; oe < 256; ++oe)
  Iy[oe] = 9;
for (var oe = 256; oe < 280; ++oe)
  Iy[oe] = 7;
for (var oe = 280; oe < 288; ++oe)
  Iy[oe] = 8;
var II = new ji(32);
for (var oe = 0; oe < 32; ++oe)
  II[oe] = 5;
var YL = /* @__PURE__ */ Fp(Iy, 9, 1), KL = /* @__PURE__ */ Fp(II, 5, 1), GA = function(i) {
  for (var t = i[0], e = 1; e < i.length; ++e)
    i[e] > t && (t = i[e]);
  return t;
}, Er = function(i, t, e) {
  var n = t / 8 | 0;
  return (i[n] | i[n + 1] << 8) >> (t & 7) & e;
}, XA = function(i, t) {
  var e = t / 8 | 0;
  return (i[e] | i[e + 1] << 8 | i[e + 2] << 16) >> (t & 7);
}, qL = function(i) {
  return (i + 7) / 8 | 0;
}, b_ = function(i, t, e) {
  return (t == null || t < 0) && (t = 0), (e == null || e > i.length) && (e = i.length), new ji(i.subarray(t, e));
}, QL = [
  "unexpected EOF",
  "invalid block type",
  "invalid length/literal",
  "invalid distance",
  "stream finished",
  "no stream handler",
  ,
  // determined by compression function
  "no callback",
  "invalid UTF-8 data",
  "invalid extra field",
  "date not in range 1980-2099",
  "filename too long",
  "stream finishing",
  "invalid zip data",
  // determined by unknown compression method
  "comment too long"
], Fi = function(i, t, e) {
  var n = new Error(t || QL[i]);
  if (n.code = i, Error.captureStackTrace && Error.captureStackTrace(n, Fi), !e)
    throw n;
  return n;
}, ZL = function(i, t, e, n) {
  var r = i.length, s = n ? n.length : 0, a = r * 8, l = !e, c = t.i, u = l || c != 2, h = t.f || 0, d = t.p || 0, f = t.b || 0, g = t.l, v = t.d, b = t.m, E = t.n;
  if (!r || h && !g)
    return l ? new ji(0) : e.subarray(0, t.b || 0);
  l && (e = new ji(r * 3));
  var w = function(ot) {
    var Pt = e.length;
    if (ot > Pt) {
      var $ = new ji(Math.max(Pt * 2, ot));
      $.set(e), e = $;
    }
  };
  do {
    if (!g) {
      h = Er(i, d, 1);
      var A = Er(i, d + 1, 3);
      if (d += 3, A)
        if (A == 1)
          g = YL, v = KL, b = 9, E = 5;
        else if (A == 2) {
          var k = Er(i, d, 31) + 257, P = Er(i, d + 10, 15) + 4, _ = k + Er(i, d + 5, 31) + 1;
          d += 14;
          for (var C = new ji(_), M = new ji(19), R = 0; R < P; ++R)
            M[VL[R]] = Er(i, d + R * 3, 7);
          d += P * 3;
          for (var N = GA(M), H = (1 << N) - 1, Q = Fp(M, N, 1), R = 0; R < _; ) {
            var lt = Q[Er(i, d, H)];
            d += lt & 15;
            var S = lt >> 4;
            if (S < 16)
              C[R++] = S;
            else {
              var j = 0, z = 0;
              for (S == 16 ? (z = 3 + Er(i, d, 3), d += 2, j = C[R - 1]) : S == 17 ? (z = 3 + Er(i, d, 7), d += 3) : S == 18 && (z = 11 + Er(i, d, 127), d += 7); z--; )
                C[R++] = j;
            }
          }
          var B = C.subarray(0, k), F = C.subarray(k);
          b = GA(B), E = GA(F), g = Fp(B, b, 1), v = Fp(F, E, 1);
        } else
          Fi(1);
      else {
        var S = qL(d) + 4, x = i[S - 4] | i[S - 3] << 8, T = S + x;
        if (T > r) {
          Fi(0);
          break;
        }
        u && w(f + x), e.set(i.subarray(S, Math.min(T, S + e.length - f)), f), t.b = f += x, t.p = d = T * 8, t.f = h;
        continue;
      }
      if (d > a) {
        Fi(0);
        break;
      }
    }
    u && w(f + 131072);
    for (var X = (1 << b) - 1, O = (1 << E) - 1, I = d; ; I = d) {
      var j = g[XA(i, d) & X], L = j >> 4;
      if (d += j & 15, d > a) {
        Fi(0);
        break;
      }
      if (j || Fi(2), L < 256)
        e[f++] = L;
      else if (L == 256) {
        I = d, g = null;
        break;
      } else {
        var tt = L - 254;
        if (L > 264) {
          var R = L - 257, st = CI[R];
          tt = Er(i, d, (1 << st) - 1) + MI[R], d += st;
        }
        var K = v[XA(i, d) & O], rt = K >> 4;
        K || Fi(3), d += K & 15;
        var F = XL[rt];
        if (rt > 3) {
          var st = kI[rt];
          F += XA(i, d) & (1 << st) - 1, d += st;
        }
        if (d > a) {
          Fi(0);
          break;
        }
        u && w(f + 131072);
        var nt = f + tt;
        if (f < F) {
          var q = s - F, ht = Math.min(F, nt);
          for (q + f < 0 && Fi(3); f < ht; ++f)
            e[f] = n[q + f];
        }
        for (; f < nt; ++f)
          e[f] = e[f - F];
      }
    }
    t.l = g, t.p = I, t.b = f, t.f = h, g && (h = 1, t.m = b, t.d = v, t.n = E);
  } while (!h && (u || f < e.length));
  return f != e.length && l ? b_(e, 0, f) : e.subarray(0, f);
}, JL = /* @__PURE__ */ new ji(0), Bs = function(i, t) {
  return i[t] | i[t + 1] << 8;
}, pr = function(i, t) {
  return (i[t] | i[t + 1] << 8 | i[t + 2] << 16 | i[t + 3] << 24) >>> 0;
}, Np = function(i, t) {
  return pr(i, t) + pr(i, t + 4) * 4294967296;
};
function tF(i, t) {
  return ZL(i, { i: 2 }, t && t.out, t && t.dictionary);
}
var iE = typeof TextDecoder < "u" && /* @__PURE__ */ new TextDecoder(), eF = 0;
try {
  iE.decode(JL, { stream: !0 }), eF = 1;
} catch {
}
var nF = function(i) {
  for (var t = "", e = 0; ; ) {
    var n = i[e++], r = (n > 127) + (n > 223) + (n > 239);
    if (e + r > i.length)
      return { s: t, r: b_(i, e - 1) };
    r ? r == 3 ? (n = ((n & 15) << 18 | (i[e++] & 63) << 12 | (i[e++] & 63) << 6 | i[e++] & 63) - 65536, t += String.fromCharCode(55296 | n >> 10, 56320 | n & 1023)) : r & 1 ? t += String.fromCharCode((n & 31) << 6 | i[e++] & 63) : t += String.fromCharCode((n & 15) << 12 | (i[e++] & 63) << 6 | i[e++] & 63) : t += String.fromCharCode(n);
  }
};
function rE(i, t) {
  if (t) {
    for (var e = "", n = 0; n < i.length; n += 16384)
      e += String.fromCharCode.apply(null, i.subarray(n, n + 16384));
    return e;
  } else {
    if (iE)
      return iE.decode(i);
    var r = nF(i), s = r.s, e = r.r;
    return e.length && Fi(8), s;
  }
}
var iF = function(i, t) {
  return t + 30 + Bs(i, t + 26) + Bs(i, t + 28);
}, rF = function(i, t, e) {
  return t ? rE(i) : e ? e(i) : rE(i, !0);
}, sF = function(i) {
  return new Date((i >> 25) + 1980, (i >> 21 & 15) - 1, i >> 16 & 31, i >> 11 & 31, i >> 5 & 63, (i & 31) << 1);
}, oF = function(i, t, e) {
  var n = Bs(i, t + 28), r = Bs(i, t + 30), s = rF(i.subarray(t + 46, t + 46 + n), Bs(i, t + 8) & 2048, e), a = t + 46 + n, l = aF(i, a, r, pr(i, t + 20), pr(i, t + 24), pr(i, t + 42)), c = l[0], u = l[1], h = l[2];
  return [Bs(i, t + 10), sF(pr(i, t + 12)), c, u, s, a + r + Bs(i, t + 32), pr(i, t + 38), h];
}, aF = function(i, t, e, n, r, s) {
  var a = n == 4294967295, l = r == 4294967295, c = s == 4294967295, u = t + e, h = a + l + c;
  if (h) {
    for (; t + 4 < u; t += 4 + Bs(i, t + 2))
      if (Bs(i, t) == 1)
        return [
          a ? Np(i, t + 4 + 8 * l) : n,
          l ? Np(i, t + 4) : r,
          c ? Np(i, t + 4 + 8 * (l + a)) : s,
          1
        ];
  }
  return [n, r, s, 0];
};
function lF(i, t) {
  for (var e = /* @__PURE__ */ Object.create(null), n = i.length, r = n - 22; pr(i, r) != 101010256; --r)
    (r < 0 || n - r > 65558) && Fi(13);
  var s = Bs(i, r + 8), a = pr(i, r + 16);
  if (pr(i, r - 20) == 117853008) {
    var l = Np(i, r - 12);
    pr(i, l) == 101075792 && (s = pr(i, l + 32), a = Np(i, l + 48));
  }
  if (!s)
    return e;
  for (var c = t && t.filter, u = t && t.filenameDecoder, h = 0; h < s; ++h) {
    var d = oF(i, a, u), f = d[0], g = d[1], v = d[2], b = d[3], E = d[4], w = d[5], A = d[6], S = d[7], x = iF(i, S);
    a = w, (a > n || x + v > n || f == 8 && b > v * 1032) && Fi(13), (!c || c({
      name: E,
      compression: f,
      mtime: g,
      attrs: A,
      size: v,
      originalSize: b
    })) && (f ? f == 8 ? e[E] = tF(i.subarray(x, x + v), { out: new ji(b) }) : Fi(14, "unknown compression type " + f) : e[E] = b_(i, x, x + v));
  }
  return e;
}
function sE(i) {
  "@babel/helpers - typeof";
  return sE = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, sE(i);
}
function cF(i, t, e) {
  return Object.defineProperty(i, "prototype", { writable: !1 }), i;
}
function uF(i, t) {
  if (!(i instanceof t))
    throw new TypeError("Cannot call a class as a function");
}
function hF(i, t) {
  if (typeof t != "function" && t !== null)
    throw new TypeError("Super expression must either be null or a function");
  i.prototype = Object.create(t && t.prototype, { constructor: { value: i, writable: !0, configurable: !0 } }), Object.defineProperty(i, "prototype", { writable: !1 }), t && dg(i, t);
}
function dF(i) {
  var t = DI();
  return function() {
    var n = fg(i), r;
    if (t) {
      var s = fg(this).constructor;
      r = Reflect.construct(n, arguments, s);
    } else
      r = n.apply(this, arguments);
    return fF(this, r);
  };
}
function fF(i, t) {
  if (t && (sE(t) === "object" || typeof t == "function"))
    return t;
  if (t !== void 0)
    throw new TypeError("Derived constructors may only return object or undefined");
  return pF(i);
}
function pF(i) {
  if (i === void 0)
    throw new ReferenceError("this hasn't been initialised - super() hasn't been called");
  return i;
}
function oE(i) {
  var t = typeof Map == "function" ? /* @__PURE__ */ new Map() : void 0;
  return oE = function(n) {
    if (n === null || !gF(n)) return n;
    if (typeof n != "function")
      throw new TypeError("Super expression must either be null or a function");
    if (typeof t < "u") {
      if (t.has(n)) return t.get(n);
      t.set(n, r);
    }
    function r() {
      return a0(n, arguments, fg(this).constructor);
    }
    return r.prototype = Object.create(n.prototype, { constructor: { value: r, enumerable: !1, writable: !0, configurable: !0 } }), dg(r, n);
  }, oE(i);
}
function a0(i, t, e) {
  return DI() ? a0 = Reflect.construct.bind() : a0 = function(r, s, a) {
    var l = [null];
    l.push.apply(l, s);
    var c = Function.bind.apply(r, l), u = new c();
    return a && dg(u, a.prototype), u;
  }, a0.apply(null, arguments);
}
function DI() {
  if (typeof Reflect > "u" || !Reflect.construct || Reflect.construct.sham) return !1;
  if (typeof Proxy == "function") return !0;
  try {
    return Boolean.prototype.valueOf.call(Reflect.construct(Boolean, [], function() {
    })), !0;
  } catch {
    return !1;
  }
}
function gF(i) {
  return Function.toString.call(i).indexOf("[native code]") !== -1;
}
function dg(i, t) {
  return dg = Object.setPrototypeOf ? Object.setPrototypeOf.bind() : function(n, r) {
    return n.__proto__ = r, n;
  }, dg(i, t);
}
function fg(i) {
  return fg = Object.setPrototypeOf ? Object.getPrototypeOf.bind() : function(e) {
    return e.__proto__ || Object.getPrototypeOf(e);
  }, fg(i);
}
var OI = /* @__PURE__ */ function(i) {
  hF(e, i);
  var t = dF(e);
  function e() {
    return uF(this, e), t.apply(this, arguments);
  }
  return cF(e);
}(/* @__PURE__ */ oE(Error));
function RI(i) {
  var t = new OI(i.message);
  return i.stack && (t.stack = i.stack), Error.captureStackTrace && Error.captureStackTrace(t, RI), t.cause = i, t;
}
function mF(i, t) {
  try {
    return lF(i, yF(t));
  } catch (e) {
    vF(e);
  }
}
function yF() {
  var i = arguments.length > 0 && arguments[0] !== void 0 ? arguments[0] : {}, t = i.filter;
  return {
    // Ignore certain types of files.
    filter: function(n) {
      return t ? t({
        path: n.name
      }) : !0;
    }
  };
}
function vF(i) {
  throw typeof i.code == "number" ? RI(i) : i;
}
function aE(i) {
  "@babel/helpers - typeof";
  return aE = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, aE(i);
}
function wF(i, t, e) {
  return Object.defineProperty(i, "prototype", { writable: !1 }), i;
}
function AF(i, t) {
  if (!(i instanceof t))
    throw new TypeError("Cannot call a class as a function");
}
function bF(i, t) {
  if (typeof t != "function" && t !== null)
    throw new TypeError("Super expression must either be null or a function");
  i.prototype = Object.create(t && t.prototype, { constructor: { value: i, writable: !0, configurable: !0 } }), Object.defineProperty(i, "prototype", { writable: !1 }), t && pg(i, t);
}
function SF(i) {
  var t = LI();
  return function() {
    var n = gg(i), r;
    if (t) {
      var s = gg(this).constructor;
      r = Reflect.construct(n, arguments, s);
    } else
      r = n.apply(this, arguments);
    return EF(this, r);
  };
}
function EF(i, t) {
  if (t && (aE(t) === "object" || typeof t == "function"))
    return t;
  if (t !== void 0)
    throw new TypeError("Derived constructors may only return object or undefined");
  return _F(i);
}
function _F(i) {
  if (i === void 0)
    throw new ReferenceError("this hasn't been initialised - super() hasn't been called");
  return i;
}
function lE(i) {
  var t = typeof Map == "function" ? /* @__PURE__ */ new Map() : void 0;
  return lE = function(n) {
    if (n === null || !xF(n)) return n;
    if (typeof n != "function")
      throw new TypeError("Super expression must either be null or a function");
    if (typeof t < "u") {
      if (t.has(n)) return t.get(n);
      t.set(n, r);
    }
    function r() {
      return l0(n, arguments, gg(this).constructor);
    }
    return r.prototype = Object.create(n.prototype, { constructor: { value: r, enumerable: !1, writable: !0, configurable: !0 } }), pg(r, n);
  }, lE(i);
}
function l0(i, t, e) {
  return LI() ? l0 = Reflect.construct.bind() : l0 = function(r, s, a) {
    var l = [null];
    l.push.apply(l, s);
    var c = Function.bind.apply(r, l), u = new c();
    return a && pg(u, a.prototype), u;
  }, l0.apply(null, arguments);
}
function LI() {
  if (typeof Reflect > "u" || !Reflect.construct || Reflect.construct.sham) return !1;
  if (typeof Proxy == "function") return !0;
  try {
    return Boolean.prototype.valueOf.call(Reflect.construct(Boolean, [], function() {
    })), !0;
  } catch {
    return !1;
  }
}
function xF(i) {
  return Function.toString.call(i).indexOf("[native code]") !== -1;
}
function pg(i, t) {
  return pg = Object.setPrototypeOf ? Object.setPrototypeOf.bind() : function(n, r) {
    return n.__proto__ = r, n;
  }, pg(i, t);
}
function gg(i) {
  return gg = Object.setPrototypeOf ? Object.getPrototypeOf.bind() : function(e) {
    return e.__proto__ || Object.getPrototypeOf(e);
  }, gg(i);
}
var CF = {
  XLS_FILE_NOT_SUPPORTED: "You passed a legacy `.xls` file. Only `.xlsx` files are supported",
  FILE_NOT_SUPPORTED: "Doesn't look like an `.xlsx` file",
  INVALID_ZIP: "Couldn't unzip `.xlsx` file contents",
  NO_DATA: "No data"
}, mg = /* @__PURE__ */ function(i) {
  bF(e, i);
  var t = SF(e);
  function e(n, r) {
    var s;
    return AF(this, e), s = t.call(this, CF[n] || n), s.code = n, s.name = "InvalidInputError", s.cause = r, s;
  }
  return wF(e);
}(/* @__PURE__ */ lE(Error));
function kF(i) {
  var t = i.path;
  return t.endsWith(".xml") || t.endsWith(".xml.rels");
}
var TF = [80, 75], FI = [208, 207, 17, 224], c0 = [TF, FI], PF = c0.indexOf(FI);
function MF() {
  var i, t = IF(c0), e = 0;
  return function(n) {
    if (isNaN(i)) {
      var r;
      t = t.filter(function(s) {
        if (n === c0[s][e])
          return c0[s].length === e + 1 && (r = s), !0;
      }), t.length === 1 ? i = r : t.length === 0 && (i = -1);
    }
    return e++, i;
  };
}
function IF(i) {
  for (var t = [], e = 0; e < i.length; )
    t.push(e), e++;
  return t;
}
function DF(i, t) {
  var e = typeof Symbol < "u" && i[Symbol.iterator] || i["@@iterator"];
  if (e) return (e = e.call(i)).next.bind(e);
  if (Array.isArray(i) || (e = OF(i)) || t) {
    e && (i = e);
    var n = 0;
    return function() {
      return n >= i.length ? { done: !0 } : { done: !1, value: i[n++] };
    };
  }
  throw new TypeError(`Invalid attempt to iterate non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function OF(i, t) {
  if (i) {
    if (typeof i == "string") return gC(i, t);
    var e = Object.prototype.toString.call(i).slice(8, -1);
    if (e === "Object" && i.constructor && (e = i.constructor.name), e === "Map" || e === "Set") return Array.from(i);
    if (e === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(e)) return gC(i, t);
  }
}
function gC(i, t) {
  (t == null || t > i.length) && (t = i.length);
  for (var e = 0, n = new Array(t); e < t; e++) n[e] = i[e];
  return n;
}
function RF(i) {
  for (var t = MF(), e = DF(i), n; !(n = e()).done; ) {
    var r = n.value;
    if (LF(r, t))
      return;
  }
  FF(i.length);
}
function LF(i, t) {
  var e = t(i);
  if (e !== void 0) {
    if (e === PF)
      throw new mg("XLS_FILE_NOT_SUPPORTED");
    if (e < 0)
      throw new mg("FILE_NOT_SUPPORTED");
    return !0;
  }
}
function FF(i) {
  throw new mg(i === 0 ? "NO_DATA" : "FILE_NOT_SUPPORTED");
}
function mC(i) {
  return ArrayBuffer.isView(i) ? new Uint8Array(i.buffer, i.byteOffset, i.byteLength) : new Uint8Array(i);
}
var u0;
function wh(i) {
  var t = Date.now(), e = typeof global < "u" ? !!global.READ_EXCEL_FILE_CHECKPOINTS : typeof window < "u" ? !!window.READ_EXCEL_FILE_CHECKPOINTS : !1;
  e && (u0 && console.log("  -", t - u0, "ms"), console.log("*", i)), u0 = t;
}
function NF() {
  u0 = void 0;
}
function BF(i, t) {
  return NF(), wh("unpack files"), zF(i).then(function(e) {
    return RF(e), mF(e, {
      filter: kF
    });
  }).then(function(e) {
    return e;
  }, function(e) {
    throw e instanceof OI ? new mg("INVALID_ZIP", e.cause) : e;
  });
}
function zF(i) {
  return i instanceof Blob ? i.arrayBuffer().then(mC) : i instanceof ArrayBuffer || ArrayBuffer.isView(i) ? Promise.resolve(i).then(mC) : Promise.reject(new mg("INPUT_TYPE_NOT_SUPPORTED"));
}
function yg(i) {
  return i.indexOf("_x") < 0 ? i : i.replace(/_x([0-9A-Fa-f]{4})_/g, function(t, e) {
    return String.fromCharCode(parseInt(e, 16));
  });
}
function NI(i) {
  if (i === "1" || i === "true")
    return !0;
  if (i === "0" || i === "false")
    return !1;
  throw new Ph("Not a boolean: ".concat(i));
}
function jF(i, t) {
  var e = n();
  return t(i, e, s, null, null).then(function() {
    return r(e);
  });
  function n() {
    return {
      workbookPr: void 0,
      sheets: []
    };
  }
  function r(a) {
    return {
      epoch1904: a.workbookPr ? a.workbookPr.epoch1904 : !1,
      sheets: a.sheets
    };
  }
  function s(a, l, c) {
    a === "workbookPr" ? c.workbookPr || (c.workbookPr = {}, l.date1904 && (c.workbookPr.epoch1904 = NI(l.date1904))) : a === "sheet" && l.name && c.sheets.push({
      // `sheetId` attribute value is an arbitrary, `1`-based unique positive integer
      // assigned to a worksheet, typically starting at `1` for the first sheet.
      //  Deleting and adding new sheets might cause the sheetId values to become non-sequential.
      // For example, `sheetId`s could be `1`, `2`, `4`, if sheet `3` was deleted.
      id: Number(l.sheetId),
      // A sheet name could potentially include _xHHHH_ escaped characters.
      name: yg(l.name),
      relationId: l.id
    });
  }
}
function UF(i, t) {
  var e = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/", n = "http://purl.oclc.org/ooxml/officeDocument/relationships/", r = s();
  return t(i, r, l, null, null).then(function() {
    return r;
  });
  function s() {
    return {
      // `sheets` contains the paths to `sheet.xml` files by sheet ID.
      // Here it uses `Object.create(null)` instead of just `{}` to work around
      // a bug when sheet name could be same as a "hidden" property of `{}`,
      // resulting in such sheets being "lost" later when calling `Object.keys(sheets)`.
      // https://github.com/catamphetamine/read-excel-file/pull/138
      sheets: /* @__PURE__ */ Object.create(null),
      sharedStrings: void 0,
      styles: void 0
    };
  }
  function a(h) {
    return h;
  }
  function l(h, d, f) {
    h === "Relationship" && c(f, d.Id, d.Type, d.Target);
  }
  function c(h, d, f, g) {
    switch (f) {
      case e + "styles":
      case n + "styles":
        h.styles = u(g);
        break;
      case e + "sharedStrings":
      case n + "sharedStrings":
        h.sharedStrings = u(g);
        break;
      case e + "worksheet":
      case n + "worksheet":
        h.sheets[d] = u(g);
        break;
    }
  }
  function u(h) {
    return h[0] === "/" ? h.slice(1) : "xl/" + h;
  }
}
function vg(i) {
  "@babel/helpers - typeof";
  return vg = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, vg(i);
}
var HF = ["xfId"];
function yC(i, t) {
  var e = Object.keys(i);
  if (Object.getOwnPropertySymbols) {
    var n = Object.getOwnPropertySymbols(i);
    t && (n = n.filter(function(r) {
      return Object.getOwnPropertyDescriptor(i, r).enumerable;
    })), e.push.apply(e, n);
  }
  return e;
}
function vC(i) {
  for (var t = 1; t < arguments.length; t++) {
    var e = arguments[t] != null ? arguments[t] : {};
    t % 2 ? yC(Object(e), !0).forEach(function(n) {
      $F(i, n, e[n]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(i, Object.getOwnPropertyDescriptors(e)) : yC(Object(e)).forEach(function(n) {
      Object.defineProperty(i, n, Object.getOwnPropertyDescriptor(e, n));
    });
  }
  return i;
}
function $F(i, t, e) {
  return t = VF(t), t in i ? Object.defineProperty(i, t, { value: e, enumerable: !0, configurable: !0, writable: !0 }) : i[t] = e, i;
}
function VF(i) {
  var t = WF(i, "string");
  return vg(t) === "symbol" ? t : String(t);
}
function WF(i, t) {
  if (vg(i) !== "object" || i === null) return i;
  var e = i[Symbol.toPrimitive];
  if (e !== void 0) {
    var n = e.call(i, t);
    if (vg(n) !== "object") return n;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(i);
}
function GF(i, t) {
  if (i == null) return {};
  var e = XF(i, t), n, r;
  if (Object.getOwnPropertySymbols) {
    var s = Object.getOwnPropertySymbols(i);
    for (r = 0; r < s.length; r++)
      n = s[r], !(t.indexOf(n) >= 0) && Object.prototype.propertyIsEnumerable.call(i, n) && (e[n] = i[n]);
  }
  return e;
}
function XF(i, t) {
  if (i == null) return {};
  var e = {}, n = Object.keys(i), r, s;
  for (s = 0; s < n.length; s++)
    r = n[s], !(t.indexOf(r) >= 0) && (e[r] = i[r]);
  return e;
}
function YF(i, t) {
  var e = n();
  return t(i, e, s, a, null).then(function() {
    return r(e);
  });
  function n() {
    return {
      numberFormats: [],
      baseStyles: [],
      // The first `164` elements of the `styles` array are going to be `undefined`
      // because those represent the built-in "default" styles in `.xlsx` specification.
      // These "default" styles have IDs from `0` to `163`, i.e. according to their index.
      styles: [],
      cellStyleXfs: !1,
      cellXfs: !1
    };
  }
  function r(c) {
    return c.styles.map(function(u) {
      if (u.xfId) {
        var h = u.xfId, d = GF(u, HF);
        return vC(vC({}, c.baseStyles[h]), d);
      } else
        return u;
    });
  }
  function s(c, u, h) {
    if (c === "numFmt") {
      var d = Number(u.numFmtId), f = {
        id: d
      };
      d >= 100 && (f.template = yg(u.formatCode)), h.numberFormats[d] = f;
    } else if (c === "cellStyleXfs")
      h.cellStyleXfs = !0;
    else if (c === "cellXfs")
      h.cellXfs = !0;
    else if (c === "xf") {
      if (h.cellStyleXfs)
        h.baseStyles.push(l(u));
      else if (h.cellXfs) {
        var g = l(u, h.numberFormats);
        u.xfId && (g.xfId = Number(u.xfId)), h.styles.push(g);
      }
    }
  }
  function a(c, u) {
    c === "cellStyleXfs" ? u.cellStyleXfs = !1 : c === "cellXfs" && (u.cellXfs = !1);
  }
  function l(c, u) {
    var h = {};
    if (c.numFmtId) {
      var d = Number(c.numFmtId);
      u && u[d] ? h.numberFormat = u[d] : h.numberFormat = {
        id: d
      };
    }
    return h;
  }
}
function KF(i, t) {
  var e = n();
  return t(i, e, s, a, l).then(function() {
    return r(e);
  });
  function n() {
    return {
      si: void 0,
      strings: []
    };
  }
  function r(f) {
    return f.strings;
  }
  function s(f, g, v) {
    f === "si" ? v.si = c() : v.si && u(f, g, v.si);
  }
  function a(f, g) {
    f === "si" ? (g.strings.push(yg(g.si.string)), g.si = void 0) : g.si && h(f, g.si);
  }
  function l(f, g) {
    g.si && d(f, g.si);
  }
  function c() {
    return {
      t: !1,
      r: !1,
      rPh: !1,
      string: ""
    };
  }
  function u(f, g, v) {
    f === "t" ? v.t = !0 : f === "r" ? v.r = !0 : f === "rPh" && (v.rPh = !0);
  }
  function h(f, g) {
    f === "t" ? g.t = !1 : f === "r" ? g.r = !1 : f === "rPh" && (g.rPh = !1);
  }
  function d(f, g) {
    g.rPh || g.t && (g.string += f);
  }
}
function BI(i, t) {
  var e = 1, n = 17, r = 1, s = 24 * 60 * 60 * 1e3, a = 365, l = e + r + 4 * a;
  t && (i += l);
  var c = i - e - (i >= 60 ? r : 0) - (70 * a + n);
  return Math.round(c * s);
}
var qF = /;@$/, QF = /[^a-z0#\?%]+/;
function ZF(i, t, e) {
  var n = e[i];
  return n === void 0 ? e[i] = JF(t) : n;
}
function JF(i) {
  i = i.toLowerCase(), i = i.replace(qF, ""), i = i.replace(/\\./g, " ");
  var t = i.split(";");
  return t.some(e);
  function e(n) {
    n = n.replace(/"[^"]*"/g, " "), n = n.replace(/(\[([smh])\2*\]|[smh]{1,2})[\.\,]00?0?/g, "$1"), n = n.replace(/\[([smh])\1*\]/g, "$1"), n = n.replace(/\[[^\]]*\]/g, ""), n = n.replace(/g(?=e)/g, "g ");
    var r = n.split(QF).filter(function(s) {
      return s;
    });
    return r.length === 0 ? !1 : r.every(function(s) {
      return wC.indexOf(s) >= 0 || // Date format tokens could be written next to each other without any separator.
      // Example: `yyyymmdd` displays "20251216", `hhmm` displays "1330".
      // In that case, every run of the same letter should be a valid date format token.
      // Example: "yyyymmdd" → ["yyyy", "mm", "dd"].
      //
      // A token that has anything else than letters in it, such as "0" in "00e",
      // is not split because it could only come from a numeric format.
      //
      // The "\1" part of the reg exp below is called a "backreference", and "\1*" basically means
      // any number of occurences of the "([a-z])" capture group, so "([a-z])\1*" matches "y", "yy",
      // "yyyy", etc, but it won't match "ym".
      //
      /^[a-z]+$/.test(s) && s.match(/([a-z])\1*/g).every(function(a) {
        return wC.indexOf(a) >= 0;
      });
    });
  }
}
var wC = [
  // Seconds.
  "s",
  // Seconds (min two digits). Example: "05".
  "ss",
  // Minutes. Could also means months, depending on the context. Example: "5".
  "m",
  // Minutes (min two digits). Could also means months, depending on the context. Example: "05".
  "mm",
  // Hours. Example: "1".
  "h",
  // Hours (min two digits). Example: "01".
  "hh",
  // "am" part of "am/pm" or "AM/PM".
  "am",
  // "pm" part of "am/pm" or "AM/PM".
  "pm",
  // "a" part of "a/p" or "A/P".
  "a",
  // "p" part of "a/p" or "A/P".
  "p",
  // Day. Example: "1"
  "d",
  // Day (min two digits). Example: "01"
  "dd",
  // Short, three-letter abbreviation for the day of the week. Example: "Mon"
  "ddd",
  // Full name of the day of the week. Example: "Monday"
  "dddd",
  // Abbreviated weekday name. Example: "Mon", "Tue"
  "aaa",
  // Full weekday name. Example: "Monday", "Tuesday"
  "aaaa",
  // First letter of the weekday name. Example: "M", "T"
  "aaaaa",
  // Month (numeric). Could also mean minutes, depending on the context. Example: "1".
  "m",
  // Month (numeric, min two digits). Could also mean minutes, depending on the context. Example: "01".
  "mm",
  // Month (shortened month name). Example: "Jan".
  "mmm",
  // Month (full month name). Example: "January".
  "mmmm",
  // Month (first letter). Example: "J".
  "mmmmm",
  // Excel typically treats a single `y` the same as `yy` in custom formatting,
  // though standard practice is using `yy` or `yyyy`.
  "y",
  // Two-digit year, with a leading zero if needed. Example: "01".
  "yy",
  // Full year. Example: "2001".
  "yyyy",
  //
  // `e` or `ee` token stands for "era year" and represents an era-based year,
  // primarily supporting Japanese, Taiwanese, or Minguo/Buddhist calendar systems.
  // An example of an "era year" would be Heisei or Reiwa year numbers,
  // or Buddhist Era years which are Gregorian years plus 543.
  //
  // * `e` outputs the era year as a 4-digit (or unpadded) number.
  //   For example, `2026` or `115` depending on the active regional era.
  //   In standard Western/Gregorian locales, Excel often falls back to treating `e`
  //   similarly to a regular year layout.
  //
  // * `ee` outputs a 2-digit padded era year. For example, `26` or `15`.
  //
  // * `eeee` — While `yyyy` is the standard token for a 4-digit year,
  //   `eeee` is historically used for specialized international calendar eras
  //   (like the Japanese or Taiwanese imperial eras). However, in standard
  //   Western/Gregorian system locales, Excel treats `eeee` exactly like `yyyy`.
  "e",
  "ee",
  "eeee",
  //
  // `g`, `gg` and `ggg` tokens stand for the name of an era, such as
  // the Japanese era "令和" or "R", or the Taiwanese era "中華民國" or "民國".
  // They're commonly followed by an era year: `ggge` or `ge`.
  //
  // * `g` — Short era name. Example: "R" or "民國".
  // * `gg` — Abbreviated era name. Example: "令".
  // * `ggg` — Full era name. Example: "令和" or "中華民國".
  "g",
  "gg",
  "ggg",
  //
  // `b`, `bb` and `bbbb` tokens stand for a Buddhist Era year,
  // which is a Gregorian year plus 543.
  //
  // * `bb` — Two-digit Buddhist Era year. Example: "67".
  // * `bbbb` — Full Buddhist Era year. Example: "2567".
  //
  // Excel saves a single `b` as `bb`.
  "b",
  "bb",
  "bbbb"
];
function tN(i, t, e, n) {
  return i.numberFormat ? (
    // Whether it's a "number format" that's conventionally used for storing date timestamps.
    !!(iN.indexOf(i.numberFormat.id) >= 0 || // Whether it's a "number format" that uses a "formatting template"
    // that the developer is certain is a date formatting template.
    t && i.numberFormat.template === t || // Whether the "smart formatting template" feature is not disabled
    // and it has detected that it's a date formatting template by looking at it.
    e && i.numberFormat.template && ZF(i.numberFormat.id, i.numberFormat.template, n))
  ) : !1;
}
var eN = [
  14,
  // mm-dd-yy
  15,
  // d-mmm-yy
  16,
  // d-mmm
  17,
  // mmm-yy
  18,
  // h:mm AM/PM
  19,
  // h:mm:ss AM/PM
  20,
  // h:mm
  21,
  // h:mm:ss
  22,
  // m/d/yy h:mm
  45,
  // mm:ss
  46,
  // [h]:mm:ss
  47
  // mmss.0
], YA = [
  27,
  // [$-404]e/m/d OR yyyy"年"m"月"
  28,
  // [$-404]e"年"m"月"d"日" OR m"月"d"日"
  29,
  // [$-404]e"年"m"月"d"日" OR m"月"d"日"
  30,
  // m/d/yy OR m-d-yy
  31,
  // yyyy"年"m"月"d"日" OR yyyy"年"m"月"d"日"
  32,
  // hh"時"mm"分" OR h"时"mm"分"
  33,
  // hh"時"mm"分"ss"秒" OR h"时"mm"分"ss"秒"
  34,
  // 上午/下午hh"時"mm"分" OR 上午/下午h"时"mm"分"
  35,
  // 上午/下午hh"時"mm"分"ss"秒" OR 上午/下午h"时"mm"分"ss"秒"
  36,
  // [$-404]e/m/d OR yyyy"年"m"月"
  50,
  // [$-404]e/m/d OR yyyy"年"m"月"
  51,
  // [$-404]e"年"m"月"d"日" OR m"月"d"日"
  52,
  // 上午/下午hh"時"mm"分" OR yyyy"年"m"月"
  53,
  // 上午/下午hh"時"mm"分"ss"秒" OR m"月"d"日"
  54,
  // [$-404]e"年"m"月"d"日" OR m"月"d"日"
  55,
  // 上午/下午hh"時"mm"分" OR 上午/下午h"时"mm"分"
  56,
  // 上午/下午hh"時"mm"分"ss"秒" OR 上午/下午h"时"mm"分"ss"秒"
  57,
  // [$-404]e/m/d OR yyyy"年"m"月"
  58
  // [$-404]e"年"m"月"d"日" OR m"月"d"日"
], AC = [
  27,
  // [$-411]ge.m.d OR yyyy"年" mm"月" dd"日"
  28,
  // [$-411]ggge"年"m"月"d"日" OR mm-dd
  29,
  // [$-411]ggge"年"m"月"d"日" OR mm-dd
  30,
  // m/d/yy OR mm-dd-yy
  31,
  // yyyy"年"m"月"d"日" OR yyyy"년" mm"월" dd"일"
  32,
  // h"時"mm"分" OR h"시" mm"분"
  33,
  // h"時"mm"分"ss"秒" OR h"시" mm"분" ss"초"
  34,
  // yyyy"年"m"月" OR yyyy-mm-dd
  35,
  // m"月"d"日" OR yyyy-mm-dd
  36,
  // [$-411]ge.m.d OR yyyy"年" mm"月" dd"日"
  50,
  // [$-411]ge.m.d OR yyyy"年" mm"月" dd"日"
  51,
  // [$-411]ggge"年"m"月"d"日" OR mm-dd
  52,
  // yyyy"年"m"月" OR yyyy-mm-dd
  53,
  // m"月"d"日" OR yyyy-mm-dd
  54,
  // [$-411]ggge"年"m"月"d"日" OR mm-dd
  55,
  // yyyy"年"m"月" OR yyyy-mm-dd
  56,
  // m"月"d"日" OR yyyy-mm-dd
  57,
  // [$-411]ge.m.d OR yyyy"年" mm"月" dd"日"
  58
  // [$-411]ggge"年"m"月"d"日" OR mm-dd
], nN = [
  71,
  // ว/ด/ปปปป
  72,
  // ว-ดดด-ปป
  73,
  // ว-ดดด
  74,
  // ดดด-ปป
  75,
  // ช:นน
  76,
  // ช:นน:ทท
  77,
  // ว/ด/ปปปป ช:นน
  78,
  // นน:ทท
  79,
  // [ช]:นน:ทท
  80,
  // นน:ทท.0
  81
  // d/m/bb
], iN = eN.concat(
  // Add Mainland Chinese or Taiwanese date format IDs that haven't already been added.
  YA
).concat(
  // Add Japanese or Korean date format IDs that haven't already been added.
  AC.filter(function(i) {
    return YA.indexOf(i) < 0;
  })
).concat(
  // Add Thai date format IDs that haven't already been added.
  nN.filter(function(i) {
    return YA.indexOf(i) < 0;
  }).filter(function(i) {
    return AC.indexOf(i) < 0;
  })
), rN = /^(\d{2}):(\d{2})(?::(\d{2})(\.\d+)?)?$/, sN = /^\d{4}-\d{2}-\d{2}T[\d:.]+$/;
function oN(i, t) {
  var e = i.match(rN);
  if (e) {
    var n = Number(e[1]), r = Number(e[2]), s = e[3] ? Number(e[3]) : 0, a = e[4] ? Number(e[4]) : 0;
    return n > 23 || r > 59 || s > 59 ? /* @__PURE__ */ new Date(1 / 0) : new Date(BI((n * 60 * 60 + r * 60 + s + a) / (24 * 60 * 60), t));
  }
  return sN.test(i) && (i += "Z"), new Date(i);
}
function aN(i, t) {
  return hN(i) || uN(i, t) || cN(i, t) || lN();
}
function lN() {
  throw new TypeError(`Invalid attempt to destructure non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function cN(i, t) {
  if (i) {
    if (typeof i == "string") return bC(i, t);
    var e = Object.prototype.toString.call(i).slice(8, -1);
    if (e === "Object" && i.constructor && (e = i.constructor.name), e === "Map" || e === "Set") return Array.from(i);
    if (e === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(e)) return bC(i, t);
  }
}
function bC(i, t) {
  (t == null || t > i.length) && (t = i.length);
  for (var e = 0, n = new Array(t); e < t; e++) n[e] = i[e];
  return n;
}
function uN(i, t) {
  var e = i == null ? null : typeof Symbol < "u" && i[Symbol.iterator] || i["@@iterator"];
  if (e != null) {
    var n, r, s, a, l = [], c = !0, u = !1;
    try {
      if (s = (e = e.call(i)).next, t !== 0) for (; !(c = (n = s.call(e)).done) && (l.push(n.value), l.length !== t); c = !0) ;
    } catch (h) {
      u = !0, r = h;
    } finally {
      try {
        if (!c && e.return != null && (a = e.return(), Object(a) !== a)) return;
      } finally {
        if (u) throw r;
      }
    }
    return l;
  }
}
function hN(i) {
  if (Array.isArray(i)) return i;
}
var dN = null, Mh = [null, dN];
function fN(i, t, e, n, r) {
  var s = aN(r, 7), a = s[0], l = s[1], c = s[2], u = s[3], h = s[4], d = s[5], f = s[6];
  switch (i || "n") {
    case "str":
      return e === void 0 ? "VALUE_MISSING" : e ? ["s", e] : Mh;
    case "inlineStr":
      return n === void 0 ? "VALUE_MISSING" : ["s", n];
    case "s":
      if (!e)
        return "VALUE_MISSING";
      var g = Number(e);
      return isNaN(g) || a[g] === void 0 ? "VALUE_INVALID" : ["s", a[g]];
    case "b":
      if (!e)
        return "VALUE_MISSING";
      try {
        return ["b", NI(e)];
      } catch {
        return "VALUE_INVALID";
      }
    case "e":
      return e ? ["e", e] : "VALUE_MISSING";
    case "d":
      if (!e)
        return Mh;
      var v = oN(e, c);
      return isNaN(v.valueOf()) ? "VALUE_INVALID" : ["d", v.getTime()];
    case "n":
      if (!e)
        return Mh;
      if (t) {
        var b = Number(t);
        if (isNaN(b) || l[b] === void 0)
          return "FORMAT_INVALID";
        if (tN(l[b], h, d, u)) {
          var E = Number(e);
          return isNaN(E) ? "VALUE_INVALID" : ["d", BI(E, c)];
        }
      }
      if (f)
        return ["n", e];
      var w = Number(e);
      return isNaN(w) ? "VALUE_INVALID" : ["n", w];
    default:
      return "TYPE_INVALID";
  }
}
function SC(i) {
  for (var t = 0, e = 0; e < i.length; ) {
    var n = i.charCodeAt(e);
    if (n >= 48 && n <= 57) {
      var r = Number(i.slice(e));
      return isNaN(r) && EC(i), [
        // Row number (starting at `1`).
        r,
        // Column number (starting at `1`).
        t
      ];
    }
    t *= 26, t += i.charCodeAt(e) - 64, e++;
  }
  EC(i);
}
function EC(i) {
  throw new Error('<c r="'.concat(i, '">'));
}
function pN(i, t) {
  return yN(i) || mN(i, t) || zI(i, t) || gN();
}
function gN() {
  throw new TypeError(`Invalid attempt to destructure non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function mN(i, t) {
  var e = i == null ? null : typeof Symbol < "u" && i[Symbol.iterator] || i["@@iterator"];
  if (e != null) {
    var n, r, s, a, l = [], c = !0, u = !1;
    try {
      if (s = (e = e.call(i)).next, t !== 0) for (; !(c = (n = s.call(e)).done) && (l.push(n.value), l.length !== t); c = !0) ;
    } catch (h) {
      u = !0, r = h;
    } finally {
      try {
        if (!c && e.return != null && (a = e.return(), Object(a) !== a)) return;
      } finally {
        if (u) throw r;
      }
    }
    return l;
  }
}
function yN(i) {
  if (Array.isArray(i)) return i;
}
function vN(i, t) {
  var e = typeof Symbol < "u" && i[Symbol.iterator] || i["@@iterator"];
  if (e) return (e = e.call(i)).next.bind(e);
  if (Array.isArray(i) || (e = zI(i)) || t) {
    e && (i = e);
    var n = 0;
    return function() {
      return n >= i.length ? { done: !0 } : { done: !1, value: i[n++] };
    };
  }
  throw new TypeError(`Invalid attempt to iterate non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function zI(i, t) {
  if (i) {
    if (typeof i == "string") return _C(i, t);
    var e = Object.prototype.toString.call(i).slice(8, -1);
    if (e === "Object" && i.constructor && (e = i.constructor.name), e === "Map" || e === "Set") return Array.from(i);
    if (e === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(e)) return _C(i, t);
  }
}
function _C(i, t) {
  (t == null || t > i.length) && (t = i.length);
  for (var e = 0, n = new Array(t); e < t; e++) n[e] = i[e];
  return n;
}
var KA = null;
function wN(i, t, e) {
  var n = e.sharedStrings, r = e.styles, s = e.epoch1904, a = e.dateFormatDetectionCache, l = e.options, c = [
    n,
    r,
    s,
    a,
    l.dateFormat,
    // defaultDateFormat
    l.smartDateParser !== !1,
    // dateTemplateParser
    l.parseNumber
    // parseNumberCustom
  ], u = [], h = [], d = f();
  return t(i, d, S, x, T, A).then(function() {
    var O = d.sheetData, I = O.rowCount, L = O.columnCount, tt = O.dataRowCount, st = O.dataColumnCount;
    if (tt < I && (u = u.slice(0, tt)), st < L)
      for (var K = 0; K < u.length; )
        u[K].length > st && (u[K] = u[K].slice(0, st)), K++;
    for (var rt = vN(u), nt; !(nt = rt()).done; )
      for (var q = nt.value; q.length < st; )
        q.push(KA);
    return u;
  });
  function f() {
    return {
      dimension: void 0,
      sheetData: void 0
    };
  }
  function g(O) {
    return O.sheetData.rows;
  }
  function v(O, I) {
    O.sheetData.rowIndexShift += O.sheetData.rows.length - I.length, O.sheetData.rows = I;
  }
  function b(O) {
    return O.sheetData.errors;
  }
  function E(O, I) {
    O.sheetData.errors = I;
  }
  function w(O) {
    var I = O.row, L = O.column, tt = O.error;
    throw new Ph("<c/> at row ".concat(I, ", col ").concat(L, ": ").concat(tt));
  }
  function A(O) {
    if (d.sheetData) {
      var I = g(d), L = b(d);
      if (O)
        u = u.concat(I), h = h.concat(L), h.length > 0 && w(h[0]);
      else if (I.length > 1) {
        var tt = I.slice(0, -1);
        u = u.concat(tt), h = h.concat(L), v(d, I.slice(-1)), E(d, []);
      }
    }
  }
  function S(O, I, L) {
    O === "dimension" ? L.dimension = _(I.ref) : O === "sheetData" ? L.sheetData = C() : L.sheetData && M(O, I, L.sheetData);
  }
  function x(O, I) {
    I.sheetData && R(O, I.sheetData);
  }
  function T(O, I) {
    I.sheetData && N(O, I.sheetData);
  }
  function k(O) {
    return O.rowIndexShift + O.rows.length;
  }
  function P(O, I) {
    return O.r ? SC(O.r) : (I.rowNumber || (I.rowNumber = k(I) + 1), [
      I.rowNumber,
      // * If the previously-encountered cell sits in the same row,
      //   then the column number is the previous cell's column number plus `1`.
      // * If the previously-encountered cell sits in a different row,
      //   then it starts a new row and so the column number is `1`.
      I.prevCell[0] === I.rowNumber ? I.prevCell[1] + 1 : 1
    ]);
  }
  function _(O) {
    var I = O.split(":").map(SC);
    return I.length === 1 && (I = [I[0], I[0]]), I;
  }
  function C() {
    return {
      // Current cell.
      c: void 0,
      // Current row.
      row: void 0,
      rowNumber: void 0,
      // Rows that have been read so far.
      rows: [],
      // How many rows have been removed from the start of `state.rows`
      // as part of `onProgress()` handler calls.
      rowIndexShift: 0,
      // Previous cell coordinates — row number and column number.
      // Value `[0, 0]` means a non-existing cell, i.e. there's no previous cell.
      prevCell: [0, 0],
      // Total row count.
      rowCount: 0,
      // Total column count.
      columnCount: 0,
      // Non-empty row count.
      dataRowCount: 0,
      // Non-empty column count.
      dataColumnCount: 0,
      // Cell with errors.
      errors: []
    };
  }
  function M(O, I, L) {
    O === "row" ? (I.r && (L.rowNumber = Number(I.r)), L.row = []) : O === "c" ? (L.c = z(), L.c.attributes = I) : L.c && B(O, I, L.c);
  }
  function R(O, I) {
    if (O === "row") {
      if (I.rowNumber) {
        if (I.rowNumber <= k(I))
          throw new Ph("Out-of-place <row/> number ".concat(I.rowNumber, " follows <row/> number ").concat(k(I)));
        for (; I.rowNumber > k(I) + 1; )
          I.rows.push([]);
      } else
        I.rowNumber = k(I) + 1;
      I.rows.push(I.row), I.row.length > 0 && (I.dataRowCount = I.rowNumber), I.rowNumber > I.rowCount && (I.rowCount = I.rowNumber), I.row = void 0, I.rowNumber = void 0;
    } else if (O === "c") {
      var L = H(I.c, I);
      if (L.row < I.prevCell[0] || L.row === I.prevCell[0] && L.column <= I.prevCell[1])
        throw new Ph("Out-of-place <c/> at row ".concat(L.row, " col ").concat(L.column, " follows <c/> at row ").concat(I.prevCell[0], " col ").concat(I.prevCell[1]));
      if (I.prevCell[0] = L.row, I.prevCell[1] = L.column, I.rowNumber || (I.rowNumber = L.row), L.error)
        w(L), I.errors.push(L);
      else if (L.value !== KA) {
        for (; L.column > I.row.length + 1; )
          I.row.push(KA);
        I.row.push(L.value), L.column > I.dataColumnCount && (I.dataColumnCount = L.column);
      }
      L.column > I.columnCount && (I.columnCount = L.column), I.c = void 0;
    } else I.c && F(O, I.c);
  }
  function N(O, I) {
    I.c && X(O, I.c);
  }
  function H(O, I) {
    var L = O.attributes, tt = O.inlineString, st = O.vText, K = P(L, I), rt = pN(K, 2), nt = rt[0], q = rt[1], ht = Q(L.t, L.s, st, tt, c, l.trim !== !1);
    return typeof ht == "string" ? {
      row: nt,
      column: q,
      error: ht
      // // Report the "raw" unparsed value of the cell for potential debugging.
      // // Also report the cell type and the format in case of a numeric value.
      // //
      // // For "inline string" cells, the value should actually be the `inlineString` argument
      // // rather than `vText` argument, but the only case when it could throw an error
      // // when parsing an "inline string" cell is `VALUE_MISSING` which means that
      // // `inlineString` argument is `undefined`, same as `vText` argument in this case,
      // // so the resulting `value` property is correct anyway.
      // //
      // value: vText,
      // type: attributes.t,
      // formatId: attributes.s
    } : {
      row: nt,
      column: q,
      value: j(ht[1], ht[0])
    };
  }
  function Q(O, I, L, tt, st, K) {
    var rt = lt(O, I, L, tt, st);
    return Array.isArray(rt) && rt[0] === "s" && (K && (rt[1] = rt[1].trim()), rt[1] === "") ? Mh : rt;
  }
  function lt(O, I, L, tt, st) {
    var K = fN(O, I, L, tt, st);
    if (K === "VALUE_MISSING")
      switch (O || "n") {
        case "str":
        case "inlineStr":
        case "s":
        case "b":
          return Mh;
      }
    return O === "e" ? Mh : K;
  }
  function j(O, I) {
    return I === "n" ? l.parseNumber ? l.parseNumber(O) : O : I === "d" ? new Date(O) : O;
  }
  function z() {
    return {
      v: !1,
      is: !1,
      t: !1,
      r: !1,
      rPh: !1,
      vText: void 0,
      inlineString: void 0,
      attributes: void 0
    };
  }
  function B(O, I, L) {
    O === "v" ? (L.v = !0, L.vText = "") : O === "is" ? (L.is = !0, L.inlineString = "") : O === "t" ? L.t = !0 : O === "r" ? L.r = !0 : O === "rPh" && (L.rPh = !0);
  }
  function F(O, I) {
    O === "v" ? (I.v = !1, I.attributes.t === "str" && (I.vText = yg(I.vText))) : O === "is" ? (I.is = !1, I.inlineString = yg(I.inlineString)) : O === "t" ? I.t = !1 : O === "r" ? I.r = !1 : O === "rPh" && (I.rPh = !1);
  }
  function X(O, I) {
    I.v ? I.vText += O : I.is && (I.rPh || I.t && (I.inlineString += O));
  }
}
function AN(i) {
  wh("convert files to strings");
  for (var t = {}, e = 0, n = Object.keys(i); e < n.length; e++) {
    var r = n[e];
    t[r] = bN(i[r]);
  }
  return t;
}
function bN(i) {
  return typeof TextDecoder < "u" ? new TextDecoder().decode(i) : rE(i);
}
function cE(i) {
  "@babel/helpers - typeof";
  return cE = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, cE(i);
}
function SN(i) {
  return cE(i) === "object" && typeof i.then == "function";
}
function uE(i) {
  "@babel/helpers - typeof";
  return uE = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, uE(i);
}
function EN(i, t, e) {
  return Object.defineProperty(i, "prototype", { writable: !1 }), i;
}
function _N(i, t) {
  if (!(i instanceof t))
    throw new TypeError("Cannot call a class as a function");
}
function xN(i, t) {
  if (typeof t != "function" && t !== null)
    throw new TypeError("Super expression must either be null or a function");
  i.prototype = Object.create(t && t.prototype, { constructor: { value: i, writable: !0, configurable: !0 } }), Object.defineProperty(i, "prototype", { writable: !1 }), t && wg(i, t);
}
function CN(i) {
  var t = jI();
  return function() {
    var n = Ag(i), r;
    if (t) {
      var s = Ag(this).constructor;
      r = Reflect.construct(n, arguments, s);
    } else
      r = n.apply(this, arguments);
    return kN(this, r);
  };
}
function kN(i, t) {
  if (t && (uE(t) === "object" || typeof t == "function"))
    return t;
  if (t !== void 0)
    throw new TypeError("Derived constructors may only return object or undefined");
  return TN(i);
}
function TN(i) {
  if (i === void 0)
    throw new ReferenceError("this hasn't been initialised - super() hasn't been called");
  return i;
}
function hE(i) {
  var t = typeof Map == "function" ? /* @__PURE__ */ new Map() : void 0;
  return hE = function(n) {
    if (n === null || !PN(n)) return n;
    if (typeof n != "function")
      throw new TypeError("Super expression must either be null or a function");
    if (typeof t < "u") {
      if (t.has(n)) return t.get(n);
      t.set(n, r);
    }
    function r() {
      return h0(n, arguments, Ag(this).constructor);
    }
    return r.prototype = Object.create(n.prototype, { constructor: { value: r, enumerable: !1, writable: !0, configurable: !0 } }), wg(r, n);
  }, hE(i);
}
function h0(i, t, e) {
  return jI() ? h0 = Reflect.construct.bind() : h0 = function(r, s, a) {
    var l = [null];
    l.push.apply(l, s);
    var c = Function.bind.apply(r, l), u = new c();
    return a && wg(u, a.prototype), u;
  }, h0.apply(null, arguments);
}
function jI() {
  if (typeof Reflect > "u" || !Reflect.construct || Reflect.construct.sham) return !1;
  if (typeof Proxy == "function") return !0;
  try {
    return Boolean.prototype.valueOf.call(Reflect.construct(Boolean, [], function() {
    })), !0;
  } catch {
    return !1;
  }
}
function PN(i) {
  return Function.toString.call(i).indexOf("[native code]") !== -1;
}
function wg(i, t) {
  return wg = Object.setPrototypeOf ? Object.setPrototypeOf.bind() : function(n, r) {
    return n.__proto__ = r, n;
  }, wg(i, t);
}
function Ag(i) {
  return Ag = Object.setPrototypeOf ? Object.getPrototypeOf.bind() : function(e) {
    return e.__proto__ || Object.getPrototypeOf(e);
  }, Ag(i);
}
var MN = /* @__PURE__ */ function(i) {
  xN(e, i);
  var t = CN(e);
  function e(n, r) {
    var s;
    return _N(this, e), s = t.call(this, "Sheet not found: ".concat(typeof n == "number" ? n + ". Sheet count: " + r.length : n + ". Available sheets: " + r.join(", "))), s.name = "SheetNotFoundError", s.sheet = n, s.sheets = r, s;
  }
  return EN(e);
}(/* @__PURE__ */ hE(Error));
function bg(i) {
  "@babel/helpers - typeof";
  return bg = typeof Symbol == "function" && typeof Symbol.iterator == "symbol" ? function(t) {
    return typeof t;
  } : function(t) {
    return t && typeof Symbol == "function" && t.constructor === Symbol && t !== Symbol.prototype ? "symbol" : typeof t;
  }, bg(i);
}
function UI(i, t) {
  var e = typeof Symbol < "u" && i[Symbol.iterator] || i["@@iterator"];
  if (e) return (e = e.call(i)).next.bind(e);
  if (Array.isArray(i) || (e = IN(i)) || t) {
    e && (i = e);
    var n = 0;
    return function() {
      return n >= i.length ? { done: !0 } : { done: !1, value: i[n++] };
    };
  }
  throw new TypeError(`Invalid attempt to iterate non-iterable instance.
In order to be iterable, non-array objects must have a [Symbol.iterator]() method.`);
}
function IN(i, t) {
  if (i) {
    if (typeof i == "string") return xC(i, t);
    var e = Object.prototype.toString.call(i).slice(8, -1);
    if (e === "Object" && i.constructor && (e = i.constructor.name), e === "Map" || e === "Set") return Array.from(i);
    if (e === "Arguments" || /^(?:Ui|I)nt(?:8|16|32)(?:Clamped)?Array$/.test(e)) return xC(i, t);
  }
}
function xC(i, t) {
  (t == null || t > i.length) && (t = i.length);
  for (var e = 0, n = new Array(t); e < t; e++) n[e] = i[e];
  return n;
}
function CC(i, t) {
  var e = Object.keys(i);
  if (Object.getOwnPropertySymbols) {
    var n = Object.getOwnPropertySymbols(i);
    t && (n = n.filter(function(r) {
      return Object.getOwnPropertyDescriptor(i, r).enumerable;
    })), e.push.apply(e, n);
  }
  return e;
}
function G0(i) {
  for (var t = 1; t < arguments.length; t++) {
    var e = arguments[t] != null ? arguments[t] : {};
    t % 2 ? CC(Object(e), !0).forEach(function(n) {
      X0(i, n, e[n]);
    }) : Object.getOwnPropertyDescriptors ? Object.defineProperties(i, Object.getOwnPropertyDescriptors(e)) : CC(Object(e)).forEach(function(n) {
      Object.defineProperty(i, n, Object.getOwnPropertyDescriptor(e, n));
    });
  }
  return i;
}
function X0(i, t, e) {
  return t = DN(t), t in i ? Object.defineProperty(i, t, { value: e, enumerable: !0, configurable: !0, writable: !0 }) : i[t] = e, i;
}
function DN(i) {
  var t = ON(i, "string");
  return bg(t) === "symbol" ? t : String(t);
}
function ON(i, t) {
  if (bg(i) !== "object" || i === null) return i;
  var e = i[Symbol.toPrimitive];
  if (e !== void 0) {
    var n = e.call(i, t);
    if (bg(n) !== "object") return n;
    throw new TypeError("@@toPrimitive must return a primitive value.");
  }
  return (t === "string" ? String : Number)(i);
}
function RN(i, t) {
  var e = arguments.length > 2 && arguments[2] !== void 0 ? arguments[2] : {}, n = AN(t);
  return wh("parse spreadsheet info and file paths"), qA(BN(), n, i).then(function(r) {
    var s = r.spreadsheetInfo, a = r.filePaths;
    return wh('parse "shared strings" and "styles"'), qA(zN(a), n, i).then(function(l) {
      var c = l.sharedStrings, u = l.styles, h = e.sheets ? e.sheets.map(function(f) {
        return FN(f, s.sheets);
      }) : s.sheets.map(function(f) {
        return f.relationId;
      });
      wh("parse sheet".concat(h.length === 1 ? "" : "s", " data"));
      var d = [];
      return qA(jN(a, h, {
        sharedStrings: c,
        styles: u,
        epoch1904: s.epoch1904,
        dateFormatDetectionCache: d,
        options: e
      }), n, i).then(function(f) {
        return wh("end"), h.map(function(g) {
          return {
            sheet: NN(g, s.sheets),
            data: f[g]
          };
        });
      });
    });
  });
}
function LN(i, t, e, n) {
  return n && n.parseNumber || (n = G0(G0({}, n), {}, {
    parseNumber: null
  })), RN(t, e, n);
}
function FN(i, t) {
  if (typeof i == "string")
    for (var e = UI(t), n; !(n = e()).done; ) {
      var r = n.value;
      if (r.name === i)
        return r.relationId;
    }
  else if (i <= t.length)
    return t[i - 1].relationId;
  throw new MN(i, t.map(function(s) {
    return s.name;
  }));
}
function NN(i, t) {
  for (var e = UI(t), n; !(n = e()).done; ) {
    var r = n.value;
    if (r.relationId === i)
      return r.name;
  }
  throw new Error("Sheet relation ID not found: ".concat(i));
}
function BN() {
  return {
    // Read the paths to certain files inside the `.xlsx` file, which is itself just a `.zip` archive.
    // These paths aren't standardized between different spreadsheet editors.
    // https://github.com/tidyverse/readxl/issues/104
    "xl/_rels/workbook.xml.rels": {
      name: "filePaths",
      parse: UF
    },
    // General info on the spreadsheet.
    "xl/workbook.xml": {
      name: "spreadsheetInfo",
      parse: jF
    }
  };
}
function zN(i) {
  var t;
  return t = {}, X0(t, i.sharedStrings || "xl/sharedStrings.xml", {
    name: "sharedStrings",
    // `parseSharedStrings()` returns a `Promise`.
    parse: KF,
    // It seems that "sharedStrings.xml" is not required to exist.
    // For example, that could be the case when a spreadsheet doesn't contain any strings.
    // https://github.com/catamphetamine/read-excel-file/issues/85
    fallback: Promise.resolve([])
  }), X0(t, i.styles || "xl/styles.xml", {
    name: "styles",
    parse: YF,
    fallback: {}
  }), t;
}
function jN(i, t, e) {
  return Object.keys(i.sheets).filter(function(n) {
    return t.includes(n);
  }).reduce(function(n, r) {
    return G0(G0({}, n), {}, X0({}, i.sheets[r], {
      name: r,
      // `parseSheet()` returns a `Promise`.
      parse: function(a, l) {
        return wN(a, l, e);
      }
    }));
  }, {});
}
function qA(i, t, e) {
  for (var n = /* @__PURE__ */ Object.create(null), r = function() {
    var f = a[s], g = i[f];
    n[g.name] = t[f] === void 0 ? g.fallback === void 0 ? function() {
      throw new Ph('"'.concat(f, '" file not found inside the `.xlsx` file'));
    }() : g.fallback : g.parse(t[f], e);
  }, s = 0, a = Object.keys(i); s < a.length; s++)
    r();
  for (var l = [], c = function() {
    var f = h[u];
    SN(n[f]) && l.push(n[f].then(function(g) {
      n[f] = g;
    }));
  }, u = 0, h = Object.keys(n); u < h.length; u++)
    c();
  return l.length > 0 ? Promise.all(l).then(function() {
    return n;
  }) : n;
}
var UN = void 0;
function HN(i, t) {
  return BF(i).then(function(e) {
    return LN(UN, HL, e, t);
  });
}
var HI = { exports: {} };
/* @license
Papa Parse
v5.7.2
https://github.com/mholt/PapaParse
License: MIT
*/
(function(i, t) {
  ((e, n) => {
    i.exports = n();
  })(GI, function e() {
    var n = typeof self < "u" ? self : typeof window < "u" ? window : n !== void 0 ? n : {}, r = !n.document && !!n.postMessage, s = n.IS_PAPA_WORKER || !1, a = {}, l = 0, c = {};
    function u(_) {
      return _.charCodeAt(0) === 65279 ? _.slice(1) : _;
    }
    function h(_) {
      this._handle = null, this._finished = !1, this._completed = !1, this._halted = !1, this._input = null, this._baseIndex = 0, this._partialLine = "", this._rowCount = 0, this._start = 0, this._nextChunk = null, this.isFirstChunk = !0, this._completeResults = { data: [], errors: [], meta: {} }, (function(C) {
        var M = T(C);
        M.chunkSize = parseInt(M.chunkSize), C.step || C.chunk || (M.chunkSize = null), this._handle = new b(M), (this._handle.streamer = this)._config = M;
      }).call(this, _), this.parseChunk = function(C, M) {
        var R = parseInt(this._config.skipFirstNLines) || 0;
        if (this.isFirstChunk && 0 < R) {
          let H = this._config.newline;
          H || (N = this._config.quoteChar || '"', H = this._handle.guessLineEndings(C, N)), C = [...C.split(H).slice(R)].join(H);
        }
        this.isFirstChunk && P(this._config.beforeFirstChunk) && (N = this._config.beforeFirstChunk(C)) !== void 0 && (C = N), this.isFirstChunk = !1, this._halted = !1;
        var R = this._partialLine + C, N = (this._partialLine = "", this._handle.parse(R, this._baseIndex, !this._finished));
        if (!this._handle.paused() && !this._handle.aborted()) {
          if (C = N.meta.cursor, R = (this._finished || (this._partialLine = R.substring(C - this._baseIndex), this._baseIndex = C), N && N.data && (this._rowCount += N.data.length), this._finished || this._config.preview && this._rowCount >= this._config.preview), s) n.postMessage({ results: N, workerId: c.WORKER_ID, finished: R });
          else if (P(this._config.chunk) && !M) {
            if (this._config.chunk(N, this._handle), this._handle.paused() || this._handle.aborted()) return void (this._halted = !0);
            this._completeResults = N = void 0;
          }
          return this._config.step || this._config.chunk || (this._completeResults.data = this._completeResults.data.concat(N.data), this._completeResults.errors = this._completeResults.errors.concat(N.errors), this._completeResults.meta = N.meta), this._completed || !R || !P(this._config.complete) || N && N.meta.aborted || (this._config.complete(this._completeResults, this._input), this._completed = !0), R || N && N.meta.paused || this._nextChunk(), N;
        }
        this._halted = !0;
      }, this._sendError = function(C) {
        P(this._config.error) ? this._config.error(C) : s && this._config.error && n.postMessage({ workerId: c.WORKER_ID, error: C, finished: !1 });
      };
    }
    function d(_) {
      var C;
      (_ = _ || {}).chunkSize || (_.chunkSize = c.RemoteChunkSize), h.call(this, _), this._nextChunk = r ? function() {
        this._readChunk(), this._chunkLoaded();
      } : function() {
        this._readChunk();
      }, this.stream = function(M) {
        this._input = M, this._nextChunk();
      }, this._readChunk = function() {
        if (this._finished) this._chunkLoaded();
        else {
          if (C = new XMLHttpRequest(), this._config.withCredentials && (C.withCredentials = this._config.withCredentials), r || (C.onload = k(this._chunkLoaded, this), C.onerror = k(this._chunkError, this)), C.ontimeout = k(this._chunkTimeout, this), C.open(this._config.downloadRequestBody ? "POST" : "GET", this._input, !r), this._config.downloadTimeout && !r && (C.timeout = this._config.downloadTimeout), this._config.downloadRequestHeaders) {
            var M, R = this._config.downloadRequestHeaders;
            for (M in R) C.setRequestHeader(M, R[M]);
          }
          var N;
          this._config.chunkSize && (N = this._start + this._config.chunkSize - 1, C.setRequestHeader("Range", "bytes=" + this._start + "-" + N));
          try {
            C.send(this._config.downloadRequestBody);
          } catch (H) {
            this._chunkError(H.message);
          }
          r && C.status === 0 && this._chunkError();
        }
      }, this._chunkLoaded = function() {
        C.readyState === 4 && (C.status < 200 || 400 <= C.status ? this._chunkError() : (this._start += this._config.chunkSize || C.responseText.length, this._finished = !this._config.chunkSize || this._start >= ((M) => (M = M.getResponseHeader("Content-Range")) !== null ? parseInt(M.substring(M.lastIndexOf("/") + 1)) : -1)(C), this.parseChunk(C.responseText)));
      }, this._chunkError = function(M) {
        M = C.statusText || M, this._sendError(new Error(M));
      }, this._chunkTimeout = function() {
        this._chunkError("Request timed out after " + this._config.downloadTimeout + "ms");
      };
    }
    function f(_) {
      (_ = _ || {}).chunkSize || (_.chunkSize = c.LocalChunkSize), h.call(this, _);
      var C, M, R = typeof FileReader < "u";
      this.stream = function(N) {
        this._input = N, M = N.slice || N.webkitSlice || N.mozSlice, R ? ((C = new FileReader()).onload = k(this._chunkLoaded, this), C.onerror = k(this._chunkError, this)) : C = new FileReaderSync(), this._nextChunk();
      }, this._nextChunk = function() {
        this._finished || this._config.preview && !(this._rowCount < this._config.preview) || this._readChunk();
      }, this._readChunk = function() {
        var N = this._input, H = (this._config.chunkSize && (H = Math.min(this._start + this._config.chunkSize, this._input.size), N = M.call(N, this._start, H)), C.readAsText(N, this._config.encoding));
        R || this._chunkLoaded({ target: { result: H } });
      }, this._chunkLoaded = function(N) {
        this._start += this._config.chunkSize, this._finished = !this._config.chunkSize || this._start >= this._input.size, this.parseChunk(N.target.result);
      }, this._chunkError = function() {
        this._sendError(C.error);
      };
    }
    function g(_) {
      var C;
      h.call(this, _ = _ || {}), this.stream = function(M) {
        return C = M, this._nextChunk();
      }, this._nextChunk = function() {
        var M, R;
        if (!this._finished) return M = this._config.chunkSize, C = M ? (R = C.substring(0, M), C.substring(M)) : (R = C, ""), this._finished = !C, this.parseChunk(R);
      };
    }
    function v(_) {
      h.call(this, _ = _ || {});
      var C = [], M = !0, R = !1;
      this.pause = function() {
        h.prototype.pause.apply(this, arguments), this._input.pause();
      }, this.resume = function() {
        h.prototype.resume.apply(this, arguments), this._input.resume();
      }, this.stream = function(N) {
        this._input = N, this._input.on("data", this._streamData), this._input.on("end", this._streamEnd), this._input.on("error", this._streamError);
      }, this._checkIsFinished = function() {
        R && C.length === 1 && (this._finished = !0);
      }, this._nextChunk = function() {
        this._checkIsFinished(), C.length ? this.parseChunk(C.shift()) : M = !0;
      }, this._streamData = k(function(N) {
        try {
          C.push(typeof N == "string" ? N : N.toString(this._config.encoding)), M && (M = !1, this._checkIsFinished(), this.parseChunk(C.shift()));
        } catch (H) {
          this._streamError(H);
        }
      }, this), this._streamError = k(function(N) {
        this._streamCleanUp(), this._sendError(N);
      }, this), this._streamEnd = k(function() {
        this._streamCleanUp(), R = !0, this._streamData("");
      }, this), this._streamCleanUp = k(function() {
        this._input.removeListener("data", this._streamData), this._input.removeListener("end", this._streamEnd), this._input.removeListener("error", this._streamError);
      }, this);
    }
    function b(_) {
      var C, M, R, N, H = Math.pow(2, 53), Q = -H, lt = /^\s*-?(\d+\.?|\.\d+|\d+\.\d+)([eE][-+]?\d+)?\s*$/, j = /^((\d{4}-[01]\d-[0-3]\dT[0-2]\d:[0-5]\d:[0-5]\d\.\d+([+-][0-2]\d:[0-5]\d|Z))|(\d{4}-[01]\d-[0-3]\dT[0-2]\d:[0-5]\d:[0-5]\d([+-][0-2]\d:[0-5]\d|Z))|(\d{4}-[01]\d-[0-3]\dT[0-2]\d:[0-5]\d([+-][0-2]\d:[0-5]\d|Z)))$/, z = this, B = 0, F = 0, X = !1, O = !1, I = [], L = { data: [], errors: [], meta: {} };
      function tt(nt) {
        return _.skipEmptyLines === "greedy" ? nt.join("").trim() === "" : nt.length === 1 && nt[0].length === 0;
      }
      function st() {
        if (L && R && (rt("Delimiter", "UndetectableDelimiter", "Unable to auto-detect delimiting character; defaulted to '" + c.DefaultDelimiter + "'"), R = !1), _.skipEmptyLines && (L.data = L.data.filter(function(ot) {
          return !tt(ot);
        })), K()) {
          let ot = function(Pt) {
            I.push(Pt);
          };
          if (L) if (Array.isArray(L.data[0])) {
            for (var nt = 0; K() && nt < L.data.length; nt++) L.data[nt].forEach(ot);
            L.data.splice(0, 1);
          } else L.data.forEach(ot);
        }
        function q(ot, Pt) {
          for (var $ = _.header ? {} : [], pt = 0; pt < ot.length; pt++) {
            var At = pt, gt = ot[pt], gt = ((sn, bt) => ((Ot) => (_.dynamicTypingFunction && _.dynamicTyping[Ot] === void 0 && (_.dynamicTyping[Ot] = _.dynamicTypingFunction(Ot)), (_.dynamicTyping[Ot] || _.dynamicTyping) === !0))(sn) ? bt === "true" || bt === "TRUE" || bt !== "false" && bt !== "FALSE" && (((Ot) => {
              if (lt.test(Ot) && (Ot = parseFloat(Ot), Q < Ot && Ot < H))
                return 1;
            })(bt) ? parseFloat(bt) : j.test(bt) ? new Date(bt) : bt === "" ? null : bt) : bt)(At = _.header ? pt >= I.length ? "__parsed_extra" : I[pt] : At, gt = _.transform ? _.transform(gt, At) : gt);
            At === "__parsed_extra" ? ($[At] = $[At] || [], $[At].push(gt)) : $[At] = gt;
          }
          return _.header && (pt > I.length ? rt("FieldMismatch", "TooManyFields", "Too many fields: expected " + I.length + " fields but parsed " + pt, F + Pt) : pt < I.length && rt("FieldMismatch", "TooFewFields", "Too few fields: expected " + I.length + " fields but parsed " + pt, F + Pt)), $;
        }
        var ht;
        L && (_.header || _.dynamicTyping || _.transform) && (ht = 1, !L.data.length || Array.isArray(L.data[0]) ? (L.data = L.data.map(q), ht = L.data.length) : L.data = q(L.data, 0), _.header && L.meta && (L.meta.fields = I), F += ht);
      }
      function K() {
        return _.header && I.length === 0;
      }
      function rt(nt, q, ht, ot) {
        nt = { type: nt, code: q, message: ht }, ot !== void 0 && (nt.row = ot), L.errors.push(nt);
      }
      P(_.step) && (N = _.step, _.step = function(nt) {
        L = nt, K() ? st() : (st(), L.data.length !== 0 && (B += nt.data.length, _.preview && B > _.preview ? M.abort() : (L.data = L.data[0], N(L, z))));
      }), this.parse = function(nt, q, ht) {
        var ot = _.quoteChar || '"', ot = (_.newline || (_.newline = this.guessLineEndings(nt, ot)), R = !1, _.delimiter ? P(_.delimiter) && (_.delimiter = _.delimiter(nt), L.meta.delimiter = _.delimiter) : ((ot = ((Pt, $, pt, At, gt) => {
          var sn, bt, Ot, wn;
          gt = gt || [",", "	", "|", ";", c.RECORD_SEP, c.UNIT_SEP];
          for (var wt = 0; wt < gt.length; wt++) {
            for (var mt, Rt = gt[wt], me = 0, kt = 0, ct = 0, Re = (Ot = void 0, new w({ comments: At, delimiter: Rt, newline: $, preview: 10 }).parse(Pt)), Rn = 0; Rn < Re.data.length; Rn++) pt && tt(Re.data[Rn]) ? ct++ : (mt = Re.data[Rn].length, kt += mt, Ot === void 0 ? Ot = mt : 0 < mt && (me += Math.abs(mt - Ot), Ot = mt));
            0 < Re.data.length && (kt /= Re.data.length - ct), 1.99 < kt && (bt === void 0 || me < bt || me === bt && wn < kt) && (bt = me, sn = Rt, wn = kt);
          }
          return { successful: !!(_.delimiter = sn), bestDelimiter: sn };
        })(nt, _.newline, _.skipEmptyLines, _.comments, _.delimitersToGuess)).successful ? _.delimiter = ot.bestDelimiter : (R = !0, _.delimiter = c.DefaultDelimiter), L.meta.delimiter = _.delimiter), T(_));
        return ot.header = K(), _.preview && _.header && ot.preview++, C = nt, M = new w(ot), L = M.parse(C, q, ht), st(), X ? { meta: { paused: !0 } } : L || { meta: { paused: !1 } };
      }, this.paused = function() {
        return X;
      }, this.pause = function() {
        X = !0, M.abort(), C = P(_.chunk) ? "" : C.substring(M.getCharIndex());
      }, this.resume = function() {
        z.streamer._halted ? (X = !1, z.streamer.parseChunk(C, !0)) : setTimeout(z.resume, 3);
      }, this.aborted = function() {
        return O;
      }, this.abort = function() {
        O = !0, M.abort(), L.meta.aborted = !0, P(_.complete) && _.complete(L), C = "";
      }, this.guessLineEndings = function(Pt, ot) {
        Pt = Pt.substring(0, 1048576);
        var ot = new RegExp(E(ot) + "([^]*?)" + E(ot), "gm"), ht = (Pt = Pt.replace(ot, "")).split("\r"), ot = Pt.split(`
`), Pt = 1 < ot.length && ot[0].length < ht[0].length;
        if (ht.length === 1 || Pt) return `
`;
        for (var $ = 0, pt = 0; pt < ht.length; pt++) ht[pt][0] === `
` && $++;
        return $ >= ht.length / 2 ? `\r
` : "\r";
      };
    }
    function E(_) {
      return _.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    }
    function w(_) {
      var C = (_ = _ || {}).delimiter, M = _.newline, R = _.comments, N = _.step, H = _.preview, Q = _.fastMode, lt = null, j = !1, z = _.quoteChar == null ? '"' : _.quoteChar, B = z;
      if (_.escapeChar !== void 0 && (B = _.escapeChar), (typeof C != "string" || C === "" || -1 < c.BAD_DELIMITERS.indexOf(C)) && (C = ","), R === C) throw new Error("Comment character same as delimiter");
      R === !0 ? R = "#" : (typeof R != "string" || -1 < c.BAD_DELIMITERS.indexOf(R)) && (R = !1), M !== `
` && M !== "\r" && M !== `\r
` && (M = `
`);
      var F = 0, X = !1;
      this.parse = function(O, I, L) {
        if (typeof O != "string") throw new Error("Input must be a string");
        var tt = O.length, st = C.length, K = M.length, rt = R.length, nt = P(N), q = [], ht = [], ot = [], Pt = F = 0;
        if (!O) return me();
        if (Q || Q !== !1 && O.indexOf(z) === -1) {
          for (var $ = O.split(M), pt = 0; pt < $.length; pt++) {
            if (ot = $[pt], F += ot.length, pt !== $.length - 1) F += M.length;
            else if (L) return me();
            if (!R || ot.substring(0, rt) !== R) {
              if (nt) {
                if (q = [], wn(ot.split(C)), kt(), X) return me();
              } else wn(ot.split(C));
              if (H && H <= pt) return q = q.slice(0, H), me(!0);
            }
          }
          return me();
        }
        for (var At = O.indexOf(C, F), gt = O.indexOf(M, F), sn = new RegExp(E(B) + E(z), "g"), bt = O.indexOf(z, F); ; ) if (O[F] === z) for (bt = F, F++; ; ) {
          if ((bt = O.indexOf(z, bt + 1)) === -1) return L || ht.push({ type: "Quotes", code: "MissingQuotes", message: "Quoted field unterminated", row: q.length, index: F }), mt();
          if (bt === tt - 1) return mt(O.substring(F, bt).replace(sn, z));
          if (z === B && O[bt + 1] === B) bt++;
          else if (z === B || bt === 0 || O[bt - 1] !== B) {
            At !== -1 && At < bt + 1 && (At = O.indexOf(C, bt + 1));
            var Ot = wt((gt = gt !== -1 && gt < bt + 1 ? O.indexOf(M, bt + 1) : gt) === -1 ? At : Math.min(At, gt));
            if (O.substr(bt + 1 + Ot, st) === C) {
              ot.push(O.substring(F, bt).replace(sn, z)), O[F = bt + 1 + Ot + st] !== z && (bt = O.indexOf(z, F)), At !== -1 && At < F && (At = O.indexOf(C, F)), gt !== -1 && gt < F && (gt = O.indexOf(M, F));
              break;
            }
            if (Ot = wt(gt), O.substring(bt + 1 + Ot, bt + 1 + Ot + K) === M) {
              if (ot.push(O.substring(F, bt).replace(sn, z)), Rt(bt + 1 + Ot + K), At !== -1 && At < F && (At = O.indexOf(C, F)), bt = O.indexOf(z, F), nt && (kt(), X)) return me();
              if (H && q.length >= H) return me(!0);
              break;
            }
            ht.push({ type: "Quotes", code: "InvalidQuotes", message: "Trailing quote on quoted field is malformed", row: q.length, index: F }), bt++;
          }
        }
        else if (R && ot.length === 0 && O.substring(F, F + rt) === R) {
          if (gt === -1) return me();
          F = gt + K, gt = O.indexOf(M, F), At !== -1 && At < F && (At = O.indexOf(C, F));
        } else if (At !== -1 && (At < gt || gt === -1)) ot.push(O.substring(F, At)), F = At + st, At = O.indexOf(C, F);
        else {
          if (gt === -1) break;
          if (ot.push(O.substring(F, gt)), Rt(gt + K), nt && (kt(), X)) return me();
          if (H && q.length >= H) return me(!0);
        }
        return mt();
        function wn(ct) {
          q.push(ct), Pt = F;
        }
        function wt(ct) {
          var Re = 0;
          return Re = ct !== -1 && (ct = O.substring(bt + 1, ct)) && ct.trimStart() === "" ? ct.length : Re;
        }
        function mt(ct) {
          return L || (ct === void 0 && (ct = O.substring(F)), ot.push(ct), F = tt, wn(ot), nt && kt()), me();
        }
        function Rt(ct) {
          F = ct, wn(ot), ot = [], gt = O.indexOf(M, F);
        }
        function me(ct) {
          if (_.header && !I && q.length && !j) {
            var Re = q[0], Rn = /* @__PURE__ */ Object.create(null), xe = new Set(Re);
            let Bl = !1;
            for (let Jr = 0; Jr < Re.length; Jr++) {
              let qn = u(Re[Jr]);
              if (Rn[qn = P(_.transformHeader) ? _.transformHeader(qn, Jr) : qn]) {
                let Gs, zl = Rn[qn];
                for (; Gs = qn + "_" + zl, zl++, xe.has(Gs); ) ;
                xe.add(Gs), Re[Jr] = Gs, Rn[qn] = zl, Bl = !0, (lt = lt === null ? {} : lt)[Gs] = qn;
              } else Rn[qn] = 1, Re[Jr] = qn;
              xe.add(qn);
            }
            Bl && console.warn("Duplicate headers found and renamed."), j = !0;
          }
          return { data: q, errors: ht, meta: { delimiter: C, linebreak: M, aborted: X, truncated: !!ct, cursor: Pt + (I || 0), renamedHeaders: lt } };
        }
        function kt() {
          N(me()), q = [], ht = [];
        }
      }, this.abort = function() {
        X = !0;
      }, this.getCharIndex = function() {
        return F;
      };
    }
    function A(_) {
      var C = _.data, M = a[C.workerId], R = !1;
      if (C.error) M.userError(C.error, C.file);
      else if (C.results && C.results.data) {
        var N = { abort: function() {
          R = !0, S(C.workerId, { data: [], errors: [], meta: { aborted: !0 } });
        }, pause: x, resume: x };
        if (P(M.userStep)) {
          for (var H = 0; H < C.results.data.length && (M.userStep({ data: C.results.data[H], errors: C.results.errors, meta: C.results.meta }, N), !R); H++) ;
          delete C.results;
        } else P(M.userChunk) && (M.userChunk(C.results, N, C.file), delete C.results);
      }
      C.finished && !R && S(C.workerId, C.results);
    }
    function S(_, C) {
      var M = a[_];
      P(M.userComplete) && M.userComplete(C), M.terminate(), delete a[_];
    }
    function x() {
      throw new Error("Not implemented.");
    }
    function T(_) {
      if (typeof _ != "object" || _ === null) return _;
      var C, M = Array.isArray(_) ? [] : {};
      for (C in _) M[C] = T(_[C]);
      return M;
    }
    function k(_, C) {
      return function() {
        _.apply(C, arguments);
      };
    }
    function P(_) {
      return typeof _ == "function";
    }
    return c.parse = function(_, C) {
      var M = (C = C || {}).dynamicTyping || !1;
      if (P(M) && (C.dynamicTypingFunction = M, M = {}), C.dynamicTyping = M, C.transform = !!P(C.transform) && C.transform, C.downloadTimeout !== void 0) {
        var M = parseInt(C.downloadTimeout);
        if (isNaN(M)) throw new Error("Config downloadTimeout value (" + C.downloadTimeout + ") not parsable by parseInt(val).");
        C.downloadTimeout = M;
      }
      if (!C.worker || !c.WORKERS_SUPPORTED) return M = null, c.NODE_STREAM_INPUT, typeof _ == "string" ? (_ = u(_), M = new (C.download ? d : g)(C)) : _.readable === !0 && P(_.read) && P(_.on) ? M = new v(C) : (n.File && _ instanceof File || _ instanceof Object) && (M = new f(C)), M.stream(_);
      (M = (() => {
        var R;
        return !!c.WORKERS_SUPPORTED && (R = (() => {
          var N = n.URL || n.webkitURL || null, H = e.toString();
          return c.BLOB_URL || (c.BLOB_URL = N.createObjectURL(new Blob(["var global = (function() { if (typeof self !== 'undefined') { return self; } if (typeof window !== 'undefined') { return window; } if (typeof global !== 'undefined') { return global; } return {}; })(); global.IS_PAPA_WORKER=true; ", "(", H, ")();"], { type: "text/javascript" })));
        })(), (R = new n.Worker(R)).onmessage = A, R.id = l++, a[R.id] = R);
      })()).userStep = C.step, M.userChunk = C.chunk, M.userComplete = C.complete, M.userError = C.error, C.step = P(C.step), C.chunk = P(C.chunk), C.complete = P(C.complete), C.error = P(C.error), delete C.worker, M.postMessage({ input: _, config: C, workerId: M.id });
    }, c.unparse = function(_, C) {
      var M = !1, R = !0, N = ",", H = `\r
`, Q = '"', lt = Q + Q, j = !1, z = null, B = !1, F = ((() => {
        if (typeof C == "object") {
          if (typeof C.delimiter != "string" || c.BAD_DELIMITERS.filter(function(I) {
            return C.delimiter.indexOf(I) !== -1;
          }).length || (N = C.delimiter), typeof C.quotes != "boolean" && typeof C.quotes != "function" && !Array.isArray(C.quotes) || (M = C.quotes), typeof C.skipEmptyLines != "boolean" && typeof C.skipEmptyLines != "string" || (j = C.skipEmptyLines), typeof C.newline == "string" && (H = C.newline), typeof C.quoteChar == "string" && (Q = C.quoteChar, lt = Q + Q), typeof C.header == "boolean" && (R = C.header), Array.isArray(C.columns)) {
            if (C.columns.length === 0) throw new Error("Option columns is empty");
            z = C.columns;
          }
          C.escapeChar !== void 0 && (lt = C.escapeChar + Q), C.escapeFormulae instanceof RegExp ? B = C.escapeFormulae : typeof C.escapeFormulae == "boolean" && C.escapeFormulae && (B = /^[=+\-@\t\r].*$/);
        }
      })(), new RegExp(E(Q), "g"));
      if (typeof _ == "string" && (_ = JSON.parse(_)), Array.isArray(_)) {
        if (!_.length) return X(z, _, j);
        if (Array.isArray(_[0])) return X(null, _, j);
        if (typeof _[0] == "object") return X(z || Object.keys(_[0]), _, j);
      } else if (typeof _ == "object") return typeof _.data == "string" && (_.data = JSON.parse(_.data)), Array.isArray(_.data) && (_.fields || (_.fields = _.meta && _.meta.fields || z), _.fields || (_.fields = Array.isArray(_.data[0]) ? _.fields : typeof _.data[0] == "object" ? Object.keys(_.data[0]) : []), Array.isArray(_.data[0]) || typeof _.data[0] == "object" || (_.data = [_.data])), X(_.fields || [], _.data || [], j);
      throw new Error("Unable to serialize unrecognized input");
      function X(I, L, tt) {
        var st = "", K = (typeof I == "string" && (I = JSON.parse(I)), typeof L == "string" && (L = JSON.parse(L)), Array.isArray(I) && 0 < I.length), rt = !Array.isArray(L[0]);
        if (K && R) {
          for (var nt = 0; nt < I.length; nt++) 0 < nt && (st += N), st += O(I[nt], nt);
          0 < L.length && (st += H);
        }
        for (var q = 0; q < L.length; q++) {
          var ht = (K ? I : L[q]).length, ot = !1, Pt = K ? Object.keys(L[q]).length === 0 : L[q].length === 0;
          if (tt && !K && (ot = tt === "greedy" ? L[q].join("").trim() === "" : L[q].length === 1 && (L[q][0] == null || L[q][0].length === 0)), tt === "greedy" && K) {
            for (var $ = [], pt = 0; pt < ht; pt++) {
              var At = rt ? I[pt] : pt;
              $.push(L[q][At]);
            }
            ot = $.join("").trim() === "";
          }
          if (!ot) {
            for (var gt = 0; gt < ht; gt++) {
              0 < gt && !Pt && (st += N);
              var sn = K && rt ? I[gt] : gt;
              st += O(L[q][sn], gt);
            }
            q < L.length - 1 && (!tt || 0 < ht && !Pt) && (st += H);
          }
        }
        return st;
      }
      function O(I, L) {
        var tt, st, K;
        return I == null ? "" : I.constructor === Date ? isNaN(I.getTime()) ? "" : I.toISOString() : (K = !1, tt = I.toString(), B && typeof I != "number" && typeof I != "bigint" && typeof I != "boolean" && B.test(tt) && (I = tt = "'" + tt, K = !0), st = tt.replace(F, lt), (K = K || M === !0 || typeof M == "function" && M(I, L) || Array.isArray(M) && M[L] || ((rt, nt) => {
          for (var q = 0; q < nt.length; q++) if (-1 < rt.indexOf(nt[q])) return !0;
          return !1;
        })(st, c.BAD_DELIMITERS) || -1 < st.indexOf(N) || -1 < tt.indexOf(Q) || st.charAt(0) === " " || st.charAt(st.length - 1) === " ") ? Q + st + Q : st);
      }
    }, c.RECORD_SEP = "", c.UNIT_SEP = "", c.BYTE_ORDER_MARK = "\uFEFF", c.BAD_DELIMITERS = ["\r", `
`, '"', c.BYTE_ORDER_MARK], c.WORKERS_SUPPORTED = !r && !!n.Worker, c.NODE_STREAM_INPUT = 1, c.LocalChunkSize = 10485760, c.RemoteChunkSize = 5242880, c.DefaultDelimiter = ",", c.Parser = w, c.ParserHandle = b, c.NetworkStreamer = d, c.FileStreamer = f, c.StringStreamer = g, c.ReadableStreamStreamer = v, s && (n.onmessage = function(_) {
      _ = _.data, c.WORKER_ID === void 0 && _ && (c.WORKER_ID = _.workerId), typeof _.input == "string" ? n.postMessage({ workerId: c.WORKER_ID, results: c.parse(_.input, _.config), finished: !0 }) : (n.File && _.input instanceof File || _.input instanceof Object) && (_ = c.parse(_.input, _.config)) && n.postMessage({ workerId: c.WORKER_ID, results: _, finished: !0 });
    }), (d.prototype = Object.create(h.prototype)).constructor = d, (f.prototype = Object.create(h.prototype)).constructor = f, (g.prototype = Object.create(g.prototype)).constructor = g, (v.prototype = Object.create(h.prototype)).constructor = v, c;
  });
})(HI);
var $N = HI.exports;
const VN = /* @__PURE__ */ XI($N);
In.workerSrc = new URL(
  /* @vite-ignore */
  "./file-preview-pdf.worker.js",
  import.meta.url
).href;
const WN = 30, QA = 300, kC = 40;
function GN(i) {
  return i == null ? "" : i instanceof Date ? i.toLocaleString() : String(i);
}
function XN({ sheets: i }) {
  const [t, e] = zs.useState(0), n = i[Math.min(t, i.length - 1)];
  if (!n || n.rows.length === 0)
    return /* @__PURE__ */ te.jsx("div", { className: "bc-note", children: "表格是空的，没有可预览的行。" });
  const r = n.rows.slice(0, QA), s = Math.min(
    kC,
    r.reduce((l, c) => Math.max(l, c.length), 0)
  ), a = n.rows.reduce(
    (l, c) => Math.max(l, c.length),
    0
  );
  return /* @__PURE__ */ te.jsxs(te.Fragment, { children: [
    i.length > 1 && /* @__PURE__ */ te.jsx("div", { className: "bc-acts", role: "tablist", "aria-label": "工作表", children: i.map((l, c) => /* @__PURE__ */ te.jsx(
      "button",
      {
        type: "button",
        role: "tab",
        "aria-selected": c === t,
        onClick: () => e(c),
        children: l.name || "工作表 " + (c + 1)
      },
      l.name + "|" + c
    )) }),
    /* @__PURE__ */ te.jsx("div", { className: "bc-term-out", "data-file-preview": "table", children: /* @__PURE__ */ te.jsx("table", { children: /* @__PURE__ */ te.jsx("tbody", { children: r.map((l, c) => /* @__PURE__ */ te.jsx("tr", { children: Array.from({ length: s }, (u, h) => /* @__PURE__ */ te.jsx("td", { children: GN(l[h] ?? null) }, h)) }, c)) }) }) }),
    (n.rows.length > QA || a > kC) && /* @__PURE__ */ te.jsxs("div", { className: "bc-note", children: [
      "预览只显示前 ",
      Math.min(QA, n.rows.length),
      " 行 ×",
      " ",
      s,
      " 列（共 ",
      n.rows.length,
      " 行 × ",
      a,
      " ",
      "列），完整内容请下载。"
    ] })
  ] });
}
function YN({ url: i, name: t }) {
  const e = zs.useRef(null), [n, r] = zs.useState({ loading: !0, error: "", pages: 0, shown: 0 });
  return zs.useEffect(() => {
    let s = !0, a = null;
    return (async () => {
      const l = await fetch(i);
      if (!l.ok) throw new Error("读取文件字节失败（" + l.status + "）");
      const c = new Uint8Array(await l.arrayBuffer()), u = EM({ data: c }), h = await u.promise;
      if (a = () => {
        u.destroy();
      }, !s) return;
      const d = Math.min(h.numPages, WN);
      r({ loading: !1, error: "", pages: h.numPages, shown: d });
      const f = e.current;
      if (!f) return;
      f.replaceChildren();
      const g = Math.max(240, f.clientWidth || 640), v = Math.min(2, window.devicePixelRatio || 1);
      for (let b = 1; b <= d; b++) {
        if (!s) return;
        const E = await h.getPage(b), w = E.getViewport({ scale: 1 }), A = E.getViewport({
          scale: g / w.width * v
        }), S = document.createElement("canvas");
        S.width = Math.floor(A.width), S.height = Math.floor(A.height), S.style.width = "100%", S.style.display = "block", S.setAttribute("aria-label", t + " 第 " + b + " 页"), f.appendChild(S);
        const x = S.getContext("2d");
        if (!x) throw new Error("浏览器不支持 canvas，无法渲染 PDF");
        await E.render({ canvas: S, canvasContext: x, viewport: A }).promise;
      }
    })().catch((l) => {
      s && r({
        loading: !1,
        error: "PDF 预览失败：" + (l instanceof Error ? l.message : String(l)) + "。可下载查看。",
        pages: 0,
        shown: 0
      });
    }), () => {
      s = !1, a && a();
    };
  }, [i, t]), /* @__PURE__ */ te.jsxs(te.Fragment, { children: [
    n.loading && /* @__PURE__ */ te.jsx("div", { className: "bc-note", children: "正在渲染 PDF…" }),
    n.error && /* @__PURE__ */ te.jsx("div", { className: "bc-err", role: "alert", children: n.error }),
    !n.loading && !n.error && n.pages > 0 && /* @__PURE__ */ te.jsxs("div", { className: "bc-note", children: [
      "共 ",
      n.pages,
      " 页",
      n.shown < n.pages ? "，预览只显示前 " + n.shown + " 页，完整内容请下载。" : "。"
    ] }),
    /* @__PURE__ */ te.jsx("div", { ref: e, "data-file-preview": "pdf" })
  ] });
}
function TC({ kind: i, name: t, url: e }) {
  const [n, r] = zs.useState(null), [s, a] = zs.useState(""), [l, c] = zs.useState("");
  return zs.useEffect(() => {
    if (i === "pdf") return;
    let u = !0;
    return r(null), a(""), c(""), (async () => {
      const h = await fetch(e);
      if (!h.ok) throw new Error("读取文件字节失败（" + h.status + "）");
      const d = await h.blob();
      if (i === "sheet") {
        const f = await HN(d);
        if (!u) return;
        r(
          f.map((g) => ({ name: g.sheet, rows: g.data }))
        );
      } else {
        const f = await d.text(), g = VN.parse(f, {
          skipEmptyLines: "greedy"
        });
        if (!u) return;
        if (g.data.length === 0 && g.errors.length > 0)
          throw new Error(g.errors[0].message);
        g.errors.length > 0 && c(
          "CSV 有 " + g.errors.length + " 处解析提示（首处：" + g.errors[0].message + "），已按可解析部分预览。"
        ), r([{ name: "CSV", rows: g.data }]);
      }
    })().catch((h) => {
      u && a(
        (i === "sheet" ? "表格" : "CSV") + "预览失败：" + (h instanceof Error ? h.message : String(h)) + "。可下载查看。"
      );
    }), () => {
      u = !1;
    };
  }, [i, e]), i === "pdf" ? /* @__PURE__ */ te.jsx(YN, { url: e, name: t }) : s ? /* @__PURE__ */ te.jsx("div", { className: "bc-err", role: "alert", children: s }) : n ? /* @__PURE__ */ te.jsxs(te.Fragment, { children: [
    l && /* @__PURE__ */ te.jsx("div", { className: "bc-note", children: l }),
    /* @__PURE__ */ te.jsx(XN, { sheets: n })
  ] }) : /* @__PURE__ */ te.jsxs("div", { className: "bc-note", children: [
    "正在解析",
    i === "sheet" ? "表格" : " CSV",
    "…"
  ] });
}
function qN(i, t) {
  const e = HT(i);
  return e.render(/* @__PURE__ */ te.jsx(TC, { ...t })), {
    update(n) {
      e.render(/* @__PURE__ */ te.jsx(TC, { ...n }));
    },
    unmount() {
      e.unmount();
    }
  };
}
export {
  qN as mount
};
