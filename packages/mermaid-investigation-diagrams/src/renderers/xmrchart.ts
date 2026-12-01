/** Individuals and moving-range panels sharing observation positions and explicit missing gaps. */
import type { DiagramAnalysis, DiagramModel } from '../model.js';
import {
  LINE_HEIGHT, type Dimensions, type SvgContext, type Theme, element, heading, renderWithLayout, textBlock,
} from '../svg.js';

function format(value: number): string { return Number(value.toPrecision(7)).toString(); }

interface Limits { mean: number; lower: number; upper: number }
function panel(
  context: SvgContext, name: string, values: (number | null)[], limits: Limits,
  signals: number[], baseline: number, yTop: number, plotWidth: number, units: string,
): number {
  const group = element(context.nodes, 'g', { 'data-panel': name, role: 'group', 'aria-label': `${name}; units: ${units}` });
  const left = 105; const height = 270;
  const titleHeight = textBlock(group, `${name}${units ? ` (${units})` : ''}`, left, yTop + 24, plotWidth, context.palette, { bold: true });
  const legendY = yTop + 24 + titleHeight + 5;
  const legendHeight = textBlock(group, `CL ${format(limits.mean)} | LCL ${format(limits.lower)} | UCL ${format(limits.upper)}`, left, legendY, plotWidth, context.palette);
  const top = legendY + legendHeight + 20;
  const finite = values.filter((value): value is number => value !== null);
  const minimum = Math.min(limits.lower, ...finite); const maximum = Math.max(limits.upper, ...finite);
  // Normalise before subtracting opposite extremes or multiplying by pixel height.
  // Padding stays in coordinate space: a padded MAX_VALUE is not a finite datum.
  const scale = Math.max(Math.abs(minimum), Math.abs(maximum)) || 1;
  const low = minimum / scale; const high = maximum / scale;
  const span = high - low;
  const x = (index: number): number => left + (values.length <= 1 ? plotWidth / 2 : index * plotWidth / (values.length - 1));
  const y = (value: number): number => {
    const fraction = span === 0 ? 0.5 : (high - value / scale) / span;
    return top + height * ((0.12 + fraction) / 1.24);
  };
  const baselineRight = baseline >= values.length ? left + plotWidth : (x(baseline - 1) + x(baseline)) / 2;
  element(group, 'rect', { x: left, y: top, width: Math.max(0, baselineRight - left), height, fill: context.palette.surface, 'data-baseline-window': `${baseline}` });
  element(group, 'path', { d: `M ${left} ${top} V ${top + height} H ${left + plotWidth}`, stroke: context.palette.line, 'stroke-width': 1.2, fill: 'none' });
  const ticks = new Set<number>();
  for (let tick = 0; tick <= 4; tick += 1) {
    // Keep endpoints exact and interpolate normalised values so subnormal raw
    // terms cannot round separately to zero. No padded value is converted back.
    const fraction = tick / 4;
    const value = minimum === maximum || tick === 0 ? minimum : tick === 4 ? maximum
      : (low * (1 - fraction) + high * fraction) * scale;
    if (ticks.has(value)) continue;
    ticks.add(value);
    const ty = y(value);
    element(group, 'path', { d: `M ${left - 5} ${ty} H ${left}`, stroke: context.palette.line });
    textBlock(group, format(value), 10, ty + 5, 85, context.palette);
  }
  const limitLabels: { y: number; names: string[] }[] = [];
  for (const [key, value] of [['CL', limits.mean], ['LCL', limits.lower], ['UCL', limits.upper]] as const) {
    const lineY = y(value);
    element(group, 'path', { d: `M ${left} ${lineY} H ${left + plotWidth}`, fill: 'none', stroke: key === 'CL' ? context.palette.accent : context.palette.line, 'stroke-width': key === 'CL' ? 1.8 : 1.3, 'stroke-dasharray': key === 'CL' ? '1 0' : key === 'UCL' ? '8 5' : '3 5', 'data-limit': key, 'data-value': value });
    const existing = limitLabels.find(label => Math.abs(label.y - lineY) < LINE_HEIGHT);
    if (existing) existing.names.push(key);
    else limitLabels.push({ y: lineY, names: [key] });
  }
  for (const label of limitLabels) {
    const text = limits.lower === limits.upper ? 'CL = LCL = UCL' : label.names.join(' / ');
    textBlock(group, text, left + plotWidth + 15, label.y + 5, 145, context.palette);
  }
  element(group, 'path', { d: `M ${baselineRight} ${top} V ${top + height}`, fill: 'none', stroke: context.palette.muted, 'stroke-width': 1, 'stroke-dasharray': '3 4', 'data-baseline-end': baseline });
  let segment: { x: number; y: number; observation: number }[] = [];
  function flush(): void {
    if (segment.length > 1) element(group, 'polyline', { points: segment.map(point => `${point.x},${point.y}`).join(' '), fill: 'none', stroke: context.palette.text, 'stroke-width': 1.8, 'data-series-segment': segment.map(point => point.observation).join(',') });
    segment = [];
  }
  const tickEvery = Math.max(1, Math.ceil(values.length / 20));
  values.forEach((value, index) => {
    if (index % tickEvery === 0 || index === values.length - 1) textBlock(group, String(index + 1), x(index), top + height + 40, 45, context.palette, { anchor: 'middle' });
    if (value === null) {
      flush();
      const missing = element(group, 'g', { 'data-missing-observation': index + 1 });
      element(missing, 'title', {}, `Observation ${index + 1} unavailable; no zero or connecting segment is substituted`);
      textBlock(missing, '×', x(index), top + height + 17, 20, context.palette, { anchor: 'middle' });
      return;
    }
    const point = { x: x(index), y: y(value), observation: index + 1 };
    segment.push(point);
    const marker = element(group, 'circle', { cx: point.x, cy: point.y, r: 3.8, fill: context.palette.text, 'data-observation': index + 1, 'data-value': value });
    element(marker, 'title', {}, `${name}: observation ${index + 1}, value ${value}`);
    if (signals.includes(index)) {
      element(group, 'polygon', { points: `${point.x},${point.y - 12} ${point.x + 11},${point.y + 8} ${point.x - 11},${point.y + 8}`, fill: 'none', stroke: context.palette.warning, 'stroke-width': 2.2, 'data-signal-observation': index + 1 });
    }
  });
  flush();
  textBlock(group, 'Observation number; × = unavailable; △ = point outside fixed limits', left, top + height + 77, plotWidth + 130, context.palette);
  return top + height + 105;
}

function layout(context: SvgContext, model: DiagramModel, analysis: DiagramAnalysis): Dimensions {
  if (!model.series || !analysis.xmr) throw new Error('XmR rendering requires validated series and computed limits');
  const result = analysis.xmr;
  if (result.movingRanges.length !== model.series.values.length) throw new Error('Moving ranges must align with observation indexes');
  const plotWidth = Math.max(720, Math.min(1600, model.series.values.length * 28));
  const width = plotWidth + 310;
  const units = typeof model.options.units === 'string' ? model.options.units : '';
  const introductionHeight = heading(context, `${model.series.name}; fixed baseline observations 1–${result.baseline}`, 40, 25, width - 80);
  let y = 35 + introductionHeight;
  const qualification = element(context.annotations, 'g', { 'data-qualification': model.options.baselineStable === true ? 'supplied-stability-assertion' : 'exploratory' });
  const stability = model.options.baselineStable === true
    ? 'Baseline stability is a supplied assertion, not an independently verified result. The displayed limits are estimates.'
    : 'Exploratory limits: baseline stability has not been asserted. These limits and point flags do not establish a stable process or qualified predictions.';
  y += textBlock(qualification, stability, 40, y + 15, width - 80, context.palette, { bold: true }) + 20;
  y += textBlock(qualification, `Baseline size: ${result.baseline} observations. Observation count alone does not establish that a baseline is adequate or representative.`, 40, y + 15, width - 80, context.palette) + 20;
  if (result.degenerate) y += textBlock(qualification, 'Degenerate baseline: no variation was estimated and all estimated limits coincide. Signal flags are not qualified and are not calculated; their absence is not evidence of control.', 40, y + 15, width - 80, context.palette, { bold: true }) + 20;
  y = panel(context, 'Individuals', model.series.values, { mean: result.mean, lower: result.lowerLimit, upper: result.upperLimit }, result.individualSignals, result.baseline, y, plotWidth, units);
  y = panel(context, 'Moving range', result.movingRanges, { mean: result.meanMovingRange, lower: 0, upper: result.movingRangeUpperLimit }, result.movingRangeSignals, result.baseline, y + 30, plotWidth, units);
  return { width, height: y + 25 };
}

export function renderXmrchart(svg: SVGSVGElement, model: DiagramModel, analysis: DiagramAnalysis, theme: Theme): void {
  renderWithLayout(svg, model, analysis, theme, layout);
}
