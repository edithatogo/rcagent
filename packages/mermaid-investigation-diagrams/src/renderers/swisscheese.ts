/** Defence layers with supplied gap positions; unknown gaps are never manufactured. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { numberAttribute } from '../model.js';
import {
  LINE_HEIGHT, type Dimensions, type Point, type SvgContext, type Theme,
  drawEdge, edgeLabel, element, heading, nodeDescription, nodeLines,
  renderWithLayout, textBlock, wrapText,
} from '../svg.js';

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const nodes = [...model.nodes].sort((left, right) => (numberAttribute(left.attributes, 'order') ?? 0) - (numberAttribute(right.attributes, 'order') ?? 0));
  const width = Math.max(860, nodes.length * 320 + 80);
  const points = new Map<string, Point>();
  const explicitGaps = new Set<string>();
  const pairs = new Map<string, string[]>();
  for (const edge of model.edges) { const key = JSON.stringify([edge.from, edge.to]); pairs.set(key, [...(pairs.get(key) ?? []), edge.id]); }
  const labelHeight = Math.max(45, ...model.edges.map(edge => wrapText(`[${edge.id}] ${edgeLabel(edge)} | gap alignment unknown`, 168).length * LINE_HEIGHT + 10));
  // Known-gap trajectories are centred on the plates. Reserve half of the
  // wrapped label stack on each side, including the lane separation.
  const sideRoom = (labelHeight + 20) * Math.max(1, ...[...pairs.values()].map(ids => ids.length)) / 2;
  const gapIds = new Set(nodes.filter(node => numberAttribute(node.attributes, 'gap') !== undefined).map(node => node.id));
  const external = model.edges.filter(edge => edge.attributes.kind === 'sequence' || !gapIds.has(edge.from) || !gapIds.has(edge.to));
  const externalRows = new Map(external.map((edge, index) => [edge.id, 65 + labelHeight / 2 + index * (labelHeight + 30)]));
  const top = 65 + sideRoom + external.length * (labelHeight + 30);
  heading(context, 'Declared defence layers; holes appear only where a gap position is supplied', 35, 25, width - 70);
  let height = top + 320;
  nodes.forEach((node, index) => {
    const order = numberAttribute(node.attributes, 'order');
    if (order === undefined) throw new Error('Swiss Cheese layers require explicit order');
    const x = 110 + index * 320; const y = top; const w = 100; const h = 260;
    const gap = numberAttribute(node.attributes, 'gap');
    const group = element(context.nodes, 'g', { 'data-node-id': node.id, 'data-node-type': 'layer', 'data-order': order, role: 'group', 'aria-label': nodeDescription(node) });
    element(group, 'title', {}, nodeDescription(node));
    let path = `M ${x} ${y} H ${x + w} V ${y + h} H ${x} Z`;
    if (gap !== undefined) {
      const cy = y + 24 + gap * (h - 48); const cx = x + w / 2; const radius = 22;
      path += ` M ${cx + radius} ${cy} A ${radius} ${radius} 0 1 0 ${cx - radius} ${cy} A ${radius} ${radius} 0 1 0 ${cx + radius} ${cy} Z`;
      points.set(node.id, { x: cx, y: cy }); explicitGaps.add(node.id);
      group.setAttribute('data-gap-position', String(gap));
    } else {
      // An edge can reference an unlocated layer; this boundary point is not a hole.
      points.set(node.id, { x: x + w / 2, y: y + h / 2 });
    }
    const plate = element(group, 'path', { d: path, 'fill-rule': 'evenodd', fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.8, 'data-symbol': 'defence-layer' });
    if (gap === undefined) {
      plate.setAttribute('stroke-dasharray', '6 5');
      textBlock(group, '?', x + w / 2, y + h / 2 + 6, 25, context.palette, { anchor: 'middle', bold: true });
    }
    let labelY = y + h + sideRoom + 35;
    const lines = [`Order ${order}`, ...nodeLines(node), gap === undefined ? 'Gap position: not supplied' : `Gap position: ${gap}`];
    for (const line of lines) labelY += textBlock(group, line, x + w / 2, labelY, 250, context.palette, { anchor: 'middle' }) + 6;
    height = Math.max(height, labelY + 20);
  });
  for (const edge of model.edges) {
    const sourcePoint = points.get(edge.from); const targetPoint = points.get(edge.to);
    if (!sourcePoint || !targetPoint) throw new Error('Swiss Cheese renderer received an unresolved layer');
    const known = explicitGaps.has(edge.from) && explicitGaps.has(edge.to);
    if (edge.attributes.kind === 'sequence' || !known) {
      const sequence = edge.attributes.kind === 'sequence';
      const y = externalRows.get(edge.id);
      if (y === undefined) throw new Error('Missing outside-plate relationship lane');
      const source = { x: sourcePoint.x, y: top };
      const target = { x: targetPoint.x, y: top };
      const group = drawEdge(context, edge, source, target, {
        path: `M ${source.x} ${source.y} V ${y} H ${target.x} V ${target.y}`,
        label: `[${edge.id}] ${edgeLabel(edge)} | ${sequence ? 'declared layer order' : 'gap alignment unknown'}`,
        labelPoint: { x: (source.x + target.x) / 2, y }, labelWidth: 180, dashed: !sequence,
      });
      group.setAttribute('data-relationship-kind', String(edge.attributes.kind ?? 'unspecified'));
      group.setAttribute('data-gap-alignment', sequence ? 'not-applicable' : 'unknown');
      continue;
    }
    const source = sourcePoint ? { ...sourcePoint, x: sourcePoint.x + (explicitGaps.has(edge.from) ? 0 : 50) } : undefined;
    const target = targetPoint ? { ...targetPoint, x: targetPoint.x - (explicitGaps.has(edge.to) ? 0 : 50) } : undefined;
    if (!source || !target) throw new Error('Swiss Cheese renderer received an unresolved layer');
    const siblings = pairs.get(JSON.stringify([edge.from, edge.to])) ?? [edge.id];
    const lane = (siblings.indexOf(edge.id) - (siblings.length - 1) / 2) * (labelHeight + 20);
    const mid = { x: (source.x + target.x) / 2, y: (source.y + target.y) / 2 + lane };
    const label = `[${edge.id}] ${edgeLabel(edge)}${known ? '' : ' | gap alignment unknown'}`;
    const group = drawEdge(context, edge, source, target, {
      path: `M ${source.x} ${source.y} Q ${mid.x} ${mid.y + lane} ${target.x} ${target.y}`,
      label, labelPoint: mid, labelWidth: 180, dashed: !known,
    });
    group.setAttribute('data-gap-alignment', known ? 'supplied-positions' : 'unknown');
    group.setAttribute('data-relationship-kind', String(edge.attributes.kind ?? 'unspecified'));
  }
  return { width, height };
}

export function renderSwisscheese(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
