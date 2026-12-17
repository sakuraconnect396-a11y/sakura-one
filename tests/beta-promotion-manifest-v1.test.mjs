import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyPromotionManifest} from '../drafts/beta-promotion-manifest-v1.mjs';
const originalNames=['accounts','memberships','guardian_links','diaries','records','attendance','chat','albums','media'];
const additionalNames=['athlete_roster','fee_settings','fee_receipts','reflections','reflection_shares',
 'media_consents','former_athlete_decisions','graduation_entitlements'];
const names=[...originalNames,...additionalNames];
function fixture(){return {formatVersion:2,datasets:Object.fromEntries(names.map(n=>[n,{count:2,sha256:'a'.repeat(64)}])),authIssuer:'https://auth.example.invalid',publicOrigin:'https://app.example.invalid',restoreVerified:true,roleAccessVerified:true}}
test('matching manifests pass',()=>assert.deepEqual(verifyPromotionManifest(fixture(),fixture()),{ok:true,failures:[]}));
test('uncompared fields cannot silently pass promotion or leak their names',()=>{
 for(const change of [
  m=>{m.privateField=true},
  m=>{m.datasets.privateField={count:1,sha256:'b'.repeat(64)}},
  m=>{m.datasets.accounts.privateField='changed'}
 ]){
  const changed=fixture();
  change(changed);
  for(const pair of [[fixture(),changed],[changed,fixture()],[changed,changed]]){
   const result=verifyPromotionManifest(...pair);
   assert.equal(result.ok,false);
   assert.doesNotMatch(JSON.stringify(result),/privateField/);
  }
 }
});

test('missing dataset fails',()=>{const b=fixture();delete b.datasets.media;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['media'])});
test('equal counts do not hide changed data',()=>{const b=fixture();b.datasets.diaries.sha256='b'.repeat(64);assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['diaries'])});
test('lost accounts or guardian links fail',()=>{const b=fixture();b.datasets.accounts.count=1;b.datasets.guardian_links.count=0;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['accounts','guardian_links'])});
test('changed issuer or origin fails',()=>{const b=fixture();b.authIssuer='other';b.publicOrigin='other';assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['authIssuer','publicOrigin'])});
test('restore and role verification required',()=>{const b=fixture();b.restoreVerified=false;delete b.roleAccessVerified;assert.deepEqual(verifyPromotionManifest(fixture(),b).failures,['restore','roleAccess'])});
test('invalid matching hashes and counts still fail',()=>{const a=fixture(),b=fixture();for(const m of [a,b]){m.datasets.chat.sha256='bad';m.datasets.media.count=-1}assert.deepEqual(verifyPromotionManifest(a,b).failures,['chat','media'])});

test('old or unknown manifest versions cannot silently skip new safeguards',()=>{
 const old=fixture();
 delete old.formatVersion;
 old.datasets=Object.fromEntries(originalNames.map(name=>[name,old.datasets[name]]));
 for(const pair of [[old,old],[old,fixture()],[fixture(),old],[fixture(),{...fixture(),formatVersion:3}]]){
  assert.deepEqual(verifyPromotionManifest(...pair).failures,['formatVersion']);
 }
});
test('same-size change, disappearance and unmeasured data block every additional category',()=>{
 for(const key of additionalNames){
  const a=fixture(),b=fixture();
  b.datasets[key].sha256='c'.repeat(64);
  assert.deepEqual(verifyPromotionManifest(a,b).failures,[key]);
  b.datasets[key]={count:0,sha256:'d'.repeat(64)};
  assert.deepEqual(verifyPromotionManifest(a,b).failures,[key]);
  a.datasets[key]={...b.datasets[key]};
  assert.equal(verifyPromotionManifest(a,b).ok,true);
  delete b.datasets[key];
  assert.deepEqual(verifyPromotionManifest(a,b).failures,[key]);
 }
});
test('inherited sections and inherited count or digest cannot stand in for captured evidence',()=>{
 const a=fixture(), b=fixture();
 b.datasets=Object.create(b.datasets);
 assert.deepEqual(verifyPromotionManifest(a,b).failures,names);
 b.datasets={...a.datasets,fee_receipts:Object.create(a.datasets.fee_receipts)};
 assert.deepEqual(verifyPromotionManifest(a,b).failures,['fee_receipts']);
});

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

import {mkdtempSync, writeFileSync, linkSync, rmSync, readFileSync, statSync, existsSync, chmodSync, symlinkSync} from 'node:fs';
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
 changed.datasets.fee_receipts.sha256='f'.repeat(64);
 writeFileSync(after,JSON.stringify(changed));
 const mismatch=run(before,after);
 assert.equal(mismatch.status,1);
 assert.match(mismatch.stderr,/guardian_links, fee_receipts, authIssuer/);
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

const builder = fileURLToPath(new URL('../scripts/build_beta_promotion_v1.mjs', import.meta.url));
function projectionFixture(){
 return {projectionVersion:1,authIssuer:'https://auth.example.invalid/auth/v1',
  publicOrigin:'https://app.example.invalid',restoreVerified:true,roleAccessVerified:true,
  datasets:Object.fromEntries(names.map(name=>[name,[[`fixture-${name}-a`,{z:['first','second'],a:'１'}],[`fixture-${name}-b`,null]]]))};
}
function builderHarness(t){
 const dir=mkdtempSync(join(tmpdir(),'sakura-build-promotion-'));
 t.after(()=>rmSync(dir,{recursive:true,force:true}));
 const input=join(dir,'projection.json'), key=join(dir,'key.bin');
 writeFileSync(key,Buffer.alloc(32,83),{mode:0o600});
 return {input,key,dir,make:(projection,filename='manifest.json',keyFile=key)=>{
  writeFileSync(input,JSON.stringify(projection),{mode:0o600});
  const out=join(dir,filename);
  return {out,...spawnSync(process.execPath,[builder,input,keyFile,out],{encoding:'utf8'})};
 }};
}

test('private builder and comparator agree on stable order, explicit emptiness, and no raw projections',t=>{
 const h=builderHarness(t), a=projectionFixture(), b=projectionFixture();
 a.datasets.media=[]; b.datasets.media=[];
 for(const name of names){
  b.datasets[name].reverse();
  if(b.datasets[name].length)b.datasets[name][1][1]={a:'１',z:['first','second']};
 }
 const left=h.make(a,'before.json'),right=h.make(b,'after.json');
 assert.equal(left.status,0); assert.equal(right.status,0);
 assert.equal(statSync(left.out).mode & 0o777,0o600);
 const file=readFileSync(left.out,'utf8');
 assert.equal(file,readFileSync(right.out,'utf8'));
 assert.equal(JSON.parse(file).datasets.media.count,0);
 assert.doesNotMatch(file,/fixture-|first|第二/);
 assert.equal(spawnSync(process.execPath,[cli,left.out,right.out]).status,0);
});

test('role/receipt changes, duplicate rows and a different key are not mistaken for continuity',t=>{
 const h=builderHarness(t), a=projectionFixture(), b=projectionFixture();
 const before=h.make(a,'before.json');
 b.datasets.memberships[0][1]='changed-role';
 b.datasets.fee_receipts[1][1]='123.45';
 b.datasets.guardian_links[1]=b.datasets.guardian_links[0];
 b.datasets.diaries[0][1].z.reverse();
 const after=h.make(b,'after.json');
 assert.equal(before.status,0); assert.equal(after.status,0);
 const result=spawnSync(process.execPath,[cli,before.out,after.out],{encoding:'utf8'});
 assert.equal(result.status,1);
 assert.match(result.stderr,/memberships, guardian_links, diaries, fee_receipts/);
 assert.doesNotMatch(result.stderr,/changed-role|123\.45/);
 writeFileSync(h.key,Buffer.alloc(32,7));
 const other=h.make(a,'other-key.json');
 assert.equal(other.status,0);
 assert.deepEqual(verifyPromotionManifest(JSON.parse(readFileSync(before.out)),JSON.parse(readFileSync(other.out))).failures,names);
});

test('measurement omissions, ambiguous numeric projections and nonattested checks never pass as verified',t=>{
 const h=builderHarness(t);
 for(const edit of [
  p=>{delete p.datasets.reflection_shares},
  p=>{p.datasets.chat=null},
  p=>{p.datasets.fees_extra=[]},
  p=>{p.datasets.diaries=[123]},
  p=>{p.datasets.diaries=[[1.23]]},
  p=>{p.datasets.chat=[[{unknown:{a:1}}]]},
  p=>{p.roleAccessVerified='yes'},
  p=>{p.publicOrigin='http://app.example.invalid'},
 ]){
  const p=projectionFixture();
  edit(p);
  const result=h.make(p);
  assert.equal(result.status,2);
  assert.equal(existsSync(result.out),false);
  assert.doesNotMatch(result.stderr,/fixture-|projection\.json|example\.invalid/);
 }
 const p=projectionFixture();
 p.restoreVerified=false; p.roleAccessVerified=false;
 const result=h.make(p);
 assert.equal(result.status,0);
 const m=JSON.parse(readFileSync(result.out));
 assert.deepEqual(verifyPromotionManifest(m,m).failures,['restore','roleAccess']);
});

test('builder refuses unsafe files and never overwrites an existing output',t=>{
 const h=builderHarness(t), p=projectionFixture();
 const original=h.make(p);
 assert.equal(original.status,0);
 const contents=readFileSync(original.out,'utf8');
 assert.equal(h.make(p).status,2);
 assert.equal(readFileSync(original.out,'utf8'),contents);
 chmodSync(h.key,0o644);
 assert.equal(h.make(p,'insecure.json').status,2);
 chmodSync(h.key,0o600);
 const alias=join(h.dir,'alias.bin');
 symlinkSync(h.key,alias);
 assert.equal(h.make(p,'symlink.json',alias).status,2);
 writeFileSync(h.key,'short');
 assert.equal(h.make(p,'short-key.json').status,2);
 writeFileSync(h.key,Buffer.alloc(32,83));
 p.datasets.chat=[['x'.repeat(8*1024*1024)]];
 assert.equal(h.make(p,'too-large.json').status,2);
 assert.equal(existsSync(join(h.dir,'too-large.json')),false);
});

test('ambiguous evidence cannot conceal failed verification or changed private fields', t => {
 const h=builderHarness(t);
 const good=h.make(projectionFixture());
 assert.equal(good.status,0);
 const run=()=>spawnSync(process.execPath,[cli,good.out,h.input],{encoding:'utf8'});
 const valid=readFileSync(good.out,'utf8');
 writeFileSync(h.input,'{"restore\\u0056erified":false,'+valid.slice(1));
 assert.equal(run().status,2);
 writeFileSync(h.input,valid.replace('"count":2','"count":2.00000000000000001'));
 assert.equal(run().status,2);
 const alias=join(h.dir,'alias');
 writeFileSync(h.input,valid);
 symlinkSync(h.input,alias);
 assert.equal(spawnSync(process.execPath,[cli,good.out,alias]).status,2);
 const raw=Buffer.from(valid.replace('auth.example','authXexample'));
 raw[raw.indexOf('X')]=0xff;
 writeFileSync(h.input,raw);
 assert.equal(run().status,2);
 const output=join(h.dir,'new.json');
 writeFileSync(h.input,JSON.stringify(projectionFixture()).replace('"z":','"z":"private","\\u007a":'));
 const result=spawnSync(process.execPath,[builder,h.input,h.key,output],{encoding:'utf8'});
 assert.equal(result.status,2);
 assert.equal(existsSync(output),false);
});

test('matching malformed or normalized issuer strings fail',()=>{
 for(const authIssuer of ['https:///auth.example','https://@auth.example','https://auth.example/a/../b']){
  const input={...fixture(),authIssuer};
  assert.deepEqual(verifyPromotionManifest(input,input).failures,['authIssuer']);
 }
});

import {open} from 'node:fs/promises';
import {readEvidenceFile} from '../scripts/promotion_file_v1.mjs';

test('an evidence snapshot fails closed if it grows, shrinks or changes at the same size',async t=>{
 const dir=mkdtempSync(join(tmpdir(),'sakura-evidence-file-'));
 t.after(()=>rmSync(dir,{recursive:true,force:true}));
 const path=join(dir,'evidence.json');
 for (const next of ['fixture-grown','x','fixture-2']) {
  writeFileSync(path,'fixture-1',{mode:0o600});
  const file=await open(path,'r');
  try{
   const before=await file.stat({bigint:true});
   assert.equal((await readEvidenceFile(file,before,9)).toString(),'fixture-1');
   writeFileSync(path,next);
   await assert.rejects(readEvidenceFile(file,before,9),/Evidence changed/);
   await assert.rejects(readEvidenceFile(file,await file.stat({bigint:true}),0),/Invalid evidence/);
  }finally{
   await file.close();
  }
 }
});
