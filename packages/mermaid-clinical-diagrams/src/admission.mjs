const operations = new Set(['validate', 'parse', 'layout', 'render', 'serialize', 'deserialize', 'import', 'export']);

function freeze(value) {
  if (value !== null && typeof value === 'object') {
    for (const child of Object.values(value)) freeze(child);
    Object.freeze(value);
  }
  return value;
}

/**
 * A host decision seam, not a declaration-based privacy or consent verifier.
 * No clinical document reaches a default renderer/exporter. The calling host
 * owns authorisation, storage, disclosure, logging and any permitted egress.
 */
export function checkPedigreeAdmission(document, policy, operation = 'validate') {
  if (document.dataClassification === 'synthetic') return [];
  const denied = (code, message) => [{ code, path: '/dataClassification', message }];
  if (document.dataClassification !== 'clinical') return denied('UNSUPPORTED_DATA_CLASSIFICATION', 'Unsupported pedigree data classification.');
  if (!operations.has(operation)) return denied('INVALID_ADMISSION_OPERATION', 'The host must identify a supported pedigree operation.');
  if (!policy || typeof policy !== 'object' || typeof policy.authorize !== 'function'
    || ![policy.authority, policy.purpose].every(value => typeof value === 'string' && value.trim().length > 0 && value.length <= 512 && !/[\u0000-\u001f\u007f]/u.test(value))) {
    return denied('CLINICAL_ADMISSION_REQUIRED', 'Clinical pedigree input requires an explicit host authority, purpose and synchronous authorisation policy.');
  }
  const encoded = JSON.stringify(document);
  if (encoded.length > 1_048_576) return denied('CLINICAL_ADMISSION_BOUNDS', 'Clinical admission is limited to 1,048,576 UTF-16 code units.');
  const snapshot = freeze(JSON.parse(encoded));
  const context = Object.freeze({ operation, authority: policy.authority, purpose: policy.purpose });
  try {
    const decision = policy.authorize(snapshot, context);
    if (decision instanceof Promise) decision.catch(() => {});
    if (decision !== true) return denied('CLINICAL_ADMISSION_DENIED', 'The host did not explicitly authorise this document and operation.');
  } catch {
    return denied('CLINICAL_ADMISSION_DENIED', 'The host authorisation policy failed; no clinical output was admitted.');
  }
  return [];
}

export function assertPedigreeAdmission(document, policy, operation) {
  const diagnostics = checkPedigreeAdmission(document, policy, operation);
  if (diagnostics.length) {
    const error = new Error(diagnostics[0].message);
    error.name = 'PedigreeAdmissionError'; error.diagnostics = diagnostics; throw error;
  }
}
