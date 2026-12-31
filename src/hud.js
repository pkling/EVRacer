// Minimal instrument cluster set in the game's own stroke typeface.
import { text } from './glyphs.js'; import { T, START } from './track.js';
export const fmt = t => { if (t == null) return '-:--.---'; const ms = Math.round(t * 1000), p = (n, l) => String(n).padStart(l, '0'); return `${Math.floor(ms / 60000)}:${p(Math.floor(ms / 1000) % 60, 2)}.${p(ms % 1000, 3)}`; };   // whole milliseconds first: adding up time steps leaves 0.0499999
export class Hud {
  constructor(cv) { this.cv = cv; this.c = cv.getContext('2d'); this.v = 0; this.msg = null; this.map(); this.resize(); }
  map() { let a = 1e9, b = -1e9, p = 1e9, q = -1e9; for (let i = 0; i < T.N; i++) { a = Math.min(a, T.X[i]); b = Math.max(b, T.X[i]); p = Math.min(p, T.Z[i]); q = Math.max(q, T.Z[i]); } this.bb = [a, b, p, q]; }   // extent of the circuit in use
  resize() { const r = Math.min(devicePixelRatio || 1, 2); this.w = innerWidth; this.h = innerHeight; this.cv.width = this.w * r; this.cv.height = this.h * r; this.r = r; }
  flash(m, s = 2, sub) { this.msg = { m, sub, t: s, T: s }; }
  draw(dt, car, race) {
    const { c, w, h, r } = this, u = Math.min(h / 900, w / 900) * (w < 700 ? 1.15 : 1); c.setTransform(r, 0, 0, r, 0, 0); c.clearRect(0, 0, w, h); if (race.demo) return; this.v += (car.speed * 3.6 - this.v) * Math.min(1, dt * 14); const W = '#f4f8ff', D = 'rgba(244,248,255,.55)', A = '#4ae0ff', R = '#ff2f55';
    // speed
    const kx = w - 46 * u, ky = h - 48 * u, sp = String(Math.round(this.v)).padStart(3, ' '); const H = 96 * u, gw = H * .56, gp = H * .2; [...sp].forEach((ch, i) => text(c, ch, kx - 62 * u - (3 - i) * (gw + gp) + gp, ky - H, H, { w: gw, lw: 9 * u, color: ch === ' ' ? 'transparent' : W, slant: .14 })); text(c, 'KM/H', kx - 48 * u, ky - 17 * u, 17 * u, { color: D, lw: 2.4 * u, slant: .14 });
    // power / regen strip
    const bw = 330 * u, bx = kx - bw, by = ky + 12 * u, seg = 44; for (let i = 0; i < seg; i++) { const t = i / seg, on = car.torque > 0 ? t < car.torque / 1.5 : t < -car.torque * .5; c.fillStyle = on ? (car.torque < 0 ? '#39ffb0' : t > .66 ? R : W) : 'rgba(244,248,255,.16)'; c.fillRect(bx + i * bw / seg, by, bw / seg - 2 * u, 6 * u); } c.fillStyle = 'rgba(244,248,255,.16)'; c.fillRect(bx, by + 12 * u, bw, 4 * u); c.fillStyle = car.boosting > .3 ? '#fff' : A; c.fillRect(bx, by + 12 * u, bw * car.energy, 4 * u);
    // lap
    const x = 46 * u, y = 44 * u; text(c, fmt(race.time), x, y, 34 * u, { w: 19 * u, lw: 3.6 * u, color: W, slant: .14 }); text(c, 'BEST ' + fmt(race.best), x, y + 48 * u, 14 * u, { color: D, lw: 2 * u, slant: .14 }); text(c, 'LAST ' + fmt(race.last), x, y + 70 * u, 14 * u, { color: D, lw: 2 * u, slant: .14 });
    // map
    const [a, b, p, q] = this.bb, m = 190 * u, k = m / Math.max(b - a, q - p), mx = w - 46 * u - m, my = 40 * u, X = v => mx + (v - a) * k, Z = v => my + (v - p) * k; if (w > 620) { c.beginPath(); for (let i = 0; i <= T.N; i += 16) { const j = i % T.N; i ? c.lineTo(X(T.X[j]), Z(T.Z[j])) : c.moveTo(X(T.X[j]), Z(T.Z[j])); } c.closePath(); c.lineWidth = 6 * u; c.strokeStyle = 'rgba(0,0,0,.35)'; c.stroke(); c.lineWidth = 2.6 * u; c.strokeStyle = 'rgba(244,248,255,.8)'; c.stroke(); c.fillStyle = W; c.fillRect(X(T.X[START]) - 1.5 * u, Z(T.Z[START]) - 7 * u, 3 * u, 14 * u); c.fillStyle = R; c.beginPath(); c.arc(X(car.p[0]), Z(car.p[2]), 6 * u, 0, 7); c.fill(); }
    if (this.msg) { const g = this.msg; g.t -= dt; const e = Math.min(1, g.t * 3, (g.T - g.t) * 9); if (g.t <= 0) this.msg = null; else { c.globalAlpha = Math.max(0, e); const z = (g.big ? 120 : 62) * u; text(c, g.m, w / 2, h * .25, z, { center: true, color: W, lw: z * .11, slant: .14 }); if (g.sub) text(c, g.sub, w / 2, h * .25 + z * 1.35, 24 * u, { center: true, color: A, lw: 3 * u, slant: .14 }); c.globalAlpha = 1; } }
  }
}
