import test from 'node:test';
import assert from 'node:assert/strict';
import {validatePhotoPage} from '../drafts/album-photo-gallery-v3.mjs';
import {createAlbumPhotoClientV3} from '../drafts/album-photo-client-v3.mjs';
const id=n=>'99999999-9999-4999-8999-'+String(n).padStart(12,'0');
const scope={team:id(1),album:id(2),id:id(3)};
const row={team_id:scope.team,album_id:scope.album,id:scope.id,media_type:'photo',file_size:4,created_at:'2026-12-25T00:00:00Z'};
const response=(b,t)=>new Response(b,{headers:{'Content-Type':t,'Cache-Control':'private, no-store'}});
const config={origin:'https://abcdefghijklmnopqrst.supabase.co',publicKey:'sb_publishable_fixture',getToken:async()=> 'a.b.c',active:()=>true};
test('validated list strips unknown or private fields',()=>assert.deepEqual(validatePhotoPage({rows:[{...row,storage_path:'/secret'}],next:null},scope.team,scope.album),{rows:[{id:row.id,file_size:4,created_at:row.created_at}],next:null}));
for(const [label,r] of [['wrong team',[{...row,team_id:id(9)}]],['wrong album',[{...row,album_id:id(9)}]],['duplicate',[row,row]],['video',[{...row,media_type:'video'}]],['bad size',[{...row,file_size:1048577}]],['bad date',[{...row,created_at:'nonsense'}]],['oversize list',Array.from({length:6},(_,i)=>({...row,id:id(10+i)}))]])test(label,()=>assert.throws(()=>validatePhotoPage({rows:r,next:null},scope.team,scope.album)));
test('short page cannot assert next cursor',()=>assert.throws(()=>validatePhotoPage({rows:[row],next:'next'},scope.team,scope.album)));
test('JWT endpoint only, no raw path or signed URL, read-only transport',async()=>{
 const calls=[];const c=createAlbumPhotoClientV3({...config,fetcher:async(u,o)=>{calls.push([u,o]);return u.endsWith('/list')?response(JSON.stringify({rows:[row],next:null}),'application/json'):response(new Uint8Array([255,216,255,217]),'image/jpeg')}});
 assert.equal((await c.list({...scope,cursor:null,limit:5})).rows.length,1);
 assert.equal((await c.download({...scope,path:'/attacker'})).size,4);
 assert.equal(c.upload,undefined);assert.equal(c.remove,undefined);
 assert.deepEqual(JSON.parse(calls[1][1].body),scope);assert.equal(calls[1][1].redirect,'error');assert.equal(calls[1][1].cache,'no-store');
 assert.equal(calls[1][0],config.origin+'/functions/v1/album-photos-v3/download');
});
test('invalid type, caching, revoked scope, overflow denied',async()=>{
 for(const fetcher of [async()=>response('x','text/html'),async()=>new Response('x',{headers:{'content-type':'image/jpeg'}}),async()=>response(new Uint8Array(1048577),'image/jpeg')]){
  const c=createAlbumPhotoClientV3({...config,fetcher});await assert.rejects(c.download(scope));
 }
 let alive=true;const c=createAlbumPhotoClientV3({...config,active:()=>alive,fetcher:async()=>{alive=false;return response('x','image/jpeg')}});await assert.rejects(c.download(scope));
});

test('writes require explicit opt-in and same-team server readiness; binary JPEG and UUID-only scope',async()=>{
 const calls=[];let canManage=false;
 const c=createAlbumPhotoClientV3({...config,writeEnabled:true,fetcher:async(u,o)=>{
  calls.push([u,o]);let value=u.endsWith('/ready')?{available:true,canManage}:u.endsWith('/albums')?[]:u.endsWith('/capacity')?{remaining:100000}:u.endsWith('/create')?{id:scope.album,team_id:scope.team,title:'架空',created_at:'2026-12-25T00:00:00Z'}:u.endsWith('/upload')?{id:scope.id}:true;
  return response(JSON.stringify(value),'application/json');
 }});
 const file=new Blob([new Uint8Array([255,216,255,217])],{type:'image/jpeg'});
 await assert.rejects(c.upload({...scope,file,requestId:id(5)}));assert.equal(calls.length,0);
 await c.ready(scope.team);await assert.rejects(c.upload({...scope,file,requestId:id(5)}));
 canManage=true;await c.ready(scope.team);assert.equal((await c.create({team:scope.team,title:'架空',requestId:id(9)})).id,scope.album);
 assert.equal((await c.capacity(scope)).remaining,100000);
 assert.equal((await c.upload({...scope,file,requestId:id(5),path:'forged',actor:id(9)})).id,scope.id);
 const [u,o]=calls.at(-1);assert(u.endsWith('/upload'));assert.equal(o.headers['Content-Type'],'image/jpeg');assert.equal(o.headers['x-sakura-team'],scope.team);assert.equal(o.headers['x-sakura-album'],scope.album);assert.equal(o.headers['x-sakura-request'],id(5));assert.equal(o.body,file);
 assert.equal(await c.remove(scope),true);
 await assert.rejects(c.upload({...scope,team:id(8),file,requestId:id(5)}));
});
