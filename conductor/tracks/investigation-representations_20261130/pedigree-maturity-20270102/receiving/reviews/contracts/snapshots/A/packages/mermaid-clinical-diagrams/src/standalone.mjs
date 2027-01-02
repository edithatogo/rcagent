/** Fixed source/resource policy for the supplied DOM-free CLI and browser host. */
import { assertInert } from '@mermaid-js/core/svg';
import { parsePedigree } from './parser.mjs';

/** Reject host configuration before Mermaid can consume it.
 * @param {unknown} source
 * @param {import('../index.d.ts').PedigreeHostOptions} [options]
 */
export function assertStandalonePedigreeSource(source, { admission } = {}) {
  if (typeof source !== 'string' || new TextEncoder().encode(source).length > 262144) {
    throw new Error('Invalid or oversized standalone pedigree source');
  }
  if (/%%\s*\{/u.test(source) || /^\s*---(?:\s|$)/mu.test(source)) {
    throw new Error('Standalone pedigree source configuration/frontmatter is unsupported');
  }
  return parsePedigree(source, { ...(admission === undefined ? {} : { admission }), operation: 'parse' });
}

/** Use the exact runtime's checked SVG parser, with the host's narrower resource scope.
 * @param {unknown} svg
 */
export function assertStandaloneSvg(svg) {
  if (typeof svg !== 'string') throw new TypeError('Standalone pedigree output must be SVG text');
  assertInert(svg, { securityLevel: 'strict', themeStyle: false, gradient: false });
  if (/<(?:a|image|animate|animateMotion)\b|\s(?:href|target)\s*=/iu.test(svg)) {
    throw new Error('Standalone pedigree SVG forbids links, images and animation');
  }
}

/** The supplied host owns this Mermaid instance and its fixed theme.
 * @param {import('mermaid').Mermaid} mermaid
 * @param {string} id
 * @param {string} source
 * @param {'default' | 'dark'} [theme]
 * @param {import('../index.d.ts').PedigreeHostOptions} [options]
 */
export async function renderStandalonePedigree(mermaid, id, source, theme = 'default', { admission } = {}) {
  const document = assertStandalonePedigreeSource(source, admission === undefined ? {} : { admission });
  if (typeof id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id) || !['default', 'dark'].includes(theme)) {
    throw new Error('Invalid standalone pedigree ID or theme');
  }
  mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme });
  const parsed = await mermaid.parse(source);
  if (!parsed || parsed.diagramType !== 'rcagent-pedigree') throw new Error('Standalone rendering requires the pedigree extension');
  const { svg, warnings } = await mermaid.render(id, source);
  assertStandaloneSvg(svg);
  return { svg, diagramType: parsed.diagramType, document, warnings };
}
