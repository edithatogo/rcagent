import { checkColor, checkStyle, streamWriter } from '@mermaid-js/core/svg';
import { layoutPedigree, wrapPedigreeText, glyphBoundary, PEDIGREE_FONT_SIZE, PEDIGREE_LINE_HEIGHT } from './layout.mjs';
import { drawShape, drawConditionPartitions } from './glyphs.mjs';
import { validatePedigree } from './pedigree.mjs';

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

function innerMarker(w, value, node, palette, className) {
  const size = Math.min(12, 28 / (value.length * 0.65));
  const attrs = { x: node.x, y: node.y + 4, 'font-size': size, 'font-weight': 'bold', 'text-anchor': 'middle', ...FONT };
  w.open('text', { ...attrs, class: 'pedigree-marker-halo', 'aria-hidden': 'true', fill: palette.background, stroke: palette.background, 'stroke-width': 3 });
  w.text(value); w.close();
  w.open('text', { ...attrs, class: className, fill: palette.text }); w.text(value); w.close();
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
  const symbolDescription = `supplied ${supplied.displaySymbol}${node.symbol === supplied.displaySymbol ? '' : `; displayed ${node.symbol} for ${supplied.reproductiveOutcome.status}`}`;
  const findingDescription = node.conditions.length ? `selected condition partitions ${node.conditions.map(condition => condition.id).join(', ')}` : `finding ${node.findingStatus}`;
  const description = `${node.id}: ${supplied.label}; ${symbolDescription}; ${findingDescription}; life ${supplied.lifeStatus ?? 'not recorded'}`;
  w.open('g', { class: 'pedigree-person', 'data-id': node.id, 'aria-label': description });
  title(w, description);
  const fill = node.findingStatus === 'present' ? palette.line : palette.background;
  const attrs = { class: `pedigree-glyph finding-${node.findingStatus}`, fill, stroke: palette.line, 'stroke-width': 2 };
  drawShape(w, node, attrs);
  drawConditionPartitions(w, node, palette);
  const mark = { unknown: '?', uncertain: '~', 'not-recorded': '-' }[node.findingStatus];
  if (mark) text(w, mark, node.x, node.y + 5, 24, palette, { anchor: 'middle', className: 'pedigree-finding-marker' });
  if ((supplied.lifeStatus === 'deceased' && node.symbol !== 'triangle') || supplied.reproductiveOutcome?.status === 'stillbirth') {
    w.open('g', { class: 'pedigree-deceased', 'aria-label': 'Deceased' });
    const points = [{ x: node.x - 24, y: node.y + 24 }, { x: node.x + 24, y: node.y - 24 }];
    path(w, points, palette, { stroke: palette.background, 'stroke-width': 5 }); path(w, points, palette);
    w.close();
  }
  const outcome = supplied.reproductiveOutcome?.status;
  if (['termination', 'ectopic'].includes(outcome)) path(w, [{ x: node.x - 24, y: node.y + 24 }, { x: node.x + 24, y: node.y - 24 }], palette, { class: 'pedigree-pregnancy-loss-slash' });
  if (outcome === 'ectopic' || outcome === 'stillbirth') text(w, outcome === 'ectopic' ? 'ECT' : 'SB', node.x + 45, node.y + 5, 32, palette, { anchor: 'middle', className: 'pedigree-pregnancy-outcome' });
  if (supplied.groupCount) {
    innerMarker(w, String(supplied.groupCount.value ?? 'n'), node, palette, 'pedigree-aggregate-count');
  }
  if (supplied.evaluated?.status === 'evaluated') text(w, '*', node.x + 30, node.y + 3, 20, palette, { className: 'pedigree-evaluated' });
  const adopted = ['adopted', 'adopted-in', 'adopted-out'].includes(supplied.adoption?.status)
    || document.parentages.some(relation => relation.childId === node.id && relation.kind === 'adoptive' && relation.certainty === 'reported' && !relation.hypothesisId);
  if (adopted) {
    for (const sign of [-1, 1]) path(w, [{ x: node.x + sign * 22, y: node.y - 25 }, { x: node.x + sign * 27, y: node.y - 25 },
      { x: node.x + sign * 27, y: node.y + 25 }, { x: node.x + sign * 22, y: node.y + 25 }], palette, { class: 'pedigree-adoption-bracket' });
  }
  const outgoing = document.parentages.filter(relation => relation.parentId === node.id);
  const donor = outgoing.some(relation => relation.kind === 'genetic' && relation.donor === true && relation.certainty === 'reported' && !relation.hypothesisId);
  const carrier = outgoing.some(relation => relation.kind === 'gestational' && relation.gestationalRole === 'carrier' && relation.certainty === 'reported' && !relation.hypothesisId);
  const symbols = [outcome === 'ongoing' ? 'P' : '', donor ? 'D' : '', carrier ? 'G' : ''].filter(Boolean);
  if (symbols.length) innerMarker(w, symbols.join('/'), node, palette,
    [outcome === 'ongoing' ? 'pedigree-pregnancy-marker' : '', donor || carrier ? 'pedigree-reproductive-role' : ''].filter(Boolean).join(' '));
  if (supplied.reproductiveStatus) reproductiveEnd(w, { x: node.x, y: node.y + node.radius }, supplied.reproductiveStatus.status, palette, node.id);
  if (document.probandId === node.id) arrow(w, node, palette, 'proband');
  if (document.consultandId === node.id) arrow(w, node, palette, 'consultand', document.probandId === node.id);
  let y = node.y + 61;
  for (const [index, line] of node.lines.entries()) {
    y += text(w, line, node.x, y, node.width, palette, { anchor: 'middle', bold: index === 0 });
  }
  w.close();
}

function reproductiveEnd(w, origin, status, palette, id) {
  if (!['no-children', 'infertility'].includes(status)) return;
  w.open('g', { class: `pedigree-reproductive-status reproductive-${status}`, 'data-id': id, 'aria-label': `${id}: ${status}` });
  path(w, [origin, { x: origin.x, y: origin.y + 18 }], palette);
  for (const offset of status === 'infertility' ? [0, 5] : [0]) path(w, [{ x: origin.x - 9, y: origin.y + 18 + offset }, { x: origin.x + 9, y: origin.y + 18 + offset }], palette, { class: 'pedigree-reproductive-bar' });
  w.close();
}

/** Native Mermaid 13 checked-writer renderer. No DOM, raw markup or external assets. */
export function writePedigree(document, layout, ctx, w) {
  const validation = validatePedigree(document, { admission: ctx.pedigreeAdmission, operation: 'render' });
  if (!validation.valid) {
    const error = new Error(`Invalid pedigree: ${validation.diagnostics.map(item => `${item.path}: ${item.code}`).join('; ')}`);
    error.diagnostics = validation.diagnostics; throw error;
  }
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
  w.text(`${document.description ?? document.title}. ${document.dataClassification === 'synthetic' ? 'Synthetic supplied pedigree' : 'Clinical supplied pedigree admitted by the calling host'}. ${layout.readingRows.join('\n')}`); w.close();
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
    if (union.termination) {
      const points = union.points;
      const i = Math.max(0, Math.floor((points.length - 1) / 2));
      const from = points[i]; const to = points[i + 1];
      const centre = { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 };
      const horizontal = Math.abs(to.x - from.x) >= Math.abs(to.y - from.y);
      path(w, horizontal ? [{ x: centre.x - 7, y: centre.y }, { x: centre.x + 7, y: centre.y }]
        : [{ x: centre.x, y: centre.y - 7 }, { x: centre.x, y: centre.y + 7 }], palette,
      { class: 'pedigree-relationship-break', stroke: palette.background, 'stroke-width': 10 });
    }
    if (union.reproductiveStatus) reproductiveEnd(w, union.junction ?? union.points[Math.floor(union.points.length / 2)], union.reproductiveStatus.status, palette, union.id);
    w.close();
  }
  for (const family of layout.families) {
    w.open('g', { class: 'pedigree-family', 'data-id': family.id, 'aria-label': `Declared parents in ${family.unionId}; children ${family.children.join(', ')}` });
    path(w, family.stem, palette, { class: 'pedigree-family-stem' }); path(w, family.bus, palette, { class: 'pedigree-sibship-line' }); w.close();
  }
  for (const relation of layout.parentages) {
    w.open('g', { class: `pedigree-parentage parentage-${relation.certainty} kind-${relation.kind} origin-${relation.origin}${relation.hypothesisId ? ' pedigree-hypothesis' : ''}`, 'data-id': relation.id,
      'aria-label': `${relation.id}: ${relation.parentId ?? 'unidentified parent slot'} to ${relation.childId}; ${relation.kind}; ${relation.certainty}${relation.hypothesisId ? `; hypothesis ${relation.hypothesisId}` : ''}` });
    title(w, `${relation.id}: ${relation.parentId ?? 'unidentified parent slot'} -> ${relation.childId}; ${relation.kind}; ${relation.certainty}${relation.hypothesisId ? `; candidate ${relation.hypothesisId}` : ''}`);
    const dash = { adoptive: '6 4', foster: '2 4', social: '8 3 2 3' }[relation.kind];
    path(w, relation.points, palette, { class: 'pedigree-parentage-line', ...(dash ? { 'stroke-dasharray': dash } : {}) });
    if (relation.unknownLabel) text(w, '?', relation.unknownLabel.x, relation.unknownLabel.y, 24, palette, { anchor: 'middle', className: 'pedigree-unknown-parent' });
    if (relation.hypothesisLabel) text(w, relation.hypothesisLabel.text, relation.hypothesisLabel.x, relation.hypothesisLabel.y, 40, palette, { className: 'pedigree-hypothesis-label' });
    w.close();
  }
  for (const group of layout.multipleBirths) {
    w.open('g', { class: `pedigree-multiple-birth zygosity-${group.zygosity}`, 'data-id': group.id,
      'aria-label': `${group.id}: ${group.memberIds.join(', ')}; zygosity ${group.zygosity}` });
    for (const branch of group.branches) path(w, branch.points, palette, { class: 'pedigree-multiple-birth-branch', 'data-id': branch.childId });
    for (const connector of group.connectors) for (const segment of connector.segments) path(w, segment, palette, { class: 'pedigree-monozygotic-connector' });
    if (group.zygosity === 'unknown') text(w, '?', group.origin.x + 15, group.origin.y + 23, 20, palette, { className: 'pedigree-zygosity-unknown' });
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
  w.text(JSON.stringify({ source: document, renderer: 'rcagent-pedigree', version: '0.3.1', mermaid: ctx.version ?? '13.0.0',
    profile: document.notationProfile, conformance: 'documented-source-profile', clinicalQualification: 'not-established' }));
  w.close(); w.close();
}

/** Render canonical JSON through the same checked writer used by the native plugin. */
export function renderPedigree(document, { theme = 'default', id = 'pedigree', admission } = {}) {
  if (!['default', 'dark'].includes(theme)) throw new TypeError('Supported pedigree themes are default and dark.');
  if (typeof id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id)) throw new TypeError('SVG id must start with a letter and contain at most 128 letters, digits, underscores or hyphens.');
  const layout = layoutPedigree(document, { admission });
  const writer = streamWriter();
  writePedigree(document, layout, { config: { theme }, idPrefix: id, rootId: id, version: '13.0.0', pedigreeAdmission: admission }, writer);
  return writer.finish();
}
