import { externalDiagram } from './integration.js';
import { LIMITS, isXmlText, parseDiagram } from './parser.js';
import type { Attributes, DiagramAnalysis, DiagramModel, DiagramNode } from './model.js';
import { renderDomainstorytelling } from './renderers/domainstorytelling.js';
import { requireCondition, validateStructure } from './validate.js';

const ACTOR_ICONS = ['person', 'people', 'system'];
const OBJECT_ICONS = ['document', 'folder', 'call', 'email', 'conversation', 'info'];
const MODES = ['unspecified', 'as_done', 'as_imagined'];
const ENTITY = /^(A|W)_[A-Za-z0-9_-]+$/;
const GROUP = /^G_[A-Za-z0-9_-]+$/;
const SENTENCE = /^S_[A-Za-z0-9_-]+$/;
interface Declaration { id: string; label: string; icon: string; groups: string[] }
interface Story { line: number; actor: string; step: number; id: string; groups: string[]; parts: string[] }
interface Annotation { kind: string; target: string; text: string }

function quoted(token: string | undefined): string {
  requireCondition(typeof token === 'string' && token.startsWith('"'), 'expected a JSON-quoted label');
  const value: unknown = JSON.parse(token);
  requireCondition(typeof value === 'string' && value.trim(), 'expected nonempty text');
  return value;
}
function words(line: string): string[] {
  return line.match(/"(?:[^"\\]|\\.)*"|--|->|<-|[{}:]|[^\s{}:]+/g) ?? [];
}
function stringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(item => typeof item === 'string' && item.trim());
}

/** Parse the proposal's numbered sentences without changing actor/object identity. */
export function parseDomainstorytelling(source: string): DiagramModel {
  requireCondition(new TextEncoder().encode(source).length <= LIMITS.sourceBytes, 'story exceeds source size limit');
  requireCondition(isXmlText(source), 'invalid Unicode or control character in source');
  const lines = source.replaceAll('\r\n', '\n').split('\n');
  if (lines.some(line => /^\s*(node|edge)\s/.test(line))) return parseDiagram(source, 'domainstorytelling');
  const headers: string[] = [];
  const declarations = new Map<string, Declaration>();
  const groups = new Map<string, DiagramNode>();
  const stack: string[] = [];
  const stories: Story[] = [];
  const annotations: Annotation[] = [];
  const sentenceIds = new Set<string>();
  for (const [offset, raw] of lines.entries()) {
    const line = raw.trim();
    if (!line || (line.startsWith('%%') && !line.startsWith('%%{'))) continue;
    try {
      if (/^(domainstorytelling-beta|title|accTitle|accDescr|option)(\s|$)/.test(line)) { headers.push(line); continue; }
      const tokens = words(line);
      const first = tokens.shift();
      if (first === '}') {
        requireCondition(!tokens.length && stack.length, 'unmatched group closing brace'); stack.pop(); continue;
      }
      if (first === 'group') {
        const id = tokens.shift(); const label = quoted(tokens.shift());
        requireCondition(id && GROUP.test(id) && !groups.has(id), 'invalid or duplicate group ID');
        const open = tokens.shift(); requireCondition(!tokens.length && (open === undefined || open === '{'), 'invalid group declaration');
        const attributes: Attributes = {};
        const parent = stack.at(-1); if (parent) attributes.parent = parent;
        groups.set(id, { id, type: 'group', label, attributes }); if (open) stack.push(id); continue;
      }
      if (first === 'annotate') {
        const kind = tokens.shift(); const target = tokens.shift(); const text = quoted(tokens.shift());
        requireCondition(kind && target && !tokens.length && ['actor','group','sentence','workobject'].includes(kind), 'invalid annotation');
        annotations.push({kind,target,text}); continue;
      }
      requireCondition(first && ENTITY.test(first), 'expected actor, work object, group or numbered sentence');
      if (tokens[0] !== ':') {
        const label = quoted(tokens.shift());
        let icon = first.startsWith('A_') ? 'person' : 'document';
        if (tokens[0] && tokens[0] !== 'in') icon = tokens.shift() ?? icon;
        const membership = [...stack];
        if (tokens.length) { requireCondition(tokens.shift() === 'in', 'expected group membership'); const group = tokens.shift(); requireCondition(group && GROUP.test(group), 'invalid group membership'); membership.push(group); }
        requireCondition(!tokens.length && !declarations.has(first), 'invalid or duplicate entity declaration');
        declarations.set(first, {id:first,label,icon,groups:[...new Set(membership)]}); continue;
      }
      requireCondition(first.startsWith('A_'), 'a story sentence must start with an actor');
      tokens.shift(); const stepToken = tokens.shift();
      requireCondition(stepToken && /^\d+$/.test(stepToken), 'story step must be a positive integer');
      const step = Number(stepToken); requireCondition(Number.isSafeInteger(step) && step > 0, 'invalid story step');
      const membership = [...stack]; let sentenceId = `S_line_${offset + 1}`;
      const suffixes = new Set<string>();
      while (tokens.length >= 2 && ['id','in'].includes(tokens.at(-2) ?? '')) {
        const value = tokens.pop(); const key = tokens.pop();
        requireCondition(key && value && !suffixes.has(key), 'duplicate sentence suffix'); suffixes.add(key);
        if (key === 'id') { requireCondition(SENTENCE.test(value), 'invalid sentence ID'); sentenceId = value; }
        else { requireCondition(GROUP.test(value), 'invalid sentence group'); membership.push(value); }
      }
      requireCondition(!sentenceIds.has(sentenceId), 'duplicate sentence ID'); sentenceIds.add(sentenceId);
      requireCondition(tokens.length >= 4 && tokens.length % 4 === 0, 'invalid sentence chain');
      stories.push({line:offset + 1,actor:first,step,id:sentenceId,groups:[...new Set(membership)],parts:tokens});
      requireCondition(stories.length <= LIMITS.nodes, 'too many story sentences');
    } catch (error) { throw new Error(`line ${offset + 1}: ${error instanceof Error ? error.message : 'invalid story'}`); }
  }
  requireCondition(!stack.length, 'unclosed group block');
  const model = parseDiagram(headers.join('\n'), 'domainstorytelling');
  model.options.mode ??= 'unspecified';
  const nodes = new Map<string, DiagramNode>(groups);
  const instances = new Map<string, DiagramNode>();
  const sentenceActivities = new Map<string, DiagramNode[]>();
  let serial = 0;
  function entity(id: string, story: Story): DiagramNode {
    requireCondition(ENTITY.test(id), `line ${story.line}: invalid actor/work-object ID`);
    const actor = id.startsWith('A_');
    const key = actor ? id : `${id}@${story.id}`;
    const existing = actor ? nodes.get(key) : instances.get(key);
    if (existing) return existing;
    const declaration = declarations.get(id);
    const attrs: Attributes = { icon: declaration?.icon ?? (actor ? 'person' : 'document') };
    const membership = [...new Set([...(declaration?.groups ?? []), ...(!actor ? story.groups : [])])];
    if (membership.length) attrs.groups = membership;
    if (!actor) { attrs.canonicalId = id; attrs.sentenceId = story.id; }
    const node: DiagramNode = { id: actor ? id : `Object_${++serial}`, type: actor ? 'actor' : 'work_object', label: declaration?.label ?? id.slice(2).replaceAll('_',' '), attributes: attrs };
    nodes.set(node.id,node); if (!actor) instances.set(key,node); return node;
  }
  for (const story of stories) {
    const origin = entity(story.actor, story);
    let latestWorkObject: DiagramNode | undefined;
    const activities: DiagramNode[] = [];
    for (let position = 0; position < story.parts.length; position += 4) {
      const [left, text, right, target] = story.parts.slice(position, position + 4);
      const forward = left === '--' && right === '->';
      requireCondition(forward || (left === '<-' && right === '--'), `line ${story.line}: invalid activity arrows`);
      requireCondition(target, `line ${story.line}: missing activity target`);
      if (position === 0) requireCondition(forward && target.startsWith('W_'), `line ${story.line}: the initial activity must target a work object`);
      if (position > 0) requireCondition(forward || target.startsWith('A_'), `line ${story.line}: reverse continuations require an actor`);
      const next = entity(target,story);
      const activity: DiagramNode = { id:`Activity_${++serial}`,type:'activity',label:quoted(text),attributes:{step:story.step,mode:model.options.mode ?? 'unspecified',sentenceId:story.id,groups:story.groups} };
      nodes.set(activity.id,activity); activities.push(activity);
      const anchor = position === 0 ? origin : latestWorkObject;
      requireCondition(anchor, `line ${story.line}: continuation requires a work object`);
      const from = forward ? anchor : next; const to = forward ? next : anchor;
      model.edges.push({id:`Link_${++serial}`,from:from.id,to:activity.id,label:'performs or passes',attributes:{kind:'subject'}});
      model.edges.push({id:`Link_${++serial}`,from:activity.id,to:to.id,label:'acts on or passes to',attributes:{kind:'object'}});
      if (next.type === 'work_object') latestWorkObject = next;
      requireCondition(nodes.size <= LIMITS.nodes && model.edges.length <= LIMITS.edges, 'expanded story exceeds element limits');
    }
    sentenceActivities.set(story.id,activities);
  }
  for (const declaration of declarations.values()) {
    // Retain declared actors even when their activity is not in this story. Work-object
    // declarations describe sentence instances; an unused declaration is an error.
    if (declaration.id.startsWith('A_') && !nodes.has(declaration.id)) {
      nodes.set(declaration.id,{id:declaration.id,type:'actor',label:declaration.label,attributes:{icon:declaration.icon,groups:declaration.groups}});
    } else if (declaration.id.startsWith('W_')) requireCondition([...instances.keys()].some(key => key.startsWith(`${declaration.id}@`)), `unused work object ${declaration.id}`);
  }
  for (const annotation of annotations) {
    let targets: DiagramNode[] = [];
    if (annotation.kind === 'actor') { const node = nodes.get(annotation.target); if (node?.type === 'actor') targets = [node]; }
    if (annotation.kind === 'group') { const node = groups.get(annotation.target); if (node) targets = [node]; }
    if (annotation.kind === 'workobject') { const node = instances.get(annotation.target); if (node) targets = [node]; }
    if (annotation.kind === 'sentence') {
      const matches = stories.filter(story => /^\d+$/.test(annotation.target) && story.step === Number(annotation.target));
      requireCondition(matches.length <= 1, 'ambiguous numeric sentence annotation; use a stable S_ sentence ID');
      targets = sentenceActivities.get(annotation.target) ?? matches.flatMap(story => sentenceActivities.get(story.id) ?? []);
    }
    requireCondition(targets.length, `annotation target is unknown: ${annotation.target}`);
    for (const target of targets) { const values = target.attributes.annotations; target.attributes.annotations = [...(stringArray(values) ? values : []),annotation.text]; }
  }
  model.nodes = [...nodes.values()];
  return model;
}

export function validateDomainstorytelling(model: DiagramModel): DiagramAnalysis {
  validateStructure(model,['actor','work_object','activity','group'],['icon','groups','parent','step','mode','sentenceId','annotations'],['kind'],['mode']);
  requireCondition(model.kind === 'domainstorytelling', 'Expected a Domain Storytelling model');
  requireCondition(typeof model.options.mode === 'string' && MODES.includes(model.options.mode), 'story mode must be unspecified, as_done or as_imagined');
  const nodes = new Map(model.nodes.map(node => [node.id,node]));
  requireCondition(model.nodes.some(node => node.type === 'actor') && model.nodes.some(node => node.type === 'activity'), 'story needs an actor and a numbered activity');
  for (const node of model.nodes) {
    const a = node.attributes;
    if (a.annotations !== undefined) requireCondition(stringArray(a.annotations), 'annotations must be text arrays');
    if (a.groups !== undefined) requireCondition(Array.isArray(a.groups) && a.groups.every(id => typeof id === 'string' && nodes.get(id)?.type === 'group'), 'unknown group membership');
    if (node.type === 'actor' || node.type === 'work_object') requireCondition(typeof a.icon === 'string' && (node.type === 'actor' ? ACTOR_ICONS : OBJECT_ICONS).includes(a.icon), 'unsupported icon: use a documented built-in icon');
    if (node.type === 'activity') {
      requireCondition(typeof a.step === 'number' && Number.isSafeInteger(a.step) && a.step > 0, 'activity requires positive integer step');
      requireCondition(typeof a.mode === 'string' && MODES.includes(a.mode) && a.mode === model.options.mode, 'activity viewpoint must match story mode');
      requireCondition(model.edges.filter(edge => edge.to === node.id).length === 1 && model.edges.filter(edge => edge.from === node.id).length === 1, 'activity requires one subject and one object/recipient');
    }
    if (node.type === 'group') {
      const seen = new Set([node.id]); let parent = a.parent;
      while (parent !== undefined) {
        requireCondition(typeof parent === 'string' && !seen.has(parent) && nodes.get(parent)?.type === 'group', 'invalid or cyclic parent group');
        seen.add(parent); parent = nodes.get(parent)?.attributes.parent;
      }
    } else requireCondition(a.parent === undefined, 'only groups may declare a parent');
  }
  for (const edge of model.edges) {
    const from = nodes.get(edge.from); const to = nodes.get(edge.to);
    const entity = (node: DiagramNode | undefined) => node?.type === 'actor' || node?.type === 'work_object';
    requireCondition((edge.attributes.kind === 'subject' && entity(from) && to?.type === 'activity') ||
      (edge.attributes.kind === 'object' && from?.type === 'activity' && entity(to)), 'invalid story activity relationship');
  }
  return {};
}
export const domainstorytelling = externalDiagram('domainstorytelling',validateDomainstorytelling,renderDomainstorytelling,parseDomainstorytelling);
