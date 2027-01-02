import { glyphBoundary, required } from './layout.mjs';

/** @typedef {import('./layout.mjs').PedigreeNode} PedigreeNode */
/** @typedef {{x: number, y: number}} Point */
/** @typedef {import('@mermaid-js/core/svg').SvgWriter} SvgWriter */
/** @typedef {import('@mermaid-js/core/svg').SafeColor} SafeColor */

/** Original geometric primitives; no externally supplied artwork. */
/** @param {SvgWriter} writer @param {PedigreeNode} node @param {import('@mermaid-js/core/svg').Attrs} attributes */
export function drawShape(writer, node, attributes) {
  if (node.symbol === 'circle') writer.leaf('circle', { ...attributes, cx: node.x, cy: node.y, r: node.radius });
  else if (node.symbol === 'square') writer.leaf('rect', { ...attributes, x: node.x - node.radius, y: node.y - node.radius, width: 2 * node.radius, height: 2 * node.radius });
  else if (node.symbol === 'triangle') writer.leaf('polygon', { ...attributes, points: [node.x, node.y - node.radius, node.x + node.radius, node.y + node.radius, node.x - node.radius, node.y + node.radius] });
  else writer.leaf('polygon', { ...attributes, points: [node.x, node.y - node.radius, node.x + node.radius, node.y, node.x, node.y + node.radius, node.x - node.radius, node.y] });
}

/** @param {PedigreeNode} node @param {number} index @param {number} count */
function sectorPolygon(node, index, count) {
  const start = -Math.PI / 2 + index * Math.PI * 2 / count;
  const end = -Math.PI / 2 + (index + 1) * Math.PI * 2 / count;
  const angles = [start, end];
  // Sampling a circle stays inside the original boundary. Polygon corners are
  // added exactly, so partitions meet their square/diamond/triangle outline.
  for (let step = 0; step <= 144; step += 1) {
    const angle = -Math.PI / 2 + step * Math.PI / 72;
    if (angle > start && angle < end) angles.push(angle);
  }
  if (node.symbol === 'triangle') for (const angle of [-Math.PI / 2, Math.PI / 4, Math.PI * 3 / 4]) {
    if (angle > start && angle < end) angles.push(angle);
  }
  const boundary = angles.sort((a, b) => a - b).map(angle => glyphBoundary(node, { x: node.x + Math.cos(angle), y: node.y + Math.sin(angle) }));
  return count === 1 ? boundary : [{ x: node.x, y: node.y }, ...boundary];
}

/** @param {Point[]} polygon @param {number} [slope] @returns {[Point, Point][]} */
function hatchSegments(polygon, slope = 1) {
  /** @type {[Point, Point][]} */
  const segments = [];
  const intercepts = polygon.map(point => point.y - slope * point.x);
  for (let intercept = Math.ceil(Math.min(...intercepts) / 6) * 6; intercept < Math.max(...intercepts); intercept += 6) {
    const hits = [];
    for (let index = 0; index < polygon.length; index += 1) {
      const a = required(polygon[index], 'hatch start');
      const b = required(polygon[(index + 1) % polygon.length], 'hatch end');
      const denominator = b.y - a.y - slope * (b.x - a.x);
      if (Math.abs(denominator) < 1e-10) continue;
      const t = (intercept - a.y + slope * a.x) / denominator;
      if (t >= 0 && t < 1) hits.push({ x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y) });
    }
    hits.sort((a, b) => a.x - b.x);
    if (hits.length >= 2) segments.push([required(hits[0], 'first hatch intersection'), required(hits.at(-1), 'last hatch intersection')]);
  }
  return segments;
}

/** @param {SvgWriter} writer @param {PedigreeNode} node @param {{line: SafeColor, background: SafeColor, text: SafeColor}} palette */
export function drawConditionPartitions(writer, node, palette) {
  for (const [index, condition] of node.conditions.entries()) {
    const polygon = sectorPolygon(node, index, node.conditions.length);
    const filled = condition.status === 'present';
    writer.open('g', { class: `pedigree-condition condition-${condition.status} carrier-${condition.carrierStatus} clinical-${condition.clinicalStatus}`, 'data-id': condition.id,
      'aria-label': `${condition.label}: ${condition.status}; carrier ${condition.carrierStatus}; clinical ${condition.clinicalStatus}` });
    writer.leaf('polygon', { class: 'pedigree-condition-sector', points: polygon.flatMap(point => [point.x, point.y]),
      fill: filled ? palette.line : palette.background, stroke: palette.line, 'stroke-width': 0.7 });
    /** @type {[Point, Point][]} */
    const pattern = [];
    if (filled && [1, 3].includes(index)) pattern.push(...hatchSegments(polygon, 0));
    if (filled && [2, 3].includes(index)) {
      for (const [start, end] of hatchSegments(polygon.map(point => ({ x: point.y, y: point.x })), 0)) {
        pattern.push([{ x: start.y, y: start.x }, { x: end.y, y: end.x }]);
      }
    }
    for (const [start, end] of pattern) writer.leaf('path', { class: `pedigree-condition-pattern pattern-${index + 1}`,
      d: writer.path().moveTo(start.x, start.y).lineTo(end.x, end.y).done(), fill: 'none', stroke: palette.background, 'stroke-width': 1.2 });
    if (condition.carrierStatus === 'carrier') {
      for (const [start, end] of hatchSegments(polygon, [1, -1, 0.5, -0.5][index])) writer.leaf('path', {
        class: 'pedigree-carrier-hatch', d: writer.path().moveTo(start.x, start.y).lineTo(end.x, end.y).done(),
        fill: 'none', stroke: filled ? palette.background : palette.line, 'stroke-width': 1.5,
      });
    }
    const marker = condition.status === 'unknown' ? '?' : condition.status === 'uncertain' ? '~' : condition.status === 'not-recorded' ? '-' : '';
    if (marker) {
      const angle = -Math.PI / 2 + (index + 0.5) * Math.PI * 2 / node.conditions.length;
      const radius = node.conditions.length === 1 ? 0 : 10;
      writer.open('text', { class: 'pedigree-condition-marker', x: node.x + Math.cos(angle) * radius,
        y: node.y + Math.sin(angle) * radius + 3, 'text-anchor': 'middle', 'font-size': 10, fill: palette.text });
      writer.text(marker); writer.close();
    }
    if (condition.clinicalStatus === 'presymptomatic') {
      const angle = -Math.PI / 2 + (index + 0.5) * Math.PI * 2 / node.conditions.length;
      const x = node.x + (node.conditions.length === 1 ? 0 : Math.cos(angle) * 8);
      const hits = [];
      for (let i = 0; i < polygon.length; i += 1) {
        const a = required(polygon[i], 'clinical marker start');
        const b = required(polygon[(i + 1) % polygon.length], 'clinical marker end');
        if (Math.abs(b.x - a.x) < 1e-10) continue;
        const t = (x - a.x) / (b.x - a.x);
        if (t >= 0 && t < 1) hits.push(a.y + t * (b.y - a.y));
      }
      const top = Math.max(node.y - 14, Math.min(...hits)) + 1;
      const bottom = Math.min(node.y + 14, Math.max(...hits)) - 1;
      if (bottom > top) {
        const d = writer.path().moveTo(x, top).lineTo(x, bottom).done();
        writer.leaf('path', { d, fill: 'none', stroke: palette.background, 'stroke-width': 4 });
        writer.leaf('path', { class: 'pedigree-presymptomatic', d, fill: 'none', stroke: palette.line, 'stroke-width': 1.5 });
      }
    }
    writer.close();
  }
  if (node.conditions.length) drawShape(writer, node, { class: 'pedigree-glyph-outline', fill: 'none', stroke: palette.line, 'stroke-width': 2 });
}
