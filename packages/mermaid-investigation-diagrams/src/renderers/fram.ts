/** FRAM function hexagons with six separately named aspects and aspect-bound couplings. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import {
  LINE_HEIGHT, type Dimensions, type Point, type SvgContext, type Theme,
  drawEdge, edgeLabel, element, nodeDescription, renderWithLayout, textBlock, wrapText,
} from '../svg.js';

const ASPECTS = [['I', 'input'], ['O', 'output'], ['P', 'precondition'], ['R', 'resource'], ['C', 'control'], ['T', 'time']] as const;

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const width = Math.max(850, model.nodes.length * 440 + 100);
  const laneHeights = model.edges.map(edge => wrapText(`${edge.attributes.fromAspect} → ${edge.attributes.toAspect}; ${edgeLabel(edge)}`, 200).length * LINE_HEIGHT + 35);
  const routingHeight = laneHeights.reduce((sum, height) => sum + height, 0) + 35;
  const maxHexHeight = Math.max(190, ...model.nodes.map(node => wrapText(`[function] ${node.id}\n${node.label}`, 125).length * LINE_HEIGHT + 90));
  const top = routingHeight + 35;
  const ports = new Map<string, Record<string, Point>>();
  let height = top + maxHexHeight;
  model.nodes.forEach((node, index) => {
    const x = 90 + index * 440; const y = top; const w = 270; const h = maxHexHeight;
    const cx = x + w / 2; const cy = y + h / 2;
    const points: Record<string, Point> = {
      I: { x, y: cy }, P: { x: cx - w / 4, y }, C: { x: cx + w / 4, y },
      O: { x: x + w, y: cy }, T: { x: cx + w / 4, y: y + h }, R: { x: cx - w / 4, y: y + h },
    };
    ports.set(node.id, points);
    const group = element(context.nodes, 'g', { 'data-node-id': node.id, 'data-node-type': 'function', role: 'group', 'aria-label': nodeDescription(node) });
    element(group, 'title', {}, nodeDescription(node));
    element(group, 'polygon', { points: ['I','P','C','O','T','R'].map(key => `${points[key]?.x},${points[key]?.y}`).join(' '), fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.8, 'data-symbol': 'fram-function' });
    const label = `[function] ${node.id}\n${node.label}`;
    const labelHeight = wrapText(label, 125).length * LINE_HEIGHT;
    textBlock(group, label, cx, cy - labelHeight / 2 + 14, 125, context.palette, { anchor: 'middle', bold: true });
    for (const [letter, name] of ASPECTS) {
      const point = points[letter];
      if (!point) throw new Error('Missing FRAM aspect port');
      const port = element(group, 'g', { 'data-aspect': letter, 'aria-label': `${name}: ${String(node.attributes[name] ?? 'unspecified')}` });
      element(port, 'circle', { cx: point.x, cy: point.y, r: 14, fill: context.palette.background, stroke: context.palette.line, 'stroke-width': 1.6 });
      textBlock(port, letter, point.x, point.y + 5, 22, context.palette, { anchor: 'middle', bold: true });
    }
    let detailY = y + h + 48;
    for (const [letter, name] of ASPECTS) {
      detailY += textBlock(group, `${letter} — ${name}: ${String(node.attributes[name] ?? 'unspecified')}`, x - 20, detailY, 330, context.palette) + 8;
    }
    if (typeof node.attributes.status === 'string') detailY += textBlock(group, `Status: ${node.attributes.status}`, x - 20, detailY, 330, context.palette);
    height = Math.max(height, detailY + 20);
  });
  let laneY = 20;
  model.edges.forEach((edge, index) => {
    const from = ports.get(edge.from); const to = ports.get(edge.to);
    const source = typeof edge.attributes.fromAspect === 'string' ? from?.[edge.attributes.fromAspect] : undefined;
    const target = typeof edge.attributes.toAspect === 'string' ? to?.[edge.attributes.toAspect] : undefined;
    if (!source || !target || !from?.I || !from.O || !to?.I || !to.O) throw new Error('FRAM coupling must reference an existing aspect');
    const laneHeight = laneHeights[index] ?? 60;
    laneY += laneHeight / 2;
    const sourceX = from.O.x + 35;
    const leftTarget = ['I','P','R'].includes(String(edge.attributes.toAspect));
    const targetX = leftTarget ? to.I.x - 35 : to.O.x + 35;
    const start = { x: source.x + 14, y: source.y };
    const end = { x: target.x + (leftTarget ? -14 : 14), y: target.y };
    const group = drawEdge(context, edge, start, end, {
      path: `M ${start.x} ${start.y} H ${sourceX} V ${laneY} H ${targetX} V ${end.y} H ${end.x}`,
      label: `${edge.attributes.fromAspect} → ${edge.attributes.toAspect}${edgeLabel(edge) ? `; ${edgeLabel(edge)}` : ''}`,
      labelPoint: { x: (sourceX + targetX) / 2, y: laneY }, labelWidth: 210,
    });
    group.setAttribute('data-from-aspect', String(edge.attributes.fromAspect));
    group.setAttribute('data-to-aspect', String(edge.attributes.toAspect));
    group.setAttribute('data-target-port', `${target.x},${target.y}`);
    laneY += laneHeight / 2;
  });
  return { width, height };
}

export function renderFram(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
