import { createHash } from 'node:crypto'; import { readdirSync, readFileSync } from 'node:fs';
// Browsers may reuse a saved file for ten minutes. Files in public/ keep their names, so each is asked for as name?v=<hash of its contents>.
// index.html is done here and src/ goes through asset() in src/assets.js; Vite puts a hash in the names of the scripts it builds.
const dir = new URL('public/', import.meta.url);
const v = Object.fromEntries(readdirSync(dir, { recursive: true, withFileTypes: true }).filter(f => f.isFile()).map(f => { const p = `${f.parentPath}/${f.name}`; return [p.slice(p.lastIndexOf('/public/') + 8).replace(/^\/+/, ''), createHash('sha256').update(readFileSync(p)).digest('hex').slice(0, 8)]; }));
const html = { name: 'public-versions', transformIndexHtml: { order: 'post', handler: s => s.replace(/\b((?:src|href)="(?:\.?\/)?([^"?#]+))"/g, (m, url, f) => v[f] ? `${url}?v=${v[f]}"` : m) } };
export default { base: './', define: { __VERSIONS__: JSON.stringify(v) }, plugins: [html], build: { target: 'esnext', chunkSizeWarningLimit: 4000, assetsDir: 'js' } };
