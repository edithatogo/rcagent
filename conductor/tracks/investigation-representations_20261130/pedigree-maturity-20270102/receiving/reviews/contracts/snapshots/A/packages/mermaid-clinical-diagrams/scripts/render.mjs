import { readFile, writeFile } from 'node:fs/promises';
import { createMermaid } from 'mermaid';
import { registerClinicalDiagrams, renderStandalonePedigree } from '../src/index.mjs';

const [input, output, theme = 'default', ...extra] = process.argv.slice(2);
if (!input || !output || extra.length || !['default', 'dark'].includes(theme)) {
  console.error('Usage: npm run render -- input.mmd output.svg [default|dark]');
  process.exitCode = 2;
} else {
  try {
    const mermaid = createMermaid();
    await registerClinicalDiagrams(mermaid);
    const result = await renderStandalonePedigree(mermaid, 'pedigree-export', await readFile(input, 'utf8'), theme);
    await writeFile(output, `${result.svg}\n`, { flag: 'wx' });
    console.log(`Rendered ${result.document.persons.length} supplied persons.`);
    for (const warning of result.warnings) console.warn(`${warning.code}: ${warning.message}`);
  } catch (error) {
    console.error(error instanceof Error ? error.message : 'Pedigree rendering failed');
    process.exitCode = 1;
  }
}
