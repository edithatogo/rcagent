import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile, writeFile, rm, stat } from 'node:fs/promises';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
const exec = promisify(execFile);
const root = fileURLToPath(new URL('../', import.meta.url));
test('CLI renders editable Mermaid source, rejects invalid input and preserves existing output on failure', async()=>{
 const directory=await mkdtemp(join(tmpdir(),'mermaid-cli-'));
 try {
  const input=join(directory,'input.mmd'),output=join(directory,'output.svg');
  const source=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
  await writeFile(input,source);
  await exec(process.execPath,['scripts/render.mjs',input,output,'dark'],{cwd:root});
  const before=await readFile(output,'utf8'); assert.match(before,/<svg/);assert.match(before,/data-node-type="top"/);
  await writeFile(input,source+'\nnode duplicate unsupported "Invalid"');
  await assert.rejects(()=>exec(process.execPath,['scripts/render.mjs',input,output],{cwd:root}),/unsupported/);
  assert.equal(await readFile(output,'utf8'),before);
  await assert.rejects(()=>exec(process.execPath,['scripts/render.mjs',input,input],{cwd:root}),/paths must differ/);
  await assert.rejects(()=>exec(process.execPath,['scripts/render.mjs'],{cwd:root}),/Usage/);
  assert.ok((await stat(output)).size>1000);
 } finally { await rm(directory,{recursive:true,force:true}); }
});

for (const [name, prefix] of [
 ['frontmatter', '---\nconfig:\n  themeCSS: \'& { background-image: url("https://example.invalid/synthetic-resource"); }\'\n---\n'],
 ['directive', '%%{init: {"themeCSS":"& { background-image: url(https://example.invalid/synthetic-resource); }"}}%%\n'],
]) test(`CLI rejects ${name} resource configuration before replacing an output`, async()=>{
 const directory=await mkdtemp(join(tmpdir(),'mermaid-cli-resource-'));
 try {
  const input=join(directory,'input.mmd'),output=join(directory,'output.svg');
  const source=await readFile(new URL('../examples/bowtie.mmd',import.meta.url),'utf8');
  await writeFile(input,prefix+source);await writeFile(output,'existing output');
  await assert.rejects(()=>exec(process.execPath,['scripts/render.mjs',input,output],{cwd:root}),/source configuration|frontmatter/i);
  assert.equal(await readFile(output,'utf8'),'existing output');
 } finally { await rm(directory,{recursive:true,force:true}); }
});
