// The vehicle selection dialog: five cards over the live scene, where the chosen machine is parked under an orbiting camera.
import { asset } from './assets.js'; import { VEHICLES, bestKey } from './vehicles.js'; import { TRACK } from './track.js'; import { text } from './glyphs.js'; import { fmt } from './hud.js';
const $ = id => document.getElementById(id), el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
export const readBest = (v, track = TRACK.id) => { try { return +localStorage.getItem(bestKey(v, track)) || null; } catch { return null; } };
const ROWS = [ // label, value, share of the bar
  ['0 to 100 km/h', v => v.stats.t100.toFixed(1) + ' s', v => (3.1 - v.stats.t100) / 1.5], ['Top speed', v => v.stats.vmax + ' km/h', v => (v.stats.vmax - 200) / 200],
  ['Cornering', v => v.stats.g.toFixed(1) + ' g', v => (v.stats.g - 1.2) / .95], ['Full boost', v => (1 / v.drain).toFixed(1) + ' s', v => 1 / v.drain / 9]];

/** onPick(spec, progress) loads and shows a vehicle; it resolves false if another pick overtook it. */
export function buildGarage({ onPick, onSelect }) {
  const cards = {}, bars = []; let busy = 0, seq = 0, current = null;
  for (const [type, label] of [['car', 'Cars'], ['bike', 'Motorcycles']]) {
    const set = el('fieldset'), row = el('div', 'cards'); set.append(el('legend', '', label), row);
    for (const v of VEHICLES.filter(v => v.type === type)) {
      const c = el('label', 'card'), r = el('input'), im = el('img'); r.type = 'radio'; r.name = 'vehicle'; r.value = v.id; im.src = asset(v.file.replace('.glb', '.webp')); im.alt = ''; im.draggable = false; im.width = 280; im.height = 130;
      c.append(r, im, el('span', 'name', v.name), el('span', 'kind', v.kind)); row.append(c); cards[v.id] = { c, r }; r.addEventListener('change', () => pick(v)); }
    $('lineup').append(set);
  }
  for (const [label] of ROWS) { const d = el('div'), dt = el('dt', '', label), dd = el('dd'), b = el('i'); d.append(dt, dd, b); $('stats').append(d); bars.push({ dd, b }); }
  const show = v => {
    const cv = $('vname'), c = cv.getContext('2d'); cv.width = 1300; cv.height = 150; text(c, v.name, 30, 16, 112, { w: 66, lw: 11, gap: 27, color: '#fff', slant: .16 }); cv.setAttribute('aria-label', v.name);
    $('vkind').textContent = v.kind; $('vfacts').textContent = `${Math.round(v.power / 1000).toLocaleString('en')} kW, ${v.mass.toLocaleString('en')} kg`; $('vblurb').textContent = v.blurb; const b = readBest(v); $('vbest').textContent = b ? `Best lap ${fmt(b)}, ${TRACK.name}` : `No lap set yet in ${TRACK.name}`;
    ROWS.forEach(([, val, share], i) => { bars[i].dd.textContent = val(v); bars[i].b.style.setProperty('--v', Math.max(.05, Math.min(1, share(v))).toFixed(3)); });
  };
  const status = (s, f = 0) => { $('gstat').textContent = s; $('garage').style.setProperty('--load', f); $('gselect').disabled = !!busy; };
  async function pick(v) {
    const n = busy = ++seq; show(v); cards[v.id].c.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'smooth' }); status('Loading ' + v.name);
    try { const ok = await onPick(v, f => { if (n === busy) status('Loading ' + v.name, f); }); if (n !== busy || !ok) return; busy = 0; current = v; status(''); }
    catch (e) { console.error(e); if (n !== busy) return; busy = 0; show(current); cards[current.id].r.checked = true; status(`Could not load ${v.name}. Check your connection, then pick it again.`); }
  }
  $('gselect').addEventListener('click', () => onSelect());
  return { get ready() { return !busy; }, open(v) { busy = 0; current = v; status(''); show(v); cards[v.id].r.checked = true; cards[v.id].r.focus(); cards[v.id].c.scrollIntoView({ block: 'nearest', inline: 'center' }); } };
}
