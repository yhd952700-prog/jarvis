var He = Object.defineProperty;
var We = (e, t, s) => t in e ? He(e, t, { enumerable: !0, configurable: !0, writable: !0, value: s }) : e[t] = s;
var x = (e, t, s) => We(e, typeof t != "symbol" ? t + "" : t, s);
var L = /* @__PURE__ */ ((e) => (e[e.Border = -1] = "Border", e[e.Data = 0] = "Data", e[e.Function = 1] = "Function", e[e.Position = 2] = "Position", e[e.Timing = 3] = "Timing", e[e.Alignment = 4] = "Alignment", e))(L || {});
const je = [0, 1], ye = [1, 0], ve = [2, 3], be = [3, 2], Ue = {
  L: je,
  M: ye,
  Q: ve,
  H: be
}, Ke = /^\d*$/, Ge = /^[A-Z0-9 $%*+./:-]*$/, Q = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:", ae = 1, ue = 40, me = 3, Ye = 3, H = 40, Ve = 10, ke = [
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
    x(this, "size");
    // The index of the mask pattern used in this QR Code, which is between 0 and 7 (inclusive).
    // Even if a QR Code is created with automatic masking requested (mask = -1),
    // the resulting object still has a mask value between 0 and 7.
    x(this, "mask");
    // The modules of this QR Code (false = light, true = dark).
    // Immutable after constructor finishes. Accessed through getModule().
    x(this, "modules", []);
    x(this, "types", []);
    if (this.version = t, this.ecc = s, t < ae || t > ue)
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
      for (let a = 0; a < 8; a++) {
        this.applyMask(a), this.drawFormatBits(a);
        const u = this.getPenaltyScore();
        u < c && (i = a, c = u), this.applyMask(a);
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
      this.setFunctionModule(6, n, n % 2 === 0, L.Timing), this.setFunctionModule(n, 6, n % 2 === 0, L.Timing);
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
      this.setFunctionModule(8, r, D(i, r));
    this.setFunctionModule(8, 7, D(i, 6)), this.setFunctionModule(8, 8, D(i, 7)), this.setFunctionModule(7, 8, D(i, 8));
    for (let r = 9; r < 15; r++)
      this.setFunctionModule(14 - r, 8, D(i, r));
    for (let r = 0; r < 8; r++)
      this.setFunctionModule(this.size - 1 - r, 8, D(i, r));
    for (let r = 8; r < 15; r++)
      this.setFunctionModule(8, this.size - 15 + r, D(i, r));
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
      const i = D(s, n), r = this.size - 11 + n % 3, o = Math.floor(n / 3);
      this.setFunctionModule(r, o, i), this.setFunctionModule(o, r, i);
    }
  }
  // Draws a 9*9 finder pattern including the border separator,
  // with the center module at (x, y). Modules can be out of bounds.
  drawFinderPattern(t, s) {
    for (let n = -4; n <= 4; n++)
      for (let i = -4; i <= 4; i++) {
        const r = Math.max(Math.abs(i), Math.abs(n)), o = t + i, c = s + n;
        o >= 0 && o < this.size && c >= 0 && c < this.size && this.setFunctionModule(o, c, r !== 2 && r !== 4, L.Position);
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
          L.Alignment
        );
  }
  // Sets the color of a module and marks it as a function module.
  // Only used by the constructor. Coordinates must be in bounds.
  setFunctionModule(t, s, n, i = L.Function) {
    this.modules[s][t] = n, this.types[s][t] = i;
  }
  /* -- Private helper methods for constructor: Codewords and masking -- */
  // Returns a new byte string representing the given data with the appropriate error correction
  // codewords appended to it, based on this object's version and error correction level.
  addEccAndInterleave(t) {
    const s = this.version, n = this.ecc;
    if (t.length !== j(s, n))
      throw new RangeError("Invalid argument");
    const i = Se[n[0]][s], r = ke[n[0]][s], o = Math.floor(Z(s) / 8), c = i - o % i, a = Math.floor(o / i), u = [], l = it(r);
    for (let g = 0, A = 0; g < i; g++) {
      const f = t.slice(A, A + a - r + (g < c ? 0 : 1));
      A += f.length;
      const h = rt(f, l);
      g < c && f.push(0), u.push(f.concat(h));
    }
    const d = [];
    for (let g = 0; g < u[0].length; g++)
      u.forEach((A, f) => {
        (g !== a - r || f >= c) && d.push(A[g]);
      });
    return d;
  }
  // Draws the given sequence of 8-bit codewords (data and error correction) onto the entire
  // data area of this QR Code. Function modules need to be marked off before this is called.
  drawCodewords(t) {
    if (t.length !== Math.floor(Z(this.version) / 8))
      throw new RangeError("Invalid argument");
    let s = 0;
    for (let n = this.size - 1; n >= 1; n -= 2) {
      n === 6 && (n = 5);
      for (let i = 0; i < this.size; i++)
        for (let r = 0; r < 2; r++) {
          const o = n - r, a = (n + 1 & 2) === 0 ? this.size - 1 - i : i;
          !this.types[a][o] && s < t.length * 8 && (this.modules[a][o] = D(t[s >>> 3], 7 - (s & 7)), s++);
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
      const a = [0, 0, 0, 0, 0, 0, 0];
      for (let u = 0; u < this.size; u++)
        this.modules[r][u] === o ? (c++, c === 5 ? t += me : c > 5 && t++) : (this.finderPenaltyAddHistory(c, a), o || (t += this.finderPenaltyCountPatterns(a) * H), o = this.modules[r][u], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, a) * H;
    }
    for (let r = 0; r < this.size; r++) {
      let o = !1, c = 0;
      const a = [0, 0, 0, 0, 0, 0, 0];
      for (let u = 0; u < this.size; u++)
        this.modules[u][r] === o ? (c++, c === 5 ? t += me : c > 5 && t++) : (this.finderPenaltyAddHistory(c, a), o || (t += this.finderPenaltyCountPatterns(a) * H), o = this.modules[u][r], c = 1);
      t += this.finderPenaltyTerminateAndCount(o, c, a) * H;
    }
    for (let r = 0; r < this.size - 1; r++)
      for (let o = 0; o < this.size - 1; o++) {
        const c = this.modules[r][o];
        c === this.modules[r][o + 1] && c === this.modules[r + 1][o] && c === this.modules[r + 1][o + 1] && (t += Ye);
      }
    let s = 0;
    for (const r of this.modules)
      s = r.reduce((o, c) => o + (c ? 1 : 0), s);
    const n = this.size * this.size, i = Math.ceil(Math.abs(s * 20 - n * 10) / n) - 1;
    return t += i * Ve, t;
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
function I(e, t, s) {
  if (t < 0 || t > 31 || e >>> t)
    throw new RangeError("Value out of range");
  for (let n = t - 1; n >= 0; n--)
    s.push(e >>> n & 1);
}
function D(e, t) {
  return (e >>> t & 1) !== 0;
}
class le {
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
const Qe = [1, 10, 12, 14], Je = [2, 9, 11, 13], Ze = [4, 8, 16, 16];
function De(e, t) {
  return e[Math.floor((t + 7) / 17) + 1];
}
function Ie(e) {
  const t = [];
  for (const s of e)
    I(s, 8, t);
  return new le(Ze, e.length, t);
}
function qe(e) {
  if (!Be(e))
    throw new RangeError("String contains non-numeric characters");
  const t = [];
  for (let s = 0; s < e.length; ) {
    const n = Math.min(e.length - s, 3);
    I(Number.parseInt(e.substring(s, s + n), 10), n * 3 + 1, t), s += n;
  }
  return new le(Qe, e.length, t);
}
function et(e) {
  if (!Ne(e))
    throw new RangeError("String contains unencodable characters in alphanumeric mode");
  const t = [];
  let s;
  for (s = 0; s + 2 <= e.length; s += 2) {
    let n = Q.indexOf(e.charAt(s)) * 45;
    n += Q.indexOf(e.charAt(s + 1)), I(n, 11, t);
  }
  return s < e.length && I(Q.indexOf(e.charAt(s)), 6, t), new le(Je, e.length, t);
}
function tt(e) {
  return e === "" ? [] : Be(e) ? [qe(e)] : Ne(e) ? [et(e)] : [Ie(nt(e))];
}
function Be(e) {
  return Ke.test(e);
}
function Ne(e) {
  return Ge.test(e);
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
function Z(e) {
  if (e < ae || e > ue)
    throw new RangeError("Version number out of range");
  let t = (16 * e + 128) * e + 64;
  if (e >= 2) {
    const s = Math.floor(e / 7) + 2;
    t -= (25 * s - 10) * s - 55, e >= 7 && (t -= 36);
  }
  return t;
}
function j(e, t) {
  return Math.floor(Z(e) / 8) - ke[t[0]][e] * Se[t[0]][e];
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
      t[i] = q(t[i], s), i + 1 < t.length && (t[i] ^= t[i + 1]);
    s = q(s, 2);
  }
  return t;
}
function rt(e, t) {
  const s = t.map((n) => 0);
  for (const n of e) {
    const i = n ^ s.shift();
    s.push(0), t.forEach((r, o) => s[o] ^= q(r, i));
  }
  return s;
}
function q(e, t) {
  if (e >>> 8 || t >>> 8)
    throw new RangeError("Byte out of range");
  let s = 0;
  for (let n = 7; n >= 0; n--)
    s = s << 1 ^ (s >>> 7) * 285, s ^= (t >>> n & 1) * e;
  return s;
}
function ot(e, t, s = 1, n = 40, i = -1, r = !0) {
  if (!(ae <= s && s <= n && n <= ue) || i < -1 || i > 7)
    throw new RangeError("Invalid value");
  let o, c;
  for (o = s; ; o++) {
    const d = j(o, t) * 8, g = st(e, o);
    if (g <= d) {
      c = g;
      break;
    }
    if (o >= n)
      throw new RangeError("Data too long");
  }
  for (const d of [ye, ve, be])
    r && c <= j(o, d) * 8 && (t = d);
  const a = [];
  for (const d of e) {
    I(d.mode[0], 4, a), I(d.numChars, De(d.mode, o), a);
    for (const g of d.getData())
      a.push(g);
  }
  const u = j(o, t) * 8;
  I(0, Math.min(4, u - a.length), a), I(0, (8 - a.length % 8) % 8, a);
  for (let d = 236; a.length < u; d ^= 253)
    I(d, 8, a);
  const l = Array.from({ length: Math.ceil(a.length / 8) }, () => 0);
  return a.forEach((d, g) => l[g >>> 3] |= d << 7 - (g & 7)), new Xe(o, t, l, i);
}
function ct(e, t) {
  var d;
  const {
    ecc: s = "L",
    boostEcc: n = !1,
    minVersion: i = 1,
    maxVersion: r = 40,
    maskPattern: o = -1,
    border: c = 1
  } = t || {}, a = typeof e == "string" ? tt(e) : Array.isArray(e) ? [Ie(e)] : void 0;
  if (!a)
    throw new Error(`uqr only supports encoding string and binary data, but got: ${typeof e}`);
  const u = ot(
    a,
    Ue[s],
    i,
    r,
    o,
    n
  ), l = at({
    version: u.version,
    maskPattern: u.mask,
    size: u.size,
    data: u.modules,
    types: u.types
  }, c);
  return t != null && t.invert && (l.data = l.data.map((g) => g.map((A) => !A))), (d = t == null ? void 0 : t.onEncoded) == null || d.call(t, l), l;
}
function at(e, t = 1) {
  if (!t)
    return e;
  const { size: s } = e, n = s + t * 2;
  e.size = n, e.data.forEach((r) => {
    for (let o = 0; o < t; o++)
      r.unshift(!1), r.push(!1);
  });
  for (let r = 0; r < t; r++)
    e.data.unshift(Array.from({ length: n }, (o) => !1)), e.data.push(Array.from({ length: n }, (o) => !1));
  const i = L.Border;
  e.types.forEach((r) => {
    for (let o = 0; o < t; o++)
      r.unshift(i), r.push(i);
  });
  for (let r = 0; r < t; r++)
    e.types.unshift(Array.from({ length: n }, (o) => i)), e.types.push(Array.from({ length: n }, (o) => i));
  return e;
}
function Ae(e) {
  return e.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function ut(e, t = {}) {
  const s = ct(e, t), {
    pixelSize: n = 10,
    whiteColor: i = "white",
    blackColor: r = "black"
  } = t, o = s.size * n, c = s.size * n;
  let a = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${c} ${o}">`;
  const u = [];
  for (let l = 0; l < s.size; l++)
    for (let d = 0; d < s.size; d++) {
      const g = d * n, A = l * n;
      s.data[l][d] && u.push(`M${g},${A}h${n}v${n}h-${n}z`);
    }
  return a += `<rect fill="${Ae(i)}" width="${c}" height="${o}"/>`, a += `<path fill="${Ae(r)}" d="${u.join("")}"/>`, a += "</svg>", a;
}
function B(e) {
  return Array.isArray ? Array.isArray(e) : Le(e) === "[object Array]";
}
function lt(e) {
  if (typeof e == "string") return e;
  if (typeof e == "bigint") return e.toString();
  const t = e + "";
  return t == "0" && 1 / e == -1 / 0 ? "-0" : t;
}
function ee(e) {
  return e == null ? "" : lt(e);
}
function y(e) {
  return typeof e == "string";
}
function U(e) {
  return typeof e == "number";
}
function ht(e) {
  return e === !0 || e === !1 || ft(e) && Le(e) == "[object Boolean]";
}
function Re(e) {
  return typeof e == "object";
}
function ft(e) {
  return Re(e) && e !== null;
}
function k(e) {
  return e != null;
}
function W(e) {
  return !e.trim().length;
}
function Le(e) {
  return e == null ? e === void 0 ? "[object Undefined]" : "[object Null]" : Object.prototype.toString.call(e);
}
const dt = "Incorrect 'index' type", te = "Invalid doc index: must be a non-negative integer within the bounds of the docs array", gt = (e) => `Invalid value for key ${e}`, mt = (e) => `Pattern length exceeds max of ${e}.`, At = (e) => `Missing ${e} property in key`, pt = (e) => `Property 'weight' in key '${e}' must be a positive integer`, wt = "Fuse.match does not support useTokenSearch: token search requires corpus-level statistics (df, fieldCount) that a one-off string comparison does not have. Use new Fuse(...).search(...) instead.", pe = Object.prototype.hasOwnProperty;
var Mt = class {
  constructor(e) {
    this._keys = [], this._keyMap = {};
    let t = 0;
    e.forEach((s) => {
      const n = Te(s);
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
function Te(e) {
  let t = null, s = null, n = null, i = 1, r = null;
  if (y(e) || B(e))
    n = e, t = we(e), s = K(e);
  else {
    if (!pe.call(e, "name")) throw new Error(At("name"));
    const o = e.name;
    if (n = o, pe.call(e, "weight") && e.weight !== void 0 && (i = e.weight, i <= 0))
      throw new Error(pt(K(o)));
    t = we(o), s = K(o), r = e.getFn ?? null;
  }
  return {
    path: t,
    id: s,
    weight: i,
    src: n,
    getFn: r
  };
}
function we(e) {
  return B(e) ? e : e.split(".");
}
function K(e) {
  return B(e) ? e.join(".") : e;
}
function Ct(e, t) {
  const s = [];
  let n = !1;
  const i = (r, o, c, a) => {
    if (k(r))
      if (!o[c]) s.push(a !== void 0 ? {
        v: r,
        i: a
      } : r);
      else {
        const u = r[o[c]];
        if (!k(u)) return;
        if (c === o.length - 1 && (y(u) || U(u) || ht(u) || typeof u == "bigint")) s.push(a !== void 0 ? {
          v: ee(u),
          i: a
        } : ee(u));
        else if (B(u)) {
          n = !0;
          for (let l = 0, d = u.length; l < d; l += 1) i(u[l], o, c + 1, l);
        } else o.length && i(u, o, c + 1, a);
      }
  };
  return i(e, y(t) ? t.split(".") : t, 0), n ? s : s[0];
}
const Et = {
  includeMatches: !1,
  findAllMatches: !1,
  minMatchCharLength: 1
}, Ft = {
  isCaseSensitive: !1,
  ignoreDiacritics: !1,
  includeScore: !1,
  keys: [],
  shouldSort: !0,
  sortFn: (e, t) => e.score === t.score ? e.idx < t.idx ? -1 : 1 : e.score < t.score ? -1 : 1
}, _t = {
  location: 0,
  threshold: 0.6,
  distance: 100
}, yt = {
  useExtendedSearch: !1,
  useTokenSearch: !1,
  tokenize: void 0,
  tokenMatch: "any",
  getFn: Ct,
  ignoreLocation: !1,
  ignoreFieldNorm: !1,
  fieldNormWeight: 1
}, p = Object.freeze({
  ...Ft,
  ...Et,
  ..._t,
  ...yt
});
function vt(e) {
  return e >= 9 && e <= 13 || e === 32 || e === 160;
}
function bt(e = 1, t = 3) {
  const s = /* @__PURE__ */ new Map(), n = Math.pow(10, t);
  return {
    get(i) {
      let r = 0, o = !1;
      for (let a = 0; a < i.length; a++) vt(i.charCodeAt(a)) ? o = !1 : o || (r++, o = !0);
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
  constructor({ getFn: e = p.getFn, fieldNormWeight: t = p.fieldNormWeight } = {}) {
    this.norm = bt(t, 3), this.getFn = e, this.isCreated = !1, this.docs = [], this.keys = [], this._keysMap = {}, this.setIndexRecords();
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
    if (y(this.docs[0])) for (let s = 0; s < e; s++) {
      const n = this._createStringRecord(this.docs[s], s);
      n && (this.records[t++] = n);
    }
    else for (let s = 0; s < e; s++) this.records[t++] = this._createObjectRecord(this.docs[s], s);
    this.records.length = t, this.norm.clear();
  }
  add(e, t) {
    if (!Number.isInteger(t) || t < 0) throw new Error(te);
    if (y(e)) {
      const n = this._createStringRecord(e, t);
      return n && this.records.push(n), n;
    }
    const s = this._createObjectRecord(e, t);
    return this.records.push(s), s;
  }
  removeAt(e) {
    if (!Number.isInteger(e) || e < 0) throw new Error(te);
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
    return !k(e) || W(e) ? null : {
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
      if (k(o)) {
        if (B(o)) {
          const c = [];
          for (let a = 0, u = o.length; a < u; a += 1) {
            const l = o[a];
            if (k(l)) {
              if (y(l)) {
                if (!W(l)) {
                  const d = {
                    v: l,
                    i: a,
                    n: this.norm.get(l)
                  };
                  c.push(d);
                }
              } else if (k(l.v)) {
                const d = y(l.v) ? l.v : ee(l.v);
                if (!W(d)) {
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
          s.$[n] = c;
        } else if (y(o) && !W(o)) {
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
function ze(e, t, { getFn: s = p.getFn, fieldNormWeight: n = p.fieldNormWeight } = {}) {
  const i = new he({
    getFn: s,
    fieldNormWeight: n
  });
  return i.setKeys(e.map(Te)), i.setSources(t), i.create(), i;
}
function kt(e, { getFn: t = p.getFn, fieldNormWeight: s = p.fieldNormWeight } = {}) {
  const { keys: n, records: i } = e, r = new he({
    getFn: t,
    fieldNormWeight: s
  });
  return r.setKeys(n), r.setIndexRecords(i), r;
}
function St(e = [], t = p.minMatchCharLength) {
  const s = [];
  let n = -1, i = -1, r = 0;
  for (let o = e.length; r < o; r += 1) {
    const c = e[r];
    c && n === -1 ? n = r : !c && n !== -1 && (i = r - 1, i - n + 1 >= t && s.push([n, i]), n = -1);
  }
  return e[r - 1] && r - n >= t && s.push([n, r - 1]), s;
}
function Dt(e, t, s, { location: n = p.location, distance: i = p.distance, threshold: r = p.threshold, findAllMatches: o = p.findAllMatches, minMatchCharLength: c = p.minMatchCharLength, includeMatches: a = p.includeMatches, ignoreLocation: u = p.ignoreLocation } = {}) {
  if (t.length > 32) throw new Error(mt(32));
  const l = t.length, d = e.length, g = Math.max(0, Math.min(n, d));
  let A = r, f = g;
  const h = (E, F) => {
    const v = E / l;
    if (u) return v;
    const P = Math.abs(g - F);
    return i ? v + P / i : P ? 1 : v;
  }, m = c > 1 || a, w = m ? Array(d) : [];
  let M;
  for (; (M = e.indexOf(t, f)) > -1; ) {
    const E = h(0, M);
    if (A = Math.min(E, A), f = M + l, m) {
      let F = 0;
      for (; F < l; )
        w[M + F] = 1, F += 1;
    }
  }
  f = -1;
  let C = [], _ = 1, b = 0, R = l + d;
  const $ = 1 << l - 1;
  for (let E = 0; E < l; E += 1) {
    let F = 0, v = R;
    for (; F < v; )
      h(E, g + v) <= A ? F = v : R = v, v = Math.floor((R - F) / 2 + F);
    R = v;
    let P = Math.max(1, g - v + 1);
    const V = o ? d : Math.min(g + v, d) + l, z = Array(V + 2);
    z[V + 1] = (1 << E) - 1;
    for (let S = V; S >= P; S -= 1) {
      const X = S - 1, $e = s[e[X]];
      if (z[S] = (z[S + 1] << 1 | 1) & $e, E && (z[S] |= (C[S + 1] | C[S]) << 1 | 1 | C[S + 1]), z[S] & $ && (_ = h(E, X), _ <= A)) {
        if (A = _, f = X, b = E, f <= g) break;
        P = Math.max(1, 2 * g - f);
      }
    }
    if (h(E + 1, g) > A) break;
    C = z;
  }
  if (m && f >= 0) {
    const E = Math.min(d - 1, f + l - 1 + b);
    for (let F = f; F <= E; F += 1) s[e[F]] && (w[F] = 1);
  }
  const T = {
    isMatch: f >= 0,
    score: Math.max(1e-3, _)
  };
  if (m) {
    const E = St(w, c);
    E.length ? a && (T.indices = E) : T.isMatch = !1;
  }
  return T;
}
function It(e) {
  const t = {};
  for (let s = 0, n = e.length; s < n; s += 1) {
    const i = e.charAt(s);
    t[i] = (t[i] || 0) | 1 << n - s - 1;
  }
  return t;
}
function fe(e) {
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
}, Bt = new RegExp("[" + Object.keys(Pe).join("") + "]", "g"), O = typeof String.prototype.normalize == "function" ? (e) => e.normalize("NFD").replace(/[\u0300-\u036F\u0483-\u0489\u0591-\u05BD\u05BF\u05C1\u05C2\u05C4\u05C5\u05C7\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED\u0711\u0730-\u074A\u07A6-\u07B0\u07EB-\u07F3\u07FD\u0816-\u0819\u081B-\u0823\u0825-\u0827\u0829-\u082D\u0859-\u085B\u08D3-\u08E1\u08E3-\u0903\u093A-\u093C\u093E-\u094F\u0951-\u0957\u0962\u0963\u0981-\u0983\u09BC\u09BE-\u09C4\u09C7\u09C8\u09CB-\u09CD\u09D7\u09E2\u09E3\u09FE\u0A01-\u0A03\u0A3C\u0A3E-\u0A42\u0A47\u0A48\u0A4B-\u0A4D\u0A51\u0A70\u0A71\u0A75\u0A81-\u0A83\u0ABC\u0ABE-\u0AC5\u0AC7-\u0AC9\u0ACB-\u0ACD\u0AE2\u0AE3\u0AFA-\u0AFF\u0B01-\u0B03\u0B3C\u0B3E-\u0B44\u0B47\u0B48\u0B4B-\u0B4D\u0B56\u0B57\u0B62\u0B63\u0B82\u0BBE-\u0BC2\u0BC6-\u0BC8\u0BCA-\u0BCD\u0BD7\u0C00-\u0C04\u0C3E-\u0C44\u0C46-\u0C48\u0C4A-\u0C4D\u0C55\u0C56\u0C62\u0C63\u0C81-\u0C83\u0CBC\u0CBE-\u0CC4\u0CC6-\u0CC8\u0CCA-\u0CCD\u0CD5\u0CD6\u0CE2\u0CE3\u0D00-\u0D03\u0D3B\u0D3C\u0D3E-\u0D44\u0D46-\u0D48\u0D4A-\u0D4D\u0D57\u0D62\u0D63\u0D82\u0D83\u0DCA\u0DCF-\u0DD4\u0DD6\u0DD8-\u0DDF\u0DF2\u0DF3\u0E31\u0E34-\u0E3A\u0E47-\u0E4E\u0EB1\u0EB4-\u0EB9\u0EBB\u0EBC\u0EC8-\u0ECD\u0F18\u0F19\u0F35\u0F37\u0F39\u0F3E\u0F3F\u0F71-\u0F84\u0F86\u0F87\u0F8D-\u0F97\u0F99-\u0FBC\u0FC6\u102B-\u103E\u1056-\u1059\u105E-\u1060\u1062-\u1064\u1067-\u106D\u1071-\u1074\u1082-\u108D\u108F\u109A-\u109D\u135D-\u135F\u1712-\u1714\u1732-\u1734\u1752\u1753\u1772\u1773\u17B4-\u17D3\u17DD\u180B-\u180D\u1885\u1886\u18A9\u1920-\u192B\u1930-\u193B\u1A17-\u1A1B\u1A55-\u1A5E\u1A60-\u1A7C\u1A7F\u1AB0-\u1ABE\u1B00-\u1B04\u1B34-\u1B44\u1B6B-\u1B73\u1B80-\u1B82\u1BA1-\u1BAD\u1BE6-\u1BF3\u1C24-\u1C37\u1CD0-\u1CD2\u1CD4-\u1CE8\u1CED\u1CF2-\u1CF4\u1CF7-\u1CF9\u1DC0-\u1DF9\u1DFB-\u1DFF\u20D0-\u20F0\u2CEF-\u2CF1\u2D7F\u2DE0-\u2DFF\u302A-\u302F\u3099\u309A\uA66F-\uA672\uA674-\uA67D\uA69E\uA69F\uA6F0\uA6F1\uA802\uA806\uA80B\uA823-\uA827\uA880\uA881\uA8B4-\uA8C5\uA8E0-\uA8F1\uA8FF\uA926-\uA92D\uA947-\uA953\uA980-\uA983\uA9B3-\uA9C0\uA9E5\uAA29-\uAA36\uAA43\uAA4C\uAA4D\uAA7B-\uAA7D\uAAB0\uAAB2-\uAAB4\uAAB7\uAAB8\uAABE\uAABF\uAAC1\uAAEB-\uAAEF\uAAF5\uAAF6\uABE3-\uABEA\uABEC\uABED\uFB1E\uFE00-\uFE0F\uFE20-\uFE2F]/g, "").replace(Bt, (t) => Pe[t]) : (e) => e;
var de = class {
  constructor(e, { location: t = p.location, threshold: s = p.threshold, distance: n = p.distance, includeMatches: i = p.includeMatches, findAllMatches: r = p.findAllMatches, minMatchCharLength: o = p.minMatchCharLength, isCaseSensitive: c = p.isCaseSensitive, ignoreDiacritics: a = p.ignoreDiacritics, ignoreLocation: u = p.ignoreLocation } = {}) {
    if (this.options = {
      location: t,
      threshold: s,
      distance: n,
      includeMatches: i,
      findAllMatches: r,
      minMatchCharLength: o,
      isCaseSensitive: c,
      ignoreDiacritics: a,
      ignoreLocation: u
    }, e = c ? e : e.toLowerCase(), e = a ? O(e) : e, this.pattern = e, this.chunks = [], !this.pattern.length) return;
    const l = (g, A) => {
      this.chunks.push({
        pattern: g,
        alphabet: It(g),
        startIndex: A
      });
    }, d = this.pattern.length;
    if (d > 32) {
      let g = 0;
      const A = d % 32, f = d - A;
      for (; g < f; )
        l(this.pattern.substr(g, 32), g), g += 32;
      if (A) {
        const h = d - 32;
        l(this.pattern.substr(h), h);
      }
    } else l(this.pattern, 0);
  }
  searchIn(e) {
    const { isCaseSensitive: t, ignoreDiacritics: s, includeMatches: n } = this.options;
    if (e = t ? e : e.toLowerCase(), e = s ? O(e) : e, this.pattern === e) {
      if (e.length < this.options.minMatchCharLength) return {
        isMatch: !1,
        score: 1
      };
      const f = {
        isMatch: !0,
        score: 0
      };
      return n && (f.indices = [[0, e.length - 1]]), f;
    }
    const { location: i, distance: r, threshold: o, findAllMatches: c, minMatchCharLength: a, ignoreLocation: u } = this.options, l = [];
    let d = 0, g = !1;
    this.chunks.forEach(({ pattern: f, alphabet: h, startIndex: m }) => {
      const { isMatch: w, score: M, indices: C } = Dt(e, f, h, {
        location: i + m,
        distance: r,
        threshold: o,
        findAllMatches: c,
        minMatchCharLength: a,
        includeMatches: n,
        ignoreLocation: u
      });
      w && (g = !0), d += M, w && C && l.push(...C);
    });
    const A = {
      isMatch: g,
      score: g ? d / this.chunks.length : 1
    };
    return g && n && (A.indices = fe(l)), A;
  }
};
const Nt = /* @__PURE__ */ new Set(["fuzzy", "include"]);
function Rt(e) {
  return e.startsWith("inverse");
}
const se = [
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
      const s = new de(e, {
        location: t.location ?? p.location,
        threshold: t.threshold ?? p.threshold,
        distance: t.distance ?? p.distance,
        includeMatches: t.includeMatches ?? p.includeMatches,
        findAllMatches: t.findAllMatches ?? p.findAllMatches,
        minMatchCharLength: t.minMatchCharLength ?? p.minMatchCharLength,
        isCaseSensitive: t.isCaseSensitive ?? p.isCaseSensitive,
        ignoreDiacritics: t.ignoreDiacritics ?? p.ignoreDiacritics,
        ignoreLocation: t.ignoreLocation ?? p.ignoreLocation
      });
      return {
        type: "fuzzy",
        search(n) {
          return s.searchIn(n);
        }
      };
    }
  }
], Me = se.length, Lt = "\0", Tt = "|";
function zt(e) {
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
function Ce(e, t) {
  const s = e.match(t);
  return s ? s[1] : null;
}
function Pt(e, t = {}) {
  return e.replace(/\\\|/g, Lt).split(Tt).map((s) => {
    const n = zt(s.replace(/\u0000/g, "|").trim()).filter((r) => r && !!r.trim()), i = [];
    for (let r = 0, o = n.length; r < o; r += 1) {
      const c = n[r];
      let a = !1, u = -1;
      for (; !a && ++u < Me; ) {
        const l = se[u], d = Ce(c, l.multiRegex);
        d && (i.push(l.create(d, t)), a = !0);
      }
      if (!a)
        for (u = -1; ++u < Me; ) {
          const l = se[u], d = Ce(c, l.singleRegex);
          if (d) {
            i.push(l.create(d, t));
            break;
          }
        }
    }
    return i;
  });
}
var xt = class {
  constructor(e, { isCaseSensitive: t = p.isCaseSensitive, ignoreDiacritics: s = p.ignoreDiacritics, includeMatches: n = p.includeMatches, minMatchCharLength: i = p.minMatchCharLength, ignoreLocation: r = p.ignoreLocation, findAllMatches: o = p.findAllMatches, location: c = p.location, threshold: a = p.threshold, distance: u = p.distance } = {}) {
    this.query = null, this.options = {
      isCaseSensitive: t,
      ignoreDiacritics: s,
      includeMatches: n,
      minMatchCharLength: i,
      findAllMatches: o,
      ignoreLocation: r,
      location: c,
      threshold: a,
      distance: u
    }, e = t ? e : e.toLowerCase(), e = s ? O(e) : e, this.pattern = e, this.query = Pt(this.pattern, this.options);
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
    e = n ? e : e.toLowerCase(), e = i ? O(e) : e;
    let r = 0;
    const o = [];
    let c = 0, a = !1;
    for (let u = 0, l = t.length; u < l; u += 1) {
      const d = t[u];
      o.length = 0, r = 0, a = !1;
      for (let g = 0, A = d.length; g < A; g += 1) {
        const f = d[g], { isMatch: h, indices: m, score: w } = f.search(e);
        if (h)
          r += 1, c += w, Rt(f.type) && (a = !0), s && (Nt.has(f.type) ? o.push(...m) : o.push(m));
        else {
          c = 0, r = 0, o.length = 0, a = !1;
          break;
        }
      }
      if (r) {
        const g = {
          isMatch: !0,
          score: c / r
        };
        return a && (g.hasInverse = !0), s && (g.indices = fe(o)), g;
      }
    }
    return {
      isMatch: !1,
      score: 1
    };
  }
};
const ne = [];
function ge(...e) {
  ne.push(...e);
}
function G(e, t) {
  for (let s = 0, n = ne.length; s < n; s += 1) {
    const i = ne[s];
    if (i.condition(e, t)) return new i(e, t);
  }
  return new de(e, t);
}
const Y = {
  AND: "$and",
  OR: "$or"
}, ie = {
  PATH: "$path",
  PATTERN: "$val"
}, re = (e) => !!(e[Y.AND] || e[Y.OR]), Ot = (e) => !!e[ie.PATH], $t = (e) => !B(e) && Re(e) && !re(e), Ee = (e) => ({ [Y.AND]: Object.keys(e).map((t) => ({ [t]: e[t] })) });
function xe(e, t, { auto: s = !0 } = {}) {
  const n = (i) => {
    if (y(i)) {
      const a = {
        keyId: null,
        pattern: i
      };
      return s && (a.searcher = G(i, t)), a;
    }
    const r = Object.keys(i), o = Ot(i);
    if (!o && r.length > 1 && !re(i)) return n(Ee(i));
    if ($t(i)) {
      const a = o ? i[ie.PATH] : r[0], u = o ? i[ie.PATTERN] : i[a];
      if (!y(u)) throw new Error(gt(a));
      const l = {
        keyId: K(a),
        pattern: u
      };
      return s && (l.searcher = G(u, t)), l;
    }
    const c = {
      children: [],
      operator: r[0]
    };
    return r.forEach((a) => {
      const u = i[a];
      B(u) && u.forEach((l) => {
        c.children.push(n(l));
      });
    }), c;
  };
  return re(e) || (e = Ee(e)), n(e);
}
function oe(e, { ignoreFieldNorm: t = p.ignoreFieldNorm }) {
  let s = 1;
  return e.forEach(({ key: n, norm: i, score: r }) => {
    const o = n ? n.weight : null;
    s *= Math.pow(r === 0 && o ? Number.EPSILON : r, (o || 1) * (t ? 1 : i));
  }), s;
}
function Ht(e, { ignoreFieldNorm: t = p.ignoreFieldNorm }) {
  e.forEach((s) => {
    s.score = oe(s.matches, { ignoreFieldNorm: t });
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
function jt(e) {
  const t = [];
  return e.matches.forEach((s) => {
    if (!k(s.indices) || !s.indices.length) return;
    const n = {
      indices: s.indices,
      value: s.value
    };
    s.key && (n.key = s.key.id), s.idx > -1 && (n.refIndex = s.idx), t.push(n);
  }), t;
}
function Ut(e, t, { includeMatches: s = p.includeMatches, includeScore: n = p.includeScore } = {}) {
  return e.map((i) => {
    const { idx: r } = i, o = {
      item: t[r],
      refIndex: r
    };
    return s && (o.matches = jt(i)), n && (o.score = i.score), o;
  });
}
const Kt = /[\p{L}\p{M}\p{N}_]+/gu, Fe = /* @__PURE__ */ new WeakSet();
function Gt(e) {
  Fe.has(e) || (Fe.add(e), console.warn(`[Fuse] tokenize regex ${e} lacks the global flag; only the first match per text will be returned. Add the 'g' flag.`));
}
function Yt(e) {
  if (typeof e == "function") {
    let t = !1;
    return (s) => {
      const n = e(s);
      if (!t && (t = !0, !Array.isArray(n) || n.some((i) => typeof i != "string")))
        throw new Error(`[Fuse] tokenize function must return string[]; received ${Array.isArray(n) ? "array containing non-strings" : typeof n}.`);
      return n;
    };
  }
  return e instanceof RegExp ? (e.global || Gt(e), (t) => t.match(e) || []) : (t) => t.match(Kt) || [];
}
function ce({ isCaseSensitive: e = !1, ignoreDiacritics: t = !1, tokenize: s } = {}) {
  const n = Yt(s);
  return { tokenize(i) {
    return e || (i = i.toLowerCase()), t && (i = O(i)), n(i);
  } };
}
var Vt = class {
  static condition(e, t) {
    return t.useTokenSearch;
  }
  constructor(e, t) {
    this.options = t, this.analyzer = ce({
      isCaseSensitive: t.isCaseSensitive,
      ignoreDiacritics: t.ignoreDiacritics,
      tokenize: t.tokenize
    });
    const s = this.analyzer.tokenize(e), { df: n, fieldCount: i } = t._invertedIndex;
    this.termSearchers = [], this.idfWeights = [];
    for (const r of s) {
      this.termSearchers.push(new de(r, {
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
    for (let u = 0; u < this.termSearchers.length; u++) {
      const l = this.termSearchers[u].searchIn(e), d = this.idfWeights[u];
      n += d, l.isMatch && (i++, s += d * (1 - l.score), l.indices && t.push(...l.indices), this.combineAll && (this.useMask ? r |= 1 << u : o.add(u)));
    }
    if (i === 0) return {
      isMatch: !1,
      score: 1
    };
    const c = n > 0 ? 1 - s / n : 0, a = {
      isMatch: !0,
      score: Math.max(1e-3, c)
    };
    return this.options.includeMatches && t.length && (a.indices = fe(t)), this.combineAll && (this.useMask ? a.matchedMask = r : a.matchedTerms = o, a.termCount = this.numTerms), a;
  }
};
function J(e, t, s, n) {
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
    J(e, r, i, n);
    return;
  }
  if (o)
    for (let c = 0; c < s; c++) {
      const a = o[c];
      if (a)
        if (Array.isArray(a)) for (const u of a) J(e, u.v, i, n);
        else J(e, a.v, i, n);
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
function Qt(e, t, s, n) {
  Oe(e, t, s, n);
}
function Jt(e, t) {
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
  const s = Array.from(new Set(t)).sort((c, a) => c - a);
  for (const c of s) Jt(e, c);
  const n = (c) => {
    let a = 0, u = s.length;
    for (; a < u; ) {
      const l = a + u >>> 1;
      s[l] < c ? a = l + 1 : u = l;
    }
    return c - a;
  }, i = s[0], r = /* @__PURE__ */ new Map();
  for (const [c, a] of e.docFieldCount) r.set(c > i ? n(c) : c, a);
  e.docFieldCount = r;
  const o = /* @__PURE__ */ new Map();
  for (const [c, a] of e.docTermFieldHits) o.set(c > i ? n(c) : c, a);
  e.docTermFieldHits = o;
}
var N = class {
  constructor(e, t, s) {
    this.options = {
      ...p,
      ...t
    }, this.options.useExtendedSearch, this.options.useTokenSearch, this._keyStore = new Mt(this.options.keys), this._docs = e, this._myIndex = null, this._invertedIndex = null, this.setCollection(e, s), this._lastQuery = null, this._lastSearcher = null;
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
    if (this._docs = e, t && !(t instanceof he)) throw new Error(dt);
    if (this._myIndex = t || ze(this.options.keys, this._docs, {
      getFn: this.options.getFn,
      fieldNormWeight: this.options.fieldNormWeight
    }), this.options.useTokenSearch) {
      const s = ce({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      this._invertedIndex = Xt(this._myIndex.records, this._myIndex.keys.length, s);
    }
    this._invalidateSearcherCache();
  }
  add(e) {
    if (!k(e)) return;
    this._docs.push(e);
    const t = this._myIndex.add(e, this._docs.length - 1);
    if (this._invertedIndex && t) {
      const s = ce({
        isCaseSensitive: this.options.isCaseSensitive,
        ignoreDiacritics: this.options.ignoreDiacritics,
        tokenize: this.options.tokenize
      });
      Qt(this._invertedIndex, t, this._myIndex.keys.length, s);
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
    if (!Number.isInteger(e) || e < 0 || e >= this._docs.length) throw new Error(te);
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
    if (y(e) && !e.trim()) {
      let g = this._docs.map((A, f) => ({
        item: A,
        refIndex: f
      }));
      return U(s) && s > -1 && (g = g.slice(0, s)), g;
    }
    const a = r && U(s) && s > 0 && y(e), u = o, l = (g, A) => u(g, A) || g.idx - A.idx;
    let d;
    if (a) {
      const g = new Wt(s, l);
      y(this._docs[0]) ? this._searchStringList(e, {
        heap: g,
        ignoreFieldNorm: c
      }) : this._searchObjectList(e, {
        heap: g,
        ignoreFieldNorm: c
      }), d = g.extractSorted();
    } else
      d = y(e) ? y(this._docs[0]) ? this._searchStringList(e) : this._searchObjectList(e) : this._searchLogical(e), Ht(d, { ignoreFieldNorm: c }), r && d.sort(y(e) ? l : u), U(s) && s > -1 && (d = d.slice(0, s));
    return Ut(d, this._docs, {
      includeMatches: n,
      includeScore: i
    });
  }
  _searchStringList(e, { heap: t, ignoreFieldNorm: s } = {}) {
    const n = this._getSearcher(e), i = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: r } = this._myIndex, o = t ? null : [];
    return r.forEach(({ v: c, i: a, n: u }) => {
      if (!k(c)) return;
      const l = n.searchIn(c);
      if (l.isMatch) {
        const d = {
          score: l.score,
          value: c,
          norm: u,
          indices: l.indices
        };
        i && (d.matchedMask = l.matchedMask, d.matchedTerms = l.matchedTerms, d.termCount = l.termCount);
        const g = [d];
        if (!i || this._coversAllTokens(g)) {
          const A = {
            item: c,
            idx: a,
            matches: g
          };
          t ? (A.score = oe(A.matches, { ignoreFieldNorm: s }), t.insert(A)) : o.push(A);
        }
      }
    }), o;
  }
  _searchLogical(e) {
    const t = xe(e, this.options), s = this._normalizedKeys(), n = (c, a, u) => {
      if (!("children" in c)) {
        const { keyId: A, searcher: f } = c;
        let h;
        return A === null ? (h = [], s.forEach((m, w) => {
          h.push(...this._findMatches({
            key: m,
            value: a[w],
            searcher: f
          }));
        })) : h = this._findMatches({
          key: this._keyStore.get(A),
          value: this._myIndex.getValueForItemAtKeyId(a, A),
          searcher: f
        }), h && h.length ? [{
          idx: u,
          item: a,
          matches: h
        }] : [];
      }
      const { children: l, operator: d } = c, g = [];
      for (let A = 0, f = l.length; A < f; A += 1) {
        const h = l[A], m = n(h, a, u);
        if (m.length) g.push(...m);
        else if (d === Y.AND) return [];
      }
      return g;
    }, i = this._myIndex.records, r = /* @__PURE__ */ new Map(), o = [];
    return i.forEach(({ $: c, i: a }) => {
      if (k(c)) {
        const u = n(t, c, a);
        u.length && (r.has(a) || (r.set(a, {
          idx: a,
          item: c,
          matches: []
        }), o.push(r.get(a))), u.forEach(({ matches: l }) => {
          r.get(a).matches.push(...l);
        }));
      }
    }), o;
  }
  _searchObjectList(e, { heap: t, ignoreFieldNorm: s } = {}) {
    const n = this._getSearcher(e), i = this.options.useTokenSearch && this.options.tokenMatch === "all", { records: r } = this._myIndex, o = this._normalizedKeys(), c = t ? null : [];
    return r.forEach(({ $: a, i: u }) => {
      if (!k(a)) return;
      const l = [];
      let d = !1, g = !1;
      if (o.forEach((A, f) => {
        const h = this._findMatches({
          key: A,
          value: a[f],
          searcher: n
        });
        h.length ? (l.push(...h), h[0].hasInverse && (g = !0)) : d = !0;
      }), !(g && d) && l.length && (!i || this._coversAllTokens(l))) {
        const A = {
          idx: u,
          item: a,
          matches: l
        };
        t ? (A.score = oe(A.matches, { ignoreFieldNorm: s }), t.insert(A)) : c.push(A);
      }
    }), c;
  }
  _findMatches({ key: e, value: t, searcher: s }) {
    if (!k(t)) return [];
    const n = [];
    if (B(t)) t.forEach(({ v: i, i: r, n: o }) => {
      if (!k(i)) return;
      const c = s.searchIn(i);
      if (c.isMatch) {
        const a = {
          score: c.score,
          key: e,
          value: i,
          idx: r,
          norm: o,
          indices: c.indices,
          hasInverse: c.hasInverse
        };
        c.termCount !== void 0 && (a.matchedMask = c.matchedMask, a.matchedTerms = c.matchedTerms, a.termCount = c.termCount), n.push(a);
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
N.version = "7.5.0";
N.createIndex = ze;
N.parseIndex = kt;
N.config = p;
N.match = function(e, t, s) {
  if (s && s.useTokenSearch) throw new Error(wt);
  return G(e, {
    ...p,
    ...s
  }).searchIn(t);
};
N.parseQuery = xe;
ge(xt);
ge(Vt);
N.use = function(...e) {
  e.forEach((t) => ge(t));
};
var Zt = N;
function qt(e) {
  const t = e.split(/\n/), s = [];
  let n = 0;
  function i(f) {
    return /^diff --git /.test(f);
  }
  function r(f) {
    return i(f) || /^Index:\s/.test(f) || /^diff(?: -r \w+)+\s/.test(f);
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
    h.hunks = [], s.push(h);
    let m = !1;
    for (; n < t.length; ) {
      const w = t[n];
      if (o(w) || c(w))
        break;
      if (i(w)) {
        if (m)
          return;
        m = !0, h.isGit = !0;
        const M = u(w);
        for (M && (h.oldFileName = M.oldFileName, h.newFileName = M.newFileName), n++; n < t.length; ) {
          const C = t[n];
          if (o(C) || c(C) || r(C))
            break;
          const _ = /^rename from (.*)/.exec(C);
          _ && (h.oldFileName = "a/" + l(_[1]), h.isRename = !0);
          const b = /^rename to (.*)/.exec(C);
          b && (h.newFileName = "b/" + l(b[1]), h.isRename = !0);
          const R = /^copy from (.*)/.exec(C);
          R && (h.oldFileName = "a/" + l(R[1]), h.isCopy = !0);
          const $ = /^copy to (.*)/.exec(C);
          $ && (h.newFileName = "b/" + l($[1]), h.isCopy = !0);
          const T = /^new file mode (\d+)/.exec(C);
          T && (h.isCreate = !0, h.newMode = T[1]);
          const E = /^deleted file mode (\d+)/.exec(C);
          E && (h.isDelete = !0, h.oldMode = E[1]);
          const F = /^old mode (\d+)/.exec(C);
          F && (h.oldMode = F[1]);
          const v = /^new mode (\d+)/.exec(C);
          v && (h.newMode = v[1]), /^Binary files /.test(C) && (h.isBinary = !0), n++;
        }
        continue;
      } else if (r(w)) {
        if (m)
          return;
        m = !0;
        const M = /^(?:Index:|diff(?: -r \w+)+)\s+/.exec(w);
        M && (h.index = w.substring(M[0].length).trim());
      }
      n++;
    }
    if (g(h), g(h), h.oldFileName === void 0 != (h.newFileName === void 0))
      throw new Error("Missing " + (h.oldFileName !== void 0 ? '"+++ ..."' : '"--- ..."') + " file header for " + ((f = h.oldFileName) !== null && f !== void 0 ? f : h.newFileName));
    for (; n < t.length; ) {
      const w = t[n];
      if (r(w) || o(w) || /^===================================================================/.test(w))
        break;
      c(w) ? h.hunks.push(A()) : n++;
    }
  }
  function u(f) {
    const h = f.substring(11);
    if (h.startsWith('"')) {
      const w = d(h);
      if (w === null)
        return null;
      const M = h.substring(w.rawLength + 1);
      let C;
      if (M.startsWith('"')) {
        const _ = d(M);
        if (_ === null)
          return null;
        C = _.fileName;
      } else
        C = M;
      return {
        oldFileName: w.fileName,
        newFileName: C
      };
    }
    const m = h.indexOf('"');
    if (m > 0) {
      const w = h.substring(0, m - 1), M = d(h.substring(m));
      return M === null ? null : {
        oldFileName: w,
        newFileName: M.fileName
      };
    }
    if (h.startsWith("a/")) {
      const w = [];
      let M = 0;
      for (; M = h.indexOf(" b/", M + 1), M !== -1; )
        w.push(M);
      if (w.length > 0) {
        const C = w[Math.floor(w.length / 2)];
        return {
          oldFileName: h.substring(0, C),
          newFileName: h.substring(C + 1)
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
    const h = /^(---|\+\+\+)\s+/.exec(t[n]);
    if (h) {
      const m = h[1], w = t[n].substring(3).trim().split("	", 2), M = (w[1] || "").trim();
      let C = w[0];
      C.startsWith('"') ? C = l(C) : C = C.replace(/\\\\/g, "\\"), m === "---" ? (f.oldFileName = C, f.oldHeader = M) : (f.newFileName = C, f.newHeader = M), n++;
    }
  }
  function A() {
    var f;
    const h = n, m = t[n++], w = m.split(/@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/), M = {
      oldStart: +w[1],
      oldLines: typeof w[2] > "u" ? 1 : +w[2],
      newStart: +w[3],
      newLines: typeof w[4] > "u" ? 1 : +w[4],
      lines: []
    };
    M.oldLines === 0 && (M.oldStart += 1), M.newLines === 0 && (M.newStart += 1);
    let C = 0, _ = 0;
    for (; n < t.length && (_ < M.oldLines || C < M.newLines || !((f = t[n]) === null || f === void 0) && f.startsWith("\\")); n++) {
      const b = t[n].length == 0 && n != t.length - 1 ? " " : t[n][0];
      if (b === "+" || b === "-" || b === " " || b === "\\")
        M.lines.push(t[n]), b === "+" ? C++ : b === "-" ? _++ : b === " " && (C++, _++);
      else
        throw new Error(`Hunk at line ${h + 1} contained invalid line ${t[n]}`);
    }
    if (!C && M.newLines === 1 && (M.newLines = 0), !_ && M.oldLines === 1 && (M.oldLines = 0), C !== M.newLines)
      throw new Error("Added line count did not match for hunk at line " + (h + 1));
    if (_ !== M.oldLines)
      throw new Error("Removed line count did not match for hunk at line " + (h + 1));
    if (n < t.length && t[n] && /^[+ -]/.test(t[n]) && !o(t[n]))
      throw new Error("Hunk at line " + (h + 1) + " has more lines than expected (expected " + M.oldLines + " old lines and " + M.newLines + " new lines)");
    return M;
  }
  for (; n < t.length; )
    a();
  return s;
}
function ts(e) {
  const t = ut(e, { border: 2 });
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(t);
}
function ss(e, t, s, n) {
  if (!t) return e.slice(0, s);
  const i = t.toLowerCase(), r = e.map((c) => {
    var a, u;
    return {
      name: c,
      full: ((a = n == null ? void 0 : n[c]) == null ? void 0 : a.full) || "",
      initials: ((u = n == null ? void 0 : n[c]) == null ? void 0 : u.initials) || ""
    };
  });
  return new Zt(r, {
    includeScore: !0,
    threshold: 0.45,
    ignoreLocation: !0,
    keys: [
      { name: "name", weight: 2 },
      { name: "full", weight: 1 },
      { name: "initials", weight: 1 }
    ]
  }).search(i, { limit: s }).map((c) => c.item.name);
}
function ns(e) {
  return !e || !e.trim() ? [] : qt(e).map((t) => {
    let s = 0, n = 0;
    const i = t.hunks.map((r) => ({
      header: "@@ -" + r.oldStart + "," + r.oldLines + " +" + r.newStart + "," + r.newLines + " @@",
      lines: r.lines.map((o) => o.startsWith("+") ? (s += 1, { kind: "add", text: o.slice(1) }) : o.startsWith("-") ? (n += 1, { kind: "del", text: o.slice(1) }) : {
        kind: "ctx",
        text: o.startsWith(" ") ? o.slice(1) : o
      })
    }));
    return {
      oldName: t.oldFileName || "",
      newName: t.newFileName || "",
      hunks: i,
      added: s,
      removed: n
    };
  });
}
export {
  ss as fuzzyRank,
  ts as pairingQrDataUri,
  ns as parseDiff
};
