/** Bow-Tie layout: ordered controls flank the top event; hazard is separate context. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme,
  drawEdge, edgeLabel, heading, nodeBox, nodeSize, renderWithLayout, wrapText,
} from '../svg.js';

const NODE_WIDTH = 220;
const COLUMN_GAP = 200;
const PITCH = NODE_WIDTH + COLUMN_GAP;

function depths(model: DiagramModel, type: string): Map<string, number> {
  const nodes = model.nodes.filter(node => node.type === type);
  const depth = new Map(nodes.map(node => [node.id, 0]));
  for (let pass = 0; pass <= nodes.length; pass += 1) {
    let changed = false;
    for (const edge of model.edges) {
      const from = depth.get(edge.from); const to = depth.get(edge.to);
      if (from !== undefined && to !== undefined && to <= from) {
        depth.set(edge.to, from + 1); changed = true;
      }
    }
    if (!changed) return depth;
  }
  throw new Error('Bow-Tie controls must not contain a cycle');
}

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const preventive = depths(model, 'preventive');
  const mitigative = depths(model, 'mitigative');
  const preventiveCount = preventive.size ? Math.max(...preventive.values()) + 1 : 0;
  const mitigativeCount = mitigative.size ? Math.max(...mitigative.values()) + 1 : 0;
  const topColumn = preventiveCount + 1;
  const finalColumn = topColumn + mitigativeCount + 1;
  const columnCount = finalColumn + 1;
  const width = Math.max(1000, 80 + columnCount * NODE_WIDTH + (columnCount - 1) * COLUMN_GAP);
  const boxes = new Map<string, Box>();
  const ranks = new Map<string, number>();
  for (const node of model.nodes) {
    if (node.type === 'threat') ranks.set(node.id, 0);
    else if (node.type === 'preventive') ranks.set(node.id, 1 + (preventive.get(node.id) ?? 0));
    else if (node.type === 'top') ranks.set(node.id, topColumn);
    else if (node.type === 'mitigative') ranks.set(node.id, topColumn + 1 + (mitigative.get(node.id) ?? 0));
    else if (node.type === 'consequence') ranks.set(node.id, finalColumn);
    else if (node.type !== 'hazard') throw new Error('Bow-Tie renderer received an unsupported node type');
  }
  let contextHeight = 0;
  for (const hazard of model.nodes.filter(node => node.type === 'hazard')) {
    const size = nodeSize(hazard, 480);
    const box = { x: 40 + topColumn * PITCH + (NODE_WIDTH - size.width) / 2, y: contextHeight + 12, ...size };
    boxes.set(hazard.id, box);
    nodeBox(context, hazard, box, { shape: 'rect' });
    contextHeight += size.height + 40;
  }
  const labels = new Map(model.edges.map(edge => [edge.id, `[${edge.id}] ${edgeLabel(edge)}`]));
  const maxLabelHeight = Math.max(0, ...model.edges.map(edge => wrapText(labels.get(edge.id) ?? '', 158).length * LINE_HEIGHT + 10));
  const parallel = new Map<string, string[]>();
  for (const edge of model.edges) {
    const key = JSON.stringify([edge.from, edge.to]);
    parallel.set(key, [...(parallel.get(key) ?? []), edge.id]);
  }
  const maxParallel = Math.max(1, ...[...parallel.values()].map(group => group.length));
  const parallelPadding = (maxParallel - 1) * (maxLabelHeight + 24) / 2;
  const rowGap = Math.max(80, maxLabelHeight + 30);
  const columns = Array.from({ length: columnCount }, (_, column) => model.nodes.filter(node => ranks.get(node.id) === column));
  const heights = columns.map(nodes => nodes.reduce((sum, node) => sum + nodeSize(node, NODE_WIDTH).height + rowGap, 0));
  const bodyHeight = Math.max(320, ...heights) + 2 * parallelPadding;
  for (let column = 0; column < columns.length; column += 1) {
    const x = 40 + column * PITCH;
    const title = column === 0 ? 'Threats' : column < topColumn ? `Prevention ${column}` : column === topColumn ? 'Top event' : column === finalColumn ? 'Consequences' : `Mitigation ${column - topColumn}`;
    heading(context, title, x, contextHeight + 25, NODE_WIDTH);
    let y = contextHeight + 65 + (bodyHeight - (heights[column] ?? 0)) / 2;
    for (const node of columns[column] ?? []) {
      const size = nodeSize(node, NODE_WIDTH);
      const box = { x, y, ...size };
      boxes.set(node.id, box);
      nodeBox(context, node, box, { shape: node.type === 'top' ? 'rect' : 'rounded' });
      y += size.height + rowGap;
    }
  }
  let height = contextHeight + bodyHeight + 70;
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('Bow-Tie renderer received an unresolved edge');
    const fromRank = ranks.get(edge.from); const toRank = ranks.get(edge.to);
    const siblings = parallel.get(JSON.stringify([edge.from, edge.to])) ?? [edge.id];
    const laneOffset = (siblings.indexOf(edge.id) - (siblings.length - 1) / 2) * (maxLabelHeight + 24);
    const label = labels.get(edge.id) ?? '';
    const start = { x: from.x + from.width, y: from.y + from.height / 2 };
    const end = { x: to.x, y: to.y + to.height / 2 };
    if (fromRank === undefined) {
      start.x = from.x + from.width / 2; start.y = from.y + from.height;
      end.x = to.x + to.width / 2; end.y = to.y;
      drawEdge(context, edge, start, end, {
        path: `M ${start.x} ${start.y} C ${start.x + laneOffset / 0.75} ${start.y}, ${end.x + laneOffset / 0.75} ${end.y}, ${end.x} ${end.y}`,
        label, labelPoint: { x: start.x + 155 + laneOffset, y: (start.y + end.y) / 2 }, labelWidth: 170,
      });
    } else if (toRank !== undefined && toRank > fromRank + 1) {
      // A route that skips controls is drawn below the control grid. It must not
      // appear to pass through an unrelated barrier merely because of layout.
      const labelHeight = wrapText(label, 158).length * LINE_HEIGHT + 10;
      const laneY = height + labelHeight / 2 + 25;
      const bend1 = start.x + 28; const bend2 = end.x - 28;
      drawEdge(context, edge, start, end, {
        path: `M ${start.x} ${start.y} H ${bend1} V ${laneY} H ${bend2} V ${end.y} H ${end.x}`,
        label, labelPoint: { x: (bend1 + bend2) / 2, y: laneY }, labelWidth: 170,
      });
      height = laneY + labelHeight / 2 + 25;
    } else {
      const middleX = (start.x + end.x) / 2;
      drawEdge(context, edge, start, end, {
        path: `M ${start.x} ${start.y} C ${middleX} ${start.y + laneOffset / 0.75}, ${middleX} ${end.y + laneOffset / 0.75}, ${end.x} ${end.y}`,
        label, labelPoint: { x: middleX, y: (start.y + end.y) / 2 + laneOffset }, labelWidth: 170,
      });
    }
  }
  return { width, height };
}

export function renderBowtie(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
