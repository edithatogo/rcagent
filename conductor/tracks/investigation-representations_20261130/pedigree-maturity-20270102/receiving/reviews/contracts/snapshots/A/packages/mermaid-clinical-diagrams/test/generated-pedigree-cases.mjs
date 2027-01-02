// Original synthetic E2 families. Seeds change literal labels and declaration order,
// not the six family topologies; variants are never independent clinical samples.
export const E2_SEEDS = [27183, 39107, 51749, 63823, 74209, 85361, 96479, 108631];
export const E2_TOPOLOGIES = ['deep', 'wide', 'paired', 'consanguineous', 'multiple-unions', 'alternative-parentage'];

export function generatedPedigreeSource(topology, seed) {
  if (!E2_TOPOLOGIES.includes(topology) || !E2_SEEDS.includes(seed)) throw new Error('Unfrozen E2 case');
  let state = seed >>> 0;
  const random = () => { state = (1664525 * state + 1013904223) >>> 0; return state / 2 ** 32; };
  const names = Array.from({ length: 16 }, (_, i) => `P${String(i).padStart(2, '0')}`);
  const text = ['Alpha  Beta', 'Māori Ω', 'café é', '中文  famille', 'literal family'];
  const persons = names.map((id, i) => `person ${id} ${JSON.stringify(`[Synthetic ${text[Math.floor(random() * text.length)]} ${seed}-${i}]`)} symbol=${['square', 'circle', 'diamond'][i % 3]} source=S`);
  const edges = []; const unions = []; let serial = 0;
  const edge = (parent, child, role = 'paternal', extra = '') => edges.push(`parent R${serial++} ${names[parent]} -> ${names[child]} kind=genetic certainty=reported role=${role} ${extra} source=S`);
  const pair = (a, b, children, consanguinity = false) => {
    const id = `U${unions.length}`;
    unions.push(`union ${id} ${names[a]} ${names[b]} certainty=reported ${consanguinity ? 'consanguinity=present ' : ''}source=S`);
    for (const child of children) { edge(a, child, 'paternal', `union=${id}`); edge(b, child, 'maternal', `union=${id}`); }
  };
  if (topology === 'deep') for (let i = 1; i < 16; i += 1) edge(i - 1, i);
  if (topology === 'wide') for (let i = 1; i < 16; i += 1) edge(0, i);
  if (topology === 'paired') { pair(0, 1, [2, 3, 4, 5, 6, 7]); for (let i = 8; i < 16; i += 1) edge(2 + (i % 6), i); }
  if (topology === 'consanguineous') {
    pair(0, 1, [2, 3]); pair(2, 4, [6]); pair(3, 5, [7]); pair(6, 7, [8], true);
    for (let i = 9; i < 16; i += 1) edge(8, i);
  }
  if (topology === 'multiple-unions') {
    pair(0, 1, [4, 5]); pair(0, 2, [6, 7]); pair(0, 3, [8]);
    for (let i = 9; i < 16; i += 1) edge(4, i);
  }
  if (topology === 'alternative-parentage') {
    for (let i = 1; i < 15; i += 1) edge(i - 1, i);
    edge(0, 15);
    edges.push('hypothesis H "[Synthetic alternative]" source=S');
    edges.push(`parent R${serial++} P15 -> P14 kind=genetic certainty=uncertain role=maternal hypothesis=H source=S`);
  }
  for (let i = persons.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1)); [persons[i], persons[j]] = [persons[j], persons[i]];
  }
  return ['pedigree-beta', 'data synthetic', `id E2_${topology.replaceAll('-', '_')}_${seed}`,
    'title "[Original synthetic E2 family]"', 'source S "[Original synthetic E2 source]"',
    ...edges, ...unions, ...persons, 'proband P14', 'consultand P15', ''].join('\n');
}
