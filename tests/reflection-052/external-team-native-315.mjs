// Only invoked with a fresh socket, marker and synthetic Auth IDs from the Python fixture.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
const isolated = new WeakSet();
export const isNativeFixture = db => isolated.has(db);
export async function nativeFixture(){
 const {socket,marker,users}=JSON.parse(readFileSync(0,'utf8'));
 assert.match(socket,/^\/tmp\/so315-[a-zA-Z0-9_]+$/);
 assert.equal(readFileSync(socket+'/isolated','utf8'),marker);
 const pg=createRequire(import.meta.url)(process.env.PG_NODE_CLIENT);
 pg.types.setTypeParser(20,Number);
 const client=new pg.Client({host:socket,port:5432,user:'postgres',database:'postgres'});
 await client.connect();
 const query=sql=>client.query(sql);
 const db={query,exec:query,close:()=>client.end(),transaction:async fn=>{
  await query('begin');
  try{await fn(db);await query('commit');}catch(e){await query('rollback');throw e;}
 }};
 isolated.add(db);
 return {db,users};
}
