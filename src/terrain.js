// The lie of the land. Tokyo is flat beside an elliptical bay; Chongqing is terraced hillside cut by a river, shaped so that the ground meets the road.
import * as THREE from 'three/webgpu';
import { T, TRACK, TUNNEL, at, inRange } from './track.js';
export const LEVEL = -3;      // water and street level
const ss = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t;
const X0 = -2000, Z0 = -1100, STEP = 12.5, NX = 321, NZ = 269;   // height grid

/** signed distance to the river bank: negative in the water. It widens past the bridge, where a second river joins. */
export const bank = (x, z) => Math.abs(z - 740 - 40 * Math.sin(x * .0021)) - (115 + 45 * ss(-600, 900, x) + 520 * ss(1080, 1900, x));
const hills = (x, z) => 16 + 15 * Math.sin(x * .0052 + 1) * Math.sin(z * .0061 + .5) + 9 * Math.sin(x * .013 + z * .009) + 150 * ss(1500, 2300, z) + 95 * ss(-380, -1050, z) + 90 * ss(-1350, -1950, x);

/** The river: one flat sheet to the horizon, less a strip along the tunnel, which dips below the water. The hill hides the gap from outside. */
export function waterSheet(half = 3700, w = 12) {
  const L = [], R = [], put = s => { const l = at(s, -w, 0), r = at(s, w, 0); L.push(new THREE.Vector2(l[0], -l[2])); R.push(new THREE.Vector2(r[0], -r[2])); return Math.min(l[1], r[1]); };
  for (let s = TUNNEL[0]; s < TUNNEL[1]; s += 6) put(s);
  for (let s = TUNNEL[1]; put(s) < LEVEL + .5; s += 6);   // on past the portal, until the whole road is above the water
  const sheet = new THREE.Shape([[-half, -half], [half, -half], [half, half], [-half, half]].map(p => new THREE.Vector2(...p))); sheet.holes.push(new THREE.Path([...L, ...R.reverse()]));
  return new THREE.ShapeGeometry(sheet).rotateX(-Math.PI / 2).translate(0, LEVEL, 0);
}

/** height(x, z): ground a building can stand on. wet(x, z, margin): water, or too near it. geometry: null where the ground is flat. */
export function buildGround() {
  if (!TRACK.river) { const [cx, cz, rx, rz] = TRACK.bay; return { height: () => 0, wet: (x, z, m = 0) => ((x - cx) / (rx + m)) ** 2 + ((z - cz) / (rz + m)) ** 2 < 1, geometry: null }; }
  const H = new Float32Array(NX * NZ), near = new Float32Array(NX * NZ).fill(1e9), cap = new Float32Array(NX * NZ).fill(1e9), sum = new Float32Array(NX * NZ), wsum = new Float32Array(NX * NZ), over = new Float32Array(NX * NZ).fill(-1e9), hole = new Uint8Array(NX * NZ);
  const free = s => inRange(s, TRACK.viaduct), R = 200, bored = s => inRange(s, TUNNEL);
  const mouth = [[TUNNEL[0], 1], [TUNNEL[1], -1]].map(([s, d]) => [T.X[s], T.Z[s], T.TX[s] * d, T.TZ[s] * d]), inside = (x, z) => mouth.some(([mx, mz, tx, tz]) => { const a = (x - mx) * tx + (z - mz) * tz; return a > 14 && a < 60 && Math.abs((x - mx) * tz - (z - mz) * tx) < 60; });   // the hillside over the first metres of the tunnel, which the open road outside must not cut away
  for (let s = 0; s < T.N; s += 6) { const x = T.X[s], y = T.Y[s], z = T.Z[s], tun = bored(s), low = free(s) || bank(x, z) < 45, e = tun ? Math.min(s - TUNNEL[0], TUNNEL[1] - s) : 0;
    for (let j = Math.max(0, Math.ceil((z - R - Z0) / STEP)); j <= Math.min(NZ - 1, (z + R - Z0) / STEP); j++) for (let i = Math.max(0, Math.ceil((x - R - X0) / STEP)); i <= Math.min(NX - 1, (x + R - X0) / STEP); i++) {
      const dx = X0 + i * STEP - x, dz = Z0 + j * STEP - z, d2 = dx * dx + dz * dz, k = j * NX + i; if (d2 > R * R) continue;
      if (tun) { if (d2 < 3600) over[k] = Math.max(over[k], y + 13 + 16 * ss(10, 120, e) - Math.max(0, Math.sqrt(d2) - 26) * .5); if (e < 32 && d2 < 420) hole[k] = 1; continue; }
      if (d2 < 45 * 45 && !inside(x + dx, z + dz)) cap[k] = Math.min(cap[k], y - (low ? 7 : 2.9)); if (low) continue;
      const w = 1 / (d2 * d2 + 2e4); sum[k] += w * (y - 2.9); wsum[k] += w; near[k] = Math.min(near[k], d2); } }
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const k = j * NX + i, x = X0 + i * STEP, z = Z0 + j * STEP, d = Math.sqrt(near[k]), b = bank(x, z); let h = hills(x, z);
    const f = h / 8, t = Math.floor(f); h = (t + ss(.62, 1, f - t)) * 8;                                  // terraces with retaining walls between them
    if (d < R) h = mix(sum[k] / wsum[k], h, ss(34, 185, d));
    h = mix(-15, h, ss(-12, 42, b)); if (over[k] > -1e8) h = Math.max(h, over[k]); H[k] = Math.min(h, cap[k]); }
  const height = (x, z) => { const u = Math.max(0, Math.min(NX - 1.001, (x - X0) / STEP)), v = Math.max(0, Math.min(NZ - 1.001, (z - Z0) / STEP)), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * NX + i; return mix(mix(H[k], H[k + 1], a), mix(H[k + NX], H[k + NX + 1], a), b); };
  // mesh: the grid, with its border stretched to the horizon and openings left where the tunnel portals stand
  const pos = new Float32Array(NX * NZ * 3), idx = [], far = (i, n) => i === 0 ? -1700 : i === n - 1 ? 1700 : 0;
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const k = j * NX + i; pos.set([X0 + i * STEP + far(i, NX), H[k], Z0 + j * STEP + far(j, NZ)], k * 3); }
  for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) { const a = j * NX + i, b = a + 1, c = a + NX, d = c + 1; if (hole[a] || hole[b] || hole[c] || hole[d]) continue; idx.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return { height, wet: (x, z, m = 0) => bank(x, z) < m, geometry: g };
}
