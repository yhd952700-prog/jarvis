var je = Object.defineProperty;
var Ue = (e, t, s) => t in e ? je(e, t, { enumerable: !0, configurable: !0, writable: !0, value: s }) : e[t] = s;
var z = (e, t, s) => Ue(e, typeof t != "symbol" ? t + "" : t, s);
var I = /* @__PURE__ */ ((e) => (e[e.Border = -1] = "Border", e[e.Data = 0] = "Data", e[e.Function = 1] = "Function", e[e.Position = 2] = "Position", e[e.Timing = 3] = "Timing", e[e.Alignment = 4] = "Alignment", e))(I || {});
const Ke = [0, 1], ye = [1, 0], Fe = [2, 3], ve = [3, 2], He = {
  L: Ke,
  M: ye,
  Q: Fe,
  H: ve
}, We = /^\d*$/, Ye = /^[A-Z0-9 $%*+./:-]*$/, G = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:", oe = 1, ce = 40, ge = 3, Ve = 3, O = 40, Ge = 10, Se = [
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
], ke = [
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
class Xe {
  /* -- Constructor (low level) and fields -- */
  // Creates a new QR Code with the given version number,
  // error correction level, data codeword bytes, and mask number.
  // This is a low-level API that most users should not use directly.
  // A mid-level API is the encodeSegments() function.
  constructor(t, s, n, i) {
    /* -- Fields -- */
    // The width and height of this QR Code, measured in modules, between
    // 21 and 177 (inclusive). This is equal to version * 4 + 17.
    z(this, "size");
    // The index of the mask pattern used in this QR Code, which is between 0 and 7 (inclusive).
    // Even if a QR Code is created with automatic masking requested (mask = -1),
    // the resulting object still has a mask value between 0 and 7.
    z(this, "mask");
    // The modules of this QR Code (false = light, true = dark).
    // Immutable after constructor finishes. Accessed through getModule().
    z(this, "modules", []);
    z(this, "types", []);
    if (this.version = t, this.ecc = s, t < oe || t > ce)
      throw new RangeError("Version value out of range");
    if (i < -1 || i > 7)
      throw new RangeError("Mask value out of range");
    this.size = t * 4 + 17;
    const r = Array.from({ length: this.size }).fill(!1);
    for (let c = 0; c < this.size; c++)
      this.modules.push(r.slice()), this.types.push(r.map(() => 0));
    this.drawFunctionPatterns();
    const o = this.addEccAndInterleave(n);
    if (this.drawCodewords(o), i === -1) {
      let c = 1e9;
      for (let u = 0; u < 8; u++) {
        this.applyMask(u), this.drawFormatBits(u);
        const h = this.getPenaltyScore();
        h < c && (i = u, c = h), this.applyMask(u);
      }
    }
    this.mask = i, this.applyMask(i), this.drawFormatBits(i);
  }
  /* -- Accessor methods -- */
  // Returns the color of the module (pixel) at the given coordinates, which is false
  // for light or true for dark. The top left corner has the coordinates (x=0, y=0).
  // If the given coordinates are out of bounds, then false (light) is returned.
  getModule(t, s) {
    return t >= 0 && t < this.size && s >= 0 && s < this.size && this.modules[s][t];
  }
  /* -- Private helper methods for constructor: Drawing function modules -- */
  // Reads this object's version field, and draws and marks all function modules.
  drawFunctionPatterns() {
    for (let n = 0; n < this.size; n++)
      this.setFunctionModule(6, n, n % 2 === 0, I.Timing), this.setFunctionModule(n, 6, n % 2 === 0, I.Timing);
    this.drawFinderPattern(3, 3), this.drawFinderPattern(this.size - 4, 3), this.drawFinderPattern(3, this.size - 4);
    const t = this.getAlignmentPatternPositions(), s = t.length;
    for (let n = 0; n < s; n++)
      for (let i = 0; i < s; i++)
        n === 0 && i === 0 || n === 0 && i === s - 1 || n === s - 1 && i === 0 || this.drawAlignmentPattern(t[n], t[i]);
    this.drawFormatBits(0), this.drawVersion();
  }
  // Draws two copies of the format bits (with its own error correction code)
  // based on the given mask and this object's error correction level field.
  drawFormatBits(t) {
    const s = this.ecc[1] << 3 | t;
    let n = s;
    for (let r = 0; r < 10; r++)
      n = n << 1 ^ (n >>> 9) * 1335;
    const i = (s << 10 | n) ^ 21522;
    for (let r = 0; r <= 5; r++)
      this.setFunctionModule(8, r, v(i, r));
    this.setFunctionModule(8, 7, v(i, 6)), this.setFunctionModule(8, 8, v(i, 7)), this.setFunctionModule(7, 8, v(i, 8));
    for (let r = 9; r < 15; r++)
      this.setFunctionModule(14 - r, 8, v(i, r));
    for (let r = 0; r < 8; r++)
      this.setFunctionModule(this.size - 1 - r, 8, v(i, r));
    for (let r = 8; r < 15; r++)
      this.setFunctionModule(8, this.size - 15 + r, v(i, r));
    this.setFunctionModule(8, this.size - 8, !0);
  }
  // Draws two copies of the version bits (with its own error correction code),
  // based on this object's version field, iff 7 <= version <= 40.
  drawVersion() {
    if (this.version < 7)
      return;
    let t = this.version;
    for (let n = 0; n < 12; n++)
      t = t << 1 ^ (t >>> 11) * 7973;
    const s = this.version << 12 | t;
    for (let n = 0; n < 18; n++) {
      const i = v(s, n), r = this.size - 11 + n % 3, o = Math.floor(n / 3);
      this.setFunctionModule(r, o, i), this.setFunctionModule(o, r, i);
    }
  }
  // Draws a 9*9 finder pattern including the border separator,
  // with the center module at (x, y). Modules can be out of bounds.
  drawFinderPattern(t, s) {
    for (let n = -4; n <= 4; n++)
      for (let i = -4; i <= 4; i++) {
        const r = Math.max(Math.abs(i), Math.abs(n)), o = t + i, c = s + n;
        o >= 0 && o < this.size && c >= 0 && c < this.size && this.setFunctionModule(o, c, r !== 2 && r !== 4, I.Position);
      }
  }
  // Draws a 5*5 alignment pattern, with the center module
  // at (x, y). All modules must be in bounds.
  drawAlignmentPattern(t, s) {
    for (let n = -2; n <= 2; n++)
      for (let i = -2; i <= 2; i++)
        this.setFunctionModule(
          t + i,
          s + n,
          Math.max(Math.abs(i), Math.abs(n)) !== 1,
          I.Alignment
        );
  }
  // Sets the color of a module and marks it as a function module.
  // Only used by the constructor. Coordinates must be in bounds.
  setFunctionModule(t, s, n, i = I.Function) {
    this.modules[s][t] = n, this.types[s][t] = i;
  }
  /* -- Private helper methods for constructor: Codewords and masking -- */
  // Returns a new byte string representing the given data with the appropriate error correction
  // codewords appended to it, based on this object's version and error correction level.
  addEccAndInterleave(t) {
    const s = this.version, n = this.ecc;
    if (t.length !== x(s, n))
      throw new RangeError("Invalid argument");
    const i = ke[n[0]][s], r = Se[n[0]][s], o = Math.floor(J(s) / 8), c = i - o % i, u = Math.floor(o / i), h = [], a = it(r);
    for (let f = 0, d = 0; f < i; f++) {
      const m = t.slice(d, d + u - r + (f < c ? 0 : 1));
      d += m.length;
      const A = rt(m, a);
      f < c && m.push(0), h.push(m.concat(A));
    }
    const l = [];
    for (let f = 0; f < h[0].length; f++)
      h.forEach((d, m) => {
        (f !== u - r || m >= c) && l.push(d[f]);
      });
    return l;
  }
  // Draws the given sequence of 8-bit codewords (data and error correction) onto the entire
  // data area of this QR Code. Function modules need to be marked off before this is called.
  drawCodewords(t) {
    if (t.length !== Math.floor(J(this.version) / 8))
      throw new RangeError("Invalid argument");
    let s = 0;
    for (let n = this.size - 1; n >= 1; n -= 2) {
      n === 6 && (n = 5);
      for (let i = 0; i < this.size; i++)
        for (let r = 0; r < 2; r++) {
          const o = n - r, u = (n + 1 & 2) === 0 ? this.size - 1 - i : i;
          !this.types[u][o] && s < t.length * 8 && (this.modules[u][o] = v(t[s >>> 3], 7 - (s & 7)), s++);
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
    for (let s = 0; s < this.size; s++)
      for (let n = 0; n < this.size; n++) {
        let i;
        switch (t) {
          case 0:
            i = (n + s) % 2 === 0;
            break;
          case 1:
            i = s % 2 === 0;
            break;
          case 2:
            i = n % 3 === 0;
            break;
          case 3:
            i = (n + s) % 3 === 0;
            break;
          case 4:
            i = (Math.floor(n / 3) + Math.floor(s / 2)) % 2 === 0;
            break;
          case 5:
            i = n * s % 2 + n * s % 3 === 0;
            break;
          case 6:
            i = (n * s % 2 + n * s % 3) % 2 === 0;
            break;
          case 7:
            i = ((n + s) % 2 + n * s % 3) % 2 === 0;
            break;
          default:
            throw new Error("Unreachable");
        }
        !this.types[s][n] && i && (this.modules[s][n] = !this.modules[s][n]);
      }
  }
  // Calculates and returns the penalty score based on state of this QR Code's current modules.
  // This is used by the automatic mask choice algorithm to find the mask pattern that yields the lowest score.
  getPenaltyScore() {
    let t = 0;
    for (let r = 0; r < this.size; r++) {
      let o = !1, c = 0;
      const u = [0, 0, 0, 0, 0, 0, 0];
      for (let h = 0; h < this.size; h++)
        this.modules[r][h] === o ? (c++, c === 5 ? t += ge : c > 5 && t++) : (this.finderPenaltyAddHistory(c, u), o || (t += this.finderPenaltyCountPatterns(u) * O), o = this.modules[r][h], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, u) * O;
    }
    for (let r = 0; r < this.size; r++) {
      let o = !1, c = 0;
      const u = [0, 0, 0, 0, 0, 0, 0];
      for (let h = 0; h < this.size; h++)
        this.modules[h][r] === o ? (c++, c === 5 ? t += ge : c > 5 && t++) : (this.finderPenaltyAddHistory(c, u), o || (t += this.finderPenaltyCountPatterns(u) * O), o = this.modules[h][r], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, u) * O;
    }
    for (let r = 0; r < this.size - 1; r++)
      for (let o = 0; o < this.size - 1; o++) {
        const c = this.modules[r][o];
        c === this.modules[r][o + 1] && c === this.modules[r + 1][o] && c === this.modules[r + 1][o + 1] && (t += Ve);
      }
    let s = 0;
    for (const r of this.modules)
      s = r.reduce((o, c) => o + (c ? 1 : 0), s);
    const n = this.size * this.size, i = Math.ceil(Math.abs(s * 20 - n * 10) / n) - 1;
    return t += i * Ge, t;
  }
  /* -- Private helper functions -- */
  // Returns an ascending list of positions of alignment patterns for this version number.
  // Each position is in the range [0,177), and are used on both the x and y axes.
  // This could be implemented as lookup table of 40 variable-length lists of integers.
  getAlignmentPatternPositions() {
    if (this.version === 1)
      return [];
    {
      const t = Math.floor(this.version / 7) + 2, s = this.version === 32 ? 26 : Math.ceil((this.version * 4 + 4) / (t * 2 - 2)) * 2, n = [6];
      for (let i = this.size - 7; n.length < t; i -= s)
        n.splice(1, 0, i);
      return n;
    }
  }
  // Can only be called immediately after a light run is added, and
  // returns either 0, 1, or 2. A helper function for getPenaltyScore().
  finderPenaltyCountPatterns(t) {
    const s = t[1], n = s > 0 && t[2] === s && t[3] === s * 3 && t[4] === s && t[5] === s;
    return (n && t[0] >= s * 4 && t[6] >= s ? 1 : 0) + (n && t[6] >= s * 4 && t[0] >= s ? 1 : 0);
  }
  // Must be called at the end of a line (row or column) of modules. A helper function for getPenaltyScore().
  finderPenaltyTerminateAndCount(t, s, n) {
    return t && (this.finderPenaltyAddHistory(s, n), s = 0), s += this.size, this.finderPenaltyAddHistory(s, n), this.finderPenaltyCountPatterns(n);
  }
  // Pushes the given value to the front and drops the last value. A helper function for getPenaltyScore().
  finderPenaltyAddHistory(t, s) {
    s[0] === 0 && (t += this.size), s.pop(), s.unshift(t);
  }
}
function S(e, t, s) {
  if (t < 0 || t > 31 || e >>> t)
    throw new RangeError("Value out of range");
  for (let n = t - 1; n >= 0; n--)
    s.push(e >>> n & 1);
}
function v(e, t) {
  return (e >>> t & 1) !== 0;
}
class ue {
  // Creates a new QR Code segment with the given attributes and data.
  // The character count (numChars) must agree with the mode and the bit buffer length,
  // but the constraint isn't checked. The given bit buffer is cloned and stored.
  constructor(t, s, n) {
    if (this.mode = t, this.numChars = s, this.bitData = n, s < 0)
      throw new RangeError("Invalid argument");
    this.bitData = n.slice();
  }
  /* -- Methods -- */
  // Returns a new copy of the data bits of this segment.
  getData() {
    return this.bitData.slice();
  }
}
const Je = [1, 10, 12, 14], Qe = [2, 9, 11, 13], Ze = [4, 8, 16, 16];
function De(e, t) {
  return e[Math.floor((t + 7) / 17) + 1];
}
function Be(e) {
  const t = [];
  for (const s of e)
    S(s, 8, t);
  return new ue(Ze, e.length, t);
}
function qe(e) {
  if (!Ie(e))
    throw new RangeError("String contains non-numeric characters");
  const t = [];
  for (let s = 0; s < e.length; ) {
    const n = Math.min(e.length - s, 3);
    S(Number.parseInt(e.substring(s, s + n), 10), n * 3 + 1, t), s += n;
  }
  return new ue(Je, e.length, t);
}
function et(e) {
  if (!be(e))
    throw new RangeError("String contains unencodable characters in alphanumeric mode");
  const t = [];
  let s;
  for (s = 0; s + 2 <= e.length; s += 2) {
    let n = G.indexOf(e.charAt(s)) * 45;
    n += G.indexOf(e.charAt(s + 1)), S(n, 11, t);
  }
  return s < e.length && S(G.indexOf(e.charAt(s)), 6, t), new ue(Qe, e.length, t);
}
function tt(e) {
  return e === "" ? [] : Ie(e) ? [qe(e)] : be(e) ? [et(e)] : [Be(nt(e))];
}
function Ie(e) {
  return We.test(e);
}
function be(e) {
  return Ye.test(e);
}
function st(e, t) {
  let s = 0;
  for (const n of e) {
    const i = De(n.mode, t);
    if (n.numChars >= 1 << i)
      return Number.POSITIVE_INFINITY;
    s += 4 + i + n.bitData.length;
  }
  return s;
}
function nt(e) {
  e = encodeURI(e);
  const t = [];
  for (let s = 0; s < e.length; s++)
    e.charAt(s) !== "%" ? t.push(e.charCodeAt(s)) : (t.push(Number.parseInt(e.substring(s + 1, s + 3), 16)), s += 2);
  return t;
}
function J(e) {
  if (e < oe || e > ce)
    throw new RangeError("Version number out of range");
  let t = (16 * e + 128) * e + 64;
  if (e >= 2) {
    const s = Math.floor(e / 7) + 2;
    t -= (25 * s - 10) * s - 55, e >= 7 && (t -= 36);
  }
  return t;
}
function x(e, t) {
  return Math.floor(J(e) / 8) - Se[t[0]][e] * ke[t[0]][e];
}
function it(e) {
  if (e < 1 || e > 255)
    throw new RangeError("Degree out of range");
  const t = [];
  for (let n = 0; n < e - 1; n++)
    t.push(0);
  t.push(1);
  let s = 1;
  for (let n = 0; n < e; n++) {
    for (let i = 0; i < t.length; i++)
      t[i] = Q(t[i], s), i + 1 < t.length && (t[i] ^= t[i + 1]);
    s = Q(s, 2);
  }
  return t;
}
function rt(e, t) {
  const s = t.map((n) => 0);
  for (const n of e) {
    const i = n ^ s.shift();
    s.push(0), t.forEach((r, o) => s[o] ^= Q(r, i));
  }
  return s;
}
function Q(e, t) {
  if (e >>> 8 || t >>> 8)
    throw new RangeError("Byte out of range");
  let s = 0;
  for (let n = 7; n >= 0; n--)
    s = s << 1 ^ (s >>> 7) * 285, s ^= (t >>> n & 1) * e;
  return s;
}
function ot(e, t, s = 1, n = 40, i = -1, r = !0) {
  if (!(oe <= s && s <= n && n <= ce) || i < -1 || i > 7)
    throw new RangeError("Invalid value");
  let o, c;
  for (o = s; ; o++) {
    const l = x(o, t) * 8, f = st(e, o);
    if (f <= l) {
      c = f;
      break;
    }
    if (o >= n)
      throw new RangeError("Data too long");
  }
  for (const l of [ye, Fe, ve])
    r && c <= x(o, l) * 8 && (t = l);
  const u = [];
  for (const l of e) {
    S(l.mode[0], 4, u), S(l.numChars, De(l.mode, o), u);
    for (const f of l.getData())
      u.push(f);
  }
  const h = x(o, t) * 8;
  S(0, Math.min(4, h - u.length), u), S(0, (8 - u.length % 8) % 8, u);
  for (let l = 236; u.length < h; l ^= 253)
    S(l, 8, u);
  const a = Array.from({ length: Math.ceil(u.length / 8) }, () => 0);
  return u.forEach((l, f) => a[f >>> 3] |= l << 7 - (f & 7)), new Xe(o, t, a, i);
}
function ct(e, t) {
  var l;
  const {
    ecc: s = "L",
    boostEcc: n = !1,
    minVersion: i = 1,
    maxVersion: r = 40,
    maskPattern: o = -1,
    border: c = 1
  } = t || {}, u = typeof e == "string" ? tt(e) : Array.isArray(e) ? [Be(e)] : void 0;
  if (!u)
    throw new Error(`uqr only supports encoding string and binary data, but got: ${typeof e}`);
  const h = ot(
    u,
    He[s],
    i,
    r,
    o,
    n
  ), a = ut({
    version: h.version,
    maskPattern: h.mask,
    size: h.size,
    data: h.modules,
    types: h.types
  }, c);
  return t != null && t.invert && (a.data = a.data.map((f) => f.map((d) => !d))), (l = t == null ? void 0 : t.onEncoded) == null || l.call(t, a), a;
}
function ut(e, t = 1) {
  if (!t)
    return e;
  const { size: s } = e, n = s + t * 2;
  e.size = n, e.data.forEach((r) => {
    for (let o = 0; o < t; o++)
      r.unshift(!1), r.push(!1);
  });
  for (let r = 0; r < t; r++)
    e.data.unshift(Array.from({ length: n }, (o) => !1)), e.data.push(Array.from({ length: n }, (o) => !1));
  const i = I.Border;
  e.types.forEach((r) => {
    for (let o = 0; o < t; o++)
      r.unshift(i), r.push(i);
  });
  for (let r = 0; r < t; r++)
    e.types.unshift(Array.from({ length: n }, (o) => i)), e.types.push(Array.from({ length: n }, (o) => i));
  return e;
}
function me(e) {
  return e.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function ht(e, t = {}) {
  const s = ct(e, t), {
    pixelSize: n = 10,
    whiteColor: i = "white",
    blackColor: r = "black"
  } = t, o = s.size * n, c = s.size * n;
  let u = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${c} ${o}">`;
  const h = [];
  for (let a = 0; a < s.size; a++)
    for (let l = 0; l < s.size; l++) {
      const f = l * n, d = a * n;
      s.data[a][l] && h.push(`M${f},${d}h${n}v${n}h-${n}z`);
    }
  return u += `<rect fill="${me(i)}" width="${c}" height="${o}"/>`, u += `<path fill="${me(r)}" d="${h.join("")}"/>`, u += "</svg>", u;
}
function k(e) {
  return Array.isArray ? Array.isArray(e) : Te(e) === "[object Array]";
}
function at(e) {
  if (typeof e == "string") return e;
  if (typeof e == "bigint") return e.toString();
  const t = e + "";
  return t == "0" && 1 / e == -1 / 0 ? "-0" : t;
}
function Z(e) {
  return e == null ? "" : at(e);
}
function C(e) {
  return typeof e == "string";
}
function j(e) {
  return typeof e == "number";
}
function lt(e) {
  return e === !0 || e === !1 || ft(e) && Te(e) == "[object Boolean]";
}
function Re(e) {
  return typeof e == "object";
}
function ft(e) {
  return Re(e) && e !== null;
}
function w(e) {
  return e != null;
}
function $(e) {
  return !e.trim().length;
}
function Te(e) {
  return e == null ? e === void 0 ? "[object Undefined]" : "[object Null]" : Object.prototype.toString.call(e);
}
const dt = "Incorrect 'index' type", q = "Invalid doc index: must be a non-negative integer within the bounds of the docs array", gt = (e) => `Invalid value for key ${e}`, mt = (e) => `Pattern length exceeds max of ${e}.`, At = (e) => `Missing ${e} property in key`, pt = (e) => `Property 'weight' in key '${e}' must be a positive integer`, Ct = "Fuse.match does not support useTokenSearch: token search requires corpus-level statistics (df, fieldCount) that a one-off string comparison does not have. Use new Fuse(...).search(...) instead.", Ae = Object.prototype.hasOwnProperty;
var Mt = class {
  constructor(e) {
    this._keys = [], this._keyMap = {};
    let t = 0;
    e.forEach((s) => {
      const n = ze(s);
      this._keys.push(n), this._keyMap[n.id] = n, t += n.weight;
    }), this._keys.forEach((s) => {
      s.weight /= t;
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
function ze(e) {
  let t = null, s = null, n = null, i = 1, r = null;
  if (C(e) || k(e))
    n = e, t = pe(e), s = U(e);
  else {
    if (!Ae.call(e, "name")) throw new Error(At("name"));
    const o = e.name;
    if (n = o, Ae.call(e, "weight") && e.weight !== void 0 && (i = e.weight, i <= 0))
      throw new Error(pt(U(o)));
    t = pe(o), s = U(o), r = e.getFn ?? null;
  }
  return {
    path: t,
    id: s,
    weight: i,
    src: n,
    getFn: r
  };
}
function pe(e) {
  return k(e) ? e : e.split(".");
}
function U(e) {
  return k(e) ? e.join(".") : e;
}
function Et(e, t) {
  const s = [];
  let n = !1;
  const i = (r, o, c, u) => {
    if (w(r))
      if (!o[c]) s.push(u !== void 0 ? {
        v: r,
        i: u
      } : r);
      else {
        const h = r[o[c]];
        if (!w(h)) return;
        if (c === o.length - 1 && (C(h) || j(h) || lt(h) || typeof h == "bigint")) s.push(u !== void 0 ? {
          v: Z(h),
          i: u
        } : Z(h));
        else if (k(h)) {
          n = !0;
          for (let a = 0, l = h.length; a < l; a += 1) i(h[a], o, c + 1, a);
        } else o.length && i(h, o, c + 1, u);
      }
  };
  return i(e, C(t) ? t.split(".") : t, 0), n ? s : s[0];
}
const wt = {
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
}, yt = {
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
}, g = Object.freeze({
  ..._t,
  ...wt,
  ...yt,
  ...Ft
});
function vt(e) {
  return e >= 9 && e <= 13 || e === 32 || e === 160;
}
function St(e = 1, t = 3) {
  const s = /* @__PURE__ */ new Map(), n = Math.pow(10, t);
  return {
    get(i) {
      let r = 0, o = !1;
      for (let u = 0; u < i.length; u++) vt(i.charCodeAt(u)) ? o = !1 : o || (r++, o = !0);
      if (r === 0 && (r = 1), s.has(r)) return s.get(r);
      const c = Math.round(n / Math.pow(r, 0.5 * e)) / n;
      return s.set(r, c), c;
    },
    clear() {
      s.clear();
    }
  };
}
var he = class {
  constructor({ getFn: e = g.getFn, fieldNormWeight: t = g.fieldNormWeight } = {}) {
    this.norm = St(t, 3), this.getFn = e, this.isCreated = !1, this.docs = [], this.keys = [], this._keysMap = {}, this.setIndexRecords();
  }
  setSources(e = []) {
    this.docs = e;
  }
  setIndexRecords(e = []) {
    this.records = e;
  }
  setKeys(e = []) {
    this.keys = e, this._keysMap = {}, e.forEach((t, s) => {
      this._keysMap[t.id] = s;
    });
  }
  create() {
    if (this.isCreated || !this.docs.length) return;
    this.isCreated = !0;
    const e = this.docs.length;
    this.records = new Array(e);
    let t = 0;
    if (C(this.docs[0])) for (let s = 0; s < e; s++) {
      const n = this._createStringRecord(this.docs[s], s);
      n && (this.records[t++] = n);
    }
    else for (let s = 0; s < e; s++) this.records[t++] = this._createObjectRecord(this.docs[s], s);
    this.records.length = t, this.norm.clear();
  }
  add(e, t) {
    if (!Number.isInteger(t) || t < 0) throw new Error(q);
    if (C(e)) {
      const n = this._createStringRecord(e, t);
      return n && this.records.push(n), n;
    }
    const s = this._createObjectRecord(e, t);
    return this.records.push(s), s;
  }
  removeAt(e) {
    if (!Number.isInteger(e) || e < 0) throw new Error(q);
    for (let t = 0, s = this.records.length; t < s; t += 1) if (this.records[t].i === e) {
      this.records.splice(t, 1);
      break;
    }
    for (let t = 0, s = this.records.length; t < s; t += 1) this.records[t].i > e && (this.records[t].i -= 1);
  }
  removeAll(e) {
    const t = /* @__PURE__ */ new Set();
    for (const n of e) Number.isInteger(n) && n >= 0 && t.add(n);
    if (t.size === 0) return;
    this.records = this.records.filter((n) => !t.has(n.i));
    const s = Array.from(t).sort((n, i) => n - i);
    for (const n of this.records) {
      let i = 0, r = s.length;
      for (; i < r; ) {
        const o = i + r >>> 1;
        s[o] < n.i ? i = o + 1 : r = o;
      }
      n.i -= i;
    }
  }
  getValueForItemAtKeyId(e, t) {
    return e[this._keysMap[t]];
  }
  size() {
    return this.records.length;
  }
  _createStringRecord(e, t) {
    return !w(e) || $(e) ? null : {
      v: e,
      i: t,
      n: this.norm.get(e)
    };
  }
  _createObjectRecord(e, t) {
    const s = {
      i: t,
      $: {}
    };
    for (let n = 0, i = this.keys.length; n < i; n++) {
      const r = this.keys[n], o = r.getFn ? r.getFn(e) : this.getFn(e, r.path);
      if (w(o)) {
        if (k(o)) {
          const c = [];
          for (let u = 0, h = o.length; u < h; u += 1) {
            const a = o[u];
            if (w(a)) {
              if (C(a)) {
                if (!$(a)) {
                  const l = {
                    v: a,
                    i: u,
                    n: this.norm.get(a)
                  };
                  c.push(l);
                }
              } else if (w(a.v)) {
                const l = C(a.v) ? a.v : Z(a.v);
                if (!$(l)) {
                  const f = {
                    v: l,
                    i: a.i,
                    n: this.norm.get(l)
                  };
                  c.push(f);
                }
              }
            }
          }
          s.$[n] = c;
        } else if (C(o) && !$(o)) {
          const c = {
            v: o,
            n: this.norm.get(o)
          };
          s.$[n] = c;
        }
      }
    }
    return s;
  }
  toJSON() {
    return {
      keys: this.keys.map(({ getFn: e, ...t }) => t),
      records: this.records
    };
  }
};
function Ne(e, t, { getFn: s = g.getFn, fieldNormWeight: n = g.fieldNormWeight } = {}) {
  const i = new he({
    getFn: s,
    fieldNormWeight: n
  });
  return i.setKeys(e.map(ze)), i.setSources(t), i.create(), i;
}
function kt(e, { getFn: t = g.getFn, fieldNormWeight: s = g.fieldNormWeight } = {}) {
  const { keys: n, records: i } = e, r = new he({
    getFn: t,
    fieldNormWeight: s
  });
  return r.setKeys(n), r.setIndexRecords(i), r;
}
function Dt(e = [], t = g.minMatchCharLength) {
  const s = [];
  let n = -1, i = -1, r = 0;
  for (let o = e.length; r < o; r += 1) {
    const c = e[r];
    c && n === -1 ? n = r : !c && n !== -1 && (i = r - 1, i - n + 1 >= t && s.push([n, i]), n = -1);
  }
  return e[r - 1] && r - n >= t && s.push([n, r - 1]), s;
}
function Bt(e, t, s, { location: n = g.location, distance: i = g.distance, threshold: r = g.threshold, findAllMatches: o = g.findAllMatches, minMatchCharLength: c = g.minMatchCharLength, includeMatches: u = g.includeMatches, ignoreLocation: h = g.ignoreLocation } = {}) {
  if (t.length > 32) throw new Error(mt(32));
  const a = t.length, l = e.length, f = Math.max(0, Math.min(n, l));
  let d = r, m = f;
  const A = (p, M) => {
    const _ = p / a;
    if (h) return _;
    const T = Math.abs(f - M);
    return i ? _ + T / i : T ? 1 : _;
  }, E = c > 1 || u, y = E ? Array(l) : [];
  let b;
  for (; (b = e.indexOf(t, m)) > -1; ) {
    const p = A(0, b);
    if (d = Math.min(p, d), m = b + a, E) {
      let M = 0;
      for (; M < a; )
        y[b + M] = 1, M += 1;
    }
  }
  m = -1;
  let B = [], P = 1, de = 0, L = a + l;
  const $e = 1 << a - 1;
  for (let p = 0; p < a; p += 1) {
    let M = 0, _ = L;
    for (; M < _; )
      A(p, f + _) <= d ? M = _ : L = _, _ = Math.floor((L - M) / 2 + M);
    L = _;
    let T = Math.max(1, f - _ + 1);
    const Y = o ? l : Math.min(f + _, l) + a, R = Array(Y + 2);
    R[Y + 1] = (1 << p) - 1;
    for (let F = Y; F >= T; F -= 1) {
      const V = F - 1, xe = s[e[V]];
      if (R[F] = (R[F + 1] << 1 | 1) & xe, p && (R[F] |= (B[F + 1] | B[F]) << 1 | 1 | B[F + 1]), R[F] & $e && (P = A(p, V), P <= d)) {
        if (d = P, m = V, de = p, m <= f) break;
        T = Math.max(1, 2 * f - m);
      }
    }
    if (A(p + 1, f) > d) break;
    B = R;
  }
  if (E && m >= 0) {
    const p = Math.min(l - 1, m + a - 1 + de);
    for (let M = m; M <= p; M += 1) s[e[M]] && (y[M] = 1);
  }
  const W = {
    isMatch: m >= 0,
    score: Math.max(1e-3, P)
  };
  if (E) {
    const p = Dt(y, c);
    p.length ? u && (W.indices = p) : W.isMatch = !1;
  }
  return W;
}
function It(e) {
  const t = {};
  for (let s = 0, n = e.length; s < n; s += 1) {
    const i = e.charAt(s);
    t[i] = (t[i] || 0) | 1 << n - s - 1;
  }
  return t;
}
function ae(e) {
  if (e.length <= 1) return e;
  e.sort((s, n) => s[0] - n[0] || s[1] - n[1]);
  const t = [e[0]];
  for (let s = 1, n = e.length; s < n; s += 1) {
    const i = t[t.length - 1], r = e[s];
    r[0] <= i[1] + 1 ? i[1] = Math.max(i[1], r[1]) : t.push(r);
  }
  return t;
}
const Pe = {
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
}, bt = new RegExp("[" + Object.keys(Pe).join("") + "]", "g"), N = typeof String.prototype.normalize == "function" ? (e) => e.normalize("NFD").replace(/[\u0300-\u036F\u0483-\u0489\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED\u0711\u0730-\u074A\u07A6-\u07B0\u07EB-\u07F3\u07FD\u0816-\u0819\u081B-\u0823\u0825-\u0827\u0829-\u082D\u0859-\u085B\u08D3-\u08E1\u08E3-\u0903\u093A-\u093C\u093E-\u094F\u0951-\u0957\u0962\u0963\u0981-\u0983\u09BC\u09BE-\u09C4\u09C7\u09C8\u09CB-\u09CD\u09D7\u09E2\u09E3\u09FE\u0A01-\u0A03\u0A3C\u0A3E-\u0A42\u0A47\u0A48\u0A4B-\u0A4D\u0A51\u0A70\u0A71\u0A75\u0A81-\u0A83\u0ABC\u0ABE-\u0AC5\u0AC7-\u0AC9\u0ACB-\u0ACD\u0AE2\u0AE3\u0AFA-\u0AFF\u0B01-\u0B03\u0B3C\u0B3E-\u0B44\u0B47\u0B48\u0B4B-\u0B4D\u0B56\u0B57\u0B62\u0B63\u0B82\u0BBE-\u0BC2\u0BC6-\u0BC8\u0BCA-\u0BCD\u0BD7\u0C00-\u0C04\u0C3E-\u0C44\u0C46-\u0C48\u0C4A-\u0C4D\u0C55\u0C56\u0C62\u0C63\u0C81-\u0C83\u0CBC\u0CBE-\u0CC4\u0CC6-\u0CC8\u0CCA-\u0CCD\u0CD5\u0CD6\u0CE2\u0CE3\u0D00-\u0D03\u0D3B\u0D3C\u0D3E-\u0D44\u0D46-\u0D48\u0D4A-\u0D4D\u0D57\u0D62\u0D63\u0D82\u0D83\u0DCA\u0DCF-\u0DD4\u0DD6\u0DD8-\u0DDF\u0DF2\u0DF3\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\u0EB1\u0EB4-\u0EB9\u0EBB\u0EBC\u0EC8-\u0ECD\u0F18\u0F19\u0F35\u0F37\u0F39\u0F3E\u0F3F\u0F71-\u0F84\u0F86\u0F87\u0F8D-\u0F97\u0F99-\u0FBC\u0FC6\u102B-\u103E\u1056-\u1059\u105E-\u1060\u1062-\u1064\u1067-\u106D\u1071-\u1074\u1082-\u108D\u108F\u109A-\u109D\u135D-\u135F\u1712-\u1714\u1732-\u1734\u1752\u1753\u1772\u1773\u17B4-\u17D3\u17DD\u180B-\u180D\u1885\u1886\u18A9\u1920-\u192B\u1930-\u193B\u1A17-\u1A1B\u1A55-\u1A5E\u1A60-\u1A7C\u1A7F\u1AB0-\u1ABE\u1B00-\u1B04\u1B34-\u1B44\u1B6B-\u1B73\u1B80-\u1B82\u1BA1-\u1BAD\u1BE6-\u1BF3\u1C24-\u1C37\u1CD0-\u1CD2\u1CD4-\u1CE8\u1CED\u1CF2-\u1CF4\u1CF7-\u1CF9\u1DC0-\u1DF9\u1DFB-\u1DFF\u20D0-\u20F0\u2CEF-\u2CF1\u2D7F\u2DE0-\u2DFF\u302A-\u302F\u3099\u309A\uA66F-\uA672\uA674-\uA67D\uA69E\uA69F\uA6F0\uA6F1\uA802\uA806\uA80B\uA823-\uA827\uA880\uA881\uA8B4-\uA8C5\uA8E0-\uA8F1\uA8FF\uA926-\uA92D\uA947-\uA953\uA980-\uA983\uA9B3-\uA9C0\uA9E5\uAA29-\uAA36\uAA43\uAA4C\uAA4D\uAA7B-\uAA7D\uAAB0\uAAB2-\uAAB4\uAAB7\uAAB8\uAABE\uAABF\uAAC1\uAAEB-\uAAEF\uAAF5\uAAF6\uABE3-\uABEA\uABEC\uABED\uFB1E\uFE00-\uFE0F\uFE20-\uFE2F]/g, "").replace(bt, (t) => Pe[t]) : (e) => e;
var le = class {
  constructor(e, { location: t = g.location, threshold: s = g.threshold, distance: n = g.distance, includeMatches: i = g.includeMatches, findAllMatches: r = g.findAllMatches, minMatchCharLength: o = g.minMatchCharLength, isCaseSensitive: c = g.isCaseSensitive, ignoreDiacritics: u = g.ignoreDiacritics, ignoreLocation: h = g.ignoreLocation } = {}) {
    if (this.options = {
      location: t,
      threshold: s,
      distance: n,
      includeMatches: i,
      findAllMatches: r,
      minMatchCharLength: o,
      isCaseSensitive: c,
      ignoreDiacritics: u,
      ignoreLocation: h
    }, e = c ? e : e.toLowerCase(), e = u ? N(e) : e, this.pattern = e, this.chunks = [], !this.pattern.length) return;
    const a = (f, d) => {
      this.chunks.push({
        pattern: f,
        alphabet: It(f),
        startIndex: d
      });
    }, l = this.pattern.length;
    if (l > 32) {
      let f = 0;
      const d = l % 32, m = l - d;
      for (; f < m; )
        a(this.pattern.substr(f, 32), f), f += 32;
      if (d) {
        const A = l - 32;
        a(this.pattern.substr(A), A);
      }
    } else a(this.pattern, 0);
  }
  searchIn(e) {
    const { isCaseSensitive: t, ignoreDiacritics: s, includeMatches: n } = this.options;
    if (e = t ? e : e.toLowerCase(), e = s ? N(e) : e, this.pattern === e) {
      if (e.length < this.options.minMatchCharLength) return {
        isMatch: !1,
        score: 1
      };
      const m = {
        isMatch: !0,
        score: 0
      };
      return n && (m.indices = [[0, e.length - 1]]), m;
    }
    const { location: i, distance: r, threshold: o, findAllMatches: c, minMatchCharLength: u, ignoreLocation: h } = this.options, a = [];
    let l = 0, f = !1;
    this.chunks.forEach(({ pattern: m, alphabet: A, startIndex: E }) => {
      const { isMatch: y, score: b, indices: B } = Bt(e, m, A, {
        location: i + E,
        distance: r,
        threshold: o,
        findAllMatches: c,
        minMatchCharLength: u,
        includeMatches: n,
        ignoreLocation: h
      });
      y && (f = !0), l += b, y && B && a.push(...B);
    });
    const d = {
      isMatch: f,
      score: f ? l / this.chunks.length : 1
    };
    return f && n && (d.indices = ae(a)), d;
  }
};
const Rt = /* @__PURE__ */ new Set(["fuzzy", "include"]);
function Tt(e) {
  return e.startsWith("inverse");
}
const ee = [
  {
    type: "exact",
    multiRegex: /^="(.*)"$/,
    singleRegex: /^=(.*)$/,
    create: (e) => ({
      type: "exact",
      search(t) {
        const s = t === e;
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
        let s = 0, n;
        const i = [], r = e.length;
        for (; (n = t.indexOf(e, s)) > -1; )
          s = n + r, i.push([n, s - 1]);
        const o = !!i.length;
        return {
          isMatch: o,
          score: o ? 0 : 1,
          indices: i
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
        const s = t.startsWith(e);
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
        const s = !t.startsWith(e);
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
        const s = !t.endsWith(e);
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
        const s = t.endsWith(e);
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
        const s = t.indexOf(e) === -1;
        return {
          isMatch: s,
          score: s ? 0 : 1,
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
      const s = new le(e, {
        location: t.location ?? g.location,
        threshold: t.threshold ?? g.threshold,
        distance: t.distance ?? g.distance,
        includeMatches: t.includeMatches ?? g.includeMatches,
        findAllMatches: t.findAllMatches ?? g.findAllMatches,
        minMatchCharLength: t.minMatchCharLength ?? g.minMatchCharLength,
        isCaseSensitive: t.isCaseSensitive ?? g.isCaseSensitive,
        ignoreDiacritics: t.ignoreDiacritics ?? g.ignoreDiacritics,
        ignoreLocation: t.ignoreLocation ?? g.ignoreLocation
      });
      return {
        type: "fuzzy",
        search(n) {
          return s.searchIn(n);
        }
      };
    }
  }
], Ce = ee.length, zt = "\0", Nt = "|";
function Pt(e) {
  const t = [], s = e.length;
  let n = 0;
  for (; n < s; ) {
    for (; n < s && e[n] === " "; ) n++;
    if (n >= s) break;
    let i = n;
    for (; i < s && e[i] !== " " && e[i] !== '"'; ) i++;
    if (i < s && e[i] === '"') {
      for (i++; i < s; ) {
        if (e[i] === '"') {
          const r = i + 1;
          if (r >= s || e[r] === " ") {
            i++;
            break;
          }
          if (e[r] === "$" && (r + 1 >= s || e[r + 1] === " ")) {
            i += 2;
            break;
          }
        }
        i++;
      }
      t.push(e.substring(n, i)), n = i;
    } else {
      for (; i < s && e[i] !== " "; ) i++;
      t.push(e.substring(n, i)), n = i;
    }
  }
  return t;
}
function Me(e, t) {
  const s = e.match(t);
  return s ? s[1] : null;
}
function Lt(e, t = {}) {
  return e.replace(/\\\|/g, zt).split(Nt).map((s) => {
    const n = Pt(s.replace(/\u0000/g, "|").trim()).filter((r) => r && !!r.trim()), i = [];
    for (let r = 0, o = n.length; r < o; r += 1) {
      const c = n[r];
      let u = !1, h = -1;
      for (; !u && ++h < Ce; ) {
        const a = ee[h], l = Me(c, a.multiRegex);
        l && (i.push(a.create(l, t)), u = !0);
      }
      if (!u)
        for (h = -1; ++h < Ce; ) {
          const a = ee[h], l = Me(c, a.singleRegex);
          if (l) {
            i.push(a.create(l, t));
            break;
          }
        }
    }
    return i;
  });
}
var Ot = class {
  constructor(e, { isCaseSensitive: t = g.isCaseSensitive, ignoreDiacritics: s = g.ignoreDiacritics, includeMatches: n = g.includeMatches, minMatchCharLength: i = g.minMatchCharLength, ignoreLocation: r = g.ignoreLocation, findAllMatches: o = g.findAllMatches, location: c = g.location, threshold: u = g.threshold, distance: h = g.distance } = {}) {
    this.query = null, this.options = {
      isCaseSensitive: t,
      ignoreDiacritics: s,
      includeMatches: n,
      minMatchCharLength: i,
      findAllMatches: o,
      ignoreLocation: r,
      location: c,
      threshold: u,
      distance: h
    }, e = t ? e : e.toLowerCase(), e = s ? N(e) : e, this.pattern = e, this.query = Lt(this.pattern, this.options);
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
    const { includeMatches: s, isCaseSensitive: n, ignoreDiacritics: i } = this.options;
    e = n ? e : e.toLowerCase(), e = i ? N(e) : e;
    let r = 0;
    const o = [];
    let c = 0, u = !1;
    for (let h = 0, a = t.length; h < a; h += 1) {
      const l = t[h];
      o.length = 0, r = 0, u = !1;
      for (let f = 0, d = l.length; f < d; f += 1) {
        const m = l[f], { isMatch: A, indices: E, score: y } = m.search(e);
        if (A)
          r += 1, c += y, Tt(m.type) && (u = !0), s && (Rt.has(m.type) ? o.push(...E) : o.push(E));
        else {
          c = 0, r = 0, o.length = 0, u = !1;
          break;
        }
      }
      if (r) {
        const f = {
          isMatch: !0,
          score: c / r
        };
        return u && (f.hasInverse = !0), s && (f.indices = ae(o)), f;
      }
    }
    return {
      isMatch: !1,
      score: 1
    };
  }
};
const te = [];
function fe(...e) {
  te.push(...e);
}
function K(e, t) {
  for (let s = 0, n = te.length; s < n; s += 1) {
    const i = te[s];
    if (i.condition(e, t)) return new i(e, t);
  }
  return new le(e, t);
}
const H = {
  AND: "$and",
  OR: "$or"
}, se = {
  PATH: "$path",
  PATTERN: "$val"
}, ne = (e) => !!(e[H.AND] || e[H.OR]), $t = (e) => !!e[se.PATH], xt = (e) => !k(e) && Re(e) && !ne(e), Ee = (e) => ({ [H.AND]: Object.keys(e).map((t) => ({ [t]: e[t] })) });
function Le(e, t, { auto: s = !0 } = {}) {
  const n = (i) => {
    if (C(i)) {
      const u = {
        keyId: null,
        pattern: i
      };
      return s && (u.searcher = K(i, t)), u;
    }
    const r = Object.keys(i), o = $t(i);
    if (!o && r.length > 1 && !ne(i)) return n(Ee(i));
    if (xt(i)) {
      const u = o ? i[se.PATH] : r[0], h = o ? i[se.PATTERN] : i[u];
      if (!C(h)) throw new Error(gt(u));
      const a = {
        keyId: U(u),
        pattern: h
      };
      return s && (a.searcher = K(h, t)), a;
    }
    const c = {
      children: [],
      operator: r[0]
    };
    return r.forEach((u) => {
      const h = i[u];
      k(h) && h.forEach((a) => {
        c.children.push(n(a));
      });
    }), c;
  };
  return ne(e) || (e = Ee(e)), n(e);
}
function ie(e, { ignoreFieldNorm: t = g.ignoreFieldNorm }) {
  let s = 1;
  return e.forEach(({ key: n, norm: i, score: r }) => {
    const o = n ? n.weight : null;
    s *= Math.pow(r === 0 && o ? Number.EPSILON : r, (o || 1) * (t ? 1 : i));
  }), s;
}
function jt(e, { ignoreFieldNorm: t = g.ignoreFieldNorm }) {
  e.forEach((s) => {
    s.score = ie(s.matches, { ignoreFieldNorm: t });
  });
}
var Ut = class {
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
      const s = e - 1 >> 1;
      if (this.comparator(t[e], t[s]) <= 0) break;
      const n = t[e];
      t[e] = t[s], t[s] = n, e = s;
    }
  }
  _sinkDown(e) {
    const t = this.heap, s = t.length;
    let n = e;
    do {
      e = n;
      const i = 2 * e + 1, r = 2 * e + 2;
      if (i < s && this.comparator(t[i], t[n]) > 0 && (n = i), r < s && this.comparator(t[r], t[n]) > 0 && (n = r), n !== e) {
        const o = t[e];
        t[e] = t[n], t[n] = o;
      }
    } while (n !== e);
  }
};
function Kt(e) {
  const t = [];
  return e.matches.forEach((s) => {
    if (!w(s.indices) || !s.indices.length) return;
    const n = {
      indices: s.indices,
      value: s.value
    };
    s.key && (n.key = s.key.id), s.idx > -1 && (n.refIndex = s.idx), t.push(n);
  }), t;
}
function Ht(e, t, { includeMatches: s = g.includeMatches, includeScore: n = g.includeScore } = {}) {
  return e.map((i) => {
    const { idx: r } = i, o = {
      item: t[r],
      refIndex: r
    };
    return s && (o.matches = Kt(i)), n && (o.score = i.score), o;
  });
}
const Wt = /[\p{L}\p{M}\p{N}_]+/gu, we = /* @__PURE__ */ new WeakSet();
function Yt(e) {
  we.has(e) || (we.add(e), console.warn(`[Fuse] tokenize regex ${e} lacks the global flag; only the first match per text will be returned. Add the 'g' flag.`));
}
function Vt(e) {
  if (typeof e == "function") {
    let t = !1;
    return (s) => {
      const n = e(s);
      if (!t && (t = !0, !Array.isArray(n) || n.some((i) => typeof i != "string")))
        throw new Error(`[Fuse] tokenize function must return string[]; received ${Array.isArray(n) ? "array containing non-strings" : typeof n}.`);
      return n;
    };
  }
  return e instanceof RegExp ? (e.global || Yt(e), (t) => t.match(e) || []) : (t) => t.match(Wt) || [];
}
function re({ isCaseSensitive: e = !1, ignoreDiacritics: t = !1, tokenize: s } = {}) {
  const n = Vt(s);
  return { tokenize(i) {
    return e || (i = i.toLowerCase()), t && (i = N(i)), n(i);
  } };
}
var Gt = class {
  static condition(e, t) {
    return t.useTokenSearch;
  }
  constructor(e, t) {
    this.options = t, this.analyzer = re({
      isCaseSensitive: t.isCaseSensitive,
      ignoreDiacritics: t.ignoreDiacritics,
      tokenize: t.tokenize
    });
    const s = this.analyzer.tokenize(e), { df: n, fieldCount: i } = t._invertedIndex;
    this.termSearchers = [], this.idfWeights = [];
    for (const r of s) {
      this.termSearchers.push(new le(r, {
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
      const o = n.get(r) || 0, c = Math.log(1 + (i - o + 0.5) / (o + 0.5));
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
    let s = 0, n = 0, i = 0, r = 0;
    const o = this.combineAll && !this.useMask ? /* @__PURE__ */ new Set() : null;
    for (let h = 0; h < this.termSearchers.length; h++) {
      const a = this.termSearchers[h].searchIn(e), l = this.idfWeights[h];
      n += l, a.isMatch && (i++, s += l * (1 - a.score), a.indices && t.push(...a.indices), this.combineAll && (this.useMask ? r |= 1 << h : o.add(h)));
    }
    if (i === 0) return {
      isMatch: !1,
      score: 1
    };
    const c = n > 0 ? 1 - s / n : 0, u = {
      isMatch: !0,
      score: Math.max(1e-3, c)
    };
    return this.options.includeMatches && t.length && (u.indices = ae(t)), this.combineAll && (this.useMask ? u.matchedMask = r : u.matchedTerms = o, u.termCount = this.numTerms), u;
  }
};
function X(e, t, s, n) {
  const i = n.tokenize(t);
  if (!i.length) return;
  e.fieldCount++, e.docFieldCount.set(s, (e.docFieldCount.get(s) || 0) + 1);
  const r = new Set(i);
  let o = e.docTermFieldHits.get(s);
  o || (o = /* @__PURE__ */ new Map(), e.docTermFieldHits.set(s, o));
  for (const c of r)
    o.set(c, (o.get(c) || 0) + 1), e.df.set(c, (e.df.get(c) || 0) + 1);
}
function Oe(e, t, s, n) {
  const { i, v: r, $: o } = t;
  if (r !== void 0) {
    X(e, r, i, n);
    return;
  }
  if (o)
    for (let c = 0; c < s; c++) {
      const u = o[c];
      if (u)
        if (Array.isArray(u)) for (const h of u) X(e, h.v, i, n);
        else X(e, u.v, i, n);
    }
}
function Xt(e, t, s) {
  const n = {
    fieldCount: 0,
    df: /* @__PURE__ */ new Map(),
    docFieldCount: /* @__PURE__ */ new Map(),
    docTermFieldHits: /* @__PURE__ */ new Map()
  };
  for (const i of e) Oe(n, i, t, s);
  return n;
}
function Jt(e, t, s, n) {
  Oe(e, t, s, n);
}
function Qt(e, t) {
  const s = e.docFieldCount.get(t);
  if (s === void 0) return;
  e.fieldCount -= s, e.docFieldCount.delete(t);
  const n = e.docTermFieldHits.get(t);
  if (n) {
    for (const [i, r] of n) {
      const o = (e.df.get(i) || 0) - r;
      o <= 0 ? e.df.delete(i) : e.df.set(i, o);
    }
    e.docTermFieldHits.delete(t);
  }
}
function _e(e, t) {
  if (t.length === 0) return;
  const s = Array.from(new Set(t)).sort((c, u) => c - u);
  for (const c of s) Qt(e, c);
  const n = (c) => {
    let u = 0, h = s.length;
    for (; u < h; ) {
      const a = u + h >>> 1;
      s[a] < c ? u = a + 1 : h = a;
    }
    return c - u;
  }, i = s[0], r = /* @__PURE__ */ new Map();
  for (const [c, u] of e.docFieldCount) r.set(c > i ? n(c) : c, u);
  e.docFieldCount = r;
  const o = /* @__PURE__ */ new Map();
  for (const [c, u] of e.docTermFieldHits) o.set(c > i ? n(c) : c, u);
  e.docTermFieldHits = o;
}
var D = class {
  constructor(e, t, s) {
    this.options = {
      ...g,
      ...t
    }, this.options.useExtendedSearch, this.options.useTokenSearch, this._keyStore = new Mt(this.options.keys), this._docs = e, this._myIndex = null, this._invertedIndex = null, this.setCollection(e, s), this._lastQuery = null, this._lastSearcher = null;
  }
  _getSearcher(e) {
    if (this._lastQuery === e) return this._lastSearcher;
    const t = K(e, this._invertedIndex ? {
      ...this.options,
      _invertedIndex: this._invertedIndex
    } : this.options);
    return this._lastQuery = e, this._lastSearcher = t, t;
  }
  setCollection(e, t) {
    if (this._docs = e, t && !(t instanceof he)) throw new Error(dt);
    if (this._myIndex = t || Ne(this.options.keys, this._docs, {
      getFn: this.options.getFn,
      fieldNormWeight: this.options.fieldNormWeight
    }), this.options.useTokenSearch) {
      const s = re({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      this._invertedIndex = Xt(this._myIndex.records, this._myIndex.keys.length, s);
    }
    this._invalidateSearcherCache();
  }
  add(e) {
    if (!w(e)) return;
    this._docs.push(e);
    const t = this._myIndex.add(e, this._docs.length - 1);
    if (this._invertedIndex && t) {
      const s = re({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      Jt(this._invertedIndex, t, this._myIndex.keys.length, s);
    }
    this._invalidateSearcherCache();
  }
  remove(e = () => !1) {
    const t = [], s = [];
    for (let n = 0, i = this._docs.length; n < i; n += 1) e(this._docs[n], n) && (t.push(this._docs[n]), s.push(n));
    if (s.length) {
      this._invertedIndex && _e(this._invertedIndex, s);
      const n = new Set(s);
      this._docs = this._docs.filter((i, r) => !n.has(r)), this._myIndex.removeAll(s), this._invalidateSearcherCache();
    }
    return t;
  }
  removeAt(e) {
    if (!Number.isInteger(e) || e < 0 || e >= this._docs.length) throw new Error(q);
    this._invertedIndex && _e(this._invertedIndex, [e]);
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
    const { limit: s = -1 } = t || {}, { includeMatches: n, includeScore: i, shouldSort: r, sortFn: o, ignoreFieldNorm: c } = this.options;
    if (C(e) && !e.trim()) {
      let f = this._docs.map((d, m) => ({
        item: d,
        refIndex: m
      }));
      return j(s) && s > -1 && (f = f.slice(0, s)), f;
    }
    const u = r && j(s) && s > 0 && C(e), h = o, a = (f, d) => h(f, d) || f.idx - d.idx;
    let l;
    if (u) {
      const f = new Ut(s, a);
      C(this._docs[0]) ? this._searchStringList(e, {
        heap: f,
        ignoreFieldNorm: c
      }) : this._searchObjectList(e, {
        heap: f,
        ignoreFieldNorm: c
      }), l = f.extractSorted();
    } else
      l = C(e) ? C(this._docs[0]) ? this._searchStringList(e) : this._searchObjectList(e) : this._searchLogical(e), jt(l, { ignoreFieldNorm: c }), r && l.sort(C(e) ? a : h), j(s) && s > -1 && (l = l.slice(0, s));
    return Ht(l, this._docs, {
      includeMatches: n,
      includeScore: i
    });
  }
  _searchStringList(e, { heap: t, ignoreFieldNorm: s } = {}) {
    const n = this._getSearcher(e), i = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: r } = this._myIndex, o = t ? null : [];
    return r.forEach(({ v: c, i: u, n: h }) => {
      if (!w(c)) return;
      const a = n.searchIn(c);
      if (a.isMatch) {
        const l = {
          score: a.score,
          value: c,
          norm: h,
          indices: a.indices
        };
        i && (l.matchedMask = a.matchedMask, l.matchedTerms = a.matchedTerms, l.termCount = a.termCount);
        const f = [l];
        if (!i || this._coversAllTokens(f)) {
          const d = {
            item: c,
            idx: u,
            matches: f
          };
          t ? (d.score = ie(d.matches, { ignoreFieldNorm: s }), t.insert(d)) : o.push(d);
        }
      }
    }), o;
  }
  _searchLogical(e) {
    const t = Le(e, this.options), s = this._normalizedKeys(), n = (c, u, h) => {
      if (!("children" in c)) {
        const { keyId: d, searcher: m } = c;
        let A;
        return d === null ? (A = [], s.forEach((E, y) => {
          A.push(...this._findMatches({
            key: E,
            value: u[y],
            searcher: m
          }));
        })) : A = this._findMatches({
          key: this._keyStore.get(d),
          value: this._myIndex.getValueForItemAtKeyId(u, d),
          searcher: m
        }), A && A.length ? [{
          idx: h,
          item: u,
          matches: A
        }] : [];
      }
      const { children: a, operator: l } = c, f = [];
      for (let d = 0, m = a.length; d < m; d += 1) {
        const A = a[d], E = n(A, u, h);
        if (E.length) f.push(...E);
        else if (l === H.AND) return [];
      }
      return f;
    }, i = this._myIndex.records, r = /* @__PURE__ */ new Map(), o = [];
    return i.forEach(({ $: c, i: u }) => {
      if (w(c)) {
        const h = n(t, c, u);
        h.length && (r.has(u) || (r.set(u, {
          idx: u,
          item: c,
          matches: []
        }), o.push(r.get(u))), h.forEach(({ matches: a }) => {
          r.get(u).matches.push(...a);
        }));
      }
    }), o;
  }
  _searchObjectList(e, { heap: t, ignoreFieldNorm: s } = {}) {
    const n = this._getSearcher(e), i = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: r } = this._myIndex, o = this._normalizedKeys(), c = t ? null : [];
    return r.forEach(({ $: u, i: h }) => {
      if (!w(u)) return;
      const a = [];
      let l = !1, f = !1;
      if (o.forEach((d, m) => {
        const A = this._findMatches({
          key: d,
          value: u[m],
          searcher: n
        });
        A.length ? (a.push(...A), A[0].hasInverse && (f = !0)) : l = !0;
      }), !(f && l) && a.length && (!i || this._coversAllTokens(a))) {
        const d = {
          idx: h,
          item: u,
          matches: a
        };
        t ? (d.score = ie(d.matches, { ignoreFieldNorm: s }), t.insert(d)) : c.push(d);
      }
    }), c;
  }
  _findMatches({ key: e, value: t, searcher: s }) {
    if (!w(t)) return [];
    const n = [];
    if (k(t)) t.forEach(({ v: i, i: r, n: o }) => {
      if (!w(i)) return;
      const c = s.searchIn(i);
      if (c.isMatch) {
        const u = {
          score: c.score,
          key: e,
          value: i,
          idx: r,
          norm: o,
          indices: c.indices,
          hasInverse: c.hasInverse
        };
        c.termCount !== void 0 && (u.matchedMask = c.matchedMask, u.matchedTerms = c.matchedTerms, u.termCount = c.termCount), n.push(u);
      }
    });
    else {
      const { v: i, n: r } = t, o = s.searchIn(i);
      if (o.isMatch) {
        const c = {
          score: o.score,
          key: e,
          value: i,
          norm: r,
          indices: o.indices,
          hasInverse: o.hasInverse
        };
        o.termCount !== void 0 && (c.matchedMask = o.matchedMask, c.matchedTerms = o.matchedTerms, c.termCount = o.termCount), n.push(c);
      }
    }
    return n;
  }
  _coversAllTokens(e) {
    const t = e.length ? e[0].termCount : void 0;
    if (t === void 0) return !0;
    if (t <= 31) {
      let n = 0;
      for (let i = 0; i < e.length; i++) n |= e[i].matchedMask || 0;
      return n === 2 ** t - 1;
    }
    const s = /* @__PURE__ */ new Set();
    for (let n = 0; n < e.length; n++) {
      const i = e[n].matchedTerms;
      if (i) for (const r of i) s.add(r);
    }
    return s.size === t;
  }
};
D.version = "7.5.0";
D.createIndex = Ne;
D.parseIndex = kt;
D.config = g;
D.match = function(e, t, s) {
  if (s && s.useTokenSearch) throw new Error(Ct);
  return K(e, {
    ...g,
    ...s
  }).searchIn(t);
};
D.parseQuery = Le;
fe(Ot);
fe(Gt);
D.use = function(...e) {
  e.forEach((t) => fe(t));
};
var Zt = D;
function es(e) {
  const t = ht(e, { border: 2 });
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(t);
}
function ts(e, t, s) {
  return t ? new Zt(e, {
    includeScore: !0,
    threshold: 0.45,
    ignoreLocation: !0
  }).search(t, { limit: s }).map((i) => i.item) : e.slice(0, s);
}
export {
  ts as fuzzyRank,
  es as pairingQrDataUri
};
