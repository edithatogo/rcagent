/** This fixture server belongs to the independently authorised hosted Actions test environment. */
import { createServer } from 'node:http';
import { readFile, readdir } from 'node:fs/promises';
import { buildBrowserHost } from './browser-build.mjs';

if (process.env.GITHUB_ACTIONS !== 'true' || process.env.CI !== 'true') {
  throw new Error('Browser qualification is hosted-only. Local browser navigation was blocked in the authoring environment; do not substitute a localhost or data URL to bypass that restriction.');
}

const output = await buildBrowserHost();
const names = (await readdir(new URL('../examples/', import.meta.url))).filter(name => /^[a-z][a-z0-9-]*\.mmd$/u.test(name)).sort();
const fixtures = await Promise.all(names.map(async name => ({ name, source: await readFile(new URL(`../examples/${name}`, import.meta.url), 'utf8') })));
const canonicalDirectory = new URL('../examples/canonical/', import.meta.url);
const canonicalNames = await readdir(canonicalDirectory);
if (!canonicalNames.includes('action_traceability.json')) throw new Error('Required canonical fixture is missing');
const canonicalFixtures = await Promise.all(canonicalNames.filter(name => /^[a-z][a-z0-9_-]*\.json$/u.test(name)).sort().map(async name => ({
  name, view: JSON.parse(await readFile(new URL(name, canonicalDirectory), 'utf8')),
})));
const assets = new Set((await readdir(output)).filter(name => /^(?:entry|chunk-[A-Z0-9]+)\.js(?:\.map)?$/u.test(name)));
const css = `
:root { color-scheme: light; font-family: system-ui, sans-serif; color: #111827; background: #fff; }
:root[data-theme="dark"] { color-scheme: dark; color: #f8fafc; background: #0b1120; }
* { box-sizing: border-box; }
body { margin: 0; padding: 16px; }
main { max-width: 1480px; margin: auto; min-width: 0; }
h1 { font-size: 1.6rem; line-height: 1.25; }
form { display: flex; gap: 12px; flex-wrap: wrap; align-items: end; }
label { display: grid; gap: 4px; }
select, button { min-height: 44px; max-width: 100%; font: inherit; padding: 6px; }
figure { margin: 24px 0; min-width: 0; }
figcaption { font-weight: 700; margin-bottom: 8px; overflow-wrap: anywhere; }
.diagram-viewport { width: 100%; max-width: 100%; max-height: 70vh; overflow: auto; border: 1px solid #64748b; }
.diagram-viewport:focus-visible, summary:focus-visible, select:focus-visible, button:focus-visible { outline: 3px solid #0284c7; outline-offset: 3px; }
:root[data-theme="dark"] .diagram-viewport:focus-visible { outline-color: #7dd3fc; }
details { margin: 16px 0; }
summary { cursor: pointer; padding: 8px 0; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; font: 14px/1.6 "DejaVu Sans Mono", monospace; max-width: 100%; }
output { display: block; margin-top: 12px; min-height: 1.5em; }
`;
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Investigation diagram browser qualification</title><link rel="stylesheet" href="/host.css"></head><body><main>
<h1>Investigation diagram examples</h1>
<form id="diagram-controls"><label>Diagram<select id="diagram-select"></select></label><label>Colour theme<select id="theme-select"><option value="default">Light</option><option value="dark">Dark</option></select></label><button type="submit">Render diagram</button></form>
<output id="render-status" aria-live="polite"></output>
<figure aria-labelledby="diagram-caption"><figcaption id="diagram-caption"></figcaption><p id="viewport-help">Focus the diagram to scroll with the arrow keys or Page Down. Text keeps its original size. A complete reading alternative is below.</p><div id="diagram-viewport" class="diagram-viewport" role="region" tabindex="0" aria-label="Diagram viewport" aria-describedby="viewport-help"></div></figure>
<details id="reading-details"><summary>Read the complete diagram and evidence</summary><pre id="reading-alternative"></pre></details>
<details><summary>Read the source declarations</summary><pre id="source-declarations"></pre></details>
</main><script type="module" src="/entry.js"></script></body></html>`;

const server = createServer(async (request, response) => {
  const url = new URL(request.url ?? '/', 'http://127.0.0.1:4178');
  response.setHeader('Cache-Control', 'no-store');
  response.setHeader('X-Content-Type-Options', 'nosniff');
  response.setHeader('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self'; font-src 'self'; base-uri 'none'; object-src 'none'; frame-src 'none'");
  try {
    if (url.pathname === '/health') { response.setHeader('Content-Type', 'text/plain'); response.end('ready'); }
    else if (url.pathname === '/') { response.setHeader('Content-Type', 'text/html; charset=utf-8'); response.end(html); }
    else if (url.pathname === '/host.css') { response.setHeader('Content-Type', 'text/css'); response.end(css); }
    else if (url.pathname === '/fixtures.json') { response.setHeader('Content-Type', 'application/json'); response.end(JSON.stringify(fixtures)); }
    else if (url.pathname === '/canonical-fixtures.json') { response.setHeader('Content-Type', 'application/json'); response.end(JSON.stringify(canonicalFixtures)); }
    else if (assets.has(url.pathname.slice(1))) {
      response.setHeader('Content-Type', url.pathname.endsWith('.map') ? 'application/json' : 'text/javascript');
      response.end(await readFile(new URL(url.pathname.slice(1), output)));
    } else { response.statusCode = 404; response.end('Not found'); }
  } catch { response.statusCode = 500; response.end('Fixture serving failed'); }
});
server.listen(4178, '127.0.0.1', () => console.log('Hosted browser qualification fixtures ready.'));
for (const signal of ['SIGTERM', 'SIGINT']) process.on(signal, () => server.close(() => process.exit(0)));
