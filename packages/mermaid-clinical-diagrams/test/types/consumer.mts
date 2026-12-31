import { createMermaid, type DiagramPlugin } from 'mermaid';
import {
  parsePedigree, validatePedigree, layoutPedigree, renderPedigree,
  pedigreeDiagram, registerClinicalDiagrams, renderStandalonePedigree,
  type PedigreeDocument, type PedigreeLayout, type PedigreePerson,
} from '@rcagent/mermaid-clinical-diagrams';

const source = 'pedigree-beta\ndata synthetic\nsource S "Fixture"\nperson P "[Patient A]" symbol=diamond source=S';
const document: PedigreeDocument = parsePedigree(source);
const valid: boolean = validatePedigree(document).valid;
const layout: PedigreeLayout = layoutPedigree(document);
const width: number = layout.width;
const svg: string = renderPedigree(document, { theme: 'dark' });
const plugin: DiagramPlugin<PedigreeDocument | null, PedigreeLayout> = pedigreeDiagram;
const mermaid = createMermaid();
await registerClinicalDiagrams(mermaid);
await mermaid.registerPlugins([plugin]);
const result = await renderStandalonePedigree(mermaid, 'typed-example', source);
const title: string = result.document.title;
const person: PedigreePerson = { id: 'P', label: '[Patient A]', displaySymbol: 'diamond', sourceRefs: ['S'] };
// @ts-expect-error Unsupported display symbols must be rejected at authoring time too.
person.displaySymbol = 'triangle';
// @ts-expect-error Only the explicitly supported themes are part of this API.
renderPedigree(document, { theme: 'unrecognised' });
void [valid, width, svg, title, person];
