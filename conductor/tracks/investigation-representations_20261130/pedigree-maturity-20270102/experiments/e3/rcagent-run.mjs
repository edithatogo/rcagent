import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [packagePath, input, output] = process.argv.slice(2);
if (!packagePath || !input || !output) throw new Error('Usage: node rcagent-run.mjs PACKAGE FAM OUTPUT');
const api = await import(pathToFileURL(join(resolve(packagePath), 'src/index.mjs')).href);
const imported = api.importPedigree(await readFile(input, 'utf8'), { format: 'plink-fam', dataClassification: 'synthetic' });
const { document, mappings } = imported;
for (const p of document.persons) p.label = mappings.externalIds[p.id];
const person = id => [mappings.familyIds[id], mappings.externalIds[id]];
const layout = api.layoutPedigree(document);
const semantics = {
  persons: document.persons.map(p => person(p.id)),
  geneticEdges: document.parentages.map(p => [...person(p.parentId), mappings.externalIds[p.childId]]),
  findings: document.persons.map(p => [...person(p.id), p.findings[0].status]),
  positions: layout.nodes.map(p => ({ familyId: mappings.familyIds[p.id], id: mappings.externalIds[p.id], x: p.x, y: p.y })),
  sourceGlyphIds: document.persons.map(p => p.id),
  losses: imported.losses,
  displayPolicy: 'Explicit supplied synthetic IDs become labels; external sex stays in mappings; neutral glyphs retained.'
};
await mkdir(output, { recursive: true });
await writeFile(join(output, 'result.svg'), api.renderPedigree(document, { id: 'comparative-pedigree' }));
await writeFile(join(output, 'canonical.json'), api.serializePedigree(document));
await writeFile(join(output, 'semantics.json'), JSON.stringify(semantics, null, 2) + '\n');
