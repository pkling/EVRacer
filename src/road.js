// Wet asphalt with planar reflections on a plane that follows the road under the car.
import * as THREE from 'three/webgpu';
import { attribute, positionWorld, cameraPosition, vec2, vec3, vec4, float, Fn, normalize, dot, floor, fract, fwidth, smoothstep, mix, max, min, abs, select, texture, step, sin, exp, pow, length, uv, screenUV, screenCoordinate, varying, sqrt } from 'three/tsl';
import { U, noise, hash, hash3, haze, fogged, LAYER } from './common.js';
import { T, HALF, LAMP, frame, START, TUNNEL, inRange, lampColor } from './track.js';

export class Mirror { // reflection camera; copes with sloped and banked road by re-fitting its plane every frame
  constructor(scale = .5) { this.scale = scale; this.rt = new THREE.RenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 0 }); this.rt.texture.minFilter = THREE.LinearMipmapLinearFilter; this.rt.texture.generateMipmaps = true; this.cam = new THREE.PerspectiveCamera(); this.cam.layers.enable(LAYER.CAR); this.n = new THREE.Vector3(0, 1, 0); this.p = new THREE.Vector3(); this.a = new THREE.Vector3(); this.b = new THREE.Vector3(); this.m = new THREE.Matrix4(); this.pl = new THREE.Plane(); this.c = new THREE.Vector4(); this.q = new THREE.Vector4(); this.size = new THREE.Vector2(); }
  render(renderer, scene, cam) {
    const { n, p, a, b, m, c, q, cam: v } = this; renderer.getDrawingBufferSize(this.size); this.rt.setSize(Math.max(2, Math.round(this.size.x * this.scale)), Math.max(2, Math.round(this.size.y * this.scale)));
    const cp = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld); a.subVectors(p, cp); if (a.dot(n) > 0) return; a.reflect(n).negate().add(p); m.extractRotation(cam.matrixWorld);
    b.set(0, 0, -1).applyMatrix4(m).add(cp); b.subVectors(p, b).reflect(n).negate().add(p); v.coordinateSystem = cam.coordinateSystem; v.position.copy(a); v.up.set(0, 1, 0).applyMatrix4(m).reflect(n); v.lookAt(b); v.near = cam.near; v.far = cam.far; v.updateMatrixWorld(); v.projectionMatrix.copy(cam.projectionMatrix); v.projectionMatrix.elements[8] *= -1;
    this.pl.setFromNormalAndCoplanarPoint(n, p).applyMatrix4(v.matrixWorldInverse); c.set(this.pl.normal.x, this.pl.normal.y, this.pl.normal.z, this.pl.constant); const e = v.projectionMatrix.elements;
    q.set((Math.sign(c.x) + e[8]) / e[0], (Math.sign(c.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); c.multiplyScalar(1 / c.dot(q)); e[2] = c.x; e[6] = c.y; e[10] = c.z; e[14] = c.w; v.projectionMatrixInverse.copy(v.projectionMatrix).invert();
    renderer.setRenderTarget(this.rt); renderer.render(scene, v); renderer.setRenderTarget(null);
  }
}
const ign = p => fract(fract(dot(p, vec2(.06711056, .00583715))).mul(52.9829189));
/** wet mirror lookup: anisotropic vertical smear, wider with roughness, as on real rain-soaked asphalt */
export const mirrorSample = (tex, off, rough, taps = 5) => { const base = vec2(screenUV.x.oneMinus(), screenUV.y).add(off), j = ign(screenCoordinate.xy).sub(.5); let s = vec3(0), w = 0;
  for (let i = 0; i < taps; i++) { const k = i - (taps - 1) / 2, g = Math.exp(-k * k * .32); s = s.add(min(texture(tex, base.add(vec2(j.mul(rough).mul(.012), float(k).add(j).mul(rough).mul(.085)))).level(rough.mul(5.2)).rgb, 24).mul(g)); w += g; } return s.div(w); };

const ripple = (p, t) => { // expanding rings from rain drops, returns a surface gradient
  const c = floor(p), f = fract(p).sub(.5), h = hash3(c), tt = fract(t.add(h.z)), o = f.sub(h.xy.sub(.5).mul(.5)), r = length(o), w = r.sub(tt.mul(.42)), a = smoothstep(.07, 0, abs(w)).mul(tt.oneMinus()).mul(smoothstep(0, .08, tt)); return o.div(r.add(.001)).mul(sin(w.mul(75))).mul(a); };

export function buildRoad(scene, mirror) {
  const rows = T.N / 2, cols = 8, W = cols + 1, pos = [], uvs = [], nor = [], lc = [], ex = [], idx = [], f = {};
  for (let i = 0; i <= rows; i++) { const s = i * 2; frame(s, f); const c = lampColor(s % T.N), tn = inRange(s % T.N, TUNNEL) ? 1 : 0; for (let j = 0; j < W; j++) { const d = (j / cols * 2 - 1) * (HALF + .02); pos.push(f.x + f.rx * d, f.y + f.ry * d, f.z + f.rz * d); nor.push(f.ux, f.uy, f.uz); uvs.push(d, s); lc.push(...c, tn); ex.push(f.tx, f.ty, f.tz, f.k); if (i < rows && j < cols) { const a = i * W + j; idx.push(a, a + W, a + 1, a + 1, a + W, a + W + 1); } } }
  const g = new THREE.BufferGeometry(); const set = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); set('position', pos, 3); set('normal', nor, 3); set('uv', uvs, 2); set('lc', lc, 4); set('ex', ex, 4); g.setIndex(idx);
  { const a = new THREE.Vector3(...pos.slice(0, 3)), b = new THREE.Vector3(...pos.slice(W * 3, W * 3 + 3)), c = new THREE.Vector3(...pos.slice(3, 6)); if (b.sub(a).cross(c.sub(a)).y < 0) for (let i = 0; i < idx.length; i += 3) [idx[i + 1], idx[i + 2]] = [idx[i + 2], idx[i + 1]]; g.setIndex(idx); }
  const m = new THREE.MeshBasicNodeMaterial(); m.fog = false;
  m.colorNode = Fn(() => {
    const P = positionWorld, d = varying(uv()).x, s = varying(uv()).y, N0 = normalize(varying(attribute('normal', 'vec3'))), LC = varying(attribute('lc', 'vec4')), Tn = normalize(varying(attribute('ex', 'vec4')).xyz), tun = LC.w;
    const toC = cameraPosition.sub(P), dist = length(toC), V = toC.div(dist), near = exp(dist.mul(-.030)), mid = exp(dist.mul(-.010));
    const nA = noise(vec2(d.mul(.018), s.mul(.0105))), nB = noise(vec2(d.mul(.055).add(.3), s.mul(.031))), nC = noise(vec2(d, s).mul(.42)), nD = noise(vec2(d, s).mul(1.9));
    // standing water gathers in the wheel ruts and in broad hollows
    const rut = exp(pow(abs(abs(d).sub(2.9)).mul(1.1), 2).negate()).mul(.16), pud = smoothstep(.47, .66, nA.r.mul(.62).add(nB.r.mul(.44)).add(rut)).mul(tun.mul(.62).oneMinus()).toVar();
    const seam = smoothstep(.05, .012, abs(fract(s.div(21)).sub(.5)).mul(21)).mul(mid), patch = step(.62, hash(floor(vec2(d.add(8.5).div(5.667), s.div(21))))).mul(.13);
    // paint
    const aa = max(fwidth(d), .004), as = max(fwidth(s), .01), line = (c, w) => smoothstep(w + .0, w - .0001, abs(d.sub(c)).sub(aa.mul(.5))).mul(1), edge = smoothstep(aa, 0, abs(abs(d).sub(HALF - .75)).sub(.09)), dash = smoothstep(as, 0, abs(fract(s.div(14)).sub(.5).mul(14)).sub(2.6)), lanes = smoothstep(aa, 0, abs(abs(d).sub(2.72)).sub(.075)).mul(dash);
    const ds = s.sub(START + 0.), chk = step(abs(ds), 1.8).mul(step(.5, fract(floor(d.div(.9)).add(floor(ds.div(.9))).mul(.5)))), slot = smoothstep(as, 0, abs(fract(s.sub(START).div(9)).sub(.5).mul(9)).sub(.08)).mul(step(s, START)).mul(step(START - 56, s)).mul(step(1, abs(d))).mul(step(abs(d), 5));
    const wear = smoothstep(.18, .55, nC.g.mul(.6).add(nB.g.mul(.5))), paint = max(max(edge, lanes), max(chk, slot)).mul(wear.mul(.65).add(.35)).toVar();
    // micro-normal
    const agg = nD.ba.sub(.5).mul(near).mul(.9).add(nC.ba.sub(.5).mul(.55).mul(mid)).mul(pud.oneMinus().mul(.92).add(.08));
    const rp = ripple(vec2(d, s).mul(2.1), U.time.mul(1.5)).add(ripple(vec2(d, s).mul(3.3).add(7.3), U.time.mul(1.9))).mul(near.mul(near)).mul(tun.oneMinus()).mul(.55), wave = nB.ba.sub(.5).mul(.05);
    const g2 = agg.mul(.38).add(rp.mul(pud.mul(.8).add(.2))).add(wave), Rt = normalize(vec3(Tn.z.negate(), 0, Tn.x)), N = normalize(N0.add(Rt.mul(g2.x)).add(Tn.mul(g2.y))).toVar();
    const rough = mix(mix(.30, .24, nC.g), .035, pud).add(paint.mul(.02)).add(tun.mul(.04)).toVar(), cosT = max(dot(N, V), .015);
    // light pools from the lamps: the road is long, so evaluate them in road space and get every lamp, not just a few
    let dif = vec3(0), spc = vec3(0); const k0 = floor(s.div(LAMP / 2)), a2 = pow(rough.mul(.8).add(.10), 4);
    for (let i = -1; i <= 2; i++) { const kk = k0.add(i), sd = fract(kk.mul(.5)).mul(4).sub(1).negate(), dl = sd.mul(-5.6), L = N0.mul(9.9).add(Rt.mul(dl.sub(d))).add(Tn.mul(kk.mul(LAMP / 2).sub(s))), l2 = dot(L, L), l = L.div(sqrt(l2));
      const cp = U.carInv.mul(vec4(P, 1)).xyz, cl = U.carInv.mul(vec4(l, 0)).xyz, q = cp.xz.add(cl.xz.mul(float(.45).div(max(cl.y, .1)))), bx = abs(q).sub(U.shade), sh = smoothstep(-.10, .55, length(max(bx, 0)).add(min(max(bx.x, bx.y), 0)));
      const h = normalize(l.add(V)), nh = max(dot(N, h), 0), dq = nh.mul(nh).mul(a2.sub(1)).add(1), ir = float(1).div(l2).mul(pow(max(dot(l, N0), 0), 1.6)).mul(sh);
      dif = dif.add(ir.mul(max(dot(N, l), 0))); spc = spc.add(ir.mul(min(a2.div(dq.mul(dq).mul(3.1416)), 60)).mul(max(dot(N, l), 0))); }
    const lampI = LC.xyz.mul(tun.mul(-.86).add(1)), irr = lampI.mul(dif).mul(19).add(LC.xyz.mul(tun).mul(.75)).toVar();
    // the car's own light
    const c = U.carInv.mul(vec4(P, 1)).xyz, hx = c.x.sub(U.nose.x), hz = abs(c.z).sub(U.nose.y), beam = smoothstep(.50, .10, abs(hz).div(max(hx, .1))).mul(smoothstep(.3, 3.5, hx)).mul(exp(hx.mul(-.028))).mul(26).div(hx.mul(hx).mul(.035).add(10)); irr.addAssign(vec3(.80, .90, 1).mul(beam).mul(U.head).mul(smoothstep(3, -.4, c.y)));
    const rz = c.x.sub(U.glow.x), rd = vec2(rz, max(abs(c.z).sub(U.glow.y), 0)), r2 = dot(rd, rd).add(.55); irr.addAssign(vec3(1, .03, .035).mul(U.brake.mul(3.4).add(.75)).div(r2).mul(smoothstep(.5, -.3, rz)));
    const bx = abs(c.xz).sub(U.shade.add(vec2(.10, .14))), sdf = length(max(bx, 0)).add(min(max(bx.x, bx.y), 0)), ao = smoothstep(-.35, .75, sdf).mul(.94).add(.06).toVar(); 
    irr.addAssign(U.accent.mul(exp(max(sdf, 0).mul(-3.4))).mul(U.boost.mul(1.6).add(.36)).mul(step(abs(c.x), 3)));
    const asphalt = mix(vec3(.034, .035, .038), vec3(.060, .058, .056), nD.g.mul(.65).add(nC.r.mul(.35))).mul(patch.mul(.5).oneMinus()).mul(seam.mul(.65).oneMinus()), alb = mix(asphalt.mul(mix(.75, .42, pud)), vec3(.62), paint);
    const amb = haze(vec3(0, .35, 0)).mul(1.1);
    const diff = alb.mul(irr.mul(mix(ao, 1, .15)).add(amb.mul(ao)));
    // reflections
    const F = pow(float(1).sub(cosT), 5).mul(.96).add(.035).mul(mix(.80, 1, pud)), off = vec2(g2.x.mul(-1), g2.y).mul(vec2(.10, .30)).mul(mix(1, .5, pud));
    const refl = select(U.mirrorOn.greaterThan(.5), mirrorSample(mirror.rt.texture, off, rough, 5), haze(vec3(0, .3, 0)));
    const spec = refl.mul(F).add(lampI.mul(spc).mul(F.mul(.6).add(.05)).mul(22));
    // reflective studs along both edges
    const stud = smoothstep(.09, .05, length(vec2(abs(d).sub(HALF - .32), fract(s.div(7)).sub(.5).mul(7)).mul(vec2(1, .5)))), studC = vec3(.12, .75, 1).mul(stud).mul(3.2);
    return vec4(fogged(diff.add(spec).add(studC), P), 1);
  })();
  const road = new THREE.Mesh(g, m); road.frustumCulled = false; road.name = 'road'; road.renderOrder = -2; scene.add(road);

  return { road };
}
