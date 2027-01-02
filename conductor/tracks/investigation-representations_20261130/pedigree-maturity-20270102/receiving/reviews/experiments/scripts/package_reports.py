"""Package the completed sidecar only; no source/checkouts are modified."""
import datetime
import hashlib
import json
from pathlib import Path
import sys
import zipfile

root = Path(__file__).resolve().parent.parent
archive = root / 'review-e3-e5.zip'
manifest_path = root / 'artifact-manifest.json'
receipt_path = root / 'packaging-receipt.json'
excluded = {archive.name, manifest_path.name, receipt_path.name}
def sha(b): return hashlib.sha256(b).hexdigest()
files = [p for p in sorted(root.rglob('*')) if p.is_file() and str(p.relative_to(root)) not in excluded]
records = [{'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in files]
manifest = {'schema_version':1,'scope':'This review sidecar only, not the source repositories.',
            'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'files':records,'excluded_self_or_container_files':sorted(excluded),
            'raw_log_note':'Raw verification streams are gzip-compressed. commands.jsonl hashes the uncompressed bytes; this manifest hashes the stored gzip files.',
            'packaging_note':'Final packaging receipt is outside the archive to avoid self-referential archive hashing.'}
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files+[manifest_path]: z.write(p,str(p.relative_to(root)))
with zipfile.ZipFile(archive) as z:
    bad_crc=z.testzip()
    expected={r['path']:r for r in records}
    expected[manifest_path.name]={'bytes':manifest_path.stat().st_size,'sha256':sha(manifest_path.read_bytes())}
    assert set(z.namelist()) == set(expected)
    assert len(z.namelist()) == len(expected)
    for name,rec in expected.items():
        b=z.read(name)
        assert len(b)==rec['bytes'] and sha(b)==rec['sha256']
assert bad_crc is None
size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
assert size<50_000_000
receipt={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'argv':[sys.executable,*sys.argv], 'cwd':str(Path.cwd()),
         'archive':archive.name,'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive.read_bytes()),
         'manifest':manifest_path.name,'manifest_sha256':sha(manifest_path.read_bytes()),
         'manifested_payload_files':len(records),'archive_members':len(records)+1,
         'archive_member_hash_and_size_checks_passed':len(records)+1,'CRC_errors':0,
         'sidecar_bytes_before_this_receipt':size,'sidecar_under_50MB':True,
         'status':'archive_created_and_verified','source_writes':0}
receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
