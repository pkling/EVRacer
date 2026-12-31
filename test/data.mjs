// The facts that are written down twice must agree: data against files, README, Blender scripts and the typeface. node test/data.mjs
import { readFileSync, readdirSync, statSync } from 'node:fs'; import { VEHICLES, byId } from '../src/vehicles.js'; import { TRACKS, trackById } from '../src/tracks.js'; import { strokes } from '../src/glyphs.js'; import { fmt } from '../src/hud.js';
const root = new URL('../', import.meta.url), read = p => readFileSync(new URL(p, root), 'utf8'), size = p => { try { return statSync(new URL('public/assets/' + p, root)).size; } catch { return 0; } };
let bad = 0; const ok = (n, p, why = '') => { if (!p) bad++; console.log(p ? 'ok  ' : 'FAIL', n, p ? '' : why); }, same = (n, a, b) => ok(n, JSON.stringify(a) === JSON.stringify(b), `${JSON.stringify(a)} should be ${JSON.stringify(b)}`);
const readme = read('README.md'), parts = read('blender/parts.py'), scripts = JSON.parse(read('package.json')).scripts, row = id => readme.split('\n').find(l => l.startsWith(`| \`${id}\` |`))?.split('|').slice(1, -1).map(c => c.trim());

// files exist, and the loading bar knows how big they are
const big = [...VEHICLES.map(v => [v.file, v.bytes]), ...TRACKS.flatMap(t => t.models)]; for (const [f, n] of big) ok(f + ' size as declared', Math.abs(size(f) / n - 1) < .03, `${size(f)} bytes on disk, ${n} in src/`);
for (const f of [...VEHICLES.map(v => v.file.replace('.glb', '.webp')), ...TRACKS.flatMap(t => [t.signs, `track-${t.id}.webp`]), 'mark.webp', 'icon.png']) ok(f + ' exists', size(f) > 0, 'missing from public/assets');

// README tables
for (const v of VEHICLES) same(v.id + ' README row', row(v.id), ['`' + v.id + '`', v.name, v.kind, v.stats.t100.toFixed(1) + ' s', v.stats.vmax + ' km/h', v.stats.g.toFixed(1) + ' g', (1 / v.drain).toFixed(1) + ' s']);
for (const t of TRACKS) { const r = row(t.id) || []; ok(t.id + ' README row', r[1]?.toUpperCase() === `${t.name} ${t.native}` && r[2] === t.km.toFixed(1) + ' km', JSON.stringify(r.slice(0, 3))); }

// accent colours in finish(), which tints the selection pictures
const list = s => s.split(',').map(Number), rest = list(parts.match(/\.get\(name, \(([^)]+)\)\)/)[1]); for (const v of VEHICLES) { const m = parts.match(new RegExp(`\\b${v.id}=\\(([^)]+)\\)`)); same(v.id + ' accent in blender/parts.py', m ? list(m[1]) : rest, v.accent); }

// every name and message can be drawn in the game's own typeface
for (const s of [...VEHICLES.map(v => v.name), 'KM/H', 'BEST LAP', 'LAST', 'GO', '0123456789:.', fmt(null)]) ok(`typeface has "${s}"`, [...s].every(c => c === ' ' || strokes(c).length), 'missing ' + [...s].filter(c => c !== ' ' && !strokes(c).length));

// ids: unique, looked up by name, with a safe answer for a stale bookmark or saved choice
same('vehicle ids are unique', new Set(VEHICLES.map(v => v.id)).size, VEHICLES.length); for (const v of VEHICLES) same('byId ' + v.id, byId(v.id).id, v.id); same('unknown vehicle', byId('gone').id, VEHICLES[0].id); same('no vehicle', byId(null).id, VEHICLES[0].id);
same('track ids are unique', new Set(TRACKS.map(t => t.id)).size, TRACKS.length); for (const t of TRACKS) same('trackById ' + t.id, trackById(t.id).id, t.id); same('unknown track', trackById('gone').id, TRACKS[0].id);
for (const t of TRACKS) ok(t.id + ' has a view in test/covers.cjs', new RegExp(`\\b${t.id}: \\{`).test(read('test/covers.cjs')), 'add one to VIEW');
for (const f of ['car.py', 'cars.py k4', 'cars.py s9', 'bikes.py vx1', 'bikes.py lr2', 'city.py', 'chongqing.py', 'signs.py', 'signs_chongqing.py']) ok('npm run assets runs ' + f, scripts.assets.includes('blender/' + f)); ok('icon is drawn after its car', scripts.assets.indexOf('blender/car.py') < scripts.assets.indexOf('blender/signs.py'));
// addresses carry a version, or browsers keep showing the old file after an update: see Caching in CLAUDE.md
for (const f of readdirSync(new URL('src/', root)).filter(f => f.endsWith('.js') && f !== 'assets.js')) ok(f + ' gets addresses from asset()', !/BASE_URL|['"`/]assets\/|serviceWorker/.test(read('src/' + f)), 'an address without a version');
ok('index.html has no url() to a file', !/url\((?!\s*['"]?(data:|#))/.test(read('index.html')), 'nothing adds a version there');
process.exit(bad ? 1 : 0);
