// The bridge cables must never hang in or low over the road, however it bends: node test/bridge.mjs
import { T, HALF, frame, nearest } from '../src/track.js'; import { STAYS, TOWERS, DIM, legY } from '../src/bridge.js';
let bad = 0; const ok = (n, v, a, b, u = '') => { const p = v >= a && v <= b; if (!p) bad++; console.log(p ? 'ok  ' : 'FAIL', n, (+v).toFixed(2) + u, `[${a}, ${b}]`); };
const probe = (a, b, fn) => { const f = {}; for (let i = 0; i <= 200; i++) { const t = i / 200, p = a.map((v, k) => v + (b[k] - v) * t), s = nearest(p[0], p[2]); frame(s, f); const dx = p[0] - f.x, dy = p[1] - f.y, dz = p[2] - f.z; fn(dx * f.rx + dy * f.ry + dz * f.rz, dx * f.ux + dy * f.uy + dz * f.uz, s); } };
let low = 1e9, fence = 1e9, gap = 1e9, off = 0, bend = 0;
for (const st of STAYS) { gap = Math.min(gap, st.gap); probe(st.a, st.b, (d, h, s) => { bend = Math.max(bend, Math.abs(frame(s).k)); if (Math.abs(d) < HALF) low = Math.min(low, h); if (Math.abs(d) < HALF + .7) fence = Math.min(fence, h); }); const e = frame(st.s), d = (st.b[0] - e.x) * e.rx + (st.b[1] - e.y) * e.ry + (st.b[2] - e.z) * e.rz; off = Math.max(off, Math.abs(d - st.side * (HALF + DIM.anchorD))); }
ok('cables', STAYS.length, TOWERS.length * DIM.stays * 4, TOWERS.length * DIM.stays * 4); ok('bridge really bends (tightest radius)', 1 / bend, 50, 1500, ' m');
ok('anchors sit on the deck edge', off, 0, .01, ' m'); ok('lowest cable over the road', low, 9, 1e9, ' m'); ok('lowest cable over the fence', fence, 3, 1e9, ' m'); ok('clearance to street lamps', gap, .3, 1e9, ' m');
// the check itself must catch the old fault: anchors placed on a straight line from the tower
let old = 1e9; for (const s of TOWERS) { const f = frame(s), P = (x, y, z) => [f.x + f.tx * x + f.rx * y + f.ux * z, f.y + f.ty * x + f.ry * y + f.uy * z, f.z + f.tz * x + f.rz * y + f.uz * z]; for (const sd of [-1, 1]) for (const q of [-1, 1]) for (let i = 0; i < 11; i++) probe(P(q, sd * legY(40), 40), P(q * (12 + i * 11), sd * (HALF + 1.6), .6), (d, h) => { if (Math.abs(d) < HALF) old = Math.min(old, h); }); }
ok('straight-line anchors would fail', old, -50, 5, ' m');
process.exit(bad ? 1 : 0);
