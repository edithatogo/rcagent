/** STAMP control structure with separate controllers, process, constraints and unsafe actions. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme, boundary, center,
  drawEdge, edgeLabel, heading, nodeBox, nodeSize, renderWithLayout, wrapText,
} from '../svg.js';

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const width = 1750;
  const boxes = new Map<string, Box>();
  const labelHeight = Math.max(60, ...model.edges.map(edge => wrapText(edgeLabel(edge), 170).length * LINE_HEIGHT + 15));
  const pairs = new Map<string, string[]>();
  for (const edge of model.edges) {
    const key = JSON.stringify([edge.from, edge.to]);
    pairs.set(key, [...(pairs.get(key) ?? []), edge.id]);
  }
  const rowGap = Math.max(170, labelHeight * Math.max(1, ...[...pairs.values()].map(group => group.length)) + 45);
  function column(type: string, x: number, yStart: number, columns: number): number {
    const nodes = model.nodes.filter(node => node.type === type);
    let y = yStart;
    for (let offset = 0; offset < nodes.length; offset += columns) {
      const row = nodes.slice(offset, offset + columns);
      const rowHeight = Math.max(0, ...row.map(node => nodeSize(node, 250).height));
      row.forEach((node, index) => {
        const box = { x: x + index * 470, y, ...nodeSize(node, 250) };
        boxes.set(node.id, box); nodeBox(context, node, box, { shape: type === 'process' ? 'rect' : 'rounded' });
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
    const group = drawEdge(context, edge, start, end, {
      path, label: `[${edge.id}] ${edgeLabel(edge)}`, labelPoint: { x: middleX, y: middleY }, labelWidth: 180,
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
