/** A bounded BPMN notation renderer, using the pinned upstream beta grammar. */
import { externalDiagram } from '../integration.js';
import { emptyModel, stringAttribute, type DiagramAnalysis, type DiagramModel, type DiagramNode } from '../model.js';
import { LIMITS, isXmlText } from '../parser.js';
import { requireCondition } from '../validate.js';
import { bpmnLexer, parseBpmn as parseSyntax } from './parser/bpmn.parser.js';
import { renderBpmn } from './renderer.js';
import { BPMN_DIRECTIONS, TASK_TYPES, TRIGGERS_BY_POSITION } from './types.js';

export { renderBpmn } from './renderer.js';

const NODE_KINDS = new Set(['pool', 'lane', 'event', 'gateway', 'activity']);
const GATEWAYS = new Set(['xor', 'and', 'or', 'event-gateway', 'complex']);
const EVENT_TRIGGERS = new Set(['none', 'message', 'timer', 'signal']);
const IDENTIFIER = /^[A-Z_a-z]\w*(?:-\w+)*$/u;
const DECLARATION_TOKENS = new Set(['Pool', 'Lane', 'Group', 'Start', 'Intermediate', 'Boundary', 'End', 'Throw', 'Task', 'Subprocess', 'Call', 'Xor', 'And', 'Or', 'EventGateway', 'Complex', 'DataStore', 'DataCollection', 'DataInput', 'DataOutput', 'DataObject', 'Annotation']);
const CONNECTOR_TOKENS = new Set(['LabelledArrow', 'MessageArrow', 'Arrow', 'AssociationArrow', 'AssociationLine']);

function unsupported(feature: string): never {
  throw new Error(`Unsupported BPMN feature: ${feature}. This extension renders the documented collaboration subset; it is not a BPMN execution engine.`);
}

/** Return the explicit pool, or undefined for a process without participant pools. */
export function poolOf(node: DiagramNode, nodes: ReadonlyMap<string, DiagramNode>): string | undefined {
  let current: DiagramNode | undefined = node;
  const seen = new Set<string>();
  while (current) {
    requireCondition(!seen.has(current.id), 'BPMN containment must not contain a cycle');
    seen.add(current.id);
    if (current.type === 'pool') return current.id;
    const parent = stringAttribute(current.attributes, 'parent');
    current = parent ? nodes.get(parent) : undefined;
  }
  return undefined;
}

/** Parse the upstream syntax, retaining declared IDs, nesting and typed connectors. */
export function parseBpmn(source: string): DiagramModel {
  requireCondition(typeof source === 'string', 'BPMN source must be text');
  requireCondition(new TextEncoder().encode(source).byteLength <= LIMITS.sourceBytes, `BPMN source exceeds ${LIMITS.sourceBytes} bytes`);
  requireCondition(isXmlText(source), 'BPMN source contains invalid Unicode or an XML control character');
  // Bound the upstream visitor before its parent assignment, while preserving lexer semantics
  // for comments, quoted labels and multiline accessibility descriptions.
  const tokens = bpmnLexer.tokenize(source).tokens;
  requireCondition(tokens.filter(token => DECLARATION_TOKENS.has(token.tokenType.name)).length <= LIMITS.nodes &&
    tokens.filter(token => CONNECTOR_TOKENS.has(token.tokenType.name)).length <= LIMITS.edges,
  `BPMN is limited to ${LIMITS.nodes} elements and ${LIMITS.edges} flows`);
  const parsed = parseSyntax(source);
  const model = emptyModel('bpmn');
  model.title = parsed.title ?? '';
  model.description = parsed.accDescr ?? '';
  if (parsed.accTitle) model.accessibilityTitle = parsed.accTitle;
  model.options.direction = parsed.direction;
  model.nodes = parsed.nodes.map(node => ({
    id: node.id, type: node.kind, label: node.label || node.id,
    attributes: {
      keyword: node.keyword,
      ...(node.qualifier ? { qualifier: node.qualifier } : {}),
      ...(node.parentId ? { parent: node.parentId } : {}),
    },
  }));
  const ids = new Set(model.nodes.map(node => node.id));
  let edgeId = 0;
  model.edges = parsed.flows.map(flow => {
    let id: string;
    do { id = `bpmn_flow_${++edgeId}`; } while (ids.has(id));
    ids.add(id);
    return { id, from: flow.from, to: flow.to, label: flow.label ?? '', attributes: { kind: flow.kind } };
  });
  validateBpmn(model);
  return model;
}

/** Validate representation invariants without inferring execution or clinical outcomes. */
export function validateBpmn(model: DiagramModel): DiagramAnalysis {
  requireCondition(model.kind === 'bpmn', 'Expected a BPMN model');
  requireCondition(model.nodes.length > 0, 'BPMN requires at least one element');
  requireCondition(model.nodes.length <= LIMITS.nodes && model.edges.length <= LIMITS.edges, `BPMN is limited to ${LIMITS.nodes} elements and ${LIMITS.edges} flows`);
  requireCondition(model.loops.length === 0 && model.series === null && model.baseline === null, 'BPMN does not accept analysis series or causal-loop declarations');
  const direction = stringAttribute(model.options, 'direction') ?? 'LR';
  requireCondition(model.options.direction === undefined || typeof model.options.direction === 'string', 'BPMN direction must be a string');
  requireCondition((BPMN_DIRECTIONS as readonly string[]).includes(direction), 'Unsupported BPMN direction');
  requireCondition(Object.keys(model.options).every(key => key === 'direction'), 'BPMN accepts only the direction option');
  for (const text of [model.title, model.description, model.accessibilityTitle === undefined ? '' : model.accessibilityTitle]) {
    requireCondition(typeof text === 'string' && text.length <= LIMITS.label && isXmlText(text), `BPMN metadata must be text of at most ${LIMITS.label} characters with valid Unicode`);
  }
  const nodes = new Map<string, DiagramNode>();
  const identifiers = new Set<string>();
  for (const node of model.nodes) {
    requireCondition(IDENTIFIER.test(node.id) && node.id.length <= 128, `Invalid BPMN element id: ${node.id}`);
    requireCondition(!identifiers.has(node.id), `Duplicate BPMN id: ${node.id}`);
    identifiers.add(node.id); nodes.set(node.id, node);
    requireCondition(typeof node.label === 'string' && node.label.trim().length > 0 && node.label.length <= LIMITS.label && isXmlText(node.label), `BPMN element ${node.id} needs a valid Unicode label of at most ${LIMITS.label} characters`);
    requireCondition(Object.entries(node.attributes).every(([key, value]) => ['keyword', 'qualifier', 'parent'].includes(key) && typeof value === 'string'), `Unsupported BPMN attributes on ${node.id}`);
    if (!NODE_KINDS.has(node.type)) unsupported(node.type);
    const keyword = stringAttribute(node.attributes, 'keyword') ?? '';
    const qualifier = stringAttribute(node.attributes, 'qualifier');
    if (node.type === 'activity') {
      if (keyword !== 'task') unsupported(keyword);
      requireCondition(qualifier === undefined || (TASK_TYPES as readonly string[]).includes(qualifier), `Unsupported BPMN task type on ${node.id}`);
    } else if (node.type === 'event') {
      const allowed = TRIGGERS_BY_POSITION[keyword as keyof typeof TRIGGERS_BY_POSITION] as readonly string[] | undefined;
      requireCondition(allowed !== undefined && allowed.includes(qualifier ?? 'none'), `Invalid BPMN trigger for ${keyword} event ${node.id}`);
      if (!EVENT_TRIGGERS.has(qualifier ?? 'none')) unsupported(`${qualifier} event`);
    } else if (node.type === 'gateway') {
      requireCondition(GATEWAYS.has(keyword) && qualifier === undefined, `Unsupported BPMN gateway ${node.id}`);
    } else {
      requireCondition(keyword === node.type && qualifier === undefined, `Invalid BPMN container ${node.id}`);
    }
  }
  const hasPools = model.nodes.some(node => node.type === 'pool');
  for (const node of model.nodes) {
    const parentId = stringAttribute(node.attributes, 'parent');
    const parent = parentId ? nodes.get(parentId) : undefined;
    requireCondition(!parentId || parent !== undefined, `BPMN parent ${parentId} is not declared`);
    if (node.type === 'pool') requireCondition(!parent, `BPMN pool ${node.id} must be top-level`);
    else if (node.type === 'lane') requireCondition(parent?.type === 'pool', `BPMN lane ${node.id} must be directly inside a pool; nested lanes are not supported`);
    else if (node.attributes.keyword === 'boundary') requireCondition(parent?.type === 'activity', `BPMN boundary event ${node.id} must be attached to a task`);
    else requireCondition(!parent || parent.type === 'pool' || parent.type === 'lane', `Invalid BPMN containment for ${node.id}`);
    const pool = poolOf(node, nodes);
    requireCondition(!hasPools || node.type === 'pool' || pool !== undefined, `BPMN element ${node.id} must belong to a pool when pools are declared`);
  }
  const intermediateMessageCounts = new Map<string, number>();
  for (const edge of model.edges) {
    requireCondition(IDENTIFIER.test(edge.id) && edge.id.length <= 128 && !identifiers.has(edge.id), `Invalid or duplicate BPMN flow id: ${edge.id}`);
    identifiers.add(edge.id);
    requireCondition(typeof edge.label === 'string' && edge.label.length <= LIMITS.label && isXmlText(edge.label), `BPMN flow label exceeds ${LIMITS.label} characters or contains invalid Unicode`);
    requireCondition(Object.keys(edge.attributes).every(key => key === 'kind'), `Unsupported BPMN flow attributes on ${edge.id}`);
    const from = nodes.get(edge.from); const to = nodes.get(edge.to);
    requireCondition(from !== undefined && to !== undefined, `BPMN flow ${edge.id} refers to an undeclared element`);
    const kind = stringAttribute(edge.attributes, 'kind');
    if (kind !== 'sequence' && kind !== 'message') unsupported(`${kind ?? 'untyped'} flow`);
    requireCondition(from.type !== 'lane' && to.type !== 'lane', 'BPMN lanes cannot be flow endpoints');
    const fromPool = poolOf(from, nodes); const toPool = poolOf(to, nodes);
    if (kind === 'sequence') {
      requireCondition(from.type !== 'pool' && to.type !== 'pool', 'BPMN sequence flows connect process elements, not pools');
      requireCondition(fromPool === toPool, 'BPMN sequence flows cannot cross pools; use a message flow');
      requireCondition(from.attributes.keyword !== 'end', 'BPMN end events cannot have outgoing sequence flows');
      requireCondition(to.attributes.keyword !== 'start' && to.attributes.keyword !== 'boundary', 'BPMN start and boundary events cannot have incoming sequence flows');
    } else {
      requireCondition(fromPool !== undefined && toPool !== undefined && fromPool !== toPool, 'BPMN message flows must connect two different pools');
      requireCondition(from.type !== 'gateway' && to.type !== 'gateway', 'BPMN message flows cannot connect gateways');
      // OMG BPMN 2.0.2 sections 10.5.2–10.5.4: event roles and message triggers
      // constrain message endpoints independently of their participant pools.
      if (from.type === 'event') {
        requireCondition(from.attributes.qualifier === 'message' && ['throw', 'end'].includes(String(from.attributes.keyword)), 'BPMN message flows can originate only from message throw/end events, activities or pools');
      }
      if (to.type === 'event') {
        requireCondition(to.attributes.qualifier === 'message' && ['start', 'intermediate', 'boundary'].includes(String(to.attributes.keyword)), 'BPMN message flows can target only message start/catch/boundary events, activities or pools');
      }
      for (const endpoint of [from, to]) {
        if (endpoint.type === 'event' && ['throw', 'intermediate', 'boundary'].includes(String(endpoint.attributes.keyword))) {
          const count = (intermediateMessageCounts.get(endpoint.id) ?? 0) + 1;
          requireCondition(count <= 1, `BPMN intermediate message event ${endpoint.id} accepts only one message-flow connection`);
          intermediateMessageCounts.set(endpoint.id, count);
        }
      }
    }
  }
  return {};
}

export const bpmn = externalDiagram('bpmn', validateBpmn, renderBpmn, parseBpmn);
