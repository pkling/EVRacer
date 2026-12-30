// The circuit: one closed ribbon, sampled every metre. Shared by physics, rendering and city layout.
export const HALF = 8.5;            // drivable half width (m)
export const LAMP = 28;             // street-lamp spacing (m)
const CP = [ // x, height, z — start straight, bay sweep, viaduct, tunnel, hairpin, esses
  [-520, 4, 0], [-200, 4, 0], [120, 4, 0], [430, 5, 6], [690, 11, 70], [890, 22, 220], [985, 34, 430], [965, 43, 650], [830, 48, 830],
  [640, 48, 935], [450, 44, 985], [290, 42, 1075], [130, 40, 1170], [-70, 34, 1215], [-320, 24, 1220], [-600, 15, 1220], [-880, 10, 1218],
  [-1110, 8, 1180], [-1235, 8, 1060], [-1215, 8, 925], [-1090, 10, 850], [-930, 16, 800], [-835, 21, 690], [-880, 20, 555], [-1015, 14, 450], [-1120, 9, 320], [-1105, 6, 160], [-1000, 4.6, 45], [-800, 4, 0],
];
const v = (a, b, c, d, t) => { // uniform cubic B-spline: C2, so curvature is continuous
  const t2 = t * t, t3 = t2 * t;
  return (a * (1 - 3 * t + 3 * t2 - t3) + b * (4 - 6 * t2 + 3 * t3) + c * (1 + 3 * t + 3 * t2 - 3 * t3) + d * t3) / 6;
};
function build() {
  const n = CP.length, raw = [];
  for (let i = 0; i < n; i++) for (let k = 0; k < 400; k++) {
    const p = [0, 1, 2, 3].map(j => CP[(i + j) % n]), t = k / 400;
    raw.push([0, 1, 2].map(c => v(p[0][c], p[1][c], p[2][c], p[3][c], t)));
  }
  const cum = [0]; for (let i = 0; i < raw.length; i++) { const a = raw[i], b = raw[(i + 1) % raw.length]; cum.push(cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])); }
  const N = Math.round(cum[raw.length] / LAMP) * LAMP, len = cum[raw.length];
  const X = new Float64Array(N), Y = new Float64Array(N), Z = new Float64Array(N);
  for (let i = 0, j = 0; i < N; i++) {
    const s = i / N * len; while (cum[j + 1] < s) j++;
    const f = (s - cum[j]) / (cum[j + 1] - cum[j]), a = raw[j], b = raw[(j + 1) % raw.length];
    X[i] = a[0] + (b[0] - a[0]) * f; Y[i] = a[1] + (b[1] - a[1]) * f; Z[i] = a[2] + (b[2] - a[2]) * f;
  }
  const w = i => (i + N) % N, step = len / N;
  const TX = new Float64Array(N), TY = new Float64Array(N), TZ = new Float64Array(N), K = new Float64Array(N), BK = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    const a = w(i - 1), b = w(i + 1), dx = X[b] - X[a], dy = Y[b] - Y[a], dz = Z[b] - Z[a], l = Math.hypot(dx, dy, dz);
    TX[i] = dx / l; TY[i] = dy / l; TZ[i] = dz / l;
  }
  for (let i = 0; i < N; i++) { // signed curvature: + = turning right (toward +R)
    const a = w(i - 4), b = w(i + 4); let d = Math.atan2(TZ[b], TX[b]) - Math.atan2(TZ[a], TX[a]);
    d = Math.atan2(Math.sin(d), Math.cos(d)); K[i] = d / (8 * step);
  }
  const box = (src, r) => { const out = new Float64Array(N); let s = 0; for (let i = -r; i <= r; i++) s += src[w(i)]; for (let i = 0; i < N; i++) { out[i] = s / (2 * r + 1); s += src[w(i + r + 1)] - src[w(i - r)]; } return out; };
  const bk = box(box(Float64Array.from(K, k => Math.max(-.13, Math.min(.13, k * 26))), 35), 35);
  BK.set(bk);
  return { N, len, step, X, Y, Z, TX, TY, TZ, K, BK };
}
export const T = build();
export const wrapS = s => ((s % T.N) + T.N) % T.N;   // arc-length parameter is in samples (~1 m)
const lerpA = (A, i, j, f) => A[i] + (A[j] - A[i]) * f;

/** Frame at s: position, tangent t, right r (level + bank), up u, curvature k */
export function frame(s, o = {}) {
  s = wrapS(s); const i = Math.floor(s) % T.N, j = (i + 1) % T.N, f = s - Math.floor(s);
  o.x = lerpA(T.X, i, j, f); o.y = lerpA(T.Y, i, j, f); o.z = lerpA(T.Z, i, j, f);
  let tx = lerpA(T.TX, i, j, f), ty = lerpA(T.TY, i, j, f), tz = lerpA(T.TZ, i, j, f); const l = Math.hypot(tx, ty, tz); tx /= l; ty /= l; tz /= l;
  const h = Math.hypot(tx, tz), b = lerpA(T.BK, i, j, f), cb = Math.cos(b), sb = Math.sin(b);
  const rx = -tz / h, rz = tx / h;                      // level right
  const ux = -tx * ty / h, uy = h, uz = -tz * ty / h;   // level up
  o.tx = tx; o.ty = ty; o.tz = tz; o.k = lerpA(T.K, i, j, f); o.bank = b;
  o.rx = rx * cb - ux * sb; o.ry = -uy * sb; o.rz = rz * cb - uz * sb;
  o.ux = ux * cb + rx * sb; o.uy = uy * cb; o.uz = uz * cb + rz * sb;
  return o;
}
/** point at (s, lateral d, height h) */
const _f = {};
export function at(s, d, h, out = [0, 0, 0]) { const f = frame(s, _f); out[0] = f.x + f.rx * d + f.ux * h; out[1] = f.y + f.ry * d + f.uy * h; out[2] = f.z + f.rz * d + f.uz * h; return out; }

/** nearest track parameter; hint makes it O(1) */
export function nearest(x, z, hint = -1, span = 30) {
  let best = 1e18, bi = 0;
  if (hint < 0) { for (let i = 0; i < T.N; i += 4) { const d = (T.X[i] - x) ** 2 + (T.Z[i] - z) ** 2; if (d < best) { best = d; bi = i; } } hint = bi; span = 6; best = 1e18; }
  const h = Math.floor(hint);
  for (let q = -span; q <= span; q++) { const i = (h + q + T.N * 2) % T.N, d = (T.X[i] - x) ** 2 + (T.Z[i] - z) ** 2; if (d < best) { best = d; bi = i; } }
  const hz = Math.hypot(T.TX[bi], T.TZ[bi]); let s = bi;
  for (let k = 0; k < 2; k++) { const f = frame(s, _f); s += ((x - f.x) * f.tx + (z - f.z) * f.tz) / (hz * hz) / T.step; }
  return wrapS(s);
}
// Districts, in fractions of the lap. col = lamp colour (linear), fog = haze tint
const S = i => nearest(CP[i][0], CP[i][2]);
export const TUNNEL = [Math.round(S(13) / LAMP) * LAMP, Math.round(S(16) / LAMP) * LAMP];
export const BRIDGE = [Math.round(S(5) / LAMP) * LAMP, Math.round(S(9) / LAMP) * LAMP];
export const START = Math.round(S(0));
export const HAIRPIN = [S(17), S(20)];
export const inRange = (s, [a, b]) => a < b ? s >= a && s <= b : s >= a || s <= b;
const WHITE = [1, .86, .70], CYAN = [.55, .85, 1], MAG = [1, .56, .80], AMB = [1, .60, .28];
const ZONES = [[0, WHITE], [S(4), CYAN], [S(9), MAG], [S(13), CYAN], [S(16), AMB], [S(21), MAG], [S(26), WHITE]];
ZONES[0][0] = S(28);
export function lampColor(s) {
  const z = ZONES.slice().sort((a, b) => a[0] - b[0]); let i = z.length - 1; for (let k = 0; k < z.length; k++) if (z[k][0] <= s) i = k;
  const a = z[i], b = z[(i + 1) % z.length], end = b[0] > a[0] ? b[0] : b[0] + T.N, t = Math.max(0, 1 - (end - s) / 60);
  return a[1].map((c, k) => c + (b[1][k] - c) * t);
}
