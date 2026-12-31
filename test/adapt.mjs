// Adaptive resolution: drops for a slow GPU, ignores stalls, and never stays soft for nothing.
import { Adapt } from '../src/adapt.js';
let bad = 0; const must = (n, ok, v) => { console.log(ok ? 'ok  ' : 'FAIL', n, v); if (!ok) bad++; };
const run = (a, frames, ms) => { for (let i = 0; i < frames; i++) a.frame((typeof ms === 'function' ? ms(a.scale, i) : ms) / 1000); return a.scale; };
const gpu = full => s => Math.max(16.7, full * s * s);   // cost follows the pixel count
let a = new Adapt(); must('60 Hz stays sharp', run(a, 3000, 16.7) === 1, a.scale);
a = new Adapt(); must('stalls cost no sharpness', run(a, 3000, (s, i) => i % 40 < 3 ? 150 : 16.7) === 1, a.scale);
a = new Adapt(); run(a, 1200, gpu(26)); must('a slow GPU gets fewer pixels', a.scale < .85 && a.scale > .65 && gpu(26)(a.scale) < 18.4, a.scale);
must('and sharpness returns with the headroom', run(a, 9000, 16.7) === 1, a.scale);
a = new Adapt(); run(a, 3000, (s, i) => s > .9 && i % 5 < 2 ? 33.3 : 16.7); must('steady dropped frames count', a.scale < 1, a.scale);
a = new Adapt(); must('a 30 Hz limit stays sharp', run(a, 3000, 33.3) === 1, a.scale);
a = new Adapt(); must('a very slow GPU stops at the floor', run(a, 3000, gpu(90)) === .65, a.scale);
process.exit(bad ? 1 : 0);
