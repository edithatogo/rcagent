/** Safe SVG primitives shared by the external Mermaid diagram renderers. */
import type { Attributes, DiagramAnalysis, DiagramEdge, DiagramModel, DiagramNode } from './model.js';

const NS = 'http://www.w3.org/2000/svg';
export type Theme = 'default' | 'dark';
export interface Point { x: number; y: number }
export interface Box extends Point { width: number; height: number }
export interface Dimensions { width: number; height: number }
export interface Palette {
  background: string; surface: string; text: string; muted: string; line: string;
  accent: string; warning: string;
}
export interface SvgContext {
  svg: SVGSVGElement; root: SVGGElement; edges: SVGGElement; nodes: SVGGElement;
  annotations: SVGGElement; palette: Palette; markerId: string;
}
export type Layout = (context: SvgContext, model: DiagramModel, analysis: DiagramAnalysis) => Dimensions;
export const FONT_SIZE = 14;
export const LINE_HEIGHT = 19;
export const FONT_FAMILY = 'DejaVu Sans Mono, monospace';

export function element<K extends keyof SVGElementTagNameMap>(
  parent: Element, name: K, attributes: Record<string, string | number> = {}, text?: string,
): SVGElementTagNameMap[K] {
  const item = parent.ownerDocument.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attributes)) {
    if (typeof value === 'number' && !Number.isFinite(value)) throw new Error('Non-finite SVG coordinate');
    item.setAttribute(key, String(value));
  }
  if (text !== undefined) item.textContent = text;
  parent.appendChild(item);
  return item;
}

function cellWidth(character: string): number {
  if (/\p{Mark}/u.test(character)) return 0;
  const point = character.codePointAt(0) ?? 0;
  return point >= 0x1100 && (point <= 0x115f || point >= 0x2329) ? 2 : 1;
}

/** Conservative monospace wrapping; this is layout, not a measured browser bound. */
export function wrapText(value: string, width: number): string[] {
  const columns = Math.max(4, Math.floor(width / 8.6));
  const output: string[] = [];
  for (const paragraph of value.replace(/\r\n?/gu, '\n').split('\n')) {
    let line = '';
    let cells = 0;
    for (const word of paragraph.split(/\s+/u)) {
      if (!word) continue;
      const letters = Array.from(word);
      const wordCells = letters.reduce((sum, letter) => sum + cellWidth(letter), 0);
      if (line && cells + 1 + wordCells > columns) {
        output.push(line); line = ''; cells = 0;
      }
      if (line) { line += ' '; cells += 1; }
      for (const letter of letters) {
        const size = cellWidth(letter);
        if (cells + size > columns && line) {
          output.push(line); line = ''; cells = 0;
        }
        line += letter; cells += size;
      }
    }
    output.push(line);
  }
  return output.length ? output : [''];
}

export function textBlock(
  parent: Element, value: string, x: number, y: number, width: number,
  palette: Palette, options: { anchor?: 'start' | 'middle'; bold?: boolean; muted?: boolean; className?: string } = {},
): number {
  const lines = wrapText(value, width);
  const text = element(parent, 'text', {
    x, y, 'font-family': FONT_FAMILY, 'font-size': FONT_SIZE,
    fill: options.muted ? palette.muted : palette.text,
    'text-anchor': options.anchor ?? 'start', 'font-weight': options.bold ? '700' : '400',
    class: options.className ?? 'diagram-label',
    'data-layout-left': options.anchor === 'middle' ? x - width / 2 : x,
    'data-layout-top': y - FONT_SIZE, 'data-layout-width': width,
    'data-layout-height': lines.length * LINE_HEIGHT + 4,
  });
  for (let index = 0; index < lines.length; index += 1) {
    element(text, 'tspan', { x, dy: index === 0 ? 0 : LINE_HEIGHT }, lines[index]);
  }
  return lines.length * LINE_HEIGHT;
}

export function attributeText(attributes: Attributes): string {
  return Object.entries(attributes).map(([key, value]) => `${key}: ${JSON.stringify(value)}`).join('; ');
}

export function nodeDescription(node: DiagramNode): string {
  return `${node.id} [${node.type}]: ${node.label}${Object.keys(node.attributes).length ? `; ${attributeText(node.attributes)}` : ''}`;
}

export function nodeLines(node: DiagramNode, extra: string[] = []): string[] {
  const result = [`[${node.type}] ${node.id}`, node.label];
  const status = node.attributes.status;
  if (typeof status === 'string') result.push(`Status: ${status}`);
  return [...result, ...extra];
}

export function nodeSize(node: DiagramNode, width = 210, extra: string[] = []): Dimensions {
  return { width, height: 24 + nodeLines(node, extra).reduce((sum, line) => sum + wrapText(line, width - 24).length * LINE_HEIGHT, 0) };
}

export function nodeBox(
  context: SvgContext, node: DiagramNode, box: Box,
  options: { shape?: 'rect' | 'rounded' | 'ellipse' | 'diamond'; extra?: string[] } = {},
): SVGGElement {
  const group = element(context.nodes, 'g', { 'data-node-id': node.id, 'data-node-type': node.type, role: 'group', 'aria-label': nodeDescription(node) });
  element(group, 'title', {}, nodeDescription(node));
  const common = { fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.6 };
  const shape = options.shape ?? 'rounded';
  if (shape === 'ellipse') {
    element(group, 'ellipse', { cx: box.x + box.width / 2, cy: box.y + box.height / 2, rx: box.width / 2, ry: box.height / 2, ...common });
  } else if (shape === 'diamond') {
    element(group, 'polygon', { points: `${box.x + box.width / 2},${box.y} ${box.x + box.width},${box.y + box.height / 2} ${box.x + box.width / 2},${box.y + box.height} ${box.x},${box.y + box.height / 2}`, ...common });
  } else {
    element(group, 'rect', { ...box, rx: shape === 'rounded' ? 9 : 0, ...common });
  }
  let y = box.y + 22;
  for (const [index, line] of nodeLines(node, options.extra).entries()) {
    y += textBlock(group, line, box.x + box.width / 2, y, box.width - 24, context.palette, { anchor: 'middle', bold: index === 1, muted: index === 0 });
  }
  return group;
}

export function center(box: Box): Point { return { x: box.x + box.width / 2, y: box.y + box.height / 2 }; }

export function boundary(box: Box, target: Point): Point {
  const start = center(box);
  const dx = target.x - start.x; const dy = target.y - start.y;
  if (dx === 0 && dy === 0) return start;
  const factor = 1 / Math.max(Math.abs(dx) / (box.width / 2), Math.abs(dy) / (box.height / 2));
  return { x: start.x + dx * factor, y: start.y + dy * factor };
}

export function edgeLabel(edge: DiagramEdge): string {
  const parts = [edge.label];
  for (const field of ['kind', 'sign', 'status']) {
    const value = edge.attributes[field];
    if (typeof value === 'string') parts.push(`${field}: ${value}`);
  }
  if (edge.attributes.delay === true || typeof edge.attributes.delay === 'string') parts.push(`delay: ${edge.attributes.delay}`);
  return parts.filter(Boolean).join(' | ');
}

export function labelBox(context: SvgContext, parent: Element, value: string, point: Point, width = 180): void {
  if (!value) return;
  const height = wrapText(value, width - 12).length * LINE_HEIGHT + 10;
  element(parent, 'rect', { x: point.x - width / 2, y: point.y - height / 2, width, height, rx: 4, fill: context.palette.background, 'fill-opacity': 0.97 });
  textBlock(parent, value, point.x, point.y - height / 2 + 18, width - 12, context.palette, { anchor: 'middle', className: 'edge-label' });
}

export function drawEdge(
  context: SvgContext, edge: DiagramEdge, start: Point, end: Point,
  options: { arrow?: boolean; path?: string; label?: string; labelPoint?: Point; dashed?: boolean; labelWidth?: number } = {},
): SVGGElement {
  const group = element(context.edges, 'g', { 'data-edge-id': edge.id, 'data-from': edge.from, 'data-to': edge.to, role: 'group', 'aria-label': `${edge.id}: ${edge.from} to ${edge.to}; ${edge.label}; ${attributeText(edge.attributes)}` });
  element(group, 'title', {}, `${edge.id}: ${edge.from} → ${edge.to}; ${edge.label}; ${attributeText(edge.attributes)}`);
  const status = edge.attributes.status;
  const uncertain = typeof status === 'string' && ['absent', 'unknown', 'hypothesis', 'unassessed', 'contested'].includes(status);
  const path = element(group, 'path', {
    d: options.path ?? `M ${start.x} ${start.y} L ${end.x} ${end.y}`,
    fill: 'none', stroke: context.palette.line, 'stroke-width': 1.8,
    ...(options.arrow === false ? {} : { 'marker-end': `url(#${context.markerId})` }),
  });
  if (options.dashed || uncertain || edge.attributes.sign === '?') path.setAttribute('stroke-dasharray', '7 5');
  labelBox(context, group, options.label ?? edgeLabel(edge), options.labelPoint ?? { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 }, options.labelWidth);
  return group;
}

export function drawBoxEdge(context: SvgContext, edge: DiagramEdge, boxes: Map<string, Box>, options: Parameters<typeof drawEdge>[4] = {}): void {
  const from = boxes.get(edge.from); const to = boxes.get(edge.to);
  if (!from || !to) throw new Error('Renderer received an unresolved edge');
  const start = boundary(from, center(to)); const end = boundary(to, center(from));
  drawEdge(context, edge, start, end, options);
}

export function heading(context: SvgContext, value: string, x: number, y: number, width: number): number {
  return textBlock(context.annotations, value, x, y, width, context.palette, { bold: true });
}

function details(context: SvgContext, model: DiagramModel, analysis: DiagramAnalysis, y: number, width: number): number {
  const group = element(context.svg, 'g', { 'data-section': 'details', role: 'group', 'aria-label': 'Complete source declarations and interpretation details' });
  y += textBlock(group, 'Source declarations and interpretation details', 32, y, width - 64, context.palette, { bold: true }) + 10;
  const rows: string[] = [];
  if (Object.keys(model.options).length) rows.push(`Options — ${attributeText(model.options)}`);
  for (const node of model.nodes) rows.push(nodeDescription(node));
  for (const edge of model.edges) rows.push(`${edge.id}: ${edge.from} → ${edge.to}; ${edge.label}; ${attributeText(edge.attributes)}`);
  for (const loop of model.loops) rows.push(`Loop ${loop.id}: ${loop.edges.join(' → ')}; ${analysis.loops?.[loop.id] ?? 'classification unavailable'}`);
  if (model.series) rows.push(`Series ${model.series.name}: ${JSON.stringify(model.series.values)}; fixed baseline observations: ${model.baseline}`);
  if (analysis.xmr) rows.push(`XmR calculation: ${JSON.stringify(analysis.xmr)}`);
  if (analysis.pathProbabilities) rows.push(`Outcome path probabilities: ${JSON.stringify(analysis.pathProbabilities)}`);
  for (const row of rows) y += textBlock(group, row, 32, y, width - 64, context.palette) + 9;
  return y + 24;
}

/** Render actual SVG DOM, with no markup interpolation, external resources or geometry mocks. */
export function renderWithLayout(
  svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme, layout: Layout,
): void {
  const palette: Palette = theme === 'dark'
    ? { background: '#0b1120', surface: '#172033', text: '#f8fafc', muted: '#cbd5e1', line: '#cbd5e1', accent: '#a5d6ff', warning: '#ffb4b4' }
    : { background: '#ffffff', surface: '#f1f5f9', text: '#111827', muted: '#334155', line: '#334155', accent: '#075985', warning: '#991b1b' };
  const prefix = Array.from(svg.id || 'diagram').map(char => char.codePointAt(0)?.toString(16)).join('_');
  const markerId = `investigation_${prefix}_arrow`;
  const defs = element(svg, 'defs');
  const marker = element(defs, 'marker', { id: markerId, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' });
  element(marker, 'path', { d: 'M 0 0 L 10 5 L 0 10 Z', fill: palette.line });
  const root = element(svg, 'g', { 'data-diagram-kind': model.kind });
  const edges = element(root, 'g', { 'data-layer': 'edges' });
  const nodes = element(root, 'g', { 'data-layer': 'nodes' });
  const annotations = element(root, 'g', { 'data-layer': 'annotations' });
  const context: SvgContext = { svg, root, edges, nodes, annotations, palette, markerId };
  const dimensions = layout(context, model, analysis);
  if (!Number.isFinite(dimensions.width) || !Number.isFinite(dimensions.height) || dimensions.width <= 0 || dimensions.height <= 0) throw new Error('Invalid diagram dimensions');
  // Expand the canvas using the renderer's own conservative text rectangles.
  // These are calculable layout bounds, not invented browser measurements.
  let minX = 0; let minY = 0; let maxX = dimensions.width; let maxY = dimensions.height;
  for (const text of root.querySelectorAll('text[data-layout-left]')) {
    const x = Number(text.getAttribute('data-layout-left'));
    const y = Number(text.getAttribute('data-layout-top'));
    minX = Math.min(minX, x - 12); minY = Math.min(minY, y - 12);
    maxX = Math.max(maxX, x + Number(text.getAttribute('data-layout-width')) + 12);
    maxY = Math.max(maxY, y + Number(text.getAttribute('data-layout-height')) + 12);
  }
  const offsetX = -minX; const offsetY = -minY;
  const width = Math.max(640, maxX + offsetX);
  const header = element(svg, 'g', { 'data-section': 'header' });
  let headerHeight = 30;
  headerHeight += textBlock(header, model.title || `${model.kind} diagram`, 32, headerHeight, width - 64, palette, { bold: true }) + 8;
  if (model.description) headerHeight += textBlock(header, model.description, 32, headerHeight, width - 64, palette) + 8;
  headerHeight += 14;
  root.setAttribute('transform', `translate(${offsetX} ${headerHeight + offsetY})`);
  const height = details(context, model, analysis, headerHeight + maxY + offsetY + 32, width);
  const background = element(svg, 'rect', { x: 0, y: 0, width, height, fill: palette.background, 'data-background': 'true' });
  svg.insertBefore(background, svg.firstChild);
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('width', String(width));
  svg.setAttribute('height', String(height));
  svg.setAttribute('style', `max-width: none; width: ${width}px; height: ${height}px; background: ${palette.background}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('data-renderer', 'rcagent-mermaid-investigation');
  element(svg, 'desc', { 'data-source-metadata': 'true' }, JSON.stringify({ kind: model.kind, source: model, analysis }));
}
