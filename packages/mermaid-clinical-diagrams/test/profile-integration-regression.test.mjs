import assert from 'node:assert/strict';
import test from 'node:test';
import { assessPedigreeConformance, projectPedigreeAnalysisDag, projectPedigreeForKinship2, importPedigree, validatePedigree } from '../src/index.mjs';

const person = id => ({ id, label: `[Synthetic ${id}]`, displaySymbol: 'diamond', sourceRefs: ['S'] });
const family = (ids = ['A', 'B']) => ({ schemaVersion: '0.3.0', kind: 'pedigree', notationProfile: 'nsgc-pedigree-2008-2022-2025corr', dataClassification: 'synthetic',
  id: 'REVIEW', title: '[Independent synthetic review]', sources: [{ id: 'S', label: '[Synthetic source]', kind: 'synthetic-fixture' }], persons: ids.map(person), unions: [], parentages: [] });
const edge = (parentId, childId, extra = {}) => ({ id: `${parentId}${childId}`, parentId, childId, kind: 'genetic', certainty: 'reported', sourceRefs: ['S'], ...extra });
const union = (a, b) => ({ id: 'U', memberIds: [a, b], certainty: 'reported', sourceRefs: ['S'], consanguinity: { status: 'present', sourceRefs: ['S'] } });
const assumed = { assumptions: { inheritance: 'diploid-autosomal', founders: 'unrelated-noninbred', missingParents: 'unrelated-unobserved' }, allowLoss: true };
const strict = { inheritance: 'diploid-autosomal', founderAssumption: 'unrelated-noninbred' };
const hasCode = code => error => error.diagnostics?.some(item => item.code === code);

test('IR-01: strict founder assumptions cannot erase asserted but unrepresented consanguinity', () => {
  const source = family(); source.unions = [union('A', 'B')];
  const before = structuredClone(source); assert.equal(validatePedigree(source).valid, true);
  assert.throws(() => projectPedigreeForKinship2(source, strict), hasCode('UNRESOLVED_CONSANGUINITY'));
  assert.deepEqual(source, before);
});

test('IR-01: connecting ancestry is assessed in the selected hypothesis and preserves positive cases', () => {
  const source = family(['A', 'B', 'C', 'D', 'E', 'F']); source.unions = [union('C', 'D')];
  source.parentageHypotheses = [{ id: 'H1', label: '[Shared ancestry]', sourceRefs: ['S'] }, { id: 'H2', label: '[Disjoint ancestry]', sourceRefs: ['S'] }];
  source.parentages = [edge('A','C',{ hypothesisId: 'H1', certainty: 'uncertain' }), edge('B','C',{ hypothesisId: 'H1', certainty: 'uncertain' }),
    edge('E','C',{ hypothesisId: 'H2', certainty: 'uncertain' }), edge('F','C',{ hypothesisId: 'H2', certainty: 'uncertain' }), edge('A','D'), edge('B','D')];
  const before = structuredClone(source); assert.equal(validatePedigree(source).valid, true);
  const result = projectPedigreeForKinship2(source, { ...strict, hypothesisId: 'H1' });
  assert.equal(result.edges.length, 4); assert.equal(result.selectedHypothesis, 'H1');
  assert.throws(() => projectPedigreeForKinship2(source, { ...strict, hypothesisId: 'H2' }), hasCode('UNRESOLVED_CONSANGUINITY'));
  assert.deepEqual(source, before);
});

test('IR-02: unrelated founders cannot simultaneously be a monozygotic group', () => {
  const source = family(); source.multipleBirths = [{ id: 'MZ', memberIds: ['A', 'B'], zygosity: 'monozygotic', sourceRefs: ['S'] }];
  const before = structuredClone(source); assert.equal(validatePedigree(source).valid, true);
  assert.throws(() => projectPedigreeAnalysisDag(source, assumed), hasCode('MZ_FOUNDER_ASSUMPTION_CONFLICT'));
  assert.deepEqual(source, before);
});

test('IR-02: null parental slots do not establish shared MZ parent identity; ordinary missing parentage remains allowed', () => {
  const source = family(['A', 'B', 'C', 'D']);
  source.parentages = [edge('A','C',{ role:'paternal' }), edge('A','D',{ role:'paternal' })];
  assert.equal(projectPedigreeAnalysisDag(source, assumed).rows.length, 4);
  source.multipleBirths = [{ id:'MZ', memberIds:['C','D'], zygosity:'monozygotic', sourceRefs:['S'] }];
  assert.throws(() => projectPedigreeAnalysisDag(source, assumed), hasCode('INCOMPLETE_MZ_PARENTAGE'));
  source.parentages.push(edge('B','C',{role:'maternal'}), edge('B','D',{role:'maternal'}));
  const before = structuredClone(source);
  assert.deepEqual(projectPedigreeAnalysisDag(source, assumed).monozygoticGroups[0].memberIds, ['C','D']);
  assert.deepEqual(source, before);
});

test('IR-03: quantitative import asks admission once for the final representation, retaining zero and missing values', () => {
  const calls = [];
  const options = { profile:'plink-fam-quantitative-v1', dataClassification:'clinical',
    quantitative:{traitId:'[Synthetic trait]',unit:'[Synthetic unit]',missingValue:-9},
    admission:{authority:'[Synthetic test]',purpose:'[Final representation regression]',authorize(value,context){
      assert.ok(Object.isFrozen(value)); assert.ok(Object.isFrozen(context));
      calls.push({operation:context.operation,classification:value.dataClassification,conditions:value.conditions?.length??0,
        findings:value.persons.reduce((n,p)=>n+(p.findings?.length??0),0)});
      return !value.conditions?.length && value.persons.every(p=>!p.findings?.length);
    }} };
  const result = importPedigree('F A 0 0 0 0\nF B 0 0 0 -9\nF C 0 0 0 1.25\n',options);
  assert.deepEqual(calls,[{operation:'import',classification:'clinical',conditions:0,findings:0}]);
  assert.deepEqual(result.quantitative.valuesByPerson,{P1:0,P2:null,P3:1.25});
  assert.equal(result.document.conditions,undefined); assert.equal(result.mappings.conditionId,undefined);
  const denied=[];
  assert.throws(()=>importPedigree('F A 0 0 0 0', {...options,admission:{...options.admission,authorize(value,context){denied.push({operation:context.operation,conditions:value.conditions?.length??0});return false;}}}));
  assert.deepEqual(denied,[{operation:'import',conditions:0}]);
  assert.throws(()=>importPedigree('F A 0 0 0 0',{...options,admission:undefined}));
});

test('selected source profile preserves literal identity vocabulary and outcome-specific glyph exemption', () => {
  for (const [value,symbol] of [['trans man','square'],['trans woman','circle'],['gender diverse','diamond'],['gender-diverse','diamond']]) {
    const source=family(['A']);source.persons[0].displaySymbol=symbol;source.persons[0].gender={status:'reported',value,sourceRefs:['S']};
    const before=structuredClone(source);const result=assessPedigreeConformance(source);
    assert.equal(result.diagnostics.find(d=>d.ruleId==='N01').state,'conformant');assert.deepEqual(source,before);
  }
  for (const status of ['spontaneous-loss','termination','ectopic']) {
    const source=family(['A']);source.persons[0].gender={status:'reported',value:'woman',sourceRefs:['S']};source.persons[0].reproductiveOutcome={status,sourceRefs:['S']};
    const result=assessPedigreeConformance(source);assert.equal(result.diagnostics.find(d=>d.ruleId==='N01').state,'inapplicable');
    assert.equal(result.renderedGeometry,'not-assessed');assert.equal(result.clinicalTruth,'not-assessed');
  }
});
