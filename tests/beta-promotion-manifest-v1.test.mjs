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
