// Game logic that needs no browser: lap clock, road geometry, battery, reverse gear, recovery, lamps and the chase camera. node test/logic.mjs
import * as THREE from 'three/webgpu'; import { Car, autopilot, DT } from '../src/physics.js'; import { T, START, TUNNEL, HALF, useTrack, frame, at, nearest, wrapS, inRange, lampColor } from '../src/track.js'; import { TRACKS } from '../src/tracks.js'; import { VEHICLES } from '../src/vehicles.js'; import { fmt } from '../src/hud.js'; import { Chase } from '../src/camera.js'; import { buildGround } from '../src/terrain.js';
let bad = 0; const ok = (n, v, a, b, u = '') => { const p = v >= a && v <= b; if (!p) bad++; console.log(p ? 'ok  ' : 'FAIL', n, (+v).toFixed(3) + u, `[${a}, ${b}]`); }, same = (n, a, b) => { const p = a === b; if (!p) bad++; console.log(p ? 'ok  ' : 'FAIL', n, a, p ? '' : `should be ${b}`); };

// the lap clock adds up 5 ms steps; the sum must read as whole steps, and never as 60 seconds
same('no time', fmt(null), '-:--.---'); same('zero', fmt(0), '0:00.000'); same('a minute and a bit', fmt(74.385), '1:14.385'); same('just under a minute', fmt(59.9996), '1:00.000');
{ let t = 0, off = 0; for (let i = 1; i <= 24000; i++) { t += DT; const ms = i * 5, s = `${ms / 60000 | 0}:${String((ms / 1000 | 0) % 60).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`; if (fmt(t) !== s) off++; } same('clock misreadings in two minutes', off, 0); }

for (const { id } of TRACKS) { useTrack(id); const n = id + ' ';
  // a point beside the road finds its way back to where it came from, across the start of the lap too
  let ds = 0, unit = 0, skew = 0, jump = 0, prev = lampColor(0); for (let s = 0; s < T.N; s += 3.7) { const f = frame(s), p = at(s, 5, 0), e = Math.abs(nearest(p[0], p[2], s) - s); ds = Math.max(ds, Math.min(e, T.N - e)); for (const [a, b, c] of [[f.tx, f.ty, f.tz], [f.rx, f.ry, f.rz], [f.ux, f.uy, f.uz]]) unit = Math.max(unit, Math.abs(Math.hypot(a, b, c) - 1)); skew = Math.max(skew, Math.abs(f.tx * f.ux + f.ty * f.uy + f.tz * f.uz), Math.abs(f.rx * f.ux + f.ry * f.uy + f.rz * f.uz)); }
  ok(n + 'nearest() undoes at()', ds, 0, 2.5, ' m'); ok(n + 'road frame is unit length', unit, 0, .005); ok(n + 'road frame is square', skew, 0, .005); same(n + 'wrap backwards', wrapS(-1), T.N - 1); same(n + 'wrap forwards', wrapS(T.N + 1), 1); same(n + 'the start is outside the tunnel', inRange(START, TUNNEL), false);
  for (let s = 1; s <= T.N; s++) { const c = lampColor(s % T.N); jump = Math.max(jump, ...c.map((v, k) => Math.abs(v - prev[k]))); prev = c; } ok(n + 'lamp colours fade between districts', jump, 0, .03); }

useTrack('tokyo'); { const g = buildGround(), [x, z] = TRACKS[0].bay; same('the bay is wet', g.wet(x, z), true); same('the start is dry', g.wet(T.X[START], T.Z[START]), false); }
const c = new Car(), run = (t, fn) => { for (let i = 0; i < t / DT; i++) { fn?.(); c.step(); } }, drive = o => c.input = { throttle: 0, brake: 0, steer: 0, hand: 0, boost: 0, ...o };
same('the ring closes', inRange(5, [T.N - 10, 10]) && inRange(T.N - 5, [T.N - 10, 10]) && !inRange(50, [T.N - 10, 10]), true);

for (const v of VEHICLES) { const n = v.id + ' '; c.use(v);
  // battery: empties in the time shown on the card, gives nothing when flat, and comes back from braking and drifting
  c.reset(START, 40); c.energy = 1; drive({}); let t = 0; while (c.energy > .02 && t < 20) { autopilot(c); c.input.throttle = 1; c.input.brake = 0; c.input.boost = 1; c.step(); t += DT; } ok(n + 'full boost lasts', t, .95 / v.drain, 1.2 / v.drain, ' s');
  c.energy = 0; run(.1, () => { c.energy = 0; c.input.boost = 1; }); run(1, () => c.energy = 0); ok(n + 'no boost from a flat battery', c.boosting, 0, .02);
  c.reset(START, 60); c.energy = .2; drive({ brake: 1 }); run(1); ok(n + 'braking charges', c.energy, .25, .4); c.energy = .999; run(1); ok(n + 'battery never overfills', c.energy, .9, 1);
  c.reset(START, 40); c.energy = .2; drive({ throttle: 1 }); run(.5); const slow = c.energy; c.reset(START + 100, 42); c.energy = .2; drive({ throttle: 1, steer: .8, hand: 1 }); run(.5); ok(n + 'drifting charges faster', (c.energy - .2) / (slow - .2), 1.2, 100, ' x');
  // brake held at a standstill reverses, slowly
  c.reset(START); drive({ brake: 1 }); run(4); ok(n + 'reverses', c.fwd, -18, -3, ' m/s');
  // dropped from a height it lands on its wheels; upside down it is put back on the road, driving
  c.reset(START, 30); c.p[1] += 3; drive({ throttle: .3 }); run(.2); ok(n + 'airborne', c.air, .1, .3, ' s'); let up = 1; run(3, () => up = Math.min(up, c.R[4])); ok(n + 'lands upright', up, .8, 1); ok(n + 'settles after a drop', c.air, 0, 0); ok(n + 'stays on the road', Math.abs(c.d), 0, HALF);
  c.reset(START, 30); c.q = [1, 0, 0, 0]; c.mat(); drive({}); c.step(); c.step(); ok(n + 'rights itself', c.R[4], .9, 1); ok(n + 'rolls on', c.speed, 10, 14, ' m/s');
  c.reset(START, 30); c.p[1] -= 5; c.step(); c.step(); ok(n + 'comes back from under the road', c.p[1] - frame(c.s).y, 0, 1, ' m');
  c.reset(START, 30); c.v[0] = NaN; c.step(); c.step(); c.step(); same(n + 'survives a bad number', Number.isFinite(c.speed + c.p[0]), true); }

// heading: the car faces along the road wherever it is put, whichever way that is
for (const { id } of TRACKS) { useTrack(id); let off = 0; for (let s = 0; s < T.N; s += 25) { c.reset(s); const f = frame(c.s); off = Math.max(off, 1 - (c.R[0] * f.tx + c.R[3] * f.ty + c.R[6] * f.tz)); } ok(id + ' faces along the road', off, 0, .001); }

// chase camera: a whole lap behind each vehicle, above the road, never inside it or left behind
useTrack('tokyo'); for (const v of VEHICLES) { const cam = new THREE.PerspectiveCamera(60, 16 / 9, .25, 3600), ch = new Chase(cam), m = new THREE.Matrix4(), pos = new THREE.Vector3(), q = new THREE.Quaternion(), up = new THREE.Vector3(), look = new THREE.Vector3(), rel = new THREE.Vector3(); let lo = 1e9, near = 1e9, far = 0, fov0 = 1e9, fov1 = 0, aim = 1; c.use(v); c.reset(START, 20); c.energy = 1;
  for (let i = 0; i < 60 * 95; i++) { for (let k = 0; k < 3; k++) { autopilot(c); c.step(1 / 180); } pos.set(...c.p); q.set(...c.q); const f = frame(c.s); up.set(f.ux, f.uy, f.uz); ch.update(1 / 60, i / 60, c, pos, q, up); const s = nearest(cam.position.x, cam.position.z, c.s, 12), g = frame(s, {}); lo = Math.min(lo, cam.position.y - g.y); rel.copy(pos).sub(cam.position); near = Math.min(near, rel.length()); far = Math.max(far, rel.length()); fov0 = Math.min(fov0, cam.fov); fov1 = Math.max(fov1, cam.fov); aim = Math.min(aim, cam.getWorldDirection(look).dot(rel.normalize())); }
  const n = v.id + ' camera '; ok(n + 'above the road', lo, .5, 5, ' m'); ok(n + 'nearest', near, v.cam.dist * .7, v.cam.dist * 1.2, ' m'); ok(n + 'farthest', far, v.cam.dist, v.cam.dist * 1.7, ' m'); ok(n + 'widens with speed', fov1 - fov0, 10, 50, ' deg'); ok(n + 'keeps the vehicle in view', Math.acos(aim) * 57.3, 0, 30, ' deg'); }
process.exit(bad ? 1 : 0);
