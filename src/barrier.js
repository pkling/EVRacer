// Barrier, fence and deck edge: a 4 m module modelled in Blender, repeated down both sides and bent along the road on the GPU.
import * as THREE from 'three/webgpu';
import { attribute, positionGeometry, normalLocal, positionWorld, cameraPosition, vec2, vec3, vec4, float, Fn, If, normalize, dot, cross, floor, fract, smoothstep, mix, min, max, abs, step, pow, sign, varying } from 'three/tsl';
import { U, noise, haze, fogged, lampDiffuse, lampSpec } from './common.js';
import { T, HALF, TUNNEL, frame, inRange } from './track.js';
export const MODULE = 4, NEAR = 90;   // module length; detailed model within NEAR metres

function material() {
  // iP: start xyz, curvature. iE: end xyz, side (+1 right). iR / iS: right-hand vector at start / end, then distance along the lap
  const iP = attribute('iP', 'vec4'), iE = attribute('iE', 'vec4'), iR = attribute('iR', 'vec4'), iS = attribute('iS', 'vec4'), x = positionGeometry.x, t = x.div(MODULE), side = iE.w;
  const R0 = normalize(mix(iR.xyz, iS.xyz, t)), F0 = normalize(iE.xyz.sub(iP.xyz)), U0 = normalize(cross(R0, F0)), D = side.mul(positionGeometry.z.add(HALF));
  const bow = iP.w.mul(x).mul(float(MODULE).sub(x)).mul(-.5).mul(float(1).sub(iP.w.mul(D)));   // the arc stands off its chord by k x (L - x) / 2
  const posN = mix(iP.xyz, iE.xyz, t).add(R0.mul(D.add(bow))).add(U0.mul(positionGeometry.y)), vN = varying(F0.mul(normalLocal.x).add(U0.mul(normalLocal.y)).add(R0.mul(side.mul(normalLocal.z)))), vIn = varying(R0.mul(side.negate()));
  const vH = varying(positionGeometry.y), vS = varying(iR.w.add(x)), vC = varying(attribute('color', 'vec4').xyz), vB = varying(vec2(iP.w, side));
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide }); m.fog = false;
  m.colorNode = Fn(() => {
    const P = positionWorld, h = vH, s = vS, C = vC, part = floor(C.y.mul(8).add(.5)), ao = C.x.mul(C.x), k = vB.x, side = vB.y, N1 = normalize(vN), V = normalize(cameraPosition.sub(P)), N = N1.mul(sign(dot(N1, V))).toVar();
    const n = noise(vec2(s.mul(.09), h.mul(.4))), n2 = noise(vec2(s.mul(.6), h.mul(.9))), run = noise(vec2(s.mul(.37), h.mul(.035))).g;   // rain streaks run down the casting
    const alb = mix(vec3(.17, .172, .18), vec3(.075, .07, .068), smoothstep(.35, .75, n.r).mul(.7).add(smoothstep(.5, 0, h).mul(.35))).mul(n2.g.mul(.3).add(.8)).mul(smoothstep(.45, .8, run).mul(.45).oneMinus()).mul(ao.mul(.7).add(.3));
    const L = lampDiffuse(P, N), wet = pow(float(1).sub(max(dot(N, V), 0)), 4).mul(.6).add(.04), R = V.negate().sub(N.mul(dot(V.negate(), N).mul(2)));
    const c = U.carInv.mul(vec4(P, 1)).xyz, hx = c.x.sub(U.nose.x), beam = smoothstep(.55, .12, abs(c.z).div(max(hx, .1))).mul(smoothstep(.3, 3.5, hx)).mul(30).div(hx.mul(hx).mul(.04).add(12)).mul(U.head), rr = c.sub(vec3(U.glow.x, .7, 0)), red = vec3(1, .03, .03).mul(U.brake.mul(2.4).add(.5)).div(dot(rr, rr).add(.4));
    const lit = alb.mul(L.add(vec3(.8, .9, 1).mul(beam)).add(red).add(haze(vec3(0, .3, 0)).mul(1.4)).add(U.tunnel.mul(U.lampC.element(0).xyz).mul(.008))).add(haze(R).mul(wet)).add(lampSpec(P, N, V, float(.35)).mul(.05));
    // chevrons on the outside of bends, brighter the tighter the corner
    const bend = smoothstep(.0024, .006, abs(k)).mul(step(k.mul(side), 0)), ph = fract(s.div(2.6).sub(abs(h.sub(.55)).mul(1.5)).sub(U.time.mul(.9))), chev = smoothstep(.42, .46, ph).mul(smoothstep(.96, .92, ph)).mul(step(.36, h)).mul(step(h, .76)).mul(step(part, .5)).mul(step(.3, dot(N1, vIn))).mul(bend);
    const pulse = pow(fract(s.div(48).sub(U.time.mul(1.9))), 6).mul(3).add(1), led = mix(vec3(.05, .62, 1), vec3(1, .06, .32), smoothstep(-.002, .002, k.mul(side).negate().sub(.0022)));
    const steel = mix(vec3(.05, .052, .058), vec3(.13, .135, .145), C.z).mul(L.mul(1.6).add(haze(vec3(0, .3, 0)).mul(2)).add(red).add(vec3(.8, .9, 1).mul(beam))).mul(ao).add(min(lampSpec(P, N, V, float(.3)), 12).mul(C.z.mul(.12).add(.12)).mul(ao)).add(haze(R).mul(wet).mul(ao));
    const stripe = mix(vec3(1, .36, .02), vec3(1, .05, .05), smoothstep(.006, .009, abs(k))).mul(chev).mul(3.6);
    const out = lit.add(stripe).toVar(); If(part.equal(1), () => out.assign(led.mul(3.4).mul(pulse))).ElseIf(part.equal(2), () => out.assign(lit.mul(.55).mul(ao.mul(.7).add(.3)))).ElseIf(part.equal(3), () => out.assign(alb.mul(.35).mul(vec3(.12, .08, .13)))).ElseIf(part.equal(4), () => out.assign(steel)).ElseIf(part.equal(5), () => out.assign(vec3(1, .34, .03).mul(beam.mul(1.6).add(.35))));
    return vec4(fogged(out, P), 1);
  })();
  m.positionNode = posN; return m;
}

export function buildBarrier(G, scene) {
  const n = T.N / MODULE, mat = material(), f = {}, F = Array.from({ length: n }, (_, i) => { const s = i * MODULE; frame(s, f); const a = { ...f }, e = { ...frame(s + MODULE, {}) }; return { a, e, k: frame(s + MODULE / 2, f).k, s, tn: inRange(s + MODULE / 2, TUNNEL) }; });
  const mk = (name, list) => { const g = new THREE.InstancedBufferGeometry(), src = G[name]; g.index = src.index; for (const k of ['position', 'normal', 'color']) g.setAttribute(k, src.attributes[k]); for (const k of ['iP', 'iE', 'iR', 'iS']) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(list.length * 4), 4).setUsage(THREE.DynamicDrawUsage)); const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.matrixAutoUpdate = false; m.renderOrder = -3; m.name = name; scene.add(m); return m; };
  const groups = ['p_barrier', 'p_barrier_tunnel'].map((name, q) => { const list = F.filter(o => !!q === o.tn).flatMap(o => [-1, 1].map(side => ({ ...o, side, x: o.a.x + o.a.rx * side * HALF, z: o.a.z + o.a.rz * side * HALF }))); return { list, near: mk(name, list), far: mk(name + '_far', list) }; });
  const fill = (m, list) => { const A = m.geometry.attributes; list.forEach(({ a, e, k, s, side }, i) => { A.iP.array.set([a.x, a.y, a.z, k], i * 4); A.iE.array.set([e.x, e.y, e.z, side], i * 4); A.iR.array.set([a.rx, a.ry, a.rz, s], i * 4); A.iS.array.set([e.rx, e.ry, e.rz, 0], i * 4); }); for (const k of ['iP', 'iE', 'iR', 'iS']) A[k].needsUpdate = true; m.geometry.instanceCount = list.length; m.visible = list.length > 0; return list.length * m.geometry.index.count / 3; };
  const upto = (l, d) => l.findLastIndex(o => o.d < d) + 1;
  // same contract as the city kit: nearest-first lists, so that each pass draws only the reach it needs
  const update = (cam, fx, fz) => { let tris = 0; for (const { list, near, far } of groups) { const keep = []; for (const o of list) { const dx = o.x - cam.x, dz = o.z - cam.z, d = o.d = Math.hypot(dx, dz); if (d < 1500 && (d < 70 || dx * fx + dz * fz > d * .3)) keep.push(o); } keep.sort((a, b) => a.d - b.d); const cut = upto(keep, NEAR), a = keep.slice(0, cut), b = keep.slice(cut); tris += fill(near, a) + fill(far, b); near.userData = { nAll: a.length, nMid: a.length, nNear: upto(a, 60) }; far.userData = { nAll: b.length, nMid: upto(b, 600), nNear: 0 }; } return tris; };
  return { meshes: groups.flatMap(g => [g.near, g.far]), update };
}
