import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite(),id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0'),team=id(1),other=id(2),coach=id(3),outside=id(4),parents=[41,42,43,44].map(id),users=[21,22,23,24].map(id),athletes=[11,12,13,14].map(id),records=[51,52,53,54].map(id);
const file=path=>readFile(new URL(path,import.meta.url),'utf8');
await db.exec(await file('../ranking_fixture.sql'));
await db.exec(`alter table teams add column name text default '架空チーム';
alter table competition_records add column wind numeric;
create schema private; grant usage on schema private to authenticated;
create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);
create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''))$$;
create function private.ranking_coach_v1(t uuid) returns boolean language sql security definer set search_path='' as $$select public.is_team_coach(t)$$;
create function private.ranking_active_athlete_v1(t uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.athletes x join public.team_members m on x.team_id=m.team_id and x.user_id=m.user_id and m.role='athlete' where x.team_id=t and x.user_id=auth.uid() and x.status='active')$$;
insert into teams(id) values ('${team}'),('${other}');
insert into team_members values ('${team}','${coach}','coach'),('${other}','${outside}','coach');`);
for(let i=0;i<4;i++){
 await db.query('insert into athletes values($1,$2,$3,$4,$5,$6)',[team,athletes[i],users[i],'active','架空'+i,'中1']);
 await db.query("insert into team_members values($1,$2,'athlete'),($1,$3,'parent')",[team,users[i],parents[i]]);
 await db.query('insert into parent_links values($1,$2,$3)',[team,athletes[i],parents[i]]);
 await db.query("insert into competition_records(id,team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,$3,'1500m',$4,'seconds','2026-12-01','approved',true,0)",[records[i],team,athletes[i],250+i]);
}
const sessions=new Map([coach,outside,...parents,...users].map((u,i)=>[u,id(100+i)]));
for(const [actor,sid] of sessions)await db.query('insert into auth.sessions values($1,$2,null)',[sid,actor]);
await db.exec(await file('../../drafts/protect_historical_competition_rankings.sql'));
await db.exec(await file('../../drafts/historical_team_records_v1.sql'));
async function as(actor,sql,params=[],sid=sessions.get(actor)){return db.transaction(async tx=>{await tx.exec('set local role '+(actor?'authenticated':'anon'));if(actor){await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);await tx.query("select set_config('request.jwt.claim.session_id',$1,true)",[sid??'']);}return (await tx.query(sql,params)).rows;});}
const set=(actor,v,t=team)=>as(actor,'select historical_record_setting_v1($1,$2) as v',[t,v]);
const consent=async(actor,a,v=null,expected=null,t=team)=>(await as(actor,'select historical_record_consent_v1($1,$2,$3,$4) as v',[t,a,v,expected]))[0].v;
const rows=(actor,t=team)=>as(actor,"select * from historical_record_rows_v1($1,'1500m','seconds')",[t]);
const departures=actor=>as(actor,'select * from historical_record_departures_v1()');
const forbidden={code:'42501'};
const subjects=(actor,t=team)=>as(actor,'select * from historical_record_subjects_v1($1)',[t]);
assert.deepEqual(await subjects(users[0]),[{athlete_id:athletes[0],display_name:'架空0'}]);
assert.deepEqual(await subjects(parents[0]),[{athlete_id:athletes[0],display_name:'架空0'}]);
assert.deepEqual(await subjects(coach),[]);assert.deepEqual(await subjects(outside),[]);assert.deepEqual(await subjects(users[0],other),[]);await assert.rejects(subjects(null),{code:'42501'});

assert.deepEqual(await as(users[0],'select * from historical_record_subjects_v1($1)',[team],sessions.get(parents[0])),[]);await assert.rejects(as(coach,'select historical_record_setting_v1($1,null)',[team],'not-a-uuid'),forbidden);
await db.query('delete from auth.sessions where id=$1',[sessions.get(users[0])]);assert.deepEqual(await subjects(users[0]),[]);await assert.rejects(consent(users[0],athletes[0]),forbidden);await db.query('insert into auth.sessions values($1,$2,null)',[sessions.get(users[0]),users[0]]);
if(process.env.SAKURA_HISTORY_DEFAULT_OPEN==='1'){
 await set(outside,false,other);
 const before=(await db.query('select * from private.historical_team_visibility_v1 order by team_id')).rows;
 await db.exec(await file('../../drafts/historical_default_open_v1.sql'));
 assert.deepEqual((await db.query('select * from private.historical_team_visibility_v1 order by team_id')).rows,before);
 assert.equal((await set(coach,null))[0].v,true,'absent team defaults ON');
 assert.equal((await set(outside,null,other))[0].v,false,'explicit OFF remains');
 assert.deepEqual(await rows(coach),[],'unconsented official results stay private');
 assert.deepEqual(await as(users[0],'select * from historical_record_options_v1($1)',[team]),[]);
 assert.equal((await consent(users[0],athletes[0])).team_enabled,true);
 assert.equal((await consent(users[0],athletes[0])).allowed,false);
 assert.equal((await db.query('select count(*) n from private.historical_record_consents_v1')).rows[0].n,0);
 await set(coach,false);await assert.rejects(rows(coach),forbidden);
 console.log('PASS default ON, explicit OFF and existing consent unchanged, unconsented results private');
}else{assert.equal((await set(coach,null))[0].v,false);await assert.rejects(rows(coach),forbidden);}
for(const who of [users[0],parents[0],outside,null])await assert.rejects(set(who,true),forbidden);
await set(coach,true);assert.deepEqual(await rows(coach),[]);
for(const who of [coach,users[1],parents[1],outside,null])await assert.rejects(consent(who,athletes[0]),forbidden);
await assert.rejects(as(users[0],"select * from private.historical_record_consents_v1"),forbidden);
await assert.rejects(as(users[0],"select * from private.historical_record_snapshot_v1($1,$2)",[team,athletes[0]]),forbidden);
let preview=await consent(users[0],athletes[0]);assert.equal(preview.active,true);assert.equal(preview.allowed,false);assert.equal(preview.records.length,1);assert.equal(preview.records[0].value,250);
await assert.rejects(consent(users[0],athletes[0],true,'incorrect'),forbidden);
for(let i=0;i<4;i++){
 const p=await consent(users[i],athletes[i]);
 await consent(users[i],athletes[i],true,p.snapshot);
 assert.ok(!(await rows(coach)).some(r=>r.display_name==='架空'+i));
 await consent(parents[i],athletes[i],true,p.snapshot);
}
assert.equal((await rows(coach)).length,4);assert.equal((await rows(users[0])).length,4);
for(const who of [parents[0],outside,null])await assert.rejects(rows(who),forbidden);
await assert.rejects(rows(users[0],other),forbidden);
assert.deepEqual(await as(coach,'select * from get_team_rankings($1,true)',[team]),[]);
assert.equal((await as(coach,'select * from get_team_rankings($1,false)',[team])).length,4);
for(const who of [users[0],parents[0],outside,null])for(const flag of [true,false])await assert.rejects(as(who,'select * from get_team_rankings($1,$2)',[team,flag]),forbidden);
assert.equal((await rows(users[1]))[0].display_name,'架空0');
assert.deepEqual(await as(users[1],'select * from historical_record_options_v1($1)',[team]),[{event:'1500m',result_unit:'seconds'}]);
await assert.rejects(as(parents[0],'select * from historical_record_options_v1($1)',[team]),forbidden);
// A corrected then restored record must never revive consent.
await db.query('update competition_records set result_value=249 where id=$1',[records[0]]);
assert.equal((await rows(coach)).length,3);
await db.query('update competition_records set result_value=250 where id=$1',[records[0]]);
assert.equal((await rows(coach)).length,3);
preview=await consent(users[0],athletes[0]);
await consent(users[0],athletes[0],true,preview.snapshot);await consent(parents[0],athletes[0],true,preview.snapshot);
// Former actor/guardian can revoke, never regrant; removal doesn't grant a team role.
await db.query("update athletes set status='graduated' where id=$1",[athletes[0]]);
await db.query('delete from parent_links where athlete_id=$1',[athletes[0]]);
await db.query('delete from team_members where user_id in ($1,$2)',[users[0],parents[0]]);
assert.equal((await rows(coach)).length,4);
assert.equal((await rows(users[1])).length,4);
await assert.rejects(rows(users[0]),forbidden);
assert.deepEqual(await subjects(users[0]),[]);assert.deepEqual(await subjects(parents[0]),[]);assert.equal((await departures(users[0])).length,1);assert.equal((await departures(parents[0])).length,1);assert.deepEqual(await departures(users[1]),[]);
assert.deepEqual((await consent(parents[0],athletes[0])).records,[]);
await assert.rejects(consent(users[0],athletes[0],true,preview.snapshot),forbidden);
await consent(parents[0],athletes[0],false);assert.equal((await rows(coach)).length,3);
assert.equal((await departures(parents[0]))[0].allowed,false);
await set(coach,false);await assert.rejects(rows(users[1]),forbidden);await consent(users[0],athletes[0],false);
await set(coach,true);
await db.query('delete from parent_links where athlete_id=$1',[athletes[1]]);
await db.query("update athletes set status='withdrawn' where id=$1",[athletes[1]]);
assert.equal((await rows(coach)).length,2);assert.deepEqual(await rows(users[2]),[]);assert.deepEqual(await as(users[2],'select * from historical_record_options_v1($1)',[team]),[]);assert.deepEqual(await departures(users[1]),[]);
await assert.rejects(consent(users[1],athletes[1],true,preview.snapshot),forbidden);
await db.query("update athletes set status='active' where id=$1",[athletes[0]]);
assert.deepEqual(await departures(users[0]),[]);
assert.equal((await rows(coach)).length,2);
console.log('Historical team records: all explicit consent, revision, revocation, current/former scope and legacy guard checks passed');
await db.close();
