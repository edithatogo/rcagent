import type { DiagramAnalysis, DiagramEdge, DiagramModel } from '../model.js';
import { graphIndex, nonemptyText, requireReachable, topologicalOrder } from './common.js';

const TOLERANCE = 1e-9;

function probability(edge: DiagramEdge): number | null {
  const value = edge.attributes.probability;
  if (value !== null && (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > 1)) {
    throw new Error(`eventtree edge ${edge.id} probability must be null or a finite number in [0, 1]`);
  }
  const numerator = edge.attributes.numerator;
  const denominator = edge.attributes.denominator;
  if (numerator !== undefined || denominator !== undefined) {
    if (typeof numerator !== 'number' || typeof denominator !== 'number' ||
      !Number.isSafeInteger(numerator) || !Number.isSafeInteger(denominator) ||
      numerator < 0 || denominator <= 0 || numerator > denominator || value === null) {
      throw new Error(`eventtree edge ${edge.id} counts require an integer numerator, positive denominator and known probability`);
    }
    if (Math.abs(numerator / denominator - value) > TOLERANCE) {
      throw new Error(`eventtree edge ${edge.id} probability disagrees with its count ratio`);
    }
  }
  return value;
}

function checkSkips(edge: DiagramEdge, from: number, to: number): void {
  const skips = edge.attributes.skips === undefined ? [] : edge.attributes.skips;
  const count = to - from - 1;
  if (!Array.isArray(skips) || skips.length !== count ||
    !skips.every((stage, index) => Number.isSafeInteger(stage) && stage === from + index + 1)) {
    throw new Error(`eventtree edge ${edge.id} must declare exactly its skipped stages`);
  }
}

/** Preserve each conditional history even when occurrences share a stage. */
export function validateEventtree(model: DiagramModel): DiagramAnalysis {
  const index = graphIndex(model);
  const stages = model.options.stages;
  if (!Array.isArray(stages) || !stages.length || !stages.every(nonemptyText) ||
    new Set(stages).size !== stages.length) {
    throw new Error('eventtree stages must be distinct, non-empty ordered names');
  }
  const roots = model.nodes.filter(node => node.type === 'initiating');
  const root = roots[0];
  if (roots.length !== 1 || !root) throw new Error('eventtree requires exactly one initiating root');
  if ((root.attributes.stage !== undefined && root.attributes.stage !== 0) ||
    root.attributes.exhaustive !== undefined) {
    throw new Error('eventtree initiating root has stage 0 and no exhaustive-branch attribute');
  }
  const rootEdges = index.outgoing.get(root.id) ?? [];
  const first = rootEdges[0];
  if ((index.incoming.get(root.id) ?? []).length || rootEdges.length !== 1 || !first ||
    index.nodes.get(first.to)?.type !== 'branch' ||
    index.nodes.get(first.to)?.attributes.stage !== 1 || probability(first) !== 1) {
    throw new Error('eventtree root requires one probability-1 edge to its stage-1 branch');
  }
  const stageNumbers = new Map<string, number>([[root.id, 0]]);
  for (const node of model.nodes) {
    const outgoing = index.outgoing.get(node.id) ?? [];
    if (node.id !== root.id && (index.incoming.get(node.id) ?? []).length !== 1) {
      throw new Error(`eventtree node ${node.id} must have exactly one incoming history`);
    }
    if (node.type === 'outcome') {
      if (node.attributes.stage !== undefined || node.attributes.exhaustive !== undefined) {
        throw new Error(`eventtree outcome ${node.id} cannot declare branch stage or exhaustive attributes`);
      }
      if (outgoing.length) throw new Error(`eventtree outcome ${node.id} cannot have children`);
      stageNumbers.set(node.id, stages.length + 1);
    } else if (node.type === 'branch') {
      const stage = node.attributes.stage;
      if (typeof stage !== 'number' || !Number.isSafeInteger(stage) || stage < 1 || stage > stages.length) {
        throw new Error(`eventtree branch ${node.id} stage is outside the declared stage sequence`);
      }
      stageNumbers.set(node.id, stage);
      if (typeof node.attributes.exhaustive !== 'boolean') {
        throw new Error(`eventtree branch ${node.id} must declare exhaustive as a boolean`);
      }
      if (outgoing.length < 2) throw new Error(`eventtree branch ${node.id} requires at least two outcomes`);
      if (outgoing.some(edge => !nonemptyText(edge.label)) ||
        new Set(outgoing.map(edge => edge.label.trim())).size !== outgoing.length) {
        throw new Error(`eventtree branch ${node.id} requires distinct non-empty outcome labels`);
      }
      const probabilities = outgoing.map(probability);
      const known = probabilities.filter(value => value !== null);
      const sum = known.reduce((total, value) => total + value, 0);
      if (sum > 1 + TOLERANCE || (known.length === probabilities.length && Math.abs(sum - 1) > TOLERANCE)) {
        throw new Error(`eventtree branch ${node.id} probabilities must sum to one when all are known`);
      }
      if (known.length === probabilities.length && node.attributes.exhaustive !== true) {
        throw new Error(`eventtree branch ${node.id} known probabilities require exhaustive outcomes`);
      }
    } else if (node.id !== root.id) {
      throw new Error(`eventtree unsupported node type ${node.type}`);
    }
  }
  for (const edge of model.edges) {
    const from = stageNumbers.get(edge.from);
    const to = stageNumbers.get(edge.to);
    if (from === undefined || to === undefined || to <= from) {
      throw new Error(`eventtree edge ${edge.id} must advance to a later stage`);
    }
    checkSkips(edge, from, to);
  }
  requireReachable(index, root.id, 'eventtree');
  const paths = new Map<string, number | null>([[root.id, 1]]);
  for (const id of topologicalOrder(index, 'eventtree')) {
    const parent = paths.get(id);
    if (parent === undefined) throw new Error('eventtree has an unresolved conditional history');
    for (const edge of index.outgoing.get(id) ?? []) {
      const conditional = probability(edge);
      const result = parent === null || conditional === null ? null : parent * conditional;
      if (parent !== null && conditional !== null && parent > 0 && conditional > 0 && result === 0) {
        throw new Error('eventtree path probability underflow; numerical result is unavailable');
      }
      paths.set(edge.to, result);
    }
  }
  return { pathProbabilities: Object.fromEntries(paths) };
}
