import { build } from 'esbuild';
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

export async function buildBrowserHost() {
  const output = new URL('../artifacts/browser-assets/', import.meta.url);
  await mkdir(output, { recursive: true });
  const result = await build({
    absWorkingDir: fileURLToPath(new URL('../', import.meta.url)),
    entryPoints: ['scripts/browser-entry.mjs'],
    outdir: fileURLToPath(output), entryNames: 'entry', chunkNames: 'chunk-[hash]',
    bundle: true, splitting: true, format: 'esm', platform: 'browser', target: 'es2022',
    sourcemap: true, metafile: true, logLevel: 'warning',
  });
  await writeFile(new URL('build-manifest.json', output), `${JSON.stringify(result.metafile, null, 2)}\n`);
  return output;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  await buildBrowserHost();
  console.log('Pedigree host bundled; no browser was launched.');
}
