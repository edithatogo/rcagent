import { validatePedigree } from './pedigree.mjs';
import { additionalLegend, additionalPersonLines, additionalReadingRows, personSymbol, selectedConditions } from './annotations.mjs';

export const PEDIGREE_FONT_SIZE = 14;
export const PEDIGREE_LINE_HEIGHT = 20;
const NODE_WIDTH = 200;
const GAP = 80;
const RADIUS = 18;

/** Conservative monospace wrapping, not a browser measurement. */
export function wrapPedigreeText(value, width) {
  const columns = Math.max(4, Math.floor(width / 9));
  const result = [];
  const cellWidth = character => /\p{Mark}/u.test(character) ? 0
    : character.codePointAt(0) >= 0x1100 ? 2 : character === '\t' ? 4 : 1;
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

export function selectedFindingStatus(document, person) {
  if (!document.shadingFinding) return 'not-selected';
  return person.findings?.find(finding => finding.label === document.shadingFinding)?.status ?? 'not-recorded';
}

function personLines(document, person, parentages) {
  const lines = [person.id, ...wrapPedigreeText(person.label, NODE_WIDTH)];
  if (document.shadingFinding) lines.push(`Finding: ${selectedFindingStatus(document, person)}`);
  if (parentages.length) lines.push(person.birthOrder === undefined ? 'Birth order not supplied' : `Birth order: ${person.birthOrder}`);
  for (const relation of parentages) {
    if (relation.parentId === null) lines.push(...wrapPedigreeText(`Unidentified parent: ${relation.id}`, NODE_WIDTH));
    if (relation.certainty !== 'reported') lines.push(...wrapPedigreeText(`${relation.id}: ${relation.certainty}`, NODE_WIDTH));
  }
  if (person.lifeStatus === 'unknown' || person.lifeStatus === 'not-recorded') lines.push(`Life: ${person.lifeStatus}`);
  lines.push(...additionalPersonLines(document, person, parentages));
  return lines.flatMap(line => wrapPedigreeText(line, NODE_WIDTH));
}

function observation(value) {
  return value ? `${value.status}${value.value === undefined ? '' : ` (${value.value})`}; sources ${value.sourceRefs.join(', ')}` : 'not recorded';
}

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

function generationMap(document) {
  const components = new Map(document.persons.map(person => [person.id, person.id]));
  const edges = document.parentages.filter(relation => relation.parentId !== null && !relation.hypothesisId);
  const root = id => components.get(id);
  const rankComponents = () => {
    const ids = [...new Set(components.values())];
    const children = new Map(ids.map(id => [id, new Set()]));
    const indegree = new Map(ids.map(id => [id, 0]));
    for (const edge of edges) {
      const from = root(edge.parentId); const to = root(edge.childId);
      if (from === to) return null;
      if (!children.get(from).has(to)) { children.get(from).add(to); indegree.set(to, indegree.get(to) + 1); }
    }
    const queue = ids.filter(id => indegree.get(id) === 0);
    const ranks = new Map(ids.map(id => [id, 0]));
    for (let i = 0; i < queue.length; i += 1) {
      for (const child of children.get(queue[i])) {
        ranks.set(child, Math.max(ranks.get(child), ranks.get(queue[i]) + 1));
        indegree.set(child, indegree.get(child) - 1);
        if (indegree.get(child) === 0) queue.push(child);
      }
    }
    return queue.length === ids.length ? ranks : null;
  };
  // Align partners only when that cannot collapse an ancestry edge/cycle.
  // Intergenerational unions retain distinct rows and an explicitly routed line.
  const align = (first, second) => {
    const [left, right] = [root(first), root(second)];
    if (left === right) return;
    const moved = [...components].filter(([, value]) => value === right).map(([id]) => id);
    for (const id of moved) components.set(id, left);
    if (!rankComponents()) for (const id of moved) components.set(id, right);
  };
  for (const siblings of completeSibships(document).groups.values()) {
    for (const sibling of siblings.slice(1)) align(siblings[0].id, sibling.id);
  }
  for (const group of document.multipleBirths ?? []) {
    for (const member of group.memberIds.slice(1)) align(group.memberIds[0], member);
  }
  for (const union of document.unions) align(...union.memberIds);
  const ranks = rankComponents();
  return { ranks: new Map(document.persons.map(person => [person.id, ranks.get(root(person.id))])), components };
}

function completeSibships(document) {
  const parents = new Map(document.persons.map(person => [person.id, []]));
  for (const relation of document.parentages) parents.get(relation.childId).push(relation);
  const groups = new Map();
  for (const person of document.persons) {
    const relations = parents.get(person.id).filter(relation => relation.kind === 'genetic' && !relation.hypothesisId);
    if (relations.length >= 2 && !relations.some(relation => relation.parentId === null)) {
      const key = `genetic|${relations.map(relation => relation.parentId).sort().join('|')}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(person);
    }
    const adopted = parents.get(person.id).filter(relation => relation.kind === 'adoptive' && !relation.hypothesisId);
    if (adopted.length && adopted.every(relation => relation.parentId !== null && relation.certainty === 'reported')) {
      const key = `adoptive|${adopted.map(relation => relation.parentId).sort().join('|')}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(person);
    }
  }
  return { parents, groups };
}

function orderRow(people, groups, preference) {
  const ids = new Set(people.map(person => person.id));
  const before = new Map(people.map(person => [person.id, new Set()]));
  const incoming = new Map(people.map(person => [person.id, 0]));
  for (const members of groups.values()) {
    const ordered = members.filter(person => ids.has(person.id) && person.birthOrder !== undefined).sort((a, b) => a.birthOrder - b.birthOrder);
    for (let i = 1; i < ordered.length; i += 1) {
      const previous = ordered[i - 1].id; const next = ordered[i].id;
      if (!before.get(previous).has(next)) { before.get(previous).add(next); incoming.set(next, incoming.get(next) + 1); }
    }
  }
  const byId = new Map(people.map(person => [person.id, person]));
  const ready = people.filter(person => incoming.get(person.id) === 0);
  const result = [];
  while (ready.length) {
    ready.sort((a, b) => preference.get(a.id) - preference.get(b.id));
    const person = ready.shift(); result.push(person);
    for (const id of before.get(person.id)) {
      incoming.set(id, incoming.get(id) - 1);
      if (incoming.get(id) === 0) ready.push(byId.get(id));
    }
  }
  if (result.length !== people.length) throw new Error('Conflicting pedigree birth-order constraints.');
  return result;
}

/** Exact geometric attachment to the supplied glyph. */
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

/** A deterministic bounded pedigree layout; never infers a relationship. */
export function layoutPedigree(document, { admission } = {}) {
  const validation = validatePedigree(document, { admission, operation: 'layout' });
  if (!validation.valid) {
    const error = new Error(`Invalid pedigree: ${validation.diagnostics.map(item => `${item.path}: ${item.code}`).join('; ')}`);
    error.diagnostics = validation.diagnostics; throw error;
  }
  if (JSON.stringify(document).length > 1_048_576) throw new RangeError('Pedigree rendering is limited to 1,048,576 UTF-16 code units of decoded JSON.');
  const { ranks, components } = generationMap(document);
  const { parents, groups } = completeSibships(document);
  const count = Math.max(...ranks.values()) + 1;
  const rows = Array.from({ length: count }, (_, rank) => ({ rank, persons: document.persons.filter(person => ranks.get(person.id) === rank) }));
  const unionsById = new Map(document.unions.map(union => [union.id, union]));
  const familyByChild = new Map();
  const families = new Map();
  for (const [childId, suppliedRelations] of parents) {
    const relations = suppliedRelations.filter(relation => relation.kind === 'genetic' && !relation.hypothesisId);
    const unionId = relations[0]?.unionId;
    const union = unionsById.get(unionId);
    if (relations.length !== 2 || !union || relations.some(relation => relation.parentId === null || relation.unionId !== unionId || relation.hypothesisId || relation.kind !== 'genetic')
      || !union.memberIds.every(id => relations.some(relation => relation.parentId === id))
      || ranks.get(union.memberIds[0]) !== ranks.get(union.memberIds[1])) continue;
    const key = `${unionId}|${ranks.get(childId)}`;
    if (!families.has(key)) families.set(key, { id: key, unionId, children: [], rank: ranks.get(childId) });
    families.get(key).children.push(childId); familyByChild.set(childId, key);
  }
  const crossUnions = document.unions.filter(union => ranks.get(union.memberIds[0]) !== ranks.get(union.memberIds[1]));
  const crossEdges = document.parentages.filter(relation => relation.parentId !== null && ranks.get(relation.childId) !== ranks.get(relation.parentId) + 1);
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
  let y = 32 + [...header, ...legend].reduce((sum, text) => sum + wrapPedigreeText(text, textWidth).length * PEDIGREE_LINE_HEIGHT + 10, 0) + 24;
  const nodes = []; const byId = new Map();
  const originalOrder = new Map(document.persons.map((person, index) => [person.id, index]));
  for (const row of rows) {
    const incomingCount = [...families.values()].filter(family => family.rank === row.rank).length
      + document.parentages.filter(relation => ranks.get(relation.childId) === row.rank
        && (!familyByChild.has(relation.childId) || relation.kind !== 'genetic' || relation.hypothesisId)).length;
    const rowUnions = document.unions.filter(union => union.memberIds.every(id => ranks.get(id) === row.rank));
    const preference = new Map();
    const componentMean = new Map();
    for (const person of row.persons) {
      const stated = parents.get(person.id).filter(relation => !relation.hypothesisId);
      const adopted = stated.filter(relation => relation.kind === 'adoptive');
      const values = (adopted.length ? adopted : stated).map(relation => byId.get(relation.parentId)?.x).filter(value => value !== undefined);
      const key = components.get(person.id);
      if (!componentMean.has(key)) componentMean.set(key, []);
      componentMean.get(key).push(...values);
    }
    const sortedComponents = [...componentMean].sort(([a, av], [b, bv]) => {
      const mean = (values, fallback) => values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : originalOrder.get(fallback) * (NODE_WIDTH + GAP);
      return mean(av, a) - mean(bv, b) || originalOrder.get(a) - originalOrder.get(b);
    }).map(([key]) => key);
    for (const person of row.persons) preference.set(person.id, sortedComponents.indexOf(components.get(person.id)) * 1000 + originalOrder.get(person.id));
    row.persons = orderRow(row.persons, groups, preference);
    row.busTop = y + 12;
    const crossingCount = crossUnions.filter(union => union.memberIds.some(id => ranks.get(id) === row.rank)).length;
    const multipleBirthRoom = (document.multipleBirths ?? []).some(group => group.memberIds.some(id => ranks.get(id) === row.rank)) ? 100 : 0;
    row.top = y + incomingCount * 18 + (rowUnions.length + crossingCount) * 18 + 56 + multipleBirthRoom;
    row.bottom = row.top;
    const anchors = row.persons.map((person, column) => {
      const stated = parents.get(person.id).filter(relation => !relation.hypothesisId && relation.certainty === 'reported' && relation.parentId !== null);
      const adopted = stated.filter(relation => relation.kind === 'adoptive');
      const gestation = person.reproductiveOutcome ? stated.filter(relation => relation.kind === 'gestational') : [];
      const selected = gestation.length ? gestation : adopted.length ? adopted : stated.filter(relation => relation.kind === 'genetic');
      const values = selected.map(relation => byId.get(relation.parentId)?.x).filter(value => value !== undefined);
      return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : left + NODE_WIDTH / 2 + column * (NODE_WIDTH + GAP);
    });
    const positions = [];
    for (let start = 0; start < anchors.length;) {
      let end = start + 1;
      while (end < anchors.length && Math.abs(anchors[end] - anchors[start]) < 0.01) end += 1;
      const desired = anchors[start] - (end - start - 1) * (NODE_WIDTH + GAP) / 2;
      const first = Math.max(64 + NODE_WIDTH / 2, desired, positions.length ? positions.at(-1) + NODE_WIDTH + GAP : 0);
      for (let i = start; i < end; i += 1) positions.push(first + (i - start) * (NODE_WIDTH + GAP));
      start = end;
    }
    row.persons.forEach((person, column) => {
      const lines = personLines(document, person, parents.get(person.id));
      const x = positions[column];
      const node = { id: person.id, x, y: row.top + RADIUS, radius: RADIUS, width: NODE_WIDTH,
        height: 70 + lines.length * PEDIGREE_LINE_HEIGHT, rank: row.rank, symbol: personSymbol(person), lines,
        birthOrder: person.birthOrder ?? null, findingStatus: selectedFindingStatus(document, person),
        conditions: selectedConditions(document, person),
        box: { x: x - NODE_WIDTH / 2, y: row.top, width: NODE_WIDTH, height: 70 + lines.length * PEDIGREE_LINE_HEIGHT } };
      nodes.push(node); byId.set(person.id, node); row.bottom = Math.max(row.bottom, row.top + node.height);
    });
    y = row.bottom + 40;
  }
  width = Math.max(width, ...nodes.map(node => node.box.x + node.box.width + 64 + crossEdges.length * 18));
  const unionGeometry = [];
  for (const union of document.unions) {
    const [first, second] = union.memberIds.map(id => byId.get(id));
    const [a, b] = first.x <= second.x ? [first, second] : [second, first];
    let points; let junction;
    if (first.rank !== second.rank) {
      const lane = 32 + crossUnions.findIndex(item => item.id === union.id) * 18;
      const above = node => {
        const rowUnions = document.unions.filter(item => item.memberIds.every(id => ranks.get(id) === node.rank)).length;
        const localIndex = crossUnions.filter(item => item.memberIds.some(id => ranks.get(id) === node.rank)).findIndex(item => item.id === union.id);
        return rows[node.rank].top - 18 * (rowUnions + localIndex + 1);
      };
      const from = { x: first.x - 28, y: first.y - 30 }; const to = { x: second.x - 28, y: second.y - 30 };
      points = [glyphBoundary(first, from), from, { x: from.x, y: above(first) }, { x: lane, y: above(first) },
        { x: lane, y: above(second) }, { x: to.x, y: above(second) }, to, glyphBoundary(second, to)];
      junction = null;
    } else if (Math.abs(a.x - b.x) <= NODE_WIDTH + GAP + 1) {
      points = [glyphBoundary(a, b), glyphBoundary(b, a)];
      junction = { x: (a.x + b.x) / 2, y: a.y };
    } else {
      const row = rows[a.rank];
      const index = document.unions.filter(item => item.memberIds.every(id => ranks.get(id) === a.rank)).findIndex(item => item.id === union.id);
      const lane = row.top - 18 * (index + 1);
      points = [glyphBoundary(a, { x: a.x + RADIUS, y: a.y }), { x: a.x + RADIUS, y: lane }, { x: b.x - RADIUS, y: lane }, glyphBoundary(b, { x: b.x - RADIUS, y: b.y })];
      const gaps = row.persons.map(person => byId.get(person.id)).filter(node => node.x >= a.x && node.x < b.x).map(node => node.x + (NODE_WIDTH + GAP) / 2);
      const middle = (a.x + b.x) / 2;
      junction = { x: gaps.sort((x, z) => Math.abs(x - middle) - Math.abs(z - middle))[0], y: lane };
    }
    unionGeometry.push({ id: union.id, memberIds: [...union.memberIds], certainty: union.certainty, consanguinity: union.consanguinity?.status ?? 'not-recorded',
      termination: union.termination ?? null, reproductiveStatus: union.reproductiveStatus ?? null, points, junction });
  }
  const multipleBirthGeometry = (document.multipleBirths ?? []).map(group => {
    const members = group.memberIds.map(id => byId.get(id));
    const rank = members[0].rank;
    if (members.some(node => node.rank !== rank)) throw new Error(`Multiple birth ${group.id} has incompatible generation constraints.`);
    const origin = { x: members.reduce((sum, node) => sum + node.x, 0) / members.length, y: rows[rank].top - 88 };
    const branches = members.map(node => ({ childId: node.id, points: [origin, glyphBoundary(node, origin)] }));
    const subgroups = group.zygosity === 'monozygotic' ? [group.memberIds] : group.monozygoticSubgroups ?? [];
    const connectors = subgroups.map((ids, index) => {
      const fraction = 0.35 + index / (subgroups.length + 1) * 0.3;
      const selected = branches.filter(branch => ids.includes(branch.childId));
      const barY = origin.y + (Math.min(...selected.map(branch => branch.points[1].y)) - origin.y) * fraction;
      const endpoints = selected.map(branch => ({
        x: origin.x + (branch.points[1].x - origin.x) * (barY - origin.y) / (branch.points[1].y - origin.y), y: barY,
      })).sort((a, b) => a.x - b.x);
      const excluded = branches.filter(branch => !ids.includes(branch.childId)).map(branch => origin.x
        + (branch.points[1].x - origin.x) * (barY - origin.y) / (branch.points[1].y - origin.y))
        .filter(x => x > endpoints[0].x && x < endpoints.at(-1).x).sort((a, b) => a - b);
      const segments = [];
      let from = endpoints[0].x;
      for (const crossing of excluded) {
        if (crossing - 6 > from) segments.push([{ x: from, y: barY }, { x: crossing - 6, y: barY }]);
        from = Math.max(from, crossing + 6);
      }
      if (from < endpoints.at(-1).x) segments.push([{ x: from, y: barY }, endpoints.at(-1)]);
      return { memberIds: ids, points: endpoints, segments };
    });
    const signature = id => parents.get(id).filter(relation => relation.kind === 'genetic' && !relation.hypothesisId)
      .map(relation => `${relation.parentId ?? `unknown:${relation.id}`}|${relation.unionId ?? ''}|${relation.certainty}`).sort().join(';');
    const firstSignature = signature(group.memberIds[0]);
    const sharedGeneticParents = Boolean(firstSignature) && group.memberIds.every(id => signature(id) === firstSignature);
    return { ...group, rank, origin, branches, connectors, sharedGeneticParents };
  });
  const birthByChild = new Map(multipleBirthGeometry.flatMap(group => group.memberIds.map(id => [id, group])));
  const unionById = new Map(unionGeometry.map(union => [union.id, union]));
  const laneNumbers = new Map(rows.map(row => [row.rank, 0]));
  const familyGeometry = [];
  for (const family of families.values()) {
    const row = rows[family.rank];
    const lane = laneNumbers.get(family.rank); laneNumbers.set(family.rank, lane + 1);
    const busY = row.busTop + lane * 18;
    const union = unionById.get(family.unionId);
    const childNodes = family.children.map(id => byId.get(id));
    const far = childNodes[0].rank > byId.get(union.memberIds[0]).rank + 1;
    const routeX = far ? width - 24 - crossEdges.findIndex(edge => edge.childId === family.children[0]) * 18 : union.junction.x;
    const stem = far ? [union.junction, { x: union.junction.x, y: rows[byId.get(union.memberIds[0]).rank].bottom + 16 },
      { x: routeX, y: rows[byId.get(union.memberIds[0]).rank].bottom + 16 }, { x: routeX, y: busY }]
      : [union.junction, { x: routeX, y: busY }];
    const xs = [...childNodes.map(node => birthByChild.get(node.id)?.sharedGeneticParents ? birthByChild.get(node.id).origin.x : node.x), routeX];
    familyGeometry.push({ ...family, busY, stem, bus: [{ x: Math.min(...xs), y: busY }, { x: Math.max(...xs), y: busY }] });
  }
  const familyLookup = new Map(familyGeometry.map(family => [family.id, family]));
  const parentageGeometry = [];
  for (const relation of document.parentages) {
    const child = byId.get(relation.childId);
    const family = relation.kind === 'genetic' && !relation.hypothesisId ? familyLookup.get(familyByChild.get(relation.childId)) : undefined;
    const birth = birthByChild.get(relation.childId);
    const sharedBirth = birth?.sharedGeneticParents && relation.kind === 'genetic' && !relation.hypothesisId;
    const target = sharedBirth ? birth.origin : { x: child.x, y: child.y - RADIUS };
    let points; let origin; let unknownLabel = null; let hypothesisLabel = null;
    if (family) {
      points = [{ x: target.x, y: family.busY }, target]; origin = 'union';
    } else {
      const row = rows[child.rank];
      const lane = laneNumbers.get(child.rank); laneNumbers.set(child.rank, lane + 1);
      const busY = row.busTop + lane * 18;
      if (relation.hypothesisId) hypothesisLabel = { x: target.x + 8, y: busY - 4,
        text: `?${document.parentageHypotheses.findIndex(item => item.id === relation.hypothesisId) + 1}` };
      if (relation.parentId === null) {
        const slotIndex = parents.get(child.id).filter(item => item.parentId === null).findIndex(item => item.id === relation.id);
        const x = child.x + (slotIndex % 2 ? 60 : -60);
        points = [{ x, y: busY }, { x: target.x, y: busY }, target];
        origin = 'unknown-slot'; unknownLabel = { x, y: busY - 5, text: `? ${relation.id}` };
      } else {
        const parent = byId.get(relation.parentId);
        const far = child.rank !== parent.rank + 1;
        const localChannel = parent.box.x + NODE_WIDTH + 24;
        const channel = far ? width - 24 - crossEdges.findIndex(item => item.id === relation.id) * 18 : localChannel;
        const departure = { x: parent.x + 30, y: parent.y + 32 };
        const start = glyphBoundary(parent, departure);
        points = [start, departure, { x: localChannel, y: departure.y }];
        if (far) points.push({ x: localChannel, y: rows[parent.rank].bottom + 16 }, { x: channel, y: rows[parent.rank].bottom + 16 });
        points.push({ x: channel, y: busY }, { x: target.x, y: busY }, target); origin = 'person';
      }
    }
    parentageGeometry.push({ id: relation.id, parentId: relation.parentId, childId: relation.childId, certainty: relation.certainty,
      kind: relation.kind, contribution: relation.contribution ?? null, donor: relation.donor ?? null, hypothesisId: relation.hypothesisId ?? null,
      multipleBirthId: sharedBirth ? birth.id : null,
      origin, originUnionId: origin === 'union' ? family.unionId : null, points, unknownLabel, hypothesisLabel });
  }
  const readingRows = pedigreeReadingRows(document);
  const detailsTop = y + 32;
  const height = detailsTop + 40 + readingRows.reduce((sum, text) => sum + wrapPedigreeText(text, textWidth).length * PEDIGREE_LINE_HEIGHT + 9, 0) + 24;
  return { width, height, textWidth, header, legend, nodes, unions: unionGeometry, families: familyGeometry, parentages: parentageGeometry, multipleBirths: multipleBirthGeometry,
    rows: rows.map(row => ({ rank: row.rank, top: row.top, bottom: row.bottom, personIds: row.persons.map(person => person.id) })), readingRows, detailsTop };
}
