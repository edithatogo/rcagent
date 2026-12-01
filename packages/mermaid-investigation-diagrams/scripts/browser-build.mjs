/** Building static test assets is safe locally; browser navigation is a separate hosted job. */
import { build } from 'esbuild';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
export async function buildBrowserHost() {
  const output = new URL('../artifacts/browser-assets/', import.meta.url);
  await mkdir(output, { recursive: true });
  const result = await build({
    absWorkingDir: root, entryPoints: ['scripts/browser-entry.ts'],
    outdir: fileURLToPath(output), entryNames: 'entry', chunkNames: 'chunk-[hash]',
    bundle: true, splitting: true, format: 'esm', platform: 'browser', target: 'es2022',
    sourcemap: true, metafile: true, logLevel: 'warning',
  });
  await writeFile(new URL('build-manifest.json', output), JSON.stringify(result.metafile, null, 2) + '\n');
  return output;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  await buildBrowserHost();
  console.log('Browser host bundled; no browser was launched and no URL was opened.');
}
