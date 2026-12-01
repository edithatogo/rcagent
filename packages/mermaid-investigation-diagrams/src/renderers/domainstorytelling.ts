/** Numbered actor–activity–work-object stories; declared viewpoints remain separate. */
import type { DiagramAnalysis, DiagramModel, DiagramNode } from '../model.js';
import { numberAttribute } from '../model.js';
import {
  LINE_HEIGHT, type Box, type Dimensions, type SvgContext, type Theme, boundary, center,
  drawEdge, edgeLabel, element, heading, nodeBox, nodeDescription, nodeLines,
  nodeSize, renderWithLayout, textBlock, wrapText,
} from '../svg.js';

function actor(context: SvgContext, node: DiagramNode, box: Box, extra: string[]): void {
  const group = element(context.nodes, 'g', { 'data-node-id': node.id, 'data-node-type': node.type, role: 'group', 'aria-label': nodeDescription(node), 'data-symbol': 'actor' });
  element(group, 'title', {}, nodeDescription(node));
  const cx = box.x + box.width / 2;
  const icon = node.attributes.icon ?? 'person';
  if (icon === 'system') {
    element(group, 'rect', { x: cx - 36, y: box.y + 6, width: 72, height: 49, rx: 3, fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 2, 'data-symbol': 'system' });
    element(group, 'path', { d: `M ${cx} ${box.y + 55} V ${box.y + 73} M ${cx - 23} ${box.y + 73} H ${cx + 23}`, fill: 'none', stroke: context.palette.line, 'stroke-width': 2 });
  } else {
    for (const offset of icon === 'people' ? [-20,20] : [0]) {
      const x = cx + offset;
      element(group, 'circle', { cx:x, cy: box.y + 15, r: 12, fill: context.palette.surface, stroke: context.palette.line, 'stroke-width': 1.8, 'data-symbol': String(icon) });
      element(group, 'path', { d: `M ${x} ${box.y + 27} V ${box.y + 60} M ${x - 18} ${box.y + 40} H ${x + 18} M ${x} ${box.y + 60} L ${x - 16} ${box.y + 82} M ${x} ${box.y + 60} L ${x + 16} ${box.y + 82}`, fill: 'none', stroke: context.palette.line, 'stroke-width': 1.8 });
    }
  }
  let y = box.y + 108;
  for (const [index, line] of nodeLines(node, extra).entries()) y += textBlock(group, line, cx, y, box.width - 20, context.palette, { anchor: 'middle', bold: index === 1 });
}

function layout(context: SvgContext, model: DiagramModel): Dimensions {
  const width = 1550;
  const boxes = new Map<string, Box>();
  const pairs = new Map<string, string[]>();
  for (const edge of model.edges) {
    const key = JSON.stringify([edge.from, edge.to]); pairs.set(key, [...(pairs.get(key) ?? []), edge.id]);
  }
  const labelHeight = Math.max(55, ...model.edges.map(edge => wrapText(`[${edge.id}] ${edgeLabel(edge)}`, 230).length * LINE_HEIGHT + 10));
  const rowGap = 2 * labelHeight * Math.max(1, ...[...pairs.values()].map(group => group.length)) + 70;
  const columns = ['actor','activity','work_object'];
  const groups = model.nodes.filter(node => node.type === 'group');
  const groupNames = new Map(groups.map(node => [node.id,node.label]));
  let contextHeight = 0;
  for (const node of groups) {
    const members = model.nodes.filter(member => Array.isArray(member.attributes.groups) && member.attributes.groups.includes(node.id)).map(member => member.id);
    const extra = [`Members: ${members.join(', ') || 'none declared'}`, ...(typeof node.attributes.parent === 'string' ? [`Parent: ${groupNames.get(node.attributes.parent) ?? node.attributes.parent}`] : [])];
    const size = nodeSize(node,1460,extra);
    nodeBox(context,node,{x:45,y:contextHeight,width:1460,height:size.height},{shape:'rect',extra});
    contextHeight += size.height + 22;
  }
  heading(context, 'Actors', 45, contextHeight + 25, 260);
  heading(context, 'Numbered activities', 640, contextHeight + 25, 270);
  heading(context, 'Work objects', 1240, contextHeight + 25, 270);
  let height = 300 + contextHeight;
  for (const [column, type] of columns.entries()) {
    const nodes = model.nodes.filter(node => node.type === type).sort((left, right) => type === 'activity' ? (numberAttribute(left.attributes, 'step') ?? 0) - (numberAttribute(right.attributes, 'step') ?? 0) : 0);
    let y = 65 + contextHeight;
    for (const node of nodes) {
      const extra = type === 'activity' ? [`View: ${String(node.attributes.mode)}`] : [];
      if (Array.isArray(node.attributes.groups) && node.attributes.groups.length) extra.push(`Groups: ${node.attributes.groups.map(id => groupNames.get(String(id)) ?? id).join(', ')}`);
      if (Array.isArray(node.attributes.annotations)) extra.push(...node.attributes.annotations.map(note => `Note: ${String(note)}`));
      const size = nodeSize(node, 250, extra);
      const box = { x: [45, 640, 1240][column] ?? 45, y, width: size.width, height: size.height + (type === 'actor' ? 100 : type === 'work_object' ? 38 : 0) };
      boxes.set(node.id, box);
      if (type === 'actor') actor(context, node, box, extra);
      else {
        const group = nodeBox(context, node, box, { shape: type === 'work_object' ? 'rect' : 'rounded', extra });
        if (type === 'work_object') {
          group.setAttribute('data-symbol','work-object');
          const icon = String(node.attributes.icon ?? 'document');
          const x = box.x + box.width / 2, y = box.y + box.height - 22;
          const symbol = element(group,'g',{'data-symbol':icon,stroke:context.palette.line,'stroke-width':1.5,fill:'none'});
          if (icon === 'document' || icon === 'folder') element(symbol,'path',{d:icon === 'document' ? `M ${x-10} ${y-13} H ${x+5} L ${x+12} ${y-6} V ${y+13} H ${x-10} Z M ${x+5} ${y-13} V ${y-6} H ${x+12}` : `M ${x-16} ${y-10} H ${x-2} L ${x+2} ${y-5} H ${x+16} V ${y+12} H ${x-16} Z`});
          else if (icon === 'email') { element(symbol,'rect',{x:x-17,y:y-11,width:34,height:22}); element(symbol,'path',{d:`M ${x-17} ${y-11} L ${x} ${y+1} L ${x+17} ${y-11}`}); }
          else if (icon === 'conversation') element(symbol,'path',{d:`M ${x-17} ${y-12} H ${x+17} V ${y+7} H ${x-2} L ${x-11} ${y+15} V ${y+7} H ${x-17} Z`});
          else if (icon === 'call') element(symbol,'path',{d:`M ${x-13} ${y-14} L ${x-6} ${y-7} L ${x-10} ${y-3} Q ${x-4} ${y+7} ${x+5} ${y+10} L ${x+9} ${y+5} L ${x+16} ${y+12} Q ${x+7} ${y+24} ${x-8} ${y+7} Q ${x-24} ${y-9} ${x-13} ${y-14} Z`});
          else { element(symbol,'circle',{cx:x,cy:y,r:14}); textBlock(symbol,'i',x,y+5,20,context.palette,{anchor:'middle',bold:true}); }
        }
        else {
          group.setAttribute('data-step', String(node.attributes.step)); group.setAttribute('data-mode', String(node.attributes.mode));
          element(group, 'circle', { cx: box.x - 22, cy: box.y + 23, r: 17, fill: context.palette.background, stroke: context.palette.accent, 'stroke-width': 2 });
          textBlock(group, String(node.attributes.step), box.x - 22, box.y + 28, 32, context.palette, { anchor: 'middle', bold: true });
        }
      }
      y += box.height + rowGap;
    }
    height = Math.max(height, y);
  }
  for (const edge of model.edges) {
    const from = boxes.get(edge.from); const to = boxes.get(edge.to);
    if (!from || !to) throw new Error('Story renderer received an unresolved actor, activity or object');
    const start = boundary(from, center(to)); const end = boundary(to, center(from));
    const siblings = pairs.get(JSON.stringify([edge.from, edge.to])) ?? [edge.id];
    const lane = (siblings.indexOf(edge.id) - (siblings.length - 1) / 2) * (labelHeight + 20);
    const middleX = (start.x + end.x) / 2; const middleY = (start.y + end.y) / 2 + lane;
    drawEdge(context, edge, start, end, {
      path: `M ${start.x} ${start.y} C ${middleX} ${start.y + lane / 0.75}, ${middleX} ${end.y + lane / 0.75}, ${end.x} ${end.y}`,
      label: `[${edge.id}] ${edgeLabel(edge)}`, labelPoint: { x: middleX, y: middleY }, labelWidth: 240,
    });
  }
  return { width, height: height + 20 };
}

export function renderDomainstorytelling(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
