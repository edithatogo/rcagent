from pathlib import Path
import json, zipfile, tarfile, io, hashlib
P=Path('/home/agent/cm01-d/rcagent/conductor/tracks/investigation-representations_20261130/pedigree-maturity-20270102')
base=P/'continuation-20270102/public-beta-verification'
archive=base/'CM01_Public_Beta_Independent_Verification_2027-01-02.zip'
z=zipfile.ZipFile(archive)
audit=json.loads((base/'POSTPUBLICATION_AUDIT.json').read_text())
rows=[]
def check(kind,path,data,size,digest):
    rows.append({'kind':kind,'path':path,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'match':len(data)==size and hashlib.sha256(data).hexdigest()==digest})
for r in json.loads(z.read('postpublication-manifest.json'))['files']:
    check('archive_member',r['path'],z.read(r['path']),r['bytes'],r['sha256'])
for r in audit['publicArtifactDownloads']:
    check('downloaded_asset',r['name'],z.read('public-downloads/'+r['name']),r['expectedBytes'],r['expectedSha256'])
manifest=json.loads(z.read('public-downloads/distribution-manifest.json'))
tgz=z.read('public-downloads/rcagent-mermaid-clinical-diagrams-0.3.2.tgz')
with tarfile.open(fileobj=io.BytesIO(tgz),mode='r:gz') as tar:
    for r in manifest['artifact']['files']:
        check('downloaded_package_member',r['path'],tar.extractfile('package/'+r['path']).read(),r['bytes'],r['sha256'])
review=zipfile.ZipFile(io.BytesIO(z.read('public-downloads/pedigree-interpretation-review-0.3.2-20270102.zip')))
rr=json.loads(review.read('receipt.json'))
for r in rr['artifacts']:
    check('downloaded_review_member',r['path'],review.read(r['path']),r['bytes'],r['sha256'])
consumer=json.loads(z.read(audit['consumer']['receipt']))
command_checks=[{'name':c['name'],'observed_exit':c['exitCode'],'expected_exit':c['expectedExit'],'match':c['exitCode']==c['expectedExit']} for c in consumer['commands']]
result={'schema_version':1,'scope':'D integrity audit of separately executed anonymous public downloads and unchanged installed consumer; D did not repeat download or execute verifier.','source_head':'4e2d82c7a52a1a910f44edd3fd07f1b03f94dc1a','release_id':507225659,'release_source':'4531d71676ba3725297b7332cdabbc31e09f7857','archive':{'path':str(archive.relative_to(P)),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},'artifact_checks':len(rows),'matched':sum(r['match'] for r in rows),'rows':rows,'consumer_commands':command_checks,'failed_attempts_retained':audit['retainedFailedAttempts'],'historical_beta_download_gate':'passed_independently_executed_and_D_evidence_received','candidate_0_4_gate':'not_established_by_beta','platform_immutable':False}
(P/'receiving/public-beta-receipt-verification.json').write_text(json.dumps(result,indent=2)+'\n')
assert all(r['match'] for r in rows) and all(r['match'] for r in command_checks)
print(json.dumps({'artifact_checks':len(rows),'matched':result['matched'],'commands':len(command_checks),'retained_failed_attempts':len(audit['retainedFailedAttempts'])}))
