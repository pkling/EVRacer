// HDR pipeline: velocity reconstruction -> motion blur -> analytic light scattering -> bloom -> lens -> film.
import * as THREE from 'three/webgpu';
import { pass, texture, uniform, uv, vec2, vec3, vec4, float, Fn, rtt, length, max, min, mix, abs, dot, smoothstep, clamp, fract, select, screenCoordinate, normalize, sqrt, atan, exp, pow, sin, cos, step, mat3, screenSize, sign } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { fxaa } from 'three/addons/tsl/display/FXAANode.js';
import { U, NL, transmit } from './common.js';

export function buildPost(renderer, scene, camera, { samples = 4, taps = 10 } = {}) {
  const P = { invVP: uniform(new THREE.Matrix4()), prevVP: uniform(new THREE.Matrix4()), shutter: uniform(.6), camP: uniform(new THREE.Vector3()), radial: uniform(0), ca: uniform(0), vig: uniform(1), expo: uniform(1.15), hit: uniform(0), fade: uniform(1), wheel: uniform(0), grain: uniform(1), scat: uniform(.00032), bloomK: uniform(1), aspect: uniform(1.777) };
  const sp = pass(scene, camera, { samples, type: THREE.HalfFloatType }), col = sp.getTextureNode(), dep = sp.getTextureNode('depth');
  const worldAt = q => { const h = P.invVP.mul(vec4(q.x.mul(2).sub(1), q.y.oneMinus().mul(2).sub(1), dep.sample(q).x, 1)); return h.xyz.div(h.w); };
  // rg = screen velocity over the exposure, b = 1 on the car, a = view distance
  const vel = rtt(Fn(() => {
    const q = uv(), W = worldAt(q).toVar(), l = U.visInv.mul(vec4(W, 1)).xyz.toVar(), isCar = step(abs(l.x), U.box.x).mul(step(abs(l.z), U.box.y)).mul(step(U.box.z, U.carInv.mul(vec4(W, 1)).y)).mul(step(l.y, U.box.w));
    // wheels: rotate the sample point back around its hub so spokes smear as they spin
    const ax = select(l.x.greaterThan(0), U.hubs.x, U.hubs.y), wx = l.x.sub(ax), wy = l.y.sub(U.hubs.z), inW = step(length(vec2(wx, wy)), U.hubs.w).mul(step(U.slab.x, abs(l.z))).mul(step(abs(l.z), U.slab.y)), a = clamp(P.wheel, -.55, .55), c = cos(a), s = sin(a), lw = vec3(ax.add(wx.mul(c).sub(wy.mul(s))), wx.mul(s).add(wy.mul(c)).add(U.hubs.z), l.z), lp = mix(l, lw, inW);
    const prevW = mix(W, U.visPrev.mul(vec4(lp, 1)).xyz, isCar), h = P.prevVP.mul(vec4(prevW, 1)), pq = vec2(h.x.div(h.w).mul(.5).add(.5), h.y.div(h.w).mul(-.5).add(.5));
    const v = select(h.w.greaterThan(.01), q.sub(pq), vec2(0)).mul(P.shutter).toVar(), m = length(v), cap = mix(.060, .014, isCar); return vec4(v.mul(mix(1, .35, isCar.mul(inW.oneMinus()))).mul(min(m, cap).div(max(m, 1e-6))), isCar, min(length(W.sub(P.camP)), 4000)); })(), null, null, { type: THREE.HalfFloatType });
  vel.value.minFilter = vel.value.magFilter = THREE.NearestFilter;
  const ign = p => fract(fract(dot(p, vec2(.06711056, .00583715))).mul(52.9829189));
  const blurred = Fn(() => {
    const q = uv(), v0 = vel.sample(q).toVar(), c0 = clamp(col.sample(q).rgb, 0, 40).toVar(), j = ign(screenCoordinate.xy).toVar(), rad = q.sub(vec2(.5, .47)), v = v0.xy.add(rad.mul(P.radial).mul(dot(rad, rad)).mul(v0.z.oneMinus())).toVar(), s = c0.toVar(), w = float(1).toVar();
    for (let i = 0; i < taps; i++) { const t = float(i).add(j).div(taps).sub(.5), qq = clamp(q.add(v.mul(t)), .001, .999), vv = vel.sample(qq), k = step(abs(vv.z.sub(v0.z)), .5).toVar(); s.addAssign(clamp(col.sample(qq).rgb, 0, 40).mul(k)); w.addAssign(k); }
    let c = s.div(w);
    // closed-form in-scattering of the nearest lamps through rain haze
    const W = worldAt(q), D = W.sub(P.camP), L = min(length(D), 220), rd = normalize(D); let g = vec3(0);
    for (let i = 0; i < NL; i++) { const o = P.camP.sub(U.lampP.element(i).xyz), b = dot(rd, o), h = sqrt(max(dot(o, o).sub(b.mul(b)), .35)); g = g.add(U.lampC.element(i).xyz.mul(atan(L.add(b).div(h)).sub(atan(b.div(h)))).div(h)); }
    return vec4(c.add(g.mul(P.scat).mul(U.tunnel.mul(-.55).add(1))), 1); });
  const hdr1 = rtt(blurred(), null, null, { type: THREE.HalfFloatType });
  // short second pass along the same direction turns the dither of the first into a smooth streak
  const hdr = rtt(Fn(() => { const q = uv(), v0 = vel.sample(q).toVar(), s = hdr1.sample(q).rgb.toVar(), w = float(1).toVar(), j = ign(screenCoordinate.xy.add(37)); for (let i = 0; i < 4; i++) { const qq = clamp(q.add(v0.xy.mul(float(i).add(j).div(4).sub(.5)).mul(2.2 / taps)), .001, .999), k = step(abs(vel.sample(qq).z.sub(v0.z)), .5).toVar(); s.addAssign(hdr1.sample(qq).rgb.mul(k)); w.addAssign(k); } return vec4(s.div(w), 1); })(), null, null, { type: THREE.HalfFloatType });
  const bl = bloom(hdr, .42, .72, .95);
  const M = (v, a, b, c) => vec3(dot(v, vec3(...a)), dot(v, vec3(...b)), dot(v, vec3(...c)));   // explicit rows: no matrix-order ambiguity
  const aces = c => { const v = M(c, [.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]).toVar(), a = v.mul(v.add(.0245786)).sub(.000090537), b = v.mul(v.mul(.983729).add(.4329510)).add(.238081); return clamp(M(a.div(b), [1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]), 0, 1); };
  const film = Fn(() => {
    const q0 = uv(), c = q0.sub(.5), r2 = dot(c, c), q = q0.add(c.mul(r2).mul(P.radial).mul(-.05)).toVar(), off = c.mul(r2).mul(P.ca);
    const hr = hdr.sample(q.add(off)).r, hg = hdr.sample(q).g, hb = hdr.sample(q.sub(off)).b; let x = vec3(hr, hg, hb).add(bl.rgb.mul(P.bloomK)).mul(P.expo);
    x = x.mul(mix(1, smoothstep(.95, .12, length(c.mul(vec2(1, .82)))), .62)); x = x.add(vec3(.5, .02, .03).mul(P.hit).mul(r2));
    let y = aces(x.mul(1.35)); const lum = dot(y, vec3(.2126, .7152, .0722)); y = mix(vec3(lum), y, 1.12); y = mix(y, y.mul(vec3(.94, 1.0, 1.10)), smoothstep(.4, 0, lum)); y = clamp(y, 0, 1);
    y = select(y.lessThanEqual(vec3(.0031308)), y.mul(12.92), pow(max(y, 1e-5), vec3(1 / 2.4)).mul(1.055).sub(.055)); return vec4(y, 1); });
  const ldr = rtt(film()), pipe = new THREE.RenderPipeline(renderer); pipe.outputColorTransform = false;
  // FXAA softens fine detail: put it back against the four neighbours, held to their range so edges get no halo
  const sharp = () => { const q = uv(), d = vec2(1).div(screenSize), a = fxaa(ldr).rgb.toVar(), n = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(o => ldr.sample(q.add(d.mul(vec2(...o)))).rgb.toVar()), lo = n.reduce((x, y) => min(x, y), a), hi = n.reduce((x, y) => max(x, y), a); return clamp(a.add(a.sub(n[0].add(n[1]).add(n[2]).add(n[3]).mul(.25)).mul(.6)), lo, hi); };
  pipe.outputNode = Fn(() => { const a = sharp(), n = fract(sin(dot(screenCoordinate.xy.add(fract(U.time).mul(917)), vec2(12.9898, 78.233))).mul(43758.5453)).sub(.5); return vec4(a.add(n.mul(.015).mul(P.grain)).mul(P.fade), 1); })();
  const vp = new THREE.Matrix4(), pvp = new THREE.Matrix4(); let has = false;
  return { P, pipe, sp, render(dt) { camera.updateMatrixWorld(); vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); if (!has) { pvp.copy(vp); has = true; } P.prevVP.value.copy(pvp); P.invVP.value.copy(vp).invert(); P.camP.value.copy(camera.position); pvp.copy(vp); pipe.render(); }, cut() { has = false; } };
}
