/** Eager detector for Mermaid's optional plugin discovery. */
export const detectPedigree = text => /^\s*pedigree-beta(?:\s|$)/u.test(text);
export default detectPedigree;
