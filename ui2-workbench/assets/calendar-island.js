function eg(t) {
  return t && t.__esModule && Object.prototype.hasOwnProperty.call(t, "default") ? t.default : t;
}
var md = { exports: {} }, Nl = {}, vd = { exports: {} }, O = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Zr = Symbol.for("react.element"), tg = Symbol.for("react.portal"), ng = Symbol.for("react.fragment"), rg = Symbol.for("react.strict_mode"), ig = Symbol.for("react.profiler"), lg = Symbol.for("react.provider"), sg = Symbol.for("react.context"), og = Symbol.for("react.forward_ref"), ag = Symbol.for("react.suspense"), ug = Symbol.for("react.memo"), cg = Symbol.for("react.lazy"), lu = Symbol.iterator;
function dg(t) {
  return t === null || typeof t != "object" ? null : (t = lu && t[lu] || t["@@iterator"], typeof t == "function" ? t : null);
}
var yd = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, Ed = Object.assign, wd = {};
function qn(t, e, n) {
  this.props = t, this.context = e, this.refs = wd, this.updater = n || yd;
}
qn.prototype.isReactComponent = {};
qn.prototype.setState = function(t, e) {
  if (typeof t != "object" && typeof t != "function" && t != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, t, e, "setState");
};
qn.prototype.forceUpdate = function(t) {
  this.updater.enqueueForceUpdate(this, t, "forceUpdate");
};
function Ad() {
}
Ad.prototype = qn.prototype;
function Go(t, e, n) {
  this.props = t, this.context = e, this.refs = wd, this.updater = n || yd;
}
var Yo = Go.prototype = new Ad();
Yo.constructor = Go;
Ed(Yo, qn.prototype);
Yo.isPureReactComponent = !0;
var su = Array.isArray, Sd = Object.prototype.hasOwnProperty, Zo = { current: null }, Cd = { key: !0, ref: !0, __self: !0, __source: !0 };
function _d(t, e, n) {
  var r, i = {}, l = null, s = null;
  if (e != null) for (r in e.ref !== void 0 && (s = e.ref), e.key !== void 0 && (l = "" + e.key), e) Sd.call(e, r) && !Cd.hasOwnProperty(r) && (i[r] = e[r]);
  var o = arguments.length - 2;
  if (o === 1) i.children = n;
  else if (1 < o) {
    for (var a = Array(o), u = 0; u < o; u++) a[u] = arguments[u + 2];
    i.children = a;
  }
  if (t && t.defaultProps) for (r in o = t.defaultProps, o) i[r] === void 0 && (i[r] = o[r]);
  return { $$typeof: Zr, type: t, key: l, ref: s, props: i, _owner: Zo.current };
}
function fg(t, e) {
  return { $$typeof: Zr, type: t.type, key: e, ref: t.ref, props: t.props, _owner: t._owner };
}
function qo(t) {
  return typeof t == "object" && t !== null && t.$$typeof === Zr;
}
function hg(t) {
  var e = { "=": "=0", ":": "=2" };
  return "$" + t.replace(/[=:]/g, function(n) {
    return e[n];
  });
}
var ou = /\/+/g;
function Jl(t, e) {
  return typeof t == "object" && t !== null && t.key != null ? hg("" + t.key) : e.toString(36);
}
function Ni(t, e, n, r, i) {
  var l = typeof t;
  (l === "undefined" || l === "boolean") && (t = null);
  var s = !1;
  if (t === null) s = !0;
  else switch (l) {
    case "string":
    case "number":
      s = !0;
      break;
    case "object":
      switch (t.$$typeof) {
        case Zr:
        case tg:
          s = !0;
      }
  }
  if (s) return s = t, i = i(s), t = r === "" ? "." + Jl(s, 0) : r, su(i) ? (n = "", t != null && (n = t.replace(ou, "$&/") + "/"), Ni(i, e, n, "", function(u) {
    return u;
  })) : i != null && (qo(i) && (i = fg(i, n + (!i.key || s && s.key === i.key ? "" : ("" + i.key).replace(ou, "$&/") + "/") + t)), e.push(i)), 1;
  if (s = 0, r = r === "" ? "." : r + ":", su(t)) for (var o = 0; o < t.length; o++) {
    l = t[o];
    var a = r + Jl(l, o);
    s += Ni(l, e, n, a, i);
  }
  else if (a = dg(t), typeof a == "function") for (t = a.call(t), o = 0; !(l = t.next()).done; ) l = l.value, a = r + Jl(l, o++), s += Ni(l, e, n, a, i);
  else if (l === "object") throw e = String(t), Error("Objects are not valid as a React child (found: " + (e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e) + "). If you meant to render a collection of children, use an array instead.");
  return s;
}
function oi(t, e, n) {
  if (t == null) return t;
  var r = [], i = 0;
  return Ni(t, r, "", "", function(l) {
    return e.call(n, l, i++);
  }), r;
}
function pg(t) {
  if (t._status === -1) {
    var e = t._result;
    e = e(), e.then(function(n) {
      (t._status === 0 || t._status === -1) && (t._status = 1, t._result = n);
    }, function(n) {
      (t._status === 0 || t._status === -1) && (t._status = 2, t._result = n);
    }), t._status === -1 && (t._status = 0, t._result = e);
  }
  if (t._status === 1) return t._result.default;
  throw t._result;
}
var ve = { current: null }, Mi = { transition: null }, gg = { ReactCurrentDispatcher: ve, ReactCurrentBatchConfig: Mi, ReactCurrentOwner: Zo };
function kd() {
  throw Error("act(...) is not supported in production builds of React.");
}
O.Children = { map: oi, forEach: function(t, e, n) {
  oi(t, function() {
    e.apply(this, arguments);
  }, n);
}, count: function(t) {
  var e = 0;
  return oi(t, function() {
    e++;
  }), e;
}, toArray: function(t) {
  return oi(t, function(e) {
    return e;
  }) || [];
}, only: function(t) {
  if (!qo(t)) throw Error("React.Children.only expected to receive a single React element child.");
  return t;
} };
O.Component = qn;
O.Fragment = ng;
O.Profiler = ig;
O.PureComponent = Go;
O.StrictMode = rg;
O.Suspense = ag;
O.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = gg;
O.act = kd;
O.cloneElement = function(t, e, n) {
  if (t == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + t + ".");
  var r = Ed({}, t.props), i = t.key, l = t.ref, s = t._owner;
  if (e != null) {
    if (e.ref !== void 0 && (l = e.ref, s = Zo.current), e.key !== void 0 && (i = "" + e.key), t.type && t.type.defaultProps) var o = t.type.defaultProps;
    for (a in e) Sd.call(e, a) && !Cd.hasOwnProperty(a) && (r[a] = e[a] === void 0 && o !== void 0 ? o[a] : e[a]);
  }
  var a = arguments.length - 2;
  if (a === 1) r.children = n;
  else if (1 < a) {
    o = Array(a);
    for (var u = 0; u < a; u++) o[u] = arguments[u + 2];
    r.children = o;
  }
  return { $$typeof: Zr, type: t.type, key: i, ref: l, props: r, _owner: s };
};
O.createContext = function(t) {
  return t = { $$typeof: sg, _currentValue: t, _currentValue2: t, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, t.Provider = { $$typeof: lg, _context: t }, t.Consumer = t;
};
O.createElement = _d;
O.createFactory = function(t) {
  var e = _d.bind(null, t);
  return e.type = t, e;
};
O.createRef = function() {
  return { current: null };
};
O.forwardRef = function(t) {
  return { $$typeof: og, render: t };
};
O.isValidElement = qo;
O.lazy = function(t) {
  return { $$typeof: cg, _payload: { _status: -1, _result: t }, _init: pg };
};
O.memo = function(t, e) {
  return { $$typeof: ug, type: t, compare: e === void 0 ? null : e };
};
O.startTransition = function(t) {
  var e = Mi.transition;
  Mi.transition = {};
  try {
    t();
  } finally {
    Mi.transition = e;
  }
};
O.unstable_act = kd;
O.useCallback = function(t, e) {
  return ve.current.useCallback(t, e);
};
O.useContext = function(t) {
  return ve.current.useContext(t);
};
O.useDebugValue = function() {
};
O.useDeferredValue = function(t) {
  return ve.current.useDeferredValue(t);
};
O.useEffect = function(t, e) {
  return ve.current.useEffect(t, e);
};
O.useId = function() {
  return ve.current.useId();
};
O.useImperativeHandle = function(t, e, n) {
  return ve.current.useImperativeHandle(t, e, n);
};
O.useInsertionEffect = function(t, e) {
  return ve.current.useInsertionEffect(t, e);
};
O.useLayoutEffect = function(t, e) {
  return ve.current.useLayoutEffect(t, e);
};
O.useMemo = function(t, e) {
  return ve.current.useMemo(t, e);
};
O.useReducer = function(t, e, n) {
  return ve.current.useReducer(t, e, n);
};
O.useRef = function(t) {
  return ve.current.useRef(t);
};
O.useState = function(t) {
  return ve.current.useState(t);
};
O.useSyncExternalStore = function(t, e, n) {
  return ve.current.useSyncExternalStore(t, e, n);
};
O.useTransition = function() {
  return ve.current.useTransition();
};
O.version = "18.3.1";
vd.exports = O;
var tt = vd.exports;
const Us = /* @__PURE__ */ eg(tt);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var mg = tt, vg = Symbol.for("react.element"), yg = Symbol.for("react.fragment"), Eg = Object.prototype.hasOwnProperty, wg = mg.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Ag = { key: !0, ref: !0, __self: !0, __source: !0 };
function Dd(t, e, n) {
  var r, i = {}, l = null, s = null;
  n !== void 0 && (l = "" + n), e.key !== void 0 && (l = "" + e.key), e.ref !== void 0 && (s = e.ref);
  for (r in e) Eg.call(e, r) && !Ag.hasOwnProperty(r) && (i[r] = e[r]);
  if (t && t.defaultProps) for (r in e = t.defaultProps, e) i[r] === void 0 && (i[r] = e[r]);
  return { $$typeof: vg, type: t, key: l, ref: s, props: i, _owner: wg.current };
}
Nl.Fragment = yg;
Nl.jsx = Dd;
Nl.jsxs = Dd;
md.exports = Nl;
var _ = md.exports, Rd = { exports: {} }, be = {}, xd = { exports: {} }, Td = {};
/**
 * @license React
 * scheduler.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
(function(t) {
  function e(b, M) {
    var I = b.length;
    b.push(M);
    e: for (; 0 < I; ) {
      var X = I - 1 >>> 1, le = b[X];
      if (0 < i(le, M)) b[X] = M, b[I] = le, I = X;
      else break e;
    }
  }
  function n(b) {
    return b.length === 0 ? null : b[0];
  }
  function r(b) {
    if (b.length === 0) return null;
    var M = b[0], I = b.pop();
    if (I !== M) {
      b[0] = I;
      e: for (var X = 0, le = b.length, li = le >>> 1; X < li; ) {
        var $t = 2 * (X + 1) - 1, Xl = b[$t], Qt = $t + 1, si = b[Qt];
        if (0 > i(Xl, I)) Qt < le && 0 > i(si, Xl) ? (b[X] = si, b[Qt] = I, X = Qt) : (b[X] = Xl, b[$t] = I, X = $t);
        else if (Qt < le && 0 > i(si, I)) b[X] = si, b[Qt] = I, X = Qt;
        else break e;
      }
    }
    return M;
  }
  function i(b, M) {
    var I = b.sortIndex - M.sortIndex;
    return I !== 0 ? I : b.id - M.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var l = performance;
    t.unstable_now = function() {
      return l.now();
    };
  } else {
    var s = Date, o = s.now();
    t.unstable_now = function() {
      return s.now() - o;
    };
  }
  var a = [], u = [], c = 1, d = null, f = 3, h = !1, m = !1, E = !1, S = typeof setTimeout == "function" ? setTimeout : null, p = typeof clearTimeout == "function" ? clearTimeout : null, g = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function v(b) {
    for (var M = n(u); M !== null; ) {
      if (M.callback === null) r(u);
      else if (M.startTime <= b) r(u), M.sortIndex = M.expirationTime, e(a, M);
      else break;
      M = n(u);
    }
  }
  function A(b) {
    if (E = !1, v(b), !m) if (n(a) !== null) m = !0, ql(D);
    else {
      var M = n(u);
      M !== null && Kl(A, M.startTime - b);
    }
  }
  function D(b, M) {
    m = !1, E && (E = !1, p(k), k = -1), h = !0;
    var I = f;
    try {
      for (v(M), d = n(a); d !== null && (!(d.expirationTime > M) || b && !Le()); ) {
        var X = d.callback;
        if (typeof X == "function") {
          d.callback = null, f = d.priorityLevel;
          var le = X(d.expirationTime <= M);
          M = t.unstable_now(), typeof le == "function" ? d.callback = le : d === n(a) && r(a), v(M);
        } else r(a);
        d = n(a);
      }
      if (d !== null) var li = !0;
      else {
        var $t = n(u);
        $t !== null && Kl(A, $t.startTime - M), li = !1;
      }
      return li;
    } finally {
      d = null, f = I, h = !1;
    }
  }
  var R = !1, x = null, k = -1, H = 5, P = -1;
  function Le() {
    return !(t.unstable_now() - P < H);
  }
  function Jn() {
    if (x !== null) {
      var b = t.unstable_now();
      P = b;
      var M = !0;
      try {
        M = x(!0, b);
      } finally {
        M ? er() : (R = !1, x = null);
      }
    } else R = !1;
  }
  var er;
  if (typeof g == "function") er = function() {
    g(Jn);
  };
  else if (typeof MessageChannel < "u") {
    var iu = new MessageChannel(), Jp = iu.port2;
    iu.port1.onmessage = Jn, er = function() {
      Jp.postMessage(null);
    };
  } else er = function() {
    S(Jn, 0);
  };
  function ql(b) {
    x = b, R || (R = !0, er());
  }
  function Kl(b, M) {
    k = S(function() {
      b(t.unstable_now());
    }, M);
  }
  t.unstable_IdlePriority = 5, t.unstable_ImmediatePriority = 1, t.unstable_LowPriority = 4, t.unstable_NormalPriority = 3, t.unstable_Profiling = null, t.unstable_UserBlockingPriority = 2, t.unstable_cancelCallback = function(b) {
    b.callback = null;
  }, t.unstable_continueExecution = function() {
    m || h || (m = !0, ql(D));
  }, t.unstable_forceFrameRate = function(b) {
    0 > b || 125 < b ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : H = 0 < b ? Math.floor(1e3 / b) : 5;
  }, t.unstable_getCurrentPriorityLevel = function() {
    return f;
  }, t.unstable_getFirstCallbackNode = function() {
    return n(a);
  }, t.unstable_next = function(b) {
    switch (f) {
      case 1:
      case 2:
      case 3:
        var M = 3;
        break;
      default:
        M = f;
    }
    var I = f;
    f = M;
    try {
      return b();
    } finally {
      f = I;
    }
  }, t.unstable_pauseExecution = function() {
  }, t.unstable_requestPaint = function() {
  }, t.unstable_runWithPriority = function(b, M) {
    switch (b) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        b = 3;
    }
    var I = f;
    f = b;
    try {
      return M();
    } finally {
      f = I;
    }
  }, t.unstable_scheduleCallback = function(b, M, I) {
    var X = t.unstable_now();
    switch (typeof I == "object" && I !== null ? (I = I.delay, I = typeof I == "number" && 0 < I ? X + I : X) : I = X, b) {
      case 1:
        var le = -1;
        break;
      case 2:
        le = 250;
        break;
      case 5:
        le = 1073741823;
        break;
      case 4:
        le = 1e4;
        break;
      default:
        le = 5e3;
    }
    return le = I + le, b = { id: c++, callback: M, priorityLevel: b, startTime: I, expirationTime: le, sortIndex: -1 }, I > X ? (b.sortIndex = I, e(u, b), n(a) === null && b === n(u) && (E ? (p(k), k = -1) : E = !0, Kl(A, I - X))) : (b.sortIndex = le, e(a, b), m || h || (m = !0, ql(D))), b;
  }, t.unstable_shouldYield = Le, t.unstable_wrapCallback = function(b) {
    var M = f;
    return function() {
      var I = f;
      f = M;
      try {
        return b.apply(this, arguments);
      } finally {
        f = I;
      }
    };
  };
})(Td);
xd.exports = Td;
var Sg = xd.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Cg = tt, Te = Sg;
function C(t) {
  for (var e = "https://reactjs.org/docs/error-decoder.html?invariant=" + t, n = 1; n < arguments.length; n++) e += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + t + "; visit " + e + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var bd = /* @__PURE__ */ new Set(), Rr = {};
function fn(t, e) {
  Ln(t, e), Ln(t + "Capture", e);
}
function Ln(t, e) {
  for (Rr[t] = e, t = 0; t < e.length; t++) bd.add(e[t]);
}
var ut = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Vs = Object.prototype.hasOwnProperty, _g = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, au = {}, uu = {};
function kg(t) {
  return Vs.call(uu, t) ? !0 : Vs.call(au, t) ? !1 : _g.test(t) ? uu[t] = !0 : (au[t] = !0, !1);
}
function Dg(t, e, n, r) {
  if (n !== null && n.type === 0) return !1;
  switch (typeof e) {
    case "function":
    case "symbol":
      return !0;
    case "boolean":
      return r ? !1 : n !== null ? !n.acceptsBooleans : (t = t.toLowerCase().slice(0, 5), t !== "data-" && t !== "aria-");
    default:
      return !1;
  }
}
function Rg(t, e, n, r) {
  if (e === null || typeof e > "u" || Dg(t, e, n, r)) return !0;
  if (r) return !1;
  if (n !== null) switch (n.type) {
    case 3:
      return !e;
    case 4:
      return e === !1;
    case 5:
      return isNaN(e);
    case 6:
      return isNaN(e) || 1 > e;
  }
  return !1;
}
function ye(t, e, n, r, i, l, s) {
  this.acceptsBooleans = e === 2 || e === 3 || e === 4, this.attributeName = r, this.attributeNamespace = i, this.mustUseProperty = n, this.propertyName = t, this.type = e, this.sanitizeURL = l, this.removeEmptyString = s;
}
var ce = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(t) {
  ce[t] = new ye(t, 0, !1, t, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(t) {
  var e = t[0];
  ce[e] = new ye(e, 1, !1, t[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(t) {
  ce[t] = new ye(t, 2, !1, t.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(t) {
  ce[t] = new ye(t, 2, !1, t, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(t) {
  ce[t] = new ye(t, 3, !1, t.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(t) {
  ce[t] = new ye(t, 3, !0, t, null, !1, !1);
});
["capture", "download"].forEach(function(t) {
  ce[t] = new ye(t, 4, !1, t, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(t) {
  ce[t] = new ye(t, 6, !1, t, null, !1, !1);
});
["rowSpan", "start"].forEach(function(t) {
  ce[t] = new ye(t, 5, !1, t.toLowerCase(), null, !1, !1);
});
var Ko = /[\-:]([a-z])/g;
function Xo(t) {
  return t[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(t) {
  var e = t.replace(
    Ko,
    Xo
  );
  ce[e] = new ye(e, 1, !1, t, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(t) {
  var e = t.replace(Ko, Xo);
  ce[e] = new ye(e, 1, !1, t, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(t) {
  var e = t.replace(Ko, Xo);
  ce[e] = new ye(e, 1, !1, t, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(t) {
  ce[t] = new ye(t, 1, !1, t.toLowerCase(), null, !1, !1);
});
ce.xlinkHref = new ye("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(t) {
  ce[t] = new ye(t, 1, !1, t.toLowerCase(), null, !0, !0);
});
function Jo(t, e, n, r) {
  var i = ce.hasOwnProperty(e) ? ce[e] : null;
  (i !== null ? i.type !== 0 : r || !(2 < e.length) || e[0] !== "o" && e[0] !== "O" || e[1] !== "n" && e[1] !== "N") && (Rg(e, n, i, r) && (n = null), r || i === null ? kg(e) && (n === null ? t.removeAttribute(e) : t.setAttribute(e, "" + n)) : i.mustUseProperty ? t[i.propertyName] = n === null ? i.type === 3 ? !1 : "" : n : (e = i.attributeName, r = i.attributeNamespace, n === null ? t.removeAttribute(e) : (i = i.type, n = i === 3 || i === 4 && n === !0 ? "" : "" + n, r ? t.setAttributeNS(r, e, n) : t.setAttribute(e, n))));
}
var gt = Cg.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, ai = Symbol.for("react.element"), wn = Symbol.for("react.portal"), An = Symbol.for("react.fragment"), ea = Symbol.for("react.strict_mode"), Ws = Symbol.for("react.profiler"), Nd = Symbol.for("react.provider"), Md = Symbol.for("react.context"), ta = Symbol.for("react.forward_ref"), $s = Symbol.for("react.suspense"), Qs = Symbol.for("react.suspense_list"), na = Symbol.for("react.memo"), vt = Symbol.for("react.lazy"), Id = Symbol.for("react.offscreen"), cu = Symbol.iterator;
function tr(t) {
  return t === null || typeof t != "object" ? null : (t = cu && t[cu] || t["@@iterator"], typeof t == "function" ? t : null);
}
var q = Object.assign, es;
function cr(t) {
  if (es === void 0) try {
    throw Error();
  } catch (n) {
    var e = n.stack.trim().match(/\n( *(at )?)/);
    es = e && e[1] || "";
  }
  return `
` + es + t;
}
var ts = !1;
function ns(t, e) {
  if (!t || ts) return "";
  ts = !0;
  var n = Error.prepareStackTrace;
  Error.prepareStackTrace = void 0;
  try {
    if (e) if (e = function() {
      throw Error();
    }, Object.defineProperty(e.prototype, "props", { set: function() {
      throw Error();
    } }), typeof Reflect == "object" && Reflect.construct) {
      try {
        Reflect.construct(e, []);
      } catch (u) {
        var r = u;
      }
      Reflect.construct(t, [], e);
    } else {
      try {
        e.call();
      } catch (u) {
        r = u;
      }
      t.call(e.prototype);
    }
    else {
      try {
        throw Error();
      } catch (u) {
        r = u;
      }
      t();
    }
  } catch (u) {
    if (u && r && typeof u.stack == "string") {
      for (var i = u.stack.split(`
`), l = r.stack.split(`
`), s = i.length - 1, o = l.length - 1; 1 <= s && 0 <= o && i[s] !== l[o]; ) o--;
      for (; 1 <= s && 0 <= o; s--, o--) if (i[s] !== l[o]) {
        if (s !== 1 || o !== 1)
          do
            if (s--, o--, 0 > o || i[s] !== l[o]) {
              var a = `
` + i[s].replace(" at new ", " at ");
              return t.displayName && a.includes("<anonymous>") && (a = a.replace("<anonymous>", t.displayName)), a;
            }
          while (1 <= s && 0 <= o);
        break;
      }
    }
  } finally {
    ts = !1, Error.prepareStackTrace = n;
  }
  return (t = t ? t.displayName || t.name : "") ? cr(t) : "";
}
function xg(t) {
  switch (t.tag) {
    case 5:
      return cr(t.type);
    case 16:
      return cr("Lazy");
    case 13:
      return cr("Suspense");
    case 19:
      return cr("SuspenseList");
    case 0:
    case 2:
    case 15:
      return t = ns(t.type, !1), t;
    case 11:
      return t = ns(t.type.render, !1), t;
    case 1:
      return t = ns(t.type, !0), t;
    default:
      return "";
  }
}
function Gs(t) {
  if (t == null) return null;
  if (typeof t == "function") return t.displayName || t.name || null;
  if (typeof t == "string") return t;
  switch (t) {
    case An:
      return "Fragment";
    case wn:
      return "Portal";
    case Ws:
      return "Profiler";
    case ea:
      return "StrictMode";
    case $s:
      return "Suspense";
    case Qs:
      return "SuspenseList";
  }
  if (typeof t == "object") switch (t.$$typeof) {
    case Md:
      return (t.displayName || "Context") + ".Consumer";
    case Nd:
      return (t._context.displayName || "Context") + ".Provider";
    case ta:
      var e = t.render;
      return t = t.displayName, t || (t = e.displayName || e.name || "", t = t !== "" ? "ForwardRef(" + t + ")" : "ForwardRef"), t;
    case na:
      return e = t.displayName || null, e !== null ? e : Gs(t.type) || "Memo";
    case vt:
      e = t._payload, t = t._init;
      try {
        return Gs(t(e));
      } catch {
      }
  }
  return null;
}
function Tg(t) {
  var e = t.type;
  switch (t.tag) {
    case 24:
      return "Cache";
    case 9:
      return (e.displayName || "Context") + ".Consumer";
    case 10:
      return (e._context.displayName || "Context") + ".Provider";
    case 18:
      return "DehydratedFragment";
    case 11:
      return t = e.render, t = t.displayName || t.name || "", e.displayName || (t !== "" ? "ForwardRef(" + t + ")" : "ForwardRef");
    case 7:
      return "Fragment";
    case 5:
      return e;
    case 4:
      return "Portal";
    case 3:
      return "Root";
    case 6:
      return "Text";
    case 16:
      return Gs(e);
    case 8:
      return e === ea ? "StrictMode" : "Mode";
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
      if (typeof e == "function") return e.displayName || e.name || null;
      if (typeof e == "string") return e;
  }
  return null;
}
function zt(t) {
  switch (typeof t) {
    case "boolean":
    case "number":
    case "string":
    case "undefined":
      return t;
    case "object":
      return t;
    default:
      return "";
  }
}
function Od(t) {
  var e = t.type;
  return (t = t.nodeName) && t.toLowerCase() === "input" && (e === "checkbox" || e === "radio");
}
function bg(t) {
  var e = Od(t) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(t.constructor.prototype, e), r = "" + t[e];
  if (!t.hasOwnProperty(e) && typeof n < "u" && typeof n.get == "function" && typeof n.set == "function") {
    var i = n.get, l = n.set;
    return Object.defineProperty(t, e, { configurable: !0, get: function() {
      return i.call(this);
    }, set: function(s) {
      r = "" + s, l.call(this, s);
    } }), Object.defineProperty(t, e, { enumerable: n.enumerable }), { getValue: function() {
      return r;
    }, setValue: function(s) {
      r = "" + s;
    }, stopTracking: function() {
      t._valueTracker = null, delete t[e];
    } };
  }
}
function ui(t) {
  t._valueTracker || (t._valueTracker = bg(t));
}
function Pd(t) {
  if (!t) return !1;
  var e = t._valueTracker;
  if (!e) return !0;
  var n = e.getValue(), r = "";
  return t && (r = Od(t) ? t.checked ? "true" : "false" : t.value), t = r, t !== n ? (e.setValue(t), !0) : !1;
}
function Yi(t) {
  if (t = t || (typeof document < "u" ? document : void 0), typeof t > "u") return null;
  try {
    return t.activeElement || t.body;
  } catch {
    return t.body;
  }
}
function Ys(t, e) {
  var n = e.checked;
  return q({}, e, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? t._wrapperState.initialChecked });
}
function du(t, e) {
  var n = e.defaultValue == null ? "" : e.defaultValue, r = e.checked != null ? e.checked : e.defaultChecked;
  n = zt(e.value != null ? e.value : n), t._wrapperState = { initialChecked: r, initialValue: n, controlled: e.type === "checkbox" || e.type === "radio" ? e.checked != null : e.value != null };
}
function zd(t, e) {
  e = e.checked, e != null && Jo(t, "checked", e, !1);
}
function Zs(t, e) {
  zd(t, e);
  var n = zt(e.value), r = e.type;
  if (n != null) r === "number" ? (n === 0 && t.value === "" || t.value != n) && (t.value = "" + n) : t.value !== "" + n && (t.value = "" + n);
  else if (r === "submit" || r === "reset") {
    t.removeAttribute("value");
    return;
  }
  e.hasOwnProperty("value") ? qs(t, e.type, n) : e.hasOwnProperty("defaultValue") && qs(t, e.type, zt(e.defaultValue)), e.checked == null && e.defaultChecked != null && (t.defaultChecked = !!e.defaultChecked);
}
function fu(t, e, n) {
  if (e.hasOwnProperty("value") || e.hasOwnProperty("defaultValue")) {
    var r = e.type;
    if (!(r !== "submit" && r !== "reset" || e.value !== void 0 && e.value !== null)) return;
    e = "" + t._wrapperState.initialValue, n || e === t.value || (t.value = e), t.defaultValue = e;
  }
  n = t.name, n !== "" && (t.name = ""), t.defaultChecked = !!t._wrapperState.initialChecked, n !== "" && (t.name = n);
}
function qs(t, e, n) {
  (e !== "number" || Yi(t.ownerDocument) !== t) && (n == null ? t.defaultValue = "" + t._wrapperState.initialValue : t.defaultValue !== "" + n && (t.defaultValue = "" + n));
}
var dr = Array.isArray;
function Mn(t, e, n, r) {
  if (t = t.options, e) {
    e = {};
    for (var i = 0; i < n.length; i++) e["$" + n[i]] = !0;
    for (n = 0; n < t.length; n++) i = e.hasOwnProperty("$" + t[n].value), t[n].selected !== i && (t[n].selected = i), i && r && (t[n].defaultSelected = !0);
  } else {
    for (n = "" + zt(n), e = null, i = 0; i < t.length; i++) {
      if (t[i].value === n) {
        t[i].selected = !0, r && (t[i].defaultSelected = !0);
        return;
      }
      e !== null || t[i].disabled || (e = t[i]);
    }
    e !== null && (e.selected = !0);
  }
}
function Ks(t, e) {
  if (e.dangerouslySetInnerHTML != null) throw Error(C(91));
  return q({}, e, { value: void 0, defaultValue: void 0, children: "" + t._wrapperState.initialValue });
}
function hu(t, e) {
  var n = e.value;
  if (n == null) {
    if (n = e.children, e = e.defaultValue, n != null) {
      if (e != null) throw Error(C(92));
      if (dr(n)) {
        if (1 < n.length) throw Error(C(93));
        n = n[0];
      }
      e = n;
    }
    e == null && (e = ""), n = e;
  }
  t._wrapperState = { initialValue: zt(n) };
}
function jd(t, e) {
  var n = zt(e.value), r = zt(e.defaultValue);
  n != null && (n = "" + n, n !== t.value && (t.value = n), e.defaultValue == null && t.defaultValue !== n && (t.defaultValue = n)), r != null && (t.defaultValue = "" + r);
}
function pu(t) {
  var e = t.textContent;
  e === t._wrapperState.initialValue && e !== "" && e !== null && (t.value = e);
}
function Hd(t) {
  switch (t) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function Xs(t, e) {
  return t == null || t === "http://www.w3.org/1999/xhtml" ? Hd(e) : t === "http://www.w3.org/2000/svg" && e === "foreignObject" ? "http://www.w3.org/1999/xhtml" : t;
}
var ci, Bd = function(t) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(e, n, r, i) {
    MSApp.execUnsafeLocalFunction(function() {
      return t(e, n, r, i);
    });
  } : t;
}(function(t, e) {
  if (t.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in t) t.innerHTML = e;
  else {
    for (ci = ci || document.createElement("div"), ci.innerHTML = "<svg>" + e.valueOf().toString() + "</svg>", e = ci.firstChild; t.firstChild; ) t.removeChild(t.firstChild);
    for (; e.firstChild; ) t.appendChild(e.firstChild);
  }
});
function xr(t, e) {
  if (e) {
    var n = t.firstChild;
    if (n && n === t.lastChild && n.nodeType === 3) {
      n.nodeValue = e;
      return;
    }
  }
  t.textContent = e;
}
var pr = {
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
}, Ng = ["Webkit", "ms", "Moz", "O"];
Object.keys(pr).forEach(function(t) {
  Ng.forEach(function(e) {
    e = e + t.charAt(0).toUpperCase() + t.substring(1), pr[e] = pr[t];
  });
});
function Fd(t, e, n) {
  return e == null || typeof e == "boolean" || e === "" ? "" : n || typeof e != "number" || e === 0 || pr.hasOwnProperty(t) && pr[t] ? ("" + e).trim() : e + "px";
}
function Ld(t, e) {
  t = t.style;
  for (var n in e) if (e.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, i = Fd(n, e[n], r);
    n === "float" && (n = "cssFloat"), r ? t.setProperty(n, i) : t[n] = i;
  }
}
var Mg = q({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function Js(t, e) {
  if (e) {
    if (Mg[t] && (e.children != null || e.dangerouslySetInnerHTML != null)) throw Error(C(137, t));
    if (e.dangerouslySetInnerHTML != null) {
      if (e.children != null) throw Error(C(60));
      if (typeof e.dangerouslySetInnerHTML != "object" || !("__html" in e.dangerouslySetInnerHTML)) throw Error(C(61));
    }
    if (e.style != null && typeof e.style != "object") throw Error(C(62));
  }
}
function eo(t, e) {
  if (t.indexOf("-") === -1) return typeof e.is == "string";
  switch (t) {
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
var to = null;
function ra(t) {
  return t = t.target || t.srcElement || window, t.correspondingUseElement && (t = t.correspondingUseElement), t.nodeType === 3 ? t.parentNode : t;
}
var no = null, In = null, On = null;
function gu(t) {
  if (t = Xr(t)) {
    if (typeof no != "function") throw Error(C(280));
    var e = t.stateNode;
    e && (e = zl(e), no(t.stateNode, t.type, e));
  }
}
function Ud(t) {
  In ? On ? On.push(t) : On = [t] : In = t;
}
function Vd() {
  if (In) {
    var t = In, e = On;
    if (On = In = null, gu(t), e) for (t = 0; t < e.length; t++) gu(e[t]);
  }
}
function Wd(t, e) {
  return t(e);
}
function $d() {
}
var rs = !1;
function Qd(t, e, n) {
  if (rs) return t(e, n);
  rs = !0;
  try {
    return Wd(t, e, n);
  } finally {
    rs = !1, (In !== null || On !== null) && ($d(), Vd());
  }
}
function Tr(t, e) {
  var n = t.stateNode;
  if (n === null) return null;
  var r = zl(n);
  if (r === null) return null;
  n = r[e];
  e: switch (e) {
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
      (r = !r.disabled) || (t = t.type, r = !(t === "button" || t === "input" || t === "select" || t === "textarea")), t = !r;
      break e;
    default:
      t = !1;
  }
  if (t) return null;
  if (n && typeof n != "function") throw Error(C(231, e, typeof n));
  return n;
}
var ro = !1;
if (ut) try {
  var nr = {};
  Object.defineProperty(nr, "passive", { get: function() {
    ro = !0;
  } }), window.addEventListener("test", nr, nr), window.removeEventListener("test", nr, nr);
} catch {
  ro = !1;
}
function Ig(t, e, n, r, i, l, s, o, a) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    e.apply(n, u);
  } catch (c) {
    this.onError(c);
  }
}
var gr = !1, Zi = null, qi = !1, io = null, Og = { onError: function(t) {
  gr = !0, Zi = t;
} };
function Pg(t, e, n, r, i, l, s, o, a) {
  gr = !1, Zi = null, Ig.apply(Og, arguments);
}
function zg(t, e, n, r, i, l, s, o, a) {
  if (Pg.apply(this, arguments), gr) {
    if (gr) {
      var u = Zi;
      gr = !1, Zi = null;
    } else throw Error(C(198));
    qi || (qi = !0, io = u);
  }
}
function hn(t) {
  var e = t, n = t;
  if (t.alternate) for (; e.return; ) e = e.return;
  else {
    t = e;
    do
      e = t, e.flags & 4098 && (n = e.return), t = e.return;
    while (t);
  }
  return e.tag === 3 ? n : null;
}
function Gd(t) {
  if (t.tag === 13) {
    var e = t.memoizedState;
    if (e === null && (t = t.alternate, t !== null && (e = t.memoizedState)), e !== null) return e.dehydrated;
  }
  return null;
}
function mu(t) {
  if (hn(t) !== t) throw Error(C(188));
}
function jg(t) {
  var e = t.alternate;
  if (!e) {
    if (e = hn(t), e === null) throw Error(C(188));
    return e !== t ? null : t;
  }
  for (var n = t, r = e; ; ) {
    var i = n.return;
    if (i === null) break;
    var l = i.alternate;
    if (l === null) {
      if (r = i.return, r !== null) {
        n = r;
        continue;
      }
      break;
    }
    if (i.child === l.child) {
      for (l = i.child; l; ) {
        if (l === n) return mu(i), t;
        if (l === r) return mu(i), e;
        l = l.sibling;
      }
      throw Error(C(188));
    }
    if (n.return !== r.return) n = i, r = l;
    else {
      for (var s = !1, o = i.child; o; ) {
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
      if (!s) {
        for (o = l.child; o; ) {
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
        if (!s) throw Error(C(189));
      }
    }
    if (n.alternate !== r) throw Error(C(190));
  }
  if (n.tag !== 3) throw Error(C(188));
  return n.stateNode.current === n ? t : e;
}
function Yd(t) {
  return t = jg(t), t !== null ? Zd(t) : null;
}
function Zd(t) {
  if (t.tag === 5 || t.tag === 6) return t;
  for (t = t.child; t !== null; ) {
    var e = Zd(t);
    if (e !== null) return e;
    t = t.sibling;
  }
  return null;
}
var qd = Te.unstable_scheduleCallback, vu = Te.unstable_cancelCallback, Hg = Te.unstable_shouldYield, Bg = Te.unstable_requestPaint, J = Te.unstable_now, Fg = Te.unstable_getCurrentPriorityLevel, ia = Te.unstable_ImmediatePriority, Kd = Te.unstable_UserBlockingPriority, Ki = Te.unstable_NormalPriority, Lg = Te.unstable_LowPriority, Xd = Te.unstable_IdlePriority, Ml = null, Je = null;
function Ug(t) {
  if (Je && typeof Je.onCommitFiberRoot == "function") try {
    Je.onCommitFiberRoot(Ml, t, void 0, (t.current.flags & 128) === 128);
  } catch {
  }
}
var Qe = Math.clz32 ? Math.clz32 : $g, Vg = Math.log, Wg = Math.LN2;
function $g(t) {
  return t >>>= 0, t === 0 ? 32 : 31 - (Vg(t) / Wg | 0) | 0;
}
var di = 64, fi = 4194304;
function fr(t) {
  switch (t & -t) {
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
      return t & 4194240;
    case 4194304:
    case 8388608:
    case 16777216:
    case 33554432:
    case 67108864:
      return t & 130023424;
    case 134217728:
      return 134217728;
    case 268435456:
      return 268435456;
    case 536870912:
      return 536870912;
    case 1073741824:
      return 1073741824;
    default:
      return t;
  }
}
function Xi(t, e) {
  var n = t.pendingLanes;
  if (n === 0) return 0;
  var r = 0, i = t.suspendedLanes, l = t.pingedLanes, s = n & 268435455;
  if (s !== 0) {
    var o = s & ~i;
    o !== 0 ? r = fr(o) : (l &= s, l !== 0 && (r = fr(l)));
  } else s = n & ~i, s !== 0 ? r = fr(s) : l !== 0 && (r = fr(l));
  if (r === 0) return 0;
  if (e !== 0 && e !== r && !(e & i) && (i = r & -r, l = e & -e, i >= l || i === 16 && (l & 4194240) !== 0)) return e;
  if (r & 4 && (r |= n & 16), e = t.entangledLanes, e !== 0) for (t = t.entanglements, e &= r; 0 < e; ) n = 31 - Qe(e), i = 1 << n, r |= t[n], e &= ~i;
  return r;
}
function Qg(t, e) {
  switch (t) {
    case 1:
    case 2:
    case 4:
      return e + 250;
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
      return e + 5e3;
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
function Gg(t, e) {
  for (var n = t.suspendedLanes, r = t.pingedLanes, i = t.expirationTimes, l = t.pendingLanes; 0 < l; ) {
    var s = 31 - Qe(l), o = 1 << s, a = i[s];
    a === -1 ? (!(o & n) || o & r) && (i[s] = Qg(o, e)) : a <= e && (t.expiredLanes |= o), l &= ~o;
  }
}
function lo(t) {
  return t = t.pendingLanes & -1073741825, t !== 0 ? t : t & 1073741824 ? 1073741824 : 0;
}
function Jd() {
  var t = di;
  return di <<= 1, !(di & 4194240) && (di = 64), t;
}
function is(t) {
  for (var e = [], n = 0; 31 > n; n++) e.push(t);
  return e;
}
function qr(t, e, n) {
  t.pendingLanes |= e, e !== 536870912 && (t.suspendedLanes = 0, t.pingedLanes = 0), t = t.eventTimes, e = 31 - Qe(e), t[e] = n;
}
function Yg(t, e) {
  var n = t.pendingLanes & ~e;
  t.pendingLanes = e, t.suspendedLanes = 0, t.pingedLanes = 0, t.expiredLanes &= e, t.mutableReadLanes &= e, t.entangledLanes &= e, e = t.entanglements;
  var r = t.eventTimes;
  for (t = t.expirationTimes; 0 < n; ) {
    var i = 31 - Qe(n), l = 1 << i;
    e[i] = 0, r[i] = -1, t[i] = -1, n &= ~l;
  }
}
function la(t, e) {
  var n = t.entangledLanes |= e;
  for (t = t.entanglements; n; ) {
    var r = 31 - Qe(n), i = 1 << r;
    i & e | t[r] & e && (t[r] |= e), n &= ~i;
  }
}
var F = 0;
function ef(t) {
  return t &= -t, 1 < t ? 4 < t ? t & 268435455 ? 16 : 536870912 : 4 : 1;
}
var tf, sa, nf, rf, lf, so = !1, hi = [], Dt = null, Rt = null, xt = null, br = /* @__PURE__ */ new Map(), Nr = /* @__PURE__ */ new Map(), Et = [], Zg = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function yu(t, e) {
  switch (t) {
    case "focusin":
    case "focusout":
      Dt = null;
      break;
    case "dragenter":
    case "dragleave":
      Rt = null;
      break;
    case "mouseover":
    case "mouseout":
      xt = null;
      break;
    case "pointerover":
    case "pointerout":
      br.delete(e.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      Nr.delete(e.pointerId);
  }
}
function rr(t, e, n, r, i, l) {
  return t === null || t.nativeEvent !== l ? (t = { blockedOn: e, domEventName: n, eventSystemFlags: r, nativeEvent: l, targetContainers: [i] }, e !== null && (e = Xr(e), e !== null && sa(e)), t) : (t.eventSystemFlags |= r, e = t.targetContainers, i !== null && e.indexOf(i) === -1 && e.push(i), t);
}
function qg(t, e, n, r, i) {
  switch (e) {
    case "focusin":
      return Dt = rr(Dt, t, e, n, r, i), !0;
    case "dragenter":
      return Rt = rr(Rt, t, e, n, r, i), !0;
    case "mouseover":
      return xt = rr(xt, t, e, n, r, i), !0;
    case "pointerover":
      var l = i.pointerId;
      return br.set(l, rr(br.get(l) || null, t, e, n, r, i)), !0;
    case "gotpointercapture":
      return l = i.pointerId, Nr.set(l, rr(Nr.get(l) || null, t, e, n, r, i)), !0;
  }
  return !1;
}
function sf(t) {
  var e = Xt(t.target);
  if (e !== null) {
    var n = hn(e);
    if (n !== null) {
      if (e = n.tag, e === 13) {
        if (e = Gd(n), e !== null) {
          t.blockedOn = e, lf(t.priority, function() {
            nf(n);
          });
          return;
        }
      } else if (e === 3 && n.stateNode.current.memoizedState.isDehydrated) {
        t.blockedOn = n.tag === 3 ? n.stateNode.containerInfo : null;
        return;
      }
    }
  }
  t.blockedOn = null;
}
function Ii(t) {
  if (t.blockedOn !== null) return !1;
  for (var e = t.targetContainers; 0 < e.length; ) {
    var n = oo(t.domEventName, t.eventSystemFlags, e[0], t.nativeEvent);
    if (n === null) {
      n = t.nativeEvent;
      var r = new n.constructor(n.type, n);
      to = r, n.target.dispatchEvent(r), to = null;
    } else return e = Xr(n), e !== null && sa(e), t.blockedOn = n, !1;
    e.shift();
  }
  return !0;
}
function Eu(t, e, n) {
  Ii(t) && n.delete(e);
}
function Kg() {
  so = !1, Dt !== null && Ii(Dt) && (Dt = null), Rt !== null && Ii(Rt) && (Rt = null), xt !== null && Ii(xt) && (xt = null), br.forEach(Eu), Nr.forEach(Eu);
}
function ir(t, e) {
  t.blockedOn === e && (t.blockedOn = null, so || (so = !0, Te.unstable_scheduleCallback(Te.unstable_NormalPriority, Kg)));
}
function Mr(t) {
  function e(i) {
    return ir(i, t);
  }
  if (0 < hi.length) {
    ir(hi[0], t);
    for (var n = 1; n < hi.length; n++) {
      var r = hi[n];
      r.blockedOn === t && (r.blockedOn = null);
    }
  }
  for (Dt !== null && ir(Dt, t), Rt !== null && ir(Rt, t), xt !== null && ir(xt, t), br.forEach(e), Nr.forEach(e), n = 0; n < Et.length; n++) r = Et[n], r.blockedOn === t && (r.blockedOn = null);
  for (; 0 < Et.length && (n = Et[0], n.blockedOn === null); ) sf(n), n.blockedOn === null && Et.shift();
}
var Pn = gt.ReactCurrentBatchConfig, Ji = !0;
function Xg(t, e, n, r) {
  var i = F, l = Pn.transition;
  Pn.transition = null;
  try {
    F = 1, oa(t, e, n, r);
  } finally {
    F = i, Pn.transition = l;
  }
}
function Jg(t, e, n, r) {
  var i = F, l = Pn.transition;
  Pn.transition = null;
  try {
    F = 4, oa(t, e, n, r);
  } finally {
    F = i, Pn.transition = l;
  }
}
function oa(t, e, n, r) {
  if (Ji) {
    var i = oo(t, e, n, r);
    if (i === null) ps(t, e, r, el, n), yu(t, r);
    else if (qg(i, t, e, n, r)) r.stopPropagation();
    else if (yu(t, r), e & 4 && -1 < Zg.indexOf(t)) {
      for (; i !== null; ) {
        var l = Xr(i);
        if (l !== null && tf(l), l = oo(t, e, n, r), l === null && ps(t, e, r, el, n), l === i) break;
        i = l;
      }
      i !== null && r.stopPropagation();
    } else ps(t, e, r, null, n);
  }
}
var el = null;
function oo(t, e, n, r) {
  if (el = null, t = ra(r), t = Xt(t), t !== null) if (e = hn(t), e === null) t = null;
  else if (n = e.tag, n === 13) {
    if (t = Gd(e), t !== null) return t;
    t = null;
  } else if (n === 3) {
    if (e.stateNode.current.memoizedState.isDehydrated) return e.tag === 3 ? e.stateNode.containerInfo : null;
    t = null;
  } else e !== t && (t = null);
  return el = t, null;
}
function of(t) {
  switch (t) {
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
      switch (Fg()) {
        case ia:
          return 1;
        case Kd:
          return 4;
        case Ki:
        case Lg:
          return 16;
        case Xd:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var At = null, aa = null, Oi = null;
function af() {
  if (Oi) return Oi;
  var t, e = aa, n = e.length, r, i = "value" in At ? At.value : At.textContent, l = i.length;
  for (t = 0; t < n && e[t] === i[t]; t++) ;
  var s = n - t;
  for (r = 1; r <= s && e[n - r] === i[l - r]; r++) ;
  return Oi = i.slice(t, 1 < r ? 1 - r : void 0);
}
function Pi(t) {
  var e = t.keyCode;
  return "charCode" in t ? (t = t.charCode, t === 0 && e === 13 && (t = 13)) : t = e, t === 10 && (t = 13), 32 <= t || t === 13 ? t : 0;
}
function pi() {
  return !0;
}
function wu() {
  return !1;
}
function Ne(t) {
  function e(n, r, i, l, s) {
    this._reactName = n, this._targetInst = i, this.type = r, this.nativeEvent = l, this.target = s, this.currentTarget = null;
    for (var o in t) t.hasOwnProperty(o) && (n = t[o], this[o] = n ? n(l) : l[o]);
    return this.isDefaultPrevented = (l.defaultPrevented != null ? l.defaultPrevented : l.returnValue === !1) ? pi : wu, this.isPropagationStopped = wu, this;
  }
  return q(e.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = pi);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = pi);
  }, persist: function() {
  }, isPersistent: pi }), e;
}
var Kn = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(t) {
  return t.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, ua = Ne(Kn), Kr = q({}, Kn, { view: 0, detail: 0 }), em = Ne(Kr), ls, ss, lr, Il = q({}, Kr, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: ca, button: 0, buttons: 0, relatedTarget: function(t) {
  return t.relatedTarget === void 0 ? t.fromElement === t.srcElement ? t.toElement : t.fromElement : t.relatedTarget;
}, movementX: function(t) {
  return "movementX" in t ? t.movementX : (t !== lr && (lr && t.type === "mousemove" ? (ls = t.screenX - lr.screenX, ss = t.screenY - lr.screenY) : ss = ls = 0, lr = t), ls);
}, movementY: function(t) {
  return "movementY" in t ? t.movementY : ss;
} }), Au = Ne(Il), tm = q({}, Il, { dataTransfer: 0 }), nm = Ne(tm), rm = q({}, Kr, { relatedTarget: 0 }), os = Ne(rm), im = q({}, Kn, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), lm = Ne(im), sm = q({}, Kn, { clipboardData: function(t) {
  return "clipboardData" in t ? t.clipboardData : window.clipboardData;
} }), om = Ne(sm), am = q({}, Kn, { data: 0 }), Su = Ne(am), um = {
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
}, cm = {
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
}, dm = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function fm(t) {
  var e = this.nativeEvent;
  return e.getModifierState ? e.getModifierState(t) : (t = dm[t]) ? !!e[t] : !1;
}
function ca() {
  return fm;
}
var hm = q({}, Kr, { key: function(t) {
  if (t.key) {
    var e = um[t.key] || t.key;
    if (e !== "Unidentified") return e;
  }
  return t.type === "keypress" ? (t = Pi(t), t === 13 ? "Enter" : String.fromCharCode(t)) : t.type === "keydown" || t.type === "keyup" ? cm[t.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: ca, charCode: function(t) {
  return t.type === "keypress" ? Pi(t) : 0;
}, keyCode: function(t) {
  return t.type === "keydown" || t.type === "keyup" ? t.keyCode : 0;
}, which: function(t) {
  return t.type === "keypress" ? Pi(t) : t.type === "keydown" || t.type === "keyup" ? t.keyCode : 0;
} }), pm = Ne(hm), gm = q({}, Il, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Cu = Ne(gm), mm = q({}, Kr, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: ca }), vm = Ne(mm), ym = q({}, Kn, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Em = Ne(ym), wm = q({}, Il, {
  deltaX: function(t) {
    return "deltaX" in t ? t.deltaX : "wheelDeltaX" in t ? -t.wheelDeltaX : 0;
  },
  deltaY: function(t) {
    return "deltaY" in t ? t.deltaY : "wheelDeltaY" in t ? -t.wheelDeltaY : "wheelDelta" in t ? -t.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), Am = Ne(wm), Sm = [9, 13, 27, 32], da = ut && "CompositionEvent" in window, mr = null;
ut && "documentMode" in document && (mr = document.documentMode);
var Cm = ut && "TextEvent" in window && !mr, uf = ut && (!da || mr && 8 < mr && 11 >= mr), _u = " ", ku = !1;
function cf(t, e) {
  switch (t) {
    case "keyup":
      return Sm.indexOf(e.keyCode) !== -1;
    case "keydown":
      return e.keyCode !== 229;
    case "keypress":
    case "mousedown":
    case "focusout":
      return !0;
    default:
      return !1;
  }
}
function df(t) {
  return t = t.detail, typeof t == "object" && "data" in t ? t.data : null;
}
var Sn = !1;
function _m(t, e) {
  switch (t) {
    case "compositionend":
      return df(e);
    case "keypress":
      return e.which !== 32 ? null : (ku = !0, _u);
    case "textInput":
      return t = e.data, t === _u && ku ? null : t;
    default:
      return null;
  }
}
function km(t, e) {
  if (Sn) return t === "compositionend" || !da && cf(t, e) ? (t = af(), Oi = aa = At = null, Sn = !1, t) : null;
  switch (t) {
    case "paste":
      return null;
    case "keypress":
      if (!(e.ctrlKey || e.altKey || e.metaKey) || e.ctrlKey && e.altKey) {
        if (e.char && 1 < e.char.length) return e.char;
        if (e.which) return String.fromCharCode(e.which);
      }
      return null;
    case "compositionend":
      return uf && e.locale !== "ko" ? null : e.data;
    default:
      return null;
  }
}
var Dm = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Du(t) {
  var e = t && t.nodeName && t.nodeName.toLowerCase();
  return e === "input" ? !!Dm[t.type] : e === "textarea";
}
function ff(t, e, n, r) {
  Ud(r), e = tl(e, "onChange"), 0 < e.length && (n = new ua("onChange", "change", null, n, r), t.push({ event: n, listeners: e }));
}
var vr = null, Ir = null;
function Rm(t) {
  Cf(t, 0);
}
function Ol(t) {
  var e = kn(t);
  if (Pd(e)) return t;
}
function xm(t, e) {
  if (t === "change") return e;
}
var hf = !1;
if (ut) {
  var as;
  if (ut) {
    var us = "oninput" in document;
    if (!us) {
      var Ru = document.createElement("div");
      Ru.setAttribute("oninput", "return;"), us = typeof Ru.oninput == "function";
    }
    as = us;
  } else as = !1;
  hf = as && (!document.documentMode || 9 < document.documentMode);
}
function xu() {
  vr && (vr.detachEvent("onpropertychange", pf), Ir = vr = null);
}
function pf(t) {
  if (t.propertyName === "value" && Ol(Ir)) {
    var e = [];
    ff(e, Ir, t, ra(t)), Qd(Rm, e);
  }
}
function Tm(t, e, n) {
  t === "focusin" ? (xu(), vr = e, Ir = n, vr.attachEvent("onpropertychange", pf)) : t === "focusout" && xu();
}
function bm(t) {
  if (t === "selectionchange" || t === "keyup" || t === "keydown") return Ol(Ir);
}
function Nm(t, e) {
  if (t === "click") return Ol(e);
}
function Mm(t, e) {
  if (t === "input" || t === "change") return Ol(e);
}
function Im(t, e) {
  return t === e && (t !== 0 || 1 / t === 1 / e) || t !== t && e !== e;
}
var Ye = typeof Object.is == "function" ? Object.is : Im;
function Or(t, e) {
  if (Ye(t, e)) return !0;
  if (typeof t != "object" || t === null || typeof e != "object" || e === null) return !1;
  var n = Object.keys(t), r = Object.keys(e);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var i = n[r];
    if (!Vs.call(e, i) || !Ye(t[i], e[i])) return !1;
  }
  return !0;
}
function Tu(t) {
  for (; t && t.firstChild; ) t = t.firstChild;
  return t;
}
function bu(t, e) {
  var n = Tu(t);
  t = 0;
  for (var r; n; ) {
    if (n.nodeType === 3) {
      if (r = t + n.textContent.length, t <= e && r >= e) return { node: n, offset: e - t };
      t = r;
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
    n = Tu(n);
  }
}
function gf(t, e) {
  return t && e ? t === e ? !0 : t && t.nodeType === 3 ? !1 : e && e.nodeType === 3 ? gf(t, e.parentNode) : "contains" in t ? t.contains(e) : t.compareDocumentPosition ? !!(t.compareDocumentPosition(e) & 16) : !1 : !1;
}
function mf() {
  for (var t = window, e = Yi(); e instanceof t.HTMLIFrameElement; ) {
    try {
      var n = typeof e.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) t = e.contentWindow;
    else break;
    e = Yi(t.document);
  }
  return e;
}
function fa(t) {
  var e = t && t.nodeName && t.nodeName.toLowerCase();
  return e && (e === "input" && (t.type === "text" || t.type === "search" || t.type === "tel" || t.type === "url" || t.type === "password") || e === "textarea" || t.contentEditable === "true");
}
function Om(t) {
  var e = mf(), n = t.focusedElem, r = t.selectionRange;
  if (e !== n && n && n.ownerDocument && gf(n.ownerDocument.documentElement, n)) {
    if (r !== null && fa(n)) {
      if (e = r.start, t = r.end, t === void 0 && (t = e), "selectionStart" in n) n.selectionStart = e, n.selectionEnd = Math.min(t, n.value.length);
      else if (t = (e = n.ownerDocument || document) && e.defaultView || window, t.getSelection) {
        t = t.getSelection();
        var i = n.textContent.length, l = Math.min(r.start, i);
        r = r.end === void 0 ? l : Math.min(r.end, i), !t.extend && l > r && (i = r, r = l, l = i), i = bu(n, l);
        var s = bu(
          n,
          r
        );
        i && s && (t.rangeCount !== 1 || t.anchorNode !== i.node || t.anchorOffset !== i.offset || t.focusNode !== s.node || t.focusOffset !== s.offset) && (e = e.createRange(), e.setStart(i.node, i.offset), t.removeAllRanges(), l > r ? (t.addRange(e), t.extend(s.node, s.offset)) : (e.setEnd(s.node, s.offset), t.addRange(e)));
      }
    }
    for (e = [], t = n; t = t.parentNode; ) t.nodeType === 1 && e.push({ element: t, left: t.scrollLeft, top: t.scrollTop });
    for (typeof n.focus == "function" && n.focus(), n = 0; n < e.length; n++) t = e[n], t.element.scrollLeft = t.left, t.element.scrollTop = t.top;
  }
}
var Pm = ut && "documentMode" in document && 11 >= document.documentMode, Cn = null, ao = null, yr = null, uo = !1;
function Nu(t, e, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  uo || Cn == null || Cn !== Yi(r) || (r = Cn, "selectionStart" in r && fa(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), yr && Or(yr, r) || (yr = r, r = tl(ao, "onSelect"), 0 < r.length && (e = new ua("onSelect", "select", null, e, n), t.push({ event: e, listeners: r }), e.target = Cn)));
}
function gi(t, e) {
  var n = {};
  return n[t.toLowerCase()] = e.toLowerCase(), n["Webkit" + t] = "webkit" + e, n["Moz" + t] = "moz" + e, n;
}
var _n = { animationend: gi("Animation", "AnimationEnd"), animationiteration: gi("Animation", "AnimationIteration"), animationstart: gi("Animation", "AnimationStart"), transitionend: gi("Transition", "TransitionEnd") }, cs = {}, vf = {};
ut && (vf = document.createElement("div").style, "AnimationEvent" in window || (delete _n.animationend.animation, delete _n.animationiteration.animation, delete _n.animationstart.animation), "TransitionEvent" in window || delete _n.transitionend.transition);
function Pl(t) {
  if (cs[t]) return cs[t];
  if (!_n[t]) return t;
  var e = _n[t], n;
  for (n in e) if (e.hasOwnProperty(n) && n in vf) return cs[t] = e[n];
  return t;
}
var yf = Pl("animationend"), Ef = Pl("animationiteration"), wf = Pl("animationstart"), Af = Pl("transitionend"), Sf = /* @__PURE__ */ new Map(), Mu = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function Bt(t, e) {
  Sf.set(t, e), fn(e, [t]);
}
for (var ds = 0; ds < Mu.length; ds++) {
  var fs = Mu[ds], zm = fs.toLowerCase(), jm = fs[0].toUpperCase() + fs.slice(1);
  Bt(zm, "on" + jm);
}
Bt(yf, "onAnimationEnd");
Bt(Ef, "onAnimationIteration");
Bt(wf, "onAnimationStart");
Bt("dblclick", "onDoubleClick");
Bt("focusin", "onFocus");
Bt("focusout", "onBlur");
Bt(Af, "onTransitionEnd");
Ln("onMouseEnter", ["mouseout", "mouseover"]);
Ln("onMouseLeave", ["mouseout", "mouseover"]);
Ln("onPointerEnter", ["pointerout", "pointerover"]);
Ln("onPointerLeave", ["pointerout", "pointerover"]);
fn("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
fn("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
fn("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
fn("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
fn("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
fn("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var hr = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), Hm = new Set("cancel close invalid load scroll toggle".split(" ").concat(hr));
function Iu(t, e, n) {
  var r = t.type || "unknown-event";
  t.currentTarget = n, zg(r, e, void 0, t), t.currentTarget = null;
}
function Cf(t, e) {
  e = (e & 4) !== 0;
  for (var n = 0; n < t.length; n++) {
    var r = t[n], i = r.event;
    r = r.listeners;
    e: {
      var l = void 0;
      if (e) for (var s = r.length - 1; 0 <= s; s--) {
        var o = r[s], a = o.instance, u = o.currentTarget;
        if (o = o.listener, a !== l && i.isPropagationStopped()) break e;
        Iu(i, o, u), l = a;
      }
      else for (s = 0; s < r.length; s++) {
        if (o = r[s], a = o.instance, u = o.currentTarget, o = o.listener, a !== l && i.isPropagationStopped()) break e;
        Iu(i, o, u), l = a;
      }
    }
  }
  if (qi) throw t = io, qi = !1, io = null, t;
}
function U(t, e) {
  var n = e[go];
  n === void 0 && (n = e[go] = /* @__PURE__ */ new Set());
  var r = t + "__bubble";
  n.has(r) || (_f(e, t, 2, !1), n.add(r));
}
function hs(t, e, n) {
  var r = 0;
  e && (r |= 4), _f(n, t, r, e);
}
var mi = "_reactListening" + Math.random().toString(36).slice(2);
function Pr(t) {
  if (!t[mi]) {
    t[mi] = !0, bd.forEach(function(n) {
      n !== "selectionchange" && (Hm.has(n) || hs(n, !1, t), hs(n, !0, t));
    });
    var e = t.nodeType === 9 ? t : t.ownerDocument;
    e === null || e[mi] || (e[mi] = !0, hs("selectionchange", !1, e));
  }
}
function _f(t, e, n, r) {
  switch (of(e)) {
    case 1:
      var i = Xg;
      break;
    case 4:
      i = Jg;
      break;
    default:
      i = oa;
  }
  n = i.bind(null, e, n, t), i = void 0, !ro || e !== "touchstart" && e !== "touchmove" && e !== "wheel" || (i = !0), r ? i !== void 0 ? t.addEventListener(e, n, { capture: !0, passive: i }) : t.addEventListener(e, n, !0) : i !== void 0 ? t.addEventListener(e, n, { passive: i }) : t.addEventListener(e, n, !1);
}
function ps(t, e, n, r, i) {
  var l = r;
  if (!(e & 1) && !(e & 2) && r !== null) e: for (; ; ) {
    if (r === null) return;
    var s = r.tag;
    if (s === 3 || s === 4) {
      var o = r.stateNode.containerInfo;
      if (o === i || o.nodeType === 8 && o.parentNode === i) break;
      if (s === 4) for (s = r.return; s !== null; ) {
        var a = s.tag;
        if ((a === 3 || a === 4) && (a = s.stateNode.containerInfo, a === i || a.nodeType === 8 && a.parentNode === i)) return;
        s = s.return;
      }
      for (; o !== null; ) {
        if (s = Xt(o), s === null) return;
        if (a = s.tag, a === 5 || a === 6) {
          r = l = s;
          continue e;
        }
        o = o.parentNode;
      }
    }
    r = r.return;
  }
  Qd(function() {
    var u = l, c = ra(n), d = [];
    e: {
      var f = Sf.get(t);
      if (f !== void 0) {
        var h = ua, m = t;
        switch (t) {
          case "keypress":
            if (Pi(n) === 0) break e;
          case "keydown":
          case "keyup":
            h = pm;
            break;
          case "focusin":
            m = "focus", h = os;
            break;
          case "focusout":
            m = "blur", h = os;
            break;
          case "beforeblur":
          case "afterblur":
            h = os;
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
            h = Au;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            h = nm;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            h = vm;
            break;
          case yf:
          case Ef:
          case wf:
            h = lm;
            break;
          case Af:
            h = Em;
            break;
          case "scroll":
            h = em;
            break;
          case "wheel":
            h = Am;
            break;
          case "copy":
          case "cut":
          case "paste":
            h = om;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            h = Cu;
        }
        var E = (e & 4) !== 0, S = !E && t === "scroll", p = E ? f !== null ? f + "Capture" : null : f;
        E = [];
        for (var g = u, v; g !== null; ) {
          v = g;
          var A = v.stateNode;
          if (v.tag === 5 && A !== null && (v = A, p !== null && (A = Tr(g, p), A != null && E.push(zr(g, A, v)))), S) break;
          g = g.return;
        }
        0 < E.length && (f = new h(f, m, null, n, c), d.push({ event: f, listeners: E }));
      }
    }
    if (!(e & 7)) {
      e: {
        if (f = t === "mouseover" || t === "pointerover", h = t === "mouseout" || t === "pointerout", f && n !== to && (m = n.relatedTarget || n.fromElement) && (Xt(m) || m[ct])) break e;
        if ((h || f) && (f = c.window === c ? c : (f = c.ownerDocument) ? f.defaultView || f.parentWindow : window, h ? (m = n.relatedTarget || n.toElement, h = u, m = m ? Xt(m) : null, m !== null && (S = hn(m), m !== S || m.tag !== 5 && m.tag !== 6) && (m = null)) : (h = null, m = u), h !== m)) {
          if (E = Au, A = "onMouseLeave", p = "onMouseEnter", g = "mouse", (t === "pointerout" || t === "pointerover") && (E = Cu, A = "onPointerLeave", p = "onPointerEnter", g = "pointer"), S = h == null ? f : kn(h), v = m == null ? f : kn(m), f = new E(A, g + "leave", h, n, c), f.target = S, f.relatedTarget = v, A = null, Xt(c) === u && (E = new E(p, g + "enter", m, n, c), E.target = v, E.relatedTarget = S, A = E), S = A, h && m) t: {
            for (E = h, p = m, g = 0, v = E; v; v = yn(v)) g++;
            for (v = 0, A = p; A; A = yn(A)) v++;
            for (; 0 < g - v; ) E = yn(E), g--;
            for (; 0 < v - g; ) p = yn(p), v--;
            for (; g--; ) {
              if (E === p || p !== null && E === p.alternate) break t;
              E = yn(E), p = yn(p);
            }
            E = null;
          }
          else E = null;
          h !== null && Ou(d, f, h, E, !1), m !== null && S !== null && Ou(d, S, m, E, !0);
        }
      }
      e: {
        if (f = u ? kn(u) : window, h = f.nodeName && f.nodeName.toLowerCase(), h === "select" || h === "input" && f.type === "file") var D = xm;
        else if (Du(f)) if (hf) D = Mm;
        else {
          D = bm;
          var R = Tm;
        }
        else (h = f.nodeName) && h.toLowerCase() === "input" && (f.type === "checkbox" || f.type === "radio") && (D = Nm);
        if (D && (D = D(t, u))) {
          ff(d, D, n, c);
          break e;
        }
        R && R(t, f, u), t === "focusout" && (R = f._wrapperState) && R.controlled && f.type === "number" && qs(f, "number", f.value);
      }
      switch (R = u ? kn(u) : window, t) {
        case "focusin":
          (Du(R) || R.contentEditable === "true") && (Cn = R, ao = u, yr = null);
          break;
        case "focusout":
          yr = ao = Cn = null;
          break;
        case "mousedown":
          uo = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          uo = !1, Nu(d, n, c);
          break;
        case "selectionchange":
          if (Pm) break;
        case "keydown":
        case "keyup":
          Nu(d, n, c);
      }
      var x;
      if (da) e: {
        switch (t) {
          case "compositionstart":
            var k = "onCompositionStart";
            break e;
          case "compositionend":
            k = "onCompositionEnd";
            break e;
          case "compositionupdate":
            k = "onCompositionUpdate";
            break e;
        }
        k = void 0;
      }
      else Sn ? cf(t, n) && (k = "onCompositionEnd") : t === "keydown" && n.keyCode === 229 && (k = "onCompositionStart");
      k && (uf && n.locale !== "ko" && (Sn || k !== "onCompositionStart" ? k === "onCompositionEnd" && Sn && (x = af()) : (At = c, aa = "value" in At ? At.value : At.textContent, Sn = !0)), R = tl(u, k), 0 < R.length && (k = new Su(k, t, null, n, c), d.push({ event: k, listeners: R }), x ? k.data = x : (x = df(n), x !== null && (k.data = x)))), (x = Cm ? _m(t, n) : km(t, n)) && (u = tl(u, "onBeforeInput"), 0 < u.length && (c = new Su("onBeforeInput", "beforeinput", null, n, c), d.push({ event: c, listeners: u }), c.data = x));
    }
    Cf(d, e);
  });
}
function zr(t, e, n) {
  return { instance: t, listener: e, currentTarget: n };
}
function tl(t, e) {
  for (var n = e + "Capture", r = []; t !== null; ) {
    var i = t, l = i.stateNode;
    i.tag === 5 && l !== null && (i = l, l = Tr(t, n), l != null && r.unshift(zr(t, l, i)), l = Tr(t, e), l != null && r.push(zr(t, l, i))), t = t.return;
  }
  return r;
}
function yn(t) {
  if (t === null) return null;
  do
    t = t.return;
  while (t && t.tag !== 5);
  return t || null;
}
function Ou(t, e, n, r, i) {
  for (var l = e._reactName, s = []; n !== null && n !== r; ) {
    var o = n, a = o.alternate, u = o.stateNode;
    if (a !== null && a === r) break;
    o.tag === 5 && u !== null && (o = u, i ? (a = Tr(n, l), a != null && s.unshift(zr(n, a, o))) : i || (a = Tr(n, l), a != null && s.push(zr(n, a, o)))), n = n.return;
  }
  s.length !== 0 && t.push({ event: e, listeners: s });
}
var Bm = /\r\n?/g, Fm = /\u0000|\uFFFD/g;
function Pu(t) {
  return (typeof t == "string" ? t : "" + t).replace(Bm, `
`).replace(Fm, "");
}
function vi(t, e, n) {
  if (e = Pu(e), Pu(t) !== e && n) throw Error(C(425));
}
function nl() {
}
var co = null, fo = null;
function ho(t, e) {
  return t === "textarea" || t === "noscript" || typeof e.children == "string" || typeof e.children == "number" || typeof e.dangerouslySetInnerHTML == "object" && e.dangerouslySetInnerHTML !== null && e.dangerouslySetInnerHTML.__html != null;
}
var po = typeof setTimeout == "function" ? setTimeout : void 0, Lm = typeof clearTimeout == "function" ? clearTimeout : void 0, zu = typeof Promise == "function" ? Promise : void 0, Um = typeof queueMicrotask == "function" ? queueMicrotask : typeof zu < "u" ? function(t) {
  return zu.resolve(null).then(t).catch(Vm);
} : po;
function Vm(t) {
  setTimeout(function() {
    throw t;
  });
}
function gs(t, e) {
  var n = e, r = 0;
  do {
    var i = n.nextSibling;
    if (t.removeChild(n), i && i.nodeType === 8) if (n = i.data, n === "/$") {
      if (r === 0) {
        t.removeChild(i), Mr(e);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = i;
  } while (n);
  Mr(e);
}
function Tt(t) {
  for (; t != null; t = t.nextSibling) {
    var e = t.nodeType;
    if (e === 1 || e === 3) break;
    if (e === 8) {
      if (e = t.data, e === "$" || e === "$!" || e === "$?") break;
      if (e === "/$") return null;
    }
  }
  return t;
}
function ju(t) {
  t = t.previousSibling;
  for (var e = 0; t; ) {
    if (t.nodeType === 8) {
      var n = t.data;
      if (n === "$" || n === "$!" || n === "$?") {
        if (e === 0) return t;
        e--;
      } else n === "/$" && e++;
    }
    t = t.previousSibling;
  }
  return null;
}
var Xn = Math.random().toString(36).slice(2), Xe = "__reactFiber$" + Xn, jr = "__reactProps$" + Xn, ct = "__reactContainer$" + Xn, go = "__reactEvents$" + Xn, Wm = "__reactListeners$" + Xn, $m = "__reactHandles$" + Xn;
function Xt(t) {
  var e = t[Xe];
  if (e) return e;
  for (var n = t.parentNode; n; ) {
    if (e = n[ct] || n[Xe]) {
      if (n = e.alternate, e.child !== null || n !== null && n.child !== null) for (t = ju(t); t !== null; ) {
        if (n = t[Xe]) return n;
        t = ju(t);
      }
      return e;
    }
    t = n, n = t.parentNode;
  }
  return null;
}
function Xr(t) {
  return t = t[Xe] || t[ct], !t || t.tag !== 5 && t.tag !== 6 && t.tag !== 13 && t.tag !== 3 ? null : t;
}
function kn(t) {
  if (t.tag === 5 || t.tag === 6) return t.stateNode;
  throw Error(C(33));
}
function zl(t) {
  return t[jr] || null;
}
var mo = [], Dn = -1;
function Ft(t) {
  return { current: t };
}
function V(t) {
  0 > Dn || (t.current = mo[Dn], mo[Dn] = null, Dn--);
}
function L(t, e) {
  Dn++, mo[Dn] = t.current, t.current = e;
}
var jt = {}, pe = Ft(jt), Se = Ft(!1), ln = jt;
function Un(t, e) {
  var n = t.type.contextTypes;
  if (!n) return jt;
  var r = t.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === e) return r.__reactInternalMemoizedMaskedChildContext;
  var i = {}, l;
  for (l in n) i[l] = e[l];
  return r && (t = t.stateNode, t.__reactInternalMemoizedUnmaskedChildContext = e, t.__reactInternalMemoizedMaskedChildContext = i), i;
}
function Ce(t) {
  return t = t.childContextTypes, t != null;
}
function rl() {
  V(Se), V(pe);
}
function Hu(t, e, n) {
  if (pe.current !== jt) throw Error(C(168));
  L(pe, e), L(Se, n);
}
function kf(t, e, n) {
  var r = t.stateNode;
  if (e = e.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var i in r) if (!(i in e)) throw Error(C(108, Tg(t) || "Unknown", i));
  return q({}, n, r);
}
function il(t) {
  return t = (t = t.stateNode) && t.__reactInternalMemoizedMergedChildContext || jt, ln = pe.current, L(pe, t), L(Se, Se.current), !0;
}
function Bu(t, e, n) {
  var r = t.stateNode;
  if (!r) throw Error(C(169));
  n ? (t = kf(t, e, ln), r.__reactInternalMemoizedMergedChildContext = t, V(Se), V(pe), L(pe, t)) : V(Se), L(Se, n);
}
var it = null, jl = !1, ms = !1;
function Df(t) {
  it === null ? it = [t] : it.push(t);
}
function Qm(t) {
  jl = !0, Df(t);
}
function Lt() {
  if (!ms && it !== null) {
    ms = !0;
    var t = 0, e = F;
    try {
      var n = it;
      for (F = 1; t < n.length; t++) {
        var r = n[t];
        do
          r = r(!0);
        while (r !== null);
      }
      it = null, jl = !1;
    } catch (i) {
      throw it !== null && (it = it.slice(t + 1)), qd(ia, Lt), i;
    } finally {
      F = e, ms = !1;
    }
  }
  return null;
}
var Rn = [], xn = 0, ll = null, sl = 0, Me = [], Ie = 0, sn = null, st = 1, ot = "";
function Gt(t, e) {
  Rn[xn++] = sl, Rn[xn++] = ll, ll = t, sl = e;
}
function Rf(t, e, n) {
  Me[Ie++] = st, Me[Ie++] = ot, Me[Ie++] = sn, sn = t;
  var r = st;
  t = ot;
  var i = 32 - Qe(r) - 1;
  r &= ~(1 << i), n += 1;
  var l = 32 - Qe(e) + i;
  if (30 < l) {
    var s = i - i % 5;
    l = (r & (1 << s) - 1).toString(32), r >>= s, i -= s, st = 1 << 32 - Qe(e) + i | n << i | r, ot = l + t;
  } else st = 1 << l | n << i | r, ot = t;
}
function ha(t) {
  t.return !== null && (Gt(t, 1), Rf(t, 1, 0));
}
function pa(t) {
  for (; t === ll; ) ll = Rn[--xn], Rn[xn] = null, sl = Rn[--xn], Rn[xn] = null;
  for (; t === sn; ) sn = Me[--Ie], Me[Ie] = null, ot = Me[--Ie], Me[Ie] = null, st = Me[--Ie], Me[Ie] = null;
}
var Re = null, De = null, $ = !1, $e = null;
function xf(t, e) {
  var n = Oe(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = e, n.return = t, e = t.deletions, e === null ? (t.deletions = [n], t.flags |= 16) : e.push(n);
}
function Fu(t, e) {
  switch (t.tag) {
    case 5:
      var n = t.type;
      return e = e.nodeType !== 1 || n.toLowerCase() !== e.nodeName.toLowerCase() ? null : e, e !== null ? (t.stateNode = e, Re = t, De = Tt(e.firstChild), !0) : !1;
    case 6:
      return e = t.pendingProps === "" || e.nodeType !== 3 ? null : e, e !== null ? (t.stateNode = e, Re = t, De = null, !0) : !1;
    case 13:
      return e = e.nodeType !== 8 ? null : e, e !== null ? (n = sn !== null ? { id: st, overflow: ot } : null, t.memoizedState = { dehydrated: e, treeContext: n, retryLane: 1073741824 }, n = Oe(18, null, null, 0), n.stateNode = e, n.return = t, t.child = n, Re = t, De = null, !0) : !1;
    default:
      return !1;
  }
}
function vo(t) {
  return (t.mode & 1) !== 0 && (t.flags & 128) === 0;
}
function yo(t) {
  if ($) {
    var e = De;
    if (e) {
      var n = e;
      if (!Fu(t, e)) {
        if (vo(t)) throw Error(C(418));
        e = Tt(n.nextSibling);
        var r = Re;
        e && Fu(t, e) ? xf(r, n) : (t.flags = t.flags & -4097 | 2, $ = !1, Re = t);
      }
    } else {
      if (vo(t)) throw Error(C(418));
      t.flags = t.flags & -4097 | 2, $ = !1, Re = t;
    }
  }
}
function Lu(t) {
  for (t = t.return; t !== null && t.tag !== 5 && t.tag !== 3 && t.tag !== 13; ) t = t.return;
  Re = t;
}
function yi(t) {
  if (t !== Re) return !1;
  if (!$) return Lu(t), $ = !0, !1;
  var e;
  if ((e = t.tag !== 3) && !(e = t.tag !== 5) && (e = t.type, e = e !== "head" && e !== "body" && !ho(t.type, t.memoizedProps)), e && (e = De)) {
    if (vo(t)) throw Tf(), Error(C(418));
    for (; e; ) xf(t, e), e = Tt(e.nextSibling);
  }
  if (Lu(t), t.tag === 13) {
    if (t = t.memoizedState, t = t !== null ? t.dehydrated : null, !t) throw Error(C(317));
    e: {
      for (t = t.nextSibling, e = 0; t; ) {
        if (t.nodeType === 8) {
          var n = t.data;
          if (n === "/$") {
            if (e === 0) {
              De = Tt(t.nextSibling);
              break e;
            }
            e--;
          } else n !== "$" && n !== "$!" && n !== "$?" || e++;
        }
        t = t.nextSibling;
      }
      De = null;
    }
  } else De = Re ? Tt(t.stateNode.nextSibling) : null;
  return !0;
}
function Tf() {
  for (var t = De; t; ) t = Tt(t.nextSibling);
}
function Vn() {
  De = Re = null, $ = !1;
}
function ga(t) {
  $e === null ? $e = [t] : $e.push(t);
}
var Gm = gt.ReactCurrentBatchConfig;
function sr(t, e, n) {
  if (t = n.ref, t !== null && typeof t != "function" && typeof t != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(C(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(C(147, t));
      var i = r, l = "" + t;
      return e !== null && e.ref !== null && typeof e.ref == "function" && e.ref._stringRef === l ? e.ref : (e = function(s) {
        var o = i.refs;
        s === null ? delete o[l] : o[l] = s;
      }, e._stringRef = l, e);
    }
    if (typeof t != "string") throw Error(C(284));
    if (!n._owner) throw Error(C(290, t));
  }
  return t;
}
function Ei(t, e) {
  throw t = Object.prototype.toString.call(e), Error(C(31, t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t));
}
function Uu(t) {
  var e = t._init;
  return e(t._payload);
}
function bf(t) {
  function e(p, g) {
    if (t) {
      var v = p.deletions;
      v === null ? (p.deletions = [g], p.flags |= 16) : v.push(g);
    }
  }
  function n(p, g) {
    if (!t) return null;
    for (; g !== null; ) e(p, g), g = g.sibling;
    return null;
  }
  function r(p, g) {
    for (p = /* @__PURE__ */ new Map(); g !== null; ) g.key !== null ? p.set(g.key, g) : p.set(g.index, g), g = g.sibling;
    return p;
  }
  function i(p, g) {
    return p = It(p, g), p.index = 0, p.sibling = null, p;
  }
  function l(p, g, v) {
    return p.index = v, t ? (v = p.alternate, v !== null ? (v = v.index, v < g ? (p.flags |= 2, g) : v) : (p.flags |= 2, g)) : (p.flags |= 1048576, g);
  }
  function s(p) {
    return t && p.alternate === null && (p.flags |= 2), p;
  }
  function o(p, g, v, A) {
    return g === null || g.tag !== 6 ? (g = Cs(v, p.mode, A), g.return = p, g) : (g = i(g, v), g.return = p, g);
  }
  function a(p, g, v, A) {
    var D = v.type;
    return D === An ? c(p, g, v.props.children, A, v.key) : g !== null && (g.elementType === D || typeof D == "object" && D !== null && D.$$typeof === vt && Uu(D) === g.type) ? (A = i(g, v.props), A.ref = sr(p, g, v), A.return = p, A) : (A = Ui(v.type, v.key, v.props, null, p.mode, A), A.ref = sr(p, g, v), A.return = p, A);
  }
  function u(p, g, v, A) {
    return g === null || g.tag !== 4 || g.stateNode.containerInfo !== v.containerInfo || g.stateNode.implementation !== v.implementation ? (g = _s(v, p.mode, A), g.return = p, g) : (g = i(g, v.children || []), g.return = p, g);
  }
  function c(p, g, v, A, D) {
    return g === null || g.tag !== 7 ? (g = rn(v, p.mode, A, D), g.return = p, g) : (g = i(g, v), g.return = p, g);
  }
  function d(p, g, v) {
    if (typeof g == "string" && g !== "" || typeof g == "number") return g = Cs("" + g, p.mode, v), g.return = p, g;
    if (typeof g == "object" && g !== null) {
      switch (g.$$typeof) {
        case ai:
          return v = Ui(g.type, g.key, g.props, null, p.mode, v), v.ref = sr(p, null, g), v.return = p, v;
        case wn:
          return g = _s(g, p.mode, v), g.return = p, g;
        case vt:
          var A = g._init;
          return d(p, A(g._payload), v);
      }
      if (dr(g) || tr(g)) return g = rn(g, p.mode, v, null), g.return = p, g;
      Ei(p, g);
    }
    return null;
  }
  function f(p, g, v, A) {
    var D = g !== null ? g.key : null;
    if (typeof v == "string" && v !== "" || typeof v == "number") return D !== null ? null : o(p, g, "" + v, A);
    if (typeof v == "object" && v !== null) {
      switch (v.$$typeof) {
        case ai:
          return v.key === D ? a(p, g, v, A) : null;
        case wn:
          return v.key === D ? u(p, g, v, A) : null;
        case vt:
          return D = v._init, f(
            p,
            g,
            D(v._payload),
            A
          );
      }
      if (dr(v) || tr(v)) return D !== null ? null : c(p, g, v, A, null);
      Ei(p, v);
    }
    return null;
  }
  function h(p, g, v, A, D) {
    if (typeof A == "string" && A !== "" || typeof A == "number") return p = p.get(v) || null, o(g, p, "" + A, D);
    if (typeof A == "object" && A !== null) {
      switch (A.$$typeof) {
        case ai:
          return p = p.get(A.key === null ? v : A.key) || null, a(g, p, A, D);
        case wn:
          return p = p.get(A.key === null ? v : A.key) || null, u(g, p, A, D);
        case vt:
          var R = A._init;
          return h(p, g, v, R(A._payload), D);
      }
      if (dr(A) || tr(A)) return p = p.get(v) || null, c(g, p, A, D, null);
      Ei(g, A);
    }
    return null;
  }
  function m(p, g, v, A) {
    for (var D = null, R = null, x = g, k = g = 0, H = null; x !== null && k < v.length; k++) {
      x.index > k ? (H = x, x = null) : H = x.sibling;
      var P = f(p, x, v[k], A);
      if (P === null) {
        x === null && (x = H);
        break;
      }
      t && x && P.alternate === null && e(p, x), g = l(P, g, k), R === null ? D = P : R.sibling = P, R = P, x = H;
    }
    if (k === v.length) return n(p, x), $ && Gt(p, k), D;
    if (x === null) {
      for (; k < v.length; k++) x = d(p, v[k], A), x !== null && (g = l(x, g, k), R === null ? D = x : R.sibling = x, R = x);
      return $ && Gt(p, k), D;
    }
    for (x = r(p, x); k < v.length; k++) H = h(x, p, k, v[k], A), H !== null && (t && H.alternate !== null && x.delete(H.key === null ? k : H.key), g = l(H, g, k), R === null ? D = H : R.sibling = H, R = H);
    return t && x.forEach(function(Le) {
      return e(p, Le);
    }), $ && Gt(p, k), D;
  }
  function E(p, g, v, A) {
    var D = tr(v);
    if (typeof D != "function") throw Error(C(150));
    if (v = D.call(v), v == null) throw Error(C(151));
    for (var R = D = null, x = g, k = g = 0, H = null, P = v.next(); x !== null && !P.done; k++, P = v.next()) {
      x.index > k ? (H = x, x = null) : H = x.sibling;
      var Le = f(p, x, P.value, A);
      if (Le === null) {
        x === null && (x = H);
        break;
      }
      t && x && Le.alternate === null && e(p, x), g = l(Le, g, k), R === null ? D = Le : R.sibling = Le, R = Le, x = H;
    }
    if (P.done) return n(
      p,
      x
    ), $ && Gt(p, k), D;
    if (x === null) {
      for (; !P.done; k++, P = v.next()) P = d(p, P.value, A), P !== null && (g = l(P, g, k), R === null ? D = P : R.sibling = P, R = P);
      return $ && Gt(p, k), D;
    }
    for (x = r(p, x); !P.done; k++, P = v.next()) P = h(x, p, k, P.value, A), P !== null && (t && P.alternate !== null && x.delete(P.key === null ? k : P.key), g = l(P, g, k), R === null ? D = P : R.sibling = P, R = P);
    return t && x.forEach(function(Jn) {
      return e(p, Jn);
    }), $ && Gt(p, k), D;
  }
  function S(p, g, v, A) {
    if (typeof v == "object" && v !== null && v.type === An && v.key === null && (v = v.props.children), typeof v == "object" && v !== null) {
      switch (v.$$typeof) {
        case ai:
          e: {
            for (var D = v.key, R = g; R !== null; ) {
              if (R.key === D) {
                if (D = v.type, D === An) {
                  if (R.tag === 7) {
                    n(p, R.sibling), g = i(R, v.props.children), g.return = p, p = g;
                    break e;
                  }
                } else if (R.elementType === D || typeof D == "object" && D !== null && D.$$typeof === vt && Uu(D) === R.type) {
                  n(p, R.sibling), g = i(R, v.props), g.ref = sr(p, R, v), g.return = p, p = g;
                  break e;
                }
                n(p, R);
                break;
              } else e(p, R);
              R = R.sibling;
            }
            v.type === An ? (g = rn(v.props.children, p.mode, A, v.key), g.return = p, p = g) : (A = Ui(v.type, v.key, v.props, null, p.mode, A), A.ref = sr(p, g, v), A.return = p, p = A);
          }
          return s(p);
        case wn:
          e: {
            for (R = v.key; g !== null; ) {
              if (g.key === R) if (g.tag === 4 && g.stateNode.containerInfo === v.containerInfo && g.stateNode.implementation === v.implementation) {
                n(p, g.sibling), g = i(g, v.children || []), g.return = p, p = g;
                break e;
              } else {
                n(p, g);
                break;
              }
              else e(p, g);
              g = g.sibling;
            }
            g = _s(v, p.mode, A), g.return = p, p = g;
          }
          return s(p);
        case vt:
          return R = v._init, S(p, g, R(v._payload), A);
      }
      if (dr(v)) return m(p, g, v, A);
      if (tr(v)) return E(p, g, v, A);
      Ei(p, v);
    }
    return typeof v == "string" && v !== "" || typeof v == "number" ? (v = "" + v, g !== null && g.tag === 6 ? (n(p, g.sibling), g = i(g, v), g.return = p, p = g) : (n(p, g), g = Cs(v, p.mode, A), g.return = p, p = g), s(p)) : n(p, g);
  }
  return S;
}
var Wn = bf(!0), Nf = bf(!1), ol = Ft(null), al = null, Tn = null, ma = null;
function va() {
  ma = Tn = al = null;
}
function ya(t) {
  var e = ol.current;
  V(ol), t._currentValue = e;
}
function Eo(t, e, n) {
  for (; t !== null; ) {
    var r = t.alternate;
    if ((t.childLanes & e) !== e ? (t.childLanes |= e, r !== null && (r.childLanes |= e)) : r !== null && (r.childLanes & e) !== e && (r.childLanes |= e), t === n) break;
    t = t.return;
  }
}
function zn(t, e) {
  al = t, ma = Tn = null, t = t.dependencies, t !== null && t.firstContext !== null && (t.lanes & e && (we = !0), t.firstContext = null);
}
function je(t) {
  var e = t._currentValue;
  if (ma !== t) if (t = { context: t, memoizedValue: e, next: null }, Tn === null) {
    if (al === null) throw Error(C(308));
    Tn = t, al.dependencies = { lanes: 0, firstContext: t };
  } else Tn = Tn.next = t;
  return e;
}
var Jt = null;
function Ea(t) {
  Jt === null ? Jt = [t] : Jt.push(t);
}
function Mf(t, e, n, r) {
  var i = e.interleaved;
  return i === null ? (n.next = n, Ea(e)) : (n.next = i.next, i.next = n), e.interleaved = n, dt(t, r);
}
function dt(t, e) {
  t.lanes |= e;
  var n = t.alternate;
  for (n !== null && (n.lanes |= e), n = t, t = t.return; t !== null; ) t.childLanes |= e, n = t.alternate, n !== null && (n.childLanes |= e), n = t, t = t.return;
  return n.tag === 3 ? n.stateNode : null;
}
var yt = !1;
function wa(t) {
  t.updateQueue = { baseState: t.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function If(t, e) {
  t = t.updateQueue, e.updateQueue === t && (e.updateQueue = { baseState: t.baseState, firstBaseUpdate: t.firstBaseUpdate, lastBaseUpdate: t.lastBaseUpdate, shared: t.shared, effects: t.effects });
}
function at(t, e) {
  return { eventTime: t, lane: e, tag: 0, payload: null, callback: null, next: null };
}
function bt(t, e, n) {
  var r = t.updateQueue;
  if (r === null) return null;
  if (r = r.shared, j & 2) {
    var i = r.pending;
    return i === null ? e.next = e : (e.next = i.next, i.next = e), r.pending = e, dt(t, n);
  }
  return i = r.interleaved, i === null ? (e.next = e, Ea(r)) : (e.next = i.next, i.next = e), r.interleaved = e, dt(t, n);
}
function zi(t, e, n) {
  if (e = e.updateQueue, e !== null && (e = e.shared, (n & 4194240) !== 0)) {
    var r = e.lanes;
    r &= t.pendingLanes, n |= r, e.lanes = n, la(t, n);
  }
}
function Vu(t, e) {
  var n = t.updateQueue, r = t.alternate;
  if (r !== null && (r = r.updateQueue, n === r)) {
    var i = null, l = null;
    if (n = n.firstBaseUpdate, n !== null) {
      do {
        var s = { eventTime: n.eventTime, lane: n.lane, tag: n.tag, payload: n.payload, callback: n.callback, next: null };
        l === null ? i = l = s : l = l.next = s, n = n.next;
      } while (n !== null);
      l === null ? i = l = e : l = l.next = e;
    } else i = l = e;
    n = { baseState: r.baseState, firstBaseUpdate: i, lastBaseUpdate: l, shared: r.shared, effects: r.effects }, t.updateQueue = n;
    return;
  }
  t = n.lastBaseUpdate, t === null ? n.firstBaseUpdate = e : t.next = e, n.lastBaseUpdate = e;
}
function ul(t, e, n, r) {
  var i = t.updateQueue;
  yt = !1;
  var l = i.firstBaseUpdate, s = i.lastBaseUpdate, o = i.shared.pending;
  if (o !== null) {
    i.shared.pending = null;
    var a = o, u = a.next;
    a.next = null, s === null ? l = u : s.next = u, s = a;
    var c = t.alternate;
    c !== null && (c = c.updateQueue, o = c.lastBaseUpdate, o !== s && (o === null ? c.firstBaseUpdate = u : o.next = u, c.lastBaseUpdate = a));
  }
  if (l !== null) {
    var d = i.baseState;
    s = 0, c = u = a = null, o = l;
    do {
      var f = o.lane, h = o.eventTime;
      if ((r & f) === f) {
        c !== null && (c = c.next = {
          eventTime: h,
          lane: 0,
          tag: o.tag,
          payload: o.payload,
          callback: o.callback,
          next: null
        });
        e: {
          var m = t, E = o;
          switch (f = e, h = n, E.tag) {
            case 1:
              if (m = E.payload, typeof m == "function") {
                d = m.call(h, d, f);
                break e;
              }
              d = m;
              break e;
            case 3:
              m.flags = m.flags & -65537 | 128;
            case 0:
              if (m = E.payload, f = typeof m == "function" ? m.call(h, d, f) : m, f == null) break e;
              d = q({}, d, f);
              break e;
            case 2:
              yt = !0;
          }
        }
        o.callback !== null && o.lane !== 0 && (t.flags |= 64, f = i.effects, f === null ? i.effects = [o] : f.push(o));
      } else h = { eventTime: h, lane: f, tag: o.tag, payload: o.payload, callback: o.callback, next: null }, c === null ? (u = c = h, a = d) : c = c.next = h, s |= f;
      if (o = o.next, o === null) {
        if (o = i.shared.pending, o === null) break;
        f = o, o = f.next, f.next = null, i.lastBaseUpdate = f, i.shared.pending = null;
      }
    } while (!0);
    if (c === null && (a = d), i.baseState = a, i.firstBaseUpdate = u, i.lastBaseUpdate = c, e = i.shared.interleaved, e !== null) {
      i = e;
      do
        s |= i.lane, i = i.next;
      while (i !== e);
    } else l === null && (i.shared.lanes = 0);
    an |= s, t.lanes = s, t.memoizedState = d;
  }
}
function Wu(t, e, n) {
  if (t = e.effects, e.effects = null, t !== null) for (e = 0; e < t.length; e++) {
    var r = t[e], i = r.callback;
    if (i !== null) {
      if (r.callback = null, r = n, typeof i != "function") throw Error(C(191, i));
      i.call(r);
    }
  }
}
var Jr = {}, et = Ft(Jr), Hr = Ft(Jr), Br = Ft(Jr);
function en(t) {
  if (t === Jr) throw Error(C(174));
  return t;
}
function Aa(t, e) {
  switch (L(Br, e), L(Hr, t), L(et, Jr), t = e.nodeType, t) {
    case 9:
    case 11:
      e = (e = e.documentElement) ? e.namespaceURI : Xs(null, "");
      break;
    default:
      t = t === 8 ? e.parentNode : e, e = t.namespaceURI || null, t = t.tagName, e = Xs(e, t);
  }
  V(et), L(et, e);
}
function $n() {
  V(et), V(Hr), V(Br);
}
function Of(t) {
  en(Br.current);
  var e = en(et.current), n = Xs(e, t.type);
  e !== n && (L(Hr, t), L(et, n));
}
function Sa(t) {
  Hr.current === t && (V(et), V(Hr));
}
var Y = Ft(0);
function cl(t) {
  for (var e = t; e !== null; ) {
    if (e.tag === 13) {
      var n = e.memoizedState;
      if (n !== null && (n = n.dehydrated, n === null || n.data === "$?" || n.data === "$!")) return e;
    } else if (e.tag === 19 && e.memoizedProps.revealOrder !== void 0) {
      if (e.flags & 128) return e;
    } else if (e.child !== null) {
      e.child.return = e, e = e.child;
      continue;
    }
    if (e === t) break;
    for (; e.sibling === null; ) {
      if (e.return === null || e.return === t) return null;
      e = e.return;
    }
    e.sibling.return = e.return, e = e.sibling;
  }
  return null;
}
var vs = [];
function Ca() {
  for (var t = 0; t < vs.length; t++) vs[t]._workInProgressVersionPrimary = null;
  vs.length = 0;
}
var ji = gt.ReactCurrentDispatcher, ys = gt.ReactCurrentBatchConfig, on = 0, Z = null, re = null, se = null, dl = !1, Er = !1, Fr = 0, Ym = 0;
function de() {
  throw Error(C(321));
}
function _a(t, e) {
  if (e === null) return !1;
  for (var n = 0; n < e.length && n < t.length; n++) if (!Ye(t[n], e[n])) return !1;
  return !0;
}
function ka(t, e, n, r, i, l) {
  if (on = l, Z = e, e.memoizedState = null, e.updateQueue = null, e.lanes = 0, ji.current = t === null || t.memoizedState === null ? Xm : Jm, t = n(r, i), Er) {
    l = 0;
    do {
      if (Er = !1, Fr = 0, 25 <= l) throw Error(C(301));
      l += 1, se = re = null, e.updateQueue = null, ji.current = ev, t = n(r, i);
    } while (Er);
  }
  if (ji.current = fl, e = re !== null && re.next !== null, on = 0, se = re = Z = null, dl = !1, e) throw Error(C(300));
  return t;
}
function Da() {
  var t = Fr !== 0;
  return Fr = 0, t;
}
function qe() {
  var t = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return se === null ? Z.memoizedState = se = t : se = se.next = t, se;
}
function He() {
  if (re === null) {
    var t = Z.alternate;
    t = t !== null ? t.memoizedState : null;
  } else t = re.next;
  var e = se === null ? Z.memoizedState : se.next;
  if (e !== null) se = e, re = t;
  else {
    if (t === null) throw Error(C(310));
    re = t, t = { memoizedState: re.memoizedState, baseState: re.baseState, baseQueue: re.baseQueue, queue: re.queue, next: null }, se === null ? Z.memoizedState = se = t : se = se.next = t;
  }
  return se;
}
function Lr(t, e) {
  return typeof e == "function" ? e(t) : e;
}
function Es(t) {
  var e = He(), n = e.queue;
  if (n === null) throw Error(C(311));
  n.lastRenderedReducer = t;
  var r = re, i = r.baseQueue, l = n.pending;
  if (l !== null) {
    if (i !== null) {
      var s = i.next;
      i.next = l.next, l.next = s;
    }
    r.baseQueue = i = l, n.pending = null;
  }
  if (i !== null) {
    l = i.next, r = r.baseState;
    var o = s = null, a = null, u = l;
    do {
      var c = u.lane;
      if ((on & c) === c) a !== null && (a = a.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : t(r, u.action);
      else {
        var d = {
          lane: c,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        a === null ? (o = a = d, s = r) : a = a.next = d, Z.lanes |= c, an |= c;
      }
      u = u.next;
    } while (u !== null && u !== l);
    a === null ? s = r : a.next = o, Ye(r, e.memoizedState) || (we = !0), e.memoizedState = r, e.baseState = s, e.baseQueue = a, n.lastRenderedState = r;
  }
  if (t = n.interleaved, t !== null) {
    i = t;
    do
      l = i.lane, Z.lanes |= l, an |= l, i = i.next;
    while (i !== t);
  } else i === null && (n.lanes = 0);
  return [e.memoizedState, n.dispatch];
}
function ws(t) {
  var e = He(), n = e.queue;
  if (n === null) throw Error(C(311));
  n.lastRenderedReducer = t;
  var r = n.dispatch, i = n.pending, l = e.memoizedState;
  if (i !== null) {
    n.pending = null;
    var s = i = i.next;
    do
      l = t(l, s.action), s = s.next;
    while (s !== i);
    Ye(l, e.memoizedState) || (we = !0), e.memoizedState = l, e.baseQueue === null && (e.baseState = l), n.lastRenderedState = l;
  }
  return [l, r];
}
function Pf() {
}
function zf(t, e) {
  var n = Z, r = He(), i = e(), l = !Ye(r.memoizedState, i);
  if (l && (r.memoizedState = i, we = !0), r = r.queue, Ra(Bf.bind(null, n, r, t), [t]), r.getSnapshot !== e || l || se !== null && se.memoizedState.tag & 1) {
    if (n.flags |= 2048, Ur(9, Hf.bind(null, n, r, i, e), void 0, null), oe === null) throw Error(C(349));
    on & 30 || jf(n, e, i);
  }
  return i;
}
function jf(t, e, n) {
  t.flags |= 16384, t = { getSnapshot: e, value: n }, e = Z.updateQueue, e === null ? (e = { lastEffect: null, stores: null }, Z.updateQueue = e, e.stores = [t]) : (n = e.stores, n === null ? e.stores = [t] : n.push(t));
}
function Hf(t, e, n, r) {
  e.value = n, e.getSnapshot = r, Ff(e) && Lf(t);
}
function Bf(t, e, n) {
  return n(function() {
    Ff(e) && Lf(t);
  });
}
function Ff(t) {
  var e = t.getSnapshot;
  t = t.value;
  try {
    var n = e();
    return !Ye(t, n);
  } catch {
    return !0;
  }
}
function Lf(t) {
  var e = dt(t, 1);
  e !== null && Ge(e, t, 1, -1);
}
function $u(t) {
  var e = qe();
  return typeof t == "function" && (t = t()), e.memoizedState = e.baseState = t, t = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: Lr, lastRenderedState: t }, e.queue = t, t = t.dispatch = Km.bind(null, Z, t), [e.memoizedState, t];
}
function Ur(t, e, n, r) {
  return t = { tag: t, create: e, destroy: n, deps: r, next: null }, e = Z.updateQueue, e === null ? (e = { lastEffect: null, stores: null }, Z.updateQueue = e, e.lastEffect = t.next = t) : (n = e.lastEffect, n === null ? e.lastEffect = t.next = t : (r = n.next, n.next = t, t.next = r, e.lastEffect = t)), t;
}
function Uf() {
  return He().memoizedState;
}
function Hi(t, e, n, r) {
  var i = qe();
  Z.flags |= t, i.memoizedState = Ur(1 | e, n, void 0, r === void 0 ? null : r);
}
function Hl(t, e, n, r) {
  var i = He();
  r = r === void 0 ? null : r;
  var l = void 0;
  if (re !== null) {
    var s = re.memoizedState;
    if (l = s.destroy, r !== null && _a(r, s.deps)) {
      i.memoizedState = Ur(e, n, l, r);
      return;
    }
  }
  Z.flags |= t, i.memoizedState = Ur(1 | e, n, l, r);
}
function Qu(t, e) {
  return Hi(8390656, 8, t, e);
}
function Ra(t, e) {
  return Hl(2048, 8, t, e);
}
function Vf(t, e) {
  return Hl(4, 2, t, e);
}
function Wf(t, e) {
  return Hl(4, 4, t, e);
}
function $f(t, e) {
  if (typeof e == "function") return t = t(), e(t), function() {
    e(null);
  };
  if (e != null) return t = t(), e.current = t, function() {
    e.current = null;
  };
}
function Qf(t, e, n) {
  return n = n != null ? n.concat([t]) : null, Hl(4, 4, $f.bind(null, e, t), n);
}
function xa() {
}
function Gf(t, e) {
  var n = He();
  e = e === void 0 ? null : e;
  var r = n.memoizedState;
  return r !== null && e !== null && _a(e, r[1]) ? r[0] : (n.memoizedState = [t, e], t);
}
function Yf(t, e) {
  var n = He();
  e = e === void 0 ? null : e;
  var r = n.memoizedState;
  return r !== null && e !== null && _a(e, r[1]) ? r[0] : (t = t(), n.memoizedState = [t, e], t);
}
function Zf(t, e, n) {
  return on & 21 ? (Ye(n, e) || (n = Jd(), Z.lanes |= n, an |= n, t.baseState = !0), e) : (t.baseState && (t.baseState = !1, we = !0), t.memoizedState = n);
}
function Zm(t, e) {
  var n = F;
  F = n !== 0 && 4 > n ? n : 4, t(!0);
  var r = ys.transition;
  ys.transition = {};
  try {
    t(!1), e();
  } finally {
    F = n, ys.transition = r;
  }
}
function qf() {
  return He().memoizedState;
}
function qm(t, e, n) {
  var r = Mt(t);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Kf(t)) Xf(e, n);
  else if (n = Mf(t, e, n, r), n !== null) {
    var i = me();
    Ge(n, t, r, i), Jf(n, e, r);
  }
}
function Km(t, e, n) {
  var r = Mt(t), i = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Kf(t)) Xf(e, i);
  else {
    var l = t.alternate;
    if (t.lanes === 0 && (l === null || l.lanes === 0) && (l = e.lastRenderedReducer, l !== null)) try {
      var s = e.lastRenderedState, o = l(s, n);
      if (i.hasEagerState = !0, i.eagerState = o, Ye(o, s)) {
        var a = e.interleaved;
        a === null ? (i.next = i, Ea(e)) : (i.next = a.next, a.next = i), e.interleaved = i;
        return;
      }
    } catch {
    } finally {
    }
    n = Mf(t, e, i, r), n !== null && (i = me(), Ge(n, t, r, i), Jf(n, e, r));
  }
}
function Kf(t) {
  var e = t.alternate;
  return t === Z || e !== null && e === Z;
}
function Xf(t, e) {
  Er = dl = !0;
  var n = t.pending;
  n === null ? e.next = e : (e.next = n.next, n.next = e), t.pending = e;
}
function Jf(t, e, n) {
  if (n & 4194240) {
    var r = e.lanes;
    r &= t.pendingLanes, n |= r, e.lanes = n, la(t, n);
  }
}
var fl = { readContext: je, useCallback: de, useContext: de, useEffect: de, useImperativeHandle: de, useInsertionEffect: de, useLayoutEffect: de, useMemo: de, useReducer: de, useRef: de, useState: de, useDebugValue: de, useDeferredValue: de, useTransition: de, useMutableSource: de, useSyncExternalStore: de, useId: de, unstable_isNewReconciler: !1 }, Xm = { readContext: je, useCallback: function(t, e) {
  return qe().memoizedState = [t, e === void 0 ? null : e], t;
}, useContext: je, useEffect: Qu, useImperativeHandle: function(t, e, n) {
  return n = n != null ? n.concat([t]) : null, Hi(
    4194308,
    4,
    $f.bind(null, e, t),
    n
  );
}, useLayoutEffect: function(t, e) {
  return Hi(4194308, 4, t, e);
}, useInsertionEffect: function(t, e) {
  return Hi(4, 2, t, e);
}, useMemo: function(t, e) {
  var n = qe();
  return e = e === void 0 ? null : e, t = t(), n.memoizedState = [t, e], t;
}, useReducer: function(t, e, n) {
  var r = qe();
  return e = n !== void 0 ? n(e) : e, r.memoizedState = r.baseState = e, t = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: t, lastRenderedState: e }, r.queue = t, t = t.dispatch = qm.bind(null, Z, t), [r.memoizedState, t];
}, useRef: function(t) {
  var e = qe();
  return t = { current: t }, e.memoizedState = t;
}, useState: $u, useDebugValue: xa, useDeferredValue: function(t) {
  return qe().memoizedState = t;
}, useTransition: function() {
  var t = $u(!1), e = t[0];
  return t = Zm.bind(null, t[1]), qe().memoizedState = t, [e, t];
}, useMutableSource: function() {
}, useSyncExternalStore: function(t, e, n) {
  var r = Z, i = qe();
  if ($) {
    if (n === void 0) throw Error(C(407));
    n = n();
  } else {
    if (n = e(), oe === null) throw Error(C(349));
    on & 30 || jf(r, e, n);
  }
  i.memoizedState = n;
  var l = { value: n, getSnapshot: e };
  return i.queue = l, Qu(Bf.bind(
    null,
    r,
    l,
    t
  ), [t]), r.flags |= 2048, Ur(9, Hf.bind(null, r, l, n, e), void 0, null), n;
}, useId: function() {
  var t = qe(), e = oe.identifierPrefix;
  if ($) {
    var n = ot, r = st;
    n = (r & ~(1 << 32 - Qe(r) - 1)).toString(32) + n, e = ":" + e + "R" + n, n = Fr++, 0 < n && (e += "H" + n.toString(32)), e += ":";
  } else n = Ym++, e = ":" + e + "r" + n.toString(32) + ":";
  return t.memoizedState = e;
}, unstable_isNewReconciler: !1 }, Jm = {
  readContext: je,
  useCallback: Gf,
  useContext: je,
  useEffect: Ra,
  useImperativeHandle: Qf,
  useInsertionEffect: Vf,
  useLayoutEffect: Wf,
  useMemo: Yf,
  useReducer: Es,
  useRef: Uf,
  useState: function() {
    return Es(Lr);
  },
  useDebugValue: xa,
  useDeferredValue: function(t) {
    var e = He();
    return Zf(e, re.memoizedState, t);
  },
  useTransition: function() {
    var t = Es(Lr)[0], e = He().memoizedState;
    return [t, e];
  },
  useMutableSource: Pf,
  useSyncExternalStore: zf,
  useId: qf,
  unstable_isNewReconciler: !1
}, ev = { readContext: je, useCallback: Gf, useContext: je, useEffect: Ra, useImperativeHandle: Qf, useInsertionEffect: Vf, useLayoutEffect: Wf, useMemo: Yf, useReducer: ws, useRef: Uf, useState: function() {
  return ws(Lr);
}, useDebugValue: xa, useDeferredValue: function(t) {
  var e = He();
  return re === null ? e.memoizedState = t : Zf(e, re.memoizedState, t);
}, useTransition: function() {
  var t = ws(Lr)[0], e = He().memoizedState;
  return [t, e];
}, useMutableSource: Pf, useSyncExternalStore: zf, useId: qf, unstable_isNewReconciler: !1 };
function Ve(t, e) {
  if (t && t.defaultProps) {
    e = q({}, e), t = t.defaultProps;
    for (var n in t) e[n] === void 0 && (e[n] = t[n]);
    return e;
  }
  return e;
}
function wo(t, e, n, r) {
  e = t.memoizedState, n = n(r, e), n = n == null ? e : q({}, e, n), t.memoizedState = n, t.lanes === 0 && (t.updateQueue.baseState = n);
}
var Bl = { isMounted: function(t) {
  return (t = t._reactInternals) ? hn(t) === t : !1;
}, enqueueSetState: function(t, e, n) {
  t = t._reactInternals;
  var r = me(), i = Mt(t), l = at(r, i);
  l.payload = e, n != null && (l.callback = n), e = bt(t, l, i), e !== null && (Ge(e, t, i, r), zi(e, t, i));
}, enqueueReplaceState: function(t, e, n) {
  t = t._reactInternals;
  var r = me(), i = Mt(t), l = at(r, i);
  l.tag = 1, l.payload = e, n != null && (l.callback = n), e = bt(t, l, i), e !== null && (Ge(e, t, i, r), zi(e, t, i));
}, enqueueForceUpdate: function(t, e) {
  t = t._reactInternals;
  var n = me(), r = Mt(t), i = at(n, r);
  i.tag = 2, e != null && (i.callback = e), e = bt(t, i, r), e !== null && (Ge(e, t, r, n), zi(e, t, r));
} };
function Gu(t, e, n, r, i, l, s) {
  return t = t.stateNode, typeof t.shouldComponentUpdate == "function" ? t.shouldComponentUpdate(r, l, s) : e.prototype && e.prototype.isPureReactComponent ? !Or(n, r) || !Or(i, l) : !0;
}
function eh(t, e, n) {
  var r = !1, i = jt, l = e.contextType;
  return typeof l == "object" && l !== null ? l = je(l) : (i = Ce(e) ? ln : pe.current, r = e.contextTypes, l = (r = r != null) ? Un(t, i) : jt), e = new e(n, l), t.memoizedState = e.state !== null && e.state !== void 0 ? e.state : null, e.updater = Bl, t.stateNode = e, e._reactInternals = t, r && (t = t.stateNode, t.__reactInternalMemoizedUnmaskedChildContext = i, t.__reactInternalMemoizedMaskedChildContext = l), e;
}
function Yu(t, e, n, r) {
  t = e.state, typeof e.componentWillReceiveProps == "function" && e.componentWillReceiveProps(n, r), typeof e.UNSAFE_componentWillReceiveProps == "function" && e.UNSAFE_componentWillReceiveProps(n, r), e.state !== t && Bl.enqueueReplaceState(e, e.state, null);
}
function Ao(t, e, n, r) {
  var i = t.stateNode;
  i.props = n, i.state = t.memoizedState, i.refs = {}, wa(t);
  var l = e.contextType;
  typeof l == "object" && l !== null ? i.context = je(l) : (l = Ce(e) ? ln : pe.current, i.context = Un(t, l)), i.state = t.memoizedState, l = e.getDerivedStateFromProps, typeof l == "function" && (wo(t, e, l, n), i.state = t.memoizedState), typeof e.getDerivedStateFromProps == "function" || typeof i.getSnapshotBeforeUpdate == "function" || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (e = i.state, typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount(), e !== i.state && Bl.enqueueReplaceState(i, i.state, null), ul(t, n, i, r), i.state = t.memoizedState), typeof i.componentDidMount == "function" && (t.flags |= 4194308);
}
function Qn(t, e) {
  try {
    var n = "", r = e;
    do
      n += xg(r), r = r.return;
    while (r);
    var i = n;
  } catch (l) {
    i = `
Error generating stack: ` + l.message + `
` + l.stack;
  }
  return { value: t, source: e, stack: i, digest: null };
}
function As(t, e, n) {
  return { value: t, source: null, stack: n ?? null, digest: e ?? null };
}
function So(t, e) {
  try {
    console.error(e.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var tv = typeof WeakMap == "function" ? WeakMap : Map;
function th(t, e, n) {
  n = at(-1, n), n.tag = 3, n.payload = { element: null };
  var r = e.value;
  return n.callback = function() {
    pl || (pl = !0, Mo = r), So(t, e);
  }, n;
}
function nh(t, e, n) {
  n = at(-1, n), n.tag = 3;
  var r = t.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var i = e.value;
    n.payload = function() {
      return r(i);
    }, n.callback = function() {
      So(t, e);
    };
  }
  var l = t.stateNode;
  return l !== null && typeof l.componentDidCatch == "function" && (n.callback = function() {
    So(t, e), typeof r != "function" && (Nt === null ? Nt = /* @__PURE__ */ new Set([this]) : Nt.add(this));
    var s = e.stack;
    this.componentDidCatch(e.value, { componentStack: s !== null ? s : "" });
  }), n;
}
function Zu(t, e, n) {
  var r = t.pingCache;
  if (r === null) {
    r = t.pingCache = new tv();
    var i = /* @__PURE__ */ new Set();
    r.set(e, i);
  } else i = r.get(e), i === void 0 && (i = /* @__PURE__ */ new Set(), r.set(e, i));
  i.has(n) || (i.add(n), t = gv.bind(null, t, e, n), e.then(t, t));
}
function qu(t) {
  do {
    var e;
    if ((e = t.tag === 13) && (e = t.memoizedState, e = e !== null ? e.dehydrated !== null : !0), e) return t;
    t = t.return;
  } while (t !== null);
  return null;
}
function Ku(t, e, n, r, i) {
  return t.mode & 1 ? (t.flags |= 65536, t.lanes = i, t) : (t === e ? t.flags |= 65536 : (t.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (e = at(-1, 1), e.tag = 2, bt(n, e, 1))), n.lanes |= 1), t);
}
var nv = gt.ReactCurrentOwner, we = !1;
function ge(t, e, n, r) {
  e.child = t === null ? Nf(e, null, n, r) : Wn(e, t.child, n, r);
}
function Xu(t, e, n, r, i) {
  n = n.render;
  var l = e.ref;
  return zn(e, i), r = ka(t, e, n, r, l, i), n = Da(), t !== null && !we ? (e.updateQueue = t.updateQueue, e.flags &= -2053, t.lanes &= ~i, ft(t, e, i)) : ($ && n && ha(e), e.flags |= 1, ge(t, e, r, i), e.child);
}
function Ju(t, e, n, r, i) {
  if (t === null) {
    var l = n.type;
    return typeof l == "function" && !za(l) && l.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (e.tag = 15, e.type = l, rh(t, e, l, r, i)) : (t = Ui(n.type, null, r, e, e.mode, i), t.ref = e.ref, t.return = e, e.child = t);
  }
  if (l = t.child, !(t.lanes & i)) {
    var s = l.memoizedProps;
    if (n = n.compare, n = n !== null ? n : Or, n(s, r) && t.ref === e.ref) return ft(t, e, i);
  }
  return e.flags |= 1, t = It(l, r), t.ref = e.ref, t.return = e, e.child = t;
}
function rh(t, e, n, r, i) {
  if (t !== null) {
    var l = t.memoizedProps;
    if (Or(l, r) && t.ref === e.ref) if (we = !1, e.pendingProps = r = l, (t.lanes & i) !== 0) t.flags & 131072 && (we = !0);
    else return e.lanes = t.lanes, ft(t, e, i);
  }
  return Co(t, e, n, r, i);
}
function ih(t, e, n) {
  var r = e.pendingProps, i = r.children, l = t !== null ? t.memoizedState : null;
  if (r.mode === "hidden") if (!(e.mode & 1)) e.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, L(Nn, ke), ke |= n;
  else {
    if (!(n & 1073741824)) return t = l !== null ? l.baseLanes | n : n, e.lanes = e.childLanes = 1073741824, e.memoizedState = { baseLanes: t, cachePool: null, transitions: null }, e.updateQueue = null, L(Nn, ke), ke |= t, null;
    e.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = l !== null ? l.baseLanes : n, L(Nn, ke), ke |= r;
  }
  else l !== null ? (r = l.baseLanes | n, e.memoizedState = null) : r = n, L(Nn, ke), ke |= r;
  return ge(t, e, i, n), e.child;
}
function lh(t, e) {
  var n = e.ref;
  (t === null && n !== null || t !== null && t.ref !== n) && (e.flags |= 512, e.flags |= 2097152);
}
function Co(t, e, n, r, i) {
  var l = Ce(n) ? ln : pe.current;
  return l = Un(e, l), zn(e, i), n = ka(t, e, n, r, l, i), r = Da(), t !== null && !we ? (e.updateQueue = t.updateQueue, e.flags &= -2053, t.lanes &= ~i, ft(t, e, i)) : ($ && r && ha(e), e.flags |= 1, ge(t, e, n, i), e.child);
}
function ec(t, e, n, r, i) {
  if (Ce(n)) {
    var l = !0;
    il(e);
  } else l = !1;
  if (zn(e, i), e.stateNode === null) Bi(t, e), eh(e, n, r), Ao(e, n, r, i), r = !0;
  else if (t === null) {
    var s = e.stateNode, o = e.memoizedProps;
    s.props = o;
    var a = s.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = je(u) : (u = Ce(n) ? ln : pe.current, u = Un(e, u));
    var c = n.getDerivedStateFromProps, d = typeof c == "function" || typeof s.getSnapshotBeforeUpdate == "function";
    d || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== r || a !== u) && Yu(e, s, r, u), yt = !1;
    var f = e.memoizedState;
    s.state = f, ul(e, r, s, i), a = e.memoizedState, o !== r || f !== a || Se.current || yt ? (typeof c == "function" && (wo(e, n, c, r), a = e.memoizedState), (o = yt || Gu(e, n, o, r, f, a, u)) ? (d || typeof s.UNSAFE_componentWillMount != "function" && typeof s.componentWillMount != "function" || (typeof s.componentWillMount == "function" && s.componentWillMount(), typeof s.UNSAFE_componentWillMount == "function" && s.UNSAFE_componentWillMount()), typeof s.componentDidMount == "function" && (e.flags |= 4194308)) : (typeof s.componentDidMount == "function" && (e.flags |= 4194308), e.memoizedProps = r, e.memoizedState = a), s.props = r, s.state = a, s.context = u, r = o) : (typeof s.componentDidMount == "function" && (e.flags |= 4194308), r = !1);
  } else {
    s = e.stateNode, If(t, e), o = e.memoizedProps, u = e.type === e.elementType ? o : Ve(e.type, o), s.props = u, d = e.pendingProps, f = s.context, a = n.contextType, typeof a == "object" && a !== null ? a = je(a) : (a = Ce(n) ? ln : pe.current, a = Un(e, a));
    var h = n.getDerivedStateFromProps;
    (c = typeof h == "function" || typeof s.getSnapshotBeforeUpdate == "function") || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== d || f !== a) && Yu(e, s, r, a), yt = !1, f = e.memoizedState, s.state = f, ul(e, r, s, i);
    var m = e.memoizedState;
    o !== d || f !== m || Se.current || yt ? (typeof h == "function" && (wo(e, n, h, r), m = e.memoizedState), (u = yt || Gu(e, n, u, r, f, m, a) || !1) ? (c || typeof s.UNSAFE_componentWillUpdate != "function" && typeof s.componentWillUpdate != "function" || (typeof s.componentWillUpdate == "function" && s.componentWillUpdate(r, m, a), typeof s.UNSAFE_componentWillUpdate == "function" && s.UNSAFE_componentWillUpdate(r, m, a)), typeof s.componentDidUpdate == "function" && (e.flags |= 4), typeof s.getSnapshotBeforeUpdate == "function" && (e.flags |= 1024)) : (typeof s.componentDidUpdate != "function" || o === t.memoizedProps && f === t.memoizedState || (e.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === t.memoizedProps && f === t.memoizedState || (e.flags |= 1024), e.memoizedProps = r, e.memoizedState = m), s.props = r, s.state = m, s.context = a, r = u) : (typeof s.componentDidUpdate != "function" || o === t.memoizedProps && f === t.memoizedState || (e.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === t.memoizedProps && f === t.memoizedState || (e.flags |= 1024), r = !1);
  }
  return _o(t, e, n, r, l, i);
}
function _o(t, e, n, r, i, l) {
  lh(t, e);
  var s = (e.flags & 128) !== 0;
  if (!r && !s) return i && Bu(e, n, !1), ft(t, e, l);
  r = e.stateNode, nv.current = e;
  var o = s && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return e.flags |= 1, t !== null && s ? (e.child = Wn(e, t.child, null, l), e.child = Wn(e, null, o, l)) : ge(t, e, o, l), e.memoizedState = r.state, i && Bu(e, n, !0), e.child;
}
function sh(t) {
  var e = t.stateNode;
  e.pendingContext ? Hu(t, e.pendingContext, e.pendingContext !== e.context) : e.context && Hu(t, e.context, !1), Aa(t, e.containerInfo);
}
function tc(t, e, n, r, i) {
  return Vn(), ga(i), e.flags |= 256, ge(t, e, n, r), e.child;
}
var ko = { dehydrated: null, treeContext: null, retryLane: 0 };
function Do(t) {
  return { baseLanes: t, cachePool: null, transitions: null };
}
function oh(t, e, n) {
  var r = e.pendingProps, i = Y.current, l = !1, s = (e.flags & 128) !== 0, o;
  if ((o = s) || (o = t !== null && t.memoizedState === null ? !1 : (i & 2) !== 0), o ? (l = !0, e.flags &= -129) : (t === null || t.memoizedState !== null) && (i |= 1), L(Y, i & 1), t === null)
    return yo(e), t = e.memoizedState, t !== null && (t = t.dehydrated, t !== null) ? (e.mode & 1 ? t.data === "$!" ? e.lanes = 8 : e.lanes = 1073741824 : e.lanes = 1, null) : (s = r.children, t = r.fallback, l ? (r = e.mode, l = e.child, s = { mode: "hidden", children: s }, !(r & 1) && l !== null ? (l.childLanes = 0, l.pendingProps = s) : l = Ul(s, r, 0, null), t = rn(t, r, n, null), l.return = e, t.return = e, l.sibling = t, e.child = l, e.child.memoizedState = Do(n), e.memoizedState = ko, t) : Ta(e, s));
  if (i = t.memoizedState, i !== null && (o = i.dehydrated, o !== null)) return rv(t, e, s, r, o, i, n);
  if (l) {
    l = r.fallback, s = e.mode, i = t.child, o = i.sibling;
    var a = { mode: "hidden", children: r.children };
    return !(s & 1) && e.child !== i ? (r = e.child, r.childLanes = 0, r.pendingProps = a, e.deletions = null) : (r = It(i, a), r.subtreeFlags = i.subtreeFlags & 14680064), o !== null ? l = It(o, l) : (l = rn(l, s, n, null), l.flags |= 2), l.return = e, r.return = e, r.sibling = l, e.child = r, r = l, l = e.child, s = t.child.memoizedState, s = s === null ? Do(n) : { baseLanes: s.baseLanes | n, cachePool: null, transitions: s.transitions }, l.memoizedState = s, l.childLanes = t.childLanes & ~n, e.memoizedState = ko, r;
  }
  return l = t.child, t = l.sibling, r = It(l, { mode: "visible", children: r.children }), !(e.mode & 1) && (r.lanes = n), r.return = e, r.sibling = null, t !== null && (n = e.deletions, n === null ? (e.deletions = [t], e.flags |= 16) : n.push(t)), e.child = r, e.memoizedState = null, r;
}
function Ta(t, e) {
  return e = Ul({ mode: "visible", children: e }, t.mode, 0, null), e.return = t, t.child = e;
}
function wi(t, e, n, r) {
  return r !== null && ga(r), Wn(e, t.child, null, n), t = Ta(e, e.pendingProps.children), t.flags |= 2, e.memoizedState = null, t;
}
function rv(t, e, n, r, i, l, s) {
  if (n)
    return e.flags & 256 ? (e.flags &= -257, r = As(Error(C(422))), wi(t, e, s, r)) : e.memoizedState !== null ? (e.child = t.child, e.flags |= 128, null) : (l = r.fallback, i = e.mode, r = Ul({ mode: "visible", children: r.children }, i, 0, null), l = rn(l, i, s, null), l.flags |= 2, r.return = e, l.return = e, r.sibling = l, e.child = r, e.mode & 1 && Wn(e, t.child, null, s), e.child.memoizedState = Do(s), e.memoizedState = ko, l);
  if (!(e.mode & 1)) return wi(t, e, s, null);
  if (i.data === "$!") {
    if (r = i.nextSibling && i.nextSibling.dataset, r) var o = r.dgst;
    return r = o, l = Error(C(419)), r = As(l, r, void 0), wi(t, e, s, r);
  }
  if (o = (s & t.childLanes) !== 0, we || o) {
    if (r = oe, r !== null) {
      switch (s & -s) {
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
      i = i & (r.suspendedLanes | s) ? 0 : i, i !== 0 && i !== l.retryLane && (l.retryLane = i, dt(t, i), Ge(r, t, i, -1));
    }
    return Pa(), r = As(Error(C(421))), wi(t, e, s, r);
  }
  return i.data === "$?" ? (e.flags |= 128, e.child = t.child, e = mv.bind(null, t), i._reactRetry = e, null) : (t = l.treeContext, De = Tt(i.nextSibling), Re = e, $ = !0, $e = null, t !== null && (Me[Ie++] = st, Me[Ie++] = ot, Me[Ie++] = sn, st = t.id, ot = t.overflow, sn = e), e = Ta(e, r.children), e.flags |= 4096, e);
}
function nc(t, e, n) {
  t.lanes |= e;
  var r = t.alternate;
  r !== null && (r.lanes |= e), Eo(t.return, e, n);
}
function Ss(t, e, n, r, i) {
  var l = t.memoizedState;
  l === null ? t.memoizedState = { isBackwards: e, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: i } : (l.isBackwards = e, l.rendering = null, l.renderingStartTime = 0, l.last = r, l.tail = n, l.tailMode = i);
}
function ah(t, e, n) {
  var r = e.pendingProps, i = r.revealOrder, l = r.tail;
  if (ge(t, e, r.children, n), r = Y.current, r & 2) r = r & 1 | 2, e.flags |= 128;
  else {
    if (t !== null && t.flags & 128) e: for (t = e.child; t !== null; ) {
      if (t.tag === 13) t.memoizedState !== null && nc(t, n, e);
      else if (t.tag === 19) nc(t, n, e);
      else if (t.child !== null) {
        t.child.return = t, t = t.child;
        continue;
      }
      if (t === e) break e;
      for (; t.sibling === null; ) {
        if (t.return === null || t.return === e) break e;
        t = t.return;
      }
      t.sibling.return = t.return, t = t.sibling;
    }
    r &= 1;
  }
  if (L(Y, r), !(e.mode & 1)) e.memoizedState = null;
  else switch (i) {
    case "forwards":
      for (n = e.child, i = null; n !== null; ) t = n.alternate, t !== null && cl(t) === null && (i = n), n = n.sibling;
      n = i, n === null ? (i = e.child, e.child = null) : (i = n.sibling, n.sibling = null), Ss(e, !1, i, n, l);
      break;
    case "backwards":
      for (n = null, i = e.child, e.child = null; i !== null; ) {
        if (t = i.alternate, t !== null && cl(t) === null) {
          e.child = i;
          break;
        }
        t = i.sibling, i.sibling = n, n = i, i = t;
      }
      Ss(e, !0, n, null, l);
      break;
    case "together":
      Ss(e, !1, null, null, void 0);
      break;
    default:
      e.memoizedState = null;
  }
  return e.child;
}
function Bi(t, e) {
  !(e.mode & 1) && t !== null && (t.alternate = null, e.alternate = null, e.flags |= 2);
}
function ft(t, e, n) {
  if (t !== null && (e.dependencies = t.dependencies), an |= e.lanes, !(n & e.childLanes)) return null;
  if (t !== null && e.child !== t.child) throw Error(C(153));
  if (e.child !== null) {
    for (t = e.child, n = It(t, t.pendingProps), e.child = n, n.return = e; t.sibling !== null; ) t = t.sibling, n = n.sibling = It(t, t.pendingProps), n.return = e;
    n.sibling = null;
  }
  return e.child;
}
function iv(t, e, n) {
  switch (e.tag) {
    case 3:
      sh(e), Vn();
      break;
    case 5:
      Of(e);
      break;
    case 1:
      Ce(e.type) && il(e);
      break;
    case 4:
      Aa(e, e.stateNode.containerInfo);
      break;
    case 10:
      var r = e.type._context, i = e.memoizedProps.value;
      L(ol, r._currentValue), r._currentValue = i;
      break;
    case 13:
      if (r = e.memoizedState, r !== null)
        return r.dehydrated !== null ? (L(Y, Y.current & 1), e.flags |= 128, null) : n & e.child.childLanes ? oh(t, e, n) : (L(Y, Y.current & 1), t = ft(t, e, n), t !== null ? t.sibling : null);
      L(Y, Y.current & 1);
      break;
    case 19:
      if (r = (n & e.childLanes) !== 0, t.flags & 128) {
        if (r) return ah(t, e, n);
        e.flags |= 128;
      }
      if (i = e.memoizedState, i !== null && (i.rendering = null, i.tail = null, i.lastEffect = null), L(Y, Y.current), r) break;
      return null;
    case 22:
    case 23:
      return e.lanes = 0, ih(t, e, n);
  }
  return ft(t, e, n);
}
var uh, Ro, ch, dh;
uh = function(t, e) {
  for (var n = e.child; n !== null; ) {
    if (n.tag === 5 || n.tag === 6) t.appendChild(n.stateNode);
    else if (n.tag !== 4 && n.child !== null) {
      n.child.return = n, n = n.child;
      continue;
    }
    if (n === e) break;
    for (; n.sibling === null; ) {
      if (n.return === null || n.return === e) return;
      n = n.return;
    }
    n.sibling.return = n.return, n = n.sibling;
  }
};
Ro = function() {
};
ch = function(t, e, n, r) {
  var i = t.memoizedProps;
  if (i !== r) {
    t = e.stateNode, en(et.current);
    var l = null;
    switch (n) {
      case "input":
        i = Ys(t, i), r = Ys(t, r), l = [];
        break;
      case "select":
        i = q({}, i, { value: void 0 }), r = q({}, r, { value: void 0 }), l = [];
        break;
      case "textarea":
        i = Ks(t, i), r = Ks(t, r), l = [];
        break;
      default:
        typeof i.onClick != "function" && typeof r.onClick == "function" && (t.onclick = nl);
    }
    Js(n, r);
    var s;
    n = null;
    for (u in i) if (!r.hasOwnProperty(u) && i.hasOwnProperty(u) && i[u] != null) if (u === "style") {
      var o = i[u];
      for (s in o) o.hasOwnProperty(s) && (n || (n = {}), n[s] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Rr.hasOwnProperty(u) ? l || (l = []) : (l = l || []).push(u, null));
    for (u in r) {
      var a = r[u];
      if (o = i != null ? i[u] : void 0, r.hasOwnProperty(u) && a !== o && (a != null || o != null)) if (u === "style") if (o) {
        for (s in o) !o.hasOwnProperty(s) || a && a.hasOwnProperty(s) || (n || (n = {}), n[s] = "");
        for (s in a) a.hasOwnProperty(s) && o[s] !== a[s] && (n || (n = {}), n[s] = a[s]);
      } else n || (l || (l = []), l.push(
        u,
        n
      )), n = a;
      else u === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, o = o ? o.__html : void 0, a != null && o !== a && (l = l || []).push(u, a)) : u === "children" ? typeof a != "string" && typeof a != "number" || (l = l || []).push(u, "" + a) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Rr.hasOwnProperty(u) ? (a != null && u === "onScroll" && U("scroll", t), l || o === a || (l = [])) : (l = l || []).push(u, a));
    }
    n && (l = l || []).push("style", n);
    var u = l;
    (e.updateQueue = u) && (e.flags |= 4);
  }
};
dh = function(t, e, n, r) {
  n !== r && (e.flags |= 4);
};
function or(t, e) {
  if (!$) switch (t.tailMode) {
    case "hidden":
      e = t.tail;
      for (var n = null; e !== null; ) e.alternate !== null && (n = e), e = e.sibling;
      n === null ? t.tail = null : n.sibling = null;
      break;
    case "collapsed":
      n = t.tail;
      for (var r = null; n !== null; ) n.alternate !== null && (r = n), n = n.sibling;
      r === null ? e || t.tail === null ? t.tail = null : t.tail.sibling = null : r.sibling = null;
  }
}
function fe(t) {
  var e = t.alternate !== null && t.alternate.child === t.child, n = 0, r = 0;
  if (e) for (var i = t.child; i !== null; ) n |= i.lanes | i.childLanes, r |= i.subtreeFlags & 14680064, r |= i.flags & 14680064, i.return = t, i = i.sibling;
  else for (i = t.child; i !== null; ) n |= i.lanes | i.childLanes, r |= i.subtreeFlags, r |= i.flags, i.return = t, i = i.sibling;
  return t.subtreeFlags |= r, t.childLanes = n, e;
}
function lv(t, e, n) {
  var r = e.pendingProps;
  switch (pa(e), e.tag) {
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
      return fe(e), null;
    case 1:
      return Ce(e.type) && rl(), fe(e), null;
    case 3:
      return r = e.stateNode, $n(), V(Se), V(pe), Ca(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (t === null || t.child === null) && (yi(e) ? e.flags |= 4 : t === null || t.memoizedState.isDehydrated && !(e.flags & 256) || (e.flags |= 1024, $e !== null && (Po($e), $e = null))), Ro(t, e), fe(e), null;
    case 5:
      Sa(e);
      var i = en(Br.current);
      if (n = e.type, t !== null && e.stateNode != null) ch(t, e, n, r, i), t.ref !== e.ref && (e.flags |= 512, e.flags |= 2097152);
      else {
        if (!r) {
          if (e.stateNode === null) throw Error(C(166));
          return fe(e), null;
        }
        if (t = en(et.current), yi(e)) {
          r = e.stateNode, n = e.type;
          var l = e.memoizedProps;
          switch (r[Xe] = e, r[jr] = l, t = (e.mode & 1) !== 0, n) {
            case "dialog":
              U("cancel", r), U("close", r);
              break;
            case "iframe":
            case "object":
            case "embed":
              U("load", r);
              break;
            case "video":
            case "audio":
              for (i = 0; i < hr.length; i++) U(hr[i], r);
              break;
            case "source":
              U("error", r);
              break;
            case "img":
            case "image":
            case "link":
              U(
                "error",
                r
              ), U("load", r);
              break;
            case "details":
              U("toggle", r);
              break;
            case "input":
              du(r, l), U("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!l.multiple }, U("invalid", r);
              break;
            case "textarea":
              hu(r, l), U("invalid", r);
          }
          Js(n, l), i = null;
          for (var s in l) if (l.hasOwnProperty(s)) {
            var o = l[s];
            s === "children" ? typeof o == "string" ? r.textContent !== o && (l.suppressHydrationWarning !== !0 && vi(r.textContent, o, t), i = ["children", o]) : typeof o == "number" && r.textContent !== "" + o && (l.suppressHydrationWarning !== !0 && vi(
              r.textContent,
              o,
              t
            ), i = ["children", "" + o]) : Rr.hasOwnProperty(s) && o != null && s === "onScroll" && U("scroll", r);
          }
          switch (n) {
            case "input":
              ui(r), fu(r, l, !0);
              break;
            case "textarea":
              ui(r), pu(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof l.onClick == "function" && (r.onclick = nl);
          }
          r = i, e.updateQueue = r, r !== null && (e.flags |= 4);
        } else {
          s = i.nodeType === 9 ? i : i.ownerDocument, t === "http://www.w3.org/1999/xhtml" && (t = Hd(n)), t === "http://www.w3.org/1999/xhtml" ? n === "script" ? (t = s.createElement("div"), t.innerHTML = "<script><\/script>", t = t.removeChild(t.firstChild)) : typeof r.is == "string" ? t = s.createElement(n, { is: r.is }) : (t = s.createElement(n), n === "select" && (s = t, r.multiple ? s.multiple = !0 : r.size && (s.size = r.size))) : t = s.createElementNS(t, n), t[Xe] = e, t[jr] = r, uh(t, e, !1, !1), e.stateNode = t;
          e: {
            switch (s = eo(n, r), n) {
              case "dialog":
                U("cancel", t), U("close", t), i = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                U("load", t), i = r;
                break;
              case "video":
              case "audio":
                for (i = 0; i < hr.length; i++) U(hr[i], t);
                i = r;
                break;
              case "source":
                U("error", t), i = r;
                break;
              case "img":
              case "image":
              case "link":
                U(
                  "error",
                  t
                ), U("load", t), i = r;
                break;
              case "details":
                U("toggle", t), i = r;
                break;
              case "input":
                du(t, r), i = Ys(t, r), U("invalid", t);
                break;
              case "option":
                i = r;
                break;
              case "select":
                t._wrapperState = { wasMultiple: !!r.multiple }, i = q({}, r, { value: void 0 }), U("invalid", t);
                break;
              case "textarea":
                hu(t, r), i = Ks(t, r), U("invalid", t);
                break;
              default:
                i = r;
            }
            Js(n, i), o = i;
            for (l in o) if (o.hasOwnProperty(l)) {
              var a = o[l];
              l === "style" ? Ld(t, a) : l === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, a != null && Bd(t, a)) : l === "children" ? typeof a == "string" ? (n !== "textarea" || a !== "") && xr(t, a) : typeof a == "number" && xr(t, "" + a) : l !== "suppressContentEditableWarning" && l !== "suppressHydrationWarning" && l !== "autoFocus" && (Rr.hasOwnProperty(l) ? a != null && l === "onScroll" && U("scroll", t) : a != null && Jo(t, l, a, s));
            }
            switch (n) {
              case "input":
                ui(t), fu(t, r, !1);
                break;
              case "textarea":
                ui(t), pu(t);
                break;
              case "option":
                r.value != null && t.setAttribute("value", "" + zt(r.value));
                break;
              case "select":
                t.multiple = !!r.multiple, l = r.value, l != null ? Mn(t, !!r.multiple, l, !1) : r.defaultValue != null && Mn(
                  t,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof i.onClick == "function" && (t.onclick = nl);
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
          r && (e.flags |= 4);
        }
        e.ref !== null && (e.flags |= 512, e.flags |= 2097152);
      }
      return fe(e), null;
    case 6:
      if (t && e.stateNode != null) dh(t, e, t.memoizedProps, r);
      else {
        if (typeof r != "string" && e.stateNode === null) throw Error(C(166));
        if (n = en(Br.current), en(et.current), yi(e)) {
          if (r = e.stateNode, n = e.memoizedProps, r[Xe] = e, (l = r.nodeValue !== n) && (t = Re, t !== null)) switch (t.tag) {
            case 3:
              vi(r.nodeValue, n, (t.mode & 1) !== 0);
              break;
            case 5:
              t.memoizedProps.suppressHydrationWarning !== !0 && vi(r.nodeValue, n, (t.mode & 1) !== 0);
          }
          l && (e.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[Xe] = e, e.stateNode = r;
      }
      return fe(e), null;
    case 13:
      if (V(Y), r = e.memoizedState, t === null || t.memoizedState !== null && t.memoizedState.dehydrated !== null) {
        if ($ && De !== null && e.mode & 1 && !(e.flags & 128)) Tf(), Vn(), e.flags |= 98560, l = !1;
        else if (l = yi(e), r !== null && r.dehydrated !== null) {
          if (t === null) {
            if (!l) throw Error(C(318));
            if (l = e.memoizedState, l = l !== null ? l.dehydrated : null, !l) throw Error(C(317));
            l[Xe] = e;
          } else Vn(), !(e.flags & 128) && (e.memoizedState = null), e.flags |= 4;
          fe(e), l = !1;
        } else $e !== null && (Po($e), $e = null), l = !0;
        if (!l) return e.flags & 65536 ? e : null;
      }
      return e.flags & 128 ? (e.lanes = n, e) : (r = r !== null, r !== (t !== null && t.memoizedState !== null) && r && (e.child.flags |= 8192, e.mode & 1 && (t === null || Y.current & 1 ? ie === 0 && (ie = 3) : Pa())), e.updateQueue !== null && (e.flags |= 4), fe(e), null);
    case 4:
      return $n(), Ro(t, e), t === null && Pr(e.stateNode.containerInfo), fe(e), null;
    case 10:
      return ya(e.type._context), fe(e), null;
    case 17:
      return Ce(e.type) && rl(), fe(e), null;
    case 19:
      if (V(Y), l = e.memoizedState, l === null) return fe(e), null;
      if (r = (e.flags & 128) !== 0, s = l.rendering, s === null) if (r) or(l, !1);
      else {
        if (ie !== 0 || t !== null && t.flags & 128) for (t = e.child; t !== null; ) {
          if (s = cl(t), s !== null) {
            for (e.flags |= 128, or(l, !1), r = s.updateQueue, r !== null && (e.updateQueue = r, e.flags |= 4), e.subtreeFlags = 0, r = n, n = e.child; n !== null; ) l = n, t = r, l.flags &= 14680066, s = l.alternate, s === null ? (l.childLanes = 0, l.lanes = t, l.child = null, l.subtreeFlags = 0, l.memoizedProps = null, l.memoizedState = null, l.updateQueue = null, l.dependencies = null, l.stateNode = null) : (l.childLanes = s.childLanes, l.lanes = s.lanes, l.child = s.child, l.subtreeFlags = 0, l.deletions = null, l.memoizedProps = s.memoizedProps, l.memoizedState = s.memoizedState, l.updateQueue = s.updateQueue, l.type = s.type, t = s.dependencies, l.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }), n = n.sibling;
            return L(Y, Y.current & 1 | 2), e.child;
          }
          t = t.sibling;
        }
        l.tail !== null && J() > Gn && (e.flags |= 128, r = !0, or(l, !1), e.lanes = 4194304);
      }
      else {
        if (!r) if (t = cl(s), t !== null) {
          if (e.flags |= 128, r = !0, n = t.updateQueue, n !== null && (e.updateQueue = n, e.flags |= 4), or(l, !0), l.tail === null && l.tailMode === "hidden" && !s.alternate && !$) return fe(e), null;
        } else 2 * J() - l.renderingStartTime > Gn && n !== 1073741824 && (e.flags |= 128, r = !0, or(l, !1), e.lanes = 4194304);
        l.isBackwards ? (s.sibling = e.child, e.child = s) : (n = l.last, n !== null ? n.sibling = s : e.child = s, l.last = s);
      }
      return l.tail !== null ? (e = l.tail, l.rendering = e, l.tail = e.sibling, l.renderingStartTime = J(), e.sibling = null, n = Y.current, L(Y, r ? n & 1 | 2 : n & 1), e) : (fe(e), null);
    case 22:
    case 23:
      return Oa(), r = e.memoizedState !== null, t !== null && t.memoizedState !== null !== r && (e.flags |= 8192), r && e.mode & 1 ? ke & 1073741824 && (fe(e), e.subtreeFlags & 6 && (e.flags |= 8192)) : fe(e), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(C(156, e.tag));
}
function sv(t, e) {
  switch (pa(e), e.tag) {
    case 1:
      return Ce(e.type) && rl(), t = e.flags, t & 65536 ? (e.flags = t & -65537 | 128, e) : null;
    case 3:
      return $n(), V(Se), V(pe), Ca(), t = e.flags, t & 65536 && !(t & 128) ? (e.flags = t & -65537 | 128, e) : null;
    case 5:
      return Sa(e), null;
    case 13:
      if (V(Y), t = e.memoizedState, t !== null && t.dehydrated !== null) {
        if (e.alternate === null) throw Error(C(340));
        Vn();
      }
      return t = e.flags, t & 65536 ? (e.flags = t & -65537 | 128, e) : null;
    case 19:
      return V(Y), null;
    case 4:
      return $n(), null;
    case 10:
      return ya(e.type._context), null;
    case 22:
    case 23:
      return Oa(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var Ai = !1, he = !1, ov = typeof WeakSet == "function" ? WeakSet : Set, T = null;
function bn(t, e) {
  var n = t.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    K(t, e, r);
  }
  else n.current = null;
}
function xo(t, e, n) {
  try {
    n();
  } catch (r) {
    K(t, e, r);
  }
}
var rc = !1;
function av(t, e) {
  if (co = Ji, t = mf(), fa(t)) {
    if ("selectionStart" in t) var n = { start: t.selectionStart, end: t.selectionEnd };
    else e: {
      n = (n = t.ownerDocument) && n.defaultView || window;
      var r = n.getSelection && n.getSelection();
      if (r && r.rangeCount !== 0) {
        n = r.anchorNode;
        var i = r.anchorOffset, l = r.focusNode;
        r = r.focusOffset;
        try {
          n.nodeType, l.nodeType;
        } catch {
          n = null;
          break e;
        }
        var s = 0, o = -1, a = -1, u = 0, c = 0, d = t, f = null;
        t: for (; ; ) {
          for (var h; d !== n || i !== 0 && d.nodeType !== 3 || (o = s + i), d !== l || r !== 0 && d.nodeType !== 3 || (a = s + r), d.nodeType === 3 && (s += d.nodeValue.length), (h = d.firstChild) !== null; )
            f = d, d = h;
          for (; ; ) {
            if (d === t) break t;
            if (f === n && ++u === i && (o = s), f === l && ++c === r && (a = s), (h = d.nextSibling) !== null) break;
            d = f, f = d.parentNode;
          }
          d = h;
        }
        n = o === -1 || a === -1 ? null : { start: o, end: a };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (fo = { focusedElem: t, selectionRange: n }, Ji = !1, T = e; T !== null; ) if (e = T, t = e.child, (e.subtreeFlags & 1028) !== 0 && t !== null) t.return = e, T = t;
  else for (; T !== null; ) {
    e = T;
    try {
      var m = e.alternate;
      if (e.flags & 1024) switch (e.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (m !== null) {
            var E = m.memoizedProps, S = m.memoizedState, p = e.stateNode, g = p.getSnapshotBeforeUpdate(e.elementType === e.type ? E : Ve(e.type, E), S);
            p.__reactInternalSnapshotBeforeUpdate = g;
          }
          break;
        case 3:
          var v = e.stateNode.containerInfo;
          v.nodeType === 1 ? v.textContent = "" : v.nodeType === 9 && v.documentElement && v.removeChild(v.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(C(163));
      }
    } catch (A) {
      K(e, e.return, A);
    }
    if (t = e.sibling, t !== null) {
      t.return = e.return, T = t;
      break;
    }
    T = e.return;
  }
  return m = rc, rc = !1, m;
}
function wr(t, e, n) {
  var r = e.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var i = r = r.next;
    do {
      if ((i.tag & t) === t) {
        var l = i.destroy;
        i.destroy = void 0, l !== void 0 && xo(e, n, l);
      }
      i = i.next;
    } while (i !== r);
  }
}
function Fl(t, e) {
  if (e = e.updateQueue, e = e !== null ? e.lastEffect : null, e !== null) {
    var n = e = e.next;
    do {
      if ((n.tag & t) === t) {
        var r = n.create;
        n.destroy = r();
      }
      n = n.next;
    } while (n !== e);
  }
}
function To(t) {
  var e = t.ref;
  if (e !== null) {
    var n = t.stateNode;
    switch (t.tag) {
      case 5:
        t = n;
        break;
      default:
        t = n;
    }
    typeof e == "function" ? e(t) : e.current = t;
  }
}
function fh(t) {
  var e = t.alternate;
  e !== null && (t.alternate = null, fh(e)), t.child = null, t.deletions = null, t.sibling = null, t.tag === 5 && (e = t.stateNode, e !== null && (delete e[Xe], delete e[jr], delete e[go], delete e[Wm], delete e[$m])), t.stateNode = null, t.return = null, t.dependencies = null, t.memoizedProps = null, t.memoizedState = null, t.pendingProps = null, t.stateNode = null, t.updateQueue = null;
}
function hh(t) {
  return t.tag === 5 || t.tag === 3 || t.tag === 4;
}
function ic(t) {
  e: for (; ; ) {
    for (; t.sibling === null; ) {
      if (t.return === null || hh(t.return)) return null;
      t = t.return;
    }
    for (t.sibling.return = t.return, t = t.sibling; t.tag !== 5 && t.tag !== 6 && t.tag !== 18; ) {
      if (t.flags & 2 || t.child === null || t.tag === 4) continue e;
      t.child.return = t, t = t.child;
    }
    if (!(t.flags & 2)) return t.stateNode;
  }
}
function bo(t, e, n) {
  var r = t.tag;
  if (r === 5 || r === 6) t = t.stateNode, e ? n.nodeType === 8 ? n.parentNode.insertBefore(t, e) : n.insertBefore(t, e) : (n.nodeType === 8 ? (e = n.parentNode, e.insertBefore(t, n)) : (e = n, e.appendChild(t)), n = n._reactRootContainer, n != null || e.onclick !== null || (e.onclick = nl));
  else if (r !== 4 && (t = t.child, t !== null)) for (bo(t, e, n), t = t.sibling; t !== null; ) bo(t, e, n), t = t.sibling;
}
function No(t, e, n) {
  var r = t.tag;
  if (r === 5 || r === 6) t = t.stateNode, e ? n.insertBefore(t, e) : n.appendChild(t);
  else if (r !== 4 && (t = t.child, t !== null)) for (No(t, e, n), t = t.sibling; t !== null; ) No(t, e, n), t = t.sibling;
}
var ae = null, We = !1;
function mt(t, e, n) {
  for (n = n.child; n !== null; ) ph(t, e, n), n = n.sibling;
}
function ph(t, e, n) {
  if (Je && typeof Je.onCommitFiberUnmount == "function") try {
    Je.onCommitFiberUnmount(Ml, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      he || bn(n, e);
    case 6:
      var r = ae, i = We;
      ae = null, mt(t, e, n), ae = r, We = i, ae !== null && (We ? (t = ae, n = n.stateNode, t.nodeType === 8 ? t.parentNode.removeChild(n) : t.removeChild(n)) : ae.removeChild(n.stateNode));
      break;
    case 18:
      ae !== null && (We ? (t = ae, n = n.stateNode, t.nodeType === 8 ? gs(t.parentNode, n) : t.nodeType === 1 && gs(t, n), Mr(t)) : gs(ae, n.stateNode));
      break;
    case 4:
      r = ae, i = We, ae = n.stateNode.containerInfo, We = !0, mt(t, e, n), ae = r, We = i;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!he && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        i = r = r.next;
        do {
          var l = i, s = l.destroy;
          l = l.tag, s !== void 0 && (l & 2 || l & 4) && xo(n, e, s), i = i.next;
        } while (i !== r);
      }
      mt(t, e, n);
      break;
    case 1:
      if (!he && (bn(n, e), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (o) {
        K(n, e, o);
      }
      mt(t, e, n);
      break;
    case 21:
      mt(t, e, n);
      break;
    case 22:
      n.mode & 1 ? (he = (r = he) || n.memoizedState !== null, mt(t, e, n), he = r) : mt(t, e, n);
      break;
    default:
      mt(t, e, n);
  }
}
function lc(t) {
  var e = t.updateQueue;
  if (e !== null) {
    t.updateQueue = null;
    var n = t.stateNode;
    n === null && (n = t.stateNode = new ov()), e.forEach(function(r) {
      var i = vv.bind(null, t, r);
      n.has(r) || (n.add(r), r.then(i, i));
    });
  }
}
function Ue(t, e) {
  var n = e.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var i = n[r];
    try {
      var l = t, s = e, o = s;
      e: for (; o !== null; ) {
        switch (o.tag) {
          case 5:
            ae = o.stateNode, We = !1;
            break e;
          case 3:
            ae = o.stateNode.containerInfo, We = !0;
            break e;
          case 4:
            ae = o.stateNode.containerInfo, We = !0;
            break e;
        }
        o = o.return;
      }
      if (ae === null) throw Error(C(160));
      ph(l, s, i), ae = null, We = !1;
      var a = i.alternate;
      a !== null && (a.return = null), i.return = null;
    } catch (u) {
      K(i, e, u);
    }
  }
  if (e.subtreeFlags & 12854) for (e = e.child; e !== null; ) gh(e, t), e = e.sibling;
}
function gh(t, e) {
  var n = t.alternate, r = t.flags;
  switch (t.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Ue(e, t), Ze(t), r & 4) {
        try {
          wr(3, t, t.return), Fl(3, t);
        } catch (E) {
          K(t, t.return, E);
        }
        try {
          wr(5, t, t.return);
        } catch (E) {
          K(t, t.return, E);
        }
      }
      break;
    case 1:
      Ue(e, t), Ze(t), r & 512 && n !== null && bn(n, n.return);
      break;
    case 5:
      if (Ue(e, t), Ze(t), r & 512 && n !== null && bn(n, n.return), t.flags & 32) {
        var i = t.stateNode;
        try {
          xr(i, "");
        } catch (E) {
          K(t, t.return, E);
        }
      }
      if (r & 4 && (i = t.stateNode, i != null)) {
        var l = t.memoizedProps, s = n !== null ? n.memoizedProps : l, o = t.type, a = t.updateQueue;
        if (t.updateQueue = null, a !== null) try {
          o === "input" && l.type === "radio" && l.name != null && zd(i, l), eo(o, s);
          var u = eo(o, l);
          for (s = 0; s < a.length; s += 2) {
            var c = a[s], d = a[s + 1];
            c === "style" ? Ld(i, d) : c === "dangerouslySetInnerHTML" ? Bd(i, d) : c === "children" ? xr(i, d) : Jo(i, c, d, u);
          }
          switch (o) {
            case "input":
              Zs(i, l);
              break;
            case "textarea":
              jd(i, l);
              break;
            case "select":
              var f = i._wrapperState.wasMultiple;
              i._wrapperState.wasMultiple = !!l.multiple;
              var h = l.value;
              h != null ? Mn(i, !!l.multiple, h, !1) : f !== !!l.multiple && (l.defaultValue != null ? Mn(
                i,
                !!l.multiple,
                l.defaultValue,
                !0
              ) : Mn(i, !!l.multiple, l.multiple ? [] : "", !1));
          }
          i[jr] = l;
        } catch (E) {
          K(t, t.return, E);
        }
      }
      break;
    case 6:
      if (Ue(e, t), Ze(t), r & 4) {
        if (t.stateNode === null) throw Error(C(162));
        i = t.stateNode, l = t.memoizedProps;
        try {
          i.nodeValue = l;
        } catch (E) {
          K(t, t.return, E);
        }
      }
      break;
    case 3:
      if (Ue(e, t), Ze(t), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Mr(e.containerInfo);
      } catch (E) {
        K(t, t.return, E);
      }
      break;
    case 4:
      Ue(e, t), Ze(t);
      break;
    case 13:
      Ue(e, t), Ze(t), i = t.child, i.flags & 8192 && (l = i.memoizedState !== null, i.stateNode.isHidden = l, !l || i.alternate !== null && i.alternate.memoizedState !== null || (Ma = J())), r & 4 && lc(t);
      break;
    case 22:
      if (c = n !== null && n.memoizedState !== null, t.mode & 1 ? (he = (u = he) || c, Ue(e, t), he = u) : Ue(e, t), Ze(t), r & 8192) {
        if (u = t.memoizedState !== null, (t.stateNode.isHidden = u) && !c && t.mode & 1) for (T = t, c = t.child; c !== null; ) {
          for (d = T = c; T !== null; ) {
            switch (f = T, h = f.child, f.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                wr(4, f, f.return);
                break;
              case 1:
                bn(f, f.return);
                var m = f.stateNode;
                if (typeof m.componentWillUnmount == "function") {
                  r = f, n = f.return;
                  try {
                    e = r, m.props = e.memoizedProps, m.state = e.memoizedState, m.componentWillUnmount();
                  } catch (E) {
                    K(r, n, E);
                  }
                }
                break;
              case 5:
                bn(f, f.return);
                break;
              case 22:
                if (f.memoizedState !== null) {
                  oc(d);
                  continue;
                }
            }
            h !== null ? (h.return = f, T = h) : oc(d);
          }
          c = c.sibling;
        }
        e: for (c = null, d = t; ; ) {
          if (d.tag === 5) {
            if (c === null) {
              c = d;
              try {
                i = d.stateNode, u ? (l = i.style, typeof l.setProperty == "function" ? l.setProperty("display", "none", "important") : l.display = "none") : (o = d.stateNode, a = d.memoizedProps.style, s = a != null && a.hasOwnProperty("display") ? a.display : null, o.style.display = Fd("display", s));
              } catch (E) {
                K(t, t.return, E);
              }
            }
          } else if (d.tag === 6) {
            if (c === null) try {
              d.stateNode.nodeValue = u ? "" : d.memoizedProps;
            } catch (E) {
              K(t, t.return, E);
            }
          } else if ((d.tag !== 22 && d.tag !== 23 || d.memoizedState === null || d === t) && d.child !== null) {
            d.child.return = d, d = d.child;
            continue;
          }
          if (d === t) break e;
          for (; d.sibling === null; ) {
            if (d.return === null || d.return === t) break e;
            c === d && (c = null), d = d.return;
          }
          c === d && (c = null), d.sibling.return = d.return, d = d.sibling;
        }
      }
      break;
    case 19:
      Ue(e, t), Ze(t), r & 4 && lc(t);
      break;
    case 21:
      break;
    default:
      Ue(
        e,
        t
      ), Ze(t);
  }
}
function Ze(t) {
  var e = t.flags;
  if (e & 2) {
    try {
      e: {
        for (var n = t.return; n !== null; ) {
          if (hh(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(C(160));
      }
      switch (r.tag) {
        case 5:
          var i = r.stateNode;
          r.flags & 32 && (xr(i, ""), r.flags &= -33);
          var l = ic(t);
          No(t, l, i);
          break;
        case 3:
        case 4:
          var s = r.stateNode.containerInfo, o = ic(t);
          bo(t, o, s);
          break;
        default:
          throw Error(C(161));
      }
    } catch (a) {
      K(t, t.return, a);
    }
    t.flags &= -3;
  }
  e & 4096 && (t.flags &= -4097);
}
function uv(t, e, n) {
  T = t, mh(t);
}
function mh(t, e, n) {
  for (var r = (t.mode & 1) !== 0; T !== null; ) {
    var i = T, l = i.child;
    if (i.tag === 22 && r) {
      var s = i.memoizedState !== null || Ai;
      if (!s) {
        var o = i.alternate, a = o !== null && o.memoizedState !== null || he;
        o = Ai;
        var u = he;
        if (Ai = s, (he = a) && !u) for (T = i; T !== null; ) s = T, a = s.child, s.tag === 22 && s.memoizedState !== null ? ac(i) : a !== null ? (a.return = s, T = a) : ac(i);
        for (; l !== null; ) T = l, mh(l), l = l.sibling;
        T = i, Ai = o, he = u;
      }
      sc(t);
    } else i.subtreeFlags & 8772 && l !== null ? (l.return = i, T = l) : sc(t);
  }
}
function sc(t) {
  for (; T !== null; ) {
    var e = T;
    if (e.flags & 8772) {
      var n = e.alternate;
      try {
        if (e.flags & 8772) switch (e.tag) {
          case 0:
          case 11:
          case 15:
            he || Fl(5, e);
            break;
          case 1:
            var r = e.stateNode;
            if (e.flags & 4 && !he) if (n === null) r.componentDidMount();
            else {
              var i = e.elementType === e.type ? n.memoizedProps : Ve(e.type, n.memoizedProps);
              r.componentDidUpdate(i, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var l = e.updateQueue;
            l !== null && Wu(e, l, r);
            break;
          case 3:
            var s = e.updateQueue;
            if (s !== null) {
              if (n = null, e.child !== null) switch (e.child.tag) {
                case 5:
                  n = e.child.stateNode;
                  break;
                case 1:
                  n = e.child.stateNode;
              }
              Wu(e, s, n);
            }
            break;
          case 5:
            var o = e.stateNode;
            if (n === null && e.flags & 4) {
              n = o;
              var a = e.memoizedProps;
              switch (e.type) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  a.autoFocus && n.focus();
                  break;
                case "img":
                  a.src && (n.src = a.src);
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
            if (e.memoizedState === null) {
              var u = e.alternate;
              if (u !== null) {
                var c = u.memoizedState;
                if (c !== null) {
                  var d = c.dehydrated;
                  d !== null && Mr(d);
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
            throw Error(C(163));
        }
        he || e.flags & 512 && To(e);
      } catch (f) {
        K(e, e.return, f);
      }
    }
    if (e === t) {
      T = null;
      break;
    }
    if (n = e.sibling, n !== null) {
      n.return = e.return, T = n;
      break;
    }
    T = e.return;
  }
}
function oc(t) {
  for (; T !== null; ) {
    var e = T;
    if (e === t) {
      T = null;
      break;
    }
    var n = e.sibling;
    if (n !== null) {
      n.return = e.return, T = n;
      break;
    }
    T = e.return;
  }
}
function ac(t) {
  for (; T !== null; ) {
    var e = T;
    try {
      switch (e.tag) {
        case 0:
        case 11:
        case 15:
          var n = e.return;
          try {
            Fl(4, e);
          } catch (a) {
            K(e, n, a);
          }
          break;
        case 1:
          var r = e.stateNode;
          if (typeof r.componentDidMount == "function") {
            var i = e.return;
            try {
              r.componentDidMount();
            } catch (a) {
              K(e, i, a);
            }
          }
          var l = e.return;
          try {
            To(e);
          } catch (a) {
            K(e, l, a);
          }
          break;
        case 5:
          var s = e.return;
          try {
            To(e);
          } catch (a) {
            K(e, s, a);
          }
      }
    } catch (a) {
      K(e, e.return, a);
    }
    if (e === t) {
      T = null;
      break;
    }
    var o = e.sibling;
    if (o !== null) {
      o.return = e.return, T = o;
      break;
    }
    T = e.return;
  }
}
var cv = Math.ceil, hl = gt.ReactCurrentDispatcher, ba = gt.ReactCurrentOwner, ze = gt.ReactCurrentBatchConfig, j = 0, oe = null, ee = null, ue = 0, ke = 0, Nn = Ft(0), ie = 0, Vr = null, an = 0, Ll = 0, Na = 0, Ar = null, Ee = null, Ma = 0, Gn = 1 / 0, rt = null, pl = !1, Mo = null, Nt = null, Si = !1, St = null, gl = 0, Sr = 0, Io = null, Fi = -1, Li = 0;
function me() {
  return j & 6 ? J() : Fi !== -1 ? Fi : Fi = J();
}
function Mt(t) {
  return t.mode & 1 ? j & 2 && ue !== 0 ? ue & -ue : Gm.transition !== null ? (Li === 0 && (Li = Jd()), Li) : (t = F, t !== 0 || (t = window.event, t = t === void 0 ? 16 : of(t.type)), t) : 1;
}
function Ge(t, e, n, r) {
  if (50 < Sr) throw Sr = 0, Io = null, Error(C(185));
  qr(t, n, r), (!(j & 2) || t !== oe) && (t === oe && (!(j & 2) && (Ll |= n), ie === 4 && wt(t, ue)), _e(t, r), n === 1 && j === 0 && !(e.mode & 1) && (Gn = J() + 500, jl && Lt()));
}
function _e(t, e) {
  var n = t.callbackNode;
  Gg(t, e);
  var r = Xi(t, t === oe ? ue : 0);
  if (r === 0) n !== null && vu(n), t.callbackNode = null, t.callbackPriority = 0;
  else if (e = r & -r, t.callbackPriority !== e) {
    if (n != null && vu(n), e === 1) t.tag === 0 ? Qm(uc.bind(null, t)) : Df(uc.bind(null, t)), Um(function() {
      !(j & 6) && Lt();
    }), n = null;
    else {
      switch (ef(r)) {
        case 1:
          n = ia;
          break;
        case 4:
          n = Kd;
          break;
        case 16:
          n = Ki;
          break;
        case 536870912:
          n = Xd;
          break;
        default:
          n = Ki;
      }
      n = _h(n, vh.bind(null, t));
    }
    t.callbackPriority = e, t.callbackNode = n;
  }
}
function vh(t, e) {
  if (Fi = -1, Li = 0, j & 6) throw Error(C(327));
  var n = t.callbackNode;
  if (jn() && t.callbackNode !== n) return null;
  var r = Xi(t, t === oe ? ue : 0);
  if (r === 0) return null;
  if (r & 30 || r & t.expiredLanes || e) e = ml(t, r);
  else {
    e = r;
    var i = j;
    j |= 2;
    var l = Eh();
    (oe !== t || ue !== e) && (rt = null, Gn = J() + 500, nn(t, e));
    do
      try {
        hv();
        break;
      } catch (o) {
        yh(t, o);
      }
    while (!0);
    va(), hl.current = l, j = i, ee !== null ? e = 0 : (oe = null, ue = 0, e = ie);
  }
  if (e !== 0) {
    if (e === 2 && (i = lo(t), i !== 0 && (r = i, e = Oo(t, i))), e === 1) throw n = Vr, nn(t, 0), wt(t, r), _e(t, J()), n;
    if (e === 6) wt(t, r);
    else {
      if (i = t.current.alternate, !(r & 30) && !dv(i) && (e = ml(t, r), e === 2 && (l = lo(t), l !== 0 && (r = l, e = Oo(t, l))), e === 1)) throw n = Vr, nn(t, 0), wt(t, r), _e(t, J()), n;
      switch (t.finishedWork = i, t.finishedLanes = r, e) {
        case 0:
        case 1:
          throw Error(C(345));
        case 2:
          Yt(t, Ee, rt);
          break;
        case 3:
          if (wt(t, r), (r & 130023424) === r && (e = Ma + 500 - J(), 10 < e)) {
            if (Xi(t, 0) !== 0) break;
            if (i = t.suspendedLanes, (i & r) !== r) {
              me(), t.pingedLanes |= t.suspendedLanes & i;
              break;
            }
            t.timeoutHandle = po(Yt.bind(null, t, Ee, rt), e);
            break;
          }
          Yt(t, Ee, rt);
          break;
        case 4:
          if (wt(t, r), (r & 4194240) === r) break;
          for (e = t.eventTimes, i = -1; 0 < r; ) {
            var s = 31 - Qe(r);
            l = 1 << s, s = e[s], s > i && (i = s), r &= ~l;
          }
          if (r = i, r = J() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * cv(r / 1960)) - r, 10 < r) {
            t.timeoutHandle = po(Yt.bind(null, t, Ee, rt), r);
            break;
          }
          Yt(t, Ee, rt);
          break;
        case 5:
          Yt(t, Ee, rt);
          break;
        default:
          throw Error(C(329));
      }
    }
  }
  return _e(t, J()), t.callbackNode === n ? vh.bind(null, t) : null;
}
function Oo(t, e) {
  var n = Ar;
  return t.current.memoizedState.isDehydrated && (nn(t, e).flags |= 256), t = ml(t, e), t !== 2 && (e = Ee, Ee = n, e !== null && Po(e)), t;
}
function Po(t) {
  Ee === null ? Ee = t : Ee.push.apply(Ee, t);
}
function dv(t) {
  for (var e = t; ; ) {
    if (e.flags & 16384) {
      var n = e.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var i = n[r], l = i.getSnapshot;
        i = i.value;
        try {
          if (!Ye(l(), i)) return !1;
        } catch {
          return !1;
        }
      }
    }
    if (n = e.child, e.subtreeFlags & 16384 && n !== null) n.return = e, e = n;
    else {
      if (e === t) break;
      for (; e.sibling === null; ) {
        if (e.return === null || e.return === t) return !0;
        e = e.return;
      }
      e.sibling.return = e.return, e = e.sibling;
    }
  }
  return !0;
}
function wt(t, e) {
  for (e &= ~Na, e &= ~Ll, t.suspendedLanes |= e, t.pingedLanes &= ~e, t = t.expirationTimes; 0 < e; ) {
    var n = 31 - Qe(e), r = 1 << n;
    t[n] = -1, e &= ~r;
  }
}
function uc(t) {
  if (j & 6) throw Error(C(327));
  jn();
  var e = Xi(t, 0);
  if (!(e & 1)) return _e(t, J()), null;
  var n = ml(t, e);
  if (t.tag !== 0 && n === 2) {
    var r = lo(t);
    r !== 0 && (e = r, n = Oo(t, r));
  }
  if (n === 1) throw n = Vr, nn(t, 0), wt(t, e), _e(t, J()), n;
  if (n === 6) throw Error(C(345));
  return t.finishedWork = t.current.alternate, t.finishedLanes = e, Yt(t, Ee, rt), _e(t, J()), null;
}
function Ia(t, e) {
  var n = j;
  j |= 1;
  try {
    return t(e);
  } finally {
    j = n, j === 0 && (Gn = J() + 500, jl && Lt());
  }
}
function un(t) {
  St !== null && St.tag === 0 && !(j & 6) && jn();
  var e = j;
  j |= 1;
  var n = ze.transition, r = F;
  try {
    if (ze.transition = null, F = 1, t) return t();
  } finally {
    F = r, ze.transition = n, j = e, !(j & 6) && Lt();
  }
}
function Oa() {
  ke = Nn.current, V(Nn);
}
function nn(t, e) {
  t.finishedWork = null, t.finishedLanes = 0;
  var n = t.timeoutHandle;
  if (n !== -1 && (t.timeoutHandle = -1, Lm(n)), ee !== null) for (n = ee.return; n !== null; ) {
    var r = n;
    switch (pa(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && rl();
        break;
      case 3:
        $n(), V(Se), V(pe), Ca();
        break;
      case 5:
        Sa(r);
        break;
      case 4:
        $n();
        break;
      case 13:
        V(Y);
        break;
      case 19:
        V(Y);
        break;
      case 10:
        ya(r.type._context);
        break;
      case 22:
      case 23:
        Oa();
    }
    n = n.return;
  }
  if (oe = t, ee = t = It(t.current, null), ue = ke = e, ie = 0, Vr = null, Na = Ll = an = 0, Ee = Ar = null, Jt !== null) {
    for (e = 0; e < Jt.length; e++) if (n = Jt[e], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var i = r.next, l = n.pending;
      if (l !== null) {
        var s = l.next;
        l.next = i, r.next = s;
      }
      n.pending = r;
    }
    Jt = null;
  }
  return t;
}
function yh(t, e) {
  do {
    var n = ee;
    try {
      if (va(), ji.current = fl, dl) {
        for (var r = Z.memoizedState; r !== null; ) {
          var i = r.queue;
          i !== null && (i.pending = null), r = r.next;
        }
        dl = !1;
      }
      if (on = 0, se = re = Z = null, Er = !1, Fr = 0, ba.current = null, n === null || n.return === null) {
        ie = 1, Vr = e, ee = null;
        break;
      }
      e: {
        var l = t, s = n.return, o = n, a = e;
        if (e = ue, o.flags |= 32768, a !== null && typeof a == "object" && typeof a.then == "function") {
          var u = a, c = o, d = c.tag;
          if (!(c.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var f = c.alternate;
            f ? (c.updateQueue = f.updateQueue, c.memoizedState = f.memoizedState, c.lanes = f.lanes) : (c.updateQueue = null, c.memoizedState = null);
          }
          var h = qu(s);
          if (h !== null) {
            h.flags &= -257, Ku(h, s, o, l, e), h.mode & 1 && Zu(l, u, e), e = h, a = u;
            var m = e.updateQueue;
            if (m === null) {
              var E = /* @__PURE__ */ new Set();
              E.add(a), e.updateQueue = E;
            } else m.add(a);
            break e;
          } else {
            if (!(e & 1)) {
              Zu(l, u, e), Pa();
              break e;
            }
            a = Error(C(426));
          }
        } else if ($ && o.mode & 1) {
          var S = qu(s);
          if (S !== null) {
            !(S.flags & 65536) && (S.flags |= 256), Ku(S, s, o, l, e), ga(Qn(a, o));
            break e;
          }
        }
        l = a = Qn(a, o), ie !== 4 && (ie = 2), Ar === null ? Ar = [l] : Ar.push(l), l = s;
        do {
          switch (l.tag) {
            case 3:
              l.flags |= 65536, e &= -e, l.lanes |= e;
              var p = th(l, a, e);
              Vu(l, p);
              break e;
            case 1:
              o = a;
              var g = l.type, v = l.stateNode;
              if (!(l.flags & 128) && (typeof g.getDerivedStateFromError == "function" || v !== null && typeof v.componentDidCatch == "function" && (Nt === null || !Nt.has(v)))) {
                l.flags |= 65536, e &= -e, l.lanes |= e;
                var A = nh(l, o, e);
                Vu(l, A);
                break e;
              }
          }
          l = l.return;
        } while (l !== null);
      }
      Ah(n);
    } catch (D) {
      e = D, ee === n && n !== null && (ee = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Eh() {
  var t = hl.current;
  return hl.current = fl, t === null ? fl : t;
}
function Pa() {
  (ie === 0 || ie === 3 || ie === 2) && (ie = 4), oe === null || !(an & 268435455) && !(Ll & 268435455) || wt(oe, ue);
}
function ml(t, e) {
  var n = j;
  j |= 2;
  var r = Eh();
  (oe !== t || ue !== e) && (rt = null, nn(t, e));
  do
    try {
      fv();
      break;
    } catch (i) {
      yh(t, i);
    }
  while (!0);
  if (va(), j = n, hl.current = r, ee !== null) throw Error(C(261));
  return oe = null, ue = 0, ie;
}
function fv() {
  for (; ee !== null; ) wh(ee);
}
function hv() {
  for (; ee !== null && !Hg(); ) wh(ee);
}
function wh(t) {
  var e = Ch(t.alternate, t, ke);
  t.memoizedProps = t.pendingProps, e === null ? Ah(t) : ee = e, ba.current = null;
}
function Ah(t) {
  var e = t;
  do {
    var n = e.alternate;
    if (t = e.return, e.flags & 32768) {
      if (n = sv(n, e), n !== null) {
        n.flags &= 32767, ee = n;
        return;
      }
      if (t !== null) t.flags |= 32768, t.subtreeFlags = 0, t.deletions = null;
      else {
        ie = 6, ee = null;
        return;
      }
    } else if (n = lv(n, e, ke), n !== null) {
      ee = n;
      return;
    }
    if (e = e.sibling, e !== null) {
      ee = e;
      return;
    }
    ee = e = t;
  } while (e !== null);
  ie === 0 && (ie = 5);
}
function Yt(t, e, n) {
  var r = F, i = ze.transition;
  try {
    ze.transition = null, F = 1, pv(t, e, n, r);
  } finally {
    ze.transition = i, F = r;
  }
  return null;
}
function pv(t, e, n, r) {
  do
    jn();
  while (St !== null);
  if (j & 6) throw Error(C(327));
  n = t.finishedWork;
  var i = t.finishedLanes;
  if (n === null) return null;
  if (t.finishedWork = null, t.finishedLanes = 0, n === t.current) throw Error(C(177));
  t.callbackNode = null, t.callbackPriority = 0;
  var l = n.lanes | n.childLanes;
  if (Yg(t, l), t === oe && (ee = oe = null, ue = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || Si || (Si = !0, _h(Ki, function() {
    return jn(), null;
  })), l = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || l) {
    l = ze.transition, ze.transition = null;
    var s = F;
    F = 1;
    var o = j;
    j |= 4, ba.current = null, av(t, n), gh(n, t), Om(fo), Ji = !!co, fo = co = null, t.current = n, uv(n), Bg(), j = o, F = s, ze.transition = l;
  } else t.current = n;
  if (Si && (Si = !1, St = t, gl = i), l = t.pendingLanes, l === 0 && (Nt = null), Ug(n.stateNode), _e(t, J()), e !== null) for (r = t.onRecoverableError, n = 0; n < e.length; n++) i = e[n], r(i.value, { componentStack: i.stack, digest: i.digest });
  if (pl) throw pl = !1, t = Mo, Mo = null, t;
  return gl & 1 && t.tag !== 0 && jn(), l = t.pendingLanes, l & 1 ? t === Io ? Sr++ : (Sr = 0, Io = t) : Sr = 0, Lt(), null;
}
function jn() {
  if (St !== null) {
    var t = ef(gl), e = ze.transition, n = F;
    try {
      if (ze.transition = null, F = 16 > t ? 16 : t, St === null) var r = !1;
      else {
        if (t = St, St = null, gl = 0, j & 6) throw Error(C(331));
        var i = j;
        for (j |= 4, T = t.current; T !== null; ) {
          var l = T, s = l.child;
          if (T.flags & 16) {
            var o = l.deletions;
            if (o !== null) {
              for (var a = 0; a < o.length; a++) {
                var u = o[a];
                for (T = u; T !== null; ) {
                  var c = T;
                  switch (c.tag) {
                    case 0:
                    case 11:
                    case 15:
                      wr(8, c, l);
                  }
                  var d = c.child;
                  if (d !== null) d.return = c, T = d;
                  else for (; T !== null; ) {
                    c = T;
                    var f = c.sibling, h = c.return;
                    if (fh(c), c === u) {
                      T = null;
                      break;
                    }
                    if (f !== null) {
                      f.return = h, T = f;
                      break;
                    }
                    T = h;
                  }
                }
              }
              var m = l.alternate;
              if (m !== null) {
                var E = m.child;
                if (E !== null) {
                  m.child = null;
                  do {
                    var S = E.sibling;
                    E.sibling = null, E = S;
                  } while (E !== null);
                }
              }
              T = l;
            }
          }
          if (l.subtreeFlags & 2064 && s !== null) s.return = l, T = s;
          else e: for (; T !== null; ) {
            if (l = T, l.flags & 2048) switch (l.tag) {
              case 0:
              case 11:
              case 15:
                wr(9, l, l.return);
            }
            var p = l.sibling;
            if (p !== null) {
              p.return = l.return, T = p;
              break e;
            }
            T = l.return;
          }
        }
        var g = t.current;
        for (T = g; T !== null; ) {
          s = T;
          var v = s.child;
          if (s.subtreeFlags & 2064 && v !== null) v.return = s, T = v;
          else e: for (s = g; T !== null; ) {
            if (o = T, o.flags & 2048) try {
              switch (o.tag) {
                case 0:
                case 11:
                case 15:
                  Fl(9, o);
              }
            } catch (D) {
              K(o, o.return, D);
            }
            if (o === s) {
              T = null;
              break e;
            }
            var A = o.sibling;
            if (A !== null) {
              A.return = o.return, T = A;
              break e;
            }
            T = o.return;
          }
        }
        if (j = i, Lt(), Je && typeof Je.onPostCommitFiberRoot == "function") try {
          Je.onPostCommitFiberRoot(Ml, t);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      F = n, ze.transition = e;
    }
  }
  return !1;
}
function cc(t, e, n) {
  e = Qn(n, e), e = th(t, e, 1), t = bt(t, e, 1), e = me(), t !== null && (qr(t, 1, e), _e(t, e));
}
function K(t, e, n) {
  if (t.tag === 3) cc(t, t, n);
  else for (; e !== null; ) {
    if (e.tag === 3) {
      cc(e, t, n);
      break;
    } else if (e.tag === 1) {
      var r = e.stateNode;
      if (typeof e.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (Nt === null || !Nt.has(r))) {
        t = Qn(n, t), t = nh(e, t, 1), e = bt(e, t, 1), t = me(), e !== null && (qr(e, 1, t), _e(e, t));
        break;
      }
    }
    e = e.return;
  }
}
function gv(t, e, n) {
  var r = t.pingCache;
  r !== null && r.delete(e), e = me(), t.pingedLanes |= t.suspendedLanes & n, oe === t && (ue & n) === n && (ie === 4 || ie === 3 && (ue & 130023424) === ue && 500 > J() - Ma ? nn(t, 0) : Na |= n), _e(t, e);
}
function Sh(t, e) {
  e === 0 && (t.mode & 1 ? (e = fi, fi <<= 1, !(fi & 130023424) && (fi = 4194304)) : e = 1);
  var n = me();
  t = dt(t, e), t !== null && (qr(t, e, n), _e(t, n));
}
function mv(t) {
  var e = t.memoizedState, n = 0;
  e !== null && (n = e.retryLane), Sh(t, n);
}
function vv(t, e) {
  var n = 0;
  switch (t.tag) {
    case 13:
      var r = t.stateNode, i = t.memoizedState;
      i !== null && (n = i.retryLane);
      break;
    case 19:
      r = t.stateNode;
      break;
    default:
      throw Error(C(314));
  }
  r !== null && r.delete(e), Sh(t, n);
}
var Ch;
Ch = function(t, e, n) {
  if (t !== null) if (t.memoizedProps !== e.pendingProps || Se.current) we = !0;
  else {
    if (!(t.lanes & n) && !(e.flags & 128)) return we = !1, iv(t, e, n);
    we = !!(t.flags & 131072);
  }
  else we = !1, $ && e.flags & 1048576 && Rf(e, sl, e.index);
  switch (e.lanes = 0, e.tag) {
    case 2:
      var r = e.type;
      Bi(t, e), t = e.pendingProps;
      var i = Un(e, pe.current);
      zn(e, n), i = ka(null, e, r, t, i, n);
      var l = Da();
      return e.flags |= 1, typeof i == "object" && i !== null && typeof i.render == "function" && i.$$typeof === void 0 ? (e.tag = 1, e.memoizedState = null, e.updateQueue = null, Ce(r) ? (l = !0, il(e)) : l = !1, e.memoizedState = i.state !== null && i.state !== void 0 ? i.state : null, wa(e), i.updater = Bl, e.stateNode = i, i._reactInternals = e, Ao(e, r, t, n), e = _o(null, e, r, !0, l, n)) : (e.tag = 0, $ && l && ha(e), ge(null, e, i, n), e = e.child), e;
    case 16:
      r = e.elementType;
      e: {
        switch (Bi(t, e), t = e.pendingProps, i = r._init, r = i(r._payload), e.type = r, i = e.tag = Ev(r), t = Ve(r, t), i) {
          case 0:
            e = Co(null, e, r, t, n);
            break e;
          case 1:
            e = ec(null, e, r, t, n);
            break e;
          case 11:
            e = Xu(null, e, r, t, n);
            break e;
          case 14:
            e = Ju(null, e, r, Ve(r.type, t), n);
            break e;
        }
        throw Error(C(
          306,
          r,
          ""
        ));
      }
      return e;
    case 0:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ve(r, i), Co(t, e, r, i, n);
    case 1:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ve(r, i), ec(t, e, r, i, n);
    case 3:
      e: {
        if (sh(e), t === null) throw Error(C(387));
        r = e.pendingProps, l = e.memoizedState, i = l.element, If(t, e), ul(e, r, null, n);
        var s = e.memoizedState;
        if (r = s.element, l.isDehydrated) if (l = { element: r, isDehydrated: !1, cache: s.cache, pendingSuspenseBoundaries: s.pendingSuspenseBoundaries, transitions: s.transitions }, e.updateQueue.baseState = l, e.memoizedState = l, e.flags & 256) {
          i = Qn(Error(C(423)), e), e = tc(t, e, r, n, i);
          break e;
        } else if (r !== i) {
          i = Qn(Error(C(424)), e), e = tc(t, e, r, n, i);
          break e;
        } else for (De = Tt(e.stateNode.containerInfo.firstChild), Re = e, $ = !0, $e = null, n = Nf(e, null, r, n), e.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (Vn(), r === i) {
            e = ft(t, e, n);
            break e;
          }
          ge(t, e, r, n);
        }
        e = e.child;
      }
      return e;
    case 5:
      return Of(e), t === null && yo(e), r = e.type, i = e.pendingProps, l = t !== null ? t.memoizedProps : null, s = i.children, ho(r, i) ? s = null : l !== null && ho(r, l) && (e.flags |= 32), lh(t, e), ge(t, e, s, n), e.child;
    case 6:
      return t === null && yo(e), null;
    case 13:
      return oh(t, e, n);
    case 4:
      return Aa(e, e.stateNode.containerInfo), r = e.pendingProps, t === null ? e.child = Wn(e, null, r, n) : ge(t, e, r, n), e.child;
    case 11:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ve(r, i), Xu(t, e, r, i, n);
    case 7:
      return ge(t, e, e.pendingProps, n), e.child;
    case 8:
      return ge(t, e, e.pendingProps.children, n), e.child;
    case 12:
      return ge(t, e, e.pendingProps.children, n), e.child;
    case 10:
      e: {
        if (r = e.type._context, i = e.pendingProps, l = e.memoizedProps, s = i.value, L(ol, r._currentValue), r._currentValue = s, l !== null) if (Ye(l.value, s)) {
          if (l.children === i.children && !Se.current) {
            e = ft(t, e, n);
            break e;
          }
        } else for (l = e.child, l !== null && (l.return = e); l !== null; ) {
          var o = l.dependencies;
          if (o !== null) {
            s = l.child;
            for (var a = o.firstContext; a !== null; ) {
              if (a.context === r) {
                if (l.tag === 1) {
                  a = at(-1, n & -n), a.tag = 2;
                  var u = l.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var c = u.pending;
                    c === null ? a.next = a : (a.next = c.next, c.next = a), u.pending = a;
                  }
                }
                l.lanes |= n, a = l.alternate, a !== null && (a.lanes |= n), Eo(
                  l.return,
                  n,
                  e
                ), o.lanes |= n;
                break;
              }
              a = a.next;
            }
          } else if (l.tag === 10) s = l.type === e.type ? null : l.child;
          else if (l.tag === 18) {
            if (s = l.return, s === null) throw Error(C(341));
            s.lanes |= n, o = s.alternate, o !== null && (o.lanes |= n), Eo(s, n, e), s = l.sibling;
          } else s = l.child;
          if (s !== null) s.return = l;
          else for (s = l; s !== null; ) {
            if (s === e) {
              s = null;
              break;
            }
            if (l = s.sibling, l !== null) {
              l.return = s.return, s = l;
              break;
            }
            s = s.return;
          }
          l = s;
        }
        ge(t, e, i.children, n), e = e.child;
      }
      return e;
    case 9:
      return i = e.type, r = e.pendingProps.children, zn(e, n), i = je(i), r = r(i), e.flags |= 1, ge(t, e, r, n), e.child;
    case 14:
      return r = e.type, i = Ve(r, e.pendingProps), i = Ve(r.type, i), Ju(t, e, r, i, n);
    case 15:
      return rh(t, e, e.type, e.pendingProps, n);
    case 17:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ve(r, i), Bi(t, e), e.tag = 1, Ce(r) ? (t = !0, il(e)) : t = !1, zn(e, n), eh(e, r, i), Ao(e, r, i, n), _o(null, e, r, !0, t, n);
    case 19:
      return ah(t, e, n);
    case 22:
      return ih(t, e, n);
  }
  throw Error(C(156, e.tag));
};
function _h(t, e) {
  return qd(t, e);
}
function yv(t, e, n, r) {
  this.tag = t, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = e, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Oe(t, e, n, r) {
  return new yv(t, e, n, r);
}
function za(t) {
  return t = t.prototype, !(!t || !t.isReactComponent);
}
function Ev(t) {
  if (typeof t == "function") return za(t) ? 1 : 0;
  if (t != null) {
    if (t = t.$$typeof, t === ta) return 11;
    if (t === na) return 14;
  }
  return 2;
}
function It(t, e) {
  var n = t.alternate;
  return n === null ? (n = Oe(t.tag, e, t.key, t.mode), n.elementType = t.elementType, n.type = t.type, n.stateNode = t.stateNode, n.alternate = t, t.alternate = n) : (n.pendingProps = e, n.type = t.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = t.flags & 14680064, n.childLanes = t.childLanes, n.lanes = t.lanes, n.child = t.child, n.memoizedProps = t.memoizedProps, n.memoizedState = t.memoizedState, n.updateQueue = t.updateQueue, e = t.dependencies, n.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }, n.sibling = t.sibling, n.index = t.index, n.ref = t.ref, n;
}
function Ui(t, e, n, r, i, l) {
  var s = 2;
  if (r = t, typeof t == "function") za(t) && (s = 1);
  else if (typeof t == "string") s = 5;
  else e: switch (t) {
    case An:
      return rn(n.children, i, l, e);
    case ea:
      s = 8, i |= 8;
      break;
    case Ws:
      return t = Oe(12, n, e, i | 2), t.elementType = Ws, t.lanes = l, t;
    case $s:
      return t = Oe(13, n, e, i), t.elementType = $s, t.lanes = l, t;
    case Qs:
      return t = Oe(19, n, e, i), t.elementType = Qs, t.lanes = l, t;
    case Id:
      return Ul(n, i, l, e);
    default:
      if (typeof t == "object" && t !== null) switch (t.$$typeof) {
        case Nd:
          s = 10;
          break e;
        case Md:
          s = 9;
          break e;
        case ta:
          s = 11;
          break e;
        case na:
          s = 14;
          break e;
        case vt:
          s = 16, r = null;
          break e;
      }
      throw Error(C(130, t == null ? t : typeof t, ""));
  }
  return e = Oe(s, n, e, i), e.elementType = t, e.type = r, e.lanes = l, e;
}
function rn(t, e, n, r) {
  return t = Oe(7, t, r, e), t.lanes = n, t;
}
function Ul(t, e, n, r) {
  return t = Oe(22, t, r, e), t.elementType = Id, t.lanes = n, t.stateNode = { isHidden: !1 }, t;
}
function Cs(t, e, n) {
  return t = Oe(6, t, null, e), t.lanes = n, t;
}
function _s(t, e, n) {
  return e = Oe(4, t.children !== null ? t.children : [], t.key, e), e.lanes = n, e.stateNode = { containerInfo: t.containerInfo, pendingChildren: null, implementation: t.implementation }, e;
}
function wv(t, e, n, r, i) {
  this.tag = e, this.containerInfo = t, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = is(0), this.expirationTimes = is(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = is(0), this.identifierPrefix = r, this.onRecoverableError = i, this.mutableSourceEagerHydrationData = null;
}
function ja(t, e, n, r, i, l, s, o, a) {
  return t = new wv(t, e, n, o, a), e === 1 ? (e = 1, l === !0 && (e |= 8)) : e = 0, l = Oe(3, null, null, e), t.current = l, l.stateNode = t, l.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, wa(l), t;
}
function Av(t, e, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: wn, key: r == null ? null : "" + r, children: t, containerInfo: e, implementation: n };
}
function kh(t) {
  if (!t) return jt;
  t = t._reactInternals;
  e: {
    if (hn(t) !== t || t.tag !== 1) throw Error(C(170));
    var e = t;
    do {
      switch (e.tag) {
        case 3:
          e = e.stateNode.context;
          break e;
        case 1:
          if (Ce(e.type)) {
            e = e.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      e = e.return;
    } while (e !== null);
    throw Error(C(171));
  }
  if (t.tag === 1) {
    var n = t.type;
    if (Ce(n)) return kf(t, n, e);
  }
  return e;
}
function Dh(t, e, n, r, i, l, s, o, a) {
  return t = ja(n, r, !0, t, i, l, s, o, a), t.context = kh(null), n = t.current, r = me(), i = Mt(n), l = at(r, i), l.callback = e ?? null, bt(n, l, i), t.current.lanes = i, qr(t, i, r), _e(t, r), t;
}
function Vl(t, e, n, r) {
  var i = e.current, l = me(), s = Mt(i);
  return n = kh(n), e.context === null ? e.context = n : e.pendingContext = n, e = at(l, s), e.payload = { element: t }, r = r === void 0 ? null : r, r !== null && (e.callback = r), t = bt(i, e, s), t !== null && (Ge(t, i, s, l), zi(t, i, s)), s;
}
function vl(t) {
  if (t = t.current, !t.child) return null;
  switch (t.child.tag) {
    case 5:
      return t.child.stateNode;
    default:
      return t.child.stateNode;
  }
}
function dc(t, e) {
  if (t = t.memoizedState, t !== null && t.dehydrated !== null) {
    var n = t.retryLane;
    t.retryLane = n !== 0 && n < e ? n : e;
  }
}
function Ha(t, e) {
  dc(t, e), (t = t.alternate) && dc(t, e);
}
function Sv() {
  return null;
}
var Rh = typeof reportError == "function" ? reportError : function(t) {
  console.error(t);
};
function Ba(t) {
  this._internalRoot = t;
}
Wl.prototype.render = Ba.prototype.render = function(t) {
  var e = this._internalRoot;
  if (e === null) throw Error(C(409));
  Vl(t, e, null, null);
};
Wl.prototype.unmount = Ba.prototype.unmount = function() {
  var t = this._internalRoot;
  if (t !== null) {
    this._internalRoot = null;
    var e = t.containerInfo;
    un(function() {
      Vl(null, t, null, null);
    }), e[ct] = null;
  }
};
function Wl(t) {
  this._internalRoot = t;
}
Wl.prototype.unstable_scheduleHydration = function(t) {
  if (t) {
    var e = rf();
    t = { blockedOn: null, target: t, priority: e };
    for (var n = 0; n < Et.length && e !== 0 && e < Et[n].priority; n++) ;
    Et.splice(n, 0, t), n === 0 && sf(t);
  }
};
function Fa(t) {
  return !(!t || t.nodeType !== 1 && t.nodeType !== 9 && t.nodeType !== 11);
}
function $l(t) {
  return !(!t || t.nodeType !== 1 && t.nodeType !== 9 && t.nodeType !== 11 && (t.nodeType !== 8 || t.nodeValue !== " react-mount-point-unstable "));
}
function fc() {
}
function Cv(t, e, n, r, i) {
  if (i) {
    if (typeof r == "function") {
      var l = r;
      r = function() {
        var u = vl(s);
        l.call(u);
      };
    }
    var s = Dh(e, r, t, 0, null, !1, !1, "", fc);
    return t._reactRootContainer = s, t[ct] = s.current, Pr(t.nodeType === 8 ? t.parentNode : t), un(), s;
  }
  for (; i = t.lastChild; ) t.removeChild(i);
  if (typeof r == "function") {
    var o = r;
    r = function() {
      var u = vl(a);
      o.call(u);
    };
  }
  var a = ja(t, 0, !1, null, null, !1, !1, "", fc);
  return t._reactRootContainer = a, t[ct] = a.current, Pr(t.nodeType === 8 ? t.parentNode : t), un(function() {
    Vl(e, a, n, r);
  }), a;
}
function Ql(t, e, n, r, i) {
  var l = n._reactRootContainer;
  if (l) {
    var s = l;
    if (typeof i == "function") {
      var o = i;
      i = function() {
        var a = vl(s);
        o.call(a);
      };
    }
    Vl(e, s, t, i);
  } else s = Cv(n, e, t, i, r);
  return vl(s);
}
tf = function(t) {
  switch (t.tag) {
    case 3:
      var e = t.stateNode;
      if (e.current.memoizedState.isDehydrated) {
        var n = fr(e.pendingLanes);
        n !== 0 && (la(e, n | 1), _e(e, J()), !(j & 6) && (Gn = J() + 500, Lt()));
      }
      break;
    case 13:
      un(function() {
        var r = dt(t, 1);
        if (r !== null) {
          var i = me();
          Ge(r, t, 1, i);
        }
      }), Ha(t, 1);
  }
};
sa = function(t) {
  if (t.tag === 13) {
    var e = dt(t, 134217728);
    if (e !== null) {
      var n = me();
      Ge(e, t, 134217728, n);
    }
    Ha(t, 134217728);
  }
};
nf = function(t) {
  if (t.tag === 13) {
    var e = Mt(t), n = dt(t, e);
    if (n !== null) {
      var r = me();
      Ge(n, t, e, r);
    }
    Ha(t, e);
  }
};
rf = function() {
  return F;
};
lf = function(t, e) {
  var n = F;
  try {
    return F = t, e();
  } finally {
    F = n;
  }
};
no = function(t, e, n) {
  switch (e) {
    case "input":
      if (Zs(t, n), e = n.name, n.type === "radio" && e != null) {
        for (n = t; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + e) + '][type="radio"]'), e = 0; e < n.length; e++) {
          var r = n[e];
          if (r !== t && r.form === t.form) {
            var i = zl(r);
            if (!i) throw Error(C(90));
            Pd(r), Zs(r, i);
          }
        }
      }
      break;
    case "textarea":
      jd(t, n);
      break;
    case "select":
      e = n.value, e != null && Mn(t, !!n.multiple, e, !1);
  }
};
Wd = Ia;
$d = un;
var _v = { usingClientEntryPoint: !1, Events: [Xr, kn, zl, Ud, Vd, Ia] }, ar = { findFiberByHostInstance: Xt, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, kv = { bundleType: ar.bundleType, version: ar.version, rendererPackageName: ar.rendererPackageName, rendererConfig: ar.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: gt.ReactCurrentDispatcher, findHostInstanceByFiber: function(t) {
  return t = Yd(t), t === null ? null : t.stateNode;
}, findFiberByHostInstance: ar.findFiberByHostInstance || Sv, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Ci = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Ci.isDisabled && Ci.supportsFiber) try {
    Ml = Ci.inject(kv), Je = Ci;
  } catch {
  }
}
be.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = _v;
be.createPortal = function(t, e) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!Fa(e)) throw Error(C(200));
  return Av(t, e, null, n);
};
be.createRoot = function(t, e) {
  if (!Fa(t)) throw Error(C(299));
  var n = !1, r = "", i = Rh;
  return e != null && (e.unstable_strictMode === !0 && (n = !0), e.identifierPrefix !== void 0 && (r = e.identifierPrefix), e.onRecoverableError !== void 0 && (i = e.onRecoverableError)), e = ja(t, 1, !1, null, null, n, !1, r, i), t[ct] = e.current, Pr(t.nodeType === 8 ? t.parentNode : t), new Ba(e);
};
be.findDOMNode = function(t) {
  if (t == null) return null;
  if (t.nodeType === 1) return t;
  var e = t._reactInternals;
  if (e === void 0)
    throw typeof t.render == "function" ? Error(C(188)) : (t = Object.keys(t).join(","), Error(C(268, t)));
  return t = Yd(e), t = t === null ? null : t.stateNode, t;
};
be.flushSync = function(t) {
  return un(t);
};
be.hydrate = function(t, e, n) {
  if (!$l(e)) throw Error(C(200));
  return Ql(null, t, e, !0, n);
};
be.hydrateRoot = function(t, e, n) {
  if (!Fa(t)) throw Error(C(405));
  var r = n != null && n.hydratedSources || null, i = !1, l = "", s = Rh;
  if (n != null && (n.unstable_strictMode === !0 && (i = !0), n.identifierPrefix !== void 0 && (l = n.identifierPrefix), n.onRecoverableError !== void 0 && (s = n.onRecoverableError)), e = Dh(e, null, t, 1, n ?? null, i, !1, l, s), t[ct] = e.current, Pr(t), r) for (t = 0; t < r.length; t++) n = r[t], i = n._getVersion, i = i(n._source), e.mutableSourceEagerHydrationData == null ? e.mutableSourceEagerHydrationData = [n, i] : e.mutableSourceEagerHydrationData.push(
    n,
    i
  );
  return new Wl(e);
};
be.render = function(t, e, n) {
  if (!$l(e)) throw Error(C(200));
  return Ql(null, t, e, !1, n);
};
be.unmountComponentAtNode = function(t) {
  if (!$l(t)) throw Error(C(40));
  return t._reactRootContainer ? (un(function() {
    Ql(null, null, t, !1, function() {
      t._reactRootContainer = null, t[ct] = null;
    });
  }), !0) : !1;
};
be.unstable_batchedUpdates = Ia;
be.unstable_renderSubtreeIntoContainer = function(t, e, n, r) {
  if (!$l(n)) throw Error(C(200));
  if (t == null || t._reactInternals === void 0) throw Error(C(38));
  return Ql(t, e, n, !1, r);
};
be.version = "18.3.1-next-f1338f8080-20240426";
function xh() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(xh);
    } catch (t) {
      console.error(t);
    }
}
xh(), Rd.exports = be;
var yl = Rd.exports, Th, hc = yl;
Th = hc.createRoot, hc.hydrateRoot;
var Gl, N, bh, Nh, Yn, Kt, pc, Mh, Ih, El = {}, Oh = [], Dv = /acit|ex(?:s|g|n|p|$)|rph|grid|ows|mnc|ntw|ine[ch]|zoo|^ord|itera/i;
function Ct(t, e) {
  for (var n in e) t[n] = e[n];
  return t;
}
function Ph(t) {
  var e = t.parentNode;
  e && e.removeChild(t);
}
function y(t, e, n) {
  var r, i, l, s = {};
  for (l in e) l == "key" ? r = e[l] : l == "ref" ? i = e[l] : s[l] = e[l];
  if (arguments.length > 2 && (s.children = arguments.length > 3 ? Gl.call(arguments, 2) : n), typeof t == "function" && t.defaultProps != null) for (l in t.defaultProps) s[l] === void 0 && (s[l] = t.defaultProps[l]);
  return Vi(t, s, r, i, null);
}
function Vi(t, e, n, r, i) {
  var l = { type: t, props: e, key: n, ref: r, __k: null, __: null, __b: 0, __e: null, __d: void 0, __c: null, __h: null, constructor: void 0, __v: i ?? ++bh };
  return i == null && N.vnode != null && N.vnode(l), l;
}
function ht() {
  return { current: null };
}
function Q(t) {
  return t.children;
}
function Rv(t, e, n, r, i) {
  var l;
  for (l in n) l === "children" || l === "key" || l in e || wl(t, l, null, n[l], r);
  for (l in e) i && typeof e[l] != "function" || l === "children" || l === "key" || l === "value" || l === "checked" || n[l] === e[l] || wl(t, l, e[l], n[l], r);
}
function gc(t, e, n) {
  e[0] === "-" ? t.setProperty(e, n ?? "") : t[e] = n == null ? "" : typeof n != "number" || Dv.test(e) ? n : n + "px";
}
function wl(t, e, n, r, i) {
  var l;
  e: if (e === "style") if (typeof n == "string") t.style.cssText = n;
  else {
    if (typeof r == "string" && (t.style.cssText = r = ""), r) for (e in r) n && e in n || gc(t.style, e, "");
    if (n) for (e in n) r && n[e] === r[e] || gc(t.style, e, n[e]);
  }
  else if (e[0] === "o" && e[1] === "n") l = e !== (e = e.replace(/Capture$/, "")), e = e.toLowerCase() in t ? e.toLowerCase().slice(2) : e.slice(2), t.l || (t.l = {}), t.l[e + l] = n, n ? r || t.addEventListener(e, l ? vc : mc, l) : t.removeEventListener(e, l ? vc : mc, l);
  else if (e !== "dangerouslySetInnerHTML") {
    if (i) e = e.replace(/xlink(H|:h)/, "h").replace(/sName$/, "s");
    else if (e !== "width" && e !== "height" && e !== "href" && e !== "list" && e !== "form" && e !== "tabIndex" && e !== "download" && e in t) try {
      t[e] = n ?? "";
      break e;
    } catch {
    }
    typeof n == "function" || (n == null || n === !1 && e.indexOf("-") == -1 ? t.removeAttribute(e) : t.setAttribute(e, n));
  }
}
function mc(t) {
  Yn = !0;
  try {
    return this.l[t.type + !1](N.event ? N.event(t) : t);
  } finally {
    Yn = !1;
  }
}
function vc(t) {
  Yn = !0;
  try {
    return this.l[t.type + !0](N.event ? N.event(t) : t);
  } finally {
    Yn = !1;
  }
}
function xe(t, e) {
  this.props = t, this.context = e;
}
function Wr(t, e) {
  if (e == null) return t.__ ? Wr(t.__, t.__.__k.indexOf(t) + 1) : null;
  for (var n; e < t.__k.length; e++) if ((n = t.__k[e]) != null && n.__e != null) return n.__e;
  return typeof t.type == "function" ? Wr(t) : null;
}
function zh(t) {
  var e, n;
  if ((t = t.__) != null && t.__c != null) {
    for (t.__e = t.__c.base = null, e = 0; e < t.__k.length; e++) if ((n = t.__k[e]) != null && n.__e != null) {
      t.__e = t.__c.base = n.__e;
      break;
    }
    return zh(t);
  }
}
function xv(t) {
  Yn ? setTimeout(t) : Mh(t);
}
function zo(t) {
  (!t.__d && (t.__d = !0) && Kt.push(t) && !Al.__r++ || pc !== N.debounceRendering) && ((pc = N.debounceRendering) || xv)(Al);
}
function Al() {
  var t, e, n, r, i, l, s, o;
  for (Kt.sort(function(a, u) {
    return a.__v.__b - u.__v.__b;
  }); t = Kt.shift(); ) t.__d && (e = Kt.length, r = void 0, i = void 0, s = (l = (n = t).__v).__e, (o = n.__P) && (r = [], (i = Ct({}, l)).__v = l.__v + 1, La(o, l, i, n.__n, o.ownerSVGElement !== void 0, l.__h != null ? [s] : null, r, s ?? Wr(l), l.__h), Lh(r, l), l.__e != s && zh(l)), Kt.length > e && Kt.sort(function(a, u) {
    return a.__v.__b - u.__v.__b;
  }));
  Al.__r = 0;
}
function jh(t, e, n, r, i, l, s, o, a, u) {
  var c, d, f, h, m, E, S, p = r && r.__k || Oh, g = p.length;
  for (n.__k = [], c = 0; c < e.length; c++) if ((h = n.__k[c] = (h = e[c]) == null || typeof h == "boolean" ? null : typeof h == "string" || typeof h == "number" || typeof h == "bigint" ? Vi(null, h, null, null, h) : Array.isArray(h) ? Vi(Q, { children: h }, null, null, null) : h.__b > 0 ? Vi(h.type, h.props, h.key, h.ref ? h.ref : null, h.__v) : h) != null) {
    if (h.__ = n, h.__b = n.__b + 1, (f = p[c]) === null || f && h.key == f.key && h.type === f.type) p[c] = void 0;
    else for (d = 0; d < g; d++) {
      if ((f = p[d]) && h.key == f.key && h.type === f.type) {
        p[d] = void 0;
        break;
      }
      f = null;
    }
    La(t, h, f = f || El, i, l, s, o, a, u), m = h.__e, (d = h.ref) && f.ref != d && (S || (S = []), f.ref && S.push(f.ref, null, h), S.push(d, h.__c || m, h)), m != null ? (E == null && (E = m), typeof h.type == "function" && h.__k === f.__k ? h.__d = a = Hh(h, a, t) : a = Bh(t, h, f, p, m, a), typeof n.type == "function" && (n.__d = a)) : a && f.__e == a && a.parentNode != t && (a = Wr(f));
  }
  for (n.__e = E, c = g; c--; ) p[c] != null && (typeof n.type == "function" && p[c].__e != null && p[c].__e == n.__d && (n.__d = Fh(r).nextSibling), Vh(p[c], p[c]));
  if (S) for (c = 0; c < S.length; c++) Uh(S[c], S[++c], S[++c]);
}
function Hh(t, e, n) {
  for (var r, i = t.__k, l = 0; i && l < i.length; l++) (r = i[l]) && (r.__ = t, e = typeof r.type == "function" ? Hh(r, e, n) : Bh(n, r, r, i, r.__e, e));
  return e;
}
function Sl(t, e) {
  return e = e || [], t == null || typeof t == "boolean" || (Array.isArray(t) ? t.some(function(n) {
    Sl(n, e);
  }) : e.push(t)), e;
}
function Bh(t, e, n, r, i, l) {
  var s, o, a;
  if (e.__d !== void 0) s = e.__d, e.__d = void 0;
  else if (n == null || i != l || i.parentNode == null) e: if (l == null || l.parentNode !== t) t.appendChild(i), s = null;
  else {
    for (o = l, a = 0; (o = o.nextSibling) && a < r.length; a += 1) if (o == i) break e;
    t.insertBefore(i, l), s = l;
  }
  return s !== void 0 ? s : i.nextSibling;
}
function Fh(t) {
  var e, n, r;
  if (t.type == null || typeof t.type == "string") return t.__e;
  if (t.__k) {
    for (e = t.__k.length - 1; e >= 0; e--) if ((n = t.__k[e]) && (r = Fh(n))) return r;
  }
  return null;
}
function La(t, e, n, r, i, l, s, o, a) {
  var u, c, d, f, h, m, E, S, p, g, v, A, D, R, x, k = e.type;
  if (e.constructor !== void 0) return null;
  n.__h != null && (a = n.__h, o = e.__e = n.__e, e.__h = null, l = [o]), (u = N.__b) && u(e);
  try {
    e: if (typeof k == "function") {
      if (S = e.props, p = (u = k.contextType) && r[u.__c], g = u ? p ? p.props.value : u.__ : r, n.__c ? E = (c = e.__c = n.__c).__ = c.__E : ("prototype" in k && k.prototype.render ? e.__c = c = new k(S, g) : (e.__c = c = new xe(S, g), c.constructor = k, c.render = bv), p && p.sub(c), c.props = S, c.state || (c.state = {}), c.context = g, c.__n = r, d = c.__d = !0, c.__h = [], c._sb = []), c.__s == null && (c.__s = c.state), k.getDerivedStateFromProps != null && (c.__s == c.state && (c.__s = Ct({}, c.__s)), Ct(c.__s, k.getDerivedStateFromProps(S, c.__s))), f = c.props, h = c.state, c.__v = e, d) k.getDerivedStateFromProps == null && c.componentWillMount != null && c.componentWillMount(), c.componentDidMount != null && c.__h.push(c.componentDidMount);
      else {
        if (k.getDerivedStateFromProps == null && S !== f && c.componentWillReceiveProps != null && c.componentWillReceiveProps(S, g), !c.__e && c.shouldComponentUpdate != null && c.shouldComponentUpdate(S, c.__s, g) === !1 || e.__v === n.__v) {
          for (e.__v !== n.__v && (c.props = S, c.state = c.__s, c.__d = !1), e.__e = n.__e, e.__k = n.__k, e.__k.forEach(function(H) {
            H && (H.__ = e);
          }), v = 0; v < c._sb.length; v++) c.__h.push(c._sb[v]);
          c._sb = [], c.__h.length && s.push(c);
          break e;
        }
        c.componentWillUpdate != null && c.componentWillUpdate(S, c.__s, g), c.componentDidUpdate != null && c.__h.push(function() {
          c.componentDidUpdate(f, h, m);
        });
      }
      if (c.context = g, c.props = S, c.__P = t, A = N.__r, D = 0, "prototype" in k && k.prototype.render) {
        for (c.state = c.__s, c.__d = !1, A && A(e), u = c.render(c.props, c.state, c.context), R = 0; R < c._sb.length; R++) c.__h.push(c._sb[R]);
        c._sb = [];
      } else do
        c.__d = !1, A && A(e), u = c.render(c.props, c.state, c.context), c.state = c.__s;
      while (c.__d && ++D < 25);
      c.state = c.__s, c.getChildContext != null && (r = Ct(Ct({}, r), c.getChildContext())), d || c.getSnapshotBeforeUpdate == null || (m = c.getSnapshotBeforeUpdate(f, h)), x = u != null && u.type === Q && u.key == null ? u.props.children : u, jh(t, Array.isArray(x) ? x : [x], e, n, r, i, l, s, o, a), c.base = e.__e, e.__h = null, c.__h.length && s.push(c), E && (c.__E = c.__ = null), c.__e = !1;
    } else l == null && e.__v === n.__v ? (e.__k = n.__k, e.__e = n.__e) : e.__e = Tv(n.__e, e, n, r, i, l, s, a);
    (u = N.diffed) && u(e);
  } catch (H) {
    e.__v = null, (a || l != null) && (e.__e = o, e.__h = !!a, l[l.indexOf(o)] = null), N.__e(H, e, n);
  }
}
function Lh(t, e) {
  N.__c && N.__c(e, t), t.some(function(n) {
    try {
      t = n.__h, n.__h = [], t.some(function(r) {
        r.call(n);
      });
    } catch (r) {
      N.__e(r, n.__v);
    }
  });
}
function Tv(t, e, n, r, i, l, s, o) {
  var a, u, c, d = n.props, f = e.props, h = e.type, m = 0;
  if (h === "svg" && (i = !0), l != null) {
    for (; m < l.length; m++) if ((a = l[m]) && "setAttribute" in a == !!h && (h ? a.localName === h : a.nodeType === 3)) {
      t = a, l[m] = null;
      break;
    }
  }
  if (t == null) {
    if (h === null) return document.createTextNode(f);
    t = i ? document.createElementNS("http://www.w3.org/2000/svg", h) : document.createElement(h, f.is && f), l = null, o = !1;
  }
  if (h === null) d === f || o && t.data === f || (t.data = f);
  else {
    if (l = l && Gl.call(t.childNodes), u = (d = n.props || El).dangerouslySetInnerHTML, c = f.dangerouslySetInnerHTML, !o) {
      if (l != null) for (d = {}, m = 0; m < t.attributes.length; m++) d[t.attributes[m].name] = t.attributes[m].value;
      (c || u) && (c && (u && c.__html == u.__html || c.__html === t.innerHTML) || (t.innerHTML = c && c.__html || ""));
    }
    if (Rv(t, f, d, i, o), c) e.__k = [];
    else if (m = e.props.children, jh(t, Array.isArray(m) ? m : [m], e, n, r, i && h !== "foreignObject", l, s, l ? l[0] : n.__k && Wr(n, 0), o), l != null) for (m = l.length; m--; ) l[m] != null && Ph(l[m]);
    o || ("value" in f && (m = f.value) !== void 0 && (m !== t.value || h === "progress" && !m || h === "option" && m !== d.value) && wl(t, "value", m, d.value, !1), "checked" in f && (m = f.checked) !== void 0 && m !== t.checked && wl(t, "checked", m, d.checked, !1));
  }
  return t;
}
function Uh(t, e, n) {
  try {
    typeof t == "function" ? t(e) : t.current = e;
  } catch (r) {
    N.__e(r, n);
  }
}
function Vh(t, e, n) {
  var r, i;
  if (N.unmount && N.unmount(t), (r = t.ref) && (r.current && r.current !== t.__e || Uh(r, null, e)), (r = t.__c) != null) {
    if (r.componentWillUnmount) try {
      r.componentWillUnmount();
    } catch (l) {
      N.__e(l, e);
    }
    r.base = r.__P = null, t.__c = void 0;
  }
  if (r = t.__k) for (i = 0; i < r.length; i++) r[i] && Vh(r[i], e, n || typeof t.type != "function");
  n || t.__e == null || Ph(t.__e), t.__ = t.__e = t.__d = void 0;
}
function bv(t, e, n) {
  return this.constructor(t, n);
}
function $r(t, e, n) {
  var r, i, l;
  N.__ && N.__(t, e), i = (r = !1) ? null : e.__k, l = [], La(e, t = e.__k = y(Q, null, [t]), i || El, El, e.ownerSVGElement !== void 0, i ? null : e.firstChild ? Gl.call(e.childNodes) : null, l, i ? i.__e : e.firstChild, r), Lh(l, t);
}
function Nv(t, e) {
  var n = { __c: e = "__cC" + Ih++, __: t, Consumer: function(r, i) {
    return r.children(i);
  }, Provider: function(r) {
    var i, l;
    return this.getChildContext || (i = [], (l = {})[e] = this, this.getChildContext = function() {
      return l;
    }, this.shouldComponentUpdate = function(s) {
      this.props.value !== s.value && i.some(function(o) {
        o.__e = !0, zo(o);
      });
    }, this.sub = function(s) {
      i.push(s);
      var o = s.componentWillUnmount;
      s.componentWillUnmount = function() {
        i.splice(i.indexOf(s), 1), o && o.call(s);
      };
    }), r.children;
  } };
  return n.Provider.__ = n.Consumer.contextType = n;
}
Gl = Oh.slice, N = { __e: function(t, e, n, r) {
  for (var i, l, s; e = e.__; ) if ((i = e.__c) && !i.__) try {
    if ((l = i.constructor) && l.getDerivedStateFromError != null && (i.setState(l.getDerivedStateFromError(t)), s = i.__d), i.componentDidCatch != null && (i.componentDidCatch(t, r || {}), s = i.__d), s) return i.__E = i;
  } catch (o) {
    t = o;
  }
  throw t;
} }, bh = 0, Nh = function(t) {
  return t != null && t.constructor === void 0;
}, Yn = !1, xe.prototype.setState = function(t, e) {
  var n;
  n = this.__s != null && this.__s !== this.state ? this.__s : this.__s = Ct({}, this.state), typeof t == "function" && (t = t(Ct({}, n), this.props)), t && Ct(n, t), t != null && this.__v && (e && this._sb.push(e), zo(this));
}, xe.prototype.forceUpdate = function(t) {
  this.__v && (this.__e = !0, t && this.__h.push(t), zo(this));
}, xe.prototype.render = Q, Kt = [], Mh = typeof Promise == "function" ? Promise.prototype.then.bind(Promise.resolve()) : setTimeout, Al.__r = 0, Ih = 0;
var Ke, ks, yc, Wh = [], Ds = [], Ec = N.__b, wc = N.__r, Ac = N.diffed, Sc = N.__c, Cc = N.unmount;
function Mv() {
  for (var t; t = Wh.shift(); ) if (t.__P && t.__H) try {
    t.__H.__h.forEach(Wi), t.__H.__h.forEach(jo), t.__H.__h = [];
  } catch (e) {
    t.__H.__h = [], N.__e(e, t.__v);
  }
}
N.__b = function(t) {
  Ke = null, Ec && Ec(t);
}, N.__r = function(t) {
  wc && wc(t);
  var e = (Ke = t.__c).__H;
  e && (ks === Ke ? (e.__h = [], Ke.__h = [], e.__.forEach(function(n) {
    n.__N && (n.__ = n.__N), n.__V = Ds, n.__N = n.i = void 0;
  })) : (e.__h.forEach(Wi), e.__h.forEach(jo), e.__h = [])), ks = Ke;
}, N.diffed = function(t) {
  Ac && Ac(t);
  var e = t.__c;
  e && e.__H && (e.__H.__h.length && (Wh.push(e) !== 1 && yc === N.requestAnimationFrame || ((yc = N.requestAnimationFrame) || Iv)(Mv)), e.__H.__.forEach(function(n) {
    n.i && (n.__H = n.i), n.__V !== Ds && (n.__ = n.__V), n.i = void 0, n.__V = Ds;
  })), ks = Ke = null;
}, N.__c = function(t, e) {
  e.some(function(n) {
    try {
      n.__h.forEach(Wi), n.__h = n.__h.filter(function(r) {
        return !r.__ || jo(r);
      });
    } catch (r) {
      e.some(function(i) {
        i.__h && (i.__h = []);
      }), e = [], N.__e(r, n.__v);
    }
  }), Sc && Sc(t, e);
}, N.unmount = function(t) {
  Cc && Cc(t);
  var e, n = t.__c;
  n && n.__H && (n.__H.__.forEach(function(r) {
    try {
      Wi(r);
    } catch (i) {
      e = i;
    }
  }), n.__H = void 0, e && N.__e(e, n.__v));
};
var _c = typeof requestAnimationFrame == "function";
function Iv(t) {
  var e, n = function() {
    clearTimeout(r), _c && cancelAnimationFrame(e), setTimeout(t);
  }, r = setTimeout(n, 100);
  _c && (e = requestAnimationFrame(n));
}
function Wi(t) {
  var e = Ke, n = t.__c;
  typeof n == "function" && (t.__c = void 0, n()), Ke = e;
}
function jo(t) {
  var e = Ke;
  t.__c = t.__(), Ke = e;
}
function Ov(t, e) {
  for (var n in e) t[n] = e[n];
  return t;
}
function kc(t, e) {
  for (var n in t) if (n !== "__source" && !(n in e)) return !0;
  for (var r in e) if (r !== "__source" && t[r] !== e[r]) return !0;
  return !1;
}
function Dc(t) {
  this.props = t;
}
(Dc.prototype = new xe()).isPureReactComponent = !0, Dc.prototype.shouldComponentUpdate = function(t, e) {
  return kc(this.props, t) || kc(this.state, e);
};
var Rc = N.__b;
N.__b = function(t) {
  t.type && t.type.__f && t.ref && (t.props.ref = t.ref, t.ref = null), Rc && Rc(t);
};
var Pv = N.__e;
N.__e = function(t, e, n, r) {
  if (t.then) {
    for (var i, l = e; l = l.__; ) if ((i = l.__c) && i.__c) return e.__e == null && (e.__e = n.__e, e.__k = n.__k), i.__c(t, e);
  }
  Pv(t, e, n, r);
};
var xc = N.unmount;
function $h(t, e, n) {
  return t && (t.__c && t.__c.__H && (t.__c.__H.__.forEach(function(r) {
    typeof r.__c == "function" && r.__c();
  }), t.__c.__H = null), (t = Ov({}, t)).__c != null && (t.__c.__P === n && (t.__c.__P = e), t.__c = null), t.__k = t.__k && t.__k.map(function(r) {
    return $h(r, e, n);
  })), t;
}
function Qh(t, e, n) {
  return t && (t.__v = null, t.__k = t.__k && t.__k.map(function(r) {
    return Qh(r, e, n);
  }), t.__c && t.__c.__P === e && (t.__e && n.insertBefore(t.__e, t.__d), t.__c.__e = !0, t.__c.__P = n)), t;
}
function Rs() {
  this.__u = 0, this.t = null, this.__b = null;
}
function Gh(t) {
  var e = t.__.__c;
  return e && e.__a && e.__a(t);
}
function _i() {
  this.u = null, this.o = null;
}
N.unmount = function(t) {
  var e = t.__c;
  e && e.__R && e.__R(), e && t.__h === !0 && (t.type = null), xc && xc(t);
}, (Rs.prototype = new xe()).__c = function(t, e) {
  var n = e.__c, r = this;
  r.t == null && (r.t = []), r.t.push(n);
  var i = Gh(r.__v), l = !1, s = function() {
    l || (l = !0, n.__R = null, i ? i(o) : o());
  };
  n.__R = s;
  var o = function() {
    if (!--r.__u) {
      if (r.state.__a) {
        var u = r.state.__a;
        r.__v.__k[0] = Qh(u, u.__c.__P, u.__c.__O);
      }
      var c;
      for (r.setState({ __a: r.__b = null }); c = r.t.pop(); ) c.forceUpdate();
    }
  }, a = e.__h === !0;
  r.__u++ || a || r.setState({ __a: r.__b = r.__v.__k[0] }), t.then(s, s);
}, Rs.prototype.componentWillUnmount = function() {
  this.t = [];
}, Rs.prototype.render = function(t, e) {
  if (this.__b) {
    if (this.__v.__k) {
      var n = document.createElement("div"), r = this.__v.__k[0].__c;
      this.__v.__k[0] = $h(this.__b, n, r.__O = r.__P);
    }
    this.__b = null;
  }
  var i = e.__a && y(Q, null, t.fallback);
  return i && (i.__h = null), [y(Q, null, e.__a ? null : t.children), i];
};
var Tc = function(t, e, n) {
  if (++n[1] === n[0] && t.o.delete(e), t.props.revealOrder && (t.props.revealOrder[0] !== "t" || !t.o.size)) for (n = t.u; n; ) {
    for (; n.length > 3; ) n.pop()();
    if (n[1] < n[0]) break;
    t.u = n = n[2];
  }
};
function zv(t) {
  return this.getChildContext = function() {
    return t.context;
  }, t.children;
}
function jv(t) {
  var e = this, n = t.i;
  e.componentWillUnmount = function() {
    $r(null, e.l), e.l = null, e.i = null;
  }, e.i && e.i !== n && e.componentWillUnmount(), t.__v ? (e.l || (e.i = n, e.l = { nodeType: 1, parentNode: n, childNodes: [], appendChild: function(r) {
    this.childNodes.push(r), e.i.appendChild(r);
  }, insertBefore: function(r, i) {
    this.childNodes.push(r), e.i.appendChild(r);
  }, removeChild: function(r) {
    this.childNodes.splice(this.childNodes.indexOf(r) >>> 1, 1), e.i.removeChild(r);
  } }), $r(y(zv, { context: e.context }, t.__v), e.l)) : e.l && e.componentWillUnmount();
}
function Hv(t, e) {
  var n = y(jv, { __v: t, i: e });
  return n.containerInfo = e, n;
}
(_i.prototype = new xe()).__a = function(t) {
  var e = this, n = Gh(e.__v), r = e.o.get(t);
  return r[0]++, function(i) {
    var l = function() {
      e.props.revealOrder ? (r.push(i), Tc(e, t, r)) : i();
    };
    n ? n(l) : l();
  };
}, _i.prototype.render = function(t) {
  this.u = null, this.o = /* @__PURE__ */ new Map();
  var e = Sl(t.children);
  t.revealOrder && t.revealOrder[0] === "b" && e.reverse();
  for (var n = e.length; n--; ) this.o.set(e[n], this.u = [1, 0, this.u]);
  return t.children;
}, _i.prototype.componentDidUpdate = _i.prototype.componentDidMount = function() {
  var t = this;
  this.o.forEach(function(e, n) {
    Tc(t, n, e);
  });
};
var Bv = typeof Symbol < "u" && Symbol.for && Symbol.for("react.element") || 60103, Fv = /^(?:accent|alignment|arabic|baseline|cap|clip(?!PathU)|color|dominant|fill|flood|font|glyph(?!R)|horiz|image|letter|lighting|marker(?!H|W|U)|overline|paint|pointer|shape|stop|strikethrough|stroke|text(?!L)|transform|underline|unicode|units|v|vector|vert|word|writing|x(?!C))[A-Z]/, Lv = typeof document < "u", Uv = function(t) {
  return (typeof Symbol < "u" && typeof Symbol() == "symbol" ? /fil|che|rad/i : /fil|che|ra/i).test(t);
};
xe.prototype.isReactComponent = {}, ["componentWillMount", "componentWillReceiveProps", "componentWillUpdate"].forEach(function(t) {
  Object.defineProperty(xe.prototype, t, { configurable: !0, get: function() {
    return this["UNSAFE_" + t];
  }, set: function(e) {
    Object.defineProperty(this, t, { configurable: !0, writable: !0, value: e });
  } });
});
var bc = N.event;
function Vv() {
}
function Wv() {
  return this.cancelBubble;
}
function $v() {
  return this.defaultPrevented;
}
N.event = function(t) {
  return bc && (t = bc(t)), t.persist = Vv, t.isPropagationStopped = Wv, t.isDefaultPrevented = $v, t.nativeEvent = t;
};
var Nc = { configurable: !0, get: function() {
  return this.class;
} }, Mc = N.vnode;
N.vnode = function(t) {
  var e = t.type, n = t.props, r = n;
  if (typeof e == "string") {
    var i = e.indexOf("-") === -1;
    for (var l in r = {}, n) {
      var s = n[l];
      Lv && l === "children" && e === "noscript" || l === "value" && "defaultValue" in n && s == null || (l === "defaultValue" && "value" in n && n.value == null ? l = "value" : l === "download" && s === !0 ? s = "" : /ondoubleclick/i.test(l) ? l = "ondblclick" : /^onchange(textarea|input)/i.test(l + e) && !Uv(n.type) ? l = "oninput" : /^onfocus$/i.test(l) ? l = "onfocusin" : /^onblur$/i.test(l) ? l = "onfocusout" : /^on(Ani|Tra|Tou|BeforeInp|Compo)/.test(l) ? l = l.toLowerCase() : i && Fv.test(l) ? l = l.replace(/[A-Z0-9]/g, "-$&").toLowerCase() : s === null && (s = void 0), /^oninput$/i.test(l) && (l = l.toLowerCase(), r[l] && (l = "oninputCapture")), r[l] = s);
    }
    e == "select" && r.multiple && Array.isArray(r.value) && (r.value = Sl(n.children).forEach(function(o) {
      o.props.selected = r.value.indexOf(o.props.value) != -1;
    })), e == "select" && r.defaultValue != null && (r.value = Sl(n.children).forEach(function(o) {
      o.props.selected = r.multiple ? r.defaultValue.indexOf(o.props.value) != -1 : r.defaultValue == o.props.value;
    })), t.props = r, n.class != n.className && (Nc.enumerable = "className" in n, n.className != null && (r.class = n.className), Object.defineProperty(r, "className", Nc));
  }
  t.$$typeof = Bv, Mc && Mc(t);
};
var Ic = N.__r;
N.__r = function(t) {
  Ic && Ic(t), t.__c;
};
const Oc = /* @__PURE__ */ new Set();
function Yh(t) {
  Oc.has(t) || (Oc.add(t), console.warn(t + " Consider upgrading to FullCalendar v7: https://fullcalendar.io/docs/upgrading-from-v6"));
}
const Qv = "This plugin is from FullCalendar v6, but your calendar is v7 (the current version). Fix: import plugins from your v7 package, e.g. import dayGridPlugin from '@fullcalendar/react/daygrid', then uninstall @fullcalendar/core, @fullcalendar/daygrid and the other v6 packages. Don't downgrade to v6.", Zh = [], Ho = /* @__PURE__ */ new Map();
function Ua(t) {
  Zh.push(t), Ho.forEach((e) => {
    Kh(e, t);
  });
}
function Gv(t) {
  t.isConnected && // sometimes true if SSR system simulates DOM
  t.getRootNode && qh(t.getRootNode());
}
function qh(t) {
  let e = Ho.get(t);
  if (!e || !e.isConnected) {
    if (e = t.querySelector("style[data-fullcalendar]"), !e) {
      const n = t.nodeType === 9, r = n ? t : t.ownerDocument;
      e = r.createElement("style"), e.setAttribute("data-fullcalendar", "");
      const i = Zv();
      i && (e.nonce = i);
      const l = n ? r.head : t, s = n ? l.querySelector("script,link[rel=stylesheet],link[as=style],style") : l.firstChild;
      l.insertBefore(e, s);
    }
    Ho.set(t, e), Yv(e);
  }
}
function Yv(t) {
  for (const e of Zh)
    Kh(t, e);
}
function Kh(t, e) {
  const { sheet: n } = t;
  if (!n) {
    Yh("FullCalendar could not inject its styles, possibly because of a Content Security Policy. v7 distributes plain CSS files instead of injecting styles.");
    return;
  }
  const r = n.cssRules.length;
  e.split("}").forEach((i, l) => {
    i = i.trim(), i && n.insertRule(i + "}", r + l);
  });
}
let xs;
function Zv() {
  return xs === void 0 && (xs = qv()), xs;
}
function qv() {
  try {
    const t = document.querySelector('meta[name="csp-nonce"]');
    if (t && t.hasAttribute("content"))
      return t.getAttribute("content");
    const e = document.querySelector("script[nonce]");
    if (e)
      return e.nonce || "";
  } catch {
  }
  return "";
}
typeof document < "u" && qh(document);
var Kv = ':root{--fc-small-font-size:.85em;--fc-page-bg-color:#fff;--fc-neutral-bg-color:hsla(0,0%,82%,.3);--fc-neutral-text-color:grey;--fc-border-color:#ddd;--fc-button-text-color:#fff;--fc-button-bg-color:#2c3e50;--fc-button-border-color:#2c3e50;--fc-button-hover-bg-color:#1e2b37;--fc-button-hover-border-color:#1a252f;--fc-button-active-bg-color:#1a252f;--fc-button-active-border-color:#151e27;--fc-event-bg-color:#3788d8;--fc-event-border-color:#3788d8;--fc-event-text-color:#fff;--fc-event-selected-overlay-color:rgba(0,0,0,.25);--fc-more-link-bg-color:#d0d0d0;--fc-more-link-text-color:inherit;--fc-event-resizer-thickness:8px;--fc-event-resizer-dot-total-width:8px;--fc-event-resizer-dot-border-width:1px;--fc-non-business-color:hsla(0,0%,84%,.3);--fc-bg-event-color:#8fdf82;--fc-bg-event-opacity:0.3;--fc-highlight-color:rgba(188,232,241,.3);--fc-today-bg-color:rgba(255,220,40,.15);--fc-now-indicator-color:red}.fc-not-allowed,.fc-not-allowed .fc-event{cursor:not-allowed}.fc{display:flex;flex-direction:column;font-size:1em}.fc,.fc *,.fc :after,.fc :before{box-sizing:border-box}.fc table{border-collapse:collapse;border-spacing:0;font-size:1em}.fc th{text-align:center}.fc td,.fc th{padding:0;vertical-align:top}.fc a[data-navlink]{cursor:pointer}.fc a[data-navlink]:hover{text-decoration:underline}.fc-direction-ltr{direction:ltr;text-align:left}.fc-direction-rtl{direction:rtl;text-align:right}.fc-theme-standard td,.fc-theme-standard th{border:1px solid var(--fc-border-color)}.fc-liquid-hack td,.fc-liquid-hack th{position:relative}@font-face{font-family:fcicons;font-style:normal;font-weight:400;src:url("data:application/x-font-ttf;charset=utf-8;base64,AAEAAAALAIAAAwAwT1MvMg8SBfAAAAC8AAAAYGNtYXAXVtKNAAABHAAAAFRnYXNwAAAAEAAAAXAAAAAIZ2x5ZgYydxIAAAF4AAAFNGhlYWQUJ7cIAAAGrAAAADZoaGVhB20DzAAABuQAAAAkaG10eCIABhQAAAcIAAAALGxvY2ED4AU6AAAHNAAAABhtYXhwAA8AjAAAB0wAAAAgbmFtZXsr690AAAdsAAABhnBvc3QAAwAAAAAI9AAAACAAAwPAAZAABQAAApkCzAAAAI8CmQLMAAAB6wAzAQkAAAAAAAAAAAAAAAAAAAABEAAAAAAAAAAAAAAAAAAAAABAAADpBgPA/8AAQAPAAEAAAAABAAAAAAAAAAAAAAAgAAAAAAADAAAAAwAAABwAAQADAAAAHAADAAEAAAAcAAQAOAAAAAoACAACAAIAAQAg6Qb//f//AAAAAAAg6QD//f//AAH/4xcEAAMAAQAAAAAAAAAAAAAAAQAB//8ADwABAAAAAAAAAAAAAgAANzkBAAAAAAEAAAAAAAAAAAACAAA3OQEAAAAAAQAAAAAAAAAAAAIAADc5AQAAAAABAWIAjQKeAskAEwAAJSc3NjQnJiIHAQYUFwEWMjc2NCcCnuLiDQ0MJAz/AA0NAQAMJAwNDcni4gwjDQwM/wANIwz/AA0NDCMNAAAAAQFiAI0CngLJABMAACUBNjQnASYiBwYUHwEHBhQXFjI3AZ4BAA0N/wAMJAwNDeLiDQ0MJAyNAQAMIw0BAAwMDSMM4uINIwwNDQAAAAIA4gC3Ax4CngATACcAACUnNzY0JyYiDwEGFB8BFjI3NjQnISc3NjQnJiIPAQYUHwEWMjc2NCcB87e3DQ0MIw3VDQ3VDSMMDQ0BK7e3DQ0MJAzVDQ3VDCQMDQ3zuLcMJAwNDdUNIwzWDAwNIwy4twwkDA0N1Q0jDNYMDA0jDAAAAgDiALcDHgKeABMAJwAAJTc2NC8BJiIHBhQfAQcGFBcWMjchNzY0LwEmIgcGFB8BBwYUFxYyNwJJ1Q0N1Q0jDA0Nt7cNDQwjDf7V1Q0N1QwkDA0Nt7cNDQwkDLfWDCMN1Q0NDCQMt7gMIw0MDNYMIw3VDQ0MJAy3uAwjDQwMAAADAFUAAAOrA1UAMwBoAHcAABMiBgcOAQcOAQcOARURFBYXHgEXHgEXHgEzITI2Nz4BNz4BNz4BNRE0JicuAScuAScuASMFITIWFx4BFx4BFx4BFREUBgcOAQcOAQcOASMhIiYnLgEnLgEnLgE1ETQ2Nz4BNz4BNz4BMxMhMjY1NCYjISIGFRQWM9UNGAwLFQkJDgUFBQUFBQ4JCRULDBgNAlYNGAwLFQkJDgUFBQUFBQ4JCRULDBgN/aoCVgQIBAQHAwMFAQIBAQIBBQMDBwQECAT9qgQIBAQHAwMFAQIBAQIBBQMDBwQECASAAVYRGRkR/qoRGRkRA1UFBAUOCQkVDAsZDf2rDRkLDBUJCA4FBQUFBQUOCQgVDAsZDQJVDRkLDBUJCQ4FBAVVAgECBQMCBwQECAX9qwQJAwQHAwMFAQICAgIBBQMDBwQDCQQCVQUIBAQHAgMFAgEC/oAZEhEZGRESGQAAAAADAFUAAAOrA1UAMwBoAIkAABMiBgcOAQcOAQcOARURFBYXHgEXHgEXHgEzITI2Nz4BNz4BNz4BNRE0JicuAScuAScuASMFITIWFx4BFx4BFx4BFREUBgcOAQcOAQcOASMhIiYnLgEnLgEnLgE1ETQ2Nz4BNz4BNz4BMxMzFRQWMzI2PQEzMjY1NCYrATU0JiMiBh0BIyIGFRQWM9UNGAwLFQkJDgUFBQUFBQ4JCRULDBgNAlYNGAwLFQkJDgUFBQUFBQ4JCRULDBgN/aoCVgQIBAQHAwMFAQIBAQIBBQMDBwQECAT9qgQIBAQHAwMFAQIBAQIBBQMDBwQECASAgBkSEhmAERkZEYAZEhIZgBEZGREDVQUEBQ4JCRUMCxkN/asNGQsMFQkIDgUFBQUFBQ4JCBUMCxkNAlUNGQsMFQkJDgUEBVUCAQIFAwIHBAQIBf2rBAkDBAcDAwUBAgICAgEFAwMHBAMJBAJVBQgEBAcCAwUCAQL+gIASGRkSgBkSERmAEhkZEoAZERIZAAABAOIAjQMeAskAIAAAExcHBhQXFjI/ARcWMjc2NC8BNzY0JyYiDwEnJiIHBhQX4uLiDQ0MJAzi4gwkDA0N4uINDQwkDOLiDCQMDQ0CjeLiDSMMDQ3h4Q0NDCMN4uIMIw0MDOLiDAwNIwwAAAABAAAAAQAAa5n0y18PPPUACwQAAAAAANivOVsAAAAA2K85WwAAAAADqwNVAAAACAACAAAAAAAAAAEAAAPA/8AAAAQAAAAAAAOrAAEAAAAAAAAAAAAAAAAAAAALBAAAAAAAAAAAAAAAAgAAAAQAAWIEAAFiBAAA4gQAAOIEAABVBAAAVQQAAOIAAAAAAAoAFAAeAEQAagCqAOoBngJkApoAAQAAAAsAigADAAAAAAACAAAAAAAAAAAAAAAAAAAAAAAAAA4ArgABAAAAAAABAAcAAAABAAAAAAACAAcAYAABAAAAAAADAAcANgABAAAAAAAEAAcAdQABAAAAAAAFAAsAFQABAAAAAAAGAAcASwABAAAAAAAKABoAigADAAEECQABAA4ABwADAAEECQACAA4AZwADAAEECQADAA4APQADAAEECQAEAA4AfAADAAEECQAFABYAIAADAAEECQAGAA4AUgADAAEECQAKADQApGZjaWNvbnMAZgBjAGkAYwBvAG4Ac1ZlcnNpb24gMS4wAFYAZQByAHMAaQBvAG4AIAAxAC4AMGZjaWNvbnMAZgBjAGkAYwBvAG4Ac2ZjaWNvbnMAZgBjAGkAYwBvAG4Ac1JlZ3VsYXIAUgBlAGcAdQBsAGEAcmZjaWNvbnMAZgBjAGkAYwBvAG4Ac0ZvbnQgZ2VuZXJhdGVkIGJ5IEljb01vb24uAEYAbwBuAHQAIABnAGUAbgBlAHIAYQB0AGUAZAAgAGIAeQAgAEkAYwBvAE0AbwBvAG4ALgAAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=") format("truetype")}.fc-icon{speak:none;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;display:inline-block;font-family:fcicons!important;font-style:normal;font-variant:normal;font-weight:400;height:1em;line-height:1;text-align:center;text-transform:none;-webkit-user-select:none;-moz-user-select:none;user-select:none;width:1em}.fc-icon-chevron-left:before{content:"\\e900"}.fc-icon-chevron-right:before{content:"\\e901"}.fc-icon-chevrons-left:before{content:"\\e902"}.fc-icon-chevrons-right:before{content:"\\e903"}.fc-icon-minus-square:before{content:"\\e904"}.fc-icon-plus-square:before{content:"\\e905"}.fc-icon-x:before{content:"\\e906"}.fc .fc-button{border-radius:0;font-family:inherit;font-size:inherit;line-height:inherit;margin:0;overflow:visible;text-transform:none}.fc .fc-button:focus{outline:1px dotted;outline:5px auto -webkit-focus-ring-color}.fc .fc-button{-webkit-appearance:button}.fc .fc-button:not(:disabled){cursor:pointer}.fc .fc-button{background-color:transparent;border:1px solid transparent;border-radius:.25em;display:inline-block;font-size:1em;font-weight:400;line-height:1.5;padding:.4em .65em;text-align:center;-webkit-user-select:none;-moz-user-select:none;user-select:none;vertical-align:middle}.fc .fc-button:hover{text-decoration:none}.fc .fc-button:focus{box-shadow:0 0 0 .2rem rgba(44,62,80,.25);outline:0}.fc .fc-button:disabled{opacity:.65}.fc .fc-button-primary{background-color:var(--fc-button-bg-color);border-color:var(--fc-button-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:hover{background-color:var(--fc-button-hover-bg-color);border-color:var(--fc-button-hover-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:disabled{background-color:var(--fc-button-bg-color);border-color:var(--fc-button-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:focus{box-shadow:0 0 0 .2rem rgba(76,91,106,.5)}.fc .fc-button-primary:not(:disabled).fc-button-active,.fc .fc-button-primary:not(:disabled):active{background-color:var(--fc-button-active-bg-color);border-color:var(--fc-button-active-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:not(:disabled).fc-button-active:focus,.fc .fc-button-primary:not(:disabled):active:focus{box-shadow:0 0 0 .2rem rgba(76,91,106,.5)}.fc .fc-button .fc-icon{font-size:1.5em;vertical-align:middle}.fc .fc-button-group{display:inline-flex;position:relative;vertical-align:middle}.fc .fc-button-group>.fc-button{flex:1 1 auto;position:relative}.fc .fc-button-group>.fc-button.fc-button-active,.fc .fc-button-group>.fc-button:active,.fc .fc-button-group>.fc-button:focus,.fc .fc-button-group>.fc-button:hover{z-index:1}.fc-direction-ltr .fc-button-group>.fc-button:not(:first-child){border-bottom-left-radius:0;border-top-left-radius:0;margin-left:-1px}.fc-direction-ltr .fc-button-group>.fc-button:not(:last-child){border-bottom-right-radius:0;border-top-right-radius:0}.fc-direction-rtl .fc-button-group>.fc-button:not(:first-child){border-bottom-right-radius:0;border-top-right-radius:0;margin-right:-1px}.fc-direction-rtl .fc-button-group>.fc-button:not(:last-child){border-bottom-left-radius:0;border-top-left-radius:0}.fc .fc-toolbar{align-items:center;display:flex;justify-content:space-between}.fc .fc-toolbar.fc-header-toolbar{margin-bottom:1.5em}.fc .fc-toolbar.fc-footer-toolbar{margin-top:1.5em}.fc .fc-toolbar-title{font-size:1.75em;margin:0}.fc-direction-ltr .fc-toolbar>*>:not(:first-child){margin-left:.75em}.fc-direction-rtl .fc-toolbar>*>:not(:first-child){margin-right:.75em}.fc-direction-rtl .fc-toolbar-ltr{flex-direction:row-reverse}.fc .fc-scroller{-webkit-overflow-scrolling:touch;position:relative}.fc .fc-scroller-liquid{height:100%}.fc .fc-scroller-liquid-absolute{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-scroller-harness{direction:ltr;overflow:hidden;position:relative}.fc .fc-scroller-harness-liquid{height:100%}.fc-direction-rtl .fc-scroller-harness>.fc-scroller{direction:rtl}.fc-theme-standard .fc-scrollgrid{border:1px solid var(--fc-border-color)}.fc .fc-scrollgrid,.fc .fc-scrollgrid table{table-layout:fixed;width:100%}.fc .fc-scrollgrid table{border-left-style:hidden;border-right-style:hidden;border-top-style:hidden}.fc .fc-scrollgrid{border-bottom-width:0;border-collapse:separate;border-right-width:0}.fc .fc-scrollgrid-liquid{height:100%}.fc .fc-scrollgrid-section,.fc .fc-scrollgrid-section table,.fc .fc-scrollgrid-section>td{height:1px}.fc .fc-scrollgrid-section-liquid>td{height:100%}.fc .fc-scrollgrid-section>*{border-left-width:0;border-top-width:0}.fc .fc-scrollgrid-section-footer>*,.fc .fc-scrollgrid-section-header>*{border-bottom-width:0}.fc .fc-scrollgrid-section-body table,.fc .fc-scrollgrid-section-footer table{border-bottom-style:hidden}.fc .fc-scrollgrid-section-sticky>*{background:var(--fc-page-bg-color);position:sticky;z-index:3}.fc .fc-scrollgrid-section-header.fc-scrollgrid-section-sticky>*{top:0}.fc .fc-scrollgrid-section-footer.fc-scrollgrid-section-sticky>*{bottom:0}.fc .fc-scrollgrid-sticky-shim{height:1px;margin-bottom:-1px}.fc-sticky{position:sticky}.fc .fc-view-harness{flex-grow:1;position:relative}.fc .fc-view-harness-active>.fc-view{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-col-header-cell-cushion{display:inline-block;padding:2px 4px}.fc .fc-bg-event,.fc .fc-highlight,.fc .fc-non-business{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-non-business{background:var(--fc-non-business-color)}.fc .fc-bg-event{background:var(--fc-bg-event-color);opacity:var(--fc-bg-event-opacity)}.fc .fc-bg-event .fc-event-title{font-size:var(--fc-small-font-size);font-style:italic;margin:.5em}.fc .fc-highlight{background:var(--fc-highlight-color)}.fc .fc-cell-shaded,.fc .fc-day-disabled{background:var(--fc-neutral-bg-color)}a.fc-event,a.fc-event:hover{text-decoration:none}.fc-event.fc-event-draggable,.fc-event[href]{cursor:pointer}.fc-event .fc-event-main{position:relative;z-index:2}.fc-event-dragging:not(.fc-event-selected){opacity:.75}.fc-event-dragging.fc-event-selected{box-shadow:0 2px 7px rgba(0,0,0,.3)}.fc-event .fc-event-resizer{display:none;position:absolute;z-index:4}.fc-event-selected .fc-event-resizer,.fc-event:hover .fc-event-resizer{display:block}.fc-event-selected .fc-event-resizer{background:var(--fc-page-bg-color);border-color:inherit;border-radius:calc(var(--fc-event-resizer-dot-total-width)/2);border-style:solid;border-width:var(--fc-event-resizer-dot-border-width);height:var(--fc-event-resizer-dot-total-width);width:var(--fc-event-resizer-dot-total-width)}.fc-event-selected .fc-event-resizer:before{bottom:-20px;content:"";left:-20px;position:absolute;right:-20px;top:-20px}.fc-event-selected,.fc-event:focus{box-shadow:0 2px 5px rgba(0,0,0,.2)}.fc-event-selected:before,.fc-event:focus:before{bottom:0;content:"";left:0;position:absolute;right:0;top:0;z-index:3}.fc-event-selected:after,.fc-event:focus:after{background:var(--fc-event-selected-overlay-color);bottom:-1px;content:"";left:-1px;position:absolute;right:-1px;top:-1px;z-index:1}.fc-h-event{background-color:var(--fc-event-bg-color);border:1px solid var(--fc-event-border-color);display:block}.fc-h-event .fc-event-main{color:var(--fc-event-text-color)}.fc-h-event .fc-event-main-frame{display:flex}.fc-h-event .fc-event-time{flex-shrink:0;max-width:100%;overflow:hidden}.fc-h-event .fc-event-title-container{flex-grow:1;flex-shrink:1;min-width:0}.fc-h-event .fc-event-title{display:inline-block;left:0;max-width:100%;overflow:hidden;right:0;vertical-align:top}.fc-h-event.fc-event-selected:before{bottom:-10px;top:-10px}.fc-direction-ltr .fc-daygrid-block-event:not(.fc-event-start),.fc-direction-rtl .fc-daygrid-block-event:not(.fc-event-end){border-bottom-left-radius:0;border-left-width:0;border-top-left-radius:0}.fc-direction-ltr .fc-daygrid-block-event:not(.fc-event-end),.fc-direction-rtl .fc-daygrid-block-event:not(.fc-event-start){border-bottom-right-radius:0;border-right-width:0;border-top-right-radius:0}.fc-h-event:not(.fc-event-selected) .fc-event-resizer{bottom:0;top:0;width:var(--fc-event-resizer-thickness)}.fc-direction-ltr .fc-h-event:not(.fc-event-selected) .fc-event-resizer-start,.fc-direction-rtl .fc-h-event:not(.fc-event-selected) .fc-event-resizer-end{cursor:w-resize;left:calc(var(--fc-event-resizer-thickness)*-.5)}.fc-direction-ltr .fc-h-event:not(.fc-event-selected) .fc-event-resizer-end,.fc-direction-rtl .fc-h-event:not(.fc-event-selected) .fc-event-resizer-start{cursor:e-resize;right:calc(var(--fc-event-resizer-thickness)*-.5)}.fc-h-event.fc-event-selected .fc-event-resizer{margin-top:calc(var(--fc-event-resizer-dot-total-width)*-.5);top:50%}.fc-direction-ltr .fc-h-event.fc-event-selected .fc-event-resizer-start,.fc-direction-rtl .fc-h-event.fc-event-selected .fc-event-resizer-end{left:calc(var(--fc-event-resizer-dot-total-width)*-.5)}.fc-direction-ltr .fc-h-event.fc-event-selected .fc-event-resizer-end,.fc-direction-rtl .fc-h-event.fc-event-selected .fc-event-resizer-start{right:calc(var(--fc-event-resizer-dot-total-width)*-.5)}.fc .fc-popover{box-shadow:0 2px 6px rgba(0,0,0,.15);position:absolute;z-index:9999}.fc .fc-popover-header{align-items:center;display:flex;flex-direction:row;justify-content:space-between;padding:3px 4px}.fc .fc-popover-title{margin:0 2px}.fc .fc-popover-close{cursor:pointer;font-size:1.1em;opacity:.65}.fc-theme-standard .fc-popover{background:var(--fc-page-bg-color);border:1px solid var(--fc-border-color)}.fc-theme-standard .fc-popover-header{background:var(--fc-neutral-bg-color)}';
Ua(Kv);
class Va {
  constructor(e) {
    this.drainedOption = e, this.isRunning = !1, this.isDirty = !1, this.pauseDepths = {}, this.timeoutId = 0;
  }
  request(e) {
    this.isDirty = !0, this.isPaused() || (this.clearTimeout(), e == null ? this.tryDrain() : this.timeoutId = setTimeout(
      // NOT OPTIMAL! TODO: look at debounce
      this.tryDrain.bind(this),
      e
    ));
  }
  pause(e = "") {
    let { pauseDepths: n } = this;
    n[e] = (n[e] || 0) + 1, this.clearTimeout();
  }
  resume(e = "", n) {
    let { pauseDepths: r } = this;
    e in r && (n ? delete r[e] : (r[e] -= 1, r[e] <= 0 && delete r[e]), this.tryDrain());
  }
  isPaused() {
    return Object.keys(this.pauseDepths).length;
  }
  tryDrain() {
    if (!this.isRunning && !this.isPaused()) {
      for (this.isRunning = !0; this.isDirty; )
        this.isDirty = !1, this.drained();
      this.isRunning = !1;
    }
  }
  clear() {
    this.clearTimeout(), this.isDirty = !1, this.pauseDepths = {};
  }
  clearTimeout() {
    this.timeoutId && (clearTimeout(this.timeoutId), this.timeoutId = 0);
  }
  drained() {
    this.drainedOption && this.drainedOption();
  }
}
function Xv(t) {
  t.parentNode && t.parentNode.removeChild(t);
}
function lt(t, e) {
  if (t.closest)
    return t.closest(e);
  if (!document.documentElement.contains(t))
    return null;
  do {
    if (Jv(t, e))
      return t;
    t = t.parentElement || t.parentNode;
  } while (t !== null && t.nodeType === 1);
  return null;
}
function Jv(t, e) {
  return (t.matches || t.matchesSelector || t.msMatchesSelector).call(t, e);
}
function ey(t, e) {
  let n = t instanceof HTMLElement ? [t] : t, r = [];
  for (let i = 0; i < n.length; i += 1) {
    let l = n[i].querySelectorAll(e);
    for (let s = 0; s < l.length; s += 1)
      r.push(l[s]);
  }
  return r;
}
const ty = /(top|left|right|bottom|width|height)$/i;
function ny(t, e) {
  for (let n in e)
    Xh(t, n, e[n]);
}
function Xh(t, e, n) {
  n == null ? t.style[e] = "" : typeof n == "number" && ty.test(e) ? t.style[e] = `${n}px` : t.style[e] = n;
}
function ry(t) {
  var e, n;
  return (n = (e = t.composedPath) === null || e === void 0 ? void 0 : e.call(t)[0]) !== null && n !== void 0 ? n : t.target;
}
let Pc = 0;
function Ot() {
  return Pc += 1, "fc-dom-" + Pc;
}
function iy(t, e) {
  return (n) => {
    let r = lt(n.target, t);
    r && e.call(r, n, r);
  };
}
function Jh(t, e, n, r) {
  let i = iy(n, r);
  return t.addEventListener(e, i), () => {
    t.removeEventListener(e, i);
  };
}
function ly(t, e, n, r) {
  let i;
  return Jh(t, "mouseover", e, (l, s) => {
    if (s !== i) {
      i = s, n(l, s);
      let o = (a) => {
        i = null, r(a, s), s.removeEventListener("mouseleave", o);
      };
      s.addEventListener("mouseleave", o);
    }
  });
}
function ep(t) {
  return Object.assign({ onClick: t }, tp(t));
}
function tp(t) {
  return {
    tabIndex: 0,
    onKeyDown(e) {
      (e.key === "Enter" || e.key === " ") && (t(e), e.preventDefault());
    }
  };
}
let zc = 0;
function pn() {
  return zc += 1, String(zc);
}
function sy(t) {
  let e = [], n = [], r, i;
  for (typeof t == "string" ? n = t.split(/\s*,\s*/) : typeof t == "function" ? n = [t] : Array.isArray(t) && (n = t), r = 0; r < n.length; r += 1)
    i = n[r], typeof i == "string" ? e.push(i.charAt(0) === "-" ? { field: i.substring(1), order: -1 } : { field: i, order: 1 }) : typeof i == "function" && e.push({ func: i });
  return e;
}
function oy(t, e, n) {
  let r, i;
  for (r = 0; r < n.length; r += 1)
    if (i = ay(t, e, n[r]), i)
      return i;
  return 0;
}
function ay(t, e, n) {
  return n.func ? n.func(t, e) : uy(t[n.field], e[n.field]) * (n.order || 1);
}
function uy(t, e) {
  return !t && !e ? 0 : e == null ? -1 : t == null ? 1 : typeof t == "string" || typeof e == "string" ? String(t).localeCompare(String(e)) : t - e;
}
function Ts(t, e) {
  let n = String(t);
  return "000".substr(0, e - n.length) + n;
}
function Cr(t, e, n) {
  return typeof t == "function" ? t(...e) : typeof t == "string" ? e.reduce((r, i, l) => r.replace("$" + l, i || ""), t) : n;
}
function bs(t) {
  return t % 1 === 0;
}
function cy(t) {
  let e = t.querySelector(".fc-scrollgrid-shrink-frame"), n = t.querySelector(".fc-scrollgrid-shrink-cushion");
  if (!e)
    throw new Error("needs fc-scrollgrid-shrink-frame className");
  if (!n)
    throw new Error("needs fc-scrollgrid-shrink-cushion className");
  return t.getBoundingClientRect().width - e.getBoundingClientRect().width + // the cell padding+border
  n.getBoundingClientRect().width;
}
const dy = /^(-?)(?:(\d+)\.)?(\d+):(\d\d)(?::(\d\d)(?:\.(\d\d\d))?)?/;
function B(t, e) {
  return typeof t == "string" ? fy(t) : typeof t == "object" && t ? jc(t) : typeof t == "number" ? jc({ [e || "milliseconds"]: t }) : null;
}
function fy(t) {
  let e = dy.exec(t);
  if (e) {
    let n = e[1] ? -1 : 1;
    return {
      years: 0,
      months: 0,
      days: n * (e[2] ? parseInt(e[2], 10) : 0),
      milliseconds: n * ((e[3] ? parseInt(e[3], 10) : 0) * 60 * 60 * 1e3 + // hours
      (e[4] ? parseInt(e[4], 10) : 0) * 60 * 1e3 + // minutes
      (e[5] ? parseInt(e[5], 10) : 0) * 1e3 + // seconds
      (e[6] ? parseInt(e[6], 10) : 0))
    };
  }
  return null;
}
function jc(t) {
  let e = {
    years: t.years || t.year || 0,
    months: t.months || t.month || 0,
    days: t.days || t.day || 0,
    milliseconds: (t.hours || t.hour || 0) * 60 * 60 * 1e3 + // hours
    (t.minutes || t.minute || 0) * 60 * 1e3 + // minutes
    (t.seconds || t.second || 0) * 1e3 + // seconds
    (t.milliseconds || t.millisecond || t.ms || 0)
    // ms
  }, n = t.weeks || t.week;
  return n && (e.days += n * 7, e.specifiedWeeks = !0), e;
}
function hy(t, e) {
  return t.years === e.years && t.months === e.months && t.days === e.days && t.milliseconds === e.milliseconds;
}
function py(t, e) {
  return {
    years: t.years - e.years,
    months: t.months - e.months,
    days: t.days - e.days,
    milliseconds: t.milliseconds - e.milliseconds
  };
}
function gy(t) {
  return Hn(t) / 365;
}
function my(t) {
  return Hn(t) / 30;
}
function Hn(t) {
  return Qr(t) / 864e5;
}
function Qr(t) {
  return t.years * (365 * 864e5) + t.months * (30 * 864e5) + t.days * 864e5 + t.milliseconds;
}
function Bo(t) {
  let e = t.milliseconds;
  if (e) {
    if (e % 1e3 !== 0)
      return { unit: "millisecond", value: e };
    if (e % (1e3 * 60) !== 0)
      return { unit: "second", value: e / 1e3 };
    if (e % (1e3 * 60 * 60) !== 0)
      return { unit: "minute", value: e / (1e3 * 60) };
    if (e)
      return { unit: "hour", value: e / (1e3 * 60 * 60) };
  }
  return t.days ? t.specifiedWeeks && t.days % 7 === 0 ? { unit: "week", value: t.days / 7 } : { unit: "day", value: t.days } : t.months ? { unit: "month", value: t.months } : t.years ? { unit: "year", value: t.years } : { unit: "millisecond", value: 0 };
}
function pt(t, e, n) {
  if (t === e)
    return !0;
  let r = t.length, i;
  if (r !== e.length)
    return !1;
  for (i = 0; i < r; i += 1)
    if (!(n ? n(t[i], e[i]) : t[i] === e[i]))
      return !1;
  return !0;
}
const vy = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
function Hc(t, e) {
  let n = _t(t);
  return n[2] += e * 7, Ae(n);
}
function ne(t, e) {
  let n = _t(t);
  return n[2] += e, Ae(n);
}
function Ht(t, e) {
  let n = _t(t);
  return n[6] += e, Ae(n);
}
function yy(t, e) {
  return gn(t, e) / 7;
}
function gn(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60 * 60 * 24);
}
function Ey(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60 * 60);
}
function wy(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60);
}
function Ay(t, e) {
  return (e.valueOf() - t.valueOf()) / 1e3;
}
function Sy(t, e) {
  let n = G(t), r = G(e);
  return {
    years: 0,
    months: 0,
    days: Math.round(gn(n, r)),
    milliseconds: e.valueOf() - r.valueOf() - (t.valueOf() - n.valueOf())
  };
}
function Cy(t, e) {
  let n = Cl(t, e);
  return n !== null && n % 7 === 0 ? n / 7 : null;
}
function Cl(t, e) {
  return kt(t) === kt(e) ? Math.round(gn(t, e)) : null;
}
function G(t) {
  return Ae([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate()
  ]);
}
function _y(t) {
  return Ae([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours()
  ]);
}
function ky(t) {
  return Ae([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours(),
    t.getUTCMinutes()
  ]);
}
function Dy(t) {
  return Ae([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours(),
    t.getUTCMinutes(),
    t.getUTCSeconds()
  ]);
}
function Ry(t, e, n) {
  let r = t.getUTCFullYear(), i = Ns(t, r, e, n);
  if (i < 1)
    return Ns(t, r - 1, e, n);
  let l = Ns(t, r + 1, e, n);
  return l >= 1 ? Math.min(i, l) : i;
}
function Ns(t, e, n, r) {
  let i = Ae([e, 0, 1 + xy(e, n, r)]), l = G(t), s = Math.round(gn(i, l));
  return Math.floor(s / 7) + 1;
}
function xy(t, e, n) {
  let r = 7 + e - n;
  return -((7 + Ae([t, 0, r]).getUTCDay() - e) % 7) + r - 1;
}
function Bc(t) {
  return [
    t.getFullYear(),
    t.getMonth(),
    t.getDate(),
    t.getHours(),
    t.getMinutes(),
    t.getSeconds(),
    t.getMilliseconds()
  ];
}
function Fc(t) {
  return new Date(
    t[0],
    t[1] || 0,
    t[2] == null ? 1 : t[2],
    // day of month
    t[3] || 0,
    t[4] || 0,
    t[5] || 0
  );
}
function _t(t) {
  return [
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours(),
    t.getUTCMinutes(),
    t.getUTCSeconds(),
    t.getUTCMilliseconds()
  ];
}
function Ae(t) {
  return t.length === 1 && (t = t.concat([0])), new Date(Date.UTC(...t));
}
function np(t) {
  return !isNaN(t.valueOf());
}
function kt(t) {
  return t.getUTCHours() * 1e3 * 60 * 60 + t.getUTCMinutes() * 1e3 * 60 + t.getUTCSeconds() * 1e3 + t.getUTCMilliseconds();
}
function Ty(t, e, n = !1) {
  let r = t.toISOString();
  return r = r.replace(".000", ""), n && (r = r.replace("T00:00:00Z", "")), r.length > 10 && (e == null ? r = r.replace("Z", "") : e !== 0 && (r = r.replace("Z", Wa(e, !0)))), r;
}
function ei(t) {
  return t.toISOString().replace(/T.*$/, "");
}
function by(t) {
  return t.toISOString().match(/^\d{4}-\d{2}/)[0];
}
function Wa(t, e = !1) {
  let n = t < 0 ? "-" : "+", r = Math.abs(t), i = Math.floor(r / 60), l = Math.round(r % 60);
  return e ? `${n + Ts(i, 2)}:${Ts(l, 2)}` : `GMT${n}${i}${l ? `:${Ts(l, 2)}` : ""}`;
}
function z(t, e, n) {
  let r, i;
  return function(...l) {
    if (!r)
      i = t.apply(this, l);
    else if (!pt(r, l)) {
      let s = t.apply(this, l);
      (!e || !e(s, i)) && (i = s);
    }
    return r = l, i;
  };
}
function $i(t, e, n) {
  let r, i;
  return (l) => (r ? Be(r, l) || (i = t.call(this, l)) : i = t.call(this, l), r = l, i);
}
const Ms = {
  week: 3,
  separator: 9,
  omitZeroMinute: 9,
  meridiem: 9,
  omitCommas: 9
}, _l = {
  timeZoneName: 7,
  era: 6,
  year: 5,
  month: 4,
  day: 2,
  weekday: 2,
  hour: 1,
  minute: 1,
  second: 1
}, ki = /\s*([ap])\.?m\.?/i, Ny = /,/g, My = /\s+/g, Iy = /\u200e/g, Oy = /UTC|GMT/;
class Py {
  constructor(e) {
    let n = {}, r = {}, i = 9;
    for (let l in e)
      l in Ms ? (r[l] = e[l], Ms[l] < 9 && (i = Math.min(Ms[l], i))) : (n[l] = e[l], l in _l && (i = Math.min(_l[l], i)));
    this.standardDateProps = n, this.extendedSettings = r, this.smallestUnitNum = i, this.buildFormattingFunc = z(Lc);
  }
  format(e, n) {
    return this.buildFormattingFunc(this.standardDateProps, this.extendedSettings, n)(e);
  }
  formatRange(e, n, r, i) {
    let { standardDateProps: l, extendedSettings: s } = this, o = Ly(e.marker, n.marker, r.calendarSystem);
    if (!o)
      return this.format(e, r);
    let a = o;
    a > 1 && // the two dates are different in a way that's larger scale than time
    (l.year === "numeric" || l.year === "2-digit") && (l.month === "numeric" || l.month === "2-digit") && (l.day === "numeric" || l.day === "2-digit") && (a = 1);
    let u = this.format(e, r), c = this.format(n, r);
    if (u === c)
      return u;
    let d = Uy(l, a), f = Lc(d, s, r), h = f(e), m = f(n), E = Vy(u, h, c, m), S = s.separator || i || r.defaultSeparator || "";
    return E ? E.before + h + S + m + E.after : u + S + c;
  }
  getSmallestUnit() {
    switch (this.smallestUnitNum) {
      case 7:
      case 6:
      case 5:
        return "year";
      case 4:
        return "month";
      case 3:
        return "week";
      case 2:
        return "day";
      default:
        return "time";
    }
  }
}
function Lc(t, e, n) {
  let r = Object.keys(t).length;
  return r === 1 && t.timeZoneName === "short" ? (i) => Wa(i.timeZoneOffset) : r === 0 && e.week ? (i) => Fy(n.computeWeekNumber(i.marker), n.weekText, n.weekTextLong, n.locale, e.week) : zy(t, e, n);
}
function zy(t, e, n) {
  t = Object.assign({}, t), e = Object.assign({}, e), jy(t, e), t.timeZone = "UTC";
  let r = new Intl.DateTimeFormat(n.locale.codes, t), i;
  if (e.omitZeroMinute) {
    let l = Object.assign({}, t);
    delete l.minute, i = new Intl.DateTimeFormat(n.locale.codes, l);
  }
  return (l) => {
    let { marker: s } = l, o;
    i && !s.getUTCMinutes() ? o = i : o = r;
    let a = o.format(s);
    return Hy(a, l, t, e, n);
  };
}
function jy(t, e) {
  t.timeZoneName && (t.hour || (t.hour = "2-digit"), t.minute || (t.minute = "2-digit")), t.timeZoneName === "long" && (t.timeZoneName = "short"), e.omitZeroMinute && (t.second || t.millisecond) && delete e.omitZeroMinute;
}
function Hy(t, e, n, r, i) {
  return t = t.replace(Iy, ""), n.timeZoneName === "short" && (t = By(t, i.timeZone === "UTC" || e.timeZoneOffset == null ? "UTC" : (
    // important to normalize for IE, which does "GMT"
    Wa(e.timeZoneOffset)
  ))), r.omitCommas && (t = t.replace(Ny, "").trim()), r.omitZeroMinute && (t = t.replace(":00", "")), r.meridiem === !1 ? t = t.replace(ki, "").trim() : r.meridiem === "narrow" ? t = t.replace(ki, (l, s) => s.toLocaleLowerCase()) : r.meridiem === "short" ? t = t.replace(ki, (l, s) => `${s.toLocaleLowerCase()}m`) : r.meridiem === "lowercase" && (t = t.replace(ki, (l) => l.toLocaleLowerCase())), t = t.replace(My, " "), t = t.trim(), t;
}
function By(t, e) {
  let n = !1;
  return t = t.replace(Oy, () => (n = !0, e)), n || (t += ` ${e}`), t;
}
function Fy(t, e, n, r, i) {
  let l = [];
  return i === "long" ? l.push(n) : (i === "short" || i === "narrow") && l.push(e), (i === "long" || i === "short") && l.push(" "), l.push(r.simpleNumberFormat.format(t)), r.options.direction === "rtl" && l.reverse(), l.join("");
}
function Ly(t, e, n) {
  return n.getMarkerYear(t) !== n.getMarkerYear(e) ? 5 : n.getMarkerMonth(t) !== n.getMarkerMonth(e) ? 4 : n.getMarkerDay(t) !== n.getMarkerDay(e) ? 2 : kt(t) !== kt(e) ? 1 : 0;
}
function Uy(t, e) {
  let n = {};
  for (let r in t)
    (!(r in _l) || // not a date part prop (like timeZone)
    _l[r] <= e) && (n[r] = t[r]);
  return n;
}
function Vy(t, e, n, r) {
  let i = 0;
  for (; i < t.length; ) {
    let l = t.indexOf(e, i);
    if (l === -1)
      break;
    let s = t.substr(0, l);
    i = l + e.length;
    let o = t.substr(i), a = 0;
    for (; a < n.length; ) {
      let u = n.indexOf(r, a);
      if (u === -1)
        break;
      let c = n.substr(0, u);
      a = u + r.length;
      let d = n.substr(a);
      if (s === c && o === d)
        return {
          before: s,
          after: o
        };
    }
  }
  return null;
}
function Uc(t, e) {
  let n = e.markerToArray(t.marker);
  return {
    marker: t.marker,
    timeZoneOffset: t.timeZoneOffset,
    array: n,
    year: n[0],
    month: n[1],
    day: n[2],
    hour: n[3],
    minute: n[4],
    second: n[5],
    millisecond: n[6]
  };
}
function kl(t, e, n, r) {
  let i = Uc(t, n.calendarSystem), l = e ? Uc(e, n.calendarSystem) : null;
  return {
    date: i,
    start: i,
    end: l,
    timeZone: n.timeZone,
    localeCodes: n.locale.codes,
    defaultSeparator: r || n.defaultSeparator
  };
}
class Wy {
  constructor(e) {
    this.cmdStr = e;
  }
  format(e, n, r) {
    return n.cmdFormatter(this.cmdStr, kl(e, null, n, r));
  }
  formatRange(e, n, r, i) {
    return r.cmdFormatter(this.cmdStr, kl(e, n, r, i));
  }
}
class $y {
  constructor(e) {
    this.func = e;
  }
  format(e, n, r) {
    return this.func(kl(e, null, n, r));
  }
  formatRange(e, n, r, i) {
    return this.func(kl(e, n, r, i));
  }
}
function te(t) {
  return typeof t == "object" && t ? new Py(t) : typeof t == "string" ? new Wy(t) : typeof t == "function" ? new $y(t) : null;
}
const Vc = {
  navLinkDayClick: w,
  navLinkWeekClick: w,
  duration: B,
  bootstrapFontAwesome: w,
  buttonIcons: w,
  customButtons: w,
  defaultAllDayEventDuration: B,
  defaultTimedEventDuration: B,
  nextDayThreshold: B,
  scrollTime: B,
  scrollTimeReset: Boolean,
  slotMinTime: B,
  slotMaxTime: B,
  dayPopoverFormat: te,
  slotDuration: B,
  snapDuration: B,
  headerToolbar: w,
  footerToolbar: w,
  defaultRangeSeparator: String,
  titleRangeSeparator: String,
  forceEventDuration: Boolean,
  dayHeaders: Boolean,
  dayHeaderFormat: te,
  dayHeaderClassNames: w,
  dayHeaderContent: w,
  dayHeaderDidMount: w,
  dayHeaderWillUnmount: w,
  dayCellClassNames: w,
  dayCellContent: w,
  dayCellDidMount: w,
  dayCellWillUnmount: w,
  initialView: String,
  aspectRatio: Number,
  weekends: Boolean,
  weekNumberCalculation: w,
  weekNumbers: Boolean,
  weekNumberClassNames: w,
  weekNumberContent: w,
  weekNumberDidMount: w,
  weekNumberWillUnmount: w,
  editable: Boolean,
  viewClassNames: w,
  viewDidMount: w,
  viewWillUnmount: w,
  nowIndicator: Boolean,
  nowIndicatorSnap: w,
  nowIndicatorClassNames: w,
  nowIndicatorContent: w,
  nowIndicatorDidMount: w,
  nowIndicatorWillUnmount: w,
  showNonCurrentDates: Boolean,
  lazyFetching: Boolean,
  startParam: String,
  endParam: String,
  timeZoneParam: String,
  timeZone: String,
  locales: w,
  locale: w,
  themeSystem: String,
  dragRevertDuration: Number,
  dragScroll: Boolean,
  allDayMaintainDuration: Boolean,
  unselectAuto: Boolean,
  dropAccept: w,
  eventOrder: sy,
  eventOrderStrict: Boolean,
  handleWindowResize: Boolean,
  windowResizeDelay: Number,
  longPressDelay: Number,
  eventDragMinDistance: Number,
  expandRows: Boolean,
  height: w,
  contentHeight: w,
  direction: String,
  weekNumberFormat: te,
  eventResizableFromStart: Boolean,
  displayEventTime: Boolean,
  displayEventEnd: Boolean,
  weekText: String,
  weekTextLong: String,
  progressiveEventRendering: Boolean,
  businessHours: w,
  initialDate: w,
  now: w,
  eventDataTransform: w,
  stickyHeaderDates: w,
  stickyFooterScrollbar: w,
  viewHeight: w,
  defaultAllDay: Boolean,
  eventSourceFailure: w,
  eventSourceSuccess: w,
  eventDisplay: String,
  eventStartEditable: Boolean,
  eventDurationEditable: Boolean,
  eventOverlap: w,
  eventConstraint: w,
  eventAllow: w,
  eventBackgroundColor: String,
  eventBorderColor: String,
  eventTextColor: String,
  eventColor: String,
  eventClassNames: w,
  eventContent: w,
  eventDidMount: w,
  eventWillUnmount: w,
  selectConstraint: w,
  selectOverlap: w,
  selectAllow: w,
  droppable: Boolean,
  unselectCancel: String,
  slotLabelFormat: w,
  slotLaneClassNames: w,
  slotLaneContent: w,
  slotLaneDidMount: w,
  slotLaneWillUnmount: w,
  slotLabelClassNames: w,
  slotLabelContent: w,
  slotLabelDidMount: w,
  slotLabelWillUnmount: w,
  dayMaxEvents: w,
  dayMaxEventRows: w,
  dayMinWidth: Number,
  slotLabelInterval: B,
  allDayText: String,
  allDayClassNames: w,
  allDayContent: w,
  allDayDidMount: w,
  allDayWillUnmount: w,
  slotMinWidth: Number,
  navLinks: Boolean,
  eventTimeFormat: te,
  rerenderDelay: Number,
  moreLinkText: w,
  moreLinkHint: w,
  selectMinDistance: Number,
  selectable: Boolean,
  selectLongPressDelay: Number,
  eventLongPressDelay: Number,
  selectMirror: Boolean,
  eventMaxStack: Number,
  eventMinHeight: Number,
  eventMinWidth: Number,
  eventShortHeight: Number,
  slotEventOverlap: Boolean,
  plugins: w,
  firstDay: Number,
  dayCount: Number,
  dateAlignment: String,
  dateIncrement: B,
  hiddenDays: w,
  fixedWeekCount: Boolean,
  validRange: w,
  visibleRange: w,
  titleFormat: w,
  eventInteractive: Boolean,
  // only used by list-view, but languages define the value, so we need it in base options
  noEventsText: String,
  viewHint: w,
  navLinkHint: w,
  closeHint: String,
  timeHint: String,
  eventHint: String,
  moreLinkClick: w,
  moreLinkClassNames: w,
  moreLinkContent: w,
  moreLinkDidMount: w,
  moreLinkWillUnmount: w,
  monthStartFormat: te,
  // for connectors
  // (can't be part of plugin system b/c must be provided at runtime)
  handleCustomRendering: w,
  customRenderingMetaMap: w,
  customRenderingReplaces: Boolean
}, _r = {
  eventDisplay: "auto",
  defaultRangeSeparator: " - ",
  titleRangeSeparator: " – ",
  defaultTimedEventDuration: "01:00:00",
  defaultAllDayEventDuration: { day: 1 },
  forceEventDuration: !1,
  nextDayThreshold: "00:00:00",
  dayHeaders: !0,
  initialView: "",
  aspectRatio: 1.35,
  headerToolbar: {
    start: "title",
    center: "",
    end: "today prev,next"
  },
  weekends: !0,
  weekNumbers: !1,
  weekNumberCalculation: "local",
  editable: !1,
  nowIndicator: !1,
  scrollTime: "06:00:00",
  scrollTimeReset: !0,
  slotMinTime: "00:00:00",
  slotMaxTime: "24:00:00",
  showNonCurrentDates: !0,
  lazyFetching: !0,
  startParam: "start",
  endParam: "end",
  timeZoneParam: "timeZone",
  timeZone: "local",
  locales: [],
  locale: "",
  themeSystem: "standard",
  dragRevertDuration: 500,
  dragScroll: !0,
  allDayMaintainDuration: !1,
  unselectAuto: !0,
  dropAccept: "*",
  eventOrder: "start,-duration,allDay,title",
  dayPopoverFormat: { month: "long", day: "numeric", year: "numeric" },
  handleWindowResize: !0,
  windowResizeDelay: 100,
  longPressDelay: 1e3,
  eventDragMinDistance: 5,
  expandRows: !1,
  navLinks: !1,
  selectable: !1,
  eventMinHeight: 15,
  eventMinWidth: 30,
  eventShortHeight: 30,
  monthStartFormat: { month: "long", day: "numeric" },
  nowIndicatorSnap: "auto"
}, Wc = {
  datesSet: w,
  eventsSet: w,
  eventAdd: w,
  eventChange: w,
  eventRemove: w,
  windowResize: w,
  eventClick: w,
  eventMouseEnter: w,
  eventMouseLeave: w,
  select: w,
  unselect: w,
  loading: w,
  // internal
  _unmount: w,
  _beforeprint: w,
  _afterprint: w,
  _noEventDrop: w,
  _noEventResize: w,
  _resize: w,
  _scrollRequest: w
}, $c = {
  buttonText: w,
  buttonHints: w,
  views: w,
  plugins: w,
  initialEvents: w,
  events: w,
  eventSources: w
}, Zt = {
  headerToolbar: qt,
  footerToolbar: qt,
  buttonText: qt,
  buttonHints: qt,
  buttonIcons: qt,
  dateIncrement: qt,
  plugins: ur,
  events: ur,
  eventSources: ur,
  resources: ur,
  // otherwise, an equal-but-new value, like from a React rerender, rebuilds the date profile (#7069)
  validRange: Qc,
  visibleRange: Qc,
  hiddenDays: ur
};
function qt(t, e) {
  return typeof t == "object" && typeof e == "object" && t && e ? Be(t, e) : t === e;
}
function ur(t, e) {
  return Array.isArray(t) && Array.isArray(e) ? pt(t, e) : t === e;
}
function Qc(t, e) {
  return typeof t == "object" && typeof e == "object" && t && e ? Be(t, e, Qy) : t === e;
}
function Qy(t, e) {
  return t instanceof Date && e instanceof Date ? t.valueOf() === e.valueOf() : Array.isArray(t) && Array.isArray(e) ? pt(t, e) : t === e;
}
const Gy = {
  type: String,
  component: w,
  buttonText: String,
  buttonTextKey: String,
  dateProfileGeneratorClass: w,
  usesMinMaxTime: Boolean,
  classNames: w,
  content: w,
  didMount: w,
  willUnmount: w
};
function Is(t) {
  return Qa(t, Zt);
}
function $a(t, e) {
  let n = {}, r = {};
  for (let i in e)
    i in t && (n[i] = e[i](t[i]));
  for (let i in t)
    i in e || (r[i] = t[i]);
  return { refined: n, extra: r };
}
function w(t) {
  return t;
}
const { hasOwnProperty: Dl } = Object.prototype;
function Qa(t, e) {
  let n = {};
  if (e) {
    for (let r in e)
      if (e[r] === qt) {
        let i = [];
        for (let l = t.length - 1; l >= 0; l -= 1) {
          let s = t[l][r];
          if (typeof s == "object" && s)
            i.unshift(s);
          else if (s !== void 0) {
            n[r] = s;
            break;
          }
        }
        i.length && (n[r] = Qa(i));
      }
  }
  for (let r = t.length - 1; r >= 0; r -= 1) {
    let i = t[r];
    for (let l in i)
      l in n || (n[l] = i[l]);
  }
  return n;
}
function Zn(t, e) {
  let n = {};
  for (let r in t)
    e(t[r], r) && (n[r] = t[r]);
  return n;
}
function ti(t, e) {
  let n = {};
  for (let r in t)
    n[r] = e(t[r], r);
  return n;
}
function rp(t) {
  let e = {};
  for (let n of t)
    e[n] = !0;
  return e;
}
function Ga(t) {
  let e = [];
  for (let n in t)
    e.push(t[n]);
  return e;
}
function Be(t, e, n) {
  if (t === e)
    return !0;
  for (let r in t)
    if (Dl.call(t, r) && !(r in e))
      return !1;
  for (let r in e)
    if (Dl.call(e, r) && !(n ? n(t[r], e[r]) : t[r] === e[r]))
      return !1;
  return !0;
}
const Yy = /^on[A-Z]/;
function Zy(t, e) {
  const n = qy(t, e);
  for (let r of n)
    if (!Yy.test(r))
      return !1;
  return !0;
}
function qy(t, e) {
  let n = [];
  for (let r in t)
    Dl.call(t, r) && (r in e || n.push(r));
  for (let r in e)
    Dl.call(e, r) && t[r] !== e[r] && n.push(r);
  return n;
}
function Os(t, e, n = {}) {
  if (t === e)
    return !0;
  for (let r in e)
    if (!(r in t && Ky(t[r], e[r], n[r]))) return !1;
  for (let r in t)
    if (!(r in e))
      return !1;
  return !0;
}
function Ky(t, e, n) {
  return t === e || n === !0 ? !0 : n ? n(t, e) : !1;
}
function Xy(t, e = 0, n, r = 1) {
  let i = [];
  n == null && (n = Object.keys(t).length);
  for (let l = e; l < n; l += r) {
    let s = t[l];
    s !== void 0 && i.push(s);
  }
  return i;
}
let ip = {};
function Jy(t, e) {
  ip[t] = e;
}
function eE(t) {
  return new ip[t]();
}
class tE {
  getMarkerYear(e) {
    return e.getUTCFullYear();
  }
  getMarkerMonth(e) {
    return e.getUTCMonth();
  }
  getMarkerDay(e) {
    return e.getUTCDate();
  }
  arrayToMarker(e) {
    return Ae(e);
  }
  markerToArray(e) {
    return _t(e);
  }
}
Jy("gregory", tE);
const nE = /^\s*(\d{4})(-?(\d{2})(-?(\d{2})([T ](\d{2}):?(\d{2})(:?(\d{2})(\.(\d+))?)?(Z|(([-+])(\d{2})(:?(\d{2}))?))?)?)?)?$/;
function rE(t) {
  let e = nE.exec(t);
  if (e) {
    let n = new Date(Date.UTC(Number(e[1]), e[3] ? Number(e[3]) - 1 : 0, Number(e[5] || 1), Number(e[7] || 0), Number(e[8] || 0), Number(e[10] || 0), e[12] ? +`0.${e[12]}` * 1e3 : 0));
    if (np(n)) {
      let r = null;
      return e[13] && (r = (e[15] === "-" ? -1 : 1) * (Number(e[16] || 0) * 60 + Number(e[18] || 0))), {
        marker: n,
        isTimeUnspecified: !e[6],
        timeZoneOffset: r
      };
    }
  }
  return null;
}
class iE {
  constructor(e) {
    let n = this.timeZone = e.timeZone, r = n !== "local" && n !== "UTC";
    e.namedTimeZoneImpl && r && (this.namedTimeZoneImpl = new e.namedTimeZoneImpl(n)), this.canComputeOffset = !!(!r || this.namedTimeZoneImpl), this.calendarSystem = eE(e.calendarSystem), this.locale = e.locale, this.weekDow = e.locale.week.dow, this.weekDoy = e.locale.week.doy, e.weekNumberCalculation === "ISO" && (this.weekDow = 1, this.weekDoy = 4), typeof e.firstDay == "number" && (this.weekDow = e.firstDay), typeof e.weekNumberCalculation == "function" && (this.weekNumberFunc = e.weekNumberCalculation), this.weekText = e.weekText != null ? e.weekText : e.locale.options.weekText, this.weekTextLong = (e.weekTextLong != null ? e.weekTextLong : e.locale.options.weekTextLong) || this.weekText, this.cmdFormatter = e.cmdFormatter, this.defaultSeparator = e.defaultSeparator;
  }
  // Creating / Parsing
  createMarker(e) {
    let n = this.createMarkerMeta(e);
    return n === null ? null : n.marker;
  }
  createNowMarker() {
    return this.canComputeOffset ? this.timestampToMarker((/* @__PURE__ */ new Date()).valueOf()) : Ae(Bc(/* @__PURE__ */ new Date()));
  }
  createMarkerMeta(e) {
    if (typeof e == "string")
      return this.parse(e);
    let n = null;
    return typeof e == "number" ? n = this.timestampToMarker(e) : e instanceof Date ? (e = e.valueOf(), isNaN(e) || (n = this.timestampToMarker(e))) : Array.isArray(e) && (n = Ae(e)), n === null || !np(n) ? null : { marker: n, isTimeUnspecified: !1, forcedTzo: null };
  }
  parse(e) {
    let n = rE(e);
    if (n === null)
      return null;
    let { marker: r } = n, i = null;
    return n.timeZoneOffset !== null && (this.canComputeOffset ? r = this.timestampToMarker(r.valueOf() - n.timeZoneOffset * 60 * 1e3) : i = n.timeZoneOffset), { marker: r, isTimeUnspecified: n.isTimeUnspecified, forcedTzo: i };
  }
  // Accessors
  getYear(e) {
    return this.calendarSystem.getMarkerYear(e);
  }
  getMonth(e) {
    return this.calendarSystem.getMarkerMonth(e);
  }
  getDay(e) {
    return this.calendarSystem.getMarkerDay(e);
  }
  // Adding / Subtracting
  add(e, n) {
    let r = this.calendarSystem.markerToArray(e);
    return r[0] += n.years, r[1] += n.months, r[2] += n.days, r[6] += n.milliseconds, this.calendarSystem.arrayToMarker(r);
  }
  subtract(e, n) {
    let r = this.calendarSystem.markerToArray(e);
    return r[0] -= n.years, r[1] -= n.months, r[2] -= n.days, r[6] -= n.milliseconds, this.calendarSystem.arrayToMarker(r);
  }
  addYears(e, n) {
    let r = this.calendarSystem.markerToArray(e);
    return r[0] += n, this.calendarSystem.arrayToMarker(r);
  }
  addMonths(e, n) {
    let r = this.calendarSystem.markerToArray(e);
    return r[1] += n, this.calendarSystem.arrayToMarker(r);
  }
  // Diffing Whole Units
  diffWholeYears(e, n) {
    let { calendarSystem: r } = this;
    return kt(e) === kt(n) && r.getMarkerDay(e) === r.getMarkerDay(n) && r.getMarkerMonth(e) === r.getMarkerMonth(n) ? r.getMarkerYear(n) - r.getMarkerYear(e) : null;
  }
  diffWholeMonths(e, n) {
    let { calendarSystem: r } = this;
    return kt(e) === kt(n) && r.getMarkerDay(e) === r.getMarkerDay(n) ? r.getMarkerMonth(n) - r.getMarkerMonth(e) + (r.getMarkerYear(n) - r.getMarkerYear(e)) * 12 : null;
  }
  // Range / Duration
  greatestWholeUnit(e, n) {
    let r = this.diffWholeYears(e, n);
    return r !== null ? { unit: "year", value: r } : (r = this.diffWholeMonths(e, n), r !== null ? { unit: "month", value: r } : (r = Cy(e, n), r !== null ? { unit: "week", value: r } : (r = Cl(e, n), r !== null ? { unit: "day", value: r } : (r = Ey(e, n), bs(r) ? { unit: "hour", value: r } : (r = wy(e, n), bs(r) ? { unit: "minute", value: r } : (r = Ay(e, n), bs(r) ? { unit: "second", value: r } : { unit: "millisecond", value: n.valueOf() - e.valueOf() }))))));
  }
  countDurationsBetween(e, n, r) {
    let i;
    return r.years && (i = this.diffWholeYears(e, n), i !== null) ? i / gy(r) : r.months && (i = this.diffWholeMonths(e, n), i !== null) ? i / my(r) : r.days && (i = Cl(e, n), i !== null) ? i / Hn(r) : (n.valueOf() - e.valueOf()) / Qr(r);
  }
  // Start-Of
  // these DON'T return zoned-dates. only UTC start-of dates
  startOf(e, n) {
    return n === "year" ? this.startOfYear(e) : n === "month" ? this.startOfMonth(e) : n === "week" ? this.startOfWeek(e) : n === "day" ? G(e) : n === "hour" ? _y(e) : n === "minute" ? ky(e) : n === "second" ? Dy(e) : null;
  }
  startOfYear(e) {
    return this.calendarSystem.arrayToMarker([
      this.calendarSystem.getMarkerYear(e)
    ]);
  }
  startOfMonth(e) {
    return this.calendarSystem.arrayToMarker([
      this.calendarSystem.getMarkerYear(e),
      this.calendarSystem.getMarkerMonth(e)
    ]);
  }
  startOfWeek(e) {
    return this.calendarSystem.arrayToMarker([
      this.calendarSystem.getMarkerYear(e),
      this.calendarSystem.getMarkerMonth(e),
      e.getUTCDate() - (e.getUTCDay() - this.weekDow + 7) % 7
    ]);
  }
  // Week Number
  computeWeekNumber(e) {
    return this.weekNumberFunc ? this.weekNumberFunc(this.toDate(e)) : Ry(e, this.weekDow, this.weekDoy);
  }
  // TODO: choke on timeZoneName: long
  format(e, n, r = {}) {
    return n.format({
      marker: e,
      timeZoneOffset: r.forcedTzo != null ? r.forcedTzo : this.offsetForMarker(e)
    }, this);
  }
  formatRange(e, n, r, i = {}) {
    return i.isEndExclusive && (n = Ht(n, -1)), r.formatRange({
      marker: e,
      timeZoneOffset: i.forcedStartTzo != null ? i.forcedStartTzo : this.offsetForMarker(e)
    }, {
      marker: n,
      timeZoneOffset: i.forcedEndTzo != null ? i.forcedEndTzo : this.offsetForMarker(n)
    }, this, i.defaultSeparator);
  }
  /*
  DUMB: the omitTime arg is dumb. if we omit the time, we want to omit the timezone offset. and if we do that,
  might as well use buildIsoString or some other util directly
  */
  formatIso(e, n = {}) {
    let r = null;
    return n.omitTimeZoneOffset || (n.forcedTzo != null ? r = n.forcedTzo : r = this.offsetForMarker(e)), Ty(e, r, n.omitTime);
  }
  // TimeZone
  timestampToMarker(e) {
    return this.timeZone === "local" ? Ae(Bc(new Date(e))) : this.timeZone === "UTC" || !this.namedTimeZoneImpl ? new Date(e) : Ae(this.namedTimeZoneImpl.timestampToArray(e));
  }
  offsetForMarker(e) {
    return this.timeZone === "local" ? -Fc(_t(e)).getTimezoneOffset() : this.timeZone === "UTC" ? 0 : this.namedTimeZoneImpl ? this.namedTimeZoneImpl.offsetForArray(_t(e)) : null;
  }
  // Conversion
  toDate(e, n) {
    return this.timeZone === "local" ? Fc(_t(e)) : this.timeZone === "UTC" ? new Date(e.valueOf()) : this.namedTimeZoneImpl ? new Date(e.valueOf() - this.namedTimeZoneImpl.offsetForArray(_t(e)) * 1e3 * 60) : new Date(e.valueOf() - (n || 0));
  }
}
class ni {
  constructor(e) {
    this.iconOverrideOption && this.setIconOverride(e[this.iconOverrideOption]);
  }
  setIconOverride(e) {
    let n, r;
    if (typeof e == "object" && e) {
      n = Object.assign({}, this.iconClasses);
      for (r in e)
        n[r] = this.applyIconOverridePrefix(e[r]);
      this.iconClasses = n;
    } else e === !1 && (this.iconClasses = {});
  }
  applyIconOverridePrefix(e) {
    let n = this.iconOverridePrefix;
    return n && e.indexOf(n) !== 0 && (e = n + e), e;
  }
  getClass(e) {
    return this.classes[e] || "";
  }
  getIconClass(e, n) {
    let r;
    return n && this.rtlIconClasses ? r = this.rtlIconClasses[e] || this.iconClasses[e] : r = this.iconClasses[e], r ? `${this.baseIconClass} ${r}` : "";
  }
  getCustomButtonIconClass(e) {
    let n;
    return this.iconOverrideCustomButtonOption && (n = e[this.iconOverrideCustomButtonOption], n) ? `${this.baseIconClass} ${this.applyIconOverridePrefix(n)}` : "";
  }
}
ni.prototype.classes = {};
ni.prototype.iconClasses = {};
ni.prototype.baseIconClass = "";
ni.prototype.iconOverridePrefix = "";
function Rl(t) {
  t();
  let e = N.debounceRendering, n = [];
  function r(i) {
    n.push(i);
  }
  for (N.debounceRendering = r, $r(y(lE, {}), document.createElement("div")); n.length; )
    n.shift()();
  N.debounceRendering = e;
}
class lE extends xe {
  render() {
    return y("div", {});
  }
  componentDidMount() {
    this.setState({});
  }
}
function lp(t) {
  let e = Nv(t), n = e.Provider;
  return e.Provider = function() {
    let r = !this.getChildContext, i = n.apply(this, arguments);
    if (r) {
      let l = [];
      this.shouldComponentUpdate = (s) => {
        this.props.value !== s.value && l.forEach((o) => {
          o.context = s.value, o.forceUpdate();
        });
      }, this.sub = (s) => {
        l.push(s);
        let o = s.componentWillUnmount;
        s.componentWillUnmount = () => {
          l.splice(l.indexOf(s), 1), o && o.call(s);
        };
      };
    }
    return i;
  }, e;
}
class sE {
  constructor(e, n, r, i) {
    this.execFunc = e, this.emitter = n, this.scrollTime = r, this.scrollTimeReset = i, this.handleScrollRequest = (l) => {
      this.queuedRequest = Object.assign({}, this.queuedRequest || {}, l), this.drain();
    }, n.on("_scrollRequest", this.handleScrollRequest), this.fireInitialScroll();
  }
  detach() {
    this.emitter.off("_scrollRequest", this.handleScrollRequest);
  }
  update(e) {
    e && this.scrollTimeReset ? this.fireInitialScroll() : this.drain();
  }
  fireInitialScroll() {
    this.handleScrollRequest({
      time: this.scrollTime
    });
  }
  drain() {
    this.queuedRequest && this.execFunc(this.queuedRequest) && (this.queuedRequest = null);
  }
}
const mn = lp({});
function oE(t, e, n, r, i, l, s, o, a, u, c, d, f, h) {
  return {
    dateEnv: i,
    nowManager: l,
    options: n,
    pluginHooks: o,
    emitter: c,
    dispatch: a,
    getCurrentData: u,
    calendarApi: d,
    viewSpec: t,
    viewApi: e,
    dateProfileGenerator: r,
    theme: s,
    isRtl: n.direction === "rtl",
    addResizeHandler(m) {
      c.on("_resize", m);
    },
    removeResizeHandler(m) {
      c.off("_resize", m);
    },
    createScrollResponder(m) {
      return new sE(m, c, B(n.scrollTime), n.scrollTimeReset);
    },
    registerInteractiveComponent: f,
    unregisterInteractiveComponent: h
  };
}
class vn extends xe {
  // debug: boolean
  shouldComponentUpdate(e, n) {
    return !Os(
      this.props,
      e,
      this.propEquality
      /*, this.debug */
    ) || !Os(
      this.state,
      n,
      this.stateEquality
      /*, this.debug */
    );
  }
  // HACK for freakin' React StrictMode
  safeSetState(e) {
    Os(this.state, Object.assign(Object.assign({}, this.state), e), this.stateEquality) || this.setState(e);
  }
}
vn.addPropsEquality = aE;
vn.addStateEquality = uE;
vn.contextType = mn;
vn.prototype.propEquality = {};
vn.prototype.stateEquality = {};
class W extends vn {
}
W.contextType = mn;
function aE(t) {
  let e = Object.create(this.prototype.propEquality);
  Object.assign(e, t), this.prototype.propEquality = e;
}
function uE(t) {
  let e = Object.create(this.prototype.stateEquality);
  Object.assign(e, t), this.prototype.stateEquality = e;
}
function nt(t, e) {
  typeof t == "function" ? t(e) : t && (t.current = e);
}
class Ya extends W {
  constructor() {
    super(...arguments), this.id = pn(), this.queuedDomNodes = [], this.currentDomNodes = [], this.handleEl = (e) => {
      const { options: n } = this.context, { generatorName: r } = this.props;
      (!n.customRenderingReplaces || !Fo(r, n)) && this.updateElRef(e);
    }, this.updateElRef = (e) => {
      this.props.elRef && nt(this.props.elRef, e);
    };
  }
  render() {
    const { props: e, context: n } = this, { options: r } = n, { customGenerator: i, defaultGenerator: l, renderProps: s } = e, o = sp(e, [], this.handleEl);
    let a = !1, u, c = [], d;
    if (i != null) {
      const f = typeof i == "function" ? i(s, y) : i;
      if (f === !0)
        a = !0;
      else {
        const h = f && typeof f == "object";
        h && "html" in f ? o.dangerouslySetInnerHTML = { __html: f.html } : h && "domNodes" in f ? c = Array.prototype.slice.call(f.domNodes) : (h ? Nh(f) : typeof f != "function") ? u = f : d = f;
      }
    } else
      a = !Fo(e.generatorName, r);
    return a && l && (u = l(s)), this.queuedDomNodes = c, this.currentGeneratorMeta = d, y(e.elTag, o, u);
  }
  componentDidMount() {
    this.applyQueueudDomNodes(), this.triggerCustomRendering(!0);
  }
  componentDidUpdate() {
    this.applyQueueudDomNodes(), this.triggerCustomRendering(!0);
  }
  componentWillUnmount() {
    this.triggerCustomRendering(!1);
  }
  triggerCustomRendering(e) {
    var n;
    const { props: r, context: i } = this, { handleCustomRendering: l, customRenderingMetaMap: s } = i.options;
    if (l) {
      const o = (n = this.currentGeneratorMeta) !== null && n !== void 0 ? n : s == null ? void 0 : s[r.generatorName];
      o && l(Object.assign(Object.assign({
        id: this.id,
        isActive: e,
        containerEl: this.base,
        reportNewContainerEl: this.updateElRef,
        // front-end framework tells us about new container els
        generatorMeta: o
      }, r), { elClasses: (r.elClasses || []).filter(cE) }));
    }
  }
  applyQueueudDomNodes() {
    const { queuedDomNodes: e, currentDomNodes: n } = this, r = this.base;
    if (!pt(e, n)) {
      n.forEach(Xv);
      for (let i of e)
        r.appendChild(i);
      this.currentDomNodes = e;
    }
  }
}
Ya.addPropsEquality({
  elClasses: pt,
  elStyle: Be,
  elAttrs: Zy,
  renderProps: Be
});
function Fo(t, e) {
  var n;
  return !!(e.handleCustomRendering && t && (!((n = e.customRenderingMetaMap) === null || n === void 0) && n[t]));
}
function sp(t, e, n) {
  const r = Object.assign(Object.assign({}, t.elAttrs), { ref: n });
  return (t.elClasses || e) && (r.className = (t.elClasses || []).concat(e || []).concat(r.className || []).filter(Boolean).join(" ")), t.elStyle && (r.style = t.elStyle), r;
}
function cE(t) {
  return !!t;
}
const op = lp(0);
class Fe extends xe {
  constructor() {
    super(...arguments), this.InnerContent = dE.bind(void 0, this), this.handleEl = (e) => {
      this.el = e, this.props.elRef && (nt(this.props.elRef, e), e && this.didMountMisfire && this.componentDidMount());
    };
  }
  render() {
    const { props: e } = this, n = fE(e.classNameGenerator, e.renderProps);
    if (e.children) {
      const r = sp(e, n, this.handleEl), i = e.children(this.InnerContent, e.renderProps, r);
      return e.elTag ? y(e.elTag, r, i) : i;
    } else
      return y(Ya, Object.assign(Object.assign({}, e), { elRef: this.handleEl, elTag: e.elTag || "div", elClasses: (e.elClasses || []).concat(n), renderId: this.context }));
  }
  componentDidMount() {
    var e, n;
    this.el ? (n = (e = this.props).didMount) === null || n === void 0 || n.call(e, Object.assign(Object.assign({}, this.props.renderProps), { el: this.el })) : this.didMountMisfire = !0;
  }
  componentWillUnmount() {
    var e, n;
    (n = (e = this.props).willUnmount) === null || n === void 0 || n.call(e, Object.assign(Object.assign({}, this.props.renderProps), { el: this.el }));
  }
}
Fe.contextType = op;
function dE(t, e) {
  const n = t.props;
  return y(Ya, Object.assign({ renderProps: n.renderProps, generatorName: n.generatorName, customGenerator: n.customGenerator, defaultGenerator: n.defaultGenerator, renderId: t.context }, e));
}
function fE(t, e) {
  const n = typeof t == "function" ? t(e) : t || [];
  return typeof n == "string" ? [n] : n;
}
class Lo extends W {
  render() {
    let { props: e, context: n } = this, { options: r } = n, i = { view: n.viewApi };
    return y(Fe, { elRef: e.elRef, elTag: e.elTag || "div", elAttrs: e.elAttrs, elClasses: [
      ...ap(e.viewSpec),
      ...e.elClasses || []
    ], elStyle: e.elStyle, renderProps: i, classNameGenerator: r.viewClassNames, generatorName: void 0, didMount: r.viewDidMount, willUnmount: r.viewWillUnmount }, () => e.children);
  }
}
function ap(t) {
  return [
    `fc-${t.type}-view`,
    "fc-view"
  ];
}
function hE(t, e) {
  let n = null, r = null;
  return t.start && (n = e.createMarker(t.start)), t.end && (r = e.createMarker(t.end)), !n && !r || n && r && r < n ? null : { start: n, end: r };
}
function Gc(t, e) {
  let n = [], { start: r } = e, i, l;
  for (t.sort(pE), i = 0; i < t.length; i += 1)
    l = t[i], l.start > r && n.push({ start: r, end: l.start }), l.end > r && (r = l.end);
  return r < e.end && n.push({ start: r, end: e.end }), n;
}
function pE(t, e) {
  return t.start.valueOf() - e.start.valueOf();
}
function cn(t, e) {
  let { start: n, end: r } = t, i = null;
  return e.start !== null && (n === null ? n = e.start : n = new Date(Math.max(n.valueOf(), e.start.valueOf()))), e.end != null && (r === null ? r = e.end : r = new Date(Math.min(r.valueOf(), e.end.valueOf()))), (n === null || r === null || n < r) && (i = { start: n, end: r }), i;
}
function gE(t, e) {
  return (t.end === null || e.start === null || t.end > e.start) && (t.start === null || e.end === null || t.start < e.end);
}
function Pt(t, e) {
  return (t.start === null || e >= t.start) && (t.end === null || e < t.end);
}
function mE(t, e) {
  return e.start != null && t < e.start ? e.start : e.end != null && t >= e.end ? new Date(e.end.valueOf() - 1) : t;
}
function up(t) {
  let e = Math.floor(gn(t.start, t.end)) || 1, n = G(t.start), r = ne(n, e);
  return { start: n, end: r };
}
function Za(t, e = B(0)) {
  let n = null, r = null;
  if (t.end) {
    r = G(t.end);
    let i = t.end.valueOf() - r.valueOf();
    i && i >= Qr(e) && (r = ne(r, 1));
  }
  return t.start && (n = G(t.start), r && r <= n && (r = ne(n, 1))), { start: n, end: r };
}
function vE(t) {
  let e = Za(t);
  return gn(e.start, e.end) > 1;
}
function Di(t, e, n, r) {
  return r === "year" ? B(n.diffWholeYears(t, e), "year") : r === "month" ? B(n.diffWholeMonths(t, e), "month") : Sy(t, e);
}
class cp {
  constructor(e) {
    this.props = e, this.initHiddenDays();
  }
  /* Date Range Computation
  ------------------------------------------------------------------------------------------------------------------*/
  // Builds a structure with info about what the dates/ranges will be for the "prev" view.
  buildPrev(e, n, r) {
    let { dateEnv: i } = this.props, l = i.subtract(
      i.startOf(n, e.currentRangeUnit),
      // important for start-of-month
      e.dateIncrement
    );
    return this.build(l, -1, r);
  }
  // Builds a structure with info about what the dates/ranges will be for the "next" view.
  buildNext(e, n, r) {
    let { dateEnv: i } = this.props, l = i.add(
      i.startOf(n, e.currentRangeUnit),
      // important for start-of-month
      e.dateIncrement
    );
    return this.build(l, 1, r);
  }
  // Builds a structure holding dates/ranges for rendering around the given date.
  // Optional direction param indicates whether the date is being incremented/decremented
  // from its previous value. decremented = -1, incremented = 1 (default).
  build(e, n, r = !0) {
    let { props: i } = this, l, s, o, a, u, c;
    return l = this.buildValidRange(), l = this.trimHiddenDays(l), r && (e = mE(e, l)), s = this.buildCurrentRangeInfo(e, n), o = /^(year|month|week|day)$/.test(s.unit), a = this.buildRenderRange(this.trimHiddenDays(s.range), s.unit, o), a = this.trimHiddenDays(a), u = a, i.showNonCurrentDates || (u = cn(u, s.range)), u = this.adjustActiveRange(u), u = cn(u, l), c = gE(s.range, l), Pt(a, e) || (e = a.start), {
      currentDate: e,
      // constraint for where prev/next operations can go and where events can be dragged/resized to.
      // an object with optional start and end properties.
      validRange: l,
      // range the view is formally responsible for.
      // for example, a month view might have 1st-31st, excluding padded dates
      currentRange: s.range,
      // name of largest unit being displayed, like "month" or "week"
      currentRangeUnit: s.unit,
      isRangeAllDay: o,
      // dates that display events and accept drag-n-drop
      // will be `null` if no dates accept events
      activeRange: u,
      // date range with a rendered skeleton
      // includes not-active days that need some sort of DOM
      renderRange: a,
      // Duration object that denotes the first visible time of any given day
      slotMinTime: i.slotMinTime,
      // Duration object that denotes the exclusive visible end time of any given day
      slotMaxTime: i.slotMaxTime,
      isValid: c,
      // how far the current date will move for a prev/next operation
      dateIncrement: this.buildDateIncrement(s.duration)
      // pass a fallback (might be null) ^
    };
  }
  // Builds an object with optional start/end properties.
  // Indicates the minimum/maximum dates to display.
  // not responsible for trimming hidden days.
  buildValidRange() {
    let e = this.props.validRangeInput, n = typeof e == "function" ? e.call(this.props.calendarApi, this.props.dateEnv.toDate(this.props.nowManager.getDateMarker())) : e;
    return this.refineRange(n) || { start: null, end: null };
  }
  // Builds a structure with info about the "current" range, the range that is
  // highlighted as being the current month for example.
  // See build() for a description of `direction`.
  // Guaranteed to have `range` and `unit` properties. `duration` is optional.
  buildCurrentRangeInfo(e, n) {
    let { props: r } = this, i = null, l = null, s = null, o;
    return r.duration ? (i = r.duration, l = r.durationUnit, s = this.buildRangeFromDuration(e, n, i, l)) : (o = this.props.dayCount) ? (l = "day", s = this.buildRangeFromDayCount(e, n, o)) : (s = this.buildCustomVisibleRange(e)) ? l = r.dateEnv.greatestWholeUnit(s.start, s.end).unit : (i = this.getFallbackDuration(), l = Bo(i).unit, s = this.buildRangeFromDuration(e, n, i, l)), { duration: i, unit: l, range: s };
  }
  getFallbackDuration() {
    return B({ day: 1 });
  }
  // Returns a new activeRange to have time values (un-ambiguate)
  // slotMinTime or slotMaxTime causes the range to expand.
  adjustActiveRange(e) {
    let { dateEnv: n, usesMinMaxTime: r, slotMinTime: i, slotMaxTime: l } = this.props, { start: s, end: o } = e;
    return r && (Hn(i) < 0 && (s = G(s), s = n.add(s, i)), Hn(l) > 1 && (o = G(o), o = ne(o, -1), o = n.add(o, l))), { start: s, end: o };
  }
  // Builds the "current" range when it is specified as an explicit duration.
  // `unit` is the already-computed greatestDurationDenominator unit of duration.
  buildRangeFromDuration(e, n, r, i) {
    let { dateEnv: l, dateAlignment: s } = this.props, o, a, u;
    if (!s) {
      let { dateIncrement: d } = this.props;
      d && Qr(d) < Qr(r) ? s = Bo(d).unit : s = i;
    }
    Hn(r) <= 1 && this.isHiddenDay(o) && (o = this.skipHiddenDays(o, n), o = G(o));
    function c() {
      o = l.startOf(e, s), a = l.add(o, r), u = { start: o, end: a };
    }
    return c(), this.trimHiddenDays(u) || (e = this.skipHiddenDays(e, n), c()), u;
  }
  // Builds the "current" range when a dayCount is specified.
  buildRangeFromDayCount(e, n, r) {
    let { dateEnv: i, dateAlignment: l } = this.props, s = 0, o = e, a;
    l && (o = i.startOf(o, l)), o = G(o), o = this.skipHiddenDays(o, n), a = o;
    do
      a = ne(a, 1), this.isHiddenDay(a) || (s += 1);
    while (s < r);
    return { start: o, end: a };
  }
  // Builds a normalized range object for the "visible" range,
  // which is a way to define the currentRange and activeRange at the same time.
  buildCustomVisibleRange(e) {
    let { props: n } = this, r = n.visibleRangeInput, i = typeof r == "function" ? r.call(n.calendarApi, n.dateEnv.toDate(e)) : r, l = this.refineRange(i);
    return l && (l.start == null || l.end == null) ? null : l;
  }
  // Computes the range that will represent the element/cells for *rendering*,
  // but which may have voided days/times.
  // not responsible for trimming hidden days.
  buildRenderRange(e, n, r) {
    return e;
  }
  // Compute the duration value that should be added/substracted to the current date
  // when a prev/next operation happens.
  buildDateIncrement(e) {
    let { dateIncrement: n } = this.props, r;
    return n || ((r = this.props.dateAlignment) ? B(1, r) : e || B({ days: 1 }));
  }
  refineRange(e) {
    if (e) {
      let n = hE(e, this.props.dateEnv);
      return n && (n = Za(n)), n;
    }
    return null;
  }
  /* Hidden Days
  ------------------------------------------------------------------------------------------------------------------*/
  // Initializes internal variables related to calculating hidden days-of-week
  initHiddenDays() {
    let e = this.props.hiddenDays || [], n = [], r = 0, i;
    for (this.props.weekends === !1 && (e = e.concat([0, 6])), i = 0; i < 7; i += 1)
      (n[i] = e.indexOf(i) !== -1) || (r += 1);
    if (!r)
      throw new Error("invalid hiddenDays");
    this.isHiddenDayHash = n;
  }
  // Remove days from the beginning and end of the range that are computed as hidden.
  // If the whole range is trimmed off, returns null
  trimHiddenDays(e) {
    let { start: n, end: r } = e;
    return n && (n = this.skipHiddenDays(n)), r && (r = this.skipHiddenDays(r, -1, !0)), n == null || r == null || n < r ? { start: n, end: r } : null;
  }
  // Is the current day hidden?
  // `day` is a day-of-week index (0-6), or a Date (used for UTC)
  isHiddenDay(e) {
    return e instanceof Date && (e = e.getUTCDay()), this.isHiddenDayHash[e];
  }
  // Incrementing the current day until it is no longer a hidden day, returning a copy.
  // DOES NOT CONSIDER validRange!
  // If the initial value of `date` is not a hidden day, don't do anything.
  // Pass `isExclusive` as `true` if you are dealing with an end date.
  // `inc` defaults to `1` (increment one day forward each time)
  skipHiddenDays(e, n = 1, r = !1) {
    for (; this.isHiddenDayHash[(e.getUTCDay() + (r ? n : 0) + 7) % 7]; )
      e = ne(e, n);
    return e;
  }
}
function qa(t, e, n, r) {
  return {
    instanceId: pn(),
    defId: t,
    range: e,
    forcedStartTzo: n ?? null,
    forcedEndTzo: r ?? null
  };
}
function yE(t, e, n, r) {
  for (let i = 0; i < r.length; i += 1) {
    let l = r[i].parse(t, n);
    if (l) {
      let { allDay: s } = t;
      return s == null && (s = e, s == null && (s = l.allDayGuess, s == null && (s = !1))), {
        allDay: s,
        duration: l.duration,
        typeData: l.typeData,
        typeId: i
      };
    }
  }
  return null;
}
function ri(t, e, n) {
  let { dateEnv: r, pluginHooks: i, options: l } = n, { defs: s, instances: o } = t;
  o = Zn(o, (a) => !s[a.defId].recurringDef);
  for (let a in s) {
    let u = s[a];
    if (u.recurringDef) {
      let { duration: c } = u.recurringDef;
      c || (c = u.allDay ? l.defaultAllDayEventDuration : l.defaultTimedEventDuration);
      let d = EE(u, c, e, r, i.recurringTypes);
      for (let f of d) {
        let h = qa(a, {
          start: f,
          end: r.add(f, c)
        });
        o[h.instanceId] = h;
      }
    }
  }
  return { defs: s, instances: o };
}
function EE(t, e, n, r, i) {
  let s = i[t.recurringDef.typeId].expand(t.recurringDef.typeData, {
    start: r.subtract(n.start, e),
    end: n.end
  }, r);
  return t.allDay && (s = s.map(G)), s;
}
const Qi = {
  id: String,
  groupId: String,
  title: String,
  url: String,
  interactive: Boolean
}, dp = {
  start: w,
  end: w,
  date: w,
  allDay: Boolean
}, wE = Object.assign(Object.assign(Object.assign({}, Qi), dp), { extendedProps: w });
function fp(t, e, n, r, i = Ka(n), l, s) {
  let { refined: o, extra: a } = hp(t, n, i), u = SE(e, n), c = yE(o, u, n.dateEnv, n.pluginHooks.recurringTypes);
  if (c) {
    let f = Uo(o, a, e ? e.sourceId : "", c.allDay, !!c.duration, n, l);
    return f.recurringDef = {
      typeId: c.typeId,
      typeData: c.typeData,
      duration: c.duration
    }, { def: f, instance: null };
  }
  let d = AE(o, u, n, r);
  if (d) {
    let f = Uo(o, a, e ? e.sourceId : "", d.allDay, d.hasEnd, n, l), h = qa(f.defId, d.range, d.forcedStartTzo, d.forcedEndTzo);
    return s && f.publicId && s[f.publicId] && (h.instanceId = s[f.publicId]), { def: f, instance: h };
  }
  return null;
}
function hp(t, e, n = Ka(e)) {
  return $a(t, n);
}
function Ka(t) {
  return Object.assign(Object.assign(Object.assign({}, xl), wE), t.pluginHooks.eventRefiners);
}
function Uo(t, e, n, r, i, l, s) {
  let o = {
    title: t.title || "",
    groupId: t.groupId || "",
    publicId: t.id || "",
    url: t.url || "",
    recurringDef: null,
    defId: (s && t.id ? s[t.id] : "") || pn(),
    sourceId: n,
    allDay: r,
    hasEnd: i,
    interactive: t.interactive,
    ui: Tl(t, l),
    extendedProps: Object.assign(Object.assign({}, t.extendedProps || {}), e)
  };
  for (let a of l.pluginHooks.eventDefMemberAdders)
    Object.assign(o, a(t));
  return Object.freeze(o.ui.classNames), Object.freeze(o.extendedProps), o;
}
function AE(t, e, n, r) {
  let { allDay: i } = t, l, s = null, o = !1, a, u = null, c = t.start != null ? t.start : t.date;
  if (l = n.dateEnv.createMarkerMeta(c), l)
    s = l.marker;
  else if (!r)
    return null;
  return t.end != null && (a = n.dateEnv.createMarkerMeta(t.end)), i == null && (e != null ? i = e : i = (!l || l.isTimeUnspecified) && (!a || a.isTimeUnspecified)), i && s && (s = G(s)), a && (u = a.marker, i && (u = G(u)), s && u <= s && (u = null)), u ? o = !0 : r || (o = n.options.forceEventDuration || !1, u = n.dateEnv.add(s, i ? n.options.defaultAllDayEventDuration : n.options.defaultTimedEventDuration)), {
    allDay: i,
    hasEnd: o,
    range: { start: s, end: u },
    forcedStartTzo: l ? l.forcedTzo : null,
    forcedEndTzo: a ? a.forcedTzo : null
  };
}
function SE(t, e) {
  let n = null;
  return t && (n = t.defaultAllDay), n == null && (n = e.options.defaultAllDay), n;
}
function Gr(t, e, n, r, i, l) {
  let s = dn(), o = Ka(n);
  for (let a of t) {
    let u = fp(a, e, n, r, o, i, l);
    u && Vo(u, s);
  }
  return s;
}
function Vo(t, e = dn()) {
  return e.defs[t.def.defId] = t.def, t.instance && (e.instances[t.instance.instanceId] = t.instance), e;
}
function CE(t, e) {
  let n = t.instances[e];
  if (n) {
    let r = t.defs[n.defId], i = Ja(t, (l) => _E(r, l));
    return i.defs[r.defId] = r, i.instances[n.instanceId] = n, i;
  }
  return dn();
}
function _E(t, e) {
  return !!(t.groupId && t.groupId === e.groupId);
}
function dn() {
  return { defs: {}, instances: {} };
}
function Xa(t, e) {
  return {
    defs: Object.assign(Object.assign({}, t.defs), e.defs),
    instances: Object.assign(Object.assign({}, t.instances), e.instances)
  };
}
function Ja(t, e) {
  let n = Zn(t.defs, e), r = Zn(t.instances, (i) => n[i.defId]);
  return { defs: n, instances: r };
}
function kE(t, e) {
  let { defs: n, instances: r } = t, i = {}, l = {};
  for (let s in n)
    e.defs[s] || (i[s] = n[s]);
  for (let s in r)
    !e.instances[s] && // not explicitly excluded
    i[r[s].defId] && (l[s] = r[s]);
  return {
    defs: i,
    instances: l
  };
}
function DE(t, e) {
  return Array.isArray(t) ? Gr(t, null, e, !0) : typeof t == "object" && t ? Gr([t], null, e, !0) : t != null ? String(t) : null;
}
function Yc(t) {
  return Array.isArray(t) ? t : typeof t == "string" ? t.split(/\s+/) : [];
}
const xl = {
  display: String,
  editable: Boolean,
  startEditable: Boolean,
  durationEditable: Boolean,
  constraint: w,
  overlap: w,
  allow: w,
  className: Yc,
  classNames: Yc,
  color: String,
  backgroundColor: String,
  borderColor: String,
  textColor: String
}, RE = {
  display: null,
  startEditable: null,
  durationEditable: null,
  constraints: [],
  overlap: null,
  allows: [],
  backgroundColor: "",
  borderColor: "",
  textColor: "",
  classNames: []
};
function Tl(t, e) {
  let n = DE(t.constraint, e);
  return {
    display: t.display || null,
    startEditable: t.startEditable != null ? t.startEditable : t.editable,
    durationEditable: t.durationEditable != null ? t.durationEditable : t.editable,
    constraints: n != null ? [n] : [],
    overlap: t.overlap != null ? t.overlap : null,
    allows: t.allow != null ? [t.allow] : [],
    backgroundColor: t.backgroundColor || t.color || "",
    borderColor: t.borderColor || t.color || "",
    textColor: t.textColor || "",
    classNames: (t.className || []).concat(t.classNames || [])
    // join singular and plural
  };
}
function xE(t) {
  return t.reduce(TE, RE);
}
function TE(t, e) {
  return {
    display: e.display != null ? e.display : t.display,
    startEditable: e.startEditable != null ? e.startEditable : t.startEditable,
    durationEditable: e.durationEditable != null ? e.durationEditable : t.durationEditable,
    constraints: t.constraints.concat(e.constraints),
    overlap: typeof e.overlap == "boolean" ? e.overlap : t.overlap,
    allows: t.allows.concat(e.allows),
    backgroundColor: e.backgroundColor || t.backgroundColor,
    borderColor: e.borderColor || t.borderColor,
    textColor: e.textColor || t.textColor,
    classNames: t.classNames.concat(e.classNames)
  };
}
const bE = {
  id: String,
  defaultAllDay: Boolean,
  url: String,
  format: String,
  events: w,
  eventDataTransform: w,
  // for any network-related sources
  success: w,
  failure: w
};
function pp(t, e, n = gp(e)) {
  let r;
  if (typeof t == "string" ? r = { url: t } : typeof t == "function" || Array.isArray(t) ? r = { events: t } : typeof t == "object" && t && (r = t), r) {
    let { refined: i, extra: l } = $a(r, n), s = NE(i, e);
    if (s)
      return {
        _raw: t,
        isFetching: !1,
        latestFetchId: "",
        fetchRange: null,
        defaultAllDay: i.defaultAllDay,
        eventDataTransform: i.eventDataTransform,
        success: i.success,
        failure: i.failure,
        publicId: i.id || "",
        sourceId: pn(),
        sourceDefId: s.sourceDefId,
        meta: s.meta,
        ui: Tl(i, e),
        extendedProps: l
      };
  }
  return null;
}
function gp(t) {
  return Object.assign(Object.assign(Object.assign({}, xl), bE), t.pluginHooks.eventSourceRefiners);
}
function NE(t, e) {
  let n = e.pluginHooks.eventSourceDefs;
  for (let r = n.length - 1; r >= 0; r -= 1) {
    let l = n[r].parseMeta(t);
    if (l)
      return { sourceDefId: r, meta: l };
  }
  return null;
}
function ME(t, e, n, r, i) {
  switch (e.type) {
    case "RECEIVE_EVENTS":
      return IE(t, n[e.sourceId], e.fetchId, e.fetchRange, e.rawEvents, i);
    case "RESET_RAW_EVENTS":
      return OE(t, n[e.sourceId], e.rawEvents, r.activeRange, i);
    case "ADD_EVENTS":
      return PE(
        t,
        e.eventStore,
        // new ones
        r ? r.activeRange : null,
        i
      );
    case "RESET_EVENTS":
      return e.eventStore;
    case "MERGE_EVENTS":
      return Xa(t, e.eventStore);
    case "PREV":
    case "NEXT":
    case "CHANGE_DATE":
    case "CHANGE_VIEW_TYPE":
      return r ? ri(t, r.activeRange, i) : t;
    case "REMOVE_EVENTS":
      return kE(t, e.eventStore);
    case "REMOVE_EVENT_SOURCE":
      return vp(t, e.sourceId);
    case "REMOVE_ALL_EVENT_SOURCES":
      return Ja(t, (l) => !l.sourceId);
    case "REMOVE_ALL_EVENTS":
      return dn();
    default:
      return t;
  }
}
function IE(t, e, n, r, i, l) {
  if (e && // not already removed
  n === e.latestFetchId) {
    let s = Gr(mp(i, e, l), e, l);
    return r && (s = ri(s, r, l)), Xa(vp(t, e.sourceId), s);
  }
  return t;
}
function OE(t, e, n, r, i) {
  const { defIdMap: l, instanceIdMap: s } = zE(t);
  let o = Gr(mp(n, e, i), e, i, !1, l, s);
  return ri(o, r, i);
}
function mp(t, e, n) {
  let r = n.options.eventDataTransform, i = e ? e.eventDataTransform : null;
  return i && (t = Zc(t, i)), r && (t = Zc(t, r)), t;
}
function Zc(t, e) {
  let n;
  if (!e)
    n = t;
  else {
    n = [];
    for (let r of t) {
      let i = e(r);
      i ? n.push(i) : i == null && n.push(r);
    }
  }
  return n;
}
function PE(t, e, n, r) {
  return n && (e = ri(e, n, r)), Xa(t, e);
}
function qc(t, e, n) {
  let { defs: r } = t, i = ti(t.instances, (l) => r[l.defId].allDay ? l : Object.assign(Object.assign({}, l), { range: {
    start: n.createMarker(e.toDate(l.range.start, l.forcedStartTzo)),
    end: n.createMarker(e.toDate(l.range.end, l.forcedEndTzo))
  }, forcedStartTzo: n.canComputeOffset ? null : l.forcedStartTzo, forcedEndTzo: n.canComputeOffset ? null : l.forcedEndTzo }));
  return { defs: r, instances: i };
}
function vp(t, e) {
  return Ja(t, (n) => n.sourceId !== e);
}
function zE(t) {
  const { defs: e, instances: n } = t, r = {}, i = {};
  for (let l in e) {
    const s = e[l], { publicId: o } = s;
    o && (r[o] = l);
  }
  for (let l in n) {
    const s = n[l], o = e[s.defId], { publicId: a } = o;
    a && (i[a] = l);
  }
  return { defIdMap: r, instanceIdMap: i };
}
class jE {
  constructor() {
    this.handlers = {}, this.thisContext = null;
  }
  setThisContext(e) {
    this.thisContext = e;
  }
  setOptions(e) {
    this.options = e;
  }
  on(e, n) {
    HE(this.handlers, e, n);
  }
  off(e, n) {
    BE(this.handlers, e, n);
  }
  trigger(e, ...n) {
    let r = this.handlers[e] || [], i = this.options && this.options[e], l = [].concat(i || [], r);
    for (let s of l)
      s.apply(this.thisContext, n);
  }
  hasHandlers(e) {
    return !!(this.handlers[e] && this.handlers[e].length || this.options && this.options[e]);
  }
}
function HE(t, e, n) {
  (t[e] || (t[e] = [])).push(n);
}
function BE(t, e, n) {
  n ? t[e] && (t[e] = t[e].filter((r) => r !== n)) : delete t[e];
}
const FE = {
  startTime: "09:00",
  endTime: "17:00",
  daysOfWeek: [1, 2, 3, 4, 5],
  display: "inverse-background",
  classNames: "fc-non-business",
  groupId: "_businessHours"
  // so multiple defs get grouped
};
function LE(t, e) {
  return Gr(UE(t), null, e);
}
function UE(t) {
  let e;
  return t === !0 ? e = [{}] : Array.isArray(t) ? e = t.filter((n) => n.daysOfWeek) : typeof t == "object" && t ? e = [t] : e = [], e = e.map((n) => Object.assign(Object.assign({}, FE), n)), e;
}
function VE(t, e, n) {
  n.emitter.trigger("select", Object.assign(Object.assign({}, $E(t, n)), { jsEvent: null, view: n.viewApi || n.calendarApi.view }));
}
function WE(t, e) {
  e.emitter.trigger("unselect", {
    jsEvent: t ? t.origEvent : null,
    view: e.viewApi || e.calendarApi.view
  });
}
function $E(t, e) {
  let n = {};
  for (let r of e.pluginHooks.dateSpanTransforms)
    Object.assign(n, r(t, e));
  return Object.assign(n, i0(t, e.dateEnv)), n;
}
function Kc(t, e, n) {
  let { dateEnv: r, options: i } = n, l = e;
  return t ? (l = G(l), l = r.add(l, i.defaultAllDayEventDuration)) : l = r.add(l, i.defaultTimedEventDuration), l;
}
function QE(t, e, n, r) {
  let i = Ep(t.defs, e), l = dn();
  for (let s in t.defs) {
    let o = t.defs[s];
    l.defs[s] = GE(o, i[s], n, r);
  }
  for (let s in t.instances) {
    let o = t.instances[s], a = l.defs[o.defId];
    l.instances[s] = YE(o, a, i[o.defId], n, r);
  }
  return l;
}
function GE(t, e, n, r) {
  let i = n.standardProps || {};
  i.hasEnd == null && e.durationEditable && (n.startDelta || n.endDelta) && (i.hasEnd = !0);
  let l = Object.assign(Object.assign(Object.assign({}, t), i), { ui: Object.assign(Object.assign({}, t.ui), i.ui) });
  n.extendedProps && (l.extendedProps = Object.assign(Object.assign({}, l.extendedProps), n.extendedProps));
  for (let s of r.pluginHooks.eventDefMutationAppliers)
    s(l, n, r);
  return !l.hasEnd && r.options.forceEventDuration && (l.hasEnd = !0), l;
}
function YE(t, e, n, r, i) {
  let { dateEnv: l } = i, s = r.standardProps && r.standardProps.allDay === !0, o = r.standardProps && r.standardProps.hasEnd === !1, a = Object.assign({}, t);
  return s && (a.range = up(a.range)), r.datesDelta && n.startEditable && (a.range = {
    start: l.add(a.range.start, r.datesDelta),
    end: l.add(a.range.end, r.datesDelta)
  }), r.startDelta && n.durationEditable && (a.range = {
    start: l.add(a.range.start, r.startDelta),
    end: a.range.end
  }), r.endDelta && n.durationEditable && (a.range = {
    start: a.range.start,
    end: l.add(a.range.end, r.endDelta)
  }), o && (a.range = {
    start: a.range.start,
    end: Kc(e.allDay, a.range.start, i)
  }), e.allDay && (a.range = {
    start: G(a.range.start),
    end: G(a.range.end)
  }), a.range.end < a.range.start && (a.range.end = Kc(e.allDay, a.range.start, i)), a;
}
class En {
  constructor(e, n) {
    this.context = e, this.internalEventSource = n;
  }
  remove() {
    this.context.dispatch({
      type: "REMOVE_EVENT_SOURCE",
      sourceId: this.internalEventSource.sourceId
    });
  }
  refetch() {
    this.context.dispatch({
      type: "FETCH_EVENT_SOURCES",
      sourceIds: [this.internalEventSource.sourceId],
      isRefetch: !0
    });
  }
  get id() {
    return this.internalEventSource.publicId;
  }
  get url() {
    return this.internalEventSource.meta.url;
  }
  get format() {
    return this.internalEventSource.meta.format;
  }
}
class Pe {
  // instance will be null if expressing a recurring event that has no current instances,
  // OR if trying to validate an incoming external event that has no dates assigned
  constructor(e, n, r) {
    this._context = e, this._def = n, this._instance = r || null;
  }
  /*
  TODO: make event struct more responsible for this
  */
  setProp(e, n) {
    if (e in dp)
      console.warn("Could not set date-related prop 'name'. Use one of the date-related methods instead.");
    else if (e === "id")
      n = Qi[e](n), this.mutate({
        standardProps: { publicId: n }
        // hardcoded internal name
      });
    else if (e in Qi)
      n = Qi[e](n), this.mutate({
        standardProps: { [e]: n }
      });
    else if (e in xl) {
      let r = xl[e](n);
      e === "color" ? r = { backgroundColor: n, borderColor: n } : e === "editable" ? r = { startEditable: n, durationEditable: n } : r = { [e]: n }, this.mutate({
        standardProps: { ui: r }
      });
    } else
      console.warn(`Could not set prop '${e}'. Use setExtendedProp instead.`);
  }
  setExtendedProp(e, n) {
    this.mutate({
      extendedProps: { [e]: n }
    });
  }
  setStart(e, n = {}) {
    let { dateEnv: r } = this._context, i = r.createMarker(e);
    if (i && this._instance) {
      let l = this._instance.range, s = Di(l.start, i, r, n.granularity);
      n.maintainDuration ? this.mutate({ datesDelta: s }) : this.mutate({ startDelta: s });
    }
  }
  setEnd(e, n = {}) {
    let { dateEnv: r } = this._context, i;
    if (!(e != null && (i = r.createMarker(e), !i)) && this._instance)
      if (i) {
        let l = Di(this._instance.range.end, i, r, n.granularity);
        this.mutate({ endDelta: l });
      } else
        this.mutate({ standardProps: { hasEnd: !1 } });
  }
  setDates(e, n, r = {}) {
    let { dateEnv: i } = this._context, l = { allDay: r.allDay }, s = i.createMarker(e), o;
    if (s && !(n != null && (o = i.createMarker(n), !o)) && this._instance) {
      let a = this._instance.range;
      r.allDay === !0 && (a = up(a));
      let u = Di(a.start, s, i, r.granularity);
      if (o) {
        let c = Di(a.end, o, i, r.granularity);
        hy(u, c) ? this.mutate({ datesDelta: u, standardProps: l }) : this.mutate({ startDelta: u, endDelta: c, standardProps: l });
      } else
        l.hasEnd = !1, this.mutate({ datesDelta: u, standardProps: l });
    }
  }
  moveStart(e) {
    let n = B(e);
    n && this.mutate({ startDelta: n });
  }
  moveEnd(e) {
    let n = B(e);
    n && this.mutate({ endDelta: n });
  }
  moveDates(e) {
    let n = B(e);
    n && this.mutate({ datesDelta: n });
  }
  setAllDay(e, n = {}) {
    let r = { allDay: e }, { maintainDuration: i } = n;
    i == null && (i = this._context.options.allDayMaintainDuration), this._def.allDay !== e && (r.hasEnd = i), this.mutate({ standardProps: r });
  }
  formatRange(e) {
    let { dateEnv: n } = this._context, r = this._instance, i = te(e);
    return this._def.hasEnd ? n.formatRange(r.range.start, r.range.end, i, {
      forcedStartTzo: r.forcedStartTzo,
      forcedEndTzo: r.forcedEndTzo
    }) : n.format(r.range.start, i, {
      forcedTzo: r.forcedStartTzo
    });
  }
  mutate(e) {
    let n = this._instance;
    if (n) {
      let r = this._def, i = this._context, { eventStore: l } = i.getCurrentData(), s = CE(l, n.instanceId);
      s = QE(s, {
        "": {
          display: "",
          startEditable: !0,
          durationEditable: !0,
          constraints: [],
          overlap: null,
          allows: [],
          backgroundColor: "",
          borderColor: "",
          textColor: "",
          classNames: []
        }
      }, e, i);
      let a = new Pe(i, r, n);
      this._def = s.defs[r.defId], this._instance = s.instances[n.instanceId], i.dispatch({
        type: "MERGE_EVENTS",
        eventStore: s
      }), i.emitter.trigger("eventChange", {
        oldEvent: a,
        event: this,
        relatedEvents: eu(s, i, n),
        revert() {
          i.dispatch({
            type: "RESET_EVENTS",
            eventStore: l
            // the ORIGINAL store
          });
        }
      });
    }
  }
  remove() {
    let e = this._context, n = yp(this);
    e.dispatch({
      type: "REMOVE_EVENTS",
      eventStore: n
    }), e.emitter.trigger("eventRemove", {
      event: this,
      relatedEvents: [],
      revert() {
        e.dispatch({
          type: "MERGE_EVENTS",
          eventStore: n
        });
      }
    });
  }
  get source() {
    let { sourceId: e } = this._def;
    return e ? new En(this._context, this._context.getCurrentData().eventSources[e]) : null;
  }
  get start() {
    return this._instance ? this._context.dateEnv.toDate(this._instance.range.start) : null;
  }
  get end() {
    return this._instance && this._def.hasEnd ? this._context.dateEnv.toDate(this._instance.range.end) : null;
  }
  get startStr() {
    let e = this._instance;
    return e ? this._context.dateEnv.formatIso(e.range.start, {
      omitTime: this._def.allDay,
      forcedTzo: e.forcedStartTzo
    }) : "";
  }
  get endStr() {
    let e = this._instance;
    return e && this._def.hasEnd ? this._context.dateEnv.formatIso(e.range.end, {
      omitTime: this._def.allDay,
      forcedTzo: e.forcedEndTzo
    }) : "";
  }
  // computable props that all access the def
  // TODO: find a TypeScript-compatible way to do this at scale
  get id() {
    return this._def.publicId;
  }
  get groupId() {
    return this._def.groupId;
  }
  get allDay() {
    return this._def.allDay;
  }
  get title() {
    return this._def.title;
  }
  get url() {
    return this._def.url;
  }
  get display() {
    return this._def.ui.display || "auto";
  }
  // bad. just normalize the type earlier
  get startEditable() {
    return this._def.ui.startEditable;
  }
  get durationEditable() {
    return this._def.ui.durationEditable;
  }
  get constraint() {
    return this._def.ui.constraints[0] || null;
  }
  get overlap() {
    return this._def.ui.overlap;
  }
  get allow() {
    return this._def.ui.allows[0] || null;
  }
  get backgroundColor() {
    return this._def.ui.backgroundColor;
  }
  get borderColor() {
    return this._def.ui.borderColor;
  }
  get textColor() {
    return this._def.ui.textColor;
  }
  // NOTE: user can't modify these because Object.freeze was called in event-def parsing
  get classNames() {
    return this._def.ui.classNames;
  }
  get extendedProps() {
    return this._def.extendedProps;
  }
  toPlainObject(e = {}) {
    let n = this._def, { ui: r } = n, { startStr: i, endStr: l } = this, s = {
      allDay: n.allDay
    };
    return n.title && (s.title = n.title), i && (s.start = i), l && (s.end = l), n.publicId && (s.id = n.publicId), n.groupId && (s.groupId = n.groupId), n.url && (s.url = n.url), r.display && r.display !== "auto" && (s.display = r.display), e.collapseColor && r.backgroundColor && r.backgroundColor === r.borderColor ? s.color = r.backgroundColor : (r.backgroundColor && (s.backgroundColor = r.backgroundColor), r.borderColor && (s.borderColor = r.borderColor)), r.textColor && (s.textColor = r.textColor), r.classNames.length && (s.classNames = r.classNames), Object.keys(n.extendedProps).length && (e.collapseExtendedProps ? Object.assign(s, n.extendedProps) : s.extendedProps = n.extendedProps), s;
  }
  toJSON() {
    return this.toPlainObject();
  }
}
function yp(t) {
  let e = t._def, n = t._instance;
  return {
    defs: { [e.defId]: e },
    instances: n ? { [n.instanceId]: n } : {}
  };
}
function eu(t, e, n) {
  let { defs: r, instances: i } = t, l = [], s = n ? n.instanceId : "";
  for (let o in i) {
    let a = i[o], u = r[a.defId];
    a.instanceId !== s && l.push(new Pe(e, u, a));
  }
  return l;
}
function Wo(t, e, n, r) {
  let i = {}, l = {}, s = {}, o = [], a = [], u = Ep(t.defs, e);
  for (let c in t.defs) {
    let d = t.defs[c];
    u[d.defId].display === "inverse-background" && (d.groupId ? (i[d.groupId] = [], s[d.groupId] || (s[d.groupId] = d)) : l[c] = []);
  }
  for (let c in t.instances) {
    let d = t.instances[c], f = t.defs[d.defId], h = u[f.defId], m = d.range, E = !f.allDay && r ? Za(m, r) : m, S = cn(E, n);
    S && (h.display === "inverse-background" ? f.groupId ? i[f.groupId].push(S) : l[d.defId].push(S) : h.display !== "none" && (h.display === "background" ? o : a).push({
      def: f,
      ui: h,
      instance: d,
      range: S,
      isStart: E.start && E.start.valueOf() === S.start.valueOf(),
      isEnd: E.end && E.end.valueOf() === S.end.valueOf()
    }));
  }
  for (let c in i) {
    let d = i[c], f = Gc(d, n);
    for (let h of f) {
      let m = s[c], E = u[m.defId];
      o.push({
        def: m,
        ui: E,
        instance: null,
        range: h,
        isStart: !1,
        isEnd: !1
      });
    }
  }
  for (let c in l) {
    let d = l[c], f = Gc(d, n);
    for (let h of f)
      o.push({
        def: t.defs[c],
        ui: u[c],
        instance: null,
        range: h,
        isStart: !1,
        isEnd: !1
      });
  }
  return { bg: o, fg: a };
}
function Xc(t, e) {
  t.fcSeg = e;
}
function $o(t) {
  return t.fcSeg || t.parentNode.fcSeg || // for the harness
  null;
}
function Ep(t, e) {
  return ti(t, (n) => wp(n, e));
}
function wp(t, e) {
  let n = [];
  return e[""] && n.push(e[""]), e[t.defId] && n.push(e[t.defId]), n.push(t.ui), xE(n);
}
function Ap(t, e) {
  let n = t.map(ZE);
  return n.sort((r, i) => oy(r, i, e)), n.map((r) => r._seg);
}
function ZE(t) {
  let { eventRange: e } = t, n = e.def, r = e.instance ? e.instance.range : e.range, i = r.start ? r.start.valueOf() : 0, l = r.end ? r.end.valueOf() : 0;
  return Object.assign(Object.assign(Object.assign({}, n.extendedProps), n), {
    id: n.publicId,
    start: i,
    end: l,
    duration: l - i,
    allDay: Number(n.allDay),
    _seg: t
  });
}
function qE(t, e) {
  let { pluginHooks: n } = e, r = n.isDraggableTransformers, { def: i, ui: l } = t.eventRange, s = l.startEditable;
  for (let o of r)
    s = o(s, i, l, e);
  return s;
}
function KE(t, e) {
  return t.isStart && t.eventRange.ui.durationEditable && e.options.eventResizableFromStart;
}
function XE(t, e) {
  return t.isEnd && t.eventRange.ui.durationEditable;
}
function kr(t, e, n, r, i, l, s) {
  let { dateEnv: o, options: a } = n, { displayEventTime: u, displayEventEnd: c } = a, d = t.eventRange.def, f = t.eventRange.instance;
  u == null && (u = r !== !1), c == null && (c = i !== !1);
  let h = f.range.start, m = f.range.end, E = l || t.start || t.eventRange.range.start, S = s || t.end || t.eventRange.range.end, p = G(h).valueOf() === G(E).valueOf(), g = G(Ht(m, -1)).valueOf() === G(Ht(S, -1)).valueOf();
  return u && !d.allDay && (p || g) ? (E = p ? h : E, S = g ? m : S, c && d.hasEnd ? o.formatRange(E, S, e, {
    forcedStartTzo: l ? null : f.forcedStartTzo,
    forcedEndTzo: s ? null : f.forcedEndTzo
  }) : o.format(E, e, {
    forcedTzo: l ? null : f.forcedStartTzo
    // nooooo, same
  })) : "";
}
function Bn(t, e, n) {
  let r = t.eventRange.range;
  return {
    isPast: r.end <= (n || e.start),
    isFuture: r.start >= (n || e.end),
    isToday: e && Pt(e, r.start)
  };
}
function JE(t) {
  let e = ["fc-event"];
  return t.isMirror && e.push("fc-event-mirror"), t.isDraggable && e.push("fc-event-draggable"), (t.isStartResizable || t.isEndResizable) && e.push("fc-event-resizable"), t.isDragging && e.push("fc-event-dragging"), t.isResizing && e.push("fc-event-resizing"), t.isSelected && e.push("fc-event-selected"), t.isStart && e.push("fc-event-start"), t.isEnd && e.push("fc-event-end"), t.isPast && e.push("fc-event-past"), t.isToday && e.push("fc-event-today"), t.isFuture && e.push("fc-event-future"), e;
}
function e0(t) {
  return t.instance ? t.instance.instanceId : `${t.def.defId}:${t.range.start.toISOString()}`;
}
function tu(t, e) {
  let { def: n, instance: r } = t.eventRange, { url: i } = n;
  if (i)
    return { href: i };
  let { emitter: l, options: s } = e, { eventInteractive: o } = s;
  return o == null && (o = n.interactive, o == null && (o = !!l.hasHandlers("eventClick"))), o ? tp((a) => {
    l.trigger("eventClick", {
      el: a.target,
      event: new Pe(e, n, r),
      jsEvent: a,
      view: e.viewApi
    });
  }) : {};
}
const t0 = {
  start: w,
  end: w,
  allDay: Boolean
};
function n0(t, e, n) {
  let r = r0(t, e), { range: i } = r;
  if (!i.start)
    return null;
  if (!i.end) {
    if (n == null)
      return null;
    i.end = e.add(i.start, n);
  }
  return r;
}
function r0(t, e) {
  let { refined: n, extra: r } = $a(t, t0), i = n.start ? e.createMarkerMeta(n.start) : null, l = n.end ? e.createMarkerMeta(n.end) : null, { allDay: s } = n;
  return s == null && (s = i && i.isTimeUnspecified && (!l || l.isTimeUnspecified)), Object.assign({ range: {
    start: i ? i.marker : null,
    end: l ? l.marker : null
  }, allDay: s }, r);
}
function i0(t, e) {
  return Object.assign(Object.assign({}, Cp(t.range, e, t.allDay)), { allDay: t.allDay });
}
function Sp(t, e, n) {
  return Object.assign(Object.assign({}, Cp(t, e, n)), { timeZone: e.timeZone });
}
function Cp(t, e, n) {
  return {
    start: e.toDate(t.start),
    end: e.toDate(t.end),
    startStr: e.formatIso(t.start, { omitTime: n }),
    endStr: e.formatIso(t.end, { omitTime: n })
  };
}
function l0(t, e, n) {
  let r = hp({ editable: !1 }, n), i = Uo(
    r.refined,
    r.extra,
    "",
    // sourceId
    t.allDay,
    !0,
    // hasEnd
    n
  );
  return {
    def: i,
    ui: wp(i, e),
    instance: qa(i.defId, t.range),
    range: t.range,
    isStart: !0,
    isEnd: !0
  };
}
function s0(t, e, n) {
  let r = !1, i = function(o) {
    r || (r = !0, e(o));
  }, l = function(o) {
    r || (r = !0, n(o));
  }, s = t(i, l);
  s && typeof s.then == "function" && s.then(i, l);
}
class Jc extends Error {
  constructor(e, n) {
    super(e), this.response = n;
  }
}
function o0(t, e, n) {
  t = t.toUpperCase();
  const r = {
    method: t
  };
  return t === "GET" ? e += (e.indexOf("?") === -1 ? "?" : "&") + new URLSearchParams(n) : (r.body = new URLSearchParams(n), r.headers = {
    "Content-Type": "application/x-www-form-urlencoded"
  }), fetch(e, r).then((i) => {
    if (i.ok)
      return i.json().then((l) => [l, i], () => {
        throw new Jc("Failure parsing JSON", i);
      });
    throw new Jc("Request failed", i);
  });
}
let Ps;
function _p() {
  return Ps == null && (Ps = a0()), Ps;
}
function a0() {
  if (typeof document > "u")
    return !0;
  let t = document.createElement("div");
  t.style.position = "absolute", t.style.top = "0px", t.style.left = "0px", t.innerHTML = "<table><tr><td><div></div></td></tr></table>", t.querySelector("table").style.height = "100px", t.querySelector("div").style.height = "100%", document.body.appendChild(t);
  let n = t.querySelector("div").offsetHeight > 0;
  return document.body.removeChild(t), n;
}
class u0 extends W {
  constructor() {
    super(...arguments), this.state = {
      forPrint: !1
    }, this.handleBeforePrint = () => {
      Rl(() => {
        this.setState({ forPrint: !0 });
      });
    }, this.handleAfterPrint = () => {
      Rl(() => {
        this.setState({ forPrint: !1 });
      });
    };
  }
  render() {
    let { props: e } = this, { options: n } = e, { forPrint: r } = this.state, i = r || n.height === "auto" || n.contentHeight === "auto", l = !i && n.height != null ? n.height : "", s = [
      "fc",
      r ? "fc-media-print" : "fc-media-screen",
      `fc-direction-${n.direction}`,
      e.theme.getClass("root")
    ];
    return _p() || s.push("fc-liquid-hack"), e.children(s, l, i, r);
  }
  componentDidMount() {
    let { emitter: e } = this.props;
    e.on("_beforeprint", this.handleBeforePrint), e.on("_afterprint", this.handleAfterPrint);
  }
  componentWillUnmount() {
    let { emitter: e } = this.props;
    e.off("_beforeprint", this.handleBeforePrint), e.off("_afterprint", this.handleAfterPrint);
  }
}
class kp {
  constructor(e) {
    this.component = e.component, this.isHitComboAllowed = e.isHitComboAllowed || null;
  }
  destroy() {
  }
}
function c0(t, e) {
  return {
    component: t,
    el: e.el,
    useEventCenter: e.useEventCenter != null ? e.useEventCenter : !0,
    isHitComboAllowed: e.isHitComboAllowed || null
  };
}
const ed = {};
class ii extends xe {
  constructor(e, n) {
    super(e, n), this.handleRefresh = () => {
      let r = this.computeTiming();
      r.state.nowDate.valueOf() !== this.state.nowDate.valueOf() && this.setState(r.state), this.clearTimeout(), this.setTimeout(r.waitMs);
    }, this.handleVisibilityChange = () => {
      document.hidden || this.handleRefresh();
    }, this.state = this.computeTiming().state;
  }
  render() {
    let { props: e, state: n } = this;
    return e.children(n.nowDate, n.todayRange);
  }
  componentDidMount() {
    this.setTimeout(), this.context.nowManager.addResetListener(this.handleRefresh), document.addEventListener("visibilitychange", this.handleVisibilityChange);
  }
  componentDidUpdate(e) {
    e.unit !== this.props.unit && (this.clearTimeout(), this.setTimeout());
  }
  componentWillUnmount() {
    this.clearTimeout(), this.context.nowManager.removeResetListener(this.handleRefresh), document.removeEventListener("visibilitychange", this.handleVisibilityChange);
  }
  computeTiming() {
    let { props: e, context: n } = this, r = n.nowManager.getDateMarker(), { nowIndicatorSnap: i } = n.options;
    i === "auto" && (i = // large unit?
    /year|month|week|day/.test(e.unit) || // if slotDuration 30 mins for example, would NOT appear to snap (legacy behavior)
    (e.unitValue || 1) === 1);
    let l, s;
    return i ? (l = n.dateEnv.startOf(r, e.unit), s = n.dateEnv.add(l, B(1, e.unit)).valueOf() - r.valueOf()) : (l = r, s = 1e3 * 60), s = Math.min(1e3 * 60 * 60 * 24, s), {
      state: { nowDate: l, todayRange: d0(l) },
      waitMs: s
    };
  }
  setTimeout(e = this.computeTiming().waitMs) {
    this.timeoutId = setTimeout(() => {
      const n = this.computeTiming();
      this.setState(n.state, () => {
        this.setTimeout(n.waitMs);
      });
    }, e);
  }
  clearTimeout() {
    this.timeoutId && clearTimeout(this.timeoutId);
  }
}
ii.contextType = mn;
function d0(t) {
  let e = G(t), n = ne(e, 1);
  return { start: e, end: n };
}
class f0 {
  getCurrentData() {
    return this.currentDataManager.getCurrentData();
  }
  dispatch(e) {
    this.currentDataManager.dispatch(e);
  }
  get view() {
    return this.getCurrentData().viewApi;
  }
  batchRendering(e) {
    e();
  }
  updateSize() {
    this.trigger("_resize", !0);
  }
  // Options
  // -----------------------------------------------------------------------------------------------------------------
  setOption(e, n) {
    this.dispatch({
      type: "SET_OPTION",
      optionName: e,
      rawOptionValue: n
    });
  }
  getOption(e) {
    return this.currentDataManager.currentCalendarOptionsInput[e];
  }
  getAvailableLocaleCodes() {
    return Object.keys(this.getCurrentData().availableRawLocales);
  }
  // Trigger
  // -----------------------------------------------------------------------------------------------------------------
  on(e, n) {
    let { currentDataManager: r } = this;
    r.currentCalendarOptionsRefiners[e] ? r.emitter.on(e, n) : console.warn(`Unknown listener name '${e}'`);
  }
  off(e, n) {
    this.currentDataManager.emitter.off(e, n);
  }
  // not meant for public use
  trigger(e, ...n) {
    this.currentDataManager.emitter.trigger(e, ...n);
  }
  // View
  // -----------------------------------------------------------------------------------------------------------------
  changeView(e, n) {
    this.batchRendering(() => {
      if (this.unselect(), n)
        if (n.start && n.end)
          this.dispatch({
            type: "CHANGE_VIEW_TYPE",
            viewType: e
          }), this.dispatch({
            type: "SET_OPTION",
            optionName: "visibleRange",
            rawOptionValue: n
          });
        else {
          let { dateEnv: r } = this.getCurrentData();
          this.dispatch({
            type: "CHANGE_VIEW_TYPE",
            viewType: e,
            dateMarker: r.createMarker(n)
          });
        }
      else
        this.dispatch({
          type: "CHANGE_VIEW_TYPE",
          viewType: e
        });
    });
  }
  // Forces navigation to a view for the given date.
  // `viewType` can be a specific view name or a generic one like "week" or "day".
  // needs to change
  zoomTo(e, n) {
    let r = this.getCurrentData(), i;
    n = n || "day", i = r.viewSpecs[n] || this.getUnitViewSpec(n), this.unselect(), i ? this.dispatch({
      type: "CHANGE_VIEW_TYPE",
      viewType: i.type,
      dateMarker: e
    }) : this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: e
    });
  }
  // Given a duration singular unit, like "week" or "day", finds a matching view spec.
  // Preference is given to views that have corresponding buttons.
  getUnitViewSpec(e) {
    let { viewSpecs: n, toolbarConfig: r } = this.getCurrentData(), i = [].concat(r.header ? r.header.viewsWithButtons : [], r.footer ? r.footer.viewsWithButtons : []), l, s;
    for (let o in n)
      i.push(o);
    for (l = 0; l < i.length; l += 1)
      if (s = n[i[l]], s && s.singleUnit === e)
        return s;
    return null;
  }
  // Current Date
  // -----------------------------------------------------------------------------------------------------------------
  prev() {
    this.unselect(), this.dispatch({ type: "PREV" });
  }
  next() {
    this.unselect(), this.dispatch({ type: "NEXT" });
  }
  prevYear() {
    let e = this.getCurrentData();
    this.unselect(), this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: e.dateEnv.addYears(e.currentDate, -1)
    });
  }
  nextYear() {
    let e = this.getCurrentData();
    this.unselect(), this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: e.dateEnv.addYears(e.currentDate, 1)
    });
  }
  today() {
    let e = this.getCurrentData();
    this.unselect(), this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: e.nowManager.getDateMarker()
    });
  }
  gotoDate(e) {
    let n = this.getCurrentData();
    this.unselect(), this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: n.dateEnv.createMarker(e)
    });
  }
  incrementDate(e) {
    let n = this.getCurrentData(), r = B(e);
    r && (this.unselect(), this.dispatch({
      type: "CHANGE_DATE",
      dateMarker: n.dateEnv.add(n.currentDate, r)
    }));
  }
  getDate() {
    let e = this.getCurrentData();
    return e.dateEnv.toDate(e.currentDate);
  }
  // Date Formatting Utils
  // -----------------------------------------------------------------------------------------------------------------
  formatDate(e, n) {
    let { dateEnv: r } = this.getCurrentData();
    return r.format(r.createMarker(e), te(n));
  }
  // `settings` is for formatter AND isEndExclusive
  formatRange(e, n, r) {
    let { dateEnv: i } = this.getCurrentData();
    return i.formatRange(i.createMarker(e), i.createMarker(n), te(r), r);
  }
  formatIso(e, n) {
    let { dateEnv: r } = this.getCurrentData();
    return r.formatIso(r.createMarker(e), { omitTime: n });
  }
  // Date Selection / Event Selection / DayClick
  // -----------------------------------------------------------------------------------------------------------------
  select(e, n) {
    let r;
    n == null ? e.start != null ? r = e : r = {
      start: e,
      end: null
    } : r = {
      start: e,
      end: n
    };
    let i = this.getCurrentData(), l = n0(r, i.dateEnv, B({ days: 1 }));
    l && (this.dispatch({ type: "SELECT_DATES", selection: l }), VE(l, null, i));
  }
  unselect(e) {
    let n = this.getCurrentData();
    n.dateSelection && (this.dispatch({ type: "UNSELECT_DATES" }), WE(e, n));
  }
  // Public Events API
  // -----------------------------------------------------------------------------------------------------------------
  addEvent(e, n) {
    if (e instanceof Pe) {
      let s = e._def, o = e._instance;
      return this.getCurrentData().eventStore.defs[s.defId] || (this.dispatch({
        type: "ADD_EVENTS",
        eventStore: Vo({ def: s, instance: o })
        // TODO: better util for two args?
      }), this.triggerEventAdd(e)), e;
    }
    let r = this.getCurrentData(), i;
    if (n instanceof En)
      i = n.internalEventSource;
    else if (typeof n == "boolean")
      n && ([i] = Ga(r.eventSources));
    else if (n != null) {
      let s = this.getEventSourceById(n);
      if (!s)
        return console.warn(`Could not find an event source with ID "${n}"`), null;
      i = s.internalEventSource;
    }
    let l = fp(e, i, r, !1);
    if (l) {
      let s = new Pe(r, l.def, l.def.recurringDef ? null : l.instance);
      return this.dispatch({
        type: "ADD_EVENTS",
        eventStore: Vo(l)
      }), this.triggerEventAdd(s), s;
    }
    return null;
  }
  triggerEventAdd(e) {
    let { emitter: n } = this.getCurrentData();
    n.trigger("eventAdd", {
      event: e,
      relatedEvents: [],
      revert: () => {
        this.dispatch({
          type: "REMOVE_EVENTS",
          eventStore: yp(e)
        });
      }
    });
  }
  // TODO: optimize
  getEventById(e) {
    let n = this.getCurrentData(), { defs: r, instances: i } = n.eventStore;
    e = String(e);
    for (let l in r) {
      let s = r[l];
      if (s.publicId === e) {
        if (s.recurringDef)
          return new Pe(n, s, null);
        for (let o in i) {
          let a = i[o];
          if (a.defId === s.defId)
            return new Pe(n, s, a);
        }
      }
    }
    return null;
  }
  getEvents() {
    let e = this.getCurrentData();
    return eu(e.eventStore, e);
  }
  removeAllEvents() {
    this.dispatch({ type: "REMOVE_ALL_EVENTS" });
  }
  // Public Event Sources API
  // -----------------------------------------------------------------------------------------------------------------
  getEventSources() {
    let e = this.getCurrentData(), n = e.eventSources, r = [];
    for (let i in n)
      r.push(new En(e, n[i]));
    return r;
  }
  getEventSourceById(e) {
    let n = this.getCurrentData(), r = n.eventSources;
    e = String(e);
    for (let i in r)
      if (r[i].publicId === e)
        return new En(n, r[i]);
    return null;
  }
  addEventSource(e) {
    let n = this.getCurrentData();
    if (e instanceof En)
      return n.eventSources[e.internalEventSource.sourceId] || this.dispatch({
        type: "ADD_EVENT_SOURCES",
        sources: [e.internalEventSource]
      }), e;
    let r = pp(e, n);
    return r ? (this.dispatch({ type: "ADD_EVENT_SOURCES", sources: [r] }), new En(n, r)) : null;
  }
  removeAllEventSources() {
    this.dispatch({ type: "REMOVE_ALL_EVENT_SOURCES" });
  }
  refetchEvents() {
    this.dispatch({ type: "FETCH_EVENT_SOURCES", isRefetch: !0 });
  }
  // Scroll
  // -----------------------------------------------------------------------------------------------------------------
  scrollToTime(e) {
    let n = B(e);
    n && this.trigger("_scrollRequest", { time: n });
  }
}
function h0(t, e) {
  let n = {
    left: Math.max(t.left, e.left),
    right: Math.min(t.right, e.right),
    top: Math.max(t.top, e.top),
    bottom: Math.min(t.bottom, e.bottom)
  };
  return n.left < n.right && n.top < n.bottom ? n : !1;
}
function nu(t, e, n, r) {
  return {
    dow: t.getUTCDay(),
    isDisabled: !!(r && (!r.activeRange || !Pt(r.activeRange, t))),
    isOther: !!(r && !Pt(r.currentRange, t)),
    isToday: !!(e && Pt(e, t)),
    isPast: !!(n ? t < n : e && t < e.start),
    isFuture: !!(n ? t > n : e && t >= e.end)
  };
}
function Yl(t, e) {
  let n = [
    "fc-day",
    `fc-day-${vy[t.dow]}`
  ];
  return t.isDisabled ? n.push("fc-day-disabled") : (t.isToday && (n.push("fc-day-today"), n.push(e.getClass("today"))), t.isPast && n.push("fc-day-past"), t.isFuture && n.push("fc-day-future"), t.isOther && n.push("fc-day-other")), n;
}
const p0 = te({ year: "numeric", month: "long", day: "numeric" }), g0 = te({ week: "long" });
function Yr(t, e, n = "day", r = !0) {
  const { dateEnv: i, options: l, calendarApi: s } = t;
  let o = i.format(e, n === "week" ? g0 : p0);
  if (l.navLinks) {
    let a = i.toDate(e);
    const u = (c) => {
      let d = n === "day" ? l.navLinkDayClick : n === "week" ? l.navLinkWeekClick : null;
      typeof d == "function" ? d.call(s, i.toDate(e), c) : (typeof d == "string" && (n = d), s.zoomTo(e, n));
    };
    return Object.assign({ title: Cr(l.navLinkHint, [o, a], o), "data-navlink": "" }, r ? ep(u) : { onClick: u });
  }
  return { "aria-label": o };
}
let zs;
function m0() {
  return zs || (zs = v0()), zs;
}
function v0() {
  let t = document.createElement("div");
  t.style.overflow = "scroll", t.style.position = "absolute", t.style.top = "-9999px", t.style.left = "-9999px", document.body.appendChild(t);
  let e = y0(t);
  return document.body.removeChild(t), e;
}
function y0(t) {
  return {
    x: t.offsetHeight - t.clientHeight,
    y: t.offsetWidth - t.clientWidth
  };
}
function E0(t) {
  let e = w0(t), n = t.getBoundingClientRect();
  for (let r of e) {
    let i = h0(n, r.getBoundingClientRect());
    if (i)
      n = i;
    else
      return null;
  }
  return n;
}
function w0(t) {
  let e = [];
  for (; t instanceof HTMLElement; ) {
    let n = window.getComputedStyle(t);
    if (n.position === "fixed")
      break;
    /(auto|scroll)/.test(n.overflow + n.overflowY + n.overflowX) && e.push(t), t = t.parentNode;
  }
  return e;
}
class bl {
  constructor(e, n, r, i) {
    this.els = n;
    let l = this.originClientRect = e.getBoundingClientRect();
    r && this.buildElHorizontals(l.left), i && this.buildElVerticals(l.top);
  }
  // Populates the left/right internal coordinate arrays
  buildElHorizontals(e) {
    let n = [], r = [];
    for (let i of this.els) {
      let l = i.getBoundingClientRect();
      n.push(l.left - e), r.push(l.right - e);
    }
    this.lefts = n, this.rights = r;
  }
  // Populates the top/bottom internal coordinate arrays
  buildElVerticals(e) {
    let n = [], r = [];
    for (let i of this.els) {
      let l = i.getBoundingClientRect();
      n.push(l.top - e), r.push(l.bottom - e);
    }
    this.tops = n, this.bottoms = r;
  }
  // Given a left offset (from document left), returns the index of the el that it horizontally intersects.
  // If no intersection is made, returns undefined.
  leftToIndex(e) {
    let { lefts: n, rights: r } = this, i = n.length, l;
    for (l = 0; l < i; l += 1)
      if (e >= n[l] && e < r[l])
        return l;
  }
  // Given a top offset (from document top), returns the index of the el that it vertically intersects.
  // If no intersection is made, returns undefined.
  topToIndex(e) {
    let { tops: n, bottoms: r } = this, i = n.length, l;
    for (l = 0; l < i; l += 1)
      if (e >= n[l] && e < r[l])
        return l;
  }
  // Gets the width of the element at the given index
  getWidth(e) {
    return this.rights[e] - this.lefts[e];
  }
  // Gets the height of the element at the given index
  getHeight(e) {
    return this.bottoms[e] - this.tops[e];
  }
  similarTo(e) {
    return Ri(this.tops || [], e.tops || []) && Ri(this.bottoms || [], e.bottoms || []) && Ri(this.lefts || [], e.lefts || []) && Ri(this.rights || [], e.rights || []);
  }
}
function Ri(t, e) {
  const n = t.length;
  if (n !== e.length)
    return !1;
  for (let r = 0; r < n; r++)
    if (Math.round(t[r]) !== Math.round(e[r]))
      return !1;
  return !0;
}
class Ut extends W {
  constructor() {
    super(...arguments), this.uid = pn();
  }
  // Hit System
  // -----------------------------------------------------------------------------------------------------------------
  prepareHits() {
  }
  queryHit(e, n, r, i) {
    return null;
  }
  // Pointer Interaction Utils
  // -----------------------------------------------------------------------------------------------------------------
  isValidSegDownEl(e) {
    return !this.props.eventDrag && // HACK
    !this.props.eventResize && // HACK
    !lt(e, ".fc-event-mirror");
  }
  isValidDateDownEl(e) {
    return !lt(e, ".fc-event:not(.fc-bg-event)") && !lt(e, ".fc-more-link") && // a "more.." link
    !lt(e, "a[data-navlink]") && // a clickable nav link
    !lt(e, ".fc-popover");
  }
}
class A0 {
  constructor(e = (n) => n.thickness || 1) {
    this.getEntryThickness = e, this.strictOrder = !1, this.allowReslicing = !1, this.maxCoord = -1, this.maxStackCnt = -1, this.levelCoords = [], this.entriesByLevel = [], this.stackCnts = {};
  }
  addSegs(e) {
    let n = [];
    for (let r of e)
      this.insertEntry(r, n);
    return n;
  }
  insertEntry(e, n) {
    let r = this.findInsertion(e);
    this.isInsertionValid(r, e) ? this.insertEntryAt(e, r) : this.handleInvalidInsertion(r, e, n);
  }
  isInsertionValid(e, n) {
    return (this.maxCoord === -1 || e.levelCoord + this.getEntryThickness(n) <= this.maxCoord) && (this.maxStackCnt === -1 || e.stackCnt < this.maxStackCnt);
  }
  handleInvalidInsertion(e, n, r) {
    if (this.allowReslicing && e.touchingEntry) {
      const i = Object.assign(Object.assign({}, n), { span: Dp(n.span, e.touchingEntry.span) });
      r.push(i), this.splitEntry(n, e.touchingEntry, r);
    } else
      r.push(n);
  }
  /*
  Does NOT add what hit the `barrier` into hiddenEntries. Should already be done.
  */
  splitEntry(e, n, r) {
    let i = e.span, l = n.span;
    i.start < l.start && this.insertEntry({
      index: e.index,
      thickness: e.thickness,
      span: { start: i.start, end: l.start }
    }, r), i.end > l.end && this.insertEntry({
      index: e.index,
      thickness: e.thickness,
      span: { start: l.end, end: i.end }
    }, r);
  }
  insertEntryAt(e, n) {
    let { entriesByLevel: r, levelCoords: i } = this;
    n.lateral === -1 ? (js(i, n.level, n.levelCoord), js(r, n.level, [e])) : js(r[n.level], n.lateral, e), this.stackCnts[Dr(e)] = n.stackCnt;
  }
  /*
  does not care about limits
  */
  findInsertion(e) {
    let { levelCoords: n, entriesByLevel: r, strictOrder: i, stackCnts: l } = this, s = n.length, o = 0, a = -1, u = -1, c = null, d = 0;
    for (let m = 0; m < s; m += 1) {
      const E = n[m];
      if (!i && E >= o + this.getEntryThickness(e))
        break;
      let S = r[m], p, g = nd(S, e.span.start, td), v = g[0] + g[1];
      for (
        ;
        // loop through entries that horizontally intersect
        (p = S[v]) && // but not past the whole entry list
        p.span.start < e.span.end;
      ) {
        let A = E + this.getEntryThickness(p);
        A > o && (o = A, c = p, a = m, u = v), A === o && (d = Math.max(d, l[Dr(p)] + 1)), v += 1;
      }
    }
    let f = 0;
    if (c)
      for (f = a + 1; f < s && n[f] < o; )
        f += 1;
    let h = -1;
    return f < s && n[f] === o && (h = nd(r[f], e.span.end, td)[0]), {
      touchingLevel: a,
      touchingLateral: u,
      touchingEntry: c,
      stackCnt: d,
      levelCoord: o,
      level: f,
      lateral: h
    };
  }
  // sorted by levelCoord (lowest to highest)
  toRects() {
    let { entriesByLevel: e, levelCoords: n } = this, r = e.length, i = [];
    for (let l = 0; l < r; l += 1) {
      let s = e[l], o = n[l];
      for (let a of s)
        i.push(Object.assign(Object.assign({}, a), { thickness: this.getEntryThickness(a), levelCoord: o }));
    }
    return i;
  }
}
function td(t) {
  return t.span.end;
}
function Dr(t) {
  return t.index + ":" + t.span.start;
}
function Dp(t, e) {
  let n = Math.max(t.start, e.start), r = Math.min(t.end, e.end);
  return n < r ? { start: n, end: r } : null;
}
function js(t, e, n) {
  t.splice(e, 0, n);
}
function nd(t, e, n) {
  let r = 0, i = t.length;
  if (!i || e < n(t[r]))
    return [0, 0];
  if (e > n(t[i - 1]))
    return [i, 0];
  for (; r < i; ) {
    let l = Math.floor(r + (i - r) / 2), s = n(t[l]);
    if (e < s)
      i = l;
    else if (e > s)
      r = l + 1;
    else
      return [l, 1];
  }
  return [r, 0];
}
function S0(t, e) {
  return !t || e > 10 ? te({ weekday: "short" }) : e > 1 ? te({ weekday: "short", month: "numeric", day: "numeric", omitCommas: !0 }) : te({ weekday: "long" });
}
const Rp = "fc-col-header-cell";
function xp(t) {
  return t.text;
}
class C0 extends W {
  render() {
    let { dateEnv: e, options: n, theme: r, viewApi: i } = this.context, { props: l } = this, { date: s, dateProfile: o } = l, a = nu(s, l.todayRange, null, o), u = [Rp].concat(Yl(a, r)), c = e.format(s, l.dayHeaderFormat), d = !a.isDisabled && l.colCnt > 1 ? Yr(this.context, s) : {}, f = e.toDate(s);
    e.namedTimeZoneImpl && (f = Ht(f, 36e5));
    let h = Object.assign(Object.assign(Object.assign({ date: f, view: i }, l.extraRenderProps), { text: c }), a);
    return y(Fe, { elTag: "th", elClasses: u, elAttrs: Object.assign({ role: "columnheader", colSpan: l.colSpan, "data-date": a.isDisabled ? void 0 : ei(s) }, l.extraDataAttrs), renderProps: h, generatorName: "dayHeaderContent", customGenerator: n.dayHeaderContent, defaultGenerator: xp, classNameGenerator: n.dayHeaderClassNames, didMount: n.dayHeaderDidMount, willUnmount: n.dayHeaderWillUnmount }, (m) => y("div", { className: "fc-scrollgrid-sync-inner" }, !a.isDisabled && y(m, { elTag: "a", elAttrs: d, elClasses: [
      "fc-col-header-cell-cushion",
      l.isSticky && "fc-sticky"
    ] })));
  }
}
const _0 = te({ weekday: "long" });
class k0 extends W {
  render() {
    let { props: e } = this, { dateEnv: n, theme: r, viewApi: i, options: l } = this.context, s = ne(/* @__PURE__ */ new Date(2592e5), e.dow), o = {
      dow: e.dow,
      isDisabled: !1,
      isFuture: !1,
      isPast: !1,
      isToday: !1,
      isOther: !1
    }, a = n.format(s, e.dayHeaderFormat), u = Object.assign(Object.assign(Object.assign(Object.assign({
      // TODO: make this public?
      date: s
    }, o), { view: i }), e.extraRenderProps), { text: a });
    return y(Fe, { elTag: "th", elClasses: [
      Rp,
      ...Yl(o, r),
      ...e.extraClassNames || []
    ], elAttrs: Object.assign({ role: "columnheader", colSpan: e.colSpan }, e.extraDataAttrs), renderProps: u, generatorName: "dayHeaderContent", customGenerator: l.dayHeaderContent, defaultGenerator: xp, classNameGenerator: l.dayHeaderClassNames, didMount: l.dayHeaderDidMount, willUnmount: l.dayHeaderWillUnmount }, (c) => y(
      "div",
      { className: "fc-scrollgrid-sync-inner" },
      y(c, { elTag: "a", elClasses: [
        "fc-col-header-cell-cushion",
        e.isSticky && "fc-sticky"
      ], elAttrs: {
        "aria-label": n.format(s, _0)
      } })
    ));
  }
}
class D0 extends W {
  constructor() {
    super(...arguments), this.createDayHeaderFormatter = z(R0);
  }
  render() {
    let { context: e } = this, { dates: n, dateProfile: r, datesRepDistinctDays: i, renderIntro: l } = this.props, s = this.createDayHeaderFormatter(e.options.dayHeaderFormat, i, n.length);
    return y(ii, { unit: "day" }, (o, a) => y(
      "tr",
      { role: "row" },
      l && l("day"),
      n.map((u) => i ? y(C0, { key: u.toISOString(), date: u, dateProfile: r, todayRange: a, colCnt: n.length, dayHeaderFormat: s }) : y(k0, { key: u.getUTCDay(), dow: u.getUTCDay(), dayHeaderFormat: s }))
    ));
  }
}
function R0(t, e, n) {
  return t || S0(e, n);
}
class x0 {
  constructor(e, n) {
    let r = e.start, { end: i } = e, l = [], s = [], o = -1;
    for (; r < i; )
      n.isHiddenDay(r) ? l.push(o + 0.5) : (o += 1, l.push(o), s.push(r)), r = ne(r, 1);
    this.dates = s, this.indices = l, this.cnt = s.length;
  }
  sliceRange(e) {
    let n = this.getDateDayIndex(e.start), r = this.getDateDayIndex(ne(e.end, -1)), i = Math.max(0, n), l = Math.min(this.cnt - 1, r);
    return i = Math.ceil(i), l = Math.floor(l), i <= l ? {
      firstIndex: i,
      lastIndex: l,
      isStart: n === i,
      isEnd: r === l
    } : null;
  }
  // Given a date, returns its chronolocial cell-index from the first cell of the grid.
  // If the date lies between cells (because of hiddenDays), returns a floating-point value between offsets.
  // If before the first offset, returns a negative number.
  // If after the last offset, returns an offset past the last cell offset.
  // Only works for *start* dates of cells. Will not work for exclusive end dates for cells.
  getDateDayIndex(e) {
    let { indices: n } = this, r = Math.floor(gn(this.dates[0], e));
    return r < 0 ? n[0] - 1 : r >= n.length ? n[n.length - 1] + 1 : n[r];
  }
}
class T0 {
  constructor(e, n) {
    let { dates: r } = e, i, l, s;
    if (n) {
      for (l = r[0].getUTCDay(), i = 1; i < r.length && r[i].getUTCDay() !== l; i += 1)
        ;
      s = Math.ceil(r.length / i);
    } else
      s = 1, i = r.length;
    this.rowCnt = s, this.colCnt = i, this.daySeries = e, this.cells = this.buildCells(), this.headerDates = this.buildHeaderDates();
  }
  buildCells() {
    let e = [];
    for (let n = 0; n < this.rowCnt; n += 1) {
      let r = [];
      for (let i = 0; i < this.colCnt; i += 1)
        r.push(this.buildCell(n, i));
      e.push(r);
    }
    return e;
  }
  buildCell(e, n) {
    let r = this.daySeries.dates[e * this.colCnt + n];
    return {
      key: r.toISOString(),
      date: r
    };
  }
  buildHeaderDates() {
    let e = [];
    for (let n = 0; n < this.colCnt; n += 1)
      e.push(this.cells[0][n].date);
    return e;
  }
  sliceRange(e) {
    let { colCnt: n } = this, r = this.daySeries.sliceRange(e), i = [];
    if (r) {
      let { firstIndex: l, lastIndex: s } = r, o = l;
      for (; o <= s; ) {
        let a = Math.floor(o / n), u = Math.min((a + 1) * n, s + 1);
        i.push({
          row: a,
          firstCol: o % n,
          lastCol: (u - 1) % n,
          isStart: r.isStart && o === l,
          isEnd: r.isEnd && u - 1 === s
        }), o = u;
      }
    }
    return i;
  }
}
class b0 {
  constructor() {
    this.sliceBusinessHours = z(this._sliceBusinessHours), this.sliceDateSelection = z(this._sliceDateSpan), this.sliceEventStore = z(this._sliceEventStore), this.sliceEventDrag = z(this._sliceInteraction), this.sliceEventResize = z(this._sliceInteraction), this.forceDayIfListItem = !1;
  }
  sliceProps(e, n, r, i, ...l) {
    let { eventUiBases: s } = e, o = this.sliceEventStore(e.eventStore, s, n, r, ...l);
    return {
      dateSelectionSegs: this.sliceDateSelection(e.dateSelection, n, r, s, i, ...l),
      businessHourSegs: this.sliceBusinessHours(e.businessHours, n, r, i, ...l),
      fgEventSegs: o.fg,
      bgEventSegs: o.bg,
      eventDrag: this.sliceEventDrag(e.eventDrag, s, n, r, ...l),
      eventResize: this.sliceEventResize(e.eventResize, s, n, r, ...l),
      eventSelection: e.eventSelection
    };
  }
  sliceNowDate(e, n, r, i, ...l) {
    return this._sliceDateSpan(
      { range: { start: e, end: Ht(e, 1) }, allDay: !1 },
      // add 1 ms, protect against null range
      n,
      r,
      {},
      i,
      ...l
    );
  }
  _sliceBusinessHours(e, n, r, i, ...l) {
    return e ? this._sliceEventStore(ri(e, xi(n, !!r), i), {}, n, r, ...l).bg : [];
  }
  _sliceEventStore(e, n, r, i, ...l) {
    if (e) {
      let s = Wo(e, n, xi(r, !!i), i);
      return {
        bg: this.sliceEventRanges(s.bg, l),
        fg: this.sliceEventRanges(s.fg, l)
      };
    }
    return { bg: [], fg: [] };
  }
  _sliceInteraction(e, n, r, i, ...l) {
    if (!e)
      return null;
    let s = Wo(e.mutatedEvents, n, xi(r, !!i), i);
    return {
      segs: this.sliceEventRanges(s.fg, l),
      affectedInstances: e.affectedEvents.instances,
      isEvent: e.isEvent
    };
  }
  _sliceDateSpan(e, n, r, i, l, ...s) {
    if (!e)
      return [];
    let o = xi(n, !!r), a = cn(e.range, o);
    if (a) {
      e = Object.assign(Object.assign({}, e), { range: a });
      let u = l0(e, i, l), c = this.sliceRange(e.range, ...s);
      for (let d of c)
        d.eventRange = u;
      return c;
    }
    return [];
  }
  /*
  "complete" seg means it has component and eventRange
  */
  sliceEventRanges(e, n) {
    let r = [];
    for (let i of e)
      r.push(...this.sliceEventRange(i, n));
    return r;
  }
  /*
  "complete" seg means it has component and eventRange
  */
  sliceEventRange(e, n) {
    let r = e.range;
    this.forceDayIfListItem && e.ui.display === "list-item" && (r = {
      start: r.start,
      end: ne(r.start, 1)
    });
    let i = this.sliceRange(r, ...n);
    for (let l of i)
      l.eventRange = e, l.isStart = e.isStart && l.isStart, l.isEnd = e.isEnd && l.isEnd;
    return i;
  }
}
function xi(t, e) {
  let n = t.activeRange;
  return e ? n : {
    start: Ht(n.start, t.slotMinTime.milliseconds),
    end: Ht(n.end, t.slotMaxTime.milliseconds - 864e5)
    // 864e5 = ms in a day
  };
}
const Ti = /^(visible|hidden)$/;
class Tp extends W {
  constructor() {
    super(...arguments), this.handleEl = (e) => {
      this.el = e, nt(this.props.elRef, e);
    };
  }
  render() {
    let { props: e } = this, { liquid: n, liquidIsAbsolute: r } = e, i = n && r, l = ["fc-scroller"];
    return n && (r ? l.push("fc-scroller-liquid-absolute") : l.push("fc-scroller-liquid")), y("div", { ref: this.handleEl, className: l.join(" "), style: {
      overflowX: e.overflowX,
      overflowY: e.overflowY,
      left: i && -(e.overcomeLeft || 0) || "",
      right: i && -(e.overcomeRight || 0) || "",
      bottom: i && -(e.overcomeBottom || 0) || "",
      marginLeft: !i && -(e.overcomeLeft || 0) || "",
      marginRight: !i && -(e.overcomeRight || 0) || "",
      marginBottom: !i && -(e.overcomeBottom || 0) || "",
      maxHeight: e.maxHeight || ""
    } }, e.children);
  }
  needsXScrolling() {
    if (Ti.test(this.props.overflowX))
      return !1;
    let { el: e } = this, n = this.el.getBoundingClientRect().width - this.getYScrollbarWidth(), { children: r } = e;
    for (let i = 0; i < r.length; i += 1)
      if (r[i].getBoundingClientRect().width > n)
        return !0;
    return !1;
  }
  needsYScrolling() {
    if (Ti.test(this.props.overflowY))
      return !1;
    let { el: e } = this, n = this.el.getBoundingClientRect().height - this.getXScrollbarWidth(), { children: r } = e;
    for (let i = 0; i < r.length; i += 1)
      if (r[i].getBoundingClientRect().height > n)
        return !0;
    return !1;
  }
  getXScrollbarWidth() {
    return Ti.test(this.props.overflowX) ? 0 : this.el.offsetHeight - this.el.clientHeight;
  }
  getYScrollbarWidth() {
    return Ti.test(this.props.overflowY) ? 0 : this.el.offsetWidth - this.el.clientWidth;
  }
}
class tn {
  constructor(e) {
    this.masterCallback = e, this.currentMap = {}, this.depths = {}, this.callbackMap = {}, this.handleValue = (n, r) => {
      let { depths: i, currentMap: l } = this, s = !1, o = !1;
      n !== null ? (s = r in l, l[r] = n, i[r] = (i[r] || 0) + 1, o = !0) : (i[r] -= 1, i[r] || (delete l[r], delete this.callbackMap[r], s = !0)), this.masterCallback && (s && this.masterCallback(null, String(r)), o && this.masterCallback(n, String(r)));
    };
  }
  createRef(e) {
    let n = this.callbackMap[e];
    return n || (n = this.callbackMap[e] = (r) => {
      this.handleValue(r, String(e));
    }), n;
  }
  // TODO: check callers that don't care about order. should use getAll instead
  // NOTE: this method has become less valuable now that we are encouraged to map order by some other index
  // TODO: provide ONE array-export function, buildArray, which fails on non-numeric indexes. caller can manipulate and "collect"
  collect(e, n, r) {
    return Xy(this.currentMap, e, n, r);
  }
  getAll() {
    return Ga(this.currentMap);
  }
}
function N0(t) {
  let e = ey(t, ".fc-scrollgrid-shrink"), n = 0;
  for (let r of e)
    n = Math.max(n, cy(r));
  return Math.ceil(n);
}
function bp(t, e) {
  return t.liquid && e.liquid;
}
function M0(t, e) {
  return e.maxHeight != null || // if its possible for the height to max out, we might need scrollbars
  bp(t, e);
}
function I0(t, e, n, r) {
  let { expandRows: i } = n;
  return typeof e.content == "function" ? e.content(n) : y("table", {
    role: "presentation",
    className: [
      e.tableClassName,
      t.syncRowHeights ? "fc-scrollgrid-sync-table" : ""
    ].join(" "),
    style: {
      minWidth: n.tableMinWidth,
      width: n.clientWidth,
      height: i ? n.clientHeight : ""
      // css `height` on a <table> serves as a min-height
    }
  }, n.tableColGroupNode, y(r ? "thead" : "tbody", {
    role: "presentation"
  }, typeof e.rowContent == "function" ? e.rowContent(n) : e.rowContent));
}
function O0(t, e) {
  return pt(t, e, Be);
}
function P0(t, e) {
  let n = [];
  for (let r of t) {
    let i = r.span || 1;
    for (let l = 0; l < i; l += 1)
      n.push(y("col", { style: {
        width: r.width === "shrink" ? z0(e) : r.width || "",
        minWidth: r.minWidth || ""
      } }));
  }
  return y("colgroup", {}, ...n);
}
function z0(t) {
  return t ?? 4;
}
function j0(t) {
  for (let e of t)
    if (e.width === "shrink")
      return !0;
  return !1;
}
function H0(t, e) {
  let n = [
    "fc-scrollgrid",
    e.theme.getClass("table")
  ];
  return t && n.push("fc-scrollgrid-liquid"), n;
}
function B0(t, e) {
  let n = [
    "fc-scrollgrid-section",
    `fc-scrollgrid-section-${t.type}`,
    t.className
    // used?
  ];
  return e && t.liquid && t.maxHeight == null && n.push("fc-scrollgrid-section-liquid"), t.isSticky && n.push("fc-scrollgrid-section-sticky"), n;
}
function F0(t) {
  return y("div", { className: "fc-scrollgrid-sticky-shim", style: {
    width: t.clientWidth,
    minWidth: t.tableMinWidth
  } });
}
function rd(t) {
  let { stickyHeaderDates: e } = t;
  return (e == null || e === "auto") && (e = t.height === "auto" || t.viewHeight === "auto"), e;
}
function L0(t) {
  let { stickyFooterScrollbar: e } = t;
  return (e == null || e === "auto") && (e = t.height === "auto" || t.viewHeight === "auto"), e;
}
class Np extends W {
  constructor() {
    super(...arguments), this.processCols = z((e) => e, O0), this.renderMicroColGroup = z(P0), this.scrollerRefs = new tn(), this.scrollerElRefs = new tn(this._handleScrollerEl.bind(this)), this.state = {
      shrinkWidth: null,
      forceYScrollbars: !1,
      scrollerClientWidths: {},
      scrollerClientHeights: {}
    }, this.handleSizing = () => {
      this.safeSetState(Object.assign({ shrinkWidth: this.computeShrinkWidth() }, this.computeScrollerDims()));
    };
  }
  render() {
    let { props: e, state: n, context: r } = this, i = e.sections || [], l = this.processCols(e.cols), s = this.renderMicroColGroup(l, n.shrinkWidth), o = H0(e.liquid, r);
    e.collapsibleWidth && o.push("fc-scrollgrid-collapsible");
    let a = i.length, u = 0, c, d = [], f = [], h = [];
    for (; u < a && (c = i[u]).type === "header"; )
      d.push(this.renderSection(c, s, !0)), u += 1;
    for (; u < a && (c = i[u]).type === "body"; )
      f.push(this.renderSection(c, s, !1)), u += 1;
    for (; u < a && (c = i[u]).type === "footer"; )
      h.push(this.renderSection(c, s, !0)), u += 1;
    let m = !_p();
    const E = { role: "rowgroup" };
    return y("table", {
      role: "grid",
      className: o.join(" "),
      style: { height: e.height }
    }, !!(!m && d.length) && y("thead", E, ...d), !!(!m && f.length) && y("tbody", E, ...f), !!(!m && h.length) && y("tfoot", E, ...h), m && y("tbody", E, ...d, ...f, ...h));
  }
  renderSection(e, n, r) {
    return "outerContent" in e ? y(Q, { key: e.key }, e.outerContent) : y("tr", { key: e.key, role: "presentation", className: B0(e, this.props.liquid).join(" ") }, this.renderChunkTd(e, n, e.chunk, r));
  }
  renderChunkTd(e, n, r, i) {
    if ("outerContent" in r)
      return r.outerContent;
    let { props: l } = this, { forceYScrollbars: s, scrollerClientWidths: o, scrollerClientHeights: a } = this.state, u = M0(l, e), c = bp(l, e), d = l.liquid ? s ? "scroll" : u ? "auto" : "hidden" : "visible", f = e.key, h = I0(e, r, {
      tableColGroupNode: n,
      tableMinWidth: "",
      clientWidth: !l.collapsibleWidth && o[f] !== void 0 ? o[f] : null,
      clientHeight: a[f] !== void 0 ? a[f] : null,
      expandRows: e.expandRows,
      syncRowHeights: !1,
      rowSyncHeights: [],
      reportRowHeightChange: () => {
      }
    }, i);
    return y(i ? "th" : "td", {
      ref: r.elRef,
      role: "presentation"
    }, y(
      "div",
      { className: `fc-scroller-harness${c ? " fc-scroller-harness-liquid" : ""}` },
      y(Tp, { ref: this.scrollerRefs.createRef(f), elRef: this.scrollerElRefs.createRef(f), overflowY: d, overflowX: l.liquid ? "hidden" : "visible", maxHeight: e.maxHeight, liquid: c, liquidIsAbsolute: !0 }, h)
    ));
  }
  _handleScrollerEl(e, n) {
    let r = U0(this.props.sections, n);
    r && nt(r.chunk.scrollerElRef, e);
  }
  componentDidMount() {
    this.handleSizing(), this.context.addResizeHandler(this.handleSizing);
  }
  componentDidUpdate() {
    this.handleSizing();
  }
  componentWillUnmount() {
    this.context.removeResizeHandler(this.handleSizing);
  }
  computeShrinkWidth() {
    return j0(this.props.cols) ? N0(this.scrollerElRefs.getAll()) : 0;
  }
  computeScrollerDims() {
    let e = m0(), { scrollerRefs: n, scrollerElRefs: r } = this, i = !1, l = {}, s = {};
    for (let o in n.currentMap) {
      let a = n.currentMap[o];
      if (a && a.needsYScrolling()) {
        i = !0;
        break;
      }
    }
    for (let o of this.props.sections) {
      let a = o.key, u = r.currentMap[a];
      if (u) {
        let c = u.parentNode;
        l[a] = Math.floor(c.getBoundingClientRect().width - (i ? e.y : 0)), s[a] = Math.floor(c.getBoundingClientRect().height);
      }
    }
    return { forceYScrollbars: i, scrollerClientWidths: l, scrollerClientHeights: s };
  }
}
Np.addStateEquality({
  scrollerClientWidths: Be,
  scrollerClientHeights: Be
});
function U0(t, e) {
  for (let n of t)
    if (n.key === e)
      return n;
  return null;
}
class Zl extends W {
  constructor() {
    super(...arguments), this.buildPublicEvent = z((e, n, r) => new Pe(e, n, r)), this.handleEl = (e) => {
      this.el = e, nt(this.props.elRef, e), e && Xc(e, this.props.seg);
    };
  }
  render() {
    const { props: e, context: n } = this, { options: r } = n, { seg: i } = e, { eventRange: l } = i, { ui: s } = l, o = {
      event: this.buildPublicEvent(n, l.def, l.instance),
      view: n.viewApi,
      timeText: e.timeText,
      textColor: s.textColor,
      backgroundColor: s.backgroundColor,
      borderColor: s.borderColor,
      isDraggable: !e.disableDragging && qE(i, n),
      isStartResizable: !e.disableResizing && KE(i, n),
      isEndResizable: !e.disableResizing && XE(i),
      isMirror: !!(e.isDragging || e.isResizing || e.isDateSelecting),
      isStart: !!i.isStart,
      isEnd: !!i.isEnd,
      isPast: !!e.isPast,
      isFuture: !!e.isFuture,
      isToday: !!e.isToday,
      isSelected: !!e.isSelected,
      isDragging: !!e.isDragging,
      isResizing: !!e.isResizing
    };
    return y(Fe, { elRef: this.handleEl, elTag: e.elTag, elAttrs: e.elAttrs, elClasses: [
      ...JE(o),
      ...i.eventRange.ui.classNames,
      ...e.elClasses || []
    ], elStyle: e.elStyle, renderProps: o, generatorName: "eventContent", customGenerator: r.eventContent, defaultGenerator: e.defaultGenerator, classNameGenerator: r.eventClassNames, didMount: r.eventDidMount, willUnmount: r.eventWillUnmount }, e.children);
  }
  componentDidUpdate(e) {
    this.el && this.props.seg !== e.seg && Xc(this.el, this.props.seg);
  }
}
class Mp extends W {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i } = e, { ui: l } = i.eventRange, s = r.eventTimeFormat || e.defaultTimeFormat, o = kr(i, s, n, e.defaultDisplayEventTime, e.defaultDisplayEventEnd);
    return y(Zl, Object.assign({}, e, { elTag: "a", elStyle: {
      borderColor: l.borderColor,
      backgroundColor: l.backgroundColor
    }, elAttrs: tu(i, n), defaultGenerator: V0, timeText: o }), (a, u) => y(
      Q,
      null,
      y(a, { elTag: "div", elClasses: ["fc-event-main"], elStyle: { color: u.textColor } }),
      !!u.isStartResizable && y("div", { className: "fc-event-resizer fc-event-resizer-start" }),
      !!u.isEndResizable && y("div", { className: "fc-event-resizer fc-event-resizer-end" })
    ));
  }
}
Mp.addPropsEquality({
  seg: Be
});
function V0(t) {
  return y(
    "div",
    { className: "fc-event-main-frame" },
    t.timeText && y("div", { className: "fc-event-time" }, t.timeText),
    y(
      "div",
      { className: "fc-event-title-container" },
      y("div", { className: "fc-event-title fc-sticky" }, t.event.title || y(Q, null, " "))
    )
  );
}
const W0 = te({ day: "numeric" });
class Ip extends W {
  constructor() {
    super(...arguments), this.refineRenderProps = $i($0);
  }
  render() {
    let { props: e, context: n } = this, { options: r } = n, i = this.refineRenderProps({
      date: e.date,
      dateProfile: e.dateProfile,
      todayRange: e.todayRange,
      isMonthStart: e.isMonthStart || !1,
      showDayNumber: e.showDayNumber,
      extraRenderProps: e.extraRenderProps,
      viewApi: n.viewApi,
      dateEnv: n.dateEnv,
      monthStartFormat: r.monthStartFormat
    });
    return y(Fe, { elRef: e.elRef, elTag: e.elTag, elAttrs: Object.assign(Object.assign({}, e.elAttrs), i.isDisabled ? {} : { "data-date": ei(e.date) }), elClasses: [
      ...Yl(i, n.theme),
      ...e.elClasses || []
    ], elStyle: e.elStyle, renderProps: i, generatorName: "dayCellContent", customGenerator: r.dayCellContent, defaultGenerator: e.defaultGenerator, classNameGenerator: (
      // don't use custom classNames if disabled
      i.isDisabled ? void 0 : r.dayCellClassNames
    ), didMount: r.dayCellDidMount, willUnmount: r.dayCellWillUnmount }, e.children);
  }
}
function Op(t) {
  return !!(t.dayCellContent || Fo("dayCellContent", t));
}
function $0(t) {
  let { date: e, dateEnv: n, dateProfile: r, isMonthStart: i } = t, l = nu(e, t.todayRange, null, r), s = t.showDayNumber ? n.format(e, i ? t.monthStartFormat : W0) : "";
  return Object.assign(Object.assign(Object.assign({ date: n.toDate(e), view: t.viewApi }, l), {
    isMonthStart: i,
    dayNumberText: s
  }), t.extraRenderProps);
}
class Q0 extends W {
  render() {
    let { props: e } = this, { seg: n } = e;
    return y(Zl, { elTag: "div", elClasses: ["fc-bg-event"], elStyle: { backgroundColor: n.eventRange.ui.backgroundColor }, defaultGenerator: G0, seg: n, timeText: "", isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: !1, isPast: e.isPast, isFuture: e.isFuture, isToday: e.isToday, disableDragging: !0, disableResizing: !0 });
  }
}
function G0(t) {
  let { title: e } = t.event;
  return e && y("div", { className: "fc-event-title" }, t.event.title);
}
function Y0(t) {
  return y("div", { className: `fc-${t}` });
}
const Z0 = (t) => y(mn.Consumer, null, (e) => {
  let { dateEnv: n, options: r } = e, { date: i } = t, l = r.weekNumberFormat || t.defaultFormat, s = n.computeWeekNumber(i), o = n.format(i, l), a = { num: s, text: o, date: i };
  return y(
    Fe,
    { elRef: t.elRef, elTag: t.elTag, elAttrs: t.elAttrs, elClasses: t.elClasses, elStyle: t.elStyle, renderProps: a, generatorName: "weekNumberContent", customGenerator: r.weekNumberContent, defaultGenerator: q0, classNameGenerator: r.weekNumberClassNames, didMount: r.weekNumberDidMount, willUnmount: r.weekNumberWillUnmount },
    t.children
  );
});
function q0(t) {
  return t.text;
}
const Hs = 10;
class K0 extends W {
  constructor() {
    super(...arguments), this.state = {
      titleId: Ot()
    }, this.handleRootEl = (e) => {
      this.rootEl = e, this.props.elRef && nt(this.props.elRef, e);
    }, this.handleDocumentMouseDown = (e) => {
      const n = ry(e);
      this.rootEl.contains(n) || this.handleCloseClick();
    }, this.handleDocumentKeyDown = (e) => {
      e.key === "Escape" && this.handleCloseClick();
    }, this.handleCloseClick = () => {
      let { onClose: e } = this.props;
      e && e();
    };
  }
  render() {
    let { theme: e, options: n } = this.context, { props: r, state: i } = this, l = [
      "fc-popover",
      e.getClass("popover")
    ].concat(r.extraClassNames || []);
    return Hv(y(
      "div",
      Object.assign({}, r.extraAttrs, { id: r.id, className: l.join(" "), "aria-labelledby": i.titleId, ref: this.handleRootEl }),
      y(
        "div",
        { className: "fc-popover-header " + e.getClass("popoverHeader") },
        y("span", { className: "fc-popover-title", id: i.titleId }, r.title),
        y("span", { className: "fc-popover-close " + e.getIconClass("close"), title: n.closeHint, onClick: this.handleCloseClick })
      ),
      y("div", { className: "fc-popover-body " + e.getClass("popoverContent") }, r.children)
    ), r.parentEl);
  }
  componentDidMount() {
    document.addEventListener("mousedown", this.handleDocumentMouseDown), document.addEventListener("keydown", this.handleDocumentKeyDown), this.updateSize();
  }
  componentWillUnmount() {
    document.removeEventListener("mousedown", this.handleDocumentMouseDown), document.removeEventListener("keydown", this.handleDocumentKeyDown);
  }
  updateSize() {
    let { isRtl: e } = this.context, { alignmentEl: n, alignGridTop: r } = this.props, { rootEl: i } = this, l = E0(n);
    if (l) {
      let s = i.getBoundingClientRect(), o = r ? lt(n, ".fc-scrollgrid").getBoundingClientRect().top : l.top, a = e ? l.right - s.width : l.left;
      o = Math.max(o, Hs), a = Math.min(a, document.documentElement.clientWidth - Hs - s.width), a = Math.max(a, Hs);
      let u = i.offsetParent.getBoundingClientRect();
      ny(i, {
        top: o - u.top,
        left: a - u.left
      });
    }
  }
}
class X0 extends Ut {
  constructor() {
    super(...arguments), this.handleRootEl = (e) => {
      this.rootEl = e, e ? this.context.registerInteractiveComponent(this, {
        el: e,
        useEventCenter: !1
      }) : this.context.unregisterInteractiveComponent(this);
    };
  }
  render() {
    let { options: e, dateEnv: n } = this.context, { props: r } = this, { startDate: i, todayRange: l, dateProfile: s } = r, o = n.format(i, e.dayPopoverFormat);
    return y(Ip, { elRef: this.handleRootEl, date: i, dateProfile: s, todayRange: l }, (a, u, c) => y(
      K0,
      { elRef: c.ref, id: r.id, title: o, extraClassNames: ["fc-more-popover"].concat(c.className || []), extraAttrs: c, parentEl: r.parentEl, alignmentEl: r.alignmentEl, alignGridTop: r.alignGridTop, onClose: r.onClose },
      Op(e) && y(a, { elTag: "div", elClasses: ["fc-more-popover-misc"] }),
      r.children
    ));
  }
  queryHit(e, n, r, i) {
    let { rootEl: l, props: s } = this;
    return e >= 0 && e < r && n >= 0 && n < i ? {
      dateProfile: s.dateProfile,
      dateSpan: Object.assign({ allDay: !s.forceTimed, range: {
        start: s.startDate,
        end: s.endDate
      } }, s.extraDateSpan),
      dayEl: l,
      rect: {
        left: 0,
        top: 0,
        right: r,
        bottom: i
      },
      layer: 1
      // important when comparing with hits from other components
    } : null;
  }
}
class J0 extends W {
  constructor() {
    super(...arguments), this.state = {
      isPopoverOpen: !1,
      popoverId: Ot()
    }, this.handleLinkEl = (e) => {
      this.linkEl = e, this.props.elRef && nt(this.props.elRef, e);
    }, this.handleClick = (e) => {
      let { props: n, context: r } = this, { moreLinkClick: i } = r.options, l = id(n).start;
      function s(o) {
        let { def: a, instance: u, range: c } = o.eventRange;
        return {
          event: new Pe(r, a, u),
          start: r.dateEnv.toDate(c.start),
          end: r.dateEnv.toDate(c.end),
          isStart: o.isStart,
          isEnd: o.isEnd
        };
      }
      typeof i == "function" && (i = i({
        date: l,
        allDay: !!n.allDayDate,
        allSegs: n.allSegs.map(s),
        hiddenSegs: n.hiddenSegs.map(s),
        jsEvent: e,
        view: r.viewApi
      })), !i || i === "popover" ? this.setState({ isPopoverOpen: !0 }) : typeof i == "string" && r.calendarApi.zoomTo(l, i);
    }, this.handlePopoverClose = () => {
      this.setState({ isPopoverOpen: !1 });
    };
  }
  render() {
    let { props: e, state: n } = this;
    return y(mn.Consumer, null, (r) => {
      let { viewApi: i, options: l, calendarApi: s } = r, { moreLinkText: o } = l, { moreCnt: a } = e, u = id(e), c = typeof o == "function" ? o.call(s, a) : `+${a} ${o}`, d = Cr(l.moreLinkHint, [a], c), f = {
        num: a,
        shortText: `+${a}`,
        text: c,
        view: i
      };
      return y(
        Q,
        null,
        !!e.moreCnt && y(Fe, { elTag: e.elTag || "a", elRef: this.handleLinkEl, elClasses: [
          ...e.elClasses || [],
          "fc-more-link"
        ], elStyle: e.elStyle, elAttrs: Object.assign(Object.assign(Object.assign({}, e.elAttrs), ep(this.handleClick)), { title: d, "aria-expanded": n.isPopoverOpen, "aria-controls": n.isPopoverOpen ? n.popoverId : "" }), renderProps: f, generatorName: "moreLinkContent", customGenerator: l.moreLinkContent, defaultGenerator: e.defaultGenerator || ew, classNameGenerator: l.moreLinkClassNames, didMount: l.moreLinkDidMount, willUnmount: l.moreLinkWillUnmount }, e.children),
        n.isPopoverOpen && y(X0, { id: n.popoverId, startDate: u.start, endDate: u.end, dateProfile: e.dateProfile, todayRange: e.todayRange, extraDateSpan: e.extraDateSpan, parentEl: this.parentEl, alignmentEl: e.alignmentElRef ? e.alignmentElRef.current : this.linkEl, alignGridTop: e.alignGridTop, forceTimed: e.forceTimed, onClose: this.handlePopoverClose }, e.popoverContent())
      );
    });
  }
  componentDidMount() {
    this.updateParentEl();
  }
  componentDidUpdate() {
    this.updateParentEl();
  }
  updateParentEl() {
    this.linkEl && (this.parentEl = lt(this.linkEl, ".fc-view-harness"));
  }
}
function ew(t) {
  return t.text;
}
function id(t) {
  if (t.allDayDate)
    return {
      start: t.allDayDate,
      end: ne(t.allDayDate, 1)
    };
  let { hiddenSegs: e } = t;
  return {
    start: tw(e),
    end: rw(e)
  };
}
function tw(t) {
  return t.reduce(nw).eventRange.range.start;
}
function nw(t, e) {
  return t.eventRange.range.start < e.eventRange.range.start ? t : e;
}
function rw(t) {
  return t.reduce(iw).eventRange.range.end;
}
function iw(t, e) {
  return t.eventRange.range.end > e.eventRange.range.end ? t : e;
}
class lw {
  constructor() {
    this.handlers = [];
  }
  set(e) {
    this.currentValue = e;
    for (let n of this.handlers)
      n(e);
  }
  subscribe(e) {
    this.handlers.push(e), this.currentValue !== void 0 && e(this.currentValue);
  }
}
class sw extends lw {
  constructor() {
    super(...arguments), this.map = /* @__PURE__ */ new Map();
  }
  // for consistent order
  handle(e) {
    const { map: n } = this;
    let r = !1;
    e.isActive ? (n.set(e.id, e), r = !0) : n.has(e.id) && (n.delete(e.id), r = !0), r && this.set(n);
  }
}
const ow = [], Pp = {
  code: "en",
  week: {
    dow: 0,
    doy: 4
    // 4 days need to be within the year to be considered the first week
  },
  direction: "ltr",
  buttonText: {
    prev: "prev",
    next: "next",
    prevYear: "prev year",
    nextYear: "next year",
    year: "year",
    today: "today",
    month: "month",
    week: "week",
    day: "day",
    list: "list"
  },
  weekText: "W",
  weekTextLong: "Week",
  closeHint: "Close",
  timeHint: "Time",
  eventHint: "Event",
  allDayText: "all-day",
  moreLinkText: "more",
  noEventsText: "No events to display"
}, zp = Object.assign(Object.assign({}, Pp), {
  // Includes things we don't want other locales to inherit,
  // things that derive from other translatable strings.
  buttonHints: {
    prev: "Previous $0",
    next: "Next $0",
    today(t, e) {
      return e === "day" ? "Today" : `This ${t}`;
    }
  },
  viewHint: "$0 view",
  navLinkHint: "Go to $0",
  moreLinkHint(t) {
    return `Show ${t} more event${t === 1 ? "" : "s"}`;
  }
});
function aw(t) {
  let e = t.length > 0 ? t[0].code : "en", n = ow.concat(t), r = {
    en: zp
  };
  for (let i of n)
    r[i.code] = i;
  return {
    map: r,
    defaultCode: e
  };
}
function jp(t, e) {
  return typeof t == "object" && !Array.isArray(t) ? Hp(t.code, [t.code], t) : uw(t, e);
}
function uw(t, e) {
  let n = [].concat(t || []), r = cw(n, e) || zp;
  return Hp(t, n, r);
}
function cw(t, e) {
  for (let n = 0; n < t.length; n += 1) {
    let r = t[n].toLocaleLowerCase().split("-");
    for (let i = r.length; i > 0; i -= 1) {
      let l = r.slice(0, i).join("-");
      if (e[l])
        return e[l];
    }
  }
  return null;
}
function Hp(t, e, n) {
  let r = Qa([Pp, n], ["buttonText"]);
  delete r.code;
  let { week: i } = r;
  return delete r.week, {
    codeArg: t,
    codes: e,
    week: i,
    simpleNumberFormat: new Intl.NumberFormat(t),
    options: r
  };
}
function Vt(t) {
  return {
    majorVersionError: Qv,
    id: pn(),
    name: t.name,
    premiumReleaseDate: t.premiumReleaseDate ? new Date(t.premiumReleaseDate) : void 0,
    deps: t.deps || [],
    reducers: t.reducers || [],
    isLoadingFuncs: t.isLoadingFuncs || [],
    contextInit: [].concat(t.contextInit || []),
    eventRefiners: t.eventRefiners || {},
    eventDefMemberAdders: t.eventDefMemberAdders || [],
    eventSourceRefiners: t.eventSourceRefiners || {},
    isDraggableTransformers: t.isDraggableTransformers || [],
    eventDragMutationMassagers: t.eventDragMutationMassagers || [],
    eventDefMutationAppliers: t.eventDefMutationAppliers || [],
    dateSelectionTransformers: t.dateSelectionTransformers || [],
    datePointTransforms: t.datePointTransforms || [],
    dateSpanTransforms: t.dateSpanTransforms || [],
    views: t.views || {},
    viewPropsTransformers: t.viewPropsTransformers || [],
    isPropsValid: t.isPropsValid || null,
    externalDefTransforms: t.externalDefTransforms || [],
    viewContainerAppends: t.viewContainerAppends || [],
    eventDropTransformers: t.eventDropTransformers || [],
    componentInteractions: t.componentInteractions || [],
    calendarInteractions: t.calendarInteractions || [],
    themeClasses: t.themeClasses || {},
    eventSourceDefs: t.eventSourceDefs || [],
    cmdFormatter: t.cmdFormatter,
    recurringTypes: t.recurringTypes || [],
    namedTimeZonedImpl: t.namedTimeZonedImpl,
    initialView: t.initialView || "",
    elementDraggingImpl: t.elementDraggingImpl,
    optionChangeHandlers: t.optionChangeHandlers || {},
    scrollGridImpl: t.scrollGridImpl || null,
    listenerRefiners: t.listenerRefiners || {},
    optionRefiners: t.optionRefiners || {},
    propSetHandlers: t.propSetHandlers || {}
  };
}
function dw(t, e) {
  let n = {}, r = {
    premiumReleaseDate: void 0,
    reducers: [],
    isLoadingFuncs: [],
    contextInit: [],
    eventRefiners: {},
    eventDefMemberAdders: [],
    eventSourceRefiners: {},
    isDraggableTransformers: [],
    eventDragMutationMassagers: [],
    eventDefMutationAppliers: [],
    dateSelectionTransformers: [],
    datePointTransforms: [],
    dateSpanTransforms: [],
    views: {},
    viewPropsTransformers: [],
    isPropsValid: null,
    externalDefTransforms: [],
    viewContainerAppends: [],
    eventDropTransformers: [],
    componentInteractions: [],
    calendarInteractions: [],
    themeClasses: {},
    eventSourceDefs: [],
    cmdFormatter: null,
    recurringTypes: [],
    namedTimeZonedImpl: null,
    initialView: "",
    elementDraggingImpl: null,
    optionChangeHandlers: {},
    scrollGridImpl: null,
    listenerRefiners: {},
    optionRefiners: {},
    propSetHandlers: {}
  };
  function i(l) {
    for (let s of l) {
      const o = s.name, a = n[o];
      a === void 0 ? (n[o] = s.id, i(s.deps), r = hw(r, s)) : a !== s.id && console.warn(`Duplicate plugin '${o}'`);
    }
  }
  return t && i(t), i(e), r;
}
function fw() {
  let t = [], e = [], n;
  return (r, i) => ((!n || !pt(r, t) || !pt(i, e)) && (n = dw(r, i)), t = r, e = i, n);
}
function hw(t, e) {
  return {
    premiumReleaseDate: pw(t.premiumReleaseDate, e.premiumReleaseDate),
    reducers: t.reducers.concat(e.reducers),
    isLoadingFuncs: t.isLoadingFuncs.concat(e.isLoadingFuncs),
    contextInit: t.contextInit.concat(e.contextInit),
    eventRefiners: Object.assign(Object.assign({}, t.eventRefiners), e.eventRefiners),
    eventDefMemberAdders: t.eventDefMemberAdders.concat(e.eventDefMemberAdders),
    eventSourceRefiners: Object.assign(Object.assign({}, t.eventSourceRefiners), e.eventSourceRefiners),
    isDraggableTransformers: t.isDraggableTransformers.concat(e.isDraggableTransformers),
    eventDragMutationMassagers: t.eventDragMutationMassagers.concat(e.eventDragMutationMassagers),
    eventDefMutationAppliers: t.eventDefMutationAppliers.concat(e.eventDefMutationAppliers),
    dateSelectionTransformers: t.dateSelectionTransformers.concat(e.dateSelectionTransformers),
    datePointTransforms: t.datePointTransforms.concat(e.datePointTransforms),
    dateSpanTransforms: t.dateSpanTransforms.concat(e.dateSpanTransforms),
    views: Object.assign(Object.assign({}, t.views), e.views),
    viewPropsTransformers: t.viewPropsTransformers.concat(e.viewPropsTransformers),
    isPropsValid: e.isPropsValid || t.isPropsValid,
    externalDefTransforms: t.externalDefTransforms.concat(e.externalDefTransforms),
    viewContainerAppends: t.viewContainerAppends.concat(e.viewContainerAppends),
    eventDropTransformers: t.eventDropTransformers.concat(e.eventDropTransformers),
    calendarInteractions: t.calendarInteractions.concat(e.calendarInteractions),
    componentInteractions: t.componentInteractions.concat(e.componentInteractions),
    themeClasses: Object.assign(Object.assign({}, t.themeClasses), e.themeClasses),
    eventSourceDefs: t.eventSourceDefs.concat(e.eventSourceDefs),
    cmdFormatter: e.cmdFormatter || t.cmdFormatter,
    recurringTypes: t.recurringTypes.concat(e.recurringTypes),
    namedTimeZonedImpl: e.namedTimeZonedImpl || t.namedTimeZonedImpl,
    initialView: t.initialView || e.initialView,
    elementDraggingImpl: t.elementDraggingImpl || e.elementDraggingImpl,
    optionChangeHandlers: Object.assign(Object.assign({}, t.optionChangeHandlers), e.optionChangeHandlers),
    scrollGridImpl: e.scrollGridImpl || t.scrollGridImpl,
    listenerRefiners: Object.assign(Object.assign({}, t.listenerRefiners), e.listenerRefiners),
    optionRefiners: Object.assign(Object.assign({}, t.optionRefiners), e.optionRefiners),
    propSetHandlers: Object.assign(Object.assign({}, t.propSetHandlers), e.propSetHandlers)
  };
}
function pw(t, e) {
  return t === void 0 ? e : e === void 0 ? t : new Date(Math.max(t.valueOf(), e.valueOf()));
}
class Wt extends ni {
}
Wt.prototype.classes = {
  root: "fc-theme-standard",
  tableCellShaded: "fc-cell-shaded",
  buttonGroup: "fc-button-group",
  button: "fc-button fc-button-primary",
  buttonActive: "fc-button-active"
};
Wt.prototype.baseIconClass = "fc-icon";
Wt.prototype.iconClasses = {
  close: "fc-icon-x",
  prev: "fc-icon-chevron-left",
  next: "fc-icon-chevron-right",
  prevYear: "fc-icon-chevrons-left",
  nextYear: "fc-icon-chevrons-right"
};
Wt.prototype.rtlIconClasses = {
  prev: "fc-icon-chevron-right",
  next: "fc-icon-chevron-left",
  prevYear: "fc-icon-chevrons-right",
  nextYear: "fc-icon-chevrons-left"
};
Wt.prototype.iconOverrideOption = "buttonIcons";
Wt.prototype.iconOverrideCustomButtonOption = "icon";
Wt.prototype.iconOverridePrefix = "fc-icon-";
function gw(t, e) {
  let n = {}, r;
  for (r in t)
    Qo(r, n, t, e);
  for (r in e)
    Qo(r, n, t, e);
  return n;
}
function Qo(t, e, n, r) {
  if (e[t])
    return e[t];
  let i = mw(t, e, n, r);
  return i && (e[t] = i), i;
}
function mw(t, e, n, r) {
  let i = n[t], l = r[t], s = (c) => i && i[c] !== null ? i[c] : l && l[c] !== null ? l[c] : null, o = s("component"), a = s("superType"), u = null;
  if (a) {
    if (a === t)
      throw new Error("Can't have a custom view type that references itself");
    u = Qo(a, e, n, r);
  }
  return !o && u && (o = u.component), o ? {
    type: t,
    component: o,
    defaults: Object.assign(Object.assign({}, u ? u.defaults : {}), i ? i.rawOptions : {}),
    overrides: Object.assign(Object.assign({}, u ? u.overrides : {}), l ? l.rawOptions : {})
  } : null;
}
function ld(t) {
  return ti(t, vw);
}
function vw(t) {
  let e = typeof t == "function" ? { component: t } : t, { component: n } = e;
  return e.content ? n = sd(e) : n && !(n.prototype instanceof W) && (n = sd(Object.assign(Object.assign({}, e), { content: n }))), {
    superType: e.type,
    component: n,
    rawOptions: e
    // includes type and component too :(
  };
}
function sd(t) {
  return (e) => y(mn.Consumer, null, (n) => y(Fe, { elTag: "div", elClasses: ap(n.viewSpec), renderProps: Object.assign(Object.assign({}, e), { nextDayThreshold: n.options.nextDayThreshold }), generatorName: void 0, customGenerator: t.content, classNameGenerator: t.classNames, didMount: t.didMount, willUnmount: t.willUnmount }));
}
function yw(t, e, n, r) {
  let i = ld(t), l = ld(e.views), s = gw(i, l);
  return ti(s, (o) => Ew(o, l, e, n, r));
}
function Ew(t, e, n, r, i) {
  let l = t.overrides.duration || t.defaults.duration || r.duration || n.duration, s = null, o = "", a = "", u = {};
  if (l && (s = ww(l), s)) {
    let f = Bo(s);
    o = f.unit, f.value === 1 && (a = o, u = e[o] ? e[o].rawOptions : {});
  }
  let c = (f) => {
    let h = f.buttonText || {}, m = t.defaults.buttonTextKey;
    return m != null && h[m] != null ? h[m] : h[t.type] != null ? h[t.type] : h[a] != null ? h[a] : null;
  }, d = (f) => {
    let h = f.buttonHints || {}, m = t.defaults.buttonTextKey;
    return m != null && h[m] != null ? h[m] : h[t.type] != null ? h[t.type] : h[a] != null ? h[a] : null;
  };
  return {
    type: t.type,
    component: t.component,
    duration: s,
    durationUnit: o,
    singleUnit: a,
    optionDefaults: t.defaults,
    optionOverrides: Object.assign(Object.assign({}, u), t.overrides),
    buttonTextOverride: c(r) || c(n) || // constructor-specified buttonText lookup hash takes precedence
    t.overrides.buttonText,
    buttonTextDefault: c(i) || t.defaults.buttonText || c(_r) || t.type,
    // not DRY
    buttonTitleOverride: d(r) || d(n) || t.overrides.buttonHint,
    buttonTitleDefault: d(i) || t.defaults.buttonHint || d(_r)
    // will eventually fall back to buttonText
  };
}
let od = {};
function ww(t) {
  let e = JSON.stringify(t), n = od[e];
  return n === void 0 && (n = B(t), od[e] = n), n;
}
function Aw(t, e) {
  switch (e.type) {
    case "CHANGE_VIEW_TYPE":
      t = e.viewType;
  }
  return t;
}
function Sw(t, e) {
  switch (e.type) {
    case "CHANGE_DATE":
      return e.dateMarker;
    default:
      return t;
  }
}
function Cw(t, e, n) {
  let r = t.initialDate;
  return r != null ? e.createMarker(r) : n.getDateMarker();
}
function _w(t, e) {
  switch (e.type) {
    case "SET_OPTION":
      return Object.assign(Object.assign({}, t), { [e.optionName]: e.rawOptionValue });
    default:
      return t;
  }
}
function kw(t, e, n, r) {
  let i;
  switch (e.type) {
    case "CHANGE_VIEW_TYPE":
      return r.build(e.dateMarker || n);
    case "CHANGE_DATE":
      return r.build(e.dateMarker);
    case "PREV":
      if (i = r.buildPrev(t, n), i.isValid)
        return i;
      break;
    case "NEXT":
      if (i = r.buildNext(t, n), i.isValid)
        return i;
      break;
  }
  return t;
}
function Dw(t, e, n) {
  let r = e ? e.activeRange : null;
  return Fp({}, Iw(t, n), r, n);
}
function Rw(t, e, n, r) {
  let i = n ? n.activeRange : null;
  switch (e.type) {
    case "ADD_EVENT_SOURCES":
      return Fp(t, e.sources, i, r);
    case "REMOVE_EVENT_SOURCE":
      return Tw(t, e.sourceId);
    case "PREV":
    case "NEXT":
    case "CHANGE_DATE":
    case "CHANGE_VIEW_TYPE":
      return n ? Lp(t, i, r) : t;
    case "FETCH_EVENT_SOURCES":
      return ru(t, e.sourceIds ? (
        // why no type?
        rp(e.sourceIds)
      ) : Up(t, r), i, e.isRefetch || !1, r);
    case "RECEIVE_EVENTS":
    case "RECEIVE_EVENT_ERROR":
      return Mw(t, e.sourceId, e.fetchId, e.fetchRange);
    case "REMOVE_ALL_EVENT_SOURCES":
      return {};
    default:
      return t;
  }
}
function xw(t, e, n) {
  let r = e ? e.activeRange : null;
  return ru(t, Up(t, n), r, !0, n);
}
function Bp(t) {
  for (let e in t)
    if (t[e].isFetching)
      return !0;
  return !1;
}
function Fp(t, e, n, r) {
  let i = {};
  for (let l of e)
    i[l.sourceId] = l;
  return n && (i = Lp(i, n, r)), Object.assign(Object.assign({}, t), i);
}
function Tw(t, e) {
  return Zn(t, (n) => n.sourceId !== e);
}
function Lp(t, e, n) {
  return ru(t, Zn(t, (r) => bw(r, e, n)), e, !1, n);
}
function bw(t, e, n) {
  return Vp(t, n) ? !n.options.lazyFetching || !t.fetchRange || t.isFetching || // always cancel outdated in-progress fetches
  e.start < t.fetchRange.start || e.end > t.fetchRange.end : !t.latestFetchId;
}
function ru(t, e, n, r, i) {
  let l = {};
  for (let s in t) {
    let o = t[s];
    e[s] ? l[s] = Nw(o, n, r, i) : l[s] = o;
  }
  return l;
}
function Nw(t, e, n, r) {
  let { options: i, calendarApi: l } = r, s = r.pluginHooks.eventSourceDefs[t.sourceDefId], o = pn();
  return s.fetch({
    eventSource: t,
    range: e,
    isRefetch: n,
    context: r
  }, (a) => {
    let { rawEvents: u } = a;
    i.eventSourceSuccess && (u = i.eventSourceSuccess.call(l, u, a.response) || u), t.success && (u = t.success.call(l, u, a.response) || u), r.dispatch({
      type: "RECEIVE_EVENTS",
      sourceId: t.sourceId,
      fetchId: o,
      fetchRange: e,
      rawEvents: u
    });
  }, (a) => {
    let u = !1;
    i.eventSourceFailure && (i.eventSourceFailure.call(l, a), u = !0), t.failure && (t.failure(a), u = !0), u || console.warn(a.message, a), r.dispatch({
      type: "RECEIVE_EVENT_ERROR",
      sourceId: t.sourceId,
      fetchId: o,
      fetchRange: e,
      error: a
    });
  }), Object.assign(Object.assign({}, t), { isFetching: !0, latestFetchId: o });
}
function Mw(t, e, n, r) {
  let i = t[e];
  return i && // not already removed
  n === i.latestFetchId ? Object.assign(Object.assign({}, t), { [e]: Object.assign(Object.assign({}, i), { isFetching: !1, fetchRange: r }) }) : t;
}
function Up(t, e) {
  return Zn(t, (n) => Vp(n, e));
}
function Iw(t, e) {
  let n = gp(e), r = [].concat(t.eventSources || []), i = [];
  t.initialEvents && r.unshift(t.initialEvents), t.events && r.unshift(t.events);
  for (let l of r) {
    let s = pp(l, e, n);
    s && i.push(s);
  }
  return i;
}
function Vp(t, e) {
  return !e.pluginHooks.eventSourceDefs[t.sourceDefId].ignoreRange;
}
function Ow(t, e) {
  switch (e.type) {
    case "UNSELECT_DATES":
      return null;
    case "SELECT_DATES":
      return e.selection;
    default:
      return t;
  }
}
function Pw(t, e) {
  switch (e.type) {
    case "UNSELECT_EVENT":
      return "";
    case "SELECT_EVENT":
      return e.eventInstanceId;
    default:
      return t;
  }
}
function zw(t, e) {
  let n;
  switch (e.type) {
    case "UNSET_EVENT_DRAG":
      return null;
    case "SET_EVENT_DRAG":
      return n = e.state, {
        affectedEvents: n.affectedEvents,
        mutatedEvents: n.mutatedEvents,
        isEvent: n.isEvent
      };
    default:
      return t;
  }
}
function jw(t, e) {
  let n;
  switch (e.type) {
    case "UNSET_EVENT_RESIZE":
      return null;
    case "SET_EVENT_RESIZE":
      return n = e.state, {
        affectedEvents: n.affectedEvents,
        mutatedEvents: n.mutatedEvents,
        isEvent: n.isEvent
      };
    default:
      return t;
  }
}
function Hw(t, e, n, r, i) {
  let l = t.headerToolbar ? ad(t.headerToolbar, t, e, n, r, i) : null, s = t.footerToolbar ? ad(t.footerToolbar, t, e, n, r, i) : null;
  return { header: l, footer: s };
}
function ad(t, e, n, r, i, l) {
  let s = {}, o = [], a = !1;
  for (let u in t) {
    let c = t[u], d = Bw(c, e, n, r, i, l);
    s[u] = d.widgets, o.push(...d.viewsWithButtons), a = a || d.hasTitle;
  }
  return { sectionWidgets: s, viewsWithButtons: o, hasTitle: a };
}
function Bw(t, e, n, r, i, l) {
  let s = e.direction === "rtl", o = e.customButtons || {}, a = n.buttonText || {}, u = e.buttonText || {}, c = n.buttonHints || {}, d = e.buttonHints || {}, f = t ? t.split(" ") : [], h = [], m = !1;
  return { widgets: f.map((S) => S.split(",").map((p) => {
    if (p === "title")
      return m = !0, { buttonName: p };
    let g, v, A, D, R, x;
    if (g = o[p]) {
      A = (H) => {
        g.click && g.click.call(H.target, H, H.target);
      };
      let k = ud(g.text, p);
      (D = r.getCustomButtonIconClass(g)) || (D = r.getIconClass(p, s)) || (R = k), x = g.hint || k;
    } else if (v = i[p]) {
      h.push(p), A = () => {
        l.changeView(p);
      }, (R = v.buttonTextOverride) || (D = r.getIconClass(p, s)) || (R = v.buttonTextDefault);
      let k = v.buttonTextOverride || v.buttonTextDefault;
      x = Cr(
        v.buttonTitleOverride || v.buttonTitleDefault || e.viewHint,
        [k, p],
        // view-name = buttonName
        k
      );
    } else if (l[p])
      if (A = () => {
        l[p]();
      }, (R = a[p]) || (D = r.getIconClass(p, s)) || (R = u[p]), p === "prevYear" || p === "nextYear") {
        let k = p === "prevYear" ? "prev" : "next";
        x = Cr(c[k] || d[k], [
          u.year || "year",
          "year"
        ], u[p]);
      } else
        x = (k) => Cr(c[p] || d[p], [
          u[k] || k,
          k
        ], u[p]);
    return R = ud(R, p), { buttonName: p, buttonClick: A, buttonIcon: D, buttonText: R, buttonHint: x };
  })), viewsWithButtons: h, hasTitle: m };
}
function ud(t, e) {
  return t == null || typeof t == "string" ? t : typeof t == "number" ? String(t) : (Yh(`Button text must be a string (button '${e}'). For custom button content, v7 supports the \`iconContent\` setting.`), e);
}
class Fw {
  constructor(e, n, r) {
    this.type = e, this.getCurrentData = n, this.dateEnv = r;
  }
  get calendar() {
    return this.getCurrentData().calendarApi;
  }
  get title() {
    return this.getCurrentData().viewTitle;
  }
  get activeStart() {
    return this.dateEnv.toDate(this.getCurrentData().dateProfile.activeRange.start);
  }
  get activeEnd() {
    return this.dateEnv.toDate(this.getCurrentData().dateProfile.activeRange.end);
  }
  get currentStart() {
    return this.dateEnv.toDate(this.getCurrentData().dateProfile.currentRange.start);
  }
  get currentEnd() {
    return this.dateEnv.toDate(this.getCurrentData().dateProfile.currentRange.end);
  }
  getOption(e) {
    return this.getCurrentData().options[e];
  }
}
let Lw = {
  ignoreRange: !0,
  parseMeta(t) {
    return Array.isArray(t.events) ? t.events : null;
  },
  fetch(t, e) {
    e({
      rawEvents: t.eventSource.meta
    });
  }
};
const Uw = Vt({
  name: "array-event-source",
  eventSourceDefs: [Lw]
});
let Vw = {
  parseMeta(t) {
    return typeof t.events == "function" ? t.events : null;
  },
  fetch(t, e, n) {
    const { dateEnv: r } = t.context, i = t.eventSource.meta;
    s0(i.bind(null, Sp(t.range, r)), (l) => e({ rawEvents: l }), n);
  }
};
const Ww = Vt({
  name: "func-event-source",
  eventSourceDefs: [Vw]
}), $w = {
  method: String,
  extraParams: w,
  startParam: String,
  endParam: String,
  timeZoneParam: String
};
let Qw = {
  parseMeta(t) {
    return t.url && (t.format === "json" || !t.format) ? {
      url: t.url,
      format: "json",
      method: (t.method || "GET").toUpperCase(),
      extraParams: t.extraParams,
      startParam: t.startParam,
      endParam: t.endParam,
      timeZoneParam: t.timeZoneParam
    } : null;
  },
  fetch(t, e, n) {
    const { meta: r } = t.eventSource, i = Yw(r, t.range, t.context);
    o0(r.method, r.url, i).then(([l, s]) => {
      e({ rawEvents: l, response: s });
    }, n);
  }
};
const Gw = Vt({
  name: "json-event-source",
  eventSourceRefiners: $w,
  eventSourceDefs: [Qw]
});
function Yw(t, e, n) {
  let { dateEnv: r, options: i } = n, l, s, o, a, u = {};
  return l = t.startParam, l == null && (l = i.startParam), s = t.endParam, s == null && (s = i.endParam), o = t.timeZoneParam, o == null && (o = i.timeZoneParam), typeof t.extraParams == "function" ? a = t.extraParams() : a = t.extraParams || {}, Object.assign(u, a), u[l] = r.formatIso(e.start), u[s] = r.formatIso(e.end), r.timeZone !== "local" && (u[o] = r.timeZone), u;
}
const Zw = {
  daysOfWeek: w,
  startTime: B,
  endTime: B,
  duration: B,
  startRecur: w,
  endRecur: w
};
let qw = {
  parse(t, e) {
    if (t.daysOfWeek || t.startTime || t.endTime || t.startRecur || t.endRecur) {
      let n = {
        daysOfWeek: t.daysOfWeek || null,
        startTime: t.startTime || null,
        endTime: t.endTime || null,
        startRecur: t.startRecur ? e.createMarker(t.startRecur) : null,
        endRecur: t.endRecur ? e.createMarker(t.endRecur) : null,
        dateEnv: e
      }, r;
      return t.duration && (r = t.duration), !r && t.startTime && t.endTime && (r = py(t.endTime, t.startTime)), {
        allDayGuess: !t.startTime && !t.endTime,
        duration: r,
        typeData: n
        // doesn't need endTime anymore but oh well
      };
    }
    return null;
  },
  expand(t, e, n) {
    let r = cn(e, { start: t.startRecur, end: t.endRecur });
    return r ? Xw(t.daysOfWeek, t.startTime, t.dateEnv, n, r) : [];
  }
};
const Kw = Vt({
  name: "simple-recurring-event",
  recurringTypes: [qw],
  eventRefiners: Zw
});
function Xw(t, e, n, r, i) {
  let l = t ? rp(t) : null, s = G(i.start), o = i.end, a = [];
  for (e && (e.milliseconds < 0 ? o = ne(o, 1) : e.milliseconds >= 1e3 * 60 * 60 * 24 && (s = ne(s, -1))); s < o; ) {
    let u;
    (!l || l[s.getUTCDay()]) && (e ? u = r.add(s, e) : u = s, a.push(r.createMarker(n.toDate(u)))), s = ne(s, 1);
  }
  return a;
}
const Jw = Vt({
  name: "change-handler",
  optionChangeHandlers: {
    events(t, e) {
      cd([t], e);
    },
    eventSources: cd
  }
});
function cd(t, e) {
  let n = Ga(e.getCurrentData().eventSources);
  if (n.length === 1 && t.length === 1 && Array.isArray(n[0]._raw) && Array.isArray(t[0])) {
    e.dispatch({
      type: "RESET_RAW_EVENTS",
      sourceId: n[0].sourceId,
      rawEvents: t[0]
    });
    return;
  }
  let r = [];
  for (let i of t) {
    let l = !1;
    for (let s = 0; s < n.length; s += 1)
      if (n[s]._raw === i) {
        n.splice(s, 1), l = !0;
        break;
      }
    l || r.push(i);
  }
  for (let i of n)
    e.dispatch({
      type: "REMOVE_EVENT_SOURCE",
      sourceId: i.sourceId
    });
  for (let i of r)
    e.calendarApi.addEventSource(i);
}
function eA(t, e) {
  e.emitter.trigger("datesSet", Object.assign(Object.assign({}, Sp(t.activeRange, e.dateEnv)), { view: e.viewApi }));
}
function tA(t, e) {
  let { emitter: n } = e;
  n.hasHandlers("eventsSet") && n.trigger("eventsSet", eu(t, e));
}
const nA = [
  Uw,
  Ww,
  Gw,
  Kw,
  Jw,
  Vt({
    name: "misc",
    isLoadingFuncs: [
      (t) => Bp(t.eventSources)
    ],
    propSetHandlers: {
      dateProfile: eA,
      eventStore: tA
    }
  })
];
class rA {
  constructor(e, n) {
    this.runTaskOption = e, this.drainedOption = n, this.queue = [], this.delayedRunner = new Va(this.drain.bind(this));
  }
  request(e, n) {
    this.queue.push(e), this.delayedRunner.request(n);
  }
  pause(e) {
    this.delayedRunner.pause(e);
  }
  resume(e, n) {
    this.delayedRunner.resume(e, n);
  }
  drain() {
    let { queue: e } = this;
    for (; e.length; ) {
      let n = [], r;
      for (; r = e.shift(); )
        this.runTask(r), n.push(r);
      this.drained(n);
    }
  }
  runTask(e) {
    this.runTaskOption && this.runTaskOption(e);
  }
  drained(e) {
    this.drainedOption && this.drainedOption(e);
  }
}
function iA(t, e, n) {
  let r;
  return /^(year|month)$/.test(t.currentRangeUnit) ? r = t.currentRange : r = t.activeRange, n.formatRange(r.start, r.end, te(e.titleFormat || lA(t)), {
    isEndExclusive: t.isRangeAllDay,
    defaultSeparator: e.titleRangeSeparator
  });
}
function lA(t) {
  let { currentRangeUnit: e } = t;
  if (e === "year")
    return { year: "numeric" };
  if (e === "month")
    return { year: "numeric", month: "long" };
  let n = Cl(t.currentRange.start, t.currentRange.end);
  return n !== null && n > 1 ? { year: "numeric", month: "short", day: "numeric" } : { year: "numeric", month: "long", day: "numeric" };
}
class dd {
  constructor() {
    this.resetListeners = /* @__PURE__ */ new Set();
  }
  handleInput(e, n) {
    const r = this.dateEnv;
    if (e !== r && (typeof n == "function" ? this.nowFn = n : r || (this.nowAnchorDate = e.toDate(n ? e.createMarker(n) : e.createNowMarker()), this.nowAnchorQueried = Date.now()), this.dateEnv = e, r))
      for (const i of this.resetListeners.values())
        i();
  }
  getDateMarker() {
    return this.nowAnchorDate ? this.dateEnv.timestampToMarker(this.nowAnchorDate.valueOf() + (Date.now() - this.nowAnchorQueried)) : this.dateEnv.createMarker(this.nowFn());
  }
  addResetListener(e) {
    this.resetListeners.add(e);
  }
  removeResetListener(e) {
    this.resetListeners.delete(e);
  }
}
class sA {
  constructor(e) {
    this.computeCurrentViewData = z(this._computeCurrentViewData), this.organizeRawLocales = z(aw), this.buildLocale = z(jp), this.buildPluginHooks = fw(), this.buildDateEnv = z(oA), this.buildTheme = z(aA), this.parseToolbars = z(Hw), this.buildViewSpecs = z(yw), this.buildDateProfileGenerator = $i(uA), this.buildViewApi = z(cA), this.buildViewUiProps = $i(hA), this.buildEventUiBySource = z(dA, Be), this.buildEventUiBases = z(fA), this.parseContextBusinessHours = $i(pA), this.buildTitle = z(iA), this.nowManager = new dd(), this.emitter = new jE(), this.actionRunner = new rA(this._handleAction.bind(this), this.updateData.bind(this)), this.currentCalendarOptionsInput = {}, this.currentCalendarOptionsRefined = {}, this.currentViewOptionsInput = {}, this.currentViewOptionsRefined = {}, this.currentCalendarOptionsRefiners = {}, this.optionsForRefining = [], this.optionsForHandling = [], this.getCurrentData = () => this.data, this.dispatch = (f) => {
      this.actionRunner.request(f);
    }, this.props = e, this.actionRunner.pause(), this.nowManager = new dd();
    let n = {}, r = this.computeOptionsData(e.optionOverrides, n, e.calendarApi), i = r.calendarOptions.initialView || r.pluginHooks.initialView, l = this.computeCurrentViewData(i, r, e.optionOverrides, n);
    e.calendarApi.currentDataManager = this, this.emitter.setThisContext(e.calendarApi), this.emitter.setOptions(l.options);
    let s = {
      nowManager: this.nowManager,
      dateEnv: r.dateEnv,
      options: r.calendarOptions,
      pluginHooks: r.pluginHooks,
      calendarApi: e.calendarApi,
      dispatch: this.dispatch,
      emitter: this.emitter,
      getCurrentData: this.getCurrentData
    }, o = Cw(r.calendarOptions, r.dateEnv, this.nowManager), a = l.dateProfileGenerator.build(o);
    Pt(a.activeRange, o) || (o = a.currentRange.start);
    for (let f of r.pluginHooks.contextInit)
      f(s);
    let u = Dw(r.calendarOptions, a, s), c = {
      dynamicOptionOverrides: n,
      currentViewType: i,
      currentDate: o,
      dateProfile: a,
      businessHours: this.parseContextBusinessHours(s),
      eventSources: u,
      eventUiBases: {},
      eventStore: dn(),
      renderableEventStore: dn(),
      dateSelection: null,
      eventSelection: "",
      eventDrag: null,
      eventResize: null,
      selectionConfig: this.buildViewUiProps(s).selectionConfig
    }, d = Object.assign(Object.assign({}, s), c);
    for (let f of r.pluginHooks.reducers)
      Object.assign(c, f(null, null, d));
    Bs(c, s) && this.emitter.trigger("loading", !0), this.state = c, this.updateData(), this.actionRunner.resume();
  }
  resetOptions(e, n) {
    let { props: r } = this;
    n === void 0 ? r.optionOverrides = e : (r.optionOverrides = Object.assign(Object.assign({}, r.optionOverrides || {}), e), this.optionsForRefining.push(...n)), (n === void 0 || n.length) && this.actionRunner.request({
      type: "NOTHING"
    });
  }
  _handleAction(e) {
    let { props: n, state: r, emitter: i } = this, l = _w(r.dynamicOptionOverrides, e), s = this.computeOptionsData(n.optionOverrides, l, n.calendarApi), o = Aw(r.currentViewType, e), a = this.computeCurrentViewData(o, s, n.optionOverrides, l);
    n.calendarApi.currentDataManager = this, i.setThisContext(n.calendarApi), i.setOptions(a.options);
    let u = {
      nowManager: this.nowManager,
      dateEnv: s.dateEnv,
      options: s.calendarOptions,
      pluginHooks: s.pluginHooks,
      calendarApi: n.calendarApi,
      dispatch: this.dispatch,
      emitter: i,
      getCurrentData: this.getCurrentData
    }, { currentDate: c, dateProfile: d } = r;
    this.data && this.data.dateProfileGenerator !== a.dateProfileGenerator && (d = a.dateProfileGenerator.build(c)), c = Sw(c, e), d = kw(d, e, c, a.dateProfileGenerator), (e.type === "PREV" || // TODO: move this logic into DateProfileGenerator
    e.type === "NEXT" || // "
    !Pt(d.currentRange, c)) && (c = d.currentRange.start);
    let f = Rw(r.eventSources, e, d, u), h = ME(r.eventStore, e, f, d, u), E = Bp(f) && !a.options.progressiveEventRendering && r.renderableEventStore || h, { eventUiSingleBase: S, selectionConfig: p } = this.buildViewUiProps(u), g = this.buildEventUiBySource(f), v = this.buildEventUiBases(E.defs, S, g), A = {
      dynamicOptionOverrides: l,
      currentViewType: o,
      currentDate: c,
      dateProfile: d,
      eventSources: f,
      eventStore: h,
      renderableEventStore: E,
      selectionConfig: p,
      eventUiBases: v,
      businessHours: this.parseContextBusinessHours(u),
      dateSelection: Ow(r.dateSelection, e),
      eventSelection: Pw(r.eventSelection, e),
      eventDrag: zw(r.eventDrag, e),
      eventResize: jw(r.eventResize, e)
    }, D = Object.assign(Object.assign({}, u), A);
    for (let k of s.pluginHooks.reducers)
      Object.assign(A, k(r, e, D));
    let R = Bs(r, u), x = Bs(A, u);
    !R && x ? i.trigger("loading", !0) : R && !x && i.trigger("loading", !1), this.state = A, n.onAction && n.onAction(e);
  }
  updateData() {
    let { props: e, state: n } = this, r = this.data, i = this.computeOptionsData(e.optionOverrides, n.dynamicOptionOverrides, e.calendarApi), l = this.computeCurrentViewData(n.currentViewType, i, e.optionOverrides, n.dynamicOptionOverrides), s = this.data = Object.assign(Object.assign(Object.assign({ nowManager: this.nowManager, viewTitle: this.buildTitle(n.dateProfile, l.options, i.dateEnv), calendarApi: e.calendarApi, dispatch: this.dispatch, emitter: this.emitter, getCurrentData: this.getCurrentData }, i), l), n), o = i.pluginHooks.optionChangeHandlers, a = r && r.calendarOptions, u = i.calendarOptions;
    if (a && a !== u) {
      a.timeZone !== u.timeZone && (n.eventSources = s.eventSources = xw(s.eventSources, n.dateProfile, s), n.eventStore = s.eventStore = qc(s.eventStore, r.dateEnv, s.dateEnv), n.renderableEventStore = s.renderableEventStore = qc(s.renderableEventStore, r.dateEnv, s.dateEnv));
      for (let c in o)
        (this.optionsForHandling.indexOf(c) !== -1 || a[c] !== u[c]) && o[c](u[c], s);
    }
    this.optionsForHandling = [], e.onData && e.onData(s);
  }
  computeOptionsData(e, n, r) {
    if (!this.optionsForRefining.length && e === this.stableOptionOverrides && n === this.stableDynamicOptionOverrides)
      return this.stableCalendarOptionsData;
    let { refinedOptions: i, pluginHooks: l, localeDefaults: s, availableLocaleData: o, extra: a } = this.processRawCalendarOptions(e, n);
    fd(a);
    let u = this.buildDateEnv(i.timeZone, i.locale, i.weekNumberCalculation, i.firstDay, i.weekText, l, o, i.defaultRangeSeparator), c = this.buildViewSpecs(l.views, this.stableOptionOverrides, this.stableDynamicOptionOverrides, s), d = this.buildTheme(i, l), f = this.parseToolbars(i, this.stableOptionOverrides, d, c, r);
    return this.stableCalendarOptionsData = {
      calendarOptions: i,
      pluginHooks: l,
      dateEnv: u,
      viewSpecs: c,
      theme: d,
      toolbarConfig: f,
      localeDefaults: s,
      availableRawLocales: o.map
    };
  }
  // always called from behind a memoizer
  processRawCalendarOptions(e, n) {
    let { locales: r, locale: i } = Is([
      _r,
      e,
      n
    ]), l = this.organizeRawLocales(r), s = l.map, o = this.buildLocale(i || l.defaultCode, s).options, a = this.buildPluginHooks(e.plugins || [], nA), u = this.currentCalendarOptionsRefiners = Object.assign(Object.assign(Object.assign(Object.assign(Object.assign({}, Vc), Wc), $c), a.listenerRefiners), a.optionRefiners), c = {}, d = Is([
      _r,
      o,
      e,
      n
    ]), f = {}, h = this.currentCalendarOptionsInput, m = this.currentCalendarOptionsRefined, E = !1;
    for (let S in d)
      this.optionsForRefining.indexOf(S) === -1 && (d[S] === h[S] || Zt[S] && S in h && Zt[S](h[S], d[S])) ? f[S] = m[S] : u[S] ? (f[S] = u[S](d[S]), E = !0) : c[S] = h[S];
    return E && (this.currentCalendarOptionsInput = d, this.currentCalendarOptionsRefined = f, this.stableOptionOverrides = e, this.stableDynamicOptionOverrides = n), this.optionsForHandling.push(...this.optionsForRefining), this.optionsForRefining = [], {
      rawOptions: this.currentCalendarOptionsInput,
      refinedOptions: this.currentCalendarOptionsRefined,
      pluginHooks: a,
      availableLocaleData: l,
      localeDefaults: o,
      extra: c
    };
  }
  _computeCurrentViewData(e, n, r, i) {
    let l = n.viewSpecs[e];
    if (!l)
      throw new Error(`viewType "${e}" is not available. Please make sure you've loaded all neccessary plugins`);
    let { refinedOptions: s, extra: o } = this.processRawViewOptions(l, n.pluginHooks, n.localeDefaults, r, i);
    fd(o), this.nowManager.handleInput(n.dateEnv, s.now);
    let a = this.buildDateProfileGenerator({
      dateProfileGeneratorClass: l.optionDefaults.dateProfileGeneratorClass,
      nowManager: this.nowManager,
      duration: l.duration,
      durationUnit: l.durationUnit,
      usesMinMaxTime: l.optionDefaults.usesMinMaxTime,
      dateEnv: n.dateEnv,
      calendarApi: this.props.calendarApi,
      slotMinTime: s.slotMinTime,
      slotMaxTime: s.slotMaxTime,
      showNonCurrentDates: s.showNonCurrentDates,
      dayCount: s.dayCount,
      dateAlignment: s.dateAlignment,
      dateIncrement: s.dateIncrement,
      hiddenDays: s.hiddenDays,
      weekends: s.weekends,
      validRangeInput: s.validRange,
      visibleRangeInput: s.visibleRange,
      fixedWeekCount: s.fixedWeekCount
    }), u = this.buildViewApi(e, this.getCurrentData, n.dateEnv);
    return { viewSpec: l, options: s, dateProfileGenerator: a, viewApi: u };
  }
  processRawViewOptions(e, n, r, i, l) {
    let s = Is([
      _r,
      e.optionDefaults,
      r,
      i,
      e.optionOverrides,
      l
    ]), o = Object.assign(Object.assign(Object.assign(Object.assign(Object.assign(Object.assign({}, Vc), Wc), $c), Gy), n.listenerRefiners), n.optionRefiners), a = {}, u = this.currentViewOptionsInput, c = this.currentViewOptionsRefined, d = !1, f = {};
    for (let h in s)
      s[h] === u[h] || Zt[h] && Zt[h](s[h], u[h]) ? a[h] = c[h] : (s[h] === this.currentCalendarOptionsInput[h] || Zt[h] && Zt[h](s[h], this.currentCalendarOptionsInput[h]) ? h in this.currentCalendarOptionsRefined && (a[h] = this.currentCalendarOptionsRefined[h]) : o[h] ? a[h] = o[h](s[h]) : f[h] = s[h], d = !0);
    return d && (this.currentViewOptionsInput = s, this.currentViewOptionsRefined = a), {
      rawOptions: this.currentViewOptionsInput,
      refinedOptions: this.currentViewOptionsRefined,
      extra: f
    };
  }
}
function oA(t, e, n, r, i, l, s, o) {
  let a = jp(e || s.defaultCode, s.map);
  return new iE({
    calendarSystem: "gregory",
    timeZone: t,
    namedTimeZoneImpl: l.namedTimeZonedImpl,
    locale: a,
    weekNumberCalculation: n,
    firstDay: r,
    weekText: i,
    cmdFormatter: l.cmdFormatter,
    defaultSeparator: o
  });
}
function aA(t, e) {
  let n = e.themeClasses[t.themeSystem] || Wt;
  return new n(t);
}
function uA(t) {
  let e = t.dateProfileGeneratorClass || cp;
  return new e(t);
}
function cA(t, e, n) {
  return new Fw(t, e, n);
}
function dA(t) {
  return ti(t, (e) => e.ui);
}
function fA(t, e, n) {
  let r = { "": e };
  for (let i in t) {
    let l = t[i];
    l.sourceId && n[l.sourceId] && (r[i] = n[l.sourceId]);
  }
  return r;
}
function hA(t) {
  let { options: e } = t;
  return {
    eventUiSingleBase: Tl({
      display: e.eventDisplay,
      editable: e.editable,
      startEditable: e.eventStartEditable,
      durationEditable: e.eventDurationEditable,
      constraint: e.eventConstraint,
      overlap: typeof e.eventOverlap == "boolean" ? e.eventOverlap : void 0,
      allow: e.eventAllow,
      backgroundColor: e.eventBackgroundColor,
      borderColor: e.eventBorderColor,
      textColor: e.eventTextColor,
      color: e.eventColor
      // classNames: options.eventClassNames // render hook will handle this
    }, t),
    selectionConfig: Tl({
      constraint: e.selectConstraint,
      overlap: typeof e.selectOverlap == "boolean" ? e.selectOverlap : void 0,
      allow: e.selectAllow
    }, t)
  };
}
function Bs(t, e) {
  for (let n of e.pluginHooks.isLoadingFuncs)
    if (n(t))
      return !0;
  return !1;
}
function pA(t) {
  return LE(t.options.businessHours, t);
}
function fd(t, e) {
  for (let n in t)
    console.warn(`Unknown option '${n}'`);
}
class gA extends W {
  render() {
    let e = this.props.widgetGroups.map((n) => this.renderWidgetGroup(n));
    return y("div", { className: "fc-toolbar-chunk" }, ...e);
  }
  renderWidgetGroup(e) {
    let { props: n } = this, { theme: r } = this.context, i = [], l = !0;
    for (let s of e) {
      let { buttonName: o, buttonClick: a, buttonText: u, buttonIcon: c, buttonHint: d } = s;
      if (o === "title")
        l = !1, i.push(y("h2", { className: "fc-toolbar-title", id: n.titleId }, n.title));
      else {
        let f = o === n.activeButton, h = !n.isTodayEnabled && o === "today" || !n.isPrevEnabled && o === "prev" || !n.isNextEnabled && o === "next", m = [`fc-${o}-button`, r.getClass("button")];
        f && m.push(r.getClass("buttonActive")), i.push(y("button", { type: "button", title: typeof d == "function" ? d(n.navUnit) : d, disabled: h, "aria-pressed": f, className: m.join(" "), onClick: a }, u || (c ? y("span", { className: c, role: "img" }) : "")));
      }
    }
    if (i.length > 1) {
      let s = l && r.getClass("buttonGroup") || "";
      return y("div", { className: s }, ...i);
    }
    return i[0];
  }
}
class hd extends W {
  render() {
    let { model: e, extraClassName: n } = this.props, r = !1, i, l, s = e.sectionWidgets, o = s.center;
    return s.left ? (r = !0, i = s.left) : i = s.start, s.right ? (r = !0, l = s.right) : l = s.end, y(
      "div",
      { className: [
        n || "",
        "fc-toolbar",
        r ? "fc-toolbar-ltr" : ""
      ].join(" ") },
      this.renderSection("start", i || []),
      this.renderSection("center", o || []),
      this.renderSection("end", l || [])
    );
  }
  renderSection(e, n) {
    let { props: r } = this;
    return y(gA, { key: e, widgetGroups: n, title: r.title, navUnit: r.navUnit, activeButton: r.activeButton, isTodayEnabled: r.isTodayEnabled, isPrevEnabled: r.isPrevEnabled, isNextEnabled: r.isNextEnabled, titleId: r.titleId });
  }
}
class mA extends W {
  constructor() {
    super(...arguments), this.state = {
      availableWidth: null
    }, this.handleEl = (e) => {
      this.el = e, nt(this.props.elRef, e), this.updateAvailableWidth();
    }, this.handleResize = () => {
      this.updateAvailableWidth();
    };
  }
  render() {
    let { props: e, state: n } = this, { aspectRatio: r } = e, i = [
      "fc-view-harness",
      r || e.liquid || e.height ? "fc-view-harness-active" : "fc-view-harness-passive"
      // let the view do the height
    ], l = "", s = "";
    return r ? n.availableWidth !== null ? l = n.availableWidth / r : s = `${1 / r * 100}%` : l = e.height || "", y("div", { "aria-labelledby": e.labeledById, ref: this.handleEl, className: i.join(" "), style: { height: l, paddingBottom: s } }, e.children);
  }
  componentDidMount() {
    this.context.addResizeHandler(this.handleResize);
  }
  componentWillUnmount() {
    this.context.removeResizeHandler(this.handleResize);
  }
  updateAvailableWidth() {
    this.el && // needed. but why?
    this.props.aspectRatio && this.setState({ availableWidth: this.el.offsetWidth });
  }
}
class vA extends kp {
  constructor(e) {
    super(e), this.handleSegClick = (n, r) => {
      let { component: i } = this, { context: l } = i, s = $o(r);
      if (s && // might be the <div> surrounding the more link
      i.isValidSegDownEl(n.target)) {
        let o = lt(n.target, ".fc-event-forced-url"), a = "";
        if (o) {
          let u = o.querySelector("a[href]");
          a = u ? u.href : s.eventRange.def.url;
        }
        l.emitter.trigger("eventClick", {
          el: r,
          event: new Pe(i.context, s.eventRange.def, s.eventRange.instance),
          jsEvent: n,
          view: l.viewApi
        }), a && !n.defaultPrevented && (window.location.href = a);
      }
    }, this.destroy = Jh(
      e.el,
      "click",
      ".fc-event",
      // on both fg and bg events
      this.handleSegClick
    );
  }
}
class yA extends kp {
  constructor(e) {
    super(e), this.handleEventElRemove = (n) => {
      n === this.currentSegEl && this.handleSegLeave(null, this.currentSegEl);
    }, this.handleSegEnter = (n, r) => {
      $o(r) && (this.currentSegEl = r, this.triggerEvent("eventMouseEnter", n, r));
    }, this.handleSegLeave = (n, r) => {
      this.currentSegEl && (this.currentSegEl = null, this.triggerEvent("eventMouseLeave", n, r));
    }, this.removeHoverListeners = ly(
      e.el,
      ".fc-event",
      // on both fg and bg events
      this.handleSegEnter,
      this.handleSegLeave
    );
  }
  destroy() {
    this.removeHoverListeners();
  }
  triggerEvent(e, n, r) {
    let { component: i } = this, { context: l } = i, s = $o(r);
    (!n || i.isValidSegDownEl(n.target)) && l.emitter.trigger(e, {
      el: r,
      event: new Pe(l, s.eventRange.def, s.eventRange.instance),
      jsEvent: n,
      view: l.viewApi
    });
  }
}
class EA extends vn {
  constructor() {
    super(...arguments), this.buildViewContext = z(oE), this.buildViewPropTransformers = z(AA), this.buildToolbarProps = z(wA), this.headerRef = ht(), this.footerRef = ht(), this.interactionsStore = {}, this.state = {
      viewLabelId: Ot()
    }, this.registerInteractiveComponent = (e, n) => {
      let r = c0(e, n), s = [
        vA,
        yA
      ].concat(this.props.pluginHooks.componentInteractions).map((o) => new o(r));
      this.interactionsStore[e.uid] = s, ed[e.uid] = r;
    }, this.unregisterInteractiveComponent = (e) => {
      let n = this.interactionsStore[e.uid];
      if (n) {
        for (let r of n)
          r.destroy();
        delete this.interactionsStore[e.uid];
      }
      delete ed[e.uid];
    }, this.resizeRunner = new Va(() => {
      this.props.emitter.trigger("_resize", !0), this.props.emitter.trigger("windowResize", { view: this.props.viewApi });
    }), this.handleWindowResize = (e) => {
      let { options: n } = this.props;
      n.handleWindowResize && e.target === window && this.resizeRunner.request(n.windowResizeDelay);
    };
  }
  /*
  renders INSIDE of an outer div
  */
  render() {
    let { props: e } = this, { toolbarConfig: n, options: r } = e, i = !1, l = "", s;
    e.isHeightAuto || e.forPrint ? l = "" : r.height != null ? i = !0 : r.contentHeight != null ? l = r.contentHeight : s = Math.max(r.aspectRatio, 0.5);
    let o = this.buildViewContext(e.viewSpec, e.viewApi, e.options, e.dateProfileGenerator, e.dateEnv, e.nowManager, e.theme, e.pluginHooks, e.dispatch, e.getCurrentData, e.emitter, e.calendarApi, this.registerInteractiveComponent, this.unregisterInteractiveComponent), a = n.header && n.header.hasTitle ? this.state.viewLabelId : void 0;
    return y(
      mn.Provider,
      { value: o },
      y(ii, { unit: "day" }, (u) => {
        let c = this.buildToolbarProps(e.viewSpec, e.dateProfile, e.dateProfileGenerator, e.currentDate, u, e.viewTitle);
        return y(
          Q,
          null,
          n.header && y(hd, Object.assign({ ref: this.headerRef, extraClassName: "fc-header-toolbar", model: n.header, titleId: a }, c)),
          y(
            mA,
            { liquid: i, height: l, aspectRatio: s, labeledById: a },
            this.renderView(e),
            this.buildAppendContent()
          ),
          n.footer && y(hd, Object.assign({ ref: this.footerRef, extraClassName: "fc-footer-toolbar", model: n.footer, titleId: "" }, c))
        );
      })
    );
  }
  componentDidMount() {
    let { props: e } = this;
    this.calendarInteractions = e.pluginHooks.calendarInteractions.map((r) => new r(e)), window.addEventListener("resize", this.handleWindowResize);
    let { propSetHandlers: n } = e.pluginHooks;
    for (let r in n)
      n[r](e[r], e);
  }
  componentDidUpdate(e) {
    let { props: n } = this, { propSetHandlers: r } = n.pluginHooks;
    for (let i in r)
      n[i] !== e[i] && r[i](n[i], n);
  }
  componentWillUnmount() {
    window.removeEventListener("resize", this.handleWindowResize), this.resizeRunner.clear();
    for (let e of this.calendarInteractions)
      e.destroy();
    this.props.emitter.trigger("_unmount");
  }
  buildAppendContent() {
    let { props: e } = this, n = e.pluginHooks.viewContainerAppends.map((r) => r(e));
    return y(Q, {}, ...n);
  }
  renderView(e) {
    let { pluginHooks: n } = e, { viewSpec: r } = e, i = {
      dateProfile: e.dateProfile,
      businessHours: e.businessHours,
      eventStore: e.renderableEventStore,
      eventUiBases: e.eventUiBases,
      dateSelection: e.dateSelection,
      eventSelection: e.eventSelection,
      eventDrag: e.eventDrag,
      eventResize: e.eventResize,
      isHeightAuto: e.isHeightAuto,
      forPrint: e.forPrint
    }, l = this.buildViewPropTransformers(n.viewPropsTransformers);
    for (let o of l)
      Object.assign(i, o.transform(i, e));
    let s = r.component;
    return y(s, Object.assign({}, i));
  }
}
function wA(t, e, n, r, i, l) {
  let s = n.build(i, void 0, !1), o = n.buildPrev(e, r, !1), a = n.buildNext(e, r, !1);
  return {
    title: l,
    activeButton: t.type,
    navUnit: t.singleUnit,
    isTodayEnabled: s.isValid && !Pt(e.currentRange, i),
    isPrevEnabled: o.isValid,
    isNextEnabled: a.isValid
  };
}
function AA(t) {
  return t.map((e) => new e());
}
class SA extends f0 {
  constructor(e, n = {}) {
    super(), this.isRendering = !1, this.isRendered = !1, this.currentClassNames = [], this.customContentRenderId = 0, this.handleAction = (r) => {
      switch (r.type) {
        case "SET_EVENT_DRAG":
        case "SET_EVENT_RESIZE":
          this.renderRunner.tryDrain();
      }
    }, this.handleData = (r) => {
      this.currentData = r, this.renderRunner.request(r.calendarOptions.rerenderDelay);
    }, this.handleRenderRequest = () => {
      if (this.isRendering) {
        this.isRendered = !0;
        let { currentData: r } = this;
        Rl(() => {
          $r(y(u0, { options: r.calendarOptions, theme: r.theme, emitter: r.emitter }, (i, l, s, o) => (this.setClassNames(i), this.setHeight(l), y(
            op.Provider,
            { value: this.customContentRenderId },
            y(EA, Object.assign({ isHeightAuto: s, forPrint: o }, r))
          ))), this.el);
        });
      } else this.isRendered && (this.isRendered = !1, $r(null, this.el), this.setClassNames([]), this.setHeight(""));
    }, Gv(e), this.el = e, this.renderRunner = new Va(this.handleRenderRequest), new sA({
      optionOverrides: n,
      calendarApi: this,
      onAction: this.handleAction,
      onData: this.handleData
    });
  }
  render() {
    let e = this.isRendering;
    e ? this.customContentRenderId += 1 : this.isRendering = !0, this.renderRunner.request(), e && this.updateSize();
  }
  destroy() {
    this.isRendering && (this.isRendering = !1, this.renderRunner.request());
  }
  updateSize() {
    Rl(() => {
      super.updateSize();
    });
  }
  batchRendering(e) {
    this.renderRunner.pause("batchRendering"), e(), this.renderRunner.resume("batchRendering");
  }
  pauseRendering() {
    this.renderRunner.pause("pauseRendering");
  }
  resumeRendering() {
    this.renderRunner.resume("pauseRendering", !0);
  }
  resetOptions(e, n) {
    this.currentDataManager.resetOptions(e, n);
  }
  setClassNames(e) {
    if (!pt(e, this.currentClassNames)) {
      let { classList: n } = this.el;
      for (let r of this.currentClassNames)
        n.remove(r);
      for (let r of e)
        n.add(r);
      this.currentClassNames = e;
    }
  }
  setHeight(e) {
    Xh(this.el, "height", e);
  }
}
const CA = parseInt(String(Us.version).split(".")[0]), _A = CA < 18;
class Wp extends tt.Component {
  constructor() {
    super(...arguments), this.elRef = tt.createRef(), this.isUpdating = !1, this.isUnmounting = !1, this.state = {
      customRenderingMap: /* @__PURE__ */ new Map()
    }, this.requestResize = () => {
      this.isUnmounting || (this.cancelResize(), this.resizeId = requestAnimationFrame(() => {
        this.doResize();
      }));
    };
  }
  render() {
    const e = [];
    for (const n of this.state.customRenderingMap.values())
      e.push(Us.createElement(kA, { key: n.id, customRendering: n }));
    return Us.createElement("div", { ref: this.elRef }, e);
  }
  componentDidMount() {
    this.isUnmounting = !1;
    const e = new sw();
    this.handleCustomRendering = e.handle.bind(e), this.calendar = new SA(this.elRef.current, Object.assign(Object.assign({}, this.props), { handleCustomRendering: this.handleCustomRendering })), this.calendar.render(), this.calendar.on("_beforeprint", () => {
      yl.flushSync(() => {
      });
    });
    let n;
    e.subscribe((r) => {
      const i = Date.now(), l = !n;
      // don't call flushSync if React version already does sync rendering by default
      // guards against fatal errors:
      // https://github.com/fullcalendar/fullcalendar/issues/7448
      (_A || //
      l || this.isUpdating || this.isUnmounting || i - n < 100 ? $p : yl.flushSync)(() => {
        this.setState({ customRenderingMap: r }, () => {
          n = i, l ? this.doResize() : this.requestResize();
        });
      });
    });
  }
  componentDidUpdate() {
    this.isUpdating = !0, this.calendar.resetOptions(Object.assign(Object.assign({}, this.props), { handleCustomRendering: this.handleCustomRendering })), this.isUpdating = !1;
  }
  componentWillUnmount() {
    this.isUnmounting = !0, this.cancelResize(), this.calendar.destroy();
  }
  doResize() {
    this.calendar.updateSize();
  }
  cancelResize() {
    this.resizeId !== void 0 && (cancelAnimationFrame(this.resizeId), this.resizeId = void 0);
  }
  getApi() {
    return this.calendar;
  }
}
Wp.act = $p;
class kA extends tt.PureComponent {
  render() {
    const { customRendering: e } = this.props, { generatorMeta: n } = e, r = typeof n == "function" ? n(e.renderProps) : n;
    return yl.createPortal(r, e.containerEl);
  }
}
function $p(t) {
  t();
}
class DA extends Ut {
  constructor() {
    super(...arguments), this.headerElRef = ht();
  }
  renderSimpleLayout(e, n) {
    let { props: r, context: i } = this, l = [], s = rd(i.options);
    return e && l.push({
      type: "header",
      key: "header",
      isSticky: s,
      chunk: {
        elRef: this.headerElRef,
        tableClassName: "fc-col-header",
        rowContent: e
      }
    }), l.push({
      type: "body",
      key: "body",
      liquid: !0,
      chunk: { content: n }
    }), y(
      Lo,
      { elClasses: ["fc-daygrid"], viewSpec: i.viewSpec },
      y(Np, { liquid: !r.isHeightAuto && !r.forPrint, collapsibleWidth: r.forPrint, cols: [], sections: l })
    );
  }
  renderHScrollLayout(e, n, r, i) {
    let l = this.context.pluginHooks.scrollGridImpl;
    if (!l)
      throw new Error("No ScrollGrid implementation");
    let { props: s, context: o } = this, a = !s.forPrint && rd(o.options), u = !s.forPrint && L0(o.options), c = [];
    return e && c.push({
      type: "header",
      key: "header",
      isSticky: a,
      chunks: [{
        key: "main",
        elRef: this.headerElRef,
        tableClassName: "fc-col-header",
        rowContent: e
      }]
    }), c.push({
      type: "body",
      key: "body",
      liquid: !0,
      chunks: [{
        key: "main",
        content: n
      }]
    }), u && c.push({
      type: "footer",
      key: "footer",
      isSticky: !0,
      chunks: [{
        key: "main",
        content: F0
      }]
    }), y(
      Lo,
      { elClasses: ["fc-daygrid"], viewSpec: o.viewSpec },
      y(l, { liquid: !s.isHeightAuto && !s.forPrint, forPrint: s.forPrint, collapsibleWidth: s.forPrint, colGroups: [{ cols: [{ span: r, minWidth: i }] }], sections: c })
    );
  }
}
function Gi(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n[r] = [];
  for (let r of t)
    n[r.row].push(r);
  return n;
}
function bi(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n[r] = [];
  for (let r of t)
    n[r.firstCol].push(r);
  return n;
}
function pd(t, e) {
  let n = [];
  if (t) {
    for (let r = 0; r < e; r += 1)
      n[r] = {
        affectedInstances: t.affectedInstances,
        isEvent: t.isEvent,
        segs: []
      };
    for (let r of t.segs)
      n[r.row].segs.push(r);
  } else
    for (let r = 0; r < e; r += 1)
      n[r] = null;
  return n;
}
const Qp = te({
  hour: "numeric",
  minute: "2-digit",
  omitZeroMinute: !0,
  meridiem: "narrow"
});
function Gp(t) {
  let { display: e } = t.eventRange.ui;
  return e === "list-item" || e === "auto" && !t.eventRange.def.allDay && t.firstCol === t.lastCol && // can't be multi-day
  t.isStart && // "
  t.isEnd;
}
class Yp extends W {
  render() {
    let { props: e } = this;
    return y(Mp, Object.assign({}, e, { elClasses: ["fc-daygrid-event", "fc-daygrid-block-event", "fc-h-event"], defaultTimeFormat: Qp, defaultDisplayEventEnd: e.defaultDisplayEventEnd, disableResizing: !e.seg.eventRange.def.allDay }));
  }
}
class Zp extends W {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i } = e, l = r.eventTimeFormat || Qp, s = kr(i, l, n, !0, e.defaultDisplayEventEnd);
    return y(Zl, Object.assign({}, e, { elTag: "a", elClasses: ["fc-daygrid-event", "fc-daygrid-dot-event"], elAttrs: tu(e.seg, n), defaultGenerator: RA, timeText: s, isResizing: !1, isDateSelecting: !1 }));
  }
}
function RA(t) {
  return y(
    Q,
    null,
    y("div", { className: "fc-daygrid-event-dot", style: { borderColor: t.borderColor || t.backgroundColor } }),
    t.timeText && y("div", { className: "fc-event-time" }, t.timeText),
    y("div", { className: "fc-event-title" }, t.event.title || y(Q, null, " "))
  );
}
class xA extends W {
  constructor() {
    super(...arguments), this.compileSegs = z(TA);
  }
  render() {
    let { props: e } = this, { allSegs: n, invisibleSegs: r } = this.compileSegs(e.singlePlacements);
    return y(J0, { elClasses: ["fc-daygrid-more-link"], dateProfile: e.dateProfile, todayRange: e.todayRange, allDayDate: e.allDayDate, moreCnt: e.moreCnt, allSegs: n, hiddenSegs: r, alignmentElRef: e.alignmentElRef, alignGridTop: e.alignGridTop, extraDateSpan: e.extraDateSpan, popoverContent: () => {
      let i = (e.eventDrag ? e.eventDrag.affectedInstances : null) || (e.eventResize ? e.eventResize.affectedInstances : null) || {};
      return y(Q, null, n.map((l) => {
        let s = l.eventRange.instance.instanceId;
        return y("div", { className: "fc-daygrid-event-harness", key: s, style: {
          visibility: i[s] ? "hidden" : ""
        } }, Gp(l) ? y(Zp, Object.assign({ seg: l, isDragging: !1, isSelected: s === e.eventSelection, defaultDisplayEventEnd: !1 }, Bn(l, e.todayRange))) : y(Yp, Object.assign({ seg: l, isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: s === e.eventSelection, defaultDisplayEventEnd: !1 }, Bn(l, e.todayRange))));
      }));
    } });
  }
}
function TA(t) {
  let e = [], n = [];
  for (let r of t)
    e.push(r.seg), r.isVisible || n.push(r.seg);
  return { allSegs: e, invisibleSegs: n };
}
const bA = te({ week: "narrow" });
class NA extends Ut {
  constructor() {
    super(...arguments), this.rootElRef = ht(), this.state = {
      dayNumberId: Ot()
    }, this.handleRootEl = (e) => {
      nt(this.rootElRef, e), nt(this.props.elRef, e);
    };
  }
  render() {
    let { context: e, props: n, state: r, rootElRef: i } = this, { options: l, dateEnv: s } = e, { date: o, dateProfile: a } = n;
    const u = n.showDayNumber && IA(o, a.currentRange, s);
    return y(Ip, { elTag: "td", elRef: this.handleRootEl, elClasses: [
      "fc-daygrid-day",
      ...n.extraClassNames || []
    ], elAttrs: Object.assign(Object.assign(Object.assign({}, n.extraDataAttrs), n.showDayNumber ? { "aria-labelledby": r.dayNumberId } : {}), { role: "gridcell" }), defaultGenerator: MA, date: o, dateProfile: a, todayRange: n.todayRange, showDayNumber: n.showDayNumber, isMonthStart: u, extraRenderProps: n.extraRenderProps }, (c, d) => y(
      "div",
      { ref: n.innerElRef, className: "fc-daygrid-day-frame fc-scrollgrid-sync-inner", style: { minHeight: n.minHeight } },
      n.showWeekNumber && y(Z0, { elTag: "a", elClasses: ["fc-daygrid-week-number"], elAttrs: Yr(e, o, "week"), date: o, defaultFormat: bA }),
      !d.isDisabled && (n.showDayNumber || Op(l) || n.forceDayTop) ? y(
        "div",
        { className: "fc-daygrid-day-top" },
        y(c, { elTag: "a", elClasses: [
          "fc-daygrid-day-number",
          u && "fc-daygrid-month-start"
        ], elAttrs: Object.assign(Object.assign({}, Yr(e, o)), { id: r.dayNumberId }) })
      ) : n.showDayNumber ? (
        // for creating correct amount of space (see issue #7162)
        y(
          "div",
          { className: "fc-daygrid-day-top", style: { visibility: "hidden" } },
          y("a", { className: "fc-daygrid-day-number" }, " ")
        )
      ) : void 0,
      y(
        "div",
        { className: "fc-daygrid-day-events", ref: n.fgContentElRef },
        n.fgContent,
        y(
          "div",
          { className: "fc-daygrid-day-bottom", style: { marginTop: n.moreMarginTop } },
          y(xA, { allDayDate: o, singlePlacements: n.singlePlacements, moreCnt: n.moreCnt, alignmentElRef: i, alignGridTop: !n.showDayNumber, extraDateSpan: n.extraDateSpan, dateProfile: n.dateProfile, eventSelection: n.eventSelection, eventDrag: n.eventDrag, eventResize: n.eventResize, todayRange: n.todayRange })
        )
      ),
      y("div", { className: "fc-daygrid-day-bg" }, n.bgContent)
    ));
  }
}
function MA(t) {
  return t.dayNumberText || y(Q, null, " ");
}
function IA(t, e, n) {
  const { start: r, end: i } = e, l = Ht(i, -1), s = n.getYear(r), o = n.getMonth(r), a = n.getYear(l), u = n.getMonth(l);
  return !(s === a && o === u) && // first date in current view?
  (t.valueOf() === r.valueOf() || // a month-start that's within the current range?
  n.getDay(t) === 1 && t.valueOf() < i.valueOf());
}
function qp(t) {
  return t.eventRange.instance.instanceId + ":" + t.firstCol;
}
function Kp(t) {
  return qp(t) + ":" + t.lastCol;
}
function OA(t, e, n, r, i, l, s) {
  let o = new jA((p) => {
    let g = t[p.index].eventRange.instance.instanceId + ":" + p.span.start + ":" + (p.span.end - 1);
    return i[g] || 1;
  });
  o.allowReslicing = !0, o.strictOrder = r, e === !0 || n === !0 ? (o.maxCoord = l, o.hiddenConsumes = !0) : typeof e == "number" ? o.maxStackCnt = e : typeof n == "number" && (o.maxStackCnt = n, o.hiddenConsumes = !0);
  let a = [], u = [];
  for (let p = 0; p < t.length; p += 1) {
    let g = t[p], v = Kp(g);
    i[v] != null ? a.push({
      index: p,
      span: {
        start: g.firstCol,
        end: g.lastCol + 1
      }
    }) : u.push(g);
  }
  let c = o.addSegs(a), d = o.toRects(), { singleColPlacements: f, multiColPlacements: h, leftoverMargins: m } = PA(d, t, s), E = [], S = [];
  for (let p of u) {
    h[p.firstCol].push({
      seg: p,
      isVisible: !1,
      isAbsolute: !0,
      absoluteTop: 0,
      marginTop: 0
    });
    for (let g = p.firstCol; g <= p.lastCol; g += 1)
      f[g].push({
        seg: Fn(p, g, g + 1, s),
        isVisible: !1,
        isAbsolute: !1,
        absoluteTop: 0,
        marginTop: 0
      });
  }
  for (let p = 0; p < s.length; p += 1)
    E.push(0);
  for (let p of c) {
    let g = t[p.index], v = p.span;
    h[v.start].push({
      seg: Fn(g, v.start, v.end, s),
      isVisible: !1,
      isAbsolute: !0,
      absoluteTop: 0,
      marginTop: 0
    });
    for (let A = v.start; A < v.end; A += 1)
      E[A] += 1, f[A].push({
        seg: Fn(g, A, A + 1, s),
        isVisible: !1,
        isAbsolute: !1,
        absoluteTop: 0,
        marginTop: 0
      });
  }
  for (let p = 0; p < s.length; p += 1)
    S.push(m[p]);
  return { singleColPlacements: f, multiColPlacements: h, moreCnts: E, moreMarginTops: S };
}
function PA(t, e, n) {
  let r = zA(t, n.length), i = [], l = [], s = [];
  for (let o = 0; o < n.length; o += 1) {
    let a = r[o], u = [], c = 0, d = 0;
    for (let h of a) {
      let m = e[h.index];
      u.push({
        seg: Fn(m, o, o + 1, n),
        isVisible: !0,
        isAbsolute: !1,
        absoluteTop: h.levelCoord,
        marginTop: h.levelCoord - c
      }), c = h.levelCoord + h.thickness;
    }
    let f = [];
    c = 0, d = 0;
    for (let h of a) {
      let m = e[h.index], E = h.span.end - h.span.start > 1, S = h.span.start === o;
      d += h.levelCoord - c, c = h.levelCoord + h.thickness, E ? (d += h.thickness, S && f.push({
        seg: Fn(m, h.span.start, h.span.end, n),
        isVisible: !0,
        isAbsolute: !0,
        absoluteTop: h.levelCoord,
        marginTop: 0
      })) : S && (f.push({
        seg: Fn(m, h.span.start, h.span.end, n),
        isVisible: !0,
        isAbsolute: !1,
        absoluteTop: h.levelCoord,
        marginTop: d
        // claim the margin
      }), d = 0);
    }
    i.push(u), l.push(f), s.push(d);
  }
  return { singleColPlacements: i, multiColPlacements: l, leftoverMargins: s };
}
function zA(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n.push([]);
  for (let r of t)
    for (let i = r.span.start; i < r.span.end; i += 1)
      n[i].push(r);
  return n;
}
function Fn(t, e, n, r) {
  if (t.firstCol === e && t.lastCol === n - 1)
    return t;
  let i = t.eventRange, l = i.range, s = cn(l, {
    start: r[e].date,
    end: ne(r[n - 1].date, 1)
  });
  return Object.assign(Object.assign({}, t), { firstCol: e, lastCol: n - 1, eventRange: {
    def: i.def,
    ui: Object.assign(Object.assign({}, i.ui), { durationEditable: !1 }),
    instance: i.instance,
    range: s
  }, isStart: t.isStart && s.start.valueOf() === l.start.valueOf(), isEnd: t.isEnd && s.end.valueOf() === l.end.valueOf() });
}
class jA extends A0 {
  constructor() {
    super(...arguments), this.hiddenConsumes = !1, this.forceHidden = {};
  }
  addSegs(e) {
    const n = super.addSegs(e), { entriesByLevel: r } = this, i = (l) => !this.forceHidden[Dr(l)];
    for (let l = 0; l < r.length; l += 1)
      r[l] = r[l].filter(i);
    return n;
  }
  handleInvalidInsertion(e, n, r) {
    const { entriesByLevel: i, forceHidden: l } = this, { touchingEntry: s, touchingLevel: o, touchingLateral: a } = e;
    if (this.hiddenConsumes && s) {
      const u = Dr(s);
      if (!l[u])
        if (this.allowReslicing) {
          const c = Object.assign(Object.assign({}, s), { span: Dp(s.span, n.span) }), d = Dr(c);
          l[d] = !0, i[o][a] = c, r.push(c), this.splitEntry(s, n, r);
        } else
          l[u] = !0, r.push(s);
    }
    super.handleInvalidInsertion(e, n, r);
  }
}
class Xp extends Ut {
  constructor() {
    super(...arguments), this.cellElRefs = new tn(), this.frameElRefs = new tn(), this.fgElRefs = new tn(), this.segHarnessRefs = new tn(), this.rootElRef = ht(), this.state = {
      framePositions: null,
      maxContentHeight: null,
      segHeights: {}
    }, this.handleResize = (e) => {
      e && this.updateSizing(!0);
    };
  }
  render() {
    let { props: e, state: n, context: r } = this, { options: i } = r, l = e.cells.length, s = bi(e.businessHourSegs, l), o = bi(e.bgEventSegs, l), a = bi(this.getHighlightSegs(), l), u = bi(this.getMirrorSegs(), l), { singleColPlacements: c, multiColPlacements: d, moreCnts: f, moreMarginTops: h } = OA(Ap(e.fgEventSegs, i.eventOrder), e.dayMaxEvents, e.dayMaxEventRows, i.eventOrderStrict, n.segHeights, n.maxContentHeight, e.cells), m = (
      // TODO: messy way to compute this
      e.eventDrag && e.eventDrag.affectedInstances || e.eventResize && e.eventResize.affectedInstances || {}
    );
    return y(
      "tr",
      { ref: this.rootElRef, role: "row" },
      e.renderIntro && e.renderIntro(),
      e.cells.map((E, S) => {
        let p = this.renderFgSegs(S, e.forPrint ? c[S] : d[S], e.todayRange, m), g = this.renderFgSegs(S, HA(u[S], d), e.todayRange, {}, !!e.eventDrag, !!e.eventResize, !1);
        return y(NA, { key: E.key, elRef: this.cellElRefs.createRef(E.key), innerElRef: this.frameElRefs.createRef(E.key), dateProfile: e.dateProfile, date: E.date, showDayNumber: e.showDayNumbers, showWeekNumber: e.showWeekNumbers && S === 0, forceDayTop: e.showWeekNumbers, todayRange: e.todayRange, eventSelection: e.eventSelection, eventDrag: e.eventDrag, eventResize: e.eventResize, extraRenderProps: E.extraRenderProps, extraDataAttrs: E.extraDataAttrs, extraClassNames: E.extraClassNames, extraDateSpan: E.extraDateSpan, moreCnt: f[S], moreMarginTop: h[S], singlePlacements: c[S], fgContentElRef: this.fgElRefs.createRef(E.key), fgContent: (
          // Fragment scopes the keys
          y(
            Q,
            null,
            y(Q, null, p),
            y(Q, null, g)
          )
        ), bgContent: (
          // Fragment scopes the keys
          y(
            Q,
            null,
            this.renderFillSegs(a[S], "highlight"),
            this.renderFillSegs(s[S], "non-business"),
            this.renderFillSegs(o[S], "bg-event")
          )
        ), minHeight: e.cellMinHeight });
      })
    );
  }
  componentDidMount() {
    this.updateSizing(!0), this.context.addResizeHandler(this.handleResize);
  }
  componentDidUpdate(e, n) {
    let r = this.props;
    this.updateSizing(!Be(e, r));
  }
  componentWillUnmount() {
    this.context.removeResizeHandler(this.handleResize);
  }
  getHighlightSegs() {
    let { props: e } = this;
    return e.eventDrag && e.eventDrag.segs.length ? e.eventDrag.segs : e.eventResize && e.eventResize.segs.length ? e.eventResize.segs : e.dateSelectionSegs;
  }
  getMirrorSegs() {
    let { props: e } = this;
    return e.eventResize && e.eventResize.segs.length ? e.eventResize.segs : [];
  }
  renderFgSegs(e, n, r, i, l, s, o) {
    let { context: a } = this, { eventSelection: u } = this.props, { framePositions: c } = this.state, d = this.props.cells.length === 1, f = l || s || o, h = [];
    if (c)
      for (let m of n) {
        let { seg: E } = m, { instanceId: S } = E.eventRange.instance, p = m.isVisible && !i[S], g = m.isAbsolute, v = "", A = "";
        g && (a.isRtl ? (A = 0, v = c.lefts[E.lastCol] - c.lefts[E.firstCol]) : (v = 0, A = c.rights[E.firstCol] - c.rights[E.lastCol])), h.push(y("div", { className: "fc-daygrid-event-harness" + (g ? " fc-daygrid-event-harness-abs" : ""), key: qp(E), ref: f ? null : this.segHarnessRefs.createRef(Kp(E)), style: {
          visibility: p ? "" : "hidden",
          marginTop: g ? "" : m.marginTop,
          top: g ? m.absoluteTop : "",
          left: v,
          right: A
        } }, Gp(E) ? y(Zp, Object.assign({ seg: E, isDragging: l, isSelected: S === u, defaultDisplayEventEnd: d }, Bn(E, r))) : y(Yp, Object.assign({ seg: E, isDragging: l, isResizing: s, isDateSelecting: o, isSelected: S === u, defaultDisplayEventEnd: d }, Bn(E, r)))));
      }
    return h;
  }
  renderFillSegs(e, n) {
    let { isRtl: r } = this.context, { todayRange: i } = this.props, { framePositions: l } = this.state, s = [];
    if (l)
      for (let o of e) {
        let a = r ? {
          right: 0,
          left: l.lefts[o.lastCol] - l.lefts[o.firstCol]
        } : {
          left: 0,
          right: l.rights[o.firstCol] - l.rights[o.lastCol]
        };
        s.push(y("div", { key: e0(o.eventRange), className: "fc-daygrid-bg-harness", style: a }, n === "bg-event" ? y(Q0, Object.assign({ seg: o }, Bn(o, i))) : Y0(n)));
      }
    return y(Q, {}, ...s);
  }
  updateSizing(e) {
    let { props: n, state: r, frameElRefs: i } = this;
    if (!n.forPrint && n.clientWidth !== null) {
      if (e) {
        let a = n.cells.map((u) => i.currentMap[u.key]);
        if (a.length) {
          let u = this.rootElRef.current, c = new bl(
            u,
            a,
            !0,
            // isHorizontal
            !1
          );
          (!r.framePositions || !r.framePositions.similarTo(c)) && this.setState({
            framePositions: new bl(
              u,
              a,
              !0,
              // isHorizontal
              !1
            )
          });
        }
      }
      const l = this.state.segHeights, s = this.querySegHeights(), o = n.dayMaxEvents === !0 || n.dayMaxEventRows === !0;
      this.safeSetState({
        // HACK to prevent oscillations of events being shown/hidden from max-event-rows
        // Essentially, once you compute an element's height, never null-out.
        // TODO: always display all events, as visibility:hidden?
        segHeights: Object.assign(Object.assign({}, l), s),
        maxContentHeight: o ? this.computeMaxContentHeight() : null
      });
    }
  }
  querySegHeights() {
    let e = this.segHarnessRefs.currentMap, n = {};
    for (let r in e) {
      let i = Math.round(e[r].getBoundingClientRect().height);
      n[r] = Math.max(n[r] || 0, i);
    }
    return n;
  }
  computeMaxContentHeight() {
    let e = this.props.cells[0].key, n = this.cellElRefs.currentMap[e], r = this.fgElRefs.currentMap[e];
    return n.getBoundingClientRect().bottom - r.getBoundingClientRect().top;
  }
  getCellEls() {
    let e = this.cellElRefs.currentMap;
    return this.props.cells.map((n) => e[n.key]);
  }
}
Xp.addStateEquality({
  segHeights: Be
});
function HA(t, e) {
  if (!t.length)
    return [];
  let n = BA(e);
  return t.map((r) => ({
    seg: r,
    isVisible: !0,
    isAbsolute: !0,
    absoluteTop: n[r.eventRange.instance.instanceId],
    marginTop: 0
  }));
}
function BA(t) {
  let e = {};
  for (let n of t)
    for (let r of n)
      e[r.seg.eventRange.instance.instanceId] = r.absoluteTop;
  return e;
}
class FA extends Ut {
  constructor() {
    super(...arguments), this.splitBusinessHourSegs = z(Gi), this.splitBgEventSegs = z(LA), this.splitFgEventSegs = z(Gi), this.splitDateSelectionSegs = z(Gi), this.splitEventDrag = z(pd), this.splitEventResize = z(pd), this.rowRefs = new tn();
  }
  render() {
    let { props: e, context: n } = this, r = e.cells.length, i = this.splitBusinessHourSegs(e.businessHourSegs, r), l = this.splitBgEventSegs(e.bgEventSegs, r), s = this.splitFgEventSegs(e.fgEventSegs, r), o = this.splitDateSelectionSegs(e.dateSelectionSegs, r), a = this.splitEventDrag(e.eventDrag, r), u = this.splitEventResize(e.eventResize, r), c = r >= 7 && e.clientWidth ? e.clientWidth / n.options.aspectRatio / 6 : null;
    return y(ii, { unit: "day" }, (d, f) => y(Q, null, e.cells.map((h, m) => y(Xp, {
      ref: this.rowRefs.createRef(m),
      key: h.length ? h[0].date.toISOString() : m,
      showDayNumbers: r > 1,
      showWeekNumbers: e.showWeekNumbers,
      todayRange: f,
      dateProfile: e.dateProfile,
      cells: h,
      renderIntro: e.renderRowIntro,
      businessHourSegs: i[m],
      eventSelection: e.eventSelection,
      bgEventSegs: l[m],
      fgEventSegs: s[m],
      dateSelectionSegs: o[m],
      eventDrag: a[m],
      eventResize: u[m],
      dayMaxEvents: e.dayMaxEvents,
      dayMaxEventRows: e.dayMaxEventRows,
      clientWidth: e.clientWidth,
      clientHeight: e.clientHeight,
      cellMinHeight: c,
      forPrint: e.forPrint
    }))));
  }
  componentDidMount() {
    this.registerInteractiveComponent();
  }
  componentDidUpdate() {
    this.registerInteractiveComponent();
  }
  registerInteractiveComponent() {
    if (!this.rootEl) {
      const e = this.rowRefs.currentMap[0].getCellEls()[0], n = e ? e.closest(".fc-daygrid-body") : null;
      n && (this.rootEl = n, this.context.registerInteractiveComponent(this, {
        el: n,
        isHitComboAllowed: this.props.isHitComboAllowed
      }));
    }
  }
  componentWillUnmount() {
    this.rootEl && (this.context.unregisterInteractiveComponent(this), this.rootEl = null);
  }
  // Hit System
  // ----------------------------------------------------------------------------------------------------
  prepareHits() {
    this.rowPositions = new bl(
      this.rootEl,
      this.rowRefs.collect().map((e) => e.getCellEls()[0]),
      // first cell el in each row. TODO: not optimal
      !1,
      !0
    ), this.colPositions = new bl(
      this.rootEl,
      this.rowRefs.currentMap[0].getCellEls(),
      // cell els in first row
      !0,
      // horizontal
      !1
    );
  }
  queryHit(e, n) {
    let { colPositions: r, rowPositions: i } = this, l = r.leftToIndex(e), s = i.topToIndex(n);
    if (s != null && l != null) {
      let o = this.props.cells[s][l];
      return {
        dateProfile: this.props.dateProfile,
        dateSpan: Object.assign({ range: this.getCellRange(s, l), allDay: !0 }, o.extraDateSpan),
        dayEl: this.getCellEl(s, l),
        rect: {
          left: r.lefts[l],
          right: r.rights[l],
          top: i.tops[s],
          bottom: i.bottoms[s]
        },
        layer: 0
      };
    }
    return null;
  }
  getCellEl(e, n) {
    return this.rowRefs.currentMap[e].getCellEls()[n];
  }
  getCellRange(e, n) {
    let r = this.props.cells[e][n].date, i = ne(r, 1);
    return { start: r, end: i };
  }
}
function LA(t, e) {
  return Gi(t.filter(UA), e);
}
function UA(t) {
  return t.eventRange.def.allDay;
}
class VA extends Ut {
  constructor() {
    super(...arguments), this.elRef = ht(), this.needsScrollReset = !1;
  }
  render() {
    let { props: e } = this, { dayMaxEventRows: n, dayMaxEvents: r, expandRows: i } = e, l = r === !0 || n === !0;
    l && !i && (l = !1, n = null, r = null);
    let s = [
      "fc-daygrid-body",
      l ? "fc-daygrid-body-balanced" : "fc-daygrid-body-unbalanced",
      i ? "" : "fc-daygrid-body-natural"
      // will height of one row depend on the others?
    ];
    return y(
      "div",
      { ref: this.elRef, className: s.join(" "), style: {
        // these props are important to give this wrapper correct dimensions for interactions
        // TODO: if we set it here, can we avoid giving to inner tables?
        width: e.clientWidth,
        minWidth: e.tableMinWidth
      } },
      y(
        "table",
        { role: "presentation", className: "fc-scrollgrid-sync-table", style: {
          width: e.clientWidth,
          minWidth: e.tableMinWidth,
          height: i ? e.clientHeight : ""
        } },
        e.colGroupNode,
        y(
          "tbody",
          { role: "presentation" },
          y(FA, { dateProfile: e.dateProfile, cells: e.cells, renderRowIntro: e.renderRowIntro, showWeekNumbers: e.showWeekNumbers, clientWidth: e.clientWidth, clientHeight: e.clientHeight, businessHourSegs: e.businessHourSegs, bgEventSegs: e.bgEventSegs, fgEventSegs: e.fgEventSegs, dateSelectionSegs: e.dateSelectionSegs, eventSelection: e.eventSelection, eventDrag: e.eventDrag, eventResize: e.eventResize, dayMaxEvents: r, dayMaxEventRows: n, forPrint: e.forPrint, isHitComboAllowed: e.isHitComboAllowed })
        )
      )
    );
  }
  componentDidMount() {
    this.requestScrollReset();
  }
  componentDidUpdate(e) {
    e.dateProfile !== this.props.dateProfile ? this.requestScrollReset() : this.flushScrollReset();
  }
  requestScrollReset() {
    this.needsScrollReset = !0, this.flushScrollReset();
  }
  flushScrollReset() {
    if (this.needsScrollReset && this.props.clientWidth) {
      const e = WA(this.elRef.current, this.props.dateProfile);
      if (e) {
        const n = e.closest(".fc-daygrid-body"), r = n.closest(".fc-scroller"), i = e.getBoundingClientRect().top - n.getBoundingClientRect().top;
        r.scrollTop = i ? i + 1 : 0;
      }
      this.needsScrollReset = !1;
    }
  }
}
function WA(t, e) {
  let n;
  return e.currentRangeUnit.match(/year|month/) && (n = t.querySelector(`[data-date="${by(e.currentDate)}-01"]`)), n || (n = t.querySelector(`[data-date="${ei(e.currentDate)}"]`)), n;
}
class $A extends b0 {
  constructor() {
    super(...arguments), this.forceDayIfListItem = !0;
  }
  sliceRange(e, n) {
    return n.sliceRange(e);
  }
}
class QA extends Ut {
  constructor() {
    super(...arguments), this.slicer = new $A(), this.tableRef = ht();
  }
  render() {
    let { props: e, context: n } = this;
    return y(VA, Object.assign({ ref: this.tableRef }, this.slicer.sliceProps(e, e.dateProfile, e.nextDayThreshold, n, e.dayTableModel), { dateProfile: e.dateProfile, cells: e.dayTableModel.cells, colGroupNode: e.colGroupNode, tableMinWidth: e.tableMinWidth, renderRowIntro: e.renderRowIntro, dayMaxEvents: e.dayMaxEvents, dayMaxEventRows: e.dayMaxEventRows, showWeekNumbers: e.showWeekNumbers, expandRows: e.expandRows, headerAlignElRef: e.headerAlignElRef, clientWidth: e.clientWidth, clientHeight: e.clientHeight, forPrint: e.forPrint }));
  }
}
class GA extends DA {
  constructor() {
    super(...arguments), this.buildDayTableModel = z(YA), this.headerRef = ht(), this.tableRef = ht();
  }
  render() {
    let { options: e, dateProfileGenerator: n } = this.context, { props: r } = this, i = this.buildDayTableModel(r.dateProfile, n), l = e.dayHeaders && y(D0, { ref: this.headerRef, dateProfile: r.dateProfile, dates: i.headerDates, datesRepDistinctDays: i.rowCnt === 1 }), s = (o) => y(QA, { ref: this.tableRef, dateProfile: r.dateProfile, dayTableModel: i, businessHours: r.businessHours, dateSelection: r.dateSelection, eventStore: r.eventStore, eventUiBases: r.eventUiBases, eventSelection: r.eventSelection, eventDrag: r.eventDrag, eventResize: r.eventResize, nextDayThreshold: e.nextDayThreshold, colGroupNode: o.tableColGroupNode, tableMinWidth: o.tableMinWidth, dayMaxEvents: e.dayMaxEvents, dayMaxEventRows: e.dayMaxEventRows, showWeekNumbers: e.weekNumbers, expandRows: !r.isHeightAuto, headerAlignElRef: this.headerElRef, clientWidth: o.clientWidth, clientHeight: o.clientHeight, forPrint: r.forPrint });
    return e.dayMinWidth ? this.renderHScrollLayout(l, s, i.colCnt, e.dayMinWidth) : this.renderSimpleLayout(l, s);
  }
}
function YA(t, e) {
  let n = new x0(t.renderRange, e);
  return new T0(n, /year|month|week/.test(t.currentRangeUnit));
}
class ZA extends cp {
  // Computes the date range that will be rendered
  buildRenderRange(e, n, r) {
    let i = super.buildRenderRange(e, n, r), { props: l } = this;
    return qA({
      currentRange: i,
      snapToWeek: /^(year|month)$/.test(n),
      fixedWeekCount: l.fixedWeekCount,
      dateEnv: l.dateEnv
    });
  }
}
function qA(t) {
  let { dateEnv: e, currentRange: n } = t, { start: r, end: i } = n, l;
  if (t.snapToWeek && (r = e.startOfWeek(r), l = e.startOfWeek(i), l.valueOf() !== i.valueOf() && (i = Hc(l, 1))), t.fixedWeekCount) {
    let s = e.startOfWeek(e.startOfMonth(ne(n.end, -1))), o = Math.ceil(
      // could be partial weeks due to hiddenDays
      yy(s, i)
    );
    i = Hc(i, 6 - o);
  }
  return { start: r, end: i };
}
var KA = ':root{--fc-daygrid-event-dot-width:8px}.fc-daygrid-day-events:after,.fc-daygrid-day-events:before,.fc-daygrid-day-frame:after,.fc-daygrid-day-frame:before,.fc-daygrid-event-harness:after,.fc-daygrid-event-harness:before{clear:both;content:"";display:table}.fc .fc-daygrid-body{position:relative;z-index:1}.fc .fc-daygrid-day.fc-day-today{background-color:var(--fc-today-bg-color)}.fc .fc-daygrid-day-frame{min-height:100%;position:relative}.fc .fc-daygrid-day-top{display:flex;flex-direction:row-reverse}.fc .fc-day-other .fc-daygrid-day-top{opacity:.3}.fc .fc-daygrid-day-number{padding:4px;position:relative;z-index:4}.fc .fc-daygrid-month-start{font-size:1.1em;font-weight:700}.fc .fc-daygrid-day-events{margin-top:1px}.fc .fc-daygrid-body-balanced .fc-daygrid-day-events{left:0;position:absolute;right:0}.fc .fc-daygrid-body-unbalanced .fc-daygrid-day-events{min-height:2em;position:relative}.fc .fc-daygrid-body-natural .fc-daygrid-day-events{margin-bottom:1em}.fc .fc-daygrid-event-harness{position:relative}.fc .fc-daygrid-event-harness-abs{left:0;position:absolute;right:0;top:0}.fc .fc-daygrid-bg-harness{bottom:0;position:absolute;top:0}.fc .fc-daygrid-day-bg .fc-non-business{z-index:1}.fc .fc-daygrid-day-bg .fc-bg-event{z-index:2}.fc .fc-daygrid-day-bg .fc-highlight{z-index:3}.fc .fc-daygrid-event{margin-top:1px;z-index:6}.fc .fc-daygrid-event.fc-event-mirror{z-index:7}.fc .fc-daygrid-day-bottom{font-size:.85em;margin:0 2px}.fc .fc-daygrid-day-bottom:after,.fc .fc-daygrid-day-bottom:before{clear:both;content:"";display:table}.fc .fc-daygrid-more-link{border-radius:3px;cursor:pointer;line-height:1;margin-top:1px;max-width:100%;overflow:hidden;padding:2px;position:relative;white-space:nowrap;z-index:4}.fc .fc-daygrid-more-link:hover{background-color:rgba(0,0,0,.1)}.fc .fc-daygrid-week-number{background-color:var(--fc-neutral-bg-color);color:var(--fc-neutral-text-color);min-width:1.5em;padding:2px;position:absolute;text-align:center;top:0;z-index:5}.fc .fc-more-popover .fc-popover-body{min-width:220px;padding:10px}.fc-direction-ltr .fc-daygrid-event.fc-event-start,.fc-direction-rtl .fc-daygrid-event.fc-event-end{margin-left:2px}.fc-direction-ltr .fc-daygrid-event.fc-event-end,.fc-direction-rtl .fc-daygrid-event.fc-event-start{margin-right:2px}.fc-direction-ltr .fc-daygrid-more-link{float:left}.fc-direction-ltr .fc-daygrid-week-number{border-radius:0 0 3px 0;left:0}.fc-direction-rtl .fc-daygrid-more-link{float:right}.fc-direction-rtl .fc-daygrid-week-number{border-radius:0 0 0 3px;right:0}.fc-liquid-hack .fc-daygrid-day-frame{position:static}.fc-daygrid-event{border-radius:3px;font-size:var(--fc-small-font-size);position:relative;white-space:nowrap}.fc-daygrid-block-event .fc-event-time{font-weight:700}.fc-daygrid-block-event .fc-event-time,.fc-daygrid-block-event .fc-event-title{padding:1px}.fc-daygrid-dot-event{align-items:center;display:flex;padding:2px 0}.fc-daygrid-dot-event .fc-event-title{flex-grow:1;flex-shrink:1;font-weight:700;min-width:0;overflow:hidden}.fc-daygrid-dot-event.fc-event-mirror,.fc-daygrid-dot-event:hover{background:rgba(0,0,0,.1)}.fc-daygrid-dot-event.fc-event-selected:before{bottom:-10px;top:-10px}.fc-daygrid-event-dot{border:calc(var(--fc-daygrid-event-dot-width)/2) solid var(--fc-event-border-color);border-radius:calc(var(--fc-daygrid-event-dot-width)/2);box-sizing:content-box;height:0;margin:0 4px;width:0}.fc-direction-ltr .fc-daygrid-event .fc-event-time{margin-right:3px}.fc-direction-rtl .fc-daygrid-event .fc-event-time{margin-left:3px}';
Ua(KA);
var XA = Vt({
  name: "@fullcalendar/daygrid",
  initialView: "dayGridMonth",
  views: {
    dayGrid: {
      component: GA,
      dateProfileGeneratorClass: ZA
    },
    dayGridDay: {
      type: "dayGrid",
      duration: { days: 1 }
    },
    dayGridWeek: {
      type: "dayGrid",
      duration: { weeks: 1 }
    },
    dayGridMonth: {
      type: "dayGrid",
      duration: { months: 1 },
      fixedWeekCount: !0
    },
    dayGridYear: {
      type: "dayGrid",
      duration: { years: 1 }
    }
  }
});
class JA extends W {
  constructor() {
    super(...arguments), this.state = {
      textId: Ot()
    };
  }
  render() {
    let { theme: e, dateEnv: n, options: r, viewApi: i } = this.context, { cellId: l, dayDate: s, todayRange: o } = this.props, { textId: a } = this.state, u = nu(s, o), c = r.listDayFormat ? n.format(s, r.listDayFormat) : "", d = r.listDaySideFormat ? n.format(s, r.listDaySideFormat) : "", f = Object.assign({
      date: n.toDate(s),
      view: i,
      textId: a,
      text: c,
      sideText: d,
      navLinkAttrs: Yr(this.context, s),
      sideNavLinkAttrs: Yr(this.context, s, "day", !1)
    }, u);
    return y(Fe, { elTag: "tr", elClasses: [
      "fc-list-day",
      ...Yl(u, e)
    ], elAttrs: {
      "data-date": ei(s)
    }, renderProps: f, generatorName: "dayHeaderContent", customGenerator: r.dayHeaderContent, defaultGenerator: eS, classNameGenerator: r.dayHeaderClassNames, didMount: r.dayHeaderDidMount, willUnmount: r.dayHeaderWillUnmount }, (h) => (
      // TODO: force-hide top border based on :first-child
      y(
        "th",
        { scope: "colgroup", colSpan: 3, id: l, "aria-labelledby": a },
        y(h, { elTag: "div", elClasses: [
          "fc-list-day-cushion",
          e.getClass("tableCellShaded")
        ] })
      )
    ));
  }
}
function eS(t) {
  return y(
    Q,
    null,
    t.text && y("a", Object.assign({ id: t.textId, className: "fc-list-day-text" }, t.navLinkAttrs), t.text),
    t.sideText && /* not keyboard tabbable */
    y("a", Object.assign({ "aria-hidden": !0, className: "fc-list-day-side-text" }, t.sideNavLinkAttrs), t.sideText)
  );
}
const tS = te({
  hour: "numeric",
  minute: "2-digit",
  meridiem: "short"
});
class nS extends W {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i, timeHeaderId: l, eventHeaderId: s, dateHeaderId: o } = e, a = r.eventTimeFormat || tS;
    return y(Zl, Object.assign({}, e, { elTag: "tr", elClasses: [
      "fc-list-event",
      i.eventRange.def.url && "fc-event-forced-url"
    ], defaultGenerator: () => rS(i, n), seg: i, timeText: "", disableDragging: !0, disableResizing: !0 }), (u, c) => y(
      Q,
      null,
      iS(i, a, n, l, o),
      y(
        "td",
        { "aria-hidden": !0, className: "fc-list-event-graphic" },
        y("span", { className: "fc-list-event-dot", style: {
          borderColor: c.borderColor || c.backgroundColor
        } })
      ),
      y(u, { elTag: "td", elClasses: ["fc-list-event-title"], elAttrs: { headers: `${s} ${o}` } })
    ));
  }
}
function rS(t, e) {
  let n = tu(t, e);
  return y("a", Object.assign({}, n), t.eventRange.def.title);
}
function iS(t, e, n, r, i) {
  let { options: l } = n;
  if (l.displayEventTime !== !1) {
    let s = t.eventRange.def, o = t.eventRange.instance, a = !1, u;
    if (s.allDay ? a = !0 : vE(t.eventRange.range) ? t.isStart ? u = kr(t, e, n, null, null, o.range.start, t.end) : t.isEnd ? u = kr(t, e, n, null, null, t.start, o.range.end) : a = !0 : u = kr(t, e, n), a) {
      let c = {
        text: n.options.allDayText,
        view: n.viewApi
      };
      return y(Fe, { elTag: "td", elClasses: ["fc-list-event-time"], elAttrs: {
        headers: `${r} ${i}`
      }, renderProps: c, generatorName: "allDayContent", customGenerator: l.allDayContent, defaultGenerator: lS, classNameGenerator: l.allDayClassNames, didMount: l.allDayDidMount, willUnmount: l.allDayWillUnmount });
    }
    return y("td", { className: "fc-list-event-time" }, u);
  }
  return null;
}
function lS(t) {
  return t.text;
}
class sS extends Ut {
  constructor() {
    super(...arguments), this.computeDateVars = z(aS), this.eventStoreToSegs = z(this._eventStoreToSegs), this.state = {
      timeHeaderId: Ot(),
      eventHeaderId: Ot(),
      dateHeaderIdRoot: Ot()
    }, this.setRootEl = (e) => {
      e ? this.context.registerInteractiveComponent(this, {
        el: e
      }) : this.context.unregisterInteractiveComponent(this);
    };
  }
  render() {
    let { props: e, context: n } = this, { dayDates: r, dayRanges: i } = this.computeDateVars(e.dateProfile), l = this.eventStoreToSegs(e.eventStore, e.eventUiBases, i);
    return y(
      Lo,
      { elRef: this.setRootEl, elClasses: [
        "fc-list",
        n.theme.getClass("table"),
        n.options.stickyHeaderDates !== !1 ? "fc-list-sticky" : ""
      ], viewSpec: n.viewSpec },
      y(Tp, { liquid: !e.isHeightAuto, overflowX: e.isHeightAuto ? "visible" : "hidden", overflowY: e.isHeightAuto ? "visible" : "auto" }, l.length > 0 ? this.renderSegList(l, r) : this.renderEmptyMessage())
    );
  }
  renderEmptyMessage() {
    let { options: e, viewApi: n } = this.context, r = {
      text: e.noEventsText,
      view: n
    };
    return y(Fe, { elTag: "div", elClasses: ["fc-list-empty"], renderProps: r, generatorName: "noEventsContent", customGenerator: e.noEventsContent, defaultGenerator: oS, classNameGenerator: e.noEventsClassNames, didMount: e.noEventsDidMount, willUnmount: e.noEventsWillUnmount }, (i) => y(i, { elTag: "div", elClasses: ["fc-list-empty-cushion"] }));
  }
  renderSegList(e, n) {
    let { theme: r, options: i } = this.context, { timeHeaderId: l, eventHeaderId: s, dateHeaderIdRoot: o } = this.state, a = uS(e);
    return y(ii, { unit: "day" }, (u, c) => {
      let d = [];
      for (let f = 0; f < a.length; f += 1) {
        let h = a[f];
        if (h) {
          let m = ei(n[f]), E = o + "-" + m;
          d.push(y(JA, { key: m, cellId: E, dayDate: n[f], todayRange: c })), h = Ap(h, i.eventOrder);
          for (let S of h)
            d.push(y(nS, Object.assign({ key: m + ":" + S.eventRange.instance.instanceId, seg: S, isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: !1, timeHeaderId: l, eventHeaderId: s, dateHeaderId: E }, Bn(S, c, u))));
        }
      }
      return y(
        "table",
        { className: "fc-list-table " + r.getClass("table") },
        y(
          "thead",
          null,
          y(
            "tr",
            null,
            y("th", { scope: "col", id: l }, i.timeHint),
            y("th", { scope: "col", "aria-hidden": !0 }),
            y("th", { scope: "col", id: s }, i.eventHint)
          )
        ),
        y("tbody", null, d)
      );
    });
  }
  _eventStoreToSegs(e, n, r) {
    return this.eventRangesToSegs(Wo(e, n, this.props.dateProfile.activeRange, this.context.options.nextDayThreshold).fg, r);
  }
  eventRangesToSegs(e, n) {
    let r = [];
    for (let i of e)
      r.push(...this.eventRangeToSegs(i, n));
    return r;
  }
  eventRangeToSegs(e, n) {
    let { dateEnv: r } = this.context, { nextDayThreshold: i } = this.context.options, l = e.range, s = e.def.allDay, o, a, u, c = [];
    for (o = 0; o < n.length; o += 1)
      if (a = cn(l, n[o]), a && (u = {
        component: this,
        eventRange: e,
        start: a.start,
        end: a.end,
        isStart: e.isStart && a.start.valueOf() === l.start.valueOf(),
        isEnd: e.isEnd && a.end.valueOf() === l.end.valueOf(),
        dayIndex: o
      }, c.push(u), !u.isEnd && !s && o + 1 < n.length && l.end < r.add(n[o + 1].start, i))) {
        u.end = l.end, u.isEnd = !0;
        break;
      }
    return c;
  }
}
function oS(t) {
  return t.text;
}
function aS(t) {
  let e = G(t.renderRange.start), n = t.renderRange.end, r = [], i = [];
  for (; e < n; )
    r.push(e), i.push({
      start: e,
      end: ne(e, 1)
    }), e = ne(e, 1);
  return { dayDates: r, dayRanges: i };
}
function uS(t) {
  let e = [], n, r;
  for (n = 0; n < t.length; n += 1)
    r = t[n], (e[r.dayIndex] || (e[r.dayIndex] = [])).push(r);
  return e;
}
var cS = ':root{--fc-list-event-dot-width:10px;--fc-list-event-hover-bg-color:#f5f5f5}.fc-theme-standard .fc-list{border:1px solid var(--fc-border-color)}.fc .fc-list-empty{align-items:center;background-color:var(--fc-neutral-bg-color);display:flex;height:100%;justify-content:center}.fc .fc-list-empty-cushion{margin:5em 0}.fc .fc-list-table{border-style:hidden;width:100%}.fc .fc-list-table tr>*{border-left:0;border-right:0}.fc .fc-list-sticky .fc-list-day>*{background:var(--fc-page-bg-color);position:sticky;top:0}.fc .fc-list-table thead{left:-10000px;position:absolute}.fc .fc-list-table tbody>tr:first-child th{border-top:0}.fc .fc-list-table th{padding:0}.fc .fc-list-day-cushion,.fc .fc-list-table td{padding:8px 14px}.fc .fc-list-day-cushion:after{clear:both;content:"";display:table}.fc-theme-standard .fc-list-day-cushion{background-color:var(--fc-neutral-bg-color)}.fc-direction-ltr .fc-list-day-text,.fc-direction-rtl .fc-list-day-side-text{float:left}.fc-direction-ltr .fc-list-day-side-text,.fc-direction-rtl .fc-list-day-text{float:right}.fc-direction-ltr .fc-list-table .fc-list-event-graphic{padding-right:0}.fc-direction-rtl .fc-list-table .fc-list-event-graphic{padding-left:0}.fc .fc-list-event.fc-event-forced-url{cursor:pointer}.fc .fc-list-event:hover td{background-color:var(--fc-list-event-hover-bg-color)}.fc .fc-list-event-graphic,.fc .fc-list-event-time{white-space:nowrap;width:1px}.fc .fc-list-event-dot{border:calc(var(--fc-list-event-dot-width)/2) solid var(--fc-event-border-color);border-radius:calc(var(--fc-list-event-dot-width)/2);box-sizing:content-box;display:inline-block;height:0;width:0}.fc .fc-list-event-title a{color:inherit;text-decoration:none}.fc .fc-list-event.fc-event-forced-url:hover a{text-decoration:underline}';
Ua(cS);
const dS = {
  listDayFormat: gd,
  listDaySideFormat: gd,
  noEventsClassNames: w,
  noEventsContent: w,
  noEventsDidMount: w,
  noEventsWillUnmount: w
  // noEventsText is defined in base options
};
function gd(t) {
  return t === !1 ? null : te(t);
}
var fS = Vt({
  name: "@fullcalendar/list",
  optionRefiners: dS,
  views: {
    list: {
      component: sS,
      buttonTextKey: "list",
      listDayFormat: { month: "long", day: "numeric", year: "numeric" }
      // like "January 1, 2016"
    },
    listDay: {
      type: "list",
      duration: { days: 1 },
      listDayFormat: { weekday: "long" }
      // day-of-week is all we need. full date is probably in headerToolbar
    },
    listWeek: {
      type: "list",
      duration: { weeks: 1 },
      listDayFormat: { weekday: "long" },
      listDaySideFormat: { month: "long", day: "numeric", year: "numeric" }
    },
    listMonth: {
      type: "list",
      duration: { month: 1 },
      listDaySideFormat: { weekday: "long" }
      // day-of-week is nice-to-have
    },
    listYear: {
      type: "list",
      duration: { year: 1 },
      listDaySideFormat: { weekday: "long" }
      // day-of-week is nice-to-have
    }
  }
}), hS = {
  code: "zh-cn",
  week: {
    // GB/T 7408-1994《数据元和交换格式·信息交换·日期和时间表示法》与ISO 8601:1988等效
    dow: 1,
    doy: 4
    // The week that contains Jan 4th is the first week of the year.
  },
  buttonText: {
    prev: "上月",
    next: "下月",
    today: "今天",
    year: "年",
    month: "月",
    week: "周",
    day: "日",
    list: "日程"
  },
  weekText: "周",
  allDayText: "全天",
  moreLinkText(t) {
    return "另外 " + t + " 个";
  },
  noEventsText: "没有事件显示"
};
const Fs = {
  routine: "例行",
  task: "任务",
  approval: "审批到期",
  event: "日程",
  meeting: "会议"
};
function pS({ snap: t, bridge: e }) {
  const [n, r] = tt.useState({}), [i, l] = tt.useState(""), s = (d) => n[d] ?? "", o = (d, f) => r({ ...n, [d]: f }), a = (d, f, h) => /* @__PURE__ */ _.jsx(
    "input",
    {
      className: "set-sel jc-mw220 jc-ctl-h",
      type: "text",
      inputMode: h === "datetime-local" ? "numeric" : void 0,
      lang: document.documentElement.lang || "zh-CN",
      "aria-label": f,
      placeholder: h === "datetime-local" ? (/* @__PURE__ */ new Date()).toLocaleDateString("en-CA") + (d === "end" ? " 10:00" : " 09:00") : f,
      value: s(d),
      onChange: (m) => o(d, m.target.value)
    }
  ), u = (d) => d.trim().replace(" ", "T"), c = (d, f, h) => d && d.length ? d.map((m) => /* @__PURE__ */ _.jsxs("div", { className: "set-row jc-wrap", children: [
    /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
      /* @__PURE__ */ _.jsx("b", { children: m.label }),
      /* @__PURE__ */ _.jsx("small", { children: m.sub })
    ] }),
    h(m)
  ] }, m.id + m.label)) : /* @__PURE__ */ _.jsx("div", { className: "jc-empty-line", children: f });
  return /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
    t.msg && /* @__PURE__ */ _.jsx("p", { className: "sub", role: "status", children: t.msg }),
    /* @__PURE__ */ _.jsxs("div", { className: "set-row jc-wrap", children: [
      /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
        /* @__PURE__ */ _.jsx("b", { children: "添加一条日程" }),
        /* @__PURE__ */ _.jsx("small", { children: "保存到本机日历；与已有日程撞时间时后端会如实提示冲突" })
      ] }),
      /* @__PURE__ */ _.jsxs("span", { className: "jc-inline-acts", children: [
        a("title", "日程标题"),
        a("start", "开始时间", "datetime-local"),
        a("end", "结束时间（可空）", "datetime-local"),
        a("location", "地点（可空）"),
        /* @__PURE__ */ _.jsx(
          "button",
          {
            className: "chip",
            disabled: !s("title").trim() || !s("start"),
            onClick: () => e.onAct(
              "calCreate",
              s("title"),
              u(s("start")),
              u(s("end")),
              s("location")
            ),
            children: "新建日程"
          }
        )
      ] })
    ] }),
    /* @__PURE__ */ _.jsxs("div", { className: "set-row jc-wrap", children: [
      /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
        /* @__PURE__ */ _.jsx("b", { children: "日程导入导出" }),
        /* @__PURE__ */ _.jsx("small", { children: "导出 .ics 文件；导入 .ics 把外部日程并入本机日历" })
      ] }),
      /* @__PURE__ */ _.jsxs("span", { className: "jc-inline-acts", children: [
        /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("calExport"), children: "导出 .ics" }),
        /* @__PURE__ */ _.jsxs("label", { className: "chip jc-file-chip", children: [
          "导入 .ics",
          /* @__PURE__ */ _.jsx(
            "input",
            {
              type: "file",
              accept: ".ics",
              className: "jc-hidden-input",
              onChange: (d) => {
                e.onImportIcs(d.target.files && d.target.files[0]), d.target.value = "";
              }
            }
          )
        ] }),
        /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("calDue"), children: "查未来 24 小时到期" })
      ] })
    ] }),
    /* @__PURE__ */ _.jsxs("details", { className: "adv-group", children: [
      /* @__PURE__ */ _.jsx("summary", { children: "从 CalDAV 服务同步" }),
      /* @__PURE__ */ _.jsxs("div", { className: "set-row jc-wrap", children: [
        /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
          /* @__PURE__ */ _.jsx("b", { children: "CalDAV 同步" }),
          /* @__PURE__ */ _.jsx("small", { children: "密码只用于本次连接拉取日程，不存储、不回显" })
        ] }),
        /* @__PURE__ */ _.jsxs("span", { className: "jc-inline-acts", children: [
          a("davUrl", "CalDAV 地址"),
          a("davUser", "用户名"),
          /* @__PURE__ */ _.jsx(
            "input",
            {
              className: "set-sel jc-mw200 jc-ctl-h",
              type: "password",
              autoComplete: "off",
              "aria-label": "CalDAV 密码（只用本次）",
              placeholder: "密码（只用本次）",
              value: s("davPw"),
              onChange: (d) => o("davPw", d.target.value)
            }
          ),
          /* @__PURE__ */ _.jsx(
            "button",
            {
              className: "chip",
              disabled: !s("davUrl").trim() || !s("davUser").trim() || !s("davPw"),
              onClick: () => {
                e.onAct("caldavSync", s("davUrl"), s("davUser"), s("davPw")), o("davPw", "");
              },
              children: "同步"
            }
          )
        ] })
      ] })
    ] }),
    /* @__PURE__ */ _.jsx("h3", { className: "jc-sec-h", children: "本机日程" }),
    c(t.calEvents, "暂无日程（后端真列表为空）。", (d) => i === "del:" + d.id ? /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
      /* @__PURE__ */ _.jsx(
        "button",
        {
          className: "chip chip-danger",
          onClick: () => {
            l(""), e.onAct("calDelete", d.id);
          },
          children: "确认删除"
        }
      ),
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => l(""), children: "取消" })
    ] }) : /* @__PURE__ */ _.jsx(
      "button",
      {
        className: "chip chip-danger",
        onClick: () => l("del:" + d.id),
        children: "删除"
      }
    )),
    !!(t.due && t.due.length) && /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
      /* @__PURE__ */ _.jsx("h3", { className: "jc-sec-h", children: "未来 24 小时到期" }),
      c(t.due, "", () => null)
    ] }),
    /* @__PURE__ */ _.jsx("h3", { className: "jc-sec-h", children: "会议" }),
    /* @__PURE__ */ _.jsxs("p", { className: "sub", children: [
      "会议从本机日历识别（含 Meet/Teams/Zoom 链接）；员工不进会， 会后整理依据你提交的记录，不伪造参会。",
      t.platforms ? " 平台限制：" + t.platforms : ""
    ] }),
    /* @__PURE__ */ _.jsx("div", { className: "set-row jc-wrap", children: /* @__PURE__ */ _.jsxs("span", { className: "jc-inline-acts", children: [
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("meetUpcoming"), children: "查即将开始的会议" }),
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("meetGoogle"), children: "查 Google 日历会议" }),
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("meetPlatforms"), children: "看平台限制" })
    ] }) }),
    c(t.meetings, "暂无会议（后端真列表为空）。", (d) => /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("meetDetail", d.id), children: "详情" }),
      /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => e.onAct("meetWrapGet", d.id), children: "看会后整理" }),
      /* @__PURE__ */ _.jsx(
        "button",
        {
          className: "chip",
          onClick: () => o("wrapFor", d.id),
          children: "写会后整理"
        }
      )
    ] })),
    !!(t.upcoming && t.upcoming.length) && /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
      /* @__PURE__ */ _.jsx("h3", { className: "jc-sec-h", children: "即将开始" }),
      c(t.upcoming, "", () => null)
    ] }),
    t.googleNote && /* @__PURE__ */ _.jsx("p", { className: "sub", role: "status", children: t.googleNote }),
    !!(t.google && t.google.length) && /* @__PURE__ */ _.jsxs(_.Fragment, { children: [
      /* @__PURE__ */ _.jsx("h3", { className: "jc-sec-h", children: "Google 日历会议" }),
      c(t.google, "", () => null)
    ] }),
    s("wrapFor") && /* @__PURE__ */ _.jsxs("div", { className: "set-row jc-wrap", children: [
      /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
        /* @__PURE__ */ _.jsx("b", { children: "会后整理" }),
        /* @__PURE__ */ _.jsx("small", { children: "决策每行一条；跟进每行「标题」或「标题|负责人」，会建成真实小队任务" })
      ] }),
      /* @__PURE__ */ _.jsxs("span", { className: "jc-inline-acts", children: [
        /* @__PURE__ */ _.jsx(
          "textarea",
          {
            className: "set-sel jc-mw300 jc-ctl-h",
            "aria-label": "决策，每行一条",
            placeholder: "决策，每行一条",
            value: s("decisions"),
            onChange: (d) => o("decisions", d.target.value)
          }
        ),
        /* @__PURE__ */ _.jsx(
          "textarea",
          {
            className: "set-sel jc-mw300 jc-ctl-h",
            "aria-label": "跟进任务，每行一条",
            placeholder: "跟进，每行一条",
            value: s("followUps"),
            onChange: (d) => o("followUps", d.target.value)
          }
        ),
        a("wrapNotes", "备注（可空）"),
        /* @__PURE__ */ _.jsx(
          "button",
          {
            className: "chip",
            onClick: () => e.onAct(
              "meetWrapSave",
              s("wrapFor"),
              s("decisions"),
              s("followUps"),
              s("wrapNotes")
            ),
            children: "保存整理"
          }
        ),
        /* @__PURE__ */ _.jsx("button", { className: "chip", onClick: () => o("wrapFor", ""), children: "取消" })
      ] })
    ] }),
    t.detail && /* @__PURE__ */ _.jsx("pre", { className: "sub jc-pre-scroll", children: t.detail })
  ] });
}
function gS({ snap: t, bridge: e }) {
  const [n, r] = tt.useState(null), i = /* @__PURE__ */ new Date(), l = (c) => String(c).padStart(2, "0"), s = i.getFullYear() + "-" + l(i.getMonth() + 1) + "-" + l(i.getDate()), [o, a] = tt.useState(s), u = t.events.filter((c) => c.start.slice(0, 10) === o);
  return /* @__PURE__ */ _.jsxs("div", { className: "card jc-cal", children: [
    /* @__PURE__ */ _.jsx("p", { className: "sub", children: t.live ? "点日期看当天日程，下面可新建。" : "还没连接后端：只显示本机例行与任务，不显示假日程。" }),
    t.err ? /* @__PURE__ */ _.jsx("p", { className: "sub", role: "alert", children: t.err }) : null,
    /* @__PURE__ */ _.jsx("div", { onClick: (c) => {
      const d = c.target;
      if (d.closest(".fc-event")) return;
      const f = d.closest("[data-date]"), h = f ? f.getAttribute("data-date") : null;
      h && (a(h.slice(0, 10)), r(null));
    }, children: /* @__PURE__ */ _.jsx(
      Wp,
      {
        plugins: [XA, fS],
        initialView: "dayGridMonth",
        locale: hS,
        headerToolbar: {
          left: "prev,next today",
          center: "title",
          right: "dayGridMonth,listWeek"
        },
        buttonText: { today: "今天", month: "月", week: "列表" },
        noEventsText: "这段时间没有例行、任务、审批到期、日程或会议",
        height: "auto",
        dayMaxEvents: 3,
        events: t.events.map((c) => ({
          id: c.id,
          start: c.start,
          title: Fs[c.kind] + " · " + c.title,
          classNames: ["jc-cal-" + c.kind]
        })),
        eventClick: (c) => {
          const d = t.events.find((f) => f.id === c.event.id);
          d && (r(d), a(d.start.slice(0, 10)));
        }
      }
    ) }),
    /* @__PURE__ */ _.jsxs("h3", { className: "jc-sec-h", children: [
      o,
      " 当天日程",
      o === s ? "（今天）" : ""
    ] }),
    u.length ? u.map((c) => /* @__PURE__ */ _.jsx("div", { className: "set-row jc-wrap", children: /* @__PURE__ */ _.jsxs("div", { className: "tx", children: [
      /* @__PURE__ */ _.jsxs("b", { children: [
        Fs[c.kind],
        " · ",
        c.title
      ] }),
      /* @__PURE__ */ _.jsx("small", { children: c.start.replace("T", " ").slice(0, 16) })
    ] }) }, c.id)) : /* @__PURE__ */ _.jsx("div", { className: "jc-empty-line", children: "这一天没有日程。点下面新建日程，它会标到月历格里。" }),
    n ? /* @__PURE__ */ _.jsxs("div", { className: "jc-detail-rows", role: "status", children: [
      /* @__PURE__ */ _.jsxs("div", { className: "jc-detail-row", children: [
        /* @__PURE__ */ _.jsx("span", { children: Fs[n.kind] }),
        /* @__PURE__ */ _.jsx("b", { children: n.title })
      ] }),
      /* @__PURE__ */ _.jsxs("div", { className: "jc-detail-row", children: [
        /* @__PURE__ */ _.jsx("span", { children: "时间" }),
        /* @__PURE__ */ _.jsx("b", { children: n.start.replace("T", " ").slice(0, 16) })
      ] }),
      /* @__PURE__ */ _.jsx(
        "button",
        {
          type: "button",
          className: "chip",
          onClick: () => r(null),
          children: "收起"
        }
      )
    ] }) : null,
    e && /* @__PURE__ */ _.jsx(pS, { snap: t, bridge: e })
  ] });
}
const Ls = /* @__PURE__ */ new Map();
function mS(t, e, n) {
  const r = document.getElementById(t);
  if (!r) return !1;
  let i = Ls.get(t);
  if (i && !r.firstChild) {
    try {
      i.unmount();
    } catch {
    }
    Ls.delete(t), i = void 0;
  }
  if (!i || i._jcEl !== r) {
    if (i)
      try {
        i.unmount();
      } catch {
      }
    i = Th(r), i._jcEl = r, Ls.set(t, i);
  }
  return i.render(/* @__PURE__ */ _.jsx(gS, { snap: e, bridge: n })), !0;
}
export {
  mS as renderCalendarIsland
};
