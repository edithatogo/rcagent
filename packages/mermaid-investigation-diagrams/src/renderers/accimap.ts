/** AcciMap level bands with declared cross-level links and stable factor/event identities. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import { numberAttribute } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme,
  drawEdge, element, heading, nodeBox, nodeSize, renderWithLayout, textBlock, wrapText,
} from '../svg.js';

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const value = model.options.levels;
  const levels = Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
  if (levels.length < 2 || levels.length > 12) throw new Error('AcciMap rendering requires two to twelve explicitly named levels');
  const mainWidth = 1240;
  const width = mainWidth + model.edges.length * 195 + 45;
  const bands = element(context.root, 'g', { 'data-layer': 'level-bands' });
  context.root.insertBefore(bands, context.edges);
  const boxes = new Map<string, Box>();
  const rowBounds = new Map<string, { top: number; bottom: number }>();
  let y = 30;
  levels.forEach((levelName, index) => {
    const nodes = model.nodes.filter(node => numberAttribute(node.attributes, 'level') === index + 1);
    const beginning = y;
    let rowY = y + 28;
    const band = element(bands, 'g', { 'data-level': index + 1, 'aria-label': levelName });
    for (let offset = 0; offset < nodes.length; offset += 3) {
      const row = nodes.slice(offset, offset + 3);
      const rowHeight = Math.max(80, ...row.map(node => nodeSize(node, 230).height));
      row.forEach((node, column) => {
        const box = { x: 270 + column * 310, y: rowY, ...nodeSize(node, 230) };
        boxes.set(node.id, box); rowBounds.set(node.id, { top: rowY, bottom: rowY + rowHeight });
        nodeBox(context, node, box, { shape: 'rect' });
      });
      rowY += rowHeight + 80;
    }
    const bandHeight = Math.max(rowY - beginning - 25, wrapText(`Level ${index + 1}: ${levelName}`, 200).length * LINE_HEIGHT + 60, 120);
    const background = element(band, 'rect', { x: 20, y: beginning, width: mainWidth - 40, height: bandHeight, rx: 5, fill: context.palette.surface, 'fill-opacity': 0.45, stroke: context.palette.muted, 'stroke-width': 1 });
    band.insertBefore(background, band.firstChild);
    textBlock(band, `Level ${index + 1}: ${levelName}`, 40, beginning + 30, 200, context.palette, { bold: true });
    if (!nodes.length) textBlock(band, 'No declared factors or events at this level', 270, beginning + 40, 650, context.palette, { muted: true });
    y = beginning + bandHeight + 70;
  });
  model.edges.forEach((edge, index) => {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    const fromRow = rowBounds.get(edge.from); const toRow = rowBounds.get(edge.to);
    if (!from || !to || !fromRow || !toRow) throw new Error('AcciMap renderer received an unresolved factor or level');
    const down = to.y > from.y;
    const start = { x: from.x + from.width / 2, y: down ? from.y + from.height : from.y };
    const end = { x: to.x + to.width / 2, y: down ? to.y : to.y + to.height };
    const exitY = down ? fromRow.bottom + 28 : fromRow.top - 22;
    const entryY = down ? toRow.top - 22 : toRow.bottom + 28;
    const laneX = mainWidth + 90 + index * 195;
    drawEdge(context, edge, start, end, {
      path: `M ${start.x} ${start.y} V ${exitY} H ${laneX} V ${entryY} H ${end.x} V ${end.y}`,
      labelPoint: { x: laneX, y: (exitY + entryY) / 2 }, labelWidth: 180,
    });
  });
  heading(context, 'Explicit links retain their declared status; layout does not establish causation.', 35, y + 5, width - 70);
  return { width, height: y + 55 };
}

export function renderAccimap(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
