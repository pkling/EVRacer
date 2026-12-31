// The garage. Plain data: physics, camera, lighting, sound and the selection dialog all read from here.
// Car axes: +x forward, +y up, +z right, origin at the centre of gravity, .42 m above the road for every vehicle. SI units.
const NA01 = {
  id: 'na01', name: 'APEX NA-01', type: 'car', kind: 'Hypercar', file: 'car.glb', bytes: 9.6e6,
  blurb: 'All-wheel drive, a full underbody tunnel and more power than the road can hold. The benchmark.',
  // measured in the simulation; test/physics.mjs fails if they drift from the truth
  stats: { t100: 1.9, vmax: 380, g: 2.1 },
  mass: 1480, inertia: [620, 2250, 2100],
  wb: 1.36, trackF: .845, trackR: .835, rF: .345, rR: .358, rest: [.30, .30],     // half wheelbase and half tracks
  power: 1.02e6, force: 21500, cda: 1.32, cla: 2.3, boost: .75, drain: .20,       // boost: extra power, drain: battery per second
  muF: 1.92, muR: 1.98, muDrift: 1.36, split: .38, turn: 1, corner: 15.5,         // split: drive to the front, corner: autopilot's lateral limit in m/s2
  hull: { nose: 2.15, tail: -2.1, half: .98 },
  box: [2.42, 1.07, -.395, .80], shade: [1.95, .72], lamp: [2.1, .7], glow: [-2.35, .7],   // motion-blur bounds, shadow, headlights, tail glow
  trail: { x: -2.24, y: .30, z: .78 }, cam: { dist: 5.15, h: 1.62, look: .55 }, size: 1, tone: 1,
  paint: [[.80, .84, .90], [.52, .24, .70], [.16, .42, .66]], accent: [.03, .62, 1],       // face, mid and edge colour of the flip paint; light strips
};
export const VEHICLES = [NA01, {
  ...NA01, id: 'k4', name: 'KAIDO K-4', kind: 'Rally hatch', file: 'k4.glb', bytes: 7.4e6,
  blurb: 'Short, square and rear-biased. It gives away speed on the bridge and takes it back sideways: drifting refills its battery half as fast again.',
  stats: { t100: 2.3, vmax: 310, g: 2.1 },
  mass: 1240, inertia: [540, 1500, 1420], wb: 1.27, trackF: .80, trackR: .80, rF: .335, rR: .335, rest: [.31, .31],
  power: 5.6e5, force: 15200, cda: 1.36, cla: 1.5, boost: .8, drain: .17, muF: 1.92, muR: 1.90, muDrift: 1.30, split: .30, turn: 1.16, corner: 14, charge: 1.5,
  hull: { nose: 1.98, tail: -1.95, half: .93 }, box: [2.14, 1.03, -.395, 1.16], shade: [1.75, .68], lamp: [1.92, .62], glow: [-2.1, .55],
  trail: { x: -2.02, y: .42, z: .70 }, cam: { dist: 4.95, h: 1.78, look: .68 }, size: .95, tone: 1.14,
  paint: [[.92, .30, .03], [.95, .16, .03], [.80, .05, .10]], accent: [1, .50, .06],
}, {
  ...NA01, id: 's9', name: 'MIRAI S9', kind: 'Grand tourer', file: 's9.glb', bytes: 7.1e6,
  blurb: 'Two tonnes of long, quiet fastback. Slow to turn in and hard to unsettle, with the highest top speed and the longest boost.',
  stats: { t100: 2.6, vmax: 390, g: 1.9 },
  mass: 1960, inertia: [860, 3500, 3300], wb: 1.50, trackF: .84, trackR: .84, rF: .355, rR: .355, rest: [.29, .29],
  power: 1.04e6, force: 21000, cda: 1.18, cla: 1.75, boost: .6, drain: .12, muF: 1.90, muR: 2.02, muDrift: 1.48, split: .42, turn: .86, corner: 13.8,
  hull: { nose: 2.36, tail: -2.36, half: .98 }, box: [2.60, 1.07, -.395, 1.0], shade: [2.15, .74], lamp: [2.3, .68], glow: [-2.5, .5],
  trail: { x: -2.46, y: .36, z: .76 }, cam: { dist: 5.55, h: 1.70, look: .62 }, size: 1.08, tone: .84,
  paint: [[.05, .30, .24], [.03, .16, .24], [.10, .10, .34]], accent: [.55, .85, 1],
}, {
  ...NA01, id: 'vx1', name: 'VOLTAIC VX-1', type: 'bike', kind: 'Superbike', rake: .42, file: 'vx1.glb', bytes: 7.8e6,
  blurb: 'Full fairing, rider tucked in, first to 100. Narrow enough for lines no car can take, but its battery empties quickly.',
  stats: { t100: 1.7, vmax: 340, g: 1.9 },
  mass: 285, inertia: [46, 124, 116], wb: .72, trackF: .50, trackR: .50, rF: .305, rR: .315, rest: [.34, .33],  // a narrow stabilised chassis; the lean is drawn on top
  power: 2.15e5, force: 4900, cda: .40, cla: .30, boost: .7, drain: .24, muF: 1.95, muR: 2.0, muDrift: 1.50, split: .30, turn: 1.12, corner: 13.6,
  hull: { nose: 1.0, tail: -1.0, half: .36 }, box: [1.12, .46, -.395, .98], shade: [.82, .05], lamp: [.95, 0], glow: [-1.05, .45],
  trail: { x: -.98, y: .46, z: .06 }, cam: { dist: 3.0, h: 1.36, look: .62 }, size: .62, tone: 1.5,
  paint: [[.80, .02, .06], [.75, .02, .22], [.42, .04, .50]], accent: [1, .06, .16],
}, {
  ...NA01, id: 'lr2', name: 'PULSE LR-2', type: 'bike', kind: 'Power cruiser', rake: .58, file: 'lr2.glb', bytes: 6.7e6,
  blurb: 'Long, low and all torque. Lazier than the VX-1, with the biggest boost of the five and a tail that loves to step out.',
  stats: { t100: 2.0, vmax: 300, g: 1.8 },
  mass: 375, inertia: [60, 235, 215], wb: .88, trackF: .52, trackR: .52, rF: .325, rR: .335, rest: [.32, .31],
  power: 1.95e5, force: 5400, cda: .52, cla: .28, boost: .9, drain: .18, muF: 1.84, muR: 1.92, muDrift: 1.32, split: .22, turn: .94, corner: 12.6,
  hull: { nose: 1.2, tail: -1.2, half: .40 }, box: [1.34, .50, -.395, .98], shade: [1.0, .08], lamp: [1.15, 0], glow: [-1.25, .4],
  trail: { x: -1.2, y: .30, z: .09 }, cam: { dist: 3.3, h: 1.38, look: .58 }, size: .70, tone: .72,
  paint: [[.30, .33, .38], [.20, .17, .34], [.34, .10, .46]], accent: [.62, .20, 1],
}];
export const byId = id => VEHICLES.find(v => v.id === id) || VEHICLES[0];
// one best lap per vehicle and circuit; the plain keys keep times set before there was a garage or a second circuit
export const bestKey = (v, track = 'tokyo') => 'evracer.best' + (track === 'tokyo' ? '' : '.' + track) + (v.id === 'na01' ? '' : '.' + v.id);
