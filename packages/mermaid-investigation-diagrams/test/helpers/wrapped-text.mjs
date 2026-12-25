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
