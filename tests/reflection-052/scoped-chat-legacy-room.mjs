// In-memory PGlite only; no connection strings or live credentials.
// Reuse the room schema, RLS, cutover and old-client tests from the disposable
// native PostgreSQL rehearsal. Adapt only its database-name assertion to the
// independently verified PGlite in-memory database.
import {PGlite} from '@electric-sql/pglite';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const root=new URL('../../',import.meta.url);
const db=await PGlite.create();
const file=async name=>{
 let sql=await readFile(new URL(name,root),'utf8');
 sql=sql.replace(/^\\set ON_ERROR_STOP on\s*$/gm,'')
  .replace(/current_database\(\)\s*<>\s*'upgraded_restore'/g,"current_database()<>'template1'");
 await db.exec(sql);
};
try{
 assert.equal((await db.query('select current_database() as name')).rows[0].name,'template1');
 assert.equal((await db.query("select to_regclass('public.teams') as teams")).rows[0].teams,null);
 await db.exec("create role anon nologin;create role authenticated nologin;set sakura.isolated_beta_fixture='true'");
 for(const name of ['tests/fixtures/beta_chat_album_platform_v1.sql','drafts/beta_chat_album_schema_v1.sql','drafts/beta_chat_album_read_access_v1.sql','drafts/beta_chat_album_write_access_v1.sql','tests/fixtures/beta_chat_cutover_platform_v1.sql'])await file(name);
 const seed=(await readFile(new URL('tests/fixtures/beta_chat_album_seed_v1.sql',root),'utf8')).split('insert into public.album_media')[0];
 const variables=new Map();
 const lines=seed.split('\n').filter(line=>{
  const match=/^\\set (\w+) '([^']+)'$/.exec(line);if(match)variables.set(match[1],match[2]);
  return !line.startsWith('\\');
 });
 const sql=lines.join('\n').replace(/current_database\(\)\s*<>\s*'upgraded_restore'/g,"current_database()<>'template1'").replace(/:'(\w+)'/g,(_,name)=>{assert.ok(variables.has(name));return "'"+variables.get(name)+"'";});
 await db.exec(sql+'\ncommit;');
 for(const name of ['drafts/team_polls_052.sql','drafts/team_messages_052.sql','drafts/chat_scoped_dispatch_v1.sql','drafts/chat_legacy_cutover_state_v1.sql','drafts/chat_team_readonly_v1.sql','drafts/chat_room_readonly_v1.sql'])await file(name);
 await db.exec('revoke execute on function public.get_chat_dispatch_receipt_v1(uuid,uuid) from authenticated');
 await assert.rejects(db.query("select private.set_legacy_chat_readonly_v1('10000000-0000-4000-8000-000000000001',true)"),/Scoped chat API prerequisites not met/);
 await db.exec('grant execute on function public.get_chat_dispatch_receipt_v1(uuid,uuid) to authenticated');
 await file('tests/beta_chat_room_cutover_v1.sql');
 console.log('PASS real PGlite legacy room RLS, disabled guard/receipt readiness, old sends/edit/membership denied, retained history and album, withdrawal, revocation and rollback');
}finally{await db.close();}
