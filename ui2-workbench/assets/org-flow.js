function Bd(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Wd = { exports: {} }, El = {}, Ud = { exports: {} }, re = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Fo = Symbol.for("react.element"), uy = Symbol.for("react.portal"), ay = Symbol.for("react.fragment"), cy = Symbol.for("react.strict_mode"), fy = Symbol.for("react.profiler"), dy = Symbol.for("react.provider"), hy = Symbol.for("react.context"), py = Symbol.for("react.forward_ref"), gy = Symbol.for("react.suspense"), my = Symbol.for("react.memo"), yy = Symbol.for("react.lazy"), Ec = Symbol.iterator;
function vy(e) {
  return e === null || typeof e != "object" ? null : (e = Ec && e[Ec] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Yd = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, Xd = Object.assign, Qd = {};
function Dr(e, t, n) {
  this.props = e, this.context = t, this.refs = Qd, this.updater = n || Yd;
}
Dr.prototype.isReactComponent = {};
Dr.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
Dr.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function Gd() {
}
Gd.prototype = Dr.prototype;
function Ju(e, t, n) {
  this.props = e, this.context = t, this.refs = Qd, this.updater = n || Yd;
}
var ea = Ju.prototype = new Gd();
ea.constructor = Ju;
Xd(ea, Dr.prototype);
ea.isPureReactComponent = !0;
var Cc = Array.isArray, Kd = Object.prototype.hasOwnProperty, ta = { current: null }, Zd = { key: !0, ref: !0, __self: !0, __source: !0 };
function qd(e, t, n) {
  var r, o = {}, i = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (i = "" + t.key), t) Kd.call(t, r) && !Zd.hasOwnProperty(r) && (o[r] = t[r]);
  var s = arguments.length - 2;
  if (s === 1) o.children = n;
  else if (1 < s) {
    for (var u = Array(s), a = 0; a < s; a++) u[a] = arguments[a + 2];
    o.children = u;
  }
  if (e && e.defaultProps) for (r in s = e.defaultProps, s) o[r] === void 0 && (o[r] = s[r]);
  return { $$typeof: Fo, type: e, key: i, ref: l, props: o, _owner: ta.current };
}
function wy(e, t) {
  return { $$typeof: Fo, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function na(e) {
  return typeof e == "object" && e !== null && e.$$typeof === Fo;
}
function xy(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var Nc = /\/+/g;
function os(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? xy("" + e.key) : t.toString(36);
}
function Ci(e, t, n, r, o) {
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
        case Fo:
        case uy:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + os(l, 0) : r, Cc(o) ? (n = "", e != null && (n = e.replace(Nc, "$&/") + "/"), Ci(o, t, n, "", function(a) {
    return a;
  })) : o != null && (na(o) && (o = wy(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(Nc, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", Cc(e)) for (var s = 0; s < e.length; s++) {
    i = e[s];
    var u = r + os(i, s);
    l += Ci(i, t, n, u, o);
  }
  else if (u = vy(e), typeof u == "function") for (e = u.call(e), s = 0; !(i = e.next()).done; ) i = i.value, u = r + os(i, s++), l += Ci(i, t, n, u, o);
  else if (i === "object") throw t = String(e), Error("Objects are not valid as a React child (found: " + (t === "[object Object]" ? "object with keys {" + Object.keys(e).join(", ") + "}" : t) + "). If you meant to render a collection of children, use an array instead.");
  return l;
}
function Jo(e, t, n) {
  if (e == null) return e;
  var r = [], o = 0;
  return Ci(e, r, "", "", function(i) {
    return t.call(n, i, o++);
  }), r;
}
function _y(e) {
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
var De = { current: null }, Ni = { transition: null }, ky = { ReactCurrentDispatcher: De, ReactCurrentBatchConfig: Ni, ReactCurrentOwner: ta };
function Jd() {
  throw Error("act(...) is not supported in production builds of React.");
}
re.Children = { map: Jo, forEach: function(e, t, n) {
  Jo(e, function() {
    t.apply(this, arguments);
  }, n);
}, count: function(e) {
  var t = 0;
  return Jo(e, function() {
    t++;
  }), t;
}, toArray: function(e) {
  return Jo(e, function(t) {
    return t;
  }) || [];
}, only: function(e) {
  if (!na(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
re.Component = Dr;
re.Fragment = ay;
re.Profiler = fy;
re.PureComponent = Ju;
re.StrictMode = cy;
re.Suspense = gy;
re.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = ky;
re.act = Jd;
re.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = Xd({}, e.props), o = e.key, i = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (i = t.ref, l = ta.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var s = e.type.defaultProps;
    for (u in t) Kd.call(t, u) && !Zd.hasOwnProperty(u) && (r[u] = t[u] === void 0 && s !== void 0 ? s[u] : t[u]);
  }
  var u = arguments.length - 2;
  if (u === 1) r.children = n;
  else if (1 < u) {
    s = Array(u);
    for (var a = 0; a < u; a++) s[a] = arguments[a + 2];
    r.children = s;
  }
  return { $$typeof: Fo, type: e.type, key: o, ref: i, props: r, _owner: l };
};
re.createContext = function(e) {
  return e = { $$typeof: hy, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: dy, _context: e }, e.Consumer = e;
};
re.createElement = qd;
re.createFactory = function(e) {
  var t = qd.bind(null, e);
  return t.type = e, t;
};
re.createRef = function() {
  return { current: null };
};
re.forwardRef = function(e) {
  return { $$typeof: py, render: e };
};
re.isValidElement = na;
re.lazy = function(e) {
  return { $$typeof: yy, _payload: { _status: -1, _result: e }, _init: _y };
};
re.memo = function(e, t) {
  return { $$typeof: my, type: e, compare: t === void 0 ? null : t };
};
re.startTransition = function(e) {
  var t = Ni.transition;
  Ni.transition = {};
  try {
    e();
  } finally {
    Ni.transition = t;
  }
};
re.unstable_act = Jd;
re.useCallback = function(e, t) {
  return De.current.useCallback(e, t);
};
re.useContext = function(e) {
  return De.current.useContext(e);
};
re.useDebugValue = function() {
};
re.useDeferredValue = function(e) {
  return De.current.useDeferredValue(e);
};
re.useEffect = function(e, t) {
  return De.current.useEffect(e, t);
};
re.useId = function() {
  return De.current.useId();
};
re.useImperativeHandle = function(e, t, n) {
  return De.current.useImperativeHandle(e, t, n);
};
re.useInsertionEffect = function(e, t) {
  return De.current.useInsertionEffect(e, t);
};
re.useLayoutEffect = function(e, t) {
  return De.current.useLayoutEffect(e, t);
};
re.useMemo = function(e, t) {
  return De.current.useMemo(e, t);
};
re.useReducer = function(e, t, n) {
  return De.current.useReducer(e, t, n);
};
re.useRef = function(e) {
  return De.current.useRef(e);
};
re.useState = function(e) {
  return De.current.useState(e);
};
re.useSyncExternalStore = function(e, t, n) {
  return De.current.useSyncExternalStore(e, t, n);
};
re.useTransition = function() {
  return De.current.useTransition();
};
re.version = "18.3.1";
Ud.exports = re;
var R = Ud.exports;
const Sy = /* @__PURE__ */ Bd(R);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ey = R, Cy = Symbol.for("react.element"), Ny = Symbol.for("react.fragment"), My = Object.prototype.hasOwnProperty, zy = Ey.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Py = { key: !0, ref: !0, __self: !0, __source: !0 };
function eh(e, t, n) {
  var r, o = {}, i = null, l = null;
  n !== void 0 && (i = "" + n), t.key !== void 0 && (i = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) My.call(t, r) && !Py.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: Cy, type: e, key: i, ref: l, props: o, _owner: zy.current };
}
El.Fragment = Ny;
El.jsx = eh;
El.jsxs = eh;
Wd.exports = El;
var b = Wd.exports, th = { exports: {} }, Ge = {}, nh = { exports: {} }, rh = {};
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
  function t(N, C) {
    var T = N.length;
    N.push(C);
    e: for (; 0 < T; ) {
      var D = T - 1 >>> 1, H = N[D];
      if (0 < o(H, C)) N[D] = C, N[T] = H, T = D;
      else break e;
    }
  }
  function n(N) {
    return N.length === 0 ? null : N[0];
  }
  function r(N) {
    if (N.length === 0) return null;
    var C = N[0], T = N.pop();
    if (T !== C) {
      N[0] = T;
      e: for (var D = 0, H = N.length, Y = H >>> 1; D < Y; ) {
        var B = 2 * (D + 1) - 1, Z = N[B], ee = B + 1, X = N[ee];
        if (0 > o(Z, T)) ee < H && 0 > o(X, Z) ? (N[D] = X, N[ee] = T, D = ee) : (N[D] = Z, N[B] = T, D = B);
        else if (ee < H && 0 > o(X, T)) N[D] = X, N[ee] = T, D = ee;
        else break e;
      }
    }
    return C;
  }
  function o(N, C) {
    var T = N.sortIndex - C.sortIndex;
    return T !== 0 ? T : N.id - C.id;
  }
  if (typeof performance == "object" && typeof performance.now == "function") {
    var i = performance;
    e.unstable_now = function() {
      return i.now();
    };
  } else {
    var l = Date, s = l.now();
    e.unstable_now = function() {
      return l.now() - s;
    };
  }
  var u = [], a = [], f = 1, d = null, c = 3, g = !1, y = !1, w = !1, x = typeof setTimeout == "function" ? setTimeout : null, h = typeof clearTimeout == "function" ? clearTimeout : null, m = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function p(N) {
    for (var C = n(a); C !== null; ) {
      if (C.callback === null) r(a);
      else if (C.startTime <= N) r(a), C.sortIndex = C.expirationTime, t(u, C);
      else break;
      C = n(a);
    }
  }
  function v(N) {
    if (w = !1, p(N), !y) if (n(u) !== null) y = !0, P(S);
    else {
      var C = n(a);
      C !== null && $(v, C.startTime - N);
    }
  }
  function S(N, C) {
    y = !1, w && (w = !1, h(M), M = -1), g = !0;
    var T = c;
    try {
      for (p(C), d = n(u); d !== null && (!(d.expirationTime > C) || N && !A()); ) {
        var D = d.callback;
        if (typeof D == "function") {
          d.callback = null, c = d.priorityLevel;
          var H = D(d.expirationTime <= C);
          C = e.unstable_now(), typeof H == "function" ? d.callback = H : d === n(u) && r(u), p(C);
        } else r(u);
        d = n(u);
      }
      if (d !== null) var Y = !0;
      else {
        var B = n(a);
        B !== null && $(v, B.startTime - C), Y = !1;
      }
      return Y;
    } finally {
      d = null, c = T, g = !1;
    }
  }
  var k = !1, E = null, M = -1, I = 5, L = -1;
  function A() {
    return !(e.unstable_now() - L < I);
  }
  function F() {
    if (E !== null) {
      var N = e.unstable_now();
      L = N;
      var C = !0;
      try {
        C = E(!0, N);
      } finally {
        C ? O() : (k = !1, E = null);
      }
    } else k = !1;
  }
  var O;
  if (typeof m == "function") O = function() {
    m(F);
  };
  else if (typeof MessageChannel < "u") {
    var _ = new MessageChannel(), z = _.port2;
    _.port1.onmessage = F, O = function() {
      z.postMessage(null);
    };
  } else O = function() {
    x(F, 0);
  };
  function P(N) {
    E = N, k || (k = !0, O());
  }
  function $(N, C) {
    M = x(function() {
      N(e.unstable_now());
    }, C);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(N) {
    N.callback = null;
  }, e.unstable_continueExecution = function() {
    y || g || (y = !0, P(S));
  }, e.unstable_forceFrameRate = function(N) {
    0 > N || 125 < N ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : I = 0 < N ? Math.floor(1e3 / N) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return c;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(u);
  }, e.unstable_next = function(N) {
    switch (c) {
      case 1:
      case 2:
      case 3:
        var C = 3;
        break;
      default:
        C = c;
    }
    var T = c;
    c = C;
    try {
      return N();
    } finally {
      c = T;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(N, C) {
    switch (N) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        N = 3;
    }
    var T = c;
    c = N;
    try {
      return C();
    } finally {
      c = T;
    }
  }, e.unstable_scheduleCallback = function(N, C, T) {
    var D = e.unstable_now();
    switch (typeof T == "object" && T !== null ? (T = T.delay, T = typeof T == "number" && 0 < T ? D + T : D) : T = D, N) {
      case 1:
        var H = -1;
        break;
      case 2:
        H = 250;
        break;
      case 5:
        H = 1073741823;
        break;
      case 4:
        H = 1e4;
        break;
      default:
        H = 5e3;
    }
    return H = T + H, N = { id: f++, callback: C, priorityLevel: N, startTime: T, expirationTime: H, sortIndex: -1 }, T > D ? (N.sortIndex = T, t(a, N), n(u) === null && N === n(a) && (w ? (h(M), M = -1) : w = !0, $(v, T - D))) : (N.sortIndex = H, t(u, N), y || g || (y = !0, P(S))), N;
  }, e.unstable_shouldYield = A, e.unstable_wrapCallback = function(N) {
    var C = c;
    return function() {
      var T = c;
      c = C;
      try {
        return N.apply(this, arguments);
      } finally {
        c = T;
      }
    };
  };
})(rh);
nh.exports = rh;
var Iy = nh.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ty = R, Xe = Iy;
function V(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var oh = /* @__PURE__ */ new Set(), go = {};
function Xn(e, t) {
  xr(e, t), xr(e + "Capture", t);
}
function xr(e, t) {
  for (go[e] = t, e = 0; e < t.length; e++) oh.add(t[e]);
}
var Ft = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Us = Object.prototype.hasOwnProperty, by = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, Mc = {}, zc = {};
function $y(e) {
  return Us.call(zc, e) ? !0 : Us.call(Mc, e) ? !1 : by.test(e) ? zc[e] = !0 : (Mc[e] = !0, !1);
}
function Ly(e, t, n, r) {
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
function Ay(e, t, n, r) {
  if (t === null || typeof t > "u" || Ly(e, t, n, r)) return !0;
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
function Re(e, t, n, r, o, i, l) {
  this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = o, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = i, this.removeEmptyString = l;
}
var Pe = {};
"children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
  Pe[e] = new Re(e, 0, !1, e, null, !1, !1);
});
[["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
  var t = e[0];
  Pe[t] = new Re(t, 1, !1, e[1], null, !1, !1);
});
["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
  Pe[e] = new Re(e, 2, !1, e.toLowerCase(), null, !1, !1);
});
["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
  Pe[e] = new Re(e, 2, !1, e, null, !1, !1);
});
"allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
  Pe[e] = new Re(e, 3, !1, e.toLowerCase(), null, !1, !1);
});
["checked", "multiple", "muted", "selected"].forEach(function(e) {
  Pe[e] = new Re(e, 3, !0, e, null, !1, !1);
});
["capture", "download"].forEach(function(e) {
  Pe[e] = new Re(e, 4, !1, e, null, !1, !1);
});
["cols", "rows", "size", "span"].forEach(function(e) {
  Pe[e] = new Re(e, 6, !1, e, null, !1, !1);
});
["rowSpan", "start"].forEach(function(e) {
  Pe[e] = new Re(e, 5, !1, e.toLowerCase(), null, !1, !1);
});
var ra = /[\-:]([a-z])/g;
function oa(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    ra,
    oa
  );
  Pe[t] = new Re(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(ra, oa);
  Pe[t] = new Re(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(ra, oa);
  Pe[t] = new Re(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Pe[e] = new Re(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Pe.xlinkHref = new Re("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Pe[e] = new Re(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function ia(e, t, n, r) {
  var o = Pe.hasOwnProperty(t) ? Pe[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (Ay(t, n, o, r) && (n = null), r || o === null ? $y(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Yt = Ty.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, ei = Symbol.for("react.element"), Zn = Symbol.for("react.portal"), qn = Symbol.for("react.fragment"), la = Symbol.for("react.strict_mode"), Ys = Symbol.for("react.profiler"), ih = Symbol.for("react.provider"), lh = Symbol.for("react.context"), sa = Symbol.for("react.forward_ref"), Xs = Symbol.for("react.suspense"), Qs = Symbol.for("react.suspense_list"), ua = Symbol.for("react.memo"), Kt = Symbol.for("react.lazy"), sh = Symbol.for("react.offscreen"), Pc = Symbol.iterator;
function Fr(e) {
  return e === null || typeof e != "object" ? null : (e = Pc && e[Pc] || e["@@iterator"], typeof e == "function" ? e : null);
}
var me = Object.assign, is;
function Zr(e) {
  if (is === void 0) try {
    throw Error();
  } catch (n) {
    var t = n.stack.trim().match(/\n( *(at )?)/);
    is = t && t[1] || "";
  }
  return `
` + is + e;
}
var ls = !1;
function ss(e, t) {
  if (!e || ls) return "";
  ls = !0;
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
      for (var o = a.stack.split(`
`), i = r.stack.split(`
`), l = o.length - 1, s = i.length - 1; 1 <= l && 0 <= s && o[l] !== i[s]; ) s--;
      for (; 1 <= l && 0 <= s; l--, s--) if (o[l] !== i[s]) {
        if (l !== 1 || s !== 1)
          do
            if (l--, s--, 0 > s || o[l] !== i[s]) {
              var u = `
` + o[l].replace(" at new ", " at ");
              return e.displayName && u.includes("<anonymous>") && (u = u.replace("<anonymous>", e.displayName)), u;
            }
          while (1 <= l && 0 <= s);
        break;
      }
    }
  } finally {
    ls = !1, Error.prepareStackTrace = n;
  }
  return (e = e ? e.displayName || e.name : "") ? Zr(e) : "";
}
function Dy(e) {
  switch (e.tag) {
    case 5:
      return Zr(e.type);
    case 16:
      return Zr("Lazy");
    case 13:
      return Zr("Suspense");
    case 19:
      return Zr("SuspenseList");
    case 0:
    case 2:
    case 15:
      return e = ss(e.type, !1), e;
    case 11:
      return e = ss(e.type.render, !1), e;
    case 1:
      return e = ss(e.type, !0), e;
    default:
      return "";
  }
}
function Gs(e) {
  if (e == null) return null;
  if (typeof e == "function") return e.displayName || e.name || null;
  if (typeof e == "string") return e;
  switch (e) {
    case qn:
      return "Fragment";
    case Zn:
      return "Portal";
    case Ys:
      return "Profiler";
    case la:
      return "StrictMode";
    case Xs:
      return "Suspense";
    case Qs:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case lh:
      return (e.displayName || "Context") + ".Consumer";
    case ih:
      return (e._context.displayName || "Context") + ".Provider";
    case sa:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case ua:
      return t = e.displayName || null, t !== null ? t : Gs(e.type) || "Memo";
    case Kt:
      t = e._payload, e = e._init;
      try {
        return Gs(e(t));
      } catch {
      }
  }
  return null;
}
function Ry(e) {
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
      return Gs(t);
    case 8:
      return t === la ? "StrictMode" : "Mode";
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
function pn(e) {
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
function uh(e) {
  var t = e.type;
  return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
}
function Oy(e) {
  var t = uh(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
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
function ti(e) {
  e._valueTracker || (e._valueTracker = Oy(e));
}
function ah(e) {
  if (!e) return !1;
  var t = e._valueTracker;
  if (!t) return !0;
  var n = t.getValue(), r = "";
  return e && (r = uh(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
}
function Vi(e) {
  if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
  try {
    return e.activeElement || e.body;
  } catch {
    return e.body;
  }
}
function Ks(e, t) {
  var n = t.checked;
  return me({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
}
function Ic(e, t) {
  var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
  n = pn(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
}
function ch(e, t) {
  t = t.checked, t != null && ia(e, "checked", t, !1);
}
function Zs(e, t) {
  ch(e, t);
  var n = pn(t.value), r = t.type;
  if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
  else if (r === "submit" || r === "reset") {
    e.removeAttribute("value");
    return;
  }
  t.hasOwnProperty("value") ? qs(e, t.type, n) : t.hasOwnProperty("defaultValue") && qs(e, t.type, pn(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
}
function Tc(e, t, n) {
  if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
    var r = t.type;
    if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
    t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
  }
  n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
}
function qs(e, t, n) {
  (t !== "number" || Vi(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
}
var qr = Array.isArray;
function cr(e, t, n, r) {
  if (e = e.options, t) {
    t = {};
    for (var o = 0; o < n.length; o++) t["$" + n[o]] = !0;
    for (n = 0; n < e.length; n++) o = t.hasOwnProperty("$" + e[n].value), e[n].selected !== o && (e[n].selected = o), o && r && (e[n].defaultSelected = !0);
  } else {
    for (n = "" + pn(n), t = null, o = 0; o < e.length; o++) {
      if (e[o].value === n) {
        e[o].selected = !0, r && (e[o].defaultSelected = !0);
        return;
      }
      t !== null || e[o].disabled || (t = e[o]);
    }
    t !== null && (t.selected = !0);
  }
}
function Js(e, t) {
  if (t.dangerouslySetInnerHTML != null) throw Error(V(91));
  return me({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
}
function bc(e, t) {
  var n = t.value;
  if (n == null) {
    if (n = t.children, t = t.defaultValue, n != null) {
      if (t != null) throw Error(V(92));
      if (qr(n)) {
        if (1 < n.length) throw Error(V(93));
        n = n[0];
      }
      t = n;
    }
    t == null && (t = ""), n = t;
  }
  e._wrapperState = { initialValue: pn(n) };
}
function fh(e, t) {
  var n = pn(t.value), r = pn(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function $c(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function dh(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function eu(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? dh(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var ni, hh = function(e) {
  return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, o) {
    MSApp.execUnsafeLocalFunction(function() {
      return e(t, n, r, o);
    });
  } : e;
}(function(e, t) {
  if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
  else {
    for (ni = ni || document.createElement("div"), ni.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = ni.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
    for (; t.firstChild; ) e.appendChild(t.firstChild);
  }
});
function mo(e, t) {
  if (t) {
    var n = e.firstChild;
    if (n && n === e.lastChild && n.nodeType === 3) {
      n.nodeValue = t;
      return;
    }
  }
  e.textContent = t;
}
var ro = {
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
}, jy = ["Webkit", "ms", "Moz", "O"];
Object.keys(ro).forEach(function(e) {
  jy.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), ro[t] = ro[e];
  });
});
function ph(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || ro.hasOwnProperty(e) && ro[e] ? ("" + t).trim() : t + "px";
}
function gh(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = ph(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var Hy = me({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function tu(e, t) {
  if (t) {
    if (Hy[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(V(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(V(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(V(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(V(62));
  }
}
function nu(e, t) {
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
var ru = null;
function aa(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var ou = null, fr = null, dr = null;
function Lc(e) {
  if (e = Wo(e)) {
    if (typeof ou != "function") throw Error(V(280));
    var t = e.stateNode;
    t && (t = Pl(t), ou(e.stateNode, e.type, t));
  }
}
function mh(e) {
  fr ? dr ? dr.push(e) : dr = [e] : fr = e;
}
function yh() {
  if (fr) {
    var e = fr, t = dr;
    if (dr = fr = null, Lc(e), t) for (e = 0; e < t.length; e++) Lc(t[e]);
  }
}
function vh(e, t) {
  return e(t);
}
function wh() {
}
var us = !1;
function xh(e, t, n) {
  if (us) return e(t, n);
  us = !0;
  try {
    return vh(e, t, n);
  } finally {
    us = !1, (fr !== null || dr !== null) && (wh(), yh());
  }
}
function yo(e, t) {
  var n = e.stateNode;
  if (n === null) return null;
  var r = Pl(n);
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
  if (n && typeof n != "function") throw Error(V(231, t, typeof n));
  return n;
}
var iu = !1;
if (Ft) try {
  var Vr = {};
  Object.defineProperty(Vr, "passive", { get: function() {
    iu = !0;
  } }), window.addEventListener("test", Vr, Vr), window.removeEventListener("test", Vr, Vr);
} catch {
  iu = !1;
}
function Fy(e, t, n, r, o, i, l, s, u) {
  var a = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, a);
  } catch (f) {
    this.onError(f);
  }
}
var oo = !1, Bi = null, Wi = !1, lu = null, Vy = { onError: function(e) {
  oo = !0, Bi = e;
} };
function By(e, t, n, r, o, i, l, s, u) {
  oo = !1, Bi = null, Fy.apply(Vy, arguments);
}
function Wy(e, t, n, r, o, i, l, s, u) {
  if (By.apply(this, arguments), oo) {
    if (oo) {
      var a = Bi;
      oo = !1, Bi = null;
    } else throw Error(V(198));
    Wi || (Wi = !0, lu = a);
  }
}
function Qn(e) {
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
function _h(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function Ac(e) {
  if (Qn(e) !== e) throw Error(V(188));
}
function Uy(e) {
  var t = e.alternate;
  if (!t) {
    if (t = Qn(e), t === null) throw Error(V(188));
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
        if (i === n) return Ac(o), e;
        if (i === r) return Ac(o), t;
        i = i.sibling;
      }
      throw Error(V(188));
    }
    if (n.return !== r.return) n = o, r = i;
    else {
      for (var l = !1, s = o.child; s; ) {
        if (s === n) {
          l = !0, n = o, r = i;
          break;
        }
        if (s === r) {
          l = !0, r = o, n = i;
          break;
        }
        s = s.sibling;
      }
      if (!l) {
        for (s = i.child; s; ) {
          if (s === n) {
            l = !0, n = i, r = o;
            break;
          }
          if (s === r) {
            l = !0, r = i, n = o;
            break;
          }
          s = s.sibling;
        }
        if (!l) throw Error(V(189));
      }
    }
    if (n.alternate !== r) throw Error(V(190));
  }
  if (n.tag !== 3) throw Error(V(188));
  return n.stateNode.current === n ? e : t;
}
function kh(e) {
  return e = Uy(e), e !== null ? Sh(e) : null;
}
function Sh(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Sh(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Eh = Xe.unstable_scheduleCallback, Dc = Xe.unstable_cancelCallback, Yy = Xe.unstable_shouldYield, Xy = Xe.unstable_requestPaint, we = Xe.unstable_now, Qy = Xe.unstable_getCurrentPriorityLevel, ca = Xe.unstable_ImmediatePriority, Ch = Xe.unstable_UserBlockingPriority, Ui = Xe.unstable_NormalPriority, Gy = Xe.unstable_LowPriority, Nh = Xe.unstable_IdlePriority, Cl = null, Ct = null;
function Ky(e) {
  if (Ct && typeof Ct.onCommitFiberRoot == "function") try {
    Ct.onCommitFiberRoot(Cl, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var ht = Math.clz32 ? Math.clz32 : Jy, Zy = Math.log, qy = Math.LN2;
function Jy(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (Zy(e) / qy | 0) | 0;
}
var ri = 64, oi = 4194304;
function Jr(e) {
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
function Yi(e, t) {
  var n = e.pendingLanes;
  if (n === 0) return 0;
  var r = 0, o = e.suspendedLanes, i = e.pingedLanes, l = n & 268435455;
  if (l !== 0) {
    var s = l & ~o;
    s !== 0 ? r = Jr(s) : (i &= l, i !== 0 && (r = Jr(i)));
  } else l = n & ~o, l !== 0 ? r = Jr(l) : i !== 0 && (r = Jr(i));
  if (r === 0) return 0;
  if (t !== 0 && t !== r && !(t & o) && (o = r & -r, i = t & -t, o >= i || o === 16 && (i & 4194240) !== 0)) return t;
  if (r & 4 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - ht(t), o = 1 << n, r |= e[n], t &= ~o;
  return r;
}
function ev(e, t) {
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
function tv(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, i = e.pendingLanes; 0 < i; ) {
    var l = 31 - ht(i), s = 1 << l, u = o[l];
    u === -1 ? (!(s & n) || s & r) && (o[l] = ev(s, t)) : u <= t && (e.expiredLanes |= s), i &= ~s;
  }
}
function su(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function Mh() {
  var e = ri;
  return ri <<= 1, !(ri & 4194240) && (ri = 64), e;
}
function as(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function Vo(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - ht(t), e[t] = n;
}
function nv(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - ht(n), i = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~i;
  }
}
function fa(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - ht(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var se = 0;
function zh(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var Ph, da, Ih, Th, bh, uu = !1, ii = [], on = null, ln = null, sn = null, vo = /* @__PURE__ */ new Map(), wo = /* @__PURE__ */ new Map(), Jt = [], rv = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function Rc(e, t) {
  switch (e) {
    case "focusin":
    case "focusout":
      on = null;
      break;
    case "dragenter":
    case "dragleave":
      ln = null;
      break;
    case "mouseover":
    case "mouseout":
      sn = null;
      break;
    case "pointerover":
    case "pointerout":
      vo.delete(t.pointerId);
      break;
    case "gotpointercapture":
    case "lostpointercapture":
      wo.delete(t.pointerId);
  }
}
function Br(e, t, n, r, o, i) {
  return e === null || e.nativeEvent !== i ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: i, targetContainers: [o] }, t !== null && (t = Wo(t), t !== null && da(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function ov(e, t, n, r, o) {
  switch (t) {
    case "focusin":
      return on = Br(on, e, t, n, r, o), !0;
    case "dragenter":
      return ln = Br(ln, e, t, n, r, o), !0;
    case "mouseover":
      return sn = Br(sn, e, t, n, r, o), !0;
    case "pointerover":
      var i = o.pointerId;
      return vo.set(i, Br(vo.get(i) || null, e, t, n, r, o)), !0;
    case "gotpointercapture":
      return i = o.pointerId, wo.set(i, Br(wo.get(i) || null, e, t, n, r, o)), !0;
  }
  return !1;
}
function $h(e) {
  var t = Mn(e.target);
  if (t !== null) {
    var n = Qn(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = _h(n), t !== null) {
          e.blockedOn = t, bh(e.priority, function() {
            Ih(n);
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
function Mi(e) {
  if (e.blockedOn !== null) return !1;
  for (var t = e.targetContainers; 0 < t.length; ) {
    var n = au(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      ru = r, n.target.dispatchEvent(r), ru = null;
    } else return t = Wo(n), t !== null && da(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function Oc(e, t, n) {
  Mi(e) && n.delete(t);
}
function iv() {
  uu = !1, on !== null && Mi(on) && (on = null), ln !== null && Mi(ln) && (ln = null), sn !== null && Mi(sn) && (sn = null), vo.forEach(Oc), wo.forEach(Oc);
}
function Wr(e, t) {
  e.blockedOn === t && (e.blockedOn = null, uu || (uu = !0, Xe.unstable_scheduleCallback(Xe.unstable_NormalPriority, iv)));
}
function xo(e) {
  function t(o) {
    return Wr(o, e);
  }
  if (0 < ii.length) {
    Wr(ii[0], e);
    for (var n = 1; n < ii.length; n++) {
      var r = ii[n];
      r.blockedOn === e && (r.blockedOn = null);
    }
  }
  for (on !== null && Wr(on, e), ln !== null && Wr(ln, e), sn !== null && Wr(sn, e), vo.forEach(t), wo.forEach(t), n = 0; n < Jt.length; n++) r = Jt[n], r.blockedOn === e && (r.blockedOn = null);
  for (; 0 < Jt.length && (n = Jt[0], n.blockedOn === null); ) $h(n), n.blockedOn === null && Jt.shift();
}
var hr = Yt.ReactCurrentBatchConfig, Xi = !0;
function lv(e, t, n, r) {
  var o = se, i = hr.transition;
  hr.transition = null;
  try {
    se = 1, ha(e, t, n, r);
  } finally {
    se = o, hr.transition = i;
  }
}
function sv(e, t, n, r) {
  var o = se, i = hr.transition;
  hr.transition = null;
  try {
    se = 4, ha(e, t, n, r);
  } finally {
    se = o, hr.transition = i;
  }
}
function ha(e, t, n, r) {
  if (Xi) {
    var o = au(e, t, n, r);
    if (o === null) ws(e, t, r, Qi, n), Rc(e, r);
    else if (ov(o, e, t, n, r)) r.stopPropagation();
    else if (Rc(e, r), t & 4 && -1 < rv.indexOf(e)) {
      for (; o !== null; ) {
        var i = Wo(o);
        if (i !== null && Ph(i), i = au(e, t, n, r), i === null && ws(e, t, r, Qi, n), i === o) break;
        o = i;
      }
      o !== null && r.stopPropagation();
    } else ws(e, t, r, null, n);
  }
}
var Qi = null;
function au(e, t, n, r) {
  if (Qi = null, e = aa(r), e = Mn(e), e !== null) if (t = Qn(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = _h(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Qi = e, null;
}
function Lh(e) {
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
      switch (Qy()) {
        case ca:
          return 1;
        case Ch:
          return 4;
        case Ui:
        case Gy:
          return 16;
        case Nh:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var nn = null, pa = null, zi = null;
function Ah() {
  if (zi) return zi;
  var e, t = pa, n = t.length, r, o = "value" in nn ? nn.value : nn.textContent, i = o.length;
  for (e = 0; e < n && t[e] === o[e]; e++) ;
  var l = n - e;
  for (r = 1; r <= l && t[n - r] === o[i - r]; r++) ;
  return zi = o.slice(e, 1 < r ? 1 - r : void 0);
}
function Pi(e) {
  var t = e.keyCode;
  return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
}
function li() {
  return !0;
}
function jc() {
  return !1;
}
function Ke(e) {
  function t(n, r, o, i, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = i, this.target = l, this.currentTarget = null;
    for (var s in e) e.hasOwnProperty(s) && (n = e[s], this[s] = n ? n(i) : i[s]);
    return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? li : jc, this.isPropagationStopped = jc, this;
  }
  return me(t.prototype, { preventDefault: function() {
    this.defaultPrevented = !0;
    var n = this.nativeEvent;
    n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = li);
  }, stopPropagation: function() {
    var n = this.nativeEvent;
    n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = li);
  }, persist: function() {
  }, isPersistent: li }), t;
}
var Rr = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
  return e.timeStamp || Date.now();
}, defaultPrevented: 0, isTrusted: 0 }, ga = Ke(Rr), Bo = me({}, Rr, { view: 0, detail: 0 }), uv = Ke(Bo), cs, fs, Ur, Nl = me({}, Bo, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: ma, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== Ur && (Ur && e.type === "mousemove" ? (cs = e.screenX - Ur.screenX, fs = e.screenY - Ur.screenY) : fs = cs = 0, Ur = e), cs);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : fs;
} }), Hc = Ke(Nl), av = me({}, Nl, { dataTransfer: 0 }), cv = Ke(av), fv = me({}, Bo, { relatedTarget: 0 }), ds = Ke(fv), dv = me({}, Rr, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), hv = Ke(dv), pv = me({}, Rr, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), gv = Ke(pv), mv = me({}, Rr, { data: 0 }), Fc = Ke(mv), yv = {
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
}, vv = {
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
}, wv = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function xv(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = wv[e]) ? !!t[e] : !1;
}
function ma() {
  return xv;
}
var _v = me({}, Bo, { key: function(e) {
  if (e.key) {
    var t = yv[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = Pi(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? vv[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: ma, charCode: function(e) {
  return e.type === "keypress" ? Pi(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? Pi(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), kv = Ke(_v), Sv = me({}, Nl, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Vc = Ke(Sv), Ev = me({}, Bo, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: ma }), Cv = Ke(Ev), Nv = me({}, Rr, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Mv = Ke(Nv), zv = me({}, Nl, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), Pv = Ke(zv), Iv = [9, 13, 27, 32], ya = Ft && "CompositionEvent" in window, io = null;
Ft && "documentMode" in document && (io = document.documentMode);
var Tv = Ft && "TextEvent" in window && !io, Dh = Ft && (!ya || io && 8 < io && 11 >= io), Bc = " ", Wc = !1;
function Rh(e, t) {
  switch (e) {
    case "keyup":
      return Iv.indexOf(t.keyCode) !== -1;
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
function Oh(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var Jn = !1;
function bv(e, t) {
  switch (e) {
    case "compositionend":
      return Oh(t);
    case "keypress":
      return t.which !== 32 ? null : (Wc = !0, Bc);
    case "textInput":
      return e = t.data, e === Bc && Wc ? null : e;
    default:
      return null;
  }
}
function $v(e, t) {
  if (Jn) return e === "compositionend" || !ya && Rh(e, t) ? (e = Ah(), zi = pa = nn = null, Jn = !1, e) : null;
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
      return Dh && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var Lv = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Uc(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!Lv[e.type] : t === "textarea";
}
function jh(e, t, n, r) {
  mh(r), t = Gi(t, "onChange"), 0 < t.length && (n = new ga("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var lo = null, _o = null;
function Av(e) {
  Kh(e, 0);
}
function Ml(e) {
  var t = nr(e);
  if (ah(t)) return e;
}
function Dv(e, t) {
  if (e === "change") return t;
}
var Hh = !1;
if (Ft) {
  var hs;
  if (Ft) {
    var ps = "oninput" in document;
    if (!ps) {
      var Yc = document.createElement("div");
      Yc.setAttribute("oninput", "return;"), ps = typeof Yc.oninput == "function";
    }
    hs = ps;
  } else hs = !1;
  Hh = hs && (!document.documentMode || 9 < document.documentMode);
}
function Xc() {
  lo && (lo.detachEvent("onpropertychange", Fh), _o = lo = null);
}
function Fh(e) {
  if (e.propertyName === "value" && Ml(_o)) {
    var t = [];
    jh(t, _o, e, aa(e)), xh(Av, t);
  }
}
function Rv(e, t, n) {
  e === "focusin" ? (Xc(), lo = t, _o = n, lo.attachEvent("onpropertychange", Fh)) : e === "focusout" && Xc();
}
function Ov(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ml(_o);
}
function jv(e, t) {
  if (e === "click") return Ml(t);
}
function Hv(e, t) {
  if (e === "input" || e === "change") return Ml(t);
}
function Fv(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var gt = typeof Object.is == "function" ? Object.is : Fv;
function ko(e, t) {
  if (gt(e, t)) return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
  var n = Object.keys(e), r = Object.keys(t);
  if (n.length !== r.length) return !1;
  for (r = 0; r < n.length; r++) {
    var o = n[r];
    if (!Us.call(t, o) || !gt(e[o], t[o])) return !1;
  }
  return !0;
}
function Qc(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Gc(e, t) {
  var n = Qc(e);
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
    n = Qc(n);
  }
}
function Vh(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Vh(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Bh() {
  for (var e = window, t = Vi(); t instanceof e.HTMLIFrameElement; ) {
    try {
      var n = typeof t.contentWindow.location.href == "string";
    } catch {
      n = !1;
    }
    if (n) e = t.contentWindow;
    else break;
    t = Vi(e.document);
  }
  return t;
}
function va(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function Vv(e) {
  var t = Bh(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Vh(n.ownerDocument.documentElement, n)) {
    if (r !== null && va(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var o = n.textContent.length, i = Math.min(r.start, o);
        r = r.end === void 0 ? i : Math.min(r.end, o), !e.extend && i > r && (o = r, r = i, i = o), o = Gc(n, i);
        var l = Gc(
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
var Bv = Ft && "documentMode" in document && 11 >= document.documentMode, er = null, cu = null, so = null, fu = !1;
function Kc(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  fu || er == null || er !== Vi(r) || (r = er, "selectionStart" in r && va(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), so && ko(so, r) || (so = r, r = Gi(cu, "onSelect"), 0 < r.length && (t = new ga("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = er)));
}
function si(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var tr = { animationend: si("Animation", "AnimationEnd"), animationiteration: si("Animation", "AnimationIteration"), animationstart: si("Animation", "AnimationStart"), transitionend: si("Transition", "TransitionEnd") }, gs = {}, Wh = {};
Ft && (Wh = document.createElement("div").style, "AnimationEvent" in window || (delete tr.animationend.animation, delete tr.animationiteration.animation, delete tr.animationstart.animation), "TransitionEvent" in window || delete tr.transitionend.transition);
function zl(e) {
  if (gs[e]) return gs[e];
  if (!tr[e]) return e;
  var t = tr[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Wh) return gs[e] = t[n];
  return e;
}
var Uh = zl("animationend"), Yh = zl("animationiteration"), Xh = zl("animationstart"), Qh = zl("transitionend"), Gh = /* @__PURE__ */ new Map(), Zc = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function yn(e, t) {
  Gh.set(e, t), Xn(t, [e]);
}
for (var ms = 0; ms < Zc.length; ms++) {
  var ys = Zc[ms], Wv = ys.toLowerCase(), Uv = ys[0].toUpperCase() + ys.slice(1);
  yn(Wv, "on" + Uv);
}
yn(Uh, "onAnimationEnd");
yn(Yh, "onAnimationIteration");
yn(Xh, "onAnimationStart");
yn("dblclick", "onDoubleClick");
yn("focusin", "onFocus");
yn("focusout", "onBlur");
yn(Qh, "onTransitionEnd");
xr("onMouseEnter", ["mouseout", "mouseover"]);
xr("onMouseLeave", ["mouseout", "mouseover"]);
xr("onPointerEnter", ["pointerout", "pointerover"]);
xr("onPointerLeave", ["pointerout", "pointerover"]);
Xn("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" "));
Xn("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" "));
Xn("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]);
Xn("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" "));
Xn("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" "));
Xn("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
var eo = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), Yv = new Set("cancel close invalid load scroll toggle".split(" ").concat(eo));
function qc(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, Wy(r, t, void 0, e), e.currentTarget = null;
}
function Kh(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var i = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var s = r[l], u = s.instance, a = s.currentTarget;
        if (s = s.listener, u !== i && o.isPropagationStopped()) break e;
        qc(o, s, a), i = u;
      }
      else for (l = 0; l < r.length; l++) {
        if (s = r[l], u = s.instance, a = s.currentTarget, s = s.listener, u !== i && o.isPropagationStopped()) break e;
        qc(o, s, a), i = u;
      }
    }
  }
  if (Wi) throw e = lu, Wi = !1, lu = null, e;
}
function ce(e, t) {
  var n = t[mu];
  n === void 0 && (n = t[mu] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (Zh(t, e, 2, !1), n.add(r));
}
function vs(e, t, n) {
  var r = 0;
  t && (r |= 4), Zh(n, e, r, t);
}
var ui = "_reactListening" + Math.random().toString(36).slice(2);
function So(e) {
  if (!e[ui]) {
    e[ui] = !0, oh.forEach(function(n) {
      n !== "selectionchange" && (Yv.has(n) || vs(n, !1, e), vs(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[ui] || (t[ui] = !0, vs("selectionchange", !1, t));
  }
}
function Zh(e, t, n, r) {
  switch (Lh(t)) {
    case 1:
      var o = lv;
      break;
    case 4:
      o = sv;
      break;
    default:
      o = ha;
  }
  n = o.bind(null, t, n, e), o = void 0, !iu || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
}
function ws(e, t, n, r, o) {
  var i = r;
  if (!(t & 1) && !(t & 2) && r !== null) e: for (; ; ) {
    if (r === null) return;
    var l = r.tag;
    if (l === 3 || l === 4) {
      var s = r.stateNode.containerInfo;
      if (s === o || s.nodeType === 8 && s.parentNode === o) break;
      if (l === 4) for (l = r.return; l !== null; ) {
        var u = l.tag;
        if ((u === 3 || u === 4) && (u = l.stateNode.containerInfo, u === o || u.nodeType === 8 && u.parentNode === o)) return;
        l = l.return;
      }
      for (; s !== null; ) {
        if (l = Mn(s), l === null) return;
        if (u = l.tag, u === 5 || u === 6) {
          r = i = l;
          continue e;
        }
        s = s.parentNode;
      }
    }
    r = r.return;
  }
  xh(function() {
    var a = i, f = aa(n), d = [];
    e: {
      var c = Gh.get(e);
      if (c !== void 0) {
        var g = ga, y = e;
        switch (e) {
          case "keypress":
            if (Pi(n) === 0) break e;
          case "keydown":
          case "keyup":
            g = kv;
            break;
          case "focusin":
            y = "focus", g = ds;
            break;
          case "focusout":
            y = "blur", g = ds;
            break;
          case "beforeblur":
          case "afterblur":
            g = ds;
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
            g = Hc;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            g = cv;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            g = Cv;
            break;
          case Uh:
          case Yh:
          case Xh:
            g = hv;
            break;
          case Qh:
            g = Mv;
            break;
          case "scroll":
            g = uv;
            break;
          case "wheel":
            g = Pv;
            break;
          case "copy":
          case "cut":
          case "paste":
            g = gv;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            g = Vc;
        }
        var w = (t & 4) !== 0, x = !w && e === "scroll", h = w ? c !== null ? c + "Capture" : null : c;
        w = [];
        for (var m = a, p; m !== null; ) {
          p = m;
          var v = p.stateNode;
          if (p.tag === 5 && v !== null && (p = v, h !== null && (v = yo(m, h), v != null && w.push(Eo(m, v, p)))), x) break;
          m = m.return;
        }
        0 < w.length && (c = new g(c, y, null, n, f), d.push({ event: c, listeners: w }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (c = e === "mouseover" || e === "pointerover", g = e === "mouseout" || e === "pointerout", c && n !== ru && (y = n.relatedTarget || n.fromElement) && (Mn(y) || y[Vt])) break e;
        if ((g || c) && (c = f.window === f ? f : (c = f.ownerDocument) ? c.defaultView || c.parentWindow : window, g ? (y = n.relatedTarget || n.toElement, g = a, y = y ? Mn(y) : null, y !== null && (x = Qn(y), y !== x || y.tag !== 5 && y.tag !== 6) && (y = null)) : (g = null, y = a), g !== y)) {
          if (w = Hc, v = "onMouseLeave", h = "onMouseEnter", m = "mouse", (e === "pointerout" || e === "pointerover") && (w = Vc, v = "onPointerLeave", h = "onPointerEnter", m = "pointer"), x = g == null ? c : nr(g), p = y == null ? c : nr(y), c = new w(v, m + "leave", g, n, f), c.target = x, c.relatedTarget = p, v = null, Mn(f) === a && (w = new w(h, m + "enter", y, n, f), w.target = p, w.relatedTarget = x, v = w), x = v, g && y) t: {
            for (w = g, h = y, m = 0, p = w; p; p = Gn(p)) m++;
            for (p = 0, v = h; v; v = Gn(v)) p++;
            for (; 0 < m - p; ) w = Gn(w), m--;
            for (; 0 < p - m; ) h = Gn(h), p--;
            for (; m--; ) {
              if (w === h || h !== null && w === h.alternate) break t;
              w = Gn(w), h = Gn(h);
            }
            w = null;
          }
          else w = null;
          g !== null && Jc(d, c, g, w, !1), y !== null && x !== null && Jc(d, x, y, w, !0);
        }
      }
      e: {
        if (c = a ? nr(a) : window, g = c.nodeName && c.nodeName.toLowerCase(), g === "select" || g === "input" && c.type === "file") var S = Dv;
        else if (Uc(c)) if (Hh) S = Hv;
        else {
          S = Ov;
          var k = Rv;
        }
        else (g = c.nodeName) && g.toLowerCase() === "input" && (c.type === "checkbox" || c.type === "radio") && (S = jv);
        if (S && (S = S(e, a))) {
          jh(d, S, n, f);
          break e;
        }
        k && k(e, c, a), e === "focusout" && (k = c._wrapperState) && k.controlled && c.type === "number" && qs(c, "number", c.value);
      }
      switch (k = a ? nr(a) : window, e) {
        case "focusin":
          (Uc(k) || k.contentEditable === "true") && (er = k, cu = a, so = null);
          break;
        case "focusout":
          so = cu = er = null;
          break;
        case "mousedown":
          fu = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          fu = !1, Kc(d, n, f);
          break;
        case "selectionchange":
          if (Bv) break;
        case "keydown":
        case "keyup":
          Kc(d, n, f);
      }
      var E;
      if (ya) e: {
        switch (e) {
          case "compositionstart":
            var M = "onCompositionStart";
            break e;
          case "compositionend":
            M = "onCompositionEnd";
            break e;
          case "compositionupdate":
            M = "onCompositionUpdate";
            break e;
        }
        M = void 0;
      }
      else Jn ? Rh(e, n) && (M = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (M = "onCompositionStart");
      M && (Dh && n.locale !== "ko" && (Jn || M !== "onCompositionStart" ? M === "onCompositionEnd" && Jn && (E = Ah()) : (nn = f, pa = "value" in nn ? nn.value : nn.textContent, Jn = !0)), k = Gi(a, M), 0 < k.length && (M = new Fc(M, e, null, n, f), d.push({ event: M, listeners: k }), E ? M.data = E : (E = Oh(n), E !== null && (M.data = E)))), (E = Tv ? bv(e, n) : $v(e, n)) && (a = Gi(a, "onBeforeInput"), 0 < a.length && (f = new Fc("onBeforeInput", "beforeinput", null, n, f), d.push({ event: f, listeners: a }), f.data = E));
    }
    Kh(d, t);
  });
}
function Eo(e, t, n) {
  return { instance: e, listener: t, currentTarget: n };
}
function Gi(e, t) {
  for (var n = t + "Capture", r = []; e !== null; ) {
    var o = e, i = o.stateNode;
    o.tag === 5 && i !== null && (o = i, i = yo(e, n), i != null && r.unshift(Eo(e, i, o)), i = yo(e, t), i != null && r.push(Eo(e, i, o))), e = e.return;
  }
  return r;
}
function Gn(e) {
  if (e === null) return null;
  do
    e = e.return;
  while (e && e.tag !== 5);
  return e || null;
}
function Jc(e, t, n, r, o) {
  for (var i = t._reactName, l = []; n !== null && n !== r; ) {
    var s = n, u = s.alternate, a = s.stateNode;
    if (u !== null && u === r) break;
    s.tag === 5 && a !== null && (s = a, o ? (u = yo(n, i), u != null && l.unshift(Eo(n, u, s))) : o || (u = yo(n, i), u != null && l.push(Eo(n, u, s)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var Xv = /\r\n?/g, Qv = /\u0000|\uFFFD/g;
function ef(e) {
  return (typeof e == "string" ? e : "" + e).replace(Xv, `
`).replace(Qv, "");
}
function ai(e, t, n) {
  if (t = ef(t), ef(e) !== t && n) throw Error(V(425));
}
function Ki() {
}
var du = null, hu = null;
function pu(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var gu = typeof setTimeout == "function" ? setTimeout : void 0, Gv = typeof clearTimeout == "function" ? clearTimeout : void 0, tf = typeof Promise == "function" ? Promise : void 0, Kv = typeof queueMicrotask == "function" ? queueMicrotask : typeof tf < "u" ? function(e) {
  return tf.resolve(null).then(e).catch(Zv);
} : gu;
function Zv(e) {
  setTimeout(function() {
    throw e;
  });
}
function xs(e, t) {
  var n = t, r = 0;
  do {
    var o = n.nextSibling;
    if (e.removeChild(n), o && o.nodeType === 8) if (n = o.data, n === "/$") {
      if (r === 0) {
        e.removeChild(o), xo(t);
        return;
      }
      r--;
    } else n !== "$" && n !== "$?" && n !== "$!" || r++;
    n = o;
  } while (n);
  xo(t);
}
function un(e) {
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
function nf(e) {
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
var Or = Math.random().toString(36).slice(2), Et = "__reactFiber$" + Or, Co = "__reactProps$" + Or, Vt = "__reactContainer$" + Or, mu = "__reactEvents$" + Or, qv = "__reactListeners$" + Or, Jv = "__reactHandles$" + Or;
function Mn(e) {
  var t = e[Et];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[Vt] || n[Et]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = nf(e); e !== null; ) {
        if (n = e[Et]) return n;
        e = nf(e);
      }
      return t;
    }
    e = n, n = e.parentNode;
  }
  return null;
}
function Wo(e) {
  return e = e[Et] || e[Vt], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
}
function nr(e) {
  if (e.tag === 5 || e.tag === 6) return e.stateNode;
  throw Error(V(33));
}
function Pl(e) {
  return e[Co] || null;
}
var yu = [], rr = -1;
function vn(e) {
  return { current: e };
}
function fe(e) {
  0 > rr || (e.current = yu[rr], yu[rr] = null, rr--);
}
function ae(e, t) {
  rr++, yu[rr] = e.current, e.current = t;
}
var gn = {}, $e = vn(gn), He = vn(!1), Dn = gn;
function _r(e, t) {
  var n = e.type.contextTypes;
  if (!n) return gn;
  var r = e.stateNode;
  if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
  var o = {}, i;
  for (i in n) o[i] = t[i];
  return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = o), o;
}
function Fe(e) {
  return e = e.childContextTypes, e != null;
}
function Zi() {
  fe(He), fe($e);
}
function rf(e, t, n) {
  if ($e.current !== gn) throw Error(V(168));
  ae($e, t), ae(He, n);
}
function qh(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(V(108, Ry(e) || "Unknown", o));
  return me({}, n, r);
}
function qi(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || gn, Dn = $e.current, ae($e, e), ae(He, He.current), !0;
}
function of(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(V(169));
  n ? (e = qh(e, t, Dn), r.__reactInternalMemoizedMergedChildContext = e, fe(He), fe($e), ae($e, e)) : fe(He), ae(He, n);
}
var At = null, Il = !1, _s = !1;
function Jh(e) {
  At === null ? At = [e] : At.push(e);
}
function ew(e) {
  Il = !0, Jh(e);
}
function wn() {
  if (!_s && At !== null) {
    _s = !0;
    var e = 0, t = se;
    try {
      var n = At;
      for (se = 1; e < n.length; e++) {
        var r = n[e];
        do
          r = r(!0);
        while (r !== null);
      }
      At = null, Il = !1;
    } catch (o) {
      throw At !== null && (At = At.slice(e + 1)), Eh(ca, wn), o;
    } finally {
      se = t, _s = !1;
    }
  }
  return null;
}
var or = [], ir = 0, Ji = null, el = 0, qe = [], Je = 0, Rn = null, Dt = 1, Rt = "";
function En(e, t) {
  or[ir++] = el, or[ir++] = Ji, Ji = e, el = t;
}
function ep(e, t, n) {
  qe[Je++] = Dt, qe[Je++] = Rt, qe[Je++] = Rn, Rn = e;
  var r = Dt;
  e = Rt;
  var o = 32 - ht(r) - 1;
  r &= ~(1 << o), n += 1;
  var i = 32 - ht(t) + o;
  if (30 < i) {
    var l = o - o % 5;
    i = (r & (1 << l) - 1).toString(32), r >>= l, o -= l, Dt = 1 << 32 - ht(t) + o | n << o | r, Rt = i + e;
  } else Dt = 1 << i | n << o | r, Rt = e;
}
function wa(e) {
  e.return !== null && (En(e, 1), ep(e, 1, 0));
}
function xa(e) {
  for (; e === Ji; ) Ji = or[--ir], or[ir] = null, el = or[--ir], or[ir] = null;
  for (; e === Rn; ) Rn = qe[--Je], qe[Je] = null, Rt = qe[--Je], qe[Je] = null, Dt = qe[--Je], qe[Je] = null;
}
var Ye = null, Ue = null, he = !1, at = null;
function tp(e, t) {
  var n = et(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function lf(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, Ye = e, Ue = un(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, Ye = e, Ue = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = Rn !== null ? { id: Dt, overflow: Rt } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = et(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, Ye = e, Ue = null, !0) : !1;
    default:
      return !1;
  }
}
function vu(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function wu(e) {
  if (he) {
    var t = Ue;
    if (t) {
      var n = t;
      if (!lf(e, t)) {
        if (vu(e)) throw Error(V(418));
        t = un(n.nextSibling);
        var r = Ye;
        t && lf(e, t) ? tp(r, n) : (e.flags = e.flags & -4097 | 2, he = !1, Ye = e);
      }
    } else {
      if (vu(e)) throw Error(V(418));
      e.flags = e.flags & -4097 | 2, he = !1, Ye = e;
    }
  }
}
function sf(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  Ye = e;
}
function ci(e) {
  if (e !== Ye) return !1;
  if (!he) return sf(e), he = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !pu(e.type, e.memoizedProps)), t && (t = Ue)) {
    if (vu(e)) throw np(), Error(V(418));
    for (; t; ) tp(e, t), t = un(t.nextSibling);
  }
  if (sf(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(V(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              Ue = un(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      Ue = null;
    }
  } else Ue = Ye ? un(e.stateNode.nextSibling) : null;
  return !0;
}
function np() {
  for (var e = Ue; e; ) e = un(e.nextSibling);
}
function kr() {
  Ue = Ye = null, he = !1;
}
function _a(e) {
  at === null ? at = [e] : at.push(e);
}
var tw = Yt.ReactCurrentBatchConfig;
function Yr(e, t, n) {
  if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
    if (n._owner) {
      if (n = n._owner, n) {
        if (n.tag !== 1) throw Error(V(309));
        var r = n.stateNode;
      }
      if (!r) throw Error(V(147, e));
      var o = r, i = "" + e;
      return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === i ? t.ref : (t = function(l) {
        var s = o.refs;
        l === null ? delete s[i] : s[i] = l;
      }, t._stringRef = i, t);
    }
    if (typeof e != "string") throw Error(V(284));
    if (!n._owner) throw Error(V(290, e));
  }
  return e;
}
function fi(e, t) {
  throw e = Object.prototype.toString.call(t), Error(V(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
}
function uf(e) {
  var t = e._init;
  return t(e._payload);
}
function rp(e) {
  function t(h, m) {
    if (e) {
      var p = h.deletions;
      p === null ? (h.deletions = [m], h.flags |= 16) : p.push(m);
    }
  }
  function n(h, m) {
    if (!e) return null;
    for (; m !== null; ) t(h, m), m = m.sibling;
    return null;
  }
  function r(h, m) {
    for (h = /* @__PURE__ */ new Map(); m !== null; ) m.key !== null ? h.set(m.key, m) : h.set(m.index, m), m = m.sibling;
    return h;
  }
  function o(h, m) {
    return h = dn(h, m), h.index = 0, h.sibling = null, h;
  }
  function i(h, m, p) {
    return h.index = p, e ? (p = h.alternate, p !== null ? (p = p.index, p < m ? (h.flags |= 2, m) : p) : (h.flags |= 2, m)) : (h.flags |= 1048576, m);
  }
  function l(h) {
    return e && h.alternate === null && (h.flags |= 2), h;
  }
  function s(h, m, p, v) {
    return m === null || m.tag !== 6 ? (m = zs(p, h.mode, v), m.return = h, m) : (m = o(m, p), m.return = h, m);
  }
  function u(h, m, p, v) {
    var S = p.type;
    return S === qn ? f(h, m, p.props.children, v, p.key) : m !== null && (m.elementType === S || typeof S == "object" && S !== null && S.$$typeof === Kt && uf(S) === m.type) ? (v = o(m, p.props), v.ref = Yr(h, m, p), v.return = h, v) : (v = Di(p.type, p.key, p.props, null, h.mode, v), v.ref = Yr(h, m, p), v.return = h, v);
  }
  function a(h, m, p, v) {
    return m === null || m.tag !== 4 || m.stateNode.containerInfo !== p.containerInfo || m.stateNode.implementation !== p.implementation ? (m = Ps(p, h.mode, v), m.return = h, m) : (m = o(m, p.children || []), m.return = h, m);
  }
  function f(h, m, p, v, S) {
    return m === null || m.tag !== 7 ? (m = bn(p, h.mode, v, S), m.return = h, m) : (m = o(m, p), m.return = h, m);
  }
  function d(h, m, p) {
    if (typeof m == "string" && m !== "" || typeof m == "number") return m = zs("" + m, h.mode, p), m.return = h, m;
    if (typeof m == "object" && m !== null) {
      switch (m.$$typeof) {
        case ei:
          return p = Di(m.type, m.key, m.props, null, h.mode, p), p.ref = Yr(h, null, m), p.return = h, p;
        case Zn:
          return m = Ps(m, h.mode, p), m.return = h, m;
        case Kt:
          var v = m._init;
          return d(h, v(m._payload), p);
      }
      if (qr(m) || Fr(m)) return m = bn(m, h.mode, p, null), m.return = h, m;
      fi(h, m);
    }
    return null;
  }
  function c(h, m, p, v) {
    var S = m !== null ? m.key : null;
    if (typeof p == "string" && p !== "" || typeof p == "number") return S !== null ? null : s(h, m, "" + p, v);
    if (typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case ei:
          return p.key === S ? u(h, m, p, v) : null;
        case Zn:
          return p.key === S ? a(h, m, p, v) : null;
        case Kt:
          return S = p._init, c(
            h,
            m,
            S(p._payload),
            v
          );
      }
      if (qr(p) || Fr(p)) return S !== null ? null : f(h, m, p, v, null);
      fi(h, p);
    }
    return null;
  }
  function g(h, m, p, v, S) {
    if (typeof v == "string" && v !== "" || typeof v == "number") return h = h.get(p) || null, s(m, h, "" + v, S);
    if (typeof v == "object" && v !== null) {
      switch (v.$$typeof) {
        case ei:
          return h = h.get(v.key === null ? p : v.key) || null, u(m, h, v, S);
        case Zn:
          return h = h.get(v.key === null ? p : v.key) || null, a(m, h, v, S);
        case Kt:
          var k = v._init;
          return g(h, m, p, k(v._payload), S);
      }
      if (qr(v) || Fr(v)) return h = h.get(p) || null, f(m, h, v, S, null);
      fi(m, v);
    }
    return null;
  }
  function y(h, m, p, v) {
    for (var S = null, k = null, E = m, M = m = 0, I = null; E !== null && M < p.length; M++) {
      E.index > M ? (I = E, E = null) : I = E.sibling;
      var L = c(h, E, p[M], v);
      if (L === null) {
        E === null && (E = I);
        break;
      }
      e && E && L.alternate === null && t(h, E), m = i(L, m, M), k === null ? S = L : k.sibling = L, k = L, E = I;
    }
    if (M === p.length) return n(h, E), he && En(h, M), S;
    if (E === null) {
      for (; M < p.length; M++) E = d(h, p[M], v), E !== null && (m = i(E, m, M), k === null ? S = E : k.sibling = E, k = E);
      return he && En(h, M), S;
    }
    for (E = r(h, E); M < p.length; M++) I = g(E, h, M, p[M], v), I !== null && (e && I.alternate !== null && E.delete(I.key === null ? M : I.key), m = i(I, m, M), k === null ? S = I : k.sibling = I, k = I);
    return e && E.forEach(function(A) {
      return t(h, A);
    }), he && En(h, M), S;
  }
  function w(h, m, p, v) {
    var S = Fr(p);
    if (typeof S != "function") throw Error(V(150));
    if (p = S.call(p), p == null) throw Error(V(151));
    for (var k = S = null, E = m, M = m = 0, I = null, L = p.next(); E !== null && !L.done; M++, L = p.next()) {
      E.index > M ? (I = E, E = null) : I = E.sibling;
      var A = c(h, E, L.value, v);
      if (A === null) {
        E === null && (E = I);
        break;
      }
      e && E && A.alternate === null && t(h, E), m = i(A, m, M), k === null ? S = A : k.sibling = A, k = A, E = I;
    }
    if (L.done) return n(
      h,
      E
    ), he && En(h, M), S;
    if (E === null) {
      for (; !L.done; M++, L = p.next()) L = d(h, L.value, v), L !== null && (m = i(L, m, M), k === null ? S = L : k.sibling = L, k = L);
      return he && En(h, M), S;
    }
    for (E = r(h, E); !L.done; M++, L = p.next()) L = g(E, h, M, L.value, v), L !== null && (e && L.alternate !== null && E.delete(L.key === null ? M : L.key), m = i(L, m, M), k === null ? S = L : k.sibling = L, k = L);
    return e && E.forEach(function(F) {
      return t(h, F);
    }), he && En(h, M), S;
  }
  function x(h, m, p, v) {
    if (typeof p == "object" && p !== null && p.type === qn && p.key === null && (p = p.props.children), typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case ei:
          e: {
            for (var S = p.key, k = m; k !== null; ) {
              if (k.key === S) {
                if (S = p.type, S === qn) {
                  if (k.tag === 7) {
                    n(h, k.sibling), m = o(k, p.props.children), m.return = h, h = m;
                    break e;
                  }
                } else if (k.elementType === S || typeof S == "object" && S !== null && S.$$typeof === Kt && uf(S) === k.type) {
                  n(h, k.sibling), m = o(k, p.props), m.ref = Yr(h, k, p), m.return = h, h = m;
                  break e;
                }
                n(h, k);
                break;
              } else t(h, k);
              k = k.sibling;
            }
            p.type === qn ? (m = bn(p.props.children, h.mode, v, p.key), m.return = h, h = m) : (v = Di(p.type, p.key, p.props, null, h.mode, v), v.ref = Yr(h, m, p), v.return = h, h = v);
          }
          return l(h);
        case Zn:
          e: {
            for (k = p.key; m !== null; ) {
              if (m.key === k) if (m.tag === 4 && m.stateNode.containerInfo === p.containerInfo && m.stateNode.implementation === p.implementation) {
                n(h, m.sibling), m = o(m, p.children || []), m.return = h, h = m;
                break e;
              } else {
                n(h, m);
                break;
              }
              else t(h, m);
              m = m.sibling;
            }
            m = Ps(p, h.mode, v), m.return = h, h = m;
          }
          return l(h);
        case Kt:
          return k = p._init, x(h, m, k(p._payload), v);
      }
      if (qr(p)) return y(h, m, p, v);
      if (Fr(p)) return w(h, m, p, v);
      fi(h, p);
    }
    return typeof p == "string" && p !== "" || typeof p == "number" ? (p = "" + p, m !== null && m.tag === 6 ? (n(h, m.sibling), m = o(m, p), m.return = h, h = m) : (n(h, m), m = zs(p, h.mode, v), m.return = h, h = m), l(h)) : n(h, m);
  }
  return x;
}
var Sr = rp(!0), op = rp(!1), tl = vn(null), nl = null, lr = null, ka = null;
function Sa() {
  ka = lr = nl = null;
}
function Ea(e) {
  var t = tl.current;
  fe(tl), e._currentValue = t;
}
function xu(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function pr(e, t) {
  nl = e, ka = lr = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (je = !0), e.firstContext = null);
}
function nt(e) {
  var t = e._currentValue;
  if (ka !== e) if (e = { context: e, memoizedValue: t, next: null }, lr === null) {
    if (nl === null) throw Error(V(308));
    lr = e, nl.dependencies = { lanes: 0, firstContext: e };
  } else lr = lr.next = e;
  return t;
}
var zn = null;
function Ca(e) {
  zn === null ? zn = [e] : zn.push(e);
}
function ip(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Ca(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Bt(e, r);
}
function Bt(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Zt = !1;
function Na(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function lp(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function Ht(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function an(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ie & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Bt(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Ca(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Bt(e, n);
}
function Ii(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, fa(e, n);
  }
}
function af(e, t) {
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
function rl(e, t, n, r) {
  var o = e.updateQueue;
  Zt = !1;
  var i = o.firstBaseUpdate, l = o.lastBaseUpdate, s = o.shared.pending;
  if (s !== null) {
    o.shared.pending = null;
    var u = s, a = u.next;
    u.next = null, l === null ? i = a : l.next = a, l = u;
    var f = e.alternate;
    f !== null && (f = f.updateQueue, s = f.lastBaseUpdate, s !== l && (s === null ? f.firstBaseUpdate = a : s.next = a, f.lastBaseUpdate = u));
  }
  if (i !== null) {
    var d = o.baseState;
    l = 0, f = a = u = null, s = i;
    do {
      var c = s.lane, g = s.eventTime;
      if ((r & c) === c) {
        f !== null && (f = f.next = {
          eventTime: g,
          lane: 0,
          tag: s.tag,
          payload: s.payload,
          callback: s.callback,
          next: null
        });
        e: {
          var y = e, w = s;
          switch (c = t, g = n, w.tag) {
            case 1:
              if (y = w.payload, typeof y == "function") {
                d = y.call(g, d, c);
                break e;
              }
              d = y;
              break e;
            case 3:
              y.flags = y.flags & -65537 | 128;
            case 0:
              if (y = w.payload, c = typeof y == "function" ? y.call(g, d, c) : y, c == null) break e;
              d = me({}, d, c);
              break e;
            case 2:
              Zt = !0;
          }
        }
        s.callback !== null && s.lane !== 0 && (e.flags |= 64, c = o.effects, c === null ? o.effects = [s] : c.push(s));
      } else g = { eventTime: g, lane: c, tag: s.tag, payload: s.payload, callback: s.callback, next: null }, f === null ? (a = f = g, u = d) : f = f.next = g, l |= c;
      if (s = s.next, s === null) {
        if (s = o.shared.pending, s === null) break;
        c = s, s = c.next, c.next = null, o.lastBaseUpdate = c, o.shared.pending = null;
      }
    } while (!0);
    if (f === null && (u = d), o.baseState = u, o.firstBaseUpdate = a, o.lastBaseUpdate = f, t = o.shared.interleaved, t !== null) {
      o = t;
      do
        l |= o.lane, o = o.next;
      while (o !== t);
    } else i === null && (o.shared.lanes = 0);
    jn |= l, e.lanes = l, e.memoizedState = d;
  }
}
function cf(e, t, n) {
  if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
    var r = e[t], o = r.callback;
    if (o !== null) {
      if (r.callback = null, r = n, typeof o != "function") throw Error(V(191, o));
      o.call(r);
    }
  }
}
var Uo = {}, Nt = vn(Uo), No = vn(Uo), Mo = vn(Uo);
function Pn(e) {
  if (e === Uo) throw Error(V(174));
  return e;
}
function Ma(e, t) {
  switch (ae(Mo, t), ae(No, e), ae(Nt, Uo), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : eu(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = eu(t, e);
  }
  fe(Nt), ae(Nt, t);
}
function Er() {
  fe(Nt), fe(No), fe(Mo);
}
function sp(e) {
  Pn(Mo.current);
  var t = Pn(Nt.current), n = eu(t, e.type);
  t !== n && (ae(No, e), ae(Nt, n));
}
function za(e) {
  No.current === e && (fe(Nt), fe(No));
}
var pe = vn(0);
function ol(e) {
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
var ks = [];
function Pa() {
  for (var e = 0; e < ks.length; e++) ks[e]._workInProgressVersionPrimary = null;
  ks.length = 0;
}
var Ti = Yt.ReactCurrentDispatcher, Ss = Yt.ReactCurrentBatchConfig, On = 0, ge = null, ke = null, Ee = null, il = !1, uo = !1, zo = 0, nw = 0;
function Ie() {
  throw Error(V(321));
}
function Ia(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!gt(e[n], t[n])) return !1;
  return !0;
}
function Ta(e, t, n, r, o, i) {
  if (On = i, ge = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, Ti.current = e === null || e.memoizedState === null ? lw : sw, e = n(r, o), uo) {
    i = 0;
    do {
      if (uo = !1, zo = 0, 25 <= i) throw Error(V(301));
      i += 1, Ee = ke = null, t.updateQueue = null, Ti.current = uw, e = n(r, o);
    } while (uo);
  }
  if (Ti.current = ll, t = ke !== null && ke.next !== null, On = 0, Ee = ke = ge = null, il = !1, t) throw Error(V(300));
  return e;
}
function ba() {
  var e = zo !== 0;
  return zo = 0, e;
}
function kt() {
  var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
  return Ee === null ? ge.memoizedState = Ee = e : Ee = Ee.next = e, Ee;
}
function rt() {
  if (ke === null) {
    var e = ge.alternate;
    e = e !== null ? e.memoizedState : null;
  } else e = ke.next;
  var t = Ee === null ? ge.memoizedState : Ee.next;
  if (t !== null) Ee = t, ke = e;
  else {
    if (e === null) throw Error(V(310));
    ke = e, e = { memoizedState: ke.memoizedState, baseState: ke.baseState, baseQueue: ke.baseQueue, queue: ke.queue, next: null }, Ee === null ? ge.memoizedState = Ee = e : Ee = Ee.next = e;
  }
  return Ee;
}
function Po(e, t) {
  return typeof t == "function" ? t(e) : t;
}
function Es(e) {
  var t = rt(), n = t.queue;
  if (n === null) throw Error(V(311));
  n.lastRenderedReducer = e;
  var r = ke, o = r.baseQueue, i = n.pending;
  if (i !== null) {
    if (o !== null) {
      var l = o.next;
      o.next = i.next, i.next = l;
    }
    r.baseQueue = o = i, n.pending = null;
  }
  if (o !== null) {
    i = o.next, r = r.baseState;
    var s = l = null, u = null, a = i;
    do {
      var f = a.lane;
      if ((On & f) === f) u !== null && (u = u.next = { lane: 0, action: a.action, hasEagerState: a.hasEagerState, eagerState: a.eagerState, next: null }), r = a.hasEagerState ? a.eagerState : e(r, a.action);
      else {
        var d = {
          lane: f,
          action: a.action,
          hasEagerState: a.hasEagerState,
          eagerState: a.eagerState,
          next: null
        };
        u === null ? (s = u = d, l = r) : u = u.next = d, ge.lanes |= f, jn |= f;
      }
      a = a.next;
    } while (a !== null && a !== i);
    u === null ? l = r : u.next = s, gt(r, t.memoizedState) || (je = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = u, n.lastRenderedState = r;
  }
  if (e = n.interleaved, e !== null) {
    o = e;
    do
      i = o.lane, ge.lanes |= i, jn |= i, o = o.next;
    while (o !== e);
  } else o === null && (n.lanes = 0);
  return [t.memoizedState, n.dispatch];
}
function Cs(e) {
  var t = rt(), n = t.queue;
  if (n === null) throw Error(V(311));
  n.lastRenderedReducer = e;
  var r = n.dispatch, o = n.pending, i = t.memoizedState;
  if (o !== null) {
    n.pending = null;
    var l = o = o.next;
    do
      i = e(i, l.action), l = l.next;
    while (l !== o);
    gt(i, t.memoizedState) || (je = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), n.lastRenderedState = i;
  }
  return [i, r];
}
function up() {
}
function ap(e, t) {
  var n = ge, r = rt(), o = t(), i = !gt(r.memoizedState, o);
  if (i && (r.memoizedState = o, je = !0), r = r.queue, $a(dp.bind(null, n, r, e), [e]), r.getSnapshot !== t || i || Ee !== null && Ee.memoizedState.tag & 1) {
    if (n.flags |= 2048, Io(9, fp.bind(null, n, r, o, t), void 0, null), Ne === null) throw Error(V(349));
    On & 30 || cp(n, t, o);
  }
  return o;
}
function cp(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = ge.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, ge.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function fp(e, t, n, r) {
  t.value = n, t.getSnapshot = r, hp(t) && pp(e);
}
function dp(e, t, n) {
  return n(function() {
    hp(t) && pp(e);
  });
}
function hp(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !gt(e, n);
  } catch {
    return !0;
  }
}
function pp(e) {
  var t = Bt(e, 1);
  t !== null && pt(t, e, 1, -1);
}
function ff(e) {
  var t = kt();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: Po, lastRenderedState: e }, t.queue = e, e = e.dispatch = iw.bind(null, ge, e), [t.memoizedState, e];
}
function Io(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = ge.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, ge.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function gp() {
  return rt().memoizedState;
}
function bi(e, t, n, r) {
  var o = kt();
  ge.flags |= e, o.memoizedState = Io(1 | t, n, void 0, r === void 0 ? null : r);
}
function Tl(e, t, n, r) {
  var o = rt();
  r = r === void 0 ? null : r;
  var i = void 0;
  if (ke !== null) {
    var l = ke.memoizedState;
    if (i = l.destroy, r !== null && Ia(r, l.deps)) {
      o.memoizedState = Io(t, n, i, r);
      return;
    }
  }
  ge.flags |= e, o.memoizedState = Io(1 | t, n, i, r);
}
function df(e, t) {
  return bi(8390656, 8, e, t);
}
function $a(e, t) {
  return Tl(2048, 8, e, t);
}
function mp(e, t) {
  return Tl(4, 2, e, t);
}
function yp(e, t) {
  return Tl(4, 4, e, t);
}
function vp(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function wp(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Tl(4, 4, vp.bind(null, t, e), n);
}
function La() {
}
function xp(e, t) {
  var n = rt();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Ia(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function _p(e, t) {
  var n = rt();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && Ia(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function kp(e, t, n) {
  return On & 21 ? (gt(n, t) || (n = Mh(), ge.lanes |= n, jn |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, je = !0), e.memoizedState = n);
}
function rw(e, t) {
  var n = se;
  se = n !== 0 && 4 > n ? n : 4, e(!0);
  var r = Ss.transition;
  Ss.transition = {};
  try {
    e(!1), t();
  } finally {
    se = n, Ss.transition = r;
  }
}
function Sp() {
  return rt().memoizedState;
}
function ow(e, t, n) {
  var r = fn(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Ep(e)) Cp(t, n);
  else if (n = ip(e, t, n, r), n !== null) {
    var o = Ae();
    pt(n, e, r, o), Np(n, t, r);
  }
}
function iw(e, t, n) {
  var r = fn(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Ep(e)) Cp(t, o);
  else {
    var i = e.alternate;
    if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null)) try {
      var l = t.lastRenderedState, s = i(l, n);
      if (o.hasEagerState = !0, o.eagerState = s, gt(s, l)) {
        var u = t.interleaved;
        u === null ? (o.next = o, Ca(t)) : (o.next = u.next, u.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = ip(e, t, o, r), n !== null && (o = Ae(), pt(n, e, r, o), Np(n, t, r));
  }
}
function Ep(e) {
  var t = e.alternate;
  return e === ge || t !== null && t === ge;
}
function Cp(e, t) {
  uo = il = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Np(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, fa(e, n);
  }
}
var ll = { readContext: nt, useCallback: Ie, useContext: Ie, useEffect: Ie, useImperativeHandle: Ie, useInsertionEffect: Ie, useLayoutEffect: Ie, useMemo: Ie, useReducer: Ie, useRef: Ie, useState: Ie, useDebugValue: Ie, useDeferredValue: Ie, useTransition: Ie, useMutableSource: Ie, useSyncExternalStore: Ie, useId: Ie, unstable_isNewReconciler: !1 }, lw = { readContext: nt, useCallback: function(e, t) {
  return kt().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: nt, useEffect: df, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, bi(
    4194308,
    4,
    vp.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return bi(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return bi(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = kt();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = kt();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = ow.bind(null, ge, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = kt();
  return e = { current: e }, t.memoizedState = e;
}, useState: ff, useDebugValue: La, useDeferredValue: function(e) {
  return kt().memoizedState = e;
}, useTransition: function() {
  var e = ff(!1), t = e[0];
  return e = rw.bind(null, e[1]), kt().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = ge, o = kt();
  if (he) {
    if (n === void 0) throw Error(V(407));
    n = n();
  } else {
    if (n = t(), Ne === null) throw Error(V(349));
    On & 30 || cp(r, t, n);
  }
  o.memoizedState = n;
  var i = { value: n, getSnapshot: t };
  return o.queue = i, df(dp.bind(
    null,
    r,
    i,
    e
  ), [e]), r.flags |= 2048, Io(9, fp.bind(null, r, i, n, t), void 0, null), n;
}, useId: function() {
  var e = kt(), t = Ne.identifierPrefix;
  if (he) {
    var n = Rt, r = Dt;
    n = (r & ~(1 << 32 - ht(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = zo++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = nw++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, sw = {
  readContext: nt,
  useCallback: xp,
  useContext: nt,
  useEffect: $a,
  useImperativeHandle: wp,
  useInsertionEffect: mp,
  useLayoutEffect: yp,
  useMemo: _p,
  useReducer: Es,
  useRef: gp,
  useState: function() {
    return Es(Po);
  },
  useDebugValue: La,
  useDeferredValue: function(e) {
    var t = rt();
    return kp(t, ke.memoizedState, e);
  },
  useTransition: function() {
    var e = Es(Po)[0], t = rt().memoizedState;
    return [e, t];
  },
  useMutableSource: up,
  useSyncExternalStore: ap,
  useId: Sp,
  unstable_isNewReconciler: !1
}, uw = { readContext: nt, useCallback: xp, useContext: nt, useEffect: $a, useImperativeHandle: wp, useInsertionEffect: mp, useLayoutEffect: yp, useMemo: _p, useReducer: Cs, useRef: gp, useState: function() {
  return Cs(Po);
}, useDebugValue: La, useDeferredValue: function(e) {
  var t = rt();
  return ke === null ? t.memoizedState = e : kp(t, ke.memoizedState, e);
}, useTransition: function() {
  var e = Cs(Po)[0], t = rt().memoizedState;
  return [e, t];
}, useMutableSource: up, useSyncExternalStore: ap, useId: Sp, unstable_isNewReconciler: !1 };
function lt(e, t) {
  if (e && e.defaultProps) {
    t = me({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function _u(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : me({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var bl = { isMounted: function(e) {
  return (e = e._reactInternals) ? Qn(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = Ae(), o = fn(e), i = Ht(r, o);
  i.payload = t, n != null && (i.callback = n), t = an(e, i, o), t !== null && (pt(t, e, o, r), Ii(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = Ae(), o = fn(e), i = Ht(r, o);
  i.tag = 1, i.payload = t, n != null && (i.callback = n), t = an(e, i, o), t !== null && (pt(t, e, o, r), Ii(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = Ae(), r = fn(e), o = Ht(n, r);
  o.tag = 2, t != null && (o.callback = t), t = an(e, o, r), t !== null && (pt(t, e, r, n), Ii(t, e, r));
} };
function hf(e, t, n, r, o, i, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, i, l) : t.prototype && t.prototype.isPureReactComponent ? !ko(n, r) || !ko(o, i) : !0;
}
function Mp(e, t, n) {
  var r = !1, o = gn, i = t.contextType;
  return typeof i == "object" && i !== null ? i = nt(i) : (o = Fe(t) ? Dn : $e.current, r = t.contextTypes, i = (r = r != null) ? _r(e, o) : gn), t = new t(n, i), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = bl, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = i), t;
}
function pf(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && bl.enqueueReplaceState(t, t.state, null);
}
function ku(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Na(e);
  var i = t.contextType;
  typeof i == "object" && i !== null ? o.context = nt(i) : (i = Fe(t) ? Dn : $e.current, o.context = _r(e, i)), o.state = e.memoizedState, i = t.getDerivedStateFromProps, typeof i == "function" && (_u(e, t, i, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && bl.enqueueReplaceState(o, o.state, null), rl(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Cr(e, t) {
  try {
    var n = "", r = t;
    do
      n += Dy(r), r = r.return;
    while (r);
    var o = n;
  } catch (i) {
    o = `
Error generating stack: ` + i.message + `
` + i.stack;
  }
  return { value: e, source: t, stack: o, digest: null };
}
function Ns(e, t, n) {
  return { value: e, source: null, stack: n ?? null, digest: t ?? null };
}
function Su(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var aw = typeof WeakMap == "function" ? WeakMap : Map;
function zp(e, t, n) {
  n = Ht(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    ul || (ul = !0, $u = r), Su(e, t);
  }, n;
}
function Pp(e, t, n) {
  n = Ht(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var o = t.value;
    n.payload = function() {
      return r(o);
    }, n.callback = function() {
      Su(e, t);
    };
  }
  var i = e.stateNode;
  return i !== null && typeof i.componentDidCatch == "function" && (n.callback = function() {
    Su(e, t), typeof r != "function" && (cn === null ? cn = /* @__PURE__ */ new Set([this]) : cn.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function gf(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new aw();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = Sw.bind(null, e, t, n), t.then(e, e));
}
function mf(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function yf(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = Ht(-1, 1), t.tag = 2, an(n, t, 1))), n.lanes |= 1), e);
}
var cw = Yt.ReactCurrentOwner, je = !1;
function Le(e, t, n, r) {
  t.child = e === null ? op(t, null, n, r) : Sr(t, e.child, n, r);
}
function vf(e, t, n, r, o) {
  n = n.render;
  var i = t.ref;
  return pr(t, o), r = Ta(e, t, n, r, i, o), n = ba(), e !== null && !je ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Wt(e, t, o)) : (he && n && wa(t), t.flags |= 1, Le(e, t, r, o), t.child);
}
function wf(e, t, n, r, o) {
  if (e === null) {
    var i = n.type;
    return typeof i == "function" && !Va(i) && i.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = i, Ip(e, t, i, r, o)) : (e = Di(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
  }
  if (i = e.child, !(e.lanes & o)) {
    var l = i.memoizedProps;
    if (n = n.compare, n = n !== null ? n : ko, n(l, r) && e.ref === t.ref) return Wt(e, t, o);
  }
  return t.flags |= 1, e = dn(i, r), e.ref = t.ref, e.return = t, t.child = e;
}
function Ip(e, t, n, r, o) {
  if (e !== null) {
    var i = e.memoizedProps;
    if (ko(i, r) && e.ref === t.ref) if (je = !1, t.pendingProps = r = i, (e.lanes & o) !== 0) e.flags & 131072 && (je = !0);
    else return t.lanes = e.lanes, Wt(e, t, o);
  }
  return Eu(e, t, n, r, o);
}
function Tp(e, t, n) {
  var r = t.pendingProps, o = r.children, i = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, ae(ur, Be), Be |= n;
  else {
    if (!(n & 1073741824)) return e = i !== null ? i.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, ae(ur, Be), Be |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = i !== null ? i.baseLanes : n, ae(ur, Be), Be |= r;
  }
  else i !== null ? (r = i.baseLanes | n, t.memoizedState = null) : r = n, ae(ur, Be), Be |= r;
  return Le(e, t, o, n), t.child;
}
function bp(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function Eu(e, t, n, r, o) {
  var i = Fe(n) ? Dn : $e.current;
  return i = _r(t, i), pr(t, o), n = Ta(e, t, n, r, i, o), r = ba(), e !== null && !je ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Wt(e, t, o)) : (he && r && wa(t), t.flags |= 1, Le(e, t, n, o), t.child);
}
function xf(e, t, n, r, o) {
  if (Fe(n)) {
    var i = !0;
    qi(t);
  } else i = !1;
  if (pr(t, o), t.stateNode === null) $i(e, t), Mp(t, n, r), ku(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, s = t.memoizedProps;
    l.props = s;
    var u = l.context, a = n.contextType;
    typeof a == "object" && a !== null ? a = nt(a) : (a = Fe(n) ? Dn : $e.current, a = _r(t, a));
    var f = n.getDerivedStateFromProps, d = typeof f == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    d || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (s !== r || u !== a) && pf(t, l, r, a), Zt = !1;
    var c = t.memoizedState;
    l.state = c, rl(t, r, l, o), u = t.memoizedState, s !== r || c !== u || He.current || Zt ? (typeof f == "function" && (_u(t, n, f, r), u = t.memoizedState), (s = Zt || hf(t, n, s, r, c, u, a)) ? (d || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = u), l.props = r, l.state = u, l.context = a, r = s) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, lp(e, t), s = t.memoizedProps, a = t.type === t.elementType ? s : lt(t.type, s), l.props = a, d = t.pendingProps, c = l.context, u = n.contextType, typeof u == "object" && u !== null ? u = nt(u) : (u = Fe(n) ? Dn : $e.current, u = _r(t, u));
    var g = n.getDerivedStateFromProps;
    (f = typeof g == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (s !== d || c !== u) && pf(t, l, r, u), Zt = !1, c = t.memoizedState, l.state = c, rl(t, r, l, o);
    var y = t.memoizedState;
    s !== d || c !== y || He.current || Zt ? (typeof g == "function" && (_u(t, n, g, r), y = t.memoizedState), (a = Zt || hf(t, n, a, r, c, y, u) || !1) ? (f || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, y, u), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, y, u)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = y), l.props = r, l.state = y, l.context = u, r = a) : (typeof l.componentDidUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return Cu(e, t, n, r, i, o);
}
function Cu(e, t, n, r, o, i) {
  bp(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && of(t, n, !1), Wt(e, t, i);
  r = t.stateNode, cw.current = t;
  var s = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Sr(t, e.child, null, i), t.child = Sr(t, null, s, i)) : Le(e, t, s, i), t.memoizedState = r.state, o && of(t, n, !0), t.child;
}
function $p(e) {
  var t = e.stateNode;
  t.pendingContext ? rf(e, t.pendingContext, t.pendingContext !== t.context) : t.context && rf(e, t.context, !1), Ma(e, t.containerInfo);
}
function _f(e, t, n, r, o) {
  return kr(), _a(o), t.flags |= 256, Le(e, t, n, r), t.child;
}
var Nu = { dehydrated: null, treeContext: null, retryLane: 0 };
function Mu(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function Lp(e, t, n) {
  var r = t.pendingProps, o = pe.current, i = !1, l = (t.flags & 128) !== 0, s;
  if ((s = l) || (s = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), s ? (i = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), ae(pe, o & 1), e === null)
    return wu(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, i ? (r = t.mode, i = t.child, l = { mode: "hidden", children: l }, !(r & 1) && i !== null ? (i.childLanes = 0, i.pendingProps = l) : i = Al(l, r, 0, null), e = bn(e, r, n, null), i.return = t, e.return = t, i.sibling = e, t.child = i, t.child.memoizedState = Mu(n), t.memoizedState = Nu, e) : Aa(t, l));
  if (o = e.memoizedState, o !== null && (s = o.dehydrated, s !== null)) return fw(e, t, l, r, s, o, n);
  if (i) {
    i = r.fallback, l = t.mode, o = e.child, s = o.sibling;
    var u = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = u, t.deletions = null) : (r = dn(o, u), r.subtreeFlags = o.subtreeFlags & 14680064), s !== null ? i = dn(s, i) : (i = bn(i, l, n, null), i.flags |= 2), i.return = t, r.return = t, r.sibling = i, t.child = r, r = i, i = t.child, l = e.child.memoizedState, l = l === null ? Mu(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, i.memoizedState = l, i.childLanes = e.childLanes & ~n, t.memoizedState = Nu, r;
  }
  return i = e.child, e = i.sibling, r = dn(i, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function Aa(e, t) {
  return t = Al({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function di(e, t, n, r) {
  return r !== null && _a(r), Sr(t, e.child, null, n), e = Aa(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function fw(e, t, n, r, o, i, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = Ns(Error(V(422))), di(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (i = r.fallback, o = t.mode, r = Al({ mode: "visible", children: r.children }, o, 0, null), i = bn(i, o, l, null), i.flags |= 2, r.return = t, i.return = t, r.sibling = i, t.child = r, t.mode & 1 && Sr(t, e.child, null, l), t.child.memoizedState = Mu(l), t.memoizedState = Nu, i);
  if (!(t.mode & 1)) return di(e, t, l, null);
  if (o.data === "$!") {
    if (r = o.nextSibling && o.nextSibling.dataset, r) var s = r.dgst;
    return r = s, i = Error(V(419)), r = Ns(i, r, void 0), di(e, t, l, r);
  }
  if (s = (l & e.childLanes) !== 0, je || s) {
    if (r = Ne, r !== null) {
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
      o = o & (r.suspendedLanes | l) ? 0 : o, o !== 0 && o !== i.retryLane && (i.retryLane = o, Bt(e, o), pt(r, e, o, -1));
    }
    return Fa(), r = Ns(Error(V(421))), di(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Ew.bind(null, e), o._reactRetry = t, null) : (e = i.treeContext, Ue = un(o.nextSibling), Ye = t, he = !0, at = null, e !== null && (qe[Je++] = Dt, qe[Je++] = Rt, qe[Je++] = Rn, Dt = e.id, Rt = e.overflow, Rn = t), t = Aa(t, r.children), t.flags |= 4096, t);
}
function kf(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), xu(e.return, t, n);
}
function Ms(e, t, n, r, o) {
  var i = e.memoizedState;
  i === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (i.isBackwards = t, i.rendering = null, i.renderingStartTime = 0, i.last = r, i.tail = n, i.tailMode = o);
}
function Ap(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, i = r.tail;
  if (Le(e, t, r.children, n), r = pe.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && kf(e, n, t);
      else if (e.tag === 19) kf(e, n, t);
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
  if (ae(pe, r), !(t.mode & 1)) t.memoizedState = null;
  else switch (o) {
    case "forwards":
      for (n = t.child, o = null; n !== null; ) e = n.alternate, e !== null && ol(e) === null && (o = n), n = n.sibling;
      n = o, n === null ? (o = t.child, t.child = null) : (o = n.sibling, n.sibling = null), Ms(t, !1, o, n, i);
      break;
    case "backwards":
      for (n = null, o = t.child, t.child = null; o !== null; ) {
        if (e = o.alternate, e !== null && ol(e) === null) {
          t.child = o;
          break;
        }
        e = o.sibling, o.sibling = n, n = o, o = e;
      }
      Ms(t, !0, n, null, i);
      break;
    case "together":
      Ms(t, !1, null, null, void 0);
      break;
    default:
      t.memoizedState = null;
  }
  return t.child;
}
function $i(e, t) {
  !(t.mode & 1) && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
}
function Wt(e, t, n) {
  if (e !== null && (t.dependencies = e.dependencies), jn |= t.lanes, !(n & t.childLanes)) return null;
  if (e !== null && t.child !== e.child) throw Error(V(153));
  if (t.child !== null) {
    for (e = t.child, n = dn(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = dn(e, e.pendingProps), n.return = t;
    n.sibling = null;
  }
  return t.child;
}
function dw(e, t, n) {
  switch (t.tag) {
    case 3:
      $p(t), kr();
      break;
    case 5:
      sp(t);
      break;
    case 1:
      Fe(t.type) && qi(t);
      break;
    case 4:
      Ma(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      ae(tl, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (ae(pe, pe.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? Lp(e, t, n) : (ae(pe, pe.current & 1), e = Wt(e, t, n), e !== null ? e.sibling : null);
      ae(pe, pe.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return Ap(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), ae(pe, pe.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, Tp(e, t, n);
  }
  return Wt(e, t, n);
}
var Dp, zu, Rp, Op;
Dp = function(e, t) {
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
zu = function() {
};
Rp = function(e, t, n, r) {
  var o = e.memoizedProps;
  if (o !== r) {
    e = t.stateNode, Pn(Nt.current);
    var i = null;
    switch (n) {
      case "input":
        o = Ks(e, o), r = Ks(e, r), i = [];
        break;
      case "select":
        o = me({}, o, { value: void 0 }), r = me({}, r, { value: void 0 }), i = [];
        break;
      case "textarea":
        o = Js(e, o), r = Js(e, r), i = [];
        break;
      default:
        typeof o.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Ki);
    }
    tu(n, r);
    var l;
    n = null;
    for (a in o) if (!r.hasOwnProperty(a) && o.hasOwnProperty(a) && o[a] != null) if (a === "style") {
      var s = o[a];
      for (l in s) s.hasOwnProperty(l) && (n || (n = {}), n[l] = "");
    } else a !== "dangerouslySetInnerHTML" && a !== "children" && a !== "suppressContentEditableWarning" && a !== "suppressHydrationWarning" && a !== "autoFocus" && (go.hasOwnProperty(a) ? i || (i = []) : (i = i || []).push(a, null));
    for (a in r) {
      var u = r[a];
      if (s = o != null ? o[a] : void 0, r.hasOwnProperty(a) && u !== s && (u != null || s != null)) if (a === "style") if (s) {
        for (l in s) !s.hasOwnProperty(l) || u && u.hasOwnProperty(l) || (n || (n = {}), n[l] = "");
        for (l in u) u.hasOwnProperty(l) && s[l] !== u[l] && (n || (n = {}), n[l] = u[l]);
      } else n || (i || (i = []), i.push(
        a,
        n
      )), n = u;
      else a === "dangerouslySetInnerHTML" ? (u = u ? u.__html : void 0, s = s ? s.__html : void 0, u != null && s !== u && (i = i || []).push(a, u)) : a === "children" ? typeof u != "string" && typeof u != "number" || (i = i || []).push(a, "" + u) : a !== "suppressContentEditableWarning" && a !== "suppressHydrationWarning" && (go.hasOwnProperty(a) ? (u != null && a === "onScroll" && ce("scroll", e), i || s === u || (i = [])) : (i = i || []).push(a, u));
    }
    n && (i = i || []).push("style", n);
    var a = i;
    (t.updateQueue = a) && (t.flags |= 4);
  }
};
Op = function(e, t, n, r) {
  n !== r && (t.flags |= 4);
};
function Xr(e, t) {
  if (!he) switch (e.tailMode) {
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
function Te(e) {
  var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
  if (t) for (var o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags & 14680064, r |= o.flags & 14680064, o.return = e, o = o.sibling;
  else for (o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags, r |= o.flags, o.return = e, o = o.sibling;
  return e.subtreeFlags |= r, e.childLanes = n, t;
}
function hw(e, t, n) {
  var r = t.pendingProps;
  switch (xa(t), t.tag) {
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
      return Te(t), null;
    case 1:
      return Fe(t.type) && Zi(), Te(t), null;
    case 3:
      return r = t.stateNode, Er(), fe(He), fe($e), Pa(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (ci(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, at !== null && (Du(at), at = null))), zu(e, t), Te(t), null;
    case 5:
      za(t);
      var o = Pn(Mo.current);
      if (n = t.type, e !== null && t.stateNode != null) Rp(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(V(166));
          return Te(t), null;
        }
        if (e = Pn(Nt.current), ci(t)) {
          r = t.stateNode, n = t.type;
          var i = t.memoizedProps;
          switch (r[Et] = t, r[Co] = i, e = (t.mode & 1) !== 0, n) {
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
              for (o = 0; o < eo.length; o++) ce(eo[o], r);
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
              Ic(r, i), ce("invalid", r);
              break;
            case "select":
              r._wrapperState = { wasMultiple: !!i.multiple }, ce("invalid", r);
              break;
            case "textarea":
              bc(r, i), ce("invalid", r);
          }
          tu(n, i), o = null;
          for (var l in i) if (i.hasOwnProperty(l)) {
            var s = i[l];
            l === "children" ? typeof s == "string" ? r.textContent !== s && (i.suppressHydrationWarning !== !0 && ai(r.textContent, s, e), o = ["children", s]) : typeof s == "number" && r.textContent !== "" + s && (i.suppressHydrationWarning !== !0 && ai(
              r.textContent,
              s,
              e
            ), o = ["children", "" + s]) : go.hasOwnProperty(l) && s != null && l === "onScroll" && ce("scroll", r);
          }
          switch (n) {
            case "input":
              ti(r), Tc(r, i, !0);
              break;
            case "textarea":
              ti(r), $c(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof i.onClick == "function" && (r.onclick = Ki);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = dh(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[Et] = t, e[Co] = r, Dp(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = nu(n, r), n) {
              case "dialog":
                ce("cancel", e), ce("close", e), o = r;
                break;
              case "iframe":
              case "object":
              case "embed":
                ce("load", e), o = r;
                break;
              case "video":
              case "audio":
                for (o = 0; o < eo.length; o++) ce(eo[o], e);
                o = r;
                break;
              case "source":
                ce("error", e), o = r;
                break;
              case "img":
              case "image":
              case "link":
                ce(
                  "error",
                  e
                ), ce("load", e), o = r;
                break;
              case "details":
                ce("toggle", e), o = r;
                break;
              case "input":
                Ic(e, r), o = Ks(e, r), ce("invalid", e);
                break;
              case "option":
                o = r;
                break;
              case "select":
                e._wrapperState = { wasMultiple: !!r.multiple }, o = me({}, r, { value: void 0 }), ce("invalid", e);
                break;
              case "textarea":
                bc(e, r), o = Js(e, r), ce("invalid", e);
                break;
              default:
                o = r;
            }
            tu(n, o), s = o;
            for (i in s) if (s.hasOwnProperty(i)) {
              var u = s[i];
              i === "style" ? gh(e, u) : i === "dangerouslySetInnerHTML" ? (u = u ? u.__html : void 0, u != null && hh(e, u)) : i === "children" ? typeof u == "string" ? (n !== "textarea" || u !== "") && mo(e, u) : typeof u == "number" && mo(e, "" + u) : i !== "suppressContentEditableWarning" && i !== "suppressHydrationWarning" && i !== "autoFocus" && (go.hasOwnProperty(i) ? u != null && i === "onScroll" && ce("scroll", e) : u != null && ia(e, i, u, l));
            }
            switch (n) {
              case "input":
                ti(e), Tc(e, r, !1);
                break;
              case "textarea":
                ti(e), $c(e);
                break;
              case "option":
                r.value != null && e.setAttribute("value", "" + pn(r.value));
                break;
              case "select":
                e.multiple = !!r.multiple, i = r.value, i != null ? cr(e, !!r.multiple, i, !1) : r.defaultValue != null && cr(
                  e,
                  !!r.multiple,
                  r.defaultValue,
                  !0
                );
                break;
              default:
                typeof o.onClick == "function" && (e.onclick = Ki);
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
      return Te(t), null;
    case 6:
      if (e && t.stateNode != null) Op(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(V(166));
        if (n = Pn(Mo.current), Pn(Nt.current), ci(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[Et] = t, (i = r.nodeValue !== n) && (e = Ye, e !== null)) switch (e.tag) {
            case 3:
              ai(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && ai(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          i && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[Et] = t, t.stateNode = r;
      }
      return Te(t), null;
    case 13:
      if (fe(pe), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (he && Ue !== null && t.mode & 1 && !(t.flags & 128)) np(), kr(), t.flags |= 98560, i = !1;
        else if (i = ci(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!i) throw Error(V(318));
            if (i = t.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(V(317));
            i[Et] = t;
          } else kr(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          Te(t), i = !1;
        } else at !== null && (Du(at), at = null), i = !0;
        if (!i) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || pe.current & 1 ? Se === 0 && (Se = 3) : Fa())), t.updateQueue !== null && (t.flags |= 4), Te(t), null);
    case 4:
      return Er(), zu(e, t), e === null && So(t.stateNode.containerInfo), Te(t), null;
    case 10:
      return Ea(t.type._context), Te(t), null;
    case 17:
      return Fe(t.type) && Zi(), Te(t), null;
    case 19:
      if (fe(pe), i = t.memoizedState, i === null) return Te(t), null;
      if (r = (t.flags & 128) !== 0, l = i.rendering, l === null) if (r) Xr(i, !1);
      else {
        if (Se !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = ol(e), l !== null) {
            for (t.flags |= 128, Xr(i, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) i = n, e = r, i.flags &= 14680066, l = i.alternate, l === null ? (i.childLanes = 0, i.lanes = e, i.child = null, i.subtreeFlags = 0, i.memoizedProps = null, i.memoizedState = null, i.updateQueue = null, i.dependencies = null, i.stateNode = null) : (i.childLanes = l.childLanes, i.lanes = l.lanes, i.child = l.child, i.subtreeFlags = 0, i.deletions = null, i.memoizedProps = l.memoizedProps, i.memoizedState = l.memoizedState, i.updateQueue = l.updateQueue, i.type = l.type, e = l.dependencies, i.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return ae(pe, pe.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        i.tail !== null && we() > Nr && (t.flags |= 128, r = !0, Xr(i, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = ol(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), Xr(i, !0), i.tail === null && i.tailMode === "hidden" && !l.alternate && !he) return Te(t), null;
        } else 2 * we() - i.renderingStartTime > Nr && n !== 1073741824 && (t.flags |= 128, r = !0, Xr(i, !1), t.lanes = 4194304);
        i.isBackwards ? (l.sibling = t.child, t.child = l) : (n = i.last, n !== null ? n.sibling = l : t.child = l, i.last = l);
      }
      return i.tail !== null ? (t = i.tail, i.rendering = t, i.tail = t.sibling, i.renderingStartTime = we(), t.sibling = null, n = pe.current, ae(pe, r ? n & 1 | 2 : n & 1), t) : (Te(t), null);
    case 22:
    case 23:
      return Ha(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? Be & 1073741824 && (Te(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : Te(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(V(156, t.tag));
}
function pw(e, t) {
  switch (xa(t), t.tag) {
    case 1:
      return Fe(t.type) && Zi(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Er(), fe(He), fe($e), Pa(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return za(t), null;
    case 13:
      if (fe(pe), e = t.memoizedState, e !== null && e.dehydrated !== null) {
        if (t.alternate === null) throw Error(V(340));
        kr();
      }
      return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 19:
      return fe(pe), null;
    case 4:
      return Er(), null;
    case 10:
      return Ea(t.type._context), null;
    case 22:
    case 23:
      return Ha(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var hi = !1, be = !1, gw = typeof WeakSet == "function" ? WeakSet : Set, U = null;
function sr(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    ve(e, t, r);
  }
  else n.current = null;
}
function Pu(e, t, n) {
  try {
    n();
  } catch (r) {
    ve(e, t, r);
  }
}
var Sf = !1;
function mw(e, t) {
  if (du = Xi, e = Bh(), va(e)) {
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
        var l = 0, s = -1, u = -1, a = 0, f = 0, d = e, c = null;
        t: for (; ; ) {
          for (var g; d !== n || o !== 0 && d.nodeType !== 3 || (s = l + o), d !== i || r !== 0 && d.nodeType !== 3 || (u = l + r), d.nodeType === 3 && (l += d.nodeValue.length), (g = d.firstChild) !== null; )
            c = d, d = g;
          for (; ; ) {
            if (d === e) break t;
            if (c === n && ++a === o && (s = l), c === i && ++f === r && (u = l), (g = d.nextSibling) !== null) break;
            d = c, c = d.parentNode;
          }
          d = g;
        }
        n = s === -1 || u === -1 ? null : { start: s, end: u };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (hu = { focusedElem: e, selectionRange: n }, Xi = !1, U = t; U !== null; ) if (t = U, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, U = e;
  else for (; U !== null; ) {
    t = U;
    try {
      var y = t.alternate;
      if (t.flags & 1024) switch (t.tag) {
        case 0:
        case 11:
        case 15:
          break;
        case 1:
          if (y !== null) {
            var w = y.memoizedProps, x = y.memoizedState, h = t.stateNode, m = h.getSnapshotBeforeUpdate(t.elementType === t.type ? w : lt(t.type, w), x);
            h.__reactInternalSnapshotBeforeUpdate = m;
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
          throw Error(V(163));
      }
    } catch (v) {
      ve(t, t.return, v);
    }
    if (e = t.sibling, e !== null) {
      e.return = t.return, U = e;
      break;
    }
    U = t.return;
  }
  return y = Sf, Sf = !1, y;
}
function ao(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var o = r = r.next;
    do {
      if ((o.tag & e) === e) {
        var i = o.destroy;
        o.destroy = void 0, i !== void 0 && Pu(t, n, i);
      }
      o = o.next;
    } while (o !== r);
  }
}
function $l(e, t) {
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
function Iu(e) {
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
function jp(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, jp(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[Et], delete t[Co], delete t[mu], delete t[qv], delete t[Jv])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Hp(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function Ef(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Hp(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function Tu(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Ki));
  else if (r !== 4 && (e = e.child, e !== null)) for (Tu(e, t, n), e = e.sibling; e !== null; ) Tu(e, t, n), e = e.sibling;
}
function bu(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (bu(e, t, n), e = e.sibling; e !== null; ) bu(e, t, n), e = e.sibling;
}
var Me = null, st = !1;
function Xt(e, t, n) {
  for (n = n.child; n !== null; ) Fp(e, t, n), n = n.sibling;
}
function Fp(e, t, n) {
  if (Ct && typeof Ct.onCommitFiberUnmount == "function") try {
    Ct.onCommitFiberUnmount(Cl, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      be || sr(n, t);
    case 6:
      var r = Me, o = st;
      Me = null, Xt(e, t, n), Me = r, st = o, Me !== null && (st ? (e = Me, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : Me.removeChild(n.stateNode));
      break;
    case 18:
      Me !== null && (st ? (e = Me, n = n.stateNode, e.nodeType === 8 ? xs(e.parentNode, n) : e.nodeType === 1 && xs(e, n), xo(e)) : xs(Me, n.stateNode));
      break;
    case 4:
      r = Me, o = st, Me = n.stateNode.containerInfo, st = !0, Xt(e, t, n), Me = r, st = o;
      break;
    case 0:
    case 11:
    case 14:
    case 15:
      if (!be && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var i = o, l = i.destroy;
          i = i.tag, l !== void 0 && (i & 2 || i & 4) && Pu(n, t, l), o = o.next;
        } while (o !== r);
      }
      Xt(e, t, n);
      break;
    case 1:
      if (!be && (sr(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
        r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
      } catch (s) {
        ve(n, t, s);
      }
      Xt(e, t, n);
      break;
    case 21:
      Xt(e, t, n);
      break;
    case 22:
      n.mode & 1 ? (be = (r = be) || n.memoizedState !== null, Xt(e, t, n), be = r) : Xt(e, t, n);
      break;
    default:
      Xt(e, t, n);
  }
}
function Cf(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new gw()), t.forEach(function(r) {
      var o = Cw.bind(null, e, r);
      n.has(r) || (n.add(r), r.then(o, o));
    });
  }
}
function it(e, t) {
  var n = t.deletions;
  if (n !== null) for (var r = 0; r < n.length; r++) {
    var o = n[r];
    try {
      var i = e, l = t, s = l;
      e: for (; s !== null; ) {
        switch (s.tag) {
          case 5:
            Me = s.stateNode, st = !1;
            break e;
          case 3:
            Me = s.stateNode.containerInfo, st = !0;
            break e;
          case 4:
            Me = s.stateNode.containerInfo, st = !0;
            break e;
        }
        s = s.return;
      }
      if (Me === null) throw Error(V(160));
      Fp(i, l, o), Me = null, st = !1;
      var u = o.alternate;
      u !== null && (u.return = null), o.return = null;
    } catch (a) {
      ve(o, t, a);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Vp(t, e), t = t.sibling;
}
function Vp(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (it(t, e), _t(e), r & 4) {
        try {
          ao(3, e, e.return), $l(3, e);
        } catch (w) {
          ve(e, e.return, w);
        }
        try {
          ao(5, e, e.return);
        } catch (w) {
          ve(e, e.return, w);
        }
      }
      break;
    case 1:
      it(t, e), _t(e), r & 512 && n !== null && sr(n, n.return);
      break;
    case 5:
      if (it(t, e), _t(e), r & 512 && n !== null && sr(n, n.return), e.flags & 32) {
        var o = e.stateNode;
        try {
          mo(o, "");
        } catch (w) {
          ve(e, e.return, w);
        }
      }
      if (r & 4 && (o = e.stateNode, o != null)) {
        var i = e.memoizedProps, l = n !== null ? n.memoizedProps : i, s = e.type, u = e.updateQueue;
        if (e.updateQueue = null, u !== null) try {
          s === "input" && i.type === "radio" && i.name != null && ch(o, i), nu(s, l);
          var a = nu(s, i);
          for (l = 0; l < u.length; l += 2) {
            var f = u[l], d = u[l + 1];
            f === "style" ? gh(o, d) : f === "dangerouslySetInnerHTML" ? hh(o, d) : f === "children" ? mo(o, d) : ia(o, f, d, a);
          }
          switch (s) {
            case "input":
              Zs(o, i);
              break;
            case "textarea":
              fh(o, i);
              break;
            case "select":
              var c = o._wrapperState.wasMultiple;
              o._wrapperState.wasMultiple = !!i.multiple;
              var g = i.value;
              g != null ? cr(o, !!i.multiple, g, !1) : c !== !!i.multiple && (i.defaultValue != null ? cr(
                o,
                !!i.multiple,
                i.defaultValue,
                !0
              ) : cr(o, !!i.multiple, i.multiple ? [] : "", !1));
          }
          o[Co] = i;
        } catch (w) {
          ve(e, e.return, w);
        }
      }
      break;
    case 6:
      if (it(t, e), _t(e), r & 4) {
        if (e.stateNode === null) throw Error(V(162));
        o = e.stateNode, i = e.memoizedProps;
        try {
          o.nodeValue = i;
        } catch (w) {
          ve(e, e.return, w);
        }
      }
      break;
    case 3:
      if (it(t, e), _t(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
        xo(t.containerInfo);
      } catch (w) {
        ve(e, e.return, w);
      }
      break;
    case 4:
      it(t, e), _t(e);
      break;
    case 13:
      it(t, e), _t(e), o = e.child, o.flags & 8192 && (i = o.memoizedState !== null, o.stateNode.isHidden = i, !i || o.alternate !== null && o.alternate.memoizedState !== null || (Oa = we())), r & 4 && Cf(e);
      break;
    case 22:
      if (f = n !== null && n.memoizedState !== null, e.mode & 1 ? (be = (a = be) || f, it(t, e), be = a) : it(t, e), _t(e), r & 8192) {
        if (a = e.memoizedState !== null, (e.stateNode.isHidden = a) && !f && e.mode & 1) for (U = e, f = e.child; f !== null; ) {
          for (d = U = f; U !== null; ) {
            switch (c = U, g = c.child, c.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                ao(4, c, c.return);
                break;
              case 1:
                sr(c, c.return);
                var y = c.stateNode;
                if (typeof y.componentWillUnmount == "function") {
                  r = c, n = c.return;
                  try {
                    t = r, y.props = t.memoizedProps, y.state = t.memoizedState, y.componentWillUnmount();
                  } catch (w) {
                    ve(r, n, w);
                  }
                }
                break;
              case 5:
                sr(c, c.return);
                break;
              case 22:
                if (c.memoizedState !== null) {
                  Mf(d);
                  continue;
                }
            }
            g !== null ? (g.return = c, U = g) : Mf(d);
          }
          f = f.sibling;
        }
        e: for (f = null, d = e; ; ) {
          if (d.tag === 5) {
            if (f === null) {
              f = d;
              try {
                o = d.stateNode, a ? (i = o.style, typeof i.setProperty == "function" ? i.setProperty("display", "none", "important") : i.display = "none") : (s = d.stateNode, u = d.memoizedProps.style, l = u != null && u.hasOwnProperty("display") ? u.display : null, s.style.display = ph("display", l));
              } catch (w) {
                ve(e, e.return, w);
              }
            }
          } else if (d.tag === 6) {
            if (f === null) try {
              d.stateNode.nodeValue = a ? "" : d.memoizedProps;
            } catch (w) {
              ve(e, e.return, w);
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
      it(t, e), _t(e), r & 4 && Cf(e);
      break;
    case 21:
      break;
    default:
      it(
        t,
        e
      ), _t(e);
  }
}
function _t(e) {
  var t = e.flags;
  if (t & 2) {
    try {
      e: {
        for (var n = e.return; n !== null; ) {
          if (Hp(n)) {
            var r = n;
            break e;
          }
          n = n.return;
        }
        throw Error(V(160));
      }
      switch (r.tag) {
        case 5:
          var o = r.stateNode;
          r.flags & 32 && (mo(o, ""), r.flags &= -33);
          var i = Ef(e);
          bu(e, i, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, s = Ef(e);
          Tu(e, s, l);
          break;
        default:
          throw Error(V(161));
      }
    } catch (u) {
      ve(e, e.return, u);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function yw(e, t, n) {
  U = e, Bp(e);
}
function Bp(e, t, n) {
  for (var r = (e.mode & 1) !== 0; U !== null; ) {
    var o = U, i = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || hi;
      if (!l) {
        var s = o.alternate, u = s !== null && s.memoizedState !== null || be;
        s = hi;
        var a = be;
        if (hi = l, (be = u) && !a) for (U = o; U !== null; ) l = U, u = l.child, l.tag === 22 && l.memoizedState !== null ? zf(o) : u !== null ? (u.return = l, U = u) : zf(o);
        for (; i !== null; ) U = i, Bp(i), i = i.sibling;
        U = o, hi = s, be = a;
      }
      Nf(e);
    } else o.subtreeFlags & 8772 && i !== null ? (i.return = o, U = i) : Nf(e);
  }
}
function Nf(e) {
  for (; U !== null; ) {
    var t = U;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            be || $l(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !be) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : lt(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var i = t.updateQueue;
            i !== null && cf(t, i, r);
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
              cf(t, l, n);
            }
            break;
          case 5:
            var s = t.stateNode;
            if (n === null && t.flags & 4) {
              n = s;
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
                var f = a.memoizedState;
                if (f !== null) {
                  var d = f.dehydrated;
                  d !== null && xo(d);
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
            throw Error(V(163));
        }
        be || t.flags & 512 && Iu(t);
      } catch (c) {
        ve(t, t.return, c);
      }
    }
    if (t === e) {
      U = null;
      break;
    }
    if (n = t.sibling, n !== null) {
      n.return = t.return, U = n;
      break;
    }
    U = t.return;
  }
}
function Mf(e) {
  for (; U !== null; ) {
    var t = U;
    if (t === e) {
      U = null;
      break;
    }
    var n = t.sibling;
    if (n !== null) {
      n.return = t.return, U = n;
      break;
    }
    U = t.return;
  }
}
function zf(e) {
  for (; U !== null; ) {
    var t = U;
    try {
      switch (t.tag) {
        case 0:
        case 11:
        case 15:
          var n = t.return;
          try {
            $l(4, t);
          } catch (u) {
            ve(t, n, u);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var o = t.return;
            try {
              r.componentDidMount();
            } catch (u) {
              ve(t, o, u);
            }
          }
          var i = t.return;
          try {
            Iu(t);
          } catch (u) {
            ve(t, i, u);
          }
          break;
        case 5:
          var l = t.return;
          try {
            Iu(t);
          } catch (u) {
            ve(t, l, u);
          }
      }
    } catch (u) {
      ve(t, t.return, u);
    }
    if (t === e) {
      U = null;
      break;
    }
    var s = t.sibling;
    if (s !== null) {
      s.return = t.return, U = s;
      break;
    }
    U = t.return;
  }
}
var vw = Math.ceil, sl = Yt.ReactCurrentDispatcher, Da = Yt.ReactCurrentOwner, tt = Yt.ReactCurrentBatchConfig, ie = 0, Ne = null, xe = null, ze = 0, Be = 0, ur = vn(0), Se = 0, To = null, jn = 0, Ll = 0, Ra = 0, co = null, Oe = null, Oa = 0, Nr = 1 / 0, Lt = null, ul = !1, $u = null, cn = null, pi = !1, rn = null, al = 0, fo = 0, Lu = null, Li = -1, Ai = 0;
function Ae() {
  return ie & 6 ? we() : Li !== -1 ? Li : Li = we();
}
function fn(e) {
  return e.mode & 1 ? ie & 2 && ze !== 0 ? ze & -ze : tw.transition !== null ? (Ai === 0 && (Ai = Mh()), Ai) : (e = se, e !== 0 || (e = window.event, e = e === void 0 ? 16 : Lh(e.type)), e) : 1;
}
function pt(e, t, n, r) {
  if (50 < fo) throw fo = 0, Lu = null, Error(V(185));
  Vo(e, n, r), (!(ie & 2) || e !== Ne) && (e === Ne && (!(ie & 2) && (Ll |= n), Se === 4 && en(e, ze)), Ve(e, r), n === 1 && ie === 0 && !(t.mode & 1) && (Nr = we() + 500, Il && wn()));
}
function Ve(e, t) {
  var n = e.callbackNode;
  tv(e, t);
  var r = Yi(e, e === Ne ? ze : 0);
  if (r === 0) n !== null && Dc(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Dc(n), t === 1) e.tag === 0 ? ew(Pf.bind(null, e)) : Jh(Pf.bind(null, e)), Kv(function() {
      !(ie & 6) && wn();
    }), n = null;
    else {
      switch (zh(r)) {
        case 1:
          n = ca;
          break;
        case 4:
          n = Ch;
          break;
        case 16:
          n = Ui;
          break;
        case 536870912:
          n = Nh;
          break;
        default:
          n = Ui;
      }
      n = Zp(n, Wp.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Wp(e, t) {
  if (Li = -1, Ai = 0, ie & 6) throw Error(V(327));
  var n = e.callbackNode;
  if (gr() && e.callbackNode !== n) return null;
  var r = Yi(e, e === Ne ? ze : 0);
  if (r === 0) return null;
  if (r & 30 || r & e.expiredLanes || t) t = cl(e, r);
  else {
    t = r;
    var o = ie;
    ie |= 2;
    var i = Yp();
    (Ne !== e || ze !== t) && (Lt = null, Nr = we() + 500, Tn(e, t));
    do
      try {
        _w();
        break;
      } catch (s) {
        Up(e, s);
      }
    while (!0);
    Sa(), sl.current = i, ie = o, xe !== null ? t = 0 : (Ne = null, ze = 0, t = Se);
  }
  if (t !== 0) {
    if (t === 2 && (o = su(e), o !== 0 && (r = o, t = Au(e, o))), t === 1) throw n = To, Tn(e, 0), en(e, r), Ve(e, we()), n;
    if (t === 6) en(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !ww(o) && (t = cl(e, r), t === 2 && (i = su(e), i !== 0 && (r = i, t = Au(e, i))), t === 1)) throw n = To, Tn(e, 0), en(e, r), Ve(e, we()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(V(345));
        case 2:
          Cn(e, Oe, Lt);
          break;
        case 3:
          if (en(e, r), (r & 130023424) === r && (t = Oa + 500 - we(), 10 < t)) {
            if (Yi(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              Ae(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = gu(Cn.bind(null, e, Oe, Lt), t);
            break;
          }
          Cn(e, Oe, Lt);
          break;
        case 4:
          if (en(e, r), (r & 4194240) === r) break;
          for (t = e.eventTimes, o = -1; 0 < r; ) {
            var l = 31 - ht(r);
            i = 1 << l, l = t[l], l > o && (o = l), r &= ~i;
          }
          if (r = o, r = we() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * vw(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = gu(Cn.bind(null, e, Oe, Lt), r);
            break;
          }
          Cn(e, Oe, Lt);
          break;
        case 5:
          Cn(e, Oe, Lt);
          break;
        default:
          throw Error(V(329));
      }
    }
  }
  return Ve(e, we()), e.callbackNode === n ? Wp.bind(null, e) : null;
}
function Au(e, t) {
  var n = co;
  return e.current.memoizedState.isDehydrated && (Tn(e, t).flags |= 256), e = cl(e, t), e !== 2 && (t = Oe, Oe = n, t !== null && Du(t)), e;
}
function Du(e) {
  Oe === null ? Oe = e : Oe.push.apply(Oe, e);
}
function ww(e) {
  for (var t = e; ; ) {
    if (t.flags & 16384) {
      var n = t.updateQueue;
      if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
        var o = n[r], i = o.getSnapshot;
        o = o.value;
        try {
          if (!gt(i(), o)) return !1;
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
function en(e, t) {
  for (t &= ~Ra, t &= ~Ll, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - ht(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function Pf(e) {
  if (ie & 6) throw Error(V(327));
  gr();
  var t = Yi(e, 0);
  if (!(t & 1)) return Ve(e, we()), null;
  var n = cl(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = su(e);
    r !== 0 && (t = r, n = Au(e, r));
  }
  if (n === 1) throw n = To, Tn(e, 0), en(e, t), Ve(e, we()), n;
  if (n === 6) throw Error(V(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, Cn(e, Oe, Lt), Ve(e, we()), null;
}
function ja(e, t) {
  var n = ie;
  ie |= 1;
  try {
    return e(t);
  } finally {
    ie = n, ie === 0 && (Nr = we() + 500, Il && wn());
  }
}
function Hn(e) {
  rn !== null && rn.tag === 0 && !(ie & 6) && gr();
  var t = ie;
  ie |= 1;
  var n = tt.transition, r = se;
  try {
    if (tt.transition = null, se = 1, e) return e();
  } finally {
    se = r, tt.transition = n, ie = t, !(ie & 6) && wn();
  }
}
function Ha() {
  Be = ur.current, fe(ur);
}
function Tn(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, Gv(n)), xe !== null) for (n = xe.return; n !== null; ) {
    var r = n;
    switch (xa(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Zi();
        break;
      case 3:
        Er(), fe(He), fe($e), Pa();
        break;
      case 5:
        za(r);
        break;
      case 4:
        Er();
        break;
      case 13:
        fe(pe);
        break;
      case 19:
        fe(pe);
        break;
      case 10:
        Ea(r.type._context);
        break;
      case 22:
      case 23:
        Ha();
    }
    n = n.return;
  }
  if (Ne = e, xe = e = dn(e.current, null), ze = Be = t, Se = 0, To = null, Ra = Ll = jn = 0, Oe = co = null, zn !== null) {
    for (t = 0; t < zn.length; t++) if (n = zn[t], r = n.interleaved, r !== null) {
      n.interleaved = null;
      var o = r.next, i = n.pending;
      if (i !== null) {
        var l = i.next;
        i.next = o, r.next = l;
      }
      n.pending = r;
    }
    zn = null;
  }
  return e;
}
function Up(e, t) {
  do {
    var n = xe;
    try {
      if (Sa(), Ti.current = ll, il) {
        for (var r = ge.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        il = !1;
      }
      if (On = 0, Ee = ke = ge = null, uo = !1, zo = 0, Da.current = null, n === null || n.return === null) {
        Se = 1, To = t, xe = null;
        break;
      }
      e: {
        var i = e, l = n.return, s = n, u = t;
        if (t = ze, s.flags |= 32768, u !== null && typeof u == "object" && typeof u.then == "function") {
          var a = u, f = s, d = f.tag;
          if (!(f.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var c = f.alternate;
            c ? (f.updateQueue = c.updateQueue, f.memoizedState = c.memoizedState, f.lanes = c.lanes) : (f.updateQueue = null, f.memoizedState = null);
          }
          var g = mf(l);
          if (g !== null) {
            g.flags &= -257, yf(g, l, s, i, t), g.mode & 1 && gf(i, a, t), t = g, u = a;
            var y = t.updateQueue;
            if (y === null) {
              var w = /* @__PURE__ */ new Set();
              w.add(u), t.updateQueue = w;
            } else y.add(u);
            break e;
          } else {
            if (!(t & 1)) {
              gf(i, a, t), Fa();
              break e;
            }
            u = Error(V(426));
          }
        } else if (he && s.mode & 1) {
          var x = mf(l);
          if (x !== null) {
            !(x.flags & 65536) && (x.flags |= 256), yf(x, l, s, i, t), _a(Cr(u, s));
            break e;
          }
        }
        i = u = Cr(u, s), Se !== 4 && (Se = 2), co === null ? co = [i] : co.push(i), i = l;
        do {
          switch (i.tag) {
            case 3:
              i.flags |= 65536, t &= -t, i.lanes |= t;
              var h = zp(i, u, t);
              af(i, h);
              break e;
            case 1:
              s = u;
              var m = i.type, p = i.stateNode;
              if (!(i.flags & 128) && (typeof m.getDerivedStateFromError == "function" || p !== null && typeof p.componentDidCatch == "function" && (cn === null || !cn.has(p)))) {
                i.flags |= 65536, t &= -t, i.lanes |= t;
                var v = Pp(i, s, t);
                af(i, v);
                break e;
              }
          }
          i = i.return;
        } while (i !== null);
      }
      Qp(n);
    } catch (S) {
      t = S, xe === n && n !== null && (xe = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Yp() {
  var e = sl.current;
  return sl.current = ll, e === null ? ll : e;
}
function Fa() {
  (Se === 0 || Se === 3 || Se === 2) && (Se = 4), Ne === null || !(jn & 268435455) && !(Ll & 268435455) || en(Ne, ze);
}
function cl(e, t) {
  var n = ie;
  ie |= 2;
  var r = Yp();
  (Ne !== e || ze !== t) && (Lt = null, Tn(e, t));
  do
    try {
      xw();
      break;
    } catch (o) {
      Up(e, o);
    }
  while (!0);
  if (Sa(), ie = n, sl.current = r, xe !== null) throw Error(V(261));
  return Ne = null, ze = 0, Se;
}
function xw() {
  for (; xe !== null; ) Xp(xe);
}
function _w() {
  for (; xe !== null && !Yy(); ) Xp(xe);
}
function Xp(e) {
  var t = Kp(e.alternate, e, Be);
  e.memoizedProps = e.pendingProps, t === null ? Qp(e) : xe = t, Da.current = null;
}
function Qp(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = pw(n, t), n !== null) {
        n.flags &= 32767, xe = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Se = 6, xe = null;
        return;
      }
    } else if (n = hw(n, t, Be), n !== null) {
      xe = n;
      return;
    }
    if (t = t.sibling, t !== null) {
      xe = t;
      return;
    }
    xe = t = e;
  } while (t !== null);
  Se === 0 && (Se = 5);
}
function Cn(e, t, n) {
  var r = se, o = tt.transition;
  try {
    tt.transition = null, se = 1, kw(e, t, n, r);
  } finally {
    tt.transition = o, se = r;
  }
  return null;
}
function kw(e, t, n, r) {
  do
    gr();
  while (rn !== null);
  if (ie & 6) throw Error(V(327));
  n = e.finishedWork;
  var o = e.finishedLanes;
  if (n === null) return null;
  if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(V(177));
  e.callbackNode = null, e.callbackPriority = 0;
  var i = n.lanes | n.childLanes;
  if (nv(e, i), e === Ne && (xe = Ne = null, ze = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || pi || (pi = !0, Zp(Ui, function() {
    return gr(), null;
  })), i = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || i) {
    i = tt.transition, tt.transition = null;
    var l = se;
    se = 1;
    var s = ie;
    ie |= 4, Da.current = null, mw(e, n), Vp(n, e), Vv(hu), Xi = !!du, hu = du = null, e.current = n, yw(n), Xy(), ie = s, se = l, tt.transition = i;
  } else e.current = n;
  if (pi && (pi = !1, rn = e, al = o), i = e.pendingLanes, i === 0 && (cn = null), Ky(n.stateNode), Ve(e, we()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (ul) throw ul = !1, e = $u, $u = null, e;
  return al & 1 && e.tag !== 0 && gr(), i = e.pendingLanes, i & 1 ? e === Lu ? fo++ : (fo = 0, Lu = e) : fo = 0, wn(), null;
}
function gr() {
  if (rn !== null) {
    var e = zh(al), t = tt.transition, n = se;
    try {
      if (tt.transition = null, se = 16 > e ? 16 : e, rn === null) var r = !1;
      else {
        if (e = rn, rn = null, al = 0, ie & 6) throw Error(V(331));
        var o = ie;
        for (ie |= 4, U = e.current; U !== null; ) {
          var i = U, l = i.child;
          if (U.flags & 16) {
            var s = i.deletions;
            if (s !== null) {
              for (var u = 0; u < s.length; u++) {
                var a = s[u];
                for (U = a; U !== null; ) {
                  var f = U;
                  switch (f.tag) {
                    case 0:
                    case 11:
                    case 15:
                      ao(8, f, i);
                  }
                  var d = f.child;
                  if (d !== null) d.return = f, U = d;
                  else for (; U !== null; ) {
                    f = U;
                    var c = f.sibling, g = f.return;
                    if (jp(f), f === a) {
                      U = null;
                      break;
                    }
                    if (c !== null) {
                      c.return = g, U = c;
                      break;
                    }
                    U = g;
                  }
                }
              }
              var y = i.alternate;
              if (y !== null) {
                var w = y.child;
                if (w !== null) {
                  y.child = null;
                  do {
                    var x = w.sibling;
                    w.sibling = null, w = x;
                  } while (w !== null);
                }
              }
              U = i;
            }
          }
          if (i.subtreeFlags & 2064 && l !== null) l.return = i, U = l;
          else e: for (; U !== null; ) {
            if (i = U, i.flags & 2048) switch (i.tag) {
              case 0:
              case 11:
              case 15:
                ao(9, i, i.return);
            }
            var h = i.sibling;
            if (h !== null) {
              h.return = i.return, U = h;
              break e;
            }
            U = i.return;
          }
        }
        var m = e.current;
        for (U = m; U !== null; ) {
          l = U;
          var p = l.child;
          if (l.subtreeFlags & 2064 && p !== null) p.return = l, U = p;
          else e: for (l = m; U !== null; ) {
            if (s = U, s.flags & 2048) try {
              switch (s.tag) {
                case 0:
                case 11:
                case 15:
                  $l(9, s);
              }
            } catch (S) {
              ve(s, s.return, S);
            }
            if (s === l) {
              U = null;
              break e;
            }
            var v = s.sibling;
            if (v !== null) {
              v.return = s.return, U = v;
              break e;
            }
            U = s.return;
          }
        }
        if (ie = o, wn(), Ct && typeof Ct.onPostCommitFiberRoot == "function") try {
          Ct.onPostCommitFiberRoot(Cl, e);
        } catch {
        }
        r = !0;
      }
      return r;
    } finally {
      se = n, tt.transition = t;
    }
  }
  return !1;
}
function If(e, t, n) {
  t = Cr(n, t), t = zp(e, t, 1), e = an(e, t, 1), t = Ae(), e !== null && (Vo(e, 1, t), Ve(e, t));
}
function ve(e, t, n) {
  if (e.tag === 3) If(e, e, n);
  else for (; t !== null; ) {
    if (t.tag === 3) {
      If(t, e, n);
      break;
    } else if (t.tag === 1) {
      var r = t.stateNode;
      if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (cn === null || !cn.has(r))) {
        e = Cr(n, e), e = Pp(t, e, 1), t = an(t, e, 1), e = Ae(), t !== null && (Vo(t, 1, e), Ve(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function Sw(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = Ae(), e.pingedLanes |= e.suspendedLanes & n, Ne === e && (ze & n) === n && (Se === 4 || Se === 3 && (ze & 130023424) === ze && 500 > we() - Oa ? Tn(e, 0) : Ra |= n), Ve(e, t);
}
function Gp(e, t) {
  t === 0 && (e.mode & 1 ? (t = oi, oi <<= 1, !(oi & 130023424) && (oi = 4194304)) : t = 1);
  var n = Ae();
  e = Bt(e, t), e !== null && (Vo(e, t, n), Ve(e, n));
}
function Ew(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), Gp(e, n);
}
function Cw(e, t) {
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
      throw Error(V(314));
  }
  r !== null && r.delete(t), Gp(e, n);
}
var Kp;
Kp = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || He.current) je = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return je = !1, dw(e, t, n);
    je = !!(e.flags & 131072);
  }
  else je = !1, he && t.flags & 1048576 && ep(t, el, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      $i(e, t), e = t.pendingProps;
      var o = _r(t, $e.current);
      pr(t, n), o = Ta(null, t, r, e, o, n);
      var i = ba();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, Fe(r) ? (i = !0, qi(t)) : i = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Na(t), o.updater = bl, t.stateNode = o, o._reactInternals = t, ku(t, r, e, n), t = Cu(null, t, r, !0, i, n)) : (t.tag = 0, he && i && wa(t), Le(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch ($i(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = Mw(r), e = lt(r, e), o) {
          case 0:
            t = Eu(null, t, r, e, n);
            break e;
          case 1:
            t = xf(null, t, r, e, n);
            break e;
          case 11:
            t = vf(null, t, r, e, n);
            break e;
          case 14:
            t = wf(null, t, r, lt(r.type, e), n);
            break e;
        }
        throw Error(V(
          306,
          r,
          ""
        ));
      }
      return t;
    case 0:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), Eu(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), xf(e, t, r, o, n);
    case 3:
      e: {
        if ($p(t), e === null) throw Error(V(387));
        r = t.pendingProps, i = t.memoizedState, o = i.element, lp(e, t), rl(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, i.isDehydrated) if (i = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
          o = Cr(Error(V(423)), t), t = _f(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Cr(Error(V(424)), t), t = _f(e, t, r, n, o);
          break e;
        } else for (Ue = un(t.stateNode.containerInfo.firstChild), Ye = t, he = !0, at = null, n = op(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
        else {
          if (kr(), r === o) {
            t = Wt(e, t, n);
            break e;
          }
          Le(e, t, r, n);
        }
        t = t.child;
      }
      return t;
    case 5:
      return sp(t), e === null && wu(t), r = t.type, o = t.pendingProps, i = e !== null ? e.memoizedProps : null, l = o.children, pu(r, o) ? l = null : i !== null && pu(r, i) && (t.flags |= 32), bp(e, t), Le(e, t, l, n), t.child;
    case 6:
      return e === null && wu(t), null;
    case 13:
      return Lp(e, t, n);
    case 4:
      return Ma(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Sr(t, null, r, n) : Le(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), vf(e, t, r, o, n);
    case 7:
      return Le(e, t, t.pendingProps, n), t.child;
    case 8:
      return Le(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return Le(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, i = t.memoizedProps, l = o.value, ae(tl, r._currentValue), r._currentValue = l, i !== null) if (gt(i.value, l)) {
          if (i.children === o.children && !He.current) {
            t = Wt(e, t, n);
            break e;
          }
        } else for (i = t.child, i !== null && (i.return = t); i !== null; ) {
          var s = i.dependencies;
          if (s !== null) {
            l = i.child;
            for (var u = s.firstContext; u !== null; ) {
              if (u.context === r) {
                if (i.tag === 1) {
                  u = Ht(-1, n & -n), u.tag = 2;
                  var a = i.updateQueue;
                  if (a !== null) {
                    a = a.shared;
                    var f = a.pending;
                    f === null ? u.next = u : (u.next = f.next, f.next = u), a.pending = u;
                  }
                }
                i.lanes |= n, u = i.alternate, u !== null && (u.lanes |= n), xu(
                  i.return,
                  n,
                  t
                ), s.lanes |= n;
                break;
              }
              u = u.next;
            }
          } else if (i.tag === 10) l = i.type === t.type ? null : i.child;
          else if (i.tag === 18) {
            if (l = i.return, l === null) throw Error(V(341));
            l.lanes |= n, s = l.alternate, s !== null && (s.lanes |= n), xu(l, n, t), l = i.sibling;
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
        Le(e, t, o.children, n), t = t.child;
      }
      return t;
    case 9:
      return o = t.type, r = t.pendingProps.children, pr(t, n), o = nt(o), r = r(o), t.flags |= 1, Le(e, t, r, n), t.child;
    case 14:
      return r = t.type, o = lt(r, t.pendingProps), o = lt(r.type, o), wf(e, t, r, o, n);
    case 15:
      return Ip(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), $i(e, t), t.tag = 1, Fe(r) ? (e = !0, qi(t)) : e = !1, pr(t, n), Mp(t, r, o), ku(t, r, o, n), Cu(null, t, r, !0, e, n);
    case 19:
      return Ap(e, t, n);
    case 22:
      return Tp(e, t, n);
  }
  throw Error(V(156, t.tag));
};
function Zp(e, t) {
  return Eh(e, t);
}
function Nw(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function et(e, t, n, r) {
  return new Nw(e, t, n, r);
}
function Va(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Mw(e) {
  if (typeof e == "function") return Va(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === sa) return 11;
    if (e === ua) return 14;
  }
  return 2;
}
function dn(e, t) {
  var n = e.alternate;
  return n === null ? (n = et(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Di(e, t, n, r, o, i) {
  var l = 2;
  if (r = e, typeof e == "function") Va(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case qn:
      return bn(n.children, o, i, t);
    case la:
      l = 8, o |= 8;
      break;
    case Ys:
      return e = et(12, n, t, o | 2), e.elementType = Ys, e.lanes = i, e;
    case Xs:
      return e = et(13, n, t, o), e.elementType = Xs, e.lanes = i, e;
    case Qs:
      return e = et(19, n, t, o), e.elementType = Qs, e.lanes = i, e;
    case sh:
      return Al(n, o, i, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case ih:
          l = 10;
          break e;
        case lh:
          l = 9;
          break e;
        case sa:
          l = 11;
          break e;
        case ua:
          l = 14;
          break e;
        case Kt:
          l = 16, r = null;
          break e;
      }
      throw Error(V(130, e == null ? e : typeof e, ""));
  }
  return t = et(l, n, t, o), t.elementType = e, t.type = r, t.lanes = i, t;
}
function bn(e, t, n, r) {
  return e = et(7, e, r, t), e.lanes = n, e;
}
function Al(e, t, n, r) {
  return e = et(22, e, r, t), e.elementType = sh, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function zs(e, t, n) {
  return e = et(6, e, null, t), e.lanes = n, e;
}
function Ps(e, t, n) {
  return t = et(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function zw(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = as(0), this.expirationTimes = as(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = as(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function Ba(e, t, n, r, o, i, l, s, u) {
  return e = new zw(e, t, n, s, u), t === 1 ? (t = 1, i === !0 && (t |= 8)) : t = 0, i = et(3, null, null, t), e.current = i, i.stateNode = e, i.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Na(i), e;
}
function Pw(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: Zn, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function qp(e) {
  if (!e) return gn;
  e = e._reactInternals;
  e: {
    if (Qn(e) !== e || e.tag !== 1) throw Error(V(170));
    var t = e;
    do {
      switch (t.tag) {
        case 3:
          t = t.stateNode.context;
          break e;
        case 1:
          if (Fe(t.type)) {
            t = t.stateNode.__reactInternalMemoizedMergedChildContext;
            break e;
          }
      }
      t = t.return;
    } while (t !== null);
    throw Error(V(171));
  }
  if (e.tag === 1) {
    var n = e.type;
    if (Fe(n)) return qh(e, n, t);
  }
  return t;
}
function Jp(e, t, n, r, o, i, l, s, u) {
  return e = Ba(n, r, !0, e, o, i, l, s, u), e.context = qp(null), n = e.current, r = Ae(), o = fn(n), i = Ht(r, o), i.callback = t ?? null, an(n, i, o), e.current.lanes = o, Vo(e, o, r), Ve(e, r), e;
}
function Dl(e, t, n, r) {
  var o = t.current, i = Ae(), l = fn(o);
  return n = qp(n), t.context === null ? t.context = n : t.pendingContext = n, t = Ht(i, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = an(o, t, l), e !== null && (pt(e, o, l, i), Ii(e, o, l)), l;
}
function fl(e) {
  if (e = e.current, !e.child) return null;
  switch (e.child.tag) {
    case 5:
      return e.child.stateNode;
    default:
      return e.child.stateNode;
  }
}
function Tf(e, t) {
  if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
    var n = e.retryLane;
    e.retryLane = n !== 0 && n < t ? n : t;
  }
}
function Wa(e, t) {
  Tf(e, t), (e = e.alternate) && Tf(e, t);
}
function Iw() {
  return null;
}
var eg = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function Ua(e) {
  this._internalRoot = e;
}
Rl.prototype.render = Ua.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(V(409));
  Dl(e, t, null, null);
};
Rl.prototype.unmount = Ua.prototype.unmount = function() {
  var e = this._internalRoot;
  if (e !== null) {
    this._internalRoot = null;
    var t = e.containerInfo;
    Hn(function() {
      Dl(null, e, null, null);
    }), t[Vt] = null;
  }
};
function Rl(e) {
  this._internalRoot = e;
}
Rl.prototype.unstable_scheduleHydration = function(e) {
  if (e) {
    var t = Th();
    e = { blockedOn: null, target: e, priority: t };
    for (var n = 0; n < Jt.length && t !== 0 && t < Jt[n].priority; n++) ;
    Jt.splice(n, 0, e), n === 0 && $h(e);
  }
};
function Ya(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ol(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function bf() {
}
function Tw(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var i = r;
      r = function() {
        var a = fl(l);
        i.call(a);
      };
    }
    var l = Jp(t, r, e, 0, null, !1, !1, "", bf);
    return e._reactRootContainer = l, e[Vt] = l.current, So(e.nodeType === 8 ? e.parentNode : e), Hn(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var s = r;
    r = function() {
      var a = fl(u);
      s.call(a);
    };
  }
  var u = Ba(e, 0, !1, null, null, !1, !1, "", bf);
  return e._reactRootContainer = u, e[Vt] = u.current, So(e.nodeType === 8 ? e.parentNode : e), Hn(function() {
    Dl(t, u, n, r);
  }), u;
}
function jl(e, t, n, r, o) {
  var i = n._reactRootContainer;
  if (i) {
    var l = i;
    if (typeof o == "function") {
      var s = o;
      o = function() {
        var u = fl(l);
        s.call(u);
      };
    }
    Dl(t, l, e, o);
  } else l = Tw(n, t, e, o, r);
  return fl(l);
}
Ph = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = Jr(t.pendingLanes);
        n !== 0 && (fa(t, n | 1), Ve(t, we()), !(ie & 6) && (Nr = we() + 500, wn()));
      }
      break;
    case 13:
      Hn(function() {
        var r = Bt(e, 1);
        if (r !== null) {
          var o = Ae();
          pt(r, e, 1, o);
        }
      }), Wa(e, 1);
  }
};
da = function(e) {
  if (e.tag === 13) {
    var t = Bt(e, 134217728);
    if (t !== null) {
      var n = Ae();
      pt(t, e, 134217728, n);
    }
    Wa(e, 134217728);
  }
};
Ih = function(e) {
  if (e.tag === 13) {
    var t = fn(e), n = Bt(e, t);
    if (n !== null) {
      var r = Ae();
      pt(n, e, t, r);
    }
    Wa(e, t);
  }
};
Th = function() {
  return se;
};
bh = function(e, t) {
  var n = se;
  try {
    return se = e, t();
  } finally {
    se = n;
  }
};
ou = function(e, t, n) {
  switch (t) {
    case "input":
      if (Zs(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Pl(r);
            if (!o) throw Error(V(90));
            ah(r), Zs(r, o);
          }
        }
      }
      break;
    case "textarea":
      fh(e, n);
      break;
    case "select":
      t = n.value, t != null && cr(e, !!n.multiple, t, !1);
  }
};
vh = ja;
wh = Hn;
var bw = { usingClientEntryPoint: !1, Events: [Wo, nr, Pl, mh, yh, ja] }, Qr = { findFiberByHostInstance: Mn, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, $w = { bundleType: Qr.bundleType, version: Qr.version, rendererPackageName: Qr.rendererPackageName, rendererConfig: Qr.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Yt.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = kh(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: Qr.findFiberByHostInstance || Iw, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var gi = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!gi.isDisabled && gi.supportsFiber) try {
    Cl = gi.inject($w), Ct = gi;
  } catch {
  }
}
Ge.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = bw;
Ge.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!Ya(t)) throw Error(V(200));
  return Pw(e, t, null, n);
};
Ge.createRoot = function(e, t) {
  if (!Ya(e)) throw Error(V(299));
  var n = !1, r = "", o = eg;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = Ba(e, 1, !1, null, null, n, !1, r, o), e[Vt] = t.current, So(e.nodeType === 8 ? e.parentNode : e), new Ua(t);
};
Ge.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(V(188)) : (e = Object.keys(e).join(","), Error(V(268, e)));
  return e = kh(t), e = e === null ? null : e.stateNode, e;
};
Ge.flushSync = function(e) {
  return Hn(e);
};
Ge.hydrate = function(e, t, n) {
  if (!Ol(t)) throw Error(V(200));
  return jl(null, e, t, !0, n);
};
Ge.hydrateRoot = function(e, t, n) {
  if (!Ya(e)) throw Error(V(405));
  var r = n != null && n.hydratedSources || null, o = !1, i = "", l = eg;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (i = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = Jp(t, null, e, 1, n ?? null, o, !1, i, l), e[Vt] = t.current, So(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
    n,
    o
  );
  return new Rl(t);
};
Ge.render = function(e, t, n) {
  if (!Ol(t)) throw Error(V(200));
  return jl(null, e, t, !1, n);
};
Ge.unmountComponentAtNode = function(e) {
  if (!Ol(e)) throw Error(V(40));
  return e._reactRootContainer ? (Hn(function() {
    jl(null, null, e, !1, function() {
      e._reactRootContainer = null, e[Vt] = null;
    });
  }), !0) : !1;
};
Ge.unstable_batchedUpdates = ja;
Ge.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ol(n)) throw Error(V(200));
  if (e == null || e._reactInternals === void 0) throw Error(V(38));
  return jl(e, t, n, !1, r);
};
Ge.version = "18.3.1-next-f1338f8080-20240426";
function tg() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(tg);
    } catch (e) {
      console.error(e);
    }
}
tg(), th.exports = Ge;
var Lw = th.exports, ng, $f = Lw;
ng = $f.createRoot, $f.hydrateRoot;
function _e(e) {
  if (typeof e == "string" || typeof e == "number") return "" + e;
  let t = "";
  if (Array.isArray(e))
    for (let n = 0, r; n < e.length; n++)
      (r = _e(e[n])) !== "" && (t += (t && " ") + r);
  else
    for (let n in e)
      e[n] && (t += (t && " ") + n);
  return t;
}
var Aw = { value: () => {
} };
function Hl() {
  for (var e = 0, t = arguments.length, n = {}, r; e < t; ++e) {
    if (!(r = arguments[e] + "") || r in n || /[\s.]/.test(r)) throw new Error("illegal type: " + r);
    n[r] = [];
  }
  return new Ri(n);
}
function Ri(e) {
  this._ = e;
}
function Dw(e, t) {
  return e.trim().split(/^|\s+/).map(function(n) {
    var r = "", o = n.indexOf(".");
    if (o >= 0 && (r = n.slice(o + 1), n = n.slice(0, o)), n && !t.hasOwnProperty(n)) throw new Error("unknown type: " + n);
    return { type: n, name: r };
  });
}
Ri.prototype = Hl.prototype = {
  constructor: Ri,
  on: function(e, t) {
    var n = this._, r = Dw(e + "", n), o, i = -1, l = r.length;
    if (arguments.length < 2) {
      for (; ++i < l; ) if ((o = (e = r[i]).type) && (o = Rw(n[o], e.name))) return o;
      return;
    }
    if (t != null && typeof t != "function") throw new Error("invalid callback: " + t);
    for (; ++i < l; )
      if (o = (e = r[i]).type) n[o] = Lf(n[o], e.name, t);
      else if (t == null) for (o in n) n[o] = Lf(n[o], e.name, null);
    return this;
  },
  copy: function() {
    var e = {}, t = this._;
    for (var n in t) e[n] = t[n].slice();
    return new Ri(e);
  },
  call: function(e, t) {
    if ((o = arguments.length - 2) > 0) for (var n = new Array(o), r = 0, o, i; r < o; ++r) n[r] = arguments[r + 2];
    if (!this._.hasOwnProperty(e)) throw new Error("unknown type: " + e);
    for (i = this._[e], r = 0, o = i.length; r < o; ++r) i[r].value.apply(t, n);
  },
  apply: function(e, t, n) {
    if (!this._.hasOwnProperty(e)) throw new Error("unknown type: " + e);
    for (var r = this._[e], o = 0, i = r.length; o < i; ++o) r[o].value.apply(t, n);
  }
};
function Rw(e, t) {
  for (var n = 0, r = e.length, o; n < r; ++n)
    if ((o = e[n]).name === t)
      return o.value;
}
function Lf(e, t, n) {
  for (var r = 0, o = e.length; r < o; ++r)
    if (e[r].name === t) {
      e[r] = Aw, e = e.slice(0, r).concat(e.slice(r + 1));
      break;
    }
  return n != null && e.push({ name: t, value: n }), e;
}
var Ru = "http://www.w3.org/1999/xhtml", Af = {
  svg: "http://www.w3.org/2000/svg",
  xhtml: Ru,
  xlink: "http://www.w3.org/1999/xlink",
  xml: "http://www.w3.org/XML/1998/namespace",
  xmlns: "http://www.w3.org/2000/xmlns/"
};
function Fl(e) {
  var t = e += "", n = t.indexOf(":");
  return n >= 0 && (t = e.slice(0, n)) !== "xmlns" && (e = e.slice(n + 1)), Af.hasOwnProperty(t) ? { space: Af[t], local: e } : e;
}
function Ow(e) {
  return function() {
    var t = this.ownerDocument, n = this.namespaceURI;
    return n === Ru && t.documentElement.namespaceURI === Ru ? t.createElement(e) : t.createElementNS(n, e);
  };
}
function jw(e) {
  return function() {
    return this.ownerDocument.createElementNS(e.space, e.local);
  };
}
function rg(e) {
  var t = Fl(e);
  return (t.local ? jw : Ow)(t);
}
function Hw() {
}
function Xa(e) {
  return e == null ? Hw : function() {
    return this.querySelector(e);
  };
}
function Fw(e) {
  typeof e != "function" && (e = Xa(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = new Array(l), u, a, f = 0; f < l; ++f)
      (u = i[f]) && (a = e.call(u, u.__data__, f, i)) && ("__data__" in u && (a.__data__ = u.__data__), s[f] = a);
  return new Qe(r, this._parents);
}
function Vw(e) {
  return e == null ? [] : Array.isArray(e) ? e : Array.from(e);
}
function Bw() {
  return [];
}
function og(e) {
  return e == null ? Bw : function() {
    return this.querySelectorAll(e);
  };
}
function Ww(e) {
  return function() {
    return Vw(e.apply(this, arguments));
  };
}
function Uw(e) {
  typeof e == "function" ? e = Ww(e) : e = og(e);
  for (var t = this._groups, n = t.length, r = [], o = [], i = 0; i < n; ++i)
    for (var l = t[i], s = l.length, u, a = 0; a < s; ++a)
      (u = l[a]) && (r.push(e.call(u, u.__data__, a, l)), o.push(u));
  return new Qe(r, o);
}
function ig(e) {
  return function() {
    return this.matches(e);
  };
}
function lg(e) {
  return function(t) {
    return t.matches(e);
  };
}
var Yw = Array.prototype.find;
function Xw(e) {
  return function() {
    return Yw.call(this.children, e);
  };
}
function Qw() {
  return this.firstElementChild;
}
function Gw(e) {
  return this.select(e == null ? Qw : Xw(typeof e == "function" ? e : lg(e)));
}
var Kw = Array.prototype.filter;
function Zw() {
  return Array.from(this.children);
}
function qw(e) {
  return function() {
    return Kw.call(this.children, e);
  };
}
function Jw(e) {
  return this.selectAll(e == null ? Zw : qw(typeof e == "function" ? e : lg(e)));
}
function ex(e) {
  typeof e != "function" && (e = ig(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = [], u, a = 0; a < l; ++a)
      (u = i[a]) && e.call(u, u.__data__, a, i) && s.push(u);
  return new Qe(r, this._parents);
}
function sg(e) {
  return new Array(e.length);
}
function tx() {
  return new Qe(this._enter || this._groups.map(sg), this._parents);
}
function dl(e, t) {
  this.ownerDocument = e.ownerDocument, this.namespaceURI = e.namespaceURI, this._next = null, this._parent = e, this.__data__ = t;
}
dl.prototype = {
  constructor: dl,
  appendChild: function(e) {
    return this._parent.insertBefore(e, this._next);
  },
  insertBefore: function(e, t) {
    return this._parent.insertBefore(e, t);
  },
  querySelector: function(e) {
    return this._parent.querySelector(e);
  },
  querySelectorAll: function(e) {
    return this._parent.querySelectorAll(e);
  }
};
function nx(e) {
  return function() {
    return e;
  };
}
function rx(e, t, n, r, o, i) {
  for (var l = 0, s, u = t.length, a = i.length; l < a; ++l)
    (s = t[l]) ? (s.__data__ = i[l], r[l] = s) : n[l] = new dl(e, i[l]);
  for (; l < u; ++l)
    (s = t[l]) && (o[l] = s);
}
function ox(e, t, n, r, o, i, l) {
  var s, u, a = /* @__PURE__ */ new Map(), f = t.length, d = i.length, c = new Array(f), g;
  for (s = 0; s < f; ++s)
    (u = t[s]) && (c[s] = g = l.call(u, u.__data__, s, t) + "", a.has(g) ? o[s] = u : a.set(g, u));
  for (s = 0; s < d; ++s)
    g = l.call(e, i[s], s, i) + "", (u = a.get(g)) ? (r[s] = u, u.__data__ = i[s], a.delete(g)) : n[s] = new dl(e, i[s]);
  for (s = 0; s < f; ++s)
    (u = t[s]) && a.get(c[s]) === u && (o[s] = u);
}
function ix(e) {
  return e.__data__;
}
function lx(e, t) {
  if (!arguments.length) return Array.from(this, ix);
  var n = t ? ox : rx, r = this._parents, o = this._groups;
  typeof e != "function" && (e = nx(e));
  for (var i = o.length, l = new Array(i), s = new Array(i), u = new Array(i), a = 0; a < i; ++a) {
    var f = r[a], d = o[a], c = d.length, g = sx(e.call(f, f && f.__data__, a, r)), y = g.length, w = s[a] = new Array(y), x = l[a] = new Array(y), h = u[a] = new Array(c);
    n(f, d, w, x, h, g, t);
    for (var m = 0, p = 0, v, S; m < y; ++m)
      if (v = w[m]) {
        for (m >= p && (p = m + 1); !(S = x[p]) && ++p < y; ) ;
        v._next = S || null;
      }
  }
  return l = new Qe(l, r), l._enter = s, l._exit = u, l;
}
function sx(e) {
  return typeof e == "object" && "length" in e ? e : Array.from(e);
}
function ux() {
  return new Qe(this._exit || this._groups.map(sg), this._parents);
}
function ax(e, t, n) {
  var r = this.enter(), o = this, i = this.exit();
  return typeof e == "function" ? (r = e(r), r && (r = r.selection())) : r = r.append(e + ""), t != null && (o = t(o), o && (o = o.selection())), n == null ? i.remove() : n(i), r && o ? r.merge(o).order() : o;
}
function cx(e) {
  for (var t = e.selection ? e.selection() : e, n = this._groups, r = t._groups, o = n.length, i = r.length, l = Math.min(o, i), s = new Array(o), u = 0; u < l; ++u)
    for (var a = n[u], f = r[u], d = a.length, c = s[u] = new Array(d), g, y = 0; y < d; ++y)
      (g = a[y] || f[y]) && (c[y] = g);
  for (; u < o; ++u)
    s[u] = n[u];
  return new Qe(s, this._parents);
}
function fx() {
  for (var e = this._groups, t = -1, n = e.length; ++t < n; )
    for (var r = e[t], o = r.length - 1, i = r[o], l; --o >= 0; )
      (l = r[o]) && (i && l.compareDocumentPosition(i) ^ 4 && i.parentNode.insertBefore(l, i), i = l);
  return this;
}
function dx(e) {
  e || (e = hx);
  function t(d, c) {
    return d && c ? e(d.__data__, c.__data__) : !d - !c;
  }
  for (var n = this._groups, r = n.length, o = new Array(r), i = 0; i < r; ++i) {
    for (var l = n[i], s = l.length, u = o[i] = new Array(s), a, f = 0; f < s; ++f)
      (a = l[f]) && (u[f] = a);
    u.sort(t);
  }
  return new Qe(o, this._parents).order();
}
function hx(e, t) {
  return e < t ? -1 : e > t ? 1 : e >= t ? 0 : NaN;
}
function px() {
  var e = arguments[0];
  return arguments[0] = this, e.apply(null, arguments), this;
}
function gx() {
  return Array.from(this);
}
function mx() {
  for (var e = this._groups, t = 0, n = e.length; t < n; ++t)
    for (var r = e[t], o = 0, i = r.length; o < i; ++o) {
      var l = r[o];
      if (l) return l;
    }
  return null;
}
function yx() {
  let e = 0;
  for (const t of this) ++e;
  return e;
}
function vx() {
  return !this.node();
}
function wx(e) {
  for (var t = this._groups, n = 0, r = t.length; n < r; ++n)
    for (var o = t[n], i = 0, l = o.length, s; i < l; ++i)
      (s = o[i]) && e.call(s, s.__data__, i, o);
  return this;
}
function xx(e) {
  return function() {
    this.removeAttribute(e);
  };
}
function _x(e) {
  return function() {
    this.removeAttributeNS(e.space, e.local);
  };
}
function kx(e, t) {
  return function() {
    this.setAttribute(e, t);
  };
}
function Sx(e, t) {
  return function() {
    this.setAttributeNS(e.space, e.local, t);
  };
}
function Ex(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? this.removeAttribute(e) : this.setAttribute(e, n);
  };
}
function Cx(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? this.removeAttributeNS(e.space, e.local) : this.setAttributeNS(e.space, e.local, n);
  };
}
function Nx(e, t) {
  var n = Fl(e);
  if (arguments.length < 2) {
    var r = this.node();
    return n.local ? r.getAttributeNS(n.space, n.local) : r.getAttribute(n);
  }
  return this.each((t == null ? n.local ? _x : xx : typeof t == "function" ? n.local ? Cx : Ex : n.local ? Sx : kx)(n, t));
}
function ug(e) {
  return e.ownerDocument && e.ownerDocument.defaultView || e.document && e || e.defaultView;
}
function Mx(e) {
  return function() {
    this.style.removeProperty(e);
  };
}
function zx(e, t, n) {
  return function() {
    this.style.setProperty(e, t, n);
  };
}
function Px(e, t, n) {
  return function() {
    var r = t.apply(this, arguments);
    r == null ? this.style.removeProperty(e) : this.style.setProperty(e, r, n);
  };
}
function Ix(e, t, n) {
  return arguments.length > 1 ? this.each((t == null ? Mx : typeof t == "function" ? Px : zx)(e, t, n ?? "")) : Mr(this.node(), e);
}
function Mr(e, t) {
  return e.style.getPropertyValue(t) || ug(e).getComputedStyle(e, null).getPropertyValue(t);
}
function Tx(e) {
  return function() {
    delete this[e];
  };
}
function bx(e, t) {
  return function() {
    this[e] = t;
  };
}
function $x(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? delete this[e] : this[e] = n;
  };
}
function Lx(e, t) {
  return arguments.length > 1 ? this.each((t == null ? Tx : typeof t == "function" ? $x : bx)(e, t)) : this.node()[e];
}
function ag(e) {
  return e.trim().split(/^|\s+/);
}
function Qa(e) {
  return e.classList || new cg(e);
}
function cg(e) {
  this._node = e, this._names = ag(e.getAttribute("class") || "");
}
cg.prototype = {
  add: function(e) {
    var t = this._names.indexOf(e);
    t < 0 && (this._names.push(e), this._node.setAttribute("class", this._names.join(" ")));
  },
  remove: function(e) {
    var t = this._names.indexOf(e);
    t >= 0 && (this._names.splice(t, 1), this._node.setAttribute("class", this._names.join(" ")));
  },
  contains: function(e) {
    return this._names.indexOf(e) >= 0;
  }
};
function fg(e, t) {
  for (var n = Qa(e), r = -1, o = t.length; ++r < o; ) n.add(t[r]);
}
function dg(e, t) {
  for (var n = Qa(e), r = -1, o = t.length; ++r < o; ) n.remove(t[r]);
}
function Ax(e) {
  return function() {
    fg(this, e);
  };
}
function Dx(e) {
  return function() {
    dg(this, e);
  };
}
function Rx(e, t) {
  return function() {
    (t.apply(this, arguments) ? fg : dg)(this, e);
  };
}
function Ox(e, t) {
  var n = ag(e + "");
  if (arguments.length < 2) {
    for (var r = Qa(this.node()), o = -1, i = n.length; ++o < i; ) if (!r.contains(n[o])) return !1;
    return !0;
  }
  return this.each((typeof t == "function" ? Rx : t ? Ax : Dx)(n, t));
}
function jx() {
  this.textContent = "";
}
function Hx(e) {
  return function() {
    this.textContent = e;
  };
}
function Fx(e) {
  return function() {
    var t = e.apply(this, arguments);
    this.textContent = t ?? "";
  };
}
function Vx(e) {
  return arguments.length ? this.each(e == null ? jx : (typeof e == "function" ? Fx : Hx)(e)) : this.node().textContent;
}
function Bx() {
  this.innerHTML = "";
}
function Wx(e) {
  return function() {
    this.innerHTML = e;
  };
}
function Ux(e) {
  return function() {
    var t = e.apply(this, arguments);
    this.innerHTML = t ?? "";
  };
}
function Yx(e) {
  return arguments.length ? this.each(e == null ? Bx : (typeof e == "function" ? Ux : Wx)(e)) : this.node().innerHTML;
}
function Xx() {
  this.nextSibling && this.parentNode.appendChild(this);
}
function Qx() {
  return this.each(Xx);
}
function Gx() {
  this.previousSibling && this.parentNode.insertBefore(this, this.parentNode.firstChild);
}
function Kx() {
  return this.each(Gx);
}
function Zx(e) {
  var t = typeof e == "function" ? e : rg(e);
  return this.select(function() {
    return this.appendChild(t.apply(this, arguments));
  });
}
function qx() {
  return null;
}
function Jx(e, t) {
  var n = typeof e == "function" ? e : rg(e), r = t == null ? qx : typeof t == "function" ? t : Xa(t);
  return this.select(function() {
    return this.insertBefore(n.apply(this, arguments), r.apply(this, arguments) || null);
  });
}
function e1() {
  var e = this.parentNode;
  e && e.removeChild(this);
}
function t1() {
  return this.each(e1);
}
function n1() {
  var e = this.cloneNode(!1), t = this.parentNode;
  return t ? t.insertBefore(e, this.nextSibling) : e;
}
function r1() {
  var e = this.cloneNode(!0), t = this.parentNode;
  return t ? t.insertBefore(e, this.nextSibling) : e;
}
function o1(e) {
  return this.select(e ? r1 : n1);
}
function i1(e) {
  return arguments.length ? this.property("__data__", e) : this.node().__data__;
}
function l1(e) {
  return function(t) {
    e.call(this, t, this.__data__);
  };
}
function s1(e) {
  return e.trim().split(/^|\s+/).map(function(t) {
    var n = "", r = t.indexOf(".");
    return r >= 0 && (n = t.slice(r + 1), t = t.slice(0, r)), { type: t, name: n };
  });
}
function u1(e) {
  return function() {
    var t = this.__on;
    if (t) {
      for (var n = 0, r = -1, o = t.length, i; n < o; ++n)
        i = t[n], (!e.type || i.type === e.type) && i.name === e.name ? this.removeEventListener(i.type, i.listener, i.options) : t[++r] = i;
      ++r ? t.length = r : delete this.__on;
    }
  };
}
function a1(e, t, n) {
  return function() {
    var r = this.__on, o, i = l1(t);
    if (r) {
      for (var l = 0, s = r.length; l < s; ++l)
        if ((o = r[l]).type === e.type && o.name === e.name) {
          this.removeEventListener(o.type, o.listener, o.options), this.addEventListener(o.type, o.listener = i, o.options = n), o.value = t;
          return;
        }
    }
    this.addEventListener(e.type, i, n), o = { type: e.type, name: e.name, value: t, listener: i, options: n }, r ? r.push(o) : this.__on = [o];
  };
}
function c1(e, t, n) {
  var r = s1(e + ""), o, i = r.length, l;
  if (arguments.length < 2) {
    var s = this.node().__on;
    if (s) {
      for (var u = 0, a = s.length, f; u < a; ++u)
        for (o = 0, f = s[u]; o < i; ++o)
          if ((l = r[o]).type === f.type && l.name === f.name)
            return f.value;
    }
    return;
  }
  for (s = t ? a1 : u1, o = 0; o < i; ++o) this.each(s(r[o], t, n));
  return this;
}
function hg(e, t, n) {
  var r = ug(e), o = r.CustomEvent;
  typeof o == "function" ? o = new o(t, n) : (o = r.document.createEvent("Event"), n ? (o.initEvent(t, n.bubbles, n.cancelable), o.detail = n.detail) : o.initEvent(t, !1, !1)), e.dispatchEvent(o);
}
function f1(e, t) {
  return function() {
    return hg(this, e, t);
  };
}
function d1(e, t) {
  return function() {
    return hg(this, e, t.apply(this, arguments));
  };
}
function h1(e, t) {
  return this.each((typeof t == "function" ? d1 : f1)(e, t));
}
function* p1() {
  for (var e = this._groups, t = 0, n = e.length; t < n; ++t)
    for (var r = e[t], o = 0, i = r.length, l; o < i; ++o)
      (l = r[o]) && (yield l);
}
var pg = [null];
function Qe(e, t) {
  this._groups = e, this._parents = t;
}
function Yo() {
  return new Qe([[document.documentElement]], pg);
}
function g1() {
  return this;
}
Qe.prototype = Yo.prototype = {
  constructor: Qe,
  select: Fw,
  selectAll: Uw,
  selectChild: Gw,
  selectChildren: Jw,
  filter: ex,
  data: lx,
  enter: tx,
  exit: ux,
  join: ax,
  merge: cx,
  selection: g1,
  order: fx,
  sort: dx,
  call: px,
  nodes: gx,
  node: mx,
  size: yx,
  empty: vx,
  each: wx,
  attr: Nx,
  style: Ix,
  property: Lx,
  classed: Ox,
  text: Vx,
  html: Yx,
  raise: Qx,
  lower: Kx,
  append: Zx,
  insert: Jx,
  remove: t1,
  clone: o1,
  datum: i1,
  on: c1,
  dispatch: h1,
  [Symbol.iterator]: p1
};
function We(e) {
  return typeof e == "string" ? new Qe([[document.querySelector(e)]], [document.documentElement]) : new Qe([[e]], pg);
}
var m1 = 0;
function Df() {
  this._ = "@" + (++m1).toString(36);
}
Df.prototype = {
  constructor: Df,
  get: function(e) {
    for (var t = this._; !(t in e); ) if (!(e = e.parentNode)) return;
    return e[t];
  },
  set: function(e, t) {
    return e[this._] = t;
  },
  remove: function(e) {
    return this._ in e && delete e[this._];
  },
  toString: function() {
    return this._;
  }
};
function y1(e) {
  let t;
  for (; t = e.sourceEvent; ) e = t;
  return e;
}
function ut(e, t) {
  if (e = y1(e), t === void 0 && (t = e.currentTarget), t) {
    var n = t.ownerSVGElement || t;
    if (n.createSVGPoint) {
      var r = n.createSVGPoint();
      return r.x = e.clientX, r.y = e.clientY, r = r.matrixTransform(t.getScreenCTM().inverse()), [r.x, r.y];
    }
    if (t.getBoundingClientRect) {
      var o = t.getBoundingClientRect();
      return [e.clientX - o.left - t.clientLeft, e.clientY - o.top - t.clientTop];
    }
  }
  return [e.pageX, e.pageY];
}
const v1 = { passive: !1 }, bo = { capture: !0, passive: !1 };
function Is(e) {
  e.stopImmediatePropagation();
}
function mr(e) {
  e.preventDefault(), e.stopImmediatePropagation();
}
function gg(e) {
  var t = e.document.documentElement, n = We(e).on("dragstart.drag", mr, bo);
  "onselectstart" in t ? n.on("selectstart.drag", mr, bo) : (t.__noselect = t.style.MozUserSelect, t.style.MozUserSelect = "none");
}
function mg(e, t) {
  var n = e.document.documentElement, r = We(e).on("dragstart.drag", null);
  t && (r.on("click.drag", mr, bo), setTimeout(function() {
    r.on("click.drag", null);
  }, 0)), "onselectstart" in n ? r.on("selectstart.drag", null) : (n.style.MozUserSelect = n.__noselect, delete n.__noselect);
}
var mi = (e) => () => e;
function Ou(e, {
  sourceEvent: t,
  subject: n,
  target: r,
  identifier: o,
  active: i,
  x: l,
  y: s,
  dx: u,
  dy: a,
  dispatch: f
}) {
  Object.defineProperties(this, {
    type: { value: e, enumerable: !0, configurable: !0 },
    sourceEvent: { value: t, enumerable: !0, configurable: !0 },
    subject: { value: n, enumerable: !0, configurable: !0 },
    target: { value: r, enumerable: !0, configurable: !0 },
    identifier: { value: o, enumerable: !0, configurable: !0 },
    active: { value: i, enumerable: !0, configurable: !0 },
    x: { value: l, enumerable: !0, configurable: !0 },
    y: { value: s, enumerable: !0, configurable: !0 },
    dx: { value: u, enumerable: !0, configurable: !0 },
    dy: { value: a, enumerable: !0, configurable: !0 },
    _: { value: f }
  });
}
Ou.prototype.on = function() {
  var e = this._.on.apply(this._, arguments);
  return e === this._ ? this : e;
};
function w1(e) {
  return !e.ctrlKey && !e.button;
}
function x1() {
  return this.parentNode;
}
function _1(e, t) {
  return t ?? { x: e.x, y: e.y };
}
function k1() {
  return navigator.maxTouchPoints || "ontouchstart" in this;
}
function yg() {
  var e = w1, t = x1, n = _1, r = k1, o = {}, i = Hl("start", "drag", "end"), l = 0, s, u, a, f, d = 0;
  function c(v) {
    v.on("mousedown.drag", g).filter(r).on("touchstart.drag", x).on("touchmove.drag", h, v1).on("touchend.drag touchcancel.drag", m).style("touch-action", "none").style("-webkit-tap-highlight-color", "rgba(0,0,0,0)");
  }
  function g(v, S) {
    if (!(f || !e.call(this, v, S))) {
      var k = p(this, t.call(this, v, S), v, S, "mouse");
      k && (We(v.view).on("mousemove.drag", y, bo).on("mouseup.drag", w, bo), gg(v.view), Is(v), a = !1, s = v.clientX, u = v.clientY, k("start", v));
    }
  }
  function y(v) {
    if (mr(v), !a) {
      var S = v.clientX - s, k = v.clientY - u;
      a = S * S + k * k > d;
    }
    o.mouse("drag", v);
  }
  function w(v) {
    We(v.view).on("mousemove.drag mouseup.drag", null), mg(v.view, a), mr(v), o.mouse("end", v);
  }
  function x(v, S) {
    if (e.call(this, v, S)) {
      var k = v.changedTouches, E = t.call(this, v, S), M = k.length, I, L;
      for (I = 0; I < M; ++I)
        (L = p(this, E, v, S, k[I].identifier, k[I])) && (Is(v), L("start", v, k[I]));
    }
  }
  function h(v) {
    var S = v.changedTouches, k = S.length, E, M;
    for (E = 0; E < k; ++E)
      (M = o[S[E].identifier]) && (mr(v), M("drag", v, S[E]));
  }
  function m(v) {
    var S = v.changedTouches, k = S.length, E, M;
    for (f && clearTimeout(f), f = setTimeout(function() {
      f = null;
    }, 500), E = 0; E < k; ++E)
      (M = o[S[E].identifier]) && (Is(v), M("end", v, S[E]));
  }
  function p(v, S, k, E, M, I) {
    var L = i.copy(), A = ut(I || k, S), F, O, _;
    if ((_ = n.call(v, new Ou("beforestart", {
      sourceEvent: k,
      target: c,
      identifier: M,
      active: l,
      x: A[0],
      y: A[1],
      dx: 0,
      dy: 0,
      dispatch: L
    }), E)) != null)
      return F = _.x - A[0] || 0, O = _.y - A[1] || 0, function z(P, $, N) {
        var C = A, T;
        switch (P) {
          case "start":
            o[M] = z, T = l++;
            break;
          case "end":
            delete o[M], --l;
          case "drag":
            A = ut(N || $, S), T = l;
            break;
        }
        L.call(
          P,
          v,
          new Ou(P, {
            sourceEvent: $,
            subject: _,
            target: c,
            identifier: M,
            active: T,
            x: A[0] + F,
            y: A[1] + O,
            dx: A[0] - C[0],
            dy: A[1] - C[1],
            dispatch: L
          }),
          E
        );
      };
  }
  return c.filter = function(v) {
    return arguments.length ? (e = typeof v == "function" ? v : mi(!!v), c) : e;
  }, c.container = function(v) {
    return arguments.length ? (t = typeof v == "function" ? v : mi(v), c) : t;
  }, c.subject = function(v) {
    return arguments.length ? (n = typeof v == "function" ? v : mi(v), c) : n;
  }, c.touchable = function(v) {
    return arguments.length ? (r = typeof v == "function" ? v : mi(!!v), c) : r;
  }, c.on = function() {
    var v = i.on.apply(i, arguments);
    return v === i ? c : v;
  }, c.clickDistance = function(v) {
    return arguments.length ? (d = (v = +v) * v, c) : Math.sqrt(d);
  }, c;
}
function jr(e, t, n) {
  e.prototype = t.prototype = n, n.constructor = e;
}
function Xo(e, t) {
  var n = Object.create(e.prototype);
  for (var r in t) n[r] = t[r];
  return n;
}
function xn() {
}
var Fn = 0.7, zr = 1 / Fn, yr = "\\s*([+-]?\\d+)\\s*", $o = "\\s*([+-]?(?:\\d*\\.)?\\d+(?:[eE][+-]?\\d+)?)\\s*", Mt = "\\s*([+-]?(?:\\d*\\.)?\\d+(?:[eE][+-]?\\d+)?)%\\s*", S1 = /^#([0-9a-f]{3,8})$/, E1 = new RegExp(`^rgb\\(${yr},${yr},${yr}\\)$`), C1 = new RegExp(`^rgb\\(${Mt},${Mt},${Mt}\\)$`), N1 = new RegExp(`^rgba\\(${yr},${yr},${yr},${$o}\\)$`), M1 = new RegExp(`^rgba\\(${Mt},${Mt},${Mt},${$o}\\)$`), z1 = new RegExp(`^hsl\\(${$o},${Mt},${Mt}\\)$`), P1 = new RegExp(`^hsla\\(${$o},${Mt},${Mt},${$o}\\)$`), Rf = {
  aliceblue: 15792383,
  antiquewhite: 16444375,
  aqua: 65535,
  aquamarine: 8388564,
  azure: 15794175,
  beige: 16119260,
  bisque: 16770244,
  black: 0,
  blanchedalmond: 16772045,
  blue: 255,
  blueviolet: 9055202,
  brown: 10824234,
  burlywood: 14596231,
  cadetblue: 6266528,
  chartreuse: 8388352,
  chocolate: 13789470,
  coral: 16744272,
  cornflowerblue: 6591981,
  cornsilk: 16775388,
  crimson: 14423100,
  cyan: 65535,
  darkblue: 139,
  darkcyan: 35723,
  darkgoldenrod: 12092939,
  darkgray: 11119017,
  darkgreen: 25600,
  darkgrey: 11119017,
  darkkhaki: 12433259,
  darkmagenta: 9109643,
  darkolivegreen: 5597999,
  darkorange: 16747520,
  darkorchid: 10040012,
  darkred: 9109504,
  darksalmon: 15308410,
  darkseagreen: 9419919,
  darkslateblue: 4734347,
  darkslategray: 3100495,
  darkslategrey: 3100495,
  darkturquoise: 52945,
  darkviolet: 9699539,
  deeppink: 16716947,
  deepskyblue: 49151,
  dimgray: 6908265,
  dimgrey: 6908265,
  dodgerblue: 2003199,
  firebrick: 11674146,
  floralwhite: 16775920,
  forestgreen: 2263842,
  fuchsia: 16711935,
  gainsboro: 14474460,
  ghostwhite: 16316671,
  gold: 16766720,
  goldenrod: 14329120,
  gray: 8421504,
  green: 32768,
  greenyellow: 11403055,
  grey: 8421504,
  honeydew: 15794160,
  hotpink: 16738740,
  indianred: 13458524,
  indigo: 4915330,
  ivory: 16777200,
  khaki: 15787660,
  lavender: 15132410,
  lavenderblush: 16773365,
  lawngreen: 8190976,
  lemonchiffon: 16775885,
  lightblue: 11393254,
  lightcoral: 15761536,
  lightcyan: 14745599,
  lightgoldenrodyellow: 16448210,
  lightgray: 13882323,
  lightgreen: 9498256,
  lightgrey: 13882323,
  lightpink: 16758465,
  lightsalmon: 16752762,
  lightseagreen: 2142890,
  lightskyblue: 8900346,
  lightslategray: 7833753,
  lightslategrey: 7833753,
  lightsteelblue: 11584734,
  lightyellow: 16777184,
  lime: 65280,
  limegreen: 3329330,
  linen: 16445670,
  magenta: 16711935,
  maroon: 8388608,
  mediumaquamarine: 6737322,
  mediumblue: 205,
  mediumorchid: 12211667,
  mediumpurple: 9662683,
  mediumseagreen: 3978097,
  mediumslateblue: 8087790,
  mediumspringgreen: 64154,
  mediumturquoise: 4772300,
  mediumvioletred: 13047173,
  midnightblue: 1644912,
  mintcream: 16121850,
  mistyrose: 16770273,
  moccasin: 16770229,
  navajowhite: 16768685,
  navy: 128,
  oldlace: 16643558,
  olive: 8421376,
  olivedrab: 7048739,
  orange: 16753920,
  orangered: 16729344,
  orchid: 14315734,
  palegoldenrod: 15657130,
  palegreen: 10025880,
  paleturquoise: 11529966,
  palevioletred: 14381203,
  papayawhip: 16773077,
  peachpuff: 16767673,
  peru: 13468991,
  pink: 16761035,
  plum: 14524637,
  powderblue: 11591910,
  purple: 8388736,
  rebeccapurple: 6697881,
  red: 16711680,
  rosybrown: 12357519,
  royalblue: 4286945,
  saddlebrown: 9127187,
  salmon: 16416882,
  sandybrown: 16032864,
  seagreen: 3050327,
  seashell: 16774638,
  sienna: 10506797,
  silver: 12632256,
  skyblue: 8900331,
  slateblue: 6970061,
  slategray: 7372944,
  slategrey: 7372944,
  snow: 16775930,
  springgreen: 65407,
  steelblue: 4620980,
  tan: 13808780,
  teal: 32896,
  thistle: 14204888,
  tomato: 16737095,
  turquoise: 4251856,
  violet: 15631086,
  wheat: 16113331,
  white: 16777215,
  whitesmoke: 16119285,
  yellow: 16776960,
  yellowgreen: 10145074
};
jr(xn, Vn, {
  copy(e) {
    return Object.assign(new this.constructor(), this, e);
  },
  displayable() {
    return this.rgb().displayable();
  },
  hex: Of,
  // Deprecated! Use color.formatHex.
  formatHex: Of,
  formatHex8: I1,
  formatHsl: T1,
  formatRgb: jf,
  toString: jf
});
function Of() {
  return this.rgb().formatHex();
}
function I1() {
  return this.rgb().formatHex8();
}
function T1() {
  return vg(this).formatHsl();
}
function jf() {
  return this.rgb().formatRgb();
}
function Vn(e) {
  var t, n;
  return e = (e + "").trim().toLowerCase(), (t = S1.exec(e)) ? (n = t[1].length, t = parseInt(t[1], 16), n === 6 ? Hf(t) : n === 3 ? new Ce(t >> 8 & 15 | t >> 4 & 240, t >> 4 & 15 | t & 240, (t & 15) << 4 | t & 15, 1) : n === 8 ? yi(t >> 24 & 255, t >> 16 & 255, t >> 8 & 255, (t & 255) / 255) : n === 4 ? yi(t >> 12 & 15 | t >> 8 & 240, t >> 8 & 15 | t >> 4 & 240, t >> 4 & 15 | t & 240, ((t & 15) << 4 | t & 15) / 255) : null) : (t = E1.exec(e)) ? new Ce(t[1], t[2], t[3], 1) : (t = C1.exec(e)) ? new Ce(t[1] * 255 / 100, t[2] * 255 / 100, t[3] * 255 / 100, 1) : (t = N1.exec(e)) ? yi(t[1], t[2], t[3], t[4]) : (t = M1.exec(e)) ? yi(t[1] * 255 / 100, t[2] * 255 / 100, t[3] * 255 / 100, t[4]) : (t = z1.exec(e)) ? Bf(t[1], t[2] / 100, t[3] / 100, 1) : (t = P1.exec(e)) ? Bf(t[1], t[2] / 100, t[3] / 100, t[4]) : Rf.hasOwnProperty(e) ? Hf(Rf[e]) : e === "transparent" ? new Ce(NaN, NaN, NaN, 0) : null;
}
function Hf(e) {
  return new Ce(e >> 16 & 255, e >> 8 & 255, e & 255, 1);
}
function yi(e, t, n, r) {
  return r <= 0 && (e = t = n = NaN), new Ce(e, t, n, r);
}
function Ga(e) {
  return e instanceof xn || (e = Vn(e)), e ? (e = e.rgb(), new Ce(e.r, e.g, e.b, e.opacity)) : new Ce();
}
function ju(e, t, n, r) {
  return arguments.length === 1 ? Ga(e) : new Ce(e, t, n, r ?? 1);
}
function Ce(e, t, n, r) {
  this.r = +e, this.g = +t, this.b = +n, this.opacity = +r;
}
jr(Ce, ju, Xo(xn, {
  brighter(e) {
    return e = e == null ? zr : Math.pow(zr, e), new Ce(this.r * e, this.g * e, this.b * e, this.opacity);
  },
  darker(e) {
    return e = e == null ? Fn : Math.pow(Fn, e), new Ce(this.r * e, this.g * e, this.b * e, this.opacity);
  },
  rgb() {
    return this;
  },
  clamp() {
    return new Ce($n(this.r), $n(this.g), $n(this.b), hl(this.opacity));
  },
  displayable() {
    return -0.5 <= this.r && this.r < 255.5 && -0.5 <= this.g && this.g < 255.5 && -0.5 <= this.b && this.b < 255.5 && 0 <= this.opacity && this.opacity <= 1;
  },
  hex: Ff,
  // Deprecated! Use color.formatHex.
  formatHex: Ff,
  formatHex8: b1,
  formatRgb: Vf,
  toString: Vf
}));
function Ff() {
  return `#${In(this.r)}${In(this.g)}${In(this.b)}`;
}
function b1() {
  return `#${In(this.r)}${In(this.g)}${In(this.b)}${In((isNaN(this.opacity) ? 1 : this.opacity) * 255)}`;
}
function Vf() {
  const e = hl(this.opacity);
  return `${e === 1 ? "rgb(" : "rgba("}${$n(this.r)}, ${$n(this.g)}, ${$n(this.b)}${e === 1 ? ")" : `, ${e})`}`;
}
function hl(e) {
  return isNaN(e) ? 1 : Math.max(0, Math.min(1, e));
}
function $n(e) {
  return Math.max(0, Math.min(255, Math.round(e) || 0));
}
function In(e) {
  return e = $n(e), (e < 16 ? "0" : "") + e.toString(16);
}
function Bf(e, t, n, r) {
  return r <= 0 ? e = t = n = NaN : n <= 0 || n >= 1 ? e = t = NaN : t <= 0 && (e = NaN), new ct(e, t, n, r);
}
function vg(e) {
  if (e instanceof ct) return new ct(e.h, e.s, e.l, e.opacity);
  if (e instanceof xn || (e = Vn(e)), !e) return new ct();
  if (e instanceof ct) return e;
  e = e.rgb();
  var t = e.r / 255, n = e.g / 255, r = e.b / 255, o = Math.min(t, n, r), i = Math.max(t, n, r), l = NaN, s = i - o, u = (i + o) / 2;
  return s ? (t === i ? l = (n - r) / s + (n < r) * 6 : n === i ? l = (r - t) / s + 2 : l = (t - n) / s + 4, s /= u < 0.5 ? i + o : 2 - i - o, l *= 60) : s = u > 0 && u < 1 ? 0 : l, new ct(l, s, u, e.opacity);
}
function $1(e, t, n, r) {
  return arguments.length === 1 ? vg(e) : new ct(e, t, n, r ?? 1);
}
function ct(e, t, n, r) {
  this.h = +e, this.s = +t, this.l = +n, this.opacity = +r;
}
jr(ct, $1, Xo(xn, {
  brighter(e) {
    return e = e == null ? zr : Math.pow(zr, e), new ct(this.h, this.s, this.l * e, this.opacity);
  },
  darker(e) {
    return e = e == null ? Fn : Math.pow(Fn, e), new ct(this.h, this.s, this.l * e, this.opacity);
  },
  rgb() {
    var e = this.h % 360 + (this.h < 0) * 360, t = isNaN(e) || isNaN(this.s) ? 0 : this.s, n = this.l, r = n + (n < 0.5 ? n : 1 - n) * t, o = 2 * n - r;
    return new Ce(
      Ts(e >= 240 ? e - 240 : e + 120, o, r),
      Ts(e, o, r),
      Ts(e < 120 ? e + 240 : e - 120, o, r),
      this.opacity
    );
  },
  clamp() {
    return new ct(Wf(this.h), vi(this.s), vi(this.l), hl(this.opacity));
  },
  displayable() {
    return (0 <= this.s && this.s <= 1 || isNaN(this.s)) && 0 <= this.l && this.l <= 1 && 0 <= this.opacity && this.opacity <= 1;
  },
  formatHsl() {
    const e = hl(this.opacity);
    return `${e === 1 ? "hsl(" : "hsla("}${Wf(this.h)}, ${vi(this.s) * 100}%, ${vi(this.l) * 100}%${e === 1 ? ")" : `, ${e})`}`;
  }
}));
function Wf(e) {
  return e = (e || 0) % 360, e < 0 ? e + 360 : e;
}
function vi(e) {
  return Math.max(0, Math.min(1, e || 0));
}
function Ts(e, t, n) {
  return (e < 60 ? t + (n - t) * e / 60 : e < 180 ? n : e < 240 ? t + (n - t) * (240 - e) / 60 : t) * 255;
}
const wg = Math.PI / 180, xg = 180 / Math.PI, pl = 18, _g = 0.96422, kg = 1, Sg = 0.82521, Eg = 4 / 29, vr = 6 / 29, Cg = 3 * vr * vr, L1 = vr * vr * vr;
function Ng(e) {
  if (e instanceof zt) return new zt(e.l, e.a, e.b, e.opacity);
  if (e instanceof Ot) return Mg(e);
  e instanceof Ce || (e = Ga(e));
  var t = As(e.r), n = As(e.g), r = As(e.b), o = bs((0.2225045 * t + 0.7168786 * n + 0.0606169 * r) / kg), i, l;
  return t === n && n === r ? i = l = o : (i = bs((0.4360747 * t + 0.3850649 * n + 0.1430804 * r) / _g), l = bs((0.0139322 * t + 0.0971045 * n + 0.7141733 * r) / Sg)), new zt(116 * o - 16, 500 * (i - o), 200 * (o - l), e.opacity);
}
function A1(e, t, n, r) {
  return arguments.length === 1 ? Ng(e) : new zt(e, t, n, r ?? 1);
}
function zt(e, t, n, r) {
  this.l = +e, this.a = +t, this.b = +n, this.opacity = +r;
}
jr(zt, A1, Xo(xn, {
  brighter(e) {
    return new zt(this.l + pl * (e ?? 1), this.a, this.b, this.opacity);
  },
  darker(e) {
    return new zt(this.l - pl * (e ?? 1), this.a, this.b, this.opacity);
  },
  rgb() {
    var e = (this.l + 16) / 116, t = isNaN(this.a) ? e : e + this.a / 500, n = isNaN(this.b) ? e : e - this.b / 200;
    return t = _g * $s(t), e = kg * $s(e), n = Sg * $s(n), new Ce(
      Ls(3.1338561 * t - 1.6168667 * e - 0.4906146 * n),
      Ls(-0.9787684 * t + 1.9161415 * e + 0.033454 * n),
      Ls(0.0719453 * t - 0.2289914 * e + 1.4052427 * n),
      this.opacity
    );
  }
}));
function bs(e) {
  return e > L1 ? Math.pow(e, 1 / 3) : e / Cg + Eg;
}
function $s(e) {
  return e > vr ? e * e * e : Cg * (e - Eg);
}
function Ls(e) {
  return 255 * (e <= 31308e-7 ? 12.92 * e : 1.055 * Math.pow(e, 1 / 2.4) - 0.055);
}
function As(e) {
  return (e /= 255) <= 0.04045 ? e / 12.92 : Math.pow((e + 0.055) / 1.055, 2.4);
}
function D1(e) {
  if (e instanceof Ot) return new Ot(e.h, e.c, e.l, e.opacity);
  if (e instanceof zt || (e = Ng(e)), e.a === 0 && e.b === 0) return new Ot(NaN, 0 < e.l && e.l < 100 ? 0 : NaN, e.l, e.opacity);
  var t = Math.atan2(e.b, e.a) * xg;
  return new Ot(t < 0 ? t + 360 : t, Math.sqrt(e.a * e.a + e.b * e.b), e.l, e.opacity);
}
function R1(e, t, n, r) {
  return arguments.length === 1 ? D1(e) : new Ot(e, t, n, r ?? 1);
}
function Ot(e, t, n, r) {
  this.h = +e, this.c = +t, this.l = +n, this.opacity = +r;
}
function Mg(e) {
  if (isNaN(e.h)) return new zt(e.l, 0, 0, e.opacity);
  var t = e.h * wg;
  return new zt(e.l, Math.cos(t) * e.c, Math.sin(t) * e.c, e.opacity);
}
jr(Ot, R1, Xo(xn, {
  brighter(e) {
    return new Ot(this.h, this.c, this.l + pl * (e ?? 1), this.opacity);
  },
  darker(e) {
    return new Ot(this.h, this.c, this.l - pl * (e ?? 1), this.opacity);
  },
  rgb() {
    return Mg(this).rgb();
  }
}));
var zg = -0.14861, Ka = 1.78277, Za = -0.29227, Vl = -0.90649, Lo = 1.97294, Uf = Lo * Vl, Yf = Lo * Ka, Xf = Ka * Za - Vl * zg;
function O1(e) {
  if (e instanceof Ln) return new Ln(e.h, e.s, e.l, e.opacity);
  e instanceof Ce || (e = Ga(e));
  var t = e.r / 255, n = e.g / 255, r = e.b / 255, o = (Xf * r + Uf * t - Yf * n) / (Xf + Uf - Yf), i = r - o, l = (Lo * (n - o) - Za * i) / Vl, s = Math.sqrt(l * l + i * i) / (Lo * o * (1 - o)), u = s ? Math.atan2(l, i) * xg - 120 : NaN;
  return new Ln(u < 0 ? u + 360 : u, s, o, e.opacity);
}
function Hu(e, t, n, r) {
  return arguments.length === 1 ? O1(e) : new Ln(e, t, n, r ?? 1);
}
function Ln(e, t, n, r) {
  this.h = +e, this.s = +t, this.l = +n, this.opacity = +r;
}
jr(Ln, Hu, Xo(xn, {
  brighter(e) {
    return e = e == null ? zr : Math.pow(zr, e), new Ln(this.h, this.s, this.l * e, this.opacity);
  },
  darker(e) {
    return e = e == null ? Fn : Math.pow(Fn, e), new Ln(this.h, this.s, this.l * e, this.opacity);
  },
  rgb() {
    var e = isNaN(this.h) ? 0 : (this.h + 120) * wg, t = +this.l, n = isNaN(this.s) ? 0 : this.s * t * (1 - t), r = Math.cos(e), o = Math.sin(e);
    return new Ce(
      255 * (t + n * (zg * r + Ka * o)),
      255 * (t + n * (Za * r + Vl * o)),
      255 * (t + n * (Lo * r)),
      this.opacity
    );
  }
}));
var Bl = (e) => () => e;
function Pg(e, t) {
  return function(n) {
    return e + n * t;
  };
}
function j1(e, t, n) {
  return e = Math.pow(e, n), t = Math.pow(t, n) - e, n = 1 / n, function(r) {
    return Math.pow(e + r * t, n);
  };
}
function H1(e, t) {
  var n = t - e;
  return n ? Pg(e, n > 180 || n < -180 ? n - 360 * Math.round(n / 360) : n) : Bl(isNaN(e) ? t : e);
}
function F1(e) {
  return (e = +e) == 1 ? wr : function(t, n) {
    return n - t ? j1(t, n, e) : Bl(isNaN(t) ? n : t);
  };
}
function wr(e, t) {
  var n = t - e;
  return n ? Pg(e, n) : Bl(isNaN(e) ? t : e);
}
var gl = function e(t) {
  var n = F1(t);
  function r(o, i) {
    var l = n((o = ju(o)).r, (i = ju(i)).r), s = n(o.g, i.g), u = n(o.b, i.b), a = wr(o.opacity, i.opacity);
    return function(f) {
      return o.r = l(f), o.g = s(f), o.b = u(f), o.opacity = a(f), o + "";
    };
  }
  return r.gamma = e, r;
}(1);
function V1(e, t) {
  t || (t = []);
  var n = e ? Math.min(t.length, e.length) : 0, r = t.slice(), o;
  return function(i) {
    for (o = 0; o < n; ++o) r[o] = e[o] * (1 - i) + t[o] * i;
    return r;
  };
}
function B1(e) {
  return ArrayBuffer.isView(e) && !(e instanceof DataView);
}
function W1(e, t) {
  var n = t ? t.length : 0, r = e ? Math.min(n, e.length) : 0, o = new Array(r), i = new Array(n), l;
  for (l = 0; l < r; ++l) o[l] = ho(e[l], t[l]);
  for (; l < n; ++l) i[l] = t[l];
  return function(s) {
    for (l = 0; l < r; ++l) i[l] = o[l](s);
    return i;
  };
}
function U1(e, t) {
  var n = /* @__PURE__ */ new Date();
  return e = +e, t = +t, function(r) {
    return n.setTime(e * (1 - r) + t * r), n;
  };
}
function St(e, t) {
  return e = +e, t = +t, function(n) {
    return e * (1 - n) + t * n;
  };
}
function Y1(e, t) {
  var n = {}, r = {}, o;
  (e === null || typeof e != "object") && (e = {}), (t === null || typeof t != "object") && (t = {});
  for (o in t)
    o in e ? n[o] = ho(e[o], t[o]) : r[o] = t[o];
  return function(i) {
    for (o in n) r[o] = n[o](i);
    return r;
  };
}
var Fu = /[-+]?(?:\d+\.?\d*|\.?\d+)(?:[eE][-+]?\d+)?/g, Ds = new RegExp(Fu.source, "g");
function X1(e) {
  return function() {
    return e;
  };
}
function Q1(e) {
  return function(t) {
    return e(t) + "";
  };
}
function Ig(e, t) {
  var n = Fu.lastIndex = Ds.lastIndex = 0, r, o, i, l = -1, s = [], u = [];
  for (e = e + "", t = t + ""; (r = Fu.exec(e)) && (o = Ds.exec(t)); )
    (i = o.index) > n && (i = t.slice(n, i), s[l] ? s[l] += i : s[++l] = i), (r = r[0]) === (o = o[0]) ? s[l] ? s[l] += o : s[++l] = o : (s[++l] = null, u.push({ i: l, x: St(r, o) })), n = Ds.lastIndex;
  return n < t.length && (i = t.slice(n), s[l] ? s[l] += i : s[++l] = i), s.length < 2 ? u[0] ? Q1(u[0].x) : X1(t) : (t = u.length, function(a) {
    for (var f = 0, d; f < t; ++f) s[(d = u[f]).i] = d.x(a);
    return s.join("");
  });
}
function ho(e, t) {
  var n = typeof t, r;
  return t == null || n === "boolean" ? Bl(t) : (n === "number" ? St : n === "string" ? (r = Vn(t)) ? (t = r, gl) : Ig : t instanceof Vn ? gl : t instanceof Date ? U1 : B1(t) ? V1 : Array.isArray(t) ? W1 : typeof t.valueOf != "function" && typeof t.toString != "function" || isNaN(t) ? Y1 : St)(e, t);
}
var Qf = 180 / Math.PI, Vu = {
  translateX: 0,
  translateY: 0,
  rotate: 0,
  skewX: 0,
  scaleX: 1,
  scaleY: 1
};
function Tg(e, t, n, r, o, i) {
  var l, s, u;
  return (l = Math.sqrt(e * e + t * t)) && (e /= l, t /= l), (u = e * n + t * r) && (n -= e * u, r -= t * u), (s = Math.sqrt(n * n + r * r)) && (n /= s, r /= s, u /= s), e * r < t * n && (e = -e, t = -t, u = -u, l = -l), {
    translateX: o,
    translateY: i,
    rotate: Math.atan2(t, e) * Qf,
    skewX: Math.atan(u) * Qf,
    scaleX: l,
    scaleY: s
  };
}
var wi;
function G1(e) {
  const t = new (typeof DOMMatrix == "function" ? DOMMatrix : WebKitCSSMatrix)(e + "");
  return t.isIdentity ? Vu : Tg(t.a, t.b, t.c, t.d, t.e, t.f);
}
function K1(e) {
  return e == null || (wi || (wi = document.createElementNS("http://www.w3.org/2000/svg", "g")), wi.setAttribute("transform", e), !(e = wi.transform.baseVal.consolidate())) ? Vu : (e = e.matrix, Tg(e.a, e.b, e.c, e.d, e.e, e.f));
}
function bg(e, t, n, r) {
  function o(a) {
    return a.length ? a.pop() + " " : "";
  }
  function i(a, f, d, c, g, y) {
    if (a !== d || f !== c) {
      var w = g.push("translate(", null, t, null, n);
      y.push({ i: w - 4, x: St(a, d) }, { i: w - 2, x: St(f, c) });
    } else (d || c) && g.push("translate(" + d + t + c + n);
  }
  function l(a, f, d, c) {
    a !== f ? (a - f > 180 ? f += 360 : f - a > 180 && (a += 360), c.push({ i: d.push(o(d) + "rotate(", null, r) - 2, x: St(a, f) })) : f && d.push(o(d) + "rotate(" + f + r);
  }
  function s(a, f, d, c) {
    a !== f ? c.push({ i: d.push(o(d) + "skewX(", null, r) - 2, x: St(a, f) }) : f && d.push(o(d) + "skewX(" + f + r);
  }
  function u(a, f, d, c, g, y) {
    if (a !== d || f !== c) {
      var w = g.push(o(g) + "scale(", null, ",", null, ")");
      y.push({ i: w - 4, x: St(a, d) }, { i: w - 2, x: St(f, c) });
    } else (d !== 1 || c !== 1) && g.push(o(g) + "scale(" + d + "," + c + ")");
  }
  return function(a, f) {
    var d = [], c = [];
    return a = e(a), f = e(f), i(a.translateX, a.translateY, f.translateX, f.translateY, d, c), l(a.rotate, f.rotate, d, c), s(a.skewX, f.skewX, d, c), u(a.scaleX, a.scaleY, f.scaleX, f.scaleY, d, c), a = f = null, function(g) {
      for (var y = -1, w = c.length, x; ++y < w; ) d[(x = c[y]).i] = x.x(g);
      return d.join("");
    };
  };
}
var Z1 = bg(G1, "px, ", "px)", "deg)"), q1 = bg(K1, ", ", ")", ")"), J1 = 1e-12;
function Gf(e) {
  return ((e = Math.exp(e)) + 1 / e) / 2;
}
function e_(e) {
  return ((e = Math.exp(e)) - 1 / e) / 2;
}
function t_(e) {
  return ((e = Math.exp(2 * e)) - 1) / (e + 1);
}
var Oi = function e(t, n, r) {
  function o(i, l) {
    var s = i[0], u = i[1], a = i[2], f = l[0], d = l[1], c = l[2], g = f - s, y = d - u, w = g * g + y * y, x, h;
    if (w < J1)
      h = Math.log(c / a) / t, x = function(E) {
        return [
          s + E * g,
          u + E * y,
          a * Math.exp(t * E * h)
        ];
      };
    else {
      var m = Math.sqrt(w), p = (c * c - a * a + r * w) / (2 * a * n * m), v = (c * c - a * a - r * w) / (2 * c * n * m), S = Math.log(Math.sqrt(p * p + 1) - p), k = Math.log(Math.sqrt(v * v + 1) - v);
      h = (k - S) / t, x = function(E) {
        var M = E * h, I = Gf(S), L = a / (n * m) * (I * t_(t * M + S) - e_(S));
        return [
          s + L * g,
          u + L * y,
          a * I / Gf(t * M + S)
        ];
      };
    }
    return x.duration = Math.abs(h) * 1e3 * t / Math.SQRT2, x;
  }
  return o.rho = function(i) {
    var l = Math.max(1e-3, +i), s = l * l, u = s * s;
    return e(l, s, u);
  }, o;
}(Math.SQRT2, 2, 4);
function $g(e) {
  return function t(n) {
    n = +n;
    function r(o, i) {
      var l = e((o = Hu(o)).h, (i = Hu(i)).h), s = wr(o.s, i.s), u = wr(o.l, i.l), a = wr(o.opacity, i.opacity);
      return function(f) {
        return o.h = l(f), o.s = s(f), o.l = u(Math.pow(f, n)), o.opacity = a(f), o + "";
      };
    }
    return r.gamma = t, r;
  }(1);
}
$g(H1);
$g(wr);
var Pr = 0, to = 0, Gr = 0, Lg = 1e3, ml, no, yl = 0, Bn = 0, Wl = 0, Ao = typeof performance == "object" && performance.now ? performance : Date, Ag = typeof window == "object" && window.requestAnimationFrame ? window.requestAnimationFrame.bind(window) : function(e) {
  setTimeout(e, 17);
};
function qa() {
  return Bn || (Ag(n_), Bn = Ao.now() + Wl);
}
function n_() {
  Bn = 0;
}
function vl() {
  this._call = this._time = this._next = null;
}
vl.prototype = Dg.prototype = {
  constructor: vl,
  restart: function(e, t, n) {
    if (typeof e != "function") throw new TypeError("callback is not a function");
    n = (n == null ? qa() : +n) + (t == null ? 0 : +t), !this._next && no !== this && (no ? no._next = this : ml = this, no = this), this._call = e, this._time = n, Bu();
  },
  stop: function() {
    this._call && (this._call = null, this._time = 1 / 0, Bu());
  }
};
function Dg(e, t, n) {
  var r = new vl();
  return r.restart(e, t, n), r;
}
function r_() {
  qa(), ++Pr;
  for (var e = ml, t; e; )
    (t = Bn - e._time) >= 0 && e._call.call(void 0, t), e = e._next;
  --Pr;
}
function Kf() {
  Bn = (yl = Ao.now()) + Wl, Pr = to = 0;
  try {
    r_();
  } finally {
    Pr = 0, i_(), Bn = 0;
  }
}
function o_() {
  var e = Ao.now(), t = e - yl;
  t > Lg && (Wl -= t, yl = e);
}
function i_() {
  for (var e, t = ml, n, r = 1 / 0; t; )
    t._call ? (r > t._time && (r = t._time), e = t, t = t._next) : (n = t._next, t._next = null, t = e ? e._next = n : ml = n);
  no = e, Bu(r);
}
function Bu(e) {
  if (!Pr) {
    to && (to = clearTimeout(to));
    var t = e - Bn;
    t > 24 ? (e < 1 / 0 && (to = setTimeout(Kf, Math.ceil(e - Ao.now() - Wl) + 1)), Gr && (Gr = clearInterval(Gr))) : (Gr || (yl = Ao.now(), Gr = setInterval(o_, Lg)), Pr = 1, Ag(Kf));
  }
}
function Zf(e, t, n) {
  var r = new vl();
  return t = t == null ? 0 : +t, r.restart((o) => {
    r.stop(), e(o + t);
  }, t, n), r;
}
function l_(e) {
  return ((e *= 2) <= 1 ? e * e * e : (e -= 2) * e * e + 2) / 2;
}
var Ja = 3;
(function e(t) {
  t = +t;
  function n(r) {
    return Math.pow(r, t);
  }
  return n.exponent = e, n;
})(Ja);
(function e(t) {
  t = +t;
  function n(r) {
    return 1 - Math.pow(1 - r, t);
  }
  return n.exponent = e, n;
})(Ja);
(function e(t) {
  t = +t;
  function n(r) {
    return ((r *= 2) <= 1 ? Math.pow(r, t) : 2 - Math.pow(2 - r, t)) / 2;
  }
  return n.exponent = e, n;
})(Ja);
function wl(e) {
  return (Math.pow(2, -10 * e) - 9765625e-10) * 1.0009775171065494;
}
var ec = 1.70158;
(function e(t) {
  t = +t;
  function n(r) {
    return (r = +r) * r * (t * (r - 1) + r);
  }
  return n.overshoot = e, n;
})(ec);
(function e(t) {
  t = +t;
  function n(r) {
    return --r * r * ((r + 1) * t + r) + 1;
  }
  return n.overshoot = e, n;
})(ec);
(function e(t) {
  t = +t;
  function n(r) {
    return ((r *= 2) < 1 ? r * r * ((t + 1) * r - t) : (r -= 2) * r * ((t + 1) * r + t) + 2) / 2;
  }
  return n.overshoot = e, n;
})(ec);
var Ir = 2 * Math.PI, tc = 1, nc = 0.3;
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= Ir);
  function o(i) {
    return t * wl(- --i) * Math.sin((r - i) / n);
  }
  return o.amplitude = function(i) {
    return e(i, n * Ir);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(tc, nc);
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= Ir);
  function o(i) {
    return 1 - t * wl(i = +i) * Math.sin((i + r) / n);
  }
  return o.amplitude = function(i) {
    return e(i, n * Ir);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(tc, nc);
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= Ir);
  function o(i) {
    return ((i = i * 2 - 1) < 0 ? t * wl(-i) * Math.sin((r - i) / n) : 2 - t * wl(i) * Math.sin((r + i) / n)) / 2;
  }
  return o.amplitude = function(i) {
    return e(i, n * Ir);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(tc, nc);
var s_ = Hl("start", "end", "cancel", "interrupt"), u_ = [], Rg = 0, qf = 1, Wu = 2, ji = 3, Jf = 4, Uu = 5, Hi = 6;
function Ul(e, t, n, r, o, i) {
  var l = e.__transition;
  if (!l) e.__transition = {};
  else if (n in l) return;
  a_(e, n, {
    name: t,
    index: r,
    // For context during callback.
    group: o,
    // For context during callback.
    on: s_,
    tween: u_,
    time: i.time,
    delay: i.delay,
    duration: i.duration,
    ease: i.ease,
    timer: null,
    state: Rg
  });
}
function rc(e, t) {
  var n = yt(e, t);
  if (n.state > Rg) throw new Error("too late; already scheduled");
  return n;
}
function Pt(e, t) {
  var n = yt(e, t);
  if (n.state > ji) throw new Error("too late; already running");
  return n;
}
function yt(e, t) {
  var n = e.__transition;
  if (!n || !(n = n[t])) throw new Error("transition not found");
  return n;
}
function a_(e, t, n) {
  var r = e.__transition, o;
  r[t] = n, n.timer = Dg(i, 0, n.time);
  function i(a) {
    n.state = qf, n.timer.restart(l, n.delay, n.time), n.delay <= a && l(a - n.delay);
  }
  function l(a) {
    var f, d, c, g;
    if (n.state !== qf) return u();
    for (f in r)
      if (g = r[f], g.name === n.name) {
        if (g.state === ji) return Zf(l);
        g.state === Jf ? (g.state = Hi, g.timer.stop(), g.on.call("interrupt", e, e.__data__, g.index, g.group), delete r[f]) : +f < t && (g.state = Hi, g.timer.stop(), g.on.call("cancel", e, e.__data__, g.index, g.group), delete r[f]);
      }
    if (Zf(function() {
      n.state === ji && (n.state = Jf, n.timer.restart(s, n.delay, n.time), s(a));
    }), n.state = Wu, n.on.call("start", e, e.__data__, n.index, n.group), n.state === Wu) {
      for (n.state = ji, o = new Array(c = n.tween.length), f = 0, d = -1; f < c; ++f)
        (g = n.tween[f].value.call(e, e.__data__, n.index, n.group)) && (o[++d] = g);
      o.length = d + 1;
    }
  }
  function s(a) {
    for (var f = a < n.duration ? n.ease.call(null, a / n.duration) : (n.timer.restart(u), n.state = Uu, 1), d = -1, c = o.length; ++d < c; )
      o[d].call(e, f);
    n.state === Uu && (n.on.call("end", e, e.__data__, n.index, n.group), u());
  }
  function u() {
    n.state = Hi, n.timer.stop(), delete r[t];
    for (var a in r) return;
    delete e.__transition;
  }
}
function Fi(e, t) {
  var n = e.__transition, r, o, i = !0, l;
  if (n) {
    t = t == null ? null : t + "";
    for (l in n) {
      if ((r = n[l]).name !== t) {
        i = !1;
        continue;
      }
      o = r.state > Wu && r.state < Uu, r.state = Hi, r.timer.stop(), r.on.call(o ? "interrupt" : "cancel", e, e.__data__, r.index, r.group), delete n[l];
    }
    i && delete e.__transition;
  }
}
function c_(e) {
  return this.each(function() {
    Fi(this, e);
  });
}
function f_(e, t) {
  var n, r;
  return function() {
    var o = Pt(this, e), i = o.tween;
    if (i !== n) {
      r = n = i;
      for (var l = 0, s = r.length; l < s; ++l)
        if (r[l].name === t) {
          r = r.slice(), r.splice(l, 1);
          break;
        }
    }
    o.tween = r;
  };
}
function d_(e, t, n) {
  var r, o;
  if (typeof n != "function") throw new Error();
  return function() {
    var i = Pt(this, e), l = i.tween;
    if (l !== r) {
      o = (r = l).slice();
      for (var s = { name: t, value: n }, u = 0, a = o.length; u < a; ++u)
        if (o[u].name === t) {
          o[u] = s;
          break;
        }
      u === a && o.push(s);
    }
    i.tween = o;
  };
}
function h_(e, t) {
  var n = this._id;
  if (e += "", arguments.length < 2) {
    for (var r = yt(this.node(), n).tween, o = 0, i = r.length, l; o < i; ++o)
      if ((l = r[o]).name === e)
        return l.value;
    return null;
  }
  return this.each((t == null ? f_ : d_)(n, e, t));
}
function oc(e, t, n) {
  var r = e._id;
  return e.each(function() {
    var o = Pt(this, r);
    (o.value || (o.value = {}))[t] = n.apply(this, arguments);
  }), function(o) {
    return yt(o, r).value[t];
  };
}
function Og(e, t) {
  var n;
  return (typeof t == "number" ? St : t instanceof Vn ? gl : (n = Vn(t)) ? (t = n, gl) : Ig)(e, t);
}
function p_(e) {
  return function() {
    this.removeAttribute(e);
  };
}
function g_(e) {
  return function() {
    this.removeAttributeNS(e.space, e.local);
  };
}
function m_(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = this.getAttribute(e);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function y_(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = this.getAttributeNS(e.space, e.local);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function v_(e, t, n) {
  var r, o, i;
  return function() {
    var l, s = n(this), u;
    return s == null ? void this.removeAttribute(e) : (l = this.getAttribute(e), u = s + "", l === u ? null : l === r && u === o ? i : (o = u, i = t(r = l, s)));
  };
}
function w_(e, t, n) {
  var r, o, i;
  return function() {
    var l, s = n(this), u;
    return s == null ? void this.removeAttributeNS(e.space, e.local) : (l = this.getAttributeNS(e.space, e.local), u = s + "", l === u ? null : l === r && u === o ? i : (o = u, i = t(r = l, s)));
  };
}
function x_(e, t) {
  var n = Fl(e), r = n === "transform" ? q1 : Og;
  return this.attrTween(e, typeof t == "function" ? (n.local ? w_ : v_)(n, r, oc(this, "attr." + e, t)) : t == null ? (n.local ? g_ : p_)(n) : (n.local ? y_ : m_)(n, r, t));
}
function __(e, t) {
  return function(n) {
    this.setAttribute(e, t.call(this, n));
  };
}
function k_(e, t) {
  return function(n) {
    this.setAttributeNS(e.space, e.local, t.call(this, n));
  };
}
function S_(e, t) {
  var n, r;
  function o() {
    var i = t.apply(this, arguments);
    return i !== r && (n = (r = i) && k_(e, i)), n;
  }
  return o._value = t, o;
}
function E_(e, t) {
  var n, r;
  function o() {
    var i = t.apply(this, arguments);
    return i !== r && (n = (r = i) && __(e, i)), n;
  }
  return o._value = t, o;
}
function C_(e, t) {
  var n = "attr." + e;
  if (arguments.length < 2) return (n = this.tween(n)) && n._value;
  if (t == null) return this.tween(n, null);
  if (typeof t != "function") throw new Error();
  var r = Fl(e);
  return this.tween(n, (r.local ? S_ : E_)(r, t));
}
function N_(e, t) {
  return function() {
    rc(this, e).delay = +t.apply(this, arguments);
  };
}
function M_(e, t) {
  return t = +t, function() {
    rc(this, e).delay = t;
  };
}
function z_(e) {
  var t = this._id;
  return arguments.length ? this.each((typeof e == "function" ? N_ : M_)(t, e)) : yt(this.node(), t).delay;
}
function P_(e, t) {
  return function() {
    Pt(this, e).duration = +t.apply(this, arguments);
  };
}
function I_(e, t) {
  return t = +t, function() {
    Pt(this, e).duration = t;
  };
}
function T_(e) {
  var t = this._id;
  return arguments.length ? this.each((typeof e == "function" ? P_ : I_)(t, e)) : yt(this.node(), t).duration;
}
function b_(e, t) {
  if (typeof t != "function") throw new Error();
  return function() {
    Pt(this, e).ease = t;
  };
}
function $_(e) {
  var t = this._id;
  return arguments.length ? this.each(b_(t, e)) : yt(this.node(), t).ease;
}
function L_(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    if (typeof n != "function") throw new Error();
    Pt(this, e).ease = n;
  };
}
function A_(e) {
  if (typeof e != "function") throw new Error();
  return this.each(L_(this._id, e));
}
function D_(e) {
  typeof e != "function" && (e = ig(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = [], u, a = 0; a < l; ++a)
      (u = i[a]) && e.call(u, u.__data__, a, i) && s.push(u);
  return new Ut(r, this._parents, this._name, this._id);
}
function R_(e) {
  if (e._id !== this._id) throw new Error();
  for (var t = this._groups, n = e._groups, r = t.length, o = n.length, i = Math.min(r, o), l = new Array(r), s = 0; s < i; ++s)
    for (var u = t[s], a = n[s], f = u.length, d = l[s] = new Array(f), c, g = 0; g < f; ++g)
      (c = u[g] || a[g]) && (d[g] = c);
  for (; s < r; ++s)
    l[s] = t[s];
  return new Ut(l, this._parents, this._name, this._id);
}
function O_(e) {
  return (e + "").trim().split(/^|\s+/).every(function(t) {
    var n = t.indexOf(".");
    return n >= 0 && (t = t.slice(0, n)), !t || t === "start";
  });
}
function j_(e, t, n) {
  var r, o, i = O_(t) ? rc : Pt;
  return function() {
    var l = i(this, e), s = l.on;
    s !== r && (o = (r = s).copy()).on(t, n), l.on = o;
  };
}
function H_(e, t) {
  var n = this._id;
  return arguments.length < 2 ? yt(this.node(), n).on.on(e) : this.each(j_(n, e, t));
}
function F_(e) {
  return function() {
    var t = this.parentNode;
    for (var n in this.__transition) if (+n !== e) return;
    t && t.removeChild(this);
  };
}
function V_() {
  return this.on("end.remove", F_(this._id));
}
function B_(e) {
  var t = this._name, n = this._id;
  typeof e != "function" && (e = Xa(e));
  for (var r = this._groups, o = r.length, i = new Array(o), l = 0; l < o; ++l)
    for (var s = r[l], u = s.length, a = i[l] = new Array(u), f, d, c = 0; c < u; ++c)
      (f = s[c]) && (d = e.call(f, f.__data__, c, s)) && ("__data__" in f && (d.__data__ = f.__data__), a[c] = d, Ul(a[c], t, n, c, a, yt(f, n)));
  return new Ut(i, this._parents, t, n);
}
function W_(e) {
  var t = this._name, n = this._id;
  typeof e != "function" && (e = og(e));
  for (var r = this._groups, o = r.length, i = [], l = [], s = 0; s < o; ++s)
    for (var u = r[s], a = u.length, f, d = 0; d < a; ++d)
      if (f = u[d]) {
        for (var c = e.call(f, f.__data__, d, u), g, y = yt(f, n), w = 0, x = c.length; w < x; ++w)
          (g = c[w]) && Ul(g, t, n, w, c, y);
        i.push(c), l.push(f);
      }
  return new Ut(i, l, t, n);
}
var U_ = Yo.prototype.constructor;
function Y_() {
  return new U_(this._groups, this._parents);
}
function X_(e, t) {
  var n, r, o;
  return function() {
    var i = Mr(this, e), l = (this.style.removeProperty(e), Mr(this, e));
    return i === l ? null : i === n && l === r ? o : o = t(n = i, r = l);
  };
}
function jg(e) {
  return function() {
    this.style.removeProperty(e);
  };
}
function Q_(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = Mr(this, e);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function G_(e, t, n) {
  var r, o, i;
  return function() {
    var l = Mr(this, e), s = n(this), u = s + "";
    return s == null && (u = s = (this.style.removeProperty(e), Mr(this, e))), l === u ? null : l === r && u === o ? i : (o = u, i = t(r = l, s));
  };
}
function K_(e, t) {
  var n, r, o, i = "style." + t, l = "end." + i, s;
  return function() {
    var u = Pt(this, e), a = u.on, f = u.value[i] == null ? s || (s = jg(t)) : void 0;
    (a !== n || o !== f) && (r = (n = a).copy()).on(l, o = f), u.on = r;
  };
}
function Z_(e, t, n) {
  var r = (e += "") == "transform" ? Z1 : Og;
  return t == null ? this.styleTween(e, X_(e, r)).on("end.style." + e, jg(e)) : typeof t == "function" ? this.styleTween(e, G_(e, r, oc(this, "style." + e, t))).each(K_(this._id, e)) : this.styleTween(e, Q_(e, r, t), n).on("end.style." + e, null);
}
function q_(e, t, n) {
  return function(r) {
    this.style.setProperty(e, t.call(this, r), n);
  };
}
function J_(e, t, n) {
  var r, o;
  function i() {
    var l = t.apply(this, arguments);
    return l !== o && (r = (o = l) && q_(e, l, n)), r;
  }
  return i._value = t, i;
}
function ek(e, t, n) {
  var r = "style." + (e += "");
  if (arguments.length < 2) return (r = this.tween(r)) && r._value;
  if (t == null) return this.tween(r, null);
  if (typeof t != "function") throw new Error();
  return this.tween(r, J_(e, t, n ?? ""));
}
function tk(e) {
  return function() {
    this.textContent = e;
  };
}
function nk(e) {
  return function() {
    var t = e(this);
    this.textContent = t ?? "";
  };
}
function rk(e) {
  return this.tween("text", typeof e == "function" ? nk(oc(this, "text", e)) : tk(e == null ? "" : e + ""));
}
function ok(e) {
  return function(t) {
    this.textContent = e.call(this, t);
  };
}
function ik(e) {
  var t, n;
  function r() {
    var o = e.apply(this, arguments);
    return o !== n && (t = (n = o) && ok(o)), t;
  }
  return r._value = e, r;
}
function lk(e) {
  var t = "text";
  if (arguments.length < 1) return (t = this.tween(t)) && t._value;
  if (e == null) return this.tween(t, null);
  if (typeof e != "function") throw new Error();
  return this.tween(t, ik(e));
}
function sk() {
  for (var e = this._name, t = this._id, n = Hg(), r = this._groups, o = r.length, i = 0; i < o; ++i)
    for (var l = r[i], s = l.length, u, a = 0; a < s; ++a)
      if (u = l[a]) {
        var f = yt(u, t);
        Ul(u, e, n, a, l, {
          time: f.time + f.delay + f.duration,
          delay: 0,
          duration: f.duration,
          ease: f.ease
        });
      }
  return new Ut(r, this._parents, e, n);
}
function uk() {
  var e, t, n = this, r = n._id, o = n.size();
  return new Promise(function(i, l) {
    var s = { value: l }, u = { value: function() {
      --o === 0 && i();
    } };
    n.each(function() {
      var a = Pt(this, r), f = a.on;
      f !== e && (t = (e = f).copy(), t._.cancel.push(s), t._.interrupt.push(s), t._.end.push(u)), a.on = t;
    }), o === 0 && i();
  });
}
var ak = 0;
function Ut(e, t, n, r) {
  this._groups = e, this._parents = t, this._name = n, this._id = r;
}
function Hg() {
  return ++ak;
}
var $t = Yo.prototype;
Ut.prototype = {
  constructor: Ut,
  select: B_,
  selectAll: W_,
  selectChild: $t.selectChild,
  selectChildren: $t.selectChildren,
  filter: D_,
  merge: R_,
  selection: Y_,
  transition: sk,
  call: $t.call,
  nodes: $t.nodes,
  node: $t.node,
  size: $t.size,
  empty: $t.empty,
  each: $t.each,
  on: H_,
  attr: x_,
  attrTween: C_,
  style: Z_,
  styleTween: ek,
  text: rk,
  textTween: lk,
  remove: V_,
  tween: h_,
  delay: z_,
  duration: T_,
  ease: $_,
  easeVarying: A_,
  end: uk,
  [Symbol.iterator]: $t[Symbol.iterator]
};
var ck = {
  time: null,
  // Set on use.
  delay: 0,
  duration: 250,
  ease: l_
};
function fk(e, t) {
  for (var n; !(n = e.__transition) || !(n = n[t]); )
    if (!(e = e.parentNode))
      throw new Error(`transition ${t} not found`);
  return n;
}
function dk(e) {
  var t, n;
  e instanceof Ut ? (t = e._id, e = e._name) : (t = Hg(), (n = ck).time = qa(), e = e == null ? null : e + "");
  for (var r = this._groups, o = r.length, i = 0; i < o; ++i)
    for (var l = r[i], s = l.length, u, a = 0; a < s; ++a)
      (u = l[a]) && Ul(u, e, t, a, l, n || fk(u, t));
  return new Ut(r, this._parents, e, t);
}
Yo.prototype.interrupt = c_;
Yo.prototype.transition = dk;
var xi = (e) => () => e;
function hk(e, {
  sourceEvent: t,
  target: n,
  transform: r,
  dispatch: o
}) {
  Object.defineProperties(this, {
    type: { value: e, enumerable: !0, configurable: !0 },
    sourceEvent: { value: t, enumerable: !0, configurable: !0 },
    target: { value: n, enumerable: !0, configurable: !0 },
    transform: { value: r, enumerable: !0, configurable: !0 },
    _: { value: o }
  });
}
function jt(e, t, n) {
  this.k = e, this.x = t, this.y = n;
}
jt.prototype = {
  constructor: jt,
  scale: function(e) {
    return e === 1 ? this : new jt(this.k * e, this.x, this.y);
  },
  translate: function(e, t) {
    return e === 0 & t === 0 ? this : new jt(this.k, this.x + this.k * e, this.y + this.k * t);
  },
  apply: function(e) {
    return [e[0] * this.k + this.x, e[1] * this.k + this.y];
  },
  applyX: function(e) {
    return e * this.k + this.x;
  },
  applyY: function(e) {
    return e * this.k + this.y;
  },
  invert: function(e) {
    return [(e[0] - this.x) / this.k, (e[1] - this.y) / this.k];
  },
  invertX: function(e) {
    return (e - this.x) / this.k;
  },
  invertY: function(e) {
    return (e - this.y) / this.k;
  },
  rescaleX: function(e) {
    return e.copy().domain(e.range().map(this.invertX, this).map(e.invert, e));
  },
  rescaleY: function(e) {
    return e.copy().domain(e.range().map(this.invertY, this).map(e.invert, e));
  },
  toString: function() {
    return "translate(" + this.x + "," + this.y + ") scale(" + this.k + ")";
  }
};
var Yl = new jt(1, 0, 0);
Fg.prototype = jt.prototype;
function Fg(e) {
  for (; !e.__zoom; ) if (!(e = e.parentNode)) return Yl;
  return e.__zoom;
}
function Rs(e) {
  e.stopImmediatePropagation();
}
function Kr(e) {
  e.preventDefault(), e.stopImmediatePropagation();
}
function pk(e) {
  return (!e.ctrlKey || e.type === "wheel") && !e.button;
}
function gk() {
  var e = this;
  return e instanceof SVGElement ? (e = e.ownerSVGElement || e, e.hasAttribute("viewBox") ? (e = e.viewBox.baseVal, [[e.x, e.y], [e.x + e.width, e.y + e.height]]) : [[0, 0], [e.width.baseVal.value, e.height.baseVal.value]]) : [[0, 0], [e.clientWidth, e.clientHeight]];
}
function ed() {
  return this.__zoom || Yl;
}
function mk(e) {
  return -e.deltaY * (e.deltaMode === 1 ? 0.05 : e.deltaMode ? 1 : 2e-3) * (e.ctrlKey ? 10 : 1);
}
function yk() {
  return navigator.maxTouchPoints || "ontouchstart" in this;
}
function vk(e, t, n) {
  var r = e.invertX(t[0][0]) - n[0][0], o = e.invertX(t[1][0]) - n[1][0], i = e.invertY(t[0][1]) - n[0][1], l = e.invertY(t[1][1]) - n[1][1];
  return e.translate(
    o > r ? (r + o) / 2 : Math.min(0, r) || Math.max(0, o),
    l > i ? (i + l) / 2 : Math.min(0, i) || Math.max(0, l)
  );
}
function Vg() {
  var e = pk, t = gk, n = vk, r = mk, o = yk, i = [0, 1 / 0], l = [[-1 / 0, -1 / 0], [1 / 0, 1 / 0]], s = 250, u = Oi, a = Hl("start", "zoom", "end"), f, d, c, g = 500, y = 150, w = 0, x = 10;
  function h(_) {
    _.property("__zoom", ed).on("wheel.zoom", M, { passive: !1 }).on("mousedown.zoom", I).on("dblclick.zoom", L).filter(o).on("touchstart.zoom", A).on("touchmove.zoom", F).on("touchend.zoom touchcancel.zoom", O).style("-webkit-tap-highlight-color", "rgba(0,0,0,0)");
  }
  h.transform = function(_, z, P, $) {
    var N = _.selection ? _.selection() : _;
    N.property("__zoom", ed), _ !== N ? S(_, z, P, $) : N.interrupt().each(function() {
      k(this, arguments).event($).start().zoom(null, typeof z == "function" ? z.apply(this, arguments) : z).end();
    });
  }, h.scaleBy = function(_, z, P, $) {
    h.scaleTo(_, function() {
      var N = this.__zoom.k, C = typeof z == "function" ? z.apply(this, arguments) : z;
      return N * C;
    }, P, $);
  }, h.scaleTo = function(_, z, P, $) {
    h.transform(_, function() {
      var N = t.apply(this, arguments), C = this.__zoom, T = P == null ? v(N) : typeof P == "function" ? P.apply(this, arguments) : P, D = C.invert(T), H = typeof z == "function" ? z.apply(this, arguments) : z;
      return n(p(m(C, H), T, D), N, l);
    }, P, $);
  }, h.translateBy = function(_, z, P, $) {
    h.transform(_, function() {
      return n(this.__zoom.translate(
        typeof z == "function" ? z.apply(this, arguments) : z,
        typeof P == "function" ? P.apply(this, arguments) : P
      ), t.apply(this, arguments), l);
    }, null, $);
  }, h.translateTo = function(_, z, P, $, N) {
    h.transform(_, function() {
      var C = t.apply(this, arguments), T = this.__zoom, D = $ == null ? v(C) : typeof $ == "function" ? $.apply(this, arguments) : $;
      return n(Yl.translate(D[0], D[1]).scale(T.k).translate(
        typeof z == "function" ? -z.apply(this, arguments) : -z,
        typeof P == "function" ? -P.apply(this, arguments) : -P
      ), C, l);
    }, $, N);
  };
  function m(_, z) {
    return z = Math.max(i[0], Math.min(i[1], z)), z === _.k ? _ : new jt(z, _.x, _.y);
  }
  function p(_, z, P) {
    var $ = z[0] - P[0] * _.k, N = z[1] - P[1] * _.k;
    return $ === _.x && N === _.y ? _ : new jt(_.k, $, N);
  }
  function v(_) {
    return [(+_[0][0] + +_[1][0]) / 2, (+_[0][1] + +_[1][1]) / 2];
  }
  function S(_, z, P, $) {
    _.on("start.zoom", function() {
      k(this, arguments).event($).start();
    }).on("interrupt.zoom end.zoom", function() {
      k(this, arguments).event($).end();
    }).tween("zoom", function() {
      var N = this, C = arguments, T = k(N, C).event($), D = t.apply(N, C), H = P == null ? v(D) : typeof P == "function" ? P.apply(N, C) : P, Y = Math.max(D[1][0] - D[0][0], D[1][1] - D[0][1]), B = N.__zoom, Z = typeof z == "function" ? z.apply(N, C) : z, ee = u(B.invert(H).concat(Y / B.k), Z.invert(H).concat(Y / Z.k));
      return function(X) {
        if (X === 1) X = Z;
        else {
          var j = ee(X), W = Y / j[2];
          X = new jt(W, H[0] - j[0] * W, H[1] - j[1] * W);
        }
        T.zoom(null, X);
      };
    });
  }
  function k(_, z, P) {
    return !P && _.__zooming || new E(_, z);
  }
  function E(_, z) {
    this.that = _, this.args = z, this.active = 0, this.sourceEvent = null, this.extent = t.apply(_, z), this.taps = 0;
  }
  E.prototype = {
    event: function(_) {
      return _ && (this.sourceEvent = _), this;
    },
    start: function() {
      return ++this.active === 1 && (this.that.__zooming = this, this.emit("start")), this;
    },
    zoom: function(_, z) {
      return this.mouse && _ !== "mouse" && (this.mouse[1] = z.invert(this.mouse[0])), this.touch0 && _ !== "touch" && (this.touch0[1] = z.invert(this.touch0[0])), this.touch1 && _ !== "touch" && (this.touch1[1] = z.invert(this.touch1[0])), this.that.__zoom = z, this.emit("zoom"), this;
    },
    end: function() {
      return --this.active === 0 && (delete this.that.__zooming, this.emit("end")), this;
    },
    emit: function(_) {
      var z = We(this.that).datum();
      a.call(
        _,
        this.that,
        new hk(_, {
          sourceEvent: this.sourceEvent,
          target: h,
          transform: this.that.__zoom,
          dispatch: a
        }),
        z
      );
    }
  };
  function M(_, ...z) {
    if (!e.apply(this, arguments)) return;
    var P = k(this, z).event(_), $ = this.__zoom, N = Math.max(i[0], Math.min(i[1], $.k * Math.pow(2, r.apply(this, arguments)))), C = ut(_);
    if (P.wheel)
      (P.mouse[0][0] !== C[0] || P.mouse[0][1] !== C[1]) && (P.mouse[1] = $.invert(P.mouse[0] = C)), clearTimeout(P.wheel);
    else {
      if ($.k === N) return;
      P.mouse = [C, $.invert(C)], Fi(this), P.start();
    }
    Kr(_), P.wheel = setTimeout(T, y), P.zoom("mouse", n(p(m($, N), P.mouse[0], P.mouse[1]), P.extent, l));
    function T() {
      P.wheel = null, P.end();
    }
  }
  function I(_, ...z) {
    if (c || !e.apply(this, arguments)) return;
    var P = _.currentTarget, $ = k(this, z, !0).event(_), N = We(_.view).on("mousemove.zoom", H, !0).on("mouseup.zoom", Y, !0), C = ut(_, P), T = _.clientX, D = _.clientY;
    gg(_.view), Rs(_), $.mouse = [C, this.__zoom.invert(C)], Fi(this), $.start();
    function H(B) {
      if (Kr(B), !$.moved) {
        var Z = B.clientX - T, ee = B.clientY - D;
        $.moved = Z * Z + ee * ee > w;
      }
      $.event(B).zoom("mouse", n(p($.that.__zoom, $.mouse[0] = ut(B, P), $.mouse[1]), $.extent, l));
    }
    function Y(B) {
      N.on("mousemove.zoom mouseup.zoom", null), mg(B.view, $.moved), Kr(B), $.event(B).end();
    }
  }
  function L(_, ...z) {
    if (e.apply(this, arguments)) {
      var P = this.__zoom, $ = ut(_.changedTouches ? _.changedTouches[0] : _, this), N = P.invert($), C = P.k * (_.shiftKey ? 0.5 : 2), T = n(p(m(P, C), $, N), t.apply(this, z), l);
      Kr(_), s > 0 ? We(this).transition().duration(s).call(S, T, $, _) : We(this).call(h.transform, T, $, _);
    }
  }
  function A(_, ...z) {
    if (e.apply(this, arguments)) {
      var P = _.touches, $ = P.length, N = k(this, z, _.changedTouches.length === $).event(_), C, T, D, H;
      for (Rs(_), T = 0; T < $; ++T)
        D = P[T], H = ut(D, this), H = [H, this.__zoom.invert(H), D.identifier], N.touch0 ? !N.touch1 && N.touch0[2] !== H[2] && (N.touch1 = H, N.taps = 0) : (N.touch0 = H, C = !0, N.taps = 1 + !!f);
      f && (f = clearTimeout(f)), C && (N.taps < 2 && (d = H[0], f = setTimeout(function() {
        f = null;
      }, g)), Fi(this), N.start());
    }
  }
  function F(_, ...z) {
    if (this.__zooming) {
      var P = k(this, z).event(_), $ = _.changedTouches, N = $.length, C, T, D, H;
      for (Kr(_), C = 0; C < N; ++C)
        T = $[C], D = ut(T, this), P.touch0 && P.touch0[2] === T.identifier ? P.touch0[0] = D : P.touch1 && P.touch1[2] === T.identifier && (P.touch1[0] = D);
      if (T = P.that.__zoom, P.touch1) {
        var Y = P.touch0[0], B = P.touch0[1], Z = P.touch1[0], ee = P.touch1[1], X = (X = Z[0] - Y[0]) * X + (X = Z[1] - Y[1]) * X, j = (j = ee[0] - B[0]) * j + (j = ee[1] - B[1]) * j;
        T = m(T, Math.sqrt(X / j)), D = [(Y[0] + Z[0]) / 2, (Y[1] + Z[1]) / 2], H = [(B[0] + ee[0]) / 2, (B[1] + ee[1]) / 2];
      } else if (P.touch0) D = P.touch0[0], H = P.touch0[1];
      else return;
      P.zoom("touch", n(p(T, D, H), P.extent, l));
    }
  }
  function O(_, ...z) {
    if (this.__zooming) {
      var P = k(this, z).event(_), $ = _.changedTouches, N = $.length, C, T;
      for (Rs(_), c && clearTimeout(c), c = setTimeout(function() {
        c = null;
      }, g), C = 0; C < N; ++C)
        T = $[C], P.touch0 && P.touch0[2] === T.identifier ? delete P.touch0 : P.touch1 && P.touch1[2] === T.identifier && delete P.touch1;
      if (P.touch1 && !P.touch0 && (P.touch0 = P.touch1, delete P.touch1), P.touch0) P.touch0[1] = this.__zoom.invert(P.touch0[0]);
      else if (P.end(), P.taps === 2 && (T = ut(T, this), Math.hypot(d[0] - T[0], d[1] - T[1]) < x)) {
        var D = We(this).on("dblclick.zoom");
        D && D.apply(this, arguments);
      }
    }
  }
  return h.wheelDelta = function(_) {
    return arguments.length ? (r = typeof _ == "function" ? _ : xi(+_), h) : r;
  }, h.filter = function(_) {
    return arguments.length ? (e = typeof _ == "function" ? _ : xi(!!_), h) : e;
  }, h.touchable = function(_) {
    return arguments.length ? (o = typeof _ == "function" ? _ : xi(!!_), h) : o;
  }, h.extent = function(_) {
    return arguments.length ? (t = typeof _ == "function" ? _ : xi([[+_[0][0], +_[0][1]], [+_[1][0], +_[1][1]]]), h) : t;
  }, h.scaleExtent = function(_) {
    return arguments.length ? (i[0] = +_[0], i[1] = +_[1], h) : [i[0], i[1]];
  }, h.translateExtent = function(_) {
    return arguments.length ? (l[0][0] = +_[0][0], l[1][0] = +_[1][0], l[0][1] = +_[0][1], l[1][1] = +_[1][1], h) : [[l[0][0], l[0][1]], [l[1][0], l[1][1]]];
  }, h.constrain = function(_) {
    return arguments.length ? (n = _, h) : n;
  }, h.duration = function(_) {
    return arguments.length ? (s = +_, h) : s;
  }, h.interpolate = function(_) {
    return arguments.length ? (u = _, h) : u;
  }, h.on = function() {
    var _ = a.on.apply(a, arguments);
    return _ === a ? h : _;
  }, h.clickDistance = function(_) {
    return arguments.length ? (w = (_ = +_) * _, h) : Math.sqrt(w);
  }, h.tapDistance = function(_) {
    return arguments.length ? (x = +_, h) : x;
  }, h;
}
const mt = {
  error001: (e = "react") => `Seems like you have not used ${e === "svelte" ? "SvelteFlowProvider" : "ReactFlowProvider"} as an ancestor. Help: https://${e}flow.dev/error#001`,
  error002: () => "It looks like you've created a new nodeTypes or edgeTypes object. If this wasn't on purpose please define the nodeTypes/edgeTypes outside of the component or memoize them.",
  error003: (e) => `Node type "${e}" not found. Using fallback type "default".`,
  error004: () => "The parent container needs a width and a height to render the graph.",
  error005: () => "Only child nodes can use a parent extent.",
  error006: () => "Can't create edge. An edge needs a source and a target.",
  error007: (e) => `The old edge with id=${e} does not exist.`,
  error009: (e) => `Marker type "${e}" doesn't exist.`,
  error008: (e, { id: t, sourceHandle: n, targetHandle: r }) => `Couldn't create edge for ${e} handle id: "${e === "source" ? n : r}", edge id: ${t}.`,
  error010: () => "Handle: No node id found. Make sure to only use a Handle inside a custom Node.",
  error011: (e) => `Edge type "${e}" not found. Using fallback type "default".`,
  error012: (e) => `Node with id "${e}" does not exist, it may have been removed. This can happen when a node is deleted before the "onNodeClick" handler is called.`,
  error013: (e = "react") => `It seems that you haven't loaded the styles. Please import '@xyflow/${e}/dist/style.css' or base.css to make sure everything is working properly.`,
  error014: () => "useNodeConnections: No node ID found. Call useNodeConnections inside a custom Node or provide a node ID.",
  error015: () => "It seems that you are trying to drag a node that is not initialized. Please use onNodesChange as explained in the docs.",
  error016: (e) => `Edge with id "${e}" does not exist, it may have been removed. This can happen when an edge is deleted before the "onEdgeClick" handler is called.`
}, Do = [
  [Number.NEGATIVE_INFINITY, Number.NEGATIVE_INFINITY],
  [Number.POSITIVE_INFINITY, Number.POSITIVE_INFINITY]
], Bg = ["Enter", " ", "Escape"], Wg = {
  "node.a11yDescription.default": "Press enter or space to select a node. Press delete to remove it and escape to cancel.",
  "node.a11yDescription.keyboardDisabled": "Press enter or space to select a node. You can then use the arrow keys to move the node around. Press delete to remove it and escape to cancel.",
  "node.a11yDescription.ariaLiveMessage": ({ direction: e, x: t, y: n }) => `Moved selected node ${e}. New position, x: ${t}, y: ${n}`,
  "edge.a11yDescription.default": "Press enter or space to select an edge. You can then press delete to remove it or escape to cancel.",
  // Control elements
  "controls.ariaLabel": "Control Panel",
  "controls.zoomIn.ariaLabel": "Zoom In",
  "controls.zoomOut.ariaLabel": "Zoom Out",
  "controls.fitView.ariaLabel": "Fit View",
  "controls.interactive.ariaLabel": "Toggle Interactivity",
  // Mini map
  "minimap.ariaLabel": "Mini Map",
  // Handle
  "handle.ariaLabel": "Handle"
};
var Tr;
(function(e) {
  e.Strict = "strict", e.Loose = "loose";
})(Tr || (Tr = {}));
var An;
(function(e) {
  e.Free = "free", e.Vertical = "vertical", e.Horizontal = "horizontal";
})(An || (An = {}));
var Ro;
(function(e) {
  e.Partial = "partial", e.Full = "full";
})(Ro || (Ro = {}));
const Ug = {
  inProgress: !1,
  isValid: null,
  from: null,
  fromHandle: null,
  fromPosition: null,
  fromNode: null,
  to: null,
  toHandle: null,
  toPosition: null,
  toNode: null,
  pointer: null
};
var tn;
(function(e) {
  e.Bezier = "default", e.Straight = "straight", e.Step = "step", e.SmoothStep = "smoothstep", e.SimpleBezier = "simplebezier";
})(tn || (tn = {}));
var xl;
(function(e) {
  e.Arrow = "arrow", e.ArrowClosed = "arrowclosed";
})(xl || (xl = {}));
var Q;
(function(e) {
  e.Left = "left", e.Top = "top", e.Right = "right", e.Bottom = "bottom";
})(Q || (Q = {}));
const td = {
  [Q.Left]: Q.Right,
  [Q.Right]: Q.Left,
  [Q.Top]: Q.Bottom,
  [Q.Bottom]: Q.Top
}, Yg = (e) => !!e && typeof e == "object" && "id" in e && "source" in e && "target" in e, wk = (e) => !!e && typeof e == "object" && "id" in e && "position" in e && !("source" in e) && !("target" in e), ic = (e) => !!e && typeof e == "object" && "id" in e && "internals" in e && !("source" in e) && !("target" in e), Qo = (e, t = [0, 0]) => {
  const { width: n, height: r } = vt(e), o = e.origin ?? t, i = n * o[0], l = r * o[1];
  return {
    x: e.position.x - i,
    y: e.position.y - l
  };
}, xk = (e, t = { nodeOrigin: [0, 0] }) => {
  if (e.length === 0)
    return { x: 0, y: 0, width: 0, height: 0 };
  let n = !1;
  const r = e.reduce((o, i) => {
    const l = typeof i == "string";
    let s = !t.nodeLookup && !l ? i : void 0;
    return t.nodeLookup && (s = l ? t.nodeLookup.get(i) : ic(i) ? i : t.nodeLookup.get(i.id)), s ? (n = !0, Xl(o, _l(s, t.nodeOrigin))) : o;
  }, { x: 1 / 0, y: 1 / 0, x2: -1 / 0, y2: -1 / 0 });
  return n ? Ql(r) : { x: 0, y: 0, width: 0, height: 0 };
}, Go = (e, t = {}) => {
  let n = { x: 1 / 0, y: 1 / 0, x2: -1 / 0, y2: -1 / 0 }, r = !1;
  return e.forEach((o) => {
    (t.filter === void 0 || t.filter(o)) && (n = Xl(n, _l(o)), r = !0);
  }), r ? Ql(n) : { x: 0, y: 0, width: 0, height: 0 };
}, lc = (e, t, [n, r, o] = [0, 0, 1], i = !1, l = !1) => {
  const s = (t.x - n) / o, u = (t.y - r) / o, a = t.width / o, f = t.height / o, d = [];
  for (const c of e.values()) {
    const { measured: g, selectable: y = !0, hidden: w = !1 } = c;
    if (l && !y || w)
      continue;
    const x = g.width ?? c.width ?? c.initialWidth ?? 0, h = g.height ?? c.height ?? c.initialHeight ?? 0, { x: m, y: p } = c.internals.positionAbsolute, v = Kg(s, u, a, f, m, p, x, h), S = x * h, k = i && v > 0;
    (!c.internals.handleBounds || k || v >= S || c.dragging) && d.push(c);
  }
  return d;
}, _k = (e, t) => {
  const n = /* @__PURE__ */ new Set();
  return e.forEach((r) => {
    n.add(r.id);
  }), t.filter((r) => n.has(r.source) || n.has(r.target));
};
function kk(e, t) {
  const n = /* @__PURE__ */ new Map(), r = t != null && t.nodes ? new Set(t.nodes.map((o) => o.id)) : null;
  return e.forEach((o) => {
    let i;
    if (t != null && t.includeHiddenNodes) {
      const { width: l, height: s } = vt(o);
      i = l > 0 && s > 0;
    } else
      i = !!(o.measured.width && o.measured.height && !o.hidden);
    i && (!r || r.has(o.id)) && n.set(o.id, o);
  }), n;
}
async function Sk({ nodes: e, width: t, height: n, panZoom: r, minZoom: o, maxZoom: i }, l) {
  if (e.size === 0)
    return !0;
  const s = kk(e, l), u = Go(s), a = uc(u, t, n, (l == null ? void 0 : l.minZoom) ?? o, (l == null ? void 0 : l.maxZoom) ?? i, (l == null ? void 0 : l.padding) ?? 0.1);
  return await r.setViewport(a, {
    duration: l == null ? void 0 : l.duration,
    ease: l == null ? void 0 : l.ease,
    interpolate: l == null ? void 0 : l.interpolate
  }), !0;
}
function Xg({ nodeId: e, nextPosition: t, nodeLookup: n, nodeOrigin: r = [0, 0], nodeExtent: o, onError: i }) {
  const l = n.get(e), s = l.parentId ? n.get(l.parentId) : void 0, { x: u, y: a } = s ? s.internals.positionAbsolute : { x: 0, y: 0 }, f = l.origin ?? r;
  let d = l.extent || o;
  if (l.extent === "parent" && !l.expandParent)
    if (!s)
      i == null || i("005", mt.error005());
    else {
      const { width: g, height: y } = vt(s);
      g && y && (d = [
        [u, a],
        [u + g, a + y]
      ]);
    }
  else s && Un(l.extent) && (d = [
    [l.extent[0][0] + u, l.extent[0][1] + a],
    [l.extent[1][0] + u, l.extent[1][1] + a]
  ]);
  const c = Un(d) ? Wn(t, d, l.measured) : t;
  return (l.measured.width === void 0 || l.measured.height === void 0) && (i == null || i("015", mt.error015())), {
    position: {
      x: c.x - u + (l.measured.width ?? 0) * f[0],
      y: c.y - a + (l.measured.height ?? 0) * f[1]
    },
    positionAbsolute: c
  };
}
async function Ek({ nodesToRemove: e = [], edgesToRemove: t = [], nodes: n, edges: r, onBeforeDelete: o }) {
  const i = new Set(e.map((c) => c.id)), l = [];
  for (const c of n) {
    if (c.deletable === !1)
      continue;
    const g = i.has(c.id), y = !g && c.parentId && l.find((w) => w.id === c.parentId);
    (g || y) && l.push(c);
  }
  const s = new Set(t.map((c) => c.id)), u = r.filter((c) => c.deletable !== !1), f = _k(l, u);
  for (const c of u)
    s.has(c.id) && !f.find((y) => y.id === c.id) && f.push(c);
  if (!o)
    return {
      edges: f,
      nodes: l
    };
  const d = await o({
    nodes: l,
    edges: f
  });
  return typeof d == "boolean" ? d ? { edges: f, nodes: l } : { edges: [], nodes: [] } : d;
}
const br = (e, t = 0, n = 1) => Math.min(Math.max(e, t), n), Wn = (e = { x: 0, y: 0 }, t, n) => ({
  x: br(e.x, t[0][0], t[1][0] - ((n == null ? void 0 : n.width) ?? 0)),
  y: br(e.y, t[0][1], t[1][1] - ((n == null ? void 0 : n.height) ?? 0))
});
function Qg(e, t, n) {
  const { width: r, height: o } = vt(n), { x: i, y: l } = n.internals.positionAbsolute;
  return Wn(e, [
    [i, l],
    [i + r, l + o]
  ], t);
}
const nd = (e, t, n) => e < t ? br(Math.abs(e - t), 1, t) / t : e > n ? -br(Math.abs(e - n), 1, t) / t : 0, sc = (e, t, n = 15, r = 40) => {
  const o = nd(e.x, r, t.width - r) * n, i = nd(e.y, r, t.height - r) * n;
  return [o, i];
}, Xl = (e, t) => ({
  x: Math.min(e.x, t.x),
  y: Math.min(e.y, t.y),
  x2: Math.max(e.x2, t.x2),
  y2: Math.max(e.y2, t.y2)
}), Yu = ({ x: e, y: t, width: n, height: r }) => ({
  x: e,
  y: t,
  x2: e + n,
  y2: t + r
}), Ql = ({ x: e, y: t, x2: n, y2: r }) => ({
  x: e,
  y: t,
  width: n - e,
  height: r - t
}), Oo = (e, t = [0, 0]) => {
  var o, i;
  const { x: n, y: r } = ic(e) ? e.internals.positionAbsolute : Qo(e, t);
  return {
    x: n,
    y: r,
    width: ((o = e.measured) == null ? void 0 : o.width) ?? e.width ?? e.initialWidth ?? 0,
    height: ((i = e.measured) == null ? void 0 : i.height) ?? e.height ?? e.initialHeight ?? 0
  };
}, _l = (e, t = [0, 0]) => {
  var o, i;
  const { x: n, y: r } = ic(e) ? e.internals.positionAbsolute : Qo(e, t);
  return {
    x: n,
    y: r,
    x2: n + (((o = e.measured) == null ? void 0 : o.width) ?? e.width ?? e.initialWidth ?? 0),
    y2: r + (((i = e.measured) == null ? void 0 : i.height) ?? e.height ?? e.initialHeight ?? 0)
  };
}, Gg = (e, t) => Ql(Xl(Yu(e), Yu(t))), Kg = (e, t, n, r, o, i, l, s) => {
  const u = Math.max(0, Math.min(e + n, o + l) - Math.max(e, o)), a = Math.max(0, Math.min(t + r, i + s) - Math.max(t, i));
  return Math.ceil(u * a);
}, kl = (e, t) => Kg(e.x, e.y, e.width, e.height, t.x, t.y, t.width, t.height), rd = (e) => ft(e.width) && ft(e.height) && ft(e.x) && ft(e.y), ft = (e) => !isNaN(e) && isFinite(e), Zg = (e, t) => (n, r) => {
}, Ko = (e, t = [1, 1]) => ({
  x: t[0] * Math.round(e.x / t[0]),
  y: t[1] * Math.round(e.y / t[1])
}), Zo = ({ x: e, y: t }, [n, r, o], i = !1, l = [1, 1]) => {
  const s = {
    x: (e - n) / o,
    y: (t - r) / o
  };
  return i ? Ko(s, l) : s;
}, $r = ({ x: e, y: t }, [n, r, o]) => ({
  x: e * o + n,
  y: t * o + r
});
function Kn(e, t) {
  if (typeof e == "number")
    return Math.floor((t - t / (1 + e)) * 0.5);
  if (typeof e == "string" && e.endsWith("px")) {
    const n = parseFloat(e);
    if (!Number.isNaN(n))
      return Math.floor(n);
  }
  if (typeof e == "string" && e.endsWith("%")) {
    const n = parseFloat(e);
    if (!Number.isNaN(n))
      return Math.floor(t * n * 0.01);
  }
  return console.error(`The padding value "${e}" is invalid. Please provide a number or a string with a valid unit (px or %).`), 0;
}
function Ck(e, t, n) {
  if (typeof e == "string" || typeof e == "number") {
    const r = Kn(e, n), o = Kn(e, t);
    return {
      top: r,
      right: o,
      bottom: r,
      left: o,
      x: o * 2,
      y: r * 2
    };
  }
  if (typeof e == "object") {
    const r = Kn(e.top ?? e.y ?? 0, n), o = Kn(e.bottom ?? e.y ?? 0, n), i = Kn(e.left ?? e.x ?? 0, t), l = Kn(e.right ?? e.x ?? 0, t);
    return { top: r, right: l, bottom: o, left: i, x: i + l, y: r + o };
  }
  return { top: 0, right: 0, bottom: 0, left: 0, x: 0, y: 0 };
}
function Nk(e, t, n, r, o, i) {
  const { x: l, y: s } = $r(e, [t, n, r]), { x: u, y: a } = $r({ x: e.x + e.width, y: e.y + e.height }, [t, n, r]), f = o - u, d = i - a;
  return {
    left: Math.floor(l),
    top: Math.floor(s),
    right: Math.floor(f),
    bottom: Math.floor(d)
  };
}
const uc = (e, t, n, r, o, i) => {
  const l = Ck(i, t, n), s = (t - l.x) / e.width, u = (n - l.y) / e.height, a = Math.min(s, u), f = br(a, r, o), d = e.x + e.width / 2, c = e.y + e.height / 2, g = t / 2 - d * f, y = n / 2 - c * f, w = Nk(e, g, y, f, t, n), x = {
    left: Math.min(w.left - l.left, 0),
    top: Math.min(w.top - l.top, 0),
    right: Math.min(w.right - l.right, 0),
    bottom: Math.min(w.bottom - l.bottom, 0)
  };
  return {
    x: g - x.left + x.right,
    y: y - x.top + x.bottom,
    zoom: f
  };
}, jo = () => {
  var e;
  return typeof navigator < "u" && ((e = navigator == null ? void 0 : navigator.userAgent) == null ? void 0 : e.indexOf("Mac")) >= 0;
};
function Un(e) {
  return e != null && e !== "parent";
}
function vt(e) {
  var t, n;
  return {
    width: ((t = e.measured) == null ? void 0 : t.width) ?? e.width ?? e.initialWidth ?? 0,
    height: ((n = e.measured) == null ? void 0 : n.height) ?? e.height ?? e.initialHeight ?? 0
  };
}
function qg(e) {
  var t, n;
  return (((t = e.measured) == null ? void 0 : t.width) ?? e.width ?? e.initialWidth) !== void 0 && (((n = e.measured) == null ? void 0 : n.height) ?? e.height ?? e.initialHeight) !== void 0;
}
function Jg(e, t = { width: 0, height: 0 }, n, r, o) {
  const i = { ...e }, l = r.get(n);
  if (l) {
    const s = l.origin || o;
    i.x += l.internals.positionAbsolute.x - (t.width ?? 0) * s[0], i.y += l.internals.positionAbsolute.y - (t.height ?? 0) * s[1];
  }
  return i;
}
function od(e, t) {
  if (e.size !== t.size)
    return !1;
  for (const n of e)
    if (!t.has(n))
      return !1;
  return !0;
}
function Mk() {
  let e, t;
  return { promise: new Promise((r, o) => {
    e = r, t = o;
  }), resolve: e, reject: t };
}
function zk(e) {
  return { ...Wg, ...e || {} };
}
function e0(e) {
  return e === null ? null : e ? "valid" : "invalid";
}
function po(e, { snapGrid: t = [0, 0], snapToGrid: n = !1, transform: r, containerBounds: o }) {
  const { x: i, y: l } = dt(e), s = Zo({ x: i - ((o == null ? void 0 : o.left) ?? 0), y: l - ((o == null ? void 0 : o.top) ?? 0) }, r), { x: u, y: a } = n ? Ko(s, t) : s;
  return {
    xSnapped: u,
    ySnapped: a,
    ...s
  };
}
const ac = (e) => ({
  width: e.offsetWidth,
  height: e.offsetHeight
}), t0 = (e) => {
  var t;
  return ((t = e == null ? void 0 : e.getRootNode) == null ? void 0 : t.call(e)) || (window == null ? void 0 : window.document);
}, Pk = ["INPUT", "SELECT", "TEXTAREA"];
function n0(e) {
  var r, o;
  const t = ((o = (r = e.composedPath) == null ? void 0 : r.call(e)) == null ? void 0 : o[0]) || e.target;
  return (t == null ? void 0 : t.nodeType) !== 1 ? !1 : Pk.includes(t.nodeName) || t.hasAttribute("contenteditable") || !!t.closest(".nokey");
}
const r0 = (e) => "clientX" in e, dt = (e, t) => {
  var i, l;
  const n = r0(e), r = n ? e.clientX : (i = e.touches) == null ? void 0 : i[0].clientX, o = n ? e.clientY : (l = e.touches) == null ? void 0 : l[0].clientY;
  return {
    x: r - ((t == null ? void 0 : t.left) ?? 0),
    y: o - ((t == null ? void 0 : t.top) ?? 0)
  };
}, id = (e, t, n, r, o) => {
  const i = t.querySelectorAll(`.${e}`);
  return !i || !i.length ? null : Array.from(i).map((l) => {
    const s = l.getBoundingClientRect();
    return {
      id: l.getAttribute("data-handleid"),
      type: e,
      nodeId: o,
      position: l.getAttribute("data-handlepos"),
      x: (s.left - n.left) / r,
      y: (s.top - n.top) / r,
      ...ac(l)
    };
  });
};
function o0({ sourceX: e, sourceY: t, targetX: n, targetY: r, sourceControlX: o, sourceControlY: i, targetControlX: l, targetControlY: s }) {
  const u = e * 0.125 + o * 0.375 + l * 0.375 + n * 0.125, a = t * 0.125 + i * 0.375 + s * 0.375 + r * 0.125, f = Math.abs(u - e), d = Math.abs(a - t);
  return [u, a, f, d];
}
function _i(e, t) {
  return e >= 0 ? 0.5 * e : t * 25 * Math.sqrt(-e);
}
function ld({ pos: e, x1: t, y1: n, x2: r, y2: o, c: i }) {
  switch (e) {
    case Q.Left:
      return [t - _i(t - r, i), n];
    case Q.Right:
      return [t + _i(r - t, i), n];
    case Q.Top:
      return [t, n - _i(n - o, i)];
    case Q.Bottom:
      return [t, n + _i(o - n, i)];
  }
}
function i0({ sourceX: e, sourceY: t, sourcePosition: n = Q.Bottom, targetX: r, targetY: o, targetPosition: i = Q.Top, curvature: l = 0.25 }) {
  const [s, u] = ld({
    pos: n,
    x1: e,
    y1: t,
    x2: r,
    y2: o,
    c: l
  }), [a, f] = ld({
    pos: i,
    x1: r,
    y1: o,
    x2: e,
    y2: t,
    c: l
  }), [d, c, g, y] = o0({
    sourceX: e,
    sourceY: t,
    targetX: r,
    targetY: o,
    sourceControlX: s,
    sourceControlY: u,
    targetControlX: a,
    targetControlY: f
  });
  return [
    `M${e},${t} C${s},${u} ${a},${f} ${r},${o}`,
    d,
    c,
    g,
    y
  ];
}
function l0({ sourceX: e, sourceY: t, targetX: n, targetY: r }) {
  const o = Math.abs(n - e) / 2, i = n < e ? n + o : n - o, l = Math.abs(r - t) / 2, s = r < t ? r + l : r - l;
  return [i, s, o, l];
}
function Ik({ sourceNode: e, targetNode: t, selected: n = !1, zIndex: r = 0, elevateOnSelect: o = !1, zIndexMode: i = "basic" }) {
  if (i === "manual")
    return r;
  const l = o && n ? r + 1e3 : r, s = Math.max(e.parentId || o && e.selected ? e.internals.z : 0, t.parentId || o && t.selected ? t.internals.z : 0);
  return l + s;
}
function Tk({ sourceNode: e, targetNode: t, width: n, height: r, transform: o }) {
  const i = Xl(_l(e), _l(t));
  i.x === i.x2 && (i.x2 += 1), i.y === i.y2 && (i.y2 += 1);
  const l = {
    x: -o[0] / o[2],
    y: -o[1] / o[2],
    width: n / o[2],
    height: r / o[2]
  };
  return kl(l, Ql(i)) > 0;
}
const bk = ({ source: e, sourceHandle: t, target: n, targetHandle: r }) => `xy-edge__${e}${t || ""}-${n}${r || ""}`, $k = (e, t) => t.some((n) => n.source === e.source && n.target === e.target && (n.sourceHandle === e.sourceHandle || !n.sourceHandle && !e.sourceHandle) && (n.targetHandle === e.targetHandle || !n.targetHandle && !e.targetHandle)), Lk = (e, t, n = {}) => {
  var i;
  if (!e.source || !e.target)
    return (i = n.onError) == null || i.call(n, "006", mt.error006()), t;
  const r = n.getEdgeId || bk;
  let o;
  return Yg(e) ? o = { ...e } : o = {
    ...e,
    id: r(e)
  }, $k(o, t) ? t : (o.sourceHandle === null && delete o.sourceHandle, o.targetHandle === null && delete o.targetHandle, t.concat(o));
};
function s0({ sourceX: e, sourceY: t, targetX: n, targetY: r }) {
  const [o, i, l, s] = l0({
    sourceX: e,
    sourceY: t,
    targetX: n,
    targetY: r
  });
  return [`M ${e},${t}L ${n},${r}`, o, i, l, s];
}
const sd = {
  [Q.Left]: { x: -1, y: 0 },
  [Q.Right]: { x: 1, y: 0 },
  [Q.Top]: { x: 0, y: -1 },
  [Q.Bottom]: { x: 0, y: 1 }
}, Ak = ({ source: e, sourcePosition: t = Q.Bottom, target: n }) => t === Q.Left || t === Q.Right ? e.x < n.x ? { x: 1, y: 0 } : { x: -1, y: 0 } : e.y < n.y ? { x: 0, y: 1 } : { x: 0, y: -1 }, ud = (e, t) => Math.sqrt(Math.pow(t.x - e.x, 2) + Math.pow(t.y - e.y, 2)), Dk = (e, t, n) => e.x === t.x && t.x === n.x && (t.y - e.y) * (n.y - t.y) >= 0 || e.y === t.y && t.y === n.y && (t.x - e.x) * (n.x - t.x) >= 0;
function Rk({ source: e, sourcePosition: t = Q.Bottom, target: n, targetPosition: r = Q.Top, center: o, offset: i, stepPosition: l }) {
  const s = sd[t], u = sd[r], a = { x: e.x + s.x * i, y: e.y + s.y * i }, f = { x: n.x + u.x * i, y: n.y + u.y * i }, d = Ak({
    source: a,
    sourcePosition: t,
    target: f
  }), c = d.x !== 0 ? "x" : "y", g = d[c];
  let y = [], w, x;
  const h = { x: 0, y: 0 }, m = { x: 0, y: 0 }, [, , p, v] = l0({
    sourceX: e.x,
    sourceY: e.y,
    targetX: n.x,
    targetY: n.y
  });
  if (s[c] * u[c] === -1) {
    c === "x" ? (w = o.x ?? a.x + (f.x - a.x) * l, x = o.y ?? (a.y + f.y) / 2) : (w = o.x ?? (a.x + f.x) / 2, x = o.y ?? a.y + (f.y - a.y) * l);
    const M = [
      { x: w, y: a.y },
      { x: w, y: f.y }
    ], I = [
      { x: a.x, y: x },
      { x: f.x, y: x }
    ];
    s[c] === g ? y = c === "x" ? M : I : y = c === "x" ? I : M;
  } else {
    const M = [{ x: a.x, y: f.y }], I = [{ x: f.x, y: a.y }];
    if (c === "x" ? y = s.x === g ? I : M : y = s.y === g ? M : I, t === r) {
      const _ = Math.abs(e[c] - n[c]);
      if (_ <= i) {
        const z = Math.min(i - 1, i - _);
        s[c] === g ? h[c] = (a[c] > e[c] ? -1 : 1) * z : m[c] = (f[c] > n[c] ? -1 : 1) * z;
      }
    }
    if (t !== r) {
      const _ = c === "x" ? "y" : "x", z = s[c] === u[_], P = a[_] > f[_], $ = a[_] < f[_];
      (s[c] === 1 && (!z && P || z && $) || s[c] !== 1 && (!z && $ || z && P)) && (y = c === "x" ? M : I);
    }
    const L = { x: a.x + h.x, y: a.y + h.y }, A = { x: f.x + m.x, y: f.y + m.y }, F = Math.max(Math.abs(L.x - y[0].x), Math.abs(A.x - y[0].x)), O = Math.max(Math.abs(L.y - y[0].y), Math.abs(A.y - y[0].y));
    F >= O ? (w = (L.x + A.x) / 2, x = y[0].y) : (w = y[0].x, x = (L.y + A.y) / 2);
  }
  const S = { x: a.x + h.x, y: a.y + h.y }, k = { x: f.x + m.x, y: f.y + m.y }, E = [];
  for (const M of [e, S, ...y, k, n]) {
    const [I, L] = E.slice(-2);
    L && Dk(I, L, M) && E.pop(), E.push(M);
  }
  return [E, w, x, p, v];
}
function Ok(e, t, n, r) {
  const o = Math.min(ud(e, t) / 2, ud(t, n) / 2, r), { x: i, y: l } = t;
  if (e.x === i && i === n.x || e.y === l && l === n.y)
    return `L${i} ${l}`;
  if (e.y === l) {
    const a = e.x < n.x ? -1 : 1, f = e.y < n.y ? 1 : -1;
    return `L ${i + o * a},${l}Q ${i},${l} ${i},${l + o * f}`;
  }
  const s = e.x < n.x ? 1 : -1, u = e.y < n.y ? -1 : 1;
  return `L ${i},${l + o * u}Q ${i},${l} ${i + o * s},${l}`;
}
function Xu({ sourceX: e, sourceY: t, sourcePosition: n = Q.Bottom, targetX: r, targetY: o, targetPosition: i = Q.Top, borderRadius: l = 5, centerX: s, centerY: u, offset: a = 20, stepPosition: f = 0.5 }) {
  const [d, c, g, y, w] = Rk({
    source: { x: e, y: t },
    sourcePosition: n,
    target: { x: r, y: o },
    targetPosition: i,
    center: { x: s, y: u },
    offset: a,
    stepPosition: f
  });
  let x = `M${d[0].x} ${d[0].y}`;
  for (let h = 1; h < d.length - 1; h++)
    x += Ok(d[h - 1], d[h], d[h + 1], l);
  return x += `L${d[d.length - 1].x} ${d[d.length - 1].y}`, [x, c, g, y, w];
}
function ad(e) {
  var t;
  return e && !!(e.internals.handleBounds || (t = e.handles) != null && t.length) && !!(e.measured.width || e.width || e.initialWidth);
}
function jk(e) {
  var d;
  const { sourceNode: t, targetNode: n } = e;
  if (!ad(t) || !ad(n))
    return null;
  const r = t.internals.handleBounds || cd(t.handles), o = n.internals.handleBounds || cd(n.handles), i = fd((r == null ? void 0 : r.source) ?? [], e.sourceHandle), l = fd(
    // when connection type is loose we can define all handles as sources and connect source -> source
    e.connectionMode === Tr.Strict ? (o == null ? void 0 : o.target) ?? [] : ((o == null ? void 0 : o.target) ?? []).concat((o == null ? void 0 : o.source) ?? []),
    e.targetHandle
  );
  if (!i || !l)
    return (d = e.onError) == null || d.call(e, "008", mt.error008(i ? "target" : "source", {
      id: e.id,
      sourceHandle: e.sourceHandle,
      targetHandle: e.targetHandle
    })), null;
  const s = (i == null ? void 0 : i.position) || Q.Bottom, u = (l == null ? void 0 : l.position) || Q.Top, a = Yn(t, i, s), f = Yn(n, l, u);
  return {
    sourceX: a.x,
    sourceY: a.y,
    targetX: f.x,
    targetY: f.y,
    sourcePosition: s,
    targetPosition: u
  };
}
function cd(e) {
  if (!e)
    return null;
  const t = [], n = [];
  for (const r of e)
    r.width = r.width ?? 1, r.height = r.height ?? 1, r.type === "source" ? t.push(r) : r.type === "target" && n.push(r);
  return {
    source: t,
    target: n
  };
}
function Yn(e, t, n = Q.Left, r = !1) {
  const o = ((t == null ? void 0 : t.x) ?? 0) + e.internals.positionAbsolute.x, i = ((t == null ? void 0 : t.y) ?? 0) + e.internals.positionAbsolute.y, { width: l, height: s } = t ?? vt(e);
  if (r)
    return { x: o + l / 2, y: i + s / 2 };
  switch ((t == null ? void 0 : t.position) ?? n) {
    case Q.Top:
      return { x: o + l / 2, y: i };
    case Q.Right:
      return { x: o + l, y: i + s / 2 };
    case Q.Bottom:
      return { x: o + l / 2, y: i + s };
    case Q.Left:
      return { x: o, y: i + s / 2 };
  }
}
function fd(e, t) {
  return e && (t ? e.find((n) => n.id === t) : e[0]) || null;
}
function Qu(e, t) {
  return e ? typeof e == "string" ? e : `${t ? `${t}__` : ""}${Object.keys(e).sort().map((r) => `${r}=${e[r]}`).join("&")}` : "";
}
function Hk(e, { id: t, defaultColor: n, defaultMarkerStart: r, defaultMarkerEnd: o }) {
  const i = /* @__PURE__ */ new Set();
  return e.reduce((l, s) => ([s.markerStart || r, s.markerEnd || o].forEach((u) => {
    if (u && typeof u == "object") {
      const a = Qu(u, t);
      i.has(a) || (l.push({ id: a, color: u.color || n, ...u }), i.add(a));
    }
  }), l), []).sort((l, s) => l.id.localeCompare(s.id));
}
const u0 = 1e3, Fk = 10, cc = {
  nodeOrigin: [0, 0],
  nodeExtent: Do,
  elevateNodesOnSelect: !0,
  zIndexMode: "basic",
  defaults: {}
}, Vk = {
  ...cc,
  checkEquality: !0
};
function fc(e, t) {
  const n = { ...e };
  for (const r in t)
    t[r] !== void 0 && (n[r] = t[r]);
  return n;
}
function Bk(e, t, n) {
  const r = fc(cc, n);
  for (const o of e.values())
    if (o.parentId)
      hc(o, e, t, r);
    else {
      const i = Qo(o, r.nodeOrigin), l = Un(o.extent) ? o.extent : r.nodeExtent, s = Wn(i, l, vt(o));
      o.internals.positionAbsolute = s;
    }
}
function Wk(e, t) {
  if (!e.handles)
    return e.measured ? t == null ? void 0 : t.internals.handleBounds : void 0;
  const n = [], r = [];
  for (const o of e.handles) {
    const i = {
      id: o.id,
      width: o.width ?? 1,
      height: o.height ?? 1,
      nodeId: e.id,
      x: o.x,
      y: o.y,
      position: o.position,
      type: o.type
    };
    o.type === "source" ? n.push(i) : o.type === "target" && r.push(i);
  }
  return {
    source: n,
    target: r
  };
}
function dc(e) {
  return e === "manual";
}
function Gu(e, t, n, r = {}) {
  var f, d;
  const o = fc(Vk, r), i = { i: 0 }, l = new Map(t), s = o != null && o.elevateNodesOnSelect && !dc(o.zIndexMode) ? u0 : 0;
  let u = e.length > 0, a = !1;
  t.clear(), n.clear();
  for (const c of e) {
    let g = l.get(c.id);
    if (o.checkEquality && c === (g == null ? void 0 : g.internals.userNode))
      t.set(c.id, g);
    else {
      const y = Qo(c, o.nodeOrigin), w = Un(c.extent) ? c.extent : o.nodeExtent, x = Wn(y, w, vt(c));
      g = {
        ...o.defaults,
        ...c,
        measured: {
          width: (f = c.measured) == null ? void 0 : f.width,
          height: (d = c.measured) == null ? void 0 : d.height
        },
        internals: {
          positionAbsolute: x,
          // if user re-initializes the node or removes `measured` for whatever reason, we reset the handleBounds so that the node gets re-measured
          handleBounds: Wk(c, g),
          z: a0(c, s, o.zIndexMode),
          userNode: c
        }
      }, t.set(c.id, g);
    }
    (g.measured === void 0 || g.measured.width === void 0 || g.measured.height === void 0) && !g.hidden && (u = !1), c.parentId && hc(g, t, n, r, i), a || (a = c.selected ?? !1);
  }
  return { nodesInitialized: u, hasSelectedNodes: a };
}
function Uk(e, t) {
  if (!e.parentId)
    return;
  const n = t.get(e.parentId);
  n ? n.set(e.id, e) : t.set(e.parentId, /* @__PURE__ */ new Map([[e.id, e]]));
}
function hc(e, t, n, r, o) {
  const { elevateNodesOnSelect: i, nodeOrigin: l, nodeExtent: s, zIndexMode: u } = fc(cc, r), a = e.parentId, f = t.get(a);
  if (!f) {
    console.warn(`Parent node ${a} not found. Please make sure that parent nodes are in front of their child nodes in the nodes array.`);
    return;
  }
  Uk(e, n), o && !f.parentId && f.internals.rootParentIndex === void 0 && u === "auto" && (f.internals.rootParentIndex = ++o.i, f.internals.z = f.internals.z + o.i * Fk), o && f.internals.rootParentIndex !== void 0 && (o.i = f.internals.rootParentIndex);
  const d = i && !dc(u) ? u0 : 0, { x: c, y: g, z: y } = Yk(e, f, l, s, d, u), { positionAbsolute: w } = e.internals, x = c !== w.x || g !== w.y;
  (x || y !== e.internals.z) && t.set(e.id, {
    ...e,
    internals: {
      ...e.internals,
      positionAbsolute: x ? { x: c, y: g } : w,
      z: y
    }
  });
}
function a0(e, t, n) {
  const r = ft(e.zIndex) ? e.zIndex : 0;
  return dc(n) ? r : r + (e.selected ? t : 0);
}
function Yk(e, t, n, r, o, i) {
  const { x: l, y: s } = t.internals.positionAbsolute, u = vt(e), a = Qo(e, n), f = Un(e.extent) ? Wn(a, e.extent, u) : a;
  let d = Wn({ x: l + f.x, y: s + f.y }, r, u);
  e.extent === "parent" && (d = Qg(d, u, t));
  const c = a0(e, o, i), g = t.internals.z ?? 0;
  return {
    x: d.x,
    y: d.y,
    z: g >= c ? g + 1 : c
  };
}
function pc(e, t, n, r = [0, 0]) {
  var l;
  const o = [], i = /* @__PURE__ */ new Map();
  for (const s of e) {
    const u = t.get(s.parentId);
    if (!u)
      continue;
    const a = ((l = i.get(s.parentId)) == null ? void 0 : l.expandedRect) ?? Oo(u), f = Gg(a, s.rect);
    i.set(s.parentId, { expandedRect: f, parent: u });
  }
  return i.size > 0 && i.forEach(({ expandedRect: s, parent: u }, a) => {
    var p;
    const f = u.internals.positionAbsolute, d = vt(u), c = u.origin ?? r, g = s.x < f.x ? Math.round(Math.abs(f.x - s.x)) : 0, y = s.y < f.y ? Math.round(Math.abs(f.y - s.y)) : 0, w = Math.max(d.width, Math.round(s.width)), x = Math.max(d.height, Math.round(s.height)), h = (w - d.width) * c[0], m = (x - d.height) * c[1];
    (g > 0 || y > 0 || h || m) && (o.push({
      id: a,
      type: "position",
      position: {
        x: u.position.x - g + h,
        y: u.position.y - y + m
      }
    }), (p = n.get(a)) == null || p.forEach((v) => {
      e.some((S) => S.id === v.id) || o.push({
        id: v.id,
        type: "position",
        position: {
          x: v.position.x + g,
          y: v.position.y + y
        }
      });
    })), (d.width < s.width || d.height < s.height || g || y) && o.push({
      id: a,
      type: "dimensions",
      setAttributes: !0,
      dimensions: {
        width: w + (g ? c[0] * g - h : 0),
        height: x + (y ? c[1] * y - m : 0)
      }
    });
  }), o;
}
function Xk(e, t, n, r, o, i, l) {
  const s = r == null ? void 0 : r.querySelector(".xyflow__viewport");
  let u = !1;
  if (!s)
    return { changes: [], updatedInternals: u };
  const a = [], f = window.getComputedStyle(s), { m22: d } = new window.DOMMatrixReadOnly(f.transform), c = [];
  for (const g of e.values()) {
    const y = t.get(g.id);
    if (!y)
      continue;
    if (y.hidden) {
      t.set(y.id, {
        ...y,
        internals: {
          ...y.internals,
          handleBounds: void 0
        }
      }), u = !0;
      continue;
    }
    const w = ac(g.nodeElement), x = y.measured.width !== w.width || y.measured.height !== w.height;
    if (!!(w.width && w.height && (x || !y.internals.handleBounds || g.force))) {
      const m = g.nodeElement.getBoundingClientRect(), p = Un(y.extent) ? y.extent : i;
      let { positionAbsolute: v } = y.internals;
      if (y.parentId && y.extent === "parent") {
        const k = t.get(y.parentId);
        k && (v = Qg(v, w, k));
      } else p && (v = Wn(v, p, w));
      const S = {
        ...y,
        measured: w,
        internals: {
          ...y.internals,
          positionAbsolute: v,
          handleBounds: {
            source: id("source", g.nodeElement, m, d, y.id),
            target: id("target", g.nodeElement, m, d, y.id)
          }
        }
      };
      t.set(y.id, S), y.parentId && hc(S, t, n, { nodeOrigin: o, zIndexMode: l }), u = !0, x && (a.push({
        id: y.id,
        type: "dimensions",
        dimensions: w
      }), y.expandParent && y.parentId && c.push({
        id: y.id,
        parentId: y.parentId,
        rect: Oo(S, o)
      }));
    }
  }
  if (c.length > 0) {
    const g = pc(c, t, n, o);
    a.push(...g);
  }
  return { changes: a, updatedInternals: u };
}
async function Qk({ delta: e, panZoom: t, transform: n, translateExtent: r, width: o, height: i }) {
  if (!t || !e.x && !e.y)
    return !1;
  const l = await t.setViewportConstrained({
    x: n[0] + e.x,
    y: n[1] + e.y,
    zoom: n[2]
  }, [
    [0, 0],
    [o, i]
  ], r);
  return !!l && (l.x !== n[0] || l.y !== n[1] || l.k !== n[2]);
}
function dd(e, t, n, r, o, i) {
  let l = o;
  const s = r.get(l) || /* @__PURE__ */ new Map();
  r.set(l, s.set(n, t)), l = `${o}-${e}`;
  const u = r.get(l) || /* @__PURE__ */ new Map();
  if (r.set(l, u.set(n, t)), i) {
    l = `${o}-${e}-${i}`;
    const a = r.get(l) || /* @__PURE__ */ new Map();
    r.set(l, a.set(n, t));
  }
}
function c0(e, t, n) {
  e.clear(), t.clear();
  for (const r of n) {
    const { source: o, target: i, sourceHandle: l = null, targetHandle: s = null } = r, u = { edgeId: r.id, source: o, target: i, sourceHandle: l, targetHandle: s }, a = `${o}-${l}--${i}-${s}`, f = `${i}-${s}--${o}-${l}`;
    dd("source", u, f, e, o, l), dd("target", u, a, e, i, s), t.set(r.id, r);
  }
}
function f0(e, t) {
  if (!e.parentId)
    return !1;
  const n = t.get(e.parentId);
  return n ? n.selected ? !0 : f0(n, t) : !1;
}
function hd(e, t, n) {
  var o;
  let r = e;
  do {
    if ((o = r == null ? void 0 : r.matches) != null && o.call(r, t))
      return !0;
    if (r === n)
      return !1;
    r = r == null ? void 0 : r.parentElement;
  } while (r);
  return !1;
}
function Gk(e, t, n, r, o) {
  const i = /* @__PURE__ */ new Map();
  for (const [l, s] of e)
    if ((o ? s.id === r : s.selected || s.id === r) && (o || !s.parentId || !f0(s, e)) && (s.draggable || t && typeof s.draggable > "u")) {
      const a = e.get(l);
      a && i.set(l, {
        id: l,
        position: a.position || { x: 0, y: 0 },
        distance: {
          x: n.x - a.internals.positionAbsolute.x,
          y: n.y - a.internals.positionAbsolute.y
        },
        extent: a.extent,
        parentId: a.parentId,
        origin: a.origin,
        expandParent: a.expandParent,
        internals: {
          positionAbsolute: a.internals.positionAbsolute || { x: 0, y: 0 }
        },
        measured: {
          width: a.measured.width ?? 0,
          height: a.measured.height ?? 0
        }
      });
    }
  return i;
}
function Os({ nodeId: e, dragItems: t, nodeLookup: n, dragging: r = !0 }) {
  var l, s, u;
  const o = [];
  for (const [a, f] of t) {
    const d = (l = n.get(a)) == null ? void 0 : l.internals.userNode;
    d && o.push({
      ...d,
      position: f.position,
      dragging: r
    });
  }
  if (!e)
    return [o[0], o];
  const i = (s = n.get(e)) == null ? void 0 : s.internals.userNode;
  return [
    i ? {
      ...i,
      position: ((u = t.get(e)) == null ? void 0 : u.position) || i.position,
      dragging: r
    } : o[0],
    o
  ];
}
function Kk({ dragItems: e, snapGrid: t, x: n, y: r }) {
  const o = e.values().next().value;
  if (!o)
    return null;
  const i = {
    x: n - o.distance.x,
    y: r - o.distance.y
  }, l = Ko(i, t);
  return {
    x: l.x - i.x,
    y: l.y - i.y
  };
}
function Zk({ onNodeMouseDown: e, getStoreItems: t, onDragStart: n, onDrag: r, onDragStop: o }) {
  let i = { x: null, y: null }, l = 0, s = /* @__PURE__ */ new Map(), u = !1, a = { x: 0, y: 0 }, f = null, d = !1, c = null, g = !1, y = !1, w = null;
  function x({ noDragClassName: m, handleSelector: p, domNode: v, isSelectable: S, nodeId: k, nodeClickDistance: E = 0 }) {
    c = We(v);
    function M({ x: F, y: O }) {
      const { nodeLookup: _, nodeExtent: z, snapGrid: P, snapToGrid: $, nodeOrigin: N, onNodeDrag: C, onSelectionDrag: T, onError: D, updateNodePositions: H } = t();
      i = { x: F, y: O };
      let Y = !1;
      const B = s.size > 1, Z = B && z ? Yu(Go(s)) : null, ee = B && $ ? Kk({
        dragItems: s,
        snapGrid: P,
        x: F,
        y: O
      }) : null;
      for (const [X, j] of s) {
        if (!_.has(X))
          continue;
        let W = { x: F - j.distance.x, y: O - j.distance.y };
        $ && (W = ee ? {
          x: Math.round(W.x + ee.x),
          y: Math.round(W.y + ee.y)
        } : Ko(W, P));
        let J = null;
        if (B && z && !j.extent && Z) {
          const { positionAbsolute: K } = j.internals, te = K.x - Z.x + z[0][0], ne = K.x + j.measured.width - Z.x2 + z[1][0], oe = K.y - Z.y + z[0][1], ue = K.y + j.measured.height - Z.y2 + z[1][1];
          J = [
            [te, oe],
            [ne, ue]
          ];
        }
        const { position: q, positionAbsolute: G } = Xg({
          nodeId: X,
          nextPosition: W,
          nodeLookup: _,
          nodeExtent: J || z,
          nodeOrigin: N,
          onError: D
        });
        Y = Y || j.position.x !== q.x || j.position.y !== q.y, j.position = q, j.internals.positionAbsolute = G;
      }
      if (y = y || Y, !!Y && (H(s, !0), w && (r || C || !k && T))) {
        const [X, j] = Os({
          nodeId: k,
          dragItems: s,
          nodeLookup: _
        });
        r == null || r(w, s, X, j), C == null || C(w, X, j), k || T == null || T(w, j);
      }
    }
    async function I() {
      if (!f)
        return;
      const { transform: F, panBy: O, autoPanSpeed: _, autoPanOnNodeDrag: z } = t();
      if (!z) {
        u = !1, cancelAnimationFrame(l);
        return;
      }
      const [P, $] = sc(a, f, _);
      (P !== 0 || $ !== 0) && (i.x = (i.x ?? 0) - P / F[2], i.y = (i.y ?? 0) - $ / F[2], await O({ x: P, y: $ }) && M(i)), l = requestAnimationFrame(I);
    }
    function L(F) {
      var Z, ee;
      const { nodeLookup: O, multiSelectionActive: _, nodesDraggable: z, transform: P, snapGrid: $, snapToGrid: N, selectNodesOnDrag: C, onNodeDragStart: T, onSelectionDragStart: D, unselectNodesAndEdges: H } = t();
      d = !0;
      const Y = !!k && !_ && !((Z = O.get(k)) != null && Z.selected);
      (!C || !S) && !_ && k && ((ee = O.get(k)) != null && ee.selected || H()), S && C && k && (e == null || e(k));
      const B = po(F.sourceEvent, { transform: P, snapGrid: $, snapToGrid: N, containerBounds: f });
      if (i = B, s = Gk(O, z, B, k, Y), s.size > 0 && (n || T || !k && D)) {
        const [X, j] = Os({
          nodeId: k,
          dragItems: s,
          nodeLookup: O
        });
        n == null || n(F.sourceEvent, s, X, j), T == null || T(F.sourceEvent, X, j), k || D == null || D(F.sourceEvent, j);
      }
    }
    const A = yg().clickDistance(E).on("start", (F) => {
      const { domNode: O, nodeDragThreshold: _, transform: z, snapGrid: P, snapToGrid: $ } = t();
      f = (O == null ? void 0 : O.getBoundingClientRect()) || null, g = !1, y = !1, w = F.sourceEvent, _ === 0 && L(F), i = po(F.sourceEvent, { transform: z, snapGrid: P, snapToGrid: $, containerBounds: f }), a = dt(F.sourceEvent, f);
    }).on("drag", (F) => {
      const { autoPanOnNodeDrag: O, transform: _, snapGrid: z, snapToGrid: P, nodeDragThreshold: $, nodeLookup: N } = t(), C = po(F.sourceEvent, { transform: _, snapGrid: z, snapToGrid: P, containerBounds: f });
      if (w = F.sourceEvent, (F.sourceEvent.type === "touchmove" && F.sourceEvent.touches.length > 1 || // if user deletes a node while dragging, we need to abort the drag to prevent errors
      k && !N.has(k)) && (g = !0), !g) {
        if (!u && O && d && (u = !0, I()), !d) {
          const T = dt(F.sourceEvent, f), D = T.x - a.x, H = T.y - a.y;
          Math.sqrt(D * D + H * H) > $ && L(F);
        }
        (i.x !== C.xSnapped || i.y !== C.ySnapped) && s && d && (a = dt(F.sourceEvent, f), M(C));
      }
    }).on("end", (F) => {
      if (!d || g) {
        g && s.size > 0 && t().updateNodePositions(s, !1);
        return;
      }
      if (u = !1, d = !1, cancelAnimationFrame(l), s.size > 0) {
        const { nodeLookup: O, updateNodePositions: _, onNodeDragStop: z, onSelectionDragStop: P } = t();
        if (y && (_(s, !1), y = !1), o || z || !k && P) {
          const [$, N] = Os({
            nodeId: k,
            dragItems: s,
            nodeLookup: O,
            dragging: !1
          });
          o == null || o(F.sourceEvent, s, $, N), z == null || z(F.sourceEvent, $, N), k || P == null || P(F.sourceEvent, N);
        }
      }
    }).filter((F) => {
      const O = F.target;
      return !F.button && (!m || !hd(O, `.${m}`, v)) && (!p || hd(O, p, v));
    });
    c.call(A);
  }
  function h() {
    c == null || c.on(".drag", null);
  }
  return {
    update: x,
    destroy: h
  };
}
function qk(e, t, n) {
  const r = [], o = {
    x: e.x - n,
    y: e.y - n,
    width: n * 2,
    height: n * 2
  };
  for (const i of t.values())
    kl(o, Oo(i)) > 0 && r.push(i);
  return r;
}
const Jk = 250;
function eS(e, t, n, r) {
  var s, u;
  let o = [], i = 1 / 0;
  const l = qk(e, n, t + Jk);
  for (const a of l) {
    const f = [...((s = a.internals.handleBounds) == null ? void 0 : s.source) ?? [], ...((u = a.internals.handleBounds) == null ? void 0 : u.target) ?? []];
    for (const d of f) {
      if (r.nodeId === d.nodeId && r.type === d.type && r.id === d.id)
        continue;
      const { x: c, y: g } = Yn(a, d, d.position, !0), y = Math.sqrt(Math.pow(c - e.x, 2) + Math.pow(g - e.y, 2));
      y > t || (y < i ? (o = [{ ...d, x: c, y: g }], i = y) : y === i && o.push({ ...d, x: c, y: g }));
    }
  }
  if (!o.length)
    return null;
  if (o.length > 1) {
    const a = r.type === "source" ? "target" : "source";
    return o.find((f) => f.type === a) ?? o[0];
  }
  return o[0];
}
function d0(e, t, n, r, o, i = !1) {
  var a, f, d;
  const l = r.get(e);
  if (!l)
    return null;
  const s = o === "strict" ? (a = l.internals.handleBounds) == null ? void 0 : a[t] : [...((f = l.internals.handleBounds) == null ? void 0 : f.source) ?? [], ...((d = l.internals.handleBounds) == null ? void 0 : d.target) ?? []], u = (n ? s == null ? void 0 : s.find((c) => c.id === n) : s == null ? void 0 : s[0]) ?? null;
  return u && i ? { ...u, ...Yn(l, u, u.position, !0) } : u;
}
function h0(e, t) {
  return e || (t != null && t.classList.contains("target") ? "target" : t != null && t.classList.contains("source") ? "source" : null);
}
function tS(e, t) {
  let n = null;
  return t ? n = !0 : e && !t && (n = !1), n;
}
const p0 = () => !0;
function nS(e, { connectionMode: t, connectionRadius: n, handleId: r, nodeId: o, edgeUpdaterType: i, isTarget: l, domNode: s, nodeLookup: u, lib: a, autoPanOnConnect: f, flowId: d, panBy: c, cancelConnection: g, onConnectStart: y, onConnect: w, onConnectEnd: x, isValidConnection: h = p0, onReconnectEnd: m, updateConnection: p, getTransform: v, getFromHandle: S, autoPanSpeed: k, dragThreshold: E = 1, handleDomNode: M }) {
  const I = t0(e.target);
  let L = 0, A;
  const { x: F, y: O } = dt(e), _ = h0(i, M), z = s == null ? void 0 : s.getBoundingClientRect();
  let P = !1;
  if (!z || !_)
    return;
  const $ = d0(o, _, r, u, t);
  if (!$)
    return;
  let N = dt(e, z), C = !1, T = null, D = !1, H = null;
  function Y() {
    if (!f || !z)
      return;
    const [q, G] = sc(N, z, k);
    c({ x: q, y: G }), L = requestAnimationFrame(Y);
  }
  const B = {
    ...$,
    nodeId: o,
    type: _,
    position: $.position
  }, Z = u.get(o);
  let X = {
    inProgress: !0,
    isValid: null,
    from: Yn(Z, B, Q.Left, !0),
    fromHandle: B,
    fromPosition: B.position,
    fromNode: Z,
    to: N,
    toHandle: null,
    toPosition: td[B.position],
    toNode: null,
    pointer: N
  };
  function j() {
    P = !0, p(X), y == null || y(e, { nodeId: o, handleId: r, handleType: _ });
  }
  E === 0 && j();
  function W(q) {
    if (!P) {
      const { x: ue, y: Ze } = dt(q), wt = ue - F, xt = Ze - O;
      if (!(wt * wt + xt * xt > E * E))
        return;
      j();
    }
    if (!S() || !B) {
      J(q);
      return;
    }
    const G = v();
    N = dt(q, z), A = eS(Zo(N, G, !1, [1, 1]), n, u, B), C || (Y(), C = !0);
    const K = g0(q, {
      handle: A,
      connectionMode: t,
      fromNodeId: o,
      fromHandleId: r,
      fromType: l ? "target" : "source",
      isValidConnection: h,
      doc: I,
      lib: a,
      flowId: d,
      nodeLookup: u
    });
    H = K.handleDomNode, T = K.connection, D = tS(!!A, K.isValid);
    const te = u.get(o), ne = te ? Yn(te, B, Q.Left, !0) : X.from, oe = {
      ...X,
      from: ne,
      isValid: D,
      to: K.toHandle && D ? $r({ x: K.toHandle.x, y: K.toHandle.y }, G) : N,
      toHandle: K.toHandle,
      toPosition: D && K.toHandle ? K.toHandle.position : td[B.position],
      toNode: K.toHandle ? u.get(K.toHandle.nodeId) : null,
      pointer: N
    };
    p(oe), X = oe;
  }
  function J(q) {
    if (!("touches" in q && q.touches.length > 0)) {
      if (P) {
        (A || H) && T && D && (w == null || w(T));
        const { inProgress: G, ...K } = X, te = {
          ...K,
          toPosition: X.toHandle ? X.toPosition : null
        };
        x == null || x(q, te), i && (m == null || m(q, te));
      }
      g(), cancelAnimationFrame(L), C = !1, D = !1, T = null, H = null, I.removeEventListener("mousemove", W), I.removeEventListener("mouseup", J), I.removeEventListener("touchmove", W), I.removeEventListener("touchend", J);
    }
  }
  I.addEventListener("mousemove", W), I.addEventListener("mouseup", J), I.addEventListener("touchmove", W), I.addEventListener("touchend", J);
}
function g0(e, { handle: t, connectionMode: n, fromNodeId: r, fromHandleId: o, fromType: i, doc: l, lib: s, flowId: u, isValidConnection: a = p0, nodeLookup: f }) {
  const d = i === "target", c = t ? l.querySelector(`.${s}-flow__handle[data-id="${u}-${t == null ? void 0 : t.nodeId}-${t == null ? void 0 : t.id}-${t == null ? void 0 : t.type}"]`) : null, { x: g, y } = dt(e), w = l.elementFromPoint(g, y), x = w != null && w.classList.contains(`${s}-flow__handle`) ? w : c, h = {
    handleDomNode: x,
    isValid: !1,
    connection: null,
    toHandle: null
  };
  if (x) {
    const m = h0(void 0, x), p = x.getAttribute("data-nodeid"), v = x.getAttribute("data-handleid"), S = x.classList.contains("connectable"), k = x.classList.contains("connectableend");
    if (!p || !m)
      return h;
    const E = {
      source: d ? p : r,
      sourceHandle: d ? v : o,
      target: d ? r : p,
      targetHandle: d ? o : v
    };
    h.connection = E;
    const I = S && k && (n === Tr.Strict ? d && m === "source" || !d && m === "target" : p !== r || v !== o);
    h.isValid = I && a(E), h.toHandle = d0(p, m, v, f, n, !0);
  }
  return h;
}
const Ku = {
  onPointerDown: nS,
  isValid: g0
};
function rS({ domNode: e, panZoom: t, getTransform: n, getViewScale: r }) {
  const o = We(e);
  function i({ translateExtent: s, width: u, height: a, zoomStep: f = 1, pannable: d = !0, zoomable: c = !0, inversePan: g = !1 }) {
    const y = (p) => {
      if (p.sourceEvent.type !== "wheel" || !t)
        return;
      const v = n(), S = p.sourceEvent.ctrlKey && jo() ? 10 : 1, k = -p.sourceEvent.deltaY * (p.sourceEvent.deltaMode === 1 ? 0.05 : p.sourceEvent.deltaMode ? 1 : 2e-3) * f, E = v[2] * Math.pow(2, k * S);
      t.scaleTo(E);
    };
    let w = [0, 0];
    const x = (p) => {
      (p.sourceEvent.type === "mousedown" || p.sourceEvent.type === "touchstart") && (w = [
        p.sourceEvent.clientX ?? p.sourceEvent.touches[0].clientX,
        p.sourceEvent.clientY ?? p.sourceEvent.touches[0].clientY
      ]);
    }, h = (p) => {
      const v = n();
      if (p.sourceEvent.type !== "mousemove" && p.sourceEvent.type !== "touchmove" || !t)
        return;
      const S = [
        p.sourceEvent.clientX ?? p.sourceEvent.touches[0].clientX,
        p.sourceEvent.clientY ?? p.sourceEvent.touches[0].clientY
      ], k = [S[0] - w[0], S[1] - w[1]];
      w = S;
      const E = r() * Math.max(v[2], Math.log(v[2])) * (g ? -1 : 1), M = {
        x: v[0] - k[0] * E,
        y: v[1] - k[1] * E
      }, I = [
        [0, 0],
        [u, a]
      ];
      t.setViewportConstrained({
        x: M.x,
        y: M.y,
        zoom: v[2]
      }, I, s);
    }, m = Vg().on("start", x).on("zoom", d ? h : null).on("zoom.wheel", c ? y : null);
    o.call(m, {});
  }
  function l() {
    o.on("zoom", null);
  }
  return {
    update: i,
    destroy: l,
    pointer: ut
  };
}
const Gl = (e) => ({
  x: e.x,
  y: e.y,
  zoom: e.k
}), js = ({ x: e, y: t, zoom: n }) => Yl.translate(e, t).scale(n), qt = (e, t) => e.target.closest(`.${t}`), m0 = (e, t) => t === 2 && Array.isArray(e) && e.includes(2), oS = (e) => ((e *= 2) <= 1 ? e * e * e : (e -= 2) * e * e + 2) / 2, Hs = (e, t = 0, n = oS, r = () => {
}) => {
  const o = typeof t == "number" && t > 0;
  return o || r(), o ? e.transition().duration(t).ease(n).on("end", r) : e;
}, y0 = (e) => {
  const t = e.ctrlKey && jo() ? 10 : 1;
  return -e.deltaY * (e.deltaMode === 1 ? 0.05 : e.deltaMode ? 1 : 2e-3) * t;
};
function iS({ zoomPanValues: e, noWheelClassName: t, d3Selection: n, d3Zoom: r, panOnScrollMode: o, panOnScrollSpeed: i, zoomOnPinch: l, onPanZoomStart: s, onPanZoom: u, onPanZoomEnd: a }) {
  return (f) => {
    if (qt(f, t))
      return f.ctrlKey && f.preventDefault(), !1;
    f.preventDefault(), f.stopImmediatePropagation();
    const d = n.property("__zoom").k || 1;
    if (f.ctrlKey && l) {
      const x = ut(f), h = y0(f), m = d * Math.pow(2, h);
      r.scaleTo(n, m, x, f);
      return;
    }
    const c = f.deltaMode === 1 ? 20 : 1;
    let g = o === An.Vertical ? 0 : f.deltaX * c, y = o === An.Horizontal ? 0 : f.deltaY * c;
    !jo() && f.shiftKey && o !== An.Vertical && (g = f.deltaY * c, y = 0), r.translateBy(
      n,
      -(g / d) * i,
      -(y / d) * i,
      // @ts-ignore
      { internal: !0 }
    );
    const w = Gl(n.property("__zoom"));
    clearTimeout(e.panScrollTimeout), e.isPanScrolling ? u == null || u(f, w) : (e.isPanScrolling = !0, s == null || s(f, w)), e.panScrollTimeout = setTimeout(() => {
      a == null || a(f, w), e.isPanScrolling = !1;
    }, 150);
  };
}
function lS({ noWheelClassName: e, preventScrolling: t, d3ZoomHandler: n }) {
  return function(r, o) {
    const i = r.type === "wheel", l = !t && i && !r.ctrlKey, s = qt(r, e);
    if (r.ctrlKey && i && s && r.preventDefault(), l || s)
      return null;
    r.preventDefault(), n.call(this, r, o);
  };
}
function sS({ zoomPanValues: e, onDraggingChange: t, onPanZoomStart: n }) {
  return (r) => {
    var i, l, s;
    if ((i = r.sourceEvent) != null && i.internal)
      return;
    const o = Gl(r.transform);
    e.mouseButton = ((l = r.sourceEvent) == null ? void 0 : l.button) || 0, e.isZoomingOrPanning = !0, e.prevViewport = o, ((s = r.sourceEvent) == null ? void 0 : s.type) === "mousedown" && t(!0), n && (n == null || n(r.sourceEvent, o));
  };
}
function uS({ zoomPanValues: e, panOnDrag: t, onPaneContextMenu: n, onTransformChange: r, onPanZoom: o }) {
  return (i) => {
    var l, s;
    e.usedRightMouseButton = !!(n && m0(t, e.mouseButton ?? 0)), (l = i.sourceEvent) != null && l.sync || r([i.transform.x, i.transform.y, i.transform.k]), o && !((s = i.sourceEvent) != null && s.internal) && (o == null || o(i.sourceEvent, Gl(i.transform)));
  };
}
function aS({ zoomPanValues: e, panOnDrag: t, panOnScroll: n, onDraggingChange: r, onPanZoomEnd: o, onPaneContextMenu: i }) {
  return (l) => {
    var s;
    if (!((s = l.sourceEvent) != null && s.internal) && (e.isZoomingOrPanning = !1, i && m0(t, e.mouseButton ?? 0) && !e.usedRightMouseButton && l.sourceEvent && i(l.sourceEvent), e.usedRightMouseButton = !1, r(!1), o)) {
      const u = Gl(l.transform);
      e.prevViewport = u, clearTimeout(e.timerId), e.timerId = setTimeout(
        () => {
          o == null || o(l.sourceEvent, u);
        },
        // we need a setTimeout for panOnScroll to suppress multiple end events fired during scroll
        n ? 150 : 0
      );
    }
  };
}
function cS({ panActivationKeyPressed: e, zoomActivationKeyPressed: t, zoomOnScroll: n, zoomOnPinch: r, panOnDrag: o, panOnScroll: i, zoomOnDoubleClick: l, userSelectionActive: s, noWheelClassName: u, noPanClassName: a, lib: f, connectionInProgress: d }) {
  return (c) => {
    var h;
    const g = t || n, y = r && c.ctrlKey, w = c.type === "wheel";
    if (c.button === 1 && c.type === "mousedown" && (qt(c, `${f}-flow__node`) || qt(c, `${f}-flow__edge`) || qt(c, `${f}-flow__selection`) || qt(c, `${f}-flow__nodesselection`)))
      return !0;
    if (!o && !g && !i && !l && !r || s || d && !w || qt(c, u) && w || qt(c, a) && (!w || i && w && !t) || !r && c.ctrlKey && w)
      return !1;
    if (!r && c.type === "touchstart" && ((h = c.touches) == null ? void 0 : h.length) > 1)
      return c.preventDefault(), !1;
    if (!g && !i && !y && w || !o && (c.type === "mousedown" || c.type === "touchstart") || Array.isArray(o) && !o.includes(c.button) && c.type === "mousedown")
      return !1;
    const x = Array.isArray(o) && o.includes(c.button) || !c.button || c.button <= 1;
    return (!c.ctrlKey || w || e) && x;
  };
}
function fS({ domNode: e, minZoom: t, maxZoom: n, translateExtent: r, viewport: o, onPanZoom: i, onPanZoomStart: l, onPanZoomEnd: s, onDraggingChange: u }) {
  const a = {
    isZoomingOrPanning: !1,
    usedRightMouseButton: !1,
    prevViewport: {},
    mouseButton: 0,
    timerId: void 0,
    panScrollTimeout: void 0,
    isPanScrolling: !1
  }, f = e.getBoundingClientRect();
  let d = [
    [0, 0],
    [f.width, f.height]
  ];
  const c = typeof ResizeObserver < "u" ? new ResizeObserver((O) => {
    const _ = O[0];
    _ != null && _.contentRect && (d = [
      [0, 0],
      [_.contentRect.width, _.contentRect.height]
    ]);
  }) : null;
  c == null || c.observe(e);
  const g = Vg().extent(() => d).scaleExtent([t, n]).translateExtent(r), y = We(e).call(g);
  v({
    x: o.x,
    y: o.y,
    zoom: br(o.zoom, t, n)
  }, [
    [0, 0],
    [f.width, f.height]
  ], r);
  const w = y.on("wheel.zoom"), x = y.on("dblclick.zoom");
  g.wheelDelta(y0);
  async function h(O, _) {
    return y ? new Promise((z) => {
      g == null || g.interpolate((_ == null ? void 0 : _.interpolate) === "linear" ? ho : Oi).transform(Hs(y, _ == null ? void 0 : _.duration, _ == null ? void 0 : _.ease, () => z(!0)), O);
    }) : !1;
  }
  function m({ noWheelClassName: O, noPanClassName: _, onPaneContextMenu: z, userSelectionActive: P, panOnScroll: $, panOnDrag: N, panOnScrollMode: C, panOnScrollSpeed: T, preventScrolling: D, zoomOnPinch: H, zoomOnScroll: Y, zoomOnDoubleClick: B, panActivationKeyPressed: Z = !1, zoomActivationKeyPressed: ee, lib: X, onTransformChange: j, connectionInProgress: W, paneClickDistance: J, selectionOnDrag: q }) {
    P && !a.isZoomingOrPanning && g.on("zoom", null);
    const G = $ && !ee && !P;
    g.clickDistance(q ? 1 / 0 : !ft(J) || J < 0 ? 0 : J);
    const K = G ? iS({
      zoomPanValues: a,
      noWheelClassName: O,
      d3Selection: y,
      d3Zoom: g,
      panOnScrollMode: C,
      panOnScrollSpeed: T,
      zoomOnPinch: H,
      onPanZoomStart: l,
      onPanZoom: i,
      onPanZoomEnd: s
    }) : lS({
      noWheelClassName: O,
      preventScrolling: D,
      d3ZoomHandler: w
    });
    y.on("wheel.zoom", K, { passive: !1 });
    const te = sS({
      zoomPanValues: a,
      onDraggingChange: u,
      onPanZoomStart: l
    });
    g.on("start", te);
    const ne = uS({
      zoomPanValues: a,
      panOnDrag: N,
      onPaneContextMenu: !!z,
      onPanZoom: i,
      onTransformChange: j
    });
    g.on("zoom", ne);
    const oe = aS({
      zoomPanValues: a,
      panOnDrag: N,
      panOnScroll: $,
      onPaneContextMenu: z,
      onPanZoomEnd: s,
      onDraggingChange: u
    });
    g.on("end", oe);
    const ue = cS({
      panActivationKeyPressed: Z,
      zoomActivationKeyPressed: ee,
      panOnDrag: N,
      zoomOnScroll: Y,
      panOnScroll: $,
      zoomOnDoubleClick: B,
      zoomOnPinch: H,
      userSelectionActive: P,
      noPanClassName: _,
      noWheelClassName: O,
      lib: X,
      connectionInProgress: W
    });
    g.filter(ue), B ? y.on("dblclick.zoom", x) : y.on("dblclick.zoom", null);
  }
  function p() {
    g.on("zoom", null), c == null || c.disconnect();
  }
  async function v(O, _, z) {
    const P = js(O), $ = g == null ? void 0 : g.constrain()(P, _, z);
    return $ && await h($), $;
  }
  async function S(O, _) {
    const z = js(O);
    return await h(z, _), z;
  }
  function k(O) {
    if (y) {
      const _ = js(O), z = y.property("__zoom");
      (z.k !== O.zoom || z.x !== O.x || z.y !== O.y) && (g == null || g.transform(y, _, null, { sync: !0 }));
    }
  }
  function E() {
    const O = y ? Fg(y.node()) : { x: 0, y: 0, k: 1 };
    return { x: O.x, y: O.y, zoom: O.k };
  }
  async function M(O, _) {
    return y ? new Promise((z) => {
      g == null || g.interpolate((_ == null ? void 0 : _.interpolate) === "linear" ? ho : Oi).scaleTo(Hs(y, _ == null ? void 0 : _.duration, _ == null ? void 0 : _.ease, () => z(!0)), O);
    }) : !1;
  }
  async function I(O, _) {
    return y ? new Promise((z) => {
      g == null || g.interpolate((_ == null ? void 0 : _.interpolate) === "linear" ? ho : Oi).scaleBy(Hs(y, _ == null ? void 0 : _.duration, _ == null ? void 0 : _.ease, () => z(!0)), O);
    }) : !1;
  }
  function L(O) {
    g == null || g.scaleExtent(O);
  }
  function A(O) {
    g == null || g.translateExtent(O);
  }
  function F(O) {
    const _ = !ft(O) || O < 0 ? 0 : O;
    g == null || g.clickDistance(_);
  }
  return {
    update: m,
    destroy: p,
    setViewport: S,
    setViewportConstrained: v,
    getViewport: E,
    scaleTo: M,
    scaleBy: I,
    setScaleExtent: L,
    setTranslateExtent: A,
    syncViewport: k,
    setClickDistance: F
  };
}
var Lr;
(function(e) {
  e.Line = "line", e.Handle = "handle";
})(Lr || (Lr = {}));
function dS({ width: e, prevWidth: t, height: n, prevHeight: r, affectsX: o, affectsY: i }) {
  const l = e - t, s = n - r, u = [l > 0 ? 1 : l < 0 ? -1 : 0, s > 0 ? 1 : s < 0 ? -1 : 0];
  return l && o && (u[0] = u[0] * -1), s && i && (u[1] = u[1] * -1), u;
}
function pd(e) {
  const t = e.includes("right") || e.includes("left"), n = e.includes("bottom") || e.includes("top"), r = e.includes("left"), o = e.includes("top");
  return {
    isHorizontal: t,
    isVertical: n,
    affectsX: r,
    affectsY: o
  };
}
function Qt(e, t) {
  return Math.max(0, t - e);
}
function Gt(e, t) {
  return Math.max(0, e - t);
}
function ki(e, t, n) {
  return Math.max(0, t - e, e - n);
}
function gd(e, t) {
  return e ? !t : t;
}
function hS(e, t, n, r, o, i, l, s) {
  let { affectsX: u, affectsY: a } = t;
  const { isHorizontal: f, isVertical: d } = t, c = f && d, { xSnapped: g, ySnapped: y } = n, { minWidth: w, maxWidth: x, minHeight: h, maxHeight: m } = r, { x: p, y: v, width: S, height: k, aspectRatio: E } = e;
  let M = Math.floor(f ? g - e.pointerX : 0), I = Math.floor(d ? y - e.pointerY : 0);
  const L = S + (u ? -M : M), A = k + (a ? -I : I), F = -i[0] * S, O = -i[1] * k;
  let _ = ki(L, w, x), z = ki(A, h, m);
  if (l) {
    let N = 0, C = 0;
    u && M < 0 ? N = Qt(p + M + F, l[0][0]) : !u && M > 0 && (N = Gt(p + L + F, l[1][0])), a && I < 0 ? C = Qt(v + I + O, l[0][1]) : !a && I > 0 && (C = Gt(v + A + O, l[1][1])), _ = Math.max(_, N), z = Math.max(z, C);
  }
  if (s) {
    let N = 0, C = 0;
    u && M > 0 ? N = Gt(p + M, s[0][0]) : !u && M < 0 && (N = Qt(p + L, s[1][0])), a && I > 0 ? C = Gt(v + I, s[0][1]) : !a && I < 0 && (C = Qt(v + A, s[1][1])), _ = Math.max(_, N), z = Math.max(z, C);
  }
  if (o) {
    if (f) {
      const N = ki(L / E, h, m) * E;
      if (_ = Math.max(_, N), l) {
        let C = 0;
        !u && !a || u && !a && c ? C = Gt(v + O + L / E, l[1][1]) * E : C = Qt(v + O + (u ? M : -M) / E, l[0][1]) * E, _ = Math.max(_, C);
      }
      if (s) {
        let C = 0;
        !u && !a || u && !a && c ? C = Qt(v + L / E, s[1][1]) * E : C = Gt(v + (u ? M : -M) / E, s[0][1]) * E, _ = Math.max(_, C);
      }
    }
    if (d) {
      const N = ki(A * E, w, x) / E;
      if (z = Math.max(z, N), l) {
        let C = 0;
        !u && !a || a && !u && c ? C = Gt(p + A * E + F, l[1][0]) / E : C = Qt(p + (a ? I : -I) * E + F, l[0][0]) / E, z = Math.max(z, C);
      }
      if (s) {
        let C = 0;
        !u && !a || a && !u && c ? C = Qt(p + A * E, s[1][0]) / E : C = Gt(p + (a ? I : -I) * E, s[0][0]) / E, z = Math.max(z, C);
      }
    }
  }
  I = I + (I < 0 ? z : -z), M = M + (M < 0 ? _ : -_), o && (c ? L > A * E ? I = (gd(u, a) ? -M : M) / E : M = (gd(u, a) ? -I : I) * E : f ? (I = M / E, a = u) : (M = I * E, u = a));
  const P = u ? p + M : p, $ = a ? v + I : v;
  return {
    width: S + (u ? -M : M),
    height: k + (a ? -I : I),
    x: i[0] * M * (u ? -1 : 1) + P,
    y: i[1] * I * (a ? -1 : 1) + $
  };
}
const v0 = { width: 0, height: 0, x: 0, y: 0 }, pS = {
  ...v0,
  pointerX: 0,
  pointerY: 0,
  aspectRatio: 1
};
function gS(e, t, n) {
  const r = t.position.x + e.position.x, o = t.position.y + e.position.y, i = e.measured.width ?? 0, l = e.measured.height ?? 0, s = n[0] * i, u = n[1] * l;
  return [
    [r - s, o - u],
    [r + i - s, o + l - u]
  ];
}
function mS({ domNode: e, nodeId: t, getStoreItems: n, onChange: r, onEnd: o }) {
  const i = We(e);
  let l = {
    controlDirection: pd("bottom-right"),
    boundaries: {
      minWidth: 0,
      minHeight: 0,
      maxWidth: Number.MAX_VALUE,
      maxHeight: Number.MAX_VALUE
    },
    resizeDirection: void 0,
    keepAspectRatio: !1
  };
  function s({ controlPosition: a, boundaries: f, keepAspectRatio: d, resizeDirection: c, onResizeStart: g, onResize: y, onResizeEnd: w, shouldResize: x }) {
    let h = { ...v0 }, m = { ...pS };
    l = {
      boundaries: f,
      resizeDirection: c,
      keepAspectRatio: d,
      controlDirection: pd(a)
    };
    let p, v = null, S = [], k, E, M;
    const I = yg().on("start", (L) => {
      const { nodeLookup: A, transform: F, snapGrid: O, snapToGrid: _, nodeOrigin: z, paneDomNode: P } = n();
      if (p = A.get(t), !p)
        return;
      v = (P == null ? void 0 : P.getBoundingClientRect()) ?? null;
      const { xSnapped: $, ySnapped: N } = po(L.sourceEvent, {
        transform: F,
        snapGrid: O,
        snapToGrid: _,
        containerBounds: v
      });
      h = {
        width: p.measured.width ?? 0,
        height: p.measured.height ?? 0,
        x: p.position.x ?? 0,
        y: p.position.y ?? 0
      }, m = {
        ...h,
        pointerX: $,
        pointerY: N,
        aspectRatio: h.width / h.height
      }, k = void 0, E = Un(p.extent) ? p.extent : void 0, p.parentId && (p.extent === "parent" || p.expandParent) && (k = A.get(p.parentId)), k && p.extent === "parent" && (E = [
        [0, 0],
        [k.measured.width, k.measured.height]
      ]), S = [], M = void 0;
      for (const [C, T] of A)
        if (T.parentId === t && (S.push({
          id: C,
          position: { ...T.position },
          extent: T.extent
        }), T.extent === "parent" || T.expandParent)) {
          const D = gS(T, p, T.origin ?? z);
          M ? M = [
            [Math.min(D[0][0], M[0][0]), Math.min(D[0][1], M[0][1])],
            [Math.max(D[1][0], M[1][0]), Math.max(D[1][1], M[1][1])]
          ] : M = D;
        }
      g == null || g(L, { ...h });
    }).on("drag", (L) => {
      const { transform: A, snapGrid: F, snapToGrid: O, nodeOrigin: _ } = n(), z = po(L.sourceEvent, {
        transform: A,
        snapGrid: F,
        snapToGrid: O,
        containerBounds: v
      }), P = [];
      if (!p)
        return;
      const { x: $, y: N, width: C, height: T } = h, D = {}, H = p.origin ?? _, { width: Y, height: B, x: Z, y: ee } = hS(m, l.controlDirection, z, l.boundaries, l.keepAspectRatio, H, E, M), X = Y !== C, j = B !== T, W = Z !== $ && X, J = ee !== N && j;
      if (!W && !J && !X && !j)
        return;
      const q = {
        prevValues: { ...h },
        startX: m.x,
        startY: m.y,
        childNodes: S.map((ne) => ({
          ...ne,
          position: { ...ne.position }
        }))
      };
      if ((W || J || H[0] === 1 || H[1] === 1) && (D.x = W ? Z : h.x, D.y = J ? ee : h.y, h.x = D.x, h.y = D.y, S.length > 0)) {
        const ne = Z - $, oe = ee - N;
        for (const ue of S)
          ue.position = {
            x: ue.position.x - ne + H[0] * (Y - C),
            y: ue.position.y - oe + H[1] * (B - T)
          }, P.push(ue);
      }
      if ((X || j) && (D.width = X && (!l.resizeDirection || l.resizeDirection === "horizontal") ? Y : h.width, D.height = j && (!l.resizeDirection || l.resizeDirection === "vertical") ? B : h.height, h.width = D.width, h.height = D.height), k && p.expandParent) {
        const ne = H[0] * (D.width ?? 0);
        D.x && D.x < ne && (h.x = ne, m.x = m.x - (D.x - ne));
        const oe = H[1] * (D.height ?? 0);
        D.y && D.y < oe && (h.y = oe, m.y = m.y - (D.y - oe));
      }
      const G = dS({
        width: h.width,
        prevWidth: C,
        height: h.height,
        prevHeight: T,
        affectsX: l.controlDirection.affectsX,
        affectsY: l.controlDirection.affectsY
      }), K = { ...h, direction: G };
      if ((x == null ? void 0 : x(L, K)) === !1) {
        h = q.prevValues, m.x = q.startX, m.y = q.startY, S.forEach((ne, oe) => {
          ne.position = q.childNodes[oe].position;
        });
        return;
      }
      y == null || y(L, K), r(D, P);
    }).on("end", (L) => {
      w == null || w(L, { ...h }), o == null || o({ ...h });
    });
    i.call(I);
  }
  function u() {
    i.on(".drag", null);
  }
  return {
    update: s,
    destroy: u
  };
}
var w0 = { exports: {} }, x0 = {}, _0 = { exports: {} }, k0 = {};
/**
 * @license React
 * use-sync-external-store-shim.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ar = R;
function yS(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var vS = typeof Object.is == "function" ? Object.is : yS, wS = Ar.useState, xS = Ar.useEffect, _S = Ar.useLayoutEffect, kS = Ar.useDebugValue;
function SS(e, t) {
  var n = t(), r = wS({ inst: { value: n, getSnapshot: t } }), o = r[0].inst, i = r[1];
  return _S(
    function() {
      o.value = n, o.getSnapshot = t, Fs(o) && i({ inst: o });
    },
    [e, n, t]
  ), xS(
    function() {
      return Fs(o) && i({ inst: o }), e(function() {
        Fs(o) && i({ inst: o });
      });
    },
    [e]
  ), kS(n), n;
}
function Fs(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !vS(e, n);
  } catch {
    return !0;
  }
}
function ES(e, t) {
  return t();
}
var CS = typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u" ? ES : SS;
k0.useSyncExternalStore = Ar.useSyncExternalStore !== void 0 ? Ar.useSyncExternalStore : CS;
_0.exports = k0;
var NS = _0.exports;
/**
 * @license React
 * use-sync-external-store-shim/with-selector.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Kl = R, MS = NS;
function zS(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var PS = typeof Object.is == "function" ? Object.is : zS, IS = MS.useSyncExternalStore, TS = Kl.useRef, bS = Kl.useEffect, $S = Kl.useMemo, LS = Kl.useDebugValue;
x0.useSyncExternalStoreWithSelector = function(e, t, n, r, o) {
  var i = TS(null);
  if (i.current === null) {
    var l = { hasValue: !1, value: null };
    i.current = l;
  } else l = i.current;
  i = $S(
    function() {
      function u(g) {
        if (!a) {
          if (a = !0, f = g, g = r(g), o !== void 0 && l.hasValue) {
            var y = l.value;
            if (o(y, g))
              return d = y;
          }
          return d = g;
        }
        if (y = d, PS(f, g)) return y;
        var w = r(g);
        return o !== void 0 && o(y, w) ? (f = g, y) : (f = g, d = w);
      }
      var a = !1, f, d, c = n === void 0 ? null : n;
      return [
        function() {
          return u(t());
        },
        c === null ? void 0 : function() {
          return u(c());
        }
      ];
    },
    [t, n, r, o]
  );
  var s = IS(e, i[0], i[1]);
  return bS(
    function() {
      l.hasValue = !0, l.value = s;
    },
    [s]
  ), LS(s), s;
};
w0.exports = x0;
var AS = w0.exports;
const DS = /* @__PURE__ */ Bd(AS), RS = {}, md = (e) => {
  let t;
  const n = /* @__PURE__ */ new Set(), r = (f, d) => {
    const c = typeof f == "function" ? f(t) : f;
    if (!Object.is(c, t)) {
      const g = t;
      t = d ?? (typeof c != "object" || c === null) ? c : Object.assign({}, t, c), n.forEach((y) => y(t, g));
    }
  }, o = () => t, u = { setState: r, getState: o, getInitialState: () => a, subscribe: (f) => (n.add(f), () => n.delete(f)), destroy: () => {
    (RS ? "production" : void 0) !== "production" && console.warn(
      "[DEPRECATED] The `destroy` method will be unsupported in a future version. Instead use unsubscribe function returned by subscribe. Everything will be garbage-collected if store is garbage-collected."
    ), n.clear();
  } }, a = t = e(r, o, u);
  return u;
}, OS = (e) => e ? md(e) : md, { useDebugValue: jS } = Sy, { useSyncExternalStoreWithSelector: HS } = DS, FS = (e) => e;
function S0(e, t = FS, n) {
  const r = HS(
    e.subscribe,
    e.getState,
    e.getServerState || e.getInitialState,
    t,
    n
  );
  return jS(r), r;
}
const yd = (e, t) => {
  const n = OS(e), r = (o, i = t) => S0(n, o, i);
  return Object.assign(r, n), r;
}, VS = (e, t) => e ? yd(e, t) : yd;
function ye(e, t) {
  if (Object.is(e, t))
    return !0;
  if (typeof e != "object" || e === null || typeof t != "object" || t === null)
    return !1;
  if (e instanceof Map && t instanceof Map) {
    if (e.size !== t.size) return !1;
    for (const [r, o] of e)
      if (!Object.is(o, t.get(r)))
        return !1;
    return !0;
  }
  if (e instanceof Set && t instanceof Set) {
    if (e.size !== t.size) return !1;
    for (const r of e)
      if (!t.has(r))
        return !1;
    return !0;
  }
  const n = Object.keys(e);
  if (n.length !== Object.keys(t).length)
    return !1;
  for (const r of n)
    if (!Object.prototype.hasOwnProperty.call(t, r) || !Object.is(e[r], t[r]))
      return !1;
  return !0;
}
const Zl = R.createContext(null), BS = Zl.Provider, E0 = mt.error001("react");
function le(e, t) {
  const n = R.useContext(Zl);
  if (n === null)
    throw new Error(E0);
  return S0(n, e, t);
}
function de() {
  const e = R.useContext(Zl);
  if (e === null)
    throw new Error(E0);
  return R.useMemo(() => ({
    getState: e.getState,
    setState: e.setState,
    subscribe: e.subscribe
  }), [e]);
}
const vd = { display: "none" }, WS = {
  position: "absolute",
  width: 1,
  height: 1,
  margin: -1,
  border: 0,
  padding: 0,
  overflow: "hidden",
  clip: "rect(0px, 0px, 0px, 0px)",
  clipPath: "inset(100%)"
}, C0 = "react-flow__node-desc", N0 = "react-flow__edge-desc", US = "react-flow__aria-live", YS = (e) => e.ariaLiveMessage, XS = (e) => e.ariaLabelConfig;
function QS({ rfId: e }) {
  const t = le(YS);
  return b.jsx("div", { id: `${US}-${e}`, "aria-live": "assertive", "aria-atomic": "true", style: WS, children: t });
}
function GS({ rfId: e, disableKeyboardA11y: t }) {
  const n = le(XS);
  return b.jsxs(b.Fragment, { children: [b.jsx("div", { id: `${C0}-${e}`, style: vd, children: t ? n["node.a11yDescription.default"] : n["node.a11yDescription.keyboardDisabled"] }), b.jsx("div", { id: `${N0}-${e}`, style: vd, children: n["edge.a11yDescription.default"] }), !t && b.jsx(QS, { rfId: e })] });
}
const ql = R.forwardRef(({ position: e = "top-left", children: t, className: n, style: r, ...o }, i) => {
  const l = `${e}`.split("-");
  return b.jsx("div", { className: _e(["react-flow__panel", n, ...l]), style: r, ref: i, ...o, children: t });
});
ql.displayName = "Panel";
const wd = "https://reactflow.dev?utm_source=attribution";
function KS({ proOptions: e, position: t = "bottom-right" }) {
  return R.useEffect(() => {
  }, []), e != null && e.hideAttribution ? null : b.jsx(ql, { position: t, className: "react-flow__attribution", "data-message": `Please only hide this attribution when you are subscribed to React Flow Pro: ${wd}`, children: b.jsx("a", { href: wd, target: "_blank", rel: "noopener noreferrer", "aria-label": "React Flow attribution", children: "React Flow" }) });
}
const ZS = (e) => {
  const t = [], n = [];
  for (const [, r] of e.nodeLookup)
    r.selected && t.push(r.internals.userNode);
  for (const [, r] of e.edgeLookup)
    r.selected && n.push(r);
  return { selectedNodes: t, selectedEdges: n };
}, Si = (e) => e.id;
function qS(e, t) {
  return ye(e.selectedNodes.map(Si), t.selectedNodes.map(Si)) && ye(e.selectedEdges.map(Si), t.selectedEdges.map(Si));
}
function JS({ onSelectionChange: e }) {
  const t = de(), { selectedNodes: n, selectedEdges: r } = le(ZS, qS);
  return R.useEffect(() => {
    const o = { nodes: n, edges: r };
    e == null || e(o), t.getState().onSelectionChangeHandlers.forEach((i) => i(o));
  }, [n, r, e]), null;
}
const e2 = (e) => !!e.onSelectionChangeHandlers;
function t2({ onSelectionChange: e }) {
  const t = le(e2);
  return e || t ? b.jsx(JS, { onSelectionChange: e }) : null;
}
const M0 = [0, 0], n2 = { x: 0, y: 0, zoom: 1 }, r2 = [
  "nodes",
  "edges",
  "defaultNodes",
  "defaultEdges",
  "onConnect",
  "onConnectStart",
  "onConnectEnd",
  "onClickConnectStart",
  "onClickConnectEnd",
  "nodesDraggable",
  "autoPanOnNodeFocus",
  "nodesConnectable",
  "nodesFocusable",
  "edgesFocusable",
  "edgesReconnectable",
  "elevateNodesOnSelect",
  "elevateEdgesOnSelect",
  "minZoom",
  "maxZoom",
  "nodeExtent",
  "onNodesChange",
  "onEdgesChange",
  "elementsSelectable",
  "connectionMode",
  "snapGrid",
  "snapToGrid",
  "translateExtent",
  "connectOnClick",
  "defaultEdgeOptions",
  "fitView",
  "fitViewOptions",
  "onNodesDelete",
  "onEdgesDelete",
  "onDelete",
  "onNodeDrag",
  "onNodeDragStart",
  "onNodeDragStop",
  "onSelectionDrag",
  "onSelectionDragStart",
  "onSelectionDragStop",
  "onMoveStart",
  "onMove",
  "onMoveEnd",
  "noPanClassName",
  "nodeOrigin",
  "autoPanOnConnect",
  "autoPanOnNodeDrag",
  "onError",
  "connectionRadius",
  "isValidConnection",
  "selectNodesOnDrag",
  "nodeDragThreshold",
  "connectionDragThreshold",
  "onBeforeDelete",
  "debug",
  "autoPanSpeed",
  "ariaLabelConfig",
  "zIndexMode"
], xd = [...r2, "rfId"], o2 = (e) => ({
  setNodes: e.setNodes,
  setEdges: e.setEdges,
  setMinZoom: e.setMinZoom,
  setMaxZoom: e.setMaxZoom,
  setTranslateExtent: e.setTranslateExtent,
  setNodeExtent: e.setNodeExtent,
  reset: e.reset,
  setDefaultNodesAndEdges: e.setDefaultNodesAndEdges
}), _d = {
  /*
   * these are values that are also passed directly to other components
   * than the StoreUpdater. We can reduce the number of setStore calls
   * by setting the same values here as prev fields.
   */
  translateExtent: Do,
  nodeOrigin: M0,
  minZoom: 0.5,
  maxZoom: 2,
  elementsSelectable: !0,
  noPanClassName: "nopan",
  rfId: "1"
};
function i2(e) {
  const { setNodes: t, setEdges: n, setMinZoom: r, setMaxZoom: o, setTranslateExtent: i, setNodeExtent: l, reset: s, setDefaultNodesAndEdges: u } = le(o2, ye), a = de();
  R.useEffect(() => (u(e.defaultNodes, e.defaultEdges), () => {
    f.current = _d, s();
  }), []);
  const f = R.useRef(_d);
  return R.useEffect(
    () => {
      for (const d of xd) {
        const c = e[d], g = f.current[d];
        c !== g && (typeof e[d] > "u" || (d === "nodes" ? t(c) : d === "edges" ? n(c) : d === "minZoom" ? r(c) : d === "maxZoom" ? o(c) : d === "translateExtent" ? i(c) : d === "nodeExtent" ? l(c) : d === "ariaLabelConfig" ? a.setState({ ariaLabelConfig: zk(c) }) : d === "fitView" ? a.setState({ fitViewQueued: c }) : d === "fitViewOptions" ? a.setState({ fitViewOptions: c }) : a.setState({ [d]: c })));
      }
      f.current = e;
    },
    // Only re-run the effect if one of the fields we track changes
    xd.map((d) => e[d])
  ), null;
}
function kd() {
  return typeof window > "u" || !window.matchMedia ? null : window.matchMedia("(prefers-color-scheme: dark)");
}
function l2(e) {
  var r;
  const [t, n] = R.useState(e === "system" ? null : e);
  return R.useEffect(() => {
    if (e !== "system") {
      n(e);
      return;
    }
    const o = kd(), i = () => n(o != null && o.matches ? "dark" : "light");
    return i(), o == null || o.addEventListener("change", i), () => {
      o == null || o.removeEventListener("change", i);
    };
  }, [e]), t !== null ? t : (r = kd()) != null && r.matches ? "dark" : "light";
}
const Sd = typeof document < "u" ? document : null;
function Ho(e = null, t = { target: Sd, actInsideInputWithModifier: !0 }) {
  const [n, r] = R.useState(!1), o = R.useRef(!1), i = R.useRef(/* @__PURE__ */ new Set([])), [l, s] = R.useMemo(() => {
    if (e !== null) {
      const a = (Array.isArray(e) ? e : [e]).filter((d) => typeof d == "string").map((d) => d.replace(/\+/g, `
`).replace(`

`, `
+`).split(`
`)), f = a.reduce((d, c) => d.concat(...c), []);
      return [a, f];
    }
    return [[], []];
  }, [e]);
  return R.useEffect(() => {
    const u = (t == null ? void 0 : t.target) ?? Sd, a = (t == null ? void 0 : t.actInsideInputWithModifier) ?? !0;
    if (e !== null) {
      const f = (g) => {
        var x, h;
        if (o.current = g.ctrlKey || g.metaKey || g.shiftKey || g.altKey, (!o.current || o.current && !a) && n0(g))
          return !1;
        const w = Cd(g.code, s);
        if (i.current.add(g[w]), Ed(l, i.current, !1)) {
          const m = ((h = (x = g.composedPath) == null ? void 0 : x.call(g)) == null ? void 0 : h[0]) || g.target, p = (m == null ? void 0 : m.nodeName) === "BUTTON" || (m == null ? void 0 : m.nodeName) === "A";
          t.preventDefault !== !1 && (o.current || !p) && g.preventDefault(), r(!0);
        }
      }, d = (g) => {
        const y = Cd(g.code, s);
        Ed(l, i.current, !0) ? (r(!1), i.current.clear()) : i.current.delete(g[y]), g.key === "Meta" && i.current.clear(), o.current = !1;
      }, c = () => {
        i.current.clear(), r(!1);
      };
      return u == null || u.addEventListener("keydown", f), u == null || u.addEventListener("keyup", d), window.addEventListener("blur", c), window.addEventListener("contextmenu", c), () => {
        u == null || u.removeEventListener("keydown", f), u == null || u.removeEventListener("keyup", d), window.removeEventListener("blur", c), window.removeEventListener("contextmenu", c);
      };
    }
  }, [e, r]), n;
}
function Ed(e, t, n) {
  return e.filter((r) => n || r.length === t.size).some((r) => r.every((o) => t.has(o)));
}
function Cd(e, t) {
  return t.includes(e) ? "code" : "key";
}
const s2 = () => {
  const e = de();
  return R.useMemo(() => ({
    zoomIn: async (t) => {
      const { panZoom: n } = e.getState();
      return n ? n.scaleBy(1.2, t) : !1;
    },
    zoomOut: async (t) => {
      const { panZoom: n } = e.getState();
      return n ? n.scaleBy(1 / 1.2, t) : !1;
    },
    zoomTo: async (t, n) => {
      const { panZoom: r } = e.getState();
      return r ? r.scaleTo(t, n) : !1;
    },
    getZoom: () => e.getState().transform[2],
    setViewport: async (t, n) => {
      const { transform: [r, o, i], panZoom: l } = e.getState();
      return l ? (await l.setViewport({
        x: t.x ?? r,
        y: t.y ?? o,
        zoom: t.zoom ?? i
      }, n), !0) : !1;
    },
    getViewport: () => {
      const [t, n, r] = e.getState().transform;
      return { x: t, y: n, zoom: r };
    },
    setCenter: async (t, n, r) => e.getState().setCenter(t, n, r),
    fitBounds: async (t, n) => {
      const { width: r, height: o, minZoom: i, maxZoom: l, panZoom: s } = e.getState(), u = uc(t, r, o, i, l, (n == null ? void 0 : n.padding) ?? 0.1);
      return s ? (await s.setViewport(u, {
        duration: n == null ? void 0 : n.duration,
        ease: n == null ? void 0 : n.ease,
        interpolate: n == null ? void 0 : n.interpolate
      }), !0) : !1;
    },
    screenToFlowPosition: (t, n = {}) => {
      const { transform: r, snapGrid: o, snapToGrid: i, domNode: l } = e.getState();
      if (!l)
        return t;
      const { x: s, y: u } = l.getBoundingClientRect(), a = {
        x: t.x - s,
        y: t.y - u
      }, f = n.snapGrid ?? o, d = n.snapToGrid ?? i;
      return Zo(a, r, d, f);
    },
    flowToScreenPosition: (t) => {
      const { transform: n, domNode: r } = e.getState();
      if (!r)
        return t;
      const { x: o, y: i } = r.getBoundingClientRect(), l = $r(t, n);
      return {
        x: l.x + o,
        y: l.y + i
      };
    }
  }), []);
};
function z0(e, t) {
  const n = [], r = /* @__PURE__ */ new Map(), o = [];
  for (const i of e)
    if (i.type === "add") {
      o.push(i);
      continue;
    } else if (i.type === "remove" || i.type === "replace")
      r.set(i.id, [i]);
    else {
      const l = r.get(i.id);
      l ? l.push(i) : r.set(i.id, [i]);
    }
  for (const i of t) {
    const l = r.get(i.id);
    if (!l) {
      n.push(i);
      continue;
    }
    if (l[0].type === "remove")
      continue;
    if (l[0].type === "replace") {
      n.push({ ...l[0].item });
      continue;
    }
    const s = { ...i };
    for (const u of l)
      u2(u, s);
    n.push(s);
  }
  return o.length && o.forEach((i) => {
    i.index !== void 0 ? n.splice(i.index, 0, { ...i.item }) : n.push({ ...i.item });
  }), n;
}
function u2(e, t) {
  switch (e.type) {
    case "select": {
      t.selected = e.selected;
      break;
    }
    case "position": {
      typeof e.position < "u" && (t.position = e.position), typeof e.dragging < "u" && (t.dragging = e.dragging);
      break;
    }
    case "dimensions": {
      typeof e.dimensions < "u" && (t.measured = {
        ...e.dimensions
      }, e.setAttributes && ((e.setAttributes === !0 || e.setAttributes === "width") && (t.width = e.dimensions.width), (e.setAttributes === !0 || e.setAttributes === "height") && (t.height = e.dimensions.height))), typeof e.resizing == "boolean" && (t.resizing = e.resizing);
      break;
    }
  }
}
function a2(e, t) {
  return z0(e, t);
}
function c2(e, t) {
  return z0(e, t);
}
function Nn(e, t) {
  return {
    id: e,
    type: "select",
    selected: t
  };
}
function ar(e, t = /* @__PURE__ */ new Set()) {
  const n = [];
  for (const [r, o] of e) {
    const i = t.has(r);
    !(o.selected === void 0 && !i) && o.selected !== i && n.push(Nn(o.id, i));
  }
  return n;
}
function Nd({ items: e = [], lookup: t }) {
  var o;
  const n = [], r = new Map(e.map((i) => [i.id, i]));
  for (const [i, l] of e.entries()) {
    const s = t.get(l.id), u = ((o = s == null ? void 0 : s.internals) == null ? void 0 : o.userNode) ?? s;
    u !== void 0 && u !== l && n.push({ id: l.id, item: l, type: "replace" }), u === void 0 && n.push({ item: l, type: "add", index: i });
  }
  for (const [i] of t)
    r.get(i) === void 0 && n.push({ id: i, type: "remove" });
  return n;
}
function Md(e) {
  return {
    id: e.id,
    type: "remove"
  };
}
const f2 = Zg();
function d2(e, t, n = {}) {
  return Lk(e, t, {
    ...n,
    onError: n.onError ?? f2
  });
}
const zd = (e) => wk(e), h2 = (e) => Yg(e);
function P0(e) {
  return R.forwardRef(e);
}
const I0 = typeof window < "u" ? R.useLayoutEffect : R.useEffect;
function Pd(e) {
  const [t, n] = R.useState(BigInt(0)), [r] = R.useState(() => p2(() => n((o) => o + BigInt(1))));
  return I0(() => {
    const o = r.get();
    o.length && (e(o), r.reset());
  }, [t]), r;
}
function p2(e) {
  let t = [];
  return {
    get: () => t,
    reset: () => {
      t = [];
    },
    push: (n) => {
      t.push(n), e();
    }
  };
}
const T0 = R.createContext(null);
function g2({ children: e }) {
  const t = de(), n = R.useCallback((s) => {
    const { nodes: u = [], setNodes: a, hasDefaultNodes: f, onNodesChange: d, nodeLookup: c, fitViewQueued: g, onNodesChangeMiddlewareMap: y } = t.getState();
    let w = u;
    for (const h of s)
      w = typeof h == "function" ? h(w) : h;
    let x = Nd({
      items: w,
      lookup: c
    });
    for (const h of y.values())
      x = h(x);
    f && a(w), x.length > 0 ? d == null || d(x) : g && window.requestAnimationFrame(() => {
      const { fitViewQueued: h, nodes: m, setNodes: p } = t.getState();
      h && p(m);
    });
  }, []), r = Pd(n), o = R.useCallback((s) => {
    const { edges: u = [], setEdges: a, hasDefaultEdges: f, onEdgesChange: d, edgeLookup: c } = t.getState();
    let g = u;
    for (const y of s)
      g = typeof y == "function" ? y(g) : y;
    f ? a(g) : d && d(Nd({
      items: g,
      lookup: c
    }));
  }, []), i = Pd(o), l = R.useMemo(() => ({ nodeQueue: r, edgeQueue: i }), []);
  return b.jsx(T0.Provider, { value: l, children: e });
}
function m2() {
  const e = R.useContext(T0);
  if (!e)
    throw new Error("useBatchContext must be used within a BatchProvider");
  return e;
}
const y2 = (e) => !!e.panZoom;
function gc() {
  const e = s2(), t = de(), n = m2(), r = le(y2), o = R.useMemo(() => {
    const i = (d) => t.getState().nodeLookup.get(d), l = (d) => {
      n.nodeQueue.push(d);
    }, s = (d) => {
      n.edgeQueue.push(d);
    }, u = (d) => {
      var h, m;
      const { nodeLookup: c, nodeOrigin: g } = t.getState(), y = zd(d) ? d : c.get(d.id), w = y.parentId ? Jg(y.position, y.measured, y.parentId, c, g) : y.position, x = {
        ...y,
        position: w,
        width: ((h = y.measured) == null ? void 0 : h.width) ?? y.width,
        height: ((m = y.measured) == null ? void 0 : m.height) ?? y.height
      };
      return Oo(x, y.parentId ? void 0 : g);
    }, a = (d, c, g = { replace: !1 }) => {
      l((y) => y.map((w) => {
        if (w.id === d) {
          const x = typeof c == "function" ? c(w) : c;
          return g.replace && zd(x) ? x : { ...w, ...x };
        }
        return w;
      }));
    }, f = (d, c, g = { replace: !1 }) => {
      s((y) => y.map((w) => {
        if (w.id === d) {
          const x = typeof c == "function" ? c(w) : c;
          return g.replace && h2(x) ? x : { ...w, ...x };
        }
        return w;
      }));
    };
    return {
      getNodes: () => t.getState().nodes.map((d) => ({ ...d })),
      getNode: (d) => {
        var c;
        return (c = i(d)) == null ? void 0 : c.internals.userNode;
      },
      getInternalNode: i,
      getEdges: () => {
        const { edges: d = [] } = t.getState();
        return d.map((c) => ({ ...c }));
      },
      getEdge: (d) => t.getState().edgeLookup.get(d),
      setNodes: l,
      setEdges: s,
      addNodes: (d) => {
        const c = Array.isArray(d) ? d : [d];
        n.nodeQueue.push((g) => [...g, ...c]);
      },
      addEdges: (d) => {
        const c = Array.isArray(d) ? d : [d];
        n.edgeQueue.push((g) => [...g, ...c]);
      },
      toObject: () => {
        const { nodes: d = [], edges: c = [], transform: g } = t.getState(), [y, w, x] = g;
        return {
          nodes: d.map((h) => ({ ...h })),
          edges: c.map((h) => ({ ...h })),
          viewport: {
            x: y,
            y: w,
            zoom: x
          }
        };
      },
      deleteElements: async ({ nodes: d = [], edges: c = [] }) => {
        const { nodes: g, edges: y, onNodesDelete: w, onEdgesDelete: x, triggerNodeChanges: h, triggerEdgeChanges: m, onDelete: p, onBeforeDelete: v } = t.getState(), { nodes: S, edges: k } = await Ek({
          nodesToRemove: d,
          edgesToRemove: c,
          nodes: g,
          edges: y,
          onBeforeDelete: v
        }), E = k.length > 0, M = S.length > 0;
        if (E) {
          const I = k.map(Md);
          x == null || x(k), m(I);
        }
        if (M) {
          const I = S.map(Md);
          w == null || w(S), h(I);
        }
        return (M || E) && (p == null || p({ nodes: S, edges: k })), { deletedNodes: S, deletedEdges: k };
      },
      /**
       * Partial is defined as "the 2 nodes/areas are intersecting partially".
       * If a is contained in b or b is contained in a, they are both
       * considered fully intersecting.
       */
      getIntersectingNodes: (d, c = !0, g) => {
        const y = rd(d), w = y ? d : u(d), x = g !== void 0;
        if (!w)
          return [];
        const { nodeOrigin: h } = t.getState();
        return (g || t.getState().nodes).filter((m) => {
          const p = t.getState().nodeLookup.get(m.id);
          if (p && !y && (m.id === d.id || !p.internals.positionAbsolute))
            return !1;
          const v = Oo(x ? m : p, h), S = kl(v, w);
          return c && S > 0 || S >= v.width * v.height || S >= w.width * w.height;
        });
      },
      isNodeIntersecting: (d, c, g = !0) => {
        const w = rd(d) ? d : u(d);
        if (!w)
          return !1;
        const x = kl(w, c);
        return g && x > 0 || x >= c.width * c.height || x >= w.width * w.height;
      },
      updateNode: a,
      updateNodeData: (d, c, g = { replace: !1 }) => {
        a(d, (y) => {
          const w = typeof c == "function" ? c(y) : c;
          return g.replace ? { ...y, data: w } : { ...y, data: { ...y.data, ...w } };
        }, g);
      },
      updateEdge: f,
      updateEdgeData: (d, c, g = { replace: !1 }) => {
        f(d, (y) => {
          const w = typeof c == "function" ? c(y) : c;
          return g.replace ? { ...y, data: w } : { ...y, data: { ...y.data, ...w } };
        }, g);
      },
      getNodesBounds: (d) => {
        const { nodeLookup: c, nodeOrigin: g } = t.getState();
        return xk(d, { nodeLookup: c, nodeOrigin: g });
      },
      getHandleConnections: ({ type: d, id: c, nodeId: g }) => {
        var y;
        return Array.from(((y = t.getState().connectionLookup.get(`${g}-${d}${c ? `-${c}` : ""}`)) == null ? void 0 : y.values()) ?? []);
      },
      getNodeConnections: ({ type: d, handleId: c, nodeId: g }) => {
        var y;
        return Array.from(((y = t.getState().connectionLookup.get(`${g}${d ? c ? `-${d}-${c}` : `-${d}` : ""}`)) == null ? void 0 : y.values()) ?? []);
      },
      fitView: async (d) => {
        const c = t.getState().fitViewResolver ?? Mk();
        return t.setState({ fitViewQueued: !0, fitViewOptions: d, fitViewResolver: c }), n.nodeQueue.push((g) => [...g]), c.promise;
      }
    };
  }, []);
  return R.useMemo(() => ({
    ...o,
    ...e,
    viewportInitialized: r
  }), [r]);
}
const Id = (e) => e.selected, v2 = typeof window < "u" ? window : void 0;
function w2({ deleteKeyCode: e, multiSelectionKeyCode: t }) {
  const n = de(), { deleteElements: r } = gc(), o = Ho(e, { actInsideInputWithModifier: !1 }), i = Ho(t, { target: v2 });
  R.useEffect(() => {
    if (o) {
      const { edges: l, nodes: s } = n.getState();
      r({ nodes: s.filter(Id), edges: l.filter(Id) }), n.setState({ nodesSelectionActive: !1 });
    }
  }, [o]), R.useEffect(() => {
    n.setState({ multiSelectionActive: i });
  }, [i]);
}
function x2(e) {
  const t = de();
  R.useEffect(() => {
    const n = () => {
      var o, i, l, s;
      if (!e.current || !(((i = (o = e.current).checkVisibility) == null ? void 0 : i.call(o)) ?? !0))
        return !1;
      const r = ac(e.current);
      (r.height === 0 || r.width === 0) && ((s = (l = t.getState()).onError) == null || s.call(l, "004", mt.error004())), t.setState({ width: r.width || 500, height: r.height || 500 });
    };
    if (e.current) {
      n(), window.addEventListener("resize", n);
      const r = new ResizeObserver(() => n());
      return r.observe(e.current), () => {
        window.removeEventListener("resize", n), r.disconnect();
      };
    }
  }, []);
}
const Jl = {
  position: "absolute",
  width: "100%",
  height: "100%",
  top: 0,
  left: 0
}, _2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  lib: e.lib,
  connectionInProgress: e.connection.inProgress
});
function k2({ onPaneContextMenu: e, zoomOnScroll: t = !0, zoomOnPinch: n = !0, panOnScroll: r = !1, panActivationKeyPressed: o, panOnScrollSpeed: i = 0.5, panOnScrollMode: l = An.Free, zoomOnDoubleClick: s = !0, panOnDrag: u = !0, defaultViewport: a, translateExtent: f, minZoom: d, maxZoom: c, zoomActivationKeyCode: g, preventScrolling: y = !0, children: w, noWheelClassName: x, noPanClassName: h, onViewportChange: m, isControlledViewport: p, paneClickDistance: v, selectionOnDrag: S }) {
  const k = de(), E = R.useRef(null), { userSelectionActive: M, lib: I, connectionInProgress: L } = le(_2, ye), A = Ho(g), F = R.useRef();
  x2(E);
  const O = R.useCallback((_) => {
    m == null || m({ x: _[0], y: _[1], zoom: _[2] }), p || k.setState({ transform: _ });
  }, [m, p]);
  return R.useEffect(() => {
    if (E.current) {
      F.current = fS({
        domNode: E.current,
        minZoom: d,
        maxZoom: c,
        translateExtent: f,
        viewport: a,
        onDraggingChange: ($) => k.setState((N) => N.paneDragging === $ ? N : { paneDragging: $ }),
        onPanZoomStart: ($, N) => {
          const { onViewportChangeStart: C, onMoveStart: T } = k.getState();
          T == null || T($, N), C == null || C(N);
        },
        onPanZoom: ($, N) => {
          const { onViewportChange: C, onMove: T } = k.getState();
          T == null || T($, N), C == null || C(N);
        },
        onPanZoomEnd: ($, N) => {
          const { onViewportChangeEnd: C, onMoveEnd: T } = k.getState();
          T == null || T($, N), C == null || C(N);
        }
      });
      const { x: _, y: z, zoom: P } = F.current.getViewport();
      return k.setState({
        panZoom: F.current,
        transform: [_, z, P],
        domNode: E.current.closest(".react-flow")
      }), () => {
        var $;
        ($ = F.current) == null || $.destroy();
      };
    }
  }, []), R.useEffect(() => {
    var _;
    (_ = F.current) == null || _.update({
      onPaneContextMenu: e,
      zoomOnScroll: t,
      zoomOnPinch: n,
      panOnScroll: r,
      panActivationKeyPressed: o,
      panOnScrollSpeed: i,
      panOnScrollMode: l,
      zoomOnDoubleClick: s,
      panOnDrag: u,
      zoomActivationKeyPressed: A,
      preventScrolling: y,
      noPanClassName: h,
      userSelectionActive: M,
      noWheelClassName: x,
      lib: I,
      onTransformChange: O,
      connectionInProgress: L,
      selectionOnDrag: S,
      paneClickDistance: v
    });
  }, [
    e,
    t,
    n,
    r,
    o,
    i,
    l,
    s,
    u,
    A,
    y,
    h,
    M,
    x,
    I,
    O,
    L,
    S,
    v
  ]), b.jsx("div", { className: "react-flow__renderer", ref: E, style: Jl, children: w });
}
const S2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  userSelectionRect: e.userSelectionRect
});
function E2() {
  const { userSelectionActive: e, userSelectionRect: t } = le(S2, ye);
  return e && t ? b.jsx("div", { className: "react-flow__selection react-flow__container", style: {
    width: t.width,
    height: t.height,
    transform: `translate(${t.x}px, ${t.y}px)`
  } }) : null;
}
const Vs = (e, t) => (n) => {
  n.target === t.current && (e == null || e(n));
}, C2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  elementsSelectable: e.elementsSelectable,
  dragging: e.paneDragging,
  panBy: e.panBy,
  autoPanSpeed: e.autoPanSpeed
});
function N2({ isSelecting: e, selectionKeyPressed: t, selectionMode: n = Ro.Full, panOnDrag: r, autoPanOnSelection: o, paneClickDistance: i, selectionOnDrag: l, onSelectionStart: s, onSelectionEnd: u, onPaneClick: a, onPaneContextMenu: f, onPaneScroll: d, onPaneMouseEnter: c, onPaneMouseMove: g, onPaneMouseLeave: y, children: w }) {
  const x = R.useRef(0), h = de(), { userSelectionActive: m, elementsSelectable: p, dragging: v, panBy: S, autoPanSpeed: k } = le(C2, ye), E = p && (e || m), M = R.useRef(null), I = R.useRef(), L = R.useRef(/* @__PURE__ */ new Set()), A = R.useRef(/* @__PURE__ */ new Set()), F = R.useRef(!1), O = R.useRef(!1), _ = R.useRef({ x: 0, y: 0 }), z = R.useRef(!1), P = (j) => {
    if (O.current || F.current || h.getState().connection.inProgress) {
      O.current = !1, F.current = !1;
      return;
    }
    const { connectionClickStartHandle: W, connection: J, onClickConnectEnd: q, resetSelectedElements: G } = h.getState();
    if (W) {
      const K = structuredClone(J);
      delete K.inProgress, K.toPosition = K.toHandle ? K.toHandle.position : null, q == null || q(j.nativeEvent, K), h.setState({ connectionClickStartHandle: null });
    }
    a == null || a(j), G(), h.setState({ nodesSelectionActive: !1 });
  }, $ = (j) => {
    if (Array.isArray(r) && (r != null && r.includes(2))) {
      j.preventDefault();
      return;
    }
    f == null || f(j);
  }, N = d ? (j) => d(j) : void 0, C = (j) => {
    O.current && (j.stopPropagation(), O.current = !1);
  }, T = (j) => {
    var ue, Ze;
    if (j.pointerType === "touch" && r !== !1 && !t)
      return;
    const { domNode: W, transform: J } = h.getState();
    if (I.current = W == null ? void 0 : W.getBoundingClientRect(), !I.current)
      return;
    const q = j.target === M.current;
    if (!q && !!j.target.closest(".nokey") || !e || !(l && q || t) || j.button !== 0 || !j.isPrimary)
      return;
    (Ze = (ue = j.target) == null ? void 0 : ue.setPointerCapture) == null || Ze.call(ue, j.pointerId), O.current = !1;
    const { x: te, y: ne } = dt(j.nativeEvent, I.current), oe = Zo({ x: te, y: ne }, J);
    h.setState({
      userSelectionRect: {
        width: 0,
        height: 0,
        startX: oe.x,
        startY: oe.y,
        x: te,
        y: ne
      }
    }), q || (j.stopPropagation(), j.preventDefault());
  };
  function D(j, W) {
    const { userSelectionRect: J } = h.getState();
    if (!J)
      return;
    const { transform: q, nodeLookup: G, edgeLookup: K, connectionLookup: te, triggerNodeChanges: ne, triggerEdgeChanges: oe, defaultEdgeOptions: ue } = h.getState(), Ze = { x: J.startX, y: J.startY }, { x: wt, y: xt } = $r(Ze, q), It = {
      startX: Ze.x,
      startY: Ze.y,
      x: j < wt ? j : wt,
      y: W < xt ? W : xt,
      width: Math.abs(j - wt),
      height: Math.abs(W - xt)
    }, Hr = L.current, _n = A.current;
    L.current = new Set(lc(G, It, q, n === Ro.Partial, !0).map((ot) => ot.id)), A.current = /* @__PURE__ */ new Set();
    const kn = (ue == null ? void 0 : ue.selectable) ?? !0;
    for (const ot of L.current) {
      const Tt = te.get(ot);
      if (Tt)
        for (const { edgeId: bt } of Tt.values()) {
          const Sn = K.get(bt);
          Sn && (Sn.selectable ?? kn) && A.current.add(bt);
        }
    }
    if (!od(Hr, L.current)) {
      const ot = ar(G, L.current);
      ne(ot);
    }
    if (!od(_n, A.current)) {
      const ot = ar(K, A.current);
      oe(ot);
    }
    h.setState({
      userSelectionRect: It,
      userSelectionActive: !0,
      nodesSelectionActive: !1
    });
  }
  function H() {
    if (!o || !I.current)
      return;
    const [j, W] = sc(_.current, I.current, k);
    S({ x: j, y: W }).then((J) => {
      if (!O.current || !J) {
        x.current = requestAnimationFrame(H);
        return;
      }
      const { x: q, y: G } = _.current;
      D(q, G), x.current = requestAnimationFrame(H);
    });
  }
  const Y = () => {
    cancelAnimationFrame(x.current), x.current = 0, z.current = !1;
  };
  R.useEffect(() => () => Y(), []);
  const B = (j) => {
    const { userSelectionRect: W, transform: J, resetSelectedElements: q } = h.getState();
    if (!I.current || !W)
      return;
    const { x: G, y: K } = dt(j.nativeEvent, I.current);
    _.current = { x: G, y: K };
    const te = $r({ x: W.startX, y: W.startY }, J);
    if (!O.current) {
      const ne = t ? 0 : i;
      if (Math.hypot(G - te.x, K - te.y) <= ne)
        return;
      q(), s == null || s(j);
    }
    O.current = !0, z.current || (H(), z.current = !0), D(G, K);
  }, Z = (j) => {
    var W, J;
    if (!E) {
      j.target === M.current && h.getState().connection.inProgress && (F.current = !0);
      return;
    }
    j.button === 0 && ((J = (W = j.target) == null ? void 0 : W.releasePointerCapture) == null || J.call(W, j.pointerId), !m && j.target === M.current && h.getState().userSelectionRect && (P == null || P(j)), h.setState({
      userSelectionActive: !1,
      userSelectionRect: null
    }), O.current && (u == null || u(j), h.setState({
      nodesSelectionActive: L.current.size > 0
    })), Y());
  }, ee = (j) => {
    var W, J;
    (J = (W = j.target) == null ? void 0 : W.releasePointerCapture) == null || J.call(W, j.pointerId), Y();
  }, X = r === !0 || Array.isArray(r) && r.includes(0);
  return b.jsxs("div", { className: _e(["react-flow__pane", { draggable: X, dragging: v, selection: e }]), onClick: E ? void 0 : Vs(P, M), onContextMenu: Vs($, M), onWheel: Vs(N, M), onPointerEnter: E ? void 0 : c, onPointerMove: E ? B : g, onPointerUp: Z, onPointerCancel: E ? ee : void 0, onPointerDownCapture: E ? T : void 0, onClickCapture: E ? C : void 0, onPointerLeave: y, ref: M, style: Jl, children: [w, b.jsx(E2, {})] });
}
function Zu({ id: e, store: t, unselect: n = !1, nodeRef: r }) {
  const { addSelectedNodes: o, unselectNodesAndEdges: i, multiSelectionActive: l, nodeLookup: s, onError: u } = t.getState(), a = s.get(e);
  if (!a) {
    u == null || u("012", mt.error012(e));
    return;
  }
  t.setState({ nodesSelectionActive: !1 }), a.selected ? (n || a.selected && l) && (i({ nodes: [a], edges: [] }), requestAnimationFrame(() => {
    var f;
    return (f = r == null ? void 0 : r.current) == null ? void 0 : f.blur();
  })) : o([e]);
}
function b0({ nodeRef: e, disabled: t = !1, noDragClassName: n, handleSelector: r, nodeId: o, isSelectable: i, nodeClickDistance: l }) {
  const s = de(), [u, a] = R.useState(!1), f = R.useRef();
  return R.useEffect(() => {
    if (!t)
      return f.current = Zk({
        getStoreItems: () => s.getState(),
        onNodeMouseDown: (d) => {
          Zu({
            id: d,
            store: s,
            nodeRef: e
          });
        },
        onDragStart: () => {
          a(!0);
        },
        onDragStop: () => {
          a(!1);
        }
      }), () => {
        var d;
        (d = f.current) == null || d.destroy(), f.current = void 0;
      };
  }, [t, s, e]), R.useEffect(() => {
    t || !e.current || !f.current || f.current.update({
      noDragClassName: n,
      handleSelector: r,
      domNode: e.current,
      isSelectable: i,
      nodeId: o,
      nodeClickDistance: l
    });
  }, [n, r, t, i, e, o, l]), u;
}
const M2 = (e) => (t) => t.selected && (t.draggable || e && typeof t.draggable > "u");
function $0() {
  const e = de();
  return R.useCallback((n) => {
    const { nodeExtent: r, snapToGrid: o, snapGrid: i, nodesDraggable: l, onError: s, updateNodePositions: u, nodeLookup: a, nodeOrigin: f } = e.getState(), d = /* @__PURE__ */ new Map(), c = M2(l), g = o ? i[0] : 5, y = o ? i[1] : 5, w = n.direction.x * g * n.factor, x = n.direction.y * y * n.factor;
    for (const [, h] of a) {
      if (!c(h))
        continue;
      let m = {
        x: h.internals.positionAbsolute.x + w,
        y: h.internals.positionAbsolute.y + x
      };
      o && (m = Ko(m, i));
      const { position: p, positionAbsolute: v } = Xg({
        nodeId: h.id,
        nextPosition: m,
        nodeLookup: a,
        nodeExtent: r,
        nodeOrigin: f,
        onError: s
      });
      h.position = p, h.internals.positionAbsolute = v, d.set(h.id, h);
    }
    u(d);
  }, []);
}
const mc = R.createContext(null), z2 = mc.Provider;
mc.Consumer;
const L0 = () => R.useContext(mc), P2 = (e) => ({
  connectOnClick: e.connectOnClick,
  noPanClassName: e.noPanClassName,
  rfId: e.rfId
}), A0 = R.createContext(null);
function I2({ children: e }) {
  const t = le(P2, ye);
  return b.jsx(A0.Provider, { value: t, children: e });
}
function T2() {
  const e = R.useContext(A0);
  if (!e)
    throw new Error("useHandleConfig must be used within a HandleConfigProvider");
  return e;
}
const b2 = {
  connectingFrom: !1,
  connectingTo: !1,
  clickConnecting: !1,
  isPossibleEndHandle: !0,
  connectionInProcess: !1,
  clickConnectionInProcess: !1,
  valid: !1
}, $2 = (e, t, n) => (r) => {
  const { connectionClickStartHandle: o, connectionMode: i, connection: l } = r, { fromHandle: s, toHandle: u, isValid: a } = l;
  if (!s && !o)
    return b2;
  const f = (u == null ? void 0 : u.nodeId) === e && (u == null ? void 0 : u.id) === t && (u == null ? void 0 : u.type) === n;
  return {
    connectingFrom: (s == null ? void 0 : s.nodeId) === e && (s == null ? void 0 : s.id) === t && (s == null ? void 0 : s.type) === n,
    connectingTo: f,
    clickConnecting: (o == null ? void 0 : o.nodeId) === e && (o == null ? void 0 : o.id) === t && (o == null ? void 0 : o.type) === n,
    isPossibleEndHandle: i === Tr.Strict ? (s == null ? void 0 : s.type) !== n : e !== (s == null ? void 0 : s.nodeId) || t !== (s == null ? void 0 : s.id),
    connectionInProcess: !!s,
    clickConnectionInProcess: !!o,
    valid: f && a
  };
};
function L2({ type: e = "source", position: t = Q.Top, isValidConnection: n, isConnectable: r = !0, isConnectableStart: o = !0, isConnectableEnd: i = !0, id: l, onConnect: s, children: u, className: a, onMouseDown: f, onTouchStart: d, ...c }, g) {
  var z, P;
  const y = l || null, w = e === "target", x = de(), h = L0(), { connectOnClick: m, noPanClassName: p, rfId: v } = T2(), { connectingFrom: S, connectingTo: k, clickConnecting: E, isPossibleEndHandle: M, connectionInProcess: I, clickConnectionInProcess: L, valid: A } = le($2(h, y, e), ye);
  h || (P = (z = x.getState()).onError) == null || P.call(z, "010", mt.error010());
  const F = ($) => {
    const { defaultEdgeOptions: N, onConnect: C, hasDefaultEdges: T } = x.getState(), D = {
      ...N,
      ...$
    };
    if (T) {
      const { edges: H, setEdges: Y, onError: B } = x.getState();
      Y(d2(D, H, { onError: B }));
    }
    C == null || C(D), s == null || s(D);
  }, O = ($) => {
    if (!h)
      return;
    const N = r0($.nativeEvent);
    if (o && (N && $.button === 0 || !N)) {
      const C = x.getState();
      Ku.onPointerDown($.nativeEvent, {
        handleDomNode: $.currentTarget,
        autoPanOnConnect: C.autoPanOnConnect,
        connectionMode: C.connectionMode,
        connectionRadius: C.connectionRadius,
        domNode: C.domNode,
        nodeLookup: C.nodeLookup,
        lib: C.lib,
        isTarget: w,
        handleId: y,
        nodeId: h,
        flowId: C.rfId,
        panBy: C.panBy,
        cancelConnection: C.cancelConnection,
        onConnectStart: C.onConnectStart,
        onConnectEnd: (...T) => {
          var D, H;
          return (H = (D = x.getState()).onConnectEnd) == null ? void 0 : H.call(D, ...T);
        },
        updateConnection: C.updateConnection,
        onConnect: F,
        isValidConnection: n || ((...T) => {
          var D, H;
          return ((H = (D = x.getState()).isValidConnection) == null ? void 0 : H.call(D, ...T)) ?? !0;
        }),
        getTransform: () => x.getState().transform,
        getFromHandle: () => x.getState().connection.fromHandle,
        autoPanSpeed: C.autoPanSpeed,
        dragThreshold: C.connectionDragThreshold
      });
    }
    N ? f == null || f($) : d == null || d($);
  }, _ = ($) => {
    const { onClickConnectStart: N, onClickConnectEnd: C, connectionClickStartHandle: T, connectionMode: D, isValidConnection: H, lib: Y, rfId: B, nodeLookup: Z, connection: ee } = x.getState();
    if (!h || !T && !o)
      return;
    if (!T) {
      N == null || N($.nativeEvent, { nodeId: h, handleId: y, handleType: e }), x.setState({ connectionClickStartHandle: { nodeId: h, type: e, id: y } });
      return;
    }
    const X = t0($.target), j = n || H, { connection: W, isValid: J } = Ku.isValid($.nativeEvent, {
      handle: {
        nodeId: h,
        id: y,
        type: e
      },
      connectionMode: D,
      fromNodeId: T.nodeId,
      fromHandleId: T.id || null,
      fromType: T.type,
      isValidConnection: j,
      flowId: B,
      doc: X,
      lib: Y,
      nodeLookup: Z
    });
    J && W && F(W);
    const q = structuredClone(ee);
    delete q.inProgress, q.toPosition = q.toHandle ? q.toHandle.position : null, C == null || C($, q), x.setState({ connectionClickStartHandle: null });
  };
  return b.jsx("div", { "data-handleid": y, "data-nodeid": h, "data-handlepos": t, "data-id": `${v}-${h}-${y}-${e}`, className: _e([
    "react-flow__handle",
    `react-flow__handle-${t}`,
    "nodrag",
    p,
    a,
    {
      source: !w,
      target: w,
      connectable: r,
      connectablestart: o,
      connectableend: i,
      clickconnecting: E,
      connectingfrom: S,
      connectingto: k,
      valid: A,
      /*
       * shows where you can start a connection from
       * and where you can end it while connecting
       */
      connectionindicator: r && (!I || M) && (I || L ? i : o)
    }
  ]), onMouseDown: O, onTouchStart: O, onClick: m ? _ : void 0, ref: g, ...c, children: u });
}
const mn = R.memo(P0(L2));
function A2({ data: e, isConnectable: t, sourcePosition: n = Q.Bottom }) {
  return b.jsxs(b.Fragment, { children: [e == null ? void 0 : e.label, b.jsx(mn, { type: "source", position: n, isConnectable: t })] });
}
function D2({ data: e, isConnectable: t, targetPosition: n = Q.Top, sourcePosition: r = Q.Bottom }) {
  return b.jsxs(b.Fragment, { children: [b.jsx(mn, { type: "target", position: n, isConnectable: t }), e == null ? void 0 : e.label, b.jsx(mn, { type: "source", position: r, isConnectable: t })] });
}
function R2() {
  return null;
}
function O2({ data: e, isConnectable: t, targetPosition: n = Q.Top }) {
  return b.jsxs(b.Fragment, { children: [b.jsx(mn, { type: "target", position: n, isConnectable: t }), e == null ? void 0 : e.label] });
}
const Sl = {
  ArrowUp: { x: 0, y: -1 },
  ArrowDown: { x: 0, y: 1 },
  ArrowLeft: { x: -1, y: 0 },
  ArrowRight: { x: 1, y: 0 }
}, Td = {
  input: A2,
  default: D2,
  output: O2,
  group: R2
};
function j2(e) {
  var t, n, r, o;
  return e.internals.handleBounds === void 0 ? {
    width: e.width ?? e.initialWidth ?? ((t = e.style) == null ? void 0 : t.width),
    height: e.height ?? e.initialHeight ?? ((n = e.style) == null ? void 0 : n.height)
  } : {
    width: e.width ?? ((r = e.style) == null ? void 0 : r.width),
    height: e.height ?? ((o = e.style) == null ? void 0 : o.height)
  };
}
const H2 = (e) => {
  const { width: t, height: n, x: r, y: o } = Go(e.nodeLookup, {
    filter: (i) => !!i.selected
  });
  return {
    width: ft(t) ? t : null,
    height: ft(n) ? n : null,
    userSelectionActive: e.userSelectionActive,
    transformString: `translate(${e.transform[0]}px,${e.transform[1]}px) scale(${e.transform[2]}) translate(${r}px,${o}px)`
  };
};
function F2({ onSelectionContextMenu: e, noPanClassName: t, disableKeyboardA11y: n }) {
  const r = de(), { width: o, height: i, transformString: l, userSelectionActive: s } = le(H2, ye), u = $0(), a = R.useRef(null);
  R.useEffect(() => {
    var g;
    n || (g = a.current) == null || g.focus({
      preventScroll: !0
    });
  }, [n]);
  const f = !s && o !== null && i !== null;
  if (b0({
    nodeRef: a,
    disabled: !f
  }), !f)
    return null;
  const d = e ? (g) => {
    const y = r.getState().nodes.filter((w) => w.selected);
    e(g, y);
  } : void 0, c = (g) => {
    Object.prototype.hasOwnProperty.call(Sl, g.key) && (g.preventDefault(), u({
      direction: Sl[g.key],
      factor: g.shiftKey ? 4 : 1
    }));
  };
  return b.jsx("div", { className: _e(["react-flow__nodesselection", "react-flow__container", t]), style: {
    transform: l
  }, children: b.jsx("div", { ref: a, className: "react-flow__nodesselection-rect", onContextMenu: d, tabIndex: n ? void 0 : -1, onKeyDown: n ? void 0 : c, style: {
    width: o,
    height: i
  } }) });
}
const bd = typeof window < "u" ? window : void 0, V2 = (e) => ({ nodesSelectionActive: e.nodesSelectionActive, userSelectionActive: e.userSelectionActive });
function D0({ children: e, onPaneClick: t, onPaneMouseEnter: n, onPaneMouseMove: r, onPaneMouseLeave: o, onPaneContextMenu: i, onPaneScroll: l, paneClickDistance: s, deleteKeyCode: u, selectionKeyCode: a, selectionOnDrag: f, selectionMode: d, onSelectionStart: c, onSelectionEnd: g, multiSelectionKeyCode: y, panActivationKeyCode: w, zoomActivationKeyCode: x, elementsSelectable: h, zoomOnScroll: m, zoomOnPinch: p, panOnScroll: v, panOnScrollSpeed: S, panOnScrollMode: k, zoomOnDoubleClick: E, panOnDrag: M, autoPanOnSelection: I, defaultViewport: L, translateExtent: A, minZoom: F, maxZoom: O, preventScrolling: _, onSelectionContextMenu: z, noWheelClassName: P, noPanClassName: $, disableKeyboardA11y: N, onViewportChange: C, isControlledViewport: T }) {
  const { nodesSelectionActive: D, userSelectionActive: H } = le(V2, ye), Y = Ho(a, { target: bd }), B = Ho(w, { target: bd }), Z = B || M, ee = B || v, X = f && Z !== !0, j = Y || H || X;
  return w2({ deleteKeyCode: u, multiSelectionKeyCode: y }), b.jsx(k2, { onPaneContextMenu: i, elementsSelectable: h, zoomOnScroll: m, zoomOnPinch: p, panOnScroll: ee, panActivationKeyPressed: B, panOnScrollSpeed: S, panOnScrollMode: k, zoomOnDoubleClick: E, panOnDrag: !Y && Z, defaultViewport: L, translateExtent: A, minZoom: F, maxZoom: O, zoomActivationKeyCode: x, preventScrolling: _, noWheelClassName: P, noPanClassName: $, onViewportChange: C, isControlledViewport: T, paneClickDistance: s, selectionOnDrag: X, children: b.jsxs(N2, { onSelectionStart: c, onSelectionEnd: g, onPaneClick: t, onPaneMouseEnter: n, onPaneMouseMove: r, onPaneMouseLeave: o, onPaneContextMenu: i, onPaneScroll: l, panOnDrag: Z, autoPanOnSelection: I, isSelecting: !!j, selectionMode: d, selectionKeyPressed: Y, paneClickDistance: s, selectionOnDrag: X, children: [e, D && b.jsx(F2, { onSelectionContextMenu: z, noPanClassName: $, disableKeyboardA11y: N })] }) });
}
D0.displayName = "FlowRenderer";
const B2 = R.memo(D0), W2 = (e) => (t) => e ? lc(t.nodeLookup, { x: 0, y: 0, width: t.width, height: t.height }, t.transform, !0).map((n) => n.id) : Array.from(t.nodeLookup.keys());
function U2(e) {
  return le(R.useCallback(W2(e), [e]), ye);
}
const Y2 = (e) => e.updateNodeInternals;
function X2() {
  const e = le(Y2), [t] = R.useState(() => typeof ResizeObserver > "u" ? null : new ResizeObserver((n) => {
    const r = /* @__PURE__ */ new Map();
    n.forEach((o) => {
      const i = o.target.getAttribute("data-id");
      r.set(i, {
        id: i,
        nodeElement: o.target,
        force: !0
      });
    }), e(r);
  }));
  return R.useEffect(() => () => {
    t == null || t.disconnect();
  }, [t]), t;
}
function Q2({ node: e, nodeType: t, hasDimensions: n, resizeObserver: r }) {
  const o = de(), i = R.useRef(null), l = R.useRef(null), s = R.useRef(e.sourcePosition), u = R.useRef(e.targetPosition), a = R.useRef(t), f = n && !!e.internals.handleBounds;
  return R.useEffect(() => {
    i.current && !e.hidden && (!f || l.current !== i.current) && (l.current && (r == null || r.unobserve(l.current)), r == null || r.observe(i.current), l.current = i.current);
  }, [f, e.hidden]), R.useEffect(() => () => {
    l.current && (r == null || r.unobserve(l.current), l.current = null);
  }, []), R.useEffect(() => {
    if (i.current) {
      const d = a.current !== t, c = s.current !== e.sourcePosition, g = u.current !== e.targetPosition;
      (d || c || g) && (a.current = t, s.current = e.sourcePosition, u.current = e.targetPosition, o.getState().updateNodeInternals(/* @__PURE__ */ new Map([[e.id, { id: e.id, nodeElement: i.current, force: !0 }]])));
    }
  }, [e.id, t, e.sourcePosition, e.targetPosition]), i;
}
function G2({ id: e, onClick: t, onMouseEnter: n, onMouseMove: r, onMouseLeave: o, onContextMenu: i, onDoubleClick: l, nodesDraggable: s, elementsSelectable: u, nodesConnectable: a, nodesFocusable: f, resizeObserver: d, noDragClassName: c, noPanClassName: g, disableKeyboardA11y: y, rfId: w, nodeTypes: x, nodeClickDistance: h, onError: m }) {
  const { node: p, internals: v, isParent: S } = le((j) => {
    const W = j.nodeLookup.get(e), J = j.parentLookup.has(e);
    return {
      node: W,
      internals: W.internals,
      isParent: J
    };
  }, ye);
  let k = p.type || "default", E = (x == null ? void 0 : x[k]) || Td[k];
  E === void 0 && (m == null || m("003", mt.error003(k)), k = "default", E = (x == null ? void 0 : x.default) || Td.default);
  const M = !!(p.draggable || s && typeof p.draggable > "u"), I = !!(p.selectable || u && typeof p.selectable > "u"), L = !!(p.connectable || a && typeof p.connectable > "u"), A = !!(p.focusable || f && typeof p.focusable > "u"), F = de(), O = qg(p), _ = Q2({ node: p, nodeType: k, hasDimensions: O, resizeObserver: d }), z = b0({
    nodeRef: _,
    disabled: p.hidden || !M,
    noDragClassName: c,
    handleSelector: p.dragHandle,
    nodeId: e,
    isSelectable: I,
    nodeClickDistance: h
  }), P = $0();
  if (p.hidden)
    return null;
  const $ = vt(p), N = j2(p), C = I || M || t || n || r || o, T = n ? (j) => n(j, { ...v.userNode }) : void 0, D = r ? (j) => r(j, { ...v.userNode }) : void 0, H = o ? (j) => o(j, { ...v.userNode }) : void 0, Y = i ? (j) => i(j, { ...v.userNode }) : void 0, B = l ? (j) => l(j, { ...v.userNode }) : void 0, Z = (j) => {
    const { selectNodesOnDrag: W, nodeDragThreshold: J } = F.getState();
    I && (!W || !M || J > 0) && Zu({
      id: e,
      store: F,
      nodeRef: _
    }), t && t(j, { ...v.userNode });
  }, ee = (j) => {
    if (!(n0(j.nativeEvent) || y)) {
      if (Bg.includes(j.key) && I) {
        const W = j.key === "Escape";
        Zu({
          id: e,
          store: F,
          unselect: W,
          nodeRef: _
        });
      } else if (M && p.selected && Object.prototype.hasOwnProperty.call(Sl, j.key)) {
        j.preventDefault();
        const { ariaLabelConfig: W } = F.getState();
        F.setState({
          ariaLiveMessage: W["node.a11yDescription.ariaLiveMessage"]({
            direction: j.key.replace("Arrow", "").toLowerCase(),
            x: ~~v.positionAbsolute.x,
            y: ~~v.positionAbsolute.y
          })
        }), P({
          direction: Sl[j.key],
          factor: j.shiftKey ? 4 : 1
        });
      }
    }
  }, X = () => {
    var te;
    if (y || !((te = _.current) != null && te.matches(":focus-visible")))
      return;
    const { transform: j, width: W, height: J, autoPanOnNodeFocus: q, setCenter: G } = F.getState();
    if (!q)
      return;
    lc(/* @__PURE__ */ new Map([[e, p]]), { x: 0, y: 0, width: W, height: J }, j, !0).length > 0 || G(p.position.x + $.width / 2, p.position.y + $.height / 2, {
      zoom: j[2]
    });
  };
  return b.jsx("div", { className: _e([
    "react-flow__node",
    `react-flow__node-${k}`,
    {
      // this is overwritable by passing `nopan` as a class name
      [g]: M
    },
    p.className,
    {
      selected: p.selected,
      selectable: I,
      parent: S,
      draggable: M,
      dragging: z
    }
  ]), ref: _, style: {
    zIndex: v.z,
    transform: `translate(${v.positionAbsolute.x}px,${v.positionAbsolute.y}px)`,
    pointerEvents: C ? "all" : "none",
    visibility: O ? "visible" : "hidden",
    ...p.style,
    ...N
  }, "data-id": e, "data-testid": `rf__node-${e}`, onMouseEnter: T, onMouseMove: D, onMouseLeave: H, onContextMenu: Y, onClick: Z, onDoubleClick: B, onKeyDown: A ? ee : void 0, tabIndex: A ? 0 : void 0, onFocus: A ? X : void 0, role: p.ariaRole ?? (A ? "group" : void 0), "aria-roledescription": "node", "aria-describedby": y ? void 0 : `${C0}-${w}`, "aria-label": p.ariaLabel, ...p.domAttributes, children: b.jsx(z2, { value: e, children: b.jsx(E, { id: e, data: p.data, type: k, positionAbsoluteX: v.positionAbsolute.x, positionAbsoluteY: v.positionAbsolute.y, selected: p.selected ?? !1, selectable: I, draggable: M, deletable: p.deletable ?? !0, isConnectable: L, sourcePosition: p.sourcePosition, targetPosition: p.targetPosition, dragging: z, dragHandle: p.dragHandle, zIndex: v.z, parentId: p.parentId, ...$ }) }) });
}
var K2 = R.memo(G2);
const Z2 = (e) => ({
  nodesConnectable: e.nodesConnectable,
  nodesFocusable: e.nodesFocusable,
  elementsSelectable: e.elementsSelectable,
  onError: e.onError
});
function R0(e) {
  const { nodesConnectable: t, nodesFocusable: n, elementsSelectable: r, onError: o } = le(Z2, ye), i = U2(e.onlyRenderVisibleElements), l = X2();
  return b.jsx("div", { className: "react-flow__nodes", style: Jl, children: i.map((s) => (
    /*
     * The split of responsibilities between NodeRenderer and
     * NodeComponentWrapper may appear weird. However, it’s designed to
     * minimize the cost of updates when individual nodes change.
     *
     * For example, when you’re dragging a single node, that node gets
     * updated multiple times per second. If `NodeRenderer` were to update
     * every time, it would have to re-run the `nodes.map()` loop every
     * time. This gets pricey with hundreds of nodes, especially if every
     * loop cycle does more than just rendering a JSX element!
     *
     * As a result of this choice, we took the following implementation
     * decisions:
     * - NodeRenderer subscribes *only* to node IDs – and therefore
     *   rerender *only* when visible nodes are added or removed.
     * - NodeRenderer performs all operations the result of which can be
     *   shared between nodes (such as creating the `ResizeObserver`
     *   instance, or subscribing to `selector`). This means extra prop
     *   drilling into `NodeComponentWrapper`, but it means we need to run
     *   these operations only once – instead of once per node.
     * - Any operations that you’d normally write inside `nodes.map` are
     *   moved into `NodeComponentWrapper`. This ensures they are
     *   memorized – so if `NodeRenderer` *has* to rerender, it only
     *   needs to regenerate the list of nodes, nothing else.
     */
    b.jsx(K2, { id: s, nodeTypes: e.nodeTypes, nodeExtent: e.nodeExtent, onClick: e.onNodeClick, onMouseEnter: e.onNodeMouseEnter, onMouseMove: e.onNodeMouseMove, onMouseLeave: e.onNodeMouseLeave, onContextMenu: e.onNodeContextMenu, onDoubleClick: e.onNodeDoubleClick, noDragClassName: e.noDragClassName, noPanClassName: e.noPanClassName, rfId: e.rfId, disableKeyboardA11y: e.disableKeyboardA11y, resizeObserver: l, nodesDraggable: e.nodesDraggable ?? !0, nodesConnectable: t, nodesFocusable: n, elementsSelectable: r, nodeClickDistance: e.nodeClickDistance, onError: o }, s)
  )) });
}
R0.displayName = "NodeRenderer";
const q2 = R.memo(R0);
function J2(e) {
  return le(R.useCallback((n) => {
    if (!e)
      return n.edges.map((o) => o.id);
    const r = [];
    if (n.width && n.height)
      for (const o of n.edges) {
        const i = n.nodeLookup.get(o.source), l = n.nodeLookup.get(o.target);
        i && l && Tk({
          sourceNode: i,
          targetNode: l,
          width: n.width,
          height: n.height,
          transform: n.transform
        }) && r.push(o.id);
      }
    return r;
  }, [e]), ye);
}
const eE = ({ color: e = "none", strokeWidth: t = 1 }) => {
  const n = {
    strokeWidth: t,
    ...e && { stroke: e }
  };
  return b.jsx("polyline", { className: "arrow", style: n, strokeLinecap: "round", fill: "none", strokeLinejoin: "round", points: "-5,-4 0,0 -5,4" });
}, tE = ({ color: e = "none", strokeWidth: t = 1 }) => {
  const n = {
    strokeWidth: t,
    ...e && { stroke: e, fill: e }
  };
  return b.jsx("polyline", { className: "arrowclosed", style: n, strokeLinecap: "round", strokeLinejoin: "round", points: "-5,-4 0,0 -5,4 -5,-4" });
}, $d = {
  [xl.Arrow]: eE,
  [xl.ArrowClosed]: tE
};
function nE(e) {
  const t = de();
  return R.useMemo(() => {
    var o, i;
    return Object.prototype.hasOwnProperty.call($d, e) ? $d[e] : ((i = (o = t.getState()).onError) == null || i.call(o, "009", mt.error009(e)), null);
  }, [e]);
}
const rE = ({ id: e, type: t, color: n, width: r = 12.5, height: o = 12.5, markerUnits: i = "strokeWidth", strokeWidth: l, orient: s = "auto-start-reverse" }) => {
  const u = nE(t);
  return u ? b.jsx("marker", { className: "react-flow__arrowhead", id: e, markerWidth: `${r}`, markerHeight: `${o}`, viewBox: "-10 -10 20 20", markerUnits: i, orient: s, refX: "0", refY: "0", children: b.jsx(u, { color: n, strokeWidth: l }) }) : null;
}, O0 = ({ defaultColor: e, rfId: t }) => {
  const n = le((i) => i.edges), r = le((i) => i.defaultEdgeOptions), o = R.useMemo(() => Hk(n, {
    id: t,
    defaultColor: e,
    defaultMarkerStart: r == null ? void 0 : r.markerStart,
    defaultMarkerEnd: r == null ? void 0 : r.markerEnd
  }), [n, r, t, e]);
  return o.length ? b.jsx("svg", { className: "react-flow__marker", "aria-hidden": "true", children: b.jsx("defs", { children: o.map((i) => b.jsx(rE, { id: i.id, type: i.type, color: i.color, width: i.width, height: i.height, markerUnits: i.markerUnits, strokeWidth: i.strokeWidth, orient: i.orient }, i.id)) }) }) : null;
};
O0.displayName = "MarkerDefinitions";
var oE = R.memo(O0);
function j0({ x: e, y: t, label: n, labelStyle: r, labelShowBg: o = !0, labelBgStyle: i, labelBgPadding: l = [2, 4], labelBgBorderRadius: s = 2, children: u, className: a, ...f }) {
  const [d, c] = R.useState({ x: 1, y: 0, width: 0, height: 0 }), g = _e(["react-flow__edge-textwrapper", a]), y = R.useRef(null);
  return R.useEffect(() => {
    if (y.current) {
      const w = y.current.getBBox();
      c({
        x: w.x,
        y: w.y,
        width: w.width,
        height: w.height
      });
    }
  }, [n]), n ? b.jsxs("g", { transform: `translate(${e - d.width / 2} ${t - d.height / 2})`, className: g, visibility: d.width ? "visible" : "hidden", ...f, children: [o && b.jsx("rect", { width: d.width + 2 * l[0], x: -l[0], y: -l[1], height: d.height + 2 * l[1], className: "react-flow__edge-textbg", style: i, rx: s, ry: s }), b.jsx("text", { className: "react-flow__edge-text", y: d.height / 2, dy: "0.3em", ref: y, style: r, children: n }), u] }) : null;
}
j0.displayName = "EdgeText";
const iE = R.memo(j0);
function es({ path: e, labelX: t, labelY: n, label: r, labelStyle: o, labelShowBg: i, labelBgStyle: l, labelBgPadding: s, labelBgBorderRadius: u, interactionWidth: a = 20, ...f }) {
  return b.jsxs(b.Fragment, { children: [b.jsx("path", { ...f, d: e, fill: "none", className: _e(["react-flow__edge-path", f.className]) }), a ? b.jsx("path", { d: e, fill: "none", strokeOpacity: 0, strokeWidth: a, className: "react-flow__edge-interaction" }) : null, r && ft(t) && ft(n) ? b.jsx(iE, { x: t, y: n, label: r, labelStyle: o, labelShowBg: i, labelBgStyle: l, labelBgPadding: s, labelBgBorderRadius: u }) : null] });
}
function Ld({ pos: e, x1: t, y1: n, x2: r, y2: o }) {
  return e === Q.Left || e === Q.Right ? [0.5 * (t + r), n] : [t, 0.5 * (n + o)];
}
function H0({ sourceX: e, sourceY: t, sourcePosition: n = Q.Bottom, targetX: r, targetY: o, targetPosition: i = Q.Top }) {
  const [l, s] = Ld({
    pos: n,
    x1: e,
    y1: t,
    x2: r,
    y2: o
  }), [u, a] = Ld({
    pos: i,
    x1: r,
    y1: o,
    x2: e,
    y2: t
  }), [f, d, c, g] = o0({
    sourceX: e,
    sourceY: t,
    targetX: r,
    targetY: o,
    sourceControlX: l,
    sourceControlY: s,
    targetControlX: u,
    targetControlY: a
  });
  return [
    `M${e},${t} C${l},${s} ${u},${a} ${r},${o}`,
    f,
    d,
    c,
    g
  ];
}
function F0(e) {
  return R.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, sourcePosition: l, targetPosition: s, label: u, labelStyle: a, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: x, interactionWidth: h }) => {
    const [m, p, v] = H0({
      sourceX: n,
      sourceY: r,
      sourcePosition: l,
      targetX: o,
      targetY: i,
      targetPosition: s
    }), S = e.isInternal ? void 0 : t;
    return b.jsx(es, { id: S, path: m, labelX: p, labelY: v, label: u, labelStyle: a, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: x, interactionWidth: h });
  });
}
const lE = F0({ isInternal: !1 }), V0 = F0({ isInternal: !0 });
lE.displayName = "SimpleBezierEdge";
V0.displayName = "SimpleBezierEdgeInternal";
function B0(e) {
  return R.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, label: l, labelStyle: s, labelShowBg: u, labelBgStyle: a, labelBgPadding: f, labelBgBorderRadius: d, style: c, sourcePosition: g = Q.Bottom, targetPosition: y = Q.Top, markerEnd: w, markerStart: x, pathOptions: h, interactionWidth: m }) => {
    const [p, v, S] = Xu({
      sourceX: n,
      sourceY: r,
      sourcePosition: g,
      targetX: o,
      targetY: i,
      targetPosition: y,
      borderRadius: h == null ? void 0 : h.borderRadius,
      offset: h == null ? void 0 : h.offset,
      stepPosition: h == null ? void 0 : h.stepPosition
    }), k = e.isInternal ? void 0 : t;
    return b.jsx(es, { id: k, path: p, labelX: v, labelY: S, label: l, labelStyle: s, labelShowBg: u, labelBgStyle: a, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: w, markerStart: x, interactionWidth: m });
  });
}
const W0 = B0({ isInternal: !1 }), U0 = B0({ isInternal: !0 });
W0.displayName = "SmoothStepEdge";
U0.displayName = "SmoothStepEdgeInternal";
function Y0(e) {
  return R.memo(({ id: t, ...n }) => {
    var o;
    const r = e.isInternal ? void 0 : t;
    return b.jsx(W0, { ...n, id: r, pathOptions: R.useMemo(() => {
      var i;
      return { borderRadius: 0, offset: (i = n.pathOptions) == null ? void 0 : i.offset };
    }, [(o = n.pathOptions) == null ? void 0 : o.offset]) });
  });
}
const sE = Y0({ isInternal: !1 }), X0 = Y0({ isInternal: !0 });
sE.displayName = "StepEdge";
X0.displayName = "StepEdgeInternal";
function Q0(e) {
  return R.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, label: l, labelStyle: s, labelShowBg: u, labelBgStyle: a, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: g, markerStart: y, interactionWidth: w }) => {
    const [x, h, m] = s0({ sourceX: n, sourceY: r, targetX: o, targetY: i }), p = e.isInternal ? void 0 : t;
    return b.jsx(es, { id: p, path: x, labelX: h, labelY: m, label: l, labelStyle: s, labelShowBg: u, labelBgStyle: a, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: g, markerStart: y, interactionWidth: w });
  });
}
const uE = Q0({ isInternal: !1 }), G0 = Q0({ isInternal: !0 });
uE.displayName = "StraightEdge";
G0.displayName = "StraightEdgeInternal";
function K0(e) {
  return R.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, sourcePosition: l = Q.Bottom, targetPosition: s = Q.Top, label: u, labelStyle: a, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: x, pathOptions: h, interactionWidth: m }) => {
    const [p, v, S] = i0({
      sourceX: n,
      sourceY: r,
      sourcePosition: l,
      targetX: o,
      targetY: i,
      targetPosition: s,
      curvature: h == null ? void 0 : h.curvature
    }), k = e.isInternal ? void 0 : t;
    return b.jsx(es, { id: k, path: p, labelX: v, labelY: S, label: u, labelStyle: a, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: x, interactionWidth: m });
  });
}
const aE = K0({ isInternal: !1 }), Z0 = K0({ isInternal: !0 });
aE.displayName = "BezierEdge";
Z0.displayName = "BezierEdgeInternal";
const Ad = {
  default: Z0,
  straight: G0,
  step: X0,
  smoothstep: U0,
  simplebezier: V0
}, Dd = {
  sourceX: null,
  sourceY: null,
  targetX: null,
  targetY: null,
  sourcePosition: null,
  targetPosition: null,
  zIndex: void 0
}, cE = (e, t, n) => n === Q.Left ? e - t : n === Q.Right ? e + t : e, fE = (e, t, n) => n === Q.Top ? e - t : n === Q.Bottom ? e + t : e, Rd = "react-flow__edgeupdater";
function Od({ position: e, centerX: t, centerY: n, radius: r = 10, onMouseDown: o, onMouseEnter: i, onMouseOut: l, type: s }) {
  return b.jsx("circle", { onMouseDown: o, onMouseEnter: i, onMouseOut: l, className: _e([Rd, `${Rd}-${s}`]), cx: cE(t, r, e), cy: fE(n, r, e), r, stroke: "transparent", fill: "transparent" });
}
function dE({ isReconnectable: e, reconnectRadius: t, edge: n, sourceX: r, sourceY: o, targetX: i, targetY: l, sourcePosition: s, targetPosition: u, onReconnect: a, onReconnectStart: f, onReconnectEnd: d, setReconnecting: c, setUpdateHover: g }) {
  const y = de(), w = (v, S) => {
    if (v.button !== 0)
      return;
    const { autoPanOnConnect: k, domNode: E, connectionMode: M, connectionRadius: I, lib: L, onConnectStart: A, cancelConnection: F, nodeLookup: O, rfId: _, panBy: z, updateConnection: P } = y.getState(), $ = S.type === "target", N = (D, H) => {
      c(!1), d == null || d(D, n, S.type, H);
    }, C = (D) => a == null ? void 0 : a(n, D), T = (D, H) => {
      c(!0), f == null || f(v, n, S.type), A == null || A(D, H);
    };
    Ku.onPointerDown(v.nativeEvent, {
      autoPanOnConnect: k,
      connectionMode: M,
      connectionRadius: I,
      domNode: E,
      handleId: S.id,
      nodeId: S.nodeId,
      nodeLookup: O,
      isTarget: $,
      edgeUpdaterType: S.type,
      lib: L,
      flowId: _,
      cancelConnection: F,
      panBy: z,
      isValidConnection: (...D) => {
        var H, Y;
        return ((Y = (H = y.getState()).isValidConnection) == null ? void 0 : Y.call(H, ...D)) ?? !0;
      },
      onConnect: C,
      onConnectStart: T,
      onConnectEnd: (...D) => {
        var H, Y;
        return (Y = (H = y.getState()).onConnectEnd) == null ? void 0 : Y.call(H, ...D);
      },
      onReconnectEnd: N,
      updateConnection: P,
      getTransform: () => y.getState().transform,
      getFromHandle: () => y.getState().connection.fromHandle,
      dragThreshold: y.getState().connectionDragThreshold,
      handleDomNode: v.currentTarget
    });
  }, x = (v) => w(v, { nodeId: n.target, id: n.targetHandle ?? null, type: "target" }), h = (v) => w(v, { nodeId: n.source, id: n.sourceHandle ?? null, type: "source" }), m = () => g(!0), p = () => g(!1);
  return b.jsxs(b.Fragment, { children: [(e === !0 || e === "source") && b.jsx(Od, { position: s, centerX: r, centerY: o, radius: t, onMouseDown: x, onMouseEnter: m, onMouseOut: p, type: "source" }), (e === !0 || e === "target") && b.jsx(Od, { position: u, centerX: i, centerY: l, radius: t, onMouseDown: h, onMouseEnter: m, onMouseOut: p, type: "target" })] });
}
function hE({ id: e, edgesFocusable: t, edgesReconnectable: n, elementsSelectable: r, onClick: o, onDoubleClick: i, onContextMenu: l, onMouseEnter: s, onMouseMove: u, onMouseLeave: a, reconnectRadius: f, onReconnect: d, onReconnectStart: c, onReconnectEnd: g, rfId: y, edgeTypes: w, noPanClassName: x, onError: h, disableKeyboardA11y: m }) {
  let p = le((G) => G.edgeLookup.get(e));
  const v = le((G) => G.defaultEdgeOptions);
  p = v ? { ...v, ...p } : p;
  let S = p.type || "default", k = (w == null ? void 0 : w[S]) || Ad[S];
  k === void 0 && (h == null || h("011", mt.error011(S)), S = "default", k = (w == null ? void 0 : w.default) || Ad.default);
  const E = !!(p.focusable || t && typeof p.focusable > "u"), M = typeof d < "u" && (p.reconnectable || n && typeof p.reconnectable > "u"), I = !!(p.selectable || r && typeof p.selectable > "u"), L = R.useRef(null), [A, F] = R.useState(!1), [O, _] = R.useState(!1), z = de(), { zIndex: P = p.zIndex, sourceX: $, sourceY: N, targetX: C, targetY: T, sourcePosition: D, targetPosition: H } = le(R.useCallback((G) => {
    const K = G.nodeLookup.get(p.source), te = G.nodeLookup.get(p.target);
    if (!K || !te)
      return Dd;
    const ne = jk({
      id: e,
      sourceNode: K,
      targetNode: te,
      sourceHandle: p.sourceHandle || null,
      targetHandle: p.targetHandle || null,
      connectionMode: G.connectionMode,
      onError: h
    }), oe = Ik({
      selected: p.selected,
      zIndex: p.zIndex,
      sourceNode: K,
      targetNode: te,
      elevateOnSelect: G.elevateEdgesOnSelect,
      zIndexMode: G.zIndexMode
    });
    return {
      ...ne || Dd,
      zIndex: oe
    };
  }, [p.source, p.target, p.sourceHandle, p.targetHandle, p.selected, p.zIndex, h]), ye), Y = R.useMemo(() => p.markerStart ? `url('#${Qu(p.markerStart, y)}')` : void 0, [p.markerStart, y]), B = R.useMemo(() => p.markerEnd ? `url('#${Qu(p.markerEnd, y)}')` : void 0, [p.markerEnd, y]);
  if (p.hidden || $ === null || N === null || C === null || T === null)
    return null;
  const Z = (G) => {
    var oe;
    const { addSelectedEdges: K, unselectNodesAndEdges: te, multiSelectionActive: ne } = z.getState();
    I && (z.setState({ nodesSelectionActive: !1 }), p.selected && ne ? (te({ nodes: [], edges: [p] }), (oe = L.current) == null || oe.blur()) : K([e])), o && o(G, p);
  }, ee = i ? (G) => {
    i(G, { ...p });
  } : void 0, X = l ? (G) => {
    l(G, { ...p });
  } : void 0, j = s ? (G) => {
    s(G, { ...p });
  } : void 0, W = u ? (G) => {
    u(G, { ...p });
  } : void 0, J = a ? (G) => {
    a(G, { ...p });
  } : void 0, q = (G) => {
    var K;
    if (!m && Bg.includes(G.key) && I) {
      const { unselectNodesAndEdges: te, addSelectedEdges: ne } = z.getState();
      G.key === "Escape" ? ((K = L.current) == null || K.blur(), te({ edges: [p] })) : ne([e]);
    }
  };
  return b.jsx("svg", { style: { zIndex: P }, children: b.jsxs("g", { className: _e([
    "react-flow__edge",
    `react-flow__edge-${S}`,
    p.className,
    x,
    {
      selected: p.selected,
      animated: p.animated,
      inactive: !I && !o,
      updating: A,
      selectable: I
    }
  ]), onClick: Z, onDoubleClick: ee, onContextMenu: X, onMouseEnter: j, onMouseMove: W, onMouseLeave: J, onKeyDown: E ? q : void 0, tabIndex: E ? 0 : void 0, role: p.ariaRole ?? (E ? "group" : "img"), "aria-roledescription": "edge", "data-id": e, "data-testid": `rf__edge-${e}`, "aria-label": p.ariaLabel === null ? void 0 : p.ariaLabel || `Edge from ${p.source} to ${p.target}`, "aria-describedby": E ? `${N0}-${y}` : void 0, ref: L, ...p.domAttributes, children: [!O && b.jsx(k, { id: e, source: p.source, target: p.target, type: p.type, selected: p.selected, animated: p.animated, selectable: I, deletable: p.deletable ?? !0, label: p.label, labelStyle: p.labelStyle, labelShowBg: p.labelShowBg, labelBgStyle: p.labelBgStyle, labelBgPadding: p.labelBgPadding, labelBgBorderRadius: p.labelBgBorderRadius, sourceX: $, sourceY: N, targetX: C, targetY: T, sourcePosition: D, targetPosition: H, data: p.data, style: p.style, sourceHandleId: p.sourceHandle, targetHandleId: p.targetHandle, markerStart: Y, markerEnd: B, pathOptions: "pathOptions" in p ? p.pathOptions : void 0, interactionWidth: p.interactionWidth }), M && b.jsx(dE, { edge: p, isReconnectable: M, reconnectRadius: f, onReconnect: d, onReconnectStart: c, onReconnectEnd: g, sourceX: $, sourceY: N, targetX: C, targetY: T, sourcePosition: D, targetPosition: H, setUpdateHover: F, setReconnecting: _ })] }) });
}
var pE = R.memo(hE);
const gE = (e) => ({
  edgesFocusable: e.edgesFocusable,
  edgesReconnectable: e.edgesReconnectable,
  elementsSelectable: e.elementsSelectable,
  connectionMode: e.connectionMode,
  onError: e.onError
});
function q0({ defaultMarkerColor: e, onlyRenderVisibleElements: t, rfId: n, edgeTypes: r, noPanClassName: o, onReconnect: i, onEdgeContextMenu: l, onEdgeMouseEnter: s, onEdgeMouseMove: u, onEdgeMouseLeave: a, onEdgeClick: f, reconnectRadius: d, onEdgeDoubleClick: c, onReconnectStart: g, onReconnectEnd: y, disableKeyboardA11y: w }) {
  const { edgesFocusable: x, edgesReconnectable: h, elementsSelectable: m, onError: p } = le(gE, ye), v = J2(t);
  return b.jsxs("div", { className: "react-flow__edges", children: [b.jsx(oE, { defaultColor: e, rfId: n }), v.map((S) => b.jsx(pE, { id: S, edgesFocusable: x, edgesReconnectable: h, elementsSelectable: m, noPanClassName: o, onReconnect: i, onContextMenu: l, onMouseEnter: s, onMouseMove: u, onMouseLeave: a, onClick: f, reconnectRadius: d, onDoubleClick: c, onReconnectStart: g, onReconnectEnd: y, rfId: n, onError: p, edgeTypes: r, disableKeyboardA11y: w }, S))] });
}
q0.displayName = "EdgeRenderer";
const mE = R.memo(q0), jd = (e) => `translate(${e[0]}px,${e[1]}px) scale(${e[2]})`;
function yE({ children: e }) {
  const t = de(), n = R.useRef(null), [r] = R.useState(() => t.getState().transform);
  return I0(() => {
    let o = null;
    const i = () => {
      const l = t.getState().transform;
      o && l[0] === o[0] && l[1] === o[1] && l[2] === o[2] || (o = l, n.current && (n.current.style.transform = jd(l)));
    };
    return i(), t.subscribe(i);
  }, [t]), b.jsx("div", { ref: n, className: "react-flow__viewport xyflow__viewport react-flow__container", style: { transform: jd(r) }, children: e });
}
function vE(e) {
  const t = gc(), n = R.useRef(!1);
  R.useEffect(() => {
    !n.current && t.viewportInitialized && e && (setTimeout(() => e(t), 1), n.current = !0);
  }, [e, t.viewportInitialized]);
}
const wE = (e) => {
  var t;
  return (t = e.panZoom) == null ? void 0 : t.syncViewport;
};
function xE(e) {
  const t = le(wE), n = de();
  return R.useEffect(() => {
    e && (t == null || t(e), n.setState({ transform: [e.x, e.y, e.zoom] }));
  }, [e, t]), null;
}
function _E(e) {
  return e.connection.inProgress ? { ...e.connection, to: Zo(e.connection.to, e.transform) } : { ...e.connection };
}
function kE(e) {
  return _E;
}
function SE(e) {
  const t = kE();
  return le(t, ye);
}
const EE = (e) => ({
  nodesConnectable: e.nodesConnectable,
  isValid: e.connection.isValid,
  inProgress: e.connection.inProgress,
  width: e.width,
  height: e.height
});
function CE({ containerStyle: e, style: t, type: n, component: r }) {
  const { nodesConnectable: o, width: i, height: l, isValid: s, inProgress: u } = le(EE, ye);
  return !(i && o && u) ? null : b.jsx("svg", { style: e, width: i, height: l, className: "react-flow__connectionline react-flow__container", children: b.jsx("g", { className: _e(["react-flow__connection", e0(s)]), children: b.jsx(J0, { style: t, type: n, CustomComponent: r, isValid: s }) }) });
}
const J0 = ({ style: e, type: t = tn.Bezier, CustomComponent: n, isValid: r }) => {
  const { inProgress: o, from: i, fromNode: l, fromHandle: s, fromPosition: u, to: a, toNode: f, toHandle: d, toPosition: c, pointer: g } = SE();
  if (!o)
    return;
  if (n)
    return b.jsx(n, { connectionLineType: t, connectionLineStyle: e, fromNode: l, fromHandle: s, fromX: i.x, fromY: i.y, toX: a.x, toY: a.y, fromPosition: u, toPosition: c, connectionStatus: e0(r), toNode: f, toHandle: d, pointer: g });
  let y = "";
  const w = {
    sourceX: i.x,
    sourceY: i.y,
    sourcePosition: u,
    targetX: a.x,
    targetY: a.y,
    targetPosition: c
  };
  switch (t) {
    case tn.Bezier:
      [y] = i0(w);
      break;
    case tn.SimpleBezier:
      [y] = H0(w);
      break;
    case tn.Step:
      [y] = Xu({
        ...w,
        borderRadius: 0
      });
      break;
    case tn.SmoothStep:
      [y] = Xu(w);
      break;
    default:
      [y] = s0(w);
  }
  return b.jsx("path", { d: y, fill: "none", className: "react-flow__connection-path", style: e });
};
J0.displayName = "ConnectionLine";
const NE = {};
function Hd(e = NE) {
  R.useRef(e), de(), R.useEffect(() => {
  }, [e]);
}
function ME() {
  de(), R.useRef(!1), R.useEffect(() => {
  }, []);
}
function em({ nodeTypes: e, edgeTypes: t, onInit: n, onNodeClick: r, onEdgeClick: o, onNodeDoubleClick: i, onEdgeDoubleClick: l, onNodeMouseEnter: s, onNodeMouseMove: u, onNodeMouseLeave: a, onNodeContextMenu: f, onSelectionContextMenu: d, onSelectionStart: c, onSelectionEnd: g, connectionLineType: y, connectionLineStyle: w, connectionLineComponent: x, connectionLineContainerStyle: h, selectionKeyCode: m, selectionOnDrag: p, selectionMode: v, multiSelectionKeyCode: S, panActivationKeyCode: k, zoomActivationKeyCode: E, deleteKeyCode: M, onlyRenderVisibleElements: I, elementsSelectable: L, defaultViewport: A, translateExtent: F, minZoom: O, maxZoom: _, preventScrolling: z, defaultMarkerColor: P, zoomOnScroll: $, zoomOnPinch: N, panOnScroll: C, panOnScrollSpeed: T, panOnScrollMode: D, zoomOnDoubleClick: H, panOnDrag: Y, autoPanOnSelection: B, onPaneClick: Z, onPaneMouseEnter: ee, onPaneMouseMove: X, onPaneMouseLeave: j, onPaneScroll: W, onPaneContextMenu: J, paneClickDistance: q, nodeClickDistance: G, onEdgeContextMenu: K, onEdgeMouseEnter: te, onEdgeMouseMove: ne, onEdgeMouseLeave: oe, reconnectRadius: ue, onReconnect: Ze, onReconnectStart: wt, onReconnectEnd: xt, noDragClassName: It, noWheelClassName: Hr, noPanClassName: _n, disableKeyboardA11y: kn, nodeExtent: ot, rfId: Tt, viewport: bt, onViewportChange: Sn, nodesDraggable: ts }) {
  return Hd(e), Hd(t), ME(), vE(n), xE(bt), b.jsx(B2, { onPaneClick: Z, onPaneMouseEnter: ee, onPaneMouseMove: X, onPaneMouseLeave: j, onPaneContextMenu: J, onPaneScroll: W, paneClickDistance: q, deleteKeyCode: M, selectionKeyCode: m, selectionOnDrag: p, selectionMode: v, onSelectionStart: c, onSelectionEnd: g, multiSelectionKeyCode: S, panActivationKeyCode: k, zoomActivationKeyCode: E, elementsSelectable: L, zoomOnScroll: $, zoomOnPinch: N, zoomOnDoubleClick: H, panOnScroll: C, panOnScrollSpeed: T, panOnScrollMode: D, panOnDrag: Y, autoPanOnSelection: B, defaultViewport: A, translateExtent: F, minZoom: O, maxZoom: _, onSelectionContextMenu: d, preventScrolling: z, noDragClassName: It, noWheelClassName: Hr, noPanClassName: _n, disableKeyboardA11y: kn, onViewportChange: Sn, isControlledViewport: !!bt, children: b.jsxs(yE, { children: [b.jsx(mE, { edgeTypes: t, onEdgeClick: o, onEdgeDoubleClick: l, onReconnect: Ze, onReconnectStart: wt, onReconnectEnd: xt, onlyRenderVisibleElements: I, onEdgeContextMenu: K, onEdgeMouseEnter: te, onEdgeMouseMove: ne, onEdgeMouseLeave: oe, reconnectRadius: ue, defaultMarkerColor: P, noPanClassName: _n, disableKeyboardA11y: kn, rfId: Tt }), b.jsx(CE, { style: w, type: y, component: x, containerStyle: h }), b.jsx("div", { className: "react-flow__edgelabel-renderer" }), b.jsx(q2, { nodeTypes: e, onNodeClick: r, onNodeDoubleClick: i, onNodeMouseEnter: s, onNodeMouseMove: u, onNodeMouseLeave: a, onNodeContextMenu: f, nodeClickDistance: G, onlyRenderVisibleElements: I, noPanClassName: _n, noDragClassName: It, disableKeyboardA11y: kn, nodeExtent: ot, rfId: Tt, nodesDraggable: ts }), b.jsx("div", { className: "react-flow__viewport-portal" })] }) });
}
em.displayName = "GraphView";
const zE = R.memo(em), PE = Zg(), Fd = ({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, width: o, height: i, fitView: l, fitViewOptions: s, minZoom: u = 0.5, maxZoom: a = 2, nodeOrigin: f, nodeExtent: d, zIndexMode: c = "basic" } = {}) => {
  const g = /* @__PURE__ */ new Map(), y = /* @__PURE__ */ new Map(), w = /* @__PURE__ */ new Map(), x = /* @__PURE__ */ new Map(), h = r ?? t ?? [], m = n ?? e ?? [], p = f ?? [0, 0], v = d ?? Do;
  c0(w, x, h);
  const { nodesInitialized: S } = Gu(m, g, y, {
    nodeOrigin: p,
    nodeExtent: v,
    zIndexMode: c
  });
  let k = [0, 0, 1];
  if (l && o && i) {
    const E = Go(g, {
      filter: (A) => !!((A.width || A.initialWidth) && (A.height || A.initialHeight))
    }), { x: M, y: I, zoom: L } = uc(E, o, i, u, a, (s == null ? void 0 : s.padding) ?? 0.1);
    k = [M, I, L];
  }
  return {
    rfId: "1",
    width: o ?? 0,
    height: i ?? 0,
    transform: k,
    nodes: m,
    nodesInitialized: S,
    nodeLookup: g,
    parentLookup: y,
    edges: h,
    edgeLookup: x,
    connectionLookup: w,
    onNodesChange: null,
    onEdgesChange: null,
    hasDefaultNodes: n !== void 0,
    hasDefaultEdges: r !== void 0,
    panZoom: null,
    minZoom: u,
    maxZoom: a,
    translateExtent: Do,
    nodeExtent: v,
    nodesSelectionActive: !1,
    userSelectionActive: !1,
    userSelectionRect: null,
    connectionMode: Tr.Strict,
    domNode: null,
    paneDragging: !1,
    noPanClassName: "nopan",
    nodeOrigin: p,
    nodeDragThreshold: 1,
    connectionDragThreshold: 1,
    snapGrid: [15, 15],
    snapToGrid: !1,
    nodesDraggable: !0,
    nodesConnectable: !0,
    nodesFocusable: !0,
    edgesFocusable: !0,
    edgesReconnectable: !0,
    elementsSelectable: !0,
    elevateNodesOnSelect: !0,
    elevateEdgesOnSelect: !0,
    selectNodesOnDrag: !0,
    multiSelectionActive: !1,
    fitViewQueued: l ?? !1,
    fitViewOptions: s,
    fitViewResolver: null,
    connection: { ...Ug },
    connectionClickStartHandle: null,
    connectOnClick: !0,
    ariaLiveMessage: "",
    autoPanOnConnect: !0,
    autoPanOnNodeDrag: !0,
    autoPanOnNodeFocus: !0,
    autoPanSpeed: 15,
    connectionRadius: 20,
    onError: PE,
    isValidConnection: void 0,
    onSelectionChangeHandlers: [],
    lib: "react",
    debug: !1,
    ariaLabelConfig: Wg,
    zIndexMode: c,
    defaultEdgeOptions: void 0,
    onNodesChangeMiddlewareMap: /* @__PURE__ */ new Map(),
    onEdgesChangeMiddlewareMap: /* @__PURE__ */ new Map(),
    onNodesDelete: void 0,
    onEdgesDelete: void 0,
    onDelete: void 0,
    onBeforeDelete: void 0,
    onViewportChangeStart: void 0,
    onViewportChange: void 0,
    onViewportChangeEnd: void 0,
    onNodeDragStart: void 0,
    onNodeDrag: void 0,
    onNodeDragStop: void 0,
    onSelectionDragStart: void 0,
    onSelectionDrag: void 0,
    onSelectionDragStop: void 0,
    onMoveStart: void 0,
    onMove: void 0,
    onMoveEnd: void 0,
    onConnect: void 0,
    onConnectStart: void 0,
    onConnectEnd: void 0,
    onClickConnectStart: void 0,
    onClickConnectEnd: void 0
  };
}, IE = ({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, width: o, height: i, fitView: l, fitViewOptions: s, minZoom: u, maxZoom: a, nodeOrigin: f, nodeExtent: d, zIndexMode: c }) => VS((g, y) => {
  async function w() {
    const { nodeLookup: x, panZoom: h, fitViewOptions: m, fitViewResolver: p, width: v, height: S, minZoom: k, maxZoom: E } = y();
    h && (await Sk({
      nodes: x,
      width: v,
      height: S,
      panZoom: h,
      minZoom: k,
      maxZoom: E
    }, m), p == null || p.resolve(!0), g({ fitViewResolver: null }));
  }
  return {
    ...Fd({
      nodes: e,
      edges: t,
      width: o,
      height: i,
      fitView: l,
      fitViewOptions: s,
      minZoom: u,
      maxZoom: a,
      nodeOrigin: f,
      nodeExtent: d,
      defaultNodes: n,
      defaultEdges: r,
      zIndexMode: c
    }),
    setNodes: (x) => {
      const { nodeLookup: h, parentLookup: m, nodeOrigin: p, nodeExtent: v, elevateNodesOnSelect: S, fitViewQueued: k, zIndexMode: E, nodesSelectionActive: M } = y(), { nodesInitialized: I, hasSelectedNodes: L } = Gu(x, h, m, {
        nodeOrigin: p,
        nodeExtent: v,
        elevateNodesOnSelect: S,
        checkEquality: !0,
        zIndexMode: E
      }), A = M && L;
      k && I ? (w(), g({
        nodes: x,
        nodesInitialized: I,
        fitViewQueued: !1,
        fitViewOptions: void 0,
        nodesSelectionActive: A
      })) : g({ nodes: x, nodesInitialized: I, nodesSelectionActive: A });
    },
    setEdges: (x) => {
      const { connectionLookup: h, edgeLookup: m } = y();
      c0(h, m, x), g({ edges: x });
    },
    setDefaultNodesAndEdges: (x, h) => {
      if (x) {
        const { setNodes: m } = y();
        m(x), g({ hasDefaultNodes: !0 });
      }
      if (h) {
        const { setEdges: m } = y();
        m(h), g({ hasDefaultEdges: !0 });
      }
    },
    /*
     * Every node gets registered at a ResizeObserver. Whenever a node
     * changes its dimensions, this function is called to measure the
     * new dimensions and update the nodes.
     */
    updateNodeInternals: (x) => {
      const { triggerNodeChanges: h, nodeLookup: m, parentLookup: p, domNode: v, nodeOrigin: S, nodeExtent: k, debug: E, fitViewQueued: M, zIndexMode: I } = y(), { changes: L, updatedInternals: A } = Xk(x, m, p, v, S, k, I);
      A && (Bk(m, p, { nodeOrigin: S, nodeExtent: k, zIndexMode: I }), M ? (w(), g({ fitViewQueued: !1, fitViewOptions: void 0 })) : g({}), (L == null ? void 0 : L.length) > 0 && (E && console.log("React Flow: trigger node changes", L), h == null || h(L)));
    },
    updateNodePositions: (x, h = !1) => {
      const m = [];
      let p = [];
      const { nodeLookup: v, triggerNodeChanges: S, connection: k, updateConnection: E, onNodesChangeMiddlewareMap: M } = y();
      for (const [I, L] of x) {
        const A = v.get(I), F = !!(A != null && A.expandParent && (A != null && A.parentId) && (L != null && L.position)), O = {
          id: I,
          type: "position",
          position: F ? {
            x: Math.max(0, L.position.x),
            y: Math.max(0, L.position.y)
          } : L.position,
          dragging: h
        };
        if (A && k.inProgress && k.fromNode.id === A.id) {
          const _ = Yn(A, k.fromHandle, Q.Left, !0);
          E({ ...k, from: _ });
        }
        F && A.parentId && m.push({
          id: I,
          parentId: A.parentId,
          rect: {
            ...L.internals.positionAbsolute,
            width: L.measured.width ?? 0,
            height: L.measured.height ?? 0
          }
        }), p.push(O);
      }
      if (m.length > 0) {
        const { parentLookup: I, nodeOrigin: L } = y(), A = pc(m, v, I, L);
        p.push(...A);
      }
      for (const I of M.values())
        p = I(p);
      S(p);
    },
    triggerNodeChanges: (x) => {
      const { onNodesChange: h, setNodes: m, nodes: p, hasDefaultNodes: v, debug: S } = y();
      if (x != null && x.length) {
        if (v) {
          const k = a2(x, p);
          m(k);
        }
        S && console.log("React Flow: trigger node changes", x), h == null || h(x);
      }
    },
    triggerEdgeChanges: (x) => {
      const { onEdgesChange: h, setEdges: m, edges: p, hasDefaultEdges: v, debug: S } = y();
      if (x != null && x.length) {
        if (v) {
          const k = c2(x, p);
          m(k);
        }
        S && console.log("React Flow: trigger edge changes", x), h == null || h(x);
      }
    },
    addSelectedNodes: (x) => {
      const { multiSelectionActive: h, edgeLookup: m, nodeLookup: p, triggerNodeChanges: v, triggerEdgeChanges: S } = y();
      if (h) {
        const k = x.map((E) => Nn(E, !0));
        v(k);
        return;
      }
      v(ar(p, /* @__PURE__ */ new Set([...x]))), S(ar(m));
    },
    addSelectedEdges: (x) => {
      const { multiSelectionActive: h, edgeLookup: m, nodeLookup: p, triggerNodeChanges: v, triggerEdgeChanges: S } = y();
      if (h) {
        const k = x.map((E) => Nn(E, !0));
        S(k);
        return;
      }
      S(ar(m, /* @__PURE__ */ new Set([...x]))), v(ar(p, /* @__PURE__ */ new Set()));
    },
    unselectNodesAndEdges: ({ nodes: x, edges: h } = {}) => {
      const { edges: m, nodes: p, nodeLookup: v, triggerNodeChanges: S, triggerEdgeChanges: k } = y(), E = x || p, M = h || m, I = [];
      for (const A of E)
        A.selected && I.push(Nn(A.id, !1));
      const L = [];
      for (const A of M)
        A.selected && L.push(Nn(A.id, !1));
      S(I), k(L);
    },
    setMinZoom: (x) => {
      const { panZoom: h, maxZoom: m } = y();
      h == null || h.setScaleExtent([x, m]), g({ minZoom: x });
    },
    setMaxZoom: (x) => {
      const { panZoom: h, minZoom: m } = y();
      h == null || h.setScaleExtent([m, x]), g({ maxZoom: x });
    },
    setTranslateExtent: (x) => {
      var h;
      (h = y().panZoom) == null || h.setTranslateExtent(x), g({ translateExtent: x });
    },
    resetSelectedElements: () => {
      const { edges: x, nodes: h, triggerNodeChanges: m, triggerEdgeChanges: p, elementsSelectable: v } = y();
      if (!v)
        return;
      const S = h.reduce((E, M) => M.selected ? [...E, Nn(M.id, !1)] : E, []), k = x.reduce((E, M) => M.selected ? [...E, Nn(M.id, !1)] : E, []);
      m(S), p(k);
    },
    setNodeExtent: (x) => {
      const { nodes: h, nodeLookup: m, parentLookup: p, nodeOrigin: v, elevateNodesOnSelect: S, nodeExtent: k, zIndexMode: E } = y();
      x[0][0] === k[0][0] && x[0][1] === k[0][1] && x[1][0] === k[1][0] && x[1][1] === k[1][1] || (Gu(h, m, p, {
        nodeOrigin: v,
        nodeExtent: x,
        elevateNodesOnSelect: S,
        checkEquality: !1,
        zIndexMode: E
      }), g({ nodeExtent: x }));
    },
    panBy: (x) => {
      const { transform: h, width: m, height: p, panZoom: v, translateExtent: S } = y();
      return Qk({ delta: x, panZoom: v, transform: h, translateExtent: S, width: m, height: p });
    },
    setCenter: async (x, h, m) => {
      const { width: p, height: v, maxZoom: S, panZoom: k } = y();
      if (!k)
        return !1;
      const E = typeof (m == null ? void 0 : m.zoom) < "u" ? m.zoom : S;
      return await k.setViewport({
        x: p / 2 - x * E,
        y: v / 2 - h * E,
        zoom: E
      }, { duration: m == null ? void 0 : m.duration, ease: m == null ? void 0 : m.ease, interpolate: m == null ? void 0 : m.interpolate }), !0;
    },
    cancelConnection: () => {
      g({
        connection: { ...Ug }
      });
    },
    updateConnection: (x) => {
      g({ connection: x });
    },
    reset: () => g({ ...Fd() })
  };
}, Object.is);
function TE({ initialNodes: e, initialEdges: t, defaultNodes: n, defaultEdges: r, initialWidth: o, initialHeight: i, initialMinZoom: l, initialMaxZoom: s, initialFitViewOptions: u, fitView: a, nodeOrigin: f, nodeExtent: d, zIndexMode: c, children: g }) {
  const [y] = R.useState(() => IE({
    nodes: e,
    edges: t,
    defaultNodes: n,
    defaultEdges: r,
    width: o,
    height: i,
    fitView: a,
    minZoom: l,
    maxZoom: s,
    fitViewOptions: u,
    nodeOrigin: f,
    nodeExtent: d,
    zIndexMode: c
  }));
  return b.jsx(BS, { value: y, children: b.jsx(g2, { children: b.jsx(I2, { children: g }) }) });
}
function bE({ children: e, nodes: t, edges: n, defaultNodes: r, defaultEdges: o, width: i, height: l, fitView: s, fitViewOptions: u, minZoom: a, maxZoom: f, nodeOrigin: d, nodeExtent: c, zIndexMode: g }) {
  return R.useContext(Zl) ? b.jsx(b.Fragment, { children: e }) : b.jsx(TE, { initialNodes: t, initialEdges: n, defaultNodes: r, defaultEdges: o, initialWidth: i, initialHeight: l, fitView: s, initialFitViewOptions: u, initialMinZoom: a, initialMaxZoom: f, nodeOrigin: d, nodeExtent: c, zIndexMode: g, children: e });
}
const $E = {
  width: "100%",
  height: "100%",
  overflow: "hidden",
  position: "relative",
  zIndex: 0
};
function LE({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, className: o, nodeTypes: i, edgeTypes: l, onNodeClick: s, onEdgeClick: u, onInit: a, onMove: f, onMoveStart: d, onMoveEnd: c, onConnect: g, onConnectStart: y, onConnectEnd: w, onClickConnectStart: x, onClickConnectEnd: h, onNodeMouseEnter: m, onNodeMouseMove: p, onNodeMouseLeave: v, onNodeContextMenu: S, onNodeDoubleClick: k, onNodeDragStart: E, onNodeDrag: M, onNodeDragStop: I, onNodesDelete: L, onEdgesDelete: A, onDelete: F, onSelectionChange: O, onSelectionDragStart: _, onSelectionDrag: z, onSelectionDragStop: P, onSelectionContextMenu: $, onSelectionStart: N, onSelectionEnd: C, onBeforeDelete: T, connectionMode: D, connectionLineType: H = tn.Bezier, connectionLineStyle: Y, connectionLineComponent: B, connectionLineContainerStyle: Z, deleteKeyCode: ee = "Backspace", selectionKeyCode: X = "Shift", selectionOnDrag: j = !1, selectionMode: W = Ro.Full, panActivationKeyCode: J = "Space", multiSelectionKeyCode: q = jo() ? "Meta" : "Control", zoomActivationKeyCode: G = jo() ? "Meta" : "Control", snapToGrid: K, snapGrid: te, onlyRenderVisibleElements: ne = !1, selectNodesOnDrag: oe, nodesDraggable: ue, autoPanOnNodeFocus: Ze, nodesConnectable: wt, nodesFocusable: xt, nodeOrigin: It = M0, edgesFocusable: Hr, edgesReconnectable: _n, elementsSelectable: kn = !0, defaultViewport: ot = n2, minZoom: Tt = 0.5, maxZoom: bt = 2, translateExtent: Sn = Do, preventScrolling: ts = !0, nodeExtent: ns, defaultMarkerColor: im = "#b1b1b7", zoomOnScroll: lm = !0, zoomOnPinch: sm = !0, panOnScroll: um = !1, panOnScrollSpeed: am = 0.5, panOnScrollMode: cm = An.Free, zoomOnDoubleClick: fm = !0, panOnDrag: dm = !0, onPaneClick: hm, onPaneMouseEnter: pm, onPaneMouseMove: gm, onPaneMouseLeave: mm, onPaneScroll: ym, onPaneContextMenu: vm, paneClickDistance: wm = 1, nodeClickDistance: xm = 0, children: _m, onReconnect: km, onReconnectStart: Sm, onReconnectEnd: Em, onEdgeContextMenu: Cm, onEdgeDoubleClick: Nm, onEdgeMouseEnter: Mm, onEdgeMouseMove: zm, onEdgeMouseLeave: Pm, reconnectRadius: Im = 10, onNodesChange: Tm, onEdgesChange: bm, noDragClassName: $m = "nodrag", noWheelClassName: Lm = "nowheel", noPanClassName: yc = "nopan", fitView: vc, fitViewOptions: wc, connectOnClick: Am, attributionPosition: Dm, proOptions: Rm, defaultEdgeOptions: Om, elevateNodesOnSelect: jm = !0, elevateEdgesOnSelect: Hm = !1, disableKeyboardA11y: xc = !1, autoPanOnConnect: Fm, autoPanOnNodeDrag: Vm, autoPanOnSelection: Bm = !0, autoPanSpeed: Wm, connectionRadius: Um, isValidConnection: Ym, onError: Xm, style: Qm, id: _c, nodeDragThreshold: Gm, connectionDragThreshold: Km, viewport: Zm, onViewportChange: qm, width: Jm, height: ey, colorMode: ty = "light", debug: ny, onScroll: qo, ariaLabelConfig: ry, zIndexMode: kc = "basic", ...oy }, iy) {
  const rs = _c || "1", ly = l2(ty), sy = R.useCallback((Sc) => {
    Sc.currentTarget.scrollTo({ top: 0, left: 0, behavior: "instant" }), qo == null || qo(Sc);
  }, [qo]);
  return b.jsx("div", { "data-testid": "rf__wrapper", ...oy, onScroll: sy, style: { ...Qm, ...$E }, ref: iy, className: _e(["react-flow", o, ly]), id: _c, role: "application", children: b.jsxs(bE, { nodes: e, edges: t, width: Jm, height: ey, fitView: vc, fitViewOptions: wc, minZoom: Tt, maxZoom: bt, nodeOrigin: It, nodeExtent: ns, zIndexMode: kc, children: [b.jsx(i2, { nodes: e, edges: t, defaultNodes: n, defaultEdges: r, onConnect: g, onConnectStart: y, onConnectEnd: w, onClickConnectStart: x, onClickConnectEnd: h, nodesDraggable: ue, autoPanOnNodeFocus: Ze, nodesConnectable: wt, nodesFocusable: xt, edgesFocusable: Hr, edgesReconnectable: _n, elementsSelectable: kn, elevateNodesOnSelect: jm, elevateEdgesOnSelect: Hm, minZoom: Tt, maxZoom: bt, nodeExtent: ns, onNodesChange: Tm, onEdgesChange: bm, snapToGrid: K, snapGrid: te, connectionMode: D, translateExtent: Sn, connectOnClick: Am, defaultEdgeOptions: Om, fitView: vc, fitViewOptions: wc, onNodesDelete: L, onEdgesDelete: A, onDelete: F, onNodeDragStart: E, onNodeDrag: M, onNodeDragStop: I, onSelectionDrag: z, onSelectionDragStart: _, onSelectionDragStop: P, onMove: f, onMoveStart: d, onMoveEnd: c, noPanClassName: yc, nodeOrigin: It, rfId: rs, autoPanOnConnect: Fm, autoPanOnNodeDrag: Vm, autoPanSpeed: Wm, onError: Xm, connectionRadius: Um, isValidConnection: Ym, selectNodesOnDrag: oe, nodeDragThreshold: Gm, connectionDragThreshold: Km, onBeforeDelete: T, debug: ny, ariaLabelConfig: ry, zIndexMode: kc }), b.jsx(zE, { onInit: a, onNodeClick: s, onEdgeClick: u, onNodeMouseEnter: m, onNodeMouseMove: p, onNodeMouseLeave: v, onNodeContextMenu: S, onNodeDoubleClick: k, nodeTypes: i, edgeTypes: l, connectionLineType: H, connectionLineStyle: Y, connectionLineComponent: B, connectionLineContainerStyle: Z, selectionKeyCode: X, selectionOnDrag: j, selectionMode: W, deleteKeyCode: ee, multiSelectionKeyCode: q, panActivationKeyCode: J, zoomActivationKeyCode: G, onlyRenderVisibleElements: ne, defaultViewport: ot, translateExtent: Sn, minZoom: Tt, maxZoom: bt, preventScrolling: ts, zoomOnScroll: lm, zoomOnPinch: sm, zoomOnDoubleClick: fm, panOnScroll: um, panOnScrollSpeed: am, panOnScrollMode: cm, panOnDrag: dm, autoPanOnSelection: Bm, onPaneClick: hm, onPaneMouseEnter: pm, onPaneMouseMove: gm, onPaneMouseLeave: mm, onPaneScroll: ym, onPaneContextMenu: vm, paneClickDistance: wm, nodeClickDistance: xm, onSelectionContextMenu: $, onSelectionStart: N, onSelectionEnd: C, onReconnect: km, onReconnectStart: Sm, onReconnectEnd: Em, onEdgeContextMenu: Cm, onEdgeDoubleClick: Nm, onEdgeMouseEnter: Mm, onEdgeMouseMove: zm, onEdgeMouseLeave: Pm, reconnectRadius: Im, defaultMarkerColor: im, noDragClassName: $m, noWheelClassName: Lm, noPanClassName: yc, rfId: rs, disableKeyboardA11y: xc, nodeExtent: ns, viewport: Zm, onViewportChange: qm, nodesDraggable: ue }), b.jsx(t2, { onSelectionChange: O }), _m, b.jsx(KS, { proOptions: Rm, position: Dm }), b.jsx(GS, { rfId: rs, disableKeyboardA11y: xc })] }) });
}
var AE = P0(LE);
function DE({ dimensions: e, lineWidth: t, variant: n, className: r }) {
  return b.jsx("path", { strokeWidth: t, d: `M${e[0] / 2} 0 V${e[1]} M0 ${e[1] / 2} H${e[0]}`, className: _e(["react-flow__background-pattern", n, r]) });
}
function RE({ radius: e, className: t }) {
  return b.jsx("circle", { cx: e, cy: e, r: e, className: _e(["react-flow__background-pattern", "dots", t]) });
}
var hn;
(function(e) {
  e.Lines = "lines", e.Dots = "dots", e.Cross = "cross";
})(hn || (hn = {}));
const OE = {
  [hn.Dots]: 1,
  [hn.Lines]: 1,
  [hn.Cross]: 6
}, jE = (e) => ({ transform: e.transform, patternId: `pattern-${e.rfId}` });
function tm({
  id: e,
  variant: t = hn.Dots,
  // only used for dots and cross
  gap: n = 20,
  // only used for lines and cross
  size: r,
  lineWidth: o = 1,
  offset: i = 0,
  color: l,
  bgColor: s,
  style: u,
  className: a,
  patternClassName: f
}) {
  const d = R.useRef(null), { transform: c, patternId: g } = le(jE, ye), y = r || OE[t], w = t === hn.Dots, x = t === hn.Cross, h = Array.isArray(n) ? n : [n, n], m = [h[0] * c[2] || 1, h[1] * c[2] || 1], p = y * c[2], v = Array.isArray(i) ? i : [i, i], S = x ? [p, p] : m, k = [
    v[0] * c[2] + S[0] / 2,
    v[1] * c[2] + S[1] / 2
  ], E = `${g}${e || ""}`;
  return b.jsxs("svg", { className: _e(["react-flow__background", a]), style: {
    ...u,
    ...Jl,
    "--xy-background-color-props": s,
    "--xy-background-pattern-color-props": l
  }, ref: d, "data-testid": "rf__background", children: [b.jsx("pattern", { id: E, x: c[0] % m[0], y: c[1] % m[1], width: m[0], height: m[1], patternUnits: "userSpaceOnUse", patternTransform: `translate(-${k[0]},-${k[1]})`, children: w ? b.jsx(RE, { radius: p / 2, className: f }) : b.jsx(DE, { dimensions: S, lineWidth: o, variant: t, className: f }) }), b.jsx("rect", { x: "0", y: "0", width: "100%", height: "100%", fill: `url(#${E})` })] });
}
tm.displayName = "Background";
const HE = R.memo(tm);
function FE() {
  return b.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 32", children: b.jsx("path", { d: "M32 18.133H18.133V32h-4.266V18.133H0v-4.266h13.867V0h4.266v13.867H32z" }) });
}
function VE() {
  return b.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 5", children: b.jsx("path", { d: "M0 0h32v4.2H0z" }) });
}
function BE() {
  return b.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 30", children: b.jsx("path", { d: "M3.692 4.63c0-.53.4-.938.939-.938h5.215V0H4.708C2.13 0 0 2.054 0 4.63v5.216h3.692V4.631zM27.354 0h-5.2v3.692h5.17c.53 0 .984.4.984.939v5.215H32V4.631A4.624 4.624 0 0027.354 0zm.954 24.83c0 .532-.4.94-.939.94h-5.215v3.768h5.215c2.577 0 4.631-2.13 4.631-4.707v-5.139h-3.692v5.139zm-23.677.94c-.531 0-.939-.4-.939-.94v-5.138H0v5.139c0 2.577 2.13 4.707 4.708 4.707h5.138V25.77H4.631z" }) });
}
function WE() {
  return b.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 25 32", children: b.jsx("path", { d: "M21.333 10.667H19.81V7.619C19.81 3.429 16.38 0 12.19 0 8 0 4.571 3.429 4.571 7.619v3.048H3.048A3.056 3.056 0 000 13.714v15.238A3.056 3.056 0 003.048 32h18.285a3.056 3.056 0 003.048-3.048V13.714a3.056 3.056 0 00-3.048-3.047zM12.19 24.533a3.056 3.056 0 01-3.047-3.047 3.056 3.056 0 013.047-3.048 3.056 3.056 0 013.048 3.048 3.056 3.056 0 01-3.048 3.047zm4.724-13.866H7.467V7.619c0-2.59 2.133-4.724 4.723-4.724 2.591 0 4.724 2.133 4.724 4.724v3.048z" }) });
}
function UE() {
  return b.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 25 32", children: b.jsx("path", { d: "M21.333 10.667H19.81V7.619C19.81 3.429 16.38 0 12.19 0c-4.114 1.828-1.37 2.133.305 2.438 1.676.305 4.42 2.59 4.42 5.181v3.048H3.047A3.056 3.056 0 000 13.714v15.238A3.056 3.056 0 003.048 32h18.285a3.056 3.056 0 003.048-3.048V13.714a3.056 3.056 0 00-3.048-3.047zM12.19 24.533a3.056 3.056 0 01-3.047-3.047 3.056 3.056 0 013.047-3.048 3.056 3.056 0 013.048 3.048 3.056 3.056 0 01-3.048 3.047z" }) });
}
function Ei({ children: e, className: t, ...n }) {
  return b.jsx("button", { type: "button", className: _e(["react-flow__controls-button", t]), ...n, children: e });
}
const YE = (e) => ({
  isInteractive: e.nodesDraggable || e.nodesConnectable || e.elementsSelectable,
  minZoomReached: e.transform[2] <= e.minZoom,
  maxZoomReached: e.transform[2] >= e.maxZoom,
  ariaLabelConfig: e.ariaLabelConfig
});
function nm({ style: e, showZoom: t = !0, showFitView: n = !0, showInteractive: r = !0, fitViewOptions: o, onZoomIn: i, onZoomOut: l, onFitView: s, onInteractiveChange: u, className: a, children: f, position: d = "bottom-left", orientation: c = "vertical", "aria-label": g }) {
  const y = de(), { isInteractive: w, minZoomReached: x, maxZoomReached: h, ariaLabelConfig: m } = le(YE, ye), { zoomIn: p, zoomOut: v, fitView: S } = gc(), k = () => {
    p(), i == null || i();
  }, E = () => {
    v(), l == null || l();
  }, M = () => {
    S(o), s == null || s();
  }, I = () => {
    y.setState({
      nodesDraggable: !w,
      nodesConnectable: !w,
      elementsSelectable: !w
    }), u == null || u(!w);
  }, L = c === "horizontal" ? "horizontal" : "vertical";
  return b.jsxs(ql, { className: _e(["react-flow__controls", L, a]), position: d, style: e, "data-testid": "rf__controls", "aria-label": g ?? m["controls.ariaLabel"], children: [t && b.jsxs(b.Fragment, { children: [b.jsx(Ei, { onClick: k, className: "react-flow__controls-zoomin", title: m["controls.zoomIn.ariaLabel"], "aria-label": m["controls.zoomIn.ariaLabel"], disabled: h, children: b.jsx(FE, {}) }), b.jsx(Ei, { onClick: E, className: "react-flow__controls-zoomout", title: m["controls.zoomOut.ariaLabel"], "aria-label": m["controls.zoomOut.ariaLabel"], disabled: x, children: b.jsx(VE, {}) })] }), n && b.jsx(Ei, { className: "react-flow__controls-fitview", onClick: M, title: m["controls.fitView.ariaLabel"], "aria-label": m["controls.fitView.ariaLabel"], children: b.jsx(BE, {}) }), r && b.jsx(Ei, { className: "react-flow__controls-interactive", onClick: I, title: m["controls.interactive.ariaLabel"], "aria-label": m["controls.interactive.ariaLabel"], children: w ? b.jsx(UE, {}) : b.jsx(WE, {}) }), f] });
}
nm.displayName = "Controls";
const XE = R.memo(nm);
function QE({ id: e, x: t, y: n, width: r, height: o, style: i, color: l, strokeColor: s, strokeWidth: u, className: a, borderRadius: f, shapeRendering: d, selected: c, onClick: g }) {
  const { background: y, backgroundColor: w } = i || {}, x = l || y || w;
  return b.jsx("rect", { className: _e(["react-flow__minimap-node", { selected: c }, a]), x: t, y: n, rx: f, ry: f, width: r, height: o, style: {
    fill: x,
    stroke: s,
    strokeWidth: u
  }, shapeRendering: d, onClick: g ? (h) => g(h, e) : void 0 });
}
const GE = R.memo(QE), KE = (e) => e.nodes.map((t) => t.id), Bs = (e) => e instanceof Function ? e : () => e;
function ZE({
  nodeStrokeColor: e,
  nodeColor: t,
  nodeClassName: n = "",
  nodeBorderRadius: r = 5,
  nodeStrokeWidth: o,
  /*
   * We need to rename the prop to be `CapitalCase` so that JSX will render it as
   * a component properly.
   */
  nodeComponent: i = GE,
  onClick: l
}) {
  const s = le(KE, ye), u = Bs(t), a = Bs(e), f = Bs(n), d = typeof window > "u" || window.chrome ? "crispEdges" : "geometricPrecision";
  return b.jsx(b.Fragment, { children: s.map((c) => (
    /*
     * The split of responsibilities between MiniMapNodes and
     * NodeComponentWrapper may appear weird. However, it’s designed to
     * minimize the cost of updates when individual nodes change.
     *
     * For more details, see a similar commit in `NodeRenderer/index.tsx`.
     */
    b.jsx(JE, { id: c, nodeColorFunc: u, nodeStrokeColorFunc: a, nodeClassNameFunc: f, nodeBorderRadius: r, nodeStrokeWidth: o, NodeComponent: i, onClick: l, shapeRendering: d }, c)
  )) });
}
function qE({ id: e, nodeColorFunc: t, nodeStrokeColorFunc: n, nodeClassNameFunc: r, nodeBorderRadius: o, nodeStrokeWidth: i, shapeRendering: l, NodeComponent: s, onClick: u }) {
  const { node: a, x: f, y: d, width: c, height: g } = le((y) => {
    const w = y.nodeLookup.get(e);
    if (!w)
      return { node: void 0, x: 0, y: 0, width: 0, height: 0 };
    const x = w.internals.userNode, { x: h, y: m } = w.internals.positionAbsolute, { width: p, height: v } = vt(x);
    return {
      node: x,
      x: h,
      y: m,
      width: p,
      height: v
    };
  }, ye);
  return !a || a.hidden || !qg(a) ? null : b.jsx(s, { x: f, y: d, width: c, height: g, style: a.style, selected: !!a.selected, className: r(a), color: t(a), borderRadius: o, strokeColor: n(a), strokeWidth: i, shapeRendering: l, onClick: u, id: a.id });
}
const JE = R.memo(qE);
var eC = R.memo(ZE);
const tC = 200, nC = 150, rC = (e) => !e.hidden, oC = (e) => {
  const t = {
    x: -e.transform[0] / e.transform[2],
    y: -e.transform[1] / e.transform[2],
    width: e.width / e.transform[2],
    height: e.height / e.transform[2]
  };
  let n = !1;
  for (const r of e.nodeLookup.values())
    if (!r.hidden) {
      n = !0;
      break;
    }
  return {
    viewBB: t,
    boundingRect: n ? Gg(Go(e.nodeLookup, { filter: rC }), t) : t,
    rfId: e.rfId,
    panZoom: e.panZoom,
    translateExtent: e.translateExtent,
    flowWidth: e.width,
    flowHeight: e.height,
    ariaLabelConfig: e.ariaLabelConfig
  };
}, Vd = (e, t) => e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height, iC = (e, t) => Vd(e.viewBB, t.viewBB) && Vd(e.boundingRect, t.boundingRect) && e.rfId === t.rfId && e.panZoom === t.panZoom && e.translateExtent === t.translateExtent && e.flowWidth === t.flowWidth && e.flowHeight === t.flowHeight && e.ariaLabelConfig === t.ariaLabelConfig, lC = "react-flow__minimap-desc";
function rm({
  style: e,
  className: t,
  nodeStrokeColor: n,
  nodeColor: r,
  nodeClassName: o = "",
  nodeBorderRadius: i = 5,
  nodeStrokeWidth: l,
  /*
   * We need to rename the prop to be `CapitalCase` so that JSX will render it as
   * a component properly.
   */
  nodeComponent: s,
  bgColor: u,
  maskColor: a,
  maskStrokeColor: f,
  maskStrokeWidth: d,
  position: c = "bottom-right",
  onClick: g,
  onNodeClick: y,
  pannable: w = !1,
  zoomable: x = !1,
  ariaLabel: h,
  inversePan: m,
  zoomStep: p = 1,
  offsetScale: v = 5
}) {
  const S = de(), k = R.useRef(null), { boundingRect: E, panZoom: M, viewBB: I, rfId: L, translateExtent: A, flowWidth: F, flowHeight: O, ariaLabelConfig: _ } = le(oC, iC), z = (e == null ? void 0 : e.width) ?? tC, P = (e == null ? void 0 : e.height) ?? nC, $ = E.width / z, N = E.height / P, C = Math.max($, N), T = C * z, D = C * P, H = v * C, Y = E.x - (T - E.width) / 2 - H, B = E.y - (D - E.height) / 2 - H, Z = T + H * 2, ee = D + H * 2, X = `${lC}-${L}`, j = R.useRef(0), W = R.useRef();
  j.current = C, R.useEffect(() => {
    const te = S.getState().panZoom;
    if (k.current && te)
      return W.current = rS({
        domNode: k.current,
        panZoom: te,
        getTransform: () => S.getState().transform,
        getViewScale: () => j.current
      }), () => {
        var ne;
        (ne = W.current) == null || ne.destroy();
      };
  }, [M]), R.useEffect(() => {
    var te;
    (te = W.current) == null || te.update({
      translateExtent: A,
      width: F,
      height: O,
      inversePan: m,
      pannable: w,
      zoomStep: p,
      zoomable: x
    });
  }, [w, x, m, p, A, F, O]);
  const J = g ? (te) => {
    var ue;
    const [ne, oe] = ((ue = W.current) == null ? void 0 : ue.pointer(te)) || [0, 0];
    g(te, { x: ne, y: oe });
  } : void 0, q = R.useCallback((te, ne) => {
    const oe = S.getState().nodeLookup.get(ne).internals.userNode;
    y == null || y(te, oe);
  }, [y]), G = y ? q : void 0, K = h ?? _["minimap.ariaLabel"];
  return b.jsx(ql, { position: c, style: {
    ...e,
    "--xy-minimap-background-color-props": typeof u == "string" ? u : void 0,
    "--xy-minimap-mask-background-color-props": typeof a == "string" ? a : void 0,
    "--xy-minimap-mask-stroke-color-props": typeof f == "string" ? f : void 0,
    "--xy-minimap-mask-stroke-width-props": typeof d == "number" ? d * C : void 0,
    "--xy-minimap-node-background-color-props": typeof r == "string" ? r : void 0,
    "--xy-minimap-node-stroke-color-props": typeof n == "string" ? n : void 0,
    "--xy-minimap-node-stroke-width-props": typeof l == "number" ? l : void 0
  }, className: _e(["react-flow__minimap", t]), "data-testid": "rf__minimap", children: b.jsxs("svg", { width: z, height: P, viewBox: `${Y} ${B} ${Z} ${ee}`, className: "react-flow__minimap-svg", role: "img", "aria-labelledby": X, ref: k, onClick: J, children: [K && b.jsx("title", { id: X, children: K }), b.jsx(eC, { onClick: G, nodeColor: r, nodeStrokeColor: n, nodeBorderRadius: i, nodeClassName: o, nodeStrokeWidth: l, nodeComponent: s }), b.jsx("path", { className: "react-flow__minimap-mask", d: `M${Y - H},${B - H}h${Z + H * 2}v${ee + H * 2}h${-Z - H * 2}z
        M${I.x},${I.y}h${I.width}v${I.height}h${-I.width}z`, fillRule: "evenodd", pointerEvents: "none" })] }) });
}
rm.displayName = "MiniMap";
R.memo(rm);
const sC = (e) => (t) => e ? `${Math.max(1 / t.transform[2], 1)}` : void 0, uC = {
  [Lr.Line]: "right",
  [Lr.Handle]: "bottom-right"
};
function aC({ nodeId: e, position: t, variant: n = Lr.Handle, className: r, style: o = void 0, children: i, color: l, minWidth: s = 10, minHeight: u = 10, maxWidth: a = Number.MAX_VALUE, maxHeight: f = Number.MAX_VALUE, keepAspectRatio: d = !1, resizeDirection: c, autoScale: g = !0, shouldResize: y, onResizeStart: w, onResize: x, onResizeEnd: h }) {
  const m = L0(), p = typeof e == "string" ? e : m, v = de(), S = R.useRef(null), k = n === Lr.Handle, E = le(R.useCallback(sC(k && g), [k, g]), ye), M = R.useRef(null), I = t ?? uC[n];
  R.useEffect(() => {
    if (!(!S.current || !p))
      return M.current || (M.current = mS({
        domNode: S.current,
        nodeId: p,
        getStoreItems: () => {
          const { nodeLookup: A, transform: F, snapGrid: O, snapToGrid: _, nodeOrigin: z, domNode: P } = v.getState();
          return {
            nodeLookup: A,
            transform: F,
            snapGrid: O,
            snapToGrid: _,
            nodeOrigin: z,
            paneDomNode: P
          };
        },
        onChange: (A, F) => {
          const { triggerNodeChanges: O, nodeLookup: _, parentLookup: z, nodeOrigin: P } = v.getState(), $ = [], N = { x: A.x, y: A.y }, C = _.get(p);
          if (C && C.expandParent && C.parentId) {
            const T = C.origin ?? P, D = A.width ?? C.measured.width ?? 0, H = A.height ?? C.measured.height ?? 0, Y = {
              id: C.id,
              parentId: C.parentId,
              rect: {
                width: D,
                height: H,
                ...Jg({
                  x: A.x ?? C.position.x,
                  y: A.y ?? C.position.y
                }, { width: D, height: H }, C.parentId, _, T)
              }
            }, B = pc([Y], _, z, P);
            $.push(...B), N.x = A.x ? Math.max(T[0] * D, A.x) : void 0, N.y = A.y ? Math.max(T[1] * H, A.y) : void 0;
          }
          if (N.x !== void 0 && N.y !== void 0) {
            const T = {
              id: p,
              type: "position",
              position: { ...N }
            };
            $.push(T);
          }
          if (A.width !== void 0 && A.height !== void 0) {
            const D = {
              id: p,
              type: "dimensions",
              resizing: !0,
              setAttributes: c ? c === "horizontal" ? "width" : "height" : !0,
              dimensions: {
                width: A.width,
                height: A.height
              }
            };
            $.push(D);
          }
          for (const T of F) {
            const D = {
              ...T,
              type: "position"
            };
            $.push(D);
          }
          O($);
        },
        onEnd: ({ width: A, height: F }) => {
          const O = {
            id: p,
            type: "dimensions",
            resizing: !1,
            dimensions: {
              width: A,
              height: F
            }
          };
          v.getState().triggerNodeChanges([O]);
        }
      })), M.current.update({
        controlPosition: I,
        boundaries: {
          minWidth: s,
          minHeight: u,
          maxWidth: a,
          maxHeight: f
        },
        keepAspectRatio: d,
        resizeDirection: c,
        onResizeStart: w,
        onResize: x,
        onResizeEnd: h,
        shouldResize: y
      }), () => {
        var A;
        (A = M.current) == null || A.destroy();
      };
  }, [
    I,
    s,
    u,
    a,
    f,
    d,
    w,
    x,
    h,
    y
  ]);
  const L = I.split("-");
  return b.jsx("div", { className: _e(["react-flow__resize-control", "nodrag", ...L, n, r]), ref: S, style: {
    ...o,
    scale: E,
    ...l && { [k ? "backgroundColor" : "borderColor"]: l }
  }, children: i });
}
R.memo(aC);
const cC = ".react-flow{direction:ltr;--xy-edge-stroke-default: #b1b1b7;--xy-edge-stroke-width-default: 1;--xy-edge-stroke-selected-default: #555;--xy-connectionline-stroke-default: #b1b1b7;--xy-connectionline-stroke-width-default: 1;--xy-attribution-background-color-default: rgba(255, 255, 255, .5);--xy-minimap-background-color-default: #fff;--xy-minimap-mask-background-color-default: rgba(240, 240, 240, .6);--xy-minimap-mask-stroke-color-default: transparent;--xy-minimap-mask-stroke-width-default: 1;--xy-minimap-node-background-color-default: #e2e2e2;--xy-minimap-node-stroke-color-default: transparent;--xy-minimap-node-stroke-width-default: 2;--xy-background-color-default: transparent;--xy-background-pattern-dots-color-default: #91919a;--xy-background-pattern-lines-color-default: #eee;--xy-background-pattern-cross-color-default: #e2e2e2;background-color:var(--xy-background-color, var(--xy-background-color-default));--xy-node-color-default: inherit;--xy-node-border-default: 1px solid #1a192b;--xy-node-background-color-default: #fff;--xy-node-group-background-color-default: rgba(240, 240, 240, .25);--xy-node-boxshadow-hover-default: 0 1px 4px 1px rgba(0, 0, 0, .08);--xy-node-boxshadow-selected-default: 0 0 0 .5px #1a192b;--xy-node-border-radius-default: 3px;--xy-handle-background-color-default: #1a192b;--xy-handle-border-color-default: #fff;--xy-selection-background-color-default: rgba(0, 89, 220, .08);--xy-selection-border-default: 1px dotted rgba(0, 89, 220, .8);--xy-controls-button-background-color-default: #fefefe;--xy-controls-button-background-color-hover-default: #f4f4f4;--xy-controls-button-color-default: inherit;--xy-controls-button-color-hover-default: inherit;--xy-controls-button-border-color-default: #eee;--xy-controls-box-shadow-default: 0 0 2px 1px rgba(0, 0, 0, .08);--xy-edge-label-background-color-default: #ffffff;--xy-edge-label-color-default: inherit;--xy-resize-background-color-default: #3367d9}.react-flow.dark{--xy-edge-stroke-default: #3e3e3e;--xy-edge-stroke-width-default: 1;--xy-edge-stroke-selected-default: #727272;--xy-connectionline-stroke-default: #b1b1b7;--xy-connectionline-stroke-width-default: 1;--xy-attribution-background-color-default: rgba(150, 150, 150, .25);--xy-minimap-background-color-default: #141414;--xy-minimap-mask-background-color-default: rgba(60, 60, 60, .6);--xy-minimap-mask-stroke-color-default: transparent;--xy-minimap-mask-stroke-width-default: 1;--xy-minimap-node-background-color-default: #2b2b2b;--xy-minimap-node-stroke-color-default: transparent;--xy-minimap-node-stroke-width-default: 2;--xy-background-color-default: #141414;--xy-background-pattern-dots-color-default: #555;--xy-background-pattern-lines-color-default: #333;--xy-background-pattern-cross-color-default: #333;--xy-node-color-default: #f8f8f8;--xy-node-border-default: 1px solid #3c3c3c;--xy-node-background-color-default: #1e1e1e;--xy-node-group-background-color-default: rgba(240, 240, 240, .25);--xy-node-boxshadow-hover-default: 0 1px 4px 1px rgba(255, 255, 255, .08);--xy-node-boxshadow-selected-default: 0 0 0 .5px #999;--xy-handle-background-color-default: #bebebe;--xy-handle-border-color-default: #1e1e1e;--xy-selection-background-color-default: rgba(200, 200, 220, .08);--xy-selection-border-default: 1px dotted rgba(200, 200, 220, .8);--xy-controls-button-background-color-default: #2b2b2b;--xy-controls-button-background-color-hover-default: #3e3e3e;--xy-controls-button-color-default: #f8f8f8;--xy-controls-button-color-hover-default: #fff;--xy-controls-button-border-color-default: #5b5b5b;--xy-controls-box-shadow-default: 0 0 2px 1px rgba(0, 0, 0, .08);--xy-edge-label-background-color-default: #141414;--xy-edge-label-color-default: #f8f8f8}.react-flow__background{background-color:var(--xy-background-color-props, var(--xy-background-color, var(--xy-background-color-default)));pointer-events:none;z-index:-1}.react-flow__container{position:absolute;width:100%;height:100%;top:0;left:0}.react-flow__pane{z-index:1;touch-action:none}.react-flow__pane.draggable{cursor:grab}.react-flow__pane.dragging{cursor:grabbing}.react-flow__pane.selection{cursor:pointer}.react-flow__viewport{transform-origin:0 0;z-index:2;pointer-events:none}.react-flow__renderer{z-index:4}.react-flow__selection{z-index:6}.react-flow__nodesselection-rect:focus,.react-flow__nodesselection-rect:focus-visible{outline:none}.react-flow__edge-path{stroke:var(--xy-edge-stroke, var(--xy-edge-stroke-default));stroke-width:var(--xy-edge-stroke-width, var(--xy-edge-stroke-width-default));fill:none}.react-flow__connection-path{stroke:var(--xy-connectionline-stroke, var(--xy-connectionline-stroke-default));stroke-width:var(--xy-connectionline-stroke-width, var(--xy-connectionline-stroke-width-default));fill:none}.react-flow .react-flow__edges{position:absolute}.react-flow .react-flow__edges svg{overflow:visible;position:absolute;pointer-events:none}.react-flow__edge{pointer-events:visibleStroke}.react-flow__edge.selectable{cursor:pointer}.react-flow__edge.animated path{stroke-dasharray:5;animation:dashdraw .5s linear infinite}.react-flow__edge.animated path.react-flow__edge-interaction{stroke-dasharray:none;animation:none}.react-flow__edge.inactive{pointer-events:none}.react-flow__edge.selected,.react-flow__edge:focus,.react-flow__edge:focus-visible{outline:none}.react-flow__edge.selected .react-flow__edge-path,.react-flow__edge.selectable:focus .react-flow__edge-path,.react-flow__edge.selectable:focus-visible .react-flow__edge-path{stroke:var(--xy-edge-stroke-selected, var(--xy-edge-stroke-selected-default))}.react-flow__edge-textwrapper{pointer-events:all}.react-flow__edge .react-flow__edge-text{pointer-events:none;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__arrowhead polyline{stroke:var(--xy-edge-stroke, var(--xy-edge-stroke-default))}.react-flow__arrowhead polyline.arrowclosed{fill:var(--xy-edge-stroke, var(--xy-edge-stroke-default))}.react-flow__connection{pointer-events:none}.react-flow__connection .animated{stroke-dasharray:5;animation:dashdraw .5s linear infinite}svg.react-flow__connectionline{z-index:1001;overflow:visible;position:absolute}.react-flow__nodes{pointer-events:none;transform-origin:0 0}.react-flow__node{position:absolute;-webkit-user-select:none;-moz-user-select:none;user-select:none;pointer-events:all;transform-origin:0 0;box-sizing:border-box;cursor:default}.react-flow__node.selectable{cursor:pointer}.react-flow__node.draggable{cursor:grab;pointer-events:all}.react-flow__node.draggable.dragging{cursor:grabbing}.react-flow__nodesselection{z-index:3;transform-origin:left top;pointer-events:none}.react-flow__nodesselection-rect{position:absolute;pointer-events:all;cursor:grab}.react-flow__handle{position:absolute;pointer-events:none;min-width:5px;min-height:5px;width:6px;height:6px;background-color:var(--xy-handle-background-color, var(--xy-handle-background-color-default));border:1px solid var(--xy-handle-border-color, var(--xy-handle-border-color-default));border-radius:100%}.react-flow__handle.connectingfrom{pointer-events:all}.react-flow__handle.connectionindicator{pointer-events:all;cursor:crosshair}.react-flow__handle-bottom{top:auto;left:50%;bottom:0;transform:translate(-50%,50%)}.react-flow__handle-top{top:0;left:50%;transform:translate(-50%,-50%)}.react-flow__handle-left{top:50%;left:0;transform:translate(-50%,-50%)}.react-flow__handle-right{top:50%;right:0;transform:translate(50%,-50%)}.react-flow__edgeupdater{cursor:move;pointer-events:all}.react-flow__pane.selection .react-flow__panel{pointer-events:none}.react-flow__panel{position:absolute;z-index:5;margin:15px}.react-flow__panel.top{top:0}.react-flow__panel.bottom{bottom:0}.react-flow__panel.top.center,.react-flow__panel.bottom.center{left:50%;transform:translate(-15px) translate(-50%)}.react-flow__panel.left{left:0}.react-flow__panel.right{right:0}.react-flow__panel.left.center,.react-flow__panel.right.center{top:50%;transform:translateY(-15px) translateY(-50%)}.react-flow__attribution{font-size:10px;background:var(--xy-attribution-background-color, var(--xy-attribution-background-color-default));padding:2px 3px;margin:0}.react-flow__attribution a{text-decoration:none;color:#999}@keyframes dashdraw{0%{stroke-dashoffset:10}}.react-flow__edgelabel-renderer{position:absolute;width:100%;height:100%;pointer-events:none;-webkit-user-select:none;-moz-user-select:none;user-select:none;left:0;top:0}.react-flow__viewport-portal{position:absolute;width:100%;height:100%;left:0;top:0;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__minimap{background:var( --xy-minimap-background-color-props, var(--xy-minimap-background-color, var(--xy-minimap-background-color-default)) )}.react-flow__minimap-svg{display:block}.react-flow__minimap-mask{fill:var( --xy-minimap-mask-background-color-props, var(--xy-minimap-mask-background-color, var(--xy-minimap-mask-background-color-default)) );stroke:var( --xy-minimap-mask-stroke-color-props, var(--xy-minimap-mask-stroke-color, var(--xy-minimap-mask-stroke-color-default)) );stroke-width:var( --xy-minimap-mask-stroke-width-props, var(--xy-minimap-mask-stroke-width, var(--xy-minimap-mask-stroke-width-default)) )}.react-flow__minimap-node{fill:var( --xy-minimap-node-background-color-props, var(--xy-minimap-node-background-color, var(--xy-minimap-node-background-color-default)) );stroke:var( --xy-minimap-node-stroke-color-props, var(--xy-minimap-node-stroke-color, var(--xy-minimap-node-stroke-color-default)) );stroke-width:var( --xy-minimap-node-stroke-width-props, var(--xy-minimap-node-stroke-width, var(--xy-minimap-node-stroke-width-default)) )}.react-flow__background-pattern.dots{fill:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-dots-color-default)) )}.react-flow__background-pattern.lines{stroke:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-lines-color-default)) )}.react-flow__background-pattern.cross{stroke:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-cross-color-default)) )}.react-flow__controls{display:flex;flex-direction:column;box-shadow:var(--xy-controls-box-shadow, var(--xy-controls-box-shadow-default))}.react-flow__controls.horizontal{flex-direction:row}.react-flow__controls-button{display:flex;justify-content:center;align-items:center;height:26px;width:26px;padding:4px;border:none;background:var(--xy-controls-button-background-color, var(--xy-controls-button-background-color-default));border-bottom:1px solid var( --xy-controls-button-border-color-props, var(--xy-controls-button-border-color, var(--xy-controls-button-border-color-default)) );color:var( --xy-controls-button-color-props, var(--xy-controls-button-color, var(--xy-controls-button-color-default)) );cursor:pointer;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__controls-button svg{width:100%;max-width:12px;max-height:12px;fill:currentColor}.react-flow__edge.updating .react-flow__edge-path{stroke:#777}.react-flow__edge-text{font-size:10px}.react-flow__node.selectable:focus,.react-flow__node.selectable:focus-visible{outline:none}.react-flow__node-input,.react-flow__node-default,.react-flow__node-output,.react-flow__node-group{padding:10px;border-radius:var(--xy-node-border-radius, var(--xy-node-border-radius-default));width:150px;font-size:12px;color:var(--xy-node-color, var(--xy-node-color-default));text-align:center;border:var(--xy-node-border, var(--xy-node-border-default));background-color:var(--xy-node-background-color, var(--xy-node-background-color-default))}.react-flow__node-input.selectable:hover,.react-flow__node-default.selectable:hover,.react-flow__node-output.selectable:hover,.react-flow__node-group.selectable:hover{box-shadow:var(--xy-node-boxshadow-hover, var(--xy-node-boxshadow-hover-default))}.react-flow__node-input.selectable.selected,.react-flow__node-input.selectable:focus,.react-flow__node-input.selectable:focus-visible,.react-flow__node-default.selectable.selected,.react-flow__node-default.selectable:focus,.react-flow__node-default.selectable:focus-visible,.react-flow__node-output.selectable.selected,.react-flow__node-output.selectable:focus,.react-flow__node-output.selectable:focus-visible,.react-flow__node-group.selectable.selected,.react-flow__node-group.selectable:focus,.react-flow__node-group.selectable:focus-visible{box-shadow:var(--xy-node-boxshadow-selected, var(--xy-node-boxshadow-selected-default))}.react-flow__node-group{background-color:var(--xy-node-group-background-color, var(--xy-node-group-background-color-default))}.react-flow__nodesselection-rect,.react-flow__selection{background:var(--xy-selection-background-color, var(--xy-selection-background-color-default));border:var(--xy-selection-border, var(--xy-selection-border-default))}.react-flow__nodesselection-rect:focus,.react-flow__nodesselection-rect:focus-visible,.react-flow__selection:focus,.react-flow__selection:focus-visible{outline:none}.react-flow__controls-button:hover{background:var( --xy-controls-button-background-color-hover-props, var(--xy-controls-button-background-color-hover, var(--xy-controls-button-background-color-hover-default)) );color:var( --xy-controls-button-color-hover-props, var(--xy-controls-button-color-hover, var(--xy-controls-button-color-hover-default)) )}.react-flow__controls-button:disabled{pointer-events:none}.react-flow__controls-button:disabled svg{fill-opacity:.4}.react-flow__controls-button:last-child{border-bottom:none}.react-flow__controls.horizontal .react-flow__controls-button{border-bottom:none;border-right:1px solid var( --xy-controls-button-border-color-props, var(--xy-controls-button-border-color, var(--xy-controls-button-border-color-default)) )}.react-flow__controls.horizontal .react-flow__controls-button:last-child{border-right:none}.react-flow__resize-control{position:absolute}.react-flow__resize-control.left,.react-flow__resize-control.right{cursor:ew-resize}.react-flow__resize-control.top,.react-flow__resize-control.bottom{cursor:ns-resize}.react-flow__resize-control.top.left,.react-flow__resize-control.bottom.right{cursor:nwse-resize}.react-flow__resize-control.bottom.left,.react-flow__resize-control.top.right{cursor:nesw-resize}.react-flow__resize-control.handle{width:5px;height:5px;border:1px solid #fff;border-radius:1px;background-color:var(--xy-resize-background-color, var(--xy-resize-background-color-default));translate:-50% -50%}.react-flow__resize-control.handle.left{left:0;top:50%}.react-flow__resize-control.handle.right{left:100%;top:50%}.react-flow__resize-control.handle.top{left:50%;top:0}.react-flow__resize-control.handle.bottom{left:50%;top:100%}.react-flow__resize-control.handle.top.left,.react-flow__resize-control.handle.bottom.left{left:0}.react-flow__resize-control.handle.top.right,.react-flow__resize-control.handle.bottom.right{left:100%}.react-flow__resize-control.line{border-color:var(--xy-resize-background-color, var(--xy-resize-background-color-default));border-width:0;border-style:solid}.react-flow__resize-control.line.left,.react-flow__resize-control.line.right{width:1px;transform:translate(-50%);top:0;height:100%}.react-flow__resize-control.line.left{left:0;border-left-width:1px}.react-flow__resize-control.line.right{left:100%;border-right-width:1px}.react-flow__resize-control.line.top,.react-flow__resize-control.line.bottom{height:1px;transform:translateY(-50%);left:0;width:100%}.react-flow__resize-control.line.top{top:0;border-top-width:1px}.react-flow__resize-control.line.bottom{border-bottom-width:1px;top:100%}.react-flow__edge-textbg{fill:var(--xy-edge-label-background-color, var(--xy-edge-label-background-color-default))}.react-flow__edge-text{fill:var(--xy-edge-label-color, var(--xy-edge-label-color-default))}";
function qu(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function om(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => om(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function Ws(e, t, n) {
  const r = [];
  for (let s = 0; s < e.length; s += t) r.push(e.slice(s, s + t));
  const o = Math.max(0, ...r.map((s) => s.reduce((u, a) => u + a.width, 0) + (s.length - 1) * n));
  let i = 0;
  const l = [];
  for (const s of r) {
    let u = 0;
    for (const a of s)
      a.roots.forEach((f) => {
        qu(f, u, i), l.push(f);
      }), u += a.width + n;
    i += Math.max(...s.map((a) => a.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, i - n) };
}
function fC(e, t, n) {
  let r = 0;
  const o = (w) => {
    r++;
    const { reports: x, ...h } = w;
    return { ...h, reports: x.map(o) };
  }, i = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), s = n.sparsePadding + (n.padding - n.sparsePadding) * l, u = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!i.length) return { roots: [], width: 0, height: 0, maxFitZoom: u };
  const a = Math.max(1, t.width - n.padding), f = Math.max(1, t.height - n.padding), d = (w) => Math.min(a / w.width, f / w.height, u), c = (w) => {
    const x = (m, p) => {
      const v = m.reports, S = v.length > 0, k = S ? p === 0 ? 1 : 2 : 3, E = k === 1 ? n.leaderWidth : k === 2 ? n.managerWidth : n.memberWidth, M = k === 1 ? n.leaderHeight : k === 2 ? n.managerHeight : n.memberHeight, I = v.map((z) => x(z, p + 1)), L = I.filter((z) => z.roots[0].leader), A = I.filter((z) => !z.roots[0].leader), F = L.length && A.length ? [...L, Ws(A, 1, n.gap)] : I, O = Ws(F, w, n.gap), _ = Math.max(E, O.width);
      return O.roots.forEach((z) => qu(z, (_ - O.width) / 2, M + n.levelGap)), {
        roots: [{
          id: m.id,
          name: m.name,
          role: m.role,
          status: m.status,
          emp: m.emp,
          x: (_ - E) / 2,
          y: 0,
          width: E,
          height: M,
          depth: p,
          tier: k,
          leader: S,
          children: O.roots
        }],
        width: _,
        height: M + (O.roots.length ? n.levelGap + O.height : 0)
      };
    }, h = Ws(i.map((m) => x(m, 0)), w, n.levelGap);
    return { ...h, width: h.width + s * 2, height: h.height + s * 2 };
  };
  let g = c(1), y = -1 / 0;
  for (let w = 1; w <= 6; w++) {
    const x = w === 1 ? g : c(w), h = d(x), m = x.width * x.height * h * h / Math.max(1, t.width * t.height), p = h * (0.8 + m * 0.2);
    p > y && (g = x, y = p);
  }
  return g.roots.forEach((w) => {
    qu(w, s, s), om(w);
  }), { ...g, maxFitZoom: u };
}
function dC(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function hC(e, t) {
  const n = new Map(e.map((u) => [u.id, u])), r = new Map(e.map((u) => [u.id, {
    id: u.id,
    name: u.name,
    role: u.role,
    status: u.status,
    emp: u,
    reports: []
  }])), o = [];
  for (const u of e) {
    const a = r.get(u.id);
    dC(u, n, t) ? o.push(a) : r.get(u.parentAgentId).reports.push(a);
  }
  const i = /* @__PURE__ */ new Set(), l = (u) => i.has(u.id) ? null : (i.add(u.id), { ...u, reports: u.reports.map(l).filter(
    (a) => a !== null
  ) }), s = o.map(l).filter(
    (u) => u !== null
  );
  for (const u of e)
    if (!i.has(u.id)) {
      const a = l(r.get(u.id));
      a && s.push(a);
    }
  return s;
}
function pC(e, t, n) {
  var s;
  const r = new Map(e.map((u) => [u.id, u])), o = [], i = /* @__PURE__ */ new Set([t]);
  let l = ((s = r.get(t)) == null ? void 0 : s.parentAgentId) ?? "";
  for (; l && l !== n && !i.has(l) && o.length < 50; ) {
    i.add(l);
    const u = r.get(l);
    if (!u) break;
    o.push(u), l = u.parentAgentId;
  }
  return o;
}
const gC = {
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
}, mC = `
.jarvis-org-flow{position:relative;width:100%}
.jarvis-org-flow .react-flow{background:transparent}
.jarvis-org-flow .react-flow__edge-path{stroke:var(--border-strong);stroke-width:2}
.jarvis-org-flow .react-flow__node{font:inherit}
.jarvis-org-flow .react-flow__controls{box-shadow:var(--shadow-card)}
.jarvis-org-flow .react-flow__controls-button{background:var(--raised);color:var(--ink);border-bottom:1px solid var(--line);fill:var(--ink)}
.jarvis-org-flow .react-flow__attribution{background:transparent;color:var(--ink3);font-size:10px}
.jarvis-org-flow .react-flow__handle{opacity:0;pointer-events:none}
.jarvis-org-flow .node{cursor:pointer}
.jarvis-org-flow .flow-generic{width:220px;min-height:64px}
`;
function yC() {
  if (document.getElementById("jarvis-org-flow-css")) return;
  const e = document.createElement("style");
  e.id = "jarvis-org-flow-css", e.textContent = cC + mC, document.head.appendChild(e);
}
function vC({ data: e }) {
  const t = e.emp;
  return /* @__PURE__ */ b.jsxs("div", { className: "org-node", style: { position: "relative", width: 250, height: 88 }, children: [
    /* @__PURE__ */ b.jsx(mn, { type: "target", position: Q.Top }),
    /* @__PURE__ */ b.jsxs(
      "button",
      {
        type: "button",
        className: "node",
        onClick: () => e.onPick(t.id),
        "aria-label": `${t.name}，${t.role}，上级：${e.boss}，点开独立聊天`,
        children: [
          /* @__PURE__ */ b.jsx("span", { className: "face", children: /* @__PURE__ */ b.jsx("img", { loading: "lazy", decoding: "async", src: t.avatarSrc, alt: t.avatarAlt }) }),
          /* @__PURE__ */ b.jsxs("span", { children: [
            /* @__PURE__ */ b.jsxs("b", { children: [
              t.name,
              t.paused ? "（已暂停）" : ""
            ] }),
            /* @__PURE__ */ b.jsxs("span", { children: [
              t.role,
              " · ",
              t.dept
            ] }),
            /* @__PURE__ */ b.jsx(
              "span",
              {
                className: "state-badge state-badge-" + t.status,
                "data-state": t.status,
                style: { color: t.statusColor },
                title: t.statusTitle,
                children: t.statusLabel
              }
            )
          ] })
        ]
      }
    ),
    /* @__PURE__ */ b.jsx(mn, { type: "source", position: Q.Bottom })
  ] });
}
function wC({ data: e }) {
  return /* @__PURE__ */ b.jsxs("div", { className: "org-node", style: { position: "relative" }, children: [
    /* @__PURE__ */ b.jsx(mn, { type: "target", position: Q.Top }),
    /* @__PURE__ */ b.jsx(
      "button",
      {
        type: "button",
        className: "node flow-generic",
        onClick: () => e.onPick(e.nodeId),
        "aria-label": e.label,
        children: /* @__PURE__ */ b.jsxs("span", { children: [
          /* @__PURE__ */ b.jsx("b", { children: e.label }),
          e.sub ? /* @__PURE__ */ b.jsx("span", { children: e.sub }) : null
        ] })
      }
    ),
    /* @__PURE__ */ b.jsx(mn, { type: "source", position: Q.Bottom })
  ] });
}
const xC = { org: vC, generic: wC };
function _C({ props: e, bridge: t }) {
  let n = [], r = [], o = 420;
  if ("employees" in e) {
    const i = hC(e.employees, e.jarvisId), l = fC(
      i,
      { width: e.availWidth, height: 720 },
      gC
    ), s = [];
    (function a(f) {
      for (const d of f)
        s.push(d), a(d.children);
    })(l.roots), n = s.map((a) => {
      const f = pC(e.employees, a.id, e.jarvisId);
      return {
        id: a.id,
        type: "org",
        position: { x: a.x, y: a.y },
        data: {
          emp: a.emp,
          onPick: t.onPick,
          boss: f.length ? f.map((d) => d.name).join(" ← ") : "JARVIS 总负责人"
        }
      };
    }), r = s.flatMap((a) => a.children.map((f) => ({
      id: `${a.id}->${f.id}`,
      source: a.id,
      target: f.id,
      type: "step"
    })));
    const u = Math.min(1, e.availWidth / Math.max(1, l.width));
    o = Math.round(Math.min(720, Math.max(300, l.height * u)));
  } else {
    n = e.nodes.map((l) => ({
      id: l.id,
      type: "generic",
      position: { x: l.x, y: l.y },
      data: {
        label: l.label,
        sub: l.sub,
        nodeId: l.id,
        onPick: t.onPick
      }
    })), r = e.edges.map((l) => ({ ...l, type: "step" }));
    const i = Math.max(0, ...e.nodes.map((l) => l.y));
    o = Math.round(Math.min(720, Math.max(300, i + 140)));
  }
  return /* @__PURE__ */ b.jsx("div", { className: "jarvis-org-flow", "data-org-flow": "ready", style: { height: o }, children: /* @__PURE__ */ b.jsxs(
    AE,
    {
      nodes: n,
      edges: r,
      nodeTypes: xC,
      fitView: !0,
      fitViewOptions: { padding: 0.08, maxZoom: 1 },
      minZoom: 0.2,
      maxZoom: 1.5,
      nodesDraggable: !1,
      nodesConnectable: !1,
      elementsSelectable: !1,
      panOnDrag: !0,
      zoomOnScroll: !1,
      zoomOnPinch: !0,
      panOnScroll: !1,
      preventScrolling: !1,
      onNodeClick: (i, l) => t.onPick(l.id),
      proOptions: { hideAttribution: !1 },
      children: [
        /* @__PURE__ */ b.jsx(HE, { gap: 24, color: "var(--line)" }),
        /* @__PURE__ */ b.jsx(XE, { showZoom: !0, showFitView: !0, showInteractive: !1 })
      ]
    }
  ) });
}
function kC(e, t, n) {
  yC();
  const r = ng(e), o = (i) => r.render(/* @__PURE__ */ b.jsx(_C, { props: i, bridge: n }));
  return o(t), {
    update: o,
    unmount() {
      r.unmount();
    }
  };
}
export {
  kC as default,
  kC as mount
};
