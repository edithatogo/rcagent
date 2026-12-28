/** Causal-loop hypotheses with signed directed influences, delays and explicit loop polarity. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import {
  type Box, type Dimensions, type SvgContext, type Theme, boundary, center,
  drawEdge, edgeLabel, element, labelBox, nodeBox, nodeSize, renderWithLayout,
} from '../svg.js';

function layout(context: SvgContext, model: DiagramModel, analysis: DiagramAnalysis): Dimensions {
  const nodeWidth = 230;
  const edgeLabelWidth = 190;
  const loopLabelWidth = 260;
  const labelGap = 36;
  const maxHeight = Math.max(90, ...model.nodes.map(node => nodeSize(node, nodeWidth).height));
  const loopStackHeight = model.loops.length ? model.loops.length * 90 + 40 : 0;
  const radiusX = Math.max(
    320,
    loopLabelWidth / 2 + edgeLabelWidth / 2 + labelGap,
    model.nodes.length * (nodeWidth + 80) / (2 * Math.PI),
  );
  const radiusY = Math.max(
    280,
    model.loops.length * 50 + 80,
    maxHeight / 2 + loopStackHeight / 2 + 40,
    model.nodes.length * (maxHeight + 70) / (2 * Math.PI),
  );
  const width = 2 * (radiusX + nodeWidth / 2 + 220);
  const height = 2 * (radiusY + maxHeight / 2 + 150);
  const origin = { x: width / 2, y: height / 2 };
  const boxes = new Map<string, Box>();
  model.nodes.forEach((node, index) => {
    const angle = -Math.PI / 2 + index * 2 * Math.PI / Math.max(1, model.nodes.length);
    const size = nodeSize(node, nodeWidth);
    const box = { x: origin.x + radiusX * Math.cos(angle) - size.width / 2, y: origin.y + radiusY * Math.sin(angle) - size.height / 2, ...size };
    boxes.set(node.id, box); nodeBox(context, node, box);
  });
  model.edges.forEach((edge, index) => {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('Causal-loop renderer received an unresolved edge');
    const start = boundary(from, center(to)); const end = boundary(to, center(from));
    const memberships = model.loops.filter(loop => loop.edges.includes(edge.id)).map(loop => loop.id);
    const label = `${edgeLabel(edge)}${memberships.length ? ` | loops: ${memberships.join(', ')}` : ''}`;
    if (edge.from === edge.to) {
      start.x = from.x + from.width; start.y = from.y + from.height / 2 - 15;
      end.x = start.x; end.y = start.y + 30;
      drawEdge(context, edge, start, end, {
        path: `M ${start.x} ${start.y} C ${start.x + 175} ${start.y - 130}, ${end.x + 175} ${end.y + 130}, ${end.x} ${end.y}`,
        label, labelPoint: { x: start.x + 125, y: (start.y + end.y) / 2 }, labelWidth: 180,
      });
      return;
    }
    const middle = { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 };
    let dx = middle.x - origin.x; let dy = middle.y - origin.y;
    if (Math.hypot(dx, dy) < 10) { dx = end.y - start.y; dy = start.x - end.x; }
    const distance = Math.hypot(dx, dy) || 1;
    // Quadratic midpoint is halfway to the control point; clear nodes and loop badges.
    const labelOffset = Math.max(75 + (index % 3) * 30, loopLabelWidth / 2 + edgeLabelWidth / 2 + labelGap);
    const offset = labelOffset * 2;
    const control = { x: middle.x + dx / distance * offset, y: middle.y + dy / distance * offset };
    const labelPoint = { x: (start.x + 2 * control.x + end.x) / 4, y: (start.y + 2 * control.y + end.y) / 4 };
    const group = drawEdge(context, edge, start, end, {
      path: `M ${start.x} ${start.y} Q ${control.x} ${control.y} ${end.x} ${end.y}`,
      label, labelPoint, labelWidth: edgeLabelWidth,
    });
    if (edge.attributes.delay === true || typeof edge.attributes.delay === 'string') {
      group.setAttribute('data-delay', 'true');
      // Explicit delay bars supplement the text label; delay is not inferred from layout.
      const t = 0.25;
      const x = (1 - t) ** 2 * start.x + 2 * (1 - t) * t * control.x + t ** 2 * end.x;
      const y = (1 - t) ** 2 * start.y + 2 * (1 - t) * t * control.y + t ** 2 * end.y;
      const tx = 2 * ((1 - t) * (control.x - start.x) + t * (end.x - control.x));
      const ty = 2 * ((1 - t) * (control.y - start.y) + t * (end.y - control.y));
      const length = Math.hypot(tx, ty) || 1;
      const ux = tx / length; const uy = ty / length; const nx = -uy; const ny = ux;
      for (const shift of [-4, 4]) {
        const cx = x + ux * shift; const cy = y + uy * shift;
        element(group, 'path', { d: `M ${cx - nx * 8} ${cy - ny * 8} L ${cx + nx * 8} ${cy + ny * 8}`, stroke: context.palette.line, 'stroke-width': 2, fill: 'none', 'data-symbol': 'delay' });
      }
    }
  });
  let loopY = origin.y - (model.loops.length - 1) * 45;
  for (const loop of model.loops) {
    const polarity = analysis.loops?.[loop.id] ?? 'unknown';
    const group = element(context.annotations, 'g', { 'data-loop-id': loop.id, 'data-polarity': polarity });
    labelBox(context, group, `${loop.id}: ${polarity === 'reinforcing' ? 'R — reinforcing' : polarity === 'balancing' ? 'B — balancing' : '? — unknown polarity'}`, { x: origin.x, y: loopY }, loopLabelWidth);
    loopY += 90;
  }
  return { width, height };
}

export function renderCausalloop(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
