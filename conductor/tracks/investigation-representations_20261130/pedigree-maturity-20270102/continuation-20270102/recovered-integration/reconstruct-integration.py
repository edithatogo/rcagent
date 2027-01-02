"""Reapply the recorded profile integration after temporary-volume loss.

Run once against a fresh explicit-base B merge with A analysis/interchange
retained. This reconstructs edits; it does not recreate lost execution evidence.
"""
from pathlib import Path
import json, sys

root = Path(sys.argv[1])
pkg = root / 'packages/mermaid-clinical-diagrams'

def edit(path, before, after, count=1):
    p = pkg / path
    s = p.read_text()
    assert s.count(before) == count, (path, before, s.count(before))
    p.write_text(s.replace(before, after))

edit('src/analysis-kinship2.mjs', 'projectPedigreeAnalysis', 'projectPedigreeForKinship2', 2)
edit('test/analysis-kinship2.test.mjs', 'projectPedigreeAnalysis', 'projectPedigreeForKinship2')
edit('test/analysis-kinship2.test.mjs', "../src/analysis.mjs", "../src/analysis-kinship2.mjs")
edit('src/analysis-kinship2.mjs', "{ admission: options?.admission, operation: 'export' }", "{ ...(options?.admission === undefined ? {} : { admission: options.admission }), operation: 'export' }")
edit('src/conformance.mjs', '@param {unknown[]} [diagnostics]', '@param {readonly unknown[]} [diagnostics]')
edit('src/conformance.mjs', "{ admission: options.admission, operation: 'export' }", "{ ...(options.admission === undefined ? {} : { admission: options.admission }), operation: 'export' }")
edit('src/conformance.mjs', "['man', 'boy']", "['man', 'boy', 'trans man']")
edit('src/conformance.mjs', "['woman', 'girl']", "['woman', 'girl', 'trans woman']")
edit('src/conformance.mjs', "['nonbinary', 'non-binary', 'gender-diverse']", "['nonbinary', 'non-binary', 'gender-diverse', 'gender diverse']")
edit('src/conformance.mjs', "      emit('N01', `${path}/displaySymbol`, expected === null ? 'ambiguous' : person.displaySymbol === expected ? 'conformant' : 'violation',", "      const outcomeGlyph = ['spontaneous-loss', 'termination', 'ectopic'].includes(person.reproductiveOutcome?.status ?? '');\n      emit('N01', `${path}/displaySymbol`, outcomeGlyph ? 'inapplicable' : expected === null ? 'ambiguous' : person.displaySymbol === expected ? 'conformant' : 'violation',")
edit('src/conformance.mjs', "        expected ?? 'Explicitly understood gender; otherwise preserve uncertainty',", "        outcomeGlyph ? 'Outcome-specific glyph' : expected ?? 'Explicitly understood gender; otherwise preserve uncertainty',")
edit('src/conformance.mjs', "        expected === null ? 'No category is inferred from absent or unrecognised literal gender.'", "        outcomeGlyph ? 'An outcome-specific glyph is not an ordinary gender symbol.' : expected === null ? 'No category is inferred from absent or unrecognised literal gender.'")
edit('src/conformance.mjs', "  const state = ['violation', 'unsupported', 'ambiguous', 'partial', 'not-assessed', 'conformant', 'inapplicable'].find(item => diagnostics.some(d => d.state === item));", "  /** @type {State[]} */\n  const precedence = ['violation', 'unsupported', 'ambiguous', 'partial', 'not-assessed', 'conformant', 'inapplicable'];\n  const state = precedence.find(item => diagnostics.some(d => d.state === item)) ?? 'not-assessed';")
edit('src/interchange-profiles.mjs', '{ admission, operation }', '{ ...(admission === undefined ? {} : { admission }), operation }')
edit('src/interchange-profiles.mjs', '@param {Document} document @param {ProfileOptions} options @returns {ProfiledExportResult}', '@param {unknown} input @param {ProfileOptions} options @returns {ProfiledExportResult}')
edit('src/interchange-profiles.mjs', 'export function exportProfiledPedigree(document, options)', 'export function exportProfiledPedigree(input, options)')
edit('src/interchange-profiles.mjs', "(exportPedigree(document, { ...base, allowLoss: true }));", "(exportPedigree(input, { ...base, allowLoss: true }));\n  // The legacy adapter has validated and admitted the complete canonical source.\n  const document = /** @type {Document} */ (input);")
edit('src/interchange.mjs', "import { validatePedigree } from './pedigree.mjs';", "import { validatePedigree } from './pedigree.mjs';\nimport { exportProfiledPedigree, importProfiledPedigree } from './interchange-profiles.mjs';")
edit('src/interchange.mjs', "Partial<import('../index.d.ts').PedigreeExportOptions>", "Partial<import('../index.d.ts').PedigreeExportOptions> | import('./interchange-profiles.mjs').ProfileOptions")
edit('src/interchange.mjs', "  record(options, 'Export options'); const document = checked(input, options.admission, 'export');", "  record(options, 'Export options');\n  if (Object.hasOwn(options, 'profile')) {\n    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');\n    return exportProfiledPedigree(input, options);\n  }\n  const document = checked(input, options.admission, 'export');")
edit('src/interchange.mjs', "Partial<import('../index.d.ts').PedigreeImportOptions>", "Partial<import('../index.d.ts').PedigreeImportOptions> | import('./interchange-profiles.mjs').ProfileOptions")
edit('src/interchange.mjs', "  record(options, 'Import options');", "  record(options, 'Import options');\n  if (Object.hasOwn(options, 'profile')) {\n    if (!('profile' in options) || typeof options.profile !== 'string') throw new PedigreeInterchangeError('Profile must be a string');\n    return importProfiledPedigree(input, options);\n  }")
edit('src/index.mjs', "export { assessPedigreeConformance }", "export { assessPedigreeConformance, PEDIGREE_NOTATION_PROFILE, PedigreeConformanceError }")
p=pkg/'src/index.mjs';p.write_text(p.read_text()+"export { projectPedigreeForKinship2, PEDIGREE_ANALYSIS_PROFILE, PedigreeAnalysisError, createKinship2Request, acceptKinship2Result, pedigreeInverseLimit } from './analysis-kinship2.mjs';\nexport { PEDIGREE_INTERCHANGE_PROFILES, getPedigreeInterchangeProfile, exportProfiledPedigree, importProfiledPedigree, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion } from './interchange-profiles.mjs';\n")
p=pkg/'index.d.ts';s=p.read_text();a=s.index('export type PedigreeConformanceProfile');b=s.index('export interface PedigreeAnalysisAssumptions',a)
s=s[:a]+"export { assessPedigreeConformance, PEDIGREE_NOTATION_PROFILE, PedigreeConformanceError } from './src/conformance.mjs';\nexport type { State as PedigreeConformanceState, ProfileDiagnostic as PedigreeProfileDiagnostic, Options as PedigreeConformanceOptions } from './src/conformance.mjs';\nexport type PedigreeConformanceResult = ReturnType<typeof import('./src/conformance.mjs').assessPedigreeConformance>;\n\n"+s[b:]
s += "\nexport { projectPedigreeForKinship2, PEDIGREE_ANALYSIS_PROFILE, PedigreeAnalysisError, createKinship2Request, acceptKinship2Result, pedigreeInverseLimit } from './src/analysis-kinship2.mjs';\nexport type { AnalysisOptions as PedigreeKinship2AnalysisOptions, EngineOptions as PedigreeEngineOptions, EngineResult as PedigreeEngineResult } from './src/analysis-kinship2.mjs';\nexport { PEDIGREE_INTERCHANGE_PROFILES, getPedigreeInterchangeProfile, exportProfiledPedigree, importProfiledPedigree, reconstructPedigreeFromReceipt, assessGedcomParentageAssertion } from './src/interchange-profiles.mjs';\nexport type { ProfileOptions as PedigreeProfileOptions, ConversionReceipt as PedigreeConversionReceipt, ProfiledExportResult as PedigreeProfiledExportResult, ProfiledImportResult as PedigreeProfiledImportResult } from './src/interchange-profiles.mjs';\n"
s=s.replace('export function exportPedigree(document:', "export function exportPedigree(document: PedigreeDocument, options: import('./src/interchange-profiles.mjs').ProfileOptions): import('./src/interchange-profiles.mjs').ProfiledExportResult;\nexport function exportPedigree(document:",1)
s=s.replace('export function importPedigree(input:', "export function importPedigree(input: unknown, options: import('./src/interchange-profiles.mjs').ProfileOptions & Pick<PedigreeImportOptions, 'dataClassification'>): import('./src/interchange-profiles.mjs').ProfiledImportResult;\nexport function importPedigree(input:",1)
p.write_text(s)
edit('test/types/consumer.mts', "profile: 'nsgc-2025corr-assertions-v1'", "profile: 'nsgc-2025corr-source-assertions', revision: 1")
edit('test/types/consumer.mts', 'conformance.results[0]', 'conformance.diagnostics[0]')
edit('test/types/consumer.mts', "{ profile: 'nsgc-complete' }", "{ profile: 4 }")
edit('test/public-profiles.test.mjs', 'result.structuralValid, true', "result.structuralValidity, 'valid'")
edit('test/public-profiles.test.mjs', "'nsgc-2025corr-assertions-v1'", "'nsgc-2025corr-source-assertions'")
edit('test/public-profiles.test.mjs', "result.results.find(row => row.requirementId === 'NP-GEOMETRY')", "result.diagnostics.find(row => row.ruleId === 'N13')")
edit('test/public-profiles.test.mjs', "  assert.equal(result.status, 'partial');", "  assert.equal(result.renderedGeometry, 'not-assessed');\n  assert.equal(result.clinicalTruth, 'not-assessed');")
edit('test/public-profiles.test.mjs', "}).status, 'conformant'", "}).state, 'unsupported'")
print('Reconstructed profile integration; no lost execution receipts recreated.')
