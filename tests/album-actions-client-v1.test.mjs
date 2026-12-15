import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumActionsClient} from '../drafts/album-actions-client-v1.mjs';
const id='11111111-1111-4111-8111-111111111111';
function fixture(overrides={}){
 const calls=[];const config={endpoint:'/api/album',origin:'https://example.invalid',getToken:async()=>'token',active:()=>true,fetcher:async(...args)=>{calls.push(args);return new Response('{"ok":true}')},...overrides};
 return {client:createAlbumActionsClient(config),calls};
}
test('confirmed actions send bearer token and scoped JSON without caching',async()=>{
 const {client,calls}=fixture();assert.equal(await client.remove({team:id,album:id,id}),true);
 assert.equal(calls[0][1].headers.Authorization,'Bearer token');assert.equal(calls[0][1].cache,'no-store');assert.deepEqual(JSON.parse(calls[0][1].body),{action:'delete',team:id,album:id,id});
});
test('foreign endpoints rejected',()=>assert.throws(()=>fixture({endpoint:'https://foreign.invalid/api'}),/Invalid album endpoint/));
test('identity change during token retrieval prevents request',async()=>{
 let active=true;const {client,calls}=fixture({active:()=>active,getToken:async()=>{active=false;return 'token'}});
 await assert.rejects(client.finalize(id),/Inactive album scope/);assert.equal(calls.length,0);
});
test('unconfirmed response fails closed',async()=>{
 const {client}=fixture({fetcher:async()=>new Response('{"ok":false}')});await assert.rejects(client.finalize(id),/unconfirmed/);
});
test('identity change during response discards success',async()=>{
 let active=true;const {client}=fixture({active:()=>active,fetcher:async()=>{active=false;return new Response('{"ok":true}')}});
 await assert.rejects(client.finalize(id),/Inactive album scope/);
});
