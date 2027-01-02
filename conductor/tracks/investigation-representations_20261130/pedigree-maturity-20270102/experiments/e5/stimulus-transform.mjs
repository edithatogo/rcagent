import assert from 'node:assert/strict';

// A research-only transformation of the actual native SVG. No layout is rerun.
export function prepareGraphicalSvg(svg) {
  assert.ok(svg, 'Native SVG root required');
  const viewBox = (svg.getAttribute('viewBox') ?? '').trim().split(/[\s,]+/u).map(Number);
  assert.equal(viewBox.length, 4, 'Native viewBox must have four coordinates');
  assert.ok(viewBox.every(Number.isFinite) && viewBox[2] > 0 && viewBox[3] > 0);
  assert.equal(viewBox[0], 0, 'Unexpected native viewBox origin requires review');
  assert.equal(viewBox[1], 0, 'Unexpected native viewBox origin requires review');
  assert.equal(svg.hasAttribute('transform'), false, 'Transformed native coordinates require review');
  const reading = svg.querySelectorAll('.pedigree-reading-alternative');
  assert.equal(reading.length, 1, 'One explicit native reading group required');
  assert.equal(reading[0].parentElement, svg, 'Reading group must use native root coordinates');
  assert.equal(reading[0].hasAttribute('transform'), false, 'Transformed reading group requires review');
  const texts = [...reading[0].querySelectorAll('text')];
  assert.ok(texts.length > 0, 'Actual reading text required');
  assert.equal(texts[0].parentElement, reading[0]);
  assert.equal(texts[0].hasAttribute('transform'), false);
  const cropY = Number(texts[0].getAttribute('y'));
  assert.ok(Number.isFinite(cropY) && cropY > 0 && cropY < viewBox[3], 'Native reading heading must begin inside the native canvas');
  const readingText = texts.map(node => {
    const lines = [...node.querySelectorAll('tspan')];
    return lines.length ? lines.map(line => line.textContent).join('\n') : node.textContent;
  }).join('\n') + '\n';
  const background = svg.querySelectorAll('.pedigree-background');
  assert.equal(background.length, 1, 'One native background required');
  for (const node of [...svg.querySelectorAll('title, desc, metadata, .pedigree-reading-alternative')]) node.remove();
  for (const node of [svg, ...svg.querySelectorAll('*')]) {
    for (const attribute of [...node.attributes]) {
      if (/^(aria-|data-)/u.test(attribute.name)) node.removeAttribute(attribute.name);
    }
  }
  svg.setAttribute('height', String(cropY));
  svg.setAttribute('viewBox', `0 0 ${viewBox[2]} ${cropY}`);
  background[0].setAttribute('height', String(cropY));
  const graphicalSvg = svg.outerHTML;
  assert.equal(/pedigree-source-metadata|pedigree-reading-alternative|<desc|<metadata/u.test(graphicalSvg), false);
  return { graphicalSvg, readingText, nativeViewBox: viewBox, graphicalViewBox: [0, 0, viewBox[2], cropY], cropSource: 'Actual native reading-heading y and native viewBox width; no layout recomputation' };
}
