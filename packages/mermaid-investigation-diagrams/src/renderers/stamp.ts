/** STAMP control structure with separate controllers, process, constraints and unsafe actions. */
import type { DiagramAnalysis, DiagramModel, DiagramNode, DiagramEdge } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme, boundary, center,
  drawEdge, edgeLabel, heading, nodeBox, nodeSize, renderWithLayout, wrapText,
} from '../svg.js';

/** Display aliases do not change the parsed transport model or exported source metadata. */
function displayNode(node: DiagramNode, cast: boolean): DiagramNode {
  return cast && node.type === 'unsafe_action' ? { ...node, type: 'supplied control contribution' } : node;
}

function displayEdge(edge: DiagramEdge, cast: boolean): DiagramEdge {
  return cast && edge.attributes.kind === 'unsafe_action'
    ? { ...edge, attributes: { ...edge.attributes, kind: 'control contribution' } } : edge;
}

function nodeDetails(node: DiagramNode, cast: boolean): string[] {
  const lines: string[] = [];
  const category = node.attributes.UCAcategory, context = node.attributes.context;
  if (typeof category === 'string') lines.push(`${cast ? 'Supplied legacy category' : 'Supplied UCA category'}: ${category}`);
  if (typeof context === 'string') lines.push(`Context: ${context}`);
  return lines;
}

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const width = 1750;
  const cast = model.options.mode === 'CAST';
  const boxes = new Map<string, Box>();
  const labelHeight = Math.max(60, ...model.edges.map(edge => wrapText(`[${edge.id}] ${edgeLabel(displayEdge(edge, cast))}`, 168).length * LINE_HEIGHT + 15));
  const pairs = new Map<string, string[]>();
  for (const edge of model.edges) {
    const key = JSON.stringify([edge.from, edge.to]);
    pairs.set(key, [...(pairs.get(key) ?? []), edge.id]);
  }
  // An outgoing relationship can share the column of an incoming parallel group.
  const parallel = Math.max(1, ...[...pairs.values()].map(group => group.length));
  const rowGap = Math.max(170, (labelHeight + 20) * (parallel + 1) + 45);
  function column(type: string, x: number, yStart: number, columns: number): number {
    const nodes = model.nodes.filter(node => node.type === type);
    let y = yStart;
    for (let offset = 0; offset < nodes.length; offset += columns) {
      const row = nodes.slice(offset, offset + columns);
      const rowHeight = Math.max(0, ...row.map(node => nodeSize(displayNode(node, cast), 250, nodeDetails(node, cast)).height));
      row.forEach((node, index) => {
        const visible = displayNode(node, cast), extra = nodeDetails(node, cast);
        const box = { x: x + index * 470, y, ...nodeSize(visible, 250, extra) };
        boxes.set(node.id, box);
        const group = nodeBox(context, visible, box, { shape: type === 'process' ? 'rect' : 'rounded', extra });
        group.setAttribute('data-node-type', node.type);
      });
      y += rowHeight + rowGap;
    }
    return y;
  }
  heading(context, 'Constraints', 30, 25, 270);
  heading(context, 'Controllers and controlled processes', 500, 25, 720);
  heading(context, model.options.mode === 'CAST' ? 'Supplied control contributions' : 'Unsafe control actions', 1440, 25, 280);
  const controllerEnd = column('controller', 500, 60, 2);
  const processStart = Math.max(300, controllerEnd);
  let height = column('process', 500, processStart, 2);
  height = Math.max(height, column('constraint', 30, 60, 1), column('unsafe_action', 1440, 60, 1));
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('STAMP renderer received an unresolved node');
    const kind = edge.attributes.kind;
    const start = boundary(from, center(to)); const end = boundary(to, center(from));
    const siblings = pairs.get(JSON.stringify([edge.from, edge.to])) ?? [edge.id];
    const offset = (siblings.indexOf(edge.id) - (siblings.length - 1) / 2) * (labelHeight + 20);
    const control = kind === 'control' || kind === 'feedback';
    const middleY = (start.y + end.y) / 2 + offset;
    const middleX = (start.x + end.x) / 2 + (kind === 'feedback' ? 145 : kind === 'control' ? -145 : 0);
    const path = control
      ? `M ${start.x} ${start.y} C ${middleX} ${middleY}, ${middleX} ${middleY}, ${end.x} ${end.y}`
      : `M ${start.x} ${start.y} Q ${middleX} ${middleY + offset} ${end.x} ${end.y}`;
    const visible = displayEdge(edge, cast);
    const group = drawEdge(context, visible, start, end, {
      path, label: `[${edge.id}] ${edgeLabel(visible)}`, labelPoint: { x: middleX, y: middleY }, labelWidth: 180,
      dashed: kind === 'feedback',
    });
    group.setAttribute('data-control-kind', String(kind));
  }
  heading(context, 'Feedback is dashed; absent, unknown and hypothetical relationships remain explicitly labelled.', 35, height + 5, width - 70);
  return { width, height: height + 60 };
}

export function renderStamp(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
