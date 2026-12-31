// Shared uniforms, noise, atmosphere and the lamp model used by every material.
import * as THREE from 'three/webgpu';
import { uniform, uniformArray, texture, vec2, vec3, vec4, float, normalize, max, min, mix, exp, dot, fract, sin, cos, floor, smoothstep, pow, abs, cameraPosition, positionWorld, Fn, atan, sqrt, clamp, length, step } from 'three/tsl';

export const U = {
  time: uniform(0), mirrorOn: uniform(1), speed: uniform(0), flash: uniform(0), brake: uniform(0), boost: uniform(0), head: uniform(1),
  carInv: uniform(new THREE.Matrix4()), carMat: uniform(new THREE.Matrix4()), carPrev: uniform(new THREE.Matrix4()), tunnel: uniform(0), steer: uniform(0), carY: uniform(0),
  // set per vehicle by fit(): visual (leaning) frame, bounds, hubs (front x, rear x, y, radius), wheel slab |z|, shadow half-size, headlights, tail glow, colours
  visInv: uniform(new THREE.Matrix4()), visPrev: uniform(new THREE.Matrix4()), box: uniform(new THREE.Vector4()), hubs: uniform(new THREE.Vector4()), slab: uniform(new THREE.Vector2()), shade: uniform(new THREE.Vector2()), nose: uniform(new THREE.Vector2()), glow: uniform(new THREE.Vector2()),
  accent: uniform(new THREE.Vector3()), paintA: uniform(new THREE.Vector3()), paintB: uniform(new THREE.Vector3()), paintC: uniform(new THREE.Vector3()),
  lampP: uniformArray([0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4()), 'vec4'), lampC: uniformArray([0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4()), 'vec4'),
};
// the city's palette, set by mood(); see tracks.js for what each entry colours
const C3 = n => Array.from({ length: n }, () => uniform(new THREE.Vector3()));
export const M = { haze: C3(4), clouds: C3(2), tint: C3(3), neon: C3(5), edge: C3(3), beams: C3(2), lamp: C3(1), arrow: C3(2), lacquer: C3(1), dens: uniform(0) };
export const mood = m => { for (const k in M) k === 'dens' ? M.dens.value = m.dens : m[k].forEach((c, i) => M[k][i].value.set(...c)); };
export const NL = 6;
export function fit(v) {
  const bike = v.type === 'bike'; U.box.value.set(...v.box); U.hubs.value.set(v.wb, -v.wb, v.rF - .42, v.rF * .83); U.slab.value.set(bike ? 0 : v.trackF - .045, bike ? .10 : 9); U.shade.value.set(...v.shade); U.nose.value.set(...v.lamp); U.glow.value.set(...v.glow);
  U.accent.value.set(...v.accent); U.paintA.value.set(...v.paint[0]); U.paintB.value.set(...v.paint[1]); U.paintC.value.set(...v.paint[2]);
}

// --- one tiling RGBA texture feeds all procedural detail: R broad fbm, G aggregate, BA surface gradient
function noiseTexture(n = 512) {
  let seed = 9; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const lat = f => { const g = new Float32Array(f * f); for (let i = 0; i < g.length; i++) g[i] = rnd(); return g; };
  const layer = (out, f, amp) => { const g = lat(f); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = x / n * f, v = y / n * f, i = u | 0, j = v | 0; let a = u - i, b = v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); const i1 = (i + 1) % f, j1 = (j + 1) % f; out[y * n + x] += amp * ((g[j * f + i] * (1 - a) + g[j * f + i1] * a) * (1 - b) + (g[j1 * f + i] * (1 - a) + g[j1 * f + i1] * a) * b); } };
  const broad = new Float32Array(n * n), fine = new Float32Array(n * n);
  [[4, .5], [8, .25], [16, .13], [32, .07], [64, .05]].forEach(([f, a]) => layer(broad, f, a)); [[64, .35], [128, .35], [256, .3]].forEach(([f, a]) => layer(fine, f, a));
  const norm = a => { let lo = 1e9, hi = -1e9; for (const v of a) { lo = Math.min(lo, v); hi = Math.max(hi, v); } for (let i = 0; i < a.length; i++) a[i] = (a[i] - lo) / (hi - lo); }; norm(broad); norm(fine);
  const d = new Uint8Array(n * n * 4), at = (x, y) => fine[((y + n) % n) * n + (x + n) % n];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (y * n + x) * 4; d[i] = broad[y * n + x] * 255; d[i + 1] = at(x, y) * 255; d[i + 2] = 127.5 + (at(x + 1, y) - at(x - 1, y)) * 230; d[i + 3] = 127.5 + (at(x, y + 1) - at(x, y - 1)) * 230; }
  const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
export const noiseTex = noiseTexture();
export const noise = (uv) => texture(noiseTex, uv);
export const hash = p => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453));
export const hash3 = p => fract(sin(vec3(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)), dot(p, vec2(419.2, 371.9)))).mul(43758.5453));
export const hue = h => cos(vec3(0, .33, .67).add(h).mul(6.2832)).mul(.5).add(.5);
// curated neon palette. Tokyo: red-orange 0, amber .1, cyan .5, violet .75, magenta .9
export const neonColor = h => { const c = hue(h.mul(-1).add(0)); return mix(M.neon[0], mix(M.neon[1], mix(M.neon[2], mix(M.neon[3], M.neon[4], smoothstep(.76, .86, h)), smoothstep(.6, .72, h)), smoothstep(.3, .4, h)), smoothstep(.03, .07, h)); };

// --- atmosphere: one haze function shared by sky, fog and rough reflections so the skyline melts into the air
export const haze = Fn(([dir]) => {
  const up = dir.y, az = atan(dir.z, dir.x);
  const a = sin(az.mul(2).add(.6)).mul(.5).add(.5), b = sin(az.mul(3).sub(1.1)).mul(.5).add(.5);
  const low = mix(M.haze[0], M.haze[1], a).add(M.haze[2].mul(b)).toVar();
  const band = exp(max(up, 0).mul(-4.2)), high = M.haze[3];
  return mix(high, low, band).mul(U.tunnel.mul(-.75).add(1)).add(U.flash.mul(vec3(.10, .12, .2)).mul(band.mul(.6).add(.4)));
});
export const transmit = (wp) => { // height-weighted extinction between camera and point
  const d = wp.sub(cameraPosition), l = length(d), hy = max(wp.y.add(cameraPosition.y).mul(.5), 0);
  return exp(l.mul(M.dens.negate()).mul(exp(hy.mul(-.0062)).mul(.92).add(.22)).mul(U.tunnel.mul(-.5).add(1)));
};
export const fogged = (col, wp) => { const t = transmit(wp); return mix(haze(normalize(wp.sub(cameraPosition))), col, t); };

// --- six nearest street lamps as analytic lights
export const lampDiffuse = (P, N) => { let s = vec3(0); for (let i = 0; i < NL; i++) { const p = U.lampP.element(i), L = p.xyz.sub(P), d2 = dot(L, L).add(1), l = L.div(sqrt(d2)); s = s.add(U.lampC.element(i).xyz.mul(max(dot(N, l), 0)).mul(smoothstep(.12, .7, l.y)).div(d2)); } return s; };
export const lampSpec = (P, N, V, rough) => { // GGX lobes; long luminaires stretch along the view
  const a = rough.mul(rough), a2 = a.mul(a); let s = vec3(0);
  for (let i = 0; i < NL; i++) { const p = U.lampP.element(i), L = p.xyz.sub(P), d2 = dot(L, L).add(1), l = L.div(sqrt(d2)), h = normalize(l.add(V)), nh = max(dot(N, h), 0), q = nh.mul(nh).mul(a2.sub(1)).add(1); s = s.add(U.lampC.element(i).xyz.mul(min(a2.div(q.mul(q).mul(3.1416)), 900)).mul(max(dot(N, l), 0)).div(d2)); } return s; };
export const LAYER = { WORLD: 0, CAR: 1, MAIN: 2 };
