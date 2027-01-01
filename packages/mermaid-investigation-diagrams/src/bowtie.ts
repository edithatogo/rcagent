import { externalDiagram } from './integration.js';
import { LIMITS, parseDiagram } from './parser.js';
import { type DiagramAnalysis, type DiagramModel } from './model.js';
import { renderBowtie } from './renderers/bowtie.js';
import { reachable, requireAcyclic, requireCondition, validateStructure } from './validate.js';

const TYPES = ['hazard', 'top', 'threat', 'preventive', 'mitigative', 'consequence'];
const DECLARATIONS: Record<string, string> = {
  hazard: 'hazard', topEvent: 'top', threat: 'threat', preventiveBarrier: 'preventive',
  mitigativeBarrier: 'mitigative', consequence: 'consequence',
};

/** Retain the typed Bowtie proposal's declarations and ordered path notation. */
export function parseBowtie(source: string): DiagramModel {
  requireCondition(new TextEncoder().encode(source).length <= LIMITS.sourceBytes, 'diagram source exceeds size limit');
  const mapped: string[] = [];
  const origins: number[] = [];
  let expandedEdges = 0;
  for (const [index, raw] of source.split('\n').entries()) {
    const line = raw.trim();
    const firstWs = line.search(/\s/);
    const keyword = firstWs === -1 ? line : line.slice(0, firstWs);
    const afterKeyword = firstWs === -1 ? '' : line.slice(firstWs).trimStart();
    const secondWs = afterKeyword.search(/\s/);
    const nodeId = secondWs === -1 ? '' : afterKeyword.slice(0, secondWs);
    const nodeRest = secondWs === -1 ? '' : afterKeyword.slice(secondWs).trimStart();
    const mappedType = Object.hasOwn(DECLARATIONS, keyword) ? DECLARATIONS[keyword] : undefined;
    const isPath = (keyword === 'threatPath' || keyword === 'consequencePath') && afterKeyword.length > 0;
    if (mappedType && nodeId && nodeRest) {
      mapped.push(`node ${nodeId} ${mappedType} ${nodeRest}`);
      origins.push(index + 1);
    } else if (isPath) {
      const ids = afterKeyword.split('-->').map(id => id.trim());
      if (ids.length < 2 || ids.some(id => !/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(id))) {
        throw new Error(`line ${index + 1}, column 1: invalid ordered Bowtie path`);
      }
      for (let position = 1; position < ids.length; position++) {
        requireCondition(++expandedEdges <= LIMITS.edges, 'Bowtie path expansion exceeds edge limit');
        mapped.push(`edge path_${index + 1}_${position} ${ids[position-1]} -> ${ids[position]} "possible progression" kind=${keyword === 'threatPath' ? 'threat_path' : 'consequence_path'}`);
        origins.push(index + 1);
      }
    } else { mapped.push(raw); origins.push(index + 1); }
  }
  try { return parseDiagram(mapped.join('\n'), 'bowtie'); }
  catch (error) {
    const message = error instanceof Error ? error.message : 'invalid diagram';
    throw new Error(message.replace(/^line (\d+):/, (_match: string, number: string) =>
      `line ${origins[Number(number)-1] ?? number}, column 1:`));
  }
}

export function validateBowtie(model: DiagramModel): DiagramAnalysis {
  validateStructure(model, TYPES, [], ['kind']);
  const nodes = new Map(model.nodes.map(node => [node.id, node]));
  const topEvents = model.nodes.filter(node => node.type === 'top');
  const top = topEvents[0];
  requireCondition(topEvents.length === 1 && top, 'bowtie requires exactly one top event');
  requireCondition(model.nodes.filter(node => node.type === 'hazard').length === 1, 'bowtie requires exactly one hazard context');
  requireCondition(model.nodes.some(node => node.type === 'threat') && model.nodes.some(node => node.type === 'consequence'),
    'bowtie requires a threat and consequence');
  const before = new Set(['threat', 'preventive']);
  const after = new Set(['mitigative', 'consequence']);
  for (const edge of model.edges) {
    const from = nodes.get(edge.from)?.type ?? '';
    const to = nodes.get(edge.to)?.type ?? '';
    const kind = edge.attributes.kind;
    requireCondition(kind === 'threat_path' || kind === 'consequence_path' || kind === 'context',
      `bowtie edge ${edge.id} requires an explicit path kind`);
    if (kind === 'context') requireCondition(from === 'hazard' && to === 'top', 'hazard context must link only to the top event');
    if (kind === 'threat_path') requireCondition(before.has(from) && (to === 'preventive' || to === 'top'),
      'threat path must pass through preventive barriers and end at the top event');
    if (kind === 'consequence_path') requireCondition((from === 'top' || from === 'mitigative') && after.has(to),
      'consequence path must start at top and use only mitigative barriers');
  }
  requireAcyclic(model);
  const predecessors = reachable(model, top.id, true);
  const successors = reachable(model, top.id);
  for (const node of model.nodes) {
    if (before.has(node.type)) requireCondition(predecessors.has(node.id), `orphan preventive path node ${node.id}`);
    if (after.has(node.type)) requireCondition(successors.has(node.id), `orphan consequence path node ${node.id}`);
    if (node.type === 'preventive') requireCondition(model.nodes.some(candidate => candidate.type === 'threat' &&
      reachable(model, candidate.id).has(node.id)), `preventive barrier ${node.id} has no threat path`);
    if (node.type === 'mitigative') requireCondition(model.nodes.some(candidate => candidate.type === 'consequence' &&
      reachable(model, node.id).has(candidate.id)), `mitigative barrier ${node.id} has no consequence path`);
  }
  return {};
}

export const bowtie = externalDiagram('bowtie', validateBowtie, renderBowtie, parseBowtie);
