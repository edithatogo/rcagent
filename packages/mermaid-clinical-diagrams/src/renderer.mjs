import { checkColor, checkStyle, streamWriter } from '@mermaid-js/core/svg';
import { layoutPedigree, wrapPedigreeText, glyphBoundary, PEDIGREE_FONT_SIZE, PEDIGREE_LINE_HEIGHT } from './layout.mjs';

const FONT = checkStyle(['font-family:DejaVu Sans Mono, monospace']).text;
const palettes = {
  default: { background: '#ffffff', text: '#172033', muted: '#334155', line: '#172033' },
  dark: { background: '#101827', text: '#f8fafc', muted: '#cbd5e1', line: '#f8fafc' },
};

function title(w, value) { w.open('title'); w.text(value); w.close(); }

function text(w, value, x, y, width, palette, options = {}) {
  const lines = wrapPedigreeText(value, width);
  w.open('text', { class: options.className ?? 'pedigree-label', x, y, ...FONT,
    'font-size': PEDIGREE_FONT_SIZE, 'font-weight': options.bold ? 'bold' : 'normal',
    'text-anchor': options.anchor ?? 'start', fill: options.muted ? palette.muted : palette.text });
  for (const [index, line] of lines.entries()) {
    w.open('tspan', { x, dy: index ? PEDIGREE_LINE_HEIGHT : 0 }); w.text(line); w.close();
  }
  w.close();
  return lines.length * PEDIGREE_LINE_HEIGHT;
}

function path(w, points, palette, extra = {}) {
  const builder = w.path().moveTo(points[0].x, points[0].y);
  for (const point of points.slice(1)) builder.lineTo(point.x, point.y);
  w.leaf('path', { d: builder.done(), fill: 'none', stroke: palette.line, 'stroke-width': 2,
    'stroke-linejoin': 'round', 'stroke-linecap': 'round', ...extra });
}

function offsetPoints(points, offset) {
  const normal = (a, b) => {
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    return length ? { x: -(b.y - a.y) / length, y: (b.x - a.x) / length } : { x: 0, y: 0 };
  };
  return points.map((point, index) => {
    const previous = index ? normal(points[index - 1], point) : normal(point, points[index + 1]);
    const next = index + 1 < points.length ? normal(point, points[index + 1]) : previous;
    return { x: point.x + offset * (previous.x + next.x) / 2, y: point.y + offset * (previous.y + next.y) / 2 };
  });
}

function arrow(w, node, palette, role, upper = false) {
  const sign = upper ? -1 : 1;
  const start = { x: node.x - 61, y: node.y + sign * 37 };
  const end = glyphBoundary(node, start);
  const distance = Math.hypot(end.x - start.x, end.y - start.y);
  const dx = (end.x - start.x) / distance; const dy = (end.y - start.y) / distance;
  w.open('g', { class: `pedigree-${role}`, 'data-id': node.id, 'aria-label': `${node.id}: ${role}` });
  title(w, `${node.id}: ${role}`); path(w, [start, end], palette);
  w.leaf('polygon', { points: [end.x, end.y, end.x - dx * 9 - dy * 4, end.y - dy * 9 + dx * 4,
    end.x - dx * 9 + dy * 4, end.y - dy * 9 - dx * 4], fill: palette.line });
  if (role === 'proband') text(w, 'P', start.x - 16, start.y + 5, 20, palette, { bold: true });
  w.close();
}

function person(w, node, supplied, document, palette) {
  const description = `${node.id}: ${supplied.label}; supplied ${node.symbol}; finding ${node.findingStatus}; life ${supplied.lifeStatus ?? 'not recorded'}`;
  w.open('g', { class: 'pedigree-person', 'data-id': node.id, 'aria-label': description });
  title(w, description);
  const fill = node.findingStatus === 'present' ? palette.line : palette.background;
  const attrs = { class: `pedigree-glyph finding-${node.findingStatus}`, fill, stroke: palette.line, 'stroke-width': 2 };
  if (node.symbol === 'circle') w.leaf('circle', { ...attrs, cx: node.x, cy: node.y, r: node.radius });
  else if (node.symbol === 'square') w.leaf('rect', { ...attrs, x: node.x - node.radius, y: node.y - node.radius, width: 2 * node.radius, height: 2 * node.radius });
  else w.leaf('polygon', { ...attrs, points: [node.x, node.y - node.radius, node.x + node.radius, node.y, node.x, node.y + node.radius, node.x - node.radius, node.y] });
  const mark = { unknown: '?', uncertain: '~', 'not-recorded': '-' }[node.findingStatus];
  if (mark) text(w, mark, node.x, node.y + 5, 24, palette, { anchor: 'middle', className: 'pedigree-finding-marker' });
  if (supplied.lifeStatus === 'deceased') {
    w.open('g', { class: 'pedigree-deceased', 'aria-label': 'Deceased' });
    const points = [{ x: node.x - 24, y: node.y + 24 }, { x: node.x + 24, y: node.y - 24 }];
    path(w, points, palette, { stroke: palette.background, 'stroke-width': 5 }); path(w, points, palette);
    w.close();
  }
  if (document.probandId === node.id) arrow(w, node, palette, 'proband');
  if (document.consultandId === node.id) arrow(w, node, palette, 'consultand', document.probandId === node.id);
  let y = node.y + 61;
  for (const [index, line] of node.lines.entries()) {
    y += text(w, line, node.x, y, node.width, palette, { anchor: 'middle', bold: index === 0 });
  }
  w.close();
}

/** Native Mermaid 13 checked-writer renderer. No DOM, raw markup or external assets. */
export function writePedigree(document, layout, ctx, w) {
  const theme = ctx.config?.theme === 'dark' ? 'dark' : 'default';
  const palette = Object.fromEntries(Object.entries(palettes[theme]).map(([key, value]) => [key, checkColor(value)]));
  const prefix = `pedigree-${Array.from(ctx.idPrefix || document.id).map(character => character.codePointAt(0).toString(16)).join('-')}`;
  const titleId = `${prefix}-title`; const descriptionId = `${prefix}-description`;
  w.open('svg', { xmlns: 'http://www.w3.org/2000/svg', id: ctx.rootId ?? ctx.idPrefix ?? document.id,
    class: 'rcagent-pedigree', width: layout.width, height: layout.height, viewBox: [0, 0, layout.width, layout.height],
    role: 'img', 'aria-roledescription': 'clinical pedigree', 'aria-labelledby': titleId, 'aria-describedby': descriptionId,
    'data-mermaid-version': ctx.version ?? '13.0.0' });
  w.open('title', { id: titleId }); w.text(document.accessibilityTitle || document.title); w.close();
  w.open('desc', { id: descriptionId });
  w.text(`${document.description ?? document.title}. Synthetic supplied pedigree. ${layout.readingRows.join('\n')}`); w.close();
  w.leaf('rect', { class: 'pedigree-background', x: 0, y: 0, width: layout.width, height: layout.height, fill: palette.background });
  let y = 32;
  w.open('g', { class: 'pedigree-header' });
  for (const [index, line] of layout.header.entries()) y += text(w, line, 32, y, layout.textWidth, palette, { bold: index === 0 }) + 10;
  for (const line of layout.legend) y += text(w, line, 32, y, layout.textWidth, palette, { muted: true, className: 'pedigree-legend' }) + 10;
  w.close();
  w.open('g', { class: 'pedigree-relationships' });
  const nodes = new Map(layout.nodes.map(node => [node.id, node]));
  for (const union of layout.unions) {
    w.open('g', { class: `pedigree-union consanguinity-${union.consanguinity}`, 'data-id': union.id,
      'aria-label': `Union ${union.id}: ${union.memberIds.join(' and ')}; certainty ${union.certainty}; consanguinity ${union.consanguinity}` });
    title(w, `${union.id}: ${union.memberIds.join(' and ')}; ${union.certainty}; consanguinity ${union.consanguinity}`);
    if (union.consanguinity === 'present') {
      for (const offset of [-3, 3]) {
        const points = offsetPoints(union.points, offset);
        const [first, last] = [points[0], points.at(-1)];
        const ordered = union.memberIds.map(id => nodes.get(id)).sort((a, b) => Math.hypot(a.x - first.x, a.y - first.y) - Math.hypot(b.x - first.x, b.y - first.y));
        points[0] = glyphBoundary(ordered[0], first); points[points.length - 1] = glyphBoundary(ordered[1], last);
        path(w, points, palette, { class: 'pedigree-union-line' });
      }
    } else path(w, union.points, palette, { class: 'pedigree-union-line' });
    w.close();
  }
  for (const family of layout.families) {
    w.open('g', { class: 'pedigree-family', 'data-id': family.id, 'aria-label': `Declared parents in ${family.unionId}; children ${family.children.join(', ')}` });
    path(w, family.stem, palette, { class: 'pedigree-family-stem' }); path(w, family.bus, palette, { class: 'pedigree-sibship-line' }); w.close();
  }
  for (const relation of layout.parentages) {
    w.open('g', { class: `pedigree-parentage parentage-${relation.certainty} origin-${relation.origin}`, 'data-id': relation.id,
      'aria-label': `${relation.id}: ${relation.parentId ?? 'unidentified parent slot'} to ${relation.childId}; ${relation.certainty}` });
    title(w, `${relation.id}: ${relation.parentId ?? 'unidentified parent slot'} -> ${relation.childId}; ${relation.certainty}`);
    path(w, relation.points, palette, { class: 'pedigree-parentage-line' });
    if (relation.unknownLabel) text(w, '?', relation.unknownLabel.x, relation.unknownLabel.y, 24, palette, { anchor: 'middle', className: 'pedigree-unknown-parent' });
    w.close();
  }
  w.close();
  w.open('g', { class: 'pedigree-people' });
  const supplied = new Map(document.persons.map(item => [item.id, item]));
  for (const node of layout.nodes) person(w, node, supplied.get(node.id), document, palette);
  w.close();
  y = layout.detailsTop;
  w.open('g', { class: 'pedigree-reading-alternative', 'aria-label': 'Complete source declarations and relationships' });
  y += text(w, 'Source declarations and relationships', 32, y, layout.textWidth, palette, { bold: true }) + 20;
  for (const row of layout.readingRows) y += text(w, row, 32, y, layout.textWidth, palette) + 9;
  w.close();
  w.open('desc', { class: 'pedigree-source-metadata' });
  w.text(JSON.stringify({ source: document, renderer: 'rcagent-pedigree', version: '0.2.0', mermaid: ctx.version ?? '13.0.0',
    profile: document.notationProfile, conformance: 'documented-bounded-subset', clinicalQualification: 'not-established' }));
  w.close(); w.close();
}

/** Render canonical JSON through the same checked writer used by the native plugin. */
export function renderPedigree(document, { theme = 'default', id = 'pedigree' } = {}) {
  if (!['default', 'dark'].includes(theme)) throw new TypeError('Supported pedigree themes are default and dark.');
  if (typeof id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id)) throw new TypeError('SVG id must start with a letter and contain at most 128 letters, digits, underscores or hyphens.');
  const layout = layoutPedigree(document);
  const writer = streamWriter();
  writePedigree(document, layout, { config: { theme }, idPrefix: id, rootId: id, version: '13.0.0' }, writer);
  return writer.finish();
}
