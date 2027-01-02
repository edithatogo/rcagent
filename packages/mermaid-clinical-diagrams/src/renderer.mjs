import { checkColor, checkStyle, streamWriter } from '@mermaid-js/core/svg';
import { layoutPedigree, wrapPedigreeText, glyphBoundary, required, PEDIGREE_FONT_SIZE, PEDIGREE_LINE_HEIGHT } from './layout.mjs';
import { drawShape, drawConditionPartitions } from './glyphs.mjs';
import { validatePedigree } from './pedigree.mjs';

/** @typedef {import('@mermaid-js/core/svg').SvgWriter} SvgWriter */
/** @typedef {import('@mermaid-js/core/svg').Attrs} Attrs */
/** @typedef {import('@mermaid-js/core/svg').SafeColor} SafeColor */
/** @typedef {import('../index.d.ts').PedigreeDocument} PedigreeDocument */
/** @typedef {import('../index.d.ts').PedigreePerson} PedigreePerson */
/** @typedef {import('../index.d.ts').PedigreeDiagnostic} PedigreeDiagnostic */
/** @typedef {ReturnType<typeof layoutPedigree>} PedigreeLayout */
/** @typedef {PedigreeLayout['nodes'][number]} PedigreeNode */
/** @typedef {{x: number, y: number}} Point */
/** @typedef {{background: SafeColor, symbol: SafeColor, text: SafeColor, muted: SafeColor, line: SafeColor, font: Attrs, typography: PedigreeLayout['typography']}} Palette */
/** @typedef {{lines?: readonly string[], marker?: boolean, className?: string, bold?: boolean, anchor?: 'start' | 'middle' | 'end', muted?: boolean}} TextOptions */
/** @typedef {Partial<Pick<import('@mermaid-js/core').RenderContext, 'config' | 'theme' | 'warn' | 'availableWidth' | 'idPrefix' | 'rootId' | 'version'>> & {pedigreeAdmission?: import('../index.d.ts').PedigreeAdmissionPolicy}} RendererContext */

const FONT = checkStyle(['font-family:DejaVu Sans Mono, monospace']).text;
const palettes = {
  default: { background: '#ffffff', text: '#172033', muted: '#334155', line: '#172033' },
  dark: { background: '#101827', text: '#f8fafc', muted: '#cbd5e1', line: '#f8fafc' },
};

/** @param {SvgWriter} w @param {string} value */
function title(w, value) { w.open('title'); w.text(value); w.close(); }

/**
 * @param {SvgWriter} w
 * @param {string} value
 * @param {number} x
 * @param {number} y
 * @param {number} width
 * @param {Palette} palette
 * @param {TextOptions} [options]
 */
function text(w, value, x, y, width, palette, options = {}) {
  const lines = options.lines ?? wrapPedigreeText(value, width);
  const typography = options.marker ? undefined : palette.typography;
  const lineHeight = typography?.lineHeight ?? PEDIGREE_LINE_HEIGHT;
  w.open('text', { class: options.className ?? 'pedigree-label', x, y, ...palette.font, 'xml:space': 'preserve',
    'font-size': typography?.font.size ?? PEDIGREE_FONT_SIZE, 'font-weight': options.bold ? 'bold' : 'normal',
    'text-anchor': options.anchor ?? 'start', fill: options.muted ? palette.muted : palette.text });
  for (const [index, line] of lines.entries()) {
    w.open('tspan', { x, dy: index ? lineHeight : 0 }); w.text(line); w.close();
  }
  w.close();
  return lines.length * lineHeight;
}

/** @param {SvgWriter} w @param {readonly Point[]} points @param {Palette} palette @param {Attrs} [extra] */
function path(w, points, palette, extra = {}) {
  const first = required(points[0], 'path start');
  const builder = w.path().moveTo(first.x, first.y);
  for (const point of points.slice(1)) builder.lineTo(point.x, point.y);
  w.leaf('path', { d: builder.done(), fill: 'none', stroke: palette.line, 'stroke-width': 2,
    'stroke-linejoin': 'round', 'stroke-linecap': 'round', ...extra });
}

/** @param {SvgWriter} w @param {string} value @param {PedigreeNode} node @param {Palette} palette @param {string} className */
function innerMarker(w, value, node, palette, className) {
  const size = Math.min(12, 28 / (value.length * 0.65));
  /** @type {Attrs} */
  const attrs = { x: node.x, y: node.y + 4, 'font-size': size, 'font-weight': 'bold', 'text-anchor': 'middle', ...palette.font };
  w.open('text', { ...attrs, class: 'pedigree-marker-halo', 'aria-hidden': 'true', fill: palette.background, stroke: palette.background, 'stroke-width': 3 });
  w.text(value); w.close();
  w.open('text', { ...attrs, class: className, fill: palette.text }); w.text(value); w.close();
}

/** @param {readonly Point[]} points @param {number} offset */
function offsetPoints(points, offset) {
  /** @param {Point} a @param {Point} b */
  const normal = (a, b) => {
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    return length ? { x: -(b.y - a.y) / length, y: (b.x - a.x) / length } : { x: 0, y: 0 };
  };
  return points.map((point, index) => {
    const previous = index ? normal(required(points[index - 1], 'previous offset point'), point)
      : normal(point, required(points[index + 1], 'next offset point'));
    const next = index + 1 < points.length ? normal(point, required(points[index + 1], 'next offset point')) : previous;
    return { x: point.x + offset * (previous.x + next.x) / 2, y: point.y + offset * (previous.y + next.y) / 2 };
  });
}

/** @param {SvgWriter} w @param {PedigreeNode} node @param {Palette} palette @param {'proband' | 'consultand'} role @param {boolean} [upper] */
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
  if (role === 'proband') text(w, 'P', start.x - 16, start.y + 5, 20, palette, { bold: true, marker: true, className: 'pedigree-proband-marker' });
  w.close();
}

/** @param {SvgWriter} w @param {PedigreeNode} node @param {PedigreePerson} supplied @param {PedigreeDocument} document @param {Palette} palette @param {number} labelOffset */
function person(w, node, supplied, document, palette, labelOffset) {
  const symbolDescription = `supplied ${supplied.displaySymbol}${node.symbol === supplied.displaySymbol ? '' : `; displayed ${node.symbol} for ${required(supplied.reproductiveOutcome, 'reproductive outcome').status}`}`;
  const findingDescription = node.conditions.length ? `selected condition partitions ${node.conditions.map((/** @type {{id: string}} */ condition) => condition.id).join(', ')}` : `finding ${node.findingStatus}`;
  const description = `${node.id}: ${supplied.label}; ${symbolDescription}; ${findingDescription}; life ${supplied.lifeStatus ?? 'not recorded'}`;
  w.open('g', { class: 'pedigree-person', 'data-id': node.id, 'aria-label': description });
  title(w, description);
  const fill = node.findingStatus === 'present' ? palette.line : palette.symbol;
  const attrs = { class: `pedigree-glyph finding-${node.findingStatus}`, fill, stroke: palette.line, 'stroke-width': 2 };
  drawShape(w, node, attrs);
  // Open condition sectors and their marker halos share the symbol's surface.
  drawConditionPartitions(w, node, { ...palette, background: palette.symbol });
  const mark = node.findingStatus === 'unknown' ? '?' : node.findingStatus === 'uncertain' ? '~'
    : node.findingStatus === 'not-recorded' ? '-' : undefined;
  if (mark) text(w, mark, node.x, node.y + 5, 24, palette, { anchor: 'middle', className: 'pedigree-finding-marker', marker: true });
  if ((supplied.lifeStatus === 'deceased' && node.symbol !== 'triangle') || supplied.reproductiveOutcome?.status === 'stillbirth') {
    w.open('g', { class: 'pedigree-deceased', 'aria-label': 'Deceased' });
    const points = [{ x: node.x - 24, y: node.y + 24 }, { x: node.x + 24, y: node.y - 24 }];
    path(w, points, palette, { stroke: palette.background, 'stroke-width': 5 }); path(w, points, palette);
    w.close();
  }
  const outcome = supplied.reproductiveOutcome?.status;
  if (outcome === 'termination' || outcome === 'ectopic') path(w, [{ x: node.x - 24, y: node.y + 24 }, { x: node.x + 24, y: node.y - 24 }], palette, { class: 'pedigree-pregnancy-loss-slash' });
  if (outcome === 'ectopic' || outcome === 'stillbirth') text(w, outcome === 'ectopic' ? 'ECT' : 'SB', node.x + 45, node.y + 5, 32, palette, { anchor: 'middle', className: 'pedigree-pregnancy-outcome', marker: true });
  if (supplied.groupCount) {
    innerMarker(w, String(supplied.groupCount.value ?? 'n'), node, palette, 'pedigree-aggregate-count');
  }
  if (supplied.evaluated?.status === 'evaluated') text(w, '*', node.x + 30, node.y + 3, 20, palette, { className: 'pedigree-evaluated', marker: true });
  const adopted = ['adopted', 'adopted-in', 'adopted-out'].includes(supplied.adoption?.status ?? '')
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
  let y = node.y + labelOffset;
  for (const [index, line] of node.lines.entries()) {
    y += text(w, line, node.x, y, node.width, palette, { anchor: 'middle', bold: index === 0, lines: [line] });
  }
  w.close();
}

/** @param {SvgWriter} w @param {Point} origin @param {import('../index.d.ts').PedigreeReproductiveStatus['status']} status @param {Palette} palette @param {string} id */
function reproductiveEnd(w, origin, status, palette, id) {
  if (!['no-children', 'infertility'].includes(status)) return;
  w.open('g', { class: `pedigree-reproductive-status reproductive-${status}`, 'data-id': id, 'aria-label': `${id}: ${status}` });
  path(w, [origin, { x: origin.x, y: origin.y + 18 }], palette);
  for (const offset of status === 'infertility' ? [0, 5] : [0]) path(w, [{ x: origin.x - 9, y: origin.y + 18 + offset }, { x: origin.x + 9, y: origin.y + 18 + offset }], palette, { class: 'pedigree-reproductive-bar' });
  w.close();
}

/**
 * Native Mermaid 13 checked-writer renderer. No DOM, raw markup or external assets.
 * @param {PedigreeDocument} document
 * @param {PedigreeLayout} layout
 * @param {RendererContext} ctx
 * @param {SvgWriter} w
 */
export function writePedigree(document, layout, ctx, w) {
  const validation = validatePedigree(document, {
    ...(ctx.pedigreeAdmission === undefined ? {} : { admission: ctx.pedigreeAdmission }),
    operation: 'render',
  });
  if (!validation.valid) {
    throw Object.assign(new Error(`Invalid pedigree: ${validation.diagnostics.map((/** @type {PedigreeDiagnostic} */ item) => `${item.path}: ${item.code}`).join('; ')}`),
      { diagnostics: validation.diagnostics });
  }
  const theme = ctx.config?.theme === 'dark' ? 'dark' : 'default';
  const defaults = palettes[theme];
  const variables = ctx.config?.themeVariables ?? {};
  const supported = new Set(['fontFamily', 'fontSize', 'primaryColor', 'primaryTextColor', 'textColor', 'lineColor', 'background']);
  for (const key of Object.keys(variables)) if (!supported.has(key)) ctx.warn?.({ code: 'PEDIGREE_PRESENTATION_UNSUPPORTED',
    path: `themeVariables.${key}`, message: `Pedigree does not apply themeVariables.${key}.` });
  if (ctx.config?.theme && !['default', 'dark', 'base'].includes(ctx.config.theme)) ctx.warn?.({ code: 'PEDIGREE_PRESENTATION_UNSUPPORTED',
    path: 'theme', message: 'Pedigree supports default, dark and base themes; using the default palette with supported overrides.' });
  if (ctx.config && 'themeCSS' in ctx.config && ctx.config.themeCSS) ctx.warn?.({ code: 'PEDIGREE_PRESENTATION_UNSUPPORTED', path: 'themeCSS', message: 'Pedigree does not apply custom theme CSS.' });
  if (ctx.availableWidth !== undefined) ctx.warn?.({ code: 'PEDIGREE_PRESENTATION_UNSUPPORTED', path: 'availableWidth',
    message: 'Pedigree retains its measured family layout rather than reflowing to availableWidth.' });
  /** @param {string} name @param {string} fallback */
  const colour = (name, fallback) => required(checkColor(ctx.theme && Object.hasOwn(variables, name) ? ctx.theme.value(name) : fallback), `checked ${name} colour`);
  const ink = Object.hasOwn(variables, 'primaryTextColor') ? 'primaryTextColor' : 'textColor';
  const palette = { background: colour('background', defaults.background), symbol: colour('primaryColor', defaults.background),
    text: colour(ink, defaults.text), muted: colour(ink, defaults.muted), line: colour('lineColor', defaults.line),
    font: layout.typography ? checkStyle([`font-family:${layout.typography.font.family}`]).text : FONT,
    typography: layout.typography };
  const prefix = `${ctx.idPrefix || document.id}-pedigree`;
  const titleId = `${prefix}-title`; const descriptionId = `${prefix}-description`;
  w.open('svg', { xmlns: 'http://www.w3.org/2000/svg', id: ctx.rootId ?? ctx.idPrefix ?? document.id,
    class: 'rcagent-pedigree', width: layout.width, height: layout.height, viewBox: [0, 0, layout.width, layout.height],
    role: 'img', 'aria-roledescription': 'clinical pedigree', 'aria-labelledby': titleId, 'aria-describedby': descriptionId,
    'data-mermaid-version': ctx.version ?? '13.0.0' });
  w.open('title', { id: titleId }); w.text(document.accessibilityTitle || document.title); w.close();
  w.open('desc', { id: descriptionId });
  w.text(`${document.description ?? document.title}. ${document.dataClassification === 'synthetic' ? 'Synthetic supplied pedigree' : 'Clinical supplied pedigree admitted by the calling host'}. ${layout.readingRows.join('\n')}`); w.close();
  w.leaf('rect', { class: 'pedigree-background', x: 0, y: 0, width: layout.width, height: layout.height, fill: palette.background });
  let y = layout.topBaseline;
  w.open('g', { class: 'pedigree-header' });
  for (const [index, line] of layout.header.entries()) y += text(w, line, 32, y, layout.textWidth, palette, { bold: index === 0, lines: required(layout.headerLines[index], 'header text lines') }) + 10;
  for (const [index, line] of layout.legend.entries()) y += text(w, line, 32, y, layout.textWidth, palette, { muted: true, className: 'pedigree-legend', lines: required(layout.legendLines[index], 'legend text lines') }) + 10;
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
        const first = required(points[0], 'union start'); const last = required(points.at(-1), 'union end');
        const ordered = union.memberIds.map(id => required(nodes.get(id), 'union member')).sort((a, b) => Math.hypot(a.x - first.x, a.y - first.y) - Math.hypot(b.x - first.x, b.y - first.y));
        points[0] = glyphBoundary(required(ordered[0], 'first union member'), first);
        points[points.length - 1] = glyphBoundary(required(ordered[1], 'second union member'), last);
        path(w, points, palette, { class: 'pedigree-union-line' });
      }
    } else path(w, union.points, palette, { class: 'pedigree-union-line' });
    if (union.termination) {
      const points = union.points;
      const i = Math.max(0, Math.floor((points.length - 1) / 2));
      const from = required(points[i], 'relationship break start'); const to = required(points[i + 1], 'relationship break end');
      const centre = { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 };
      const horizontal = Math.abs(to.x - from.x) >= Math.abs(to.y - from.y);
      path(w, horizontal ? [{ x: centre.x - 7, y: centre.y }, { x: centre.x + 7, y: centre.y }]
        : [{ x: centre.x, y: centre.y - 7 }, { x: centre.x, y: centre.y + 7 }], palette,
      { class: 'pedigree-relationship-break', stroke: palette.background, 'stroke-width': 10 });
    }
    if (union.reproductiveStatus) reproductiveEnd(w, union.junction ?? required(union.points[Math.floor(union.points.length / 2)], 'reproductive status origin'), union.reproductiveStatus.status, palette, union.id);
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
    const dash = relation.kind === 'adoptive' ? '6 4' : relation.kind === 'foster' ? '2 4' : relation.kind === 'social' ? '8 3 2 3' : undefined;
    path(w, relation.points, palette, { class: 'pedigree-parentage-line', ...(dash ? checkStyle([`stroke-dasharray:${dash}`]).shape : {}) });
    if (relation.unknownLabel) text(w, '?', relation.unknownLabel.x, relation.unknownLabel.y, 24, palette, { anchor: 'middle', className: 'pedigree-unknown-parent', marker: true });
    if (relation.hypothesisLabel) text(w, relation.hypothesisLabel.text, relation.hypothesisLabel.x, relation.hypothesisLabel.y, 40, palette, { className: 'pedigree-hypothesis-label', marker: true });
    w.close();
  }
  for (const group of layout.multipleBirths) {
    w.open('g', { class: `pedigree-multiple-birth zygosity-${group.zygosity}`, 'data-id': group.id,
      'aria-label': `${group.id}: ${group.memberIds.join(', ')}; zygosity ${group.zygosity}` });
    for (const branch of group.branches) path(w, branch.points, palette, { class: 'pedigree-multiple-birth-branch', 'data-id': branch.childId });
    for (const connector of group.connectors) for (const segment of connector.segments) path(w, segment, palette, { class: 'pedigree-monozygotic-connector' });
    if (group.zygosity === 'unknown') text(w, '?', group.origin.x + 15, group.origin.y + 23, 20, palette, { className: 'pedigree-zygosity-unknown', marker: true });
    w.close();
  }
  w.close();
  w.open('g', { class: 'pedigree-people', ...palette.font });
  const supplied = new Map(document.persons.map(item => [item.id, item]));
  for (const node of layout.nodes) person(w, node, required(supplied.get(node.id), 'supplied person'), document, palette, layout.labelOffset);
  w.close();
  y = layout.detailsTop;
  w.open('g', { class: 'pedigree-reading-alternative', 'aria-label': 'Complete source declarations and relationships' });
  y += text(w, 'Source declarations and relationships', 32, y, layout.textWidth, palette, { bold: true, lines: layout.readingHeading }) + 20;
  for (const [index, row] of layout.readingRows.entries()) y += text(w, row, 32, y, layout.textWidth, palette, { lines: required(layout.readingLines[index], 'reading text lines') }) + 9;
  w.close();
  w.open('desc', { class: 'pedigree-source-metadata' });
  w.text(JSON.stringify({ source: document, renderer: 'rcagent-pedigree', version: '0.4.0', mermaid: ctx.version ?? '13.0.0',
    profile: document.notationProfile, conformance: 'documented-source-profile', clinicalQualification: 'not-established' }));
  w.close(); w.close();
}

/**
 * Render canonical JSON through the same checked writer used by the native plugin.
 * @param {PedigreeDocument} document
 * @param {import('../index.d.ts').PedigreeHostOptions & {theme?: 'default' | 'dark', id?: string}} [options]
 * @returns {string}
 */
export function renderPedigree(document, { theme = 'default', id = 'pedigree', admission } = {}) {
  if (!['default', 'dark'].includes(theme)) throw new TypeError('Supported pedigree themes are default and dark.');
  if (typeof id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,127}$/u.test(id)) throw new TypeError('SVG id must start with a letter and contain at most 128 letters, digits, underscores or hyphens.');
  const admissionOptions = admission === undefined ? {} : { admission };
  const layout = layoutPedigree(document, admissionOptions);
  const writer = streamWriter();
  writePedigree(document, layout, { config: { theme }, idPrefix: id, rootId: id, version: '13.0.0',
    ...(admission === undefined ? {} : { pedigreeAdmission: admission }) }, writer);
  return writer.finish();
}
