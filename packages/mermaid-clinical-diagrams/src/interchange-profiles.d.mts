export type Document = import('../index.d.ts').PedigreeDocument;
export type HostOptions = import('../index.d.ts').PedigreeHostOptions;
export type ExportOptions = import('../index.d.ts').PedigreeExportOptions;
export type ImportOptions = import('../index.d.ts').PedigreeImportOptions;
export type ExportResult = import('../index.d.ts').PedigreeExportResult;
export type ImportResult = import('../index.d.ts').PedigreeImportResult;
export type Quantitative = {
    traitId: string;
    unit: string;
    missingValue: number;
    valuesByPerson?: Record<string, number | null>;
    sourceRefs?: string[];
};
export type ProfileOptions = Partial<ExportOptions & ImportOptions> & {
    profile: string;
    revision?: number;
    quantitative?: Quantitative;
};
export type ProfileImportOptions = ProfileOptions & Pick<ImportOptions, 'dataClassification'>;
export type ConversionReceipt = {
    schemaVersion: string;
    profile: string;
    profileRevision: number;
    sourceSchemaVersion: string;
    nativeTargetLossless: boolean;
    equality: string;
    canonicalSource: Document;
    mappings: Partial<ExportOptions>;
    quantitative?: Quantitative;
    losses: import('../index.d.ts').PedigreeDiagnostic[];
};
export type ProfiledExportResult = ExportResult & {
    profile: string;
    profileRevision: number;
    receipt: ConversionReceipt;
};
export type ProfiledImportResult = ImportResult & {
    profile: string;
    profileRevision: number;
    sourcePreserved: unknown;
    limits: string;
    quantitative?: Quantitative;
};
export type GedcomAssertion = {
    profile: string;
    dataClassification: string;
    familyId: string;
    childId: string;
    familyRolePointers: Partial<Record<'HUSB' | 'WIFE', string>>;
    pedigree: string;
    sourceRefs: string[];
};
/** Named capabilities; unsupported entries are not successful empty adapters. */
export declare const PEDIGREE_INTERCHANGE_PROFILES: readonly (Readonly<{
    id: "plink-fam-categorical-v1";
    revision: 1;
    format: "plink-fam";
    state: "supported";
    scope: "Six columns; one categorical finding";
    source: "https://www.cog-genomics.org/plink/1.9/formats#fam";
}> | Readonly<{
    id: "plink-fam-quantitative-v1";
    revision: 1;
    format: "plink-fam";
    state: "supported";
    scope: "Six columns; quantitative sidecar and explicit missing sentinel";
    source: "https://www.cog-genomics.org/plink/1.9/formats#fam";
}> | Readonly<{
    id: "phenopackets-v2-pedigree-json-v1";
    revision: 1;
    format: "phenopackets-v2";
    state: "supported";
    scope: "Six-field Pedigree component; JSON enum strings";
    source: "https://github.com/ga4gh/phenopacket-schema/tree/dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae";
}> | Readonly<{
    id: "phenopackets-v2-pedigree-compatible-v1";
    revision: 1;
    format: "phenopackets-v2";
    state: "supported";
    scope: "Existing component numeric enum import compatibility";
    source: "https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html";
}> | Readonly<{
    id: "plink-ped-map-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Genotype-bearing PED/MAP is not FAM";
    source: "https://www.cog-genomics.org/plink/1.9/formats#ped";
}> | Readonly<{
    id: "phenopackets-v2-full-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Complete Phenopacket/Family validation is not component validation";
    source: "https://phenopacket-schema.readthedocs.io/en/stable/index.html";
}> | Readonly<{
    id: "gedcom7-full-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "GEDCOM 7.0.18 full parsing unsupported; assertion review separate";
    source: "https://gedcom.io/specifications/FamilySearchGEDCOMv7.html";
}> | Readonly<{
    id: "fhir-r5-family-history-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "FHIR R5 5.0.0 FamilyMemberHistory";
    source: "https://hl7.org/fhir/R5/familymemberhistory.html";
}> | Readonly<{
    id: "ga4gh-fhir-pedigree-0.1-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Experimental draft 0.1.0 CI build on FHIR 4.0.1; not normative";
    source: "https://ga4gh.github.io/pedigree-fhir-ig/";
}>)[];
/** @param {string} id */
export declare function getPedigreeInterchangeProfile(id: string): {
    id: "plink-fam-categorical-v1";
    revision: 1;
    format: "plink-fam";
    state: "supported";
    scope: "Six columns; one categorical finding";
    source: "https://www.cog-genomics.org/plink/1.9/formats#fam";
} | {
    id: "plink-fam-quantitative-v1";
    revision: 1;
    format: "plink-fam";
    state: "supported";
    scope: "Six columns; quantitative sidecar and explicit missing sentinel";
    source: "https://www.cog-genomics.org/plink/1.9/formats#fam";
} | {
    id: "phenopackets-v2-pedigree-json-v1";
    revision: 1;
    format: "phenopackets-v2";
    state: "supported";
    scope: "Six-field Pedigree component; JSON enum strings";
    source: "https://github.com/ga4gh/phenopacket-schema/tree/dd70d53b2c1dfd5ab6ac25b1b4b422b7be90a6ae";
} | {
    id: "phenopackets-v2-pedigree-compatible-v1";
    revision: 1;
    format: "phenopackets-v2";
    state: "supported";
    scope: "Existing component numeric enum import compatibility";
    source: "https://phenopacket-schema.readthedocs.io/en/stable/pedigree.html";
} | {
    id: "plink-ped-map-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Genotype-bearing PED/MAP is not FAM";
    source: "https://www.cog-genomics.org/plink/1.9/formats#ped";
} | {
    id: "phenopackets-v2-full-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Complete Phenopacket/Family validation is not component validation";
    source: "https://phenopacket-schema.readthedocs.io/en/stable/index.html";
} | {
    id: "gedcom7-full-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "GEDCOM 7.0.18 full parsing unsupported; assertion review separate";
    source: "https://gedcom.io/specifications/FamilySearchGEDCOMv7.html";
} | {
    id: "fhir-r5-family-history-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "FHIR R5 5.0.0 FamilyMemberHistory";
    source: "https://hl7.org/fhir/R5/familymemberhistory.html";
} | {
    id: "ga4gh-fhir-pedigree-0.1-v1";
    revision: 1;
    format: null;
    state: "unsupported";
    scope: "Experimental draft 0.1.0 CI build on FHIR 4.0.1; not normative";
    source: "https://ga4gh.github.io/pedigree-fhir-ig/";
};
/** Canonical sidecar permits source reconstruction; the native target stays lossy. @param {unknown} input @param {ProfileOptions} options @returns {ProfiledExportResult} */
export declare function exportProfiledPedigree(input: unknown, options: ProfileOptions): ProfiledExportResult;
/** @param {unknown} input @param {ProfileImportOptions} options @returns {ProfiledImportResult} */
export declare function importProfiledPedigree(input: unknown, options: ProfileImportOptions): ProfiledImportResult;
/** Recompute the projection to check receipt consistency; not authentication. @param {unknown} data @param {ConversionReceipt} receipt @param {HostOptions} options */
export declare function reconstructPedigreeFromReceipt(data: unknown, receipt: ConversionReceipt, { admission }?: HostOptions): import("../index.d.ts").PedigreeDocument;
/** Review a bounded already-parsed GEDCOM assertion; not a GEDCOM file importer. @param {GedcomAssertion} assertion */
export declare function assessGedcomParentageAssertion(assertion: GedcomAssertion): {
    profile: string;
    profileRevision: number;
    source: GedcomAssertion;
    geneticEdges: never[];
    inferredSex: never[];
    state: string;
    diagnostics: {
        code: string;
        path: string;
        message: string;
    }[];
    sourceLocators: string[];
    nextAction: string;
};
