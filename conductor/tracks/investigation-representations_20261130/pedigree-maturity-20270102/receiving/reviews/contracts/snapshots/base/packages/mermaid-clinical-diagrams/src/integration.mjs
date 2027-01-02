import { parsePedigree } from './parser.mjs';
import { layoutPedigree } from './layout.mjs';
import { writePedigree } from './renderer.mjs';
import { detectPedigree } from './detector.mjs';

function sourceEnvelope(text) {
  let offset = 0;
  const statements = [];
  for (const line of text.split('\n')) {
    const kind = /^\s*([A-Za-z][A-Za-z0-9_-]*)\b/u.exec(line)?.[1];
    if (kind) statements.push({ kind, range: { start: offset, end: offset + line.length } });
    offset += line.length + 1;
  }
  return {
    ast: { id: 'pedigree', type: 'pedigree', range: { start: 0, end: text.length },
      children: statements.map((statement, index) => ({ id: `statement:${index}`, type: statement.kind, range: statement.range })) },
    statements, symbols: [],
  };
}

/** Native Mermaid 13 plugin: no shared mutable parser/database/render state. */
export function createPedigreeDiagram({ admission } = {}) {
  return {
  kind: 'diagram', id: 'rcagent-pedigree', formats: ['svg'], layoutKind: 'custom',
  detector: detectPedigree,
  parse(text) {
    const envelope = sourceEnvelope(text);
    try {
      const model = parsePedigree(text, { admission, operation: 'parse' });
      return { model, diagnostics: [], edgeCount: model.parentages.length + model.unions.length, ...envelope };
    } catch (error) {
      const lines = text.split('\n');
      const line = Number.isInteger(error?.line) ? Math.max(1, Math.min(error.line, lines.length)) : 1;
      const column = Number.isInteger(error?.column) ? Math.max(1, error.column) : 1;
      const start = Math.min(text.length, lines.slice(0, line - 1).reduce((count, value) => count + value.length + 1, 0) + column - 1);
      return { model: null, ...envelope, diagnostics: [{ severity: 'error', code: error?.code || 'PEDIGREE_INPUT',
        message: error instanceof Error ? error.message : 'Invalid pedigree input', range: { start, end: Math.min(text.length, start + 1) } }] };
    }
  },
  layout: model => layoutPedigree(model, { admission }),
  render: (model, layout, context, writer) => writePedigree(model, layout, { ...context, pedigreeAdmission: admission }, writer),
  };
}

export const pedigreeDiagram = createPedigreeDiagram();

/** Register only the optional clinical type; native Mermaid types remain available. */
export async function registerClinicalDiagrams(mermaid, options = {}) {
  await mermaid.registerExternalDiagrams([options.admission ? createPedigreeDiagram(options) : pedigreeDiagram]);
}
