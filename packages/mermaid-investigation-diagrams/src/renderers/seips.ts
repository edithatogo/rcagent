/** SEIPS component frames and supplied interactions, with separate frames for compared views. */
import type { DiagramAnalysis, DiagramModel, DiagramNode } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type Point, type SvgContext, type Theme,
  drawEdge, edgeLabel, element, heading, nodeBox, nodeSize, renderWithLayout, textBlock, wrapText,
} from '../svg.js';

const COMPONENTS = [
  ['person', 'People'], ['task', 'Tasks'], ['tool', 'Tools and technology'],
  ['organisation', 'Organisation'], ['environment', 'Environment'],
] as const;

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const width = 1970;
  const boxes = new Map<string, Box>();
  const columns = new Map<string, number>();
  const extra = (node: DiagramNode): string[] => typeof node.attributes.view === 'string' ? [`View: ${node.attributes.view}`] : [];
  const mode = String(model.options.mode ?? 'unspecified');
  const views = mode === 'comparison' ? ['as_done','as_imagined'] : [mode];
  const labelWidth = 180;
  const labels: Box[] = [];
  const maxLabelHeight = Math.max(70, ...model.edges.map(edge => wrapText(`[${edge.id}] ${edgeLabel(edge)}`, labelWidth - 12).length * LINE_HEIGHT + 10));
  const viewGap = maxLabelHeight + 100;
  heading(context, `SEIPS work system; mode: ${mode}`, 250, 25, width - 300);
  let panelTop = 65;

  function inView(node: DiagramNode, view: string): boolean {
    return mode !== 'comparison' || node.attributes.view === view;
  }
  function place(node: DiagramNode, x: number, y: number, column: number): Box {
    const box = { x, y, ...nodeSize(node, 260, extra(node)) };
    boxes.set(node.id, box); columns.set(node.id, column);
    const rendered = nodeBox(context, node, box, { shape: column > 0 ? 'rect' : 'rounded', extra: extra(node) });
    if (typeof node.attributes.view === 'string') rendered.setAttribute('data-view', node.attributes.view);
    return box;
  }
  for (const view of views) {
    const members = model.nodes.filter(node => inView(node, view));
    let componentY = panelTop + 65;
    for (const [type, title] of COMPONENTS) {
      heading(context, title, 260, componentY, 370);
      componentY += 30;
      const component = members.filter(node => node.type === type);
      if (!component.length) componentY += textBlock(context.annotations, 'Not described', 350, componentY, 260, context.palette, { muted: true }) + 30;
      for (const node of component) {
        const box = place(node, 350, componentY, 0);
        componentY += box.height + 70;
      }
      componentY += 25;
    }
    const contentHeight = (type: string): number => members.filter(node => node.type === type)
      .reduce((sum, node) => sum + nodeSize(node, 260, extra(node)).height + maxLabelHeight + 40, 0);
    const panelHeight = Math.max(componentY - panelTop, contentHeight('process') + 140, contentHeight('outcome') + 140);
    const frame = element(context.root, 'g', { 'data-region': 'work-system', 'data-view': view, role: 'group', 'aria-label': `SEIPS work system: ${view}` });
    context.root.insertBefore(frame, context.edges);
    element(frame, 'rect', { x: 235, y: panelTop, width: 425, height: panelHeight, rx: 12, fill: context.palette.surface, 'fill-opacity': 0.3, stroke: context.palette.muted, 'stroke-width': 1.5, 'stroke-dasharray': '6 5' });
    heading(context, `Work system: ${view}`, 250, panelTop + 30, 390);
    for (const [type, x, column] of [['process', 1110, 1], ['outcome', 1650, 2]] as const) {
      const height = contentHeight(type);
      let y = panelTop + Math.max(80, (panelHeight - height) / 2);
      heading(context, `${type === 'process' ? 'Processes' : 'Outcomes'}: ${view}`, x, y - 30, 280);
      const nodes = members.filter(node => node.type === type);
      if (!nodes.length) textBlock(context.annotations, 'Not described', x, y, 260, context.palette, { muted: true });
      for (const node of nodes) {
        const box = place(node, x, y, column);
        y += box.height + maxLabelHeight + 40;
      }
    }
    panelTop += panelHeight + viewGap;
  }

  function intersects(a: Box, b: Box, padding = 15): boolean {
    return a.x < b.x + b.width + padding && a.x + a.width + padding > b.x &&
      a.y < b.y + b.height + padding && a.y + a.height + padding > b.y;
  }
  function availableLabel(x: number, preferredY: number, value: string): Point {
    const height = wrapText(value, labelWidth - 12).length * LINE_HEIGHT + 10;
    for (let step = 0; step <= model.edges.length * 2 + 2; step++) {
      const offset = Math.ceil(step / 2) * (height + 25) * (step % 2 === 0 ? -1 : 1);
      const candidate = { x: x - labelWidth / 2, y: preferredY + offset - height / 2, width: labelWidth, height };
      if (![...labels, ...boxes.values()].some(box => intersects(candidate, box))) {
        labels.push(candidate); return { x, y: preferredY + offset };
      }
    }
    throw new Error('SEIPS relationship labels cannot be placed without overlap');
  }
  let outsideY = -40;
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    const fromColumn = columns.get(edge.from); const toColumn = columns.get(edge.to);
    if (!from || !to || fromColumn === undefined || toColumn === undefined) throw new Error('SEIPS renderer received an unresolved component');
    const label = `[${edge.id}] ${edgeLabel(edge)}`;
    const fromY = from.y + from.height / 2; const toY = to.y + to.height / 2;
    let start: Point; let end: Point; let point: Point; let path: string;
    if (fromColumn === toColumn) {
      const gutter = [130, 980, 1510][fromColumn] ?? 130;
      start = { x: from.x, y: fromY }; end = { x: to.x, y: toY };
      point = availableLabel(gutter, (fromY + toY) / 2, label);
      // Two stems retain direction when the readable label needs a lane outside
      // the vertical interval between the supplied endpoints.
      path = `M ${start.x} ${start.y} H ${gutter + 100} V ${point.y} H ${gutter} V ${end.y} H ${end.x}`;
    } else {
      const forward = toColumn > fromColumn;
      start = { x: forward ? from.x + from.width : from.x, y: fromY };
      end = { x: forward ? to.x : to.x + to.width, y: toY };
      const sourceStem = start.x + (forward ? 25 : -25);
      const targetStem = end.x + (forward ? -25 : 25);
      if (Math.abs(fromColumn - toColumn) > 1) {
        const height = wrapText(label, labelWidth - 12).length * LINE_HEIGHT + 10;
        outsideY -= height + 30;
        point = availableLabel((sourceStem + targetStem) / 2, outsideY, label);
      } else {
        const gutter = Math.min(fromColumn, toColumn) === 0 ? 755 : 1510;
        point = availableLabel(gutter, (fromY + toY) / 2, label);
      }
      path = `M ${start.x} ${start.y} H ${sourceStem} V ${point.y} H ${targetStem} V ${end.y} H ${end.x}`;
    }
    const group = drawEdge(context, edge, start, end, { path, label, labelPoint: point, labelWidth });
    group.setAttribute('data-relationship-kind', String(edge.attributes.kind ?? 'unspecified'));
  }
  const height = Math.max(panelTop - viewGap, ...labels.map(box => box.y + box.height)) + 50;
  textBlock(context.annotations, 'Only supplied interactions are drawn. Component grouping, comparison and arrows do not establish causal contribution.', 250, height, width - 300, context.palette);
  return { width, height: height + 55 };
}

export function renderSeips(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
