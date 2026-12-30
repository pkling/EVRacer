// Sky dome, bay water, street level, lamp cones, searchlights, air traffic and the hologram koi.
import * as THREE from 'three/webgpu';
import { attribute, positionLocal, positionWorld, normalLocal, cameraPosition, vec2, vec3, vec4, float, Fn, normalize, dot, floor, fract, fwidth, smoothstep, mix, max, abs, select, sin, exp, pow, length, uv, varying, modelWorldMatrix, mod, cross } from 'three/tsl';
import { U, noise, hash, haze, transmit, fogged, LAYER } from './common.js';
import { T, LAMP, at, TUNNEL, inRange, lampColor } from './track.js';
import { mirrorSample } from './road.js';
import { BAY, LANE, LANES } from './city.js';

const add = (o = {}) => { const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, ...o }); m.fog = false; return m; };
export function buildSky(scene, mirror, G) {
  { const g = new THREE.SphereGeometry(3400, 48, 32), m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, depthWrite: false }); m.fog = false;
    m.positionNode = positionLocal.add(cameraPosition);
    m.colorNode = Fn(() => { const d = normalize(varying(positionLocal)), h = max(d.y, .015), p = d.xz.div(h.add(.12)), n = noise(p.mul(.035).add(U.time.mul(.0006))).r.mul(.6).add(noise(p.mul(.11).sub(U.time.mul(.0011))).r.mul(.4)), c = smoothstep(.34, .72, n), up = smoothstep(0, .12, d.y);
      const lit = mix(vec3(.12, .040, .095), vec3(.030, .075, .125), smoothstep(.3, .7, noise(p.mul(.013).add(.4)).r)); return vec4(haze(d).add(lit.mul(c).mul(exp(h.mul(-2.6))).mul(up).mul(.62)).add(U.flash.mul(vec3(.6, .7, 1)).mul(c).mul(up).mul(.5)), 1); })();
    const s = new THREE.Mesh(g, m); s.frustumCulled = false; s.renderOrder = 6; scene.add(s); }
  // street level: a carpet of traffic and light far below, and the black water of the bay
  { const g = new THREE.PlaneGeometry(7000, 7000).rotateX(-Math.PI / 2), m = new THREE.MeshBasicNodeMaterial(); m.fog = false;
    m.colorNode = Fn(() => { const P = positionWorld, V = normalize(cameraPosition.sub(P)), e = P.xz.sub(vec2(BAY[0], BAY[1])).div(vec2(BAY[2], BAY[3])), sd = dot(e, e).sub(1), water = smoothstep(.004, -.004, sd);
      const n = noise(P.xz.mul(.004)), n2 = noise(P.xz.mul(.021)), n3 = noise(P.xz.mul(.11));
      const road = (u, w) => { const L = fract(u.div(74)).sub(.5).mul(74), aa = max(fwidth(u), .3), b = smoothstep(aa.add(7), 5, abs(L)), dir = select(L.greaterThan(0), 1, -1), sp = fract(w.div(38).add(U.time.mul(dir).mul(.42)).add(hash(vec2(floor(u.div(74)), dir)))), car = smoothstep(.72, .98, sp).mul(smoothstep(2.2, .6, abs(abs(L).sub(3.2)))); return b.mul(.05).mul(vec3(1, .62, .34)).add(select(L.greaterThan(0), vec3(1, .86, .62), vec3(1, .08, .06)).mul(car).mul(1.6)); };
      const grid = road(P.x, P.z).add(road(P.z, P.x)), blocks = mix(vec3(.9, .22, .5), vec3(.15, .6, 1), smoothstep(.35, .65, n.r)).mul(smoothstep(.35, .95, n2.r)).mul(.10), city = grid.add(blocks);
      const w1 = noise(P.xz.mul(.031).add(U.time.mul(.012))).ba.sub(.5), w2 = noise(P.xz.mul(.0093).sub(U.time.mul(.006))).ba.sub(.5), wn = w1.add(w2), F = pow(float(1).sub(max(V.y, 0)), 4).mul(.9).add(.05);
      const wat = vec3(.002, .006, .010).add(select(U.mirrorOn.greaterThan(.5), mirrorSample(mirror.rt.texture, vec2(wn.x.mul(.045), wn.y.mul(.16)), float(.34), 5), haze(vec3(0, .2, 0))).mul(F)).add(haze(normalize(vec3(V.x.negate(), .12, V.z.negate()))).mul(F).mul(.25));
      return vec4(fogged(mix(city, wat, water), P), 1); })();
    const p = new THREE.Mesh(g, m); p.position.y = -3; p.frustumCulled = false; p.name = 'ground'; p.renderOrder = 4; scene.add(p); scene.userData.ground = p; }
  // rain-filled light cones hanging from every lamp
  { const cone = new THREE.CylinderGeometry(.5, 4.6, 9.6, 20, 6, true); cone.translate(0, -4.8, 0); const g = new THREE.InstancedBufferGeometry(); g.index = cone.index; for (const k of ['position', 'normal', 'uv']) g.setAttribute(k, cone.attributes[k]);
    const A = [], C = []; for (let k = 0; k * LAMP / 2 < T.N; k++) { const s = k * LAMP / 2; if (inRange(s, TUNNEL)) continue; const p = at(s, (k % 2 ? 1 : -1) * 5.7, 10.05); A.push(...p, k); C.push(...lampColor(s), 1); }
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute('iC', new THREE.InstancedBufferAttribute(new Float32Array(C), 4)); g.instanceCount = A.length / 4;
    const m = add(), iA = attribute('iA', 'vec4'), iC = varying(attribute('iC', 'vec4')); m.positionNode = positionLocal.add(iA.xyz); const nn = varying(normalLocal), v = varying(uv().y), sd = varying(iA.w);
    m.colorNode = Fn(() => { const P = positionWorld, V = normalize(cameraPosition.sub(P)), f = pow(abs(dot(normalize(nn), V)), 2.2), n = noise(vec2(P.x.add(P.z).mul(.09), P.y.mul(.03).add(U.time.mul(.5)).add(sd))).r, near = smoothstep(2, 14, length(cameraPosition.sub(P))); return vec4(iC.xyz.mul(f).mul(pow(v, 1.9)).mul(n.mul(.9).add(.35)).mul(.34).mul(near).mul(transmit(P)), 1); })();
    const o = new THREE.Mesh(g, m); o.frustumCulled = false; o.layers.set(LAYER.MAIN); scene.add(o); }
  // searchlights sweeping the cloud base
  { const c = new THREE.CylinderGeometry(26, 2.4, 900, 24, 1, true); c.translate(0, 450, 0); for (const [x, z, h] of [[-330, 640, 0], [1010, -60, 1], [330, 560, 2], [-1010, 990, 3], [1900, 900, 4]]) { const m = add(), nn = varying(normalLocal), v = varying(uv().y); const col = [vec3(.5, .75, 1), vec3(1, .5, .7)][h % 2]; m.colorNode = Fn(() => { const V = normalize(cameraPosition.sub(positionWorld)); return vec4(col.mul(pow(abs(dot(normalize(nn), V)), 2.5)).mul(pow(v.oneMinus(), 1.8)).mul(.085), 1); })(); const o = new THREE.Mesh(c, m); o.position.set(x, 120, z); o.onTick = t => o.rotation.set(Math.sin(t * .11 + h * 2) * .42, 0, Math.cos(t * .083 + h * 1.7) * .42); o.frustumCulled = false; scene.add(o); (scene.userData.tick ??= []).push(o); } }
  // air traffic: endless lanes of light between the towers
  { const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; for (const k of ['position', 'uv']) g.setAttribute(k, q.attributes[k]); const A = [], B = []; let sd = 5; const r = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    const cars = scene.userData.traffic = []; for (const [x, y, z, dx, dz] of LANES) for (let i = 0; i < 46; i++) { const l = Math.hypot(dx, dz), a = [x + r() * 5, y + r() * 7, z + r() * 5, r()], b = [dx / l, dz / l, 38 + r() * 14, r()]; A.push(...a); B.push(...b); cars.push({ x: a[0], y: a[1], z: a[2], r: a[3], dx: b[0], dz: b[1], v: b[2], q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.atan2(b[1], b[0])), seed: [b[3], .8, a[3], .5] }); }
    g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(A), 4)); g.setAttribute('iB', new THREE.InstancedBufferAttribute(new Float32Array(B), 4)); g.instanceCount = A.length / 4;
    const m = add(), a = attribute('iA', 'vec4'), b = attribute('iB', 'vec4'), dir = vec3(b.x, 0, b.y), run = mod(a.w.mul(LANE).add(U.time.mul(b.z)), LANE), start = select(b.x.add(b.y).lessThan(-.01), LANE, 0), c = vec3(a.xyz).add(dir.mul(run)).add(vec3(abs(b.x), 0, abs(b.y)).mul(start)).toVar(), V = normalize(cameraPosition.sub(c)), W = normalize(cross(dir, V)), away = dot(dir, V);
    m.positionNode = c.add(dir.mul(positionLocal.x.mul(11))).add(W.mul(positionLocal.y.mul(1.5))); const vu = varying(uv()), aw = varying(away), tw = varying(b.w);
    m.colorNode = Fn(() => { const p = vu.sub(.5).mul(2), core = exp(p.y.mul(p.y).mul(-9)).mul(smoothstep(1, .2, abs(p.x))); return vec4(mix(vec3(1, .10, .07), vec3(1, .88, .70), smoothstep(-.1, .1, aw)).mul(core).mul(2.6).mul(transmit(positionWorld)), 1); })(); const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); }
  // a pair of holographic koi circling above the district
  { const g = G.p_koi;
    for (const [cx, cy, cz, R, S, col, w, ph] of [[-960, 78, 1010, 190, 120, [1, .26, .10], .16, 0], [560, 150, 820, 260, 150, [.16, .62, 1], -.11, 2]]) { const m = add(), wag = sin(positionLocal.x.mul(5.2).add(U.time.mul(2.1))).mul(positionLocal.x.sub(.5).mul(-.075)); m.positionNode = positionLocal.add(vec3(0, 0, wag)); const nn = varying(modelWorldMatrix.mul(vec4(normalLocal, 0)).xyz), vu = varying(uv()), part = varying(attribute('color', 'vec4')), fv = part.y;
      m.colorNode = Fn(() => { const V = normalize(cameraPosition.sub(positionWorld)), f = pow(float(1).sub(abs(dot(normalize(nn), V))), 1.8), scan = smoothstep(.25, .6, fract(positionWorld.y.mul(.55).sub(U.time.mul(.7)))).mul(.65).add(.35), gx = vu.mul(vec2(46, 26)), sc = vec2(gx.x, gx.y.add(floor(gx.x).mul(.5))), sf = fract(sc).sub(vec2(0, .5)), scale = smoothstep(.10, .0, abs(length(sf).sub(.55))).mul(fv.oneMinus()), rays = smoothstep(.35, .5, abs(fract(vu.x.mul(9)).sub(.5))).mul(fv), patch = smoothstep(.50, .60, noise(vu.mul(vec2(.55, .4))).r);
        const eye = part.z, c = mix(vec3(...col), vec3(1, .85, .75), patch.mul(.30)); return vec4(c.mul(f.mul(1.5).add(scale.mul(.75)).add(rays.mul(.8)).add(.10).add(patch.mul(.22))).mul(scan).add(eye.mul(3)).mul(1.15).mul(transmit(positionWorld)), 1); })();
      const o = new THREE.Mesh(g, m); o.scale.setScalar(S); o.frustumCulled = false; o.onTick = t => { const a = t * w + ph; o.position.set(cx + Math.cos(a) * R, cy + Math.sin(t * .4 + ph) * 7, cz + Math.sin(a) * R); o.rotation.set(0, -a - Math.sign(w) * Math.PI / 2, -Math.sign(w) * 0); }; scene.add(o); scene.userData.tick.push(o); } }
}
