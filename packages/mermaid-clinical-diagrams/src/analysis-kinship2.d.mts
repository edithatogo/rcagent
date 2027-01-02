export type Document = import('../index.d.ts').PedigreeDocument;
export type Parentage = import('../index.d.ts').PedigreeParentage;
export type Admission = import('../index.d.ts').PedigreeAdmissionPolicy;
export type AnalysisOptions = {
    inheritance: 'diploid-autosomal';
    founderAssumption: 'unrelated-noninbred';
    hypothesisId?: string;
    admission?: Admission;
};
export type EngineOptions = AnalysisOptions & {
    sexByPerson: Record<string, 'male' | 'female' | 'unknown'>;
    parentSlots?: Record<string, {
        paternal: string;
        maternal: string;
    }>;
};
/** @typedef {import('../index.d.ts').PedigreeDocument} Document */
/** @typedef {import('../index.d.ts').PedigreeParentage} Parentage */
/** @typedef {import('../index.d.ts').PedigreeAdmissionPolicy} Admission */
/** @typedef {{inheritance:'diploid-autosomal', founderAssumption:'unrelated-noninbred', hypothesisId?:string, admission?:Admission}} AnalysisOptions */
/** @typedef {AnalysisOptions & {sexByPerson:Record<string,'male'|'female'|'unknown'>, parentSlots?:Record<string,{paternal:string,maternal:string}>}} EngineOptions */
export declare const PEDIGREE_ANALYSIS_PROFILE: Readonly<{
    id: "explicit-diploid-autosomal-v1";
    revision: 1;
}>;
export declare class PedigreeAnalysisError extends Error {
    diagnostics: {
        code: string;
        path: string;
        message: string;
    }[];
    /** @param {string} code @param {string} path @param {string} message */
    constructor(code: string, path: string, message: string);
}
/**
 * A thin projection, not a kinship algorithm. Only selected explicit genetic
 * assertions enter the autosomal DAG; supplied facts remain in the sidecar.
 * @param {Document} document @param {AnalysisOptions} options
 */
export declare function projectPedigreeForKinship2(document: Document, options: AnalysisOptions): {
    profile: "explicit-diploid-autosomal-v1";
    revision: number;
    sourceDocumentId: string;
    ids: string[];
    edges: import("../index.d.ts").PedigreeParentage[];
    founders: string[];
    monozygoticGroups: string[][];
    selectedHypothesis: string | null;
    excludedAssertions: {
        path: string;
        reason: string;
        assertion: Parentage;
    }[];
    assumptions: {
        inheritance: "diploid-autosomal";
        founderAssumption: "unrelated-noninbred";
        missingParentPolicy: string;
        genotypeEstimated: boolean;
    };
    canonicalSource: import("../index.d.ts").PedigreeDocument;
    limits: string;
};
/** @param {Document} document @param {EngineOptions} options */
export declare function createKinship2Request(document: Document, options: EngineOptions): {
    profile: "explicit-diploid-autosomal-v1";
    revision: number;
    sourceDocumentId: string;
    ids: string[];
    edges: import("../index.d.ts").PedigreeParentage[];
    founders: string[];
    monozygoticGroups: string[][];
    selectedHypothesis: string | null;
    excludedAssertions: {
        path: string;
        reason: string;
        assertion: Parentage;
    }[];
    assumptions: {
        inheritance: "diploid-autosomal";
        founderAssumption: "unrelated-noninbred";
        missingParentPolicy: string;
        genotypeEstimated: boolean;
    };
    canonicalSource: import("../index.d.ts").PedigreeDocument;
    limits: string;
    engine: string;
    engineInterface: string;
    requestIdentity: string;
    rows: {
        id: string;
        father: string | null;
        mother: string | null;
        sex: number;
    }[];
    relation: {
        id1: string | undefined;
        id2: string;
        code: number;
    }[];
    mappings: {
        sexByPerson: Record<string, "female" | "male" | "unknown">;
        parentSlots: Record<string, {
            paternal: string;
            maternal: string;
        }>;
    };
    engineBoundary: string;
};
export type EngineResult = {
    requestIdentity: string;
    ids: string[];
    kinship: number[][];
    engine: {
        name: string;
        version: string;
        source: string;
    };
};
/** @typedef {{requestIdentity:string, ids:string[], kinship:number[][], engine:{name:string,version:string,source:string}}} EngineResult */
/** Validate result identity/conventions, not its independent numerical correctness. @param {Document} document @param {EngineOptions} options @param {EngineResult} result */
export declare function acceptKinship2Result(document: Document, options: EngineOptions, result: EngineResult): {
    request: {
        profile: "explicit-diploid-autosomal-v1";
        revision: number;
        sourceDocumentId: string;
        ids: string[];
        edges: import("../index.d.ts").PedigreeParentage[];
        founders: string[];
        monozygoticGroups: string[][];
        selectedHypothesis: string | null;
        excludedAssertions: {
            path: string;
            reason: string;
            assertion: Parentage;
        }[];
        assumptions: {
            inheritance: "diploid-autosomal";
            founderAssumption: "unrelated-noninbred";
            missingParentPolicy: string;
            genotypeEstimated: boolean;
        };
        canonicalSource: import("../index.d.ts").PedigreeDocument;
        limits: string;
        engine: string;
        engineInterface: string;
        requestIdentity: string;
        rows: {
            id: string;
            father: string | null;
            mother: string | null;
            sex: number;
        }[];
        relation: {
            id1: string | undefined;
            id2: string;
            code: number;
        }[];
        mappings: {
            sexByPerson: Record<string, "female" | "male" | "unknown">;
            parentSlots: Record<string, {
                paternal: string;
                maternal: string;
            }>;
        };
        engineBoundary: string;
    };
    ids: string[];
    kinship: number[][];
    additiveRelationship: number[][];
    inbreeding: number[];
    engine: {
        name: string;
        version: string;
        source: string;
    };
    validation: string;
    independentNumericalQualification: string;
};
/** @param {'kinship-matrix'|'genotype-matrix'|'image'} input */
export declare function pedigreeInverseLimit(input: 'kinship-matrix' | 'genotype-matrix' | 'image'): {
    state: string;
    code: string;
    input: "genotype-matrix" | "image" | "kinship-matrix";
    reason: string;
    alternative: string;
};
