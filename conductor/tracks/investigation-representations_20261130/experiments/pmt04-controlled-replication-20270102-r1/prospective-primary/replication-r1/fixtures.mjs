// Reconstructed from retained PM-T04 tool history for a separately reviewed
// replication. These are new fixture bytes, not recovered execution evidence.
import assert from 'node:assert/strict';

export const STRATA = ['wide', 'deep', 'multiple-unions', 'consanguineous', 'mixed'];
export function fixture(topology, count) {
  assert.ok(STRATA.includes(topology)); assert.ok(Number.isInteger(count) && count >= 10);
  const refs = () => ['S'];
  const persons = Array.from({ length: count }, (_, n) => ({ id: 'P' + n,
    label: `[Synthetic ${topology === 'mixed' ? 'Māori Ω 中文 é ' : ''}${n}]`,
    displaySymbol: ['diamond', 'circle', 'square'][n % 3], sourceRefs: refs() }));
  const document = { schemaVersion: '0.3.0', kind: 'pedigree',
    notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic',
    id: `PMT04_${topology.replaceAll('-', '_')}_${count}`, title: '[Synthetic resource family]',
    sources: [{ id: 'S', label: '[Original synthetic source]', kind: 'synthetic-fixture' }],
    persons, unions: [], parentages: [] };
  const statements = ['pedigree-beta', 'data synthetic', `id ${document.id}`,
    `title ${JSON.stringify(document.title)}`, 'source S "[Original synthetic source]"',
    ...persons.map(p => `person ${p.id} ${JSON.stringify(p.label)} symbol=${p.displaySymbol} source=S`)];
  const edge = (a, b, kind = 'genetic', extra = {}) => {
    const id = `E${document.parentages.length}`;
    document.parentages.push({ id, parentId: `P${a}`, childId: `P${b}`, kind,
      certainty: 'reported', ...extra, sourceRefs: refs() });
    const keys = { unionId: 'union' };
    statements.push(`parent ${id} P${a} -> P${b} kind=${kind} certainty=reported ${Object.entries(extra).map(([k, v]) => `${keys[k] ?? k}=${v}`).join(' ')} source=S`);
    return id;
  };
  const pair = (a, b, children, consanguineous = false) => {
    const id = `U${document.unions.length}`;
    document.unions.push({ id, memberIds: [`P${a}`, `P${b}`], certainty: 'reported', sourceRefs: refs(),
      ...(consanguineous ? { consanguinity: { status: 'present', sourceRefs: refs() } } : {}) });
    statements.push(`union ${id} P${a} P${b} certainty=reported ${consanguineous ? 'consanguinity=present ' : ''}source=S`);
    for (const child of children) {
      edge(a, child, 'genetic', { role: 'paternal', unionId: id });
      edge(b, child, 'genetic', { role: 'maternal', unionId: id });
    }
  };
  if (topology === 'wide') pair(0, 1, Array.from({ length: count - 2 }, (_, i) => i + 2));
  if (topology === 'deep') for (let i = 1; i < count; i++) edge(i - 1, i, 'genetic', { role: 'paternal' });
  if (topology === 'multiple-unions') {
    for (let i = 1; i + 1 < count; i += 2) pair(0, i, [i + 1]);
    if (count % 2 === 0) edge(0, count - 1, 'genetic', { role: 'paternal' });
  }
  if (topology === 'consanguineous') {
    let end = 0;
    for (let b = 0; b + 8 < count; b += 9) {
      pair(b, b + 1, [b + 2, b + 3]); pair(b + 2, b + 4, [b + 6]);
      pair(b + 3, b + 5, [b + 7]); pair(b + 6, b + 7, [b + 8], true);
      if (b) edge(b - 1, b, 'genetic', { role: 'paternal' });
      end = b + 9;
    }
    for (let i = end; i < count; i++) edge(i - 1, i, 'genetic', { role: 'paternal' });
  }
  if (topology === 'mixed') {
    document.conditions = [{ id: 'C', label: '[Condition]', sourceRefs: refs() }];
    document.shadingConditions = ['C']; document.reproductiveEvents = [];
    statements.push('condition C "[Condition]" source=S', 'shadeConditions C');
    for (let b = 0; b + 4 < count; b += 5) {
      const child = persons[b + 4]; const batch = b / 5;
      const p0 = edge(b, b + 4, 'genetic', { role: 'paternal', contribution: 'sperm', donor: true });
      const p1 = edge(b + 1, b + 4, 'genetic', { role: 'maternal', contribution: 'oocyte', donor: false });
      const pg = edge(b + 2, b + 4, 'gestational', { gestationalRole: 'carrier' });
      const social = ['social', 'adoptive', 'foster'][batch % 3]; edge(b + 3, b + 4, social);
      if (social === 'adoptive') {
        child.adoption = { status: 'adopted-in', sourceRefs: refs() };
        statements.push(`adoption ${child.id} status=adopted-in source=S`);
      }
      child.gender = { status: 'unknown', sourceRefs: refs() };
      child.sexAssignedAtBirth = { status: 'not-recorded', sourceRefs: refs() };
      child.findings = [{ id: `F${batch}`, label: '[Reported finding]', status: 'uncertain', conditionId: 'C', sourceRefs: refs() }];
      child.molecularResults = [{ id: `M${batch}`, label: '[Literal molecular report]', status: 'reported',
        gene: 'SYNTHETIC1', variant: 'c.1A>G', zygosity: 'heterozygous', sourceRefs: refs() }];
      const id = `IVF${batch}`;
      document.reproductiveEvents.push({ id, label: '[Supplied IVF]', method: 'ivf', childIds: [child.id],
        parentageIds: [p0, p1, pg], sourceRefs: refs() });
      statements.push(`gender ${child.id} unknown source=S`, `sexAssignedAtBirth ${child.id} not-recorded source=S`,
        `finding F${batch} ${child.id} "[Reported finding]" status=uncertain condition=C source=S`,
        `molecular M${batch} ${child.id} "[Literal molecular report]" status=reported gene="SYNTHETIC1" variant="c.1A>G" zygosity="heterozygous" source=S`,
        `reproduction ${id} "[Supplied IVF]" method=ivf children=${child.id} parentages=${p0},${p1},${pg} source=S`);
    }
  }
  return { document, source: statements.join('\n') + '\n' };
}

// Padding isolates admission guards, not a megabyte of clinical content.
export function padComments(source, target, unit = 'utf16', character = 'x') {
  const size = text => unit === 'bytes' ? Buffer.byteLength(text) : text.length;
  assert.ok(size(source) <= target);
  while (target - size(source) >= 4 + size(character)) {
    const count = Math.min(7900, Math.floor((target - size(source) - 4) / size(character)));
    source += '%% ' + character.repeat(count) + '\n';
  }
  source += ' '.repeat(target - size(source));
  assert.equal(size(source), target); return source;
}

export function boundaryFixture(name) {
  const base = fixture('wide', 10);
  if (name.startsWith('persons-')) return fixture('wide', Number(name.split('-')[1]));
  if (name.startsWith('parentages-')) {
    const count = Number(name.split('-')[1]); const item = fixture('wide', 200);
    while (item.document.parentages.length < count) {
      const n = item.document.parentages.length; const child = n - 396 + 2;
      item.document.parentages.push({ id: `EX${n}`, parentId: 'P0', childId: `P${child}`, kind: 'social', certainty: 'reported', sourceRefs: ['S'] });
      item.source += `parent EX${n} P0 -> P${child} kind=social certainty=reported source=S\n`;
    }
    return item;
  }
  if (name.startsWith('native-chars-') || name.startsWith('parser-chars-')) {
    base.source = padComments(base.source, Number(name.split('-').at(-1))); return base;
  }
  if (name.startsWith('standalone-bytes-')) {
    base.source = padComments(base.source, Number(name.split('-').at(-1)), 'bytes', '界'); return base;
  }
  if (name.startsWith('json-bytes-')) {
    const target = Number(name.split('-').at(-1)); base.document.persons[0].label = '[Synthetic Ω 界]';
    const text = JSON.stringify(base.document); base.encodedJson = text + ' '.repeat(target - Buffer.byteLength(text)); return base;
  }
  if (name.startsWith('parser-line-')) {
    base.source += '%%' + 'x'.repeat(Number(name.split('-').at(-1)) - 2); return base;
  }
  if (name.startsWith('parser-lines-')) {
    base.source += '\n'.repeat(Number(name.split('-').at(-1)) - base.source.split('\n').length); return base;
  }
  throw new Error(`Unknown frozen boundary ${name}`);
}

export function assertFixtureControl() {
  assert.deepEqual(STRATA.map(s => [s, fixture(s, 10).document.parentages.length]),
    [['wide', 16], ['deep', 9], ['multiple-unions', 9], ['consanguineous', 11], ['mixed', 8]]);
  const related = fixture('consanguineous', 10).document;
  assert.deepEqual(related.unions.at(-1).memberIds, ['P6', 'P7']);
  assert.equal(related.unions.at(-1).consanguinity.status, 'present');
  const mixed = fixture('mixed', 15).document;
  assert.deepEqual(mixed.parentages.filter(x => x.parentId === 'P13').map(x => x.kind), ['foster']);
  assert.deepEqual(mixed.reproductiveEvents[0].parentageIds, ['E0', 'E1', 'E2']);
  for (const [name, size] of [['native-chars-50000', 50000], ['parser-chars-100000', 100000]]) assert.equal(boundaryFixture(name).source.length, size);
  assert.equal(Buffer.byteLength(boundaryFixture('standalone-bytes-262144').source), 262144);
  assert.ok(boundaryFixture('standalone-bytes-262144').source.length < 100000);
  assert.equal(Buffer.byteLength(boundaryFixture('json-bytes-1048576').encodedJson), 1048576);
  assert.equal(boundaryFixture('parser-lines-1200').source.split('\n').length, 1200);
}
