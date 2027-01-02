import { parsePedigree, PedigreeSyntaxError } from './parser.mjs';
import { layoutPedigree, required } from './layout.mjs';
import { writePedigree } from './renderer.mjs';
import { detectPedigree } from './detector.mjs';

/**
 * Mask native trivia without changing UTF-16 offsets or quoted pedigree text.
 * Mermaid's preprocessor locates directives even inside quoted strings.
 * @param {string} text
 * @param {import('@mermaid-js/core').DiagramParseContext | undefined} context
 */
function nativeBody(text, context) {
  if (!context) return text;
  const { bodyStart, directives } = context.preprocessed;
  const characters = text.split('');
  /** @param {number} start @param {number} end */
  const mask = (start, end) => {
    for (let index = start; index < end; index += 1) {
      if (characters[index] !== '\r' && characters[index] !== '\n') characters[index] = ' ';
    }
  };
  mask(0, bodyStart);
  const ranges = new Map(directives.map(directive => [directive.range.start, directive.range.end]));
  let quoted = false;
  for (let index = bodyStart; index < text.length; index += 1) {
    const character = text[index];
    if (quoted && character === '\\') { index += 1; continue; }
    if (character === '"') { quoted = !quoted; continue; }
    if (character === '\n') quoted = false;
    if (quoted) continue;
    const end = ranges.get(index);
    if (end !== undefined) { mask(index, end); index = end - 1; }
    else if (text.startsWith('%%', index)) {
      const newline = text.indexOf('\n', index);
      index = newline < 0 ? text.length : newline - 1;
    }
  }
  return characters.join('');
}

/** @param {string} text
 * @returns {Pick<import('@mermaid-js/core/parser-kit').ParseResult<import('../index.d.ts').PedigreeDocument | null>, 'ast' | 'statements' | 'symbols'>} */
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

/**
 * Native Mermaid 13 plugin: no shared mutable parser/database/render state.
 * @param {import('../index.d.ts').PedigreeHostOptions} [options]
 * @returns {import('@mermaid-js/core').DiagramPlugin<import('../index.d.ts').PedigreeDocument | null, ReturnType<typeof layoutPedigree>>}
 */
export function createPedigreeDiagram(options = {}) {
  return {
  kind: 'diagram', id: 'rcagent-pedigree', formats: ['svg'], layoutKind: 'custom',
  detector: detectPedigree,
  parse(text, context) {
    const body = nativeBody(text, context);
    const envelope = sourceEnvelope(body);
    try {
      const model = parsePedigree(body, { ...options, operation: 'parse' });
      // The canonical title is a supplied assertion. A frontmatter title is not
      // silently substituted into it or claimed as an applied display setting.
      const frontMatter = context?.preprocessed.frontMatter;
      /** @type {import('@mermaid-js/core/parser-kit').Diagnostic[]} */
      const diagnostics = frontMatter?.title ? [{ severity: 'warning', code: 'PEDIGREE_PRESENTATION_UNSUPPORTED',
        message: 'The pedigree title declaration takes precedence; the frontmatter title is not applied.', range: frontMatter.yamlRange }] : [];
      return { model, diagnostics, edgeCount: model.parentages.length + model.unions.length, ...envelope };
    } catch (error) {
      const lines = text.split('\n');
      const line = error instanceof PedigreeSyntaxError ? Math.max(1, Math.min(error.line, lines.length)) : 1;
      const column = error instanceof PedigreeSyntaxError ? Math.max(1, error.column) : 1;
      const start = Math.min(text.length, lines.slice(0, line - 1).reduce((count, value) => count + value.length + 1, 0) + column - 1);
      return { model: null, ...envelope, diagnostics: [{ severity: 'error', code: error instanceof PedigreeSyntaxError ? error.code : 'PEDIGREE_INPUT',
        message: error instanceof Error ? error.message : 'Invalid pedigree input', range: { start, end: Math.min(text.length, start + 1) } }] };
    }
  },
  layout: (model, context) => layoutPedigree(required(model, 'parsed model'), { ...options, context }),
  render: (model, layout, context, writer) => writePedigree(required(model, 'parsed model'), layout, { ...context,
    ...(options.admission ? { pedigreeAdmission: options.admission } : {}) }, writer),
  };
}

export const pedigreeDiagram = createPedigreeDiagram();

/** Register only the optional clinical type; native Mermaid types remain available.
 * @param {import('mermaid').Mermaid} mermaid
 * @param {import('../index.d.ts').PedigreeHostOptions} [options] */
export async function registerClinicalDiagrams(mermaid, options = {}) {
  await mermaid.registerExternalDiagrams([options.admission ? createPedigreeDiagram(options) : pedigreeDiagram]);
}
