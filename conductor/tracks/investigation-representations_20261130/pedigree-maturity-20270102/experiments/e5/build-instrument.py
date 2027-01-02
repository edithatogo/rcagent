"""Author original sources and literal oracles; never derive answers from rendering."""
from pathlib import Path
import hashlib
import json
import random

HERE = Path(__file__).resolve().parent
seed = 20270102
rng = random.Random(seed)
cases = []
answers = []


def source(case_id, people):
    lines = ['pedigree-beta', 'data synthetic', 'id ' + case_id,
             'title "[Synthetic family ' + case_id + ']"',
             'accTitle "Synthetic family ' + case_id + '"',
             'source S "[Original artificial family source]"']
    for i, name in enumerate(people):
        lines.append('person ' + name + ' "[' + name + ']" symbol=' + ['square', 'circle', 'diamond'][i % 3] + ' source=S')
    return lines


def union(lines, id, a, b, extra=''):
    lines.append(f'union {id} {a} {b} certainty=reported {extra} source=S'.replace('  ', ' '))


def edge(lines, a, b, role='paternal', kind='genetic', extra=''):
    role_text = ' role=' + role if role else ''
    lines.append(f'parent E_{a}_{b} {a} -> {b} kind={kind} certainty=reported{role_text} {extra} source=S'.replace('  ', ' '))


def couple_children(lines, id, a, b, children):
    union(lines, id, a, b)
    for child in children:
        edge(lines, a, child, extra='union=' + id)
        edge(lines, b, child, role='maternal', extra='union=' + id)


def finish(id, template, lines, questions):
    question_rows = []
    for i, (prompt, correct, distractors, rationale, critical) in enumerate(questions, 1):
        qid = id + '.Q' + str(i).zfill(2)
        options = [correct, *distractors]
        rng.shuffle(options)
        choices = [{'id': chr(97 + j), 'label': value} for j, value in enumerate(options)]
        question_rows.append({'id': qid, 'prompt': prompt, 'choices': choices})
        answers.append({'questionId': qid, 'caseId': id, 'choiceId': chr(97 + options.index(correct)), 'expectedMeaning': correct, 'rationale': rationale, 'criticalMisreadEndpoint': critical})
    cases.append({'id': id, 'templateId': template, 'title': 'Synthetic family ' + id, 'source': '\n'.join(lines) + '\n', 'questions': question_rows})


lines = source('F01', 'ABCDEFGH')
couple_children(lines, 'U1', 'A', 'B', 'CDE')
couple_children(lines, 'U2', 'C', 'F', 'GH')
finish('F01', 'three-sibling-branch-and-two-grandchildren', lines, [
    ('Which people are explicitly supplied as genetic parents of H?', 'C and F', ['A and B', 'D and E'], 'The two source parentage assertions into H are C→H and F→H.', True),
    ('Which pair are the supplied genetic grandparents of G through C?', 'A and B', ['A and F', 'D and E'], 'A and B are genetic parents of C, which is a genetic parent of G.', False),
    ('Which person shares both supplied genetic parents with G?', 'H', ['D', 'E'], 'G and H share the supplied C/F parent pair.', False),
    ('What relationship from A to H follows the supplied two-generation path?', 'Grandparent through C', ['Direct genetic parent', 'No supplied ancestry path'], 'A→C→H is a two-generation source path.', False),
])

lines = source('F02', 'ABCDEFGHI')
couple_children(lines, 'U1', 'A', 'B', 'CD')
couple_children(lines, 'U2', 'D', 'E', 'F')
union(lines, 'U3', 'C', 'F', extra='consanguinity=present')
edge(lines, 'C', 'G', extra='union=U3')
edge(lines, 'F', 'G', role='maternal', extra='union=U3')
couple_children(lines, 'U4', 'G', 'H', 'I')
finish('F02', 'avuncular-reconnection-with-descendant-branch', lines, [
    ('Which pair has explicitly supplied consanguinity?', 'C and F', ['A and B', 'G and H'], 'Only U3 has an explicit present consanguinity observation.', False),
    ('Who are the supplied genetic parents of F?', 'D and E', ['A and B', 'C and G'], 'D→F and E→F are the supplied parentage assertions.', True),
    ('Who are the supplied genetic parents of G?', 'C and F', ['D and E', 'G and H'], 'C→G and F→G are distinct from G/H parents of I.', True),
])

lines = source('F03', 'ABCDEFGHI')
couple_children(lines, 'U1', 'A', 'B', 'CDEF')
couple_children(lines, 'U2', 'C', 'G', 'HI')
lines += ['multipleBirth M1 C,D zygosity=monozygotic source=S',
          'multipleBirth M2 E,F zygosity=dizygotic source=S',
          'multipleBirth M3 H,I zygosity=unknown source=S']
finish('F03', 'two-generation-three-multiple-birth-groups', lines, [
    ('Which pair has explicitly supplied monozygosity?', 'C and D', ['E and F', 'H and I'], 'M1 is monozygotic; M2 is dizygotic; M3 has unknown zygosity.', True),
    ('What zygosity is supplied for H and I?', 'Unknown', ['Monozygotic', 'Dizygotic'], 'The supplied M3 zygosity is unknown.', True),
    ('Does the supplied monozygotic group include E?', 'No; E is in the separate dizygotic pair', ['Yes; all four children of A/B are monozygotic', 'E has no multiple-birth assertion'], 'E belongs to M2 rather than M1.', False),
])

lines = source('F04', 'ABCDEFGHI')
couple_children(lines, 'U1', 'A', 'B', 'CD')
union(lines, 'U2', 'E', 'F')
edge(lines, 'E', 'C', role=None, kind='adoptive', extra='union=U2')
edge(lines, 'F', 'C', role=None, kind='adoptive', extra='union=U2')
lines.append('adoption C status=adopted-in source=S')
couple_children(lines, 'U3', 'C', 'G', 'H')
edge(lines, 'I', 'H', role=None, kind='social')
finish('F04', 'adopted-branch-with-next-generation-social-parent', lines, [
    ('Which pair is supplied as genetic parents of C?', 'A and B', ['E and F', 'B and E'], 'The E/F assertions are adoptive; A/B assertions are genetic.', True),
    ('Who has the explicitly supplied social-parentage relationship to H?', 'I', ['G', 'F'], 'I→H is social; C/G→H are genetic.', True),
    ('For which person is an adopted-in observation supplied?', 'C only', ['H only', 'Both C and H'], 'Only C has an adopted-in observation; H has none.', False),
])

lines = source('F05', 'ABCDEFGHI')
edge(lines, 'I', 'A')
edge(lines, 'A', 'E', extra='contribution=sperm donor=true')
edge(lines, 'B', 'E', role='maternal', extra='contribution=oocyte donor=false')
edge(lines, 'C', 'E', role=None, kind='gestational', extra='gestationalRole=carrier')
edge(lines, 'D', 'E', role=None, kind='social')
edge(lines, 'F', 'G', extra='contribution=sperm donor=true')
edge(lines, 'E', 'G', role='maternal', extra='contribution=oocyte donor=false')
edge(lines, 'H', 'G', role=None, kind='gestational', extra='gestationalRole=carrier')
lines += ['reproduction R1 "[Artificial event one]" method=ivf children=E parentages=E_A_E,E_B_E,E_C_E source=S',
          'reproduction R2 "[Artificial event two]" method=ivf children=G parentages=E_F_G,E_E_G,E_H_G source=S']
finish('F05', 'two-generation-assisted-reproduction-events', lines, [
    ('Who is explicitly supplied as a donor in the event producing G?', 'F', ['E', 'H'], 'F→G carries donor=true; E→G carries donor=false; H→G is gestational.', True),
    ('Who is explicitly supplied as the non-genetic gestational carrier for E?', 'C', ['B', 'D'], 'C→E is gestational carrier parentage, distinct from B genetic and D social.', True),
    ('Does the supplied H→G relationship itself establish genetic parentage?', 'No; it is a gestational-carrier assertion only', ['Yes; every gestational carrier is represented as genetic', 'Yes; H and F are the two genetic contributors'], 'H→G has kind gestational; the explicit genetic parents are E/F.', True),
    ('What ancestry path from I to E is explicitly supplied?', 'I→A→E, a grandparent path', ['I→E directly', 'There is no supplied ancestry path'], 'I is a supplied genetic parent of A, which is a supplied genetic parent of E.', False),
])

lines = source('F06', 'ABCDEFGH')
couple_children(lines, 'U1', 'A', 'B', 'CDEF')
couple_children(lines, 'U2', 'A', 'G', 'H')
lines += ['pregnancy C status=ongoing source=S', 'pregnancy D status=spontaneous-loss source=S',
          'pregnancy E status=termination source=S', 'pregnancy F status=stillbirth source=S',
          'pregnancy H status=live-birth source=S', 'termination U1 status=divorced source=S',
          'date U1 termination status=reported value="2022" source=S']
finish('F06', 'two-unions-with-distinct-pregnancy-outcomes', lines, [
    ('Which supplied outcomes distinguish D and E?', 'D spontaneous loss; E termination', ['D termination; E spontaneous loss', 'Both ongoing pregnancy'], 'D/E have these separate explicit reproductive-outcome records.', True),
    ('Which reproductive outcome is supplied for F?', 'Stillbirth', ['Ongoing pregnancy', 'Ectopic pregnancy'], 'F has an explicit stillbirth outcome.', True),
    ('Which supplied union is explicitly terminated?', 'U1 between A and B', ['U2 between A and G', 'Both U1 and U2'], 'U1 alone has supplied divorced termination; U2 does not.', False),
])

lines = source('F07', 'ABCDEFGH')
couple_children(lines, 'U1', 'A', 'B', 'CD')
couple_children(lines, 'U2', 'C', 'E', 'F')
couple_children(lines, 'U3', 'D', 'G', 'H')
lines += ['condition K "[Artificial condition K]" source=S', 'condition L "[Artificial condition L]" source=S', 'shadeConditions K,L',
          'finding CK C "[K observation]" status=absent condition=K carrier=carrier source=S',
          'finding FK F "[K observation]" status=present condition=K clinical=symptomatic source=S',
          'finding FL F "[L observation]" status=unknown condition=L source=S',
          'finding HL H "[L observation]" status=absent condition=L source=S',
          'molecular MF F "[Artificial molecular annotation]" status=reported gene="SYNTH_GENE2" variant="SYNTH_VARIANT2" zygosity="heterozygous" condition=K source=S']
finish('F07', 'two-descendant-branches-with-condition-specific-observations', lines, [
    ('What finding status is supplied for F and condition K?', 'Present', ['Absent', 'Unknown'], 'FK is present and is distinct from the unknown L observation.', True),
    ('What carrier status is explicitly supplied for C and condition K?', 'Carrier', ['Non-carrier', 'No carrier status is supplied'], 'CK supplies carrier=carrier separately from its absent condition finding.', False),
    ('What does the text SYNTH_VARIANT2 represent here?', 'A literal supplied molecular annotation', ['A computed pathogenicity classification', 'A computed recurrence-risk estimate'], 'The renderer preserves the supplied molecular-result text and does not perform diagnosis.', True),
])

lines = source('F08', 'ABCDEFGH')
couple_children(lines, 'U1', 'A', 'B', 'C')
couple_children(lines, 'U2', 'D', 'E', 'F')
union(lines, 'U3', 'C', 'G')
edge(lines, 'C', 'H', role='maternal')
lines += ['hypothesis SC1 "[Artificial scenario one]" source=S', 'hypothesis SC2 "[Artificial scenario two]" source=S',
          'parent E_F_H F -> H kind=genetic certainty=uncertain role=paternal hypothesis=SC1 source=S',
          'parent E_G_H G -> H kind=genetic certainty=uncertain role=paternal hypothesis=SC2 source=S']
finish('F08', 'two-ancestral-branches-and-unresolved-partner-parentage', lines, [
    ('Which genetic relationship into H is supplied as reported outside a hypothesis?', 'C→H', ['F→H', 'G→H'], 'C→H is reported; F/G→H are uncertain, scenario-specific assertions.', True),
    ('Are F and G simultaneously established genetic parents of H?', 'No; they remain separate uncertain candidates', ['Yes; both are established', 'Only G is established because of union U3'], 'SC1 and SC2 remain separate hypotheses, not simultaneous established parents.', True),
    ('Does the supplied C/G union itself settle G as the genetic parent of H?', 'No; the genetic assertion remains uncertain in SC2', ['Yes; a union always establishes genetic parentage', 'Yes; SC1 is thereby removed'], 'A partnership does not promote an uncertain genetic-parent assertion to reported fact.', True),
])

assert len(cases) == 8 and len(answers) == 26
for case in cases:
    names = {line.split()[1] for line in case['source'].splitlines() if line.startswith('person ')}
    links = {name: set() for name in names}
    for line in case['source'].splitlines():
        words = line.split()
        if words[0] == 'parent':
            a, b = words[2], words[4]
        elif words[0] == 'union':
            a, b = words[2], words[3]
        else:
            continue
        links[a].add(b); links[b].add(a)
    reached, pending = set(), [next(iter(names))]
    while pending:
        name = pending.pop()
        if name not in reached:
            reached.add(name); pending.extend(links[name] - reached)
    assert len(names) >= 8 and reached == names, 'No isolated padding or legacy-size topology admitted'
    case['authoredPersonCount'] = len(names)
instrument = {'schemaVersion': 1, 'instrumentId': 'pedigree-fresh-machine-interpretation-v2', 'phase': 'content-freeze-before-native-asset-preparation', 'seed': seed, 'randomisation': 'Python random.Random(seed).shuffle used only to permute prespecified answer choices; no outcome-adaptive selection', 'purpose': 'Synthetic machine interpretation; no human or clinical validation claim', 'cases': cases}
key = {'schemaVersion': 1, 'instrumentId': instrument['instrumentId'], 'authorship': 'Original literal expected answers authored from supplied synthetic source before rendering or reader observation', 'answers': answers}
allocations = []
modalities = ['image-only', 'image-plus-reading', 'canonical-text']
for reader in range(3):
    order = list(range(8)); random.Random(seed + reader + 1).shuffle(order)
    allocations.append({'readerId': 'R' + str(reader + 1).zfill(2), 'caseOrder': [cases[i]['id'] for i in order], 'assignments': [{'caseId': cases[i]['id'], 'modality': modalities[(i + reader) % 3]} for i in order]})
for name, value in [('instrument-v2.json', instrument), ('answer-key-v2.json', key), ('allocation-v2.json', {'schemaVersion': 1, 'instrumentId': instrument['instrumentId'], 'readers': allocations})]:
    with (HERE / name).open('x') as handle:
        handle.write(json.dumps(value, indent=2) + '\n')
print(json.dumps({'cases': len(cases), 'questions': len(answers), 'counts': [case['authoredPersonCount'] for case in cases], 'criticalQuestions': sum(answer['criticalMisreadEndpoint'] for answer in answers)}))
