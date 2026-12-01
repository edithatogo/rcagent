/** Independent SVG renderer. No Mermaid private renderer/layout imports. */
import type { DiagramAnalysis, DiagramEdge, DiagramModel, DiagramNode } from '../model.js';
import { stringAttribute } from '../model.js';
import {
  center, drawEdge, element, nodeDescription, renderWithLayout, textBlock,
  wrapText, LINE_HEIGHT, type Box, type Dimensions, type Point, type SvgContext, type Theme,
} from '../svg.js';
import { routeFlow, type RoutedSegment } from './routing.js';

interface Metric extends Dimensions { shapeWidth: number; shapeHeight: number }
interface Lane { node: DiagramNode | undefined; members: DiagramNode[]; cross: number; header: number }
interface Participant { node: DiagramNode | undefined; lanes: Lane[]; ranks: Map<string, number>; header: number }
const GAP = 90;
const PAD = 24;

function keyword(node: DiagramNode): string { return stringAttribute(node.attributes, 'keyword') ?? node.type; }
function qualifier(node: DiagramNode): string { return stringAttribute(node.attributes, 'qualifier') ?? 'none'; }
function caption(node: DiagramNode): string {
  return node.type === 'activity'
    ? `${qualifier(node) === 'none' ? '' : `${qualifier(node)} `}task`
    : node.type === 'gateway' ? `${keyword(node)} gateway`
      : `${keyword(node)}${qualifier(node) === 'none' ? '' : ` ${qualifier(node)}`} event`;
}
function ancestor(node: DiagramNode, type: string, nodes: ReadonlyMap<string, DiagramNode>): DiagramNode | undefined {
  let current: DiagramNode | undefined = node;
  const seen = new Set<string>();
  while (current && !seen.has(current.id)) {
    if (current.type === type) return current;
    seen.add(current.id);
    const parent = stringAttribute(current.attributes, 'parent');
    current = parent ? nodes.get(parent) : undefined;
  }
  return undefined;
}

function labelHeight(node: DiagramNode, width: number): number {
  return (wrapText(caption(node), width).length + wrapText(node.label, width).length) * LINE_HEIGHT + 14;
}

function metrics(node: DiagramNode, attached: DiagramNode[]): Metric {
  if (node.type === 'activity') {
    const width = Math.max(204, attached.length * 220);
    const shapeHeight = Math.max(86, labelHeight(node, width - 24) + 28);
    return {
      width, shapeWidth: width, shapeHeight,
      height: shapeHeight + (attached.length ? 28 + Math.max(...attached.map(item => labelHeight(item, 200))) : 0),
    };
  }
  const diameter = node.type === 'gateway' ? 64 : 48;
  return { width: 200, height: diameter + labelHeight(node, 200), shapeWidth: diameter, shapeHeight: diameter };
}

/** Longest DAG rank; cyclic processes retain declaration order without removing loops. */
function rankNodes(members: DiagramNode[], model: DiagramModel, nodes: ReadonlyMap<string, DiagramNode>): Map<string, number> {
  const ids = new Set(members.map(node => node.id));
  const indegree = new Map(members.map(node => [node.id, 0]));
  const children = new Map(members.map(node => [node.id, new Set<string>()]));
  const ranks = new Map(members.map(node => [node.id, 0]));
  for (const edge of model.edges.filter(edge => edge.attributes.kind === 'sequence')) {
    const source = nodes.get(edge.from);
    const from = source && keyword(source) === 'boundary' ? stringAttribute(source.attributes, 'parent') : edge.from;
    if (!from || !ids.has(from) || !ids.has(edge.to)) continue;
    const following = children.get(from);
    if (following && !following.has(edge.to)) {
      following.add(edge.to); indegree.set(edge.to, (indegree.get(edge.to) ?? 0) + 1);
    }
  }
  const queue = members.filter(node => indegree.get(node.id) === 0).map(node => node.id);
  for (let index = 0; index < queue.length; index += 1) {
    const id = queue[index];
    if (!id) continue;
    for (const child of children.get(id) ?? []) {
      ranks.set(child, Math.max(ranks.get(child) ?? 0, (ranks.get(id) ?? 0) + 1));
      const remaining = (indegree.get(child) ?? 0) - 1; indegree.set(child, remaining);
      if (remaining === 0) queue.push(child);
    }
  }
  return queue.length === members.length ? ranks : new Map(members.map((node, index) => [node.id, index]));
}

function groupNode(context: SvgContext, node: DiagramNode, parent: Element = context.nodes): SVGGElement {
  const group = element(parent, 'g', {
    'data-node-id': node.id, 'data-node-type': node.type, 'data-bpmn-keyword': keyword(node),
    role: 'group', 'aria-label': nodeDescription(node),
  });
  element(group, 'title', {}, nodeDescription(node));
  return group;
}

function envelope(parent: Element, point: Point, context: SvgContext, filled: boolean): void {
  element(parent, 'rect', { x: point.x - 12, y: point.y - 8, width: 24, height: 16, fill: filled ? context.palette.line : context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.5 });
  element(parent, 'path', { d: `M ${point.x - 12} ${point.y - 8} L ${point.x} ${point.y + 1} L ${point.x + 12} ${point.y - 8}`, fill: 'none', stroke: filled ? context.palette.surface : context.palette.line, 'stroke-width': 1.5 });
}

function drawEvent(context: SvgContext, node: DiagramNode, box: Box, labelWidth = 200): void {
  const group = groupNode(context, node); const p = center(box);
  const position = keyword(node); const trigger = qualifier(node);
  const radius = box.width / 2;
  element(group, 'circle', { cx: p.x, cy: p.y, r: radius, fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': position === 'end' ? 4 : 1.6, 'data-bpmn-event-ring': 'outer' });
  if (['intermediate', 'throw', 'boundary'].includes(position)) {
    element(group, 'circle', { cx: p.x, cy: p.y, r: radius - 4, fill: 'none', stroke: context.palette.line, 'stroke-width': 1.2, 'data-bpmn-event-ring': 'inner' });
  }
  const filled = position === 'end' || position === 'throw';
  if (trigger === 'message') envelope(group, p, context, filled);
  if (trigger === 'timer') {
    element(group, 'circle', { cx: p.x, cy: p.y, r: 11, fill: 'none', stroke: context.palette.line, 'stroke-width': 1.2 });
    element(group, 'path', { d: `M ${p.x} ${p.y - 8} L ${p.x} ${p.y} L ${p.x + 6} ${p.y + 4}`, fill: 'none', stroke: context.palette.line, 'stroke-width': 1.5 });
    for (let tick = 0; tick < 12; tick += 1) {
      const angle = tick * Math.PI / 6;
      element(group, 'line', { x1: p.x + 9 * Math.sin(angle), y1: p.y + 9 * Math.cos(angle), x2: p.x + 11 * Math.sin(angle), y2: p.y + 11 * Math.cos(angle), stroke: context.palette.line, 'stroke-width': 1 });
    }
  }
  if (trigger === 'signal') element(group, 'polygon', { points: `${p.x},${p.y - 12} ${p.x + 12},${p.y + 9} ${p.x - 12},${p.y + 9}`, fill: filled ? context.palette.line : 'none', stroke: context.palette.line, 'stroke-width': 1.5 });
  let y = box.y + box.height + 19;
  y += textBlock(group, caption(node), p.x, y, labelWidth, context.palette, { anchor: 'middle', muted: true });
  textBlock(group, node.label, p.x, y, labelWidth, context.palette, { anchor: 'middle' });
}

function drawGateway(context: SvgContext, node: DiagramNode, box: Box): void {
  const group = groupNode(context, node); const p = center(box); const type = keyword(node);
  const line = { stroke: context.palette.line, 'stroke-width': 2.5, fill: 'none' };
  element(group, 'polygon', { points: `${p.x},${box.y} ${box.x + box.width},${p.y} ${p.x},${box.y + box.height} ${box.x},${p.y}`, fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.6 });
  if (type === 'xor' || type === 'and' || type === 'complex') {
    if (type !== 'and') element(group, 'path', { d: `M ${p.x - 10} ${p.y - 10} L ${p.x + 10} ${p.y + 10} M ${p.x - 10} ${p.y + 10} L ${p.x + 10} ${p.y - 10}`, ...line });
    if (type !== 'xor') element(group, 'path', { d: `M ${p.x - 14} ${p.y} L ${p.x + 14} ${p.y} M ${p.x} ${p.y - 14} L ${p.x} ${p.y + 14}`, ...line });
  } else if (type === 'or') element(group, 'circle', { cx: p.x, cy: p.y, r: 13, ...line });
  else {
    element(group, 'circle', { cx: p.x, cy: p.y, r: 18, ...line, 'stroke-width': 1.2 });
    element(group, 'circle', { cx: p.x, cy: p.y, r: 15, ...line, 'stroke-width': 1.2 });
    const points = Array.from({ length: 5 }, (_, i) => `${p.x + 10 * Math.sin(i * Math.PI * 2 / 5)},${p.y - 10 * Math.cos(i * Math.PI * 2 / 5)}`).join(' ');
    element(group, 'polygon', { points, ...line, 'stroke-width': 1.5 });
  }
  let y = box.y + box.height + 19;
  y += textBlock(group, caption(node), p.x, y, 200, context.palette, { anchor: 'middle', muted: true });
  textBlock(group, node.label, p.x, y, 200, context.palette, { anchor: 'middle' });
}

function drawTask(context: SvgContext, node: DiagramNode, box: Box): void {
  const group = groupNode(context, node);
  group.setAttribute('data-bpmn-task-type', qualifier(node));
  element(group, 'rect', { ...box, rx: 10, fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.6 });
  let y = box.y + 23;
  y += textBlock(group, caption(node), box.x + box.width / 2, y, box.width - 24, context.palette, { anchor: 'middle', muted: true });
  textBlock(group, node.label, box.x + box.width / 2, y + 5, box.width - 24, context.palette, { anchor: 'middle', bold: true });
}

function container(context: SvgContext, parent: Element, node: DiagramNode, box: Box): void {
  const group = groupNode(context, node, parent);
  element(group, 'rect', { ...box, fill: 'none', stroke: context.palette.line, 'stroke-width': node.type === 'pool' ? 2 : 1 });
  textBlock(group, `${node.type}: ${node.label}`, box.x + 12, box.y + 22, box.width - 24, context.palette, { bold: true });
}

function flowMarkers(context: SvgContext): { start: string; end: string } {
  const defs = element(context.svg, 'defs');
  const start = `${context.markerId}_message_start`; const end = `${context.markerId}_message_end`;
  const startMarker = element(defs, 'marker', { id: start, viewBox: '-5 -5 10 10', refX: 0, refY: 0, markerWidth: 7, markerHeight: 7, orient: 'auto' });
  element(startMarker, 'circle', { cx: 0, cy: 0, r: 3, fill: context.palette.background, stroke: context.palette.line, 'stroke-width': 1.2 });
  const endMarker = element(defs, 'marker', { id: end, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 8, markerHeight: 8, orient: 'auto' });
  element(endMarker, 'path', { d: 'M 1 1 L 9 5 L 1 9', fill: 'none', stroke: context.palette.line, 'stroke-width': 1.2 });
  return { start, end };
}

function drawFlow(context: SvgContext, edge: DiagramEdge, boxes: ReadonlyMap<string, Box>, nodes: ReadonlyMap<string, DiagramNode>, markers: { start: string; end: string }, obstacles: Box[], bounds: Box, routed: RoutedSegment[]): void {
  const a = boxes.get(edge.from); const b = boxes.get(edge.to);
  const source = nodes.get(edge.from); const target = nodes.get(edge.to);
  if (!a || !b || !source || !target) throw new Error('BPMN renderer received an unresolved endpoint');
  const ac = center(a); const message = edge.attributes.kind === 'message';
  let start: Point; let end: Point; let path: string; let labelPoint: Point;
  if (edge.from === edge.to) {
    start = { x: a.x + a.width, y: ac.y }; end = { x: ac.x, y: a.y };
    const top = a.y - 30; const right = a.x + a.width + 30;
    path = `M ${start.x} ${start.y} L ${right} ${start.y} L ${right} ${top} L ${end.x} ${top} L ${end.x} ${end.y}`;
    labelPoint = { x: right, y: top - 15 };
  } else {
    const parentPool = ancestor(source, 'pool', nodes);
    const routeBounds = !message && parentPool ? boxes.get(parentPool.id) ?? bounds : bounds;
    const points = routeFlow(a, b, obstacles, routeBounds, message ? routed : []);
    start = points[0] ?? ac; end = points[points.length - 1] ?? center(b);
    path = points.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x} ${point.y}`).join(' ');
    let longest = -1; labelPoint = { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 };
    for (let index = 1; index < points.length; index += 1) {
      const first = points[index - 1]; const second = points[index];
      if (!first || !second) continue;
      routed.push({ start: first, end: second });
      const length = Math.hypot(second.x - first.x, second.y - first.y);
      if (length > longest) { longest = length; labelPoint = { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 }; }
    }
  }
  const labelWidth = Math.max(48, Math.min(180, Array.from(edge.label).length * 9 + 18));
  const group = drawEdge(context, edge, start, end, { path, label: edge.label, labelPoint, labelWidth, dashed: message, arrow: !message });
  group.setAttribute('data-bpmn-flow', message ? 'message' : 'sequence');
  if (message) {
    const line = group.querySelector('path');
    line?.setAttribute('marker-start', `url(#${markers.start})`);
    line?.setAttribute('marker-end', `url(#${markers.end})`);
  }
}

/** Conservative text bounds using the same monospace metrics as the shared wrapper. */
function textObstacles(root: Element): Box[] {
  return Array.from(root.querySelectorAll('text[data-layout-width]')).map(text => {
    const maximum = Math.max(0, ...Array.from(text.querySelectorAll('tspan')).map(span =>
      Array.from(span.textContent ?? '').reduce((sum, character) => sum + (/\p{Mark}/u.test(character) ? 0 : (character.codePointAt(0) ?? 0) >= 0x1100 ? 2 : 1), 0)));
    const width = Math.min(Number(text.getAttribute('data-layout-width')), maximum * 8.6) + 4;
    const x = Number(text.getAttribute('x')) - (text.getAttribute('text-anchor') === 'middle' ? width / 2 : 2);
    return { x, y: Number(text.getAttribute('data-layout-top')) - 2, width, height: Number(text.getAttribute('data-layout-height')) + 4 };
  });
}

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const direction = stringAttribute(model.options, 'direction') ?? 'LR';
  const vertical = ['TB', 'TD', 'BT'].includes(direction); const reverse = ['RL', 'BT'].includes(direction);
  const nodes = new Map(model.nodes.map(node => [node.id, node]));
  const boundaries = new Map<string, DiagramNode[]>();
  for (const node of model.nodes.filter(node => keyword(node) === 'boundary')) {
    const parent = stringAttribute(node.attributes, 'parent') ?? '';
    const attached = boundaries.get(parent) ?? []; attached.push(node); boundaries.set(parent, attached);
  }
  const ordinary = model.nodes.filter(node => !['pool', 'lane'].includes(node.type) && keyword(node) !== 'boundary');
  const sizes = new Map(ordinary.map(node => [node.id, metrics(node, boundaries.get(node.id) ?? [])]));
  const pools: (DiagramNode | undefined)[] = model.nodes.filter(node => node.type === 'pool');
  if (!pools.length) pools.push(undefined);
  const participants: Participant[] = pools.map(pool => {
    const members = ordinary.filter(node => ancestor(node, 'pool', nodes)?.id === pool?.id);
    const laneNodes: (DiagramNode | undefined)[] = model.nodes.filter(node => node.type === 'lane' && ancestor(node, 'pool', nodes)?.id === pool?.id);
    if (members.some(node => !ancestor(node, 'lane', nodes)) || laneNodes.length === 0) laneNodes.push(undefined);
    return {
      node: pool, header: 0, ranks: rankNodes(members, model, nodes),
      lanes: laneNodes.map(lane => ({ node: lane, members: members.filter(node => ancestor(node, 'lane', nodes)?.id === lane?.id), cross: 0, header: 0 })),
    };
  });
  const rankSizes: number[] = [];
  for (const participant of participants) for (const lane of participant.lanes) for (const node of lane.members) {
    const size = sizes.get(node.id); if (!size) continue;
    const rank = participant.ranks.get(node.id) ?? 0;
    rankSizes[rank] = Math.max(rankSizes[rank] ?? 0, vertical ? size.height : size.width);
  }
  if (!rankSizes.length) rankSizes.push(240);
  const rankStarts: number[] = []; let length = 0;
  for (const size of rankSizes) { rankStarts.push(length); length += (size || 200) + GAP; }
  length -= GAP;
  for (const participant of participants) {
    for (const lane of participant.lanes) {
      const byRank = new Map<number, number>();
      for (const node of lane.members) {
        const size = sizes.get(node.id); if (!size) continue;
        const rank = participant.ranks.get(node.id) ?? 0;
        byRank.set(rank, (byRank.get(rank) ?? 0) + (vertical ? size.width : size.height) + 40);
      }
      lane.cross = Math.max(vertical ? 260 : 160, ...byRank.values()) + 2 * PAD;
      const labelWidth = (vertical ? lane.cross : length + 2 * PAD) - 24;
      lane.header = lane.node ? wrapText(`lane: ${lane.node.label}`, labelWidth).length * LINE_HEIGHT + 20 : 0;
    }
    const width = vertical ? participant.lanes.reduce((sum, lane) => sum + lane.cross, 0) + 2 * PAD : length + 4 * PAD;
    participant.header = participant.node ? wrapText(`pool: ${participant.node.label}`, width - 24).length * LINE_HEIGHT + 20 : 0;
  }
  const frames = element(context.root, 'g', { 'data-layer': 'bpmn-containers' }); context.root.insertBefore(frames, context.edges);
  const boxes = new Map<string, Box>(); let position = 40; let maxWidth = 0; let maxHeight = 0;
  for (const participant of participants) {
    const laneHeader = Math.max(0, ...participant.lanes.map(lane => lane.header));
    const cross = participant.lanes.reduce((sum, lane) => sum + lane.cross + (vertical ? 0 : lane.header), 0);
    const poolBox: Box = vertical
      ? { x: position, y: 40, width: cross + 2 * PAD, height: participant.header + laneHeader + length + 4 * PAD }
      : { x: 40, y: position, width: length + 4 * PAD, height: participant.header + cross + 2 * PAD };
    if (participant.node) { boxes.set(participant.node.id, poolBox); container(context, frames, participant.node, poolBox); }
    let laneOffset = 0;
    for (const lane of participant.lanes) {
      const laneBox: Box = vertical
        ? { x: poolBox.x + PAD + laneOffset, y: poolBox.y + participant.header + PAD, width: lane.cross, height: laneHeader + length + 2 * PAD }
        : { x: poolBox.x + PAD, y: poolBox.y + participant.header + PAD + laneOffset, width: length + 2 * PAD, height: lane.header + lane.cross };
      if (lane.node) { boxes.set(lane.node.id, laneBox); container(context, frames, lane.node, laneBox); }
      const buckets = new Map<number, DiagramNode[]>();
      for (const node of lane.members) {
        const rank = participant.ranks.get(node.id) ?? 0;
        const bucket = buckets.get(rank) ?? []; bucket.push(node); buckets.set(rank, bucket);
      }
      for (const [rank, bucket] of buckets) {
        const sum = bucket.reduce((total, node) => { const size = sizes.get(node.id); return total + (size ? (vertical ? size.width : size.height) : 0) + 40; }, 0) - 40;
        let within = (lane.cross - sum) / 2;
        for (const node of bucket) {
          const size = sizes.get(node.id); if (!size) continue;
          const alongSize = vertical ? size.height : size.width;
          const rankStart = (rankStarts[rank] ?? 0) + ((rankSizes[rank] ?? alongSize) - alongSize) / 2;
          const along = reverse ? length - rankStart - alongSize : rankStart;
          const x = vertical ? laneBox.x + within : laneBox.x + PAD + along;
          const y = vertical ? laneBox.y + laneHeader + PAD + along : laneBox.y + lane.header + within;
          const box = { x: x + (size.width - size.shapeWidth) / 2, y, width: size.shapeWidth, height: size.shapeHeight };
          boxes.set(node.id, box);
          if (node.type === 'activity') drawTask(context, node, box);
          else if (node.type === 'event') drawEvent(context, node, box);
          else drawGateway(context, node, box);
          const attached = boundaries.get(node.id) ?? [];
          for (const [index, boundaryNode] of attached.entries()) {
            const eventBox = { x: box.x + box.width * (index + 0.5) / attached.length - 18, y: box.y + box.height - 18, width: 36, height: 36 };
            boxes.set(boundaryNode.id, eventBox); drawEvent(context, boundaryNode, eventBox);
          }
          within += (vertical ? size.width : size.height) + 40;
        }
      }
      laneOffset += lane.cross + (vertical ? 0 : lane.header);
    }
    maxWidth = Math.max(maxWidth, poolBox.x + poolBox.width + 40); maxHeight = Math.max(maxHeight, poolBox.y + poolBox.height + 40);
    position += (vertical ? poolBox.width : poolBox.height) + GAP;
  }
  const markers = flowMarkers(context);
  const obstacles = [...boxes].filter(([id]) => !['pool', 'lane'].includes(nodes.get(id)?.type ?? '')).map(([, box]) => box);
  obstacles.push(...textObstacles(context.root));
  const bounds = { x: 0, y: 0, width: maxWidth, height: maxHeight };
  const routed: RoutedSegment[] = [];
  const orderedFlows = [...model.edges.filter(edge => edge.attributes.kind === 'sequence'), ...model.edges.filter(edge => edge.attributes.kind === 'message')];
  for (const edge of orderedFlows) drawFlow(context, edge, boxes, nodes, markers, obstacles, bounds, routed);
  return { width: maxWidth, height: maxHeight };
}

export function renderBpmn(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
