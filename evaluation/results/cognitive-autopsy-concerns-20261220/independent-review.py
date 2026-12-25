"""Independent, synthetic-only CAW20 review probes; no model or network use."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path('/tmp/rcagent-caw20-20261220')
sys.path.insert(0, str(ROOT))

from tools.cognitive_autopsy_concerns import trace_concern_responses
from tools.evidence_core import canonical_bytes, fingerprint
from tools.faw10_d3_decision_view import assemble_decision_packet

RECEIPT = Path('/tmp/rcagent-caw20-independent-review.json')
TRACKED = [
    'tools/cognitive_autopsy_concerns.py',
    'tests/test_cognitive_autopsy_concerns.py',
    'tests/fixtures/cognitive-autopsy-concerns.json',
    'conductor/research/cognitive-autopsy/caw20-concern-trace-context-20261220.md',
    'conductor/research/cognitive-autopsy/caw20-concern-trace-contract.md',
]
CONSUMED = [
    'tools/faw10_d3_decision_view.py',
    'tools/faw09_d2_timeline.py',
    'tools/faw09_d2_clock.py',
    'tools/faw07_d0_demo.py',
    'tools/evidence_core.py',
    'tools/json_shapes.py',
]
records = []


def snapshot(paths):
    return {
        name: {'sha256': sha256((ROOT / name).read_bytes()).hexdigest(),
               'size_bytes': (ROOT / name).stat().st_size}
        for name in paths
    }


def fixture():
    value = json.loads((ROOT / TRACKED[2]).read_text(encoding='utf-8'))
    case = value['case']
    return case, assemble_decision_packet(case), value['inventory']


def ref(packet, event_id):
    event = next(item for item in packet['events'] if item['event_id'] == event_id)
    return {'event_id': event_id, 'evidence': deepcopy(event['evidence'])}


def scope(packet):
    return {key: packet[key] for key in (
        'case_id', 'permitted_view', 'recipient_id', 'cutoff_utc', 'view_fingerprint'
    )}


def rejected(call, message):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == message, str(exc)
        assert 'CANARY' not in ''.join(traceback.format_exception(exc))
    else:
        raise AssertionError('expected a rejected request')


def run(name, test):
    try:
        test()
    except Exception as exc:
        records.append({'name': name, 'status': 'failed', 'error': type(exc).__name__,
                        'detail': str(exc)})
    else:
        records.append({'name': name, 'status': 'passed'})


def baseline():
    case, packet, inventory = fixture()
    before = canonical_bytes([case, packet, inventory])
    result = trace_concern_responses(case, packet, inventory)
    assert result['counts']['supplied_concerns'] == 2
    assert result['counts']['visible_d3_concerns'] == 2
    assert result['counts']['concerns_with_visible_caller_declared_response'] == 1
    assert canonical_bytes([case, packet, inventory]) == before
    assert canonical_bytes(trace_concern_responses(case, packet, inventory)) == canonical_bytes(result)
    assert result['output_fingerprint'] == fingerprint({
        key: value for key, value in result.items() if key != 'output_fingerprint'
    })
    assert result['authorises_action'] is False and result['assesses_adequacy_of_care'] is False


def selected_subset():
    case, packet, inventory = fixture()
    inventory['concerns'] = inventory['concerns'][:1]
    result = trace_concern_responses(case, packet, inventory)
    assert result['counts']['supplied_concerns'] == 1
    assert result['counts']['concerns_with_visible_caller_declared_response'] == 1
    assert result['counts']['visible_d3_concerns'] == 2
    assert result['counts']['represented_visible_d3_concerns'] == 1
    assert result['unlisted_visible_concern_event_ids'] == ['concern-b']
    assert 'percentage' not in canonical_bytes(result).decode()


def unresolved_denominator():
    case, packet, inventory = fixture()
    inventory['concerns'][1]['reference'] = {'event_id': 'CANARY-missing', 'evidence': {}}
    inventory['responses'].append({'response_id': 'r2', 'concern_id': 'c2',
                                   'reference': ref(packet, 'reply-b')})
    result = trace_concern_responses(case, packet, inventory)
    assert result['counts']['supplied_concerns'] == 2
    assert result['counts']['admitted_concerns'] == 1
    assert result['counts']['supplied_response_links'] == 2
    assert result['counts']['visible_caller_declared_response_links'] == 1
    unresolved = result['concerns'][1]
    assert unresolved['status'] == 'unknown_or_inadmissible_evidence'
    assert unresolved['responses'][0]['response_event'] is None
    assert b'CANARY' not in canonical_bytes(result)


def empty_view_unknown():
    case, _, inventory = fixture()
    case['recipient_id'] = 'reader-b'
    packet = assemble_decision_packet(case)
    inventory['scope'] = scope(packet)
    inventory['concerns'] = [{'concern_id': 'opaque-1', 'reference': None}]
    inventory['responses'] = []
    result = trace_concern_responses(case, packet, inventory)
    assert result['status'] == 'concern_trace'
    assert result['counts']['supplied_concerns'] == 1
    assert result['counts']['visible_d3_concerns'] == 0


def unavailable_equivalence(collection, event_id):
    case, packet, inventory = fixture()
    item = inventory[collection][0]
    item['reference'] = None
    expected = trace_concern_responses(case, packet, inventory)
    item['reference'] = {'event_id': event_id,
                         'evidence': {'text': 'CANARY-rejected-quotation',
                                      'source_id': 'CANARY-source', 'start_byte': 27}}
    actual = trace_concern_responses(case, packet, inventory)
    assert canonical_bytes(actual) == canonical_bytes(expected)
    assert b'CANARY' not in canonical_bytes(actual)


def hidden_replacement():
    case, packet, inventory = fixture()
    expected = trace_concern_responses(case, packet, inventory)
    source = next(s for s in case['timeline']['sources'] if s['id'] == 'source-reply-later')
    old_sentence = 'Later account: an explanation was recorded.'
    new_sentence = 'CANARY future account: the recorded explanation was disputed.'
    content = source['content'].replace('Café synthetic account.', 'Longer résumé synthetic account.')
    content = content.replace(old_sentence, new_sentence)
    digest = 'sha256:' + sha256(content.encode('utf-8')).hexdigest()
    source.update(content=content, fingerprint=digest)
    for collection in ('events', 'clocks'):
        for item in case['timeline'][collection]:
            evidence = item['evidence']
            if evidence['source_id'] != source['id']:
                continue
            quote = new_sentence if evidence['text'] == old_sentence else evidence['text']
            start = content.encode('utf-8').index(quote.encode('utf-8'))
            evidence.update(source_sha256=digest, text=quote, start_byte=start,
                            end_byte=start + len(quote.encode('utf-8')))
    assert canonical_bytes(assemble_decision_packet(case)) == canonical_bytes(packet)
    assert canonical_bytes(trace_concern_responses(case, packet, inventory)) == canonical_bytes(expected)


def hidden_labels_and_actor_entitlement():
    case, packet, inventory = fixture()
    expected = trace_concern_responses(case, packet, inventory)
    next(label for label in case['labels'] if label['event_id'] == 'reply-later')['kind'] = 'appraisal'
    for entitlement in case['entitlements']:
        if entitlement['recipient_id'] == 'reader-b':
            entitlement['first_available_utc'] = '2026-12-19T08:00:00Z'
    case['timeline']['sources'].reverse()
    assert canonical_bytes(assemble_decision_packet(case)) == canonical_bytes(packet)
    assert canonical_bytes(trace_concern_responses(case, packet, inventory)) == canonical_bytes(expected)


def hidden_corruption():
    case, packet, inventory = fixture()
    hidden = next(s for s in case['timeline']['sources'] if s['id'] == 'source-reply-later')
    hidden['content'] = 'CANARY-invalid-hidden-source'
    rejected(lambda: trace_concern_responses(case, packet, inventory),
             'invalid or unbound concern-trace packet')


def forged_packet(field):
    case, packet, inventory = fixture()
    if field == 'verified':
        packet['events'][0]['evidence']['verified'] = 1
    elif field == 'text':
        packet['events'][0]['evidence']['text'] = 'CANARY-forged-visible-text'
    else:
        packet[field] = 'CANARY-forged-scope'
    packet['view_fingerprint'] = fingerprint({
        key: value for key, value in packet.items() if key != 'view_fingerprint'
    })
    inventory['scope'] = scope(packet)
    rejected(lambda: trace_concern_responses(case, packet, inventory),
             'invalid or unbound concern-trace packet')


def binding_mismatch(field, value):
    case, packet, inventory = fixture()
    inventory['responses'][0]['reference'] = None
    expected = trace_concern_responses(case, packet, inventory)
    reference = ref(packet, 'reply-a')
    reference['evidence'][field] = value
    inventory['responses'][0]['reference'] = reference
    assert canonical_bytes(trace_concern_responses(case, packet, inventory)) == canonical_bytes(expected)


def recursive_rejected_reference():
    case, packet, inventory = fixture()
    inventory['responses'][0]['reference'] = None
    expected = trace_concern_responses(case, packet, inventory)
    cyclic = {}
    cyclic['CANARY-cycle'] = cyclic
    inventory['responses'][0]['reference'] = {'event_id': 'reply-a', 'evidence': cyclic}
    assert canonical_bytes(trace_concern_responses(case, packet, inventory)) == canonical_bytes(expected)


def duplicates(collection, new_id, message):
    case, packet, inventory = fixture()
    duplicate = deepcopy(inventory[collection][0])
    duplicate['concern_id' if collection == 'concerns' else 'response_id'] = new_id
    inventory[collection].append(duplicate)
    rejected(lambda: trace_concern_responses(case, packet, inventory), message)


def competing_accounts():
    case, packet, inventory = fixture()
    inventory['responses'].append({'response_id': 'r2', 'concern_id': 'c1',
                                   'reference': ref(packet, 'reply-b')})
    result = trace_concern_responses(case, packet, inventory)
    assert result['counts']['visible_caller_declared_response_links'] == 2
    assert result['counts']['concerns_with_visible_caller_declared_response'] == 1
    assert [r['response_event']['event_id'] for r in result['concerns'][0]['responses']] == ['reply-a', 'reply-b']


def duplicate_unresolved_links():
    case, packet, inventory = fixture()
    inventory['responses'] = [{'response_id': f'r{i}', 'concern_id': 'c1',
                               'reference': None} for i in range(2)]
    expected = trace_concern_responses(case, packet, inventory)
    for response in inventory['responses']:
        response['reference'] = {'event_id': 'reply-later', 'evidence': {'text': 'CANARY'}}
    actual = trace_concern_responses(case, packet, inventory)
    assert canonical_bytes(actual) == canonical_bytes(expected)
    assert actual['counts']['supplied_response_links'] == 2


def malformed_slot():
    case, packet, inventory = fixture()
    inventory['concerns'].append({'concern_id': 'CANARY-without-reference'})
    rejected(lambda: trace_concern_responses(case, packet, inventory),
             'invalid concern inventory structure')


before = snapshot(TRACKED + CONSUMED)
run('baseline_exact_binding_determinism_readonly_and_scope', baseline)
run('selected_responded_subset_retains_full_visible_denominator', selected_subset)
run('unresolved_concern_and_response_keep_both_supplied_denominators', unresolved_denominator)
run('empty_view_with_unknown_slot_is_not_no_concern', empty_view_unknown)
for collection in ('concerns', 'responses'):
    for event_id in ('not-present', 'reply-later', 'reply-unavailable'):
        run(f'{collection}_{event_id}_opaque_equivalence',
            lambda collection=collection, event_id=event_id: unavailable_equivalence(collection, event_id))
run('valid_hidden_text_offset_replacement_noninterference', hidden_replacement)
run('hidden_labels_actor_entitlement_and_input_order_noninterference', hidden_labels_and_actor_entitlement)
run('hidden_full_case_failure_sanitization', hidden_corruption)
for field in ('text', 'verified', 'recipient_id', 'cutoff_utc'):
    run(f'forged_packet_rehashed_{field}', lambda field=field: forged_packet(field))
for field, value in (('source_version', True), ('source_version', 2), ('verified', 1),
                     ('start_byte', 24), ('case_id', 'CANARY-other-case'),
                     ('source_sha256', 'sha256:' + '0' * 64)):
    run(f'exact_binding_{field}_{value}', lambda field=field, value=value: binding_mismatch(field, value))
run('recursive_rejected_reference_has_no_output_identity', recursive_rejected_reference)
for collection, identity, message in (
    ('concerns', 'c1', 'duplicate concern inventory identity'),
    ('concerns', 'c3', 'duplicate visible concern reference'),
    ('responses', 'r1', 'duplicate response inventory identity'),
    ('responses', 'r2', 'duplicate caller-declared response link'),
):
    run(message.replace(' ', '_'), lambda collection=collection, identity=identity, message=message:
        duplicates(collection, identity, message))
run('competing_accounts_preserved_once_per_concern', competing_accounts)
run('duplicate_unresolved_links_do_not_inspect_hidden_identity', duplicate_unresolved_links)
run('malformed_supplied_slot_rejects_whole_request', malformed_slot)
after = snapshot(TRACKED + CONSUMED)
unchanged = before == after
receipt = {
    'schema_version': 'caw20-independent-review-1.0',
    'reviewed_checkout': str(ROOT),
    'base_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
    'scope': 'deterministic synthetic D3 concern trace only',
    'reviewed_sources': after,
    'source_unchanged_during_probes': unchanged,
    'model_calls': 0,
    'network_calls': 0,
    'implementation_files_modified_by_reviewer': False,
    'check_count': len(records),
    'passed_count': sum(record['status'] == 'passed' for record in records),
    'status': 'passed' if unchanged and all(r['status'] == 'passed' for r in records) else 'failed',
    'checks': records,
    'limitations': [
        'Synthetic evidence membership and declared-link accounting only; no clinical or semantic validation.',
        'Supplied inventory may be incomplete; unlisted visible D3 concerns are exposed explicitly.',
        'Distinct visible events may be declared as responses; their relevance and adequacy are not established.',
        'This receipt does not authorize model calls, external publication, or integration.',
        'No broad repository suite was run by this reviewer.'
    ]
}
RECEIPT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(json.dumps({'receipt': str(RECEIPT), 'status': receipt['status'],
                  'checks': receipt['check_count'], 'passed': receipt['passed_count'],
                  'source_unchanged': unchanged}))
raise SystemExit(0 if receipt['status'] == 'passed' else 1)
