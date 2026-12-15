import test from 'node:test';
import assert from 'node:assert/strict';
import {createAlbumReader} from '../drafts/album-reader-v1.mjs';
const team='11111111-1111-4111-8111-111111111111', album='22222222-2222-4222-8222-222222222222', id='33333333-3333-4333-8333-333333333333';
const path=[team,album,id].join('/');
function fixture({row={storage_path:path,file_size:3},error=null,blob=new Blob(['abc']),storageError=null,active=()=>true}={}){
 const calls=[];
 const q={select(v){calls.push(['select',v]);return this},eq(k,v){calls.push([k,v]);return this},order(){return this},limit(){return Promise.resolve({data:row?[{id,team_id:team,album_id:album,...row}]:[],error})},single(){return Promise.resolve({data:row,error})}};
 const client={from(t){calls.push(['table',t]);return q},storage:{from(b){calls.push(['bucket',b]);return {async download(p){calls.push(['download',p]);return {data:blob,error:storageError}}}}}};
 return {reader:createAlbumReader(client,active),calls};
}
test('list is scoped to team, album and ready state',async()=>{
 const {reader,calls}=fixture();await reader.list(team,album);
 for(const pair of [['team_id',team],['album_id',album],['upload_state','ready']]) assert.ok(calls.some(c=>JSON.stringify(c)===JSON.stringify(pair)));
});
test('authorized download returns exact bytes',async()=>{
 const {reader,calls}=fixture();assert.equal(await (await reader.download(team,album,id)).text(),'abc');
 assert.deepEqual(calls.at(-1),['download',path]);
});
test('invalid identifiers fail before network access',async()=>{
 const {reader,calls}=fixture();await assert.rejects(reader.download(team,album,'../secret'));assert.equal(calls.length,0);
});
test('denied metadata never triggers storage access',async()=>{
 const {reader,calls}=fixture({error:new Error('denied')});await assert.rejects(reader.download(team,album,id),/denied/);assert.ok(!calls.some(c=>c[0]==='bucket'));
});
test('foreign path and invalid sizes are rejected before download',async()=>{
 for(const row of [{storage_path:'other/'+path,file_size:3},{storage_path:path,file_size:0},{storage_path:path,file_size:20971521}]){
 const {reader,calls}=fixture({row});await assert.rejects(reader.download(team,album,id),/Invalid media metadata/);assert.ok(!calls.some(c=>c[0]==='bucket'));
 }
});
test('storage denial and truncated bytes fail closed',async()=>{
 await assert.rejects(fixture({storageError:new Error('storage denied')}).reader.download(team,album,id),/storage denied/);
 await assert.rejects(fixture({blob:new Blob(['a'])}).reader.download(team,album,id),/size mismatch/);
});

test('inactive album reader blocks all network access',async()=>{
 const {reader,calls}=fixture({active:()=>false});
 await assert.rejects(reader.list(team,album),/Inactive album scope/);
 await assert.rejects(reader.download(team,album,id),/Inactive album scope/);
 assert.equal(calls.length,0);
});
test('album reader discards results after scope changes',async()=>{
 for(const invoke of [r=>r.list(team,album),r=>r.download(team,album,id)]){
 let active=true;const {reader,calls}=fixture({active:()=>active});
 const pending=invoke(reader);active=false;
 await assert.rejects(pending,/Inactive album scope/);
 assert.ok(!calls.some(c=>c[0]==='bucket'));
 }
});

test('album list rejects foreign team and album rows',async()=>{
 for(const row of [{team_id:id},{album_id:id},{id:'bad'}]){
  await assert.rejects(fixture({row}).reader.list(team,album),/Invalid album scope response/);
 }
});
test('album list returns scoped metadata',async()=>{
 const rows=await fixture().reader.list(team,album);
 assert.equal(rows[0].team_id,team);assert.equal(rows[0].album_id,album);
});
