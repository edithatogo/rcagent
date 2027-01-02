/** Supplied pedigree observations, formatted without clinical inference. */
/** @typedef {import('../index.d.ts').PedigreeDocument} PedigreeDocument */
/** @typedef {import('../index.d.ts').PedigreePerson} PedigreePerson */
/** @typedef {import('../index.d.ts').PedigreeFinding} PedigreeFinding */
/** @typedef {{id: string, label: string, status: PedigreeFinding['status'] | 'not-recorded',
 * carrierStatus: NonNullable<PedigreeFinding['carrierStatus']> | 'not-recorded',
 * clinicalStatus: NonNullable<PedigreeFinding['clinicalStatus']> | 'not-recorded'}} SelectedCondition */

/** @param {import('../index.d.ts').PedigreeDateObservation | undefined} value */
export function formatDate(value) {
  if (!value) return 'not recorded';
  return value.status === 'reported' ? `${value.qualifier && value.qualifier !== 'exact' ? `${value.qualifier} ` : ''}${value.value}` : value.status;
}

/** @param {import('../index.d.ts').PedigreeAgeObservation | undefined} value */
export function formatAge(value) {
  if (!value) return 'not recorded';
  const observation = value.status === 'reported'
    ? `${value.qualifier && value.qualifier !== 'exact' ? `${value.qualifier} ` : ''}${value.value} ${value.unit}`
    : value.status;
  return `${observation}${value.asOf ? ` at ${formatDate(value.asOf)}` : ''}`;
}

/** @param {PedigreePerson} person */
export function personSymbol(person) {
  return ['spontaneous-loss', 'termination', 'ectopic'].includes(person.reproductiveOutcome?.status ?? '') ? 'triangle' : person.displaySymbol;
}

/** @param {PedigreeDocument} document @param {string} id */
function suppliedCondition(document, id) {
  const condition = document.conditions?.find(item => item.id === id);
  if (!condition) throw new Error('Selected pedigree condition was not validated.');
  return condition;
}

/** @param {PedigreeDocument} document @param {PedigreePerson} person @returns {SelectedCondition[]} */
export function selectedConditions(document, person) {
  if (!document.shadingConditions?.length && document.shadingFinding) {
    const finding = person.findings?.find(item => item.label === document.shadingFinding);
    if (finding && (finding.carrierStatus || finding.clinicalStatus)) return [{ id: finding.id, label: finding.label, status: finding.status,
      carrierStatus: finding.carrierStatus ?? 'not-recorded', clinicalStatus: finding.clinicalStatus ?? 'not-recorded' }];
  }
  return (document.shadingConditions ?? []).map(id => {
    const condition = suppliedCondition(document, id);
    const finding = person.findings?.find(item => item.conditionId === id);
    return { id, label: condition.label, status: finding?.status ?? 'not-recorded',
      carrierStatus: finding?.carrierStatus ?? 'not-recorded', clinicalStatus: finding?.clinicalStatus ?? 'not-recorded' };
  });
}

/** @param {PedigreeDocument} document @param {PedigreePerson} person @param {import('../index.d.ts').PedigreeParentage[]} parentages */
export function additionalPersonLines(document, person, parentages) {
  const lines = [];
  for (const [key, title] of /** @type {const} */ ([['gender', 'Gender'], ['sexAssignedAtBirth', 'Assigned sex']])) {
    const value = person[key];
    if (value) lines.push(`${title}: ${value.status === 'reported' ? value.value : value.status}`);
  }
  for (const [key, label] of /** @type {const} */ ([['birthDate', 'Birth'], ['deathDate', 'Death']])) {
    if (person[key]) lines.push(`${label}: ${formatDate(person[key])}`);
  }
  if (person.age) lines.push(`Age: ${formatAge(person.age)}`);
  if (person.adoption) lines.push(`Adoption: ${person.adoption.status}`);
  if (person.evaluated) lines.push(`Evaluation: ${person.evaluated.status}`);
  if (person.groupCount) lines.push(`Group count: ${person.groupCount.value ?? 'n (not specified)'}`);
  if (person.reproductiveOutcome) {
    lines.push(`Pregnancy: ${person.reproductiveOutcome.status}`);
    if (person.reproductiveOutcome.date) lines.push(`Outcome date: ${formatDate(person.reproductiveOutcome.date)}`);
    if (person.reproductiveOutcome.gestationalAge) lines.push(`Gestation: ${formatAge(person.reproductiveOutcome.gestationalAge)}`);
  }
  if (person.reproductiveStatus) lines.push(`Reproductive status: ${person.reproductiveStatus.status}`);
  for (const relation of parentages) {
    const hypothesisIndex = document.parentageHypotheses?.findIndex(item => item.id === relation.hypothesisId) ?? -1;
    if (relation.hypothesisId && hypothesisIndex < 0) throw new Error('Parentage hypothesis was not validated.');
    if (relation.kind !== 'genetic' || relation.hypothesisId || relation.donor || relation.contribution || relation.role) {
      lines.push(`${relation.id}: ${relation.kind}${relation.hypothesisId ? `; candidate ?${hypothesisIndex + 1} (${relation.hypothesisId})` : ''}${relation.contribution ? `; ${relation.contribution}` : ''}${relation.donor ? '; donor' : ''}${relation.role ? `; ${relation.role}` : ''}${relation.gestationalRole ? `; ${relation.gestationalRole}` : ''}`);
    }
  }
  for (const condition of selectedConditions(document, person)) {
    lines.push(`${condition.id}: ${condition.status}; carrier ${condition.carrierStatus}; clinical ${condition.clinicalStatus}`);
  }
  for (const result of person.molecularResults ?? []) {
    lines.push(`${result.id}: ${result.label}; ${result.status}`);
    for (const name of /** @type {const} */ (['gene', 'variant', 'zygosity', 'interpretation'])) if (result[name]) lines.push(`${name}: ${result[name]}`);
  }
  for (const union of document.unions.filter(item => item.memberIds.includes(person.id))) {
    if (union.termination) lines.push(`${union.id}: ${union.termination.status}${union.termination.date ? ` (${formatDate(union.termination.date)})` : ''}`);
    if (union.reproductiveStatus) lines.push(`${union.id}: ${union.reproductiveStatus.status}`);
    for (const episode of union.episodes ?? []) lines.push(`${episode.id}: ${episode.label}; ${formatDate(episode.start)} to ${formatDate(episode.end)}`);
  }
  return lines;
}

/** @param {{sourceRefs: string[]}} value */
const sources = value => `sources ${value.sourceRefs.join(', ')}`;

/** @param {PedigreeDocument} document */
export function additionalReadingRows(document) {
  const rows = [];
  for (const condition of document.conditions ?? []) rows.push(`Condition ${condition.id}: ${condition.label}; ${sources(condition)}.`);
  if (document.shadingConditions) rows.push(`Selected conditions, clockwise from top: ${document.shadingConditions.join(', ')}. Each partition preserves presence, carrier and clinical status separately.`);
  for (const person of document.persons) {
    for (const [key, label] of /** @type {const} */ ([['birthDate', 'birth date'], ['deathDate', 'death date']])) {
      if (person[key]) rows.push(`${person.id} ${label}: ${formatDate(person[key])}; ${sources(person[key])}.`);
    }
    if (person.age) rows.push(`${person.id} age: ${formatAge(person.age)}; ${sources(person.age)}${person.age.asOf ? `; as-of ${sources(person.age.asOf)}` : ''}.`);
    for (const key of /** @type {const} */ (['adoption', 'evaluated', 'reproductiveStatus'])) if (person[key]) rows.push(`${person.id} ${key}: ${person[key].status}; ${sources(person[key])}.`);
    if (person.groupCount) rows.push(`${person.id} grouped individuals: ${person.groupCount.value ?? 'n (unspecified count)'}; ${sources(person.groupCount)}. This aggregate does not identify its members.`);
    if (person.reproductiveOutcome) {
      rows.push(`${person.id} pregnancy outcome: ${person.reproductiveOutcome.status}; ${sources(person.reproductiveOutcome)}.`);
      if (person.reproductiveOutcome.date) rows.push(`${person.id} pregnancy outcome date: ${formatDate(person.reproductiveOutcome.date)}; ${sources(person.reproductiveOutcome.date)}.`);
      const gestationalAge = person.reproductiveOutcome.gestationalAge;
      if (gestationalAge) rows.push(`${person.id} gestational age: ${formatAge(gestationalAge)}; ${sources(gestationalAge)}${gestationalAge.asOf ? `; as-of ${sources(gestationalAge.asOf)}` : ''}.`);
    }
    for (const finding of person.findings ?? []) {
      if (finding.conditionId || finding.carrierStatus || finding.clinicalStatus) rows.push(`${person.id} finding ${finding.id}: condition ${finding.conditionId ?? 'not supplied'}; carrier ${finding.carrierStatus ?? 'not recorded'}; clinical ${finding.clinicalStatus ?? 'not recorded'}. These are separately supplied observations.`);
    }
    for (const result of person.molecularResults ?? []) rows.push(`${person.id} molecular result ${result.id}: ${result.label}; ${result.status}; condition ${result.conditionId ?? 'not supplied'}; gene ${result.gene ?? 'not supplied'}; variant ${result.variant ?? 'not supplied'}; zygosity ${result.zygosity ?? 'not supplied'}; interpretation ${result.interpretation ?? 'not supplied'}; ${sources(result)}. No classification is calculated.`);
  }
  for (const union of document.unions) {
    if (union.termination) rows.push(`Union ${union.id}: ${union.termination.status}; ${formatDate(union.termination.date)}; ${sources(union.termination)}${union.termination.date ? `; date ${sources(union.termination.date)}` : ''}.`);
    if (union.reproductiveStatus) rows.push(`Union ${union.id} reproductive status: ${union.reproductiveStatus.status}; ${sources(union.reproductiveStatus)}.`);
    for (const episode of union.episodes ?? []) rows.push(`Union ${union.id} episode ${episode.id}: ${episode.label}; start ${formatDate(episode.start)}${episode.start ? ` (${sources(episode.start)})` : ''}; end ${formatDate(episode.end)}${episode.end ? ` (${sources(episode.end)})` : ''}; ${sources(episode)}.`);
  }
  for (const relation of document.parentages) {
    if (relation.contribution || relation.donor !== undefined || relation.role || relation.hypothesisId || relation.gestationalRole) rows.push(`Parentage ${relation.id}: contribution ${relation.contribution ?? 'not supplied'}; donor ${relation.donor === undefined ? 'not supplied' : String(relation.donor)}; parental slot ${relation.role ?? 'not supplied'}; gestational role ${relation.gestationalRole ?? 'not supplied'}; hypothesis ${relation.hypothesisId ?? 'none'}.`);
  }
  for (const group of document.multipleBirths ?? []) rows.push(`Multiple birth ${group.id}: ${group.memberIds.join(', ')}; zygosity ${group.zygosity}; monozygotic subgroups ${(group.monozygoticSubgroups ?? []).map(ids => ids.join(' and ')).join('; ') || 'none supplied'}; ${sources(group)}.`);
  for (const hypothesis of document.parentageHypotheses ?? []) rows.push(`Alternative parentage hypothesis ${hypothesis.id}: ${hypothesis.label}; ${sources(hypothesis)}. Alternatives are not combined into established ancestry.`);
  for (const event of document.reproductiveEvents ?? []) rows.push(`Reproductive event ${event.id}: ${event.label}; method ${event.method}; children ${event.childIds.join(', ')}; declared parentages ${(event.parentageIds ?? []).join(', ') || 'none supplied'}; ${sources(event)}. No union or parentage is inferred from an event.`);
  return rows;
}

/** @param {PedigreeDocument} document */
export function additionalLegend(document) {
  if (document.schemaVersion !== '0.3.0') return [];
  const lines = [
    'Multiple births share a branch origin. A joining bar marks supplied monozygosity; ? marks unknown zygosity. No zygosity is inferred.',
    'Adoption uses brackets and dashed adoptive descent. Foster (dotted) and social (dash-dot) links are explicitly labelled project extensions.',
    'D marks an actual supplied genetic donor; G requires an explicit non-genetic gestational-carrier observation. Missing genetic links do not establish carrier status; intended parenthood does not imply donation.',
    'Pregnancy: P inside the symbol. Triangle: spontaneous loss; slashed triangle: termination; slashed triangle with ECT: ectopic pregnancy; SB with slash: stillbirth.',
    'An asterisk marks documented evaluation. Counts/n are supplied aggregates. A relationship break marks its reported end; a terminal bar means no children, two bars mean infertility.',
  ];
  for (const [index, hypothesis] of (document.parentageHypotheses ?? []).entries()) lines.push(`Candidate ?${index + 1} = ${hypothesis.id}: ${hypothesis.label}. Its labelled edges are alternative parentage, not established ancestry.`);
  if (document.shadingConditions?.length) lines.push(`Partitions clockwise from top: ${document.shadingConditions.map((id, index) => `${id} = ${suppliedCondition(document, id).label} (presence: ${['solid', 'horizontal stripes', 'vertical stripes', 'crosshatch'][index]})`).join('; ')}. Patterned fill = present; open = absent; ? = unknown; ~ = uncertain; - = not recorded. Distinct diagonal carrier hatching independently marks reported carrier status; a vertical line marks an explicitly presymptomatic finding in its own partition. All results are written below each symbol.`);
  else if (document.shadingFinding && document.persons.some(person => person.findings?.some(finding => finding.label === document.shadingFinding && (finding.carrierStatus || finding.clinicalStatus)))) {
    lines.push('For the selected finding, diagonal hatching independently marks reported carrier status; a vertical line marks explicitly presymptomatic status. Presence, carrier and clinical observations remain separately written below.');
  }
  return lines;
}
