/** The parsed, non-inferential model shared by the Mermaid extensions. */
export const KINDS = [
  'faulttree', 'eventtree', 'causalloop', 'xmrchart', 'fram', 'bowtie',
  'accimap', 'stamp', 'domainstorytelling', 'seips', 'swisscheese', 'bpmn',
] as const;

export type DiagramKind = typeof KINDS[number];
export type Scalar = string | number | boolean | null;
export type Value = Scalar | Scalar[];
export type Attributes = Record<string, Value>;

export interface DiagramNode {
  id: string;
  type: string;
  label: string;
  attributes: Attributes;
}

export interface DiagramEdge {
  id: string;
  from: string;
  to: string;
  label: string;
  attributes: Attributes;
}

export interface DiagramLoop {
  id: string;
  edges: string[];
}

export interface DiagramModel {
  kind: DiagramKind;
  title: string;
  description: string;
  accessibilityTitle?: string;
  nodes: DiagramNode[];
  edges: DiagramEdge[];
  loops: DiagramLoop[];
  options: Attributes;
  series: { name: string; values: (number | null)[] } | null;
  baseline: number | null;
}

export interface XmrResult {
  mean: number;
  movingRanges: (number | null)[];
  meanMovingRange: number;
  lowerLimit: number;
  upperLimit: number;
  movingRangeUpperLimit: number;
  individualSignals: number[];
  movingRangeSignals: number[];
  baseline: number;
  degenerate: boolean;
}

export interface DiagramAnalysis {
  loops?: Record<string, 'reinforcing' | 'balancing' | 'unknown'>;
  pathProbabilities?: Record<string, number | null>;
  xmr?: XmrResult;
}

export function stringAttribute(attributes: Attributes, key: string): string | undefined {
  const value = attributes[key];
  return typeof value === 'string' ? value : undefined;
}

export function numberAttribute(attributes: Attributes, key: string): number | undefined {
  const value = attributes[key];
  return typeof value === 'number' ? value : undefined;
}

export function emptyModel(kind: DiagramKind): DiagramModel {
  return { kind, title: '', description: '', nodes: [], edges: [], loops: [],
    options: {}, series: null, baseline: null };
}
