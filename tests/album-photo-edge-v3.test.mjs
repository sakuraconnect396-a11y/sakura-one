import test from 'node:test';
import assert from 'node:assert/strict';
import {fixture,posted,APP,API,team,album,coach,athlete,parent,id,hash} from './fixtures/album-photo-edge-v3-fixture.mjs';
test('complete coach create/upload, athlete+parent list/download, coach remove; no secrets in response',async()=>{
 const f=fixture();const created=await f.call('create',{team,title:'架空',requestId:id(500)});assert.equal(created.status,200);
 const mid=await posted(f);assert.equal(f.puts,1);const repeat=await posted(f);assert.equal(repeat,mid);assert.equal(f.puts,1);
 for(const actor of [athlete,parent]){
  const list=await f.call('list',{team,album,cursor:null,limit:5},actor);assert.equal(list.status,200);const data=await list.json();assert.equal(data.rows[0].id,mid);assert.equal(data.rows[0].storage_path,undefined);
  const download=await f.call('download',{team,album,id:mid},actor);assert.equal(download.status,200);assert.equal(download.headers.get('content-type'),'image/jpeg');assert.match(download.headers.get('cache-control'),/no-store/);assert.equal(hash(new Uint8Array(await download.arrayBuffer())),f.rows.get(mid).sha);
  assert.equal((await f.call('remove',{team,album,id:mid},actor)).status,403);
 }
 assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);assert.equal(f.rows.get(mid).released,true);
 assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);
 assert.equal((await f.call('download',{team,album,id:mid},parent)).status,403);
});
test('lost PUT acknowledgment never retransfers or exposes pending',async()=>{
 const f=fixture();f.lostPut=true;assert.equal((await f.call('upload',{})).status,403);f.lostPut=false;assert.equal((await f.call('upload',{})).status,403);assert.equal(f.puts,1);assert.equal([...f.rows.values()][0].state,'pending')
});
test('lost delete ACK, withdrawn hidden, explicit retry probes absence then releases',async()=>{
 const f=fixture(),mid=await posted(f);f.lostDelete=true;assert.equal((await f.call('remove',{team,album,id:mid})).status,403);assert.equal(f.rows.get(mid).state,'withdrawn');assert(!f.rows.get(mid).released);f.lostDelete=false;assert.equal((await f.call('remove',{team,album,id:mid})).status,200);assert.equal(f.deletes,1);assert(f.rows.get(mid).released)
});
for(const [name,mutate] of [['wrong object generation',f=>{[...f.objects.values()][0].version='forged'}],['byte tamper',f=>f.tamper=true],['version changes mid-read',f=>f.changeVersion=true],['session revoked mid-read',f=>f.denyAfterGet=true],['parent link removed',f=>f.parent=false]])test(name,async()=>{const f=fixture(),mid=await posted(f);mutate(f);assert.equal((await f.call('download',{team,album,id:mid},parent)).status,403)});
test('invalid origin/payload, actor forgery, disabled gate, versioned bucket, rate, invalid JPEG and non-coach all fail closed',async()=>{
 const f=fixture();assert.equal((await f.call('upload',{},athlete)).status,403);assert.equal((await f.call('upload',{bytes:new Uint8Array([255,216,255,217])})).status,403);
 assert.equal((await f.call('list',{team,album,cursor:null,limit:5,actor:coach},parent)).status,403);
 assert.equal((await f.call('list',{team,album,cursor:null,limit:5},parent,{headers:{Origin:'https://attacker.invalid'}})).status,403);
 f.rate=false;assert.equal((await f.call('upload',{})).status,403);f.rate=true;f.version='ENABLED';assert.equal((await f.call('upload',{})).status,403);f.version='DISABLED';f.gate=false;assert.equal((await f.call('upload',{})).status,403);assert.equal(f.puts,0)
});
test('wrong generation after withdrawal refuses actual delete and quota release',async()=>{
 const f=fixture(),mid=await posted(f);[...f.objects.values()][0].version='changed';assert.equal((await f.call('remove',{team,album,id:mid})).status,403);assert.equal(f.deletes,0);assert(!f.rows.get(mid).released)
});

test('browser preflight permits exact upload and cache-control request headers, rejects arbitrary headers',async()=>{
 const f=fixture();
 const opt=headers=>new Request(API+'/functions/v1/album-photos-v3/upload',{method:'OPTIONS',headers:{Origin:APP,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':headers}});
 const ok=await f.edge(opt('authorization,apikey,cache-control,content-type,x-sakura-team,x-sakura-album,x-sakura-request'));
 assert.equal(ok.status,204);assert.match(ok.headers.get('Access-Control-Allow-Headers'),/cache-control/);assert.equal(f.requests.length,0);
 assert.equal((await f.edge(opt('x-forged-actor'))).status,403);
});
