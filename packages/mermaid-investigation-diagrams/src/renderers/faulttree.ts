/** Fault-tree layout with event symbols, explicit Boolean gates and unoriented logic edges. */
import type { DiagramAnalysis, DiagramModel, DiagramNode } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme,
  drawEdge, edgeLabel, element, nodeBox, nodeDescription, nodeLines, nodeSize,
  renderWithLayout, textBlock, wrapText,
} from '../svg.js';

function size(node: DiagramNode): Dimensions {
  const width = 230;
  if (node.type === 'and' || node.type === 'or') {
    const lines = nodeLines(node).reduce((sum, line) => sum + wrapText(line, width - 64).length, 0);
    return { width, height: lines * LINE_HEIGHT + 80 };
  }
  if (node.type === 'basic' || node.type === 'undeveloped') {
    const lines = nodeLines(node).reduce((sum, line) => sum + wrapText(line, width / 2).length, 0);
    return { width, height: (lines * LINE_HEIGHT + 20) * 2 };
  }
  return nodeSize(node, width);
}

function event(context: SvgContext, node: DiagramNode, box: Box): void {
  if (!['and', 'or', 'basic', 'undeveloped'].includes(node.type)) {
    nodeBox(context, node, box, { shape: 'rect' }); return;
  }
  const { x, y, width: w, height: h } = box;
  const group = element(context.nodes, 'g', { 'data-node-id': node.id, 'data-node-type': node.type, role: 'group', 'aria-label': nodeDescription(node) });
  element(group, 'title', {}, nodeDescription(node));
  const style = { fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.8 };
  let labelWidth = w - 64;
  let textY = y + 57;
  if (node.type === 'and') {
    element(group, 'path', { d: `M ${x} ${y + h} V ${y + 40} A ${w / 2} 40 0 0 1 ${x + w} ${y + 40} V ${y + h} Z`, ...style, 'data-gate': 'AND' });
  } else if (node.type === 'or') {
    element(group, 'path', { d: `M ${x} ${y + h} Q ${x + 28} ${y + h / 2} ${x} ${y + 38} Q ${x + w / 2} ${y - 38} ${x + w} ${y + 38} Q ${x + w - 28} ${y + h / 2} ${x + w} ${y + h} Q ${x + w / 2} ${y + h - 30} ${x} ${y + h} Z`, ...style, 'data-gate': 'OR' });
  } else {
    labelWidth = w / 2;
    const textHeight = nodeLines(node).reduce((sum, line) => sum + wrapText(line, labelWidth).length * LINE_HEIGHT, 0);
    textY = y + (h - textHeight) / 2 + 14;
    if (node.type === 'basic') element(group, 'ellipse', { cx: x + w / 2, cy: y + h / 2, rx: w / 2, ry: h / 2, ...style });
    else element(group, 'polygon', { points: `${x + w / 2},${y} ${x + w},${y + h / 2} ${x + w / 2},${y + h} ${x},${y + h / 2}`, ...style });
  }
  for (const [index, line] of nodeLines(node).entries()) {
    textY += textBlock(group, line, x + w / 2, textY, labelWidth, context.palette, { anchor: 'middle', bold: index === 1 });
  }
}

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const ranks = new Map(model.nodes.map(node => [node.id, 0]));
  for (let pass = 0; pass <= model.nodes.length; pass += 1) {
    let changed = false;
    for (const edge of model.edges) {
      const from = ranks.get(edge.from); const to = ranks.get(edge.to);
      if (from === undefined || to === undefined) throw new Error('Fault-tree renderer received an unresolved edge');
      if (to <= from) { ranks.set(edge.to, from + 1); changed = true; }
    }
    if (!changed) break;
    if (pass === model.nodes.length) throw new Error('Fault-tree layout requires an acyclic graph');
  }
  const levels = Array.from({ length: Math.max(0, ...ranks.values()) + 1 }, (_, rank) => model.nodes.filter(node => ranks.get(node.id) === rank));
  const incoming = new Map(model.nodes.map(node => [node.id, [] as string[]]));
  for (const edge of model.edges) incoming.get(edge.to)?.push(edge.id);
  // A shared event has one node but several labelled incoming references.
  // Give each reference a separate slot in its destination's column.
  const labelPitch = 200;
  const column = Math.max(330, ...[...incoming.values()].map(ids => ids.length * labelPitch + 100));
  const width = Math.max(720, Math.max(1, ...levels.map(nodes => nodes.length)) * column + 60);
  const gap = Math.max(100, ...model.edges.map(edge => wrapText(edgeLabel(edge), 170).length * LINE_HEIGHT + 45));
  const boxes = new Map<string, Box>();
  let y = 35;
  for (const nodes of levels) {
    const rowHeight = Math.max(0, ...nodes.map(node => size(node).height));
    const left = (width - nodes.length * column + column - 230) / 2;
    nodes.forEach((node, index) => {
      const box = { x: left + index * column, y, ...size(node) };
      boxes.set(node.id, box); event(context, node, box);
    });
    y += rowHeight + gap;
  }
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('Fault-tree renderer received an unresolved edge');
    const start = { x: from.x + from.width / 2, y: from.y + from.height };
    const end = { x: to.x + to.width / 2, y: to.y };
    const references = incoming.get(edge.to) ?? [];
    const labelX = end.x + (references.indexOf(edge.id) - (references.length - 1) / 2) * labelPitch;
    const labelY = end.y - gap / 2;
    drawEdge(context, edge, start, end, {
      arrow: false,
      path: `M ${start.x} ${start.y} V ${labelY} H ${labelX} V ${end.y - 16} H ${end.x} V ${end.y}`,
      labelPoint: { x: labelX, y: labelY }, labelWidth: 180,
    });
  }
  return { width, height: y - gap + 35 };
}

export function renderFaulttree(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
