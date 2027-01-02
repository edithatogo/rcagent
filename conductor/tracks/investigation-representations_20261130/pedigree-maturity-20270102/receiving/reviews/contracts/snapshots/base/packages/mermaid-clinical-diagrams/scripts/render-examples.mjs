import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { dirname, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createMermaid } from 'mermaid';
import { registerClinicalDiagrams, renderStandalonePedigree } from '../src/index.mjs';

const packageRoot = fileURLToPath(new URL('../', import.meta.url));
const sha256 = value => createHash('sha256').update(value).digest('hex');
const themes = ['default', 'dark'];

async function filesBelow(path) {
  const entries = await readdir(resolve(packageRoot, path), { withFileTypes: true });
  const files = [];
  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name, 'en'))) {
    const child = `${path}/${entry.name}`;
    if (entry.isDirectory()) files.push(...await filesBelow(child));
    else if (entry.isFile()) files.push(child);
    else throw new Error(`Source identity does not admit a symlink or special file: ${child}`);
  }
  return files;
}

async function sourceIdentity() {
  const paths = [
    ...await filesBelow('src'), ...await filesBelow('schema'), ...await filesBelow('examples'),
    'contract.json', 'package.json', 'package-lock.json', 'index.d.ts', 'scripts/render-examples.mjs',
  ].sort();
  const files = await Promise.all(paths.map(async path => {
    const data = await readFile(resolve(packageRoot, path));
    return { path, bytes: data.byteLength, sha256: sha256(data) };
  }));
  return { algorithm: 'sha256', files, digest: sha256(JSON.stringify(files)) };
}

function executionContext() {
  if (process.env.GITHUB_ACTIONS !== 'true') {
    return { kind: 'local', githubSha: null, runId: null, runAttempt: null, repository: null };
  }
  const { CI, GITHUB_SHA, GITHUB_RUN_ID, GITHUB_RUN_ATTEMPT, GITHUB_REPOSITORY } = process.env;
  if (CI !== 'true' || !/^[0-9a-f]{40}$/u.test(GITHUB_SHA ?? '') || !/^\d+$/u.test(GITHUB_RUN_ID ?? '') ||
      !/^\d+$/u.test(GITHUB_RUN_ATTEMPT ?? '') || !/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/u.test(GITHUB_REPOSITORY ?? '')) {
    throw new Error('Hosted render evidence requires complete native GitHub Actions identity variables');
  }
  return { kind: 'github-actions', githubSha: GITHUB_SHA, runId: GITHUB_RUN_ID,
    runAttempt: GITHUB_RUN_ATTEMPT, repository: GITHUB_REPOSITORY };
}

async function main() {
  const [destination = 'artifacts/rendered-examples', ...extra] = process.argv.slice(2);
  if (extra.length) throw new Error('Usage: npm run render:examples -- [new-output-directory]');
  const startedAt = new Date().toISOString();
  const execution = executionContext();
  const source = await sourceIdentity();
  const packageMetadata = JSON.parse(await readFile(resolve(packageRoot, 'package.json'), 'utf8'));
  const mermaidPackage = JSON.parse(await readFile(new URL(import.meta.resolve('mermaid/package.json')), 'utf8'));
  const corePackage = JSON.parse(await readFile(new URL(import.meta.resolve('@mermaid-js/core/package.json')), 'utf8'));
  if (mermaidPackage.version !== packageMetadata.peerDependencies.mermaid ||
      corePackage.version !== packageMetadata.peerDependencies['@mermaid-js/core']) {
    throw new Error('Installed rendering runtimes do not match the exact declared peer versions');
  }
  const examples = (await readdir(resolve(packageRoot, 'examples'))).filter(name => name.endsWith('.mmd')).sort();
  if (!examples.length || examples.some(name => !/^[a-z][a-z0-9-]*\.mmd$/u.test(name))) throw new Error('Example inventory is empty or contains an unsupported filename');
  const output = resolve(destination);
  await mkdir(dirname(output), { recursive: true });
  await mkdir(output); // An existing result directory is never reused or overwritten.
  const mermaid = createMermaid();
  await registerClinicalDiagrams(mermaid);
  const renders = [];
  for (const name of examples) {
    const bytes = await readFile(resolve(packageRoot, 'examples', name));
    for (const theme of themes) {
      const result = await renderStandalonePedigree(mermaid, `pedigree-${name.slice(0, -4)}-${theme}`, bytes.toString('utf8'), theme);
      if (result.warnings.length) throw new Error(`Example ${name} produced runtime warnings in ${theme}`);
      const filename = `${name.slice(0, -4)}-${theme}.svg`;
      const svg = Buffer.from(`${result.svg}\n`, 'utf8');
      await writeFile(resolve(output, filename), svg, { flag: 'wx' });
      renders.push({ input: { path: `examples/${name}`, bytes: bytes.byteLength, sha256: sha256(bytes) }, theme,
        output: { path: filename, bytes: svg.byteLength, sha256: sha256(svg) },
        diagramType: result.diagramType, persons: result.document.persons.length,
        unions: result.document.unions.length, parentages: result.document.parentages.length, warnings: result.warnings });
    }
  }
  const finalSource = await sourceIdentity();
  if (JSON.stringify(source) !== JSON.stringify(finalSource)) throw new Error('Source changed while examples rendered; no acceptance manifest was written');
  const manifest = {
    schemaVersion: 1, programmeLeaf: 'CM01', status: 'passed', startedAt, completedAt: new Date().toISOString(),
    execution, runtime: { node: process.version, mermaid: mermaidPackage.version, core: corePackage.version },
    source: { ...source, unchanged: true, authority: 'content hashes; Git ancestry is verified separately' },
    exampleInventory: examples, themes, renders,
    totals: { examples: examples.length, svgRenders: renders.length, warnings: 0 },
    acceptance: 'actual native Mermaid SVG rendering; browser geometry and clinical qualification remain separate',
  };
  await writeFile(resolve(output, 'manifest.json'), `${JSON.stringify(manifest, null, 2)}\n`, { flag: 'wx' });
  console.log(`Rendered ${renders.length} pedigree SVGs with source-bound evidence at ${relative(process.cwd(), output) || '.'}`);
}

await main().catch(error => {
  console.error(error instanceof Error ? error.message : 'Pedigree example qualification failed');
  process.exitCode = 1;
});
