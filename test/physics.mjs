// Headless vehicle-dynamics checks: node test/physics.mjs
import { Car, autopilot, DT } from '../src/physics.js'; import { T, START, HALF, HAIRPIN } from '../src/track.js'; import { VEHICLES } from '../src/vehicles.js';
const c = new Car(); let bad = 0; const ok = (n, v, a, b, u = '') => { const p = v >= a && v <= b; if (!p) bad++; console.log(p ? 'ok  ' : 'FAIL', n, (+v).toFixed(2) + u, `[${a}, ${b}]`); };
const kmh = () => c.speed * 3.6; const run = (t, fn) => { for (let i = 0; i < t / DT; i++) { fn && fn(i * DT); c.step(); } };
c.reset(START); run(2); ok('rest: ride height drift', Math.abs(c.fwd), 0, .1, ' m/s'); ok('rest strut length', c.wheels[0].len, .2, .28, ' m');
c.input.throttle = 1; let t100 = 0, t200 = 0, t300 = 0; run(12, t => { if (!t100 && kmh() >= 100) t100 = t; if (!t200 && kmh() >= 200) t200 = t; if (!t300 && kmh() >= 300) t300 = t; autopilot(c); c.input.throttle = 1; c.input.brake = 0; });
ok('0-100', t100, 1.4, 2.6, ' s'); ok('0-200', t200, 3, 5.5, ' s'); ok('0-300', t300, 6, 11, ' s'); ok('speed after 12 s', kmh(), 300, 390, ' km/h');
c.input = { throttle: 0, brake: 1, steer: 0, hand: 0, boost: 0 }; let s0 = c.s, v0 = c.speed; run(1); ok('braking', (v0 - c.speed) / 9.81, 1.6, 4, ' g');
c.reset(START, 40); c.input = { throttle: 1, brake: 0, steer: 0, hand: 0, boost: 1 }; let top = 0; c.energy = 1; run(40, () => { c.energy = 1; autopilot(c); c.input.boost = 1; top = Math.max(top, kmh()); }); ok('boosted top speed', top, 380, 470, ' km/h');
// steering step response at 180 km/h
c.reset(START + 60, 50); c.input = { throttle: .5, brake: 0, steer: 1, hand: 0, boost: 0 }; run(.45); ok('lateral g at 180', Math.abs(c.accel[2]) / 9.81, 1, 3.2, ' g'); ok('slip angle under grip', Math.abs(c.beta) * 57.3, 0, 9, ' deg');
// handbrake drift: hold a slide, then recover
c.reset(START + 100, 42); c.input = { throttle: 1, brake: 0, steer: .8, hand: 1, boost: 0 }; run(.45); c.input.hand = 0; let mb = 0; c.input.steer = .3; run(.8, () => mb = Math.max(mb, Math.abs(c.beta) * 57.3)); ok('drift angle', mb, 14, 55, ' deg'); ok('speed kept in drift (151 in, full throttle)', kmh(), 95, 185, ' km/h');
c.reset(START + 100, 42); c.input = { throttle: 1, brake: 0, steer: .8, hand: 1, boost: 0 }; run(.4); c.input.hand = 0; c.input.steer = 0; c.input.throttle = .4; run(1.4); ok('drift recovery', Math.abs(c.beta) * 57.3, 0, 7, ' deg');
// barrier impact: contained, loses speed, keeps going
c.reset(START + 60, 60); c.input = { throttle: 1, brake: 0, steer: 1, hand: 0, boost: 0 }; let md = 0, hits = 0; run(3, () => { md = Math.max(md, Math.abs(c.d)); if (c.hit) { hits++; c.hit = null; } }); ok('contained by barrier', md, 5, HALF + .3, ' m'); ok('wall ride keeps speed', kmh(), 100, 330, ' km/h'); ok('hits registered', hits, 1, 1e6);
// full autonomous laps
c.reset(START); let t = 0, prev = c.s, dist = 0, vmax = 0, vmin = 1e9, wall = 0, lap = 0, nan = 0, minUp = 1; while (t < 240 && dist < T.N * 1.02) { autopilot(c); c.step(); t += DT; let ds = c.s - prev; if (ds < -T.N / 2) ds += T.N; if (ds > T.N / 2) ds -= T.N; dist += ds; prev = c.s; if (t > 6) vmin = Math.min(vmin, kmh()); vmax = Math.max(vmax, kmh()); if (c.hit) { wall++; c.hit = null; } if (!isFinite(c.speed)) nan++; minUp = Math.min(minUp, c.R[4]); if (!lap && dist > T.N) lap = t; }
ok('autopilot lap', lap, 60, 110, ' s'); ok('lap vmax', vmax, 330, 420, ' km/h'); ok('lap vmin', vmin, 80, 200, ' km/h'); ok('wall hits', wall, 0, 0); ok('NaN', nan, 0, 0); ok('stays upright', minUp, .9, 1);
// the garage: what the selection dialog promises is what the simulation does, and every vehicle can lap cleanly
for (const v of VEHICLES) { const n = v.id + ' ', st = v.stats; c.use(v); c.energy = 1; c.input = { throttle: 0, brake: 0, steer: 0, hand: 0, boost: 0 }; c.reset(START); run(2); let t1 = 0, vm = 0; run(5, x => { autopilot(c); c.input.throttle = 1; c.input.brake = 0; if (!t1 && kmh() >= 100) t1 = x; }); ok(n + '0-100 as shown', t1, st.t100 - .06, st.t100 + .06, ' s');
  c.reset(START, 80); run(40, () => { autopilot(c); c.input.throttle = 1; c.input.brake = 0; vm = Math.max(vm, kmh()); }); ok(n + 'top speed as shown', vm, st.vmax - 5, st.vmax + 5, ' km/h');
  c.reset(START + 60, 50); c.input = { throttle: .5, brake: 0, steer: 1, hand: 0, boost: 0 }; run(.45); ok(n + 'cornering as shown', Math.abs(c.accel[2]) / 9.81, st.g - .06, st.g + .06, ' g'); ok(n + 'lean into the right-hander', c.lean * 57.3, v.type === 'bike' ? 35 : 0, v.type === 'bike' ? 55 : 0, ' deg');
  c.reset(START + 100, 42); c.input = { throttle: 1, brake: 0, steer: .8, hand: 1, boost: 0 }; run(.4); c.input.hand = 0; c.input.steer = 0; c.input.throttle = .4; run(1.4); ok(n + 'drift recovery', Math.abs(c.beta) * 57.3, 0, 7, ' deg');
  c.reset(START + 60, 60); c.input = { throttle: 1, brake: 0, steer: 1, hand: 0, boost: 0 }; let m = 0; run(3, () => { m = Math.max(m, Math.abs(c.d)); c.hit = null; }); ok(n + 'contained by barrier', m, 5, HALF + .3, ' m');
  c.reset(START); let q = c.s, D = 0, x = 0, w = 0, u = 1; while (x < 200 && D < T.N) { autopilot(c); c.step(); x += DT; let d = c.s - q; if (d < -T.N / 2) d += T.N; if (d > T.N / 2) d -= T.N; D += d; q = c.s; if (c.hit) { w++; c.hit = null; } u = Math.min(u, c.R[4]); } ok(n + 'lap', x, 60, 110, ' s'); ok(n + 'wall hits', w, 0, 0); ok(n + 'stays upright', u, .9, 1); }
c.use(VEHICLES[0]); c.reset(START);
const p0 = performance.now(); run(10, () => autopilot(c)); ok('cpu per 60 Hz frame', (performance.now() - p0) / 600, 0, 1, ' ms');
process.exit(bad ? 1 : 0);
