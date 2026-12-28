import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {PGlite} from '@electric-sql/pglite';
const db=new PGlite(),id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0'),t=id(1),other=id(2),coach=id(3),parent=id(4),outside=id(5),athletes=[11,12,13,14].map(id),users=[21,22,23,24].map(id),metric=id(31),key='metric:'+metric;
await db.exec(await readFile(new URL('../ranking_fixture.sql',import.meta.url),'utf8'));
await db.exec(`alter table athletes add column competition_category text;
alter table competition_records add column wind numeric;
alter table training_logs add column id uuid default gen_random_uuid();
alter table training_logs add column location_id uuid;
create table team_locations(id uuid,team_id uuid,name text);
create table training_metric_definitions(id uuid,team_id uuid,label text,unit text,active boolean);
create table training_metric_values(team_id uuid,athlete_id uuid,log_id uuid,metric_id uuid,value numeric);
insert into teams values ('${t}'),('${other}');
insert into team_members values ('${t}','${coach}','coach'),('${t}','${parent}','parent'),('${other}','${outside}','coach');
insert into training_metric_definitions values ('${metric}','${t}','投てき回数','回',true);
`);
for(let i=0;i<4;i++){await db.query('insert into athletes values($1,$2,$3,$4,$5,$6,$7)',[t,athletes[i],users[i],'active','架空'+i,'中1','male']);await db.query("insert into team_members values($1,$2,'athlete')",[t,users[i]]);await db.query("insert into training_logs(team_id,athlete_id,log_date,distance_km,id) values($1,$2,'2026-12-02',$3,$4)",[t,athletes[i],10+i,id(41+i)]);await db.query("insert into training_metric_values values($1,$2,$3,$4,$5)",[t,athletes[i],id(41+i),metric,15+i]);await db.query("insert into competition_records(team_id,athlete_id,event,result_value,result_unit,competition_date,approval_status,official,wind) values($1,$2,'100m',$3,'seconds','2026-12-02','approved',true,0)",[t,athletes[i],12+i]);}
await db.query('insert into parent_links values($1,$2,$3)',[t,athletes[0],parent]);
await db.exec("create schema private; create function public.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$; create function private.shared_distance_ranking(uuid,date,date,text,text,uuid) returns integer language sql as $$select 99$$;grant usage on schema private to authenticated; grant execute on function private.shared_distance_ranking(uuid,date,date,text,text,uuid) to authenticated;");
const gate=await readFile(new URL('../../scripts/check_beta_ranking_visibility_v1.sql',import.meta.url),'utf8');
const beforeGate=(await db.query(gate)).rows;assert.ok(beforeGate.some(r=>r.result==='missing'));assert.ok(beforeGate.some(r=>r.result==='legacy_execute'));
await db.exec(await readFile(new URL('../../drafts/team_ranking_visibility_v1.sql',import.meta.url),'utf8'));
const afterGate=(await db.query(gate)).rows;assert.ok(afterGate.length>=21);assert.deepEqual(afterGate.filter(r=>r.result!=='ok'),[]);
await db.exec('grant select(ranking_key) on public.team_ranking_visibility_v1 to authenticated');
assert.equal((await db.query(gate)).rows.find(r=>r.check_name==='public.team_ranking_visibility_v1').result,'direct_access');
await db.exec('revoke select(ranking_key) on public.team_ranking_visibility_v1 from authenticated');
await db.exec('alter table public.athletes disable trigger ranking_visibility_athlete_update_v1');
assert.equal((await db.query(gate)).rows.find(r=>r.check_name==='ranking_visibility_athlete_update_v1').result,'disabled');
await db.exec('alter table public.athletes enable trigger ranking_visibility_athlete_update_v1');
assert.deepEqual((await db.query(gate)).rows.filter(r=>r.result!=='ok'),[]);

async function as(actor,sql,params=[]){return db.transaction(async tx=>{await tx.exec('set local role '+(actor?'authenticated':'anon'));if(actor)await tx.query("select set_config('request.jwt.claim.sub',$1,true)",[actor]);return (await tx.query(sql,params)).rows;});}
const settings=(actor,team=t)=>as(actor,'select * from ranking_read_settings_v1($1)',[team]);
const set=(actor,k,v,team=t)=>as(actor,'select ranking_set_visibility_v1($1,$2,$3)',[team,k,v]);
const consent=(actor,a,k,v)=>as(actor,'select ranking_own_consent_v1($1,$2,$3,$4)',[t,a,k,v]);
const rows=(actor,k,team=t)=>as(actor,"select * from ranking_read_rows_v1($1,$2,'2026-12-01','2026-12-31','100m','seconds')",[team,k]);
assert.equal((await settings(coach)).length,3);assert.deepEqual(await settings(users[0]),[]);
await assert.rejects(rows(users[0],'distance'),{code:'42501'});
for(const schema of ['public','private'])await assert.rejects(as(users[0],"select "+schema+".shared_distance_ranking($1,'2026-12-01','2026-12-31','all','all',null)",[t]),{code:'42501'});
for(const who of [parent,users[0],outside,null])await assert.rejects(set(who,'distance',true),{code:'42501'});
for(const k of ['competition','distance',key])await set(coach,k,true);
assert.equal((await settings(users[0])).length,3);
await assert.rejects(settings(parent),{code:'42501'});
await assert.rejects(rows(parent,'distance'),{code:'42501'});
await assert.rejects(rows(outside,'distance'),{code:'42501'});
await assert.rejects(rows(null,'distance'),{code:'42501'});
await assert.rejects(consent(users[0],athletes[1],'distance',true),{code:'42501'});
await assert.rejects(as(users[0],'select * from team_ranking_consent_v1'),{code:'42501'});
for(const k of ['competition','distance',key]){for(let i=0;i<4;i++)await consent(users[i],athletes[i],k,true);const before=await rows(users[1],k);assert.equal(before.length,3);assert.ok(!before.some(x=>x.display_name==='架空0'));await consent(parent,athletes[0],k,true);assert.equal((await rows(users[1],k)).length,4);}
assert.equal((await rows(users[1],'competition'))[0].display_name,'架空0');
assert.equal(Number((await rows(users[1],'competition'))[0].total_count),4);
assert.deepEqual(await as(users[1],"select * from ranking_event_options_v1($1,'2026-12-01','2026-12-31')",[t]),[{event:'100m',result_unit:'seconds'}]);
assert.equal((await rows(users[1],'distance'))[0].display_name,'架空3');
assert.equal((await rows(users[1],key))[0].result_unit,'回');
// Exact read mode validates scope and never changes consent, even if the list row disappears.
assert.equal((await consent(parent,athletes[0],'distance',null))[0].ranking_own_consent_v1,true);
await assert.rejects(consent(parent,athletes[1],'distance',null),{code:'42501'});
await db.query("update athletes set grade='private unrecognized category', competition_category='other' where id=$1",[athletes[3]]);
const redacted=(await rows(users[1],'distance')).find(x=>x.display_name==='架空3');
assert.equal(redacted.grade,null);assert.equal(redacted.category,null);
await db.query("update athletes set grade='中1', competition_category='male' where id=$1",[athletes[3]]);

await set(coach,'distance',false);await assert.rejects(rows(users[1],'distance'),{code:'42501'});assert.equal((await rows(users[1],'competition')).length,4);
await consent(parent,athletes[0],'distance',false);
assert.equal((await consent(parent,athletes[0],'distance',null))[0].ranking_own_consent_v1,false);
const parentOff=await as(parent,'select * from ranking_consent_settings_v1($1,$2)',[t,athletes[0]]);
assert.ok(!parentOff.some(x=>x.ranking_key==='distance'));
await assert.rejects(consent(parent,athletes[0],'distance',true),{code:'42501'});

await set(coach,'distance',true);await consent(parent,athletes[0],'distance',false);assert.equal((await rows(users[1],'distance')).length,3);
await db.query("update athletes set status='paused' where id=$1",[athletes[3]]);assert.equal((await rows(users[1],'distance')).length,0);await assert.rejects(rows(users[3],'competition'),{code:'42501'});
await db.query("delete from team_members where user_id=$1",[users[1]]);await assert.rejects(rows(users[1],'competition'),{code:'42501'});
await db.query("insert into team_members values($1,$2,'athlete')",[t,users[1]]);assert.equal((await rows(users[1],'competition')).length,0);
console.log('PASS team visibility defaults, coach-only writes, separate per-event/metric consent, parent consent without ranking access, consent revocation, active role/team isolation, suppression, direct-table denial');
await db.close();
