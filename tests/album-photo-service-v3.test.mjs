import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import jpeg from './reflection-052/node_modules/jpeg-js/index.js';
import {createAlbumPhotoServiceV3,MAX_PHOTO_BYTES} from '../drafts/album-photo-service-v3.mjs';
const id=n=>'99999999-9999-4999-8999-'+String(n).padStart(12,'0');
const s={team:id(1),album:id(2),id:id(3)};
const actor=id(4),session='synthetic-session';
const bytes=new Uint8Array(jpeg.encode({width:2,height:2,data:new Uint8Array(16).fill(127)},75).data);
const sha=b=>createHash('sha256').update(b).digest('hex');
function fixture(){
 let n=0,a=0;
 const row={...s,path:[s.team,s.album,s.id].join('/'),object_version:'immutable-1',byte_size:bytes.length,sha256:sha(bytes)};
 const f={lookup:()=>({...row}),auth:()=>({actor,session}),read:()=>({bytes:bytes.slice(),version:'immutable-1'}),calls:[]};
 f.service=createAlbumPhotoServiceV3({jpeg,authenticate:async()=>f.auth(++a),db:{authorizedPhoto:async q=>{f.calls.push(q);return f.lookup(++n)}},storage:{openImmutable:async q=>{f.calls.push(q);return f.read(q)}}});
 f.row=row;return f;
}
test('normalized valid JPEG, metadata stripped, genuine decoder',async()=>{
 const f=fixture();const result=await f.service.normalizePhoto(bytes);
 assert.equal(result.mime,'image/jpeg');assert.equal(result.sha256,sha(result.bytes));
 assert.throws(()=>jpeg.decode(new Uint8Array([255,216,255,217])));
 await assert.rejects(f.service.normalizePhoto(new Uint8Array([255,216,255,217])));
 await assert.rejects(f.service.normalizePhoto(new Uint8Array(MAX_PHOTO_BYTES+1)));
});
test('authorized JPEG only, no-store, exact scope/version, no URL',async()=>{
 const f=fixture();const response=await f.service.downloadPhoto({}, {...s,path:'attacker-path',actor:id(9)});
 assert.equal(response.status,200);assert.match(response.headers.get('cache-control'),/no-store/);
 assert.equal(response.headers.get('content-type'),'image/jpeg');
 assert.deepEqual(new Uint8Array(await response.arrayBuffer()),bytes);
 assert.deepEqual(f.calls[0],{...s,actor,session});assert.deepEqual(f.calls[2],f.calls[0]);
 assert.deepEqual(f.calls[1],{bucket:'sakura-albums',path:f.row.path,version:f.row.object_version,maxBytes:bytes.length});
});
for(const [label,mutate] of [
 ['anonymous',f=>f.auth=()=>null],['other team',f=>f.lookup=()=>({...f.row,team:id(9)})],
 ['wrong album',f=>f.lookup=()=>({...f.row,album:id(9)})],['wrong media',f=>f.lookup=()=>({...f.row,id:id(9)})],
 ['raw path tamper',f=>f.lookup=()=>({...f.row,path:'../../anything'})],['not visible',f=>f.lookup=()=>null],
 ['membership or link lost during read',f=>f.lookup=n=>n===1?f.row:null],
 ['session changed',f=>f.auth=n=>({actor,session:n===1?session:'changed'})],
 ['account changed',f=>f.auth=n=>({actor:n===1?actor:id(9),session})],
 ['immutable version changed',f=>f.read=()=>({bytes,version:'other'})],
 ['byte length changed',f=>f.read=()=>({bytes:bytes.slice(1),version:f.row.object_version})],
 ['byte hash changed',f=>f.read=()=>({bytes:bytes.map((x,i)=>i===20?x^1:x),version:f.row.object_version})],
 ['metadata generation changed during read',f=>f.lookup=n=>({...f.row,object_version:n===1?'immutable-1':'immutable-2'})],
 ['fake JPEG despite matching hash',f=>{const b=new Uint8Array([255,216,255,217]);f.lookup=()=>({...f.row,byte_size:b.length,sha256:sha(b)});f.read=()=>({bytes:b,version:f.row.object_version})}],
 ['video bytes not supported',f=>{const b=new Uint8Array(12);f.lookup=()=>({...f.row,byte_size:b.length,sha256:sha(b)});f.read=()=>({bytes:b,version:f.row.object_version})}]
])test(label,async()=>{const f=fixture();mutate(f);await assert.rejects(f.service.downloadPhoto({},s))});
test('invalid IDs never touch adapters',async()=>{const f=fixture();await assert.rejects(f.service.downloadPhoto({}, {...s,id:'other'}));assert.equal(f.calls.length,0)});
