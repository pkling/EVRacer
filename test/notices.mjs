// The site must carry the licence text of every library built into it. node test/notices.mjs
import { readFileSync } from 'node:fs';
const read = p => readFileSync(new URL('../' + p, import.meta.url), 'utf8').replace(/\r\n/g, '\n'), notices = read('public/THIRD-PARTY-NOTICES.txt'), bad = [];
for (const d of Object.keys(JSON.parse(read('package.json')).dependencies)) if (!notices.includes(read(`node_modules/${d}/LICENSE`).trim())) bad.push(`public/THIRD-PARTY-NOTICES.txt lacks the current licence text of ${d}`);
if (!read('index.html').includes('href="./THIRD-PARTY-NOTICES.txt"')) bad.push('index.html does not link to the notices');
console.log(bad.length ? bad.join('\n') : 'notices ok'); process.exit(bad.length ? 1 : 0);
