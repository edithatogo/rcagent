# Windows checkout of preserved CM01 evidence

The Windows Quality job on publication commit `a4fead0ce3b6c7227cde170bc63556c2e74507f5` stopped at checkout with Git exit 128 because an existing historical snapshot path exceeded the default Git-for-Windows path limit. No validation test ran in that job. The log identifies GitHub test-merge `4660029ee203f4a33cc10ca81fc74fa64d62bfe4`; that is not an actual PR merge.

The four-line repair enables `core.longpaths` on the hosted Windows runner before checkout. It preserves every archived path and keeps the validation matrix, command sequence, action pins, permissions and thresholds unchanged. It follows the documented [Git-for-Windows configuration](https://gitforwindows.org/faq).

Three exact-scope agent reviews approve the repair for hosted verification; their findings and limits are in [review-disposition.json](review-disposition.json). No fixed-head Windows success is claimed by this pre-execution record. The manuscript and all reviewed publication exports are unchanged.
