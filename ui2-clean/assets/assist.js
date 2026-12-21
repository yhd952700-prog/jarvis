var Ue = Object.defineProperty;
var We = (e, t, n) => t in e ? Ue(e, t, { enumerable: !0, configurable: !0, writable: !0, value: n }) : e[t] = n;
var O = (e, t, n) => We(e, typeof t != "symbol" ? t + "" : t, n);
var x = /* @__PURE__ */ ((e) => (e[e.Border = -1] = "Border", e[e.Data = 0] = "Data", e[e.Function = 1] = "Function", e[e.Position = 2] = "Position", e[e.Timing = 3] = "Timing", e[e.Alignment = 4] = "Alignment", e))(x || {});
const Ke = [0, 1], _e = [1, 0], be = [2, 3], Fe = [3, 2], Ge = {
  L: Ke,
  M: _e,
  Q: be,
  H: Fe
}, Ve = /^\d*$/, Ye = /^[A-Z0-9 $%*+./:-]*$/, J = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:", ae = 1, ue = 40, me = 3, Xe = 3, H = 40, Je = 10, ke = [
  // Version: (note that index 0 is for padding, and is set to an illegal value)
  // 0,  1,  2,  3,  4,  5,  6,  7,  8,  9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40    Error correction level
  [-1, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  // Low
  [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28],
  // Medium
  [-1, 13, 22, 18, 26, 18, 24, 18, 22, 20, 24, 28, 26, 24, 20, 30, 24, 28, 28, 26, 30, 28, 30, 30, 30, 30, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  // Quartile
  [-1, 17, 28, 22, 16, 22, 28, 26, 26, 24, 28, 24, 28, 22, 24, 24, 30, 28, 28, 26, 28, 30, 24, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30]
  // High
], Se = [
  // Version: (note that index 0 is for padding, and is set to an illegal value)
  // 0, 1, 2, 3, 4, 5, 6, 7, 8, 9,10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40    Error correction level
  [-1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25],
  // Low
  [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49],
  // Medium
  [-1, 1, 1, 2, 2, 4, 4, 6, 6, 8, 8, 8, 10, 12, 16, 12, 17, 16, 18, 21, 20, 23, 23, 25, 27, 29, 34, 34, 35, 38, 40, 43, 45, 48, 51, 53, 56, 59, 62, 65, 68],
  // Quartile
  [-1, 1, 1, 2, 4, 4, 4, 5, 6, 8, 8, 11, 11, 16, 16, 18, 16, 19, 21, 25, 25, 25, 34, 30, 32, 35, 37, 40, 42, 45, 48, 51, 54, 57, 60, 63, 66, 70, 74, 77, 81]
  // High
];
class Qe {
  /* -- Constructor (low level) and fields -- */
  // Creates a new QR Code with the given version number,
  // error correction level, data codeword bytes, and mask number.
  // This is a low-level API that most users should not use directly.
  // A mid-level API is the encodeSegments() function.
  constructor(t, n, s, r) {
    /* -- Fields -- */
    // The width and height of this QR Code, measured in modules, between
    // 21 and 177 (inclusive). This is equal to version * 4 + 17.
    O(this, "size");
    // The index of the mask pattern used in this QR Code, which is between 0 and 7 (inclusive).
    // Even if a QR Code is created with automatic masking requested (mask = -1),
    // the resulting object still has a mask value between 0 and 7.
    O(this, "mask");
    // The modules of this QR Code (false = light, true = dark).
    // Immutable after constructor finishes. Accessed through getModule().
    O(this, "modules", []);
    O(this, "types", []);
    if (this.version = t, this.ecc = n, t < ae || t > ue)
      throw new RangeError("Version value out of range");
    if (r < -1 || r > 7)
      throw new RangeError("Mask value out of range");
    this.size = t * 4 + 17;
    const i = Array.from({ length: this.size }).fill(!1);
    for (let c = 0; c < this.size; c++)
      this.modules.push(i.slice()), this.types.push(i.map(() => 0));
    this.drawFunctionPatterns();
    const o = this.addEccAndInterleave(s);
    if (this.drawCodewords(o), r === -1) {
      let c = 1e9;
      for (let a = 0; a < 8; a++) {
        this.applyMask(a), this.drawFormatBits(a);
        const u = this.getPenaltyScore();
        u < c && (r = a, c = u), this.applyMask(a);
      }
    }
    this.mask = r, this.applyMask(r), this.drawFormatBits(r);
  }
  /* -- Accessor methods -- */
  // Returns the color of the module (pixel) at the given coordinates, which is false
  // for light or true for dark. The top left corner has the coordinates (x=0, y=0).
  // If the given coordinates are out of bounds, then false (light) is returned.
  getModule(t, n) {
    return t >= 0 && t < this.size && n >= 0 && n < this.size && this.modules[n][t];
  }
  /* -- Private helper methods for constructor: Drawing function modules -- */
  // Reads this object's version field, and draws and marks all function modules.
  drawFunctionPatterns() {
    for (let s = 0; s < this.size; s++)
      this.setFunctionModule(6, s, s % 2 === 0, x.Timing), this.setFunctionModule(s, 6, s % 2 === 0, x.Timing);
    this.drawFinderPattern(3, 3), this.drawFinderPattern(this.size - 4, 3), this.drawFinderPattern(3, this.size - 4);
    const t = this.getAlignmentPatternPositions(), n = t.length;
    for (let s = 0; s < n; s++)
      for (let r = 0; r < n; r++)
        s === 0 && r === 0 || s === 0 && r === n - 1 || s === n - 1 && r === 0 || this.drawAlignmentPattern(t[s], t[r]);
    this.drawFormatBits(0), this.drawVersion();
  }
  // Draws two copies of the format bits (with its own error correction code)
  // based on the given mask and this object's error correction level field.
  drawFormatBits(t) {
    const n = this.ecc[1] << 3 | t;
    let s = n;
    for (let i = 0; i < 10; i++)
      s = s << 1 ^ (s >>> 9) * 1335;
    const r = (n << 10 | s) ^ 21522;
    for (let i = 0; i <= 5; i++)
      this.setFunctionModule(8, i, D(r, i));
    this.setFunctionModule(8, 7, D(r, 6)), this.setFunctionModule(8, 8, D(r, 7)), this.setFunctionModule(7, 8, D(r, 8));
    for (let i = 9; i < 15; i++)
      this.setFunctionModule(14 - i, 8, D(r, i));
    for (let i = 0; i < 8; i++)
      this.setFunctionModule(this.size - 1 - i, 8, D(r, i));
    for (let i = 8; i < 15; i++)
      this.setFunctionModule(8, this.size - 15 + i, D(r, i));
    this.setFunctionModule(8, this.size - 8, !0);
  }
  // Draws two copies of the version bits (with its own error correction code),
  // based on this object's version field, iff 7 <= version <= 40.
  drawVersion() {
    if (this.version < 7)
      return;
    let t = this.version;
    for (let s = 0; s < 12; s++)
      t = t << 1 ^ (t >>> 11) * 7973;
    const n = this.version << 12 | t;
    for (let s = 0; s < 18; s++) {
      const r = D(n, s), i = this.size - 11 + s % 3, o = Math.floor(s / 3);
      this.setFunctionModule(i, o, r), this.setFunctionModule(o, i, r);
    }
  }
  // Draws a 9*9 finder pattern including the border separator,
  // with the center module at (x, y). Modules can be out of bounds.
  drawFinderPattern(t, n) {
    for (let s = -4; s <= 4; s++)
      for (let r = -4; r <= 4; r++) {
        const i = Math.max(Math.abs(r), Math.abs(s)), o = t + r, c = n + s;
        o >= 0 && o < this.size && c >= 0 && c < this.size && this.setFunctionModule(o, c, i !== 2 && i !== 4, x.Position);
      }
  }
  // Draws a 5*5 alignment pattern, with the center module
  // at (x, y). All modules must be in bounds.
  drawAlignmentPattern(t, n) {
    for (let s = -2; s <= 2; s++)
      for (let r = -2; r <= 2; r++)
        this.setFunctionModule(
          t + r,
          n + s,
          Math.max(Math.abs(r), Math.abs(s)) !== 1,
          x.Alignment
        );
  }
  // Sets the color of a module and marks it as a function module.
  // Only used by the constructor. Coordinates must be in bounds.
  setFunctionModule(t, n, s, r = x.Function) {
    this.modules[n][t] = s, this.types[n][t] = r;
  }
  /* -- Private helper methods for constructor: Codewords and masking -- */
  // Returns a new byte string representing the given data with the appropriate error correction
  // codewords appended to it, based on this object's version and error correction level.
  addEccAndInterleave(t) {
    const n = this.version, s = this.ecc;
    if (t.length !== U(n, s))
      throw new RangeError("Invalid argument");
    const r = Se[s[0]][n], i = ke[s[0]][n], o = Math.floor(Z(n) / 8), c = r - o % r, a = Math.floor(o / r), u = [], l = ot(i);
    for (let g = 0, p = 0; g < r; g++) {
      const f = t.slice(p, p + a - i + (g < c ? 0 : 1));
      p += f.length;
      const h = ct(f, l);
      g < c && f.push(0), u.push(f.concat(h));
    }
    const d = [];
    for (let g = 0; g < u[0].length; g++)
      u.forEach((p, f) => {
        (g !== a - i || f >= c) && d.push(p[g]);
      });
    return d;
  }
  // Draws the given sequence of 8-bit codewords (data and error correction) onto the entire
  // data area of this QR Code. Function modules need to be marked off before this is called.
  drawCodewords(t) {
    if (t.length !== Math.floor(Z(this.version) / 8))
      throw new RangeError("Invalid argument");
    let n = 0;
    for (let s = this.size - 1; s >= 1; s -= 2) {
      s === 6 && (s = 5);
      for (let r = 0; r < this.size; r++)
        for (let i = 0; i < 2; i++) {
          const o = s - i, a = (s + 1 & 2) === 0 ? this.size - 1 - r : r;
          !this.types[a][o] && n < t.length * 8 && (this.modules[a][o] = D(t[n >>> 3], 7 - (n & 7)), n++);
        }
    }
  }
  // XORs the codeword modules in this QR Code with the given mask pattern.
  // The function modules must be marked and the codeword bits must be drawn
  // before masking. Due to the arithmetic of XOR, calling applyMask() with
  // the same mask value a second time will undo the mask. A final well-formed
  // QR Code needs exactly one (not zero, two, etc.) mask applied.
  applyMask(t) {
    if (t < 0 || t > 7)
      throw new RangeError("Mask value out of range");
    for (let n = 0; n < this.size; n++)
      for (let s = 0; s < this.size; s++) {
        let r;
        switch (t) {
          case 0:
            r = (s + n) % 2 === 0;
            break;
          case 1:
            r = n % 2 === 0;
            break;
          case 2:
            r = s % 3 === 0;
            break;
          case 3:
            r = (s + n) % 3 === 0;
            break;
          case 4:
            r = (Math.floor(s / 3) + Math.floor(n / 2)) % 2 === 0;
            break;
          case 5:
            r = s * n % 2 + s * n % 3 === 0;
            break;
          case 6:
            r = (s * n % 2 + s * n % 3) % 2 === 0;
            break;
          case 7:
            r = ((s + n) % 2 + s * n % 3) % 2 === 0;
            break;
          default:
            throw new Error("Unreachable");
        }
        !this.types[n][s] && r && (this.modules[n][s] = !this.modules[n][s]);
      }
  }
  // Calculates and returns the penalty score based on state of this QR Code's current modules.
  // This is used by the automatic mask choice algorithm to find the mask pattern that yields the lowest score.
  getPenaltyScore() {
    let t = 0;
    for (let i = 0; i < this.size; i++) {
      let o = !1, c = 0;
      const a = [0, 0, 0, 0, 0, 0, 0];
      for (let u = 0; u < this.size; u++)
        this.modules[i][u] === o ? (c++, c === 5 ? t += me : c > 5 && t++) : (this.finderPenaltyAddHistory(c, a), o || (t += this.finderPenaltyCountPatterns(a) * H), o = this.modules[i][u], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, a) * H;
    }
    for (let i = 0; i < this.size; i++) {
      let o = !1, c = 0;
      const a = [0, 0, 0, 0, 0, 0, 0];
      for (let u = 0; u < this.size; u++)
        this.modules[u][i] === o ? (c++, c === 5 ? t += me : c > 5 && t++) : (this.finderPenaltyAddHistory(c, a), o || (t += this.finderPenaltyCountPatterns(a) * H), o = this.modules[u][i], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, a) * H;
    }
    for (let i = 0; i < this.size - 1; i++)
      for (let o = 0; o < this.size - 1; o++) {
        const c = this.modules[i][o];
        c === this.modules[i][o + 1] && c === this.modules[i + 1][o] && c === this.modules[i + 1][o + 1] && (t += Xe);
      }
    let n = 0;
    for (const i of this.modules)
      n = i.reduce((o, c) => o + (c ? 1 : 0), n);
    const s = this.size * this.size, r = Math.ceil(Math.abs(n * 20 - s * 10) / s) - 1;
    return t += r * Je, t;
  }
  /* -- Private helper functions -- */
  // Returns an ascending list of positions of alignment patterns for this version number.
  // Each position is in the range [0,177), and are used on both the x and y axes.
  // This could be implemented as lookup table of 40 variable-length lists of integers.
  getAlignmentPatternPositions() {
    if (this.version === 1)
      return [];
    {
      const t = Math.floor(this.version / 7) + 2, n = this.version === 32 ? 26 : Math.ceil((this.version * 4 + 4) / (t * 2 - 2)) * 2, s = [6];
      for (let r = this.size - 7; s.length < t; r -= n)
        s.splice(1, 0, r);
      return s;
    }
  }
  // Can only be called immediately after a light run is added, and
  // returns either 0, 1, or 2. A helper function for getPenaltyScore().
  finderPenaltyCountPatterns(t) {
    const n = t[1], s = n > 0 && t[2] === n && t[3] === n * 3 && t[4] === n && t[5] === n;
    return (s && t[0] >= n * 4 && t[6] >= n ? 1 : 0) + (s && t[6] >= n * 4 && t[0] >= n ? 1 : 0);
  }
  // Must be called at the end of a line (row or column) of modules. A helper function for getPenaltyScore().
  finderPenaltyTerminateAndCount(t, n, s) {
    return t && (this.finderPenaltyAddHistory(n, s), n = 0), n += this.size, this.finderPenaltyAddHistory(n, s), this.finderPenaltyCountPatterns(s);
  }
  // Pushes the given value to the front and drops the last value. A helper function for getPenaltyScore().
  finderPenaltyAddHistory(t, n) {
    n[0] === 0 && (t += this.size), n.pop(), n.unshift(t);
  }
}
function I(e, t, n) {
  if (t < 0 || t > 31 || e >>> t)
    throw new RangeError("Value out of range");
  for (let s = t - 1; s >= 0; s--)
    n.push(e >>> s & 1);
}
function D(e, t) {
  return (e >>> t & 1) !== 0;
}
class le {
  // Creates a new QR Code segment with the given attributes and data.
  // The character count (numChars) must agree with the mode and the bit buffer length,
  // but the constraint isn't checked. The given bit buffer is cloned and stored.
  constructor(t, n, s) {
    if (this.mode = t, this.numChars = n, this.bitData = s, n < 0)
      throw new RangeError("Invalid argument");
    this.bitData = s.slice();
  }
  /* -- Methods -- */
  // Returns a new copy of the data bits of this segment.
  getData() {
    return this.bitData.slice();
  }
}
const Ze = [1, 10, 12, 14], qe = [2, 9, 11, 13], et = [4, 8, 16, 16];
function De(e, t) {
  return e[Math.floor((t + 7) / 17) + 1];
}
function Ie(e) {
  const t = [];
  for (const n of e)
    I(n, 8, t);
  return new le(et, e.length, t);
}
function tt(e) {
  if (!Be(e))
    throw new RangeError("String contains non-numeric characters");
  const t = [];
  for (let n = 0; n < e.length; ) {
    const s = Math.min(e.length - n, 3);
    I(Number.parseInt(e.substring(n, n + s), 10), s * 3 + 1, t), n += s;
  }
  return new le(Ze, e.length, t);
}
function nt(e) {
  if (!Ne(e))
    throw new RangeError("String contains unencodable characters in alphanumeric mode");
  const t = [];
  let n;
  for (n = 0; n + 2 <= e.length; n += 2) {
    let s = J.indexOf(e.charAt(n)) * 45;
    s += J.indexOf(e.charAt(n + 1)), I(s, 11, t);
  }
  return n < e.length && I(J.indexOf(e.charAt(n)), 6, t), new le(qe, e.length, t);
}
function st(e) {
  return e === "" ? [] : Be(e) ? [tt(e)] : Ne(e) ? [nt(e)] : [Ie(it(e))];
}
function Be(e) {
  return Ve.test(e);
}
function Ne(e) {
  return Ye.test(e);
}
function rt(e, t) {
  let n = 0;
  for (const s of e) {
    const r = De(s.mode, t);
    if (s.numChars >= 1 << r)
      return Number.POSITIVE_INFINITY;
    n += 4 + r + s.bitData.length;
  }
  return n;
}
function it(e) {
  e = encodeURI(e);
  const t = [];
  for (let n = 0; n < e.length; n++)
    e.charAt(n) !== "%" ? t.push(e.charCodeAt(n)) : (t.push(Number.parseInt(e.substring(n + 1, n + 3), 16)), n += 2);
  return t;
}
function Z(e) {
  if (e < ae || e > ue)
    throw new RangeError("Version number out of range");
  let t = (16 * e + 128) * e + 64;
  if (e >= 2) {
    const n = Math.floor(e / 7) + 2;
    t -= (25 * n - 10) * n - 55, e >= 7 && (t -= 36);
  }
  return t;
}
function U(e, t) {
  return Math.floor(Z(e) / 8) - ke[t[0]][e] * Se[t[0]][e];
}
function ot(e) {
  if (e < 1 || e > 255)
    throw new RangeError("Degree out of range");
  const t = [];
  for (let s = 0; s < e - 1; s++)
    t.push(0);
  t.push(1);
  let n = 1;
  for (let s = 0; s < e; s++) {
    for (let r = 0; r < t.length; r++)
      t[r] = q(t[r], n), r + 1 < t.length && (t[r] ^= t[r + 1]);
    n = q(n, 2);
  }
  return t;
}
function ct(e, t) {
  const n = t.map((s) => 0);
  for (const s of e) {
    const r = s ^ n.shift();
    n.push(0), t.forEach((i, o) => n[o] ^= q(i, r));
  }
  return n;
}
function q(e, t) {
  if (e >>> 8 || t >>> 8)
    throw new RangeError("Byte out of range");
  let n = 0;
  for (let s = 7; s >= 0; s--)
    n = n << 1 ^ (n >>> 7) * 285, n ^= (t >>> s & 1) * e;
  return n;
}
function at(e, t, n = 1, s = 40, r = -1, i = !0) {
  if (!(ae <= n && n <= s && s <= ue) || r < -1 || r > 7)
    throw new RangeError("Invalid value");
  let o, c;
  for (o = n; ; o++) {
    const d = U(o, t) * 8, g = rt(e, o);
    if (g <= d) {
      c = g;
      break;
    }
    if (o >= s)
      throw new RangeError("Data too long");
  }
  for (const d of [_e, be, Fe])
    i && c <= U(o, d) * 8 && (t = d);
  const a = [];
  for (const d of e) {
    I(d.mode[0], 4, a), I(d.numChars, De(d.mode, o), a);
    for (const g of d.getData())
      a.push(g);
  }
  const u = U(o, t) * 8;
  I(0, Math.min(4, u - a.length), a), I(0, (8 - a.length % 8) % 8, a);
  for (let d = 236; a.length < u; d ^= 253)
    I(d, 8, a);
  const l = Array.from({ length: Math.ceil(a.length / 8) }, () => 0);
  return a.forEach((d, g) => l[g >>> 3] |= d << 7 - (g & 7)), new Qe(o, t, l, r);
}
function ut(e, t) {
  var d;
  const {
    ecc: n = "L",
    boostEcc: s = !1,
    minVersion: r = 1,
    maxVersion: i = 40,
    maskPattern: o = -1,
    border: c = 1
  } = t || {}, a = typeof e == "string" ? st(e) : Array.isArray(e) ? [Ie(e)] : void 0;
  if (!a)
    throw new Error(`uqr only supports encoding string and binary data, but got: ${typeof e}`);
  const u = at(
    a,
    Ge[n],
    r,
    i,
    o,
    s
  ), l = lt({
    version: u.version,
    maskPattern: u.mask,
    size: u.size,
    data: u.modules,
    types: u.types
  }, c);
  return t != null && t.invert && (l.data = l.data.map((g) => g.map((p) => !p))), (d = t == null ? void 0 : t.onEncoded) == null || d.call(t, l), l;
}
function lt(e, t = 1) {
  if (!t)
    return e;
  const { size: n } = e, s = n + t * 2;
  e.size = s, e.data.forEach((i) => {
    for (let o = 0; o < t; o++)
      i.unshift(!1), i.push(!1);
  });
  for (let i = 0; i < t; i++)
    e.data.unshift(Array.from({ length: s }, (o) => !1)), e.data.push(Array.from({ length: s }, (o) => !1));
  const r = x.Border;
  e.types.forEach((i) => {
    for (let o = 0; o < t; o++)
      i.unshift(r), i.push(r);
  });
  for (let i = 0; i < t; i++)
    e.types.unshift(Array.from({ length: s }, (o) => r)), e.types.push(Array.from({ length: s }, (o) => r));
  return e;
}
function pe(e) {
  return e.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function ht(e, t = {}) {
  const n = ut(e, t), {
    pixelSize: s = 10,
    whiteColor: r = "white",
    blackColor: i = "black"
  } = t, o = n.size * s, c = n.size * s;
  let a = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${c} ${o}">`;
  const u = [];
  for (let l = 0; l < n.size; l++)
    for (let d = 0; d < n.size; d++) {
      const g = d * s, p = l * s;
      n.data[l][d] && u.push(`M${g},${p}h${s}v${s}h-${s}z`);
    }
  return a += `<rect fill="${pe(r)}" width="${c}" height="${o}"/>`, a += `<path fill="${pe(i)}" d="${u.join("")}"/>`, a += "</svg>", a;
}
function B(e) {
  return Array.isArray ? Array.isArray(e) : xe(e) === "[object Array]";
}
function ft(e) {
  if (typeof e == "string") return e;
  if (typeof e == "bigint") return e.toString();
  const t = e + "";
  return t == "0" && 1 / e == -1 / 0 ? "-0" : t;
}
function ee(e) {
  return e == null ? "" : ft(e);
}
function _(e) {
  return typeof e == "string";
}
function W(e) {
  return typeof e == "number";
}
function dt(e) {
  return e === !0 || e === !1 || gt(e) && xe(e) == "[object Boolean]";
}
function Re(e) {
  return typeof e == "object";
}
function gt(e) {
  return Re(e) && e !== null;
}
function k(e) {
  return e != null;
}
function j(e) {
  return !e.trim().length;
}
function xe(e) {
  return e == null ? e === void 0 ? "[object Undefined]" : "[object Null]" : Object.prototype.toString.call(e);
}
const mt = "Incorrect 'index' type", te = "Invalid doc index: must be a non-negative integer within the bounds of the docs array", pt = (e) => `Invalid value for key ${e}`, At = (e) => `Pattern length exceeds max of ${e}.`, wt = (e) => `Missing ${e} property in key`, Ct = (e) => `Property 'weight' in key '${e}' must be a positive integer`, Mt = "Fuse.match does not support useTokenSearch: token search requires corpus-level statistics (df, fieldCount) that a one-off string comparison does not have. Use new Fuse(...).search(...) instead.", Ae = Object.prototype.hasOwnProperty;
var yt = class {
  constructor(e) {
    this._keys = [], this._keyMap = {};
    let t = 0;
    e.forEach((n) => {
      const s = Pe(n);
      this._keys.push(s), this._keyMap[s.id] = s, t += s.weight;
    }), this._keys.forEach((n) => {
      n.weight /= t;
    });
  }
  get(e) {
    return this._keyMap[e];
  }
  keys() {
    return this._keys;
  }
  toJSON() {
    return JSON.stringify(this._keys);
  }
};
function Pe(e) {
  let t = null, n = null, s = null, r = 1, i = null;
  if (_(e) || B(e))
    s = e, t = we(e), n = K(e);
  else {
    if (!Ae.call(e, "name")) throw new Error(wt("name"));
    const o = e.name;
    if (s = o, Ae.call(e, "weight") && e.weight !== void 0 && (r = e.weight, r <= 0))
      throw new Error(Ct(K(o)));
    t = we(o), n = K(o), i = e.getFn ?? null;
  }
  return {
    path: t,
    id: n,
    weight: r,
    src: s,
    getFn: i
  };
}
function we(e) {
  return B(e) ? e : e.split(".");
}
function K(e) {
  return B(e) ? e.join(".") : e;
}
function Et(e, t) {
  const n = [];
  let s = !1;
  const r = (i, o, c, a) => {
    if (k(i))
      if (!o[c]) n.push(a !== void 0 ? {
        v: i,
        i: a
      } : i);
      else {
        const u = i[o[c]];
        if (!k(u)) return;
        if (c === o.length - 1 && (_(u) || W(u) || dt(u) || typeof u == "bigint")) n.push(a !== void 0 ? {
          v: ee(u),
          i: a
        } : ee(u));
        else if (B(u)) {
          s = !0;
          for (let l = 0, d = u.length; l < d; l += 1) r(u[l], o, c + 1, l);
        } else o.length && r(u, o, c + 1, a);
      }
  };
  return r(e, _(t) ? t.split(".") : t, 0), s ? n : n[0];
}
const vt = {
  includeMatches: !1,
  findAllMatches: !1,
  minMatchCharLength: 1
}, _t = {
  isCaseSensitive: !1,
  ignoreDiacritics: !1,
  includeScore: !1,
  keys: [],
  shouldSort: !0,
  sortFn: (e, t) => e.score === t.score ? e.idx < t.idx ? -1 : 1 : e.score < t.score ? -1 : 1
}, bt = {
  location: 0,
  threshold: 0.6,
  distance: 100
}, Ft = {
  useExtendedSearch: !1,
  useTokenSearch: !1,
  tokenize: void 0,
  tokenMatch: "any",
  getFn: Et,
  ignoreLocation: !1,
  ignoreFieldNorm: !1,
  fieldNormWeight: 1
}, A = Object.freeze({
  ..._t,
  ...vt,
  ...bt,
  ...Ft
});
function kt(e) {
  return e >= 9 && e <= 13 || e === 32 || e === 160;
}
function St(e = 1, t = 3) {
  const n = /* @__PURE__ */ new Map(), s = Math.pow(10, t);
  return {
    get(r) {
      let i = 0, o = !1;
      for (let a = 0; a < r.length; a++) kt(r.charCodeAt(a)) ? o = !1 : o || (i++, o = !0);
      if (i === 0 && (i = 1), n.has(i)) return n.get(i);
      const c = Math.round(s / Math.pow(i, 0.5 * e)) / s;
      return n.set(i, c), c;
    },
    clear() {
      n.clear();
    }
  };
}
var he = class {
  constructor({ getFn: e = A.getFn, fieldNormWeight: t = A.fieldNormWeight } = {}) {
    this.norm = St(t, 3), this.getFn = e, this.isCreated = !1, this.docs = [], this.keys = [], this._keysMap = {}, this.setIndexRecords();
  }
  setSources(e = []) {
    this.docs = e;
  }
  setIndexRecords(e = []) {
    this.records = e;
  }
  setKeys(e = []) {
    this.keys = e, this._keysMap = {}, e.forEach((t, n) => {
      this._keysMap[t.id] = n;
    });
  }
  create() {
    if (this.isCreated || !this.docs.length) return;
    this.isCreated = !0;
    const e = this.docs.length;
    this.records = new Array(e);
    let t = 0;
    if (_(this.docs[0])) for (let n = 0; n < e; n++) {
      const s = this._createStringRecord(this.docs[n], n);
      s && (this.records[t++] = s);
    }
    else for (let n = 0; n < e; n++) this.records[t++] = this._createObjectRecord(this.docs[n], n);
    this.records.length = t, this.norm.clear();
  }
  add(e, t) {
    if (!Number.isInteger(t) || t < 0) throw new Error(te);
    if (_(e)) {
      const s = this._createStringRecord(e, t);
      return s && this.records.push(s), s;
    }
    const n = this._createObjectRecord(e, t);
    return this.records.push(n), n;
  }
  removeAt(e) {
    if (!Number.isInteger(e) || e < 0) throw new Error(te);
    for (let t = 0, n = this.records.length; t < n; t += 1) if (this.records[t].i === e) {
      this.records.splice(t, 1);
      break;
    }
    for (let t = 0, n = this.records.length; t < n; t += 1) this.records[t].i > e && (this.records[t].i -= 1);
  }
  removeAll(e) {
    const t = /* @__PURE__ */ new Set();
    for (const s of e) Number.isInteger(s) && s >= 0 && t.add(s);
    if (t.size === 0) return;
    this.records = this.records.filter((s) => !t.has(s.i));
    const n = Array.from(t).sort((s, r) => s - r);
    for (const s of this.records) {
      let r = 0, i = n.length;
      for (; r < i; ) {
        const o = r + i >>> 1;
        n[o] < s.i ? r = o + 1 : i = o;
      }
      s.i -= r;
    }
  }
  getValueForItemAtKeyId(e, t) {
    return e[this._keysMap[t]];
  }
  size() {
    return this.records.length;
  }
  _createStringRecord(e, t) {
    return !k(e) || j(e) ? null : {
      v: e,
      i: t,
      n: this.norm.get(e)
    };
  }
  _createObjectRecord(e, t) {
    const n = {
      i: t,
      $: {}
    };
    for (let s = 0, r = this.keys.length; s < r; s++) {
      const i = this.keys[s], o = i.getFn ? i.getFn(e) : this.getFn(e, i.path);
      if (k(o)) {
        if (B(o)) {
          const c = [];
          for (let a = 0, u = o.length; a < u; a += 1) {
            const l = o[a];
            if (k(l)) {
              if (_(l)) {
                if (!j(l)) {
                  const d = {
                    v: l,
                    i: a,
                    n: this.norm.get(l)
                  };
                  c.push(d);
                }
              } else if (k(l.v)) {
                const d = _(l.v) ? l.v : ee(l.v);
                if (!j(d)) {
                  const g = {
                    v: d,
                    i: l.i,
                    n: this.norm.get(d)
                  };
                  c.push(g);
                }
              }
            }
          }
          n.$[s] = c;
        } else if (_(o) && !j(o)) {
          const c = {
            v: o,
            n: this.norm.get(o)
          };
          n.$[s] = c;
        }
      }
    }
    return n;
  }
  toJSON() {
    return {
      keys: this.keys.map(({ getFn: e, ...t }) => t),
      records: this.records
    };
  }
};
function Le(e, t, { getFn: n = A.getFn, fieldNormWeight: s = A.fieldNormWeight } = {}) {
  const r = new he({
    getFn: n,
    fieldNormWeight: s
  });
  return r.setKeys(e.map(Pe)), r.setSources(t), r.create(), r;
}
function Dt(e, { getFn: t = A.getFn, fieldNormWeight: n = A.fieldNormWeight } = {}) {
  const { keys: s, records: r } = e, i = new he({
    getFn: t,
    fieldNormWeight: n
  });
  return i.setKeys(s), i.setIndexRecords(r), i;
}
function It(e = [], t = A.minMatchCharLength) {
  const n = [];
  let s = -1, r = -1, i = 0;
  for (let o = e.length; i < o; i += 1) {
    const c = e[i];
    c && s === -1 ? s = i : !c && s !== -1 && (r = i - 1, r - s + 1 >= t && n.push([s, r]), s = -1);
  }
  return e[i - 1] && i - s >= t && n.push([s, i - 1]), n;
}
function Bt(e, t, n, { location: s = A.location, distance: r = A.distance, threshold: i = A.threshold, findAllMatches: o = A.findAllMatches, minMatchCharLength: c = A.minMatchCharLength, includeMatches: a = A.includeMatches, ignoreLocation: u = A.ignoreLocation } = {}) {
  if (t.length > 32) throw new Error(At(32));
  const l = t.length, d = e.length, g = Math.max(0, Math.min(s, d));
  let p = i, f = g;
  const h = (y, E) => {
    const b = y / l;
    if (u) return b;
    const T = Math.abs(g - E);
    return r ? b + T / r : T ? 1 : b;
  }, m = c > 1 || a, w = m ? Array(d) : [];
  let C;
  for (; (C = e.indexOf(t, f)) > -1; ) {
    const y = h(0, C);
    if (p = Math.min(y, p), f = C + l, m) {
      let E = 0;
      for (; E < l; )
        w[C + E] = 1, E += 1;
    }
  }
  f = -1;
  let M = [], v = 1, F = 0, R = l + d;
  const $ = 1 << l - 1;
  for (let y = 0; y < l; y += 1) {
    let E = 0, b = R;
    for (; E < b; )
      h(y, g + b) <= p ? E = b : R = b, b = Math.floor((R - E) / 2 + E);
    R = b;
    let T = Math.max(1, g - b + 1);
    const Y = o ? d : Math.min(g + b, d) + l, L = Array(Y + 2);
    L[Y + 1] = (1 << y) - 1;
    for (let S = Y; S >= T; S -= 1) {
      const X = S - 1, je = n[e[X]];
      if (L[S] = (L[S + 1] << 1 | 1) & je, y && (L[S] |= (M[S + 1] | M[S]) << 1 | 1 | M[S + 1]), L[S] & $ && (v = h(y, X), v <= p)) {
        if (p = v, f = X, F = y, f <= g) break;
        T = Math.max(1, 2 * g - f);
      }
    }
    if (h(y + 1, g) > p) break;
    M = L;
  }
  if (m && f >= 0) {
    const y = Math.min(d - 1, f + l - 1 + F);
    for (let E = f; E <= y; E += 1) n[e[E]] && (w[E] = 1);
  }
  const P = {
    isMatch: f >= 0,
    score: Math.max(1e-3, v)
  };
  if (m) {
    const y = It(w, c);
    y.length ? a && (P.indices = y) : P.isMatch = !1;
  }
  return P;
}
function Nt(e) {
  const t = {};
  for (let n = 0, s = e.length; n < s; n += 1) {
    const r = e.charAt(n);
    t[r] = (t[r] || 0) | 1 << s - n - 1;
  }
  return t;
}
function fe(e) {
  if (e.length <= 1) return e;
  e.sort((n, s) => n[0] - s[0] || n[1] - s[1]);
  const t = [e[0]];
  for (let n = 1, s = e.length; n < s; n += 1) {
    const r = t[t.length - 1], i = e[n];
    i[0] <= r[1] + 1 ? r[1] = Math.max(r[1], i[1]) : t.push(i);
  }
  return t;
}
const Te = {
  ł: "l",
  Ł: "L",
  đ: "d",
  Đ: "D",
  ø: "o",
  Ø: "O",
  ħ: "h",
  Ħ: "H",
  ŧ: "t",
  Ŧ: "T",
  ı: "i",
  ß: "ss"
}, Rt = new RegExp("[" + Object.keys(Te).join("") + "]", "g"), z = typeof String.prototype.normalize == "function" ? (e) => e.normalize("NFD").replace(/[\u0300-\u036F\u0483-\u0489\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED\u0711\u0730-\u074A\u07A6-\u07B0\u07EB-\u07F3\u07FD\u0816-\u0819\u081B-\u0823\u0825-\u0827\u0829-\u082D\u0859-\u085B\u08D3-\u08E1\u08E3-\u0903\u093A-\u093C\u093E-\u094F\u0951-\u0957\u0962\u0963\u0981-\u0983\u09BC\u09BE-\u09C4\u09C7\u09C8\u09CB-\u09CD\u09D7\u09E2\u09E3\u09FE\u0A01-\u0A03\u0A3C\u0A3E-\u0A42\u0A47\u0A48\u0A4B-\u0A4D\u0A51\u0A70\u0A71\u0A75\u0A81-\u0A83\u0ABC\u0ABE-\u0AC5\u0AC7-\u0AC9\u0ACB-\u0ACD\u0AE2\u0AE3\u0AFA-\u0AFF\u0B01-\u0B03\u0B3C\u0B3E-\u0B44\u0B47\u0B48\u0B4B-\u0B4D\u0B56\u0B57\u0B62\u0B63\u0B82\u0BBE-\u0BC2\u0BC6-\u0BC8\u0BCA-\u0BCD\u0BD7\u0C00-\u0C04\u0C3E-\u0C44\u0C46-\u0C48\u0C4A-\u0C4D\u0C55\u0C56\u0C62\u0C63\u0C81-\u0C83\u0CBC\u0CBE-\u0CC4\u0CC6-\u0CC8\u0CCA-\u0CCD\u0CD5\u0CD6\u0CE2\u0CE3\u0D00-\u0D03\u0D3B\u0D3C\u0D3E-\u0D44\u0D46-\u0D48\u0D4A-\u0D4D\u0D57\u0D62\u0D63\u0D82\u0D83\u0DCA\u0DCF-\u0DD4\u0DD6\u0DD8-\u0DDF\u0DF2\u0DF3\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\u0EB1\u0EB4-\u0EB9\u0EBB\u0EBC\u0EC8-\u0ECD\u0F18\u0F19\u0F35\u0F37\u0F39\u0F3E\u0F3F\u0F71-\u0F84\u0F86\u0F87\u0F8D-\u0F97\u0F99-\u0FBC\u0FC6\u102B-\u103E\u1056-\u1059\u105E-\u1060\u1062-\u1064\u1067-\u106D\u1071-\u1074\u1082-\u108D\u108F\u109A-\u109D\u135D-\u135F\u1712-\u1714\u1732-\u1734\u1752\u1753\u1772\u1773\u17B4-\u17D3\u17DD\u180B-\u180D\u1885\u1886\u18A9\u1920-\u192B\u1930-\u193B\u1A17-\u1A1B\u1A55-\u1A5E\u1A60-\u1A7C\u1A7F\u1AB0-\u1ABE\u1B00-\u1B04\u1B34-\u1B44\u1B6B-\u1B73\u1B80-\u1B82\u1BA1-\u1BAD\u1BE6-\u1BF3\u1C24-\u1C37\u1CD0-\u1CD2\u1CD4-\u1CE8\u1CED\u1CF2-\u1CF4\u1CF7-\u1CF9\u1DC0-\u1DF9\u1DFB-\u1DFF\u20D0-\u20F0\u2CEF-\u2CF1\u2D7F\u2DE0-\u2DFF\u302A-\u302F\u3099\u309A\uA66F-\uA672\uA674-\uA67D\uA69E\uA69F\uA6F0\uA6F1\uA802\uA806\uA80B\uA823-\uA827\uA880\uA881\uA8B4-\uA8C5\uA8E0-\uA8F1\uA8FF\uA926-\uA92D\uA947-\uA953\uA980-\uA983\uA9B3-\uA9C0\uA9E5\uAA29-\uAA36\uAA43\uAA4C\uAA4D\uAA7B-\uAA7D\uAAB0\uAAB2-\uAAB4\uAAB7\uAAB8\uAABE\uAABF\uAAC1\uAAEB-\uAAEF\uAAF5\uAAF6\uABE3-\uABEA\uABEC\uABED\uFB1E\uFE00-\uFE0F\uFE20-\uFE2F]/g, "").replace(Rt, (t) => Te[t]) : (e) => e;
var de = class {
  constructor(e, { location: t = A.location, threshold: n = A.threshold, distance: s = A.distance, includeMatches: r = A.includeMatches, findAllMatches: i = A.findAllMatches, minMatchCharLength: o = A.minMatchCharLength, isCaseSensitive: c = A.isCaseSensitive, ignoreDiacritics: a = A.ignoreDiacritics, ignoreLocation: u = A.ignoreLocation } = {}) {
    if (this.options = {
      location: t,
      threshold: n,
      distance: s,
      includeMatches: r,
      findAllMatches: i,
      minMatchCharLength: o,
      isCaseSensitive: c,
      ignoreDiacritics: a,
      ignoreLocation: u
    }, e = c ? e : e.toLowerCase(), e = a ? z(e) : e, this.pattern = e, this.chunks = [], !this.pattern.length) return;
    const l = (g, p) => {
      this.chunks.push({
        pattern: g,
        alphabet: Nt(g),
        startIndex: p
      });
    }, d = this.pattern.length;
    if (d > 32) {
      let g = 0;
      const p = d % 32, f = d - p;
      for (; g < f; )
        l(this.pattern.substr(g, 32), g), g += 32;
      if (p) {
        const h = d - 32;
        l(this.pattern.substr(h), h);
      }
    } else l(this.pattern, 0);
  }
  searchIn(e) {
    const { isCaseSensitive: t, ignoreDiacritics: n, includeMatches: s } = this.options;
    if (e = t ? e : e.toLowerCase(), e = n ? z(e) : e, this.pattern === e) {
      if (e.length < this.options.minMatchCharLength) return {
        isMatch: !1,
        score: 1
      };
      const f = {
        isMatch: !0,
        score: 0
      };
      return s && (f.indices = [[0, e.length - 1]]), f;
    }
    const { location: r, distance: i, threshold: o, findAllMatches: c, minMatchCharLength: a, ignoreLocation: u } = this.options, l = [];
    let d = 0, g = !1;
    this.chunks.forEach(({ pattern: f, alphabet: h, startIndex: m }) => {
      const { isMatch: w, score: C, indices: M } = Bt(e, f, h, {
        location: r + m,
        distance: i,
        threshold: o,
        findAllMatches: c,
        minMatchCharLength: a,
        includeMatches: s,
        ignoreLocation: u
      });
      w && (g = !0), d += C, w && M && l.push(...M);
    });
    const p = {
      isMatch: g,
      score: g ? d / this.chunks.length : 1
    };
    return g && s && (p.indices = fe(l)), p;
  }
};
const xt = /* @__PURE__ */ new Set(["fuzzy", "include"]);
function Pt(e) {
  return e.startsWith("inverse");
}
const ne = [
  {
    type: "exact",
    multiRegex: /^="(.*)"$/,
    singleRegex: /^=(.*)$/,
    create: (e) => ({
      type: "exact",
      search(t) {
        const n = t === e;
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [0, e.length - 1]
        };
      }
    })
  },
  {
    type: "include",
    multiRegex: /^'"(.*)"$/,
    singleRegex: /^'(.*)$/,
    create: (e) => ({
      type: "include",
      search(t) {
        let n = 0, s;
        const r = [], i = e.length;
        for (; (s = t.indexOf(e, n)) > -1; )
          n = s + i, r.push([s, n - 1]);
        const o = !!r.length;
        return {
          isMatch: o,
          score: o ? 0 : 1,
          indices: r
        };
      }
    })
  },
  {
    type: "prefix-exact",
    multiRegex: /^\^"(.*)"$/,
    singleRegex: /^\^(.*)$/,
    create: (e) => ({
      type: "prefix-exact",
      search(t) {
        const n = t.startsWith(e);
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [0, e.length - 1]
        };
      }
    })
  },
  {
    type: "inverse-prefix-exact",
    multiRegex: /^!\^"(.*)"$/,
    singleRegex: /^!\^(.*)$/,
    create: (e) => ({
      type: "inverse-prefix-exact",
      search(t) {
        const n = !t.startsWith(e);
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [0, t.length - 1]
        };
      }
    })
  },
  {
    type: "inverse-suffix-exact",
    multiRegex: /^!"(.*)"\$$/,
    singleRegex: /^!(.*)\$$/,
    create: (e) => ({
      type: "inverse-suffix-exact",
      search(t) {
        const n = !t.endsWith(e);
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [0, t.length - 1]
        };
      }
    })
  },
  {
    type: "suffix-exact",
    multiRegex: /^"(.*)"\$$/,
    singleRegex: /^(.*)\$$/,
    create: (e) => ({
      type: "suffix-exact",
      search(t) {
        const n = t.endsWith(e);
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [t.length - e.length, t.length - 1]
        };
      }
    })
  },
  {
    type: "inverse-exact",
    multiRegex: /^!"(.*)"$/,
    singleRegex: /^!(.*)$/,
    create: (e) => ({
      type: "inverse-exact",
      search(t) {
        const n = t.indexOf(e) === -1;
        return {
          isMatch: n,
          score: n ? 0 : 1,
          indices: [0, t.length - 1]
        };
      }
    })
  },
  {
    type: "fuzzy",
    multiRegex: /^"(.*)"$/,
    singleRegex: /^(.*)$/,
    create: (e, t = {}) => {
      const n = new de(e, {
        location: t.location ?? A.location,
        threshold: t.threshold ?? A.threshold,
        distance: t.distance ?? A.distance,
        includeMatches: t.includeMatches ?? A.includeMatches,
        findAllMatches: t.findAllMatches ?? A.findAllMatches,
        minMatchCharLength: t.minMatchCharLength ?? A.minMatchCharLength,
        isCaseSensitive: t.isCaseSensitive ?? A.isCaseSensitive,
        ignoreDiacritics: t.ignoreDiacritics ?? A.ignoreDiacritics,
        ignoreLocation: t.ignoreLocation ?? A.ignoreLocation
      });
      return {
        type: "fuzzy",
        search(s) {
          return n.searchIn(s);
        }
      };
    }
  }
], Ce = ne.length, Lt = "\0", Tt = "|";
function Ot(e) {
  const t = [], n = e.length;
  let s = 0;
  for (; s < n; ) {
    for (; s < n && e[s] === " "; ) s++;
    if (s >= n) break;
    let r = s;
    for (; r < n && e[r] !== " " && e[r] !== '"'; ) r++;
    if (r < n && e[r] === '"') {
      for (r++; r < n; ) {
        if (e[r] === '"') {
          const i = r + 1;
          if (i >= n || e[i] === " ") {
            r++;
            break;
          }
          if (e[i] === "$" && (i + 1 >= n || e[i + 1] === " ")) {
            r += 2;
            break;
          }
        }
        r++;
      }
      t.push(e.substring(s, r)), s = r;
    } else {
      for (; r < n && e[r] !== " "; ) r++;
      t.push(e.substring(s, r)), s = r;
    }
  }
  return t;
}
function Me(e, t) {
  const n = e.match(t);
  return n ? n[1] : null;
}
function zt(e, t = {}) {
  return e.replace(/\\\|/g, Lt).split(Tt).map((n) => {
    const s = Ot(n.replace(/\u0000/g, "|").trim()).filter((i) => i && !!i.trim()), r = [];
    for (let i = 0, o = s.length; i < o; i += 1) {
      const c = s[i];
      let a = !1, u = -1;
      for (; !a && ++u < Ce; ) {
        const l = ne[u], d = Me(c, l.multiRegex);
        d && (r.push(l.create(d, t)), a = !0);
      }
      if (!a)
        for (u = -1; ++u < Ce; ) {
          const l = ne[u], d = Me(c, l.singleRegex);
          if (d) {
            r.push(l.create(d, t));
            break;
          }
        }
    }
    return r;
  });
}
var $t = class {
  constructor(e, { isCaseSensitive: t = A.isCaseSensitive, ignoreDiacritics: n = A.ignoreDiacritics, includeMatches: s = A.includeMatches, minMatchCharLength: r = A.minMatchCharLength, ignoreLocation: i = A.ignoreLocation, findAllMatches: o = A.findAllMatches, location: c = A.location, threshold: a = A.threshold, distance: u = A.distance } = {}) {
    this.query = null, this.options = {
      isCaseSensitive: t,
      ignoreDiacritics: n,
      includeMatches: s,
      minMatchCharLength: r,
      findAllMatches: o,
      ignoreLocation: i,
      location: c,
      threshold: a,
      distance: u
    }, e = t ? e : e.toLowerCase(), e = n ? z(e) : e, this.pattern = e, this.query = zt(this.pattern, this.options);
  }
  static condition(e, t) {
    return t.useExtendedSearch;
  }
  searchIn(e) {
    const t = this.query;
    if (!t) return {
      isMatch: !1,
      score: 1
    };
    const { includeMatches: n, isCaseSensitive: s, ignoreDiacritics: r } = this.options;
    e = s ? e : e.toLowerCase(), e = r ? z(e) : e;
    let i = 0;
    const o = [];
    let c = 0, a = !1;
    for (let u = 0, l = t.length; u < l; u += 1) {
      const d = t[u];
      o.length = 0, i = 0, a = !1;
      for (let g = 0, p = d.length; g < p; g += 1) {
        const f = d[g], { isMatch: h, indices: m, score: w } = f.search(e);
        if (h)
          i += 1, c += w, Pt(f.type) && (a = !0), n && (xt.has(f.type) ? o.push(...m) : o.push(m));
        else {
          c = 0, i = 0, o.length = 0, a = !1;
          break;
        }
      }
      if (i) {
        const g = {
          isMatch: !0,
          score: c / i
        };
        return a && (g.hasInverse = !0), n && (g.indices = fe(o)), g;
      }
    }
    return {
      isMatch: !1,
      score: 1
    };
  }
};
const se = [];
function ge(...e) {
  se.push(...e);
}
function G(e, t) {
  for (let n = 0, s = se.length; n < s; n += 1) {
    const r = se[n];
    if (r.condition(e, t)) return new r(e, t);
  }
  return new de(e, t);
}
const V = {
  AND: "$and",
  OR: "$or"
}, re = {
  PATH: "$path",
  PATTERN: "$val"
}, ie = (e) => !!(e[V.AND] || e[V.OR]), Ht = (e) => !!e[re.PATH], jt = (e) => !B(e) && Re(e) && !ie(e), ye = (e) => ({ [V.AND]: Object.keys(e).map((t) => ({ [t]: e[t] })) });
function Oe(e, t, { auto: n = !0 } = {}) {
  const s = (r) => {
    if (_(r)) {
      const a = {
        keyId: null,
        pattern: r
      };
      return n && (a.searcher = G(r, t)), a;
    }
    const i = Object.keys(r), o = Ht(r);
    if (!o && i.length > 1 && !ie(r)) return s(ye(r));
    if (jt(r)) {
      const a = o ? r[re.PATH] : i[0], u = o ? r[re.PATTERN] : r[a];
      if (!_(u)) throw new Error(pt(a));
      const l = {
        keyId: K(a),
        pattern: u
      };
      return n && (l.searcher = G(u, t)), l;
    }
    const c = {
      children: [],
      operator: i[0]
    };
    return i.forEach((a) => {
      const u = r[a];
      B(u) && u.forEach((l) => {
        c.children.push(s(l));
      });
    }), c;
  };
  return ie(e) || (e = ye(e)), s(e);
}
function oe(e, { ignoreFieldNorm: t = A.ignoreFieldNorm }) {
  let n = 1;
  return e.forEach(({ key: s, norm: r, score: i }) => {
    const o = s ? s.weight : null;
    n *= Math.pow(i === 0 && o ? Number.EPSILON : i, (o || 1) * (t ? 1 : r));
  }), n;
}
function Ut(e, { ignoreFieldNorm: t = A.ignoreFieldNorm }) {
  e.forEach((n) => {
    n.score = oe(n.matches, { ignoreFieldNorm: t });
  });
}
var Wt = class {
  constructor(e, t) {
    this.limit = e, this.heap = [], this.comparator = t;
  }
  get size() {
    return this.heap.length;
  }
  insert(e) {
    this.size < this.limit ? (this.heap.push(e), this._bubbleUp(this.size - 1)) : this.comparator(e, this.heap[0]) < 0 && (this.heap[0] = e, this._sinkDown(0));
  }
  extractSorted() {
    return this.heap.sort(this.comparator);
  }
  _bubbleUp(e) {
    const t = this.heap;
    for (; e > 0; ) {
      const n = e - 1 >> 1;
      if (this.comparator(t[e], t[n]) <= 0) break;
      const s = t[e];
      t[e] = t[n], t[n] = s, e = n;
    }
  }
  _sinkDown(e) {
    const t = this.heap, n = t.length;
    let s = e;
    do {
      e = s;
      const r = 2 * e + 1, i = 2 * e + 2;
      if (r < n && this.comparator(t[r], t[s]) > 0 && (s = r), i < n && this.comparator(t[i], t[s]) > 0 && (s = i), s !== e) {
        const o = t[e];
        t[e] = t[s], t[s] = o;
      }
    } while (s !== e);
  }
};
function Kt(e) {
  const t = [];
  return e.matches.forEach((n) => {
    if (!k(n.indices) || !n.indices.length) return;
    const s = {
      indices: n.indices,
      value: n.value
    };
    n.key && (s.key = n.key.id), n.idx > -1 && (s.refIndex = n.idx), t.push(s);
  }), t;
}
function Gt(e, t, { includeMatches: n = A.includeMatches, includeScore: s = A.includeScore } = {}) {
  return e.map((r) => {
    const { idx: i } = r, o = {
      item: t[i],
      refIndex: i
    };
    return n && (o.matches = Kt(r)), s && (o.score = r.score), o;
  });
}
const Vt = /[\p{L}\p{M}\p{N}_]+/gu, Ee = /* @__PURE__ */ new WeakSet();
function Yt(e) {
  Ee.has(e) || (Ee.add(e), console.warn(`[Fuse] tokenize regex ${e} lacks the global flag; only the first match per text will be returned. Add the 'g' flag.`));
}
function Xt(e) {
  if (typeof e == "function") {
    let t = !1;
    return (n) => {
      const s = e(n);
      if (!t && (t = !0, !Array.isArray(s) || s.some((r) => typeof r != "string")))
        throw new Error(`[Fuse] tokenize function must return string[]; received ${Array.isArray(s) ? "array containing non-strings" : typeof s}.`);
      return s;
    };
  }
  return e instanceof RegExp ? (e.global || Yt(e), (t) => t.match(e) || []) : (t) => t.match(Vt) || [];
}
function ce({ isCaseSensitive: e = !1, ignoreDiacritics: t = !1, tokenize: n } = {}) {
  const s = Xt(n);
  return { tokenize(r) {
    return e || (r = r.toLowerCase()), t && (r = z(r)), s(r);
  } };
}
var Jt = class {
  static condition(e, t) {
    return t.useTokenSearch;
  }
  constructor(e, t) {
    this.options = t, this.analyzer = ce({
      isCaseSensitive: t.isCaseSensitive,
      ignoreDiacritics: t.ignoreDiacritics,
      tokenize: t.tokenize
    });
    const n = this.analyzer.tokenize(e), { df: s, fieldCount: r } = t._invertedIndex;
    this.termSearchers = [], this.idfWeights = [];
    for (const i of n) {
      this.termSearchers.push(new de(i, {
        location: t.location,
        threshold: t.threshold,
        distance: t.distance,
        includeMatches: t.includeMatches,
        findAllMatches: t.findAllMatches,
        minMatchCharLength: t.minMatchCharLength,
        isCaseSensitive: t.isCaseSensitive,
        ignoreDiacritics: t.ignoreDiacritics,
        ignoreLocation: !0
      }));
      const o = s.get(i) || 0, c = Math.log(1 + (r - o + 0.5) / (o + 0.5));
      this.idfWeights.push(c);
    }
    this.combineAll = t.tokenMatch === "all", this.numTerms = this.termSearchers.length, this.useMask = this.numTerms <= 31;
  }
  searchIn(e) {
    if (!this.termSearchers.length) return {
      isMatch: !1,
      score: 1
    };
    const t = [];
    let n = 0, s = 0, r = 0, i = 0;
    const o = this.combineAll && !this.useMask ? /* @__PURE__ */ new Set() : null;
    for (let u = 0; u < this.termSearchers.length; u++) {
      const l = this.termSearchers[u].searchIn(e), d = this.idfWeights[u];
      s += d, l.isMatch && (r++, n += d * (1 - l.score), l.indices && t.push(...l.indices), this.combineAll && (this.useMask ? i |= 1 << u : o.add(u)));
    }
    if (r === 0) return {
      isMatch: !1,
      score: 1
    };
    const c = s > 0 ? 1 - n / s : 0, a = {
      isMatch: !0,
      score: Math.max(1e-3, c)
    };
    return this.options.includeMatches && t.length && (a.indices = fe(t)), this.combineAll && (this.useMask ? a.matchedMask = i : a.matchedTerms = o, a.termCount = this.numTerms), a;
  }
};
function Q(e, t, n, s) {
  const r = s.tokenize(t);
  if (!r.length) return;
  e.fieldCount++, e.docFieldCount.set(n, (e.docFieldCount.get(n) || 0) + 1);
  const i = new Set(r);
  let o = e.docTermFieldHits.get(n);
  o || (o = /* @__PURE__ */ new Map(), e.docTermFieldHits.set(n, o));
  for (const c of i)
    o.set(c, (o.get(c) || 0) + 1), e.df.set(c, (e.df.get(c) || 0) + 1);
}
function ze(e, t, n, s) {
  const { i: r, v: i, $: o } = t;
  if (i !== void 0) {
    Q(e, i, r, s);
    return;
  }
  if (o)
    for (let c = 0; c < n; c++) {
      const a = o[c];
      if (a)
        if (Array.isArray(a)) for (const u of a) Q(e, u.v, r, s);
        else Q(e, a.v, r, s);
    }
}
function Qt(e, t, n) {
  const s = {
    fieldCount: 0,
    df: /* @__PURE__ */ new Map(),
    docFieldCount: /* @__PURE__ */ new Map(),
    docTermFieldHits: /* @__PURE__ */ new Map()
  };
  for (const r of e) ze(s, r, t, n);
  return s;
}
function Zt(e, t, n, s) {
  ze(e, t, n, s);
}
function qt(e, t) {
  const n = e.docFieldCount.get(t);
  if (n === void 0) return;
  e.fieldCount -= n, e.docFieldCount.delete(t);
  const s = e.docTermFieldHits.get(t);
  if (s) {
    for (const [r, i] of s) {
      const o = (e.df.get(r) || 0) - i;
      o <= 0 ? e.df.delete(r) : e.df.set(r, o);
    }
    e.docTermFieldHits.delete(t);
  }
}
function ve(e, t) {
  if (t.length === 0) return;
  const n = Array.from(new Set(t)).sort((c, a) => c - a);
  for (const c of n) qt(e, c);
  const s = (c) => {
    let a = 0, u = n.length;
    for (; a < u; ) {
      const l = a + u >>> 1;
      n[l] < c ? a = l + 1 : u = l;
    }
    return c - a;
  }, r = n[0], i = /* @__PURE__ */ new Map();
  for (const [c, a] of e.docFieldCount) i.set(c > r ? s(c) : c, a);
  e.docFieldCount = i;
  const o = /* @__PURE__ */ new Map();
  for (const [c, a] of e.docTermFieldHits) o.set(c > r ? s(c) : c, a);
  e.docTermFieldHits = o;
}
var N = class {
  constructor(e, t, n) {
    this.options = {
      ...A,
      ...t
    }, this.options.useExtendedSearch, this.options.useTokenSearch, this._keyStore = new yt(this.options.keys), this._docs = e, this._myIndex = null, this._invertedIndex = null, this.setCollection(e, n), this._lastQuery = null, this._lastSearcher = null;
  }
  _getSearcher(e) {
    if (this._lastQuery === e) return this._lastSearcher;
    const t = G(e, this._invertedIndex ? {
      ...this.options,
      _invertedIndex: this._invertedIndex
    } : this.options);
    return this._lastQuery = e, this._lastSearcher = t, t;
  }
  setCollection(e, t) {
    if (this._docs = e, t && !(t instanceof he)) throw new Error(mt);
    if (this._myIndex = t || Le(this.options.keys, this._docs, {
      getFn: this.options.getFn,
      fieldNormWeight: this.options.fieldNormWeight
    }), this.options.useTokenSearch) {
      const n = ce({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      this._invertedIndex = Qt(this._myIndex.records, this._myIndex.keys.length, n);
    }
    this._invalidateSearcherCache();
  }
  add(e) {
    if (!k(e)) return;
    this._docs.push(e);
    const t = this._myIndex.add(e, this._docs.length - 1);
    if (this._invertedIndex && t) {
      const n = ce({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      Zt(this._invertedIndex, t, this._myIndex.keys.length, n);
    }
    this._invalidateSearcherCache();
  }
  remove(e = () => !1) {
    const t = [], n = [];
    for (let s = 0, r = this._docs.length; s < r; s += 1) e(this._docs[s], s) && (t.push(this._docs[s]), n.push(s));
    if (n.length) {
      this._invertedIndex && ve(this._invertedIndex, n);
      const s = new Set(n);
      this._docs = this._docs.filter((r, i) => !s.has(i)), this._myIndex.removeAll(n), this._invalidateSearcherCache();
    }
    return t;
  }
  removeAt(e) {
    if (!Number.isInteger(e) || e < 0 || e >= this._docs.length) throw new Error(te);
    this._invertedIndex && ve(this._invertedIndex, [e]);
    const t = this._docs.splice(e, 1)[0];
    return this._myIndex.removeAt(e), this._invalidateSearcherCache(), t;
  }
  _invalidateSearcherCache() {
    this._lastQuery = null, this._lastSearcher = null;
  }
  getIndex() {
    return this._myIndex;
  }
  _normalizedKeys() {
    return this._myIndex.keys.map((e) => this._keyStore.get(e.id) || e);
  }
  search(e, t) {
    const { limit: n = -1 } = t || {}, { includeMatches: s, includeScore: r, shouldSort: i, sortFn: o, ignoreFieldNorm: c } = this.options;
    if (_(e) && !e.trim()) {
      let g = this._docs.map((p, f) => ({
        item: p,
        refIndex: f
      }));
      return W(n) && n > -1 && (g = g.slice(0, n)), g;
    }
    const a = i && W(n) && n > 0 && _(e), u = o, l = (g, p) => u(g, p) || g.idx - p.idx;
    let d;
    if (a) {
      const g = new Wt(n, l);
      _(this._docs[0]) ? this._searchStringList(e, {
        heap: g,
        ignoreFieldNorm: c
      }) : this._searchObjectList(e, {
        heap: g,
        ignoreFieldNorm: c
      }), d = g.extractSorted();
    } else
      d = _(e) ? _(this._docs[0]) ? this._searchStringList(e) : this._searchObjectList(e) : this._searchLogical(e), Ut(d, { ignoreFieldNorm: c }), i && d.sort(_(e) ? l : u), W(n) && n > -1 && (d = d.slice(0, n));
    return Gt(d, this._docs, {
      includeMatches: s,
      includeScore: r
    });
  }
  _searchStringList(e, { heap: t, ignoreFieldNorm: n } = {}) {
    const s = this._getSearcher(e), r = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: i } = this._myIndex, o = t ? null : [];
    return i.forEach(({ v: c, i: a, n: u }) => {
      if (!k(c)) return;
      const l = s.searchIn(c);
      if (l.isMatch) {
        const d = {
          score: l.score,
          value: c,
          norm: u,
          indices: l.indices
        };
        r && (d.matchedMask = l.matchedMask, d.matchedTerms = l.matchedTerms, d.termCount = l.termCount);
        const g = [d];
        if (!r || this._coversAllTokens(g)) {
          const p = {
            item: c,
            idx: a,
            matches: g
          };
          t ? (p.score = oe(p.matches, { ignoreFieldNorm: n }), t.insert(p)) : o.push(p);
        }
      }
    }), o;
  }
  _searchLogical(e) {
    const t = Oe(e, this.options), n = this._normalizedKeys(), s = (c, a, u) => {
      if (!("children" in c)) {
        const { keyId: p, searcher: f } = c;
        let h;
        return p === null ? (h = [], n.forEach((m, w) => {
          h.push(...this._findMatches({
            key: m,
            value: a[w],
            searcher: f
          }));
        })) : h = this._findMatches({
          key: this._keyStore.get(p),
          value: this._myIndex.getValueForItemAtKeyId(a, p),
          searcher: f
        }), h && h.length ? [{
          idx: u,
          item: a,
          matches: h
        }] : [];
      }
      const { children: l, operator: d } = c, g = [];
      for (let p = 0, f = l.length; p < f; p += 1) {
        const h = l[p], m = s(h, a, u);
        if (m.length) g.push(...m);
        else if (d === V.AND) return [];
      }
      return g;
    }, r = this._myIndex.records, i = /* @__PURE__ */ new Map(), o = [];
    return r.forEach(({ $: c, i: a }) => {
      if (k(c)) {
        const u = s(t, c, a);
        u.length && (i.has(a) || (i.set(a, {
          idx: a,
          item: c,
          matches: []
        }), o.push(i.get(a))), u.forEach(({ matches: l }) => {
          i.get(a).matches.push(...l);
        }));
      }
    }), o;
  }
  _searchObjectList(e, { heap: t, ignoreFieldNorm: n } = {}) {
    const s = this._getSearcher(e), r = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: i } = this._myIndex, o = this._normalizedKeys(), c = t ? null : [];
    return i.forEach(({ $: a, i: u }) => {
      if (!k(a)) return;
      const l = [];
      let d = !1, g = !1;
      if (o.forEach((p, f) => {
        const h = this._findMatches({
          key: p,
          value: a[f],
          searcher: s
        });
        h.length ? (l.push(...h), h[0].hasInverse && (g = !0)) : d = !0;
      }), !(g && d) && l.length && (!r || this._coversAllTokens(l))) {
        const p = {
          idx: u,
          item: a,
          matches: l
        };
        t ? (p.score = oe(p.matches, { ignoreFieldNorm: n }), t.insert(p)) : c.push(p);
      }
    }), c;
  }
  _findMatches({ key: e, value: t, searcher: n }) {
    if (!k(t)) return [];
    const s = [];
    if (B(t)) t.forEach(({ v: r, i, n: o }) => {
      if (!k(r)) return;
      const c = n.searchIn(r);
      if (c.isMatch) {
        const a = {
          score: c.score,
          key: e,
          value: r,
          idx: i,
          norm: o,
          indices: c.indices,
          hasInverse: c.hasInverse
        };
        c.termCount !== void 0 && (a.matchedMask = c.matchedMask, a.matchedTerms = c.matchedTerms, a.termCount = c.termCount), s.push(a);
      }
    });
    else {
      const { v: r, n: i } = t, o = n.searchIn(r);
      if (o.isMatch) {
        const c = {
          score: o.score,
          key: e,
          value: r,
          norm: i,
          indices: o.indices,
          hasInverse: o.hasInverse
        };
        o.termCount !== void 0 && (c.matchedMask = o.matchedMask, c.matchedTerms = o.matchedTerms, c.termCount = o.termCount), s.push(c);
      }
    }
    return s;
  }
  _coversAllTokens(e) {
    const t = e.length ? e[0].termCount : void 0;
    if (t === void 0) return !0;
    if (t <= 31) {
      let s = 0;
      for (let r = 0; r < e.length; r++) s |= e[r].matchedMask || 0;
      return s === 2 ** t - 1;
    }
    const n = /* @__PURE__ */ new Set();
    for (let s = 0; s < e.length; s++) {
      const r = e[s].matchedTerms;
      if (r) for (const i of r) n.add(i);
    }
    return n.size === t;
  }
};
N.version = "7.5.0";
N.createIndex = Le;
N.parseIndex = Dt;
N.config = A;
N.match = function(e, t, n) {
  if (n && n.useTokenSearch) throw new Error(Mt);
  return G(e, {
    ...A,
    ...n
  }).searchIn(t);
};
N.parseQuery = Oe;
ge($t);
ge(Jt);
N.use = function(...e) {
  e.forEach((t) => ge(t));
};
var en = N;
function tn(e) {
  const t = e.split(/\n/), n = [];
  let s = 0;
  function r(f) {
    return /^diff --git /.test(f);
  }
  function i(f) {
    return r(f) || /^Index:\s/.test(f) || /^diff(?: -r \w+)+\s/.test(f);
  }
  function o(f) {
    return /^(---|\+\+\+)\s/.test(f);
  }
  function c(f) {
    return /^@@\s/.test(f);
  }
  function a() {
    var f;
    const h = {};
    h.hunks = [], n.push(h);
    let m = !1;
    for (; s < t.length; ) {
      const w = t[s];
      if (o(w) || c(w))
        break;
      if (r(w)) {
        if (m)
          return;
        m = !0, h.isGit = !0;
        const C = u(w);
        for (C && (h.oldFileName = C.oldFileName, h.newFileName = C.newFileName), s++; s < t.length; ) {
          const M = t[s];
          if (o(M) || c(M) || i(M))
            break;
          const v = /^rename from (.*)/.exec(M);
          v && (h.oldFileName = "a/" + l(v[1]), h.isRename = !0);
          const F = /^rename to (.*)/.exec(M);
          F && (h.newFileName = "b/" + l(F[1]), h.isRename = !0);
          const R = /^copy from (.*)/.exec(M);
          R && (h.oldFileName = "a/" + l(R[1]), h.isCopy = !0);
          const $ = /^copy to (.*)/.exec(M);
          $ && (h.newFileName = "b/" + l($[1]), h.isCopy = !0);
          const P = /^new file mode (\d+)/.exec(M);
          P && (h.isCreate = !0, h.newMode = P[1]);
          const y = /^deleted file mode (\d+)/.exec(M);
          y && (h.isDelete = !0, h.oldMode = y[1]);
          const E = /^old mode (\d+)/.exec(M);
          E && (h.oldMode = E[1]);
          const b = /^new mode (\d+)/.exec(M);
          b && (h.newMode = b[1]), /^Binary files /.test(M) && (h.isBinary = !0), s++;
        }
        continue;
      } else if (i(w)) {
        if (m)
          return;
        m = !0;
        const C = /^(?:Index:|diff(?: -r \w+)+)\s+/.exec(w);
        C && (h.index = w.substring(C[0].length).trim());
      }
      s++;
    }
    if (g(h), g(h), h.oldFileName === void 0 != (h.newFileName === void 0))
      throw new Error("Missing " + (h.oldFileName !== void 0 ? '"+++ ..."' : '"--- ..."') + " file header for " + ((f = h.oldFileName) !== null && f !== void 0 ? f : h.newFileName));
    for (; s < t.length; ) {
      const w = t[s];
      if (i(w) || o(w) || /^===================================================================/.test(w))
        break;
      c(w) ? h.hunks.push(p()) : s++;
    }
  }
  function u(f) {
    const h = f.substring(11);
    if (h.startsWith('"')) {
      const w = d(h);
      if (w === null)
        return null;
      const C = h.substring(w.rawLength + 1);
      let M;
      if (C.startsWith('"')) {
        const v = d(C);
        if (v === null)
          return null;
        M = v.fileName;
      } else
        M = C;
      return {
        oldFileName: w.fileName,
        newFileName: M
      };
    }
    const m = h.indexOf('"');
    if (m > 0) {
      const w = h.substring(0, m - 1), C = d(h.substring(m));
      return C === null ? null : {
        oldFileName: w,
        newFileName: C.fileName
      };
    }
    if (h.startsWith("a/")) {
      const w = [];
      let C = 0;
      for (; C = h.indexOf(" b/", C + 1), C !== -1; )
        w.push(C);
      if (w.length > 0) {
        const M = w[Math.floor(w.length / 2)];
        return {
          oldFileName: h.substring(0, M),
          newFileName: h.substring(M + 1)
        };
      }
    }
    return null;
  }
  function l(f) {
    if (f.startsWith('"')) {
      const h = d(f);
      if (h)
        return h.fileName;
    }
    return f;
  }
  function d(f) {
    if (!f.startsWith('"'))
      return null;
    let h = "", m = 1;
    for (; m < f.length; ) {
      if (f[m] === '"')
        return { fileName: h, rawLength: m + 1 };
      if (f[m] === "\\" && m + 1 < f.length)
        switch (m++, f[m]) {
          case "a":
            h += "\x07";
            break;
          case "b":
            h += "\b";
            break;
          case "f":
            h += "\f";
            break;
          case "n":
            h += `
`;
            break;
          case "r":
            h += "\r";
            break;
          case "t":
            h += "	";
            break;
          case "v":
            h += "\v";
            break;
          case "\\":
            h += "\\";
            break;
          case '"':
            h += '"';
            break;
          case "0":
          case "1":
          case "2":
          case "3":
          case "4":
          case "5":
          case "6":
          case "7": {
            if (m + 2 >= f.length || f[m + 1] < "0" || f[m + 1] > "7" || f[m + 2] < "0" || f[m + 2] > "7")
              return null;
            const w = [parseInt(f.substring(m, m + 3), 8)];
            for (m += 3; f[m] === "\\" && f[m + 1] >= "0" && f[m + 1] <= "7"; ) {
              if (m + 3 >= f.length || f[m + 2] < "0" || f[m + 2] > "7" || f[m + 3] < "0" || f[m + 3] > "7")
                return null;
              w.push(parseInt(f.substring(m + 1, m + 4), 8)), m += 4;
            }
            h += new TextDecoder("utf-8").decode(new Uint8Array(w));
            continue;
          }
          default:
            return null;
        }
      else
        h += f[m];
      m++;
    }
    return null;
  }
  function g(f) {
    const h = /^(---|\+\+\+)\s+/.exec(t[s]);
    if (h) {
      const m = h[1], w = t[s].substring(3).trim().split("	", 2), C = (w[1] || "").trim();
      let M = w[0];
      M.startsWith('"') ? M = l(M) : M = M.replace(/\\\\/g, "\\"), m === "---" ? (f.oldFileName = M, f.oldHeader = C) : (f.newFileName = M, f.newHeader = C), s++;
    }
  }
  function p() {
    var f;
    const h = s, m = t[s++], w = m.split(/@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/), C = {
      oldStart: +w[1],
      oldLines: typeof w[2] > "u" ? 1 : +w[2],
      newStart: +w[3],
      newLines: typeof w[4] > "u" ? 1 : +w[4],
      lines: []
    };
    C.oldLines === 0 && (C.oldStart += 1), C.newLines === 0 && (C.newStart += 1);
    let M = 0, v = 0;
    for (; s < t.length && (v < C.oldLines || M < C.newLines || !((f = t[s]) === null || f === void 0) && f.startsWith("\\")); s++) {
      const F = t[s].length == 0 && s != t.length - 1 ? " " : t[s][0];
      if (F === "+" || F === "-" || F === " " || F === "\\")
        C.lines.push(t[s]), F === "+" ? M++ : F === "-" ? v++ : F === " " && (M++, v++);
      else
        throw new Error(`Hunk at line ${h + 1} contained invalid line ${t[s]}`);
    }
    if (!M && C.newLines === 1 && (C.newLines = 0), !v && C.oldLines === 1 && (C.oldLines = 0), M !== C.newLines)
      throw new Error("Added line count did not match for hunk at line " + (h + 1));
    if (v !== C.oldLines)
      throw new Error("Removed line count did not match for hunk at line " + (h + 1));
    if (s < t.length && t[s] && /^[+ -]/.test(t[s]) && !o(t[s]))
      throw new Error("Hunk at line " + (h + 1) + " has more lines than expected (expected " + C.oldLines + " old lines and " + C.newLines + " new lines)");
    return C;
  }
  for (; s < t.length; )
    a();
  return n;
}
var nn = Object.create, $e = Object.defineProperty, sn = Object.getOwnPropertyDescriptor, He = Object.getOwnPropertyNames, rn = Object.getPrototypeOf, on = Object.prototype.hasOwnProperty, cn = (e, t) => function() {
  return t || (0, e[He(e)[0]])((t = { exports: {} }).exports, t), t.exports;
}, an = (e, t, n, s) => {
  if (t && typeof t == "object" || typeof t == "function")
    for (let r of He(t))
      !on.call(e, r) && r !== n && $e(e, r, { get: () => t[r], enumerable: !(s = sn(t, r)) || s.enumerable });
  return e;
}, un = (e, t, n) => (n = e != null ? nn(rn(e)) : {}, an(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  $e(n, "default", { value: e, enumerable: !0 }),
  e
)), ln = cn({
  "node_modules/toggle-selection/index.js"(e, t) {
    t.exports = function() {
      var n = document.getSelection();
      if (!n.rangeCount)
        return function() {
        };
      for (var s = document.activeElement, r = [], i = 0; i < n.rangeCount; i++)
        r.push(n.getRangeAt(i));
      switch (s.tagName.toUpperCase()) {
        case "INPUT":
        case "TEXTAREA":
          s.blur();
          break;
        default:
          s = null;
          break;
      }
      return n.removeAllRanges(), function() {
        n.type === "Caret" && n.removeAllRanges(), n.rangeCount || r.forEach(function(o) {
          n.addRange(o);
        }), s && s.focus();
      };
    };
  }
}), hn = un(ln()), fn = hn.default, dn = "Copy to clipboard: #{key}, Enter";
function gn(e) {
  var t = navigator.userAgentData ? /mac/i.test(navigator.userAgentData.platform) : /mac os x/i.test(navigator.userAgent), n = (t ? "⌘" : "Ctrl") + "+C";
  return e.replace(/#{\s*key\s*}/g, n);
}
function mn(e, t) {
  var n = {};
  return n["text/plain"] = new Blob([e], { type: "text/plain" }), t && t !== "text/plain" && (n[t] = new Blob([e], { type: t })), new ClipboardItem(n);
}
async function pn(e, t) {
  if (!t.format && !t.onCopy)
    return await navigator.clipboard.writeText(e), !0;
  var n = mn(e, t.format);
  return t.onCopy && (n = t.onCopy(n) || n), await navigator.clipboard.write([n]), !0;
}
function An(e, t) {
  var n = document.createElement("span");
  return n.textContent = e, n.ariaHidden = "true", n.style.all = "unset", n.style.position = "fixed", n.style.top = "0", n.style.clip = "rect(0, 0, 0, 0)", n.style.whiteSpace = "pre", n.style.webkitUserSelect = "text", n.style.MozUserSelect = "text", n.style.msUserSelect = "text", n.style.userSelect = "text", n.addEventListener("copy", function(s) {
    s.stopPropagation(), t.format && (s.preventDefault(), s.clipboardData && s.clipboardData.setData(t.format, e)), t.onCopy && s.clipboardData && t.onCopy(s.clipboardData);
  }), n;
}
function wn() {
  let e = document.activeElement;
  for (; e; ) {
    if (e.tagName === "DIALOG" && e.open)
      return e;
    e = e.parentElement;
  }
  return null;
}
function Cn(e, t) {
  var n = fn(), s = document.createRange(), r = document.getSelection(), i = An(e, t), o = wn() || document.fullscreenElement || document.body, c = !1;
  try {
    o.appendChild(i), s.selectNodeContents(i), r.removeAllRanges(), r.addRange(s);
    var a = document.execCommand("copy");
    if (!a)
      throw new Error("copy command was unsuccessful");
    c = !0;
  } finally {
    typeof r.removeRange == "function" ? r.removeRange(s) : r.removeAllRanges(), o.removeChild(i), n();
  }
  return c;
}
async function Mn(e, t = {}) {
  var n = t.debug || !1;
  if (window.isSecureContext && navigator.clipboard)
    try {
      return await pn(e, t);
    } catch (r) {
      n && console.error("unable to copy using navigator.clipboard: ", r), n && console.warn("falling back to execCommand");
    }
  else
    n && !window.isSecureContext && console.warn("copy-to-clipboard: navigator.clipboard requires a secure context (HTTPS/localhost). Falling back to execCommand.");
  try {
    return Cn(e, t);
  } catch (r) {
    if (n && console.error("unable to copy using execCommand: ", r), n && console.error("falling back to prompt"), t.fallbackToPrompt) {
      var s = gn("message" in t ? t.message : dn);
      window.prompt(s, e);
    }
  }
  return !1;
}
var yn = Mn;
function vn(e) {
  const t = ht(e, { border: 2 });
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(t);
}
function _n(e, t, n, s) {
  if (!t) return e.slice(0, n);
  const r = t.toLowerCase(), i = e.map((c) => {
    var a, u;
    return {
      name: c,
      full: ((a = s == null ? void 0 : s[c]) == null ? void 0 : a.full) || "",
      initials: ((u = s == null ? void 0 : s[c]) == null ? void 0 : u.initials) || ""
    };
  });
  return new en(i, {
    includeScore: !0,
    threshold: 0.45,
    ignoreLocation: !0,
    keys: [
      { name: "name", weight: 2 },
      { name: "full", weight: 1 },
      { name: "initials", weight: 1 }
    ]
  }).search(r, { limit: n }).map((c) => c.item.name);
}
function bn(e) {
  return !e || !e.trim() ? [] : tn(e).map((t) => {
    let n = 0, s = 0;
    const r = t.hunks.map((i) => ({
      header: "@@ -" + i.oldStart + "," + i.oldLines + " +" + i.newStart + "," + i.newLines + " @@",
      lines: i.lines.map((o) => o.startsWith("+") ? (n += 1, { kind: "add", text: o.slice(1) }) : o.startsWith("-") ? (s += 1, { kind: "del", text: o.slice(1) }) : {
        kind: "ctx",
        text: o.startsWith(" ") ? o.slice(1) : o
      })
    }));
    return {
      oldName: t.oldFileName || "",
      newName: t.newFileName || "",
      hunks: r,
      added: n,
      removed: s
    };
  });
}
function Fn(e) {
  return yn(e);
}
export {
  Fn as copyText,
  _n as fuzzyRank,
  vn as pairingQrDataUri,
  bn as parseDiff
};
