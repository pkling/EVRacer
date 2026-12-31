// Draws the picture on each track card from the game itself: public/assets/track-<id>.webp. Run `npm run dev`, then: node test/covers.cjs [id ...]
const { launch, DEV } = require('./browser.cjs'), { writeFileSync } = require('fs'), { join } = require('path');
const VIEW = { tokyo: { s: 5100, v: 14 }, chongqing: { s: 6600, v: 14 } };   // where the car is; a new track needs a line here
(async () => { const b = await launch();
  for (const id of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(VIEW)) { const p = await b.newPage({ viewport: { width: 800, height: 340 } }); p.on('pageerror', e => { throw e; });
    await p.goto(DEV + '?test&fixed&q=high&v=na01&t=' + id); await p.waitForFunction('window.__ready', null, { timeout: 120000 }); await p.addStyleTag({ content: 'body > :not(canvas) { display: none !important }' });
    await p.evaluate(async ({ s, v }) => { const g = __game, raf = () => new Promise(requestAnimationFrame); g.race.demo = true; g.chase = true; g.fx.reset(); g.probe.ready = false; g.car.reset(s, v); for (let i = 0; i < 50; i++) g.tick(1 / 60, false); for (let i = 0; i < 3; i++) { await raf(); g.tick(1 / 60); } await g.renderer.backend.device.queue.onSubmittedWorkDone(); }, VIEW[id]); await p.waitForTimeout(300);
    const png = (await p.screenshot()).toString('base64'), webp = await p.evaluate(async d => { const i = new Image(); i.src = 'data:image/png;base64,' + d; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; c.getContext('2d').drawImage(i, 0, 0); return c.toDataURL('image/webp', .86).split(',')[1]; }, png);
    const f = join(__dirname, '../public/assets', `track-${id}.webp`); writeFileSync(f, Buffer.from(webp, 'base64')); console.log(f, Buffer.from(webp, 'base64').length, 'bytes'); await p.close(); }
  await b.close(); })().catch(e => { console.error(e); process.exit(1); });
