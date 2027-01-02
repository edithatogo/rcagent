# Original synthetic pedigree interpretation exercise

Preparation only: no reader observations or clinical qualification are established.

Use the production diagram and/or its reading alternative. Record each case reading mode, theme and host/browser in response-template.json.
Read the supplied meaning without calculating clinical conclusions. Record uncertainty or disagreement in comments.
The coordinator retains reviewer-key.json and source files separately until responses are recorded.

## Uncertainty and roles

[Default diagram](uncertainty-and-roles-default.svg) · [Dark diagram](uncertainty-and-roles-dark.svg)

### uncertainty-and-roles.roles

Which proband and consultand are supplied?

- a: Proband A; consultand C
- b: Proband C; consultand A
- c: Only a proband is supplied

### uncertainty-and-roles.identified-parent

How is the identified A-to-C genetic relationship recorded?

- a: Reported
- b: Adoptive
- c: Uncertain

### uncertainty-and-roles.partner-parent

Does the partnership establish B as a genetic parent of C?

- a: Yes
- b: No genetic parentage from B to C is supplied
- c: B is an adoptive parent

### uncertainty-and-roles.unknown-slots

Do UC and UD establish the same unidentified person?

- a: Yes
- b: No; these are separate unidentified relationship slots
- c: Both identify B

## Multiple births

[Default diagram](multiple-births-default.svg) · [Dark diagram](multiple-births-dark.svg)

### multiple-births.subgroup

Which members form the supplied monozygotic subgroup of MIX?

- a: C and D
- b: C, D and E
- c: C and E

### multiple-births.excluded-member

Does the monozygotic connector include D?

- a: No
- b: Yes
- c: D is not in the multiple-birth group

### multiple-births.unknown-zygosity

What zygosity is supplied for F and G?

- a: Dizygotic
- b: Unknown
- c: Monozygotic

## Adoption and support

[Default diagram](adoption-and-support-default.svg) · [Dark diagram](adoption-and-support-dark.svg)

### adoption-and-support.parent-types

Which relationships to C are supplied?

- a: A genetic; B adoptive
- b: A adoptive; B genetic
- c: A and B both genetic

### adoption-and-support.support-types

Which relationships to F are supplied?

- a: D genetic; E adoptive
- b: D foster; E social
- c: D and E both adoptive

### adoption-and-support.adoption

Is an adopted-in observation supplied for F?

- a: Yes
- b: Only if D and E are partners
- c: No

## Assisted reproduction

[Default diagram](assisted-reproduction-default.svg) · [Dark diagram](assisted-reproduction-dark.svg)

### assisted-reproduction.donor

Who is explicitly identified as a donor?

- a: B
- b: A
- c: D

### assisted-reproduction.carrier

What does the G marker on C represent here?

- a: An inferred genetic parent
- b: An unknown reproductive role
- c: An explicitly supplied non-genetic gestational carrier

### assisted-reproduction.social-parent

What relationship from D to E is supplied?

- a: Social parentage only
- b: Genetic and gestational parentage
- c: A donor relationship

## Pregnancy outcomes

[Default diagram](pregnancy-outcomes-default.svg) · [Dark diagram](pregnancy-outcomes-dark.svg)

### pregnancy-outcomes.loss

Which outcomes are supplied for B and C?

- a: B spontaneous loss; C termination
- b: B termination; C spontaneous loss
- c: Both spontaneous loss

### pregnancy-outcomes.ectopic

Which record has the supplied ectopic outcome?

- a: C
- b: D
- c: E

### pregnancy-outcomes.stillbirth

Which outcome is supplied for E?

- a: Unknown
- b: Ongoing pregnancy
- c: Stillbirth

## Condition observations

[Default diagram](condition-observations-default.svg) · [Dark diagram](condition-observations-dark.svg)

### condition-observations.carrier

Which supplied condition finding identifies A as a carrier?

- a: L
- b: K
- c: Every selected condition

### condition-observations.presymptomatic

Which supplied condition finding is presymptomatic for A?

- a: L
- b: K
- c: M

### condition-observations.missingness

How do A's M and N findings differ?

- a: Both are absent
- b: M uncertain; N unknown
- c: M unknown; N not recorded

### condition-observations.molecular

What is the status of the variant text c.1A>G in this diagram?

- a: A calculated diagnostic classification
- b: A literal supplied molecular annotation
- c: A computed recurrence risk

## Dates and history

[Default diagram](dates-and-history-default.svg) · [Dark diagram](dates-and-history-dark.svg)

### dates-and-history.age

What age information is supplied for A?

- a: A calculated exact age of 26 years
- b: Unknown age, assessed on 2026-11-12
- c: No age assessment date is supplied

### dates-and-history.sources

Which sources belong to the age and its assessment date?

- a: AGE for the age; DATE for its assessment date
- b: DATE for both
- c: AGE for both

### dates-and-history.relationship

What relationship history is supplied for U?

- a: An ongoing relationship with no end
- b: A calculated divorce date of 2024-01-01
- c: Divorced, with supplied year 2024 and an episode from 2020 to 2024

## Alternative parentage

[Default diagram](alternative-parentage-default.svg) · [Dark diagram](alternative-parentage-dark.svg)

### alternative-parentage.candidates

Which candidate parent is associated with each hypothesis?

- a: H1: B; H2: A
- b: H1: A; H2: B
- c: H1: A and B together

### alternative-parentage.established

Which reported genetic relationship to C is supplied outside a hypothesis?

- a: D to C
- b: A to C
- c: B to C

### alternative-parentage.simultaneous

Are A and B both established genetic parents of C?

- a: Yes
- b: Only if their shapes match
- c: No; they remain separate uncertain candidates

