"""Predeclared paired transcription and downstream slot analysis.

This evaluates six visible invented pages only. Each derivative has its own
source hash and fresh UTF-8 evidence; no derivative inherits the original hash.
Unsupported Docling structure, extraction errors and absent outputs retain the
same case/slot denominators with no recovered information.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.doclang_projection import project_doclang_page
from tools.evidence_core import fingerprint
from tools.timeline_linkage import link_narrative, VIEW

FIXTURE = ROOT / 'tests/fixtures/document-timeline-pilot'
REFERENCE_SHA = 'c3c184452494afbfd4d89d18b9a35ef1440776b902dbe254e4d1fc925e2c1cfa'
AUTHORING_SHA = '16087e2da23615233f3d6d4d12e849ede025fa80d0e6d84240f4867cc1ef1677'
FIELDS = ('actor', 'assertion', 'event_time', 'recording_time', 'availability_time')


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def paragraph(raw: str) -> str:
    return ' '.join(raw.split())


def checked_output(path: Path, descriptor: dict) -> bytes:
    raw = path.read_bytes()
    if descriptor['filename'] != path.name or descriptor['bytes'] != len(raw) or descriptor['sha256'] != sha(raw):
        raise ValueError('output descriptor identity mismatch')
    return raw


def distance(left: str, right: str) -> int:
    if max(len(left), len(right)) > 4096:
        raise ValueError('transcription comparison exceeds fixed budget')
    previous = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(current[-1] + 1, previous[j] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def extract(case_id: str, text: str, arm: str) -> dict:
    source = {'id': f'{arm}-paragraph', 'version': 1, 'case_id': case_id, 'state': 'present', 'content': text, 'fingerprint': 'sha256:' + sha(text.encode())}
    produced = link_narrative({'case_id': case_id, 'permitted_view': VIEW, 'sources': [source]})
    answers = dict.fromkeys(FIELDS)
    witnesses = {}
    if len(produced['annotations']) == len(produced['segments']) == 1:
        annotation = produced['annotations'][0]
        answers['actor'] = annotation['actor']
        answers['assertion'] = annotation['assertion']
        witnesses['actor'] = annotation['actor_evidence']
        witnesses['assertion'] = annotation['assertion_evidence']
        for role in ('event', 'recording', 'availability'):
            clocks = [row for row in annotation['clock_links'] if row['kind'] == role]
            if len(clocks) == 1 and clocks[0]['normalisation']['status'] == 'resolved':
                answers[role + '_time'] = clocks[0]['time_evidence']['text']
                witnesses[role + '_time'] = clocks[0]['time_evidence']
    # link_narrative performs D0 admission internally; retain and independently
    # check every emitted witness against this derivative before scoring it.
    encoded = text.encode()
    for span in witnesses.values():
        if span['source_sha256'] != source['fingerprint'] or span['source_id'] != source['id'] or encoded[span['start_byte']:span['end_byte']].decode() != span['text'] or span['verified'] is not True:
            raise ValueError('parser emitted unbound derivative evidence')
    return {'source': source, 'answers': answers, 'witnesses': witnesses, 'parser_result': produced}


def model_text(work: Path, case_id: str, artifacts: dict) -> tuple[str, dict]:
    inferred = work / 'outputs' / ('infer-' + case_id)
    processed = work / 'outputs' / ('post-' + case_id)
    infer_receipt = json.loads((inferred / 'receipt.json').read_text())
    post_receipt = json.loads((processed / 'receipt.json').read_text())
    if infer_receipt['mode'] != 'infer' or infer_receipt['status'] != 'generation_completed' or infer_receipt['input_sha256'] != artifacts['png']['sha256'] or infer_receipt['model_revision'] != '54ee27705cf09546fe711a6641a30fc65db52bf9' or infer_receipt['model_executed'] is not True or infer_receipt['ended_with_eos'] is not True or infer_receipt['hit_output_budget'] is not False:
        raise ValueError('inference execution identity or completion mismatch')
    raw_doclang = checked_output(inferred / 'raw-doclang.txt', infer_receipt['raw_doclang'])
    if post_receipt['mode'] != 'post' or post_receipt['status'] != 'upstream_deserialization_completed' or post_receipt['input_sha256'] != sha(raw_doclang):
        raise ValueError('postprocessing execution identity mismatch')
    export = checked_output(processed / 'docling-document.json', post_receipt['export'])
    document = (FIXTURE / artifacts['pdf']['path']).read_bytes()
    page = (FIXTURE / artifacts['png']['path']).read_bytes()
    if sha(document) != artifacts['pdf']['sha256'] or sha(page) != artifacts['png']['sha256']:
        raise ValueError('original artifact identity changed')
    profile = {'schema_version': 'doclang-projection-profile-1.0', 'case_id': case_id, 'privacy_mode': 'generated-synthetic-only', 'transform': 'full-page-resize-no-crop-padding-rotation', 'source_width_px': 1024, 'source_height_px': 1024, 'doclang_resolution': 512, 'document_sha256': sha(document), 'page_sha256': sha(page), 'export_sha256': sha(export)}
    # This existing strict seam follows body references, requires positional
    # text identities, and rejects groups/tables/pictures/nested/multipage data.
    projection = project_doclang_page(document, page, export, profile=profile, expected_profile_fingerprint=fingerprint(profile))
    return projection['derived_text'], {'export_sha256': sha(export), 'raw_doclang_sha256': sha(raw_doclang), 'infer_receipt_sha256': sha((inferred / 'receipt.json').read_bytes()), 'post_receipt_sha256': sha((processed / 'receipt.json').read_bytes()), 'profile': profile, 'projection': projection}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    reference_bytes = (FIXTURE / 'reference.json').read_bytes()
    authoring_bytes = (FIXTURE / 'authoring.json').read_bytes()
    if sha(reference_bytes) != REFERENCE_SHA or sha(authoring_bytes) != AUTHORING_SHA:
        raise ValueError('pre-execution literal references changed')
    reference = json.loads(reference_bytes)
    artifacts = {row['case_id']: row for row in json.loads(authoring_bytes)['files']}
    observations = []
    summaries = {arm: Counter(eligible_cases=6, known_slots=23, unknown_slots=7) for arm in ('original-text', 'native-pdfium', 'docling-500m')}
    for case in reference['cases']:
        for arm in summaries:
            row = {'case_id': case['id'], 'arm': arm, 'status': 'missing_or_invalid_output', 'answers': dict.fromkeys(FIELDS), 'expected': case['expected']}
            try:
                if arm == 'original-text':
                    raw, provenance = case['reference_text'], {'kind': 'literal-authored-text'}
                elif arm == 'native-pdfium':
                    path = args.work / 'outputs' / ('native-' + case['id'])
                    receipt = json.loads((path / 'receipt.json').read_text())
                    raw_bytes = checked_output(path / 'native-text.txt', receipt['output'])
                    if receipt['mode'] != 'native' or receipt['status'] != 'native_extraction_completed' or receipt['input_sha256'] != artifacts[case['id']]['pdf']['sha256'] or sha((FIXTURE / artifacts[case['id']]['pdf']['path']).read_bytes()) != artifacts[case['id']]['pdf']['sha256']:
                        raise ValueError('native extraction receipt mismatch')
                    raw, provenance = raw_bytes.decode('utf-8'), {'receipt_sha256': sha((path / 'receipt.json').read_bytes()), 'pdf_sha256': artifacts[case['id']]['pdf']['sha256']}
                else:
                    raw, provenance = model_text(args.work, case['id'], artifacts[case['id']])
                text = paragraph(raw)
                parsed = extract(case['id'], text, arm)
                row.update(status='parsed', raw_text=raw, raw_sha256=sha(raw.encode()), paragraph_text=text, paragraph_sha256=sha(text.encode()), original_text_sha256=sha(case['reference_text'].encode()), exact_transcription=text == case['reference_text'], character_edits=distance(case['reference_text'], text), reference_characters=len(case['reference_text']), provenance=provenance, extraction=parsed, answers=parsed['answers'])
                summaries[arm]['parsed_cases'] += 1
                summaries[arm]['exact_transcription_cases'] += int(row['exact_transcription'])
                summaries[arm]['character_edits'] += row['character_edits']
                summaries[arm]['measured_reference_characters'] += row['reference_characters']
            except (OSError, UnicodeError, ValueError, TypeError, KeyError) as exc:
                row['error'] = {'type': type(exc).__name__, 'message': str(exc)}
                summaries[arm]['missing_or_invalid_cases'] += 1
            classifications = {}
            for field, expected in case['expected'].items():
                answer = row['answers'][field]
                state = ('unknown_abstained' if answer is None else 'unknown_answered') if expected is None else ('known_abstained' if answer is None else 'known_correct' if answer == expected else 'known_incorrect')
                classifications[field] = state
                summaries[arm][state] += 1
            row['slot_classifications'] = classifications
            observations.append(row)
    original = summaries['original-text']['known_correct']
    for arm, result in summaries.items():
        result['known_recovery_loss_from_original'] = original - result['known_correct']
    output = {'schema_version': 'document-timeline-paired-pilot-result-1.0', 'reference_sha256': REFERENCE_SHA, 'authoring_sha256': AUTHORING_SHA, 'evaluate_sha256': sha(Path(__file__).read_bytes()), 'cases': 6, 'authored_style_families': 1, 'summaries': summaries, 'observations': observations, 'limitations': ['Visible authored development cases; not clinical or general document qualification.', 'Strict flat text DocLang export only. Unsupported groups/tables/order structures remain failures in the full denominator.', 'Whitespace-only paragraph reconstruction; no character, punctuation, clock or reading-order repair.', 'Derivative evidence supports its own bytes, not original-document transcription correctness or event truth.', 'Unknown abstention is not recovered known information; no calibrated threshold or independent-family confidence interval.']}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(output, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps(summaries, indent=2))


if __name__ == '__main__':
    main()
