/** Render supported extension source through actual Mermaid. */
import { readFile, stat, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { JSDOM } from 'jsdom';
import { registerInvestigationDiagrams, renderStandaloneInvestigationDiagram, LIMITS } from '../dist/index.js';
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
  const { svg, diagramType } = await renderStandaloneInvestigationDiagram(mermaid, 'investigation-diagram', source, theme);
  await writeFile(output, svg, 'utf8');
  console.log('Rendered '+diagramType+' to '+output);
}
main().catch(error => { console.error(error instanceof Error ? error.message : String(error)); process.exitCode = 1; });
