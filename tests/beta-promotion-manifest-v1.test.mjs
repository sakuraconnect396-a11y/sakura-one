import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyPromotionManifest} from '../drafts/beta-promotion-manifest-v1.mjs';
const names=['accounts','memberships','guardian_links','diaries','records','attendance','chat','albums','media'];
function fixture(){return {datasets:Object.fromEntries(names.map(n=>[n,{count:2,sha256:'a'.repeat(64)}])),authIssuer:'https://auth.example.invalid',publicOrigin:'https://app.example.invalid',restoreVerified:true,roleAccessVerified:true}}
test('matching manifests pass',()=>assert.deepEqual(verifyPromotionManifest(fixture(),fixture()),{ok:true,failures:[]}));
test('missing dataset fails',()=>{const b=fixture();delete b.datasets.media;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['media'])});
test('equal counts do not hide changed data',()=>{const b=fixture();b.datasets.diaries.sha256='b'.repeat(64);assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['diaries'])});
test('lost accounts or guardian links fail',()=>{const b=fixture();b.datasets.accounts.count=1;b.datasets.guardian_links.count=0;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['accounts','guardian_links'])});
test('changed issuer or origin fails',()=>{const b=fixture();b.authIssuer='other';b.publicOrigin='other';assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['authIssuer','publicOrigin'])});
test('restore and role verification required',()=>{const b=fixture();b.restoreVerified=false;delete b.roleAccessVerified;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['restore','roleAccess'])});
test('invalid matching hashes and counts still fail',()=>{const a=fixture(),b=fixture();for(const m of [a,b]){m.datasets.chat.sha256='bad';m.datasets.media.count=-1}assert.deepEqual(verifyPromotionManifest(a,b).failures,['chat','media'])});

test('matching invalid targets cannot pass continuity check',()=>{
 for(const value of ['placeholder','http://app.example.invalid','https://name:password@app.example.invalid','https://app.example.invalid?source=beta','https://app.example.invalid#beta']){
  const a=fixture(),b=fixture();
  for(const m of [a,b]){m.authIssuer=value;m.publicOrigin=value}
  assert.deepEqual(verifyPromotionManifest(a,b).failures,['authIssuer','publicOrigin'],value);
 }
 const a=fixture(),b=fixture();
 for(const m of [a,b]){m.authIssuer='https://auth.example.invalid/auth/v1';m.publicOrigin='https://app.example.invalid/sakura-one'}
 assert.deepEqual(verifyPromotionManifest(a,b).failures,['publicOrigin']);
});

import {mkdtempSync, writeFileSync, linkSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
const cli = fileURLToPath(new URL('../scripts/check_beta_promotion_v1.mjs', import.meta.url));

test('offline command identifies pass, mismatch, invalid inputs without echoing private values',t=>{
 const dir=mkdtempSync(join(tmpdir(),'sakura-promotion-'));
 t.after(()=>rmSync(dir,{recursive:true,force:true}));
 const before=join(dir,'before.json'),after=join(dir,'after.json'),alias=join(dir,'alias.json');
 const run=(...files)=>spawnSync(process.execPath,[cli,...files],{encoding:'utf8'});
 writeFileSync(before,JSON.stringify(fixture()));
 writeFileSync(after,JSON.stringify(fixture()));
 assert.equal(run(before,after).status,0);
 const changed=fixture();
 changed.authIssuer='https://private-host.example.invalid';
 changed.datasets.guardian_links.count=1;
 writeFileSync(after,JSON.stringify(changed));
 const mismatch=run(before,after);
 assert.equal(mismatch.status,1);
 assert.match(mismatch.stderr,/guardian_links, authIssuer/);
 assert.doesNotMatch(mismatch.stderr,/private-host|example\.invalid|before\.json/);

 linkSync(before,alias);
 assert.equal(run(before,alias).status,2);
 assert.equal(run(before,join(dir,'missing.json')).status,2);
 assert.equal(run(before).status,2);
 for(const invalid of ['{private payload', 'null','[]',' '.repeat(65_537)]){
  writeFileSync(after,invalid);
  const result=run(before,after);
  assert.equal(result.status,2);
  assert.doesNotMatch(result.stderr,/private payload|after\.json/);
 }
});
