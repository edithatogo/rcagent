import { validatePedigree } from './pedigree.mjs';
import { additionalLegend, additionalPersonLines, additionalReadingRows, personSymbol, selectedConditions } from './annotations.mjs';

export const PEDIGREE_FONT_SIZE = 14;
export const PEDIGREE_LINE_HEIGHT = 20;
const NODE_WIDTH = 200;
const GAP = 80;
const RADIUS = 18;

/** @typedef {import('../index.d.ts').PedigreeDocument} PedigreeDocument */
/** @typedef {import('../index.d.ts').PedigreePerson} PedigreePerson */
/** @typedef {import('../index.d.ts').PedigreeParentage} PedigreeParentage */
/** @typedef {{x: number, y: number}} Point */
/** @typedef {{id: string, unionId: string, children: string[], rank: number}} Family */
/** @typedef {{id: string, x: number, y: number, radius: number, width: number, height: number,
 * rank: number, symbol: string, lines: string[], birthOrder: number | null,
 * findingStatus: ReturnType<typeof selectedFindingStatus>, conditions: ReturnType<typeof selectedConditions>,
 * box: {x: number, y: number, width: number, height: number}}} PedigreeNode */

/**
 * Checked lookup for geometry whose references were validated on entry.
 * @template T
 * @param {T | null | undefined} value
 * @param {string} label
 * @returns {T}
 */
export function required(value, label) {
  if (value === null || value === undefined) throw new Error(`Missing pedigree ${label}.`);
  return value;
}

/** @typedef {import('@mermaid-js/core/text').FontKey} FontKey */
/** @typedef {{font: FontKey, lineHeight: number, ascent: number, descent: number}} Typography */
/** @typedef {Typography & {measurer: import('@mermaid-js/core/text').Measurer}} NativeTypography */

/** @param {import('@mermaid-js/core').RenderContext | undefined} context */
function nativeTypography(context) {
  if (!context) return undefined;
  let size = context.theme.number('fontSize');
  if (!Number.isFinite(size) || size < 6 || size > 64) {
    context.warn({ code: 'PEDIGREE_PRESENTATION_UNSUPPORTED', path: 'themeVariables.fontSize',
      message: 'Pedigree supports fixed font sizes from 6 to 64 px; using 14 px.' });
    size = PEDIGREE_FONT_SIZE;
  }
  const font = { family: context.theme.value('fontFamily'), size, weight: 400 };
  const regular = context.measurer.metrics(font);
  const bold = context.measurer.metrics({ ...font, weight: 700 });
  for (const metrics of [regular, bold]) {
    if (![metrics.ascent, metrics.descent, metrics.lineHeight].every(Number.isFinite)
      || metrics.ascent < 0 || metrics.descent < 0 || metrics.lineHeight <= 0) throw new RangeError('Invalid native pedigree font metrics.');
  }
  const ascent = Math.max(regular.ascent, bold.ascent);
  const descent = Math.max(regular.descent, bold.descent);
  return { font, ascent, descent, lineHeight: Math.max(regular.lineHeight, bold.lineHeight, ascent + descent), measurer: context.measurer };
}

/**
 * Retain literal spacing and graphemes, measuring complete candidate lines.
 * The native literal-line helper trims spaces at soft wraps, so it cannot
 * satisfy this package's existing lossless displayed-text contract.
 * @param {string} value
 * @param {number} width
 * @param {NativeTypography} typography
 */
function measuredLines(value, width, typography) {
  const { measurer, font } = typography;
  const bold = { ...font, weight: 700 };
  /** @param {string} text */
  const measured = text => {
    const widths = [measurer.width(text, font, 0), measurer.width(text, bold, 1)];
    if (widths.some(value => !Number.isFinite(value) || value < 0)) throw new RangeError('Invalid native pedigree text width.');
    return Math.max(...widths);
  };
  /** @type {Intl.Segmenter | undefined} */
  let segmenter;
  const result = [];
  for (const paragraph of value.replace(/\r\n?/gu, '\n').replaceAll('\t', '    ').split('\n')) {
    let line = '';
    for (const token of paragraph.match(/ \p{Mark}*|[^ ]+/gu) ?? []) {
      if (!token.startsWith(' ') && measured(token) <= width && measured(line + token) > width && line) {
        result.push(line); line = '';
      }
      // Printable ASCII code points are graphemes; avoid native ICU iterators for them.
      const segments = /^[\x20-\x7e]*$/u.test(token) ? token
        : (segmenter ??= new Intl.Segmenter('und', { granularity: 'grapheme' })).segment(token);
      for (const item of segments) {
        const segment = typeof item === 'string' ? item : item.segment;
        if (measured(line + segment) > width && line) { result.push(line); line = ''; }
        if (measured(segment) > width) throw new RangeError('A native pedigree grapheme exceeds its text box.');
        line += segment;
      }
    }
    result.push(line);
  }
  return result;
}

/**
 * Conservative monospace wrapping for the direct API, measured native wrapping
 * when a render context supplies typography.
 * @param {string} value
 * @param {number} width
 * @param {NativeTypography | undefined} [typography]
 */
export function wrapPedigreeText(value, width, typography) {
  if (typography) return measuredLines(value, width, typography);
  const columns = Math.max(4, Math.floor(width / 9));
  const result = [];
  /** @param {string} character */
  const cellWidth = character => /\p{Mark}/u.test(character) ? 0
    : required(character.codePointAt(0), 'character') >= 0x1100 ? 2 : character === '\t' ? 4 : 1;
  for (const paragraph of value.replace(/\r\n?/gu, '\n').split('\n')) {
    let line = ''; let cells = 0;
    // Keep fitting words together, retaining every supplied space and tab.
    // A mark attached to whitespace stays with that whitespace when wrapping.
    for (const token of paragraph.match(/[ \t]\p{Mark}*|[^ \t]+/gu) ?? []) {
      const tokenWidth = Array.from(token).reduce((sum, character) => sum + cellWidth(character), 0);
      if (!/^[ \t]/u.test(token) && tokenWidth <= columns && cells + tokenWidth > columns && line) {
        result.push(line); line = ''; cells = 0;
      }
      for (const character of token) {
        const size = cellWidth(character);
        if (cells + size > columns && line) { result.push(line); line = ''; cells = 0; }
        line += character === '\t' ? '    ' : character; cells += size;
      }
    }
    result.push(line);
  }
  return result;
}

/** @param {PedigreeDocument} document @param {PedigreePerson} person */
export function selectedFindingStatus(document, person) {
  if (!document.shadingFinding) return 'not-selected';
  return person.findings?.find(finding => finding.label === document.shadingFinding)?.status ?? 'not-recorded';
}

/** @param {PedigreeDocument} document @param {PedigreePerson} person
 * @param {PedigreeParentage[]} parentages @param {NativeTypography | undefined} typography */
function personLines(document, person, parentages, typography) {
  /** @param {string} value */
  const wrap = value => wrapPedigreeText(value, NODE_WIDTH, typography);
  const lines = [person.id, ...wrap(person.label)];
  if (document.shadingFinding) lines.push(`Finding: ${selectedFindingStatus(document, person)}`);
  if (parentages.length) lines.push(person.birthOrder === undefined ? 'Birth order not supplied' : `Birth order: ${person.birthOrder}`);
  for (const relation of parentages) {
    if (relation.parentId === null) lines.push(...wrap(`Unidentified parent: ${relation.id}`));
    if (relation.certainty !== 'reported') lines.push(...wrap(`${relation.id}: ${relation.certainty}`));
  }
  if (person.lifeStatus === 'unknown' || person.lifeStatus === 'not-recorded') lines.push(`Life: ${person.lifeStatus}`);
  lines.push(...additionalPersonLines(document, person, parentages));
  return lines.flatMap(wrap);
}

/** @param {import('../index.d.ts').PedigreeObservation | undefined} value */
function observation(value) {
  return value ? `${value.status}${value.value === undefined ? '' : ` (${value.value})`}; sources ${value.sourceRefs.join(', ')}` : 'not recorded';
}

/** @param {PedigreeDocument} document */
export function pedigreeReadingRows(document) {
  const rows = [
    `Record ${document.id}; schema ${document.schemaVersion}; ${document.dataClassification}; notation ${document.notationProfile}.`,
    `Proband: ${document.probandId ?? 'not supplied'}; consultand: ${document.consultandId ?? 'not supplied'}.`,
  ];
  for (const source of document.sources) rows.push(`Source ${source.id}: ${source.label}; ${source.kind}.`);
  for (const person of document.persons) {
    rows.push(`${person.id}: ${person.label}; supplied symbol ${person.displaySymbol}; life ${person.lifeStatus ?? 'not recorded'}; birth order ${person.birthOrder ?? 'not supplied'}; sources ${person.sourceRefs.join(', ')}.`);
    rows.push(`${person.id} gender: ${observation(person.gender)}; sex assigned at birth: ${observation(person.sexAssignedAtBirth)}.`);
    for (const finding of person.findings ?? []) rows.push(`${person.id} finding ${finding.id}: ${finding.label}; ${finding.status}; sources ${finding.sourceRefs.join(', ')}.`);
    if (!person.findings?.length) rows.push(`${person.id}: no finding observations supplied; unaffected status is not established.`);
  }
  for (const union of document.unions) rows.push(`Union ${union.id}: ${union.memberIds.join(' and ')}; certainty ${union.certainty}; consanguinity ${union.consanguinity?.status ?? 'not recorded'}${union.consanguinity ? ` (sources ${union.consanguinity.sourceRefs.join(', ')})` : ''}; sources ${union.sourceRefs.join(', ')}. Union membership does not assert parentage.`);
  for (const relation of document.parentages) rows.push(`Parentage ${relation.id}: ${relation.parentId ?? `unidentified parent slot ${relation.id}`} -> ${relation.childId}; ${relation.kind}; certainty ${relation.certainty}; union association ${relation.unionId ?? 'not supplied'}; sources ${relation.sourceRefs.join(', ')}.`);
  return [...rows, ...additionalReadingRows(document)];
}

/** @param {PedigreeDocument} document */
function generationMap(document) {
  const components = new Map(document.persons.map(person => [person.id, person.id]));
  const edges = document.parentages.filter(relation => relation.parentId !== null && !relation.hypothesisId);
  /** @param {string} id */
  const root = id => required(components.get(id), 'generation component');
  const rankComponents = () => {
    const ids = [...new Set(components.values())];
    /** @type {Map<string, Set<string>>} */
    const children = new Map(ids.map(id => [id, new Set()]));
    const indegree = new Map(ids.map(id => [id, 0]));
    for (const edge of edges) {
      const from = root(required(edge.parentId, 'ancestry parent')); const to = root(edge.childId);
      if (from === to) return null;
      if (!required(children.get(from), 'children').has(to)) {
        required(children.get(from), 'children').add(to); indegree.set(to, required(indegree.get(to), 'indegree') + 1);
      }
    }
    const queue = ids.filter(id => indegree.get(id) === 0);
    const ranks = new Map(ids.map(id => [id, 0]));
    for (let i = 0; i < queue.length; i += 1) {
      const parent = required(queue[i], 'queued generation');
      for (const child of required(children.get(parent), 'children')) {
        ranks.set(child, Math.max(required(ranks.get(child), 'child rank'), required(ranks.get(parent), 'parent rank') + 1));
        indegree.set(child, required(indegree.get(child), 'indegree') - 1);
        if (indegree.get(child) === 0) queue.push(child);
      }
    }
    return queue.length === ids.length ? ranks : null;
  };
  // Align partners only when that cannot collapse an ancestry edge/cycle.
  // Intergenerational unions retain distinct rows and an explicitly routed line.
  /** @param {string} first @param {string} second */
  const align = (first, second) => {
    const [left, right] = [root(first), root(second)];
    if (left === right) return;
    const moved = [...components].filter(([, value]) => value === right).map(([id]) => id);
    for (const id of moved) components.set(id, left);
    if (!rankComponents()) for (const id of moved) components.set(id, right);
  };
  for (const siblings of completeSibships(document).groups.values()) {
    for (const sibling of siblings.slice(1)) align(required(siblings[0], 'first sibling').id, sibling.id);
  }
  for (const group of document.multipleBirths ?? []) {
    for (const member of group.memberIds.slice(1)) align(required(group.memberIds[0], 'first multiple-birth member'), member);
  }
  for (const union of document.unions) align(...union.memberIds);
  const ranks = required(rankComponents(), 'acyclic generation ranks');
  return { ranks: new Map(document.persons.map(person => [person.id, required(ranks.get(root(person.id)), 'person rank')])), components };
}

/** @param {PedigreeDocument} document */
function completeSibships(document) {
  /** @type {Map<string, PedigreeParentage[]>} */
  const parents = new Map(document.persons.map(person => [person.id, []]));
  for (const relation of document.parentages) required(parents.get(relation.childId), 'child parentages').push(relation);
  /** @type {Map<string, PedigreePerson[]>} */
  const groups = new Map();
  for (const person of document.persons) {
    const relations = required(parents.get(person.id), 'person parentages').filter(relation => relation.kind === 'genetic' && !relation.hypothesisId);
    if (relations.length >= 2 && !relations.some(relation => relation.parentId === null)) {
      const key = `genetic|${relations.map(relation => relation.parentId).sort().join('|')}`;
      if (!groups.has(key)) groups.set(key, []);
      required(groups.get(key), 'sibship').push(person);
    }
    const adopted = required(parents.get(person.id), 'person parentages').filter(relation => relation.kind === 'adoptive' && !relation.hypothesisId);
    if (adopted.length && adopted.every(relation => relation.parentId !== null && relation.certainty === 'reported')) {
      const key = `adoptive|${adopted.map(relation => relation.parentId).sort().join('|')}`;
      if (!groups.has(key)) groups.set(key, []);
      required(groups.get(key), 'adoptive sibship').push(person);
    }
  }
  return { parents, groups };
}

/** @param {PedigreePerson[]} people @param {Map<string, PedigreePerson[]>} groups @param {Map<string, number>} preference */
function orderRow(people, groups, preference) {
  const ids = new Set(people.map(person => person.id));
  /** @type {Map<string, Set<string>>} */
  const before = new Map(people.map(person => [person.id, new Set()]));
  const incoming = new Map(people.map(person => [person.id, 0]));
  for (const members of groups.values()) {
    const ordered = members.filter(person => ids.has(person.id) && person.birthOrder !== undefined)
      .sort((a, b) => required(a.birthOrder, 'birth order') - required(b.birthOrder, 'birth order'));
    for (let i = 1; i < ordered.length; i += 1) {
      const previous = required(ordered[i - 1], 'previous sibling').id; const next = required(ordered[i], 'next sibling').id;
      if (!required(before.get(previous), 'sibling ordering').has(next)) {
        required(before.get(previous), 'sibling ordering').add(next); incoming.set(next, required(incoming.get(next), 'incoming ordering') + 1);
      }
    }
  }
  const byId = new Map(people.map(person => [person.id, person]));
  const ready = people.filter(person => incoming.get(person.id) === 0);
  const result = [];
  while (ready.length) {
    ready.sort((a, b) => required(preference.get(a.id), 'ordering preference') - required(preference.get(b.id), 'ordering preference'));
    const person = required(ready.shift(), 'ready person'); result.push(person);
    for (const id of required(before.get(person.id), 'sibling ordering')) {
      incoming.set(id, required(incoming.get(id), 'incoming ordering') - 1);
      if (incoming.get(id) === 0) ready.push(required(byId.get(id), 'ordered person'));
    }
  }
  if (result.length !== people.length) throw new Error('Conflicting pedigree birth-order constraints.');
  return result;
}

/** Exact geometric attachment to the supplied glyph.
 * @param {Point & {symbol: string}} node @param {Point} target */
export function glyphBoundary(node, target) {
  const dx = target.x - node.x; const dy = target.y - node.y;
  if (!dx && !dy) throw new Error('A glyph attachment requires a distinct target.');
  if (node.symbol === 'triangle') {
    // A ray from the centre meets one of the three half-plane boundaries.
    const candidates = [dy > 0 ? RADIUS / dy : Infinity,
      2 * dx - dy > 0 ? RADIUS / (2 * dx - dy) : Infinity,
      -2 * dx - dy > 0 ? RADIUS / (-2 * dx - dy) : Infinity];
    const scale = Math.min(...candidates);
    return { x: node.x + dx * scale, y: node.y + dy * scale };
  }
  const scale = node.symbol === 'circle' ? RADIUS / Math.hypot(dx, dy)
    : node.symbol === 'diamond' ? RADIUS / (Math.abs(dx) + Math.abs(dy))
      : RADIUS / Math.max(Math.abs(dx), Math.abs(dy));
  return { x: node.x + dx * scale, y: node.y + dy * scale };
}

/** A deterministic bounded pedigree layout; never infers a relationship.
 * @param {PedigreeDocument} document
 * @param {import('../index.d.ts').PedigreeHostOptions & {context?: import('@mermaid-js/core').RenderContext}} [options] */
export function layoutPedigree(document, options = {}) {
  const { context } = options;
  const validation = validatePedigree(document, { ...options, operation: 'layout' });
  if (!validation.valid) {
    throw Object.assign(new Error(`Invalid pedigree: ${validation.diagnostics.map(/** @param {import('../index.d.ts').PedigreeDiagnostic} item */ item => `${item.path}: ${item.code}`).join('; ')}`),
      { diagnostics: validation.diagnostics });
  }
  if (JSON.stringify(document).length > 1_048_576) throw new RangeError('Pedigree rendering is limited to 1,048,576 UTF-16 code units of decoded JSON.');
  const typography = nativeTypography(context);
  const lineHeight = typography?.lineHeight ?? PEDIGREE_LINE_HEIGHT;
  /** @param {string} value @param {number} width */
  const wrap = (value, width) => wrapPedigreeText(value, width, typography);
  const topBaseline = Math.max(32, (typography?.ascent ?? 14) + 8);
  const labelOffset = Math.max(61, (typography?.ascent ?? 14) + RADIUS + 12);
  const { ranks, components } = generationMap(document);
  const { parents, groups } = completeSibships(document);
  const count = Math.max(...ranks.values()) + 1;
  const rows = Array.from({ length: count }, (_, rank) => ({ rank, busTop: 0, top: 0, bottom: 0, persons: document.persons.filter(person => ranks.get(person.id) === rank) }));
  const unionsById = new Map(document.unions.map(union => [union.id, union]));
  /** @type {Map<string, string>} */
  const familyByChild = new Map();
  /** @type {Map<string, Family>} */
  const families = new Map();
  for (const [childId, suppliedRelations] of parents) {
    const relations = suppliedRelations.filter(relation => relation.kind === 'genetic' && !relation.hypothesisId);
    const unionId = relations[0]?.unionId;
    const union = unionId === undefined ? undefined : unionsById.get(unionId);
    if (relations.length !== 2 || !union || relations.some(relation => relation.parentId === null || relation.unionId !== unionId || relation.hypothesisId || relation.kind !== 'genetic')
      || !union.memberIds.every(id => relations.some(relation => relation.parentId === id))
      || ranks.get(union.memberIds[0]) !== ranks.get(union.memberIds[1])) continue;
    const key = `${unionId}|${ranks.get(childId)}`;
    if (!families.has(key)) families.set(key, { id: key, unionId: union.id, children: [], rank: required(ranks.get(childId), 'child rank') });
    required(families.get(key), 'family').children.push(childId); familyByChild.set(childId, key);
  }
  const crossUnions = document.unions.filter(union => ranks.get(union.memberIds[0]) !== ranks.get(union.memberIds[1]));
  const crossEdges = document.parentages.filter(relation => relation.parentId !== null && ranks.get(relation.childId) !== required(ranks.get(relation.parentId), 'parent rank') + 1);
  const siblingRoom = Math.max(0, ...[...groups.values()].map(members => members.length - 1),
    ...(document.multipleBirths ?? []).map(group => group.memberIds.length - 1)) * (NODE_WIDTH + GAP) / 2;
  const left = 64 + crossUnions.length * 18 + siblingRoom;
  const coreWidth = Math.max(640, ...rows.map(row => row.persons.length * (NODE_WIDTH + GAP) - GAP + 128));
  let width = coreWidth + left - 64 + crossEdges.length * 18 + 40;
  const textWidth = Math.min(1000, width - 64);
  const header = [document.title, ...(document.description ? [document.description] : []),
    `${document.dataClassification === 'synthetic' ? 'Synthetic pedigree' : 'Clinical pedigree — host-authorised input'} — supplied symbols and observations; no clinical or inheritance calculation.`,
    'Generations follow supplied ancestry. Birth order is chronological only where explicitly supplied.'];
  const legend = [
    'Symbols: square, circle and diamond are supplied display choices. See recorded gender and assigned-sex observations below.',
    'P with arrow: proband. Unlettered arrow: consultand. Slash: deceased. Double union line: reported consanguinity.',
    'Solid descent lines show supplied genetic or explicitly labelled gestational links; uncertainty is written explicitly. Union membership alone does not assert parentage.',
    'Unidentified parent slots are labelled ? with their own relationship ID; they are not inferred shared people.',
    document.shadingConditions?.length ? 'Shading uses only the explicitly selected condition partitions described below. Open sectors do not establish an unrecorded unaffected status.'
      : document.shadingFinding ? `Shading selects only "${document.shadingFinding}": filled = present; open = absent; ? = unknown; ~ = uncertain; - = not recorded.`
      : 'No finding selected for shading. Open symbols do not establish unaffected status.',
    ...additionalLegend(document),
  ];
  const headerLines = header.map(text => wrap(text, textWidth));
  const legendLines = legend.map(text => wrap(text, textWidth));
  let y = topBaseline + [...headerLines, ...legendLines].reduce((sum, lines) => sum + lines.length * lineHeight + 10, 0) + 24;
  /** @type {PedigreeNode[]} */
  const nodes = [];
  /** @type {Map<string, PedigreeNode>} */
  const byId = new Map();
  const originalOrder = new Map(document.persons.map((person, index) => [person.id, index]));
  for (const row of rows) {
    const incomingCount = [...families.values()].filter(family => family.rank === row.rank).length
      + document.parentages.filter(relation => ranks.get(relation.childId) === row.rank
        && (!familyByChild.has(relation.childId) || relation.kind !== 'genetic' || relation.hypothesisId)).length;
    const rowUnions = document.unions.filter(union => union.memberIds.every(id => ranks.get(id) === row.rank));
    /** @type {Map<string, number>} */
    const preference = new Map();
    /** @type {Map<string, number[]>} */
    const componentMean = new Map();
    for (const person of row.persons) {
      const stated = required(parents.get(person.id), 'person parentages').filter(relation => !relation.hypothesisId);
      const adopted = stated.filter(relation => relation.kind === 'adoptive');
      const values = (adopted.length ? adopted : stated).map(relation => relation.parentId === null ? undefined : byId.get(relation.parentId)?.x).filter(value => value !== undefined);
      const key = required(components.get(person.id), 'component');
      if (!componentMean.has(key)) componentMean.set(key, []);
      required(componentMean.get(key), 'component positions').push(...values);
    }
    const sortedComponents = [...componentMean].sort(([a, av], [b, bv]) => {
      /** @param {number[]} values @param {string} fallback */
      const mean = (values, fallback) => values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : required(originalOrder.get(fallback), 'original order') * (NODE_WIDTH + GAP);
      return mean(av, a) - mean(bv, b) || required(originalOrder.get(a), 'original order') - required(originalOrder.get(b), 'original order');
    }).map(([key]) => key);
    for (const person of row.persons) preference.set(person.id, sortedComponents.indexOf(required(components.get(person.id), 'component')) * 1000 + required(originalOrder.get(person.id), 'original order'));
    row.persons = orderRow(row.persons, groups, preference);
    row.busTop = y + 12;
    const crossingCount = crossUnions.filter(union => union.memberIds.some(id => ranks.get(id) === row.rank)).length;
    const multipleBirthRoom = (document.multipleBirths ?? []).some(group => group.memberIds.some(id => ranks.get(id) === row.rank)) ? 100 : 0;
    row.top = y + incomingCount * 18 + (rowUnions.length + crossingCount) * 18 + 56 + multipleBirthRoom;
    row.bottom = row.top;
    const anchors = row.persons.map((person, column) => {
      const stated = required(parents.get(person.id), 'person parentages').filter(relation => !relation.hypothesisId && relation.certainty === 'reported' && relation.parentId !== null);
      const adopted = stated.filter(relation => relation.kind === 'adoptive');
      const gestation = person.reproductiveOutcome ? stated.filter(relation => relation.kind === 'gestational') : [];
      const selected = gestation.length ? gestation : adopted.length ? adopted : stated.filter(relation => relation.kind === 'genetic');
      const values = selected.map(relation => relation.parentId === null ? undefined : byId.get(relation.parentId)?.x).filter(value => value !== undefined);
      return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : left + NODE_WIDTH / 2 + column * (NODE_WIDTH + GAP);
    });
    /** @type {number[]} */
    const positions = [];
    for (let start = 0; start < anchors.length;) {
      let end = start + 1;
      while (end < anchors.length && Math.abs(required(anchors[end], 'end anchor') - required(anchors[start], 'start anchor')) < 0.01) end += 1;
      const desired = required(anchors[start], 'start anchor') - (end - start - 1) * (NODE_WIDTH + GAP) / 2;
      const first = Math.max(64 + NODE_WIDTH / 2, desired, positions.length ? required(positions.at(-1), 'last position') + NODE_WIDTH + GAP : 0);
      for (let i = start; i < end; i += 1) positions.push(first + (i - start) * (NODE_WIDTH + GAP));
      start = end;
    }
    row.persons.forEach((person, column) => {
      const lines = personLines(document, person, required(parents.get(person.id), 'person parentages'), typography);
      const x = required(positions[column], 'person position');
      const height = typography ? RADIUS + labelOffset + typography.descent + (lines.length - 1) * lineHeight + 8
        : 70 + lines.length * lineHeight;
      /** @type {PedigreeNode} */
      const node = { id: person.id, x, y: row.top + RADIUS, radius: RADIUS, width: NODE_WIDTH,
        height, rank: row.rank, symbol: personSymbol(person), lines,
        birthOrder: person.birthOrder ?? null, findingStatus: selectedFindingStatus(document, person),
        conditions: selectedConditions(document, person),
        box: { x: x - NODE_WIDTH / 2, y: row.top, width: NODE_WIDTH, height } };
      nodes.push(node); byId.set(person.id, node); row.bottom = Math.max(row.bottom, row.top + node.height);
    });
    y = row.bottom + 40;
  }
  width = Math.max(width, ...nodes.map(node => node.box.x + node.box.width + 64 + crossEdges.length * 18));
  const unionGeometry = [];
  for (const union of document.unions) {
    const first = required(byId.get(union.memberIds[0]), 'first union member');
    const second = required(byId.get(union.memberIds[1]), 'second union member');
    const a = first.x <= second.x ? first : second;
    const b = first.x <= second.x ? second : first;
    /** @type {Point[]} */
    let points;
    /** @type {Point | null} */
    let junction;
    if (first.rank !== second.rank) {
      const lane = 32 + crossUnions.findIndex(item => item.id === union.id) * 18;
      /** @param {PedigreeNode} node */
      const above = node => {
        const rowUnions = document.unions.filter(item => item.memberIds.every(id => ranks.get(id) === node.rank)).length;
        const localIndex = crossUnions.filter(item => item.memberIds.some(id => ranks.get(id) === node.rank)).findIndex(item => item.id === union.id);
        return required(rows[node.rank], 'node row').top - 18 * (rowUnions + localIndex + 1);
      };
      const from = { x: first.x - 28, y: first.y - 30 }; const to = { x: second.x - 28, y: second.y - 30 };
      points = [glyphBoundary(first, from), from, { x: from.x, y: above(first) }, { x: lane, y: above(first) },
        { x: lane, y: above(second) }, { x: to.x, y: above(second) }, to, glyphBoundary(second, to)];
      junction = null;
    } else if (Math.abs(a.x - b.x) <= NODE_WIDTH + GAP + 1) {
      points = [glyphBoundary(a, b), glyphBoundary(b, a)];
      junction = { x: (a.x + b.x) / 2, y: a.y };
    } else {
      const row = required(rows[a.rank], 'union row');
      const index = document.unions.filter(item => item.memberIds.every(id => ranks.get(id) === a.rank)).findIndex(item => item.id === union.id);
      const lane = row.top - 18 * (index + 1);
      points = [glyphBoundary(a, { x: a.x + RADIUS, y: a.y }), { x: a.x + RADIUS, y: lane }, { x: b.x - RADIUS, y: lane }, glyphBoundary(b, { x: b.x - RADIUS, y: b.y })];
      const gaps = row.persons.map(person => required(byId.get(person.id), 'row person')).filter(node => node.x >= a.x && node.x < b.x).map(node => node.x + (NODE_WIDTH + GAP) / 2);
      const middle = (a.x + b.x) / 2;
      junction = { x: required(gaps.sort((x, z) => Math.abs(x - middle) - Math.abs(z - middle))[0], 'union gap'), y: lane };
    }
    unionGeometry.push({ id: union.id, memberIds: [...union.memberIds], certainty: union.certainty, consanguinity: union.consanguinity?.status ?? 'not-recorded',
      termination: union.termination ?? null, reproductiveStatus: union.reproductiveStatus ?? null, points, junction });
  }
  const multipleBirthGeometry = (document.multipleBirths ?? []).map(group => {
    const members = group.memberIds.map(id => required(byId.get(id), 'multiple-birth member'));
    const rank = required(members[0], 'first multiple-birth member').rank;
    if (members.some(node => node.rank !== rank)) throw new Error(`Multiple birth ${group.id} has incompatible generation constraints.`);
    const origin = { x: members.reduce((sum, node) => sum + node.x, 0) / members.length, y: required(rows[rank], 'multiple-birth row').top - 88 };
    const branches = members.map(node => ({ childId: node.id, points: [origin, glyphBoundary(node, origin)] }));
    const subgroups = group.zygosity === 'monozygotic' ? [group.memberIds] : group.monozygoticSubgroups ?? [];
    const connectors = subgroups.map((ids, index) => {
      const fraction = 0.35 + index / (subgroups.length + 1) * 0.3;
      const selected = branches.filter(branch => ids.includes(branch.childId));
      const barY = origin.y + (Math.min(...selected.map(branch => required(branch.points[1], 'multiple-birth endpoint').y)) - origin.y) * fraction;
      const endpoints = selected.map(branch => ({
        x: origin.x + (required(branch.points[1], 'multiple-birth endpoint').x - origin.x) * (barY - origin.y) / (required(branch.points[1], 'multiple-birth endpoint').y - origin.y), y: barY,
      })).sort((a, b) => a.x - b.x);
      const excluded = branches.filter(branch => !ids.includes(branch.childId)).map(branch => origin.x
        + (required(branch.points[1], 'multiple-birth endpoint').x - origin.x) * (barY - origin.y) / (required(branch.points[1], 'multiple-birth endpoint').y - origin.y))
        .filter(x => x > required(endpoints[0], 'first connector endpoint').x && x < required(endpoints.at(-1), 'last connector endpoint').x).sort((a, b) => a - b);
      const segments = [];
      let from = required(endpoints[0], 'first connector endpoint').x;
      for (const crossing of excluded) {
        if (crossing - 6 > from) segments.push([{ x: from, y: barY }, { x: crossing - 6, y: barY }]);
        from = Math.max(from, crossing + 6);
      }
      if (from < required(endpoints.at(-1), 'last connector endpoint').x) segments.push([{ x: from, y: barY }, required(endpoints.at(-1), 'last connector endpoint')]);
      return { memberIds: ids, points: endpoints, segments };
    });
    const signature = /** @param {string} id */ id => required(parents.get(id), 'multiple-birth parents').filter(relation => relation.kind === 'genetic' && !relation.hypothesisId)
      .map(relation => `${relation.parentId ?? `unknown:${relation.id}`}|${relation.unionId ?? ''}|${relation.certainty}`).sort().join(';');
    const firstSignature = signature(required(group.memberIds[0], 'first multiple-birth member'));
    const sharedGeneticParents = Boolean(firstSignature) && group.memberIds.every(id => signature(id) === firstSignature);
    return { ...group, rank, origin, branches, connectors, sharedGeneticParents };
  });
  const birthByChild = new Map(multipleBirthGeometry.flatMap(group => group.memberIds.map(id => [id, group])));
  const unionById = new Map(unionGeometry.map(union => [union.id, union]));
  const laneNumbers = new Map(rows.map(row => [row.rank, 0]));
  const familyGeometry = [];
  for (const family of families.values()) {
    const row = required(rows[family.rank], 'family row');
    const lane = required(laneNumbers.get(family.rank), 'family lane'); laneNumbers.set(family.rank, lane + 1);
    const busY = row.busTop + lane * 18;
    const union = required(unionById.get(family.unionId), 'family union');
    const junction = required(union.junction, 'family junction');
    const parentRank = required(byId.get(required(union.memberIds[0], 'union parent')), 'parent node').rank;
    const parentRow = required(rows[parentRank], 'parent row');
    const childNodes = family.children.map(id => required(byId.get(id), 'family child'));
    const far = required(childNodes[0], 'first family child').rank > parentRank + 1;
    const routeX = far ? width - 24 - crossEdges.findIndex(edge => edge.childId === family.children[0]) * 18 : junction.x;
    const stem = far ? [junction, { x: junction.x, y: parentRow.bottom + 16 },
      { x: routeX, y: parentRow.bottom + 16 }, { x: routeX, y: busY }]
      : [junction, { x: routeX, y: busY }];
    const xs = [...childNodes.map(node => { const birth = birthByChild.get(node.id); return birth?.sharedGeneticParents ? birth.origin.x : node.x; }), routeX];
    familyGeometry.push({ ...family, busY, stem, bus: [{ x: Math.min(...xs), y: busY }, { x: Math.max(...xs), y: busY }] });
  }
  const familyLookup = new Map(familyGeometry.map(family => [family.id, family]));
  const parentageGeometry = [];
  for (const relation of document.parentages) {
    const child = required(byId.get(relation.childId), 'parentage child');
    const familyId = familyByChild.get(relation.childId);
    const family = relation.kind === 'genetic' && !relation.hypothesisId && familyId !== undefined ? familyLookup.get(familyId) : undefined;
    const birth = birthByChild.get(relation.childId);
    const sharedBirth = birth?.sharedGeneticParents && relation.kind === 'genetic' && !relation.hypothesisId;
    const target = sharedBirth ? birth.origin : { x: child.x, y: child.y - RADIUS };
    let points; let origin; let unknownLabel = null; let hypothesisLabel = null;
    if (family) {
      points = [{ x: target.x, y: family.busY }, target]; origin = 'union';
    } else {
      const row = required(rows[child.rank], 'child row');
      const lane = required(laneNumbers.get(child.rank), 'child lane'); laneNumbers.set(child.rank, lane + 1);
      const busY = row.busTop + lane * 18;
      if (relation.hypothesisId) hypothesisLabel = { x: target.x + 8, y: busY - 4,
        text: `?${required(document.parentageHypotheses, 'parentage hypotheses').findIndex(item => item.id === relation.hypothesisId) + 1}` };
      if (relation.parentId === null) {
        const slotIndex = required(parents.get(child.id), 'child parentages').filter(item => item.parentId === null).findIndex(item => item.id === relation.id);
        const x = child.x + (slotIndex % 2 ? 60 : -60);
        points = [{ x, y: busY }, { x: target.x, y: busY }, target];
        origin = 'unknown-slot'; unknownLabel = { x, y: busY - 5, text: `? ${relation.id}` };
      } else {
        const parent = required(byId.get(relation.parentId), 'parentage parent');
        const far = child.rank !== parent.rank + 1;
        const localChannel = parent.box.x + NODE_WIDTH + 24;
        const channel = far ? width - 24 - crossEdges.findIndex(item => item.id === relation.id) * 18 : localChannel;
        const departure = { x: parent.x + 30, y: parent.y + 32 };
        const start = glyphBoundary(parent, departure);
        points = [start, departure, { x: localChannel, y: departure.y }];
        if (far) points.push({ x: localChannel, y: required(rows[parent.rank], 'parent row').bottom + 16 }, { x: channel, y: required(rows[parent.rank], 'parent row').bottom + 16 });
        points.push({ x: channel, y: busY }, { x: target.x, y: busY }, target); origin = 'person';
      }
    }
    parentageGeometry.push({ id: relation.id, parentId: relation.parentId, childId: relation.childId, certainty: relation.certainty,
      kind: relation.kind, contribution: relation.contribution ?? null, donor: relation.donor ?? null, hypothesisId: relation.hypothesisId ?? null,
      multipleBirthId: sharedBirth ? birth.id : null,
      origin, originUnionId: family?.unionId ?? null, points, unknownLabel, hypothesisLabel });
  }
  const readingRows = pedigreeReadingRows(document);
  const readingLines = readingRows.map(text => wrap(text, textWidth));
  const readingHeading = wrap('Source declarations and relationships', textWidth);
  const detailsTop = y + 32;
  const height = detailsTop + readingHeading.length * lineHeight + 20
    + readingLines.reduce((sum, lines) => sum + lines.length * lineHeight + 9, 0) + 24;
  return { width, height, textWidth, header, legend, nodes, unions: unionGeometry, families: familyGeometry, parentages: parentageGeometry, multipleBirths: multipleBirthGeometry,
    rows: rows.map(row => ({ rank: row.rank, top: row.top, bottom: row.bottom, personIds: row.persons.map(person => person.id) })), readingRows, detailsTop,
    headerLines, legendLines, readingLines, readingHeading, topBaseline, labelOffset,
    ...(typography ? { typography: { font: typography.font, lineHeight, ascent: typography.ascent, descent: typography.descent } } : {}) };
}
