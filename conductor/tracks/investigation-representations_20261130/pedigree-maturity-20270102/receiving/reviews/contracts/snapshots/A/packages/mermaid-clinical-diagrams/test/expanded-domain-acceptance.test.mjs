import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { validatePedigree, layoutPedigree, renderPedigree } from '../src/index.mjs';
import {
  EXPANDED_DOMAIN_CASES, extendedDocument, extendedPerson, extendedRelation,
} from './expanded-domain-cases.mjs';

const ids = (root, selector) => [...root.querySelectorAll(selector)].map(node => node.getAttribute('data-id'));
const find = (root, selector, id) => [...root.querySelectorAll(selector)].find(node => node.getAttribute('data-id') === id);
const fixture = id => EXPANDED_DOMAIN_CASES.find(item => item.id === id).document;
const pointList = element => {
  const values = [...element.getAttribute('d').matchAll(/-?\d+(?:\.\d+)?(?:e[+-]?\d+)?/giu)].map(([value]) => Number(value));
  return Array.from({ length: values.length / 2 }, (_, index) => ({ x: values[index * 2], y: values[index * 2 + 1] }));
};
function render(document, theme = 'default') {
  const dom = new JSDOM(renderPedigree(document, { id: 'expanded-' + document.id, theme }), { contentType: 'image/svg+xml' });
  return { dom, svg: dom.window.document.documentElement };
}
function withSvg(document, theme, examine) {
  const { dom, svg } = render(document, theme);
  try { examine(svg); } finally { dom.window.close(); }
}
function closeTo(actual, expected, message) {
  assert.ok(Math.abs(actual - expected) < 0.01, message + ': ' + actual + ' versus ' + expected);
}
function withinPolygon(point, polygon) {
  let positive = false; let negative = false;
  for (let index = 0; index < polygon.length; index += 1) {
    const a = polygon[index]; const b = polygon[(index + 1) % polygon.length];
    const cross = (b.x - a.x) * (point.y - a.y) - (b.y - a.y) * (point.x - a.x);
    if (cross > 0.01) positive = true;
    if (cross < -0.01) negative = true;
  }
  return !(positive && negative);
}
function pointOnSegment(point, start, end) {
  const length = Math.hypot(end.x - start.x, end.y - start.y);
  const area = Math.abs((point.x - start.x) * (end.y - start.y) - (point.y - start.y) * (end.x - start.x));
  const projection = (point.x - start.x) * (end.x - start.x) + (point.y - start.y) * (end.y - start.y);
  return area < 0.01 * length && projection >= -0.01 && projection <= length ** 2 + 0.01;
}
function properIntersection(a, b, c, d) {
  const cross = (u, v, w) => (v.x - u.x) * (w.y - u.y) - (v.y - u.y) * (w.x - u.x);
  return cross(a, b, c) * cross(a, b, d) < -0.01 && cross(c, d, a) * cross(c, d, b) < -0.01;
}

for (const item of EXPANDED_DOMAIN_CASES) {
  test('independent expanded contract retains supplied records: ' + item.id, () => {
    const before = JSON.stringify(item.document);
    assert.deepEqual(validatePedigree(item.document), { valid: true, diagnostics: [] });
    const layout = layoutPedigree(item.document);
    assert.deepEqual(layout.nodes.map(node => node.id).sort(), item.document.persons.map(person => person.id).sort());
    assert.deepEqual(layout.parentages.map(edge => edge.id).sort(), item.document.parentages.map(edge => edge.id).sort());
    for (const node of layout.nodes) {
      for (const number of [node.x, node.y, node.box.x, node.box.y, node.box.width, node.box.height]) assert.ok(Number.isFinite(number));
      assert.ok(node.box.x >= 0 && node.box.y >= 0);
      assert.ok(node.box.x + node.box.width <= layout.width);
      assert.ok(node.box.y + node.box.height <= layout.height);
    }
    for (let i = 0; i < layout.nodes.length; i += 1) for (let j = i + 1; j < layout.nodes.length; j += 1) {
      const a = layout.nodes[i].box; const b = layout.nodes[j].box;
      assert.equal(a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height,
        false, 'Extended person boxes must not overlap.');
    }
    assert.equal(JSON.stringify(item.document), before);
  });
  for (const theme of ['default', 'dark']) test('independent expanded SVG preserves identity and source / ' + theme + ' / ' + item.id, () => {
    const before = JSON.stringify(item.document);
    withSvg(item.document, theme, svg => {
      assert.deepEqual(ids(svg, '.pedigree-person').sort(), item.document.persons.map(person => person.id).sort());
      assert.deepEqual(ids(svg, '.pedigree-parentage').sort(), item.document.parentages.map(edge => edge.id).sort());
      assert.deepEqual(JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent).source, item.document);
      assert.equal(svg.getAttribute('role'), 'img');
      assert.ok(svg.querySelector('title').textContent);
      assert.ok(svg.querySelector('.pedigree-reading-alternative').textContent);
      assert.equal(svg.querySelector('image, foreignObject, a'), null);
    });
    assert.equal(JSON.stringify(item.document), before);
  });
}

test('each multiple birth retains its common origin and exact supplied zygosity', () => {
  const document = fixture('multiple-births');
  const layout = layoutPedigree(document);
  const counts = { MONO: 1, DI: 0, UNKNOWN: 0, MIXED: 1 };
  for (const group of layout.multipleBirths) {
    assert.equal(group.connectors.length, counts[group.id]);
    assert.deepEqual(group.branches.map(branch => branch.childId), group.memberIds);
    assert.equal(new Set(group.memberIds.map(id => layout.nodes.find(node => node.id === id).rank)).size, 1);
    for (const branch of group.branches) {
      assert.deepEqual(branch.points[0], group.origin);
      assert.ok(branch.points.at(-1).y > group.origin.y);
      const node = layout.nodes.find(person => person.id === branch.childId);
      const dx = Math.abs(branch.points.at(-1).x - node.x);
      const dy = Math.abs(branch.points.at(-1).y - node.y);
      closeTo(node.symbol === 'circle' ? Math.hypot(dx, dy) : dx + dy, 18, 'A twin branch meets its actual glyph boundary');
    }
  }
  for (const theme of ['default', 'dark']) withSvg(document, theme, svg => {
    assert.deepEqual(ids(svg, '.pedigree-multiple-birth').sort(), ['DI', 'MIXED', 'MONO', 'UNKNOWN']);
    for (const [id, expected] of Object.entries(counts)) {
      const group = find(svg, '.pedigree-multiple-birth', id);
      assert.equal(group.querySelectorAll('.pedigree-monozygotic-connector').length >= expected, true);
      if (!expected) assert.equal(group.querySelectorAll('.pedigree-monozygotic-connector').length, 0);
      assert.equal(group.querySelectorAll('.pedigree-zygosity-unknown').length, id === 'UNKNOWN' ? 1 : 0);
    }
  });
});

test('a monozygotic subgroup does not visibly join an excluded intervening sibling', () => {
  const layout = layoutPedigree(fixture('multiple-births'));
  const group = layout.multipleBirths.find(item => item.id === 'MIXED');
  const connector = group.connectors[0];
  assert.deepEqual(connector.memberIds, ['T1', 'T3']);
  const excluded = group.branches.find(branch => branch.childId === 'T2');
  const segments = connector.segments ?? [connector.points];
  for (const segment of segments) for (let index = 1; index < segment.length; index += 1) {
    assert.equal(properIntersection(segment[index - 1], segment[index], excluded.points[0], excluded.points[1]), false,
      'There must be a visible crossing gap at a non-monozygotic branch.');
  }
  const positions = Object.fromEntries(layout.nodes.map(node => [node.id, node.x]));
  assert.ok(positions.T1 < positions.T2 && positions.T2 < positions.T3, 'Supplied birth order survives subgroup routing.');
});

test('six monozygotic subgroups stay strictly inside their multiple-birth branches', () => {
  const names = Array.from({ length: 13 }, (_, index) => 'P' + index);
  const document = extendedDocument('MANY_SUBGROUPS', names.map(id => extendedPerson(id)), {
    multipleBirths: [{ id: 'MULTIPLE', memberIds: names, zygosity: 'mixed',
      monozygoticSubgroups: Array.from({ length: 6 }, (_, index) => names.slice(index * 2, index * 2 + 2)), sourceRefs: ['S'] }],
  });
  const group = layoutPedigree(document).multipleBirths[0];
  assert.equal(group.connectors.length, 6);
  for (const connector of group.connectors) for (const endpoint of [connector.points[0], connector.points.at(-1)]) {
    const branches = group.branches.filter(branch => connector.memberIds.includes(branch.childId));
    assert.ok(branches.some(branch => pointOnSegment(endpoint, branch.points[0], branch.points[1])));
    assert.ok(endpoint.y > group.origin.y && endpoint.y < Math.min(...branches.map(branch => branch.points[1].y)),
      'A zygosity bar may not extend below or through its child symbols.');
  }
});

test('adoptive family placement centres the child under supplied adoptive parents', () => {
  const layout = layoutPedigree(fixture('adoption-and-fostering'));
  const position = id => layout.nodes.find(node => node.id === id);
  closeTo(position('CHILD').x, (position('A1').x + position('A2').x) / 2, 'Adoptive placement uses the adoptive couple');
  assert.notEqual(position('CHILD').x, (position('G1').x + position('G2').x) / 2);
});

for (const theme of ['default', 'dark']) {
  test('adoption, fostering and social parentage remain visibly distinct / ' + theme, () => {
    withSvg(fixture('adoption-and-fostering'), theme, svg => {
      assert.equal(find(svg, '.pedigree-person', 'CHILD').querySelectorAll('.pedigree-adoption-bracket').length, 2);
      assert.equal(find(svg, '.pedigree-person', 'FOSTERED').querySelectorAll('.pedigree-adoption-bracket').length, 0);
      const dash = id => find(svg, '.pedigree-parentage', id).querySelector('.pedigree-parentage-line').getAttribute('stroke-dasharray');
      assert.equal(dash('G1C'), null);
      assert.equal(dash('A1C'), '6 4');
      assert.equal(dash('F1C'), '2 4');
      assert.equal(dash('S1C'), '8 3 2 3');
    });
  });
  test('donor and gestational roles come from explicit contribution records / ' + theme, () => {
    withSvg(fixture('assisted-reproduction'), theme, svg => {
      assert.equal(find(svg, '.pedigree-person', 'SPERM').querySelector('.pedigree-reproductive-role').textContent, 'D');
      assert.equal(find(svg, '.pedigree-person', 'CARRIER').querySelector('.pedigree-reproductive-role').textContent, 'G');
      for (const id of ['OOCYTE', 'INTENDED', 'CHILD']) assert.equal(find(svg, '.pedigree-person', id).querySelector('.pedigree-reproductive-role'), null);
      assert.equal(svg.querySelectorAll('.pedigree-union').length, 0, 'ART does not manufacture a union.');
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /EVENT_ONLY/u);
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /none supplied/u);
    });
  });
  test('pregnancy and loss notation retains supplied outcome and date / ' + theme, () => {
    withSvg(fixture('pregnancy-outcomes'), theme, svg => {
      const group = id => find(svg, '.pedigree-person', id);
      assert.deepEqual(['OUTCOME0', 'OUTCOME1', 'OUTCOME2', 'OUTCOME3', 'OUTCOME4', 'OUTCOME5', 'OUTCOME6'].map(id => group(id).querySelector('.pedigree-glyph').localName),
        ['circle', 'rect', 'polygon', 'polygon', 'polygon', 'polygon', 'circle']);
      assert.equal(group('OUTCOME0').querySelector('.pedigree-pregnancy-marker').textContent, 'P');
      assert.equal(group('OUTCOME2').querySelector('.pedigree-pregnancy-outcome').textContent, 'SB');
      assert.equal(group('OUTCOME2').querySelectorAll('.pedigree-deceased').length, 1);
      assert.equal(group('OUTCOME3').querySelector('.pedigree-pregnancy-loss-slash'), null);
      assert.ok(group('OUTCOME4').querySelector('.pedigree-pregnancy-loss-slash'));
      assert.ok(group('OUTCOME5').querySelector('.pedigree-pregnancy-loss-slash'));
      assert.equal(group('OUTCOME5').querySelector('.pedigree-pregnancy-outcome').textContent, 'ECT');
      assert.equal(group('OUTCOME5').querySelector('.pedigree-deceased'), null, 'Ectopic location must not invent current death.');
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /pregnancy outcome date: approximate 2000-04/u);
      const marker = group('OUTCOME0').querySelector('.pedigree-pregnancy-marker');
      const backing = marker.previousElementSibling;
      assert.ok(backing && (backing.localName === 'rect' || (backing.classList.contains('pedigree-marker-halo') && Number(backing.getAttribute('stroke-width')) > 0)),
        'An inner marker needs a contrasting backing or stroke halo when a finding is filled.');
      assert.notEqual(marker.getAttribute('fill'), backing.getAttribute('fill'));
    });
  });
  test('condition-specific carrier and presymptomatic marks stay in their own sectors / ' + theme, () => {
    withSvg(fixture('multiple-conditions'), theme, svg => {
      for (const person of svg.querySelectorAll('.pedigree-person')) {
        assert.deepEqual(ids(person, '.pedigree-condition'), ['C1', 'C2', 'C3', 'C4']);
        const one = find(person, '.pedigree-condition', 'C1');
        const two = find(person, '.pedigree-condition', 'C2');
        assert.ok(one.querySelectorAll('.pedigree-carrier-hatch').length > 0);
        assert.equal(two.querySelector('.pedigree-carrier-hatch'), null);
        assert.equal(one.querySelector('.pedigree-presymptomatic'), null);
        assert.equal(person.querySelectorAll('.pedigree-presymptomatic').length, 1);
        const values = two.querySelector('polygon').getAttribute('points').split(/[\s,]+/u).map(Number);
        const polygon = Array.from({ length: values.length / 2 }, (_, index) => ({ x: values[index * 2], y: values[index * 2 + 1] }));
        for (const point of pointList(two.querySelector('.pedigree-presymptomatic'))) assert.ok(withinPolygon(point, polygon), 'Presymptomatic geometry identifies only its selected condition.');
        assert.equal(find(person, '.pedigree-condition', 'C4').querySelector('.pedigree-condition-marker').textContent, '-');
        assert.notEqual(one.querySelector('polygon').getAttribute('fill'), find(person, '.pedigree-condition', 'C4').querySelector('polygon').getAttribute('fill'));
      }
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /c\.1A>G/u);
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /No classification is calculated/u);
    });
  });
  test('supplied history, evaluation and aggregate annotations remain independent / ' + theme, () => {
    withSvg(fixture('relationship-history'), theme, svg => {
      assert.equal(find(svg, '.pedigree-person', 'A').querySelectorAll('.pedigree-evaluated').length, 1);
      assert.equal(find(svg, '.pedigree-person', 'B').querySelector('.pedigree-evaluated'), null);
      assert.equal(find(svg, '.pedigree-person', 'COUNT').querySelector('.pedigree-aggregate-count').textContent, '4');
      assert.equal(find(svg, '.pedigree-person', 'UNSPECIFIED').querySelector('.pedigree-aggregate-count').textContent, 'n');
      assert.equal(find(svg, '.pedigree-reproductive-status', 'A').querySelectorAll('.pedigree-reproductive-bar').length, 1);
      assert.equal(find(svg, '.pedigree-reproductive-status', 'U').querySelectorAll('.pedigree-reproductive-bar').length, 2);
      assert.ok(find(svg, '.pedigree-union', 'U').querySelector('.pedigree-relationship-break'));
      assert.equal(svg.querySelectorAll('.pedigree-parentage').length, 1, 'Reported infertility does not erase prior/adoptive parentage.');
      assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /approximate 19.5 years at 2019/u);
    });
  });
  for (const kind of ['ordinary', 'gestational']) for (const status of ['reported', 'unknown', 'not-recorded']) {
    test(`${kind} age retains its supplied assessment date and separate date provenance / ${status} / ${theme}`, () => {
      const date = '2001-02-03';
      const unit = kind === 'ordinary' ? 'years' : 'weeks';
      const age = {
        status, sourceRefs: ['AGE_SOURCE'],
        asOf: { status: 'reported', value: date, sourceRefs: ['DATE_SOURCE'] },
        ...(status === 'reported' ? { value: 12, unit } : {}),
      };
      const document = extendedDocument('TEMPORAL_' + kind + '_' + status.replaceAll('-', '_'), [
        extendedPerson('P', 'diamond', kind === 'ordinary' ? { age } : {
          reproductiveOutcome: { status: 'ongoing', sourceRefs: ['S'], gestationalAge: age },
        }),
      ]);
      document.sources.push(
        { id: 'AGE_SOURCE', label: '[Synthetic age observation source]', kind: 'synthetic-fixture' },
        { id: 'DATE_SOURCE', label: '[Synthetic assessment date source]', kind: 'synthetic-fixture' },
      );
      assert.deepEqual(validatePedigree(document), { valid: true, diagnostics: [] });
      const before = JSON.stringify(document);
      withSvg(document, theme, svg => {
        const rowPrefix = kind === 'ordinary' ? 'P age:' : 'P gestational age:';
        const readingRow = [...svg.querySelector('.pedigree-reading-alternative').querySelectorAll('text')]
          .map(node => node.textContent).find(value => value.startsWith(rowPrefix));
        assert.ok(readingRow, 'The rendered reading alternative must identify the supplied age observation.');
        const expectedAge = status === 'reported' ? `12 ${unit}` : status;
        assert.ok(readingRow.includes(expectedAge), 'The supplied age value or missingness state remains readable.');
        assert.ok(readingRow.includes(date), 'The supplied assessment date remains readable even when the age is unknown or not recorded.');
        assert.ok(readingRow.includes('sources AGE_SOURCE'), 'The age retains its own source association.');
        assert.ok(readingRow.includes('as-of sources DATE_SOURCE'), 'The assessment date retains its distinct source association.');
        const captionPrefix = kind === 'ordinary' ? 'Age:' : 'Gestation:';
        const caption = [...find(svg, '.pedigree-person', 'P').querySelectorAll('text')]
          .map(node => node.textContent).join(' ');
        assert.ok(caption.includes(captionPrefix), 'The person caption must display the supplied age observation.');
        assert.ok(caption.includes(expectedAge), 'The caption retains the supplied age value or missingness state.');
        assert.ok(caption.includes(date), 'The caption retains the supplied assessment date.');
        assert.deepEqual(JSON.parse(svg.querySelector('desc.pedigree-source-metadata').textContent).source, document);
      });
      assert.equal(JSON.stringify(document), before);
    });
  }
}

test('candidate or uncertain adoptive relationships cannot promote confirmed adoption brackets', () => {
  for (const extra of [{ certainty: 'uncertain' }, { hypothesisId: 'H' }]) {
    const document = extendedDocument('CANDIDATE_ADOPTION', ['PARENT', 'CHILD'].map(id => extendedPerson(id)), {
      parentageHypotheses: [{ id: 'H', label: '[Candidate history]', sourceRefs: ['S'] }],
      parentages: [extendedRelation('ADOPTION', 'PARENT', 'CHILD', { kind: 'adoptive', ...extra })],
    });
    withSvg(document, 'default', svg => {
      assert.equal(find(svg, '.pedigree-person', 'CHILD').querySelector('.pedigree-adoption-bracket'), null);
    });
  }
});

test('a deceased spontaneous-loss record retains an unslashed triangle', () => {
  const document = extendedDocument('SPONTANEOUS_LOSS', [extendedPerson('LOSS', 'diamond', {
    lifeStatus: 'deceased', reproductiveOutcome: { status: 'spontaneous-loss', sourceRefs: ['S'] },
  })]);
  withSvg(document, 'default', svg => {
    const person = find(svg, '.pedigree-person', 'LOSS');
    assert.equal(person.querySelector('.pedigree-glyph').localName, 'polygon');
    assert.equal(person.querySelector('.pedigree-deceased'), null, 'A spontaneous loss must not turn into a termination symbol.');
    assert.equal(person.querySelector('.pedigree-pregnancy-loss-slash'), null);
    assert.match(svg.querySelector('.pedigree-reading-alternative').textContent, /life deceased/u);
  });
});

test('supplied birth order applies to a complete adoptive sibship', () => {
  const document = extendedDocument('ADOPTIVE_ORDER', [
    extendedPerson('A1'), extendedPerson('A2'),
    extendedPerson('YOUNGER', 'diamond', { birthOrder: 2 }), extendedPerson('OLDER', 'diamond', { birthOrder: 1 }),
  ], {
    unions: [{ id: 'U', memberIds: ['A1', 'A2'], certainty: 'reported', sourceRefs: ['S'] }],
    parentages: ['YOUNGER', 'OLDER'].flatMap(child => [
      extendedRelation('A1_' + child, 'A1', child, { kind: 'adoptive', unionId: 'U' }),
      extendedRelation('A2_' + child, 'A2', child, { kind: 'adoptive', unionId: 'U' }),
    ]),
  });
  const layout = layoutPedigree(document);
  assert.ok(layout.nodes.find(node => node.id === 'OLDER').x < layout.nodes.find(node => node.id === 'YOUNGER').x);
});

test('alternative parentages remain visible alternatives and never form simultaneous established ancestry', () => {
  const document = fixture('alternative-parentage');
  const layout = layoutPedigree(document);
  assert.equal(new Set(layout.nodes.map(node => node.rank)).size, 1, 'No candidate edge may silently become established ancestry.');
  withSvg(document, 'default', svg => {
    for (const [edgeId, hypothesis, marker] of [['AB', 'H1', '?1'], ['BA', 'H2', '?2']]) {
      const edge = find(svg, '.pedigree-parentage', edgeId);
      const visible = [...edge.querySelectorAll('text')].map(node => node.textContent).join(' ');
      assert.equal(visible, marker);
      assert.ok(svg.querySelector('.pedigree-header').textContent.includes('Candidate ' + marker + ' = ' + hypothesis),
        'Each visible candidate marker must map to its exact hypothesis in the visible legend.');
      assert.ok([...svg.querySelectorAll('.pedigree-person')].some(person => person.textContent.includes(hypothesis)),
        'The associated person caption must retain the complete hypothesis identifier.');
    }
  });
});
