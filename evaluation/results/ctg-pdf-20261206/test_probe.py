"""Local frozen-source probe tests; not an admitted clinical experiment."""
from pathlib import Path
import json
from hashlib import sha256
import pytest

from probe import probe, render_frozen_pdf

ROOT = Path(__file__).parent
SCAN = (ROOT / 'source_scan.png').read_bytes()
RECEIPT = (ROOT / 'source_receipt.json').read_bytes()
PDF = (ROOT / 'synthetic_ctg.pdf').read_bytes()

def test_native_render_identity_and_separate_source_binding():
    pdf, png, result = probe(SCAN, RECEIPT)
    assert pdf == PDF
    assert png == SCAN
    assert result['pdf_sha256'] != result['page_png_sha256']
    assert result['page_index'] == 0
    assert result['page_number'] == 1
    assert result['pixel_identity_verified'] is True
    assert result['prior_receipt_source_matches_page'] is True
    assert result['clinical_interpretation'] == 'disabled'
    assert result['timeline_admission'] == 'blocked'
    assert result['native_runtime_qualified'] is False
    body = {k: v for k, v in result.items() if k != 'receipt_sha256'}
    assert result['receipt_sha256'] == 'sha256:' + sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def test_reencoding_preserves_pixels_but_not_prior_receipt_binding():
    _, png, result = probe(SCAN, RECEIPT, compression=1)
    assert png != SCAN
    assert result['pixel_identity_verified'] is True
    assert result['prior_receipt_source_matches_page'] is False
    assert result['new_digitisation_required'] is True
    assert result['page_png_sha256'] == 'sha256:' + sha256(png).hexdigest()


@pytest.mark.parametrize('field', ['scan', 'receipt'])
def test_modified_saved_sources_rejected(field):
    with pytest.raises(ValueError, match='frozen synthetic'):
        probe(SCAN + b'changed' if field == 'scan' else SCAN,
              RECEIPT + b'changed' if field == 'receipt' else RECEIPT)


def test_modified_pdf_rejected_before_native_parser(monkeypatch):
    import importlib
    def forbidden(_name):
        raise AssertionError('unexpected native import')
    monkeypatch.setattr(importlib, 'import_module', forbidden)
    with pytest.raises(ValueError, match='frozen synthetic PDF'):
        render_frozen_pdf(PDF + b'changed', compression=6)


@pytest.mark.parametrize('compression', [True, 0, 2, '6'])
def test_unsupported_encoding_rejected(compression):
    with pytest.raises(ValueError, match='unsupported PNG compression'):
        render_frozen_pdf(PDF, compression=compression)
