# Blinded synthetic pedigree reading task

Read only the files listed in your own supplied reader directory and its manifest. Do not inspect repository files, other reader directories, coordinator materials, answer keys, previous conversation, web sources, or peer answers. Do not delegate this reading task.

You are reading original artificial family records. Your manifest assigns one representation to each family. For `image-only`, actually open the supplied PNG with the image-viewing tool. For `image-plus-reading`, open the same supplied PNG and read its supplied reading text. For `canonical-text`, read only the supplied canonical JSON. Do not seek another representation of that family.

Answer all 26 supplied questions once. Select choice `a`, `b`, or `c`, or use `abstain` if you cannot determine the answer from your assigned material. Read supplied relationships and observations; do not infer genetic parentage from partnerships or glyphs, or calculate clinical conclusions. A supplied unknown state is different from abstaining because you cannot read the material.

Save one JSON object to the response path provided by the coordinator. Use this structure:

```json
{
  "readerId": "R01",
  "instrumentId": "pedigree-fresh-machine-interpretation-v2",
  "model": {
    "name": "The model name exposed in your session, or unavailable",
    "provider": "The provider exposed in your session, or unavailable",
    "revision": null,
    "temperature": null,
    "reasoningConfiguration": null
  },
  "imageViewing": [
    { "caseId": "F01", "file": "F01.png", "actuallyViewed": true, "problem": null }
  ],
  "answers": [
    { "questionId": "F01.Q01", "choiceId": "a", "confidence": null, "observation": "A short phrase identifying an observed feature, if useful." }
  ],
  "limitations": []
}
```

Use your actual reader ID and actual answers, not the illustrative values. Include imageViewing entries only for your assigned image cases; record unsuccessful viewing honestly. Do not invent model revisions, parameters, timestamps, confidence or successful tool actions. Confidence may remain null; if supplied, use a number from 0 to 1. Observations should be at most 35 words and describe an observed feature, without a private reasoning transcript. Report any missing or unreadable stimulus in limitations and abstain where necessary. Submit before seeing references, discussion or peer results.
