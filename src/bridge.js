// Cable-stayed bridge: where the towers stand and where every cable is anchored. Pure layout, shared by rendering and tests.
import B from './bridge.json' with { type: 'json' };
import { HALF, LAMP, TRACK, BRIDGE, TUNNEL, frame, at, inRange } from './track.js';

/** lateral offset of a tower leg at height z above the deck */
export const legY = z => z < B.kneeZ ? B.footY : B.footY + (B.headY - B.footY) * (z - B.kneeZ) / (B.headZ - B.kneeZ);
// towers stand clear of the sign gantries (150 + 196 n) and far enough apart that the fans of cables do not cross
export let TOWERS = [], STAYS = [];

const seg = (p, q, a, b) => { // shortest distance between segments pq and ab
  const u = [0, 1, 2].map(i => q[i] - p[i]), v = [0, 1, 2].map(i => b[i] - a[i]), w = [0, 1, 2].map(i => p[i] - a[i]), d = (m, n) => m[0] * n[0] + m[1] * n[1] + m[2] * n[2], c = x => Math.max(0, Math.min(1, x));
  const A = d(u, u), E = d(v, v), F = d(v, w), C = d(u, w), M = d(u, v), D = A * E - M * M; let s = D > 1e-9 ? c((M * F - C * E) / D) : 0, t = c((M * s + F) / E); s = c((M * t - C) / A);
  return Math.hypot(...[0, 1, 2].map(i => w[i] + u[i] * s - v[i] * t));
};
const lamps = s0 => { const o = []; for (let k = Math.ceil((s0 - 150) / (LAMP / 2)); k * LAMP / 2 < s0 + 150; k++) { const s = k * LAMP / 2; if (inRange(s, TUNNEL)) continue; const m = k % 2 ? -1 : 1, d = m * (HALF + 1.5); o.push([at(s, d, 0), at(s, d, 8)], [at(s, d, 8), at(s, m * (HALF + .7), 9.9)], [at(s, m * (HALF + .7), 9.9), at(s, m * 4.6, 10.3)]); } return o; };
export const lampClearance = (st) => Math.min(...lamps(st.tower).map(([a, b]) => seg(st.a, st.b, a, b)));

/** Every cable runs from its tower to the edge of the deck as the road actually bends: { tower, side, s, a: top, b: anchor } */
const string = () => TOWERS.flatMap(tower => { const f = frame(tower), h = Math.hypot(f.tx, f.tz), tx = f.tx / h, tz = f.tz / h, out = [];
  for (const side of [-1, 1]) for (const dir of [-1, 1]) for (let i = 0; i < B.stays; i++) {
    const z = B.topZ - (B.stays - 1 - i) * B.topStep, y = side * legY(z), x = dir * B.attachX, a = [f.x + tx * x - tz * y, f.y + z, f.z + tz * x + tx * y]; let best = null;
    for (const e of [0, 1.2, -1.2, 2.4, -2.4, 3.6, -3.6, 4.8, -4.8]) { const s = tower + dir * (B.firstS + i * B.stepS) + e, st = { tower, side, dir, s, a, b: at(s, side * (HALF + B.anchorD), B.anchorH) }; st.gap = lampClearance(st); if (!best || st.gap > best.gap + .001) best = st; if (best.gap > .6) break; }
    out.push(best); }
  return out; });
/** lay out the bridge of the circuit in use; circuits without cable towers have none */
export function layBridge() { TOWERS = TRACK.towers.filter(s => inRange(s, BRIDGE)); STAYS = string(); }
layBridge();
export { B as DIM };
