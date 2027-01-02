export type Document = import('../index.d.ts').PedigreeDocument;
export type Admission = import('../index.d.ts').PedigreeAdmissionPolicy;
export type State = 'conformant' | 'partial' | 'unsupported' | 'ambiguous' | 'inapplicable' | 'violation' | 'not-assessed';
export type ProfileDiagnostic = {
    profileId: string;
    profileRevision: number;
    requirementId: string;
    ruleId: string;
    sourceId: string;
    sourceEdition: string;
    sourceUrl: string;
    sourceLocator: string;
    path: string;
    state: State;
    expected: unknown;
    observed: unknown;
    severity: 'info' | 'warning' | 'error';
    reason: string;
    lossAction: 'preserve-source';
};
export type Options = {
    profile?: string;
    revision?: number;
    probandConditionId?: string;
    requestedCapabilities?: string[];
    admission?: Admission;
};
/** @typedef {import('../index.d.ts').PedigreeDocument} Document */
/** @typedef {import('../index.d.ts').PedigreeAdmissionPolicy} Admission */
/** @typedef {'conformant'|'partial'|'unsupported'|'ambiguous'|'inapplicable'|'violation'|'not-assessed'} State */
/** @typedef {{profileId:string, profileRevision:number, requirementId:string, ruleId:string, sourceId:string, sourceEdition:string, sourceUrl:string, sourceLocator:string, path:string, state:State, expected:unknown, observed:unknown, severity:'info'|'warning'|'error', reason:string, lossAction:'preserve-source'}} ProfileDiagnostic */
/** @typedef {{profile?:string, revision?:number, probandConditionId?:string, requestedCapabilities?:string[], admission?:Admission}} Options */
export declare const PEDIGREE_NOTATION_PROFILE: Readonly<{
    id: string;
    revision: number;
}>;
export declare class PedigreeConformanceError extends Error {
    diagnostics: readonly unknown[];
    /** @param {string} message @param {readonly unknown[]} [diagnostics] */
    constructor(message: string, diagnostics?: readonly unknown[]);
}
/**
 * Assess assertions, not geometry or clinical truth. Export admission applies
 * because diagnostics disclose source values; no new permission is introduced.
 * @param {Document} document @param {Options} [options]
 */
export declare function assessPedigreeConformance(document: Document, options?: Options): {
    profileId: string;
    profileRevision: number;
    sourceDocumentId: string;
    sourceSchemaVersion: "0.1.0" | "0.2.0" | "0.3.0";
    structuralValidity: string;
    state: State;
    diagnostics: ProfileDiagnostic[];
    counts: {
        [k: string]: number;
    };
    clinicalTruth: string;
    renderedGeometry: string;
    sourceModified: boolean;
};
