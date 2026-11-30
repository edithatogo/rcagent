/** Render supported extension source through actual Mermaid. */
import { readFile, stat, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { JSDOM } from 'jsdom';
import { investigationDiagrams, registerInvestigationDiagrams, LIMITS } from '../dist/index.js';
async function main() {
  const [input, output, theme = 'default', ...extra] = process.argv.slice(2);
  if (!input || !output || extra.length || !['default', 'dark'].includes(theme)) {
    throw new Error('Usage: node scripts/render.mjs input.mmd output.svg [default|dark]');
  }
  if (resolve(input) === resolve(output)) throw new Error('Input and output paths must differ');
  if ((await stat(input)).size > LIMITS.sourceBytes) throw new Error('Source exceeds '+LIMITS.sourceBytes+' bytes');
  const source = await readFile(input, 'utf8');
  const dom = new JSDOM('<!doctype html><html><body></body></html>');
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.CSSStyleSheet = dom.window.CSSStyleSheet;
  const { default: mermaid } = await import('mermaid');
  await registerInvestigationDiagrams(mermaid);
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme });
  const parsed = await mermaid.parse(source);
  if (!parsed || !investigationDiagrams.some(definition => definition.id === parsed.diagramType)) {
    throw new Error('This command renders the registered investigation extensions; use a browser or Mermaid CLI for upstream-native types');
  }
  const { svg } = await mermaid.render('investigation-diagram', source);
  const rendered = new dom.window.DOMParser().parseFromString(svg, 'image/svg+xml');
  if (rendered.querySelector('parsererror,script,foreignObject,image,a')) throw new Error('Unexpected malformed, executable or external SVG content');
  await writeFile(output, svg, 'utf8');
  console.log('Rendered '+parsed.diagramType+' to '+output);
}
main().catch(error => { console.error(error instanceof Error ? error.message : String(error)); process.exitCode = 1; });
