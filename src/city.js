// City layout + the architecture shader (interior-mapped windows, wet cladding, neon, animated screens).
import * as THREE from 'three/webgpu';
import { attribute, positionLocal, normalLocal, positionWorld, cameraPosition, vec2, vec3, vec4, float, Fn, If, varying, normalize, cross, dot, floor, fract, fwidth, smoothstep, mix, max, min, abs, select, texture, step, sin, exp, reflect, pow, sign, length, uv } from 'three/tsl';
import { U, noise, hash, hash3, neonColor, haze, fogged, lampDiffuse } from './common.js';
import { T, HALF, LAMP, frame, at, nearest, TUNNEL, START, HAIRPIN, inRange, wrapS, lampColor } from './track.js';
import { TOWERS, STAYS, DIM } from './bridge.js';
import { buildBarrier } from './barrier.js';

const qrot = (q, v) => { const t = cross(q.xyz, v).mul(2); return v.add(t.mul(q.w)).add(cross(q.xyz, t)); };
export const BAY = [1290, 600, 760, 640];
const inBay = (x, z, m = 0) => ((x - BAY[0]) / (BAY[2] + m)) ** 2 + ((z - BAY[1]) / (BAY[3] + m)) ** 2 < 1;

export function cityMaterial(atlas) {
  const m = new THREE.MeshBasicNodeMaterial(); m.fog = false;
  const iA = attribute('iA', 'vec4'), iQ = attribute('iQ', 'vec4'), iS = attribute('iS', 'vec4');
  m.positionNode = qrot(iQ, positionLocal.mul(iA.w)).add(iA.xyz);
  const N0 = varying(qrot(iQ, normalLocal)), C = varying(attribute('color', 'vec4').xyz), S = varying(iS), UV0 = varying(uv()), base = varying(iA.y);
  m.colorNode = Fn(() => {
    const P = positionWorld, N = normalize(N0).toVar(), V = normalize(cameraPosition.sub(P)), id = floor(C.y.mul(8).add(.5)).toVar(), prm = C.z, ao = C.x.mul(C.x).toVar(), uvw = vec2(UV0.x, UV0.y.oneMinus()).toVar();
    // everything that needs derivatives is evaluated before branching
    const side = abs(N.y).lessThan(.7), wc = select(side, vec2(P.x.mul(N.z).sub(P.z.mul(N.x)), P.y), P.xz).toVar();
    const n1 = noise(wc.mul(vec2(.021, .012))).toVar(), n2 = noise(wc.mul(.17)).toVar(), glowN = noise(P.xz.mul(.0021)).toVar();
    const fw = max(fwidth(uvw), 1e-4).toVar(), fwc = max(fwidth(wc), 1e-4).toVar();
    const kind = floor(prm.mul(4)).toVar(), shift = select(S.w.lessThan(-.5), 0, select(kind.lessThan(1.5), floor(S.x.mul(4)).mul(.25), floor(S.x.mul(16)).mul(.0625)));   // track furniture (w = -1) always shows its own sign
    const sg = texture(atlas, vec2(uvw.x.add(shift), uvw.y)).rgb.toVar();
    const out = vec3(0).toVar(), R = reflect(V.negate(), N).toVar(), fres = pow(float(1).sub(max(dot(N, V), 0)), 5).mul(.92).add(.045).toVar();
    // light rising from the streets, tinted by district
    const tint = mix(mix(vec3(1, .30, .55), vec3(.25, .72, 1), smoothstep(.35, .6, glowN.r)), vec3(1, .55, .22), smoothstep(.55, .8, glowN.g)).toVar();
    const street = exp(max(P.y.sub(base), 0).div(-30)).mul(.55).add(exp(max(P.y.sub(base), 0).div(-120)).mul(.12)).toVar();
    const amb = vec3(.020, .024, .042).mul(N.y.mul(.5).add(.75)).add(tint.mul(street).mul(float(.36).sub(N.y.mul(.22)))).mul(ao).add(U.flash.mul(vec3(.12, .15, .24)).mul(max(N.y.mul(.6).add(.5), 0)));
    const envc = haze(R).mul(1.6).add(tint.mul(street).mul(smoothstep(.25, -.5, R.y)).mul(.30));

    If(id.equal(1).or(id.equal(3)), () => { // ---------- glazing
      const curtain = id.equal(3), cell = floor(uvw).toVar(), f = fract(uvw).toVar(), sd = S.x.mul(91.7).add(prm.mul(37));
      const far = smoothstep(.22, .75, max(fw.x, fw.y)).toVar();
      const mg = select(curtain, vec2(.035, .055), mix(vec2(.14, .20), vec2(.05, .26), step(.4, prm))).toVar(), top = select(curtain, .035, .10);
      const wx = smoothstep(mg.x.sub(fw.x), mg.x.add(fw.x), f.x).mul(smoothstep(mg.x.sub(fw.x), mg.x.add(fw.x), f.x.oneMinus())), wy = smoothstep(mg.y.sub(fw.y), mg.y.add(fw.y), f.y).mul(smoothstep(top.sub(fw.y), top.add(fw.y), f.y.oneMinus()));
      const win = wx.mul(wy).toVar(), h = hash3(cell.add(sd)).toVar(), hf = hash(vec2(cell.y, sd)).toVar(), grp = hash(vec2(floor(cell.x.div(5)), cell.y.add(sd))).toVar();
      const litA = S.y.mul(select(curtain, .8, 1)).mul(mix(.35, 1.5, grp)).add(step(.93, hf).mul(.6)), lit = step(h.x, litA).toVar();
      // interior mapping: a furnished room behind every pane
      const tg = normalize(cross(vec3(0, 1, 0), N)), rd = vec3(dot(V, tg).negate().div(3.4), V.y.negate().div(3.8), max(dot(V, N), .06).div(5.2)).toVar();
      const inv = vec3(1).div(max(abs(rd), 1e-4)), tx = select(rd.x.greaterThan(0), f.x.oneMinus(), f.x).mul(inv.x), ty = select(rd.y.greaterThan(0), f.y.oneMinus(), f.y).mul(inv.y), tz = inv.z, tt = min(tx, min(ty, tz)).toVar();
      const hp = vec3(f, 0).add(rd.mul(tt)).toVar(), back = step(tz, min(tx, ty)), ceil_ = step(ty, min(tx, tz)).mul(step(0, rd.y)), flr = step(ty, min(tx, tz)).mul(step(rd.y, 0));
      const lampS = smoothstep(.16, .10, abs(hp.x.sub(.5))).mul(smoothstep(.42, .34, abs(hp.z.sub(.5)))), furn = step(hp.y, hash(vec2(floor(hp.x.mul(6)), cell.x.add(cell.y.mul(7)))).mul(.42)).mul(back), art = step(abs(hp.x.sub(h.y)), .12).mul(step(abs(hp.y.sub(.62)), .13)).mul(back);
      const depthL = mix(1, .42, hp.z).mul(mix(.55, 1, hp.y));
      const temp = mix(vec3(1, .60, .28), mix(vec3(1, .84, .62), vec3(.62, .82, 1), step(.72, h.y)), smoothstep(.35, .5, h.y)).toVar(); temp.assign(mix(temp, neonColor(h.z), step(.93, h.z)));
      const room = temp.mul(depthL.mul(mix(.55, 1.05, h.z)).mul(float(1).sub(furn.mul(.75))).mul(float(1).sub(flr.mul(.45))).add(ceil_.mul(lampS).mul(5)).add(art.mul(.5)));
      const blind = step(.62, h.y.mul(.5).add(h.z.mul(.5))).mul(step(h.z.mul(.8), f.y)), slats = sin(f.y.mul(120)).mul(.2).add(.8);
      const inside = mix(room, temp.mul(.62).mul(slats), blind).mul(lit).add(vec3(.004, .006, .010).add(temp.mul(.006))).toVar();
      const avg = mix(vec3(1, .70, .42), vec3(.72, .82, 1), S.z).mul(litA.clamp(0, 1)).mul(.38);
      const glassC = mix(inside.mul(win), avg.mul(.62), far).mul(mix(.9, 1.35, S.w)).toVar();
      const refl = envc.mul(fres.mul(1.4)).mul(mix(win, .7, far)), frameC = mix(vec3(.030, .032, .038), vec3(.052, .050, .050), n1.r).mul(amb).mul(11).mul(mix(win.oneMinus(), .3, far));
      out.assign(glassC.mul(ao.mul(.5).add(.5)).add(refl).add(frameC));
    }).ElseIf(id.equal(2), () => { // ---------- neon tubing / LED strip
      const c = neonColor(fract(prm.add(floor(S.x.mul(3)).mul(select(S.w.lessThan(-.5), 0, .2))))), fl = step(.985, hash(vec2(floor(U.time.mul(14)), S.x))).mul(.7).oneMinus();
      out.assign(c.mul(5.2).mul(fl).add(.10));
    }).ElseIf(id.equal(4), () => { // ---------- screens and signs
      const scan = sin(uvw.y.mul(2600).add(U.time.mul(3))).mul(.06).add(.94), roll = smoothstep(.06, 0, abs(fract(uvw.y.mul(1.7).sub(U.time.mul(.11)).add(S.x)).sub(.5))).mul(.35), fl = step(.992, hash(vec2(floor(U.time.mul(11)), S.x.add(prm)))).mul(.6).oneMinus();
      out.assign(sg.mul(select(kind.lessThan(.5), 1.55, 3.2)).mul(scan.add(roll)).mul(fl).add(fres.mul(envc).mul(.5)));
    }).ElseIf(id.equal(5), () => { // ---------- luminaires, shop interiors
      const c = mix(mix(vec3(1, .72, .42), vec3(.55, .85, 1), step(.45, prm)), vec3(1, .35, .65), step(.8, prm)); const shelf = select(S.w.lessThan(-.5), 1, n2.g.mul(1.2).add(.2).mul(step(.12, fract(wc.x.mul(.31))).mul(.7).add(.3)));
      out.assign(select(S.w.lessThan(-.5), S.xyz.mul(9), c.mul(1.25).mul(shelf)));
    }).Else(() => { // ---------- cladding, metalwork
      const seam = smoothstep(fwc.x.mul(1.2).add(.012), .0, abs(fract(wc.x.div(2.4)).sub(.5)).mul(2.4)).mul(smoothstep(.5, .1, fwc.x)).max(smoothstep(fwc.y.mul(1.2).add(.012), 0, abs(fract(wc.y.div(1.9)).sub(.5)).mul(1.9)).mul(smoothstep(.5, .1, fwc.y)));
      const metal = id.greaterThan(5.5), streak = smoothstep(.45, .8, n1.r).mul(.5), alb = mix(vec3(.10, .105, .118), vec3(.050, .048, .052), streak.add(n2.g.mul(.35))).mul(select(metal, .55, 1)).mul(seam.mul(.55).oneMinus()).toVar();
      const wetN = normalize(N.add(vec3(n2.b.sub(.5), 0, n2.a.sub(.5)).mul(.35)));
      const lampL = lampDiffuse(P, N), wet = pow(float(1).sub(max(dot(wetN, V), 0)), 4).mul(.5).add(.035);
      out.assign(alb.mul(amb.mul(3.2).add(lampL.mul(ao))).add(haze(reflect(V.negate(), wetN)).mul(1.4).add(tint.mul(street).mul(.22)).mul(wet).mul(ao)));
      out.addAssign(U.tunnel.mul(alb).mul(U.lampC.element(0).xyz).mul(.012).mul(ao));
    });
    return vec4(fogged(out, P), 1);
  })();
  return m;
}

function instanced(geo, mat, cap) {
  const g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const k of ['position', 'normal', 'uv', 'color']) if (geo.attributes[k]) g.setAttribute(k, geo.attributes[k]);
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 2), 2));
  for (const k of ['iA', 'iQ', 'iS']) { const a = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); }
  g.instanceCount = 0; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.matrixAutoUpdate = false; return m;
}
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3();
export function trackQuat(f, flat = false) { // kit local: +x along the track, +y up, +z right
  if (flat) { const h = Math.hypot(f.tx, f.tz); X.set(f.tx / h, 0, f.tz / h); Y.set(0, 1, 0); Z.set(-f.tz / h, 0, f.tx / h); } else { X.set(f.tx, f.ty, f.tz); Y.set(f.ux, f.uy, f.uz); Z.set(f.rx, f.ry, f.rz); }
  _m.makeBasis(X, Y, Z); return new THREE.Quaternion().setFromRotationMatrix(_m);
}

// One geometry per tower holding all its cables. The modelled cable keeps its sockets at both ends and only its middle is stretched.
function stayGeometry(src, tower) {
  const f = frame(tower), list = STAYS.filter(s => s.tower === tower), P = src.attributes.position, N = src.attributes.normal, C = src.attributes.color, I = src.index, n = P.count, half = DIM.stayLength / 2, pos = new Float32Array(n * 3 * list.length), nor = new Float32Array(pos.length), col = new Float32Array(n * 4 * list.length), idx = new Uint32Array(I.count * list.length), a = new THREE.Vector3(), d = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), v = new THREE.Vector3();
  list.forEach((st, k) => { a.set(st.a[0] - f.x, st.a[1] - f.y, st.a[2] - f.z); d.set(st.b[0] - st.a[0], st.b[1] - st.a[1], st.b[2] - st.a[2]); const L = d.length(); d.divideScalar(L); w.crossVectors(d, v.set(0, 1, 0)).normalize(); u.crossVectors(w, d);
    for (let i = 0; i < n; i++) { const x = P.getX(i), o = (k * n + i) * 3; v.copy(a).addScaledVector(d, x > half - .01 ? x + L - DIM.stayLength : x).addScaledVector(u, P.getY(i)).addScaledVector(w, P.getZ(i)).toArray(pos, o); v.set(0, 0, 0).addScaledVector(d, N.getX(i)).addScaledVector(u, N.getY(i)).addScaledVector(w, N.getZ(i)).toArray(nor, o); col.set([C.getX(i), C.getY(i), C.getZ(i), 1], (k * n + i) * 4); }
    for (let i = 0; i < I.count; i++) idx[k * I.count + i] = I.getX(i) + k * n; });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 4)); g.setIndex(new THREE.BufferAttribute(idx, 1)); return g;
}
// cables near ground that buildings and billboards must keep clear of: [x, y, z] every few metres
const STRUNG = STAYS.flatMap(({ a, b }) => Array.from({ length: 13 }, (_, i) => a.map((v, k) => v + (b[k] - v) * i / 12)));

// air traffic lanes: start x, height, start z, direction x, z; each runs LANE metres and towers taller than the lane leave it a corridor
export const LANE = 3400, LANES = [[-1500, 95, 380, 1, 0], [-1500, 120, 392, -1, 0], [450, 130, -900, 0, 1], [466, 150, -900, 0, -1], [-1500, 170, -140, 1, 0], [-640, 110, -900, 0, 1], [-628, 128, -900, 0, -1], [600, 190, -900, .25, .97], [-1500, 85, 1110, 1, .08], [1480, 140, -900, 0, 1]];
const CORRIDOR = LANES.map(([x, y, z, dx, dz]) => { const l = Math.hypot(dx, dz); return { x: x + 2.5, y, z: z + 2.5, dx: Math.abs(dx) / l, dz: Math.abs(dz) / l }; });

export function buildCity(gltf, scene, atlas) {
  const mat = cityMaterial(atlas), G = {}; gltf.scene.traverse(o => { if (o.isMesh) G[o.name] = o.geometry; });
  TOWERS.forEach((s, i) => { G['p_pylon_stays' + i] = stayGeometry(G.p_stay, s); });
  const items = {}; const put = (n, x, y, z, s, q, seed) => (items[n] ??= []).push({ x, y, z, s, q, seed, r: G[n].boundingSphere?.radius ?? 1 });
  for (const n in G) { G[n].computeBoundingSphere(); G[n].computeBoundingBox(); }
  let sd = 1234; const r = () => (sd = (sd * 16807) % 2147483647) / 2147483647, pick = a => a[(r() * a.length) | 0];
  const placed = [], foot = n => { const b = G[n].boundingBox; return Math.hypot(Math.min(b.max.x, -b.min.x), Math.min(b.max.z, -b.min.z)); };
  const trackDist = (x, z) => { let d = 1e9; for (let i = 0; i < T.N; i += 6) d = Math.min(d, (T.X[i] - x) ** 2 + (T.Z[i] - z) ** 2); return Math.sqrt(d); };
  const seed = () => [r(), .16 + r() * .34, r(), r()];
  const tryPlace = (n, x, z, s, yaw, gap = 0) => {
    if (inBay(x, z, 30)) return false; const b = G[n].boundingBox, hx = Math.max(b.max.x, -b.min.x) * s, hz = Math.max(b.max.z, -b.min.z) * s, c = Math.cos(yaw), si = Math.sin(yaw), rad = Math.min(hx, hz);
    for (let i = 0; i < T.N; i += 5) { const dx = T.X[i] - x, dz = T.Z[i] - z; if (dx * dx + dz * dz > 12000) continue; const lx = Math.abs(dx * c - dz * si), lz = Math.abs(dx * si + dz * c); if (lx < hx + HALF + 3.4 + gap && lz < hz + HALF + 3.4 + gap && Math.hypot(Math.max(lx - hx, 0), Math.max(lz - hz, 0)) < HALF + 3.4 + gap) return false; }
    for (const p of STRUNG) { const dx = p[0] - x, dz = p[2] - z; if (Math.hypot(Math.max(Math.abs(dx * c - dz * si) - hx, 0), Math.max(Math.abs(dx * si + dz * c) - hz, 0)) < 2.5) return false; }
    for (const l of CORRIDOR) { if (b.max.y * s < l.y - 5) continue; const px = l.x - x, pz = l.z - z; if (Math.abs(px * l.dz - pz * l.dx) > Math.hypot(hx, hz) + 9) continue; const u = -(px * l.dx + pz * l.dz); for (let k = -90; k <= 90; k += 6) { const dx = px + l.dx * (u + k), dz = pz + l.dz * (u + k); if (Math.abs(dx * c - dz * si) < hx + 6 && Math.abs(dx * si + dz * c) < hz + 6) return false; } }
    for (const p of placed) if ((p[0] - x) ** 2 + (p[1] - z) ** 2 < (p[2] + rad) ** 2 * .92) return false;
    placed.push([x, z, rad]); put('b_' + n.slice(2), x, r() * -3, z, s, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), seed()); return true;
  };
  const near = ['b_megablock', 'b_market', 'b_midrise', 'b_slab', 'b_midrise', 'b_cantilever', 'b_megablock'], tall = ['b_finned', 'b_twisted', 'b_twin', 'b_diagrid', 'b_cylinder', 'b_slab', 'b_finned', 'b_cantilever', 'b_twisted'];
  // landmarks first
  tryPlace('b_spire', -330, 640, 1.45, .3); tryPlace('b_arcology', -1010, 990, 1.25, 0); tryPlace('b_spire', 1010, -60, 1.1, .1); tryPlace('b_arcology', 330, 560, 1.7, .4); tryPlace('b_arcology', -260, -260, 1.5, 0); tryPlace('b_twin', 560, 760, 1.3, 1.1);
  // canyon walls hug the road, then taller rows step up behind
  for (const [d0, step, set, sc] of [[0, 15, near, [.85, 1.15]], [44, 26, tall, [.9, 1.35]], [110, 34, tall, [1.1, 1.7]]]) for (let s = 0; s < T.N; s += step) for (const side of [-1, 1]) {
    const f = frame(s + r() * 8), hi = f.y > 22, n = pick(hi && d0 === 0 ? tall : set), sz = (sc[0] + r() * (sc[1] - sc[0])) * (hi && d0 === 0 ? 1.0 : 1), b = G[n].boundingBox, dep = Math.max(b.max.z, -b.min.z) * sz, d = side * (HALF + 5.5 + dep + d0 + r() * 5);
    tryPlace(n, f.x + f.rx * d, f.z + f.rz * d, sz, -Math.atan2(f.tz, f.tx) + (side > 0 ? 0 : Math.PI), .6);
  }
  for (let k = 0; k < 1500; k++) { const x = -2100 + r() * 4200, z = -1050 + r() * 3300; if (trackDist(x, z) > 90) tryPlace(pick(tall), x, z, 1 + r() * 1.1, Math.floor(r() * 4) * Math.PI / 2 + r() * .1); }
  for (let k = 0; k < 130; k++) { const a = k / 130 * Math.PI * 2, R = 1.12 + r() * .35; tryPlace(k % 9 === 0 ? 'b_spire' : pick(tall), 1290 + Math.cos(a) * 860 * R, 600 + Math.sin(a) * 760 * R, 1.3 + r() * 1.5, a); }

  // --- trackside furniture
  const prop = (n, s, d = 0, h = 0, seed = [0, 0, 0, -1], flip = false, scale = 1, flat = false) => { const f = frame(s), p = at(s, d, h), q = trackQuat(f, flat); if (flip) q.multiply(_q.setFromAxisAngle(Y.set(0, 1, 0), Math.PI)); put(n, p[0], p[1], p[2], scale, q.clone(), seed); };
  for (let s = 0; s < T.N; s += LAMP / 2) if (!inRange(s, TUNNEL)) { const c = lampColor(s), even = Math.round(s / (LAMP / 2)) % 2 === 0; prop('p_lamp', s, (even ? 1 : -1) * (HALF + 1.5), 0, [...c, -1], even); }
  for (let s = TUNNEL[0] + 7; s <= TUNNEL[1]; s += 14) prop('p_tunnel', s, 0, 0, [...lampColor(s), -1]);
  const gants = []; for (let s = 150; s < T.N; s += 196) if (!inRange(s, [TUNNEL[0] - 30, TUNNEL[1] + 30]) && Math.abs(s - START) > 90) { prop('p_gantry', s, 0, 0, [...lampColor(s), -1]); gants.push(s); }
  TOWERS.forEach((s, i) => { const f = frame(s); prop('p_pylon', s, 0, 0, [...lampColor(s), -1], false, 1, true); put('p_pylon_stays' + i, f.x, f.y, f.z, 1, new THREE.Quaternion(), [0, 0, 0, -1]); });
  for (const st of STAYS) prop('p_anchor', st.s, st.side * (HALF + DIM.anchorD), DIM.anchorH, [0, 0, 0, -1], st.side < 0);
  for (let s = 0; s < T.N; s += 42) if (frame(s).y > 7) prop('p_pier', s, 0, -.4, [0, 0, 0, -1], false, 1, true);
  for (const s of [START + 420, START + 640, 2300, 2520, HAIRPIN[1] + 160, HAIRPIN[1] + 420, 5100, 5420]) if (!inBay(frame(s).x, frame(s).z, 40)) prop('p_skybridge', s, 0, 15 + (s % 7), [r() * .24, .8, r(), .5]);
  for (let s = 60; s < T.N; s += 118) { const k = T.K[Math.floor(wrapS(s + 30))]; if (!inRange(s, [TUNNEL[0] - 20, TUNNEL[1] + 20])) { const d = (k > 0 ? -1 : 1) * (HALF + 9.4), sd = [r(), 0, 0, 0], p = at(s, d, 10); if (!STRUNG.some(q => Math.hypot(q[0] - p[0], q[2] - p[2]) < 9.5 && q[1] < p[1] + 12)) prop('p_billboard', s, d, -3.2, sd); } }
  prop('p_start', START, 0, 0, [0, 0, 0, -1]); for (let i = 0; i < 4; i++) prop('p_stand', START + 28 + i * 42, -(HALF + 4), -.6, [0, 0, 0, -1], true);

  // automatic LOD: triangles ordered by visual weight, distant towers draw only the heaviest ones
  const lodGeo = g => { const I = g.index.array, P = g.attributes.position.array, C = g.attributes.color, n = I.length / 3, w = new Float32Array(n), a = [0, 0, 0], v = (i, k) => P[i * 3 + k]; let sum = 0;
    for (let t = 0; t < n; t++) { const [i, j, k] = [I[t * 3], I[t * 3 + 1], I[t * 3 + 2]], e = [0, 1, 2].map(q => v(j, q) - v(i, q)), f = [0, 1, 2].map(q => v(k, q) - v(i, q)); a[0] = e[1] * f[2] - e[2] * f[1]; a[1] = e[2] * f[0] - e[0] * f[2]; a[2] = e[0] * f[1] - e[1] * f[0]; const id = Math.round(C.getY(i) * 8); w[t] = Math.hypot(...a) * (id === 2 ? 40 : id === 4 ? 12 : 1); sum += w[t]; }
    const ord = Array.from(w.keys()).sort((x, y) => w[y] - w[x]), out = []; let acc = 0; for (const t of ord) { if (acc > sum * .985) break; acc += w[t]; out.push(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]); } const o = new THREE.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.setIndex(out); return o; };
  const meshes = [], groups = []; let tris = 0, count = 0; const LODD = 380;
  for (const n in items) { const L = items[n], big = n[0] === 'b', mk = (geo, far) => { const m = instanced(geo, mat, L.length); m.name = n + (far ? '_lod' : ''); m.renderOrder = big ? 0 : -1; scene.add(m); meshes.push(m); return m; }; groups.push({ list: L, big, name: n, near: mk(G[n], false), far: big ? mk(lodGeo(G[n]), true) : null }); count += L.length; tris += L.length * G[n].index.count / 3; }
  const fill = (m, list) => { const g = m.geometry, A = g.attributes.iA.array, Q = g.attributes.iQ.array, S = g.attributes.iS.array; let n = 0; for (const o of list) { A.set([o.x, o.y, o.z, o.s], n * 4); Q.set([o.q.x, o.q.y, o.q.z, o.q.w], n * 4); S.set(o.seed, n * 4); n++; } g.instanceCount = n; m.visible = n > 0; for (const k of ['iA', 'iQ', 'iS']) g.attributes[k].needsUpdate = true; return n * g.index.count / 3; };
  // hover traffic: the modelled cars ride inside the light lanes that sky.js draws, on the same clock
  const fly = instanced(G.p_flyer, mat, 48); fly.name = 'p_flyer'; scene.add(fly); meshes.push(fly);
  const traffic = (cam, t, cars) => { const list = []; for (const o of cars) { const run = (o.r * LANE + t * o.v) % LANE, st = o.dx + o.dz < -.01 ? LANE : 0, x = o.x + o.dx * run + Math.abs(o.dx) * st, z = o.z + o.dz * run + Math.abs(o.dz) * st, d = Math.hypot(x - cam.x, o.y - cam.y, z - cam.z); if (d < 520) list.push({ x, y: o.y, z, s: 1.55, q: o.q, seed: o.seed, d }); } list.sort((a, b) => a.d - b.d); list.length = Math.min(list.length, 48); fill(fly, list); fly.userData = { nAll: list.length, nMid: list.length, nNear: 0 }; };
  const barrier = buildBarrier(G, scene); meshes.push(...barrier.meshes);
  const upto = (l, d) => l.findLastIndex(o => o.d < d) + 1;
  // CPU visibility: compact each instance list to what the current view needs, nearest first for early depth rejection
  const update = (cam, fx, fz) => { let vis = 0; for (const { list, big, name, near, far } of groups) { const max = big ? 2700 : name.startsWith('p_pylon') ? 2500 : 900, keep = [];
    for (const o of list) { const dx = o.x - cam.x, dz = o.z - cam.z, d = Math.hypot(dx, dz), R = o.r * o.s; if (d > max + R || (d > 190 + R && dx * fx + dz * fz < d * .42 - R)) continue; o.d = d - R; keep.push(o); }
    keep.sort((a, b) => a.d - b.d); const cut = far ? upto(keep, LODD) : keep.length, a = keep.slice(0, cut), b = keep.slice(cut); vis += fill(near, a); near.userData = { nAll: a.length, nMid: upto(a, 450), nNear: upto(a, 260) }; if (far) { vis += fill(far, b); far.userData = { nAll: b.length, nMid: upto(b, 1300), nNear: 0 }; } } return vis + barrier.update(cam, fx, fz); };
  const range = k => { for (const m of meshes) { const n = m.userData[k] || 0; m.geometry.instanceCount = n; m.visible = n > 0; } };   // nearest-first lists let each pass draw only the reach it needs
  return { mat, atlas, update, traffic, range, stats: { instances: count, tris }, meshes, G, gants };
}
