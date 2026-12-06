"""Replay the exact sampler with its extracted calibration carrier only."""
from pathlib import Path
from hashlib import sha1, sha256
import json
import sys

from PIL import Image

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / 'replay'))
from ctg_evidence._sampling import sample_channel
from ctg_evidence.contracts import Calibration

sampling = (ROOT / 'replay/ctg_evidence/_sampling.py').read_bytes()
blob = sha1(b'blob ' + str(len(sampling)).encode() + b'\0' + sampling).hexdigest()
assert blob == '79480faa349ae2bd1454bdeafd13ee3dc12a9283'
source = (ROOT / 'source_receipt.json').read_bytes()
assert sha256(source).hexdigest() == '0edfaf267a399d0f678fb64edf99a09ad5f0e03a0acfa2ef88f7cc808df2824a'
r = json.loads(source)
p = dict(r['calibration']['parameters'])
p.pop('toco_units')
p['affine'] = tuple(p['affine'])
c = Calibration(**p)
w = r['waveform']
xs = [c.x_start + i*c.pixels_per_cm*c.paper_speed_cm_min/60/4 for i in range(len(w['relative_seconds']))]
records = []
for filename in ('source_scan.png', 'page-compression-6.png', 'page-compression-1.png'):
    path = ROOT / filename
    with Image.open(path) as image:
        pixels = image.tobytes()
        fhr = sample_channel(pixels, image.width, c, xs, c.fhr_top, c.fhr_bottom,
                             c.fhr_min_bpm, c.fhr_max_bpm, 'bpm')
        toco = sample_channel(pixels, image.width, c, xs, c.toco_top, c.toco_bottom,
                              0, c.toco_max, 'relative')
        assert fhr == w['fhr'] and toco == w['toco']
        records.append({'file': filename, 'file_sha256': 'sha256:' + sha256(path.read_bytes()).hexdigest(),
                        'pixel_sha256': 'sha256:' + sha256(pixels).hexdigest(),
                        'fhr_exact_saved_values_masks_counts': True, 'toco_exact_saved_values_masks_counts': True,
                        'fhr_count': len(fhr['values']), 'toco_count': len(toco['values']),
                        'fhr_observed': fhr['sample_status'].count('observed'),
                        'toco_observed': toco['sample_status'].count('observed')})
receipt = {'scope': 'isolated exact sampling module replay with extracted calibration carrier; not full adapter execution',
           'sampling_blob': blob, 'input_receipt_file_sha256': 'sha256:' + sha256(source).hexdigest(),
           'observations': records, 'new_ctg_receipt_created': False, 'model_executed': False,
           'clinical_interpretation': 'disabled', 'timeline_admission': 'blocked'}
(ROOT / 'sampling-replay.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
print('All three rasters: both channels equal the saved values, masks, counts and percentages.')
