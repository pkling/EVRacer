// Vehicles: material shading from a live cube capture + analytic lamp highlights, wheel articulation.
import * as THREE from 'three/webgpu';
import { attribute, positionLocal, positionWorld, normalWorld, cameraPosition, vec2, vec3, vec4, float, Fn, normalize, dot, fract, floor, smoothstep, mix, max, min, abs, select, step, sin, exp, pow, reflect, cubeTexture, varying, length, clamp, refract, uv } from 'three/tsl';
import { U, fit, noise, hash, hash3, lampDiffuse, lampSpec, LAYER, haze, transmit } from './common.js';

export class EnvProbe { // one cube face per frame keeps reflections streaming over the bodywork at low cost
  constructor(size = 256) { this.rt = new THREE.CubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cc = new THREE.CubeCamera(.4, 3500, this.rt); this.i = 0; this.ready = false; }
  render(renderer, scene, pos, faces = 1) { const cc = this.cc; if (cc.coordinateSystem !== renderer.coordinateSystem) { cc.coordinateSystem = renderer.coordinateSystem; cc.updateCoordinateSystem(); } cc.position.copy(pos); cc.updateMatrixWorld(true); if (!this.ready) { faces = 6; this.ready = true; }
    for (let k = 0; k < faces; k++) { const order = [2, 0, 4, 2, 1, 5], f = faces === 6 ? k : order[this.i % 6]; this.i++; renderer.setRenderTarget(this.rt, f); renderer.render(scene, cc.children[f]); } renderer.setRenderTarget(null); }
}
const P = positionWorld, V = normalize(cameraPosition.sub(P));
export function carMaterials(probe) {
  const env = (d, r) => cubeTexture(probe.rt.texture, d).level(r.mul(7)).rgb, ao = varying(attribute('color', 'vec4').x);
  const surf = ({ alb = vec3(.02), rough = .4, metal = 0, coat = 0, emit = null, bump = 0, f0 = .04, side, local = null }) => { const m = new THREE.MeshBasicNodeMaterial(side ? { side } : {}); m.fog = false;
    m.colorNode = Fn(() => { const N0 = normalize(normalWorld), lp = varying(positionLocal), rg = float(rough); let N = N0, A = vec3(alb);
      if (bump === 'paint') { // rain beads on the clear coat
        const q = select(abs(N0.y).greaterThan(.6), lp.xz, lp.xy).mul(34), c = floor(q), h = hash3(c), o = fract(q).sub(.5).sub(h.xy.sub(.5).mul(.5)), r = length(o), sz = h.z.mul(.26).add(.04), b = smoothstep(sz, sz.mul(.6), r).mul(step(.45, h.x)).mul(smoothstep(11, 3, length(cameraPosition.sub(P)))); N = normalize(N0.add(vec3(o.x, 0, o.y).div(sz).mul(b).mul(.55))); }
      if (bump === 'carbon') { const q = select(abs(N0.y).greaterThan(.6), lp.xz, select(abs(N0.x).greaterThan(.6), lp.zy, lp.xy)).mul(150), w = step(.5, fract(floor(q.x).add(floor(q.y)).mul(.5))), fade = smoothstep(9, 2.5, length(cameraPosition.sub(P))); A = A.mul(mix(1, w.mul(1.5).add(.35), fade)); }
      const nv = max(dot(N, V), .02), R = reflect(V.negate(), N), occ = ao.mul(smoothstep(-.9, .25, R.y).mul(.6).add(.4)), a = ao, F0 = mix(vec3(f0), A, metal), F = F0.add(vec3(1).sub(F0).mul(pow(nv.oneMinus(), 5)).mul(rg.oneMinus()));
      let c = A.mul(1 - metal).mul(env(N, float(.93)).mul(1.5).add(lampDiffuse(P, N).mul(1.0)).add(.004)).mul(a).add(F.mul(env(R, rg)).mul(occ).mul(1.45)).add(F.mul(lampSpec(P, N, V, max(rg, .16))).mul(a));
      if (coat) { const Fc = pow(nv.oneMinus(), 5).mul(.96).add(.05).mul(coat); c = c.mul(Fc.oneMinus()).add(env(R, float(.0)).mul(Fc).mul(occ)).add(lampSpec(P, N, V, float(.11)).mul(Fc).mul(a)); }
      if (emit) c = c.add(emit); return vec4(mix(haze(V.negate()), c, transmit(P)), 1); })(); return m; };
  // flip paint: one colour face-on, two more towards grazing angles
  const nv = max(dot(normalize(normalWorld), V), 0), paint = mix(mix(U.paintC, U.paintB, smoothstep(.50, .15, nv)), U.paintA, smoothstep(.30, .80, nv));
  const red = vec3(1, .018, .028), br = U.brake, cy = U.accent;
  const glass = surf({ alb: vec3(.004, .005, .006), rough: .02, f0: .06, coat: .6 });
  return {
    paint: surf({ alb: paint, rough: .36, metal: .70, coat: 1, bump: 'paint' }), carbon: surf({ alb: vec3(.028, .029, .032), rough: .34, coat: .55, bump: 'carbon' }), glass, lens: (() => { const m = surf({ alb: vec3(0), rough: .02, f0: .05 }); m.transparent = true; m.depthWrite = false; m.blending = THREE.AdditiveBlending; return m; })(),
    black: surf({ alb: vec3(.010), rough: .8 }), black_gloss: surf({ alb: vec3(.008), rough: .16, coat: .8 }), interior: surf({ alb: vec3(.03), rough: .7 }), mesh: surf({ alb: vec3(.012), rough: .6, emit: red.mul(br.mul(.05).add(.012)) }),
    suit: surf({ alb: vec3(.026, .026, .030), rough: .46, coat: .22 }), screen: surf({ rough: .2, emit: vec3(.1, .6, 1).mul(1.2) }), accent: surf({ rough: .3, emit: cy.mul(U.boost.mul(6).add(3.2)) }), accent_dim: surf({ rough: .3, emit: cy.mul(U.boost.mul(3).add(.9)) }),
    head: surf({ rough: .2, emit: vec3(.80, .90, 1).mul(16) }), drl: surf({ rough: .2, emit: vec3(.72, .88, 1).mul(7) }),
    tail: surf({ rough: .2, emit: red.mul(br.mul(14).add(6.5)) }), tail_dim: surf({ rough: .2, emit: red.mul(br.mul(5).add(2.4)) }), brake: surf({ alb: vec3(.12, 0, 0), rough: .15, coat: 1, emit: red.mul(br.mul(16).add(.5)) }), rain: surf({ rough: .2, emit: red.mul(step(.5, fract(U.time.mul(3.2))).mul(8).add(.4)) }),
    metal: surf({ alb: vec3(.62), rough: .28, metal: 1 }), tire: surf({ alb: vec3(.018), rough: .5, f0: .05 }), rim: surf({ alb: vec3(.16, .165, .18), rough: .24, metal: 1, coat: .5 }), disc: surf({ alb: vec3(.5, .47, .44), rough: .36, metal: 1, emit: vec3(1, .16, .02).mul(br.mul(U.speed).mul(.012)) }), caliper: surf({ alb: U.accent.mul(.55), rough: .25, coat: 1 }),
  };
}
const LEAN = .08 - .42;     // a bike rolls about the centre of its tyre's cross-section
export function buildModels(scene, probe) { // every vehicle shares one set of materials; colours are uniforms, so swapping compiles nothing new
  const M = carMaterials(probe), all = {}; let on = null; const lean = new THREE.Matrix4(), up = new THREE.Matrix4().makeTranslation(0, LEAN, 0), dn = new THREE.Matrix4().makeTranslation(0, -LEAN, 0);
  const make = (gltf, spec) => {
    const root = new THREE.Group(), wheels = [], bike = spec.type === 'bike'; let tris = 0;
    const grab = (n, alt) => { const has = gltf.scene.getObjectByName(n); if (!has && !alt) throw new Error(`${spec.file}: no ${n}`); if (!has) n = alt; const src = gltf.scene.getObjectByName(n), g = new THREE.Group(); src.children.forEach(c => { if (!c.isMesh) return; const k = c.name.slice(n.length + 1), m = new THREE.Mesh(c.geometry, M[k]); if (!M[k]) throw new Error(`${spec.file}: no material ${k}`); m.name = c.name; m.layers.set(LAYER.CAR); m.frustumCulled = false; m.renderOrder = k === 'lens' ? 5 : -4; g.add(m); tris += c.geometry.index.count / 3; }); return g; };
    const b = grab('body'); b.position.y = -.42; root.add(b);
    if (bike) { const hub = new THREE.Group(), spin = grab('wheelF'), rear = grab('wheelR'); hub.add(grab('forkF'), spin); hub.position.x = spec.wb; rear.position.x = -spec.wb; root.add(hub, rear); const r = spec.rake, axis = new THREE.Vector3(-Math.sin(r), Math.cos(r), 0);
      return { root, tris, update(car) { const W = car.wheels; hub.position.y = .18 - (W[0].len + W[1].len) / 2; hub.quaternion.setFromAxisAngle(axis, -(car.delta || 0) * .4); spin.rotation.z = -(W[0].spin % (Math.PI * 2)); rear.position.y = .18 - (W[2].len + W[3].len) / 2; rear.rotation.z = -(W[2].spin % (Math.PI * 2)); } }; }
    [['F', 1, -1], ['F', 1, 1], ['R', -1, -1], ['R', -1, 1]].forEach(([k, x, z]) => { const hub = new THREE.Group(), spin = grab('wheel' + k, 'wheelF'), cal = grab('caliper' + k, 'caliperF'), flip = new THREE.Group(); if (z > 0) flip.rotation.y = Math.PI; flip.add(spin, cal); hub.add(flip); hub.position.set(x * spec.wb, 0, z * (x > 0 ? spec.trackF : spec.trackR)); root.add(hub); wheels.push({ hub, spin, right: z > 0 }); });
    return { root, tris, update(car) { wheels.forEach((w, i) => { const W = car.wheels[i]; w.hub.position.y = .18 - W.len; w.hub.rotation.y = i < 2 ? -car.delta || 0 : 0; w.spin.rotation.z = (w.right ? 1 : -1) * (W.spin % (Math.PI * 2)); }); } };
  };
  return {
    has: spec => !!all[spec.id], add(spec, gltf) { const m = all[spec.id] = make(gltf, spec); m.root.visible = false; scene.add(m.root); }, get tris() { return on.tris; }, get root() { return on.root; },
    use(spec) { if (on) on.root.visible = false; on = all[spec.id]; on.root.visible = true; fit(spec); },
    pose(mat, car, out) { out.copy(mat); if (car.lean) out.multiply(up).multiply(lean.makeRotationX(car.lean)).multiply(dn); out.decompose(on.root.position, on.root.quaternion, on.root.scale); on.update(car); return out; },
  };
}
