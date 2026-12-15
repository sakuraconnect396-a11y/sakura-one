import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumActions} from '../drafts/album-server-actions-v1.mjs';
const actor='11111111-1111-4111-8111-111111111111';
const request=body=>new Request('https://example.invalid/album',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
test('unauthenticated requests never reach privileged dependencies',async()=>{
 const handle=createAlbumActions({authenticate:async()=>null});
 assert.equal((await handle(request({action:'delete'}))).status,401);
});
test('client actor override is rejected',async()=>{
 const handle=createAlbumActions({authenticate:async()=>actor});
 assert.equal((await handle(request({action:'finalize',actor}))).status,400);
});
test('oversized requests rejected and responses not cached',async()=>{
 const handle=createAlbumActions({authenticate:async()=>actor});
 const result=await handle(request({action:'delete',padding:'x'.repeat(5000)}));
 assert.equal(result.status,413);assert.equal(result.headers.get('cache-control'),'no-store');
});
test('delete uses verified identity and returns confirmed result',async()=>{
 const team='22222222-2222-4222-8222-222222222222',album='33333333-3333-4333-8333-333333333333',id='44444444-4444-4444-8444-444444444444';
 const handle=createAlbumActions({authenticate:async()=>actor,deleteDeps:{authorizeAndFence:async args=>{assert.equal(args.actor,actor);return {path:[team,album,id].join('/'),fence:'f'}},removeFencedObjects:async()=>true,releaseIfAbsent:async()=>true}});
 const result=await handle(request({action:'delete',team,album,id}));assert.equal(result.status,200);assert.deepEqual(await result.json(),{ok:true});
});
