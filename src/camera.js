// Chase camera. All lag lives in car space, so it behaves identically at 40 and at 400 km/h.
import * as THREE from 'three/webgpu';
const { lerp, clamp, damp, smoothstep } = THREE.MathUtils, n1 = (t, s) => Math.sin(t * 1.0 + s) * .5 + Math.sin(t * 2.17 + s * 1.7) * .3 + Math.sin(t * 4.13 + s * 2.3) * .2;
export class Chase {
  constructor(cam) { this.cam = cam; this.reset(); this.fwd = new THREE.Vector3(); this.up = new THREE.Vector3(); this.rt = new THREE.Vector3(); this.tgt = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.last = new THREE.Vector3(); this.m = new THREE.Matrix4(); }
  reset() { this.first = true; this.trauma = 0; this.dist = 6; this.h = 1.6; this.fov = 60; this.roll = 0; this.yaw = 0; this.lat = 0; this.pit = 0; this.kick = 0; this.y = 0; }
  update(dt, t, car, pos, quat, trackUp) {
    const { cam, fwd, up, rt, tgt } = this, s = car.speed, C = car.spec.cam, k = clamp(s / 100, 0, 1.25), first = this.first; const D = (n, v, l) => this[n] = first ? v : damp(this[n], v, l, dt);
    // heading halfway between nose and velocity: the car visibly rotates inside the frame when it slides
    fwd.set(1, 0, 0).applyQuaternion(quat); if (s > 4) { this.vel.set(car.v[0], car.v[1], car.v[2]).normalize(); if (this.vel.dot(fwd) > 0) fwd.lerp(this.vel, clamp((s - 4) / 12, 0, .82)); } fwd.normalize();
    const yaw = Math.atan2(-fwd.z, fwd.x); let dy = yaw - this.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); this.yaw = first ? yaw : this.yaw + dy * (1 - Math.exp(-dt * lerp(6, 11, clamp(k, 0, 1)))); D('pit', Math.asin(clamp(fwd.y, -1, 1)), 7);
    const ax = car.accel[0] / 9.81, ay = car.accel[2] / 9.81; D('dist', C.dist + k * .35 + clamp(ax, -2.4, 1.6) * .42 + car.boosting * .85, 4.2); D('h', lerp(C.h, C.h - .5, smoothstep(k, 0, 1)), 3); D('fov', 56 + Math.pow(clamp(k, 0, 1.25), 1.25) * 33 + car.boosting * 11 + clamp(ax, -1, 1.5) * 2.2, 4.5); D('lat', clamp(ay, -2.5, 2.5) * .22, 3.4); D('roll', clamp(-ay, -2.6, 2.6) * -.021 + car.drift * Math.sign(car.beta) * -.06 + car.lean * .11, 4.5);
    this.trauma = Math.max(0, this.trauma - dt * 1.9); const tr = this.trauma ** 2, buzz = Math.pow(k, 2.2) * .016 + car.scrape * .03 + car.boosting * .012, amp = buzz + tr * .35;
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pit); fwd.set(cy * cp, Math.sin(this.pit), -sy * cp); up.set(0, 1, 0).lerp(trackUp, .85).normalize(); rt.crossVectors(fwd, up).normalize();
    cam.position.copy(pos).addScaledVector(fwd, -this.dist).addScaledVector(up, this.h).addScaledVector(rt, this.lat + n1(t * 23, 1) * amp * .8); cam.position.addScaledVector(up, n1(t * 27, 5) * amp * .7);
    tgt.copy(pos).addScaledVector(fwd, 7).addScaledVector(up, lerp(C.look, C.look + .23, clamp(k, 0, 1))).addScaledVector(rt, this.lat * .3 + n1(t * 31, 9) * amp).addScaledVector(up, n1(t * 29, 3) * amp);
    cam.up.copy(up).applyAxisAngle(fwd, this.roll + n1(t * 19, 7) * amp * .25); cam.lookAt(tgt); if (Math.abs(cam.fov - this.fov) > .01) { cam.fov = this.fov; cam.updateProjectionMatrix(); } cam.updateMatrixWorld(); this.first = false;
  }
}
