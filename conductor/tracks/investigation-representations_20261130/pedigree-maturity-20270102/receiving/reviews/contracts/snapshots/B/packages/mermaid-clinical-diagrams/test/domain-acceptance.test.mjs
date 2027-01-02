import assert from 'node:assert/strict';
import test from 'node:test';
import { JSDOM } from 'jsdom';
import { validatePedigree } from '../src/pedigree.mjs';
import { layoutPedigree } from '../src/layout.mjs';
import { renderPedigree } from '../src/renderer.mjs';
import { INVALID_DOMAIN_CASES, VALID_DOMAIN_CASES } from './domain-cases.mjs';

const sorted = (values) => [...values].sort();
const idsOf = (svg, selector) => [...svg.querySelectorAll(selector)].map((node) => node.getAttribute('data-id'));
const group = (svg, className, id) => [...svg.querySelectorAll(className)].find((node) => node.getAttribute('data-id') === id);
const rolePerson = (node) => node.getAttribute('data-id') ?? node.closest('.pedigree-person')?.getAttribute('data-id');
const pathPoints = (element) => {
  const numbers = [...element.getAttribute('d').matchAll(/-?\d+(?:\.\d+)?(?:e[+-]?\d+)?/giu)].map(([value]) => Number(value));
  assert.equal(numbers.length % 2, 0);
  return Array.from({ length: numbers.length / 2 }, (_, index) => ({ x: numbers[index * 2], y: numbers[index * 2 + 1] }));
};

function onGlyphBoundary(point, node) {
  const dx = Math.abs(point.x - node.x);
  const dy = Math.abs(point.y - node.y);
  const distance = node.symbol === 'circle' ? Math.hypot(dx, dy)
    : node.symbol === 'diamond' ? dx + dy : Math.max(dx, dy);
  return Math.abs(distance - node.radius) < 0.01;
}

function boxesOverlap(left, right) {
  return left.x < right.x + right.width && right.x < left.x + left.width
    && left.y < right.y + right.height && right.y < left.y + left.height;
}

function segmentEntersBox(start, end, box) {
  let enter = 0; let leave = 1;
  for (const axis of ['x', 'y']) {
    const lower = box[axis] + 0.01;
    const upper = box[axis] + box[axis === 'x' ? 'width' : 'height'] - 0.01;
    const change = end[axis] - start[axis];
    if (Math.abs(change) < 0.00001) {
      if (start[axis] <= lower || start[axis] >= upper) return false;
      continue;
    }
    const a = (lower - start[axis]) / change;
    const b = (upper - start[axis]) / change;
    enter = Math.max(enter, Math.min(a, b));
    leave = Math.min(leave, Math.max(a, b));
    if (enter >= leave) return false;
  }
  return enter < leave;
}

function avoidsUnrelatedBoxes(points, nodes, connectedIds, label) {
  for (let index = 1; index < points.length; index += 1) {
    for (const node of nodes) {
      if (connectedIds.includes(node.id)) continue;
      assert.equal(segmentEntersBox(points[index - 1], points[index], node.box), false,
        `${label} segment ${index} must not cross unrelated ${node.id}'s glyph/text box.`);
    }
  }
}

function rendered(document, theme) {
  const markup = renderPedigree(document, { theme, id: `acceptance-${document.id}-${theme}` });
  assert.equal(typeof markup, 'string');
  const dom = new JSDOM(markup, { contentType: 'image/svg+xml' });
  const svg = dom.window.document.documentElement;
  assert.equal(svg.localName, 'svg');
  assert.equal(svg.namespaceURI, 'http://www.w3.org/2000/svg');
  return { dom, svg };
}

for (const fixture of VALID_DOMAIN_CASES) {
  test(`independent domain model: ${fixture.id}`, () => {
    const result = validatePedigree(fixture.document);
    assert.equal(result.valid, true, JSON.stringify(result.diagnostics));
  });

  for (const theme of ['default', 'dark']) {
    test(`independent rendered semantics (${theme}): ${fixture.id}`, () => {
      const before = JSON.stringify(fixture.document);
      const { dom, svg } = rendered(fixture.document, theme);
      try {
        const expected = fixture.expected;
        assert.deepEqual(sorted(idsOf(svg, '.pedigree-person')), sorted(expected.people.map(([id]) => id)));
        assert.deepEqual(sorted(idsOf(svg, '.pedigree-union')), sorted(expected.unions.map(([id]) => id)));
        assert.deepEqual(sorted(idsOf(svg, '.pedigree-parentage')), sorted(expected.parentages.map(([id]) => id)));

        const metadata = svg.querySelector('.pedigree-source-metadata');
        assert.ok(metadata, 'The complete input must remain available as accessible source metadata.');
        assert.equal(metadata.localName, 'desc');
        assert.deepEqual(JSON.parse(metadata.textContent).source, fixture.document);

        for (const [id, symbol] of expected.people) {
          const person = group(svg, '.pedigree-person', id);
          const glyph = person?.querySelector('.pedigree-glyph');
          assert.ok(glyph, `Person ${id} needs an actual glyph.`);
          const allowedElements = { square: ['rect'], circle: ['circle'], diamond: ['polygon', 'path'] };
          assert.ok(allowedElements[symbol].includes(glyph.localName), `${id} must retain supplied ${symbol} geometry.`);
        }

        for (const role of ['proband', 'consultand']) {
          const markers = [...svg.querySelectorAll(`.pedigree-${role}`)];
          const actual = markers.map(rolePerson);
          const wanted = (expected.roles ?? []).filter(([, kind]) => kind === role).map(([id]) => id);
          assert.deepEqual(sorted(actual), sorted(wanted), `${role} identity must be explicit and retained.`);
          for (const marker of markers) {
            assert.ok(marker.querySelector('path') && marker.querySelector('polygon'), `${role} needs a visible arrow.`);
            const letters = [...marker.querySelectorAll('text')].map((node) => node.textContent);
            if (role === 'proband') assert.ok(letters.includes('P'), 'The proband arrow needs P.');
            else assert.equal(letters.includes('P'), false, 'A consultand arrow must not become a proband marker.');
          }
        }

        const layout = layoutPedigree(fixture.document);
        assert.ok(Array.isArray(layout.nodes));
        assert.deepEqual(sorted(layout.nodes.map((node) => node.id)), sorted(expected.people.map(([id]) => id)));
        const deceased = [...svg.querySelectorAll('.pedigree-deceased')];
        assert.deepEqual(sorted(deceased.map(rolePerson)), sorted(expected.deceased ?? []));
        for (const marker of deceased) {
          const node = layout.nodes.find((entry) => entry.id === rolePerson(marker));
          const strokes = [...marker.querySelectorAll('path')];
          assert.ok(strokes.length > 0);
          for (const stroke of strokes) {
            const points = pathPoints(stroke);
            assert.equal(points.length, 2);
            assert.ok(points[0].x < points[1].x && points[0].y > points[1].y, 'The deceased slash runs lower-left to upper-right.');
            assert.ok(Math.abs((points[0].x + points[1].x) / 2 - node.x) < 0.01);
            assert.ok(Math.abs((points[0].y + points[1].y) / 2 - node.y) < 0.01);
          }
        }
        for (const [id, memberIds] of expected.unions) {
          const strokes = [...group(svg, '.pedigree-union', id).querySelectorAll('.pedigree-union-line')];
          const double = (expected.consanguineousUnions ?? []).includes(id);
          assert.equal(strokes.length, double ? 2 : 1, 'Only supplied consanguinity produces a double relationship line.');
          if (double) assert.notEqual(strokes[0].getAttribute('d'), strokes[1].getAttribute('d'), 'The two lines must have distinct geometry.');
          const members = memberIds.map((memberId) => layout.nodes.find((entry) => entry.id === memberId));
          for (const stroke of strokes) {
            const points = pathPoints(stroke);
            assert.ok(members.some((node) => onGlyphBoundary(points[0], node)));
            assert.ok(members.some((node) => onGlyphBoundary(points.at(-1), node)));
          }
        }
        const [minX, minY, width, height] = svg.getAttribute('viewBox').split(/\s+/u).map(Number);
        assert.ok([minX, minY, width, height].every(Number.isFinite) && width > 0 && height > 0);
        for (const node of layout.nodes) {
          assert.ok([node.x, node.y, node.box.x, node.box.y, node.box.width, node.box.height].every(Number.isFinite));
          assert.ok(node.box.width > 0 && node.box.height > 0);
          assert.ok(node.box.x >= minX && node.box.y >= minY, `${node.id} box begins inside the canvas.`);
          assert.ok(node.box.x + node.box.width <= minX + width, `${node.id} box ends inside canvas width.`);
          assert.ok(node.box.y + node.box.height <= minY + height, `${node.id} box ends inside canvas height.`);
          for (const label of group(svg, '.pedigree-person', node.id).querySelectorAll('text')) {
            let baseline = Number(label.getAttribute('y'));
            for (const line of label.querySelectorAll('tspan')) {
              baseline += Number(line.getAttribute('dy') ?? 0);
              assert.ok(baseline >= node.box.y && baseline <= node.box.y + node.box.height,
                `${node.id} visible text baseline ${baseline} must remain inside its declared box.`);
            }
          }
        }
        for (let i = 0; i < layout.nodes.length; i += 1) {
          for (let j = i + 1; j < layout.nodes.length; j += 1) {
            assert.equal(boxesOverlap(layout.nodes[i].box, layout.nodes[j].box), false,
              `Person boxes ${layout.nodes[i].id} and ${layout.nodes[j].id} must not overlap.`);
          }
        }
        for (const [leftId, rightId] of expected.leftOf ?? []) {
          assert.ok(layout.nodes.find((node) => node.id === leftId).x < layout.nodes.find((node) => node.id === rightId).x,
            'Explicit sibling birth order must override declaration order.');
        }
        for (const [leftId, rightId] of expected.sameRank ?? []) {
          assert.equal(layout.nodes.find((node) => node.id === leftId).rank,
            layout.nodes.find((node) => node.id === rightId).rank,
            'A complete supplied sibship retains one generation.');
        }
        for (const union of layout.unions) {
          avoidsUnrelatedBoxes(union.points, layout.nodes, union.memberIds, `Union ${union.id}`);
        }
        for (const family of layout.families) {
          const union = layout.unions.find((entry) => entry.id === family.unionId);
          avoidsUnrelatedBoxes(family.stem, layout.nodes, [...union.memberIds, ...family.children], `Family ${family.id} stem`);
          avoidsUnrelatedBoxes(family.bus, layout.nodes, [...union.memberIds, ...family.children], `Family ${family.id} bus`);
        }
        assert.ok(Array.isArray(layout.parentages), 'The public layout must retain inspectable parentage records.');
        assert.deepEqual(sorted(layout.parentages.map((edge) => edge.id)), sorted(expected.parentages.map(([id]) => id)));
        for (const [id, parentId, childId] of expected.parentages) {
          const edge = layout.parentages.find((entry) => entry.id === id);
          assert.equal(edge.parentId, parentId, `${id} supplied parent identity`);
          assert.equal(edge.childId, childId, `${id} supplied child identity`);
          avoidsUnrelatedBoxes(edge.points, layout.nodes, [parentId, childId], `Parentage ${id}`);
          const child = layout.nodes.find((node) => node.id === childId);
          assert.ok(edge.points.length >= 2, `${id} needs visible connection geometry.`);
          assert.ok(onGlyphBoundary(edge.points.at(-1), child), `${id} must terminate on the child's glyph boundary.`);
          for (const point of edge.points) {
            assert.ok(Number.isFinite(point.x) && Number.isFinite(point.y));
            assert.ok(point.x >= minX && point.x <= minX + width && point.y >= minY && point.y <= minY + height,
              `${id} connection stays inside the canvas.`);
          }
          if (parentId !== null) {
            const parentNode = layout.nodes.find((node) => node.id === parentId);
            assert.ok(parentNode.y < child.y && parentNode.rank < child.rank, `${id} respects generation direction.`);
            if (edge.origin === 'person') {
              assert.ok(onGlyphBoundary(edge.points[0], parentNode), `${id} must originate at the stated person's glyph.`);
            }
          }
        }
        for (const [id, parentId] of expected.individualOrigins ?? []) {
          const edge = layout.parentages.find((entry) => entry.id === id);
          assert.equal(edge.origin, 'person', `${id} must not originate at a union midpoint.`);
          assert.equal(edge.parentId, parentId);
          assert.ok(edge.originUnionId === null || edge.originUnionId === undefined, 'A personal origin must not imply union descent.');
        }
        for (const id of expected.unknownSlots ?? []) {
          const edge = layout.parentages.find((entry) => entry.id === id);
          assert.equal(edge.parentId, null);
          assert.equal(edge.origin, 'unknown-slot');
        }
        assert.equal(JSON.stringify(fixture.document), before, 'Neither layout nor rendering may mutate the source.');
      } finally {
        dom.window.close();
      }
    });
  }
}

for (const fixture of INVALID_DOMAIN_CASES) {
  test(`legacy unsupported domain construct is explicit: ${fixture.id}`, () => {
    const result = validatePedigree(fixture.document);
    assert.equal(result.valid, false);
    const expectedCode = fixture.path === '/reproductiveEvents' ? 'UNSUPPORTED_IN_VERSION' : 'UNKNOWN_FIELD';
    assert.ok(result.diagnostics.some(({ code, path }) => code === expectedCode && path === fixture.path));
    assert.throws(() => layoutPedigree(fixture.document), 'Invalid constructs must not receive ordinary genetic layout.');
    assert.throws(() => renderPedigree(fixture.document), 'Invalid constructs must not become ordinary genetic SVG.');
  });
}

test('selected-condition fill has an independent positive and negative contrast in both themes', () => {
  const fixture = VALID_DOMAIN_CASES.find(({ id }) => id === 'selected-finding-and-missingness');
  for (const theme of ['default', 'dark']) {
    const { dom, svg } = rendered(fixture.document, theme);
    try {
      const fill = (id) => group(svg, '.pedigree-person', id).querySelector('.pedigree-glyph').getAttribute('fill');
      const positive = fill('A');
      assert.ok(positive, 'The supplied present condition needs an explicit fill.');
      for (const id of ['B', 'C', 'D', 'E', 'F']) {
        assert.notEqual(fill(id), positive, `${id} must not be displayed as selected-condition present.`);
      }
      assert.equal(fill('B'), fill('E'), 'Another present finding must not trigger the selected condition fill.');
    } finally {
      dom.window.close();
    }
  }
});
