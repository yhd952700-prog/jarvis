function Wd(e) {
  return e && e.__esModule && Object.prototype.hasOwnProperty.call(e, "default") ? e.default : e;
}
var Ud = { exports: {} }, El = {}, Yd = { exports: {} }, re = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Fo = Symbol.for("react.element"), my = Symbol.for("react.portal"), yy = Symbol.for("react.fragment"), vy = Symbol.for("react.strict_mode"), wy = Symbol.for("react.profiler"), xy = Symbol.for("react.provider"), _y = Symbol.for("react.context"), ky = Symbol.for("react.forward_ref"), Sy = Symbol.for("react.suspense"), Ey = Symbol.for("react.memo"), Cy = Symbol.for("react.lazy"), Cc = Symbol.iterator;
function Ny(e) {
  return e === null || typeof e != "object" ? null : (e = Cc && e[Cc] || e["@@iterator"], typeof e == "function" ? e : null);
}
var Xd = { isMounted: function() {
  return !1;
}, enqueueForceUpdate: function() {
}, enqueueReplaceState: function() {
}, enqueueSetState: function() {
} }, Qd = Object.assign, Gd = {};
function Dr(e, t, n) {
  this.props = e, this.context = t, this.refs = Gd, this.updater = n || Xd;
}
Dr.prototype.isReactComponent = {};
Dr.prototype.setState = function(e, t) {
  if (typeof e != "object" && typeof e != "function" && e != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
  this.updater.enqueueSetState(this, e, t, "setState");
};
Dr.prototype.forceUpdate = function(e) {
  this.updater.enqueueForceUpdate(this, e, "forceUpdate");
};
function Kd() {
}
Kd.prototype = Dr.prototype;
function Ja(e, t, n) {
  this.props = e, this.context = t, this.refs = Gd, this.updater = n || Xd;
}
var eu = Ja.prototype = new Kd();
eu.constructor = Ja;
Qd(eu, Dr.prototype);
eu.isPureReactComponent = !0;
var Nc = Array.isArray, Zd = Object.prototype.hasOwnProperty, tu = { current: null }, qd = { key: !0, ref: !0, __self: !0, __source: !0 };
function Jd(e, t, n) {
  var r, o = {}, i = null, l = null;
  if (t != null) for (r in t.ref !== void 0 && (l = t.ref), t.key !== void 0 && (i = "" + t.key), t) Zd.call(t, r) && !qd.hasOwnProperty(r) && (o[r] = t[r]);
  var s = arguments.length - 2;
  if (s === 1) o.children = n;
  else if (1 < s) {
    for (var a = Array(s), u = 0; u < s; u++) a[u] = arguments[u + 2];
    o.children = a;
  }
  if (e && e.defaultProps) for (r in s = e.defaultProps, s) o[r] === void 0 && (o[r] = s[r]);
  return { $$typeof: Fo, type: e, key: i, ref: l, props: o, _owner: tu.current };
}
function My(e, t) {
  return { $$typeof: Fo, type: e.type, key: t, ref: e.ref, props: e.props, _owner: e._owner };
}
function nu(e) {
  return typeof e == "object" && e !== null && e.$$typeof === Fo;
}
function zy(e) {
  var t = { "=": "=0", ":": "=2" };
  return "$" + e.replace(/[=:]/g, function(n) {
    return t[n];
  });
}
var Mc = /\/+/g;
function os(e, t) {
  return typeof e == "object" && e !== null && e.key != null ? zy("" + e.key) : t.toString(36);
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
        case my:
          l = !0;
      }
  }
  if (l) return l = e, o = o(l), e = r === "" ? "." + os(l, 0) : r, Nc(o) ? (n = "", e != null && (n = e.replace(Mc, "$&/") + "/"), Ci(o, t, n, "", function(u) {
    return u;
  })) : o != null && (nu(o) && (o = My(o, n + (!o.key || l && l.key === o.key ? "" : ("" + o.key).replace(Mc, "$&/") + "/") + e)), t.push(o)), 1;
  if (l = 0, r = r === "" ? "." : r + ":", Nc(e)) for (var s = 0; s < e.length; s++) {
    i = e[s];
    var a = r + os(i, s);
    l += Ci(i, t, n, a, o);
  }
  else if (a = Ny(e), typeof a == "function") for (e = a.call(e), s = 0; !(i = e.next()).done; ) i = i.value, a = r + os(i, s++), l += Ci(i, t, n, a, o);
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
function Py(e) {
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
var De = { current: null }, Ni = { transition: null }, by = { ReactCurrentDispatcher: De, ReactCurrentBatchConfig: Ni, ReactCurrentOwner: tu };
function eh() {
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
  if (!nu(e)) throw Error("React.Children.only expected to receive a single React element child.");
  return e;
} };
re.Component = Dr;
re.Fragment = yy;
re.Profiler = wy;
re.PureComponent = Ja;
re.StrictMode = vy;
re.Suspense = Sy;
re.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = by;
re.act = eh;
re.cloneElement = function(e, t, n) {
  if (e == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + e + ".");
  var r = Qd({}, e.props), o = e.key, i = e.ref, l = e._owner;
  if (t != null) {
    if (t.ref !== void 0 && (i = t.ref, l = tu.current), t.key !== void 0 && (o = "" + t.key), e.type && e.type.defaultProps) var s = e.type.defaultProps;
    for (a in t) Zd.call(t, a) && !qd.hasOwnProperty(a) && (r[a] = t[a] === void 0 && s !== void 0 ? s[a] : t[a]);
  }
  var a = arguments.length - 2;
  if (a === 1) r.children = n;
  else if (1 < a) {
    s = Array(a);
    for (var u = 0; u < a; u++) s[u] = arguments[u + 2];
    r.children = s;
  }
  return { $$typeof: Fo, type: e.type, key: o, ref: i, props: r, _owner: l };
};
re.createContext = function(e) {
  return e = { $$typeof: _y, _currentValue: e, _currentValue2: e, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, e.Provider = { $$typeof: xy, _context: e }, e.Consumer = e;
};
re.createElement = Jd;
re.createFactory = function(e) {
  var t = Jd.bind(null, e);
  return t.type = e, t;
};
re.createRef = function() {
  return { current: null };
};
re.forwardRef = function(e) {
  return { $$typeof: ky, render: e };
};
re.isValidElement = nu;
re.lazy = function(e) {
  return { $$typeof: Cy, _payload: { _status: -1, _result: e }, _init: Py };
};
re.memo = function(e, t) {
  return { $$typeof: Ey, type: e, compare: t === void 0 ? null : t };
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
re.unstable_act = eh;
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
Yd.exports = re;
var D = Yd.exports;
const Iy = /* @__PURE__ */ Wd(D);
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Ty = D, $y = Symbol.for("react.element"), Ly = Symbol.for("react.fragment"), Ay = Object.prototype.hasOwnProperty, Dy = Ty.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, Ry = { key: !0, ref: !0, __self: !0, __source: !0 };
function th(e, t, n) {
  var r, o = {}, i = null, l = null;
  n !== void 0 && (i = "" + n), t.key !== void 0 && (i = "" + t.key), t.ref !== void 0 && (l = t.ref);
  for (r in t) Ay.call(t, r) && !Ry.hasOwnProperty(r) && (o[r] = t[r]);
  if (e && e.defaultProps) for (r in t = e.defaultProps, t) o[r] === void 0 && (o[r] = t[r]);
  return { $$typeof: $y, type: e, key: i, ref: l, props: o, _owner: Dy.current };
}
El.Fragment = Ly;
El.jsx = th;
El.jsxs = th;
Ud.exports = El;
var P = Ud.exports, nh = { exports: {} }, Ge = {}, rh = { exports: {} }, oh = {};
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
  function t(M, N) {
    var T = M.length;
    M.push(N);
    e: for (; 0 < T; ) {
      var R = T - 1 >>> 1, H = M[R];
      if (0 < o(H, N)) M[R] = N, M[T] = H, T = R;
      else break e;
    }
  }
  function n(M) {
    return M.length === 0 ? null : M[0];
  }
  function r(M) {
    if (M.length === 0) return null;
    var N = M[0], T = M.pop();
    if (T !== N) {
      M[0] = T;
      e: for (var R = 0, H = M.length, Y = H >>> 1; R < Y; ) {
        var B = 2 * (R + 1) - 1, Z = M[B], ee = B + 1, X = M[ee];
        if (0 > o(Z, T)) ee < H && 0 > o(X, Z) ? (M[R] = X, M[ee] = T, R = ee) : (M[R] = Z, M[B] = T, R = B);
        else if (ee < H && 0 > o(X, T)) M[R] = X, M[ee] = T, R = ee;
        else break e;
      }
    }
    return N;
  }
  function o(M, N) {
    var T = M.sortIndex - N.sortIndex;
    return T !== 0 ? T : M.id - N.id;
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
  var a = [], u = [], f = 1, d = null, c = 3, g = !1, y = !1, w = !1, _ = typeof setTimeout == "function" ? setTimeout : null, h = typeof clearTimeout == "function" ? clearTimeout : null, m = typeof setImmediate < "u" ? setImmediate : null;
  typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
  function p(M) {
    for (var N = n(u); N !== null; ) {
      if (N.callback === null) r(u);
      else if (N.startTime <= M) r(u), N.sortIndex = N.expirationTime, t(a, N);
      else break;
      N = n(u);
    }
  }
  function v(M) {
    if (w = !1, p(M), !y) if (n(a) !== null) y = !0, I(C);
    else {
      var N = n(u);
      N !== null && $(v, N.startTime - M);
    }
  }
  function C(M, N) {
    y = !1, w && (w = !1, h(E), E = -1), g = !0;
    var T = c;
    try {
      for (p(N), d = n(a); d !== null && (!(d.expirationTime > N) || M && !A()); ) {
        var R = d.callback;
        if (typeof R == "function") {
          d.callback = null, c = d.priorityLevel;
          var H = R(d.expirationTime <= N);
          N = e.unstable_now(), typeof H == "function" ? d.callback = H : d === n(a) && r(a), p(N);
        } else r(a);
        d = n(a);
      }
      if (d !== null) var Y = !0;
      else {
        var B = n(u);
        B !== null && $(v, B.startTime - N), Y = !1;
      }
      return Y;
    } finally {
      d = null, c = T, g = !1;
    }
  }
  var x = !1, S = null, E = -1, z = 5, L = -1;
  function A() {
    return !(e.unstable_now() - L < z);
  }
  function F() {
    if (S !== null) {
      var M = e.unstable_now();
      L = M;
      var N = !0;
      try {
        N = S(!0, M);
      } finally {
        N ? O() : (x = !1, S = null);
      }
    } else x = !1;
  }
  var O;
  if (typeof m == "function") O = function() {
    m(F);
  };
  else if (typeof MessageChannel < "u") {
    var k = new MessageChannel(), b = k.port2;
    k.port1.onmessage = F, O = function() {
      b.postMessage(null);
    };
  } else O = function() {
    _(F, 0);
  };
  function I(M) {
    S = M, x || (x = !0, O());
  }
  function $(M, N) {
    E = _(function() {
      M(e.unstable_now());
    }, N);
  }
  e.unstable_IdlePriority = 5, e.unstable_ImmediatePriority = 1, e.unstable_LowPriority = 4, e.unstable_NormalPriority = 3, e.unstable_Profiling = null, e.unstable_UserBlockingPriority = 2, e.unstable_cancelCallback = function(M) {
    M.callback = null;
  }, e.unstable_continueExecution = function() {
    y || g || (y = !0, I(C));
  }, e.unstable_forceFrameRate = function(M) {
    0 > M || 125 < M ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : z = 0 < M ? Math.floor(1e3 / M) : 5;
  }, e.unstable_getCurrentPriorityLevel = function() {
    return c;
  }, e.unstable_getFirstCallbackNode = function() {
    return n(a);
  }, e.unstable_next = function(M) {
    switch (c) {
      case 1:
      case 2:
      case 3:
        var N = 3;
        break;
      default:
        N = c;
    }
    var T = c;
    c = N;
    try {
      return M();
    } finally {
      c = T;
    }
  }, e.unstable_pauseExecution = function() {
  }, e.unstable_requestPaint = function() {
  }, e.unstable_runWithPriority = function(M, N) {
    switch (M) {
      case 1:
      case 2:
      case 3:
      case 4:
      case 5:
        break;
      default:
        M = 3;
    }
    var T = c;
    c = M;
    try {
      return N();
    } finally {
      c = T;
    }
  }, e.unstable_scheduleCallback = function(M, N, T) {
    var R = e.unstable_now();
    switch (typeof T == "object" && T !== null ? (T = T.delay, T = typeof T == "number" && 0 < T ? R + T : R) : T = R, M) {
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
    return H = T + H, M = { id: f++, callback: N, priorityLevel: M, startTime: T, expirationTime: H, sortIndex: -1 }, T > R ? (M.sortIndex = T, t(u, M), n(a) === null && M === n(u) && (w ? (h(E), E = -1) : w = !0, $(v, T - R))) : (M.sortIndex = H, t(a, M), y || g || (y = !0, I(C))), M;
  }, e.unstable_shouldYield = A, e.unstable_wrapCallback = function(M) {
    var N = c;
    return function() {
      var T = c;
      c = N;
      try {
        return M.apply(this, arguments);
      } finally {
        c = T;
      }
    };
  };
})(oh);
rh.exports = oh;
var Oy = rh.exports;
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var jy = D, Xe = Oy;
function V(e) {
  for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
  return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
}
var ih = /* @__PURE__ */ new Set(), go = {};
function Xn(e, t) {
  xr(e, t), xr(e + "Capture", t);
}
function xr(e, t) {
  for (go[e] = t, e = 0; e < t.length; e++) ih.add(t[e]);
}
var Ft = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), Us = Object.prototype.hasOwnProperty, Hy = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, zc = {}, Pc = {};
function Fy(e) {
  return Us.call(Pc, e) ? !0 : Us.call(zc, e) ? !1 : Hy.test(e) ? Pc[e] = !0 : (zc[e] = !0, !1);
}
function Vy(e, t, n, r) {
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
function By(e, t, n, r) {
  if (t === null || typeof t > "u" || Vy(e, t, n, r)) return !0;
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
var ru = /[\-:]([a-z])/g;
function ou(e) {
  return e[1].toUpperCase();
}
"accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
  var t = e.replace(
    ru,
    ou
  );
  Pe[t] = new Re(t, 1, !1, e, null, !1, !1);
});
"xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
  var t = e.replace(ru, ou);
  Pe[t] = new Re(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
});
["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
  var t = e.replace(ru, ou);
  Pe[t] = new Re(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
});
["tabIndex", "crossOrigin"].forEach(function(e) {
  Pe[e] = new Re(e, 1, !1, e.toLowerCase(), null, !1, !1);
});
Pe.xlinkHref = new Re("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1);
["src", "href", "action", "formAction"].forEach(function(e) {
  Pe[e] = new Re(e, 1, !1, e.toLowerCase(), null, !0, !0);
});
function iu(e, t, n, r) {
  var o = Pe.hasOwnProperty(t) ? Pe[t] : null;
  (o !== null ? o.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (By(t, n, o, r) && (n = null), r || o === null ? Fy(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : o.mustUseProperty ? e[o.propertyName] = n === null ? o.type === 3 ? !1 : "" : n : (t = o.attributeName, r = o.attributeNamespace, n === null ? e.removeAttribute(t) : (o = o.type, n = o === 3 || o === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
}
var Yt = jy.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, ei = Symbol.for("react.element"), Zn = Symbol.for("react.portal"), qn = Symbol.for("react.fragment"), lu = Symbol.for("react.strict_mode"), Ys = Symbol.for("react.profiler"), lh = Symbol.for("react.provider"), sh = Symbol.for("react.context"), su = Symbol.for("react.forward_ref"), Xs = Symbol.for("react.suspense"), Qs = Symbol.for("react.suspense_list"), au = Symbol.for("react.memo"), Kt = Symbol.for("react.lazy"), ah = Symbol.for("react.offscreen"), bc = Symbol.iterator;
function Fr(e) {
  return e === null || typeof e != "object" ? null : (e = bc && e[bc] || e["@@iterator"], typeof e == "function" ? e : null);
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
`), l = o.length - 1, s = i.length - 1; 1 <= l && 0 <= s && o[l] !== i[s]; ) s--;
      for (; 1 <= l && 0 <= s; l--, s--) if (o[l] !== i[s]) {
        if (l !== 1 || s !== 1)
          do
            if (l--, s--, 0 > s || o[l] !== i[s]) {
              var a = `
` + o[l].replace(" at new ", " at ");
              return e.displayName && a.includes("<anonymous>") && (a = a.replace("<anonymous>", e.displayName)), a;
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
function Wy(e) {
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
    case lu:
      return "StrictMode";
    case Xs:
      return "Suspense";
    case Qs:
      return "SuspenseList";
  }
  if (typeof e == "object") switch (e.$$typeof) {
    case sh:
      return (e.displayName || "Context") + ".Consumer";
    case lh:
      return (e._context.displayName || "Context") + ".Provider";
    case su:
      var t = e.render;
      return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
    case au:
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
function Uy(e) {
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
      return t === lu ? "StrictMode" : "Mode";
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
function Yy(e) {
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
  e._valueTracker || (e._valueTracker = Yy(e));
}
function ch(e) {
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
function fh(e, t) {
  t = t.checked, t != null && iu(e, "checked", t, !1);
}
function Zs(e, t) {
  fh(e, t);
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
function $c(e, t) {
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
function dh(e, t) {
  var n = pn(t.value), r = pn(t.defaultValue);
  n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
}
function Lc(e) {
  var t = e.textContent;
  t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
}
function hh(e) {
  switch (e) {
    case "svg":
      return "http://www.w3.org/2000/svg";
    case "math":
      return "http://www.w3.org/1998/Math/MathML";
    default:
      return "http://www.w3.org/1999/xhtml";
  }
}
function ea(e, t) {
  return e == null || e === "http://www.w3.org/1999/xhtml" ? hh(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
}
var ni, ph = function(e) {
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
}, Xy = ["Webkit", "ms", "Moz", "O"];
Object.keys(ro).forEach(function(e) {
  Xy.forEach(function(t) {
    t = t + e.charAt(0).toUpperCase() + e.substring(1), ro[t] = ro[e];
  });
});
function gh(e, t, n) {
  return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || ro.hasOwnProperty(e) && ro[e] ? ("" + t).trim() : t + "px";
}
function mh(e, t) {
  e = e.style;
  for (var n in t) if (t.hasOwnProperty(n)) {
    var r = n.indexOf("--") === 0, o = gh(n, t[n], r);
    n === "float" && (n = "cssFloat"), r ? e.setProperty(n, o) : e[n] = o;
  }
}
var Qy = me({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
function ta(e, t) {
  if (t) {
    if (Qy[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(V(137, e));
    if (t.dangerouslySetInnerHTML != null) {
      if (t.children != null) throw Error(V(60));
      if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(V(61));
    }
    if (t.style != null && typeof t.style != "object") throw Error(V(62));
  }
}
function na(e, t) {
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
var ra = null;
function uu(e) {
  return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
}
var oa = null, fr = null, dr = null;
function Ac(e) {
  if (e = Wo(e)) {
    if (typeof oa != "function") throw Error(V(280));
    var t = e.stateNode;
    t && (t = Pl(t), oa(e.stateNode, e.type, t));
  }
}
function yh(e) {
  fr ? dr ? dr.push(e) : dr = [e] : fr = e;
}
function vh() {
  if (fr) {
    var e = fr, t = dr;
    if (dr = fr = null, Ac(e), t) for (e = 0; e < t.length; e++) Ac(t[e]);
  }
}
function wh(e, t) {
  return e(t);
}
function xh() {
}
var as = !1;
function _h(e, t, n) {
  if (as) return e(t, n);
  as = !0;
  try {
    return wh(e, t, n);
  } finally {
    as = !1, (fr !== null || dr !== null) && (xh(), vh());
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
var ia = !1;
if (Ft) try {
  var Vr = {};
  Object.defineProperty(Vr, "passive", { get: function() {
    ia = !0;
  } }), window.addEventListener("test", Vr, Vr), window.removeEventListener("test", Vr, Vr);
} catch {
  ia = !1;
}
function Gy(e, t, n, r, o, i, l, s, a) {
  var u = Array.prototype.slice.call(arguments, 3);
  try {
    t.apply(n, u);
  } catch (f) {
    this.onError(f);
  }
}
var oo = !1, Bi = null, Wi = !1, la = null, Ky = { onError: function(e) {
  oo = !0, Bi = e;
} };
function Zy(e, t, n, r, o, i, l, s, a) {
  oo = !1, Bi = null, Gy.apply(Ky, arguments);
}
function qy(e, t, n, r, o, i, l, s, a) {
  if (Zy.apply(this, arguments), oo) {
    if (oo) {
      var u = Bi;
      oo = !1, Bi = null;
    } else throw Error(V(198));
    Wi || (Wi = !0, la = u);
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
function kh(e) {
  if (e.tag === 13) {
    var t = e.memoizedState;
    if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
  }
  return null;
}
function Dc(e) {
  if (Qn(e) !== e) throw Error(V(188));
}
function Jy(e) {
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
        if (i === n) return Dc(o), e;
        if (i === r) return Dc(o), t;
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
function Sh(e) {
  return e = Jy(e), e !== null ? Eh(e) : null;
}
function Eh(e) {
  if (e.tag === 5 || e.tag === 6) return e;
  for (e = e.child; e !== null; ) {
    var t = Eh(e);
    if (t !== null) return t;
    e = e.sibling;
  }
  return null;
}
var Ch = Xe.unstable_scheduleCallback, Rc = Xe.unstable_cancelCallback, ev = Xe.unstable_shouldYield, tv = Xe.unstable_requestPaint, we = Xe.unstable_now, nv = Xe.unstable_getCurrentPriorityLevel, cu = Xe.unstable_ImmediatePriority, Nh = Xe.unstable_UserBlockingPriority, Ui = Xe.unstable_NormalPriority, rv = Xe.unstable_LowPriority, Mh = Xe.unstable_IdlePriority, Cl = null, Ct = null;
function ov(e) {
  if (Ct && typeof Ct.onCommitFiberRoot == "function") try {
    Ct.onCommitFiberRoot(Cl, e, void 0, (e.current.flags & 128) === 128);
  } catch {
  }
}
var ht = Math.clz32 ? Math.clz32 : sv, iv = Math.log, lv = Math.LN2;
function sv(e) {
  return e >>>= 0, e === 0 ? 32 : 31 - (iv(e) / lv | 0) | 0;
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
function av(e, t) {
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
function uv(e, t) {
  for (var n = e.suspendedLanes, r = e.pingedLanes, o = e.expirationTimes, i = e.pendingLanes; 0 < i; ) {
    var l = 31 - ht(i), s = 1 << l, a = o[l];
    a === -1 ? (!(s & n) || s & r) && (o[l] = av(s, t)) : a <= t && (e.expiredLanes |= s), i &= ~s;
  }
}
function sa(e) {
  return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
}
function zh() {
  var e = ri;
  return ri <<= 1, !(ri & 4194240) && (ri = 64), e;
}
function us(e) {
  for (var t = [], n = 0; 31 > n; n++) t.push(e);
  return t;
}
function Vo(e, t, n) {
  e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - ht(t), e[t] = n;
}
function cv(e, t) {
  var n = e.pendingLanes & ~t;
  e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
  var r = e.eventTimes;
  for (e = e.expirationTimes; 0 < n; ) {
    var o = 31 - ht(n), i = 1 << o;
    t[o] = 0, r[o] = -1, e[o] = -1, n &= ~i;
  }
}
function fu(e, t) {
  var n = e.entangledLanes |= t;
  for (e = e.entanglements; n; ) {
    var r = 31 - ht(n), o = 1 << r;
    o & t | e[r] & t && (e[r] |= t), n &= ~o;
  }
}
var se = 0;
function Ph(e) {
  return e &= -e, 1 < e ? 4 < e ? e & 268435455 ? 16 : 536870912 : 4 : 1;
}
var bh, du, Ih, Th, $h, aa = !1, ii = [], on = null, ln = null, sn = null, vo = /* @__PURE__ */ new Map(), wo = /* @__PURE__ */ new Map(), Jt = [], fv = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
function Oc(e, t) {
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
  return e === null || e.nativeEvent !== i ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: i, targetContainers: [o] }, t !== null && (t = Wo(t), t !== null && du(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, o !== null && t.indexOf(o) === -1 && t.push(o), e);
}
function dv(e, t, n, r, o) {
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
function Lh(e) {
  var t = Mn(e.target);
  if (t !== null) {
    var n = Qn(t);
    if (n !== null) {
      if (t = n.tag, t === 13) {
        if (t = kh(n), t !== null) {
          e.blockedOn = t, $h(e.priority, function() {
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
    var n = ua(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
    if (n === null) {
      n = e.nativeEvent;
      var r = new n.constructor(n.type, n);
      ra = r, n.target.dispatchEvent(r), ra = null;
    } else return t = Wo(n), t !== null && du(t), e.blockedOn = n, !1;
    t.shift();
  }
  return !0;
}
function jc(e, t, n) {
  Mi(e) && n.delete(t);
}
function hv() {
  aa = !1, on !== null && Mi(on) && (on = null), ln !== null && Mi(ln) && (ln = null), sn !== null && Mi(sn) && (sn = null), vo.forEach(jc), wo.forEach(jc);
}
function Wr(e, t) {
  e.blockedOn === t && (e.blockedOn = null, aa || (aa = !0, Xe.unstable_scheduleCallback(Xe.unstable_NormalPriority, hv)));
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
  for (; 0 < Jt.length && (n = Jt[0], n.blockedOn === null); ) Lh(n), n.blockedOn === null && Jt.shift();
}
var hr = Yt.ReactCurrentBatchConfig, Xi = !0;
function pv(e, t, n, r) {
  var o = se, i = hr.transition;
  hr.transition = null;
  try {
    se = 1, hu(e, t, n, r);
  } finally {
    se = o, hr.transition = i;
  }
}
function gv(e, t, n, r) {
  var o = se, i = hr.transition;
  hr.transition = null;
  try {
    se = 4, hu(e, t, n, r);
  } finally {
    se = o, hr.transition = i;
  }
}
function hu(e, t, n, r) {
  if (Xi) {
    var o = ua(e, t, n, r);
    if (o === null) ws(e, t, r, Qi, n), Oc(e, r);
    else if (dv(o, e, t, n, r)) r.stopPropagation();
    else if (Oc(e, r), t & 4 && -1 < fv.indexOf(e)) {
      for (; o !== null; ) {
        var i = Wo(o);
        if (i !== null && bh(i), i = ua(e, t, n, r), i === null && ws(e, t, r, Qi, n), i === o) break;
        o = i;
      }
      o !== null && r.stopPropagation();
    } else ws(e, t, r, null, n);
  }
}
var Qi = null;
function ua(e, t, n, r) {
  if (Qi = null, e = uu(r), e = Mn(e), e !== null) if (t = Qn(e), t === null) e = null;
  else if (n = t.tag, n === 13) {
    if (e = kh(t), e !== null) return e;
    e = null;
  } else if (n === 3) {
    if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
    e = null;
  } else t !== e && (e = null);
  return Qi = e, null;
}
function Ah(e) {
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
      switch (nv()) {
        case cu:
          return 1;
        case Nh:
          return 4;
        case Ui:
        case rv:
          return 16;
        case Mh:
          return 536870912;
        default:
          return 16;
      }
    default:
      return 16;
  }
}
var nn = null, pu = null, zi = null;
function Dh() {
  if (zi) return zi;
  var e, t = pu, n = t.length, r, o = "value" in nn ? nn.value : nn.textContent, i = o.length;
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
function Hc() {
  return !1;
}
function Ke(e) {
  function t(n, r, o, i, l) {
    this._reactName = n, this._targetInst = o, this.type = r, this.nativeEvent = i, this.target = l, this.currentTarget = null;
    for (var s in e) e.hasOwnProperty(s) && (n = e[s], this[s] = n ? n(i) : i[s]);
    return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? li : Hc, this.isPropagationStopped = Hc, this;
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
}, defaultPrevented: 0, isTrusted: 0 }, gu = Ke(Rr), Bo = me({}, Rr, { view: 0, detail: 0 }), mv = Ke(Bo), cs, fs, Ur, Nl = me({}, Bo, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: mu, button: 0, buttons: 0, relatedTarget: function(e) {
  return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
}, movementX: function(e) {
  return "movementX" in e ? e.movementX : (e !== Ur && (Ur && e.type === "mousemove" ? (cs = e.screenX - Ur.screenX, fs = e.screenY - Ur.screenY) : fs = cs = 0, Ur = e), cs);
}, movementY: function(e) {
  return "movementY" in e ? e.movementY : fs;
} }), Fc = Ke(Nl), yv = me({}, Nl, { dataTransfer: 0 }), vv = Ke(yv), wv = me({}, Bo, { relatedTarget: 0 }), ds = Ke(wv), xv = me({}, Rr, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), _v = Ke(xv), kv = me({}, Rr, { clipboardData: function(e) {
  return "clipboardData" in e ? e.clipboardData : window.clipboardData;
} }), Sv = Ke(kv), Ev = me({}, Rr, { data: 0 }), Vc = Ke(Ev), Cv = {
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
}, Nv = {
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
}, Mv = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
function zv(e) {
  var t = this.nativeEvent;
  return t.getModifierState ? t.getModifierState(e) : (e = Mv[e]) ? !!t[e] : !1;
}
function mu() {
  return zv;
}
var Pv = me({}, Bo, { key: function(e) {
  if (e.key) {
    var t = Cv[e.key] || e.key;
    if (t !== "Unidentified") return t;
  }
  return e.type === "keypress" ? (e = Pi(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? Nv[e.keyCode] || "Unidentified" : "";
}, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: mu, charCode: function(e) {
  return e.type === "keypress" ? Pi(e) : 0;
}, keyCode: function(e) {
  return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
}, which: function(e) {
  return e.type === "keypress" ? Pi(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
} }), bv = Ke(Pv), Iv = me({}, Nl, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Bc = Ke(Iv), Tv = me({}, Bo, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: mu }), $v = Ke(Tv), Lv = me({}, Rr, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), Av = Ke(Lv), Dv = me({}, Nl, {
  deltaX: function(e) {
    return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
  },
  deltaY: function(e) {
    return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
  },
  deltaZ: 0,
  deltaMode: 0
}), Rv = Ke(Dv), Ov = [9, 13, 27, 32], yu = Ft && "CompositionEvent" in window, io = null;
Ft && "documentMode" in document && (io = document.documentMode);
var jv = Ft && "TextEvent" in window && !io, Rh = Ft && (!yu || io && 8 < io && 11 >= io), Wc = " ", Uc = !1;
function Oh(e, t) {
  switch (e) {
    case "keyup":
      return Ov.indexOf(t.keyCode) !== -1;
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
function jh(e) {
  return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
}
var Jn = !1;
function Hv(e, t) {
  switch (e) {
    case "compositionend":
      return jh(t);
    case "keypress":
      return t.which !== 32 ? null : (Uc = !0, Wc);
    case "textInput":
      return e = t.data, e === Wc && Uc ? null : e;
    default:
      return null;
  }
}
function Fv(e, t) {
  if (Jn) return e === "compositionend" || !yu && Oh(e, t) ? (e = Dh(), zi = pu = nn = null, Jn = !1, e) : null;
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
      return Rh && t.locale !== "ko" ? null : t.data;
    default:
      return null;
  }
}
var Vv = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
function Yc(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t === "input" ? !!Vv[e.type] : t === "textarea";
}
function Hh(e, t, n, r) {
  yh(r), t = Gi(t, "onChange"), 0 < t.length && (n = new gu("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
}
var lo = null, _o = null;
function Bv(e) {
  Zh(e, 0);
}
function Ml(e) {
  var t = nr(e);
  if (ch(t)) return e;
}
function Wv(e, t) {
  if (e === "change") return t;
}
var Fh = !1;
if (Ft) {
  var hs;
  if (Ft) {
    var ps = "oninput" in document;
    if (!ps) {
      var Xc = document.createElement("div");
      Xc.setAttribute("oninput", "return;"), ps = typeof Xc.oninput == "function";
    }
    hs = ps;
  } else hs = !1;
  Fh = hs && (!document.documentMode || 9 < document.documentMode);
}
function Qc() {
  lo && (lo.detachEvent("onpropertychange", Vh), _o = lo = null);
}
function Vh(e) {
  if (e.propertyName === "value" && Ml(_o)) {
    var t = [];
    Hh(t, _o, e, uu(e)), _h(Bv, t);
  }
}
function Uv(e, t, n) {
  e === "focusin" ? (Qc(), lo = t, _o = n, lo.attachEvent("onpropertychange", Vh)) : e === "focusout" && Qc();
}
function Yv(e) {
  if (e === "selectionchange" || e === "keyup" || e === "keydown") return Ml(_o);
}
function Xv(e, t) {
  if (e === "click") return Ml(t);
}
function Qv(e, t) {
  if (e === "input" || e === "change") return Ml(t);
}
function Gv(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var gt = typeof Object.is == "function" ? Object.is : Gv;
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
function Gc(e) {
  for (; e && e.firstChild; ) e = e.firstChild;
  return e;
}
function Kc(e, t) {
  var n = Gc(e);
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
    n = Gc(n);
  }
}
function Bh(e, t) {
  return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? Bh(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
}
function Wh() {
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
function vu(e) {
  var t = e && e.nodeName && e.nodeName.toLowerCase();
  return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
}
function Kv(e) {
  var t = Wh(), n = e.focusedElem, r = e.selectionRange;
  if (t !== n && n && n.ownerDocument && Bh(n.ownerDocument.documentElement, n)) {
    if (r !== null && vu(n)) {
      if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
      else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
        e = e.getSelection();
        var o = n.textContent.length, i = Math.min(r.start, o);
        r = r.end === void 0 ? i : Math.min(r.end, o), !e.extend && i > r && (o = r, r = i, i = o), o = Kc(n, i);
        var l = Kc(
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
var Zv = Ft && "documentMode" in document && 11 >= document.documentMode, er = null, ca = null, so = null, fa = !1;
function Zc(e, t, n) {
  var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
  fa || er == null || er !== Vi(r) || (r = er, "selectionStart" in r && vu(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), so && ko(so, r) || (so = r, r = Gi(ca, "onSelect"), 0 < r.length && (t = new gu("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = er)));
}
function si(e, t) {
  var n = {};
  return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
}
var tr = { animationend: si("Animation", "AnimationEnd"), animationiteration: si("Animation", "AnimationIteration"), animationstart: si("Animation", "AnimationStart"), transitionend: si("Transition", "TransitionEnd") }, gs = {}, Uh = {};
Ft && (Uh = document.createElement("div").style, "AnimationEvent" in window || (delete tr.animationend.animation, delete tr.animationiteration.animation, delete tr.animationstart.animation), "TransitionEvent" in window || delete tr.transitionend.transition);
function zl(e) {
  if (gs[e]) return gs[e];
  if (!tr[e]) return e;
  var t = tr[e], n;
  for (n in t) if (t.hasOwnProperty(n) && n in Uh) return gs[e] = t[n];
  return e;
}
var Yh = zl("animationend"), Xh = zl("animationiteration"), Qh = zl("animationstart"), Gh = zl("transitionend"), Kh = /* @__PURE__ */ new Map(), qc = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
function yn(e, t) {
  Kh.set(e, t), Xn(t, [e]);
}
for (var ms = 0; ms < qc.length; ms++) {
  var ys = qc[ms], qv = ys.toLowerCase(), Jv = ys[0].toUpperCase() + ys.slice(1);
  yn(qv, "on" + Jv);
}
yn(Yh, "onAnimationEnd");
yn(Xh, "onAnimationIteration");
yn(Qh, "onAnimationStart");
yn("dblclick", "onDoubleClick");
yn("focusin", "onFocus");
yn("focusout", "onBlur");
yn(Gh, "onTransitionEnd");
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
var eo = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), ew = new Set("cancel close invalid load scroll toggle".split(" ").concat(eo));
function Jc(e, t, n) {
  var r = e.type || "unknown-event";
  e.currentTarget = n, qy(r, t, void 0, e), e.currentTarget = null;
}
function Zh(e, t) {
  t = (t & 4) !== 0;
  for (var n = 0; n < e.length; n++) {
    var r = e[n], o = r.event;
    r = r.listeners;
    e: {
      var i = void 0;
      if (t) for (var l = r.length - 1; 0 <= l; l--) {
        var s = r[l], a = s.instance, u = s.currentTarget;
        if (s = s.listener, a !== i && o.isPropagationStopped()) break e;
        Jc(o, s, u), i = a;
      }
      else for (l = 0; l < r.length; l++) {
        if (s = r[l], a = s.instance, u = s.currentTarget, s = s.listener, a !== i && o.isPropagationStopped()) break e;
        Jc(o, s, u), i = a;
      }
    }
  }
  if (Wi) throw e = la, Wi = !1, la = null, e;
}
function ce(e, t) {
  var n = t[ma];
  n === void 0 && (n = t[ma] = /* @__PURE__ */ new Set());
  var r = e + "__bubble";
  n.has(r) || (qh(t, e, 2, !1), n.add(r));
}
function vs(e, t, n) {
  var r = 0;
  t && (r |= 4), qh(n, e, r, t);
}
var ai = "_reactListening" + Math.random().toString(36).slice(2);
function So(e) {
  if (!e[ai]) {
    e[ai] = !0, ih.forEach(function(n) {
      n !== "selectionchange" && (ew.has(n) || vs(n, !1, e), vs(n, !0, e));
    });
    var t = e.nodeType === 9 ? e : e.ownerDocument;
    t === null || t[ai] || (t[ai] = !0, vs("selectionchange", !1, t));
  }
}
function qh(e, t, n, r) {
  switch (Ah(t)) {
    case 1:
      var o = pv;
      break;
    case 4:
      o = gv;
      break;
    default:
      o = hu;
  }
  n = o.bind(null, t, n, e), o = void 0, !ia || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (o = !0), r ? o !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: o }) : e.addEventListener(t, n, !0) : o !== void 0 ? e.addEventListener(t, n, { passive: o }) : e.addEventListener(t, n, !1);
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
        var a = l.tag;
        if ((a === 3 || a === 4) && (a = l.stateNode.containerInfo, a === o || a.nodeType === 8 && a.parentNode === o)) return;
        l = l.return;
      }
      for (; s !== null; ) {
        if (l = Mn(s), l === null) return;
        if (a = l.tag, a === 5 || a === 6) {
          r = i = l;
          continue e;
        }
        s = s.parentNode;
      }
    }
    r = r.return;
  }
  _h(function() {
    var u = i, f = uu(n), d = [];
    e: {
      var c = Kh.get(e);
      if (c !== void 0) {
        var g = gu, y = e;
        switch (e) {
          case "keypress":
            if (Pi(n) === 0) break e;
          case "keydown":
          case "keyup":
            g = bv;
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
            g = Fc;
            break;
          case "drag":
          case "dragend":
          case "dragenter":
          case "dragexit":
          case "dragleave":
          case "dragover":
          case "dragstart":
          case "drop":
            g = vv;
            break;
          case "touchcancel":
          case "touchend":
          case "touchmove":
          case "touchstart":
            g = $v;
            break;
          case Yh:
          case Xh:
          case Qh:
            g = _v;
            break;
          case Gh:
            g = Av;
            break;
          case "scroll":
            g = mv;
            break;
          case "wheel":
            g = Rv;
            break;
          case "copy":
          case "cut":
          case "paste":
            g = Sv;
            break;
          case "gotpointercapture":
          case "lostpointercapture":
          case "pointercancel":
          case "pointerdown":
          case "pointermove":
          case "pointerout":
          case "pointerover":
          case "pointerup":
            g = Bc;
        }
        var w = (t & 4) !== 0, _ = !w && e === "scroll", h = w ? c !== null ? c + "Capture" : null : c;
        w = [];
        for (var m = u, p; m !== null; ) {
          p = m;
          var v = p.stateNode;
          if (p.tag === 5 && v !== null && (p = v, h !== null && (v = yo(m, h), v != null && w.push(Eo(m, v, p)))), _) break;
          m = m.return;
        }
        0 < w.length && (c = new g(c, y, null, n, f), d.push({ event: c, listeners: w }));
      }
    }
    if (!(t & 7)) {
      e: {
        if (c = e === "mouseover" || e === "pointerover", g = e === "mouseout" || e === "pointerout", c && n !== ra && (y = n.relatedTarget || n.fromElement) && (Mn(y) || y[Vt])) break e;
        if ((g || c) && (c = f.window === f ? f : (c = f.ownerDocument) ? c.defaultView || c.parentWindow : window, g ? (y = n.relatedTarget || n.toElement, g = u, y = y ? Mn(y) : null, y !== null && (_ = Qn(y), y !== _ || y.tag !== 5 && y.tag !== 6) && (y = null)) : (g = null, y = u), g !== y)) {
          if (w = Fc, v = "onMouseLeave", h = "onMouseEnter", m = "mouse", (e === "pointerout" || e === "pointerover") && (w = Bc, v = "onPointerLeave", h = "onPointerEnter", m = "pointer"), _ = g == null ? c : nr(g), p = y == null ? c : nr(y), c = new w(v, m + "leave", g, n, f), c.target = _, c.relatedTarget = p, v = null, Mn(f) === u && (w = new w(h, m + "enter", y, n, f), w.target = p, w.relatedTarget = _, v = w), _ = v, g && y) t: {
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
          g !== null && ef(d, c, g, w, !1), y !== null && _ !== null && ef(d, _, y, w, !0);
        }
      }
      e: {
        if (c = u ? nr(u) : window, g = c.nodeName && c.nodeName.toLowerCase(), g === "select" || g === "input" && c.type === "file") var C = Wv;
        else if (Yc(c)) if (Fh) C = Qv;
        else {
          C = Yv;
          var x = Uv;
        }
        else (g = c.nodeName) && g.toLowerCase() === "input" && (c.type === "checkbox" || c.type === "radio") && (C = Xv);
        if (C && (C = C(e, u))) {
          Hh(d, C, n, f);
          break e;
        }
        x && x(e, c, u), e === "focusout" && (x = c._wrapperState) && x.controlled && c.type === "number" && qs(c, "number", c.value);
      }
      switch (x = u ? nr(u) : window, e) {
        case "focusin":
          (Yc(x) || x.contentEditable === "true") && (er = x, ca = u, so = null);
          break;
        case "focusout":
          so = ca = er = null;
          break;
        case "mousedown":
          fa = !0;
          break;
        case "contextmenu":
        case "mouseup":
        case "dragend":
          fa = !1, Zc(d, n, f);
          break;
        case "selectionchange":
          if (Zv) break;
        case "keydown":
        case "keyup":
          Zc(d, n, f);
      }
      var S;
      if (yu) e: {
        switch (e) {
          case "compositionstart":
            var E = "onCompositionStart";
            break e;
          case "compositionend":
            E = "onCompositionEnd";
            break e;
          case "compositionupdate":
            E = "onCompositionUpdate";
            break e;
        }
        E = void 0;
      }
      else Jn ? Oh(e, n) && (E = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (E = "onCompositionStart");
      E && (Rh && n.locale !== "ko" && (Jn || E !== "onCompositionStart" ? E === "onCompositionEnd" && Jn && (S = Dh()) : (nn = f, pu = "value" in nn ? nn.value : nn.textContent, Jn = !0)), x = Gi(u, E), 0 < x.length && (E = new Vc(E, e, null, n, f), d.push({ event: E, listeners: x }), S ? E.data = S : (S = jh(n), S !== null && (E.data = S)))), (S = jv ? Hv(e, n) : Fv(e, n)) && (u = Gi(u, "onBeforeInput"), 0 < u.length && (f = new Vc("onBeforeInput", "beforeinput", null, n, f), d.push({ event: f, listeners: u }), f.data = S));
    }
    Zh(d, t);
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
function ef(e, t, n, r, o) {
  for (var i = t._reactName, l = []; n !== null && n !== r; ) {
    var s = n, a = s.alternate, u = s.stateNode;
    if (a !== null && a === r) break;
    s.tag === 5 && u !== null && (s = u, o ? (a = yo(n, i), a != null && l.unshift(Eo(n, a, s))) : o || (a = yo(n, i), a != null && l.push(Eo(n, a, s)))), n = n.return;
  }
  l.length !== 0 && e.push({ event: t, listeners: l });
}
var tw = /\r\n?/g, nw = /\u0000|\uFFFD/g;
function tf(e) {
  return (typeof e == "string" ? e : "" + e).replace(tw, `
`).replace(nw, "");
}
function ui(e, t, n) {
  if (t = tf(t), tf(e) !== t && n) throw Error(V(425));
}
function Ki() {
}
var da = null, ha = null;
function pa(e, t) {
  return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
}
var ga = typeof setTimeout == "function" ? setTimeout : void 0, rw = typeof clearTimeout == "function" ? clearTimeout : void 0, nf = typeof Promise == "function" ? Promise : void 0, ow = typeof queueMicrotask == "function" ? queueMicrotask : typeof nf < "u" ? function(e) {
  return nf.resolve(null).then(e).catch(iw);
} : ga;
function iw(e) {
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
function an(e) {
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
function rf(e) {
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
var Or = Math.random().toString(36).slice(2), Et = "__reactFiber$" + Or, Co = "__reactProps$" + Or, Vt = "__reactContainer$" + Or, ma = "__reactEvents$" + Or, lw = "__reactListeners$" + Or, sw = "__reactHandles$" + Or;
function Mn(e) {
  var t = e[Et];
  if (t) return t;
  for (var n = e.parentNode; n; ) {
    if (t = n[Vt] || n[Et]) {
      if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = rf(e); e !== null; ) {
        if (n = e[Et]) return n;
        e = rf(e);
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
var ya = [], rr = -1;
function vn(e) {
  return { current: e };
}
function fe(e) {
  0 > rr || (e.current = ya[rr], ya[rr] = null, rr--);
}
function ue(e, t) {
  rr++, ya[rr] = e.current, e.current = t;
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
function of(e, t, n) {
  if ($e.current !== gn) throw Error(V(168));
  ue($e, t), ue(He, n);
}
function Jh(e, t, n) {
  var r = e.stateNode;
  if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
  r = r.getChildContext();
  for (var o in r) if (!(o in t)) throw Error(V(108, Uy(e) || "Unknown", o));
  return me({}, n, r);
}
function qi(e) {
  return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || gn, Dn = $e.current, ue($e, e), ue(He, He.current), !0;
}
function lf(e, t, n) {
  var r = e.stateNode;
  if (!r) throw Error(V(169));
  n ? (e = Jh(e, t, Dn), r.__reactInternalMemoizedMergedChildContext = e, fe(He), fe($e), ue($e, e)) : fe(He), ue(He, n);
}
var At = null, bl = !1, _s = !1;
function ep(e) {
  At === null ? At = [e] : At.push(e);
}
function aw(e) {
  bl = !0, ep(e);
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
      At = null, bl = !1;
    } catch (o) {
      throw At !== null && (At = At.slice(e + 1)), Ch(cu, wn), o;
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
function tp(e, t, n) {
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
function wu(e) {
  e.return !== null && (En(e, 1), tp(e, 1, 0));
}
function xu(e) {
  for (; e === Ji; ) Ji = or[--ir], or[ir] = null, el = or[--ir], or[ir] = null;
  for (; e === Rn; ) Rn = qe[--Je], qe[Je] = null, Rt = qe[--Je], qe[Je] = null, Dt = qe[--Je], qe[Je] = null;
}
var Ye = null, Ue = null, he = !1, ut = null;
function np(e, t) {
  var n = et(5, null, null, 0);
  n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
}
function sf(e, t) {
  switch (e.tag) {
    case 5:
      var n = e.type;
      return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, Ye = e, Ue = an(t.firstChild), !0) : !1;
    case 6:
      return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, Ye = e, Ue = null, !0) : !1;
    case 13:
      return t = t.nodeType !== 8 ? null : t, t !== null ? (n = Rn !== null ? { id: Dt, overflow: Rt } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = et(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, Ye = e, Ue = null, !0) : !1;
    default:
      return !1;
  }
}
function va(e) {
  return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
}
function wa(e) {
  if (he) {
    var t = Ue;
    if (t) {
      var n = t;
      if (!sf(e, t)) {
        if (va(e)) throw Error(V(418));
        t = an(n.nextSibling);
        var r = Ye;
        t && sf(e, t) ? np(r, n) : (e.flags = e.flags & -4097 | 2, he = !1, Ye = e);
      }
    } else {
      if (va(e)) throw Error(V(418));
      e.flags = e.flags & -4097 | 2, he = !1, Ye = e;
    }
  }
}
function af(e) {
  for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
  Ye = e;
}
function ci(e) {
  if (e !== Ye) return !1;
  if (!he) return af(e), he = !0, !1;
  var t;
  if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !pa(e.type, e.memoizedProps)), t && (t = Ue)) {
    if (va(e)) throw rp(), Error(V(418));
    for (; t; ) np(e, t), t = an(t.nextSibling);
  }
  if (af(e), e.tag === 13) {
    if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(V(317));
    e: {
      for (e = e.nextSibling, t = 0; e; ) {
        if (e.nodeType === 8) {
          var n = e.data;
          if (n === "/$") {
            if (t === 0) {
              Ue = an(e.nextSibling);
              break e;
            }
            t--;
          } else n !== "$" && n !== "$!" && n !== "$?" || t++;
        }
        e = e.nextSibling;
      }
      Ue = null;
    }
  } else Ue = Ye ? an(e.stateNode.nextSibling) : null;
  return !0;
}
function rp() {
  for (var e = Ue; e; ) e = an(e.nextSibling);
}
function kr() {
  Ue = Ye = null, he = !1;
}
function _u(e) {
  ut === null ? ut = [e] : ut.push(e);
}
var uw = Yt.ReactCurrentBatchConfig;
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
function op(e) {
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
  function a(h, m, p, v) {
    var C = p.type;
    return C === qn ? f(h, m, p.props.children, v, p.key) : m !== null && (m.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Kt && uf(C) === m.type) ? (v = o(m, p.props), v.ref = Yr(h, m, p), v.return = h, v) : (v = Di(p.type, p.key, p.props, null, h.mode, v), v.ref = Yr(h, m, p), v.return = h, v);
  }
  function u(h, m, p, v) {
    return m === null || m.tag !== 4 || m.stateNode.containerInfo !== p.containerInfo || m.stateNode.implementation !== p.implementation ? (m = Ps(p, h.mode, v), m.return = h, m) : (m = o(m, p.children || []), m.return = h, m);
  }
  function f(h, m, p, v, C) {
    return m === null || m.tag !== 7 ? (m = Tn(p, h.mode, v, C), m.return = h, m) : (m = o(m, p), m.return = h, m);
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
      if (qr(m) || Fr(m)) return m = Tn(m, h.mode, p, null), m.return = h, m;
      fi(h, m);
    }
    return null;
  }
  function c(h, m, p, v) {
    var C = m !== null ? m.key : null;
    if (typeof p == "string" && p !== "" || typeof p == "number") return C !== null ? null : s(h, m, "" + p, v);
    if (typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case ei:
          return p.key === C ? a(h, m, p, v) : null;
        case Zn:
          return p.key === C ? u(h, m, p, v) : null;
        case Kt:
          return C = p._init, c(
            h,
            m,
            C(p._payload),
            v
          );
      }
      if (qr(p) || Fr(p)) return C !== null ? null : f(h, m, p, v, null);
      fi(h, p);
    }
    return null;
  }
  function g(h, m, p, v, C) {
    if (typeof v == "string" && v !== "" || typeof v == "number") return h = h.get(p) || null, s(m, h, "" + v, C);
    if (typeof v == "object" && v !== null) {
      switch (v.$$typeof) {
        case ei:
          return h = h.get(v.key === null ? p : v.key) || null, a(m, h, v, C);
        case Zn:
          return h = h.get(v.key === null ? p : v.key) || null, u(m, h, v, C);
        case Kt:
          var x = v._init;
          return g(h, m, p, x(v._payload), C);
      }
      if (qr(v) || Fr(v)) return h = h.get(p) || null, f(m, h, v, C, null);
      fi(m, v);
    }
    return null;
  }
  function y(h, m, p, v) {
    for (var C = null, x = null, S = m, E = m = 0, z = null; S !== null && E < p.length; E++) {
      S.index > E ? (z = S, S = null) : z = S.sibling;
      var L = c(h, S, p[E], v);
      if (L === null) {
        S === null && (S = z);
        break;
      }
      e && S && L.alternate === null && t(h, S), m = i(L, m, E), x === null ? C = L : x.sibling = L, x = L, S = z;
    }
    if (E === p.length) return n(h, S), he && En(h, E), C;
    if (S === null) {
      for (; E < p.length; E++) S = d(h, p[E], v), S !== null && (m = i(S, m, E), x === null ? C = S : x.sibling = S, x = S);
      return he && En(h, E), C;
    }
    for (S = r(h, S); E < p.length; E++) z = g(S, h, E, p[E], v), z !== null && (e && z.alternate !== null && S.delete(z.key === null ? E : z.key), m = i(z, m, E), x === null ? C = z : x.sibling = z, x = z);
    return e && S.forEach(function(A) {
      return t(h, A);
    }), he && En(h, E), C;
  }
  function w(h, m, p, v) {
    var C = Fr(p);
    if (typeof C != "function") throw Error(V(150));
    if (p = C.call(p), p == null) throw Error(V(151));
    for (var x = C = null, S = m, E = m = 0, z = null, L = p.next(); S !== null && !L.done; E++, L = p.next()) {
      S.index > E ? (z = S, S = null) : z = S.sibling;
      var A = c(h, S, L.value, v);
      if (A === null) {
        S === null && (S = z);
        break;
      }
      e && S && A.alternate === null && t(h, S), m = i(A, m, E), x === null ? C = A : x.sibling = A, x = A, S = z;
    }
    if (L.done) return n(
      h,
      S
    ), he && En(h, E), C;
    if (S === null) {
      for (; !L.done; E++, L = p.next()) L = d(h, L.value, v), L !== null && (m = i(L, m, E), x === null ? C = L : x.sibling = L, x = L);
      return he && En(h, E), C;
    }
    for (S = r(h, S); !L.done; E++, L = p.next()) L = g(S, h, E, L.value, v), L !== null && (e && L.alternate !== null && S.delete(L.key === null ? E : L.key), m = i(L, m, E), x === null ? C = L : x.sibling = L, x = L);
    return e && S.forEach(function(F) {
      return t(h, F);
    }), he && En(h, E), C;
  }
  function _(h, m, p, v) {
    if (typeof p == "object" && p !== null && p.type === qn && p.key === null && (p = p.props.children), typeof p == "object" && p !== null) {
      switch (p.$$typeof) {
        case ei:
          e: {
            for (var C = p.key, x = m; x !== null; ) {
              if (x.key === C) {
                if (C = p.type, C === qn) {
                  if (x.tag === 7) {
                    n(h, x.sibling), m = o(x, p.props.children), m.return = h, h = m;
                    break e;
                  }
                } else if (x.elementType === C || typeof C == "object" && C !== null && C.$$typeof === Kt && uf(C) === x.type) {
                  n(h, x.sibling), m = o(x, p.props), m.ref = Yr(h, x, p), m.return = h, h = m;
                  break e;
                }
                n(h, x);
                break;
              } else t(h, x);
              x = x.sibling;
            }
            p.type === qn ? (m = Tn(p.props.children, h.mode, v, p.key), m.return = h, h = m) : (v = Di(p.type, p.key, p.props, null, h.mode, v), v.ref = Yr(h, m, p), v.return = h, h = v);
          }
          return l(h);
        case Zn:
          e: {
            for (x = p.key; m !== null; ) {
              if (m.key === x) if (m.tag === 4 && m.stateNode.containerInfo === p.containerInfo && m.stateNode.implementation === p.implementation) {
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
          return x = p._init, _(h, m, x(p._payload), v);
      }
      if (qr(p)) return y(h, m, p, v);
      if (Fr(p)) return w(h, m, p, v);
      fi(h, p);
    }
    return typeof p == "string" && p !== "" || typeof p == "number" ? (p = "" + p, m !== null && m.tag === 6 ? (n(h, m.sibling), m = o(m, p), m.return = h, h = m) : (n(h, m), m = zs(p, h.mode, v), m.return = h, h = m), l(h)) : n(h, m);
  }
  return _;
}
var Sr = op(!0), ip = op(!1), tl = vn(null), nl = null, lr = null, ku = null;
function Su() {
  ku = lr = nl = null;
}
function Eu(e) {
  var t = tl.current;
  fe(tl), e._currentValue = t;
}
function xa(e, t, n) {
  for (; e !== null; ) {
    var r = e.alternate;
    if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
    e = e.return;
  }
}
function pr(e, t) {
  nl = e, ku = lr = null, e = e.dependencies, e !== null && e.firstContext !== null && (e.lanes & t && (je = !0), e.firstContext = null);
}
function nt(e) {
  var t = e._currentValue;
  if (ku !== e) if (e = { context: e, memoizedValue: t, next: null }, lr === null) {
    if (nl === null) throw Error(V(308));
    lr = e, nl.dependencies = { lanes: 0, firstContext: e };
  } else lr = lr.next = e;
  return t;
}
var zn = null;
function Cu(e) {
  zn === null ? zn = [e] : zn.push(e);
}
function lp(e, t, n, r) {
  var o = t.interleaved;
  return o === null ? (n.next = n, Cu(t)) : (n.next = o.next, o.next = n), t.interleaved = n, Bt(e, r);
}
function Bt(e, t) {
  e.lanes |= t;
  var n = e.alternate;
  for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
  return n.tag === 3 ? n.stateNode : null;
}
var Zt = !1;
function Nu(e) {
  e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
}
function sp(e, t) {
  e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
}
function Ht(e, t) {
  return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
}
function un(e, t, n) {
  var r = e.updateQueue;
  if (r === null) return null;
  if (r = r.shared, ie & 2) {
    var o = r.pending;
    return o === null ? t.next = t : (t.next = o.next, o.next = t), r.pending = t, Bt(e, n);
  }
  return o = r.interleaved, o === null ? (t.next = t, Cu(r)) : (t.next = o.next, o.next = t), r.interleaved = t, Bt(e, n);
}
function bi(e, t, n) {
  if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, fu(e, n);
  }
}
function cf(e, t) {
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
    var a = s, u = a.next;
    a.next = null, l === null ? i = u : l.next = u, l = a;
    var f = e.alternate;
    f !== null && (f = f.updateQueue, s = f.lastBaseUpdate, s !== l && (s === null ? f.firstBaseUpdate = u : s.next = u, f.lastBaseUpdate = a));
  }
  if (i !== null) {
    var d = o.baseState;
    l = 0, f = u = a = null, s = i;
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
      } else g = { eventTime: g, lane: c, tag: s.tag, payload: s.payload, callback: s.callback, next: null }, f === null ? (u = f = g, a = d) : f = f.next = g, l |= c;
      if (s = s.next, s === null) {
        if (s = o.shared.pending, s === null) break;
        c = s, s = c.next, c.next = null, o.lastBaseUpdate = c, o.shared.pending = null;
      }
    } while (!0);
    if (f === null && (a = d), o.baseState = a, o.firstBaseUpdate = u, o.lastBaseUpdate = f, t = o.shared.interleaved, t !== null) {
      o = t;
      do
        l |= o.lane, o = o.next;
      while (o !== t);
    } else i === null && (o.shared.lanes = 0);
    jn |= l, e.lanes = l, e.memoizedState = d;
  }
}
function ff(e, t, n) {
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
function Mu(e, t) {
  switch (ue(Mo, t), ue(No, e), ue(Nt, Uo), e = t.nodeType, e) {
    case 9:
    case 11:
      t = (t = t.documentElement) ? t.namespaceURI : ea(null, "");
      break;
    default:
      e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = ea(t, e);
  }
  fe(Nt), ue(Nt, t);
}
function Er() {
  fe(Nt), fe(No), fe(Mo);
}
function ap(e) {
  Pn(Mo.current);
  var t = Pn(Nt.current), n = ea(t, e.type);
  t !== n && (ue(No, e), ue(Nt, n));
}
function zu(e) {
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
function Pu() {
  for (var e = 0; e < ks.length; e++) ks[e]._workInProgressVersionPrimary = null;
  ks.length = 0;
}
var Ii = Yt.ReactCurrentDispatcher, Ss = Yt.ReactCurrentBatchConfig, On = 0, ge = null, ke = null, Ee = null, il = !1, ao = !1, zo = 0, cw = 0;
function be() {
  throw Error(V(321));
}
function bu(e, t) {
  if (t === null) return !1;
  for (var n = 0; n < t.length && n < e.length; n++) if (!gt(e[n], t[n])) return !1;
  return !0;
}
function Iu(e, t, n, r, o, i) {
  if (On = i, ge = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, Ii.current = e === null || e.memoizedState === null ? pw : gw, e = n(r, o), ao) {
    i = 0;
    do {
      if (ao = !1, zo = 0, 25 <= i) throw Error(V(301));
      i += 1, Ee = ke = null, t.updateQueue = null, Ii.current = mw, e = n(r, o);
    } while (ao);
  }
  if (Ii.current = ll, t = ke !== null && ke.next !== null, On = 0, Ee = ke = ge = null, il = !1, t) throw Error(V(300));
  return e;
}
function Tu() {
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
    var s = l = null, a = null, u = i;
    do {
      var f = u.lane;
      if ((On & f) === f) a !== null && (a = a.next = { lane: 0, action: u.action, hasEagerState: u.hasEagerState, eagerState: u.eagerState, next: null }), r = u.hasEagerState ? u.eagerState : e(r, u.action);
      else {
        var d = {
          lane: f,
          action: u.action,
          hasEagerState: u.hasEagerState,
          eagerState: u.eagerState,
          next: null
        };
        a === null ? (s = a = d, l = r) : a = a.next = d, ge.lanes |= f, jn |= f;
      }
      u = u.next;
    } while (u !== null && u !== i);
    a === null ? l = r : a.next = s, gt(r, t.memoizedState) || (je = !0), t.memoizedState = r, t.baseState = l, t.baseQueue = a, n.lastRenderedState = r;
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
function cp(e, t) {
  var n = ge, r = rt(), o = t(), i = !gt(r.memoizedState, o);
  if (i && (r.memoizedState = o, je = !0), r = r.queue, $u(hp.bind(null, n, r, e), [e]), r.getSnapshot !== t || i || Ee !== null && Ee.memoizedState.tag & 1) {
    if (n.flags |= 2048, bo(9, dp.bind(null, n, r, o, t), void 0, null), Ne === null) throw Error(V(349));
    On & 30 || fp(n, t, o);
  }
  return o;
}
function fp(e, t, n) {
  e.flags |= 16384, e = { getSnapshot: t, value: n }, t = ge.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, ge.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
}
function dp(e, t, n, r) {
  t.value = n, t.getSnapshot = r, pp(t) && gp(e);
}
function hp(e, t, n) {
  return n(function() {
    pp(t) && gp(e);
  });
}
function pp(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !gt(e, n);
  } catch {
    return !0;
  }
}
function gp(e) {
  var t = Bt(e, 1);
  t !== null && pt(t, e, 1, -1);
}
function df(e) {
  var t = kt();
  return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: Po, lastRenderedState: e }, t.queue = e, e = e.dispatch = hw.bind(null, ge, e), [t.memoizedState, e];
}
function bo(e, t, n, r) {
  return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = ge.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, ge.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
}
function mp() {
  return rt().memoizedState;
}
function Ti(e, t, n, r) {
  var o = kt();
  ge.flags |= e, o.memoizedState = bo(1 | t, n, void 0, r === void 0 ? null : r);
}
function Il(e, t, n, r) {
  var o = rt();
  r = r === void 0 ? null : r;
  var i = void 0;
  if (ke !== null) {
    var l = ke.memoizedState;
    if (i = l.destroy, r !== null && bu(r, l.deps)) {
      o.memoizedState = bo(t, n, i, r);
      return;
    }
  }
  ge.flags |= e, o.memoizedState = bo(1 | t, n, i, r);
}
function hf(e, t) {
  return Ti(8390656, 8, e, t);
}
function $u(e, t) {
  return Il(2048, 8, e, t);
}
function yp(e, t) {
  return Il(4, 2, e, t);
}
function vp(e, t) {
  return Il(4, 4, e, t);
}
function wp(e, t) {
  if (typeof t == "function") return e = e(), t(e), function() {
    t(null);
  };
  if (t != null) return e = e(), t.current = e, function() {
    t.current = null;
  };
}
function xp(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Il(4, 4, wp.bind(null, t, e), n);
}
function Lu() {
}
function _p(e, t) {
  var n = rt();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && bu(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
}
function kp(e, t) {
  var n = rt();
  t = t === void 0 ? null : t;
  var r = n.memoizedState;
  return r !== null && t !== null && bu(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
}
function Sp(e, t, n) {
  return On & 21 ? (gt(n, t) || (n = zh(), ge.lanes |= n, jn |= n, e.baseState = !0), t) : (e.baseState && (e.baseState = !1, je = !0), e.memoizedState = n);
}
function fw(e, t) {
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
function Ep() {
  return rt().memoizedState;
}
function dw(e, t, n) {
  var r = fn(e);
  if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, Cp(e)) Np(t, n);
  else if (n = lp(e, t, n, r), n !== null) {
    var o = Ae();
    pt(n, e, r, o), Mp(n, t, r);
  }
}
function hw(e, t, n) {
  var r = fn(e), o = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
  if (Cp(e)) Np(t, o);
  else {
    var i = e.alternate;
    if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null)) try {
      var l = t.lastRenderedState, s = i(l, n);
      if (o.hasEagerState = !0, o.eagerState = s, gt(s, l)) {
        var a = t.interleaved;
        a === null ? (o.next = o, Cu(t)) : (o.next = a.next, a.next = o), t.interleaved = o;
        return;
      }
    } catch {
    } finally {
    }
    n = lp(e, t, o, r), n !== null && (o = Ae(), pt(n, e, r, o), Mp(n, t, r));
  }
}
function Cp(e) {
  var t = e.alternate;
  return e === ge || t !== null && t === ge;
}
function Np(e, t) {
  ao = il = !0;
  var n = e.pending;
  n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
}
function Mp(e, t, n) {
  if (n & 4194240) {
    var r = t.lanes;
    r &= e.pendingLanes, n |= r, t.lanes = n, fu(e, n);
  }
}
var ll = { readContext: nt, useCallback: be, useContext: be, useEffect: be, useImperativeHandle: be, useInsertionEffect: be, useLayoutEffect: be, useMemo: be, useReducer: be, useRef: be, useState: be, useDebugValue: be, useDeferredValue: be, useTransition: be, useMutableSource: be, useSyncExternalStore: be, useId: be, unstable_isNewReconciler: !1 }, pw = { readContext: nt, useCallback: function(e, t) {
  return kt().memoizedState = [e, t === void 0 ? null : t], e;
}, useContext: nt, useEffect: hf, useImperativeHandle: function(e, t, n) {
  return n = n != null ? n.concat([e]) : null, Ti(
    4194308,
    4,
    wp.bind(null, t, e),
    n
  );
}, useLayoutEffect: function(e, t) {
  return Ti(4194308, 4, e, t);
}, useInsertionEffect: function(e, t) {
  return Ti(4, 2, e, t);
}, useMemo: function(e, t) {
  var n = kt();
  return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
}, useReducer: function(e, t, n) {
  var r = kt();
  return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = dw.bind(null, ge, e), [r.memoizedState, e];
}, useRef: function(e) {
  var t = kt();
  return e = { current: e }, t.memoizedState = e;
}, useState: df, useDebugValue: Lu, useDeferredValue: function(e) {
  return kt().memoizedState = e;
}, useTransition: function() {
  var e = df(!1), t = e[0];
  return e = fw.bind(null, e[1]), kt().memoizedState = e, [t, e];
}, useMutableSource: function() {
}, useSyncExternalStore: function(e, t, n) {
  var r = ge, o = kt();
  if (he) {
    if (n === void 0) throw Error(V(407));
    n = n();
  } else {
    if (n = t(), Ne === null) throw Error(V(349));
    On & 30 || fp(r, t, n);
  }
  o.memoizedState = n;
  var i = { value: n, getSnapshot: t };
  return o.queue = i, hf(hp.bind(
    null,
    r,
    i,
    e
  ), [e]), r.flags |= 2048, bo(9, dp.bind(null, r, i, n, t), void 0, null), n;
}, useId: function() {
  var e = kt(), t = Ne.identifierPrefix;
  if (he) {
    var n = Rt, r = Dt;
    n = (r & ~(1 << 32 - ht(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = zo++, 0 < n && (t += "H" + n.toString(32)), t += ":";
  } else n = cw++, t = ":" + t + "r" + n.toString(32) + ":";
  return e.memoizedState = t;
}, unstable_isNewReconciler: !1 }, gw = {
  readContext: nt,
  useCallback: _p,
  useContext: nt,
  useEffect: $u,
  useImperativeHandle: xp,
  useInsertionEffect: yp,
  useLayoutEffect: vp,
  useMemo: kp,
  useReducer: Es,
  useRef: mp,
  useState: function() {
    return Es(Po);
  },
  useDebugValue: Lu,
  useDeferredValue: function(e) {
    var t = rt();
    return Sp(t, ke.memoizedState, e);
  },
  useTransition: function() {
    var e = Es(Po)[0], t = rt().memoizedState;
    return [e, t];
  },
  useMutableSource: up,
  useSyncExternalStore: cp,
  useId: Ep,
  unstable_isNewReconciler: !1
}, mw = { readContext: nt, useCallback: _p, useContext: nt, useEffect: $u, useImperativeHandle: xp, useInsertionEffect: yp, useLayoutEffect: vp, useMemo: kp, useReducer: Cs, useRef: mp, useState: function() {
  return Cs(Po);
}, useDebugValue: Lu, useDeferredValue: function(e) {
  var t = rt();
  return ke === null ? t.memoizedState = e : Sp(t, ke.memoizedState, e);
}, useTransition: function() {
  var e = Cs(Po)[0], t = rt().memoizedState;
  return [e, t];
}, useMutableSource: up, useSyncExternalStore: cp, useId: Ep, unstable_isNewReconciler: !1 };
function lt(e, t) {
  if (e && e.defaultProps) {
    t = me({}, t), e = e.defaultProps;
    for (var n in e) t[n] === void 0 && (t[n] = e[n]);
    return t;
  }
  return t;
}
function _a(e, t, n, r) {
  t = e.memoizedState, n = n(r, t), n = n == null ? t : me({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
}
var Tl = { isMounted: function(e) {
  return (e = e._reactInternals) ? Qn(e) === e : !1;
}, enqueueSetState: function(e, t, n) {
  e = e._reactInternals;
  var r = Ae(), o = fn(e), i = Ht(r, o);
  i.payload = t, n != null && (i.callback = n), t = un(e, i, o), t !== null && (pt(t, e, o, r), bi(t, e, o));
}, enqueueReplaceState: function(e, t, n) {
  e = e._reactInternals;
  var r = Ae(), o = fn(e), i = Ht(r, o);
  i.tag = 1, i.payload = t, n != null && (i.callback = n), t = un(e, i, o), t !== null && (pt(t, e, o, r), bi(t, e, o));
}, enqueueForceUpdate: function(e, t) {
  e = e._reactInternals;
  var n = Ae(), r = fn(e), o = Ht(n, r);
  o.tag = 2, t != null && (o.callback = t), t = un(e, o, r), t !== null && (pt(t, e, r, n), bi(t, e, r));
} };
function pf(e, t, n, r, o, i, l) {
  return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, i, l) : t.prototype && t.prototype.isPureReactComponent ? !ko(n, r) || !ko(o, i) : !0;
}
function zp(e, t, n) {
  var r = !1, o = gn, i = t.contextType;
  return typeof i == "object" && i !== null ? i = nt(i) : (o = Fe(t) ? Dn : $e.current, r = t.contextTypes, i = (r = r != null) ? _r(e, o) : gn), t = new t(n, i), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = Tl, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = o, e.__reactInternalMemoizedMaskedChildContext = i), t;
}
function gf(e, t, n, r) {
  e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && Tl.enqueueReplaceState(t, t.state, null);
}
function ka(e, t, n, r) {
  var o = e.stateNode;
  o.props = n, o.state = e.memoizedState, o.refs = {}, Nu(e);
  var i = t.contextType;
  typeof i == "object" && i !== null ? o.context = nt(i) : (i = Fe(t) ? Dn : $e.current, o.context = _r(e, i)), o.state = e.memoizedState, i = t.getDerivedStateFromProps, typeof i == "function" && (_a(e, t, i, n), o.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof o.getSnapshotBeforeUpdate == "function" || typeof o.UNSAFE_componentWillMount != "function" && typeof o.componentWillMount != "function" || (t = o.state, typeof o.componentWillMount == "function" && o.componentWillMount(), typeof o.UNSAFE_componentWillMount == "function" && o.UNSAFE_componentWillMount(), t !== o.state && Tl.enqueueReplaceState(o, o.state, null), rl(e, n, o, r), o.state = e.memoizedState), typeof o.componentDidMount == "function" && (e.flags |= 4194308);
}
function Cr(e, t) {
  try {
    var n = "", r = t;
    do
      n += Wy(r), r = r.return;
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
function Sa(e, t) {
  try {
    console.error(t.value);
  } catch (n) {
    setTimeout(function() {
      throw n;
    });
  }
}
var yw = typeof WeakMap == "function" ? WeakMap : Map;
function Pp(e, t, n) {
  n = Ht(-1, n), n.tag = 3, n.payload = { element: null };
  var r = t.value;
  return n.callback = function() {
    al || (al = !0, $a = r), Sa(e, t);
  }, n;
}
function bp(e, t, n) {
  n = Ht(-1, n), n.tag = 3;
  var r = e.type.getDerivedStateFromError;
  if (typeof r == "function") {
    var o = t.value;
    n.payload = function() {
      return r(o);
    }, n.callback = function() {
      Sa(e, t);
    };
  }
  var i = e.stateNode;
  return i !== null && typeof i.componentDidCatch == "function" && (n.callback = function() {
    Sa(e, t), typeof r != "function" && (cn === null ? cn = /* @__PURE__ */ new Set([this]) : cn.add(this));
    var l = t.stack;
    this.componentDidCatch(t.value, { componentStack: l !== null ? l : "" });
  }), n;
}
function mf(e, t, n) {
  var r = e.pingCache;
  if (r === null) {
    r = e.pingCache = new yw();
    var o = /* @__PURE__ */ new Set();
    r.set(t, o);
  } else o = r.get(t), o === void 0 && (o = /* @__PURE__ */ new Set(), r.set(t, o));
  o.has(n) || (o.add(n), e = Iw.bind(null, e, t, n), t.then(e, e));
}
function yf(e) {
  do {
    var t;
    if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
    e = e.return;
  } while (e !== null);
  return null;
}
function vf(e, t, n, r, o) {
  return e.mode & 1 ? (e.flags |= 65536, e.lanes = o, e) : (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = Ht(-1, 1), t.tag = 2, un(n, t, 1))), n.lanes |= 1), e);
}
var vw = Yt.ReactCurrentOwner, je = !1;
function Le(e, t, n, r) {
  t.child = e === null ? ip(t, null, n, r) : Sr(t, e.child, n, r);
}
function wf(e, t, n, r, o) {
  n = n.render;
  var i = t.ref;
  return pr(t, o), r = Iu(e, t, n, r, i, o), n = Tu(), e !== null && !je ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Wt(e, t, o)) : (he && n && wu(t), t.flags |= 1, Le(e, t, r, o), t.child);
}
function xf(e, t, n, r, o) {
  if (e === null) {
    var i = n.type;
    return typeof i == "function" && !Vu(i) && i.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = i, Ip(e, t, i, r, o)) : (e = Di(n.type, null, r, t, t.mode, o), e.ref = t.ref, e.return = t, t.child = e);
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
  return Ea(e, t, n, r, o);
}
function Tp(e, t, n) {
  var r = t.pendingProps, o = r.children, i = e !== null ? e.memoizedState : null;
  if (r.mode === "hidden") if (!(t.mode & 1)) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, ue(ar, Be), Be |= n;
  else {
    if (!(n & 1073741824)) return e = i !== null ? i.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, ue(ar, Be), Be |= e, null;
    t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = i !== null ? i.baseLanes : n, ue(ar, Be), Be |= r;
  }
  else i !== null ? (r = i.baseLanes | n, t.memoizedState = null) : r = n, ue(ar, Be), Be |= r;
  return Le(e, t, o, n), t.child;
}
function $p(e, t) {
  var n = t.ref;
  (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
}
function Ea(e, t, n, r, o) {
  var i = Fe(n) ? Dn : $e.current;
  return i = _r(t, i), pr(t, o), n = Iu(e, t, n, r, i, o), r = Tu(), e !== null && !je ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~o, Wt(e, t, o)) : (he && r && wu(t), t.flags |= 1, Le(e, t, n, o), t.child);
}
function _f(e, t, n, r, o) {
  if (Fe(n)) {
    var i = !0;
    qi(t);
  } else i = !1;
  if (pr(t, o), t.stateNode === null) $i(e, t), zp(t, n, r), ka(t, n, r, o), r = !0;
  else if (e === null) {
    var l = t.stateNode, s = t.memoizedProps;
    l.props = s;
    var a = l.context, u = n.contextType;
    typeof u == "object" && u !== null ? u = nt(u) : (u = Fe(n) ? Dn : $e.current, u = _r(t, u));
    var f = n.getDerivedStateFromProps, d = typeof f == "function" || typeof l.getSnapshotBeforeUpdate == "function";
    d || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (s !== r || a !== u) && gf(t, l, r, u), Zt = !1;
    var c = t.memoizedState;
    l.state = c, rl(t, r, l, o), a = t.memoizedState, s !== r || c !== a || He.current || Zt ? (typeof f == "function" && (_a(t, n, f, r), a = t.memoizedState), (s = Zt || pf(t, n, s, r, c, a, u)) ? (d || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount()), typeof l.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = a), l.props = r, l.state = a, l.context = u, r = s) : (typeof l.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
  } else {
    l = t.stateNode, sp(e, t), s = t.memoizedProps, u = t.type === t.elementType ? s : lt(t.type, s), l.props = u, d = t.pendingProps, c = l.context, a = n.contextType, typeof a == "object" && a !== null ? a = nt(a) : (a = Fe(n) ? Dn : $e.current, a = _r(t, a));
    var g = n.getDerivedStateFromProps;
    (f = typeof g == "function" || typeof l.getSnapshotBeforeUpdate == "function") || typeof l.UNSAFE_componentWillReceiveProps != "function" && typeof l.componentWillReceiveProps != "function" || (s !== d || c !== a) && gf(t, l, r, a), Zt = !1, c = t.memoizedState, l.state = c, rl(t, r, l, o);
    var y = t.memoizedState;
    s !== d || c !== y || He.current || Zt ? (typeof g == "function" && (_a(t, n, g, r), y = t.memoizedState), (u = Zt || pf(t, n, u, r, c, y, a) || !1) ? (f || typeof l.UNSAFE_componentWillUpdate != "function" && typeof l.componentWillUpdate != "function" || (typeof l.componentWillUpdate == "function" && l.componentWillUpdate(r, y, a), typeof l.UNSAFE_componentWillUpdate == "function" && l.UNSAFE_componentWillUpdate(r, y, a)), typeof l.componentDidUpdate == "function" && (t.flags |= 4), typeof l.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof l.componentDidUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = y), l.props = r, l.state = y, l.context = a, r = u) : (typeof l.componentDidUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 4), typeof l.getSnapshotBeforeUpdate != "function" || s === e.memoizedProps && c === e.memoizedState || (t.flags |= 1024), r = !1);
  }
  return Ca(e, t, n, r, i, o);
}
function Ca(e, t, n, r, o, i) {
  $p(e, t);
  var l = (t.flags & 128) !== 0;
  if (!r && !l) return o && lf(t, n, !1), Wt(e, t, i);
  r = t.stateNode, vw.current = t;
  var s = l && typeof n.getDerivedStateFromError != "function" ? null : r.render();
  return t.flags |= 1, e !== null && l ? (t.child = Sr(t, e.child, null, i), t.child = Sr(t, null, s, i)) : Le(e, t, s, i), t.memoizedState = r.state, o && lf(t, n, !0), t.child;
}
function Lp(e) {
  var t = e.stateNode;
  t.pendingContext ? of(e, t.pendingContext, t.pendingContext !== t.context) : t.context && of(e, t.context, !1), Mu(e, t.containerInfo);
}
function kf(e, t, n, r, o) {
  return kr(), _u(o), t.flags |= 256, Le(e, t, n, r), t.child;
}
var Na = { dehydrated: null, treeContext: null, retryLane: 0 };
function Ma(e) {
  return { baseLanes: e, cachePool: null, transitions: null };
}
function Ap(e, t, n) {
  var r = t.pendingProps, o = pe.current, i = !1, l = (t.flags & 128) !== 0, s;
  if ((s = l) || (s = e !== null && e.memoizedState === null ? !1 : (o & 2) !== 0), s ? (i = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (o |= 1), ue(pe, o & 1), e === null)
    return wa(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? (t.mode & 1 ? e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824 : t.lanes = 1, null) : (l = r.children, e = r.fallback, i ? (r = t.mode, i = t.child, l = { mode: "hidden", children: l }, !(r & 1) && i !== null ? (i.childLanes = 0, i.pendingProps = l) : i = Al(l, r, 0, null), e = Tn(e, r, n, null), i.return = t, e.return = t, i.sibling = e, t.child = i, t.child.memoizedState = Ma(n), t.memoizedState = Na, e) : Au(t, l));
  if (o = e.memoizedState, o !== null && (s = o.dehydrated, s !== null)) return ww(e, t, l, r, s, o, n);
  if (i) {
    i = r.fallback, l = t.mode, o = e.child, s = o.sibling;
    var a = { mode: "hidden", children: r.children };
    return !(l & 1) && t.child !== o ? (r = t.child, r.childLanes = 0, r.pendingProps = a, t.deletions = null) : (r = dn(o, a), r.subtreeFlags = o.subtreeFlags & 14680064), s !== null ? i = dn(s, i) : (i = Tn(i, l, n, null), i.flags |= 2), i.return = t, r.return = t, r.sibling = i, t.child = r, r = i, i = t.child, l = e.child.memoizedState, l = l === null ? Ma(n) : { baseLanes: l.baseLanes | n, cachePool: null, transitions: l.transitions }, i.memoizedState = l, i.childLanes = e.childLanes & ~n, t.memoizedState = Na, r;
  }
  return i = e.child, e = i.sibling, r = dn(i, { mode: "visible", children: r.children }), !(t.mode & 1) && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
}
function Au(e, t) {
  return t = Al({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
}
function di(e, t, n, r) {
  return r !== null && _u(r), Sr(t, e.child, null, n), e = Au(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
}
function ww(e, t, n, r, o, i, l) {
  if (n)
    return t.flags & 256 ? (t.flags &= -257, r = Ns(Error(V(422))), di(e, t, l, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (i = r.fallback, o = t.mode, r = Al({ mode: "visible", children: r.children }, o, 0, null), i = Tn(i, o, l, null), i.flags |= 2, r.return = t, i.return = t, r.sibling = i, t.child = r, t.mode & 1 && Sr(t, e.child, null, l), t.child.memoizedState = Ma(l), t.memoizedState = Na, i);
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
    return Fu(), r = Ns(Error(V(421))), di(e, t, l, r);
  }
  return o.data === "$?" ? (t.flags |= 128, t.child = e.child, t = Tw.bind(null, e), o._reactRetry = t, null) : (e = i.treeContext, Ue = an(o.nextSibling), Ye = t, he = !0, ut = null, e !== null && (qe[Je++] = Dt, qe[Je++] = Rt, qe[Je++] = Rn, Dt = e.id, Rt = e.overflow, Rn = t), t = Au(t, r.children), t.flags |= 4096, t);
}
function Sf(e, t, n) {
  e.lanes |= t;
  var r = e.alternate;
  r !== null && (r.lanes |= t), xa(e.return, t, n);
}
function Ms(e, t, n, r, o) {
  var i = e.memoizedState;
  i === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: o } : (i.isBackwards = t, i.rendering = null, i.renderingStartTime = 0, i.last = r, i.tail = n, i.tailMode = o);
}
function Dp(e, t, n) {
  var r = t.pendingProps, o = r.revealOrder, i = r.tail;
  if (Le(e, t, r.children, n), r = pe.current, r & 2) r = r & 1 | 2, t.flags |= 128;
  else {
    if (e !== null && e.flags & 128) e: for (e = t.child; e !== null; ) {
      if (e.tag === 13) e.memoizedState !== null && Sf(e, n, t);
      else if (e.tag === 19) Sf(e, n, t);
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
  if (ue(pe, r), !(t.mode & 1)) t.memoizedState = null;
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
function xw(e, t, n) {
  switch (t.tag) {
    case 3:
      Lp(t), kr();
      break;
    case 5:
      ap(t);
      break;
    case 1:
      Fe(t.type) && qi(t);
      break;
    case 4:
      Mu(t, t.stateNode.containerInfo);
      break;
    case 10:
      var r = t.type._context, o = t.memoizedProps.value;
      ue(tl, r._currentValue), r._currentValue = o;
      break;
    case 13:
      if (r = t.memoizedState, r !== null)
        return r.dehydrated !== null ? (ue(pe, pe.current & 1), t.flags |= 128, null) : n & t.child.childLanes ? Ap(e, t, n) : (ue(pe, pe.current & 1), e = Wt(e, t, n), e !== null ? e.sibling : null);
      ue(pe, pe.current & 1);
      break;
    case 19:
      if (r = (n & t.childLanes) !== 0, e.flags & 128) {
        if (r) return Dp(e, t, n);
        t.flags |= 128;
      }
      if (o = t.memoizedState, o !== null && (o.rendering = null, o.tail = null, o.lastEffect = null), ue(pe, pe.current), r) break;
      return null;
    case 22:
    case 23:
      return t.lanes = 0, Tp(e, t, n);
  }
  return Wt(e, t, n);
}
var Rp, za, Op, jp;
Rp = function(e, t) {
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
za = function() {
};
Op = function(e, t, n, r) {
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
    ta(n, r);
    var l;
    n = null;
    for (u in o) if (!r.hasOwnProperty(u) && o.hasOwnProperty(u) && o[u] != null) if (u === "style") {
      var s = o[u];
      for (l in s) s.hasOwnProperty(l) && (n || (n = {}), n[l] = "");
    } else u !== "dangerouslySetInnerHTML" && u !== "children" && u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && u !== "autoFocus" && (go.hasOwnProperty(u) ? i || (i = []) : (i = i || []).push(u, null));
    for (u in r) {
      var a = r[u];
      if (s = o != null ? o[u] : void 0, r.hasOwnProperty(u) && a !== s && (a != null || s != null)) if (u === "style") if (s) {
        for (l in s) !s.hasOwnProperty(l) || a && a.hasOwnProperty(l) || (n || (n = {}), n[l] = "");
        for (l in a) a.hasOwnProperty(l) && s[l] !== a[l] && (n || (n = {}), n[l] = a[l]);
      } else n || (i || (i = []), i.push(
        u,
        n
      )), n = a;
      else u === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, s = s ? s.__html : void 0, a != null && s !== a && (i = i || []).push(u, a)) : u === "children" ? typeof a != "string" && typeof a != "number" || (i = i || []).push(u, "" + a) : u !== "suppressContentEditableWarning" && u !== "suppressHydrationWarning" && (go.hasOwnProperty(u) ? (a != null && u === "onScroll" && ce("scroll", e), i || s === a || (i = [])) : (i = i || []).push(u, a));
    }
    n && (i = i || []).push("style", n);
    var u = i;
    (t.updateQueue = u) && (t.flags |= 4);
  }
};
jp = function(e, t, n, r) {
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
function Ie(e) {
  var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
  if (t) for (var o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags & 14680064, r |= o.flags & 14680064, o.return = e, o = o.sibling;
  else for (o = e.child; o !== null; ) n |= o.lanes | o.childLanes, r |= o.subtreeFlags, r |= o.flags, o.return = e, o = o.sibling;
  return e.subtreeFlags |= r, e.childLanes = n, t;
}
function _w(e, t, n) {
  var r = t.pendingProps;
  switch (xu(t), t.tag) {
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
      return Ie(t), null;
    case 1:
      return Fe(t.type) && Zi(), Ie(t), null;
    case 3:
      return r = t.stateNode, Er(), fe(He), fe($e), Pu(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (ci(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && !(t.flags & 256) || (t.flags |= 1024, ut !== null && (Da(ut), ut = null))), za(e, t), Ie(t), null;
    case 5:
      zu(t);
      var o = Pn(Mo.current);
      if (n = t.type, e !== null && t.stateNode != null) Op(e, t, n, r, o), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
      else {
        if (!r) {
          if (t.stateNode === null) throw Error(V(166));
          return Ie(t), null;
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
              $c(r, i), ce("invalid", r);
          }
          ta(n, i), o = null;
          for (var l in i) if (i.hasOwnProperty(l)) {
            var s = i[l];
            l === "children" ? typeof s == "string" ? r.textContent !== s && (i.suppressHydrationWarning !== !0 && ui(r.textContent, s, e), o = ["children", s]) : typeof s == "number" && r.textContent !== "" + s && (i.suppressHydrationWarning !== !0 && ui(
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
              ti(r), Lc(r);
              break;
            case "select":
            case "option":
              break;
            default:
              typeof i.onClick == "function" && (r.onclick = Ki);
          }
          r = o, t.updateQueue = r, r !== null && (t.flags |= 4);
        } else {
          l = o.nodeType === 9 ? o : o.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = hh(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = l.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = l.createElement(n, { is: r.is }) : (e = l.createElement(n), n === "select" && (l = e, r.multiple ? l.multiple = !0 : r.size && (l.size = r.size))) : e = l.createElementNS(e, n), e[Et] = t, e[Co] = r, Rp(e, t, !1, !1), t.stateNode = e;
          e: {
            switch (l = na(n, r), n) {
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
                $c(e, r), o = Js(e, r), ce("invalid", e);
                break;
              default:
                o = r;
            }
            ta(n, o), s = o;
            for (i in s) if (s.hasOwnProperty(i)) {
              var a = s[i];
              i === "style" ? mh(e, a) : i === "dangerouslySetInnerHTML" ? (a = a ? a.__html : void 0, a != null && ph(e, a)) : i === "children" ? typeof a == "string" ? (n !== "textarea" || a !== "") && mo(e, a) : typeof a == "number" && mo(e, "" + a) : i !== "suppressContentEditableWarning" && i !== "suppressHydrationWarning" && i !== "autoFocus" && (go.hasOwnProperty(i) ? a != null && i === "onScroll" && ce("scroll", e) : a != null && iu(e, i, a, l));
            }
            switch (n) {
              case "input":
                ti(e), Tc(e, r, !1);
                break;
              case "textarea":
                ti(e), Lc(e);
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
      return Ie(t), null;
    case 6:
      if (e && t.stateNode != null) jp(e, t, e.memoizedProps, r);
      else {
        if (typeof r != "string" && t.stateNode === null) throw Error(V(166));
        if (n = Pn(Mo.current), Pn(Nt.current), ci(t)) {
          if (r = t.stateNode, n = t.memoizedProps, r[Et] = t, (i = r.nodeValue !== n) && (e = Ye, e !== null)) switch (e.tag) {
            case 3:
              ui(r.nodeValue, n, (e.mode & 1) !== 0);
              break;
            case 5:
              e.memoizedProps.suppressHydrationWarning !== !0 && ui(r.nodeValue, n, (e.mode & 1) !== 0);
          }
          i && (t.flags |= 4);
        } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[Et] = t, t.stateNode = r;
      }
      return Ie(t), null;
    case 13:
      if (fe(pe), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
        if (he && Ue !== null && t.mode & 1 && !(t.flags & 128)) rp(), kr(), t.flags |= 98560, i = !1;
        else if (i = ci(t), r !== null && r.dehydrated !== null) {
          if (e === null) {
            if (!i) throw Error(V(318));
            if (i = t.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(V(317));
            i[Et] = t;
          } else kr(), !(t.flags & 128) && (t.memoizedState = null), t.flags |= 4;
          Ie(t), i = !1;
        } else ut !== null && (Da(ut), ut = null), i = !0;
        if (!i) return t.flags & 65536 ? t : null;
      }
      return t.flags & 128 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, t.mode & 1 && (e === null || pe.current & 1 ? Se === 0 && (Se = 3) : Fu())), t.updateQueue !== null && (t.flags |= 4), Ie(t), null);
    case 4:
      return Er(), za(e, t), e === null && So(t.stateNode.containerInfo), Ie(t), null;
    case 10:
      return Eu(t.type._context), Ie(t), null;
    case 17:
      return Fe(t.type) && Zi(), Ie(t), null;
    case 19:
      if (fe(pe), i = t.memoizedState, i === null) return Ie(t), null;
      if (r = (t.flags & 128) !== 0, l = i.rendering, l === null) if (r) Xr(i, !1);
      else {
        if (Se !== 0 || e !== null && e.flags & 128) for (e = t.child; e !== null; ) {
          if (l = ol(e), l !== null) {
            for (t.flags |= 128, Xr(i, !1), r = l.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) i = n, e = r, i.flags &= 14680066, l = i.alternate, l === null ? (i.childLanes = 0, i.lanes = e, i.child = null, i.subtreeFlags = 0, i.memoizedProps = null, i.memoizedState = null, i.updateQueue = null, i.dependencies = null, i.stateNode = null) : (i.childLanes = l.childLanes, i.lanes = l.lanes, i.child = l.child, i.subtreeFlags = 0, i.deletions = null, i.memoizedProps = l.memoizedProps, i.memoizedState = l.memoizedState, i.updateQueue = l.updateQueue, i.type = l.type, e = l.dependencies, i.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
            return ue(pe, pe.current & 1 | 2), t.child;
          }
          e = e.sibling;
        }
        i.tail !== null && we() > Nr && (t.flags |= 128, r = !0, Xr(i, !1), t.lanes = 4194304);
      }
      else {
        if (!r) if (e = ol(l), e !== null) {
          if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), Xr(i, !0), i.tail === null && i.tailMode === "hidden" && !l.alternate && !he) return Ie(t), null;
        } else 2 * we() - i.renderingStartTime > Nr && n !== 1073741824 && (t.flags |= 128, r = !0, Xr(i, !1), t.lanes = 4194304);
        i.isBackwards ? (l.sibling = t.child, t.child = l) : (n = i.last, n !== null ? n.sibling = l : t.child = l, i.last = l);
      }
      return i.tail !== null ? (t = i.tail, i.rendering = t, i.tail = t.sibling, i.renderingStartTime = we(), t.sibling = null, n = pe.current, ue(pe, r ? n & 1 | 2 : n & 1), t) : (Ie(t), null);
    case 22:
    case 23:
      return Hu(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && t.mode & 1 ? Be & 1073741824 && (Ie(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : Ie(t), null;
    case 24:
      return null;
    case 25:
      return null;
  }
  throw Error(V(156, t.tag));
}
function kw(e, t) {
  switch (xu(t), t.tag) {
    case 1:
      return Fe(t.type) && Zi(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
    case 3:
      return Er(), fe(He), fe($e), Pu(), e = t.flags, e & 65536 && !(e & 128) ? (t.flags = e & -65537 | 128, t) : null;
    case 5:
      return zu(t), null;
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
      return Eu(t.type._context), null;
    case 22:
    case 23:
      return Hu(), null;
    case 24:
      return null;
    default:
      return null;
  }
}
var hi = !1, Te = !1, Sw = typeof WeakSet == "function" ? WeakSet : Set, U = null;
function sr(e, t) {
  var n = e.ref;
  if (n !== null) if (typeof n == "function") try {
    n(null);
  } catch (r) {
    ve(e, t, r);
  }
  else n.current = null;
}
function Pa(e, t, n) {
  try {
    n();
  } catch (r) {
    ve(e, t, r);
  }
}
var Ef = !1;
function Ew(e, t) {
  if (da = Xi, e = Wh(), vu(e)) {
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
        var l = 0, s = -1, a = -1, u = 0, f = 0, d = e, c = null;
        t: for (; ; ) {
          for (var g; d !== n || o !== 0 && d.nodeType !== 3 || (s = l + o), d !== i || r !== 0 && d.nodeType !== 3 || (a = l + r), d.nodeType === 3 && (l += d.nodeValue.length), (g = d.firstChild) !== null; )
            c = d, d = g;
          for (; ; ) {
            if (d === e) break t;
            if (c === n && ++u === o && (s = l), c === i && ++f === r && (a = l), (g = d.nextSibling) !== null) break;
            d = c, c = d.parentNode;
          }
          d = g;
        }
        n = s === -1 || a === -1 ? null : { start: s, end: a };
      } else n = null;
    }
    n = n || { start: 0, end: 0 };
  } else n = null;
  for (ha = { focusedElem: e, selectionRange: n }, Xi = !1, U = t; U !== null; ) if (t = U, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, U = e;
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
            var w = y.memoizedProps, _ = y.memoizedState, h = t.stateNode, m = h.getSnapshotBeforeUpdate(t.elementType === t.type ? w : lt(t.type, w), _);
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
  return y = Ef, Ef = !1, y;
}
function uo(e, t, n) {
  var r = t.updateQueue;
  if (r = r !== null ? r.lastEffect : null, r !== null) {
    var o = r = r.next;
    do {
      if ((o.tag & e) === e) {
        var i = o.destroy;
        o.destroy = void 0, i !== void 0 && Pa(t, n, i);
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
function ba(e) {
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
function Hp(e) {
  var t = e.alternate;
  t !== null && (e.alternate = null, Hp(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[Et], delete t[Co], delete t[ma], delete t[lw], delete t[sw])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
}
function Fp(e) {
  return e.tag === 5 || e.tag === 3 || e.tag === 4;
}
function Cf(e) {
  e: for (; ; ) {
    for (; e.sibling === null; ) {
      if (e.return === null || Fp(e.return)) return null;
      e = e.return;
    }
    for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
      if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
      e.child.return = e, e = e.child;
    }
    if (!(e.flags & 2)) return e.stateNode;
  }
}
function Ia(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Ki));
  else if (r !== 4 && (e = e.child, e !== null)) for (Ia(e, t, n), e = e.sibling; e !== null; ) Ia(e, t, n), e = e.sibling;
}
function Ta(e, t, n) {
  var r = e.tag;
  if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
  else if (r !== 4 && (e = e.child, e !== null)) for (Ta(e, t, n), e = e.sibling; e !== null; ) Ta(e, t, n), e = e.sibling;
}
var Me = null, st = !1;
function Xt(e, t, n) {
  for (n = n.child; n !== null; ) Vp(e, t, n), n = n.sibling;
}
function Vp(e, t, n) {
  if (Ct && typeof Ct.onCommitFiberUnmount == "function") try {
    Ct.onCommitFiberUnmount(Cl, n);
  } catch {
  }
  switch (n.tag) {
    case 5:
      Te || sr(n, t);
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
      if (!Te && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
        o = r = r.next;
        do {
          var i = o, l = i.destroy;
          i = i.tag, l !== void 0 && (i & 2 || i & 4) && Pa(n, t, l), o = o.next;
        } while (o !== r);
      }
      Xt(e, t, n);
      break;
    case 1:
      if (!Te && (sr(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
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
      n.mode & 1 ? (Te = (r = Te) || n.memoizedState !== null, Xt(e, t, n), Te = r) : Xt(e, t, n);
      break;
    default:
      Xt(e, t, n);
  }
}
function Nf(e) {
  var t = e.updateQueue;
  if (t !== null) {
    e.updateQueue = null;
    var n = e.stateNode;
    n === null && (n = e.stateNode = new Sw()), t.forEach(function(r) {
      var o = $w.bind(null, e, r);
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
      Vp(i, l, o), Me = null, st = !1;
      var a = o.alternate;
      a !== null && (a.return = null), o.return = null;
    } catch (u) {
      ve(o, t, u);
    }
  }
  if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Bp(t, e), t = t.sibling;
}
function Bp(e, t) {
  var n = e.alternate, r = e.flags;
  switch (e.tag) {
    case 0:
    case 11:
    case 14:
    case 15:
      if (it(t, e), _t(e), r & 4) {
        try {
          uo(3, e, e.return), $l(3, e);
        } catch (w) {
          ve(e, e.return, w);
        }
        try {
          uo(5, e, e.return);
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
        var i = e.memoizedProps, l = n !== null ? n.memoizedProps : i, s = e.type, a = e.updateQueue;
        if (e.updateQueue = null, a !== null) try {
          s === "input" && i.type === "radio" && i.name != null && fh(o, i), na(s, l);
          var u = na(s, i);
          for (l = 0; l < a.length; l += 2) {
            var f = a[l], d = a[l + 1];
            f === "style" ? mh(o, d) : f === "dangerouslySetInnerHTML" ? ph(o, d) : f === "children" ? mo(o, d) : iu(o, f, d, u);
          }
          switch (s) {
            case "input":
              Zs(o, i);
              break;
            case "textarea":
              dh(o, i);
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
      it(t, e), _t(e), o = e.child, o.flags & 8192 && (i = o.memoizedState !== null, o.stateNode.isHidden = i, !i || o.alternate !== null && o.alternate.memoizedState !== null || (Ou = we())), r & 4 && Nf(e);
      break;
    case 22:
      if (f = n !== null && n.memoizedState !== null, e.mode & 1 ? (Te = (u = Te) || f, it(t, e), Te = u) : it(t, e), _t(e), r & 8192) {
        if (u = e.memoizedState !== null, (e.stateNode.isHidden = u) && !f && e.mode & 1) for (U = e, f = e.child; f !== null; ) {
          for (d = U = f; U !== null; ) {
            switch (c = U, g = c.child, c.tag) {
              case 0:
              case 11:
              case 14:
              case 15:
                uo(4, c, c.return);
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
                  zf(d);
                  continue;
                }
            }
            g !== null ? (g.return = c, U = g) : zf(d);
          }
          f = f.sibling;
        }
        e: for (f = null, d = e; ; ) {
          if (d.tag === 5) {
            if (f === null) {
              f = d;
              try {
                o = d.stateNode, u ? (i = o.style, typeof i.setProperty == "function" ? i.setProperty("display", "none", "important") : i.display = "none") : (s = d.stateNode, a = d.memoizedProps.style, l = a != null && a.hasOwnProperty("display") ? a.display : null, s.style.display = gh("display", l));
              } catch (w) {
                ve(e, e.return, w);
              }
            }
          } else if (d.tag === 6) {
            if (f === null) try {
              d.stateNode.nodeValue = u ? "" : d.memoizedProps;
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
      it(t, e), _t(e), r & 4 && Nf(e);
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
          if (Fp(n)) {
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
          var i = Cf(e);
          Ta(e, i, o);
          break;
        case 3:
        case 4:
          var l = r.stateNode.containerInfo, s = Cf(e);
          Ia(e, s, l);
          break;
        default:
          throw Error(V(161));
      }
    } catch (a) {
      ve(e, e.return, a);
    }
    e.flags &= -3;
  }
  t & 4096 && (e.flags &= -4097);
}
function Cw(e, t, n) {
  U = e, Wp(e);
}
function Wp(e, t, n) {
  for (var r = (e.mode & 1) !== 0; U !== null; ) {
    var o = U, i = o.child;
    if (o.tag === 22 && r) {
      var l = o.memoizedState !== null || hi;
      if (!l) {
        var s = o.alternate, a = s !== null && s.memoizedState !== null || Te;
        s = hi;
        var u = Te;
        if (hi = l, (Te = a) && !u) for (U = o; U !== null; ) l = U, a = l.child, l.tag === 22 && l.memoizedState !== null ? Pf(o) : a !== null ? (a.return = l, U = a) : Pf(o);
        for (; i !== null; ) U = i, Wp(i), i = i.sibling;
        U = o, hi = s, Te = u;
      }
      Mf(e);
    } else o.subtreeFlags & 8772 && i !== null ? (i.return = o, U = i) : Mf(e);
  }
}
function Mf(e) {
  for (; U !== null; ) {
    var t = U;
    if (t.flags & 8772) {
      var n = t.alternate;
      try {
        if (t.flags & 8772) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            Te || $l(5, t);
            break;
          case 1:
            var r = t.stateNode;
            if (t.flags & 4 && !Te) if (n === null) r.componentDidMount();
            else {
              var o = t.elementType === t.type ? n.memoizedProps : lt(t.type, n.memoizedProps);
              r.componentDidUpdate(o, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
            }
            var i = t.updateQueue;
            i !== null && ff(t, i, r);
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
              ff(t, l, n);
            }
            break;
          case 5:
            var s = t.stateNode;
            if (n === null && t.flags & 4) {
              n = s;
              var a = t.memoizedProps;
              switch (t.type) {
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
            if (t.memoizedState === null) {
              var u = t.alternate;
              if (u !== null) {
                var f = u.memoizedState;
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
        Te || t.flags & 512 && ba(t);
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
function zf(e) {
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
function Pf(e) {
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
          } catch (a) {
            ve(t, n, a);
          }
          break;
        case 1:
          var r = t.stateNode;
          if (typeof r.componentDidMount == "function") {
            var o = t.return;
            try {
              r.componentDidMount();
            } catch (a) {
              ve(t, o, a);
            }
          }
          var i = t.return;
          try {
            ba(t);
          } catch (a) {
            ve(t, i, a);
          }
          break;
        case 5:
          var l = t.return;
          try {
            ba(t);
          } catch (a) {
            ve(t, l, a);
          }
      }
    } catch (a) {
      ve(t, t.return, a);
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
var Nw = Math.ceil, sl = Yt.ReactCurrentDispatcher, Du = Yt.ReactCurrentOwner, tt = Yt.ReactCurrentBatchConfig, ie = 0, Ne = null, xe = null, ze = 0, Be = 0, ar = vn(0), Se = 0, Io = null, jn = 0, Ll = 0, Ru = 0, co = null, Oe = null, Ou = 0, Nr = 1 / 0, Lt = null, al = !1, $a = null, cn = null, pi = !1, rn = null, ul = 0, fo = 0, La = null, Li = -1, Ai = 0;
function Ae() {
  return ie & 6 ? we() : Li !== -1 ? Li : Li = we();
}
function fn(e) {
  return e.mode & 1 ? ie & 2 && ze !== 0 ? ze & -ze : uw.transition !== null ? (Ai === 0 && (Ai = zh()), Ai) : (e = se, e !== 0 || (e = window.event, e = e === void 0 ? 16 : Ah(e.type)), e) : 1;
}
function pt(e, t, n, r) {
  if (50 < fo) throw fo = 0, La = null, Error(V(185));
  Vo(e, n, r), (!(ie & 2) || e !== Ne) && (e === Ne && (!(ie & 2) && (Ll |= n), Se === 4 && en(e, ze)), Ve(e, r), n === 1 && ie === 0 && !(t.mode & 1) && (Nr = we() + 500, bl && wn()));
}
function Ve(e, t) {
  var n = e.callbackNode;
  uv(e, t);
  var r = Yi(e, e === Ne ? ze : 0);
  if (r === 0) n !== null && Rc(n), e.callbackNode = null, e.callbackPriority = 0;
  else if (t = r & -r, e.callbackPriority !== t) {
    if (n != null && Rc(n), t === 1) e.tag === 0 ? aw(bf.bind(null, e)) : ep(bf.bind(null, e)), ow(function() {
      !(ie & 6) && wn();
    }), n = null;
    else {
      switch (Ph(r)) {
        case 1:
          n = cu;
          break;
        case 4:
          n = Nh;
          break;
        case 16:
          n = Ui;
          break;
        case 536870912:
          n = Mh;
          break;
        default:
          n = Ui;
      }
      n = qp(n, Up.bind(null, e));
    }
    e.callbackPriority = t, e.callbackNode = n;
  }
}
function Up(e, t) {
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
    var i = Xp();
    (Ne !== e || ze !== t) && (Lt = null, Nr = we() + 500, In(e, t));
    do
      try {
        Pw();
        break;
      } catch (s) {
        Yp(e, s);
      }
    while (!0);
    Su(), sl.current = i, ie = o, xe !== null ? t = 0 : (Ne = null, ze = 0, t = Se);
  }
  if (t !== 0) {
    if (t === 2 && (o = sa(e), o !== 0 && (r = o, t = Aa(e, o))), t === 1) throw n = Io, In(e, 0), en(e, r), Ve(e, we()), n;
    if (t === 6) en(e, r);
    else {
      if (o = e.current.alternate, !(r & 30) && !Mw(o) && (t = cl(e, r), t === 2 && (i = sa(e), i !== 0 && (r = i, t = Aa(e, i))), t === 1)) throw n = Io, In(e, 0), en(e, r), Ve(e, we()), n;
      switch (e.finishedWork = o, e.finishedLanes = r, t) {
        case 0:
        case 1:
          throw Error(V(345));
        case 2:
          Cn(e, Oe, Lt);
          break;
        case 3:
          if (en(e, r), (r & 130023424) === r && (t = Ou + 500 - we(), 10 < t)) {
            if (Yi(e, 0) !== 0) break;
            if (o = e.suspendedLanes, (o & r) !== r) {
              Ae(), e.pingedLanes |= e.suspendedLanes & o;
              break;
            }
            e.timeoutHandle = ga(Cn.bind(null, e, Oe, Lt), t);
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
          if (r = o, r = we() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * Nw(r / 1960)) - r, 10 < r) {
            e.timeoutHandle = ga(Cn.bind(null, e, Oe, Lt), r);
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
  return Ve(e, we()), e.callbackNode === n ? Up.bind(null, e) : null;
}
function Aa(e, t) {
  var n = co;
  return e.current.memoizedState.isDehydrated && (In(e, t).flags |= 256), e = cl(e, t), e !== 2 && (t = Oe, Oe = n, t !== null && Da(t)), e;
}
function Da(e) {
  Oe === null ? Oe = e : Oe.push.apply(Oe, e);
}
function Mw(e) {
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
  for (t &= ~Ru, t &= ~Ll, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
    var n = 31 - ht(t), r = 1 << n;
    e[n] = -1, t &= ~r;
  }
}
function bf(e) {
  if (ie & 6) throw Error(V(327));
  gr();
  var t = Yi(e, 0);
  if (!(t & 1)) return Ve(e, we()), null;
  var n = cl(e, t);
  if (e.tag !== 0 && n === 2) {
    var r = sa(e);
    r !== 0 && (t = r, n = Aa(e, r));
  }
  if (n === 1) throw n = Io, In(e, 0), en(e, t), Ve(e, we()), n;
  if (n === 6) throw Error(V(345));
  return e.finishedWork = e.current.alternate, e.finishedLanes = t, Cn(e, Oe, Lt), Ve(e, we()), null;
}
function ju(e, t) {
  var n = ie;
  ie |= 1;
  try {
    return e(t);
  } finally {
    ie = n, ie === 0 && (Nr = we() + 500, bl && wn());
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
function Hu() {
  Be = ar.current, fe(ar);
}
function In(e, t) {
  e.finishedWork = null, e.finishedLanes = 0;
  var n = e.timeoutHandle;
  if (n !== -1 && (e.timeoutHandle = -1, rw(n)), xe !== null) for (n = xe.return; n !== null; ) {
    var r = n;
    switch (xu(r), r.tag) {
      case 1:
        r = r.type.childContextTypes, r != null && Zi();
        break;
      case 3:
        Er(), fe(He), fe($e), Pu();
        break;
      case 5:
        zu(r);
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
        Eu(r.type._context);
        break;
      case 22:
      case 23:
        Hu();
    }
    n = n.return;
  }
  if (Ne = e, xe = e = dn(e.current, null), ze = Be = t, Se = 0, Io = null, Ru = Ll = jn = 0, Oe = co = null, zn !== null) {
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
function Yp(e, t) {
  do {
    var n = xe;
    try {
      if (Su(), Ii.current = ll, il) {
        for (var r = ge.memoizedState; r !== null; ) {
          var o = r.queue;
          o !== null && (o.pending = null), r = r.next;
        }
        il = !1;
      }
      if (On = 0, Ee = ke = ge = null, ao = !1, zo = 0, Du.current = null, n === null || n.return === null) {
        Se = 1, Io = t, xe = null;
        break;
      }
      e: {
        var i = e, l = n.return, s = n, a = t;
        if (t = ze, s.flags |= 32768, a !== null && typeof a == "object" && typeof a.then == "function") {
          var u = a, f = s, d = f.tag;
          if (!(f.mode & 1) && (d === 0 || d === 11 || d === 15)) {
            var c = f.alternate;
            c ? (f.updateQueue = c.updateQueue, f.memoizedState = c.memoizedState, f.lanes = c.lanes) : (f.updateQueue = null, f.memoizedState = null);
          }
          var g = yf(l);
          if (g !== null) {
            g.flags &= -257, vf(g, l, s, i, t), g.mode & 1 && mf(i, u, t), t = g, a = u;
            var y = t.updateQueue;
            if (y === null) {
              var w = /* @__PURE__ */ new Set();
              w.add(a), t.updateQueue = w;
            } else y.add(a);
            break e;
          } else {
            if (!(t & 1)) {
              mf(i, u, t), Fu();
              break e;
            }
            a = Error(V(426));
          }
        } else if (he && s.mode & 1) {
          var _ = yf(l);
          if (_ !== null) {
            !(_.flags & 65536) && (_.flags |= 256), vf(_, l, s, i, t), _u(Cr(a, s));
            break e;
          }
        }
        i = a = Cr(a, s), Se !== 4 && (Se = 2), co === null ? co = [i] : co.push(i), i = l;
        do {
          switch (i.tag) {
            case 3:
              i.flags |= 65536, t &= -t, i.lanes |= t;
              var h = Pp(i, a, t);
              cf(i, h);
              break e;
            case 1:
              s = a;
              var m = i.type, p = i.stateNode;
              if (!(i.flags & 128) && (typeof m.getDerivedStateFromError == "function" || p !== null && typeof p.componentDidCatch == "function" && (cn === null || !cn.has(p)))) {
                i.flags |= 65536, t &= -t, i.lanes |= t;
                var v = bp(i, s, t);
                cf(i, v);
                break e;
              }
          }
          i = i.return;
        } while (i !== null);
      }
      Gp(n);
    } catch (C) {
      t = C, xe === n && n !== null && (xe = n = n.return);
      continue;
    }
    break;
  } while (!0);
}
function Xp() {
  var e = sl.current;
  return sl.current = ll, e === null ? ll : e;
}
function Fu() {
  (Se === 0 || Se === 3 || Se === 2) && (Se = 4), Ne === null || !(jn & 268435455) && !(Ll & 268435455) || en(Ne, ze);
}
function cl(e, t) {
  var n = ie;
  ie |= 2;
  var r = Xp();
  (Ne !== e || ze !== t) && (Lt = null, In(e, t));
  do
    try {
      zw();
      break;
    } catch (o) {
      Yp(e, o);
    }
  while (!0);
  if (Su(), ie = n, sl.current = r, xe !== null) throw Error(V(261));
  return Ne = null, ze = 0, Se;
}
function zw() {
  for (; xe !== null; ) Qp(xe);
}
function Pw() {
  for (; xe !== null && !ev(); ) Qp(xe);
}
function Qp(e) {
  var t = Zp(e.alternate, e, Be);
  e.memoizedProps = e.pendingProps, t === null ? Gp(e) : xe = t, Du.current = null;
}
function Gp(e) {
  var t = e;
  do {
    var n = t.alternate;
    if (e = t.return, t.flags & 32768) {
      if (n = kw(n, t), n !== null) {
        n.flags &= 32767, xe = n;
        return;
      }
      if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
      else {
        Se = 6, xe = null;
        return;
      }
    } else if (n = _w(n, t, Be), n !== null) {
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
    tt.transition = null, se = 1, bw(e, t, n, r);
  } finally {
    tt.transition = o, se = r;
  }
  return null;
}
function bw(e, t, n, r) {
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
  if (cv(e, i), e === Ne && (xe = Ne = null, ze = 0), !(n.subtreeFlags & 2064) && !(n.flags & 2064) || pi || (pi = !0, qp(Ui, function() {
    return gr(), null;
  })), i = (n.flags & 15990) !== 0, n.subtreeFlags & 15990 || i) {
    i = tt.transition, tt.transition = null;
    var l = se;
    se = 1;
    var s = ie;
    ie |= 4, Du.current = null, Ew(e, n), Bp(n, e), Kv(ha), Xi = !!da, ha = da = null, e.current = n, Cw(n), tv(), ie = s, se = l, tt.transition = i;
  } else e.current = n;
  if (pi && (pi = !1, rn = e, ul = o), i = e.pendingLanes, i === 0 && (cn = null), ov(n.stateNode), Ve(e, we()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) o = t[n], r(o.value, { componentStack: o.stack, digest: o.digest });
  if (al) throw al = !1, e = $a, $a = null, e;
  return ul & 1 && e.tag !== 0 && gr(), i = e.pendingLanes, i & 1 ? e === La ? fo++ : (fo = 0, La = e) : fo = 0, wn(), null;
}
function gr() {
  if (rn !== null) {
    var e = Ph(ul), t = tt.transition, n = se;
    try {
      if (tt.transition = null, se = 16 > e ? 16 : e, rn === null) var r = !1;
      else {
        if (e = rn, rn = null, ul = 0, ie & 6) throw Error(V(331));
        var o = ie;
        for (ie |= 4, U = e.current; U !== null; ) {
          var i = U, l = i.child;
          if (U.flags & 16) {
            var s = i.deletions;
            if (s !== null) {
              for (var a = 0; a < s.length; a++) {
                var u = s[a];
                for (U = u; U !== null; ) {
                  var f = U;
                  switch (f.tag) {
                    case 0:
                    case 11:
                    case 15:
                      uo(8, f, i);
                  }
                  var d = f.child;
                  if (d !== null) d.return = f, U = d;
                  else for (; U !== null; ) {
                    f = U;
                    var c = f.sibling, g = f.return;
                    if (Hp(f), f === u) {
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
                    var _ = w.sibling;
                    w.sibling = null, w = _;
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
                uo(9, i, i.return);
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
            } catch (C) {
              ve(s, s.return, C);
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
  t = Cr(n, t), t = Pp(e, t, 1), e = un(e, t, 1), t = Ae(), e !== null && (Vo(e, 1, t), Ve(e, t));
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
        e = Cr(n, e), e = bp(t, e, 1), t = un(t, e, 1), e = Ae(), t !== null && (Vo(t, 1, e), Ve(t, e));
        break;
      }
    }
    t = t.return;
  }
}
function Iw(e, t, n) {
  var r = e.pingCache;
  r !== null && r.delete(t), t = Ae(), e.pingedLanes |= e.suspendedLanes & n, Ne === e && (ze & n) === n && (Se === 4 || Se === 3 && (ze & 130023424) === ze && 500 > we() - Ou ? In(e, 0) : Ru |= n), Ve(e, t);
}
function Kp(e, t) {
  t === 0 && (e.mode & 1 ? (t = oi, oi <<= 1, !(oi & 130023424) && (oi = 4194304)) : t = 1);
  var n = Ae();
  e = Bt(e, t), e !== null && (Vo(e, t, n), Ve(e, n));
}
function Tw(e) {
  var t = e.memoizedState, n = 0;
  t !== null && (n = t.retryLane), Kp(e, n);
}
function $w(e, t) {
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
  r !== null && r.delete(t), Kp(e, n);
}
var Zp;
Zp = function(e, t, n) {
  if (e !== null) if (e.memoizedProps !== t.pendingProps || He.current) je = !0;
  else {
    if (!(e.lanes & n) && !(t.flags & 128)) return je = !1, xw(e, t, n);
    je = !!(e.flags & 131072);
  }
  else je = !1, he && t.flags & 1048576 && tp(t, el, t.index);
  switch (t.lanes = 0, t.tag) {
    case 2:
      var r = t.type;
      $i(e, t), e = t.pendingProps;
      var o = _r(t, $e.current);
      pr(t, n), o = Iu(null, t, r, e, o, n);
      var i = Tu();
      return t.flags |= 1, typeof o == "object" && o !== null && typeof o.render == "function" && o.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, Fe(r) ? (i = !0, qi(t)) : i = !1, t.memoizedState = o.state !== null && o.state !== void 0 ? o.state : null, Nu(t), o.updater = Tl, t.stateNode = o, o._reactInternals = t, ka(t, r, e, n), t = Ca(null, t, r, !0, i, n)) : (t.tag = 0, he && i && wu(t), Le(null, t, o, n), t = t.child), t;
    case 16:
      r = t.elementType;
      e: {
        switch ($i(e, t), e = t.pendingProps, o = r._init, r = o(r._payload), t.type = r, o = t.tag = Aw(r), e = lt(r, e), o) {
          case 0:
            t = Ea(null, t, r, e, n);
            break e;
          case 1:
            t = _f(null, t, r, e, n);
            break e;
          case 11:
            t = wf(null, t, r, e, n);
            break e;
          case 14:
            t = xf(null, t, r, lt(r.type, e), n);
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
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), Ea(e, t, r, o, n);
    case 1:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), _f(e, t, r, o, n);
    case 3:
      e: {
        if (Lp(t), e === null) throw Error(V(387));
        r = t.pendingProps, i = t.memoizedState, o = i.element, sp(e, t), rl(t, r, null, n);
        var l = t.memoizedState;
        if (r = l.element, i.isDehydrated) if (i = { element: r, isDehydrated: !1, cache: l.cache, pendingSuspenseBoundaries: l.pendingSuspenseBoundaries, transitions: l.transitions }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
          o = Cr(Error(V(423)), t), t = kf(e, t, r, n, o);
          break e;
        } else if (r !== o) {
          o = Cr(Error(V(424)), t), t = kf(e, t, r, n, o);
          break e;
        } else for (Ue = an(t.stateNode.containerInfo.firstChild), Ye = t, he = !0, ut = null, n = ip(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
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
      return ap(t), e === null && wa(t), r = t.type, o = t.pendingProps, i = e !== null ? e.memoizedProps : null, l = o.children, pa(r, o) ? l = null : i !== null && pa(r, i) && (t.flags |= 32), $p(e, t), Le(e, t, l, n), t.child;
    case 6:
      return e === null && wa(t), null;
    case 13:
      return Ap(e, t, n);
    case 4:
      return Mu(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = Sr(t, null, r, n) : Le(e, t, r, n), t.child;
    case 11:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), wf(e, t, r, o, n);
    case 7:
      return Le(e, t, t.pendingProps, n), t.child;
    case 8:
      return Le(e, t, t.pendingProps.children, n), t.child;
    case 12:
      return Le(e, t, t.pendingProps.children, n), t.child;
    case 10:
      e: {
        if (r = t.type._context, o = t.pendingProps, i = t.memoizedProps, l = o.value, ue(tl, r._currentValue), r._currentValue = l, i !== null) if (gt(i.value, l)) {
          if (i.children === o.children && !He.current) {
            t = Wt(e, t, n);
            break e;
          }
        } else for (i = t.child, i !== null && (i.return = t); i !== null; ) {
          var s = i.dependencies;
          if (s !== null) {
            l = i.child;
            for (var a = s.firstContext; a !== null; ) {
              if (a.context === r) {
                if (i.tag === 1) {
                  a = Ht(-1, n & -n), a.tag = 2;
                  var u = i.updateQueue;
                  if (u !== null) {
                    u = u.shared;
                    var f = u.pending;
                    f === null ? a.next = a : (a.next = f.next, f.next = a), u.pending = a;
                  }
                }
                i.lanes |= n, a = i.alternate, a !== null && (a.lanes |= n), xa(
                  i.return,
                  n,
                  t
                ), s.lanes |= n;
                break;
              }
              a = a.next;
            }
          } else if (i.tag === 10) l = i.type === t.type ? null : i.child;
          else if (i.tag === 18) {
            if (l = i.return, l === null) throw Error(V(341));
            l.lanes |= n, s = l.alternate, s !== null && (s.lanes |= n), xa(l, n, t), l = i.sibling;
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
      return r = t.type, o = lt(r, t.pendingProps), o = lt(r.type, o), xf(e, t, r, o, n);
    case 15:
      return Ip(e, t, t.type, t.pendingProps, n);
    case 17:
      return r = t.type, o = t.pendingProps, o = t.elementType === r ? o : lt(r, o), $i(e, t), t.tag = 1, Fe(r) ? (e = !0, qi(t)) : e = !1, pr(t, n), zp(t, r, o), ka(t, r, o, n), Ca(null, t, r, !0, e, n);
    case 19:
      return Dp(e, t, n);
    case 22:
      return Tp(e, t, n);
  }
  throw Error(V(156, t.tag));
};
function qp(e, t) {
  return Ch(e, t);
}
function Lw(e, t, n, r) {
  this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
}
function et(e, t, n, r) {
  return new Lw(e, t, n, r);
}
function Vu(e) {
  return e = e.prototype, !(!e || !e.isReactComponent);
}
function Aw(e) {
  if (typeof e == "function") return Vu(e) ? 1 : 0;
  if (e != null) {
    if (e = e.$$typeof, e === su) return 11;
    if (e === au) return 14;
  }
  return 2;
}
function dn(e, t) {
  var n = e.alternate;
  return n === null ? (n = et(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
}
function Di(e, t, n, r, o, i) {
  var l = 2;
  if (r = e, typeof e == "function") Vu(e) && (l = 1);
  else if (typeof e == "string") l = 5;
  else e: switch (e) {
    case qn:
      return Tn(n.children, o, i, t);
    case lu:
      l = 8, o |= 8;
      break;
    case Ys:
      return e = et(12, n, t, o | 2), e.elementType = Ys, e.lanes = i, e;
    case Xs:
      return e = et(13, n, t, o), e.elementType = Xs, e.lanes = i, e;
    case Qs:
      return e = et(19, n, t, o), e.elementType = Qs, e.lanes = i, e;
    case ah:
      return Al(n, o, i, t);
    default:
      if (typeof e == "object" && e !== null) switch (e.$$typeof) {
        case lh:
          l = 10;
          break e;
        case sh:
          l = 9;
          break e;
        case su:
          l = 11;
          break e;
        case au:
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
function Tn(e, t, n, r) {
  return e = et(7, e, r, t), e.lanes = n, e;
}
function Al(e, t, n, r) {
  return e = et(22, e, r, t), e.elementType = ah, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
}
function zs(e, t, n) {
  return e = et(6, e, null, t), e.lanes = n, e;
}
function Ps(e, t, n) {
  return t = et(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
}
function Dw(e, t, n, r, o) {
  this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = us(0), this.expirationTimes = us(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = us(0), this.identifierPrefix = r, this.onRecoverableError = o, this.mutableSourceEagerHydrationData = null;
}
function Bu(e, t, n, r, o, i, l, s, a) {
  return e = new Dw(e, t, n, s, a), t === 1 ? (t = 1, i === !0 && (t |= 8)) : t = 0, i = et(3, null, null, t), e.current = i, i.stateNode = e, i.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Nu(i), e;
}
function Rw(e, t, n) {
  var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
  return { $$typeof: Zn, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
}
function Jp(e) {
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
    if (Fe(n)) return Jh(e, n, t);
  }
  return t;
}
function eg(e, t, n, r, o, i, l, s, a) {
  return e = Bu(n, r, !0, e, o, i, l, s, a), e.context = Jp(null), n = e.current, r = Ae(), o = fn(n), i = Ht(r, o), i.callback = t ?? null, un(n, i, o), e.current.lanes = o, Vo(e, o, r), Ve(e, r), e;
}
function Dl(e, t, n, r) {
  var o = t.current, i = Ae(), l = fn(o);
  return n = Jp(n), t.context === null ? t.context = n : t.pendingContext = n, t = Ht(i, l), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = un(o, t, l), e !== null && (pt(e, o, l, i), bi(e, o, l)), l;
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
function Wu(e, t) {
  Tf(e, t), (e = e.alternate) && Tf(e, t);
}
function Ow() {
  return null;
}
var tg = typeof reportError == "function" ? reportError : function(e) {
  console.error(e);
};
function Uu(e) {
  this._internalRoot = e;
}
Rl.prototype.render = Uu.prototype.render = function(e) {
  var t = this._internalRoot;
  if (t === null) throw Error(V(409));
  Dl(e, t, null, null);
};
Rl.prototype.unmount = Uu.prototype.unmount = function() {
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
    Jt.splice(n, 0, e), n === 0 && Lh(e);
  }
};
function Yu(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
}
function Ol(e) {
  return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
}
function $f() {
}
function jw(e, t, n, r, o) {
  if (o) {
    if (typeof r == "function") {
      var i = r;
      r = function() {
        var u = fl(l);
        i.call(u);
      };
    }
    var l = eg(t, r, e, 0, null, !1, !1, "", $f);
    return e._reactRootContainer = l, e[Vt] = l.current, So(e.nodeType === 8 ? e.parentNode : e), Hn(), l;
  }
  for (; o = e.lastChild; ) e.removeChild(o);
  if (typeof r == "function") {
    var s = r;
    r = function() {
      var u = fl(a);
      s.call(u);
    };
  }
  var a = Bu(e, 0, !1, null, null, !1, !1, "", $f);
  return e._reactRootContainer = a, e[Vt] = a.current, So(e.nodeType === 8 ? e.parentNode : e), Hn(function() {
    Dl(t, a, n, r);
  }), a;
}
function jl(e, t, n, r, o) {
  var i = n._reactRootContainer;
  if (i) {
    var l = i;
    if (typeof o == "function") {
      var s = o;
      o = function() {
        var a = fl(l);
        s.call(a);
      };
    }
    Dl(t, l, e, o);
  } else l = jw(n, t, e, o, r);
  return fl(l);
}
bh = function(e) {
  switch (e.tag) {
    case 3:
      var t = e.stateNode;
      if (t.current.memoizedState.isDehydrated) {
        var n = Jr(t.pendingLanes);
        n !== 0 && (fu(t, n | 1), Ve(t, we()), !(ie & 6) && (Nr = we() + 500, wn()));
      }
      break;
    case 13:
      Hn(function() {
        var r = Bt(e, 1);
        if (r !== null) {
          var o = Ae();
          pt(r, e, 1, o);
        }
      }), Wu(e, 1);
  }
};
du = function(e) {
  if (e.tag === 13) {
    var t = Bt(e, 134217728);
    if (t !== null) {
      var n = Ae();
      pt(t, e, 134217728, n);
    }
    Wu(e, 134217728);
  }
};
Ih = function(e) {
  if (e.tag === 13) {
    var t = fn(e), n = Bt(e, t);
    if (n !== null) {
      var r = Ae();
      pt(n, e, t, r);
    }
    Wu(e, t);
  }
};
Th = function() {
  return se;
};
$h = function(e, t) {
  var n = se;
  try {
    return se = e, t();
  } finally {
    se = n;
  }
};
oa = function(e, t, n) {
  switch (t) {
    case "input":
      if (Zs(e, n), t = n.name, n.type === "radio" && t != null) {
        for (n = e; n.parentNode; ) n = n.parentNode;
        for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
          var r = n[t];
          if (r !== e && r.form === e.form) {
            var o = Pl(r);
            if (!o) throw Error(V(90));
            ch(r), Zs(r, o);
          }
        }
      }
      break;
    case "textarea":
      dh(e, n);
      break;
    case "select":
      t = n.value, t != null && cr(e, !!n.multiple, t, !1);
  }
};
wh = ju;
xh = Hn;
var Hw = { usingClientEntryPoint: !1, Events: [Wo, nr, Pl, yh, vh, ju] }, Qr = { findFiberByHostInstance: Mn, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, Fw = { bundleType: Qr.bundleType, version: Qr.version, rendererPackageName: Qr.rendererPackageName, rendererConfig: Qr.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: Yt.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
  return e = Sh(e), e === null ? null : e.stateNode;
}, findFiberByHostInstance: Qr.findFiberByHostInstance || Ow, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
  var gi = __REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!gi.isDisabled && gi.supportsFiber) try {
    Cl = gi.inject(Fw), Ct = gi;
  } catch {
  }
}
Ge.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = Hw;
Ge.createPortal = function(e, t) {
  var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
  if (!Yu(t)) throw Error(V(200));
  return Rw(e, t, null, n);
};
Ge.createRoot = function(e, t) {
  if (!Yu(e)) throw Error(V(299));
  var n = !1, r = "", o = tg;
  return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (o = t.onRecoverableError)), t = Bu(e, 1, !1, null, null, n, !1, r, o), e[Vt] = t.current, So(e.nodeType === 8 ? e.parentNode : e), new Uu(t);
};
Ge.findDOMNode = function(e) {
  if (e == null) return null;
  if (e.nodeType === 1) return e;
  var t = e._reactInternals;
  if (t === void 0)
    throw typeof e.render == "function" ? Error(V(188)) : (e = Object.keys(e).join(","), Error(V(268, e)));
  return e = Sh(t), e = e === null ? null : e.stateNode, e;
};
Ge.flushSync = function(e) {
  return Hn(e);
};
Ge.hydrate = function(e, t, n) {
  if (!Ol(t)) throw Error(V(200));
  return jl(null, e, t, !0, n);
};
Ge.hydrateRoot = function(e, t, n) {
  if (!Yu(e)) throw Error(V(405));
  var r = n != null && n.hydratedSources || null, o = !1, i = "", l = tg;
  if (n != null && (n.unstable_strictMode === !0 && (o = !0), n.identifierPrefix !== void 0 && (i = n.identifierPrefix), n.onRecoverableError !== void 0 && (l = n.onRecoverableError)), t = eg(t, null, e, 1, n ?? null, o, !1, i, l), e[Vt] = t.current, So(e), r) for (e = 0; e < r.length; e++) n = r[e], o = n._getVersion, o = o(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, o] : t.mutableSourceEagerHydrationData.push(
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
Ge.unstable_batchedUpdates = ju;
Ge.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
  if (!Ol(n)) throw Error(V(200));
  if (e == null || e._reactInternals === void 0) throw Error(V(38));
  return jl(e, t, n, !1, r);
};
Ge.version = "18.3.1-next-f1338f8080-20240426";
function ng() {
  if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
    try {
      __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(ng);
    } catch (e) {
      console.error(e);
    }
}
ng(), nh.exports = Ge;
var Vw = nh.exports, Xu, Lf = Vw;
Xu = Lf.createRoot, Lf.hydrateRoot;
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
var Bw = { value: () => {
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
function Ww(e, t) {
  return e.trim().split(/^|\s+/).map(function(n) {
    var r = "", o = n.indexOf(".");
    if (o >= 0 && (r = n.slice(o + 1), n = n.slice(0, o)), n && !t.hasOwnProperty(n)) throw new Error("unknown type: " + n);
    return { type: n, name: r };
  });
}
Ri.prototype = Hl.prototype = {
  constructor: Ri,
  on: function(e, t) {
    var n = this._, r = Ww(e + "", n), o, i = -1, l = r.length;
    if (arguments.length < 2) {
      for (; ++i < l; ) if ((o = (e = r[i]).type) && (o = Uw(n[o], e.name))) return o;
      return;
    }
    if (t != null && typeof t != "function") throw new Error("invalid callback: " + t);
    for (; ++i < l; )
      if (o = (e = r[i]).type) n[o] = Af(n[o], e.name, t);
      else if (t == null) for (o in n) n[o] = Af(n[o], e.name, null);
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
function Uw(e, t) {
  for (var n = 0, r = e.length, o; n < r; ++n)
    if ((o = e[n]).name === t)
      return o.value;
}
function Af(e, t, n) {
  for (var r = 0, o = e.length; r < o; ++r)
    if (e[r].name === t) {
      e[r] = Bw, e = e.slice(0, r).concat(e.slice(r + 1));
      break;
    }
  return n != null && e.push({ name: t, value: n }), e;
}
var Ra = "http://www.w3.org/1999/xhtml", Df = {
  svg: "http://www.w3.org/2000/svg",
  xhtml: Ra,
  xlink: "http://www.w3.org/1999/xlink",
  xml: "http://www.w3.org/XML/1998/namespace",
  xmlns: "http://www.w3.org/2000/xmlns/"
};
function Fl(e) {
  var t = e += "", n = t.indexOf(":");
  return n >= 0 && (t = e.slice(0, n)) !== "xmlns" && (e = e.slice(n + 1)), Df.hasOwnProperty(t) ? { space: Df[t], local: e } : e;
}
function Yw(e) {
  return function() {
    var t = this.ownerDocument, n = this.namespaceURI;
    return n === Ra && t.documentElement.namespaceURI === Ra ? t.createElement(e) : t.createElementNS(n, e);
  };
}
function Xw(e) {
  return function() {
    return this.ownerDocument.createElementNS(e.space, e.local);
  };
}
function rg(e) {
  var t = Fl(e);
  return (t.local ? Xw : Yw)(t);
}
function Qw() {
}
function Qu(e) {
  return e == null ? Qw : function() {
    return this.querySelector(e);
  };
}
function Gw(e) {
  typeof e != "function" && (e = Qu(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = new Array(l), a, u, f = 0; f < l; ++f)
      (a = i[f]) && (u = e.call(a, a.__data__, f, i)) && ("__data__" in a && (u.__data__ = a.__data__), s[f] = u);
  return new Qe(r, this._parents);
}
function Kw(e) {
  return e == null ? [] : Array.isArray(e) ? e : Array.from(e);
}
function Zw() {
  return [];
}
function og(e) {
  return e == null ? Zw : function() {
    return this.querySelectorAll(e);
  };
}
function qw(e) {
  return function() {
    return Kw(e.apply(this, arguments));
  };
}
function Jw(e) {
  typeof e == "function" ? e = qw(e) : e = og(e);
  for (var t = this._groups, n = t.length, r = [], o = [], i = 0; i < n; ++i)
    for (var l = t[i], s = l.length, a, u = 0; u < s; ++u)
      (a = l[u]) && (r.push(e.call(a, a.__data__, u, l)), o.push(a));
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
var ex = Array.prototype.find;
function tx(e) {
  return function() {
    return ex.call(this.children, e);
  };
}
function nx() {
  return this.firstElementChild;
}
function rx(e) {
  return this.select(e == null ? nx : tx(typeof e == "function" ? e : lg(e)));
}
var ox = Array.prototype.filter;
function ix() {
  return Array.from(this.children);
}
function lx(e) {
  return function() {
    return ox.call(this.children, e);
  };
}
function sx(e) {
  return this.selectAll(e == null ? ix : lx(typeof e == "function" ? e : lg(e)));
}
function ax(e) {
  typeof e != "function" && (e = ig(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = [], a, u = 0; u < l; ++u)
      (a = i[u]) && e.call(a, a.__data__, u, i) && s.push(a);
  return new Qe(r, this._parents);
}
function sg(e) {
  return new Array(e.length);
}
function ux() {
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
function cx(e) {
  return function() {
    return e;
  };
}
function fx(e, t, n, r, o, i) {
  for (var l = 0, s, a = t.length, u = i.length; l < u; ++l)
    (s = t[l]) ? (s.__data__ = i[l], r[l] = s) : n[l] = new dl(e, i[l]);
  for (; l < a; ++l)
    (s = t[l]) && (o[l] = s);
}
function dx(e, t, n, r, o, i, l) {
  var s, a, u = /* @__PURE__ */ new Map(), f = t.length, d = i.length, c = new Array(f), g;
  for (s = 0; s < f; ++s)
    (a = t[s]) && (c[s] = g = l.call(a, a.__data__, s, t) + "", u.has(g) ? o[s] = a : u.set(g, a));
  for (s = 0; s < d; ++s)
    g = l.call(e, i[s], s, i) + "", (a = u.get(g)) ? (r[s] = a, a.__data__ = i[s], u.delete(g)) : n[s] = new dl(e, i[s]);
  for (s = 0; s < f; ++s)
    (a = t[s]) && u.get(c[s]) === a && (o[s] = a);
}
function hx(e) {
  return e.__data__;
}
function px(e, t) {
  if (!arguments.length) return Array.from(this, hx);
  var n = t ? dx : fx, r = this._parents, o = this._groups;
  typeof e != "function" && (e = cx(e));
  for (var i = o.length, l = new Array(i), s = new Array(i), a = new Array(i), u = 0; u < i; ++u) {
    var f = r[u], d = o[u], c = d.length, g = gx(e.call(f, f && f.__data__, u, r)), y = g.length, w = s[u] = new Array(y), _ = l[u] = new Array(y), h = a[u] = new Array(c);
    n(f, d, w, _, h, g, t);
    for (var m = 0, p = 0, v, C; m < y; ++m)
      if (v = w[m]) {
        for (m >= p && (p = m + 1); !(C = _[p]) && ++p < y; ) ;
        v._next = C || null;
      }
  }
  return l = new Qe(l, r), l._enter = s, l._exit = a, l;
}
function gx(e) {
  return typeof e == "object" && "length" in e ? e : Array.from(e);
}
function mx() {
  return new Qe(this._exit || this._groups.map(sg), this._parents);
}
function yx(e, t, n) {
  var r = this.enter(), o = this, i = this.exit();
  return typeof e == "function" ? (r = e(r), r && (r = r.selection())) : r = r.append(e + ""), t != null && (o = t(o), o && (o = o.selection())), n == null ? i.remove() : n(i), r && o ? r.merge(o).order() : o;
}
function vx(e) {
  for (var t = e.selection ? e.selection() : e, n = this._groups, r = t._groups, o = n.length, i = r.length, l = Math.min(o, i), s = new Array(o), a = 0; a < l; ++a)
    for (var u = n[a], f = r[a], d = u.length, c = s[a] = new Array(d), g, y = 0; y < d; ++y)
      (g = u[y] || f[y]) && (c[y] = g);
  for (; a < o; ++a)
    s[a] = n[a];
  return new Qe(s, this._parents);
}
function wx() {
  for (var e = this._groups, t = -1, n = e.length; ++t < n; )
    for (var r = e[t], o = r.length - 1, i = r[o], l; --o >= 0; )
      (l = r[o]) && (i && l.compareDocumentPosition(i) ^ 4 && i.parentNode.insertBefore(l, i), i = l);
  return this;
}
function xx(e) {
  e || (e = _x);
  function t(d, c) {
    return d && c ? e(d.__data__, c.__data__) : !d - !c;
  }
  for (var n = this._groups, r = n.length, o = new Array(r), i = 0; i < r; ++i) {
    for (var l = n[i], s = l.length, a = o[i] = new Array(s), u, f = 0; f < s; ++f)
      (u = l[f]) && (a[f] = u);
    a.sort(t);
  }
  return new Qe(o, this._parents).order();
}
function _x(e, t) {
  return e < t ? -1 : e > t ? 1 : e >= t ? 0 : NaN;
}
function kx() {
  var e = arguments[0];
  return arguments[0] = this, e.apply(null, arguments), this;
}
function Sx() {
  return Array.from(this);
}
function Ex() {
  for (var e = this._groups, t = 0, n = e.length; t < n; ++t)
    for (var r = e[t], o = 0, i = r.length; o < i; ++o) {
      var l = r[o];
      if (l) return l;
    }
  return null;
}
function Cx() {
  let e = 0;
  for (const t of this) ++e;
  return e;
}
function Nx() {
  return !this.node();
}
function Mx(e) {
  for (var t = this._groups, n = 0, r = t.length; n < r; ++n)
    for (var o = t[n], i = 0, l = o.length, s; i < l; ++i)
      (s = o[i]) && e.call(s, s.__data__, i, o);
  return this;
}
function zx(e) {
  return function() {
    this.removeAttribute(e);
  };
}
function Px(e) {
  return function() {
    this.removeAttributeNS(e.space, e.local);
  };
}
function bx(e, t) {
  return function() {
    this.setAttribute(e, t);
  };
}
function Ix(e, t) {
  return function() {
    this.setAttributeNS(e.space, e.local, t);
  };
}
function Tx(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? this.removeAttribute(e) : this.setAttribute(e, n);
  };
}
function $x(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? this.removeAttributeNS(e.space, e.local) : this.setAttributeNS(e.space, e.local, n);
  };
}
function Lx(e, t) {
  var n = Fl(e);
  if (arguments.length < 2) {
    var r = this.node();
    return n.local ? r.getAttributeNS(n.space, n.local) : r.getAttribute(n);
  }
  return this.each((t == null ? n.local ? Px : zx : typeof t == "function" ? n.local ? $x : Tx : n.local ? Ix : bx)(n, t));
}
function ag(e) {
  return e.ownerDocument && e.ownerDocument.defaultView || e.document && e || e.defaultView;
}
function Ax(e) {
  return function() {
    this.style.removeProperty(e);
  };
}
function Dx(e, t, n) {
  return function() {
    this.style.setProperty(e, t, n);
  };
}
function Rx(e, t, n) {
  return function() {
    var r = t.apply(this, arguments);
    r == null ? this.style.removeProperty(e) : this.style.setProperty(e, r, n);
  };
}
function Ox(e, t, n) {
  return arguments.length > 1 ? this.each((t == null ? Ax : typeof t == "function" ? Rx : Dx)(e, t, n ?? "")) : Mr(this.node(), e);
}
function Mr(e, t) {
  return e.style.getPropertyValue(t) || ag(e).getComputedStyle(e, null).getPropertyValue(t);
}
function jx(e) {
  return function() {
    delete this[e];
  };
}
function Hx(e, t) {
  return function() {
    this[e] = t;
  };
}
function Fx(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    n == null ? delete this[e] : this[e] = n;
  };
}
function Vx(e, t) {
  return arguments.length > 1 ? this.each((t == null ? jx : typeof t == "function" ? Fx : Hx)(e, t)) : this.node()[e];
}
function ug(e) {
  return e.trim().split(/^|\s+/);
}
function Gu(e) {
  return e.classList || new cg(e);
}
function cg(e) {
  this._node = e, this._names = ug(e.getAttribute("class") || "");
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
  for (var n = Gu(e), r = -1, o = t.length; ++r < o; ) n.add(t[r]);
}
function dg(e, t) {
  for (var n = Gu(e), r = -1, o = t.length; ++r < o; ) n.remove(t[r]);
}
function Bx(e) {
  return function() {
    fg(this, e);
  };
}
function Wx(e) {
  return function() {
    dg(this, e);
  };
}
function Ux(e, t) {
  return function() {
    (t.apply(this, arguments) ? fg : dg)(this, e);
  };
}
function Yx(e, t) {
  var n = ug(e + "");
  if (arguments.length < 2) {
    for (var r = Gu(this.node()), o = -1, i = n.length; ++o < i; ) if (!r.contains(n[o])) return !1;
    return !0;
  }
  return this.each((typeof t == "function" ? Ux : t ? Bx : Wx)(n, t));
}
function Xx() {
  this.textContent = "";
}
function Qx(e) {
  return function() {
    this.textContent = e;
  };
}
function Gx(e) {
  return function() {
    var t = e.apply(this, arguments);
    this.textContent = t ?? "";
  };
}
function Kx(e) {
  return arguments.length ? this.each(e == null ? Xx : (typeof e == "function" ? Gx : Qx)(e)) : this.node().textContent;
}
function Zx() {
  this.innerHTML = "";
}
function qx(e) {
  return function() {
    this.innerHTML = e;
  };
}
function Jx(e) {
  return function() {
    var t = e.apply(this, arguments);
    this.innerHTML = t ?? "";
  };
}
function e1(e) {
  return arguments.length ? this.each(e == null ? Zx : (typeof e == "function" ? Jx : qx)(e)) : this.node().innerHTML;
}
function t1() {
  this.nextSibling && this.parentNode.appendChild(this);
}
function n1() {
  return this.each(t1);
}
function r1() {
  this.previousSibling && this.parentNode.insertBefore(this, this.parentNode.firstChild);
}
function o1() {
  return this.each(r1);
}
function i1(e) {
  var t = typeof e == "function" ? e : rg(e);
  return this.select(function() {
    return this.appendChild(t.apply(this, arguments));
  });
}
function l1() {
  return null;
}
function s1(e, t) {
  var n = typeof e == "function" ? e : rg(e), r = t == null ? l1 : typeof t == "function" ? t : Qu(t);
  return this.select(function() {
    return this.insertBefore(n.apply(this, arguments), r.apply(this, arguments) || null);
  });
}
function a1() {
  var e = this.parentNode;
  e && e.removeChild(this);
}
function u1() {
  return this.each(a1);
}
function c1() {
  var e = this.cloneNode(!1), t = this.parentNode;
  return t ? t.insertBefore(e, this.nextSibling) : e;
}
function f1() {
  var e = this.cloneNode(!0), t = this.parentNode;
  return t ? t.insertBefore(e, this.nextSibling) : e;
}
function d1(e) {
  return this.select(e ? f1 : c1);
}
function h1(e) {
  return arguments.length ? this.property("__data__", e) : this.node().__data__;
}
function p1(e) {
  return function(t) {
    e.call(this, t, this.__data__);
  };
}
function g1(e) {
  return e.trim().split(/^|\s+/).map(function(t) {
    var n = "", r = t.indexOf(".");
    return r >= 0 && (n = t.slice(r + 1), t = t.slice(0, r)), { type: t, name: n };
  });
}
function m1(e) {
  return function() {
    var t = this.__on;
    if (t) {
      for (var n = 0, r = -1, o = t.length, i; n < o; ++n)
        i = t[n], (!e.type || i.type === e.type) && i.name === e.name ? this.removeEventListener(i.type, i.listener, i.options) : t[++r] = i;
      ++r ? t.length = r : delete this.__on;
    }
  };
}
function y1(e, t, n) {
  return function() {
    var r = this.__on, o, i = p1(t);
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
function v1(e, t, n) {
  var r = g1(e + ""), o, i = r.length, l;
  if (arguments.length < 2) {
    var s = this.node().__on;
    if (s) {
      for (var a = 0, u = s.length, f; a < u; ++a)
        for (o = 0, f = s[a]; o < i; ++o)
          if ((l = r[o]).type === f.type && l.name === f.name)
            return f.value;
    }
    return;
  }
  for (s = t ? y1 : m1, o = 0; o < i; ++o) this.each(s(r[o], t, n));
  return this;
}
function hg(e, t, n) {
  var r = ag(e), o = r.CustomEvent;
  typeof o == "function" ? o = new o(t, n) : (o = r.document.createEvent("Event"), n ? (o.initEvent(t, n.bubbles, n.cancelable), o.detail = n.detail) : o.initEvent(t, !1, !1)), e.dispatchEvent(o);
}
function w1(e, t) {
  return function() {
    return hg(this, e, t);
  };
}
function x1(e, t) {
  return function() {
    return hg(this, e, t.apply(this, arguments));
  };
}
function _1(e, t) {
  return this.each((typeof t == "function" ? x1 : w1)(e, t));
}
function* k1() {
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
function S1() {
  return this;
}
Qe.prototype = Yo.prototype = {
  constructor: Qe,
  select: Gw,
  selectAll: Jw,
  selectChild: rx,
  selectChildren: sx,
  filter: ax,
  data: px,
  enter: ux,
  exit: mx,
  join: yx,
  merge: vx,
  selection: S1,
  order: wx,
  sort: xx,
  call: kx,
  nodes: Sx,
  node: Ex,
  size: Cx,
  empty: Nx,
  each: Mx,
  attr: Lx,
  style: Ox,
  property: Vx,
  classed: Yx,
  text: Kx,
  html: e1,
  raise: n1,
  lower: o1,
  append: i1,
  insert: s1,
  remove: u1,
  clone: d1,
  datum: h1,
  on: v1,
  dispatch: _1,
  [Symbol.iterator]: k1
};
function We(e) {
  return typeof e == "string" ? new Qe([[document.querySelector(e)]], [document.documentElement]) : new Qe([[e]], pg);
}
var E1 = 0;
function Rf() {
  this._ = "@" + (++E1).toString(36);
}
Rf.prototype = {
  constructor: Rf,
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
function C1(e) {
  let t;
  for (; t = e.sourceEvent; ) e = t;
  return e;
}
function at(e, t) {
  if (e = C1(e), t === void 0 && (t = e.currentTarget), t) {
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
const N1 = { passive: !1 }, To = { capture: !0, passive: !1 };
function bs(e) {
  e.stopImmediatePropagation();
}
function mr(e) {
  e.preventDefault(), e.stopImmediatePropagation();
}
function gg(e) {
  var t = e.document.documentElement, n = We(e).on("dragstart.drag", mr, To);
  "onselectstart" in t ? n.on("selectstart.drag", mr, To) : (t.__noselect = t.style.MozUserSelect, t.style.MozUserSelect = "none");
}
function mg(e, t) {
  var n = e.document.documentElement, r = We(e).on("dragstart.drag", null);
  t && (r.on("click.drag", mr, To), setTimeout(function() {
    r.on("click.drag", null);
  }, 0)), "onselectstart" in n ? r.on("selectstart.drag", null) : (n.style.MozUserSelect = n.__noselect, delete n.__noselect);
}
var mi = (e) => () => e;
function Oa(e, {
  sourceEvent: t,
  subject: n,
  target: r,
  identifier: o,
  active: i,
  x: l,
  y: s,
  dx: a,
  dy: u,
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
    dx: { value: a, enumerable: !0, configurable: !0 },
    dy: { value: u, enumerable: !0, configurable: !0 },
    _: { value: f }
  });
}
Oa.prototype.on = function() {
  var e = this._.on.apply(this._, arguments);
  return e === this._ ? this : e;
};
function M1(e) {
  return !e.ctrlKey && !e.button;
}
function z1() {
  return this.parentNode;
}
function P1(e, t) {
  return t ?? { x: e.x, y: e.y };
}
function b1() {
  return navigator.maxTouchPoints || "ontouchstart" in this;
}
function yg() {
  var e = M1, t = z1, n = P1, r = b1, o = {}, i = Hl("start", "drag", "end"), l = 0, s, a, u, f, d = 0;
  function c(v) {
    v.on("mousedown.drag", g).filter(r).on("touchstart.drag", _).on("touchmove.drag", h, N1).on("touchend.drag touchcancel.drag", m).style("touch-action", "none").style("-webkit-tap-highlight-color", "rgba(0,0,0,0)");
  }
  function g(v, C) {
    if (!(f || !e.call(this, v, C))) {
      var x = p(this, t.call(this, v, C), v, C, "mouse");
      x && (We(v.view).on("mousemove.drag", y, To).on("mouseup.drag", w, To), gg(v.view), bs(v), u = !1, s = v.clientX, a = v.clientY, x("start", v));
    }
  }
  function y(v) {
    if (mr(v), !u) {
      var C = v.clientX - s, x = v.clientY - a;
      u = C * C + x * x > d;
    }
    o.mouse("drag", v);
  }
  function w(v) {
    We(v.view).on("mousemove.drag mouseup.drag", null), mg(v.view, u), mr(v), o.mouse("end", v);
  }
  function _(v, C) {
    if (e.call(this, v, C)) {
      var x = v.changedTouches, S = t.call(this, v, C), E = x.length, z, L;
      for (z = 0; z < E; ++z)
        (L = p(this, S, v, C, x[z].identifier, x[z])) && (bs(v), L("start", v, x[z]));
    }
  }
  function h(v) {
    var C = v.changedTouches, x = C.length, S, E;
    for (S = 0; S < x; ++S)
      (E = o[C[S].identifier]) && (mr(v), E("drag", v, C[S]));
  }
  function m(v) {
    var C = v.changedTouches, x = C.length, S, E;
    for (f && clearTimeout(f), f = setTimeout(function() {
      f = null;
    }, 500), S = 0; S < x; ++S)
      (E = o[C[S].identifier]) && (bs(v), E("end", v, C[S]));
  }
  function p(v, C, x, S, E, z) {
    var L = i.copy(), A = at(z || x, C), F, O, k;
    if ((k = n.call(v, new Oa("beforestart", {
      sourceEvent: x,
      target: c,
      identifier: E,
      active: l,
      x: A[0],
      y: A[1],
      dx: 0,
      dy: 0,
      dispatch: L
    }), S)) != null)
      return F = k.x - A[0] || 0, O = k.y - A[1] || 0, function b(I, $, M) {
        var N = A, T;
        switch (I) {
          case "start":
            o[E] = b, T = l++;
            break;
          case "end":
            delete o[E], --l;
          case "drag":
            A = at(M || $, C), T = l;
            break;
        }
        L.call(
          I,
          v,
          new Oa(I, {
            sourceEvent: $,
            subject: k,
            target: c,
            identifier: E,
            active: T,
            x: A[0] + F,
            y: A[1] + O,
            dx: A[0] - N[0],
            dy: A[1] - N[1],
            dispatch: L
          }),
          S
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
var Fn = 0.7, zr = 1 / Fn, yr = "\\s*([+-]?\\d+)\\s*", $o = "\\s*([+-]?(?:\\d*\\.)?\\d+(?:[eE][+-]?\\d+)?)\\s*", Mt = "\\s*([+-]?(?:\\d*\\.)?\\d+(?:[eE][+-]?\\d+)?)%\\s*", I1 = /^#([0-9a-f]{3,8})$/, T1 = new RegExp(`^rgb\\(${yr},${yr},${yr}\\)$`), $1 = new RegExp(`^rgb\\(${Mt},${Mt},${Mt}\\)$`), L1 = new RegExp(`^rgba\\(${yr},${yr},${yr},${$o}\\)$`), A1 = new RegExp(`^rgba\\(${Mt},${Mt},${Mt},${$o}\\)$`), D1 = new RegExp(`^hsl\\(${$o},${Mt},${Mt}\\)$`), R1 = new RegExp(`^hsla\\(${$o},${Mt},${Mt},${$o}\\)$`), Of = {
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
  hex: jf,
  // Deprecated! Use color.formatHex.
  formatHex: jf,
  formatHex8: O1,
  formatHsl: j1,
  formatRgb: Hf,
  toString: Hf
});
function jf() {
  return this.rgb().formatHex();
}
function O1() {
  return this.rgb().formatHex8();
}
function j1() {
  return vg(this).formatHsl();
}
function Hf() {
  return this.rgb().formatRgb();
}
function Vn(e) {
  var t, n;
  return e = (e + "").trim().toLowerCase(), (t = I1.exec(e)) ? (n = t[1].length, t = parseInt(t[1], 16), n === 6 ? Ff(t) : n === 3 ? new Ce(t >> 8 & 15 | t >> 4 & 240, t >> 4 & 15 | t & 240, (t & 15) << 4 | t & 15, 1) : n === 8 ? yi(t >> 24 & 255, t >> 16 & 255, t >> 8 & 255, (t & 255) / 255) : n === 4 ? yi(t >> 12 & 15 | t >> 8 & 240, t >> 8 & 15 | t >> 4 & 240, t >> 4 & 15 | t & 240, ((t & 15) << 4 | t & 15) / 255) : null) : (t = T1.exec(e)) ? new Ce(t[1], t[2], t[3], 1) : (t = $1.exec(e)) ? new Ce(t[1] * 255 / 100, t[2] * 255 / 100, t[3] * 255 / 100, 1) : (t = L1.exec(e)) ? yi(t[1], t[2], t[3], t[4]) : (t = A1.exec(e)) ? yi(t[1] * 255 / 100, t[2] * 255 / 100, t[3] * 255 / 100, t[4]) : (t = D1.exec(e)) ? Wf(t[1], t[2] / 100, t[3] / 100, 1) : (t = R1.exec(e)) ? Wf(t[1], t[2] / 100, t[3] / 100, t[4]) : Of.hasOwnProperty(e) ? Ff(Of[e]) : e === "transparent" ? new Ce(NaN, NaN, NaN, 0) : null;
}
function Ff(e) {
  return new Ce(e >> 16 & 255, e >> 8 & 255, e & 255, 1);
}
function yi(e, t, n, r) {
  return r <= 0 && (e = t = n = NaN), new Ce(e, t, n, r);
}
function Ku(e) {
  return e instanceof xn || (e = Vn(e)), e ? (e = e.rgb(), new Ce(e.r, e.g, e.b, e.opacity)) : new Ce();
}
function ja(e, t, n, r) {
  return arguments.length === 1 ? Ku(e) : new Ce(e, t, n, r ?? 1);
}
function Ce(e, t, n, r) {
  this.r = +e, this.g = +t, this.b = +n, this.opacity = +r;
}
jr(Ce, ja, Xo(xn, {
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
  hex: Vf,
  // Deprecated! Use color.formatHex.
  formatHex: Vf,
  formatHex8: H1,
  formatRgb: Bf,
  toString: Bf
}));
function Vf() {
  return `#${bn(this.r)}${bn(this.g)}${bn(this.b)}`;
}
function H1() {
  return `#${bn(this.r)}${bn(this.g)}${bn(this.b)}${bn((isNaN(this.opacity) ? 1 : this.opacity) * 255)}`;
}
function Bf() {
  const e = hl(this.opacity);
  return `${e === 1 ? "rgb(" : "rgba("}${$n(this.r)}, ${$n(this.g)}, ${$n(this.b)}${e === 1 ? ")" : `, ${e})`}`;
}
function hl(e) {
  return isNaN(e) ? 1 : Math.max(0, Math.min(1, e));
}
function $n(e) {
  return Math.max(0, Math.min(255, Math.round(e) || 0));
}
function bn(e) {
  return e = $n(e), (e < 16 ? "0" : "") + e.toString(16);
}
function Wf(e, t, n, r) {
  return r <= 0 ? e = t = n = NaN : n <= 0 || n >= 1 ? e = t = NaN : t <= 0 && (e = NaN), new ct(e, t, n, r);
}
function vg(e) {
  if (e instanceof ct) return new ct(e.h, e.s, e.l, e.opacity);
  if (e instanceof xn || (e = Vn(e)), !e) return new ct();
  if (e instanceof ct) return e;
  e = e.rgb();
  var t = e.r / 255, n = e.g / 255, r = e.b / 255, o = Math.min(t, n, r), i = Math.max(t, n, r), l = NaN, s = i - o, a = (i + o) / 2;
  return s ? (t === i ? l = (n - r) / s + (n < r) * 6 : n === i ? l = (r - t) / s + 2 : l = (t - n) / s + 4, s /= a < 0.5 ? i + o : 2 - i - o, l *= 60) : s = a > 0 && a < 1 ? 0 : l, new ct(l, s, a, e.opacity);
}
function F1(e, t, n, r) {
  return arguments.length === 1 ? vg(e) : new ct(e, t, n, r ?? 1);
}
function ct(e, t, n, r) {
  this.h = +e, this.s = +t, this.l = +n, this.opacity = +r;
}
jr(ct, F1, Xo(xn, {
  brighter(e) {
    return e = e == null ? zr : Math.pow(zr, e), new ct(this.h, this.s, this.l * e, this.opacity);
  },
  darker(e) {
    return e = e == null ? Fn : Math.pow(Fn, e), new ct(this.h, this.s, this.l * e, this.opacity);
  },
  rgb() {
    var e = this.h % 360 + (this.h < 0) * 360, t = isNaN(e) || isNaN(this.s) ? 0 : this.s, n = this.l, r = n + (n < 0.5 ? n : 1 - n) * t, o = 2 * n - r;
    return new Ce(
      Is(e >= 240 ? e - 240 : e + 120, o, r),
      Is(e, o, r),
      Is(e < 120 ? e + 240 : e - 120, o, r),
      this.opacity
    );
  },
  clamp() {
    return new ct(Uf(this.h), vi(this.s), vi(this.l), hl(this.opacity));
  },
  displayable() {
    return (0 <= this.s && this.s <= 1 || isNaN(this.s)) && 0 <= this.l && this.l <= 1 && 0 <= this.opacity && this.opacity <= 1;
  },
  formatHsl() {
    const e = hl(this.opacity);
    return `${e === 1 ? "hsl(" : "hsla("}${Uf(this.h)}, ${vi(this.s) * 100}%, ${vi(this.l) * 100}%${e === 1 ? ")" : `, ${e})`}`;
  }
}));
function Uf(e) {
  return e = (e || 0) % 360, e < 0 ? e + 360 : e;
}
function vi(e) {
  return Math.max(0, Math.min(1, e || 0));
}
function Is(e, t, n) {
  return (e < 60 ? t + (n - t) * e / 60 : e < 180 ? n : e < 240 ? t + (n - t) * (240 - e) / 60 : t) * 255;
}
const wg = Math.PI / 180, xg = 180 / Math.PI, pl = 18, _g = 0.96422, kg = 1, Sg = 0.82521, Eg = 4 / 29, vr = 6 / 29, Cg = 3 * vr * vr, V1 = vr * vr * vr;
function Ng(e) {
  if (e instanceof zt) return new zt(e.l, e.a, e.b, e.opacity);
  if (e instanceof Ot) return Mg(e);
  e instanceof Ce || (e = Ku(e));
  var t = As(e.r), n = As(e.g), r = As(e.b), o = Ts((0.2225045 * t + 0.7168786 * n + 0.0606169 * r) / kg), i, l;
  return t === n && n === r ? i = l = o : (i = Ts((0.4360747 * t + 0.3850649 * n + 0.1430804 * r) / _g), l = Ts((0.0139322 * t + 0.0971045 * n + 0.7141733 * r) / Sg)), new zt(116 * o - 16, 500 * (i - o), 200 * (o - l), e.opacity);
}
function B1(e, t, n, r) {
  return arguments.length === 1 ? Ng(e) : new zt(e, t, n, r ?? 1);
}
function zt(e, t, n, r) {
  this.l = +e, this.a = +t, this.b = +n, this.opacity = +r;
}
jr(zt, B1, Xo(xn, {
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
function Ts(e) {
  return e > V1 ? Math.pow(e, 1 / 3) : e / Cg + Eg;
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
function W1(e) {
  if (e instanceof Ot) return new Ot(e.h, e.c, e.l, e.opacity);
  if (e instanceof zt || (e = Ng(e)), e.a === 0 && e.b === 0) return new Ot(NaN, 0 < e.l && e.l < 100 ? 0 : NaN, e.l, e.opacity);
  var t = Math.atan2(e.b, e.a) * xg;
  return new Ot(t < 0 ? t + 360 : t, Math.sqrt(e.a * e.a + e.b * e.b), e.l, e.opacity);
}
function U1(e, t, n, r) {
  return arguments.length === 1 ? W1(e) : new Ot(e, t, n, r ?? 1);
}
function Ot(e, t, n, r) {
  this.h = +e, this.c = +t, this.l = +n, this.opacity = +r;
}
function Mg(e) {
  if (isNaN(e.h)) return new zt(e.l, 0, 0, e.opacity);
  var t = e.h * wg;
  return new zt(e.l, Math.cos(t) * e.c, Math.sin(t) * e.c, e.opacity);
}
jr(Ot, U1, Xo(xn, {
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
var zg = -0.14861, Zu = 1.78277, qu = -0.29227, Vl = -0.90649, Lo = 1.97294, Yf = Lo * Vl, Xf = Lo * Zu, Qf = Zu * qu - Vl * zg;
function Y1(e) {
  if (e instanceof Ln) return new Ln(e.h, e.s, e.l, e.opacity);
  e instanceof Ce || (e = Ku(e));
  var t = e.r / 255, n = e.g / 255, r = e.b / 255, o = (Qf * r + Yf * t - Xf * n) / (Qf + Yf - Xf), i = r - o, l = (Lo * (n - o) - qu * i) / Vl, s = Math.sqrt(l * l + i * i) / (Lo * o * (1 - o)), a = s ? Math.atan2(l, i) * xg - 120 : NaN;
  return new Ln(a < 0 ? a + 360 : a, s, o, e.opacity);
}
function Ha(e, t, n, r) {
  return arguments.length === 1 ? Y1(e) : new Ln(e, t, n, r ?? 1);
}
function Ln(e, t, n, r) {
  this.h = +e, this.s = +t, this.l = +n, this.opacity = +r;
}
jr(Ln, Ha, Xo(xn, {
  brighter(e) {
    return e = e == null ? zr : Math.pow(zr, e), new Ln(this.h, this.s, this.l * e, this.opacity);
  },
  darker(e) {
    return e = e == null ? Fn : Math.pow(Fn, e), new Ln(this.h, this.s, this.l * e, this.opacity);
  },
  rgb() {
    var e = isNaN(this.h) ? 0 : (this.h + 120) * wg, t = +this.l, n = isNaN(this.s) ? 0 : this.s * t * (1 - t), r = Math.cos(e), o = Math.sin(e);
    return new Ce(
      255 * (t + n * (zg * r + Zu * o)),
      255 * (t + n * (qu * r + Vl * o)),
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
function X1(e, t, n) {
  return e = Math.pow(e, n), t = Math.pow(t, n) - e, n = 1 / n, function(r) {
    return Math.pow(e + r * t, n);
  };
}
function Q1(e, t) {
  var n = t - e;
  return n ? Pg(e, n > 180 || n < -180 ? n - 360 * Math.round(n / 360) : n) : Bl(isNaN(e) ? t : e);
}
function G1(e) {
  return (e = +e) == 1 ? wr : function(t, n) {
    return n - t ? X1(t, n, e) : Bl(isNaN(t) ? n : t);
  };
}
function wr(e, t) {
  var n = t - e;
  return n ? Pg(e, n) : Bl(isNaN(e) ? t : e);
}
var gl = function e(t) {
  var n = G1(t);
  function r(o, i) {
    var l = n((o = ja(o)).r, (i = ja(i)).r), s = n(o.g, i.g), a = n(o.b, i.b), u = wr(o.opacity, i.opacity);
    return function(f) {
      return o.r = l(f), o.g = s(f), o.b = a(f), o.opacity = u(f), o + "";
    };
  }
  return r.gamma = e, r;
}(1);
function K1(e, t) {
  t || (t = []);
  var n = e ? Math.min(t.length, e.length) : 0, r = t.slice(), o;
  return function(i) {
    for (o = 0; o < n; ++o) r[o] = e[o] * (1 - i) + t[o] * i;
    return r;
  };
}
function Z1(e) {
  return ArrayBuffer.isView(e) && !(e instanceof DataView);
}
function q1(e, t) {
  var n = t ? t.length : 0, r = e ? Math.min(n, e.length) : 0, o = new Array(r), i = new Array(n), l;
  for (l = 0; l < r; ++l) o[l] = ho(e[l], t[l]);
  for (; l < n; ++l) i[l] = t[l];
  return function(s) {
    for (l = 0; l < r; ++l) i[l] = o[l](s);
    return i;
  };
}
function J1(e, t) {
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
function e_(e, t) {
  var n = {}, r = {}, o;
  (e === null || typeof e != "object") && (e = {}), (t === null || typeof t != "object") && (t = {});
  for (o in t)
    o in e ? n[o] = ho(e[o], t[o]) : r[o] = t[o];
  return function(i) {
    for (o in n) r[o] = n[o](i);
    return r;
  };
}
var Fa = /[-+]?(?:\d+\.?\d*|\.?\d+)(?:[eE][-+]?\d+)?/g, Ds = new RegExp(Fa.source, "g");
function t_(e) {
  return function() {
    return e;
  };
}
function n_(e) {
  return function(t) {
    return e(t) + "";
  };
}
function bg(e, t) {
  var n = Fa.lastIndex = Ds.lastIndex = 0, r, o, i, l = -1, s = [], a = [];
  for (e = e + "", t = t + ""; (r = Fa.exec(e)) && (o = Ds.exec(t)); )
    (i = o.index) > n && (i = t.slice(n, i), s[l] ? s[l] += i : s[++l] = i), (r = r[0]) === (o = o[0]) ? s[l] ? s[l] += o : s[++l] = o : (s[++l] = null, a.push({ i: l, x: St(r, o) })), n = Ds.lastIndex;
  return n < t.length && (i = t.slice(n), s[l] ? s[l] += i : s[++l] = i), s.length < 2 ? a[0] ? n_(a[0].x) : t_(t) : (t = a.length, function(u) {
    for (var f = 0, d; f < t; ++f) s[(d = a[f]).i] = d.x(u);
    return s.join("");
  });
}
function ho(e, t) {
  var n = typeof t, r;
  return t == null || n === "boolean" ? Bl(t) : (n === "number" ? St : n === "string" ? (r = Vn(t)) ? (t = r, gl) : bg : t instanceof Vn ? gl : t instanceof Date ? J1 : Z1(t) ? K1 : Array.isArray(t) ? q1 : typeof t.valueOf != "function" && typeof t.toString != "function" || isNaN(t) ? e_ : St)(e, t);
}
var Gf = 180 / Math.PI, Va = {
  translateX: 0,
  translateY: 0,
  rotate: 0,
  skewX: 0,
  scaleX: 1,
  scaleY: 1
};
function Ig(e, t, n, r, o, i) {
  var l, s, a;
  return (l = Math.sqrt(e * e + t * t)) && (e /= l, t /= l), (a = e * n + t * r) && (n -= e * a, r -= t * a), (s = Math.sqrt(n * n + r * r)) && (n /= s, r /= s, a /= s), e * r < t * n && (e = -e, t = -t, a = -a, l = -l), {
    translateX: o,
    translateY: i,
    rotate: Math.atan2(t, e) * Gf,
    skewX: Math.atan(a) * Gf,
    scaleX: l,
    scaleY: s
  };
}
var wi;
function r_(e) {
  const t = new (typeof DOMMatrix == "function" ? DOMMatrix : WebKitCSSMatrix)(e + "");
  return t.isIdentity ? Va : Ig(t.a, t.b, t.c, t.d, t.e, t.f);
}
function o_(e) {
  return e == null || (wi || (wi = document.createElementNS("http://www.w3.org/2000/svg", "g")), wi.setAttribute("transform", e), !(e = wi.transform.baseVal.consolidate())) ? Va : (e = e.matrix, Ig(e.a, e.b, e.c, e.d, e.e, e.f));
}
function Tg(e, t, n, r) {
  function o(u) {
    return u.length ? u.pop() + " " : "";
  }
  function i(u, f, d, c, g, y) {
    if (u !== d || f !== c) {
      var w = g.push("translate(", null, t, null, n);
      y.push({ i: w - 4, x: St(u, d) }, { i: w - 2, x: St(f, c) });
    } else (d || c) && g.push("translate(" + d + t + c + n);
  }
  function l(u, f, d, c) {
    u !== f ? (u - f > 180 ? f += 360 : f - u > 180 && (u += 360), c.push({ i: d.push(o(d) + "rotate(", null, r) - 2, x: St(u, f) })) : f && d.push(o(d) + "rotate(" + f + r);
  }
  function s(u, f, d, c) {
    u !== f ? c.push({ i: d.push(o(d) + "skewX(", null, r) - 2, x: St(u, f) }) : f && d.push(o(d) + "skewX(" + f + r);
  }
  function a(u, f, d, c, g, y) {
    if (u !== d || f !== c) {
      var w = g.push(o(g) + "scale(", null, ",", null, ")");
      y.push({ i: w - 4, x: St(u, d) }, { i: w - 2, x: St(f, c) });
    } else (d !== 1 || c !== 1) && g.push(o(g) + "scale(" + d + "," + c + ")");
  }
  return function(u, f) {
    var d = [], c = [];
    return u = e(u), f = e(f), i(u.translateX, u.translateY, f.translateX, f.translateY, d, c), l(u.rotate, f.rotate, d, c), s(u.skewX, f.skewX, d, c), a(u.scaleX, u.scaleY, f.scaleX, f.scaleY, d, c), u = f = null, function(g) {
      for (var y = -1, w = c.length, _; ++y < w; ) d[(_ = c[y]).i] = _.x(g);
      return d.join("");
    };
  };
}
var i_ = Tg(r_, "px, ", "px)", "deg)"), l_ = Tg(o_, ", ", ")", ")"), s_ = 1e-12;
function Kf(e) {
  return ((e = Math.exp(e)) + 1 / e) / 2;
}
function a_(e) {
  return ((e = Math.exp(e)) - 1 / e) / 2;
}
function u_(e) {
  return ((e = Math.exp(2 * e)) - 1) / (e + 1);
}
var Oi = function e(t, n, r) {
  function o(i, l) {
    var s = i[0], a = i[1], u = i[2], f = l[0], d = l[1], c = l[2], g = f - s, y = d - a, w = g * g + y * y, _, h;
    if (w < s_)
      h = Math.log(c / u) / t, _ = function(S) {
        return [
          s + S * g,
          a + S * y,
          u * Math.exp(t * S * h)
        ];
      };
    else {
      var m = Math.sqrt(w), p = (c * c - u * u + r * w) / (2 * u * n * m), v = (c * c - u * u - r * w) / (2 * c * n * m), C = Math.log(Math.sqrt(p * p + 1) - p), x = Math.log(Math.sqrt(v * v + 1) - v);
      h = (x - C) / t, _ = function(S) {
        var E = S * h, z = Kf(C), L = u / (n * m) * (z * u_(t * E + C) - a_(C));
        return [
          s + L * g,
          a + L * y,
          u * z / Kf(t * E + C)
        ];
      };
    }
    return _.duration = Math.abs(h) * 1e3 * t / Math.SQRT2, _;
  }
  return o.rho = function(i) {
    var l = Math.max(1e-3, +i), s = l * l, a = s * s;
    return e(l, s, a);
  }, o;
}(Math.SQRT2, 2, 4);
function $g(e) {
  return function t(n) {
    n = +n;
    function r(o, i) {
      var l = e((o = Ha(o)).h, (i = Ha(i)).h), s = wr(o.s, i.s), a = wr(o.l, i.l), u = wr(o.opacity, i.opacity);
      return function(f) {
        return o.h = l(f), o.s = s(f), o.l = a(Math.pow(f, n)), o.opacity = u(f), o + "";
      };
    }
    return r.gamma = t, r;
  }(1);
}
$g(Q1);
$g(wr);
var Pr = 0, to = 0, Gr = 0, Lg = 1e3, ml, no, yl = 0, Bn = 0, Wl = 0, Ao = typeof performance == "object" && performance.now ? performance : Date, Ag = typeof window == "object" && window.requestAnimationFrame ? window.requestAnimationFrame.bind(window) : function(e) {
  setTimeout(e, 17);
};
function Ju() {
  return Bn || (Ag(c_), Bn = Ao.now() + Wl);
}
function c_() {
  Bn = 0;
}
function vl() {
  this._call = this._time = this._next = null;
}
vl.prototype = Dg.prototype = {
  constructor: vl,
  restart: function(e, t, n) {
    if (typeof e != "function") throw new TypeError("callback is not a function");
    n = (n == null ? Ju() : +n) + (t == null ? 0 : +t), !this._next && no !== this && (no ? no._next = this : ml = this, no = this), this._call = e, this._time = n, Ba();
  },
  stop: function() {
    this._call && (this._call = null, this._time = 1 / 0, Ba());
  }
};
function Dg(e, t, n) {
  var r = new vl();
  return r.restart(e, t, n), r;
}
function f_() {
  Ju(), ++Pr;
  for (var e = ml, t; e; )
    (t = Bn - e._time) >= 0 && e._call.call(void 0, t), e = e._next;
  --Pr;
}
function Zf() {
  Bn = (yl = Ao.now()) + Wl, Pr = to = 0;
  try {
    f_();
  } finally {
    Pr = 0, h_(), Bn = 0;
  }
}
function d_() {
  var e = Ao.now(), t = e - yl;
  t > Lg && (Wl -= t, yl = e);
}
function h_() {
  for (var e, t = ml, n, r = 1 / 0; t; )
    t._call ? (r > t._time && (r = t._time), e = t, t = t._next) : (n = t._next, t._next = null, t = e ? e._next = n : ml = n);
  no = e, Ba(r);
}
function Ba(e) {
  if (!Pr) {
    to && (to = clearTimeout(to));
    var t = e - Bn;
    t > 24 ? (e < 1 / 0 && (to = setTimeout(Zf, Math.ceil(e - Ao.now() - Wl) + 1)), Gr && (Gr = clearInterval(Gr))) : (Gr || (yl = Ao.now(), Gr = setInterval(d_, Lg)), Pr = 1, Ag(Zf));
  }
}
function qf(e, t, n) {
  var r = new vl();
  return t = t == null ? 0 : +t, r.restart((o) => {
    r.stop(), e(o + t);
  }, t, n), r;
}
function p_(e) {
  return ((e *= 2) <= 1 ? e * e * e : (e -= 2) * e * e + 2) / 2;
}
var ec = 3;
(function e(t) {
  t = +t;
  function n(r) {
    return Math.pow(r, t);
  }
  return n.exponent = e, n;
})(ec);
(function e(t) {
  t = +t;
  function n(r) {
    return 1 - Math.pow(1 - r, t);
  }
  return n.exponent = e, n;
})(ec);
(function e(t) {
  t = +t;
  function n(r) {
    return ((r *= 2) <= 1 ? Math.pow(r, t) : 2 - Math.pow(2 - r, t)) / 2;
  }
  return n.exponent = e, n;
})(ec);
function wl(e) {
  return (Math.pow(2, -10 * e) - 9765625e-10) * 1.0009775171065494;
}
var tc = 1.70158;
(function e(t) {
  t = +t;
  function n(r) {
    return (r = +r) * r * (t * (r - 1) + r);
  }
  return n.overshoot = e, n;
})(tc);
(function e(t) {
  t = +t;
  function n(r) {
    return --r * r * ((r + 1) * t + r) + 1;
  }
  return n.overshoot = e, n;
})(tc);
(function e(t) {
  t = +t;
  function n(r) {
    return ((r *= 2) < 1 ? r * r * ((t + 1) * r - t) : (r -= 2) * r * ((t + 1) * r + t) + 2) / 2;
  }
  return n.overshoot = e, n;
})(tc);
var br = 2 * Math.PI, nc = 1, rc = 0.3;
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= br);
  function o(i) {
    return t * wl(- --i) * Math.sin((r - i) / n);
  }
  return o.amplitude = function(i) {
    return e(i, n * br);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(nc, rc);
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= br);
  function o(i) {
    return 1 - t * wl(i = +i) * Math.sin((i + r) / n);
  }
  return o.amplitude = function(i) {
    return e(i, n * br);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(nc, rc);
(function e(t, n) {
  var r = Math.asin(1 / (t = Math.max(1, t))) * (n /= br);
  function o(i) {
    return ((i = i * 2 - 1) < 0 ? t * wl(-i) * Math.sin((r - i) / n) : 2 - t * wl(i) * Math.sin((r + i) / n)) / 2;
  }
  return o.amplitude = function(i) {
    return e(i, n * br);
  }, o.period = function(i) {
    return e(t, i);
  }, o;
})(nc, rc);
var g_ = Hl("start", "end", "cancel", "interrupt"), m_ = [], Rg = 0, Jf = 1, Wa = 2, ji = 3, ed = 4, Ua = 5, Hi = 6;
function Ul(e, t, n, r, o, i) {
  var l = e.__transition;
  if (!l) e.__transition = {};
  else if (n in l) return;
  y_(e, n, {
    name: t,
    index: r,
    // For context during callback.
    group: o,
    // For context during callback.
    on: g_,
    tween: m_,
    time: i.time,
    delay: i.delay,
    duration: i.duration,
    ease: i.ease,
    timer: null,
    state: Rg
  });
}
function oc(e, t) {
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
function y_(e, t, n) {
  var r = e.__transition, o;
  r[t] = n, n.timer = Dg(i, 0, n.time);
  function i(u) {
    n.state = Jf, n.timer.restart(l, n.delay, n.time), n.delay <= u && l(u - n.delay);
  }
  function l(u) {
    var f, d, c, g;
    if (n.state !== Jf) return a();
    for (f in r)
      if (g = r[f], g.name === n.name) {
        if (g.state === ji) return qf(l);
        g.state === ed ? (g.state = Hi, g.timer.stop(), g.on.call("interrupt", e, e.__data__, g.index, g.group), delete r[f]) : +f < t && (g.state = Hi, g.timer.stop(), g.on.call("cancel", e, e.__data__, g.index, g.group), delete r[f]);
      }
    if (qf(function() {
      n.state === ji && (n.state = ed, n.timer.restart(s, n.delay, n.time), s(u));
    }), n.state = Wa, n.on.call("start", e, e.__data__, n.index, n.group), n.state === Wa) {
      for (n.state = ji, o = new Array(c = n.tween.length), f = 0, d = -1; f < c; ++f)
        (g = n.tween[f].value.call(e, e.__data__, n.index, n.group)) && (o[++d] = g);
      o.length = d + 1;
    }
  }
  function s(u) {
    for (var f = u < n.duration ? n.ease.call(null, u / n.duration) : (n.timer.restart(a), n.state = Ua, 1), d = -1, c = o.length; ++d < c; )
      o[d].call(e, f);
    n.state === Ua && (n.on.call("end", e, e.__data__, n.index, n.group), a());
  }
  function a() {
    n.state = Hi, n.timer.stop(), delete r[t];
    for (var u in r) return;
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
      o = r.state > Wa && r.state < Ua, r.state = Hi, r.timer.stop(), r.on.call(o ? "interrupt" : "cancel", e, e.__data__, r.index, r.group), delete n[l];
    }
    i && delete e.__transition;
  }
}
function v_(e) {
  return this.each(function() {
    Fi(this, e);
  });
}
function w_(e, t) {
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
function x_(e, t, n) {
  var r, o;
  if (typeof n != "function") throw new Error();
  return function() {
    var i = Pt(this, e), l = i.tween;
    if (l !== r) {
      o = (r = l).slice();
      for (var s = { name: t, value: n }, a = 0, u = o.length; a < u; ++a)
        if (o[a].name === t) {
          o[a] = s;
          break;
        }
      a === u && o.push(s);
    }
    i.tween = o;
  };
}
function __(e, t) {
  var n = this._id;
  if (e += "", arguments.length < 2) {
    for (var r = yt(this.node(), n).tween, o = 0, i = r.length, l; o < i; ++o)
      if ((l = r[o]).name === e)
        return l.value;
    return null;
  }
  return this.each((t == null ? w_ : x_)(n, e, t));
}
function ic(e, t, n) {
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
  return (typeof t == "number" ? St : t instanceof Vn ? gl : (n = Vn(t)) ? (t = n, gl) : bg)(e, t);
}
function k_(e) {
  return function() {
    this.removeAttribute(e);
  };
}
function S_(e) {
  return function() {
    this.removeAttributeNS(e.space, e.local);
  };
}
function E_(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = this.getAttribute(e);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function C_(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = this.getAttributeNS(e.space, e.local);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function N_(e, t, n) {
  var r, o, i;
  return function() {
    var l, s = n(this), a;
    return s == null ? void this.removeAttribute(e) : (l = this.getAttribute(e), a = s + "", l === a ? null : l === r && a === o ? i : (o = a, i = t(r = l, s)));
  };
}
function M_(e, t, n) {
  var r, o, i;
  return function() {
    var l, s = n(this), a;
    return s == null ? void this.removeAttributeNS(e.space, e.local) : (l = this.getAttributeNS(e.space, e.local), a = s + "", l === a ? null : l === r && a === o ? i : (o = a, i = t(r = l, s)));
  };
}
function z_(e, t) {
  var n = Fl(e), r = n === "transform" ? l_ : Og;
  return this.attrTween(e, typeof t == "function" ? (n.local ? M_ : N_)(n, r, ic(this, "attr." + e, t)) : t == null ? (n.local ? S_ : k_)(n) : (n.local ? C_ : E_)(n, r, t));
}
function P_(e, t) {
  return function(n) {
    this.setAttribute(e, t.call(this, n));
  };
}
function b_(e, t) {
  return function(n) {
    this.setAttributeNS(e.space, e.local, t.call(this, n));
  };
}
function I_(e, t) {
  var n, r;
  function o() {
    var i = t.apply(this, arguments);
    return i !== r && (n = (r = i) && b_(e, i)), n;
  }
  return o._value = t, o;
}
function T_(e, t) {
  var n, r;
  function o() {
    var i = t.apply(this, arguments);
    return i !== r && (n = (r = i) && P_(e, i)), n;
  }
  return o._value = t, o;
}
function $_(e, t) {
  var n = "attr." + e;
  if (arguments.length < 2) return (n = this.tween(n)) && n._value;
  if (t == null) return this.tween(n, null);
  if (typeof t != "function") throw new Error();
  var r = Fl(e);
  return this.tween(n, (r.local ? I_ : T_)(r, t));
}
function L_(e, t) {
  return function() {
    oc(this, e).delay = +t.apply(this, arguments);
  };
}
function A_(e, t) {
  return t = +t, function() {
    oc(this, e).delay = t;
  };
}
function D_(e) {
  var t = this._id;
  return arguments.length ? this.each((typeof e == "function" ? L_ : A_)(t, e)) : yt(this.node(), t).delay;
}
function R_(e, t) {
  return function() {
    Pt(this, e).duration = +t.apply(this, arguments);
  };
}
function O_(e, t) {
  return t = +t, function() {
    Pt(this, e).duration = t;
  };
}
function j_(e) {
  var t = this._id;
  return arguments.length ? this.each((typeof e == "function" ? R_ : O_)(t, e)) : yt(this.node(), t).duration;
}
function H_(e, t) {
  if (typeof t != "function") throw new Error();
  return function() {
    Pt(this, e).ease = t;
  };
}
function F_(e) {
  var t = this._id;
  return arguments.length ? this.each(H_(t, e)) : yt(this.node(), t).ease;
}
function V_(e, t) {
  return function() {
    var n = t.apply(this, arguments);
    if (typeof n != "function") throw new Error();
    Pt(this, e).ease = n;
  };
}
function B_(e) {
  if (typeof e != "function") throw new Error();
  return this.each(V_(this._id, e));
}
function W_(e) {
  typeof e != "function" && (e = ig(e));
  for (var t = this._groups, n = t.length, r = new Array(n), o = 0; o < n; ++o)
    for (var i = t[o], l = i.length, s = r[o] = [], a, u = 0; u < l; ++u)
      (a = i[u]) && e.call(a, a.__data__, u, i) && s.push(a);
  return new Ut(r, this._parents, this._name, this._id);
}
function U_(e) {
  if (e._id !== this._id) throw new Error();
  for (var t = this._groups, n = e._groups, r = t.length, o = n.length, i = Math.min(r, o), l = new Array(r), s = 0; s < i; ++s)
    for (var a = t[s], u = n[s], f = a.length, d = l[s] = new Array(f), c, g = 0; g < f; ++g)
      (c = a[g] || u[g]) && (d[g] = c);
  for (; s < r; ++s)
    l[s] = t[s];
  return new Ut(l, this._parents, this._name, this._id);
}
function Y_(e) {
  return (e + "").trim().split(/^|\s+/).every(function(t) {
    var n = t.indexOf(".");
    return n >= 0 && (t = t.slice(0, n)), !t || t === "start";
  });
}
function X_(e, t, n) {
  var r, o, i = Y_(t) ? oc : Pt;
  return function() {
    var l = i(this, e), s = l.on;
    s !== r && (o = (r = s).copy()).on(t, n), l.on = o;
  };
}
function Q_(e, t) {
  var n = this._id;
  return arguments.length < 2 ? yt(this.node(), n).on.on(e) : this.each(X_(n, e, t));
}
function G_(e) {
  return function() {
    var t = this.parentNode;
    for (var n in this.__transition) if (+n !== e) return;
    t && t.removeChild(this);
  };
}
function K_() {
  return this.on("end.remove", G_(this._id));
}
function Z_(e) {
  var t = this._name, n = this._id;
  typeof e != "function" && (e = Qu(e));
  for (var r = this._groups, o = r.length, i = new Array(o), l = 0; l < o; ++l)
    for (var s = r[l], a = s.length, u = i[l] = new Array(a), f, d, c = 0; c < a; ++c)
      (f = s[c]) && (d = e.call(f, f.__data__, c, s)) && ("__data__" in f && (d.__data__ = f.__data__), u[c] = d, Ul(u[c], t, n, c, u, yt(f, n)));
  return new Ut(i, this._parents, t, n);
}
function q_(e) {
  var t = this._name, n = this._id;
  typeof e != "function" && (e = og(e));
  for (var r = this._groups, o = r.length, i = [], l = [], s = 0; s < o; ++s)
    for (var a = r[s], u = a.length, f, d = 0; d < u; ++d)
      if (f = a[d]) {
        for (var c = e.call(f, f.__data__, d, a), g, y = yt(f, n), w = 0, _ = c.length; w < _; ++w)
          (g = c[w]) && Ul(g, t, n, w, c, y);
        i.push(c), l.push(f);
      }
  return new Ut(i, l, t, n);
}
var J_ = Yo.prototype.constructor;
function ek() {
  return new J_(this._groups, this._parents);
}
function tk(e, t) {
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
function nk(e, t, n) {
  var r, o = n + "", i;
  return function() {
    var l = Mr(this, e);
    return l === o ? null : l === r ? i : i = t(r = l, n);
  };
}
function rk(e, t, n) {
  var r, o, i;
  return function() {
    var l = Mr(this, e), s = n(this), a = s + "";
    return s == null && (a = s = (this.style.removeProperty(e), Mr(this, e))), l === a ? null : l === r && a === o ? i : (o = a, i = t(r = l, s));
  };
}
function ok(e, t) {
  var n, r, o, i = "style." + t, l = "end." + i, s;
  return function() {
    var a = Pt(this, e), u = a.on, f = a.value[i] == null ? s || (s = jg(t)) : void 0;
    (u !== n || o !== f) && (r = (n = u).copy()).on(l, o = f), a.on = r;
  };
}
function ik(e, t, n) {
  var r = (e += "") == "transform" ? i_ : Og;
  return t == null ? this.styleTween(e, tk(e, r)).on("end.style." + e, jg(e)) : typeof t == "function" ? this.styleTween(e, rk(e, r, ic(this, "style." + e, t))).each(ok(this._id, e)) : this.styleTween(e, nk(e, r, t), n).on("end.style." + e, null);
}
function lk(e, t, n) {
  return function(r) {
    this.style.setProperty(e, t.call(this, r), n);
  };
}
function sk(e, t, n) {
  var r, o;
  function i() {
    var l = t.apply(this, arguments);
    return l !== o && (r = (o = l) && lk(e, l, n)), r;
  }
  return i._value = t, i;
}
function ak(e, t, n) {
  var r = "style." + (e += "");
  if (arguments.length < 2) return (r = this.tween(r)) && r._value;
  if (t == null) return this.tween(r, null);
  if (typeof t != "function") throw new Error();
  return this.tween(r, sk(e, t, n ?? ""));
}
function uk(e) {
  return function() {
    this.textContent = e;
  };
}
function ck(e) {
  return function() {
    var t = e(this);
    this.textContent = t ?? "";
  };
}
function fk(e) {
  return this.tween("text", typeof e == "function" ? ck(ic(this, "text", e)) : uk(e == null ? "" : e + ""));
}
function dk(e) {
  return function(t) {
    this.textContent = e.call(this, t);
  };
}
function hk(e) {
  var t, n;
  function r() {
    var o = e.apply(this, arguments);
    return o !== n && (t = (n = o) && dk(o)), t;
  }
  return r._value = e, r;
}
function pk(e) {
  var t = "text";
  if (arguments.length < 1) return (t = this.tween(t)) && t._value;
  if (e == null) return this.tween(t, null);
  if (typeof e != "function") throw new Error();
  return this.tween(t, hk(e));
}
function gk() {
  for (var e = this._name, t = this._id, n = Hg(), r = this._groups, o = r.length, i = 0; i < o; ++i)
    for (var l = r[i], s = l.length, a, u = 0; u < s; ++u)
      if (a = l[u]) {
        var f = yt(a, t);
        Ul(a, e, n, u, l, {
          time: f.time + f.delay + f.duration,
          delay: 0,
          duration: f.duration,
          ease: f.ease
        });
      }
  return new Ut(r, this._parents, e, n);
}
function mk() {
  var e, t, n = this, r = n._id, o = n.size();
  return new Promise(function(i, l) {
    var s = { value: l }, a = { value: function() {
      --o === 0 && i();
    } };
    n.each(function() {
      var u = Pt(this, r), f = u.on;
      f !== e && (t = (e = f).copy(), t._.cancel.push(s), t._.interrupt.push(s), t._.end.push(a)), u.on = t;
    }), o === 0 && i();
  });
}
var yk = 0;
function Ut(e, t, n, r) {
  this._groups = e, this._parents = t, this._name = n, this._id = r;
}
function Hg() {
  return ++yk;
}
var $t = Yo.prototype;
Ut.prototype = {
  constructor: Ut,
  select: Z_,
  selectAll: q_,
  selectChild: $t.selectChild,
  selectChildren: $t.selectChildren,
  filter: W_,
  merge: U_,
  selection: ek,
  transition: gk,
  call: $t.call,
  nodes: $t.nodes,
  node: $t.node,
  size: $t.size,
  empty: $t.empty,
  each: $t.each,
  on: Q_,
  attr: z_,
  attrTween: $_,
  style: ik,
  styleTween: ak,
  text: fk,
  textTween: pk,
  remove: K_,
  tween: __,
  delay: D_,
  duration: j_,
  ease: F_,
  easeVarying: B_,
  end: mk,
  [Symbol.iterator]: $t[Symbol.iterator]
};
var vk = {
  time: null,
  // Set on use.
  delay: 0,
  duration: 250,
  ease: p_
};
function wk(e, t) {
  for (var n; !(n = e.__transition) || !(n = n[t]); )
    if (!(e = e.parentNode))
      throw new Error(`transition ${t} not found`);
  return n;
}
function xk(e) {
  var t, n;
  e instanceof Ut ? (t = e._id, e = e._name) : (t = Hg(), (n = vk).time = Ju(), e = e == null ? null : e + "");
  for (var r = this._groups, o = r.length, i = 0; i < o; ++i)
    for (var l = r[i], s = l.length, a, u = 0; u < s; ++u)
      (a = l[u]) && Ul(a, e, t, u, l, n || wk(a, t));
  return new Ut(r, this._parents, e, t);
}
Yo.prototype.interrupt = v_;
Yo.prototype.transition = xk;
var xi = (e) => () => e;
function _k(e, {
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
function kk(e) {
  return (!e.ctrlKey || e.type === "wheel") && !e.button;
}
function Sk() {
  var e = this;
  return e instanceof SVGElement ? (e = e.ownerSVGElement || e, e.hasAttribute("viewBox") ? (e = e.viewBox.baseVal, [[e.x, e.y], [e.x + e.width, e.y + e.height]]) : [[0, 0], [e.width.baseVal.value, e.height.baseVal.value]]) : [[0, 0], [e.clientWidth, e.clientHeight]];
}
function td() {
  return this.__zoom || Yl;
}
function Ek(e) {
  return -e.deltaY * (e.deltaMode === 1 ? 0.05 : e.deltaMode ? 1 : 2e-3) * (e.ctrlKey ? 10 : 1);
}
function Ck() {
  return navigator.maxTouchPoints || "ontouchstart" in this;
}
function Nk(e, t, n) {
  var r = e.invertX(t[0][0]) - n[0][0], o = e.invertX(t[1][0]) - n[1][0], i = e.invertY(t[0][1]) - n[0][1], l = e.invertY(t[1][1]) - n[1][1];
  return e.translate(
    o > r ? (r + o) / 2 : Math.min(0, r) || Math.max(0, o),
    l > i ? (i + l) / 2 : Math.min(0, i) || Math.max(0, l)
  );
}
function Vg() {
  var e = kk, t = Sk, n = Nk, r = Ek, o = Ck, i = [0, 1 / 0], l = [[-1 / 0, -1 / 0], [1 / 0, 1 / 0]], s = 250, a = Oi, u = Hl("start", "zoom", "end"), f, d, c, g = 500, y = 150, w = 0, _ = 10;
  function h(k) {
    k.property("__zoom", td).on("wheel.zoom", E, { passive: !1 }).on("mousedown.zoom", z).on("dblclick.zoom", L).filter(o).on("touchstart.zoom", A).on("touchmove.zoom", F).on("touchend.zoom touchcancel.zoom", O).style("-webkit-tap-highlight-color", "rgba(0,0,0,0)");
  }
  h.transform = function(k, b, I, $) {
    var M = k.selection ? k.selection() : k;
    M.property("__zoom", td), k !== M ? C(k, b, I, $) : M.interrupt().each(function() {
      x(this, arguments).event($).start().zoom(null, typeof b == "function" ? b.apply(this, arguments) : b).end();
    });
  }, h.scaleBy = function(k, b, I, $) {
    h.scaleTo(k, function() {
      var M = this.__zoom.k, N = typeof b == "function" ? b.apply(this, arguments) : b;
      return M * N;
    }, I, $);
  }, h.scaleTo = function(k, b, I, $) {
    h.transform(k, function() {
      var M = t.apply(this, arguments), N = this.__zoom, T = I == null ? v(M) : typeof I == "function" ? I.apply(this, arguments) : I, R = N.invert(T), H = typeof b == "function" ? b.apply(this, arguments) : b;
      return n(p(m(N, H), T, R), M, l);
    }, I, $);
  }, h.translateBy = function(k, b, I, $) {
    h.transform(k, function() {
      return n(this.__zoom.translate(
        typeof b == "function" ? b.apply(this, arguments) : b,
        typeof I == "function" ? I.apply(this, arguments) : I
      ), t.apply(this, arguments), l);
    }, null, $);
  }, h.translateTo = function(k, b, I, $, M) {
    h.transform(k, function() {
      var N = t.apply(this, arguments), T = this.__zoom, R = $ == null ? v(N) : typeof $ == "function" ? $.apply(this, arguments) : $;
      return n(Yl.translate(R[0], R[1]).scale(T.k).translate(
        typeof b == "function" ? -b.apply(this, arguments) : -b,
        typeof I == "function" ? -I.apply(this, arguments) : -I
      ), N, l);
    }, $, M);
  };
  function m(k, b) {
    return b = Math.max(i[0], Math.min(i[1], b)), b === k.k ? k : new jt(b, k.x, k.y);
  }
  function p(k, b, I) {
    var $ = b[0] - I[0] * k.k, M = b[1] - I[1] * k.k;
    return $ === k.x && M === k.y ? k : new jt(k.k, $, M);
  }
  function v(k) {
    return [(+k[0][0] + +k[1][0]) / 2, (+k[0][1] + +k[1][1]) / 2];
  }
  function C(k, b, I, $) {
    k.on("start.zoom", function() {
      x(this, arguments).event($).start();
    }).on("interrupt.zoom end.zoom", function() {
      x(this, arguments).event($).end();
    }).tween("zoom", function() {
      var M = this, N = arguments, T = x(M, N).event($), R = t.apply(M, N), H = I == null ? v(R) : typeof I == "function" ? I.apply(M, N) : I, Y = Math.max(R[1][0] - R[0][0], R[1][1] - R[0][1]), B = M.__zoom, Z = typeof b == "function" ? b.apply(M, N) : b, ee = a(B.invert(H).concat(Y / B.k), Z.invert(H).concat(Y / Z.k));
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
  function x(k, b, I) {
    return !I && k.__zooming || new S(k, b);
  }
  function S(k, b) {
    this.that = k, this.args = b, this.active = 0, this.sourceEvent = null, this.extent = t.apply(k, b), this.taps = 0;
  }
  S.prototype = {
    event: function(k) {
      return k && (this.sourceEvent = k), this;
    },
    start: function() {
      return ++this.active === 1 && (this.that.__zooming = this, this.emit("start")), this;
    },
    zoom: function(k, b) {
      return this.mouse && k !== "mouse" && (this.mouse[1] = b.invert(this.mouse[0])), this.touch0 && k !== "touch" && (this.touch0[1] = b.invert(this.touch0[0])), this.touch1 && k !== "touch" && (this.touch1[1] = b.invert(this.touch1[0])), this.that.__zoom = b, this.emit("zoom"), this;
    },
    end: function() {
      return --this.active === 0 && (delete this.that.__zooming, this.emit("end")), this;
    },
    emit: function(k) {
      var b = We(this.that).datum();
      u.call(
        k,
        this.that,
        new _k(k, {
          sourceEvent: this.sourceEvent,
          target: h,
          transform: this.that.__zoom,
          dispatch: u
        }),
        b
      );
    }
  };
  function E(k, ...b) {
    if (!e.apply(this, arguments)) return;
    var I = x(this, b).event(k), $ = this.__zoom, M = Math.max(i[0], Math.min(i[1], $.k * Math.pow(2, r.apply(this, arguments)))), N = at(k);
    if (I.wheel)
      (I.mouse[0][0] !== N[0] || I.mouse[0][1] !== N[1]) && (I.mouse[1] = $.invert(I.mouse[0] = N)), clearTimeout(I.wheel);
    else {
      if ($.k === M) return;
      I.mouse = [N, $.invert(N)], Fi(this), I.start();
    }
    Kr(k), I.wheel = setTimeout(T, y), I.zoom("mouse", n(p(m($, M), I.mouse[0], I.mouse[1]), I.extent, l));
    function T() {
      I.wheel = null, I.end();
    }
  }
  function z(k, ...b) {
    if (c || !e.apply(this, arguments)) return;
    var I = k.currentTarget, $ = x(this, b, !0).event(k), M = We(k.view).on("mousemove.zoom", H, !0).on("mouseup.zoom", Y, !0), N = at(k, I), T = k.clientX, R = k.clientY;
    gg(k.view), Rs(k), $.mouse = [N, this.__zoom.invert(N)], Fi(this), $.start();
    function H(B) {
      if (Kr(B), !$.moved) {
        var Z = B.clientX - T, ee = B.clientY - R;
        $.moved = Z * Z + ee * ee > w;
      }
      $.event(B).zoom("mouse", n(p($.that.__zoom, $.mouse[0] = at(B, I), $.mouse[1]), $.extent, l));
    }
    function Y(B) {
      M.on("mousemove.zoom mouseup.zoom", null), mg(B.view, $.moved), Kr(B), $.event(B).end();
    }
  }
  function L(k, ...b) {
    if (e.apply(this, arguments)) {
      var I = this.__zoom, $ = at(k.changedTouches ? k.changedTouches[0] : k, this), M = I.invert($), N = I.k * (k.shiftKey ? 0.5 : 2), T = n(p(m(I, N), $, M), t.apply(this, b), l);
      Kr(k), s > 0 ? We(this).transition().duration(s).call(C, T, $, k) : We(this).call(h.transform, T, $, k);
    }
  }
  function A(k, ...b) {
    if (e.apply(this, arguments)) {
      var I = k.touches, $ = I.length, M = x(this, b, k.changedTouches.length === $).event(k), N, T, R, H;
      for (Rs(k), T = 0; T < $; ++T)
        R = I[T], H = at(R, this), H = [H, this.__zoom.invert(H), R.identifier], M.touch0 ? !M.touch1 && M.touch0[2] !== H[2] && (M.touch1 = H, M.taps = 0) : (M.touch0 = H, N = !0, M.taps = 1 + !!f);
      f && (f = clearTimeout(f)), N && (M.taps < 2 && (d = H[0], f = setTimeout(function() {
        f = null;
      }, g)), Fi(this), M.start());
    }
  }
  function F(k, ...b) {
    if (this.__zooming) {
      var I = x(this, b).event(k), $ = k.changedTouches, M = $.length, N, T, R, H;
      for (Kr(k), N = 0; N < M; ++N)
        T = $[N], R = at(T, this), I.touch0 && I.touch0[2] === T.identifier ? I.touch0[0] = R : I.touch1 && I.touch1[2] === T.identifier && (I.touch1[0] = R);
      if (T = I.that.__zoom, I.touch1) {
        var Y = I.touch0[0], B = I.touch0[1], Z = I.touch1[0], ee = I.touch1[1], X = (X = Z[0] - Y[0]) * X + (X = Z[1] - Y[1]) * X, j = (j = ee[0] - B[0]) * j + (j = ee[1] - B[1]) * j;
        T = m(T, Math.sqrt(X / j)), R = [(Y[0] + Z[0]) / 2, (Y[1] + Z[1]) / 2], H = [(B[0] + ee[0]) / 2, (B[1] + ee[1]) / 2];
      } else if (I.touch0) R = I.touch0[0], H = I.touch0[1];
      else return;
      I.zoom("touch", n(p(T, R, H), I.extent, l));
    }
  }
  function O(k, ...b) {
    if (this.__zooming) {
      var I = x(this, b).event(k), $ = k.changedTouches, M = $.length, N, T;
      for (Rs(k), c && clearTimeout(c), c = setTimeout(function() {
        c = null;
      }, g), N = 0; N < M; ++N)
        T = $[N], I.touch0 && I.touch0[2] === T.identifier ? delete I.touch0 : I.touch1 && I.touch1[2] === T.identifier && delete I.touch1;
      if (I.touch1 && !I.touch0 && (I.touch0 = I.touch1, delete I.touch1), I.touch0) I.touch0[1] = this.__zoom.invert(I.touch0[0]);
      else if (I.end(), I.taps === 2 && (T = at(T, this), Math.hypot(d[0] - T[0], d[1] - T[1]) < _)) {
        var R = We(this).on("dblclick.zoom");
        R && R.apply(this, arguments);
      }
    }
  }
  return h.wheelDelta = function(k) {
    return arguments.length ? (r = typeof k == "function" ? k : xi(+k), h) : r;
  }, h.filter = function(k) {
    return arguments.length ? (e = typeof k == "function" ? k : xi(!!k), h) : e;
  }, h.touchable = function(k) {
    return arguments.length ? (o = typeof k == "function" ? k : xi(!!k), h) : o;
  }, h.extent = function(k) {
    return arguments.length ? (t = typeof k == "function" ? k : xi([[+k[0][0], +k[0][1]], [+k[1][0], +k[1][1]]]), h) : t;
  }, h.scaleExtent = function(k) {
    return arguments.length ? (i[0] = +k[0], i[1] = +k[1], h) : [i[0], i[1]];
  }, h.translateExtent = function(k) {
    return arguments.length ? (l[0][0] = +k[0][0], l[1][0] = +k[1][0], l[0][1] = +k[0][1], l[1][1] = +k[1][1], h) : [[l[0][0], l[0][1]], [l[1][0], l[1][1]]];
  }, h.constrain = function(k) {
    return arguments.length ? (n = k, h) : n;
  }, h.duration = function(k) {
    return arguments.length ? (s = +k, h) : s;
  }, h.interpolate = function(k) {
    return arguments.length ? (a = k, h) : a;
  }, h.on = function() {
    var k = u.on.apply(u, arguments);
    return k === u ? h : k;
  }, h.clickDistance = function(k) {
    return arguments.length ? (w = (k = +k) * k, h) : Math.sqrt(w);
  }, h.tapDistance = function(k) {
    return arguments.length ? (_ = +k, h) : _;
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
var Ir;
(function(e) {
  e.Strict = "strict", e.Loose = "loose";
})(Ir || (Ir = {}));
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
const nd = {
  [Q.Left]: Q.Right,
  [Q.Right]: Q.Left,
  [Q.Top]: Q.Bottom,
  [Q.Bottom]: Q.Top
}, Yg = (e) => !!e && typeof e == "object" && "id" in e && "source" in e && "target" in e, Mk = (e) => !!e && typeof e == "object" && "id" in e && "position" in e && !("source" in e) && !("target" in e), lc = (e) => !!e && typeof e == "object" && "id" in e && "internals" in e && !("source" in e) && !("target" in e), Qo = (e, t = [0, 0]) => {
  const { width: n, height: r } = vt(e), o = e.origin ?? t, i = n * o[0], l = r * o[1];
  return {
    x: e.position.x - i,
    y: e.position.y - l
  };
}, zk = (e, t = { nodeOrigin: [0, 0] }) => {
  if (e.length === 0)
    return { x: 0, y: 0, width: 0, height: 0 };
  let n = !1;
  const r = e.reduce((o, i) => {
    const l = typeof i == "string";
    let s = !t.nodeLookup && !l ? i : void 0;
    return t.nodeLookup && (s = l ? t.nodeLookup.get(i) : lc(i) ? i : t.nodeLookup.get(i.id)), s ? (n = !0, Xl(o, _l(s, t.nodeOrigin))) : o;
  }, { x: 1 / 0, y: 1 / 0, x2: -1 / 0, y2: -1 / 0 });
  return n ? Ql(r) : { x: 0, y: 0, width: 0, height: 0 };
}, Go = (e, t = {}) => {
  let n = { x: 1 / 0, y: 1 / 0, x2: -1 / 0, y2: -1 / 0 }, r = !1;
  return e.forEach((o) => {
    (t.filter === void 0 || t.filter(o)) && (n = Xl(n, _l(o)), r = !0);
  }), r ? Ql(n) : { x: 0, y: 0, width: 0, height: 0 };
}, sc = (e, t, [n, r, o] = [0, 0, 1], i = !1, l = !1) => {
  const s = (t.x - n) / o, a = (t.y - r) / o, u = t.width / o, f = t.height / o, d = [];
  for (const c of e.values()) {
    const { measured: g, selectable: y = !0, hidden: w = !1 } = c;
    if (l && !y || w)
      continue;
    const _ = g.width ?? c.width ?? c.initialWidth ?? 0, h = g.height ?? c.height ?? c.initialHeight ?? 0, { x: m, y: p } = c.internals.positionAbsolute, v = Kg(s, a, u, f, m, p, _, h), C = _ * h, x = i && v > 0;
    (!c.internals.handleBounds || x || v >= C || c.dragging) && d.push(c);
  }
  return d;
}, Pk = (e, t) => {
  const n = /* @__PURE__ */ new Set();
  return e.forEach((r) => {
    n.add(r.id);
  }), t.filter((r) => n.has(r.source) || n.has(r.target));
};
function bk(e, t) {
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
async function Ik({ nodes: e, width: t, height: n, panZoom: r, minZoom: o, maxZoom: i }, l) {
  if (e.size === 0)
    return !0;
  const s = bk(e, l), a = Go(s), u = uc(a, t, n, (l == null ? void 0 : l.minZoom) ?? o, (l == null ? void 0 : l.maxZoom) ?? i, (l == null ? void 0 : l.padding) ?? 0.1);
  return await r.setViewport(u, {
    duration: l == null ? void 0 : l.duration,
    ease: l == null ? void 0 : l.ease,
    interpolate: l == null ? void 0 : l.interpolate
  }), !0;
}
function Xg({ nodeId: e, nextPosition: t, nodeLookup: n, nodeOrigin: r = [0, 0], nodeExtent: o, onError: i }) {
  const l = n.get(e), s = l.parentId ? n.get(l.parentId) : void 0, { x: a, y: u } = s ? s.internals.positionAbsolute : { x: 0, y: 0 }, f = l.origin ?? r;
  let d = l.extent || o;
  if (l.extent === "parent" && !l.expandParent)
    if (!s)
      i == null || i("005", mt.error005());
    else {
      const { width: g, height: y } = vt(s);
      g && y && (d = [
        [a, u],
        [a + g, u + y]
      ]);
    }
  else s && Un(l.extent) && (d = [
    [l.extent[0][0] + a, l.extent[0][1] + u],
    [l.extent[1][0] + a, l.extent[1][1] + u]
  ]);
  const c = Un(d) ? Wn(t, d, l.measured) : t;
  return (l.measured.width === void 0 || l.measured.height === void 0) && (i == null || i("015", mt.error015())), {
    position: {
      x: c.x - a + (l.measured.width ?? 0) * f[0],
      y: c.y - u + (l.measured.height ?? 0) * f[1]
    },
    positionAbsolute: c
  };
}
async function Tk({ nodesToRemove: e = [], edgesToRemove: t = [], nodes: n, edges: r, onBeforeDelete: o }) {
  const i = new Set(e.map((c) => c.id)), l = [];
  for (const c of n) {
    if (c.deletable === !1)
      continue;
    const g = i.has(c.id), y = !g && c.parentId && l.find((w) => w.id === c.parentId);
    (g || y) && l.push(c);
  }
  const s = new Set(t.map((c) => c.id)), a = r.filter((c) => c.deletable !== !1), f = Pk(l, a);
  for (const c of a)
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
const Tr = (e, t = 0, n = 1) => Math.min(Math.max(e, t), n), Wn = (e = { x: 0, y: 0 }, t, n) => ({
  x: Tr(e.x, t[0][0], t[1][0] - ((n == null ? void 0 : n.width) ?? 0)),
  y: Tr(e.y, t[0][1], t[1][1] - ((n == null ? void 0 : n.height) ?? 0))
});
function Qg(e, t, n) {
  const { width: r, height: o } = vt(n), { x: i, y: l } = n.internals.positionAbsolute;
  return Wn(e, [
    [i, l],
    [i + r, l + o]
  ], t);
}
const rd = (e, t, n) => e < t ? Tr(Math.abs(e - t), 1, t) / t : e > n ? -Tr(Math.abs(e - n), 1, t) / t : 0, ac = (e, t, n = 15, r = 40) => {
  const o = rd(e.x, r, t.width - r) * n, i = rd(e.y, r, t.height - r) * n;
  return [o, i];
}, Xl = (e, t) => ({
  x: Math.min(e.x, t.x),
  y: Math.min(e.y, t.y),
  x2: Math.max(e.x2, t.x2),
  y2: Math.max(e.y2, t.y2)
}), Ya = ({ x: e, y: t, width: n, height: r }) => ({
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
  const { x: n, y: r } = lc(e) ? e.internals.positionAbsolute : Qo(e, t);
  return {
    x: n,
    y: r,
    width: ((o = e.measured) == null ? void 0 : o.width) ?? e.width ?? e.initialWidth ?? 0,
    height: ((i = e.measured) == null ? void 0 : i.height) ?? e.height ?? e.initialHeight ?? 0
  };
}, _l = (e, t = [0, 0]) => {
  var o, i;
  const { x: n, y: r } = lc(e) ? e.internals.positionAbsolute : Qo(e, t);
  return {
    x: n,
    y: r,
    x2: n + (((o = e.measured) == null ? void 0 : o.width) ?? e.width ?? e.initialWidth ?? 0),
    y2: r + (((i = e.measured) == null ? void 0 : i.height) ?? e.height ?? e.initialHeight ?? 0)
  };
}, Gg = (e, t) => Ql(Xl(Ya(e), Ya(t))), Kg = (e, t, n, r, o, i, l, s) => {
  const a = Math.max(0, Math.min(e + n, o + l) - Math.max(e, o)), u = Math.max(0, Math.min(t + r, i + s) - Math.max(t, i));
  return Math.ceil(a * u);
}, kl = (e, t) => Kg(e.x, e.y, e.width, e.height, t.x, t.y, t.width, t.height), od = (e) => ft(e.width) && ft(e.height) && ft(e.x) && ft(e.y), ft = (e) => !isNaN(e) && isFinite(e), Zg = (e, t) => (n, r) => {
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
function $k(e, t, n) {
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
function Lk(e, t, n, r, o, i) {
  const { x: l, y: s } = $r(e, [t, n, r]), { x: a, y: u } = $r({ x: e.x + e.width, y: e.y + e.height }, [t, n, r]), f = o - a, d = i - u;
  return {
    left: Math.floor(l),
    top: Math.floor(s),
    right: Math.floor(f),
    bottom: Math.floor(d)
  };
}
const uc = (e, t, n, r, o, i) => {
  const l = $k(i, t, n), s = (t - l.x) / e.width, a = (n - l.y) / e.height, u = Math.min(s, a), f = Tr(u, r, o), d = e.x + e.width / 2, c = e.y + e.height / 2, g = t / 2 - d * f, y = n / 2 - c * f, w = Lk(e, g, y, f, t, n), _ = {
    left: Math.min(w.left - l.left, 0),
    top: Math.min(w.top - l.top, 0),
    right: Math.min(w.right - l.right, 0),
    bottom: Math.min(w.bottom - l.bottom, 0)
  };
  return {
    x: g - _.left + _.right,
    y: y - _.top + _.bottom,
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
function id(e, t) {
  if (e.size !== t.size)
    return !1;
  for (const n of e)
    if (!t.has(n))
      return !1;
  return !0;
}
function Ak() {
  let e, t;
  return { promise: new Promise((r, o) => {
    e = r, t = o;
  }), resolve: e, reject: t };
}
function Dk(e) {
  return { ...Wg, ...e || {} };
}
function e0(e) {
  return e === null ? null : e ? "valid" : "invalid";
}
function po(e, { snapGrid: t = [0, 0], snapToGrid: n = !1, transform: r, containerBounds: o }) {
  const { x: i, y: l } = dt(e), s = Zo({ x: i - ((o == null ? void 0 : o.left) ?? 0), y: l - ((o == null ? void 0 : o.top) ?? 0) }, r), { x: a, y: u } = n ? Ko(s, t) : s;
  return {
    xSnapped: a,
    ySnapped: u,
    ...s
  };
}
const cc = (e) => ({
  width: e.offsetWidth,
  height: e.offsetHeight
}), t0 = (e) => {
  var t;
  return ((t = e == null ? void 0 : e.getRootNode) == null ? void 0 : t.call(e)) || (window == null ? void 0 : window.document);
}, Rk = ["INPUT", "SELECT", "TEXTAREA"];
function n0(e) {
  var r, o;
  const t = ((o = (r = e.composedPath) == null ? void 0 : r.call(e)) == null ? void 0 : o[0]) || e.target;
  return (t == null ? void 0 : t.nodeType) !== 1 ? !1 : Rk.includes(t.nodeName) || t.hasAttribute("contenteditable") || !!t.closest(".nokey");
}
const r0 = (e) => "clientX" in e, dt = (e, t) => {
  var i, l;
  const n = r0(e), r = n ? e.clientX : (i = e.touches) == null ? void 0 : i[0].clientX, o = n ? e.clientY : (l = e.touches) == null ? void 0 : l[0].clientY;
  return {
    x: r - ((t == null ? void 0 : t.left) ?? 0),
    y: o - ((t == null ? void 0 : t.top) ?? 0)
  };
}, ld = (e, t, n, r, o) => {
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
      ...cc(l)
    };
  });
};
function o0({ sourceX: e, sourceY: t, targetX: n, targetY: r, sourceControlX: o, sourceControlY: i, targetControlX: l, targetControlY: s }) {
  const a = e * 0.125 + o * 0.375 + l * 0.375 + n * 0.125, u = t * 0.125 + i * 0.375 + s * 0.375 + r * 0.125, f = Math.abs(a - e), d = Math.abs(u - t);
  return [a, u, f, d];
}
function _i(e, t) {
  return e >= 0 ? 0.5 * e : t * 25 * Math.sqrt(-e);
}
function sd({ pos: e, x1: t, y1: n, x2: r, y2: o, c: i }) {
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
  const [s, a] = sd({
    pos: n,
    x1: e,
    y1: t,
    x2: r,
    y2: o,
    c: l
  }), [u, f] = sd({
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
    sourceControlY: a,
    targetControlX: u,
    targetControlY: f
  });
  return [
    `M${e},${t} C${s},${a} ${u},${f} ${r},${o}`,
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
function Ok({ sourceNode: e, targetNode: t, selected: n = !1, zIndex: r = 0, elevateOnSelect: o = !1, zIndexMode: i = "basic" }) {
  if (i === "manual")
    return r;
  const l = o && n ? r + 1e3 : r, s = Math.max(e.parentId || o && e.selected ? e.internals.z : 0, t.parentId || o && t.selected ? t.internals.z : 0);
  return l + s;
}
function jk({ sourceNode: e, targetNode: t, width: n, height: r, transform: o }) {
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
const Hk = ({ source: e, sourceHandle: t, target: n, targetHandle: r }) => `xy-edge__${e}${t || ""}-${n}${r || ""}`, Fk = (e, t) => t.some((n) => n.source === e.source && n.target === e.target && (n.sourceHandle === e.sourceHandle || !n.sourceHandle && !e.sourceHandle) && (n.targetHandle === e.targetHandle || !n.targetHandle && !e.targetHandle)), Vk = (e, t, n = {}) => {
  var i;
  if (!e.source || !e.target)
    return (i = n.onError) == null || i.call(n, "006", mt.error006()), t;
  const r = n.getEdgeId || Hk;
  let o;
  return Yg(e) ? o = { ...e } : o = {
    ...e,
    id: r(e)
  }, Fk(o, t) ? t : (o.sourceHandle === null && delete o.sourceHandle, o.targetHandle === null && delete o.targetHandle, t.concat(o));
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
const ad = {
  [Q.Left]: { x: -1, y: 0 },
  [Q.Right]: { x: 1, y: 0 },
  [Q.Top]: { x: 0, y: -1 },
  [Q.Bottom]: { x: 0, y: 1 }
}, Bk = ({ source: e, sourcePosition: t = Q.Bottom, target: n }) => t === Q.Left || t === Q.Right ? e.x < n.x ? { x: 1, y: 0 } : { x: -1, y: 0 } : e.y < n.y ? { x: 0, y: 1 } : { x: 0, y: -1 }, ud = (e, t) => Math.sqrt(Math.pow(t.x - e.x, 2) + Math.pow(t.y - e.y, 2)), Wk = (e, t, n) => e.x === t.x && t.x === n.x && (t.y - e.y) * (n.y - t.y) >= 0 || e.y === t.y && t.y === n.y && (t.x - e.x) * (n.x - t.x) >= 0;
function Uk({ source: e, sourcePosition: t = Q.Bottom, target: n, targetPosition: r = Q.Top, center: o, offset: i, stepPosition: l }) {
  const s = ad[t], a = ad[r], u = { x: e.x + s.x * i, y: e.y + s.y * i }, f = { x: n.x + a.x * i, y: n.y + a.y * i }, d = Bk({
    source: u,
    sourcePosition: t,
    target: f
  }), c = d.x !== 0 ? "x" : "y", g = d[c];
  let y = [], w, _;
  const h = { x: 0, y: 0 }, m = { x: 0, y: 0 }, [, , p, v] = l0({
    sourceX: e.x,
    sourceY: e.y,
    targetX: n.x,
    targetY: n.y
  });
  if (s[c] * a[c] === -1) {
    c === "x" ? (w = o.x ?? u.x + (f.x - u.x) * l, _ = o.y ?? (u.y + f.y) / 2) : (w = o.x ?? (u.x + f.x) / 2, _ = o.y ?? u.y + (f.y - u.y) * l);
    const E = [
      { x: w, y: u.y },
      { x: w, y: f.y }
    ], z = [
      { x: u.x, y: _ },
      { x: f.x, y: _ }
    ];
    s[c] === g ? y = c === "x" ? E : z : y = c === "x" ? z : E;
  } else {
    const E = [{ x: u.x, y: f.y }], z = [{ x: f.x, y: u.y }];
    if (c === "x" ? y = s.x === g ? z : E : y = s.y === g ? E : z, t === r) {
      const k = Math.abs(e[c] - n[c]);
      if (k <= i) {
        const b = Math.min(i - 1, i - k);
        s[c] === g ? h[c] = (u[c] > e[c] ? -1 : 1) * b : m[c] = (f[c] > n[c] ? -1 : 1) * b;
      }
    }
    if (t !== r) {
      const k = c === "x" ? "y" : "x", b = s[c] === a[k], I = u[k] > f[k], $ = u[k] < f[k];
      (s[c] === 1 && (!b && I || b && $) || s[c] !== 1 && (!b && $ || b && I)) && (y = c === "x" ? E : z);
    }
    const L = { x: u.x + h.x, y: u.y + h.y }, A = { x: f.x + m.x, y: f.y + m.y }, F = Math.max(Math.abs(L.x - y[0].x), Math.abs(A.x - y[0].x)), O = Math.max(Math.abs(L.y - y[0].y), Math.abs(A.y - y[0].y));
    F >= O ? (w = (L.x + A.x) / 2, _ = y[0].y) : (w = y[0].x, _ = (L.y + A.y) / 2);
  }
  const C = { x: u.x + h.x, y: u.y + h.y }, x = { x: f.x + m.x, y: f.y + m.y }, S = [];
  for (const E of [e, C, ...y, x, n]) {
    const [z, L] = S.slice(-2);
    L && Wk(z, L, E) && S.pop(), S.push(E);
  }
  return [S, w, _, p, v];
}
function Yk(e, t, n, r) {
  const o = Math.min(ud(e, t) / 2, ud(t, n) / 2, r), { x: i, y: l } = t;
  if (e.x === i && i === n.x || e.y === l && l === n.y)
    return `L${i} ${l}`;
  if (e.y === l) {
    const u = e.x < n.x ? -1 : 1, f = e.y < n.y ? 1 : -1;
    return `L ${i + o * u},${l}Q ${i},${l} ${i},${l + o * f}`;
  }
  const s = e.x < n.x ? 1 : -1, a = e.y < n.y ? -1 : 1;
  return `L ${i},${l + o * a}Q ${i},${l} ${i + o * s},${l}`;
}
function Xa({ sourceX: e, sourceY: t, sourcePosition: n = Q.Bottom, targetX: r, targetY: o, targetPosition: i = Q.Top, borderRadius: l = 5, centerX: s, centerY: a, offset: u = 20, stepPosition: f = 0.5 }) {
  const [d, c, g, y, w] = Uk({
    source: { x: e, y: t },
    sourcePosition: n,
    target: { x: r, y: o },
    targetPosition: i,
    center: { x: s, y: a },
    offset: u,
    stepPosition: f
  });
  let _ = `M${d[0].x} ${d[0].y}`;
  for (let h = 1; h < d.length - 1; h++)
    _ += Yk(d[h - 1], d[h], d[h + 1], l);
  return _ += `L${d[d.length - 1].x} ${d[d.length - 1].y}`, [_, c, g, y, w];
}
function cd(e) {
  var t;
  return e && !!(e.internals.handleBounds || (t = e.handles) != null && t.length) && !!(e.measured.width || e.width || e.initialWidth);
}
function Xk(e) {
  var d;
  const { sourceNode: t, targetNode: n } = e;
  if (!cd(t) || !cd(n))
    return null;
  const r = t.internals.handleBounds || fd(t.handles), o = n.internals.handleBounds || fd(n.handles), i = dd((r == null ? void 0 : r.source) ?? [], e.sourceHandle), l = dd(
    // when connection type is loose we can define all handles as sources and connect source -> source
    e.connectionMode === Ir.Strict ? (o == null ? void 0 : o.target) ?? [] : ((o == null ? void 0 : o.target) ?? []).concat((o == null ? void 0 : o.source) ?? []),
    e.targetHandle
  );
  if (!i || !l)
    return (d = e.onError) == null || d.call(e, "008", mt.error008(i ? "target" : "source", {
      id: e.id,
      sourceHandle: e.sourceHandle,
      targetHandle: e.targetHandle
    })), null;
  const s = (i == null ? void 0 : i.position) || Q.Bottom, a = (l == null ? void 0 : l.position) || Q.Top, u = Yn(t, i, s), f = Yn(n, l, a);
  return {
    sourceX: u.x,
    sourceY: u.y,
    targetX: f.x,
    targetY: f.y,
    sourcePosition: s,
    targetPosition: a
  };
}
function fd(e) {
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
function dd(e, t) {
  return e && (t ? e.find((n) => n.id === t) : e[0]) || null;
}
function Qa(e, t) {
  return e ? typeof e == "string" ? e : `${t ? `${t}__` : ""}${Object.keys(e).sort().map((r) => `${r}=${e[r]}`).join("&")}` : "";
}
function Qk(e, { id: t, defaultColor: n, defaultMarkerStart: r, defaultMarkerEnd: o }) {
  const i = /* @__PURE__ */ new Set();
  return e.reduce((l, s) => ([s.markerStart || r, s.markerEnd || o].forEach((a) => {
    if (a && typeof a == "object") {
      const u = Qa(a, t);
      i.has(u) || (l.push({ id: u, color: a.color || n, ...a }), i.add(u));
    }
  }), l), []).sort((l, s) => l.id.localeCompare(s.id));
}
const a0 = 1e3, Gk = 10, fc = {
  nodeOrigin: [0, 0],
  nodeExtent: Do,
  elevateNodesOnSelect: !0,
  zIndexMode: "basic",
  defaults: {}
}, Kk = {
  ...fc,
  checkEquality: !0
};
function dc(e, t) {
  const n = { ...e };
  for (const r in t)
    t[r] !== void 0 && (n[r] = t[r]);
  return n;
}
function Zk(e, t, n) {
  const r = dc(fc, n);
  for (const o of e.values())
    if (o.parentId)
      pc(o, e, t, r);
    else {
      const i = Qo(o, r.nodeOrigin), l = Un(o.extent) ? o.extent : r.nodeExtent, s = Wn(i, l, vt(o));
      o.internals.positionAbsolute = s;
    }
}
function qk(e, t) {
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
function hc(e) {
  return e === "manual";
}
function Ga(e, t, n, r = {}) {
  var f, d;
  const o = dc(Kk, r), i = { i: 0 }, l = new Map(t), s = o != null && o.elevateNodesOnSelect && !hc(o.zIndexMode) ? a0 : 0;
  let a = e.length > 0, u = !1;
  t.clear(), n.clear();
  for (const c of e) {
    let g = l.get(c.id);
    if (o.checkEquality && c === (g == null ? void 0 : g.internals.userNode))
      t.set(c.id, g);
    else {
      const y = Qo(c, o.nodeOrigin), w = Un(c.extent) ? c.extent : o.nodeExtent, _ = Wn(y, w, vt(c));
      g = {
        ...o.defaults,
        ...c,
        measured: {
          width: (f = c.measured) == null ? void 0 : f.width,
          height: (d = c.measured) == null ? void 0 : d.height
        },
        internals: {
          positionAbsolute: _,
          // if user re-initializes the node or removes `measured` for whatever reason, we reset the handleBounds so that the node gets re-measured
          handleBounds: qk(c, g),
          z: u0(c, s, o.zIndexMode),
          userNode: c
        }
      }, t.set(c.id, g);
    }
    (g.measured === void 0 || g.measured.width === void 0 || g.measured.height === void 0) && !g.hidden && (a = !1), c.parentId && pc(g, t, n, r, i), u || (u = c.selected ?? !1);
  }
  return { nodesInitialized: a, hasSelectedNodes: u };
}
function Jk(e, t) {
  if (!e.parentId)
    return;
  const n = t.get(e.parentId);
  n ? n.set(e.id, e) : t.set(e.parentId, /* @__PURE__ */ new Map([[e.id, e]]));
}
function pc(e, t, n, r, o) {
  const { elevateNodesOnSelect: i, nodeOrigin: l, nodeExtent: s, zIndexMode: a } = dc(fc, r), u = e.parentId, f = t.get(u);
  if (!f) {
    console.warn(`Parent node ${u} not found. Please make sure that parent nodes are in front of their child nodes in the nodes array.`);
    return;
  }
  Jk(e, n), o && !f.parentId && f.internals.rootParentIndex === void 0 && a === "auto" && (f.internals.rootParentIndex = ++o.i, f.internals.z = f.internals.z + o.i * Gk), o && f.internals.rootParentIndex !== void 0 && (o.i = f.internals.rootParentIndex);
  const d = i && !hc(a) ? a0 : 0, { x: c, y: g, z: y } = eS(e, f, l, s, d, a), { positionAbsolute: w } = e.internals, _ = c !== w.x || g !== w.y;
  (_ || y !== e.internals.z) && t.set(e.id, {
    ...e,
    internals: {
      ...e.internals,
      positionAbsolute: _ ? { x: c, y: g } : w,
      z: y
    }
  });
}
function u0(e, t, n) {
  const r = ft(e.zIndex) ? e.zIndex : 0;
  return hc(n) ? r : r + (e.selected ? t : 0);
}
function eS(e, t, n, r, o, i) {
  const { x: l, y: s } = t.internals.positionAbsolute, a = vt(e), u = Qo(e, n), f = Un(e.extent) ? Wn(u, e.extent, a) : u;
  let d = Wn({ x: l + f.x, y: s + f.y }, r, a);
  e.extent === "parent" && (d = Qg(d, a, t));
  const c = u0(e, o, i), g = t.internals.z ?? 0;
  return {
    x: d.x,
    y: d.y,
    z: g >= c ? g + 1 : c
  };
}
function gc(e, t, n, r = [0, 0]) {
  var l;
  const o = [], i = /* @__PURE__ */ new Map();
  for (const s of e) {
    const a = t.get(s.parentId);
    if (!a)
      continue;
    const u = ((l = i.get(s.parentId)) == null ? void 0 : l.expandedRect) ?? Oo(a), f = Gg(u, s.rect);
    i.set(s.parentId, { expandedRect: f, parent: a });
  }
  return i.size > 0 && i.forEach(({ expandedRect: s, parent: a }, u) => {
    var p;
    const f = a.internals.positionAbsolute, d = vt(a), c = a.origin ?? r, g = s.x < f.x ? Math.round(Math.abs(f.x - s.x)) : 0, y = s.y < f.y ? Math.round(Math.abs(f.y - s.y)) : 0, w = Math.max(d.width, Math.round(s.width)), _ = Math.max(d.height, Math.round(s.height)), h = (w - d.width) * c[0], m = (_ - d.height) * c[1];
    (g > 0 || y > 0 || h || m) && (o.push({
      id: u,
      type: "position",
      position: {
        x: a.position.x - g + h,
        y: a.position.y - y + m
      }
    }), (p = n.get(u)) == null || p.forEach((v) => {
      e.some((C) => C.id === v.id) || o.push({
        id: v.id,
        type: "position",
        position: {
          x: v.position.x + g,
          y: v.position.y + y
        }
      });
    })), (d.width < s.width || d.height < s.height || g || y) && o.push({
      id: u,
      type: "dimensions",
      setAttributes: !0,
      dimensions: {
        width: w + (g ? c[0] * g - h : 0),
        height: _ + (y ? c[1] * y - m : 0)
      }
    });
  }), o;
}
function tS(e, t, n, r, o, i, l) {
  const s = r == null ? void 0 : r.querySelector(".xyflow__viewport");
  let a = !1;
  if (!s)
    return { changes: [], updatedInternals: a };
  const u = [], f = window.getComputedStyle(s), { m22: d } = new window.DOMMatrixReadOnly(f.transform), c = [];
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
      }), a = !0;
      continue;
    }
    const w = cc(g.nodeElement), _ = y.measured.width !== w.width || y.measured.height !== w.height;
    if (!!(w.width && w.height && (_ || !y.internals.handleBounds || g.force))) {
      const m = g.nodeElement.getBoundingClientRect(), p = Un(y.extent) ? y.extent : i;
      let { positionAbsolute: v } = y.internals;
      if (y.parentId && y.extent === "parent") {
        const x = t.get(y.parentId);
        x && (v = Qg(v, w, x));
      } else p && (v = Wn(v, p, w));
      const C = {
        ...y,
        measured: w,
        internals: {
          ...y.internals,
          positionAbsolute: v,
          handleBounds: {
            source: ld("source", g.nodeElement, m, d, y.id),
            target: ld("target", g.nodeElement, m, d, y.id)
          }
        }
      };
      t.set(y.id, C), y.parentId && pc(C, t, n, { nodeOrigin: o, zIndexMode: l }), a = !0, _ && (u.push({
        id: y.id,
        type: "dimensions",
        dimensions: w
      }), y.expandParent && y.parentId && c.push({
        id: y.id,
        parentId: y.parentId,
        rect: Oo(C, o)
      }));
    }
  }
  if (c.length > 0) {
    const g = gc(c, t, n, o);
    u.push(...g);
  }
  return { changes: u, updatedInternals: a };
}
async function nS({ delta: e, panZoom: t, transform: n, translateExtent: r, width: o, height: i }) {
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
function hd(e, t, n, r, o, i) {
  let l = o;
  const s = r.get(l) || /* @__PURE__ */ new Map();
  r.set(l, s.set(n, t)), l = `${o}-${e}`;
  const a = r.get(l) || /* @__PURE__ */ new Map();
  if (r.set(l, a.set(n, t)), i) {
    l = `${o}-${e}-${i}`;
    const u = r.get(l) || /* @__PURE__ */ new Map();
    r.set(l, u.set(n, t));
  }
}
function c0(e, t, n) {
  e.clear(), t.clear();
  for (const r of n) {
    const { source: o, target: i, sourceHandle: l = null, targetHandle: s = null } = r, a = { edgeId: r.id, source: o, target: i, sourceHandle: l, targetHandle: s }, u = `${o}-${l}--${i}-${s}`, f = `${i}-${s}--${o}-${l}`;
    hd("source", a, f, e, o, l), hd("target", a, u, e, i, s), t.set(r.id, r);
  }
}
function f0(e, t) {
  if (!e.parentId)
    return !1;
  const n = t.get(e.parentId);
  return n ? n.selected ? !0 : f0(n, t) : !1;
}
function pd(e, t, n) {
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
function rS(e, t, n, r, o) {
  const i = /* @__PURE__ */ new Map();
  for (const [l, s] of e)
    if ((o ? s.id === r : s.selected || s.id === r) && (o || !s.parentId || !f0(s, e)) && (s.draggable || t && typeof s.draggable > "u")) {
      const u = e.get(l);
      u && i.set(l, {
        id: l,
        position: u.position || { x: 0, y: 0 },
        distance: {
          x: n.x - u.internals.positionAbsolute.x,
          y: n.y - u.internals.positionAbsolute.y
        },
        extent: u.extent,
        parentId: u.parentId,
        origin: u.origin,
        expandParent: u.expandParent,
        internals: {
          positionAbsolute: u.internals.positionAbsolute || { x: 0, y: 0 }
        },
        measured: {
          width: u.measured.width ?? 0,
          height: u.measured.height ?? 0
        }
      });
    }
  return i;
}
function Os({ nodeId: e, dragItems: t, nodeLookup: n, dragging: r = !0 }) {
  var l, s, a;
  const o = [];
  for (const [u, f] of t) {
    const d = (l = n.get(u)) == null ? void 0 : l.internals.userNode;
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
      position: ((a = t.get(e)) == null ? void 0 : a.position) || i.position,
      dragging: r
    } : o[0],
    o
  ];
}
function oS({ dragItems: e, snapGrid: t, x: n, y: r }) {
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
function iS({ onNodeMouseDown: e, getStoreItems: t, onDragStart: n, onDrag: r, onDragStop: o }) {
  let i = { x: null, y: null }, l = 0, s = /* @__PURE__ */ new Map(), a = !1, u = { x: 0, y: 0 }, f = null, d = !1, c = null, g = !1, y = !1, w = null;
  function _({ noDragClassName: m, handleSelector: p, domNode: v, isSelectable: C, nodeId: x, nodeClickDistance: S = 0 }) {
    c = We(v);
    function E({ x: F, y: O }) {
      const { nodeLookup: k, nodeExtent: b, snapGrid: I, snapToGrid: $, nodeOrigin: M, onNodeDrag: N, onSelectionDrag: T, onError: R, updateNodePositions: H } = t();
      i = { x: F, y: O };
      let Y = !1;
      const B = s.size > 1, Z = B && b ? Ya(Go(s)) : null, ee = B && $ ? oS({
        dragItems: s,
        snapGrid: I,
        x: F,
        y: O
      }) : null;
      for (const [X, j] of s) {
        if (!k.has(X))
          continue;
        let W = { x: F - j.distance.x, y: O - j.distance.y };
        $ && (W = ee ? {
          x: Math.round(W.x + ee.x),
          y: Math.round(W.y + ee.y)
        } : Ko(W, I));
        let J = null;
        if (B && b && !j.extent && Z) {
          const { positionAbsolute: K } = j.internals, te = K.x - Z.x + b[0][0], ne = K.x + j.measured.width - Z.x2 + b[1][0], oe = K.y - Z.y + b[0][1], ae = K.y + j.measured.height - Z.y2 + b[1][1];
          J = [
            [te, oe],
            [ne, ae]
          ];
        }
        const { position: q, positionAbsolute: G } = Xg({
          nodeId: X,
          nextPosition: W,
          nodeLookup: k,
          nodeExtent: J || b,
          nodeOrigin: M,
          onError: R
        });
        Y = Y || j.position.x !== q.x || j.position.y !== q.y, j.position = q, j.internals.positionAbsolute = G;
      }
      if (y = y || Y, !!Y && (H(s, !0), w && (r || N || !x && T))) {
        const [X, j] = Os({
          nodeId: x,
          dragItems: s,
          nodeLookup: k
        });
        r == null || r(w, s, X, j), N == null || N(w, X, j), x || T == null || T(w, j);
      }
    }
    async function z() {
      if (!f)
        return;
      const { transform: F, panBy: O, autoPanSpeed: k, autoPanOnNodeDrag: b } = t();
      if (!b) {
        a = !1, cancelAnimationFrame(l);
        return;
      }
      const [I, $] = ac(u, f, k);
      (I !== 0 || $ !== 0) && (i.x = (i.x ?? 0) - I / F[2], i.y = (i.y ?? 0) - $ / F[2], await O({ x: I, y: $ }) && E(i)), l = requestAnimationFrame(z);
    }
    function L(F) {
      var Z, ee;
      const { nodeLookup: O, multiSelectionActive: k, nodesDraggable: b, transform: I, snapGrid: $, snapToGrid: M, selectNodesOnDrag: N, onNodeDragStart: T, onSelectionDragStart: R, unselectNodesAndEdges: H } = t();
      d = !0;
      const Y = !!x && !k && !((Z = O.get(x)) != null && Z.selected);
      (!N || !C) && !k && x && ((ee = O.get(x)) != null && ee.selected || H()), C && N && x && (e == null || e(x));
      const B = po(F.sourceEvent, { transform: I, snapGrid: $, snapToGrid: M, containerBounds: f });
      if (i = B, s = rS(O, b, B, x, Y), s.size > 0 && (n || T || !x && R)) {
        const [X, j] = Os({
          nodeId: x,
          dragItems: s,
          nodeLookup: O
        });
        n == null || n(F.sourceEvent, s, X, j), T == null || T(F.sourceEvent, X, j), x || R == null || R(F.sourceEvent, j);
      }
    }
    const A = yg().clickDistance(S).on("start", (F) => {
      const { domNode: O, nodeDragThreshold: k, transform: b, snapGrid: I, snapToGrid: $ } = t();
      f = (O == null ? void 0 : O.getBoundingClientRect()) || null, g = !1, y = !1, w = F.sourceEvent, k === 0 && L(F), i = po(F.sourceEvent, { transform: b, snapGrid: I, snapToGrid: $, containerBounds: f }), u = dt(F.sourceEvent, f);
    }).on("drag", (F) => {
      const { autoPanOnNodeDrag: O, transform: k, snapGrid: b, snapToGrid: I, nodeDragThreshold: $, nodeLookup: M } = t(), N = po(F.sourceEvent, { transform: k, snapGrid: b, snapToGrid: I, containerBounds: f });
      if (w = F.sourceEvent, (F.sourceEvent.type === "touchmove" && F.sourceEvent.touches.length > 1 || // if user deletes a node while dragging, we need to abort the drag to prevent errors
      x && !M.has(x)) && (g = !0), !g) {
        if (!a && O && d && (a = !0, z()), !d) {
          const T = dt(F.sourceEvent, f), R = T.x - u.x, H = T.y - u.y;
          Math.sqrt(R * R + H * H) > $ && L(F);
        }
        (i.x !== N.xSnapped || i.y !== N.ySnapped) && s && d && (u = dt(F.sourceEvent, f), E(N));
      }
    }).on("end", (F) => {
      if (!d || g) {
        g && s.size > 0 && t().updateNodePositions(s, !1);
        return;
      }
      if (a = !1, d = !1, cancelAnimationFrame(l), s.size > 0) {
        const { nodeLookup: O, updateNodePositions: k, onNodeDragStop: b, onSelectionDragStop: I } = t();
        if (y && (k(s, !1), y = !1), o || b || !x && I) {
          const [$, M] = Os({
            nodeId: x,
            dragItems: s,
            nodeLookup: O,
            dragging: !1
          });
          o == null || o(F.sourceEvent, s, $, M), b == null || b(F.sourceEvent, $, M), x || I == null || I(F.sourceEvent, M);
        }
      }
    }).filter((F) => {
      const O = F.target;
      return !F.button && (!m || !pd(O, `.${m}`, v)) && (!p || pd(O, p, v));
    });
    c.call(A);
  }
  function h() {
    c == null || c.on(".drag", null);
  }
  return {
    update: _,
    destroy: h
  };
}
function lS(e, t, n) {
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
const sS = 250;
function aS(e, t, n, r) {
  var s, a;
  let o = [], i = 1 / 0;
  const l = lS(e, n, t + sS);
  for (const u of l) {
    const f = [...((s = u.internals.handleBounds) == null ? void 0 : s.source) ?? [], ...((a = u.internals.handleBounds) == null ? void 0 : a.target) ?? []];
    for (const d of f) {
      if (r.nodeId === d.nodeId && r.type === d.type && r.id === d.id)
        continue;
      const { x: c, y: g } = Yn(u, d, d.position, !0), y = Math.sqrt(Math.pow(c - e.x, 2) + Math.pow(g - e.y, 2));
      y > t || (y < i ? (o = [{ ...d, x: c, y: g }], i = y) : y === i && o.push({ ...d, x: c, y: g }));
    }
  }
  if (!o.length)
    return null;
  if (o.length > 1) {
    const u = r.type === "source" ? "target" : "source";
    return o.find((f) => f.type === u) ?? o[0];
  }
  return o[0];
}
function d0(e, t, n, r, o, i = !1) {
  var u, f, d;
  const l = r.get(e);
  if (!l)
    return null;
  const s = o === "strict" ? (u = l.internals.handleBounds) == null ? void 0 : u[t] : [...((f = l.internals.handleBounds) == null ? void 0 : f.source) ?? [], ...((d = l.internals.handleBounds) == null ? void 0 : d.target) ?? []], a = (n ? s == null ? void 0 : s.find((c) => c.id === n) : s == null ? void 0 : s[0]) ?? null;
  return a && i ? { ...a, ...Yn(l, a, a.position, !0) } : a;
}
function h0(e, t) {
  return e || (t != null && t.classList.contains("target") ? "target" : t != null && t.classList.contains("source") ? "source" : null);
}
function uS(e, t) {
  let n = null;
  return t ? n = !0 : e && !t && (n = !1), n;
}
const p0 = () => !0;
function cS(e, { connectionMode: t, connectionRadius: n, handleId: r, nodeId: o, edgeUpdaterType: i, isTarget: l, domNode: s, nodeLookup: a, lib: u, autoPanOnConnect: f, flowId: d, panBy: c, cancelConnection: g, onConnectStart: y, onConnect: w, onConnectEnd: _, isValidConnection: h = p0, onReconnectEnd: m, updateConnection: p, getTransform: v, getFromHandle: C, autoPanSpeed: x, dragThreshold: S = 1, handleDomNode: E }) {
  const z = t0(e.target);
  let L = 0, A;
  const { x: F, y: O } = dt(e), k = h0(i, E), b = s == null ? void 0 : s.getBoundingClientRect();
  let I = !1;
  if (!b || !k)
    return;
  const $ = d0(o, k, r, a, t);
  if (!$)
    return;
  let M = dt(e, b), N = !1, T = null, R = !1, H = null;
  function Y() {
    if (!f || !b)
      return;
    const [q, G] = ac(M, b, x);
    c({ x: q, y: G }), L = requestAnimationFrame(Y);
  }
  const B = {
    ...$,
    nodeId: o,
    type: k,
    position: $.position
  }, Z = a.get(o);
  let X = {
    inProgress: !0,
    isValid: null,
    from: Yn(Z, B, Q.Left, !0),
    fromHandle: B,
    fromPosition: B.position,
    fromNode: Z,
    to: M,
    toHandle: null,
    toPosition: nd[B.position],
    toNode: null,
    pointer: M
  };
  function j() {
    I = !0, p(X), y == null || y(e, { nodeId: o, handleId: r, handleType: k });
  }
  S === 0 && j();
  function W(q) {
    if (!I) {
      const { x: ae, y: Ze } = dt(q), wt = ae - F, xt = Ze - O;
      if (!(wt * wt + xt * xt > S * S))
        return;
      j();
    }
    if (!C() || !B) {
      J(q);
      return;
    }
    const G = v();
    M = dt(q, b), A = aS(Zo(M, G, !1, [1, 1]), n, a, B), N || (Y(), N = !0);
    const K = g0(q, {
      handle: A,
      connectionMode: t,
      fromNodeId: o,
      fromHandleId: r,
      fromType: l ? "target" : "source",
      isValidConnection: h,
      doc: z,
      lib: u,
      flowId: d,
      nodeLookup: a
    });
    H = K.handleDomNode, T = K.connection, R = uS(!!A, K.isValid);
    const te = a.get(o), ne = te ? Yn(te, B, Q.Left, !0) : X.from, oe = {
      ...X,
      from: ne,
      isValid: R,
      to: K.toHandle && R ? $r({ x: K.toHandle.x, y: K.toHandle.y }, G) : M,
      toHandle: K.toHandle,
      toPosition: R && K.toHandle ? K.toHandle.position : nd[B.position],
      toNode: K.toHandle ? a.get(K.toHandle.nodeId) : null,
      pointer: M
    };
    p(oe), X = oe;
  }
  function J(q) {
    if (!("touches" in q && q.touches.length > 0)) {
      if (I) {
        (A || H) && T && R && (w == null || w(T));
        const { inProgress: G, ...K } = X, te = {
          ...K,
          toPosition: X.toHandle ? X.toPosition : null
        };
        _ == null || _(q, te), i && (m == null || m(q, te));
      }
      g(), cancelAnimationFrame(L), N = !1, R = !1, T = null, H = null, z.removeEventListener("mousemove", W), z.removeEventListener("mouseup", J), z.removeEventListener("touchmove", W), z.removeEventListener("touchend", J);
    }
  }
  z.addEventListener("mousemove", W), z.addEventListener("mouseup", J), z.addEventListener("touchmove", W), z.addEventListener("touchend", J);
}
function g0(e, { handle: t, connectionMode: n, fromNodeId: r, fromHandleId: o, fromType: i, doc: l, lib: s, flowId: a, isValidConnection: u = p0, nodeLookup: f }) {
  const d = i === "target", c = t ? l.querySelector(`.${s}-flow__handle[data-id="${a}-${t == null ? void 0 : t.nodeId}-${t == null ? void 0 : t.id}-${t == null ? void 0 : t.type}"]`) : null, { x: g, y } = dt(e), w = l.elementFromPoint(g, y), _ = w != null && w.classList.contains(`${s}-flow__handle`) ? w : c, h = {
    handleDomNode: _,
    isValid: !1,
    connection: null,
    toHandle: null
  };
  if (_) {
    const m = h0(void 0, _), p = _.getAttribute("data-nodeid"), v = _.getAttribute("data-handleid"), C = _.classList.contains("connectable"), x = _.classList.contains("connectableend");
    if (!p || !m)
      return h;
    const S = {
      source: d ? p : r,
      sourceHandle: d ? v : o,
      target: d ? r : p,
      targetHandle: d ? o : v
    };
    h.connection = S;
    const z = C && x && (n === Ir.Strict ? d && m === "source" || !d && m === "target" : p !== r || v !== o);
    h.isValid = z && u(S), h.toHandle = d0(p, m, v, f, n, !0);
  }
  return h;
}
const Ka = {
  onPointerDown: cS,
  isValid: g0
};
function fS({ domNode: e, panZoom: t, getTransform: n, getViewScale: r }) {
  const o = We(e);
  function i({ translateExtent: s, width: a, height: u, zoomStep: f = 1, pannable: d = !0, zoomable: c = !0, inversePan: g = !1 }) {
    const y = (p) => {
      if (p.sourceEvent.type !== "wheel" || !t)
        return;
      const v = n(), C = p.sourceEvent.ctrlKey && jo() ? 10 : 1, x = -p.sourceEvent.deltaY * (p.sourceEvent.deltaMode === 1 ? 0.05 : p.sourceEvent.deltaMode ? 1 : 2e-3) * f, S = v[2] * Math.pow(2, x * C);
      t.scaleTo(S);
    };
    let w = [0, 0];
    const _ = (p) => {
      (p.sourceEvent.type === "mousedown" || p.sourceEvent.type === "touchstart") && (w = [
        p.sourceEvent.clientX ?? p.sourceEvent.touches[0].clientX,
        p.sourceEvent.clientY ?? p.sourceEvent.touches[0].clientY
      ]);
    }, h = (p) => {
      const v = n();
      if (p.sourceEvent.type !== "mousemove" && p.sourceEvent.type !== "touchmove" || !t)
        return;
      const C = [
        p.sourceEvent.clientX ?? p.sourceEvent.touches[0].clientX,
        p.sourceEvent.clientY ?? p.sourceEvent.touches[0].clientY
      ], x = [C[0] - w[0], C[1] - w[1]];
      w = C;
      const S = r() * Math.max(v[2], Math.log(v[2])) * (g ? -1 : 1), E = {
        x: v[0] - x[0] * S,
        y: v[1] - x[1] * S
      }, z = [
        [0, 0],
        [a, u]
      ];
      t.setViewportConstrained({
        x: E.x,
        y: E.y,
        zoom: v[2]
      }, z, s);
    }, m = Vg().on("start", _).on("zoom", d ? h : null).on("zoom.wheel", c ? y : null);
    o.call(m, {});
  }
  function l() {
    o.on("zoom", null);
  }
  return {
    update: i,
    destroy: l,
    pointer: at
  };
}
const Gl = (e) => ({
  x: e.x,
  y: e.y,
  zoom: e.k
}), js = ({ x: e, y: t, zoom: n }) => Yl.translate(e, t).scale(n), qt = (e, t) => e.target.closest(`.${t}`), m0 = (e, t) => t === 2 && Array.isArray(e) && e.includes(2), dS = (e) => ((e *= 2) <= 1 ? e * e * e : (e -= 2) * e * e + 2) / 2, Hs = (e, t = 0, n = dS, r = () => {
}) => {
  const o = typeof t == "number" && t > 0;
  return o || r(), o ? e.transition().duration(t).ease(n).on("end", r) : e;
}, y0 = (e) => {
  const t = e.ctrlKey && jo() ? 10 : 1;
  return -e.deltaY * (e.deltaMode === 1 ? 0.05 : e.deltaMode ? 1 : 2e-3) * t;
};
function hS({ zoomPanValues: e, noWheelClassName: t, d3Selection: n, d3Zoom: r, panOnScrollMode: o, panOnScrollSpeed: i, zoomOnPinch: l, onPanZoomStart: s, onPanZoom: a, onPanZoomEnd: u }) {
  return (f) => {
    if (qt(f, t))
      return f.ctrlKey && f.preventDefault(), !1;
    f.preventDefault(), f.stopImmediatePropagation();
    const d = n.property("__zoom").k || 1;
    if (f.ctrlKey && l) {
      const _ = at(f), h = y0(f), m = d * Math.pow(2, h);
      r.scaleTo(n, m, _, f);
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
    clearTimeout(e.panScrollTimeout), e.isPanScrolling ? a == null || a(f, w) : (e.isPanScrolling = !0, s == null || s(f, w)), e.panScrollTimeout = setTimeout(() => {
      u == null || u(f, w), e.isPanScrolling = !1;
    }, 150);
  };
}
function pS({ noWheelClassName: e, preventScrolling: t, d3ZoomHandler: n }) {
  return function(r, o) {
    const i = r.type === "wheel", l = !t && i && !r.ctrlKey, s = qt(r, e);
    if (r.ctrlKey && i && s && r.preventDefault(), l || s)
      return null;
    r.preventDefault(), n.call(this, r, o);
  };
}
function gS({ zoomPanValues: e, onDraggingChange: t, onPanZoomStart: n }) {
  return (r) => {
    var i, l, s;
    if ((i = r.sourceEvent) != null && i.internal)
      return;
    const o = Gl(r.transform);
    e.mouseButton = ((l = r.sourceEvent) == null ? void 0 : l.button) || 0, e.isZoomingOrPanning = !0, e.prevViewport = o, ((s = r.sourceEvent) == null ? void 0 : s.type) === "mousedown" && t(!0), n && (n == null || n(r.sourceEvent, o));
  };
}
function mS({ zoomPanValues: e, panOnDrag: t, onPaneContextMenu: n, onTransformChange: r, onPanZoom: o }) {
  return (i) => {
    var l, s;
    e.usedRightMouseButton = !!(n && m0(t, e.mouseButton ?? 0)), (l = i.sourceEvent) != null && l.sync || r([i.transform.x, i.transform.y, i.transform.k]), o && !((s = i.sourceEvent) != null && s.internal) && (o == null || o(i.sourceEvent, Gl(i.transform)));
  };
}
function yS({ zoomPanValues: e, panOnDrag: t, panOnScroll: n, onDraggingChange: r, onPanZoomEnd: o, onPaneContextMenu: i }) {
  return (l) => {
    var s;
    if (!((s = l.sourceEvent) != null && s.internal) && (e.isZoomingOrPanning = !1, i && m0(t, e.mouseButton ?? 0) && !e.usedRightMouseButton && l.sourceEvent && i(l.sourceEvent), e.usedRightMouseButton = !1, r(!1), o)) {
      const a = Gl(l.transform);
      e.prevViewport = a, clearTimeout(e.timerId), e.timerId = setTimeout(
        () => {
          o == null || o(l.sourceEvent, a);
        },
        // we need a setTimeout for panOnScroll to suppress multiple end events fired during scroll
        n ? 150 : 0
      );
    }
  };
}
function vS({ panActivationKeyPressed: e, zoomActivationKeyPressed: t, zoomOnScroll: n, zoomOnPinch: r, panOnDrag: o, panOnScroll: i, zoomOnDoubleClick: l, userSelectionActive: s, noWheelClassName: a, noPanClassName: u, lib: f, connectionInProgress: d }) {
  return (c) => {
    var h;
    const g = t || n, y = r && c.ctrlKey, w = c.type === "wheel";
    if (c.button === 1 && c.type === "mousedown" && (qt(c, `${f}-flow__node`) || qt(c, `${f}-flow__edge`) || qt(c, `${f}-flow__selection`) || qt(c, `${f}-flow__nodesselection`)))
      return !0;
    if (!o && !g && !i && !l && !r || s || d && !w || qt(c, a) && w || qt(c, u) && (!w || i && w && !t) || !r && c.ctrlKey && w)
      return !1;
    if (!r && c.type === "touchstart" && ((h = c.touches) == null ? void 0 : h.length) > 1)
      return c.preventDefault(), !1;
    if (!g && !i && !y && w || !o && (c.type === "mousedown" || c.type === "touchstart") || Array.isArray(o) && !o.includes(c.button) && c.type === "mousedown")
      return !1;
    const _ = Array.isArray(o) && o.includes(c.button) || !c.button || c.button <= 1;
    return (!c.ctrlKey || w || e) && _;
  };
}
function wS({ domNode: e, minZoom: t, maxZoom: n, translateExtent: r, viewport: o, onPanZoom: i, onPanZoomStart: l, onPanZoomEnd: s, onDraggingChange: a }) {
  const u = {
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
    const k = O[0];
    k != null && k.contentRect && (d = [
      [0, 0],
      [k.contentRect.width, k.contentRect.height]
    ]);
  }) : null;
  c == null || c.observe(e);
  const g = Vg().extent(() => d).scaleExtent([t, n]).translateExtent(r), y = We(e).call(g);
  v({
    x: o.x,
    y: o.y,
    zoom: Tr(o.zoom, t, n)
  }, [
    [0, 0],
    [f.width, f.height]
  ], r);
  const w = y.on("wheel.zoom"), _ = y.on("dblclick.zoom");
  g.wheelDelta(y0);
  async function h(O, k) {
    return y ? new Promise((b) => {
      g == null || g.interpolate((k == null ? void 0 : k.interpolate) === "linear" ? ho : Oi).transform(Hs(y, k == null ? void 0 : k.duration, k == null ? void 0 : k.ease, () => b(!0)), O);
    }) : !1;
  }
  function m({ noWheelClassName: O, noPanClassName: k, onPaneContextMenu: b, userSelectionActive: I, panOnScroll: $, panOnDrag: M, panOnScrollMode: N, panOnScrollSpeed: T, preventScrolling: R, zoomOnPinch: H, zoomOnScroll: Y, zoomOnDoubleClick: B, panActivationKeyPressed: Z = !1, zoomActivationKeyPressed: ee, lib: X, onTransformChange: j, connectionInProgress: W, paneClickDistance: J, selectionOnDrag: q }) {
    I && !u.isZoomingOrPanning && g.on("zoom", null);
    const G = $ && !ee && !I;
    g.clickDistance(q ? 1 / 0 : !ft(J) || J < 0 ? 0 : J);
    const K = G ? hS({
      zoomPanValues: u,
      noWheelClassName: O,
      d3Selection: y,
      d3Zoom: g,
      panOnScrollMode: N,
      panOnScrollSpeed: T,
      zoomOnPinch: H,
      onPanZoomStart: l,
      onPanZoom: i,
      onPanZoomEnd: s
    }) : pS({
      noWheelClassName: O,
      preventScrolling: R,
      d3ZoomHandler: w
    });
    y.on("wheel.zoom", K, { passive: !1 });
    const te = gS({
      zoomPanValues: u,
      onDraggingChange: a,
      onPanZoomStart: l
    });
    g.on("start", te);
    const ne = mS({
      zoomPanValues: u,
      panOnDrag: M,
      onPaneContextMenu: !!b,
      onPanZoom: i,
      onTransformChange: j
    });
    g.on("zoom", ne);
    const oe = yS({
      zoomPanValues: u,
      panOnDrag: M,
      panOnScroll: $,
      onPaneContextMenu: b,
      onPanZoomEnd: s,
      onDraggingChange: a
    });
    g.on("end", oe);
    const ae = vS({
      panActivationKeyPressed: Z,
      zoomActivationKeyPressed: ee,
      panOnDrag: M,
      zoomOnScroll: Y,
      panOnScroll: $,
      zoomOnDoubleClick: B,
      zoomOnPinch: H,
      userSelectionActive: I,
      noPanClassName: k,
      noWheelClassName: O,
      lib: X,
      connectionInProgress: W
    });
    g.filter(ae), B ? y.on("dblclick.zoom", _) : y.on("dblclick.zoom", null);
  }
  function p() {
    g.on("zoom", null), c == null || c.disconnect();
  }
  async function v(O, k, b) {
    const I = js(O), $ = g == null ? void 0 : g.constrain()(I, k, b);
    return $ && await h($), $;
  }
  async function C(O, k) {
    const b = js(O);
    return await h(b, k), b;
  }
  function x(O) {
    if (y) {
      const k = js(O), b = y.property("__zoom");
      (b.k !== O.zoom || b.x !== O.x || b.y !== O.y) && (g == null || g.transform(y, k, null, { sync: !0 }));
    }
  }
  function S() {
    const O = y ? Fg(y.node()) : { x: 0, y: 0, k: 1 };
    return { x: O.x, y: O.y, zoom: O.k };
  }
  async function E(O, k) {
    return y ? new Promise((b) => {
      g == null || g.interpolate((k == null ? void 0 : k.interpolate) === "linear" ? ho : Oi).scaleTo(Hs(y, k == null ? void 0 : k.duration, k == null ? void 0 : k.ease, () => b(!0)), O);
    }) : !1;
  }
  async function z(O, k) {
    return y ? new Promise((b) => {
      g == null || g.interpolate((k == null ? void 0 : k.interpolate) === "linear" ? ho : Oi).scaleBy(Hs(y, k == null ? void 0 : k.duration, k == null ? void 0 : k.ease, () => b(!0)), O);
    }) : !1;
  }
  function L(O) {
    g == null || g.scaleExtent(O);
  }
  function A(O) {
    g == null || g.translateExtent(O);
  }
  function F(O) {
    const k = !ft(O) || O < 0 ? 0 : O;
    g == null || g.clickDistance(k);
  }
  return {
    update: m,
    destroy: p,
    setViewport: C,
    setViewportConstrained: v,
    getViewport: S,
    scaleTo: E,
    scaleBy: z,
    setScaleExtent: L,
    setTranslateExtent: A,
    syncViewport: x,
    setClickDistance: F
  };
}
var Lr;
(function(e) {
  e.Line = "line", e.Handle = "handle";
})(Lr || (Lr = {}));
function xS({ width: e, prevWidth: t, height: n, prevHeight: r, affectsX: o, affectsY: i }) {
  const l = e - t, s = n - r, a = [l > 0 ? 1 : l < 0 ? -1 : 0, s > 0 ? 1 : s < 0 ? -1 : 0];
  return l && o && (a[0] = a[0] * -1), s && i && (a[1] = a[1] * -1), a;
}
function gd(e) {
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
function md(e, t) {
  return e ? !t : t;
}
function _S(e, t, n, r, o, i, l, s) {
  let { affectsX: a, affectsY: u } = t;
  const { isHorizontal: f, isVertical: d } = t, c = f && d, { xSnapped: g, ySnapped: y } = n, { minWidth: w, maxWidth: _, minHeight: h, maxHeight: m } = r, { x: p, y: v, width: C, height: x, aspectRatio: S } = e;
  let E = Math.floor(f ? g - e.pointerX : 0), z = Math.floor(d ? y - e.pointerY : 0);
  const L = C + (a ? -E : E), A = x + (u ? -z : z), F = -i[0] * C, O = -i[1] * x;
  let k = ki(L, w, _), b = ki(A, h, m);
  if (l) {
    let M = 0, N = 0;
    a && E < 0 ? M = Qt(p + E + F, l[0][0]) : !a && E > 0 && (M = Gt(p + L + F, l[1][0])), u && z < 0 ? N = Qt(v + z + O, l[0][1]) : !u && z > 0 && (N = Gt(v + A + O, l[1][1])), k = Math.max(k, M), b = Math.max(b, N);
  }
  if (s) {
    let M = 0, N = 0;
    a && E > 0 ? M = Gt(p + E, s[0][0]) : !a && E < 0 && (M = Qt(p + L, s[1][0])), u && z > 0 ? N = Gt(v + z, s[0][1]) : !u && z < 0 && (N = Qt(v + A, s[1][1])), k = Math.max(k, M), b = Math.max(b, N);
  }
  if (o) {
    if (f) {
      const M = ki(L / S, h, m) * S;
      if (k = Math.max(k, M), l) {
        let N = 0;
        !a && !u || a && !u && c ? N = Gt(v + O + L / S, l[1][1]) * S : N = Qt(v + O + (a ? E : -E) / S, l[0][1]) * S, k = Math.max(k, N);
      }
      if (s) {
        let N = 0;
        !a && !u || a && !u && c ? N = Qt(v + L / S, s[1][1]) * S : N = Gt(v + (a ? E : -E) / S, s[0][1]) * S, k = Math.max(k, N);
      }
    }
    if (d) {
      const M = ki(A * S, w, _) / S;
      if (b = Math.max(b, M), l) {
        let N = 0;
        !a && !u || u && !a && c ? N = Gt(p + A * S + F, l[1][0]) / S : N = Qt(p + (u ? z : -z) * S + F, l[0][0]) / S, b = Math.max(b, N);
      }
      if (s) {
        let N = 0;
        !a && !u || u && !a && c ? N = Qt(p + A * S, s[1][0]) / S : N = Gt(p + (u ? z : -z) * S, s[0][0]) / S, b = Math.max(b, N);
      }
    }
  }
  z = z + (z < 0 ? b : -b), E = E + (E < 0 ? k : -k), o && (c ? L > A * S ? z = (md(a, u) ? -E : E) / S : E = (md(a, u) ? -z : z) * S : f ? (z = E / S, u = a) : (E = z * S, a = u));
  const I = a ? p + E : p, $ = u ? v + z : v;
  return {
    width: C + (a ? -E : E),
    height: x + (u ? -z : z),
    x: i[0] * E * (a ? -1 : 1) + I,
    y: i[1] * z * (u ? -1 : 1) + $
  };
}
const v0 = { width: 0, height: 0, x: 0, y: 0 }, kS = {
  ...v0,
  pointerX: 0,
  pointerY: 0,
  aspectRatio: 1
};
function SS(e, t, n) {
  const r = t.position.x + e.position.x, o = t.position.y + e.position.y, i = e.measured.width ?? 0, l = e.measured.height ?? 0, s = n[0] * i, a = n[1] * l;
  return [
    [r - s, o - a],
    [r + i - s, o + l - a]
  ];
}
function ES({ domNode: e, nodeId: t, getStoreItems: n, onChange: r, onEnd: o }) {
  const i = We(e);
  let l = {
    controlDirection: gd("bottom-right"),
    boundaries: {
      minWidth: 0,
      minHeight: 0,
      maxWidth: Number.MAX_VALUE,
      maxHeight: Number.MAX_VALUE
    },
    resizeDirection: void 0,
    keepAspectRatio: !1
  };
  function s({ controlPosition: u, boundaries: f, keepAspectRatio: d, resizeDirection: c, onResizeStart: g, onResize: y, onResizeEnd: w, shouldResize: _ }) {
    let h = { ...v0 }, m = { ...kS };
    l = {
      boundaries: f,
      resizeDirection: c,
      keepAspectRatio: d,
      controlDirection: gd(u)
    };
    let p, v = null, C = [], x, S, E;
    const z = yg().on("start", (L) => {
      const { nodeLookup: A, transform: F, snapGrid: O, snapToGrid: k, nodeOrigin: b, paneDomNode: I } = n();
      if (p = A.get(t), !p)
        return;
      v = (I == null ? void 0 : I.getBoundingClientRect()) ?? null;
      const { xSnapped: $, ySnapped: M } = po(L.sourceEvent, {
        transform: F,
        snapGrid: O,
        snapToGrid: k,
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
        pointerY: M,
        aspectRatio: h.width / h.height
      }, x = void 0, S = Un(p.extent) ? p.extent : void 0, p.parentId && (p.extent === "parent" || p.expandParent) && (x = A.get(p.parentId)), x && p.extent === "parent" && (S = [
        [0, 0],
        [x.measured.width, x.measured.height]
      ]), C = [], E = void 0;
      for (const [N, T] of A)
        if (T.parentId === t && (C.push({
          id: N,
          position: { ...T.position },
          extent: T.extent
        }), T.extent === "parent" || T.expandParent)) {
          const R = SS(T, p, T.origin ?? b);
          E ? E = [
            [Math.min(R[0][0], E[0][0]), Math.min(R[0][1], E[0][1])],
            [Math.max(R[1][0], E[1][0]), Math.max(R[1][1], E[1][1])]
          ] : E = R;
        }
      g == null || g(L, { ...h });
    }).on("drag", (L) => {
      const { transform: A, snapGrid: F, snapToGrid: O, nodeOrigin: k } = n(), b = po(L.sourceEvent, {
        transform: A,
        snapGrid: F,
        snapToGrid: O,
        containerBounds: v
      }), I = [];
      if (!p)
        return;
      const { x: $, y: M, width: N, height: T } = h, R = {}, H = p.origin ?? k, { width: Y, height: B, x: Z, y: ee } = _S(m, l.controlDirection, b, l.boundaries, l.keepAspectRatio, H, S, E), X = Y !== N, j = B !== T, W = Z !== $ && X, J = ee !== M && j;
      if (!W && !J && !X && !j)
        return;
      const q = {
        prevValues: { ...h },
        startX: m.x,
        startY: m.y,
        childNodes: C.map((ne) => ({
          ...ne,
          position: { ...ne.position }
        }))
      };
      if ((W || J || H[0] === 1 || H[1] === 1) && (R.x = W ? Z : h.x, R.y = J ? ee : h.y, h.x = R.x, h.y = R.y, C.length > 0)) {
        const ne = Z - $, oe = ee - M;
        for (const ae of C)
          ae.position = {
            x: ae.position.x - ne + H[0] * (Y - N),
            y: ae.position.y - oe + H[1] * (B - T)
          }, I.push(ae);
      }
      if ((X || j) && (R.width = X && (!l.resizeDirection || l.resizeDirection === "horizontal") ? Y : h.width, R.height = j && (!l.resizeDirection || l.resizeDirection === "vertical") ? B : h.height, h.width = R.width, h.height = R.height), x && p.expandParent) {
        const ne = H[0] * (R.width ?? 0);
        R.x && R.x < ne && (h.x = ne, m.x = m.x - (R.x - ne));
        const oe = H[1] * (R.height ?? 0);
        R.y && R.y < oe && (h.y = oe, m.y = m.y - (R.y - oe));
      }
      const G = xS({
        width: h.width,
        prevWidth: N,
        height: h.height,
        prevHeight: T,
        affectsX: l.controlDirection.affectsX,
        affectsY: l.controlDirection.affectsY
      }), K = { ...h, direction: G };
      if ((_ == null ? void 0 : _(L, K)) === !1) {
        h = q.prevValues, m.x = q.startX, m.y = q.startY, C.forEach((ne, oe) => {
          ne.position = q.childNodes[oe].position;
        });
        return;
      }
      y == null || y(L, K), r(R, I);
    }).on("end", (L) => {
      w == null || w(L, { ...h }), o == null || o({ ...h });
    });
    i.call(z);
  }
  function a() {
    i.on(".drag", null);
  }
  return {
    update: s,
    destroy: a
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
var Ar = D;
function CS(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var NS = typeof Object.is == "function" ? Object.is : CS, MS = Ar.useState, zS = Ar.useEffect, PS = Ar.useLayoutEffect, bS = Ar.useDebugValue;
function IS(e, t) {
  var n = t(), r = MS({ inst: { value: n, getSnapshot: t } }), o = r[0].inst, i = r[1];
  return PS(
    function() {
      o.value = n, o.getSnapshot = t, Fs(o) && i({ inst: o });
    },
    [e, n, t]
  ), zS(
    function() {
      return Fs(o) && i({ inst: o }), e(function() {
        Fs(o) && i({ inst: o });
      });
    },
    [e]
  ), bS(n), n;
}
function Fs(e) {
  var t = e.getSnapshot;
  e = e.value;
  try {
    var n = t();
    return !NS(e, n);
  } catch {
    return !0;
  }
}
function TS(e, t) {
  return t();
}
var $S = typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u" ? TS : IS;
k0.useSyncExternalStore = Ar.useSyncExternalStore !== void 0 ? Ar.useSyncExternalStore : $S;
_0.exports = k0;
var LS = _0.exports;
/**
 * @license React
 * use-sync-external-store-shim/with-selector.production.js
 *
 * Copyright (c) Meta Platforms, Inc. and affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var Kl = D, AS = LS;
function DS(e, t) {
  return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
}
var RS = typeof Object.is == "function" ? Object.is : DS, OS = AS.useSyncExternalStore, jS = Kl.useRef, HS = Kl.useEffect, FS = Kl.useMemo, VS = Kl.useDebugValue;
x0.useSyncExternalStoreWithSelector = function(e, t, n, r, o) {
  var i = jS(null);
  if (i.current === null) {
    var l = { hasValue: !1, value: null };
    i.current = l;
  } else l = i.current;
  i = FS(
    function() {
      function a(g) {
        if (!u) {
          if (u = !0, f = g, g = r(g), o !== void 0 && l.hasValue) {
            var y = l.value;
            if (o(y, g))
              return d = y;
          }
          return d = g;
        }
        if (y = d, RS(f, g)) return y;
        var w = r(g);
        return o !== void 0 && o(y, w) ? (f = g, y) : (f = g, d = w);
      }
      var u = !1, f, d, c = n === void 0 ? null : n;
      return [
        function() {
          return a(t());
        },
        c === null ? void 0 : function() {
          return a(c());
        }
      ];
    },
    [t, n, r, o]
  );
  var s = OS(e, i[0], i[1]);
  return HS(
    function() {
      l.hasValue = !0, l.value = s;
    },
    [s]
  ), VS(s), s;
};
w0.exports = x0;
var BS = w0.exports;
const WS = /* @__PURE__ */ Wd(BS), US = {}, yd = (e) => {
  let t;
  const n = /* @__PURE__ */ new Set(), r = (f, d) => {
    const c = typeof f == "function" ? f(t) : f;
    if (!Object.is(c, t)) {
      const g = t;
      t = d ?? (typeof c != "object" || c === null) ? c : Object.assign({}, t, c), n.forEach((y) => y(t, g));
    }
  }, o = () => t, a = { setState: r, getState: o, getInitialState: () => u, subscribe: (f) => (n.add(f), () => n.delete(f)), destroy: () => {
    (US ? "production" : void 0) !== "production" && console.warn(
      "[DEPRECATED] The `destroy` method will be unsupported in a future version. Instead use unsubscribe function returned by subscribe. Everything will be garbage-collected if store is garbage-collected."
    ), n.clear();
  } }, u = t = e(r, o, a);
  return a;
}, YS = (e) => e ? yd(e) : yd, { useDebugValue: XS } = Iy, { useSyncExternalStoreWithSelector: QS } = WS, GS = (e) => e;
function S0(e, t = GS, n) {
  const r = QS(
    e.subscribe,
    e.getState,
    e.getServerState || e.getInitialState,
    t,
    n
  );
  return XS(r), r;
}
const vd = (e, t) => {
  const n = YS(e), r = (o, i = t) => S0(n, o, i);
  return Object.assign(r, n), r;
}, KS = (e, t) => e ? vd(e, t) : vd;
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
const Zl = D.createContext(null), ZS = Zl.Provider, E0 = mt.error001("react");
function le(e, t) {
  const n = D.useContext(Zl);
  if (n === null)
    throw new Error(E0);
  return S0(n, e, t);
}
function de() {
  const e = D.useContext(Zl);
  if (e === null)
    throw new Error(E0);
  return D.useMemo(() => ({
    getState: e.getState,
    setState: e.setState,
    subscribe: e.subscribe
  }), [e]);
}
const wd = { display: "none" }, qS = {
  position: "absolute",
  width: 1,
  height: 1,
  margin: -1,
  border: 0,
  padding: 0,
  overflow: "hidden",
  clip: "rect(0px, 0px, 0px, 0px)",
  clipPath: "inset(100%)"
}, C0 = "react-flow__node-desc", N0 = "react-flow__edge-desc", JS = "react-flow__aria-live", e2 = (e) => e.ariaLiveMessage, t2 = (e) => e.ariaLabelConfig;
function n2({ rfId: e }) {
  const t = le(e2);
  return P.jsx("div", { id: `${JS}-${e}`, "aria-live": "assertive", "aria-atomic": "true", style: qS, children: t });
}
function r2({ rfId: e, disableKeyboardA11y: t }) {
  const n = le(t2);
  return P.jsxs(P.Fragment, { children: [P.jsx("div", { id: `${C0}-${e}`, style: wd, children: t ? n["node.a11yDescription.default"] : n["node.a11yDescription.keyboardDisabled"] }), P.jsx("div", { id: `${N0}-${e}`, style: wd, children: n["edge.a11yDescription.default"] }), !t && P.jsx(n2, { rfId: e })] });
}
const ql = D.forwardRef(({ position: e = "top-left", children: t, className: n, style: r, ...o }, i) => {
  const l = `${e}`.split("-");
  return P.jsx("div", { className: _e(["react-flow__panel", n, ...l]), style: r, ref: i, ...o, children: t });
});
ql.displayName = "Panel";
const xd = "https://reactflow.dev?utm_source=attribution";
function o2({ proOptions: e, position: t = "bottom-right" }) {
  return D.useEffect(() => {
  }, []), e != null && e.hideAttribution ? null : P.jsx(ql, { position: t, className: "react-flow__attribution", "data-message": `Please only hide this attribution when you are subscribed to React Flow Pro: ${xd}`, children: P.jsx("a", { href: xd, target: "_blank", rel: "noopener noreferrer", "aria-label": "React Flow attribution", children: "React Flow" }) });
}
const i2 = (e) => {
  const t = [], n = [];
  for (const [, r] of e.nodeLookup)
    r.selected && t.push(r.internals.userNode);
  for (const [, r] of e.edgeLookup)
    r.selected && n.push(r);
  return { selectedNodes: t, selectedEdges: n };
}, Si = (e) => e.id;
function l2(e, t) {
  return ye(e.selectedNodes.map(Si), t.selectedNodes.map(Si)) && ye(e.selectedEdges.map(Si), t.selectedEdges.map(Si));
}
function s2({ onSelectionChange: e }) {
  const t = de(), { selectedNodes: n, selectedEdges: r } = le(i2, l2);
  return D.useEffect(() => {
    const o = { nodes: n, edges: r };
    e == null || e(o), t.getState().onSelectionChangeHandlers.forEach((i) => i(o));
  }, [n, r, e]), null;
}
const a2 = (e) => !!e.onSelectionChangeHandlers;
function u2({ onSelectionChange: e }) {
  const t = le(a2);
  return e || t ? P.jsx(s2, { onSelectionChange: e }) : null;
}
const M0 = [0, 0], c2 = { x: 0, y: 0, zoom: 1 }, f2 = [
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
], _d = [...f2, "rfId"], d2 = (e) => ({
  setNodes: e.setNodes,
  setEdges: e.setEdges,
  setMinZoom: e.setMinZoom,
  setMaxZoom: e.setMaxZoom,
  setTranslateExtent: e.setTranslateExtent,
  setNodeExtent: e.setNodeExtent,
  reset: e.reset,
  setDefaultNodesAndEdges: e.setDefaultNodesAndEdges
}), kd = {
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
function h2(e) {
  const { setNodes: t, setEdges: n, setMinZoom: r, setMaxZoom: o, setTranslateExtent: i, setNodeExtent: l, reset: s, setDefaultNodesAndEdges: a } = le(d2, ye), u = de();
  D.useEffect(() => (a(e.defaultNodes, e.defaultEdges), () => {
    f.current = kd, s();
  }), []);
  const f = D.useRef(kd);
  return D.useEffect(
    () => {
      for (const d of _d) {
        const c = e[d], g = f.current[d];
        c !== g && (typeof e[d] > "u" || (d === "nodes" ? t(c) : d === "edges" ? n(c) : d === "minZoom" ? r(c) : d === "maxZoom" ? o(c) : d === "translateExtent" ? i(c) : d === "nodeExtent" ? l(c) : d === "ariaLabelConfig" ? u.setState({ ariaLabelConfig: Dk(c) }) : d === "fitView" ? u.setState({ fitViewQueued: c }) : d === "fitViewOptions" ? u.setState({ fitViewOptions: c }) : u.setState({ [d]: c })));
      }
      f.current = e;
    },
    // Only re-run the effect if one of the fields we track changes
    _d.map((d) => e[d])
  ), null;
}
function Sd() {
  return typeof window > "u" || !window.matchMedia ? null : window.matchMedia("(prefers-color-scheme: dark)");
}
function p2(e) {
  var r;
  const [t, n] = D.useState(e === "system" ? null : e);
  return D.useEffect(() => {
    if (e !== "system") {
      n(e);
      return;
    }
    const o = Sd(), i = () => n(o != null && o.matches ? "dark" : "light");
    return i(), o == null || o.addEventListener("change", i), () => {
      o == null || o.removeEventListener("change", i);
    };
  }, [e]), t !== null ? t : (r = Sd()) != null && r.matches ? "dark" : "light";
}
const Ed = typeof document < "u" ? document : null;
function Ho(e = null, t = { target: Ed, actInsideInputWithModifier: !0 }) {
  const [n, r] = D.useState(!1), o = D.useRef(!1), i = D.useRef(/* @__PURE__ */ new Set([])), [l, s] = D.useMemo(() => {
    if (e !== null) {
      const u = (Array.isArray(e) ? e : [e]).filter((d) => typeof d == "string").map((d) => d.replace(/\+/g, `
`).replace(`

`, `
+`).split(`
`)), f = u.reduce((d, c) => d.concat(...c), []);
      return [u, f];
    }
    return [[], []];
  }, [e]);
  return D.useEffect(() => {
    const a = (t == null ? void 0 : t.target) ?? Ed, u = (t == null ? void 0 : t.actInsideInputWithModifier) ?? !0;
    if (e !== null) {
      const f = (g) => {
        var _, h;
        if (o.current = g.ctrlKey || g.metaKey || g.shiftKey || g.altKey, (!o.current || o.current && !u) && n0(g))
          return !1;
        const w = Nd(g.code, s);
        if (i.current.add(g[w]), Cd(l, i.current, !1)) {
          const m = ((h = (_ = g.composedPath) == null ? void 0 : _.call(g)) == null ? void 0 : h[0]) || g.target, p = (m == null ? void 0 : m.nodeName) === "BUTTON" || (m == null ? void 0 : m.nodeName) === "A";
          t.preventDefault !== !1 && (o.current || !p) && g.preventDefault(), r(!0);
        }
      }, d = (g) => {
        const y = Nd(g.code, s);
        Cd(l, i.current, !0) ? (r(!1), i.current.clear()) : i.current.delete(g[y]), g.key === "Meta" && i.current.clear(), o.current = !1;
      }, c = () => {
        i.current.clear(), r(!1);
      };
      return a == null || a.addEventListener("keydown", f), a == null || a.addEventListener("keyup", d), window.addEventListener("blur", c), window.addEventListener("contextmenu", c), () => {
        a == null || a.removeEventListener("keydown", f), a == null || a.removeEventListener("keyup", d), window.removeEventListener("blur", c), window.removeEventListener("contextmenu", c);
      };
    }
  }, [e, r]), n;
}
function Cd(e, t, n) {
  return e.filter((r) => n || r.length === t.size).some((r) => r.every((o) => t.has(o)));
}
function Nd(e, t) {
  return t.includes(e) ? "code" : "key";
}
const g2 = () => {
  const e = de();
  return D.useMemo(() => ({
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
      const { width: r, height: o, minZoom: i, maxZoom: l, panZoom: s } = e.getState(), a = uc(t, r, o, i, l, (n == null ? void 0 : n.padding) ?? 0.1);
      return s ? (await s.setViewport(a, {
        duration: n == null ? void 0 : n.duration,
        ease: n == null ? void 0 : n.ease,
        interpolate: n == null ? void 0 : n.interpolate
      }), !0) : !1;
    },
    screenToFlowPosition: (t, n = {}) => {
      const { transform: r, snapGrid: o, snapToGrid: i, domNode: l } = e.getState();
      if (!l)
        return t;
      const { x: s, y: a } = l.getBoundingClientRect(), u = {
        x: t.x - s,
        y: t.y - a
      }, f = n.snapGrid ?? o, d = n.snapToGrid ?? i;
      return Zo(u, r, d, f);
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
    for (const a of l)
      m2(a, s);
    n.push(s);
  }
  return o.length && o.forEach((i) => {
    i.index !== void 0 ? n.splice(i.index, 0, { ...i.item }) : n.push({ ...i.item });
  }), n;
}
function m2(e, t) {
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
function P0(e, t) {
  return z0(e, t);
}
function b0(e, t) {
  return z0(e, t);
}
function Nn(e, t) {
  return {
    id: e,
    type: "select",
    selected: t
  };
}
function ur(e, t = /* @__PURE__ */ new Set()) {
  const n = [];
  for (const [r, o] of e) {
    const i = t.has(r);
    !(o.selected === void 0 && !i) && o.selected !== i && n.push(Nn(o.id, i));
  }
  return n;
}
function Md({ items: e = [], lookup: t }) {
  var o;
  const n = [], r = new Map(e.map((i) => [i.id, i]));
  for (const [i, l] of e.entries()) {
    const s = t.get(l.id), a = ((o = s == null ? void 0 : s.internals) == null ? void 0 : o.userNode) ?? s;
    a !== void 0 && a !== l && n.push({ id: l.id, item: l, type: "replace" }), a === void 0 && n.push({ item: l, type: "add", index: i });
  }
  for (const [i] of t)
    r.get(i) === void 0 && n.push({ id: i, type: "remove" });
  return n;
}
function zd(e) {
  return {
    id: e.id,
    type: "remove"
  };
}
const y2 = Zg();
function I0(e, t, n = {}) {
  return Vk(e, t, {
    ...n,
    onError: n.onError ?? y2
  });
}
const Pd = (e) => Mk(e), v2 = (e) => Yg(e);
function T0(e) {
  return D.forwardRef(e);
}
const $0 = typeof window < "u" ? D.useLayoutEffect : D.useEffect;
function bd(e) {
  const [t, n] = D.useState(BigInt(0)), [r] = D.useState(() => w2(() => n((o) => o + BigInt(1))));
  return $0(() => {
    const o = r.get();
    o.length && (e(o), r.reset());
  }, [t]), r;
}
function w2(e) {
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
const L0 = D.createContext(null);
function x2({ children: e }) {
  const t = de(), n = D.useCallback((s) => {
    const { nodes: a = [], setNodes: u, hasDefaultNodes: f, onNodesChange: d, nodeLookup: c, fitViewQueued: g, onNodesChangeMiddlewareMap: y } = t.getState();
    let w = a;
    for (const h of s)
      w = typeof h == "function" ? h(w) : h;
    let _ = Md({
      items: w,
      lookup: c
    });
    for (const h of y.values())
      _ = h(_);
    f && u(w), _.length > 0 ? d == null || d(_) : g && window.requestAnimationFrame(() => {
      const { fitViewQueued: h, nodes: m, setNodes: p } = t.getState();
      h && p(m);
    });
  }, []), r = bd(n), o = D.useCallback((s) => {
    const { edges: a = [], setEdges: u, hasDefaultEdges: f, onEdgesChange: d, edgeLookup: c } = t.getState();
    let g = a;
    for (const y of s)
      g = typeof y == "function" ? y(g) : y;
    f ? u(g) : d && d(Md({
      items: g,
      lookup: c
    }));
  }, []), i = bd(o), l = D.useMemo(() => ({ nodeQueue: r, edgeQueue: i }), []);
  return P.jsx(L0.Provider, { value: l, children: e });
}
function _2() {
  const e = D.useContext(L0);
  if (!e)
    throw new Error("useBatchContext must be used within a BatchProvider");
  return e;
}
const k2 = (e) => !!e.panZoom;
function mc() {
  const e = g2(), t = de(), n = _2(), r = le(k2), o = D.useMemo(() => {
    const i = (d) => t.getState().nodeLookup.get(d), l = (d) => {
      n.nodeQueue.push(d);
    }, s = (d) => {
      n.edgeQueue.push(d);
    }, a = (d) => {
      var h, m;
      const { nodeLookup: c, nodeOrigin: g } = t.getState(), y = Pd(d) ? d : c.get(d.id), w = y.parentId ? Jg(y.position, y.measured, y.parentId, c, g) : y.position, _ = {
        ...y,
        position: w,
        width: ((h = y.measured) == null ? void 0 : h.width) ?? y.width,
        height: ((m = y.measured) == null ? void 0 : m.height) ?? y.height
      };
      return Oo(_, y.parentId ? void 0 : g);
    }, u = (d, c, g = { replace: !1 }) => {
      l((y) => y.map((w) => {
        if (w.id === d) {
          const _ = typeof c == "function" ? c(w) : c;
          return g.replace && Pd(_) ? _ : { ...w, ..._ };
        }
        return w;
      }));
    }, f = (d, c, g = { replace: !1 }) => {
      s((y) => y.map((w) => {
        if (w.id === d) {
          const _ = typeof c == "function" ? c(w) : c;
          return g.replace && v2(_) ? _ : { ...w, ..._ };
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
        const { nodes: d = [], edges: c = [], transform: g } = t.getState(), [y, w, _] = g;
        return {
          nodes: d.map((h) => ({ ...h })),
          edges: c.map((h) => ({ ...h })),
          viewport: {
            x: y,
            y: w,
            zoom: _
          }
        };
      },
      deleteElements: async ({ nodes: d = [], edges: c = [] }) => {
        const { nodes: g, edges: y, onNodesDelete: w, onEdgesDelete: _, triggerNodeChanges: h, triggerEdgeChanges: m, onDelete: p, onBeforeDelete: v } = t.getState(), { nodes: C, edges: x } = await Tk({
          nodesToRemove: d,
          edgesToRemove: c,
          nodes: g,
          edges: y,
          onBeforeDelete: v
        }), S = x.length > 0, E = C.length > 0;
        if (S) {
          const z = x.map(zd);
          _ == null || _(x), m(z);
        }
        if (E) {
          const z = C.map(zd);
          w == null || w(C), h(z);
        }
        return (E || S) && (p == null || p({ nodes: C, edges: x })), { deletedNodes: C, deletedEdges: x };
      },
      /**
       * Partial is defined as "the 2 nodes/areas are intersecting partially".
       * If a is contained in b or b is contained in a, they are both
       * considered fully intersecting.
       */
      getIntersectingNodes: (d, c = !0, g) => {
        const y = od(d), w = y ? d : a(d), _ = g !== void 0;
        if (!w)
          return [];
        const { nodeOrigin: h } = t.getState();
        return (g || t.getState().nodes).filter((m) => {
          const p = t.getState().nodeLookup.get(m.id);
          if (p && !y && (m.id === d.id || !p.internals.positionAbsolute))
            return !1;
          const v = Oo(_ ? m : p, h), C = kl(v, w);
          return c && C > 0 || C >= v.width * v.height || C >= w.width * w.height;
        });
      },
      isNodeIntersecting: (d, c, g = !0) => {
        const w = od(d) ? d : a(d);
        if (!w)
          return !1;
        const _ = kl(w, c);
        return g && _ > 0 || _ >= c.width * c.height || _ >= w.width * w.height;
      },
      updateNode: u,
      updateNodeData: (d, c, g = { replace: !1 }) => {
        u(d, (y) => {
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
        return zk(d, { nodeLookup: c, nodeOrigin: g });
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
        const c = t.getState().fitViewResolver ?? Ak();
        return t.setState({ fitViewQueued: !0, fitViewOptions: d, fitViewResolver: c }), n.nodeQueue.push((g) => [...g]), c.promise;
      }
    };
  }, []);
  return D.useMemo(() => ({
    ...o,
    ...e,
    viewportInitialized: r
  }), [r]);
}
const Id = (e) => e.selected, S2 = typeof window < "u" ? window : void 0;
function E2({ deleteKeyCode: e, multiSelectionKeyCode: t }) {
  const n = de(), { deleteElements: r } = mc(), o = Ho(e, { actInsideInputWithModifier: !1 }), i = Ho(t, { target: S2 });
  D.useEffect(() => {
    if (o) {
      const { edges: l, nodes: s } = n.getState();
      r({ nodes: s.filter(Id), edges: l.filter(Id) }), n.setState({ nodesSelectionActive: !1 });
    }
  }, [o]), D.useEffect(() => {
    n.setState({ multiSelectionActive: i });
  }, [i]);
}
function C2(e) {
  const t = de();
  D.useEffect(() => {
    const n = () => {
      var o, i, l, s;
      if (!e.current || !(((i = (o = e.current).checkVisibility) == null ? void 0 : i.call(o)) ?? !0))
        return !1;
      const r = cc(e.current);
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
}, N2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  lib: e.lib,
  connectionInProgress: e.connection.inProgress
});
function M2({ onPaneContextMenu: e, zoomOnScroll: t = !0, zoomOnPinch: n = !0, panOnScroll: r = !1, panActivationKeyPressed: o, panOnScrollSpeed: i = 0.5, panOnScrollMode: l = An.Free, zoomOnDoubleClick: s = !0, panOnDrag: a = !0, defaultViewport: u, translateExtent: f, minZoom: d, maxZoom: c, zoomActivationKeyCode: g, preventScrolling: y = !0, children: w, noWheelClassName: _, noPanClassName: h, onViewportChange: m, isControlledViewport: p, paneClickDistance: v, selectionOnDrag: C }) {
  const x = de(), S = D.useRef(null), { userSelectionActive: E, lib: z, connectionInProgress: L } = le(N2, ye), A = Ho(g), F = D.useRef();
  C2(S);
  const O = D.useCallback((k) => {
    m == null || m({ x: k[0], y: k[1], zoom: k[2] }), p || x.setState({ transform: k });
  }, [m, p]);
  return D.useEffect(() => {
    if (S.current) {
      F.current = wS({
        domNode: S.current,
        minZoom: d,
        maxZoom: c,
        translateExtent: f,
        viewport: u,
        onDraggingChange: ($) => x.setState((M) => M.paneDragging === $ ? M : { paneDragging: $ }),
        onPanZoomStart: ($, M) => {
          const { onViewportChangeStart: N, onMoveStart: T } = x.getState();
          T == null || T($, M), N == null || N(M);
        },
        onPanZoom: ($, M) => {
          const { onViewportChange: N, onMove: T } = x.getState();
          T == null || T($, M), N == null || N(M);
        },
        onPanZoomEnd: ($, M) => {
          const { onViewportChangeEnd: N, onMoveEnd: T } = x.getState();
          T == null || T($, M), N == null || N(M);
        }
      });
      const { x: k, y: b, zoom: I } = F.current.getViewport();
      return x.setState({
        panZoom: F.current,
        transform: [k, b, I],
        domNode: S.current.closest(".react-flow")
      }), () => {
        var $;
        ($ = F.current) == null || $.destroy();
      };
    }
  }, []), D.useEffect(() => {
    var k;
    (k = F.current) == null || k.update({
      onPaneContextMenu: e,
      zoomOnScroll: t,
      zoomOnPinch: n,
      panOnScroll: r,
      panActivationKeyPressed: o,
      panOnScrollSpeed: i,
      panOnScrollMode: l,
      zoomOnDoubleClick: s,
      panOnDrag: a,
      zoomActivationKeyPressed: A,
      preventScrolling: y,
      noPanClassName: h,
      userSelectionActive: E,
      noWheelClassName: _,
      lib: z,
      onTransformChange: O,
      connectionInProgress: L,
      selectionOnDrag: C,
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
    a,
    A,
    y,
    h,
    E,
    _,
    z,
    O,
    L,
    C,
    v
  ]), P.jsx("div", { className: "react-flow__renderer", ref: S, style: Jl, children: w });
}
const z2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  userSelectionRect: e.userSelectionRect
});
function P2() {
  const { userSelectionActive: e, userSelectionRect: t } = le(z2, ye);
  return e && t ? P.jsx("div", { className: "react-flow__selection react-flow__container", style: {
    width: t.width,
    height: t.height,
    transform: `translate(${t.x}px, ${t.y}px)`
  } }) : null;
}
const Vs = (e, t) => (n) => {
  n.target === t.current && (e == null || e(n));
}, b2 = (e) => ({
  userSelectionActive: e.userSelectionActive,
  elementsSelectable: e.elementsSelectable,
  dragging: e.paneDragging,
  panBy: e.panBy,
  autoPanSpeed: e.autoPanSpeed
});
function I2({ isSelecting: e, selectionKeyPressed: t, selectionMode: n = Ro.Full, panOnDrag: r, autoPanOnSelection: o, paneClickDistance: i, selectionOnDrag: l, onSelectionStart: s, onSelectionEnd: a, onPaneClick: u, onPaneContextMenu: f, onPaneScroll: d, onPaneMouseEnter: c, onPaneMouseMove: g, onPaneMouseLeave: y, children: w }) {
  const _ = D.useRef(0), h = de(), { userSelectionActive: m, elementsSelectable: p, dragging: v, panBy: C, autoPanSpeed: x } = le(b2, ye), S = p && (e || m), E = D.useRef(null), z = D.useRef(), L = D.useRef(/* @__PURE__ */ new Set()), A = D.useRef(/* @__PURE__ */ new Set()), F = D.useRef(!1), O = D.useRef(!1), k = D.useRef({ x: 0, y: 0 }), b = D.useRef(!1), I = (j) => {
    if (O.current || F.current || h.getState().connection.inProgress) {
      O.current = !1, F.current = !1;
      return;
    }
    const { connectionClickStartHandle: W, connection: J, onClickConnectEnd: q, resetSelectedElements: G } = h.getState();
    if (W) {
      const K = structuredClone(J);
      delete K.inProgress, K.toPosition = K.toHandle ? K.toHandle.position : null, q == null || q(j.nativeEvent, K), h.setState({ connectionClickStartHandle: null });
    }
    u == null || u(j), G(), h.setState({ nodesSelectionActive: !1 });
  }, $ = (j) => {
    if (Array.isArray(r) && (r != null && r.includes(2))) {
      j.preventDefault();
      return;
    }
    f == null || f(j);
  }, M = d ? (j) => d(j) : void 0, N = (j) => {
    O.current && (j.stopPropagation(), O.current = !1);
  }, T = (j) => {
    var ae, Ze;
    if (j.pointerType === "touch" && r !== !1 && !t)
      return;
    const { domNode: W, transform: J } = h.getState();
    if (z.current = W == null ? void 0 : W.getBoundingClientRect(), !z.current)
      return;
    const q = j.target === E.current;
    if (!q && !!j.target.closest(".nokey") || !e || !(l && q || t) || j.button !== 0 || !j.isPrimary)
      return;
    (Ze = (ae = j.target) == null ? void 0 : ae.setPointerCapture) == null || Ze.call(ae, j.pointerId), O.current = !1;
    const { x: te, y: ne } = dt(j.nativeEvent, z.current), oe = Zo({ x: te, y: ne }, J);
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
  function R(j, W) {
    const { userSelectionRect: J } = h.getState();
    if (!J)
      return;
    const { transform: q, nodeLookup: G, edgeLookup: K, connectionLookup: te, triggerNodeChanges: ne, triggerEdgeChanges: oe, defaultEdgeOptions: ae } = h.getState(), Ze = { x: J.startX, y: J.startY }, { x: wt, y: xt } = $r(Ze, q), bt = {
      startX: Ze.x,
      startY: Ze.y,
      x: j < wt ? j : wt,
      y: W < xt ? W : xt,
      width: Math.abs(j - wt),
      height: Math.abs(W - xt)
    }, Hr = L.current, _n = A.current;
    L.current = new Set(sc(G, bt, q, n === Ro.Partial, !0).map((ot) => ot.id)), A.current = /* @__PURE__ */ new Set();
    const kn = (ae == null ? void 0 : ae.selectable) ?? !0;
    for (const ot of L.current) {
      const It = te.get(ot);
      if (It)
        for (const { edgeId: Tt } of It.values()) {
          const Sn = K.get(Tt);
          Sn && (Sn.selectable ?? kn) && A.current.add(Tt);
        }
    }
    if (!id(Hr, L.current)) {
      const ot = ur(G, L.current);
      ne(ot);
    }
    if (!id(_n, A.current)) {
      const ot = ur(K, A.current);
      oe(ot);
    }
    h.setState({
      userSelectionRect: bt,
      userSelectionActive: !0,
      nodesSelectionActive: !1
    });
  }
  function H() {
    if (!o || !z.current)
      return;
    const [j, W] = ac(k.current, z.current, x);
    C({ x: j, y: W }).then((J) => {
      if (!O.current || !J) {
        _.current = requestAnimationFrame(H);
        return;
      }
      const { x: q, y: G } = k.current;
      R(q, G), _.current = requestAnimationFrame(H);
    });
  }
  const Y = () => {
    cancelAnimationFrame(_.current), _.current = 0, b.current = !1;
  };
  D.useEffect(() => () => Y(), []);
  const B = (j) => {
    const { userSelectionRect: W, transform: J, resetSelectedElements: q } = h.getState();
    if (!z.current || !W)
      return;
    const { x: G, y: K } = dt(j.nativeEvent, z.current);
    k.current = { x: G, y: K };
    const te = $r({ x: W.startX, y: W.startY }, J);
    if (!O.current) {
      const ne = t ? 0 : i;
      if (Math.hypot(G - te.x, K - te.y) <= ne)
        return;
      q(), s == null || s(j);
    }
    O.current = !0, b.current || (H(), b.current = !0), R(G, K);
  }, Z = (j) => {
    var W, J;
    if (!S) {
      j.target === E.current && h.getState().connection.inProgress && (F.current = !0);
      return;
    }
    j.button === 0 && ((J = (W = j.target) == null ? void 0 : W.releasePointerCapture) == null || J.call(W, j.pointerId), !m && j.target === E.current && h.getState().userSelectionRect && (I == null || I(j)), h.setState({
      userSelectionActive: !1,
      userSelectionRect: null
    }), O.current && (a == null || a(j), h.setState({
      nodesSelectionActive: L.current.size > 0
    })), Y());
  }, ee = (j) => {
    var W, J;
    (J = (W = j.target) == null ? void 0 : W.releasePointerCapture) == null || J.call(W, j.pointerId), Y();
  }, X = r === !0 || Array.isArray(r) && r.includes(0);
  return P.jsxs("div", { className: _e(["react-flow__pane", { draggable: X, dragging: v, selection: e }]), onClick: S ? void 0 : Vs(I, E), onContextMenu: Vs($, E), onWheel: Vs(M, E), onPointerEnter: S ? void 0 : c, onPointerMove: S ? B : g, onPointerUp: Z, onPointerCancel: S ? ee : void 0, onPointerDownCapture: S ? T : void 0, onClickCapture: S ? N : void 0, onPointerLeave: y, ref: E, style: Jl, children: [w, P.jsx(P2, {})] });
}
function Za({ id: e, store: t, unselect: n = !1, nodeRef: r }) {
  const { addSelectedNodes: o, unselectNodesAndEdges: i, multiSelectionActive: l, nodeLookup: s, onError: a } = t.getState(), u = s.get(e);
  if (!u) {
    a == null || a("012", mt.error012(e));
    return;
  }
  t.setState({ nodesSelectionActive: !1 }), u.selected ? (n || u.selected && l) && (i({ nodes: [u], edges: [] }), requestAnimationFrame(() => {
    var f;
    return (f = r == null ? void 0 : r.current) == null ? void 0 : f.blur();
  })) : o([e]);
}
function A0({ nodeRef: e, disabled: t = !1, noDragClassName: n, handleSelector: r, nodeId: o, isSelectable: i, nodeClickDistance: l }) {
  const s = de(), [a, u] = D.useState(!1), f = D.useRef();
  return D.useEffect(() => {
    if (!t)
      return f.current = iS({
        getStoreItems: () => s.getState(),
        onNodeMouseDown: (d) => {
          Za({
            id: d,
            store: s,
            nodeRef: e
          });
        },
        onDragStart: () => {
          u(!0);
        },
        onDragStop: () => {
          u(!1);
        }
      }), () => {
        var d;
        (d = f.current) == null || d.destroy(), f.current = void 0;
      };
  }, [t, s, e]), D.useEffect(() => {
    t || !e.current || !f.current || f.current.update({
      noDragClassName: n,
      handleSelector: r,
      domNode: e.current,
      isSelectable: i,
      nodeId: o,
      nodeClickDistance: l
    });
  }, [n, r, t, i, e, o, l]), a;
}
const T2 = (e) => (t) => t.selected && (t.draggable || e && typeof t.draggable > "u");
function D0() {
  const e = de();
  return D.useCallback((n) => {
    const { nodeExtent: r, snapToGrid: o, snapGrid: i, nodesDraggable: l, onError: s, updateNodePositions: a, nodeLookup: u, nodeOrigin: f } = e.getState(), d = /* @__PURE__ */ new Map(), c = T2(l), g = o ? i[0] : 5, y = o ? i[1] : 5, w = n.direction.x * g * n.factor, _ = n.direction.y * y * n.factor;
    for (const [, h] of u) {
      if (!c(h))
        continue;
      let m = {
        x: h.internals.positionAbsolute.x + w,
        y: h.internals.positionAbsolute.y + _
      };
      o && (m = Ko(m, i));
      const { position: p, positionAbsolute: v } = Xg({
        nodeId: h.id,
        nextPosition: m,
        nodeLookup: u,
        nodeExtent: r,
        nodeOrigin: f,
        onError: s
      });
      h.position = p, h.internals.positionAbsolute = v, d.set(h.id, h);
    }
    a(d);
  }, []);
}
const yc = D.createContext(null), $2 = yc.Provider;
yc.Consumer;
const R0 = () => D.useContext(yc), L2 = (e) => ({
  connectOnClick: e.connectOnClick,
  noPanClassName: e.noPanClassName,
  rfId: e.rfId
}), O0 = D.createContext(null);
function A2({ children: e }) {
  const t = le(L2, ye);
  return P.jsx(O0.Provider, { value: t, children: e });
}
function D2() {
  const e = D.useContext(O0);
  if (!e)
    throw new Error("useHandleConfig must be used within a HandleConfigProvider");
  return e;
}
const R2 = {
  connectingFrom: !1,
  connectingTo: !1,
  clickConnecting: !1,
  isPossibleEndHandle: !0,
  connectionInProcess: !1,
  clickConnectionInProcess: !1,
  valid: !1
}, O2 = (e, t, n) => (r) => {
  const { connectionClickStartHandle: o, connectionMode: i, connection: l } = r, { fromHandle: s, toHandle: a, isValid: u } = l;
  if (!s && !o)
    return R2;
  const f = (a == null ? void 0 : a.nodeId) === e && (a == null ? void 0 : a.id) === t && (a == null ? void 0 : a.type) === n;
  return {
    connectingFrom: (s == null ? void 0 : s.nodeId) === e && (s == null ? void 0 : s.id) === t && (s == null ? void 0 : s.type) === n,
    connectingTo: f,
    clickConnecting: (o == null ? void 0 : o.nodeId) === e && (o == null ? void 0 : o.id) === t && (o == null ? void 0 : o.type) === n,
    isPossibleEndHandle: i === Ir.Strict ? (s == null ? void 0 : s.type) !== n : e !== (s == null ? void 0 : s.nodeId) || t !== (s == null ? void 0 : s.id),
    connectionInProcess: !!s,
    clickConnectionInProcess: !!o,
    valid: f && u
  };
};
function j2({ type: e = "source", position: t = Q.Top, isValidConnection: n, isConnectable: r = !0, isConnectableStart: o = !0, isConnectableEnd: i = !0, id: l, onConnect: s, children: a, className: u, onMouseDown: f, onTouchStart: d, ...c }, g) {
  var b, I;
  const y = l || null, w = e === "target", _ = de(), h = R0(), { connectOnClick: m, noPanClassName: p, rfId: v } = D2(), { connectingFrom: C, connectingTo: x, clickConnecting: S, isPossibleEndHandle: E, connectionInProcess: z, clickConnectionInProcess: L, valid: A } = le(O2(h, y, e), ye);
  h || (I = (b = _.getState()).onError) == null || I.call(b, "010", mt.error010());
  const F = ($) => {
    const { defaultEdgeOptions: M, onConnect: N, hasDefaultEdges: T } = _.getState(), R = {
      ...M,
      ...$
    };
    if (T) {
      const { edges: H, setEdges: Y, onError: B } = _.getState();
      Y(I0(R, H, { onError: B }));
    }
    N == null || N(R), s == null || s(R);
  }, O = ($) => {
    if (!h)
      return;
    const M = r0($.nativeEvent);
    if (o && (M && $.button === 0 || !M)) {
      const N = _.getState();
      Ka.onPointerDown($.nativeEvent, {
        handleDomNode: $.currentTarget,
        autoPanOnConnect: N.autoPanOnConnect,
        connectionMode: N.connectionMode,
        connectionRadius: N.connectionRadius,
        domNode: N.domNode,
        nodeLookup: N.nodeLookup,
        lib: N.lib,
        isTarget: w,
        handleId: y,
        nodeId: h,
        flowId: N.rfId,
        panBy: N.panBy,
        cancelConnection: N.cancelConnection,
        onConnectStart: N.onConnectStart,
        onConnectEnd: (...T) => {
          var R, H;
          return (H = (R = _.getState()).onConnectEnd) == null ? void 0 : H.call(R, ...T);
        },
        updateConnection: N.updateConnection,
        onConnect: F,
        isValidConnection: n || ((...T) => {
          var R, H;
          return ((H = (R = _.getState()).isValidConnection) == null ? void 0 : H.call(R, ...T)) ?? !0;
        }),
        getTransform: () => _.getState().transform,
        getFromHandle: () => _.getState().connection.fromHandle,
        autoPanSpeed: N.autoPanSpeed,
        dragThreshold: N.connectionDragThreshold
      });
    }
    M ? f == null || f($) : d == null || d($);
  }, k = ($) => {
    const { onClickConnectStart: M, onClickConnectEnd: N, connectionClickStartHandle: T, connectionMode: R, isValidConnection: H, lib: Y, rfId: B, nodeLookup: Z, connection: ee } = _.getState();
    if (!h || !T && !o)
      return;
    if (!T) {
      M == null || M($.nativeEvent, { nodeId: h, handleId: y, handleType: e }), _.setState({ connectionClickStartHandle: { nodeId: h, type: e, id: y } });
      return;
    }
    const X = t0($.target), j = n || H, { connection: W, isValid: J } = Ka.isValid($.nativeEvent, {
      handle: {
        nodeId: h,
        id: y,
        type: e
      },
      connectionMode: R,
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
    delete q.inProgress, q.toPosition = q.toHandle ? q.toHandle.position : null, N == null || N($, q), _.setState({ connectionClickStartHandle: null });
  };
  return P.jsx("div", { "data-handleid": y, "data-nodeid": h, "data-handlepos": t, "data-id": `${v}-${h}-${y}-${e}`, className: _e([
    "react-flow__handle",
    `react-flow__handle-${t}`,
    "nodrag",
    p,
    u,
    {
      source: !w,
      target: w,
      connectable: r,
      connectablestart: o,
      connectableend: i,
      clickconnecting: S,
      connectingfrom: C,
      connectingto: x,
      valid: A,
      /*
       * shows where you can start a connection from
       * and where you can end it while connecting
       */
      connectionindicator: r && (!z || E) && (z || L ? i : o)
    }
  ]), onMouseDown: O, onTouchStart: O, onClick: m ? k : void 0, ref: g, ...c, children: a });
}
const mn = D.memo(T0(j2));
function H2({ data: e, isConnectable: t, sourcePosition: n = Q.Bottom }) {
  return P.jsxs(P.Fragment, { children: [e == null ? void 0 : e.label, P.jsx(mn, { type: "source", position: n, isConnectable: t })] });
}
function F2({ data: e, isConnectable: t, targetPosition: n = Q.Top, sourcePosition: r = Q.Bottom }) {
  return P.jsxs(P.Fragment, { children: [P.jsx(mn, { type: "target", position: n, isConnectable: t }), e == null ? void 0 : e.label, P.jsx(mn, { type: "source", position: r, isConnectable: t })] });
}
function V2() {
  return null;
}
function B2({ data: e, isConnectable: t, targetPosition: n = Q.Top }) {
  return P.jsxs(P.Fragment, { children: [P.jsx(mn, { type: "target", position: n, isConnectable: t }), e == null ? void 0 : e.label] });
}
const Sl = {
  ArrowUp: { x: 0, y: -1 },
  ArrowDown: { x: 0, y: 1 },
  ArrowLeft: { x: -1, y: 0 },
  ArrowRight: { x: 1, y: 0 }
}, Td = {
  input: H2,
  default: F2,
  output: B2,
  group: V2
};
function W2(e) {
  var t, n, r, o;
  return e.internals.handleBounds === void 0 ? {
    width: e.width ?? e.initialWidth ?? ((t = e.style) == null ? void 0 : t.width),
    height: e.height ?? e.initialHeight ?? ((n = e.style) == null ? void 0 : n.height)
  } : {
    width: e.width ?? ((r = e.style) == null ? void 0 : r.width),
    height: e.height ?? ((o = e.style) == null ? void 0 : o.height)
  };
}
const U2 = (e) => {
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
function Y2({ onSelectionContextMenu: e, noPanClassName: t, disableKeyboardA11y: n }) {
  const r = de(), { width: o, height: i, transformString: l, userSelectionActive: s } = le(U2, ye), a = D0(), u = D.useRef(null);
  D.useEffect(() => {
    var g;
    n || (g = u.current) == null || g.focus({
      preventScroll: !0
    });
  }, [n]);
  const f = !s && o !== null && i !== null;
  if (A0({
    nodeRef: u,
    disabled: !f
  }), !f)
    return null;
  const d = e ? (g) => {
    const y = r.getState().nodes.filter((w) => w.selected);
    e(g, y);
  } : void 0, c = (g) => {
    Object.prototype.hasOwnProperty.call(Sl, g.key) && (g.preventDefault(), a({
      direction: Sl[g.key],
      factor: g.shiftKey ? 4 : 1
    }));
  };
  return P.jsx("div", { className: _e(["react-flow__nodesselection", "react-flow__container", t]), style: {
    transform: l
  }, children: P.jsx("div", { ref: u, className: "react-flow__nodesselection-rect", onContextMenu: d, tabIndex: n ? void 0 : -1, onKeyDown: n ? void 0 : c, style: {
    width: o,
    height: i
  } }) });
}
const $d = typeof window < "u" ? window : void 0, X2 = (e) => ({ nodesSelectionActive: e.nodesSelectionActive, userSelectionActive: e.userSelectionActive });
function j0({ children: e, onPaneClick: t, onPaneMouseEnter: n, onPaneMouseMove: r, onPaneMouseLeave: o, onPaneContextMenu: i, onPaneScroll: l, paneClickDistance: s, deleteKeyCode: a, selectionKeyCode: u, selectionOnDrag: f, selectionMode: d, onSelectionStart: c, onSelectionEnd: g, multiSelectionKeyCode: y, panActivationKeyCode: w, zoomActivationKeyCode: _, elementsSelectable: h, zoomOnScroll: m, zoomOnPinch: p, panOnScroll: v, panOnScrollSpeed: C, panOnScrollMode: x, zoomOnDoubleClick: S, panOnDrag: E, autoPanOnSelection: z, defaultViewport: L, translateExtent: A, minZoom: F, maxZoom: O, preventScrolling: k, onSelectionContextMenu: b, noWheelClassName: I, noPanClassName: $, disableKeyboardA11y: M, onViewportChange: N, isControlledViewport: T }) {
  const { nodesSelectionActive: R, userSelectionActive: H } = le(X2, ye), Y = Ho(u, { target: $d }), B = Ho(w, { target: $d }), Z = B || E, ee = B || v, X = f && Z !== !0, j = Y || H || X;
  return E2({ deleteKeyCode: a, multiSelectionKeyCode: y }), P.jsx(M2, { onPaneContextMenu: i, elementsSelectable: h, zoomOnScroll: m, zoomOnPinch: p, panOnScroll: ee, panActivationKeyPressed: B, panOnScrollSpeed: C, panOnScrollMode: x, zoomOnDoubleClick: S, panOnDrag: !Y && Z, defaultViewport: L, translateExtent: A, minZoom: F, maxZoom: O, zoomActivationKeyCode: _, preventScrolling: k, noWheelClassName: I, noPanClassName: $, onViewportChange: N, isControlledViewport: T, paneClickDistance: s, selectionOnDrag: X, children: P.jsxs(I2, { onSelectionStart: c, onSelectionEnd: g, onPaneClick: t, onPaneMouseEnter: n, onPaneMouseMove: r, onPaneMouseLeave: o, onPaneContextMenu: i, onPaneScroll: l, panOnDrag: Z, autoPanOnSelection: z, isSelecting: !!j, selectionMode: d, selectionKeyPressed: Y, paneClickDistance: s, selectionOnDrag: X, children: [e, R && P.jsx(Y2, { onSelectionContextMenu: b, noPanClassName: $, disableKeyboardA11y: M })] }) });
}
j0.displayName = "FlowRenderer";
const Q2 = D.memo(j0), G2 = (e) => (t) => e ? sc(t.nodeLookup, { x: 0, y: 0, width: t.width, height: t.height }, t.transform, !0).map((n) => n.id) : Array.from(t.nodeLookup.keys());
function K2(e) {
  return le(D.useCallback(G2(e), [e]), ye);
}
const Z2 = (e) => e.updateNodeInternals;
function q2() {
  const e = le(Z2), [t] = D.useState(() => typeof ResizeObserver > "u" ? null : new ResizeObserver((n) => {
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
  return D.useEffect(() => () => {
    t == null || t.disconnect();
  }, [t]), t;
}
function J2({ node: e, nodeType: t, hasDimensions: n, resizeObserver: r }) {
  const o = de(), i = D.useRef(null), l = D.useRef(null), s = D.useRef(e.sourcePosition), a = D.useRef(e.targetPosition), u = D.useRef(t), f = n && !!e.internals.handleBounds;
  return D.useEffect(() => {
    i.current && !e.hidden && (!f || l.current !== i.current) && (l.current && (r == null || r.unobserve(l.current)), r == null || r.observe(i.current), l.current = i.current);
  }, [f, e.hidden]), D.useEffect(() => () => {
    l.current && (r == null || r.unobserve(l.current), l.current = null);
  }, []), D.useEffect(() => {
    if (i.current) {
      const d = u.current !== t, c = s.current !== e.sourcePosition, g = a.current !== e.targetPosition;
      (d || c || g) && (u.current = t, s.current = e.sourcePosition, a.current = e.targetPosition, o.getState().updateNodeInternals(/* @__PURE__ */ new Map([[e.id, { id: e.id, nodeElement: i.current, force: !0 }]])));
    }
  }, [e.id, t, e.sourcePosition, e.targetPosition]), i;
}
function eE({ id: e, onClick: t, onMouseEnter: n, onMouseMove: r, onMouseLeave: o, onContextMenu: i, onDoubleClick: l, nodesDraggable: s, elementsSelectable: a, nodesConnectable: u, nodesFocusable: f, resizeObserver: d, noDragClassName: c, noPanClassName: g, disableKeyboardA11y: y, rfId: w, nodeTypes: _, nodeClickDistance: h, onError: m }) {
  const { node: p, internals: v, isParent: C } = le((j) => {
    const W = j.nodeLookup.get(e), J = j.parentLookup.has(e);
    return {
      node: W,
      internals: W.internals,
      isParent: J
    };
  }, ye);
  let x = p.type || "default", S = (_ == null ? void 0 : _[x]) || Td[x];
  S === void 0 && (m == null || m("003", mt.error003(x)), x = "default", S = (_ == null ? void 0 : _.default) || Td.default);
  const E = !!(p.draggable || s && typeof p.draggable > "u"), z = !!(p.selectable || a && typeof p.selectable > "u"), L = !!(p.connectable || u && typeof p.connectable > "u"), A = !!(p.focusable || f && typeof p.focusable > "u"), F = de(), O = qg(p), k = J2({ node: p, nodeType: x, hasDimensions: O, resizeObserver: d }), b = A0({
    nodeRef: k,
    disabled: p.hidden || !E,
    noDragClassName: c,
    handleSelector: p.dragHandle,
    nodeId: e,
    isSelectable: z,
    nodeClickDistance: h
  }), I = D0();
  if (p.hidden)
    return null;
  const $ = vt(p), M = W2(p), N = z || E || t || n || r || o, T = n ? (j) => n(j, { ...v.userNode }) : void 0, R = r ? (j) => r(j, { ...v.userNode }) : void 0, H = o ? (j) => o(j, { ...v.userNode }) : void 0, Y = i ? (j) => i(j, { ...v.userNode }) : void 0, B = l ? (j) => l(j, { ...v.userNode }) : void 0, Z = (j) => {
    const { selectNodesOnDrag: W, nodeDragThreshold: J } = F.getState();
    z && (!W || !E || J > 0) && Za({
      id: e,
      store: F,
      nodeRef: k
    }), t && t(j, { ...v.userNode });
  }, ee = (j) => {
    if (!(n0(j.nativeEvent) || y)) {
      if (Bg.includes(j.key) && z) {
        const W = j.key === "Escape";
        Za({
          id: e,
          store: F,
          unselect: W,
          nodeRef: k
        });
      } else if (E && p.selected && Object.prototype.hasOwnProperty.call(Sl, j.key)) {
        j.preventDefault();
        const { ariaLabelConfig: W } = F.getState();
        F.setState({
          ariaLiveMessage: W["node.a11yDescription.ariaLiveMessage"]({
            direction: j.key.replace("Arrow", "").toLowerCase(),
            x: ~~v.positionAbsolute.x,
            y: ~~v.positionAbsolute.y
          })
        }), I({
          direction: Sl[j.key],
          factor: j.shiftKey ? 4 : 1
        });
      }
    }
  }, X = () => {
    var te;
    if (y || !((te = k.current) != null && te.matches(":focus-visible")))
      return;
    const { transform: j, width: W, height: J, autoPanOnNodeFocus: q, setCenter: G } = F.getState();
    if (!q)
      return;
    sc(/* @__PURE__ */ new Map([[e, p]]), { x: 0, y: 0, width: W, height: J }, j, !0).length > 0 || G(p.position.x + $.width / 2, p.position.y + $.height / 2, {
      zoom: j[2]
    });
  };
  return P.jsx("div", { className: _e([
    "react-flow__node",
    `react-flow__node-${x}`,
    {
      // this is overwritable by passing `nopan` as a class name
      [g]: E
    },
    p.className,
    {
      selected: p.selected,
      selectable: z,
      parent: C,
      draggable: E,
      dragging: b
    }
  ]), ref: k, style: {
    zIndex: v.z,
    transform: `translate(${v.positionAbsolute.x}px,${v.positionAbsolute.y}px)`,
    pointerEvents: N ? "all" : "none",
    visibility: O ? "visible" : "hidden",
    ...p.style,
    ...M
  }, "data-id": e, "data-testid": `rf__node-${e}`, onMouseEnter: T, onMouseMove: R, onMouseLeave: H, onContextMenu: Y, onClick: Z, onDoubleClick: B, onKeyDown: A ? ee : void 0, tabIndex: A ? 0 : void 0, onFocus: A ? X : void 0, role: p.ariaRole ?? (A ? "group" : void 0), "aria-roledescription": "node", "aria-describedby": y ? void 0 : `${C0}-${w}`, "aria-label": p.ariaLabel, ...p.domAttributes, children: P.jsx($2, { value: e, children: P.jsx(S, { id: e, data: p.data, type: x, positionAbsoluteX: v.positionAbsolute.x, positionAbsoluteY: v.positionAbsolute.y, selected: p.selected ?? !1, selectable: z, draggable: E, deletable: p.deletable ?? !0, isConnectable: L, sourcePosition: p.sourcePosition, targetPosition: p.targetPosition, dragging: b, dragHandle: p.dragHandle, zIndex: v.z, parentId: p.parentId, ...$ }) }) });
}
var tE = D.memo(eE);
const nE = (e) => ({
  nodesConnectable: e.nodesConnectable,
  nodesFocusable: e.nodesFocusable,
  elementsSelectable: e.elementsSelectable,
  onError: e.onError
});
function H0(e) {
  const { nodesConnectable: t, nodesFocusable: n, elementsSelectable: r, onError: o } = le(nE, ye), i = K2(e.onlyRenderVisibleElements), l = q2();
  return P.jsx("div", { className: "react-flow__nodes", style: Jl, children: i.map((s) => (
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
    P.jsx(tE, { id: s, nodeTypes: e.nodeTypes, nodeExtent: e.nodeExtent, onClick: e.onNodeClick, onMouseEnter: e.onNodeMouseEnter, onMouseMove: e.onNodeMouseMove, onMouseLeave: e.onNodeMouseLeave, onContextMenu: e.onNodeContextMenu, onDoubleClick: e.onNodeDoubleClick, noDragClassName: e.noDragClassName, noPanClassName: e.noPanClassName, rfId: e.rfId, disableKeyboardA11y: e.disableKeyboardA11y, resizeObserver: l, nodesDraggable: e.nodesDraggable ?? !0, nodesConnectable: t, nodesFocusable: n, elementsSelectable: r, nodeClickDistance: e.nodeClickDistance, onError: o }, s)
  )) });
}
H0.displayName = "NodeRenderer";
const rE = D.memo(H0);
function oE(e) {
  return le(D.useCallback((n) => {
    if (!e)
      return n.edges.map((o) => o.id);
    const r = [];
    if (n.width && n.height)
      for (const o of n.edges) {
        const i = n.nodeLookup.get(o.source), l = n.nodeLookup.get(o.target);
        i && l && jk({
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
const iE = ({ color: e = "none", strokeWidth: t = 1 }) => {
  const n = {
    strokeWidth: t,
    ...e && { stroke: e }
  };
  return P.jsx("polyline", { className: "arrow", style: n, strokeLinecap: "round", fill: "none", strokeLinejoin: "round", points: "-5,-4 0,0 -5,4" });
}, lE = ({ color: e = "none", strokeWidth: t = 1 }) => {
  const n = {
    strokeWidth: t,
    ...e && { stroke: e, fill: e }
  };
  return P.jsx("polyline", { className: "arrowclosed", style: n, strokeLinecap: "round", strokeLinejoin: "round", points: "-5,-4 0,0 -5,4 -5,-4" });
}, Ld = {
  [xl.Arrow]: iE,
  [xl.ArrowClosed]: lE
};
function sE(e) {
  const t = de();
  return D.useMemo(() => {
    var o, i;
    return Object.prototype.hasOwnProperty.call(Ld, e) ? Ld[e] : ((i = (o = t.getState()).onError) == null || i.call(o, "009", mt.error009(e)), null);
  }, [e]);
}
const aE = ({ id: e, type: t, color: n, width: r = 12.5, height: o = 12.5, markerUnits: i = "strokeWidth", strokeWidth: l, orient: s = "auto-start-reverse" }) => {
  const a = sE(t);
  return a ? P.jsx("marker", { className: "react-flow__arrowhead", id: e, markerWidth: `${r}`, markerHeight: `${o}`, viewBox: "-10 -10 20 20", markerUnits: i, orient: s, refX: "0", refY: "0", children: P.jsx(a, { color: n, strokeWidth: l }) }) : null;
}, F0 = ({ defaultColor: e, rfId: t }) => {
  const n = le((i) => i.edges), r = le((i) => i.defaultEdgeOptions), o = D.useMemo(() => Qk(n, {
    id: t,
    defaultColor: e,
    defaultMarkerStart: r == null ? void 0 : r.markerStart,
    defaultMarkerEnd: r == null ? void 0 : r.markerEnd
  }), [n, r, t, e]);
  return o.length ? P.jsx("svg", { className: "react-flow__marker", "aria-hidden": "true", children: P.jsx("defs", { children: o.map((i) => P.jsx(aE, { id: i.id, type: i.type, color: i.color, width: i.width, height: i.height, markerUnits: i.markerUnits, strokeWidth: i.strokeWidth, orient: i.orient }, i.id)) }) }) : null;
};
F0.displayName = "MarkerDefinitions";
var uE = D.memo(F0);
function V0({ x: e, y: t, label: n, labelStyle: r, labelShowBg: o = !0, labelBgStyle: i, labelBgPadding: l = [2, 4], labelBgBorderRadius: s = 2, children: a, className: u, ...f }) {
  const [d, c] = D.useState({ x: 1, y: 0, width: 0, height: 0 }), g = _e(["react-flow__edge-textwrapper", u]), y = D.useRef(null);
  return D.useEffect(() => {
    if (y.current) {
      const w = y.current.getBBox();
      c({
        x: w.x,
        y: w.y,
        width: w.width,
        height: w.height
      });
    }
  }, [n]), n ? P.jsxs("g", { transform: `translate(${e - d.width / 2} ${t - d.height / 2})`, className: g, visibility: d.width ? "visible" : "hidden", ...f, children: [o && P.jsx("rect", { width: d.width + 2 * l[0], x: -l[0], y: -l[1], height: d.height + 2 * l[1], className: "react-flow__edge-textbg", style: i, rx: s, ry: s }), P.jsx("text", { className: "react-flow__edge-text", y: d.height / 2, dy: "0.3em", ref: y, style: r, children: n }), a] }) : null;
}
V0.displayName = "EdgeText";
const cE = D.memo(V0);
function es({ path: e, labelX: t, labelY: n, label: r, labelStyle: o, labelShowBg: i, labelBgStyle: l, labelBgPadding: s, labelBgBorderRadius: a, interactionWidth: u = 20, ...f }) {
  return P.jsxs(P.Fragment, { children: [P.jsx("path", { ...f, d: e, fill: "none", className: _e(["react-flow__edge-path", f.className]) }), u ? P.jsx("path", { d: e, fill: "none", strokeOpacity: 0, strokeWidth: u, className: "react-flow__edge-interaction" }) : null, r && ft(t) && ft(n) ? P.jsx(cE, { x: t, y: n, label: r, labelStyle: o, labelShowBg: i, labelBgStyle: l, labelBgPadding: s, labelBgBorderRadius: a }) : null] });
}
function Ad({ pos: e, x1: t, y1: n, x2: r, y2: o }) {
  return e === Q.Left || e === Q.Right ? [0.5 * (t + r), n] : [t, 0.5 * (n + o)];
}
function B0({ sourceX: e, sourceY: t, sourcePosition: n = Q.Bottom, targetX: r, targetY: o, targetPosition: i = Q.Top }) {
  const [l, s] = Ad({
    pos: n,
    x1: e,
    y1: t,
    x2: r,
    y2: o
  }), [a, u] = Ad({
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
    targetControlX: a,
    targetControlY: u
  });
  return [
    `M${e},${t} C${l},${s} ${a},${u} ${r},${o}`,
    f,
    d,
    c,
    g
  ];
}
function W0(e) {
  return D.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, sourcePosition: l, targetPosition: s, label: a, labelStyle: u, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: _, interactionWidth: h }) => {
    const [m, p, v] = B0({
      sourceX: n,
      sourceY: r,
      sourcePosition: l,
      targetX: o,
      targetY: i,
      targetPosition: s
    }), C = e.isInternal ? void 0 : t;
    return P.jsx(es, { id: C, path: m, labelX: p, labelY: v, label: a, labelStyle: u, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: _, interactionWidth: h });
  });
}
const fE = W0({ isInternal: !1 }), U0 = W0({ isInternal: !0 });
fE.displayName = "SimpleBezierEdge";
U0.displayName = "SimpleBezierEdgeInternal";
function Y0(e) {
  return D.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, label: l, labelStyle: s, labelShowBg: a, labelBgStyle: u, labelBgPadding: f, labelBgBorderRadius: d, style: c, sourcePosition: g = Q.Bottom, targetPosition: y = Q.Top, markerEnd: w, markerStart: _, pathOptions: h, interactionWidth: m }) => {
    const [p, v, C] = Xa({
      sourceX: n,
      sourceY: r,
      sourcePosition: g,
      targetX: o,
      targetY: i,
      targetPosition: y,
      borderRadius: h == null ? void 0 : h.borderRadius,
      offset: h == null ? void 0 : h.offset,
      stepPosition: h == null ? void 0 : h.stepPosition
    }), x = e.isInternal ? void 0 : t;
    return P.jsx(es, { id: x, path: p, labelX: v, labelY: C, label: l, labelStyle: s, labelShowBg: a, labelBgStyle: u, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: w, markerStart: _, interactionWidth: m });
  });
}
const X0 = Y0({ isInternal: !1 }), Q0 = Y0({ isInternal: !0 });
X0.displayName = "SmoothStepEdge";
Q0.displayName = "SmoothStepEdgeInternal";
function G0(e) {
  return D.memo(({ id: t, ...n }) => {
    var o;
    const r = e.isInternal ? void 0 : t;
    return P.jsx(X0, { ...n, id: r, pathOptions: D.useMemo(() => {
      var i;
      return { borderRadius: 0, offset: (i = n.pathOptions) == null ? void 0 : i.offset };
    }, [(o = n.pathOptions) == null ? void 0 : o.offset]) });
  });
}
const dE = G0({ isInternal: !1 }), K0 = G0({ isInternal: !0 });
dE.displayName = "StepEdge";
K0.displayName = "StepEdgeInternal";
function Z0(e) {
  return D.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, label: l, labelStyle: s, labelShowBg: a, labelBgStyle: u, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: g, markerStart: y, interactionWidth: w }) => {
    const [_, h, m] = s0({ sourceX: n, sourceY: r, targetX: o, targetY: i }), p = e.isInternal ? void 0 : t;
    return P.jsx(es, { id: p, path: _, labelX: h, labelY: m, label: l, labelStyle: s, labelShowBg: a, labelBgStyle: u, labelBgPadding: f, labelBgBorderRadius: d, style: c, markerEnd: g, markerStart: y, interactionWidth: w });
  });
}
const hE = Z0({ isInternal: !1 }), q0 = Z0({ isInternal: !0 });
hE.displayName = "StraightEdge";
q0.displayName = "StraightEdgeInternal";
function J0(e) {
  return D.memo(({ id: t, sourceX: n, sourceY: r, targetX: o, targetY: i, sourcePosition: l = Q.Bottom, targetPosition: s = Q.Top, label: a, labelStyle: u, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: _, pathOptions: h, interactionWidth: m }) => {
    const [p, v, C] = i0({
      sourceX: n,
      sourceY: r,
      sourcePosition: l,
      targetX: o,
      targetY: i,
      targetPosition: s,
      curvature: h == null ? void 0 : h.curvature
    }), x = e.isInternal ? void 0 : t;
    return P.jsx(es, { id: x, path: p, labelX: v, labelY: C, label: a, labelStyle: u, labelShowBg: f, labelBgStyle: d, labelBgPadding: c, labelBgBorderRadius: g, style: y, markerEnd: w, markerStart: _, interactionWidth: m });
  });
}
const pE = J0({ isInternal: !1 }), em = J0({ isInternal: !0 });
pE.displayName = "BezierEdge";
em.displayName = "BezierEdgeInternal";
const Dd = {
  default: em,
  straight: q0,
  step: K0,
  smoothstep: Q0,
  simplebezier: U0
}, Rd = {
  sourceX: null,
  sourceY: null,
  targetX: null,
  targetY: null,
  sourcePosition: null,
  targetPosition: null,
  zIndex: void 0
}, gE = (e, t, n) => n === Q.Left ? e - t : n === Q.Right ? e + t : e, mE = (e, t, n) => n === Q.Top ? e - t : n === Q.Bottom ? e + t : e, Od = "react-flow__edgeupdater";
function jd({ position: e, centerX: t, centerY: n, radius: r = 10, onMouseDown: o, onMouseEnter: i, onMouseOut: l, type: s }) {
  return P.jsx("circle", { onMouseDown: o, onMouseEnter: i, onMouseOut: l, className: _e([Od, `${Od}-${s}`]), cx: gE(t, r, e), cy: mE(n, r, e), r, stroke: "transparent", fill: "transparent" });
}
function yE({ isReconnectable: e, reconnectRadius: t, edge: n, sourceX: r, sourceY: o, targetX: i, targetY: l, sourcePosition: s, targetPosition: a, onReconnect: u, onReconnectStart: f, onReconnectEnd: d, setReconnecting: c, setUpdateHover: g }) {
  const y = de(), w = (v, C) => {
    if (v.button !== 0)
      return;
    const { autoPanOnConnect: x, domNode: S, connectionMode: E, connectionRadius: z, lib: L, onConnectStart: A, cancelConnection: F, nodeLookup: O, rfId: k, panBy: b, updateConnection: I } = y.getState(), $ = C.type === "target", M = (R, H) => {
      c(!1), d == null || d(R, n, C.type, H);
    }, N = (R) => u == null ? void 0 : u(n, R), T = (R, H) => {
      c(!0), f == null || f(v, n, C.type), A == null || A(R, H);
    };
    Ka.onPointerDown(v.nativeEvent, {
      autoPanOnConnect: x,
      connectionMode: E,
      connectionRadius: z,
      domNode: S,
      handleId: C.id,
      nodeId: C.nodeId,
      nodeLookup: O,
      isTarget: $,
      edgeUpdaterType: C.type,
      lib: L,
      flowId: k,
      cancelConnection: F,
      panBy: b,
      isValidConnection: (...R) => {
        var H, Y;
        return ((Y = (H = y.getState()).isValidConnection) == null ? void 0 : Y.call(H, ...R)) ?? !0;
      },
      onConnect: N,
      onConnectStart: T,
      onConnectEnd: (...R) => {
        var H, Y;
        return (Y = (H = y.getState()).onConnectEnd) == null ? void 0 : Y.call(H, ...R);
      },
      onReconnectEnd: M,
      updateConnection: I,
      getTransform: () => y.getState().transform,
      getFromHandle: () => y.getState().connection.fromHandle,
      dragThreshold: y.getState().connectionDragThreshold,
      handleDomNode: v.currentTarget
    });
  }, _ = (v) => w(v, { nodeId: n.target, id: n.targetHandle ?? null, type: "target" }), h = (v) => w(v, { nodeId: n.source, id: n.sourceHandle ?? null, type: "source" }), m = () => g(!0), p = () => g(!1);
  return P.jsxs(P.Fragment, { children: [(e === !0 || e === "source") && P.jsx(jd, { position: s, centerX: r, centerY: o, radius: t, onMouseDown: _, onMouseEnter: m, onMouseOut: p, type: "source" }), (e === !0 || e === "target") && P.jsx(jd, { position: a, centerX: i, centerY: l, radius: t, onMouseDown: h, onMouseEnter: m, onMouseOut: p, type: "target" })] });
}
function vE({ id: e, edgesFocusable: t, edgesReconnectable: n, elementsSelectable: r, onClick: o, onDoubleClick: i, onContextMenu: l, onMouseEnter: s, onMouseMove: a, onMouseLeave: u, reconnectRadius: f, onReconnect: d, onReconnectStart: c, onReconnectEnd: g, rfId: y, edgeTypes: w, noPanClassName: _, onError: h, disableKeyboardA11y: m }) {
  let p = le((G) => G.edgeLookup.get(e));
  const v = le((G) => G.defaultEdgeOptions);
  p = v ? { ...v, ...p } : p;
  let C = p.type || "default", x = (w == null ? void 0 : w[C]) || Dd[C];
  x === void 0 && (h == null || h("011", mt.error011(C)), C = "default", x = (w == null ? void 0 : w.default) || Dd.default);
  const S = !!(p.focusable || t && typeof p.focusable > "u"), E = typeof d < "u" && (p.reconnectable || n && typeof p.reconnectable > "u"), z = !!(p.selectable || r && typeof p.selectable > "u"), L = D.useRef(null), [A, F] = D.useState(!1), [O, k] = D.useState(!1), b = de(), { zIndex: I = p.zIndex, sourceX: $, sourceY: M, targetX: N, targetY: T, sourcePosition: R, targetPosition: H } = le(D.useCallback((G) => {
    const K = G.nodeLookup.get(p.source), te = G.nodeLookup.get(p.target);
    if (!K || !te)
      return Rd;
    const ne = Xk({
      id: e,
      sourceNode: K,
      targetNode: te,
      sourceHandle: p.sourceHandle || null,
      targetHandle: p.targetHandle || null,
      connectionMode: G.connectionMode,
      onError: h
    }), oe = Ok({
      selected: p.selected,
      zIndex: p.zIndex,
      sourceNode: K,
      targetNode: te,
      elevateOnSelect: G.elevateEdgesOnSelect,
      zIndexMode: G.zIndexMode
    });
    return {
      ...ne || Rd,
      zIndex: oe
    };
  }, [p.source, p.target, p.sourceHandle, p.targetHandle, p.selected, p.zIndex, h]), ye), Y = D.useMemo(() => p.markerStart ? `url('#${Qa(p.markerStart, y)}')` : void 0, [p.markerStart, y]), B = D.useMemo(() => p.markerEnd ? `url('#${Qa(p.markerEnd, y)}')` : void 0, [p.markerEnd, y]);
  if (p.hidden || $ === null || M === null || N === null || T === null)
    return null;
  const Z = (G) => {
    var oe;
    const { addSelectedEdges: K, unselectNodesAndEdges: te, multiSelectionActive: ne } = b.getState();
    z && (b.setState({ nodesSelectionActive: !1 }), p.selected && ne ? (te({ nodes: [], edges: [p] }), (oe = L.current) == null || oe.blur()) : K([e])), o && o(G, p);
  }, ee = i ? (G) => {
    i(G, { ...p });
  } : void 0, X = l ? (G) => {
    l(G, { ...p });
  } : void 0, j = s ? (G) => {
    s(G, { ...p });
  } : void 0, W = a ? (G) => {
    a(G, { ...p });
  } : void 0, J = u ? (G) => {
    u(G, { ...p });
  } : void 0, q = (G) => {
    var K;
    if (!m && Bg.includes(G.key) && z) {
      const { unselectNodesAndEdges: te, addSelectedEdges: ne } = b.getState();
      G.key === "Escape" ? ((K = L.current) == null || K.blur(), te({ edges: [p] })) : ne([e]);
    }
  };
  return P.jsx("svg", { style: { zIndex: I }, children: P.jsxs("g", { className: _e([
    "react-flow__edge",
    `react-flow__edge-${C}`,
    p.className,
    _,
    {
      selected: p.selected,
      animated: p.animated,
      inactive: !z && !o,
      updating: A,
      selectable: z
    }
  ]), onClick: Z, onDoubleClick: ee, onContextMenu: X, onMouseEnter: j, onMouseMove: W, onMouseLeave: J, onKeyDown: S ? q : void 0, tabIndex: S ? 0 : void 0, role: p.ariaRole ?? (S ? "group" : "img"), "aria-roledescription": "edge", "data-id": e, "data-testid": `rf__edge-${e}`, "aria-label": p.ariaLabel === null ? void 0 : p.ariaLabel || `Edge from ${p.source} to ${p.target}`, "aria-describedby": S ? `${N0}-${y}` : void 0, ref: L, ...p.domAttributes, children: [!O && P.jsx(x, { id: e, source: p.source, target: p.target, type: p.type, selected: p.selected, animated: p.animated, selectable: z, deletable: p.deletable ?? !0, label: p.label, labelStyle: p.labelStyle, labelShowBg: p.labelShowBg, labelBgStyle: p.labelBgStyle, labelBgPadding: p.labelBgPadding, labelBgBorderRadius: p.labelBgBorderRadius, sourceX: $, sourceY: M, targetX: N, targetY: T, sourcePosition: R, targetPosition: H, data: p.data, style: p.style, sourceHandleId: p.sourceHandle, targetHandleId: p.targetHandle, markerStart: Y, markerEnd: B, pathOptions: "pathOptions" in p ? p.pathOptions : void 0, interactionWidth: p.interactionWidth }), E && P.jsx(yE, { edge: p, isReconnectable: E, reconnectRadius: f, onReconnect: d, onReconnectStart: c, onReconnectEnd: g, sourceX: $, sourceY: M, targetX: N, targetY: T, sourcePosition: R, targetPosition: H, setUpdateHover: F, setReconnecting: k })] }) });
}
var wE = D.memo(vE);
const xE = (e) => ({
  edgesFocusable: e.edgesFocusable,
  edgesReconnectable: e.edgesReconnectable,
  elementsSelectable: e.elementsSelectable,
  connectionMode: e.connectionMode,
  onError: e.onError
});
function tm({ defaultMarkerColor: e, onlyRenderVisibleElements: t, rfId: n, edgeTypes: r, noPanClassName: o, onReconnect: i, onEdgeContextMenu: l, onEdgeMouseEnter: s, onEdgeMouseMove: a, onEdgeMouseLeave: u, onEdgeClick: f, reconnectRadius: d, onEdgeDoubleClick: c, onReconnectStart: g, onReconnectEnd: y, disableKeyboardA11y: w }) {
  const { edgesFocusable: _, edgesReconnectable: h, elementsSelectable: m, onError: p } = le(xE, ye), v = oE(t);
  return P.jsxs("div", { className: "react-flow__edges", children: [P.jsx(uE, { defaultColor: e, rfId: n }), v.map((C) => P.jsx(wE, { id: C, edgesFocusable: _, edgesReconnectable: h, elementsSelectable: m, noPanClassName: o, onReconnect: i, onContextMenu: l, onMouseEnter: s, onMouseMove: a, onMouseLeave: u, onClick: f, reconnectRadius: d, onDoubleClick: c, onReconnectStart: g, onReconnectEnd: y, rfId: n, onError: p, edgeTypes: r, disableKeyboardA11y: w }, C))] });
}
tm.displayName = "EdgeRenderer";
const _E = D.memo(tm), Hd = (e) => `translate(${e[0]}px,${e[1]}px) scale(${e[2]})`;
function kE({ children: e }) {
  const t = de(), n = D.useRef(null), [r] = D.useState(() => t.getState().transform);
  return $0(() => {
    let o = null;
    const i = () => {
      const l = t.getState().transform;
      o && l[0] === o[0] && l[1] === o[1] && l[2] === o[2] || (o = l, n.current && (n.current.style.transform = Hd(l)));
    };
    return i(), t.subscribe(i);
  }, [t]), P.jsx("div", { ref: n, className: "react-flow__viewport xyflow__viewport react-flow__container", style: { transform: Hd(r) }, children: e });
}
function SE(e) {
  const t = mc(), n = D.useRef(!1);
  D.useEffect(() => {
    !n.current && t.viewportInitialized && e && (setTimeout(() => e(t), 1), n.current = !0);
  }, [e, t.viewportInitialized]);
}
const EE = (e) => {
  var t;
  return (t = e.panZoom) == null ? void 0 : t.syncViewport;
};
function CE(e) {
  const t = le(EE), n = de();
  return D.useEffect(() => {
    e && (t == null || t(e), n.setState({ transform: [e.x, e.y, e.zoom] }));
  }, [e, t]), null;
}
function NE(e) {
  return e.connection.inProgress ? { ...e.connection, to: Zo(e.connection.to, e.transform) } : { ...e.connection };
}
function ME(e) {
  return NE;
}
function zE(e) {
  const t = ME();
  return le(t, ye);
}
const PE = (e) => ({
  nodesConnectable: e.nodesConnectable,
  isValid: e.connection.isValid,
  inProgress: e.connection.inProgress,
  width: e.width,
  height: e.height
});
function bE({ containerStyle: e, style: t, type: n, component: r }) {
  const { nodesConnectable: o, width: i, height: l, isValid: s, inProgress: a } = le(PE, ye);
  return !(i && o && a) ? null : P.jsx("svg", { style: e, width: i, height: l, className: "react-flow__connectionline react-flow__container", children: P.jsx("g", { className: _e(["react-flow__connection", e0(s)]), children: P.jsx(nm, { style: t, type: n, CustomComponent: r, isValid: s }) }) });
}
const nm = ({ style: e, type: t = tn.Bezier, CustomComponent: n, isValid: r }) => {
  const { inProgress: o, from: i, fromNode: l, fromHandle: s, fromPosition: a, to: u, toNode: f, toHandle: d, toPosition: c, pointer: g } = zE();
  if (!o)
    return;
  if (n)
    return P.jsx(n, { connectionLineType: t, connectionLineStyle: e, fromNode: l, fromHandle: s, fromX: i.x, fromY: i.y, toX: u.x, toY: u.y, fromPosition: a, toPosition: c, connectionStatus: e0(r), toNode: f, toHandle: d, pointer: g });
  let y = "";
  const w = {
    sourceX: i.x,
    sourceY: i.y,
    sourcePosition: a,
    targetX: u.x,
    targetY: u.y,
    targetPosition: c
  };
  switch (t) {
    case tn.Bezier:
      [y] = i0(w);
      break;
    case tn.SimpleBezier:
      [y] = B0(w);
      break;
    case tn.Step:
      [y] = Xa({
        ...w,
        borderRadius: 0
      });
      break;
    case tn.SmoothStep:
      [y] = Xa(w);
      break;
    default:
      [y] = s0(w);
  }
  return P.jsx("path", { d: y, fill: "none", className: "react-flow__connection-path", style: e });
};
nm.displayName = "ConnectionLine";
const IE = {};
function Fd(e = IE) {
  D.useRef(e), de(), D.useEffect(() => {
  }, [e]);
}
function TE() {
  de(), D.useRef(!1), D.useEffect(() => {
  }, []);
}
function rm({ nodeTypes: e, edgeTypes: t, onInit: n, onNodeClick: r, onEdgeClick: o, onNodeDoubleClick: i, onEdgeDoubleClick: l, onNodeMouseEnter: s, onNodeMouseMove: a, onNodeMouseLeave: u, onNodeContextMenu: f, onSelectionContextMenu: d, onSelectionStart: c, onSelectionEnd: g, connectionLineType: y, connectionLineStyle: w, connectionLineComponent: _, connectionLineContainerStyle: h, selectionKeyCode: m, selectionOnDrag: p, selectionMode: v, multiSelectionKeyCode: C, panActivationKeyCode: x, zoomActivationKeyCode: S, deleteKeyCode: E, onlyRenderVisibleElements: z, elementsSelectable: L, defaultViewport: A, translateExtent: F, minZoom: O, maxZoom: k, preventScrolling: b, defaultMarkerColor: I, zoomOnScroll: $, zoomOnPinch: M, panOnScroll: N, panOnScrollSpeed: T, panOnScrollMode: R, zoomOnDoubleClick: H, panOnDrag: Y, autoPanOnSelection: B, onPaneClick: Z, onPaneMouseEnter: ee, onPaneMouseMove: X, onPaneMouseLeave: j, onPaneScroll: W, onPaneContextMenu: J, paneClickDistance: q, nodeClickDistance: G, onEdgeContextMenu: K, onEdgeMouseEnter: te, onEdgeMouseMove: ne, onEdgeMouseLeave: oe, reconnectRadius: ae, onReconnect: Ze, onReconnectStart: wt, onReconnectEnd: xt, noDragClassName: bt, noWheelClassName: Hr, noPanClassName: _n, disableKeyboardA11y: kn, nodeExtent: ot, rfId: It, viewport: Tt, onViewportChange: Sn, nodesDraggable: ts }) {
  return Fd(e), Fd(t), TE(), SE(n), CE(Tt), P.jsx(Q2, { onPaneClick: Z, onPaneMouseEnter: ee, onPaneMouseMove: X, onPaneMouseLeave: j, onPaneContextMenu: J, onPaneScroll: W, paneClickDistance: q, deleteKeyCode: E, selectionKeyCode: m, selectionOnDrag: p, selectionMode: v, onSelectionStart: c, onSelectionEnd: g, multiSelectionKeyCode: C, panActivationKeyCode: x, zoomActivationKeyCode: S, elementsSelectable: L, zoomOnScroll: $, zoomOnPinch: M, zoomOnDoubleClick: H, panOnScroll: N, panOnScrollSpeed: T, panOnScrollMode: R, panOnDrag: Y, autoPanOnSelection: B, defaultViewport: A, translateExtent: F, minZoom: O, maxZoom: k, onSelectionContextMenu: d, preventScrolling: b, noDragClassName: bt, noWheelClassName: Hr, noPanClassName: _n, disableKeyboardA11y: kn, onViewportChange: Sn, isControlledViewport: !!Tt, children: P.jsxs(kE, { children: [P.jsx(_E, { edgeTypes: t, onEdgeClick: o, onEdgeDoubleClick: l, onReconnect: Ze, onReconnectStart: wt, onReconnectEnd: xt, onlyRenderVisibleElements: z, onEdgeContextMenu: K, onEdgeMouseEnter: te, onEdgeMouseMove: ne, onEdgeMouseLeave: oe, reconnectRadius: ae, defaultMarkerColor: I, noPanClassName: _n, disableKeyboardA11y: kn, rfId: It }), P.jsx(bE, { style: w, type: y, component: _, containerStyle: h }), P.jsx("div", { className: "react-flow__edgelabel-renderer" }), P.jsx(rE, { nodeTypes: e, onNodeClick: r, onNodeDoubleClick: i, onNodeMouseEnter: s, onNodeMouseMove: a, onNodeMouseLeave: u, onNodeContextMenu: f, nodeClickDistance: G, onlyRenderVisibleElements: z, noPanClassName: _n, noDragClassName: bt, disableKeyboardA11y: kn, nodeExtent: ot, rfId: It, nodesDraggable: ts }), P.jsx("div", { className: "react-flow__viewport-portal" })] }) });
}
rm.displayName = "GraphView";
const $E = D.memo(rm), LE = Zg(), Vd = ({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, width: o, height: i, fitView: l, fitViewOptions: s, minZoom: a = 0.5, maxZoom: u = 2, nodeOrigin: f, nodeExtent: d, zIndexMode: c = "basic" } = {}) => {
  const g = /* @__PURE__ */ new Map(), y = /* @__PURE__ */ new Map(), w = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Map(), h = r ?? t ?? [], m = n ?? e ?? [], p = f ?? [0, 0], v = d ?? Do;
  c0(w, _, h);
  const { nodesInitialized: C } = Ga(m, g, y, {
    nodeOrigin: p,
    nodeExtent: v,
    zIndexMode: c
  });
  let x = [0, 0, 1];
  if (l && o && i) {
    const S = Go(g, {
      filter: (A) => !!((A.width || A.initialWidth) && (A.height || A.initialHeight))
    }), { x: E, y: z, zoom: L } = uc(S, o, i, a, u, (s == null ? void 0 : s.padding) ?? 0.1);
    x = [E, z, L];
  }
  return {
    rfId: "1",
    width: o ?? 0,
    height: i ?? 0,
    transform: x,
    nodes: m,
    nodesInitialized: C,
    nodeLookup: g,
    parentLookup: y,
    edges: h,
    edgeLookup: _,
    connectionLookup: w,
    onNodesChange: null,
    onEdgesChange: null,
    hasDefaultNodes: n !== void 0,
    hasDefaultEdges: r !== void 0,
    panZoom: null,
    minZoom: a,
    maxZoom: u,
    translateExtent: Do,
    nodeExtent: v,
    nodesSelectionActive: !1,
    userSelectionActive: !1,
    userSelectionRect: null,
    connectionMode: Ir.Strict,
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
    onError: LE,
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
}, AE = ({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, width: o, height: i, fitView: l, fitViewOptions: s, minZoom: a, maxZoom: u, nodeOrigin: f, nodeExtent: d, zIndexMode: c }) => KS((g, y) => {
  async function w() {
    const { nodeLookup: _, panZoom: h, fitViewOptions: m, fitViewResolver: p, width: v, height: C, minZoom: x, maxZoom: S } = y();
    h && (await Ik({
      nodes: _,
      width: v,
      height: C,
      panZoom: h,
      minZoom: x,
      maxZoom: S
    }, m), p == null || p.resolve(!0), g({ fitViewResolver: null }));
  }
  return {
    ...Vd({
      nodes: e,
      edges: t,
      width: o,
      height: i,
      fitView: l,
      fitViewOptions: s,
      minZoom: a,
      maxZoom: u,
      nodeOrigin: f,
      nodeExtent: d,
      defaultNodes: n,
      defaultEdges: r,
      zIndexMode: c
    }),
    setNodes: (_) => {
      const { nodeLookup: h, parentLookup: m, nodeOrigin: p, nodeExtent: v, elevateNodesOnSelect: C, fitViewQueued: x, zIndexMode: S, nodesSelectionActive: E } = y(), { nodesInitialized: z, hasSelectedNodes: L } = Ga(_, h, m, {
        nodeOrigin: p,
        nodeExtent: v,
        elevateNodesOnSelect: C,
        checkEquality: !0,
        zIndexMode: S
      }), A = E && L;
      x && z ? (w(), g({
        nodes: _,
        nodesInitialized: z,
        fitViewQueued: !1,
        fitViewOptions: void 0,
        nodesSelectionActive: A
      })) : g({ nodes: _, nodesInitialized: z, nodesSelectionActive: A });
    },
    setEdges: (_) => {
      const { connectionLookup: h, edgeLookup: m } = y();
      c0(h, m, _), g({ edges: _ });
    },
    setDefaultNodesAndEdges: (_, h) => {
      if (_) {
        const { setNodes: m } = y();
        m(_), g({ hasDefaultNodes: !0 });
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
    updateNodeInternals: (_) => {
      const { triggerNodeChanges: h, nodeLookup: m, parentLookup: p, domNode: v, nodeOrigin: C, nodeExtent: x, debug: S, fitViewQueued: E, zIndexMode: z } = y(), { changes: L, updatedInternals: A } = tS(_, m, p, v, C, x, z);
      A && (Zk(m, p, { nodeOrigin: C, nodeExtent: x, zIndexMode: z }), E ? (w(), g({ fitViewQueued: !1, fitViewOptions: void 0 })) : g({}), (L == null ? void 0 : L.length) > 0 && (S && console.log("React Flow: trigger node changes", L), h == null || h(L)));
    },
    updateNodePositions: (_, h = !1) => {
      const m = [];
      let p = [];
      const { nodeLookup: v, triggerNodeChanges: C, connection: x, updateConnection: S, onNodesChangeMiddlewareMap: E } = y();
      for (const [z, L] of _) {
        const A = v.get(z), F = !!(A != null && A.expandParent && (A != null && A.parentId) && (L != null && L.position)), O = {
          id: z,
          type: "position",
          position: F ? {
            x: Math.max(0, L.position.x),
            y: Math.max(0, L.position.y)
          } : L.position,
          dragging: h
        };
        if (A && x.inProgress && x.fromNode.id === A.id) {
          const k = Yn(A, x.fromHandle, Q.Left, !0);
          S({ ...x, from: k });
        }
        F && A.parentId && m.push({
          id: z,
          parentId: A.parentId,
          rect: {
            ...L.internals.positionAbsolute,
            width: L.measured.width ?? 0,
            height: L.measured.height ?? 0
          }
        }), p.push(O);
      }
      if (m.length > 0) {
        const { parentLookup: z, nodeOrigin: L } = y(), A = gc(m, v, z, L);
        p.push(...A);
      }
      for (const z of E.values())
        p = z(p);
      C(p);
    },
    triggerNodeChanges: (_) => {
      const { onNodesChange: h, setNodes: m, nodes: p, hasDefaultNodes: v, debug: C } = y();
      if (_ != null && _.length) {
        if (v) {
          const x = P0(_, p);
          m(x);
        }
        C && console.log("React Flow: trigger node changes", _), h == null || h(_);
      }
    },
    triggerEdgeChanges: (_) => {
      const { onEdgesChange: h, setEdges: m, edges: p, hasDefaultEdges: v, debug: C } = y();
      if (_ != null && _.length) {
        if (v) {
          const x = b0(_, p);
          m(x);
        }
        C && console.log("React Flow: trigger edge changes", _), h == null || h(_);
      }
    },
    addSelectedNodes: (_) => {
      const { multiSelectionActive: h, edgeLookup: m, nodeLookup: p, triggerNodeChanges: v, triggerEdgeChanges: C } = y();
      if (h) {
        const x = _.map((S) => Nn(S, !0));
        v(x);
        return;
      }
      v(ur(p, /* @__PURE__ */ new Set([..._]))), C(ur(m));
    },
    addSelectedEdges: (_) => {
      const { multiSelectionActive: h, edgeLookup: m, nodeLookup: p, triggerNodeChanges: v, triggerEdgeChanges: C } = y();
      if (h) {
        const x = _.map((S) => Nn(S, !0));
        C(x);
        return;
      }
      C(ur(m, /* @__PURE__ */ new Set([..._]))), v(ur(p, /* @__PURE__ */ new Set()));
    },
    unselectNodesAndEdges: ({ nodes: _, edges: h } = {}) => {
      const { edges: m, nodes: p, nodeLookup: v, triggerNodeChanges: C, triggerEdgeChanges: x } = y(), S = _ || p, E = h || m, z = [];
      for (const A of S)
        A.selected && z.push(Nn(A.id, !1));
      const L = [];
      for (const A of E)
        A.selected && L.push(Nn(A.id, !1));
      C(z), x(L);
    },
    setMinZoom: (_) => {
      const { panZoom: h, maxZoom: m } = y();
      h == null || h.setScaleExtent([_, m]), g({ minZoom: _ });
    },
    setMaxZoom: (_) => {
      const { panZoom: h, minZoom: m } = y();
      h == null || h.setScaleExtent([m, _]), g({ maxZoom: _ });
    },
    setTranslateExtent: (_) => {
      var h;
      (h = y().panZoom) == null || h.setTranslateExtent(_), g({ translateExtent: _ });
    },
    resetSelectedElements: () => {
      const { edges: _, nodes: h, triggerNodeChanges: m, triggerEdgeChanges: p, elementsSelectable: v } = y();
      if (!v)
        return;
      const C = h.reduce((S, E) => E.selected ? [...S, Nn(E.id, !1)] : S, []), x = _.reduce((S, E) => E.selected ? [...S, Nn(E.id, !1)] : S, []);
      m(C), p(x);
    },
    setNodeExtent: (_) => {
      const { nodes: h, nodeLookup: m, parentLookup: p, nodeOrigin: v, elevateNodesOnSelect: C, nodeExtent: x, zIndexMode: S } = y();
      _[0][0] === x[0][0] && _[0][1] === x[0][1] && _[1][0] === x[1][0] && _[1][1] === x[1][1] || (Ga(h, m, p, {
        nodeOrigin: v,
        nodeExtent: _,
        elevateNodesOnSelect: C,
        checkEquality: !1,
        zIndexMode: S
      }), g({ nodeExtent: _ }));
    },
    panBy: (_) => {
      const { transform: h, width: m, height: p, panZoom: v, translateExtent: C } = y();
      return nS({ delta: _, panZoom: v, transform: h, translateExtent: C, width: m, height: p });
    },
    setCenter: async (_, h, m) => {
      const { width: p, height: v, maxZoom: C, panZoom: x } = y();
      if (!x)
        return !1;
      const S = typeof (m == null ? void 0 : m.zoom) < "u" ? m.zoom : C;
      return await x.setViewport({
        x: p / 2 - _ * S,
        y: v / 2 - h * S,
        zoom: S
      }, { duration: m == null ? void 0 : m.duration, ease: m == null ? void 0 : m.ease, interpolate: m == null ? void 0 : m.interpolate }), !0;
    },
    cancelConnection: () => {
      g({
        connection: { ...Ug }
      });
    },
    updateConnection: (_) => {
      g({ connection: _ });
    },
    reset: () => g({ ...Vd() })
  };
}, Object.is);
function DE({ initialNodes: e, initialEdges: t, defaultNodes: n, defaultEdges: r, initialWidth: o, initialHeight: i, initialMinZoom: l, initialMaxZoom: s, initialFitViewOptions: a, fitView: u, nodeOrigin: f, nodeExtent: d, zIndexMode: c, children: g }) {
  const [y] = D.useState(() => AE({
    nodes: e,
    edges: t,
    defaultNodes: n,
    defaultEdges: r,
    width: o,
    height: i,
    fitView: u,
    minZoom: l,
    maxZoom: s,
    fitViewOptions: a,
    nodeOrigin: f,
    nodeExtent: d,
    zIndexMode: c
  }));
  return P.jsx(ZS, { value: y, children: P.jsx(x2, { children: P.jsx(A2, { children: g }) }) });
}
function RE({ children: e, nodes: t, edges: n, defaultNodes: r, defaultEdges: o, width: i, height: l, fitView: s, fitViewOptions: a, minZoom: u, maxZoom: f, nodeOrigin: d, nodeExtent: c, zIndexMode: g }) {
  return D.useContext(Zl) ? P.jsx(P.Fragment, { children: e }) : P.jsx(DE, { initialNodes: t, initialEdges: n, defaultNodes: r, defaultEdges: o, initialWidth: i, initialHeight: l, fitView: s, initialFitViewOptions: a, initialMinZoom: u, initialMaxZoom: f, nodeOrigin: d, nodeExtent: c, zIndexMode: g, children: e });
}
const OE = {
  width: "100%",
  height: "100%",
  overflow: "hidden",
  position: "relative",
  zIndex: 0
};
function jE({ nodes: e, edges: t, defaultNodes: n, defaultEdges: r, className: o, nodeTypes: i, edgeTypes: l, onNodeClick: s, onEdgeClick: a, onInit: u, onMove: f, onMoveStart: d, onMoveEnd: c, onConnect: g, onConnectStart: y, onConnectEnd: w, onClickConnectStart: _, onClickConnectEnd: h, onNodeMouseEnter: m, onNodeMouseMove: p, onNodeMouseLeave: v, onNodeContextMenu: C, onNodeDoubleClick: x, onNodeDragStart: S, onNodeDrag: E, onNodeDragStop: z, onNodesDelete: L, onEdgesDelete: A, onDelete: F, onSelectionChange: O, onSelectionDragStart: k, onSelectionDrag: b, onSelectionDragStop: I, onSelectionContextMenu: $, onSelectionStart: M, onSelectionEnd: N, onBeforeDelete: T, connectionMode: R, connectionLineType: H = tn.Bezier, connectionLineStyle: Y, connectionLineComponent: B, connectionLineContainerStyle: Z, deleteKeyCode: ee = "Backspace", selectionKeyCode: X = "Shift", selectionOnDrag: j = !1, selectionMode: W = Ro.Full, panActivationKeyCode: J = "Space", multiSelectionKeyCode: q = jo() ? "Meta" : "Control", zoomActivationKeyCode: G = jo() ? "Meta" : "Control", snapToGrid: K, snapGrid: te, onlyRenderVisibleElements: ne = !1, selectNodesOnDrag: oe, nodesDraggable: ae, autoPanOnNodeFocus: Ze, nodesConnectable: wt, nodesFocusable: xt, nodeOrigin: bt = M0, edgesFocusable: Hr, edgesReconnectable: _n, elementsSelectable: kn = !0, defaultViewport: ot = c2, minZoom: It = 0.5, maxZoom: Tt = 2, translateExtent: Sn = Do, preventScrolling: ts = !0, nodeExtent: ns, defaultMarkerColor: hm = "#b1b1b7", zoomOnScroll: pm = !0, zoomOnPinch: gm = !0, panOnScroll: mm = !1, panOnScrollSpeed: ym = 0.5, panOnScrollMode: vm = An.Free, zoomOnDoubleClick: wm = !0, panOnDrag: xm = !0, onPaneClick: _m, onPaneMouseEnter: km, onPaneMouseMove: Sm, onPaneMouseLeave: Em, onPaneScroll: Cm, onPaneContextMenu: Nm, paneClickDistance: Mm = 1, nodeClickDistance: zm = 0, children: Pm, onReconnect: bm, onReconnectStart: Im, onReconnectEnd: Tm, onEdgeContextMenu: $m, onEdgeDoubleClick: Lm, onEdgeMouseEnter: Am, onEdgeMouseMove: Dm, onEdgeMouseLeave: Rm, reconnectRadius: Om = 10, onNodesChange: jm, onEdgesChange: Hm, noDragClassName: Fm = "nodrag", noWheelClassName: Vm = "nowheel", noPanClassName: vc = "nopan", fitView: wc, fitViewOptions: xc, connectOnClick: Bm, attributionPosition: Wm, proOptions: Um, defaultEdgeOptions: Ym, elevateNodesOnSelect: Xm = !0, elevateEdgesOnSelect: Qm = !1, disableKeyboardA11y: _c = !1, autoPanOnConnect: Gm, autoPanOnNodeDrag: Km, autoPanOnSelection: Zm = !0, autoPanSpeed: qm, connectionRadius: Jm, isValidConnection: ey, onError: ty, style: ny, id: kc, nodeDragThreshold: ry, connectionDragThreshold: oy, viewport: iy, onViewportChange: ly, width: sy, height: ay, colorMode: uy = "light", debug: cy, onScroll: qo, ariaLabelConfig: fy, zIndexMode: Sc = "basic", ...dy }, hy) {
  const rs = kc || "1", py = p2(uy), gy = D.useCallback((Ec) => {
    Ec.currentTarget.scrollTo({ top: 0, left: 0, behavior: "instant" }), qo == null || qo(Ec);
  }, [qo]);
  return P.jsx("div", { "data-testid": "rf__wrapper", ...dy, onScroll: gy, style: { ...ny, ...OE }, ref: hy, className: _e(["react-flow", o, py]), id: kc, role: "application", children: P.jsxs(RE, { nodes: e, edges: t, width: sy, height: ay, fitView: wc, fitViewOptions: xc, minZoom: It, maxZoom: Tt, nodeOrigin: bt, nodeExtent: ns, zIndexMode: Sc, children: [P.jsx(h2, { nodes: e, edges: t, defaultNodes: n, defaultEdges: r, onConnect: g, onConnectStart: y, onConnectEnd: w, onClickConnectStart: _, onClickConnectEnd: h, nodesDraggable: ae, autoPanOnNodeFocus: Ze, nodesConnectable: wt, nodesFocusable: xt, edgesFocusable: Hr, edgesReconnectable: _n, elementsSelectable: kn, elevateNodesOnSelect: Xm, elevateEdgesOnSelect: Qm, minZoom: It, maxZoom: Tt, nodeExtent: ns, onNodesChange: jm, onEdgesChange: Hm, snapToGrid: K, snapGrid: te, connectionMode: R, translateExtent: Sn, connectOnClick: Bm, defaultEdgeOptions: Ym, fitView: wc, fitViewOptions: xc, onNodesDelete: L, onEdgesDelete: A, onDelete: F, onNodeDragStart: S, onNodeDrag: E, onNodeDragStop: z, onSelectionDrag: b, onSelectionDragStart: k, onSelectionDragStop: I, onMove: f, onMoveStart: d, onMoveEnd: c, noPanClassName: vc, nodeOrigin: bt, rfId: rs, autoPanOnConnect: Gm, autoPanOnNodeDrag: Km, autoPanSpeed: qm, onError: ty, connectionRadius: Jm, isValidConnection: ey, selectNodesOnDrag: oe, nodeDragThreshold: ry, connectionDragThreshold: oy, onBeforeDelete: T, debug: cy, ariaLabelConfig: fy, zIndexMode: Sc }), P.jsx($E, { onInit: u, onNodeClick: s, onEdgeClick: a, onNodeMouseEnter: m, onNodeMouseMove: p, onNodeMouseLeave: v, onNodeContextMenu: C, onNodeDoubleClick: x, nodeTypes: i, edgeTypes: l, connectionLineType: H, connectionLineStyle: Y, connectionLineComponent: B, connectionLineContainerStyle: Z, selectionKeyCode: X, selectionOnDrag: j, selectionMode: W, deleteKeyCode: ee, multiSelectionKeyCode: q, panActivationKeyCode: J, zoomActivationKeyCode: G, onlyRenderVisibleElements: ne, defaultViewport: ot, translateExtent: Sn, minZoom: It, maxZoom: Tt, preventScrolling: ts, zoomOnScroll: pm, zoomOnPinch: gm, zoomOnDoubleClick: wm, panOnScroll: mm, panOnScrollSpeed: ym, panOnScrollMode: vm, panOnDrag: xm, autoPanOnSelection: Zm, onPaneClick: _m, onPaneMouseEnter: km, onPaneMouseMove: Sm, onPaneMouseLeave: Em, onPaneScroll: Cm, onPaneContextMenu: Nm, paneClickDistance: Mm, nodeClickDistance: zm, onSelectionContextMenu: $, onSelectionStart: M, onSelectionEnd: N, onReconnect: bm, onReconnectStart: Im, onReconnectEnd: Tm, onEdgeContextMenu: $m, onEdgeDoubleClick: Lm, onEdgeMouseEnter: Am, onEdgeMouseMove: Dm, onEdgeMouseLeave: Rm, reconnectRadius: Om, defaultMarkerColor: hm, noDragClassName: Fm, noWheelClassName: Vm, noPanClassName: vc, rfId: rs, disableKeyboardA11y: _c, nodeExtent: ns, viewport: iy, onViewportChange: ly, nodesDraggable: ae }), P.jsx(u2, { onSelectionChange: O }), Pm, P.jsx(o2, { proOptions: Um, position: Wm }), P.jsx(r2, { rfId: rs, disableKeyboardA11y: _c })] }) });
}
var om = T0(jE);
function HE({ dimensions: e, lineWidth: t, variant: n, className: r }) {
  return P.jsx("path", { strokeWidth: t, d: `M${e[0] / 2} 0 V${e[1]} M0 ${e[1] / 2} H${e[0]}`, className: _e(["react-flow__background-pattern", n, r]) });
}
function FE({ radius: e, className: t }) {
  return P.jsx("circle", { cx: e, cy: e, r: e, className: _e(["react-flow__background-pattern", "dots", t]) });
}
var hn;
(function(e) {
  e.Lines = "lines", e.Dots = "dots", e.Cross = "cross";
})(hn || (hn = {}));
const VE = {
  [hn.Dots]: 1,
  [hn.Lines]: 1,
  [hn.Cross]: 6
}, BE = (e) => ({ transform: e.transform, patternId: `pattern-${e.rfId}` });
function im({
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
  style: a,
  className: u,
  patternClassName: f
}) {
  const d = D.useRef(null), { transform: c, patternId: g } = le(BE, ye), y = r || VE[t], w = t === hn.Dots, _ = t === hn.Cross, h = Array.isArray(n) ? n : [n, n], m = [h[0] * c[2] || 1, h[1] * c[2] || 1], p = y * c[2], v = Array.isArray(i) ? i : [i, i], C = _ ? [p, p] : m, x = [
    v[0] * c[2] + C[0] / 2,
    v[1] * c[2] + C[1] / 2
  ], S = `${g}${e || ""}`;
  return P.jsxs("svg", { className: _e(["react-flow__background", u]), style: {
    ...a,
    ...Jl,
    "--xy-background-color-props": s,
    "--xy-background-pattern-color-props": l
  }, ref: d, "data-testid": "rf__background", children: [P.jsx("pattern", { id: S, x: c[0] % m[0], y: c[1] % m[1], width: m[0], height: m[1], patternUnits: "userSpaceOnUse", patternTransform: `translate(-${x[0]},-${x[1]})`, children: w ? P.jsx(FE, { radius: p / 2, className: f }) : P.jsx(HE, { dimensions: C, lineWidth: o, variant: t, className: f }) }), P.jsx("rect", { x: "0", y: "0", width: "100%", height: "100%", fill: `url(#${S})` })] });
}
im.displayName = "Background";
const lm = D.memo(im);
function WE() {
  return P.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 32", children: P.jsx("path", { d: "M32 18.133H18.133V32h-4.266V18.133H0v-4.266h13.867V0h4.266v13.867H32z" }) });
}
function UE() {
  return P.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 5", children: P.jsx("path", { d: "M0 0h32v4.2H0z" }) });
}
function YE() {
  return P.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 32 30", children: P.jsx("path", { d: "M3.692 4.63c0-.53.4-.938.939-.938h5.215V0H4.708C2.13 0 0 2.054 0 4.63v5.216h3.692V4.631zM27.354 0h-5.2v3.692h5.17c.53 0 .984.4.984.939v5.215H32V4.631A4.624 4.624 0 0027.354 0zm.954 24.83c0 .532-.4.94-.939.94h-5.215v3.768h5.215c2.577 0 4.631-2.13 4.631-4.707v-5.139h-3.692v5.139zm-23.677.94c-.531 0-.939-.4-.939-.94v-5.138H0v5.139c0 2.577 2.13 4.707 4.708 4.707h5.138V25.77H4.631z" }) });
}
function XE() {
  return P.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 25 32", children: P.jsx("path", { d: "M21.333 10.667H19.81V7.619C19.81 3.429 16.38 0 12.19 0 8 0 4.571 3.429 4.571 7.619v3.048H3.048A3.056 3.056 0 000 13.714v15.238A3.056 3.056 0 003.048 32h18.285a3.056 3.056 0 003.048-3.048V13.714a3.056 3.056 0 00-3.048-3.047zM12.19 24.533a3.056 3.056 0 01-3.047-3.047 3.056 3.056 0 013.047-3.048 3.056 3.056 0 013.048 3.048 3.056 3.056 0 01-3.048 3.047zm4.724-13.866H7.467V7.619c0-2.59 2.133-4.724 4.723-4.724 2.591 0 4.724 2.133 4.724 4.724v3.048z" }) });
}
function QE() {
  return P.jsx("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 25 32", children: P.jsx("path", { d: "M21.333 10.667H19.81V7.619C19.81 3.429 16.38 0 12.19 0c-4.114 1.828-1.37 2.133.305 2.438 1.676.305 4.42 2.59 4.42 5.181v3.048H3.047A3.056 3.056 0 000 13.714v15.238A3.056 3.056 0 003.048 32h18.285a3.056 3.056 0 003.048-3.048V13.714a3.056 3.056 0 00-3.048-3.047zM12.19 24.533a3.056 3.056 0 01-3.047-3.047 3.056 3.056 0 013.047-3.048 3.056 3.056 0 013.048 3.048 3.056 3.056 0 01-3.048 3.047z" }) });
}
function Ei({ children: e, className: t, ...n }) {
  return P.jsx("button", { type: "button", className: _e(["react-flow__controls-button", t]), ...n, children: e });
}
const GE = (e) => ({
  isInteractive: e.nodesDraggable || e.nodesConnectable || e.elementsSelectable,
  minZoomReached: e.transform[2] <= e.minZoom,
  maxZoomReached: e.transform[2] >= e.maxZoom,
  ariaLabelConfig: e.ariaLabelConfig
});
function sm({ style: e, showZoom: t = !0, showFitView: n = !0, showInteractive: r = !0, fitViewOptions: o, onZoomIn: i, onZoomOut: l, onFitView: s, onInteractiveChange: a, className: u, children: f, position: d = "bottom-left", orientation: c = "vertical", "aria-label": g }) {
  const y = de(), { isInteractive: w, minZoomReached: _, maxZoomReached: h, ariaLabelConfig: m } = le(GE, ye), { zoomIn: p, zoomOut: v, fitView: C } = mc(), x = () => {
    p(), i == null || i();
  }, S = () => {
    v(), l == null || l();
  }, E = () => {
    C(o), s == null || s();
  }, z = () => {
    y.setState({
      nodesDraggable: !w,
      nodesConnectable: !w,
      elementsSelectable: !w
    }), a == null || a(!w);
  }, L = c === "horizontal" ? "horizontal" : "vertical";
  return P.jsxs(ql, { className: _e(["react-flow__controls", L, u]), position: d, style: e, "data-testid": "rf__controls", "aria-label": g ?? m["controls.ariaLabel"], children: [t && P.jsxs(P.Fragment, { children: [P.jsx(Ei, { onClick: x, className: "react-flow__controls-zoomin", title: m["controls.zoomIn.ariaLabel"], "aria-label": m["controls.zoomIn.ariaLabel"], disabled: h, children: P.jsx(WE, {}) }), P.jsx(Ei, { onClick: S, className: "react-flow__controls-zoomout", title: m["controls.zoomOut.ariaLabel"], "aria-label": m["controls.zoomOut.ariaLabel"], disabled: _, children: P.jsx(UE, {}) })] }), n && P.jsx(Ei, { className: "react-flow__controls-fitview", onClick: E, title: m["controls.fitView.ariaLabel"], "aria-label": m["controls.fitView.ariaLabel"], children: P.jsx(YE, {}) }), r && P.jsx(Ei, { className: "react-flow__controls-interactive", onClick: z, title: m["controls.interactive.ariaLabel"], "aria-label": m["controls.interactive.ariaLabel"], children: w ? P.jsx(QE, {}) : P.jsx(XE, {}) }), f] });
}
sm.displayName = "Controls";
const am = D.memo(sm);
function KE({ id: e, x: t, y: n, width: r, height: o, style: i, color: l, strokeColor: s, strokeWidth: a, className: u, borderRadius: f, shapeRendering: d, selected: c, onClick: g }) {
  const { background: y, backgroundColor: w } = i || {}, _ = l || y || w;
  return P.jsx("rect", { className: _e(["react-flow__minimap-node", { selected: c }, u]), x: t, y: n, rx: f, ry: f, width: r, height: o, style: {
    fill: _,
    stroke: s,
    strokeWidth: a
  }, shapeRendering: d, onClick: g ? (h) => g(h, e) : void 0 });
}
const ZE = D.memo(KE), qE = (e) => e.nodes.map((t) => t.id), Bs = (e) => e instanceof Function ? e : () => e;
function JE({
  nodeStrokeColor: e,
  nodeColor: t,
  nodeClassName: n = "",
  nodeBorderRadius: r = 5,
  nodeStrokeWidth: o,
  /*
   * We need to rename the prop to be `CapitalCase` so that JSX will render it as
   * a component properly.
   */
  nodeComponent: i = ZE,
  onClick: l
}) {
  const s = le(qE, ye), a = Bs(t), u = Bs(e), f = Bs(n), d = typeof window > "u" || window.chrome ? "crispEdges" : "geometricPrecision";
  return P.jsx(P.Fragment, { children: s.map((c) => (
    /*
     * The split of responsibilities between MiniMapNodes and
     * NodeComponentWrapper may appear weird. However, it’s designed to
     * minimize the cost of updates when individual nodes change.
     *
     * For more details, see a similar commit in `NodeRenderer/index.tsx`.
     */
    P.jsx(tC, { id: c, nodeColorFunc: a, nodeStrokeColorFunc: u, nodeClassNameFunc: f, nodeBorderRadius: r, nodeStrokeWidth: o, NodeComponent: i, onClick: l, shapeRendering: d }, c)
  )) });
}
function eC({ id: e, nodeColorFunc: t, nodeStrokeColorFunc: n, nodeClassNameFunc: r, nodeBorderRadius: o, nodeStrokeWidth: i, shapeRendering: l, NodeComponent: s, onClick: a }) {
  const { node: u, x: f, y: d, width: c, height: g } = le((y) => {
    const w = y.nodeLookup.get(e);
    if (!w)
      return { node: void 0, x: 0, y: 0, width: 0, height: 0 };
    const _ = w.internals.userNode, { x: h, y: m } = w.internals.positionAbsolute, { width: p, height: v } = vt(_);
    return {
      node: _,
      x: h,
      y: m,
      width: p,
      height: v
    };
  }, ye);
  return !u || u.hidden || !qg(u) ? null : P.jsx(s, { x: f, y: d, width: c, height: g, style: u.style, selected: !!u.selected, className: r(u), color: t(u), borderRadius: o, strokeColor: n(u), strokeWidth: i, shapeRendering: l, onClick: a, id: u.id });
}
const tC = D.memo(eC);
var nC = D.memo(JE);
const rC = 200, oC = 150, iC = (e) => !e.hidden, lC = (e) => {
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
    boundingRect: n ? Gg(Go(e.nodeLookup, { filter: iC }), t) : t,
    rfId: e.rfId,
    panZoom: e.panZoom,
    translateExtent: e.translateExtent,
    flowWidth: e.width,
    flowHeight: e.height,
    ariaLabelConfig: e.ariaLabelConfig
  };
}, Bd = (e, t) => e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height, sC = (e, t) => Bd(e.viewBB, t.viewBB) && Bd(e.boundingRect, t.boundingRect) && e.rfId === t.rfId && e.panZoom === t.panZoom && e.translateExtent === t.translateExtent && e.flowWidth === t.flowWidth && e.flowHeight === t.flowHeight && e.ariaLabelConfig === t.ariaLabelConfig, aC = "react-flow__minimap-desc";
function um({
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
  bgColor: a,
  maskColor: u,
  maskStrokeColor: f,
  maskStrokeWidth: d,
  position: c = "bottom-right",
  onClick: g,
  onNodeClick: y,
  pannable: w = !1,
  zoomable: _ = !1,
  ariaLabel: h,
  inversePan: m,
  zoomStep: p = 1,
  offsetScale: v = 5
}) {
  const C = de(), x = D.useRef(null), { boundingRect: S, panZoom: E, viewBB: z, rfId: L, translateExtent: A, flowWidth: F, flowHeight: O, ariaLabelConfig: k } = le(lC, sC), b = (e == null ? void 0 : e.width) ?? rC, I = (e == null ? void 0 : e.height) ?? oC, $ = S.width / b, M = S.height / I, N = Math.max($, M), T = N * b, R = N * I, H = v * N, Y = S.x - (T - S.width) / 2 - H, B = S.y - (R - S.height) / 2 - H, Z = T + H * 2, ee = R + H * 2, X = `${aC}-${L}`, j = D.useRef(0), W = D.useRef();
  j.current = N, D.useEffect(() => {
    const te = C.getState().panZoom;
    if (x.current && te)
      return W.current = fS({
        domNode: x.current,
        panZoom: te,
        getTransform: () => C.getState().transform,
        getViewScale: () => j.current
      }), () => {
        var ne;
        (ne = W.current) == null || ne.destroy();
      };
  }, [E]), D.useEffect(() => {
    var te;
    (te = W.current) == null || te.update({
      translateExtent: A,
      width: F,
      height: O,
      inversePan: m,
      pannable: w,
      zoomStep: p,
      zoomable: _
    });
  }, [w, _, m, p, A, F, O]);
  const J = g ? (te) => {
    var ae;
    const [ne, oe] = ((ae = W.current) == null ? void 0 : ae.pointer(te)) || [0, 0];
    g(te, { x: ne, y: oe });
  } : void 0, q = D.useCallback((te, ne) => {
    const oe = C.getState().nodeLookup.get(ne).internals.userNode;
    y == null || y(te, oe);
  }, [y]), G = y ? q : void 0, K = h ?? k["minimap.ariaLabel"];
  return P.jsx(ql, { position: c, style: {
    ...e,
    "--xy-minimap-background-color-props": typeof a == "string" ? a : void 0,
    "--xy-minimap-mask-background-color-props": typeof u == "string" ? u : void 0,
    "--xy-minimap-mask-stroke-color-props": typeof f == "string" ? f : void 0,
    "--xy-minimap-mask-stroke-width-props": typeof d == "number" ? d * N : void 0,
    "--xy-minimap-node-background-color-props": typeof r == "string" ? r : void 0,
    "--xy-minimap-node-stroke-color-props": typeof n == "string" ? n : void 0,
    "--xy-minimap-node-stroke-width-props": typeof l == "number" ? l : void 0
  }, className: _e(["react-flow__minimap", t]), "data-testid": "rf__minimap", children: P.jsxs("svg", { width: b, height: I, viewBox: `${Y} ${B} ${Z} ${ee}`, className: "react-flow__minimap-svg", role: "img", "aria-labelledby": X, ref: x, onClick: J, children: [K && P.jsx("title", { id: X, children: K }), P.jsx(nC, { onClick: G, nodeColor: r, nodeStrokeColor: n, nodeBorderRadius: i, nodeClassName: o, nodeStrokeWidth: l, nodeComponent: s }), P.jsx("path", { className: "react-flow__minimap-mask", d: `M${Y - H},${B - H}h${Z + H * 2}v${ee + H * 2}h${-Z - H * 2}z
        M${z.x},${z.y}h${z.width}v${z.height}h${-z.width}z`, fillRule: "evenodd", pointerEvents: "none" })] }) });
}
um.displayName = "MiniMap";
D.memo(um);
const uC = (e) => (t) => e ? `${Math.max(1 / t.transform[2], 1)}` : void 0, cC = {
  [Lr.Line]: "right",
  [Lr.Handle]: "bottom-right"
};
function fC({ nodeId: e, position: t, variant: n = Lr.Handle, className: r, style: o = void 0, children: i, color: l, minWidth: s = 10, minHeight: a = 10, maxWidth: u = Number.MAX_VALUE, maxHeight: f = Number.MAX_VALUE, keepAspectRatio: d = !1, resizeDirection: c, autoScale: g = !0, shouldResize: y, onResizeStart: w, onResize: _, onResizeEnd: h }) {
  const m = R0(), p = typeof e == "string" ? e : m, v = de(), C = D.useRef(null), x = n === Lr.Handle, S = le(D.useCallback(uC(x && g), [x, g]), ye), E = D.useRef(null), z = t ?? cC[n];
  D.useEffect(() => {
    if (!(!C.current || !p))
      return E.current || (E.current = ES({
        domNode: C.current,
        nodeId: p,
        getStoreItems: () => {
          const { nodeLookup: A, transform: F, snapGrid: O, snapToGrid: k, nodeOrigin: b, domNode: I } = v.getState();
          return {
            nodeLookup: A,
            transform: F,
            snapGrid: O,
            snapToGrid: k,
            nodeOrigin: b,
            paneDomNode: I
          };
        },
        onChange: (A, F) => {
          const { triggerNodeChanges: O, nodeLookup: k, parentLookup: b, nodeOrigin: I } = v.getState(), $ = [], M = { x: A.x, y: A.y }, N = k.get(p);
          if (N && N.expandParent && N.parentId) {
            const T = N.origin ?? I, R = A.width ?? N.measured.width ?? 0, H = A.height ?? N.measured.height ?? 0, Y = {
              id: N.id,
              parentId: N.parentId,
              rect: {
                width: R,
                height: H,
                ...Jg({
                  x: A.x ?? N.position.x,
                  y: A.y ?? N.position.y
                }, { width: R, height: H }, N.parentId, k, T)
              }
            }, B = gc([Y], k, b, I);
            $.push(...B), M.x = A.x ? Math.max(T[0] * R, A.x) : void 0, M.y = A.y ? Math.max(T[1] * H, A.y) : void 0;
          }
          if (M.x !== void 0 && M.y !== void 0) {
            const T = {
              id: p,
              type: "position",
              position: { ...M }
            };
            $.push(T);
          }
          if (A.width !== void 0 && A.height !== void 0) {
            const R = {
              id: p,
              type: "dimensions",
              resizing: !0,
              setAttributes: c ? c === "horizontal" ? "width" : "height" : !0,
              dimensions: {
                width: A.width,
                height: A.height
              }
            };
            $.push(R);
          }
          for (const T of F) {
            const R = {
              ...T,
              type: "position"
            };
            $.push(R);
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
      })), E.current.update({
        controlPosition: z,
        boundaries: {
          minWidth: s,
          minHeight: a,
          maxWidth: u,
          maxHeight: f
        },
        keepAspectRatio: d,
        resizeDirection: c,
        onResizeStart: w,
        onResize: _,
        onResizeEnd: h,
        shouldResize: y
      }), () => {
        var A;
        (A = E.current) == null || A.destroy();
      };
  }, [
    z,
    s,
    a,
    u,
    f,
    d,
    w,
    _,
    h,
    y
  ]);
  const L = z.split("-");
  return P.jsx("div", { className: _e(["react-flow__resize-control", "nodrag", ...L, n, r]), ref: C, style: {
    ...o,
    scale: S,
    ...l && { [x ? "backgroundColor" : "borderColor"]: l }
  }, children: i });
}
D.memo(fC);
const dC = ".react-flow{direction:ltr;--xy-edge-stroke-default: #b1b1b7;--xy-edge-stroke-width-default: 1;--xy-edge-stroke-selected-default: #555;--xy-connectionline-stroke-default: #b1b1b7;--xy-connectionline-stroke-width-default: 1;--xy-attribution-background-color-default: rgba(255, 255, 255, .5);--xy-minimap-background-color-default: #fff;--xy-minimap-mask-background-color-default: rgba(240, 240, 240, .6);--xy-minimap-mask-stroke-color-default: transparent;--xy-minimap-mask-stroke-width-default: 1;--xy-minimap-node-background-color-default: #e2e2e2;--xy-minimap-node-stroke-color-default: transparent;--xy-minimap-node-stroke-width-default: 2;--xy-background-color-default: transparent;--xy-background-pattern-dots-color-default: #91919a;--xy-background-pattern-lines-color-default: #eee;--xy-background-pattern-cross-color-default: #e2e2e2;background-color:var(--xy-background-color, var(--xy-background-color-default));--xy-node-color-default: inherit;--xy-node-border-default: 1px solid #1a192b;--xy-node-background-color-default: #fff;--xy-node-group-background-color-default: rgba(240, 240, 240, .25);--xy-node-boxshadow-hover-default: 0 1px 4px 1px rgba(0, 0, 0, .08);--xy-node-boxshadow-selected-default: 0 0 0 .5px #1a192b;--xy-node-border-radius-default: 3px;--xy-handle-background-color-default: #1a192b;--xy-handle-border-color-default: #fff;--xy-selection-background-color-default: rgba(0, 89, 220, .08);--xy-selection-border-default: 1px dotted rgba(0, 89, 220, .8);--xy-controls-button-background-color-default: #fefefe;--xy-controls-button-background-color-hover-default: #f4f4f4;--xy-controls-button-color-default: inherit;--xy-controls-button-color-hover-default: inherit;--xy-controls-button-border-color-default: #eee;--xy-controls-box-shadow-default: 0 0 2px 1px rgba(0, 0, 0, .08);--xy-edge-label-background-color-default: #ffffff;--xy-edge-label-color-default: inherit;--xy-resize-background-color-default: #3367d9}.react-flow.dark{--xy-edge-stroke-default: #3e3e3e;--xy-edge-stroke-width-default: 1;--xy-edge-stroke-selected-default: #727272;--xy-connectionline-stroke-default: #b1b1b7;--xy-connectionline-stroke-width-default: 1;--xy-attribution-background-color-default: rgba(150, 150, 150, .25);--xy-minimap-background-color-default: #141414;--xy-minimap-mask-background-color-default: rgba(60, 60, 60, .6);--xy-minimap-mask-stroke-color-default: transparent;--xy-minimap-mask-stroke-width-default: 1;--xy-minimap-node-background-color-default: #2b2b2b;--xy-minimap-node-stroke-color-default: transparent;--xy-minimap-node-stroke-width-default: 2;--xy-background-color-default: #141414;--xy-background-pattern-dots-color-default: #555;--xy-background-pattern-lines-color-default: #333;--xy-background-pattern-cross-color-default: #333;--xy-node-color-default: #f8f8f8;--xy-node-border-default: 1px solid #3c3c3c;--xy-node-background-color-default: #1e1e1e;--xy-node-group-background-color-default: rgba(240, 240, 240, .25);--xy-node-boxshadow-hover-default: 0 1px 4px 1px rgba(255, 255, 255, .08);--xy-node-boxshadow-selected-default: 0 0 0 .5px #999;--xy-handle-background-color-default: #bebebe;--xy-handle-border-color-default: #1e1e1e;--xy-selection-background-color-default: rgba(200, 200, 220, .08);--xy-selection-border-default: 1px dotted rgba(200, 200, 220, .8);--xy-controls-button-background-color-default: #2b2b2b;--xy-controls-button-background-color-hover-default: #3e3e3e;--xy-controls-button-color-default: #f8f8f8;--xy-controls-button-color-hover-default: #fff;--xy-controls-button-border-color-default: #5b5b5b;--xy-controls-box-shadow-default: 0 0 2px 1px rgba(0, 0, 0, .08);--xy-edge-label-background-color-default: #141414;--xy-edge-label-color-default: #f8f8f8}.react-flow__background{background-color:var(--xy-background-color-props, var(--xy-background-color, var(--xy-background-color-default)));pointer-events:none;z-index:-1}.react-flow__container{position:absolute;width:100%;height:100%;top:0;left:0}.react-flow__pane{z-index:1;touch-action:none}.react-flow__pane.draggable{cursor:grab}.react-flow__pane.dragging{cursor:grabbing}.react-flow__pane.selection{cursor:pointer}.react-flow__viewport{transform-origin:0 0;z-index:2;pointer-events:none}.react-flow__renderer{z-index:4}.react-flow__selection{z-index:6}.react-flow__nodesselection-rect:focus,.react-flow__nodesselection-rect:focus-visible{outline:none}.react-flow__edge-path{stroke:var(--xy-edge-stroke, var(--xy-edge-stroke-default));stroke-width:var(--xy-edge-stroke-width, var(--xy-edge-stroke-width-default));fill:none}.react-flow__connection-path{stroke:var(--xy-connectionline-stroke, var(--xy-connectionline-stroke-default));stroke-width:var(--xy-connectionline-stroke-width, var(--xy-connectionline-stroke-width-default));fill:none}.react-flow .react-flow__edges{position:absolute}.react-flow .react-flow__edges svg{overflow:visible;position:absolute;pointer-events:none}.react-flow__edge{pointer-events:visibleStroke}.react-flow__edge.selectable{cursor:pointer}.react-flow__edge.animated path{stroke-dasharray:5;animation:dashdraw .5s linear infinite}.react-flow__edge.animated path.react-flow__edge-interaction{stroke-dasharray:none;animation:none}.react-flow__edge.inactive{pointer-events:none}.react-flow__edge.selected,.react-flow__edge:focus,.react-flow__edge:focus-visible{outline:none}.react-flow__edge.selected .react-flow__edge-path,.react-flow__edge.selectable:focus .react-flow__edge-path,.react-flow__edge.selectable:focus-visible .react-flow__edge-path{stroke:var(--xy-edge-stroke-selected, var(--xy-edge-stroke-selected-default))}.react-flow__edge-textwrapper{pointer-events:all}.react-flow__edge .react-flow__edge-text{pointer-events:none;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__arrowhead polyline{stroke:var(--xy-edge-stroke, var(--xy-edge-stroke-default))}.react-flow__arrowhead polyline.arrowclosed{fill:var(--xy-edge-stroke, var(--xy-edge-stroke-default))}.react-flow__connection{pointer-events:none}.react-flow__connection .animated{stroke-dasharray:5;animation:dashdraw .5s linear infinite}svg.react-flow__connectionline{z-index:1001;overflow:visible;position:absolute}.react-flow__nodes{pointer-events:none;transform-origin:0 0}.react-flow__node{position:absolute;-webkit-user-select:none;-moz-user-select:none;user-select:none;pointer-events:all;transform-origin:0 0;box-sizing:border-box;cursor:default}.react-flow__node.selectable{cursor:pointer}.react-flow__node.draggable{cursor:grab;pointer-events:all}.react-flow__node.draggable.dragging{cursor:grabbing}.react-flow__nodesselection{z-index:3;transform-origin:left top;pointer-events:none}.react-flow__nodesselection-rect{position:absolute;pointer-events:all;cursor:grab}.react-flow__handle{position:absolute;pointer-events:none;min-width:5px;min-height:5px;width:6px;height:6px;background-color:var(--xy-handle-background-color, var(--xy-handle-background-color-default));border:1px solid var(--xy-handle-border-color, var(--xy-handle-border-color-default));border-radius:100%}.react-flow__handle.connectingfrom{pointer-events:all}.react-flow__handle.connectionindicator{pointer-events:all;cursor:crosshair}.react-flow__handle-bottom{top:auto;left:50%;bottom:0;transform:translate(-50%,50%)}.react-flow__handle-top{top:0;left:50%;transform:translate(-50%,-50%)}.react-flow__handle-left{top:50%;left:0;transform:translate(-50%,-50%)}.react-flow__handle-right{top:50%;right:0;transform:translate(50%,-50%)}.react-flow__edgeupdater{cursor:move;pointer-events:all}.react-flow__pane.selection .react-flow__panel{pointer-events:none}.react-flow__panel{position:absolute;z-index:5;margin:15px}.react-flow__panel.top{top:0}.react-flow__panel.bottom{bottom:0}.react-flow__panel.top.center,.react-flow__panel.bottom.center{left:50%;transform:translate(-15px) translate(-50%)}.react-flow__panel.left{left:0}.react-flow__panel.right{right:0}.react-flow__panel.left.center,.react-flow__panel.right.center{top:50%;transform:translateY(-15px) translateY(-50%)}.react-flow__attribution{font-size:10px;background:var(--xy-attribution-background-color, var(--xy-attribution-background-color-default));padding:2px 3px;margin:0}.react-flow__attribution a{text-decoration:none;color:#999}@keyframes dashdraw{0%{stroke-dashoffset:10}}.react-flow__edgelabel-renderer{position:absolute;width:100%;height:100%;pointer-events:none;-webkit-user-select:none;-moz-user-select:none;user-select:none;left:0;top:0}.react-flow__viewport-portal{position:absolute;width:100%;height:100%;left:0;top:0;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__minimap{background:var( --xy-minimap-background-color-props, var(--xy-minimap-background-color, var(--xy-minimap-background-color-default)) )}.react-flow__minimap-svg{display:block}.react-flow__minimap-mask{fill:var( --xy-minimap-mask-background-color-props, var(--xy-minimap-mask-background-color, var(--xy-minimap-mask-background-color-default)) );stroke:var( --xy-minimap-mask-stroke-color-props, var(--xy-minimap-mask-stroke-color, var(--xy-minimap-mask-stroke-color-default)) );stroke-width:var( --xy-minimap-mask-stroke-width-props, var(--xy-minimap-mask-stroke-width, var(--xy-minimap-mask-stroke-width-default)) )}.react-flow__minimap-node{fill:var( --xy-minimap-node-background-color-props, var(--xy-minimap-node-background-color, var(--xy-minimap-node-background-color-default)) );stroke:var( --xy-minimap-node-stroke-color-props, var(--xy-minimap-node-stroke-color, var(--xy-minimap-node-stroke-color-default)) );stroke-width:var( --xy-minimap-node-stroke-width-props, var(--xy-minimap-node-stroke-width, var(--xy-minimap-node-stroke-width-default)) )}.react-flow__background-pattern.dots{fill:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-dots-color-default)) )}.react-flow__background-pattern.lines{stroke:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-lines-color-default)) )}.react-flow__background-pattern.cross{stroke:var( --xy-background-pattern-color-props, var(--xy-background-pattern-color, var(--xy-background-pattern-cross-color-default)) )}.react-flow__controls{display:flex;flex-direction:column;box-shadow:var(--xy-controls-box-shadow, var(--xy-controls-box-shadow-default))}.react-flow__controls.horizontal{flex-direction:row}.react-flow__controls-button{display:flex;justify-content:center;align-items:center;height:26px;width:26px;padding:4px;border:none;background:var(--xy-controls-button-background-color, var(--xy-controls-button-background-color-default));border-bottom:1px solid var( --xy-controls-button-border-color-props, var(--xy-controls-button-border-color, var(--xy-controls-button-border-color-default)) );color:var( --xy-controls-button-color-props, var(--xy-controls-button-color, var(--xy-controls-button-color-default)) );cursor:pointer;-webkit-user-select:none;-moz-user-select:none;user-select:none}.react-flow__controls-button svg{width:100%;max-width:12px;max-height:12px;fill:currentColor}.react-flow__edge.updating .react-flow__edge-path{stroke:#777}.react-flow__edge-text{font-size:10px}.react-flow__node.selectable:focus,.react-flow__node.selectable:focus-visible{outline:none}.react-flow__node-input,.react-flow__node-default,.react-flow__node-output,.react-flow__node-group{padding:10px;border-radius:var(--xy-node-border-radius, var(--xy-node-border-radius-default));width:150px;font-size:12px;color:var(--xy-node-color, var(--xy-node-color-default));text-align:center;border:var(--xy-node-border, var(--xy-node-border-default));background-color:var(--xy-node-background-color, var(--xy-node-background-color-default))}.react-flow__node-input.selectable:hover,.react-flow__node-default.selectable:hover,.react-flow__node-output.selectable:hover,.react-flow__node-group.selectable:hover{box-shadow:var(--xy-node-boxshadow-hover, var(--xy-node-boxshadow-hover-default))}.react-flow__node-input.selectable.selected,.react-flow__node-input.selectable:focus,.react-flow__node-input.selectable:focus-visible,.react-flow__node-default.selectable.selected,.react-flow__node-default.selectable:focus,.react-flow__node-default.selectable:focus-visible,.react-flow__node-output.selectable.selected,.react-flow__node-output.selectable:focus,.react-flow__node-output.selectable:focus-visible,.react-flow__node-group.selectable.selected,.react-flow__node-group.selectable:focus,.react-flow__node-group.selectable:focus-visible{box-shadow:var(--xy-node-boxshadow-selected, var(--xy-node-boxshadow-selected-default))}.react-flow__node-group{background-color:var(--xy-node-group-background-color, var(--xy-node-group-background-color-default))}.react-flow__nodesselection-rect,.react-flow__selection{background:var(--xy-selection-background-color, var(--xy-selection-background-color-default));border:var(--xy-selection-border, var(--xy-selection-border-default))}.react-flow__nodesselection-rect:focus,.react-flow__nodesselection-rect:focus-visible,.react-flow__selection:focus,.react-flow__selection:focus-visible{outline:none}.react-flow__controls-button:hover{background:var( --xy-controls-button-background-color-hover-props, var(--xy-controls-button-background-color-hover, var(--xy-controls-button-background-color-hover-default)) );color:var( --xy-controls-button-color-hover-props, var(--xy-controls-button-color-hover, var(--xy-controls-button-color-hover-default)) )}.react-flow__controls-button:disabled{pointer-events:none}.react-flow__controls-button:disabled svg{fill-opacity:.4}.react-flow__controls-button:last-child{border-bottom:none}.react-flow__controls.horizontal .react-flow__controls-button{border-bottom:none;border-right:1px solid var( --xy-controls-button-border-color-props, var(--xy-controls-button-border-color, var(--xy-controls-button-border-color-default)) )}.react-flow__controls.horizontal .react-flow__controls-button:last-child{border-right:none}.react-flow__resize-control{position:absolute}.react-flow__resize-control.left,.react-flow__resize-control.right{cursor:ew-resize}.react-flow__resize-control.top,.react-flow__resize-control.bottom{cursor:ns-resize}.react-flow__resize-control.top.left,.react-flow__resize-control.bottom.right{cursor:nwse-resize}.react-flow__resize-control.bottom.left,.react-flow__resize-control.top.right{cursor:nesw-resize}.react-flow__resize-control.handle{width:5px;height:5px;border:1px solid #fff;border-radius:1px;background-color:var(--xy-resize-background-color, var(--xy-resize-background-color-default));translate:-50% -50%}.react-flow__resize-control.handle.left{left:0;top:50%}.react-flow__resize-control.handle.right{left:100%;top:50%}.react-flow__resize-control.handle.top{left:50%;top:0}.react-flow__resize-control.handle.bottom{left:50%;top:100%}.react-flow__resize-control.handle.top.left,.react-flow__resize-control.handle.bottom.left{left:0}.react-flow__resize-control.handle.top.right,.react-flow__resize-control.handle.bottom.right{left:100%}.react-flow__resize-control.line{border-color:var(--xy-resize-background-color, var(--xy-resize-background-color-default));border-width:0;border-style:solid}.react-flow__resize-control.line.left,.react-flow__resize-control.line.right{width:1px;transform:translate(-50%);top:0;height:100%}.react-flow__resize-control.line.left{left:0;border-left-width:1px}.react-flow__resize-control.line.right{left:100%;border-right-width:1px}.react-flow__resize-control.line.top,.react-flow__resize-control.line.bottom{height:1px;transform:translateY(-50%);left:0;width:100%}.react-flow__resize-control.line.top{top:0;border-top-width:1px}.react-flow__resize-control.line.bottom{border-bottom-width:1px;top:100%}.react-flow__edge-textbg{fill:var(--xy-edge-label-background-color, var(--xy-edge-label-background-color-default))}.react-flow__edge-text{fill:var(--xy-edge-label-color, var(--xy-edge-label-color-default))}";
function qa(e, t, n) {
  e.offsetX = (e.offsetX ?? 0) + t, e.offsetY = (e.offsetY ?? 0) + n;
}
function cm(e, t = 0, n = 0) {
  t += e.offsetX ?? 0, n += e.offsetY ?? 0, e.x += t, e.y += n, e.children.forEach((r) => cm(r, t, n)), delete e.offsetX, delete e.offsetY;
}
function Ws(e, t, n) {
  const r = [];
  for (let s = 0; s < e.length; s += t) r.push(e.slice(s, s + t));
  const o = Math.max(0, ...r.map((s) => s.reduce((a, u) => a + u.width, 0) + (s.length - 1) * n));
  let i = 0;
  const l = [];
  for (const s of r) {
    let a = 0;
    for (const u of s)
      u.roots.forEach((f) => {
        qa(f, a, i), l.push(f);
      }), a += u.width + n;
    i += Math.max(...s.map((u) => u.height)) + n;
  }
  return { roots: l, width: o, height: Math.max(0, i - n) };
}
function hC(e, t, n) {
  let r = 0;
  const o = (w) => {
    r++;
    const { reports: _, ...h } = w;
    return { ...h, reports: _.map(o) };
  }, i = e.map(o), l = Math.min(1, Math.max(0, (r - 4) / 8)), s = n.sparsePadding + (n.padding - n.sparsePadding) * l, a = n.sparseFitZoomMax + (n.fitZoomMax - n.sparseFitZoomMax) * l;
  if (!i.length) return { roots: [], width: 0, height: 0, maxFitZoom: a };
  const u = Math.max(1, t.width - n.padding), f = Math.max(1, t.height - n.padding), d = (w) => Math.min(u / w.width, f / w.height, a), c = (w) => {
    const _ = (m, p) => {
      const v = m.reports, C = v.length > 0, x = C ? p === 0 ? 1 : 2 : 3, S = x === 1 ? n.leaderWidth : x === 2 ? n.managerWidth : n.memberWidth, E = x === 1 ? n.leaderHeight : x === 2 ? n.managerHeight : n.memberHeight, z = v.map((b) => _(b, p + 1)), L = z.filter((b) => b.roots[0].leader), A = z.filter((b) => !b.roots[0].leader), F = L.length && A.length ? [...L, Ws(A, 1, n.gap)] : z, O = Ws(F, w, n.gap), k = Math.max(S, O.width);
      return O.roots.forEach((b) => qa(b, (k - O.width) / 2, E + n.levelGap)), {
        roots: [{
          id: m.id,
          name: m.name,
          role: m.role,
          status: m.status,
          emp: m.emp,
          x: (k - S) / 2,
          y: 0,
          width: S,
          height: E,
          depth: p,
          tier: x,
          leader: C,
          children: O.roots
        }],
        width: k,
        height: E + (O.roots.length ? n.levelGap + O.height : 0)
      };
    }, h = Ws(i.map((m) => _(m, 0)), w, n.levelGap);
    return { ...h, width: h.width + s * 2, height: h.height + s * 2 };
  };
  let g = c(1), y = -1 / 0;
  for (let w = 1; w <= 6; w++) {
    const _ = w === 1 ? g : c(w), h = d(_), m = _.width * _.height * h * h / Math.max(1, t.width * t.height), p = h * (0.8 + m * 0.2);
    p > y && (g = _, y = p);
  }
  return g.roots.forEach((w) => {
    qa(w, s, s), cm(w);
  }), { ...g, maxFitZoom: a };
}
function pC(e, t, n) {
  const r = e.parentAgentId;
  return !r || r === n || r === e.id || !t.has(r);
}
function gC(e, t) {
  const n = new Map(e.map((a) => [a.id, a])), r = new Map(e.map((a) => [a.id, {
    id: a.id,
    name: a.name,
    role: a.role,
    status: a.status,
    emp: a,
    reports: []
  }])), o = [];
  for (const a of e) {
    const u = r.get(a.id);
    pC(a, n, t) ? o.push(u) : r.get(a.parentAgentId).reports.push(u);
  }
  const i = /* @__PURE__ */ new Set(), l = (a) => i.has(a.id) ? null : (i.add(a.id), { ...a, reports: a.reports.map(l).filter(
    (u) => u !== null
  ) }), s = o.map(l).filter(
    (a) => a !== null
  );
  for (const a of e)
    if (!i.has(a.id)) {
      const u = l(r.get(a.id));
      u && s.push(u);
    }
  return s;
}
function mC(e, t, n) {
  var s;
  const r = new Map(e.map((a) => [a.id, a])), o = [], i = /* @__PURE__ */ new Set([t]);
  let l = ((s = r.get(t)) == null ? void 0 : s.parentAgentId) ?? "";
  for (; l && l !== n && !i.has(l) && o.length < 50; ) {
    i.add(l);
    const a = r.get(l);
    if (!a) break;
    o.push(a), l = a.parentAgentId;
  }
  return o;
}
const yC = {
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
}, vC = `
.jarvis-org-flow{position:relative;width:100%}
.jarvis-org-flow .react-flow{background:transparent}
.jarvis-org-flow .react-flow__edge-path{stroke:var(--border-strong);stroke-width:2}
.jarvis-org-flow .react-flow__node{font:inherit}
.jarvis-org-flow .react-flow__controls{box-shadow:var(--shadow-card);border:1px solid var(--line);border-radius:var(--rd-12);overflow:hidden;background:var(--panel)}
.jarvis-org-flow .react-flow__controls-button{background:var(--panel);color:var(--ink2);border-bottom:1px solid var(--line);fill:var(--ink2);width:44px;height:44px}
.jarvis-org-flow .react-flow__controls-button:hover{background:var(--surface-hover);color:var(--ink);fill:var(--ink)}
.jarvis-org-flow .react-flow__controls-button:last-child{border-bottom:none}
.jarvis-org-flow .react-flow__attribution{background:transparent;color:var(--ink3);font-size:10px;padding:2px 6px;border:none}
.jarvis-org-flow .react-flow__attribution a{color:var(--ink3)}
.jarvis-org-flow .react-flow__handle{opacity:0;pointer-events:none}
.jarvis-org-flow .node{cursor:pointer}
.jarvis-org-flow .wf-node{width:200px;min-height:56px;text-align:left}
.jarvis-org-flow .wf-editor .react-flow__handle{opacity:1;pointer-events:all;width:10px;height:10px;background:var(--raised);border:2px solid var(--border-strong)}
.jarvis-org-flow .react-flow__node.selected .wf-node{outline:2px solid var(--amber,var(--border-strong));outline-offset:2px}
.jarvis-org-flow .react-flow__edge.selected .react-flow__edge-path{stroke:var(--amber,var(--ink));stroke-width:3}
`;
function fm() {
  if (document.getElementById("jarvis-org-flow-css")) return;
  const e = document.createElement("style");
  e.id = "jarvis-org-flow-css", e.textContent = dC + vC, document.head.appendChild(e);
}
function wC({ data: e }) {
  const t = e.emp;
  return /* @__PURE__ */ P.jsxs("div", { className: "org-node", style: { position: "relative", width: 250, height: 88 }, children: [
    /* @__PURE__ */ P.jsx(mn, { type: "target", position: Q.Top }),
    /* @__PURE__ */ P.jsxs(
      "button",
      {
        type: "button",
        className: "node",
        onClick: () => e.onPick(t.id),
        "aria-label": `${t.name}，${t.role}，上级：${e.boss}，点开独立聊天`,
        children: [
          /* @__PURE__ */ P.jsx("span", { className: "face av-anim-" + t.status, children: /* @__PURE__ */ P.jsx("img", { loading: "lazy", decoding: "async", src: t.avatarSrc, alt: t.avatarAlt }) }),
          /* @__PURE__ */ P.jsxs("span", { children: [
            /* @__PURE__ */ P.jsxs("b", { children: [
              t.name,
              t.paused ? "（已暂停）" : ""
            ] }),
            /* @__PURE__ */ P.jsxs("span", { children: [
              t.role,
              " · ",
              t.dept
            ] }),
            /* @__PURE__ */ P.jsx(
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
    /* @__PURE__ */ P.jsx(mn, { type: "source", position: Q.Bottom })
  ] });
}
function xC({ data: e }) {
  return /* @__PURE__ */ P.jsxs("div", { className: "org-node", style: { position: "relative" }, children: [
    /* @__PURE__ */ P.jsx(mn, { type: "target", position: Q.Top }),
    /* @__PURE__ */ P.jsx("div", { className: "node wf-node", "aria-label": e.label, children: /* @__PURE__ */ P.jsxs("span", { children: [
      /* @__PURE__ */ P.jsx("b", { children: e.label }),
      /* @__PURE__ */ P.jsx("span", { children: e.sub })
    ] }) }),
    /* @__PURE__ */ P.jsx(mn, { type: "source", position: Q.Bottom })
  ] });
}
const dm = { org: wC, workflow: xC };
function _C({ props: e, bridge: t }) {
  let n = [], r = [], o = 420;
  {
    const i = gC(e.employees, e.jarvisId), l = hC(
      i,
      { width: e.availWidth, height: 720 },
      yC
    ), s = [];
    (function u(f) {
      for (const d of f)
        s.push(d), u(d.children);
    })(l.roots), n = s.map((u) => {
      const f = mC(e.employees, u.id, e.jarvisId);
      return {
        id: u.id,
        type: "org",
        position: { x: u.x, y: u.y },
        // 预告卡尺寸，fitView 首帧即按真边界居中（CEO 不偏右）。
        initialWidth: 250,
        initialHeight: 88,
        data: {
          emp: u.emp,
          onPick: t.onPick,
          boss: f.length ? f.map((d) => d.name).join(" ← ") + " ← Hughes" : "Hughes"
        }
      };
    }), r = s.flatMap((u) => u.children.map((f) => ({
      id: `${u.id}->${f.id}`,
      source: u.id,
      target: f.id,
      type: "step"
    })));
    const a = Math.min(1, e.availWidth / Math.max(1, l.width));
    o = Math.round(Math.min(720, l.height * a + 16));
  }
  return /* @__PURE__ */ P.jsx("div", { className: "jarvis-org-flow", "data-org-flow": "ready", style: { height: o }, children: /* @__PURE__ */ P.jsxs(
    om,
    {
      nodes: n,
      edges: r,
      nodeTypes: dm,
      fitView: !0,
      fitViewOptions: { padding: 0.04, maxZoom: 1 },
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
        /* @__PURE__ */ P.jsx(lm, { gap: 24, color: "var(--line)" }),
        /* @__PURE__ */ P.jsx(am, { showZoom: !0, showFitView: !0, showInteractive: !1 })
      ]
    }
  ) });
}
function kC({ props: e, bridge: t }) {
  const n = D.useCallback(
    (x) => {
      var S;
      return ((S = e.nodeTypes.find((E) => E.type === x)) == null ? void 0 : S.label) || x;
    },
    [e.nodeTypes]
  ), r = D.useCallback((x) => x.nodes.map((S, E) => ({
    id: S.id,
    type: "workflow",
    position: S.position || { x: 80 + E % 4 * 220, y: 60 + Math.floor(E / 4) * 140 },
    data: {
      label: S.name || n(S.type),
      sub: n(S.type),
      wfType: S.type,
      wfName: S.name || n(S.type),
      wfConfig: S.config || {}
    }
  })), [n]), o = D.useCallback((x) => x.edges.map((S, E) => ({
    id: S.id || `e${E + 1}`,
    source: S.from,
    target: S.to,
    type: "step",
    data: { condition: S.condition ?? null }
  })), []), [i, l] = D.useState(() => r(e.graph)), [s, a] = D.useState(() => o(e.graph)), [u, f] = D.useState("task"), d = D.useRef(0), c = D.useCallback((x, S) => {
    t.onChange({
      nodes: x.map((E) => ({
        id: E.id,
        type: String(E.data.wfType || "task"),
        name: String(E.data.wfName || E.data.label || ""),
        config: E.data.wfConfig || {},
        position: { x: Math.round(E.position.x), y: Math.round(E.position.y) }
      })),
      edges: S.map((E) => {
        var z;
        return {
          id: E.id,
          from: E.source,
          to: E.target,
          condition: ((z = E.data) == null ? void 0 : z.condition) ?? null
        };
      })
    });
  }, [t]), g = i.find((x) => x.selected), y = s.find((x) => x.selected);
  function w(x) {
    l((S) => {
      const E = P0(x, S);
      if (x.some((z) => z.type === "position" && !z.dragging || z.type === "remove")) {
        const z = new Set(E.map((L) => L.id));
        a((L) => {
          const A = L.filter(
            (F) => z.has(F.source) && z.has(F.target)
          );
          return c(E, A), A;
        });
      }
      return E;
    });
  }
  function _(x) {
    a((S) => {
      const E = b0(x, S);
      return x.some((z) => z.type === "remove") && c(i, E), E;
    });
  }
  function h(x) {
    if (!x.source || !x.target || x.source === x.target || s.some((E) => E.source === x.source && E.target === x.target)) return;
    d.current += 1;
    const S = I0({
      ...x,
      type: "step",
      id: `e-${x.source}-${x.target}-${d.current}`,
      data: { condition: null }
    }, s);
    a(S), c(i, S);
  }
  function m() {
    d.current += 1;
    const x = `${u}-${Date.now().toString(36)}-${d.current}`, S = [...i, {
      id: x,
      type: "workflow",
      position: { x: 120 + i.length % 4 * 60, y: 120 + i.length * 24 },
      data: {
        label: n(u),
        sub: n(u),
        wfType: u,
        wfName: n(u),
        wfConfig: {}
      }
    }];
    l(S), c(S, s);
  }
  function p() {
    if (g && g.data.wfType !== "start") {
      const x = i.filter((E) => E.id !== g.id), S = s.filter(
        (E) => E.source !== g.id && E.target !== g.id
      );
      l(x), a(S), c(x, S);
    } else if (y) {
      const x = s.filter((S) => S.id !== y.id);
      a(x), c(i, x);
    }
  }
  function v(x) {
    if (!g) return;
    const S = i.map((E) => E.id === g.id ? {
      ...E,
      data: { ...E.data, label: x, wfName: x }
    } : E);
    l(S), c(S, s);
  }
  const C = Math.round(Math.min(560, Math.max(320, e.availWidth * 0.62)));
  return /* @__PURE__ */ P.jsxs("div", { children: [
    /* @__PURE__ */ P.jsxs(
      "div",
      {
        className: "work-form",
        role: "group",
        "aria-label": "流程图编辑工具",
        style: { flexWrap: "wrap" },
        children: [
          /* @__PURE__ */ P.jsx(
            "select",
            {
              "aria-label": "要添加的节点类型",
              value: u,
              onChange: (x) => f(x.target.value),
              children: e.nodeTypes.filter((x) => x.type !== "start").map((x) => /* @__PURE__ */ P.jsx("option", { value: x.type, children: x.label }, x.type))
            }
          ),
          /* @__PURE__ */ P.jsx("button", { type: "button", className: "chip", onClick: m, children: "＋ 添加节点" }),
          /* @__PURE__ */ P.jsx(
            "input",
            {
              "aria-label": "选中节点名称",
              placeholder: "选中节点后改名",
              value: g ? String(g.data.wfName || "") : "",
              disabled: !g,
              onChange: (x) => v(x.target.value)
            }
          ),
          /* @__PURE__ */ P.jsx(
            "button",
            {
              type: "button",
              className: "chip",
              onClick: p,
              disabled: !y && (!g || g.data.wfType === "start"),
              children: "删除选中"
            }
          ),
          /* @__PURE__ */ P.jsx("span", { className: "sub", children: "拖节点排版 · 从节点下方圆点拖到另一节点连线 · 点选后可删除" })
        ]
      }
    ),
    /* @__PURE__ */ P.jsx(
      "div",
      {
        className: "jarvis-org-flow wf-editor",
        "data-workflow-editor": "ready",
        style: { height: C },
        children: /* @__PURE__ */ P.jsxs(
          om,
          {
            nodes: i,
            edges: s,
            nodeTypes: dm,
            fitView: !0,
            fitViewOptions: { padding: 0.08, maxZoom: 1, minZoom: 0.55 },
            minZoom: 0.2,
            maxZoom: 1.5,
            nodesDraggable: !0,
            nodesConnectable: !0,
            elementsSelectable: !0,
            deleteKeyCode: ["Backspace", "Delete"],
            onNodesChange: w,
            onEdgesChange: _,
            onConnect: h,
            onBeforeDelete: async ({ nodes: x }) => !x.some((S) => S.data.wfType === "start"),
            panOnDrag: !0,
            zoomOnScroll: !1,
            zoomOnPinch: !0,
            panOnScroll: !1,
            preventScrolling: !1,
            proOptions: { hideAttribution: !1 },
            children: [
              /* @__PURE__ */ P.jsx(lm, { gap: 24, color: "var(--line)" }),
              /* @__PURE__ */ P.jsx(am, { showZoom: !0, showFitView: !0, showInteractive: !1 })
            ]
          }
        )
      }
    )
  ] });
}
function SC(e, t, n) {
  fm();
  const r = Xu(e), o = (i) => r.render(
    /* @__PURE__ */ P.jsx(kC, { props: i, bridge: n }, i.graphKey)
  );
  return o(t), { update: o, unmount() {
    r.unmount();
  } };
}
function EC(e, t, n) {
  fm();
  const r = Xu(e), o = (i) => r.render(/* @__PURE__ */ P.jsx(_C, { props: i, bridge: n }));
  return o(t), {
    update: o,
    unmount() {
      r.unmount();
    }
  };
}
export {
  EC as default,
  EC as mount,
  SC as mountWorkflow
};
