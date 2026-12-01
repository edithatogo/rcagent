/** Ordered event-tree occurrences: a stage is repeated for each distinct scenario history. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { numberAttribute } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme,
  drawEdge, edgeLabel, heading, nodeBox, nodeSize, renderWithLayout, wrapText,
} from '../svg.js';

function displayProbability(value: number): string { return Number(value.toPrecision(7)).toString(); }

function layout(context: SvgContext, model: DiagramModel, analysis: DiagramAnalysis): Dimensions {
  const labels = model.options.stages;
  const stages = Array.isArray(labels) ? labels.filter((value): value is string => typeof value === 'string') : [];
  const initiating = model.nodes.filter(node => node.type === 'initiating');
  if (initiating.length !== 1) throw new Error('Event-tree rendering requires one initiating occurrence');
  const byId = new Map(model.nodes.map(node => [node.id, node]));
  const outgoing = new Map(model.nodes.map(node => [node.id, model.edges.filter(edge => edge.from === node.id)]));
  const extra = (id: string): string[] => {
    const node = byId.get(id);
    if (node?.type !== 'outcome') return [];
    const probability = analysis.pathProbabilities?.[id];
    return [`Conditional path probability: ${probability === null || probability === undefined ? 'unknown' : displayProbability(probability)}`];
  };
  const columnCount = stages.length + 2;
  const nodeWidth = 240;
  const labelWidth = 180;
  const jointOffset = 95;
  const labelClearance = 20;
  // Reserve the whole label carrier after the branch joint, with clear space
  // on both sides. A label centred in a shorter terminal segment covers its node.
  const columnPitch = nodeWidth + jointOffset + labelWidth + 2 * labelClearance;
  const width = Math.max(1000, columnCount * columnPitch + 80);
  const qualification = 'Path probabilities are conditional on the initiating event. They combine supplied conditional branch probabilities; unknown values remain unknown.';
  const qualificationHeight = heading(context, qualification, 40, 25, width - 80) + 30;
  const sizes = new Map(model.nodes.map(node => [node.id, nodeSize(node, nodeWidth, extra(node.id))]));
  const labelHeight = Math.max(45, ...model.edges.map(edge => wrapText(`${edgeLabel(edge)} | p: ${edge.attributes.probability ?? 'unknown'}`, labelWidth - 12).length * LINE_HEIGHT + 10));
  const headingHeight = qualificationHeight + Math.max(...['Initiating event', ...stages.map((label, index) => `Stage ${index + 1}: ${label}`), 'Outcome paths'].map(label => wrapText(label, 260).length * LINE_HEIGHT)) + 35;
  const pitchY = Math.max(100, ...[...sizes.values()].map(size => size.height)) + labelHeight + 45;
  const positions = new Map<string, number>();
  const active = new Set<string>();
  let leaves = 0;
  function visit(id: string): number {
    if (active.has(id) || positions.has(id)) throw new Error('Event-tree occurrence histories must not cycle or merge');
    active.add(id);
    const edges = outgoing.get(id);
    if (!edges) throw new Error('Event-tree renderer received an unresolved occurrence');
    const children = edges.map(edge => visit(edge.to));
    const y = children.length ? ((children[0] ?? 0) + (children.at(-1) ?? 0)) / 2 : headingHeight + 20 + leaves++ * pitchY;
    active.delete(id); positions.set(id, y); return y;
  }
  visit(initiating[0]?.id ?? '');
  if (positions.size !== model.nodes.length) throw new Error('Event-tree renderer received unreachable occurrences');
  heading(context, 'Initiating event', 40, qualificationHeight + 25, 260);
  stages.forEach((label, index) => heading(context, `Stage ${index + 1}: ${label}`, 40 + (index + 1) * columnPitch, qualificationHeight + 25, 260));
  heading(context, 'Outcome paths', 40 + (columnCount - 1) * columnPitch, qualificationHeight + 25, 260);
  const boxes = new Map<string, Box>();
  let height = 250;
  for (const node of model.nodes) {
    const size = sizes.get(node.id);
    if (!size) throw new Error('Missing event-tree node size');
    const column = node.type === 'initiating' ? 0 : node.type === 'outcome' ? columnCount - 1 : numberAttribute(node.attributes, 'stage');
    if (column === undefined) throw new Error('Event-tree stage is missing');
    const box = { x: 40 + column * columnPitch, y: positions.get(node.id) ?? 0, ...size };
    boxes.set(node.id, box);
    const rendered = nodeBox(context, node, box, { shape: 'rect', extra: extra(node.id) });
    if (node.type === 'outcome') rendered.setAttribute('data-path-probability', String(analysis.pathProbabilities?.[node.id] ?? 'unknown'));
    height = Math.max(height, box.y + box.height + 40);
  }
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('Event-tree renderer received an unresolved edge');
    const start = { x: from.x + from.width, y: from.y + from.height / 2 };
    const end = { x: to.x, y: to.y + to.height / 2 };
    const jointX = start.x + jointOffset;
    const probability = edge.attributes.probability;
    const value = typeof probability === 'number' ? displayProbability(probability) : 'unknown';
    const rendered = drawEdge(context, edge, start, end, {
      path: `M ${start.x} ${start.y} H ${jointX} V ${end.y} H ${end.x}`,
      label: `${edgeLabel(edge)}${edgeLabel(edge) ? ' | ' : ''}p: ${value}`,
      // Use the destination gutter even when an edge explicitly skips stages.
      labelPoint: { x: end.x - labelClearance - labelWidth / 2, y: end.y }, labelWidth,
    });
    rendered.setAttribute('data-conditional-probability', typeof probability === 'number' ? String(probability) : 'unknown');
  }
  return { width, height };
}

export function renderEventtree(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
