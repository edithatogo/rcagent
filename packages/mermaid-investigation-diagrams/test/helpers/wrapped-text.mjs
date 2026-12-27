/** Independent text-retention oracle; permits wrapping without using renderer layout code. */
export function wrappedTextMatches(lines, expected) {
  const normalise = value => value.replace(/\s+/gu, ' ').trim();
  let remaining = normalise(expected);
  for (const raw of lines) {
    const line = normalise(raw);
    if (!line) continue;
    if (!remaining.startsWith(line)) return false;
    remaining = remaining.slice(line.length);
    // A line break may replace existing whitespace or split a long token.
    if (remaining.startsWith(' ')) remaining = remaining.slice(1);
  }
  return remaining.length === 0;
}

// Native SVG uses a tspan per line with nested word spans. Read each line once.
export function visibleLines(locator) {
  return locator.evaluateAll(elements => elements.map(element => {
    const texts = element.matches('text') ? [element] : [...element.querySelectorAll('text')];
    return texts.flatMap(text => {
      const lines = [...text.querySelectorAll(':scope > tspan')];
      return lines.length ? lines.map(line => line.textContent) : [text.textContent];
    });
  }));
}

export async function visibleText(locator) {
  return (await visibleLines(locator)).map(lines => lines.join(' '));
}

// Consume one exact declaration per rendered label, including duplicate labels.
export function labelDifferences(rendered, expected) {
  const missing = [...expected], unexpected = [];
  for (const lines of rendered) {
    const index = missing.findIndex(label => wrappedTextMatches(lines, label));
    if (index === -1) unexpected.push(lines);
    else missing.splice(index, 1);
  }
  return {missing, unexpected};
}

export async function nativeDifferences(svg, reading) {
  const nodes = labelDifferences(await visibleLines(svg.locator('.node')), reading.bindings.map(b => b.display_label));
  const edges = labelDifferences(await visibleLines(svg.locator('.edgeLabel text')), reading.relationships.map(e => e.meaning));
  return {nodes, edges};
}
