// The track selection dialog: one card per city over the live scene, which changes to whichever is picked.
import { TRACKS } from './tracks.js'; import { readBest } from './garage.js'; import { fmt } from './hud.js';
const $ = id => document.getElementById(id), el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

/** onPick(track, status) builds and shows a city; it resolves false if another pick overtook it. */
export function buildTrackList({ onPick, onDrive, onBack }) {
  const cards = {}; let busy = 0, seq = 0, current = null;
  for (const t of TRACKS) {
    const c = el('label', 'tcard'), r = el('input'), im = el('img'), h = el('span', 'tname', t.name), n = el('span', 'native', t.native), best = el('span', 'tbest'); r.type = 'radio'; r.name = 'track'; r.value = t.id; r.setAttribute('aria-describedby', 'tb-' + t.id);
    im.src = import.meta.env?.BASE_URL + `assets/track-${t.id}.webp`; im.alt = ''; im.draggable = false; im.width = 800; im.height = 340; n.lang = t.lang; const p = el('span', 'tblurb', t.blurb); p.id = 'tb-' + t.id;
    h.append(n); c.append(r, im, h, el('span', 'tkind', `${t.kind}, ${t.km.toFixed(1)} km`), p, best); $('tcards').append(c); cards[t.id] = { c, r, best }; r.addEventListener('change', () => pick(t)); }
  const status = (s, f = 0) => { $('tstat').textContent = s; $('tracks').style.setProperty('--load', f); $('tdrive').disabled = !!busy; };
  async function pick(t) {
    const n = busy = ++seq; status('Loading ' + t.name);
    try { const ok = await onPick(t, (s, f) => { if (n === busy) status(s, f); }); if (n !== busy || !ok) return; busy = 0; current = t; status(''); }
    catch (e) { console.error(e); if (n !== busy) return; busy = 0; cards[current.id].r.checked = true; status(`Could not load ${t.name}. Check your connection, then pick it again.`); }
  }
  $('tdrive').addEventListener('click', () => onDrive()); $('tback').addEventListener('click', () => onBack());
  return { get ready() { return !busy; }, cancel() { busy = 0; seq++; }, open(t, vehicle) { busy = 0; current = t; status(''); for (const k of TRACKS) { const b = readBest(vehicle, k.id); cards[k.id].best.textContent = b ? `Best lap ${fmt(b)} in the ${vehicle.name}` : `No lap set in the ${vehicle.name}`; } cards[t.id].r.checked = true; cards[t.id].r.focus(); } };
}
