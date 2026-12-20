function qh(t) {
  return t && t.__esModule && Object.prototype.hasOwnProperty.call(t, "default") ? t.default : t;
}
var hd = { exports: {} }, Nl = {}, gd = { exports: {} }, M = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Yr = Symbol.for("react.element"), Kh = Symbol.for("react.portal"), Xh = Symbol.for("react.fragment"), Jh = Symbol.for("react.strict_mode"), eg = Symbol.for("react.profiler"), tg = Symbol.for("react.provider"), ng = Symbol.for("react.context"), rg = Symbol.for("react.forward_ref"), ig = Symbol.for("react.suspense"), lg = Symbol.for("react.memo"), sg = Symbol.for("react.lazy"), lu = Symbol.iterator;
function og(t) {
  return t === null || typeof t != "object" ? null : (t = lu && t[lu] || t["@@iterator"], typeof t == "function" ? t : null);
}
var md = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, vd = Object.assign, yd = {};
function qn(t, e, n) {
  this.props = t, this.context = e, this.refs = yd, this.updater = n || md;
}
qn.prototype.isReactComponent = {};
qn.prototype.setState = function(t, e) {
  if (typeof t != "object" && typeof t != "function" && t != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, t, e, "setState");
};
qn.prototype.forceUpdate = function(t) {
  this.updater.enqueueForceUpdate(this, t, "forceUpdate");
};
function Ed() {
}
Ed.prototype = qn.prototype;
function Go(t, e, n) {
  this.props = t, this.context = e, this.refs = yd, this.updater = n || md;
}
var Yo = Go.prototype = new Ed();
Yo.constructor = Go;
vd(Yo, qn.prototype);
Yo.isPureReactComponent = !0;
var su = Array.isArray, wd = Object.prototype.hasOwnProperty, Zo = { current: null }, Sd = { key: !0, ref: !0, __self: !0, __source: !0 };
function Ad(t, e, n) {
  var r, i = {}, l = null, s = null;
  if (e != null) for (r in e.ref !== void 0 && (s = e.ref), e.key !== void 0 && (l = "" + e.key), e) wd.call(e, r) && !Sd.hasOwnProperty(r) && (i[r] = e[r]);
  var o = arguments.length - 2;
  if (o === 1) i.children = n;
  else if (1 < o) {
    for (var a = Array(o), u = 0; u < o; u++) a[u] = arguments[u + 2];
    i.children = a;
  }
  if (t && t.defaultProps) for (r in o = t.defaultProps, o) i[r] === void 0 && (i[r] = o[r]);
  return { $$typeof: Yr, type: t, key: l, ref: s, props: i, _owner: Zo.current };
}
function ag(t, e) {
  return { $$typeof: Yr, type: t.type, key: e, ref: t.ref, props: t.props, _owner: t._owner };
}
function qo(t) {
  return typeof t == "object" && t !== null && t.$$typeof === Yr;
}
function ug(t) {
  var e = { "=": "=0", ":": "=2" };
  return "$" + t.replace(/[=:]/g, function(n) {
    return e[n];
  });
}
var ou = /\/+/g;
function es(t, e) {
  return typeof t == "object" && t !== null && t.key != null ? ug("" + t.key) : e.toString(36);
}
function Ii(t, e, n, r, i) {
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
        case Yr:
        case Kh:
          s = !0;
      }
  }
  if (s) return s = t, i = i(s), t = r === "" ? "." + es(s, 0) : r, su(i) ? (n = "", t != null && (n = t.replace(ou, "$&/") + "/"), Ii(i, e, n, "", function(u) {
    return u;
  })) : i != null && (qo(i) && (i = ag(i, n + (!i.key || s && s.key === i.key ? "" : ("" + i.key).replace(ou, "$&/") + "/") + t)), e.push(i)), 1;
  if (s = 0, r = r === "" ? "." : r + ":", su(t)) for (var o = 0; o < t.length; o++) {
    l = t[o];
    var a = r + es(l, o);
    s += Ii(l, e, n, a, i);
  }
  else if (a = og(t), typeof a == "function") for (t = a.call(t), o = 0; !(l = t.next()).done; ) l = l.value, a = r + es(l, o++), s += Ii(l, e, n, a, i);
  else if (l === "object") throw e = String(t), Error("Objects are not valid as a React child (found: " + (e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e) + "). If you meant to render a collection of children, use an array instead.");
  return s;
}
function si(t, e, n) {
  if (t == null) return t;
  var r = [], i = 0;
  return Ii(t, r, "", "", function(l) {
    return e.call(n, l, i++);
  }), r;
}
function cg(t) {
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
var me = { current: null }, Mi = { transition: null }, dg = { ReactCurrentDispatcher: me, ReactCurrentBatchConfig: Mi, ReactCurrentOwner: Zo };
function _d() {
  throw Error("act(...) is not supported in production builds of React.");
}
M.Children = { map: si, forEach: function(t, e, n) {
  si(t, function() {
    e.apply(this, arguments);
  }, n);
}, count: function(t) {
  var e = 0;
  return si(t, function() {
    e++;
  }), e;
}, toArray: function(t) {
  return si(t, function(e) {
    return e;
  }) || [];
}, only: function(t) {
  if (!qo(t)) throw Error("React.Children.only expected to receive a single React element child.");
  return t;
} };
M.Component = qn;
M.Fragment = Xh;
M.Profiler = eg;
M.PureComponent = Go;
M.StrictMode = Jh;
M.Suspense = ig;
M.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = dg;
M.act = _d;
M.cloneElement = function(t, e, n) {
  if (t == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + t + ".");
  var r = vd({}, t.props), i = t.key, l = t.ref, s = t._owner;
  if (e != null) {
    if (e.ref !== void 0 && (l = e.ref, s = Zo.current), e.key !== void 0 && (i = "" + e.key), t.type && t.type.defaultProps) var o = t.type.defaultProps;
    for (a in e) wd.call(e, a) && !Sd.hasOwnProperty(a) && (r[a] = e[a] === void 0 && o !== void 0 ? o[a] : e[a]);
  }
  var a = arguments.length - 2;
  if (a === 1) r.children = n;
  else if (1 < a) {
    o = Array(a);
    for (var u = 0; u < a; u++) o[u] = arguments[u + 2];
    r.children = o;
  }
  return { $$typeof: Yr, type: t.type, key: i, ref: l, props: r, _owner: s };
};
M.createContext = function(t) {
  return t = { $$typeof: ng, _currentValue: t, _currentValue2: t, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, t.Provider = { $$typeof: tg, _context: t }, t.Consumer = t;
};
M.createElement = Ad;
M.createFactory = function(t) {
  var e = Ad.bind(null, t);
  return e.type = t, e;
};
M.createRef = function() {
  return { current: null };
};
M.forwardRef = function(t) {
  return { $$typeof: rg, render: t };
};
M.isValidElement = qo;
M.lazy = function(t) {
  return { $$typeof: sg, _payload: { _status: -1, _result: t }, _init: cg };
};
M.memo = function(t, e) {
  return { $$typeof: lg, type: t, compare: e === void 0 ? null : e };
};
M.startTransition = function(t) {
  var e = Mi.transition;
  Mi.transition = {};
  try {
    t();
  } finally {
    Mi.transition = e;
  }
};
M.unstable_act = _d;
M.useCallback = function(t, e) {
  return me.current.useCallback(t, e);
};
M.useContext = function(t) {
  return me.current.useContext(t);
};
M.useDebugValue = function() {
};
M.useDeferredValue = function(t) {
  return me.current.useDeferredValue(t);
};
M.useEffect = function(t, e) {
  return me.current.useEffect(t, e);
};
M.useId = function() {
  return me.current.useId();
};
M.useImperativeHandle = function(t, e, n) {
  return me.current.useImperativeHandle(t, e, n);
};
M.useInsertionEffect = function(t, e) {
  return me.current.useInsertionEffect(t, e);
};
M.useLayoutEffect = function(t, e) {
  return me.current.useLayoutEffect(t, e);
};
M.useMemo = function(t, e) {
  return me.current.useMemo(t, e);
};
M.useReducer = function(t, e, n) {
  return me.current.useReducer(t, e, n);
};
M.useRef = function(t) {
  return me.current.useRef(t);
};
M.useState = function(t) {
  return me.current.useState(t);
};
M.useSyncExternalStore = function(t, e, n) {
  return me.current.useSyncExternalStore(t, e, n);
};
M.useTransition = function() {
  return me.current.useTransition();
};
M.version = "18.3.1";
gd.exports = M;
var Fn = gd.exports;
const Us = /* @__PURE__ */ qh(Fn);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var fg = Fn, pg = Symbol.for("react.element"), hg = Symbol.for("react.fragment"), gg = Object.prototype.hasOwnProperty, mg = fg.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, vg = { key: !0, ref: !0, __self: !0, __source: !0 };
function Cd(t, e, n) {
  var r, i = {}, l = null, s = null;
  n !== void 0 && (l = "" + n), e.key !== void 0 && (l = "" + e.key), e.ref !== void 0 && (s = e.ref);
  for (r in e) gg.call(e, r) && !vg.hasOwnProperty(r) && (i[r] = e[r]);
  if (t && t.defaultProps) for (r in e = t.defaultProps, e) i[r] === void 0 && (i[r] = e[r]);
  return { $$typeof: pg, type: t, key: l, ref: s, props: i, _owner: mg.current };
}
Nl.Fragment = hg;
Nl.jsx = Cd;
Nl.jsxs = Cd;
hd.exports = Nl;
var vn = hd.exports, kd = { exports: {} }, be = {}, Dd = { exports: {} }, Rd = {};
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
  function e(b, N) {
    var I = b.length;
    b.push(N);
    e: for (; 0 < I; ) {
      var K = I - 1 >>> 1, re = b[K];
      if (0 < i(re, N)) b[K] = N, b[I] = re, I = K;
      else break e;
    }
  }
  function n(b) {
    return b.length === 0 ? null : b[0];
  }
  function r(b) {
    if (b.length === 0) return null;
    var N = b[0], I = b.pop();
    if (I !== N) {
      b[0] = I;
      e: for (var K = 0, re = b.length, ii = re >>> 1; K < ii; ) {
        var Vt = 2 * (K + 1) - 1, Jl = b[Vt], Wt = Vt + 1, li = b[Wt];
        if (0 > i(Jl, I)) Wt < re && 0 > i(li, Jl) ? (b[K] = li, b[Wt] = I, K = Wt) : (b[K] = Jl, b[Vt] = I, K = Vt);
        else if (Wt < re && 0 > i(li, I)) b[K] = li, b[Wt] = I, K = Wt;
        else break e;
      }
    }
    return N;
  }
  function i(b, N) {
    var I = b.sortIndex - N.sortIndex;
    return I !== 0 ? I : b.id - N.id;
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
  var a = [], u = [], c = 1, p = null, d = 3, f = !1, v = !1, E = !1, A = typeof setTimeout == "function" ? setTimeout : null, h = typeof clearTimeout == "function" ? clearTimeout : null, g = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function m(b) {
    for (var N = n(u); N !== null; ) {
      if (N.callback === null) r(u);
      else if (N.startTime <= b) r(u), N.sortIndex = N.expirationTime, e(a, N);
      else break;
      N = n(u);
    }
  }
  function S(b) {
    if (E = !1, m(b), !v) if (n(a) !== null) v = !0, Kl(k);
    else {
      var N = n(u);
      N !== null && Xl(S, N.startTime - b);
    }
  }
  function k(b, N) {
    v = !1, E && (E = !1, h(C), C = -1), f = !0;
    var I = d;
    try {
      for (m(N), p = n(a); p !== null && (!(p.expirationTime > N) || b && !Le()); ) {
        var K = p.callback;
        if (typeof K == "function") {
          p.callback = null, d = p.priorityLevel;
          var re = K(p.expirationTime <= N);
          N = t.unstable_now(), typeof re == "function" ? p.callback = re : p === n(a) && r(a), m(N);
        } else r(a);
        p = n(a);
      }
      if (p !== null) var ii = !0;
      else {
        var Vt = n(u);
        Vt !== null && Xl(S, Vt.startTime - N), ii = !1;
      }
      return ii;
    } finally {
      p = null, d = I, f = !1;
    }
  }
  var D = !1, R = null, C = -1, L = 5, O = -1;
  function Le() {
    return !(t.unstable_now() - O < L);
  }
  function Jn() {
    if (R !== null) {
      var b = t.unstable_now();
      O = b;
      var N = !0;
      try {
        N = R(!0, b);
      } finally {
        N ? er() : (D = !1, R = null);
      }
    } else D = !1;
  }
  var er;
  if (typeof g == "function") er = function() {
    g(Jn);
  };
  else if (typeof MessageChannel < "u") {
    var iu = new MessageChannel(), Zh = iu.port2;
    iu.port1.onmessage = Jn, er = function() {
      Zh.postMessage(null);
    };
  } else er = function() {
    A(Jn, 0);
  };
  function Kl(b) {
    R = b, D || (D = !0, er());
  }
  function Xl(b, N) {
    C = A(function() {
      b(t.unstable_now());
    }, N);
  }
  t.unstable_IdlePriority = 5, t.unstable_ImmediatePriority = 1, t.unstable_LowPriority = 4, t.unstable_NormalPriority = 3, t.unstable_Profiling = null, t.unstable_UserBlockingPriority = 2, t.unstable_cancelCallback = function(b) {
    b.callback = null;
  }, t.unstable_continueExecution = function() {
    v || f || (v = !0, Kl(k));
  }, t.unstable_forceFrameRate = function(b) {
    0 > b || 125 < b ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : L = 0 < b ? Math.floor(1e3 / b) : 5;
  }, t.unstable_getCurrentPriorityLevel = function() {
    return d;
  }, t.unstable_getFirstCallbackNode = function() {
    return n(a);
  }, t.unstable_next = function(b) {
    switch (d) {
      case 1:
      case 2:
      case 3:
        var N = 3;
        break;
      default:
        N = d;
    }
    var I = d;
    d = N;
    try {
      return b();
    } finally {
      d = I;
    }
  }, t.unstable_pauseExecution = function() {
  }, t.unstable_requestPaint = function() {
  }, t.unstable_runWithPriority = function(b, N) {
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
    var I = d;
    d = b;
    try {
      return N();
    } finally {
      d = I;
    }
  }, t.unstable_scheduleCallback = function(b, N, I) {
    var K = t.unstable_now();
    switch (typeof I == "object" && I !== null ? (I = I.delay, I = typeof I == "number" && 0 < I ? K + I : K) : I = K, b) {
      case 1:
        var re = -1;
        break;
      case 2:
        re = 250;
        break;
      case 5:
        re = 1073741823;
        break;
      case 4:
        re = 1e4;
        break;
      default:
        re = 5e3;
    }
    return re = I + re, b = { id: c++, callback: N, priorityLevel: b, startTime: I, expirationTime: re, sortIndex: -1 }, I > K ? (b.sortIndex = I, e(u, b), n(a) === null && b === n(u) && (E ? (h(C), C = -1) : E = !0, Xl(S, I - K))) : (b.sortIndex = re, e(a, b), v || f || (v = !0, Kl(k))), b;
  }, t.unstable_shouldYield = Le, t.unstable_wrapCallback = function(b) {
    var N = d;
    return function() {
      var I = d;
      d = N;
      try {
        return b.apply(this, arguments);
      } finally {
        d = I;
      }
    };
  };
})(Rd);
Dd.exports = Rd;
var yg = Dd.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Eg = Fn, Te = yg;
function _(t) {
  for (var e = "https://reactjs.org/docs/error-decoder.html?invariant=" + t, n = 1; n < arguments.length; n++) e += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + t + "; visit " + e + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var Td = /* @__PURE__ */ new Set(), Dr = {};
function cn(t, e) {
  Un(t, e), Un(t + "Capture", e);
}
function Un(t, e) {
  for (Dr[t] = e, t = 0; t < e.length; t++) Td.add(e[t]);
}
var st = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), js = Object.prototype.hasOwnProperty, wg = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, au = {}, uu = {};
function Sg(t) {
  return js.call(uu, t) ? !0 : js.call(au, t) ? !1 : wg.test(t) ? uu[t] = !0 : (au[t] = !0, !1);
}
function Ag(t, e, n, r) {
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
function _g(t, e, n, r) {
  if (e === null || typeof e > "u" || Ag(t, e, n, r)) return !0;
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
function ve(t, e, n, r, i, l, s) {
  this.acceptsBooleans = e === 2 || e === 3 || e === 4, this.attributeName = r, this.attributeNamespace = i, this.mustUseProperty = n, this.propertyName = t, this.type = e, this.sanitizeURL = l, this.removeEmptyString = s;
}
var ue = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(t) {
  ue[t] = new ve(t, 0, !1, t, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(t) {
  var e = t[0];
  ue[e] = new ve(e, 1, !1, t[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(t) {
  ue[t] = new ve(t, 2, !1, t.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(t) {
  ue[t] = new ve(t, 2, !1, t, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(t) {
  ue[t] = new ve(t, 3, !1, t.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(t) {
  ue[t] = new ve(t, 3, !0, t, null, !1, !1);
});
["capture", "download"].forEach(function(t) {
  ue[t] = new ve(t, 4, !1, t, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(t) {
  ue[t] = new ve(t, 6, !1, t, null, !1, !1);
});
["rowSpan", "start"].forEach(function(t) {
  ue[t] = new ve(t, 5, !1, t.toLowerCase(), null, !1, !1);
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
  ue[e] = new ve(e, 1, !1, t, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(t) {
  var e = t.replace(Ko, Xo);
  ue[e] = new ve(e, 1, !1, t, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(t) {
  var e = t.replace(Ko, Xo);
  ue[e] = new ve(e, 1, !1, t, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(t) {
  ue[t] = new ve(t, 1, !1, t.toLowerCase(), null, !1, !1);
});
ue.xlinkHref = new ve("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(t) {
  ue[t] = new ve(t, 1, !1, t.toLowerCase(), null, !0, !0);
});
function Jo(t, e, n, r) {
  var i = ue.hasOwnProperty(e) ? ue[e] : null;
  (i !== null ? i.type !== 0 : r || !(2 < e.length) || e[0] !== "o" && e[0] !== "O" || e[1] !== "n" && e[1] !== "N") && (_g(e, n, i, r) && (n = null), r || i === null ? Sg(e) && (n === null ? t.removeAttribute(e) : t.setAttribute(e, "" + n)) : i.mustUseProperty ? t[i.propertyName] = n === null ? i.type === 3 ? !1 : "" : n : (e = i.attributeName, r = i.attributeNamespace, n === null ? t.removeAttribute(e) : (i = i.type, n = i === 3 || i === 4 && n === !0 ? "" : "" + n, r ? t.setAttributeNS(r, e, n) : t.setAttribute(e, n))));
}
var ft = Eg.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, oi = Symbol.for("react.element"), En = Symbol.for("react.portal"), wn = Symbol.for("react.fragment"), ea = Symbol.for("react.strict_mode"), Vs = Symbol.for("react.profiler"), bd = Symbol.for("react.provider"), xd = Symbol.for("react.context"), ta = Symbol.for("react.forward_ref"), Ws = Symbol.for("react.suspense"), $s = Symbol.for("react.suspense_list"), na = Symbol.for("react.memo"), ht = Symbol.for("react.lazy"), Nd = Symbol.for("react.offscreen"), cu = Symbol.iterator;
function tr(t) {
  return t === null || typeof t != "object" ? null : (t = cu && t[cu] || t["@@iterator"], typeof t == "function" ? t : null);
}
var Z = Object.assign, ts;
function ur(t) {
  if (ts === void 0) try {
    throw Error();
  } catch (n) {
    var e = n.stack.trim().match(/\n( *(at )?)/);
    ts = e && e[1] || "";
  }
  return `
` + ts + t;
}
var ns = !1;
function rs(t, e) {
  if (!t || ns) return "";
  ns = !0;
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
    ns = !1, Error.prepareStackTrace = n;
  }
  return (t = t ? t.displayName || t.name : "") ? ur(t) : "";
}
function Cg(t) {
  switch (t.tag) {
    case 5:
      return ur(t.type);
    case 16:
      return ur("Lazy");
    case 13:
      return ur("Suspense");
    case 19:
      return ur("SuspenseList");
    case 0:
    case 2:
    case 15:
      return t = rs(t.type, !1), t;
    case 11:
      return t = rs(t.type.render, !1), t;
    case 1:
      return t = rs(t.type, !0), t;
    default:
      return "";
  }
}
function Qs(t) {
  if (t == null) return null;
  if (typeof t == "function") return t.displayName || t.name || null;
  if (typeof t == "string") return t;
  switch (t) {
    case wn:
      return "Fragment";
    case En:
      return "Portal";
    case Vs:
      return "Profiler";
    case ea:
      return "StrictMode";
    case Ws:
      return "Suspense";
    case $s:
      return "SuspenseList";
  }
  if (typeof t == "object") switch (t.$$typeof) {
    case xd:
      return (t.displayName || "Context") + ".Consumer";
    case bd:
      return (t._context.displayName || "Context") + ".Provider";
    case ta:
      var e = t.render;
      return t = t.displayName, t || (t = e.displayName || e.name || "", t = t !== "" ? "ForwardRef(" + t + ")" : "ForwardRef"), t;
    case na:
      return e = t.displayName || null, e !== null ? e : Qs(t.type) || "Memo";
    case ht:
      e = t._payload, t = t._init;
      try {
        return Qs(t(e));
      } catch {
      }
  }
  return null;
}
function kg(t) {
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
      return Qs(e);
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
function Mt(t) {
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
function Id(t) {
  var e = t.type;
  return (t = t.nodeName) && t.toLowerCase() === "input" && (e === "checkbox" || e === "radio");
}
function Dg(t) {
  var e = Id(t) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(t.constructor.prototype, e), r = "" + t[e];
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
function ai(t) {
  t._valueTracker || (t._valueTracker = Dg(t));
}
function Md(t) {
  if (!t) return !1;
  var e = t._valueTracker;
  if (!e) return !0;
  var n = e.getValue(), r = "";
  return t && (r = Id(t) ? t.checked ? "true" : "false" : t.value), t = r, t !== n ? (e.setValue(t), !0) : !1;
}
function Yi(t) {
  if (t = t || (typeof document < "u" ? document : void 0), typeof t > "u") return null;
  try {
    return t.activeElement || t.body;
  } catch {
    return t.body;
  }
}
function Gs(t, e) {
  var n = e.checked;
  return Z({}, e, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? t._wrapperState.initialChecked });
}
function du(t, e) {
  var n = e.defaultValue == null ? "" : e.defaultValue, r = e.checked != null ? e.checked : e.defaultChecked;
  n = Mt(e.value != null ? e.value : n), t._wrapperState = { initialChecked: r, initialValue: n, controlled: e.type === "checkbox" || e.type === "radio" ? e.checked != null : e.value != null };
}
function Od(t, e) {
  e = e.checked, e != null && Jo(t, "checked", e, !1);
}
function Ys(t, e) {
  Od(t, e);
  var n = Mt(e.value), r = e.type;
  if (n != null) r === "number" ? (n === 0 && t.value === "" || t.value != n) && (t.value = "" + n) : t.value !== "" + n && (t.value = "" + n);
  else if (r === "submit" || r === "reset") {
    t.removeAttribute("value");
    return;
  }
  e.hasOwnProperty("value") ? Zs(t, e.type, n) : e.hasOwnProperty("defaultValue") && Zs(t, e.type, Mt(e.defaultValue)), e.checked == null && e.defaultChecked != null && (t.defaultChecked = !!e.defaultChecked);
}
function fu(t, e, n) {
  if (e.hasOwnProperty("value") || e.hasOwnProperty("defaultValue")) {
    var r = e.type;
    if (!(r !== "submit" && r !== "reset" || e.value !== void 0 && e.value !== null)) return;
    e = "" + t._wrapperState.initialValue, n || e === t.value || (t.value = e), t.defaultValue = e;
  }
  n = t.name, n !== "" && (t.name = ""), t.defaultChecked = !!t._wrapperState.initialChecked, n !== "" && (t.name = n);
}
function Zs(t, e, n) {
  (e !== "number" || Yi(t.ownerDocument) !== t) && (n == null ? t.defaultValue = "" + t._wrapperState.initialValue : t.defaultValue !== "" + n && (t.defaultValue = "" + n));
}
var cr = Array.isArray;
function Nn(t, e, n, r) {
  if (t = t.options, e) {
    e = {};
    for (var i = 0; i < n.length; i++) e["$" + n[i]] = !0;
    for (n = 0; n < t.length; n++) i = e.hasOwnProperty("$" + t[n].value), t[n].selected !== i && (t[n].selected = i), i && r && (t[n].defaultSelected = !0);
  } else {
    for (n = "" + Mt(n), e = null, i = 0; i < t.length; i++) {
      if (t[i].value === n) {
        t[i].selected = !0, r && (t[i].defaultSelected = !0);
        return;
      }
      e !== null || t[i].disabled || (e = t[i]);
    }
    e !== null && (e.selected = !0);
  }
}
function qs(t, e) {
  if (e.dangerouslySetInnerHTML != null) throw Error(_(91));
  return Z({}, e, { value: void 0, defaultValue: void 0, children: "" + t._wrapperState.initialValue });
}
function pu(t, e) {
  var n = e.value;
  if (n == null) {
    if (n = e.children, e = e.defaultValue, n != null) {
      if (e != null) throw Error(_(92));
      if (cr(n)) {
        if (1 < n.length) throw Error(_(93));
        n = n[0];
      }
      e = n;
    }
    e == null && (e = ""), n = e;
  }
  t._wrapperState = { initialValue: Mt(n) };
}
function Pd(t, e) {
  var n = Mt(e.value), r = Mt(e.defaultValue);
  n != null && (n = "" + n, n !== t.value && (t.value = n), e.defaultValue == null && t.defaultValue !== n && (t.defaultValue = n)), r != null && (t.defaultValue = "" + r);
}
function hu(t) {
  var e = t.textContent;
  e === t._wrapperState.initialValue && e !== "" && e !== null && (t.value = e);
}
function zd(t) {
  switch (t) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function Ks(t, e) {
  return t == null || t === "http://www.w3.org/1999/xhtml" ? zd(e) : t === "http://www.w3.org/2000/svg" && e === "foreignObject" ? "http://www.w3.org/1999/xhtml" : t;
}
var ui, Hd = function(t) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(e, n, r, i) {
    MSApp.execUnsafeLocalFunction(function() {
      return t(e, n, r, i);
    });
  } : t;
}(function(t, e) {
  if (t.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in t) t.innerHTML = e;
  else {
    for (ui = ui || document.createElement("div"), ui.innerHTML = "<svg>" + e.valueOf().toString() + "</svg>", e = ui.firstChild; t.firstChild; ) t.removeChild(t.firstChild);
    for (; e.firstChild; ) t.appendChild(e.firstChild);
  }
});
function Rr(t, e) {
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
}, Rg = ["Webkit", "ms", "Moz", "O"];
Object.keys(pr).forEach(function(t) {
  Rg.forEach(function(e) {
    e = e + t.charAt(0).toUpperCase() + t.substring(1), pr[e] = pr[t];
  });
});
function Bd(t, e, n) {
  return e == null || typeof e == "boolean" || e === "" ? "" : n || typeof e != "number" || e === 0 || pr.hasOwnProperty(t) && pr[t] ? ("" + e).trim() : e + "px";
}
function Ld(t, e) {
  t = t.style;
  for (var n in e) if (e.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, i = Bd(n, e[n], r);
    n === "float" && (n = "cssFloat"), r ? t.setProperty(n, i) : t[n] = i;
  }
}
var Tg = Z({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function Xs(t, e) {
  if (e) {
    if (Tg[t] && (e.children != null || e.dangerouslySetInnerHTML != null)) throw Error(_(137, t));
    if (e.dangerouslySetInnerHTML != null) {
      if (e.children != null) throw Error(_(60));
      if (typeof e.dangerouslySetInnerHTML != "object" || !("__html" in e.dangerouslySetInnerHTML)) throw Error(_(61));
    }
    if (e.style != null && typeof e.style != "object") throw Error(_(62));
  }
}
function Js(t, e) {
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
var eo = null;
function ra(t) {
  return t = t.target || t.srcElement || window, t.correspondingUseElement && (t = t.correspondingUseElement), t.nodeType === 3 ? t.parentNode : t;
}
var to = null, In = null, Mn = null;
function gu(t) {
  if (t = Kr(t)) {
    if (typeof to != "function") throw Error(_(280));
    var e = t.stateNode;
    e && (e = zl(e), to(t.stateNode, t.type, e));
  }
}
function Fd(t) {
  In ? Mn ? Mn.push(t) : Mn = [t] : In = t;
}
function Ud() {
  if (In) {
    var t = In, e = Mn;
    if (Mn = In = null, gu(t), e) for (t = 0; t < e.length; t++) gu(e[t]);
  }
}
function jd(t, e) {
  return t(e);
}
function Vd() {
}
var is = !1;
function Wd(t, e, n) {
  if (is) return t(e, n);
  is = !0;
  try {
    return jd(t, e, n);
  } finally {
    is = !1, (In !== null || Mn !== null) && (Vd(), Ud());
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
  if (n && typeof n != "function") throw Error(_(231, e, typeof n));
  return n;
}
var no = !1;
if (st) try {
  var nr = {};
  Object.defineProperty(nr, "passive", { get: function() {
    no = !0;
  } }), window.addEventListener("test", nr, nr), window.removeEventListener("test", nr, nr);
} catch {
  no = !1;
}
function bg(t, e, n, r, i, l, s, o, a) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    e.apply(n, u);
  } catch (c) {
    this.onError(c);
  }
}
var hr = !1, Zi = null, qi = !1, ro = null, xg = { onError: function(t) {
  hr = !0, Zi = t;
} };
function Ng(t, e, n, r, i, l, s, o, a) {
  hr = !1, Zi = null, bg.apply(xg, arguments);
}
function Ig(t, e, n, r, i, l, s, o, a) {
  if (Ng.apply(this, arguments), hr) {
    if (hr) {
      var u = Zi;
      hr = !1, Zi = null;
    } else throw Error(_(198));
    qi || (qi = !0, ro = u);
  }
}
function dn(t) {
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
function $d(t) {
  if (t.tag === 13) {
    var e = t.memoizedState;
    if (e === null && (t = t.alternate, t !== null && (e = t.memoizedState)), e !== null) return e.dehydrated;
  }
  return null;
}
function mu(t) {
  if (dn(t) !== t) throw Error(_(188));
}
function Mg(t) {
  var e = t.alternate;
  if (!e) {
    if (e = dn(t), e === null) throw Error(_(188));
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
      throw Error(_(188));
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
        if (!s) throw Error(_(189));
      }
    }
    if (n.alternate !== r) throw Error(_(190));
  }
  if (n.tag !== 3) throw Error(_(188));
  return n.stateNode.current === n ? t : e;
}
function Qd(t) {
  return t = Mg(t), t !== null ? Gd(t) : null;
}
function Gd(t) {
  if (t.tag === 5 || t.tag === 6) return t;
  for (t = t.child; t !== null; ) {
    var e = Gd(t);
    if (e !== null) return e;
    t = t.sibling;
  }
  return null;
}
var Yd = Te.unstable_scheduleCallback, vu = Te.unstable_cancelCallback, Og = Te.unstable_shouldYield, Pg = Te.unstable_requestPaint, X = Te.unstable_now, zg = Te.unstable_getCurrentPriorityLevel, ia = Te.unstable_ImmediatePriority, Zd = Te.unstable_UserBlockingPriority, Ki = Te.unstable_NormalPriority, Hg = Te.unstable_LowPriority, qd = Te.unstable_IdlePriority, Il = null, Ke = null;
function Bg(t) {
  if (Ke && typeof Ke.onCommitFiberRoot == "function") try {
    Ke.onCommitFiberRoot(Il, t, void 0, (t.current.flags & 128) === 128);
  } catch {
  }
}
var We = Math.clz32 ? Math.clz32 : Ug, Lg = Math.log, Fg = Math.LN2;
function Ug(t) {
  return t >>>= 0, t === 0 ? 32 : 31 - (Lg(t) / Fg | 0) | 0;
}
var ci = 64, di = 4194304;
function dr(t) {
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
    o !== 0 ? r = dr(o) : (l &= s, l !== 0 && (r = dr(l)));
  } else s = n & ~i, s !== 0 ? r = dr(s) : l !== 0 && (r = dr(l));
  if (r === 0) return 0;
  if (e !== 0 && e !== r && !(e & i) && (i = r & -r, l = e & -e, i >= l || i === 16 && (l & 4194240) !== 0)) return e;
  if (r & 4 && (r |= n & 16), e = t.entangledLanes, e !== 0) for (t = t.entanglements, e &= r; 0 < e; ) n = 31 - We(e), i = 1 << n, r |= t[n], e &= ~i;
  return r;
}
function jg(t, e) {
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
function Vg(t, e) {
  for (var n = t.suspendedLanes, r = t.pingedLanes, i = t.expirationTimes, l = t.pendingLanes; 0 < l; ) {
    var s = 31 - We(l), o = 1 << s, a = i[s];
    a === -1 ? (!(o & n) || o & r) && (i[s] = jg(o, e)) : a <= e && (t.expiredLanes |= o), l &= ~o;
  }
}
function io(t) {
  return t = t.pendingLanes & -1073741825, t !== 0 ? t : t & 1073741824 ? 1073741824 : 0;
}
function Kd() {
  var t = ci;
  return ci <<= 1, !(ci & 4194240) && (ci = 64), t;
}
function ls(t) {
  for (var e = [], n = 0; 31 > n; n++) e.push(t);
  return e;
}
function Zr(t, e, n) {
  t.pendingLanes |= e, e !== 536870912 && (t.suspendedLanes = 0, t.pingedLanes = 0), t = t.eventTimes, e = 31 - We(e), t[e] = n;
}
function Wg(t, e) {
  var n = t.pendingLanes & ~e;
  t.pendingLanes = e, t.suspendedLanes = 0, t.pingedLanes = 0, t.expiredLanes &= e, t.mutableReadLanes &= e, t.entangledLanes &= e, e = t.entanglements;
  var r = t.eventTimes;
  for (t = t.expirationTimes; 0 < n; ) {
    var i = 31 - We(n), l = 1 << i;
    e[i] = 0, r[i] = -1, t[i] = -1, n &= ~l;
  }
}
function la(t, e) {
  var n = t.entangledLanes |= e;
  for (t = t.entanglements; n; ) {
    var r = 31 - We(n), i = 1 << r;
    i & e | t[r] & e && (t[r] |= e), n &= ~i;
  }
}
var B = 0;
function Xd(t) {
  return t &= -t, 1 < t ? 4 < t ? t & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Jd, sa, ef, tf, nf, lo = !1, fi = [], _t = null, Ct = null, kt = null, br = /* @__PURE__ */ new Map(), xr = /* @__PURE__ */ new Map(), mt = [], $g = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function yu(t, e) {
  switch (t) {
    case "focusin":
    case "focusout":
      _t = null;
      break;
    case "dragenter":
    case "dragleave":
      Ct = null;
      break;
    case "mouseover":
    case "mouseout":
      kt = null;
      break;
    case "pointerover":
    case "pointerout":
      br.delete(e.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      xr.delete(e.pointerId);
  }
}
function rr(t, e, n, r, i, l) {
  return t === null || t.nativeEvent !== l ? (t = { blockedOn: e, domEventName: n, eventSystemFlags: r, nativeEvent: l, targetContainers: [i] }, e !== null && (e = Kr(e), e !== null && sa(e)), t) : (t.eventSystemFlags |= r, e = t.targetContainers, i !== null && e.indexOf(i) === -1 && e.push(i), t);
}
function Qg(t, e, n, r, i) {
  switch (e) {
    case "focusin":
      return _t = rr(_t, t, e, n, r, i), !0;
    case "dragenter":
      return Ct = rr(Ct, t, e, n, r, i), !0;
    case "mouseover":
      return kt = rr(kt, t, e, n, r, i), !0;
    case "pointerover":
      var l = i.pointerId;
      return br.set(l, rr(br.get(l) || null, t, e, n, r, i)), !0;
    case "gotpointercapture":
      return l = i.pointerId, xr.set(l, rr(xr.get(l) || null, t, e, n, r, i)), !0;
  }
  return !1;
}
function rf(t) {
  var e = qt(t.target);
  if (e !== null) {
    var n = dn(e);
    if (n !== null) {
      if (e = n.tag, e === 13) {
        if (e = $d(n), e !== null) {
          t.blockedOn = e, nf(t.priority, function() {
            ef(n);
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
function Oi(t) {
  if (t.blockedOn !== null) return !1;
  for (var e = t.targetContainers; 0 < e.length; ) {
    var n = so(t.domEventName, t.eventSystemFlags, e[0], t.nativeEvent);
    if (n === null) {
      n = t.nativeEvent;
      var r = new n.constructor(n.type, n);
      eo = r, n.target.dispatchEvent(r), eo = null;
    } else return e = Kr(n), e !== null && sa(e), t.blockedOn = n, !1;
    e.shift();
  }
  return !0;
}
function Eu(t, e, n) {
  Oi(t) && n.delete(e);
}
function Gg() {
  lo = !1, _t !== null && Oi(_t) && (_t = null), Ct !== null && Oi(Ct) && (Ct = null), kt !== null && Oi(kt) && (kt = null), br.forEach(Eu), xr.forEach(Eu);
}
function ir(t, e) {
  t.blockedOn === e && (t.blockedOn = null, lo || (lo = !0, Te.unstable_scheduleCallback(Te.unstable_NormalPriority, Gg)));
}
function Nr(t) {
  function e(i) {
    return ir(i, t);
  }
  if (0 < fi.length) {
    ir(fi[0], t);
    for (var n = 1; n < fi.length; n++) {
      var r = fi[n];
      r.blockedOn === t && (r.blockedOn = null);
    }
  }
  for (_t !== null && ir(_t, t), Ct !== null && ir(Ct, t), kt !== null && ir(kt, t), br.forEach(e), xr.forEach(e), n = 0; n < mt.length; n++) r = mt[n], r.blockedOn === t && (r.blockedOn = null);
  for (; 0 < mt.length && (n = mt[0], n.blockedOn === null); ) rf(n), n.blockedOn === null && mt.shift();
}
var On = ft.ReactCurrentBatchConfig, Ji = !0;
function Yg(t, e, n, r) {
  var i = B, l = On.transition;
  On.transition = null;
  try {
    B = 1, oa(t, e, n, r);
  } finally {
    B = i, On.transition = l;
  }
}
function Zg(t, e, n, r) {
  var i = B, l = On.transition;
  On.transition = null;
  try {
    B = 4, oa(t, e, n, r);
  } finally {
    B = i, On.transition = l;
  }
}
function oa(t, e, n, r) {
  if (Ji) {
    var i = so(t, e, n, r);
    if (i === null) gs(t, e, r, el, n), yu(t, r);
    else if (Qg(i, t, e, n, r)) r.stopPropagation();
    else if (yu(t, r), e & 4 && -1 < $g.indexOf(t)) {
      for (; i !== null; ) {
        var l = Kr(i);
        if (l !== null && Jd(l), l = so(t, e, n, r), l === null && gs(t, e, r, el, n), l === i) break;
        i = l;
      }
      i !== null && r.stopPropagation();
    } else gs(t, e, r, null, n);
  }
}
var el = null;
function so(t, e, n, r) {
  if (el = null, t = ra(r), t = qt(t), t !== null) if (e = dn(t), e === null) t = null;
  else if (n = e.tag, n === 13) {
    if (t = $d(e), t !== null) return t;
    t = null;
  } else if (n === 3) {
    if (e.stateNode.current.memoizedState.isDehydrated) return e.tag === 3 ? e.stateNode.containerInfo : null;
    t = null;
  } else e !== t && (t = null);
  return el = t, null;
}
function lf(t) {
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
      switch (zg()) {
        case ia:
          return 1;
        case Zd:
          return 4;
        case Ki:
        case Hg:
          return 16;
        case qd:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var yt = null, aa = null, Pi = null;
function sf() {
  if (Pi) return Pi;
  var t, e = aa, n = e.length, r, i = "value" in yt ? yt.value : yt.textContent, l = i.length;
  for (t = 0; t < n && e[t] === i[t]; t++) ;
  var s = n - t;
  for (r = 1; r <= s && e[n - r] === i[l - r]; r++) ;
  return Pi = i.slice(t, 1 < r ? 1 - r : void 0);
}
function zi(t) {
  var e = t.keyCode;
  return "charCode" in t ? (t = t.charCode, t === 0 && e === 13 && (t = 13)) : t = e, t === 10 && (t = 13), 32 <= t || t === 13 ? t : 0;
}
function pi() {
  return !0;
}
function wu() {
  return !1;
}
function xe(t) {
  function e(n, r, i, l, s) {
    this._reactName = n, this._targetInst = i, this.type = r, this.nativeEvent = l, this.target = s, this.currentTarget = null;
    for (var o in t) t.hasOwnProperty(o) && (n = t[o], this[o] = n ? n(l) : l[o]);
    return this.isDefaultPrevented = (l.defaultPrevented != null ? l.defaultPrevented : l.returnValue === !1) ? pi : wu, this.isPropagationStopped = wu, this;
  }
  return Z(e.prototype, { preventDefault: function() {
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
}, defaultPrevented: 0, isTrusted: 0 }, ua = xe(Kn), qr = Z({}, Kn, { view: 0, detail: 0 }), qg = xe(qr), ss, os, lr, Ml = Z({}, qr, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: ca, button: 0, buttons: 0, relatedTarget: function(t) {
  return t.relatedTarget === void 0 ? t.fromElement === t.srcElement ? t.toElement : t.fromElement : t.relatedTarget;
}, movementX: function(t) {
  return "movementX" in t ? t.movementX : (t !== lr && (lr && t.type === "mousemove" ? (ss = t.screenX - lr.screenX, os = t.screenY - lr.screenY) : os = ss = 0, lr = t), ss);
}, movementY: function(t) {
  return "movementY" in t ? t.movementY : os;
} }), Su = xe(Ml), Kg = Z({}, Ml, { dataTransfer: 0 }), Xg = xe(Kg), Jg = Z({}, qr, { relatedTarget: 0 }), as = xe(Jg), em = Z({}, Kn, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), tm = xe(em), nm = Z({}, Kn, { clipboardData: function(t) {
  return "clipboardData" in t ? t.clipboardData : window.clipboardData;
} }), rm = xe(nm), im = Z({}, Kn, { data: 0 }), Au = xe(im), lm = {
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
}, sm = {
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
}, om = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function am(t) {
  var e = this.nativeEvent;
  return e.getModifierState ? e.getModifierState(t) : (t = om[t]) ? !!e[t] : !1;
}
function ca() {
  return am;
}
var um = Z({}, qr, { key: function(t) {
  if (t.key) {
    var e = lm[t.key] || t.key;
    if (e !== "Unidentified") return e;
  }
  return t.type === "keypress" ? (t = zi(t), t === 13 ? "Enter" : String.fromCharCode(t)) : t.type === "keydown" || t.type === "keyup" ? sm[t.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: ca, charCode: function(t) {
  return t.type === "keypress" ? zi(t) : 0;
}, keyCode: function(t) {
  return t.type === "keydown" || t.type === "keyup" ? t.keyCode : 0;
}, which: function(t) {
  return t.type === "keypress" ? zi(t) : t.type === "keydown" || t.type === "keyup" ? t.keyCode : 0;
} }), cm = xe(um), dm = Z({}, Ml, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), _u = xe(dm), fm = Z({}, qr, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: ca }), pm = xe(fm), hm = Z({}, Kn, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), gm = xe(hm), mm = Z({}, Ml, {
  deltaX: function(t) {
    return "deltaX" in t ? t.deltaX : "wheelDeltaX" in t ? -t.wheelDeltaX : 0;
  },
  deltaY: function(t) {
    return "deltaY" in t ? t.deltaY : "wheelDeltaY" in t ? -t.wheelDeltaY : "wheelDelta" in t ? -t.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), vm = xe(mm), ym = [9, 13, 27, 32], da = st && "CompositionEvent" in window, gr = null;
st && "documentMode" in document && (gr = document.documentMode);
var Em = st && "TextEvent" in window && !gr, of = st && (!da || gr && 8 < gr && 11 >= gr), Cu = " ", ku = !1;
function af(t, e) {
  switch (t) {
    case "keyup":
      return ym.indexOf(e.keyCode) !== -1;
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
function uf(t) {
  return t = t.detail, typeof t == "object" && "data" in t ? t.data : null;
}
var Sn = !1;
function wm(t, e) {
  switch (t) {
    case "compositionend":
      return uf(e);
    case "keypress":
      return e.which !== 32 ? null : (ku = !0, Cu);
    case "textInput":
      return t = e.data, t === Cu && ku ? null : t;
    default:
      return null;
  }
}
function Sm(t, e) {
  if (Sn) return t === "compositionend" || !da && af(t, e) ? (t = sf(), Pi = aa = yt = null, Sn = !1, t) : null;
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
      return of && e.locale !== "ko" ? null : e.data;
    default:
      return null;
  }
}
var Am = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Du(t) {
  var e = t && t.nodeName && t.nodeName.toLowerCase();
  return e === "input" ? !!Am[t.type] : e === "textarea";
}
function cf(t, e, n, r) {
  Fd(r), e = tl(e, "onChange"), 0 < e.length && (n = new ua("onChange", "change", null, n, r), t.push({ event: n, listeners: e }));
}
var mr = null, Ir = null;
function _m(t) {
  Sf(t, 0);
}
function Ol(t) {
  var e = Cn(t);
  if (Md(e)) return t;
}
function Cm(t, e) {
  if (t === "change") return e;
}
var df = !1;
if (st) {
  var us;
  if (st) {
    var cs = "oninput" in document;
    if (!cs) {
      var Ru = document.createElement("div");
      Ru.setAttribute("oninput", "return;"), cs = typeof Ru.oninput == "function";
    }
    us = cs;
  } else us = !1;
  df = us && (!document.documentMode || 9 < document.documentMode);
}
function Tu() {
  mr && (mr.detachEvent("onpropertychange", ff), Ir = mr = null);
}
function ff(t) {
  if (t.propertyName === "value" && Ol(Ir)) {
    var e = [];
    cf(e, Ir, t, ra(t)), Wd(_m, e);
  }
}
function km(t, e, n) {
  t === "focusin" ? (Tu(), mr = e, Ir = n, mr.attachEvent("onpropertychange", ff)) : t === "focusout" && Tu();
}
function Dm(t) {
  if (t === "selectionchange" || t === "keyup" || t === "keydown") return Ol(Ir);
}
function Rm(t, e) {
  if (t === "click") return Ol(e);
}
function Tm(t, e) {
  if (t === "input" || t === "change") return Ol(e);
}
function bm(t, e) {
  return t === e && (t !== 0 || 1 / t === 1 / e) || t !== t && e !== e;
}
var Qe = typeof Object.is == "function" ? Object.is : bm;
function Mr(t, e) {
  if (Qe(t, e)) return !0;
  if (typeof t != "object" || t === null || typeof e != "object" || e === null) return !1;
  var n = Object.keys(t), r = Object.keys(e);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var i = n[r];
    if (!js.call(e, i) || !Qe(t[i], e[i])) return !1;
  }
  return !0;
}
function bu(t) {
  for (; t && t.firstChild; ) t = t.firstChild;
  return t;
}
function xu(t, e) {
  var n = bu(t);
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
    n = bu(n);
  }
}
function pf(t, e) {
  return t && e ? t === e ? !0 : t && t.nodeType === 3 ? !1 : e && e.nodeType === 3 ? pf(t, e.parentNode) : "contains" in t ? t.contains(e) : t.compareDocumentPosition ? !!(t.compareDocumentPosition(e) & 16) : !1 : !1;
}
function hf() {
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
function xm(t) {
  var e = hf(), n = t.focusedElem, r = t.selectionRange;
  if (e !== n && n && n.ownerDocument && pf(n.ownerDocument.documentElement, n)) {
    if (r !== null && fa(n)) {
      if (e = r.start, t = r.end, t === void 0 && (t = e), "selectionStart" in n) n.selectionStart = e, n.selectionEnd = Math.min(t, n.value.length);
      else if (t = (e = n.ownerDocument || document) && e.defaultView || window, t.getSelection) {
        t = t.getSelection();
        var i = n.textContent.length, l = Math.min(r.start, i);
        r = r.end === void 0 ? l : Math.min(r.end, i), !t.extend && l > r && (i = r, r = l, l = i), i = xu(n, l);
        var s = xu(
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
var Nm = st && "documentMode" in document && 11 >= document.documentMode, An = null, oo = null, vr = null, ao = !1;
function Nu(t, e, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  ao || An == null || An !== Yi(r) || (r = An, "selectionStart" in r && fa(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), vr && Mr(vr, r) || (vr = r, r = tl(oo, "onSelect"), 0 < r.length && (e = new ua("onSelect", "select", null, e, n), t.push({ event: e, listeners: r }), e.target = An)));
}
function hi(t, e) {
  var n = {};
  return n[t.toLowerCase()] = e.toLowerCase(), n["Webkit" + t] = "webkit" + e, n["Moz" + t] = "moz" + e, n;
}
var _n = { animationend: hi("Animation", "AnimationEnd"), animationiteration: hi("Animation", "AnimationIteration"), animationstart: hi("Animation", "AnimationStart"), transitionend: hi("Transition", "TransitionEnd") }, ds = {}, gf = {};
st && (gf = document.createElement("div").style, "AnimationEvent" in window || (delete _n.animationend.animation, delete _n.animationiteration.animation, delete _n.animationstart.animation), "TransitionEvent" in window || delete _n.transitionend.transition);
function Pl(t) {
  if (ds[t]) return ds[t];
  if (!_n[t]) return t;
  var e = _n[t], n;
  for (n in e) if (e.hasOwnProperty(n) && n in gf) return ds[t] = e[n];
  return t;
}
var mf = Pl("animationend"), vf = Pl("animationiteration"), yf = Pl("animationstart"), Ef = Pl("transitionend"), wf = /* @__PURE__ */ new Map(), Iu = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function Ht(t, e) {
  wf.set(t, e), cn(e, [t]);
}
for (var fs = 0; fs < Iu.length; fs++) {
  var ps = Iu[fs], Im = ps.toLowerCase(), Mm = ps[0].toUpperCase() + ps.slice(1);
  Ht(Im, "on" + Mm);
}
Ht(mf, "onAnimationEnd");
Ht(vf, "onAnimationIteration");
Ht(yf, "onAnimationStart");
Ht("dblclick", "onDoubleClick");
Ht("focusin", "onFocus");
Ht("focusout", "onBlur");
Ht(Ef, "onTransitionEnd");
Un("onMouseEnter", ["mouseout", "mouseover"]);
Un("onMouseLeave", ["mouseout", "mouseover"]);
Un("onPointerEnter", ["pointerout", "pointerover"]);
Un("onPointerLeave", ["pointerout", "pointerover"]);
cn("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
cn("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
cn("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
cn("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
cn("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
cn("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var fr = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), Om = new Set("cancel close invalid load scroll toggle".split(" ").concat(fr));
function Mu(t, e, n) {
  var r = t.type || "unknown-event";
  t.currentTarget = n, Ig(r, e, void 0, t), t.currentTarget = null;
}
function Sf(t, e) {
  e = (e & 4) !== 0;
  for (var n = 0; n < t.length; n++) {
    var r = t[n], i = r.event;
    r = r.listeners;
    e: {
      var l = void 0;
      if (e) for (var s = r.length - 1; 0 <= s; s--) {
        var o = r[s], a = o.instance, u = o.currentTarget;
        if (o = o.listener, a !== l && i.isPropagationStopped()) break e;
        Mu(i, o, u), l = a;
      }
      else for (s = 0; s < r.length; s++) {
        if (o = r[s], a = o.instance, u = o.currentTarget, o = o.listener, a !== l && i.isPropagationStopped()) break e;
        Mu(i, o, u), l = a;
      }
    }
  }
  if (qi) throw t = ro, qi = !1, ro = null, t;
}
function U(t, e) {
  var n = e[ho];
  n === void 0 && (n = e[ho] = /* @__PURE__ */ new Set());
  var r = t + "__bubble";
  n.has(r) || (Af(e, t, 2, !1), n.add(r));
}
function hs(t, e, n) {
  var r = 0;
  e && (r |= 4), Af(n, t, r, e);
}
var gi = "_reactListening" + Math.random().toString(36).slice(2);
function Or(t) {
  if (!t[gi]) {
    t[gi] = !0, Td.forEach(function(n) {
      n !== "selectionchange" && (Om.has(n) || hs(n, !1, t), hs(n, !0, t));
    });
    var e = t.nodeType === 9 ? t : t.ownerDocument;
    e === null || e[gi] || (e[gi] = !0, hs("selectionchange", !1, e));
  }
}
function Af(t, e, n, r) {
  switch (lf(e)) {
    case 1:
      var i = Yg;
      break;
    case 4:
      i = Zg;
      break;
    default:
      i = oa;
  }
  n = i.bind(null, e, n, t), i = void 0, !no || e !== "touchstart" && e !== "touchmove" && e !== "wheel" || (i = !0), r ? i !== void 0 ? t.addEventListener(e, n, { capture: !0, passive: i }) : t.addEventListener(e, n, !0) : i !== void 0 ? t.addEventListener(e, n, { passive: i }) : t.addEventListener(e, n, !1);
}
function gs(t, e, n, r, i) {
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
        if (s = qt(o), s === null) return;
        if (a = s.tag, a === 5 || a === 6) {
          r = l = s;
          continue e;
        }
        o = o.parentNode;
      }
    }
    r = r.return;
  }
  Wd(function() {
    var u = l, c = ra(n), p = [];
    e: {
      var d = wf.get(t);
      if (d !== void 0) {
        var f = ua, v = t;
        switch (t) {
          case "keypress":
            if (zi(n) === 0) break e;
          case "keydown":
          case "keyup":
            f = cm;
            break;
          case "focusin":
            v = "focus", f = as;
            break;
          case "focusout":
            v = "blur", f = as;
            break;
          case "beforeblur":
          case "afterblur":
            f = as;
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
            f = Su;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            f = Xg;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            f = pm;
            break;
          case mf:
          case vf:
          case yf:
            f = tm;
            break;
          case Ef:
            f = gm;
            break;
          case "scroll":
            f = qg;
            break;
          case "wheel":
            f = vm;
            break;
          case "copy":
          case "cut":
          case "paste":
            f = rm;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            f = _u;
        }
        var E = (e & 4) !== 0, A = !E && t === "scroll", h = E ? d !== null ? d + "Capture" : null : d;
        E = [];
        for (var g = u, m; g !== null; ) {
          m = g;
          var S = m.stateNode;
          if (m.tag === 5 && S !== null && (m = S, h !== null && (S = Tr(g, h), S != null && E.push(Pr(g, S, m)))), A) break;
          g = g.return;
        }
        0 < E.length && (d = new f(d, v, null, n, c), p.push({ event: d, listeners: E }));
      }
    }
    if (!(e & 7)) {
      e: {
        if (d = t === "mouseover" || t === "pointerover", f = t === "mouseout" || t === "pointerout", d && n !== eo && (v = n.relatedTarget || n.fromElement) && (qt(v) || v[ot])) break e;
        if ((f || d) && (d = c.window === c ? c : (d = c.ownerDocument) ? d.defaultView || d.parentWindow : window, f ? (v = n.relatedTarget || n.toElement, f = u, v = v ? qt(v) : null, v !== null && (A = dn(v), v !== A || v.tag !== 5 && v.tag !== 6) && (v = null)) : (f = null, v = u), f !== v)) {
          if (E = Su, S = "onMouseLeave", h = "onMouseEnter", g = "mouse", (t === "pointerout" || t === "pointerover") && (E = _u, S = "onPointerLeave", h = "onPointerEnter", g = "pointer"), A = f == null ? d : Cn(f), m = v == null ? d : Cn(v), d = new E(S, g + "leave", f, n, c), d.target = A, d.relatedTarget = m, S = null, qt(c) === u && (E = new E(h, g + "enter", v, n, c), E.target = m, E.relatedTarget = A, S = E), A = S, f && v) t: {
            for (E = f, h = v, g = 0, m = E; m; m = mn(m)) g++;
            for (m = 0, S = h; S; S = mn(S)) m++;
            for (; 0 < g - m; ) E = mn(E), g--;
            for (; 0 < m - g; ) h = mn(h), m--;
            for (; g--; ) {
              if (E === h || h !== null && E === h.alternate) break t;
              E = mn(E), h = mn(h);
            }
            E = null;
          }
          else E = null;
          f !== null && Ou(p, d, f, E, !1), v !== null && A !== null && Ou(p, A, v, E, !0);
        }
      }
      e: {
        if (d = u ? Cn(u) : window, f = d.nodeName && d.nodeName.toLowerCase(), f === "select" || f === "input" && d.type === "file") var k = Cm;
        else if (Du(d)) if (df) k = Tm;
        else {
          k = Dm;
          var D = km;
        }
        else (f = d.nodeName) && f.toLowerCase() === "input" && (d.type === "checkbox" || d.type === "radio") && (k = Rm);
        if (k && (k = k(t, u))) {
          cf(p, k, n, c);
          break e;
        }
        D && D(t, d, u), t === "focusout" && (D = d._wrapperState) && D.controlled && d.type === "number" && Zs(d, "number", d.value);
      }
      switch (D = u ? Cn(u) : window, t) {
        case "focusin":
          (Du(D) || D.contentEditable === "true") && (An = D, oo = u, vr = null);
          break;
        case "focusout":
          vr = oo = An = null;
          break;
        case "mousedown":
          ao = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          ao = !1, Nu(p, n, c);
          break;
        case "selectionchange":
          if (Nm) break;
        case "keydown":
        case "keyup":
          Nu(p, n, c);
      }
      var R;
      if (da) e: {
        switch (t) {
          case "compositionstart":
            var C = "onCompositionStart";
            break e;
          case "compositionend":
            C = "onCompositionEnd";
            break e;
          case "compositionupdate":
            C = "onCompositionUpdate";
            break e;
        }
        C = void 0;
      }
      else Sn ? af(t, n) && (C = "onCompositionEnd") : t === "keydown" && n.keyCode === 229 && (C = "onCompositionStart");
      C && (of && n.locale !== "ko" && (Sn || C !== "onCompositionStart" ? C === "onCompositionEnd" && Sn && (R = sf()) : (yt = c, aa = "value" in yt ? yt.value : yt.textContent, Sn = !0)), D = tl(u, C), 0 < D.length && (C = new Au(C, t, null, n, c), p.push({ event: C, listeners: D }), R ? C.data = R : (R = uf(n), R !== null && (C.data = R)))), (R = Em ? wm(t, n) : Sm(t, n)) && (u = tl(u, "onBeforeInput"), 0 < u.length && (c = new Au("onBeforeInput", "beforeinput", null, n, c), p.push({ event: c, listeners: u }), c.data = R));
    }
    Sf(p, e);
  });
}
function Pr(t, e, n) {
  return { instance: t, listener: e, currentTarget: n };
}
function tl(t, e) {
  for (var n = e + "Capture", r = []; t !== null; ) {
    var i = t, l = i.stateNode;
    i.tag === 5 && l !== null && (i = l, l = Tr(t, n), l != null && r.unshift(Pr(t, l, i)), l = Tr(t, e), l != null && r.push(Pr(t, l, i))), t = t.return;
  }
  return r;
}
function mn(t) {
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
    o.tag === 5 && u !== null && (o = u, i ? (a = Tr(n, l), a != null && s.unshift(Pr(n, a, o))) : i || (a = Tr(n, l), a != null && s.push(Pr(n, a, o)))), n = n.return;
  }
  s.length !== 0 && t.push({ event: e, listeners: s });
}
var Pm = /\r\n?/g, zm = /\u0000|\uFFFD/g;
function Pu(t) {
  return (typeof t == "string" ? t : "" + t).replace(Pm, `
`).replace(zm, "");
}
function mi(t, e, n) {
  if (e = Pu(e), Pu(t) !== e && n) throw Error(_(425));
}
function nl() {
}
var uo = null, co = null;
function fo(t, e) {
  return t === "textarea" || t === "noscript" || typeof e.children == "string" || typeof e.children == "number" || typeof e.dangerouslySetInnerHTML == "object" && e.dangerouslySetInnerHTML !== null && e.dangerouslySetInnerHTML.__html != null;
}
var po = typeof setTimeout == "function" ? setTimeout : void 0, Hm = typeof clearTimeout == "function" ? clearTimeout : void 0, zu = typeof Promise == "function" ? Promise : void 0, Bm = typeof queueMicrotask == "function" ? queueMicrotask : typeof zu < "u" ? function(t) {
  return zu.resolve(null).then(t).catch(Lm);
} : po;
function Lm(t) {
  setTimeout(function() {
    throw t;
  });
}
function ms(t, e) {
  var n = e, r = 0;
  do {
    var i = n.nextSibling;
    if (t.removeChild(n), i && i.nodeType === 8) if (n = i.data, n === "/$") {
      if (r === 0) {
        t.removeChild(i), Nr(e);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = i;
  } while (n);
  Nr(e);
}
function Dt(t) {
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
function Hu(t) {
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
var Xn = Math.random().toString(36).slice(2), qe = "__reactFiber$" + Xn, zr = "__reactProps$" + Xn, ot = "__reactContainer$" + Xn, ho = "__reactEvents$" + Xn, Fm = "__reactListeners$" + Xn, Um = "__reactHandles$" + Xn;
function qt(t) {
  var e = t[qe];
  if (e) return e;
  for (var n = t.parentNode; n; ) {
    if (e = n[ot] || n[qe]) {
      if (n = e.alternate, e.child !== null || n !== null && n.child !== null) for (t = Hu(t); t !== null; ) {
        if (n = t[qe]) return n;
        t = Hu(t);
      }
      return e;
    }
    t = n, n = t.parentNode;
  }
  return null;
}
function Kr(t) {
  return t = t[qe] || t[ot], !t || t.tag !== 5 && t.tag !== 6 && t.tag !== 13 && t.tag !== 3 ? null : t;
}
function Cn(t) {
  if (t.tag === 5 || t.tag === 6) return t.stateNode;
  throw Error(_(33));
}
function zl(t) {
  return t[zr] || null;
}
var go = [], kn = -1;
function Bt(t) {
  return { current: t };
}
function j(t) {
  0 > kn || (t.current = go[kn], go[kn] = null, kn--);
}
function F(t, e) {
  kn++, go[kn] = t.current, t.current = e;
}
var Ot = {}, pe = Bt(Ot), Se = Bt(!1), nn = Ot;
function jn(t, e) {
  var n = t.type.contextTypes;
  if (!n) return Ot;
  var r = t.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === e) return r.__reactInternalMemoizedMaskedChildContext;
  var i = {}, l;
  for (l in n) i[l] = e[l];
  return r && (t = t.stateNode, t.__reactInternalMemoizedUnmaskedChildContext = e, t.__reactInternalMemoizedMaskedChildContext = i), i;
}
function Ae(t) {
  return t = t.childContextTypes, t != null;
}
function rl() {
  j(Se), j(pe);
}
function Bu(t, e, n) {
  if (pe.current !== Ot) throw Error(_(168));
  F(pe, e), F(Se, n);
}
function _f(t, e, n) {
  var r = t.stateNode;
  if (e = e.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var i in r) if (!(i in e)) throw Error(_(108, kg(t) || "Unknown", i));
  return Z({}, n, r);
}
function il(t) {
  return t = (t = t.stateNode) && t.__reactInternalMemoizedMergedChildContext || Ot, nn = pe.current, F(pe, t), F(Se, Se.current), !0;
}
function Lu(t, e, n) {
  var r = t.stateNode;
  if (!r) throw Error(_(169));
  n ? (t = _f(t, e, nn), r.__reactInternalMemoizedMergedChildContext = t, j(Se), j(pe), F(pe, t)) : j(Se), F(Se, n);
}
var tt = null, Hl = !1, vs = !1;
function Cf(t) {
  tt === null ? tt = [t] : tt.push(t);
}
function jm(t) {
  Hl = !0, Cf(t);
}
function Lt() {
  if (!vs && tt !== null) {
    vs = !0;
    var t = 0, e = B;
    try {
      var n = tt;
      for (B = 1; t < n.length; t++) {
        var r = n[t];
        do
          r = r(!0);
        while (r !== null);
      }
      tt = null, Hl = !1;
    } catch (i) {
      throw tt !== null && (tt = tt.slice(t + 1)), Yd(ia, Lt), i;
    } finally {
      B = e, vs = !1;
    }
  }
  return null;
}
var Dn = [], Rn = 0, ll = null, sl = 0, Ne = [], Ie = 0, rn = null, rt = 1, it = "";
function $t(t, e) {
  Dn[Rn++] = sl, Dn[Rn++] = ll, ll = t, sl = e;
}
function kf(t, e, n) {
  Ne[Ie++] = rt, Ne[Ie++] = it, Ne[Ie++] = rn, rn = t;
  var r = rt;
  t = it;
  var i = 32 - We(r) - 1;
  r &= ~(1 << i), n += 1;
  var l = 32 - We(e) + i;
  if (30 < l) {
    var s = i - i % 5;
    l = (r & (1 << s) - 1).toString(32), r >>= s, i -= s, rt = 1 << 32 - We(e) + i | n << i | r, it = l + t;
  } else rt = 1 << l | n << i | r, it = t;
}
function pa(t) {
  t.return !== null && ($t(t, 1), kf(t, 1, 0));
}
function ha(t) {
  for (; t === ll; ) ll = Dn[--Rn], Dn[Rn] = null, sl = Dn[--Rn], Dn[Rn] = null;
  for (; t === rn; ) rn = Ne[--Ie], Ne[Ie] = null, it = Ne[--Ie], Ne[Ie] = null, rt = Ne[--Ie], Ne[Ie] = null;
}
var De = null, ke = null, W = !1, Ve = null;
function Df(t, e) {
  var n = Me(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = e, n.return = t, e = t.deletions, e === null ? (t.deletions = [n], t.flags |= 16) : e.push(n);
}
function Fu(t, e) {
  switch (t.tag) {
    case 5:
      var n = t.type;
      return e = e.nodeType !== 1 || n.toLowerCase() !== e.nodeName.toLowerCase() ? null : e, e !== null ? (t.stateNode = e, De = t, ke = Dt(e.firstChild), !0) : !1;
    case 6:
      return e = t.pendingProps === "" || e.nodeType !== 3 ? null : e, e !== null ? (t.stateNode = e, De = t, ke = null, !0) : !1;
    case 13:
      return e = e.nodeType !== 8 ? null : e, e !== null ? (n = rn !== null ? { id: rt, overflow: it } : null, t.memoizedState = { dehydrated: e, treeContext: n, retryLane: 1073741824 }, n = Me(18, null, null, 0), n.stateNode = e, n.return = t, t.child = n, De = t, ke = null, !0) : !1;
    default:
      return !1;
  }
}
function mo(t) {
  return (t.mode & 1) !== 0 && (t.flags & 128) === 0;
}
function vo(t) {
  if (W) {
    var e = ke;
    if (e) {
      var n = e;
      if (!Fu(t, e)) {
        if (mo(t)) throw Error(_(418));
        e = Dt(n.nextSibling);
        var r = De;
        e && Fu(t, e) ? Df(r, n) : (t.flags = t.flags & -4097 | 2, W = !1, De = t);
      }
    } else {
      if (mo(t)) throw Error(_(418));
      t.flags = t.flags & -4097 | 2, W = !1, De = t;
    }
  }
}
function Uu(t) {
  for (t = t.return; t !== null && t.tag !== 5 && t.tag !== 3 && t.tag !== 13; ) t = t.return;
  De = t;
}
function vi(t) {
  if (t !== De) return !1;
  if (!W) return Uu(t), W = !0, !1;
  var e;
  if ((e = t.tag !== 3) && !(e = t.tag !== 5) && (e = t.type, e = e !== "head" && e !== "body" && !fo(t.type, t.memoizedProps)), e && (e = ke)) {
    if (mo(t)) throw Rf(), Error(_(418));
    for (; e; ) Df(t, e), e = Dt(e.nextSibling);
  }
  if (Uu(t), t.tag === 13) {
    if (t = t.memoizedState, t = t !== null ? t.dehydrated : null, !t) throw Error(_(317));
    e: {
      for (t = t.nextSibling, e = 0; t; ) {
        if (t.nodeType === 8) {
          var n = t.data;
          if (n === "/$") {
            if (e === 0) {
              ke = Dt(t.nextSibling);
              break e;
            }
            e--;
          } else n !== "$" && n !== "$!" && n !== "$?" || e++;
        }
        t = t.nextSibling;
      }
      ke = null;
    }
  } else ke = De ? Dt(t.stateNode.nextSibling) : null;
  return !0;
}
function Rf() {
  for (var t = ke; t; ) t = Dt(t.nextSibling);
}
function Vn() {
  ke = De = null, W = !1;
}
function ga(t) {
  Ve === null ? Ve = [t] : Ve.push(t);
}
var Vm = ft.ReactCurrentBatchConfig;
function sr(t, e, n) {
  if (t = n.ref, t !== null && typeof t != "function" && typeof t != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(_(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(_(147, t));
      var i = r, l = "" + t;
      return e !== null && e.ref !== null && typeof e.ref == "function" && e.ref._stringRef === l ? e.ref : (e = function(s) {
        var o = i.refs;
        s === null ? delete o[l] : o[l] = s;
      }, e._stringRef = l, e);
    }
    if (typeof t != "string") throw Error(_(284));
    if (!n._owner) throw Error(_(290, t));
  }
  return t;
}
function yi(t, e) {
  throw t = Object.prototype.toString.call(e), Error(_(31, t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t));
}
function ju(t) {
  var e = t._init;
  return e(t._payload);
}
function Tf(t) {
  function e(h, g) {
    if (t) {
      var m = h.deletions;
      m === null ? (h.deletions = [g], h.flags |= 16) : m.push(g);
    }
  }
  function n(h, g) {
    if (!t) return null;
    for (; g !== null; ) e(h, g), g = g.sibling;
    return null;
  }
  function r(h, g) {
    for (h = /* @__PURE__ */ new Map(); g !== null; ) g.key !== null ? h.set(g.key, g) : h.set(g.index, g), g = g.sibling;
    return h;
  }
  function i(h, g) {
    return h = xt(h, g), h.index = 0, h.sibling = null, h;
  }
  function l(h, g, m) {
    return h.index = m, t ? (m = h.alternate, m !== null ? (m = m.index, m < g ? (h.flags |= 2, g) : m) : (h.flags |= 2, g)) : (h.flags |= 1048576, g);
  }
  function s(h) {
    return t && h.alternate === null && (h.flags |= 2), h;
  }
  function o(h, g, m, S) {
    return g === null || g.tag !== 6 ? (g = Cs(m, h.mode, S), g.return = h, g) : (g = i(g, m), g.return = h, g);
  }
  function a(h, g, m, S) {
    var k = m.type;
    return k === wn ? c(h, g, m.props.children, S, m.key) : g !== null && (g.elementType === k || typeof k == "object" && k !== null && k.$$typeof === ht && ju(k) === g.type) ? (S = i(g, m.props), S.ref = sr(h, g, m), S.return = h, S) : (S = Vi(m.type, m.key, m.props, null, h.mode, S), S.ref = sr(h, g, m), S.return = h, S);
  }
  function u(h, g, m, S) {
    return g === null || g.tag !== 4 || g.stateNode.containerInfo !== m.containerInfo || g.stateNode.implementation !== m.implementation ? (g = ks(m, h.mode, S), g.return = h, g) : (g = i(g, m.children || []), g.return = h, g);
  }
  function c(h, g, m, S, k) {
    return g === null || g.tag !== 7 ? (g = tn(m, h.mode, S, k), g.return = h, g) : (g = i(g, m), g.return = h, g);
  }
  function p(h, g, m) {
    if (typeof g == "string" && g !== "" || typeof g == "number") return g = Cs("" + g, h.mode, m), g.return = h, g;
    if (typeof g == "object" && g !== null) {
      switch (g.$$typeof) {
        case oi:
          return m = Vi(g.type, g.key, g.props, null, h.mode, m), m.ref = sr(h, null, g), m.return = h, m;
        case En:
          return g = ks(g, h.mode, m), g.return = h, g;
        case ht:
          var S = g._init;
          return p(h, S(g._payload), m);
      }
      if (cr(g) || tr(g)) return g = tn(g, h.mode, m, null), g.return = h, g;
      yi(h, g);
    }
    return null;
  }
  function d(h, g, m, S) {
    var k = g !== null ? g.key : null;
    if (typeof m == "string" && m !== "" || typeof m == "number") return k !== null ? null : o(h, g, "" + m, S);
    if (typeof m == "object" && m !== null) {
      switch (m.$$typeof) {
        case oi:
          return m.key === k ? a(h, g, m, S) : null;
        case En:
          return m.key === k ? u(h, g, m, S) : null;
        case ht:
          return k = m._init, d(
            h,
            g,
            k(m._payload),
            S
          );
      }
      if (cr(m) || tr(m)) return k !== null ? null : c(h, g, m, S, null);
      yi(h, m);
    }
    return null;
  }
  function f(h, g, m, S, k) {
    if (typeof S == "string" && S !== "" || typeof S == "number") return h = h.get(m) || null, o(g, h, "" + S, k);
    if (typeof S == "object" && S !== null) {
      switch (S.$$typeof) {
        case oi:
          return h = h.get(S.key === null ? m : S.key) || null, a(g, h, S, k);
        case En:
          return h = h.get(S.key === null ? m : S.key) || null, u(g, h, S, k);
        case ht:
          var D = S._init;
          return f(h, g, m, D(S._payload), k);
      }
      if (cr(S) || tr(S)) return h = h.get(m) || null, c(g, h, S, k, null);
      yi(g, S);
    }
    return null;
  }
  function v(h, g, m, S) {
    for (var k = null, D = null, R = g, C = g = 0, L = null; R !== null && C < m.length; C++) {
      R.index > C ? (L = R, R = null) : L = R.sibling;
      var O = d(h, R, m[C], S);
      if (O === null) {
        R === null && (R = L);
        break;
      }
      t && R && O.alternate === null && e(h, R), g = l(O, g, C), D === null ? k = O : D.sibling = O, D = O, R = L;
    }
    if (C === m.length) return n(h, R), W && $t(h, C), k;
    if (R === null) {
      for (; C < m.length; C++) R = p(h, m[C], S), R !== null && (g = l(R, g, C), D === null ? k = R : D.sibling = R, D = R);
      return W && $t(h, C), k;
    }
    for (R = r(h, R); C < m.length; C++) L = f(R, h, C, m[C], S), L !== null && (t && L.alternate !== null && R.delete(L.key === null ? C : L.key), g = l(L, g, C), D === null ? k = L : D.sibling = L, D = L);
    return t && R.forEach(function(Le) {
      return e(h, Le);
    }), W && $t(h, C), k;
  }
  function E(h, g, m, S) {
    var k = tr(m);
    if (typeof k != "function") throw Error(_(150));
    if (m = k.call(m), m == null) throw Error(_(151));
    for (var D = k = null, R = g, C = g = 0, L = null, O = m.next(); R !== null && !O.done; C++, O = m.next()) {
      R.index > C ? (L = R, R = null) : L = R.sibling;
      var Le = d(h, R, O.value, S);
      if (Le === null) {
        R === null && (R = L);
        break;
      }
      t && R && Le.alternate === null && e(h, R), g = l(Le, g, C), D === null ? k = Le : D.sibling = Le, D = Le, R = L;
    }
    if (O.done) return n(
      h,
      R
    ), W && $t(h, C), k;
    if (R === null) {
      for (; !O.done; C++, O = m.next()) O = p(h, O.value, S), O !== null && (g = l(O, g, C), D === null ? k = O : D.sibling = O, D = O);
      return W && $t(h, C), k;
    }
    for (R = r(h, R); !O.done; C++, O = m.next()) O = f(R, h, C, O.value, S), O !== null && (t && O.alternate !== null && R.delete(O.key === null ? C : O.key), g = l(O, g, C), D === null ? k = O : D.sibling = O, D = O);
    return t && R.forEach(function(Jn) {
      return e(h, Jn);
    }), W && $t(h, C), k;
  }
  function A(h, g, m, S) {
    if (typeof m == "object" && m !== null && m.type === wn && m.key === null && (m = m.props.children), typeof m == "object" && m !== null) {
      switch (m.$$typeof) {
        case oi:
          e: {
            for (var k = m.key, D = g; D !== null; ) {
              if (D.key === k) {
                if (k = m.type, k === wn) {
                  if (D.tag === 7) {
                    n(h, D.sibling), g = i(D, m.props.children), g.return = h, h = g;
                    break e;
                  }
                } else if (D.elementType === k || typeof k == "object" && k !== null && k.$$typeof === ht && ju(k) === D.type) {
                  n(h, D.sibling), g = i(D, m.props), g.ref = sr(h, D, m), g.return = h, h = g;
                  break e;
                }
                n(h, D);
                break;
              } else e(h, D);
              D = D.sibling;
            }
            m.type === wn ? (g = tn(m.props.children, h.mode, S, m.key), g.return = h, h = g) : (S = Vi(m.type, m.key, m.props, null, h.mode, S), S.ref = sr(h, g, m), S.return = h, h = S);
          }
          return s(h);
        case En:
          e: {
            for (D = m.key; g !== null; ) {
              if (g.key === D) if (g.tag === 4 && g.stateNode.containerInfo === m.containerInfo && g.stateNode.implementation === m.implementation) {
                n(h, g.sibling), g = i(g, m.children || []), g.return = h, h = g;
                break e;
              } else {
                n(h, g);
                break;
              }
              else e(h, g);
              g = g.sibling;
            }
            g = ks(m, h.mode, S), g.return = h, h = g;
          }
          return s(h);
        case ht:
          return D = m._init, A(h, g, D(m._payload), S);
      }
      if (cr(m)) return v(h, g, m, S);
      if (tr(m)) return E(h, g, m, S);
      yi(h, m);
    }
    return typeof m == "string" && m !== "" || typeof m == "number" ? (m = "" + m, g !== null && g.tag === 6 ? (n(h, g.sibling), g = i(g, m), g.return = h, h = g) : (n(h, g), g = Cs(m, h.mode, S), g.return = h, h = g), s(h)) : n(h, g);
  }
  return A;
}
var Wn = Tf(!0), bf = Tf(!1), ol = Bt(null), al = null, Tn = null, ma = null;
function va() {
  ma = Tn = al = null;
}
function ya(t) {
  var e = ol.current;
  j(ol), t._currentValue = e;
}
function yo(t, e, n) {
  for (; t !== null; ) {
    var r = t.alternate;
    if ((t.childLanes & e) !== e ? (t.childLanes |= e, r !== null && (r.childLanes |= e)) : r !== null && (r.childLanes & e) !== e && (r.childLanes |= e), t === n) break;
    t = t.return;
  }
}
function Pn(t, e) {
  al = t, ma = Tn = null, t = t.dependencies, t !== null && t.firstContext !== null && (t.lanes & e && (Ee = !0), t.firstContext = null);
}
function ze(t) {
  var e = t._currentValue;
  if (ma !== t) if (t = { context: t, memoizedValue: e, next: null }, Tn === null) {
    if (al === null) throw Error(_(308));
    Tn = t, al.dependencies = { lanes: 0, firstContext: t };
  } else Tn = Tn.next = t;
  return e;
}
var Kt = null;
function Ea(t) {
  Kt === null ? Kt = [t] : Kt.push(t);
}
function xf(t, e, n, r) {
  var i = e.interleaved;
  return i === null ? (n.next = n, Ea(e)) : (n.next = i.next, i.next = n), e.interleaved = n, at(t, r);
}
function at(t, e) {
  t.lanes |= e;
  var n = t.alternate;
  for (n !== null && (n.lanes |= e), n = t, t = t.return; t !== null; ) t.childLanes |= e, n = t.alternate, n !== null && (n.childLanes |= e), n = t, t = t.return;
  return n.tag === 3 ? n.stateNode : null;
}
var gt = !1;
function wa(t) {
  t.updateQueue = { baseState: t.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function Nf(t, e) {
  t = t.updateQueue, e.updateQueue === t && (e.updateQueue = { baseState: t.baseState, firstBaseUpdate: t.firstBaseUpdate, lastBaseUpdate: t.lastBaseUpdate, shared: t.shared, effects: t.effects });
}
function lt(t, e) {
  return { eventTime: t, lane: e, tag: 0, payload: null, callback: null, next: null };
}
function Rt(t, e, n) {
  var r = t.updateQueue;
  if (r === null) return null;
  if (r = r.shared, z & 2) {
    var i = r.pending;
    return i === null ? e.next = e : (e.next = i.next, i.next = e), r.pending = e, at(t, n);
  }
  return i = r.interleaved, i === null ? (e.next = e, Ea(r)) : (e.next = i.next, i.next = e), r.interleaved = e, at(t, n);
}
function Hi(t, e, n) {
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
  gt = !1;
  var l = i.firstBaseUpdate, s = i.lastBaseUpdate, o = i.shared.pending;
  if (o !== null) {
    i.shared.pending = null;
    var a = o, u = a.next;
    a.next = null, s === null ? l = u : s.next = u, s = a;
    var c = t.alternate;
    c !== null && (c = c.updateQueue, o = c.lastBaseUpdate, o !== s && (o === null ? c.firstBaseUpdate = u : o.next = u, c.lastBaseUpdate = a));
  }
  if (l !== null) {
    var p = i.baseState;
    s = 0, c = u = a = null, o = l;
    do {
      var d = o.lane, f = o.eventTime;
      if ((r & d) === d) {
        c !== null && (c = c.next = {
          eventTime: f,
          lane: 0,
          tag: o.tag,
          payload: o.payload,
          callback: o.callback,
          next: null
        });
        e: {
          var v = t, E = o;
          switch (d = e, f = n, E.tag) {
            case 1:
              if (v = E.payload, typeof v == "function") {
                p = v.call(f, p, d);
                break e;
              }
              p = v;
              break e;
            case 3:
              v.flags = v.flags & -65537 | 128;
            case 0:
              if (v = E.payload, d = typeof v == "function" ? v.call(f, p, d) : v, d == null) break e;
              p = Z({}, p, d);
              break e;
            case 2:
              gt = !0;
          }
        }
        o.callback !== null && o.lane !== 0 && (t.flags |= 64, d = i.effects, d === null ? i.effects = [o] : d.push(o));
      } else f = { eventTime: f, lane: d, tag: o.tag, payload: o.payload, callback: o.callback, next: null }, c === null ? (u = c = f, a = p) : c = c.next = f, s |= d;
      if (o = o.next, o === null) {
        if (o = i.shared.pending, o === null) break;
        d = o, o = d.next, d.next = null, i.lastBaseUpdate = d, i.shared.pending = null;
      }
    } while (!0);
    if (c === null && (a = p), i.baseState = a, i.firstBaseUpdate = u, i.lastBaseUpdate = c, e = i.shared.interleaved, e !== null) {
      i = e;
      do
        s |= i.lane, i = i.next;
      while (i !== e);
    } else l === null && (i.shared.lanes = 0);
    sn |= s, t.lanes = s, t.memoizedState = p;
  }
}
function Wu(t, e, n) {
  if (t = e.effects, e.effects = null, t !== null) for (e = 0; e < t.length; e++) {
    var r = t[e], i = r.callback;
    if (i !== null) {
      if (r.callback = null, r = n, typeof i != "function") throw Error(_(191, i));
      i.call(r);
    }
  }
}
var Xr = {}, Xe = Bt(Xr), Hr = Bt(Xr), Br = Bt(Xr);
function Xt(t) {
  if (t === Xr) throw Error(_(174));
  return t;
}
function Sa(t, e) {
  switch (F(Br, e), F(Hr, t), F(Xe, Xr), t = e.nodeType, t) {
    case 9:
    case 11:
      e = (e = e.documentElement) ? e.namespaceURI : Ks(null, "");
      break;
    default:
      t = t === 8 ? e.parentNode : e, e = t.namespaceURI || null, t = t.tagName, e = Ks(e, t);
  }
  j(Xe), F(Xe, e);
}
function $n() {
  j(Xe), j(Hr), j(Br);
}
function If(t) {
  Xt(Br.current);
  var e = Xt(Xe.current), n = Ks(e, t.type);
  e !== n && (F(Hr, t), F(Xe, n));
}
function Aa(t) {
  Hr.current === t && (j(Xe), j(Hr));
}
var Q = Bt(0);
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
var ys = [];
function _a() {
  for (var t = 0; t < ys.length; t++) ys[t]._workInProgressVersionPrimary = null;
  ys.length = 0;
}
var Bi = ft.ReactCurrentDispatcher, Es = ft.ReactCurrentBatchConfig, ln = 0, Y = null, te = null, ie = null, dl = !1, yr = !1, Lr = 0, Wm = 0;
function ce() {
  throw Error(_(321));
}
function Ca(t, e) {
  if (e === null) return !1;
  for (var n = 0; n < e.length && n < t.length; n++) if (!Qe(t[n], e[n])) return !1;
  return !0;
}
function ka(t, e, n, r, i, l) {
  if (ln = l, Y = e, e.memoizedState = null, e.updateQueue = null, e.lanes = 0, Bi.current = t === null || t.memoizedState === null ? Ym : Zm, t = n(r, i), yr) {
    l = 0;
    do {
      if (yr = !1, Lr = 0, 25 <= l) throw Error(_(301));
      l += 1, ie = te = null, e.updateQueue = null, Bi.current = qm, t = n(r, i);
    } while (yr);
  }
  if (Bi.current = fl, e = te !== null && te.next !== null, ln = 0, ie = te = Y = null, dl = !1, e) throw Error(_(300));
  return t;
}
function Da() {
  var t = Lr !== 0;
  return Lr = 0, t;
}
function Ye() {
  var t = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return ie === null ? Y.memoizedState = ie = t : ie = ie.next = t, ie;
}
function He() {
  if (te === null) {
    var t = Y.alternate;
    t = t !== null ? t.memoizedState : null;
  } else t = te.next;
  var e = ie === null ? Y.memoizedState : ie.next;
  if (e !== null) ie = e, te = t;
  else {
    if (t === null) throw Error(_(310));
    te = t, t = { memoizedState: te.memoizedState, baseState: te.baseState, baseQueue: te.baseQueue, queue: te.queue, next: null }, ie === null ? Y.memoizedState = ie = t : ie = ie.next = t;
  }
  return ie;
}
function Fr(t, e) {
  return typeof e == "function" ? e(t) : e;
}
function ws(t) {
  var e = He(), n = e.queue;
  if (n === null) throw Error(_(311));
  n.lastRenderedReducer = t;
  var r = te, i = r.baseQueue, l = n.pending;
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
      if ((ln & c) === c) a !== null && (a = a.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : t(r, u.action);
      else {
        var p = {
          lane: c,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        a === null ? (o = a = p, s = r) : a = a.next = p, Y.lanes |= c, sn |= c;
      }
      u = u.next;
    } while (u !== null && u !== l);
    a === null ? s = r : a.next = o, Qe(r, e.memoizedState) || (Ee = !0), e.memoizedState = r, e.baseState = s, e.baseQueue = a, n.lastRenderedState = r;
  }
  if (t = n.interleaved, t !== null) {
    i = t;
    do
      l = i.lane, Y.lanes |= l, sn |= l, i = i.next;
    while (i !== t);
  } else i === null && (n.lanes = 0);
  return [e.memoizedState, n.dispatch];
}
function Ss(t) {
  var e = He(), n = e.queue;
  if (n === null) throw Error(_(311));
  n.lastRenderedReducer = t;
  var r = n.dispatch, i = n.pending, l = e.memoizedState;
  if (i !== null) {
    n.pending = null;
    var s = i = i.next;
    do
      l = t(l, s.action), s = s.next;
    while (s !== i);
    Qe(l, e.memoizedState) || (Ee = !0), e.memoizedState = l, e.baseQueue === null && (e.baseState = l), n.lastRenderedState = l;
  }
  return [l, r];
}
function Mf() {
}
function Of(t, e) {
  var n = Y, r = He(), i = e(), l = !Qe(r.memoizedState, i);
  if (l && (r.memoizedState = i, Ee = !0), r = r.queue, Ra(Hf.bind(null, n, r, t), [t]), r.getSnapshot !== e || l || ie !== null && ie.memoizedState.tag & 1) {
    if (n.flags |= 2048, Ur(9, zf.bind(null, n, r, i, e), void 0, null), le === null) throw Error(_(349));
    ln & 30 || Pf(n, e, i);
  }
  return i;
}
function Pf(t, e, n) {
  t.flags |= 16384, t = { getSnapshot: e, value: n }, e = Y.updateQueue, e === null ? (e = { lastEffect: null, stores: null }, Y.updateQueue = e, e.stores = [t]) : (n = e.stores, n === null ? e.stores = [t] : n.push(t));
}
function zf(t, e, n, r) {
  e.value = n, e.getSnapshot = r, Bf(e) && Lf(t);
}
function Hf(t, e, n) {
  return n(function() {
    Bf(e) && Lf(t);
  });
}
function Bf(t) {
  var e = t.getSnapshot;
  t = t.value;
  try {
    var n = e();
    return !Qe(t, n);
  } catch {
    return !0;
  }
}
function Lf(t) {
  var e = at(t, 1);
  e !== null && $e(e, t, 1, -1);
}
function $u(t) {
  var e = Ye();
  return typeof t == "function" && (t = t()), e.memoizedState = e.baseState = t, t = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: Fr, lastRenderedState: t }, e.queue = t, t = t.dispatch = Gm.bind(null, Y, t), [e.memoizedState, t];
}
function Ur(t, e, n, r) {
  return t = { tag: t, create: e, destroy: n, deps: r, next: null }, e = Y.updateQueue, e === null ? (e = { lastEffect: null, stores: null }, Y.updateQueue = e, e.lastEffect = t.next = t) : (n = e.lastEffect, n === null ? e.lastEffect = t.next = t : (r = n.next, n.next = t, t.next = r, e.lastEffect = t)), t;
}
function Ff() {
  return He().memoizedState;
}
function Li(t, e, n, r) {
  var i = Ye();
  Y.flags |= t, i.memoizedState = Ur(1 | e, n, void 0, r === void 0 ? null : r);
}
function Bl(t, e, n, r) {
  var i = He();
  r = r === void 0 ? null : r;
  var l = void 0;
  if (te !== null) {
    var s = te.memoizedState;
    if (l = s.destroy, r !== null && Ca(r, s.deps)) {
      i.memoizedState = Ur(e, n, l, r);
      return;
    }
  }
  Y.flags |= t, i.memoizedState = Ur(1 | e, n, l, r);
}
function Qu(t, e) {
  return Li(8390656, 8, t, e);
}
function Ra(t, e) {
  return Bl(2048, 8, t, e);
}
function Uf(t, e) {
  return Bl(4, 2, t, e);
}
function jf(t, e) {
  return Bl(4, 4, t, e);
}
function Vf(t, e) {
  if (typeof e == "function") return t = t(), e(t), function() {
    e(null);
  };
  if (e != null) return t = t(), e.current = t, function() {
    e.current = null;
  };
}
function Wf(t, e, n) {
  return n = n != null ? n.concat([t]) : null, Bl(4, 4, Vf.bind(null, e, t), n);
}
function Ta() {
}
function $f(t, e) {
  var n = He();
  e = e === void 0 ? null : e;
  var r = n.memoizedState;
  return r !== null && e !== null && Ca(e, r[1]) ? r[0] : (n.memoizedState = [t, e], t);
}
function Qf(t, e) {
  var n = He();
  e = e === void 0 ? null : e;
  var r = n.memoizedState;
  return r !== null && e !== null && Ca(e, r[1]) ? r[0] : (t = t(), n.memoizedState = [t, e], t);
}
function Gf(t, e, n) {
  return ln & 21 ? (Qe(n, e) || (n = Kd(), Y.lanes |= n, sn |= n, t.baseState = !0), e) : (t.baseState && (t.baseState = !1, Ee = !0), t.memoizedState = n);
}
function $m(t, e) {
  var n = B;
  B = n !== 0 && 4 > n ? n : 4, t(!0);
  var r = Es.transition;
  Es.transition = {};
  try {
    t(!1), e();
  } finally {
    B = n, Es.transition = r;
  }
}
function Yf() {
  return He().memoizedState;
}
function Qm(t, e, n) {
  var r = bt(t);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Zf(t)) qf(e, n);
  else if (n = xf(t, e, n, r), n !== null) {
    var i = ge();
    $e(n, t, r, i), Kf(n, e, r);
  }
}
function Gm(t, e, n) {
  var r = bt(t), i = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Zf(t)) qf(e, i);
  else {
    var l = t.alternate;
    if (t.lanes === 0 && (l === null || l.lanes === 0) && (l = e.lastRenderedReducer, l !== null)) try {
      var s = e.lastRenderedState, o = l(s, n);
      if (i.hasEagerState = !0, i.eagerState = o, Qe(o, s)) {
        var a = e.interleaved;
        a === null ? (i.next = i, Ea(e)) : (i.next = a.next, a.next = i), e.interleaved = i;
        return;
      }
    } catch {
    } finally {
    }
    n = xf(t, e, i, r), n !== null && (i = ge(), $e(n, t, r, i), Kf(n, e, r));
  }
}
function Zf(t) {
  var e = t.alternate;
  return t === Y || e !== null && e === Y;
}
function qf(t, e) {
  yr = dl = !0;
  var n = t.pending;
  n === null ? e.next = e : (e.next = n.next, n.next = e), t.pending = e;
}
function Kf(t, e, n) {
  if (n & 4194240) {
    var r = e.lanes;
    r &= t.pendingLanes, n |= r, e.lanes = n, la(t, n);
  }
}
var fl = { readContext: ze, useCallback: ce, useContext: ce, useEffect: ce, useImperativeHandle: ce, useInsertionEffect: ce, useLayoutEffect: ce, useMemo: ce, useReducer: ce, useRef: ce, useState: ce, useDebugValue: ce, useDeferredValue: ce, useTransition: ce, useMutableSource: ce, useSyncExternalStore: ce, useId: ce, unstable_isNewReconciler: !1 }, Ym = { readContext: ze, useCallback: function(t, e) {
  return Ye().memoizedState = [t, e === void 0 ? null : e], t;
}, useContext: ze, useEffect: Qu, useImperativeHandle: function(t, e, n) {
  return n = n != null ? n.concat([t]) : null, Li(
    4194308,
    4,
    Vf.bind(null, e, t),
    n
  );
}, useLayoutEffect: function(t, e) {
  return Li(4194308, 4, t, e);
}, useInsertionEffect: function(t, e) {
  return Li(4, 2, t, e);
}, useMemo: function(t, e) {
  var n = Ye();
  return e = e === void 0 ? null : e, t = t(), n.memoizedState = [t, e], t;
}, useReducer: function(t, e, n) {
  var r = Ye();
  return e = n !== void 0 ? n(e) : e, r.memoizedState = r.baseState = e, t = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: t, lastRenderedState: e }, r.queue = t, t = t.dispatch = Qm.bind(null, Y, t), [r.memoizedState, t];
}, useRef: function(t) {
  var e = Ye();
  return t = { current: t }, e.memoizedState = t;
}, useState: $u, useDebugValue: Ta, useDeferredValue: function(t) {
  return Ye().memoizedState = t;
}, useTransition: function() {
  var t = $u(!1), e = t[0];
  return t = $m.bind(null, t[1]), Ye().memoizedState = t, [e, t];
}, useMutableSource: function() {
}, useSyncExternalStore: function(t, e, n) {
  var r = Y, i = Ye();
  if (W) {
    if (n === void 0) throw Error(_(407));
    n = n();
  } else {
    if (n = e(), le === null) throw Error(_(349));
    ln & 30 || Pf(r, e, n);
  }
  i.memoizedState = n;
  var l = { value: n, getSnapshot: e };
  return i.queue = l, Qu(Hf.bind(
    null,
    r,
    l,
    t
  ), [t]), r.flags |= 2048, Ur(9, zf.bind(null, r, l, n, e), void 0, null), n;
}, useId: function() {
  var t = Ye(), e = le.identifierPrefix;
  if (W) {
    var n = it, r = rt;
    n = (r & ~(1 << 32 - We(r) - 1)).toString(32) + n, e = ":" + e + "R" + n, n = Lr++, 0 < n && (e += "H" + n.toString(32)), e += ":";
  } else n = Wm++, e = ":" + e + "r" + n.toString(32) + ":";
  return t.memoizedState = e;
}, unstable_isNewReconciler: !1 }, Zm = {
  readContext: ze,
  useCallback: $f,
  useContext: ze,
  useEffect: Ra,
  useImperativeHandle: Wf,
  useInsertionEffect: Uf,
  useLayoutEffect: jf,
  useMemo: Qf,
  useReducer: ws,
  useRef: Ff,
  useState: function() {
    return ws(Fr);
  },
  useDebugValue: Ta,
  useDeferredValue: function(t) {
    var e = He();
    return Gf(e, te.memoizedState, t);
  },
  useTransition: function() {
    var t = ws(Fr)[0], e = He().memoizedState;
    return [t, e];
  },
  useMutableSource: Mf,
  useSyncExternalStore: Of,
  useId: Yf,
  unstable_isNewReconciler: !1
}, qm = { readContext: ze, useCallback: $f, useContext: ze, useEffect: Ra, useImperativeHandle: Wf, useInsertionEffect: Uf, useLayoutEffect: jf, useMemo: Qf, useReducer: Ss, useRef: Ff, useState: function() {
  return Ss(Fr);
}, useDebugValue: Ta, useDeferredValue: function(t) {
  var e = He();
  return te === null ? e.memoizedState = t : Gf(e, te.memoizedState, t);
}, useTransition: function() {
  var t = Ss(Fr)[0], e = He().memoizedState;
  return [t, e];
}, useMutableSource: Mf, useSyncExternalStore: Of, useId: Yf, unstable_isNewReconciler: !1 };
function Ue(t, e) {
  if (t && t.defaultProps) {
    e = Z({}, e), t = t.defaultProps;
    for (var n in t) e[n] === void 0 && (e[n] = t[n]);
    return e;
  }
  return e;
}
function Eo(t, e, n, r) {
  e = t.memoizedState, n = n(r, e), n = n == null ? e : Z({}, e, n), t.memoizedState = n, t.lanes === 0 && (t.updateQueue.baseState = n);
}
var Ll = { isMounted: function(t) {
  return (t = t._reactInternals) ? dn(t) === t : !1;
}, enqueueSetState: function(t, e, n) {
  t = t._reactInternals;
  var r = ge(), i = bt(t), l = lt(r, i);
  l.payload = e, n != null && (l.callback = n), e = Rt(t, l, i), e !== null && ($e(e, t, i, r), Hi(e, t, i));
}, enqueueReplaceState: function(t, e, n) {
  t = t._reactInternals;
  var r = ge(), i = bt(t), l = lt(r, i);
  l.tag = 1, l.payload = e, n != null && (l.callback = n), e = Rt(t, l, i), e !== null && ($e(e, t, i, r), Hi(e, t, i));
}, enqueueForceUpdate: function(t, e) {
  t = t._reactInternals;
  var n = ge(), r = bt(t), i = lt(n, r);
  i.tag = 2, e != null && (i.callback = e), e = Rt(t, i, r), e !== null && ($e(e, t, r, n), Hi(e, t, r));
} };
function Gu(t, e, n, r, i, l, s) {
  return t = t.stateNode, typeof t.shouldComponentUpdate == "function" ? t.shouldComponentUpdate(r, l, s) : e.prototype && e.prototype.isPureReactComponent ? !Mr(n, r) || !Mr(i, l) : !0;
}
function Xf(t, e, n) {
  var r = !1, i = Ot, l = e.contextType;
  return typeof l == "object" && l !== null ? l = ze(l) : (i = Ae(e) ? nn : pe.current, r = e.contextTypes, l = (r = r != null) ? jn(t, i) : Ot), e = new e(n, l), t.memoizedState = e.state !== null && e.state !== void 0 ? e.state : null, e.updater = Ll, t.stateNode = e, e._reactInternals = t, r && (t = t.stateNode, t.__reactInternalMemoizedUnmaskedChildContext = i, t.__reactInternalMemoizedMaskedChildContext = l), e;
}
function Yu(t, e, n, r) {
  t = e.state, typeof e.componentWillReceiveProps == "function" && e.componentWillReceiveProps(n, r), typeof e.UNSAFE_componentWillReceiveProps == "function" && e.UNSAFE_componentWillReceiveProps(n, r), e.state !== t && Ll.enqueueReplaceState(e, e.state, null);
}
function wo(t, e, n, r) {
  var i = t.stateNode;
  i.props = n, i.state = t.memoizedState, i.refs = {}, wa(t);
  var l = e.contextType;
  typeof l == "object" && l !== null ? i.context = ze(l) : (l = Ae(e) ? nn : pe.current, i.context = jn(t, l)), i.state = t.memoizedState, l = e.getDerivedStateFromProps, typeof l == "function" && (Eo(t, e, l, n), i.state = t.memoizedState), typeof e.getDerivedStateFromProps == "function" || typeof i.getSnapshotBeforeUpdate == "function" || typeof i.UNSAFE_componentWillMount != "function" && typeof i.componentWillMount != "function" || (e = i.state, typeof i.componentWillMount == "function" && i.componentWillMount(), typeof i.UNSAFE_componentWillMount == "function" && i.UNSAFE_componentWillMount(), e !== i.state && Ll.enqueueReplaceState(i, i.state, null), ul(t, n, i, r), i.state = t.memoizedState), typeof i.componentDidMount == "function" && (t.flags |= 4194308);
}
function Qn(t, e) {
  try {
    var n = "", r = e;
    do
      n += Cg(r), r = r.return;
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
var Km = typeof WeakMap == "function" ? WeakMap : Map;
function Jf(t, e, n) {
  n = lt(-1, n), n.tag = 3, n.payload = { element: null };
  var r = e.value;
  return n.callback = function() {
    hl || (hl = !0, No = r), So(t, e);
  }, n;
}
function ep(t, e, n) {
  n = lt(-1, n), n.tag = 3;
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
    So(t, e), typeof r != "function" && (Tt === null ? Tt = /* @__PURE__ */ new Set([this]) : Tt.add(this));
    var s = e.stack;
    this.componentDidCatch(e.value, { componentStack: s !== null ? s : "" });
  }), n;
}
function Zu(t, e, n) {
  var r = t.pingCache;
  if (r === null) {
    r = t.pingCache = new Km();
    var i = /* @__PURE__ */ new Set();
    r.set(e, i);
  } else i = r.get(e), i === void 0 && (i = /* @__PURE__ */ new Set(), r.set(e, i));
  i.has(n) || (i.add(n), t = dv.bind(null, t, e, n), e.then(t, t));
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
  return t.mode & 1 ? (t.flags |= 65536, t.lanes = i, t) : (t === e ? t.flags |= 65536 : (t.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (e = lt(-1, 1), e.tag = 2, Rt(n, e, 1))), n.lanes |= 1), t);
}
var Xm = ft.ReactCurrentOwner, Ee = !1;
function he(t, e, n, r) {
  e.child = t === null ? bf(e, null, n, r) : Wn(e, t.child, n, r);
}
function Xu(t, e, n, r, i) {
  n = n.render;
  var l = e.ref;
  return Pn(e, i), r = ka(t, e, n, r, l, i), n = Da(), t !== null && !Ee ? (e.updateQueue = t.updateQueue, e.flags &= -2053, t.lanes &= ~i, ut(t, e, i)) : (W && n && pa(e), e.flags |= 1, he(t, e, r, i), e.child);
}
function Ju(t, e, n, r, i) {
  if (t === null) {
    var l = n.type;
    return typeof l == "function" && !za(l) && l.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (e.tag = 15, e.type = l, tp(t, e, l, r, i)) : (t = Vi(n.type, null, r, e, e.mode, i), t.ref = e.ref, t.return = e, e.child = t);
  }
  if (l = t.child, !(t.lanes & i)) {
    var s = l.memoizedProps;
    if (n = n.compare, n = n !== null ? n : Mr, n(s, r) && t.ref === e.ref) return ut(t, e, i);
  }
  return e.flags |= 1, t = xt(l, r), t.ref = e.ref, t.return = e, e.child = t;
}
function tp(t, e, n, r, i) {
  if (t !== null) {
    var l = t.memoizedProps;
    if (Mr(l, r) && t.ref === e.ref) if (Ee = !1, e.pendingProps = r = l, (t.lanes & i) !== 0) t.flags & 131072 && (Ee = !0);
    else return e.lanes = t.lanes, ut(t, e, i);
  }
  return Ao(t, e, n, r, i);
}
function np(t, e, n) {
  var r = e.pendingProps, i = r.children, l = t !== null ? t.memoizedState : null;
  if (r.mode === "hidden") if (!(e.mode & 1)) e.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, F(xn, Ce), Ce |= n;
  else {
    if (!(n & 1073741824)) return t = l !== null ? l.baseLanes | n : n, e.lanes = e.childLanes = 1073741824, e.memoizedState = { baseLanes: t, cachePool: null, transitions: null }, e.updateQueue = null, F(xn, Ce), Ce |= t, null;
    e.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = l !== null ? l.baseLanes : n, F(xn, Ce), Ce |= r;
  }
  else l !== null ? (r = l.baseLanes | n, e.memoizedState = null) : r = n, F(xn, Ce), Ce |= r;
  return he(t, e, i, n), e.child;
}
function rp(t, e) {
  var n = e.ref;
  (t === null && n !== null || t !== null && t.ref !== n) && (e.flags |= 512, e.flags |= 2097152);
}
function Ao(t, e, n, r, i) {
  var l = Ae(n) ? nn : pe.current;
  return l = jn(e, l), Pn(e, i), n = ka(t, e, n, r, l, i), r = Da(), t !== null && !Ee ? (e.updateQueue = t.updateQueue, e.flags &= -2053, t.lanes &= ~i, ut(t, e, i)) : (W && r && pa(e), e.flags |= 1, he(t, e, n, i), e.child);
}
function ec(t, e, n, r, i) {
  if (Ae(n)) {
    var l = !0;
    il(e);
  } else l = !1;
  if (Pn(e, i), e.stateNode === null) Fi(t, e), Xf(e, n, r), wo(e, n, r, i), r = !0;
  else if (t === null) {
    var s = e.stateNode, o = e.memoizedProps;
    s.props = o;
    var a = s.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = ze(u) : (u = Ae(n) ? nn : pe.current, u = jn(e, u));
    var c = n.getDerivedStateFromProps, p = typeof c == "function" || typeof s.getSnapshotBeforeUpdate == "function";
    p || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== r || a !== u) && Yu(e, s, r, u), gt = !1;
    var d = e.memoizedState;
    s.state = d, ul(e, r, s, i), a = e.memoizedState, o !== r || d !== a || Se.current || gt ? (typeof c == "function" && (Eo(e, n, c, r), a = e.memoizedState), (o = gt || Gu(e, n, o, r, d, a, u)) ? (p || typeof s.UNSAFE_componentWillMount != "function" && typeof s.componentWillMount != "function" || (typeof s.componentWillMount == "function" && s.componentWillMount(), typeof s.UNSAFE_componentWillMount == "function" && s.UNSAFE_componentWillMount()), typeof s.componentDidMount == "function" && (e.flags |= 4194308)) : (typeof s.componentDidMount == "function" && (e.flags |= 4194308), e.memoizedProps = r, e.memoizedState = a), s.props = r, s.state = a, s.context = u, r = o) : (typeof s.componentDidMount == "function" && (e.flags |= 4194308), r = !1);
  } else {
    s = e.stateNode, Nf(t, e), o = e.memoizedProps, u = e.type === e.elementType ? o : Ue(e.type, o), s.props = u, p = e.pendingProps, d = s.context, a = n.contextType, typeof a == "object" && a !== null ? a = ze(a) : (a = Ae(n) ? nn : pe.current, a = jn(e, a));
    var f = n.getDerivedStateFromProps;
    (c = typeof f == "function" || typeof s.getSnapshotBeforeUpdate == "function") || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (o !== p || d !== a) && Yu(e, s, r, a), gt = !1, d = e.memoizedState, s.state = d, ul(e, r, s, i);
    var v = e.memoizedState;
    o !== p || d !== v || Se.current || gt ? (typeof f == "function" && (Eo(e, n, f, r), v = e.memoizedState), (u = gt || Gu(e, n, u, r, d, v, a) || !1) ? (c || typeof s.UNSAFE_componentWillUpdate != "function" && typeof s.componentWillUpdate != "function" || (typeof s.componentWillUpdate == "function" && s.componentWillUpdate(r, v, a), typeof s.UNSAFE_componentWillUpdate == "function" && s.UNSAFE_componentWillUpdate(r, v, a)), typeof s.componentDidUpdate == "function" && (e.flags |= 4), typeof s.getSnapshotBeforeUpdate == "function" && (e.flags |= 1024)) : (typeof s.componentDidUpdate != "function" || o === t.memoizedProps && d === t.memoizedState || (e.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === t.memoizedProps && d === t.memoizedState || (e.flags |= 1024), e.memoizedProps = r, e.memoizedState = v), s.props = r, s.state = v, s.context = a, r = u) : (typeof s.componentDidUpdate != "function" || o === t.memoizedProps && d === t.memoizedState || (e.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || o === t.memoizedProps && d === t.memoizedState || (e.flags |= 1024), r = !1);
  }
  return _o(t, e, n, r, l, i);
}
function _o(t, e, n, r, i, l) {
  rp(t, e);
  var s = (e.flags & 128) !== 0;
  if (!r && !s) return i && Lu(e, n, !1), ut(t, e, l);
  r = e.stateNode, Xm.current = e;
  var o = s && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return e.flags |= 1, t !== null && s ? (e.child = Wn(e, t.child, null, l), e.child = Wn(e, null, o, l)) : he(t, e, o, l), e.memoizedState = r.state, i && Lu(e, n, !0), e.child;
}
function ip(t) {
  var e = t.stateNode;
  e.pendingContext ? Bu(t, e.pendingContext, e.pendingContext !== e.context) : e.context && Bu(t, e.context, !1), Sa(t, e.containerInfo);
}
function tc(t, e, n, r, i) {
  return Vn(), ga(i), e.flags |= 256, he(t, e, n, r), e.child;
}
var Co = { dehydrated: null, treeContext: null, retryLane: 0 };
function ko(t) {
  return { baseLanes: t, cachePool: null, transitions: null };
}
function lp(t, e, n) {
  var r = e.pendingProps, i = Q.current, l = !1, s = (e.flags & 128) !== 0, o;
  if ((o = s) || (o = t !== null && t.memoizedState === null ? !1 : (i & 2) !== 0), o ? (l = !0, e.flags &= -129) : (t === null || t.memoizedState !== null) && (i |= 1), F(Q, i & 1), t === null)
    return vo(e), t = e.memoizedState, t !== null && (t = t.dehydrated, t !== null) ? (e.mode & 1 ? t.data === "$!" ? e.lanes = 8 : e.lanes = 1073741824 : e.lanes = 1, null) : (s = r.children, t = r.fallback, l ? (r = e.mode, l = e.child, s = { mode: "hidden", children: s }, !(r & 1) && l !== null ? (l.childLanes = 0, l.pendingProps = s) : l = jl(s, r, 0, null), t = tn(t, r, n, null), l.return = e, t.return = e, l.sibling = t, e.child = l, e.child.memoizedState = ko(n), e.memoizedState = Co, t) : ba(e, s));
  if (i = t.memoizedState, i !== null && (o = i.dehydrated, o !== null)) return Jm(t, e, s, r, o, i, n);
  if (l) {
    l = r.fallback, s = e.mode, i = t.child, o = i.sibling;
    var a = { mode: "hidden", children: r.children };
    return !(s & 1) && e.child !== i ? (r = e.child, r.childLanes = 0, r.pendingProps = a, e.deletions = null) : (r = xt(i, a), r.subtreeFlags = i.subtreeFlags & 14680064), o !== null ? l = xt(o, l) : (l = tn(l, s, n, null), l.flags |= 2), l.return = e, r.return = e, r.sibling = l, e.child = r, r = l, l = e.child, s = t.child.memoizedState, s = s === null ? ko(n) : { baseLanes: s.baseLanes | n, cachePool: null, transitions: s.transitions }, l.memoizedState = s, l.childLanes = t.childLanes & ~n, e.memoizedState = Co, r;
  }
  return l = t.child, t = l.sibling, r = xt(l, { mode: "visible", children: r.children }), !(e.mode & 1) && (r.lanes = n), r.return = e, r.sibling = null, t !== null && (n = e.deletions, n === null ? (e.deletions = [t], e.flags |= 16) : n.push(t)), e.child = r, e.memoizedState = null, r;
}
function ba(t, e) {
  return e = jl({ mode: "visible", children: e }, t.mode, 0, null), e.return = t, t.child = e;
}
function Ei(t, e, n, r) {
  return r !== null && ga(r), Wn(e, t.child, null, n), t = ba(e, e.pendingProps.children), t.flags |= 2, e.memoizedState = null, t;
}
function Jm(t, e, n, r, i, l, s) {
  if (n)
    return e.flags & 256 ? (e.flags &= -257, r = As(Error(_(422))), Ei(t, e, s, r)) : e.memoizedState !== null ? (e.child = t.child, e.flags |= 128, null) : (l = r.fallback, i = e.mode, r = jl({ mode: "visible", children: r.children }, i, 0, null), l = tn(l, i, s, null), l.flags |= 2, r.return = e, l.return = e, r.sibling = l, e.child = r, e.mode & 1 && Wn(e, t.child, null, s), e.child.memoizedState = ko(s), e.memoizedState = Co, l);
  if (!(e.mode & 1)) return Ei(t, e, s, null);
  if (i.data === "$!") {
    if (r = i.nextSibling && i.nextSibling.dataset, r) var o = r.dgst;
    return r = o, l = Error(_(419)), r = As(l, r, void 0), Ei(t, e, s, r);
  }
  if (o = (s & t.childLanes) !== 0, Ee || o) {
    if (r = le, r !== null) {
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
      i = i & (r.suspendedLanes | s) ? 0 : i, i !== 0 && i !== l.retryLane && (l.retryLane = i, at(t, i), $e(r, t, i, -1));
    }
    return Pa(), r = As(Error(_(421))), Ei(t, e, s, r);
  }
  return i.data === "$?" ? (e.flags |= 128, e.child = t.child, e = fv.bind(null, t), i._reactRetry = e, null) : (t = l.treeContext, ke = Dt(i.nextSibling), De = e, W = !0, Ve = null, t !== null && (Ne[Ie++] = rt, Ne[Ie++] = it, Ne[Ie++] = rn, rt = t.id, it = t.overflow, rn = e), e = ba(e, r.children), e.flags |= 4096, e);
}
function nc(t, e, n) {
  t.lanes |= e;
  var r = t.alternate;
  r !== null && (r.lanes |= e), yo(t.return, e, n);
}
function _s(t, e, n, r, i) {
  var l = t.memoizedState;
  l === null ? t.memoizedState = { isBackwards: e, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: i } : (l.isBackwards = e, l.rendering = null, l.renderingStartTime = 0, l.last = r, l.tail = n, l.tailMode = i);
}
function sp(t, e, n) {
  var r = e.pendingProps, i = r.revealOrder, l = r.tail;
  if (he(t, e, r.children, n), r = Q.current, r & 2) r = r & 1 | 2, e.flags |= 128;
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
  if (F(Q, r), !(e.mode & 1)) e.memoizedState = null;
  else switch (i) {
    case "forwards":
      for (n = e.child, i = null; n !== null; ) t = n.alternate, t !== null && cl(t) === null && (i = n), n = n.sibling;
      n = i, n === null ? (i = e.child, e.child = null) : (i = n.sibling, n.sibling = null), _s(e, !1, i, n, l);
      break;
    case "backwards":
      for (n = null, i = e.child, e.child = null; i !== null; ) {
        if (t = i.alternate, t !== null && cl(t) === null) {
          e.child = i;
          break;
        }
        t = i.sibling, i.sibling = n, n = i, i = t;
      }
      _s(e, !0, n, null, l);
      break;
    case "together":
      _s(e, !1, null, null, void 0);
      break;
    default:
      e.memoizedState = null;
  }
  return e.child;
}
function Fi(t, e) {
  !(e.mode & 1) && t !== null && (t.alternate = null, e.alternate = null, e.flags |= 2);
}
function ut(t, e, n) {
  if (t !== null && (e.dependencies = t.dependencies), sn |= e.lanes, !(n & e.childLanes)) return null;
  if (t !== null && e.child !== t.child) throw Error(_(153));
  if (e.child !== null) {
    for (t = e.child, n = xt(t, t.pendingProps), e.child = n, n.return = e; t.sibling !== null; ) t = t.sibling, n = n.sibling = xt(t, t.pendingProps), n.return = e;
    n.sibling = null;
  }
  return e.child;
}
function ev(t, e, n) {
  switch (e.tag) {
    case 3:
      ip(e), Vn();
      break;
    case 5:
      If(e);
      break;
    case 1:
      Ae(e.type) && il(e);
      break;
    case 4:
      Sa(e, e.stateNode.containerInfo);
      break;
    case 10:
      var r = e.type._context, i = e.memoizedProps.value;
      F(ol, r._currentValue), r._currentValue = i;
      break;
    case 13:
      if (r = e.memoizedState, r !== null)
        return r.dehydrated !== null ? (F(Q, Q.current & 1), e.flags |= 128, null) : n & e.child.childLanes ? lp(t, e, n) : (F(Q, Q.current & 1), t = ut(t, e, n), t !== null ? t.sibling : null);
      F(Q, Q.current & 1);
      break;
    case 19:
      if (r = (n & e.childLanes) !== 0, t.flags & 128) {
        if (r) return sp(t, e, n);
        e.flags |= 128;
      }
      if (i = e.memoizedState, i !== null && (i.rendering = null, i.tail = null, i.lastEffect = null), F(Q, Q.current), r) break;
      return null;
    case 22:
    case 23:
      return e.lanes = 0, np(t, e, n);
  }
  return ut(t, e, n);
}
var op, Do, ap, up;
op = function(t, e) {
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
Do = function() {
};
ap = function(t, e, n, r) {
  var i = t.memoizedProps;
  if (i !== r) {
    t = e.stateNode, Xt(Xe.current);
    var l = null;
    switch (n) {
      case "input":
        i = Gs(t, i), r = Gs(t, r), l = [];
        break;
      case "select":
        i = Z({}, i, { value: void 0 }), r = Z({}, r, { value: void 0 }), l = [];
        break;
      case "textarea":
        i = qs(t, i), r = qs(t, r), l = [];
        break;
      default:
        typeof i.onClick != "function" && typeof r.onClick == "function" && (t.onclick = nl);
    }
    Xs(n, r);
    var s;
    n = null;
    for (u in i) if (!r.hasOwnProperty(u) && i.hasOwnProperty(u) && i[u] != null) if (u === "style") {
      var o = i[u];
      for (s in o) o.hasOwnProperty(s) && (n || (n = {}), n[s] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (Dr.hasOwnProperty(u) ? l || (l = []) : (l = l || []).push(u, null));
    for (u in r) {
      var a = r[u];
      if (o = i != null ? i[u] : void 0, r.hasOwnProperty(u) && a !== o && (a != null || o != null)) if (u === "style") if (o) {
        for (s in o) !o.hasOwnProperty(s) || a && a.hasOwnProperty(s) || (n || (n = {}), n[s] = "");
        for (s in a) a.hasOwnProperty(s) && o[s] !== a[s] && (n || (n = {}), n[s] = a[s]);
      } else n || (l || (l = []), l.push(
        u,
        n
      )), n = a;
      else u === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, o = o ? o.__html : void 0, a != null && o !== a && (l = l || []).push(u, a)) : u === "children" ? typeof a != "string" && typeof a != "number" || (l = l || []).push(u, "" + a) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (Dr.hasOwnProperty(u) ? (a != null && u === "onScroll" && U("scroll", t), l || o === a || (l = [])) : (l = l || []).push(u, a));
    }
    n && (l = l || []).push("style", n);
    var u = l;
    (e.updateQueue = u) && (e.flags |= 4);
  }
};
up = function(t, e, n, r) {
  n !== r && (e.flags |= 4);
};
function or(t, e) {
  if (!W) switch (t.tailMode) {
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
function de(t) {
  var e = t.alternate !== null && t.alternate.child === t.child, n = 0, r = 0;
  if (e) for (var i = t.child; i !== null; ) n |= i.lanes | i.childLanes, r |= i.subtreeFlags & 14680064, r |= i.flags & 14680064, i.return = t, i = i.sibling;
  else for (i = t.child; i !== null; ) n |= i.lanes | i.childLanes, r |= i.subtreeFlags, r |= i.flags, i.return = t, i = i.sibling;
  return t.subtreeFlags |= r, t.childLanes = n, e;
}
function tv(t, e, n) {
  var r = e.pendingProps;
  switch (ha(e), e.tag) {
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
      return de(e), null;
    case 1:
      return Ae(e.type) && rl(), de(e), null;
    case 3:
      return r = e.stateNode, $n(), j(Se), j(pe), _a(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (t === null || t.child === null) && (vi(e) ? e.flags |= 4 : t === null || t.memoizedState.isDehydrated && !(e.flags & 256) || (e.flags |= 1024, Ve !== null && (Oo(Ve), Ve = null))), Do(t, e), de(e), null;
    case 5:
      Aa(e);
      var i = Xt(Br.current);
      if (n = e.type, t !== null && e.stateNode != null) ap(t, e, n, r, i), t.ref !== e.ref && (e.flags |= 512, e.flags |= 2097152);
      else {
        if (!r) {
          if (e.stateNode === null) throw Error(_(166));
          return de(e), null;
        }
        if (t = Xt(Xe.current), vi(e)) {
          r = e.stateNode, n = e.type;
          var l = e.memoizedProps;
          switch (r[qe] = e, r[zr] = l, t = (e.mode & 1) !== 0, n) {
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
              for (i = 0; i < fr.length; i++) U(fr[i], r);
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
              pu(r, l), U("invalid", r);
          }
          Xs(n, l), i = null;
          for (var s in l) if (l.hasOwnProperty(s)) {
            var o = l[s];
            s === "children" ? typeof o == "string" ? r.textContent !== o && (l.suppressHydrationWarning !== !0 && mi(r.textContent, o, t), i = ["children", o]) : typeof o == "number" && r.textContent !== "" + o && (l.suppressHydrationWarning !== !0 && mi(
              r.textContent,
              o,
              t
            ), i = ["children", "" + o]) : Dr.hasOwnProperty(s) && o != null && s === "onScroll" && U("scroll", r);
          }
          switch (n) {
            case "input":
              ai(r), fu(r, l, !0);
              break;
            case "textarea":
              ai(r), hu(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof l.onClick == "function" && (r.onclick = nl);
          }
          r = i, e.updateQueue = r, r !== null && (e.flags |= 4);
        } else {
          s = i.nodeType === 9 ? i : i.ownerDocument, t === "http://www.w3.org/1999/xhtml" && (t = zd(n)), t === "http://www.w3.org/1999/xhtml" ? n === "script" ? (t = s.createElement("div"), t.innerHTML = "<script><\/script>", t = t.removeChild(t.firstChild)) : typeof r.is == "string" ? t = s.createElement(n, { is: r.is }) : (t = s.createElement(n), n === "select" && (s = t, r.multiple ? s.multiple = !0 : r.size && (s.size = r.size))) : t = s.createElementNS(t, n), t[qe] = e, t[zr] = r, op(t, e, !1, !1), e.stateNode = t;
          e: {
            switch (s = Js(n, r), n) {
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
                for (i = 0; i < fr.length; i++) U(fr[i], t);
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
                du(t, r), i = Gs(t, r), U("invalid", t);
                break;
              case "option":
                i = r;
                break;
              case "select":
                t._wrapperState = { wasMultiple: !!r.multiple }, i = Z({}, r, { value: void 0 }), U("invalid", t);
                break;
              case "textarea":
                pu(t, r), i = qs(t, r), U("invalid", t);
                break;
              default:
                i = r;
            }
            Xs(n, i), o = i;
            for (l in o) if (o.hasOwnProperty(l)) {
              var a = o[l];
              l === "style" ? Ld(t, a) : l === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, a != null && Hd(t, a)) : l === "children" ? typeof a == "string" ? (n !== "textarea" || a !== "") && Rr(t, a) : typeof a == "number" && Rr(t, "" + a) : l !== "suppressContentEditableWarning" && l !== "suppressHydrationWarning" && l !== "autoFocus" && (Dr.hasOwnProperty(l) ? a != null && l === "onScroll" && U("scroll", t) : a != null && Jo(t, l, a, s));
            }
            switch (n) {
              case "input":
                ai(t), fu(t, r, !1);
                break;
              case "textarea":
                ai(t), hu(t);
                break;
              case "option":
                r.value != null && t.setAttribute("value", "" + Mt(r.value));
                break;
              case "select":
                t.multiple = !!r.multiple, l = r.value, l != null ? Nn(t, !!r.multiple, l, !1) : r.defaultValue != null && Nn(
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
      return de(e), null;
    case 6:
      if (t && e.stateNode != null) up(t, e, t.memoizedProps, r);
      else {
        if (typeof r != "string" && e.stateNode === null) throw Error(_(166));
        if (n = Xt(Br.current), Xt(Xe.current), vi(e)) {
          if (r = e.stateNode, n = e.memoizedProps, r[qe] = e, (l = r.nodeValue !== n) && (t = De, t !== null)) switch (t.tag) {
            case 3:
              mi(r.nodeValue, n, (t.mode & 1) !== 0);
              break;
            case 5:
              t.memoizedProps.suppressHydrationWarning !== !0 && mi(r.nodeValue, n, (t.mode & 1) !== 0);
          }
          l && (e.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[qe] = e, e.stateNode = r;
      }
      return de(e), null;
    case 13:
      if (j(Q), r = e.memoizedState, t === null || t.memoizedState !== null && t.memoizedState.dehydrated !== null) {
        if (W && ke !== null && e.mode & 1 && !(e.flags & 128)) Rf(), Vn(), e.flags |= 98560, l = !1;
        else if (l = vi(e), r !== null && r.dehydrated !== null) {
          if (t === null) {
            if (!l) throw Error(_(318));
            if (l = e.memoizedState, l = l !== null ? l.dehydrated : null, !l) throw Error(_(317));
            l[qe] = e;
          } else Vn(), !(e.flags & 128) && (e.memoizedState = null), e.flags |= 4;
          de(e), l = !1;
        } else Ve !== null && (Oo(Ve), Ve = null), l = !0;
        if (!l) return e.flags & 65536 ? e : null;
      }
      return e.flags & 128 ? (e.lanes = n, e) : (r = r !== null, r !== (t !== null && t.memoizedState !== null) && r && (e.child.flags |= 8192, e.mode & 1 && (t === null || Q.current & 1 ? ne === 0 && (ne = 3) : Pa())), e.updateQueue !== null && (e.flags |= 4), de(e), null);
    case 4:
      return $n(), Do(t, e), t === null && Or(e.stateNode.containerInfo), de(e), null;
    case 10:
      return ya(e.type._context), de(e), null;
    case 17:
      return Ae(e.type) && rl(), de(e), null;
    case 19:
      if (j(Q), l = e.memoizedState, l === null) return de(e), null;
      if (r = (e.flags & 128) !== 0, s = l.rendering, s === null) if (r) or(l, !1);
      else {
        if (ne !== 0 || t !== null && t.flags & 128) for (t = e.child; t !== null; ) {
          if (s = cl(t), s !== null) {
            for (e.flags |= 128, or(l, !1), r = s.updateQueue, r !== null && (e.updateQueue = r, e.flags |= 4), e.subtreeFlags = 0, r = n, n = e.child; n !== null; ) l = n, t = r, l.flags &= 14680066, s = l.alternate, s === null ? (l.childLanes = 0, l.lanes = t, l.child = null, l.subtreeFlags = 0, l.memoizedProps = null, l.memoizedState = null, l.updateQueue = null, l.dependencies = null, l.stateNode = null) : (l.childLanes = s.childLanes, l.lanes = s.lanes, l.child = s.child, l.subtreeFlags = 0, l.deletions = null, l.memoizedProps = s.memoizedProps, l.memoizedState = s.memoizedState, l.updateQueue = s.updateQueue, l.type = s.type, t = s.dependencies, l.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }), n = n.sibling;
            return F(Q, Q.current & 1 | 2), e.child;
          }
          t = t.sibling;
        }
        l.tail !== null && X() > Gn && (e.flags |= 128, r = !0, or(l, !1), e.lanes = 4194304);
      }
      else {
        if (!r) if (t = cl(s), t !== null) {
          if (e.flags |= 128, r = !0, n = t.updateQueue, n !== null && (e.updateQueue = n, e.flags |= 4), or(l, !0), l.tail === null && l.tailMode === "hidden" && !s.alternate && !W) return de(e), null;
        } else 2 * X() - l.renderingStartTime > Gn && n !== 1073741824 && (e.flags |= 128, r = !0, or(l, !1), e.lanes = 4194304);
        l.isBackwards ? (s.sibling = e.child, e.child = s) : (n = l.last, n !== null ? n.sibling = s : e.child = s, l.last = s);
      }
      return l.tail !== null ? (e = l.tail, l.rendering = e, l.tail = e.sibling, l.renderingStartTime = X(), e.sibling = null, n = Q.current, F(Q, r ? n & 1 | 2 : n & 1), e) : (de(e), null);
    case 22:
    case 23:
      return Oa(), r = e.memoizedState !== null, t !== null && t.memoizedState !== null !== r && (e.flags |= 8192), r && e.mode & 1 ? Ce & 1073741824 && (de(e), e.subtreeFlags & 6 && (e.flags |= 8192)) : de(e), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(_(156, e.tag));
}
function nv(t, e) {
  switch (ha(e), e.tag) {
    case 1:
      return Ae(e.type) && rl(), t = e.flags, t & 65536 ? (e.flags = t & -65537 | 128, e) : null;
    case 3:
      return $n(), j(Se), j(pe), _a(), t = e.flags, t & 65536 && !(t & 128) ? (e.flags = t & -65537 | 128, e) : null;
    case 5:
      return Aa(e), null;
    case 13:
      if (j(Q), t = e.memoizedState, t !== null && t.dehydrated !== null) {
        if (e.alternate === null) throw Error(_(340));
        Vn();
      }
      return t = e.flags, t & 65536 ? (e.flags = t & -65537 | 128, e) : null;
    case 19:
      return j(Q), null;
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
var wi = !1, fe = !1, rv = typeof WeakSet == "function" ? WeakSet : Set, T = null;
function bn(t, e) {
  var n = t.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    q(t, e, r);
  }
  else n.current = null;
}
function Ro(t, e, n) {
  try {
    n();
  } catch (r) {
    q(t, e, r);
  }
}
var rc = !1;
function iv(t, e) {
  if (uo = Ji, t = hf(), fa(t)) {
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
        var s = 0, o = -1, a = -1, u = 0, c = 0, p = t, d = null;
        t: for (; ; ) {
          for (var f; p !== n || i !== 0 && p.nodeType !== 3 || (o = s + i), p !== l || r !== 0 && p.nodeType !== 3 || (a = s + r), p.nodeType === 3 && (s += p.nodeValue.length), (f = p.firstChild) !== null; )
            d = p, p = f;
          for (; ; ) {
            if (p === t) break t;
            if (d === n && ++u === i && (o = s), d === l && ++c === r && (a = s), (f = p.nextSibling) !== null) break;
            p = d, d = p.parentNode;
          }
          p = f;
        }
        n = o === -1 || a === -1 ? null : { start: o, end: a };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (co = { focusedElem: t, selectionRange: n }, Ji = !1, T = e; T !== null; ) if (e = T, t = e.child, (e.subtreeFlags & 1028) !== 0 && t !== null) t.return = e, T = t;
  else for (; T !== null; ) {
    e = T;
    try {
      var v = e.alternate;
      if (e.flags & 1024) switch (e.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (v !== null) {
            var E = v.memoizedProps, A = v.memoizedState, h = e.stateNode, g = h.getSnapshotBeforeUpdate(e.elementType === e.type ? E : Ue(e.type, E), A);
            h.__reactInternalSnapshotBeforeUpdate = g;
          }
          break;
        case 3:
          var m = e.stateNode.containerInfo;
          m.nodeType === 1 ? m.textContent = "" : m.nodeType === 9 && m.documentElement && m.removeChild(m.documentElement);
          break;
        case 5:
        case 6:
        case 4:
        case 17:
          break;
        default:
          throw Error(_(163));
      }
    } catch (S) {
      q(e, e.return, S);
    }
    if (t = e.sibling, t !== null) {
      t.return = e.return, T = t;
      break;
    }
    T = e.return;
  }
  return v = rc, rc = !1, v;
}
function Er(t, e, n) {
  var r = e.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var i = r = r.next;
    do {
      if ((i.tag & t) === t) {
        var l = i.destroy;
        i.destroy = void 0, l !== void 0 && Ro(e, n, l);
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
function cp(t) {
  var e = t.alternate;
  e !== null && (t.alternate = null, cp(e)), t.child = null, t.deletions = null, t.sibling = null, t.tag === 5 && (e = t.stateNode, e !== null && (delete e[qe], delete e[zr], delete e[ho], delete e[Fm], delete e[Um])), t.stateNode = null, t.return = null, t.dependencies = null, t.memoizedProps = null, t.memoizedState = null, t.pendingProps = null, t.stateNode = null, t.updateQueue = null;
}
function dp(t) {
  return t.tag === 5 || t.tag === 3 || t.tag === 4;
}
function ic(t) {
  e: for (; ; ) {
    for (; t.sibling === null; ) {
      if (t.return === null || dp(t.return)) return null;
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
function xo(t, e, n) {
  var r = t.tag;
  if (r === 5 || r === 6) t = t.stateNode, e ? n.insertBefore(t, e) : n.appendChild(t);
  else if (r !== 4 && (t = t.child, t !== null)) for (xo(t, e, n), t = t.sibling; t !== null; ) xo(t, e, n), t = t.sibling;
}
var oe = null, je = !1;
function pt(t, e, n) {
  for (n = n.child; n !== null; ) fp(t, e, n), n = n.sibling;
}
function fp(t, e, n) {
  if (Ke && typeof Ke.onCommitFiberUnmount == "function") try {
    Ke.onCommitFiberUnmount(Il, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      fe || bn(n, e);
    case 6:
      var r = oe, i = je;
      oe = null, pt(t, e, n), oe = r, je = i, oe !== null && (je ? (t = oe, n = n.stateNode, t.nodeType === 8 ? t.parentNode.removeChild(n) : t.removeChild(n)) : oe.removeChild(n.stateNode));
      break;
    case 18:
      oe !== null && (je ? (t = oe, n = n.stateNode, t.nodeType === 8 ? ms(t.parentNode, n) : t.nodeType === 1 && ms(t, n), Nr(t)) : ms(oe, n.stateNode));
      break;
    case 4:
      r = oe, i = je, oe = n.stateNode.containerInfo, je = !0, pt(t, e, n), oe = r, je = i;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!fe && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        i = r = r.next;
        do {
          var l = i, s = l.destroy;
          l = l.tag, s !== void 0 && (l & 2 || l & 4) && Ro(n, e, s), i = i.next;
        } while (i !== r);
      }
      pt(t, e, n);
      break;
    case 1:
      if (!fe && (bn(n, e), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (o) {
        q(n, e, o);
      }
      pt(t, e, n);
      break;
    case 21:
      pt(t, e, n);
      break;
    case 22:
      n.mode & 1 ? (fe = (r = fe) || n.memoizedState !== null, pt(t, e, n), fe = r) : pt(t, e, n);
      break;
    default:
      pt(t, e, n);
  }
}
function lc(t) {
  var e = t.updateQueue;
  if (e !== null) {
    t.updateQueue = null;
    var n = t.stateNode;
    n === null && (n = t.stateNode = new rv()), e.forEach(function(r) {
      var i = pv.bind(null, t, r);
      n.has(r) || (n.add(r), r.then(i, i));
    });
  }
}
function Fe(t, e) {
  var n = e.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var i = n[r];
    try {
      var l = t, s = e, o = s;
      e: for (; o !== null; ) {
        switch (o.tag) {
          case 5:
            oe = o.stateNode, je = !1;
            break e;
          case 3:
            oe = o.stateNode.containerInfo, je = !0;
            break e;
          case 4:
            oe = o.stateNode.containerInfo, je = !0;
            break e;
        }
        o = o.return;
      }
      if (oe === null) throw Error(_(160));
      fp(l, s, i), oe = null, je = !1;
      var a = i.alternate;
      a !== null && (a.return = null), i.return = null;
    } catch (u) {
      q(i, e, u);
    }
  }
  if (e.subtreeFlags & 12854) for (e = e.child; e !== null; ) pp(e, t), e = e.sibling;
}
function pp(t, e) {
  var n = t.alternate, r = t.flags;
  switch (t.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (Fe(e, t), Ge(t), r & 4) {
        try {
          Er(3, t, t.return), Fl(3, t);
        } catch (E) {
          q(t, t.return, E);
        }
        try {
          Er(5, t, t.return);
        } catch (E) {
          q(t, t.return, E);
        }
      }
      break;
    case 1:
      Fe(e, t), Ge(t), r & 512 && n !== null && bn(n, n.return);
      break;
    case 5:
      if (Fe(e, t), Ge(t), r & 512 && n !== null && bn(n, n.return), t.flags & 32) {
        var i = t.stateNode;
        try {
          Rr(i, "");
        } catch (E) {
          q(t, t.return, E);
        }
      }
      if (r & 4 && (i = t.stateNode, i != null)) {
        var l = t.memoizedProps, s = n !== null ? n.memoizedProps : l, o = t.type, a = t.updateQueue;
        if (t.updateQueue = null, a !== null) try {
          o === "input" && l.type === "radio" && l.name != null && Od(i, l), Js(o, s);
          var u = Js(o, l);
          for (s = 0; s < a.length; s += 2) {
            var c = a[s], p = a[s + 1];
            c === "style" ? Ld(i, p) : c === "dangerouslySetInnerHTML" ? Hd(i, p) : c === "children" ? Rr(i, p) : Jo(i, c, p, u);
          }
          switch (o) {
            case "input":
              Ys(i, l);
              break;
            case "textarea":
              Pd(i, l);
              break;
            case "select":
              var d = i._wrapperState.wasMultiple;
              i._wrapperState.wasMultiple = !!l.multiple;
              var f = l.value;
              f != null ? Nn(i, !!l.multiple, f, !1) : d !== !!l.multiple && (l.defaultValue != null ? Nn(
                i,
                !!l.multiple,
                l.defaultValue,
                !0
              ) : Nn(i, !!l.multiple, l.multiple ? [] : "", !1));
          }
          i[zr] = l;
        } catch (E) {
          q(t, t.return, E);
        }
      }
      break;
    case 6:
      if (Fe(e, t), Ge(t), r & 4) {
        if (t.stateNode === null) throw Error(_(162));
        i = t.stateNode, l = t.memoizedProps;
        try {
          i.nodeValue = l;
        } catch (E) {
          q(t, t.return, E);
        }
      }
      break;
    case 3:
      if (Fe(e, t), Ge(t), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        Nr(e.containerInfo);
      } catch (E) {
        q(t, t.return, E);
      }
      break;
    case 4:
      Fe(e, t), Ge(t);
      break;
    case 13:
      Fe(e, t), Ge(t), i = t.child, i.flags & 8192 && (l = i.memoizedState !== null, i.stateNode.isHidden = l, !l || i.alternate !== null && i.alternate.memoizedState !== null || (Ia = X())), r & 4 && lc(t);
      break;
    case 22:
      if (c = n !== null && n.memoizedState !== null, t.mode & 1 ? (fe = (u = fe) || c, Fe(e, t), fe = u) : Fe(e, t), Ge(t), r & 8192) {
        if (u = t.memoizedState !== null, (t.stateNode.isHidden = u) && !c && t.mode & 1) for (T = t, c = t.child; c !== null; ) {
          for (p = T = c; T !== null; ) {
            switch (d = T, f = d.child, d.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                Er(4, d, d.return);
                break;
              case 1:
                bn(d, d.return);
                var v = d.stateNode;
                if (typeof v.componentWillUnmount == "function") {
                  r = d, n = d.return;
                  try {
                    e = r, v.props = e.memoizedProps, v.state = e.memoizedState, v.componentWillUnmount();
                  } catch (E) {
                    q(r, n, E);
                  }
                }
                break;
              case 5:
                bn(d, d.return);
                break;
              case 22:
                if (d.memoizedState !== null) {
                  oc(p);
                  continue;
                }
            }
            f !== null ? (f.return = d, T = f) : oc(p);
          }
          c = c.sibling;
        }
        e: for (c = null, p = t; ; ) {
          if (p.tag === 5) {
            if (c === null) {
              c = p;
              try {
                i = p.stateNode, u ? (l = i.style, typeof l.setProperty == "function" ? l.setProperty("display", "none", "important") : l.display = "none") : (o = p.stateNode, a = p.memoizedProps.style, s = a != null && a.hasOwnProperty("display") ? a.display : null, o.style.display = Bd("display", s));
              } catch (E) {
                q(t, t.return, E);
              }
            }
          } else if (p.tag === 6) {
            if (c === null) try {
              p.stateNode.nodeValue = u ? "" : p.memoizedProps;
            } catch (E) {
              q(t, t.return, E);
            }
          } else if ((p.tag !== 22 && p.tag !== 23 || p.memoizedState === null || p === t) && p.child !== null) {
            p.child.return = p, p = p.child;
            continue;
          }
          if (p === t) break e;
          for (; p.sibling === null; ) {
            if (p.return === null || p.return === t) break e;
            c === p && (c = null), p = p.return;
          }
          c === p && (c = null), p.sibling.return = p.return, p = p.sibling;
        }
      }
      break;
    case 19:
      Fe(e, t), Ge(t), r & 4 && lc(t);
      break;
    case 21:
      break;
    default:
      Fe(
        e,
        t
      ), Ge(t);
  }
}
function Ge(t) {
  var e = t.flags;
  if (e & 2) {
    try {
      e: {
        for (var n = t.return; n !== null; ) {
          if (dp(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(_(160));
      }
      switch (r.tag) {
        case 5:
          var i = r.stateNode;
          r.flags & 32 && (Rr(i, ""), r.flags &= -33);
          var l = ic(t);
          xo(t, l, i);
          break;
        case 3:
        case 4:
          var s = r.stateNode.containerInfo, o = ic(t);
          bo(t, o, s);
          break;
        default:
          throw Error(_(161));
      }
    } catch (a) {
      q(t, t.return, a);
    }
    t.flags &= -3;
  }
  e & 4096 && (t.flags &= -4097);
}
function lv(t, e, n) {
  T = t, hp(t);
}
function hp(t, e, n) {
  for (var r = (t.mode & 1) !== 0; T !== null; ) {
    var i = T, l = i.child;
    if (i.tag === 22 && r) {
      var s = i.memoizedState !== null || wi;
      if (!s) {
        var o = i.alternate, a = o !== null && o.memoizedState !== null || fe;
        o = wi;
        var u = fe;
        if (wi = s, (fe = a) && !u) for (T = i; T !== null; ) s = T, a = s.child, s.tag === 22 && s.memoizedState !== null ? ac(i) : a !== null ? (a.return = s, T = a) : ac(i);
        for (; l !== null; ) T = l, hp(l), l = l.sibling;
        T = i, wi = o, fe = u;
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
            fe || Fl(5, e);
            break;
          case 1:
            var r = e.stateNode;
            if (e.flags & 4 && !fe) if (n === null) r.componentDidMount();
            else {
              var i = e.elementType === e.type ? n.memoizedProps : Ue(e.type, n.memoizedProps);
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
                  var p = c.dehydrated;
                  p !== null && Nr(p);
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
        fe || e.flags & 512 && To(e);
      } catch (d) {
        q(e, e.return, d);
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
            q(e, n, a);
          }
          break;
        case 1:
          var r = e.stateNode;
          if (typeof r.componentDidMount == "function") {
            var i = e.return;
            try {
              r.componentDidMount();
            } catch (a) {
              q(e, i, a);
            }
          }
          var l = e.return;
          try {
            To(e);
          } catch (a) {
            q(e, l, a);
          }
          break;
        case 5:
          var s = e.return;
          try {
            To(e);
          } catch (a) {
            q(e, s, a);
          }
      }
    } catch (a) {
      q(e, e.return, a);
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
var sv = Math.ceil, pl = ft.ReactCurrentDispatcher, xa = ft.ReactCurrentOwner, Pe = ft.ReactCurrentBatchConfig, z = 0, le = null, J = null, ae = 0, Ce = 0, xn = Bt(0), ne = 0, jr = null, sn = 0, Ul = 0, Na = 0, wr = null, ye = null, Ia = 0, Gn = 1 / 0, et = null, hl = !1, No = null, Tt = null, Si = !1, Et = null, gl = 0, Sr = 0, Io = null, Ui = -1, ji = 0;
function ge() {
  return z & 6 ? X() : Ui !== -1 ? Ui : Ui = X();
}
function bt(t) {
  return t.mode & 1 ? z & 2 && ae !== 0 ? ae & -ae : Vm.transition !== null ? (ji === 0 && (ji = Kd()), ji) : (t = B, t !== 0 || (t = window.event, t = t === void 0 ? 16 : lf(t.type)), t) : 1;
}
function $e(t, e, n, r) {
  if (50 < Sr) throw Sr = 0, Io = null, Error(_(185));
  Zr(t, n, r), (!(z & 2) || t !== le) && (t === le && (!(z & 2) && (Ul |= n), ne === 4 && vt(t, ae)), _e(t, r), n === 1 && z === 0 && !(e.mode & 1) && (Gn = X() + 500, Hl && Lt()));
}
function _e(t, e) {
  var n = t.callbackNode;
  Vg(t, e);
  var r = Xi(t, t === le ? ae : 0);
  if (r === 0) n !== null && vu(n), t.callbackNode = null, t.callbackPriority = 0;
  else if (e = r & -r, t.callbackPriority !== e) {
    if (n != null && vu(n), e === 1) t.tag === 0 ? jm(uc.bind(null, t)) : Cf(uc.bind(null, t)), Bm(function() {
      !(z & 6) && Lt();
    }), n = null;
    else {
      switch (Xd(r)) {
        case 1:
          n = ia;
          break;
        case 4:
          n = Zd;
          break;
        case 16:
          n = Ki;
          break;
        case 536870912:
          n = qd;
          break;
        default:
          n = Ki;
      }
      n = Ap(n, gp.bind(null, t));
    }
    t.callbackPriority = e, t.callbackNode = n;
  }
}
function gp(t, e) {
  if (Ui = -1, ji = 0, z & 6) throw Error(_(327));
  var n = t.callbackNode;
  if (zn() && t.callbackNode !== n) return null;
  var r = Xi(t, t === le ? ae : 0);
  if (r === 0) return null;
  if (r & 30 || r & t.expiredLanes || e) e = ml(t, r);
  else {
    e = r;
    var i = z;
    z |= 2;
    var l = vp();
    (le !== t || ae !== e) && (et = null, Gn = X() + 500, en(t, e));
    do
      try {
        uv();
        break;
      } catch (o) {
        mp(t, o);
      }
    while (!0);
    va(), pl.current = l, z = i, J !== null ? e = 0 : (le = null, ae = 0, e = ne);
  }
  if (e !== 0) {
    if (e === 2 && (i = io(t), i !== 0 && (r = i, e = Mo(t, i))), e === 1) throw n = jr, en(t, 0), vt(t, r), _e(t, X()), n;
    if (e === 6) vt(t, r);
    else {
      if (i = t.current.alternate, !(r & 30) && !ov(i) && (e = ml(t, r), e === 2 && (l = io(t), l !== 0 && (r = l, e = Mo(t, l))), e === 1)) throw n = jr, en(t, 0), vt(t, r), _e(t, X()), n;
      switch (t.finishedWork = i, t.finishedLanes = r, e) {
        case 0:
        case 1:
          throw Error(_(345));
        case 2:
          Qt(t, ye, et);
          break;
        case 3:
          if (vt(t, r), (r & 130023424) === r && (e = Ia + 500 - X(), 10 < e)) {
            if (Xi(t, 0) !== 0) break;
            if (i = t.suspendedLanes, (i & r) !== r) {
              ge(), t.pingedLanes |= t.suspendedLanes & i;
              break;
            }
            t.timeoutHandle = po(Qt.bind(null, t, ye, et), e);
            break;
          }
          Qt(t, ye, et);
          break;
        case 4:
          if (vt(t, r), (r & 4194240) === r) break;
          for (e = t.eventTimes, i = -1; 0 < r; ) {
            var s = 31 - We(r);
            l = 1 << s, s = e[s], s > i && (i = s), r &= ~l;
          }
          if (r = i, r = X() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * sv(r / 1960)) - r, 10 < r) {
            t.timeoutHandle = po(Qt.bind(null, t, ye, et), r);
            break;
          }
          Qt(t, ye, et);
          break;
        case 5:
          Qt(t, ye, et);
          break;
        default:
          throw Error(_(329));
      }
    }
  }
  return _e(t, X()), t.callbackNode === n ? gp.bind(null, t) : null;
}
function Mo(t, e) {
  var n = wr;
  return t.current.memoizedState.isDehydrated && (en(t, e).flags |= 256), t = ml(t, e), t !== 2 && (e = ye, ye = n, e !== null && Oo(e)), t;
}
function Oo(t) {
  ye === null ? ye = t : ye.push.apply(ye, t);
}
function ov(t) {
  for (var e = t; ; ) {
    if (e.flags & 16384) {
      var n = e.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var i = n[r], l = i.getSnapshot;
        i = i.value;
        try {
          if (!Qe(l(), i)) return !1;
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
function vt(t, e) {
  for (e &= ~Na, e &= ~Ul, t.suspendedLanes |= e, t.pingedLanes &= ~e, t = t.expirationTimes; 0 < e; ) {
    var n = 31 - We(e), r = 1 << n;
    t[n] = -1, e &= ~r;
  }
}
function uc(t) {
  if (z & 6) throw Error(_(327));
  zn();
  var e = Xi(t, 0);
  if (!(e & 1)) return _e(t, X()), null;
  var n = ml(t, e);
  if (t.tag !== 0 && n === 2) {
    var r = io(t);
    r !== 0 && (e = r, n = Mo(t, r));
  }
  if (n === 1) throw n = jr, en(t, 0), vt(t, e), _e(t, X()), n;
  if (n === 6) throw Error(_(345));
  return t.finishedWork = t.current.alternate, t.finishedLanes = e, Qt(t, ye, et), _e(t, X()), null;
}
function Ma(t, e) {
  var n = z;
  z |= 1;
  try {
    return t(e);
  } finally {
    z = n, z === 0 && (Gn = X() + 500, Hl && Lt());
  }
}
function on(t) {
  Et !== null && Et.tag === 0 && !(z & 6) && zn();
  var e = z;
  z |= 1;
  var n = Pe.transition, r = B;
  try {
    if (Pe.transition = null, B = 1, t) return t();
  } finally {
    B = r, Pe.transition = n, z = e, !(z & 6) && Lt();
  }
}
function Oa() {
  Ce = xn.current, j(xn);
}
function en(t, e) {
  t.finishedWork = null, t.finishedLanes = 0;
  var n = t.timeoutHandle;
  if (n !== -1 && (t.timeoutHandle = -1, Hm(n)), J !== null) for (n = J.return; n !== null; ) {
    var r = n;
    switch (ha(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && rl();
        break;
      case 3:
        $n(), j(Se), j(pe), _a();
        break;
      case 5:
        Aa(r);
        break;
      case 4:
        $n();
        break;
      case 13:
        j(Q);
        break;
      case 19:
        j(Q);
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
  if (le = t, J = t = xt(t.current, null), ae = Ce = e, ne = 0, jr = null, Na = Ul = sn = 0, ye = wr = null, Kt !== null) {
    for (e = 0; e < Kt.length; e++) if (n = Kt[e], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var i = r.next, l = n.pending;
      if (l !== null) {
        var s = l.next;
        l.next = i, r.next = s;
      }
      n.pending = r;
    }
    Kt = null;
  }
  return t;
}
function mp(t, e) {
  do {
    var n = J;
    try {
      if (va(), Bi.current = fl, dl) {
        for (var r = Y.memoizedState; r !== null; ) {
          var i = r.queue;
          i !== null && (i.pending = null), r = r.next;
        }
        dl = !1;
      }
      if (ln = 0, ie = te = Y = null, yr = !1, Lr = 0, xa.current = null, n === null || n.return === null) {
        ne = 1, jr = e, J = null;
        break;
      }
      e: {
        var l = t, s = n.return, o = n, a = e;
        if (e = ae, o.flags |= 32768, a !== null && typeof a == "object" && typeof a.then == "function") {
          var u = a, c = o, p = c.tag;
          if (!(c.mode & 1) && (p === 0 || p === 11 || p === 15)) {
            var d = c.alternate;
            d ? (c.updateQueue = d.updateQueue, c.memoizedState = d.memoizedState, c.lanes = d.lanes) : (c.updateQueue = null, c.memoizedState = null);
          }
          var f = qu(s);
          if (f !== null) {
            f.flags &= -257, Ku(f, s, o, l, e), f.mode & 1 && Zu(l, u, e), e = f, a = u;
            var v = e.updateQueue;
            if (v === null) {
              var E = /* @__PURE__ */ new Set();
              E.add(a), e.updateQueue = E;
            } else v.add(a);
            break e;
          } else {
            if (!(e & 1)) {
              Zu(l, u, e), Pa();
              break e;
            }
            a = Error(_(426));
          }
        } else if (W && o.mode & 1) {
          var A = qu(s);
          if (A !== null) {
            !(A.flags & 65536) && (A.flags |= 256), Ku(A, s, o, l, e), ga(Qn(a, o));
            break e;
          }
        }
        l = a = Qn(a, o), ne !== 4 && (ne = 2), wr === null ? wr = [l] : wr.push(l), l = s;
        do {
          switch (l.tag) {
            case 3:
              l.flags |= 65536, e &= -e, l.lanes |= e;
              var h = Jf(l, a, e);
              Vu(l, h);
              break e;
            case 1:
              o = a;
              var g = l.type, m = l.stateNode;
              if (!(l.flags & 128) && (typeof g.getDerivedStateFromError == "function" || m !== null && typeof m.componentDidCatch == "function" && (Tt === null || !Tt.has(m)))) {
                l.flags |= 65536, e &= -e, l.lanes |= e;
                var S = ep(l, o, e);
                Vu(l, S);
                break e;
              }
          }
          l = l.return;
        } while (l !== null);
      }
      Ep(n);
    } catch (k) {
      e = k, J === n && n !== null && (J = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function vp() {
  var t = pl.current;
  return pl.current = fl, t === null ? fl : t;
}
function Pa() {
  (ne === 0 || ne === 3 || ne === 2) && (ne = 4), le === null || !(sn & 268435455) && !(Ul & 268435455) || vt(le, ae);
}
function ml(t, e) {
  var n = z;
  z |= 2;
  var r = vp();
  (le !== t || ae !== e) && (et = null, en(t, e));
  do
    try {
      av();
      break;
    } catch (i) {
      mp(t, i);
    }
  while (!0);
  if (va(), z = n, pl.current = r, J !== null) throw Error(_(261));
  return le = null, ae = 0, ne;
}
function av() {
  for (; J !== null; ) yp(J);
}
function uv() {
  for (; J !== null && !Og(); ) yp(J);
}
function yp(t) {
  var e = Sp(t.alternate, t, Ce);
  t.memoizedProps = t.pendingProps, e === null ? Ep(t) : J = e, xa.current = null;
}
function Ep(t) {
  var e = t;
  do {
    var n = e.alternate;
    if (t = e.return, e.flags & 32768) {
      if (n = nv(n, e), n !== null) {
        n.flags &= 32767, J = n;
        return;
      }
      if (t !== null) t.flags |= 32768, t.subtreeFlags = 0, t.deletions = null;
      else {
        ne = 6, J = null;
        return;
      }
    } else if (n = tv(n, e, Ce), n !== null) {
      J = n;
      return;
    }
    if (e = e.sibling, e !== null) {
      J = e;
      return;
    }
    J = e = t;
  } while (e !== null);
  ne === 0 && (ne = 5);
}
function Qt(t, e, n) {
  var r = B, i = Pe.transition;
  try {
    Pe.transition = null, B = 1, cv(t, e, n, r);
  } finally {
    Pe.transition = i, B = r;
  }
  return null;
}
function cv(t, e, n, r) {
  do
    zn();
  while (Et !== null);
  if (z & 6) throw Error(_(327));
  n = t.finishedWork;
  var i = t.finishedLanes;
  if (n === null) return null;
  if (t.finishedWork = null, t.finishedLanes = 0, n === t.current) throw Error(_(177));
  t.callbackNode = null, t.callbackPriority = 0;
  var l = n.lanes | n.childLanes;
  if (Wg(t, l), t === le && (J = le = null, ae = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || Si || (Si = !0, Ap(Ki, function() {
    return zn(), null;
  })), l = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || l) {
    l = Pe.transition, Pe.transition = null;
    var s = B;
    B = 1;
    var o = z;
    z |= 4, xa.current = null, iv(t, n), pp(n, t), xm(co), Ji = !!uo, co = uo = null, t.current = n, lv(n), Pg(), z = o, B = s, Pe.transition = l;
  } else t.current = n;
  if (Si && (Si = !1, Et = t, gl = i), l = t.pendingLanes, l === 0 && (Tt = null), Bg(n.stateNode), _e(t, X()), e !== null) for (r = t.onRecoverableError, n = 0; n < e.length; n++) i = e[n], r(i.value, { componentStack: i.stack, digest: i.digest });
  if (hl) throw hl = !1, t = No, No = null, t;
  return gl & 1 && t.tag !== 0 && zn(), l = t.pendingLanes, l & 1 ? t === Io ? Sr++ : (Sr = 0, Io = t) : Sr = 0, Lt(), null;
}
function zn() {
  if (Et !== null) {
    var t = Xd(gl), e = Pe.transition, n = B;
    try {
      if (Pe.transition = null, B = 16 > t ? 16 : t, Et === null) var r = !1;
      else {
        if (t = Et, Et = null, gl = 0, z & 6) throw Error(_(331));
        var i = z;
        for (z |= 4, T = t.current; T !== null; ) {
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
                      Er(8, c, l);
                  }
                  var p = c.child;
                  if (p !== null) p.return = c, T = p;
                  else for (; T !== null; ) {
                    c = T;
                    var d = c.sibling, f = c.return;
                    if (cp(c), c === u) {
                      T = null;
                      break;
                    }
                    if (d !== null) {
                      d.return = f, T = d;
                      break;
                    }
                    T = f;
                  }
                }
              }
              var v = l.alternate;
              if (v !== null) {
                var E = v.child;
                if (E !== null) {
                  v.child = null;
                  do {
                    var A = E.sibling;
                    E.sibling = null, E = A;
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
                Er(9, l, l.return);
            }
            var h = l.sibling;
            if (h !== null) {
              h.return = l.return, T = h;
              break e;
            }
            T = l.return;
          }
        }
        var g = t.current;
        for (T = g; T !== null; ) {
          s = T;
          var m = s.child;
          if (s.subtreeFlags & 2064 && m !== null) m.return = s, T = m;
          else e: for (s = g; T !== null; ) {
            if (o = T, o.flags & 2048) try {
              switch (o.tag) {
                case 0:
                case 11:
                case 15:
                  Fl(9, o);
              }
            } catch (k) {
              q(o, o.return, k);
            }
            if (o === s) {
              T = null;
              break e;
            }
            var S = o.sibling;
            if (S !== null) {
              S.return = o.return, T = S;
              break e;
            }
            T = o.return;
          }
        }
        if (z = i, Lt(), Ke && typeof Ke.onPostCommitFiberRoot == "function") try {
          Ke.onPostCommitFiberRoot(Il, t);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      B = n, Pe.transition = e;
    }
  }
  return !1;
}
function cc(t, e, n) {
  e = Qn(n, e), e = Jf(t, e, 1), t = Rt(t, e, 1), e = ge(), t !== null && (Zr(t, 1, e), _e(t, e));
}
function q(t, e, n) {
  if (t.tag === 3) cc(t, t, n);
  else for (; e !== null; ) {
    if (e.tag === 3) {
      cc(e, t, n);
      break;
    } else if (e.tag === 1) {
      var r = e.stateNode;
      if (typeof e.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (Tt === null || !Tt.has(r))) {
        t = Qn(n, t), t = ep(e, t, 1), e = Rt(e, t, 1), t = ge(), e !== null && (Zr(e, 1, t), _e(e, t));
        break;
      }
    }
    e = e.return;
  }
}
function dv(t, e, n) {
  var r = t.pingCache;
  r !== null && r.delete(e), e = ge(), t.pingedLanes |= t.suspendedLanes & n, le === t && (ae & n) === n && (ne === 4 || ne === 3 && (ae & 130023424) === ae && 500 > X() - Ia ? en(t, 0) : Na |= n), _e(t, e);
}
function wp(t, e) {
  e === 0 && (t.mode & 1 ? (e = di, di <<= 1, !(di & 130023424) && (di = 4194304)) : e = 1);
  var n = ge();
  t = at(t, e), t !== null && (Zr(t, e, n), _e(t, n));
}
function fv(t) {
  var e = t.memoizedState, n = 0;
  e !== null && (n = e.retryLane), wp(t, n);
}
function pv(t, e) {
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
      throw Error(_(314));
  }
  r !== null && r.delete(e), wp(t, n);
}
var Sp;
Sp = function(t, e, n) {
  if (t !== null) if (t.memoizedProps !== e.pendingProps || Se.current) Ee = !0;
  else {
    if (!(t.lanes & n) && !(e.flags & 128)) return Ee = !1, ev(t, e, n);
    Ee = !!(t.flags & 131072);
  }
  else Ee = !1, W && e.flags & 1048576 && kf(e, sl, e.index);
  switch (e.lanes = 0, e.tag) {
    case 2:
      var r = e.type;
      Fi(t, e), t = e.pendingProps;
      var i = jn(e, pe.current);
      Pn(e, n), i = ka(null, e, r, t, i, n);
      var l = Da();
      return e.flags |= 1, typeof i == "object" && i !== null && typeof i.render == "function" && i.$$typeof === void 0 ? (e.tag = 1, e.memoizedState = null, e.updateQueue = null, Ae(r) ? (l = !0, il(e)) : l = !1, e.memoizedState = i.state !== null && i.state !== void 0 ? i.state : null, wa(e), i.updater = Ll, e.stateNode = i, i._reactInternals = e, wo(e, r, t, n), e = _o(null, e, r, !0, l, n)) : (e.tag = 0, W && l && pa(e), he(null, e, i, n), e = e.child), e;
    case 16:
      r = e.elementType;
      e: {
        switch (Fi(t, e), t = e.pendingProps, i = r._init, r = i(r._payload), e.type = r, i = e.tag = gv(r), t = Ue(r, t), i) {
          case 0:
            e = Ao(null, e, r, t, n);
            break e;
          case 1:
            e = ec(null, e, r, t, n);
            break e;
          case 11:
            e = Xu(null, e, r, t, n);
            break e;
          case 14:
            e = Ju(null, e, r, Ue(r.type, t), n);
            break e;
        }
        throw Error(_(
          306,
          r,
          ""
        ));
      }
      return e;
    case 0:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ue(r, i), Ao(t, e, r, i, n);
    case 1:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ue(r, i), ec(t, e, r, i, n);
    case 3:
      e: {
        if (ip(e), t === null) throw Error(_(387));
        r = e.pendingProps, l = e.memoizedState, i = l.element, Nf(t, e), ul(e, r, null, n);
        var s = e.memoizedState;
        if (r = s.element, l.isDehydrated) if (l = { element: r, isDehydrated: !1, cache: s.cache, pendingSuspenseBoundaries: s.pendingSuspenseBoundaries, transitions: s.transitions }, e.updateQueue.baseState = l, e.memoizedState = l, e.flags & 256) {
          i = Qn(Error(_(423)), e), e = tc(t, e, r, n, i);
          break e;
        } else if (r !== i) {
          i = Qn(Error(_(424)), e), e = tc(t, e, r, n, i);
          break e;
        } else for (ke = Dt(e.stateNode.containerInfo.firstChild), De = e, W = !0, Ve = null, n = bf(e, null, r, n), e.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (Vn(), r === i) {
            e = ut(t, e, n);
            break e;
          }
          he(t, e, r, n);
        }
        e = e.child;
      }
      return e;
    case 5:
      return If(e), t === null && vo(e), r = e.type, i = e.pendingProps, l = t !== null ? t.memoizedProps : null, s = i.children, fo(r, i) ? s = null : l !== null && fo(r, l) && (e.flags |= 32), rp(t, e), he(t, e, s, n), e.child;
    case 6:
      return t === null && vo(e), null;
    case 13:
      return lp(t, e, n);
    case 4:
      return Sa(e, e.stateNode.containerInfo), r = e.pendingProps, t === null ? e.child = Wn(e, null, r, n) : he(t, e, r, n), e.child;
    case 11:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ue(r, i), Xu(t, e, r, i, n);
    case 7:
      return he(t, e, e.pendingProps, n), e.child;
    case 8:
      return he(t, e, e.pendingProps.children, n), e.child;
    case 12:
      return he(t, e, e.pendingProps.children, n), e.child;
    case 10:
      e: {
        if (r = e.type._context, i = e.pendingProps, l = e.memoizedProps, s = i.value, F(ol, r._currentValue), r._currentValue = s, l !== null) if (Qe(l.value, s)) {
          if (l.children === i.children && !Se.current) {
            e = ut(t, e, n);
            break e;
          }
        } else for (l = e.child, l !== null && (l.return = e); l !== null; ) {
          var o = l.dependencies;
          if (o !== null) {
            s = l.child;
            for (var a = o.firstContext; a !== null; ) {
              if (a.context === r) {
                if (l.tag === 1) {
                  a = lt(-1, n & -n), a.tag = 2;
                  var u = l.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var c = u.pending;
                    c === null ? a.next = a : (a.next = c.next, c.next = a), u.pending = a;
                  }
                }
                l.lanes |= n, a = l.alternate, a !== null && (a.lanes |= n), yo(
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
            if (s = l.return, s === null) throw Error(_(341));
            s.lanes |= n, o = s.alternate, o !== null && (o.lanes |= n), yo(s, n, e), s = l.sibling;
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
        he(t, e, i.children, n), e = e.child;
      }
      return e;
    case 9:
      return i = e.type, r = e.pendingProps.children, Pn(e, n), i = ze(i), r = r(i), e.flags |= 1, he(t, e, r, n), e.child;
    case 14:
      return r = e.type, i = Ue(r, e.pendingProps), i = Ue(r.type, i), Ju(t, e, r, i, n);
    case 15:
      return tp(t, e, e.type, e.pendingProps, n);
    case 17:
      return r = e.type, i = e.pendingProps, i = e.elementType === r ? i : Ue(r, i), Fi(t, e), e.tag = 1, Ae(r) ? (t = !0, il(e)) : t = !1, Pn(e, n), Xf(e, r, i), wo(e, r, i, n), _o(null, e, r, !0, t, n);
    case 19:
      return sp(t, e, n);
    case 22:
      return np(t, e, n);
  }
  throw Error(_(156, e.tag));
};
function Ap(t, e) {
  return Yd(t, e);
}
function hv(t, e, n, r) {
  this.tag = t, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = e, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function Me(t, e, n, r) {
  return new hv(t, e, n, r);
}
function za(t) {
  return t = t.prototype, !(!t || !t.isReactComponent);
}
function gv(t) {
  if (typeof t == "function") return za(t) ? 1 : 0;
  if (t != null) {
    if (t = t.$$typeof, t === ta) return 11;
    if (t === na) return 14;
  }
  return 2;
}
function xt(t, e) {
  var n = t.alternate;
  return n === null ? (n = Me(t.tag, e, t.key, t.mode), n.elementType = t.elementType, n.type = t.type, n.stateNode = t.stateNode, n.alternate = t, t.alternate = n) : (n.pendingProps = e, n.type = t.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = t.flags & 14680064, n.childLanes = t.childLanes, n.lanes = t.lanes, n.child = t.child, n.memoizedProps = t.memoizedProps, n.memoizedState = t.memoizedState, n.updateQueue = t.updateQueue, e = t.dependencies, n.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }, n.sibling = t.sibling, n.index = t.index, n.ref = t.ref, n;
}
function Vi(t, e, n, r, i, l) {
  var s = 2;
  if (r = t, typeof t == "function") za(t) && (s = 1);
  else if (typeof t == "string") s = 5;
  else e: switch (t) {
    case wn:
      return tn(n.children, i, l, e);
    case ea:
      s = 8, i |= 8;
      break;
    case Vs:
      return t = Me(12, n, e, i | 2), t.elementType = Vs, t.lanes = l, t;
    case Ws:
      return t = Me(13, n, e, i), t.elementType = Ws, t.lanes = l, t;
    case $s:
      return t = Me(19, n, e, i), t.elementType = $s, t.lanes = l, t;
    case Nd:
      return jl(n, i, l, e);
    default:
      if (typeof t == "object" && t !== null) switch (t.$$typeof) {
        case bd:
          s = 10;
          break e;
        case xd:
          s = 9;
          break e;
        case ta:
          s = 11;
          break e;
        case na:
          s = 14;
          break e;
        case ht:
          s = 16, r = null;
          break e;
      }
      throw Error(_(130, t == null ? t : typeof t, ""));
  }
  return e = Me(s, n, e, i), e.elementType = t, e.type = r, e.lanes = l, e;
}
function tn(t, e, n, r) {
  return t = Me(7, t, r, e), t.lanes = n, t;
}
function jl(t, e, n, r) {
  return t = Me(22, t, r, e), t.elementType = Nd, t.lanes = n, t.stateNode = { isHidden: !1 }, t;
}
function Cs(t, e, n) {
  return t = Me(6, t, null, e), t.lanes = n, t;
}
function ks(t, e, n) {
  return e = Me(4, t.children !== null ? t.children : [], t.key, e), e.lanes = n, e.stateNode = { containerInfo: t.containerInfo, pendingChildren: null, implementation: t.implementation }, e;
}
function mv(t, e, n, r, i) {
  this.tag = e, this.containerInfo = t, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = ls(0), this.expirationTimes = ls(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = ls(0), this.identifierPrefix = r, this.onRecoverableError = i, this.mutableSourceEagerHydrationData = null;
}
function Ha(t, e, n, r, i, l, s, o, a) {
  return t = new mv(t, e, n, o, a), e === 1 ? (e = 1, l === !0 && (e |= 8)) : e = 0, l = Me(3, null, null, e), t.current = l, l.stateNode = t, l.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, wa(l), t;
}
function vv(t, e, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: En, key: r == null ? null : "" + r, children: t, containerInfo: e, implementation: n };
}
function _p(t) {
  if (!t) return Ot;
  t = t._reactInternals;
  e: {
    if (dn(t) !== t || t.tag !== 1) throw Error(_(170));
    var e = t;
    do {
      switch (e.tag) {
        case 3:
          e = e.stateNode.context;
          break e;
        case 1:
          if (Ae(e.type)) {
            e = e.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      e = e.return;
    } while (e !== null);
    throw Error(_(171));
  }
  if (t.tag === 1) {
    var n = t.type;
    if (Ae(n)) return _f(t, n, e);
  }
  return e;
}
function Cp(t, e, n, r, i, l, s, o, a) {
  return t = Ha(n, r, !0, t, i, l, s, o, a), t.context = _p(null), n = t.current, r = ge(), i = bt(n), l = lt(r, i), l.callback = e ?? null, Rt(n, l, i), t.current.lanes = i, Zr(t, i, r), _e(t, r), t;
}
function Vl(t, e, n, r) {
  var i = e.current, l = ge(), s = bt(i);
  return n = _p(n), e.context === null ? e.context = n : e.pendingContext = n, e = lt(l, s), e.payload = { element: t }, r = r === void 0 ? null : r, r !== null && (e.callback = r), t = Rt(i, e, s), t !== null && ($e(t, i, s, l), Hi(t, i, s)), s;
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
function Ba(t, e) {
  dc(t, e), (t = t.alternate) && dc(t, e);
}
function yv() {
  return null;
}
var kp = typeof reportError == "function" ? reportError : function(t) {
  console.error(t);
};
function La(t) {
  this._internalRoot = t;
}
Wl.prototype.render = La.prototype.render = function(t) {
  var e = this._internalRoot;
  if (e === null) throw Error(_(409));
  Vl(t, e, null, null);
};
Wl.prototype.unmount = La.prototype.unmount = function() {
  var t = this._internalRoot;
  if (t !== null) {
    this._internalRoot = null;
    var e = t.containerInfo;
    on(function() {
      Vl(null, t, null, null);
    }), e[ot] = null;
  }
};
function Wl(t) {
  this._internalRoot = t;
}
Wl.prototype.unstable_scheduleHydration = function(t) {
  if (t) {
    var e = tf();
    t = { blockedOn: null, target: t, priority: e };
    for (var n = 0; n < mt.length && e !== 0 && e < mt[n].priority; n++) ;
    mt.splice(n, 0, t), n === 0 && rf(t);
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
function Ev(t, e, n, r, i) {
  if (i) {
    if (typeof r == "function") {
      var l = r;
      r = function() {
        var u = vl(s);
        l.call(u);
      };
    }
    var s = Cp(e, r, t, 0, null, !1, !1, "", fc);
    return t._reactRootContainer = s, t[ot] = s.current, Or(t.nodeType === 8 ? t.parentNode : t), on(), s;
  }
  for (; i = t.lastChild; ) t.removeChild(i);
  if (typeof r == "function") {
    var o = r;
    r = function() {
      var u = vl(a);
      o.call(u);
    };
  }
  var a = Ha(t, 0, !1, null, null, !1, !1, "", fc);
  return t._reactRootContainer = a, t[ot] = a.current, Or(t.nodeType === 8 ? t.parentNode : t), on(function() {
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
  } else s = Ev(n, e, t, i, r);
  return vl(s);
}
Jd = function(t) {
  switch (t.tag) {
    case 3:
      var e = t.stateNode;
      if (e.current.memoizedState.isDehydrated) {
        var n = dr(e.pendingLanes);
        n !== 0 && (la(e, n | 1), _e(e, X()), !(z & 6) && (Gn = X() + 500, Lt()));
      }
      break;
    case 13:
      on(function() {
        var r = at(t, 1);
        if (r !== null) {
          var i = ge();
          $e(r, t, 1, i);
        }
      }), Ba(t, 1);
  }
};
sa = function(t) {
  if (t.tag === 13) {
    var e = at(t, 134217728);
    if (e !== null) {
      var n = ge();
      $e(e, t, 134217728, n);
    }
    Ba(t, 134217728);
  }
};
ef = function(t) {
  if (t.tag === 13) {
    var e = bt(t), n = at(t, e);
    if (n !== null) {
      var r = ge();
      $e(n, t, e, r);
    }
    Ba(t, e);
  }
};
tf = function() {
  return B;
};
nf = function(t, e) {
  var n = B;
  try {
    return B = t, e();
  } finally {
    B = n;
  }
};
to = function(t, e, n) {
  switch (e) {
    case "input":
      if (Ys(t, n), e = n.name, n.type === "radio" && e != null) {
        for (n = t; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + e) + '][type="radio"]'), e = 0; e < n.length; e++) {
          var r = n[e];
          if (r !== t && r.form === t.form) {
            var i = zl(r);
            if (!i) throw Error(_(90));
            Md(r), Ys(r, i);
          }
        }
      }
      break;
    case "textarea":
      Pd(t, n);
      break;
    case "select":
      e = n.value, e != null && Nn(t, !!n.multiple, e, !1);
  }
};
jd = Ma;
Vd = on;
var wv = { usingClientEntryPoint: !1, Events: [Kr, Cn, zl, Fd, Ud, Ma] }, ar = { findFiberByHostInstance: qt, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, Sv = { bundleType: ar.bundleType, version: ar.version, rendererPackageName: ar.rendererPackageName, rendererConfig: ar.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: ft.ReactCurrentDispatcher, findHostInstanceByFiber: function(t) {
  return t = Qd(t), t === null ? null : t.stateNode;
}, findFiberByHostInstance: ar.findFiberByHostInstance || yv, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var Ai = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!Ai.isDisabled && Ai.supportsFiber) try {
    Il = Ai.inject(Sv), Ke = Ai;
  } catch {
  }
}
be.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = wv;
be.createPortal = function(t, e) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!Fa(e)) throw Error(_(200));
  return vv(t, e, null, n);
};
be.createRoot = function(t, e) {
  if (!Fa(t)) throw Error(_(299));
  var n = !1, r = "", i = kp;
  return e != null && (e.unstable_strictMode === !0 && (n = !0), e.identifierPrefix !== void 0 && (r = e.identifierPrefix), e.onRecoverableError !== void 0 && (i = e.onRecoverableError)), e = Ha(t, 1, !1, null, null, n, !1, r, i), t[ot] = e.current, Or(t.nodeType === 8 ? t.parentNode : t), new La(e);
};
be.findDOMNode = function(t) {
  if (t == null) return null;
  if (t.nodeType === 1) return t;
  var e = t._reactInternals;
  if (e === void 0)
    throw typeof t.render == "function" ? Error(_(188)) : (t = Object.keys(t).join(","), Error(_(268, t)));
  return t = Qd(e), t = t === null ? null : t.stateNode, t;
};
be.flushSync = function(t) {
  return on(t);
};
be.hydrate = function(t, e, n) {
  if (!$l(e)) throw Error(_(200));
  return Ql(null, t, e, !0, n);
};
be.hydrateRoot = function(t, e, n) {
  if (!Fa(t)) throw Error(_(405));
  var r = n != null && n.hydratedSources || null, i = !1, l = "", s = kp;
  if (n != null && (n.unstable_strictMode === !0 && (i = !0), n.identifierPrefix !== void 0 && (l = n.identifierPrefix), n.onRecoverableError !== void 0 && (s = n.onRecoverableError)), e = Cp(e, null, t, 1, n ?? null, i, !1, l, s), t[ot] = e.current, Or(t), r) for (t = 0; t < r.length; t++) n = r[t], i = n._getVersion, i = i(n._source), e.mutableSourceEagerHydrationData == null ? e.mutableSourceEagerHydrationData = [n, i] : e.mutableSourceEagerHydrationData.push(
    n,
    i
  );
  return new Wl(e);
};
be.render = function(t, e, n) {
  if (!$l(e)) throw Error(_(200));
  return Ql(null, t, e, !1, n);
};
be.unmountComponentAtNode = function(t) {
  if (!$l(t)) throw Error(_(40));
  return t._reactRootContainer ? (on(function() {
    Ql(null, null, t, !1, function() {
      t._reactRootContainer = null, t[ot] = null;
    });
  }), !0) : !1;
};
be.unstable_batchedUpdates = Ma;
be.unstable_renderSubtreeIntoContainer = function(t, e, n, r) {
  if (!$l(n)) throw Error(_(200));
  if (t == null || t._reactInternals === void 0) throw Error(_(38));
  return Ql(t, e, n, !1, r);
};
be.version = "18.3.1-next-f1338f8080-20240426";
function Dp() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(Dp);
    } catch (t) {
      console.error(t);
    }
}
Dp(), kd.exports = be;
var yl = kd.exports, Rp, pc = yl;
Rp = pc.createRoot, pc.hydrateRoot;
var Gl, x, Tp, bp, Yn, Zt, hc, xp, Np, El = {}, Ip = [], Av = /acit|ex(?:s|g|n|p|$)|rph|grid|ows|mnc|ntw|ine[ch]|zoo|^ord|itera/i;
function wt(t, e) {
  for (var n in e) t[n] = e[n];
  return t;
}
function Mp(t) {
  var e = t.parentNode;
  e && e.removeChild(t);
}
function y(t, e, n) {
  var r, i, l, s = {};
  for (l in e) l == "key" ? r = e[l] : l == "ref" ? i = e[l] : s[l] = e[l];
  if (arguments.length > 2 && (s.children = arguments.length > 3 ? Gl.call(arguments, 2) : n), typeof t == "function" && t.defaultProps != null) for (l in t.defaultProps) s[l] === void 0 && (s[l] = t.defaultProps[l]);
  return Wi(t, s, r, i, null);
}
function Wi(t, e, n, r, i) {
  var l = { type: t, props: e, key: n, ref: r, __k: null, __: null, __b: 0, __e: null, __d: void 0, __c: null, __h: null, constructor: void 0, __v: i ?? ++Tp };
  return i == null && x.vnode != null && x.vnode(l), l;
}
function ct() {
  return { current: null };
}
function G(t) {
  return t.children;
}
function _v(t, e, n, r, i) {
  var l;
  for (l in n) l === "children" || l === "key" || l in e || wl(t, l, null, n[l], r);
  for (l in e) i && typeof e[l] != "function" || l === "children" || l === "key" || l === "value" || l === "checked" || n[l] === e[l] || wl(t, l, e[l], n[l], r);
}
function gc(t, e, n) {
  e[0] === "-" ? t.setProperty(e, n ?? "") : t[e] = n == null ? "" : typeof n != "number" || Av.test(e) ? n : n + "px";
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
    return this.l[t.type + !1](x.event ? x.event(t) : t);
  } finally {
    Yn = !1;
  }
}
function vc(t) {
  Yn = !0;
  try {
    return this.l[t.type + !0](x.event ? x.event(t) : t);
  } finally {
    Yn = !1;
  }
}
function Re(t, e) {
  this.props = t, this.context = e;
}
function Vr(t, e) {
  if (e == null) return t.__ ? Vr(t.__, t.__.__k.indexOf(t) + 1) : null;
  for (var n; e < t.__k.length; e++) if ((n = t.__k[e]) != null && n.__e != null) return n.__e;
  return typeof t.type == "function" ? Vr(t) : null;
}
function Op(t) {
  var e, n;
  if ((t = t.__) != null && t.__c != null) {
    for (t.__e = t.__c.base = null, e = 0; e < t.__k.length; e++) if ((n = t.__k[e]) != null && n.__e != null) {
      t.__e = t.__c.base = n.__e;
      break;
    }
    return Op(t);
  }
}
function Cv(t) {
  Yn ? setTimeout(t) : xp(t);
}
function Po(t) {
  (!t.__d && (t.__d = !0) && Zt.push(t) && !Sl.__r++ || hc !== x.debounceRendering) && ((hc = x.debounceRendering) || Cv)(Sl);
}
function Sl() {
  var t, e, n, r, i, l, s, o;
  for (Zt.sort(function(a, u) {
    return a.__v.__b - u.__v.__b;
  }); t = Zt.shift(); ) t.__d && (e = Zt.length, r = void 0, i = void 0, s = (l = (n = t).__v).__e, (o = n.__P) && (r = [], (i = wt({}, l)).__v = l.__v + 1, Ua(o, l, i, n.__n, o.ownerSVGElement !== void 0, l.__h != null ? [s] : null, r, s ?? Vr(l), l.__h), Lp(r, l), l.__e != s && Op(l)), Zt.length > e && Zt.sort(function(a, u) {
    return a.__v.__b - u.__v.__b;
  }));
  Sl.__r = 0;
}
function Pp(t, e, n, r, i, l, s, o, a, u) {
  var c, p, d, f, v, E, A, h = r && r.__k || Ip, g = h.length;
  for (n.__k = [], c = 0; c < e.length; c++) if ((f = n.__k[c] = (f = e[c]) == null || typeof f == "boolean" ? null : typeof f == "string" || typeof f == "number" || typeof f == "bigint" ? Wi(null, f, null, null, f) : Array.isArray(f) ? Wi(G, { children: f }, null, null, null) : f.__b > 0 ? Wi(f.type, f.props, f.key, f.ref ? f.ref : null, f.__v) : f) != null) {
    if (f.__ = n, f.__b = n.__b + 1, (d = h[c]) === null || d && f.key == d.key && f.type === d.type) h[c] = void 0;
    else for (p = 0; p < g; p++) {
      if ((d = h[p]) && f.key == d.key && f.type === d.type) {
        h[p] = void 0;
        break;
      }
      d = null;
    }
    Ua(t, f, d = d || El, i, l, s, o, a, u), v = f.__e, (p = f.ref) && d.ref != p && (A || (A = []), d.ref && A.push(d.ref, null, f), A.push(p, f.__c || v, f)), v != null ? (E == null && (E = v), typeof f.type == "function" && f.__k === d.__k ? f.__d = a = zp(f, a, t) : a = Hp(t, f, d, h, v, a), typeof n.type == "function" && (n.__d = a)) : a && d.__e == a && a.parentNode != t && (a = Vr(d));
  }
  for (n.__e = E, c = g; c--; ) h[c] != null && (typeof n.type == "function" && h[c].__e != null && h[c].__e == n.__d && (n.__d = Bp(r).nextSibling), Up(h[c], h[c]));
  if (A) for (c = 0; c < A.length; c++) Fp(A[c], A[++c], A[++c]);
}
function zp(t, e, n) {
  for (var r, i = t.__k, l = 0; i && l < i.length; l++) (r = i[l]) && (r.__ = t, e = typeof r.type == "function" ? zp(r, e, n) : Hp(n, r, r, i, r.__e, e));
  return e;
}
function Al(t, e) {
  return e = e || [], t == null || typeof t == "boolean" || (Array.isArray(t) ? t.some(function(n) {
    Al(n, e);
  }) : e.push(t)), e;
}
function Hp(t, e, n, r, i, l) {
  var s, o, a;
  if (e.__d !== void 0) s = e.__d, e.__d = void 0;
  else if (n == null || i != l || i.parentNode == null) e: if (l == null || l.parentNode !== t) t.appendChild(i), s = null;
  else {
    for (o = l, a = 0; (o = o.nextSibling) && a < r.length; a += 1) if (o == i) break e;
    t.insertBefore(i, l), s = l;
  }
  return s !== void 0 ? s : i.nextSibling;
}
function Bp(t) {
  var e, n, r;
  if (t.type == null || typeof t.type == "string") return t.__e;
  if (t.__k) {
    for (e = t.__k.length - 1; e >= 0; e--) if ((n = t.__k[e]) && (r = Bp(n))) return r;
  }
  return null;
}
function Ua(t, e, n, r, i, l, s, o, a) {
  var u, c, p, d, f, v, E, A, h, g, m, S, k, D, R, C = e.type;
  if (e.constructor !== void 0) return null;
  n.__h != null && (a = n.__h, o = e.__e = n.__e, e.__h = null, l = [o]), (u = x.__b) && u(e);
  try {
    e: if (typeof C == "function") {
      if (A = e.props, h = (u = C.contextType) && r[u.__c], g = u ? h ? h.props.value : u.__ : r, n.__c ? E = (c = e.__c = n.__c).__ = c.__E : ("prototype" in C && C.prototype.render ? e.__c = c = new C(A, g) : (e.__c = c = new Re(A, g), c.constructor = C, c.render = Dv), h && h.sub(c), c.props = A, c.state || (c.state = {}), c.context = g, c.__n = r, p = c.__d = !0, c.__h = [], c._sb = []), c.__s == null && (c.__s = c.state), C.getDerivedStateFromProps != null && (c.__s == c.state && (c.__s = wt({}, c.__s)), wt(c.__s, C.getDerivedStateFromProps(A, c.__s))), d = c.props, f = c.state, c.__v = e, p) C.getDerivedStateFromProps == null && c.componentWillMount != null && c.componentWillMount(), c.componentDidMount != null && c.__h.push(c.componentDidMount);
      else {
        if (C.getDerivedStateFromProps == null && A !== d && c.componentWillReceiveProps != null && c.componentWillReceiveProps(A, g), !c.__e && c.shouldComponentUpdate != null && c.shouldComponentUpdate(A, c.__s, g) === !1 || e.__v === n.__v) {
          for (e.__v !== n.__v && (c.props = A, c.state = c.__s, c.__d = !1), e.__e = n.__e, e.__k = n.__k, e.__k.forEach(function(L) {
            L && (L.__ = e);
          }), m = 0; m < c._sb.length; m++) c.__h.push(c._sb[m]);
          c._sb = [], c.__h.length && s.push(c);
          break e;
        }
        c.componentWillUpdate != null && c.componentWillUpdate(A, c.__s, g), c.componentDidUpdate != null && c.__h.push(function() {
          c.componentDidUpdate(d, f, v);
        });
      }
      if (c.context = g, c.props = A, c.__P = t, S = x.__r, k = 0, "prototype" in C && C.prototype.render) {
        for (c.state = c.__s, c.__d = !1, S && S(e), u = c.render(c.props, c.state, c.context), D = 0; D < c._sb.length; D++) c.__h.push(c._sb[D]);
        c._sb = [];
      } else do
        c.__d = !1, S && S(e), u = c.render(c.props, c.state, c.context), c.state = c.__s;
      while (c.__d && ++k < 25);
      c.state = c.__s, c.getChildContext != null && (r = wt(wt({}, r), c.getChildContext())), p || c.getSnapshotBeforeUpdate == null || (v = c.getSnapshotBeforeUpdate(d, f)), R = u != null && u.type === G && u.key == null ? u.props.children : u, Pp(t, Array.isArray(R) ? R : [R], e, n, r, i, l, s, o, a), c.base = e.__e, e.__h = null, c.__h.length && s.push(c), E && (c.__E = c.__ = null), c.__e = !1;
    } else l == null && e.__v === n.__v ? (e.__k = n.__k, e.__e = n.__e) : e.__e = kv(n.__e, e, n, r, i, l, s, a);
    (u = x.diffed) && u(e);
  } catch (L) {
    e.__v = null, (a || l != null) && (e.__e = o, e.__h = !!a, l[l.indexOf(o)] = null), x.__e(L, e, n);
  }
}
function Lp(t, e) {
  x.__c && x.__c(e, t), t.some(function(n) {
    try {
      t = n.__h, n.__h = [], t.some(function(r) {
        r.call(n);
      });
    } catch (r) {
      x.__e(r, n.__v);
    }
  });
}
function kv(t, e, n, r, i, l, s, o) {
  var a, u, c, p = n.props, d = e.props, f = e.type, v = 0;
  if (f === "svg" && (i = !0), l != null) {
    for (; v < l.length; v++) if ((a = l[v]) && "setAttribute" in a == !!f && (f ? a.localName === f : a.nodeType === 3)) {
      t = a, l[v] = null;
      break;
    }
  }
  if (t == null) {
    if (f === null) return document.createTextNode(d);
    t = i ? document.createElementNS("http://www.w3.org/2000/svg", f) : document.createElement(f, d.is && d), l = null, o = !1;
  }
  if (f === null) p === d || o && t.data === d || (t.data = d);
  else {
    if (l = l && Gl.call(t.childNodes), u = (p = n.props || El).dangerouslySetInnerHTML, c = d.dangerouslySetInnerHTML, !o) {
      if (l != null) for (p = {}, v = 0; v < t.attributes.length; v++) p[t.attributes[v].name] = t.attributes[v].value;
      (c || u) && (c && (u && c.__html == u.__html || c.__html === t.innerHTML) || (t.innerHTML = c && c.__html || ""));
    }
    if (_v(t, d, p, i, o), c) e.__k = [];
    else if (v = e.props.children, Pp(t, Array.isArray(v) ? v : [v], e, n, r, i && f !== "foreignObject", l, s, l ? l[0] : n.__k && Vr(n, 0), o), l != null) for (v = l.length; v--; ) l[v] != null && Mp(l[v]);
    o || ("value" in d && (v = d.value) !== void 0 && (v !== t.value || f === "progress" && !v || f === "option" && v !== p.value) && wl(t, "value", v, p.value, !1), "checked" in d && (v = d.checked) !== void 0 && v !== t.checked && wl(t, "checked", v, p.checked, !1));
  }
  return t;
}
function Fp(t, e, n) {
  try {
    typeof t == "function" ? t(e) : t.current = e;
  } catch (r) {
    x.__e(r, n);
  }
}
function Up(t, e, n) {
  var r, i;
  if (x.unmount && x.unmount(t), (r = t.ref) && (r.current && r.current !== t.__e || Fp(r, null, e)), (r = t.__c) != null) {
    if (r.componentWillUnmount) try {
      r.componentWillUnmount();
    } catch (l) {
      x.__e(l, e);
    }
    r.base = r.__P = null, t.__c = void 0;
  }
  if (r = t.__k) for (i = 0; i < r.length; i++) r[i] && Up(r[i], e, n || typeof t.type != "function");
  n || t.__e == null || Mp(t.__e), t.__ = t.__e = t.__d = void 0;
}
function Dv(t, e, n) {
  return this.constructor(t, n);
}
function Wr(t, e, n) {
  var r, i, l;
  x.__ && x.__(t, e), i = (r = !1) ? null : e.__k, l = [], Ua(e, t = e.__k = y(G, null, [t]), i || El, El, e.ownerSVGElement !== void 0, i ? null : e.firstChild ? Gl.call(e.childNodes) : null, l, i ? i.__e : e.firstChild, r), Lp(l, t);
}
function Rv(t, e) {
  var n = { __c: e = "__cC" + Np++, __: t, Consumer: function(r, i) {
    return r.children(i);
  }, Provider: function(r) {
    var i, l;
    return this.getChildContext || (i = [], (l = {})[e] = this, this.getChildContext = function() {
      return l;
    }, this.shouldComponentUpdate = function(s) {
      this.props.value !== s.value && i.some(function(o) {
        o.__e = !0, Po(o);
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
Gl = Ip.slice, x = { __e: function(t, e, n, r) {
  for (var i, l, s; e = e.__; ) if ((i = e.__c) && !i.__) try {
    if ((l = i.constructor) && l.getDerivedStateFromError != null && (i.setState(l.getDerivedStateFromError(t)), s = i.__d), i.componentDidCatch != null && (i.componentDidCatch(t, r || {}), s = i.__d), s) return i.__E = i;
  } catch (o) {
    t = o;
  }
  throw t;
} }, Tp = 0, bp = function(t) {
  return t != null && t.constructor === void 0;
}, Yn = !1, Re.prototype.setState = function(t, e) {
  var n;
  n = this.__s != null && this.__s !== this.state ? this.__s : this.__s = wt({}, this.state), typeof t == "function" && (t = t(wt({}, n), this.props)), t && wt(n, t), t != null && this.__v && (e && this._sb.push(e), Po(this));
}, Re.prototype.forceUpdate = function(t) {
  this.__v && (this.__e = !0, t && this.__h.push(t), Po(this));
}, Re.prototype.render = G, Zt = [], xp = typeof Promise == "function" ? Promise.prototype.then.bind(Promise.resolve()) : setTimeout, Sl.__r = 0, Np = 0;
var Ze, Ds, yc, jp = [], Rs = [], Ec = x.__b, wc = x.__r, Sc = x.diffed, Ac = x.__c, _c = x.unmount;
function Tv() {
  for (var t; t = jp.shift(); ) if (t.__P && t.__H) try {
    t.__H.__h.forEach($i), t.__H.__h.forEach(zo), t.__H.__h = [];
  } catch (e) {
    t.__H.__h = [], x.__e(e, t.__v);
  }
}
x.__b = function(t) {
  Ze = null, Ec && Ec(t);
}, x.__r = function(t) {
  wc && wc(t);
  var e = (Ze = t.__c).__H;
  e && (Ds === Ze ? (e.__h = [], Ze.__h = [], e.__.forEach(function(n) {
    n.__N && (n.__ = n.__N), n.__V = Rs, n.__N = n.i = void 0;
  })) : (e.__h.forEach($i), e.__h.forEach(zo), e.__h = [])), Ds = Ze;
}, x.diffed = function(t) {
  Sc && Sc(t);
  var e = t.__c;
  e && e.__H && (e.__H.__h.length && (jp.push(e) !== 1 && yc === x.requestAnimationFrame || ((yc = x.requestAnimationFrame) || bv)(Tv)), e.__H.__.forEach(function(n) {
    n.i && (n.__H = n.i), n.__V !== Rs && (n.__ = n.__V), n.i = void 0, n.__V = Rs;
  })), Ds = Ze = null;
}, x.__c = function(t, e) {
  e.some(function(n) {
    try {
      n.__h.forEach($i), n.__h = n.__h.filter(function(r) {
        return !r.__ || zo(r);
      });
    } catch (r) {
      e.some(function(i) {
        i.__h && (i.__h = []);
      }), e = [], x.__e(r, n.__v);
    }
  }), Ac && Ac(t, e);
}, x.unmount = function(t) {
  _c && _c(t);
  var e, n = t.__c;
  n && n.__H && (n.__H.__.forEach(function(r) {
    try {
      $i(r);
    } catch (i) {
      e = i;
    }
  }), n.__H = void 0, e && x.__e(e, n.__v));
};
var Cc = typeof requestAnimationFrame == "function";
function bv(t) {
  var e, n = function() {
    clearTimeout(r), Cc && cancelAnimationFrame(e), setTimeout(t);
  }, r = setTimeout(n, 100);
  Cc && (e = requestAnimationFrame(n));
}
function $i(t) {
  var e = Ze, n = t.__c;
  typeof n == "function" && (t.__c = void 0, n()), Ze = e;
}
function zo(t) {
  var e = Ze;
  t.__c = t.__(), Ze = e;
}
function xv(t, e) {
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
(Dc.prototype = new Re()).isPureReactComponent = !0, Dc.prototype.shouldComponentUpdate = function(t, e) {
  return kc(this.props, t) || kc(this.state, e);
};
var Rc = x.__b;
x.__b = function(t) {
  t.type && t.type.__f && t.ref && (t.props.ref = t.ref, t.ref = null), Rc && Rc(t);
};
var Nv = x.__e;
x.__e = function(t, e, n, r) {
  if (t.then) {
    for (var i, l = e; l = l.__; ) if ((i = l.__c) && i.__c) return e.__e == null && (e.__e = n.__e, e.__k = n.__k), i.__c(t, e);
  }
  Nv(t, e, n, r);
};
var Tc = x.unmount;
function Vp(t, e, n) {
  return t && (t.__c && t.__c.__H && (t.__c.__H.__.forEach(function(r) {
    typeof r.__c == "function" && r.__c();
  }), t.__c.__H = null), (t = xv({}, t)).__c != null && (t.__c.__P === n && (t.__c.__P = e), t.__c = null), t.__k = t.__k && t.__k.map(function(r) {
    return Vp(r, e, n);
  })), t;
}
function Wp(t, e, n) {
  return t && (t.__v = null, t.__k = t.__k && t.__k.map(function(r) {
    return Wp(r, e, n);
  }), t.__c && t.__c.__P === e && (t.__e && n.insertBefore(t.__e, t.__d), t.__c.__e = !0, t.__c.__P = n)), t;
}
function Ts() {
  this.__u = 0, this.t = null, this.__b = null;
}
function $p(t) {
  var e = t.__.__c;
  return e && e.__a && e.__a(t);
}
function _i() {
  this.u = null, this.o = null;
}
x.unmount = function(t) {
  var e = t.__c;
  e && e.__R && e.__R(), e && t.__h === !0 && (t.type = null), Tc && Tc(t);
}, (Ts.prototype = new Re()).__c = function(t, e) {
  var n = e.__c, r = this;
  r.t == null && (r.t = []), r.t.push(n);
  var i = $p(r.__v), l = !1, s = function() {
    l || (l = !0, n.__R = null, i ? i(o) : o());
  };
  n.__R = s;
  var o = function() {
    if (!--r.__u) {
      if (r.state.__a) {
        var u = r.state.__a;
        r.__v.__k[0] = Wp(u, u.__c.__P, u.__c.__O);
      }
      var c;
      for (r.setState({ __a: r.__b = null }); c = r.t.pop(); ) c.forceUpdate();
    }
  }, a = e.__h === !0;
  r.__u++ || a || r.setState({ __a: r.__b = r.__v.__k[0] }), t.then(s, s);
}, Ts.prototype.componentWillUnmount = function() {
  this.t = [];
}, Ts.prototype.render = function(t, e) {
  if (this.__b) {
    if (this.__v.__k) {
      var n = document.createElement("div"), r = this.__v.__k[0].__c;
      this.__v.__k[0] = Vp(this.__b, n, r.__O = r.__P);
    }
    this.__b = null;
  }
  var i = e.__a && y(G, null, t.fallback);
  return i && (i.__h = null), [y(G, null, e.__a ? null : t.children), i];
};
var bc = function(t, e, n) {
  if (++n[1] === n[0] && t.o.delete(e), t.props.revealOrder && (t.props.revealOrder[0] !== "t" || !t.o.size)) for (n = t.u; n; ) {
    for (; n.length > 3; ) n.pop()();
    if (n[1] < n[0]) break;
    t.u = n = n[2];
  }
};
function Iv(t) {
  return this.getChildContext = function() {
    return t.context;
  }, t.children;
}
function Mv(t) {
  var e = this, n = t.i;
  e.componentWillUnmount = function() {
    Wr(null, e.l), e.l = null, e.i = null;
  }, e.i && e.i !== n && e.componentWillUnmount(), t.__v ? (e.l || (e.i = n, e.l = { nodeType: 1, parentNode: n, childNodes: [], appendChild: function(r) {
    this.childNodes.push(r), e.i.appendChild(r);
  }, insertBefore: function(r, i) {
    this.childNodes.push(r), e.i.appendChild(r);
  }, removeChild: function(r) {
    this.childNodes.splice(this.childNodes.indexOf(r) >>> 1, 1), e.i.removeChild(r);
  } }), Wr(y(Iv, { context: e.context }, t.__v), e.l)) : e.l && e.componentWillUnmount();
}
function Ov(t, e) {
  var n = y(Mv, { __v: t, i: e });
  return n.containerInfo = e, n;
}
(_i.prototype = new Re()).__a = function(t) {
  var e = this, n = $p(e.__v), r = e.o.get(t);
  return r[0]++, function(i) {
    var l = function() {
      e.props.revealOrder ? (r.push(i), bc(e, t, r)) : i();
    };
    n ? n(l) : l();
  };
}, _i.prototype.render = function(t) {
  this.u = null, this.o = /* @__PURE__ */ new Map();
  var e = Al(t.children);
  t.revealOrder && t.revealOrder[0] === "b" && e.reverse();
  for (var n = e.length; n--; ) this.o.set(e[n], this.u = [1, 0, this.u]);
  return t.children;
}, _i.prototype.componentDidUpdate = _i.prototype.componentDidMount = function() {
  var t = this;
  this.o.forEach(function(e, n) {
    bc(t, n, e);
  });
};
var Pv = typeof Symbol < "u" && Symbol.for && Symbol.for("react.element") || 60103, zv = /^(?:accent|alignment|arabic|baseline|cap|clip(?!PathU)|color|dominant|fill|flood|font|glyph(?!R)|horiz|image|letter|lighting|marker(?!H|W|U)|overline|paint|pointer|shape|stop|strikethrough|stroke|text(?!L)|transform|underline|unicode|units|v|vector|vert|word|writing|x(?!C))[A-Z]/, Hv = typeof document < "u", Bv = function(t) {
  return (typeof Symbol < "u" && typeof Symbol() == "symbol" ? /fil|che|rad/i : /fil|che|ra/i).test(t);
};
Re.prototype.isReactComponent = {}, ["componentWillMount", "componentWillReceiveProps", "componentWillUpdate"].forEach(function(t) {
  Object.defineProperty(Re.prototype, t, { configurable: !0, get: function() {
    return this["UNSAFE_" + t];
  }, set: function(e) {
    Object.defineProperty(this, t, { configurable: !0, writable: !0, value: e });
  } });
});
var xc = x.event;
function Lv() {
}
function Fv() {
  return this.cancelBubble;
}
function Uv() {
  return this.defaultPrevented;
}
x.event = function(t) {
  return xc && (t = xc(t)), t.persist = Lv, t.isPropagationStopped = Fv, t.isDefaultPrevented = Uv, t.nativeEvent = t;
};
var Nc = { configurable: !0, get: function() {
  return this.class;
} }, Ic = x.vnode;
x.vnode = function(t) {
  var e = t.type, n = t.props, r = n;
  if (typeof e == "string") {
    var i = e.indexOf("-") === -1;
    for (var l in r = {}, n) {
      var s = n[l];
      Hv && l === "children" && e === "noscript" || l === "value" && "defaultValue" in n && s == null || (l === "defaultValue" && "value" in n && n.value == null ? l = "value" : l === "download" && s === !0 ? s = "" : /ondoubleclick/i.test(l) ? l = "ondblclick" : /^onchange(textarea|input)/i.test(l + e) && !Bv(n.type) ? l = "oninput" : /^onfocus$/i.test(l) ? l = "onfocusin" : /^onblur$/i.test(l) ? l = "onfocusout" : /^on(Ani|Tra|Tou|BeforeInp|Compo)/.test(l) ? l = l.toLowerCase() : i && zv.test(l) ? l = l.replace(/[A-Z0-9]/g, "-$&").toLowerCase() : s === null && (s = void 0), /^oninput$/i.test(l) && (l = l.toLowerCase(), r[l] && (l = "oninputCapture")), r[l] = s);
    }
    e == "select" && r.multiple && Array.isArray(r.value) && (r.value = Al(n.children).forEach(function(o) {
      o.props.selected = r.value.indexOf(o.props.value) != -1;
    })), e == "select" && r.defaultValue != null && (r.value = Al(n.children).forEach(function(o) {
      o.props.selected = r.multiple ? r.defaultValue.indexOf(o.props.value) != -1 : r.defaultValue == o.props.value;
    })), t.props = r, n.class != n.className && (Nc.enumerable = "className" in n, n.className != null && (r.class = n.className), Object.defineProperty(r, "className", Nc));
  }
  t.$$typeof = Pv, Ic && Ic(t);
};
var Mc = x.__r;
x.__r = function(t) {
  Mc && Mc(t), t.__c;
};
const Qp = [], Ho = /* @__PURE__ */ new Map();
function ja(t) {
  Qp.push(t), Ho.forEach((e) => {
    Yp(e, t);
  });
}
function jv(t) {
  t.isConnected && // sometimes true if SSR system simulates DOM
  t.getRootNode && Gp(t.getRootNode());
}
function Gp(t) {
  let e = Ho.get(t);
  if (!e || !e.isConnected) {
    if (e = t.querySelector("style[data-fullcalendar]"), !e) {
      e = document.createElement("style"), e.setAttribute("data-fullcalendar", "");
      const n = Wv();
      n && (e.nonce = n);
      const r = t === document ? document.head : t, i = t === document ? r.querySelector("script,link[rel=stylesheet],link[as=style],style") : r.firstChild;
      r.insertBefore(e, i);
    }
    Ho.set(t, e), Vv(e);
  }
}
function Vv(t) {
  for (const e of Qp)
    Yp(t, e);
}
function Yp(t, e) {
  const { sheet: n } = t, r = n.cssRules.length;
  e.split("}").forEach((i, l) => {
    i = i.trim(), i && n.insertRule(i + "}", r + l);
  });
}
let bs;
function Wv() {
  return bs === void 0 && (bs = $v()), bs;
}
function $v() {
  const t = document.querySelector('meta[name="csp-nonce"]');
  if (t && t.hasAttribute("content"))
    return t.getAttribute("content");
  const e = document.querySelector("script[nonce]");
  return e && e.nonce || "";
}
typeof document < "u" && Gp(document);
var Qv = ':root{--fc-small-font-size:.85em;--fc-page-bg-color:#fff;--fc-neutral-bg-color:hsla(0,0%,82%,.3);--fc-neutral-text-color:grey;--fc-border-color:#ddd;--fc-button-text-color:#fff;--fc-button-bg-color:#2c3e50;--fc-button-border-color:#2c3e50;--fc-button-hover-bg-color:#1e2b37;--fc-button-hover-border-color:#1a252f;--fc-button-active-bg-color:#1a252f;--fc-button-active-border-color:#151e27;--fc-event-bg-color:#3788d8;--fc-event-border-color:#3788d8;--fc-event-text-color:#fff;--fc-event-selected-overlay-color:rgba(0,0,0,.25);--fc-more-link-bg-color:#d0d0d0;--fc-more-link-text-color:inherit;--fc-event-resizer-thickness:8px;--fc-event-resizer-dot-total-width:8px;--fc-event-resizer-dot-border-width:1px;--fc-non-business-color:hsla(0,0%,84%,.3);--fc-bg-event-color:#8fdf82;--fc-bg-event-opacity:0.3;--fc-highlight-color:rgba(188,232,241,.3);--fc-today-bg-color:rgba(255,220,40,.15);--fc-now-indicator-color:red}.fc-not-allowed,.fc-not-allowed .fc-event{cursor:not-allowed}.fc{display:flex;flex-direction:column;font-size:1em}.fc,.fc *,.fc :after,.fc :before{box-sizing:border-box}.fc table{border-collapse:collapse;border-spacing:0;font-size:1em}.fc th{text-align:center}.fc td,.fc th{padding:0;vertical-align:top}.fc a[data-navlink]{cursor:pointer}.fc a[data-navlink]:hover{text-decoration:underline}.fc-direction-ltr{direction:ltr;text-align:left}.fc-direction-rtl{direction:rtl;text-align:right}.fc-theme-standard td,.fc-theme-standard th{border:1px solid var(--fc-border-color)}.fc-liquid-hack td,.fc-liquid-hack th{position:relative}@font-face{font-family:fcicons;font-style:normal;font-weight:400;src:url("data:application/x-font-ttf;charset=utf-8;base64,AAEAAAALAIAAAwAwT1MvMg8SBfAAAAC8AAAAYGNtYXAXVtKNAAABHAAAAFRnYXNwAAAAEAAAAXAAAAAIZ2x5ZgYydxIAAAF4AAAFNGhlYWQUJ7cIAAAGrAAAADZoaGVhB20DzAAABuQAAAAkaG10eCIABhQAAAcIAAAALGxvY2ED4AU6AAAHNAAAABhtYXhwAA8AjAAAB0wAAAAgbmFtZXsr690AAAdsAAABhnBvc3QAAwAAAAAI9AAAACAAAwPAAZAABQAAApkCzAAAAI8CmQLMAAAB6wAzAQkAAAAAAAAAAAAAAAAAAAABEAAAAAAAAAAAAAAAAAAAAABAAADpBgPA/8AAQAPAAEAAAAABAAAAAAAAAAAAAAAgAAAAAAADAAAAAwAAABwAAQADAAAAHAADAAEAAAAcAAQAOAAAAAoACAACAAIAAQAg6Qb//f//AAAAAAAg6QD//f//AAH/4xcEAAMAAQAAAAAAAAAAAAAAAQAB//8ADwABAAAAAAAAAAAAAgAANzkBAAAAAAEAAAAAAAAAAAACAAA3OQEAAAAAAQAAAAAAAAAAAAIAADc5AQAAAAABAWIAjQKeAskAEwAAJSc3NjQnJiIHAQYUFwEWMjc2NCcCnuLiDQ0MJAz/AA0NAQAMJAwNDcni4gwjDQwM/wANIwz/AA0NDCMNAAAAAQFiAI0CngLJABMAACUBNjQnASYiBwYUHwEHBhQXFjI3AZ4BAA0N/wAMJAwNDeLiDQ0MJAyNAQAMIw0BAAwMDSMM4uINIwwNDQAAAAIA4gC3Ax4CngATACcAACUnNzY0JyYiDwEGFB8BFjI3NjQnISc3NjQnJiIPAQYUHwEWMjc2NCcB87e3DQ0MIw3VDQ3VDSMMDQ0BK7e3DQ0MJAzVDQ3VDCQMDQ3zuLcMJAwNDdUNIwzWDAwNIwy4twwkDA0N1Q0jDNYMDA0jDAAAAgDiALcDHgKeABMAJwAAJTc2NC8BJiIHBhQfAQcGFBcWMjchNzY0LwEmIgcGFB8BBwYUFxYyNwJJ1Q0N1Q0jDA0Nt7cNDQwjDf7V1Q0N1QwkDA0Nt7cNDQwkDLfWDCMN1Q0NDCQMt7gMIw0MDNYMIw3VDQ0MJAy3uAwjDQwMAAADAFUAAAOrA1UAMwBoAHcAABMiBgcOAQcOAQcOARURFBYXHgEXHgEXHgEzITI2Nz4BNz4BNz4BNRE0JicuAScuAScuASMFITIWFx4BFx4BFx4BFREUBgcOAQcOAQcOASMhIiYnLgEnLgEnLgE1ETQ2Nz4BNz4BNz4BMxMhMjY1NCYjISIGFRQWM9UNGAwLFQkJDgUFBQUFBQ4JCRULDBgNAlYNGAwLFQkJDgUFBQUFBQ4JCRULDBgN/aoCVgQIBAQHAwMFAQIBAQIBBQMDBwQECAT9qgQIBAQHAwMFAQIBAQIBBQMDBwQECASAAVYRGRkR/qoRGRkRA1UFBAUOCQkVDAsZDf2rDRkLDBUJCA4FBQUFBQUOCQgVDAsZDQJVDRkLDBUJCQ4FBAVVAgECBQMCBwQECAX9qwQJAwQHAwMFAQICAgIBBQMDBwQDCQQCVQUIBAQHAgMFAgEC/oAZEhEZGRESGQAAAAADAFUAAAOrA1UAMwBoAIkAABMiBgcOAQcOAQcOARURFBYXHgEXHgEXHgEzITI2Nz4BNz4BNz4BNRE0JicuAScuAScuASMFITIWFx4BFx4BFx4BFREUBgcOAQcOAQcOASMhIiYnLgEnLgEnLgE1ETQ2Nz4BNz4BNz4BMxMzFRQWMzI2PQEzMjY1NCYrATU0JiMiBh0BIyIGFRQWM9UNGAwLFQkJDgUFBQUFBQ4JCRULDBgNAlYNGAwLFQkJDgUFBQUFBQ4JCRULDBgN/aoCVgQIBAQHAwMFAQIBAQIBBQMDBwQECAT9qgQIBAQHAwMFAQIBAQIBBQMDBwQECASAgBkSEhmAERkZEYAZEhIZgBEZGREDVQUEBQ4JCRUMCxkN/asNGQsMFQkIDgUFBQUFBQ4JCBUMCxkNAlUNGQsMFQkJDgUEBVUCAQIFAwIHBAQIBf2rBAkDBAcDAwUBAgICAgEFAwMHBAMJBAJVBQgEBAcCAwUCAQL+gIASGRkSgBkSERmAEhkZEoAZERIZAAABAOIAjQMeAskAIAAAExcHBhQXFjI/ARcWMjc2NC8BNzY0JyYiDwEnJiIHBhQX4uLiDQ0MJAzi4gwkDA0N4uINDQwkDOLiDCQMDQ0CjeLiDSMMDQ3h4Q0NDCMN4uIMIw0MDOLiDAwNIwwAAAABAAAAAQAAa5n0y18PPPUACwQAAAAAANivOVsAAAAA2K85WwAAAAADqwNVAAAACAACAAAAAAAAAAEAAAPA/8AAAAQAAAAAAAOrAAEAAAAAAAAAAAAAAAAAAAALBAAAAAAAAAAAAAAAAgAAAAQAAWIEAAFiBAAA4gQAAOIEAABVBAAAVQQAAOIAAAAAAAoAFAAeAEQAagCqAOoBngJkApoAAQAAAAsAigADAAAAAAACAAAAAAAAAAAAAAAAAAAAAAAAAA4ArgABAAAAAAABAAcAAAABAAAAAAACAAcAYAABAAAAAAADAAcANgABAAAAAAAEAAcAdQABAAAAAAAFAAsAFQABAAAAAAAGAAcASwABAAAAAAAKABoAigADAAEECQABAA4ABwADAAEECQACAA4AZwADAAEECQADAA4APQADAAEECQAEAA4AfAADAAEECQAFABYAIAADAAEECQAGAA4AUgADAAEECQAKADQApGZjaWNvbnMAZgBjAGkAYwBvAG4Ac1ZlcnNpb24gMS4wAFYAZQByAHMAaQBvAG4AIAAxAC4AMGZjaWNvbnMAZgBjAGkAYwBvAG4Ac2ZjaWNvbnMAZgBjAGkAYwBvAG4Ac1JlZ3VsYXIAUgBlAGcAdQBsAGEAcmZjaWNvbnMAZgBjAGkAYwBvAG4Ac0ZvbnQgZ2VuZXJhdGVkIGJ5IEljb01vb24uAEYAbwBuAHQAIABnAGUAbgBlAHIAYQB0AGUAZAAgAGIAeQAgAEkAYwBvAE0AbwBvAG4ALgAAAAMAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=") format("truetype")}.fc-icon{speak:none;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;display:inline-block;font-family:fcicons!important;font-style:normal;font-variant:normal;font-weight:400;height:1em;line-height:1;text-align:center;text-transform:none;-moz-user-select:none;user-select:none;width:1em}.fc-icon-chevron-left:before{content:"\\e900"}.fc-icon-chevron-right:before{content:"\\e901"}.fc-icon-chevrons-left:before{content:"\\e902"}.fc-icon-chevrons-right:before{content:"\\e903"}.fc-icon-minus-square:before{content:"\\e904"}.fc-icon-plus-square:before{content:"\\e905"}.fc-icon-x:before{content:"\\e906"}.fc .fc-button{border-radius:0;font-family:inherit;font-size:inherit;line-height:inherit;margin:0;overflow:visible;text-transform:none}.fc .fc-button:focus{outline:1px dotted;outline:5px auto -webkit-focus-ring-color}.fc .fc-button{-webkit-appearance:button}.fc .fc-button:not(:disabled){cursor:pointer}.fc .fc-button{background-color:transparent;border:1px solid transparent;border-radius:.25em;display:inline-block;font-size:1em;font-weight:400;line-height:1.5;padding:.4em .65em;text-align:center;-moz-user-select:none;user-select:none;vertical-align:middle}.fc .fc-button:hover{text-decoration:none}.fc .fc-button:focus{box-shadow:0 0 0 .2rem rgba(44,62,80,.25);outline:0}.fc .fc-button:disabled{opacity:.65}.fc .fc-button-primary{background-color:var(--fc-button-bg-color);border-color:var(--fc-button-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:hover{background-color:var(--fc-button-hover-bg-color);border-color:var(--fc-button-hover-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:disabled{background-color:var(--fc-button-bg-color);border-color:var(--fc-button-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:focus{box-shadow:0 0 0 .2rem rgba(76,91,106,.5)}.fc .fc-button-primary:not(:disabled).fc-button-active,.fc .fc-button-primary:not(:disabled):active{background-color:var(--fc-button-active-bg-color);border-color:var(--fc-button-active-border-color);color:var(--fc-button-text-color)}.fc .fc-button-primary:not(:disabled).fc-button-active:focus,.fc .fc-button-primary:not(:disabled):active:focus{box-shadow:0 0 0 .2rem rgba(76,91,106,.5)}.fc .fc-button .fc-icon{font-size:1.5em;vertical-align:middle}.fc .fc-button-group{display:inline-flex;position:relative;vertical-align:middle}.fc .fc-button-group>.fc-button{flex:1 1 auto;position:relative}.fc .fc-button-group>.fc-button.fc-button-active,.fc .fc-button-group>.fc-button:active,.fc .fc-button-group>.fc-button:focus,.fc .fc-button-group>.fc-button:hover{z-index:1}.fc-direction-ltr .fc-button-group>.fc-button:not(:first-child){border-bottom-left-radius:0;border-top-left-radius:0;margin-left:-1px}.fc-direction-ltr .fc-button-group>.fc-button:not(:last-child){border-bottom-right-radius:0;border-top-right-radius:0}.fc-direction-rtl .fc-button-group>.fc-button:not(:first-child){border-bottom-right-radius:0;border-top-right-radius:0;margin-right:-1px}.fc-direction-rtl .fc-button-group>.fc-button:not(:last-child){border-bottom-left-radius:0;border-top-left-radius:0}.fc .fc-toolbar{align-items:center;display:flex;justify-content:space-between}.fc .fc-toolbar.fc-header-toolbar{margin-bottom:1.5em}.fc .fc-toolbar.fc-footer-toolbar{margin-top:1.5em}.fc .fc-toolbar-title{font-size:1.75em;margin:0}.fc-direction-ltr .fc-toolbar>*>:not(:first-child){margin-left:.75em}.fc-direction-rtl .fc-toolbar>*>:not(:first-child){margin-right:.75em}.fc-direction-rtl .fc-toolbar-ltr{flex-direction:row-reverse}.fc .fc-scroller{-webkit-overflow-scrolling:touch;position:relative}.fc .fc-scroller-liquid{height:100%}.fc .fc-scroller-liquid-absolute{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-scroller-harness{direction:ltr;overflow:hidden;position:relative}.fc .fc-scroller-harness-liquid{height:100%}.fc-direction-rtl .fc-scroller-harness>.fc-scroller{direction:rtl}.fc-theme-standard .fc-scrollgrid{border:1px solid var(--fc-border-color)}.fc .fc-scrollgrid,.fc .fc-scrollgrid table{table-layout:fixed;width:100%}.fc .fc-scrollgrid table{border-left-style:hidden;border-right-style:hidden;border-top-style:hidden}.fc .fc-scrollgrid{border-bottom-width:0;border-collapse:separate;border-right-width:0}.fc .fc-scrollgrid-liquid{height:100%}.fc .fc-scrollgrid-section,.fc .fc-scrollgrid-section table,.fc .fc-scrollgrid-section>td{height:1px}.fc .fc-scrollgrid-section-liquid>td{height:100%}.fc .fc-scrollgrid-section>*{border-left-width:0;border-top-width:0}.fc .fc-scrollgrid-section-footer>*,.fc .fc-scrollgrid-section-header>*{border-bottom-width:0}.fc .fc-scrollgrid-section-body table,.fc .fc-scrollgrid-section-footer table{border-bottom-style:hidden}.fc .fc-scrollgrid-section-sticky>*{background:var(--fc-page-bg-color);position:sticky;z-index:3}.fc .fc-scrollgrid-section-header.fc-scrollgrid-section-sticky>*{top:0}.fc .fc-scrollgrid-section-footer.fc-scrollgrid-section-sticky>*{bottom:0}.fc .fc-scrollgrid-sticky-shim{height:1px;margin-bottom:-1px}.fc-sticky{position:sticky}.fc .fc-view-harness{flex-grow:1;position:relative}.fc .fc-view-harness-active>.fc-view{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-col-header-cell-cushion{display:inline-block;padding:2px 4px}.fc .fc-bg-event,.fc .fc-highlight,.fc .fc-non-business{bottom:0;left:0;position:absolute;right:0;top:0}.fc .fc-non-business{background:var(--fc-non-business-color)}.fc .fc-bg-event{background:var(--fc-bg-event-color);opacity:var(--fc-bg-event-opacity)}.fc .fc-bg-event .fc-event-title{font-size:var(--fc-small-font-size);font-style:italic;margin:.5em}.fc .fc-highlight{background:var(--fc-highlight-color)}.fc .fc-cell-shaded,.fc .fc-day-disabled{background:var(--fc-neutral-bg-color)}a.fc-event,a.fc-event:hover{text-decoration:none}.fc-event.fc-event-draggable,.fc-event[href]{cursor:pointer}.fc-event .fc-event-main{position:relative;z-index:2}.fc-event-dragging:not(.fc-event-selected){opacity:.75}.fc-event-dragging.fc-event-selected{box-shadow:0 2px 7px rgba(0,0,0,.3)}.fc-event .fc-event-resizer{display:none;position:absolute;z-index:4}.fc-event-selected .fc-event-resizer,.fc-event:hover .fc-event-resizer{display:block}.fc-event-selected .fc-event-resizer{background:var(--fc-page-bg-color);border-color:inherit;border-radius:calc(var(--fc-event-resizer-dot-total-width)/2);border-style:solid;border-width:var(--fc-event-resizer-dot-border-width);height:var(--fc-event-resizer-dot-total-width);width:var(--fc-event-resizer-dot-total-width)}.fc-event-selected .fc-event-resizer:before{bottom:-20px;content:"";left:-20px;position:absolute;right:-20px;top:-20px}.fc-event-selected,.fc-event:focus{box-shadow:0 2px 5px rgba(0,0,0,.2)}.fc-event-selected:before,.fc-event:focus:before{bottom:0;content:"";left:0;position:absolute;right:0;top:0;z-index:3}.fc-event-selected:after,.fc-event:focus:after{background:var(--fc-event-selected-overlay-color);bottom:-1px;content:"";left:-1px;position:absolute;right:-1px;top:-1px;z-index:1}.fc-h-event{background-color:var(--fc-event-bg-color);border:1px solid var(--fc-event-border-color);display:block}.fc-h-event .fc-event-main{color:var(--fc-event-text-color)}.fc-h-event .fc-event-main-frame{display:flex}.fc-h-event .fc-event-time{max-width:100%;overflow:hidden}.fc-h-event .fc-event-title-container{flex-grow:1;flex-shrink:1;min-width:0}.fc-h-event .fc-event-title{display:inline-block;left:0;max-width:100%;overflow:hidden;right:0;vertical-align:top}.fc-h-event.fc-event-selected:before{bottom:-10px;top:-10px}.fc-direction-ltr .fc-daygrid-block-event:not(.fc-event-start),.fc-direction-rtl .fc-daygrid-block-event:not(.fc-event-end){border-bottom-left-radius:0;border-left-width:0;border-top-left-radius:0}.fc-direction-ltr .fc-daygrid-block-event:not(.fc-event-end),.fc-direction-rtl .fc-daygrid-block-event:not(.fc-event-start){border-bottom-right-radius:0;border-right-width:0;border-top-right-radius:0}.fc-h-event:not(.fc-event-selected) .fc-event-resizer{bottom:0;top:0;width:var(--fc-event-resizer-thickness)}.fc-direction-ltr .fc-h-event:not(.fc-event-selected) .fc-event-resizer-start,.fc-direction-rtl .fc-h-event:not(.fc-event-selected) .fc-event-resizer-end{cursor:w-resize;left:calc(var(--fc-event-resizer-thickness)*-.5)}.fc-direction-ltr .fc-h-event:not(.fc-event-selected) .fc-event-resizer-end,.fc-direction-rtl .fc-h-event:not(.fc-event-selected) .fc-event-resizer-start{cursor:e-resize;right:calc(var(--fc-event-resizer-thickness)*-.5)}.fc-h-event.fc-event-selected .fc-event-resizer{margin-top:calc(var(--fc-event-resizer-dot-total-width)*-.5);top:50%}.fc-direction-ltr .fc-h-event.fc-event-selected .fc-event-resizer-start,.fc-direction-rtl .fc-h-event.fc-event-selected .fc-event-resizer-end{left:calc(var(--fc-event-resizer-dot-total-width)*-.5)}.fc-direction-ltr .fc-h-event.fc-event-selected .fc-event-resizer-end,.fc-direction-rtl .fc-h-event.fc-event-selected .fc-event-resizer-start{right:calc(var(--fc-event-resizer-dot-total-width)*-.5)}.fc .fc-popover{box-shadow:0 2px 6px rgba(0,0,0,.15);position:absolute;z-index:9999}.fc .fc-popover-header{align-items:center;display:flex;flex-direction:row;justify-content:space-between;padding:3px 4px}.fc .fc-popover-title{margin:0 2px}.fc .fc-popover-close{cursor:pointer;font-size:1.1em;opacity:.65}.fc-theme-standard .fc-popover{background:var(--fc-page-bg-color);border:1px solid var(--fc-border-color)}.fc-theme-standard .fc-popover-header{background:var(--fc-neutral-bg-color)}';
ja(Qv);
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
function Gv(t) {
  t.parentNode && t.parentNode.removeChild(t);
}
function nt(t, e) {
  if (t.closest)
    return t.closest(e);
  if (!document.documentElement.contains(t))
    return null;
  do {
    if (Yv(t, e))
      return t;
    t = t.parentElement || t.parentNode;
  } while (t !== null && t.nodeType === 1);
  return null;
}
function Yv(t, e) {
  return (t.matches || t.matchesSelector || t.msMatchesSelector).call(t, e);
}
function Zv(t, e) {
  let n = t instanceof HTMLElement ? [t] : t, r = [];
  for (let i = 0; i < n.length; i += 1) {
    let l = n[i].querySelectorAll(e);
    for (let s = 0; s < l.length; s += 1)
      r.push(l[s]);
  }
  return r;
}
const qv = /(top|left|right|bottom|width|height)$/i;
function Kv(t, e) {
  for (let n in e)
    Zp(t, n, e[n]);
}
function Zp(t, e, n) {
  n == null ? t.style[e] = "" : typeof n == "number" && qv.test(e) ? t.style[e] = `${n}px` : t.style[e] = n;
}
function Xv(t) {
  var e, n;
  return (n = (e = t.composedPath) === null || e === void 0 ? void 0 : e.call(t)[0]) !== null && n !== void 0 ? n : t.target;
}
let Oc = 0;
function Nt() {
  return Oc += 1, "fc-dom-" + Oc;
}
function Jv(t, e) {
  return (n) => {
    let r = nt(n.target, t);
    r && e.call(r, n, r);
  };
}
function qp(t, e, n, r) {
  let i = Jv(n, r);
  return t.addEventListener(e, i), () => {
    t.removeEventListener(e, i);
  };
}
function ey(t, e, n, r) {
  let i;
  return qp(t, "mouseover", e, (l, s) => {
    if (s !== i) {
      i = s, n(l, s);
      let o = (a) => {
        i = null, r(a, s), s.removeEventListener("mouseleave", o);
      };
      s.addEventListener("mouseleave", o);
    }
  });
}
function Kp(t) {
  return Object.assign({ onClick: t }, Xp(t));
}
function Xp(t) {
  return {
    tabIndex: 0,
    onKeyDown(e) {
      (e.key === "Enter" || e.key === " ") && (t(e), e.preventDefault());
    }
  };
}
let Pc = 0;
function fn() {
  return Pc += 1, String(Pc);
}
function ty(t) {
  let e = [], n = [], r, i;
  for (typeof t == "string" ? n = t.split(/\s*,\s*/) : typeof t == "function" ? n = [t] : Array.isArray(t) && (n = t), r = 0; r < n.length; r += 1)
    i = n[r], typeof i == "string" ? e.push(i.charAt(0) === "-" ? { field: i.substring(1), order: -1 } : { field: i, order: 1 }) : typeof i == "function" && e.push({ func: i });
  return e;
}
function ny(t, e, n) {
  let r, i;
  for (r = 0; r < n.length; r += 1)
    if (i = ry(t, e, n[r]), i)
      return i;
  return 0;
}
function ry(t, e, n) {
  return n.func ? n.func(t, e) : iy(t[n.field], e[n.field]) * (n.order || 1);
}
function iy(t, e) {
  return !t && !e ? 0 : e == null ? -1 : t == null ? 1 : typeof t == "string" || typeof e == "string" ? String(t).localeCompare(String(e)) : t - e;
}
function xs(t, e) {
  let n = String(t);
  return "000".substr(0, e - n.length) + n;
}
function Ar(t, e, n) {
  return typeof t == "function" ? t(...e) : typeof t == "string" ? e.reduce((r, i, l) => r.replace("$" + l, i || ""), t) : n;
}
function Ns(t) {
  return t % 1 === 0;
}
function ly(t) {
  let e = t.querySelector(".fc-scrollgrid-shrink-frame"), n = t.querySelector(".fc-scrollgrid-shrink-cushion");
  if (!e)
    throw new Error("needs fc-scrollgrid-shrink-frame className");
  if (!n)
    throw new Error("needs fc-scrollgrid-shrink-cushion className");
  return t.getBoundingClientRect().width - e.getBoundingClientRect().width + // the cell padding+border
  n.getBoundingClientRect().width;
}
const sy = /^(-?)(?:(\d+)\.)?(\d+):(\d\d)(?::(\d\d)(?:\.(\d\d\d))?)?/;
function H(t, e) {
  return typeof t == "string" ? oy(t) : typeof t == "object" && t ? zc(t) : typeof t == "number" ? zc({ [e || "milliseconds"]: t }) : null;
}
function oy(t) {
  let e = sy.exec(t);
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
function zc(t) {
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
function ay(t, e) {
  return t.years === e.years && t.months === e.months && t.days === e.days && t.milliseconds === e.milliseconds;
}
function uy(t, e) {
  return {
    years: t.years - e.years,
    months: t.months - e.months,
    days: t.days - e.days,
    milliseconds: t.milliseconds - e.milliseconds
  };
}
function cy(t) {
  return Hn(t) / 365;
}
function dy(t) {
  return Hn(t) / 30;
}
function Hn(t) {
  return $r(t) / 864e5;
}
function $r(t) {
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
function Pt(t, e, n) {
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
const fy = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
function Hc(t, e) {
  let n = St(t);
  return n[2] += e * 7, we(n);
}
function se(t, e) {
  let n = St(t);
  return n[2] += e, we(n);
}
function zt(t, e) {
  let n = St(t);
  return n[6] += e, we(n);
}
function py(t, e) {
  return pn(t, e) / 7;
}
function pn(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60 * 60 * 24);
}
function hy(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60 * 60);
}
function gy(t, e) {
  return (e.valueOf() - t.valueOf()) / (1e3 * 60);
}
function my(t, e) {
  return (e.valueOf() - t.valueOf()) / 1e3;
}
function vy(t, e) {
  let n = $(t), r = $(e);
  return {
    years: 0,
    months: 0,
    days: Math.round(pn(n, r)),
    milliseconds: e.valueOf() - r.valueOf() - (t.valueOf() - n.valueOf())
  };
}
function yy(t, e) {
  let n = _l(t, e);
  return n !== null && n % 7 === 0 ? n / 7 : null;
}
function _l(t, e) {
  return At(t) === At(e) ? Math.round(pn(t, e)) : null;
}
function $(t) {
  return we([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate()
  ]);
}
function Ey(t) {
  return we([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours()
  ]);
}
function wy(t) {
  return we([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours(),
    t.getUTCMinutes()
  ]);
}
function Sy(t) {
  return we([
    t.getUTCFullYear(),
    t.getUTCMonth(),
    t.getUTCDate(),
    t.getUTCHours(),
    t.getUTCMinutes(),
    t.getUTCSeconds()
  ]);
}
function Ay(t, e, n) {
  let r = t.getUTCFullYear(), i = Is(t, r, e, n);
  if (i < 1)
    return Is(t, r - 1, e, n);
  let l = Is(t, r + 1, e, n);
  return l >= 1 ? Math.min(i, l) : i;
}
function Is(t, e, n, r) {
  let i = we([e, 0, 1 + _y(e, n, r)]), l = $(t), s = Math.round(pn(i, l));
  return Math.floor(s / 7) + 1;
}
function _y(t, e, n) {
  let r = 7 + e - n;
  return -((7 + we([t, 0, r]).getUTCDay() - e) % 7) + r - 1;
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
function Lc(t) {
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
function St(t) {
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
function we(t) {
  return t.length === 1 && (t = t.concat([0])), new Date(Date.UTC(...t));
}
function Jp(t) {
  return !isNaN(t.valueOf());
}
function At(t) {
  return t.getUTCHours() * 1e3 * 60 * 60 + t.getUTCMinutes() * 1e3 * 60 + t.getUTCSeconds() * 1e3 + t.getUTCMilliseconds();
}
function Cy(t, e, n = !1) {
  let r = t.toISOString();
  return r = r.replace(".000", ""), n && (r = r.replace("T00:00:00Z", "")), r.length > 10 && (e == null ? r = r.replace("Z", "") : e !== 0 && (r = r.replace("Z", Wa(e, !0)))), r;
}
function Jr(t) {
  return t.toISOString().replace(/T.*$/, "");
}
function ky(t) {
  return t.toISOString().match(/^\d{4}-\d{2}/)[0];
}
function Wa(t, e = !1) {
  let n = t < 0 ? "-" : "+", r = Math.abs(t), i = Math.floor(r / 60), l = Math.round(r % 60);
  return e ? `${n + xs(i, 2)}:${xs(l, 2)}` : `GMT${n}${i}${l ? `:${xs(l, 2)}` : ""}`;
}
function P(t, e, n) {
  let r, i;
  return function(...l) {
    if (!r)
      i = t.apply(this, l);
    else if (!Pt(r, l)) {
      let s = t.apply(this, l);
      (!e || !e(s, i)) && (i = s);
    }
    return r = l, i;
  };
}
function Qi(t, e, n) {
  let r, i;
  return (l) => (r ? Je(r, l) || (i = t.call(this, l)) : i = t.call(this, l), r = l, i);
}
const Fc = {
  week: 3,
  separator: 0,
  omitZeroMinute: 0,
  meridiem: 0,
  omitCommas: 0
}, Cl = {
  timeZoneName: 7,
  era: 6,
  year: 5,
  month: 4,
  day: 2,
  weekday: 2,
  hour: 1,
  minute: 1,
  second: 1
}, Ci = /\s*([ap])\.?m\.?/i, Dy = /,/g, Ry = /\s+/g, Ty = /\u200e/g, by = /UTC|GMT/;
class xy {
  constructor(e) {
    let n = {}, r = {}, i = 0;
    for (let l in e)
      l in Fc ? (r[l] = e[l], i = Math.max(Fc[l], i)) : (n[l] = e[l], l in Cl && (i = Math.max(Cl[l], i)));
    this.standardDateProps = n, this.extendedSettings = r, this.severity = i, this.buildFormattingFunc = P(Uc);
  }
  format(e, n) {
    return this.buildFormattingFunc(this.standardDateProps, this.extendedSettings, n)(e);
  }
  formatRange(e, n, r, i) {
    let { standardDateProps: l, extendedSettings: s } = this, o = zy(e.marker, n.marker, r.calendarSystem);
    if (!o)
      return this.format(e, r);
    let a = o;
    a > 1 && // the two dates are different in a way that's larger scale than time
    (l.year === "numeric" || l.year === "2-digit") && (l.month === "numeric" || l.month === "2-digit") && (l.day === "numeric" || l.day === "2-digit") && (a = 1);
    let u = this.format(e, r), c = this.format(n, r);
    if (u === c)
      return u;
    let p = Hy(l, a), d = Uc(p, s, r), f = d(e), v = d(n), E = By(u, f, c, v), A = s.separator || i || r.defaultSeparator || "";
    return E ? E.before + f + A + v + E.after : u + A + c;
  }
  getLargestUnit() {
    switch (this.severity) {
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
function Uc(t, e, n) {
  let r = Object.keys(t).length;
  return r === 1 && t.timeZoneName === "short" ? (i) => Wa(i.timeZoneOffset) : r === 0 && e.week ? (i) => Py(n.computeWeekNumber(i.marker), n.weekText, n.weekTextLong, n.locale, e.week) : Ny(t, e, n);
}
function Ny(t, e, n) {
  t = Object.assign({}, t), e = Object.assign({}, e), Iy(t, e), t.timeZone = "UTC";
  let r = new Intl.DateTimeFormat(n.locale.codes, t), i;
  if (e.omitZeroMinute) {
    let l = Object.assign({}, t);
    delete l.minute, i = new Intl.DateTimeFormat(n.locale.codes, l);
  }
  return (l) => {
    let { marker: s } = l, o;
    i && !s.getUTCMinutes() ? o = i : o = r;
    let a = o.format(s);
    return My(a, l, t, e, n);
  };
}
function Iy(t, e) {
  t.timeZoneName && (t.hour || (t.hour = "2-digit"), t.minute || (t.minute = "2-digit")), t.timeZoneName === "long" && (t.timeZoneName = "short"), e.omitZeroMinute && (t.second || t.millisecond) && delete e.omitZeroMinute;
}
function My(t, e, n, r, i) {
  return t = t.replace(Ty, ""), n.timeZoneName === "short" && (t = Oy(t, i.timeZone === "UTC" || e.timeZoneOffset == null ? "UTC" : (
    // important to normalize for IE, which does "GMT"
    Wa(e.timeZoneOffset)
  ))), r.omitCommas && (t = t.replace(Dy, "").trim()), r.omitZeroMinute && (t = t.replace(":00", "")), r.meridiem === !1 ? t = t.replace(Ci, "").trim() : r.meridiem === "narrow" ? t = t.replace(Ci, (l, s) => s.toLocaleLowerCase()) : r.meridiem === "short" ? t = t.replace(Ci, (l, s) => `${s.toLocaleLowerCase()}m`) : r.meridiem === "lowercase" && (t = t.replace(Ci, (l) => l.toLocaleLowerCase())), t = t.replace(Ry, " "), t = t.trim(), t;
}
function Oy(t, e) {
  let n = !1;
  return t = t.replace(by, () => (n = !0, e)), n || (t += ` ${e}`), t;
}
function Py(t, e, n, r, i) {
  let l = [];
  return i === "long" ? l.push(n) : (i === "short" || i === "narrow") && l.push(e), (i === "long" || i === "short") && l.push(" "), l.push(r.simpleNumberFormat.format(t)), r.options.direction === "rtl" && l.reverse(), l.join("");
}
function zy(t, e, n) {
  return n.getMarkerYear(t) !== n.getMarkerYear(e) ? 5 : n.getMarkerMonth(t) !== n.getMarkerMonth(e) ? 4 : n.getMarkerDay(t) !== n.getMarkerDay(e) ? 2 : At(t) !== At(e) ? 1 : 0;
}
function Hy(t, e) {
  let n = {};
  for (let r in t)
    (!(r in Cl) || // not a date part prop (like timeZone)
    Cl[r] <= e) && (n[r] = t[r]);
  return n;
}
function By(t, e, n, r) {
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
      let p = n.substr(a);
      if (s === c && o === p)
        return {
          before: s,
          after: o
        };
    }
  }
  return null;
}
function jc(t, e) {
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
  let i = jc(t, n.calendarSystem), l = e ? jc(e, n.calendarSystem) : null;
  return {
    date: i,
    start: i,
    end: l,
    timeZone: n.timeZone,
    localeCodes: n.locale.codes,
    defaultSeparator: r || n.defaultSeparator
  };
}
class Ly {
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
class Fy {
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
function ee(t) {
  return typeof t == "object" && t ? new xy(t) : typeof t == "string" ? new Ly(t) : typeof t == "function" ? new Fy(t) : null;
}
const Vc = {
  navLinkDayClick: w,
  navLinkWeekClick: w,
  duration: H,
  bootstrapFontAwesome: w,
  buttonIcons: w,
  customButtons: w,
  defaultAllDayEventDuration: H,
  defaultTimedEventDuration: H,
  nextDayThreshold: H,
  scrollTime: H,
  scrollTimeReset: Boolean,
  slotMinTime: H,
  slotMaxTime: H,
  dayPopoverFormat: ee,
  slotDuration: H,
  snapDuration: H,
  headerToolbar: w,
  footerToolbar: w,
  defaultRangeSeparator: String,
  titleRangeSeparator: String,
  forceEventDuration: Boolean,
  dayHeaders: Boolean,
  dayHeaderFormat: ee,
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
  eventOrder: ty,
  eventOrderStrict: Boolean,
  handleWindowResize: Boolean,
  windowResizeDelay: Number,
  longPressDelay: Number,
  eventDragMinDistance: Number,
  expandRows: Boolean,
  height: w,
  contentHeight: w,
  direction: String,
  weekNumberFormat: ee,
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
  slotLabelInterval: H,
  allDayText: String,
  allDayClassNames: w,
  allDayContent: w,
  allDayDidMount: w,
  allDayWillUnmount: w,
  slotMinWidth: Number,
  navLinks: Boolean,
  eventTimeFormat: ee,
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
  dateIncrement: H,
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
  monthStartFormat: ee,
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
  monthStartFormat: { month: "long", day: "numeric" }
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
}, Gt = {
  headerToolbar: Yt,
  footerToolbar: Yt,
  buttonText: Yt,
  buttonHints: Yt,
  buttonIcons: Yt,
  dateIncrement: Yt,
  plugins: ki,
  events: ki,
  eventSources: ki,
  resources: ki
};
function Yt(t, e) {
  return typeof t == "object" && typeof e == "object" && t && e ? Je(t, e) : t === e;
}
function ki(t, e) {
  return Array.isArray(t) && Array.isArray(e) ? Pt(t, e) : t === e;
}
const Uy = {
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
function Ms(t) {
  return Qa(t, Gt);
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
      if (e[r] === Yt) {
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
function ei(t, e) {
  let n = {};
  for (let r in t)
    n[r] = e(t[r], r);
  return n;
}
function eh(t) {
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
function Je(t, e) {
  if (t === e)
    return !0;
  for (let n in t)
    if (Dl.call(t, n) && !(n in e))
      return !1;
  for (let n in e)
    if (Dl.call(e, n) && t[n] !== e[n])
      return !1;
  return !0;
}
const jy = /^on[A-Z]/;
function Vy(t, e) {
  const n = Lo(t, e);
  for (let r of n)
    if (!jy.test(r))
      return !1;
  return !0;
}
function Lo(t, e) {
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
    if (!(r in t && Wy(t[r], e[r], n[r]))) return !1;
  for (let r in t)
    if (!(r in e))
      return !1;
  return !0;
}
function Wy(t, e, n) {
  return t === e || n === !0 ? !0 : n ? n(t, e) : !1;
}
function $y(t, e = 0, n, r = 1) {
  let i = [];
  n == null && (n = Object.keys(t).length);
  for (let l = e; l < n; l += r) {
    let s = t[l];
    s !== void 0 && i.push(s);
  }
  return i;
}
let th = {};
function Qy(t, e) {
  th[t] = e;
}
function Gy(t) {
  return new th[t]();
}
class Yy {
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
    return we(e);
  }
  markerToArray(e) {
    return St(e);
  }
}
Qy("gregory", Yy);
const Zy = /^\s*(\d{4})(-?(\d{2})(-?(\d{2})([T ](\d{2}):?(\d{2})(:?(\d{2})(\.(\d+))?)?(Z|(([-+])(\d{2})(:?(\d{2}))?))?)?)?)?$/;
function qy(t) {
  let e = Zy.exec(t);
  if (e) {
    let n = new Date(Date.UTC(Number(e[1]), e[3] ? Number(e[3]) - 1 : 0, Number(e[5] || 1), Number(e[7] || 0), Number(e[8] || 0), Number(e[10] || 0), e[12] ? +`0.${e[12]}` * 1e3 : 0));
    if (Jp(n)) {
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
class Ky {
  constructor(e) {
    let n = this.timeZone = e.timeZone, r = n !== "local" && n !== "UTC";
    e.namedTimeZoneImpl && r && (this.namedTimeZoneImpl = new e.namedTimeZoneImpl(n)), this.canComputeOffset = !!(!r || this.namedTimeZoneImpl), this.calendarSystem = Gy(e.calendarSystem), this.locale = e.locale, this.weekDow = e.locale.week.dow, this.weekDoy = e.locale.week.doy, e.weekNumberCalculation === "ISO" && (this.weekDow = 1, this.weekDoy = 4), typeof e.firstDay == "number" && (this.weekDow = e.firstDay), typeof e.weekNumberCalculation == "function" && (this.weekNumberFunc = e.weekNumberCalculation), this.weekText = e.weekText != null ? e.weekText : e.locale.options.weekText, this.weekTextLong = (e.weekTextLong != null ? e.weekTextLong : e.locale.options.weekTextLong) || this.weekText, this.cmdFormatter = e.cmdFormatter, this.defaultSeparator = e.defaultSeparator;
  }
  // Creating / Parsing
  createMarker(e) {
    let n = this.createMarkerMeta(e);
    return n === null ? null : n.marker;
  }
  createNowMarker() {
    return this.canComputeOffset ? this.timestampToMarker((/* @__PURE__ */ new Date()).valueOf()) : we(Bc(/* @__PURE__ */ new Date()));
  }
  createMarkerMeta(e) {
    if (typeof e == "string")
      return this.parse(e);
    let n = null;
    return typeof e == "number" ? n = this.timestampToMarker(e) : e instanceof Date ? (e = e.valueOf(), isNaN(e) || (n = this.timestampToMarker(e))) : Array.isArray(e) && (n = we(e)), n === null || !Jp(n) ? null : { marker: n, isTimeUnspecified: !1, forcedTzo: null };
  }
  parse(e) {
    let n = qy(e);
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
    return At(e) === At(n) && r.getMarkerDay(e) === r.getMarkerDay(n) && r.getMarkerMonth(e) === r.getMarkerMonth(n) ? r.getMarkerYear(n) - r.getMarkerYear(e) : null;
  }
  diffWholeMonths(e, n) {
    let { calendarSystem: r } = this;
    return At(e) === At(n) && r.getMarkerDay(e) === r.getMarkerDay(n) ? r.getMarkerMonth(n) - r.getMarkerMonth(e) + (r.getMarkerYear(n) - r.getMarkerYear(e)) * 12 : null;
  }
  // Range / Duration
  greatestWholeUnit(e, n) {
    let r = this.diffWholeYears(e, n);
    return r !== null ? { unit: "year", value: r } : (r = this.diffWholeMonths(e, n), r !== null ? { unit: "month", value: r } : (r = yy(e, n), r !== null ? { unit: "week", value: r } : (r = _l(e, n), r !== null ? { unit: "day", value: r } : (r = hy(e, n), Ns(r) ? { unit: "hour", value: r } : (r = gy(e, n), Ns(r) ? { unit: "minute", value: r } : (r = my(e, n), Ns(r) ? { unit: "second", value: r } : { unit: "millisecond", value: n.valueOf() - e.valueOf() }))))));
  }
  countDurationsBetween(e, n, r) {
    let i;
    return r.years && (i = this.diffWholeYears(e, n), i !== null) ? i / cy(r) : r.months && (i = this.diffWholeMonths(e, n), i !== null) ? i / dy(r) : r.days && (i = _l(e, n), i !== null) ? i / Hn(r) : (n.valueOf() - e.valueOf()) / $r(r);
  }
  // Start-Of
  // these DON'T return zoned-dates. only UTC start-of dates
  startOf(e, n) {
    return n === "year" ? this.startOfYear(e) : n === "month" ? this.startOfMonth(e) : n === "week" ? this.startOfWeek(e) : n === "day" ? $(e) : n === "hour" ? Ey(e) : n === "minute" ? wy(e) : n === "second" ? Sy(e) : null;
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
    return this.weekNumberFunc ? this.weekNumberFunc(this.toDate(e)) : Ay(e, this.weekDow, this.weekDoy);
  }
  // TODO: choke on timeZoneName: long
  format(e, n, r = {}) {
    return n.format({
      marker: e,
      timeZoneOffset: r.forcedTzo != null ? r.forcedTzo : this.offsetForMarker(e)
    }, this);
  }
  formatRange(e, n, r, i = {}) {
    return i.isEndExclusive && (n = zt(n, -1)), r.formatRange({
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
    return n.omitTimeZoneOffset || (n.forcedTzo != null ? r = n.forcedTzo : r = this.offsetForMarker(e)), Cy(e, r, n.omitTime);
  }
  // TimeZone
  timestampToMarker(e) {
    return this.timeZone === "local" ? we(Bc(new Date(e))) : this.timeZone === "UTC" || !this.namedTimeZoneImpl ? new Date(e) : we(this.namedTimeZoneImpl.timestampToArray(e));
  }
  offsetForMarker(e) {
    return this.timeZone === "local" ? -Lc(St(e)).getTimezoneOffset() : this.timeZone === "UTC" ? 0 : this.namedTimeZoneImpl ? this.namedTimeZoneImpl.offsetForArray(St(e)) : null;
  }
  // Conversion
  toDate(e, n) {
    return this.timeZone === "local" ? Lc(St(e)) : this.timeZone === "UTC" ? new Date(e.valueOf()) : this.namedTimeZoneImpl ? new Date(e.valueOf() - this.namedTimeZoneImpl.offsetForArray(St(e)) * 1e3 * 60) : new Date(e.valueOf() - (n || 0));
  }
}
class ti {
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
ti.prototype.classes = {};
ti.prototype.iconClasses = {};
ti.prototype.baseIconClass = "";
ti.prototype.iconOverridePrefix = "";
function Rl(t) {
  t();
  let e = x.debounceRendering, n = [];
  function r(i) {
    n.push(i);
  }
  for (x.debounceRendering = r, Wr(y(Xy, {}), document.createElement("div")); n.length; )
    n.shift()();
  x.debounceRendering = e;
}
class Xy extends Re {
  render() {
    return y("div", {});
  }
  componentDidMount() {
    this.setState({});
  }
}
function nh(t) {
  let e = Rv(t), n = e.Provider;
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
class Jy {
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
const hn = nh({});
function eE(t, e, n, r, i, l, s, o, a, u, c, p, d) {
  return {
    dateEnv: i,
    options: n,
    pluginHooks: s,
    emitter: u,
    dispatch: o,
    getCurrentData: a,
    calendarApi: c,
    viewSpec: t,
    viewApi: e,
    dateProfileGenerator: r,
    theme: l,
    isRtl: n.direction === "rtl",
    addResizeHandler(f) {
      u.on("_resize", f);
    },
    removeResizeHandler(f) {
      u.off("_resize", f);
    },
    createScrollResponder(f) {
      return new Jy(f, u, H(n.scrollTime), n.scrollTimeReset);
    },
    registerInteractiveComponent: p,
    unregisterInteractiveComponent: d
  };
}
class gn extends Re {
  shouldComponentUpdate(e, n) {
    return this.debug && console.log(Lo(e, this.props), Lo(n, this.state)), !Os(this.props, e, this.propEquality) || !Os(this.state, n, this.stateEquality);
  }
  // HACK for freakin' React StrictMode
  safeSetState(e) {
    Os(this.state, Object.assign(Object.assign({}, this.state), e), this.stateEquality) || this.setState(e);
  }
}
gn.addPropsEquality = tE;
gn.addStateEquality = nE;
gn.contextType = hn;
gn.prototype.propEquality = {};
gn.prototype.stateEquality = {};
class V extends gn {
}
V.contextType = hn;
function tE(t) {
  let e = Object.create(this.prototype.propEquality);
  Object.assign(e, t), this.prototype.propEquality = e;
}
function nE(t) {
  let e = Object.create(this.prototype.stateEquality);
  Object.assign(e, t), this.prototype.stateEquality = e;
}
function dt(t, e) {
  typeof t == "function" ? t(e) : t && (t.current = e);
}
class Ya extends V {
  constructor() {
    super(...arguments), this.id = fn(), this.queuedDomNodes = [], this.currentDomNodes = [], this.handleEl = (e) => {
      const { options: n } = this.context, { generatorName: r } = this.props;
      (!n.customRenderingReplaces || !Fo(r, n)) && this.updateElRef(e);
    }, this.updateElRef = (e) => {
      this.props.elRef && dt(this.props.elRef, e);
    };
  }
  render() {
    const { props: e, context: n } = this, { options: r } = n, { customGenerator: i, defaultGenerator: l, renderProps: s } = e, o = rh(e, [], this.handleEl);
    let a = !1, u, c = [], p;
    if (i != null) {
      const d = typeof i == "function" ? i(s, y) : i;
      if (d === !0)
        a = !0;
      else {
        const f = d && typeof d == "object";
        f && "html" in d ? o.dangerouslySetInnerHTML = { __html: d.html } : f && "domNodes" in d ? c = Array.prototype.slice.call(d.domNodes) : (f ? bp(d) : typeof d != "function") ? u = d : p = d;
      }
    } else
      a = !Fo(e.generatorName, r);
    return a && l && (u = l(s)), this.queuedDomNodes = c, this.currentGeneratorMeta = p, y(e.elTag, o, u);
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
      }, r), { elClasses: (r.elClasses || []).filter(rE) }));
    }
  }
  applyQueueudDomNodes() {
    const { queuedDomNodes: e, currentDomNodes: n } = this, r = this.base;
    if (!Pt(e, n)) {
      n.forEach(Gv);
      for (let i of e)
        r.appendChild(i);
      this.currentDomNodes = e;
    }
  }
}
Ya.addPropsEquality({
  elClasses: Pt,
  elStyle: Je,
  elAttrs: Vy,
  renderProps: Je
});
function Fo(t, e) {
  var n;
  return !!(e.handleCustomRendering && t && (!((n = e.customRenderingMetaMap) === null || n === void 0) && n[t]));
}
function rh(t, e, n) {
  const r = Object.assign(Object.assign({}, t.elAttrs), { ref: n });
  return (t.elClasses || e) && (r.className = (t.elClasses || []).concat(e || []).concat(r.className || []).filter(Boolean).join(" ")), t.elStyle && (r.style = t.elStyle), r;
}
function rE(t) {
  return !!t;
}
const ih = nh(0);
class Be extends Re {
  constructor() {
    super(...arguments), this.InnerContent = iE.bind(void 0, this), this.handleEl = (e) => {
      this.el = e, this.props.elRef && (dt(this.props.elRef, e), e && this.didMountMisfire && this.componentDidMount());
    };
  }
  render() {
    const { props: e } = this, n = lE(e.classNameGenerator, e.renderProps);
    if (e.children) {
      const r = rh(e, n, this.handleEl), i = e.children(this.InnerContent, e.renderProps, r);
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
Be.contextType = ih;
function iE(t, e) {
  const n = t.props;
  return y(Ya, Object.assign({ renderProps: n.renderProps, generatorName: n.generatorName, customGenerator: n.customGenerator, defaultGenerator: n.defaultGenerator, renderId: t.context }, e));
}
function lE(t, e) {
  const n = typeof t == "function" ? t(e) : t || [];
  return typeof n == "string" ? [n] : n;
}
class Uo extends V {
  render() {
    let { props: e, context: n } = this, { options: r } = n, i = { view: n.viewApi };
    return y(Be, Object.assign({}, e, { elTag: e.elTag || "div", elClasses: [
      ...lh(e.viewSpec),
      ...e.elClasses || []
    ], renderProps: i, classNameGenerator: r.viewClassNames, generatorName: void 0, didMount: r.viewDidMount, willUnmount: r.viewWillUnmount }), () => e.children);
  }
}
function lh(t) {
  return [
    `fc-${t.type}-view`,
    "fc-view"
  ];
}
function sE(t, e) {
  let n = null, r = null;
  return t.start && (n = e.createMarker(t.start)), t.end && (r = e.createMarker(t.end)), !n && !r || n && r && r < n ? null : { start: n, end: r };
}
function Qc(t, e) {
  let n = [], { start: r } = e, i, l;
  for (t.sort(oE), i = 0; i < t.length; i += 1)
    l = t[i], l.start > r && n.push({ start: r, end: l.start }), l.end > r && (r = l.end);
  return r < e.end && n.push({ start: r, end: e.end }), n;
}
function oE(t, e) {
  return t.start.valueOf() - e.start.valueOf();
}
function an(t, e) {
  let { start: n, end: r } = t, i = null;
  return e.start !== null && (n === null ? n = e.start : n = new Date(Math.max(n.valueOf(), e.start.valueOf()))), e.end != null && (r === null ? r = e.end : r = new Date(Math.min(r.valueOf(), e.end.valueOf()))), (n === null || r === null || n < r) && (i = { start: n, end: r }), i;
}
function aE(t, e) {
  return (t.end === null || e.start === null || t.end > e.start) && (t.start === null || e.end === null || t.start < e.end);
}
function It(t, e) {
  return (t.start === null || e >= t.start) && (t.end === null || e < t.end);
}
function uE(t, e) {
  return e.start != null && t < e.start ? e.start : e.end != null && t >= e.end ? new Date(e.end.valueOf() - 1) : t;
}
function sh(t) {
  let e = Math.floor(pn(t.start, t.end)) || 1, n = $(t.start), r = se(n, e);
  return { start: n, end: r };
}
function Za(t, e = H(0)) {
  let n = null, r = null;
  if (t.end) {
    r = $(t.end);
    let i = t.end.valueOf() - r.valueOf();
    i && i >= $r(e) && (r = se(r, 1));
  }
  return t.start && (n = $(t.start), r && r <= n && (r = se(n, 1))), { start: n, end: r };
}
function cE(t) {
  let e = Za(t);
  return pn(e.start, e.end) > 1;
}
function Di(t, e, n, r) {
  return r === "year" ? H(n.diffWholeYears(t, e), "year") : r === "month" ? H(n.diffWholeMonths(t, e), "month") : vy(t, e);
}
function dE(t, e) {
  switch (e.type) {
    case "CHANGE_DATE":
      return e.dateMarker;
    default:
      return t;
  }
}
function fE(t, e) {
  let n = t.initialDate;
  return n != null ? e.createMarker(n) : ni(t.now, e);
}
function ni(t, e) {
  return typeof t == "function" && (t = t()), t == null ? e.createNowMarker() : e.createMarker(t);
}
class oh {
  constructor(e) {
    this.props = e, this.nowDate = ni(e.nowInput, e.dateEnv), this.initHiddenDays();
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
    return l = this.buildValidRange(), l = this.trimHiddenDays(l), r && (e = uE(e, l)), s = this.buildCurrentRangeInfo(e, n), o = /^(year|month|week|day)$/.test(s.unit), a = this.buildRenderRange(this.trimHiddenDays(s.range), s.unit, o), a = this.trimHiddenDays(a), u = a, i.showNonCurrentDates || (u = an(u, s.range)), u = this.adjustActiveRange(u), u = an(u, l), c = aE(s.range, l), It(a, e) || (e = a.start), {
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
    let e = this.props.validRangeInput, n = typeof e == "function" ? e.call(this.props.calendarApi, this.nowDate) : e;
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
    return H({ day: 1 });
  }
  // Returns a new activeRange to have time values (un-ambiguate)
  // slotMinTime or slotMaxTime causes the range to expand.
  adjustActiveRange(e) {
    let { dateEnv: n, usesMinMaxTime: r, slotMinTime: i, slotMaxTime: l } = this.props, { start: s, end: o } = e;
    return r && (Hn(i) < 0 && (s = $(s), s = n.add(s, i)), Hn(l) > 1 && (o = $(o), o = se(o, -1), o = n.add(o, l))), { start: s, end: o };
  }
  // Builds the "current" range when it is specified as an explicit duration.
  // `unit` is the already-computed greatestDurationDenominator unit of duration.
  buildRangeFromDuration(e, n, r, i) {
    let { dateEnv: l, dateAlignment: s } = this.props, o, a, u;
    if (!s) {
      let { dateIncrement: p } = this.props;
      p && $r(p) < $r(r) ? s = Bo(p).unit : s = i;
    }
    Hn(r) <= 1 && this.isHiddenDay(o) && (o = this.skipHiddenDays(o, n), o = $(o));
    function c() {
      o = l.startOf(e, s), a = l.add(o, r), u = { start: o, end: a };
    }
    return c(), this.trimHiddenDays(u) || (e = this.skipHiddenDays(e, n), c()), u;
  }
  // Builds the "current" range when a dayCount is specified.
  buildRangeFromDayCount(e, n, r) {
    let { dateEnv: i, dateAlignment: l } = this.props, s = 0, o = e, a;
    l && (o = i.startOf(o, l)), o = $(o), o = this.skipHiddenDays(o, n), a = o;
    do
      a = se(a, 1), this.isHiddenDay(a) || (s += 1);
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
    return n || ((r = this.props.dateAlignment) ? H(1, r) : e || H({ days: 1 }));
  }
  refineRange(e) {
    if (e) {
      let n = sE(e, this.props.dateEnv);
      return n && (n = Za(n)), n;
    }
    return null;
  }
  /* Hidden Days
  ------------------------------------------------------------------------------------------------------------------*/
  // Initializes internal variables related to calculating hidden days-of-week
  initHiddenDays() {
    let e = this.props.hiddenDays || [], n = [], r = 0, i;
    for (this.props.weekends === !1 && e.push(0, 6), i = 0; i < 7; i += 1)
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
      e = se(e, n);
    return e;
  }
}
function qa(t, e, n, r) {
  return {
    instanceId: fn(),
    defId: t,
    range: e,
    forcedStartTzo: n ?? null,
    forcedEndTzo: r ?? null
  };
}
function pE(t, e, n, r) {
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
      let p = hE(u, c, e, r, i.recurringTypes);
      for (let d of p) {
        let f = qa(a, {
          start: d,
          end: r.add(d, c)
        });
        o[f.instanceId] = f;
      }
    }
  }
  return { defs: s, instances: o };
}
function hE(t, e, n, r, i) {
  let s = i[t.recurringDef.typeId].expand(t.recurringDef.typeData, {
    start: r.subtract(n.start, e),
    end: n.end
  }, r);
  return t.allDay && (s = s.map($)), s;
}
const Gi = {
  id: String,
  groupId: String,
  title: String,
  url: String,
  interactive: Boolean
}, ah = {
  start: w,
  end: w,
  date: w,
  allDay: Boolean
}, gE = Object.assign(Object.assign(Object.assign({}, Gi), ah), { extendedProps: w });
function uh(t, e, n, r, i = Ka(n), l, s) {
  let { refined: o, extra: a } = ch(t, n, i), u = vE(e, n), c = pE(o, u, n.dateEnv, n.pluginHooks.recurringTypes);
  if (c) {
    let d = jo(o, a, e ? e.sourceId : "", c.allDay, !!c.duration, n, l);
    return d.recurringDef = {
      typeId: c.typeId,
      typeData: c.typeData,
      duration: c.duration
    }, { def: d, instance: null };
  }
  let p = mE(o, u, n, r);
  if (p) {
    let d = jo(o, a, e ? e.sourceId : "", p.allDay, p.hasEnd, n, l), f = qa(d.defId, p.range, p.forcedStartTzo, p.forcedEndTzo);
    return s && d.publicId && s[d.publicId] && (f.instanceId = s[d.publicId]), { def: d, instance: f };
  }
  return null;
}
function ch(t, e, n = Ka(e)) {
  return $a(t, n);
}
function Ka(t) {
  return Object.assign(Object.assign(Object.assign({}, Tl), gE), t.pluginHooks.eventRefiners);
}
function jo(t, e, n, r, i, l, s) {
  let o = {
    title: t.title || "",
    groupId: t.groupId || "",
    publicId: t.id || "",
    url: t.url || "",
    recurringDef: null,
    defId: (s && t.id ? s[t.id] : "") || fn(),
    sourceId: n,
    allDay: r,
    hasEnd: i,
    interactive: t.interactive,
    ui: bl(t, l),
    extendedProps: Object.assign(Object.assign({}, t.extendedProps || {}), e)
  };
  for (let a of l.pluginHooks.eventDefMemberAdders)
    Object.assign(o, a(t));
  return Object.freeze(o.ui.classNames), Object.freeze(o.extendedProps), o;
}
function mE(t, e, n, r) {
  let { allDay: i } = t, l, s = null, o = !1, a, u = null, c = t.start != null ? t.start : t.date;
  if (l = n.dateEnv.createMarkerMeta(c), l)
    s = l.marker;
  else if (!r)
    return null;
  return t.end != null && (a = n.dateEnv.createMarkerMeta(t.end)), i == null && (e != null ? i = e : i = (!l || l.isTimeUnspecified) && (!a || a.isTimeUnspecified)), i && s && (s = $(s)), a && (u = a.marker, i && (u = $(u)), s && u <= s && (u = null)), u ? o = !0 : r || (o = n.options.forceEventDuration || !1, u = n.dateEnv.add(s, i ? n.options.defaultAllDayEventDuration : n.options.defaultTimedEventDuration)), {
    allDay: i,
    hasEnd: o,
    range: { start: s, end: u },
    forcedStartTzo: l ? l.forcedTzo : null,
    forcedEndTzo: a ? a.forcedTzo : null
  };
}
function vE(t, e) {
  let n = null;
  return t && (n = t.defaultAllDay), n == null && (n = e.options.defaultAllDay), n;
}
function Qr(t, e, n, r, i, l) {
  let s = un(), o = Ka(n);
  for (let a of t) {
    let u = uh(a, e, n, r, o, i, l);
    u && Vo(u, s);
  }
  return s;
}
function Vo(t, e = un()) {
  return e.defs[t.def.defId] = t.def, t.instance && (e.instances[t.instance.instanceId] = t.instance), e;
}
function yE(t, e) {
  let n = t.instances[e];
  if (n) {
    let r = t.defs[n.defId], i = Ja(t, (l) => EE(r, l));
    return i.defs[r.defId] = r, i.instances[n.instanceId] = n, i;
  }
  return un();
}
function EE(t, e) {
  return !!(t.groupId && t.groupId === e.groupId);
}
function un() {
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
function wE(t, e) {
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
function SE(t, e) {
  return Array.isArray(t) ? Qr(t, null, e, !0) : typeof t == "object" && t ? Qr([t], null, e, !0) : t != null ? String(t) : null;
}
function Gc(t) {
  return Array.isArray(t) ? t : typeof t == "string" ? t.split(/\s+/) : [];
}
const Tl = {
  display: String,
  editable: Boolean,
  startEditable: Boolean,
  durationEditable: Boolean,
  constraint: w,
  overlap: w,
  allow: w,
  className: Gc,
  classNames: Gc,
  color: String,
  backgroundColor: String,
  borderColor: String,
  textColor: String
}, AE = {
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
function bl(t, e) {
  let n = SE(t.constraint, e);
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
function _E(t) {
  return t.reduce(CE, AE);
}
function CE(t, e) {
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
const kE = {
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
function dh(t, e, n = fh(e)) {
  let r;
  if (typeof t == "string" ? r = { url: t } : typeof t == "function" || Array.isArray(t) ? r = { events: t } : typeof t == "object" && t && (r = t), r) {
    let { refined: i, extra: l } = $a(r, n), s = DE(i, e);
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
        sourceId: fn(),
        sourceDefId: s.sourceDefId,
        meta: s.meta,
        ui: bl(i, e),
        extendedProps: l
      };
  }
  return null;
}
function fh(t) {
  return Object.assign(Object.assign(Object.assign({}, Tl), kE), t.pluginHooks.eventSourceRefiners);
}
function DE(t, e) {
  let n = e.pluginHooks.eventSourceDefs;
  for (let r = n.length - 1; r >= 0; r -= 1) {
    let l = n[r].parseMeta(t);
    if (l)
      return { sourceDefId: r, meta: l };
  }
  return null;
}
function RE(t, e, n, r, i) {
  switch (e.type) {
    case "RECEIVE_EVENTS":
      return TE(t, n[e.sourceId], e.fetchId, e.fetchRange, e.rawEvents, i);
    case "RESET_RAW_EVENTS":
      return bE(t, n[e.sourceId], e.rawEvents, r.activeRange, i);
    case "ADD_EVENTS":
      return xE(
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
      return wE(t, e.eventStore);
    case "REMOVE_EVENT_SOURCE":
      return hh(t, e.sourceId);
    case "REMOVE_ALL_EVENT_SOURCES":
      return Ja(t, (l) => !l.sourceId);
    case "REMOVE_ALL_EVENTS":
      return un();
    default:
      return t;
  }
}
function TE(t, e, n, r, i, l) {
  if (e && // not already removed
  n === e.latestFetchId) {
    let s = Qr(ph(i, e, l), e, l);
    return r && (s = ri(s, r, l)), Xa(hh(t, e.sourceId), s);
  }
  return t;
}
function bE(t, e, n, r, i) {
  const { defIdMap: l, instanceIdMap: s } = NE(t);
  let o = Qr(ph(n, e, i), e, i, !1, l, s);
  return ri(o, r, i);
}
function ph(t, e, n) {
  let r = n.options.eventDataTransform, i = e ? e.eventDataTransform : null;
  return i && (t = Yc(t, i)), r && (t = Yc(t, r)), t;
}
function Yc(t, e) {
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
function xE(t, e, n, r) {
  return n && (e = ri(e, n, r)), Xa(t, e);
}
function Zc(t, e, n) {
  let { defs: r } = t, i = ei(t.instances, (l) => r[l.defId].allDay ? l : Object.assign(Object.assign({}, l), { range: {
    start: n.createMarker(e.toDate(l.range.start, l.forcedStartTzo)),
    end: n.createMarker(e.toDate(l.range.end, l.forcedEndTzo))
  }, forcedStartTzo: n.canComputeOffset ? null : l.forcedStartTzo, forcedEndTzo: n.canComputeOffset ? null : l.forcedEndTzo }));
  return { defs: r, instances: i };
}
function hh(t, e) {
  return Ja(t, (n) => n.sourceId !== e);
}
function NE(t) {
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
class IE {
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
    ME(this.handlers, e, n);
  }
  off(e, n) {
    OE(this.handlers, e, n);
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
function ME(t, e, n) {
  (t[e] || (t[e] = [])).push(n);
}
function OE(t, e, n) {
  n ? t[e] && (t[e] = t[e].filter((r) => r !== n)) : delete t[e];
}
const PE = {
  startTime: "09:00",
  endTime: "17:00",
  daysOfWeek: [1, 2, 3, 4, 5],
  display: "inverse-background",
  classNames: "fc-non-business",
  groupId: "_businessHours"
  // so multiple defs get grouped
};
function zE(t, e) {
  return Qr(HE(t), null, e);
}
function HE(t) {
  let e;
  return t === !0 ? e = [{}] : Array.isArray(t) ? e = t.filter((n) => n.daysOfWeek) : typeof t == "object" && t ? e = [t] : e = [], e = e.map((n) => Object.assign(Object.assign({}, PE), n)), e;
}
function BE(t, e, n) {
  n.emitter.trigger("select", Object.assign(Object.assign({}, FE(t, n)), { jsEvent: null, view: n.viewApi || n.calendarApi.view }));
}
function LE(t, e) {
  e.emitter.trigger("unselect", {
    jsEvent: t ? t.origEvent : null,
    view: e.viewApi || e.calendarApi.view
  });
}
function FE(t, e) {
  let n = {};
  for (let r of e.pluginHooks.dateSpanTransforms)
    Object.assign(n, r(t, e));
  return Object.assign(n, JE(t, e.dateEnv)), n;
}
function qc(t, e, n) {
  let { dateEnv: r, options: i } = n, l = e;
  return t ? (l = $(l), l = r.add(l, i.defaultAllDayEventDuration)) : l = r.add(l, i.defaultTimedEventDuration), l;
}
function UE(t, e, n, r) {
  let i = mh(t.defs, e), l = un();
  for (let s in t.defs) {
    let o = t.defs[s];
    l.defs[s] = jE(o, i[s], n, r);
  }
  for (let s in t.instances) {
    let o = t.instances[s], a = l.defs[o.defId];
    l.instances[s] = VE(o, a, i[o.defId], n, r);
  }
  return l;
}
function jE(t, e, n, r) {
  let i = n.standardProps || {};
  i.hasEnd == null && e.durationEditable && (n.startDelta || n.endDelta) && (i.hasEnd = !0);
  let l = Object.assign(Object.assign(Object.assign({}, t), i), { ui: Object.assign(Object.assign({}, t.ui), i.ui) });
  n.extendedProps && (l.extendedProps = Object.assign(Object.assign({}, l.extendedProps), n.extendedProps));
  for (let s of r.pluginHooks.eventDefMutationAppliers)
    s(l, n, r);
  return !l.hasEnd && r.options.forceEventDuration && (l.hasEnd = !0), l;
}
function VE(t, e, n, r, i) {
  let { dateEnv: l } = i, s = r.standardProps && r.standardProps.allDay === !0, o = r.standardProps && r.standardProps.hasEnd === !1, a = Object.assign({}, t);
  return s && (a.range = sh(a.range)), r.datesDelta && n.startEditable && (a.range = {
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
    end: qc(e.allDay, a.range.start, i)
  }), e.allDay && (a.range = {
    start: $(a.range.start),
    end: $(a.range.end)
  }), a.range.end < a.range.start && (a.range.end = qc(e.allDay, a.range.start, i)), a;
}
class yn {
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
class Oe {
  // instance will be null if expressing a recurring event that has no current instances,
  // OR if trying to validate an incoming external event that has no dates assigned
  constructor(e, n, r) {
    this._context = e, this._def = n, this._instance = r || null;
  }
  /*
  TODO: make event struct more responsible for this
  */
  setProp(e, n) {
    if (e in ah)
      console.warn("Could not set date-related prop 'name'. Use one of the date-related methods instead.");
    else if (e === "id")
      n = Gi[e](n), this.mutate({
        standardProps: { publicId: n }
        // hardcoded internal name
      });
    else if (e in Gi)
      n = Gi[e](n), this.mutate({
        standardProps: { [e]: n }
      });
    else if (e in Tl) {
      let r = Tl[e](n);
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
      r.allDay === !0 && (a = sh(a));
      let u = Di(a.start, s, i, r.granularity);
      if (o) {
        let c = Di(a.end, o, i, r.granularity);
        ay(u, c) ? this.mutate({ datesDelta: u, standardProps: l }) : this.mutate({ startDelta: u, endDelta: c, standardProps: l });
      } else
        l.hasEnd = !1, this.mutate({ datesDelta: u, standardProps: l });
    }
  }
  moveStart(e) {
    let n = H(e);
    n && this.mutate({ startDelta: n });
  }
  moveEnd(e) {
    let n = H(e);
    n && this.mutate({ endDelta: n });
  }
  moveDates(e) {
    let n = H(e);
    n && this.mutate({ datesDelta: n });
  }
  setAllDay(e, n = {}) {
    let r = { allDay: e }, { maintainDuration: i } = n;
    i == null && (i = this._context.options.allDayMaintainDuration), this._def.allDay !== e && (r.hasEnd = i), this.mutate({ standardProps: r });
  }
  formatRange(e) {
    let { dateEnv: n } = this._context, r = this._instance, i = ee(e);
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
      let r = this._def, i = this._context, { eventStore: l } = i.getCurrentData(), s = yE(l, n.instanceId);
      s = UE(s, {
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
      let a = new Oe(i, r, n);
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
    let e = this._context, n = gh(this);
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
    return e ? new yn(this._context, this._context.getCurrentData().eventSources[e]) : null;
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
function gh(t) {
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
    a.instanceId !== s && l.push(new Oe(e, u, a));
  }
  return l;
}
function Wo(t, e, n, r) {
  let i = {}, l = {}, s = {}, o = [], a = [], u = mh(t.defs, e);
  for (let c in t.defs) {
    let p = t.defs[c];
    u[p.defId].display === "inverse-background" && (p.groupId ? (i[p.groupId] = [], s[p.groupId] || (s[p.groupId] = p)) : l[c] = []);
  }
  for (let c in t.instances) {
    let p = t.instances[c], d = t.defs[p.defId], f = u[d.defId], v = p.range, E = !d.allDay && r ? Za(v, r) : v, A = an(E, n);
    A && (f.display === "inverse-background" ? d.groupId ? i[d.groupId].push(A) : l[p.defId].push(A) : f.display !== "none" && (f.display === "background" ? o : a).push({
      def: d,
      ui: f,
      instance: p,
      range: A,
      isStart: E.start && E.start.valueOf() === A.start.valueOf(),
      isEnd: E.end && E.end.valueOf() === A.end.valueOf()
    }));
  }
  for (let c in i) {
    let p = i[c], d = Qc(p, n);
    for (let f of d) {
      let v = s[c], E = u[v.defId];
      o.push({
        def: v,
        ui: E,
        instance: null,
        range: f,
        isStart: !1,
        isEnd: !1
      });
    }
  }
  for (let c in l) {
    let p = l[c], d = Qc(p, n);
    for (let f of d)
      o.push({
        def: t.defs[c],
        ui: u[c],
        instance: null,
        range: f,
        isStart: !1,
        isEnd: !1
      });
  }
  return { bg: o, fg: a };
}
function Kc(t, e) {
  t.fcSeg = e;
}
function $o(t) {
  return t.fcSeg || t.parentNode.fcSeg || // for the harness
  null;
}
function mh(t, e) {
  return ei(t, (n) => vh(n, e));
}
function vh(t, e) {
  let n = [];
  return e[""] && n.push(e[""]), e[t.defId] && n.push(e[t.defId]), n.push(t.ui), _E(n);
}
function yh(t, e) {
  let n = t.map(WE);
  return n.sort((r, i) => ny(r, i, e)), n.map((r) => r._seg);
}
function WE(t) {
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
function $E(t, e) {
  let { pluginHooks: n } = e, r = n.isDraggableTransformers, { def: i, ui: l } = t.eventRange, s = l.startEditable;
  for (let o of r)
    s = o(s, i, l, e);
  return s;
}
function QE(t, e) {
  return t.isStart && t.eventRange.ui.durationEditable && e.options.eventResizableFromStart;
}
function GE(t, e) {
  return t.isEnd && t.eventRange.ui.durationEditable;
}
function Cr(t, e, n, r, i, l, s) {
  let { dateEnv: o, options: a } = n, { displayEventTime: u, displayEventEnd: c } = a, p = t.eventRange.def, d = t.eventRange.instance;
  u == null && (u = r !== !1), c == null && (c = i !== !1);
  let f = d.range.start, v = d.range.end, E = l || t.start || t.eventRange.range.start, A = s || t.end || t.eventRange.range.end, h = $(f).valueOf() === $(E).valueOf(), g = $(zt(v, -1)).valueOf() === $(zt(A, -1)).valueOf();
  return u && !p.allDay && (h || g) ? (E = h ? f : E, A = g ? v : A, c && p.hasEnd ? o.formatRange(E, A, e, {
    forcedStartTzo: l ? null : d.forcedStartTzo,
    forcedEndTzo: s ? null : d.forcedEndTzo
  }) : o.format(E, e, {
    forcedTzo: l ? null : d.forcedStartTzo
    // nooooo, same
  })) : "";
}
function Bn(t, e, n) {
  let r = t.eventRange.range;
  return {
    isPast: r.end <= (n || e.start),
    isFuture: r.start >= (n || e.end),
    isToday: e && It(e, r.start)
  };
}
function YE(t) {
  let e = ["fc-event"];
  return t.isMirror && e.push("fc-event-mirror"), t.isDraggable && e.push("fc-event-draggable"), (t.isStartResizable || t.isEndResizable) && e.push("fc-event-resizable"), t.isDragging && e.push("fc-event-dragging"), t.isResizing && e.push("fc-event-resizing"), t.isSelected && e.push("fc-event-selected"), t.isStart && e.push("fc-event-start"), t.isEnd && e.push("fc-event-end"), t.isPast && e.push("fc-event-past"), t.isToday && e.push("fc-event-today"), t.isFuture && e.push("fc-event-future"), e;
}
function ZE(t) {
  return t.instance ? t.instance.instanceId : `${t.def.defId}:${t.range.start.toISOString()}`;
}
function tu(t, e) {
  let { def: n, instance: r } = t.eventRange, { url: i } = n;
  if (i)
    return { href: i };
  let { emitter: l, options: s } = e, { eventInteractive: o } = s;
  return o == null && (o = n.interactive, o == null && (o = !!l.hasHandlers("eventClick"))), o ? Xp((a) => {
    l.trigger("eventClick", {
      el: a.target,
      event: new Oe(e, n, r),
      jsEvent: a,
      view: e.viewApi
    });
  }) : {};
}
const qE = {
  start: w,
  end: w,
  allDay: Boolean
};
function KE(t, e, n) {
  let r = XE(t, e), { range: i } = r;
  if (!i.start)
    return null;
  if (!i.end) {
    if (n == null)
      return null;
    i.end = e.add(i.start, n);
  }
  return r;
}
function XE(t, e) {
  let { refined: n, extra: r } = $a(t, qE), i = n.start ? e.createMarkerMeta(n.start) : null, l = n.end ? e.createMarkerMeta(n.end) : null, { allDay: s } = n;
  return s == null && (s = i && i.isTimeUnspecified && (!l || l.isTimeUnspecified)), Object.assign({ range: {
    start: i ? i.marker : null,
    end: l ? l.marker : null
  }, allDay: s }, r);
}
function JE(t, e) {
  return Object.assign(Object.assign({}, wh(t.range, e, t.allDay)), { allDay: t.allDay });
}
function Eh(t, e, n) {
  return Object.assign(Object.assign({}, wh(t, e, n)), { timeZone: e.timeZone });
}
function wh(t, e, n) {
  return {
    start: e.toDate(t.start),
    end: e.toDate(t.end),
    startStr: e.formatIso(t.start, { omitTime: n }),
    endStr: e.formatIso(t.end, { omitTime: n })
  };
}
function e0(t, e, n) {
  let r = ch({ editable: !1 }, n), i = jo(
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
    ui: vh(i, e),
    instance: qa(i.defId, t.range),
    range: t.range,
    isStart: !0,
    isEnd: !0
  };
}
function t0(t, e, n) {
  let r = !1, i = function(o) {
    r || (r = !0, e(o));
  }, l = function(o) {
    r || (r = !0, n(o));
  }, s = t(i, l);
  s && typeof s.then == "function" && s.then(i, l);
}
class Xc extends Error {
  constructor(e, n) {
    super(e), this.response = n;
  }
}
function n0(t, e, n) {
  t = t.toUpperCase();
  const r = {
    method: t
  };
  return t === "GET" ? e += (e.indexOf("?") === -1 ? "?" : "&") + new URLSearchParams(n) : (r.body = new URLSearchParams(n), r.headers = {
    "Content-Type": "application/x-www-form-urlencoded"
  }), fetch(e, r).then((i) => {
    if (i.ok)
      return i.json().then((l) => [l, i], () => {
        throw new Xc("Failure parsing JSON", i);
      });
    throw new Xc("Request failed", i);
  });
}
let Ps;
function Sh() {
  return Ps == null && (Ps = r0()), Ps;
}
function r0() {
  if (typeof document > "u")
    return !0;
  let t = document.createElement("div");
  t.style.position = "absolute", t.style.top = "0px", t.style.left = "0px", t.innerHTML = "<table><tr><td><div></div></td></tr></table>", t.querySelector("table").style.height = "100px", t.querySelector("div").style.height = "100%", document.body.appendChild(t);
  let n = t.querySelector("div").offsetHeight > 0;
  return document.body.removeChild(t), n;
}
class i0 extends V {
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
    return Sh() || s.push("fc-liquid-hack"), e.children(s, l, i, r);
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
class Ah {
  constructor(e) {
    this.component = e.component, this.isHitComboAllowed = e.isHitComboAllowed || null;
  }
  destroy() {
  }
}
function l0(t, e) {
  return {
    component: t,
    el: e.el,
    useEventCenter: e.useEventCenter != null ? e.useEventCenter : !0,
    isHitComboAllowed: e.isHitComboAllowed || null
  };
}
const Jc = {};
class s0 {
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
      dateMarker: ni(e.calendarOptions.now, e.dateEnv)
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
    let n = this.getCurrentData(), r = H(e);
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
    return r.format(r.createMarker(e), ee(n));
  }
  // `settings` is for formatter AND isEndExclusive
  formatRange(e, n, r) {
    let { dateEnv: i } = this.getCurrentData();
    return i.formatRange(i.createMarker(e), i.createMarker(n), ee(r), r);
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
    let i = this.getCurrentData(), l = KE(r, i.dateEnv, H({ days: 1 }));
    l && (this.dispatch({ type: "SELECT_DATES", selection: l }), BE(l, null, i));
  }
  unselect(e) {
    let n = this.getCurrentData();
    n.dateSelection && (this.dispatch({ type: "UNSELECT_DATES" }), LE(e, n));
  }
  // Public Events API
  // -----------------------------------------------------------------------------------------------------------------
  addEvent(e, n) {
    if (e instanceof Oe) {
      let s = e._def, o = e._instance;
      return this.getCurrentData().eventStore.defs[s.defId] || (this.dispatch({
        type: "ADD_EVENTS",
        eventStore: Vo({ def: s, instance: o })
        // TODO: better util for two args?
      }), this.triggerEventAdd(e)), e;
    }
    let r = this.getCurrentData(), i;
    if (n instanceof yn)
      i = n.internalEventSource;
    else if (typeof n == "boolean")
      n && ([i] = Ga(r.eventSources));
    else if (n != null) {
      let s = this.getEventSourceById(n);
      if (!s)
        return console.warn(`Could not find an event source with ID "${n}"`), null;
      i = s.internalEventSource;
    }
    let l = uh(e, i, r, !1);
    if (l) {
      let s = new Oe(r, l.def, l.def.recurringDef ? null : l.instance);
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
          eventStore: gh(e)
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
          return new Oe(n, s, null);
        for (let o in i) {
          let a = i[o];
          if (a.defId === s.defId)
            return new Oe(n, s, a);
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
      r.push(new yn(e, n[i]));
    return r;
  }
  getEventSourceById(e) {
    let n = this.getCurrentData(), r = n.eventSources;
    e = String(e);
    for (let i in r)
      if (r[i].publicId === e)
        return new yn(n, r[i]);
    return null;
  }
  addEventSource(e) {
    let n = this.getCurrentData();
    if (e instanceof yn)
      return n.eventSources[e.internalEventSource.sourceId] || this.dispatch({
        type: "ADD_EVENT_SOURCES",
        sources: [e.internalEventSource]
      }), e;
    let r = dh(e, n);
    return r ? (this.dispatch({ type: "ADD_EVENT_SOURCES", sources: [r] }), new yn(n, r)) : null;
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
    let n = H(e);
    n && this.trigger("_scrollRequest", { time: n });
  }
}
function o0(t, e) {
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
    isDisabled: !!(r && !It(r.activeRange, t)),
    isOther: !!(r && !It(r.currentRange, t)),
    isToday: !!(e && It(e, t)),
    isPast: !!(n ? t < n : e && t < e.start),
    isFuture: !!(n ? t > n : e && t >= e.end)
  };
}
function Yl(t, e) {
  let n = [
    "fc-day",
    `fc-day-${fy[t.dow]}`
  ];
  return t.isDisabled ? n.push("fc-day-disabled") : (t.isToday && (n.push("fc-day-today"), n.push(e.getClass("today"))), t.isPast && n.push("fc-day-past"), t.isFuture && n.push("fc-day-future"), t.isOther && n.push("fc-day-other")), n;
}
const a0 = ee({ year: "numeric", month: "long", day: "numeric" }), u0 = ee({ week: "long" });
function Gr(t, e, n = "day", r = !0) {
  const { dateEnv: i, options: l, calendarApi: s } = t;
  let o = i.format(e, n === "week" ? u0 : a0);
  if (l.navLinks) {
    let a = i.toDate(e);
    const u = (c) => {
      let p = n === "day" ? l.navLinkDayClick : n === "week" ? l.navLinkWeekClick : null;
      typeof p == "function" ? p.call(s, i.toDate(e), c) : (typeof p == "string" && (n = p), s.zoomTo(e, n));
    };
    return Object.assign({ title: Ar(l.navLinkHint, [o, a], o), "data-navlink": "" }, r ? Kp(u) : { onClick: u });
  }
  return { "aria-label": o };
}
let zs;
function c0() {
  return zs || (zs = d0()), zs;
}
function d0() {
  let t = document.createElement("div");
  t.style.overflow = "scroll", t.style.position = "absolute", t.style.top = "-9999px", t.style.left = "-9999px", document.body.appendChild(t);
  let e = f0(t);
  return document.body.removeChild(t), e;
}
function f0(t) {
  return {
    x: t.offsetHeight - t.clientHeight,
    y: t.offsetWidth - t.clientWidth
  };
}
function p0(t) {
  let e = h0(t), n = t.getBoundingClientRect();
  for (let r of e) {
    let i = o0(n, r.getBoundingClientRect());
    if (i)
      n = i;
    else
      return null;
  }
  return n;
}
function h0(t) {
  let e = [];
  for (; t instanceof HTMLElement; ) {
    let n = window.getComputedStyle(t);
    if (n.position === "fixed")
      break;
    /(auto|scroll)/.test(n.overflow + n.overflowY + n.overflowX) && e.push(t), t = t.parentNode;
  }
  return e;
}
class xl {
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
class Ft extends V {
  constructor() {
    super(...arguments), this.uid = fn();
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
    !nt(e, ".fc-event-mirror");
  }
  isValidDateDownEl(e) {
    return !nt(e, ".fc-event:not(.fc-bg-event)") && !nt(e, ".fc-more-link") && // a "more.." link
    !nt(e, "a[data-navlink]") && // a clickable nav link
    !nt(e, ".fc-popover");
  }
}
class g0 {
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
      const i = Object.assign(Object.assign({}, n), { span: _h(n.span, e.touchingEntry.span) });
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
    n.lateral === -1 ? (Hs(i, n.level, n.levelCoord), Hs(r, n.level, [e])) : Hs(r[n.level], n.lateral, e), this.stackCnts[kr(e)] = n.stackCnt;
  }
  /*
  does not care about limits
  */
  findInsertion(e) {
    let { levelCoords: n, entriesByLevel: r, strictOrder: i, stackCnts: l } = this, s = n.length, o = 0, a = -1, u = -1, c = null, p = 0;
    for (let v = 0; v < s; v += 1) {
      const E = n[v];
      if (!i && E >= o + this.getEntryThickness(e))
        break;
      let A = r[v], h, g = td(A, e.span.start, ed), m = g[0] + g[1];
      for (
        ;
        // loop through entries that horizontally intersect
        (h = A[m]) && // but not past the whole entry list
        h.span.start < e.span.end;
      ) {
        let S = E + this.getEntryThickness(h);
        S > o && (o = S, c = h, a = v, u = m), S === o && (p = Math.max(p, l[kr(h)] + 1)), m += 1;
      }
    }
    let d = 0;
    if (c)
      for (d = a + 1; d < s && n[d] < o; )
        d += 1;
    let f = -1;
    return d < s && n[d] === o && (f = td(r[d], e.span.end, ed)[0]), {
      touchingLevel: a,
      touchingLateral: u,
      touchingEntry: c,
      stackCnt: p,
      levelCoord: o,
      level: d,
      lateral: f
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
function ed(t) {
  return t.span.end;
}
function kr(t) {
  return t.index + ":" + t.span.start;
}
function _h(t, e) {
  let n = Math.max(t.start, e.start), r = Math.min(t.end, e.end);
  return n < r ? { start: n, end: r } : null;
}
function Hs(t, e, n) {
  t.splice(e, 0, n);
}
function td(t, e, n) {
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
function m0(t, e) {
  return !t || e > 10 ? ee({ weekday: "short" }) : e > 1 ? ee({ weekday: "short", month: "numeric", day: "numeric", omitCommas: !0 }) : ee({ weekday: "long" });
}
const Ch = "fc-col-header-cell";
function kh(t) {
  return t.text;
}
class v0 extends V {
  render() {
    let { dateEnv: e, options: n, theme: r, viewApi: i } = this.context, { props: l } = this, { date: s, dateProfile: o } = l, a = nu(s, l.todayRange, null, o), u = [Ch].concat(Yl(a, r)), c = e.format(s, l.dayHeaderFormat), p = !a.isDisabled && l.colCnt > 1 ? Gr(this.context, s) : {}, d = Object.assign(Object.assign(Object.assign({ date: e.toDate(s), view: i }, l.extraRenderProps), { text: c }), a);
    return y(Be, { elTag: "th", elClasses: u, elAttrs: Object.assign({ role: "columnheader", colSpan: l.colSpan, "data-date": a.isDisabled ? void 0 : Jr(s) }, l.extraDataAttrs), renderProps: d, generatorName: "dayHeaderContent", customGenerator: n.dayHeaderContent, defaultGenerator: kh, classNameGenerator: n.dayHeaderClassNames, didMount: n.dayHeaderDidMount, willUnmount: n.dayHeaderWillUnmount }, (f) => y("div", { className: "fc-scrollgrid-sync-inner" }, !a.isDisabled && y(f, { elTag: "a", elAttrs: p, elClasses: [
      "fc-col-header-cell-cushion",
      l.isSticky && "fc-sticky"
    ] })));
  }
}
const y0 = ee({ weekday: "long" });
class E0 extends V {
  render() {
    let { props: e } = this, { dateEnv: n, theme: r, viewApi: i, options: l } = this.context, s = se(/* @__PURE__ */ new Date(2592e5), e.dow), o = {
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
    return y(Be, { elTag: "th", elClasses: [
      Ch,
      ...Yl(o, r),
      ...e.extraClassNames || []
    ], elAttrs: Object.assign({ role: "columnheader", colSpan: e.colSpan }, e.extraDataAttrs), renderProps: u, generatorName: "dayHeaderContent", customGenerator: l.dayHeaderContent, defaultGenerator: kh, classNameGenerator: l.dayHeaderClassNames, didMount: l.dayHeaderDidMount, willUnmount: l.dayHeaderWillUnmount }, (c) => y(
      "div",
      { className: "fc-scrollgrid-sync-inner" },
      y(c, { elTag: "a", elClasses: [
        "fc-col-header-cell-cushion",
        e.isSticky && "fc-sticky"
      ], elAttrs: {
        "aria-label": n.format(s, y0)
      } })
    ));
  }
}
class Zl extends Re {
  constructor(e, n) {
    super(e, n), this.initialNowDate = ni(n.options.now, n.dateEnv), this.initialNowQueriedMs = (/* @__PURE__ */ new Date()).valueOf(), this.state = this.computeTiming().currentState;
  }
  render() {
    let { props: e, state: n } = this;
    return e.children(n.nowDate, n.todayRange);
  }
  componentDidMount() {
    this.setTimeout();
  }
  componentDidUpdate(e) {
    e.unit !== this.props.unit && (this.clearTimeout(), this.setTimeout());
  }
  componentWillUnmount() {
    this.clearTimeout();
  }
  computeTiming() {
    let { props: e, context: n } = this, r = zt(this.initialNowDate, (/* @__PURE__ */ new Date()).valueOf() - this.initialNowQueriedMs), i = n.dateEnv.startOf(r, e.unit), l = n.dateEnv.add(i, H(1, e.unit)), s = l.valueOf() - r.valueOf();
    return s = Math.min(1e3 * 60 * 60 * 24, s), {
      currentState: { nowDate: i, todayRange: nd(i) },
      nextState: { nowDate: l, todayRange: nd(l) },
      waitMs: s
    };
  }
  setTimeout() {
    let { nextState: e, waitMs: n } = this.computeTiming();
    this.timeoutId = setTimeout(() => {
      this.setState(e, () => {
        this.setTimeout();
      });
    }, n);
  }
  clearTimeout() {
    this.timeoutId && clearTimeout(this.timeoutId);
  }
}
Zl.contextType = hn;
function nd(t) {
  let e = $(t), n = se(e, 1);
  return { start: e, end: n };
}
class w0 extends V {
  constructor() {
    super(...arguments), this.createDayHeaderFormatter = P(S0);
  }
  render() {
    let { context: e } = this, { dates: n, dateProfile: r, datesRepDistinctDays: i, renderIntro: l } = this.props, s = this.createDayHeaderFormatter(e.options.dayHeaderFormat, i, n.length);
    return y(Zl, { unit: "day" }, (o, a) => y(
      "tr",
      { role: "row" },
      l && l("day"),
      n.map((u) => i ? y(v0, { key: u.toISOString(), date: u, dateProfile: r, todayRange: a, colCnt: n.length, dayHeaderFormat: s }) : y(E0, { key: u.getUTCDay(), dow: u.getUTCDay(), dayHeaderFormat: s }))
    ));
  }
}
function S0(t, e, n) {
  return t || m0(e, n);
}
class A0 {
  constructor(e, n) {
    let r = e.start, { end: i } = e, l = [], s = [], o = -1;
    for (; r < i; )
      n.isHiddenDay(r) ? l.push(o + 0.5) : (o += 1, l.push(o), s.push(r)), r = se(r, 1);
    this.dates = s, this.indices = l, this.cnt = s.length;
  }
  sliceRange(e) {
    let n = this.getDateDayIndex(e.start), r = this.getDateDayIndex(se(e.end, -1)), i = Math.max(0, n), l = Math.min(this.cnt - 1, r);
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
    let { indices: n } = this, r = Math.floor(pn(this.dates[0], e));
    return r < 0 ? n[0] - 1 : r >= n.length ? n[n.length - 1] + 1 : n[r];
  }
}
class _0 {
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
class C0 {
  constructor() {
    this.sliceBusinessHours = P(this._sliceBusinessHours), this.sliceDateSelection = P(this._sliceDateSpan), this.sliceEventStore = P(this._sliceEventStore), this.sliceEventDrag = P(this._sliceInteraction), this.sliceEventResize = P(this._sliceInteraction), this.forceDayIfListItem = !1;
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
      { range: { start: e, end: zt(e, 1) }, allDay: !1 },
      // add 1 ms, protect against null range
      n,
      r,
      {},
      i,
      ...l
    );
  }
  _sliceBusinessHours(e, n, r, i, ...l) {
    return e ? this._sliceEventStore(ri(e, Ti(n, !!r), i), {}, n, r, ...l).bg : [];
  }
  _sliceEventStore(e, n, r, i, ...l) {
    if (e) {
      let s = Wo(e, n, Ti(r, !!i), i);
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
    let s = Wo(e.mutatedEvents, n, Ti(r, !!i), i);
    return {
      segs: this.sliceEventRanges(s.fg, l),
      affectedInstances: e.affectedEvents.instances,
      isEvent: e.isEvent
    };
  }
  _sliceDateSpan(e, n, r, i, l, ...s) {
    if (!e)
      return [];
    let o = Ti(n, !!r), a = an(e.range, o);
    if (a) {
      e = Object.assign(Object.assign({}, e), { range: a });
      let u = e0(e, i, l), c = this.sliceRange(e.range, ...s);
      for (let p of c)
        p.eventRange = u;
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
      end: se(r.start, 1)
    });
    let i = this.sliceRange(r, ...n);
    for (let l of i)
      l.eventRange = e, l.isStart = e.isStart && l.isStart, l.isEnd = e.isEnd && l.isEnd;
    return i;
  }
}
function Ti(t, e) {
  let n = t.activeRange;
  return e ? n : {
    start: zt(n.start, t.slotMinTime.milliseconds),
    end: zt(n.end, t.slotMaxTime.milliseconds - 864e5)
    // 864e5 = ms in a day
  };
}
const bi = /^(visible|hidden)$/;
class Dh extends V {
  constructor() {
    super(...arguments), this.handleEl = (e) => {
      this.el = e, dt(this.props.elRef, e);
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
    if (bi.test(this.props.overflowX))
      return !1;
    let { el: e } = this, n = this.el.getBoundingClientRect().width - this.getYScrollbarWidth(), { children: r } = e;
    for (let i = 0; i < r.length; i += 1)
      if (r[i].getBoundingClientRect().width > n)
        return !0;
    return !1;
  }
  needsYScrolling() {
    if (bi.test(this.props.overflowY))
      return !1;
    let { el: e } = this, n = this.el.getBoundingClientRect().height - this.getXScrollbarWidth(), { children: r } = e;
    for (let i = 0; i < r.length; i += 1)
      if (r[i].getBoundingClientRect().height > n)
        return !0;
    return !1;
  }
  getXScrollbarWidth() {
    return bi.test(this.props.overflowX) ? 0 : this.el.offsetHeight - this.el.clientHeight;
  }
  getYScrollbarWidth() {
    return bi.test(this.props.overflowY) ? 0 : this.el.offsetWidth - this.el.clientWidth;
  }
}
class Jt {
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
    return $y(this.currentMap, e, n, r);
  }
  getAll() {
    return Ga(this.currentMap);
  }
}
function k0(t) {
  let e = Zv(t, ".fc-scrollgrid-shrink"), n = 0;
  for (let r of e)
    n = Math.max(n, ly(r));
  return Math.ceil(n);
}
function Rh(t, e) {
  return t.liquid && e.liquid;
}
function D0(t, e) {
  return e.maxHeight != null || // if its possible for the height to max out, we might need scrollbars
  Rh(t, e);
}
function R0(t, e, n, r) {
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
function T0(t, e) {
  return Pt(t, e, Je);
}
function b0(t, e) {
  let n = [];
  for (let r of t) {
    let i = r.span || 1;
    for (let l = 0; l < i; l += 1)
      n.push(y("col", { style: {
        width: r.width === "shrink" ? x0(e) : r.width || "",
        minWidth: r.minWidth || ""
      } }));
  }
  return y("colgroup", {}, ...n);
}
function x0(t) {
  return t ?? 4;
}
function N0(t) {
  for (let e of t)
    if (e.width === "shrink")
      return !0;
  return !1;
}
function I0(t, e) {
  let n = [
    "fc-scrollgrid",
    e.theme.getClass("table")
  ];
  return t && n.push("fc-scrollgrid-liquid"), n;
}
function M0(t, e) {
  let n = [
    "fc-scrollgrid-section",
    `fc-scrollgrid-section-${t.type}`,
    t.className
    // used?
  ];
  return e && t.liquid && t.maxHeight == null && n.push("fc-scrollgrid-section-liquid"), t.isSticky && n.push("fc-scrollgrid-section-sticky"), n;
}
function O0(t) {
  return y("div", { className: "fc-scrollgrid-sticky-shim", style: {
    width: t.clientWidth,
    minWidth: t.tableMinWidth
  } });
}
function rd(t) {
  let { stickyHeaderDates: e } = t;
  return (e == null || e === "auto") && (e = t.height === "auto" || t.viewHeight === "auto"), e;
}
function P0(t) {
  let { stickyFooterScrollbar: e } = t;
  return (e == null || e === "auto") && (e = t.height === "auto" || t.viewHeight === "auto"), e;
}
class Th extends V {
  constructor() {
    super(...arguments), this.processCols = P((e) => e, T0), this.renderMicroColGroup = P(b0), this.scrollerRefs = new Jt(), this.scrollerElRefs = new Jt(this._handleScrollerEl.bind(this)), this.state = {
      shrinkWidth: null,
      forceYScrollbars: !1,
      scrollerClientWidths: {},
      scrollerClientHeights: {}
    }, this.handleSizing = () => {
      this.safeSetState(Object.assign({ shrinkWidth: this.computeShrinkWidth() }, this.computeScrollerDims()));
    };
  }
  render() {
    let { props: e, state: n, context: r } = this, i = e.sections || [], l = this.processCols(e.cols), s = this.renderMicroColGroup(l, n.shrinkWidth), o = I0(e.liquid, r);
    e.collapsibleWidth && o.push("fc-scrollgrid-collapsible");
    let a = i.length, u = 0, c, p = [], d = [], f = [];
    for (; u < a && (c = i[u]).type === "header"; )
      p.push(this.renderSection(c, s, !0)), u += 1;
    for (; u < a && (c = i[u]).type === "body"; )
      d.push(this.renderSection(c, s, !1)), u += 1;
    for (; u < a && (c = i[u]).type === "footer"; )
      f.push(this.renderSection(c, s, !0)), u += 1;
    let v = !Sh();
    const E = { role: "rowgroup" };
    return y("table", {
      role: "grid",
      className: o.join(" "),
      style: { height: e.height }
    }, !!(!v && p.length) && y("thead", E, ...p), !!(!v && d.length) && y("tbody", E, ...d), !!(!v && f.length) && y("tfoot", E, ...f), v && y("tbody", E, ...p, ...d, ...f));
  }
  renderSection(e, n, r) {
    return "outerContent" in e ? y(G, { key: e.key }, e.outerContent) : y("tr", { key: e.key, role: "presentation", className: M0(e, this.props.liquid).join(" ") }, this.renderChunkTd(e, n, e.chunk, r));
  }
  renderChunkTd(e, n, r, i) {
    if ("outerContent" in r)
      return r.outerContent;
    let { props: l } = this, { forceYScrollbars: s, scrollerClientWidths: o, scrollerClientHeights: a } = this.state, u = D0(l, e), c = Rh(l, e), p = l.liquid ? s ? "scroll" : u ? "auto" : "hidden" : "visible", d = e.key, f = R0(e, r, {
      tableColGroupNode: n,
      tableMinWidth: "",
      clientWidth: !l.collapsibleWidth && o[d] !== void 0 ? o[d] : null,
      clientHeight: a[d] !== void 0 ? a[d] : null,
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
      y(Dh, { ref: this.scrollerRefs.createRef(d), elRef: this.scrollerElRefs.createRef(d), overflowY: p, overflowX: l.liquid ? "hidden" : "visible", maxHeight: e.maxHeight, liquid: c, liquidIsAbsolute: !0 }, f)
    ));
  }
  _handleScrollerEl(e, n) {
    let r = z0(this.props.sections, n);
    r && dt(r.chunk.scrollerElRef, e);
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
    return N0(this.props.cols) ? k0(this.scrollerElRefs.getAll()) : 0;
  }
  computeScrollerDims() {
    let e = c0(), { scrollerRefs: n, scrollerElRefs: r } = this, i = !1, l = {}, s = {};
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
Th.addStateEquality({
  scrollerClientWidths: Je,
  scrollerClientHeights: Je
});
function z0(t, e) {
  for (let n of t)
    if (n.key === e)
      return n;
  return null;
}
class ql extends V {
  constructor() {
    super(...arguments), this.handleEl = (e) => {
      this.el = e, e && Kc(e, this.props.seg);
    };
  }
  render() {
    const { props: e, context: n } = this, { options: r } = n, { seg: i } = e, { eventRange: l } = i, { ui: s } = l, o = {
      event: new Oe(n, l.def, l.instance),
      view: n.viewApi,
      timeText: e.timeText,
      textColor: s.textColor,
      backgroundColor: s.backgroundColor,
      borderColor: s.borderColor,
      isDraggable: !e.disableDragging && $E(i, n),
      isStartResizable: !e.disableResizing && QE(i, n),
      isEndResizable: !e.disableResizing && GE(i),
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
    return y(Be, Object.assign({}, e, { elRef: this.handleEl, elClasses: [
      ...YE(o),
      ...i.eventRange.ui.classNames,
      ...e.elClasses || []
    ], renderProps: o, generatorName: "eventContent", customGenerator: r.eventContent, defaultGenerator: e.defaultGenerator, classNameGenerator: r.eventClassNames, didMount: r.eventDidMount, willUnmount: r.eventWillUnmount }));
  }
  componentDidUpdate(e) {
    this.el && this.props.seg !== e.seg && Kc(this.el, this.props.seg);
  }
}
class H0 extends V {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i } = e, { ui: l } = i.eventRange, s = r.eventTimeFormat || e.defaultTimeFormat, o = Cr(i, s, n, e.defaultDisplayEventTime, e.defaultDisplayEventEnd);
    return y(ql, Object.assign({}, e, { elTag: "a", elStyle: {
      borderColor: l.borderColor,
      backgroundColor: l.backgroundColor
    }, elAttrs: tu(i, n), defaultGenerator: B0, timeText: o }), (a, u) => y(
      G,
      null,
      y(a, { elTag: "div", elClasses: ["fc-event-main"], elStyle: { color: u.textColor } }),
      !!u.isStartResizable && y("div", { className: "fc-event-resizer fc-event-resizer-start" }),
      !!u.isEndResizable && y("div", { className: "fc-event-resizer fc-event-resizer-end" })
    ));
  }
}
function B0(t) {
  return y(
    "div",
    { className: "fc-event-main-frame" },
    t.timeText && y("div", { className: "fc-event-time" }, t.timeText),
    y(
      "div",
      { className: "fc-event-title-container" },
      y("div", { className: "fc-event-title fc-sticky" }, t.event.title || y(G, null, " "))
    )
  );
}
const L0 = ee({ day: "numeric" });
class bh extends V {
  constructor() {
    super(...arguments), this.refineRenderProps = Qi(F0);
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
    return y(Be, Object.assign({}, e, { elClasses: [
      ...Yl(i, n.theme),
      ...e.elClasses || []
    ], elAttrs: Object.assign(Object.assign({}, e.elAttrs), i.isDisabled ? {} : { "data-date": Jr(e.date) }), renderProps: i, generatorName: "dayCellContent", customGenerator: r.dayCellContent, defaultGenerator: e.defaultGenerator, classNameGenerator: (
      // don't use custom classNames if disabled
      i.isDisabled ? void 0 : r.dayCellClassNames
    ), didMount: r.dayCellDidMount, willUnmount: r.dayCellWillUnmount }));
  }
}
function xh(t) {
  return !!(t.dayCellContent || Fo("dayCellContent", t));
}
function F0(t) {
  let { date: e, dateEnv: n, dateProfile: r, isMonthStart: i } = t, l = nu(e, t.todayRange, null, r), s = t.showDayNumber ? n.format(e, i ? t.monthStartFormat : L0) : "";
  return Object.assign(Object.assign(Object.assign({ date: n.toDate(e), view: t.viewApi }, l), {
    isMonthStart: i,
    dayNumberText: s
  }), t.extraRenderProps);
}
class U0 extends V {
  render() {
    let { props: e } = this, { seg: n } = e;
    return y(ql, { elTag: "div", elClasses: ["fc-bg-event"], elStyle: { backgroundColor: n.eventRange.ui.backgroundColor }, defaultGenerator: j0, seg: n, timeText: "", isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: !1, isPast: e.isPast, isFuture: e.isFuture, isToday: e.isToday, disableDragging: !0, disableResizing: !0 });
  }
}
function j0(t) {
  let { title: e } = t.event;
  return e && y("div", { className: "fc-event-title" }, t.event.title);
}
function V0(t) {
  return y("div", { className: `fc-${t}` });
}
const W0 = (t) => y(hn.Consumer, null, (e) => {
  let { dateEnv: n, options: r } = e, { date: i } = t, l = r.weekNumberFormat || t.defaultFormat, s = n.computeWeekNumber(i), o = n.format(i, l);
  return y(
    Be,
    Object.assign({}, t, { renderProps: { num: s, text: o, date: i }, generatorName: "weekNumberContent", customGenerator: r.weekNumberContent, defaultGenerator: $0, classNameGenerator: r.weekNumberClassNames, didMount: r.weekNumberDidMount, willUnmount: r.weekNumberWillUnmount })
  );
});
function $0(t) {
  return t.text;
}
const Bs = 10;
class Q0 extends V {
  constructor() {
    super(...arguments), this.state = {
      titleId: Nt()
    }, this.handleRootEl = (e) => {
      this.rootEl = e, this.props.elRef && dt(this.props.elRef, e);
    }, this.handleDocumentMouseDown = (e) => {
      const n = Xv(e);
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
    return Ov(y(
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
    let { isRtl: e } = this.context, { alignmentEl: n, alignGridTop: r } = this.props, { rootEl: i } = this, l = p0(n);
    if (l) {
      let s = i.getBoundingClientRect(), o = r ? nt(n, ".fc-scrollgrid").getBoundingClientRect().top : l.top, a = e ? l.right - s.width : l.left;
      o = Math.max(o, Bs), a = Math.min(a, document.documentElement.clientWidth - Bs - s.width), a = Math.max(a, Bs);
      let u = i.offsetParent.getBoundingClientRect();
      Kv(i, {
        top: o - u.top,
        left: a - u.left
      });
    }
  }
}
class G0 extends Ft {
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
    return y(bh, { elRef: this.handleRootEl, date: i, dateProfile: s, todayRange: l }, (a, u, c) => y(
      Q0,
      { elRef: c.ref, id: r.id, title: o, extraClassNames: ["fc-more-popover"].concat(c.className || []), extraAttrs: c, parentEl: r.parentEl, alignmentEl: r.alignmentEl, alignGridTop: r.alignGridTop, onClose: r.onClose },
      xh(e) && y(a, { elTag: "div", elClasses: ["fc-more-popover-misc"] }),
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
class Y0 extends V {
  constructor() {
    super(...arguments), this.state = {
      isPopoverOpen: !1,
      popoverId: Nt()
    }, this.handleLinkEl = (e) => {
      this.linkEl = e, this.props.elRef && dt(this.props.elRef, e);
    }, this.handleClick = (e) => {
      let { props: n, context: r } = this, { moreLinkClick: i } = r.options, l = id(n).start;
      function s(o) {
        let { def: a, instance: u, range: c } = o.eventRange;
        return {
          event: new Oe(r, a, u),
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
    return y(hn.Consumer, null, (r) => {
      let { viewApi: i, options: l, calendarApi: s } = r, { moreLinkText: o } = l, { moreCnt: a } = e, u = id(e), c = typeof o == "function" ? o.call(s, a) : `+${a} ${o}`, p = Ar(l.moreLinkHint, [a], c), d = {
        num: a,
        shortText: `+${a}`,
        text: c,
        view: i
      };
      return y(
        G,
        null,
        !!e.moreCnt && y(Be, { elTag: e.elTag || "a", elRef: this.handleLinkEl, elClasses: [
          ...e.elClasses || [],
          "fc-more-link"
        ], elStyle: e.elStyle, elAttrs: Object.assign(Object.assign(Object.assign({}, e.elAttrs), Kp(this.handleClick)), { title: p, "aria-expanded": n.isPopoverOpen, "aria-controls": n.isPopoverOpen ? n.popoverId : "" }), renderProps: d, generatorName: "moreLinkContent", customGenerator: l.moreLinkContent, defaultGenerator: e.defaultGenerator || Z0, classNameGenerator: l.moreLinkClassNames, didMount: l.moreLinkDidMount, willUnmount: l.moreLinkWillUnmount }, e.children),
        n.isPopoverOpen && y(G0, { id: n.popoverId, startDate: u.start, endDate: u.end, dateProfile: e.dateProfile, todayRange: e.todayRange, extraDateSpan: e.extraDateSpan, parentEl: this.parentEl, alignmentEl: e.alignmentElRef ? e.alignmentElRef.current : this.linkEl, alignGridTop: e.alignGridTop, forceTimed: e.forceTimed, onClose: this.handlePopoverClose }, e.popoverContent())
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
    this.linkEl && (this.parentEl = nt(this.linkEl, ".fc-view-harness"));
  }
}
function Z0(t) {
  return t.text;
}
function id(t) {
  if (t.allDayDate)
    return {
      start: t.allDayDate,
      end: se(t.allDayDate, 1)
    };
  let { hiddenSegs: e } = t;
  return {
    start: q0(e),
    end: X0(e)
  };
}
function q0(t) {
  return t.reduce(K0).eventRange.range.start;
}
function K0(t, e) {
  return t.eventRange.range.start < e.eventRange.range.start ? t : e;
}
function X0(t) {
  return t.reduce(J0).eventRange.range.end;
}
function J0(t, e) {
  return t.eventRange.range.end > e.eventRange.range.end ? t : e;
}
class ew {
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
class tw extends ew {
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
const nw = [], Nh = {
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
}, Ih = Object.assign(Object.assign({}, Nh), {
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
function rw(t) {
  let e = t.length > 0 ? t[0].code : "en", n = nw.concat(t), r = {
    en: Ih
  };
  for (let i of n)
    r[i.code] = i;
  return {
    map: r,
    defaultCode: e
  };
}
function Mh(t, e) {
  return typeof t == "object" && !Array.isArray(t) ? Oh(t.code, [t.code], t) : iw(t, e);
}
function iw(t, e) {
  let n = [].concat(t || []), r = lw(n, e) || Ih;
  return Oh(t, n, r);
}
function lw(t, e) {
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
function Oh(t, e, n) {
  let r = Qa([Nh, n], ["buttonText"]);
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
function Ut(t) {
  return {
    id: fn(),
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
function sw(t, e) {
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
      a === void 0 ? (n[o] = s.id, i(s.deps), r = aw(r, s)) : a !== s.id && console.warn(`Duplicate plugin '${o}'`);
    }
  }
  return t && i(t), i(e), r;
}
function ow() {
  let t = [], e = [], n;
  return (r, i) => ((!n || !Pt(r, t) || !Pt(i, e)) && (n = sw(r, i)), t = r, e = i, n);
}
function aw(t, e) {
  return {
    premiumReleaseDate: uw(t.premiumReleaseDate, e.premiumReleaseDate),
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
function uw(t, e) {
  return t === void 0 ? e : e === void 0 ? t : new Date(Math.max(t.valueOf(), e.valueOf()));
}
class jt extends ti {
}
jt.prototype.classes = {
  root: "fc-theme-standard",
  tableCellShaded: "fc-cell-shaded",
  buttonGroup: "fc-button-group",
  button: "fc-button fc-button-primary",
  buttonActive: "fc-button-active"
};
jt.prototype.baseIconClass = "fc-icon";
jt.prototype.iconClasses = {
  close: "fc-icon-x",
  prev: "fc-icon-chevron-left",
  next: "fc-icon-chevron-right",
  prevYear: "fc-icon-chevrons-left",
  nextYear: "fc-icon-chevrons-right"
};
jt.prototype.rtlIconClasses = {
  prev: "fc-icon-chevron-right",
  next: "fc-icon-chevron-left",
  prevYear: "fc-icon-chevrons-right",
  nextYear: "fc-icon-chevrons-left"
};
jt.prototype.iconOverrideOption = "buttonIcons";
jt.prototype.iconOverrideCustomButtonOption = "icon";
jt.prototype.iconOverridePrefix = "fc-icon-";
function cw(t, e) {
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
  let i = dw(t, e, n, r);
  return i && (e[t] = i), i;
}
function dw(t, e, n, r) {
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
  return ei(t, fw);
}
function fw(t) {
  let e = typeof t == "function" ? { component: t } : t, { component: n } = e;
  return e.content ? n = sd(e) : n && !(n.prototype instanceof V) && (n = sd(Object.assign(Object.assign({}, e), { content: n }))), {
    superType: e.type,
    component: n,
    rawOptions: e
    // includes type and component too :(
  };
}
function sd(t) {
  return (e) => y(hn.Consumer, null, (n) => y(Be, { elTag: "div", elClasses: lh(n.viewSpec), renderProps: Object.assign(Object.assign({}, e), { nextDayThreshold: n.options.nextDayThreshold }), generatorName: void 0, customGenerator: t.content, classNameGenerator: t.classNames, didMount: t.didMount, willUnmount: t.willUnmount }));
}
function pw(t, e, n, r) {
  let i = ld(t), l = ld(e.views), s = cw(i, l);
  return ei(s, (o) => hw(o, l, e, n, r));
}
function hw(t, e, n, r, i) {
  let l = t.overrides.duration || t.defaults.duration || r.duration || n.duration, s = null, o = "", a = "", u = {};
  if (l && (s = gw(l), s)) {
    let d = Bo(s);
    o = d.unit, d.value === 1 && (a = o, u = e[o] ? e[o].rawOptions : {});
  }
  let c = (d) => {
    let f = d.buttonText || {}, v = t.defaults.buttonTextKey;
    return v != null && f[v] != null ? f[v] : f[t.type] != null ? f[t.type] : f[a] != null ? f[a] : null;
  }, p = (d) => {
    let f = d.buttonHints || {}, v = t.defaults.buttonTextKey;
    return v != null && f[v] != null ? f[v] : f[t.type] != null ? f[t.type] : f[a] != null ? f[a] : null;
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
    buttonTitleOverride: p(r) || p(n) || t.overrides.buttonHint,
    buttonTitleDefault: p(i) || t.defaults.buttonHint || p(_r)
    // will eventually fall back to buttonText
  };
}
let od = {};
function gw(t) {
  let e = JSON.stringify(t), n = od[e];
  return n === void 0 && (n = H(t), od[e] = n), n;
}
function mw(t, e) {
  switch (e.type) {
    case "CHANGE_VIEW_TYPE":
      t = e.viewType;
  }
  return t;
}
function vw(t, e) {
  switch (e.type) {
    case "SET_OPTION":
      return Object.assign(Object.assign({}, t), { [e.optionName]: e.rawOptionValue });
    default:
      return t;
  }
}
function yw(t, e, n, r) {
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
function Ew(t, e, n) {
  let r = e ? e.activeRange : null;
  return zh({}, Dw(t, n), r, n);
}
function ww(t, e, n, r) {
  let i = n ? n.activeRange : null;
  switch (e.type) {
    case "ADD_EVENT_SOURCES":
      return zh(t, e.sources, i, r);
    case "REMOVE_EVENT_SOURCE":
      return Aw(t, e.sourceId);
    case "PREV":
    case "NEXT":
    case "CHANGE_DATE":
    case "CHANGE_VIEW_TYPE":
      return n ? Hh(t, i, r) : t;
    case "FETCH_EVENT_SOURCES":
      return ru(t, e.sourceIds ? (
        // why no type?
        eh(e.sourceIds)
      ) : Bh(t, r), i, e.isRefetch || !1, r);
    case "RECEIVE_EVENTS":
    case "RECEIVE_EVENT_ERROR":
      return kw(t, e.sourceId, e.fetchId, e.fetchRange);
    case "REMOVE_ALL_EVENT_SOURCES":
      return {};
    default:
      return t;
  }
}
function Sw(t, e, n) {
  let r = e ? e.activeRange : null;
  return ru(t, Bh(t, n), r, !0, n);
}
function Ph(t) {
  for (let e in t)
    if (t[e].isFetching)
      return !0;
  return !1;
}
function zh(t, e, n, r) {
  let i = {};
  for (let l of e)
    i[l.sourceId] = l;
  return n && (i = Hh(i, n, r)), Object.assign(Object.assign({}, t), i);
}
function Aw(t, e) {
  return Zn(t, (n) => n.sourceId !== e);
}
function Hh(t, e, n) {
  return ru(t, Zn(t, (r) => _w(r, e, n)), e, !1, n);
}
function _w(t, e, n) {
  return Lh(t, n) ? !n.options.lazyFetching || !t.fetchRange || t.isFetching || // always cancel outdated in-progress fetches
  e.start < t.fetchRange.start || e.end > t.fetchRange.end : !t.latestFetchId;
}
function ru(t, e, n, r, i) {
  let l = {};
  for (let s in t) {
    let o = t[s];
    e[s] ? l[s] = Cw(o, n, r, i) : l[s] = o;
  }
  return l;
}
function Cw(t, e, n, r) {
  let { options: i, calendarApi: l } = r, s = r.pluginHooks.eventSourceDefs[t.sourceDefId], o = fn();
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
function kw(t, e, n, r) {
  let i = t[e];
  return i && // not already removed
  n === i.latestFetchId ? Object.assign(Object.assign({}, t), { [e]: Object.assign(Object.assign({}, i), { isFetching: !1, fetchRange: r }) }) : t;
}
function Bh(t, e) {
  return Zn(t, (n) => Lh(n, e));
}
function Dw(t, e) {
  let n = fh(e), r = [].concat(t.eventSources || []), i = [];
  t.initialEvents && r.unshift(t.initialEvents), t.events && r.unshift(t.events);
  for (let l of r) {
    let s = dh(l, e, n);
    s && i.push(s);
  }
  return i;
}
function Lh(t, e) {
  return !e.pluginHooks.eventSourceDefs[t.sourceDefId].ignoreRange;
}
function Rw(t, e) {
  switch (e.type) {
    case "UNSELECT_DATES":
      return null;
    case "SELECT_DATES":
      return e.selection;
    default:
      return t;
  }
}
function Tw(t, e) {
  switch (e.type) {
    case "UNSELECT_EVENT":
      return "";
    case "SELECT_EVENT":
      return e.eventInstanceId;
    default:
      return t;
  }
}
function bw(t, e) {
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
function xw(t, e) {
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
function Nw(t, e, n, r, i) {
  let l = t.headerToolbar ? ad(t.headerToolbar, t, e, n, r, i) : null, s = t.footerToolbar ? ad(t.footerToolbar, t, e, n, r, i) : null;
  return { header: l, footer: s };
}
function ad(t, e, n, r, i, l) {
  let s = {}, o = [], a = !1;
  for (let u in t) {
    let c = t[u], p = Iw(c, e, n, r, i, l);
    s[u] = p.widgets, o.push(...p.viewsWithButtons), a = a || p.hasTitle;
  }
  return { sectionWidgets: s, viewsWithButtons: o, hasTitle: a };
}
function Iw(t, e, n, r, i, l) {
  let s = e.direction === "rtl", o = e.customButtons || {}, a = n.buttonText || {}, u = e.buttonText || {}, c = n.buttonHints || {}, p = e.buttonHints || {}, d = t ? t.split(" ") : [], f = [], v = !1;
  return { widgets: d.map((A) => A.split(",").map((h) => {
    if (h === "title")
      return v = !0, { buttonName: h };
    let g, m, S, k, D, R;
    if (g = o[h])
      S = (C) => {
        g.click && g.click.call(C.target, C, C.target);
      }, (k = r.getCustomButtonIconClass(g)) || (k = r.getIconClass(h, s)) || (D = g.text), R = g.hint || g.text;
    else if (m = i[h]) {
      f.push(h), S = () => {
        l.changeView(h);
      }, (D = m.buttonTextOverride) || (k = r.getIconClass(h, s)) || (D = m.buttonTextDefault);
      let C = m.buttonTextOverride || m.buttonTextDefault;
      R = Ar(
        m.buttonTitleOverride || m.buttonTitleDefault || e.viewHint,
        [C, h],
        // view-name = buttonName
        C
      );
    } else if (l[h])
      if (S = () => {
        l[h]();
      }, (D = a[h]) || (k = r.getIconClass(h, s)) || (D = u[h]), h === "prevYear" || h === "nextYear") {
        let C = h === "prevYear" ? "prev" : "next";
        R = Ar(c[C] || p[C], [
          u.year || "year",
          "year"
        ], u[h]);
      } else
        R = (C) => Ar(c[h] || p[h], [
          u[C] || C,
          C
        ], u[h]);
    return { buttonName: h, buttonClick: S, buttonIcon: k, buttonText: D, buttonHint: R };
  })), viewsWithButtons: f, hasTitle: v };
}
class Mw {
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
let Ow = {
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
const Pw = Ut({
  name: "array-event-source",
  eventSourceDefs: [Ow]
});
let zw = {
  parseMeta(t) {
    return typeof t.events == "function" ? t.events : null;
  },
  fetch(t, e, n) {
    const { dateEnv: r } = t.context, i = t.eventSource.meta;
    t0(i.bind(null, Eh(t.range, r)), (l) => e({ rawEvents: l }), n);
  }
};
const Hw = Ut({
  name: "func-event-source",
  eventSourceDefs: [zw]
}), Bw = {
  method: String,
  extraParams: w,
  startParam: String,
  endParam: String,
  timeZoneParam: String
};
let Lw = {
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
    const { meta: r } = t.eventSource, i = Uw(r, t.range, t.context);
    n0(r.method, r.url, i).then(([l, s]) => {
      e({ rawEvents: l, response: s });
    }, n);
  }
};
const Fw = Ut({
  name: "json-event-source",
  eventSourceRefiners: Bw,
  eventSourceDefs: [Lw]
});
function Uw(t, e, n) {
  let { dateEnv: r, options: i } = n, l, s, o, a, u = {};
  return l = t.startParam, l == null && (l = i.startParam), s = t.endParam, s == null && (s = i.endParam), o = t.timeZoneParam, o == null && (o = i.timeZoneParam), typeof t.extraParams == "function" ? a = t.extraParams() : a = t.extraParams || {}, Object.assign(u, a), u[l] = r.formatIso(e.start), u[s] = r.formatIso(e.end), r.timeZone !== "local" && (u[o] = r.timeZone), u;
}
const jw = {
  daysOfWeek: w,
  startTime: H,
  endTime: H,
  duration: H,
  startRecur: w,
  endRecur: w
};
let Vw = {
  parse(t, e) {
    if (t.daysOfWeek || t.startTime || t.endTime || t.startRecur || t.endRecur) {
      let n = {
        daysOfWeek: t.daysOfWeek || null,
        startTime: t.startTime || null,
        endTime: t.endTime || null,
        startRecur: t.startRecur ? e.createMarker(t.startRecur) : null,
        endRecur: t.endRecur ? e.createMarker(t.endRecur) : null
      }, r;
      return t.duration && (r = t.duration), !r && t.startTime && t.endTime && (r = uy(t.endTime, t.startTime)), {
        allDayGuess: !t.startTime && !t.endTime,
        duration: r,
        typeData: n
        // doesn't need endTime anymore but oh well
      };
    }
    return null;
  },
  expand(t, e, n) {
    let r = an(e, { start: t.startRecur, end: t.endRecur });
    return r ? $w(t.daysOfWeek, t.startTime, r, n) : [];
  }
};
const Ww = Ut({
  name: "simple-recurring-event",
  recurringTypes: [Vw],
  eventRefiners: jw
});
function $w(t, e, n, r) {
  let i = t ? eh(t) : null, l = $(n.start), s = n.end, o = [];
  for (; l < s; ) {
    let a;
    (!i || i[l.getUTCDay()]) && (e ? a = r.add(l, e) : a = l, o.push(a)), l = se(l, 1);
  }
  return o;
}
const Qw = Ut({
  name: "change-handler",
  optionChangeHandlers: {
    events(t, e) {
      ud([t], e);
    },
    eventSources: ud
  }
});
function ud(t, e) {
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
function Gw(t, e) {
  e.emitter.trigger("datesSet", Object.assign(Object.assign({}, Eh(t.activeRange, e.dateEnv)), { view: e.viewApi }));
}
function Yw(t, e) {
  let { emitter: n } = e;
  n.hasHandlers("eventsSet") && n.trigger("eventsSet", eu(t, e));
}
const Zw = [
  Pw,
  Hw,
  Fw,
  Ww,
  Qw,
  Ut({
    name: "misc",
    isLoadingFuncs: [
      (t) => Ph(t.eventSources)
    ],
    propSetHandlers: {
      dateProfile: Gw,
      eventStore: Yw
    }
  })
];
class qw {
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
function Kw(t, e, n) {
  let r;
  return /^(year|month)$/.test(t.currentRangeUnit) ? r = t.currentRange : r = t.activeRange, n.formatRange(r.start, r.end, ee(e.titleFormat || Xw(t)), {
    isEndExclusive: t.isRangeAllDay,
    defaultSeparator: e.titleRangeSeparator
  });
}
function Xw(t) {
  let { currentRangeUnit: e } = t;
  if (e === "year")
    return { year: "numeric" };
  if (e === "month")
    return { year: "numeric", month: "long" };
  let n = _l(t.currentRange.start, t.currentRange.end);
  return n !== null && n > 1 ? { year: "numeric", month: "short", day: "numeric" } : { year: "numeric", month: "long", day: "numeric" };
}
class Jw {
  constructor(e) {
    this.computeCurrentViewData = P(this._computeCurrentViewData), this.organizeRawLocales = P(rw), this.buildLocale = P(Mh), this.buildPluginHooks = ow(), this.buildDateEnv = P(eS), this.buildTheme = P(tS), this.parseToolbars = P(Nw), this.buildViewSpecs = P(pw), this.buildDateProfileGenerator = Qi(nS), this.buildViewApi = P(rS), this.buildViewUiProps = Qi(sS), this.buildEventUiBySource = P(iS, Je), this.buildEventUiBases = P(lS), this.parseContextBusinessHours = Qi(oS), this.buildTitle = P(Kw), this.emitter = new IE(), this.actionRunner = new qw(this._handleAction.bind(this), this.updateData.bind(this)), this.currentCalendarOptionsInput = {}, this.currentCalendarOptionsRefined = {}, this.currentViewOptionsInput = {}, this.currentViewOptionsRefined = {}, this.currentCalendarOptionsRefiners = {}, this.optionsForRefining = [], this.optionsForHandling = [], this.getCurrentData = () => this.data, this.dispatch = (d) => {
      this.actionRunner.request(d);
    }, this.props = e, this.actionRunner.pause();
    let n = {}, r = this.computeOptionsData(e.optionOverrides, n, e.calendarApi), i = r.calendarOptions.initialView || r.pluginHooks.initialView, l = this.computeCurrentViewData(i, r, e.optionOverrides, n);
    e.calendarApi.currentDataManager = this, this.emitter.setThisContext(e.calendarApi), this.emitter.setOptions(l.options);
    let s = fE(r.calendarOptions, r.dateEnv), o = l.dateProfileGenerator.build(s);
    It(o.activeRange, s) || (s = o.currentRange.start);
    let a = {
      dateEnv: r.dateEnv,
      options: r.calendarOptions,
      pluginHooks: r.pluginHooks,
      calendarApi: e.calendarApi,
      dispatch: this.dispatch,
      emitter: this.emitter,
      getCurrentData: this.getCurrentData
    };
    for (let d of r.pluginHooks.contextInit)
      d(a);
    let u = Ew(r.calendarOptions, o, a), c = {
      dynamicOptionOverrides: n,
      currentViewType: i,
      currentDate: s,
      dateProfile: o,
      businessHours: this.parseContextBusinessHours(a),
      eventSources: u,
      eventUiBases: {},
      eventStore: un(),
      renderableEventStore: un(),
      dateSelection: null,
      eventSelection: "",
      eventDrag: null,
      eventResize: null,
      selectionConfig: this.buildViewUiProps(a).selectionConfig
    }, p = Object.assign(Object.assign({}, a), c);
    for (let d of r.pluginHooks.reducers)
      Object.assign(c, d(null, null, p));
    Ls(c, a) && this.emitter.trigger("loading", !0), this.state = c, this.updateData(), this.actionRunner.resume();
  }
  resetOptions(e, n) {
    let { props: r } = this;
    n === void 0 ? r.optionOverrides = e : (r.optionOverrides = Object.assign(Object.assign({}, r.optionOverrides || {}), e), this.optionsForRefining.push(...n)), (n === void 0 || n.length) && this.actionRunner.request({
      type: "NOTHING"
    });
  }
  _handleAction(e) {
    let { props: n, state: r, emitter: i } = this, l = vw(r.dynamicOptionOverrides, e), s = this.computeOptionsData(n.optionOverrides, l, n.calendarApi), o = mw(r.currentViewType, e), a = this.computeCurrentViewData(o, s, n.optionOverrides, l);
    n.calendarApi.currentDataManager = this, i.setThisContext(n.calendarApi), i.setOptions(a.options);
    let u = {
      dateEnv: s.dateEnv,
      options: s.calendarOptions,
      pluginHooks: s.pluginHooks,
      calendarApi: n.calendarApi,
      dispatch: this.dispatch,
      emitter: i,
      getCurrentData: this.getCurrentData
    }, { currentDate: c, dateProfile: p } = r;
    this.data && this.data.dateProfileGenerator !== a.dateProfileGenerator && (p = a.dateProfileGenerator.build(c)), c = dE(c, e), p = yw(p, e, c, a.dateProfileGenerator), (e.type === "PREV" || // TODO: move this logic into DateProfileGenerator
    e.type === "NEXT" || // "
    !It(p.currentRange, c)) && (c = p.currentRange.start);
    let d = ww(r.eventSources, e, p, u), f = RE(r.eventStore, e, d, p, u), E = Ph(d) && !a.options.progressiveEventRendering && r.renderableEventStore || f, { eventUiSingleBase: A, selectionConfig: h } = this.buildViewUiProps(u), g = this.buildEventUiBySource(d), m = this.buildEventUiBases(E.defs, A, g), S = {
      dynamicOptionOverrides: l,
      currentViewType: o,
      currentDate: c,
      dateProfile: p,
      eventSources: d,
      eventStore: f,
      renderableEventStore: E,
      selectionConfig: h,
      eventUiBases: m,
      businessHours: this.parseContextBusinessHours(u),
      dateSelection: Rw(r.dateSelection, e),
      eventSelection: Tw(r.eventSelection, e),
      eventDrag: bw(r.eventDrag, e),
      eventResize: xw(r.eventResize, e)
    }, k = Object.assign(Object.assign({}, u), S);
    for (let C of s.pluginHooks.reducers)
      Object.assign(S, C(r, e, k));
    let D = Ls(r, u), R = Ls(S, u);
    !D && R ? i.trigger("loading", !0) : D && !R && i.trigger("loading", !1), this.state = S, n.onAction && n.onAction(e);
  }
  updateData() {
    let { props: e, state: n } = this, r = this.data, i = this.computeOptionsData(e.optionOverrides, n.dynamicOptionOverrides, e.calendarApi), l = this.computeCurrentViewData(n.currentViewType, i, e.optionOverrides, n.dynamicOptionOverrides), s = this.data = Object.assign(Object.assign(Object.assign({ viewTitle: this.buildTitle(n.dateProfile, l.options, i.dateEnv), calendarApi: e.calendarApi, dispatch: this.dispatch, emitter: this.emitter, getCurrentData: this.getCurrentData }, i), l), n), o = i.pluginHooks.optionChangeHandlers, a = r && r.calendarOptions, u = i.calendarOptions;
    if (a && a !== u) {
      a.timeZone !== u.timeZone && (n.eventSources = s.eventSources = Sw(s.eventSources, n.dateProfile, s), n.eventStore = s.eventStore = Zc(s.eventStore, r.dateEnv, s.dateEnv), n.renderableEventStore = s.renderableEventStore = Zc(s.renderableEventStore, r.dateEnv, s.dateEnv));
      for (let c in o)
        (this.optionsForHandling.indexOf(c) !== -1 || a[c] !== u[c]) && o[c](u[c], s);
    }
    this.optionsForHandling = [], e.onData && e.onData(s);
  }
  computeOptionsData(e, n, r) {
    if (!this.optionsForRefining.length && e === this.stableOptionOverrides && n === this.stableDynamicOptionOverrides)
      return this.stableCalendarOptionsData;
    let { refinedOptions: i, pluginHooks: l, localeDefaults: s, availableLocaleData: o, extra: a } = this.processRawCalendarOptions(e, n);
    cd(a);
    let u = this.buildDateEnv(i.timeZone, i.locale, i.weekNumberCalculation, i.firstDay, i.weekText, l, o, i.defaultRangeSeparator), c = this.buildViewSpecs(l.views, this.stableOptionOverrides, this.stableDynamicOptionOverrides, s), p = this.buildTheme(i, l), d = this.parseToolbars(i, this.stableOptionOverrides, p, c, r);
    return this.stableCalendarOptionsData = {
      calendarOptions: i,
      pluginHooks: l,
      dateEnv: u,
      viewSpecs: c,
      theme: p,
      toolbarConfig: d,
      localeDefaults: s,
      availableRawLocales: o.map
    };
  }
  // always called from behind a memoizer
  processRawCalendarOptions(e, n) {
    let { locales: r, locale: i } = Ms([
      _r,
      e,
      n
    ]), l = this.organizeRawLocales(r), s = l.map, o = this.buildLocale(i || l.defaultCode, s).options, a = this.buildPluginHooks(e.plugins || [], Zw), u = this.currentCalendarOptionsRefiners = Object.assign(Object.assign(Object.assign(Object.assign(Object.assign({}, Vc), Wc), $c), a.listenerRefiners), a.optionRefiners), c = {}, p = Ms([
      _r,
      o,
      e,
      n
    ]), d = {}, f = this.currentCalendarOptionsInput, v = this.currentCalendarOptionsRefined, E = !1;
    for (let A in p)
      this.optionsForRefining.indexOf(A) === -1 && (p[A] === f[A] || Gt[A] && A in f && Gt[A](f[A], p[A])) ? d[A] = v[A] : u[A] ? (d[A] = u[A](p[A]), E = !0) : c[A] = f[A];
    return E && (this.currentCalendarOptionsInput = p, this.currentCalendarOptionsRefined = d, this.stableOptionOverrides = e, this.stableDynamicOptionOverrides = n), this.optionsForHandling.push(...this.optionsForRefining), this.optionsForRefining = [], {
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
    cd(o);
    let a = this.buildDateProfileGenerator({
      dateProfileGeneratorClass: l.optionDefaults.dateProfileGeneratorClass,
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
      nowInput: s.now,
      validRangeInput: s.validRange,
      visibleRangeInput: s.visibleRange,
      fixedWeekCount: s.fixedWeekCount
    }), u = this.buildViewApi(e, this.getCurrentData, n.dateEnv);
    return { viewSpec: l, options: s, dateProfileGenerator: a, viewApi: u };
  }
  processRawViewOptions(e, n, r, i, l) {
    let s = Ms([
      _r,
      e.optionDefaults,
      r,
      i,
      e.optionOverrides,
      l
    ]), o = Object.assign(Object.assign(Object.assign(Object.assign(Object.assign(Object.assign({}, Vc), Wc), $c), Uy), n.listenerRefiners), n.optionRefiners), a = {}, u = this.currentViewOptionsInput, c = this.currentViewOptionsRefined, p = !1, d = {};
    for (let f in s)
      s[f] === u[f] || Gt[f] && Gt[f](s[f], u[f]) ? a[f] = c[f] : (s[f] === this.currentCalendarOptionsInput[f] || Gt[f] && Gt[f](s[f], this.currentCalendarOptionsInput[f]) ? f in this.currentCalendarOptionsRefined && (a[f] = this.currentCalendarOptionsRefined[f]) : o[f] ? a[f] = o[f](s[f]) : d[f] = s[f], p = !0);
    return p && (this.currentViewOptionsInput = s, this.currentViewOptionsRefined = a), {
      rawOptions: this.currentViewOptionsInput,
      refinedOptions: this.currentViewOptionsRefined,
      extra: d
    };
  }
}
function eS(t, e, n, r, i, l, s, o) {
  let a = Mh(e || s.defaultCode, s.map);
  return new Ky({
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
function tS(t, e) {
  let n = e.themeClasses[t.themeSystem] || jt;
  return new n(t);
}
function nS(t) {
  let e = t.dateProfileGeneratorClass || oh;
  return new e(t);
}
function rS(t, e, n) {
  return new Mw(t, e, n);
}
function iS(t) {
  return ei(t, (e) => e.ui);
}
function lS(t, e, n) {
  let r = { "": e };
  for (let i in t) {
    let l = t[i];
    l.sourceId && n[l.sourceId] && (r[i] = n[l.sourceId]);
  }
  return r;
}
function sS(t) {
  let { options: e } = t;
  return {
    eventUiSingleBase: bl({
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
    selectionConfig: bl({
      constraint: e.selectConstraint,
      overlap: typeof e.selectOverlap == "boolean" ? e.selectOverlap : void 0,
      allow: e.selectAllow
    }, t)
  };
}
function Ls(t, e) {
  for (let n of e.pluginHooks.isLoadingFuncs)
    if (n(t))
      return !0;
  return !1;
}
function oS(t) {
  return zE(t.options.businessHours, t);
}
function cd(t, e) {
  for (let n in t)
    console.warn(`Unknown option '${n}'`);
}
class aS extends V {
  render() {
    let e = this.props.widgetGroups.map((n) => this.renderWidgetGroup(n));
    return y("div", { className: "fc-toolbar-chunk" }, ...e);
  }
  renderWidgetGroup(e) {
    let { props: n } = this, { theme: r } = this.context, i = [], l = !0;
    for (let s of e) {
      let { buttonName: o, buttonClick: a, buttonText: u, buttonIcon: c, buttonHint: p } = s;
      if (o === "title")
        l = !1, i.push(y("h2", { className: "fc-toolbar-title", id: n.titleId }, n.title));
      else {
        let d = o === n.activeButton, f = !n.isTodayEnabled && o === "today" || !n.isPrevEnabled && o === "prev" || !n.isNextEnabled && o === "next", v = [`fc-${o}-button`, r.getClass("button")];
        d && v.push(r.getClass("buttonActive")), i.push(y("button", { type: "button", title: typeof p == "function" ? p(n.navUnit) : p, disabled: f, "aria-pressed": d, className: v.join(" "), onClick: a }, u || (c ? y("span", { className: c, role: "img" }) : "")));
      }
    }
    if (i.length > 1) {
      let s = l && r.getClass("buttonGroup") || "";
      return y("div", { className: s }, ...i);
    }
    return i[0];
  }
}
class dd extends V {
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
    return y(aS, { key: e, widgetGroups: n, title: r.title, navUnit: r.navUnit, activeButton: r.activeButton, isTodayEnabled: r.isTodayEnabled, isPrevEnabled: r.isPrevEnabled, isNextEnabled: r.isNextEnabled, titleId: r.titleId });
  }
}
class uS extends V {
  constructor() {
    super(...arguments), this.state = {
      availableWidth: null
    }, this.handleEl = (e) => {
      this.el = e, dt(this.props.elRef, e), this.updateAvailableWidth();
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
class cS extends Ah {
  constructor(e) {
    super(e), this.handleSegClick = (n, r) => {
      let { component: i } = this, { context: l } = i, s = $o(r);
      if (s && // might be the <div> surrounding the more link
      i.isValidSegDownEl(n.target)) {
        let o = nt(n.target, ".fc-event-forced-url"), a = o ? o.querySelector("a[href]").href : "";
        l.emitter.trigger("eventClick", {
          el: r,
          event: new Oe(i.context, s.eventRange.def, s.eventRange.instance),
          jsEvent: n,
          view: l.viewApi
        }), a && !n.defaultPrevented && (window.location.href = a);
      }
    }, this.destroy = qp(
      e.el,
      "click",
      ".fc-event",
      // on both fg and bg events
      this.handleSegClick
    );
  }
}
class dS extends Ah {
  constructor(e) {
    super(e), this.handleEventElRemove = (n) => {
      n === this.currentSegEl && this.handleSegLeave(null, this.currentSegEl);
    }, this.handleSegEnter = (n, r) => {
      $o(r) && (this.currentSegEl = r, this.triggerEvent("eventMouseEnter", n, r));
    }, this.handleSegLeave = (n, r) => {
      this.currentSegEl && (this.currentSegEl = null, this.triggerEvent("eventMouseLeave", n, r));
    }, this.removeHoverListeners = ey(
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
      event: new Oe(l, s.eventRange.def, s.eventRange.instance),
      jsEvent: n,
      view: l.viewApi
    });
  }
}
class fS extends gn {
  constructor() {
    super(...arguments), this.buildViewContext = P(eE), this.buildViewPropTransformers = P(hS), this.buildToolbarProps = P(pS), this.headerRef = ct(), this.footerRef = ct(), this.interactionsStore = {}, this.state = {
      viewLabelId: Nt()
    }, this.registerInteractiveComponent = (e, n) => {
      let r = l0(e, n), s = [
        cS,
        dS
      ].concat(this.props.pluginHooks.componentInteractions).map((o) => new o(r));
      this.interactionsStore[e.uid] = s, Jc[e.uid] = r;
    }, this.unregisterInteractiveComponent = (e) => {
      let n = this.interactionsStore[e.uid];
      if (n) {
        for (let r of n)
          r.destroy();
        delete this.interactionsStore[e.uid];
      }
      delete Jc[e.uid];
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
    let { props: e } = this, { toolbarConfig: n, options: r } = e, i = this.buildToolbarProps(
      e.viewSpec,
      e.dateProfile,
      e.dateProfileGenerator,
      e.currentDate,
      ni(e.options.now, e.dateEnv),
      // TODO: use NowTimer????
      e.viewTitle
    ), l = !1, s = "", o;
    e.isHeightAuto || e.forPrint ? s = "" : r.height != null ? l = !0 : r.contentHeight != null ? s = r.contentHeight : o = Math.max(r.aspectRatio, 0.5);
    let a = this.buildViewContext(e.viewSpec, e.viewApi, e.options, e.dateProfileGenerator, e.dateEnv, e.theme, e.pluginHooks, e.dispatch, e.getCurrentData, e.emitter, e.calendarApi, this.registerInteractiveComponent, this.unregisterInteractiveComponent), u = n.header && n.header.hasTitle ? this.state.viewLabelId : void 0;
    return y(
      hn.Provider,
      { value: a },
      n.header && y(dd, Object.assign({ ref: this.headerRef, extraClassName: "fc-header-toolbar", model: n.header, titleId: u }, i)),
      y(
        uS,
        { liquid: l, height: s, aspectRatio: o, labeledById: u },
        this.renderView(e),
        this.buildAppendContent()
      ),
      n.footer && y(dd, Object.assign({ ref: this.footerRef, extraClassName: "fc-footer-toolbar", model: n.footer, titleId: "" }, i))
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
    return y(G, {}, ...n);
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
function pS(t, e, n, r, i, l) {
  let s = n.build(i, void 0, !1), o = n.buildPrev(e, r, !1), a = n.buildNext(e, r, !1);
  return {
    title: l,
    activeButton: t.type,
    navUnit: t.singleUnit,
    isTodayEnabled: s.isValid && !It(e.currentRange, i),
    isPrevEnabled: o.isValid,
    isNextEnabled: a.isValid
  };
}
function hS(t) {
  return t.map((e) => new e());
}
class gS extends s0 {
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
          Wr(y(i0, { options: r.calendarOptions, theme: r.theme, emitter: r.emitter }, (i, l, s, o) => (this.setClassNames(i), this.setHeight(l), y(
            ih.Provider,
            { value: this.customContentRenderId },
            y(fS, Object.assign({ isHeightAuto: s, forPrint: o }, r))
          ))), this.el);
        });
      } else this.isRendered && (this.isRendered = !1, Wr(null, this.el), this.setClassNames([]), this.setHeight(""));
    }, jv(e), this.el = e, this.renderRunner = new Va(this.handleRenderRequest), new Jw({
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
    if (!Pt(e, this.currentClassNames)) {
      let { classList: n } = this.el;
      for (let r of this.currentClassNames)
        n.remove(r);
      for (let r of e)
        n.add(r);
      this.currentClassNames = e;
    }
  }
  setHeight(e) {
    Zp(this.el, "height", e);
  }
}
const mS = parseInt(String(Us.version).split(".")[0]), vS = mS < 18;
class Fh extends Fn.Component {
  constructor() {
    super(...arguments), this.elRef = Fn.createRef(), this.isUpdating = !1, this.isUnmounting = !1, this.state = {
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
      e.push(Us.createElement(yS, { key: n.id, customRendering: n }));
    return Us.createElement("div", { ref: this.elRef }, e);
  }
  componentDidMount() {
    this.isUnmounting = !1;
    const e = new tw();
    this.handleCustomRendering = e.handle.bind(e), this.calendar = new gS(this.elRef.current, Object.assign(Object.assign({}, this.props), { handleCustomRendering: this.handleCustomRendering })), this.calendar.render(), this.calendar.on("_beforeprint", () => {
      yl.flushSync(() => {
      });
    });
    let n;
    e.subscribe((r) => {
      const i = Date.now(), l = !n;
      // don't call flushSync if React version already does sync rendering by default
      // guards against fatal errors:
      // https://github.com/fullcalendar/fullcalendar/issues/7448
      (vS || //
      l || this.isUpdating || this.isUnmounting || i - n < 100 ? Uh : yl.flushSync)(() => {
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
Fh.act = Uh;
class yS extends Fn.PureComponent {
  render() {
    const { customRendering: e } = this.props, { generatorMeta: n } = e, r = typeof n == "function" ? n(e.renderProps) : n;
    return yl.createPortal(r, e.containerEl);
  }
}
function Uh(t) {
  t();
}
class ES extends Ft {
  constructor() {
    super(...arguments), this.headerElRef = ct();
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
      Uo,
      { elClasses: ["fc-daygrid"], viewSpec: i.viewSpec },
      y(Th, { liquid: !r.isHeightAuto && !r.forPrint, collapsibleWidth: r.forPrint, cols: [], sections: l })
    );
  }
  renderHScrollLayout(e, n, r, i) {
    let l = this.context.pluginHooks.scrollGridImpl;
    if (!l)
      throw new Error("No ScrollGrid implementation");
    let { props: s, context: o } = this, a = !s.forPrint && rd(o.options), u = !s.forPrint && P0(o.options), c = [];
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
        content: O0
      }]
    }), y(
      Uo,
      { elClasses: ["fc-daygrid"], viewSpec: o.viewSpec },
      y(l, { liquid: !s.isHeightAuto && !s.forPrint, forPrint: s.forPrint, collapsibleWidth: s.forPrint, colGroups: [{ cols: [{ span: r, minWidth: i }] }], sections: c })
    );
  }
}
function xi(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n[r] = [];
  for (let r of t)
    n[r.row].push(r);
  return n;
}
function Ni(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n[r] = [];
  for (let r of t)
    n[r.firstCol].push(r);
  return n;
}
function fd(t, e) {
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
const jh = ee({
  hour: "numeric",
  minute: "2-digit",
  omitZeroMinute: !0,
  meridiem: "narrow"
});
function Vh(t) {
  let { display: e } = t.eventRange.ui;
  return e === "list-item" || e === "auto" && !t.eventRange.def.allDay && t.firstCol === t.lastCol && // can't be multi-day
  t.isStart && // "
  t.isEnd;
}
class Wh extends V {
  render() {
    let { props: e } = this;
    return y(H0, Object.assign({}, e, { elClasses: ["fc-daygrid-event", "fc-daygrid-block-event", "fc-h-event"], defaultTimeFormat: jh, defaultDisplayEventEnd: e.defaultDisplayEventEnd, disableResizing: !e.seg.eventRange.def.allDay }));
  }
}
class $h extends V {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i } = e, l = r.eventTimeFormat || jh, s = Cr(i, l, n, !0, e.defaultDisplayEventEnd);
    return y(ql, Object.assign({}, e, { elTag: "a", elClasses: ["fc-daygrid-event", "fc-daygrid-dot-event"], elAttrs: tu(e.seg, n), defaultGenerator: wS, timeText: s, isResizing: !1, isDateSelecting: !1 }));
  }
}
function wS(t) {
  return y(
    G,
    null,
    y("div", { className: "fc-daygrid-event-dot", style: { borderColor: t.borderColor || t.backgroundColor } }),
    t.timeText && y("div", { className: "fc-event-time" }, t.timeText),
    y("div", { className: "fc-event-title" }, t.event.title || y(G, null, " "))
  );
}
class SS extends V {
  constructor() {
    super(...arguments), this.compileSegs = P(AS);
  }
  render() {
    let { props: e } = this, { allSegs: n, invisibleSegs: r } = this.compileSegs(e.singlePlacements);
    return y(Y0, { elClasses: ["fc-daygrid-more-link"], dateProfile: e.dateProfile, todayRange: e.todayRange, allDayDate: e.allDayDate, moreCnt: e.moreCnt, allSegs: n, hiddenSegs: r, alignmentElRef: e.alignmentElRef, alignGridTop: e.alignGridTop, extraDateSpan: e.extraDateSpan, popoverContent: () => {
      let i = (e.eventDrag ? e.eventDrag.affectedInstances : null) || (e.eventResize ? e.eventResize.affectedInstances : null) || {};
      return y(G, null, n.map((l) => {
        let s = l.eventRange.instance.instanceId;
        return y("div", { className: "fc-daygrid-event-harness", key: s, style: {
          visibility: i[s] ? "hidden" : ""
        } }, Vh(l) ? y($h, Object.assign({ seg: l, isDragging: !1, isSelected: s === e.eventSelection, defaultDisplayEventEnd: !1 }, Bn(l, e.todayRange))) : y(Wh, Object.assign({ seg: l, isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: s === e.eventSelection, defaultDisplayEventEnd: !1 }, Bn(l, e.todayRange))));
      }));
    } });
  }
}
function AS(t) {
  let e = [], n = [];
  for (let r of t)
    e.push(r.seg), r.isVisible || n.push(r.seg);
  return { allSegs: e, invisibleSegs: n };
}
const _S = ee({ week: "narrow" });
class CS extends Ft {
  constructor() {
    super(...arguments), this.rootElRef = ct(), this.state = {
      dayNumberId: Nt()
    }, this.handleRootEl = (e) => {
      dt(this.rootElRef, e), dt(this.props.elRef, e);
    };
  }
  render() {
    let { context: e, props: n, state: r, rootElRef: i } = this, { options: l, dateEnv: s } = e, { date: o, dateProfile: a } = n;
    const u = n.showDayNumber && DS(o, a.currentRange, s);
    return y(bh, { elTag: "td", elRef: this.handleRootEl, elClasses: [
      "fc-daygrid-day",
      ...n.extraClassNames || []
    ], elAttrs: Object.assign(Object.assign(Object.assign({}, n.extraDataAttrs), n.showDayNumber ? { "aria-labelledby": r.dayNumberId } : {}), { role: "gridcell" }), defaultGenerator: kS, date: o, dateProfile: a, todayRange: n.todayRange, showDayNumber: n.showDayNumber, isMonthStart: u, extraRenderProps: n.extraRenderProps }, (c, p) => y(
      "div",
      { ref: n.innerElRef, className: "fc-daygrid-day-frame fc-scrollgrid-sync-inner", style: { minHeight: n.minHeight } },
      n.showWeekNumber && y(W0, { elTag: "a", elClasses: ["fc-daygrid-week-number"], elAttrs: Gr(e, o, "week"), date: o, defaultFormat: _S }),
      !p.isDisabled && (n.showDayNumber || xh(l) || n.forceDayTop) ? y(
        "div",
        { className: "fc-daygrid-day-top" },
        y(c, { elTag: "a", elClasses: [
          "fc-daygrid-day-number",
          u && "fc-daygrid-month-start"
        ], elAttrs: Object.assign(Object.assign({}, Gr(e, o)), { id: r.dayNumberId }) })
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
          y(SS, { allDayDate: o, singlePlacements: n.singlePlacements, moreCnt: n.moreCnt, alignmentElRef: i, alignGridTop: !n.showDayNumber, extraDateSpan: n.extraDateSpan, dateProfile: n.dateProfile, eventSelection: n.eventSelection, eventDrag: n.eventDrag, eventResize: n.eventResize, todayRange: n.todayRange })
        )
      ),
      y("div", { className: "fc-daygrid-day-bg" }, n.bgContent)
    ));
  }
}
function kS(t) {
  return t.dayNumberText || y(G, null, " ");
}
function DS(t, e, n) {
  const { start: r, end: i } = e, l = zt(i, -1), s = n.getYear(r), o = n.getMonth(r), a = n.getYear(l), u = n.getMonth(l);
  return !(s === a && o === u) && // first date in current view?
  (t.valueOf() === r.valueOf() || // a month-start that's within the current range?
  n.getDay(t) === 1 && t.valueOf() < i.valueOf());
}
function Qh(t) {
  return t.eventRange.instance.instanceId + ":" + t.firstCol;
}
function Gh(t) {
  return Qh(t) + ":" + t.lastCol;
}
function RS(t, e, n, r, i, l, s) {
  let o = new xS((h) => {
    let g = t[h.index].eventRange.instance.instanceId + ":" + h.span.start + ":" + (h.span.end - 1);
    return i[g] || 1;
  });
  o.allowReslicing = !0, o.strictOrder = r, e === !0 || n === !0 ? (o.maxCoord = l, o.hiddenConsumes = !0) : typeof e == "number" ? o.maxStackCnt = e : typeof n == "number" && (o.maxStackCnt = n, o.hiddenConsumes = !0);
  let a = [], u = [];
  for (let h = 0; h < t.length; h += 1) {
    let g = t[h], m = Gh(g);
    i[m] != null ? a.push({
      index: h,
      span: {
        start: g.firstCol,
        end: g.lastCol + 1
      }
    }) : u.push(g);
  }
  let c = o.addSegs(a), p = o.toRects(), { singleColPlacements: d, multiColPlacements: f, leftoverMargins: v } = TS(p, t, s), E = [], A = [];
  for (let h of u) {
    f[h.firstCol].push({
      seg: h,
      isVisible: !1,
      isAbsolute: !0,
      absoluteTop: 0,
      marginTop: 0
    });
    for (let g = h.firstCol; g <= h.lastCol; g += 1)
      d[g].push({
        seg: Ln(h, g, g + 1, s),
        isVisible: !1,
        isAbsolute: !1,
        absoluteTop: 0,
        marginTop: 0
      });
  }
  for (let h = 0; h < s.length; h += 1)
    E.push(0);
  for (let h of c) {
    let g = t[h.index], m = h.span;
    f[m.start].push({
      seg: Ln(g, m.start, m.end, s),
      isVisible: !1,
      isAbsolute: !0,
      absoluteTop: 0,
      marginTop: 0
    });
    for (let S = m.start; S < m.end; S += 1)
      E[S] += 1, d[S].push({
        seg: Ln(g, S, S + 1, s),
        isVisible: !1,
        isAbsolute: !1,
        absoluteTop: 0,
        marginTop: 0
      });
  }
  for (let h = 0; h < s.length; h += 1)
    A.push(v[h]);
  return { singleColPlacements: d, multiColPlacements: f, moreCnts: E, moreMarginTops: A };
}
function TS(t, e, n) {
  let r = bS(t, n.length), i = [], l = [], s = [];
  for (let o = 0; o < n.length; o += 1) {
    let a = r[o], u = [], c = 0, p = 0;
    for (let f of a) {
      let v = e[f.index];
      u.push({
        seg: Ln(v, o, o + 1, n),
        isVisible: !0,
        isAbsolute: !1,
        absoluteTop: f.levelCoord,
        marginTop: f.levelCoord - c
      }), c = f.levelCoord + f.thickness;
    }
    let d = [];
    c = 0, p = 0;
    for (let f of a) {
      let v = e[f.index], E = f.span.end - f.span.start > 1, A = f.span.start === o;
      p += f.levelCoord - c, c = f.levelCoord + f.thickness, E ? (p += f.thickness, A && d.push({
        seg: Ln(v, f.span.start, f.span.end, n),
        isVisible: !0,
        isAbsolute: !0,
        absoluteTop: f.levelCoord,
        marginTop: 0
      })) : A && (d.push({
        seg: Ln(v, f.span.start, f.span.end, n),
        isVisible: !0,
        isAbsolute: !1,
        absoluteTop: f.levelCoord,
        marginTop: p
        // claim the margin
      }), p = 0);
    }
    i.push(u), l.push(d), s.push(p);
  }
  return { singleColPlacements: i, multiColPlacements: l, leftoverMargins: s };
}
function bS(t, e) {
  let n = [];
  for (let r = 0; r < e; r += 1)
    n.push([]);
  for (let r of t)
    for (let i = r.span.start; i < r.span.end; i += 1)
      n[i].push(r);
  return n;
}
function Ln(t, e, n, r) {
  if (t.firstCol === e && t.lastCol === n - 1)
    return t;
  let i = t.eventRange, l = i.range, s = an(l, {
    start: r[e].date,
    end: se(r[n - 1].date, 1)
  });
  return Object.assign(Object.assign({}, t), { firstCol: e, lastCol: n - 1, eventRange: {
    def: i.def,
    ui: Object.assign(Object.assign({}, i.ui), { durationEditable: !1 }),
    instance: i.instance,
    range: s
  }, isStart: t.isStart && s.start.valueOf() === l.start.valueOf(), isEnd: t.isEnd && s.end.valueOf() === l.end.valueOf() });
}
class xS extends g0 {
  constructor() {
    super(...arguments), this.hiddenConsumes = !1, this.forceHidden = {};
  }
  addSegs(e) {
    const n = super.addSegs(e), { entriesByLevel: r } = this, i = (l) => !this.forceHidden[kr(l)];
    for (let l = 0; l < r.length; l += 1)
      r[l] = r[l].filter(i);
    return n;
  }
  handleInvalidInsertion(e, n, r) {
    const { entriesByLevel: i, forceHidden: l } = this, { touchingEntry: s, touchingLevel: o, touchingLateral: a } = e;
    if (this.hiddenConsumes && s) {
      const u = kr(s);
      if (!l[u])
        if (this.allowReslicing) {
          const c = Object.assign(Object.assign({}, s), { span: _h(s.span, n.span) }), p = kr(c);
          l[p] = !0, i[o][a] = c, r.push(c), this.splitEntry(s, n, r);
        } else
          l[u] = !0, r.push(s);
    }
    super.handleInvalidInsertion(e, n, r);
  }
}
class Yh extends Ft {
  constructor() {
    super(...arguments), this.cellElRefs = new Jt(), this.frameElRefs = new Jt(), this.fgElRefs = new Jt(), this.segHarnessRefs = new Jt(), this.rootElRef = ct(), this.state = {
      framePositions: null,
      maxContentHeight: null,
      segHeights: {}
    }, this.handleResize = (e) => {
      e && this.updateSizing(!0);
    };
  }
  render() {
    let { props: e, state: n, context: r } = this, { options: i } = r, l = e.cells.length, s = Ni(e.businessHourSegs, l), o = Ni(e.bgEventSegs, l), a = Ni(this.getHighlightSegs(), l), u = Ni(this.getMirrorSegs(), l), { singleColPlacements: c, multiColPlacements: p, moreCnts: d, moreMarginTops: f } = RS(yh(e.fgEventSegs, i.eventOrder), e.dayMaxEvents, e.dayMaxEventRows, i.eventOrderStrict, n.segHeights, n.maxContentHeight, e.cells), v = (
      // TODO: messy way to compute this
      e.eventDrag && e.eventDrag.affectedInstances || e.eventResize && e.eventResize.affectedInstances || {}
    );
    return y(
      "tr",
      { ref: this.rootElRef, role: "row" },
      e.renderIntro && e.renderIntro(),
      e.cells.map((E, A) => {
        let h = this.renderFgSegs(A, e.forPrint ? c[A] : p[A], e.todayRange, v), g = this.renderFgSegs(A, NS(u[A], p), e.todayRange, {}, !!e.eventDrag, !!e.eventResize, !1);
        return y(CS, { key: E.key, elRef: this.cellElRefs.createRef(E.key), innerElRef: this.frameElRefs.createRef(E.key), dateProfile: e.dateProfile, date: E.date, showDayNumber: e.showDayNumbers, showWeekNumber: e.showWeekNumbers && A === 0, forceDayTop: e.showWeekNumbers, todayRange: e.todayRange, eventSelection: e.eventSelection, eventDrag: e.eventDrag, eventResize: e.eventResize, extraRenderProps: E.extraRenderProps, extraDataAttrs: E.extraDataAttrs, extraClassNames: E.extraClassNames, extraDateSpan: E.extraDateSpan, moreCnt: d[A], moreMarginTop: f[A], singlePlacements: c[A], fgContentElRef: this.fgElRefs.createRef(E.key), fgContent: (
          // Fragment scopes the keys
          y(
            G,
            null,
            y(G, null, h),
            y(G, null, g)
          )
        ), bgContent: (
          // Fragment scopes the keys
          y(
            G,
            null,
            this.renderFillSegs(a[A], "highlight"),
            this.renderFillSegs(s[A], "non-business"),
            this.renderFillSegs(o[A], "bg-event")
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
    this.updateSizing(!Je(e, r));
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
    let { context: a } = this, { eventSelection: u } = this.props, { framePositions: c } = this.state, p = this.props.cells.length === 1, d = l || s || o, f = [];
    if (c)
      for (let v of n) {
        let { seg: E } = v, { instanceId: A } = E.eventRange.instance, h = v.isVisible && !i[A], g = v.isAbsolute, m = "", S = "";
        g && (a.isRtl ? (S = 0, m = c.lefts[E.lastCol] - c.lefts[E.firstCol]) : (m = 0, S = c.rights[E.firstCol] - c.rights[E.lastCol])), f.push(y("div", { className: "fc-daygrid-event-harness" + (g ? " fc-daygrid-event-harness-abs" : ""), key: Qh(E), ref: d ? null : this.segHarnessRefs.createRef(Gh(E)), style: {
          visibility: h ? "" : "hidden",
          marginTop: g ? "" : v.marginTop,
          top: g ? v.absoluteTop : "",
          left: m,
          right: S
        } }, Vh(E) ? y($h, Object.assign({ seg: E, isDragging: l, isSelected: A === u, defaultDisplayEventEnd: p }, Bn(E, r))) : y(Wh, Object.assign({ seg: E, isDragging: l, isResizing: s, isDateSelecting: o, isSelected: A === u, defaultDisplayEventEnd: p }, Bn(E, r)))));
      }
    return f;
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
        s.push(y("div", { key: ZE(o.eventRange), className: "fc-daygrid-bg-harness", style: a }, n === "bg-event" ? y(U0, Object.assign({ seg: o }, Bn(o, i))) : V0(n)));
      }
    return y(G, {}, ...s);
  }
  updateSizing(e) {
    let { props: n, state: r, frameElRefs: i } = this;
    if (!n.forPrint && n.clientWidth !== null) {
      if (e) {
        let a = n.cells.map((u) => i.currentMap[u.key]);
        if (a.length) {
          let u = this.rootElRef.current, c = new xl(
            u,
            a,
            !0,
            // isHorizontal
            !1
          );
          (!r.framePositions || !r.framePositions.similarTo(c)) && this.setState({
            framePositions: new xl(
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
Yh.addStateEquality({
  segHeights: Je
});
function NS(t, e) {
  if (!t.length)
    return [];
  let n = IS(e);
  return t.map((r) => ({
    seg: r,
    isVisible: !0,
    isAbsolute: !0,
    absoluteTop: n[r.eventRange.instance.instanceId],
    marginTop: 0
  }));
}
function IS(t) {
  let e = {};
  for (let n of t)
    for (let r of n)
      e[r.seg.eventRange.instance.instanceId] = r.absoluteTop;
  return e;
}
class MS extends Ft {
  constructor() {
    super(...arguments), this.splitBusinessHourSegs = P(xi), this.splitBgEventSegs = P(xi), this.splitFgEventSegs = P(xi), this.splitDateSelectionSegs = P(xi), this.splitEventDrag = P(fd), this.splitEventResize = P(fd), this.rowRefs = new Jt();
  }
  render() {
    let { props: e, context: n } = this, r = e.cells.length, i = this.splitBusinessHourSegs(e.businessHourSegs, r), l = this.splitBgEventSegs(e.bgEventSegs, r), s = this.splitFgEventSegs(e.fgEventSegs, r), o = this.splitDateSelectionSegs(e.dateSelectionSegs, r), a = this.splitEventDrag(e.eventDrag, r), u = this.splitEventResize(e.eventResize, r), c = r >= 7 && e.clientWidth ? e.clientWidth / n.options.aspectRatio / 6 : null;
    return y(Zl, { unit: "day" }, (p, d) => y(G, null, e.cells.map((f, v) => y(Yh, {
      ref: this.rowRefs.createRef(v),
      key: f.length ? f[0].date.toISOString() : v,
      showDayNumbers: r > 1,
      showWeekNumbers: e.showWeekNumbers,
      todayRange: d,
      dateProfile: e.dateProfile,
      cells: f,
      renderIntro: e.renderRowIntro,
      businessHourSegs: i[v],
      eventSelection: e.eventSelection,
      bgEventSegs: l[v].filter(OS),
      fgEventSegs: s[v],
      dateSelectionSegs: o[v],
      eventDrag: a[v],
      eventResize: u[v],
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
    this.rowPositions = new xl(
      this.rootEl,
      this.rowRefs.collect().map((e) => e.getCellEls()[0]),
      // first cell el in each row. TODO: not optimal
      !1,
      !0
    ), this.colPositions = new xl(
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
    let r = this.props.cells[e][n].date, i = se(r, 1);
    return { start: r, end: i };
  }
}
function OS(t) {
  return t.eventRange.def.allDay;
}
class PS extends Ft {
  constructor() {
    super(...arguments), this.elRef = ct(), this.needsScrollReset = !1;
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
          y(MS, { dateProfile: e.dateProfile, cells: e.cells, renderRowIntro: e.renderRowIntro, showWeekNumbers: e.showWeekNumbers, clientWidth: e.clientWidth, clientHeight: e.clientHeight, businessHourSegs: e.businessHourSegs, bgEventSegs: e.bgEventSegs, fgEventSegs: e.fgEventSegs, dateSelectionSegs: e.dateSelectionSegs, eventSelection: e.eventSelection, eventDrag: e.eventDrag, eventResize: e.eventResize, dayMaxEvents: r, dayMaxEventRows: n, forPrint: e.forPrint, isHitComboAllowed: e.isHitComboAllowed })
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
      const e = zS(this.elRef.current, this.props.dateProfile);
      if (e) {
        const n = e.closest(".fc-daygrid-body"), r = n.closest(".fc-scroller"), i = e.getBoundingClientRect().top - n.getBoundingClientRect().top;
        r.scrollTop = i ? i + 1 : 0;
      }
      this.needsScrollReset = !1;
    }
  }
}
function zS(t, e) {
  let n;
  return e.currentRangeUnit.match(/year|month/) && (n = t.querySelector(`[data-date="${ky(e.currentDate)}-01"]`)), n || (n = t.querySelector(`[data-date="${Jr(e.currentDate)}"]`)), n;
}
class HS extends C0 {
  constructor() {
    super(...arguments), this.forceDayIfListItem = !0;
  }
  sliceRange(e, n) {
    return n.sliceRange(e);
  }
}
class BS extends Ft {
  constructor() {
    super(...arguments), this.slicer = new HS(), this.tableRef = ct();
  }
  render() {
    let { props: e, context: n } = this;
    return y(PS, Object.assign({ ref: this.tableRef }, this.slicer.sliceProps(e, e.dateProfile, e.nextDayThreshold, n, e.dayTableModel), { dateProfile: e.dateProfile, cells: e.dayTableModel.cells, colGroupNode: e.colGroupNode, tableMinWidth: e.tableMinWidth, renderRowIntro: e.renderRowIntro, dayMaxEvents: e.dayMaxEvents, dayMaxEventRows: e.dayMaxEventRows, showWeekNumbers: e.showWeekNumbers, expandRows: e.expandRows, headerAlignElRef: e.headerAlignElRef, clientWidth: e.clientWidth, clientHeight: e.clientHeight, forPrint: e.forPrint }));
  }
}
class LS extends ES {
  constructor() {
    super(...arguments), this.buildDayTableModel = P(FS), this.headerRef = ct(), this.tableRef = ct();
  }
  render() {
    let { options: e, dateProfileGenerator: n } = this.context, { props: r } = this, i = this.buildDayTableModel(r.dateProfile, n), l = e.dayHeaders && y(w0, { ref: this.headerRef, dateProfile: r.dateProfile, dates: i.headerDates, datesRepDistinctDays: i.rowCnt === 1 }), s = (o) => y(BS, { ref: this.tableRef, dateProfile: r.dateProfile, dayTableModel: i, businessHours: r.businessHours, dateSelection: r.dateSelection, eventStore: r.eventStore, eventUiBases: r.eventUiBases, eventSelection: r.eventSelection, eventDrag: r.eventDrag, eventResize: r.eventResize, nextDayThreshold: e.nextDayThreshold, colGroupNode: o.tableColGroupNode, tableMinWidth: o.tableMinWidth, dayMaxEvents: e.dayMaxEvents, dayMaxEventRows: e.dayMaxEventRows, showWeekNumbers: e.weekNumbers, expandRows: !r.isHeightAuto, headerAlignElRef: this.headerElRef, clientWidth: o.clientWidth, clientHeight: o.clientHeight, forPrint: r.forPrint });
    return e.dayMinWidth ? this.renderHScrollLayout(l, s, i.colCnt, e.dayMinWidth) : this.renderSimpleLayout(l, s);
  }
}
function FS(t, e) {
  let n = new A0(t.renderRange, e);
  return new _0(n, /year|month|week/.test(t.currentRangeUnit));
}
class US extends oh {
  // Computes the date range that will be rendered
  buildRenderRange(e, n, r) {
    let i = super.buildRenderRange(e, n, r), { props: l } = this;
    return jS({
      currentRange: i,
      snapToWeek: /^(year|month)$/.test(n),
      fixedWeekCount: l.fixedWeekCount,
      dateEnv: l.dateEnv
    });
  }
}
function jS(t) {
  let { dateEnv: e, currentRange: n } = t, { start: r, end: i } = n, l;
  if (t.snapToWeek && (r = e.startOfWeek(r), l = e.startOfWeek(i), l.valueOf() !== i.valueOf() && (i = Hc(l, 1))), t.fixedWeekCount) {
    let s = e.startOfWeek(e.startOfMonth(se(n.end, -1))), o = Math.ceil(
      // could be partial weeks due to hiddenDays
      py(s, i)
    );
    i = Hc(i, 6 - o);
  }
  return { start: r, end: i };
}
var VS = ':root{--fc-daygrid-event-dot-width:8px}.fc-daygrid-day-events:after,.fc-daygrid-day-events:before,.fc-daygrid-day-frame:after,.fc-daygrid-day-frame:before,.fc-daygrid-event-harness:after,.fc-daygrid-event-harness:before{clear:both;content:"";display:table}.fc .fc-daygrid-body{position:relative;z-index:1}.fc .fc-daygrid-day.fc-day-today{background-color:var(--fc-today-bg-color)}.fc .fc-daygrid-day-frame{min-height:100%;position:relative}.fc .fc-daygrid-day-top{display:flex;flex-direction:row-reverse}.fc .fc-day-other .fc-daygrid-day-top{opacity:.3}.fc .fc-daygrid-day-number{padding:4px;position:relative;z-index:4}.fc .fc-daygrid-month-start{font-size:1.1em;font-weight:700}.fc .fc-daygrid-day-events{margin-top:1px}.fc .fc-daygrid-body-balanced .fc-daygrid-day-events{left:0;position:absolute;right:0}.fc .fc-daygrid-body-unbalanced .fc-daygrid-day-events{min-height:2em;position:relative}.fc .fc-daygrid-body-natural .fc-daygrid-day-events{margin-bottom:1em}.fc .fc-daygrid-event-harness{position:relative}.fc .fc-daygrid-event-harness-abs{left:0;position:absolute;right:0;top:0}.fc .fc-daygrid-bg-harness{bottom:0;position:absolute;top:0}.fc .fc-daygrid-day-bg .fc-non-business{z-index:1}.fc .fc-daygrid-day-bg .fc-bg-event{z-index:2}.fc .fc-daygrid-day-bg .fc-highlight{z-index:3}.fc .fc-daygrid-event{margin-top:1px;z-index:6}.fc .fc-daygrid-event.fc-event-mirror{z-index:7}.fc .fc-daygrid-day-bottom{font-size:.85em;margin:0 2px}.fc .fc-daygrid-day-bottom:after,.fc .fc-daygrid-day-bottom:before{clear:both;content:"";display:table}.fc .fc-daygrid-more-link{border-radius:3px;cursor:pointer;line-height:1;margin-top:1px;max-width:100%;overflow:hidden;padding:2px;position:relative;white-space:nowrap;z-index:4}.fc .fc-daygrid-more-link:hover{background-color:rgba(0,0,0,.1)}.fc .fc-daygrid-week-number{background-color:var(--fc-neutral-bg-color);color:var(--fc-neutral-text-color);min-width:1.5em;padding:2px;position:absolute;text-align:center;top:0;z-index:5}.fc .fc-more-popover .fc-popover-body{min-width:220px;padding:10px}.fc-direction-ltr .fc-daygrid-event.fc-event-start,.fc-direction-rtl .fc-daygrid-event.fc-event-end{margin-left:2px}.fc-direction-ltr .fc-daygrid-event.fc-event-end,.fc-direction-rtl .fc-daygrid-event.fc-event-start{margin-right:2px}.fc-direction-ltr .fc-daygrid-more-link{float:left}.fc-direction-ltr .fc-daygrid-week-number{border-radius:0 0 3px 0;left:0}.fc-direction-rtl .fc-daygrid-more-link{float:right}.fc-direction-rtl .fc-daygrid-week-number{border-radius:0 0 0 3px;right:0}.fc-liquid-hack .fc-daygrid-day-frame{position:static}.fc-daygrid-event{border-radius:3px;font-size:var(--fc-small-font-size);position:relative;white-space:nowrap}.fc-daygrid-block-event .fc-event-time{font-weight:700}.fc-daygrid-block-event .fc-event-time,.fc-daygrid-block-event .fc-event-title{padding:1px}.fc-daygrid-dot-event{align-items:center;display:flex;padding:2px 0}.fc-daygrid-dot-event .fc-event-title{flex-grow:1;flex-shrink:1;font-weight:700;min-width:0;overflow:hidden}.fc-daygrid-dot-event.fc-event-mirror,.fc-daygrid-dot-event:hover{background:rgba(0,0,0,.1)}.fc-daygrid-dot-event.fc-event-selected:before{bottom:-10px;top:-10px}.fc-daygrid-event-dot{border:calc(var(--fc-daygrid-event-dot-width)/2) solid var(--fc-event-border-color);border-radius:calc(var(--fc-daygrid-event-dot-width)/2);box-sizing:content-box;height:0;margin:0 4px;width:0}.fc-direction-ltr .fc-daygrid-event .fc-event-time{margin-right:3px}.fc-direction-rtl .fc-daygrid-event .fc-event-time{margin-left:3px}';
ja(VS);
var WS = Ut({
  name: "@fullcalendar/daygrid",
  initialView: "dayGridMonth",
  views: {
    dayGrid: {
      component: LS,
      dateProfileGeneratorClass: US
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
class $S extends V {
  constructor() {
    super(...arguments), this.state = {
      textId: Nt()
    };
  }
  render() {
    let { theme: e, dateEnv: n, options: r, viewApi: i } = this.context, { cellId: l, dayDate: s, todayRange: o } = this.props, { textId: a } = this.state, u = nu(s, o), c = r.listDayFormat ? n.format(s, r.listDayFormat) : "", p = r.listDaySideFormat ? n.format(s, r.listDaySideFormat) : "", d = Object.assign({
      date: n.toDate(s),
      view: i,
      textId: a,
      text: c,
      sideText: p,
      navLinkAttrs: Gr(this.context, s),
      sideNavLinkAttrs: Gr(this.context, s, "day", !1)
    }, u);
    return y(Be, { elTag: "tr", elClasses: [
      "fc-list-day",
      ...Yl(u, e)
    ], elAttrs: {
      "data-date": Jr(s)
    }, renderProps: d, generatorName: "dayHeaderContent", customGenerator: r.dayHeaderContent, defaultGenerator: QS, classNameGenerator: r.dayHeaderClassNames, didMount: r.dayHeaderDidMount, willUnmount: r.dayHeaderWillUnmount }, (f) => (
      // TODO: force-hide top border based on :first-child
      y(
        "th",
        { scope: "colgroup", colSpan: 3, id: l, "aria-labelledby": a },
        y(f, { elTag: "div", elClasses: [
          "fc-list-day-cushion",
          e.getClass("tableCellShaded")
        ] })
      )
    ));
  }
}
function QS(t) {
  return y(
    G,
    null,
    t.text && y("a", Object.assign({ id: t.textId, className: "fc-list-day-text" }, t.navLinkAttrs), t.text),
    t.sideText && /* not keyboard tabbable */
    y("a", Object.assign({ "aria-hidden": !0, className: "fc-list-day-side-text" }, t.sideNavLinkAttrs), t.sideText)
  );
}
const GS = ee({
  hour: "numeric",
  minute: "2-digit",
  meridiem: "short"
});
class YS extends V {
  render() {
    let { props: e, context: n } = this, { options: r } = n, { seg: i, timeHeaderId: l, eventHeaderId: s, dateHeaderId: o } = e, a = r.eventTimeFormat || GS;
    return y(ql, Object.assign({}, e, { elTag: "tr", elClasses: [
      "fc-list-event",
      i.eventRange.def.url && "fc-event-forced-url"
    ], defaultGenerator: () => ZS(i, n), seg: i, timeText: "", disableDragging: !0, disableResizing: !0 }), (u, c) => y(
      G,
      null,
      qS(i, a, n, l, o),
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
function ZS(t, e) {
  let n = tu(t, e);
  return y("a", Object.assign({}, n), t.eventRange.def.title);
}
function qS(t, e, n, r, i) {
  let { options: l } = n;
  if (l.displayEventTime !== !1) {
    let s = t.eventRange.def, o = t.eventRange.instance, a = !1, u;
    if (s.allDay ? a = !0 : cE(t.eventRange.range) ? t.isStart ? u = Cr(t, e, n, null, null, o.range.start, t.end) : t.isEnd ? u = Cr(t, e, n, null, null, t.start, o.range.end) : a = !0 : u = Cr(t, e, n), a) {
      let c = {
        text: n.options.allDayText,
        view: n.viewApi
      };
      return y(Be, { elTag: "td", elClasses: ["fc-list-event-time"], elAttrs: {
        headers: `${r} ${i}`
      }, renderProps: c, generatorName: "allDayContent", customGenerator: l.allDayContent, defaultGenerator: KS, classNameGenerator: l.allDayClassNames, didMount: l.allDayDidMount, willUnmount: l.allDayWillUnmount });
    }
    return y("td", { className: "fc-list-event-time" }, u);
  }
  return null;
}
function KS(t) {
  return t.text;
}
class XS extends Ft {
  constructor() {
    super(...arguments), this.computeDateVars = P(eA), this.eventStoreToSegs = P(this._eventStoreToSegs), this.state = {
      timeHeaderId: Nt(),
      eventHeaderId: Nt(),
      dateHeaderIdRoot: Nt()
    }, this.setRootEl = (e) => {
      e ? this.context.registerInteractiveComponent(this, {
        el: e
      }) : this.context.unregisterInteractiveComponent(this);
    };
  }
  render() {
    let { props: e, context: n } = this, { dayDates: r, dayRanges: i } = this.computeDateVars(e.dateProfile), l = this.eventStoreToSegs(e.eventStore, e.eventUiBases, i);
    return y(
      Uo,
      { elRef: this.setRootEl, elClasses: [
        "fc-list",
        n.theme.getClass("table"),
        n.options.stickyHeaderDates !== !1 ? "fc-list-sticky" : ""
      ], viewSpec: n.viewSpec },
      y(Dh, { liquid: !e.isHeightAuto, overflowX: e.isHeightAuto ? "visible" : "hidden", overflowY: e.isHeightAuto ? "visible" : "auto" }, l.length > 0 ? this.renderSegList(l, r) : this.renderEmptyMessage())
    );
  }
  renderEmptyMessage() {
    let { options: e, viewApi: n } = this.context, r = {
      text: e.noEventsText,
      view: n
    };
    return y(Be, { elTag: "div", elClasses: ["fc-list-empty"], renderProps: r, generatorName: "noEventsContent", customGenerator: e.noEventsContent, defaultGenerator: JS, classNameGenerator: e.noEventsClassNames, didMount: e.noEventsDidMount, willUnmount: e.noEventsWillUnmount }, (i) => y(i, { elTag: "div", elClasses: ["fc-list-empty-cushion"] }));
  }
  renderSegList(e, n) {
    let { theme: r, options: i } = this.context, { timeHeaderId: l, eventHeaderId: s, dateHeaderIdRoot: o } = this.state, a = tA(e);
    return y(Zl, { unit: "day" }, (u, c) => {
      let p = [];
      for (let d = 0; d < a.length; d += 1) {
        let f = a[d];
        if (f) {
          let v = Jr(n[d]), E = o + "-" + v;
          p.push(y($S, { key: v, cellId: E, dayDate: n[d], todayRange: c })), f = yh(f, i.eventOrder);
          for (let A of f)
            p.push(y(YS, Object.assign({ key: v + ":" + A.eventRange.instance.instanceId, seg: A, isDragging: !1, isResizing: !1, isDateSelecting: !1, isSelected: !1, timeHeaderId: l, eventHeaderId: s, dateHeaderId: E }, Bn(A, c, u))));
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
        y("tbody", null, p)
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
      if (a = an(l, n[o]), a && (u = {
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
function JS(t) {
  return t.text;
}
function eA(t) {
  let e = $(t.renderRange.start), n = t.renderRange.end, r = [], i = [];
  for (; e < n; )
    r.push(e), i.push({
      start: e,
      end: se(e, 1)
    }), e = se(e, 1);
  return { dayDates: r, dayRanges: i };
}
function tA(t) {
  let e = [], n, r;
  for (n = 0; n < t.length; n += 1)
    r = t[n], (e[r.dayIndex] || (e[r.dayIndex] = [])).push(r);
  return e;
}
var nA = ':root{--fc-list-event-dot-width:10px;--fc-list-event-hover-bg-color:#f5f5f5}.fc-theme-standard .fc-list{border:1px solid var(--fc-border-color)}.fc .fc-list-empty{align-items:center;background-color:var(--fc-neutral-bg-color);display:flex;height:100%;justify-content:center}.fc .fc-list-empty-cushion{margin:5em 0}.fc .fc-list-table{border-style:hidden;width:100%}.fc .fc-list-table tr>*{border-left:0;border-right:0}.fc .fc-list-sticky .fc-list-day>*{background:var(--fc-page-bg-color);position:sticky;top:0}.fc .fc-list-table thead{left:-10000px;position:absolute}.fc .fc-list-table tbody>tr:first-child th{border-top:0}.fc .fc-list-table th{padding:0}.fc .fc-list-day-cushion,.fc .fc-list-table td{padding:8px 14px}.fc .fc-list-day-cushion:after{clear:both;content:"";display:table}.fc-theme-standard .fc-list-day-cushion{background-color:var(--fc-neutral-bg-color)}.fc-direction-ltr .fc-list-day-text,.fc-direction-rtl .fc-list-day-side-text{float:left}.fc-direction-ltr .fc-list-day-side-text,.fc-direction-rtl .fc-list-day-text{float:right}.fc-direction-ltr .fc-list-table .fc-list-event-graphic{padding-right:0}.fc-direction-rtl .fc-list-table .fc-list-event-graphic{padding-left:0}.fc .fc-list-event.fc-event-forced-url{cursor:pointer}.fc .fc-list-event:hover td{background-color:var(--fc-list-event-hover-bg-color)}.fc .fc-list-event-graphic,.fc .fc-list-event-time{white-space:nowrap;width:1px}.fc .fc-list-event-dot{border:calc(var(--fc-list-event-dot-width)/2) solid var(--fc-event-border-color);border-radius:calc(var(--fc-list-event-dot-width)/2);box-sizing:content-box;display:inline-block;height:0;width:0}.fc .fc-list-event-title a{color:inherit;text-decoration:none}.fc .fc-list-event.fc-event-forced-url:hover a{text-decoration:underline}';
ja(nA);
const rA = {
  listDayFormat: pd,
  listDaySideFormat: pd,
  noEventsClassNames: w,
  noEventsContent: w,
  noEventsDidMount: w,
  noEventsWillUnmount: w
  // noEventsText is defined in base options
};
function pd(t) {
  return t === !1 ? null : ee(t);
}
var iA = Ut({
  name: "@fullcalendar/list",
  optionRefiners: rA,
  views: {
    list: {
      component: XS,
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
}), lA = {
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
const sA = {
  routine: "例行",
  task: "任务",
  approval: "审批到期"
};
function oA({ snap: t }) {
  return /* @__PURE__ */ vn.jsxs("div", { className: "card jc-cal", children: [
    /* @__PURE__ */ vn.jsx("div", { className: "k", children: "日历时间线" }),
    /* @__PURE__ */ vn.jsx("p", { className: "sub", children: t.live ? "例行下次执行、任务创建与待审批到期，一图看清（后端数据）。" : "演示模式：只显示本机演示例行与任务，不显示假审批。" }),
    t.err ? /* @__PURE__ */ vn.jsx("p", { className: "sub", role: "alert", children: t.err }) : null,
    /* @__PURE__ */ vn.jsx(
      Fh,
      {
        plugins: [WS, iA],
        initialView: "listWeek",
        locale: lA,
        headerToolbar: {
          left: "prev,next today",
          center: "title",
          right: "dayGridMonth,listWeek"
        },
        buttonText: { today: "今天", month: "月", week: "列表" },
        noEventsText: "这段时间没有例行、任务或审批到期",
        height: "auto",
        events: t.events.map((e) => ({
          id: e.id,
          start: e.start,
          title: sA[e.kind] + " · " + e.title,
          classNames: ["jc-cal-" + e.kind]
        }))
      }
    )
  ] });
}
const Fs = /* @__PURE__ */ new Map();
function aA(t, e) {
  const n = document.getElementById(t);
  if (!n) return !1;
  let r = Fs.get(t);
  if (r && !n.firstChild) {
    try {
      r.unmount();
    } catch {
    }
    Fs.delete(t), r = void 0;
  }
  if (!r || r._jcEl !== n) {
    if (r)
      try {
        r.unmount();
      } catch {
      }
    r = Rp(n), r._jcEl = n, Fs.set(t, r);
  }
  return r.render(/* @__PURE__ */ vn.jsx(oA, { snap: e })), !0;
}
export {
  aA as renderCalendarIsland
};
