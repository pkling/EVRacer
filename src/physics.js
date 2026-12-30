// Rigid-body vehicle: 4 ray-cast suspension struts, slip-angle tyres with a friction circle, aero, EV torque curve.
// Car axes: +x forward, +y up, +z right. SI units. Fixed 200 Hz step.
import { VEHICLES } from './vehicles.js';
import { T, HALF, frame, nearest, at, wrapS } from './track.js';
export const DT = 1 / 200;
const G = 9.81, CG = .42, VSOFT = 9;
const M0 = 1480, KS0 = 74000, CC0 = 5200, CR0 = 7000, ARB0 = 26000;   // spring, compression and rebound damping, anti-roll; scaled with mass so every vehicle rides alike
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, lerp = (a, b, t) => a + (b - a) * t;
const fr = {}, fw = {};

export class Car {
  constructor(spec = VEHICLES[0]) {
    this.p = [0, 0, 0]; this.v = [0, 0, 0]; this.w = [0, 0, 0]; this.q = [0, 0, 0, 1]; this.R = new Float64Array(9);
    this.wheels = [0, 1, 2, 3].map(() => ({ len: .3, comp: 0, load: 0, spin: 0, omega: 0, slip: 0, ground: true, lat: 0, wx: 0, wy: 0, wz: 0 }));
    this.input = { throttle: 0, brake: 0, steer: 0, hand: 0, boost: 0 };
    this.energy = 1; this.use(spec); this.reset(0);
  }
  use(spec) { // swap vehicle; call reset() afterwards
    const { wb, trackF: a, trackR: b, rF, rR, rest } = spec; this.spec = spec;
    this.WX = [wb, wb, -wb, -wb]; this.WZ = [-a, a, -b, b]; this.WR = [rF, rF, rR, rR]; this.REST = [rest[0], rest[0], rest[1], rest[1]];
  }
  reset(s, speed = 0, d = 0) {
    this.s = wrapS(s); const f = frame(this.s, fr), p = at(this.s, d, CG);
    this.p = p; this.v = [f.tx * speed, f.ty * speed, f.tz * speed]; this.w = [0, 0, 0];
    this.setBasis(f); this.steer = 0; this.speed = speed; this.fwd = speed; this.beta = 0; this.drift = 0; this.driftAmt = 0; this.d = d; this.boosting = 0; this.accel = [0, 0, 0];
    this.hit = null; this.scrape = 0; this.air = 0; this.torque = 0; this.lapS = 0;
    this.lean = 0; this.wheels.forEach((w, i) => { w.len = this.REST[i]; w.omega = speed / this.WR[i]; w.slip = 0; w.load = this.spec.mass * G / 4; });
  }
  setBasis(f) { // matrix columns = forward, up, right
    const m = [f.tx, f.ux, f.rx, f.ty, f.uy, f.ry, f.tz, f.uz, f.rz], t = m[0] + m[4] + m[8]; let q;
    if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(m[7] - m[5]) / s, (m[2] - m[6]) / s, (m[3] - m[1]) / s, s / 4]; }
    else if (m[0] > m[4] && m[0] > m[8]) { const s = Math.sqrt(1 + m[0] - m[4] - m[8]) * 2; q = [s / 4, (m[1] + m[3]) / s, (m[2] + m[6]) / s, (m[7] - m[5]) / s]; }
    else if (m[4] > m[8]) { const s = Math.sqrt(1 + m[4] - m[0] - m[8]) * 2; q = [(m[1] + m[3]) / s, s / 4, (m[5] + m[7]) / s, (m[2] - m[6]) / s]; }
    else { const s = Math.sqrt(1 + m[8] - m[0] - m[4]) * 2; q = [(m[2] + m[6]) / s, (m[5] + m[7]) / s, s / 4, (m[3] - m[1]) / s]; }
    this.q = q; this.mat();
  }
  mat() {
    const [x, y, z, w] = this.q, R = this.R;
    R[0] = 1 - 2 * (y * y + z * z); R[1] = 2 * (x * y - z * w); R[2] = 2 * (x * z + y * w);
    R[3] = 2 * (x * y + z * w); R[4] = 1 - 2 * (x * x + z * z); R[5] = 2 * (y * z - x * w);
    R[6] = 2 * (x * z - y * w); R[7] = 2 * (y * z + x * w); R[8] = 1 - 2 * (x * x + y * y);
  }
  step(h = DT) {
    const S = this.spec, { mass: M, inertia: [IX, IY, IZ] } = S, m = M / M0, { WX, WZ, WR, REST } = this;
    const I = this.input, R = this.R, p = this.p, v = this.v, w = this.w, v0 = [v[0], v[1], v[2]];
    const fx = R[0], fy = R[3], fz = R[6], ux = R[1], uy = R[4], uz = R[7], rx = R[2], ry = R[5], rz = R[8];
    this.s = nearest(p[0], p[2], this.s, 4); const f = frame(this.s, fr);
    this.d = (p[0] - f.x) * f.rx + (p[1] - f.y) * f.ry + (p[2] - f.z) * f.rz;
    const vf = v[0] * fx + v[1] * fy + v[2] * fz, vr = v[0] * rx + v[1] * ry + v[2] * rz, sp = Math.hypot(v[0], v[1], v[2]);
    this.fwd = vf; this.speed = sp;
    const beta = sp > 3 ? Math.atan2(vr, Math.abs(vf)) : 0; this.beta = beta;      // + = sliding to the right
    const yaw = w[0] * ux + w[1] * uy + w[2] * uz;                                  // + = turning left (y-up)

    // --- steering: input is a request relative to the direction of travel, which gives natural counter-steer
    const lock = lerp(.56, .060, clamp(sp / 78, 0, 1) ** .55) + .10 * this.driftAmt;
    const rate = S.turn * (I.steer === 0 || Math.sign(I.steer) !== Math.sign(this.steer) ? 11 : lerp(8, 5, clamp(sp / 80, 0, 1)));
    this.steer += clamp(I.steer - this.steer, -rate * h, rate * h);
    let delta = this.steer * lock + clamp(beta, -.62, .62) * lerp(.35, .92, this.driftAmt) * clamp((sp - 4) / 8, 0, 1);
    delta = clamp(delta, -.62, .62); this.delta = delta;

    // --- drift state
    const sliding = Math.abs(beta) > .13 && sp > 11;
    const want = (I.hand && Math.abs(I.steer) > .1 && sp > 11) || (sliding && (I.throttle > .3 || I.hand)) ? 1 : 0;
    this.driftAmt += (want - this.driftAmt) * (1 - Math.exp(-h * (want ? 7 : 3.2)));
    this.drift = Math.abs(beta) * this.driftAmt;

    // --- drivetrain
    let boost = I.boost && this.energy > .02 && I.throttle > .1 ? 1 : 0; if (boost) this.energy = Math.max(0, this.energy - h * S.drain);
    this.energy = Math.min(1, this.energy + h * (.018 + .24 * (S.charge || 1) * this.drift + (I.brake && vf > 8 ? .10 : 0)));
    this.boosting += (boost - this.boosting) * (1 - Math.exp(-h * 9));
    let drive = I.throttle * Math.min(S.force * (1 + .35 * this.boosting), S.power * (1 + S.boost * this.boosting) / Math.max(vf, 6));
    if (I.brake > 0 && vf < 1.5 && I.throttle === 0) drive = -7000 * m * I.brake * (vf > -14 ? 1 : 0);
    const braking = I.brake * (vf > 1.5 ? 1 : 0) * 36000 * m + (I.throttle === 0 && Math.abs(vf) > .5 ? (1300 + vf * 14) * m : 0);
    this.torque += (I.throttle * (1 + .5 * this.boosting) - (braking > 3000 * m ? .8 : .12 * (I.throttle === 0)) - this.torque) * (1 - Math.exp(-h * 14));

    let Fx = 0, Fy = -M * G, Fz = 0, Tx = 0, Ty = 0, Tz = 0;
    const add = (ax, ay, az, bx, by, bz) => { Fx += ax; Fy += ay; Fz += az; Tx += by * az - bz * ay; Ty += bz * ax - bx * az; Tz += bx * ay - by * ax; };
    let grounded = 0; const ws = this.wheels;
    // suspension
    for (let i = 0; i < 4; i++) {
      const W = ws[i], lx = WX[i], ly = .18, lz = WZ[i];
      const mx = fx * lx + ux * ly + rx * lz, my = fy * lx + uy * ly + ry * lz, mz = fz * lx + uz * ly + rz * lz;
      frame(this.s + (lx * (fx * f.tx + fy * f.ty + fz * f.tz) + lz * (rx * f.tx + ry * f.ty + rz * f.tz)) / T.step, fw);
      const qx = p[0] + mx - fw.x, qy = p[1] + my - fw.y, qz = p[2] + mz - fw.z;
      const lat = qx * fw.rx + qy * fw.ry + qz * fw.rz; W.lat = lat; W.nx = fw.ux; W.ny = fw.uy; W.nz = fw.uz;
      const up = ux * fw.ux + uy * fw.uy + uz * fw.uz, dist = (qx * fw.ux + qy * fw.uy + qz * fw.uz) / Math.max(up, .3);
      const len = Math.min(dist - WR[i], REST[i]), comp = REST[i] - len; W.vc = (comp - W.comp) / h; W.ground = comp > 0; W.comp = Math.max(comp, 0); W.len = clamp(len, .08, REST[i]);
      W.mx = mx; W.my = my; W.mz = mz; W.cx = mx - ux * dist; W.cy = my - uy * dist; W.cz = mz - uz * dist;
      W.wx = p[0] + W.cx; W.wy = p[1] + W.cy; W.wz = p[2] + W.cz;
    }
    for (let i = 0; i < 4; i++) {
      const W = ws[i], O = ws[i ^ 1];
      if (!W.ground) { W.load = 0; continue; } grounded++;
      let N = m * (KS0 * W.comp + clamp(W.vc, -3, 3) * (W.vc > 0 ? CC0 : CR0) + (W.comp - O.comp) * ARB0);
      if (W.comp > .20) N += (W.comp - .20) * 420000 * m;
      W.load = N = clamp(N, 0, 42000 * m); add(W.nx * N, W.ny * N, W.nz * N, W.mx, W.my, W.mz);
    }
    // tyres
    const cd = Math.cos(delta), sd = Math.sin(delta), hand = I.hand && sp > 2 ? 1 : 0; let slipMax = 0;
    for (let i = 0; i < 4; i++) {
      const W = ws[i]; if (!W.ground || W.load <= 0) { W.omega += (drive > 0 ? 60 : 0) * h; W.spin += W.omega * h; W.slip *= .98; continue; }
      const front = i < 2, c = front ? cd : 1, s = front ? sd : 0;
      let hx = fx * c + rx * s, hy = fy * c + ry * s, hz = fz * c + rz * s; const dn = hx * W.nx + hy * W.ny + hz * W.nz; hx -= W.nx * dn; hy -= W.ny * dn; hz -= W.nz * dn;
      const hl = Math.hypot(hx, hy, hz); hx /= hl; hy /= hl; hz /= hl;
      const sx = hy * W.nz - hz * W.ny, sy = hz * W.nx - hx * W.nz, sz = hx * W.ny - hy * W.nx;     // wheel right
      const px = v[0] + w[1] * W.cz - w[2] * W.cy, py = v[1] + w[2] * W.cx - w[0] * W.cz, pz = v[2] + w[0] * W.cy - w[1] * W.cx;
      const vl = px * hx + py * hy + pz * hz, vs = px * sx + py * sy + pz * sz;
      const N = W.load, mu = (front ? S.muF : lerp(S.muR, S.muDrift, this.driftAmt)) * (1 - .000006 * Math.max(0, N / m - 4000)) * (hand && !front ? .55 : 1);
      const cap = mu * N, al = Math.atan2(vs, Math.abs(vl) + 1.2 + VSOFT * Math.exp(-sp)), B = front ? 11 : 13;
      let fl = -cap * Math.sin(1.42 * Math.atan(B * al)) * clamp(Math.abs(vs) * 1.6 + .02, 0, 1);
      const split = (front ? S.split : 1 - S.split) / 2, bs = front ? .31 : .19;
      let fd = drive * split - Math.sign(vl) * (braking * bs + (hand && !front ? N * .55 : 0)) * clamp(Math.abs(vl), 0, 1);
      fd = clamp(fd, -cap * .98, cap * .98); const lm = Math.sqrt(Math.max(cap * cap - fd * fd * .72, cap * cap * .12)); fl = clamp(fl, -lm, lm);
      add(hx * fd + sx * fl, hy * fd + sy * fl, hz * fd + sz * fl, W.cx, W.cy + .24, W.cz);   // raised roll centre keeps it planted
      const over = Math.max(0, Math.abs(drive * split) / cap - .72) * (drive > 0 ? 1 : 0), tgt = hand && !front ? vl * .15 : vl * (1 + over * .5) + over * 5;
      W.omega += (tgt / WR[i] - W.omega) * (1 - Math.exp(-h * 22)); W.spin += W.omega * h;
      W.slip = clamp(Math.abs(vs) / 9 + Math.abs(W.omega * WR[i] - vl) / 14, 0, 1.4); slipMax = Math.max(slipMax, W.slip);
    }
    this.slip = slipMax; this.air = grounded ? 0 : this.air + h;
    // aero
    const q = .6 * sp, dr = q * S.cda * (1 + Math.abs(vr) / (sp + 1) * .38) + 9 * m; Fx -= v[0] * dr; Fy -= v[1] * dr; Fz -= v[2] * dr;
    const df = .6 * vf * vf * S.cla; if (grounded) add(-ux * df, -uy * df, -uz * df, -fx * .10, -fy * .10, -fz * .10);
    // stability: yaw assist follows the requested path, eases off in a drift
    const g = grounded / 4, vmin = Math.max(sp, 6);
    const latMax = 1.75 * (G + df / M), yawReq = -this.steer * Math.min(latMax * 1.02 / vmin, vf * Math.abs(Math.tan(lock)) / (2 * S.wb)) * clamp(vf / 5, -1, 1);
    const target = lerp(yawReq, -this.steer * lerp(1.15, .62, clamp(sp / 80, 0, 1)) + beta * -1.15, this.driftAmt);
    const ty = (target - yaw) * lerp(IY * 7.5, IY * 5.0, this.driftAmt) * g * clamp((sp - 2) / 6, 0, 1);
    Tx += ux * ty; Ty += uy * ty; Tz += uz * ty;
    if (this.driftAmt > .05 && sp > 5 && I.throttle > .2) { const k = M * 3.0 * this.driftAmt * clamp(Math.abs(beta) * 2.2, 0, 1) * I.throttle * g / sp; Fx += v[0] * k; Fy += v[1] * k; Fz += v[2] * k; }
    if (!grounded) { // self-right in the air
      const ex = uy * f.uz - uz * f.uy, ey = uz * f.ux - ux * f.uz, ez = ux * f.uy - uy * f.ux; Tx += m * (ex * 9000 - w[0] * 2500); Ty += m * (ey * 9000 - w[1] * 1500); Tz += m * (ez * 9000 - w[2] * 2500);
    }
    // integrate
    v[0] += Fx / M * h; v[1] += Fy / M * h; v[2] += Fz / M * h;
    const lt = [fx * Tx + fy * Ty + fz * Tz, ux * Tx + uy * Ty + uz * Tz, rx * Tx + ry * Ty + rz * Tz], a = [lt[0] / IX * h, lt[1] / IY * h, lt[2] / IZ * h];
    for (let k = 0; k < 3; k++) w[k] += R[k * 3] * a[0] + R[k * 3 + 1] * a[1] + R[k * 3 + 2] * a[2];
    if (sp < 1 && I.throttle === 0 && !I.brake) { const k = 1 - 4 * h; v[0] *= k; v[2] *= k; w[1] *= k; }
    this.walls(f, h);
    p[0] += v[0] * h; p[1] += v[1] * h; p[2] += v[2] * h;
    const Q = this.q, [x, y, z, W_] = Q, k = h / 2;
    Q[0] += k * (w[0] * W_ + w[1] * z - w[2] * y); Q[1] += k * (w[1] * W_ + w[2] * x - w[0] * z); Q[2] += k * (w[2] * W_ + w[0] * y - w[1] * x); Q[3] -= k * (w[0] * x + w[1] * y + w[2] * z);
    const n = 1 / Math.hypot(...Q); for (let i = 0; i < 4; i++) Q[i] *= n; this.mat();
    const e = 1 - Math.exp(-h * 9), ax = (v[0] - v0[0]) / h, ay = (v[1] - v0[1]) / h, az = (v[2] - v0[2]) / h, A = this.accel;
    A[0] += (clamp(ax * fx + ay * fy + az * fz, -60, 60) - A[0]) * e; A[1] += (clamp(ax * ux + ay * uy + az * uz, -60, 60) - A[1]) * e; A[2] += (clamp(ax * rx + ay * ry + az * rz, -60, 60) - A[2]) * e;
    if (S.type === 'bike') { // drawn lean: the angle that balances cornering force and gravity, seen from the road surface
      const want = clamp(Math.atan2(A[2] + G * R[5], G * R[4]), -.92, .92) * clamp(sp / 6, 0, 1); this.lean += (want - this.lean) * (1 - Math.exp(-h * 9)); }
    if (this.R[4] < .15 || (p[1] - f.y) < -3 || !isFinite(p[0])) this.reset(this.s, 12);
  }
  walls(f, h) { // impulses at the four body corners against the barrier planes
    const R = this.R, p = this.p, v = this.v, w = this.w, { mass: M, inertia: [, IY], hull } = this.spec; this.scrape = Math.max(0, this.scrape - h * 6);
    if (Math.abs(this.d) < HALF - 2.6) return;
    const side = Math.sign(this.d), nx = -f.rx * side, ny = -f.ry * side, nz = -f.rz * side;
    for (const lx of [hull.nose, 0, hull.tail]) {
      const lz = side * hull.half * Math.sign(R[2] * f.rx + R[5] * f.ry + R[8] * f.rz || 1);
      const ax = R[0] * lx + R[2] * lz, ay = R[3] * lx + R[5] * lz, az = R[6] * lx + R[8] * lz;
      const along = ax * f.tx + ay * f.ty + az * f.tz, curveOff = .5 * f.k * along * along;   // barrier bends with the road
      const pen = (this.d + ax * f.rx + ay * f.ry + az * f.rz - curveOff) * side - HALF; if (pen <= 0) continue;
      const vx = v[0] + w[1] * az - w[2] * ay, vy = v[1] + w[2] * ax - w[0] * az, vz = v[2] + w[0] * ay - w[1] * ax, vn = vx * nx + vy * ny + vz * nz;
      p[0] += nx * pen * .5; p[2] += nz * pen * .5;
      if (vn >= 0) continue;
      const cx = ay * nz - az * ny, cy = az * nx - ax * nz, cz = ax * ny - ay * nx, iyaw = (cy * cy) / IY + (cx * cx + cz * cz) / (9000 * M / M0);
      const j = -(1 + .22) * vn / (1 / M + iyaw), tv = vx * f.tx + vy * f.ty + vz * f.tz, jf = -Math.sign(tv) * Math.min(.10 * j, M * Math.abs(tv) * .3);
      const jx = nx * j + f.tx * jf, jy = ny * j + f.ty * jf, jz = nz * j + f.tz * jf;
      v[0] += jx / M; v[1] += jy / M; v[2] += jz / M; w[1] += (az * jx - ax * jz) / IY * .4;
      const wall = { x: p[0] + ax, y: p[1] + ay, z: p[2] + az, nx, nz, force: -vn, side };
      this.scrape = 1; this.scrapeAt = wall; if (-vn > 1.2 && (!this.hit || this.hit.force < -vn)) this.hit = wall;
    }
  }
}
/** Racing-line autopilot: used for the title sequence and the automated tests. */
const ff = {};
export function autopilot(car, skill = 1) {
  const sp = car.speed, look = 9 + sp * .42, f = frame(car.s + look, ff), k = f.k, tgt = clamp(k * 1400, -5.2, 5.2);
  const tx = f.x + f.rx * tgt - car.p[0], tz = f.z + f.rz * tgt - car.p[2], R = car.R;
  const a = Math.atan2(tx * R[2] + tz * R[8], tx * R[0] + tz * R[6]); let vmax = 140;
  for (let q = 0; q < 320; q += 8) { const kk = Math.abs(frame(car.s + q, ff).k); const vc = Math.sqrt(car.spec.corner * skill / Math.max(kk, 1e-5)); vmax = Math.min(vmax, Math.sqrt(vc * vc + 2 * 15 * Math.max(0, q - 5))); }
  const I = car.input; I.steer = clamp(a * (3 + sp * .055), -1, 1); I.hand = 0; I.boost = 0;
  I.throttle = sp < vmax ? clamp((vmax - sp) * .5, 0, 1) : 0; I.brake = sp > vmax + 2 ? clamp((sp - vmax) * .2, 0, 1) : 0; return I;
}
