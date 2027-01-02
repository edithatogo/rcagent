import assert from 'node:assert/strict';
import test from 'node:test';
import { mkdtemp, writeFile, readFile, rm } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const root = '/workspace/scratch/2ad9753960bb/rcagent-types/packages/mermaid-clinical-diagrams';
const evidence = '/workspace/scratch/2ad9753960bb/types-evidence';
test('same clinical CLI rejection with explicit process outcome receipt', async () => {
 const folder = await mkdtemp(join(tmpdir(), 'pedigree-admission-probe-'));
 try {
  const input = join(folder, 'synthetic-admission-case.mmd'), output = join(folder, 'not-created.svg');
  await writeFile(input, ['pedigree-beta', 'data clinical', 'id ADMISSION_FIXTURE', 'title "[Synthetic admission-test record]"', 'source S "[Synthetic admission-test record]"', 'person P "[Person P]" symbol=diamond source=S'].join('\n'));
  const started = new Date().toISOString(), begin = performance.now();
  const result = spawnSync(process.execPath, [join(root, 'scripts/render.mjs'), input, output], { encoding: 'utf8', timeout: 20000 });
  const receipt = {sourceRevision:'16e423c892082f43964e65509f39220265e360d6',startedAt:started,completedAt:new Date().toISOString(),elapsedMs:performance.now()-begin,timeoutMs:20000,status:result.status,signal:result.signal,error:result.error?{name:result.error.name,message:result.error.message,code:result.error.code}:null,stderr:result.stderr,stdout:result.stdout,inheritedCoverageEnvironmentPresent:typeof process.env.NODE_V8_COVERAGE==='string',environmentModified:false};
  await writeFile(join(evidence, 'cli-admission-isolated-result.json'), JSON.stringify(receipt,null,2)+'\n');
  assert.equal(result.status,1); assert.match(result.stderr,/CLINICAL_ADMISSION_REQUIRED/u);
  await assert.rejects(()=>readFile(output),{code:'ENOENT'});
 } finally {await rm(folder,{recursive:true,force:true});}
});
